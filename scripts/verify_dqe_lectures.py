"""Verify live DQE lectures and save successful checks outside the repository.

Check deployment separately before running this command.
python3 -B scripts/verify_dqe_lectures.py --site output/CANDIDATE/site --published "$PRIVATE/dqe-publication.json" [--issue ORIGINAL_ID]
Without --issue, check every locally ready lecture. Failures retain old evidence.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
from http.client import HTTPException
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.parse import urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from . import dqe_lecture_queue as queue
else:
    import dqe_lecture_queue as queue


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, limit):
    # Only canonical URLs constructed from validated registry IDs are requested.
    if not url.startswith(queue.SITE_ROOT):
        raise ValueError("Unexpected host or site path")
    request = Request(url, headers={"X-ATRL-Internal": "1", "Cache-Control": "no-cache",
                                    "User-Agent": "ATRL-DQE-verification"})
    with build_opener(NoRedirect()).open(request, timeout=30) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Unexpected HTTP response")
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Unexpected response size")
        return data


class Page(HTMLParser):
    """Compare visible text and link targets despite injected analytics scripts."""
    def __init__(self, data, url):
        super().__init__()
        self.url = url
        self.lang = self.canonical = self.item = None
        self.in_title = self.in_body = self.skip = False
        self.title, self.body, self.links = [], [], []
        self.feed(data.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base":
            raise ValueError("Unexpected page base")
        if tag == "html":
            self.lang = attrs.get("lang")
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href")
        elif tag == "title" and not self.in_body:
            self.in_title = True
        elif tag == "body":
            self.in_body = True
        elif tag in {"script", "style"}:
            self.skip = True
        elif tag == "li":
            self.item = attrs.get("id")
        elif tag == "a" and self.in_body and attrs.get("href"):
            self.links.append((self.item, urljoin(self.url, attrs["href"])))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "body":
            self.in_body = False
        elif tag in {"script", "style"}:
            self.skip = False
        elif tag == "li":
            self.item = None

    def handle_data(self, text):
        if self.in_title:
            self.title.extend(text.split())
        elif self.in_body and not self.skip:
            self.body.extend(text.split())

    def guide(self, lang, required):
        if (self.lang != lang or self.canonical != self.url or not self.title or not self.body
                or not required.issubset(target for _, target in self.links)):
            raise ValueError(f"Invalid {lang} page or download links")
        return self.title, self.body, self.links

    def listed(self, lid):
        return [target for item, target in self.links if item == lid]


def pages(site, path):
    url = queue.SITE_ROOT + path
    candidate = (site / path / "index.html").read_bytes()
    return Page(candidate, url), Page(fetch(url, len(candidate) + 512_000), url)


def verify_one(site, row, shelves):
    if row["state"] != "ready":
        raise ValueError("Local lecture is not ready")
    href, lid = row["href"], row["lecture_id"]
    base = queue.SITE_ROOT + href
    source = queue.ROOT / queue.LECTURE_BUNDLES[lid]["source"]
    archive_pdf = f"archive/files/{lid}.pdf"
    for lang, suffix in (("ko", ""), ("en", "en/")):
        path = href + suffix
        guide = (source / suffix / "index.html").read_bytes()
        if hashlib.sha256(guide).hexdigest() != row[f"guide_{lang}_sha256"]:
            raise ValueError(f"Changed {lang} source")
        downloads = {base + "notes.pdf", base + "resources.zip"}
        original = Page(guide, base + suffix).guide(lang, downloads)
        candidate, live = pages(site, path)
        if candidate.guide(lang, downloads) != original or live.guide(lang, downloads) != original:
            raise ValueError(f"{lang} title, body or links differ")
        if lang not in shelves:
            shelves[lang] = pages(site, "lectures/" + suffix)
        expected, actual = (page.listed(lid) for page in shelves[lang])
        required = {base + suffix, base + "resources.zip", queue.SITE_ROOT + archive_pdf}
        if actual != expected or not required.issubset(actual):
            raise ValueError(f"Missing or changed {lang} lecture listing")

    for path, key in ((href + "notes.pdf", "notes_sha256"), (href + "resources.zip", "resources_sha256"),
                      (archive_pdf, "notes_sha256"), (f"archive/files/{row['issue_id']}.pdf", "issue_sha256")):
        local = site / path
        if (queue.digest(local) != row[key]
                or hashlib.sha256(fetch(queue.SITE_ROOT + path, local.stat().st_size)).hexdigest() != row[key]):
            raise ValueError(f"File hash mismatch for {path}")
    return {**{k: row[k] for k in queue.FIELDS}, "url": base,
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "checks": dict(ko=True, en=True, notes=True, resources=True)}


def previous(path):
    return path.read_bytes() if path.exists() else None


def save(path, before, evidence):
    snapshot = {"verified": [row for _, row in sorted(evidence.items()) if row],
                "unpublished": sorted(issue for issue, row in evidence.items() if row is None)}
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
        if previous(path) != before:
            raise ValueError("Verification file changed during checks. No update saved.")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def verify(site, published, issue=None):
    queue.archive._reject_symlink_components(published)
    if (published.suffix != ".json" or published.resolve().is_relative_to(queue.ROOT.resolve())
            or published.resolve().is_relative_to(site.resolve())):
        raise ValueError("Use a private JSON file outside the repository and candidate site")
    before = previous(published)
    evidence = queue.publication_evidence(published if before is not None else None)
    report = queue.inspect_queue(queue.ROOT, queue.LECTURE_BUNDLES, queue.REVIEWED_STUDY_ARCHIVES)
    rows = [r for r in report["issues"] if (r["issue_id"] == issue if issue else r["state"] == "ready")]
    if not rows:
        raise ValueError("No matching lecture")
    shelves, updates, errors = {}, {}, {}
    for row in rows:
        key = row["issue_id"]
        try:
            updates[key] = verify_one(site, row, shelves)
        except (ValueError, OSError, HTTPException) as exc:
            errors[key] = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
    if updates:
        save(published, before, {**evidence, **updates})
    return sorted(updates), errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", required=True, type=Path, help="Decorated candidate site directory")
    parser.add_argument("--published", required=True, type=Path, help="Private JSON path outside the repository")
    parser.add_argument("--issue", help="Check only this original DQE ID")
    args = parser.parse_args(argv)
    try:
        updated, errors = verify(args.site, args.published, args.issue)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    for key in updated:
        print("verified", key)
    for key, error in errors.items():
        print("failed", key, error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
