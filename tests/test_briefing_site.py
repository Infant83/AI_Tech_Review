from __future__ import annotations

from html.parser import HTMLParser
import copy
from pathlib import Path
import re
import tempfile
import json
import unittest

from scripts import briefing_site


BASE_URL = "https://infant83.github.io/AI_Tech_Review/"


def document(day: str, suffix: str = "daily", series: str = "daily-quantum") -> dict:
    identity = f"{day}-{suffix}"
    return {
        "id": identity,
        "date": day,
        "series": series,
        "title": "양자 오류 정정의 새 연구",
        "title_en": "New research in quantum error correction",
        "summary": "검증된 공개 연구를 소개하는 브리핑입니다.",
        "summary_en": "A briefing on published research.",
        "tags": ["Quantum error correction"],
        "language": "ko",
        "href": f"archive/files/{identity}.pdf",
        "file": f"files/{identity}.pdf",
        "public_reviewed": True,
        "source_title": "PRIVATE_SOURCE_TITLE",
        "mail_id": "PRIVATE_MAIL_ID",
        "size_bytes": 1234,
        "sha256": "private-for-client-data",
    }


def paired_documents(day: str = "2024-02-29", native: str = "ko") -> list[dict]:
    parent = document(day, "daily-research-brief", "daily-research")
    parent.update(language=native, sha256="a" * 64)
    other = "en" if native == "ko" else "ko"
    child = {**parent, "id": parent["id"] + "-" + other, "language": other,
             "translation_of": parent["id"], "translation_date": "2027-01-01", "sha256": "b" * 64}
    child.update(href=f"archive/files/{child['id']}.pdf", file=f"files/{child['id']}.pdf")
    return [parent, child]


class CalendarParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[dict]] = []
        self.cell: dict | None = None
        self.links: list[dict] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "tr":
            self.rows.append([])
        elif tag == "td":
            self.cell = {**values, "buttons": [], "links": []}
            self.rows[-1].append(self.cell)
        elif tag == "button" and self.cell is not None:
            self.cell["buttons"].append(values)
        elif tag == "a":
            self.links.append(values)
            if self.cell is not None:
                self.cell["links"].append(values)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td":
            self.cell = None


class EmbeddedDataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.payload = ""
        self.in_data = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.in_data = tag == "script" and values.get("id") == "briefing-data"
        if self.in_data:
            assert values.get("type") == "application/json"

    def handle_data(self, data: str) -> None:
        if self.in_data:
            self.payload += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.in_data = False


