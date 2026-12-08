"""Target-qualified, read-only history for one v1 and one reviewed v2 cut.

Lookup reads the selected original Git source, not today's values or an implicit
flattened history. It validates snapshot-stamp syntax but does NOT read/verify B.
Reconstruction independently verifies B and the complete typed inverse. Payload
reference strings retain their original issue/repository context unchanged.
"""
import hashlib
from pathlib import PurePosixPath
import subprocess

from scripts import operations_history as old

ROOT = old.ROOT
FORMAT = "atrl-operations-history-v2"
SCOPE = "operations_history_target_lookup_v2"
CONTROL = "history_refs_v2"
MOVABLE = ("verification", "evening_20261207")
SOURCE_POINTER = "/verification/evening_20261207"
DESTINATION_POINTER = "/moves/0/value"
BASE_FIELDS = {"scope", "source_revision", "legacy_source_revision", "archive_path",
               "archive_sha256", "source_pointer", "destination_pointer"}
SEAL_FIELDS = {"snapshot_revision", "snapshot_raw_sha256", "snapshot_typed_sha256"}
SOURCE_FIELDS = {"revision", "path", "id", "record_version", "updated_at", "raw_sha256", "typed_sha256"}
MAX_OUTPUT_BYTES = 2 * 1024 * 1024


def _hex(value, expression=old.HEX):
    return isinstance(value, str) and expression.fullmatch(value) is not None


def _absent(value, tokens):
    try:
        old.get(value, tokens)
    except old.HistoryError as error:
        if str(error) == "pointer_missing":
            return
        raise
    old.fail("restore_conflict")


def _legacy_refs(value):
    refs = old.references(value)
    if len(refs) != 1 or not _hex(refs[0].get("snapshot_revision"), old.REV):
        old.fail("invalid_refs")
    return refs


def _control(value, *, allow_unsealed=False):
    refs = value.get(CONTROL)
    if not isinstance(refs, list) or len(refs) != 1:
        old.fail("invalid_v2_refs")
    ref = refs[0]
    if (not isinstance(ref, dict) or set(ref) not in (BASE_FIELDS, BASE_FIELDS | SEAL_FIELDS)
            or ref["scope"] != SCOPE or not _hex(ref["source_revision"], old.REV)
            or not _hex(ref["legacy_source_revision"], old.REV)
            or ref["source_revision"] == ref["legacy_source_revision"]
            or not _hex(ref["archive_sha256"])
            or ref["source_pointer"] != SOURCE_POINTER
            or ref["destination_pointer"] != DESTINATION_POINTER):
        old.fail("invalid_v2_refs")
    old.relative(ref["archive_path"], "history")
    if set(ref) == BASE_FIELDS and not allow_unsealed:
        old.fail("unsealed_cut")
    if SEAL_FIELDS <= ref.keys() and (not _hex(ref["snapshot_revision"], old.REV)
            or not all(_hex(ref[key]) for key in ("snapshot_raw_sha256", "snapshot_typed_sha256"))):
        old.fail("invalid_snapshot_seal")
    _absent(value, MOVABLE)
    return ref


def _unsealed(ref):
    return {key: value for key, value in ref.items() if key not in SEAL_FIELDS}


def _new_source(reader, path, live, ref):
    raw = reader.read(ref["archive_path"], "history")
    if hashlib.sha256(raw).hexdigest() != ref["archive_sha256"]:
        old.fail("archive_hash_mismatch")
    archive = old.parse(raw)
    if (not isinstance(archive, dict) or set(archive) != {"format", "schema_version", "source", "moves", "controlBefore"}
            or archive["format"] != FORMAT or type(archive["schema_version"]) is not int
            or archive["schema_version"] != 2
            or old.canonical(archive["controlBefore"]) != old.canonical({CONTROL: {"present": False}})):
        old.fail("invalid_history")
    source, moves = archive["source"], archive["moves"]
    if (not isinstance(source, dict) or set(source) != SOURCE_FIELDS
            or source["revision"] != ref["source_revision"] or source["path"] != path
            or source["id"] != live["id"] or type(source["record_version"]) is not int
            or source["record_version"] < 1 or not isinstance(source["updated_at"], str)
            or not source["updated_at"] or not _hex(source["raw_sha256"]) or not _hex(source["typed_sha256"])
            or not isinstance(moves, list) or len(moves) != 1):
        old.fail("source_mismatch")
    if PurePosixPath(ref["archive_path"]).name != source["id"] + "-v" + str(source["record_version"]) + "-v2.json":
        old.fail("source_mismatch")
    raw_source = reader.blob(source["revision"], path)
    original = old.current(reader, path, raw_source)
    _legacy_refs(original)  # Preserve v1 absence/schema; do not open its archive.
    if (hashlib.sha256(raw_source).hexdigest() != source["raw_sha256"]
            or old.digest(original) != source["typed_sha256"]
            or original["record_version"] != source["record_version"]
            or original["updated_at"] != source["updated_at"] or CONTROL in original
            or old.canonical(original.get("history_refs")) != old.canonical(live.get("history_refs"))):
        old.fail("source_mismatch")
    move = moves[0]
    if (not isinstance(move, dict) or set(move) != {"sourcePointer", "valueDigest", "value", "destinationPointer"}
            or move["sourcePointer"] != SOURCE_POINTER or move["destinationPointer"] != DESTINATION_POINTER
            or not _hex(move["valueDigest"]) or old.digest(move["value"]) != move["valueDigest"]
            or old.digest(old.get(original, MOVABLE)) != move["valueDigest"]):
        old.fail("invalid_move")
    return source, original, move


