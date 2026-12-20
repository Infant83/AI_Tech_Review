"""One immutable Markdown span; independent Git binding is separate from pure bytes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import unittest
from unittest.mock import patch

from scripts import operations_markdown_history as history


ROOT = Path(__file__).resolve().parents[1]
PIN = "bc91164e14ccdd90fc0a9f3d8d70181b7da480aa"
PATH = "operations/decisions/DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1.md"
HISTORY = "operations/history/DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1-B1-through-2026-11-22.md"
MANIFEST = HISTORY.removesuffix(".md") + ".json"


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    result = subprocess.run(["/usr/bin/git", "-C", str(ROOT), "-c", "core.hooksPath=" + os.devnull, *args],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    if result.returncode:
        raise AssertionError("Immutable source object unavailable; no automatic fetch")
    return result.stdout


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class ByteProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = git("show", PIN + ":" + PATH)
        cls.b, cls.h, cls.m = history.plan_cut(cls.a, PIN)

    def reject(self, current=None, archived=None, manifest=None):
        with self.assertRaises(history.MarkdownHistoryError):
            history.reconstruct(self.b if current is None else current,
                                self.h if archived is None else archived,
                                self.m if manifest is None else manifest)

    def test_literal_span_outside_bytes_and_independent_inverse(self):
        self.assertEqual(git("rev-parse", PIN + ":" + PATH).decode().strip(),
                         "1d5e2e2f8dff6408f38d16ef1b7310aa427d2d93")
        self.assertEqual((len(self.a), sha(self.a)),
                         (158239, "80d7c1dd243cef97b3a512748ae7087e253167e1763485372c84521cfe2d18d1"))
        self.assertEqual(self.h, self.a[17403:33079])
        self.assertEqual((len(self.h), sha(self.h)),
                         (15676, "1fb2cc641b509276ded181b8ec06bd1c3848f160cf45db10a8127ed3bb507a54"))
        stub_length = json.loads(self.m)["snapshot"]["stub_bytes"]
        self.assertEqual(self.b[:17403], self.a[:17403])
        self.assertEqual(self.b[17403 + stub_length:], self.a[33079:])
        # This inverse uses the independent literal offsets, not reconstruct().
        self.assertEqual(self.b[:17403] + self.h + self.b[17403 + stub_length:], self.a)
        self.assertEqual(history.reconstruct(self.b, self.h, self.m), self.a)
        self.assertEqual(history.plan_cut(self.a, PIN), (self.b, self.h, self.m))

    def test_original_heading_order_and_same_depth_links(self):
        expected_headings = re.findall(rb"^## .+$", self.a[17403:33079], re.MULTILINE)
        self.assertEqual(re.findall(rb"^## .+$", self.h, re.MULTILINE), expected_headings)
        stub_length = json.loads(self.m)["snapshot"]["stub_bytes"]
        stub = self.b[17403:17403 + stub_length].decode()
        self.assertEqual(re.findall(r"^## .+$", stub, re.MULTILINE), [h.decode() for h in expected_headings])
        links = re.findall(r"\]\(([^)]+)\)", self.h.decode())
        self.assertEqual(links, ["../runs/20261121T100433Z-3a554559-0ba7-4df2-9c43-8ee657cbf5ca.md",
                                 "../runs/20261122T015838Z-3ba14e8e-9790-4e31-8554-905ccfcb168d.md"])
        self.assertTrue(all((ROOT / HISTORY).parent.joinpath(link).is_file() for link in links))
        target = "../history/" + HISTORY.rsplit("/", 1)[1] + "#"
        self.assertEqual(stub.count("[당시 원문](" + target), 8)
        original_anchors = [re.sub(r"[^\w\- ]", "", heading.decode()[3:].lower()).replace(" ", "-")
                            for heading in expected_headings]
        self.assertEqual(re.findall(re.escape(target) + r"([^)]+)\)", stub), original_anchors)
        self.assertTrue(self.b[17403 + stub_length:].startswith("## B2a · 실제 원본의 읽기 전용 인수 명세".encode()))

    def test_each_changed_raw_component_fails_without_overlay(self):
        manifest = json.loads(self.m)
        stub_length = manifest["snapshot"]["stub_bytes"]
        for index in (0, 17402, 17403, 17403 + stub_length - 1, len(self.b) - 1):
            changed = self.b[:index] + bytes([self.b[index] ^ 1]) + self.b[index + 1:]
            with self.subTest(component=index):
                self.reject(current=changed)
        self.reject(archived=b"!" + self.h[1:])
        self.reject(archived=self.h.replace(b"\n", b"\r\n"))
        self.reject(archived=self.h[:-1])

    def test_coherently_rehashed_archive_and_snapshot_do_not_replace_original_A(self):
        changed_h = b"!" + self.h[1:]
        manifest = json.loads(self.m)
        manifest["span"]["raw_sha256"] = manifest["history"]["raw_sha256"] = sha(changed_h)
        self.reject(archived=changed_h, manifest=encode(manifest))
        changed_b = b"!" + self.b[1:]
        manifest = json.loads(self.m)
        manifest["snapshot"]["raw_sha256"] = sha(changed_b)
        manifest["snapshot"]["prefix_sha256"] = sha(changed_b[:17403])
        self.reject(current=changed_b, manifest=encode(manifest))

    def test_manifest_schema_types_paths_hashes_and_offsets_are_exact(self):
        original = json.loads(self.m)
        mutations = [
            ("schema_version", True), ("profile", "general-history"), ("format", "unknown"),
            ("source.path", "operations/../private.md"), ("source.revision", "a" * 40),
            ("source.git_blob", "0" * 40), ("source.raw_bytes", True), ("source.raw_sha256", "0" * 64),
            ("span.start_inclusive", 17402), ("span.end_exclusive", 33080),
            ("span.raw_bytes", 15675), ("span.raw_sha256", "0" * 64),
            ("history.path", "/tmp/elsewhere.md"), ("history.raw_bytes", 15677),
            ("history.raw_sha256", "0" * 64), ("snapshot.path", HISTORY),
            ("snapshot.raw_bytes", True), ("snapshot.raw_sha256", "0" * 64),
            ("snapshot.stub_start", 17404), ("snapshot.stub_bytes", False),
            ("snapshot.stub_sha256", "0" * 64), ("snapshot.prefix_sha256", "0" * 64),
            ("snapshot.suffix_sha256", "0" * 64), ("snapshot.prefix_bytes", 17402),
            ("snapshot.suffix_bytes", 125159), ("headings", original["headings"][1:]),
            ("anchors", list(reversed(original["anchors"]))), ("run_links", []),
        ]
        for path, value in mutations:
            changed = copy.deepcopy(original)
            parent = changed
            keys = path.split(".")
            for key in keys[:-1]:
                parent = parent[key]
            parent[keys[-1]] = value
            with self.subTest(field=path):
                self.reject(manifest=encode(changed))
        for changed in ({**original, "unknown": False}, {k: v for k, v in original.items() if k != "source"}):
            self.reject(manifest=encode(changed))
        changed = copy.deepcopy(original); changed["source"]["unknown"] = False
        self.reject(manifest=encode(changed))

    def test_duplicate_nonfinite_deep_or_invalid_manifest_is_rejected(self):
        duplicate = self.m.replace(b'"schema_version": 1,', b'"schema_version": 1, "schema_version": 1,', 1)
        for raw in (duplicate, b'{"value":NaN}', b'{"value":Infinity}', b'{"value":-Infinity}',
                    b"[" * 2000 + b"]" * 2000, b"\xff", b"{", self.m + b"{}"):
            with self.subTest(sample=raw[:30]):
                self.reject(manifest=raw)

    def test_bounds_and_source_profile_do_not_accept_alternate_documents(self):
        for revision in ("HEAD", PIN[:12], "A" * 40, "a" * 40, True):
            with self.subTest(revision=revision), self.assertRaises(history.MarkdownHistoryError):
                history.plan_cut(self.a, revision)
        for raw in (self.a + b"\n", self.a[:-1], b"!" + self.a[1:], bytearray(self.a),
                    b"x" * (history.MAX_SOURCE_BYTES + 1)):
            with self.assertRaises(history.MarkdownHistoryError):
                history.plan_cut(raw, PIN)
        for key, value in (("current", b"x" * (history.MAX_CURRENT_BYTES + 1)),
                           ("archived", b"x" * (history.MAX_HISTORY_BYTES + 1)),
                           ("manifest", b"x" * (history.MAX_MANIFEST_BYTES + 1)),
                           ("current", bytearray(self.b)), ("archived", memoryview(self.h)),
                           ("manifest", json.loads(self.m))):
            with self.subTest(argument=key):
                self.reject(**{key: value})

    def test_later_current_contract_may_exist_but_cannot_be_used_as_old_B(self):
        later = self.b + "\n현재 계약의 후속 메모.\n".encode()
        self.reject(current=later)
        changed = json.loads(self.m)
        changed["snapshot"]["raw_bytes"] = len(later)
        changed["snapshot"]["raw_sha256"] = sha(later)
        self.reject(current=later, manifest=encode(changed))
        self.assertEqual(history.reconstruct(self.b, self.h, self.m), self.a)

    def test_pure_calls_do_not_open_write_spawn_fetch_or_connect(self):
        with patch("builtins.open", side_effect=AssertionError("file access")), \
             patch("pathlib.Path.read_bytes", side_effect=AssertionError("path read")), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("path write")), \
             patch("subprocess.Popen", side_effect=AssertionError("subprocess")), \
             patch("socket.socket", side_effect=AssertionError("network")):
            self.assertEqual(history.plan_cut(self.a, PIN), (self.b, self.h, self.m))
            self.assertEqual(history.reconstruct(self.b, self.h, self.m), self.a)


class RepositoryArchiveTests(unittest.TestCase):
    def test_bound_archive_and_stub_do_not_freeze_future_current_outside_bytes(self):
        original = git("show", PIN + ":" + PATH)
        frozen_b, archived, manifest = history.plan_cut(original, PIN)
        self.assertEqual((ROOT / HISTORY).read_bytes(), archived)
        self.assertEqual((ROOT / MANIFEST).read_bytes(), manifest)
        self.assertEqual(history.reconstruct(frozen_b, archived, manifest), original)
        stub_length = json.loads(manifest)["snapshot"]["stub_bytes"]
        stub = frozen_b[17403:17403 + stub_length]
        # Future current text outside the stub is allowed. This is intentionally
        # not an assertion that the repository's later current bytes equal B.
        current = (ROOT / PATH).read_bytes()
        self.assertEqual(current.count(stub), 1)


if __name__ == "__main__":
    unittest.main()
