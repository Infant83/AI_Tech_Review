"""Trusted-local admission candidate. No CLI, cutover, source writer or publisher.

One coordinator head selects the complete admission history. A projection head
moves only under an exact durable reservation. These are two filesystem swaps,
not an atomic transaction. Preserve the coordinator independently: only a
projection-only rollback is detectable. Joint/host/same-UID rollback is outside
this trust model. A prepared shared entry guard has no enrolled namespace;
it does not establish an operational fence or source/publication authority.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import hashlib
import os
from pathlib import Path
import re
import stat
import time
import zlib

from scripts import admin_candidate_import as content
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_projection_journal_v2 as bounded
from scripts import admin_requests, admin_source_intake as intake
from scripts.admin_inventory import PublicReview, PublicTranslation, PublicAgent
from scripts.review_registry import validate_review_registration

FORMAT = "atrl-admin-local-coordinator-v1"
PROJECTION_FORMAT = "atrl-admin-local-projection-v1"
MAX_KEYS, MAX_BASES = 8, 4
MAX_PROJECTION_GENERATIONS, MAX_COORDINATOR_GENERATIONS = 21, 42
CONTROL_BYTES, REQUEST_BYTES, HEAD_BYTES = 65536, 32000, 65
EVIDENCE_BYTES = 4 * 1024 * 1024
MAX_SELECTED_FILES, MAX_SELECTED_BYTES, MAX_OBJECT_BYTES = 128, 4 * 1024 * 1024, 1024 * 1024
MAX_STORE_BYTES, MAX_STORE_ENTRIES = 64 * 1024 * 1024, 2048
MAX_READ_BYTES, MAX_WRITE_BYTES = 128 * 1024 * 1024, 64 * 1024 * 1024
TOTAL_SECONDS, MAX_STDOUT_BYTES = 180, 16384
RAW, SHA, HEX64, HEX40 = content._raw, content._sha, content.HEX64, content.HEX40
CONFIG = content.CONFIG.replace(b"\tauto = 0\n", b"\tauto = 0\n\tpruneexpire = never\n")
RETENTION_PREFIX = "git/refs/local-retained/objects/"
LIMITS = ["trusted_local_candidate_only", "coordinator_preservation_required",
          "projection_only_rollback_rejected", "joint_host_same_uid_rollback_not_protected",
          "prebootstrap_never_accepted_not_established", "cooperating_local_locks_only",
          "old_writer_not_fenced", "not_operational_cutover", "not_source_writer",
          "not_atomic_source_snapshot", "not_atomic_two_store_transaction",
          "not_published", "not_server_authorization", "no_power_loss_guarantee"]
REASONS = frozenset({"invalid_arguments", "invalid_request", "invalid_local_identity",
    "store_inconsistent", "outcome_unknown", "observation_changed", "bridge_conflict",
    "idempotency_conflict", "source_conflict", "projection_not_staged", "reservation_active",
    "reservation_mismatch", "key_limit", "base_limit", "generation_limit", "store_limit",
    "job_limit", "job_timeout", "control_limit", "unsupported_output", "stdout_limit",
    "entry_binding_invalid", "legacy_entry_fenced"})


class LocalError(ValueError):
    def __init__(self, code):
        self.code = code if code in REASONS else "outcome_unknown"
        super().__init__("Local coordinator refused (" + self.code + ").")


def _checkpoint(stage):
    """Tests may inject failures. No runtime fault/continuation switch exists."""


def _fail(code="store_inconsistent"):
    raise LocalError(code)


def _json(raw):
    try:
        return content._json(raw)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        _fail()


def _hex(value, pattern=HEX64):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _exact(value, fields):
    return isinstance(value, dict) and set(value) == set(fields)


def _same(left, right):
    """Type-exact comparison for JSON models AND internal frozen byte models."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return set(left) == set(right) and all(_same(value, right[key]) for key, value in left.items())
    if isinstance(left, (list, tuple)):
        return len(left) == len(right) and all(_same(a, b) for a, b in zip(left, right))
    return left == right


class _Budget:
    """One outer budget, including both stores, frozen inputs and output."""
    def __init__(self):
        self.deadline = time.monotonic() + TOTAL_SECONDS
        self.read_bytes = self.write_bytes = 0
        self.durable_attempted = self.head_attempted = False
        self.stores = []

    def check(self, read=0, write=0):
        if any(type(n) is not int or n < 0 for n in (read, write)):
            _fail("job_limit")
        self.read_bytes += read
        self.write_bytes += write
        if self.read_bytes > MAX_READ_BYTES or self.write_bytes > MAX_WRITE_BYTES:
            _fail("job_limit")
        if time.monotonic() > self.deadline:
            _fail("job_timeout")

    def read_size(self, maximum):
        self.check()
        return min(maximum, MAX_READ_BYTES + 1 - self.read_bytes)

    def reserve(self, amount=0, entries=0):
        self.check()
        if any(type(n) is not int or n < 0 for n in (amount, entries)):
            _fail("job_limit")
        if (sum(s.bytes for s in self.stores) + amount > MAX_STORE_BYTES
                or sum(s.files for s in self.stores) + entries > MAX_STORE_ENTRIES):
            _fail("store_limit")
        if self.write_bytes + amount > MAX_WRITE_BYTES:
            _fail("job_limit")


class _Store(bounded._Store):
    """Reuse FD anchoring and actual-return-count writes, with JOINT caps."""
    def __init__(self, root, budget, *, create=False, owned=True):
        self.owned = owned
        super().__init__(root, budget, create=create)
        if owned:
            budget.stores.append(self)

    def reserve(self, amount, files=0):
        if self.owned:
            self.budget.reserve(amount, files)
        else:
            self.budget.check()
            if self.bytes + amount > MAX_STORE_BYTES or self.files + files > MAX_STORE_ENTRIES:
                _fail("store_limit")

    def directory(self, path, *, create=False):
        if create and not self.owned:
            _fail()
        return super().directory(path, create=create)

    def write(self, path, raw):
        if not self.owned:
            _fail()
        return super().write(path, raw)

    def evidence(self, path, raw):
        if not self.owned:
            _fail()
        return super().evidence(path, raw)

    @contextmanager
    def new(self, path, maximum):
        if not self.owned:
            _fail()
        with super().new(path, maximum) as write:
            yield write


class _View:
    """A read-only FD-relative subtree, without reopening its pathname."""
    def __init__(self, store, prefix):
        self.store, self.prefix, self.budget = store, prefix + "/", store.budget
        self.controls, self.objects, self.control_limits, self.read_metadata = {}, {}, {}, {}
        self.root = store.root / prefix

    @property
    def dirs(self):
        return {p[len(self.prefix):]: v for p, v in self.store.dirs.items() if p.startswith(self.prefix)} | {
            "": self.store.dirs[self.prefix[:-1]]}

    def directory(self, path, *, create=False):
        if create:
            _fail()
        return self.store.directory(self.prefix[:-1] + ("/" + path if path else ""))

    def read(self, path, limit=CONTROL_BYTES):
        return self.store.read(self.prefix + path, limit)

    def opened(self, path, limit):
        return self.store.opened(self.prefix + path, limit)

    def exists(self, path):
        return self.store.exists(self.prefix + path)

    def verify(self):
        return self.store.verify()

    def membership(self):
        paths, members = self.store.membership()
        return ({p[len(self.prefix):] for p in paths if p.startswith(self.prefix)},
            {(kind, p[len(self.prefix):]): v for (kind, p), v in members.items()
             if p.startswith(self.prefix)} | {("directory", ""): authority._metadata(os.fstat(self.directory("")))})


def _object(store, oid):
    if not _hex(oid, HEX40):
        _fail()
    # V's tree-mode annotations and the bounded raw-object reader have distinct
    # cache schemas. Share anchored reads, never reinterpret one cache as the other.
    if not hasattr(store, "_bounded_cache"):
        store._bounded_cache = ({}, {})
    class Reader:
        budget = store.budget
        objects, read_metadata = store._bounded_cache
        def opened(self, path, limit):
            return store.opened(path, limit)
    return bounded._object(Reader(), oid)


def _legacy(store):
    """Complete v1 inventory and bytes; no repair or public writer call."""
    paths, membership = store.membership()
    raw_identity = _json(store.read("identity.json"))
    namespace = raw_identity.get("namespace", {})
    identity, identity_sha = authority._identity(store, namespace.get("repositoryId"), namespace.get("principal"))
    names = authority._layout(store, paths)
    if len(names) > MAX_BASES:
        _fail("base_limit")
    for digest in sorted(names):
        intent = _json(store.read("bases/" + digest + "/intent.json", EVIDENCE_BYTES))
        _, entries, _, trees, revision, commit = content._validate_intent(intent, identity["projectionIdentitySha256"])
        _selected(entries)
        if len(commit) > MAX_OBJECT_BYTES or any(len(raw) > MAX_OBJECT_BYTES for _, raw in trees):
            _fail("base_limit")
        for oid in {revision, *[o for o, _ in trees], *[e["blob"] for e in entries]}:
            _object(store, oid)
    bases = {d: authority._base(store, identity, identity_sha, d) for d in sorted(names)}
    count, _, missing = authority._inventory(store, identity, identity_sha, paths, bases)
    if count > MAX_KEYS:
        _fail("key_limit")
    files = {p: store.read(p, MAX_STORE_BYTES) for p in sorted(paths)}
    manifest = {p: {"bytes": len(raw), "sha256": SHA(raw), "mode": membership[("file", p)][3]}
                for p, raw in files.items()}
    keys = {}
    for path in paths:
        if path.startswith("inventory/"):
            key = path.split("/")[1][:-5]
            claim = _json(files["tombstones/" + key + ".json"])
            keys[key] = _entry("legacy_no_change", "no_change", claim["operationId"],
                claim["requestFingerprint"], claim["projectionDigest"], SHA(files["tombstones/" + key + ".json"]), None)
    if store.membership()[1] != membership:
        _fail("observation_changed")
    return {"identity": identity, "identitySha256": identity_sha, "bases": bases,
            "files": files, "manifest": manifest, "directories": sorted(store.dirs),
            "keys": keys, "missingStates": missing}


