"""Pure byte construction/inverse for one reviewed DEC5e30 historical span.

This module does not read Git, open files, follow links, write, or infer lineage.
The caller independently binds the recorded source revision to its Git blob.
"""
from __future__ import annotations

import hashlib
import json
import re


FORMAT = "atrl-markdown-history-one-span"
PROFILE = "DEC-5e30f3a0-B1-through-2026-11-22"
SCHEMA_VERSION = 1
SOURCE_REVISION = "bc91164e14ccdd90fc0a9f3d8d70181b7da480aa"
SOURCE_PATH = "operations/decisions/DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1.md"
SOURCE_BLOB = "1d5e2e2f8dff6408f38d16ef1b7310aa427d2d93"
SOURCE_BYTES = 158239
SOURCE_SHA256 = "80d7c1dd243cef97b3a512748ae7087e253167e1763485372c84521cfe2d18d1"
START, END = 17403, 33079
SPAN_BYTES = 15676
SPAN_SHA256 = "1fb2cc641b509276ded181b8ec06bd1c3848f160cf45db10a8127ed3bb507a54"
PREFIX_SHA256 = "a14d0bf1b1553ff1c51fb9a18cd904844f21e89e60cba1b12316b9c29f8b3175"
SUFFIX_SHA256 = "28ac2df10f040459b5ef5d30177efe7fdf46f276a37ef90449ab1aa7c717a75f"
HISTORY_PATH = "operations/history/DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1-B1-through-2026-11-22.md"
MANIFEST_PATH = HISTORY_PATH.removesuffix(".md") + ".json"
MAX_SOURCE_BYTES = 256 * 1024
MAX_CURRENT_BYTES = 256 * 1024
MAX_HISTORY_BYTES = 16 * 1024
MAX_MANIFEST_BYTES = 16 * 1024
HEADINGS = (
    "## B1 · 독립 임시 Git 저장소의 첫 로컬 후보",
    "## 실행 경계와 예상 파일",
    "## 세 자료의 권위를 나눈다",
    "## 최소 처리와 실제 ref CAS",
    "## 반드시 재현할 실패와 종료 판정",
    "## 주체와 권한의 범위",
    "## B1 당시 착수·독립 검토 목표",
    "## 11/22 B1 정식 감수와 다음 경계 검토",
)
ANCHORS = (
    "b1--독립-임시-git-저장소의-첫-로컬-후보",
    "실행-경계와-예상-파일",
    "세-자료의-권위를-나눈다",
    "최소-처리와-실제-ref-cas",
    "반드시-재현할-실패와-종료-판정",
    "주체와-권한의-범위",
    "b1-당시-착수독립-검토-목표",
    "1122-b1-정식-감수와-다음-경계-검토",
)
RUN_LINKS = (
    "../runs/20261121T100433Z-3a554559-0ba7-4df2-9c43-8ee657cbf5ca.md",
    "../runs/20261122T015838Z-3ba14e8e-9790-4e31-8554-905ccfcb168d.md",
)


class MarkdownHistoryError(ValueError):
    """The supplied bytes are outside the fixed reviewed profile."""


def _fail(reason: str) -> None:
    raise MarkdownHistoryError(reason)


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _bytes(raw: bytes, limit: int, label: str) -> None:
    if type(raw) is not bytes or len(raw) > limit:
        _fail("invalid_" + label + "_bytes")


def _stub() -> bytes:
    history = "../history/" + HISTORY_PATH.rsplit("/", 1)[1]
    manifest = "../history/" + MANIFEST_PATH.rsplit("/", 1)[1]
    source = "https://github.com/Infant83/AI_Tech_Review/blob/" + SOURCE_REVISION + "/" + SOURCE_PATH
    introduction = (
        "<!-- atrl-markdown-history-one-span:DEC5e30-B1:begin -->\n"
        "> 아래 여덟 구간은 완료된 B1의 당시 실행·감수 근거다. "
        "[원문](" + history + ")에 UTF8 bytes를 그대로 보존했고, "
        "[분리 명세](" + manifest + ")는 [고정 원판본 A](" + source + ")와 한 구간의 해시·경계를 기록한다. "
        "현재 계약·권한은 이 구간 밖의 본문을 따른다. 이력 이동은 새 운영 쓰기·서버 인가·발행 완료나 성능 개선을 뜻하지 않는다.\n\n"
    )
    sections = "".join(heading + "\n\n[당시 원문](" + history + "#" + anchor + ")\n\n"
                       for heading, anchor in zip(HEADINGS, ANCHORS))
    return (introduction + sections + "<!-- atrl-markdown-history-one-span:DEC5e30-B1:end -->\n\n").encode("utf-8")


