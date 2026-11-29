"""Bounded read-only lookup of one fixed request in local no-change history.

This internal function is not a request adapter, replay, admission or writer.
It accepts neither a V report nor a source/baseline/projection hint. A returned
observation conveys no authority to a later operation, even in the same process.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import stat
import zlib

from scripts import admin_candidate_import as projection
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_requests
from scripts import admin_source_intake as intake

REASONS = authority.REASONS | {"invalid_request", "request_limit", "unsupported_scope",
                                "idempotency_conflict"}
LIMITS = [*authority.LIMITS, "fixed_request_historical_lookup_only", "not_replay",
          "key_absence_not_proof_of_never_accepted", "not_new_request_admission",
          "returned_observation_has_no_write_authority"]
_raw, _sha = projection._raw, projection._sha


class QueryError(ValueError):
    """A fixed reason; native exceptions and request values never escape."""

    def __init__(self, code):
        self.code = code if code in REASONS else "outcome_unknown"
        super().__init__("Local recorded-request query refused (" + self.code + ").")


def _checkpoint(stage):
    """Repository tests may inject faults; no adapter accepts callbacks."""


def _code_paths():
    # These modules supply the actually called helpers, not the historical
    # writer tool set, and not every imported library or file in the repository.
    return {"query": Path(__file__).absolute(),
            "inspector": Path(authority.__file__).absolute(),
            "requests": Path(admin_requests.__file__).absolute(),
            "jobs": Path(jobs.__file__).absolute(),
            "projection": Path(projection.__file__).absolute(),
            "intake": Path(intake.__file__).absolute()}


def _read_code(fd, path, label, budget):
    budget.check()
    before = os.fstat(fd)
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_uid != os.geteuid() or before.st_size > authority.CONTROL_BYTES):
        raise QueryError("control_limit")
    os.lseek(fd, 0, os.SEEK_SET)
    raw = bytearray()
    while True:
        chunk = os.read(fd, budget.read_size(min(65_536, authority.CONTROL_BYTES + 1 - len(raw))))
        budget.check(read=len(chunk))
        if not chunk:
            break
        raw.extend(chunk)
        if len(raw) > authority.CONTROL_BYTES:
            raise QueryError("control_limit")
    metadata = authority._metadata(before)
    if (len(raw) != before.st_size or metadata != authority._metadata(os.fstat(fd))
            or metadata != authority._metadata(os.stat(path, follow_symlinks=False))):
        raise QueryError("observation_changed")
    return {"path": label, "bytes": len(raw), "rawSha256": _sha(raw),
            "mode": stat.S_IMODE(before.st_mode)}, metadata


@contextmanager
def _current_codes(budget):
    """Hold the same no-follow code FDs for both accounted observation passes."""
    opened = {}
    try:
        for label, path in sorted(_code_paths().items()):
            budget.check()
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
                         | getattr(os, "O_CLOEXEC", 0))
            opened[label] = [fd, path, None]
            opened[label][2] = _read_code(fd, path, label, budget)
        yield opened
    finally:
        failure = None
        for fd, _, _ in reversed(list(opened.values())):
            try:
                os.close(fd)
            except OSError as error:
                failure = error
        if failure is not None:
            raise failure


def _final_codes(opened, budget):
    for label, (fd, path, original) in sorted(opened.items()):
        if _read_code(fd, path, label, budget) != original:
            raise QueryError("observation_changed")


def _match(store, identity, request, fingerprint, paths, bases):
    namespace_digest, key, operation = jobs._key(identity["namespace"], request)
    if "inventory/" + key + ".json" not in paths:
        return "key_absent_current_store", key, None
    claim = authority._json(store.read("tombstones/" + key + ".json"))
    if claim["requestFingerprint"] != fingerprint:
        raise QueryError("idempotency_conflict")
    base = bases[claim["projectionDigest"]]
    provenance = base["intent"]["provenance"]
    if (provenance["sourceId"] != request["sourceId"]
            or provenance["sourceOriginRevision"] != request["expectedSourceRevision"]
            or provenance["checkedInputs"] != request["expectedInputs"]
            or provenance["releaseRevision"] != request["expectedReleaseRevision"]
            or provenance["releaseEvidence"] != request["expectedReleaseEvidence"]
            or provenance["requestFingerprint"] != fingerprint
            or claim["keyHash"] != key or claim["operationId"] != operation):
        raise QueryError("store_inconsistent")
    target = "publication/reviews/" + request["sourceId"] + ".json"
    entries = [entry for entry in base["entries"] if entry["path"] == target]
    if len(entries) != 1:
        raise QueryError("store_inconsistent")
    entry = entries[0]
    value = authority._object(store, entry["blob"], collect=True, tree_modes=(entry["mode"],))
    if (value["kind"] != "blob" or value["bytes"] != entry["bytes"]
            or value["sha256"] != entry["sha256"]
            or value["sha256"] != request["expectedInputs"]["registration_sha256"]
            or claim["target"] != target or claim["beforeSha256"] != value["sha256"]
            or claim["afterSha256"] != value["sha256"] or claim["noChange"] is not True):
        raise QueryError("store_inconsistent")
    # Preserve the old blob's noncanonical whitespace/encoding. Do not call a
    # current registration validator or reinterpret it through live input.
    try:
        registration = json.loads(value["raw"].decode("utf-8"),
            object_pairs_hook=admin_requests._unique,
            parse_constant=lambda _: admin_requests._invalid())
        if (not isinstance(registration, dict) or not isinstance(registration.get("review"), dict)
                or any(field not in registration["review"] or registration["review"][field] != item
                       for field, item in request["patch"].items())):
            raise QueryError("store_inconsistent")
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise QueryError("store_inconsistent") from None
    return "matching_recorded_no_change", key, _sha(_raw(claim))


def _query(root, repository_id, principal, payload, budget):
    budget.check()
    if type(payload) is not bytes:
        raise QueryError("invalid_request")
    if len(payload) > admin_requests.MAX_REQUEST_BYTES:
        raise QueryError("request_limit")
    budget.check(read=len(payload))
    with _current_codes(budget) as codes:
        frozen = admin_requests._FrozenRequest(payload)
        request = frozen.value()
        fingerprint = admin_requests.request_fingerprint(request)
        payload_sha = _sha(frozen.payload)
        budget.check()
        projection._operator(repository_id, principal)
        inspector, inspector_metadata = authority._code(budget)
        with authority._Store(root, budget) as store:
            with projection._locked(store):
                paths, membership = store.membership()
                _checkpoint("after_initial_scan")
                base_names = authority._layout(store, paths)
                identity, identity_sha = authority._identity(store, repository_id, principal)
                bases = {digest: authority._base(store, identity, identity_sha, digest)
                         for digest in sorted(base_names)}
                completed, present, missing = authority._inventory(
                    store, identity, identity_sha, paths, bases)
                _checkpoint("after_authority")
                disposition, key, recorded_digest = _match(
                    store, identity, request, fingerprint, paths, bases)
                _checkpoint("after_request_match")
                _checkpoint("before_final_readset")
                authority._final_readset(store, membership, inspector, inspector_metadata, budget)
                _final_codes(codes, budget)
                # Code revalidation is also inside the original lock; finish
                # with every store anchor/member, not just the selected key.
                _, final_membership = store.membership()
                if membership != final_membership:
                    raise QueryError("observation_changed")
                store.verify()
                budget.check()
                code_records = [record for _, _, (record, _) in
                                (codes[label] for label in sorted(codes))]
                basis = {"domain": "atrl-admin-request-query-readset-v1", "version": 1,
                    "controls": [store.controls[path] for path in sorted(store.controls)],
                    "objects": [store.objects[path] for path in sorted(store.objects)],
                    "missingStates": missing, "currentCode": code_records,
                    "requestBytesSha256": payload_sha, "requestFingerprint": fingerprint,
                    "keyHash": key, "disposition": disposition,
                    "recordedEvidenceDigest": recorded_digest}
                observed_digest = _sha(_raw(basis))
            _checkpoint("after_lock_exit")
            budget.check()
        budget.check()
    budget.check()
    report = {"schemaVersion": 1, "ok": True, "status": "recorded_request_observed_local",
        "disposition": disposition, "storeFormat": jobs.FORMAT,
        "requestBytesSha256": payload_sha, "requestFingerprint": fingerprint,
        "keyHash": key, "identitySha256": identity_sha,
        "namespaceDigest": _sha(_raw(identity["namespace"])),
        "observedEvidenceDigest": observed_digest, "recordedEvidenceDigest": recorded_digest,
        "queryCodeSha256": codes["query"][2][0]["rawSha256"],
        "currentCodeDigest": _sha(_raw(code_records)),
        "stagedBaseCount": len(bases), "completedNoChangeCount": completed,
        "presentDerivedStateCount": present, "missingDerivedStateCount": len(missing),
        "observedReadBytes": budget.read_bytes, "sourceAdvanced": None,
        "continuityEstablished": False, "limits": list(LIMITS)}
    # No CLI or output FD is accepted. Confirm even the bounded, nonsecret
    # return value is encodable before reporting success to an adapter.
    if len(_raw(report)) > authority.MAX_STDOUT_BYTES:
        raise QueryError("stdout_limit")
    budget.check()
    return report


def query_recorded_request(store, repository_id, principal, payload: bytes):
    """Observe one fixed request, returning only after the original lock exits."""
    budget = authority._Budget()
    try:
        return _query(store, repository_id, principal, payload, budget)
    except QueryError:
        raise
    except (authority.AuthorityError, projection.ImportError, jobs.JobError,
            admin_requests.PreflightError) as error:
        reason = {"output_changed": "observation_changed"}.get(error.code, error.code)
        raise QueryError(reason) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError,
            RecursionError, zlib.error):
        raise QueryError("outcome_unknown") from None
