"""Validate the explicit public PDF registry and import reviewed PDF documents.

Only files named in explicit registrations are eligible for publication. This module has
no dependency on the site publisher, so the publisher can safely import it.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
from typing import Any

try:
    from .publication_lock import publication_lock
except ImportError:
    from publication_lock import publication_lock


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE_DIR = ROOT / "archive"
SERIES = frozenset({"daily-quantum", "daily-research", "daily-quantum-exercise", "weekly-review", "article", "lecture-notes"})
LANGUAGES = frozenset({"ko", "en"})
REQUIRED_FIELDS = frozenset(
    {"id", "date", "series", "title", "summary", "language", "file", "tags", "public_reviewed"}
)
OPTIONAL_FIELDS = frozenset({"title_en", "summary_en", "source_title", "translation_of", "translation_date"})
PAIRED_BRIEFING_SERIES = frozenset({"daily-research", "daily-quantum"})
TRANSLATION_SERIES = PAIRED_BRIEFING_SERIES | frozenset({"lecture-notes"})
ID_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\Z")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
EMAIL_PATTERN = re.compile(r"[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
URL_PATTERN = re.compile(r"(?:[a-z][a-z0-9+.-]*://|mailto:|www\.)", re.I)
LOCAL_PATH_PATTERN = re.compile(
    r"(?:/(?:Users|home|private|tmp|var|Volumes)/|[A-Z]:[\\/]|\\\\[^\\\s]+\\|(?<!\w)~/)", re.I
)


class ArchiveValidationError(ValueError):
    """The registry or input is not safe to publish."""


def _fail(message: str) -> None:
    raise ArchiveValidationError(message)


def _reject_symlink_components(path: Path) -> None:
    """Reject linked files and directories, retaining macOS system aliases.

    macOS exposes its normal temporary directory through /var -> /private/var.
    Those three OS-owned aliases are accepted; user-created links below them
    are checked just as they are under /Users.
    """
    absolute = path.absolute()
    system_aliases = {"/var": "/private/var", "/tmp": "/private/tmp", "/etc": "/private/etc"}
    for component in reversed((absolute, *absolute.parents)):
        if component.is_symlink():
            if (
                sys.platform == "darwin"
                and str(component) in system_aliases
                and str(component.resolve()) == system_aliases[str(component)]
            ):
                continue
            _fail(f"Symlinks are not allowed in archive/input paths: {component}")


def _check_directory(path: Path, *, allow_missing: bool = False) -> None:
    _reject_symlink_components(path)
    if not path.exists():
        if allow_missing:
            return
        _fail(f"Directory does not exist: {path}")
    if not path.is_dir():
        _fail(f"Expected a directory: {path}")


def _check_pdf(path: Path) -> None:
    _reject_symlink_components(path)
    try:
        mode = path.stat().st_mode
    except OSError as exc:
        _fail(f"PDF is unavailable: {path}: {exc.strerror}")
    if not stat.S_ISREG(mode):
        _fail(f"PDF must be a regular file: {path}")
    try:
        with path.open("rb") as handle:
            if handle.read(5) != b"%PDF-":
                _fail(f"File does not have a PDF header: {path}")
    except OSError as exc:
        _fail(f"Could not read PDF: {path}: {exc.strerror}")


def _check_text(value: Any, field: str, limit: int) -> None:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        _fail(f"{field} must be nonempty text of at most {limit} characters")
    if value != value.strip() or any(ord(char) < 32 for char in value):
        _fail(f"{field} must be a single line without surrounding whitespace")
    if EMAIL_PATTERN.search(value):
        _fail(f"{field} contains an email address; use public display text only")
    if URL_PATTERN.search(value):
        _fail(f"{field} contains a URL; use public display text only")
    if LOCAL_PATH_PATTERN.search(value):
        _fail(f"{field} contains a local path; use public display text only")


def _validate_metadata(document: Any) -> None:
    if not isinstance(document, dict):
        _fail("Each document must be an object")
    missing = REQUIRED_FIELDS - document.keys()
    unknown = document.keys() - REQUIRED_FIELDS - OPTIONAL_FIELDS
    if missing:
        _fail(f"Document is missing required fields: {', '.join(sorted(missing))}")
    if unknown:
        _fail(f"Unknown document fields: {', '.join(sorted(unknown))}")
    if document["public_reviewed"] is not True:
        _fail("public_reviewed must be true after the PDF and display text are reviewed for public release")
    document_id = document["id"]
    if not isinstance(document_id, str) or len(document_id) > 120 or not ID_PATTERN.fullmatch(document_id):
        _fail("id must be a lowercase YYYY-MM-DD-slug using letters, digits, and single hyphens (at most 120 characters)")
    issue_date = document["date"]
    if not isinstance(issue_date, str) or not DATE_PATTERN.fullmatch(issue_date):
        _fail("date must use YYYY-MM-DD")
    try:
        date.fromisoformat(issue_date)
    except ValueError:
        _fail("date must be a valid calendar date")
    if not document_id.startswith(issue_date + "-"):
        _fail("id must start with the document date followed by a hyphen")
    if not isinstance(document["series"], str) or document["series"] not in SERIES:
        _fail(f"series must be one of: {', '.join(sorted(SERIES))}")
    if not isinstance(document["language"], str) or document["language"] not in LANGUAGES:
        _fail("language must be ko or en")
    if "translation_of" in document:
        parent = document["translation_of"]
        if (document["series"] not in TRANSLATION_SERIES or not isinstance(parent, str)
                or len(parent) > 120 or not ID_PATTERN.fullmatch(parent) or parent == document_id):
            _fail("translation_of must identify another lecture note, Daily Research Brief or Daily Quantum Brief")
    if "translation_date" in document:
        translated = document["translation_date"]
        if (document["series"] not in PAIRED_BRIEFING_SERIES or "translation_of" not in document
                or not isinstance(translated, str) or not DATE_PATTERN.fullmatch(translated)):
            _fail("translation_date requires a translated Daily Research Brief or Daily Quantum Brief and YYYY-MM-DD")
        try:
            translated_date = date.fromisoformat(translated)
        except ValueError:
            _fail("translation_date must be a valid calendar date")
        if translated_date < date.fromisoformat(issue_date):
            _fail("translation_date must not precede the original issue date")
    if document["file"] != f"files/{document_id}.pdf":
        _fail("file must be exactly files/<id>.pdf")
    for field, limit in (("title", 240), ("summary", 1600), ("title_en", 240), ("summary_en", 1600), ("source_title", 240)):
        if field in document:
            _check_text(document[field], field, limit)
    tags = document["tags"]
    if not isinstance(tags, list) or len(tags) > 12:
        _fail("tags must be a list of at most 12 text labels")
    for tag in tags:
        _check_text(tag, "tag", 48)
    if len(set(tags)) != len(tags):
        _fail("tags must not contain duplicates")


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _validate_translation_pairs(documents: list[dict[str, Any]]) -> None:
    by_id = {document["id"]: document for document in documents}
    translated = set()
    for document in documents:
        parent_id = document.get("translation_of")
        if parent_id is None:
            continue
        if not isinstance(parent_id, str):
            _fail("translation_of must be an explicit document identity")
        parent = by_id.get(parent_id)
        if (not parent or document["series"] not in TRANSLATION_SERIES
                or parent["series"] != document["series"] or "translation_of" in parent
                or parent["language"] not in LANGUAGES or document["language"] not in LANGUAGES
                or parent["language"] == document["language"] or parent_id in translated):
            _fail(f"Invalid translation pair: {document['id']}")
        if document["series"] in PAIRED_BRIEFING_SERIES:
            if (document["date"] != parent["date"]
                    or document["id"] != parent_id + "-" + document["language"]):
                _fail(f"Briefing translation must retain its exact original issue: {document['id']}")
        translated.add(parent_id)


def _briefing_pdf_variant(document: dict[str, Any]) -> dict[str, Any]:
    """Normalize one explicit physical PDF without reading or changing its bytes."""
    identity, language = document.get("id"), document.get("language")
    if (not isinstance(identity, str) or len(identity) > 120 or not ID_PATTERN.fullmatch(identity)
            or not isinstance(language, str) or language not in LANGUAGES):
        _fail("Invalid briefing PDF identity or language")
    expected_file = f"files/{identity}.pdf"
    expected_href = "archive/" + expected_file
    if ("file" in document and document["file"] != expected_file
            or "href" in document and document["href"] != expected_href
            or "file" not in document and "href" not in document):
        _fail("Briefing PDF must retain its exact registered file and public href")
    issue_date = document.get("date")
    if not isinstance(issue_date, str) or not DATE_PATTERN.fullmatch(issue_date):
        _fail("Invalid briefing PDF issue date")
    try:
        date.fromisoformat(issue_date)
    except ValueError:
        _fail("Invalid briefing PDF issue date")
    if not identity.startswith(issue_date + "-"):
        _fail("Briefing PDF identity must retain its issue date")
    result = {"id": identity, "language": language, "href": expected_href, "date": issue_date}
    if "translation_date" in document:
        translated = document["translation_date"]
        if not isinstance(translated, str) or not DATE_PATTERN.fullmatch(translated):
            _fail("Invalid briefing PDF translation date")
        try:
            if date.fromisoformat(translated) < date.fromisoformat(issue_date):
                _fail("Briefing PDF translation date precedes its issue date")
        except ValueError:
            _fail("Invalid briefing PDF translation date")
        result["translation_date"] = translated
    if "sha256" in document:
        if not isinstance(document["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", document["sha256"]):
            _fail("Invalid briefing PDF checksum")
        result["sha256"] = document["sha256"]
    if "size_bytes" in document:
        if type(document["size_bytes"]) is not int or document["size_bytes"] < 1:
            _fail("Invalid briefing PDF byte size")
        result["size_bytes"] = document["size_bytes"]
    return result


def briefing_pdf_variants(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Return actual native PDFs from one logical briefing, with singleton fallback.

    Page-relative prefixes and page-language ordering belong to the renderer.
    An English original remains the canonical issue when Korean arrives later.
    """
    if "pdf_variants" not in document:
        return [_briefing_pdf_variant(document)]
    variants = document["pdf_variants"]
    if document.get("series") not in PAIRED_BRIEFING_SERIES or not isinstance(variants, list) or len(variants) != 2:
        _fail("Only a paired Daily Research Brief or Daily Quantum Brief may have two PDF variants")
    allowed = {"id", "language", "href", "date", "translation_date", "sha256", "size_bytes"}
    if any(not isinstance(row, dict) or set(row) - allowed for row in variants):
        _fail("Invalid briefing PDF variant fields")
    normalized = [_briefing_pdf_variant(row) for row in variants]
    native = _briefing_pdf_variant(document)
    if (any(normalized[0].get(key) != value for key, value in native.items())
            or {row["language"] for row in normalized} != LANGUAGES
            or normalized[1]["id"] != document["id"] + "-" + normalized[1]["language"]
            or normalized[1]["date"] != document["date"]):
        _fail("Briefing PDF variants must preserve one exact native issue")
    return normalized