def _validate_source(source_raw: bytes, source_revision: str) -> None:
    _bytes(source_raw, MAX_SOURCE_BYTES, "source")
    if type(source_revision) is not str or source_revision != SOURCE_REVISION:
        _fail("unknown_source_revision")
    if (len(source_raw) != SOURCE_BYTES or _sha(source_raw) != SOURCE_SHA256
            or _blob(source_raw) != SOURCE_BLOB):
        _fail("source_preimage_mismatch")
    if (_sha(source_raw[:START]) != PREFIX_SHA256 or _sha(source_raw[END:]) != SUFFIX_SHA256
            or len(source_raw[START:END]) != SPAN_BYTES or _sha(source_raw[START:END]) != SPAN_SHA256):
        _fail("source_span_mismatch")
    try:
        selected = source_raw[START:END].decode("utf-8")
    except UnicodeError:
        _fail("invalid_source_utf8")
    if (tuple(re.findall(r"^## .+$", selected, re.MULTILINE)) != HEADINGS
            or tuple(re.findall(r"\]\(([^)]+)\)", selected)) != RUN_LINKS):
        _fail("source_structure_mismatch")


def _manifest(current_raw: bytes, stub: bytes) -> dict:
    return {
        "format": FORMAT,
        "schema_version": SCHEMA_VERSION,
        "profile": PROFILE,
        "source": {"revision": SOURCE_REVISION, "path": SOURCE_PATH, "git_blob": SOURCE_BLOB,
                   "raw_bytes": SOURCE_BYTES, "raw_sha256": SOURCE_SHA256},
        "span": {"start_inclusive": START, "end_exclusive": END,
                 "raw_bytes": SPAN_BYTES, "raw_sha256": SPAN_SHA256},
        "history": {"path": HISTORY_PATH, "raw_bytes": SPAN_BYTES, "raw_sha256": SPAN_SHA256},
        "snapshot": {"path": SOURCE_PATH, "raw_bytes": len(current_raw), "raw_sha256": _sha(current_raw),
                     "stub_start": START, "stub_bytes": len(stub), "stub_sha256": _sha(stub),
                     "prefix_bytes": START, "prefix_sha256": PREFIX_SHA256,
                     "suffix_bytes": SOURCE_BYTES - END, "suffix_sha256": SUFFIX_SHA256},
        "headings": list(HEADINGS), "anchors": list(ANCHORS), "run_links": list(RUN_LINKS),
    }


def _encoded_manifest(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _pairs(pairs: list[tuple[str, object]]) -> dict:
    value = {}
    for key, item in pairs:
        if key in value:
            _fail("duplicate_manifest_field")
        value[key] = item
    return value


def _constant(_value: str) -> None:
    _fail("nonfinite_manifest_value")


def _same(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(_same(actual[key], expected[key]) for key in expected)
    if type(expected) is list:
        return len(actual) == len(expected) and all(_same(left, right) for left, right in zip(actual, expected))
    return actual == expected


def plan_cut(source_raw: bytes, source_revision: str) -> tuple[bytes, bytes, bytes]:
    """Construct fixed B/H/manifest bytes; source-commit binding is the caller's gate."""
    _validate_source(source_raw, source_revision)
    history_raw = source_raw[START:END]
    stub = _stub()
    current_raw = source_raw[:START] + stub + source_raw[END:]
    manifest_raw = _encoded_manifest(_manifest(current_raw, stub))
    _bytes(current_raw, MAX_CURRENT_BYTES, "current")
    _bytes(history_raw, MAX_HISTORY_BYTES, "history")
    _bytes(manifest_raw, MAX_MANIFEST_BYTES, "manifest")
    return current_raw, history_raw, manifest_raw


def reconstruct(current_raw: bytes, history_raw: bytes, manifest_raw: bytes) -> bytes:
    """Explicitly invert exact frozen B, never a later changed current C."""
    _bytes(current_raw, MAX_CURRENT_BYTES, "current")
    _bytes(history_raw, MAX_HISTORY_BYTES, "history")
    _bytes(manifest_raw, MAX_MANIFEST_BYTES, "manifest")
    try:
        manifest = json.loads(manifest_raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_constant)
    except MarkdownHistoryError:
        raise
    except (UnicodeError, ValueError, RecursionError):
        _fail("invalid_manifest_json")
    stub = _stub()
    if not _same(manifest, _manifest(current_raw, stub)):
        _fail("manifest_profile_mismatch")
    if len(history_raw) != SPAN_BYTES or _sha(history_raw) != SPAN_SHA256:
        _fail("history_preimage_mismatch")
    if (len(current_raw) != SOURCE_BYTES - SPAN_BYTES + len(stub)
            or current_raw[START:START + len(stub)] != stub):
        _fail("snapshot_stub_mismatch")
    source_raw = current_raw[:START] + history_raw + current_raw[START + len(stub):]
    _validate_source(source_raw, SOURCE_REVISION)
    return source_raw
