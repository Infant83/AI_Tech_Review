"""Target-qualified history on small, self-contained local Git fixtures."""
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
from scripts import operations_history_v2 as history


def raw(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def typed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(typed(value)).hexdigest()


class TargetHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="history-v2-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.id = "OPS-00000000-0000-4000-8000-000000000001"
        self.path = "operations/issues/" + self.id + ".json"
        self.h1 = "operations/history/2026-12/" + self.id + "-v7.json"
        self.h2 = "operations/history/2026-12/" + self.id + "-v9-v2.json"
        self.old_key, self.new_key = old.MOVABLE[-1], history.MOVABLE[-1]
        (self.root / self.path).parent.mkdir(parents=True)
        (self.root / self.h1).parent.mkdir(parents=True)
        self.a1_value = {"schema_version": 1, "id": self.id, "uuid": self.id[4:],
            "record_version": 7, "updated_at": "2026-12-01T00:00:00Z", "status": "observing",
            "priority": "P2", "owner_role": "ADOPT", "authority": {"enabled": False},
            "recovery": {"unknown": None}, "next_action": "original action",
            "verification": {"status": "original current", self.old_key: {"old": "exact first payload"}},
            "types": {"missingIsAbsent": None, "bool": True, "int": 1, "float": 1.0}}
        self.write(self.path, self.a1_value)
        self.git("init", "-q"); self.a1 = self.commit("source A1")
        self.archive1 = self.archive(old.FORMAT, 1, self.a1, self.a1_value,
                                    "/verification/" + self.old_key)
        self.write(self.h1, self.archive1)
        ref1 = {"archive_path": self.h1, "archive_sha256": self.file_sha(self.h1),
            "source_pointer": "/verification/" + self.old_key,
            "destination_pointer": "/moves/0/value", "scope": old.SCOPE}
        self.b1_value = copy.deepcopy(self.a1_value)
        del self.b1_value["verification"][self.old_key]
        self.b1_value.update(record_version=8, updated_at="2026-12-07T00:00:00Z", history_refs=[ref1])
        self.write(self.path, self.b1_value); self.b1 = self.commit("migration B1")
        self.a2_value = copy.deepcopy(self.b1_value)
        self.a2_value["history_refs"][0]["snapshot_revision"] = self.b1
        self.a2_value.update(record_version=9, updated_at="2026-12-08T00:00:00Z")
        self.payload = {"archive_reference": self.h1, "archive_SHA": self.file_sha(self.h1),
            "source_pointer": "/verification/" + self.old_key, "relative_reference": "../original.md#section",
            "items": [None, True, 1, 1.0, "한국어 🧪"], "a/b": {"~key": ["exact"]}}
        self.a2_value["verification"][self.new_key] = self.payload
        self.write(self.path, self.a2_value); self.a2 = self.commit("later source A2")
        self.archive2 = self.archive(history.FORMAT, 2, self.a2, self.a2_value, history.SOURCE_POINTER)
        self.archive2["controlBefore"] = {history.CONTROL: {"present": False}}
        self.write(self.h2, self.archive2)
        ref2 = {"scope": history.SCOPE, "source_revision": self.a2, "legacy_source_revision": self.a1,
            "archive_path": self.h2, "archive_sha256": self.file_sha(self.h2),
            "source_pointer": history.SOURCE_POINTER, "destination_pointer": "/moves/0/value"}
        self.b2_value = copy.deepcopy(self.a2_value)
        del self.b2_value["verification"][self.new_key]
        self.b2_value.update(record_version=10, updated_at="2026-12-08T01:00:00Z", history_refs_v2=[ref2])
        self.write(self.path, self.b2_value)
        self.b2_raw = (self.root / self.path).read_bytes()
        self.b2 = self.commit("migration B2")
        self.live = copy.deepcopy(self.b2_value)
        self.live[history.CONTROL][0].update(snapshot_revision=self.b2,
            snapshot_raw_sha256=hashlib.sha256(self.b2_raw).hexdigest(), snapshot_typed_sha256=digest(self.b2_value))
        self.live.update(record_version=11, updated_at="2026-12-08T02:00:00Z", next_action="new action")
        self.live["authority"]["enabled"] = True
        self.live["verification"]["status"] = "new current"
        self.save()

    def git(self, *arguments):
        env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "History fixture", "GIT_COMMITTER_NAME": "History fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "GIT_AUTHOR_DATE": "946684800 +0000", "GIT_COMMITTER_DATE": "946684800 +0000"}
        return subprocess.run(["/usr/bin/git", "-C", str(self.root), "-c", "core.hooksPath=" + os.devnull,
            *arguments], env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10).stdout

    def commit(self, message):
        self.git("add", "operations"); self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").decode().strip()

    def write(self, path, value):
        (self.root / path).write_bytes(raw(value))

    def file_sha(self, path):
        return hashlib.sha256((self.root / path).read_bytes()).hexdigest()

    def archive(self, format_name, version, revision, value, pointer):
        payload = value["verification"][pointer.split("/")[-1]]
        return {"format": format_name, "schema_version": version,
            "source": {"revision": revision, "path": self.path, "id": self.id,
                "record_version": value["record_version"], "updated_at": value["updated_at"],
                "raw_sha256": self.file_sha(self.path), "typed_sha256": digest(value)},
            "moves": [{"sourcePointer": pointer, "valueDigest": digest(payload),
                "value": copy.deepcopy(payload), "destinationPointer": "/moves/0/value"}]}

    def save(self):
        self.write(self.path, self.live)

    def repin_archive(self):
        self.write(self.h2, self.archive2)
        self.live[history.CONTROL][0]["archive_sha256"] = self.file_sha(self.h2)
        self.save()

    def lookup(self, pointer="/authority", target=None):
        return history.lookup_at(self.path, pointer, self.a2 if target is None else target, root=self.root)

    def reconstruct(self, target=None):
        return history.reconstruct_at(self.path, self.a2 if target is None else target, root=self.root)

    def rejected(self, action, reason=None):
        with self.assertRaises(old.HistoryError) as caught:
            action()
        if reason is not None:
            self.assertEqual(str(caught.exception), reason)
        self.assertNotIn(str(self.root), str(caught.exception))
        self.assertNotIn("exact first payload", str(caught.exception))

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): (p.stat().st_mode & 0o777, self.file_sha(p.relative_to(self.root)))
                for p in self.root.rglob("*") if p.is_file()}

    def test_two_selected_originals_and_complete_inverse_keep_exact_A2_old_refs(self):
        before = self.snapshot()
        for target, value in ((self.a1, self.a1_value), (self.a2, self.a2_value)):
            with self.subTest(target=target):
                restored = self.reconstruct(target)
                self.assertEqual(typed(restored["value"]), typed(value))
                self.assertTrue(restored["origin"]["transition_verified"])
                self.assertEqual(self.lookup("/authority/enabled", target)["value"], False)
                self.assertFalse(self.lookup("/authority/enabled", target)["origin"]["snapshot_verified"])
        a2 = self.reconstruct()["value"]
        self.assertEqual(a2["history_refs"], self.a2_value["history_refs"])
        self.assertNotIn(history.CONTROL, a2)
        self.assertNotIn(self.old_key, a2["verification"])
        self.assertEqual(typed(old.reconstruct(self.path, root=self.root)["value"]), typed(self.a1_value))
        self.assertEqual(self.snapshot(), before)

    def test_missing_never_hydrates_another_target_null_types_and_refs_stay_exact(self):
        self.rejected(lambda: self.lookup("/verification/" + self.old_key), "pointer_missing")
        self.rejected(lambda: self.lookup(history.SOURCE_POINTER, self.a1), "pointer_missing")
        self.assertIsNone(self.lookup(history.SOURCE_POINTER + "/items/0")["value"])
        self.assertIs(self.lookup(history.SOURCE_POINTER + "/items/1")["value"], True)
        self.assertIs(type(self.lookup(history.SOURCE_POINTER + "/items/2")["value"]), int)
        self.assertIs(type(self.lookup(history.SOURCE_POINTER + "/items/3")["value"]), float)
        self.assertEqual(self.lookup(history.SOURCE_POINTER + "/items/4")["value"], "한국어 🧪")
        self.assertEqual(self.lookup(history.SOURCE_POINTER + "/a~1b/~0key/0")["value"], "exact")
        for key in ("archive_reference", "archive_SHA", "source_pointer", "relative_reference"):
            self.assertEqual(self.lookup(history.SOURCE_POINTER + "/" + key)["value"], self.payload[key])
        for pointer in ("relative", "/bad~2", "/dangling~"):
            self.rejected(lambda: self.lookup(pointer), "invalid_pointer")
        self.rejected(lambda: self.lookup(history.SOURCE_POINTER + "/items/01"), "pointer_missing")

    def test_A2_has_no_dependency_on_old_archive_or_old_source_and_lookup_reads_no_B(self):
        (self.root / self.h1).unlink()
        real_blob, real_commit = old.Reader.blob, old.Reader.commit
        calls = []
        def blob(reader, revision, path):
            calls.append(revision)
            self.assertEqual(revision, self.a2)
            return real_blob(reader, revision, path)
        def commit(reader, revision):
            self.assertNotIn(revision, (self.a1, self.b1))
            return real_commit(reader, revision)
        with patch.object(old.Reader, "blob", blob), patch.object(old.Reader, "commit", commit):
            self.assertEqual(self.lookup(history.SOURCE_POINTER)["value"], self.payload)
        self.assertEqual(calls, [self.a2])
        with patch.object(old.Reader, "commit", commit):
            self.assertEqual(typed(self.reconstruct()["value"]), typed(self.a2_value))
        self.rejected(lambda: self.lookup(target=self.a1), "history_unavailable")

    def test_lookup_checks_stamp_syntax_but_does_not_claim_or_require_snapshot_availability(self):
        ref = self.live[history.CONTROL][0]
        for key in history.SEAL_FIELDS:
            original = ref[key]
            ref[key] = ("f" * 40 if key == "snapshot_revision" else "0" * 64)
            self.save()
            result = self.lookup()
            self.assertFalse(result["origin"]["transition_verified"])
            self.assertFalse(result["origin"]["snapshot_verified"])
            self.rejected(self.reconstruct)
            ref[key] = original
        for key in history.SEAL_FIELDS:
            ref[key] = "invalid"; self.save()
            self.rejected(self.lookup, "invalid_snapshot_seal")
            ref[key] = self.live[history.CONTROL][0][key] = (self.b2 if key == "snapshot_revision" else
                hashlib.sha256(self.b2_raw).hexdigest() if key == "snapshot_raw_sha256" else digest(self.b2_value))
        self.save()
        ref.pop("snapshot_revision"); self.save()
        self.rejected(self.lookup, "invalid_v2_refs")
        for key in history.SEAL_FIELDS:
            ref.pop(key, None)
        self.save(); self.rejected(self.lookup, "unsealed_cut")

    def test_A1_lookup_needs_only_its_archive_and_source_not_either_B(self):
        (self.root / self.h2).unlink()
        real_blob = old.Reader.blob
        def blob(reader, revision, path):
            self.assertEqual(revision, self.a1)
            return real_blob(reader, revision, path)
        with patch.object(old.Reader, "blob", blob):
            result = self.lookup("/verification/" + self.old_key, self.a1)
        self.assertEqual(result["value"], self.a1_value["verification"][self.old_key])
        self.assertFalse(result["origin"]["transition_verified"])

    def test_current_v1_lookup_stays_available_without_archives_or_Git(self):
        (self.root / self.h1).unlink(); (self.root / self.h2).unlink()
        with patch.object(old.Reader, "command", side_effect=AssertionError("current lookup used Git")):
            result = old.lookup(self.path, "/authority/enabled", root=self.root)
        self.assertIs(result["value"], True)
        self.assertIs(result["origin"]["past_verified"], False)

    def test_unknown_duplicate_alias_tree_and_unselected_sources_are_not_auto_chosen(self):
        for target, reason in (("HEAD", "invalid_revision"), (self.b2, "unknown_target"), ("f" * 40, "unknown_target")):
            self.rejected(lambda: self.lookup(target=target), reason)
        self.live[history.CONTROL].append(copy.deepcopy(self.live[history.CONTROL][0])); self.save()
        self.rejected(self.lookup, "invalid_v2_refs")
        self.live[history.CONTROL].pop()
        self.live[history.CONTROL][0]["legacy_source_revision"] = self.a2; self.save()
        self.rejected(self.lookup, "invalid_v2_refs")
        self.live[history.CONTROL][0]["legacy_source_revision"] = self.a1
        tree = self.git("rev-parse", self.a2 + "^{tree}").decode().strip()
        self.live[history.CONTROL][0]["source_revision"] = tree
        self.archive2["source"]["revision"] = tree; self.repin_archive()
        self.rejected(lambda: self.lookup(target=tree), "invalid_revision")

    def test_archive_hash_source_identity_typed_value_and_control_before_tampering_refuse(self):
        (self.root / self.h2).write_bytes(b"{}")
        self.rejected(self.lookup, "archive_hash_mismatch")
        original = copy.deepcopy(self.archive2)
        mutations = [("source", "id", "OPS-00000000-0000-4000-8000-000000000002"),
            ("source", "path", "operations/issues/OPS-00000000-0000-4000-8000-000000000002.json"),
            ("source", "raw_sha256", "0" * 64), ("source", "typed_sha256", "0" * 64),
            ("source", "record_version", True), ("controlBefore", history.CONTROL, {"present": 0})]
        for group, key, value in mutations:
            self.archive2 = copy.deepcopy(original); self.archive2[group][key] = value; self.repin_archive()
            with self.subTest(group=group, key=key):
                self.rejected(self.lookup)
        self.archive2 = copy.deepcopy(original)
        self.archive2["moves"][0]["value"]["items"][1] = 1
        self.archive2["moves"][0]["valueDigest"] = digest(self.archive2["moves"][0]["value"])
        self.repin_archive(); self.rejected(self.lookup, "invalid_move")

    def test_reintroduced_moved_values_protected_or_overlapping_moves_and_oldref_changes_refuse(self):
        for value in (self.payload, {"changed": True}, None):
            self.live["verification"][self.new_key] = copy.deepcopy(value); self.save()
            self.rejected(self.lookup, "restore_conflict"); self.rejected(self.reconstruct, "restore_conflict")
        del self.live["verification"][self.new_key]
        ref = self.live[history.CONTROL][0]
        for pointer in ("/authority", "/verification", "/history_refs", "/history_refs_v2", "/verification/status"):
            ref["source_pointer"] = pointer; self.save(); self.rejected(self.lookup, "invalid_v2_refs")
        ref["source_pointer"] = history.SOURCE_POINTER
        self.live["history_refs"][0]["archive_sha256"] = "0" * 64; self.save()
        self.rejected(self.lookup, "source_mismatch")

    def test_reconstruction_cannot_fold_unrelated_B_changes_into_A2(self):
        bad = copy.deepcopy(self.b2_value)
        bad["authority"]["enabled"] = True
        self.write(self.path, bad); wrong_b = self.commit("not a pure migration B")
        ref = self.live[history.CONTROL][0]
        ref.update(snapshot_revision=wrong_b, snapshot_raw_sha256=self.file_sha(self.path), snapshot_typed_sha256=digest(bad))
        self.save()
        self.assertEqual(self.lookup("/authority/enabled")["value"], False)
        self.rejected(self.reconstruct, "reconstruction_mismatch")

    def test_sealed_A2_and_B2_cannot_shadow_the_old_v1_missing_pointer(self):
        shadow_a = copy.deepcopy(self.a2_value)
        shadow_a["verification"][self.old_key] = {"reintroduced": True}
        self.write(self.path, shadow_a)
        shadow_revision = self.commit("invalid shadow source A2")
        self.archive2["source"].update(revision=shadow_revision,
            raw_sha256=self.file_sha(self.path), typed_sha256=digest(shadow_a))
        self.write(self.h2, self.archive2)
        ref = copy.deepcopy(self.b2_value[history.CONTROL][0])
        ref.update(source_revision=shadow_revision, archive_sha256=self.file_sha(self.h2))
        shadow_b = copy.deepcopy(shadow_a)
        del shadow_b["verification"][self.new_key]
        shadow_b.update(record_version=10, updated_at=self.b2_value["updated_at"], history_refs_v2=[ref])
        self.write(self.path, shadow_b)
        shadow_raw = (self.root / self.path).read_bytes()
        shadow_snapshot = self.commit("invalid matching shadow B2")
        ref.update(snapshot_revision=shadow_snapshot,
            snapshot_raw_sha256=hashlib.sha256(shadow_raw).hexdigest(), snapshot_typed_sha256=digest(shadow_b))
        self.live[history.CONTROL] = [ref]
        self.save()  # Today's C omits the old pointer; it cannot repair past A2.
        self.rejected(lambda: self.lookup(target=shadow_revision), "restore_conflict")
        self.rejected(lambda: self.reconstruct(shadow_revision), "restore_conflict")

    def test_paths_symlinks_hardlinks_duplicate_nonfinite_and_deep_inputs_fail_closed(self):
        ref = self.live[history.CONTROL][0]
        for path in ("../private.json", "/tmp/private.json", "operations/history/2026-12/../bad.json"):
            ref["archive_path"] = path; self.save(); self.rejected(self.lookup, "unsafe_path")
        ref["archive_path"] = self.h2; self.save()
        real = self.root / self.h2; data = real.read_bytes(); real.unlink()
        elsewhere = self.root / "outside.json"; elsewhere.write_bytes(data); real.symlink_to(elsewhere)
        self.rejected(self.lookup, "history_unavailable")
        real.unlink(); real.write_bytes(data)
        os.link(real, self.root / "hardlink.json")
        self.rejected(self.lookup, "input_limit")
        (self.root / "hardlink.json").unlink()
        for invalid in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b"[" * 70 + b"null" + b"]" * 70):
            real.write_bytes(invalid); ref["archive_sha256"] = self.file_sha(self.h2); self.save()
            self.rejected(self.lookup)

    def test_native_error_details_are_suppressed_in_rendered_exception_chains(self):
        secret = "PRIVATE_SYNTHETIC_HISTORY_INPUT_DETAIL"

        def chained_error(*args):
            try:
                raise OSError(secret)
            except OSError:
                old.fail("invalid_history")

        for failure, reason in ((OSError(secret), "history_unavailable"),
                                (chained_error, "invalid_history")):
            with self.subTest(reason=reason), patch.object(old.Reader, "read", side_effect=failure):
                with self.assertRaises(old.HistoryError) as caught:
                    self.lookup()
                error = caught.exception
                self.assertEqual(str(error), reason)
                self.assertTrue(error.__suppress_context__)
                rendered = "".join(traceback.format_exception(type(error), error, error.__traceback__))
                self.assertNotIn(secret, rendered)

    def test_one_cumulative_reader_output_and_input_exact_edges_and_final_deadline(self):
        readers = []
        original_reader = old.Reader
        class Reader(original_reader):
            def __init__(self, root):
                super().__init__(root); readers.append(self)
        with patch.object(old, "Reader", Reader), \
             patch.object(old, "lookup", side_effect=AssertionError("public v1 budget reset")), \
             patch.object(old, "reconstruct", side_effect=AssertionError("public v1 budget reset")):
            result = self.reconstruct()
        self.assertEqual(len(readers), 1)
        total, size = readers[0].total, len(typed(result))
        with patch.object(old, "MAX_TOTAL", total), patch.object(history, "MAX_OUTPUT_BYTES", size):
            self.assertEqual(self.reconstruct(), result)
        with patch.object(old, "MAX_TOTAL", total - 1):
            self.rejected(self.reconstruct, "input_limit")
        with patch.object(history, "MAX_OUTPUT_BYTES", size - 1):
            self.rejected(self.reconstruct, "output_limit")
        with patch.object(old, "MAX_REFS", 1):
            self.rejected(self.lookup, "invalid_refs")
        real_canonical = old.canonical
        def late(value):
            encoded = real_canonical(value)
            if isinstance(value, dict) and value.get("scope") == history.SCOPE and "origin" in value:
                readers[-1].deadline = 0
            return encoded
        with patch.object(old, "Reader", Reader), patch.object(old, "canonical", late):
            self.rejected(self.reconstruct, "input_limit")


if __name__ == "__main__":
    unittest.main()
