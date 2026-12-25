"""New opt-in lifecycle witnesses; no old codec/query suite replay.

The single whole-validator case really runs native restoration, including its
retained closure checks. Instrumentation observes calls; it never replaces a
decoder with a success stub. Other malformed cases stop at structural edges.
"""
from __future__ import annotations
import copy,hashlib,json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import site_search as search
from scripts import site_search_local_profile as local
from scripts import site_search_lzma as legacy
from scripts.site_search_wire import FIELDS,decode_wire_v3


class LocalSearchProfileTests(unittest.TestCase):
    def seed(self,root,reviews):
        root=Path(root)
        (root/'manifest.json').write_text(json.dumps(reviews,ensure_ascii=True))
        (root/'archive-manifest.json').write_text(json.dumps({'documents':[],'external_resources':[]}))
        for row in reviews:
            file=root/row['href'];file.parent.mkdir(parents=True,exist_ok=True);file.write_text('<h1>public fixture</h1>')
        (root/'index.html').write_text('<html><head></head><body>'+search.search_form()+search.search_script()+'</body></html>')
    def row(self,identity,title,summary):
        return {'folder':identity,'title':title,'summary':summary,'subtitle':'unit','category':'AI','tags':['QML'],
            'date':'2026-12-25','href':'reviews/'+identity+'/index.html','metric_path':'/reviews/'+identity+'/', 'translations':[]}
    def expected(self,identity,title,summary):
        return {'id':identity,'scope':'reviews','title':title,'title_en':'','url':'reviews/'+identity+'/index.html',
            'url_en':'','date':'2026-12-25','titles':title,'topics':'AI QML','summary':summary,'summary_en':'',
            'text':'unit '+summary,'headings':''}
    def manifest(self,profile=search.LOCAL_PROFILE):
        layout=search.search_layout(profile)
        value={'version':7,'runtime_profile':profile,'minisearch':'7.2.0','records':2,
            'legacy':dict(search.LEGACY_METADATA),'frozen_v2':dict(search.V2_METADATA),
            'frozen_v3':dict(search.V3_METADATA),'frozen_v4':dict(search.V4_METADATA),
            'frozen_v5':dict(search.V5_METADATA),'frozen_v6':dict(search.V6_METADATA),
            'files':{name:'0'*64 for name in (*layout['assets'],*layout['data'])}}
        if profile==search.LOCAL_PROFILE:value['frozen_v7']=dict(search.V7_METADATA)
        return value

    def test_one_real_default_then_opt_in_producer_and_whole_native_validation(self):
        first=self.row('fixture','Literal Δ','before\0🌱\ud800')
        added=self.row('z-new','Second row','after e\u0301\udfff')
        expected=[self.expected('z-new','Second row','after e\u0301\udfff'),self.expected('fixture','Literal Δ','before\0🌱\ud800')]
        captured=[];counts={};original_decode=search.decode_binary_transport
        def actual_decode(packet):
            raw=original_decode(packet);captured.append((hashlib.sha256(packet).hexdigest(),raw));return raw
        native=legacy.lzma.LZMADecompressor
        with TemporaryDirectory() as temp,patch.object(search,'encode_binary_transport',wraps=search.encode_binary_transport) as encode,\
                patch.object(search,'decode_binary_transport',side_effect=actual_decode) as binary,\
                patch.object(legacy.lzma,'LZMADecompressor',wraps=native) as inverses:
            root=Path(temp);self.seed(root,[first]);before_assets=search.ASSETS;before_data=search.DATA_FILES
            try:
                default=search.build_search(root)
                self.assertEqual(default['runtime_profile'],search.DEFAULT_PROFILE)
                self.assertEqual(set(default['files']),set((*before_assets,*before_data)))
                self.assertNotIn('frozen_v7',default)
                self.assertNotIn('data-search-runtime-profile',(root/'index.html').read_text())
                self.assertFalse((root/'assets'/local.PACKET).exists())
                self.seed(root,[first,added])
                manifest=search.build_search(root,profile=search.LOCAL_PROFILE)
                self.assertEqual(manifest['records'],2)
                self.assertEqual(manifest['frozen_v7']['records'],259)
                self.assertEqual(hashlib.sha256((root/'assets/search-records-v7.bin').read_bytes()).hexdigest(),local.V7_SHA256)
                self.assertEqual(search._read_wire(root,local.PACKET),(None,(root/'assets'/local.PACKET).read_bytes()))
                result=search.validate_search_bundle(root)
                self.assertEqual(result['errors'],[])
                self.assertEqual(result['profile'],search.LOCAL_PROFILE)
                self.assertEqual(result['binary_paths'],('assets/search-records-v7.bin','assets/'+local.PACKET))
                self.assertEqual(result['manifest_sha256'],hashlib.sha256((root/'assets/search-assets.json').read_bytes()).hexdigest())
                self.assertEqual(result['root_binding'],hashlib.sha256(str(root.resolve()).encode()).hexdigest())
                new_sha=manifest['files'][local.PACKET]
                actual_raw=next(raw for digest,raw in captured if digest==new_sha)
                actual=decode_wire_v3(json.loads(actual_raw))['records']
                self.assertEqual(actual,expected)
                for given,want in zip(actual,expected):
                    self.assertEqual(tuple(given),FIELDS)
                    for field in FIELDS:
                        self.assertIs(type(given[field]),str)
                        self.assertEqual(given[field].encode('utf-16-le','surrogatepass'),want[field].encode('utf-16-le','surrogatepass'))
                self.assertEqual(search.ASSETS,before_assets);self.assertEqual(search.DATA_FILES,before_data)
                self.assertEqual(search.search_layout(),search.search_layout(search.DEFAULT_PROFILE))
                unchanged=(root/'assets/search-assets.json').read_bytes()
                with self.assertRaisesRegex(ValueError,'Cannot downgrade'):
                    search.build_search(root)
                self.assertEqual((root/'assets/search-assets.json').read_bytes(),unchanged)
                self.assertEqual(encode.call_count,2)
                self.assertEqual(binary.call_count,2)
                self.assertEqual(inverses.call_count,8)
            finally:
                counts.update(encode_calls=encode.call_count,validator_binary_calls=binary.call_count,
                    native_LZMADecompressor_attempts=inverses.call_count,completed_binary_outputs=len(captured),
                    original_snapshot_records=259,current_fixture_records=2,old_codec_suite_replays=0,query_suite_replays=0)
                print('LOCAL_PROFILE_LIFECYCLE_COUNTS '+json.dumps(counts,sort_keys=True))

    def test_strict_manifest_rejects_mixed_unknown_missing_and_typed_snapshot(self):
        normal=self.manifest();self.assertEqual(search._manifest_layout(normal)['profile'],search.LOCAL_PROFILE)
        cases=[]
        bad=copy.deepcopy(normal);bad['runtime_profile']='8';cases.append(bad)
        bad=copy.deepcopy(normal);bad['files']['unrelated.bin']='0'*64;cases.append(bad)
        bad=copy.deepcopy(normal);bad['files'].pop(local.PACKET);cases.append(bad)
        bad=copy.deepcopy(normal);bad['frozen_v7']['records']=2;cases.append(bad)
        bad=copy.deepcopy(normal);bad['frozen_v7']['records']=259.0;cases.append(bad)
        bad=copy.deepcopy(normal);bad['private_feasibility']=True;cases.append(bad)
        bad=copy.deepcopy(normal);bad['version']=True;cases.append(bad)
        for value in cases:
            with self.subTest(keys=tuple(value)),self.assertRaises(ValueError):search._manifest_layout(value)

    def test_invalid_manifest_never_exposes_verified_metadata_or_native_success(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);(root/'assets').mkdir();(root/'assets/search-assets.json').write_text('{"version":7,"runtime_profile":"unknown"}')
            result=search.validate_search_bundle(root)
            self.assertTrue(result['errors']);self.assertIsNone(result['profile']);self.assertEqual(result['binary_paths'],())
            self.assertIsNone(result['root_binding']);self.assertIsNone(result['manifest_sha256'])
            self.assertIsInstance(search.validate_search(root),list)

    def test_unknown_binary_symlink_and_mixed_default_inventory_fail_early(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);(root/'assets').mkdir();old=root/'assets/search-records-v7.bin';old.write_bytes(b'not decoded by inventory')
            search._validate_profile_inventory(root,search.search_layout())
            unknown=root/'assets/other.bin';unknown.write_bytes(b'unknown')
            with self.assertRaises(ValueError):search._validate_profile_inventory(root,search.search_layout())
            unknown.unlink();new=root/'assets'/local.PACKET;new.symlink_to(old)
            with self.assertRaises(ValueError):search._validate_profile_inventory(root,search.search_layout(search.LOCAL_PROFILE))
            new.unlink();(root/'assets'/local.BYTE).write_bytes(b'leftover local profile')
            with self.assertRaises(ValueError):search._validate_profile_inventory(root,search.search_layout())

    def test_profile_attribute_duplicates_and_wrong_loader_are_not_collapsed(self):
        for extra in ['data-search-runtime-profile="x" data-search-runtime-profile="x"','data-search-format="7" data-search-format="7"','data-search-profile="x" data-search-profile="x"']:
            parser=search.SearchForms();parser.feed('<form data-site-search '+extra+'></form>')
            self.assertTrue(parser.duplicate_versions)
        self.assertFalse(search._current_loader('assets/site-search-v7.js?v='+search.version('site-search-v7.js'),'index.html',search.LOCAL_PROFILE))
        self.assertTrue(search._current_loader('assets/'+local.CONTROLLER+'?v='+search.version(local.CONTROLLER),'index.html',search.LOCAL_PROFILE))


if __name__=='__main__':unittest.main()
