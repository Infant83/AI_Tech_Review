"""A hold is scoped to one verified edition, never a general removal permission."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.publication_hold import hold_digest
from scripts.publication_release import validate_release


class TestPublicationHold(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / 'site'
        self.site.mkdir()
        self.review = '2027-01-02_test'
        self.doc = '2027-01-02-test-ko'
        self.link = 'reviews/' + self.review + '/index.html'
        self.pdf = 'archive/files/' + self.doc + '.pdf'
        checksum = hashlib.sha256(b'test').hexdigest()
        self.before = dict(version=1, publications={self.review: {'topic': 'review'}},
                           archive={self.doc: {'references': [self.pdf]}},
                           reviews={self.review: {'references': [self.link]}}, external={},
                           files={p: dict(sha256=checksum, content_sha256=checksum, bytes=4)
                                  for p in (self.link, self.pdf, 'other.pdf')},
                           missing_files=[], declared_hash_mismatches=[])
        self.after = copy.deepcopy(self.before)
        self.after['reviews'].clear()
        self.after['archive'].clear()
        self.after['publications'].clear()
        for path in (self.link, self.pdf):
            del self.after['files'][path]
        self.hold = self.root / 'publication/holds' / (self.review + '.json')
        self.hold.parent.mkdir(parents=True)
        bound = {('reviews', self.review), ('publications', self.review), ('archive', self.doc)}
        self.hold.write_text(json.dumps(dict(version=1, reason='Review pending',
                                             archive_ids=[self.doc],
                                             baseline_sha256=hold_digest(self.before, bound))))

    def check(self):
        return validate_release(self.before, self.after, hold_root=self.root, site=self.site)

    def test_only_exact_removals(self):
        self.assertFalse(validate_release(self.before, self.after)['ok'])
        self.assertTrue(self.check()['ok'])
        del self.after['files']['other.pdf']
        self.assertFalse(self.check()['ok'])

    def test_stale_baseline_rejected(self):
        self.before['files'][self.pdf]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'published edition'):
            self.check()

    def test_previous_hold_blocks_reappearance_and_stray_files(self):
        self.before = copy.deepcopy(self.after)
        self.assertTrue(self.check()['ok'])
        self.after['reviews'][self.review] = {}
        with self.assertRaisesRegex(ValueError, 'still active'):
            self.check()
        self.after['reviews'].clear()
        leaked = self.site / self.link
        leaked.parent.mkdir(parents=True)
        leaked.write_text('stale')
        with self.assertRaisesRegex(ValueError, 'public staging'):
            self.check()

    def test_archive_cannot_target_another_article(self):
        record = json.loads(self.hold.read_text())
        record['archive_ids'] = ['2027-01-02-other-ko']
        self.hold.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'Unrelated'):
            self.check()
