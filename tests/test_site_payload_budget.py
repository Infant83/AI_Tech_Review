import tempfile
import hashlib
import json
import gzip
from pathlib import Path
import unittest

from scripts.site_payload_budget import check_budget, page_payload


class PayloadBudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.site = Path(self.temp.name)
        (self.site / "assets").mkdir()
        (self.site / "index.html").write_text('<html><script src="assets/ui.js"></script></html>')
        (self.site / "assets/ui.js").write_text('document.title="Sample";')

    def test_small_ui_passes_without_eager_search_index(self):
        result = check_budget(self.site)
        self.assertTrue(result["ok"])
        self.assertEqual(result["active_search"]["cost_status"], "not_present")
        self.assertEqual(result["active_search"]["declared_formats"], [])
        self.assertEqual(result["active_search"]["gzip_by_format"], {})
        for key in ("gzip_bytes", "hard_headroom_bytes", "review_headroom_bytes"):
            self.assertIsNone(result["active_search"][key])

    def test_eager_search_runtime_and_preload_are_rejected(self):
        (self.site / "assets/minisearch.js").write_text("runtime")
        for markup in ['<script src="assets/minisearch.js"></script>', '<link rel="preload" href="assets/minisearch.js">']:
            (self.site / "index.html").write_text(markup)
            self.assertFalse(check_budget(self.site)["ok"])

    def test_external_resource_is_reported_not_counted_as_local_zero(self):
        (self.site / "index.html").write_text('<link rel="stylesheet" href="https://fonts.example/css">')
        report = page_payload(self.site, "index.html")
        self.assertEqual(report["external_resources"], ["https://fonts.example/css"])

    def test_missing_resource_does_not_pass_as_small(self):
        (self.site / "assets/ui.js").unlink()
        with self.assertRaises(ValueError): page_payload(self.site, "index.html")

    def test_widget_requires_all_lazy_assets(self):
        (self.site / "index.html").write_text('<form data-site-search></form>')
        report = check_budget(self.site)
        self.assertFalse(report["ok"])
        self.assertEqual(sum("requires missing" in failure for failure in report["failures"]), 3)
        self.assertEqual(report["active_search"]["declared_formats"], ["1"])
        self.assertEqual(report["active_search"]["cost_status"], "incomplete")
        self.assertIsNone(report["active_search"]["gzip_bytes"])
        for name in ("minisearch.js", "site-search-core.js", "search-records.json"):
            (self.site / "assets" / name).write_text("{}")
        complete = check_budget(self.site)
        self.assertTrue(complete["ok"])
        self.assertEqual(complete["active_search"]["cost_status"], "complete")
        self.assertEqual(complete["active_search"]["gzip_by_format"], {"v1": complete["lazy_search_gzip_by_format"]["v1"]})

    def test_deployed_payload_map_controls_initial_limit(self):
        report = check_budget(self.site, baseline_payload={"index.html": 0})
        self.assertEqual(report["pages"]["index.html"]["max_gzip_bytes"], 5_000)
        capped = check_budget(self.site, baseline_payload={"index.html": 99_000})
        self.assertEqual(capped["pages"]["index.html"]["max_gzip_bytes"], 100_000)
        for invalid in [{"other.html": 4}, {"index.html": -1}, {"index.html": True}, []]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check_budget(self.site, baseline_payload=invalid)

    def test_all_four_complete_search_paths_are_bounded_and_new_assets_stay_lazy(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES, compressed
        (self.site / "index.html").write_text('<form data-site-search data-search-format="5"></form>')
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_text(name * 10)
        import random
        frozen = self.site / "assets/search-records-v4.json"
        frozen.write_bytes(random.Random(40).randbytes(90_000))
        result = check_budget(self.site)
        self.assertTrue(result["ok"])
        for mode, names in SEARCH_CLOSURES.items():
            self.assertEqual(result["lazy_search_gzip_by_format"][mode], sum(compressed(self.site / "assets" / name) for name in names))
        self.assertEqual(result["lazy_search_gzip_bytes"], max(result["lazy_search_gzip_by_format"].values()))
        self.assertEqual(result["lazy_search_gzip_bytes"], result["lazy_search_gzip_by_format"]["v4"])
        active = result["active_search"]
        self.assertEqual(active["declared_formats"], ["5"])
        self.assertEqual(active["cost_status"], "complete")
        self.assertEqual(active["gzip_by_format"], {"v5": result["lazy_search_gzip_by_format"]["v5"]})
        self.assertLess(active["gzip_bytes"], result["lazy_search_gzip_bytes"])
        self.assertEqual(active["hard_headroom_bytes"], 100_000 - active["gzip_bytes"])
        self.assertEqual(active["review_headroom_bytes"], 98_000 - active["gzip_bytes"])
        self.assertTrue(any("80KB" in warning for warning in result["warnings"]))
        # Review headroom is signed information, not an additional failure gate.
        current = self.site / "assets/search-records-v5.json"
        original_current = current.read_bytes()
        current.write_bytes(random.Random(50).randbytes(98_000))
        review = check_budget(self.site)
        self.assertTrue(review["ok"])
        self.assertEqual(review["active_search"]["cost_status"], "complete")
        self.assertLess(review["active_search"]["review_headroom_bytes"], 0)
        self.assertGreater(review["active_search"]["hard_headroom_bytes"], 0)
        current.write_bytes(original_current)
        # Two declared paths use their maximum, excluding the larger frozen v4.
        (self.site / "en").mkdir()
        second = self.site / "en/index.html"
        second.write_text('<form data-site-search data-search-format="3"></form>')
        mixed = check_budget(self.site)
        self.assertEqual(mixed["active_search"]["declared_formats"], ["3", "5"])
        self.assertEqual(set(mixed["active_search"]["gzip_by_format"]), {"v3", "v5"})
        self.assertEqual(mixed["active_search"]["gzip_bytes"], max(mixed["active_search"]["gzip_by_format"].values()))
        self.assertEqual(mixed["lazy_search_gzip_by_format"], result["lazy_search_gzip_by_format"])
        second.unlink()
        # A complete active cost does not pardon an oversized inactive closure.
        frozen.write_bytes(random.Random(40).randbytes(100_100))
        oversized = check_budget(self.site)
        self.assertFalse(oversized["ok"])
        self.assertTrue(any("Lazy metadata" in failure for failure in oversized["failures"]))
        self.assertEqual(oversized["active_search"], active)
        frozen.write_bytes(random.Random(40).randbytes(90_000))
        # An added decoder is counted, not hidden behind the new data format.
        (self.site / "assets/site-search-wire.js").write_bytes(random.Random(28).randbytes(100100))
        self.assertFalse(check_budget(self.site)["ok"])
        (self.site / "assets/site-search-wire.js").write_text("decoder")
        (self.site / "index.html").write_text('<form data-site-search data-search-format="2"></form><script src="assets/site-search-wire.js"></script>')
        self.assertTrue(any("before interaction" in x for x in check_budget(self.site)["failures"]))
        (self.site / "assets/search-records-v2.json").unlink()
        self.assertTrue(any("requires missing" in x for x in check_budget(self.site)["failures"]))

    def test_v3_codec_and_data_count_and_unknown_format_does_not_downgrade(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES
        import random
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_text(name)
        (self.site / "index.html").write_text('<form data-site-search data-search-format="3"></form>')
        self.assertTrue(check_budget(self.site)["ok"])
        for name in ("site-search-wire-v3.js", "search-records-v3.json"):
            path = self.site / "assets" / name
            original = path.read_bytes()
            path.write_bytes(random.Random(3).randbytes(100_100))
            self.assertFalse(check_budget(self.site)["ok"])
            path.write_bytes(original)
            (self.site / "index.html").write_text('<form data-site-search data-search-format="3"></form><script src="assets/' + name + '"></script>')
            self.assertTrue(any("before interaction" in error for error in check_budget(self.site)["failures"]))
        # Invalid declarations cannot disappear into a valid second widget.
        for declaration, marker in [('data-search-format="8"', "8"),
                                    ('data-search-format', "bare"),
                                    ('data-search-format=""', ""),
                                    ('data-search-format="5" data-search-format="3"', "duplicate")]:
            with self.subTest(declaration=declaration):
                (self.site / "index.html").write_text('<form data-site-search ' + declaration + '></form><form data-site-search data-search-format="5"></form>')
                invalid = check_budget(self.site)
                self.assertFalse(invalid["ok"])
                self.assertTrue(any("Unknown search" in error for error in invalid["failures"]))
                self.assertIn(marker, invalid["active_search"]["declared_formats"])
                self.assertIn("5", invalid["active_search"]["declared_formats"])
                self.assertEqual(invalid["active_search"]["cost_status"], "incomplete")
                self.assertEqual(invalid["active_search"]["gzip_by_format"], {})
                for key in ("gzip_bytes", "hard_headroom_bytes", "review_headroom_bytes"):
                    self.assertIsNone(invalid["active_search"][key])

    def test_v4_counts_both_decoders_worker_data_and_rejects_eager_or_missing_assets(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES, compressed
        import random
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_text(name)
        normal = '<form data-site-search data-search-format="4"></form>'
        (self.site / "index.html").write_text(normal)
        report = check_budget(self.site)
        self.assertTrue(report["ok"])
        self.assertEqual(report["lazy_search_gzip_by_format"]["v4"],
                         sum(compressed(self.site / "assets" / name) for name in SEARCH_CLOSURES["v4"]))
        self.assertEqual(set(report["lazy_search_files_by_format"]["v4"]),
                         {"minisearch.js", "site-search-core.js", "site-search-wire-v3.js",
                          "site-search-gzip-v4.js", "site-search-gzip-worker-v4.js", "search-records-v4.json"})
        for name in ("site-search-wire-v3.js", "site-search-gzip-v4.js", "site-search-gzip-worker-v4.js", "search-records-v4.json"):
            path = self.site / "assets" / name
            original = path.read_bytes()
            path.write_bytes(random.Random(4).randbytes(100_100))
            self.assertTrue(any("Lazy metadata" in error for error in check_budget(self.site)["failures"]))
            path.write_bytes(original)
            (self.site / "index.html").write_text(normal + '<link rel="preload" href="assets/' + name + '">')
            self.assertTrue(any("before interaction" in error for error in check_budget(self.site)["failures"]))
            (self.site / "index.html").write_text(normal)
            path.unlink()
            self.assertTrue(any("requires missing" in error for error in check_budget(self.site)["failures"]))
            path.write_bytes(original)

    def test_v4_initial_loader_remains_in_initial_budget(self):
        import random
        path = self.site / "assets/site-search-v4.js"
        path.write_bytes(random.Random(40).randbytes(100_100))
        (self.site / "index.html").write_text('<script src="assets/site-search-v4.js"></script>')
        self.assertTrue(any("Initial HTML/JS/CSS" in error for error in check_budget(self.site)["failures"]))

    def test_v5_byte_decoder_worker_helper_and_data_are_all_counted_and_lazy(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES, compressed
        import random
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_text(name)
        normal = '<form data-site-search data-search-format="5"></form>'
        (self.site / "index.html").write_text(normal)
        result = check_budget(self.site)
        self.assertTrue(result["ok"])
        self.assertEqual(result["lazy_search_gzip_by_format"]["v5"], sum(compressed(self.site / "assets" / name) for name in SEARCH_CLOSURES["v5"]))
        self.assertEqual(set(result["lazy_search_files_by_format"]["v5"]), {"minisearch.js", "site-search-core.js", "site-search-wire-v3.js", "site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v5.json"})
        for name in ("site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v5.json"):
            path = self.site / "assets" / name; original = path.read_bytes()
            path.write_bytes(random.Random(5).randbytes(100100))
            self.assertTrue(any("Lazy metadata" in value for value in check_budget(self.site)["failures"]))
            path.write_bytes(original)
            (self.site / "index.html").write_text(normal + '<link rel="preload" href="assets/' + name + '">')
            self.assertTrue(any("before interaction" in value for value in check_budget(self.site)["failures"]))
            (self.site / "index.html").write_text(normal); path.unlink()
            incomplete = check_budget(self.site)
            self.assertTrue(any("requires missing" in value for value in incomplete["failures"]))
            self.assertEqual(incomplete["active_search"]["cost_status"], "incomplete")
            self.assertEqual(incomplete["active_search"]["declared_formats"], ["5"])
            self.assertEqual(incomplete["active_search"]["gzip_by_format"], {})
            for key in ("gzip_bytes", "hard_headroom_bytes", "review_headroom_bytes"):
                self.assertIsNone(incomplete["active_search"][key])
            path.write_bytes(original)
        path = self.site / "assets/site-search-v5.js"
        path.write_bytes(random.Random(6).randbytes(100100))
        (self.site / "index.html").write_text('<script src="assets/site-search-v5.js"></script>')
        self.assertTrue(any("Initial HTML/JS/CSS" in value for value in check_budget(self.site)["failures"]))

    def test_v6_four_request_closure_is_separate_and_never_hides_retained_v5_cost(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES, compressed
        import random
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_text(name)
        normal = '<form data-site-search data-search-format="6"></form>'
        (self.site / "index.html").write_text(normal)
        report = check_budget(self.site)
        self.assertTrue(report["ok"])
        expected = {"site-search-runtime-v6.js", "site-search-lzma-worker-v5.js",
                    "site-search-lzma-byte-v5.js", "search-records-v6.json"}
        self.assertEqual(SEARCH_CLOSURES["v6"], expected)
        self.assertEqual(report["active_search"]["declared_formats"], ["6"])
        self.assertEqual(report["active_search"]["gzip_by_format"],
                         {"v6": sum(compressed(self.site / "assets" / name) for name in expected)})
        self.assertEqual(set(report["lazy_search_files_by_format"]), {"v1", "v2", "v3", "v4", "v5", "v6", "v7"})
        frozen = self.site / "assets/search-records-v5.json"
        original = frozen.read_bytes()
        frozen.write_bytes(random.Random(65).randbytes(100_100))
        blocked = check_budget(self.site)
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["active_search"], report["active_search"])
        self.assertTrue(any("Lazy metadata" in failure for failure in blocked["failures"]))
        frozen.write_bytes(original)
        for name in sorted(expected):
            path = self.site / "assets" / name
            raw = path.read_bytes()
            path.unlink()
            missing = check_budget(self.site)
            self.assertEqual(missing["active_search"]["cost_status"], "incomplete")
            self.assertIsNone(missing["active_search"]["gzip_bytes"])
            self.assertFalse(missing["ok"])
            path.write_bytes(raw)
            (self.site / "index.html").write_text(normal + '<link rel="preload" href="assets/' + name + '">')
            self.assertTrue(any("before interaction" in failure for failure in check_budget(self.site)["failures"]))
            (self.site / "index.html").write_text(normal)
        controller = self.site / "assets/site-search-v6.js"
        controller.write_bytes(random.Random(66).randbytes(100_100))
        (self.site / "index.html").write_text('<script src="assets/site-search-v6.js"></script>')
        self.assertTrue(any("Initial HTML/JS/CSS" in failure for failure in check_budget(self.site)["failures"]))

    def test_v7_packet_and_runtime_are_fully_charged_with_retained6_gate_intact(self):
        from scripts.site_payload_budget import SEARCH_CLOSURES, compressed
        import random
        for name in set().union(*SEARCH_CLOSURES.values()):
            (self.site / "assets" / name).write_bytes(name.encode())
        normal = '<form data-site-search data-search-format="7"></form>'
        (self.site / "index.html").write_text(normal)
        report = check_budget(self.site)
        expected = {"site-search-runtime-v7.js", "site-search-lzma-worker-v5.js",
                    "site-search-lzma-byte-v5.js", "search-records-v7.bin"}
        self.assertTrue(report["ok"])
        self.assertEqual(SEARCH_CLOSURES["v7"], expected)
        self.assertEqual(report["active_search"]["declared_formats"], ["7"])
        self.assertEqual(report["active_search"]["gzip_by_format"],
                         {"v7": sum(compressed(self.site / "assets" / name) for name in expected)})
        self.assertEqual(set(report["lazy_search_files_by_format"]), {"v1", "v2", "v3", "v4", "v5", "v6", "v7"})
        old6 = self.site / "assets/search-records-v6.json"
        old = old6.read_bytes()
        old6.write_bytes(random.Random(76).randbytes(100100))
        blocked = check_budget(self.site)
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["active_search"], report["active_search"])
        self.assertTrue(any("Lazy metadata" in item for item in blocked["failures"]))
        old6.write_bytes(old)
        for name in sorted(expected):
            path = self.site / "assets" / name
            original = path.read_bytes()
            path.unlink()
            missing = check_budget(self.site)
            self.assertFalse(missing["ok"])
            self.assertEqual(missing["active_search"]["cost_status"], "incomplete")
            path.write_bytes(original)
            path.write_bytes(random.Random(77).randbytes(100100))
            self.assertTrue(any("Lazy metadata" in item for item in check_budget(self.site)["failures"]))
            path.write_bytes(original)
            (self.site / "index.html").write_text(normal + '<link rel="preload" href="assets/' + name + '">')
            self.assertTrue(any("before interaction" in item for item in check_budget(self.site)["failures"]))
            (self.site / "index.html").write_text(normal)
        controller = self.site / "assets/site-search-v7.js"
        controller.write_bytes(random.Random(78).randbytes(100100))
        (self.site / "index.html").write_text('<script src="assets/site-search-v7.js"></script>')
        self.assertTrue(any("Initial HTML/JS/CSS" in item for item in check_budget(self.site)["failures"]))

    def calendar_fixture(self, *, relative="briefings/page/2/index.html", summary="한영 <본문> & detail"):
        from scripts.briefing_site import PUBLIC_FIELDS
        # Page discovery follows registrations, rather than filesystem globbing.
        # Only the series/count participates in this isolated payload fixture.
        (self.site / "archive-manifest.json").write_text(json.dumps({"documents": [
            {"id": f"registered-{index}", "series": "daily-quantum"} for index in range(13)]}))
        document = {"id": "sample", "date": "2026-12-14", "series": "daily-quantum",
                    "title": "공개 브리핑", "title_en": "Public briefing", "summary": summary,
                    "summary_en": "English summary", "tags": ["Quantum"], "language": "ko",
                    "href": "archive/files/sample.pdf", "editorial_href": None,
                    "editorial_en_href": "briefings/2026-12-14/en/index.html"}
        payload = {"document_columns": {key: [document[key]] for key in PUBLIC_FIELDS},
                   "months": ["2026-12"], "latest_month": "2026-12"}
        raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        (self.site / "assets/briefing-calendar-v1.json").write_bytes(raw)
        (self.site / "assets/briefings.js").write_text("/* current lazy loader */")
        prefix = "../" * (len(Path(relative).parts) - 1)
        digest = hashlib.sha256(raw).hexdigest()
        descriptor = {"format": "briefing-calendar-v1", "src": prefix + "assets/briefing-calendar-v1.json?sha=" + digest,
                      "sha256": digest, "bytes": len(raw), "prefix": prefix,
                      "months": ["2026-12"], "latest_month": "2026-12"}
        page = self.site / relative
        page.parent.mkdir(parents=True, exist_ok=True)
        markup = '<p>SSR content remains here</p><script type="application/json" id="briefing-data">{}</script><script src="{}assets/briefings.js?v=000000000000"></script>'
        def write(value):
            page.write_text(markup.format(json.dumps(value, ensure_ascii=False, separators=(",", ":")), prefix), encoding="utf-8")
        write(descriptor)
        return relative, payload, raw, descriptor, write

    def paired_calendar_fixture(self, *, relative="briefings/page/2/index.html"):
        name, payload, _, descriptor, write = self.calendar_fixture(relative=relative)
        identity = "2026-12-14-daily-research-brief"
        columns = payload["document_columns"]
        columns["id"] = [identity]
        columns["series"] = ["daily-research"]
        columns["href"] = [f"archive/files/{identity}.pdf"]
        columns["editorial_en_href"] = [None]
        legacy_raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        (self.site / "assets/briefing-calendar-v1.json").write_bytes(legacy_raw)
        payload["pdf_pairs"] = [{"id": identity, "ko": columns["href"][0],
                                 "en": f"archive/files/{identity}-en.pdf"}]
        raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        (self.site / "assets/briefing-calendar-v2.json").write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        descriptor.update(format="briefing-calendar-v2", sha256=digest, bytes=len(raw),
                          src=descriptor["prefix"] + "assets/briefing-calendar-v2.json?sha=" + digest)
        write(descriptor)
        return name, payload, raw, descriptor, write

    def test_paired_calendar_charges_active_transfer_and_retains_exact_v1_reference(self):
        name, _, raw, descriptor, write = self.paired_calendar_fixture()
        active = page_payload(self.site, name)
        calendar = active["briefing_calendar"]
        legacy_raw = (self.site / "assets/briefing-calendar-v1.json").read_bytes()
        legacy_digest = hashlib.sha256(legacy_raw).hexdigest()
        write({**descriptor, "format": "briefing-calendar-v1", "sha256": legacy_digest,
               "bytes": len(legacy_raw), "src": descriptor["prefix"] + "assets/briefing-calendar-v1.json?sha=" + legacy_digest})
        old_projection = page_payload(self.site, name)["briefing_calendar"]
        write(descriptor)
        self.assertEqual(calendar["file"], "assets/briefing-calendar-v2.json")
        self.assertEqual(calendar["deferred_gzip_bytes"], len(gzip.compress(raw, mtime=0)))
        self.assertEqual(calendar["cold_initial_plus_calendar_gzip_bytes"], active["gzip_bytes"] + len(gzip.compress(raw, mtime=0)))
        self.assertEqual(calendar["same_source_inline_initial_gzip_bytes"], old_projection["same_source_inline_initial_gzip_bytes"])
        self.assertEqual(calendar["max_cold_initial_plus_calendar_gzip_bytes"], old_projection["max_cold_initial_plus_calendar_gzip_bytes"])
        self.assertIn("does not establish old-loader pairing parity", calendar["inline_reference_scope"])
        self.assertEqual(calendar["retained_v1"]["raw_bytes"], len(legacy_raw))
        self.assertEqual(calendar["retained_v1"]["sha256"], legacy_digest)
        self.assertEqual(calendar["warm_additional_body_gzip_bytes"], 0)
        self.assertNotIn(calendar["file"], active["local_files"])
        self.assertNotIn("assets/briefing-calendar-v1.json", active["local_files"])
        report = check_budget(self.site)
        self.assertTrue(report["ok"], report["failures"])
        self.assertEqual(report["public_artifact_bytes"], sum(p.stat().st_size for p in self.site.rglob("*") if p.is_file()))
        self.assertGreater(report["public_artifact_bytes"], len(raw) + len(legacy_raw))

    def test_paired_calendar_never_hides_wrong_format_path_hash_or_retained_projection(self):
        name, _, raw, descriptor, write = self.paired_calendar_fixture()
        for changes in ({"format": "briefing-calendar-v1"}, {"format": "briefing-calendar-v3"},
                        {"src": descriptor["prefix"] + "assets/briefing-calendar-v1.json?sha=" + descriptor["sha256"]},
                        {"src": "https://example.test/briefing-calendar-v2.json"},
                        {"sha256": "0" * 64}, {"bytes": True}, {"bytes": len(raw) + 1},
                        {"prefix": "../"}, {"extra": "must not be accepted"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                write({**descriptor, **changes})
                page_payload(self.site, name)
        write(descriptor)
        active = self.site / "assets/briefing-calendar-v2.json"
        active.write_bytes(raw[:-1] + b" ")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            page_payload(self.site, name)
        active.write_bytes(raw)
        legacy = self.site / "assets/briefing-calendar-v1.json"
        legacy.write_bytes(b"{}\n")
        with self.assertRaisesRegex(ValueError, "Retained"):
            page_payload(self.site, name)
        legacy.unlink()
        with self.assertRaises(ValueError):
            page_payload(self.site, name)

    def test_paired_calendar_rejects_relations_and_extra_columns_before_cost_accounting(self):
        import copy
        name, payload, _, descriptor, write = self.paired_calendar_fixture()
        pair = payload["pdf_pairs"][0]
        malformed = [[], [pair, pair], [{**pair, "id": "2026-12-14-another"}],
                     [{**pair, "extra": "not allowed"}], [{**pair, "en": pair["ko"]}],
                     [{**pair, "en": "archive/files/2026-12-14-other-en.pdf"}],
                     [{**pair, "en": "archive/files/../private.pdf"}]]
        cases = [{**payload, "pdf_pairs": pairs} for pairs in malformed]
        extra_column = copy.deepcopy(payload); extra_column["document_columns"]["pdf_variants"] = [[]]
        cases.append(extra_column)
        wrong_series = copy.deepcopy(payload); wrong_series["document_columns"]["series"] = ["daily-quantum"]
        cases.append(wrong_series)
        for current in cases:
            raw = (json.dumps(current, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
            digest = hashlib.sha256(raw).hexdigest()
            (self.site / "assets/briefing-calendar-v2.json").write_bytes(raw)
            write({**descriptor, "sha256": digest, "bytes": len(raw),
                   "src": descriptor["prefix"] + "assets/briefing-calendar-v2.json?sha=" + digest})
            with self.subTest(current=current.get("pdf_pairs")), self.assertRaises(ValueError):
                page_payload(self.site, name)

    def test_paired_calendar_keeps_scalar_month_and_raw_bounds(self):
        import copy
        name, payload, _, descriptor, write = self.paired_calendar_fixture()
        cases = []
        for field, value in (("title_en", "x" * 100_001), ("tags", ["😀" * 1_001]),
                             ("date", "2026-02-30"), ("language", "fr")):
            current = copy.deepcopy(payload); current["document_columns"][field] = [value]; cases.append(current)
        month_hole = copy.deepcopy(payload); month_hole["months"] = ["2026-12", "2026-10"]
        cases.append(month_hole)
        for current in cases:
            raw = (json.dumps(current, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
            digest = hashlib.sha256(raw).hexdigest()
            (self.site / "assets/briefing-calendar-v2.json").write_bytes(raw)
            write({**descriptor, "sha256": digest, "bytes": len(raw), "months": current["months"],
                   "src": descriptor["prefix"] + "assets/briefing-calendar-v2.json?sha=" + digest})
            with self.subTest(field=current.get("months")), self.assertRaises(ValueError):
                page_payload(self.site, name)
        write({**descriptor, "bytes": 8_000_001})
        with self.assertRaises(ValueError):
            page_payload(self.site, name)

    def test_paired_calendar_caps_include_current_loader_and_block_either_eager_asset(self):
        import base64
        import random
        name, payload, _, descriptor, write = self.paired_calendar_fixture()
        (self.site / "assets/briefings.js").write_bytes(random.Random(71).randbytes(11_000))
        self.assertTrue(any("same-source inline baseline +5KB" in failure for failure in check_budget(self.site)["failures"]))
        (self.site / "assets/briefings.js").write_text("/* bounded current loader */")
        original_page = (self.site / name).read_text()
        for asset in ("briefing-calendar-v1.json", "briefing-calendar-v2.json"):
            (self.site / name).write_text(original_page + '<link rel="preload" href="' + descriptor["prefix"] + 'assets/' + asset + '">')
            self.assertTrue(any("calendar data loaded before interaction" in failure for failure in check_budget(self.site)["failures"]))
        (self.site / name).write_text(original_page)
        for field, seed in (("summary", 72), ("summary_en", 73)):
            payload["document_columns"][field] = [base64.b64encode(random.Random(seed).randbytes(72_000)).decode()]
        legacy = {key: value for key, value in payload.items() if key != "pdf_pairs"}
        (self.site / "assets/briefing-calendar-v1.json").write_text(json.dumps(legacy, ensure_ascii=False, separators=(",", ":")) + "\n")
        raw = (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        (self.site / "assets/briefing-calendar-v2.json").write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        write({**descriptor, "sha256": digest, "bytes": len(raw),
               "src": descriptor["prefix"] + "assets/briefing-calendar-v2.json?sha=" + digest})
        self.assertTrue(any("Deferred briefing calendar exceeds 100KB" in failure for failure in check_budget(self.site)["failures"]))

    def test_release_seal_binds_both_calendar_assets_without_requiring_v2_globally(self):
        from scripts.publication_release import GENERATED, seal_release
        name, payload, raw, descriptor, write = self.paired_calendar_fixture(relative="briefings/index.html")
        pair = payload["pdf_pairs"][0]
        documents = []
        for language in ("ko", "en"):
            identity = pair["id"] + ("-en" if language == "en" else "")
            pdf = self.site / pair[language]; pdf.parent.mkdir(parents=True, exist_ok=True)
            body = ("%PDF-1.4 " + language).encode(); pdf.write_bytes(body)
            row = {"id": identity, "series": "daily-research", "date": "2026-12-14", "language": language,
                   "href": pair[language], "sha256": hashlib.sha256(body).hexdigest()}
            if language == "en": row["translation_of"] = pair["id"]
            documents.append(row)
        (self.site / "manifest.json").write_text("[]")
        (self.site / "archive-manifest.json").write_text(json.dumps({"documents": documents}))
        revision = "a" * 40
        (self.site / "reader-publications.json").write_text(json.dumps({"revision": revision, "articles": []}))
        report = check_budget(self.site)
        self.assertTrue(report["ok"], report["failures"])
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "payload.json"; report_path.write_text(json.dumps(report))
            seal_release(self.site, revision, report_path)
        seal = json.loads((self.site / "publication-release.json").read_text())
        self.assertIn("assets/briefing-calendar-v2.json", GENERATED)
        for asset in ("assets/briefing-calendar-v1.json", "assets/briefing-calendar-v2.json"):
            body = (self.site / asset).read_bytes()
            self.assertEqual(seal["artifact_files"][asset], {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)})
        self.assertEqual(seal["artifact_files"]["assets/briefing-calendar-v2.json"]["bytes"], len(raw))
        # A later isolated original-only fixture still seals with v1 alone.
        (self.site / "archive-manifest.json").write_text(json.dumps({"documents": documents[:1]}))
        (self.site / pair["en"]).unlink()
        (self.site / "assets/briefing-calendar-v2.json").unlink()
        legacy_raw = (self.site / "assets/briefing-calendar-v1.json").read_bytes()
        legacy_digest = hashlib.sha256(legacy_raw).hexdigest()
        write({**descriptor, "format": "briefing-calendar-v1", "sha256": legacy_digest,
               "bytes": len(legacy_raw), "src": descriptor["prefix"] + "assets/briefing-calendar-v1.json?sha=" + legacy_digest})
        with tempfile.TemporaryDirectory() as temporary:
            report_path = Path(temporary) / "payload.json"; report_path.write_text(json.dumps(check_budget(self.site)))
            seal_release(self.site, revision, report_path)
        self.assertNotIn("assets/briefing-calendar-v2.json", json.loads((self.site / "publication-release.json").read_text())["artifact_files"])

    def test_calendar_data_is_separate_from_initial_and_cold_reference_keeps_bilingual_projection(self):
        from scripts.site_payload_budget import CALENDAR_INLINE_REFERENCE, compressed
        name, payload, raw, _, _ = self.calendar_fixture()
        report = check_budget(self.site)
        self.assertTrue(report["ok"], report["failures"])
        page = report["pages"][name]
        calendar = page["briefing_calendar"]
        self.assertNotIn("assets/briefing-calendar-v1.json", page["local_files"])
        self.assertEqual(calendar["deferred_gzip_bytes"], len(gzip.compress(raw, mtime=0)))
        self.assertEqual(calendar["cold_initial_plus_calendar_gzip_bytes"], page["gzip_bytes"] + calendar["deferred_gzip_bytes"])
        self.assertEqual(calendar["warm_additional_body_gzip_bytes"], 0)
        self.assertTrue(calendar["cold_growth_checked"])
        self.assertEqual(calendar["inline_reference"], CALENDAR_INLINE_REFERENCE)
        # Independently form the former inline page, including its exact raw-text
        # escaping, old cache version and all three URL columns at page depth3.
        payload["document_columns"]["href"] = ["../../../archive/files/sample.pdf"]
        payload["document_columns"]["editorial_en_href"] = ["../../../briefings/2026-12-14/en/index.html"]
        inline = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        old_page = ('<p>SSR content remains here</p><script type="application/json" id="briefing-data">'
                    + inline + '</script><script src="../../../assets/briefings.js?v='
                    + CALENDAR_INLINE_REFERENCE["loader_sha256"][:12] + '"></script>')
        expected = len(gzip.compress(old_page.encode("utf-8"), mtime=0)) + CALENDAR_INLINE_REFERENCE["loader_gzip_bytes"]
        self.assertEqual(calendar["same_source_inline_initial_gzip_bytes"], expected)
        self.assertEqual(calendar["max_cold_initial_plus_calendar_gzip_bytes"], expected + 5_000)
        self.assertEqual(page["gzip_bytes"], compressed(self.site / name) + compressed(self.site / "assets/briefings.js"))

    def test_calendar_reference_rebinds_real_reader_config_to_exact_old_html(self):
        import copy
        from scripts.reader_engagement_publish import enrich_html
        from scripts.site_payload_budget import CALENDAR_INLINE_REFERENCE, compressed
        name, payload, _, _, _ = self.calendar_fixture()
        page = self.site / name
        new_base = '<html><head></head><body>' + page.read_text() + '</body></html>'
        projected = copy.deepcopy(payload)
        for key in ("href", "editorial_href", "editorial_en_href"):
            projected["document_columns"][key] = [None if value is None else "../../../" + value for value in projected["document_columns"][key]]
        inline = json.dumps(projected, ensure_ascii=False, separators=(",", ":")).replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
        old_base = new_base[:new_base.index('id="briefing-data">') + len('id="briefing-data">')] + inline + new_base[new_base.index('</script>'):]
        old_base = old_base.replace('assets/briefings.js?v=000000000000', 'assets/briefings.js?v=' + CALENDAR_INLINE_REFERENCE["loader_sha256"][:12])
        versions = {}
        for asset in ("reader-activity.css", "reader-engagement.css", "reader-activity.js", "reader-engagement.js", "reader-updates.js"):
            (self.site / "assets" / asset).write_text("/* fixture " + asset + " */")
            versions[asset] = hashlib.sha256(asset.encode()).hexdigest()[:12]
        (self.site / "app.webmanifest").write_text('{}')
        actual_old = enrich_html(old_base, name, None, asset_versions=versions)
        actual_new = enrich_html(new_base, name, None, asset_versions=versions)
        self.assertNotEqual(actual_old, actual_new)
        page.write_text(actual_new)
        report = page_payload(self.site, name)
        other = sum(compressed(self.site / path) for path in report["local_files"]
                    if path not in {name, "assets/briefings.js"})
        reconstructed_html_gzip = (report["briefing_calendar"]["same_source_inline_initial_gzip_bytes"]
                                   - other - CALENDAR_INLINE_REFERENCE["loader_gzip_bytes"])
        self.assertEqual(reconstructed_html_gzip, len(gzip.compress(actual_old.encode("utf-8"), mtime=0)))
        # Ambiguous or malformed enrichment must not silently become a reference.
        config = actual_new[actual_new.index('<script type="application/json" id="reader-engagement-config">'):]
        config = config[:config.index('</script>') + len('</script>')]
        for malformed in (actual_new.replace('</body>', config + '</body>'),
                          actual_new.replace(config, '<script type="application/json" id="reader-engagement-config">{broken}</script>'),
                          actual_new.replace(config, '<script type="application/json" id="reader-engagement-config">{}</script>')):
            with self.subTest(malformed=malformed[-100:]), self.assertRaisesRegex(ValueError, "reader engagement"):
                page.write_text(malformed)
                page_payload(self.site, name)

    def test_calendar_cold_budget_counts_new_loader_growth_independently_of_initial_cap(self):
        import random
        name, _, _, _, _ = self.calendar_fixture()
        (self.site / "assets/briefings.js").write_bytes(random.Random(14).randbytes(11_000))
        result = check_budget(self.site)
        self.assertLess(result["pages"][name]["gzip_bytes"], 100_000)
        self.assertTrue(any("same-source inline baseline +5KB" in failure for failure in result["failures"]))

    def test_calendar_deferred_limit_is_enforced_even_when_initial_is_small(self):
        import base64
        import random
        self.calendar_fixture(summary=base64.b64encode(random.Random(15).randbytes(180_000)).decode("ascii"))
        result = check_budget(self.site)
        self.assertTrue(any("Deferred briefing calendar exceeds" in failure for failure in result["failures"]))

    def test_calendar_corruption_missing_asset_and_eager_loading_cannot_pass_as_zero_cost(self):
        name, _, raw, _, _ = self.calendar_fixture()
        asset = self.site / "assets/briefing-calendar-v1.json"
        asset.write_bytes(raw[:-1] + b" ")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            check_budget(self.site)
        asset.unlink()
        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            check_budget(self.site)
        asset.write_bytes(raw)
        page = self.site / name
        page.write_text(page.read_text() + '<link rel="preload" href="../../../assets/briefing-calendar-v1.json">')
        self.assertTrue(any("calendar data loaded before interaction" in failure for failure in check_budget(self.site)["failures"]))

    def test_calendar_descriptor_rejects_url_escape_wrong_prefix_length_and_unknown_format(self):
        _, _, _, descriptor, write = self.calendar_fixture()
        changes = [{"src": "https://example.test/calendar.json"},
                   {"src": descriptor["src"] + "#fragment"},
                   {"src": descriptor["src"] + "&other=1"},
                   {"prefix": "../"}, {"bytes": True}, {"bytes": 8_000_001},
                   {"sha256": "0" * 64}, {"format": "briefing-calendar-v2"},
                   {"unknown": "must not be hidden"}]
        for change in changes:
            with self.subTest(change=change):
                write({**descriptor, **change})
                with self.assertRaisesRegex(ValueError, "descriptor"):
                    check_budget(self.site)

    def test_legacy_inline_calendar_remains_initial_only(self):
        (self.site / "index.html").write_text('<script id="briefing-data" type="application/json">{"documents":[],"months":[],"latest_month":""}</script>')
        self.assertNotIn("briefing_calendar", page_payload(self.site, "index.html"))

    def test_duplicate_calendar_descriptor_is_rejected(self):
        name, _, _, _, _ = self.calendar_fixture()
        page = self.site / name
        page.write_text(page.read_text() + '<script id="briefing-data">{}</script>')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            check_budget(self.site)

    def listing_fixture(self, *, small=10_000, large=20_000, highlight=True):
        article = self.site / "reviews/example/index.html"
        article.parent.mkdir(parents=True)
        article.write_text("<html>Reviewed article</html>")
        original = article.parent / "cover.png"
        original.write_bytes(b"o" * 100_000)
        variants = []
        directory = self.site / "assets/listing-images"
        directory.mkdir()
        for width, size in [(480, small), (960, large)]:
            path = directory / ("a" * 64 + f"-w{width}.webp")
            data = bytes([width % 256]) * size
            path.write_bytes(data)
            variants.append({"href": path.relative_to(self.site).as_posix(), "width": width,
                             "height": width * 9 // 16, "bytes": size,
                             "sha256": hashlib.sha256(data).hexdigest()})
        (self.site / "manifest.json").write_text(json.dumps([{"folder": "example", "href": "reviews/example/index.html", "thumbnail": "reviews/example/cover.png"}]))
        (directory / "manifest.json").write_text(json.dumps({"version": 1, "images": {
            "reviews/example/cover.png": {"source_sha256": hashlib.sha256(original.read_bytes()).hexdigest(), "variants": variants}}}))
        srcset = ", ".join(f'{v["href"]} {v["width"]}w' for v in variants)
        card = f'<article class="review-card" data-article-id="example"><a class="thumb"><img src="{variants[0]["href"]}" srcset="{srcset}"></a></article>'
        hero = f'<a class="latest-media" href="reviews/example/index.html"><img src="{variants[1]["href"]}" srcset="{srcset}"></a>' if highlight else ""
        markup = card + hero
        (self.site / "index.html").write_text(markup)
        return markup, variants

    def test_listing_budget_counts_defaults_and_viewport_choices(self):
        self.listing_fixture()
        report = check_budget(self.site)
        self.assertTrue(report["ok"])
        listing = report["pages"]["index.html"]["listing_images"]
        self.assertEqual(listing["default_bytes"], 30_000)
        self.assertEqual(listing["viewport_360_1x_bytes"], 10_000)
        self.assertEqual(listing["viewport_1280_1x_bytes"], 30_000)
        self.assertEqual(listing["viewport_1280_2x_bytes"], 20_000)

    def test_original_cover_regression_is_rejected_even_after_sixth_card(self):
        markup, _ = self.listing_fixture(highlight=False)
        original = '<article class="review-card" data-article-id="example"><a class="thumb"><img src="reviews/example/cover.png"></a></article>'
        (self.site / "index.html").write_text(markup * 6 + original)
        with self.assertRaisesRegex(ValueError, "Large original"):
            check_budget(self.site)

    def test_broken_variant_or_wrong_srcset_width_is_rejected(self):
        markup, variants = self.listing_fixture()
        (self.site / "index.html").write_text(markup.replace("480w", "600w"))
        with self.assertRaisesRegex(ValueError, "srcset width"):
            check_budget(self.site)
        (self.site / "index.html").write_text(markup)
        (self.site / variants[0]["href"]).write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "Modified listing-image"):
            check_budget(self.site)

    def test_default_image_budget_blocks_bloat_and_retina_budget_warns(self):
        self.listing_fixture(small=300_001, large=400_001)
        report = check_budget(self.site)
        self.assertFalse(report["ok"])
        self.assertTrue(any("650KB" in failure for failure in report["failures"]))

    def test_retina_budget_is_a_quality_review_warning(self):
        self.listing_fixture(small=10_000, large=900_000, highlight=False)
        report = check_budget(self.site)
        self.assertTrue(report["ok"])
        self.assertTrue(any("800KB" in warning for warning in report["warnings"]))

    def test_original_tiny_raster_or_svg_can_remain_direct(self):
        self.listing_fixture(highlight=False)
        original = self.site / "reviews/example/cover.png"
        original.write_bytes(b"tiny")
        (self.site / "assets/listing-images/manifest.json").unlink()
        (self.site / "index.html").write_text('<article class="review-card" data-article-id="example"><a class="thumb"><img src="reviews/example/cover.png"></a></article>')
        self.assertTrue(check_budget(self.site)["ok"])

    def test_translated_highlight_maps_to_same_original_cover(self):
        markup, _ = self.listing_fixture()
        translation = self.site / "reviews/example/en/index.html"
        translation.parent.mkdir()
        translation.write_text("<html>English article</html>")
        manifest = json.loads((self.site / "manifest.json").read_text())
        manifest[0]["translations"] = [{"language": "en", "href": "reviews/example/en/index.html"}]
        (self.site / "manifest.json").write_text(json.dumps(manifest))
        page = self.site / "en/index.html"
        page.parent.mkdir()
        page.write_text(markup.replace('href="reviews/example/index.html"', 'href="../reviews/example/en/index.html"').replace('src="assets/', 'src="../assets/').replace('srcset="assets/', 'srcset="../assets/').replace(', assets/', ', ../assets/'))
        self.assertTrue(check_budget(self.site)["ok"])


if __name__ == "__main__":
    unittest.main()