def project_briefing_documents(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Derive logical DRB/DQB issues from physical raw or published document rows.

    Physical registrations, PDF staging, editions and archive-manifest stay flat.
    A previously projected canonical view is accepted after the same variant
    validation, so nested renderers need not reconstruct the physical list.
    Derived fields never grant publication eligibility or change lectures.
    """
    if not isinstance(documents, list) or any(not isinstance(row, dict) for row in documents):
        _fail("Briefing projection requires physical document rows")
    identities = [row.get("id") for row in documents]
    if any(not isinstance(identity, str) for identity in identities) or len(set(identities)) != len(identities):
        _fail("Briefing projection requires unique document identities")
    _validate_translation_pairs(documents)
    translations = {row["translation_of"]: row for row in documents
                    if row.get("series") in PAIRED_BRIEFING_SERIES and row.get("translation_of")}
    projected = []
    for document in documents:
        if document.get("series") in PAIRED_BRIEFING_SERIES and document.get("translation_of"):
            continue
        logical = deepcopy(document)
        translation = translations.get(document["id"])
        if "pdf_variants" in document:
            if translation is not None:
                _fail("Briefing projection mixes a logical pair and a physical child")
            logical["pdf_variants"] = briefing_pdf_variants(document)
        if translation is not None:
            logical["pdf_variants"] = [_briefing_pdf_variant(document), _briefing_pdf_variant(translation)]
        projected.append(logical)
    return projected


def load_documents(archive_dir: Path) -> list[dict[str, Any]]:
    """Return validated, explicitly registered public PDFs, newest first.

    A missing or zero-byte manifest initializes an empty registry. Extra files
    in archive/files are never discovered or returned automatically. Version 1
    reads the legacy documents list; version 2 reads one JSON per entries/ file.
    """
    archive_dir = Path(archive_dir)
    _check_directory(archive_dir, allow_missing=True)
    _check_directory(archive_dir / "files", allow_missing=True)
    manifest_path = archive_dir / "manifest.json"
    _reject_symlink_components(manifest_path)
    if not manifest_path.exists():
        return []
    if not manifest_path.is_file():
        _fail("manifest.json must be a regular file")
    try:
        raw = manifest_path.read_text(encoding="utf-8")
        if not raw.strip():
            return []
        manifest = json.loads(raw, object_pairs_hook=_unique_json_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        _fail(f"Could not read archive manifest: {exc}")
    if isinstance(manifest, dict) and type(manifest.get("version")) is int and manifest["version"] == 2:
        if manifest != {"version": 2, "entries": "entries"}:
            _fail("Version 2 registry must contain exactly version:2 and entries:entries")
        entries = archive_dir / "entries"
        _check_directory(entries)
        documents = []
        for entry in sorted(entries.iterdir()):
            _reject_symlink_components(entry)
            if not entry.is_file() or entry.suffix != ".json":
                _fail("Archive entries must contain only regular JSON registrations")
            try:
                document = json.loads(entry.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object)
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                _fail(f"Could not read archive entry {entry.name}: {exc}")
            _validate_metadata(document)
            if entry.name != document["id"] + ".json":
                _fail("Archive entry filename must match its document id")
            documents.append(document)
    elif not isinstance(manifest, dict) or set(manifest) != {"version", "documents"}:
        _fail("Manifest must contain exactly version and documents")
    else:
        if type(manifest["version"]) is not int or manifest["version"] != 1:
            _fail("Manifest version must be 1 or 2")
        documents = manifest["documents"]
    if not isinstance(documents, list):
        _fail("Manifest documents must be a list")
    seen: set[str] = set()
    for document in documents:
        _validate_metadata(document)
        if document["id"] in seen:
            _fail(f"Duplicate document id: {document['id']}")
        seen.add(document["id"])
        pdf_path = archive_dir / document["file"]
        if not pdf_path.resolve().is_relative_to(archive_dir.resolve()):
            _fail("PDF path must remain inside the archive directory")
        _check_pdf(pdf_path)
    _validate_translation_pairs(documents)
    return sorted(documents, key=lambda document: (document["date"], document["id"]), reverse=True)


def _write_manifest_atomic(archive_dir: Path, documents: list[dict[str, Any]]) -> None:
    manifest = {"version": 1, "documents": sorted(documents, key=lambda item: (item["date"], item["id"]), reverse=True)}
    fd, temporary_name = tempfile.mkstemp(prefix=".manifest-", suffix=".json", dir=archive_dir)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, archive_dir / "manifest.json")
    finally:
        temporary_path.unlink(missing_ok=True)


def document_version(archive_dir: Path, document: dict[str, Any]) -> str:
    """Optimistic concurrency token for both metadata and PDF bytes."""
    payload = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    checksum = hashlib.sha256((Path(archive_dir) / document["file"]).read_bytes()).digest()
    return hashlib.sha256(payload + b"\0" + checksum).hexdigest()


def import_document(
    input_pdf: Path,
    document: dict[str, Any],
    archive_dir: Path = DEFAULT_ARCHIVE_DIR,
    *,
    replace: bool = False,
    expected_sha256: str | None = None,
    expected_version: str | None = None,
) -> Path:
    """Serialize a reviewed import and roll back ordinary write failures.

    --replace can replace the PDF of an existing registry entry only. An
    unregistered file is never overwritten, even when replace is requested.
    Git integration and release snapshots protect cross-checkout publication;
    a filesystem lock alone is not a distributed transaction or power-loss WAL.
    """
    archive_dir = Path(archive_dir)
    _check_directory(archive_dir, allow_missing=True)
    with publication_lock(archive_dir / ".publication.lock"):
        return _import_document_locked(input_pdf, document, archive_dir, replace=replace,
                                       expected_sha256=expected_sha256, expected_version=expected_version)


def _import_document_locked(input_pdf, document, archive_dir, *, replace=False, expected_sha256=None, expected_version=None):
    input_pdf = Path(input_pdf)
    _validate_metadata(document)
    _check_pdf(input_pdf)
    documents = load_documents(archive_dir)
    existing = next((item for item in documents if item["id"] == document["id"]), None)
    if existing is not None and not replace:
        _fail(f"Document id already exists: {document['id']}; use --replace to update it")
    files_dir = archive_dir / "files"
    _check_directory(files_dir, allow_missing=True)
    destination = archive_dir / document["file"]
    _reject_symlink_components(destination)
    if destination.exists() and existing is None:
        _fail(f"Refusing to overwrite an unregistered file: {destination}")
    marker = archive_dir / "manifest.json"
    marker_text = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
    entry_mode = bool(marker_text) and json.loads(marker_text).get("version") == 2
    if expected_sha256 is not None and (not isinstance(expected_sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", expected_sha256)):
        _fail("expected_sha256 must be the previous PDF's lowercase SHA-256")
    if existing is not None and entry_mode and expected_version is None:
        _fail("Replacing a registered document requires --expected-version to reject stale metadata or PDF edits")
    if expected_version is not None:
        if (not isinstance(expected_version, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_version)
                or existing is None or document_version(archive_dir, existing) != expected_version):
            _fail("The registered document changed since the edit started; inspect its current version before replacing")
    if expected_sha256 is not None:
        if existing is None or hashlib.sha256(destination.read_bytes()).hexdigest() != expected_sha256:
            _fail("The registered PDF changed since the edit started; refresh before replacing")
    updated = [item for item in documents if item["id"] != document["id"]] + [document]
    _validate_translation_pairs(updated)
    archive_dir.mkdir(parents=True, exist_ok=True)
    files_dir.mkdir(exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".incoming-", suffix=".pdf", dir=files_dir)
    os.close(fd)
    temporary_path = Path(temporary_name)
    backup_path: Path | None = None
    installed = False
    try:
        shutil.copyfile(input_pdf, temporary_path)
        _check_pdf(temporary_path)
        if existing is not None:
            # Preserve the exact old bytes before replacing the mutable legacy
            # URL. An interrupted import can leave a harmless immutable edition,
            # but can never destroy the only copy of the old notebook's PDF.
            if destination.read_bytes() != temporary_path.read_bytes():
                try:
                    from .pdf_editions import preserve_previous
                except ImportError:
                    from pdf_editions import preserve_previous
                preserve_previous(archive_dir, existing["id"], destination)
            backup_fd, backup_name = tempfile.mkstemp(prefix=".previous-", suffix=".pdf", dir=files_dir)
            os.close(backup_fd)
            backup_path = Path(backup_name)
            shutil.copyfile(destination, backup_path)
        os.replace(temporary_path, destination)
        installed = True
        if entry_mode:
            entry = archive_dir / "entries" / (document["id"] + ".json")
            _reject_symlink_components(entry)
            descriptor, name = tempfile.mkstemp(prefix=".entry-", suffix=".json", dir=archive_dir)
            pending = Path(name)
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                    json.dump(document, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(pending, entry)
            finally:
                pending.unlink(missing_ok=True)
        else:
            _write_manifest_atomic(archive_dir, updated)
    except BaseException:
        if installed:
            if backup_path is not None:
                os.replace(backup_path, destination)
            else:
                destination.unlink(missing_ok=True)
        raise
    finally:
        temporary_path.unlink(missing_ok=True)
        if backup_path is not None:
            backup_path.unlink(missing_ok=True)
    return destination


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "inspect":
        parser = argparse.ArgumentParser(description="Read a registered document's current concurrency token")
        parser.add_argument("id")
        parser.add_argument("--archive-dir", type=Path, default=DEFAULT_ARCHIVE_DIR)
        args = parser.parse_args(arguments[1:])
        try:
            with publication_lock(args.archive_dir / ".publication.lock"):
                document = next((row for row in load_documents(args.archive_dir) if row["id"] == args.id), None)
                if document is None:
                    _fail("Unknown archive document id")
                print(json.dumps({"id": document["id"], "version": document_version(args.archive_dir, document)}, ensure_ascii=False))
        except (ArchiveValidationError, OSError, ValueError, TimeoutError) as error:
            parser.exit(1, f"Archive inspection failed: {error}\n")
        return 0
    parser = argparse.ArgumentParser(description="Import a PDF reviewed for publication into the review archive")
    parser.add_argument("input_pdf", type=Path, help="PDF file supplied by the user")
    parser.add_argument("--archive-dir", type=Path, default=DEFAULT_ARCHIVE_DIR)
    parser.add_argument("--date", required=True, help="Publication date, YYYY-MM-DD")
    parser.add_argument("--series", required=True, choices=sorted(SERIES))
    parser.add_argument("--title", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--language", required=True, choices=sorted(LANGUAGES))
    parser.add_argument("--id", required=True, help="YYYY-MM-DD-lowercase-slug")
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument("--title-en")
    parser.add_argument("--summary-en")
    parser.add_argument("--source-title", help="Public series or publication title, without email metadata")
    parser.add_argument("--translation-of", help="ID of the original lecture note, Daily Research Brief or Daily Quantum Brief PDF")
    parser.add_argument("--translation-date", help="Explicit DRB/DQB translation date, YYYY-MM-DD; original issue date is unchanged")
    parser.add_argument("--public-reviewed", action="store_true", required=True, help="Confirm the entire PDF and display metadata have been reviewed for public release")
    parser.add_argument("--replace", action="store_true", help="Replace an existing registered document with the same id")
    parser.add_argument("--expected-sha256", help="Optional additional check against the previous PDF SHA-256")
    parser.add_argument("--expected-version", help="Token returned by inspect; required to replace a per-document registration")
    args = parser.parse_args(arguments)
    document = {
        "id": args.id,
        "date": args.date,
        "series": args.series,
        "title": args.title,
        "summary": args.summary,
        "language": args.language,
        "file": f"files/{args.id}.pdf",
        "tags": args.tag,
        "public_reviewed": args.public_reviewed,
    }
    for field in OPTIONAL_FIELDS:
        value = getattr(args, field)
        if value is not None:
            document[field] = value
    try:
        destination = import_document(args.input_pdf, document, args.archive_dir, replace=args.replace,
                                      expected_sha256=args.expected_sha256, expected_version=args.expected_version)
    except (ArchiveValidationError, OSError, TimeoutError) as exc:
        parser.exit(1, f"Archive import failed: {exc}\n")
    print(f"Imported {document['id']}: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