def _selected(entries):
    if (len(entries) > MAX_SELECTED_FILES or sum(e["bytes"] for e in entries) > MAX_SELECTED_BYTES
            or any(e["bytes"] > MAX_OBJECT_BYTES for e in entries)):
        _fail("base_limit")


def _entry(kind, phase, operation, fingerprint, base, claim, receipt):
    return {"recordKind": kind, "phase": phase, "operationId": operation,
            "requestFingerprint": fingerprint, "baseDigest": base,
            "claimSha256": claim, "receiptSha256": receipt}


def _base_summary(base):
    return bounded._base_summary(base)


def _base(store, digest, identity, *, imported=False):
    if imported:
        # This helper is read-only and applies the adopted small B2a limits.
        return bounded._base(store, digest, identity, projection_source=True)
    prefix = "bases/" + digest + "/"
    raws = {n: store.read(prefix + n + ".json", EVIDENCE_BYTES) for n in ("identity", "intent", "mapping", "success")}
    if sum(map(len, raws.values())) > EVIDENCE_BYTES or SHA(raws["identity"]) != identity["projectionIdentitySha256"]:
        _fail()
    intent, mapping, success = (_json(raws[n]) for n in ("intent", "mapping", "success"))
    authority._provenance(intent.get("provenance"), store.budget)
    actual, entries, tree, trees, revision, commit = content._validate_intent(intent, SHA(raws["identity"]))
    _selected(entries)
    expected_mapping = {"format": content.FORMAT, "version": 1, "projectionDigest": digest,
        "identitySha256": SHA(raws["identity"]), "sourceOriginRevision": intent["provenance"]["sourceOriginRevision"],
        "sourceTree": intent["provenance"]["sourceTree"], "candidateBaseRevision": revision,
        "candidateTree": tree, "intentSha256": SHA(raws["intent"])}
    evidence = {"format": PROJECTION_FORMAT, "version": 1, "projectionDigest": digest,
                "evidenceSha256": {k: SHA(v) for k, v in raws.items()}}
    if (actual != digest or not _same(mapping, expected_mapping)
            or not _same(_json(store.read(prefix + "base.json")), evidence)
            or not _exact(success, ("format", "version", "projectionDigest", "mappingSha256", "checkedAt"))
            or type(success["version"]) is not int or success["version"] != 1
            or success["format"] != content.FORMAT or success["projectionDigest"] != digest
            or success["mappingSha256"] != SHA(raws["mapping"])):
        _fail()
    content.datetime.fromisoformat(success["checkedAt"].replace("Z", "+00:00"))
    for oid, raw, kind in [(revision, commit, "commit"), *[(o, r, "tree") for o, r in trees]]:
        obj = _object(store, oid)
        if obj["kind"] != kind or obj["raw"] != raw:
            _fail()
    for e in entries:
        obj = _object(store, e["blob"])
        if obj["kind"] != "blob" or obj["bytes"] != e["bytes"] or obj["sha256"] != e["sha256"]:
            _fail()
    return {"intent": intent, "mapping": mapping, "entries": entries, "evidence": evidence, "raws": raws}


def _object_bytes(kind, raw):
    if len(raw) > MAX_OBJECT_BYTES:
        _fail("base_limit")
    payload = kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw
    return hashlib.sha1(payload).hexdigest(), zlib.compress(payload)


def _base_writes(digest, base, original):
    writes = {"bases/" + digest + "/" + n + ".json": r for n, r in base["raws"].items()}
    evidence = {"format": PROJECTION_FORMAT, "version": 1, "projectionDigest": digest,
                "evidenceSha256": {n: SHA(r) for n, r in base["raws"].items()}}
    writes["bases/" + digest + "/base.json"] = RAW(evidence)
    _, entries, _, trees, revision, _ = content._validate_intent(base["intent"], SHA(base["raws"]["identity"]))
    _selected(entries)
    for oid in sorted({revision, *[o for o, _ in trees], *[e["blob"] for e in entries]}):
        obj = _object(original, oid)
        got, raw = _object_bytes(obj["kind"], obj["raw"])
        if got != oid:
            _fail()
        writes[content._object_path(oid)] = raw
    _retain(writes)
    return writes, {"candidateBaseRevision": base["mapping"]["candidateBaseRevision"],
                    "candidateTree": base["mapping"]["candidateTree"], "evidenceSha256": SHA(RAW(evidence))}


def _retain(writes):
    """Private immutable GC roots, never source/main/base/operation refs.

    A retained ref is installed before its object. An interrupted batch therefore
    retains existing objects or makes ordinary Git GC refuse an incomplete root.
    """
    for path in list(writes):
        if re.fullmatch(r"git/objects/[a-f0-9]{2}/[a-f0-9]{38}", path):
            oid = path.split("/")[-2] + path.split("/")[-1]
            writes[RETENTION_PREFIX + oid] = (oid + "\n").encode()


def _immutable(store, directory, value, limit=CONTROL_BYTES):
    raw = RAW(value)
    if len(raw) > limit:
        _fail("control_limit")
    digest = SHA(raw)
    _install(store, directory + "/" + digest + ".json", raw)
    return digest


def _install(store, path, raw):
    parent = path.rpartition("/")[0]
    if parent:
        store.directory(parent, create=True)
    if store.exists(path):
        if store.read(path, max(CONTROL_BYTES, len(raw))) != raw:
            _fail("outcome_unknown")
    else:
        if len(raw) <= CONTROL_BYTES:
            store.write(path, raw)
        elif len(raw) <= EVIDENCE_BYTES:
            store.evidence(path, raw)
        else:
            _fail("control_limit")
    if store.read(path, max(CONTROL_BYTES, len(raw))) != raw:
        _fail("outcome_unknown")


def _head(store):
    if not store.exists("authority/head"):
        return None
    raw = store.read("authority/head", HEAD_BYTES)
    if len(raw) != HEAD_BYTES or raw[-1:] != b"\n":
        _fail()
    try:
        value = raw[:-1].decode("ascii")
    except UnicodeError:
        _fail()
    if not _hex(value):
        _fail()
    return value


def _advance(store, generation, expected, *, coordinator, verify=lambda: None):
    maximum = MAX_COORDINATOR_GENERATIONS if coordinator else MAX_PROJECTION_GENERATIONS
    if generation["sequence"] >= maximum:
        _fail("generation_limit")
    digest = SHA(RAW(generation))
    if not store.exists("generations/" + digest + ".json"):
        if sum(p.startswith("generations/") for p in store.scan()) >= maximum:
            _fail("generation_limit")
    _immutable(store, "generations", generation)
    tag = "coordinator" if coordinator else "projection"
    _checkpoint(tag + "_after_generation")
    if _head(store) != expected:
        _fail("observation_changed")
    pending = "authority/.pending-head"
    payload = (digest + "\n").encode()
    _install(store, pending, payload)
    _checkpoint(tag + "_before_head")
    verify()
    if _head(store) != expected or store.read(pending, HEAD_BYTES) != payload:
        _fail("observation_changed")
    directory = store.directory("authority")
    store.verify()
    store.budget.head_attempted = store.budget.durable_attempted = True
    os.replace(".pending-head", "head", src_dir_fd=directory, dst_dir_fd=directory)
    if expected is not None:
        store.files -= 1
        store.bytes -= HEAD_BYTES
    for path in (pending, "authority/head"):
        for values in (store.controls, store.control_limits, store.read_metadata):
            values.pop(path, None)
    os.fsync(directory)
    if _head(store) != digest:
        _fail("outcome_unknown")
    _checkpoint(tag + "_after_head")
    verify()
    return digest


def _pgen(identity, previous=None, *, bases=None, keys=None):
    if previous is None:
        return {"format": PROJECTION_FORMAT, "version": 1, "identitySha256": SHA(RAW(identity)),
            "namespaceSha256": SHA(RAW(identity["namespace"])), "bridgeSha256": identity["bridgeSha256"],
            "sequence": 0, "previousGenerationSha256": None, "bases": bases or {}, "keys": keys or {}}
    head, value = previous
    return {**value, "sequence": value["sequence"] + 1, "previousGenerationSha256": head,
            "bases": value["bases"] if bases is None else bases, "keys": value["keys"] if keys is None else keys}


def _pdelta(old, new):
    if not _same({k: v for k, v in old.items() if k not in {"sequence", "previousGenerationSha256", "bases", "keys"}},
                 {k: v for k, v in new.items() if k not in {"sequence", "previousGenerationSha256", "bases", "keys"}}):
        _fail()
    if new["sequence"] != old["sequence"] + 1:
        _fail()
    ob, nb, ok, nk = old["bases"], new["bases"], old["keys"], new["keys"]
    if any(k not in nb or not _same(nb[k], v) for k, v in ob.items()) or set(ok) - set(nk):
        _fail()
    added_b, added_k = set(nb) - set(ob), set(nk) - set(ok)
    changed = {k for k in ok if not _same(ok[k], nk[k])}
    if len(added_b) == 1 and not added_k and not changed:
        return "stage", None
    if not added_b and len(added_k) == 1 and not changed:
        key = next(iter(added_k)); entry = nk[key]
        if (entry["recordKind"], entry["phase"]) == ("local_changed", "claimed"):
            return "claim", key
        if (entry["recordKind"], entry["phase"]) == ("local_no_change", "no_change"):
            return "no_change", key
    if not added_b and not added_k and len(changed) == 1:
        key = next(iter(changed)); before, after = ok[key], nk[key]
        if (before["recordKind"] == "local_changed" and before["phase"] == "claimed"
                and before["receiptSha256"] is None and _hex(after["receiptSha256"])
                and _same(after, {**before, "phase": "completed", "receiptSha256": after["receiptSha256"]})):
            return "complete", key
    _fail()


