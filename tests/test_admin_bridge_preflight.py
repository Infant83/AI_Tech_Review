"""Isolated whole-history/live-source lifetime tests; runtime is owner-scheduled.

Existing synthetic writers create disposable fixtures before read-only guards.
Importing this module does not create roots, run Git or execute an API.
"""
from contextlib import contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import time
import traceback
import unittest
from unittest.mock import patch
import uuid

from scripts import admin_bridge_preflight as bridge
from scripts import admin_candidate_import as projection
from scripts import admin_history_observation as history
from scripts import admin_local_coordinator as local
from scripts import admin_projection_jobs as jobs
from scripts import admin_requests as requests
from scripts import admin_source_candidate as candidate
from scripts import admin_source_evidence as evidence
from scripts import admin_source_intake as intake
from tests import test_admin_history_observation as history_fixture
from tests import test_admin_local_coordinator as coordinator_fixture


class BridgePreflightTests(unittest.TestCase):
    def setUp(self):
        fixture = coordinator_fixture.CoordinatorTests("runTest")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.fixture = fixture
        self.coordinator, self.projection, self.legacy = fixture.coordinator, fixture.projection, fixture.legacy
        self.source, self.request, self.baseline = fixture.source, fixture.request, fixture.baseline

    def fresh(self, *, changed=True):
        value = json.loads(self.fixture.legacy_payload)
        value["idempotencyKey"] = str(uuid.uuid4())
        if changed:
            value["patch"]["summary"] += " PRIVATE shared lifetime metadata."
        self.request.write_bytes(projection._raw(value))
        return self.request.read_bytes()

    def inspect(self, payload=None, *, budget=None, **overrides):
        args = dict(legacy_root=self.legacy, source_root=self.source,
                    request_path=self.request, baseline_snapshot=self.baseline,
                    budget=local._Budget() if budget is None else budget)
        args.update(overrides)
        return bridge.inspect_request(self.coordinator, self.projection,
            self.fixture.repository, self.fixture.principal,
            self.request.read_bytes() if payload is None else payload, **args)

    def snapshot(self):
        return {str(root): history_fixture.HistoryObservationTests.snapshot(root)
                for root in (self.coordinator, self.projection, self.legacy,
                             self.source, self.baseline.parent)}

    def refused(self, function=None, reason=None):
        with self.assertRaises(bridge.BridgeError) as caught:
            (function or self.inspect)()
        if reason is not None:
            self.assertEqual(caught.exception.code, reason)
        rendered = "".join(traceback.format_exception(type(caught.exception), caught.exception,
                                                     caught.exception.__traceback__))
        for secret in (str(self.fixture.parent), self.fixture.principal, "PRIVATE shared",
                       json.loads(self.fixture.legacy_payload)["idempotencyKey"], "PRIVATE_BRIDGE_FAILURE"):
            self.assertNotIn(secret, rendered)
        return caught.exception.code

    def assert_report(self, report, *, fresh):
        self.assertEqual(report["format"], "atrl-admin-bridge-preflight-v1")
        self.assertEqual(report["status"], "fresh_preparation_observed" if fresh else "historical_request_observed")
        self.assertEqual(report["capacity"], "unsupported")
        self.assertEqual(report["storage_fit"], "unsupported")
        self.assertEqual(report["global_rollback_detection"], "unsupported")
        self.assertEqual(report["operational_root_assignment"], "unconfigured")
        self.assertIs(report["operationalFenceEstablished"], False)
        self.assertIs(report["continuityEstablished"], False)
        encoded = local.RAW(report)
        self.assertLessEqual(len(encoded), 16 * 1024)
        for secret in (str(self.fixture.parent), self.fixture.principal, "PRIVATE shared",
                       json.loads(self.fixture.legacy_payload)["idempotencyKey"]):
            self.assertNotIn(secret.encode(), encoded)
        self.assertNotIn("readPayloadBytes", report["counts"])
        self.assertNotIn("read_bytes", report["counts"])
        if fresh:
            self.assertEqual(set(report["fresh"]), {"status", "sourceEvidenceDigest", "candidateSha256",
                                                   "planDigest", "consumerCodeSha256"})
        else:
            self.assertEqual(report["fresh"], "not_inspected")

    def test_fresh_changed_and_no_change_share_one_parse_envelope_budget_and_locked_lifetime(self):
        for changed in (True, False):
            payload = self.fresh(changed=changed)
            before = self.snapshot()
            outer = history_fixture.BorrowedBudget(used=73, writes=11)
            original_stores, deadline = outer.stores, outer.deadline
            locked, contexts, adapters, frozen_inputs = set(), [], [], []
            real_locked, real_verify = projection._locked, candidate._verify_context
            real_prepare, real_collect = candidate._prepare_context, intake._collect_intake
            real_open = os.open
            @contextmanager
            def lock(store):
                with real_locked(store):
                    locked.add(store.root)
                    try:
                        yield
                    finally:
                        locked.remove(store.root)
            def prepare(*args, **kwargs):
                value = real_prepare(*args, **kwargs); contexts.append(value); return value
            def collect(*args, **kwargs):
                frozen_inputs.append(kwargs["frozen_request"])
                return real_collect(*args, **kwargs)
            def verify(context):
                adapters.append(context.budget)
                self.assertIs(context.frozen, frozen_inputs[0])
                self.assertIs(context.budget.outer.outer, outer)
                return real_verify(context)
            def checkpoint(stage):
                if stage == "after_serialization":
                    self.assertEqual(locked, {self.coordinator, self.projection, self.legacy})
                    self.assertEqual(len(contexts), 1)
                    self.assertIs(contexts[0].budget, adapters[0] if adapters else contexts[0].budget)
                    self.assertIn("sourceEvidence", contexts[0].result)
                if stage == "after_store_detach":
                    self.assertEqual(locked, set())
                    self.assertIs(outer.stores, original_stores)
                    self.assertEqual(outer.stores, [])
            def read_open(path, flags, *args, **kwargs):
                if os.fspath(path) != os.devnull:
                    self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
                return real_open(path, flags, *args, **kwargs)
            with self.subTest(changed=changed), patch.object(projection, "_locked", lock), \
                 patch.object(candidate, "_prepare_context", prepare), patch.object(candidate, "_verify_context", verify), \
                 patch.object(intake, "_collect_intake", collect), patch.object(bridge, "_checkpoint", checkpoint), \
                 patch.object(requests, "parse_request", wraps=requests.parse_request) as parsed, \
                 patch.object(evidence, "_envelope", wraps=evidence._envelope) as envelope, \
                 patch.object(candidate, "prepare_request_candidate", side_effect=AssertionError("public candidate API")), \
                 patch.object(history, "query_recorded_request", side_effect=AssertionError("public history API")), \
                 patch.object(local, "execute", side_effect=AssertionError("writer")), \
                 patch("os.open", read_open), patch("os.write", side_effect=AssertionError("write")), \
                 patch("pathlib.Path.write_bytes", side_effect=AssertionError("write")), \
                 patch("pathlib.Path.write_text", side_effect=AssertionError("write")), \
                 patch("os.mkdir", side_effect=AssertionError("mkdir")), patch("os.replace", side_effect=AssertionError("replace")):
                report = self.inspect(payload, budget=outer)
            self.assert_report(report, fresh=True)
            self.assertEqual(report["fresh"]["status"], "candidate_prepared" if changed else "no_change")
            self.assertEqual(parsed.call_count, 1); self.assertEqual(envelope.call_count, 1)
            self.assertEqual(len(contexts), 1); self.assertEqual(len(adapters), 2)
            self.assertIs(adapters[0], adapters[1])
            self.assertGreater(adapters[0].read_bytes, 0); self.assertGreater(outer.read_bytes, 73)
            self.assertEqual(outer.write_bytes, 11); self.assertEqual(outer.deadline, deadline)
            self.assertIs(outer.stores, original_stores); self.assertEqual(outer.stores, [])
            self.assertEqual(self.snapshot(), before)

    def test_matching_history_completed_and_no_change_never_open_source(self):
        payloads = [(self.fixture.legacy_payload, "matching_legacy_no_change")]
        for changed, disposition in ((False, "matching_no_change"), (True, "matching_completed")):
            self.fixture.prepare(changed=changed); self.fixture.call("apply")
            payloads.append((self.request.read_bytes(), disposition))
        self.source.rename(self.fixture.fixture / "source-offline")
        self.baseline.unlink()
        with patch.object(candidate, "_prepare_context", side_effect=AssertionError("offline source touched")), \
             patch.object(bridge, "_fresh_paths", side_effect=AssertionError("fresh paths touched")):
            for payload, disposition in payloads:
                with self.subTest(disposition=disposition):
                    report = self.inspect(payload, source_root=object(), baseline_snapshot=object())
                    self.assert_report(report, fresh=False)
                    self.assertEqual(report["disposition"], disposition)

    def test_conflict_reserved_and_orphan_refuse_before_fresh_collection(self):
        value = json.loads(self.fixture.legacy_payload)
        value["patch"]["summary"] += " PRIVATE conflicting value"
        with patch.object(candidate, "_prepare_context", side_effect=AssertionError("fresh on conflict")):
            self.refused(lambda: self.inspect(projection._raw(value)), "idempotency_conflict")
        self.fixture.prepare()
        with self.fixture.fail_at("after_reserve"):
            self.fixture.reject(lambda: self.fixture.call("apply"), "outcome_unknown")
        with patch.object(candidate, "_prepare_context", side_effect=AssertionError("fresh on reservation")):
            self.refused(reason="outcome_unknown")
        orphan = self.projection / "generations" / ("f" * 64 + ".json")
        orphan.write_bytes(b"partial"); orphan.chmod(0o600)
        with patch.object(candidate, "_prepare_context", side_effect=AssertionError("fresh on orphan")):
            self.refused()

    def configure_gate(self):
        control = self.fixture.parent / "entry"; control.mkdir(mode=0o700)
        for name in (".keep", "lock"):
            (control / name).write_bytes(b""); (control / name).chmod(0o600)
        namespace = projection._operator(self.fixture.repository, self.fixture.principal)
        imported = (self.fixture.imports / "identity.json").read_bytes()
        info = self.fixture.parent.stat(); tools, _ = local._codes(local._Budget())
        binding = {"format": jobs.ENTRY_FORMAT, "version": 1, "namespace": namespace,
            "paths": {"coordinator": str(self.coordinator), "projection": str(self.projection),
                "legacy": str(self.legacy), "imports": str(self.fixture.imports), "source": str(self.source),
                "baseline": str(self.baseline), "sourceCommon": str(self.source / ".git")},
            "parents": {name: {"device": info.st_dev, "inode": info.st_ino} for name in ("coordinator", "projection")},
            "sourceCommon": json.loads(imported)["sourceCommon"],
            "legacyIdentitySha256": projection._sha((self.legacy / "identity.json").read_bytes()),
            "projectionIdentitySha256": projection._sha(imported), "toolCodeSha256": tools}
        (control / "binding.json").write_bytes(projection._raw(binding)); (control / "binding.json").chmod(0o600)
        stack = ExitStack(); self.addCleanup(stack.close)
        stack.enter_context(patch.object(jobs, "ENTRY_NAMESPACE_SHA256", projection._sha(projection._raw(namespace))))
        stack.enter_context(patch.object(jobs, "ENTRY_BINDING_ROOT", str(control)))
        return binding

    def test_configured_gate_binds_fresh_source_and_baseline_after_history_classification(self):
        payload = self.fresh(); self.configure_gate()
        report = self.inspect(payload)
        self.assertEqual(report["gateContext"], "configured_binding_verified")
        for field in ("source_root", "baseline_snapshot"):
            with self.subTest(field=field), \
                 patch.object(candidate, "_prepare_context", side_effect=AssertionError("wrong path collected")):
                self.refused(lambda: self.inspect(payload, **{field: self.fixture.parent / "different"}), "entry_binding_invalid")
        with patch.object(candidate, "_prepare_context", side_effect=AssertionError("historical source collected")):
            self.assert_report(self.inspect(self.fixture.legacy_payload, source_root=object(), baseline_snapshot=object()), fresh=False)

    def test_absent_key_requires_full_fresh_context_and_exact_frozen_file_bytes(self):
        payload = self.fresh()
        for field in ("source_root", "request_path", "baseline_snapshot"):
            with self.subTest(field=field):
                self.refused(lambda: self.inspect(payload, **{field: None}), "unconfigured")
        altered = json.loads(payload); altered["patch"]["summary"] += " different file"
        self.request.write_bytes(projection._raw(altered))
        self.refused(lambda: self.inspect(payload), "input_changed")
        self.request.write_bytes(payload)
        self.refused(lambda: self.inspect(payload, request_path=self.coordinator / "identity.json"), "invalid_arguments")

    def test_history_membership_change_during_preparation_and_source_change_during_cleanup_refuse(self):
        payload = self.fresh()
        directory = self.legacy / "git/refs/adopt/operations"
        real_prepare = candidate._prepare_context
        def prepare(*args, **kwargs):
            result = real_prepare(*args, **kwargs); directory.rmdir(); return result
        try:
            with patch.object(candidate, "_prepare_context", prepare):
                self.refused(lambda: self.inspect(payload), "invalid_bridge_context")
        finally:
            directory.mkdir(mode=0o700, exist_ok=True)
        raw = self.request.read_bytes(); real_detach = history._Registrations.detach
        def detach(view):
            real_detach(view); self.request.write_bytes(raw + b" ")
        try:
            with patch.object(history._Registrations, "detach", detach):
                self.refused(lambda: self.inspect(payload), "input_changed")
        finally:
            self.request.write_bytes(raw)

    def test_output_and_preconsumed_outer_exact_edges_never_replenish(self):
        payload = self.fixture.legacy_payload
        outer = history_fixture.BorrowedBudget(used=91, writes=7)
        first = self.inspect(payload, budget=outer)
        size, read = len(local.RAW(first)), outer.read_bytes
        equal = history_fixture.BorrowedBudget(limit=read, used=91, writes=7)
        self.assert_report(self.inspect(payload, budget=equal), fresh=False)
        self.assertEqual(equal.read_bytes, read); self.assertEqual(equal.write_bytes, 7)
        self.refused(lambda: self.inspect(payload, budget=history_fixture.BorrowedBudget(limit=read-1, used=91, writes=7)))
        with patch.object(bridge, "MAX_OUTPUT_BYTES", size):
            self.inspect(payload)
        with patch.object(bridge, "MAX_OUTPUT_BYTES", size-1):
            self.refused(lambda: self.inspect(payload), "stdout_limit")
        budget = local._Budget(); budget.deadline = time.monotonic() + 1000
        self.refused(lambda: self.inspect(payload, budget=budget), "invalid_budget")
        self.refused(lambda: self.inspect(payload, budget=None, legacy_root=None), "unconfigured")

    def test_final_cleanup_deadline_store_list_change_and_real_close_failure_refuse(self):
        payload = self.fresh()
        for boundary in ("after_serialization", "after_store_detach", "after_code_exit"):
            budget = local._Budget()
            def expire(stage):
                if stage == boundary:budget.deadline = 0
            with self.subTest(boundary=boundary), patch.object(bridge, "_checkpoint", expire):
                self.refused(lambda: self.inspect(payload, budget=budget), "job_timeout")
        budget = local._Budget(); original = budget.stores
        def change_list(stage):
            if stage == "after_serialization":budget.stores = []
        with patch.object(bridge, "_checkpoint", change_list):
            self.refused(lambda: self.inspect(payload, budget=budget), "observation_changed")
        self.assertEqual(original, [])
        real_close = os.close; owner = Path(bridge.__file__).stat(); failed = []
        def close(fd):
            info = os.fstat(fd)
            real_close(fd)
            if (info.st_dev, info.st_ino) == (owner.st_dev, owner.st_ino):
                failed.append(True); raise OSError("PRIVATE_BRIDGE_FAILURE")
        with patch("os.close", close):
            self.refused(lambda: self.inspect(payload), "invalid_bridge_context")
        self.assertEqual(failed, [True])

    def test_own_reader_pins_and_adapter_failures_are_sanitized_without_private_context_escape(self):
        payload = self.fresh(); real_pin = history._pin; count = 0
        def pin(fd, path, budget):
            nonlocal count
            value = real_pin(fd, path, budget)
            if Path(path).name == "admin_bridge_preflight.py":
                count += 1
                if count > 1:return "0" * 64, value[1]
            return value
        with patch.object(history, "_pin", pin):
            self.refused(lambda: self.inspect(payload), "observation_changed")
        with patch.object(candidate, "_verify_context", side_effect=OSError("PRIVATE_BRIDGE_FAILURE")):
            self.refused(lambda: self.inspect(payload), "invalid_bridge_context")
        self.assertIsNone(jobs.ENTRY_NAMESPACE_SHA256); self.assertIsNone(jobs.ENTRY_BINDING_ROOT)
        self.assertEqual((local.MAX_KEYS, local.MAX_BASES, local.MAX_SELECTED_FILES,
                          local.MAX_SELECTED_BYTES, local.MAX_OBJECT_BYTES), (8,4,128,4*1024*1024,1024*1024))
