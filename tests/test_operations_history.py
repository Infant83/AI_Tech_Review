"""Bounded read-only history contract; Git and mutations use isolated fixtures."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import operations_history as history


def raw(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def typed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(value):
    return hashlib.sha256(typed(value)).hexdigest()


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="operations-history-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.id = "OPS-00000000-0000-4000-8000-000000000001"
        self.path = "operations/issues/" + self.id + ".json"
        self.archive_path = "operations/history/2026-12/" + self.id + "-v7.json"
        self.key = "legacy_cover_deployment_20261127"
        self.pointer = "/verification/" + self.key
        (self.root / "operations/issues").mkdir(parents=True)
        (self.root / "operations/history/2026-12").mkdir(parents=True)
        self.original = {"schema_version": 1, "id": self.id, "uuid": self.id[4:], "record_version": 7, "updated_at": "2026-12-01T00:00:00Z",
            "status": "observing", "priority": "P2", "owner_role": "ADOPT", "authority": {"enabled": False},
            "recovery": {"unknown": None}, "next_action": "retain original boundary",
            "verification": {"current": {"unknown": None}, "closedSibling": "current sibling",
                self.key: {"items": [None, True, 1, 1.0, "한글 🧪"], "a/b": {"~key": ["정확한 값"]},
                    "run_reference": "operations/runs/original.md#closed", "relative_reference": "../unchanged.md"}},
            "types": {"int": 1, "bool": True, "float": 1.0, "null": None}}
        self.original_raw = raw(self.original)
        (self.root / self.path).write_bytes(self.original_raw)
        self.git("init", "-q"); self.git("add", "operations"); self.git("commit", "-q", "-m", "source A")
        self.source = self.git("rev-parse", "HEAD").decode().strip()
        value = self.original["verification"][self.key]
        self.archived = {"format": history.FORMAT, "schema_version": 1,
            "source": {"revision": self.source, "path": self.path, "id": self.id, "record_version": 7,
                "updated_at": self.original["updated_at"], "raw_sha256": hashlib.sha256(self.original_raw).hexdigest(),
                "typed_sha256": sha(self.original)},
            "moves": [{"sourcePointer": self.pointer, "valueDigest": sha(value), "value": copy.deepcopy(value),
                "destinationPointer": "/moves/0/value"}]}
        self.live = copy.deepcopy(self.original)
        del self.live["verification"][self.key]
        self.live["record_version"], self.live["updated_at"] = 8, "2026-12-06T00:00:00Z"
        self.live["history_refs"] = [{"archive_path": self.archive_path, "archive_sha256": "0" * 64,
            "source_pointer": self.pointer, "destination_pointer": "/moves/0/value", "scope": history.SCOPE}]
        self.save_archive(); self.save_live()
        self.git("add", "operations"); self.git("commit", "-q", "-m", "migration B")
        self.snapshot = self.git("rev-parse", "HEAD").decode().strip()

    def git(self, *arguments):
        env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "History fixture", "GIT_COMMITTER_NAME": "History fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_AUTHOR_DATE": "946684800 +0000", "GIT_COMMITTER_DATE": "946684800 +0000"}
        return subprocess.run(["/usr/bin/git", "-C", str(self.root), "-c", "core.hooksPath=" + os.devnull,
            *arguments], env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10).stdout

    def save_archive(self):
        data = raw(self.archived)
        (self.root / self.archive_path).write_bytes(data)
        self.live["history_refs"][0]["archive_sha256"] = hashlib.sha256(data).hexdigest()

    def save_live(self):
        (self.root / self.path).write_bytes(raw(self.live))

    def lookup(self, pointer=None):
        return history.lookup(self.path, self.pointer if pointer is None else pointer, root=self.root)

    def reconstruct(self):
        return history.reconstruct(self.path, root=self.root)

    def rejected(self, action, reason=None):
        with self.assertRaises((history.HistoryError, OSError)) as caught:
            action()
        if reason:
            self.assertEqual(str(caught.exception), reason)

    def test_archived_descendant_preserves_original_relative_reference_context(self):
        result = self.lookup(self.pointer + "/run_reference")
        self.assertEqual(result["value"], "operations/runs/original.md#closed")
        self.assertEqual(result["origin"]["path"], self.path)
        self.assertEqual(result["origin"]["revision"], self.source)
        self.assertEqual(result["origin"]["record_version"], 7)
        self.assertEqual(self.lookup(self.pointer + "/relative_reference")["value"], "../unchanged.md")

    def test_current_lookup_does_not_hydrate_or_reassemble_closed_history(self):
        with patch.object(history, "archive", side_effect=AssertionError("hydrated unrelated archive")):
            result = self.lookup("/authority")
        self.assertEqual(result["origin"]["kind"], "current")
        self.assertIs(result["origin"]["past_verified"], False)
        self.assertIs(result["value"]["enabled"], False)
        self.assertEqual(self.lookup("/verification/closedSibling")["value"], "current sibling")
        self.assertNotIn(self.key, self.lookup("/verification")["value"])

    def test_current_status_survives_missing_B_archive_and_Git_without_past_claim(self):
        self.live["history_refs"][0]["snapshot_revision"] = "f" * 40; self.save_live()
        path = self.root / self.archive_path; archive_raw = path.read_bytes(); path.unlink()
        with patch.object(history.Reader, "command", side_effect=AssertionError("current lookup used Git")):
            current = self.lookup("/status")
            self.assertEqual(current["value"], "observing")
            self.assertIs(current["origin"]["past_verified"], False)
        self.rejected(self.lookup)
        path.write_bytes(archive_raw)
        # B is irrelevant to an archive+A lookup, but required to reconstruct
        # the migration snapshot after current fields have advanced.
        self.assertEqual(self.lookup()["origin"]["revision"], self.source)
        self.rejected(self.reconstruct, "git_unavailable")
        self.archived["source"]["revision"] = "e" * 40
        self.save_archive(); self.save_live()
        self.rejected(self.lookup, "git_unavailable")

    def test_complete_typed_reassembly_matches_all_original_keys(self):
        before = (self.root / self.path).read_bytes(), (self.root / self.archive_path).read_bytes()
        result = self.reconstruct()
        self.assertEqual(typed(result["value"]), typed(self.original))
        self.assertEqual(result["verification"], "canonical_typed_equality")
        self.assertNotEqual(typed(result["value"]), self.original_raw)
        self.assertEqual(before, ((self.root / self.path).read_bytes(), (self.root / self.archive_path).read_bytes()))
        self.assertIs(type(result["value"]["types"]["float"]), float)
        self.assertIs(type(result["value"]["types"]["int"]), int)
        self.assertIs(type(result["value"]["types"]["bool"]), bool)

    def test_later_current_fields_use_immutable_B_without_losing_C(self):
        self.live["record_version"] = 9
        self.live["updated_at"] = "2026-12-06T01:00:00Z"
        self.live["authority"] = {"enabled": True}
        self.live["next_action"] = "new current action"
        self.live["new_current_field"] = {"unknown": None}
        self.live["history_refs"][0]["snapshot_revision"] = self.snapshot
        self.save_live(); before = (self.root / self.path).read_bytes()
        self.assertIs(self.lookup("/authority/enabled")["value"], True)
        self.assertEqual(typed(self.reconstruct()["value"]), typed(self.original))
        self.assertEqual(before, (self.root / self.path).read_bytes())

    def test_current_changes_without_snapshot_ref_cannot_forge_original_reassembly(self):
        self.live["status"] = "resolved"; self.save_live()
        self.rejected(self.reconstruct, "reconstruction_mismatch")

    def test_reintroduced_current_subtree_cannot_be_shadowed_by_archive(self):
        self.live["history_refs"][0]["snapshot_revision"] = self.snapshot
        for value in (copy.deepcopy(self.original["verification"][self.key]), {"changed": True}, None):
            self.live["verification"][self.key] = value; self.save_live()
            self.rejected(self.lookup, "restore_conflict")
            self.rejected(self.reconstruct, "restore_conflict")

    def test_null_missing_UTF8_arrays_and_RFC6901_escapes_remain_distinct(self):
        self.assertIsNone(self.lookup(self.pointer + "/items/0")["value"])
        self.assertIs(self.lookup(self.pointer + "/items/1")["value"], True)
        self.assertIs(type(self.lookup(self.pointer + "/items/2")["value"]), int)
        self.assertIs(type(self.lookup(self.pointer + "/items/3")["value"]), float)
        self.assertEqual(self.lookup(self.pointer + "/items/4")["value"], "한글 🧪")
        self.assertEqual(self.lookup(self.pointer + "/a~1b/~0key/0")["value"], "정확한 값")
        for suffix in ("/absent", "/items/9", "/items/01", "/items/-"):
            self.rejected(lambda: self.lookup(self.pointer + suffix), "pointer_missing")
        for value in ("relative", "/bad~2escape", "/dangling~"):
            self.rejected(lambda: self.lookup(value), "invalid_pointer")

    def test_duplicate_nonfinite_depth_and_node_limits_fail_closed(self):
        for data in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e999}'):
            self.rejected(lambda: history.parse(data))
        self.assertNotEqual(history.digest(True), history.digest(1))
        self.assertNotEqual(history.digest(1), history.digest(1.0))
        nested = None
        for _ in range(history.MAX_DEPTH + 2):
            nested = [nested]
        self.rejected(lambda: history.parse(raw(nested)), "structure_limit")
        self.rejected(lambda: history.parse(raw([None] * history.MAX_NODES)), "structure_limit")

    def test_archive_hash_and_typed_value_tampering_are_rejected(self):
        (self.root / self.archive_path).write_bytes(raw({"tampered": True}))
        self.rejected(self.lookup, "archive_hash_mismatch")
        self.archived["moves"][0]["value"]["items"][1] = 1
        self.save_archive(); self.save_live()
        self.rejected(self.lookup)

    def test_wrong_source_id_path_raw_hash_and_schema_are_rejected(self):
        original = copy.deepcopy(self.archived)
        mutations = [("id", "OPS-00000000-0000-4000-8000-000000000002"),
            ("path", "operations/issues/OPS-00000000-0000-4000-8000-000000000002.json"),
            ("raw_sha256", "0" * 64), ("typed_sha256", "0" * 64), ("record_version", True)]
        for name, value in mutations:
            self.archived = copy.deepcopy(original); self.archived["source"][name] = value
            self.save_archive(); self.save_live(); self.rejected(self.lookup)
        self.archived = copy.deepcopy(original); self.archived["extra"] = None
        self.save_archive(); self.save_live(); self.rejected(self.lookup)

    def test_duplicate_ancestor_overlapping_missing_and_tampered_move_refs_fail(self):
        ref = copy.deepcopy(self.live["history_refs"][0])
        for other in (copy.deepcopy(ref), {**ref, "source_pointer": "/verification"}):
            self.live["history_refs"] = [ref, other]; self.save_live()
            self.rejected(self.lookup, "overlapping_moves")
        self.live["history_refs"] = [{**ref, "destination_pointer": "/moves/1/value"}]; self.save_live()
        self.rejected(self.lookup, "missing_move")
        self.live["history_refs"] = []; self.save_live()
        self.rejected(self.reconstruct, "missing_refs")

    def test_tree_SHA_and_missing_source_commit_are_not_commit_snapshots(self):
        tree = self.git("rev-parse", self.source + "^{tree}").decode().strip()
        self.live["history_refs"][0]["snapshot_revision"] = tree; self.save_live()
        self.rejected(self.reconstruct, "invalid_revision")
        self.live["history_refs"][0].pop("snapshot_revision"); self.save_live()
        self.archived["source"]["revision"] = tree; self.save_archive(); self.save_live()
        self.rejected(self.lookup, "invalid_revision")
        self.archived["source"]["revision"] = "f" * 40; self.save_archive(); self.save_live()
        self.rejected(self.lookup, "git_unavailable")

    def test_snapshot_B_refs_must_match_current_pin_and_pointer(self):
        self.live["history_refs"][0]["snapshot_revision"] = self.snapshot
        self.live["history_refs"][0]["archive_sha256"] = "0" * 64
        self.save_live(); self.rejected(self.reconstruct, "snapshot_mismatch")

    def test_unreviewed_or_protected_moves_and_missing_current_core_fields_refuse(self):
        original = copy.deepcopy(self.live)
        for pointer in ("/status", "/priority", "/authority", "/next_action", "/schedule", "/recovery",
                        "/verification/status", "/verification/latest_public_footprint", "/verification/remaining_limits"):
            self.live = copy.deepcopy(original)
            self.live["history_refs"][0]["source_pointer"] = pointer
            self.save_live(); self.rejected(self.lookup, "protected_move")
        for key in ("id", "schema_version", "status", "priority", "authority", "owner_role", "next_action", "recovery"):
            self.live = copy.deepcopy(original); self.live.pop(key); self.save_live()
            self.rejected(lambda: self.lookup(""), "invalid_issue")

    def test_traversal_absolute_outside_operations_symlinks_and_hardlinks_refuse(self):
        ref = copy.deepcopy(self.live["history_refs"][0])
        for path in ("/tmp/archive.json", "operations/history/2026-12/../escape.json", "operations/issues/other.json"):
            self.live["history_refs"] = [{**ref, "archive_path": path}]; self.save_live()
            self.rejected(self.lookup, "unsafe_path")
        self.live["history_refs"] = [ref]; self.save_live()
        archive = self.root / self.archive_path; data = archive.read_bytes(); archive.unlink()
        target = self.root / "outside.json"; target.write_bytes(data)
        archive.symlink_to(target); self.rejected(self.lookup)
        self.assertEqual(target.read_bytes(), data)
        archive.unlink(); os.link(target, archive); self.rejected(self.lookup, "input_limit")
        for path in ("../operations/issues/test.json", "/operations/issues/test.json"):
            self.rejected(lambda: history.lookup(path, "", root=self.root), "unsafe_path")

    def test_missing_archive_and_per_file_cumulative_ref_limits_refuse(self):
        archive = self.root / self.archive_path; original = archive.read_bytes()
        archive.unlink(); self.rejected(self.lookup)
        archive.write_bytes(b"x" * (history.MAX_BYTES + 1)); self.rejected(self.lookup, "input_limit")
        archive.write_bytes(original)
        with patch.object(history, "MAX_TOTAL", len((self.root / self.path).read_bytes()) + 1):
            self.rejected(self.lookup, "input_limit")
        self.live["history_refs"] *= history.MAX_REFS + 1; self.save_live()
        self.rejected(self.lookup, "invalid_refs")

    def test_real_CLI_is_readonly_returns_context_and_has_bounded_failure(self):
        command = [sys.executable, "-B", str(Path(history.__file__).resolve()), "--root", str(self.root)]
        before = (self.root / self.path).read_bytes(), (self.root / self.archive_path).read_bytes()
        for suffix in (["lookup", self.path, self.pointer + "/items/4"], ["reconstruct", self.path]):
            result = subprocess.run(command + suffix, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(result.stderr, b""); self.assertIn("origin", json.loads(result.stdout))
        result = subprocess.run(command + ["lookup", self.path, self.pointer + "/missing"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {"ok": False, "reason": "pointer_missing"})
        self.assertNotIn(str(self.root).encode(), result.stdout)
        self.assertEqual(before, ((self.root / self.path).read_bytes(), (self.root / self.archive_path).read_bytes()))

    def test_committed_pilot_pins_exact_archive_without_rebasing_payload_strings(self):
        repo = Path(__file__).resolve().parents[1]
        issue = "operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json"
        live = history.parse((repo / issue).read_bytes())
        ref = live["history_refs"][0]
        archive_raw = (repo / ref["archive_path"]).read_bytes(); archive = history.parse(archive_raw)
        self.assertEqual(hashlib.sha256(archive_raw).hexdigest(), ref["archive_sha256"])
        self.assertEqual(archive["source"]["revision"], "9c9c53c2f80af237db29ec8f012f2eb26d44acfb")
        self.assertEqual(archive["source"]["record_version"], 81)
        self.assertEqual(ref["scope"], history.SCOPE)
        move = archive["moves"][0]
        self.assertEqual(move["sourcePointer"], "/verification/legacy_cover_deployment_20261127")
        self.assertEqual(move["valueDigest"], sha(move["value"]))
        self.assertNotIn("legacy_cover_deployment_20261127", live["verification"])
        self.assertTrue(move["value"]["run_reference"].startswith("operations/runs/"))
        self.assertNotIn("snapshot_revision", archive)


if __name__ == "__main__":
    unittest.main()
