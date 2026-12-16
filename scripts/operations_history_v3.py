"""Read-only history of one reviewed, closed two-branch cohort.

The original Git issue A supplies every requested value. Lookup verifies H/A
and seal syntax without opening B. Reconstruction verifies sealed B and the
complete typed inverse; current business values never fill historical data.
Payload reference strings retain their original issue/repository context.
"""
import hashlib
from pathlib import PurePosixPath
import re
import subprocess

from scripts import operations_history as old

ROOT = old.ROOT
FORMAT = "atrl-operations-history-cohort-v3"
SCOPE = "operations_history_closed_cohort_v3"
CONTROL = "history_cohort_v3"
ISSUE_ID = "OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db"
ISSUE_PATH = "operations/issues/" + ISSUE_ID + ".json"
SOURCE_POINTERS = ("/verification/printer_lineage_delivery_20261205_midday",
                   "/verification/prepared_entry_source_budget_20261206")
CONTROL_MOVES = [{"source_pointer": path, "destination_pointer": "/moves/" + str(i) + "/value"}
                 for i, path in enumerate(SOURCE_POINTERS)]
CONTROL_KEYS = ("history_refs", "history_refs_v2", CONTROL)
SOURCE_FIELDS = {"revision", "path", "id", "record_version", "updated_at", "raw_sha256", "typed_sha256"}
BASE_FIELDS = {"scope", "source_revision", "archive_path", "archive_sha256", "moves"}
SEAL_FIELDS = {"snapshot_revision", "snapshot_raw_sha256", "snapshot_typed_sha256"}
MAX_OUTPUT_BYTES = 2 * 1024 * 1024


def _fail(reason):
    raise old.HistoryError(reason)


def _hex(value, length=64):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{" + str(length) + "}", value) is not None


def _get(value, tokens):
    for token in tokens:
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", token) and int(token) < len(value):
            value = value[int(token)]
        else:
            _fail("pointer_missing")
    return value


def _issue(raw):
    value = old.parse(raw)
    if (not isinstance(value, dict) or value.get("id") != ISSUE_ID or value.get("uuid") != ISSUE_ID[4:]
            or type(value.get("schema_version")) is not int or value["schema_version"] != 1
            or type(value.get("record_version")) is not int or value["record_version"] < 1
            or any(not isinstance(value.get(k), str) or not value[k] for k in ("updated_at", "status", "owner_role", "next_action"))
            or value.get("priority") not in ("P0", "P1", "P2", "P3")
            or any(not isinstance(value.get(k), dict) for k in ("authority", "verification", "recovery"))):
        _fail("invalid_issue")
    return value


def _no_controls(value, names):
    if any(name in value for name in names):
        _fail("control_conflict")


