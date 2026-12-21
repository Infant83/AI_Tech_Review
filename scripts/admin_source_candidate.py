"""PRIVATE in-memory preparation of one review metadata candidate.

This operator-only consumer freshly collects the live B2a context. It neither
writes a candidate nor accepts, saves or publishes a request. Returned original
bytes include private request data: never print or put this result in public
records. Installed-file pins do not attest already loaded Python code.

The joint limits bound canonical serialized bytes and logical entries, not peak
heap. Historical readers, admission limits, tool maps and None selectors are
unchanged; this is not an operational C/P or V1 bridge.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import subprocess

from scripts import admin_inventory as inventory
from scripts import admin_requests as requests
from scripts import admin_source_evidence as evidence
from scripts import admin_source_intake as intake

FORMAT = "atrl-admin-source-candidate-v2"
MAX_PLAN_BYTES = 32 * 1024 * 1024
MAX_ENTRIES = 2048
MAX_CANDIDATE_BYTES = 1024 * 1024
FIELDS = frozenset({"subtitle", "category", "tags", "summary"})
LIMITS = ["private_original_bytes_do_not_publish", "in_memory_preparation_only",
          "not_accepted_saved_or_published", "not_authorization_or_key_admission",
          "not_persisted_or_historical_replay", "not_atomic_source_snapshot",
          "installed_file_pin_not_loaded_code_fence", "operational_C_P_and_V1_bridge_inactive",
          "old_formats_caps_tool_sets_and_None_selection_unchanged"]
_DEPENDENCY_CODES = frozenset({
    "invalid_budget", "read_budget", "deadline", "intake_timeout", "job_limit", "job_timeout",
    "import_limit", "import_timeout", "invalid_request", "request_limit", "unsupported_scope",
    "input_changed", "source_conflict", "source_context_changed", "tool_changed",
    "readset_context_mismatch", "evidence_size_limit", "evidence_entry_limit", "evidence_file_limit",
    "input_conflict", "release_changed", "revalidation_required", "source_not_verified",
    "json_file_limit", "json_total_limit", "invalid_json", "invalid_change_declaration",
    "invalid_checked_input_record", "dist_limit", "blob_limit", "descriptor_limit",
    "tree_entry_limit", "directory_limit", "git_timeout", "git_metadata_limit"})


class CandidateError(ValueError):
    """Fixed sanitized reason; dependency messages and input values are omitted."""
    def __init__(self, code):
        self.code = code
        super().__init__("Private source candidate refused (" + code + ").")


def _checkpoint(stage):
    """Finite test injection only; no caller-selected callback or CLI."""


def _consumer_pin(budget):
    return evidence._sha(intake._tool_bytes(Path(__file__).resolve(), budget))


def _blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _registration(source, tracker, descriptor, request):
    """Use exactly the original registration bytes retained by the collector."""
    folder = descriptor["sourceId"]
    name = "publication/reviews/" + folder + ".json"
    path = source.root / name
    selected = [item for item in descriptor["inputs"] if item["path"] == name]
    if len(selected) != 1 or path not in tracker.files:
        raise CandidateError("candidate_binding_invalid")
    info = tracker.files[path]
    raw = tracker.frozen_payload(path)
    if len(raw) > MAX_CANDIDATE_BYTES:
        raise CandidateError("candidate_size_limit")
    original = {"context": "source", "path": name, "mode": info["mode"],
                "blob": info["git"], "bytes": info["bytes"], "sha256": info["sha256"]}
    if (not info["source"] or info["mode"] not in {"100644", "100755"}
            or any(selected[0][key] != original[key] for key in ("path", "mode", "blob", "bytes", "sha256"))
            or len(raw) != info["bytes"] or evidence._sha(raw) != info["sha256"]
            or _blob(raw) != info["git"]):
        raise CandidateError("candidate_binding_invalid")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=inventory._unique,
                       parse_constant=lambda _: inventory._invalid_json())
    native = requests.validate_review_registration
    native(value, folder + ".json", inventory.PublicReview, inventory.PublicTranslation, inventory.PublicAgent)
    patch = request["patch"]
    if (request["sourceId"] != folder or request["operation"] != descriptor["operation"]
            or requests.request_fingerprint(request) != descriptor["requestFingerprint"]
            or not patch or not set(patch).issubset(FIELDS)):
        raise CandidateError("candidate_binding_invalid")
    # Shallow containers keep every protected value unchanged; no normalization
    # of the scientific registration or request text is performed.
    merged = {**value, "review": {**value["review"], **patch}}
    if ({key: item for key, item in merged.items() if key != "review"}
            != {key: item for key, item in value.items() if key != "review"}
            or {key: item for key, item in merged["review"].items() if key not in FIELDS}
            != {key: item for key, item in value["review"].items() if key not in FIELDS}):
        raise CandidateError("candidate_protected_field")
    native(merged, folder + ".json", inventory.PublicReview, inventory.PublicTranslation, inventory.PublicAgent)
    changed = sorted(key for key in patch if value["review"][key] != patch[key])
    candidate_raw = evidence._raw(merged) if changed else raw
    if len(candidate_raw) > MAX_CANDIDATE_BYTES:
        raise CandidateError("candidate_size_limit")
    return original, candidate_raw, changed


class _PreparedContext:
    """Private live collector state; never a returned permit or public handle."""
    def __init__(self, **values):
        self.__dict__.update(values)


def _prepare_context(root, request, baseline, outer, *, frozen_request=None):
    budget = evidence._budget(outer)
    consumer = _consumer_pin(budget)  # Before the sole parse of caller input.
    _checkpoint("after_consumer_pin")
    code, adapter = evidence._code(budget)
    root, request, baseline = map(intake._safe, (root, request, baseline))
    frozen = (requests._FrozenRequest(intake._control(request, requests.MAX_REQUEST_BYTES, budget=budget))
              if frozen_request is None else frozen_request)
    descriptor, source, tracker, original_code = intake._collect_intake(
        root, request, baseline, budget, frozen_request=frozen)
    if original_code != code:
        raise CandidateError("tool_changed")
    # Preserve the original digest, operation, fingerprint, input mapping and
    # tool map. Only the producer's two volatile fields are omitted.
    descriptor = {key: value for key, value in descriptor.items()
                  if key not in {"checkedAt", "observedReadBytes"}}
    if len(tracker.files) + len(tracker.directories) + len(code) + 3 > MAX_ENTRIES:
        raise CandidateError("candidate_entry_limit")
    source_context = evidence._source_context(source)
    input_identities = {path: evidence._identity(path) for path in tracker.files}
    original, raw, changed = _registration(source, tracker, descriptor, frozen.value())
    _checkpoint("after_candidate")
    # Exactly one live envelope, after candidate construction. No prior success
    # dictionary or repeated attestation can substitute for this final check.
    full = evidence._envelope(source, tracker, code, adapter, descriptor, request, baseline)
    if full["candidateSelection"] != [original]:
        raise CandidateError("candidate_binding_invalid")
    candidate = {"context": "source", "path": original["path"], "mode": original["mode"],
                 "blob": _blob(raw), "bytes": len(raw), "sha256": evidence._sha(raw),
                 "dataBase64": "", "changedFields": changed}
    result = {"format": FORMAT, "version": 2, "kind": "private_candidate_preparation",
              "status": "candidate_prepared" if changed else "no_change",
              "sourceEvidence": full, "originalSelection": full["candidateSelection"],
              "candidate": candidate, "consumerCodeSha256": consumer,
              "limits": LIMITS[:], "planDigest": "0" * 64}
    # The producer bounded its raw capture independently. Reuse that exact
    # object, without deep copying or editing it. Check the whole wrapper before
    # the consumer's additional base64 allocation; ASCII base64 is unescaped.
    expected = len(evidence._raw(result)) + 4 * ((len(raw) + 2) // 3)
    if expected > MAX_PLAN_BYTES:
        raise CandidateError("plan_size_limit")
    _checkpoint("before_candidate_encoding")
    candidate["dataBase64"] = base64.b64encode(raw).decode("ascii")
    result.pop("planDigest")
    result["planDigest"] = evidence._sha(evidence._raw(result))
    if len(evidence._raw(result)) != expected:
        raise CandidateError("plan_size_limit")
    _checkpoint("after_serialization")
    return _PreparedContext(root=root, request=request, baseline=baseline, budget=budget,
        frozen=frozen, source=source, tracker=tracker, consumer=consumer, code=code,
        adapter=adapter, source_context=source_context, input_identities=input_identities,
        result=result)


def _verify_context(context):
    # Reuse the very same source sub-budget, not a new adapter with reset
    # source counters/deadline. All reads still charge its original outer.
    root, source, tracker, budget = context.root, context.source, context.tracker, context.budget
    # Keep the original live readset through the wrapper's serialization. A
    # consumer-file pin alone cannot detect a late source, request or baseline
    # change. Revalidate the same context without parsing or attesting again;
    # every additional read uses the already-consumed borrowed budget.
    tracker.verify()
    if source.verify(root, tracker) != (source.revision, "match"):
        raise CandidateError("input_changed")
    if evidence._source_context(source) != context.source_context:
        raise CandidateError("source_context_changed")
    if evidence._code(budget) != (context.code, context.adapter):
        raise CandidateError("tool_changed")
    # The raw/membership verifier does not establish mode or inode identity.
    for path, identity in context.input_identities.items():
        if evidence._identity(path) != identity:
            raise CandidateError("input_changed")
    if _consumer_pin(budget) != context.consumer:
        raise CandidateError("consumer_changed")
    source.guard()
    if source.head() != source.revision:
        raise CandidateError("source_conflict")
    budget.check()


def _prepare(root, request, baseline, outer):
    context = _prepare_context(root, request, baseline, outer)
    _verify_context(context)
    return context.result


def prepare_request_candidate(root, request, baseline, *, budget):
    """Return PRIVATE original evidence and one unpersisted metadata candidate.

    The supplied read/deadline budget is borrowed unchanged, including any
    already consumed reads. No source, Git, store, CLI or HTTP mutation occurs.
    """
    try:
        return _prepare(root, request, baseline, budget)
    except CandidateError:
        raise
    except (evidence.EvidenceError, intake.IntakeError, inventory.InventoryError,
            requests.PreflightError) as error:
        code = error.code if error.code in _DEPENDENCY_CODES else "invalid_candidate_context"
        raise CandidateError(code) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError,
            SyntaxError, RecursionError, subprocess.SubprocessError):
        raise CandidateError("invalid_candidate_context") from None
