"""Closed-cohort history on private Git fixtures bearing the reviewed P1 ID."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import traceback
import unittest
from unittest.mock import patch

from scripts import operations_history as old
from scripts import operations_history_v2 as v2
from scripts import operations_history_v3 as history


def raw(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def typed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


class CohortHistoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="operations-cohort-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.path, self.id = history.ISSUE_PATH, history.ISSUE_ID
        self.h = "operations/history/2026-12/" + self.id + "-v37-cohort-v3.json"
        self.keys = [p.split("/")[-1] for p in history.SOURCE_POINTERS]
        (self.root / self.path).parent.mkdir(parents=True)
        (self.root / self.h).parent.mkdir(parents=True)
        self.git("init", "-q", "--object-format=sha1")
        value = {"schema_version": 1, "id": self.id, "uuid": self.id[4:], "record_version": 37,
            "updated_at": "2026-12-05T04:30:00Z", "status": "observing", "priority": "P1",
            "owner_role": "ADOPT", "authority": {"writer": False, "confirmed": None},
            "recovery": {"unknown": True}, "next_action": "Original next action",
            "schedule": {"state": "original", "when": "2026-12-06T05:30:00+09:00"},
            "verification": {"status": "current summary", "open_failure": {"resolved": False},
                self.keys[0]: {"relative_link": "../runs/original.md#evidence", "repository_link": "operations/source.json",
                    "items": [None, True, 1, 1.0, "한국어 🧪"], "a/b": {"~key": ["exact"]}},
                self.keys[1]: {"source_revision": "a" * 40, "source_pointer": "/original/data",
                    "archive_SHA": "b" * 64, "conclusion": "Original completed evidence"}},
            "types": {"null": None, "boolean": False, "integer": 0, "float": 0.0}}
        self.cut(value)

    def git(self, *args):
        env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Cohort fixture", "GIT_COMMITTER_NAME": "Cohort fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_AUTHOR_DATE": "946684800 +0000", "GIT_COMMITTER_DATE": "946684800 +0000"}
        return subprocess.run(["/usr/bin/git", "-C", str(self.root), "-c", "core.hooksPath=" + os.devnull, *args],
            env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10).stdout

    def commit(self, message):
        self.git("add", "operations"); self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").decode().strip()

    def write(self, path, value):
        (self.root / path).write_bytes(raw(value))

    def cut(self, value):
        self.a_value = copy.deepcopy(value)
        self.write(self.path, value); self.a_raw = (self.root / self.path).read_bytes()
        self.a = self.commit("Synthetic original A")
        self.archive = {"format": history.FORMAT, "schema_version": 3,
            "source": {"revision": self.a, "path": self.path, "id": self.id,
                "record_version": value["record_version"], "updated_at": value["updated_at"],
                "raw_sha256": sha(self.a_raw), "typed_sha256": sha(typed(value))},
            "moves": [{"sourcePointer": pointer, "valueDigest": sha(typed(value["verification"][key])),
                "value": copy.deepcopy(value["verification"][key]), "destinationPointer": "/moves/" + str(i) + "/value"}
                for i, (pointer, key) in enumerate(zip(history.SOURCE_POINTERS, self.keys))],
            "controlBefore": {key: {"present": False} for key in history.CONTROL_KEYS}}
        self.write(self.h, self.archive)
        ref = {"scope": history.SCOPE, "source_revision": self.a, "archive_path": self.h,
            "archive_sha256": sha((self.root / self.h).read_bytes()), "moves": copy.deepcopy(history.CONTROL_MOVES)}
        self.b_value = copy.deepcopy(value)
        for key in history.CONTROL_KEYS:
            self.b_value.pop(key, None)
        for key in self.keys:
            del self.b_value["verification"][key]
        self.b_value.update(record_version=value["record_version"] + 1, updated_at="2026-12-16T04:30:00Z")
        self.b_value[history.CONTROL] = ref
        self.write(self.path, self.b_value); self.b_raw = (self.root / self.path).read_bytes()
        self.b = self.commit("Synthetic migration B")
        self.live = copy.deepcopy(self.b_value)
        self.live[history.CONTROL].update(snapshot_revision=self.b, snapshot_raw_sha256=sha(self.b_raw),
                                         snapshot_typed_sha256=sha(typed(self.b_value)))
        self.live.update(record_version=value["record_version"] + 2, updated_at="2026-12-16T04:40:00Z",
                         status="completed", priority="P2", next_action="Current next action")
        self.live["authority"] = {"writer": True}
        self.live["schedule"] = {"state": "current"}
        self.save()

    def save(self):
        self.write(self.path, self.live)

    def repin(self):
        self.write(self.h, self.archive)
        self.live[history.CONTROL]["archive_sha256"] = sha((self.root / self.h).read_bytes())
        self.save()

    def reseal_b(self, value):
        self.write(self.path, value); payload = (self.root / self.path).read_bytes()
        revision = self.commit("Synthetic resealed B")
        self.live[history.CONTROL].update(snapshot_revision=revision, snapshot_raw_sha256=sha(payload),
                                         snapshot_typed_sha256=sha(typed(value)))
        self.save()

    def lookup(self, pointer="", target=None):
        return history.lookup_at(self.path, pointer, self.a if target is None else target, root=self.root)

    def reconstruct(self, target=None):
        return history.reconstruct_at(self.path, self.a if target is None else target, root=self.root)

    def rejected(self, action, reason=None):
        with self.assertRaises(old.HistoryError) as caught:
            action()
        if reason:
            self.assertEqual(str(caught.exception), reason)
        self.assertNotIn(str(self.root), str(caught.exception))
        self.assertNotIn("Original completed evidence", str(caught.exception))

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): (p.stat().st_mode & 0o777, sha(p.read_bytes()))
                for p in self.root.rglob("*") if p.is_file()}

    def test_all_A_values_exact_and_two_move_inverse_ignore_later_C(self):
        before = self.snapshot()
        for pointer in ("", "/authority", "/schedule", "/record_version", "/updated_at", *history.SOURCE_POINTERS):
            expected = self.a_value
            for token in old.pointer(pointer):
                expected = expected[token]
            result = self.lookup(pointer)
            self.assertEqual(typed(result["value"]), typed(expected))
            self.assertFalse(result["origin"]["snapshot_verified"])
            self.assertFalse(result["origin"]["transition_verified"])
        result = self.reconstruct()
        self.assertEqual(typed(result["value"]), typed(self.a_value))
        self.assertEqual(result["verification"], "canonical_typed_equality")
        self.assertTrue(result["origin"]["snapshot_verified"])
        self.assertTrue(result["origin"]["transition_verified"])
        self.assertEqual(self.snapshot(), before)

    def test_C_reintroductions_are_current_only_and_missing_A_stays_missing(self):
        self.live["verification"][self.keys[0]] = {"items": ["New current payload"]}
        self.live["new_current_key"] = None
        self.save()
        self.assertEqual(old.lookup(self.path, history.SOURCE_POINTERS[0], root=self.root)["value"],
                         {"items": ["New current payload"]})
        self.assertEqual(self.lookup(history.SOURCE_POINTERS[0])["value"], self.a_value["verification"][self.keys[0]])
        self.rejected(lambda: self.lookup("/new_current_key"), "pointer_missing")
        self.assertEqual(typed(self.reconstruct()["value"]), typed(self.a_value))

    def test_payload_context_null_types_Unicode_RFC6901_and_array_order(self):
        prefix = history.SOURCE_POINTERS[0]
        for i, value in enumerate([None, True, 1, 1.0, "한국어 🧪"]):
            actual = self.lookup(prefix + "/items/" + str(i))["value"]
            self.assertIs(type(actual), type(value)); self.assertEqual(actual, value)
        self.assertEqual(self.lookup(prefix + "/a~1b/~0key/0")["value"], "exact")
        for key in ("relative_link", "repository_link"):
            self.assertEqual(self.lookup(prefix + "/" + key)["value"], self.a_value["verification"][self.keys[0]][key])
        for pointer in ("bad", "/bad~2", "/dangling~"):
            self.rejected(lambda: self.lookup(pointer), "invalid_pointer")
        self.rejected(lambda: self.lookup(prefix + "/items/01"), "pointer_missing")

    def test_lookup_never_opens_B_but_reconstruction_requires_it(self):
        real, calls = old.Reader.blob, []
        def blob(reader, revision, path):
            calls.append(revision)
            if revision != self.a:
                raise FileNotFoundError("PRIVATE_MISSING_B")
            return real(reader, revision, path)
        with patch.object(old.Reader, "blob", blob):
            self.assertEqual(self.lookup()["value"], self.a_value)
            self.assertEqual(calls, [self.a])
            self.rejected(self.reconstruct, "history_unavailable")
        self.live[history.CONTROL]["snapshot_revision"] = "f" * 40; self.save()
        self.assertFalse(self.lookup()["origin"]["snapshot_verified"])
        self.rejected(self.reconstruct)

    def test_current_old_lookup_survives_missing_past_and_uses_C_only(self):
        (self.root / self.h).unlink()
        with patch.object(old.Reader, "command", side_effect=AssertionError("Current lookup used Git")):
            result = old.lookup(self.path, "/authority/writer", root=self.root)
        self.assertIs(result["value"], True)
        self.assertFalse(result["origin"]["past_verified"])
        self.rejected(self.lookup, "history_unavailable")

    def test_unsealed_partial_seals_and_unknown_control_fields_refuse(self):
        original = copy.deepcopy(self.live[history.CONTROL])
        for key in history.SEAL_FIELDS:
            self.live[history.CONTROL] = {k: v for k, v in original.items() if k != key}; self.save()
            self.rejected(self.lookup, "invalid_cohort_control")
        self.live[history.CONTROL] = {k: v for k, v in original.items() if k not in history.SEAL_FIELDS}; self.save()
        self.rejected(self.lookup, "invalid_cohort_control")
        for key, value in (("unknown", False), ("snapshot_revision", "HEAD"), ("snapshot_raw_sha256", None)):
            self.live[history.CONTROL] = {**original, key: value}; self.save(); self.rejected(self.lookup)

    def test_original_and_current_old_controls_must_be_absent_even_if_null(self):
        original = copy.deepcopy(self.a_value)
        for name in history.CONTROL_KEYS:
            with self.subTest(original_control=name):
                bad = copy.deepcopy(original); bad[name] = None; self.cut(bad)
                self.rejected(self.lookup, "control_conflict")
        self.cut(original)
        for name in history.CONTROL_KEYS[:2]:
            self.live[name] = None; self.save(); self.rejected(self.lookup, "control_conflict")
            del self.live[name]

    def test_control_and_archive_order_duplicate_overlap_third_and_protected_moves_refuse(self):
        ref = copy.deepcopy(self.live[history.CONTROL])
        for moves in ([ref["moves"][0]], ref["moves"] * 2, list(reversed(ref["moves"])),
                      [ref["moves"][0]] * 2,
                      [{"source_pointer": "/verification", "destination_pointer": "/moves/0/value"}, ref["moves"][1]]):
            self.live[history.CONTROL] = {**ref, "moves": moves}; self.save()
            self.rejected(self.lookup, "invalid_cohort_control")
        self.live[history.CONTROL] = ref
        original = copy.deepcopy(self.archive)
        for moves in ([original["moves"][0]], original["moves"] + [original["moves"][0]],
                      list(reversed(original["moves"])), [original["moves"][0]] * 2):
            self.archive = {**copy.deepcopy(original), "moves": moves}; self.repin()
            self.rejected(self.lookup, "invalid_move")
        self.archive = copy.deepcopy(original)
        self.archive["moves"][1]["sourcePointer"] = "/authority"; self.repin()
        self.rejected(self.lookup, "invalid_move")

    def test_rehashed_H_cannot_change_source_identity_raw_typed_or_move_types(self):
        original = copy.deepcopy(self.archive)
        for key, value in (("id", "OPS-00000000-0000-4000-8000-000000000001"), ("path", "operations/issues/other.json"),
                           ("raw_sha256", "0" * 64), ("typed_sha256", "0" * 64), ("record_version", True)):
            self.archive = copy.deepcopy(original); self.archive["source"][key] = value; self.repin()
            self.rejected(self.lookup, "source_mismatch")
        for key in history.CONTROL_KEYS:
            self.archive = copy.deepcopy(original); self.archive["controlBefore"][key]["present"] = 0; self.repin()
            self.rejected(self.lookup, "invalid_history")
        for replacement in (1, "true"):
            self.archive = copy.deepcopy(original)
            move = self.archive["moves"][0]; move["value"]["items"][1] = replacement
            move["valueDigest"] = sha(typed(move["value"])); self.repin()
            self.rejected(self.lookup, "invalid_move")

    def test_H_unknown_schema_self_or_future_seals_are_rejected(self):
        original = copy.deepcopy(self.archive)
        for key, value in (("schema_version", True), ("format", old.FORMAT), ("self_sha256", "0" * 64),
                           ("snapshot_revision", self.b)):
            self.archive = {**copy.deepcopy(original), key: value}; self.repin(); self.rejected(self.lookup)

    def test_issue_identity_and_required_current_guards_are_strictly_typed(self):
        original = copy.deepcopy(self.live)
        changes = (("id", "OPS-00000000-0000-4000-8000-000000000001"), ("uuid", "wrong"),
                   ("schema_version", True), ("record_version", True), ("record_version", 0),
                   ("updated_at", ""), ("status", None), ("owner_role", ""), ("next_action", 0),
                   ("priority", "P9"), ("authority", []), ("verification", []), ("recovery", False))
        for key, value in changes:
            self.live = {**copy.deepcopy(original), key: value}; self.save()
            with self.subTest(key=key, kind=type(value).__name__):
                self.rejected(self.lookup, "invalid_issue")

    def test_only_full_A_commit_and_fixed_issue_are_selected(self):
        for revision, reason in (("HEAD", "invalid_revision"), (self.a[:12], "invalid_revision"),
                                 (self.b, "unknown_target"), ("0" * 40, "unknown_target")):
            self.rejected(lambda: self.lookup(target=revision), reason)
        self.rejected(lambda: history.lookup_at("operations/issues/OPS-00000000-0000-4000-8000-000000000001.json",
                                               "", self.a, root=self.root), "unsupported_issue")
        tree = self.git("rev-parse", self.a + "^{tree}").decode().strip()
        self.archive["source"]["revision"] = tree
        self.live[history.CONTROL]["source_revision"] = tree; self.repin()
        self.rejected(lambda: self.lookup(target=tree), "invalid_revision")

    def test_every_protected_B_field_and_type_is_exact_despite_matching_seals(self):
        changes = (("authority", {"writer": True}), ("priority", "P0"), ("status", "changed"),
                   ("owner_role", "AEDAUT"), ("recovery", {}), ("schedule", {}),
                   ("next_action", "Unrelated changed action"), ("types", {"null": None, "boolean": 0, "integer": 0, "float": 0.0}))
        for key, value in changes:
            bad = copy.deepcopy(self.b_value); bad[key] = value; self.reseal_b(bad)
            with self.subTest(key=key):
                self.assertEqual(self.lookup("/" + key)["value"], self.a_value[key])
                self.rejected(self.reconstruct, "reconstruction_mismatch")

    def test_B_version_moved_null_unknown_key_and_unsealed_control_are_strict(self):
        cases = []
        bad = copy.deepcopy(self.b_value); bad["record_version"] += 1; cases.append(bad)
        bad = copy.deepcopy(self.b_value); bad["updated_at"] = self.a_value["updated_at"]; cases.append(bad)
        bad = copy.deepcopy(self.b_value); bad["verification"][self.keys[0]] = None; cases.append(bad)
        bad = copy.deepcopy(self.b_value); bad["new_field"] = None; cases.append(bad)
        bad = copy.deepcopy(self.b_value); bad[history.CONTROL]["snapshot_revision"] = self.b; cases.append(bad)
        for value in cases:
            self.reseal_b(value); self.rejected(self.reconstruct)
            self.assertFalse(self.lookup()["origin"]["transition_verified"])

    def test_B_raw_and_typed_seals_fail_independently_and_lookup_only_checks_syntax(self):
        original = copy.deepcopy(self.live[history.CONTROL])
        for key in ("snapshot_raw_sha256", "snapshot_typed_sha256"):
            self.live[history.CONTROL] = {**original, key: "0" * 64}; self.save()
            self.assertEqual(self.lookup()["value"], self.a_value)
            self.rejected(self.reconstruct, "snapshot_mismatch")

    def test_archive_paths_root_symlink_hardlink_and_filename_binding(self):
        original = copy.deepcopy(self.live[history.CONTROL])
        for name in ("../private.json", "/tmp/private.json", "operations/history/2026-12/../bad.json"):
            self.live[history.CONTROL] = {**original, "archive_path": name}; self.save()
            self.rejected(self.lookup, "unsafe_path")
        self.live[history.CONTROL] = original; self.save()
        path = self.root / self.h; payload = path.read_bytes(); path.unlink()
        other = self.root / "other.json"; other.write_bytes(payload); path.symlink_to(other)
        self.rejected(self.lookup, "history_unavailable")
        path.unlink(); path.write_bytes(payload)
        os.link(path, self.root / "hardlink.json"); self.rejected(self.lookup, "input_limit")
        (self.root / "hardlink.json").unlink()
        alias = self.root.parent / (self.root.name + "-alias"); alias.symlink_to(self.root)
        self.addCleanup(alias.unlink)
        self.rejected(lambda: history.lookup_at(self.path, "", self.a, root=alias), "unsafe_root")
        wrong = "operations/history/2026-12/" + self.id + "-v38-cohort-v3.json"
        (self.root / wrong).write_bytes(payload)
        self.live[history.CONTROL]["archive_path"] = wrong; self.save()
        self.rejected(self.lookup, "source_mismatch")

    def test_duplicate_nonfinite_depth_and_node_limits_are_not_normalized(self):
        for payload in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}',
                        b"[" * 70 + b"null" + b"]" * 70,
                        b"[" + b"0," * 50001 + b"0]"):
            (self.root / self.h).write_bytes(payload)
            self.live[history.CONTROL]["archive_sha256"] = sha(payload); self.save()
            self.rejected(self.lookup)

    def test_single_reader_no_public_nesting_writes_or_fetch_and_old_bytes_unchanged(self):
        before = self.snapshot()
        files = (Path(old.__file__), Path(v2.__file__))
        hashes = [sha(p.read_bytes()) for p in files]
        real_reader, readers = old.Reader, []
        class Reader(real_reader):
            def __init__(self, root):
                super().__init__(root); readers.append(self)
            def command(self, args, limit):
                self_test.assertEqual(args[0], "cat-file")
                return super().command(args, limit)
        self_test = self
        with patch.object(old, "Reader", Reader), \
             patch.object(old, "lookup", side_effect=AssertionError("v1 API nested")), \
             patch.object(old, "reconstruct", side_effect=AssertionError("v1 API nested")), \
             patch.object(v2, "lookup_at", side_effect=AssertionError("v2 API nested")), \
             patch.object(v2, "reconstruct_at", side_effect=AssertionError("v2 API nested")), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("write")), \
             patch("pathlib.Path.write_text", side_effect=AssertionError("write")), \
             patch("os.replace", side_effect=AssertionError("write")), \
             patch("os.mkdir", side_effect=AssertionError("write")):
            self.assertEqual(typed(self.reconstruct()["value"]), typed(self.a_value))
        self.assertEqual(len(readers), 1)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual([sha(p.read_bytes()) for p in files], hashes)

    def test_real_file_2MiB_limit_exact_and_one_byte_over(self):
        payload = (self.root / self.h).read_bytes()
        payload += b" " * (2 * 1024 * 1024 - len(payload))
        (self.root / self.h).write_bytes(payload)
        self.live[history.CONTROL]["archive_sha256"] = sha(payload); self.save()
        self.assertEqual(self.lookup("/status")["value"], self.a_value["status"])
        (self.root / self.h).write_bytes(payload + b" ")
        self.live[history.CONTROL]["archive_sha256"] = sha(payload + b" "); self.save()
        self.rejected(self.lookup, "input_limit")

    def test_cumulative_input_output_edges_and_charge_after_serialization(self):
        real_reader, readers = old.Reader, []
        class Reader(real_reader):
            def __init__(self, root):
                super().__init__(root); readers.append(self)
        with patch.object(old, "Reader", Reader):
            result = self.reconstruct()
        total, size = readers[0].total, len(typed(result))
        with patch.object(old, "MAX_TOTAL", total), patch.object(history, "MAX_OUTPUT_BYTES", size):
            self.assertEqual(self.reconstruct(), result)
        with patch.object(old, "MAX_TOTAL", total - 1):
            self.rejected(self.reconstruct, "input_limit")
        with patch.object(history, "MAX_OUTPUT_BYTES", size - 1):
            self.rejected(self.reconstruct, "output_limit")
        real_canonical = old.canonical
        def expire(value):
            encoded = real_canonical(value)
            if isinstance(value, dict) and value.get("scope") == history.SCOPE and "origin" in value:
                readers[-1].deadline = 0
            return encoded
        with patch.object(old, "Reader", Reader), patch.object(old, "canonical", expire):
            self.rejected(self.reconstruct, "input_limit")

    def test_final_read_close_and_dependency_error_chains_are_sanitized(self):
        real_close, real_open, target, closed = os.close, os.open, None, False
        def opened(path, *args, **kwargs):
            nonlocal target
            fd = real_open(path, *args, **kwargs)
            if os.fspath(path) == Path(self.h).name:
                target = fd
            return fd
        def close(fd):
            nonlocal closed
            real_close(fd)
            if fd == target and not closed:
                closed = True
                raise OSError("PRIVATE_COHORT_CLOSE")
        with patch("os.open", opened), patch("os.close", close):
            self.rejected(self.lookup, "history_unavailable")
        self.assertTrue(closed)
        secret = "PRIVATE_COHORT_DEPENDENCY"
        def chained(*args):
            try:
                raise OSError(secret)
            except OSError:
                old.fail("invalid_history")
        for failure in (OSError(secret), chained):
            with patch.object(old.Reader, "read", side_effect=failure):
                with self.assertRaises(old.HistoryError) as caught:
                    self.lookup()
                error = caught.exception
                self.assertTrue(error.__suppress_context__)
                self.assertNotIn(secret, "".join(traceback.format_exception(type(error), error, error.__traceback__)))

    def test_pointer_front_guard_and_parse_share_the_reader_deadline(self):
        with patch.object(old, "pointer", side_effect=AssertionError("Unbounded pointer parse")), \
             patch.object(old, "Reader", side_effect=AssertionError("Unbounded pointer read")):
            for value in (None, 1, "x" * 1025):
                self.rejected(lambda: self.lookup(value), "invalid_pointer")
        self.rejected(lambda: self.lookup("/" + "🧪" * 300), "invalid_pointer")
        real_reader, real_pointer, readers = old.Reader, old.pointer, []
        class Reader(real_reader):
            def __init__(self, root):
                super().__init__(root); readers.append(self)
        def expire(value):
            self.assertEqual(len(readers), 1)
            readers[0].deadline = 0
            return real_pointer(value)
        with patch.object(old, "Reader", Reader), patch.object(old, "pointer", expire):
            self.rejected(lambda: self.lookup("/status"), "input_limit")

    def test_resolve_runtime_failure_is_sanitized_without_changing_old_reader(self):
        with patch("pathlib.Path.resolve", side_effect=RuntimeError("PRIVATE_ROOT_SYMLINK_LOOP")):
            self.rejected(self.lookup, "history_unavailable")


if __name__ == "__main__":
    unittest.main()
