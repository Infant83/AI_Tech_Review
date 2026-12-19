from __future__ import annotations

from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from scripts.archive_documents import (ArchiveValidationError, briefing_pdf_variants, document_version,
                                       import_document, load_documents, project_briefing_documents)


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "archive_documents.py"
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"


def document(document_id: str = "2026-10-16-quantum-review") -> dict:
    return {
        "id": document_id,
        "date": document_id[:10],
        "series": "daily-quantum",
        "title": "양자 연구 리뷰",
        "summary": "양자컴퓨팅 연구의 주요 결과를 소개합니다.",
        "language": "ko",
        "file": f"files/{document_id}.pdf",
        "tags": ["Quantum"],
        "public_reviewed": True,
    }


class ArchiveDocumentsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.archive = self.root / "archive"
        self.archive.mkdir()
        (self.archive / "files").mkdir()

    def write_registry(self, documents: list[dict], **top_fields) -> None:
        for item in documents:
            path = self.archive / "files" / f"{item['id']}.pdf"
            path.write_bytes(PDF_BYTES)
        manifest = {"version": 1, "documents": documents, **top_fields}
        (self.archive / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def drb_pair(self, native_language: str = "ko") -> tuple[dict, dict]:
        native = document("2026-12-17-daily-research-brief")
        native.update(series="daily-research", language=native_language)
        language = "en" if native_language == "ko" else "ko"
        translated = document(native["id"] + "-" + language)
        translated.update(series="daily-research", language=language, translation_of=native["id"],
                          translation_date="2026-12-19")
        return native, translated

    def dqb_pair(self, native_language: str = "ko") -> tuple[dict, dict]:
        native = document("2026-12-18-daily-quantum-brief")
        native["language"] = native_language
        language = "en" if native_language == "ko" else "ko"
        translated = document(native["id"] + "-" + language)
        translated.update(language=language, translation_of=native["id"], translation_date="2026-12-19")
        return native, translated

    def test_dqb_pairs_preserve_native_identity_and_do_not_merge_other_same_day_series(self) -> None:
        for native_language in ("ko", "en"):
            with self.subTest(native_language=native_language):
                original, translated = self.dqb_pair(native_language)
                research = document("2026-12-18-daily-research-brief")
                research["series"] = "daily-research"
                research_child = {**research, "id": research["id"] + "-en", "language": "en",
                                  "file": "files/" + research["id"] + "-en.pdf", "translation_of": research["id"]}
                exercise = document("2026-12-18-daily-quantum-exercise-supplement")
                exercise["series"] = "daily-quantum-exercise"
                weekly = document("2026-12-18-weekly-review")
                weekly["series"] = "weekly-review"
                physical = [translated, research_child, exercise, original, research, weekly]
                before = deepcopy(physical)
                logical = project_briefing_documents(physical)
                self.assertEqual(physical, before)
                self.assertEqual([row["id"] for row in logical],
                                 [exercise["id"], original["id"], research["id"], weekly["id"]])
                self.assertEqual(project_briefing_documents(logical), logical)
                native = logical[1]
                self.assertEqual({key: value for key, value in native.items() if key != "pdf_variants"}, original)
                self.assertEqual([row["id"] for row in native["pdf_variants"]],
                                 [original["id"], translated["id"]])
                self.assertEqual([row["language"] for row in native["pdf_variants"]],
                                 [native_language, translated["language"]])
                published = [{**{key: value for key, value in row.items() if key not in {"file", "public_reviewed"}},
                              "href": "archive/" + row["file"], "sha256": hashlib.sha256(PDF_BYTES).hexdigest(),
                              "size_bytes": len(PDF_BYTES)} for row in physical]
                normalized = project_briefing_documents(published)[1]
                self.assertEqual(normalized["pdf_variants"][1]["href"], "archive/" + translated["file"])
                self.assertEqual(normalized["pdf_variants"][1]["sha256"], published[0]["sha256"])
                self.assertEqual(normalized["date"], "2026-12-18")

    def test_dqb_pairing_rejects_wrong_issue_cross_series_chains_and_extra_languages(self) -> None:
        original, translated = self.dqb_pair()
        earlier = document("2026-12-17-daily-quantum-brief")
        different = document("2026-12-18-another-quantum-brief")
        research = {**original, "series": "daily-research"}
        cases = [
            [original, {**translated, "translation_of": "2026-12-18-missing"}],
            [original, {**translated, "translation_of": translated["id"]}],
            [original, {**translated, "language": "ko"}],
            [research, translated],
            [original, {**translated, "series": "daily-research"}],
            [original, {**translated, "series": "daily-quantum-exercise"}],
            [earlier, {**translated, "translation_of": earlier["id"]}],
            [original, different, {**translated, "translation_of": different["id"]}],
            [original, translated, {**translated, "id": translated["id"] + "-copy",
                                   "file": "files/" + translated["id"] + "-copy.pdf"}],
            [original, translated, {**original, "id": translated["id"] + "-ko",
                                   "file": "files/" + translated["id"] + "-ko.pdf",
                                   "translation_of": translated["id"]}],
        ]
        for number, rows in enumerate(cases):
            with self.subTest(case=number):
                self.write_registry(rows)
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)
                with self.assertRaises(ArchiveValidationError):
                    project_briefing_documents(rows)

    def test_dqb_translation_date_and_derived_variants_keep_strict_original_bounds(self) -> None:
        original, translated = self.dqb_pair()
        for value in (None, True, "2026-12-17", "2026-02-30", "2026-12-19T00:00:00Z"):
            with self.subTest(value=value):
                self.write_registry([original, {**translated, "translation_date": value}])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)
        for value in (None, original["date"], "2026-12-19"):
            child = {key: value for key, value in translated.items() if key != "translation_date"}
            if value is not None:
                child["translation_date"] = value
            self.write_registry([original, child])
            self.assertEqual(project_briefing_documents(load_documents(self.archive))[0]["date"], original["date"])
        pair = project_briefing_documents([original, translated])[0]
        for changes in ({"href": "archive/files/other-en.pdf"}, {"sha256": "x" * 64},
                        {"size_bytes": True}, {"date": "2026-12-19"}, {"language": "ko"}):
            forged = deepcopy(pair)
            forged["pdf_variants"][1].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ArchiveValidationError):
                briefing_pdf_variants(forged)
        with self.assertRaises(ArchiveValidationError):
            project_briefing_documents([pair, translated])
        for series in ("daily-quantum-exercise", "weekly-review", "article", "lecture-notes"):
            with self.subTest(series=series), self.assertRaises(ArchiveValidationError):
                briefing_pdf_variants({**pair, "series": series})

    def test_drb_translation_keeps_physical_identities_and_english_native_original(self) -> None:
        for native_language in ("ko", "en"):
            with self.subTest(native_language=native_language):
                original, translated = self.drb_pair(native_language)
                self.write_registry([original, translated])
                physical = load_documents(self.archive)
                self.assertEqual({row["id"] for row in physical}, {original["id"], translated["id"]})
                projected = project_briefing_documents(physical)
                self.assertEqual(len(projected), 1)
                self.assertEqual(projected[0]["id"], original["id"])
                self.assertEqual(projected[0]["date"], original["date"])
                self.assertEqual(projected[0]["language"], native_language)
                self.assertEqual([row["language"] for row in briefing_pdf_variants(projected[0])],
                                 [native_language, translated["language"]])
                self.assertEqual(projected[0]["pdf_variants"][1]["translation_date"], "2026-12-19")

    def test_drb_translation_relation_rejects_wrong_issue_or_unsupported_series(self) -> None:
        original, translated = self.drb_pair()
        cases = []
        for changes in ({"translation_of": "2026-12-17-missing"},
                        {"translation_of": translated["id"]}, {"language": "ko"},
                        {"series": "daily-quantum"},
                        {"id": "2026-12-17-different-issue-en", "file": "files/2026-12-17-different-issue-en.pdf"}):
            child = {**translated, **changes}; cases.append([original, child])
        different_day = {**original, "date": "2026-12-16", "id": "2026-12-16-daily-research-brief",
                         "file": "files/2026-12-16-daily-research-brief.pdf"}
        cases.append([different_day, {**translated, "translation_of": different_day["id"]}])
        other = {**original, "id": "2026-12-17-different-issue", "file": "files/2026-12-17-different-issue.pdf"}
        cases.append([original, other, {**translated, "translation_of": other["id"]}])
        duplicate = {**translated, "id": translated["id"] + "-copy", "file": "files/" + translated["id"] + "-copy.pdf"}
        cases.append([original, translated, duplicate])
        chained = {**original, "id": translated["id"] + "-ko", "file": "files/" + translated["id"] + "-ko.pdf",
                   "translation_of": translated["id"]}
        cases.append([original, translated, chained])
        for number, rows in enumerate(cases):
            with self.subTest(case=number):
                self.write_registry(rows)
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)

    def test_translation_date_is_optional_explicit_bounded_and_not_an_issue_date(self) -> None:
        original, translated = self.drb_pair()
        without_date = {key: value for key, value in translated.items() if key != "translation_date"}
        self.write_registry([original, without_date])
        self.assertNotIn("translation_date", project_briefing_documents(load_documents(self.archive))[0]["pdf_variants"][1])
        for value in (None, True, 20261219, "2026-2-19", "2026-02-30", "2026-12-16", "2026-12-19T00:00:00Z"):
            with self.subTest(value=value):
                self.write_registry([original, {**translated, "translation_date": value}])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)
        for item in ({**original, "translation_date": "2026-12-19"},
                     {**translated, "series": "lecture-notes"}):
            self.write_registry([item])
            with self.assertRaises(ArchiveValidationError):
                load_documents(self.archive)

    def test_drb_projection_is_pure_idempotent_and_normalizes_only_registered_paths(self) -> None:
        original, translated = self.drb_pair()
        other = document("2026-12-17-daily-quantum-brief")
        raw = [translated, original, other]
        before = deepcopy(raw)
        logical = project_briefing_documents(raw)
        self.assertEqual(raw, before)
        self.assertEqual([row["id"] for row in logical], [original["id"], other["id"]])
        self.assertEqual(logical[1], other)
        self.assertEqual(project_briefing_documents(logical), logical)
        self.assertEqual(logical[0]["pdf_variants"][0]["href"], "archive/" + original["file"])
        logical[0]["tags"].append("changed derived copy")
        self.assertEqual(raw, before)
        published = [{**{key: value for key, value in row.items() if key not in {"file", "public_reviewed"}},
                      "href": "archive/" + row["file"], "sha256": hashlib.sha256(PDF_BYTES).hexdigest(),
                      "size_bytes": len(PDF_BYTES)} for row in raw]
        published_pair = project_briefing_documents(published)[0]
        self.assertEqual(published_pair["pdf_variants"][1]["sha256"], published[0]["sha256"])
        self.assertEqual(published_pair["pdf_variants"][1]["size_bytes"], len(PDF_BYTES))
        self.assertNotIn("public_reviewed", published_pair["pdf_variants"][1])
        singleton = {"id": original["id"], "date": original["date"], "language": "ko",
                     "href": "archive/" + original["file"]}
        self.assertEqual(briefing_pdf_variants(singleton), [{**singleton}])

    def test_drb_projection_refuses_forged_paths_variants_and_mixed_views(self) -> None:
        original, translated = self.drb_pair()
        for changes in ({"href": "archive/files/another.pdf"}, {"file": "../private.pdf"},
                        {"href": "https://example.com/a.pdf"}, {"sha256": "x" * 64},
                        {"size_bytes": True}):
            with self.subTest(changes=changes):
                with self.assertRaises(ArchiveValidationError):
                    project_briefing_documents([original, {**translated, **changes}])
        pair = project_briefing_documents([original, translated])[0]
        with self.assertRaises(ArchiveValidationError):
            project_briefing_documents([pair, translated])
        for key, value in (("id", "2026-12-17-other-en"), ("language", "ko"),
                           ("date", "2026-12-18"), ("private", "not a public field")):
            forged = deepcopy(pair); forged["pdf_variants"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ArchiveValidationError):
                briefing_pdf_variants(forged)

    def test_existing_lecture_translation_dates_and_unpaired_series_are_unchanged(self) -> None:
        original = document("2026-12-17-lecture")
        original["series"] = "lecture-notes"
        translated = document("2026-12-19-lecture-english")
        translated.update(series="lecture-notes", language="en", translation_of=original["id"])
        self.write_registry([original, translated])
        physical = load_documents(self.archive)
        self.assertEqual(project_briefing_documents(physical), physical)
        self.assertTrue(all("pdf_variants" not in row for row in physical))

    def test_only_registered_files_are_loaded_and_values_are_preserved(self) -> None:
        older = document("2026-10-09-weekly-review")
        older["series"] = "weekly-review"
        newer = document()
        newer["source_title"] = "Daily Quantum Review"
        self.write_registry([older, newer])
        (self.archive / "files" / "private-unlisted.pdf").write_bytes(b"private email contents")

        result = load_documents(self.archive)

        self.assertEqual(result, [newer, older])
        self.assertNotIn("private-unlisted", json.dumps(result))

    def test_missing_and_empty_registries_load_as_empty(self) -> None:
        self.assertEqual(load_documents(self.root / "new-archive"), [])
        self.assertEqual(load_documents(self.archive), [])
        (self.archive / "manifest.json").write_text("\n", encoding="utf-8")
        self.assertEqual(load_documents(self.archive), [])
        self.write_registry([])
        self.assertEqual(load_documents(self.archive), [])

    def test_exercise_is_a_reviewed_public_pdf_series(self) -> None:
        item = document("2026-11-14-daily-quantum-exercise")
        item.update(series="daily-quantum-exercise", source_title="Daily Quantum Exercise")
        source = self.root / "exercise.pdf"
        source.write_bytes(PDF_BYTES)
        destination = import_document(source, item, self.archive)
        self.assertEqual(destination.read_bytes(), PDF_BYTES)
        self.assertEqual(load_documents(self.archive), [item])
        item["public_reviewed"] = False
        with self.assertRaises(ArchiveValidationError):
            import_document(source, item, self.archive)

    def test_explicit_public_review_is_required_and_must_be_boolean(self) -> None:
        for value in (None, False, 1, "true"):
            with self.subTest(value=value):
                item = document()
                if value is None:
                    del item["public_reviewed"]
                else:
                    item["public_reviewed"] = value
                self.write_registry([item])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)

    def test_unknown_private_fields_and_unknown_top_fields_are_rejected(self) -> None:
        for extra in ({"email_subject": "hidden"}, {"source_url": "https://mail.example.com/inbox"}):
            with self.subTest(extra=extra):
                item = {**document(), **extra}
                self.write_registry([item])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)
        self.write_registry([], private_notes="hidden")
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)

    def test_email_urls_and_local_paths_are_rejected_in_public_text(self) -> None:
        for text in ("Contact private@example.com", "Open https://mail.google.com/mail/u/0/", "/Users/someone/private.pdf", r"C:\Users\somebody\private.pdf"):
            with self.subTest(text=text):
                item = document()
                item["summary"] = text
                self.write_registry([item])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)

    def test_traversal_absolute_and_id_mismatched_paths_are_rejected(self) -> None:
        for file_name in ("../private.pdf", "/tmp/private.pdf", "files/other.pdf", "files/../private.pdf"):
            with self.subTest(file=file_name):
                item = document()
                item["file"] = file_name
                self.write_registry([item])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)

    def test_symlink_pdf_and_symlink_directory_are_rejected(self) -> None:
        item = document()
        self.write_registry([item])
        pdf_path = self.archive / item["file"]
        external_pdf = self.root / "external.pdf"
        external_pdf.write_bytes(PDF_BYTES)
        pdf_path.unlink()
        pdf_path.symlink_to(external_pdf)
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)
        pdf_path.unlink()
        (self.archive / "files").rmdir()
        outside = self.root / "outside-files"
        outside.mkdir()
        (outside / pdf_path.name).write_bytes(PDF_BYTES)
        (self.archive / "files").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)

    def test_symlink_manifest_and_archive_root_are_rejected(self) -> None:
        manifest = self.root / "external-manifest.json"
        manifest.write_text('{"version": 1, "documents": []}', encoding="utf-8")
        (self.archive / "manifest.json").symlink_to(manifest)
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)
        linked = self.root / "linked-archive"
        linked.symlink_to(self.archive, target_is_directory=True)
        with self.assertRaises(ArchiveValidationError):
            load_documents(linked)

    def test_duplicate_ids_are_rejected(self) -> None:
        self.write_registry([document(), document()])
        with self.assertRaisesRegex(ArchiveValidationError, "Duplicate document id"):
            load_documents(self.archive)

    def test_invalid_date_id_series_language_and_text_are_rejected(self) -> None:
        mutations = (
            {"date": "2026-02-30", "id": "2026-02-30-quantum-review"},
            {"date": "2026-1-1"},
            {"date": "2026-10-15"},
            {"id": "2026-10-16-Uppercase"},
            {"series": "unknown"},
            {"language": "jp"},
            {"title": ""},
            {"title": "x" * 241},
            {"summary": "x" * 1601},
            {"tags": ["Quantum", "Quantum"]},
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                item = {**document(), **mutation}
                self.write_registry([item])
                with self.assertRaises(ArchiveValidationError):
                    load_documents(self.archive)

    def test_invalid_and_missing_pdf_are_rejected(self) -> None:
        item = document()
        self.write_registry([item])
        (self.archive / item["file"]).write_bytes(b"not a PDF")
        with self.assertRaisesRegex(ArchiveValidationError, "PDF header"):
            load_documents(self.archive)
        (self.archive / item["file"]).unlink()
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)

    def test_duplicate_json_fields_and_boolean_version_are_rejected(self) -> None:
        manifest_path = self.archive / "manifest.json"
        manifest_path.write_text('{"version": 1, "version": 1, "documents": []}', encoding="utf-8")
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)
        manifest_path.write_text('{"version": true, "documents": []}', encoding="utf-8")
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)

    def cli(self, source: Path, *extra: str, public_reviewed: bool = True) -> subprocess.CompletedProcess[str]:
        args = [sys.executable, str(SCRIPT), str(source), "--archive-dir", str(self.archive), "--date", "2026-10-16", "--series", "article", "--title", "공개 아티클", "--summary", "사용자가 제공한 공개 리뷰입니다.", "--language", "ko", "--id", "2026-10-16-user-article"]
        if public_reviewed:
            args.append("--public-reviewed")
        return subprocess.run([*args, *extra], capture_output=True, text=True, check=False)

    def test_cli_import_duplicate_and_explicit_replace(self) -> None:
        source = self.root / "user.pdf"
        source.write_bytes(PDF_BYTES)
        first = self.cli(source)
        self.assertEqual(first.returncode, 0, first.stderr)
        loaded = load_documents(self.archive)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["series"], "article")
        self.assertEqual((self.archive / loaded[0]["file"]).read_bytes(), PDF_BYTES)
        self.assertEqual(source.read_bytes(), PDF_BYTES)
        previous_manifest = (self.archive / "manifest.json").read_bytes()
        source.write_bytes(PDF_BYTES + b"\n% revised\n")

        duplicate = self.cli(source)
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertIn("--replace", duplicate.stderr)
        self.assertEqual((self.archive / "manifest.json").read_bytes(), previous_manifest)
        self.assertEqual((self.archive / loaded[0]["file"]).read_bytes(), PDF_BYTES)

        replaced = self.cli(source, "--replace", "--tag", "Research")
        self.assertEqual(replaced.returncode, 0, replaced.stderr)
        self.assertEqual(len(load_documents(self.archive)), 1)
        self.assertEqual(load_documents(self.archive)[0]["tags"], ["Research"])
        self.assertEqual((self.archive / loaded[0]["file"]).read_bytes(), source.read_bytes())
        self.assertFalse(list(self.archive.glob(".manifest-*")))
        self.assertFalse(list((self.archive / "files").glob(".*.pdf")))

    def test_cli_imports_drb_pair_with_explicit_translation_date_and_preserves_original(self) -> None:
        original, translated = self.drb_pair()
        source = self.root / "reviewed.pdf"
        source.write_bytes(PDF_BYTES)
        common = ("--date", original["date"], "--series", "daily-research")
        first = self.cli(source, *common, "--id", original["id"])
        self.assertEqual(first.returncode, 0, first.stderr)
        original_bytes = (self.archive / original["file"]).read_bytes()
        original_registry = (self.archive / "manifest.json").read_bytes()
        child_arguments = (*common, "--id", translated["id"], "--language", "en",
                           "--translation-of", original["id"])
        invalid = self.cli(source, *child_arguments, "--translation-date", "2026-12-16")
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("translation_date", invalid.stderr)
        self.assertEqual((self.archive / "manifest.json").read_bytes(), original_registry)
        self.assertFalse((self.archive / translated["file"]).exists())
        english = PDF_BYTES + b"\n% Distinct English PDF\n"
        source.write_bytes(english)
        second = self.cli(source, *child_arguments, "--translation-date", "2026-12-19")
        self.assertEqual(second.returncode, 0, second.stderr)
        physical = load_documents(self.archive)
        child = next(row for row in physical if row["id"] == translated["id"])
        self.assertEqual(child["translation_date"], "2026-12-19")
        self.assertEqual(child["date"], original["date"])
        self.assertEqual((self.archive / original["file"]).read_bytes(), original_bytes)
        self.assertEqual((self.archive / translated["file"]).read_bytes(), english)
        self.assertEqual(len(project_briefing_documents(physical)), 1)

    def test_cli_dqb_late_translation_and_english_correction_preserve_native_registration(self) -> None:
        original, translated = self.dqb_pair()
        source = self.root / "reviewed.pdf"
        source.write_bytes(PDF_BYTES)
        common = ("--date", original["date"], "--series", "daily-quantum")
        first = self.cli(source, *common, "--id", original["id"])
        self.assertEqual(first.returncode, 0, first.stderr)
        before = load_documents(self.archive)
        native_bytes = (self.archive / original["file"]).read_bytes()
        child_arguments = (*common, "--id", translated["id"], "--language", "en",
                           "--translation-of", original["id"], "--translation-date", "2026-12-19")
        source.write_bytes(PDF_BYTES + b"\n% Reviewed full corrected English edition\n")
        added = self.cli(source, *child_arguments)
        self.assertEqual(added.returncode, 0, added.stderr)
        physical = load_documents(self.archive)
        self.assertEqual(next(row for row in physical if row["id"] == original["id"]), before[0])
        source.write_bytes(PDF_BYTES + b"\n% Revised English edition, same original issue\n")
        revised = self.cli(source, *child_arguments, "--replace")
        self.assertEqual(revised.returncode, 0, revised.stderr)
        physical = load_documents(self.archive)
        self.assertEqual(len(physical), 2)
        self.assertEqual(next(row for row in physical if row["id"] == original["id"]), before[0])
        self.assertEqual((self.archive / original["file"]).read_bytes(), native_bytes)
        self.assertEqual((self.archive / translated["file"]).read_bytes(), source.read_bytes())
        logical = project_briefing_documents(physical)
        self.assertEqual(len(logical), 1)
        self.assertEqual(logical[0]["id"], original["id"])
        self.assertEqual(logical[0]["date"], original["date"])

    def test_cli_requires_review_flag_and_rejects_invalid_pdf(self) -> None:
        source = self.root / "user.pdf"
        source.write_bytes(PDF_BYTES)
        result = self.cli(source, public_reviewed=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--public-reviewed", result.stderr)
        source.write_bytes(b"not a PDF")
        result = self.cli(source)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(load_documents(self.archive), [])
        self.assertFalse((self.archive / "manifest.json").exists())

    def test_import_does_not_overwrite_unregistered_file_even_with_replace(self) -> None:
        item = document()
        orphan = self.archive / item["file"]
        orphan.write_bytes(b"private unregistered file")
        source = self.root / "user.pdf"
        source.write_bytes(PDF_BYTES)
        with self.assertRaisesRegex(ArchiveValidationError, "unregistered"):
            import_document(source, item, self.archive, replace=True)
        self.assertEqual(orphan.read_bytes(), b"private unregistered file")
        self.assertFalse((self.archive / "manifest.json").exists())

    def test_import_rejects_symlink_source_and_source_directory(self) -> None:
        source = self.root / "user.pdf"
        source.write_bytes(PDF_BYTES)
        linked_source = self.root / "linked.pdf"
        linked_source.symlink_to(source)
        with self.assertRaises(ArchiveValidationError):
            import_document(linked_source, document(), self.archive)
        source_dir = self.root / "source-dir"
        source_dir.mkdir()
        (source_dir / "user.pdf").write_bytes(PDF_BYTES)
        linked_dir = self.root / "linked-dir"
        linked_dir.symlink_to(source_dir, target_is_directory=True)
        with self.assertRaises(ArchiveValidationError):
            import_document(linked_dir / "user.pdf", document(), self.archive)

    def test_failed_manifest_write_rolls_back_pdf_on_import_and_replace(self) -> None:
        source = self.root / "user.pdf"
        source.write_bytes(PDF_BYTES + b"\n% revised\n")
        item = document()
        with patch("scripts.archive_documents._write_manifest_atomic", side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                import_document(source, item, self.archive)
        self.assertFalse((self.archive / item["file"]).exists())
        self.assertEqual(load_documents(self.archive), [])
        self.write_registry([deepcopy(item)])
        previous_manifest = (self.archive / "manifest.json").read_bytes()
        with patch("scripts.archive_documents._write_manifest_atomic", side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                import_document(source, item, self.archive, replace=True)
        self.assertEqual((self.archive / item["file"]).read_bytes(), PDF_BYTES)
        self.assertEqual((self.archive / "manifest.json").read_bytes(), previous_manifest)

    def migrate_to_entries(self):
        rows = load_documents(self.archive)
        entries = self.archive / "entries"
        entries.mkdir(exist_ok=True)
        for row in rows:
            (entries / (row["id"] + ".json")).write_text(json.dumps(row), encoding="utf-8")
        (self.archive / "manifest.json").write_text('{"version":2,"entries":"entries"}\n', encoding="utf-8")

    def test_entry_registry_preserves_metadata_and_import_does_not_rewrite_shared_marker(self):
        self.write_registry([document()])
        previous = load_documents(self.archive)
        self.migrate_to_entries()
        marker = (self.archive / "manifest.json").read_bytes()
        self.assertEqual(load_documents(self.archive), previous)
        source = self.root / "new.pdf"
        source.write_bytes(PDF_BYTES)
        new = document("2026-10-17-second-review")
        import_document(source, new, self.archive)
        self.assertEqual((self.archive / "manifest.json").read_bytes(), marker)
        self.assertEqual({row["id"] for row in load_documents(self.archive)}, {document()["id"], new["id"]})

    def test_entry_replacement_requires_current_metadata_and_pdf_version(self):
        item = document()
        self.write_registry([item])
        self.migrate_to_entries()
        token = document_version(self.archive, item)
        source = self.root / "replacement.pdf"
        source.write_bytes(PDF_BYTES + b"% replaced")
        with self.assertRaisesRegex(ArchiveValidationError, "expected-version"):
            import_document(source, item, self.archive, replace=True)
        updated = {**item, "title": "수정된 공개 제목"}
        import_document(source, updated, self.archive, replace=True, expected_version=token)
        with self.assertRaisesRegex(ArchiveValidationError, "changed since"):
            import_document(source, item, self.archive, replace=True, expected_version=token)
        # A metadata-only concurrent change also invalidates the token.
        token = document_version(self.archive, updated)
        entry = self.archive / "entries" / (item["id"] + ".json")
        entry.write_text(json.dumps({**updated, "summary": "동시에 수정된 요약"}), encoding="utf-8")
        with self.assertRaisesRegex(ArchiveValidationError, "changed since"):
            import_document(source, updated, self.archive, replace=True, expected_version=token)

    def test_parallel_imports_preserve_all_entries_in_both_registry_modes(self):
        for entry_mode in (False, True):
            with self.subTest(entry_mode=entry_mode):
                archive = self.root / ("entries-archive" if entry_mode else "legacy-archive")
                archive.mkdir()
                (archive / "files").mkdir()
                if entry_mode:
                    (archive / "entries").mkdir()
                    (archive / "manifest.json").write_text('{"version":2,"entries":"entries"}')
                barrier = threading.Barrier(4)
                def run(index):
                    source = self.root / f"worker-{entry_mode}-{index}.pdf"
                    source.write_bytes(PDF_BYTES + str(index).encode())
                    row = document(f"2026-10-16-worker-{index}")
                    barrier.wait()
                    import_document(source, row, archive)
                    return row["id"]
                with ThreadPoolExecutor(max_workers=4) as executor:
                    expected = set(executor.map(run, range(4)))
                self.assertEqual({row["id"] for row in load_documents(archive)}, expected)

    def test_entry_write_failure_restores_pdf_and_registration(self):
        item = document()
        self.write_registry([item])
        self.migrate_to_entries()
        source = self.root / "replacement.pdf"
        source.write_bytes(PDF_BYTES + b"% replacement")
        entry = self.archive / "entries" / (item["id"] + ".json")
        previous = entry.read_bytes()
        token = document_version(self.archive, item)
        import os
        real_replace = os.replace
        def fail_entry(source, destination):
            if Path(destination) == entry:
                raise OSError("registration disk failure")
            return real_replace(source, destination)
        with patch("scripts.archive_documents.os.replace", side_effect=fail_entry):
            with self.assertRaisesRegex(OSError, "registration disk failure"):
                import_document(source, item, self.archive, replace=True, expected_version=token)
        self.assertEqual(entry.read_bytes(), previous)
        self.assertEqual((self.archive / item["file"]).read_bytes(), PDF_BYTES)

    def test_entry_registry_rejects_filename_mismatch_symlinks_and_unknown_files(self):
        self.write_registry([document()])
        self.migrate_to_entries()
        entry = self.archive / "entries" / (document()["id"] + ".json")
        other = entry.with_name("wrong-id.json")
        entry.rename(other)
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)
        other.rename(entry)
        entry.rename(self.root / "external-entry.json")
        entry.symlink_to(self.root / "external-entry.json")
        with self.assertRaises(ArchiveValidationError):
            load_documents(self.archive)


if __name__ == "__main__":
    unittest.main()
