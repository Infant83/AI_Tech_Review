import hashlib
from html import unescape
import io
import re
import json
from pathlib import Path
import unittest
import zipfile

from scripts import document_archive_site as archive
from scripts.dqe_topics import AREAS, CARD_TITLES, TOPICS
from scripts.dqe_directory import FACETS, date_groups, deferred_asset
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

    def test_new_date_group_grows_without_duplicate_labels(self):
        rows = [(f"2026-12-{n:02}-daily-quantum-exercise", f"<li>{n}</li>")
                for n in range(1, 27)]
        for shelf in (True, False):
            for n in (1, 9, 17, 25):
                last_group = date_groups(rows[:n], shelf=shelf).split(f'id="part{n}"')[1]
                self.assertIn(f"<strong>{n:02}</strong>", last_group)
                self.assertEqual(last_group.count(rows[n-1][0][:10]), 1)
                self.assertIn(f'<ol class="lecture-units" start="{n}">', last_group)
            later = date_groups(rows, shelf=shelf)
            self.assertIn("<strong>25–26</strong>", later)
            self.assertIn("2026-12-25 – 2026-12-26", later)
            self.assertEqual(later.count("<li>"), len(rows))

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

    def test_shelf_starts_closed_and_retains_direct_bilingual_links(self):
        labs, docs = self.fixtures()
        ordered = sorted(labs, key=lambda lab: archive.LECTURE_BUNDLES[lab["id"]]["number"])
        for lang, prefix in (("ko", "../"), ("en", "../../")):
            shelf = archive.render_dqe_labs(labs, docs, prefix, lang, deferred=True)
            self.assertIn('<details class="lecture-series-disclosure"><summary>', shelf)
            self.assertNotRegex(shelf, r"<details[^>]*\bopen\b")
            self.assertEqual(re.findall(r'<details id="part(\d+)"', shelf), ["1", "9", "17"])
            self.assertEqual(re.findall(r'<strong>(\d+–\d+)</strong>', shelf), ["01–08", "09–16", "17–24"])
            rows = re.findall(r'<li id="([^"]+)">(.*?)</li>', shelf, re.S)
            self.assertEqual([lid for lid, _ in rows], [lab["id"] for lab in ordered])
            self.assertIn("Korean PDFs &amp; notebooks" if lang == "en" else "PDF와 노트북은 한국어", shelf)
            titles = set()
            for (lid, row), lab in zip(rows, ordered):
                issue = archive.LECTURE_BUNDLES[lid]["dqe_issue"]
                title = CARD_TITLES[issue][lang == "en"]
                self.assertIn(">" + title + "</a></h3>", unescape(row))
                titles.add(title)
                guide = prefix + lab["study_en_href" if lang == "en" else "study_href"]
                original = next(d for d in docs if d["id"] == issue)
                problem = prefix + original["editorial_en_href" if lang == "en" else "editorial_href"]
                actions = row.split('class="lecture-actions dq-links">')[1]
                targets = re.findall(r'<a href="([^"]+)"', unescape(actions))
                self.assertEqual(targets, [guide, problem, prefix + lab["href"],
                    archive.lecture_reader_href(lid, prefix=prefix, language=lang),
                    prefix + lab["study_href"] + "resources.zip"])
                self.assertIn(f'datetime="{original["date"]}"', row)
            self.assertEqual(len(titles), len(labs))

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
