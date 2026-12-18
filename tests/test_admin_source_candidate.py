"""Private synthetic consumer fixtures; no real source, store or request writes."""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import admin_source_candidate as candidate
from scripts import admin_source_evidence as evidence
from scripts import admin_source_intake as intake
from scripts import admin_inventory as inventory
from scripts import admin_requests as requests
from scripts import admin_request_jobs as synthetic
from scripts import admin_local_coordinator as local
from scripts import admin_projection_jobs as old
from scripts import admin_candidate_import as legacy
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


class SourceCandidateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.parent = Path(temporary.name).resolve()
        self.parent.chmod(0o700)
        (self.parent / ".keep").write_bytes(b"")
        self.fixture = self.parent / "fixture"
        synthetic.initialize_sandbox(self.fixture)
        self.source = self.fixture / "repo"
        self.request = self.fixture / "example-request.json"
        self.baseline = self.fixture / "baseline/snapshot.json"
        self.registration = self.source / "publication/reviews" / (synthetic.FOLDER + ".json")
        self.data = json.loads(self.request.read_bytes())

    def prepare(self, budget=None):
        return candidate.prepare_request_candidate(self.source, self.request, self.baseline,
                                                    budget=Budget() if budget is None else budget)

    def write_request(self):
        self.request.write_bytes(synthetic._raw(self.data))

    def commit(self):
        inputs = review_inputs(self.source, synthetic.FOLDER)
        intent = self.source / "publication/requests" / (synthetic.FOLDER + ".json")
        intent.write_bytes(synthetic._raw({"version": 2, "review": synthetic.FOLDER, **inputs}))
        files = {p.relative_to(self.source).as_posix(): p.read_bytes()
                 for p in self.source.rglob("*") if p.is_file()
                 and ".git" not in p.relative_to(self.source).parts}
        tree = synthetic._tree(self.source, files)
        previous = synthetic._ref(self.source, "refs/heads/main")
        revision = synthetic._commit(self.source, tree, {"synthetic": "consumer fixture"}, previous)
        synthetic._git(self.source, "update-ref", "refs/heads/main", revision, previous)
        synthetic._git(self.source, "read-tree", revision)
        self.data["expectedSourceRevision"], self.data["expectedInputs"] = revision, inputs
        self.write_request()

    def snapshot(self):
        return {p.relative_to(self.fixture).as_posix():
                (p.stat().st_mode & 0o777, hashlib.sha256(p.read_bytes()).hexdigest())
                for p in self.fixture.rglob("*") if p.is_file()}

    def refused(self, function=None, reason=None):
        with self.assertRaises(candidate.CandidateError) as caught:
            (function or self.prepare)()
        if reason is not None:
            self.assertEqual(caught.exception.code, reason)
        for secret in (str(self.parent), self.data["idempotencyKey"], self.data["patch"].get("summary", "PRIVATE")):
            self.assertNotIn(secret, str(caught.exception))
        return caught.exception.code

    @staticmethod
    def decoded(record):
        return base64.b64decode(record["dataBase64"], validate=True)

    @staticmethod
    def assert_digest(test, value, field):
        body = {key: item for key, item in value.items() if key != field}
        test.assertEqual(value[field], hashlib.sha256(evidence._raw(body)).hexdigest())

    def test_one_parse_one_live_envelope_full_raw_one_patch_and_zero_writes(self):
        self.data["patch"] = {"subtitle": "PRIVATE candidate subtitle", "category": "Candidate fixture",
                              "tags": ["한국어", "fixture"], "summary": self.data["patch"]["summary"]}
        self.write_request()
        before = self.snapshot()
        events, envelopes, envelope_snapshots = [], [], []
        real_parse, real_bytes = requests.parse_request, intake._tool_bytes
        real_envelope, real_run, real_open = evidence._envelope, intake._GitSource.run, os.open
        def parse(raw):
            events.append("parse")
            return real_parse(raw)
        def code_bytes(path, budget=None):
            if Path(path).name == "admin_source_candidate.py":
                events.append("consumer_pin")
            return real_bytes(path, budget)
        def envelope(*args):
            events.append("envelope")
            value = real_envelope(*args)
            envelopes.append(value)
            envelope_snapshots.append(copy.deepcopy(value))
            return value
        def readonly(source, *args, **kwargs):
            self.assertIn(args[0], {"version", "rev-parse", "cat-file", "ls-tree", "for-each-ref"})
            return real_run(source, *args, **kwargs)
        def read_open(path, flags, *args, **kwargs):
            if os.fspath(path) != os.devnull:
                self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            return real_open(path, flags, *args, **kwargs)
        with patch.object(requests, "parse_request", parse), \
             patch.object(intake, "_tool_bytes", code_bytes), \
             patch.object(evidence, "_envelope", envelope), \
             patch.object(intake._GitSource, "run", readonly), patch("os.open", read_open), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("write")), \
             patch("pathlib.Path.write_text", side_effect=AssertionError("write")), \
             patch("os.replace", side_effect=AssertionError("write")), \
             patch("os.mkdir", side_effect=AssertionError("write")):
            result = self.prepare()
        self.assertEqual(events.count("parse"), 1)
        self.assertEqual(events.count("envelope"), 1)
        self.assertEqual(events[0], "consumer_pin")
        self.assertEqual(events[-1], "consumer_pin")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(result["format"], "atrl-admin-source-candidate-v2")
        full = result["sourceEvidence"]
        self.assertIs(full, envelopes[0])
        self.assertEqual(full, envelope_snapshots[0])
        self.assertEqual(full["format"], evidence.FORMAT)
        self.assertTrue(full["fullB2aRequestValidated"])
        self.assertEqual(full["toolCodeSha256"], full["intake"]["toolCodeSha256"])
        self.assertEqual(set(full["toolCodeSha256"]), intake._tool_paths())
        self.assertNotIn("checkedAt", full["intake"])
        self.assertNotIn("observedReadBytes", full["intake"])
        intake_body = {key: item for key, item in full["intake"].items() if key != "intakeDigest"}
        self.assertEqual(full["intake"]["intakeDigest"], intake._sha(intake._raw(intake_body)))
        self.assertEqual(full["intake"]["requestFingerprint"], requests.request_fingerprint(self.data))
        self.assertEqual(result["consumerCodeSha256"], hashlib.sha256(Path(candidate.__file__).read_bytes()).hexdigest())
        raw = {(r["context"], r["path"]): self.decoded(r) for r in full["evidenceInventory"]}
        for record in full["evidenceInventory"]:
            path = (self.source / record["path"] if record["context"] == "source" else
                    self.request if record["context"] == "request" else self.baseline.parent / record["path"])
            self.assertEqual(raw[(record["context"], record["path"])], path.read_bytes())
        selected = result["originalSelection"]
        self.assertEqual(selected, full["candidateSelection"])
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["sha256"], hashlib.sha256(self.registration.read_bytes()).hexdigest())
        changed = result["candidate"]
        candidate_raw = self.decoded(changed)
        merged, original = json.loads(candidate_raw), json.loads(self.registration.read_bytes())
        expected = copy.deepcopy(original)
        expected["review"].update(self.data["patch"])
        self.assertEqual(merged, expected)
        self.assertEqual(changed["changedFields"], sorted(key for key in self.data["patch"]
                         if original["review"][key] != self.data["patch"][key]))
        self.assertEqual(changed["mode"], selected[0]["mode"])
        self.assertEqual(changed["bytes"], len(candidate_raw))
        self.assertEqual(changed["sha256"], hashlib.sha256(candidate_raw).hexdigest())
        self.assertEqual(changed["blob"], hashlib.sha1(b"blob " + str(len(candidate_raw)).encode() + b"\0" + candidate_raw).hexdigest())
        self.assertEqual(candidate_raw, evidence._raw(expected))
        self.assert_digest(self, full, "evidenceDigest")
        self.assert_digest(self, result, "planDigest")

    def test_no_change_preserves_noncanonical_raw_and_original_mode_exactly(self):
        value = json.loads(self.registration.read_bytes())
        raw = json.dumps(value, ensure_ascii=False, indent=3).encode() + b"\n  \n"
        self.registration.write_bytes(raw)
        self.data["patch"] = {key: value["review"][key] for key in candidate.FIELDS}
        self.commit()
        result = self.prepare()
        self.assertEqual(result["status"], "no_change")
        self.assertEqual(result["candidate"]["changedFields"], [])
        self.assertEqual(self.decoded(result["candidate"]), raw)
        self.assertEqual(result["candidate"]["mode"], "100644")
        self.assertEqual(result["candidate"]["blob"], result["originalSelection"][0]["blob"])

    def test_allowed_fields_and_native_registration_validation_stay_strict(self):
        for change, reason in (({"title": "PRIVATE_UNSUPPORTED_TITLE"}, "unsupported_scope"),
                               ({"tags": ["PRIVATE\nINVALID"]}, "invalid_request")):
            self.data["patch"] = change
            self.write_request()
            with self.subTest(change=next(iter(change))):
                self.refused(reason=reason)

    def test_late_raw_inputs_and_all_ledger_memberships_refuse(self):
        targets = [self.request, *(self.baseline.parent / name for name in
                   ("snapshot.json", "release.json", "reader-publications.json", "reader-updates.json")),
                   self.registration, self.source / evidence.MODEL,
                   self.source / synthetic.FOLDER / "dist/index.html"]
        for target in targets:
            original = target.read_bytes()
            def mutate(stage):
                if stage == "before_final_validation":
                    target.write_bytes(original + b" ")
            with self.subTest(target=target.name), patch.object(evidence, "_checkpoint", mutate):
                self.refused(reason="input_changed")
            target.write_bytes(original)
        for ledger in evidence.LEDGERS:
            extra = self.source / ledger / "late.json"
            def membership(stage):
                if stage == "before_final_validation":
                    extra.write_bytes(b"{}\n")
            with self.subTest(ledger=ledger), patch.object(evidence, "_checkpoint", membership):
                self.refused(reason="input_changed")
            extra.unlink()

    def test_late_HEAD_and_common_directory_identity_refuse(self):
        previous, advanced = self.data["expectedSourceRevision"], None
        def advance(stage):
            nonlocal advanced
            if stage == "before_final_validation":
                tree = synthetic._git(self.source, "rev-parse", previous + "^{tree}").decode().strip()
                advanced = synthetic._commit(self.source, tree, {"synthetic": "late head"}, previous)
                synthetic._git(self.source, "update-ref", "refs/heads/main", advanced, previous)
        with patch.object(evidence, "_checkpoint", advance):
            self.refused(reason="source_conflict")
        synthetic._git(self.source, "update-ref", "refs/heads/main", previous, advanced)
        def replace_common(stage):
            if stage == "before_final_validation":
                backup = self.parent / "common-backup"
                (self.source / ".git").rename(backup)
                shutil.copytree(backup, self.source / ".git")
        with patch.object(evidence, "_checkpoint", replace_common):
            self.refused(reason="source_context_changed")

    def test_late_tool_adapter_and_consumer_pins_refuse(self):
        real = intake._tool_bytes
        for name, reason in (("admin_requests.py", "tool_changed"),
                             ("admin_source_evidence.py", "tool_changed"),
                             ("admin_source_candidate.py", "consumer_changed")):
            changed = False
            def checkpoint(stage):
                nonlocal changed
                if stage == "after_candidate":
                    changed = True
            def code_bytes(path, budget=None):
                raw = real(path, budget)
                return raw + b"\n" if changed and Path(path).name == name else raw
            with self.subTest(name=name), patch.object(candidate, "_checkpoint", checkpoint), \
                 patch.object(intake, "_tool_bytes", code_bytes):
                self.refused(reason=reason)

    def test_candidate_constructed_before_final_live_validation_not_old_attestation(self):
        original = self.registration.read_bytes()
        def mutate(stage):
            if stage == "after_candidate":
                self.registration.write_bytes(original[:-1] + b" ")
        with patch.object(candidate, "_checkpoint", mutate), \
             patch.object(evidence, "attest_request", side_effect=AssertionError("reused attestation")):
            self.refused(reason="input_changed")

    def test_after_serialization_raw_inputs_and_ledger_memberships_refuse(self):
        targets = [self.request, *(self.baseline.parent / name for name in
                   ("snapshot.json", "release.json", "reader-publications.json", "reader-updates.json")),
                   self.registration, self.source / evidence.MODEL,
                   self.source / synthetic.FOLDER / "dist/index.html"]
        for target in targets:
            original = target.read_bytes()
            def mutate(stage):
                if stage == "after_serialization":
                    target.write_bytes(original + b" ")
            with self.subTest(target=target.name), patch.object(candidate, "_checkpoint", mutate):
                self.refused(reason="input_changed")
            target.write_bytes(original)
        for ledger in evidence.LEDGERS:
            extra = self.source / ledger / "late-return.json"
            def membership(stage):
                if stage == "after_serialization":
                    extra.write_bytes(b"{}\n")
            with self.subTest(ledger=ledger), patch.object(candidate, "_checkpoint", membership):
                self.refused(reason="input_changed")
            extra.unlink()

    def test_after_serialization_mode_and_same_raw_inode_changes_refuse(self):
        raw = self.registration.read_bytes()
        mode = self.registration.stat().st_mode & 0o777
        for operation in ("mode", "inode"):
            def mutate(stage):
                if stage == "after_serialization":
                    if operation == "mode":
                        self.registration.chmod(mode ^ 0o100)
                    else:
                        replacement = self.registration.with_suffix(".replacement")
                        replacement.write_bytes(raw)
                        replacement.chmod(mode)
                        os.replace(replacement, self.registration)
            with self.subTest(operation=operation), patch.object(candidate, "_checkpoint", mutate):
                self.refused(reason="input_changed")
            self.registration.chmod(mode)

    def test_after_serialization_HEAD_and_common_context_changes_refuse(self):
        previous, advanced = self.data["expectedSourceRevision"], None
        def advance(stage):
            nonlocal advanced
            if stage == "after_serialization":
                tree = synthetic._git(self.source, "rev-parse", previous + "^{tree}").decode().strip()
                advanced = synthetic._commit(self.source, tree, {"synthetic": "late return head"}, previous)
                synthetic._git(self.source, "update-ref", "refs/heads/main", advanced, previous)
        with patch.object(candidate, "_checkpoint", advance):
            self.refused(reason="source_conflict")
        synthetic._git(self.source, "update-ref", "refs/heads/main", previous, advanced)
        def replace_common(stage):
            if stage == "after_serialization":
                backup = self.parent / "return-common-backup"
                (self.source / ".git").rename(backup)
                shutil.copytree(backup, self.source / ".git")
        with patch.object(candidate, "_checkpoint", replace_common):
            self.refused(reason="source_context_changed")

    def test_after_serialization_tool_adapter_and_consumer_changes_refuse(self):
        real = intake._tool_bytes
        for name, reason in (("admin_requests.py", "tool_changed"),
                             ("admin_source_evidence.py", "tool_changed"),
                             ("admin_source_candidate.py", "consumer_changed")):
            changed = False
            def checkpoint(stage):
                nonlocal changed
                if stage == "after_serialization":
                    changed = True
            def code_bytes(path, budget=None):
                raw = real(path, budget)
                return raw + b"\n" if changed and Path(path).name == name else raw
            with self.subTest(name=name), patch.object(candidate, "_checkpoint", checkpoint), \
                 patch.object(intake, "_tool_bytes", code_bytes):
                self.refused(reason=reason)

    def test_full_large_dist_and_over128_ledgers_do_not_expand_old_admission(self):
        payload = b"\x00\xffPRIVATE_BINARY\n" + b"x" * (4 * 1024 * 1024)
        pdf = self.source / synthetic.FOLDER / "dist/review_ko.pdf"
        pdf.write_bytes(payload)
        registration = json.loads(self.registration.read_bytes())
        for number in range(128):
            value = copy.deepcopy(registration)
            folder = "2026-11-21_candidate-fixture-" + str(number)
            value["review"]["folder"] = folder
            (self.registration.parent / (folder + ".json")).write_bytes(synthetic._raw(value))
        self.commit()
        result = self.prepare()
        full = result["sourceEvidence"]
        entry = next(r for r in full["evidenceInventory"] if r["path"] == pdf.relative_to(self.source).as_posix())
        self.assertEqual(self.decoded(entry), payload)
        self.assertEqual(len(result["originalSelection"]), 1)
        self.assertFalse(full["oldCandidateCompatibility"]["selectedFilesWithin128"])
        self.assertFalse(full["oldCandidateCompatibility"]["objectsWithin1MiB"])
        self.assertFalse(full["oldCandidateCompatibility"]["selectedBytesWithin4MiB"])
        self.assertFalse(full["oldCandidateCompatibility"]["baseAdmissionEstablished"])
        self.assertEqual((local.MAX_SELECTED_FILES, local.MAX_SELECTED_BYTES, local.MAX_OBJECT_BYTES),
                         (128, 4 * 1024 * 1024, 1024 * 1024))
        with self.assertRaises(local.LocalError) as caught:
            local._selected([r for r in full["evidenceInventory"] if r["context"] == "source"])
        self.assertEqual(caught.exception.code, "base_limit")
        self.assertIsNone(old.ENTRY_NAMESPACE_SHA256)
        self.assertIsNone(old.ENTRY_BINDING_ROOT)
        self.assertFalse(old._entry_selected({"private": "synthetic"}))
        old._legacy_entry({"private": "synthetic"})
        with self.assertRaises(legacy.ImportError):
            legacy._validate_intent(result, "0" * 64)
        with self.assertRaises(legacy.ImportError):
            legacy._validate_intent(full, "0" * 64)

    def test_joint_wrapper_size_exact_and_one_over_before_extra_encoding(self):
        first = self.prepare()
        size = len(evidence._raw(first))
        self.assertGreater(size, len(evidence._raw(first["sourceEvidence"])))
        with patch.object(candidate, "MAX_PLAN_BYTES", size):
            self.assertEqual(self.prepare(), first)
        real, encoded, checkpoints = base64.b64encode, [], []
        def encode(raw):
            encoded.append(hashlib.sha256(raw).hexdigest())
            return real(raw)
        with patch.object(candidate, "MAX_PLAN_BYTES", size - 1), \
             patch.object(candidate, "_checkpoint", checkpoints.append), \
             patch.object(base64, "b64encode", encode):
            self.refused(reason="plan_size_limit")
        self.assertNotIn("before_candidate_encoding", checkpoints)
        self.assertNotIn(first["candidate"]["sha256"], encoded)

    def test_joint_entries_include_adapter_consumer_and_candidate(self):
        first = self.prepare()
        full = first["sourceEvidence"]
        count = len(full["evidenceInventory"]) + len(full["directories"]) + len(full["toolCodeSha256"]) + 3
        with patch.object(candidate, "MAX_ENTRIES", count):
            self.assertEqual(self.prepare(), first)
        with patch.object(candidate, "MAX_ENTRIES", count - 1), \
             patch.object(evidence, "_envelope", side_effect=AssertionError("too late")):
            self.refused(reason="candidate_entry_limit")

    def test_candidate_object_real_1MiB_boundary_and_changed_serialization_cap(self):
        original = self.registration.read_bytes()
        value = json.loads(original)
        self.data["patch"] = {"summary": value["review"]["summary"]}
        raw = original + b" " * (1024 * 1024 - len(original))
        self.registration.write_bytes(raw)
        self.commit()
        result = self.prepare()
        self.assertEqual(self.decoded(result["candidate"]), raw)
        self.assertEqual(result["candidate"]["bytes"], 1024 * 1024)
        self.registration.write_bytes(raw + b" ")
        self.commit()
        with patch.object(evidence, "_envelope", side_effect=AssertionError("too late")):
            self.refused(reason="candidate_size_limit")
        self.registration.write_bytes(original)
        self.data["patch"] = {"summary": "Changed PRIVATE candidate summary"}
        self.commit()
        first = self.prepare()
        size = first["candidate"]["bytes"]
        self.assertGreaterEqual(size, len(original))
        with patch.object(candidate, "MAX_CANDIDATE_BYTES", size):
            self.assertEqual(self.prepare(), first)
        with patch.object(candidate, "MAX_CANDIDATE_BYTES", size - 1):
            self.refused(reason="candidate_size_limit")

    def test_same_outer_read_life_and_last_deadline_are_not_reset(self):
        budget = Budget(used=123)
        self.prepare(budget)
        exact = budget.read_bytes
        self.assertGreater(exact, 123)
        self.prepare(Budget(limit=exact, used=123))
        self.refused(lambda: self.prepare(Budget(limit=exact - 1, used=123)), "read_budget")
        late = Budget()
        def expire(stage):
            if stage == "after_serialization":
                late.deadline = 0
        with patch.object(candidate, "_checkpoint", expire):
            self.refused(lambda: self.prepare(late), "deadline")
        self.refused(lambda: candidate.prepare_request_candidate(self.source, self.request, self.baseline,
                                                                  budget=None), "invalid_budget")

    def test_source_model_is_parsed_not_executed_and_dependency_errors_are_private(self):
        model = self.source / evidence.MODEL
        original = model.read_bytes()
        model.write_bytes(original + b'\nraise RuntimeError("PRIVATE_SOURCE_CODE_MUST_NOT_EXECUTE")\n')
        self.commit()
        self.prepare()
        secret = "PRIVATE_ACCOUNT_PATH_AND_REQUEST"
        for error in (RecursionError(secret), subprocess.SubprocessError(secret),
                      subprocess.TimeoutExpired([secret], 1, output=secret),
                      evidence.EvidenceError(secret)):
            with self.subTest(kind=type(error).__name__), \
                 patch.object(requests, "_check_models", side_effect=error):
                self.refused(reason="invalid_candidate_context")
        for payload in (b'{"PRIVATE_REQUEST":"' + self.data["idempotencyKey"].encode() + b'"}',
                        b'{"duplicate":1,"duplicate":2}'):
            self.request.write_bytes(payload)
            self.refused(reason="invalid_request")


if __name__ == "__main__":
    unittest.main()
