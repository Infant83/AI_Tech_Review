"""No live requests. The fake site has separate source, candidate and public bytes."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import verify_dqe_lectures as verifier


queue = verifier.queue
BASE = queue.SITE_ROOT
FIRST = "2027-01-02-daily-quantum-exercise"
SECOND = FIRST + "-supplement"


class VerificationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "repo"
        self.site = self.root / "candidate/site"
        self.published = self.root.parent / "private/evidence.json"
        self.remote, self.bundles, self.rows = {}, {}, []
        self.shelves = {"lectures/": "", "lectures/en/": ""}
        self.prepare(FIRST, "first")
        self.prepare(SECOND, "second")
        for path, items in self.shelves.items():
            self.publish(path, f"<body><ol>{items}</ol></body>".encode())
        self.mock(queue, "ROOT", self.root)
        self.mock(queue, "LECTURE_BUNDLES", self.bundles)
        self.mock(queue, "inspect_queue", lambda *args: {"errors": [], "issues": self.rows})
        self.mock(verifier, "fetch", lambda url, limit: self.remote[url][:limit+1])
        self.mock("socket.socket", "connect", lambda *args: self.fail("Network access"))

    def mock(self, obj, name, value):
        p = patch(obj + "." + name, value) if isinstance(obj, str) else patch.object(obj, name, value)
        p.start()
        self.addCleanup(p.stop)

    def publish(self, path, data):
        candidate = self.site / path
        if path.endswith("/"):
            candidate /= "index.html"
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_bytes(data)
        self.remote[BASE + path] = data

    def prepare(self, issue, slug):
        href = "lectures/" + slug + "/"
        lid = "2027-02-01-dqe-" + slug
        self.bundles[lid] = {"source": "units/" + slug}
        row = dict(state="ready", issue_id=issue, issue_date=issue[:10], lecture_id=lid, href=href,
                   entry_sha256="a"*64)
        self.rows.append(row)
        archive = "archive/files/" + lid + ".pdf"
        for path, data, field in ((href + "notes.pdf", b"notes", "notes_sha256"),
                                  (archive, b"notes", "notes_sha256"),
                                  (href + "resources.zip", b"resources", "resources_sha256"),
                                  (f"archive/files/{issue}.pdf", b"exercise", "issue_sha256")):
            self.publish(path, data)
            row[field] = hashlib.sha256(data).hexdigest()
        for lang, suffix in (("ko", ""), ("en", "en/")):
            url = BASE + href + suffix
            prefix = "../" if suffix else ""
            guide = (f'<html lang="{lang}"><head><title>Title {lang}</title>'
                     f'<link rel="canonical" href="{url}"></head><body><main>'
                     f'<h1>{slug}</h1><p>Exercise {lang}</p>'
                     f'<a href="{prefix}notes.pdf">PDF</a><a href="{prefix}resources.zip">ZIP</a>'
                     f'<a href="#lesson">Lesson</a></main></body></html>').encode()
            source = self.root / "units" / slug / suffix / "index.html"
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(guide)
            row[f"guide_{lang}_sha256"] = hashlib.sha256(guide).hexdigest()
            self.publish(href + suffix, guide.replace(b"</head>", b"<style>body{color:red}</style></head>"))
            self.remote[url] = self.remote[url].replace(b"</body>", b"<script>analytics()</script></body>")
            self.shelves["lectures/" + suffix] += (
                f'<li id="{lid}"><a href="{url}">Guide</a><a href="{BASE + archive}">PDF</a>'
                f'<a href="{BASE + href}resources.zip">ZIP</a></li>')

    def run_check(self, issue=FIRST):
        return verifier.verify(self.site, self.published, issue)

    def test_success_is_idempotent_and_preserves_other_evidence(self):
        self.published.parent.mkdir()
        self.published.write_text(json.dumps({"unpublished": [FIRST, SECOND]}))
        for _ in range(2):
            self.assertEqual(self.run_check(), ([FIRST], {}))
            proof = queue.publication_evidence(self.published)
            self.assertIsNone(proof[SECOND])
            self.assertEqual(proof[FIRST]["url"], BASE + "lectures/first/")
            self.assertEqual(len(json.loads(self.published.read_text())["verified"]), 1)
        self.assertEqual(list(self.published.parent.iterdir()), [self.published])

    def test_wrong_titles_links_body_files_and_listings_retain_prior_snapshot(self):
        self.run_check()
        before = self.published.read_bytes()
        for path, old in (("lectures/first/", b"Title ko"), ("lectures/first/en/", b"Exercise en"),
                          ("lectures/first/", b"#lesson"), ("lectures/", b"lectures/first/"),
                          ("lectures/en/", b"first/en/"), ("lectures/first/notes.pdf", b"notes"),
                          ("lectures/first/resources.zip", b"resources"),
                          ("archive/files/2027-02-01-dqe-first.pdf", b"notes"),
                          (f"archive/files/{FIRST}.pdf", b"exercise")):
            with self.subTest(path=path, old=old):
                data = self.remote[BASE + path]
                self.remote[BASE + path] = data.replace(old, b"other")
                updated, errors = self.run_check()
                self.assertEqual(updated, [])
                self.assertIn(FIRST, errors)
                self.assertEqual(before, self.published.read_bytes())
                self.remote[BASE + path] = data

    def test_failed_issue_does_not_hold_up_other_issues(self):
        self.remote[BASE + "lectures/first/"] = b"unrelated"
        updated, errors = self.run_check(None)
        self.assertEqual(updated, [SECOND])
        self.assertIn(FIRST, errors)
        self.assertEqual(list(queue.publication_evidence(self.published)), [SECOND])

    def test_candidate_and_live_cannot_agree_on_stale_content(self):
        self.publish("lectures/first/", self.remote[BASE + "lectures/first/"].replace(b"Exercise", b"Stale"))
        self.assertIn(FIRST, self.run_check()[1])
        self.assertFalse(self.published.exists())

    def test_conflicting_write_preserved_and_temp_removed(self):
        self.published.parent.mkdir()
        def concurrent(url, limit):
            self.published.write_text('{"unpublished":[]}')
            return self.remote[url]
        with patch.object(verifier, "fetch", concurrent), self.assertRaisesRegex(ValueError, "changed"):
            self.run_check()
        self.assertEqual(self.published.read_text(), '{"unpublished":[]}')
        self.assertEqual(list(self.published.parent.iterdir()), [self.published])

    def test_private_path_and_local_readiness_before_requests(self):
        with self.assertRaises(ValueError):
            verifier.verify(self.site, self.root / "public.json", FIRST)
        self.rows[0]["state"] = "revision"
        with patch.object(verifier, "fetch", side_effect=AssertionError("unexpected request")):
            self.assertIn(FIRST, self.run_check()[1])
        self.assertFalse(self.published.exists())


class CanonicalHTTPTests(unittest.TestCase):
    @patch("scripts.verify_dqe_lectures.build_opener")
    def test_only_exact_internal_https_requests(self, opener):
        url = BASE + "lectures/"
        with self.assertRaises(ValueError):
            verifier.fetch("https://infant83.io.invalid/AI_Tech_Review/lectures/", 10)
        opener.assert_not_called()
        response = opener.return_value.open.return_value.__enter__.return_value
        response.geturl.return_value, response.status, response.read.return_value = url, 200, b"ok"
        self.assertEqual(verifier.fetch(url, 10), b"ok")
        req = opener.return_value.open.call_args.args[0]
        self.assertEqual(req.get_header("X-atrl-internal"), "1")
        self.assertIsNone(opener.call_args.args[0].redirect_request())
        response.geturl.return_value = url + "different"
        with self.assertRaises(ValueError):
            verifier.fetch(url, 10)
