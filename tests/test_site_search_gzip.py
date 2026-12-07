from __future__ import annotations

import base64
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import site_search_gzip as transport
from scripts import site_search_wire as wire


class SearchGzipTests(unittest.TestCase):
    def setUp(self):
        record = dict.fromkeys(wire.FIELDS, "")
        record.update(id="synthetic", scope="reviews", title="한글 🧪 e\u0301",
                      title_en="Exact title", url="reviews/synthetic/",
                      summary="Complete public summary", text="Complete public summary")
        self.records = [record]
        self.raw = transport.canonical_json(wire.encode_records_v3(self.records))

    def wrap(self, raw=None, packed=None):
        raw = self.raw if raw is None else raw
        packed = gzip.compress(raw, mtime=0) if packed is None else packed
        return {"version": 4, "encoding": "gzip-base64", "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "compressedBytes": len(packed),
                "compressedSha256": hashlib.sha256(packed).hexdigest(),
                "data": base64.b64encode(packed).decode("ascii")}

    def rejects(self, value):
        raw = value if isinstance(value, bytes) else transport.canonical_json(value)
        with self.assertRaises(ValueError) as caught:
            transport.decode_gzip_transport(raw)
        self.assertNotIn("PRIVATE_SENTINEL", str(caught.exception))

    def test_pinned_offline_generator_is_reproducible_and_exact(self):
        before = deepcopy(self.records)
        first = transport.encode_gzip_transport(self.raw)
        self.assertEqual(first, transport.encode_gzip_transport(self.raw))
        value = json.loads(first)
        self.assertEqual(tuple(value), transport.ENVELOPE_KEYS)
        self.assertEqual(value["version"], 4)
        self.assertEqual(value["encoding"], "gzip-base64")
        packed = base64.b64decode(value["data"], validate=True)
        self.assertEqual(gzip.decompress(packed), self.raw)
        self.assertEqual(transport.decode_gzip_transport(first), self.raw)
        restored = wire.decode_wire_v3(json.loads(transport.decode_gzip_transport(first)))
        self.assertEqual(restored["records"], before)
        self.assertEqual(self.records, before)
        with patch.object(transport, "version", return_value="unreviewed"):
            with self.assertRaisesRegex(ValueError, "generator_version"):
                transport.encode_gzip_transport(self.raw)

    def test_exact_inner_bytes_are_preserved_including_valid_json_whitespace(self):
        raw = self.raw + b" \n"
        self.assertEqual(transport.decode_gzip_transport(transport.canonical_json(self.wrap(raw))), raw)

    def test_missing_extra_wrong_keys_and_typed_control_values_fail_closed(self):
        normal = self.wrap()
        changes = [lambda d: d.pop("sha256"), lambda d: d.update(extra="PRIVATE_SENTINEL"),
                   lambda d: d.update(version=True), lambda d: d.update(version=4.0),
                   lambda d: d.update(version=3), lambda d: d.update(encoding="gzip"),
                   lambda d: d.update(bytes=True), lambda d: d.update(bytes=1.0),
                   lambda d: d.update(bytes=0), lambda d: d.update(bytes=transport.MAX_WIRE_BYTES + 1),
                   lambda d: d.update(compressedBytes=False), lambda d: d.update(sha256="A" * 64),
                   lambda d: d.update(compressedSha256=None), lambda d: d.update(data=[])]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                bad = deepcopy(normal); change(bad); self.rejects(bad)

    def test_duplicate_nonfinite_noncanonical_and_invalid_utf8_json_refuse(self):
        raw = transport.canonical_json(self.wrap())
        for invalid in (raw[:-1], raw + b" ", b"\xef\xbb\xbf" + raw, raw + b"\xff",
                        json.dumps(self.wrap(), indent=2).encode() + b"\n",
                        raw.replace(b'{"version":4,', b'{"version":4,"version":4,', 1),
                        raw.replace(b'{"version":4,', b'{"version":NaN,"version":4,', 1),
                        transport.canonical_json(dict(reversed(list(self.wrap().items()))))):
            with self.subTest(length=len(invalid)):
                self.rejects(invalid)

    def test_base64_alphabet_padding_and_nonzero_pad_bits_are_rejected(self):
        value = self.wrap()
        for invalid in (value["data"] + "=", " " + value["data"][1:], "-" + value["data"][1:]):
            bad = dict(value, data=invalid); self.rejects(bad)
        # A different pad-bit spelling can decode to the same bytes. It must
        # still fail the canonical-base64 check rather than bind ambiguously.
        for suffix in (b"", b" ", b"  "):
            value = self.wrap(self.raw + suffix)
            if value["data"].endswith("="):
                alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
                offset = -3 if value["data"].endswith("==") else -2
                old = value["data"][offset]
                alternate = alphabet[alphabet.index(old) + 1]
                value["data"] = value["data"][:offset] + alternate + value["data"][offset + 1:]
                self.rejects(value)
                break
        else:
            self.fail("No padded synthetic fixture")

    def test_both_size_and_digest_bindings_are_checked(self):
        for key, replacement in (("sha256", "0" * 64), ("compressedSha256", "0" * 64),
                                 ("bytes", len(self.raw) - 1), ("bytes", len(self.raw) + 1),
                                 ("compressedBytes", self.wrap()["compressedBytes"] + 1)):
            with self.subTest(key=key, replacement=replacement):
                self.rejects(dict(self.wrap(), **{key: replacement}))

    def test_single_complete_gzip_crc_no_truncation_extra_bytes_or_members(self):
        packed = gzip.compress(self.raw, mtime=0)
        corrupt_crc = packed[:-8] + bytes([packed[-8] ^ 1]) + packed[-7:]
        for invalid in (packed[:-1], packed + b"x", packed + gzip.compress(b"", mtime=0), corrupt_crc,
                        b"not gzip PRIVATE_SENTINEL"):
            self.rejects(self.wrap(packed=invalid))

    def test_expansion_stops_at_declared_size_plus_one(self):
        packed = gzip.compress(b"a" * (1024 * 1024), mtime=0)
        value = self.wrap(packed=packed)
        value["bytes"] = 64
        self.rejects(value)

    def test_envelope_actual_byte_limit_exact_and_one_over(self):
        raw = transport.canonical_json(self.wrap())
        self.assertGreaterEqual(len(raw), len(self.raw))
        with patch.object(transport, "MAX_WIRE_BYTES", len(raw)):
            self.assertEqual(transport.decode_gzip_transport(raw), self.raw)
        with patch.object(transport, "MAX_WIRE_BYTES", len(raw) - 1):
            self.rejects(raw)
        with patch.object(transport, "MAX_WIRE_BYTES", len(self.raw) - 1):
            with self.assertRaisesRegex(ValueError, "raw_limit"):
                transport.encode_gzip_transport(self.raw)

    def test_unchanged_inner_v3_shape_json_and_expansion_limits_are_enforced(self):
        duplicate = self.raw.replace(b'{"version":3,', b'{"version":3,"version":3,', 1)
        bad = json.loads(self.raw); bad["columns"][0][0] = None
        for raw in (duplicate, transport.canonical_json(bad)):
            self.rejects(self.wrap(raw))
        expected = wire.decode_wire_v3(json.loads(self.raw))
        for constant, exact in (("MAX_INPUT_BYTES", len(transport.canonical_json(expected)) - 1),
                                ("MAX_EXPANDED_UTF16_UNITS", sum(len(v.encode("utf-16-le", "surrogatepass")) // 2
                                  for v in [wire.COVERAGE, *self.records[0].values()]))):
            with patch.object(wire, constant, exact):
                self.assertEqual(transport.decode_gzip_transport(transport.canonical_json(self.wrap())), self.raw)
            with patch.object(wire, constant, exact - 1):
                self.rejects(self.wrap())

    def test_isolated_surrogates_astral_combining_escapes_and_empty_rows_are_lossless(self):
        record = dict.fromkeys(wire.FIELDS, "")
        record.update(id="unicode", title="🧪\ud800 e\u0301\udfff", summary='\n\t"\\')
        raw = transport.canonical_json(wire.encode_records_v3([record], "coverage\ud800"))
        restored = transport.decode_gzip_transport(transport.canonical_json(self.wrap(raw)))
        self.assertEqual(restored, raw)
        decoded = wire.decode_wire_v3(json.loads(restored))
        for field in wire.FIELDS:
            self.assertEqual(decoded["records"][0][field].encode("utf-16-le", "surrogatepass"),
                             record[field].encode("utf-16-le", "surrogatepass"))
        empty = transport.canonical_json(wire.encode_records_v3([], ""))
        self.assertEqual(transport.decode_gzip_transport(transport.canonical_json(self.wrap(empty))), empty)

    def test_real_v3_cutover_pin_keeps_exact_hash_and_217_rows(self):
        from scripts.site_search import V3_SHA256, frozen_v3_raw
        raw = frozen_v3_raw()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), V3_SHA256)
        self.assertEqual(len(wire.decode_wire_v3(json.loads(raw))["records"]), 217)


if __name__ == "__main__":
    unittest.main()