def _chain(store, identity, *, coordinator):
    head = _head(store)
    if head is None:
        return None, []
    maximum, fmt = ((MAX_COORDINATOR_GENERATIONS, FORMAT) if coordinator else (MAX_PROJECTION_GENERATIONS, PROJECTION_FORMAT))
    paths = store.scan()
    if sum(p.startswith("generations/") for p in paths) > maximum:
        _fail("generation_limit")
    result, digest = [], head
    while digest is not None:
        if not _hex(digest) or len(result) >= maximum or digest in {d for d, _ in result}:
            _fail()
        raw = store.read("generations/" + digest + ".json")
        value = _json(raw)
        common = {"format", "version", "identitySha256", "namespaceSha256", "bridgeSha256",
                  "sequence", "previousGenerationSha256", "keys"}
        fields = common | ({"confirmedProjectionSha256", "activeReservationSha256"} if coordinator else {"bases"})
        if (SHA(raw) != digest or not _exact(value, fields) or value["format"] != fmt
                or type(value["version"]) is not int or value["version"] != 1
                or type(value["sequence"]) is not int or not 0 <= value["sequence"] < maximum
                or value["identitySha256"] != SHA(RAW(identity))
                or value["namespaceSha256"] != SHA(RAW(identity["namespace"]))
                or value["bridgeSha256"] != identity["bridgeSha256"]
                or not isinstance(value["keys"], dict) or len(value["keys"]) > MAX_KEYS):
            _fail()
        if not coordinator and (not isinstance(value["bases"], dict) or len(value["bases"]) > MAX_BASES):
            _fail("base_limit")
        for key, entry in value["keys"].items():
            _valid_entry(key, entry, reserved=coordinator)
        result.append((digest, value)); digest = value["previousGenerationSha256"]
    result.reverse()
    if result[0][1]["sequence"] != 0:
        _fail()
    for (before_sha, before), (_, after) in zip(result, result[1:]):
        if after["sequence"] != before["sequence"] + 1 or after["previousGenerationSha256"] != before_sha:
            _fail()
        if not coordinator:
            _pdelta(before, after)
    return head, result


def _valid_entry(key, entry, *, reserved=False):
    fields = ("recordKind", "phase", "operationId", "requestFingerprint", "baseDigest", "claimSha256", "receiptSha256")
    if (not _hex(key) or not _exact(entry, fields) or not _hex(entry["requestFingerprint"])
            or not _hex(entry["baseDigest"]) or not _hex(entry["claimSha256"])
            or entry["operationId"] != SHA(RAW({"domain": "atrl-admin-b2b2-operation-v1", "keyHash": key}))
            or entry["recordKind"] not in {"legacy_no_change", "local_no_change", "local_changed"}
            or entry["phase"] not in ({"reserved", "no_change", "claimed", "completed"} if reserved else {"no_change", "claimed", "completed"})
            or (entry["receiptSha256"] is not None and not _hex(entry["receiptSha256"]))):
        _fail()
    if entry["phase"] in {"reserved", "claimed", "no_change"} and entry["receiptSha256"] is not None:
        _fail()
    if entry["phase"] == "completed" and (entry["recordKind"] != "local_changed" or entry["receiptSha256"] is None):
        _fail()
    if entry["recordKind"] != "local_changed" and entry["phase"] not in {"reserved", "no_change"}:
        _fail()


def _plan(store, digest, identity):
    if not _hex(digest):
        _fail()
    raw = store.read("plans/" + digest + ".json")
    plan = _json(raw)
    fields = ("format", "version", "identitySha256", "kind", "expectedProjectionSha256", "proposedProjectionSha256",
              "projectionGeneration", "operationId", "keyHash", "requestSha256", "evidenceSha256", "writes", "directories")
    if (SHA(raw) != digest or not _exact(plan, fields) or plan["format"] != FORMAT + "-reservation"
            or type(plan["version"]) is not int or plan["version"] != 1
            or plan["identitySha256"] != SHA(RAW(identity))
            or plan["kind"] not in {"init", "stage", "claim", "no_change", "complete"}
            or (plan["expectedProjectionSha256"] is not None and not _hex(plan["expectedProjectionSha256"]))
            or plan["proposedProjectionSha256"] != SHA(RAW(plan["projectionGeneration"]))
            or not isinstance(plan["writes"], dict) or not isinstance(plan["directories"], list)
            or plan["directories"] != sorted(set(plan["directories"]))):
        _fail()
    for field in ("keyHash", "operationId", "requestSha256", "evidenceSha256"):
        if plan[field] is not None and not _hex(plan[field]):
            _fail()
    if (plan["kind"] in {"init", "stage"}) != (plan["keyHash"] is None):
        _fail()
    if plan["keyHash"] is None and any(plan[n] is not None for n in ("operationId", "requestSha256", "evidenceSha256")):
        _fail()
    if plan["keyHash"] is not None and (plan["operationId"] != SHA(RAW({"domain": "atrl-admin-b2b2-operation-v1", "keyHash": plan["keyHash"]}))
            or plan["requestSha256"] is None or plan["evidenceSha256"] is None):
        _fail()
    for path in [*plan["writes"], *plan["directories"]]:
        if not _projection_path(path, directory=path in plan["directories"]):
            _fail()
    for path, record in plan["writes"].items():
        if (not _exact(record, ("sha256", "bytes")) or not _hex(record["sha256"])
                or type(record["bytes"]) is not int or not 0 <= record["bytes"] <= EVIDENCE_BYTES):
            _fail()
    _typed_proposed(plan["projectionGeneration"], identity)
    return plan


def _typed_proposed(value, identity):
    fields = ("format", "version", "identitySha256", "namespaceSha256", "bridgeSha256", "sequence",
              "previousGenerationSha256", "bases", "keys")
    if (not _exact(value, fields) or value["format"] != PROJECTION_FORMAT
            or type(value["version"]) is not int or value["version"] != 1
            or type(value["sequence"]) is not int or not 0 <= value["sequence"] < MAX_PROJECTION_GENERATIONS
            or value["identitySha256"] != identity["projectionStoreIdentitySha256"]
            or value["namespaceSha256"] != SHA(RAW(identity["namespace"]))
            or value["bridgeSha256"] != identity["bridgeSha256"]
            or (value["previousGenerationSha256"] is not None and not _hex(value["previousGenerationSha256"]))
            or not isinstance(value["bases"], dict) or len(value["bases"]) > MAX_BASES
            or not isinstance(value["keys"], dict) or len(value["keys"]) > MAX_KEYS):
        _fail()
    for digest, summary in value["bases"].items():
        if (not _hex(digest) or not _exact(summary, ("candidateBaseRevision", "candidateTree", "evidenceSha256"))
                or not _hex(summary["candidateBaseRevision"], HEX40) or not _hex(summary["candidateTree"], HEX40)
                or not _hex(summary["evidenceSha256"])):
            _fail()
    for key, entry in value["keys"].items():
        _valid_entry(key, entry)


def _projection_path(path, *, directory=False):
    if not isinstance(path, str) or path.startswith("/") or any(p in {"", ".", ".."} for p in path.split("/")):
        return False
    if directory:
        return (path in {"legacy", "git", "git/objects", "bases", "claims", "receipts"}
                or bool(re.fullmatch(r"legacy/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+", path)))
    return (path in {"identity.json", "bridge.json", "git/config", "git/HEAD"}
            or bool(re.fullmatch(r"(?:claims|receipts)/[a-f0-9]{64}\.json", path))
            or bool(re.fullmatch(r"bases/[a-f0-9]{64}/(?:identity|intent|mapping|success|base)\.json", path))
            or bool(re.fullmatch(r"git/objects/[a-f0-9]{2}/[a-f0-9]{38}", path))
            or bool(re.fullmatch(r"git/refs/local-retained/objects/[a-f0-9]{40}", path))
            or bool(re.fullmatch(r"legacy/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+", path)))


def _reserve_value(identity, current, plan_sha, plan):
    if current is None:
        if plan["kind"] != "init" or plan["expectedProjectionSha256"] is not None:
            _fail()
        return {"format": FORMAT, "version": 1, "identitySha256": SHA(RAW(identity)),
            "namespaceSha256": SHA(RAW(identity["namespace"])), "bridgeSha256": identity["bridgeSha256"],
            "sequence": 0, "previousGenerationSha256": None, "confirmedProjectionSha256": None,
            "activeReservationSha256": plan_sha, "keys": plan["projectionGeneration"]["keys"]}
    head, old = current
    if old["activeReservationSha256"] is not None or old["confirmedProjectionSha256"] != plan["expectedProjectionSha256"]:
        _fail("reservation_active")
    keys = old["keys"]
    if plan["kind"] in {"claim", "no_change"}:
        key = plan["keyHash"]
        if key in keys:
            _fail()
        keys = {**keys, key: {**plan["projectionGeneration"]["keys"][key], "phase": "reserved"}}
    return {**old, "sequence": old["sequence"] + 1, "previousGenerationSha256": head,
            "activeReservationSha256": plan_sha, "keys": keys}


def _ack_value(current, plan):
    head, old = current
    return {**old, "sequence": old["sequence"] + 1, "previousGenerationSha256": head,
            "confirmedProjectionSha256": plan["proposedProjectionSha256"], "activeReservationSha256": None,
            "keys": plan["projectionGeneration"]["keys"]}


