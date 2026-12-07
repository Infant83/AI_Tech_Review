"""Canonical format4 gzip envelope; the enclosed v3 search wire is unchanged.

Zopfli is an offline generator dependency only. Receiver validation uses bounded
stdlib zlib output and accepts exactly one complete gzip member. These logical
byte limits do not describe a native browser decoder's internal allocations.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import re
import zlib

try:
    from .site_search_wire import MAX_WIRE_BYTES, decode_wire_v3
except ImportError:
    from site_search_wire import MAX_WIRE_BYTES, decode_wire_v3

ZOPFLI_VERSION = "0.2.3.post1"
ZOPFLI_ITERATIONS = 15
ENVELOPE_KEYS = ("version", "encoding", "bytes", "sha256", "compressedBytes", "compressedSha256", "data")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


class TransportError(ValueError):
    def __init__(self, code):
        super().__init__("Invalid public search transport (" + code + ").")


def _require(condition, code):
    if not condition:
        raise TransportError(code)


def canonical_json(value) -> bytes:
    # Escape isolated surrogate units without changing any valid UTF8 string.
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .encode("utf-8", "backslashreplace") + b"\n")


def _json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, "duplicate_key")
            result[key] = value
        return result
    def nonfinite(_value):
        raise TransportError("nonfinite")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise TransportError("json") from error


def _inner(raw):
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_WIRE_BYTES, "raw_limit")
    wire = _json(raw)
    decode_wire_v3(wire)  # Existing row/field, UTF16 and decoded JSON limits.
    return wire


def encode_gzip_transport(raw_v3: bytes) -> bytes:
    """Preserve exact v3 bytes in a reproducible, seven-key format4 envelope."""
    _inner(raw_v3)
    try:
        _require(version("zopfli") == ZOPFLI_VERSION, "generator_version")
        from zopfli.gzip import compress
    except (ImportError, PackageNotFoundError) as error:
        raise TransportError("generator_missing") from error
    packed = compress(raw_v3, numiterations=ZOPFLI_ITERATIONS)
    _require(0 < len(packed) <= MAX_WIRE_BYTES, "compressed_limit")
    envelope = {"version": 4, "encoding": "gzip-base64", "bytes": len(raw_v3),
                "sha256": hashlib.sha256(raw_v3).hexdigest(),
                "compressedBytes": len(packed), "compressedSha256": hashlib.sha256(packed).hexdigest(),
                "data": base64.b64encode(packed).decode("ascii")}
    raw = canonical_json(envelope)
    _require(len(raw) <= MAX_WIRE_BYTES, "envelope_limit")
    _require(decode_gzip_transport(raw) == raw_v3, "generator_roundtrip")
    return raw


def decode_gzip_transport(raw: bytes) -> bytes:
    """Validate bounded canonical input and return the exact enclosed v3 bytes."""
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_WIRE_BYTES, "envelope_limit")
    value = _json(raw)
    _require(isinstance(value, dict) and tuple(value) == ENVELOPE_KEYS, "keys")
    _require(type(value["version"]) is int and value["version"] == 4
             and value["encoding"] == "gzip-base64", "version_encoding")
    for key in ("bytes", "compressedBytes"):
        _require(type(value[key]) is int and 0 < value[key] <= MAX_WIRE_BYTES, "size")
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
    try:
        decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
        restored = decoder.decompress(packed, value["bytes"] + 1)
    except zlib.error as error:
        raise TransportError("gzip") from error
    _require(len(restored) == value["bytes"] and decoder.eof
             and not decoder.unused_data and not decoder.unconsumed_tail, "gzip_size_eof")
    _require(hashlib.sha256(restored).hexdigest() == value["sha256"], "raw_binding")
    _inner(restored)
    return restored