class BriefingSiteTests(unittest.TestCase):
    def test_public_briefing_data_excludes_other_series_and_private_source_fields(self) -> None:
        daily = document("2026-10-20")
        weekly = document("2026-10-16", "weekly", "weekly-review")
        research = document("2026-10-20", "research", "daily-research")
        exercise = document("2026-10-20", "exercise", "daily-quantum-exercise")
        article = document("2026-10-19", "article", "article")
        lecture = document("2026-10-18", "lecture", "lecture-notes")

        selected = briefing_site.briefing_documents([daily, weekly, research, exercise, article, lecture], prefix="../")

        self.assertEqual({item["id"] for item in selected}, {daily["id"], weekly["id"], research["id"], exercise["id"]})
        allowed = {"id", "date", "series", "title", "title_en", "summary", "summary_en", "tags", "language", "href"}
        for item in selected:
            self.assertTrue(set(item) <= allowed)
            self.assertEqual(item["href"], "../archive/files/" + item["id"] + ".pdf")
        serialized = json.dumps(selected)
        for secret in ("PRIVATE_SOURCE_TITLE", "PRIVATE_MAIL_ID", "private-for-client-data"):
            self.assertNotIn(secret, serialized)

    def test_month_navigation_includes_empty_months_and_crosses_year_boundaries(self) -> None:
        items = [document("2025-01-02"), document("2024-11-30")]

        self.assertEqual(briefing_site.calendar_months(items), ["2025-01", "2024-12", "2024-11"])
        self.assertEqual(briefing_site.calendar_months([]), [])

    def test_lazy_descriptor_preserves_exact_payload_across_languages_and_depths(self):
        import hashlib
        from urllib.parse import urljoin
        items = [document("2024-02-29", str(number)) for number in range(27)]
        items[0].update(title="Closing </script> & 🧪", editorial_href="briefings/2024-02-29/index.html",
                        editorial_en_href="briefings/2024-02-29/en/index.html")
        raw = briefing_site.calendar_data_bytes(items)
        self.assertTrue(raw.endswith(b"\n"))
        canonical = json.loads(raw)
        self.assertEqual(canonical, briefing_site.calendar_payload(briefing_site.briefing_documents(items), ["2024-02"]))
        self.assertNotIn(b"PRIVATE", raw)
        for language in ("ko", "en"):
            for number in (1, 2, 3):
                parser = EmbeddedDataParser()
                parser.feed(briefing_site.render_briefings(items, BASE_URL, language, page_number=number, calendar_data=raw))
                descriptor = json.loads(parser.payload)
                self.assertEqual(descriptor["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(descriptor["bytes"], len(raw))
                projected = json.loads(raw)
                for key in ("href", "editorial_href", "editorial_en_href"):
                    projected["document_columns"][key] = [None if value is None else descriptor["prefix"] + value for value in projected["document_columns"][key]]
                expected = briefing_site.calendar_payload(briefing_site.briefing_documents(items, descriptor["prefix"]), ["2024-02"])
                self.assertEqual(projected, expected)
                self.assertEqual(urljoin(BASE_URL + briefing_site.page_directory("briefings", language, number), descriptor["src"]).split("?")[0], BASE_URL + briefing_site.CALENDAR_DATA_HREF)

    def test_shared_calendar_generator_rejects_records_the_consumer_cannot_use(self):
        mutations = [{"title": None}, {"summary": None}, {"language": "fr"}, {"date": "2024-02-30"},
                     {"tags": None}, {"href": "archive/%2e%2e/private.pdf"}]
        for mutation in mutations:
            item = document("2024-02-29")
            item.update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                briefing_site.calendar_data_bytes([item])
        item = document("2024-02-29")
        with self.assertRaises(ValueError):
            briefing_site.calendar_data_bytes([item, item.copy()])

    def test_shared_calendar_caps_use_browser_utf16_units_at_astral_boundaries(self):
        item = document("2024-02-29")
        item["tags"] = ["🧪" * 1000]
        self.assertEqual(json.loads(briefing_site.calendar_data_bytes([item]))["document_columns"]["tags"][0], item["tags"])
        item["tags"][0] += "x"
        with self.assertRaises(ValueError):
            briefing_site.calendar_data_bytes([item])
        item["tags"] = []
        item["title"] = "🧪" * 50_000
        briefing_site.calendar_data_bytes([item])
        item["title"] += "x"
        with self.assertRaises(ValueError):
            briefing_site.calendar_data_bytes([item])

    def test_leap_year_calendar_uses_monday_first_and_keeps_february_29(self) -> None:
        items = [document("2024-02-01"), document("2024-02-29")]
        parser = CalendarParser()

        parser.feed(briefing_site.render_calendar(items, "2024-02"))

        self.assertTrue(parser.rows)
        self.assertTrue(all(len(row) == 7 for row in parser.rows))
        cells = [cell for row in parser.rows for cell in row]
        dated_cells = {
            button["data-date"]: (index, cell, button)
            for index, cell in enumerate(cells)
            for button in cell["buttons"]
            if button.get("data-date")
        }
        self.assertEqual(len(dated_cells), 29)
        self.assertEqual(dated_cells["2024-02-01"][0], 3, "February 1, 2024 is Thursday in a Monday-first calendar")
        self.assertEqual(dated_cells["2024-02-29"][0], 31)
        for day in ("2024-02-01", "2024-02-29"):
            _index, cell, button = dated_cells[day]
            self.assertIn("has-briefing", cell.get("class", "").split())
            self.assertNotIn("disabled", button)
            self.assertIn("day-select", button.get("class", "").split())
            self.assertEqual(button.get("aria-pressed"), "false")
        self.assertIn("disabled", dated_cells["2024-02-02"][2], "Dates without a published briefing must not appear readable")

    def test_calendar_keeps_multiple_topics_published_on_the_same_date(self) -> None:
        first = document("2026-10-20", "quantum-error-correction")
        second = document("2026-10-20", "quantum-network")
        second.update(title="양자 네트워크 실험", title_en="Quantum network experiment")
        parser = CalendarParser()

        rendered = briefing_site.render_calendar([first, second], "2026-10")
        parser.feed(rendered)

        cells = [cell for row in parser.rows for cell in row]
        target = next(cell for cell in cells if any(button.get("data-date") == "2026-10-20" for button in cell["buttons"]))
        self.assertEqual(len(target["buttons"]), 1, "One date control must represent all issues on that date")
        self.assertEqual({link.get("href") for link in target["links"]}, {first["href"], second["href"]})
        self.assertIn(first["title"], rendered)
        self.assertIn(second["title"], rendered)

    def test_embedded_json_cannot_escape_its_script_element_and_has_a_public_allowlist(self) -> None:
        item = document("2026-10-20")
        attack = '</script><script>alert("unsafe")</script><b>& topic'
        item.update(title=attack, title_en=attack, summary=attack, summary_en=attack, tags=[attack])

        page = briefing_site.render_briefings([item], BASE_URL)
        parser = EmbeddedDataParser()
        parser.feed(page)
        payload = json.loads(parser.payload)

        self.assertEqual(payload["months"], ["2026-10"])
        self.assertEqual(payload["latest_month"], "2026-10")
        self.assertEqual(payload["document_columns"]["title"][0], attack)
        self.assertNotIn("<", parser.payload)
        self.assertNotIn(">", parser.payload)
        self.assertNotIn("&", parser.payload)
        self.assertNotIn('<script>alert("unsafe")</script>', page)
        self.assertNotIn("PRIVATE_SOURCE_TITLE", page)
        self.assertNotIn("PRIVATE_MAIL_ID", page)

    def test_calendar_columns_preserve_bilingual_values_links_and_missing_editorials(self) -> None:
        first = document("2026-10-20")
        first.update(title="한글 제목", title_en="English title", summary="한글 요약", summary_en="English summary",
                     editorial_href="briefings/2026-10-20/index.html", editorial_en_href="briefings/2026-10-20/en/index.html")
        second = document("2026-10-19")
        page = briefing_site.render_briefings([second, first], BASE_URL)
        parser = EmbeddedDataParser()
        parser.feed(page)
        columns = json.loads(parser.payload)["document_columns"]
        self.assertEqual(columns["id"], [first["id"], second["id"]])
        self.assertEqual(columns["title"], ["한글 제목", second["title"]])
        self.assertEqual(columns["title_en"], ["English title", second["title_en"]])
        self.assertEqual(columns["summary_en"][0], "English summary")
        self.assertEqual(columns["editorial_href"], ["../briefings/2026-10-20/index.html", None])
        self.assertEqual(columns["editorial_en_href"], ["../briefings/2026-10-20/en/index.html", None])
        self.assertTrue(all(len(values) == 2 for values in columns.values()))


    def test_pair_calendar_keeps_one_original_issue_and_exact_v1_columns(self):
        parent, child = paired_documents()
        originals = copy.deepcopy([parent, child])
        assets = briefing_site.calendar_assets([parent, child])
        self.assertEqual(set(assets), {briefing_site.CALENDAR_DATA_HREF, briefing_site.CALENDAR_DATA_V2_HREF})
        self.assertEqual(assets[briefing_site.CALENDAR_DATA_HREF], briefing_site.calendar_data_bytes([parent]))
        active = assets[briefing_site.CALENDAR_DATA_V2_HREF]
        self.assertEqual(active, briefing_site.calendar_data_bytes([parent, child]))
        data = json.loads(active)
        self.assertEqual(set(data), {"document_columns", "months", "latest_month", "pdf_pairs"})
        self.assertEqual(tuple(data["document_columns"]), briefing_site.PUBLIC_FIELDS)
        self.assertEqual(data["document_columns"]["id"], [parent["id"]])
        self.assertEqual(data["document_columns"]["date"], [parent["date"]])
        self.assertEqual(data["months"], ["2024-02"])
        self.assertEqual(data["pdf_pairs"], [{"id": parent["id"], "ko": parent["href"], "en": child["href"]}])
        self.assertNotIn(b"PRIVATE", active)
        self.assertNotIn(b"translation_date", active)
        self.assertNotIn(b"sha256", active)
        self.assertEqual([parent, child], originals)
        single = briefing_site.calendar_data_bytes([parent])
        self.assertEqual(briefing_site.calendar_assets([parent]), {briefing_site.CALENDAR_DATA_HREF: single})
        self.assertNotIn("pdf_pairs", json.loads(single))

    def test_pair_ssr_has_both_actual_pdfs_in_page_language_order_at_every_depth(self):
        for native in ("ko", "en"):
            parent, child = paired_documents(native=native)
            variants = {row["language"]: row["href"] for row in (parent, child)}
            extra = document(parent["date"], "quantum", "daily-quantum")
            for language in ("ko", "en"):
                for number in (1, 2):
                    items = [parent, child, extra] + ([document("2024-01-02", str(i)) for i in range(11)] if number == 2 else [])
                    page = briefing_site.render_briefings(items, BASE_URL, language, page_number=number)
                    parser = EmbeddedDataParser(); parser.feed(page)
                    descriptor = json.loads(parser.payload)
                    self.assertEqual(set(descriptor), {"format", "src", "sha256", "bytes", "prefix", "months", "latest_month"})
                    self.assertEqual(descriptor["format"], "briefing-calendar-v2")
                    self.assertIn("assets/briefing-calendar-v2.json?sha=", descriptor["src"])
                    self.assertNotIn(f'data-id="{child["id"]}"', page)
                    total = 13 if number == 2 else 2
                    self.assertIn(f"{total} published briefings" if language == "en" else f"{total}건의 브리핑", page)
                    detail = re.search(r'<div id="briefing-day-content">(.*?)</div></section>', page, re.S).group(1)
                    preferred = variants[language]
                    other = variants["en" if language == "ko" else "ko"]
                    self.assertLess(detail.index(preferred), detail.index(other))
                    for href in variants.values():
                        self.assertIn(f'href="{descriptor["prefix"]}{href}" target="_blank" rel="noopener"', detail)
                        self.assertIn(f'href="{descriptor["prefix"]}{href}" download', detail)
                    calendar = briefing_site.render_calendar([parent, child], "2024-02", language)
                    self.assertIn(f'href="{preferred}"', calendar)
            self.assertIn("Read Korean PDF", briefing_site.render_briefings([extra], BASE_URL, "en"))
            self.assertIn("Download Korean PDF", briefing_site.render_detail([extra], "en"))

    def test_pair_descriptor_refuses_sparse_shape_or_binding_changes(self):
        parent, child = paired_documents()
        data = json.loads(briefing_site.calendar_data_bytes([parent, child]))
        cases = []
        for pair in ([], [{"id": "unknown", "ko": parent["href"], "en": child["href"]}],
                     [data["pdf_pairs"][0], data["pdf_pairs"][0]],
                     [{**data["pdf_pairs"][0], "en": "archive/files/wrong.pdf"}],
                     [{**data["pdf_pairs"][0], "private": "forbidden"}],
                     [{**data["pdf_pairs"][0], "ko": "archive/%2e%2e/hidden.pdf"}]):
            cases.append({**data, "pdf_pairs": pair})
        changed = copy.deepcopy(data); changed["document_columns"]["series"][0] = "daily-quantum"; cases.append(changed)
        changed = copy.deepcopy(data); changed["document_columns"]["private"] = ["hidden"]; cases.append(changed)
        for candidate in cases:
            with self.subTest(candidate=candidate.get("pdf_pairs")), self.assertRaises(ValueError):
                briefing_site.calendar_descriptor((json.dumps(candidate) + "\n").encode(), "../", ["2024-02"])

    def test_pair_output_validation_requires_both_exact_assets(self):
        items = paired_documents()
        with tempfile.TemporaryDirectory() as temporary:
            site = Path(temporary)
            for language in ("ko", "en"):
                path = site / briefing_site.page_path("briefings", language, 1)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(briefing_site.render_briefings(items, BASE_URL, language), encoding="utf-8")
            for relative, raw in briefing_site.calendar_assets(items).items():
                path = site / relative; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
            for name in ("briefings.js", "briefings.css"):
                (site / "assets" / name).write_bytes((Path(briefing_site.__file__).parent / "assets" / name).read_bytes())
            self.assertEqual(briefing_site.validate_briefings(site, items), [])
            for relative, raw in briefing_site.calendar_assets(items).items():
                path = site / relative; path.write_bytes(raw + b" ")
                self.assertTrue(any("calendar asset missing or changed" in error for error in briefing_site.validate_briefings(site, items)))
                path.write_bytes(raw)


if __name__ == "__main__":
    unittest.main()
