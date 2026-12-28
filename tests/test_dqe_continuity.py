import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.publication_release import validate_release
from scripts.publication_snapshot import capture_site


CATALOG = "assets/search-index/catalog.json"
GENERATED = ("assets/dqe-fields-ko.js", "assets/dqe-fields-en.js",
             "assets/site-search-index.js", "assets/site-search-v8.js", CATALOG)


def shard(payload):
    return "assets/search-index/" + hashlib.sha256(payload).hexdigest() + ".json"


def snapshot(files):
    with tempfile.TemporaryDirectory() as directory:
        site = Path(directory)
        (site / "manifest.json").write_text("[]")
        for name, payload in files.items():
            path = site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
        return capture_site(site)


class DqeContinuityTests(unittest.TestCase):
    def test_cutover_then_regeneration_keep_stable_assets(self):
        previous = {"assets/search-records-v7-local.bin": b"v7"}
        first = {**previous, **dict.fromkeys(GENERATED, b"[]"), shard(b"[1]"): b"[1]"}
        second = {**previous, **dict.fromkeys(GENERATED, b"[2]"), shard(b"[2]"): b"[2]"}
        old = snapshot(first)
        self.assertTrue(validate_release(snapshot(previous), old)["ok"])
        result = validate_release(old, snapshot(second))
        self.assertTrue(result["ok"], result)
        self.assertCountEqual(result["reviewed_changes"], GENERATED)
        for name in (*GENERATED, *previous):
            with self.subTest(removed=name):
                missing = snapshot({k: v for k, v in second.items() if k != name})
                self.assertIn({"kind": "reference_missing", "path": name},
                              validate_release(old, missing)["blockers"])

    def test_retirement_needs_new_catalog_and_exact_original_hash(self):
        current = snapshot({CATALOG: b"[]"})
        for old, path in ((b"[]", shard(b"[1]")), (b"[1]", shard(b"[2]")),
                          (b"[1]", shard(b"[1]") + ".bak"),
                          (b"[1]", "assets/search-index/nested/" + Path(shard(b"[1]")).name)):
            with self.subTest(path=path):
                previous = snapshot({CATALOG: old, path: b"[1]"})
                self.assertIn({"kind": "reference_missing", "path": path},
                              validate_release(previous, current)["blockers"])

    def test_new_or_reused_hash_url_cannot_serve_other_bytes(self):
        path = shard(b"[1]")
        old = snapshot({CATALOG: b"[1]", path: b"[1]"})
        # Even a trailing newline changes the addressed bytes.
        new = snapshot({CATALOG: b"[2]", path: b"[1]\n"})
        declaration = {path: {"before": old["files"][path]["sha256"],
                              "after": new["files"][path]["sha256"]}}
        for previous in (snapshot({}), old):
            result = validate_release(previous, new, declaration)
            self.assertIn({"kind": "search_shard_hash_mismatch", "path": path}, result["blockers"])

    def test_sibling_assets_still_need_exact_declarations(self):
        names = ("assets/dqe-fields-fr.js", "assets/dqe-fields-ko.js.bak",
                 "assets/site-search-v80.js", "assets/search-index/other.json")
        result = validate_release(snapshot(dict.fromkeys(names, b"old")),
                                  snapshot(dict.fromkeys(names, b"new")))
        self.assertCountEqual(result["blockers"],
                              [{"kind": "undeclared_content_change", "path": name} for name in names])
