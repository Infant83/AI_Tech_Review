from __future__ import annotations

from contextlib import ExitStack, redirect_stdout
import hashlib
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from scripts import publish_public_site as publisher
from scripts import document_archive_site as archive_site
from scripts.document_archive_site import publish_archive, validate_archive
from scripts.reader_engagement_publish import strip_engagement


PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"
BASE_URL = "https://infant83.github.io/AI_Tech_Review/"
METRICS_ENDPOINT = "https://published-metrics.example.com"
BEACON_TOKEN = "published-example-public-token"


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str | None]] = []
        self.metadata: dict[str, str | None] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"a", "link"}:
            self.links.append(dict(attrs))
        elif tag == "meta":
            values = dict(attrs)
            key = values.get("property") or values.get("name")
            if key:
                self.metadata[key] = values.get("content")


class NavigationParser(LinkParser):
    """Retain visible link labels without depending on a card's CSS layout."""

    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[dict] = []
        self._anchor: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        if tag == "a":
            self._anchor = {**dict(attrs), "text": ""}
            self.anchors.append(self._anchor)

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            self._anchor["text"] = " ".join(self._anchor["text"].split())
            self._anchor = None


def archive_document(document_id: str = "2026-10-16-quantum-review") -> dict:
    return {
        "id": document_id,
        "date": document_id[:10],
        "series": "daily-quantum",
        "title": '양자 <b>연구</b> & "리뷰"',
        "title_en": 'Quantum <b>research</b> & "review"',
        "summary": "연구 결과 <script>alert(1)</script>에 관한 설명입니다.",
        "summary_en": "A summary of <script>alert(1)</script> research.",
        "language": "ko",
        "file": f"files/{document_id}.pdf",
        "tags": ['Quantum & "science"'],
        "source_title": "Daily Quantum Brief",
        "public_reviewed": True,
    }


class DocumentArchiveSiteTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.archive = self.root / "archive"
        self.site = self.root / "site"
        (self.archive / "files").mkdir(parents=True)
        (self.site / "assets").mkdir(parents=True)
        self.reader_source = self.root / "reader-source"
        for name in archive_site.LECTURE_READER_FILES:
            target = self.reader_source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(("<html><head></head><body>Private study reader</body></html>"
                                if name == "index.html" else "Reviewed application asset: " + name).encode())
        vendor = self.reader_source / "vendor"
        vendor.mkdir()
        vendor_bytes = b"Reviewed CMap fixture"
        (vendor / "fixture.bcmap").write_bytes(vendor_bytes)
        (vendor / "manifest.json").write_text(json.dumps({
            "pdfjs_dist": "6.5.438", "pdf_lib": "1.17.1", "simplewebauthn_browser": "14.0.0", "source_registry": "https://registry.npmjs.org/",
            "integrity": "Test fixture", "files": {"fixture.bcmap": hashlib.sha256(vendor_bytes).hexdigest()},
        }))
        source_patch = patch.object(archive_site, "LECTURE_READER_SOURCE", self.reader_source)
        source_patch.start()
        self.addCleanup(source_patch.stop)

    def registry(self, documents: list[dict]) -> None:
        for document in documents:
            (self.archive / document["file"]).write_bytes(PDF_BYTES)
        (self.archive / "manifest.json").write_text(
            json.dumps({"version": 1, "documents": documents}, ensure_ascii=False),
            encoding="utf-8",
        )

    def publish(self) -> list[dict]:
        return publish_archive(self.archive, self.site, BASE_URL, lambda text, prefix: text)

    def drb_pair(self, native_language: str = "ko") -> tuple[dict, dict]:
        original = archive_document("2026-12-17-daily-research-brief")
        original.update(series="daily-research", language=native_language)
        language = "en" if native_language == "ko" else "ko"
        translated = archive_document(original["id"] + "-" + language)
        translated.update(series="daily-research", language=language, translation_of=original["id"],
                          translation_date="2026-12-19")
        return original, translated

    def test_drb_pair_stages_two_native_pdfs_but_lists_one_issue_and_real_language_actions(self) -> None:
        original, translated = self.drb_pair()
        other = archive_document("2026-12-17-daily-quantum-brief")
        self.registry([original, translated, other])
        translated_bytes = PDF_BYTES + b"\n% Separate reviewed English edition\n"
        (self.archive / translated["file"]).write_bytes(translated_bytes)
        published = self.publish()
        self.assertEqual(len(published), 3)
        self.assertTrue(all("pdf_variants" not in row for row in published))
        self.assertEqual((self.site / "archive" / original["file"]).read_bytes(), PDF_BYTES)
        self.assertEqual((self.site / "archive" / translated["file"]).read_bytes(), translated_bytes)
        native = next(row for row in published if row["id"] == original["id"])
        self.assertEqual(native["sha256"], hashlib.sha256(PDF_BYTES).hexdigest())
        self.assertEqual(native["date"], "2026-12-17")
        manifest = json.loads((self.site / "archive-manifest.json").read_text())
        self.assertEqual(len(manifest["documents"]), 3)
        self.assertTrue(all("pdf_variants" not in row for row in manifest["documents"]))
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page = (self.site / "archive" / relative).read_text()
                self.assertEqual(page.count('class="document-card"'), 2)
                self.assertEqual(page.count('data-document-id="' + original["id"] + '"'), 1)
                self.assertNotIn('data-document-id="' + translated["id"] + '"', page)
                parser = NavigationParser(); parser.feed(page)
                pair_links = [row for row in parser.anchors if row.get("hreflang") in {"ko", "en"}
                              and "/files/" in row.get("href", "")]
                self.assertEqual([row["hreflang"] for row in pair_links], [language, language,
                                 "en" if language == "ko" else "ko", "en" if language == "ko" else "ko"])
                self.assertTrue(all(row.get("href", "").endswith(".pdf") for row in pair_links))
                self.assertEqual(sum("download" in row for row in pair_links), 2)
                briefings = (self.site / "briefings" / relative).read_text()
                self.assertEqual(briefings.count('class="briefing-row"'), 2)
                self.assertNotIn('data-id="' + translated["id"] + '"', briefings)
                self.assertIn("3 PDF", page)
        old_calendar = json.loads((self.site / "assets/briefing-calendar-v1.json").read_text())
        new_calendar = json.loads((self.site / "assets/briefing-calendar-v2.json").read_text())
        self.assertEqual(len(old_calendar["document_columns"]), 12)
        self.assertEqual(new_calendar["document_columns"], old_calendar["document_columns"])
        self.assertNotIn(translated["id"], old_calendar["document_columns"]["id"])
        self.assertEqual(new_calendar["pdf_pairs"], [{"id": original["id"],
                         "ko": "archive/" + original["file"], "en": "archive/" + translated["file"]}])
        self.assertEqual(validate_archive(self.site), [])

    def test_english_native_drb_keeps_original_identity_when_korean_arrives(self) -> None:
        original, translated = self.drb_pair("en")
        self.registry([original, translated])
        published = self.publish()
        self.assertEqual({row["id"] for row in published}, {original["id"], translated["id"]})
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            page = (self.site / "archive" / relative).read_text()
            self.assertEqual(page.count('class="document-card"'), 1)
            parser = NavigationParser(); parser.feed(page)
            links = [row for row in parser.anchors if row.get("hreflang") in {"ko", "en"}
                     and "/files/" in row.get("href", "")]
            self.assertEqual(links[0]["hreflang"], language)
            first_id = original["id"] if language == "en" else translated["id"]
            self.assertTrue(links[0]["href"].endswith("/" + first_id + ".pdf"))
            self.assertIn('data-document-id="' + original["id"] + '"', page)
        self.assertEqual(validate_archive(self.site), [])

    def test_pair_collapse_uses_logical_pagination_but_physical_pdf_allowlist(self) -> None:
        from scripts.listing_pagination import generated_paths
        original, translated = self.drb_pair()
        others = [archive_document(f"2026-12-{day:02d}-daily-quantum-brief") for day in range(1, 12)]
        self.registry([original, translated, *others])
        self.publish()
        self.assertEqual(len(list((self.site / "archive/files").glob("*.pdf"))), 13)
        for language in ("", "en/"):
            archive = (self.site / "archive" / language / "index.html").read_text()
            briefings = (self.site / "briefings" / language / "index.html").read_text()
            self.assertEqual(archive.count('class="document-card"'), 12)
            self.assertEqual(briefings.count('class="briefing-row"'), 12)
            self.assertFalse((self.site / "archive" / language / "page/2/index.html").exists())
            self.assertFalse((self.site / "briefings" / language / "page/2/index.html").exists())
        self.assertFalse(any("page/2" in path for path in generated_paths(self.site)))
        self.assertEqual(validate_archive(self.site), [])

    def test_pair_validator_requires_both_language_links_and_both_physical_hashes(self) -> None:
        original, translated = self.drb_pair()
        self.registry([original, translated])
        self.publish()
        page_path = self.site / "archive/en/index.html"
        before = page_path.read_text()
        page_path.write_text(before.replace("archive/" + translated["file"], "archive/" + original["file"]))
        errors = validate_archive(self.site)
        self.assertTrue(any("archive PDF language absent" in error and translated["id"] in error for error in errors))
        page_path.write_text(before)
        (self.site / "archive" / translated["file"]).write_bytes(PDF_BYTES.replace(b"Catalog", b"Xatalog"))
        self.assertTrue(any("archive PDF checksum mismatch" in error and translated["id"] in error
                            for error in validate_archive(self.site)))

    def test_publication_copies_only_registered_files_and_escapes_display_text(self) -> None:
        document = archive_document()
        self.registry([document])
        (self.archive / "files" / "private-unlisted.pdf").write_bytes(b"private unregistered PDF")
        (self.archive / "intake.json").write_text('{"mail_id":"private"}', encoding="utf-8")

        published = self.publish()

        expected = {"index.html", "en/index.html", f"files/{document['id']}.pdf"}
        actual = {
            path.relative_to(self.site / "archive").as_posix()
            for path in (self.site / "archive").rglob("*")
            if path.is_file()
        }
        self.assertEqual(actual, expected)
        self.assertEqual(len(published), 1)
        self.assertNotIn("file", published[0])
        self.assertNotIn("public_reviewed", published[0])
        serialized = (self.site / "archive-manifest.json").read_text(encoding="utf-8")
        self.assertNotIn("private", serialized)
        self.assertNotIn(str(self.root), serialized)
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page = (self.site / "archive" / relative).read_text(encoding="utf-8")
                self.assertNotIn("<b>", page)
                self.assertNotIn("<script>alert(1)</script>", page)
                self.assertIn("&lt;b&gt;", page)
                self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
                self.assertIn("&amp;", page)
                self.assertIn("&quot;", page)
                self.assertIn(f'<html lang="{language}">', page)
        self.assertEqual(validate_archive(self.site), [])

    def test_bilingual_catalog_metadata_and_direct_pdf_links_resolve(self) -> None:
        translated = archive_document()
        untranslated = archive_document("2026-10-09-weekly-review")
        untranslated.update(series="weekly-review", title="주간 연구 리뷰", summary="주간 연구 결과를 정리합니다.")
        del untranslated["title_en"]
        del untranslated["summary_en"]
        self.registry([untranslated, translated])
        published = self.publish()

        self.assertEqual(published[0]["href"], f"archive/files/{translated['id']}.pdf")
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page_path = self.site / "archive" / relative
                page = page_path.read_text(encoding="utf-8")
                parser = LinkParser()
                parser.feed(page)
                canonical = next(link["href"] for link in parser.links if link.get("rel") == "canonical")
                self.assertEqual(canonical, BASE_URL + "archive/" + ("en/" if language == "en" else ""))
                alternates = {link.get("hreflang"): link["href"] for link in parser.links if link.get("rel") == "alternate"}
                self.assertEqual(alternates, {"ko": BASE_URL + "archive/", "en": BASE_URL + "archive/en/", "x-default": BASE_URL + "archive/"})
                pdf_links = [link for link in parser.links if str(link.get("href", "")).endswith(".pdf")]
                self.assertEqual(len(pdf_links), 6)
                self.assertEqual(sum("download" in link for link in pdf_links), 2)
                for link in pdf_links:
                    target = (page_path.parent / str(link["href"])).resolve()
                    self.assertTrue(target.is_relative_to(self.site))
                    self.assertEqual(target.read_bytes(), PDF_BYTES)
        english = (self.site / "archive/en/index.html").read_text(encoding="utf-8")
        self.assertIn('<h2 lang="en">', english)
        self.assertIn('<h2 lang="ko">', english)
        self.assertIn("Korean PDF", english)

    def test_manifest_hashes_and_output_are_stable_across_identical_builds(self) -> None:
        self.registry([archive_document("2026-10-09-weekly-review"), archive_document()])
        first = self.publish()
        before = {
            path.relative_to(self.site).as_posix(): path.read_bytes()
            for path in self.site.rglob("*")
            if path.is_file()
        }

        second = self.publish()

        after = {
            path.relative_to(self.site).as_posix(): path.read_bytes()
            for path in self.site.rglob("*")
            if path.is_file()
        }
        self.assertEqual(second, first)
        self.assertEqual(after, before)
        for document in second:
            payload = (self.site / document["href"]).read_bytes()
            self.assertEqual(document["sha256"], hashlib.sha256(payload).hexdigest())
            self.assertEqual(document["size_bytes"], len(payload))

    def test_rebuild_removes_stale_generated_documents_and_unlisted_files(self) -> None:
        older = archive_document("2026-10-09-weekly-review")
        current = archive_document()
        self.registry([older, current])
        self.publish()
        (self.site / "archive/files/unlisted.pdf").write_bytes(PDF_BYTES)
        (self.site / "archive/obsolete").mkdir()
        (self.site / "archive/obsolete/internal.txt").write_text("old private output", encoding="utf-8")
        self.registry([current])

        self.publish()

        self.assertFalse((self.site / f"archive/files/{older['id']}.pdf").exists())
        self.assertFalse((self.site / "archive/files/unlisted.pdf").exists())
        self.assertFalse((self.site / "archive/obsolete").exists())
        self.assertEqual(validate_archive(self.site), [])

    def test_checksum_validator_detects_same_size_pdf_corruption(self) -> None:
        self.registry([archive_document()])
        published = self.publish()
        path = self.site / published[0]["href"]
        path.write_bytes(PDF_BYTES.replace(b"Catalog", b"Corrupt"))

        errors = validate_archive(self.site)

        self.assertTrue(any("checksum mismatch" in error for error in errors), errors)

    def test_external_book_links_are_searchable_bilingual_and_never_publish_private_pdf(self) -> None:
        from test_external_resources import resource
        document = archive_document()
        self.registry([document])
        item = resource()
        item["title"] = 'Quantum Algorithms <First Principles> & "Derivations"'
        (self.archive / "external-resources.json").write_text(json.dumps({"version": 1, "resources": [item]}), encoding="utf-8")
        (self.archive / "private").mkdir()
        private_payload = b"%PDF-1.7\nprivate copyrighted book contents"
        (self.archive / "private/book.pdf").write_bytes(private_payload)

        published = self.publish()

        self.assertEqual(len(published), 1)
        self.assertEqual((self.site / published[0]["href"]).read_bytes(), PDF_BYTES)
        manifest = json.loads((self.site / "archive-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["documents"], published)
        self.assertEqual(manifest["external_resources"], [{key: value for key, value in item.items() if key != "public_reviewed"}])
        for relative in ("index.html", "en/index.html"):
            page = (self.site / "archive" / relative).read_text(encoding="utf-8")
            start = page.index(f'<article id="{item["id"]}"')
            card = page[start:page.index("</article>", start)]
            parser = LinkParser()
            parser.feed(card)
            self.assertEqual({link["href"] for link in parser.links}, {item["author_url"], item["book_url"]})
            self.assertFalse(any("download" in link for link in parser.links))
            self.assertIn('data-series="external-book"', card)
            self.assertIn("Muhammad Faryad", card)
            self.assertIn("&lt;First Principles&gt; &amp; &quot;Derivations&quot;", card)
            self.assertIn('<h2 lang="en">', card)
            self.assertNotIn(f"files/{item['id']}.pdf", page)
        for path in self.site.rglob("*"):
            if path.is_file():
                self.assertNotIn(private_payload, path.read_bytes())
        self.assertEqual(validate_archive(self.site), [])
        english = self.site / "archive/en/index.html"
        english.write_text(english.read_text(encoding="utf-8").replace(item["author_url"] + '"', 'https://example.com/"'), encoding="utf-8")
        self.assertTrue(any("external book link absent" in error for error in validate_archive(self.site)))

    def test_invalid_external_registry_does_not_replace_published_archive(self) -> None:
        from test_external_resources import resource
        self.registry([archive_document()])
        self.publish()
        before = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        item = resource()
        item["book_url"] += "?token=private"
        (self.archive / "external-resources.json").write_text(json.dumps({"version": 1, "resources": [item]}), encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "HTTPS"):
            self.publish()

        self.assertEqual({path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}, before)

    def test_failed_page_render_does_not_replace_existing_archive(self) -> None:
        self.registry([archive_document()])
        self.publish()
        before = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}

        with self.assertRaisesRegex(RuntimeError, "render failed"):
            publish_archive(self.archive, self.site, BASE_URL, lambda text, prefix: (_ for _ in ()).throw(RuntimeError("render failed")))

        after = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def lecture_fixture(self) -> tuple[dict, dict, Path]:
        document = archive_document("2026-10-20-quantum-machine-learning-lecture-notes-ko")
        document.update(series="lecture-notes", title="양자 머신러닝 자율학습", title_en="Quantum machine learning self-study")
        source = self.root / "src" / "dist"
        (source / "labs").mkdir(parents=True)
        (source / "index.html").write_text(
            '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<title>양자 머신러닝 자율학습</title><link rel="stylesheet" href="notes.css">'
            '</head><body><aside class="sidebar"><div class="brand">QUANTUM MACHINE LEARNING</div>'
            '<h2>양자 머신러닝 자율학습</h2></aside><main class="workspace"><h1>양자 머신러닝 자율학습</h1>'
            '<section id="doc-study-guide"><h2>학습 안내</h2></section>'
            '<a href="notes.pdf">통합 PDF</a><a href="labs/demo.py">실습 코드</a>'
            '</main></body></html>',
            encoding="utf-8",
        )
        (source / "notes.css").write_text("main { max-width: 70ch; }\n", encoding="utf-8")
        (source / "notes.pdf").write_bytes(PDF_BYTES)
        (source / "labs/demo.py").write_text('print("educational lab")\n', encoding="utf-8")
        bundle = {
            document["id"]: {
                "source": str(source),
                "href": "lectures/quantum-machine-learning/",
                "files": ("index.html", "notes.css", "notes.pdf", "labs/demo.py"),
            }
        }
        return document, bundle, source

    def test_lecture_publication_copies_reviewed_allowlist_and_adds_public_navigation(self) -> None:
        document, bundles, source = self.lecture_fixture()
        self.registry([document])
        (source / "private-intake.json").write_text('{"private": "intake"}', encoding="utf-8")
        (source / "labs/private.env").write_text("PRIVATE_EXAMPLE=do-not-publish\n", encoding="utf-8")

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            published = self.publish()
            self.assertEqual(validate_archive(self.site), [])

        lecture_dir = self.site / "lectures/quantum-machine-learning"
        self.assertEqual(
            {path.relative_to(lecture_dir).as_posix() for path in lecture_dir.rglob("*") if path.is_file()},
            set(bundles[document["id"]]["files"]),
        )
        self.assertEqual((lecture_dir / "notes.pdf").read_bytes(), PDF_BYTES)
        self.assertEqual((lecture_dir / "labs/demo.py").read_bytes(), (source / "labs/demo.py").read_bytes())
        self.assertEqual(published[0]["study_href"], "lectures/quantum-machine-learning/")
        self.assertEqual(set(published[0]["study_assets"]), set(bundles[document["id"]]["files"]))
        for relative, digest in published[0]["study_assets"].items():
            self.assertEqual(hashlib.sha256((lecture_dir / relative).read_bytes()).hexdigest(), digest)
        serialized = (self.site / "archive-manifest.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), serialized)
        self.assertNotIn('"source":', serialized)
        self.assertNotIn("private-intake", serialized)

        study_page = (lecture_dir / "index.html").read_text(encoding="utf-8")
        links = LinkParser()
        links.feed(study_page)
        canonical = [link["href"] for link in links.links if link.get("rel") == "canonical"]
        self.assertEqual(canonical, [BASE_URL + "lectures/quantum-machine-learning/"])
        self.assertEqual(links.metadata.get("og:url"), canonical[0])
        self.assertEqual(links.metadata.get("og:title"), document["title"])
        self.assertIn(links.metadata.get("og:type"), {"article", "website"})
        return_links = [link for link in links.links if str(link.get("href", "")).rstrip("/") in {
            BASE_URL.rstrip("/"), "../..", "../../index.html", "../../lectures"
        }]
        self.assertTrue(return_links, "Lecture page needs a link back to the Tech Review hub or lecture catalog")
        self.assertIn('href="../../lectures/"', study_page)
        self.assertNotIn('href="../../archive/?series=lecture-notes"', study_page)

        for relative, study_href, study_label in (
            ("index.html", "../lectures/quantum-machine-learning/", "강의 노트 읽기"),
            ("en/index.html", "../../lectures/quantum-machine-learning/", "Korean study notes"),
        ):
            with self.subTest(catalog=relative):
                page_path = self.site / "archive" / relative
                page = page_path.read_text(encoding="utf-8")
                parser = LinkParser()
                parser.feed(page)
                study_links = [link for link in parser.links if link.get("href") == study_href]
                self.assertEqual(len(study_links), 2, "Title and explicit study action should open the HTML notes")
                self.assertTrue((page_path.parent / study_href / "index.html").resolve().is_file())
                self.assertIn(study_label, page)
                pdf_links = [link for link in parser.links if str(link.get("href", "")).endswith(".pdf")]
                self.assertEqual(len(pdf_links), 2, "PDF open and download should remain available")
                self.assertEqual(sum("download" in link for link in pdf_links), 1)

    def test_unregistered_lecture_bundle_is_not_published_or_required(self) -> None:
        document, bundles, source = self.lecture_fixture()
        self.registry([archive_document()])
        bundles[document["id"]]["source"] = str(source / "not-present")

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            published = self.publish()
            self.assertEqual(validate_archive(self.site), [])

        self.assertTrue(all("study_href" not in document for document in published))
        self.assertFalse((self.site / "lectures/quantum-machine-learning").exists())

    def supplement_fixture(self):
        parent, bundles, source = self.lecture_fixture()
        spec = bundles[parent["id"]]
        spec.update(chapter_pages=True, supplement_registry="supplement-registry.json",
                    start_anchor="doc-study-guide", navigation=(("doc-study-guide", "학습 안내"),))
        (source / "index.html").write_text(
            '<!doctype html><html><head><title>Original course</title></head><body><aside class="sidebar"></aside><main>'
            '<section id="front-cover" class="cover"><h1>Original course</h1></section>'
            '<section class="document" id="doc-study-guide" data-source="study-guide.md"><h1>Study guide</h1><p>Original text and formula.</p></section>'
            '<section class="document" id="doc-second" data-source="second.md"><h1>Second</h1><p>Unchanged second section.</p></section>'
            '</main></body></html>')
        child = archive_document("2026-11-10-faryad-qml-supplement-ko-v1")
        child.update(series="lecture-notes", title="보충 강의", title_en="Supplement")
        self.registry([parent, child])
        child_bytes = PDF_BYTES + b"% distinct supplement\n"
        (self.archive / child["file"]).write_bytes(child_bytes)
        href = "supplements/faryad-qml-v1/"
        names = ("supplement-registry.json", href + "index.html", href + "style.css", href + "supplement.pdf", href + "resources.zip", href + "notebook-catalog.csv")
        spec["files"] += names
        for name in names[1:]:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(child_bytes if name.endswith(".pdf") else b"Reviewed supplementary resource")
        registry = {"version": 1, "parent_id": parent["id"], "supplements": [{
            "document_id": child["id"], "href": href, "pdf": href + "supplement.pdf",
            "summary": "기존 강의를 보충하는 실습 자료입니다.", "summary_en": "Supplementary practice for this course.",
            "sha256": hashlib.sha256(child_bytes).hexdigest(), "related_chapters": ["study-guide.html"]}]}
        (source / spec["supplement_registry"]).write_text(json.dumps(registry))
        return parent, child, bundles, source, registry

    def test_supplement_has_distinct_reader_but_remains_under_unchanged_parent_course(self):
        parent, child, bundles, source, registry = self.supplement_fixture()
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            published = self.publish()
            self.assertEqual(validate_archive(self.site), [])
        root = self.site / bundles[parent["id"]]["href"]
        primary = next(doc for doc in published if doc["id"] == parent["id"])
        extra = next(doc for doc in published if doc["id"] == child["id"])
        self.assertEqual(primary["date"], parent["date"])
        self.assertEqual(primary["title"], parent["title"])
        self.assertNotIn("study_href", extra)
        self.assertEqual(primary["study_supplements"][0]["document_id"], child["id"])
        self.assertEqual((root / "notes.pdf").read_bytes(), PDF_BYTES)
        self.assertNotEqual((root / registry["supplements"][0]["pdf"]).read_bytes(), PDF_BYTES)
        self.assertIn('id="course-supplements"', (root / "index.html").read_text())
        self.assertIn('class="document qml-related-supplements"', (root / "study-guide.html").read_text())
        self.assertNotIn('class="document qml-related-supplements"', (root / "second.html").read_text())
        for language, path in (("ko", "index.html"), ("en", "en/index.html")):
            catalog = (self.site / "lectures" / path).read_text()
            self.assertEqual(catalog.count('class="lecture-card'), 1)
            self.assertIn('data-lecture-supplement="' + child["id"] + '"', catalog)
            self.assertIn("reader/?id=" + child["id"], catalog)
            self.assertIn(child["file"], catalog)
            self.assertIn("1 resources · 2 PDFs" if language == "en" else "1개 자료 · PDF 2편", catalog)

    def test_invalid_supplement_relation_path_hash_or_chapter_does_not_replace_publication(self):
        parent, child, bundles, source, registry = self.supplement_fixture()
        target = source / "supplement-registry.json"
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
            original = (self.site / "archive-manifest.json").read_bytes()
            variants = [("href", "../private/"), ("pdf", "notes.pdf"), ("sha256", "0" * 64),
                        ("document_id", parent["id"]), ("related_chapters", ["nonexistent.html"])]
            for key, value in variants:
                with self.subTest(key=key):
                    changed = json.loads(json.dumps(registry))
                    changed["supplements"][0][key] = value
                    target.write_text(json.dumps(changed))
                    with self.assertRaises(ValueError):
                        self.publish()
                    self.assertEqual((self.site / "archive-manifest.json").read_bytes(), original)

    def test_supplement_pdf_hash_is_rechecked_even_if_parent_asset_manifest_is_forged(self):
        parent, child, bundles, source, registry = self.supplement_fixture()
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
            manifest_path = self.site / "archive-manifest.json"
            manifest = json.loads(manifest_path.read_text())
            primary = next(doc for doc in manifest["documents"] if doc["id"] == parent["id"])
            name = registry["supplements"][0]["pdf"]
            data = PDF_BYTES + b"% modified public supplement\n"
            (self.site / primary["study_href"] / name).write_bytes(data)
            primary["study_assets"][name] = hashlib.sha256(data).hexdigest()
            manifest_path.write_text(json.dumps(manifest))
            self.assertTrue(any("invalid lecture supplement registry" in e for e in validate_archive(self.site)))

    def classiq_fixture(self) -> tuple[dict, dict, Path]:
        document = archive_document("2026-10-22-classiq-talk-series-notes-ko")
        document.update(series="lecture-notes", title="Classiq 최근 토크시리즈 상세 학습 노트",
                        title_en="Classiq replay study notes", summary="네 회의 다시보기와 질문·그림 해설.")
        spec = dict(archive_site.LECTURE_BUNDLES[document["id"]])
        source = self.root / "classiq" / "dist"
        for name in spec["files"]:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(PDF_BYTES if name == "notes.pdf" else f"Reviewed public asset: {name}".encode())
        (source / "index.html").write_text(
            '<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>Classiq</title></head>'
            '<body><aside class="sidebar"></aside><main>'
            + ''.join(f'<section id="chapter-{i}"><h1>Chapter {i}</h1></section>' for i in range(9))
            + '<a href="notes.pdf">PDF</a></main></body></html>', encoding="utf-8")
        spec["source"] = str(source)
        return document, {document["id"]: spec}, source

    def test_classiq_bundle_publishes_only_illustrated_allowlist_with_consistent_metadata(self) -> None:
        document, bundles, source = self.classiq_fixture()
        self.registry([document])
        (source / "research").mkdir()
        (source / "research/replay-transcript.txt").write_text("PRIVATE_TRANSCRIPT", encoding="utf-8")
        (source / "figures/screens/unreviewed.png").write_bytes(b"PRIVATE_UNREVIEWED_SCREEN")
        (source.parent / "private-intake.json").write_text("PRIVATE_MAIL_METADATA", encoding="utf-8")

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            published = self.publish()
            self.assertEqual(validate_archive(self.site), [])

        spec = bundles[document["id"]]
        destination = self.site / spec["href"]
        actual = {path.relative_to(destination).as_posix() for path in destination.rglob("*") if path.is_file()}
        self.assertEqual(actual, set(spec["files"]))
        self.assertEqual(len(actual), 26)
        self.assertEqual(len([name for name in actual if name.startswith("figures/concepts/")]), 6)
        self.assertEqual(len([name for name in actual if name.startswith("figures/screens/")]), 13)
        page = (destination / "index.html").read_text(encoding="utf-8")
        parser = NavigationParser()
        parser.feed(page)
        canonical = [link["href"] for link in parser.links if link.get("rel") == "canonical"]
        self.assertEqual(canonical, [BASE_URL + spec["href"]])
        self.assertEqual(parser.metadata["og:url"], canonical[0])
        self.assertEqual(parser.metadata["og:title"], document["title"])
        self.assertEqual(parser.metadata["og:description"], document["summary"])
        self.assertEqual((destination / "notes.pdf").read_bytes(), (self.site / published[0]["href"]).read_bytes())
        self.assertIn("2026-10-22 · OpenAI Codex의 root", page)
        self.assertIn("publish_audit가 공개 자산과 아카이브 연결을 독립 검토", page)
        self.assertIn("독립 보충 해설과 손계산은 원발표와 구분", page)
        self.assertNotIn("2026-10-20", page)
        self.assertNotIn("doc-labs-readme", page)
        for anchor in parser.anchors:
            href = str(anchor.get("href", ""))
            if href.startswith("#"):
                self.assertIn(f'id="{href[1:]}"', page)
        public_manifest = (self.site / "archive-manifest.json").read_text(encoding="utf-8")
        for private in (str(self.root), "PRIVATE_", "research/", "unreviewed.png", "private-intake"):
            self.assertNotIn(private, public_manifest)

    def test_classiq_qae_course_keeps_series_identity_while_latest_pdf_advances(self) -> None:
        topic = Path(__file__).resolve().parents[1] / "2026-11-05_classiq-qae-onboarding"
        documents = json.loads((topic / "reports/archive-entries.json").read_text(encoding="utf-8"))
        latest_id = "2026-11-05-classiq-qae-l003-notes-ko"
        spec = dict(archive_site.LECTURE_BUNDLES[latest_id])
        source = self.root / "qae-course/dist"
        for name in spec["files"]:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(PDF_BYTES if name.endswith(".pdf") else (topic / "dist" / name).read_bytes())
        registry_path = source / spec["unit_registry"]
        fixture_registry = json.loads(registry_path.read_text(encoding="utf-8"))
        expected_units = [f"L{number:03d}" for number in range(1, len(fixture_registry["units"]) + 1)]
        self.assertEqual([unit["id"] for unit in fixture_registry["units"]], expected_units)
        self.assertEqual(expected_units[:5], ["L001", "L002", "L003", "L004", "L005"])
        expected_count = len(expected_units)
        expected_latest_date = max(unit["date"] for unit in fixture_registry["units"])
        latest_pdf_id = next(u["archive_id"] for u in fixture_registry["units"] if u["id"] == fixture_registry["latest_unit"])
        latest_bytes = PDF_BYTES + b"% latest lecture, distinct from the stable series anchor\n"
        translated_payloads = {}
        for unit in fixture_registry["units"]:
            payload = latest_bytes if unit["archive_id"] == latest_pdf_id else PDF_BYTES
            (source / unit["pdf"]).write_bytes(payload)
            unit["sha256"] = hashlib.sha256(payload).hexdigest()
            for translated in unit.get("translations", []):
                payload = PDF_BYTES + ("% English translation: " + translated["archive_id"] + "\n").encode("ascii")
                translated_payloads[translated["archive_id"]] = payload
                (source / translated["pdf"]).write_bytes(payload)
                translated["sha256"] = hashlib.sha256(payload).hexdigest()
        (source / "notes.pdf").write_bytes(latest_bytes)
        registry_path.write_text(json.dumps(fixture_registry), encoding="utf-8")
        (source / "private-intake.json").write_text("PRIVATE_MAIL_METADATA")
        spec["source"] = str(source)
        self.registry(documents)
        (self.archive / next(d["file"] for d in documents if d["id"] == latest_pdf_id)).write_bytes(latest_bytes)
        for document in documents:
            if document["id"] in translated_payloads:
                (self.archive / document["file"]).write_bytes(translated_payloads[document["id"]])
        with patch.dict(archive_site.LECTURE_BUNDLES, {latest_id: spec}, clear=True):
            published = self.publish()
            self.assertEqual(validate_archive(self.site), [])
        destination = self.site / spec["href"]
        self.assertEqual({p.relative_to(destination).as_posix() for p in destination.rglob("*") if p.is_file()}, set(spec["files"]))
        self.assertEqual((destination / "notes.pdf").read_bytes(), latest_bytes)
        self.assertEqual((self.archive / next(d["file"] for d in documents if d["id"] == latest_id)).read_bytes(), PDF_BYTES)
        page = (destination / "index.html").read_text(encoding="utf-8")
        english = (destination / "en/index.html").read_text(encoding="utf-8")
        for document in documents:
            self.assertIn("../reader/?id=" + document["id"], page)
            self.assertIn("../../reader/?id=" + document["id"], english)
            self.assertTrue((destination / Path(document["file"]).name).is_file())
            if document["id"] in translated_payloads:
                self.assertEqual((destination / Path(document["file"]).name).read_bytes(), translated_payloads[document["id"]])
                translated = next(d for d in published if d["id"] == document["id"])
                self.assertEqual(translated["sha256"], hashlib.sha256(translated_payloads[document["id"]]).hexdigest())
                for html, reader_path in ((page, "../reader/"), (english, "../../reader/")):
                    links = NavigationParser()
                    links.feed(html)
                    readers = [urlsplit(a["href"]) for a in links.anchors
                               if parse_qs(urlsplit(a["href"]).query).get("id") == [document["id"]]]
                    self.assertTrue(readers)
                    for url in readers:
                        self.assertEqual(url.path, reader_path)
                        self.assertEqual(parse_qs(url.query).get("lang"), ["en"])
        self.assertEqual(sum(bool(d.get("study_href")) for d in published), 1)
        registry = json.loads((destination / "unit-registry.json").read_text(encoding="utf-8"))
        self.assertEqual([u["id"] for u in registry["units"]], expected_units)
        anchor = next(d for d in published if d["id"] == latest_id)
        self.assertEqual(anchor["study_href"], "lectures/classiq-qae-onboarding/")
        self.assertEqual(anchor["study_series"]["latest_date"], expected_latest_date)
        self.assertNotIn("study_href", next(d for d in published if d["id"] == latest_pdf_id))
        self.assertFalse(registry["official_Classiq_course"])
        self.assertFalse(registry["source_zip_available"])
        self.assertFalse(registry["original_validation_suite_independently_rerun"])
        self.assertEqual(registry["planned_next"]["status"], "planned-not-published")
        self.assertNotIn("PRIVATE_MAIL_METADATA", page + english)
        self.assertNotIn('class="equation"', page + english)
        self.assertNotIn('role="math"', page + english)
        for lang, relative in (("ko", "index.html"), ("en", "en/index.html")):
            catalog = (self.site / "lectures" / relative).read_text(encoding="utf-8")
            self.assertEqual(catalog.count('class="lecture-card'), 1)
            self.assertEqual(catalog.count('data-lecture-unit='), expected_count)
            self.assertIn('data-lecture-series="classiq-qae-onboarding"', catalog)
            self.assertIn(f"1 resources · {len(documents)} PDFs" if lang == "en" else f"1개 자료 · PDF {len(documents)}편", catalog)
            self.assertNotIn("Online notes" if lang == "en" else "온라인 노트", catalog)
            for previous, following in zip(expected_units, expected_units[1:]):
                self.assertLess(catalog.index(f'data-lecture-unit="{previous}"'), catalog.index(f'data-lecture-unit="{following}"'))
            for document in documents:
                self.assertIn("reader/?id=" + document["id"], catalog)
                self.assertIn(document["file"], catalog)
            parser = NavigationParser()
            parser.feed(catalog)
            current = next(a for a in parser.anchors if a.get("aria-current") == "page")
            self.assertEqual(current["text"], "Lecture notes1" if lang == "en" else "렉처 노트1")
        teaser = archive_site.render_learning_teaser(published)
        self.assertIn(fixture_registry["title"], teaser)
        self.assertIn("1개 자료", teaser)
        broken_registry = json.loads(json.dumps(fixture_registry))
        broken_registry["units"][-1]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "registry hash"):
            archive_site.series_latest_pdf(source, broken_registry)
        for unit in fixture_registry["units"]:
            for index, translated in enumerate(unit.get("translations", [])):
                broken_registry = json.loads(json.dumps(fixture_registry))
                broken_unit = next(row for row in broken_registry["units"] if row["id"] == unit["id"])
                broken_unit["translations"][index]["sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "registry hash"):
                    archive_site.series_latest_pdf(source, broken_registry)

    def test_pdf_focused_catalog_retains_reader_and_source_without_duplicate_online_action(self) -> None:
        document = archive_document("2026-11-04-quantum-computing-applications-lecture-notes-ko")
        document.update(series="lecture-notes", href="archive/files/applications.pdf",
                        study_href="lectures/quantum-computing-applications/")
        for language in ("ko", "en"):
            page = archive_site.render_lectures([document], BASE_URL, language)
            self.assertNotIn("Online notes" if language == "en" else "온라인 노트", page)
            self.assertIn("reader/?id=" + document["id"], page)
            self.assertIn("archive/files/applications.pdf", page)
            self.assertIn("PDF lecture notes" if language == "en" else "PDF 강의 노트", page)

    def test_classiq_catalog_uses_real_chapters_and_describes_illustrated_notes(self) -> None:
        document, bundles, _source = self.classiq_fixture()
        self.registry([document])
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                path = self.site / "lectures" / relative
                page = path.read_text(encoding="utf-8")
                parser = NavigationParser()
                parser.feed(page)
                for metric in (["4 replays", "61-page PDF", "19 figures"] if language == "en" else ["다시보기 4회", "PDF 61쪽", "그림 19개"]):
                    self.assertIn(metric, page)
                primary = next(anchor for anchor in parser.anchors if "lecture-primary" in anchor.get("class", "").split())
                primary_url = urlsplit(primary["href"])
                self.assertEqual(parse_qs(primary_url.query)["id"], [document["id"]])
                self.assertEqual((path.parent / primary_url.path / "index.html").resolve(), self.site / "lectures/reader/index.html")
                chapter_links = [anchor for anchor in parser.anchors if urlsplit(anchor.get("href", "")).fragment.startswith("chapter-")]
                self.assertEqual({urlsplit(anchor["href"]).fragment for anchor in chapter_links},
                                 {"chapter-0", "chapter-1", "chapter-2", "chapter-3", "chapter-4", "chapter-7"})
                for anchor in chapter_links:
                    url = urlsplit(anchor["href"])
                    target = (path.parent / url.path / "index.html").resolve()
                    self.assertEqual(target, self.site / "lectures/classiq-talk-series/index.html")
                    self.assertIn(f'id="{url.fragment}"', target.read_text(encoding="utf-8"))
                self.assertNotIn("doc-study-guide", page)
                self.assertNotIn("Online notes + labs" if language == "en" else "온라인 노트 · 실습", page)

    def test_missing_custom_lecture_anchor_rejects_build_before_replacing_output(self) -> None:
        self.registry([archive_document()])
        self.publish()
        before = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        document, bundles, source = self.classiq_fixture()
        self.registry([document])
        index = source / "index.html"
        index.write_text(index.read_text(encoding="utf-8").replace('id="chapter-7"', 'id="missing-chapter"'), encoding="utf-8")
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            with self.assertRaisesRegex(ValueError, "Missing lecture navigation anchor: chapter-7"):
                self.publish()
        after = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def test_lecture_pdf_mismatch_rejects_build_without_replacing_published_archive(self) -> None:
        self.registry([archive_document()])
        self.publish()
        before = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        document, bundles, source = self.lecture_fixture()
        self.registry([document])
        (source / "notes.pdf").write_bytes(PDF_BYTES + b"\n%different edition\n")

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            with self.assertRaisesRegex(ValueError, "(?i)pdf|mismatch|differ"):
                self.publish()

        after = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in self.site.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def test_lecture_validator_rejects_extra_output_and_pdf_tampering(self) -> None:
        document, bundles, _source = self.lecture_fixture()
        self.registry([document])
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
            lecture_dir = self.site / "lectures/quantum-machine-learning"
            extra = lecture_dir / "private-support.txt"
            extra.write_text("not approved for publication", encoding="utf-8")
            errors = validate_archive(self.site)
            self.assertTrue(errors, "Unlisted lecture output must fail validation")
            self.assertTrue(any("private-support.txt" in error or "allowlist" in error for error in errors), errors)
            extra.unlink()
            (lecture_dir / "notes.pdf").write_bytes(PDF_BYTES.replace(b"Catalog", b"Corrupt"))
            errors = validate_archive(self.site)
            self.assertTrue(any("pdf" in error.lower() or "checksum" in error.lower() or "mismatch" in error.lower() for error in errors), errors)

    def test_lecture_asset_hashes_detect_same_size_script_corruption(self) -> None:
        document, bundles, _source = self.lecture_fixture()
        self.registry([document])
        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
            script = self.site / "lectures/quantum-machine-learning/labs/demo.py"
            script.write_bytes(script.read_bytes().replace(b"educational", b"unreviewed!"))

            errors = validate_archive(self.site)

        self.assertTrue(errors, "Same-size changes to a downloadable lab must fail validation")
        self.assertTrue(any("demo.py" in error for error in errors), errors)

    def test_missing_approved_lecture_file_rejects_publication(self) -> None:
        document, bundles, source = self.lecture_fixture()
        self.registry([document])
        (source / "labs/demo.py").unlink()

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            with self.assertRaisesRegex(ValueError, "(?i)missing|unavailable|demo.py|not.*file"):
                self.publish()

        self.assertFalse((self.site / "archive").exists())
        self.assertFalse((self.site / "lectures/quantum-machine-learning").exists())

    def test_symlink_in_approved_lecture_files_is_rejected(self) -> None:
        document, bundles, source = self.lecture_fixture()
        self.registry([document])
        outside = self.root / "private-code.py"
        outside.write_text('print("private source")\n', encoding="utf-8")
        target = source / "labs/demo.py"
        target.unlink()
        target.symlink_to(outside)

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            with self.assertRaisesRegex(ValueError, "(?i)symlink|linked"):
                self.publish()

        self.assertFalse((self.site / "archive").exists())
        self.assertFalse((self.site / "lectures/quantum-machine-learning").exists())

    def test_library_navigation_orders_learning_before_secondary_document_storage(self) -> None:
        documents = [archive_document(), {**archive_document("2026-10-16-lecture"), "series": "lecture-notes"}]
        for language, prefix in (("ko", "../"), ("en", "../../")):
            for area in ("reviews", "lectures", "briefings", "archive"):
                with self.subTest(language=language, area=area):
                    parser = NavigationParser()
                    parser.feed(archive_site.render_library_navigation(documents, area, language, prefix))
                    anchors = parser.anchors
                    self.assertEqual(len(anchors), 4)
                    self.assertTrue(anchors[0]["text"].startswith("Review hub" if language == "en" else "리뷰허브"))
                    self.assertTrue(anchors[1]["text"].startswith("Lecture notes" if language == "en" else "렉처 노트"))
                    self.assertTrue(anchors[2]["text"].startswith("Briefings" if language == "en" else "브리핑"))
                    self.assertIn("hub-utility", anchors[3].get("class", "").split())
                    self.assertNotIn("hub-utility", anchors[0].get("class", "").split())
                    self.assertNotIn("hub-utility", anchors[1].get("class", "").split())
                    self.assertNotIn("hub-utility", anchors[2].get("class", "").split())
                    self.assertEqual(anchors[1]["href"], prefix + "lectures/" + ("en/" if language == "en" else ""))
                    self.assertEqual(anchors[2]["href"], prefix + "briefings/" + ("en/" if language == "en" else ""))
                    self.assertEqual(anchors[3]["href"], prefix + "archive/" + ("en/" if language == "en" else ""))
                    current = [anchor for anchor in anchors if anchor.get("aria-current") == "page"]
                    self.assertEqual(current, [anchors[("reviews", "lectures", "briefings", "archive").index(area)]])

    def test_lecture_landing_publication_is_bilingual_and_contains_only_learning_documents(self) -> None:
        study, bundles, _source = self.lecture_fixture()
        pdf_only = archive_document("2026-10-16-condensed-matter-lecture")
        pdf_only.update(series="lecture-notes", title="응집물질 PDF 강의", title_en="Condensed matter PDF lecture")
        review = archive_document("2026-10-15-daily-research")
        review.update(title="학습 목록에 없는 일일 리뷰", title_en="Daily review outside the learning catalog")
        self.registry([review, pdf_only, study])

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()
            self.assertEqual(validate_archive(self.site), [])

        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page = (self.site / "lectures" / relative).read_text(encoding="utf-8")
                parser = NavigationParser()
                parser.feed(page)
                canonical = [link["href"] for link in parser.links if link.get("rel") == "canonical"]
                self.assertEqual(canonical, [BASE_URL + "lectures/" + ("en/" if language == "en" else "")])
                alternates = {link.get("hreflang"): link["href"] for link in parser.links if link.get("rel") == "alternate"}
                self.assertEqual(alternates, {"ko": BASE_URL + "lectures/", "en": BASE_URL + "lectures/en/", "x-default": BASE_URL + "lectures/"})
                self.assertIn(study["title_en" if language == "en" else "title"], page)
                self.assertIn(pdf_only["title_en" if language == "en" else "title"], page)
                self.assertNotIn(review["title"], page)
                self.assertNotIn(review["title_en"], page)
                for control in ("archive-search", "archive-month", "archive-sort", "collection-filters"):
                    self.assertNotIn(control, page, "The learning catalog must not inherit archive controls")
                current = [anchor for anchor in parser.anchors if anchor.get("aria-current") == "page"]
                self.assertEqual(len(current), 1)
                self.assertTrue(current[0]["text"].startswith("Lecture notes" if language == "en" else "렉처 노트"))
                self.assertIn("Korean" if language == "en" else "한국어", page)

    def test_translated_lecture_keeps_two_pdf_identities_behind_one_search_and_hub_item(self) -> None:
        from scripts.site_search import build_records

        korean = archive_document("2026-10-16-lecture-ko")
        korean.update(series="lecture-notes", title="한국어 강의")
        english = archive_document("2026-10-17-lecture-en")
        english.update(series="lecture-notes", language="en", title="English lecture", translation_of=korean["id"])
        self.registry([english, korean])
        english_pdf = PDF_BYTES.replace(b"%PDF-1.4", b"%PDF-1.5")
        (self.archive / english["file"]).write_bytes(english_pdf)
        documents = self.publish()

        self.assertEqual({document["id"] for document in documents}, {korean["id"], english["id"]})
        records = build_records(self.site)
        self.assertEqual([record["id"] for record in records], [korean["id"]])
        for edition, directory, search_key in ((korean, "lectures/", "url"), (english, "lectures/en/", "url_en")):
            with self.subTest(language=edition["language"]):
                self.assertEqual(records[0][search_key], directory + "#" + korean["id"])
                page = (self.site / directory / "index.html").read_text(encoding="utf-8")
                self.assertEqual(page.count('<article class="lecture-card"'), 1)
                self.assertIn(f'id="{korean["id"]}"', page)
                links = NavigationParser()
                links.feed(page)
                readers = {link["text"]: parse_qs(urlsplit(link["href"]).query)["id"][0]
                           for link in links.anchors if "lectures/reader/?id=" in link.get("href", "")}
                self.assertEqual(readers[edition["title"]], edition["id"])
                self.assertEqual(readers["한국어로 읽기 →"], korean["id"])
                self.assertEqual(readers["Read in English →"], english["id"])
                for version, payload in ((korean, PDF_BYTES), (english, english_pdf)):
                    path = "archive/files/" + version["id"] + ".pdf"
                    self.assertTrue(any(link.get("href", "").endswith(path) and "download" in link for link in links.anchors))
                    self.assertEqual((self.site / path).read_bytes(), payload)

    def dqe_fixture(self):
        lab = archive_document("2026-12-28-dqe-wind-bids-notes-ko")
        lab.update(series="lecture-notes", title="풍력 입찰 실습", title_en="Wind bids lab")
        spec = archive_site.LECTURE_BUNDLES[lab["id"]]
        issue = archive_document(spec["dqe_issue"])
        issue.update(series="daily-quantum-exercise", title="하루 전 입찰", title_en="Day-ahead bids",
                     summary="두 입찰을 비교한다.", summary_en="Compare two bids.")
        self.registry([lab, issue])
        (self.archive / issue["file"]).write_bytes(PDF_BYTES + b"% DQE original\n")
        registry = self.root / "publication/briefings"
        registry.mkdir(parents=True)
        (registry / f"{issue['id']}.json").write_text(json.dumps({
            "version": 1, "id": issue["id"], "updated": issue["date"], "evidence_cutoff": issue["date"],
            "ko": "editorials/ko.html", "en": "editorials/en.html"}))
        (self.root / "editorials").mkdir()
        for language in ("ko", "en"):
            (self.root / "editorials" / f"{language}.html").write_text("<p>Exercise</p>")
        source = self.root / spec["source"]
        (source / "en").mkdir(parents=True)
        for name in ("index.html", "en/index.html"):
            (source / name).write_text("<html><head></head><body><main>Lab guide</main></body></html>")
        (source / "notes.pdf").write_bytes(PDF_BYTES)
        shutil.copyfile(publisher.ROOT / spec["source"] / "resources.zip", source / "resources.zip")
        (source / "unpublished.txt").write_text("Private notes")
        return lab, spec, source

    def test_dqe_section_links_bilingual_guides_one_pdf_lab_and_original_issue(self) -> None:
        from scripts.reader_engagement_publish import load_publications
        from scripts.site_search import build_records

        lab, spec, source = self.dqe_fixture()
        documents = publish_archive(self.archive, self.site, BASE_URL,
                                    lambda text, prefix: text + f"<!-- decorated {prefix} -->")
        self.assertEqual(validate_archive(self.site), [])
        self.assertEqual([doc["id"] for doc in archive_site.grouped_lectures(documents)], [lab["id"]])
        lab_root = self.site / spec["href"]
        self.assertFalse((lab_root / "unpublished.txt").exists())
        self.assertEqual((lab_root / "notes.pdf").read_bytes(), (self.site / "archive" / lab["file"]).read_bytes())
        self.assertEqual((lab_root / "resources.zip").read_bytes(), (source / "resources.zip").read_bytes())
        self.assertEqual([item["url_en"] for item in build_records(self.site) if item["scope"] == "lectures"],
                         [spec["href"] + "en/"])
        (self.site / "manifest.json").write_text("[]")
        articles, pages = load_publications(self.site)
        self.assertEqual([article["id"] for article in articles], ["lecture:" + lab["id"]])
        for lang, label, prefix in (("", "DQE 실습", "../../"), ("en/", "DQE Labs", "../../../")):
            page = lab_root / lang / "index.html"
            self.assertEqual(page.read_text(), (source / lang / "index.html").read_text() + f"<!-- decorated {prefix} -->")
            self.assertEqual(pages[page.relative_to(self.site).as_posix()], articles[0])
            listing = self.site / "lectures" / lang
            text = (listing / "index.html").read_text()
            self.assertEqual(text.count('id="dqe"'), 1)
            self.assertIn(label, text)
            self.assertNotIn("<script>alert(1)</script>", text)
            self.assertNotIn("lecture-empty", text)
            parser = NavigationParser()
            parser.feed(text)
            destinations = {(listing / urlsplit(a["href"]).path).resolve() for a in parser.anchors}
            self.assertTrue({page.parent, self.site / "archive" / lab["file"], lab_root / "resources.zip",
                             self.site / "briefings/exercises/2026-12-28" / lang / "index.html"} <= destinations)
            self.assertTrue(any(a["href"].endswith("resources.zip") and "download" in a for a in parser.anchors))
            self.assertTrue(any(parse_qs(urlsplit(a["href"]).query).get("id") == [lab["id"]] for a in parser.anchors))
            archive = self.site / "archive" / lang
            parser = NavigationParser()
            parser.feed((archive / "index.html").read_text())
            self.assertIn(page.parent, {(archive / a["href"]).resolve() for a in parser.anchors})

    def test_dqe_requires_issued_exercise_whitelisted_destination_and_both_assets(self) -> None:
        _, spec, source = self.dqe_fixture()
        documents = self.publish()
        lab = next(doc for doc in documents if doc.get("study_href"))
        lab["study_en_href"] = "lectures/unregistered/en/"
        self.assertTrue(any("English study link" in e for e in archive_site.validate_lecture_bundles(self.site, documents)))
        with patch.dict(spec, href="lectures/dqe/wind-bids/"), self.assertRaisesRegex(ValueError, "destination"):
            self.publish()
        with patch.dict(spec, dqe_issue="2026-12-28-other"), self.assertRaisesRegex(ValueError, "registered bilingual"):
            self.publish()
        (source / "notes.pdf").write_bytes(PDF_BYTES + b"changed")
        with self.assertRaisesRegex(ValueError, "PDF differs"):
            self.publish()
        (source / "notes.pdf").write_bytes(PDF_BYTES)
        (source / "resources.zip").unlink()
        with self.assertRaisesRegex(ValueError, "Missing lecture asset"):
            self.publish()
        self.assertEqual(validate_archive(self.site), [])

    def test_dqe_zip_pin_rejects_modified_bytes_even_with_new_manifest_hash(self) -> None:
        from scripts import reader_engagement_publish as reader

        _, _, source = self.dqe_fixture()
        (self.site / "manifest.json").write_text("[]")
        self.publish()
        reader.enrich_site(self.site, revision="a" * 40)
        self.assertEqual(reader.validate_public_artifact(self.site)["articles"], 1)
        (source / "resources.zip").write_bytes((source / "resources.zip").read_bytes() + b"modified")
        self.publish()
        reader.enrich_site(self.site, revision="b" * 40)
        with self.assertRaisesRegex(ValueError, "Unapproved reviewed study archive"):
            reader.validate_public_artifact(self.site)

    def standalone_pair(self):
        korean = archive_document("2026-12-21-color-code-pipe-diagrams-ko")
        korean.update(series="lecture-notes", title="한국어 웹 강의")
        english = archive_document("2026-12-21-color-code-pipe-diagrams-en")
        english.update(series="lecture-notes", language="en", title="English notes", translation_of=korean["id"])
        self.registry([korean, english])
        (self.archive / english["file"]).write_bytes(PDF_BYTES.replace(b"1.4", b"1.5"))
        spec = archive_site.LECTURE_BUNDLES[korean["id"]]
        source = self.root / spec["source"]
        for name in spec["files"]:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            edition = english if name.startswith("en/") else korean
            if name.endswith(".pdf"):
                path.write_bytes((self.archive / edition["file"]).read_bytes())
            elif name.endswith(".html"):
                canonical = BASE_URL + spec["href"] + ("en/" if edition == english else "")
                path.write_text(f'<html><head><link rel="canonical" href="{canonical}"></head>'
                                f'<body><nav>Contents</nav><main><h1>{edition["title"]}</h1></main></body></html>')
            else:
                path.write_bytes(b"fixture")
        return korean, english, spec, source

    def test_standalone_bilingual_web_lecture_links_and_assets(self) -> None:
        from scripts.site_search import build_records

        korean, english, spec, source = self.standalone_pair()
        (source / "unlisted.txt").write_text("Do not publish")
        published = publish_archive(self.archive, self.site, BASE_URL,
                                    lambda text, prefix: text + f"<!-- decorated {prefix} -->")
        self.assertEqual(validate_archive(self.site), [])
        self.assertEqual(len(archive_site.grouped_lectures(published)), 1)
        root = self.site / spec["href"]
        self.assertFalse((root / "unlisted.txt").exists())
        records = build_records(self.site)
        self.assertEqual([(rec["id"], rec["url"], rec["url_en"]) for rec in records],
                         [(korean["id"], spec["href"], spec["href"] + "en/")])
        for folder, edition, prefix in (("", korean, "../../"), ("en/", english, "../../../")):
            page = root / folder / "index.html"
            self.assertEqual(page.read_text(), (source / folder / "index.html").read_text() + f"<!-- decorated {prefix} -->")
            catalog = self.site / "lectures" / folder
            parser = NavigationParser()
            parser.feed((catalog / "index.html").read_text())
            title = next(link for link in parser.anchors if link["text"] == edition["title"])
            self.assertEqual((catalog / title["href"]).resolve(), page.parent)
            web = [(catalog / link["href"]).resolve() for link in parser.anchors if link.get("class") == "lecture-primary"]
            self.assertEqual(web[0], page.parent)
            self.assertEqual(set(web), {root, root / "en"})
            for doc in (korean, english):
                self.assertTrue(any(parse_qs(urlsplit(link["href"]).query).get("id") == [doc["id"]]
                                    for link in parser.anchors))
                self.assertTrue(any(link["href"].endswith(doc["file"]) and "download" in link for link in parser.anchors))

    def test_standalone_lecture_requires_approved_pair_and_independent_pdf_checks(self) -> None:
        korean, english, spec, source = self.standalone_pair()
        published = self.publish()
        root = self.site / spec["href"]
        parent = next(doc for doc in published if doc["id"] == korean["id"])
        translated = next(doc for doc in published if doc["id"] == english["id"])
        wrong = {**translated, "id": "2026-12-21-other-translation"}
        with self.assertRaisesRegex(ValueError, "Translation pairs"):
            archive_site.grouped_lectures([parent, wrong])
        self.assertTrue(archive_site.validate_lecture_bundles(self.site, [parent, wrong]))
        self.assertTrue(archive_site.validate_lecture_bundles(self.site, [parent, {**translated, "language": "ko"}]))
        for name in ("notes.pdf", "en/notes.pdf"):
            with self.subTest(name=name):
                original = (source / name).read_bytes()
                changed = original + b"\n% changed"
                (source / name).write_bytes(changed)
                with self.assertRaisesRegex(ValueError, "PDF differs"):
                    self.publish()
                (source / name).write_bytes(original)
                self.assertEqual((root / name).read_bytes(), original)
                (root / name).write_bytes(changed)
                parent["study_assets"][name] = hashlib.sha256(changed).hexdigest()
                errors = archive_site.validate_lecture_bundles(self.site, published)
                self.assertTrue(any("PDF differs" in error for error in errors))
                (root / name).write_bytes(original)
                parent["study_assets"][name] = hashlib.sha256(original).hexdigest()
        self.registry([korean])
        with self.assertRaisesRegex(ValueError, "Invalid standalone lecture translation"):
            self.publish()

    def test_lecture_actions_open_web_study_and_pdf_only_materials_without_broken_paths(self) -> None:
        study, bundles, _source = self.lecture_fixture()
        pdf_only = archive_document("2026-10-16-condensed-matter-lecture")
        pdf_only.update(series="lecture-notes", title="응집물질 PDF 강의", title_en="Condensed matter PDF lecture")
        self.registry([study, pdf_only])

        with patch.dict(archive_site.LECTURE_BUNDLES, bundles, clear=True):
            self.publish()

        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page_path = self.site / "lectures" / relative
                parser = NavigationParser()
                parser.feed(page_path.read_text(encoding="utf-8"))
                start = [anchor for anchor in parser.anchors if anchor["text"].startswith("Online notes" if language == "en" else "온라인 노트")]
                readers = [anchor for anchor in parser.anchors if "lecture-primary" in anchor.get("class", "").split()]
                self.assertEqual(len(start), 1)
                self.assertEqual(len(readers), 2)
                reader_ids = set()
                for anchor in readers:
                    url = urlsplit(anchor["href"])
                    self.assertEqual((page_path.parent / url.path / "index.html").resolve(), self.site / "lectures/reader/index.html")
                    params = parse_qs(url.query)
                    reader_ids.update(params["id"])
                    self.assertEqual(params.get("lang"), ["en"] if language == "en" else None)
                    self.assertTrue(anchor["text"].startswith("Read & annotate" if language == "en" else "필기하며 읽기"))
                self.assertEqual(reader_ids, {study["id"], pdf_only["id"]})
                study_url = urlsplit(start[0]["href"])
                study_path = (page_path.parent / study_url.path / "index.html").resolve()
                self.assertEqual(study_path, self.site / "lectures/quantum-machine-learning/index.html")
                self.assertEqual(study_url.fragment, "doc-study-guide")
                self.assertIn(f'id="{study_url.fragment}"', study_path.read_text(encoding="utf-8"))
                pdf_links = [anchor for anchor in parser.anchors if str(anchor.get("href", "")).endswith(".pdf")]
                self.assertGreaterEqual(len(pdf_links), 4)
                downloads = [anchor for anchor in pdf_links if "download" in anchor]
                self.assertEqual(len(downloads), 2)
                self.assertEqual({(page_path.parent / anchor["href"]).resolve() for anchor in downloads},
                                 {self.site / "archive" / doc["file"] for doc in (study, pdf_only)})
                for anchor in pdf_links:
                    target = (page_path.parent / anchor["href"]).resolve()
                    self.assertTrue(target.is_relative_to(self.site))
                    self.assertEqual(target.read_bytes(), PDF_BYTES)
                library = next(anchor for anchor in parser.anchors if anchor["text"] == ("My study notes" if language == "en" else "내 학습 노트"))
                library_url = urlsplit(library["href"])
                self.assertEqual(parse_qs(library_url.query).get("library"), ["1"])
                self.assertEqual((page_path.parent / library_url.path / "index.html").resolve(), self.site / "lectures/reader/index.html")

    def test_lecture_landing_escapes_registry_content_and_handles_an_empty_catalog(self) -> None:
        document = archive_document()
        document.update(series="lecture-notes", href="archive/files/example.pdf", size_bytes=len(PDF_BYTES))
        for language in ("ko", "en"):
            with self.subTest(language=language):
                page = archive_site.render_lectures([document], BASE_URL, language)
                self.assertNotIn("<b>", page)
                self.assertNotIn("<script>alert(1)</script>", page)
                self.assertIn("&lt;b&gt;", page)
                self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
                parser = NavigationParser()
                parser.feed(archive_site.render_lectures([], BASE_URL, language))
                self.assertEqual(sum(anchor.get("aria-current") == "page" for anchor in parser.anchors), 1)
                self.assertFalse(any(str(anchor.get("href", "")).endswith(".pdf") for anchor in parser.anchors))

    def test_shared_reader_copies_only_approved_application_and_never_private_notes(self) -> None:
        lecture = archive_document("2026-11-04-quantum-lecture")
        lecture["series"] = "lecture-notes"
        other = archive_document("2026-11-03-daily-research")
        self.registry([lecture, other])
        (self.reader_source / "private-notes.json").write_text('{"handwriting":"PRIVATE"}')
        self.publish()
        reader_root = self.site / archive_site.LECTURE_READER_HREF
        actual = {path.relative_to(reader_root).as_posix() for path in reader_root.rglob("*") if path.is_file()}
        self.assertEqual(actual, set(archive_site.lecture_reader_asset_hashes()))
        self.assertEqual(archive_site.validate_lecture_reader(self.site), [])
        for name in actual:
            self.assertEqual((reader_root / name).read_bytes(), (self.reader_source / name).read_bytes())
        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            path = self.site / "archive" / relative
            parser = NavigationParser()
            parser.feed(path.read_text())
            actions = [anchor for anchor in parser.anchors if anchor["text"].startswith("Read & annotate" if language == "en" else "필기하며 읽기")]
            self.assertEqual(len(actions), 1)
            action = urlsplit(actions[0]["href"])
            self.assertEqual(parse_qs(action.query)["id"], [lecture["id"]])
            self.assertEqual((path.parent / action.path / "index.html").resolve(), reader_root / "index.html")
        extra = reader_root / "notes.json"
        extra.write_text('{"private":"notes"}')
        self.assertTrue(archive_site.validate_lecture_reader(self.site))
        extra.unlink()
        (reader_root / "reader.mjs").write_text("unapproved replacement")
        self.assertTrue(archive_site.validate_lecture_reader(self.site))

    def test_missing_or_symlinked_reader_asset_preserves_previous_public_archive(self) -> None:
        document = archive_document()
        self.registry([document])
        self.publish()
        previous = (self.site / "archive/index.html").read_bytes()
        asset = self.reader_source / "reader.mjs"
        original = asset.read_bytes()
        asset.unlink()
        with self.assertRaisesRegex(ValueError, "lecture reader asset"):
            self.publish()
        self.assertEqual((self.site / "archive/index.html").read_bytes(), previous)
        external = self.root / "external-reader.mjs"
        external.write_bytes(original)
        asset.symlink_to(external)
        with self.assertRaisesRegex(ValueError, "lecture reader asset"):
            self.publish()
        self.assertEqual((self.site / "archive/index.html").read_bytes(), previous)

    def test_vendor_pin_and_path_validation_precede_public_output_replacement(self) -> None:
        self.registry([archive_document()])
        self.publish()
        previous = (self.site / "archive/index.html").read_bytes()
        vendor = self.reader_source / "vendor/fixture.bcmap"
        vendor.write_bytes(b"modified after integrity review")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.publish()
        self.assertEqual((self.site / "archive/index.html").read_bytes(), previous)
        manifest_path = self.reader_source / "vendor/manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["files"] = {"../private.json": "a" * 64}
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "vendor path"):
            self.publish()
        self.assertEqual((self.site / "archive/index.html").read_bytes(), previous)

    def test_briefing_landing_is_bilingual_and_lists_only_published_briefing_series(self) -> None:
        daily = archive_document("2026-10-20-daily-briefing")
        daily.update(title="양자 오류 정정 브리핑", title_en="Quantum error correction briefing")
        weekly = archive_document("2026-10-16-weekly-briefing")
        weekly.update(series="weekly-review", title="주간 양자 연구 브리핑", title_en="Weekly quantum research briefing")
        older = archive_document("2026-09-30-daily-briefing")
        older.update(title="9월 양자 네트워크 브리핑", title_en="September quantum network briefing")
        article = archive_document("2026-10-19-research-article")
        article.update(series="article", title="수시 아티클 전용 제목", title_en="An article outside the briefing catalog")
        lecture = archive_document("2026-10-18-standalone-lecture")
        lecture.update(series="lecture-notes", title="렉처 노트 전용 제목", title_en="A lecture outside the briefing catalog")
        self.registry([daily, weekly, older, article, lecture])

        self.publish()

        for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
            with self.subTest(language=language):
                page_path = self.site / "briefings" / relative
                page = page_path.read_text(encoding="utf-8")
                parser = NavigationParser()
                parser.feed(page)
                canonical = [link["href"] for link in parser.links if link.get("rel") == "canonical"]
                self.assertEqual(canonical, [BASE_URL + "briefings/" + ("en/" if language == "en" else "")])
                alternates = {link.get("hreflang"): link["href"] for link in parser.links if link.get("rel") == "alternate"}
                self.assertEqual(alternates, {
                    "ko": BASE_URL + "briefings/", "en": BASE_URL + "briefings/en/", "x-default": BASE_URL + "briefings/",
                })
                self.assertIn(f'<html lang="{language}">', page)
                self.assertNotIn(article["title"], page)
                self.assertNotIn(article["title_en"], page)
                self.assertNotIn(lecture["title"], page)
                self.assertNotIn(lecture["title_en"], page)
                current = [anchor for anchor in parser.anchors if anchor.get("aria-current") == "page"]
                self.assertEqual(len(current), 1)
                self.assertTrue(current[0]["text"].startswith("Briefings" if language == "en" else "브리핑"))
                pdf_links = [anchor for anchor in parser.anchors if str(anchor.get("href", "")).endswith(".pdf")]
                targets = {(page_path.parent / anchor["href"]).resolve() for anchor in pdf_links}
                for document in (daily, weekly, older):
                    self.assertIn(self.site / "archive" / document["file"], targets, "Every registered briefing needs a readable list link even without JavaScript")
                for target in targets:
                    self.assertTrue(target.is_relative_to(self.site))
                    self.assertEqual(target.read_bytes(), PDF_BYTES)
                self.assertIn("2026-10", page)
                self.assertIn("2026-09", page)
        self.assertEqual(validate_archive(self.site), [])

    def test_briefing_landing_escapes_registry_text_and_keeps_source_fields_private(self) -> None:
        document = archive_document()
        document["source_title"] = "PRIVATE_SOURCE_METADATA_DO_NOT_RENDER"
        self.registry([document])
        (self.archive / "intake.json").write_text('{"mail_id":"PRIVATE_MAIL_ID_DO_NOT_RENDER"}', encoding="utf-8")

        self.publish()

        for relative in ("index.html", "en/index.html"):
            with self.subTest(page=relative):
                page = (self.site / "briefings" / relative).read_text(encoding="utf-8")
                self.assertNotIn("<b>", page)
                self.assertNotIn("<script>alert(1)</script>", page)
                self.assertNotIn("PRIVATE_SOURCE_METADATA_DO_NOT_RENDER", page)
                self.assertNotIn("PRIVATE_MAIL_ID_DO_NOT_RENDER", page)
                self.assertNotIn(str(self.root), page)
                self.assertIn("&lt;b&gt;", page)
                self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    def test_briefing_landing_has_useful_empty_state_when_only_other_documents_exist(self) -> None:
        article = archive_document()
        article.update(series="article", title="수시 연구 아티클", title_en="Research article")
        self.registry([article])

        self.publish()

        for relative in ("index.html", "en/index.html"):
            with self.subTest(page=relative):
                page = (self.site / "briefings" / relative).read_text(encoding="utf-8")
                parser = NavigationParser()
                parser.feed(page)
                self.assertFalse(any(str(anchor.get("href", "")).endswith(".pdf") for anchor in parser.anchors))
                self.assertEqual(sum(anchor.get("aria-current") == "page" for anchor in parser.anchors), 1)
                self.assertNotIn(article["title"], page)
                self.assertNotIn(article["title_en"], page)
                self.assertNotIn("undefined", page)
                self.assertNotIn("NaN", page)
        self.assertEqual(validate_archive(self.site), [])

    def test_briefing_validator_rejects_unlisted_output_and_mismatched_public_data(self) -> None:
        self.registry([archive_document()])
        self.publish()
        unexpected = self.site / "briefings" / "private-intake.txt"
        unexpected.write_text("private material", encoding="utf-8")

        errors = validate_archive(self.site)

        self.assertTrue(any("briefing" in error and "allowlist" in error for error in errors), errors)
        unexpected.unlink()
        page_path = self.site / "briefings" / "index.html"
        original = page_path.read_text(encoding="utf-8")
        start = original.index('<script type="application/json" id="briefing-data">') + len('<script type="application/json" id="briefing-data">')
        end = original.index("</script>", start)
        payload = json.loads(original[start:end])
        payload["documents"] = []
        page_path.write_text(original[:start] + json.dumps(payload) + original[end:], encoding="utf-8")

        errors = validate_archive(self.site)

        self.assertTrue(any("briefing" in error and "registry" in error for error in errors), errors)

    def test_briefing_validator_reports_missing_language_page(self) -> None:
        self.registry([archive_document()])
        self.publish()
        (self.site / "briefings" / "en" / "index.html").unlink()

        errors = validate_archive(self.site)

        self.assertTrue(any("missing briefing page" in error and "en/index.html" in error for error in errors), errors)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise the published legacy-link routing")
    def test_legacy_section_links_route_to_primary_sections_but_preserve_archive_searches(self) -> None:
        cases = [
            {"lang": language, "query": query}
            for language in ("ko", "en")
            for query in (
                "?series=lecture-notes", "?series=lecture-notes&q=kernel", "?series=lecture-notes&q=",
                "?series=lecture-notes&month=2026-10", "?series=lecture-notes&sort=oldest", "?series=lecture-notes&sort=newest",
                "?series=daily-quantum", "?series=daily-quantum&q=kernel", "?series=daily-quantum&q=",
                "?series=daily-quantum&month=2026-10", "?series=daily-quantum&sort=oldest", "?series=daily-quantum&sort=newest",
                "?series=daily-research", "?series=daily-research&q=kernel", "?series=daily-research&month=2026-10",
                "?series=daily-quantum-exercise", "?series=daily-quantum-exercise&q=kernel", "?series=daily-quantum-exercise&q=",
                "?series=daily-quantum-exercise&month=2026-11", "?series=daily-quantum-exercise&sort=oldest",
                "?series=weekly-review", "?series=weekly-review&q=kernel", "?series=weekly-review&month=2026-10", "?series=weekly-review&sort=oldest", "",
            )
        ]
        harness = r"""
const vm = require('node:vm');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const results = input.cases.map(item => {
  let destination = null;
  const location = {search: item.query, pathname: item.lang === 'en' ? '/AI_Tech_Review/archive/en/' : '/AI_Tech_Review/archive/', hash: '', replace(value) { destination = value; }};
  const context = {URLSearchParams, URL, location, window: {location}, document: {documentElement: {lang: item.lang}, querySelector() {return null;}}};
  vm.runInNewContext(input.script, context);
  return destination;
});
process.stdout.write(JSON.stringify(results));
"""
        result = subprocess.run([shutil.which("node"), "-e", harness], input=json.dumps({"script": archive_site.ARCHIVE_JS, "cases": cases}), text=True, capture_output=True, check=True)
        results = json.loads(result.stdout)
        for case, destination in zip(cases, results):
            with self.subTest(**case):
                destination_section = {
                    "?series=lecture-notes": "lectures",
                    "?series=daily-quantum": "briefings",
                    "?series=daily-research": "briefings",
                    "?series=daily-quantum-exercise": "briefings",
                    "?series=weekly-review": "briefings",
                }.get(case["query"])
                expected = (
                    ("../../" if case["lang"] == "en" else "../") + destination_section + ("/en/" if case["lang"] == "en" else "/")
                    if destination_section else None
                )
                self.assertEqual(destination, expected)

    def published_index(self) -> str:
        return (
            '<!doctype html><html><head></head><body>'
            '<script>window.AI_TECH_REVIEW_METRICS='
            + json.dumps({"endpoint": METRICS_ENDPOINT, "siteId": "ai-tech-review", "basePath": "/AI_Tech_Review/"})
            + ';</script><script data-cf-beacon=\'{&quot;token&quot;:&quot;'
            + BEACON_TOKEN
            + '&quot;}\'></script></body></html>'
        )

    def publisher_paths(self) -> ExitStack:
        stack = ExitStack()
        for name, value in (("ROOT", self.root), ("SITE_DIR", self.site), ("REVIEWS_DIR", self.site / "reviews"), ("ASSETS_DIR", self.site / "assets")):
            stack.enter_context(patch.object(publisher, name, value))
        return stack

    def test_hub_only_preserves_36_review_trees_and_restores_existing_analytics(self) -> None:
        self.registry([archive_document()])
        reviews = []
        for number in range(36):
            folder = f"2026-10-16-review-{number:02d}"
            review_dir = self.site / "reviews" / folder
            (review_dir / "en").mkdir(parents=True)
            for language, relative in (("ko", "index.html"), ("en", "en/index.html")):
                figure = "../figure.svg" if language == "en" else "figure.svg"
                (review_dir / relative).write_text(
                    f'<!doctype html><html lang="{language}"><head><title>Review {number}</title></head>'
                    f'<body><article><h1>{language} review {number}</h1><p>Original scientific text.</p>'
                    f'<img src="{figure}" alt="Original figure"></article></body></html>',
                    encoding="utf-8",
                )
            (review_dir / "figure.svg").write_bytes(f"<svg>{number}</svg>".encode())
            reviews.append({
                "folder": folder, "title": f"Review {number}", "subtitle": "Review subtitle",
                "summary": "Review summary", "date": "2026-10-16", "updated": "2026-10-16",
                "category": "Quantum Computing", "tags": ["Quantum"], "thumbnail": "",
                "href": f"reviews/{folder}/index.html", "metric_path": f"/AI_Tech_Review/reviews/{folder}/",
                "assets": ["figure.svg"], "translations": [{"language": "en", "label": "English", "href": f"reviews/{folder}/en/index.html"}],
            })
        manifest_path = self.site / "manifest.json"
        manifest_path.write_text(json.dumps(reviews, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (self.site / "index.html").write_text(self.published_index(), encoding="utf-8")
        before = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in (self.site / "reviews").rglob("*") if path.is_file()}
        manifest_before = manifest_path.read_bytes()

        with self.publisher_paths(), patch.dict(os.environ, {}, clear=True), ExitStack() as stack:
            publish_review = stack.enter_context(patch.object(publisher, "publish_review", side_effect=AssertionError("review mutation")))
            preserve_review = stack.enter_context(patch.object(publisher, "preserve_published_review", side_effect=AssertionError("review mutation")))
            stack.enter_context(patch.object(publisher, "copy_icon_assets"))
            validate = stack.enter_context(patch.object(publisher, "validate_public_site", return_value=[]))
            with redirect_stdout(io.StringIO()):
                result = publisher.main(["--hub-only"])
            self.assertEqual(os.environ[publisher.PUBLIC_METRICS_ENDPOINT_ENV], METRICS_ENDPOINT)
            self.assertEqual(os.environ[publisher.CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV], BEACON_TOKEN)

        self.assertEqual(result, 0)
        publish_review.assert_not_called()
        preserve_review.assert_not_called()
        self.assertEqual(validate.call_args.args[0], reviews)
        self.assertEqual(manifest_path.read_bytes(), manifest_before)
        after = {path.relative_to(self.site).as_posix(): path.read_bytes() for path in (self.site / "reviews").rglob("*") if path.is_file()}
        self.assertEqual(after.keys(), before.keys())
        for relative, original in before.items():
            with self.subTest(review_file=relative):
                if relative.endswith(".html"):
                    updated = after[relative].decode("utf-8")
                    self.assertEqual(strip_engagement(updated).encode("utf-8"), original)
                    self.assertEqual(updated.count('id="reader-engagement-config"'), 1)
                    self.assertEqual(updated.count("<!-- Reader Engagement Controls -->"), 1)
                else:
                    self.assertEqual(after[relative], original)
        for relative, asset_prefix in (("index.html", ""), ("en/index.html", "../"), ("archive/index.html", "../"), ("archive/en/index.html", "../../"), ("lectures/index.html", "../"), ("lectures/en/index.html", "../../"), ("briefings/index.html", "../"), ("briefings/en/index.html", "../../")):
            with self.subTest(page=relative):
                page = (self.site / relative).read_text(encoding="utf-8")
                self.assertEqual(page.count("window.AI_TECH_REVIEW_METRICS="), 1)
                self.assertEqual(page.count("data-cf-beacon="), 1)
                self.assertIn(METRICS_ENDPOINT, page)
                self.assertIn(BEACON_TOKEN, page)
                self.assertIn(f'src="{asset_prefix}assets/public-metrics.js"', page)
        self.assertEqual(validate_archive(self.site), [])

    def test_analytics_restore_respects_explicit_current_and_legacy_configuration(self) -> None:
        (self.site / "index.html").write_text(self.published_index(), encoding="utf-8")
        for endpoint_key in (publisher.PUBLIC_METRICS_ENDPOINT_ENV, publisher.LEGACY_PUBLIC_METRICS_ENDPOINT_ENV):
            with self.subTest(endpoint_key=endpoint_key):
                explicit = {endpoint_key: "https://configured-metrics.example.com", publisher.CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV: "configured-beacon"}
                with self.publisher_paths(), patch.dict(os.environ, explicit, clear=True):
                    publisher.restore_published_analytics()
                    self.assertEqual(publisher.public_metrics_endpoint(), explicit[endpoint_key])
                    self.assertEqual(os.environ[publisher.CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV], "configured-beacon")
                    if endpoint_key == publisher.LEGACY_PUBLIC_METRICS_ENDPOINT_ENV:
                        self.assertNotIn(publisher.PUBLIC_METRICS_ENDPOINT_ENV, os.environ)


if __name__ == "__main__":
    unittest.main()
