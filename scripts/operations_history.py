"""Read-only subtree history lookup and typed reconstruction, contract v1.

This is an explicit lookup contract, not raw-object v1 compatibility. Archived
strings keep their ORIGINAL issue/repository context. Nothing is migrated,
written, fetched, rebased or implicitly reconstructed by a lookup.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import select
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
FORMAT, SCOPE = "atrl-operations-history-v1", "operations_history_lookup_v1"
MAX_BYTES, MAX_TOTAL, MAX_DEPTH, MAX_NODES, MAX_REFS = 2 * 1024 * 1024, 8 * 1024 * 1024, 64, 50000, 16
HEX = re.compile(r"[0-9a-f]{64}\Z")
REV = re.compile(r"[0-9a-f]{40}\Z")
ISSUE = re.compile(r"OPS-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z")
# Location reviewed for this pilot, not a classifier for dated/closed records.
# Extending migration coverage requires an explicit reviewed contract change.
MOVABLE = ("verification", "legacy_cover_deployment_20261127")


class HistoryError(ValueError):
    pass


def fail(reason="invalid_history"):
    raise HistoryError(reason)


def canonical(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError):
        fail()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def parse(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                fail("duplicate_key")
            result[key] = value
        return result
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=lambda _: fail("nonfinite"))
        pending, nodes = [(value, 0)], 0
        while pending:
            item, depth = pending.pop(); nodes += 1
            if depth > MAX_DEPTH or nodes > MAX_NODES:
                fail("structure_limit")
            if isinstance(item, (dict, list)):
                pending.extend((child, depth + 1) for child in (item.values() if isinstance(item, dict) else item))
        canonical(value)
        return value
    except (ValueError, UnicodeError, RecursionError) as error:
        if isinstance(error, HistoryError):
            raise
        fail("invalid_json")


def pointer(value):
    try:
        size = len(value.encode("utf-8")) if isinstance(value, str) else 1025
    except UnicodeError:
        fail("invalid_pointer")
    if size > 1024 or (value and not value.startswith("/")):
        fail("invalid_pointer")
    if not value:
        return ()
    tokens = value[1:].split("/")
    if any(re.search(r"~(?![01])", token) for token in tokens):
        fail("invalid_pointer")
    return tuple(token.replace("~1", "/").replace("~0", "~") for token in tokens)


def get(value, tokens):
    for token in tokens:
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", token) and int(token) < len(value):
            value = value[int(token)]
        else:
            fail("pointer_missing")
    return value


def relative(value, kind):
    if not isinstance(value, str) or "\x00" in value:
        fail("unsafe_path")
    path = PurePosixPath(value)
    if path.is_absolute() or str(path) != value or any(p in {".", ".."} for p in path.parts):
        fail("unsafe_path")
    if kind == "issue":
        valid = len(path.parts) == 3 and path.parts[:2] == ("operations", "issues") and path.suffix == ".json" and ISSUE.fullmatch(path.stem)
    else:
        valid = (len(path.parts) == 4 and path.parts[:2] == ("operations", "history")
                 and re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", path.parts[2]) and path.suffix == ".json")
    if not valid:
        fail("unsafe_path")
    return path


class Reader:
    def __init__(self, root):
        self.root = Path(root).absolute()
        if self.root.resolve(strict=True) != self.root:
            fail("unsafe_root")
        self.total, self.deadline = 0, time.monotonic() + 30
        self.commits, self.blobs = set(), {}

    def charge(self, count=0):
        self.total += count
        if self.total > MAX_TOTAL or time.monotonic() > self.deadline:
            fail("input_limit")

    def read(self, name, kind):
        path = relative(name, kind); flags = os.O_RDONLY | os.O_NOFOLLOW
        fd = os.open(self.root, flags | os.O_DIRECTORY)
        try:
            for part in path.parts[:-1]:
                child = os.open(part, flags | os.O_DIRECTORY, dir_fd=fd)
                os.close(fd); fd = child
            file = os.open(path.name, flags | os.O_NONBLOCK, dir_fd=fd)
            try:
                before = os.fstat(file)
                if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > MAX_BYTES:
                    fail("input_limit")
                raw = bytearray()
                while True:
                    self.charge()
                    chunk = os.read(file, min(65536, MAX_BYTES + 1 - len(raw), MAX_TOTAL + 1 - self.total))
                    self.charge(len(chunk)); raw.extend(chunk)
                    if len(raw) > MAX_BYTES:
                        fail("input_limit")
                    if not chunk:
                        break
                attributes = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                if attributes(before) != attributes(os.fstat(file)) or attributes(before) != attributes(os.stat(path.name, dir_fd=fd, follow_symlinks=False)):
                    fail("input_changed")
                return bytes(raw)
            finally:
                os.close(file)
        finally:
            os.close(fd)

    def command(self, arguments, limit):
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
               "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0",
               "GIT_ALLOW_PROTOCOL": "", "GIT_PROTOCOL_FROM_USER": "0"}
        command = ["/usr/bin/git", "--no-optional-locks", "-C", str(self.root), "-c", "core.hooksPath=" + os.devnull,
                   "-c", "core.fsmonitor=false", "-c", "credential.helper=", "-c", "protocol.allow=never", *arguments]
        self.charge(); deadline = min(self.deadline, time.monotonic() + 10)
        child = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            raw = bytearray()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not select.select([child.stdout], [], [], remaining)[0]:
                    fail("git_unavailable")
                chunk = os.read(child.stdout.fileno(), min(65536, limit + 1 - len(raw), MAX_TOTAL + 1 - self.total))
                self.charge(len(chunk)); raw.extend(chunk)
                if len(raw) > limit:
                    fail("input_limit")
                if not chunk:
                    break
            if child.wait(timeout=max(.001, deadline - time.monotonic())):
                fail("git_unavailable")
            return bytes(raw)
        finally:
            child.stdout.close()
            if child.poll() is None:
                child.kill(); child.wait(timeout=2)

    def commit(self, revision):
        if not isinstance(revision, str) or not REV.fullmatch(revision):
            fail("invalid_revision")
        if revision not in self.commits and self.command(["cat-file", "-t", revision], 32) != b"commit\n":
            fail("invalid_revision")
        self.commits.add(revision)

    def blob(self, revision, path):
        self.commit(revision); relative(path, "issue")
        if (revision, path) in self.blobs:
            return self.blobs[(revision, path)]
        spec = revision + ":" + path
        size = self.command(["cat-file", "-s", spec], 32)
        if not re.fullmatch(rb"[0-9]+\n", size) or int(size) > MAX_BYTES:
            fail("input_limit")
        raw = self.command(["cat-file", "blob", spec], MAX_BYTES)
        if len(raw) != int(size):
            fail("input_changed")
        self.blobs[(revision, path)] = raw
        return raw


def current(reader, path, raw=None):
    relative(path, "issue")
    value = parse(reader.read(path, "issue") if raw is None else raw)
    if (not isinstance(value, dict) or value.get("id") != PurePosixPath(path).stem or value.get("uuid") != value["id"][4:]
            or type(value.get("schema_version")) is not int or value["schema_version"] != 1
            or type(value.get("record_version")) is not int or value["record_version"] < 1
            or any(not isinstance(value.get(k), str) or not value[k] for k in ("updated_at", "status", "owner_role", "next_action"))
            or not isinstance(value.get("priority"), str) or value["priority"] not in {"P0", "P1", "P2", "P3"}
            or any(not isinstance(value.get(k), dict) for k in ("authority", "verification", "recovery"))):
        fail("invalid_issue")
    return value


def references(value):
    refs = value.get("history_refs", [])
    if not isinstance(refs, list) or len(refs) > MAX_REFS:
        fail("invalid_refs")
    seen = []
    for ref in refs:
        fields = {"archive_path", "archive_sha256", "source_pointer", "destination_pointer", "scope"}
        if (not isinstance(ref, dict) or set(ref) not in (fields, fields | {"snapshot_revision"})
                or ref["scope"] != SCOPE or not isinstance(ref["archive_sha256"], str) or not HEX.fullmatch(ref["archive_sha256"])):
            fail("invalid_refs")
        relative(ref["archive_path"], "history")
        tokens = pointer(ref["source_pointer"]); pointer(ref["destination_pointer"])
        if (not tokens or tokens[0] in {"history_refs", "record_version", "updated_at"}
                or any(tokens[:len(other)] == other or other[:len(tokens)] == tokens for other in seen)):
            fail("overlapping_moves")
        if tokens != MOVABLE:
            fail("protected_move")
        try:
            get(value, tokens)
        except HistoryError as error:
            if str(error) != "pointer_missing":
                raise
        else:
            fail("restore_conflict")
        if "snapshot_revision" in ref and (not isinstance(ref["snapshot_revision"], str) or not REV.fullmatch(ref["snapshot_revision"])):
            fail("invalid_revision")
        seen.append(tokens)
    return refs


def archive(reader, ref, issue_path, issue_id, refs):
    raw = reader.read(ref["archive_path"], "history")
    if hashlib.sha256(raw).hexdigest() != ref["archive_sha256"]:
        fail("archive_hash_mismatch")
    value = parse(raw)
    if not isinstance(value, dict) or set(value) != {"format", "schema_version", "source", "moves"} or value["format"] != FORMAT or type(value["schema_version"]) is not int or value["schema_version"] != 1:
        fail()
    source, moves = value["source"], value["moves"]
    fields = {"revision", "path", "id", "record_version", "updated_at", "raw_sha256", "typed_sha256"}
    if (not isinstance(source, dict) or set(source) != fields or source["path"] != issue_path or source["id"] != issue_id
            or type(source["record_version"]) is not int or source["record_version"] < 1 or not isinstance(source["updated_at"], str)
            or any(not isinstance(source[n], str) or not HEX.fullmatch(source[n]) for n in ("raw_sha256", "typed_sha256"))
            or not isinstance(moves, list) or not 1 <= len(moves) <= MAX_REFS):
        fail()
    reader.commit(source["revision"])
    if PurePosixPath(ref["archive_path"]).name != source["id"] + "-v" + str(source["record_version"]) + ".json":
        fail("source_mismatch")
    source_raw = reader.blob(source["revision"], issue_path)
    old = current(reader, issue_path, source_raw)
    if (hashlib.sha256(source_raw).hexdigest() != source["raw_sha256"] or digest(old) != source["typed_sha256"]
            or old["record_version"] != source["record_version"] or old["updated_at"] != source["updated_at"]):
        fail("source_mismatch")
    seen, selected = [], None
    for index, move in enumerate(moves):
        if not isinstance(move, dict) or set(move) != {"sourcePointer", "valueDigest", "value", "destinationPointer"}:
            fail()
        tokens = pointer(move["sourcePointer"])
        if (not tokens or tokens[0] in {"history_refs", "record_version", "updated_at"}
                or any(tokens[:len(p)] == p or p[:len(tokens)] == tokens for p in seen)
                or move["destinationPointer"] != "/moves/" + str(index) + "/value" or move["valueDigest"] != digest(move["value"])):
            fail()
        if tokens != MOVABLE:
            fail("protected_move")
        seen.append(tokens)
        if digest(get(old, tokens)) != move["valueDigest"] or not any(
                r["archive_path"] == ref["archive_path"] and r["archive_sha256"] == ref["archive_sha256"]
                and r["source_pointer"] == move["sourcePointer"] and r["destination_pointer"] == move["destinationPointer"] for r in refs):
            fail("missing_move")
        if move["sourcePointer"] == ref["source_pointer"] and move["destinationPointer"] == ref["destination_pointer"]:
            selected = move
    if selected is None:
        fail("missing_move")
    return source, selected


def lookup(issue_path, requested_pointer, *, root=ROOT):
    reader = Reader(root); value = current(reader, issue_path); tokens = pointer(requested_pointer)
    origin = {"kind": "current", "path": issue_path, "past_verified": False,
              **{k: value[k] for k in ("id", "record_version", "updated_at")}}
    # Current context must remain readable in a shallow clone or when history
    # is unavailable. Only a moved branch asks to verify archived evidence.
    if tokens[:len(MOVABLE)] != MOVABLE:
        result = get(value, tokens); reader.charge()
        return {"origin": origin, "pointer": requested_pointer, "value": result}
    refs = references(value)
    for ref in refs:
        prefix = pointer(ref["source_pointer"])
        if tokens[:len(prefix)] == prefix:
            source, move = archive(reader, ref, issue_path, value["id"], refs)
            reader.charge()
            return {"origin": {"kind": "archive", "archive_path": ref["archive_path"], **source},
                    "pointer": requested_pointer, "value": get(move["value"], tokens[len(prefix):])}
    result = get(value, tokens); reader.charge()
    return {"origin": origin, "pointer": requested_pointer, "value": result}


def reconstruct(issue_path, *, root=ROOT):
    reader = Reader(root); live = current(reader, issue_path); refs = references(live)
    if not refs:
        fail("missing_refs")
    revisions = {ref.get("snapshot_revision") for ref in refs}
    if len(revisions) != 1:
        fail("snapshot_mismatch")
    revision = revisions.pop()
    snapshot = current(reader, issue_path, reader.blob(revision, issue_path)) if revision else live
    clean = lambda records: [{k: v for k, v in ref.items() if k != "snapshot_revision"} for ref in records]
    if canonical(clean(references(snapshot))) != canonical(clean(refs)):
        fail("snapshot_mismatch")
    result = parse(canonical(snapshot)); result.pop("history_refs", None); original = None
    for ref in refs:
        source, move = archive(reader, ref, issue_path, live["id"], refs)
        if original is not None and canonical(source) != canonical(original):
            fail("source_mismatch")
        original = source; tokens = pointer(move["sourcePointer"]); parent = get(result, tokens[:-1])
        if not isinstance(parent, dict) or tokens[-1] in parent:
            fail("restore_conflict")
        parent[tokens[-1]] = move["value"]
    result["record_version"], result["updated_at"] = original["record_version"], original["updated_at"]
    source_raw = reader.blob(original["revision"], issue_path)
    if hashlib.sha256(source_raw).hexdigest() != original["raw_sha256"] or digest(parse(source_raw)) != original["typed_sha256"] or digest(result) != original["typed_sha256"]:
        fail("reconstruction_mismatch")
    reader.charge()
    return {"origin": original, "verification": "canonical_typed_equality", "value": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    query = commands.add_parser("lookup"); query.add_argument("issue"); query.add_argument("pointer")
    restore = commands.add_parser("reconstruct"); restore.add_argument("issue")
    args = parser.parse_args(argv)
    try:
        result = lookup(args.issue, args.pointer, root=args.root) if args.command == "lookup" else reconstruct(args.issue, root=args.root)
        raw = canonical(result) + b"\n"
        if len(raw) > MAX_BYTES:
            fail("output_limit")
        sys.stdout.buffer.write(raw); return 0
    except (HistoryError, OSError, ValueError, TypeError, KeyError, UnicodeError, RecursionError, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, HistoryError) else "history_unavailable"
        sys.stdout.buffer.write(canonical({"ok": False, "reason": reason}) + b"\n"); return 1


if __name__ == "__main__":
    raise SystemExit(main())
