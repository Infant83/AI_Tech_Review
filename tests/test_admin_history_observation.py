"""Private C/P plus explicit V1 historical-observation fixtures only.

Fixture creation uses the existing isolated test harness before each read-only
guard. The runtime owner schedules all execution; importing this module neither
creates a fixture nor invokes a writer, build, network request or process.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import traceback
import unittest
from unittest.mock import patch
import uuid

from scripts import admin_candidate_import as content
from scripts import admin_history_observation as observation
from scripts import admin_local_coordinator as local
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as jobs
from scripts import admin_projection_request_query as old_query
from scripts import admin_requests as requests
from scripts import admin_source_intake as intake
from tests import test_admin_local_coordinator as coordinator_fixture


class BorrowedBudget(local._Budget):
    """A smaller shared outer life, with deliberately nonzero prior counters."""
    def __init__(self, *, limit=local.MAX_READ_BYTES, used=0, writes=0):
        super().__init__()
        self.limit, self.read_bytes, self.write_bytes = limit, used, writes

    def check(self, read=0, write=0):
        super().check(read=read, write=write)
        if self.read_bytes > self.limit:
            raise local.LocalError("job_limit")

    def read_size(self, maximum):
        self.check()
        return min(super().read_size(maximum), self.limit + 1 - self.read_bytes)


class HistoryObservationTests(unittest.TestCase):
    def setUp(self):
        # Composition avoids inheriting/re-running the coordinator's 43 tests.
        fixture = coordinator_fixture.CoordinatorTests("runTest")
        self.addCleanup(fixture.doCleanups)
        if self._testMethodName == "test_original_missing_derived_state_and_empty_directories_are_preserved":
            real_call = fixture.call
            def call(action, **kwargs):
                if action == "init":
                    for path in (fixture.legacy / "states").glob("*.json"):
                        path.unlink()
                return real_call(action, **kwargs)
            fixture.call = call
        fixture.setUp()
        self.fixture = fixture
        self.coordinator, self.projection, self.legacy = fixture.coordinator, fixture.projection, fixture.legacy
        self.repository, self.principal = fixture.repository, fixture.principal
        self.payload = fixture.legacy_payload

    def query(self, payload=None, *, budget=None, legacy=None):
        return observation.query_recorded_request(self.coordinator, self.projection,
            self.repository, self.principal, self.payload if payload is None else payload,
            legacy_root=self.legacy if legacy is None else legacy,
            budget=local._Budget() if budget is None else budget)

    def rejected(self, action=None, code=None):
        with self.assertRaises(observation.ObservationError) as caught:
            (action or self.query)()
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        rendered = "".join(traceback.format_exception(type(caught.exception), caught.exception,
                                                     caught.exception.__traceback__))
        request = json.loads(self.payload)
        for secret in (str(self.fixture.parent), self.principal, request["idempotencyKey"],
                       request["patch"]["summary"], "PRIVATE_HISTORY_DETAIL"):
            self.assertNotIn(secret, rendered)
        return caught.exception.code

    @staticmethod
    def snapshot(root):
        value = {}
        for path in root.rglob("*"):
            relative = path.relative_to(root).as_posix()
            info = path.stat()
            value[("directory" if path.is_dir() else "file", relative)] = (
                info.st_mode & 0o777, None if path.is_dir() else hashlib.sha256(path.read_bytes()).hexdigest())
        return value

    @staticmethod
    def footprint(root):
        paths = list(root.rglob("*"))
        return sum(p.stat().st_size for p in paths if p.is_file()), len(paths)

    def stores_snapshot(self):
        return {root: self.snapshot(root) for root in (self.coordinator, self.projection, self.legacy)}

    def assert_report(self, result, disposition):
        self.assertEqual(result["format"], "atrl-admin-history-observation-v1")
        self.assertEqual(result["status"], "historical_request_observed")
        self.assertEqual(result["scope"], "recorded_request_history_only")
        self.assertEqual(result["disposition"], disposition)
        for name in ("fresh", "capacity", "global_rollback_detection"):
            self.assertEqual(result[name], "unsupported")
        self.assertEqual(result["operational_root_assignment"], "unconfigured")
        self.assertEqual(result["gateContext"], "entry_gate_not_selected")
        self.assertEqual(result["inputBoundary"], "trusted_explicit_roots")
        self.assertIs(result["operationalFenceEstablished"], False)
        self.assertIs(result["continuityEstablished"], False)
        encoded = content._raw(result)
        request = json.loads(self.payload)
        for secret in (str(self.fixture.parent), self.principal, request["idempotencyKey"],
                       request["patch"]["summary"]):
            self.assertNotIn(secret.encode(), encoded)
        self.assertLessEqual(len(encoded), 16 * 1024)
        self.assertNotIn(result["status"], {"accepted", "candidate_saved_local", "published"})

    def test_full_legacy_tuple_and_history_are_observed_with_no_authority_claim(self):
        before = self.stores_snapshot()
        result = self.query()
        self.assert_report(result, "matching_legacy_no_change")
        request = json.loads(self.payload)
        _, key, operation = jobs._key({"repositoryId": self.repository, "principal": self.principal,
                                      "operation": requests.OPERATION}, request)
        self.assertEqual(result["keyHash"], key)
        self.assertEqual(result["operationId"], operation)
        self.assertEqual(result["requestFingerprint"], requests.request_fingerprint(request))
        self.assertEqual(self.stores_snapshot(), before)

    def test_local_no_change_and_changed_receipt_are_queried_offline(self):
        payloads = []
        self.fixture.prepare(changed=False)
        self.fixture.call("apply")
        payloads.append((self.fixture.request.read_bytes(), "matching_no_change", None))
        self.fixture.prepare(changed=True)
        saved = self.fixture.call("apply")
        payloads.append((self.fixture.request.read_bytes(), "matching_completed", saved["candidateRevision"]))
        self.fixture.source.rename(self.fixture.fixture / "source-offline")
        self.fixture.imports.rename(self.fixture.parent / "imports-offline")
        self.fixture.baseline.unlink()
        before = self.stores_snapshot()
        for payload, disposition, revision in payloads:
            with self.subTest(disposition=disposition):
                result = self.query(payload)
                self.assert_report(result, disposition)
                self.assertEqual(result["record"]["candidateRevision"], revision)
                request = json.loads(payload)
                _, key, _ = jobs._key({"repositoryId": self.repository, "principal": self.principal,
                                      "operation": requests.OPERATION}, request)
                entry = self.fixture.state()[1]["keys"][key]
                for field, value in entry.items():
                    self.assertEqual(result["record"][field], value)
        self.assertEqual(self.stores_snapshot(), before)

    def test_fingerprint_conflict_and_scope_absence_never_rekey_or_accept(self):
        request = json.loads(self.payload)
        request["patch"]["summary"] += " PRIVATE different fingerprint"
        before = self.stores_snapshot()
        self.rejected(lambda: self.query(content._raw(request)), "idempotency_conflict")
        request["idempotencyKey"] = str(uuid.uuid4())
        result = self.query(content._raw(request))
        self.assert_report(result, "key_absent_observed")
        self.assertIsNone(result["record"])
        self.assertEqual(self.stores_snapshot(), before)

    def test_reserved_and_acknowledged_claims_remain_unknown_without_reconcile(self):
        self.fixture.prepare()
        with self.fixture.fail_at("after_reserve"):
            self.fixture.reject(lambda: self.fixture.call("apply"), "outcome_unknown")
        before = self.stores_snapshot()
        self.rejected(lambda: self.query(self.fixture.request.read_bytes()))
        self.assertEqual(self.stores_snapshot(), before)
        reservation, plan = self.fixture.plan()
        relative = next(iter(plan["writes"]))
        partial = self.projection / relative
        self.assertFalse(partial.exists())
        partial.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        partial.write_bytes(b"truncated pending claim"); partial.chmod(0o600)
        before = self.stores_snapshot()
        self.rejected(lambda: self.query(self.fixture.request.read_bytes()))
        self.assertEqual(self.stores_snapshot(), before)
        partial.unlink()  # Fixture repair only; the observer never reconciles.
        self.fixture.call("reconcile", reservation_sha256=reservation)
        # A different new claim is acknowledged but deliberately not completed.
        self.fixture.prepare()
        with self.fixture.fail_at("after_claim_ack"):
            self.fixture.reject(lambda: self.fixture.call("apply"), "outcome_unknown")
        before = self.stores_snapshot()
        self.rejected(lambda: self.query(self.fixture.request.read_bytes()))
        self.assertEqual(self.stores_snapshot(), before)

    def test_partial_orphan_and_projection_rollback_are_never_silently_excluded(self):
        initial = self.snapshot(self.projection)
        self.fixture.prepare(); self.fixture.call("apply")
        advanced = self.snapshot(self.projection)
        orphan = self.projection / "generations" / ("f" * 64 + ".json")
        orphan.write_bytes(b"partial"); orphan.chmod(0o600)
        before = self.stores_snapshot()
        self.rejected(lambda: self.query(self.fixture.request.read_bytes()))
        self.assertEqual(self.stores_snapshot(), before)
        orphan.unlink()
        self.assertEqual(self.snapshot(self.projection), advanced)
        # The preserved C head cannot authorize an older P head.
        current_head = (self.projection / "authority/head").read_bytes()
        initial_head = next(value for (kind, name), value in initial.items() if kind == "file" and name == "authority/head")
        self.assertNotEqual(initial_head[1], hashlib.sha256(current_head).hexdigest())
        identity = json.loads((self.coordinator / "identity.json").read_bytes())
        pidentity = json.loads((self.coordinator / "frozen" / identity["projectionStoreIdentitySha256"]).read_bytes())
        phead = self.fixture.initial["projectionHeadSha256"]
        self.assertEqual(pidentity["format"], local.PROJECTION_FORMAT)
        (self.projection / "authority/head").write_bytes((phead + "\n").encode())
        self.rejected(lambda: self.query(self.fixture.request.read_bytes()))

    def test_joint_C_P_rollback_remains_outside_the_observation_claim(self):
        frozen_c, frozen_p = self.fixture.parent / "old-C", self.fixture.parent / "old-P"
        shutil.copytree(self.coordinator, frozen_c); shutil.copytree(self.projection, frozen_p)
        self.fixture.prepare(); self.fixture.call("apply")
        shutil.rmtree(self.coordinator); shutil.rmtree(self.projection)
        shutil.copytree(frozen_c, self.coordinator); shutil.copytree(frozen_p, self.projection)
        result = self.query(self.payload)
        self.assert_report(result, "matching_legacy_no_change")
        self.assertEqual(result["global_rollback_detection"], "unsupported")
        self.assertIs(result["continuityEstablished"], False)

    def test_original_missing_derived_state_and_empty_directories_are_preserved(self):
        self.assertEqual(list((self.legacy / "states").glob("*.json")), [])
        directory = self.legacy / "git/refs/adopt/operations"
        self.assertEqual(list(directory.iterdir()), [])
        before = self.stores_snapshot()
        self.assert_report(self.query(), "matching_legacy_no_change")
        self.assertEqual(self.stores_snapshot(), before)
        directory.rmdir()
        self.rejected()

    def test_explicit_V1_full_raw_mode_membership_and_missing_state_are_required(self):
        identity = self.legacy / "identity.json"
        original = identity.read_bytes()
        identity.write_bytes(original[:-1] + b" ")
        self.rejected()
        identity.write_bytes(original)
        identity.chmod(0o640); self.rejected(); identity.chmod(0o600)
        state = next((self.legacy / "states").glob("*.json"))
        raw_state = state.read_bytes(); state.unlink(); self.rejected()
        state.write_bytes(raw_state); state.chmod(0o600)
        extra = self.legacy / "states" / ("e" * 64 + ".json")
        extra.write_bytes(b"{}\n"); extra.chmod(0o600); self.rejected()

    def test_missing_roots_and_aliases_do_not_bootstrap_or_select_new_identity(self):
        before = self.stores_snapshot()
        self.rejected(lambda: observation.query_recorded_request(self.coordinator, self.projection,
            self.repository, self.principal, self.payload, legacy_root=None, budget=local._Budget()))
        alias = self.fixture.parent / "legacy-alias"
        alias.symlink_to(self.legacy)
        self.rejected(lambda: self.query(legacy=alias))
        missing = self.fixture.parent / "missing-store"
        self.rejected(lambda: observation.query_recorded_request(missing, self.projection,
            self.repository, self.principal, self.payload, legacy_root=self.legacy, budget=local._Budget()))
        self.assertFalse(missing.exists())
        self.assertEqual(self.stores_snapshot(), before)

    def test_single_frozen_payload_no_public_API_or_write_syscalls(self):
        before = self.stores_snapshot()
        real_open, real_parse = os.open, requests.parse_request
        def read_open(path, flags, *args, **kwargs):
            if os.fspath(path) != os.devnull:
                self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            return real_open(path, flags, *args, **kwargs)
        with patch.object(requests, "parse_request", wraps=real_parse) as parsed, \
             patch.object(local, "execute", side_effect=AssertionError("Writer API called")), \
             patch.object(local, "run", side_effect=AssertionError("Writer API called")), \
             patch.object(local, "_apply", side_effect=AssertionError("Writer called")), \
             patch.object(local, "_reconcile", side_effect=AssertionError("Writer called")), \
             patch.object(local, "_result", side_effect=AssertionError("Writer report called")), \
             patch.object(old_query, "query_recorded_request", side_effect=AssertionError("Nested outer budget")), \
             patch("os.open", read_open), patch("os.write", side_effect=AssertionError("Write syscall")), \
             patch("os.mkdir", side_effect=AssertionError("Mkdir")), patch("os.replace", side_effect=AssertionError("Replace")), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("Write bytes")), \
             patch("pathlib.Path.write_text", side_effect=AssertionError("Write text")):
            self.assert_report(self.query(), "matching_legacy_no_change")
        self.assertEqual(parsed.call_count, 1)
        self.assertEqual(self.stores_snapshot(), before)

    def test_payload_32000_byte_edge_and_required_outer_budget(self):
        payload = self.payload + b" " * (32_000 - len(self.payload))
        self.assert_report(self.query(payload), "matching_legacy_no_change")
        for invalid in (payload + b" ", bytearray(self.payload), None, {}):
            with self.subTest(kind=type(invalid).__name__):
                self.rejected(lambda: observation.query_recorded_request(self.coordinator, self.projection,
                    self.repository, self.principal, invalid, legacy_root=self.legacy, budget=local._Budget()))
        self.rejected(lambda: observation.query_recorded_request(self.coordinator, self.projection,
            self.repository, self.principal, self.payload, legacy_root=self.legacy, budget=None))

    def test_same_outer_prior_read_and_write_counters_and_exact_remaining_read(self):
        budget = BorrowedBudget(used=123, writes=7)
        result = self.query(budget=budget)
        self.assert_report(result, "matching_legacy_no_change")
        exact = budget.read_bytes
        self.assertGreater(exact, 123)
        self.assertEqual(budget.write_bytes, 7)
        equal = BorrowedBudget(limit=exact, used=123, writes=7)
        self.query(budget=equal)
        self.assertEqual(equal.read_bytes, exact)
        self.assertEqual(equal.write_bytes, 7)
        self.rejected(lambda: self.query(budget=BorrowedBudget(limit=exact - 1, used=123, writes=7)))

    def test_shared_outer_store_list_is_restored_after_success_failure_and_reentry(self):
        class ExistingStore:
            def __init__(self, byte_count, entries):
                self.bytes, self.files = byte_count, entries
        budget = BorrowedBudget(used=123, writes=9)
        first, second = ExistingStore(7, 1), ExistingStore(11, 2)
        original_list = budget.stores
        original_list.extend((first, second))
        original_deadline = budget.deadline
        previous_read = budget.read_bytes
        def preserved():
            nonlocal previous_read
            self.assertIs(budget.stores, original_list)
            self.assertEqual(len(budget.stores), 2)
            self.assertIs(budget.stores[0], first)
            self.assertIs(budget.stores[1], second)
            self.assertEqual(budget.deadline, original_deadline)
            self.assertEqual(budget.write_bytes, 9)
            self.assertGreater(budget.read_bytes, previous_read)
            previous_read = budget.read_bytes
        for _ in range(2):
            self.assert_report(self.query(budget=budget), "matching_legacy_no_change")
            preserved()
        def fault(stage):
            if stage == "after_authority":
                raise OSError("PRIVATE_HISTORY_DETAIL")
        with patch.object(observation, "_checkpoint", fault):
            self.rejected(lambda: self.query(budget=budget))
        preserved()
        self.assert_report(self.query(budget=budget), "matching_legacy_no_change")
        preserved()

    def test_invalid_deadline_values_are_bounded_fixed_budget_refusals(self):
        cases = (("huge_positive", 10 ** 400), ("huge_negative", -(10 ** 400)),
                 ("nan", float("nan")), ("positive_infinity", float("inf")),
                 ("negative_infinity", -float("inf")), ("true", True), ("false", False))
        with patch.object(observation, "_codes", side_effect=AssertionError("Invalid budget opened code")):
            for label, deadline in cases:
                budget = BorrowedBudget(used=17, writes=3)
                original_stores = budget.stores
                budget.deadline = deadline
                with self.subTest(kind=label):
                    self.rejected(lambda: self.query(budget=budget), "invalid_budget")
                    self.assertIs(budget.stores, original_stores)
                    self.assertEqual(budget.stores, [])
                    self.assertEqual((budget.read_bytes, budget.write_bytes), (17, 3))

    def test_outer_deadline_is_checked_after_registration_detach_cleanup(self):
        class ExistingStore:
            bytes, files = 7, 1
        budget = BorrowedBudget(used=33, writes=4)
        first, second = ExistingStore(), ExistingStore()
        original_stores = budget.stores
        original_stores.extend((first, second))
        real_detach = observation._Registrations.detach
        def detach(view):
            real_detach(view)
            view.outer.deadline = 0
        with patch.object(observation._Registrations, "detach", detach):
            self.rejected(lambda: self.query(budget=budget), "job_timeout")
        self.assertIs(budget.stores, original_stores)
        self.assertEqual(len(budget.stores), 2)
        self.assertIs(budget.stores[0], first)
        self.assertIs(budget.stores[1], second)
        self.assertGreater(budget.read_bytes, 33)
        self.assertEqual(budget.write_bytes, 4)

    def test_owned_joint_caps_and_external_V1_caps_keep_separate_units(self):
        cb, cn = self.footprint(self.coordinator); pb, pn = self.footprint(self.projection)
        vb, vn = self.footprint(self.legacy)
        self.assertGreater(vb, 0)
        with patch.object(local, "MAX_STORE_BYTES", cb + pb), \
             patch.object(local, "MAX_STORE_ENTRIES", cn + pn), \
             patch.object(authority, "MAX_STORE_BYTES", vb), patch.object(authority, "MAX_STORE_FILES", vn):
            self.assert_report(self.query(), "matching_legacy_no_change")
        for owner, name, limit in ((local, "MAX_STORE_BYTES", cb + pb - 1),
                                   (local, "MAX_STORE_ENTRIES", cn + pn - 1),
                                   (authority, "MAX_STORE_BYTES", vb - 1),
                                   (authority, "MAX_STORE_FILES", vn - 1)):
            with self.subTest(limit=name, owner=owner.__name__), patch.object(owner, name, limit):
                self.rejected()
        self.assertEqual((local.MAX_STORE_BYTES, local.MAX_STORE_ENTRIES), (64 * 1024 * 1024, 2048))
        self.assertEqual((authority.MAX_STORE_BYTES, authority.MAX_STORE_FILES, authority.MAX_KEYS),
                         (512 * 1024 * 1024, 10_000, 128))

    def test_role_metadata_caps_refuse_before_oversized_target_payload_reads(self):
        self.fixture.prepare(changed=False)
        self.fixture.call("apply")
        _, request_plan = self.fixture.latest_plan("no_change")
        request_digest = request_plan["requestSha256"]
        self.assertIsInstance(request_digest, str)
        all_requests = {value["requestSha256"] for value in
                        (json.loads(p.read_bytes()) for p in (self.coordinator / "plans").glob("*.json"))
                        if value["requestSha256"] is not None}
        generic_frozen = next(p for p in (self.coordinator / "frozen").iterdir() if p.name not in all_requests)
        projection_object = next(p for p in (self.projection / "git/objects").glob("*/*") if p.is_file())
        cases = (("C_control", self.coordinator / "identity.json", 65_537),
                 ("C_frozen", generic_frozen, 4 * 1024 * 1024 + 1),
                 ("C_request", self.coordinator / "frozen" / request_digest, 32_001),
                 ("P_compressed_object", projection_object, 1_084_193))
        real_read = os.read
        for role, target, size in cases:
            original, original_mode = target.read_bytes(), target.stat().st_mode & 0o777
            target.write_bytes(b"x" * size)
            identity = (target.stat().st_dev, target.stat().st_ino)
            attempts = []
            def read(fd, amount):
                metadata = os.fstat(fd)
                if (metadata.st_dev, metadata.st_ino) == identity:
                    attempts.append(amount)
                    raise AssertionError("Oversized target payload read before metadata refusal")
                return real_read(fd, amount)
            try:
                with self.subTest(role=role), patch("os.read", read):
                    self.rejected(code="control_limit")
                self.assertEqual(attempts, [])
            finally:
                target.write_bytes(original)
                target.chmod(original_mode)
        self.assert_report(self.query(), "matching_legacy_no_change")

    def test_generation_key_and_base_caps_are_not_enlarged_or_skipped(self):
        self.assertEqual((local.MAX_KEYS, local.MAX_BASES, local.MAX_PROJECTION_GENERATIONS,
                          local.MAX_COORDINATOR_GENERATIONS), (8, 4, 21, 42))
        self.assertEqual((local.MAX_SELECTED_FILES, local.MAX_SELECTED_BYTES, local.MAX_OBJECT_BYTES),
                         (128, 4 * 1024 * 1024, 1024 * 1024))
        for name, value in (("MAX_COORDINATOR_GENERATIONS", 1), ("MAX_PROJECTION_GENERATIONS", 0),
                            ("MAX_KEYS", 0), ("MAX_BASES", 0)):
            with self.subTest(limit=name), patch.object(local, name, value):
                self.rejected()
        with patch.object(authority, "MAX_KEYS", 0):
            self.rejected()

    def test_output_limit_exact_and_late_outer_deadlines_refuse(self):
        first = self.query(); size = len(content._raw(first))
        with patch.object(observation, "MAX_OUTPUT_BYTES", size):
            self.assert_report(self.query(), "matching_legacy_no_change")
        with patch.object(observation, "MAX_OUTPUT_BYTES", size - 1):
            self.rejected()
        for boundary in ("after_serialization", "after_lock_exit"):
            budget = BorrowedBudget()
            def expire(stage):
                if stage == boundary:
                    budget.deadline = 0
            with self.subTest(boundary=boundary), patch.object(observation, "_checkpoint", expire):
                self.rejected(lambda: self.query(budget=budget))

    def test_after_serialization_raw_and_membership_changes_are_still_in_lock(self):
        target = self.coordinator / "identity.json"
        original = target.read_bytes()
        directory = self.legacy / "git/refs/adopt/operations"
        real_locked = content._locked
        locked = set()
        @contextmanager
        def track_lock(store):
            with real_locked(store):
                locked.add(store.root)
                try:
                    yield
                finally:
                    locked.remove(store.root)
        for kind in ("raw", "membership"):
            changed = False
            def late(stage):
                nonlocal changed
                if stage == "after_serialization" and not changed:
                    self.assertEqual(locked, {self.coordinator, self.projection, self.legacy})
                    changed = True
                    if kind == "raw":
                        target.write_bytes(original[:-1] + b" ")
                    else:
                        directory.rmdir()
            with self.subTest(kind=kind), patch.object(observation, "_checkpoint", late), \
                 patch.object(content, "_locked", track_lock):
                self.rejected()
            self.assertTrue(changed)
            self.assertEqual(locked, set())
            target.write_bytes(original); target.chmod(0o600)
            directory.mkdir(mode=0o700, exist_ok=True)

    def test_late_raw_membership_mode_and_anchor_changes_refuse(self):
        target = self.coordinator / "identity.json"
        original = target.read_bytes()
        def replace_lock():
            lock = self.coordinator / "lock"
            lock.unlink(); lock.write_bytes(b""); lock.chmod(0o600)
        mutations = (lambda: target.write_bytes(original[:-1] + b" "),
                     lambda: target.chmod(0o640),
                     lambda: (self.legacy / "git/refs/adopt/operations").rmdir(), replace_lock)
        for number, mutate in enumerate(mutations):
            changed = False
            def late(stage):
                nonlocal changed
                if stage == "after_authority" and not changed:
                    changed = True; mutate()
            with self.subTest(number=number), patch.object(observation, "_checkpoint", late):
                self.rejected()
            self.assertTrue(changed)
            target.write_bytes(original); target.chmod(0o600)
            (self.legacy / "git/refs/adopt/operations").mkdir(mode=0o700, exist_ok=True)
        moved = self.fixture.parent / "original-projection"
        def replace_root(stage):
            if stage == "after_authority":
                self.projection.rename(moved)
                shutil.copytree(moved, self.projection)
        with patch.object(observation, "_checkpoint", replace_root):
            self.rejected()

    def test_late_observer_and_original_reader_code_pin_changes_refuse(self):
        real_pin, real_tool = observation._pin, intake._tool_bytes
        for kind in ("observer", "runtime_reader"):
            changed = False
            def checkpoint(stage):
                nonlocal changed
                if stage == "after_authority":
                    changed = True
            def pin(fd, path, budget):
                value = real_pin(fd, path, budget)
                return ("0" * 64, value[1]) if changed and kind == "observer" else value
            def tool_bytes(path, budget=None):
                value = real_tool(path, budget)
                return value + b"\n" if changed and kind == "runtime_reader" and Path(path).name == "admin_local_coordinator.py" else value
            with self.subTest(kind=kind), patch.object(observation, "_checkpoint", checkpoint), \
                 patch.object(observation, "_pin", pin), patch.object(intake, "_tool_bytes", tool_bytes):
                self.rejected()

    def test_last_FD_close_errors_and_private_dependency_details_are_sanitized(self):
        real_close, real_pin = os.close, observation._pin
        armed, failed, observer_fd = False, False, None
        def pin(fd, path, budget):
            nonlocal observer_fd
            observer_fd = fd
            return real_pin(fd, path, budget)
        def checkpoint(stage):
            nonlocal armed
            if stage == "after_serialization":
                armed = True
        def close(fd):
            nonlocal failed
            real_close(fd)
            if armed and fd == observer_fd and not failed:
                failed = True
                raise OSError("PRIVATE_HISTORY_DETAIL")
        with patch.object(observation, "_checkpoint", checkpoint), patch.object(observation, "_pin", pin), \
             patch("os.close", close):
            self.rejected()
        self.assertTrue(failed)
        for error in (RecursionError("PRIVATE_HISTORY_DETAIL"),
                      subprocess.SubprocessError("PRIVATE_HISTORY_DETAIL"),
                      OSError("PRIVATE_HISTORY_DETAIL")):
            with self.subTest(kind=type(error).__name__), patch.object(local, "_state", side_effect=error):
                self.rejected()

    def test_V1_store_actual_FD_close_failure_cannot_be_swallowed(self):
        real_store_close, real_close = observation._V1Store.close, os.close
        closing, failed = False, False
        def store_close(store):
            nonlocal closing
            closing = True
            try:
                return real_store_close(store)
            finally:
                closing = False
        def close(fd):
            nonlocal failed
            real_close(fd)
            if closing and not failed:
                failed = True
                raise OSError("PRIVATE_HISTORY_DETAIL")
        with patch.object(observation._V1Store, "close", store_close), patch("os.close", close):
            self.rejected()
        self.assertTrue(failed)

    def test_historical_code_maps_and_unconfigured_selectors_stay_unchanged(self):
        paths = content._tool_paths() | {"scripts/admin_projection_jobs.py", "scripts/admin_projection_authority.py",
                                       "scripts/admin_projection_journal_v2.py", "scripts/admin_local_coordinator.py"}
        root = Path(local.__file__).resolve().parents[1]
        before = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in paths}
        self.assertEqual(len(intake._tool_paths()), 8)
        self.assertEqual(len(content._tool_paths()), 9)
        self.assertEqual(len(content._tool_paths() | {"scripts/admin_projection_jobs.py"}), 10)
        self.assertEqual(len(paths), 13)
        self.assertIsNone(jobs.ENTRY_NAMESPACE_SHA256)
        self.assertIsNone(jobs.ENTRY_BINDING_ROOT)
        self.assert_report(self.query(), "matching_legacy_no_change")
        self.assertEqual({name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in paths}, before)
        self.assertIsNone(jobs.ENTRY_NAMESPACE_SHA256)
        self.assertIsNone(jobs.ENTRY_BINDING_ROOT)
        with self.assertRaises(content.ImportError):
            content._validate_intent({"format": observation.FORMAT}, "0" * 64)


if __name__ == "__main__":
    unittest.main()
