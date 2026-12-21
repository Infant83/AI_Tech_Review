"""Read-only proof of the separately generated, exact-member search bundle."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_search_runtime_v7 as bundle


class SearchRuntimeBundleV7Tests(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory)
        paths = [bundle.PRINT_MANIFEST,
                 'scripts/public_assets/minisearch-provenance.json',
                 'scripts/public_assets/minisearch-LICENSE.txt',
                 *bundle.MEMBERS, bundle.OUTPUT, bundle.MANIFEST]
        paths.extend(path.removesuffix('.js') + '.source.js'
                     for path in bundle.MEMBERS[1:])
        for relative in paths:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        return root

    def test_committed_bundle_is_read_only_deterministic_and_exact_member_bytes(self):
        self.assertEqual(bundle.validate_bundle(ROOT), [])
        before = {relative: (ROOT / relative).read_bytes()
                  for relative in (bundle.OUTPUT, bundle.MANIFEST)}
        raw = bundle.build_bundle_bytes(ROOT)
        self.assertEqual(raw, bundle.build_bundle_bytes(ROOT))
        self.assertEqual(raw, before[bundle.OUTPUT])
        manifest = bundle.bundle_manifest(ROOT)
        self.assertEqual([row['path'] for row in manifest['members']], list(bundle.MEMBERS))
        self.assertEqual(manifest['member_count'], 4)
        self.assertEqual(bundle.HEADER, b'/* ATRL search v7 */\n')
        self.assertTrue(raw.startswith(bundle.HEADER))
        self.assertTrue(raw.endswith(bundle.FOOTER))
        previous = len(bundle.HEADER)
        for row in manifest['members']:
            with self.subTest(member=row['path']):
                self.assertGreater(row['start'], previous)
                member = (ROOT / row['path']).read_bytes()
                self.assertEqual(raw[row['start']:row['end']], member)
                self.assertEqual(row['sha256'], hashlib.sha256(member).hexdigest())
                self.assertEqual(row['bytes'], len(member))
                separator = raw[previous:row['start']]
                self.assertEqual(separator, f'\n;/*{row["order"]}*/\n'.encode('ascii'))
                self.assertEqual(hashlib.sha256(separator).hexdigest(), row['separator_sha256'])
                previous = row['end']
        self.assertEqual(manifest['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual({relative: (ROOT / relative).read_bytes() for relative in before}, before)

    def test_changed_members_sources_vendor_license_or_print_proof_are_refused_without_repair(self):
        alterations = [
            ('scripts/public_assets/site-search-core.js', b'\n/* changed output */'),
            ('scripts/public_assets/site-search-core.source.js', b'\n/* changed source */'),
            ('scripts/public_assets/minisearch.js', b'\n/* changed vendor */'),
            ('scripts/public_assets/minisearch-LICENSE.txt', b'\nchanged license'),
            (bundle.PRINT_MANIFEST, b' '),
        ]
        for relative, suffix in alterations:
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                path = root / relative
                path.write_bytes(path.read_bytes() + suffix)
                outputs = {name: (root / name).read_bytes() for name in (bundle.OUTPUT, bundle.MANIFEST)}
                self.assertTrue(bundle.validate_bundle(root))
                self.assertEqual({name: (root / name).read_bytes() for name in outputs}, outputs)

    def test_changed_generated_bytes_manifest_and_input_symlink_are_refused(self):
        for relative in (bundle.OUTPUT, bundle.MANIFEST):
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                target = root / relative
                target.write_bytes(target.read_bytes() + b' ')
                self.assertTrue(bundle.validate_bundle(root))
                self.assertTrue(target.read_bytes().endswith(b' '))
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            member = root / bundle.MEMBERS[1]
            saved = member.with_suffix('.saved')
            member.rename(saved)
            member.symlink_to(saved.name)
            self.assertTrue(bundle.validate_bundle(root))

    def test_manifest_cannot_reorder_or_relax_member_proof(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            manifest = json.loads((root / bundle.MANIFEST).read_bytes())
            manifest['members'].reverse()
            (root / bundle.MANIFEST).write_text(json.dumps(manifest), encoding='utf-8')
            self.assertTrue(bundle.validate_bundle(root))
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            printed = json.loads((root / bundle.PRINT_MANIFEST).read_bytes())
            row = next(row for row in printed['files'] if row['output'] == bundle.MEMBERS[-1])
            row['semantic_AST_equivalent'] = False
            (root / bundle.PRINT_MANIFEST).write_text(json.dumps(printed), encoding='utf-8')
            self.assertTrue(bundle.validate_bundle(root))


if __name__ == '__main__':
    unittest.main()