def _validate_coordinator(store, identity, pidentity, legacy):
    head, chain = _chain(store, identity, coordinator=True)
    if not chain:
        _fail("outcome_unknown")
    confirmed, active, pprevious = None, None, None
    pchain = []
    artifacts = {}
    referenced_plans = set()
    for index, (digest, generation) in enumerate(chain):
        if active is None:
            active = generation["activeReservationSha256"]
            plan = _plan(store, active, identity)
            referenced_plans.add(active)
            if plan["expectedProjectionSha256"] != confirmed:
                _fail()
            proposed = plan["projectionGeneration"]
            _semantic_plan(store, identity, pidentity, legacy, plan, artifacts)
            artifacts.update(plan["writes"])
            # Validate the prospective projection generation independently of its presence.
            if pprevious is None:
                expected = _pgen(pidentity, bases={d: _base_summary(b) for d, b in legacy["bases"].items()}, keys=legacy["keys"])
                view = _Artifacts(store, artifacts)
                expected["bases"] = {d: _base_summary(_base(view, d, pidentity)) for d in legacy["bases"]}
                if (plan["kind"] != "init" or not _same(proposed, expected)
                        or set(proposed["bases"]) != set(legacy["bases"])):
                    _fail("bridge_conflict")
            else:
                if proposed.get("previousGenerationSha256") != confirmed:
                    _fail()
                kind, key = _pdelta(pprevious, proposed)
                if (kind, key) != (plan["kind"], plan["keyHash"]):
                    _fail()
            before = None if index == 0 else chain[index - 1]
            if not _same(generation, _reserve_value(identity, before, active, plan)):
                _fail()
        else:
            if not _same(generation, _ack_value(chain[index - 1], plan)):
                _fail()
            confirmed = plan["proposedProjectionSha256"]
            pprevious = plan["projectionGeneration"]
            pchain.append((confirmed, pprevious))
            active = None
    return head, chain[-1][1], pchain, referenced_plans


class _Artifacts:
    """Read-only digest-bound projection recipe, using already anchored C FDs."""
    def __init__(self, store, records):
        self.store, self.records, self.budget = store, records, store.budget
        self.controls, self.objects, self.control_limits, self.read_metadata = {}, {}, {}, {}

    def _record(self, path, limit):
        record = self.records.get(path)
        if not record or record["bytes"] > limit:
            _fail("outcome_unknown")
        return record

    def read(self, path, limit=CONTROL_BYTES):
        record = self._record(path, limit)
        raw = self.store.read("frozen/" + record["sha256"], limit)
        if len(raw) != record["bytes"] or SHA(raw) != record["sha256"]:
            _fail("outcome_unknown")
        return raw

    @contextmanager
    def opened(self, path, limit):
        record = self._record(path, limit)
        with self.store.opened("frozen/" + record["sha256"], limit) as fd:
            yield fd


def _semantic_plan(cstore, identity, pidentity, legacy, plan, previous_artifacts):
    """An exact transition also has exact effects; hashes alone grant no edits."""
    for path, record in plan["writes"].items():
        if path in previous_artifacts and not _same(record, previous_artifacts[path]):
            _fail()
        raw = cstore.read("frozen/" + record["sha256"], EVIDENCE_BYTES)
        if len(raw) != record["bytes"] or SHA(raw) != record["sha256"]:
            _fail("outcome_unknown")
    artifacts = {**previous_artifacts, **plan["writes"]}
    view = _Artifacts(cstore, artifacts)
    proposed = plan["projectionGeneration"]
    expected_dirs = []
    kind = plan["kind"]
    if kind == "init":
        if previous_artifacts:
            _fail()
        bridge = _bridge(legacy)
        expected = {"identity.json": RAW(pidentity), "bridge.json": RAW(bridge), "git/config": CONFIG,
                    "git/HEAD": b"ref: refs/heads/local-candidate-unset\n"}
        expected.update({"legacy/" + n: raw for n, raw in legacy["files"].items()})
        original = _Artifacts(cstore, {n: {"sha256": SHA(raw), "bytes": len(raw)} for n, raw in legacy["files"].items()})
        for digest, base in legacy["bases"].items():
            base = {**base, "raws": {n: legacy["files"]["bases/" + digest + "/" + n + ".json"] for n in ("identity", "intent", "mapping", "success")}}
            writes, _ = _base_writes(digest, base, original)
            expected.update(writes)
        expected_dirs = ["legacy", *["legacy/" + p for p in legacy["directories"] if p], "git", "git/objects", "bases", "claims", "receipts"]
    elif kind == "stage":
        digests = {p.split("/")[1] for p in plan["writes"] if p.startswith("bases/")}
        if len(digests) != 1:
            _fail()
        digest = next(iter(digests))
        if "bases/" + digest + "/base.json" in previous_artifacts:
            _fail()
        base = _base(view, digest, pidentity)
        expected, summary = _base_writes(digest, base, view)
        if not _same(proposed["bases"].get(digest), summary):
            _fail()
    else:
        key = plan["keyHash"]
        entry = proposed["keys"].get(key)
        _valid_entry(key, entry)
        base = _base(view, entry["baseDigest"], pidentity)
        _validate_key(cstore, view, identity, pidentity, key, entry, {entry["baseDigest"]: base}, legacy)
        claim_raw = view.read("claims/" + entry["claimSha256"] + ".json")
        claim = _json(claim_raw)
        if claim["requestSha256"] != plan["requestSha256"] or claim["evidenceSha256"] != plan["evidenceSha256"]:
            _fail()
        if kind in {"claim", "no_change"}:
            expected = {"claims/" + entry["claimSha256"] + ".json": claim_raw}
            if (kind == "no_change") is not (entry["recordKind"] == "local_no_change"):
                _fail()
        else:
            payload = cstore.read("frozen/" + plan["requestSha256"], REQUEST_BYTES)
            request = admin_requests._FrozenRequest(payload).value()
            target, reg, _, _, before, after, unchanged = bounded._registration(view, base, request)
            if unchanged:
                _fail()
            entries, tree, trees, revision, commit, blob = _candidate(base, entry["claimSha256"], target, after)
            expected = {}
            for oid, data, object_kind in [(blob, after, "blob"), *[(o, r, "tree") for o, r in trees], (revision, commit, "commit")]:
                _, compressed = _object_bytes(object_kind, data)
                expected[content._object_path(oid)] = compressed
            receipt = _receipt(entry["claimSha256"], base, target, reg["mode"], SHA(before), SHA(after), entries, tree, revision)
            expected["receipts/" + SHA(RAW(receipt)) + ".json"] = RAW(receipt)
            _retain(expected)
    manifest = {p: {"sha256": SHA(raw), "bytes": len(raw)} for p, raw in expected.items()}
    if not _same(manifest, plan["writes"]) or plan["directories"] != sorted(set(expected_dirs)):
        _fail()


def _capacity(cstore, pstore, identity, plan, frozen):
    """Refuse known exhaustion before installing any new preparation bytes.

    Count every retained entry from both roots. Reserve the whole prospective
    batch conservatively, including new parent directories and the largest
    simultaneous head/pending-head footprint. This is not a payload charge:
    each successful os.write return is still charged by the one outer budget.
    """
    cpaths, ppaths = cstore.scan(), pstore.scan()
    if (sum(p.startswith("generations/") for p in cpaths) + 2 > MAX_COORDINATOR_GENERATIONS
            or sum(p.startswith("generations/") for p in ppaths) + 1 > MAX_PROJECTION_GENERATIONS):
        _fail("generation_limit")
    if _head(pstore) != plan["expectedProjectionSha256"]:
        _fail("observation_changed")
    _typed_proposed(plan["projectionGeneration"], identity)
    plan_raw = RAW(plan)
    if len(plan_raw) > CONTROL_BYTES:
        _fail("control_limit")
    plan_sha = SHA(plan_raw)
    chead = _head(cstore)
    current = None if chead is None else (chead, _json(cstore.read("generations/" + chead + ".json")))
    reserved = _reserve_value(identity, current, plan_sha, plan)
    reserve_raw = RAW(reserved)
    ack_raw = RAW(_ack_value((SHA(reserve_raw), reserved), plan))
    proposed_raw = RAW(plan["projectionGeneration"])
    if max(len(reserve_raw), len(ack_raw), len(proposed_raw)) > CONTROL_BYTES:
        _fail("control_limit")
    cfiles = {"frozen/" + digest: len(raw) for digest, raw in frozen.items()}
    cfiles.update({"plans/" + plan_sha + ".json": len(plan_raw),
                  "generations/" + SHA(reserve_raw) + ".json": len(reserve_raw),
                  "generations/" + SHA(ack_raw) + ".json": len(ack_raw)})
    pfiles = {path: record["bytes"] for path, record in plan["writes"].items()}
    pfiles["generations/" + plan["proposedProjectionSha256"] + ".json"] = len(proposed_raw)
    def directories(paths, explicit=()):
        result = set(explicit)
        for path in [*paths, *explicit]:
            parent = path.rpartition("/")[0]
            while parent:
                result.add(parent); parent = parent.rpartition("/")[0]
        return result
    byte_growth = sum(n for path, n in cfiles.items() if path not in cpaths)
    byte_growth += sum(n for path, n in pfiles.items() if path not in ppaths)
    entry_growth = len(set(cfiles) - cpaths) + len(set(pfiles) - ppaths)
    entry_growth += len(directories(cfiles) - set(cstore.dirs))
    entry_growth += len(directories(pfiles, plan["directories"]) - set(pstore.dirs))
    # C genesis then its acknowledgement can temporarily coexist with TWO
    # head files; later calls use less. P has one such swap. Count this upper
    # bound without crediting replacement/unlink savings in advance.
    cstore.budget.reserve(byte_growth + 3 * HEAD_BYTES, entry_growth + 3)


def _prepare_plan(cstore, pstore, identity, kind, expected, proposed, writes, *, directories=(), key=None,
                  request=None, evidence=None):
    if len(RAW(proposed)) > CONTROL_BYTES:
        _fail("control_limit")
    inputs = [*writes.values(), *([request] if request is not None else []), *([evidence] if evidence is not None else [])]
    if any(len(raw) > EVIDENCE_BYTES for raw in inputs):
        _fail("control_limit")
    frozen = {SHA(raw): raw for raw in inputs}
    plan = {"format": FORMAT + "-reservation", "version": 1, "identitySha256": SHA(RAW(identity)),
        "kind": kind, "expectedProjectionSha256": expected, "proposedProjectionSha256": SHA(RAW(proposed)),
        "projectionGeneration": proposed, "operationId": None if key is None else proposed["keys"][key]["operationId"],
        "keyHash": key, "requestSha256": None if request is None else SHA(request),
        "evidenceSha256": None if evidence is None else SHA(evidence),
        "writes": {p: {"sha256": SHA(r), "bytes": len(r)} for p, r in writes.items()},
        "directories": sorted(set(directories))}
    _capacity(cstore, pstore, identity, plan, frozen)
    for digest, raw in frozen.items():
        _install(cstore, "frozen/" + digest, raw)
    digest = _immutable(cstore, "plans", plan)
    _plan(cstore, digest, identity)
    return digest, plan


