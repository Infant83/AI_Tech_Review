"""Experimental synthetic-only journal writer; no CLI or operational authority.

A single FD-relative head selects a finite immutable generation chain.  The
fixed external genesis anchor does NOT establish subsequent history continuity.
Only Python writes mutate the owned synthetic store. Source Git is read-only.
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import zlib

from scripts import admin_candidate_import as projection
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_requests, admin_source_intake as intake
from scripts import admin_request_jobs as synthetic
from scripts.admin_inventory import PublicReview, PublicTranslation, PublicAgent
from scripts.review_registry import validate_review_registration

FORMAT = "atrl-admin-b2b2-journal-v2-synthetic"
MAX_KEYS, MAX_BASES, MAX_GENERATIONS = 8, 4, 21
CONTROL_BYTES, EVIDENCE_BYTES, HEAD_BYTES = 65536, 4 * 1024 * 1024, 65
MAX_SELECTED_FILES, MAX_SELECTED_BYTES = 128, 4 * 1024 * 1024
MAX_OBJECT_BYTES = 1024 * 1024
MAX_STORE_BYTES, MAX_STORE_FILES = 64 * 1024 * 1024, 2048
MAX_READ_BYTES, MAX_WRITE_BYTES = 128 * 1024 * 1024, 64 * 1024 * 1024
TOTAL_SECONDS, MAX_STDOUT_BYTES = 180, 16384
RAW, SHA = projection._raw, projection._sha
HEX64, HEX40 = projection.HEX64, projection.HEX40
LIMITS = ["synthetic_only", "current_present_chain_consistency_only",
          "fixed_genesis_not_latest_high_water", "rollback_not_detected",
          "never_accepted_not_established", "not_operational_acceptance",
          "native_two_ref_gate_unfulfilled", "not_source_writer", "not_published",
          "not_authorization", "not_atomic_source_snapshot", "no_power_loss_guarantee"]
REASONS = frozenset({"invalid_request", "synthetic_only", "store_inconsistent",
                     "outcome_unknown", "observation_changed", "anchor_mismatch",
                     "bridge_conflict", "idempotency_conflict", "source_conflict",
                     "projection_not_staged", "projection_not_attested", "key_limit",
                     "base_limit", "generation_limit", "store_limit", "job_limit",
                     "job_timeout", "control_limit", "unsupported_output", "stdout_limit"})


class JournalError(ValueError):
    def __init__(self, code):
        self.code = code if code in REASONS else "outcome_unknown"
        super().__init__("Synthetic journal refused (" + self.code + ").")


def _checkpoint(stage):
    """Own-fixture fault hooks only; no runtime fault-injection input."""


def _json(raw):
    try:
        return projection._json(raw)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise JournalError("store_inconsistent") from None


def _exact(value, keys):
    return isinstance(value, dict) and set(value) == set(keys)


def _hex(value, pattern=HEX64):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


class _Budget:
    def __init__(self):
        self.deadline = time.monotonic() + TOTAL_SECONDS
        self.read_bytes = self.write_bytes = 0
        self.head_attempted = False
        self.durable_attempted = False

    def check(self, read=0, write=0):
        if any(type(n) is not int or n < 0 for n in (read, write)):
            raise JournalError("job_limit")
        self.read_bytes += read
        self.write_bytes += write
        if self.read_bytes > MAX_READ_BYTES or self.write_bytes > MAX_WRITE_BYTES:
            raise JournalError("job_limit")
        if time.monotonic() > self.deadline:
            raise JournalError("job_timeout")

    def read_size(self, maximum):
        self.check()
        return min(maximum, MAX_READ_BYTES + 1 - self.read_bytes)


class _Store(authority._Store):
    """FD-anchored storage; reserve before syscall, charge returned counts."""
    def __init__(self, root, budget, *, create=False):
        self.controls, self.objects, self.control_limits, self.read_metadata = {}, {}, {}, {}
        projection._Store.__init__(self, root, budget, create=create)

    def reserve(self, amount, files=0):
        self.budget.check()
        if (self.bytes + amount > MAX_STORE_BYTES or self.files + files > MAX_STORE_FILES
                or self.bytes < 0 or self.files < 0):
            raise JournalError("store_limit")
        if self.budget.write_bytes + amount > MAX_WRITE_BYTES:
            raise JournalError("job_limit")

    def directory(self, path, *, create=False):
        if create and path not in self.dirs:
            self.budget.durable_attempted = True
        return projection._Store.directory(self, path, create=create)

    @contextmanager
    def opened(self, path, limit):
        with super().opened(path, limit) as fd:
            previous = self.read_metadata.get(path)
            if previous is not None and authority._metadata(os.fstat(fd)) != previous:
                raise JournalError("observation_changed")
            yield fd

    @contextmanager
    def new(self, path, maximum):
        parent, _, name = path.rpartition("/")
        directory = self.directory(parent)
        self.reserve(maximum, 1)
        self.verify()
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
                     | getattr(os, "O_CLOEXEC", 0), 0o600, dir_fd=directory)
        self.files += 1
        self.budget.durable_attempted = True
        identity, written = os.fstat(fd), 0
        def write(raw):
            nonlocal written
            view = memoryview(raw)
            if written + len(view) > maximum:
                raise JournalError("job_limit")
            while view:
                self.reserve(len(view))
                self.verify()
                count = os.write(fd, view)
                if type(count) is not int or not 0 < count <= len(view):
                    raise JournalError("outcome_unknown")
                written += count
                self.bytes += count
                self.budget.check(write=count)
                view = view[count:]
                current = os.stat(name, dir_fd=directory, follow_symlinks=False)
                held = os.fstat(fd)
                if (self._identity(current) != self._identity(identity)
                        or self._identity(held) != self._identity(identity)
                        or current.st_nlink != 1 or held.st_nlink != 1
                        or current.st_uid != os.geteuid()
                        or stat.S_IMODE(current.st_mode) != 0o600):
                    raise JournalError("observation_changed")
        try:
            yield write
            os.fsync(fd)
            self.verify()
            os.fsync(directory)
        finally:
            os.close(fd)

    def write(self, path, raw):
        if len(raw) > CONTROL_BYTES:
            raise JournalError("control_limit")
        with self.new(path, len(raw)) as write:
            write(raw)

    def evidence(self, path, raw):
        if len(raw) > EVIDENCE_BYTES:
            raise JournalError("control_limit")
        with self.new(path, len(raw)) as write:
            write(raw)

    def close(self):
        failure = None
        try:
            if self.dirs:
                self.verify()
        except BaseException as error:
            failure = error
        for fd, _ in reversed(list(self.dirs.values())):
            try:
                os.close(fd)
            except OSError as error:
                failure = failure or error
        for fd, _, _ in reversed(self.anchors):
            try:
                os.close(fd)
            except OSError as error:
                failure = failure or error
        self.dirs, self.anchors = {}, []
        if failure:
            raise failure


def _control(path, budget, maximum=CONTROL_BYTES):
    return intake._control(path, maximum, budget=projection._SourceBudget(budget))


def _fixture(path, budget):
    path = intake._safe(path)
    marker_raw = _control(path / "sandbox.json", budget)
    marker = _json(marker_raw)
    if (not _exact(marker, ("format", "version", "sandboxId", "principal", "sourceId", "rootSha256"))
            or marker["format"] != synthetic.FORMAT or type(marker["version"]) is not int
            or marker["version"] != 1 or marker["principal"] != "trusted-local-synthetic"
            or marker["sourceId"] != synthetic.FOLDER or marker["rootSha256"] != SHA(str(path).encode())
            or not (path / ".keep").is_file() or not (path.parent / ".keep").is_file()):
        raise JournalError("synthetic_only")
    projection._uuid(marker["sandboxId"])
    return path, marker, marker_raw


def _locations(fixture):
    parent = fixture.parent
    return {"writer": parent / "writer-v2", "legacy": parent / "writer-v1",
            "projection": parent / "projection-v1", "anchor": parent / "v2-anchor.json",
            "source": fixture / "repo"}


@contextmanager
def _codes(budget):
    path = Path(__file__).resolve()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0))
    initial = authority._metadata(os.fstat(fd))
    def read():
        if initial[2] != stat.S_IFREG or initial[4] != os.geteuid() or initial[5] != 1 or initial[6] > CONTROL_BYTES:
            raise JournalError("control_limit")
        raw, offset = bytearray(), 0
        while True:
            chunk = os.pread(fd, budget.read_size(min(65536, CONTROL_BYTES + 1 - offset)), offset)
            budget.check(read=len(chunk))
            if not chunk:
                break
            raw.extend(chunk); offset += len(chunk)
            if offset > CONTROL_BYTES:
                raise JournalError("control_limit")
        if (len(raw) != initial[6] or authority._metadata(os.fstat(fd)) != initial
                or authority._metadata(os.stat(path, follow_symlinks=False)) != initial):
            raise JournalError("observation_changed")
        return SHA(bytes(raw))
    def helpers():
        value = projection._tool_hashes(budget=projection._SourceBudget(budget))
        for name in ("admin_projection_jobs.py", "admin_projection_authority.py"):
            source = Path(__file__).with_name(name)
            value["scripts/" + name] = SHA(intake._tool_bytes(source, projection._SourceBudget(budget)))
        return value
    try:
        own, other = read(), helpers()
        value = {**other, "scripts/admin_projection_journal_v2.py": own}
        def verify():
            if read() != own or helpers() != other:
                raise JournalError("observation_changed")
        yield value, verify
        verify()
    finally:
        os.close(fd)
    budget.check()


class _LegacyStore(authority._Store):
    close = _Store.close

    def reserve(self, amount, files=0):
        self.budget.check()
        if self.bytes + amount > MAX_STORE_BYTES or self.files + files > MAX_STORE_FILES:
            raise JournalError("store_limit")

    @contextmanager
    def opened(self, path, limit):
        with super().opened(path, limit) as fd:
            previous = self.read_metadata.get(path)
            if previous is not None and authority._metadata(os.fstat(fd)) != previous:
                raise JournalError("observation_changed")
            yield fd


def _read_v1(root, budget, *, locked=False):
    """Return a full frozen byte inventory, not the closed V/Q capability."""
    with _LegacyStore(root, budget) as store:
        manager = projection._locked(store) if locked else _null_context()
        with manager:
            paths, membership = store.membership()
            namespace = _json(store.read("identity.json"))["namespace"]
            identity, identity_sha = authority._identity(store, namespace["repositoryId"], namespace["principal"])
            names = authority._layout(store, paths)
            if len(names) > MAX_BASES:
                raise JournalError("base_limit")
            for d in sorted(names):
                intent = _json(store.read("bases/" + d + "/intent.json", EVIDENCE_BYTES))
                _, entries, _, trees, revision, commit = projection._validate_intent(intent, identity["projectionIdentitySha256"])
                if (len(entries) > MAX_SELECTED_FILES or sum(e["bytes"] for e in entries) > MAX_SELECTED_BYTES
                        or any(e["bytes"] > MAX_OBJECT_BYTES for e in entries)
                        or any(len(raw) > MAX_OBJECT_BYTES for _, raw in trees) or len(commit) > MAX_OBJECT_BYTES):
                    raise JournalError("base_limit")
                for oid in {revision, *[o for o, _ in trees], *[e["blob"] for e in entries]}:
                    _object(store, oid)
            bases = {d: authority._base(store, identity, identity_sha, d) for d in sorted(names)}
            count, _, missing = authority._inventory(store, identity, identity_sha, paths, bases)
            if count > MAX_KEYS:
                raise JournalError("key_limit")
            raw_files = {}
            for name in sorted(paths):
                raw_files[name] = store.read(name, min(MAX_STORE_BYTES, MAX_READ_BYTES))
            code, metadata = authority._code(budget)
            authority._final_readset(store, membership, code, metadata, budget)
            manifest = {name: {"bytes": len(raw), "sha256": SHA(raw),
                        "mode": membership[("file", name)][3]} for name, raw in raw_files.items()}
            directories = sorted(store.dirs)
            keys = {}
            for name in sorted(paths):
                if name.startswith("inventory/"):
                    key = name.split("/")[1][:-5]
                    tombstone = _json(raw_files["tombstones/" + key + ".json"])
                    keys[key] = _entry("legacy_no_change", "no_change", tombstone["operationId"],
                        tombstone["requestFingerprint"], tombstone["projectionDigest"],
                        SHA(raw_files["tombstones/" + key + ".json"]), None)
            return {"identity": identity, "identitySha256": identity_sha, "bases": bases,
                    "files": raw_files, "manifest": manifest, "directories": directories,
                    "keys": keys, "missingStates": missing}


@contextmanager
def _null_context():
    yield


def _base_summary(base):
    return {"candidateBaseRevision": base["mapping"]["candidateBaseRevision"],
            "candidateTree": base["mapping"]["candidateTree"],
            "evidenceSha256": SHA(RAW(base["evidence"]))}


def _base(store, digest, identity, *, projection_source=False):
    prefix = ("imports/" if projection_source else "bases/") + digest + "/"
    raws, total = {}, 0
    for name in ("identity", "intent", "mapping", "success"):
        remaining = EVIDENCE_BYTES - total
        path = "identity.json" if projection_source and name == "identity" else prefix + name + ".json"
        with store.opened(path, remaining) as fd:
            if os.fstat(fd).st_size > remaining:
                raise JournalError("control_limit")
        raws[name] = store.read(path, remaining)
        total += len(raws[name])
    if total > EVIDENCE_BYTES or SHA(raws["identity"]) != identity["projectionIdentitySha256"]:
        raise JournalError("store_inconsistent")
    intent, mapping, success = (_json(raws[n]) for n in ("intent", "mapping", "success"))
    authority._provenance(intent.get("provenance"), store.budget)
    actual, entries, tree, trees, revision, commit = projection._validate_intent(intent, SHA(raws["identity"]))
    expected_mapping = {"format": projection.FORMAT, "version": 1, "projectionDigest": digest,
        "identitySha256": SHA(raws["identity"]), "sourceOriginRevision": intent["provenance"]["sourceOriginRevision"],
        "sourceTree": intent["provenance"]["sourceTree"], "candidateBaseRevision": revision,
        "candidateTree": tree, "intentSha256": SHA(raws["intent"])}
    expected_evidence = {"format": FORMAT, "version": 2, "projectionDigest": digest,
                         "evidenceSha256": {k: SHA(v) for k, v in raws.items()}}
    evidence = expected_evidence if projection_source else _json(store.read(prefix + "base.json"))
    if (actual != digest or not jobs._version(mapping) or mapping != expected_mapping
            or evidence != expected_evidence or not jobs._version(evidence, expected=2)
            or not jobs._version(success) or set(success) != {"format", "version", "projectionDigest", "mappingSha256", "checkedAt"}
            or success["format"] != projection.FORMAT or success["projectionDigest"] != digest
            or success["mappingSha256"] != SHA(raws["mapping"])):
        raise JournalError("store_inconsistent")
    projection.datetime.fromisoformat(success["checkedAt"].replace("Z", "+00:00"))
    if projection_source and store.read("git/refs/adopt/imports/" + digest, 41) != (revision + "\n").encode():
        raise JournalError("store_inconsistent")
    if (len(entries) > MAX_SELECTED_FILES or sum(e["bytes"] for e in entries) > MAX_SELECTED_BYTES
            or any(e["bytes"] > MAX_OBJECT_BYTES for e in entries)):
        raise JournalError("base_limit")
    for oid, raw, kind in [(revision, commit, "commit"), *[(o, r, "tree") for o, r in trees]]:
        obj = _object(store, oid)
        if obj["kind"] != kind or obj["raw"] != raw:
            raise JournalError("store_inconsistent")
    for entry in entries:
        obj = _object(store, entry["blob"])
        if obj["kind"] != "blob" or obj["bytes"] != entry["bytes"] or obj["sha256"] != entry["sha256"]:
            raise JournalError("store_inconsistent")
    return {"intent": intent, "mapping": mapping, "entries": entries, "evidence": evidence, "raws": raws}


def _object(store, oid):
    if not _hex(oid, HEX40):
        raise JournalError("store_inconsistent")
    path = projection._object_path(oid)
    maximum = MAX_OBJECT_BYTES + (MAX_OBJECT_BYTES // 1000 + 1) * 32 + 2048
    decoder, payload, header = zlib.decompressobj(), bytearray(), bytearray()
    git_sha, raw_sha, storage_sha = hashlib.sha1(), hashlib.sha256(), hashlib.sha256()
    count = compressed_count = 0
    kind = expected = None
    with store.opened(path, maximum) as fd:
        metadata = authority._metadata(os.fstat(fd))
        while True:
            compressed = os.read(fd, store.budget.read_size(min(65536, maximum - compressed_count + 1)))
            store.budget.check(read=len(compressed))
            if not compressed:
                break
            compressed_count += len(compressed); storage_sha.update(compressed)
            if compressed_count > maximum or compressed_count > metadata[6]:
                raise JournalError("observation_changed")
            pending = compressed
            while pending:
                store.budget.check()
                ceiling = min(65536, expected - count + 1, MAX_OBJECT_BYTES - count + 1) if kind is not None else 81 - len(header)
                chunk = decoder.decompress(pending, max(1, ceiling))
                pending = decoder.unconsumed_tail
                git_sha.update(chunk)
                if kind is None:
                    zero = chunk.find(b"\0")
                    if zero < 0:
                        header.extend(chunk)
                        if len(header) > 80:
                            raise JournalError("store_inconsistent")
                        continue
                    header.extend(chunk[:zero]); chunk = chunk[zero + 1:]
                    pieces = bytes(header).split(b" ")
                    if (len(header) > 80 or len(pieces) != 2 or pieces[0] not in {b"blob", b"tree", b"commit"}
                            or not re.fullmatch(b"0|[1-9][0-9]*", pieces[1])):
                        raise JournalError("store_inconsistent")
                    kind, expected = pieces[0].decode("ascii"), int(pieces[1])
                    if expected > MAX_OBJECT_BYTES:
                        raise JournalError("store_limit")
                if count + len(chunk) > expected or count + len(chunk) > MAX_OBJECT_BYTES:
                    raise JournalError("store_inconsistent")
                count += len(chunk); payload.extend(chunk); raw_sha.update(chunk)
            if decoder.unused_data:
                raise JournalError("store_inconsistent")
    if (not decoder.eof or decoder.unused_data or kind is None or count != expected
            or git_sha.hexdigest() != oid or compressed_count != metadata[6]):
        raise JournalError("store_inconsistent")
    record = {"path": path, "storageBytes": compressed_count, "storageSha256": storage_sha.hexdigest(),
              "mode": metadata[3], "gitKind": kind, "gitOid": oid, "payloadBytes": count,
              "payloadSha256": raw_sha.hexdigest(), "treeEntryModes": []}
    previous = store.objects.get(path)
    if previous and (previous != record or store.read_metadata[path] != metadata):
        raise JournalError("observation_changed")
    store.objects[path] = record; store.read_metadata[path] = metadata
    return {"kind": kind, "bytes": count, "sha256": raw_sha.hexdigest(), "raw": bytes(payload)}


def _install_base(store, digest, raws, original):
    if sum(map(len, raws.values())) > EVIDENCE_BYTES:
        raise JournalError("base_limit")
    intent = _json(raws["intent"])
    actual, entries, _, trees, revision, _ = projection._validate_intent(intent, SHA(raws["identity"]))
    if actual != digest or len(entries) > MAX_SELECTED_FILES or sum(e["bytes"] for e in entries) > MAX_SELECTED_BYTES:
        raise JournalError("base_limit")
    if any(e["bytes"] > MAX_OBJECT_BYTES for e in entries):
        raise JournalError("base_limit")
    prefix = "bases/" + digest
    store.directory(prefix, create=True)
    for name, raw in raws.items():
        store.evidence(prefix + "/" + name + ".json", raw)
    for oid in sorted({revision, *[o for o, _ in trees], *[e["blob"] for e in entries]}):
        value = projection._read_object(original, oid)
        if value["bytes"] > MAX_OBJECT_BYTES:
            raise JournalError("base_limit")
        jobs._copy_object(original, store, oid)
    store.write(prefix + "/base.json", RAW({"format": FORMAT, "version": 2, "projectionDigest": digest,
        "evidenceSha256": {k: SHA(v) for k, v in raws.items()}}))


def _entry(kind, phase, operation, fingerprint, base, claim, receipt):
    return {"recordKind": kind, "phase": phase, "operationId": operation,
            "requestFingerprint": fingerprint, "baseDigest": base,
            "claimSha256": claim, "receiptSha256": receipt}


def _head(store):
    raw = store.read("authority/head", HEAD_BYTES)
    if len(raw) != HEAD_BYTES or raw[-1:] != b"\n" or not _hex(raw[:-1].decode("ascii")):
        raise JournalError("store_inconsistent")
    return raw[:-1].decode("ascii")


def _immutable(store, directory, value):
    raw = RAW(value)
    if len(raw) > CONTROL_BYTES:
        raise JournalError("control_limit")
    digest = SHA(raw)
    path = directory + "/" + digest + ".json"
    if store.exists(path):
        if store.read(path) != raw:
            raise JournalError("store_inconsistent")
    else:
        store.write(path, raw)
    if store.read(path) != raw:
        raise JournalError("store_inconsistent")
    return digest


def _publish(store, generation, expected, fixture, marker_raw, before_swap):
    if generation["sequence"] >= MAX_GENERATIONS:
        raise JournalError("generation_limit")
    digest = _immutable(store, "generations", generation)
    _checkpoint("after_generation")
    directory = store.directory("authority")
    if store.exists("authority/.pending-head"):
        raise JournalError("outcome_unknown")
    if (_head(store) if store.exists("authority/head") else None) != expected:
        raise JournalError("observation_changed")
    payload = (digest + "\n").encode("ascii")
    with store.new("authority/.pending-head", HEAD_BYTES) as write:
        write(payload)
    _checkpoint("before_head")
    _, _, _, _, _, _, membership = _validate(store, fixture, marker_raw, proposed=digest, initializing=expected is None)
    _final(store, membership)
    before_swap()
    if (_head(store) if store.exists("authority/head") else None) != expected:
        raise JournalError("observation_changed")
    if store.read("authority/.pending-head", HEAD_BYTES) != payload:
        raise JournalError("observation_changed")
    store.verify()
    store.budget.head_attempted = True
    os.rename(".pending-head", "head", src_dir_fd=directory, dst_dir_fd=directory)
    if expected is not None:
        store.files -= 1; store.bytes -= HEAD_BYTES
    for path in ("authority/.pending-head", "authority/head"):
        store.controls.pop(path, None); store.control_limits.pop(path, None); store.read_metadata.pop(path, None)
    os.fsync(directory)
    if _head(store) != digest:
        raise JournalError("outcome_unknown")
    _checkpoint("after_head")
    before_swap()
    return digest


def _next(generation, head, *, bases=None, keys=None):
    return {**generation, "sequence": generation["sequence"] + 1,
            "previousGenerationSha256": head,
            "bases": generation["bases"] if bases is None else bases,
            "keys": generation["keys"] if keys is None else keys}


def _delta(old, new):
    if (new["identitySha256"] != old["identitySha256"] or new["bridgeSha256"] != old["bridgeSha256"]
            or new["sequence"] != old["sequence"] + 1):
        raise JournalError("store_inconsistent")
    ob, nb, ok, nk = old["bases"], new["bases"], old["keys"], new["keys"]
    if any(k not in nb or nb[k] != v for k, v in ob.items()) or set(ok) - set(nk):
        raise JournalError("store_inconsistent")
    added_b, added_k = set(nb) - set(ob), set(nk) - set(ok)
    changed = {k for k in ok if ok[k] != nk[k]}
    if len(added_b) == 1 and not added_k and not changed:
        return
    if not added_b and len(added_k) == 1 and not changed:
        entry = nk[next(iter(added_k))]
        if (entry["recordKind"], entry["phase"]) in {("v2_changed", "claimed"), ("v2_no_change", "no_change")}:
            return
    if not added_b and not added_k and len(changed) == 1:
        key = next(iter(changed)); before, after = ok[key], nk[key]
        if (before["recordKind"] == "v2_changed" and before["phase"] == "claimed"
                and before["receiptSha256"] is None and _hex(after["receiptSha256"])
                and after == {**before, "phase": "completed", "receiptSha256": after["receiptSha256"]}):
            return
    raise JournalError("store_inconsistent")


def _claim(identity_sha, identity, key, operation, fingerprint, base, before, after, tools, no_change):
    provenance, mapping = base["intent"]["provenance"], base["mapping"]
    return {"format": FORMAT, "version": 2, "identitySha256": identity_sha,
        "namespaceDigest": SHA(RAW(identity["namespace"])), "keyHash": key, "operationId": operation,
        "requestFingerprintVersion": 1, "requestFingerprint": fingerprint,
        "target": "publication/reviews/" + provenance["sourceId"] + ".json",
        "sourceOriginRevision": mapping["sourceOriginRevision"], "sourceTree": mapping["sourceTree"],
        "checkedInputs": provenance["checkedInputs"], "releaseRevision": provenance["releaseRevision"],
        "releaseEvidence": provenance["releaseEvidence"], "projectionDigest": mapping["projectionDigest"],
        "intentSha256": mapping["intentSha256"], "mappingSha256": SHA(RAW(mapping)),
        "baseEvidenceSha256": SHA(RAW(base["evidence"])), "candidateBaseRevision": mapping["candidateBaseRevision"],
        "candidateTree": mapping["candidateTree"], "beforeSha256": before, "afterSha256": after,
        "noChange": no_change, "writerToolCodeSha256": tools,
        "projectionToolCodeSha256": base["intent"]["importerCodeSha256"]}


def _registration(store, base, request):
    target = "publication/reviews/" + request["sourceId"] + ".json"
    entries = [e for e in base["entries"] if e["path"] == target]
    if len(entries) != 1:
        raise JournalError("store_inconsistent")
    entry = entries[0]; raw = _object(store, entry["blob"])["raw"]
    if SHA(raw) != request["expectedInputs"]["registration_sha256"]:
        raise JournalError("source_conflict")
    original = _json(raw)
    merged = {**original, "review": {**original["review"], **request["patch"]}}
    unchanged = all(original["review"][k] == v for k, v in request["patch"].items())
    after = raw if unchanged else RAW(merged)
    return target, entry, original, merged, raw, after, unchanged


def _candidate(base, claim_sha, target, after):
    oid = hashlib.sha1(b"blob " + str(len(after)).encode() + b"\0" + after).hexdigest()
    entries = [{**e, "blob": oid, "bytes": len(after), "sha256": SHA(after)} if e["path"] == target else e
               for e in base["entries"]]
    tree, trees = projection._trees(entries)
    commit = (b"tree " + tree.encode() + b"\nparent " + base["mapping"]["candidateBaseRevision"].encode()
        + b"\nauthor ATRL synthetic candidate <fixture@example.invalid> 946684800 +0000"
        + b"\ncommitter ATRL synthetic candidate <fixture@example.invalid> 946684800 +0000\n\n"
        + RAW({"format": FORMAT, "claimSha256": claim_sha}))
    revision = hashlib.sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest()
    return entries, tree, trees, revision, commit, oid


def _receipt(claim_sha, base, before, after, entries, tree, revision):
    return {"format": FORMAT, "version": 2, "claimSha256": claim_sha,
            "candidateBaseRevision": base["mapping"]["candidateBaseRevision"],
            "candidateRevision": revision, "candidateTree": tree,
            "beforeSha256": before, "afterSha256": after,
            "selectedInventorySha256": SHA(RAW(entries))}


def _historical_after(value):
    """Frozen v2 wire constraints; not the current editorial validator."""
    if not jobs._version(value) or not isinstance(value.get("review"), dict):
        raise JournalError("store_inconsistent")
    review = value["review"]
    for field, maximum in (("subtitle", 1000), ("category", 200), ("summary", 8000)):
        text = review.get(field)
        if (not isinstance(text, str) or not text.strip() or len(text) > maximum
                or any(ord(c) < 32 for c in text)):
            raise JournalError("store_inconsistent")
        text.encode("utf-8")
    tags = review.get("tags")
    if (not isinstance(tags, list) or len(tags) > 40
            or any(not isinstance(tag, str) or not tag.strip() or len(tag) > 200
                   or any(ord(c) < 32 for c in tag) for tag in tags)):
        raise JournalError("store_inconsistent")
    for tag in tags:
        tag.encode("utf-8")


def _validate_key(store, identity, identity_sha, key, entry, bases, legacy):
    fields = ("recordKind", "phase", "operationId", "requestFingerprint", "baseDigest", "claimSha256", "receiptSha256")
    if (not _hex(key) or not _exact(entry, fields) or not _hex(entry["requestFingerprint"])
            or entry["baseDigest"] not in bases or not _hex(entry["claimSha256"])
            or entry["operationId"] != SHA(RAW({"domain": "atrl-admin-b2b2-operation-v1", "keyHash": key}))):
        raise JournalError("store_inconsistent")
    if entry["recordKind"] == "legacy_no_change":
        if legacy["keys"].get(key) != entry:
            raise JournalError("bridge_conflict")
        return
    if entry["recordKind"] not in {"v2_changed", "v2_no_change"}:
        raise JournalError("store_inconsistent")
    claim_raw = store.read("claims/" + entry["claimSha256"] + ".json")
    claim = _json(claim_raw)
    base = bases[entry["baseDigest"]]
    tools = claim.get("writerToolCodeSha256")
    expected_tools = projection._tool_paths() | {"scripts/admin_projection_jobs.py", "scripts/admin_projection_authority.py",
                                               "scripts/admin_projection_journal_v2.py"}
    if (not isinstance(tools, dict) or set(tools) != expected_tools
            or any(not _hex(v) for v in tools.values()) or SHA(claim_raw) != entry["claimSha256"]
            or not jobs._version(claim, expected=2) or not jobs._version(claim, "requestFingerprintVersion")):
        raise JournalError("store_inconsistent")
    provenance = base["intent"]["provenance"]
    registration = [e for e in base["entries"] if e["path"] == "publication/reviews/" + provenance["sourceId"] + ".json"]
    no_change = entry["recordKind"] == "v2_no_change"
    if (len(registration) != 1 or claim.get("noChange") is not no_change
            or entry["requestFingerprint"] != provenance["requestFingerprint"]
            or not _hex(claim.get("afterSha256"))
            or claim != _claim(identity_sha, identity, key, entry["operationId"], entry["requestFingerprint"],
                               base, registration[0]["sha256"], claim["afterSha256"], tools, no_change)):
        raise JournalError("store_inconsistent")
    if no_change:
        if entry["phase"] != "no_change" or entry["receiptSha256"] is not None or claim["afterSha256"] != claim["beforeSha256"]:
            raise JournalError("store_inconsistent")
    elif entry["phase"] == "claimed":
        if entry["receiptSha256"] is not None or claim["afterSha256"] == claim["beforeSha256"]:
            raise JournalError("store_inconsistent")
    elif entry["phase"] == "completed":
        if not _hex(entry["receiptSha256"]):
            raise JournalError("store_inconsistent")
        raw = store.read("receipts/" + entry["receiptSha256"] + ".json")
        receipt = _json(raw)
        if SHA(raw) != entry["receiptSha256"] or not jobs._version(receipt, expected=2):
            raise JournalError("store_inconsistent")
        # The complete candidate contains the exact before/after registration
        # and every other selected path/mode from the immutable base.
        candidate_commit = _object(store, receipt.get("candidateRevision"))
        candidate_tree = receipt.get("candidateTree")
        if not _hex(candidate_tree, HEX40):
            raise JournalError("store_inconsistent")
        target = claim["target"]
        changed_oid = _tree_blob(store, candidate_tree, target.split("/"))
        after = _object(store, changed_oid)
        entries, tree, trees, revision, commit, _ = _candidate(base, entry["claimSha256"], target, after["raw"])
        if (after["kind"] != "blob" or after["sha256"] != claim["afterSha256"]
                or tree != candidate_tree or revision != receipt["candidateRevision"]
                or candidate_commit["kind"] != "commit" or candidate_commit["raw"] != commit
                or receipt != _receipt(entry["claimSha256"], base, claim["beforeSha256"], claim["afterSha256"], entries, tree, revision)):
            raise JournalError("store_inconsistent")
        for oid, value in trees:
            obj = _object(store, oid)
            if obj["kind"] != "tree" or obj["raw"] != value:
                raise JournalError("store_inconsistent")
        before = _json(_object(store, registration[0]["blob"])["raw"])
        result = _json(after["raw"])
        _historical_after(result)
        protected_before = {**before, "review": {k: v for k, v in before["review"].items() if k not in admin_requests.HUB_METADATA_FIELDS}}
        protected_after = {**result, "review": {k: v for k, v in result["review"].items() if k not in admin_requests.HUB_METADATA_FIELDS}}
        if protected_before != protected_after or claim["afterSha256"] == claim["beforeSha256"]:
            raise JournalError("store_inconsistent")
    else:
        raise JournalError("store_inconsistent")


def _tree_blob(store, oid, parts):
    raw = _object(store, oid)
    if raw["kind"] != "tree":
        raise JournalError("store_inconsistent")
    data, rows = raw["raw"], {}
    while data:
        space, zero = data.index(b" "), data.index(b"\0")
        mode, name = data[:space], data[space + 1:zero].decode("utf-8")
        child = data[zero + 1:zero + 21]
        if len(child) != 20 or name in rows:
            raise JournalError("store_inconsistent")
        rows[name] = (mode, child.hex()); data = data[zero + 21:]
    if parts[0] not in rows:
        raise JournalError("store_inconsistent")
    mode, child = rows[parts[0]]
    if len(parts) == 1:
        if mode not in {b"100644", b"100755"}:
            raise JournalError("store_inconsistent")
        return child
    if mode != b"40000":
        raise JournalError("store_inconsistent")
    return _tree_blob(store, child, parts[1:])


def _validate(store, fixture, marker_raw, *, proposed=None, initializing=False):
    paths, membership = store.membership()
    identity_raw = store.read("identity.json")
    identity = _json(identity_raw); identity_sha = SHA(identity_raw)
    fields = ("format", "version", "namespace", "writerEpoch", "legacyIdentitySha256",
              "projectionIdentitySha256", "markerSha256", "bridgeSha256")
    if (not _exact(identity, fields) or identity["format"] != FORMAT or not jobs._version(identity, expected=2)
            or identity["markerSha256"] != SHA(marker_raw)):
        raise JournalError("synthetic_only")
    namespace = identity["namespace"]
    if namespace != projection._operator(namespace["repositoryId"], namespace["principal"]):
        raise JournalError("store_inconsistent")
    for name, expected in ((".keep", b""), ("lock", b""), ("git/config", projection.CONFIG), ("git/HEAD", jobs.HEAD)):
        if store.read(name) != expected:
            raise JournalError("store_inconsistent")
    bridge_raw = store.read("bridge.json", EVIDENCE_BYTES)
    bridge = _json(bridge_raw)
    legacy = _read_v1(store.root / "legacy", store.budget)
    expected_bridge = {"format": FORMAT, "version": 2, "legacyIdentitySha256": legacy["identitySha256"],
                       "files": legacy["manifest"], "directories": legacy["directories"],
                       "missingStates": legacy["missingStates"]}
    if (bridge != expected_bridge or not jobs._version(bridge, expected=2)
            or SHA(bridge_raw) != identity["bridgeSha256"] or legacy["identity"]["namespace"] != namespace
            or legacy["identitySha256"] != identity["legacyIdentitySha256"]
            or legacy["identity"]["writerEpoch"] != identity["writerEpoch"]
            or legacy["identity"]["projectionIdentitySha256"] != identity["projectionIdentitySha256"]):
        raise JournalError("bridge_conflict")
    for name, raw in legacy["files"].items():
        if store.read("legacy/" + name, MAX_STORE_BYTES) != raw:
            raise JournalError("bridge_conflict")
    head, chain = proposed if proposed is not None else _head(store), []
    digest = head
    while digest is not None:
        if len(chain) >= MAX_GENERATIONS or not _hex(digest) or digest in {d for d, _ in chain}:
            raise JournalError("generation_limit")
        raw = store.read("generations/" + digest + ".json")
        value = _json(raw)
        if (SHA(raw) != digest or RAW(value) != raw or not jobs._version(value, expected=2)
                or not _exact(value, ("format", "version", "identitySha256", "sequence", "previousGenerationSha256", "bridgeSha256", "bases", "keys"))
                or value["format"] != FORMAT or value["identitySha256"] != identity_sha
                or value["bridgeSha256"] != identity["bridgeSha256"]
                or type(value["sequence"]) is not int or not 0 <= value["sequence"] < MAX_GENERATIONS
                or not isinstance(value["bases"], dict) or len(value["bases"]) > MAX_BASES
                or not isinstance(value["keys"], dict) or len(value["keys"]) > MAX_KEYS):
            raise JournalError("store_inconsistent")
        chain.append((digest, value)); digest = value["previousGenerationSha256"]
    chain.reverse()
    genesis_digest, genesis = chain[0]
    expected_anchor = {"format": FORMAT + "-genesis-anchor", "version": 1,
                       "identitySha256": identity_sha, "bridgeSha256": identity["bridgeSha256"],
                       "genesisSha256": genesis_digest, "markerSha256": SHA(marker_raw)}
    if not initializing:
        anchor = _json(_control(_locations(fixture)["anchor"], store.budget))
        if anchor != expected_anchor or not jobs._version(anchor):
            raise JournalError("anchor_mismatch")
    if genesis["sequence"] != 0 or genesis["keys"] != legacy["keys"]:
        raise JournalError("bridge_conflict")
    bases = {d: _base(store, d, identity) for d in chain[-1][1]["bases"]}
    if set(genesis["bases"]) != set(legacy["bases"]):
        raise JournalError("bridge_conflict")
    for _, generation in chain:
        for d, summary in generation["bases"].items():
            if d not in bases or not _hex(d) or summary != _base_summary(bases[d]):
                raise JournalError("store_inconsistent")
        for key, entry in generation["keys"].items():
            _validate_key(store, identity, identity_sha, key, entry, bases, legacy)
    for (_, before), (_, after) in zip(chain, chain[1:]):
        _delta(before, after)
    current = chain[-1][1]
    referenced_claims = {v["claimSha256"] for v in current["keys"].values() if v["recordKind"] != "legacy_no_change"}
    referenced_receipts = {v["receiptSha256"] for v in current["keys"].values() if v["receiptSha256"] is not None}
    fixed = {".keep", "lock", "identity.json", "bridge.json", "git/config", "git/HEAD", "authority/head"}
    if proposed is not None:
        fixed.add("authority/.pending-head")
    if initializing:
        fixed.remove("authority/head")
    expected_controls = fixed | {"generations/" + d + ".json" for d, _ in chain}
    expected_controls |= {"claims/" + d + ".json" for d in referenced_claims}
    expected_controls |= {"receipts/" + d + ".json" for d in referenced_receipts}
    for d in bases:
        expected_controls |= {"bases/" + d + "/" + n + ".json" for n in ("identity", "intent", "mapping", "success", "base")}
    expected_controls |= {"legacy/" + name for name in legacy["files"]}
    actual_controls = {name for name in paths if not re.fullmatch(r"git/objects/[a-f0-9]{2}/[a-f0-9]{38}", name)}
    if actual_controls != expected_controls:
        raise JournalError("outcome_unknown")
    directories = {"", "authority", "generations", "claims", "receipts", "bases", "git", "git/objects", "legacy"}
    directories |= {"legacy/" + name for name in legacy["directories"] if name}
    directories |= {"bases/" + d for d in bases}
    for name in store.dirs:
        if name not in directories and not re.fullmatch(r"git/objects/[a-f0-9]{2}", name):
            raise JournalError("outcome_unknown")
    return identity, identity_sha, head, current, bases, legacy, membership


def _final(store, membership):
    for path in sorted(store.controls):
        store.read(path, store.control_limits[path])
    for path in list(store.objects):
        _object(store, store.objects[path]["gitOid"])
    _, current = store.membership()
    if current != membership:
        raise JournalError("observation_changed")
    store.verify(); store.budget.check()


def _initialize(fixture, marker_raw, locations, budget, code_check):
    # No implicit init in apply. Read and validate the COMPLETE tiny v1 first.
    if locations["anchor"].exists() or locations["anchor"].is_symlink():
        raise JournalError("anchor_mismatch")
    original = _read_v1(locations["legacy"], budget, locked=True)
    source_common = (locations["source"] / ".git").stat()
    if (_json(original["files"]["projection-identity.json"])["sourceCommon"]
            != {"device": source_common.st_dev, "inode": source_common.st_ino}
            or any(b["intent"]["provenance"]["sourceId"] != synthetic.FOLDER for b in original["bases"].values())):
        raise JournalError("synthetic_only")
    with _Store(locations["writer"], budget, create=True) as store:
        store.write(".keep", b""); store.write("lock", b"")
        for name in ("authority", "generations", "claims", "receipts", "bases", "git", "git/objects", "legacy"):
            store.directory(name, create=True)
        with projection._locked(store):
            for name in original["directories"]:
                if name:
                    store.directory("legacy/" + name, create=True)
            for name, raw in original["files"].items():
                store.evidence("legacy/" + name, raw)
            frozen = _read_v1(store.root / "legacy", budget)
            if original["manifest"] != frozen["manifest"] or original["keys"] != frozen["keys"]:
                raise JournalError("bridge_conflict")
            bridge = {"format": FORMAT, "version": 2, "legacyIdentitySha256": frozen["identitySha256"],
                      "files": frozen["manifest"], "directories": frozen["directories"], "missingStates": frozen["missingStates"]}
            store.evidence("bridge.json", RAW(bridge))
            identity = {"format": FORMAT, "version": 2, "namespace": frozen["identity"]["namespace"],
                "writerEpoch": frozen["identity"]["writerEpoch"], "legacyIdentitySha256": frozen["identitySha256"],
                "projectionIdentitySha256": frozen["identity"]["projectionIdentitySha256"],
                "markerSha256": SHA(marker_raw), "bridgeSha256": SHA(RAW(bridge))}
            store.write("identity.json", RAW(identity)); store.write("git/config", projection.CONFIG); store.write("git/HEAD", jobs.HEAD)
            bases = {}
            with authority._Store(store.root / "legacy", budget) as legacy_store:
                for digest in frozen["bases"]:
                    raws = {name: frozen["files"]["bases/" + digest + "/" + name + ".json"] for name in ("identity", "intent", "mapping", "success")}
                    _install_base(store, digest, raws, legacy_store)
                    bases[digest] = _base_summary(_base(store, digest, identity))
            genesis = {"format": FORMAT, "version": 2, "identitySha256": SHA(RAW(identity)), "sequence": 0,
                       "previousGenerationSha256": None, "bridgeSha256": identity["bridgeSha256"],
                       "bases": bases, "keys": frozen["keys"]}
            head = _publish(store, genesis, None, fixture, marker_raw, code_check)
            # The fixture owner must explicitly preserve this OUTSIDE the writer;
            # this module never writes or blesses an external high-water anchor.
            anchor = {"format": FORMAT + "-genesis-anchor", "version": 1, "identitySha256": SHA(RAW(identity)),
                      "bridgeSha256": identity["bridgeSha256"], "genesisSha256": head, "markerSha256": SHA(marker_raw)}
            store.scan(); store.verify(); budget.check()
    return _report("synthetic_v2_initialized_anchor_pending", head, anchor=anchor)


def _stage(store, identity, head, generation, bases, locations, digest, fixture, marker_raw, code_check):
    if not _hex(digest):
        raise JournalError("projection_not_staged")
    if digest in bases:
        return _report("synthetic_base_staged_local", head, replay=True)
    if len(bases) >= MAX_BASES:
        raise JournalError("base_limit")
    with _Store(locations["projection"], store.budget) as original, projection._locked(original):
        _, source_identity = projection._store_identity(original, identity["namespace"]["repositoryId"], identity["namespace"]["principal"])
        if source_identity != identity["projectionIdentitySha256"]:
            raise JournalError("bridge_conflict")
        # No old large-cap _inspect_locked/_verify_projection_state call.
        # The same pinned source store checks the small evidence, manifest and
        # each object header/stream BEFORE any copy or target-store write.
        source_basis = _base(original, digest, identity, projection_source=True)
        _install_base(store, digest, source_basis["raws"], original)
        base = _base(store, digest, identity)
        def stage_check():
            again = _base(original, digest, identity, projection_source=True)
            if again != source_basis:
                raise JournalError("observation_changed")
            code_check()
        updated = {**generation["bases"], digest: _base_summary(base)}
        new_head = _publish(store, _next(generation, head, bases=updated), head, fixture, marker_raw, stage_check)
    return _report("synthetic_base_staged_local", new_head, replay=False)


def _advanced(locations, expected, budget):
    try:
        source = intake._GitSource(locations["source"], projection._SourceBudget(budget))
        return source.head() != expected
    except (OSError, ValueError, KeyError, TypeError):
        budget.check()
        return None


def _replay(store, identity, entry, legacy, base, request, locations):
    target, reg, _, _, before, after, unchanged = _registration(store, base, request)
    if entry["recordKind"] == "legacy_no_change":
        claim = _json(legacy["files"]["tombstones/" + jobs._key(identity["namespace"], request)[1] + ".json"])
        if not unchanged or claim["requestFingerprint"] != admin_requests.request_fingerprint(request):
            raise JournalError("store_inconsistent")
        revision, receipt_sha = None, None
    else:
        claim = _json(store.read("claims/" + entry["claimSha256"] + ".json"))
        if claim["afterSha256"] != SHA(after) or claim["target"] != target:
            raise JournalError("store_inconsistent")
        receipt_sha = entry["receiptSha256"]
        revision = _json(store.read("receipts/" + receipt_sha + ".json"))["candidateRevision"] if receipt_sha else None
    return _report("synthetic_no_change" if unchanged else "synthetic_candidate_saved_local", _head(store),
                   replay=True, operationId=entry["operationId"], candidateRevision=revision,
                   receiptSha256=receipt_sha, sourceAdvanced=_advanced(locations, base["mapping"]["sourceOriginRevision"], store.budget))


def _apply(store, identity, identity_sha, head, generation, bases, legacy, fixture, marker, marker_raw, locations, request_path, tools, code_check):
    source_budget = projection._SourceBudget(store.budget)
    if Path(os.path.abspath(request_path)) != fixture / "example-request.json":
        raise JournalError("synthetic_only")
    request_path = intake._safe(request_path)
    payload = intake._control(request_path, admin_requests.MAX_REQUEST_BYTES, budget=source_budget)
    frozen = admin_requests._FrozenRequest(payload)
    request = frozen.value()
    fingerprint = admin_requests.request_fingerprint(request)
    _, key, operation = jobs._key(identity["namespace"], request)
    saved = generation["keys"].get(key)
    if saved and saved["requestFingerprint"] != fingerprint:
        raise JournalError("idempotency_conflict")
    if saved and saved["phase"] != "claimed":
        return _replay(store, identity, saved, legacy, bases[saved["baseDigest"]], request, locations)
    if not saved and len(generation["keys"]) >= MAX_KEYS:
        raise JournalError("key_limit")
    if request["sourceId"] != synthetic.FOLDER:
        raise JournalError("synthetic_only")
    if _control(locations["source"] / ".git/b1-sandbox-id", store.budget) != (marker["sandboxId"] + "\n").encode():
        raise JournalError("synthetic_only")
    if not (locations["source"] / ".git").is_dir() or (locations["source"] / ".git/commondir").exists():
        raise JournalError("synthetic_only")
    importer_code = projection._tool_hashes(budget=source_budget)
    descriptor, source, tracker, source_code = intake._collect_intake(locations["source"], request_path,
        fixture / "baseline/snapshot.json", source_budget, frozen_request=frozen)
    if source.gitdir != locations["source"] / ".git" or source.common != source.gitdir:
        raise JournalError("synthetic_only")
    canonical = {k: v for k, v in descriptor.items() if k not in {"checkedAt", "observedReadBytes"}}
    if projection._common(source) != _json(legacy["files"]["projection-identity.json"])["sourceCommon"]:
        raise JournalError("synthetic_only")
    matching = [d for d, b in bases.items() if b["intent"]["provenance"] == canonical]
    if saved:
        matching = [saved["baseDigest"]] if saved["baseDigest"] in matching else []
    if len(matching) != 1:
        raise JournalError("projection_not_staged")
    digest = matching[0]; base = bases[digest]
    if importer_code != base["intent"]["importerCodeSha256"]:
        raise JournalError("observation_changed")
    target, reg, _, merged, before, after, unchanged = _registration(store, base, request)
    validate_review_registration(merged, synthetic.FOLDER + ".json", PublicReview, PublicTranslation, PublicAgent)
    def final_source():
        code_check()
        projection._final_source(source, tracker, source_code, importer_code, store.budget)
        if _control(request_path, store.budget, admin_requests.MAX_REQUEST_BYTES) != frozen.payload:
            raise JournalError("observation_changed")
    final_source(); _checkpoint("before_claim"); final_source()
    claim = _claim(identity_sha, identity, key, operation, fingerprint, base, reg["sha256"], SHA(after), tools, unchanged)
    if saved:
        if saved["claimSha256"] != SHA(RAW(claim)):
            raise JournalError("store_inconsistent")
        claim_sha = saved["claimSha256"]
    else:
        claim_sha = _immutable(store, "claims", claim)
        _checkpoint("after_claim")
        entry = _entry("v2_no_change" if unchanged else "v2_changed", "no_change" if unchanged else "claimed",
                       operation, fingerprint, digest, claim_sha, None)
        final_source()
        generation = _next(generation, head, keys={**generation["keys"], key: entry})
        head = _publish(store, generation, head, fixture, marker_raw, final_source)
        _checkpoint("after_claimed_head")
        final_source()
    if unchanged:
        return _report("synthetic_no_change", head, replay=False, operationId=operation,
                       candidateRevision=None, receiptSha256=None, sourceAdvanced=False)
    entries, tree, trees, revision, commit, blob = _candidate(base, claim_sha, target, after)
    for oid, raw, kind in [(blob, after, "blob"), *[(o, r, "tree") for o, r in trees], (revision, commit, "commit")]:
        if len(raw) > MAX_OBJECT_BYTES:
            raise JournalError("store_limit")
        if store.exists(projection._object_path(oid)):
            obj = _object(store, oid)
            if obj["kind"] != kind or obj["raw"] != raw:
                raise JournalError("store_inconsistent")
        else:
            store.directory("git/objects/" + oid[:2], create=True)
            projection._write_object(store, kind, [raw], len(raw), expected_oid=oid, expected_sha=SHA(raw))
    _checkpoint("after_candidate_objects")
    receipt = _receipt(claim_sha, base, SHA(before), SHA(after), entries, tree, revision)
    receipt_sha = _immutable(store, "receipts", receipt)
    complete = {**generation["keys"][key], "phase": "completed", "receiptSha256": receipt_sha}
    _validate_key(store, identity, identity_sha, key, complete, bases, legacy)
    _checkpoint("before_completed_head"); final_source()
    updated = _next(generation, head, keys={**generation["keys"], key: complete})
    head = _publish(store, updated, head, fixture, marker_raw, final_source)
    final_source()
    return _report("synthetic_candidate_saved_local", head, replay=saved is not None,
                   operationId=operation, candidateRevision=revision, receiptSha256=receipt_sha,
                   sourceAdvanced=False)


def _report(status, head=None, **fields):
    return {"schemaVersion": 2, "ok": True, "status": status, "headSha256": head,
            "continuityEstablished": False, "limits": list(LIMITS), **fields}


def _execute(action, fixture_path, budget, tools, code_check, *, request=None, digest=None):
    """Internal candidate path. Only the driver creates its one outer budget."""
    fixture, marker, marker_raw = _fixture(fixture_path, budget)
    locations = _locations(fixture)
    if action == "init":
        return _initialize(fixture, marker_raw, locations, budget, code_check)
    if action not in {"stage", "apply"}:
        raise JournalError("invalid_request")
    with _Store(locations["writer"], budget) as store, projection._locked(store):
        identity, identity_sha, head, generation, bases, legacy, membership = _validate(store, fixture, marker_raw)
        _checkpoint("after_authority")
        _final(store, membership)
        if action == "stage":
            result = _stage(store, identity, head, generation, bases, locations, digest, fixture, marker_raw, code_check)
        else:
            if request is None:
                raise JournalError("invalid_request")
            result = _apply(store, identity, identity_sha, head, generation, bases, legacy,
                            fixture, marker, marker_raw, locations, request, tools, code_check)
        _, _, _, _, _, _, membership = _validate(store, fixture, marker_raw)
        _final(store, membership)
        _checkpoint("before_lock_exit")
    _checkpoint("after_lock_exit"); budget.check()
    return result


class _Output:
    def __init__(self, budget):
        self.budget, self.fd, self.started = budget, None, False
        self.identity = self._identity(1)
        self.fd = fcntl.fcntl(1, fcntl.F_DUPFD_CLOEXEC, 3)
        if self._identity(self.fd) != self.identity:
            self.close(); raise JournalError("unsupported_output")

    @staticmethod
    def _identity(fd):
        info = os.fstat(fd)
        if stat.S_ISFIFO(info.st_mode):
            return (info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode), None)
        if stat.S_ISCHR(info.st_mode) and os.isatty(fd):
            return (info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode), info.st_rdev)
        raise JournalError("unsupported_output")

    def emit(self, envelope):
        raw = RAW(envelope)
        if len(raw) > MAX_STDOUT_BYTES:
            raise JournalError("stdout_limit")
        self.budget.check()
        if self._identity(1) != self.identity or self._identity(self.fd) != self.identity:
            raise JournalError("observation_changed")
        if self.budget.write_bytes + len(raw) > MAX_WRITE_BYTES:
            raise JournalError("job_limit")
        self.started = True
        count = os.write(self.fd, raw)
        if type(count) is not int or not 0 <= count <= len(raw):
            raise JournalError("outcome_unknown")
        self.budget.check(write=count)
        if count != len(raw):
            raise JournalError("outcome_unknown")
        self.budget.check()

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            try:
                if self._identity(1) != self.identity or self._identity(fd) != self.identity:
                    raise JournalError("observation_changed")
            finally:
                os.close(fd)
        self.budget.check()


def _reason(error, budget):
    if budget.head_attempted or budget.durable_attempted:
        return "outcome_unknown"
    code = getattr(error, "code", None)
    return code if code in REASONS else "outcome_unknown"


def _run_synthetic(action, fixture, *, request=None, digest=None):
    """No argv parser/CLI. Own-fixture subprocess harnesses invoke this driver."""
    budget, output, code = _Budget(), None, 1
    try:
        output = _Output(budget)
        with _codes(budget) as (tools, code_check):
            try:
                result = _execute(action, fixture, budget, tools, code_check, request=request, digest=digest)
            except BaseException as error:
                result = {"schemaVersion": 2, "ok": False, "status": "synthetic_v2_refused",
                          "reason": _reason(error, budget), "continuityEstablished": False,
                          "limits": list(LIMITS)}
        budget.check()
        result["exitStatusRequired"] = True
        result["accounting"] = {"preStdoutReadPayloadBytes": budget.read_bytes,
                                "preStdoutWritePayloadBytes": budget.write_bytes,
                                "notPhysicalOrNativeKernelIO": True}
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
