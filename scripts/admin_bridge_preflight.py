"""Operator-only whole-history plus live-source observation in one lifetime.

Only an observed absent key permits private in-memory preparation. Nothing is
accepted, saved, written or published. Explicit isolated roots are not operating
root assignment, and installed-file pins are not a loaded-code fence. Storage
fit, 72E amplification and continuity remain unsupported.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import subprocess

from scripts import admin_history_observation as history
from scripts import admin_inventory as inventory
from scripts import admin_local_coordinator as local
from scripts import admin_candidate_import as projection
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_requests as requests
from scripts import admin_source_candidate as candidate
from scripts import admin_source_evidence as evidence
from scripts import admin_source_intake as intake

FORMAT = "atrl-admin-bridge-preflight-v1"
MAX_OUTPUT_BYTES = 16 * 1024
REASONS = history.REASONS | candidate._DEPENDENCY_CODES | frozenset({
    "candidate_binding_invalid", "candidate_size_limit", "candidate_entry_limit",
    "candidate_protected_field", "plan_size_limit", "consumer_changed",
    "invalid_candidate_context", "invalid_bridge_context"})
LIMITS = ["observation_not_admission_or_write_authority", "private_preparation_not_saved",
          "key_absence_only_in_observed_history", "not_prebootstrap_never_accepted",
          "storage_fit_and_72E_unsupported", "global_rollback_not_detected",
          "installed_bytes_not_loaded_code_fence", "operational_roots_unconfigured",
          "post_validation_noncooperating_changes_not_excluded",
          "old_maps_caps_and_two_None_selectors_unchanged", "not_API_or_publication"]


class BridgeError(ValueError):
    def __init__(self, code):
        self.code = code if code in REASONS else "invalid_bridge_context"
        super().__init__("Local bridge observation refused (" + self.code + ").")


def _checkpoint(stage):
    """Finite repository tests only; no caller-supplied callback or CLI."""


@contextmanager
def _owner_pin(budget):
    path = Path(__file__).absolute()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_CLOEXEC", 0))
    try:
        original = history._pin(fd, path, budget)
        def verify():
            if history._pin(fd, path, budget) != original:
                raise BridgeError("observation_changed")
        yield original[0], verify
    finally:
        os.close(fd)


def _fresh_paths(croot, proot, legacy, source, request, baseline, gate):
    if source is None or request is None or baseline is None:
        raise BridgeError("unconfigured")
    source, request, baseline = map(intake._safe, (source, request, baseline))
    local._paths(croot, proot, [legacy, source, request, baseline])
    if gate.store is not None:
        # The historical gate intentionally entered with None source inputs.
        # source() alone verifies common path/inode, not these two bindings.
        for name, path in (("source", source), ("baseline", baseline)):
            if jobs._entry_path(str(path)) != jobs._entry_path(gate.value["paths"][name]):
                raise BridgeError("entry_binding_invalid")
    return source, request, baseline


def _inspect(croot, proot, repository_id, principal, payload, legacy_root,
             source_root, request_path, baseline_snapshot, outer):
    outer = history._budget(outer)
    if croot is None or proot is None or legacy_root is None:
        raise BridgeError("unconfigured")
    if type(payload) is not bytes:
        raise BridgeError("invalid_request")
    if len(payload) > requests.MAX_REQUEST_BYTES:
        raise BridgeError("request_limit")
    outer.check(read=len(payload))
    starting_writes = outer.write_bytes
    context = None
    # Keep original observer FD / reader verification closure live THROUGH
    # registered-store detach and retained-source revalidation. Reader file
    # descriptors themselves are not retained by the existing implementation.
    with _owner_pin(outer) as (owner, verify_owner), \
            history._codes(outer) as (observer, installed, verify_readers):
        frozen = requests._FrozenRequest(payload)
        request = frozen.value()
        namespace = projection._operator(repository_id, principal)
        croot, proot = local._paths(croot, proot, [legacy_root])
        legacy_root = intake._safe(legacy_root)
        if any(not path.is_dir() for path in (croot, proot, legacy_root)):
            raise BridgeError("unconfigured")
        with history._registered_life(outer) as budget:
            arguments = {"coordinator": croot, "projection": proot, "legacy": legacy_root,
                         "imports": None, "source": None, "baseline": None}
            with jobs._entry_gate(namespace, budget, arguments, installed) as gate:
                gate_context = "configured_binding_verified" if gate.store is not None else "entry_gate_not_selected"
                with ExitStack() as stack:
                    cstore = stack.enter_context(history._OwnedStore(croot, budget))
                    stack.enter_context(projection._locked(cstore))
                    pstore = stack.enter_context(history._OwnedStore(proot, budget))
                    stack.enter_context(projection._locked(pstore))
                    vstore = stack.enter_context(history._V1Store(legacy_root, budget))
                    stack.enter_context(projection._locked(vstore))
                    stores = ((cstore, "coordinator"), (pstore, "projection"), (vstore, "v1"))
                    initial = [history._capture(store, role) for store, role in stores]
                    budget.reserve()
                    state = local._state(cstore, pstore, namespace)
                    gate.legacy(state[7])
                    vcounts = history._selected_v1(vstore, namespace, state[7], initial[2])
                    disposition, key, operation, fingerprint, record = history._match(state, request)
                    _checkpoint("after_history")
                    if disposition == "key_absent_observed":
                        source, incoming, baseline = _fresh_paths(croot, proot, legacy_root,
                            source_root, request_path, baseline_snapshot, gate)
                        context = candidate._prepare_context(source, incoming, baseline, budget,
                                                             frozen_request=frozen)
                        gate.source(context.source)
                    identity, pidentity, chead, _, phead, _, bases, _ = state
                    readset = {"domain": FORMAT, "version": 1,
                        "stores": [history._membership_basis(value) for value in initial],
                        "namespace": namespace, "coordinatorHead": chead, "projectionHead": phead,
                        "installedReaderCode": installed, "observer": observer, "owner": owner,
                        "requestSha256": local.SHA(payload), "keyHash": key, "operationId": operation,
                        "requestFingerprint": fingerprint, "disposition": disposition}
                    report = {"format": FORMAT, "version": 1,
                        "scope": "whole_history_and_private_fresh_preparation" if context else "recorded_request_history_only",
                        "status": "fresh_preparation_observed" if context else "historical_request_observed",
                        "disposition": disposition, "requestSha256": local.SHA(payload),
                        "requestFingerprint": fingerprint, "keyHash": key, "operationId": operation,
                        "namespaceDigest": local.SHA(local.RAW(namespace)),
                        "coordinatorIdentitySha256": local.SHA(local.RAW(identity)),
                        "legacyIdentitySha256": identity["legacyIdentitySha256"],
                        "writerEpochSha256": local.SHA(pidentity["writerEpoch"].encode()),
                        "coordinatorHeadSha256": chead, "projectionHeadSha256": phead,
                        "observedReadsetDigest": local.SHA(local.RAW(readset)),
                        "inspectorCodeSha256": owner, "historyObserverCodeSha256": observer,
                        "installedReaderCodeDigest": local.SHA(local.RAW(installed)),
                        "historicalRecordDigest": local.SHA(local.RAW(record)) if record is not None else None,
                        "fresh": ({"status": context.result["status"],
                            "sourceEvidenceDigest": context.result["sourceEvidence"]["evidenceDigest"],
                            "candidateSha256": context.result["candidate"]["sha256"],
                            "planDigest": context.result["planDigest"],
                            "consumerCodeSha256": context.consumer} if context else "not_inspected"),
                        "counts": {"coordinatorBytes": cstore.bytes, "coordinatorEntries": cstore.files,
                            "projectionBytes": pstore.bytes, "projectionEntries": pstore.files,
                            "legacyBytes": vstore.bytes, "legacyEntries": vstore.files,
                            "keys": len(state[3]["keys"]), "bases": len(bases), "legacy": vcounts},
                        "capacity": "unsupported", "storage_fit": "unsupported",
                        "global_rollback_detection": "unsupported", "operational_root_assignment": "unconfigured",
                        "operationalFenceEstablished": False, "continuityEstablished": False,
                        "gateContext": gate_context, "inputBoundary": "trusted_explicit_roots", "limits": list(LIMITS)}
                    if len(local.RAW(report)) > MAX_OUTPUT_BYTES:
                        raise BridgeError("stdout_limit")
                    _checkpoint("after_serialization")
                    final = [history._capture(store, role) for store, role in stores]
                    if not local._same(initial, final):
                        raise BridgeError("observation_changed")
                    verify_readers(); verify_owner(); gate.verify()
                    for store, _ in stores:
                        store.verify()
                    budget.reserve()
                    if context is not None:
                        candidate._verify_context(context)
                        gate.source(context.source)
                    if outer.write_bytes != starting_writes:
                        raise BridgeError("read_only_violation")
            _checkpoint("after_lock_exit")
        _checkpoint("after_store_detach")
        if context is not None:
            candidate._verify_context(context)
        verify_readers(); verify_owner()
        if outer.write_bytes != starting_writes:
            raise BridgeError("read_only_violation")
    _checkpoint("after_code_exit")
    outer.check()
    return report


def inspect_request(coordinator_root, projection_root, repository_id, principal, payload: bytes,
                    *, legacy_root, source_root=None, request_path=None, baseline_snapshot=None, budget):
    """Return a small observation; private source/history state never escapes.

    The existing native outer and one source sub-budget are never replenished.
    Historical matching requests do not open supplied fresh source paths.
    """
    try:
        return _inspect(coordinator_root, projection_root, repository_id, principal, payload,
                        legacy_root, source_root, request_path, baseline_snapshot, budget)
    except BridgeError:
        raise
    except (history.ObservationError, candidate.CandidateError, evidence.EvidenceError, inventory.InventoryError,
            local.LocalError, authority.AuthorityError, jobs.JobError, projection.ImportError,
            intake.IntakeError, requests.PreflightError) as error:
        raise BridgeError(getattr(error, "code", "invalid_bridge_context")) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError,
            RuntimeError, SyntaxError, RecursionError, subprocess.SubprocessError):
        raise BridgeError("invalid_bridge_context") from None