def _effects(cstore, pstore, plan):
    for path in plan["directories"]:
        pstore.directory(path, create=True)
    ordered = sorted(plan["writes"], key=lambda path: (not path.startswith(RETENTION_PREFIX), path))
    pinned = [path for path in ordered if path.startswith(RETENTION_PREFIX)]
    for path in ordered:
        record = plan["writes"][path]
        raw = cstore.read("frozen/" + record["sha256"], EVIDENCE_BYTES)
        if len(raw) != record["bytes"] or SHA(raw) != record["sha256"]:
            _fail("outcome_unknown")
        _install(pstore, path, raw)
        if pinned and path == pinned[-1]:
            _checkpoint("after_retention_pins")
    _checkpoint("after_projection_effects")


def _verify_effects(cstore, pstore, plan):
    for directory in plan["directories"]:
        pstore.directory(directory)
    for path, record in plan["writes"].items():
        raw = pstore.read(path, EVIDENCE_BYTES)
        if len(raw) != record["bytes"] or SHA(raw) != record["sha256"]:
            _fail("outcome_unknown")
        frozen = cstore.read("frozen/" + record["sha256"], EVIDENCE_BYTES)
        if raw != frozen:
            _fail("outcome_unknown")


def _transaction(cstore, pstore, identity, current, plan_sha, plan, *, verify=lambda: None):
    verify()
    reserved = _reserve_value(identity, current, plan_sha, plan)
    chead = _advance(cstore, reserved, None if current is None else current[0], coordinator=True, verify=verify)
    _checkpoint("after_reserve")
    _effects(cstore, pstore, plan)
    verify()
    phead = _advance(pstore, plan["projectionGeneration"], plan["expectedProjectionSha256"], coordinator=False, verify=verify)
    _verify_effects(cstore, pstore, plan)
    _state(cstore, pstore, identity["namespace"])
    _checkpoint("before_ack")
    ack = _ack_value((chead, reserved), plan)
    chead = _advance(cstore, ack, chead, coordinator=True, verify=verify)
    _checkpoint("after_ack")
    return chead, ack, phead, plan["projectionGeneration"]


def _codes(budget):
    names = content._tool_paths() | {"scripts/admin_projection_jobs.py", "scripts/admin_projection_authority.py",
                                   "scripts/admin_projection_journal_v2.py", "scripts/admin_local_coordinator.py"}
    source_budget = content._SourceBudget(budget)
    def read():
        return {n: SHA(intake._tool_bytes(Path(__file__).resolve().parents[1] / n, source_budget)) for n in sorted(names)}
    initial = read()
    def verify():
        if read() != initial:
            _fail("observation_changed")
    return initial, verify


def _identity(cstore, proot, namespace):
    raw = cstore.read("identity.json")
    identity = _json(raw)
    fields = ("format", "version", "namespace", "rootSha256", "projectionRootSha256", "legacyIdentitySha256",
              "projectionStoreIdentitySha256", "bridgeSha256")
    if (not _exact(identity, fields) or identity["format"] != FORMAT
            or type(identity["version"]) is not int or identity["version"] != 1
            or not _same(identity["namespace"], namespace)
            or identity["rootSha256"] != SHA(str(cstore.root).encode())
            or identity["projectionRootSha256"] != SHA(str(proot).encode())
            or any(not _hex(identity[k]) for k in fields if k.endswith("Sha256"))):
        _fail("invalid_local_identity")
    praw = cstore.read("frozen/" + identity["projectionStoreIdentitySha256"])
    pidentity = _json(praw)
    pfields = ("format", "version", "namespace", "rootSha256", "writerEpoch", "legacyIdentitySha256",
               "projectionIdentitySha256", "bridgeSha256")
    if (SHA(praw) != identity["projectionStoreIdentitySha256"] or not _exact(pidentity, pfields)
            or pidentity["format"] != PROJECTION_FORMAT or type(pidentity["version"]) is not int
            or pidentity["version"] != 1 or not _same(pidentity["namespace"], namespace)
            or pidentity["rootSha256"] != identity["projectionRootSha256"]
            or pidentity["bridgeSha256"] != identity["bridgeSha256"]
            or pidentity["legacyIdentitySha256"] != identity["legacyIdentitySha256"]
            or not _hex(pidentity["projectionIdentitySha256"])):
        _fail()
    content._uuid(pidentity["writerEpoch"])
    return identity, pidentity


def _bridge(legacy):
    return {"format": FORMAT + "-legacy-bridge", "version": 1,
        "legacyIdentitySha256": legacy["identitySha256"], "files": legacy["manifest"],
        "directories": legacy["directories"], "missingStates": legacy["missingStates"]}


def _bridge_from_frozen(cstore, identity):
    raw = cstore.read("frozen/" + identity["bridgeSha256"], EVIDENCE_BYTES)
    bridge = _json(raw)
    if (SHA(raw) != identity["bridgeSha256"] or not _exact(bridge, ("format", "version", "legacyIdentitySha256", "files", "directories", "missingStates"))
            or bridge["format"] != FORMAT + "-legacy-bridge" or type(bridge["version"]) is not int or bridge["version"] != 1
            or bridge["legacyIdentitySha256"] != identity["legacyIdentitySha256"]
            or not isinstance(bridge["files"], dict) or not isinstance(bridge["directories"], list)):
        _fail("bridge_conflict")
    return bridge


def _frozen_legacy(cstore, bridge):
    """Validate original v1 bytes through a virtual read-only frozen view."""
    class Frozen:
        budget = cstore.budget
        root = cstore.root
        controls, objects, control_limits, read_metadata = {}, {}, {}, {}
        dirs = {p: None for p in bridge["directories"]}
        def read(self, path, limit=CONTROL_BYTES):
            record = bridge["files"].get(path)
            if (not _exact(record, ("bytes", "sha256", "mode")) or type(record["bytes"]) is not int
                    or type(record["mode"]) is not int or record["mode"] != 0o600 or not _hex(record["sha256"]) or not 0 <= record["bytes"] <= limit):
                _fail("bridge_conflict")
            raw = cstore.read("frozen/" + record["sha256"], limit)
            if SHA(raw) != record["sha256"] or len(raw) != record["bytes"]:
                _fail("bridge_conflict")
            return raw
        @contextmanager
        def opened(self, path, limit):
            record = bridge["files"].get(path)
            if not record or record["bytes"] > limit:
                _fail("bridge_conflict")
            with cstore.opened("frozen/" + record["sha256"], limit) as fd:
                yield fd
        def exists(self, path):
            return path in bridge["files"] or path in self.dirs
        def verify(self):
            cstore.verify()
        def membership(self):
            # _legacy only needs the persisted mode and stable membership here.
            members = {("file", p): (None, None, None, r["mode"]) for p, r in bridge["files"].items()}
            return set(bridge["files"]), members
    legacy = _legacy(Frozen())
    if not _same(_bridge(legacy), bridge):
        _fail("bridge_conflict")
    return legacy


