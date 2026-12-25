"""Real artifact-admission witnesses for original and explicit local search.

This independent fixture uses the real producer, reader enrichment and whole
artifact/search validators. Wrappers observe actual calls and return the real
results unchanged; they never supply a mocked search-validation success.
It is a new tiny registered artifact, not a replay of phase1 or the C model.
Imports are portable from the repository working directory under unittest
discovery; source defaults derive from the imported scripts modules.
"""
from __future__ import annotations

from contextlib import contextmanager, redirect_stderr
import copy
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


from scripts import reader_engagement_publish as reader
from scripts import site_search as search
from scripts import site_search_local_profile as local
from scripts import site_search_lzma as legacy
from scripts import prepare_publication as prepare
from scripts import publish_public_site as publisher


REPO = Path(search.__file__).resolve().parents[1]


REVISION = "c" * 40
IDENTITY = "admission-one"
OLD_BIN = "assets/search-records-v7.bin"
LOCAL_BIN = "assets/search-records-v7-local.bin"


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class IndependentArtifactAdmissionTests(unittest.TestCase):
    def seed(self, site: Path):
        site.mkdir()
        reviews = [{
            "folder": IDENTITY,
            "href": "reviews/" + IDENTITY + "/index.html",
            "title": "한영 연결 검증",
            "summary": "공개 목록의 작은 독립 예제입니다.",
            "subtitle": "수신 경계",
            "category": "Quantum Computing",
            "tags": ["QML"],
            "date": "2026-12-25",
            "metric_path": "/reviews/" + IDENTITY + "/",
            "translations": [{"language": "en", "href": "reviews/" + IDENTITY + "/en/index.html"}],
        }]
        (site / "manifest.json").write_text(json.dumps(reviews, ensure_ascii=False), encoding="utf-8")
        (site / "archive-manifest.json").write_text(json.dumps({"documents": [], "external_resources": []}), encoding="utf-8")
        contents = {
            reviews[0]["href"]: '<html lang="ko"><head><title>한영 연결 검증</title></head><body><h1>공개된 한 호</h1><p>원문 내용은 그대로입니다.</p></body></html>',
            reviews[0]["translations"][0]["href"]: '<html lang="en"><head><title>Bilingual admission example</title><meta name="description" content="A small independent public example."></head><body><h1>One public issue</h1><p>The article content is retained.</p></body></html>',
            "index.html": '<html lang="ko"><head><title>목록</title></head><body>' + search.search_form() + search.search_script() + '</body></html>',
            "en/index.html": '<html lang="en"><head><title>Articles</title></head><body>' + search.search_form("../", language="en") + search.search_script("../") + '</body></html>',
        }
        for relative, text in contents.items():
            path = site / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    @contextmanager
    def removed(self, path: Path):
        raw = path.read_bytes()
        path.unlink()
        try:
            yield
        finally:
            path.write_bytes(raw)

    def assert_verified(self, result, site, expected_profile, expected_binary_paths):
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["profile"], expected_profile)
        self.assertIs(type(result["binary_paths"]), tuple)
        self.assertEqual(result["binary_paths"], expected_binary_paths)
        self.assertEqual(result["root_binding"], digest(str(site.resolve()).encode()))
        self.assertEqual(result["manifest_sha256"], digest((site / "assets/search-assets.json").read_bytes()))

    def test_10_real_default_and_S_whole_callers_then_five_early_refusals(self):
        self.assertNotIn(".bin", reader.PUBLIC_EXTENSIONS)
        trace = []
        original_bundle = search.validate_search_bundle
        original_native = legacy.lzma.LZMADecompressor

        def observed_bundle(*args, **kwargs):
            value = original_bundle(*args, **kwargs)
            trace.append(copy.deepcopy(value))
            return value

        metrics = {}
        with TemporaryDirectory(prefix="atrl-artifact-admission-") as temporary, \
                patch.object(search, "encode_binary_transport", wraps=search.encode_binary_transport) as encodes, \
                patch.object(search, "decode_binary_transport", wraps=search.decode_binary_transport) as binaries, \
                patch.object(search, "decode_gzip_transport", wraps=search.decode_gzip_transport) as gzip_restorations, \
                patch.object(legacy.lzma, "LZMADecompressor", wraps=original_native) as native, \
                patch.object(search, "validate_search_bundle", side_effect=observed_bundle) as bundles:
            site = Path(temporary) / "site"
            self.seed(site)
            whole_attempts = 0
            whole_successes = 0
            aliases_preserved = False
            try:
                # New tiny default producer, then the real whole artifact caller.
                default_manifest = search.build_search(site)
                self.assertEqual(default_manifest["runtime_profile"], search.DEFAULT_PROFILE)
                reader.enrich_site(site, revision=REVISION)
                whole_attempts += 1
                default_report = reader.validate_public_artifact(site)
                whole_successes += 1
                self.assertEqual(default_report["articles"], 1)
                self.assertEqual(bundles.call_count, 1)
                self.assert_verified(trace[-1], site, search.DEFAULT_PROFILE, (OLD_BIN,))
                self.assertEqual((encodes.call_count, binaries.call_count, native.call_count, gzip_restorations.call_count), (1, 1, 5, 1))
                original_catalog = (site / reader.CATALOG_NAME).read_bytes()
                original_updates = json.loads((site / reader.UPDATES_NAME).read_bytes())
                article_aliases = ("reviews/" + IDENTITY + "/index.html", "reviews/" + IDENTITY + "/en/index.html")
                original_article_bytes = {name: (site / name).read_bytes() for name in article_aliases}
                self.assertEqual(original_updates["articles"][0]["id"], IDENTITY)
                self.assertEqual(len(original_updates["articles"][0]["paths"]), 2)

                # Same new artifact registrations opt into S; original7 becomes
                # its pinned compatibility packet and only the local bin is current.
                S_manifest = search.build_search(site, profile=search.LOCAL_PROFILE)
                self.assertEqual(S_manifest["runtime_profile"], search.LOCAL_PROFILE)
                reader.enrich_site(site, revision=REVISION)
                whole_attempts += 1
                S_report = reader.validate_public_artifact(site)
                whole_successes += 1
                self.assertEqual(S_report["articles"], 1)
                self.assertEqual(bundles.call_count, 2)
                self.assert_verified(trace[-1], site, search.LOCAL_PROFILE, (OLD_BIN, LOCAL_BIN))
                self.assertEqual((encodes.call_count, binaries.call_count, native.call_count, gzip_restorations.call_count), (2, 3, 11, 2))
                self.assertEqual((site / reader.CATALOG_NAME).read_bytes(), original_catalog)
                self.assertEqual(json.loads((site / reader.UPDATES_NAME).read_bytes())["articles"], original_updates["articles"])
                self.assertEqual({name: (site / name).read_bytes() for name in article_aliases}, original_article_bytes)
                aliases_preserved = True
                prior_counts = (encodes.call_count, binaries.call_count, native.call_count, gzip_restorations.call_count)

                with self.subTest("verify_search=False cannot permit either binary"):
                    previous_bundles = bundles.call_count
                    whole_attempts += 1
                    with self.assertRaisesRegex(ValueError, "Unapproved public file type"):
                        reader.validate_public_artifact(site, verify_search=False)
                    self.assertEqual(bundles.call_count, previous_bundles)

                with self.subTest("unknown binary cannot be admitted by a valid S manifest"):
                    unknown = site / "assets/unrelated.bin"
                    unknown.write_bytes(b"independent fixture binary")
                    try:
                        whole_attempts += 1
                        with self.assertRaisesRegex(ValueError, "Search binary path allowlist differs"):
                            reader.validate_public_artifact(site)
                    finally:
                        unknown.unlink()

                with self.subTest("local bin alone is not a complete S binary inventory"):
                    with self.removed(site / OLD_BIN):
                        whole_attempts += 1
                        with self.assertRaisesRegex(ValueError, "Search binary path allowlist differs"):
                            reader.validate_public_artifact(site)

                with self.subTest("missing S Worker cannot expose verified metadata"):
                    with self.removed(site / "assets" / local.WORKER):
                        whole_attempts += 1
                        with self.assertRaisesRegex(ValueError, "invalid search output"):
                            reader.validate_public_artifact(site)

                with self.subTest("corrupt search manifest cannot expose verified metadata"):
                    manifest_path = site / "assets/search-assets.json"
                    original_manifest = manifest_path.read_bytes()
                    try:
                        manifest_path.write_bytes(b'{"version":7,"runtime_profile":')
                        whole_attempts += 1
                        with self.assertRaisesRegex(ValueError, "invalid search output"):
                            reader.validate_public_artifact(site)
                    finally:
                        manifest_path.write_bytes(original_manifest)

                self.assertEqual((encodes.call_count, binaries.call_count, native.call_count, gzip_restorations.call_count), prior_counts)
                self.assertEqual((whole_attempts, bundles.call_count, len(trace)), (7, 6, 6))
                self.assertEqual(len([row for row in trace if not row["errors"]]), 2)
                for result in trace[2:]:
                    self.assertTrue(result["errors"])
                    self.assertIsNone(result["profile"])
                    self.assertEqual(result["binary_paths"], ())
                    self.assertIsNone(result["root_binding"])
                    self.assertIsNone(result["manifest_sha256"])
            finally:
                metrics.update(
                    whole_artifact_attempts=whole_attempts,
                    successful_whole_artifacts=whole_successes,
                    successful_search_bundle_results=len([row for row in trace if not row["errors"]]),
                    registered_article_aliases_preserved=2 if aliases_preserved else 0,
                    actual_bundle_calls=bundles.call_count,
                    empty_metadata_bundle_refusals=len([row for row in trace if row["errors"]]),
                    encodes=encodes.call_count,
                    validator_binary_calls=binaries.call_count,
                    LZMADecompressor_attempts=native.call_count,
                    mandatory_frozen4_gzip_restorations=gzip_restorations.call_count,
                    legacy_suite_replays=0,
                    query_suite_replays=0,
                    profile_success_stub_calls=0,
                    normal_candidate_publication_or_deployment=0,
                )
                print("INDEPENDENT_ARTIFACT_ADMISSION_COUNTS " + json.dumps(metrics, sort_keys=True))

    def test_20_real_cli_choices_and_unknown_prepare_guard_without_a_full_rebuild(self):
        self.assertEqual(publisher.parse_args([]).search_profile, search.DEFAULT_PROFILE)
        self.assertEqual(publisher.parse_args(["--search-profile", search.LOCAL_PROFILE]).search_profile, search.LOCAL_PROFILE)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            publisher.parse_args(["--search-profile", "unknown-independent-profile"])
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(publisher.parse_args([]).search_profile, search.DEFAULT_PROFILE)
        original_native = legacy.lzma.LZMADecompressor
        with TemporaryDirectory(prefix="atrl-prepare-guard-") as temporary, \
                patch.object(search, "encode_binary_transport", wraps=search.encode_binary_transport) as encodes, \
                patch.object(search, "decode_binary_transport", wraps=search.decode_binary_transport) as binaries, \
                patch.object(legacy.lzma, "LZMADecompressor", wraps=original_native) as native:
            root = Path(temporary)
            source = root / "source"
            source.mkdir()
            sentinel = source / "sentinel.html"
            sentinel.write_bytes(b"Independent untouched source fixture")
            output = root / "not-created-parent" / "candidate"
            before = {path.relative_to(source).as_posix(): path.read_bytes() for path in source.rglob("*") if path.is_file()}
            # Fixture routing only. No publisher/search/validator success result
            # is replaced; the actual prepare function must reject first.
            with patch.object(publisher, "SITE_DIR", source), patch.object(publisher, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "Unknown search runtime profile"):
                    prepare.prepare_candidate(output, revision=REVISION, baseline_site=source,
                                              search_profile="unknown-independent-profile")
            after = {path.relative_to(source).as_posix(): path.read_bytes() for path in source.rglob("*") if path.is_file()}
            self.assertEqual(after, before)
            self.assertFalse(output.parent.exists())
            self.assertFalse((root / "archive").exists())
            self.assertEqual((encodes.call_count, binaries.call_count, native.call_count), (0, 0, 0))
            print("INDEPENDENT_PREPARE_EARLY_GUARD_COUNTS " + json.dumps({"publisher_cli_success_choices": 2, "unknown_cli_refusals": 1, "default_rechecked": True, "unknown_prepare_refusals": 1, "source_writes": 0, "output_parent_created": False, "encode_calls": encodes.call_count, "validator_binary_calls": binaries.call_count, "LZMADecompressor_attempts": native.call_count, "full_prepare_or_publisher_completed": False}, sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
