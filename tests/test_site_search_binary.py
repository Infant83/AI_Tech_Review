"""Format7 changes only the outer framing, not the native v3/LZMA domain."""
import base64
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts import site_search_binary as transport
from scripts import site_search_lzma as legacy
from scripts import site_search_wire as wire


class SearchBinaryTests(unittest.TestCase):
    def setUp(self):
        first = dict.fromkeys(wire.FIELDS, "")
        first.update(id="binary-first", scope="reviews", title="한글 🧪 e\u0301", url="reviews/first/",
                     date="2026-12-21", summary="Original public summary", text="A\0B\nC")
        second = {**first, "id": "binary-second", "title": "\ud800\udfff e\u0301", "url": "reviews/second/"}
        self.records = [first, second]
        self.raw = b" \n" + legacy.canonical_json(wire.encode_records_v3(self.records)) + b"\t\n"

    def parts(self, packet):
        count = int.from_bytes(packet[6:10], "little")
        return json.loads(packet[10:10 + count]), packet[10 + count:]

    def frame(self, header, tail, header_raw=None):
        raw = (json.dumps(header, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")
               if header_raw is None else header_raw)
        return b"ATRL7\n" + len(raw).to_bytes(4, "little") + raw + tail

    def rejects(self, packet):
        with self.assertRaises(ValueError) as caught:
            transport.decode_binary_transport(packet)
        self.assertNotIn("PRIVATE_SENTINEL", str(caught.exception))

    def test_exact_old_encoder_tail_ordered_ascii_header_and_raw_inverse(self):
        packet = transport.encode_binary_transport(self.raw)
        header, tail = self.parts(packet)
        old = json.loads(legacy.encode_lzma_transport(self.raw, version=6))
        self.assertEqual(packet[:6], b"ATRL7\n")
        self.assertEqual(tuple(header), ("version", "encoding", "bytes", "sha256", "compressedBytes", "compressedSha256"))
        self.assertEqual((header["version"], header["encoding"]), (7, "lzma-alone-binary"))
        self.assertEqual(tail, base64.b64decode(old["data"], validate=True))
        self.assertEqual(header["sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual(packet, self.frame(header, tail))
        count = int.from_bytes(packet[6:10], "little")
        self.assertLessEqual(count, 512)
        self.assertFalse(packet[10:10 + count].endswith(b"\n"))
        restored = transport.decode_binary_transport(packet)
        self.assertEqual(restored, self.raw)
        actual = wire.decode_wire_v3(json.loads(restored))["records"]
        # JSON may represent a valid surrogate pair as one Python scalar.
        # Preserve the original v3 interpretation and exact UTF16 units.
        self.assertEqual(actual, wire.decode_wire_v3(json.loads(self.raw))["records"])
        self.assertEqual(len(actual), len(self.records))
        for given, expected in zip(actual, self.records):
            self.assertEqual(tuple(given), wire.FIELDS)
            for field in wire.FIELDS:
                self.assertEqual(given[field].encode("utf-16-le", "surrogatepass"),
                                 expected[field].encode("utf-16-le", "surrogatepass"))

    def test_magic_prefix_header_bounds_and_exact_packet_length_before_native(self):
        packet = transport.encode_binary_transport(self.raw)
        header, tail = self.parts(packet)
        invalid = [b"", packet[:5], b"ATRL6\n" + packet[6:], packet[:9],
                   packet[:6] + (0).to_bytes(4, "little") + packet[10:],
                   packet[:6] + (513).to_bytes(4, "little") + packet[10:],
                   packet[:6] + (0xffffffff).to_bytes(4, "little") + packet[10:],
                   packet[:-1], packet + b"x", self.frame(header, tail[:-1])]
        with patch.object(legacy, "decode_lzma_transport") as decoder:
            for value in invalid:
                with self.subTest(length=len(value)):
                    self.rejects(value)
            decoder.assert_not_called()
        with patch.object(transport, "MAX_WIRE_BYTES", len(packet)):
            self.assertEqual(transport.decode_binary_transport(packet), self.raw)
        with patch.object(transport, "MAX_WIRE_BYTES", len(packet) - 1), \
             patch.object(legacy, "decode_lzma_transport") as decoder:
            self.rejects(packet)
            decoder.assert_not_called()

    def test_header_duplicate_unknown_order_types_nonfinite_and_noncanonical_before_native(self):
        packet = transport.encode_binary_transport(self.raw)
        normal, tail = self.parts(packet)
        mutations = [dict(normal, version=True), dict(normal, version=7.0), dict(normal, version=6),
                     dict(normal, encoding="lzma-alone-base64"), dict(normal, bytes=False),
                     dict(normal, bytes=0), dict(normal, bytes=legacy.MAX_RAW_BYTES + 1),
                     dict(normal, compressedBytes=True), dict(normal, compressedBytes=17),
                     dict(normal, compressedBytes=legacy.MAX_COMPRESSED_BYTES + 1),
                     dict(normal, sha256="A" * 64), dict(normal, compressedSha256="PRIVATE_SENTINEL"),
                     dict(normal, extra="PRIVATE_SENTINEL"), {k: v for k, v in normal.items() if k != "sha256"},
                     dict(reversed(list(normal.items())))]
        raw = json.dumps(normal, separators=(",", ":")).encode()
        raw_changes = [raw + b"\n", b" " + raw, b"\xef\xbb\xbf" + raw,
                       raw.replace(b'"version":7,', b'"version":7,"version":7,', 1),
                       raw.replace(b'"version":7,', b'"version":NaN,', 1),
                       raw.replace(b'"version":7,', b'"version":Infinity,', 1), b"\xff", raw[:-1]]
        with patch.object(legacy, "decode_lzma_transport") as decoder:
            for value in mutations:
                with self.subTest(header=value):
                    self.rejects(self.frame(value, tail))
            for value in raw_changes:
                with self.subTest(header=value[:40]):
                    self.rejects(self.frame(normal, tail, value))
            decoder.assert_not_called()

    def test_compressed_binding_and_known_lzma_header_fail_before_native(self):
        packet = transport.encode_binary_transport(self.raw)
        normal, tail = self.parts(packet)
        with patch.object(legacy, "decode_lzma_transport") as decoder:
            self.rejects(self.frame(dict(normal, compressedSha256="0" * 64), tail))
            self.rejects(self.frame(dict(normal, bytes=len(self.raw) + 1), tail))
            for index in (0, 1, 5, 9, 13):
                changed = tail[:index] + bytes([tail[index] ^ 1]) + tail[index + 1:]
                header = dict(normal, compressedSha256=hashlib.sha256(changed).hexdigest())
                self.rejects(self.frame(header, changed))
            decoder.assert_not_called()
        with self.assertRaisesRegex(ValueError, "raw_binding"):
            transport.decode_binary_transport(self.frame(dict(normal, sha256="0" * 64), tail))

    def test_coherently_rebound_trailing_second_stream_and_missing_eos_refuse(self):
        normal, tail = self.parts(transport.encode_binary_transport(self.raw))
        for changed in (tail + b"\0", tail + tail, tail[:-1]):
            header = dict(normal, compressedBytes=len(changed), compressedSha256=hashlib.sha256(changed).hexdigest())
            self.rejects(self.frame(header, changed))
        missing_eos = bytes.fromhex("5d000010000100000000000000000000000000")
        header = dict(normal, bytes=1, sha256=hashlib.sha256(b"\0").hexdigest(),
                      compressedBytes=len(missing_eos), compressedSha256=hashlib.sha256(missing_eos).hexdigest())
        with self.assertRaisesRegex(ValueError, "lzma_size_eof"):
            transport.decode_binary_transport(self.frame(header, missing_eos))

    def test_old_json_profile_is_not_accepted_as_packet_or_automatic_fallback(self):
        old = legacy.encode_lzma_transport(self.raw, version=6)
        with patch.object(legacy, "decode_lzma_transport") as decoder:
            self.rejects(old)
            decoder.assert_not_called()
        packet = transport.encode_binary_transport(self.raw)
        with self.assertRaises(ValueError):
            legacy.decode_lzma_transport(packet, version=6)

    def test_original_raw_domain_and_size_limits_are_not_narrowed_or_increased(self):
        padded = self.raw + b" " * (legacy.MAX_RAW_BYTES - len(self.raw))
        self.assertEqual(transport.decode_binary_transport(transport.encode_binary_transport(padded)), padded)
        for raw in (True, bytearray(self.raw), b"", padded + b" "):
            with self.subTest(kind=type(raw).__name__), patch.object(legacy.lzma, "compress") as compressor:
                with self.assertRaises(ValueError):
                    transport.encode_binary_transport(raw)
                compressor.assert_not_called()
        self.assertEqual((transport.MAX_RAW_BYTES, transport.MAX_COMPRESSED_BYTES,
                          legacy.DICTIONARY_BYTES, transport.MAX_WIRE_BYTES),
                         (2 * 1024 * 1024, 2 * 1024 * 1024, 1024 * 1024, 8 * 1024 * 1024))


if __name__ == "__main__":
    unittest.main()