def _select(reader, path, target):
    if not _hex(target, old.REV):
        old.fail("invalid_revision")
    live = old.current(reader, path)
    ref = _control(live)
    refs = _legacy_refs(live)  # Schema only: no legacy archive/Git reads here.
    if len(refs) + 1 > old.MAX_REFS:
        old.fail("invalid_refs")
    if target == ref["source_revision"]:
        if not SEAL_FIELDS <= ref.keys():
            old.fail("unsealed_cut")
        source, original, move = _new_source(reader, path, live, ref)
        return "v2", ref, source, original, move
    if target == ref["legacy_source_revision"]:
        source, move = old.archive(reader, refs[0], path, live["id"], refs)
        if source["revision"] != target:
            old.fail("source_mismatch")
        original = old.current(reader, path, reader.blob(target, path))
        return "v1", refs[0], source, original, move
    old.fail("unknown_target")


def _snapshot(reader, path, kind, ref):
    raw = reader.blob(ref["snapshot_revision"], path)
    snapshot = old.current(reader, path, raw)
    if kind == "v2":
        if (hashlib.sha256(raw).hexdigest() != ref["snapshot_raw_sha256"]
                or old.digest(snapshot) != ref["snapshot_typed_sha256"]):
            old.fail("snapshot_mismatch")
        own = _control(snapshot, allow_unsealed=True)
        _legacy_refs(snapshot)
        if SEAL_FIELDS & own.keys() or old.canonical(own) != old.canonical(_unsealed(ref)):
            old.fail("snapshot_mismatch")
    else:
        refs = old.references(snapshot)
        if len(refs) != 1:
            old.fail("invalid_refs")
        clean = lambda record: {key: value for key, value in record.items() if key != "snapshot_revision"}
        if old.canonical(clean(refs[0])) != old.canonical(clean(ref)):
            old.fail("snapshot_mismatch")
    return snapshot


def _origin(kind, ref, source, *, reconstructed):
    return {"kind": "selected_original_source", "archive_format": FORMAT if kind == "v2" else old.FORMAT,
            "archive_path": ref["archive_path"], **source,
            "snapshot_revision": ref["snapshot_revision"],
            "snapshot_verified": reconstructed, "transition_verified": reconstructed}


def _finish(reader, result):
    if len(old.canonical(result)) > MAX_OUTPUT_BYTES:
        old.fail("output_limit")
    reader.charge()
    return result


def _call(operation, issue_path, target_revision, root, requested_pointer=None):
    try:
        tokens = old.pointer(requested_pointer) if operation == "lookup" else None
        reader = old.Reader(root)
        kind, ref, source, original, move = _select(reader, issue_path, target_revision)
        if operation == "lookup":
            value = old.get(original, tokens)
            return _finish(reader, {"scope": SCOPE, "target_revision": target_revision,
                "origin": _origin(kind, ref, source, reconstructed=False),
                "pointer": requested_pointer, "value": value})
        snapshot = _snapshot(reader, issue_path, kind, ref)
        result = old.parse(old.canonical(snapshot))
        # A2 already contains the v1 ref and lacks the older moved pointer.
        # Remove only this cut's introduced control, never recursively flatten.
        result.pop(CONTROL if kind == "v2" else "history_refs", None)
        tokens = old.pointer(move["sourcePointer"])
        parent = old.get(result, tokens[:-1])
        if not isinstance(parent, dict) or tokens[-1] in parent:
            old.fail("restore_conflict")
        parent[tokens[-1]] = move["value"]
        result["record_version"], result["updated_at"] = source["record_version"], source["updated_at"]
        if old.digest(result) != source["typed_sha256"] or old.canonical(result) != old.canonical(original):
            old.fail("reconstruction_mismatch")
        return _finish(reader, {"scope": SCOPE, "target_revision": target_revision,
            "origin": _origin(kind, ref, source, reconstructed=True),
            "verification": "canonical_typed_equality", "value": result})
    except old.HistoryError as error:
        raise old.HistoryError(str(error)) from None
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError, subprocess.SubprocessError):
        raise old.HistoryError("history_unavailable") from None


def lookup_at(issue_path, requested_pointer, target_revision, *, root=ROOT):
    """Read only the exact sealed A; missing stays missing, with no B read.

    Complete stamp syntax is not proof of B or of a valid migration transition.
    The selected source and archive are verified. Unselected legacy source and
    archive availability are not required for an A2 lookup.
    """
    return _call("lookup", issue_path, target_revision, root, requested_pointer)


def reconstruct_at(issue_path, target_revision, *, root=ROOT):
    """Undo only the selected cut from sealed B; compare all typed A values."""
    return _call("reconstruct", issue_path, target_revision, root)
