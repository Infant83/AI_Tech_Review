"""Canonical format5/6 LZMA-alone envelopes around unchanged v3 search bytes.

The offline generator uses Python's standard-library liblzma binding with fixed
filter settings. It makes no cross-version compressed-byte reproducibility
claim. The receiver validates the envelope and fixed known-size header before
constructing a decoder, then caps native output at the declared size plus one.
Logical input/output bounds are not a claim about browser/native peak memory.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import lzma

try:
    from .site_search_gzip import canonical_json, TransportError, _json, _inner, ENVELOPE_KEYS, SHA256
    from .site_search_wire import MAX_WIRE_BYTES
except ImportError:
    from site_search_gzip import canonical_json, TransportError, _json, _inner, ENVELOPE_KEYS, SHA256
    from site_search_wire import MAX_WIRE_BYTES

MAX_RAW_BYTES = 2 * 1024 * 1024
MAX_COMPRESSED_BYTES = 2 * 1024 * 1024
DICTIONARY_BYTES = 1024 * 1024
MEMORY_LIMIT_BYTES = 8 * 1024 * 1024
FILTER_SETTINGS = {"id": lzma.FILTER_LZMA1, "preset": 6, "dict_size": DICTIONARY_BYTES,
                   "lc": 3, "lp": 0, "pb": 2}


def _require(condition, code):
    if not condition:
        raise TransportError(code)


def _header(packed: bytes, expected: int) -> None:
    """Accept one fixed LZMA1 property/dictionary and a known bounded size."""
    _require(type(packed) is bytes and 18 <= len(packed) <= MAX_COMPRESSED_BYTES, "compressed_limit")
    _require(type(expected) is int and 0 < expected <= MAX_RAW_BYTES, "size")
    _require(packed[0] == 0x5D
             and int.from_bytes(packed[1:5], "little") == DICTIONARY_BYTES
             and packed[13] == 0, "lzma_properties")
    _require(packed[9:13] == b"\0" * 4
             and int.from_bytes(packed[5:13], "little") == expected, "lzma_header_size")


def encode_lzma_transport(raw_v3: bytes, *, version: int = 5) -> bytes:
    """Preserve exact v3 bytes using one explicitly selected known-size version."""
    _require(type(version) is int and version in {5, 6}, "version_encoding")
    _require(type(raw_v3) is bytes and 0 < len(raw_v3) <= MAX_RAW_BYTES, "raw_limit")
    _inner(raw_v3)  # Existing duplicate/shape, thirteen-field and UTF16 limits.
    try:
        packed = bytearray(lzma.compress(raw_v3, format=lzma.FORMAT_ALONE, filters=[dict(FILTER_SETTINGS)]))
    except (lzma.LZMAError, ValueError, MemoryError) as error:
        raise TransportError("lzma_generator") from error
    _require(18 <= len(packed) <= MAX_COMPRESSED_BYTES, "compressed_limit")
    _require(packed[5:13] == b"\xff" * 8, "generator_header")
    packed[5:13] = len(raw_v3).to_bytes(8, "little")
    packed = bytes(packed)
    _header(packed, len(raw_v3))
    envelope = {"version": version, "encoding": "lzma-alone-base64", "bytes": len(raw_v3),
                "sha256": hashlib.sha256(raw_v3).hexdigest(),
                "compressedBytes": len(packed), "compressedSha256": hashlib.sha256(packed).hexdigest(),
                "data": base64.b64encode(packed).decode("ascii")}
    raw = canonical_json(envelope)
    _require(len(raw) <= MAX_WIRE_BYTES, "envelope_limit")
    _require(decode_lzma_transport(raw, version=version) == raw_v3, "generator_roundtrip")
    return raw


def decode_lzma_transport(raw: bytes, *, version: int = 5) -> bytes:
    """Return exact inner bytes only after binding, header and bounded EOF checks."""
    _require(type(version) is int and version in {5, 6}, "version_encoding")
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_WIRE_BYTES, "envelope_limit")
    value = _json(raw)
    _require(isinstance(value, dict) and tuple(value) == ENVELOPE_KEYS, "keys")
    _require(type(value["version"]) is int and value["version"] == version
             and value["encoding"] == "lzma-alone-base64", "version_encoding")
    _require(type(value["bytes"]) is int and 0 < value["bytes"] <= MAX_RAW_BYTES, "size")
    _require(type(value["compressedBytes"]) is int
             and 18 <= value["compressedBytes"] <= MAX_COMPRESSED_BYTES, "size")
    for key in ("sha256", "compressedSha256"):
        _require(isinstance(value[key], str) and SHA256.fullmatch(value[key]), "hash")
    data = value["data"]
    _require(isinstance(data, str) and len(data) == 4 * ((value["compressedBytes"] + 2) // 3), "base64_size")
    try:
        packed = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error) as error:
        raise TransportError("base64") from error
    _require(base64.b64encode(packed).decode("ascii") == data, "base64_canonical")
    _require(len(packed) == value["compressedBytes"]
             and hashlib.sha256(packed).hexdigest() == value["compressedSha256"], "compressed_binding")
    _require(canonical_json(value) == raw, "canonical")
    _header(packed, value["bytes"])
    # Some native known-size decoders can finish at the declared output size
    # without consuming an explicit end marker. Keep the received/bound header
    # unchanged, but use unknown size in a bounded private decoder copy so EOF
    # requires the same explicit EOS marker as the browser byte decoder.
    decoder_input = packed[:5] + b"\xff" * 8 + packed[13:]
    try:
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=MEMORY_LIMIT_BYTES)
        restored = decoder.decompress(decoder_input, max_length=value["bytes"] + 1)
    except (lzma.LZMAError, EOFError, ValueError, MemoryError) as error:
        raise TransportError("lzma") from error
    _require(len(restored) == value["bytes"] and decoder.eof and not decoder.unused_data, "lzma_size_eof")
    _require(hashlib.sha256(restored).hexdigest() == value["sha256"], "raw_binding")
    _inner(restored)
    return restored
