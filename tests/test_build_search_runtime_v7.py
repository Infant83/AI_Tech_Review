"""Read-only source/member and bounded recipe proof for the active7 bundle."""
import base64
from contextlib import redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_search_runtime_v7 as bundle


class SearchRuntimeBundleV7Tests(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory)
        paths = [bundle.PRINT_MANIFEST, bundle.OPTIMIZER, bundle.GENERATOR,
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

    def test_committed_bundle_reproduces_from_independent_source_recipe_without_writes(self):
        self.assertEqual(bundle.validate_bundle(ROOT), [])
        before = {relative: (ROOT / relative).read_bytes()
                  for relative in (bundle.OUTPUT, bundle.MANIFEST)}
        raw = bundle.build_bundle_bytes(ROOT)
        self.assertEqual(raw, bundle.build_bundle_bytes(ROOT))
        self.assertEqual(raw, before[bundle.OUTPUT])
        manifest = bundle.bundle_manifest(ROOT)
        source = bundle.source_bundle_bytes(ROOT)
        self.assertEqual(manifest['input']['sha256'], hashlib.sha256(source).hexdigest())
        self.assertEqual(manifest['input']['bytes'], len(source))
        self.assertEqual(manifest['format'], 'atrl-search-runtime-v7-source-edits')
        self.assertEqual(manifest['members_scope'], 'Exact original INPUT offsets and bytes, not optimized output segments.')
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
                self.assertEqual(source[row['start']:row['end']], member)
                self.assertEqual(row['sha256'], hashlib.sha256(member).hexdigest())
                self.assertEqual(row['bytes'], len(member))
                separator = source[previous:row['start']]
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

    def test_output_and_self_reported_manifest_cannot_replace_source_recipe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            changed = (root / bundle.OUTPUT).read_bytes() + b'\n;'
            (root / bundle.OUTPUT).write_bytes(changed)
            manifest = json.loads((root / bundle.MANIFEST).read_bytes())
            manifest.update(bytes=len(changed), sha256=hashlib.sha256(changed).hexdigest())
            (root / bundle.MANIFEST).write_bytes(bundle._canonical(manifest))
            self.assertTrue(bundle.validate_bundle(root))
            self.assertNotEqual(bundle.build_bundle_bytes(root), changed)

    def test_recipe_tampering_refuses_without_output_repair(self):
        changes = [
            lambda r: r.update(version=True),
            lambda r: r['edits'][0].update(at=True),
            lambda r: r['edits'][0].update(delete=-1),
            lambda r: r['edits'][0].update(at=999999),
            lambda r: r['edits'][0].update(old_sha256='0' * 64),
            lambda r: r['edits'][0].update(insert=r['edits'][0]['insert'] + '\n'),
            lambda r: r['edits'].insert(1, dict(r['edits'][0])),
            lambda r: r['input'].update(sha256='0' * 64),
            lambda r: r['generator'].update(sha256='0' * 64),
            lambda r: r['tool'].update(version='different'),
            lambda r: r['options'].update(compress=0),
            lambda r: r['structure'].update(output_ast_sha256='0' * 64),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                expected = {name: (root / name).read_bytes() for name in (bundle.OUTPUT, bundle.MANIFEST)}
                recipe = json.loads((root / bundle.OPTIMIZER).read_bytes())
                change(recipe)
                (root / bundle.OPTIMIZER).write_bytes(bundle._canonical(recipe))
                self.assertTrue(bundle.validate_bundle(root))
                self.assertEqual({name: (root / name).read_bytes() for name in expected}, expected)
        for raw in (b'{"version":1,"version":1}', b'{"value":NaN}'):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                (root / bundle.OPTIMIZER).write_bytes(raw)
                self.assertTrue(bundle.validate_bundle(root))

    def test_raw_byte_offsets_keep_unmodified_unicode_and_refuse_invalid_utf8(self):
        source = '가foo!'.encode('utf-8')
        edit = {'at': 3, 'delete': 3, 'old_sha256': hashlib.sha256(b'foo').hexdigest(),
                'insert': base64.b64encode(b'z').decode('ascii')}
        self.assertEqual(bundle.apply_edits(source, [edit]), '가z!'.encode('utf-8'))
        split = {'at': 1, 'delete': 1, 'old_sha256': hashlib.sha256(source[1:2]).hexdigest(),
                 'insert': base64.b64encode(b'x').decode('ascii')}
        with self.assertRaises(ValueError):
            bundle.apply_edits(source, [split])

    def test_CI_explicit_write_refuses_before_changing_committed_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            paths = (bundle.OUTPUT, bundle.MANIFEST, bundle.OPTIMIZER)
            before = {name: (root / name).read_bytes() for name in paths}
            with patch.dict(os.environ, {'CI': 'true'}), patch.object(sys, 'argv',
                    ['build_search_runtime_v7.py', '--write', '--repo-root', str(root)]), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    bundle.main()
            self.assertEqual(error.exception.code, 2)
            self.assertEqual({name: (root / name).read_bytes() for name in paths}, before)


if __name__ == '__main__':
    unittest.main()
