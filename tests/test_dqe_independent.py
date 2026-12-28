"""Registration and offline distribution checks, without touching real issue records."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts import dqe_lab_registry as registry

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'daily_research_review/dqe-labs'
spec = importlib.util.spec_from_file_location('independent_release', LAB/'independent_release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class IndependentTest(unittest.TestCase):
    def test_orientation_and_question_map(self):
        from scripts.dqe_directory import track_guide, TOPICS
        import re
        from base64 import b64decode
        diagrams = set()
        topics = []
        for key, entry in registry.read_registry().items():
            topics.append(TOPICS[key])
            number = entry["number"]
            if number > 24:
                continue
            root = ROOT / entry["source"]
            with self.subTest(number=number):
                folder = LAB / "faculty_tex/origins"
                text = json.loads((folder/f"{number:02}.json").read_text())
                fig = (folder/f"{number:02}.tex").read_text().strip()
                self.assertNotIn(fig, diagrams)
                diagrams.add(fig)
                with ZipFile(root/'resources.zip') as z:
                    tex = z.read('tex/main.tex').decode()
                    self.assertIn(fig,tex)
                    self.assertIn(text["equation"],tex)
                    self.assertIn("실습 범위",tex)
                    self.assertIn('2쪽 문제',tex)
                    self.assertIn('3쪽 풀이 시작',tex)
                    self.assertEqual(z.read('tex/main.pdf'), (root/'notes.pdf').read_bytes())
                variants=set()
                for en in (False,True):
                    page=(root/('en/index.html' if en else 'index.html')).read_text()
                    self.assertEqual(page.count('<!-- dqe-origin -->'),1)
                    self.assertIn('p. 3' if en else '3쪽부터',page)
                    self.assertIn('<details id="answer">', page)
                    pic=re.search(r'src="data:image/webp;base64,([^"]+)"',page)
                    self.assertIsNotNone(pic)
                    variants.add(b64decode(pic[1],validate=True))
                self.assertEqual(len(variants),1)
                self.assertEqual(variants.pop()[8:12],b'WEBP')
        for lang in (False,True):
            links = re.findall(r'data-lesson-index="([0-9]+)"', track_guide(topics,lang))
            self.assertEqual(sorted(map(int,links)),list(range(len(topics))))

    def test_first_and_wind_kits_rebuild_without_combined_book(self):
        for key, entry in registry.read_registry().items():
            if entry["number"] not in (1,24):
                continue
            with self.subTest(issue=key), tempfile.TemporaryDirectory() as tmp:
                kit, stage = Path(tmp)/'kit', Path(tmp)/'stage'
                root = ROOT / entry['source']
                rec = json.loads((LAB/'independent'/key/'record.json').read_text())
                with ZipFile(root/'resources.zip') as z:
                    self.assertEqual(set(z.namelist()),release.archive_files(f"{entry['number']:02}",
                                     rec['checker']=='wind',rec['checker']=='notebook'))
                    z.extractall(kit)
                for f in ['index.html','en/index.html']:
                    release.write(stage/'dist'/f, (root/f).read_bytes())
                release.create_stage(stage,kit,key,entry['lecture_id'],rec['sdk'],rec['checker'])
                pin = release.register(stage)
                self.assertEqual(release.digest((stage/'dist/resources.zip').read_bytes()),entry['resources_sha256'])
                (stage/'dist/index.html').write_text('<p>Changed</p>')
                with self.assertRaises(ValueError):
                    release.register(stage,pin)

    def test_late_supplement_uses_own_route_and_keeps_its_number(self):
        key='2026-11-14-daily-quantum-exercise-supplement'
        lid='2026-12-30-dqe-20261114-supplement-notes-ko'
        rows=registry.read_registry()
        expected=max(row['number'] for row in rows.values())+1
        with tempfile.TemporaryDirectory() as tmp, patch.object(release,'ROOT',Path(tmp)), \
                patch.object(release,'read_registry',return_value=rows):
            folder = Path(tmp)/'archive'
            fake={'date':'2026-11-14','file':'files/'+key+'.pdf'}
            release.write(folder/'entries'/(key+'.json'), release.encoded(fake))
            release.write(folder/fake['file'],b'fixture')
            for number in (expected,expected):
                kit=Path(tmp)/'kit'
                stage=Path(tmp)/'stage'
                for f in release.archive_files(f'{number:02}',notebook_only=True):
                    release.write(kit/f,b'fixture')
                for f in ['index.html','en/index.html']:
                    release.write(stage/'dist'/f,b'fixture')
                release.create_stage(stage,kit,key,lid,'fixture','notebook')
                saved=json.loads((stage/'record.json').read_text())
                self.assertEqual(saved['number'],expected)
                self.assertEqual(saved['href'],'lectures/dqe-2026-11-14-supplement/')
                rows[key]=saved
                registry.resolve(rows)
            rows[key]['number']=1
            with self.assertRaises(ValueError):
                registry.resolve(rows)

    def test_local_dqe_records_match_independent_assets(self):
        for key, entry in registry.read_registry().items():
            with self.subTest(issue=key):
                rec=json.loads((LAB/'independent'/key/'record.json').read_text())
                self.assertEqual({k:rec[k] for k in entry},entry)
                src=ROOT/entry['source']
                for f,k in [('notes.pdf','notes'),('resources.zip','resources'),
                            ('index.html','guide_ko'),('en/index.html','guide_en')]:
                    self.assertEqual(release.digest((src/f).read_bytes()),rec[k+'_sha256'])
