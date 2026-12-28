import hashlib
import io
import json
from pathlib import Path
import unittest
import zipfile

from scripts import document_archive_site as archive
from scripts.dqe_topics import AREAS, TOPICS
from scripts.dqe_directory import FACETS, deferred_asset
from scripts.briefing_routes import editorial_paths
from scripts.reader_engagement_publish import REVIEWED_STUDY_ARCHIVES


ROOT = Path(__file__).resolve().parents[1]


class LabSeriesTests(unittest.TestCase):
    def fixtures(self):
        specs = {lid: spec for lid, spec in archive.LECTURE_BUNDLES.items()
                 if spec.get("dqe_issue") and spec["number"] <= 24}
        originals = {p.parent.name for p in (ROOT / "daily_research_review/dqe-labs/independent").glob("*/record.json")
                     if json.loads(p.read_text())["number"] <= 24}
        self.assertEqual({s["dqe_issue"] for s in specs.values()}, originals)
        self.assertEqual(len(originals), len(specs))
        self.assertEqual(len(specs), 24)
        docs = []
        labs = []
        for lid, spec in sorted(specs.items(), reverse=True):
            def read(name):
                return json.loads((ROOT / "archive/entries" / (name+".json")).read_text())
            issue = read(spec["dqe_issue"])
            issue["editorial_href"], issue["editorial_en_href"] = editorial_paths(
                issue["date"], issue["series"], issue["id"])
            lab = read(lid)
            lab.update(study_href=spec["href"], study_en_href=spec["href"]+"en/",
                       href="archive/"+lab["file"])
            labs.append(lab)
            docs.extend([issue, lab])
        return labs, docs

    def test_date_order_and_special_issue(self):
        labs, docs = self.fixtures()
        for lang in ("ko", "en"):
            html = archive.render_dqe_labs(labs, docs, "../", lang)
            self.assertEqual(html.count('resources.zip" download'), len(labs))
            self.assertIn("exercises/2026-11-17/ntca/" + ("en/" if lang=="en" else ""), html)
            self.assertIn("dqe-wind-bids/", html)
            positions = [html.index('id="'+lab["id"]+'"') for lab in
                         sorted(labs,key=lambda x:archive.LECTURE_BUNDLES[x["id"]]["dqe_issue"])]
            self.assertEqual(positions, sorted(positions))
            with self.assertRaisesRegex(ValueError, "Duplicate DQE"):
                archive.render_dqe_labs(labs + labs[:1], docs, "../", lang)

    def test_industry_and_transfer_paths(self):
        labs, docs = self.fixtures()
        ids = sorted(archive.LECTURE_BUNDLES[lab["id"]]["dqe_issue"] for lab in labs)
        topics = [TOPICS[key] for key in ids]
        self.assertEqual([sum(t.area == a for t in topics) for a in AREAS], [7, 5, 3, 8])
        self.assertEqual([i for i, t in enumerate(topics, 1) if t.area == "common"], [3])
        for t in topics:
            for key, (_, labels) in FACETS.items():
                values = getattr(t, key).split()
                self.assertTrue(values and set(values) <= labels.keys())
                self.assertEqual(len(set(values)), len(values))
            self.assertTrue(all(t.scope))
        for tag, matches in {"pharma": [7, 10, 22], "maxcut": [9, 18],
                             "qae": [11, 19, 24], "hhl": [4, 12]}.items():
            self.assertEqual([i for i, t in enumerate(topics, 1)
                              if tag in (t.methods + " " + t.applications).split()], matches)
        for lang in ("ko", "en"):
            page = archive.render_dqe_labs(labs, docs, "../", lang)
            self.assertEqual(page.count("<details data-field="), 4)
            self.assertEqual(page.count('class="dq-context"'), 24)
            self.assertEqual(page.count('<select data-key="'), 3)
            self.assertIn("drug efficacy" if lang == "en" else "약효", page)

    def test_field_filter_download_is_optional(self):
        labs, docs = self.fixtures()
        ids = sorted(archive.LECTURE_BUNDLES[lab["id"]]["dqe_issue"] for lab in labs)
        for lang in ("ko", "en"):
            shelf = archive.render_lectures(docs, "https://example.org/", lang)
            asset, content = deferred_asset(ids, lang)
            self.assertIn(asset + "?v=" + hashlib.sha256(content.encode()).hexdigest()[:16], shelf)
            self.assertEqual(shelf.count('resources.zip" download'), 24)
            self.assertEqual(shelf.count('href="#dqe/field='), 4)
            self.assertNotIn('class="dq-panel"', shelf)
            for key in ids:
                self.assertIn(TOPICS[key].scope[lang == "en"], content)

    def test_reviewed_files_and_registrations(self):
        labs, _ = self.fixtures()
        for lab in labs:
            spec = archive.LECTURE_BUNDLES[lab["id"]]
            src = ROOT / spec["source"]
            self.assertEqual((ROOT/lab["href"]).read_bytes(), (src/"notes.pdf").read_bytes())
            for lang in ("index.html", "en/index.html"):
                guide = (src/lang).read_text()
                self.assertIn('<details id="answer">',guide)
                self.assertIn("resources.zip",guide)
            raw = (src/"resources.zip").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),
                             REVIEWED_STUDY_ARCHIVES[lab["study_href"]+"resources.zip"])
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual({f for f in z.namelist() if Path(f).name != f},
                                 {"tex/main.pdf","tex/main.tex"})
                self.assertEqual(z.read("tex/main.pdf"), (src/"notes.pdf").read_bytes())
                issue=archive.LECTURE_BUNDLES[lab["id"]]["dqe_issue"]
                record=json.loads((ROOT/"archive/entries"/(issue+".json")).read_text())
                self.assertEqual(z.read("exercise.pdf"),(ROOT/"archive"/record["file"]).read_bytes())
                number=f"{spec['number']:02}"
                self.assertEqual({f for f in z.namelist() if f.endswith(".ipynb")},
                                 {number+"-lab.ipynb",number+"-solution.ipynb"})
                self.assertEqual(len(set(z.namelist())),len(z.namelist()))
                self.assertEqual(len([f for f in z.namelist() if f.endswith(".qmod")]), 2)
