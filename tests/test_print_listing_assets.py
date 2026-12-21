"""Bind the offline printing proof to listing, reader and search asset pairs.

This CI regression reads only repository bytes and uses the Python standard
library. It does not run the printer or require Terser/Acorn. The pinned printer
performs the semantic AST comparison when maintainers regenerate these files;
its manifest must then describe the exact source AND output that are committed.
"""
from pathlib import Path
import hashlib
import json
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "scripts/print-only-listing-assets.json"
PAIRS = {
    "scripts/public_assets/site-search-core.js": "scripts/public_assets/site-search-core.source.js",
    "scripts/public_assets/site-search-v5.js": "scripts/public_assets/site-search-v5.source.js",
    "scripts/public_assets/site-search-lzma-v5.js": "scripts/public_assets/site-search-lzma-v5.source.js",
    "scripts/public_assets/site-search-lzma-worker-v5.js": "scripts/public_assets/site-search-lzma-worker-v5.source.js",
    "scripts/public_assets/site-search-lzma-byte-v5.js": "scripts/public_assets/site-search-lzma-byte-v5.source.js",

    "scripts/assets/briefings.js": "scripts/assets/briefings.source.js",
    "scripts/public_assets/listing-pages.js": "scripts/public_assets/listing-pages.source.js",
    ".automation/reader-engagement/frontend/reader-activity.js": ".automation/reader-engagement/frontend/reader-activity.source.js",
    ".automation/reader-engagement/frontend/reader-engagement.js": ".automation/reader-engagement/frontend/reader-engagement.source.js",
    ".automation/reader-engagement/frontend/reader-updates.js": ".automation/reader-engagement/frontend/reader-updates.source.js",
    "scripts/public_assets/site-search-wire-v3.js": "scripts/public_assets/site-search-wire-v3.source.js",
    "scripts/public_assets/site-search-v3.js": "scripts/public_assets/site-search-v3.source.js",
    "scripts/public_assets/site-search-gzip-v4.js": "scripts/public_assets/site-search-gzip-v4.source.js",
    "scripts/public_assets/site-search-gzip-worker-v4.js": "scripts/public_assets/site-search-gzip-worker-v4.source.js",
    "scripts/public_assets/site-search-v4.js": "scripts/public_assets/site-search-v4.source.js",
    "scripts/public_assets/site-search-v6.js": "scripts/public_assets/site-search-v6.source.js",
    "scripts/public_assets/site-search-lzma-v6.js": "scripts/public_assets/site-search-lzma-v6.source.js",
    "scripts/public_assets/site-search-v7.js": "scripts/public_assets/site-search-v7.source.js",
    "scripts/public_assets/site-search-binary-v7.js": "scripts/public_assets/site-search-binary-v7.source.js",
}


class PrintListingAssetTests(unittest.TestCase):
    def manifest(self):
        return json.loads(MANIFEST.read_bytes())

    def test_manifest_describes_only_the_pinned_printing_only_pairs(self):
        manifest = self.manifest()
        self.assertEqual(manifest["version"], 1)
        self.assertEqual(manifest["status"], "PRINTING_ONLY_SEMANTIC_AST_VERIFIED")
        self.assertEqual(manifest["tool"], "Terser")
        self.assertEqual(manifest["tool_version"], "5.44.1")
        self.assertIs(manifest["compression"], False)
        self.assertIs(manifest["mangling"], False)
        self.assertEqual(manifest["comments_preserved"], "@license|@preserve")
        self.assertEqual(manifest["reproduce"],
                         "node scripts/print_listing_assets.cjs <verified-node_modules-directory>")
        self.assertEqual(manifest["parser"], "Acorn 8.19.0")
        self.assertEqual(manifest["AST_normalization"], [
            "Positions excluded", "Literal.raw excluded; template raw retained",
            "Noncomputed init {name} normalized to {name:name} only for equal Identifier names and no method",
        ])
        self.assertEqual(manifest["printer_postprocess"],
                         "Per-file tokenizer-offset spacing policies listed in files[].printer_postprocess; no string replacement.")
        records = manifest["files"]
        self.assertIsInstance(records, list)
        self.assertEqual(len(records), len(PAIRS))
        self.assertEqual({record["output"]: record["source"] for record in records}, PAIRS)
        for record in records:
            with self.subTest(output=record["output"]):
                self.assertIs(record["semantic_AST_equivalent"], True)
                self.assertEqual(record["source"], record["output"].replace(".js", ".source.js"))
                policies = ["Single ASCII space after Arrow tokens using tokenizer offsets; no string replacement."]
                if record["output"] not in {"scripts/assets/briefings.js", "scripts/public_assets/listing-pages.js"}:
                    policies.append("Single ASCII space after ternary Question tokens using tokenizer offsets; no string replacement.")
                self.assertEqual(record["printer_postprocess"], policies)

    def test_source_and_output_hashes_and_sizes_match_the_committed_bytes(self):
        records = self.manifest()["files"]
        self.assertEqual({record["output"] for record in records}, set(PAIRS))
        for record in records:
            with self.subTest(output=record["output"]):
                self.assertEqual(record["source"], PAIRS[record["output"]])
                for side in ("source", "output"):
                    path = record[side]
                    expected_sha = record[side + "_sha256"]
                    expected_bytes = record[side + "_bytes"]
                    self.assertIsInstance(expected_sha, str)
                    self.assertIsNotNone(re.fullmatch(r"[0-9a-f]{64}", expected_sha))
                    self.assertIs(type(expected_bytes), int)
                    self.assertGreaterEqual(expected_bytes, 0)
                    raw = (ROOT / path).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), expected_sha,
                                     path + " changed without a matching pinned printer proof")
                    self.assertEqual(len(raw), expected_bytes,
                                     path + " size is outside its recorded printing proof")


if __name__ == "__main__":
    unittest.main()
