from __future__ import annotations

import base64
from copy import deepcopy
import hashlib
import json
import lzma
import unittest
from unittest.mock import patch

from scripts import site_search_lzma as transport
from scripts import site_search_wire as wire


class SearchLzmaTests(unittest.TestCase):
    def setUp(self):
        first = dict.fromkeys(wire.FIELDS, "")
        first.update(id="synthetic-first", scope="reviews", title="한글 🧪 e\u0301",
                     title_en="Exact title", url="reviews/synthetic/", url_en="reviews/synthetic/en/",
                     date="2026-12-15", summary="Complete public summary", text="Complete public summary")
        second = dict(first, id="synthetic-second", title="🧪\ud800 e\u0301\udfff",
                      summary='\n\t"\\', headings="A\0B\nC")
        self.records = [first, second]
        self.raw = transport.canonical_json(wire.encode_records_v3(self.records))

    def pack(self, raw):
        packed = bytearray(lzma.compress(raw, format=lzma.FORMAT_ALONE,
                                         filters=[dict(transport.FILTER_SETTINGS)]))
        packed[5:13] = len(raw).to_bytes(8, "little")
        return bytes(packed)

    def wrap(self, raw=None, packed=None):
        raw = self.raw if raw is None else raw
        packed = self.pack(raw) if packed is None else packed
        return {"version": 5, "encoding": "lzma-alone-base64", "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "compressedBytes": len(packed),
                "compressedSha256": hashlib.sha256(packed).hexdigest(),
                "data": base64.b64encode(packed).decode("ascii")}

    def rejects(self, value, match=None):
        raw = value if isinstance(value, bytes) else transport.canonical_json(value)
        with self.assertRaises(ValueError) as caught:
            transport.decode_lzma_transport(raw)
        self.assertNotIn("PRIVATE_SENTINEL", str(caught.exception))
        if match:
            self.assertIn(match, str(caught.exception))

    def test_fixed_filter_generator_local_repeatability_exact_rows_and_header(self):
        before = deepcopy(self.records)
        first = transport.encode_lzma_transport(self.raw)
        self.assertEqual(first, transport.encode_lzma_transport(self.raw))
        value = json.loads(first)
        self.assertEqual(tuple(value), transport.ENVELOPE_KEYS)
        self.assertEqual(value["version"], 5)
        self.assertEqual(value["encoding"], "lzma-alone-base64")
        packed = base64.b64decode(value["data"], validate=True)
        self.assertEqual(packed[:5], bytes.fromhex("5d00001000"))
        self.assertEqual(int.from_bytes(packed[5:13], "little"), len(self.raw))
        self.assertEqual(packed[9:14], b"\0" * 5)
        self.assertEqual(transport.decode_lzma_transport(first), self.raw)
        actual = wire.decode_wire_v3(json.loads(transport.decode_lzma_transport(first)))
        self.assertEqual(actual["records"], before)
        self.assertEqual([tuple(row) for row in actual["records"]], [wire.FIELDS, wire.FIELDS])
        self.assertEqual(self.records, before)

    def test_explicit_version6_changes_only_envelope_version_and_never_accepts_v5_implicitly(self):
        original = transport.encode_lzma_transport(self.raw)
        current = transport.encode_lzma_transport(self.raw, version=6)
        five, six = json.loads(original), json.loads(current)
        self.assertEqual(tuple(six), transport.ENVELOPE_KEYS)
        self.assertEqual(six["version"], 6)
        self.assertEqual({key: value for key, value in five.items() if key != "version"},
                         {key: value for key, value in six.items() if key != "version"})
        self.assertEqual(transport.decode_lzma_transport(current, version=6), self.raw)
        self.assertEqual(wire.decode_wire_v3(json.loads(transport.decode_lzma_transport(current, version=6)))["records"],
                         self.records)
        for payload, expected in ((original, 6), (current, 5)):
            with self.subTest(expected=expected), patch.object(transport.lzma, "LZMADecompressor") as native:
                with self.assertRaisesRegex(ValueError, "version_encoding"):
                    transport.decode_lzma_transport(payload, version=expected)
                native.assert_not_called()
        with self.assertRaises(ValueError):
            transport.decode_lzma_transport(current)
        for version in (True, False, 6.0, "6", None, 4, 7):
            with self.subTest(version=version), patch.object(transport.lzma, "compress") as compressor:
                with self.assertRaisesRegex(ValueError, "version_encoding"):
                    transport.encode_lzma_transport(self.raw, version=version)
                compressor.assert_not_called()
            with self.subTest(version=version), patch.object(transport.lzma, "LZMADecompressor") as native:
                with self.assertRaisesRegex(ValueError, "version_encoding"):
                    transport.decode_lzma_transport(current, version=version)
                native.assert_not_called()

    def test_version6_keeps_same_old_raw_domain_and_rejects_binding_or_trailing_stream_changes(self):
        raw = b" \n" + self.raw + b"\t\n"
        current = transport.encode_lzma_transport(raw, version=6)
        self.assertEqual(transport.decode_lzma_transport(current, version=6), raw)
        normal = json.loads(current)
        for changes in ({"bytes": transport.MAX_RAW_BYTES + 1}, {"compressedBytes": transport.MAX_COMPRESSED_BYTES + 1},
                        {"sha256": "0" * 64}, {"compressedSha256": "0" * 64}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                transport.decode_lzma_transport(transport.canonical_json({**normal, **changes}), version=6)
        packed = base64.b64decode(normal["data"]) + b"trailing"
        forged = {**normal, "compressedBytes": len(packed), "compressedSha256": hashlib.sha256(packed).hexdigest(),
                  "data": base64.b64encode(packed).decode("ascii")}
        with self.assertRaisesRegex(ValueError, "lzma_size_eof"):
            transport.decode_lzma_transport(transport.canonical_json(forged), version=6)

    def test_inner_literal_whitespace_and_all_unicode_units_are_lossless(self):
        raw = b" \n\t" + self.raw + b" \n"
        encoded = transport.encode_lzma_transport(raw)
        restored = transport.decode_lzma_transport(encoded)
        self.assertEqual(restored, raw)
        decoded = wire.decode_wire_v3(json.loads(restored))
        for index, expected in enumerate(self.records):
            for field in wire.FIELDS:
                self.assertEqual(decoded["records"][index][field].encode("utf-16-le", "surrogatepass"),
                                 expected[field].encode("utf-16-le", "surrogatepass"))
        empty = transport.canonical_json(wire.encode_records_v3([], "coverage\ud800"))
        self.assertEqual(transport.decode_lzma_transport(transport.encode_lzma_transport(empty)), empty)

    def test_missing_extra_reordered_wrong_typed_control_values_fail_before_native_decoder(self):
        normal = self.wrap()
        changes = [lambda d: d.pop("sha256"), lambda d: d.update(extra="PRIVATE_SENTINEL"),
                   lambda d: d.update(version=True), lambda d: d.update(version=5.0),
                   lambda d: d.update(version=4), lambda d: d.update(encoding="lzma"),
                   lambda d: d.update(bytes=True), lambda d: d.update(bytes=1.0),
                   lambda d: d.update(bytes=0), lambda d: d.update(bytes=transport.MAX_RAW_BYTES + 1),
                   lambda d: d.update(compressedBytes=False), lambda d: d.update(compressedBytes=17),
                   lambda d: d.update(compressedBytes=transport.MAX_COMPRESSED_BYTES + 1),
                   lambda d: d.update(sha256="A" * 64), lambda d: d.update(compressedSha256=None),
                   lambda d: d.update(data=[])]
        with patch.object(transport.lzma, "LZMADecompressor") as native:
            for index, change in enumerate(changes):
                with self.subTest(index=index):
                    value = deepcopy(normal); change(value); self.rejects(value)
            self.rejects(dict(reversed(list(normal.items()))))
            native.assert_not_called()

    def test_duplicate_nonfinite_invalid_utf8_and_noncanonical_json_refuse_before_native(self):
        normal = self.wrap()
        raw = transport.canonical_json(normal)
        bad = (raw[:-1], raw + b" ", b"\xef\xbb\xbf" + raw, raw + b"\xff",
               json.dumps(normal, indent=2).encode() + b"\n",
               raw.replace(b'{"version":5,', b'{"version":5,"version":5,', 1),
               raw.replace(b'{"version":5,', b'{"version":NaN,"version":5,', 1))
        with patch.object(transport.lzma, "LZMADecompressor") as native:
            for value in bad:
                with self.subTest(length=len(value)):
                    self.rejects(value)
            native.assert_not_called()

    def test_base64_canonical_alphabet_padding_and_nonzero_pad_bits(self):
        value = self.wrap()
        with patch.object(transport.lzma, "LZMADecompressor") as native:
            for invalid in (value["data"] + "=", " " + value["data"][1:], "-" + value["data"][1:]):
                self.rejects(dict(value, data=invalid))
            for suffix in (b"", b" ", b"  ", b"   "):
                value = self.wrap(self.raw + suffix)
                if value["data"].endswith("="):
                    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
                    offset = -3 if value["data"].endswith("==") else -2
                    alternate = alphabet[alphabet.index(value["data"][offset]) + 1]
                    value["data"] = value["data"][:offset] + alternate + value["data"][offset + 1:]
                    self.rejects(value, "base64_canonical")
                    break
            else:
                self.fail("No padded synthetic fixture")
            native.assert_not_called()

    def test_hash_and_size_binding_before_native_and_raw_hash_after(self):
        normal = self.wrap()
        with patch.object(transport.lzma, "LZMADecompressor") as native:
            for key, replacement in (("compressedSha256", "0" * 64),
                                     ("bytes", len(self.raw) - 1), ("bytes", len(self.raw) + 1),
                                     ("compressedBytes", normal["compressedBytes"] + 1)):
                with self.subTest(key=key):
                    self.rejects(dict(normal, **{key: replacement}))
            native.assert_not_called()
        self.rejects(dict(normal, sha256="0" * 64), "raw_binding")

    def test_all_header_bytes_fixed_unknown_highword_properties_dictionary_and_range_refuse(self):
        packed = self.pack(self.raw)
        invalids = []
        for index in range(14):
            changed = bytearray(packed); changed[index] ^= 1; invalids.append(bytes(changed))
        unknown = bytearray(packed); unknown[5:13] = b"\xff" * 8; invalids.append(bytes(unknown))
        for dictionary in (0, transport.DICTIONARY_BYTES - 1, transport.DICTIONARY_BYTES + 1, 0xffffffff):
            changed = bytearray(packed); changed[1:5] = dictionary.to_bytes(4, "little"); invalids.append(bytes(changed))
        for prop in (0, 92, 94, 224, 225, 255):
            changed = bytearray(packed); changed[0] = prop; invalids.append(bytes(changed))
        with patch.object(transport.lzma, "LZMADecompressor") as native:
            for index, value in enumerate(invalids):
                with self.subTest(index=index):
                    self.rejects(self.wrap(packed=value))  # Compressed SHA rebound intentionally.
            native.assert_not_called()

    def test_single_complete_stream_no_truncation_trailing_zero_byte_or_second_stream(self):
        packed = self.pack(self.raw)
        second = self.pack(b"second stream")
        for value in (packed[:17], packed[:18], packed[:-1], packed[:-5], packed + b"x", packed + b"\0", packed + second):
            with self.subTest(length=len(value)):
                self.rejects(self.wrap(packed=value))

    def test_native_known_size_without_complete_eos_cannot_bypass_receiver(self):
        # A literal zero plus range flush, without EOPM. The known-size header
        # lets native liblzma finish after that byte; merely truncating a normal
        # EOS-bearing stream does not reliably construct this boundary case.
        packed = bytes.fromhex("5d000010000100000000000000000000000000")
        native = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=8 * 1024 * 1024)
        self.assertEqual(native.decompress(packed, max_length=2), b"\0")
        self.assertTrue(native.eof)
        self.assertEqual(native.unused_data, b"")
        self.rejects(self.wrap(raw=b"\0", packed=packed), "lzma_size_eof")

    def test_declared_output_smaller_larger_and_bomb_stop_at_plus_one(self):
        packed = self.pack(self.raw)
        for size in (len(self.raw) - 1, len(self.raw) + 1):
            changed = bytearray(packed); changed[5:13] = size.to_bytes(8, "little")
            value = self.wrap(packed=bytes(changed)); value["bytes"] = size
            self.rejects(value)
        expanded = self.pack(b"a" * (1024 * 1024))
        changed = bytearray(expanded); changed[5:13] = (64).to_bytes(8, "little")
        value = self.wrap(packed=bytes(changed)); value["bytes"] = 64
        self.rejects(value)

    def test_receiver_passes_memory_and_output_limits_to_native_decoder(self):
        value = self.wrap()
        real = lzma.LZMADecompressor
        seen = []
        class Receiver:
            def __init__(self, *args, **kwargs):
                seen.append(("init", args, kwargs)); self.actual = real(*args, **kwargs)
            def decompress(self, data, *, max_length):
                seen.append(("decompress", len(data), max_length, data[5:13]))
                return self.actual.decompress(data, max_length=max_length)
            @property
            def eof(self):
                return self.actual.eof
            @property
            def unused_data(self):
                return self.actual.unused_data
        with patch.object(transport.lzma, "LZMADecompressor", Receiver):
            self.assertEqual(transport.decode_lzma_transport(transport.canonical_json(value)), self.raw)
        self.assertEqual(seen[0], ("init", (), {"format": lzma.FORMAT_ALONE, "memlimit": 8 * 1024 * 1024}))
        self.assertEqual(seen[1], ("decompress", value["compressedBytes"], len(self.raw) + 1, b"\xff" * 8))
        with patch.object(transport, "MEMORY_LIMIT_BYTES", 1024):
            self.rejects(value, "lzma")

    def test_envelope_raw_compressed_caps_exact_and_one_over(self):
        value = self.wrap(); encoded = transport.canonical_json(value)
        with patch.object(transport, "MAX_WIRE_BYTES", len(encoded)):
            self.assertEqual(transport.decode_lzma_transport(encoded), self.raw)
        with patch.object(transport, "MAX_WIRE_BYTES", len(encoded) - 1):
            self.rejects(encoded, "envelope_limit")
        with patch.object(transport, "MAX_RAW_BYTES", len(self.raw)):
            self.assertEqual(transport.decode_lzma_transport(encoded), self.raw)
        with patch.object(transport, "MAX_RAW_BYTES", len(self.raw) - 1):
            self.rejects(encoded, "size")
            with self.assertRaisesRegex(ValueError, "raw_limit"):
                transport.encode_lzma_transport(self.raw)
        with patch.object(transport, "MAX_COMPRESSED_BYTES", value["compressedBytes"]):
            self.assertEqual(transport.decode_lzma_transport(encoded), self.raw)
        with patch.object(transport, "MAX_COMPRESSED_BYTES", value["compressedBytes"] - 1):
            self.rejects(encoded, "size")
        for bad in (None, "PRIVATE_SENTINEL", bytearray(encoded), b""):
            with self.assertRaises(ValueError):
                transport.decode_lzma_transport(bad)

    def test_existing_v3_duplicate_shape_expansion_and_non_utf8_fail_closed(self):
        duplicate = self.raw.replace(b'{"version":3,', b'{"version":3,"version":3,', 1)
        shape = json.loads(self.raw); shape["columns"][0][0] = None
        for raw in (duplicate, transport.canonical_json(shape), self.raw + b"\xff"):
            self.rejects(self.wrap(raw))
            with self.assertRaises(ValueError):
                transport.encode_lzma_transport(raw)
        units = sum(len(v.encode("utf-16-le", "surrogatepass")) // 2
                    for v in [wire.COVERAGE, *(v for row in self.records for v in row.values())])
        for constant, limit in (("MAX_EXPANDED_UTF16_UNITS", units),):
            with patch.object(wire, constant, limit):
                self.assertEqual(transport.decode_lzma_transport(transport.canonical_json(self.wrap())), self.raw)
            with patch.object(wire, constant, limit - 1):
                self.rejects(self.wrap())


if __name__ == "__main__":
    unittest.main()
