from __future__ import annotations

import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.site_search import build_records, build_search, validate_search, search_form, search_results, search_script
from scripts.site_search_wire import decode_wire_v3
from scripts.site_search_gzip import decode_gzip_transport
from scripts.site_search_lzma import decode_lzma_transport
from scripts.site_search_binary import decode_binary_transport


class SiteSearchTests(unittest.TestCase):
    def test_vendored_engine_matches_versioned_provenance_and_license(self):
        assets = Path(__file__).resolve().parents[1] / "scripts/public_assets"
        provenance = json.loads((assets / "minisearch-provenance.json").read_text())
        for name, record in (("minisearch.js", provenance["output"]),
                             ("minisearch-LICENSE.txt", provenance["license"])):
            self.assertEqual(hashlib.sha256((assets / name).read_bytes()).hexdigest(), record["sha256"])
        self.assertFalse(provenance["minifier"]["compress"])
        self.assertFalse(provenance["minifier"]["mangle"])
        manifest = build_search(self.root)
        self.assertEqual(manifest["minisearch"], provenance["library"]["version"])
        self.assertEqual(manifest["files"]["minisearch.js"], provenance["output"]["sha256"])

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.reviews = [{"folder": "review", "title": "TabPFN OLED", "summary": "제조 데이터를 학습합니다.", "subtitle": "표 데이터", "category": "AI", "tags": ["OLED"], "date": "2026-11-01", "href": "reviews/review/index.html", "metric_path": "/reviews/review/", "translations": [{"language": "en", "href": "reviews/review/en/index.html"}]}]
        self.documents = [{"id": "lecture", "series": "lecture-notes", "date": "2026-10-20", "title": "양자 머신러닝", "title_en": "Quantum machine learning", "summary": "강의 요약", "tags": ["QML"], "href": "archive/lecture.pdf", "study_href": "lectures/qml/"}]
        for relative, text in {"reviews/review/index.html": "<h1>TabPFN OLED</h1>", "reviews/review/en/index.html": '<meta name="description" content="Learning materials."><h1>English TabPFN title</h1>', "lectures/qml/index.html": '<nav><h2>Ignore navigation</h2></nav><h2 id="gradient">Barren plateau</h2><script><h2>Private script text</h2></script>', "archive/lecture.pdf": "%PDF-1.4"}.items():
            p = self.root / relative
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        self.write_catalogs()

    def write_catalogs(self):
        (self.root / "manifest.json").write_text(json.dumps(self.reviews))
        (self.root / "archive-manifest.json").write_text(json.dumps({"documents": self.documents, "external_resources": []}))

    def current_records(self):
        raw = (self.root / "assets/search-records-v7.bin").read_bytes()
        return decode_wire_v3(json.loads(decode_binary_transport(raw)))

    def test_drb_translation_keeps_every_original_search_field_and_route(self):
        identity = "2026-12-17-daily-research-brief"
        parent = {"id": identity, "series": "daily-research", "date": "2026-12-17",
                  "title": "원래 연구", "title_en": "Original research", "summary": "원래 요약",
                  "summary_en": "Original summary", "language": "ko", "tags": ["DRB"],
                  "href": f"archive/files/{identity}.pdf",
                  "editorial_href": "briefings/research/2026-12-17/index.html",
                  "editorial_en_href": "briefings/research/2026-12-17/en/index.html"}
        for path in (parent["href"], parent["editorial_href"], parent["editorial_en_href"]):
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"public fixture")
        self.documents.append(parent)
        self.write_catalogs()
        before = build_records(self.root)
        child = {**parent, "id": identity + "-en", "language": "en",
                 "href": f"archive/files/{identity}-en.pdf", "translation_of": identity,
                 "translation_date": "2026-12-19", "title": "Translated asset title",
                 "summary": "Translated asset text", "tags": ["different-asset-tag"]}
        (self.root / child["href"]).write_bytes(b"English PDF fixture")
        self.documents.append(child)
        self.write_catalogs()
        self.assertEqual(build_records(self.root), before)
        record = next(row for row in before if row["id"] == identity)
        self.assertEqual(len(record), 13)
        self.assertEqual((record["scope"], record["date"], record["url"], record["url_en"]),
                         ("briefings", "2026-12-17", parent["editorial_href"], parent["editorial_en_href"]))
        child["series"] = "daily-quantum"
        self.write_catalogs()
        with self.assertRaises(ValueError):
            build_records(self.root)

    def test_dqb_translation_preserves_all_search_fields_beside_same_day_drb(self):
        day = "2024-05-17"
        parents = []
        for series, language, route in (("daily-quantum", "en", "briefings"),
                                         ("daily-research", "ko", "briefings/research")):
            identity = day + "-" + series + "-brief"
            parent = {"id": identity, "series": series, "date": day, "language": language,
                      "title": "Native " + series, "title_en": "Original English " + series,
                      "summary": "Original summary", "summary_en": "Original English summary",
                      "tags": [series], "href": f"archive/files/{identity}.pdf",
                      "editorial_href": f"{route}/{day}/index.html",
                      "editorial_en_href": f"{route}/{day}/en/index.html"}
            for path in (parent["href"], parent["editorial_href"], parent["editorial_en_href"]):
                target = self.root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(("public fixture " + path).encode())
            parents.append(parent)
        drb_child = {**parents[1], "id": parents[1]["id"] + "-en", "language": "en",
                     "translation_of": parents[1]["id"],
                     "href": parents[1]["href"].replace(".pdf", "-en.pdf")}
        (self.root / drb_child["href"]).write_bytes(b"DRB translated fixture")
        self.documents.extend([*parents, drb_child])
        self.write_catalogs()
        before = build_records(self.root)
        child = {**parents[0], "id": parents[0]["id"] + "-ko", "language": "ko",
                 "translation_of": parents[0]["id"], "translation_date": "2024-05-19",
                 "href": parents[0]["href"].replace(".pdf", "-ko.pdf"),
                 "title": "Different translated asset title", "summary": "Different asset text",
                 "tags": ["translation-only-tag"]}
        (self.root / child["href"]).write_bytes(b"DQB Korean translated fixture")
        self.documents.insert(0, child)
        self.write_catalogs()
        self.assertEqual(build_records(self.root), before)
        same_day = [row for row in before if row["date"] == day]
        self.assertEqual({row["id"] for row in same_day}, {parent["id"] for parent in parents})
        for row, parent in zip(sorted(same_day, key=lambda r: r["id"]),
                               sorted(parents, key=lambda r: r["id"])):
            self.assertEqual(len(row), 13)
            self.assertEqual((row["scope"], row["url"], row["url_en"]),
                             ("briefings", parent["editorial_href"], parent["editorial_en_href"]))
        child["series"] = "daily-quantum-exercise"
        self.write_catalogs()
        with self.assertRaises(ValueError):
            build_records(self.root)

    def test_bilingual_variants_are_one_record_and_only_public_study_headings_are_indexed(self):
        records = build_records(self.root)
        self.assertEqual(len(records), 2)
        review = next(item for item in records if item["id"] == "review")
        self.assertEqual(review["title_en"], "English TabPFN title")
        self.assertEqual(review["url_en"], "reviews/review/en/index.html")
        lecture = next(item for item in records if item["id"] == "lecture")
        self.assertEqual(lecture["headings"], "Barren plateau")

    def test_generated_assets_and_catalog_are_checked_against_current_sources(self):
        build_search(self.root)
        self.assertEqual(validate_search(self.root), [])
        self.documents[0]["summary"] = "Changed public summary"
        self.write_catalogs()
        self.assertIn("search records do not match public catalogs", validate_search(self.root))
        build_search(self.root)
        (self.root / "assets/site-search.js").write_text("tampered")
        self.assertTrue(any("site-search.js" in item for item in validate_search(self.root)))

    def test_current_v7_uses_printed_cache_keys_without_shipping_readable_companions(self):
        from scripts.site_search import SOURCE, LEGACY_SHA256, V2_SHA256, V3_SHA256, V4_SHA256, V5_SHA256, V6_SHA256, FROZEN_ASSETS
        (self.root / "index.html").write_text(search_form() + search_script())
        expected = build_records(self.root)
        manifest = build_search(self.root)
        markup = (self.root / "index.html").read_text()
        for name in ("site-search-core.js", "site-search-wire-v3.js", "site-search-v3.js", "site-search-v7.js", "site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js"):
            self.assertTrue((SOURCE / name.replace(".js", ".source.js")).is_file())
            printed = (SOURCE / name).read_bytes()
            self.assertEqual((self.root / "assets" / name).read_bytes(), printed)
            self.assertEqual(manifest["files"][name], hashlib.sha256(printed).hexdigest())
            self.assertNotIn(name.replace(".js", ".source.js"), manifest["files"])
        codec = hashlib.sha256((SOURCE / "site-search-binary-v7.js").read_bytes()).hexdigest()[:12]
        loader = manifest["files"]["site-search-v7.js"][:12]
        self.assertIn(f'data-search-codec-version="{codec}"', markup)
        self.assertIn('data-search-runtime-version="' + manifest["files"]["site-search-runtime-v7.js"][:12] + '"', markup)
        self.assertEqual((self.root / "assets/site-search-runtime-v7.js").read_bytes(),
                         (SOURCE / "site-search-runtime-v7.js").read_bytes())
        self.assertNotIn("site-search-binary-v7.js", manifest["files"])
        self.assertIn(f'site-search-v7.js?v={loader}', markup)
        self.assertIn('data-search-v3-codec-version="' + manifest["files"]["site-search-wire-v3.js"][:12] + '"', markup)
        self.assertIn('data-search-worker-version="' + manifest["files"]["site-search-lzma-worker-v5.js"][:12] + '"', markup)
        self.assertIn('data-search-wire-sha256="' + manifest["files"]["search-records-v7.bin"] + '"', markup)
        self.assertIn('data-search-byte-decoder-version="' + manifest["files"]["site-search-lzma-byte-v5.js"][:12] + '"', markup)
        self.assertFalse(list((self.root / "assets").glob("*.source.js")))
        current = self.current_records()
        self.assertEqual(current["records"], expected)
        for name, checksum in {**FROZEN_ASSETS, "search-records.json": LEGACY_SHA256, "search-records-v2.json": V2_SHA256, "search-records-v3.json": V3_SHA256, "search-records-v4.json": V4_SHA256, "search-records-v5.json": V5_SHA256, "search-records-v6.json": V6_SHA256}.items():
            self.assertEqual(hashlib.sha256((self.root / "assets" / name).read_bytes()).hexdigest(), checksum)
        for name in ("site-search-core.js", "minisearch.js"):
            self.assertEqual((self.root / "assets" / name).read_bytes(), (SOURCE / name).read_bytes())
        self.assertEqual(validate_search(self.root), [])

    def test_private_unregistered_html_is_not_discovered(self):
        (self.root / "private.html").write_text("PRIVATE_INTAKE")
        build_search(self.root)
        self.assertNotIn("PRIVATE_INTAKE", (self.root / "assets/search-records.json").read_text())
        current = self.current_records()
        self.assertNotIn("PRIVATE_INTAKE", json.dumps(current))

    def test_current_forms_select_v7_and_all_six_frozen_pins_are_not_current_coverage(self):
        (self.root / "index.html").write_text(search_form() + search_script())
        build_search(self.root)
        self.assertEqual(validate_search(self.root), [])
        legacy = (self.root / "assets/search-records.json").read_bytes()
        from scripts.site_search import LEGACY_SHA256, V2_SHA256, FROZEN_ASSETS
        frozen_v2 = (self.root / "assets/search-records-v2.json").read_bytes()
        frozen_v3 = (self.root / "assets/search-records-v3.json").read_bytes()
        frozen_v4 = (self.root / "assets/search-records-v4.json").read_bytes()
        frozen_v5 = (self.root / "assets/search-records-v5.json").read_bytes()
        frozen_v6 = (self.root / "assets/search-records-v6.json").read_bytes()
        self.assertEqual(hashlib.sha256(frozen_v2).hexdigest(), V2_SHA256)
        for name, checksum in FROZEN_ASSETS.items():
            self.assertEqual(hashlib.sha256((self.root / "assets" / name).read_bytes()).hexdigest(), checksum)
        self.assertEqual(hashlib.sha256(legacy).hexdigest(), LEGACY_SHA256)
        current = self.current_records()
        self.assertEqual(current["records"], build_records(self.root))
        markup = (self.root / "index.html").read_text()
        (self.root / "index.html").write_text(markup.replace(' data-search-format="7"', ''))
        self.assertTrue(any("form transport/version" in error for error in validate_search(self.root)))
        (self.root / "index.html").write_text(markup.replace(' data-search-format="7"', ' data-search-format="1" data-search-format="7"'))
        self.assertTrue(any("form transport/version" in error for error in validate_search(self.root)))
        (self.root / "index.html").write_text(markup)
        self.documents[0]["summary"] = "새 게시 metadata"
        self.write_catalogs()
        build_search(self.root)
        self.assertEqual((self.root / "assets/search-records.json").read_bytes(), legacy)
        self.assertEqual((self.root / "assets/search-records-v2.json").read_bytes(), frozen_v2)
        self.assertEqual((self.root / "assets/search-records-v3.json").read_bytes(), frozen_v3)
        self.assertEqual((self.root / "assets/search-records-v4.json").read_bytes(), frozen_v4)
        self.assertEqual((self.root / "assets/search-records-v5.json").read_bytes(), frozen_v5)
        self.assertEqual((self.root / "assets/search-records-v6.json").read_bytes(), frozen_v6)
        self.assertEqual(self.current_records()["records"], build_records(self.root))
        (self.root / "assets/search-records.json").write_bytes(legacy + b" ")
        # A coherent outer hash must still reach and fail the immutable inner pin.
        manifest_path = self.root / "assets/search-assets.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["files"]["search-records.json"] = hashlib.sha256(legacy + b" ").hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        self.assertTrue(any("legacy search snapshot" in error for error in validate_search(self.root)))

    def test_wire_raw_byte_limit_cannot_be_hidden_by_json_whitespace(self):
        build_search(self.root)
        wire = self.root / "assets/search-records-v7.bin"
        from scripts.site_search_wire import MAX_WIRE_BYTES
        wire.write_bytes(wire.read_bytes() + b" " * MAX_WIRE_BYTES)
        manifest = json.loads((self.root / "assets/search-assets.json").read_text())
        manifest["files"]["search-records-v7.bin"] = hashlib.sha256(wire.read_bytes()).hexdigest()
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("raw byte limit" in error for error in validate_search(self.root)))

    def test_current_form_cannot_use_cached_old_loader_or_wrong_v7_hash(self):
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        build_search(self.root)
        normal = page.read_text()
        for change in (normal.replace("site-search-v7.js", "site-search-v4.js"),
                       normal.replace("site-search-v7.js", "site-search.js"),
                       normal.replace("site-search-v7.js", "site-search-v3.js"),
                       normal.replace("site-search-v7.js?v=", "site-search-v7.js?v=wrong"),
                       normal.replace('src="assets/', 'src="https://outside.invalid/assets/'),
                       normal.replace('src="assets/', 'src="../assets/'),
                       normal.replace('src="assets/', 'src="other/assets/'),
                       normal + search_script(),
                       normal + '<script src="assets/site-search.js#old"></script>',
                       normal + '<script src="assets/%73ite-search.js"></script>',
                       normal.replace('src="assets/', 'src="https://outside.invalid/other.js" src="assets/')):
            page.write_text(change)
            self.assertTrue(any("loader transport/version" in error for error in validate_search(self.root)))
        page.write_text(normal)
        build_search(self.root)
        self.assertEqual(page.read_text(), normal)
        self.assertEqual(validate_search(self.root), [])

    def test_frozen_v2_snapshot_tampering_is_not_current_coverage(self):
        build_search(self.root)
        path = self.root / "assets/search-records-v2.json"
        path.write_bytes(path.read_bytes() + b" ")
        manifest_path = self.root / "assets/search-assets.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        self.assertTrue(any("v2 search snapshot" in error for error in validate_search(self.root)))

    def test_frozen_v3_cannot_be_replaced_even_with_coherent_manifest_hash(self):
        build_search(self.root)
        path = self.root / "assets/search-records-v3.json"
        path.write_bytes(path.read_bytes() + b" ")
        manifest_path = self.root / "assets/search-assets.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest))
        self.assertTrue(any("v3 search snapshot" in error for error in validate_search(self.root)))

    def test_frozen_v4_data_and_runtime_pins_reject_coherent_tampering(self):
        from scripts.site_search import V4_SHA256, V4_METADATA
        manifest = build_search(self.root)
        path = self.root / "assets/search-records-v4.json"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), V4_SHA256)
        self.assertEqual(manifest["frozen_v4"], V4_METADATA)
        self.assertEqual(len(decode_wire_v3(json.loads(decode_gzip_transport(path.read_bytes())))["records"]), 229)
        path.write_bytes(path.read_bytes() + b" ")
        manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("v4 search snapshot" in error for error in validate_search(self.root)))

    def test_frozen_v5_is_exact_244_record_snapshot_and_cannot_replace_current7(self):
        from scripts.site_search import V5_SHA256, V5_METADATA
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        manifest = build_search(self.root)
        frozen = self.root / "assets/search-records-v5.json"
        self.assertEqual(len(frozen.read_bytes()), 108404)
        self.assertEqual(hashlib.sha256(frozen.read_bytes()).hexdigest(), V5_SHA256)
        self.assertEqual(manifest["frozen_v5"], V5_METADATA)
        self.assertEqual(len(decode_wire_v3(json.loads(decode_lzma_transport(frozen.read_bytes())))["records"]), 244)
        current = self.root / "assets/search-records-v7.bin"
        # Coherent manifest and HTML cache stamps cannot turn a v5 snapshot
        # into a current v7 response or pardon a wrong runtime profile.
        old_current_sha = manifest["files"][current.name]
        current.write_bytes(frozen.read_bytes())
        manifest["files"][current.name] = V5_SHA256
        page.write_text(page.read_text().replace(old_current_sha, V5_SHA256).replace(old_current_sha[:12], V5_SHA256[:12]))
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("packet_magic" in error for error in validate_search(self.root)))
        manifest = build_search(self.root)
        frozen.write_bytes(frozen.read_bytes() + b" ")
        manifest["files"][frozen.name] = hashlib.sha256(frozen.read_bytes()).hexdigest()
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("v5 search snapshot" in error for error in validate_search(self.root)))

    def test_v7_bundle_and_profile_cannot_be_tampered_even_with_coherent_file_hash(self):
        from scripts.site_search import validate_search_bundle
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        manifest = build_search(self.root)
        bundle = self.root / "assets/site-search-runtime-v7.js"
        bundle.write_bytes(bundle.read_bytes() + b"\nwindow.UNAPPROVED = true;\n")
        manifest["files"][bundle.name] = hashlib.sha256(bundle.read_bytes()).hexdigest()
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        result = validate_search_bundle(self.root)
        self.assertTrue(any("asset differs from source" in error for error in result["errors"]))
        self.assertEqual(result["binary_paths"], ())
        self.assertIsNone(result["profile"])
        self.assertIsNone(result["root_binding"])
        self.assertIsNone(result["manifest_sha256"])
        manifest = build_search(self.root)
        manifest["runtime_profile"] = "standalone-v5"
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        result = validate_search_bundle(self.root)
        self.assertEqual(result["errors"], ["invalid search output: Unknown search runtime profile"])
        self.assertEqual(result["binary_paths"], ())
        self.assertIsNone(result["profile"])
        self.assertIsNone(result["root_binding"])
        self.assertIsNone(result["manifest_sha256"])

    def test_frozen6_exact_247_rows_runtime_and_packet7_cannot_be_replaced(self):
        from scripts.site_search import V6_METADATA, V6_SHA256, FROZEN_ASSETS
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        manifest = build_search(self.root)
        frozen = self.root / "assets/search-records-v6.json"
        self.assertEqual((len(frozen.read_bytes()), hashlib.sha256(frozen.read_bytes()).hexdigest()),
                         (109688, V6_SHA256))
        self.assertEqual(manifest["frozen_v6"], V6_METADATA)
        self.assertEqual(len(decode_wire_v3(json.loads(decode_lzma_transport(frozen.read_bytes(), version=6)))["records"]), 247)
        for name in ("site-search-v6.js", "site-search-runtime-v6.js"):
            self.assertEqual(hashlib.sha256((self.root / "assets" / name).read_bytes()).hexdigest(), FROZEN_ASSETS[name])
        current = self.root / "assets/search-records-v7.bin"
        old_sha = manifest["files"][current.name]
        current.write_bytes(frozen.read_bytes())
        manifest["files"][current.name] = V6_SHA256
        page.write_text(page.read_text().replace(old_sha, V6_SHA256).replace(old_sha[:12], V6_SHA256[:12]))
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("packet_magic" in error for error in validate_search(self.root)))
        manifest = build_search(self.root)
        frozen.write_bytes(frozen.read_bytes() + b" ")
        manifest["files"][frozen.name] = hashlib.sha256(frozen.read_bytes()).hexdigest()
        (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
        self.assertTrue(any("v6 search snapshot" in error for error in validate_search(self.root)))

    def test_guarded_lzma_provenance_license_and_output_pins(self):
        from scripts.site_search import SOURCE
        provenance = json.loads((SOURCE / "lzma-js-provenance.json").read_text())
        self.assertEqual(provenance["upstream"]["commit"], "8f98fe85a1ef78ab6e9d26ab85ce338f50095a23")
        self.assertEqual(provenance["upstream"]["source_sha256"], "5995a52fee48eb099976d754de8dda1d5d2b8f0400c2393faefacc4bbf7e6f7b")
        self.assertEqual(hashlib.sha256((SOURCE / "lzma-js-LICENSE.txt").read_bytes()).hexdigest(), provenance["license"]["sha256"])
        for output, expected in provenance["outputs"].items():
            self.assertEqual(hashlib.sha256((SOURCE / output).read_bytes()).hexdigest(), expected["sha256"])
        byte_decoder = (SOURCE / "site-search-lzma-byte-v5.js").read_text()
        self.assertIn("Permission is hereby granted", byte_decoder)
        self.assertIn("@license", byte_decoder)
        self.assertEqual(provenance["guards"]["dictionary_bytes"], 1048576)
        self.assertEqual(provenance["guards"]["raw_bytes"], 2097152)

    def test_indexed_stamp_keys_are_unique_and_exclusive_to_current_delivery(self):
        from scripts.site_search import INDEX_STAMP_KEYS, LOCAL_PROFILE
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        build_search(self.root, profile=LOCAL_PROFILE)
        legacy = page.read_text()
        for key in INDEX_STAMP_KEYS:
            self.assertNotIn(key + "=", legacy)
            page.write_text(legacy.replace("data-site-search", f'data-site-search {key}="unexpected"'))
            self.assertTrue(validate_search(self.root))
        page.write_text(legacy)
        build_search(self.root, profile=LOCAL_PROFILE, indexed=True)
        current = page.read_text()
        self.assertEqual(validate_search(self.root), [])
        for key in INDEX_STAMP_KEYS:
            self.assertEqual(current.count(key + "="), 1)
            for replacement in ("", f'{key}="duplicate" {key}'):
                page.write_text(current.replace(key + "=", replacement + "="))
                self.assertTrue(validate_search(self.root))
        page.write_text(current)
        # A rebuild from the indexed seed must preserve this contract.
        build_search(self.root, profile=LOCAL_PROFILE)
        self.assertEqual(page.read_text(), current)
        self.assertEqual(validate_search(self.root), [])

    def test_every_v7_helper_worker_full_digest_stamp_is_required_and_unique(self):
        from scripts.site_search import STAMP_KEYS
        page = self.root / "index.html"
        page.write_text(search_form() + search_script())
        build_search(self.root)
        normal = page.read_text()
        profile_keys = {"data-search-runtime-profile", "data-search-profile"}
        for key in STAMP_KEYS[1:]:
            if key in profile_keys:
                self.assertNotIn(key + '="', normal)
                continue
            self.assertIn(key + '="', normal)
            for altered in (normal.replace(key + '="', key + '="wrong', 1),
                            normal.replace(key + '="', key + '="duplicate" ' + key + '="', 1)):
                page.write_text(altered)
                self.assertTrue(any("form transport/version" in error for error in validate_search(self.root)))
        # Default forms omit S-only profile labels and reject either label even
        # when its value names the valid opt-in profile. S stamps are covered by
        # the separate local-profile tests rather than required on default HTML.
        for key in sorted(profile_keys):
            altered = normal.replace(' data-site-search ',
                ' data-site-search ' + key + '="main-four-binary-local-byte-v1" ', 1)
            self.assertNotEqual(altered, normal)
            page.write_text(altered)
            self.assertTrue(any("form transport/version" in error for error in validate_search(self.root)))
        page.write_text(normal)
        self.assertEqual(validate_search(self.root), [])

    def test_old_relative_loader_upgrade_preserves_other_markup(self):
        from scripts.site_search import FROZEN_ASSETS
        page = self.root / "archive/en/index.html"
        page.parent.mkdir(parents=True)
        old = '../../assets/site-search.js?v=' + FROZEN_ASSETS['site-search.js'][:12]
        untouched = '<a href="' + old + '">Original link</a><p>Unchanged text.</p>'
        page.write_text(untouched + search_form('../../', 'en') + '<script src="' + old + '" defer></script>')
        build_search(self.root)
        self.assertIn(untouched, page.read_text())
        self.assertIn(search_script('../../'), page.read_text())
        self.assertEqual(validate_search(self.root), [])

    def test_nonstandard_json_constant_cannot_hide_behind_a_duplicate_key(self):
        build_search(self.root)
        wire = self.root / "assets/search-records-v6.json"
        original = wire.read_bytes()
        for constant in (b"NaN", b"Infinity", b"-Infinity"):
            wire.write_bytes(original.replace(b'{"version":6,', b'{"version":' + constant + b',"version":6,', 1))
            manifest = json.loads((self.root / "assets/search-assets.json").read_text())
            manifest["files"]["search-records-v6.json"] = hashlib.sha256(wire.read_bytes()).hexdigest()
            (self.root / "assets/search-assets.json").write_text(json.dumps(manifest))
            self.assertTrue(any("Nonfinite" in error for error in validate_search(self.root)))

    def test_missing_link_and_duplicate_identity_fail(self):
        self.reviews.append(dict(self.reviews[0]))
        self.write_catalogs()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build_records(self.root)
        self.reviews.pop()
        self.reviews[0]["href"] = "../private.html"
        self.write_catalogs()
        with self.assertRaisesRegex(ValueError, "relative public"):
            build_records(self.root)

    def test_symlinked_search_heading_source_is_rejected(self):
        p = self.root / "lectures/qml/index.html"
        p.unlink()
        p.symlink_to(self.root / "reviews/review/index.html")
        with self.assertRaisesRegex(ValueError, "inside public"):
            build_records(self.root)

    def test_build_rejects_symlinked_asset_output_before_writing(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.root / "assets").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Symlinked search assets"):
            build_search(self.root)
        self.assertEqual(list(outside.iterdir()), [])

    def test_split_course_headings_are_preserved_under_one_publication(self):
        course = self.root / "lectures/qml"
        leaf = course / "lecture-09.html"
        leaf.write_text('<aside><h2>Course contents</h2></aside><h2 id="barren">Barren plateau and gradients</h2>')
        manifest = {"version": 1, "course_href": "lectures/qml/", "pages": [{"href": "lecture-09.html"}]}
        manifest_path = course / "chapter-manifest.json"
        manifest_path.write_text(json.dumps(manifest))
        (course / "index.html").write_text('<h1>Course contents</h1>')
        self.documents[0]["study_assets"] = {name: hashlib.sha256((course / name).read_bytes()).hexdigest() for name in ("lecture-09.html", "chapter-manifest.json")}
        self.write_catalogs()
        lecture = next(item for item in build_records(self.root) if item["id"] == "lecture")
        self.assertIn("Barren plateau and gradients", lecture["headings"])
        self.assertEqual(lecture["headings"].count("Course contents"), 1)
        self.assertEqual(lecture["url"], "lectures/qml/")
        leaf.write_text("unregistered changes")
        with self.assertRaisesRegex(ValueError, "Unregistered or changed"):
            build_records(self.root)

    def test_compact_control_has_named_scope_submit_and_no_section_button_row(self):
        markup = search_form("../", "ko", "lectures")
        self.assertIn('select name="scope"', markup)
        self.assertIn('value="lectures" selected', markup)
        self.assertIn('button type="submit"', markup)
        self.assertEqual(markup.count('<button'), 1)
        self.assertIn('data-site-search-results hidden', search_results())


if __name__ == "__main__":
    unittest.main()
