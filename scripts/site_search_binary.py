"""Bounded format7 binary framing of the unchanged format6 LZMA-alone tail.

Only transport framing changes. Native decoding, raw v3/UTF16 domain, fixed
LZMA properties/dictionary, SHA bindings and complete EOS rules stay in the
existing codec. This is not a compressed-byte reproducibility claim.
"""
from __future__ import annotations

import base64
import hashlib
import json

try:
    from . import site_search_lzma as legacy
    from .site_search_gzip import TransportError, _json, canonical_json, SHA256
    from .site_search_wire import MAX_WIRE_BYTES
except ImportError:
    import site_search_lzma as legacy
    from site_search_gzip import TransportError, _json, canonical_json, SHA256
    from site_search_wire import MAX_WIRE_BYTES

MAGIC = b"ATRL7\n"
HEADER_KEYS = ("version", "encoding", "bytes", "sha256", "compressedBytes", "compressedSha256")
MAX_HEADER_BYTES = 512
MAX_RAW_BYTES = legacy.MAX_RAW_BYTES
MAX_COMPRESSED_BYTES = legacy.MAX_COMPRESSED_BYTES


def _require(condition, code):
    if not condition:
        raise TransportError(code)


def _canonical_header(value):
    # Header values are ASCII metadata; no LF, matching JSON.stringify exactly.
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _header_and_tail(packet):
    _require(type(packet) is bytes and 10 < len(packet) <= MAX_WIRE_BYTES, "packet_limit")
    _require(packet[:6] == MAGIC, "packet_magic")
    length = int.from_bytes(packet[6:10], "little")
    _require(0 < length <= MAX_HEADER_BYTES and 10 + length <= len(packet), "packet_header_limit")
    raw_header, tail = packet[10:10 + length], packet[10 + length:]
    header = _json(raw_header)
    _require(type(header) is dict and tuple(header) == HEADER_KEYS, "packet_keys")
    _require(type(header["version"]) is int and header["version"] == 7
             and header["encoding"] == "lzma-alone-binary", "version_encoding")
    _require(type(header["bytes"]) is int and 0 < header["bytes"] <= MAX_RAW_BYTES, "size")
    _require(type(header["compressedBytes"]) is int
             and 18 <= header["compressedBytes"] <= MAX_COMPRESSED_BYTES, "size")
    for key in ("sha256", "compressedSha256"):
        _require(type(header[key]) is str and SHA256.fullmatch(header[key]), "hash")
    _require(_canonical_header(header) == raw_header, "packet_canonical")
    _require(len(tail) == header["compressedBytes"]
             and hashlib.sha256(tail).hexdigest() == header["compressedSha256"], "compressed_binding")
    legacy._header(tail, header["bytes"])
    return header, tail


def encode_binary_transport(raw_v3: bytes) -> bytes:
    """Preserve the exact old6 encoder's tail and complete accepted raw domain."""
    envelope = _json(legacy.encode_lzma_transport(raw_v3, version=6))
    tail = base64.b64decode(envelope["data"], validate=True)
    header = {"version": 7, "encoding": "lzma-alone-binary",
              **{key: envelope[key] for key in HEADER_KEYS[2:]}}
    raw_header = _canonical_header(header)
    _require(0 < len(raw_header) <= MAX_HEADER_BYTES, "packet_header_limit")
    packet = MAGIC + len(raw_header).to_bytes(4, "little") + raw_header + tail
    _require(len(packet) <= MAX_WIRE_BYTES, "packet_limit")
    _require(decode_binary_transport(packet) == raw_v3, "generator_roundtrip")
    return packet


def decode_binary_transport(packet: bytes) -> bytes:
    """Validate framing first, then use the original bounded native receiver."""
    header, tail = _header_and_tail(packet)
    envelope = {"version": 6, "encoding": "lzma-alone-base64",
                **{key: header[key] for key in HEADER_KEYS[2:]},
                "data": base64.b64encode(tail).decode("ascii")}
    # <=2MiB tail plus base64/header fits the unchanged8MiB old envelope bound.
    return legacy.decode_lzma_transport(canonical_json(envelope), version=6)