def _state(cstore, pstore, namespace):
    """Validate both full histories and ALL retained entries, including orphans."""
    cpaths = cstore.scan(); ppaths = pstore.scan()
    cstore.budget.reserve()
    for store in (cstore, pstore):
        if store.read(".keep", 0) != b"":
            _fail()
    identity, pidentity = _identity(cstore, pstore.root, namespace)
    bridge = _bridge_from_frozen(cstore, identity)
    legacy = _frozen_legacy(cstore, bridge)
    chead, cgen, expected_chain, plans = _validate_coordinator(cstore, identity, pidentity, legacy)
    active_sha = cgen["activeReservationSha256"]
    active = _plan(cstore, active_sha, identity) if active_sha else None
    phead, pchain = _chain(pstore, pidentity, coordinator=False)
    wanted = expected_chain + ([(active["proposedProjectionSha256"], active["projectionGeneration"])] if active and phead == active["proposedProjectionSha256"] else [])
    if not _same(pchain, wanted):
        _fail("outcome_unknown")
    if active and phead not in {active["expectedProjectionSha256"], active["proposedProjectionSha256"]}:
        _fail("outcome_unknown")
    if not active and phead != cgen["confirmedProjectionSha256"]:
        _fail("outcome_unknown")
    frozen = {identity["projectionStoreIdentitySha256"], identity["bridgeSha256"]}
    cexpected = {".keep", "lock", "identity.json", "authority/head"}
    pexpected = {".keep", "lock"}
    permitted = set(pexpected)
    expected_dirs = {"", "authority", "generations"}
    cchain = _chain(cstore, identity, coordinator=True)[1]
    cexpected |= {"generations/" + d + ".json" for d, _ in cchain}
    for digest in plans:
        plan = _plan(cstore, digest, identity)
        cexpected.add("plans/" + digest + ".json")
        frozen.update(r["sha256"] for r in plan["writes"].values())
        frozen.update(plan[n] for n in ("requestSha256", "evidenceSha256") if plan[n] is not None)
        permitted.update(plan["writes"])
        permitted.add("generations/" + plan["proposedProjectionSha256"] + ".json")
        if digest != active_sha or phead == plan["proposedProjectionSha256"]:
            pexpected.update(plan["writes"])
            pexpected.add("generations/" + plan["proposedProjectionSha256"] + ".json")
            _verify_effects(cstore, pstore, plan)
        else:
            for path, record in plan["writes"].items():
                if path in ppaths:
                    raw = pstore.read(path, EVIDENCE_BYTES)
                    if SHA(raw) != record["sha256"] or len(raw) != record["bytes"]:
                        _fail("outcome_unknown")
    cexpected.update("frozen/" + d for d in frozen)
    # Only the exact in-flight acknowledgement may be an unselected C generation.
    if active:
        ack = _ack_value((chead, cgen), active)
        ack_sha = SHA(RAW(ack))
        ack_path = "generations/" + ack_sha + ".json"
        if ack_path in cpaths:
            if cstore.read(ack_path) != RAW(ack):
                _fail("outcome_unknown")
            cexpected.add(ack_path)
        if "authority/.pending-head" in cpaths:
            if cstore.read("authority/.pending-head", HEAD_BYTES) != (ack_sha + "\n").encode():
                _fail("outcome_unknown")
            cexpected.add("authority/.pending-head")
        proposed_path = "generations/" + active["proposedProjectionSha256"] + ".json"
        if proposed_path in ppaths and pstore.read(proposed_path) != RAW(active["projectionGeneration"]):
            _fail("outcome_unknown")
        if "authority/.pending-head" in ppaths:
            if pstore.read("authority/.pending-head", HEAD_BYTES) != (active["proposedProjectionSha256"] + "\n").encode():
                _fail("outcome_unknown")
            permitted.add("authority/.pending-head")
    if phead is not None:
        pexpected.add("authority/head"); permitted.add("authority/head")
    if cpaths != cexpected or not pexpected <= ppaths or not ppaths <= permitted:
        _fail("outcome_unknown")
    # Empty unexpected directories are retained/charged and also block admission.
    for path in cexpected:
        parent = path.rpartition("/")[0]
        while parent:
            expected_dirs.add(parent); parent = parent.rpartition("/")[0]
    if set(cstore.dirs) != expected_dirs | {"plans", "frozen"}:
        _fail("outcome_unknown")
    pdirs = {"", "authority", "generations"}
    for path in permitted:
        parent = path.rpartition("/")[0]
        while parent:
            pdirs.add(parent); parent = parent.rpartition("/")[0]
    for digest in plans:
        for directory in _plan(cstore, digest, identity)["directories"]:
            parent = directory
            while parent:
                pdirs.add(parent); parent = parent.rpartition("/")[0]
    if not set(pstore.dirs) <= pdirs:
        _fail("outcome_unknown")
    bases = {}
    if phead is not None:
        pgen = pchain[-1][1]
        bases = {d: _base(pstore, d, pidentity) for d in pgen["bases"]}
        for _, generation in pchain:
            for d, summary in generation["bases"].items():
                if d not in bases or not _same(summary, _base_summary(bases[d])):
                    _fail()
            for key, entry in generation["keys"].items():
                _validate_key(cstore, pstore, identity, pidentity, key, entry, bases, legacy)
    else:
        pgen = None
    return identity, pidentity, chead, cgen, phead, pgen, bases, legacy


def _claim(pidentity, key, operation, fingerprint, base, before, after, tools, no_change, request_sha, evidence_sha):
    result = bounded._claim(SHA(RAW(pidentity)), pidentity, key, operation, fingerprint, base, before, after, tools, no_change)
    return {**result, "format": PROJECTION_FORMAT, "version": 1,
            "requestSha256": request_sha, "evidenceSha256": evidence_sha}


def _candidate(base, claim_sha, target, after):
    blob, _ = _object_bytes("blob", after)
    entries = [{**e, "blob": blob, "bytes": len(after), "sha256": SHA(after)} if e["path"] == target else e for e in base["entries"]]
    tree, trees = content._trees(entries)
    commit = (b"tree " + tree.encode() + b"\nparent " + base["mapping"]["candidateBaseRevision"].encode()
        + b"\nauthor ATRL local candidate <candidate@example.invalid> 946684800 +0000"
        + b"\ncommitter ATRL local candidate <candidate@example.invalid> 946684800 +0000\n\n"
        + RAW({"format": PROJECTION_FORMAT, "claimSha256": claim_sha}))
    revision, _ = _object_bytes("commit", commit)
    return entries, tree, trees, revision, commit, blob


def _receipt(claim_sha, base, target, mode, before, after, entries, tree, revision):
    return {"format": PROJECTION_FORMAT, "version": 1, "claimSha256": claim_sha,
        "target": target, "mode": mode, "candidateBaseRevision": base["mapping"]["candidateBaseRevision"],
        "candidateRevision": revision, "candidateTree": tree, "beforeSha256": before,
        "afterSha256": after, "selectedInventorySha256": SHA(RAW(entries))}


def _validate_key(cstore, pstore, identity, pidentity, key, entry, bases, legacy):
    _valid_entry(key, entry)
    if entry["baseDigest"] not in bases:
        _fail()
    if entry["recordKind"] == "legacy_no_change":
        if not _same(legacy["keys"].get(key), entry):
            _fail("bridge_conflict")
        return
    raw = pstore.read("claims/" + entry["claimSha256"] + ".json")
    claim = _json(raw)
    if SHA(raw) != entry["claimSha256"] or not _hex(claim.get("requestSha256")) or not _hex(claim.get("evidenceSha256")):
        _fail()
    payload = cstore.read("frozen/" + claim["requestSha256"], REQUEST_BYTES)
    request = admin_requests._FrozenRequest(payload).value()
    _, actual_key, operation = jobs._key(identity["namespace"], request)
    base = bases[entry["baseDigest"]]
    target, reg, _, merged, before, after, unchanged = bounded._registration(pstore, base, request)
    evidence_raw = cstore.read("frozen/" + claim["evidenceSha256"], EVIDENCE_BYTES)
    evidence = _json(evidence_raw)
    if (SHA(payload) != claim["requestSha256"] or SHA(evidence_raw) != claim["evidenceSha256"]
            or not _exact(evidence, ("format", "version", "provenance", "writerToolCodeSha256"))
            or evidence["format"] != FORMAT + "-private-evidence" or type(evidence["version"]) is not int or evidence["version"] != 1
            or not _same(evidence["provenance"], base["intent"]["provenance"])
            or not _same(evidence["writerToolCodeSha256"], claim.get("writerToolCodeSha256"))
            or actual_key != key or operation != entry["operationId"]
            or admin_requests.request_fingerprint(request) != entry["requestFingerprint"]):
        _fail()
    tools = claim.get("writerToolCodeSha256")
    expected_tools = content._tool_paths() | {"scripts/admin_projection_jobs.py", "scripts/admin_projection_authority.py",
                                           "scripts/admin_projection_journal_v2.py", "scripts/admin_local_coordinator.py"}
    if not isinstance(tools, dict) or set(tools) != expected_tools or any(not _hex(v) for v in tools.values()):
        _fail()
    expected = _claim(pidentity, key, operation, entry["requestFingerprint"], base, SHA(before), SHA(after),
                      tools, unchanged, SHA(payload), SHA(evidence_raw))
    if not _same(claim, expected) or (entry["recordKind"] == "local_no_change") is not unchanged:
        _fail()
    bounded._historical_after(merged)
    if unchanged:
        if entry["phase"] != "no_change" or entry["receiptSha256"] is not None:
            _fail()
    elif entry["phase"] == "completed":
        entries, tree, trees, revision, commit, blob = _candidate(base, entry["claimSha256"], target, after)
        receipt = _receipt(entry["claimSha256"], base, target, reg["mode"], SHA(before), SHA(after), entries, tree, revision)
        receipt_raw = pstore.read("receipts/" + entry["receiptSha256"] + ".json")
        if SHA(receipt_raw) != entry["receiptSha256"] or receipt_raw != RAW(receipt):
            _fail()
        for oid, data, kind in [(blob, after, "blob"), *[(o, r, "tree") for o, r in trees], (revision, commit, "commit")]:
            obj = _object(pstore, oid)
            if obj["kind"] != kind or obj["raw"] != data:
                _fail()
    elif entry["phase"] != "claimed":
        _fail()


def _paths(coordinator_root, projection_root, readonly):
    croot, proot = map(intake._safe, (coordinator_root, projection_root))
    others = [intake._safe(p) for p in readonly if p is not None]
    for root in (croot, proot):
        for other in [proot if root == croot else croot, *others]:
            if root == other or root in other.parents or other in root.parents:
                _fail("invalid_arguments")
        parent = root.parent.stat()
        if not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.geteuid() or parent.st_mode & 0o022:
            _fail("invalid_local_identity")
        # A new store must be outside every containing Git worktree, even when
        # the caller forgot to name that worktree among the read-only inputs.
        if any((p / ".git").exists() or ((p / "HEAD").is_file() and (p / "objects").is_dir()
                   and (p / "config").is_file()) for p in (root.parent, *root.parent.parents)):
            _fail("invalid_arguments")
    return croot, proot


def _bootstrap(cstore, pstore, namespace, original, verify, preflight):
    legacy = _legacy(original)
    if not _same(legacy, preflight):
        _fail("observation_changed")
    if not _same(legacy["identity"]["namespace"], namespace):
        _fail("bridge_conflict")
    bridge = _bridge(legacy)
    pidentity = {"format": PROJECTION_FORMAT, "version": 1, "namespace": namespace,
        "rootSha256": SHA(str(pstore.root).encode()), "writerEpoch": legacy["identity"]["writerEpoch"],
        "legacyIdentitySha256": legacy["identitySha256"],
        "projectionIdentitySha256": legacy["identity"]["projectionIdentitySha256"], "bridgeSha256": SHA(RAW(bridge))}
    identity = {"format": FORMAT, "version": 1, "namespace": namespace,
        "rootSha256": SHA(str(cstore.root).encode()), "projectionRootSha256": SHA(str(pstore.root).encode()),
        "legacyIdentitySha256": legacy["identitySha256"], "projectionStoreIdentitySha256": SHA(RAW(pidentity)),
        "bridgeSha256": pidentity["bridgeSha256"]}
    writes = {"identity.json": RAW(pidentity), "bridge.json": RAW(bridge), "git/config": CONFIG,
              "git/HEAD": b"ref: refs/heads/local-candidate-unset\n"}
    writes.update({"legacy/" + n: raw for n, raw in legacy["files"].items()})
    bases = {}
    for digest, base in legacy["bases"].items():
        base = {**base, "raws": {n: legacy["files"]["bases/" + digest + "/" + n + ".json"] for n in ("identity", "intent", "mapping", "success")}}
        extra, summary = _base_writes(digest, base, original)
        writes.update(extra); bases[digest] = summary
    _install(cstore, "identity.json", RAW(identity))
    proposed = _pgen(pidentity, bases=bases, keys=legacy["keys"])
    directories = ["legacy", *["legacy/" + p for p in legacy["directories"] if p], "git", "git/objects", "bases", "claims", "receipts"]
    plan_sha, plan = _prepare_plan(cstore, pstore, identity, "init", None, proposed, writes, directories=directories)
    def final():
        verify()
        if not _same(_legacy(original), legacy):
            _fail("observation_changed")
    final()
    _transaction(cstore, pstore, identity, None, plan_sha, plan, verify=final)


