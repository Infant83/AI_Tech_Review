"""Private synthetic readsets only; fixture execution belongs to runtime owner."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import admin_source_evidence as evidence
from scripts import admin_source_intake as intake
from scripts import admin_inventory as inventory
from scripts import admin_requests as requests
from scripts import admin_request_jobs as synthetic
from scripts import admin_local_coordinator as local
from scripts import admin_projection_jobs as old
from scripts.publication_intent import review_inputs


class Budget:
    def __init__(self, limit=128 * 1024 * 1024, used=0):
        self.limit, self.read_bytes = limit, used
        self.deadline = time.monotonic() + 180

    def check(self, *, read=0):
        self.read_bytes += read
        if self.read_bytes > self.limit:
            raise evidence.EvidenceError("read_budget")
        if time.monotonic() > self.deadline:
            raise evidence.EvidenceError("deadline")

    def read_size(self, maximum):
        self.check()
        return min(maximum, self.limit + 1 - self.read_bytes)


class SourceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name).resolve()
        self.parent.chmod(0o700)
        (self.parent / ".keep").write_bytes(b"")
        self.fixture = self.parent / "fixture"
        synthetic.initialize_sandbox(self.fixture)
        self.source = self.fixture / "repo"
        self.request = self.fixture / "example-request.json"
        self.baseline = self.fixture / "baseline/snapshot.json"
        self.registration = self.source / "publication/reviews" / (synthetic.FOLDER + ".json")
        self.data = json.loads(self.request.read_bytes())

    def attest(self, budget=None):
        return evidence.attest_request(self.source, self.request, self.baseline,
                                       budget=budget if budget is not None else Budget())

    def census(self, budget=None):
        return evidence.census_source(self.source, budget=budget if budget is not None else Budget())

    def snapshot(self):
        return {p.relative_to(self.fixture).as_posix(): (p.stat().st_mode & 0o777,
                    hashlib.sha256(p.read_bytes()).hexdigest())
                for p in self.fixture.rglob("*") if p.is_file()}

    def commit(self):
        inputs = review_inputs(self.source, synthetic.FOLDER)
        intent = self.source / "publication/requests" / (synthetic.FOLDER + ".json")
        intent.write_bytes(synthetic._raw({"version": 2, "review": synthetic.FOLDER, **inputs}))
        files = {p.relative_to(self.source).as_posix(): p.read_bytes()
                 for p in self.source.rglob("*") if p.is_file()
                 and ".git" not in p.relative_to(self.source).parts}
        tree = synthetic._tree(self.source, files)
        previous = synthetic._ref(self.source, "refs/heads/main")
        revision = synthetic._commit(self.source, tree, {"synthetic": "evidence fixture"}, previous)
        synthetic._git(self.source, "update-ref", "refs/heads/main", revision, previous)
        synthetic._git(self.source, "read-tree", revision)
        self.data["expectedSourceRevision"], self.data["expectedInputs"] = revision, inputs
        self.request.write_bytes(synthetic._raw(self.data))

    def refused(self, function=None, reason=None):
        with self.assertRaises(evidence.EvidenceError) as caught:
            (function or self.attest)()
        if reason is not None:
            self.assertEqual(caught.exception.code, reason)
        for private in (str(self.parent), self.data["idempotencyKey"], self.data["patch"]["summary"]):
            self.assertNotIn(private, str(caught.exception))
        return caught.exception.code

    @staticmethod
    def raw_entries(result):
        return {(r["context"], r["path"]): base64.b64decode(r["dataBase64"], validate=True)
                for r in result["evidenceInventory"]}

    def test_full_frozen_B2a_raw_readset_one_original_selection_and_zero_writes(self):
        before = self.snapshot()
        real_run = intake._GitSource.run
        def readonly(source, *args, **kwargs):
            self.assertIn(args[0], {"version", "rev-parse", "cat-file", "ls-tree", "for-each-ref"})
            return real_run(source, *args, **kwargs)
        real_parse = requests.parse_request
        with patch.object(requests, "parse_request", wraps=real_parse) as parsed, \
             patch.object(intake._GitSource, "run", readonly), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("API wrote")), \
             patch("pathlib.Path.write_text", side_effect=AssertionError("API wrote")), \
             patch("os.replace", side_effect=AssertionError("API wrote")), \
             patch("os.mkdir", side_effect=AssertionError("API wrote")):
            result = self.attest()
        self.assertEqual(parsed.call_count, 1)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(result["format"], evidence.FORMAT)
        self.assertTrue(result["fullB2aRequestValidated"])
        self.assertEqual(result["toolCodeSha256"], result["intake"]["toolCodeSha256"])
        self.assertEqual(set(result["toolCodeSha256"]), intake._tool_paths())
        self.assertNotIn("scripts/admin_source_evidence.py", result["toolCodeSha256"])
        self.assertEqual(result["adapterCodeSha256"], hashlib.sha256(Path(evidence.__file__).read_bytes()).hexdigest())
        raw = self.raw_entries(result)
        self.assertEqual(raw[("request", "request.json")], self.request.read_bytes())
        for name in ("snapshot.json", "release.json", "reader-publications.json", "reader-updates.json"):
            self.assertEqual(raw[("baseline", name)], (self.baseline.parent / name).read_bytes())
        descriptor = result["intake"]
        source_names = {r["path"] for r in result["evidenceInventory"] if r["context"] == "source"}
        self.assertEqual(source_names, {r["path"] for r in descriptor["inputs"]})
        for record in descriptor["inputs"]:
            data = raw[("source", record["path"])]
            self.assertEqual(data, (self.source / record["path"]).read_bytes())
            self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
        self.assertEqual(len(result["candidateSelection"]), 1)
        candidate = result["candidateSelection"][0]
        self.assertEqual(candidate["path"], self.registration.relative_to(self.source).as_posix())
        self.assertEqual(candidate["sha256"], hashlib.sha256(self.registration.read_bytes()).hexdigest())
        self.assertNotEqual(json.loads(raw[("source", candidate["path"])])["review"]["summary"], self.data["patch"]["summary"])
        digest = result.pop("evidenceDigest")
        self.assertEqual(digest, hashlib.sha256(evidence._raw(result)).hexdigest())

    def test_census_is_partial_complete_ledgers_and_model_but_never_request_preflight(self):
        registration = json.loads(self.registration.read_bytes())
        for number in range(180):
            value = copy.deepcopy(registration)
            folder = "2026-11-21_fixture-" + str(number)
            value["review"]["folder"] = folder
            value["review"]["tags"] = ["한국어", "fixture"]
            (self.registration.parent / (folder + ".json")).write_bytes(synthetic._raw(value))
        self.commit()
        before = self.snapshot()
        census = self.census()
        self.assertFalse(census["fullB2aRequestValidated"])
        self.assertIsNone(census["intake"])
        self.assertEqual(census["candidateSelection"], [])
        self.assertEqual(census["counts"]["ledgerFiles"], 183)
        self.assertEqual(census["counts"]["modelFiles"], 1)
        full = self.attest()
        self.assertTrue(full["fullB2aRequestValidated"])
        self.assertEqual(full["counts"]["ledgerFiles"], 183)
        self.assertEqual(len(full["candidateSelection"]), 1)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(full["oldCandidateCompatibility"]["selectedFilesWithin128"])
        self.assertFalse(full["oldCandidateCompatibility"]["baseAdmissionEstablished"])
        self.assertEqual(local.MAX_SELECTED_FILES, 128)
        self.assertIsNone(old.ENTRY_NAMESPACE_SHA256)
        self.assertIsNone(old.ENTRY_BINDING_ROOT)
        with self.assertRaises(local.LocalError) as caught:
            local._selected([{"bytes": 1}] * 181)
        self.assertEqual(caught.exception.code, "base_limit")

    def test_large_binary_dist_is_retained_despite_old_object_and_total_limits(self):
        path = self.source / synthetic.FOLDER / "dist/review_ko.pdf"
        payload = b"\x00\xffPDF\n" + b"x" * (4 * 1024 * 1024)
        path.write_bytes(payload)
        self.commit()
        result = self.attest()
        self.assertEqual(self.raw_entries(result)[("source", path.relative_to(self.source).as_posix())], payload)
        self.assertEqual(len(result["candidateSelection"]), 1)
        self.assertFalse(result["oldCandidateCompatibility"]["objectsWithin1MiB"])
        self.assertFalse(result["oldCandidateCompatibility"]["selectedBytesWithin4MiB"])
        self.assertTrue(result["fullB2aRequestValidated"])

    def test_late_request_baseline_model_dist_and_membership_changes_refuse(self):
        targets = [self.request, self.baseline, self.source / evidence.MODEL,
                   self.source / synthetic.FOLDER / "dist/index.html"]
        for target in targets:
            original = target.read_bytes()
            def change(stage):
                if stage == "before_final_validation":
                    target.write_bytes(original + b"\n")
            with self.subTest(target=target.name), patch.object(evidence, "_checkpoint", change):
                self.refused(reason="input_changed")
            target.write_bytes(original)
        extra = self.source / "publication_changes/late.json"
        def membership(stage):
            if stage == "before_final_validation":
                extra.write_bytes(b"{}\n")
        with patch.object(evidence, "_checkpoint", membership):
            self.refused(reason="input_changed")

    def test_late_source_head_and_common_identity_changes_refuse(self):
        previous = self.data["expectedSourceRevision"]
        advanced = None
        def advance(stage):
            nonlocal advanced
            if stage == "before_final_validation":
                tree = synthetic._git(self.source, "rev-parse", previous + "^{tree}").decode().strip()
                advanced = synthetic._commit(self.source, tree, {"synthetic": "late head only"}, previous)
                synthetic._git(self.source, "update-ref", "refs/heads/main", advanced, previous)
        with patch.object(evidence, "_checkpoint", advance):
            self.refused(reason="source_conflict")
        synthetic._git(self.source, "update-ref", "refs/heads/main", previous, advanced)
        def replace_common(stage):
            if stage == "before_final_validation":
                backup = self.parent / "original-common"
                (self.source / ".git").rename(backup)
                shutil.copytree(backup, self.source / ".git")
        with patch.object(evidence, "_checkpoint", replace_common):
            self.refused(reason="source_context_changed")

    def test_original_tool_or_adapter_pin_change_refuses(self):
        real = intake._tool_bytes
        for name in ("admin_requests.py", "admin_source_evidence.py"):
            changed = False
            def checkpoint(stage):
                nonlocal changed
                if stage == "after_collection":
                    changed = True
            def bytes_for(path, budget=None):
                raw = real(path, budget)
                return raw + b"\n" if changed and Path(path).name == name else raw
            with self.subTest(name=name), patch.object(evidence, "_checkpoint", checkpoint), \
                 patch.object(intake, "_tool_bytes", bytes_for):
                self.refused(reason="tool_changed")

    def test_strict_json_symlink_wrong_request_and_unclassified_external_context_refuse(self):
        ledger = self.source / "publication_changes/fixture.json"
        original = ledger.read_bytes()
        for invalid, reason in ((b'{"a":1,"a":2}', "duplicate_json_key"),
                                (b'{"a":NaN}', "invalid_json"), (b'{"a":Infinity}', "invalid_json")):
            ledger.write_bytes(invalid)
            self.refused(self.census, reason)
        ledger.write_bytes(original)
        target = self.parent / "ledger-copy.json"
        target.write_bytes(original)
        ledger.unlink(); ledger.symlink_to(target)
        self.refused(self.census, "input_symlink")
        ledger.unlink(); ledger.write_bytes(original)
        self.data["expectedInputs"]["registration_sha256"] = "0" * 64
        self.request.write_bytes(synthetic._raw(self.data))
        self.refused(reason="input_conflict")
        self.data["expectedInputs"] = review_inputs(self.source, synthetic.FOLDER)
        self.request.write_bytes(synthetic._raw(self.data))
        extra = self.parent / "unclassified.bin"; extra.write_bytes(b"private")
        collect = intake._collect_intake
        def extra_read(*args, **kwargs):
            result = collect(*args, **kwargs)
            result[2].file(extra, boundary=extra.parent)
            return result
        with patch.object(intake, "_collect_intake", extra_read):
            self.refused(reason="readset_context_mismatch")

    def test_optional_absence_is_retained_distinct_from_empty_directory(self):
        changes = self.source / "publication_changes"
        shutil.rmtree(changes)
        self.commit()
        absent = self.census()
        value = next(r for r in absent["directories"] if r["path"] == "publication_changes")
        self.assertIsNone(value["members"])
        changes.mkdir()
        empty = self.census()
        self.assertEqual(next(r for r in empty["directories"] if r["path"] == "publication_changes")["members"], [])

    def test_malformed_and_deep_model_or_JSON_errors_are_bounded_and_private(self):
        model = self.source / evidence.MODEL
        original = model.read_bytes()
        marker = b"PRIVATE_SYNTHETIC_MODEL_BODY_MUST_NOT_ESCAPE"
        malformed = original + b"\n" + marker + b" = (\n"
        annotation = b"    summary: str\n"
        self.assertIn(annotation, original)
        # The model checker unparses each field annotation. A large top-level
        # expression may parse successfully and never be traversed by it.
        deep_ast = original.replace(annotation,
            b"    summary: " + b"str+" * 5000 + b"str\n", 1) + b"\n# " + marker + b"\n"
        for raw in (malformed, deep_ast):
            model.write_bytes(raw)
            with self.subTest(kind="malformed" if raw == malformed else "deep_AST"):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    self.census()
                self.assertEqual(caught.exception.code, "invalid_evidence_context")
                self.assertNotIn(marker.decode(), str(caught.exception))
                self.assertNotIn(str(self.parent), str(caught.exception))
        model.write_bytes(original)
        ledger = self.source / "publication_changes/fixture.json"
        depth = min(sys.getrecursionlimit() + 100, 10000)
        # Python/C decoder depth accounting differs across supported versions.
        # One missing close makes this invalid even when a parser accepts the
        # finite depth; recursion normalization is separately exercised below.
        ledger.write_bytes(b"[" * depth + b'"PRIVATE_SYNTHETIC_JSON_BODY_MUST_NOT_ESCAPE"' + b"]" * (depth - 1))
        with self.assertRaises(evidence.EvidenceError) as caught:
            self.census()
        self.assertEqual(caught.exception.code, "invalid_json")
        self.assertNotIn("PRIVATE_SYNTHETIC_JSON_BODY", str(caught.exception))

    def test_dependency_recursion_and_subprocess_exceptions_are_sanitized(self):
        secret = "PRIVATE_SYNTHETIC_DEPENDENCY_DETAIL"
        errors = (RecursionError(secret), subprocess.SubprocessError(secret),
                  subprocess.TimeoutExpired([secret], 1, output=secret))
        for error in errors:
            with self.subTest(kind=type(error).__name__), \
                 patch.object(inventory, "_check_models", side_effect=error):
                with self.assertRaises(evidence.EvidenceError) as caught:
                    self.census()
                self.assertEqual(caught.exception.code, "invalid_evidence_context")
                self.assertNotIn(secret, str(caught.exception))

    def test_encoded_size_preflight_exact_and_one_byte_over_before_raw_copy(self):
        first = self.attest()
        size = len(evidence._raw(first))
        with patch.object(evidence, "MAX_EVIDENCE_BYTES", size):
            self.assertEqual(self.attest(), first)
        checkpoints = []
        with patch.object(evidence, "MAX_EVIDENCE_BYTES", size - 1), \
             patch.object(evidence, "_checkpoint", checkpoints.append):
            self.refused(reason="evidence_size_limit")
        self.assertNotIn("before_raw_capture", checkpoints)

    def test_joint_entries_and_file_limit_exact_edges(self):
        first = self.census()
        count = len(first["evidenceInventory"]) + len(first["directories"]) + len(first["toolCodeSha256"]) + 1
        largest = max(r["bytes"] for r in first["evidenceInventory"])
        with patch.object(evidence, "MAX_ENTRIES", count), patch.object(evidence, "MAX_FILE_BYTES", largest):
            self.assertEqual(self.census(), first)
        with patch.object(evidence, "MAX_ENTRIES", count - 1):
            self.refused(self.census, "evidence_entry_limit")
        with patch.object(evidence, "MAX_FILE_BYTES", largest - 1):
            self.refused(self.census, "evidence_file_limit")

    def test_same_outer_budget_actual_reads_and_final_deadline_are_not_reset(self):
        budget = Budget(used=123)
        self.attest(budget)
        exact = budget.read_bytes
        self.assertGreater(exact, 123)
        self.attest(Budget(limit=exact, used=123))
        self.refused(lambda: self.attest(Budget(limit=exact - 1, used=123)), "read_budget")
        late = Budget()
        def expire(stage):
            if stage == "after_serialization":
                late.deadline = 0
        with patch.object(evidence, "_checkpoint", expire):
            self.refused(lambda: self.attest(late), "deadline")
        self.refused(lambda: evidence.census_source(self.source, budget=None), "invalid_budget")


if __name__ == "__main__":
    unittest.main()
