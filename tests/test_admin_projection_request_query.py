"""B2b2-Q: one fixed byte request, disposable local history, no writer calls."""
from contextlib import contextmanager, ExitStack
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import select
import shutil
import stat
import subprocess
import sys
import tempfile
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
        self.assertFalse(hasattr(query, "main"))
        self.assertFalse(hasattr(query, "_emit"))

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


if __name__ == "__main__":
    unittest.main()
