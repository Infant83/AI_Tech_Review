"""B2b2-Q: one fixed byte request, disposable local history, no writer calls."""
from contextlib import contextmanager, ExitStack
import fcntl
import hashlib
import json
import math
import os
import pty
from pathlib import Path
import select
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest.mock import patch
import uuid

from scripts import admin_candidate_import as projection
from scripts import admin_projection_authority as authority
from scripts import admin_projection_jobs as writer
from scripts import admin_projection_request_query as query
from scripts import admin_request_jobs as synthetic
from scripts import admin_requests
from scripts import admin_source_intake as intake


class ProjectionRequestQueryTests(unittest.TestCase):
    OLD_FILES = (
        "scripts/admin_requests.py", "scripts/admin_source_intake.py",
        "scripts/admin_candidate_import.py", "scripts/admin_projection_jobs.py",
        "tests/test_admin_projection_jobs.py", "tests/test_admin_candidate_import.py",
        ".automation/admin-readonly/README.md", "scripts/admin_projection_refs.py",
        "tests/test_admin_projection_refs.py", "scripts/admin_projection_authority.py",
        "tests/test_admin_projection_authority.py", "tests/test_admin_source_intake.py",
    )

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.parent = Path(cls.temporary.name).resolve()
        (cls.parent / ".keep").write_bytes(b"")
        cls.fixture = cls.parent / "fixture"
        synthetic.initialize_sandbox(cls.fixture)
        cls.source = cls.fixture / "repo"
        cls.request_path = cls.fixture / "example-request.json"
        cls.baseline = cls.fixture / "baseline/snapshot.json"
        cls.projection = cls.parent / "projection"
        cls.original = cls.parent / "original"
        cls.repository = str(uuid.uuid4())
        cls.principal = "trusted-local-query-test"
        request = json.loads(cls.request_path.read_bytes())
        registration = json.loads((cls.source / "publication/reviews" /
                                   (synthetic.FOLDER + ".json")).read_bytes())
        request["patch"] = {"summary": registration["review"]["summary"]}
        cls.payload = synthetic._raw(request)
        cls.request_path.write_bytes(cls.payload)
        projection.initialize_store(cls.projection, cls.source, cls.repository, cls.principal)
        result = projection.import_projection(cls.projection, cls.source, cls.request_path,
            cls.baseline, cls.repository, cls.principal)
        cls.digest = result["projectionDigest"]
        writer.initialize_writer(cls.original, cls.projection, cls.source, cls.baseline,
                                 cls.repository, cls.principal)
        writer.stage_base(cls.original, cls.projection, cls.digest, cls.repository, cls.principal)
        writer.apply_no_change(cls.original, cls.request_path, cls.digest, cls.source,
                               cls.baseline, cls.repository, cls.principal)
        # An unrelated completed key shares the preserved base but must remain
        # part of every final global observation.
        second = {**request, "idempotencyKey": str(uuid.uuid4())}
        cls.request_path.write_bytes(synthetic._raw(second))
        writer.apply_no_change(cls.original, cls.request_path, cls.digest, cls.source,
                               cls.baseline, cls.repository, cls.principal)
        cls.request_path.write_bytes(cls.payload)
        cls.namespace = json.loads((cls.original / "identity.json").read_bytes())["namespace"]
        cls.key = writer._key(cls.namespace, request)[1]
        cls.other_key = writer._key(cls.namespace, second)[1]

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.working = tempfile.TemporaryDirectory(dir=self.parent)
        self.addCleanup(self.working.cleanup)
        self.store = Path(self.working.name) / "store"
        shutil.copytree(self.original, self.store)

    @staticmethod
    def snapshot(root):
        result = {}
        for path in sorted(root.rglob("*")):
            info = path.lstat()
            item = [stat.S_IFMT(info.st_mode), stat.S_IMODE(info.st_mode), info.st_nlink]
            if stat.S_ISREG(info.st_mode):
                item += [info.st_size, hashlib.sha256(path.read_bytes()).hexdigest()]
            elif stat.S_ISLNK(info.st_mode):
                item.append(os.readlink(path))
            result[path.relative_to(root).as_posix()] = tuple(item)
        return result

    def call(self, payload=None):
        return query.query_recorded_request(self.store, self.repository, self.principal,
                                            self.payload if payload is None else payload)

    def reject(self, reason, *, function=None, preserve=True):
        before = self.snapshot(self.store) if preserve else None
        with self.assertRaises(query.QueryError) as caught:
            (function or self.call)()
        self.assertIn(caught.exception.code, {reason} if isinstance(reason, str) else set(reason))
        for private in [str(self.parent), self.principal, self.repository,
                        json.loads(self.payload)["idempotencyKey"]]:
            self.assertNotIn(private, str(caught.exception))
        if preserve:
            self.assertEqual(before, self.snapshot(self.store))
        return caught.exception.code

    @contextmanager
    def read_only(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("query entered a writer/live-input path")
        with ExitStack() as stack:
            for module, name in [
                (writer, "_state"), (writer, "_registration"), (writer, "_tool_hashes"),
                (writer, "initialize_writer"), (writer, "stage_base"), (writer, "apply_no_change"),
                (writer, "validate_review_registration"), (projection, "_tool_hashes"),
                (projection, "_read_object"), (projection, "initialize_store"),
                (projection, "import_projection"), (projection._Store, "new"),
                (projection._Store, "write"), (projection._Store, "pin"),
                (intake, "_collect_intake"), (authority, "observe_writer_authority"),
            ]:
                stack.enter_context(patch.object(module, name, side_effect=forbidden))
            stack.enter_context(patch.object(subprocess, "Popen", side_effect=forbidden))
            yield

    def assert_report(self, report, disposition="matching_recorded_no_change"):
        self.assertIs(report["ok"], True)
        self.assertEqual(report["schemaVersion"], 1)
        self.assertEqual(report["status"], "recorded_request_observed_local")
        self.assertEqual(report["disposition"], disposition)
        self.assertIsNone(report["sourceAdvanced"])
        self.assertIs(report["continuityEstablished"], False)
        self.assertNotIn("replay", report)
        self.assertNotIn("accepted", report)
        for field in ["requestBytesSha256", "requestFingerprint", "keyHash", "identitySha256",
                      "namespaceDigest", "observedEvidenceDigest", "queryCodeSha256", "currentCodeDigest"]:
            self.assertRegex(report[field], r"\A[0-9a-f]{64}\Z")
        raw = projection._raw(report)
        self.assertLessEqual(len(raw), authority.MAX_STDOUT_BYTES)
        request = json.loads(self.payload)
        for private in [str(self.parent), self.repository, self.principal,
                        request["idempotencyKey"], request["patch"]["summary"]]:
            self.assertNotIn(private.encode(), raw)

    def test_matching_history_preserves_sources_store_old_code_and_tools(self):
        roots = [self.store, self.fixture, self.projection]
        before = [self.snapshot(root) for root in roots]
        code_root = Path(__file__).resolve().parents[1]
        old = {name: hashlib.sha256((code_root / name).read_bytes()).hexdigest()
               for name in self.OLD_FILES}
        paths = projection._tool_paths()
        with self.read_only():
            report = self.call()
        self.assert_report(report)
        self.assertEqual(report["stagedBaseCount"], 1)
        self.assertEqual(report["completedNoChangeCount"], 2)
        self.assertEqual(report["presentDerivedStateCount"], 2)
        self.assertEqual(before, [self.snapshot(root) for root in roots])
        self.assertEqual(old, {name: hashlib.sha256((code_root / name).read_bytes()).hexdigest()
                               for name in self.OLD_FILES})
        self.assertEqual(paths, projection._tool_paths())
        self.assertNotIn("scripts/admin_projection_request_query.py", paths)

    def test_absent_key_does_not_check_patch_or_accept_or_repair(self):
        request = json.loads(self.payload)
        request["idempotencyKey"] = str(uuid.uuid4())
        request["patch"]["summary"] = "Different unaccepted patch"
        before = self.snapshot(self.store)
        with self.read_only():
            report = self.call(projection._raw(request))
        self.assert_report(report, "key_absent_current_store")
        self.assertIsNone(report["recordedEvidenceDigest"])
        self.assertEqual(before, self.snapshot(self.store))
        self.assertIn("key_absence_not_proof_of_never_accepted", report["limits"])

    def test_same_key_conflicts_for_target_patch_and_every_expected_evidence(self):
        changes = [("sourceId", "2026-11-29_other-target"),
                   ("expectedSourceRevision", "f" * 40),
                   ("expectedReleaseRevision", "f" * 40),
                   ("patch.summary", "different patch")]
        changes += [("expectedInputs." + key, "f" * 64) for key in admin_requests.INPUT_KEYS]
        changes += [("expectedReleaseEvidence." + key, "f" * 64) for key in admin_requests.RELEASE_KEYS]
        for field, value in changes:
            with self.subTest(field=field):
                request = json.loads(self.payload)
                owner = request
                parts = field.split(".")
                for part in parts[:-1]:
                    owner = owner[part]
                owner[parts[-1]] = value
                self.reject("idempotency_conflict", function=lambda: self.call(projection._raw(request)))

    def test_matching_fingerprint_alone_cannot_replace_explicit_historical_comparison(self):
        fingerprint = admin_requests.request_fingerprint(json.loads(self.payload))
        for field in ["sourceId", "expectedSourceRevision", "expectedReleaseRevision",
                      "expectedInputs", "expectedReleaseEvidence", "patch"]:
            with self.subTest(field=field):
                request = json.loads(self.payload)
                if field == "sourceId":
                    request[field] = "2026-11-29_other-target"
                elif field in {"expectedSourceRevision", "expectedReleaseRevision"}:
                    request[field] = "f" * 40
                elif field == "patch":
                    request[field]["summary"] += " different"
                else:
                    request[field][next(iter(request[field]))] = "f" * 64
                with patch.object(admin_requests, "request_fingerprint", return_value=fingerprint):
                    self.reject("store_inconsistent", function=lambda: self.call(projection._raw(request)))

    def test_request_is_parsed_once_and_raw_digest_is_distinct_from_fingerprint(self):
        native = admin_requests.parse_request
        with patch.object(admin_requests, "parse_request", wraps=native) as parse:
            first = self.call()
        self.assertEqual(parse.call_args_list[0].args, (self.payload,))
        self.assertEqual(parse.call_count, 1)
        second = self.call(b" \n" + self.payload)
        self.assertEqual(first["requestFingerprint"], second["requestFingerprint"])
        self.assertNotEqual(first["requestBytesSha256"], second["requestBytesSha256"])
        self.assertNotEqual(first["observedEvidenceDigest"], second["observedEvidenceDigest"])

    def test_exact_bytes_only_and_existing_strict_parser_boundaries(self):
        class Hostile(bytes):
            def decode(self, *args, **kwargs):
                raise AssertionError("bytes subclass callback")
            def __len__(self):
                raise AssertionError("bytes subclass callback")
        for payload in [Hostile(self.payload), bytearray(self.payload), {}, str(self.payload), None]:
            with self.subTest(type=type(payload).__name__):
                self.reject("invalid_request", function=lambda: query.query_recorded_request(
                    self.store, self.repository, self.principal, payload))
        for payload in [b"{}", self.payload.replace(b'"schemaVersion":1', b'"schemaVersion":true'),
                        self.payload.replace(b'"schemaVersion":1', b'"schemaVersion":1,"schemaVersion":1'),
                        self.payload.replace(b'"schemaVersion":1', b'"schemaVersion":NaN')]:
            self.reject("invalid_request", function=lambda: self.call(payload))
        for forbidden in ["source", "baseline", "projection_hint", "observer_report", "callback", "token"]:
            with self.assertRaises(TypeError):
                query.query_recorded_request(self.store, self.repository, self.principal,
                                             self.payload, **{forbidden: object()})
        exact = self.payload + b" " * (admin_requests.MAX_REQUEST_BYTES - len(self.payload))
        self.assert_report(self.call(exact))
        self.reject("request_limit", function=lambda: self.call(exact + b" "))

    def test_request_bytes_are_charged_before_parse_and_code_read(self):
        with patch.object(authority, "MAX_READ_BYTES", len(self.payload) - 1), \
                patch.object(admin_requests, "parse_request", side_effect=AssertionError("must not parse")), \
                patch.object(query, "_current_codes", side_effect=AssertionError("must not open code")):
            self.reject("job_limit")

    def test_request_helper_code_is_guarded_before_the_first_parse(self):
        fake = Path(self.working.name) / "requests.py"
        fake.write_bytes(b"# disposable request helper\n")
        paths = {**query._code_paths(), "requests": fake}
        native = admin_requests.parse_request
        def parse(payload):
            fake.write_bytes(fake.read_bytes() + b"# changed during first parse\n")
            return native(payload)
        with patch.object(query, "_code_paths", return_value=paths), \
                patch.object(admin_requests, "parse_request", side_effect=parse):
            self.reject("observation_changed")

    def test_missing_state_is_observed_without_rebuilding_and_is_digest_bound(self):
        first = self.call()
        path = self.store / "states" / (self.key + ".json")
        path.unlink()
        before = self.snapshot(self.store)
        with self.read_only():
            report = self.call()
        self.assert_report(report)
        self.assertEqual(report["missingDerivedStateCount"], 1)
        self.assertEqual(report["presentDerivedStateCount"], 1)
        self.assertNotEqual(first["observedEvidenceDigest"], report["observedEvidenceDigest"])
        self.assertEqual(before, self.snapshot(self.store))
        self.assertFalse(path.exists())

    def test_historical_match_does_not_depend_on_live_source_or_current_validator(self):
        moved = self.source.with_name("offline-source")
        self.source.rename(moved)
        try:
            with self.read_only():
                self.assert_report(self.call())
        finally:
            moved.rename(self.source)

    def test_unrelated_partial_history_is_not_key_absence_or_replay(self):
        (self.store / "tombstones" / (self.other_key + ".json")).unlink()
        request = json.loads(self.payload); request["idempotencyKey"] = str(uuid.uuid4())
        self.reject("outcome_unknown", function=lambda: self.call(projection._raw(request)))
        self.reject("outcome_unknown")

    def test_missing_store_lock_wrong_namespace_and_p_ref_are_not_repaired(self):
        missing = Path(self.working.name) / "missing"
        self.reject({"outcome_unknown", "store_inconsistent"}, function=lambda:
            query.query_recorded_request(missing, self.repository, self.principal, self.payload))
        self.assertFalse(missing.exists())
        self.reject("store_inconsistent", function=lambda:
            query.query_recorded_request(self.store, str(uuid.uuid4()), self.principal, self.payload))
        operation = self.store / "git/refs/adopt/operations" / ("f" * 64)
        operation.write_bytes(b"f" * 40 + b"\n"); operation.chmod(0o600)
        self.reject("store_inconsistent")
        operation.unlink()
        (self.store / "lock").unlink()
        self.reject("store_inconsistent")
        self.assertFalse((self.store / "lock").exists())

    def test_related_and_unrelated_controls_objects_and_members_change_after_match(self):
        original = self.store
        for kind in ["related", "unrelated", "base", "object", "member"]:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(dir=self.parent) as temporary:
                self.store = Path(temporary) / "store"; shutil.copytree(original, self.store)
                fired = []
                def change(stage):
                    if stage != "after_request_match" or fired:
                        return
                    fired.append(stage)
                    if kind in {"related", "unrelated"}:
                        key = self.key if kind == "related" else self.other_key
                        path = self.store / "tombstones" / (key + ".json")
                    elif kind == "base":
                        path = self.store / "bases" / self.digest / "mapping.json"
                    elif kind == "object":
                        path = next((self.store / "git/objects").glob("*/*"))
                    else:
                        path = self.store / "states" / ("f" * 64 + ".json")
                        path.write_bytes(b""); path.chmod(0o600)
                    path.write_bytes(path.read_bytes() + b" ")
                with patch.object(query, "_checkpoint", side_effect=change):
                    self.reject({"observation_changed", "store_inconsistent"}, preserve=False)
                self.assertEqual(fired, ["after_request_match"])
                self.store = original

    def test_each_current_code_is_same_fd_budgeted_and_late_changes_are_refused(self):
        paths = query._code_paths()
        self.assertEqual(set(paths), {"query", "inspector", "requests", "jobs", "projection", "intake"})
        self.assertTrue(all(path.stat().st_size <= authority.CONTROL_BYTES for path in paths.values()))
        for label in paths:
            with self.subTest(label=label):
                fake = Path(self.working.name) / (label + ".py")
                fake.write_bytes(b"# disposable code observation\n")
                code_paths = {**paths, label: fake}
                calls = []; native = query._read_code
                def read(fd, path, name, budget):
                    calls.append((name, fd))
                    return native(fd, path, name, budget)
                with patch.object(query, "_code_paths", return_value=code_paths), \
                        patch.object(query, "_read_code", side_effect=read):
                    self.assert_report(self.call())
                self.assertEqual([fd for name, fd in calls if name == label],
                                 [next(fd for name, fd in calls if name == label)] * 2)
                def change(stage):
                    if stage == "after_request_match":
                        fake.write_bytes(fake.read_bytes() + b"# changed\n")
                with patch.object(query, "_code_paths", return_value=code_paths), \
                        patch.object(query, "_checkpoint", side_effect=change):
                    self.reject("observation_changed")

    def test_actual_consumed_bytes_include_fixed_request_all_code_and_final_reads(self):
        consumed = 0; native = os.read
        def read(fd, maximum):
            nonlocal consumed
            raw = native(fd, maximum); consumed += len(raw); return raw
        with patch.object(os, "read", side_effect=read):
            first = self.call()
        required = first["observedReadBytes"]
        self.assertEqual(required, consumed + len(self.payload))
        with patch.object(authority, "MAX_READ_BYTES", required):
            self.assertEqual(self.call()["observedReadBytes"], required)
        with patch.object(authority, "MAX_READ_BYTES", required - 1):
            self.reject("job_limit")

    def test_exact_store_control_evidence_and_key_caps_and_one_less(self):
        paths = list(self.store.rglob("*"))
        store_bytes = sum(path.stat().st_size for path in paths if path.is_file())
        evidence = sum((self.store / "bases" / self.digest / (name + ".json")).stat().st_size
                       for name in ["identity", "intent", "mapping", "success"])
        control = max(path.stat().st_size for path in query._code_paths().values())
        cases = [("MAX_STORE_BYTES", store_bytes, "store_limit"),
                 ("MAX_STORE_FILES", len(paths), "store_limit"),
                 ("CONTROL_BYTES", control, "control_limit"),
                 ("EVIDENCE_BYTES", evidence, "base_evidence_limit"),
                 ("MAX_KEYS", 2, "key_limit")]
        for name, exact, reason in cases:
            with self.subTest(cap=name), patch.object(authority, name, exact):
                self.assert_report(self.call())
            with self.subTest(cap=name, one_less=True), patch.object(authority, name, exact - 1):
                self.reject(reason)

    def test_deadline_equal_then_nextafter_and_late_lock_exit(self):
        native = authority._Budget
        def budget():
            value = native(); value.deadline = 100.0; return value
        with patch.object(authority, "_Budget", side_effect=budget), \
                patch.object(authority.time, "monotonic", return_value=100.0):
            self.assert_report(self.call())
        with patch.object(authority, "_Budget", side_effect=budget), \
                patch.object(authority.time, "monotonic", return_value=math.nextafter(100.0, math.inf)):
            self.reject("job_timeout")
        now = [100.0]
        def advance(stage):
            if stage == "after_lock_exit":
                now[0] = math.nextafter(100.0, math.inf)
        with patch.object(authority, "_Budget", side_effect=budget), \
                patch.object(authority.time, "monotonic", side_effect=lambda: now[0]), \
                patch.object(query, "_checkpoint", side_effect=advance):
            self.reject("job_timeout")

    def test_normal_lock_context_exit_required_and_native_error_is_nonsecret(self):
        native = projection._locked
        @contextmanager
        def fail_exit(store):
            with native(store):
                yield
            raise OSError("private context exit " + str(self.parent))
        with patch.object(projection, "_locked", side_effect=fail_exit):
            self.reject("outcome_unknown")
        with patch.object(query, "_checkpoint", side_effect=lambda stage:
                          (_ for _ in ()).throw(OSError("private detail " + self.principal))
                          if stage == "after_request_match" else None):
            self.reject("outcome_unknown")

    def test_internal_output_cap_and_encode_failure_never_return_success(self):
        report = self.call(); size = len(projection._raw(report))
        with patch.object(authority, "MAX_STDOUT_BYTES", size):
            self.assert_report(self.call())
        with patch.object(authority, "MAX_STDOUT_BYTES", size - 1):
            self.reject("stdout_limit")
        native = query._raw
        def fail_report(value):
            if isinstance(value, dict) and value.get("status") == "recorded_request_observed_local":
                raise OSError("private serialization detail")
            return native(value)
        with patch.object(query, "_raw", side_effect=fail_report):
            self.reject("outcome_unknown")
        self.assertEqual(query.query_recorded_request.__code__.co_argcount, 4)
        self.assertEqual(set(query._code_paths()), {"query", "inspector", "requests",
                                                  "jobs", "projection", "intake"})

    def test_actual_flock_blocking_child_termination_and_fresh_retry_preserve_store(self):
        before = self.snapshot(self.store)
        program = """import sys
from contextlib import contextmanager
from scripts.admin_projection_request_query import query_recorded_request
from scripts import admin_candidate_import as projection
native = projection._locked
@contextmanager
def locked(store):
    print('waiting', flush=True)
    with native(store):
        yield
projection._locked = locked
print('ready', flush=True)
payload = sys.stdin.buffer.read()
result = query_recorded_request(sys.argv[1], sys.argv[2], sys.argv[3], payload)
print(result['disposition'], flush=True)
"""
        with (self.store / "lock").open("rb") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            child = subprocess.Popen([sys.executable, "-c", program, str(self.store),
                self.repository, self.principal], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, cwd=Path(__file__).resolve().parents[1])
            try:
                self.assertEqual(child.stdout.readline(), b"ready\n")
                child.stdin.write(self.payload); child.stdin.close(); child.stdin = None
                self.assertEqual(child.stdout.readline(), b"waiting\n")
                self.assertEqual(select.select([child.stdout], [], [], .08)[0], [])
                child.terminate(); child.communicate(timeout=5)
                self.assertNotEqual(child.returncode, 0)
            finally:
                if child.poll() is None:
                    child.kill(); child.communicate(timeout=5)
                fcntl.flock(held, fcntl.LOCK_UN)
        self.assertEqual(before, self.snapshot(self.store))
        with self.read_only():
            self.assert_report(self.call())
        self.assertEqual(before, self.snapshot(self.store))


    def cli(self, payload=None, *, arguments=None, setup="", stdin=None, stdout=None):
        """Exercise the real process boundary with inherited regular input."""
        request = Path(self.working.name) / "cli-request.json"
        self._last_cli_payload = self.payload if payload is None else payload
        if stdin is None:
            request.write_bytes(self._last_cli_payload)
        command = [sys.executable, "-m", "scripts.admin_projection_request_query"]
        if setup:
            program = """import sys, os, stat, math, json
from pathlib import Path
from contextlib import contextmanager
from scripts import admin_projection_request_query as query
from scripts import admin_projection_authority as authority
from scripts import admin_requests
""" + textwrap.dedent(setup) + "\nraise SystemExit(query.main(sys.argv[1:]))\n"
            command = [sys.executable, "-c", program]
        command += arguments if arguments is not None else ["--store", str(self.store),
            "--repository-id", self.repository, "--principal", self.principal]
        with ExitStack() as stack:
            source = stdin if stdin is not None else stack.enter_context(request.open("rb"))
            return subprocess.run(command, stdin=source,
                stdout=subprocess.PIPE if stdout is None else stdout, stderr=subprocess.PIPE,
                cwd=Path(__file__).resolve().parents[1], timeout=15)

    def cli_report(self, result, disposition="matching_recorded_no_change"):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        report = json.loads(result.stdout)
        self.assertIs(report["ok"], True)
        self.assertEqual(report["status"], "recorded_request_diagnostic_local")
        self.assertIs(report["exitStatusRequired"], True)
        self.assertIsNone(report["sourceAdvanced"])
        self.assertIs(report["continuityEstablished"], False)
        self.assert_report(report["observation"], disposition)
        costs = report["accounting"]
        self.assertEqual(costs["initialRequestReadBytes"], len(self._last_cli_payload))
        self.assertEqual(costs["queryReturnCumulativeReadBytes"],
                         report["observation"]["observedReadBytes"])
        self.assertEqual(costs["outerReadBytes"], costs["queryReturnCumulativeReadBytes"]
                         + costs["finalTransportReadBytes"])
        self.assertGreater(costs["finalTransportReadBytes"], len(self.payload))
        self.assertLessEqual(len(result.stdout), authority.MAX_STDOUT_BYTES)
        for private in [str(self.parent), self.repository, self.principal,
                        json.loads(self.payload)["idempotencyKey"],
                        json.loads(self.payload)["patch"]["summary"]]:
            self.assertNotIn(private.encode(), result.stdout)
        return report

    def cli_refused(self, result, reason=None):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        if reason is not None:
            self.assertEqual(json.loads(result.stdout)["reason"], reason)
        if result.stdout:
            for private in [str(self.parent), self.repository, self.principal,
                            json.loads(self.payload)["idempotencyKey"]]:
                self.assertNotIn(private.encode(), result.stdout)

    def test_cli_real_pipe_matching_absence_conflict_and_missing_state_are_read_only(self):
        before = self.snapshot(self.store)
        first = self.cli_report(self.cli())
        self.assertEqual(before, self.snapshot(self.store))
        request = json.loads(self.payload)
        request["idempotencyKey"] = str(uuid.uuid4())
        request["patch"]["summary"] = "Unaccepted different text"
        self.cli_report(self.cli(projection._raw(request)), "key_absent_current_store")
        request = json.loads(self.payload); request["patch"]["summary"] += " changed"
        self.cli_refused(self.cli(projection._raw(request)), "idempotency_conflict")
        state = self.store / "states" / (self.key + ".json"); state.unlink()
        missing = self.snapshot(self.store)
        report = self.cli_report(self.cli())
        self.assertEqual(report["observation"]["missingDerivedStateCount"], 1)
        self.assertNotEqual(first["observation"]["observedEvidenceDigest"],
                            report["observation"]["observedEvidenceDigest"])
        self.assertEqual(missing, self.snapshot(self.store)); self.assertFalse(state.exists())

    def test_cli_rejects_unrelated_partial_history_and_normal_lock_exit_failure(self):
        path = self.store / "tombstones" / (self.other_key + ".json")
        original = path.read_bytes(); path.unlink()
        broken = self.snapshot(self.store)
        self.cli_refused(self.cli(), "outcome_unknown")
        self.assertEqual(broken, self.snapshot(self.store))
        path.write_bytes(original); path.chmod(0o600)
        self.cli_refused(self.cli(setup="""
            native = query.projection._locked
            @contextmanager
            def locked(store):
                with native(store):
                    yield
                raise OSError('private lock exit')
            query.projection._locked = locked
        """), "outcome_unknown")

    def test_cli_exact_options_no_duplicate_abbreviation_help_or_extra_paths(self):
        valid = ["--store", str(self.store), "--repository-id", self.repository,
                 "--principal", self.principal]
        for arguments in [[], ["--help"], valid + ["--principal", "other"],
                          ["--sto", str(self.store), *valid[2:]],
                          valid + ["--request", str(self.request_path)],
                          ["--store", "--principal", self.principal, *valid[2:]],
                          ["--store=" + str(self.store), "--store=other", "--principal=x"]]:
            with self.subTest(arguments=arguments):
                self.cli_refused(self.cli(arguments=arguments), "invalid_arguments")
        equals = ["--store=" + str(self.store), "--repository-id=" + self.repository,
                  "--principal=" + self.principal]
        self.cli_report(self.cli(arguments=equals))

    def test_cli_pins_six_codes_before_arguments_and_parses_once_without_public_wrapper(self):
        self.cli_report(self.cli(setup="""
            labels, parses, budgets = [], [], []
            native_budget = authority._Budget
            def budget():
                budgets.append(1)
                if len(budgets) != 1: os._exit(78)
                return native_budget()
            authority._Budget = budget
            read_code, arguments, parse = query._read_code, query._arguments, admin_requests.parse_request
            def observed(fd, path, label, budget):
                value = read_code(fd, path, label, budget); labels.append(label); return value
            def checked_arguments(argv, budget):
                if labels != sorted(query._code_paths()):
                    raise OSError('initial code pins missing')
                return arguments(argv, budget)
            def parsed(payload):
                parses.append(payload)
                if len(parses) != 1:
                    raise OSError('request parsed twice')
                return parse(payload)
            def forbidden(*args, **kwargs):
                raise OSError('nested public wrapper/writer')
            query._read_code, query._arguments = observed, checked_arguments
            admin_requests.parse_request = parsed
            query.query_recorded_request = forbidden
            query.jobs.apply_no_change = forbidden
            query.jobs.stage_base = forbidden
        """))

    def test_cli_bounded_pread_preserves_inherited_offset_and_exact_request_size(self):
        request = Path(self.working.name) / "input-offset.json"
        request.write_bytes(self.payload)
        with request.open("rb") as source:
            self.cli_report(self.cli(stdin=source))
            self.assertEqual(source.tell(), 0)
            source.seek(1)
            self.cli_refused(self.cli(stdin=source), "invalid_request")
            self.assertEqual(source.tell(), 1)
        exact = self.payload + b" " * (admin_requests.MAX_REQUEST_BYTES - len(self.payload))
        result = self.cli(exact)
        self.assertEqual(result.returncode, 0); self.assertEqual(result.stderr, b"")
        report = json.loads(result.stdout)
        self.assertIs(report["ok"], True)
        self.assertEqual(report["accounting"]["initialRequestReadBytes"], len(exact))
        self.cli_refused(self.cli(exact + b" "), "request_limit")
        self.cli_refused(self.cli(b"{private invalid request}"), "invalid_request")

    def test_cli_nonregular_stdin_pipe_tty_socket_is_refused_without_blocking(self):
        read_fd, write_fd = os.pipe()
        try:
            os.write(write_fd, self.payload); os.close(write_fd); write_fd = None
            self.cli_refused(self.cli(stdin=read_fd), "invalid_request")
        finally:
            os.close(read_fd)
            if write_fd is not None: os.close(write_fd)
        master, slave = pty.openpty()
        try:
            self.cli_refused(self.cli(stdin=slave), "invalid_request")
        finally:
            os.close(master); os.close(slave)
        left, right = socket.socketpair()
        try:
            self.cli_refused(self.cli(stdin=left), "invalid_request")
        finally:
            left.close(); right.close()

    def test_cli_tty_stdout_success_and_borrowed_descriptors_stay_open(self):
        master, slave = pty.openpty()
        request = Path(self.working.name) / "tty-input.json"; request.write_bytes(self.payload)
        program = """import os, sys
from scripts import admin_projection_request_query as query
native = query._Output.close
def closed(self):
    native(self)
    os.fstat(0); os.fstat(1)
query._Output.close = closed
raise SystemExit(query.main(sys.argv[1:]))
"""
        child = None
        try:
            with request.open("rb") as source:
                child = subprocess.Popen([sys.executable, "-c", program, "--store", str(self.store),
                    "--repository-id", self.repository, "--principal", self.principal], stdin=source,
                    stdout=slave, stderr=subprocess.PIPE, cwd=Path(__file__).resolve().parents[1])
                chunks, deadline = [], time.monotonic() + 15
                # Drain while the child is writing: a PTY can fill before a
                # 16KiB envelope completes, unlike communicate() on a pipe.
                while child.poll() is None:
                    if time.monotonic() > deadline:
                        self.fail("diagnostic PTY child did not finish")
                    if select.select([master], [], [], .1)[0]:
                        chunks.append(os.read(master, 65536))
                while select.select([master], [], [], .1)[0]:
                    chunks.append(os.read(master, 65536))
                _, errors = child.communicate(timeout=5)
                self.assertEqual(source.tell(), 0)
            self.assertEqual(child.returncode, 0); self.assertEqual(errors, b"")
            value = json.loads(b"".join(chunks))
            self.assertIs(value["ok"], True)
            self.assertEqual(value["observation"]["disposition"], "matching_recorded_no_change")
        finally:
            if child is not None and child.poll() is None:
                child.kill(); child.communicate(timeout=5)
            os.close(master); os.close(slave)

    def test_cli_regular_stdout_rejects_before_request_or_code_and_preserves_canaries(self):
        request = Path(self.working.name) / "input-output.json"; request.write_bytes(self.payload)
        code = Path(self.working.name) / "code.py"; code.write_bytes(b"# preserved disposable code\n")
        for target in [request, self.store / "identity.json", self.store / "lock", code]:
            with self.subTest(target=target.name):
                before, source = target.read_bytes(), request.read_bytes()
                with request.open("rb") as stdin, target.open("r+b") as stdout:
                    result = self.cli(stdin=stdin, stdout=stdout, setup="""
                        def forbidden(*args, **kwargs):
                            os._exit(77)
                        query._current_codes = forbidden
                        query._Input = forbidden
                    """)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(stdin.tell(), 0); self.assertEqual(stdout.tell(), 0)
                self.assertEqual(target.read_bytes(), before); self.assertEqual(request.read_bytes(), source)
        left, right = socket.socketpair()
        try:
            result = self.cli(stdout=left)
            self.cli_refused(result)
            self.assertEqual(select.select([right], [], [], .1)[0], [])
        finally:
            left.close(); right.close()
        with open(os.devnull, "wb") as output:
            self.cli_refused(self.cli(stdout=output))

    def test_cli_input_changes_or_borrowed_fd_replacement_are_not_a_new_request(self):
        request = Path(self.working.name) / "cli-request.json"
        replacement = Path(self.working.name) / "replacement.json"; replacement.write_bytes(self.payload)
        for change in ["contents", "replace", "offset"]:
            with self.subTest(change=change):
                setup = """
                    done = []
                    def checkpoint(stage):
                        if stage != 'before_final_transport' or done: return
                        done.append(stage)
                        if CHANGE == 'contents':
                            path = Path(REQUEST)
                            path.write_bytes(path.read_bytes()+b' ')
                        elif CHANGE == 'replace':
                            fd = os.open(REPLACEMENT, os.O_RDONLY)
                            os.dup2(fd,0); os.close(fd)
                        else:
                            os.lseek(0,1,os.SEEK_SET)
                    query._checkpoint = checkpoint
                """.replace("CHANGE", repr(change)).replace("REQUEST", repr(str(request))).replace(
                    "REPLACEMENT", repr(str(replacement)))
                self.cli_refused(self.cli(setup=setup), "observation_changed")

    def test_cli_input_swapped_by_the_last_code_pass_cannot_return_success(self):
        replacement = Path(self.working.name) / "last-code-input.json"
        replacement.write_bytes(self.payload)
        setup = """
            native, calls = query._final_codes, []
            def final(codes, budget):
                value = native(codes, budget)
                calls.append(1)
                if len(calls) == 2:
                    fd = os.open(PATH, os.O_RDONLY)
                    os.dup2(fd,0); os.close(fd)
                return value
            query._final_codes = final
        """.replace("PATH", repr(str(replacement)))
        before = self.snapshot(self.store)
        self.cli_refused(self.cli(setup=setup), "observation_changed")
        self.assertEqual(before, self.snapshot(self.store))

    def test_cli_initial_input_identity_survives_the_code_pin_phase(self):
        replacement = Path(self.working.name) / "pin-phase-input.json"
        replacement.write_bytes(self.payload)
        setup = """
            native, changed = query._read_code, []
            def read(fd, path, label, budget):
                value = native(fd,path,label,budget)
                if not changed:
                    changed.append(1)
                    other = os.open(PATH,os.O_RDONLY)
                    os.dup2(other,0); os.close(other)
                return value
            def forbidden(payload): os._exit(77)
            query._read_code = read
            admin_requests.parse_request = forbidden
        """.replace("PATH", repr(str(replacement)))
        self.cli_refused(self.cli(setup=setup), "observation_changed")

    def test_cli_late_code_change_after_the_original_lock_is_not_success(self):
        fake = Path(self.working.name) / "held-query-copy.py"
        setup = """
            fake = Path(FAKE)
            fake.write_bytes(Path(query.__file__).read_bytes())
            paths = query._code_paths(); paths['query'] = fake
            query._code_paths = lambda: paths
            def checkpoint(stage):
                if stage == 'after_lock_exit':
                    fake.write_bytes(fake.read_bytes()+b'# late mutation\\n')
            query._checkpoint = checkpoint
        """.replace("FAKE", repr(str(fake)))
        before = self.snapshot(self.store)
        self.cli_refused(self.cli(setup=setup), "observation_changed")
        self.assertEqual(before, self.snapshot(self.store))

    def test_cli_closed_input_and_output_fd_have_no_native_stderr_or_fallback(self):
        self.cli_refused(self.cli(setup="""
            os.close(0)
            def forbidden(*args, **kwargs): os._exit(77)
            query._diagnostic = forbidden
            native = query._Output.close
            def closed(self):
                native(self)
                try: os.fstat(0)
                except OSError: return
                os._exit(78)
            query._Output.close = closed
        """), "outcome_unknown")
        result = self.cli(setup="os.close(1)")
        self.cli_refused(result); self.assertEqual(result.stdout, b"")

    def test_cli_owned_input_or_code_close_failure_prevents_success_output(self):
        for kind in ["input", "code"]:
            with self.subTest(kind=kind):
                setup = """
                    native, done = os.close, []
                    input_identity = (os.fstat(0).st_dev, os.fstat(0).st_ino)
                    code_identity = (os.stat(query.__file__).st_dev, os.stat(query.__file__).st_ino)
                    def close(fd):
                        info = os.fstat(fd)
                        identity = (info.st_dev, info.st_ino)
                        target = input_identity if KIND == 'input' else code_identity
                        native(fd)
                        if identity == target and fd not in (0,1,2) and not done:
                            done.append(fd)
                            raise OSError('private owned close failure')
                    os.close = close
                """.replace("KIND", repr(kind))
                self.cli_refused(self.cli(setup=setup), "outcome_unknown")

    def test_cli_short_zero_bad_and_epipe_output_has_no_second_write(self):
        for kind in ["short", "zero", "bool", "oversized", "epipe"]:
            with self.subTest(kind=kind):
                setup = """
                    native, calls = os.write, []
                    def write(fd, raw):
                        calls.append(fd)
                        if len(calls) != 1: os._exit(77)
                        if KIND == 'short': return native(fd, raw[:7])
                        if KIND == 'zero': return 0
                        if KIND == 'bool': return True
                        if KIND == 'oversized': return len(raw)+1
                        raise BrokenPipeError('private output detail')
                    os.write = write
                """.replace("KIND", repr(kind))
                result = self.cli(setup=setup)
                self.cli_refused(result)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(len(result.stdout), 7 if kind == "short" else 0)

    def test_cli_output_fd_replacement_is_refused_before_any_success_bytes(self):
        other = Path(self.working.name) / "output-canary"; other.write_bytes(b"preserved output\n")
        setup = """
            def checkpoint(stage):
                if stage == 'before_stdout_write':
                    fd = os.open(PATH, os.O_RDWR)
                    os.dup2(fd,1); os.close(fd)
            query._checkpoint = checkpoint
        """.replace("PATH", repr(str(other)))
        result = self.cli(setup=setup)
        self.cli_refused(result); self.assertEqual(result.stdout, b"")
        self.assertEqual(other.read_bytes(), b"preserved output\n")

    def test_cli_output_close_or_post_write_deadline_is_nonzero_even_with_complete_json(self):
        for kind in ["close", "deadline"]:
            with self.subTest(kind=kind):
                if kind == "close":
                    setup = """
                        native = os.close
                        def close(fd):
                            info = os.fstat(fd)
                            native(fd)
                            if fd not in (0,1,2) and stat.S_ISFIFO(info.st_mode):
                                raise OSError('private output close')
                        os.close = close
                    """
                else:
                    setup = """
                        now, native = [100.0], authority._Budget
                        authority.time.monotonic = lambda: now[0]
                        def budget():
                            value = native(); value.deadline = 100.0; return value
                        authority._Budget = budget
                        def checkpoint(stage):
                            if stage == 'after_stdout_write': now[0] = math.nextafter(100.0, math.inf)
                        query._checkpoint = checkpoint
                    """
                result = self.cli(setup=setup)
                self.cli_refused(result)
                self.assertIs(json.loads(result.stdout)["ok"], True)
                self.assertIs(json.loads(result.stdout)["exitStatusRequired"], True)

    def test_cli_actual_read_budget_and_output_cap_equal_boundary_and_one_less(self):
        first = self.cli_report(self.cli(setup="""
            consumed, envelope = [0], []
            read, pread, raw = os.read, os.pread, query._raw
            def counted_read(fd, maximum):
                value = read(fd, maximum); consumed[0] += len(value); return value
            def counted_pread(fd, maximum, offset):
                value = pread(fd, maximum, offset); consumed[0] += len(value); return value
            def encoded(value):
                if isinstance(value,dict) and value.get('status') == 'recorded_request_diagnostic_local' and value.get('ok'):
                    if value['accounting']['outerReadBytes'] != consumed[0]:
                        raise AssertionError('actual reads differ from outer counter')
                return raw(value)
            os.read, os.pread, query._raw = counted_read, counted_pread, encoded
        """))
        required = first["accounting"]["outerReadBytes"]
        self.cli_report(self.cli(setup="authority.MAX_READ_BYTES = " + str(required)))
        self.cli_refused(self.cli(setup="authority.MAX_READ_BYTES = " + str(required - 1)))
        baseline = self.cli(); self.cli_report(baseline)
        size = len(baseline.stdout)
        self.cli_report(self.cli(setup="authority.MAX_STDOUT_BYTES = " + str(size)))
        self.cli_refused(self.cli(setup="authority.MAX_STDOUT_BYTES = " + str(size - 1)), "stdout_limit")

    def test_cli_deadline_exact_and_just_after_are_one_outer_budget(self):
        for late in [False, True]:
            setup = """
                native = authority._Budget
                now = math.nextafter(100.0, math.inf) if LATE else 100.0
                authority.time.monotonic = lambda: now
                def budget():
                    value = native(); value.deadline = 100.0; return value
                authority._Budget = budget
            """.replace("LATE", repr(late))
            result = self.cli(setup=setup)
            if late: self.cli_refused(result)
            else: self.cli_report(result)


if __name__ == "__main__":
    unittest.main()