def _stage(cstore, pstore, state, import_root, digest, stack, verify):
    identity, pidentity, chead, cgen, phead, pgen, bases, _ = state
    if not _hex(digest):
        _fail("invalid_arguments")
    if digest in bases:
        return _report("base_staged_local", chead, phead, replay=True, projectionDigest=digest)
    if len(bases) >= MAX_BASES:
        _fail("base_limit")
    if import_root is None:
        _fail("invalid_arguments")
    original = stack.enter_context(_Store(import_root, cstore.budget, owned=False))
    stack.enter_context(content._locked(original))
    _, original_sha = content._store_identity(original, identity["namespace"]["repositoryId"], identity["namespace"]["principal"])
    if original_sha != pidentity["projectionIdentitySha256"]:
        _fail("bridge_conflict")
    base = _base(original, digest, pidentity, imported=True)
    writes, summary = _base_writes(digest, base, original)
    proposed = _pgen(pidentity, (phead, pgen), bases={**pgen["bases"], digest: summary})
    def final():
        verify()
        if not _same(_base(original, digest, pidentity, imported=True), base):
            _fail("observation_changed")
    final()
    plan_sha, plan = _prepare_plan(cstore, pstore, identity, "stage", phead, proposed, writes)
    chead, _, phead, _ = _transaction(cstore, pstore, identity, (chead, cgen), plan_sha, plan, verify=final)
    return _report("base_staged_local", chead, phead, replay=False, projectionDigest=digest)


def _request(request_path, budget):
    if request_path is None:
        _fail("invalid_arguments")
    path = intake._safe(request_path)
    payload = intake._control(path, REQUEST_BYTES, budget=content._SourceBudget(budget))
    return path, admin_requests._FrozenRequest(payload)


def _result(cstore, pstore, state, request, *, replay):
    identity, _, chead, _, phead, pgen, bases, legacy = state
    _, key, _ = jobs._key(identity["namespace"], request)
    entry = state[3]["keys"].get(key)
    if not entry:
        _fail("invalid_request")
    if pgen is None or not _same(pgen["keys"].get(key), entry) or entry["phase"] == "reserved":
        _fail("outcome_unknown")
    if entry["requestFingerprint"] != admin_requests.request_fingerprint(request):
        _fail("idempotency_conflict")
    if entry["phase"] == "claimed":
        _fail("outcome_unknown")
    bounded._registration(pstore, bases[entry["baseDigest"]], request)
    revision = None
    if entry["receiptSha256"]:
        revision = _json(pstore.read("receipts/" + entry["receiptSha256"] + ".json"))["candidateRevision"]
    return _report("no_change_local" if entry["phase"] == "no_change" else "candidate_saved_local",
        chead, phead, replay=replay, operationId=entry["operationId"], candidateRevision=revision,
        receiptSha256=entry["receiptSha256"], sourceAdvanced=None)


def _complete(cstore, pstore, state, key, payload, evidence_raw, verify):
    identity, pidentity, chead, cgen, phead, pgen, bases, _ = state
    entry = pgen["keys"][key]
    request = admin_requests._FrozenRequest(payload).value()
    base = bases[entry["baseDigest"]]
    target, reg, _, _, before, after, unchanged = bounded._registration(pstore, base, request)
    if unchanged or entry["phase"] != "claimed":
        _fail()
    entries, tree, trees, revision, commit, blob = _candidate(base, entry["claimSha256"], target, after)
    writes = {}
    for oid, raw, kind in [(blob, after, "blob"), *[(o, r, "tree") for o, r in trees], (revision, commit, "commit")]:
        actual, compressed = _object_bytes(kind, raw)
        if actual != oid:
            _fail()
        writes[content._object_path(oid)] = compressed
    receipt = _receipt(entry["claimSha256"], base, target, reg["mode"], SHA(before), SHA(after), entries, tree, revision)
    receipt_sha = SHA(RAW(receipt))
    writes["receipts/" + receipt_sha + ".json"] = RAW(receipt)
    _retain(writes)
    proposed = _pgen(pidentity, (phead, pgen), keys={**pgen["keys"], key: {**entry, "phase": "completed", "receiptSha256": receipt_sha}})
    plan_sha, plan = _prepare_plan(cstore, pstore, identity, "complete", phead, proposed, writes, key=key, request=payload, evidence=evidence_raw)
    _transaction(cstore, pstore, identity, (chead, cgen), plan_sha, plan, verify=verify)


def _apply(cstore, pstore, state, request_path, source_root, baseline, tools, verify, *, replay_only=False,
           source_check=None):
    identity, pidentity, chead, cgen, phead, pgen, bases, _ = state
    path, frozen = _request(request_path, cstore.budget)
    request = frozen.value()
    _, key, operation = jobs._key(identity["namespace"], request)
    fingerprint = admin_requests.request_fingerprint(request)
    entry = cgen["keys"].get(key)
    if entry:
        if entry["requestFingerprint"] != fingerprint:
            _fail("idempotency_conflict")
        if entry["phase"] == "reserved":
            _fail("reservation_active")
        if entry["phase"] != "claimed":
            return _result(cstore, pstore, state, request, replay=True)
        # A durable claim is resumed only through the explicit same-operation
        # reconcile boundary; apply/replay never manufacture another reservation.
        _fail("outcome_unknown")
    if replay_only:
        _fail("invalid_request")
    if cgen["activeReservationSha256"] is not None:
        _fail("reservation_active")
    if pgen is None:
        _fail("reservation_active")
    if len(cgen["keys"]) >= MAX_KEYS:
        _fail("key_limit")
    if source_root is None or baseline is None:
        _fail("invalid_arguments")
    source_budget = content._SourceBudget(cstore.budget)
    importer_tools = content._tool_hashes(budget=source_budget)
    descriptor, source, tracker, source_code = intake._collect_intake(intake._safe(source_root), path,
        intake._safe(baseline), source_budget, frozen_request=frozen)
    if source_check is not None:
        source_check(source)
    # Discover and exclude the actual common Git dir before ANY new-store write.
    for root in (cstore.root, pstore.root):
        jobs._separate(root, source.common, source.gitdir)
    if content._common(source) != _json(state[7]["files"]["projection-identity.json"])["sourceCommon"]:
        _fail("source_conflict")
    provenance = {k: v for k, v in descriptor.items() if k not in {"checkedAt", "observedReadBytes"}}
    matching = [d for d, base in bases.items() if _same(base["intent"]["provenance"], provenance)]
    if len(matching) != 1:
        _fail("projection_not_staged")
    digest = matching[0]; base = bases[digest]
    if not _same(importer_tools, base["intent"]["importerCodeSha256"]):
        _fail("observation_changed")
    target, reg, _, merged, before, after, unchanged = bounded._registration(pstore, base, request)
    validate_review_registration(merged, request["sourceId"] + ".json", PublicReview, PublicTranslation, PublicAgent)
    evidence_raw = RAW({"format": FORMAT + "-private-evidence", "version": 1,
                        "provenance": provenance, "writerToolCodeSha256": tools})
    claim = _claim(pidentity, key, operation, fingerprint, base, SHA(before), SHA(after), tools, unchanged,
                   SHA(frozen.payload), SHA(evidence_raw))
    claim_sha = SHA(RAW(claim))
    entry = _entry("local_no_change" if unchanged else "local_changed", "no_change" if unchanged else "claimed",
                   operation, fingerprint, digest, claim_sha, None)
    proposed = _pgen(pidentity, (phead, pgen), keys={**pgen["keys"], key: entry})
    def final():
        verify()
        content._final_source(source, tracker, source_code, importer_tools, cstore.budget)
        if source_check is not None:
            source_check(source)
        if intake._control(path, REQUEST_BYTES, budget=source_budget) != frozen.payload:
            _fail("observation_changed")
    final(); _checkpoint("before_claim_reserve"); final()
    plan_sha, plan = _prepare_plan(cstore, pstore, identity, "no_change" if unchanged else "claim", phead, proposed,
        {"claims/" + claim_sha + ".json": RAW(claim)}, key=key, request=frozen.payload, evidence=evidence_raw)
    _transaction(cstore, pstore, identity, (chead, cgen), plan_sha, plan, verify=final)
    state = _state(cstore, pstore, identity["namespace"])
    _checkpoint("after_claim_ack")
    if not unchanged:
        _complete(cstore, pstore, state, key, frozen.payload, evidence_raw, final)
    state = _state(cstore, pstore, identity["namespace"])
    return _result(cstore, pstore, state, request, replay=False)


