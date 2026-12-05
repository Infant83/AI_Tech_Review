"""Prepared cooperative entry guard. All enrolled identities are test fixtures.

The runtime owner schedules this suite. Importing it creates no fixtures and
does not enroll an operational namespace or execute source code from a review.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import patch
import uuid

from scripts import admin_candidate_import as content
from scripts import admin_local_coordinator as local
from scripts import admin_projection_jobs as old
from scripts import admin_request_jobs as synthetic


class EntryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="prepared-entry-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.root.chmod(0o700)
        (self.root / ".keep").write_bytes(b"")
        self.repository, self.principal = str(uuid.uuid4()), "trusted-entry-fixture"
        self.namespace = content._operator(self.repository, self.principal)
        self.control = self.root / "entry"
        self.co, self.proj = self.root / "coordinator", self.root / "projection"
        self.legacy, self.imports = self.root / "legacy", self.root / "imports"
        self.source, self.baseline = self.root / "source", self.root / "baseline/snapshot.json"
        self.request = self.root / "request.json"
        self.digest = "1" * 64

    def rejected(self, call, reason):
        with self.assertRaises((old.JobError, local.LocalError)) as caught:
            call()
        self.assertEqual(caught.exception.code, reason)

    def selected(self, binding=True):
        stack = ExitStack()
        stack.enter_context(patch.object(old, "ENTRY_NAMESPACE_SHA256", content._sha(content._raw(self.namespace))))
        stack.enter_context(patch.object(old, "ENTRY_BINDING_ROOT", str(self.control) if binding else None))
        self.addCleanup(stack.close)
        return stack

    def arguments(self):
        return {"coordinator": self.co, "projection": self.proj, "legacy": None,
                "imports": None, "source": None, "baseline": None}

    def make_binding(self, *, real=False):
        self.control.mkdir(mode=0o700)
        for name in (".keep", "lock"):
            (self.control / name).write_bytes(b"")
            (self.control / name).chmod(0o600)
        self.tools, _ = local._codes(local._Budget())
        parent = self.root.stat()
        common = self.source / ".git"
        source_common = {"device": 0, "inode": 1}
        legacy_sha, import_sha = "a" * 64, "b" * 64
        if real:
            original = (self.imports / "identity.json").read_bytes()
            source_common = json.loads(original)["sourceCommon"]
            import_sha = content._sha(original)
            legacy_sha = content._sha((self.legacy / "identity.json").read_bytes())
        self.binding = {"format": old.ENTRY_FORMAT, "version": 1, "namespace": self.namespace,
            "paths": {"coordinator": str(self.co), "projection": str(self.proj),
                      "legacy": str(self.legacy), "imports": str(self.imports),
                      "source": str(self.source), "baseline": str(self.baseline), "sourceCommon": str(common)},
            "parents": {name: {"device": parent.st_dev, "inode": parent.st_ino}
                        for name in ("coordinator", "projection")},
            "sourceCommon": source_common, "legacyIdentitySha256": legacy_sha,
            "projectionIdentitySha256": import_sha, "toolCodeSha256": self.tools}
        self.save_binding()

    def save_binding(self):
        path = self.control / "binding.json"
        path.write_bytes(content._raw(self.binding)); path.chmod(0o600)

    def gate(self, budget=None, arguments=None):
        return old._entry_gate(self.namespace, budget or local._Budget(),
                               self.arguments() if arguments is None else arguments, self.tools)

    def consume_gate(self, budget=None, callback=None):
        with self.gate(budget) as entry:
            if callback is not None:
                callback(entry)

    def old_calls(self):
        args = (self.repository, self.principal)
        return [
            lambda: old.initialize_writer(self.legacy, self.imports, self.source, self.baseline, *args),
            lambda: old.stage_base(self.legacy, self.imports, self.digest, *args),
            lambda: old.apply_no_change(self.legacy, self.request, self.digest, self.source, self.baseline, *args),
            lambda: old._initialize(self.legacy, self.imports, self.source, self.baseline, *args),
            lambda: old._stage(self.legacy, self.imports, self.digest, *args),
            lambda: old._apply(self.legacy, self.request, self.digest, self.source, self.baseline, *args),
        ]

    def call(self, action, **overrides):
        args = dict(legacy_root=self.legacy, import_root=self.imports, source_root=self.source,
                    baseline_snapshot=self.baseline, request_path=self.request)
        args.update(overrides)
        return local.execute(action, self.co, self.proj, self.repository, self.principal, **args)

    def prepare(self, *, changed_base=False):
        fixture = self.root / "fixture"
        synthetic.initialize_sandbox(fixture)
        self.source, self.request = fixture / "repo", fixture / "example-request.json"
        self.baseline = fixture / "baseline/snapshot.json"
        request = json.loads(self.request.read_bytes())
        registration = json.loads((self.source / "publication/reviews" / (synthetic.FOLDER + ".json")).read_bytes())
        request["patch"] = {"summary": registration["review"]["summary"]}
        self.request.write_bytes(content._raw(request))
        content.initialize_store(self.imports, self.source, self.repository, self.principal)
        self.digest = content.import_projection(self.imports, self.source, self.request, self.baseline,
            self.repository, self.principal)["projectionDigest"]
        if changed_base:
            original = self.request.read_bytes()
            request["idempotencyKey"] = str(uuid.uuid4())
            request["patch"]["summary"] += " Isolated entry fixture change."
            self.changed_request = content._raw(request)
            self.request.write_bytes(self.changed_request)
            self.changed_digest = content.import_projection(self.imports, self.source, self.request, self.baseline,
                self.repository, self.principal)["projectionDigest"]
            self.request.write_bytes(original)
        old.initialize_writer(self.legacy, self.imports, self.source, self.baseline, self.repository, self.principal)
        self.make_binding(real=True)
        self.selected()

    @staticmethod
    def snapshot(root):
        return {str(path.relative_to(root)): (path.stat().st_mode, path.read_bytes())
                for path in root.rglob("*") if path.is_file()}

    def test_installed_selection_is_inactive(self):
        self.assertIsNone(old.ENTRY_NAMESPACE_SHA256)
        self.assertIsNone(old.ENTRY_BINDING_ROOT)
        self.assertFalse(old._entry_selected(self.namespace))

    def test_selected_old_apis_and_internals_refuse_before_budget_or_io_even_without_binding(self):
        self.selected(binding=False)
        with patch.object(old, "_Budget", side_effect=AssertionError("old budget opened")):
            for call in self.old_calls():
                self.rejected(call, "legacy_entry_fenced")
        self.assertFalse(self.legacy.exists())

    def test_selected_old_cli_routes_cannot_initialize_a_different_fresh_root(self):
        self.selected(binding=False)
        for command in ("init-writer", "stage-base", "apply-no-change"):
            argv = [command, "--store", str(self.root / ("fresh-" + command)),
                    "--repository-id", self.repository, "--principal", self.principal]
            if command in {"init-writer", "stage-base"}:
                argv += ["--projection-store", str(self.imports)]
            if command != "stage-base":
                argv += ["--root", str(self.source), "--baseline-snapshot", str(self.baseline)]
            if command != "init-writer":
                argv += ["--projection-digest", self.digest]
            if command == "apply-no-change":
                argv += ["--request", str(self.request)]
            output = io.BytesIO()
            with patch.object(old.sys, "stdout", types.SimpleNamespace(buffer=output)):
                self.assertEqual(old.main(argv), 1)
            self.assertEqual(json.loads(output.getvalue())["reason"], "legacy_entry_fenced")
            self.assertFalse((self.root / ("fresh-" + command)).exists())

    def test_other_namespace_reaches_existing_body(self):
        self.selected(binding=False)
        self.repository = str(uuid.uuid4())
        class ExistingBodyReached(Exception):
            pass
        with patch.object(old, "_Budget", side_effect=ExistingBodyReached):
            for call in self.old_calls():
                with self.assertRaises(ExistingBodyReached):
                    call()

    def test_selected_coordinator_without_binding_refuses_before_gated_body(self):
        self.selected(binding=False)
        with patch.object(local, "_execute_gated", side_effect=AssertionError("opened C/P")):
            self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        self.assertFalse(self.co.exists()); self.assertFalse(self.proj.exists())

    def test_exact_control_is_readonly_and_charged_to_one_joint_budget(self):
        self.make_binding(); self.selected()
        before = self.snapshot(self.control); budget = local._Budget()
        with patch.object(old, "_Budget", side_effect=AssertionError("nested budget")):
            with self.gate(budget) as entry:
                entry.verify()
                self.assertEqual(budget.stores, [entry.store])
                self.assertEqual(entry.store.files, 3)
                self.assertEqual(entry.store.bytes, len((self.control / "binding.json").read_bytes()))
        self.assertGreater(budget.read_bytes, len((self.control / "binding.json").read_bytes()))
        self.assertEqual(budget.write_bytes, 0)
        self.assertEqual(before, self.snapshot(self.control))

    def test_binding_control_bytes_and_entries_share_coordinator_capacity(self):
        self.make_binding(); self.selected()
        size = (self.control / "binding.json").stat().st_size
        for field, limit in (("MAX_STORE_BYTES", size - 1), ("MAX_STORE_ENTRIES", 2)):
            with self.subTest(field=field), patch.object(local, field, limit):
                self.rejected(lambda: self.consume_gate(), "store_limit")
        self.assertFalse(self.co.exists())

    def test_wrong_new_roots_and_code_pins_refuse_before_legacy_reads(self):
        self.make_binding(); self.selected()
        with patch.object(local, "_legacy", side_effect=AssertionError("consulted legacy")):
            self.rejected(lambda: local.execute("init", self.root / "another-coordinator", self.proj,
                self.repository, self.principal, legacy_root=self.legacy, source_root=self.source), "entry_binding_invalid")
            self.binding["toolCodeSha256"] = {**self.tools, "scripts/admin_projection_jobs.py": "0" * 64}
            self.save_binding()
            self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        self.assertFalse(self.co.exists()); self.assertFalse(self.proj.exists())

    def test_missing_corrupt_extra_and_symlink_controls_never_unfence_old_writer(self):
        self.make_binding(); self.selected()
        valid = (self.control / "binding.json").read_bytes()
        for bad in (b"{}\n", valid.rstrip(b"\n"), valid.replace(b'"version":1', b'"version":true'),
                    valid.replace(b'"version":1', b'"version":1,"version":1'),
                    valid.replace(b'"version":1', b'"version":NaN')):
            (self.control / "binding.json").write_bytes(bad)
            self.rejected(lambda: self.consume_gate(), "entry_binding_invalid")
            self.rejected(self.old_calls()[0], "legacy_entry_fenced")
        (self.control / "binding.json").write_bytes(valid)
        (self.control / "orphan").write_bytes(b"")
        self.rejected(lambda: self.consume_gate(), "entry_binding_invalid")
        (self.control / "orphan").unlink()
        (self.control / "binding.json").unlink()
        self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        (self.root / "external-binding").write_bytes(valid)
        (self.control / "binding.json").symlink_to(self.root / "external-binding")
        self.rejected(lambda: self.consume_gate(), "entry_binding_invalid")

    def test_binding_root_symlink_alias_overlap_and_parent_replacement_refuse(self):
        self.make_binding(); self.selected()
        alias = self.root / "entry-alias"; alias.symlink_to(self.control, target_is_directory=True)
        with patch.object(old, "ENTRY_BINDING_ROOT", str(alias)):
            self.rejected(lambda: self.call("init"), "outcome_unknown")
        self.binding["paths"]["source"] = str(self.co)
        self.save_binding()
        self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        self.binding["paths"]["source"] = str(self.source)
        self.binding["parents"]["coordinator"]["inode"] += 1
        self.save_binding()
        self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        self.assertFalse(self.co.exists()); self.assertFalse(self.proj.exists())

    def test_binding_change_and_close_failure_cannot_return_success(self):
        self.make_binding(); self.selected()
        with self.assertRaises(old.JobError) as caught:
            with self.gate():
                self.binding["legacyIdentitySha256"] = "c" * 64
                self.save_binding()
        self.assertEqual(caught.exception.code, "entry_binding_invalid")
        # A late close failure is observable; all remaining descriptors close.
        target = [None]
        close = old.os.close
        def fail(fd):
            close(fd)
            if fd == target[0]:
                raise OSError("isolated close failure")
        with patch.object(old.os, "close", side_effect=fail):
            self.rejected(lambda: self.consume_gate(callback=lambda entry: target.__setitem__(0, entry.store.dirs[""][0])),
                          "outcome_unknown")

    def test_identical_binding_bytes_on_a_replacement_inode_are_not_accepted(self):
        self.make_binding(); self.selected()
        original = (self.control / "binding.json").read_bytes()
        with self.assertRaises(old.JobError) as caught:
            with self.gate() as entry:
                other = self.root / "replacement-binding"
                other.write_bytes(original); other.chmod(0o600)
                os.replace(other, self.control / "binding.json")
                entry.verify()
        self.assertEqual(caught.exception.code, "entry_binding_invalid")

    def test_control_gate_serializes_cooperating_calls(self):
        self.make_binding(); self.selected()
        entered = threading.Event(); acquired = threading.Event()
        def other():
            entered.set()
            with self.gate():
                acquired.set()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.gate():
                pending = pool.submit(other)
                self.assertTrue(entered.wait(2))
                self.assertFalse(acquired.wait(.1))
            pending.result(timeout=5)
        self.assertTrue(acquired.is_set())

    def test_bound_init_stage_no_change_changed_and_offline_replay_preserve_inputs(self):
        self.prepare(changed_base=True)
        protected = {name: self.snapshot(root) for name, root in
                     (("source", self.source), ("imports", self.imports), ("legacy", self.legacy), ("control", self.control))}
        self.assertEqual(self.call("init")["status"], "initialized_local")
        self.call("stage", digest=self.digest)
        first = self.call("apply")
        self.assertEqual(first["status"], "no_change_local")
        self.request.write_bytes(self.changed_request)
        self.call("stage", digest=self.changed_digest)
        changed = self.call("apply")
        self.assertEqual(changed["status"], "candidate_saved_local")
        self.assertFalse(changed["continuityEstablished"])
        before = self.snapshot(self.co), self.snapshot(self.proj)
        self.source.rename(self.root / "source-offline")
        self.imports.rename(self.root / "imports-offline")
        self.legacy.rename(self.root / "legacy-offline")
        replay = self.call("replay", source_root=None, import_root=None, legacy_root=None, baseline_snapshot=None)
        self.assertEqual(replay["candidateRevision"], changed["candidateRevision"])
        applied = self.call("apply", source_root=None, import_root=None, legacy_root=None, baseline_snapshot=None)
        self.assertTrue(applied["replay"])
        self.assertEqual(applied["candidateRevision"], changed["candidateRevision"])
        self.assertEqual(before, (self.snapshot(self.co), self.snapshot(self.proj)))
        self.assertEqual(protected["source"], self.snapshot(self.root / "source-offline"))
        self.assertEqual(protected["imports"], self.snapshot(self.root / "imports-offline"))
        self.assertEqual(protected["legacy"], self.snapshot(self.root / "legacy-offline"))
        self.assertEqual(protected["control"], self.snapshot(self.control))

    def test_outer_gate_is_held_during_init_preflight_and_final_coordinator_projection_close(self):
        self.prepare()
        original_legacy, original_close = local._legacy, local._Store.close
        observations = {"preflight": 0, "closes": 0}
        def assert_locked():
            fd = os.open(self.control / "lock", os.O_RDONLY | os.O_NOFOLLOW)
            try:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
        def legacy(store):
            if store.root == self.legacy and not self.co.exists():
                assert_locked(); observations["preflight"] += 1
            return original_legacy(store)
        def close(store):
            if store.root in (self.co, self.proj) and store.dirs:
                assert_locked(); observations["closes"] += 1
            return original_close(store)
        with patch.object(local, "_legacy", side_effect=legacy), patch.object(local._Store, "close", close):
            self.call("init")
        self.assertEqual(observations, {"preflight": 1, "closes": 2})

    def test_final_entry_close_crossing_deadline_cannot_return_completed_api_success(self):
        self.prepare(); self.call("init"); self.call("stage", digest=self.digest); self.call("apply")
        before = self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)
        close = old._EntryStore.close
        expired = []
        def late_close(store):
            close(store)
            if store.root == self.control:
                # Expire only AFTER the real final control FD cleanup, where
                # an in-gate check cannot observe the changed deadline.
                store.budget.deadline = 0
                expired.append(True)
        with patch.object(old._EntryStore, "close", late_close):
            self.rejected(lambda: self.call("replay", source_root=None), "job_timeout")
        self.assertEqual(expired, [True])
        self.assertEqual(before, (self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)))
        self.assertTrue(self.call("replay", source_root=None)["replay"])

    def test_wrong_canonical_common_path_refuses_init_before_creating_either_store(self):
        self.prepare()
        self.binding["paths"]["sourceCommon"] = str(self.root / "unrelated-common")
        self.save_binding()
        before = self.snapshot(self.legacy), self.snapshot(self.imports), self.snapshot(self.control)
        self.rejected(lambda: self.call("init"), "entry_binding_invalid")
        self.assertFalse(self.co.exists()); self.assertFalse(self.proj.exists())
        self.assertEqual(before, (self.snapshot(self.legacy), self.snapshot(self.imports), self.snapshot(self.control)))

    def test_wrong_live_common_path_refuses_fresh_no_change_and_changed_before_claim(self):
        self.prepare(changed_base=True)
        self.call("init"); self.call("stage", digest=self.digest); self.call("stage", digest=self.changed_digest)
        unchanged = self.request.read_bytes()
        self.binding["paths"]["sourceCommon"] = str(self.root / "unrelated-common")
        self.save_binding()
        for payload in (unchanged, self.changed_request):
            self.request.write_bytes(payload)
            before = self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)
            self.rejected(lambda: self.call("apply"), "entry_binding_invalid")
            self.assertEqual(before, (self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)))

    def test_live_common_binding_requires_both_original_path_and_original_inode(self):
        self.source.mkdir(mode=0o700)
        common = self.source / ".git"; common.mkdir(mode=0o700)
        self.make_binding()
        info = common.stat()
        self.binding["sourceCommon"] = {"device": info.st_dev, "inode": info.st_ino}
        self.save_binding(); self.selected()
        source = types.SimpleNamespace(common=common)
        with self.gate() as entry:
            entry.source(source)
            renamed = self.root / "renamed-common"
            common.rename(renamed)
            self.assertEqual(renamed.stat().st_ino, info.st_ino)
            source.common = renamed
            self.rejected(lambda: entry.source(source), "entry_binding_invalid")
            common.mkdir(mode=0o700)
            source.common = common
            self.assertNotEqual(common.stat().st_ino, info.st_ino)
            self.rejected(lambda: entry.source(source), "entry_binding_invalid")

    def test_fresh_final_source_rechecks_common_binding_before_frozen_plan_or_claim(self):
        self.prepare(); self.call("init"); self.call("stage", digest=self.digest)
        before = self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)
        original_final = content._final_source
        def changed_common(source, *args):
            original_final(source, *args)
            source.common = self.root / "unrelated-common-after-final-source"
        with patch.object(content, "_final_source", side_effect=changed_common):
            self.rejected(lambda: self.call("apply"), "entry_binding_invalid")
        self.assertEqual(before, (self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)))

    def test_selected_ack_loss_is_unknown_until_exact_reservation_reconciles(self):
        self.prepare(); self.call("init"); self.call("stage", digest=self.digest)
        def fault(stage):
            if stage == "before_ack":
                raise OSError("isolated acknowledgement loss")
        with patch.object(local, "_checkpoint", side_effect=fault):
            self.rejected(lambda: self.call("apply"), "outcome_unknown")
        head = (self.co / "authority/head").read_text().strip()
        generation = json.loads((self.co / "generations" / (head + ".json")).read_bytes())
        reservation = generation["activeReservationSha256"]
        self.rejected(lambda: self.call("replay"), "reservation_active")
        self.rejected(lambda: self.call("reconcile", reservation_sha256="0" * 64), "reservation_mismatch")
        self.call("reconcile", reservation_sha256=reservation, source_root=None)
        self.assertTrue(self.call("replay", source_root=None)["replay"])

    def test_selected_real_closed_pipe_preserves_changed_result_and_zero_write_replay(self):
        self.prepare(changed_base=True)
        self.call("init"); self.call("stage", digest=self.changed_digest)
        self.request.write_bytes(self.changed_request)
        arguments = {"request_path": str(self.request), "source_root": str(self.source),
                     "baseline_snapshot": str(self.baseline)}
        program = ("import json,sys; from scripts import admin_projection_jobs as j; "
                   "from scripts import admin_local_coordinator as l; "
                   "j.ENTRY_NAMESPACE_SHA256=sys.argv[1]; j.ENTRY_BINDING_ROOT=sys.argv[2]; "
                   "sys.exit(l.run('apply',sys.argv[3],sys.argv[4],sys.argv[5],sys.argv[6],**json.loads(sys.argv[7])))")
        child = subprocess.Popen([sys.executable, "-B", "-c", program,
            old.ENTRY_NAMESPACE_SHA256, str(self.control), str(self.co), str(self.proj),
            self.repository, self.principal, json.dumps(arguments)],
            cwd=Path(__file__).resolve().parents[1], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        child.stdout.close()
        try:
            code = child.wait(timeout=60)
            stderr = child.stderr.read()
        finally:
            child.stderr.close()
            if child.poll() is None:
                child.kill(); child.wait(timeout=5)
        self.assertEqual(code, 1)
        self.assertEqual(stderr, b"")
        before = self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)
        result = self.call("replay", source_root=None, baseline_snapshot=None)
        self.assertEqual(result["status"], "candidate_saved_local")
        self.assertTrue(result["replay"])
        self.assertEqual(before, (self.snapshot(self.co), self.snapshot(self.proj), self.snapshot(self.control)))

    def test_current_complete_ledgers_alone_exceed_the_preserved_128_file_cap(self):
        repo = Path(__file__).resolve().parents[1]
        names = [path for folder in ("publication/reviews", "publication/requests", "publication_changes")
                 for path in (repo / folder).glob("*.json")]
        self.assertGreaterEqual(len(names), 181)
        self.assertEqual(local.MAX_SELECTED_FILES, 128)
        entries = [{"bytes": 1} for _ in range(181)]
        self.rejected(lambda: local._selected(entries), "base_limit")
        self.assertFalse(self.co.exists()); self.assertFalse(self.proj.exists())


if __name__ == "__main__":
    unittest.main()
