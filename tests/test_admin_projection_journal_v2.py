"""Real tiny synthetic v2 integration tests; never operational publication data."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid
import zlib

from scripts import admin_candidate_import as projection
from scripts import admin_projection_jobs as old
from scripts import admin_request_jobs as synthetic
from scripts import admin_projection_journal_v2 as journal


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name).resolve()
        (self.parent / ".keep").write_bytes(b"")
        self.fixture = self.parent / "fixture"
        synthetic.initialize_sandbox(self.fixture)
        self.source = self.fixture / "repo"
        self.request = self.fixture / "example-request.json"
        self.baseline = self.fixture / "baseline/snapshot.json"
        self.projection = self.parent / "projection-v1"
        self.legacy = self.parent / "writer-v1"
        self.writer = self.parent / "writer-v2"
        self.repository, self.principal = str(uuid.uuid4()), "trusted-local-test"
        registration = json.loads((self.source / "publication/reviews" / (synthetic.FOLDER + ".json")).read_bytes())
        request = json.loads(self.request.read_bytes())
        request["patch"] = {"summary": registration["review"]["summary"]}
        self.request.write_bytes(projection._raw(request))
        self.legacy_payload = self.request.read_bytes()
        projection.initialize_store(self.projection, self.source, self.repository, self.principal)
        imported = projection.import_projection(self.projection, self.source, self.request, self.baseline,
                                                self.repository, self.principal)
        self.legacy_digest = imported["projectionDigest"]
        old.initialize_writer(self.legacy, self.projection, self.source, self.baseline, self.repository, self.principal)
        old.stage_base(self.legacy, self.projection, self.legacy_digest, self.repository, self.principal)
        old.apply_no_change(self.legacy, self.request, self.legacy_digest, self.source, self.baseline,
                            self.repository, self.principal)
        initial = self.call("init")
        # Explicit fixture-owner action. The candidate never writes this file.
        (self.parent / "v2-anchor.json").write_bytes(projection._raw(initial["anchor"]))

    def call(self, action, **kwargs):
        self.budget = journal._Budget()
        with journal._codes(self.budget) as (tools, verify):
            result = journal._execute(action, self.fixture, self.budget, tools, verify,
                                      request=kwargs.get("request", self.request), digest=kwargs.get("digest"))
        self.assertIs(result["continuityEstablished"], False)
        return result

    def snapshot(self, root):
        return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in root.rglob("*") if p.is_file()}

    def prepare(self, *, changed=True):
        request = json.loads(self.legacy_payload)
        request["idempotencyKey"] = str(uuid.uuid4())
        if changed:
            request["patch"]["summary"] += " Revised synthetic insight."
        self.request.write_bytes(projection._raw(request))
        result = projection.import_projection(self.projection, self.source, self.request, self.baseline,
                                             self.repository, self.principal)
        self.call("stage", digest=result["projectionDigest"])
        return result["projectionDigest"], request

    def state(self):
        head = (self.writer / "authority/head").read_text().strip()
        return head, json.loads((self.writer / "generations" / (head + ".json")).read_bytes())

    def reject(self, function, reason=None):
        with self.assertRaises((ValueError, OSError, KeyError)) as caught:
            function()
        if reason:
            self.assertEqual(getattr(caught.exception, "code", None), reason)
        self.assertNotIn(str(self.parent), str(caught.exception))
        return caught.exception

    def reseal(self, transform):
        head, generation = self.state()
        forged = copy.deepcopy(generation)
        forged["previousGenerationSha256"] = head
        forged["sequence"] += 1
        transform(forged)
        raw = projection._raw(forged); digest = projection._sha(raw)
        path = self.writer / "generations" / (digest + ".json")
        path.write_bytes(raw); path.chmod(0o600)
        (self.writer / "authority/head").write_bytes((digest + "\n").encode())

    def run_driver(self, setup="", *, stdout=subprocess.PIPE):
        code = ("import os,sys,json; from pathlib import Path; from scripts import admin_projection_journal_v2 as j\n"
                + setup + "\nsys.exit(j._run_synthetic('apply', Path(sys.argv[1]), request=Path(sys.argv[2])))\n")
        return subprocess.run([sys.executable, "-c", code, str(self.fixture), str(self.request)],
                              cwd=Path(__file__).resolve().parents[1], stdout=stdout,
                              stderr=subprocess.PIPE, timeout=30)

    def test_init_full_legacy_bridge_and_strict_v1_remain_unchanged(self):
        self.assertEqual(self.snapshot(self.legacy), self.snapshot(self.writer / "legacy"))
        legacy_before = self.snapshot(self.legacy)
        git_before = self.snapshot(self.writer / "git")
        result = self.call("apply")
        self.assertTrue(result["replay"])
        self.assertEqual(result["status"], "synthetic_no_change")
        self.assertEqual(legacy_before, self.snapshot(self.legacy))
        self.assertEqual(git_before, self.snapshot(self.writer / "git"))
        with self.assertRaises(ValueError):
            old.apply_no_change(self.writer, self.request, self.legacy_digest, self.source, self.baseline,
                                self.repository, self.principal)

    def test_changed_real_single_registration_exact_commit_and_replay(self):
        digest, request = self.prepare()
        preserved = {p: self.snapshot(p) for p in (self.source, self.projection, self.legacy)}
        result = self.call("apply")
        self.assertFalse(result["replay"])
        self.assertEqual(result["status"], "synthetic_candidate_saved_local")
        self.assertEqual(len(result["candidateRevision"]), 40)
        head, generation = self.state()
        entry = next(v for v in generation["keys"].values() if v["recordKind"] == "v2_changed")
        receipt = json.loads((self.writer / "receipts" / (entry["receiptSha256"] + ".json")).read_bytes())
        self.assertEqual(receipt["candidateRevision"], result["candidateRevision"])
        with journal._Store(self.writer, journal._Budget()) as store:
            obj = journal._object(store, result["candidateRevision"])
            self.assertIn(("parent " + receipt["candidateBaseRevision"] + "\n").encode(), obj["raw"])
            blob = journal._tree_blob(store, receipt["candidateTree"],
                    ["publication", "reviews", synthetic.FOLDER + ".json"])
            registration = json.loads(journal._object(store, blob)["raw"])
            self.assertEqual(registration["review"]["summary"], request["patch"]["summary"])
        before = self.snapshot(self.writer)
        replay = self.call("apply")
        self.assertTrue(replay["replay"])
        self.assertEqual(replay["candidateRevision"], result["candidateRevision"])
        self.assertEqual(before, self.snapshot(self.writer))
        for path, snapshot in preserved.items():
            self.assertEqual(snapshot, self.snapshot(path))
        self.assertEqual(head, self.state()[0])

    def test_new_no_change_has_zero_git_writes_and_only_one_generation(self):
        self.prepare(changed=False)
        before_git = self.snapshot(self.writer / "git")
        before_count = len(list((self.writer / "generations").iterdir()))
        result = self.call("apply")
        self.assertFalse(result["replay"])
        self.assertIsNone(result["candidateRevision"])
        self.assertEqual(before_git, self.snapshot(self.writer / "git"))
        self.assertEqual(len(list((self.writer / "generations").iterdir())), before_count + 1)

    def test_same_key_conflicts_before_unavailable_source_or_new_hint(self):
        self.prepare(); self.call("apply")
        request = json.loads(self.request.read_bytes())
        request["patch"]["summary"] += " Different request."
        self.request.write_bytes(projection._raw(request))
        self.source.rename(self.fixture / "source-offline")
        before = self.snapshot(self.writer)
        self.reject(lambda: self.call("apply"), "idempotency_conflict")
        self.assertEqual(before, self.snapshot(self.writer))

    def test_complete_legacy_and_new_replay_survive_source_baseline_projection_offline(self):
        self.prepare(); first = self.call("apply")
        self.source.rename(self.fixture / "source-offline")
        self.projection.rename(self.parent / "projection-offline")
        self.baseline.unlink()
        before = self.snapshot(self.writer)
        again = self.call("apply")
        self.assertEqual(again["candidateRevision"], first["candidateRevision"])
        self.assertIsNone(again["sourceAdvanced"])
        self.request.write_bytes(self.legacy_payload)
        legacy = self.call("apply")
        self.assertTrue(legacy["replay"])
        self.assertIsNone(legacy["sourceAdvanced"])
        self.assertEqual(before, self.snapshot(self.writer))

    def test_claimed_resume_reuses_operation_and_deterministic_result(self):
        self.prepare()
        def stop(stage):
            if stage == "after_claimed_head":
                raise OSError("owned fixture interruption")
        with patch.object(journal, "_checkpoint", side_effect=stop):
            with self.assertRaises(OSError):
                self.call("apply")
        _, generation = self.state()
        entry = next(v for v in generation["keys"].values() if v["recordKind"] == "v2_changed")
        self.assertEqual(entry["phase"], "claimed")
        result = self.call("apply")
        self.assertEqual(result["operationId"], entry["operationId"])
        self.assertTrue(result["replay"])
        self.assertEqual(len(list((self.writer / "claims").iterdir())), 1)

    def test_orphan_claim_is_unknown_and_never_repaired_or_reserved_again(self):
        self.prepare()
        def stop(stage):
            if stage == "after_claim":
                raise journal.JournalError("source_conflict")
        with patch.object(journal, "_checkpoint", side_effect=stop):
            with self.assertRaises(journal.JournalError) as error:
                self.call("apply")
        self.assertEqual(journal._reason(error.exception, self.budget), "outcome_unknown")
        before = self.snapshot(self.writer)
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.assertEqual(before, self.snapshot(self.writer))
        self.assertEqual(len(list((self.writer / "claims").iterdir())), 1)

    def test_resealed_descendant_noop_is_refused_before_any_new_write(self):
        self.reseal(lambda generation: None)
        before = self.snapshot(self.writer)
        self.reject(lambda: self.call("apply"), "store_inconsistent")
        self.assertEqual(before, self.snapshot(self.writer))

    def test_resealed_descendant_cannot_delete_legacy_key(self):
        self.reseal(lambda generation: generation["keys"].clear())
        before = self.snapshot(self.writer)
        self.reject(lambda: self.call("apply"), "store_inconsistent")
        self.assertEqual(before, self.snapshot(self.writer))

    def test_fixed_anchor_detects_replaced_bridge_but_not_valid_whole_snapshot_rollback(self):
        digest, _ = self.prepare()
        saved = self.parent / "owned-saved-snapshot"
        shutil.copytree(self.writer, saved)
        old_head = self.state()[0]
        self.call("apply")
        self.assertNotEqual(old_head, self.state()[0])
        shutil.rmtree(self.writer)
        shutil.copytree(saved, self.writer)
        result = self.call("stage", digest=digest)
        self.assertEqual(result["headSha256"], old_head)
        self.assertIs(result["continuityEstablished"], False)
        anchor = self.parent / "v2-anchor.json"
        record = json.loads(anchor.read_bytes()); record["bridgeSha256"] = "0" * 64
        anchor.write_bytes(projection._raw(record))
        self.reject(lambda: self.call("stage", digest=digest), "anchor_mismatch")

    def test_request_parsed_once_with_live_fresh_intake(self):
        self.prepare()
        original = journal.admin_requests.parse_request
        calls = []
        def counted(payload):
            calls.append(payload)
            return original(payload)
        with patch.object(journal.admin_requests, "parse_request", side_effect=counted):
            self.call("apply")
        self.assertEqual(calls, [self.request.read_bytes()])
        self.assertGreater(self.budget.read_bytes, len(calls[0]))

    def test_source_change_before_completed_head_preserves_claim_not_success(self):
        self.prepare()
        registration = self.source / "publication/reviews" / (synthetic.FOLDER + ".json")
        def change(stage):
            if stage == "before_completed_head":
                registration.write_bytes(registration.read_bytes() + b" ")
        with patch.object(journal, "_checkpoint", side_effect=change):
            with self.assertRaises(ValueError):
                self.call("apply")
        _, generation = self.state()
        entry = next(v for v in generation["keys"].values() if v["recordKind"] == "v2_changed")
        self.assertEqual(entry["phase"], "claimed")

    def test_output_pipe_success_has_exact_scope_and_false_continuity(self):
        self.prepare()
        result = self.run_driver()
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        value = json.loads(result.stdout)
        self.assertTrue(value["ok"])
        self.assertIs(value["continuityEstablished"], False)
        self.assertIn("preStdoutWritePayloadBytes", value["accounting"])
        self.assertNotIn("writePayloadBytes", value["accounting"])
        self.assertEqual(result.stderr, b"")
        for secret in (str(self.parent).encode(), json.loads(self.request.read_bytes())["idempotencyKey"].encode()):
            self.assertNotIn(secret, result.stdout)

    def test_regular_stdout_is_rejected_without_reading_or_writing_store(self):
        self.prepare(); before = self.snapshot(self.writer)
        report = self.parent / "owned-output"
        with report.open("wb") as handle:
            result = self.run_driver(stdout=handle)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(report.read_bytes(), b"")
        self.assertEqual(before, self.snapshot(self.writer))
        self.assertEqual(result.stderr, b"")

    def test_partial_stdout_is_nonzero_no_fallback_with_durable_result(self):
        self.prepare()
        setup = ("original=j.os.write\n"
                 "def short(fd,data):\n"
                 "    if j.stat.S_ISFIFO(os.fstat(fd).st_mode): return original(fd,data[:13])\n"
                 "    return original(fd,data)\n"
                 "j.os.write=short\n")
        result = self.run_driver(setup)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(result.stdout), 13)
        self.assertEqual(result.stderr, b"")
        replay = self.call("apply")
        self.assertTrue(replay["replay"])

    def test_full_json_after_fd1_swap_still_has_nonzero_exit_and_no_fallback(self):
        self.prepare()
        setup = ("original=j.os.write; changed=False\n"
                 "def swap(fd,data):\n"
                 "    global changed\n"
                 "    n=original(fd,data)\n"
                 "    if not changed and j.stat.S_ISFIFO(os.fstat(fd).st_mode):\n"
                 "        changed=True; r,w=os.pipe(); os.dup2(w,1); os.close(w); os.close(r)\n"
                 "    return n\n"
                 "j.os.write=swap\n")
        result = self.run_driver(setup)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(json.loads(result.stdout)["ok"])
        self.assertEqual(result.stderr, b"")
        self.assertTrue(self.call("apply")["replay"])

    def test_actual_short_store_write_counts_only_returned_payload(self):
        root = self.parent / "owned-short-writer"
        budget = journal._Budget()
        original = os.write
        attempts = []
        def short(fd, data):
            attempts.append(len(data))
            if len(attempts) == 1:
                return original(fd, data[:17])
            raise OSError("owned fixture write fault")
        with journal._Store(root, budget, create=True) as store:
            with patch.object(journal.os, "write", side_effect=short):
                with self.assertRaises(OSError):
                    store.write("partial", b"x" * 41)
            self.assertEqual((root / "partial").stat().st_size, 17)
            self.assertEqual(budget.write_bytes, 17)
            self.assertTrue(budget.durable_attempted)
            self.assertEqual(journal._reason(ValueError(), budget), "outcome_unknown")

    def test_store_cap_is_checked_before_exclusive_payload_creation(self):
        root = self.parent / "owned-cap-writer"
        budget = journal._Budget()
        with journal._Store(root, budget, create=True) as store:
            with patch.object(journal, "MAX_STORE_BYTES", 40):
                self.reject(lambda: store.write("refused", b"x" * 41), "store_limit")
            self.assertFalse((root / "refused").exists())
            self.assertEqual(budget.write_bytes, 0)
        # Evidence sum must be bounded before reading the next whole file.
        identity = json.loads((self.writer / "identity.json").read_bytes())
        base = self.writer / "bases" / self.legacy_digest
        first = (base / "identity.json").stat().st_size
        cap = first + (base / "intent.json").stat().st_size - 1
        budget = journal._Budget()
        with journal._Store(self.writer, budget) as store, patch.object(journal, "EVIDENCE_BYTES", cap):
            with self.assertRaises(ValueError):
                journal._base(store, self.legacy_digest, identity)
        self.assertEqual(budget.read_bytes, first)
        # The complete legacy is scanned against the small cap before payload.
        budget = journal._Budget()
        with patch.object(journal, "MAX_STORE_BYTES", 0):
            with self.assertRaises(ValueError):
                journal._read_v1(self.legacy, budget)
        self.assertEqual(budget.read_bytes, 0)
        # A compressed stream cannot choose the old, larger object allowance.
        raw = b"blob 101\0" + b"x" * 101
        oid = hashlib.sha1(raw).hexdigest()
        path = self.writer / "git/objects" / oid[:2] / oid[2:]
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.write_bytes(zlib.compress(raw)); path.chmod(0o600)
        budget = journal._Budget()
        with journal._Store(self.writer, budget) as store, patch.object(journal, "MAX_OBJECT_BYTES", 100):
            self.reject(lambda: journal._object(store, oid), "store_limit")
        self.assertEqual(budget.read_bytes, path.stat().st_size)

    def test_historical_wire_is_fixed_and_not_current_native_validator(self):
        record = json.loads((self.source / "publication/reviews" / (synthetic.FOLDER + ".json")).read_bytes())
        for field, value in (("summary", None), ("tags", {}), ("category", ""), ("subtitle", "x\n")):
            bad = copy.deepcopy(record); bad["review"][field] = value
            self.reject(lambda: journal._historical_after(bad), "store_inconsistent")
        self.prepare(); self.call("apply")
        with patch.object(journal, "validate_review_registration", side_effect=AssertionError("no current validator on historical replay")):
            self.assertTrue(self.call("apply")["replay"])

    def test_external_request_canary_is_refused_before_payload_read(self):
        external = self.parent / "external-private-canary.json"
        external.write_bytes(b"confidential outside fixture")
        original, reads = journal._control, []
        def observed(path, *args, **kwargs):
            reads.append(Path(path))
            return original(path, *args, **kwargs)
        with patch.object(journal, "_control", side_effect=observed):
            self.reject(lambda: self.call("apply", request=external), "synthetic_only")
        self.assertNotIn(external, reads)
        self.assertEqual(external.read_bytes(), b"confidential outside fixture")

    def test_payload_only_error_still_has_false_continuity_and_no_raw_values(self):
        self.request.write_bytes(b"{bad confidential fixture payload}")
        result = self.run_driver()
        self.assertNotEqual(result.returncode, 0)
        value = json.loads(result.stdout)
        self.assertFalse(value["ok"])
        self.assertIs(value["continuityEstablished"], False)
        self.assertNotIn(b"confidential", result.stdout)
        self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
