import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import dqe_lecture_queue as queue


FIRST = "2027-01-02-daily-quantum-exercise"
SUPPLEMENT = FIRST + "-extra"
NEXT = "2027-01-03-daily-quantum-exercise"


def sha(data):
    return hashlib.sha256(data).hexdigest()


class LectureQueueTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.entries = self.root / "archive/entries"
        self.files = self.root / "archive/files"
        self.snapshot = self.root / "archive/private/evidence.json"
        self.entries.mkdir(parents=True)
        self.files.mkdir()
        self.bundles, self.reviewed = {}, {}
        self.register(FIRST)

    def write(self, path, obj):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj), encoding="utf-8")

    def register(self, key, series=queue.SERIES, pdf=b"%PDF-source"):
        doc = {"id": key, "date": key[:10], "series": series, "title": "Example", "summary": "Text",
               "language": "ko", "tags": ["DQE"], "file": f"files/{key}.pdf", "public_reviewed": True}
        self.write(self.entries / f"{key}.json", doc)
        (self.files / f"{key}.pdf").write_bytes(pdf)

    def prepare(self, issue=FIRST, slug="a"):
        lid = "2027-02-01-dqe-" + slug
        source = "units/" + slug
        href = "lectures/dqe-" + slug + "/"
        self.register(lid, "lecture-notes", b"%PDF-lecture")
        self.bundles[lid] = dict(source=source, href=href, dqe_issue=issue, files=list(queue.ASSETS.values()))
        fields = dict(issue_id=issue, issue_date=issue[:10], lecture_id=lid, href=href,
                      issue_sha256=sha((self.files / f"{issue}.pdf").read_bytes()),
                      entry_sha256=sha((self.entries / f"{issue}.json").read_bytes()))
        for key, name in queue.ASSETS.items():
            path = self.root / source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = b"%PDF-lecture" if name == "notes.pdf" else name.encode()
            path.write_bytes(data)
            fields[key] = sha(data)
        self.reviewed[href + "resources.zip"] = fields["resources_sha256"]
        self.write(self.root / queue.RECORDS / issue / "record.json", fields)
        return fields

    def proof(self, fields):
        return dict(fields, verified_at="2027-02-01T12:30:00+09:00", url=queue.SITE_ROOT + fields["href"],
                    checks=dict(ko=True, en=True, notes=True, resources=True))

    def report(self, **kwargs):
        return queue.inspect_queue(self.root, self.bundles, self.reviewed, **kwargs)

    def row(self, **kwargs):
        return self.report(**kwargs)["issues"][0]

    def test_order_supplements_same_pdf_and_older_gap(self):
        self.register(NEXT)
        self.register(SUPPLEMENT)
        self.register("2027-01-02-daily-quantum-brief", "daily-quantum")
        self.prepare(SUPPLEMENT)
        rows = self.report(anchor=SUPPLEMENT)["issues"]
        self.assertEqual([r["issue_id"] for r in rows], [FIRST, SUPPLEMENT, NEXT])
        self.assertEqual(len({r["issue_sha256"] for r in rows}), 1)
        self.assertEqual([r["state"] for r in rows], ["new", "ready", "new"])
        self.assertEqual([r["after_anchor"] for r in rows], [False, False, True])
        self.assertIn("unknown_anchor", self.report(anchor=FIRST + "-absent")["errors"])

    def test_local_ready_is_not_public_and_repeat_does_not_enqueue(self):
        proof = self.proof(self.prepare())
        self.register(NEXT)
        self.assertEqual(self.row()["publication"], "unknown")
        self.write(self.snapshot, {"unpublished": [FIRST]})
        self.assertEqual(self.row(published=self.snapshot)["publication"], "unpublished")
        self.write(self.snapshot, {"verified": [proof, proof]})
        def tree():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = tree()
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            result = self.report(published=self.snapshot)
            self.assertEqual(result, self.report(published=self.snapshot))
        self.assertEqual(before, tree())
        self.assertEqual([(r["state"], r["publication"]) for r in result["issues"]],
                         [("ready", "verified"), ("new", "unknown")])

    def test_revision_tracks_original_pdf_and_raw_entry_then_stale_remote(self):
        proof = self.proof(self.prepare())
        self.write(self.snapshot, {"verified": [proof]})
        (self.files / f"{FIRST}.pdf").write_bytes(b"%PDF-correction")
        entry = self.entries / f"{FIRST}.json"
        entry.write_bytes(entry.read_bytes() + b"\n")
        row = self.row(published=self.snapshot)
        self.assertEqual(row["state"], "revision")
        self.assertEqual(row["publication"], "stale")
        self.assertCountEqual(row["reasons"], ["changed_issue_sha256", "changed_entry_sha256"])
        self.prepare()
        row = self.row(published=self.snapshot)
        self.assertEqual((row["state"], row["publication"]), ("ready", "stale"))

    def test_asset_changes_and_mismatched_archive_or_unreviewed_zip(self):
        fields = self.prepare()
        for field, name in queue.ASSETS.items():
            with self.subTest(name=name):
                path = self.root / "units/a" / name
                old = path.read_bytes()
                path.write_bytes(old + b"changed")
                row = self.row()
                self.assertIn("changed_" + field, row["reasons"])
                if name == "notes.pdf":
                    self.assertIn("archive_notes_mismatch", row["reasons"])
                elif name == "resources.zip":
                    self.assertIn("resources_not_reviewed", row["reasons"])
                    self.reviewed[fields["href"] + name] = sha(path.read_bytes())
                    self.assertEqual(self.row()["state"], "revision")
                    self.reviewed[fields["href"] + name] = sha(old)
                else:
                    self.assertEqual(row["state"], "revision")
                path.unlink()
                self.assertEqual(self.row()["state"], "blocked")
                path.write_bytes(old)
                self.assertEqual(self.row()["state"], "ready")

    def test_missing_record_is_repair_work_even_when_verified(self):
        fields = self.prepare()
        self.write(self.snapshot, {"verified": [self.proof(fields)]})
        path = self.root / queue.RECORDS / FIRST / "record.json"
        path.unlink()
        row = self.row(published=self.snapshot)
        self.assertEqual((row["state"], row["publication"]), ("revision", "verified"))
        self.assertIn("missing_record", row["reasons"])
        self.write(path, dict(fields, issue_id=SUPPLEMENT))
        self.assertIn("invalid_record", self.row()["reasons"])
        self.write(path, fields)
        self.bundles.clear()
        self.assertIn("missing_lecture_mapping", self.row()["reasons"])
        self.assertIn("unmapped_lecture:" + fields["lecture_id"], self.report()["errors"])

    def test_block_unreviewed_or_lost_entries_including_orphans(self):
        fields = self.prepare()
        self.register(NEXT)
        for key, label in ((FIRST, "issue"), (fields["lecture_id"], "lecture")):
            path = self.entries / f"{key}.json"
            original = json.loads(path.read_bytes())
            self.write(path, dict(original, public_reviewed=1))
            self.assertIn(f"{label}_not_reviewed", self.row()["reasons"])
            path.unlink()
            rows = self.report()["issues"]
            self.assertEqual([r["state"] for r in rows], ["blocked", "new"])
            self.write(path, original)
            pdf = self.files / f"{key}.pdf"
            data = pdf.read_bytes()
            pdf.unlink()
            self.assertIn(f"missing_or_invalid_{label}_pdf", self.row()["reasons"])
            pdf.write_bytes(data)
        self.assertEqual(self.row()["state"], "ready")

    def test_multiple_lectures_for_an_issue_or_duplicate_routes(self):
        first = self.prepare()
        second = self.prepare(FIRST, "b")
        self.assertIn("duplicate_lectures", self.row()["reasons"])
        self.register(SUPPLEMENT)
        self.bundles[second["lecture_id"]].update(dqe_issue=SUPPLEMENT, href=first["href"])
        for row in self.report()["issues"]:
            self.assertIn("duplicate_href", row["reasons"])

    def test_reject_conflicting_or_incomplete_proofs(self):
        proof = self.proof(self.prepare())
        for obj in ({"verified": [proof], "unpublished": [FIRST]},
                    {"verified": [dict(proof, checks={"ko": True})]},
                    {"verified": [dict(proof, url="https://invalid.example/")]},
                    {"verified": [dict(proof, verified_at="2027-02-01")]},
                    {"verified": [dict(proof, resources_sha256="bad")]}):
            with self.subTest(snapshot=obj), self.assertRaises(ValueError):
                self.write(self.snapshot, obj)
                self.report(published=self.snapshot)

    def test_cli_json_and_exit_codes(self):
        with patch.multiple(queue, ROOT=self.root, LECTURE_BUNDLES={}, REVIEWED_STUDY_ARCHIVES={}):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(queue.main(["--json"]), 0)
            self.assertEqual(json.loads(output.getvalue()), self.report())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(queue.main(["--anchor", NEXT]), 1)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                queue.main(["--published", str(self.snapshot)])
            self.assertEqual(err.exception.code, 2)
