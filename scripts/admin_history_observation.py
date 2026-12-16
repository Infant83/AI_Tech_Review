"""Operator-only observation of complete C/P and explicitly selected V1 history.

One fixed request is classified after whole-history validation, without opening
current source or invoking a writer/reconcile/public query. The result is a
bounded observation, never a saved candidate, admission, fresh-source permit or
proof of global continuity. Coordinated C/P/V1 rollback cannot be detected.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import hashlib
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import time

from scripts import admin_local_coordinator as local
from scripts import admin_candidate_import as projection
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_requests as requests
from scripts import admin_source_intake as intake

FORMAT = "atrl-admin-history-observation-v1"
SCOPE = "recorded_request_history_only"
MAX_OUTPUT_BYTES = 16 * 1024
REASONS = local.REASONS | frozenset({"invalid_budget", "request_limit", "unsupported_scope",
    "unconfigured", "history_unavailable", "read_only_violation", "observation_changed"})
LIMITS = ["recorded_request_history_only", "returned_observation_has_no_write_authority",
          "not_fresh_source_preparation", "storage_fit_not_implemented",
          "key_absence_only_in_observed_history", "not_prebootstrap_never_accepted",
          "global_C_P_V1_rollback_not_detected", "installed_bytes_not_loaded_code_fence",
          "operational_root_assignment_unconfigured", "post_lock_release_changes_not_excluded",
          "unreferenced_V1_objects_raw_preservation_not_new_Git_semantic_certification",
          "not_published_or_server_authorization"]


class ObservationError(ValueError):
    def __init__(self, code):
        self.code = code if code in REASONS else "history_unavailable"
        super().__init__("Local history observation refused (" + self.code + ").")


def _checkpoint(stage):
    """Finite repository test injection; no caller callback or CLI."""


def _deny(*args, **kwargs):
    raise ObservationError("read_only_violation")


class _RawGuard:
    @contextmanager
    def opened(self, path, limit):
        with super().opened(path, limit) as fd:
            expected = getattr(self, "_observed_metadata", {}).get(path)
            if expected is not None and authority._metadata(os.fstat(fd)) != expected:
                raise ObservationError("observation_changed")
            yield fd
            if expected is not None and authority._metadata(os.fstat(fd)) != expected:
                raise ObservationError("observation_changed")


class _OwnedStore(_RawGuard, local._Store):
    """The existing joint C/P accounting, with every mutation entry blocked."""
    def __init__(self, root, budget):
        super().__init__(root, budget, create=False, owned=True)

    def directory(self, path, *, create=False):
        if create:
            _deny()
        return super().directory(path, create=False)

    write = evidence = new = pin = _deny


class _V1Store(_RawGuard, authority._Store):
    """Original V1 512MiB/10k scope; all reads use the C/P outer budget."""
    def directory(self, path, *, create=False):
        if create:
            _deny()
        return super().directory(path, create=False)

    write = evidence = new = pin = _deny

    def close(self):
        # The original V1 base close suppresses close errors. Reuse the strict
        # close-only helper without changing V1's independent capacity limits.
        return local.bounded._Store.close(self)


class _Registrations:
    """Forward the original life; track only stores appended through this call.

    No counters, deadlines or storage limits live in this view. Native reserve
    still sees the caller's same list, including any pre-existing stores.
    """
    def __init__(self, outer):
        self.outer, self.original = outer, outer.stores
        self.before, self.added = tuple(outer.stores), []

    def __getattr__(self, name):
        return getattr(self.outer, name)

    @property
    def stores(self):
        return self

    def __iter__(self):
        return iter(self.original)

    def append(self, store):
        self.added.append(store)
        self.original.append(store)

    def detach(self):
        retained = [store for store in self.original if not any(store is own for own in self.added)]
        self.original[:] = retained
        if (self.outer.stores is not self.original or len(retained) != len(self.before)
                or any(a is not b for a, b in zip(retained, self.before))):
            raise ObservationError("observation_changed")


@contextmanager
def _registered_life(outer):
    view = _Registrations(outer)
    try:
        yield view
    finally:
        # Gate/C/P constructors append via this view, including failures before
        # a gate yields. Detach their exact objects only after all close paths.
        view.detach()


def _budget(value):
    # The existing coordinator budget supplies joint reserve/stores as well as
    # its read/write counters. Smaller compatible subclasses retain their own
    # checks. Never create a replacement budget or replenish a caller's life.
    if (not isinstance(value, local._Budget) or not isinstance(value.stores, list)
            or type(value.deadline) is not float or not math.isfinite(value.deadline)
            or value.deadline > time.monotonic() + local.TOTAL_SECONDS
            or any(type(n) is not int or not 0 <= n <= ceiling for n, ceiling in
                   ((value.read_bytes, local.MAX_READ_BYTES), (value.write_bytes, local.MAX_WRITE_BYTES)))):
        raise ObservationError("invalid_budget")
    value.check()
    return value


def _pin(fd, path, budget):
    budget.check()
    before = os.fstat(fd)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_uid != os.geteuid()
            or before.st_size > intake.MAX_TOOL_BYTES):
        raise ObservationError("control_limit")
    os.lseek(fd, 0, os.SEEK_SET)
    raw = bytearray()
    while True:
        chunk = os.read(fd, budget.read_size(min(65536, intake.MAX_TOOL_BYTES + 1 - len(raw))))
        budget.check(read=len(chunk))
        raw.extend(chunk)
        if len(raw) > intake.MAX_TOOL_BYTES:
            raise ObservationError("control_limit")
        if not chunk:
            break
    metadata = authority._metadata(before)
    if (len(raw) != before.st_size or authority._metadata(os.fstat(fd)) != metadata
            or authority._metadata(os.stat(path, follow_symlinks=False)) != metadata):
        raise ObservationError("observation_changed")
    return hashlib.sha256(raw).hexdigest(), metadata


@contextmanager
def _codes(budget):
    """Keep the new observer pin separate from historical writer maps."""
    path = Path(__file__).absolute()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_CLOEXEC", 0))
    try:
        own = _pin(fd, path, budget)
        installed, verify_old = local._codes(budget)
        def verify():
            verify_old()
            if _pin(fd, path, budget) != own:
                raise ObservationError("observation_changed")
        yield own[0], installed, verify
    finally:
        os.close(fd)


def _v1_limit(path):
    if path in {".keep", "lock"}:
        return 0
    if re.fullmatch(r"git/refs/adopt/bases/[a-f0-9]{64}", path):
        return 41
    if (path in {"identity.json", "projection-identity.json", "git/config", "git/HEAD"}
            or re.fullmatch(r"(?:inventory|tombstones|states)/[a-f0-9]{64}\.json", path)
            or re.fullmatch(r"bases/[a-f0-9]{64}/base\.json", path)):
        return authority.CONTROL_BYTES
    if re.fullmatch(r"bases/[a-f0-9]{64}/(?:identity|intent|mapping|success)\.json", path):
        # The native reader separately checks the FOUR-document aggregate cap.
        return authority.EVIDENCE_BYTES
    if re.fullmatch(r"git/objects/[a-f0-9]{2}/[a-f0-9]{38}", path):
        # Original V1 storage is streamed. Native referenced-object validation
        # retains its blob64MiB/tree+commit4MiB payload rules; opaque loose raw
        # preservation is not a new assertion of Git-object semantics.
        return authority.MAX_STORE_BYTES
    raise ObservationError("store_inconsistent")


def _file_limit(role, path):
    if role == "v1":
        return _v1_limit(path)
    if path in {".keep", "lock"}:
        return 0
    if path in {"authority/head", "authority/.pending-head"}:
        return local.HEAD_BYTES
    if role == "coordinator":
        if path == "identity.json" or re.fullmatch(r"(?:generations|plans)/[a-f0-9]{64}\.json", path):
            return local.CONTROL_BYTES
        if re.fullmatch(r"frozen/[a-f0-9]{64}", path):
            return local.EVIDENCE_BYTES
    elif role == "projection":
        if re.fullmatch(r"generations/[a-f0-9]{64}\.json", path):
            return local.CONTROL_BYTES
        if path.startswith("legacy/"):
            # Opaque V1 copies are not new P objects. Their original role cap
            # and the old plan's per-write4MiB cap BOTH remain in force.
            return min(_v1_limit(path[len("legacy/"):]), local.EVIDENCE_BYTES)
        if re.fullmatch(r"git/objects/[a-f0-9]{2}/[a-f0-9]{38}", path):
            maximum = local.MAX_OBJECT_BYTES
            return maximum + (maximum // 1000 + 1) * 32 + 2048
        if re.fullmatch(re.escape(local.RETENTION_PREFIX) + r"[a-f0-9]{40}", path):
            return 41
        if local._projection_path(path):
            if path == "bridge.json" or re.fullmatch(r"bases/[a-f0-9]{64}/(?:identity|intent|mapping|success)\.json", path):
                return local.EVIDENCE_BYTES
            return local.CONTROL_BYTES
    raise ObservationError("store_inconsistent")


def _capture(store, role):
    """Stream every raw file within its original role cap; accumulate no raw."""
    paths, membership = store.membership()
    manifest = {}
    request_paths = set()
    if role == "coordinator":
        # Frozen names are opaque digests. Read only bounded plan controls to
        # identify request-role blobs before hashing any of their payloads.
        for path in sorted(paths):
            if re.fullmatch(r"plans/[a-f0-9]{64}\.json", path):
                plan = local._json(store.read(path, local.CONTROL_BYTES))
                if not isinstance(plan, dict):
                    raise ObservationError("store_inconsistent")
                digest = plan.get("requestSha256")
                if digest is not None:
                    if not local._hex(digest):
                        raise ObservationError("store_inconsistent")
                    request_paths.add("frozen/" + digest)
    observed = getattr(store, "_observed_metadata", None)
    if observed is None:
        observed = store._observed_metadata = {}
    for path in sorted(paths):
        metadata = membership[("file", path)]
        ceiling = _file_limit(role, path)
        if path in request_paths:
            ceiling = min(ceiling, local.REQUEST_BYTES)
        if metadata[6] > ceiling:
            raise ObservationError("control_limit")
        count, digest = 0, hashlib.sha256()
        with store.opened(path, ceiling) as fd:
            if authority._metadata(os.fstat(fd)) != metadata:
                raise ObservationError("observation_changed")
            while True:
                chunk = os.read(fd, store.budget.read_size(min(65536, ceiling + 1 - count)))
                store.budget.check(read=len(chunk))
                count += len(chunk)
                if count > ceiling:
                    raise ObservationError("control_limit")
                digest.update(chunk)
                if not chunk:
                    break
            if count != metadata[6] or authority._metadata(os.fstat(fd)) != metadata:
                raise ObservationError("observation_changed")
        if path in observed and observed[path] != metadata:
            raise ObservationError("observation_changed")
        observed[path] = metadata
        manifest[path] = {"bytes": count, "sha256": digest.hexdigest(), "mode": metadata[3]}
    if store.membership()[1] != membership:
        raise ObservationError("observation_changed")
    store.verify()
    return manifest, membership


def _selected_v1(store, namespace, frozen, captured):
    """Apply the unmodified native V1 validators before exact bridge matching."""
    manifest, _ = captured
    paths = set(manifest)
    names = authority._layout(store, paths)
    identity, identity_sha = authority._identity(store, namespace["repositoryId"], namespace["principal"])
    bases = {digest: authority._base(store, identity, identity_sha, digest) for digest in sorted(names)}
    count, present, missing = authority._inventory(store, identity, identity_sha, paths, bases)
    if (identity_sha != frozen["identitySha256"] or not local._same(identity, frozen["identity"])
            or not local._same(manifest, frozen["manifest"])
            or sorted(store.dirs) != frozen["directories"] or missing != frozen["missingStates"]):
        raise ObservationError("bridge_conflict")
    return {"keys": count, "bases": len(bases), "presentDerivedStates": present,
            "missingDerivedStates": len(missing)}


def _match(state, request):
    identity, _, _, cgen, _, pgen, _, _ = state
    if cgen["activeReservationSha256"] is not None or pgen is None:
        raise ObservationError("outcome_unknown")
    _, key, operation = jobs._key(identity["namespace"], request)
    fingerprint = requests.request_fingerprint(request)
    entry = cgen["keys"].get(key)
    if entry is None:
        # An incomplete store cannot establish even an ordinary absence result.
        return "key_absent_observed", key, operation, fingerprint, None
    if entry["requestFingerprint"] != fingerprint:
        raise ObservationError("idempotency_conflict")
    if (pgen is None or not local._same(pgen["keys"].get(key), entry)
            or entry["phase"] in {"reserved", "claimed"}):
        raise ObservationError("outcome_unknown")
    if entry["phase"] == "no_change":
        disposition = "matching_legacy_no_change" if entry["recordKind"] == "legacy_no_change" else "matching_no_change"
    elif entry["phase"] == "completed":
        disposition = "matching_completed"
    else:
        raise ObservationError("outcome_unknown")
    return disposition, key, operation, fingerprint, dict(entry)


def _membership_basis(captured):
    manifest, members = captured
    return {"files": manifest, "membership": [[kind, path, metadata]
            for (kind, path), metadata in sorted(members.items())]}


def _observe_context(croot, proot, repository_id, principal, payload, legacy_root, budget):
    if legacy_root is None or croot is None or proot is None:
        raise ObservationError("unconfigured")
    if type(payload) is not bytes:
        raise ObservationError("invalid_request")
    if len(payload) > requests.MAX_REQUEST_BYTES:
        raise ObservationError("request_limit")
    budget.check(read=len(payload))
    starting_writes = budget.write_bytes
    with _codes(budget) as (observer, installed, verify):
        frozen = requests._FrozenRequest(payload)
        request = frozen.value()
        namespace = projection._operator(repository_id, principal)
        croot, proot = local._paths(croot, proot, [legacy_root])
        legacy_root = intake._safe(legacy_root)
        if any(not root.is_dir() for root in (croot, proot, legacy_root)):
            raise ObservationError("unconfigured")
        arguments = {"coordinator": croot, "projection": proot, "legacy": legacy_root,
                     "imports": None, "source": None, "baseline": None}
        with jobs._entry_gate(namespace, budget, arguments, installed) as gate:
            gate_context = "configured_binding_verified" if gate.store is not None else "entry_gate_not_selected"
            with ExitStack() as stack:
                cstore = stack.enter_context(_OwnedStore(croot, budget))
                stack.enter_context(projection._locked(cstore))
                pstore = stack.enter_context(_OwnedStore(proot, budget))
                stack.enter_context(projection._locked(pstore))
                vstore = stack.enter_context(_V1Store(legacy_root, budget))
                stack.enter_context(projection._locked(vstore))
                initial = [_capture(store, role) for store, role in
                           ((cstore, "coordinator"), (pstore, "projection"), (vstore, "v1"))]
                budget.reserve()
                state = local._state(cstore, pstore, namespace)
                gate.legacy(state[7])
                vcounts = _selected_v1(vstore, namespace, state[7], initial[2])
                _checkpoint("after_authority")
                disposition, key, operation, fingerprint, record = _match(state, request)
                if record is not None:
                    revision = None
                    if record["receiptSha256"]:
                        revision = local._json(pstore.read("receipts/" + record["receiptSha256"] + ".json"))["candidateRevision"]
                    record["candidateRevision"] = revision
                identity, pidentity, chead, _, phead, pgen, bases, _ = state
                readset = {"domain": FORMAT, "version": 1,
                    "stores": [_membership_basis(value) for value in initial],
                    "coordinatorHead": chead, "projectionHead": phead,
                    "installedReaderCode": installed, "observer": observer,
                    "requestSha256": local.SHA(payload), "keyHash": key, "disposition": disposition}
                counts = {"coordinatorBytes": cstore.bytes, "coordinatorEntries": cstore.files,
                    "projectionBytes": pstore.bytes, "projectionEntries": pstore.files,
                    "legacyBytes": vstore.bytes, "legacyEntries": vstore.files,
                    "ownedBytes": sum(s.bytes for s in budget.stores), "ownedEntries": sum(s.files for s in budget.stores),
                    "keys": len(state[3]["keys"]), "bases": len(bases),
                    "coordinatorGenerations": sum(p.startswith("generations/") for p in initial[0][0]),
                    "projectionGenerations": sum(p.startswith("generations/") for p in initial[1][0]),
                    "legacy": vcounts, "rawCacheEntries": 0}
                report = {"format": FORMAT, "version": 1, "scope": SCOPE,
                    "status": "historical_request_observed", "disposition": disposition,
                    "coordinatorIdentitySha256": local.SHA(local.RAW(identity)),
                    "legacyIdentitySha256": identity["legacyIdentitySha256"],
                    "writerEpochSha256": local.SHA(pidentity["writerEpoch"].encode()),
                    "namespaceDigest": local.SHA(local.RAW(namespace)), "coordinatorHeadSha256": chead,
                    "projectionHeadSha256": phead, "requestSha256": local.SHA(payload),
                    "requestFingerprint": fingerprint, "keyHash": key, "operationId": operation,
                    "record": record, "observedReadsetDigest": local.SHA(local.RAW(readset)),
                    "inspectorCodeSha256": observer, "installedReaderCodeDigest": local.SHA(local.RAW(installed)),
                    "counts": counts, "fresh": "unsupported", "capacity": "unsupported",
                    "global_rollback_detection": "unsupported", "operational_root_assignment": "unconfigured",
                    "gateContext": gate_context, "inputBoundary": "trusted_explicit_roots",
                    "operationalFenceEstablished": False,
                    "continuityEstablished": False, "limits": list(LIMITS)}
                if len(local.RAW(report)) > MAX_OUTPUT_BYTES:
                    raise ObservationError("stdout_limit")
                _checkpoint("after_serialization")
                final = [_capture(store, role) for store, role in
                         ((cstore, "coordinator"), (pstore, "projection"), (vstore, "v1"))]
                if not local._same(initial, final):
                    raise ObservationError("observation_changed")
                verify(); gate.verify()
                for store in (cstore, pstore, vstore):
                    store.verify()
                budget.reserve()
                if budget.write_bytes != starting_writes:
                    raise ObservationError("read_only_violation")
        _checkpoint("after_lock_exit")
        verify()
        report["counts"]["readPayloadBytes"] = budget.read_bytes
        report["counts"]["writePayloadBytesDelta"] = budget.write_bytes - starting_writes
        if len(local.RAW(report)) > MAX_OUTPUT_BYTES:
            raise ObservationError("stdout_limit")
    budget.check()
    return report


def _observe(croot, proot, repository_id, principal, payload, legacy_root, outer):
    outer = _budget(outer)
    with _registered_life(outer) as budget:
        result = _observe_context(croot, proot, repository_id, principal, payload, legacy_root, budget)
    outer.check()
    return result


def query_recorded_request(coordinator_root, projection_root, repository_id, principal, payload: bytes,
                           *, legacy_root, budget):
    """Observe one fixed request after whole C/P/selected-V1 validation.

    The required existing coordinator outer budget is borrowed unchanged. No
    source, writer, fresh consumer, storage-fit path, CLI or service is invoked.
    """
    try:
        return _observe(coordinator_root, projection_root, repository_id, principal, payload, legacy_root, budget)
    except ObservationError:
        raise
    except (local.LocalError, authority.AuthorityError, jobs.JobError, projection.ImportError,
            intake.IntakeError, requests.PreflightError) as error:
        raise ObservationError(getattr(error, "code", "history_unavailable")) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError,
            SyntaxError, subprocess.SubprocessError):
        raise ObservationError("history_unavailable") from None
