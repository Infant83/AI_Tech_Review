"""Reconcile DQE lecture work locally, without writing records or contacting the site.

Run python3 -B scripts/dqe_lecture_queue.py --anchor ISSUE_ID --json
Optionally add --published "$PRIVATE/dqe-publication.json" to consult a
separate snapshot from HTTPS verification. Its structure is shown below.

    {"verified": [{...all ten record fields...,
                   "verified_at": "2026-12-29T10:00:00+09:00",
                   "url": "https://infant83.io/AI_Tech_Review/lectures/example/",
                   "checks": {"ko": true, "en": true, "notes": true, "resources": true}}],
     "unpublished": ["2026-12-30-daily-quantum-exercise"]}

The guide hashes identify the two source files before site decoration. The four
checks attest to the corresponding live pages and byte-verified PDF and ZIP.
Omission means unknown. Replace old evidence per issue after rechecking.
Exit 0 includes pending work, 1 indicates integrity problems, 2 invalid input.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from . import archive_documents as archive
    from .document_archive_site import LECTURE_BUNDLES
    from .reader_engagement_publish import REVIEWED_STUDY_ARCHIVES, SITE_ROOT
else:
    import archive_documents as archive
    from document_archive_site import LECTURE_BUNDLES
    from reader_engagement_publish import REVIEWED_STUDY_ARCHIVES, SITE_ROOT

ROOT = Path(__file__).resolve().parents[1]
RECORDS = Path("daily_research_review/dqe-labs/independent")
SERIES = "daily-quantum-exercise"
ASSETS = {
    "notes_sha256": "notes.pdf",
    "resources_sha256": "resources.zip",
    "guide_ko_sha256": "index.html",
    "guide_en_sha256": "en/index.html",
}
FIELDS = ("issue_id", "issue_date", "issue_sha256", "entry_sha256", "lecture_id", "href", *ASSETS)
ROUTE = re.compile(r"lectures/[a-z0-9]+(?:-[a-z0-9]+)*/")


def read_json(path):
    archive._reject_symlink_components(path)
    if not path.is_file():
        raise ValueError("Missing JSON file")
    data = path.read_bytes()
    doc = json.loads(data.decode("utf-8"), object_pairs_hook=archive._unique_json_object)
    if not isinstance(doc, dict):
        raise ValueError("Expected a JSON object")
    return doc, hashlib.sha256(data).hexdigest()


def digest(path):
    archive._reject_symlink_components(path)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError("Missing or empty file")
    result = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def valid_record(row):
    return (isinstance(row, dict)
            and all(isinstance(row.get(k), str) for k in FIELDS)
            and archive.ID_PATTERN.fullmatch(row["issue_id"])
            and archive.ID_PATTERN.fullmatch(row["lecture_id"])
            and row["issue_date"] == row["issue_id"][:10]
            and ROUTE.fullmatch(row["href"])
            and all(re.fullmatch("[0-9a-f]{64}", row[k]) for k in FIELDS if k.endswith("_sha256")))


def publication_evidence(path):
    if path is None:
        return {}
    snapshot, _ = read_json(path)
    if (set(snapshot) - {"verified", "unpublished"}
            or not all(isinstance(rows, list) for rows in snapshot.values())):
        raise ValueError("Expected a publication snapshot")
    evidence = {}
    for issue in snapshot.get("unpublished", []):
        if not isinstance(issue, str) or not archive.ID_PATTERN.fullmatch(issue):
            raise ValueError("Invalid unpublished issue")
        evidence[issue] = None
    for row in snapshot.get("verified", []):
        if (not valid_record(row) or row.get("url") != SITE_ROOT + row["href"]
                or not isinstance(row.get("verified_at"), str)
                or datetime.fromisoformat(row["verified_at"].replace("Z", "+00:00")).tzinfo is None
                or not isinstance(row.get("checks"), dict)
                or not all(row["checks"].get(key) is True for key in ("ko", "en", "notes", "resources"))):
            raise ValueError("Incomplete publication evidence")
        issue = row["issue_id"]
        if issue in evidence and row != evidence[issue]:
            raise ValueError("Conflicting publication evidence")
        evidence[issue] = row
    return evidence


def read_entries(root):
    folder = root / "archive/entries"
    archive._check_directory(folder)
    entries, errors = {}, []
    for path in sorted(folder.glob("*.json")):
        try:
            doc, sha = read_json(path)
        except (OSError, ValueError):
            errors.append(f"invalid_entry:{path.stem}")
            continue
        if doc.get("id") != path.stem:
            errors.append(f"entry_id_mismatch:{path.stem}")
            continue
        entries[path.stem] = (doc, sha)
    return entries, errors


def registered_pdf(root, doc, series, label, problems):
    if doc.get("series") != series:
        problems.append(f"wrong_{label}_series")
    if doc.get("public_reviewed") is not True:
        problems.append(f"{label}_not_reviewed")
        return None
    try:
        archive._validate_metadata(doc)
    except ValueError:
        problems.append(f"invalid_{label}_metadata")
        return None
    try:
        path = root / "archive" / doc["file"]
        archive._check_pdf(path)
        return digest(path)
    except (OSError, ValueError):
        problems.append(f"missing_or_invalid_{label}_pdf")
        return None


def lecture_assets(root, spec, current, reviewed, problems):
    source = spec.get("source")
    if not isinstance(source, str) or not source or Path(source).is_absolute() or ".." in Path(source).parts:
        problems.append("invalid_source")
        return
    if not set(ASSETS.values()).issubset(spec.get("files", ())):
        problems.append("incomplete_lecture_allowlist")
    for field, name in ASSETS.items():
        try:
            current[field] = digest(root / source / name)
        except (OSError, ValueError):
            problems.append("missing_or_invalid_" + field.removesuffix("_sha256"))
    if ("resources_sha256" in current and
            reviewed.get(current["href"] + "resources.zip") != current["resources_sha256"]):
        problems.append("resources_not_reviewed")


def inspect_queue(root, bundles, reviewed, *, anchor=None, published=None):
    """Join by full original issue ID, retaining orphans and all pre-anchor repairs."""
    evidence = publication_evidence(published)
    entries, errors = read_entries(root)
    originals = {key for key, (doc, _) in entries.items() if doc.get("series") == SERIES}
    if anchor and anchor not in originals:
        errors.append("unknown_anchor")
    assignments = defaultdict(list)
    routes = Counter(spec.get("href") for spec in bundles.values())
    sources = Counter(spec.get("source") for spec in bundles.values())
    for lid, spec in bundles.items():
        if "dqe_issue" in spec:
            issue = spec["dqe_issue"]
            if isinstance(issue, str) and archive.ID_PATTERN.fullmatch(issue):
                assignments[issue].append(lid)
            else:
                errors.append(f"invalid_issue_reference:{lid}")
    for lid, (doc, _) in entries.items():
        if (doc.get("series") == "lecture-notes" and "DQE" in (doc.get("tags") or [])
                and not bundles.get(lid, {}).get("dqe_issue")):
            errors.append(f"unmapped_lecture:{lid}")

    records = root / RECORDS
    archive._check_directory(records, allow_missing=True)
    saved = {p.parent.name for p in records.glob("*/record.json")}
    issues = []
    for issue in sorted(originals | assignments.keys() | saved | evidence.keys()):
        problems, changes = [], []
        doc, entry_sha = entries.get(issue, ({}, None))
        current = {"issue_id": issue, "issue_date": doc.get("date", issue[:10]),
                   "entry_sha256": entry_sha}
        if not doc:
            problems.append("missing_issue")
        else:
            current["issue_sha256"] = registered_pdf(root, doc, SERIES, "issue", problems)

        ids = assignments.get(issue, [])
        if len(ids) > 1:
            problems.append("duplicate_lectures")
        elif ids:
            lid = ids[0]
            spec = bundles[lid]
            href = spec.get("href", "")
            current.update(lecture_id=lid, href=href)
            if not isinstance(href, str) or not ROUTE.fullmatch(href):
                problems.append("invalid_href")
            else:
                if routes[href] > 1:
                    problems.append("duplicate_href")
                if sources[spec.get("source")] > 1:
                    problems.append("duplicate_source")
                lecture_assets(root, spec, current, reviewed, problems)
            if lid not in entries:
                problems.append("missing_lecture_entry")
            else:
                lecture = entries[lid][0]
                archive_sha = registered_pdf(root, lecture, "lecture-notes", "lecture", problems)
                if archive_sha and current.get("notes_sha256") != archive_sha:
                    problems.append("archive_notes_mismatch")
        elif issue in saved or evidence.get(issue):
            problems.append("missing_lecture_mapping")

        if issue in saved:
            try:
                record, _ = read_json(records / issue / "record.json")
                if not valid_record(record) or record["issue_id"] != issue:
                    raise ValueError("Invalid record")
                changes = [f"changed_{k}" for k in FIELDS if k in current and current[k] != record[k]]
            except (ValueError, OSError):
                problems.append("invalid_record")
        elif ids:
            changes.append("missing_record")

        state = "blocked" if problems else "revision" if changes else "ready" if ids else "new"
        publication = "unknown"
        if issue in evidence:
            proof = evidence[issue]
            if proof is None:
                publication = "unpublished"
            elif all(current.get(k) == proof[k] for k in FIELDS):
                publication = "verified"
            else:
                publication = "stale"
        issues.append({**current, "state": state, "publication": publication,
                       "after_anchor": issue > anchor if anchor in originals else None,
                       "reasons": problems + changes})
    return {"anchor": anchor, "errors": errors, "issues": issues}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--anchor", help="Original issue ID. Mark later issues and retain earlier repairs.")
    parser.add_argument("--published", type=Path, help="Private verification snapshot")
    parser.add_argument("--json", action="store_true", help="Include current source digests")
    args = parser.parse_args(argv)
    try:
        report = inspect_queue(ROOT, LECTURE_BUNDLES, REVIEWED_STUDY_ARCHIVES,
                               anchor=args.anchor, published=args.published)
    except (ValueError, OSError):
        parser.error("Cannot read registry or publication evidence. Check JSON, IDs, paths and verification.")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for error in report["errors"]:
            print("ERROR", error)
        for row in report["issues"]:
            print(row["issue_id"], row["state"], row["publication"],
                  "after_anchor" if row["after_anchor"] else "", *row["reasons"])
    return int(bool(report["errors"]) or any(row["state"] == "blocked" for row in report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