def _reconcile(cstore, pstore, state, reservation_sha, request_path, verify):
    identity, pidentity, chead, cgen, phead, pgen, bases, legacy = state
    if not _hex(reservation_sha):
        _fail("reservation_mismatch")
    if cgen["activeReservationSha256"] is None:
        # A claim whose first transaction was acknowledged can only continue
        # using that exact claim reservation and its frozen original inputs.
        plan = _plan(cstore, reservation_sha, identity)
        if plan["kind"] != "claim" or plan["keyHash"] not in cgen["keys"]:
            _fail("reservation_mismatch")
        key = plan["keyHash"]
        payload = cstore.read("frozen/" + plan["requestSha256"], REQUEST_BYTES)
        if request_path is not None and _request(request_path, cstore.budget)[1].payload != payload:
            _fail("reservation_mismatch")
        if cgen["keys"][key]["phase"] != "claimed":
            return _result(cstore, pstore, state, admin_requests._FrozenRequest(payload).value(), replay=True)
        # Historical same-operation completion needs no fresh source permission.
        _complete(cstore, pstore, state, key, payload,
                  cstore.read("frozen/" + plan["evidenceSha256"], EVIDENCE_BYTES), verify)
        return _result(cstore, pstore, _state(cstore, pstore, identity["namespace"]),
                       admin_requests._FrozenRequest(payload).value(), replay=False)
    if cgen["activeReservationSha256"] != reservation_sha:
        _fail("reservation_mismatch")
    plan = _plan(cstore, reservation_sha, identity)
    if request_path is not None:
        if plan["requestSha256"] is None or SHA(_request(request_path, cstore.budget)[1].payload) != plan["requestSha256"]:
            _fail("reservation_mismatch")
    verify()
    if phead == plan["expectedProjectionSha256"]:
        _effects(cstore, pstore, plan)
        _advance(pstore, plan["projectionGeneration"], phead, coordinator=False, verify=verify)
    elif phead != plan["proposedProjectionSha256"]:
        _fail("outcome_unknown")
    _verify_effects(cstore, pstore, plan)
    # Validate candidate objects/receipt before acknowledging a head installed
    # during an earlier call. An unvalidated sequence number is never enough.
    _state(cstore, pstore, identity["namespace"])
    ack = _ack_value((chead, cgen), plan)
    _advance(cstore, ack, chead, coordinator=True, verify=verify)
    state = _state(cstore, pstore, identity["namespace"])
    if plan["kind"] == "claim":
        payload = cstore.read("frozen/" + plan["requestSha256"], REQUEST_BYTES)
        _complete(cstore, pstore, state, plan["keyHash"], payload,
                  cstore.read("frozen/" + plan["evidenceSha256"], EVIDENCE_BYTES), verify)
        state = _state(cstore, pstore, identity["namespace"])
    if plan["keyHash"] is not None:
        payload = cstore.read("frozen/" + plan["requestSha256"], REQUEST_BYTES)
        return _result(cstore, pstore, state, admin_requests._FrozenRequest(payload).value(), replay=False)
    return _report("initialized_local" if plan["kind"] == "init" else "base_staged_local", state[2], state[4], replay=False)


def _report(status, chead, phead, **fields):
    return {"schemaVersion": 1, "ok": True, "status": status, "coordinatorHeadSha256": chead,
            "projectionHeadSha256": phead, "continuityEstablished": False, "limits": list(LIMITS), **fields}


def _execute(action, coordinator_root, projection_root, repository_id, principal, *, legacy_root=None,
             import_root=None, source_root=None, baseline_snapshot=None, request_path=None,
             digest=None, reservation_sha256=None, budget=None):
    if action not in {"init", "stage", "apply", "reconcile", "replay"}:
        _fail("invalid_arguments")
    budget = _Budget() if budget is None else budget
    namespace = content._operator(repository_id, principal)
    readonly = [legacy_root, import_root, source_root, baseline_snapshot, request_path]
    croot, proot = _paths(coordinator_root, projection_root, readonly)
    tools, verify = _codes(budget)
    arguments = {"coordinator": croot, "projection": proot, "legacy": legacy_root,
                 "imports": import_root, "source": source_root, "baseline": baseline_snapshot}
    with jobs._entry_gate(namespace, budget, arguments, tools) as entry:
        def verified():
            verify()
            entry.verify()
        result = _execute_gated(action, croot, proot, namespace, legacy_root=legacy_root,
            import_root=import_root, source_root=source_root, baseline_snapshot=baseline_snapshot,
            request_path=request_path, digest=digest, reservation_sha256=reservation_sha256,
            budget=budget, tools=tools, verify=verified, entry=entry)
    # The namespace gate's parent/binding/lock/control descriptor cleanup can
    # itself cross the deadline. API success is consumed only after all of it.
    budget.check()
    return result


def _execute_gated(action, croot, proot, namespace, *, legacy_root, import_root,
                   source_root, baseline_snapshot, request_path, digest,
                   reservation_sha256, budget, tools, verify, entry):
    creating = action == "init"
    if creating and (croot.exists() or proot.exists()):
        _fail("outcome_unknown")
    if not creating and (not croot.exists() or not proot.exists()):
        _fail("outcome_unknown")
    if creating and (legacy_root is None or source_root is None):
        _fail("invalid_arguments")
    preflight = None
    if creating:
        source = intake._GitSource(intake._safe(source_root), content._SourceBudget(budget))
        entry.source(source)
        previous_verify = verify
        def verify():
            previous_verify()
            source.guard()
            entry.source(source)
        for root in (croot, proot):
            jobs._separate(root, source.common, source.gitdir)
        # Unlocked preflight writes nothing. The complete bytes are compared
        # again under C -> P -> legacy locks before bootstrap reservation.
        with _Store(legacy_root, budget, owned=False) as original:
            preflight = _legacy(original)
        entry.legacy(preflight)
        if (not _same(preflight["identity"]["namespace"], namespace)
                or not _same(_json(preflight["files"]["projection-identity.json"])["sourceCommon"], content._common(source))):
            _fail("bridge_conflict")
        verify(); source.guard()
    with ExitStack() as stack:
        # Fixed lock order: coordinator -> projection -> necessary v1 reader.
        if creating:
            budget.durable_attempted = True
        cstore = stack.enter_context(_Store(croot, budget, create=creating))
        if creating:
            os.fsync(cstore.anchors[-1][0])
            cstore.write(".keep", b""); cstore.write("lock", b"")
            for directory in ("authority", "generations", "plans", "frozen"):
                cstore.directory(directory, create=True)
        stack.enter_context(content._locked(cstore))
        pstore = stack.enter_context(_Store(proot, budget, create=creating))
        if creating:
            os.fsync(pstore.anchors[-1][0])
            pstore.write(".keep", b""); pstore.write("lock", b"")
            for directory in ("authority", "generations"):
                pstore.directory(directory, create=True)
        stack.enter_context(content._locked(pstore))
        cstore.scan(); pstore.scan(); budget.reserve()
        if creating:
            original = stack.enter_context(_Store(legacy_root, budget, owned=False))
            stack.enter_context(content._locked(original))
            _bootstrap(cstore, pstore, namespace, original, verify, preflight)
            state = _state(cstore, pstore, namespace)
            entry.legacy(state[7])
            result = _report("initialized_local", state[2], state[4], replay=False)
        else:
            state = _state(cstore, pstore, namespace)
            entry.legacy(state[7])
            _checkpoint("after_authority")
            if action == "reconcile":
                result = _reconcile(cstore, pstore, state, reservation_sha256, request_path, verify)
            elif action in {"apply", "replay"}:
                result = _apply(cstore, pstore, state, request_path, source_root, baseline_snapshot, tools, verify,
                                replay_only=action == "replay", source_check=entry.source)
            elif state[3]["activeReservationSha256"] is not None:
                _fail("reservation_active")
            else:
                result = _stage(cstore, pstore, state, import_root, digest, stack, verify)
        _state(cstore, pstore, namespace)
        verify()
        _checkpoint("before_lock_exit")
    _checkpoint("after_lock_exit")
    budget.check()
    if len(RAW(result)) > MAX_STDOUT_BYTES:
        _fail("stdout_limit")
    return result


def execute(action, coordinator_root, projection_root, repository_id, principal, **kwargs):
    """Explicit trusted-local Python API; never interprets request actor/paths.

    init requires a complete selected legacy_root. stage requires import_root
    and digest. apply requires request_path, source_root and baseline_snapshot.
    replay reads completed history before consulting any current source.
    reconcile requires the exact reservation_sha256, including for an already
    acknowledged changed claim. No ordinary call implicitly reconciles unknown.
    """
    budget = _Budget()
    try:
        return _execute(action, coordinator_root, projection_root, repository_id, principal, budget=budget, **kwargs)
    except BaseException as error:
        code = "outcome_unknown" if budget.durable_attempted or budget.head_attempted else getattr(error, "code", "outcome_unknown")
        raise LocalError(code) from None


class _Output(bounded._Output):
    """Bounded pipe/TTY output with actual counts and exit-status semantics."""


def run(action, coordinator_root, projection_root, repository_id, principal, **kwargs):
    """Optional explicit driver for a trusted caller. No argv/HTTP activation.

    Consumers must also require exit status zero. A partial stdout/EPIPE/close
    failure never revokes durable admission and must be queried with the SAME
    key/reservation. No request bytes or native exceptions are emitted.
    """
    budget, output, code = _Budget(), None, 1
    try:
        output = _Output(budget)
        try:
            result = _execute(action, coordinator_root, projection_root, repository_id, principal, budget=budget, **kwargs)
        except BaseException as error:
            reason = "outcome_unknown" if budget.durable_attempted or budget.head_attempted else getattr(error, "code", "outcome_unknown")
            result = {"schemaVersion": 1, "ok": False, "status": "local_refused", "reason": reason if reason in REASONS else "outcome_unknown",
                      "continuityEstablished": False, "limits": list(LIMITS)}
        result["exitStatusRequired"] = True
        result["accounting"] = {"preStdoutReadPayloadBytes": budget.read_bytes,
            "preStdoutWritePayloadBytes": budget.write_bytes, "notPhysicalOrKernelIO": True}
        output.emit(result)
        code = 0 if result["ok"] else 1
    except BaseException:
        code = 1
    finally:
        if output is not None:
            try:
                output.close()
            except BaseException:
                code = 1
    return code
