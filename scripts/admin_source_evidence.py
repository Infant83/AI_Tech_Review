"""Private, read-only v2 evidence; never an admission or saved-request permit.

Returned dictionaries contain original private bytes (including the request).
Do not print them or add them to public records. The 32 MiB limit bounds the
canonical serialized envelope, not Python/native heap or physical I/O. Existing
B2a JSON parsing stays bounded by its own limits; the complete encoded size is
checked before this adapter allocates/copies the additional raw evidence.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
from pathlib import Path
import stat
import subprocess

from scripts import admin_inventory as inventory
from scripts import admin_requests as requests
from scripts import admin_source_intake as intake

FORMAT = "atrl-admin-source-evidence-v2"
MAX_EVIDENCE_BYTES = 32 * 1024 * 1024
MAX_ENTRIES = 2048  # Files, directories and installed code pins, jointly.
MAX_FILE_BYTES = intake.MAX_BLOB_BYTES
LEDGERS = ("publication/reviews", "publication/requests", "publication_changes")
MODEL = "scripts/publish_public_site.py"
LIMITS = ["private_original_bytes_do_not_publish", "read_only_support_attestation",
          "existing_B2a_readset_not_full_repository_or_build_inputs",
          "not_atomic_source_snapshot", "not_base_admission_or_candidate",
          "not_persisted_or_historical_replay", "not_authorization_or_published",
          "old_formats_caps_tool_sets_and_None_selection_unchanged"]


class EvidenceError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__("Private source evidence refused (" + code + ").")


def _checkpoint(stage):
    """Tests inject finite input changes; no caller-selected callback or CLI."""


def _raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8") + b"\n"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _identity(path):
    path = intake._safe(path)
    value = path.stat()
    return [value.st_dev, value.st_ino, stat.S_IFMT(value.st_mode),
            stat.S_IMODE(value.st_mode), value.st_size, value.st_mtime_ns]


def _source_context(source):
    return {"root": str(source.root), "gitDir": str(source.gitdir),
            "sourceCommon": str(source.common),
            "rootIdentity": _identity(source.root)[:4],
            "gitDirIdentity": _identity(source.gitdir)[:4],
            "sourceCommonIdentity": _identity(source.common)[:4]}


def _code(budget):
    # Never expand the exact historical B2a tool-name map.
    return intake._tool_hashes(budget), _sha(intake._tool_bytes(Path(__file__).resolve(), budget))


class _ReadBudget(intake._Budget):
    """Charge every returned read to the borrowed outer life, without reset."""
    def __init__(self, outer):
        super().__init__()
        self.outer = outer
        self.deadline = min(self.deadline, outer.deadline)

    def check(self, amount=0):
        self.outer.check(read=amount)
        super().check(amount)

    def read_size(self, maximum):
        return self.outer.read_size(super().read_size(maximum))


def _budget(outer):
    if (outer is None or not callable(getattr(outer, "check", None))
            or not callable(getattr(outer, "read_size", None))
            or type(getattr(outer, "deadline", None)) not in (int, float)
            or not math.isfinite(outer.deadline)):
        raise EvidenceError("invalid_budget")
    outer.check()
    return _ReadBudget(outer)


def _location(path, info, root, request, baseline):
    if info["source"]:
        return "source", path.relative_to(root).as_posix()
    if path == request:
        return "request", "request.json"
    if baseline is not None and path in {
            baseline, *(baseline.parent / name for name in
                        ("release.json", "reader-publications.json", "reader-updates.json"))}:
        return "baseline", path.relative_to(baseline.parent).as_posix()
    raise EvidenceError("readset_context_mismatch")


def _directories(tracker, root, baseline):
    result = []
    for path, members in sorted(tracker.directories.items()):
        if path in tracker.source_directories:
            context, name = "source", path.relative_to(root).as_posix()
        elif baseline is not None and path == baseline.parent:
            context, name = "baseline", "."
        else:
            raise EvidenceError("readset_context_mismatch")
        result.append({"context": context, "path": name,
                       "members": None if members is None else list(members)})
    return result


def _role(context, name, folder):
    if context != "source":
        return context
    if name == MODEL:
        return "model"
    if folder is not None and name.startswith(folder + "/dist/"):
        return "target_dist"
    return "ledger"


def _envelope(source, tracker, code, adapter, descriptor, request, baseline):
    root = source.root
    folder = None if descriptor is None else descriptor["sourceId"]
    if len(tracker.files) + len(tracker.directories) + len(code) + 1 > MAX_ENTRIES:
        raise EvidenceError("evidence_entry_limit")
    records, paths, snapshots = [], [], {}
    for path, info in sorted(tracker.files.items()):
        context, name = _location(path, info, root, request, baseline)
        if type(info["bytes"]) is not int or not 0 <= info["bytes"] <= MAX_FILE_BYTES:
            raise EvidenceError("evidence_file_limit")
        snapshots[path] = _identity(path)
        records.append({"context": context, "path": name,
                        "role": _role(context, name, folder), "mode": info["mode"],
                        "blob": info["git"], "bytes": info["bytes"],
                        "sha256": info["sha256"], "dataBase64": ""})
        paths.append(path)
    directories = _directories(tracker, root, baseline)
    if len(records) + len(directories) + len(code) + 1 > MAX_ENTRIES:
        raise EvidenceError("evidence_entry_limit")
    selected = [r for r in records if r["context"] == "source"]
    compatibility = {"selectedFilesWithin128": len(selected) <= 128,
                     "selectedBytesWithin4MiB": sum(r["bytes"] for r in selected) <= 4 * 1024 * 1024,
                     "objectsWithin1MiB": all(r["bytes"] <= 1024 * 1024 for r in selected),
                     "baseAdmissionEstablished": False}
    compatibility["inventoryScope"] = ("ledger_model_subset_only" if descriptor is None
                                       else "complete_existing_B2a_source_inputs")
    compatibility["selectedInputLimitsSatisfied"] = all(
        compatibility[key] for key in ("selectedFilesWithin128", "selectedBytesWithin4MiB", "objectsWithin1MiB"))
    target = "publication/reviews/" + folder + ".json" if folder is not None else None
    candidate = [{key: r[key] for key in ("context", "path", "mode", "blob", "bytes", "sha256")}
                 for r in selected if r["path"] == target]
    if descriptor is not None and len(candidate) != 1:
        raise EvidenceError("readset_context_mismatch")
    source_context = _source_context(source)
    _checkpoint("after_collection")
    contexts = {"source": source_context,
                "request": None if request is None else str(request),
                "baseline": None if baseline is None else str(baseline)}
    result = {"format": FORMAT, "version": 2,
              "kind": "source_ledger_census" if descriptor is None else "request_attestation",
              "contexts": contexts, "sourceRevision": source.revision, "sourceTree": source.tree,
              "fullB2aRequestValidated": descriptor is not None,
              "intake": descriptor, "evidenceInventory": records, "directories": directories,
              "candidateSelection": candidate, "toolCodeSha256": code,
              "adapterCodeSha256": adapter, "oldCandidateCompatibility": compatibility,
              "counts": {"sourceFiles": len(selected), "externalFiles": len(records) - len(selected),
                         "ledgerFiles": sum(r["role"] == "ledger" for r in records),
                         "modelFiles": sum(r["role"] == "model" for r in records),
                         "targetDistFiles": sum(r["role"] == "target_dist" for r in records),
                         "rawBytes": sum(r["bytes"] for r in records),
                         "sourceBytes": sum(r["bytes"] for r in selected)},
              "limits": [*LIMITS, *([] if descriptor is not None else ["census_only_not_request_preflight"])],
              "evidenceDigest": "0" * 64}
    # Base64 is ASCII and never JSON-escaped. This is the exact final encoded
    # length with a fixed-length digest; no raw evidence/base64 has been copied.
    expected = len(_raw(result)) + sum(4 * ((r["bytes"] + 2) // 3) for r in records)
    if expected > MAX_EVIDENCE_BYTES:
        raise EvidenceError("evidence_size_limit")
    _checkpoint("before_raw_capture")
    for path, record in zip(paths, records):
        info = tracker.files[path]
        raw = tracker.read_bytes(path, info["bytes"], boundary=info["boundary"])
        if _identity(path) != snapshots[path]:
            raise EvidenceError("input_changed")
        record["dataBase64"] = base64.b64encode(raw).decode("ascii")
    _checkpoint("before_final_validation")
    tracker.verify()
    if source.verify(root, tracker) != (source.revision, "match"):
        raise EvidenceError("input_changed")
    if _source_context(source) != source_context:
        raise EvidenceError("source_context_changed")
    if _code(tracker.budget) != (code, adapter):
        raise EvidenceError("tool_changed")
    for path, snapshot in snapshots.items():
        if _identity(path) != snapshot:
            raise EvidenceError("input_changed")
    source.guard()
    if source.head() != source.revision:
        raise EvidenceError("source_conflict")
    result.pop("evidenceDigest")
    result["evidenceDigest"] = _sha(_raw(result))
    if len(_raw(result)) != expected:
        raise EvidenceError("evidence_size_limit")
    _checkpoint("after_serialization")
    tracker.budget.check()
    return result


def _census(root, outer):
    budget = _budget(outer)
    code, adapter = _code(budget)
    source = intake._GitSource(intake._safe(root), budget)
    tracker = intake._BoundedInputs(source.root, budget)
    inventory._check_models(tracker)
    for number, name in enumerate(LEDGERS):
        tracker.ledger(source.root / name, optional=number != 0)
    return _envelope(source, tracker, code, adapter, None, None, None)


def _attest(root, request, baseline, outer):
    budget = _budget(outer)
    root, request, baseline = map(intake._safe, (root, request, baseline))
    code, adapter = _code(budget)
    frozen = requests._FrozenRequest(intake._control(request, requests.MAX_REQUEST_BYTES, budget=budget))
    descriptor, source, tracker, original_code = intake._collect_intake(
        root, request, baseline, budget, frozen_request=frozen)
    if original_code != code:
        raise EvidenceError("tool_changed")
    descriptor = {key: value for key, value in descriptor.items()
                  if key not in {"checkedAt", "observedReadBytes"}}
    return _envelope(source, tracker, code, adapter, descriptor, request, baseline)


def _call(function, *args):
    try:
        return function(*args)
    except EvidenceError:
        raise
    except (intake.IntakeError, inventory.InventoryError, requests.PreflightError) as error:
        raise EvidenceError(error.code) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError,
            SyntaxError, RecursionError, subprocess.SubprocessError) as error:
        code = getattr(error, "code", None)
        if code not in {"job_limit", "job_timeout", "import_limit", "import_timeout"}:
            code = "invalid_evidence_context"
        raise EvidenceError(code) from None


def census_source(root, *, budget):
    """Return PRIVATE original ledger/model bytes; not a request preflight.

    The required outer budget provides deadline, check(read=...) and read_size.
    Its counters/deadline are borrowed unchanged, never reset or replenished.
    """
    return _call(_census, root, budget)


def attest_request(root, request, baseline, *, budget):
    """Return PRIVATE full existing-B2a readset and one ORIGINAL registration.

    No patch is applied, no request is saved, and the result cannot authorize a
    later write. A future consumer must freshly validate its own live context.
    """
    return _call(_attest, root, request, baseline, budget)