def _control(value, *, unsealed=False):
    _no_controls(value, CONTROL_KEYS[:2])
    ref = value.get(CONTROL)
    expected = BASE_FIELDS if unsealed else BASE_FIELDS | SEAL_FIELDS
    if (not isinstance(ref, dict) or set(ref) != expected or ref["scope"] != SCOPE
            or not _hex(ref["source_revision"], 40) or not _hex(ref["archive_sha256"])
            or old.canonical(ref["moves"]) != old.canonical(CONTROL_MOVES)):
        _fail("invalid_cohort_control")
    # Reader enforces the complete archive path policy before opening it. Also
    # validate syntax for an unsealed snapshot without another file read.
    path = PurePosixPath(ref["archive_path"]) if isinstance(ref["archive_path"], str) else None
    if (path is None or path.is_absolute() or path.as_posix() != ref["archive_path"]
            or len(path.parts) != 4 or path.parts[:2] != ("operations", "history")
            or any(part in {".", ".."} for part in path.parts) or "\x00" in ref["archive_path"]
            or not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", path.parts[2]) or path.suffix != ".json"):
        _fail("unsafe_path")
    if not unsealed and (not _hex(ref["snapshot_revision"], 40)
            or not all(_hex(ref[key]) for key in ("snapshot_raw_sha256", "snapshot_typed_sha256"))):
        _fail("invalid_snapshot_seal")
    return ref


def _source(reader, ref):
    raw = reader.read(ref["archive_path"], "history")
    if hashlib.sha256(raw).hexdigest() != ref["archive_sha256"]:
        _fail("archive_hash_mismatch")
    archive = old.parse(raw)
    before = {name: {"present": False} for name in CONTROL_KEYS}
    if (not isinstance(archive, dict) or set(archive) != {"format", "schema_version", "source", "moves", "controlBefore"}
            or archive["format"] != FORMAT or type(archive["schema_version"]) is not int
            or archive["schema_version"] != 3 or old.canonical(archive["controlBefore"]) != old.canonical(before)):
        _fail("invalid_history")
    source = archive["source"]
    if (not isinstance(source, dict) or set(source) != SOURCE_FIELDS
            or source["revision"] != ref["source_revision"] or source["path"] != ISSUE_PATH or source["id"] != ISSUE_ID
            or type(source["record_version"]) is not int or source["record_version"] < 1
            or not isinstance(source["updated_at"], str) or not source["updated_at"]
            or not _hex(source["raw_sha256"]) or not _hex(source["typed_sha256"])
            or PurePosixPath(ref["archive_path"]).name != ISSUE_ID + "-v" + str(source["record_version"]) + "-cohort-v3.json"):
        _fail("source_mismatch")
    raw_a = reader.blob(source["revision"], ISSUE_PATH)
    original = _issue(raw_a)
    _no_controls(original, CONTROL_KEYS)
    if (hashlib.sha256(raw_a).hexdigest() != source["raw_sha256"] or old.digest(original) != source["typed_sha256"]
            or original["record_version"] != source["record_version"] or original["updated_at"] != source["updated_at"]):
        _fail("source_mismatch")
    moves = archive["moves"]
    if not isinstance(moves, list) or len(moves) != 2:
        _fail("invalid_move")
    for index, move in enumerate(moves):
        if (not isinstance(move, dict) or set(move) != {"sourcePointer", "valueDigest", "value", "destinationPointer"}
                or move["sourcePointer"] != SOURCE_POINTERS[index]
                or move["destinationPointer"] != CONTROL_MOVES[index]["destination_pointer"]
                or not _hex(move["valueDigest"]) or old.digest(move["value"]) != move["valueDigest"]
                or old.canonical(_get(original, old.pointer(SOURCE_POINTERS[index]))) != old.canonical(move["value"])):
            _fail("invalid_move")
    return source, original, moves


def _snapshot(reader, ref, source):
    raw = reader.blob(ref["snapshot_revision"], ISSUE_PATH)
    value = _issue(raw)
    own = _control(value, unsealed=True)
    if (hashlib.sha256(raw).hexdigest() != ref["snapshot_raw_sha256"]
            or old.digest(value) != ref["snapshot_typed_sha256"]
            or old.canonical(own) != old.canonical({k: v for k, v in ref.items() if k not in SEAL_FIELDS})
            or value["record_version"] != source["record_version"] + 1
            or value["updated_at"] == source["updated_at"]):
        _fail("snapshot_mismatch")
    for path in SOURCE_POINTERS:
        try:
            _get(value, old.pointer(path))
        except old.HistoryError as error:
            if str(error) == "pointer_missing":
                continue
            raise
        _fail("restore_conflict")
    return value


def _call(operation, issue_path, target, root, requested_pointer=None):
    try:
        if issue_path != ISSUE_PATH:
            _fail("unsupported_issue")
        if not _hex(target, 40):
            _fail("invalid_revision")
        if operation == "lookup" and (type(requested_pointer) is not str or len(requested_pointer) > 1024):
            _fail("invalid_pointer")
        reader = old.Reader(root)
        tokens = old.pointer(requested_pointer) if operation == "lookup" else None
        live = _issue(reader.read(ISSUE_PATH, "issue"))
        ref = _control(live)
        if target != ref["source_revision"]:
            _fail("unknown_target")
        source, original, moves = _source(reader, ref)
        if operation == "lookup":
            value = _get(original, tokens)
        else:
            value = old.parse(old.canonical(_snapshot(reader, ref, source)))
            del value[CONTROL]
            for move in moves:
                path = old.pointer(move["sourcePointer"])
                parent = _get(value, path[:-1])
                if not isinstance(parent, dict) or path[-1] in parent:
                    _fail("restore_conflict")
                parent[path[-1]] = move["value"]
            value["record_version"], value["updated_at"] = source["record_version"], source["updated_at"]
            if old.canonical(value) != old.canonical(original) or old.digest(value) != source["typed_sha256"]:
                _fail("reconstruction_mismatch")
        reconstructed = operation == "reconstruct"
        result = {"scope": SCOPE, "target_revision": target, "origin": {"kind": "selected_original_source",
            "archive_format": FORMAT, "archive_path": ref["archive_path"], **source,
            "snapshot_revision": ref["snapshot_revision"], "snapshot_verified": reconstructed,
            "transition_verified": reconstructed}, "value": value}
        if reconstructed:
            result["verification"] = "canonical_typed_equality"
        else:
            result["pointer"] = requested_pointer
        if len(old.canonical(result)) > MAX_OUTPUT_BYTES:
            _fail("output_limit")
        reader.charge()
        return result
    except old.HistoryError as error:
        raise old.HistoryError(str(error)) from None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError, RuntimeError, subprocess.SubprocessError):
        raise old.HistoryError("history_unavailable") from None


def lookup_at(issue_path, requested_pointer, target_revision, *, root=ROOT):
    """Verify the cohort H/A and return exact A; never open or certify B."""
    return _call("lookup", issue_path, target_revision, root, requested_pointer)


def reconstruct_at(issue_path, target_revision, *, root=ROOT):
    """Verify sealed B and undo exactly both moves; compare all typed A."""
    return _call("reconstruct", issue_path, target_revision, root)
