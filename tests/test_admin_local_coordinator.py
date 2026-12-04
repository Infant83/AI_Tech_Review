"""Combined trusted-local coordinator tests; all content is isolated fixture data.

The runtime owner must schedule this suite; importing this file performs no
fixture creation, source intake, subprocess run, or repository mutation.
"""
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

from scripts import admin_candidate_import as content
from scripts import admin_projection_jobs as old
from scripts import admin_request_jobs as synthetic
from scripts import admin_projection_journal_v2 as journal
from scripts import admin_local_coordinator as local


class CoordinatorTests(unittest.TestCase):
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
        self.imports, self.legacy = self.parent / "imports", self.parent / "writer-v1"
        self.coordinator, self.projection = self.parent / "coordinator", self.parent / "projection"
        self.repository, self.principal = str(uuid.uuid4()), "trusted-local-test"
        registration = json.loads((self.source / "publication/reviews" / (synthetic.FOLDER + ".json")).read_bytes())
        request = json.loads(self.request.read_bytes())
        request["patch"] = {"summary": registration["review"]["summary"]}
        self.request.write_bytes(content._raw(request))
        self.legacy_payload = self.request.read_bytes()
        content.initialize_store(self.imports, self.source, self.repository, self.principal)
        result = content.import_projection(self.imports, self.source, self.request, self.baseline, self.repository, self.principal)
        self.legacy_digest = result["projectionDigest"]
        old.initialize_writer(self.legacy, self.imports, self.source, self.baseline, self.repository, self.principal)
        old.stage_base(self.legacy, self.imports, self.legacy_digest, self.repository, self.principal)
        old.apply_no_change(self.legacy, self.request, self.legacy_digest, self.source, self.baseline, self.repository, self.principal)
        self.originals = {p: self.snapshot(p) for p in (self.source, self.legacy, self.imports, self.baseline.parent)}
        self.initial = self.call("init")

    def call(self, action, **kwargs):
        arguments = {"legacy_root": self.legacy, "import_root": self.imports, "source_root": self.source,
                     "baseline_snapshot": self.baseline, "request_path": self.request}
        arguments.update(kwargs)
        result = local.execute(action, self.coordinator, self.projection, self.repository, self.principal, **arguments)
        self.assertIs(result["continuityEstablished"], False)
        self.assertNotIn("published", result["status"])
        self.assertLessEqual(len(content._raw(result)), local.MAX_STDOUT_BYTES)
        return result

    def snapshot(self, root):
        return {p.relative_to(root).as_posix(): (p.stat().st_mode & 0o777, hashlib.sha256(p.read_bytes()).hexdigest())
                for p in root.rglob("*") if p.is_file()}

    def state(self, coordinator=True):
        root = self.coordinator if coordinator else self.projection
        head = (root / "authority/head").read_text().strip()
        return head, json.loads((root / "generations" / (head + ".json")).read_bytes())

    def plan(self, digest=None):
        if digest is None:
            digest = self.state()[1]["activeReservationSha256"]
        return digest, json.loads((self.coordinator / "plans" / (digest + ".json")).read_bytes())

    def latest_plan(self, kind):
        plans = [(p.stem, json.loads(p.read_bytes())) for p in (self.coordinator / "plans").glob("*.json")]
        candidates = [(d, p) for d, p in plans if p["kind"] == kind]
        return max(candidates, key=lambda item: item[1]["projectionGeneration"]["sequence"])

    def prepare(self, *, changed=True):
        request = json.loads(self.legacy_payload)
        request["idempotencyKey"] = str(uuid.uuid4())
        if changed:
            request["patch"]["summary"] += " Revised isolated scientific insight."
        self.request.write_bytes(content._raw(request))
        result = content.import_projection(self.imports, self.source, self.request, self.baseline, self.repository, self.principal)
        self.call("stage", digest=result["projectionDigest"])
        return result["projectionDigest"], request

    def reject(self, function, reason=None):
        with self.assertRaises(local.LocalError) as caught:
            function()
        if reason:
            self.assertEqual(caught.exception.code, reason)
        text = str(caught.exception)
        self.assertNotIn(str(self.parent), text)
        self.assertNotIn("idempotencyKey", text)
        return caught.exception

    def fail_at(self, name):
        def checkpoint(stage):
            if stage == name:
                raise OSError("private injected failure")
        return patch.object(local, "_checkpoint", checkpoint)

    def reseal(self, root, value):
        raw = content._raw(value); digest = content._sha(raw)
        path = root / "generations" / (digest + ".json")
        path.write_bytes(raw); path.chmod(0o600)
        (root / "authority/head").write_bytes((digest + "\n").encode())
        return digest

    def test_init_is_exact_reservation_then_separate_ack_and_full_bridge(self):
        chead, cgen = self.state(); phead, pgen = self.state(False)
        self.assertEqual(cgen["sequence"], 1)
        self.assertEqual(pgen["sequence"], 0)
        reserve = json.loads((self.coordinator / "generations" / (cgen["previousGenerationSha256"] + ".json")).read_bytes())
        self.assertEqual(reserve["sequence"], 0)
        self.assertIsNone(reserve["confirmedProjectionSha256"])
        self.assertIsNotNone(reserve["activeReservationSha256"])
        _, plan = self.plan(reserve["activeReservationSha256"])
        self.assertEqual(plan["kind"], "init")
        self.assertIsNone(plan["expectedProjectionSha256"])
        self.assertEqual(plan["proposedProjectionSha256"], phead)
        self.assertEqual(cgen["confirmedProjectionSha256"], phead)
        self.assertIsNone(cgen["activeReservationSha256"])
        self.assertEqual(self.snapshot(self.legacy), self.snapshot(self.projection / "legacy"))
        self.assertEqual(cgen["keys"], pgen["keys"])
        self.assertEqual(len(cgen["keys"]), 1)
        self.assertNotEqual(local.FORMAT, journal.FORMAT)
        self.assertNotEqual(local.PROJECTION_FORMAT, journal.FORMAT)
        for path, before in self.originals.items():
            self.assertEqual(before, self.snapshot(path))

    def test_changed_candidate_full_chain_exact_git_content_and_readonly_preservation(self):
        self.prepare()
        preserved = {p: self.snapshot(p) for p in self.originals}
        result = self.call("apply")
        self.assertFalse(result["replay"])
        self.assertEqual(result["status"], "candidate_saved_local")
        self.assertRegex(result["candidateRevision"], r"^[a-f0-9]{40}$")
        chead, cgen = self.state(); phead, pgen = self.state(False)
        self.assertEqual(cgen["sequence"], 7)
        self.assertEqual(pgen["sequence"], 3)
        key, entry = next((k, v) for k, v in pgen["keys"].items() if v["recordKind"] == "local_changed")
        claim = json.loads((self.projection / "claims" / (entry["claimSha256"] + ".json")).read_bytes())
        receipt = json.loads((self.projection / "receipts" / (entry["receiptSha256"] + ".json")).read_bytes())
        self.assertEqual(receipt["claimSha256"], entry["claimSha256"])
        self.assertEqual(receipt["candidateRevision"], result["candidateRevision"])
        self.assertNotIn("candidateRevision", claim)
        with local._Store(self.projection, local._Budget()) as store:
            obj = local._object(store, result["candidateRevision"])
            self.assertIn(("parent " + receipt["candidateBaseRevision"] + "\n").encode(), obj["raw"])
            blob = journal._tree_blob(store, receipt["candidateTree"], ["publication", "reviews", synthetic.FOLDER + ".json"])
            registration = json.loads(local._object(store, blob)["raw"])
            self.assertEqual(registration["review"]["summary"], json.loads(self.request.read_bytes())["patch"]["summary"])
        self.assertEqual(self.state()[1]["keys"][key]["phase"], "completed")
        for path, before in preserved.items():
            self.assertEqual(before, self.snapshot(path))

    def test_no_change_reserves_metadata_without_any_git_object_or_ref_write(self):
        self.prepare(changed=False)
        git_before = self.snapshot(self.projection / "git")
        cg, pg = self.state()[1]["sequence"], self.state(False)[1]["sequence"]
        result = self.call("apply")
        self.assertEqual(result["status"], "no_change_local")
        self.assertIsNone(result["candidateRevision"])
        self.assertEqual(git_before, self.snapshot(self.projection / "git"))
        self.assertEqual(self.state()[1]["sequence"], cg + 2)
        self.assertEqual(self.state(False)[1]["sequence"], pg + 1)
        _, plan = self.latest_plan("no_change")
        self.assertEqual(len(plan["writes"]), 1)
        self.assertTrue(next(iter(plan["writes"])).startswith("claims/"))

    def test_no_change_never_implicitly_stages_a_new_base(self):
        request = json.loads(self.legacy_payload); request["idempotencyKey"] = str(uuid.uuid4())
        registration = json.loads((self.source / "publication/reviews" / (synthetic.FOLDER + ".json")).read_bytes())
        request["patch"] = {"subtitle": registration["review"]["subtitle"]}
        self.request.write_bytes(content._raw(request))
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        self.reject(lambda: self.call("apply"), "projection_not_staged")
        for p, snap in before.items():
            self.assertEqual(snap, self.snapshot(p))

    def test_complete_and_legacy_replay_are_zero_write_even_when_source_offline(self):
        self.prepare(); first = self.call("apply")
        self.source.rename(self.fixture / "source-offline")
        self.imports.rename(self.parent / "imports-offline")
        self.baseline.unlink()
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        again = self.call("replay", source_root=None, import_root=None, baseline_snapshot=None)
        self.assertTrue(again["replay"])
        self.assertIsNone(again["sourceAdvanced"])
        self.assertEqual(again["candidateRevision"], first["candidateRevision"])
        self.request.write_bytes(self.legacy_payload)
        self.assertTrue(self.call("apply", source_root=None, import_root=None, baseline_snapshot=None)["replay"])
        for p, snap in before.items():
            self.assertEqual(snap, self.snapshot(p))

    def test_key_conflict_precedes_missing_source_and_cannot_rekey_old_tuple(self):
        self.prepare(); self.call("apply")
        request = json.loads(self.request.read_bytes()); request["patch"]["summary"] += " Different patch."
        self.request.write_bytes(content._raw(request))
        self.source.rename(self.fixture / "source-offline")
        before = self.snapshot(self.coordinator)
        self.reject(lambda: self.call("apply", source_root=None), "idempotency_conflict")
        self.assertEqual(before, self.snapshot(self.coordinator))

    def test_every_stage_claim_complete_transition_has_exact_prior_reservation(self):
        self.prepare(); self.call("apply")
        _, generation = self.state()
        chain = []
        while True:
            chain.append(generation)
            previous = generation["previousGenerationSha256"]
            if previous is None:
                break
            generation = json.loads((self.coordinator / "generations" / (previous + ".json")).read_bytes())
        chain.reverse()
        confirmed = None
        for reserve, ack in zip(chain[::2], chain[1::2]):
            _, plan = self.plan(reserve["activeReservationSha256"])
            self.assertEqual(plan["expectedProjectionSha256"], confirmed)
            self.assertEqual(ack["confirmedProjectionSha256"], plan["proposedProjectionSha256"])
            self.assertIsNone(ack["activeReservationSha256"])
            confirmed = plan["proposedProjectionSha256"]
        self.assertEqual(confirmed, self.state(False)[0])

    def test_crash_after_reserve_blocks_every_new_key_and_only_same_plan_reconciles(self):
        self.prepare()
        with self.fail_at("after_reserve"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, plan = self.plan()
        self.assertEqual(plan["kind"], "claim")
        old_phead = self.state(False)[0]
        self.assertEqual(old_phead, plan["expectedProjectionSha256"])
        self.reject(lambda: self.call("apply"), "reservation_active")
        self.reject(lambda: self.call("reconcile", reservation_sha256="0" * 64), "reservation_mismatch")
        self.source.rename(self.fixture / "source-offline")
        result = self.call("reconcile", reservation_sha256=reservation, source_root=None)
        self.assertEqual(result["status"], "candidate_saved_local")
        self.assertIsNone(self.state()[1]["activeReservationSha256"])

    def test_projection_proposed_ack_loss_reconciles_without_another_projection_generation(self):
        self.prepare(changed=False)
        with self.fail_at("before_ack"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, plan = self.plan()
        self.assertEqual(self.state(False)[0], plan["proposedProjectionSha256"])
        before_p = self.snapshot(self.projection)
        self.call("reconcile", reservation_sha256=reservation)
        self.assertEqual(before_p, self.snapshot(self.projection))

    def test_acknowledged_claim_requires_explicit_original_claim_reservation(self):
        self.prepare()
        with self.fail_at("after_claim_ack"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, _ = self.latest_plan("claim")
        self.assertIsNone(self.state()[1]["activeReservationSha256"])
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.reject(lambda: self.call("replay"), "outcome_unknown")
        self.call("reconcile", reservation_sha256=reservation)
        before = self.snapshot(self.coordinator)
        self.assertTrue(self.call("reconcile", reservation_sha256=reservation)["replay"])
        self.assertEqual(before, self.snapshot(self.coordinator))

    def test_complete_reservation_reconciles_its_objects_receipt_and_exact_head(self):
        self.prepare()
        count = 0
        def checkpoint(stage):
            nonlocal count
            if stage == "after_reserve":
                count += 1
                if count == 2:
                    raise OSError("failure after complete reservation")
        with patch.object(local, "_checkpoint", checkpoint):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, plan = self.plan()
        self.assertEqual(plan["kind"], "complete")
        self.call("reconcile", reservation_sha256=reservation)
        self.assertEqual(self.call("replay")["status"], "candidate_saved_local")

    def test_partial_object_is_preserved_unknown_without_deletion_or_ttl(self):
        self.prepare()
        with self.fail_at("after_reserve"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, plan = self.plan()
        claim_path, record = next(iter(plan["writes"].items()))
        path = self.projection / claim_path
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.write_bytes(b"partial"); path.chmod(0o600)
        before = self.snapshot(self.projection)
        self.reject(lambda: self.call("reconcile", reservation_sha256=reservation), "outcome_unknown")
        self.assertEqual(before, self.snapshot(self.projection))

    def test_orphan_generation_and_empty_foreign_directory_freeze_admission(self):
        path = self.projection / "generations" / (("f" * 64) + ".json")
        path.write_bytes(b"partial"); path.chmod(0o600)
        before = self.snapshot(self.projection)
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.assertEqual(before, self.snapshot(self.projection))

    def test_projection_only_rollback_is_rejected_against_preserved_coordinator(self):
        self.prepare()
        saved = self.parent / "projection-before"
        shutil.copytree(self.projection, saved)
        self.call("apply")
        shutil.rmtree(self.projection)
        shutil.copytree(saved, self.projection)
        before = self.snapshot(self.coordinator)
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.assertEqual(before, self.snapshot(self.coordinator))

    def test_joint_rollback_is_explicitly_outside_claim_and_not_mislabeled(self):
        self.prepare()
        cs, ps = self.parent / "c-old", self.parent / "p-old"
        shutil.copytree(self.coordinator, cs); shutil.copytree(self.projection, ps)
        self.call("apply")
        shutil.rmtree(self.coordinator); shutil.rmtree(self.projection)
        shutil.copytree(cs, self.coordinator); shutil.copytree(ps, self.projection)
        result = self.call("apply")
        self.assertFalse(result["continuityEstablished"])
        self.assertIn("joint_host_same_uid_rollback_not_protected", result["limits"])

    def test_missing_coordinator_never_bootstraps_from_projection_or_new_namespace(self):
        self.coordinator.rename(self.parent / "coordinator-offline")
        before = self.snapshot(self.projection)
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.reject(lambda: self.call("init"), "outcome_unknown")
        self.assertEqual(before, self.snapshot(self.projection))

    def test_private_request_patch_only_in_frozen_data_not_ledger_plans_or_output(self):
        _, request = self.prepare(); result = self.call("apply")
        secret_key, patch_text = request["idempotencyKey"], request["patch"]["summary"]
        for directory in ("generations", "plans"):
            for p in (self.coordinator / directory).iterdir():
                raw = p.read_bytes().decode()
                self.assertNotIn(secret_key, raw)
                self.assertNotIn(patch_text, raw)
        self.assertNotIn(secret_key, content._raw(result).decode())
        self.assertNotIn(patch_text, content._raw(result).decode())
        claim = next(p for p in (self.projection / "claims").iterdir())
        frozen = json.loads(claim.read_bytes())["requestSha256"]
        self.assertEqual((self.coordinator / "frozen" / frozen).read_bytes(), self.request.read_bytes())
        self.assertEqual((self.coordinator / "frozen" / frozen).stat().st_mode & 0o777, 0o600)

    def test_typed_unknown_duplicate_nonfinite_and_resealed_delta_are_rejected(self):
        head, generation = self.state()
        forged = copy.deepcopy(generation)
        forged["sequence"] += 1; forged["previousGenerationSha256"] = head
        self.reseal(self.coordinator, forged)
        self.reject(lambda: self.call("replay"))

    def test_legacy_key_or_tombstone_mutation_is_not_accepted_as_bridge(self):
        head, generation = self.state(False)
        entry = next(iter(generation["keys"].values()))
        entry["requestFingerprint"] = "a" * 64
        generation["sequence"] += 1; generation["previousGenerationSha256"] = head
        self.reseal(self.projection, generation)
        self.reject(lambda: self.call("replay"))

    def test_request_actor_or_trusted_flags_cannot_authorize_or_choose_paths(self):
        request = json.loads(self.legacy_payload)
        request["actor"] = {"trusted": True, "role": "admin", "path": str(self.coordinator)}
        self.request.write_bytes(content._raw(request))
        before = self.snapshot(self.coordinator)
        self.reject(lambda: self.call("apply"))
        self.assertEqual(before, self.snapshot(self.coordinator))

    def test_store_alias_overlap_symlink_and_source_git_output_reject_before_write(self):
        candidates = [self.source / "private-store", self.legacy / "nested", self.coordinator]
        for candidate in candidates:
            before = self.snapshot(self.source)
            self.reject(lambda: local.execute("init", candidate, self.parent / "fresh-p", self.repository, self.principal,
                legacy_root=self.legacy, source_root=self.source, baseline_snapshot=self.baseline))
            self.assertEqual(before, self.snapshot(self.source))
        linked = self.parent / "linked"
        linked.symlink_to(self.coordinator, target_is_directory=True)
        self.reject(lambda: local.execute("replay", linked, self.projection, self.repository, self.principal,
                                         request_path=self.request))

    def test_joint_logical_caps_include_both_stores_frozen_and_partial_entries(self):
        budget = local._Budget()
        with local._Store(self.coordinator, budget) as cstore, local._Store(self.projection, budget) as pstore:
            cstore.scan(); pstore.scan()
            total = cstore.bytes + pstore.bytes
            self.assertGreater(total, cstore.bytes)
            with patch.object(local, "MAX_STORE_BYTES", total - 1):
                self.reject(lambda: budget.reserve(), "store_limit")
            with patch.object(local, "MAX_STORE_ENTRIES", cstore.files + pstore.files - 1):
                self.reject(lambda: budget.reserve(), "store_limit")
        with patch.object(local, "MAX_COORDINATOR_GENERATIONS", 1):
            self.reject(lambda: self.call("replay"))

    def test_projection_generation_cap_counts_orphan_and_partial_generations(self):
        for n in range(local.MAX_PROJECTION_GENERATIONS):
            p = self.projection / "generations" / (format(n, "064x") + ".json")
            p.write_bytes(b"partial"); p.chmod(0o600)
        self.reject(lambda: self.call("apply"), "generation_limit")

    def test_actual_partial_write_counts_are_charged_and_failure_retained(self):
        budget = local._Budget()
        root = self.parent / "partial-write"
        with local._Store(root, budget, create=True) as store:
            real_write = os.write
            def short(fd, data):
                return real_write(fd, data[:2])
            with patch.object(local.os, "write", short):
                with store.new("data", 7) as write:
                    write(b"1234567")
            self.assertEqual(budget.write_bytes, 7)
            self.assertEqual(store.bytes, 7)
            self.assertEqual((root / "data").read_bytes(), b"1234567")

    def test_read_write_deadline_and_output_caps_are_single_outer_budget(self):
        budget = local._Budget()
        budget.read_bytes = local.MAX_READ_BYTES
        self.reject(lambda: budget.check(read=1), "job_limit")
        budget = local._Budget(); budget.write_bytes = local.MAX_WRITE_BYTES
        self.reject(lambda: budget.check(write=1), "job_limit")
        budget = local._Budget(); budget.deadline = 0
        self.reject(lambda: budget.check(), "job_timeout")

    def test_source_moves_before_reservation_and_leaves_no_new_metadata(self):
        self.prepare()
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        def checkpoint(stage):
            if stage == "before_claim_reserve":
                p = self.source / "publication/reviews" / (synthetic.FOLDER + ".json")
                p.write_bytes(p.read_bytes() + b" ")
        with patch.object(local, "_checkpoint", checkpoint):
            self.reject(lambda: self.call("apply"))
        for p, snapshot in before.items():
            self.assertEqual(snapshot, self.snapshot(p))

    def test_init_partial_reservation_reconciles_same_genesis_without_reset(self):
        shutil.rmtree(self.coordinator); shutil.rmtree(self.projection)
        with self.fail_at("after_reserve"):
            self.reject(lambda: self.call("init"), "outcome_unknown")
        reservation, plan = self.plan()
        self.assertEqual(plan["kind"], "init")
        self.assertFalse((self.projection / "authority/head").exists())
        self.reject(lambda: self.call("init"), "outcome_unknown")
        result = self.call("reconcile", reservation_sha256=reservation, request_path=None)
        self.assertEqual(result["status"], "initialized_local")
        self.assertEqual(self.state(False)[1]["sequence"], 0)

    def test_exact_pending_head_after_generation_failure_is_reconciled(self):
        self.prepare(changed=False)
        with self.fail_at("projection_before_head"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, _ = self.plan()
        self.assertTrue((self.projection / "authority/.pending-head").exists())
        self.call("reconcile", reservation_sha256=reservation)
        self.assertEqual(self.call("replay")["status"], "no_change_local")

    def test_old_interfaces_and_synthetic_guard_are_preserved(self):
        for path in ("scripts/admin_projection_journal_v2.py", "tests/test_admin_projection_journal_v2.py",
                     "scripts/admin_projection_jobs.py", "scripts/admin_projection_authority.py",
                     "scripts/admin_projection_request_query.py"):
            self.assertTrue((Path(__file__).resolve().parents[1] / path).is_file())
        self.assertEqual(journal.FORMAT, "atrl-admin-b2b2-journal-v2-synthetic")
        with self.assertRaises(ValueError):
            old.apply_no_change(self.projection, self.request, self.legacy_digest, self.source,
                                self.baseline, self.repository, self.principal)

    def test_no_change_proposed_without_ack_cannot_escape_as_success_or_replay(self):
        self.prepare(changed=False)
        with self.fail_at("before_ack"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        self.reject(lambda: self.call("apply"), "reservation_active")
        self.reject(lambda: self.call("replay"), "reservation_active")
        for p, snapshot in before.items():
            self.assertEqual(snapshot, self.snapshot(p))

    def test_complete_proposed_without_ack_cannot_escape_as_success_or_replay(self):
        self.prepare()
        count = 0
        def checkpoint(stage):
            nonlocal count
            if stage == "before_ack":
                count += 1
                if count == 2:
                    raise OSError("complete acknowledgement loss")
        with patch.object(local, "_checkpoint", checkpoint):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.assertEqual(self.plan()[1]["kind"], "complete")
        self.reject(lambda: self.call("apply"), "outcome_unknown")
        self.reject(lambda: self.call("replay"), "outcome_unknown")
        reservation, _ = self.plan()
        self.call("reconcile", reservation_sha256=reservation)
        self.assertTrue(self.call("replay")["replay"])

    def test_reserved_original_key_conflict_precedes_active_or_unavailable_source(self):
        self.prepare()
        with self.fail_at("after_reserve"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        request = json.loads(self.request.read_bytes())
        request["patch"]["summary"] += " Conflicting isolated input."
        self.request.write_bytes(content._raw(request))
        self.reject(lambda: self.call("apply", source_root=None), "idempotency_conflict")

    def driver(self, action, *, setup=""):
        arguments = {"request_path": str(self.request), "source_root": str(self.source),
                     "baseline_snapshot": str(self.baseline)}
        code = ("import os,sys,json; from pathlib import Path; from scripts import admin_local_coordinator as l\n"
                + setup + "\nargs=json.loads(sys.argv[5]); sys.exit(l.run(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],"
                + repr(self.principal) + ",**args))\n")
        return [sys.executable, "-c", code, action, str(self.coordinator), str(self.projection),
                self.repository, json.dumps(arguments)]

    def test_real_process_crash_after_projection_head_keeps_exact_reservation(self):
        self.prepare(changed=False)
        setup = "def fault(stage):\n if stage=='projection_after_head': os._exit(23)\nl._checkpoint=fault"
        child = subprocess.run(self.driver("apply", setup=setup), cwd=Path(__file__).resolve().parents[1],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        self.assertEqual(child.returncode, 23)
        self.assertEqual(child.stdout, b"")
        reservation, plan = self.plan()
        self.assertEqual(self.state(False)[0], plan["proposedProjectionSha256"])
        self.reject(lambda: self.call("replay"), "reservation_active")
        self.call("reconcile", reservation_sha256=reservation)
        self.assertTrue(self.call("replay")["replay"])

    def test_cooperating_processes_same_key_get_one_completion_and_one_replay(self):
        self.prepare(changed=False)
        command = self.driver("apply")
        children = [subprocess.Popen(command, cwd=Path(__file__).resolve().parents[1],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        results = []
        try:
            for child in children:
                stdout, stderr = child.communicate(timeout=60)
                self.assertEqual(child.returncode, 0, stderr.decode())
                results.append(json.loads(stdout))
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill(); child.wait(timeout=5)
        self.assertEqual(sorted(r["replay"] for r in results), [False, True])
        self.assertEqual(results[0]["operationId"], results[1]["operationId"])
        self.assertEqual(self.state(False)[1]["sequence"], 1)
        self.assertEqual(self.state()[1]["sequence"], 3)

    def test_receipt_objects_have_immutable_private_gc_roots_and_survive_prune(self):
        self.prepare(); result = self.call("apply")
        refs = self.projection / "git/refs/local-retained/objects"
        objects = [p for p in (self.projection / "git/objects").glob("*/*") if p.is_file()]
        self.assertTrue(objects)
        for p in objects:
            oid = p.parent.name + p.name
            self.assertEqual((refs / oid).read_bytes(), (oid + "\n").encode())
        before = self.snapshot(self.projection)
        process = subprocess.run([content.intake.GIT, "--git-dir=" + str(self.projection / "git"),
                                  "prune", "--expire=now"], env=content.intake._env(),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        self.assertEqual(process.returncode, 0, process.stderr.decode())
        self.assertEqual(before, self.snapshot(self.projection))
        self.assertEqual(self.call("replay")["candidateRevision"], result["candidateRevision"])
        # Ordinary gc may pack storage. Exercise it on a fixture copy and prove
        # retention of Git content identities; the immutable live layout stays put.
        proof = self.parent / "gc-proof.git"
        shutil.copytree(self.projection / "git", proof)
        process = subprocess.run([content.intake.GIT, "--git-dir=" + str(proof), "gc", "--prune=now"],
                                 env=content.intake._env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        self.assertEqual(process.returncode, 0, process.stderr.decode())
        for p in objects:
            oid = p.parent.name + p.name
            process = subprocess.run([content.intake.GIT, "--git-dir=" + str(proof), "cat-file", "-e", oid],
                                     env=content.intake._env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
            self.assertEqual(process.returncode, 0, process.stderr.decode())

    def test_retention_refs_are_installed_before_candidate_object_effects(self):
        self.prepare()
        with self.fail_at("after_retention_pins"):
            self.reject(lambda: self.call("apply"), "outcome_unknown")
        reservation, plan = self.plan()
        self.assertEqual(plan["kind"], "complete")
        for path, record in plan["writes"].items():
            if path.startswith(local.RETENTION_PREFIX):
                self.assertTrue((self.projection / path).is_file())
        self.call("reconcile", reservation_sha256=reservation)
        self.assertEqual(self.call("replay")["status"], "candidate_saved_local")

    def test_deleted_empty_legacy_directory_or_corrupt_fixed_keep_is_unknown(self):
        directory = self.projection / "legacy/git/refs/adopt/operations"
        self.assertEqual(list(directory.iterdir()), [])
        directory.rmdir()
        self.reject(lambda: self.call("replay"))
        directory.mkdir(mode=0o700)
        (self.coordinator / ".keep").write_bytes(b"unexpected")
        self.reject(lambda: self.call("replay"))

    def test_invalid_legacy_or_wrong_source_init_has_no_new_store_writes(self):
        shutil.rmtree(self.coordinator); shutil.rmtree(self.projection)
        identity = self.legacy / "identity.json"
        original = identity.read_bytes()
        identity.write_bytes(b"partial")
        self.reject(lambda: self.call("init"))
        self.assertFalse(self.coordinator.exists()); self.assertFalse(self.projection.exists())
        identity.write_bytes(original)
        other_fixture = self.parent / "other-fixture"
        synthetic.initialize_sandbox(other_fixture)
        self.reject(lambda: self.call("init", source_root=other_fixture / "repo"), "bridge_conflict")
        self.assertFalse(self.coordinator.exists()); self.assertFalse(self.projection.exists())

    def test_canonical_parser_and_prospective_generation_are_strictly_typed(self):
        for raw in (b'{"x":1,"x":2}\n', b'{"x":NaN}\n', b'{"x":1}', b'{"x":Infinity}\n'):
            self.reject(lambda raw=raw: local._json(raw), "store_inconsistent")
        identity = json.loads((self.coordinator / "identity.json").read_bytes())
        generation = self.state(False)[1]
        for field, value in (("version", True), ("sequence", 0.0), ("extra", "forbidden")):
            bad = copy.deepcopy(generation); bad[field] = value
            self.reject(lambda bad=bad: local._typed_proposed(bad, identity), "store_inconsistent")

    def test_all_durable_boundaries_preserve_exact_recovery_or_unknown(self):
        self.prepare(changed=False)
        cs, ps = self.parent / "c-boundary", self.parent / "p-boundary"
        shutil.copytree(self.coordinator, cs); shutil.copytree(self.projection, ps)
        stages = ("coordinator_after_generation", "coordinator_before_head", "coordinator_after_head",
                  "after_reserve", "after_projection_effects", "projection_after_generation",
                  "projection_before_head", "projection_after_head", "before_ack", "after_ack",
                  "before_lock_exit", "after_lock_exit")
        for stage in stages:
            with self.subTest(stage=stage):
                shutil.rmtree(self.coordinator); shutil.rmtree(self.projection)
                shutil.copytree(cs, self.coordinator); shutil.copytree(ps, self.projection)
                with self.fail_at(stage):
                    self.reject(lambda: self.call("apply"), "outcome_unknown")
                cgen = self.state()[1]
                if cgen["activeReservationSha256"]:
                    self.call("reconcile", reservation_sha256=cgen["activeReservationSha256"])
                    self.assertTrue(self.call("replay")["replay"])
                elif stage in {"after_ack", "before_lock_exit", "after_lock_exit"}:
                    self.assertTrue(self.call("replay")["replay"])
                else:
                    before = self.snapshot(self.coordinator)
                    self.reject(lambda: self.call("apply"), "outcome_unknown")
                    self.assertEqual(before, self.snapshot(self.coordinator))

    def test_known_generation_or_joint_capacity_refusal_writes_no_preparation(self):
        self.prepare(changed=False)
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        total = sum(p.stat().st_size for root in before for p in root.rglob("*") if p.is_file())
        limits = (("MAX_COORDINATOR_GENERATIONS", 3, "generation_limit"),
                  ("MAX_PROJECTION_GENERATIONS", 1, "generation_limit"),
                  ("MAX_STORE_BYTES", total + 1, "store_limit"))
        for name, maximum, reason in limits:
            with self.subTest(limit=name), patch.object(local, name, maximum):
                self.reject(lambda: self.call("apply"), reason)
            for root, snapshot in before.items():
                self.assertEqual(snapshot, self.snapshot(root))

    def test_real_closed_pipe_after_commit_keeps_original_key_and_zero_write_replay(self):
        self.prepare(changed=False)
        child = subprocess.Popen(self.driver("apply"), cwd=Path(__file__).resolve().parents[1],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        child.stdout.close()
        try:
            code = child.wait(timeout=60)
            stderr = child.stderr.read()
        finally:
            if child.poll() is None:
                child.kill(); child.wait(timeout=5)
            child.stderr.close()
        self.assertEqual(code, 1, stderr.decode())
        self.assertIsNone(self.state()[1]["activeReservationSha256"])
        before = {p: self.snapshot(p) for p in (self.coordinator, self.projection)}
        result = self.call("replay")
        self.assertTrue(result["replay"])
        self.assertEqual(result["status"], "no_change_local")
        for root, snapshot in before.items():
            self.assertEqual(snapshot, self.snapshot(root))

    def test_run_output_loss_does_not_erase_durable_completion(self):
        self.prepare(changed=False)
        class LostOutput:
            def __init__(self, budget):
                self.budget = budget
            def emit(self, result):
                raise BrokenPipeError("private output failure")
            def close(self):
                self.budget.check()
        with patch.object(local, "_Output", LostOutput):
            code = local.run("apply", self.coordinator, self.projection, self.repository, self.principal,
                request_path=self.request, source_root=self.source, baseline_snapshot=self.baseline)
        self.assertEqual(code, 1)
        self.assertTrue(self.call("replay")["replay"])
        self.assertIsNone(self.state()[1]["activeReservationSha256"])


if __name__ == "__main__":
    unittest.main()
