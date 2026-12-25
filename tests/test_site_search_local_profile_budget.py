"""Native cost accounting on independent tiny literals, not real search assets."""
import gzip,hashlib,json,random,tempfile,unittest
from pathlib import Path
from scripts import site_payload_budget as budget

PROFILE='main-four-binary-local-byte-v1'
FOUR={'site-search-runtime-v7-local.js','site-search-lzma-worker-v7-local.js',
      'site-search-lzma-byte-v7-local.js','search-records-v7-local.bin'}
OLD7={'site-search-runtime-v7.js','site-search-lzma-worker-v5.js','site-search-lzma-byte-v5.js','search-records-v7.bin'}

class LocalProfileBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.site=Path(self.tmp.name);self.assets=self.site/'assets';self.assets.mkdir()
        # These independent bytes are not a codec/runtime and are never executed.
        for index,name in enumerate(sorted(set().union(*budget.SEARCH_CLOSURES.values()))):
            (self.assets/name).write_bytes(('tiny legacy literal '+name).encode()+bytes(range(index+1)))
        (self.assets/'site-search-v7.js').write_bytes(b'/* tiny original loader */')
        self.local_bytes={name:('tiny separate profile literal '+name).encode()+bytes(range(7+index))
                          for index,name in enumerate(sorted(FOUR))}
        self.controller=b'/* tiny separate loader fixture; not real JS */'
    def local(self):
        for name,raw in self.local_bytes.items():(self.assets/name).write_bytes(raw)
        (self.assets/'site-search-v7-local.js').write_bytes(self.controller)
    def markup(self,attrs=None,loader='site-search-v7-local.js',extra=''):
        attrs=attrs if attrs is not None else 'data-search-format="7" data-search-runtime-profile="'+PROFILE+'"'
        digest=hashlib.sha256((self.assets/loader).read_bytes()).hexdigest()[:12]
        return '<html><body><form data-site-search '+attrs+'></form><script src="assets/'+loader+'?v='+digest+'"></script>'+extra+'</body></html>'
    def page(self,text):
        (self.site/'index.html').write_text(text)
    def cost(self,names):
        return sum(len(gzip.compress((self.assets/name).read_bytes(),mtime=0)) for name in names)

    def test_native_two_separate_seven_closures_and_original_default_report(self):
        self.page(self.markup(attrs='data-search-format="7"',loader='site-search-v7.js'))
        old=budget.check_budget(self.site)
        self.assertTrue(old['ok'],old['failures'])
        self.assertNotIn('lazy_search_gzip_by_profile',old)
        self.assertNotIn('declared_profiles',old['active_search'])
        self.assertEqual(old['active_search']['gzip_by_format'],{'v7':self.cost(OLD7)})
        self.local();self.page(self.markup());result=budget.check_budget(self.site)
        self.assertTrue(result['ok'],result['failures'])
        self.assertEqual(result['lazy_search_gzip_by_format']['v7'],self.cost(OLD7))
        self.assertEqual(result['lazy_search_gzip_by_profile'],{PROFILE:self.cost(FOUR)})
        self.assertEqual(result['lazy_search_files_by_profile'][PROFILE],sorted(FOUR))
        self.assertEqual(result['lazy_search_gzip_bytes'],max(*result['lazy_search_gzip_by_format'].values(),self.cost(FOUR)))
        self.assertEqual(result['active_search']['gzip_by_format'],{})
        self.assertEqual(result['active_search']['gzip_by_profile'],{PROFILE:self.cost(FOUR)})
        self.assertEqual(result['active_search']['gzip_bytes'],self.cost(FOUR))
        self.assertEqual(result['active_search']['declared_formats'],['7'])
        self.assertEqual(result['active_search']['declared_profiles'],[PROFILE])
        self.assertFalse(result['native_gzip_backend']['cached_costs_used'])

    def test_inactive_original_or_local_expensive_closure_cannot_hide(self):
        self.local();self.page(self.markup())
        original=(self.assets/'search-records-v7.bin').read_bytes()
        (self.assets/'search-records-v7.bin').write_bytes(random.Random(130).randbytes(100050))
        result=budget.check_budget(self.site)
        self.assertFalse(result['ok']);self.assertGreater(result['lazy_search_gzip_by_format']['v7'],100000)
        self.assertEqual(result['active_search']['gzip_bytes'],self.cost(FOUR))
        (self.assets/'search-records-v7.bin').write_bytes(original)
        (self.assets/'search-records-v7-local.bin').write_bytes(random.Random(131).randbytes(100050))
        self.page(self.markup(attrs='data-search-format="7"',loader='site-search-v7.js'))
        hidden=budget.check_budget(self.site)
        self.assertFalse(hidden['ok']);self.assertGreater(hidden['lazy_search_gzip_by_profile'][PROFILE],100000)
        self.assertEqual(hidden['active_search']['gzip_bytes'],self.cost(OLD7))

    def test_missing_partial_and_symlinked_local_closure_is_incomplete(self):
        self.local();self.page(self.markup())
        for name in sorted(FOUR):
            with self.subTest(missing=name):
                path=self.assets/name;raw=path.read_bytes();path.unlink()
                result=budget.check_budget(self.site)
                self.assertFalse(result['ok']);self.assertEqual(result['active_search']['cost_status'],'incomplete')
                self.assertIsNone(result['active_search']['gzip_bytes']);path.write_bytes(raw)
        path=self.assets/'site-search-lzma-byte-v7-local.js';path.unlink();path.symlink_to(self.assets/'site-search-lzma-byte-v5.js')
        self.assertFalse(budget.check_budget(self.site)['ok']);path.unlink()
        for name in FOUR:
            candidate=self.assets/name
            if candidate.exists():candidate.unlink()
        # The controller alone still activates the four-resource requirement.
        self.page(self.markup(attrs='data-search-format="7"',loader='site-search-v7.js'))
        partial=budget.check_budget(self.site)
        self.assertFalse(partial['ok']);self.assertEqual(sum('Local search profile requires missing' in error for error in partial['failures']),4)

    def test_unknown_mixed_duplicate_or_wrong_loader_profiles_are_rejected(self):
        self.local()
        declarations=[
            'data-search-format="7" data-search-runtime-profile="other"',
            'data-search-format="5" data-search-runtime-profile="'+PROFILE+'"',
            'data-search-format="7" data-search-runtime-profile="'+PROFILE+'" data-search-runtime-profile="'+PROFILE+'"',
            'data-search-format="7" data-search-format="7" data-search-runtime-profile="'+PROFILE+'"',
            'data-search-format="7" data-search-runtime-profile="'+PROFILE+'" data-search-worker-version="aaaaaaaaaaaa" data-search-worker-version="aaaaaaaaaaaa"',
            'data-search-format="7" data-search-runtime-profile="'+PROFILE+'" data-search-worker-version',
            'data-search-format="7"',
        ]
        for attrs in declarations:
            with self.subTest(attrs=attrs):
                self.page(self.markup(attrs=attrs));result=budget.check_budget(self.site)
                self.assertFalse(result['ok']);self.assertEqual(result['active_search']['cost_status'],'incomplete')
        self.page(self.markup(extra='<form data-site-search data-search-format="7"></form>'))
        mixed=budget.check_budget(self.site);self.assertFalse(mixed['ok']);self.assertTrue(any('Mixed search runtime' in error for error in mixed['failures']))
        self.page(self.markup(loader='site-search-v7.js'));self.assertFalse(budget.check_budget(self.site)['ok'])
        self.page(self.markup().replace('?v=','?v=bad'));self.assertFalse(budget.check_budget(self.site)['ok'])
        parser=budget.Resources();parser.handle_starttag('form',[('data-site-search',None),('data-search-format',7),('data-search-runtime-profile',7)])
        self.assertIn('non_string',parser.search_formats);self.assertTrue(parser.search_declaration_errors)

    def test_new_four_resources_stay_lazy_and_review_line_does_not_become_gate(self):
        self.local();self.assertTrue(FOUR.issubset(budget.LAZY_SEARCH))
        self.page(self.markup(extra='<script src="assets/site-search-runtime-v7-local.js"></script>'))
        eager=budget.check_budget(self.site);self.assertFalse(eager['ok']);self.assertTrue(any('before interaction' in error for error in eager['failures']))
        (self.assets/'search-records-v7-local.bin').write_bytes(random.Random(132).randbytes(98000))
        self.page(self.markup());review=budget.check_budget(self.site)
        self.assertTrue(review['ok'],review['failures']);self.assertLess(review['active_search']['review_headroom_bytes'],0)
        self.assertGreater(review['active_search']['hard_headroom_bytes'],0)

    def test_initial_and_same_source_cold_limits_are_not_relaxed(self):
        self.local();self.page(self.markup())
        payload={'document_columns':{'id':[],'date':[],'series':[],'title':[],'title_en':[],'summary':[],'summary_en':[],
            'tags':[],'language':[],'href':[],'editorial_href':[],'editorial_en_href':[]},'months':[],'latest_month':''}
        raw=(json.dumps(payload,separators=(',',':'))+'\n').encode();(self.assets/'briefing-calendar-v1.json').write_bytes(raw)
        digest=hashlib.sha256(raw).hexdigest()
        descriptor={'format':'briefing-calendar-v1','src':'assets/briefing-calendar-v1.json?sha='+digest,'sha256':digest,
            'bytes':len(raw),'prefix':'','months':[],'latest_month':''}
        extra='<script id="briefing-data" type="application/json">'+json.dumps(descriptor,separators=(',',':'))+'</script><script src="assets/briefings.js?v=aaaaaaaaaaaa"></script>'
        (self.assets/'briefings.js').write_bytes(b'/* tiny calendar loader */');self.page(self.markup(extra=extra))
        good=budget.check_budget(self.site);self.assertTrue(good['ok'],good['failures'])
        calendar=good['pages']['index.html']['briefing_calendar']
        self.assertEqual(calendar['deferred_gzip_bytes'],len(gzip.compress(raw,mtime=0)))
        self.assertEqual(calendar['max_cold_initial_plus_calendar_gzip_bytes'],calendar['same_source_inline_initial_gzip_bytes']+5000)
        (self.assets/'briefings.js').write_bytes(random.Random(133).randbytes(16000))
        cold=budget.check_budget(self.site);self.assertFalse(cold['ok']);self.assertTrue(any('same-source inline baseline +5KB' in error for error in cold['failures']))
        self.page(self.markup(extra='<!--'+random.Random(134).randbytes(6000).hex()+'-->'))
        initial=budget.check_budget(self.site,baseline_payload={'index.html':0})
        self.assertFalse(initial['ok']);self.assertEqual(initial['pages']['index.html']['max_gzip_bytes'],5000)
        self.assertTrue(any('Initial HTML/JS/CSS exceeds budget' in error for error in initial['failures']))

if __name__=='__main__':unittest.main()
