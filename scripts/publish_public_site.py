from __future__ import annotations

import argparse
import html
import hashlib
import ipaddress
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlsplit

try:
    from .hub_layout import render_hub, render_card as render_hub_card, render_latest as render_hub_latest, HUB_URL as HUB_PUBLIC_URL
    from .document_archive_site import LIBRARY_ASSET_VERSION, publish_archive, render_learning_teaser, render_library_navigation, validate_archive
    from .site_brand import ICON_ASSET_VERSION, SITE_NAME, SITE_STYLES_VERSION, render_brand_link, normalize_brand_html
    from .reader_engagement_publish import enrich_site as enrich_reader_engagement, validate_public_artifact as validate_reader_artifact, refresh_registered_html_hashes, reviewed_legacy_image_pins, legacy_image_bytes
except ImportError:
    from hub_layout import render_hub, render_card as render_hub_card, render_latest as render_hub_latest, HUB_URL as HUB_PUBLIC_URL
    from document_archive_site import LIBRARY_ASSET_VERSION, publish_archive, render_learning_teaser, render_library_navigation, validate_archive
    from site_brand import ICON_ASSET_VERSION, SITE_NAME, SITE_STYLES_VERSION, render_brand_link, normalize_brand_html
    from reader_engagement_publish import enrich_site as enrich_reader_engagement, validate_public_artifact as validate_reader_artifact, refresh_registered_html_hashes, reviewed_legacy_image_pins, legacy_image_bytes


ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = ROOT / "site"
REVIEWS_DIR = SITE_DIR / "reviews"
ASSETS_DIR = SITE_DIR / "assets"
HUB_ASSET_SOURCE_DIR = Path(__file__).resolve().parent / "public_assets"
HUB_PREFERENCES_JS = (HUB_ASSET_SOURCE_DIR / "preferences.js").read_text(encoding="utf-8")
ICON_SOURCE_DIR = ROOT / ".automation" / "assets" / "ai-tech-review-icon" / "generated"
EDITORIAL_HARNESS_NAME = "AI Tech Review Editorial Harness"
EDITORIAL_HARNESS_VERSION = "2026.08"
EDITORIAL_METHODS_HREF = "methods/"
METHOD_VERSION_DISCLOSURE_LABELS = {
    "en": (
        "Editorial/checking method",
        "Applied supplements",
        "Atelier organization/operations",
        "Current manuscript",
    ),
    "ko": (
        "편집·검수 방법서 기본판",
        "이번에 적용한 보완",
        "공방 조직·운영 근거",
        "이번 원고 판본",
    ),
}
METHOD_VERSION_FIELD_NAMES = frozenset(
    label.casefold()
    for labels in METHOD_VERSION_DISCLOSURE_LABELS.values()
    for label in labels
)


@dataclass(frozen=True)
class PublicTranslation:
    language: str
    subdir: str
    label: str


@dataclass(frozen=True)
class PublicAgent:
    name: str
    role: str
    role_ko: str


@dataclass(frozen=True)
class PublicReview:
    folder: str
    title: str
    subtitle: str
    date: str
    updated: str
    category: str
    tags: tuple[str, ...]
    summary: str
    translations: tuple[PublicTranslation, ...] = ()
    responsible_editor: str = "김현중"
    responsible_editor_en: str = "Hyun-Jung Kim"
    ai_system: str = "AI-assisted workflow; exact system record not retained"
    ai_system_ko: str = "AI 보조 워크플로; 정확한 시스템 기록은 보존되지 않음"
    ai_model: str = "exact model identifier not retained"
    ai_model_ko: str = "정확한 모델 식별자는 보존되지 않음"
    agents: tuple[PublicAgent, ...] = ()
    agent_roles: tuple[str, ...] = ()
    agent_roles_ko: tuple[str, ...] = ()
    verification_scope: tuple[str, ...] = ()
    verification_scope_ko: tuple[str, ...] = ()
    primary_sources_checked: bool = False
    evidence_cutoff: str = ""
    human_review_level: str = "review level not separately retained"
    human_review_level_ko: str = "세부 검토 수준은 별도 기록되지 않음"
    disclosure_note_ko: str = ""
    disclosure_note_en: str = ""

    @property
    def dist_index(self) -> Path:
        return ROOT / self.folder / "dist" / "index.html"

    @property
    def public_dir(self) -> Path:
        return REVIEWS_DIR / self.folder

    @property
    def href(self) -> str:
        return f"reviews/{self.folder}/index.html"

    def translation_dist_index(self, translation: PublicTranslation) -> Path:
        return ROOT / self.folder / "dist" / translation.subdir / "index.html"

    def translation_public_dir(self, translation: PublicTranslation) -> Path:
        return self.public_dir / translation.subdir

    def translation_href(self, translation: PublicTranslation) -> str:
        return f"reviews/{self.folder}/{translation.subdir}/index.html"


try:
    from .review_registry import load_review_registry
except ImportError:
    from review_registry import load_review_registry

REVIEWS: tuple[PublicReview, ...] = load_review_registry(
    ROOT / "publication" / "reviews", PublicReview, PublicTranslation, PublicAgent,
)


LOCAL_REF_RE = re.compile(
    r"(?P<prefix>\b(?:src|href|poster)=['\"])(?P<url>[^'\"]+)(?P<suffix>['\"])",
    re.IGNORECASE,
)
SRCSET_REF_RE = re.compile(
    r"(?P<prefix>\bsrcset\s*=\s*)(?P<quote>['\"])(?P<urls>.*?)(?P=quote)",
    re.IGNORECASE | re.DOTALL,
)
LOCAL_HREF_RE = re.compile(r"\s+href=(?P<quote>['\"])(?P<url>[^'\"]+)(?P=quote)", re.IGNORECASE)
INTERNAL_PATH_RE = re.compile(
    r"(?:"
    r"file:///[A-Za-z]:[\\/][^<>'\"\s]+"
    r"|(?<![A-Za-z0-9])[A-Za-z]:[\\/][^<>'\"\s]+"
    r"|(?<![A-Za-z0-9._<:-])/(?:workspace|home|Users|tmp|var|etc|opt|srv|mnt|root|private)"
    r"(?![A-Za-z0-9._-])"
    r"(?:/[^<>'\"`\s)\]}]*)?"
    r")"
)
PUBLIC_REVIEW_FILE_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".svg",
    ".css",
    ".js",
    ".ico",
    ".pdf",
}
PUBLIC_TEXT_FILE_SUFFIXES = {".svg", ".css", ".js", ".md", ".txt", ".vtt", ".json", ".csv", ".py", ".html"}
# Publication approval is for this article and these final filenames only.
# Keep MP4/VTT/TXT out of the general extension allowlist.
NOETHER_VIDEO_FOLDER = "2026-10-17_noether-symmetry-conservation"
NOETHER_VIDEO_ASSETS = {
    language: {
        "video": f"noether-abstract-{language}.mp4",
        "poster": f"noether-abstract-poster-{language}.webp",
        "captions": f"noether-abstract-{language}.vtt",
        "transcript": f"noether-abstract-transcript-{language}.txt",
    }
    for language in ("ko", "en")
}
# Explicit, reader-linked data from the reviewed ATRL atelier article. Keep
# JSON/CSV out of the general extension allowlist; working manifests and audit
# records in other articles remain private.
ATRL_DATA_FOLDER = "2026-11-09_atrl-agentic-atelier"
ATRL_DATA_ASSETS = frozenset({
    "hub-publication-topics-v15.json",
    "hub-publication-topics-v15.csv",
})
PUBLIC_LOCAL_NOTE_RE = re.compile(
    r"\s*<section\b(?=[^>]*\bid=['\"]public-local-references['\"])[^>]*>.*?</section>\s*",
    re.IGNORECASE | re.DOTALL,
)
HTML_LIST_ITEM_RE = re.compile(r"<li\b[^>]*>.*?</li>", re.IGNORECASE | re.DOTALL)
HTML_ANCHOR_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.IGNORECASE | re.DOTALL)
PRIVATE_MESSAGE_METADATA_RE = re.compile(
    r"(?:"
    r"(?:\bGmail\b|\be-?mail\b|\bmail\b|메일|이메일)"
    r".{0,400}?"
    r"(?:\bsubject\b|\btimestamp\b|message-id|\bsent at\b|\breceived at\b|제목|시각|발신|수신)"
    r"|"
    r"(?:\bsubject\b|\btimestamp\b|message-id|\bsent at\b|\breceived at\b|제목|시각|발신|수신)"
    r".{0,400}?"
    r"(?:\bGmail\b|\be-?mail\b|\bmail\b|메일|이메일)"
    r")",
    re.IGNORECASE | re.DOTALL,
)
PRIVATE_URL_RE = re.compile(r"\b(?:https?|ssh|file)://[^\s<>\"']+", re.IGNORECASE)
PRIVATE_IP_NETWORKS = tuple(
    ipaddress.ip_network(network)
    for network in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "::1/128",
        "fc00::/7",
        "fe80::/10",
    )
)
KNOWN_CREDENTIAL_RE = re.compile(
    r"(?:"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    r"|\bgithub_pat_[A-Za-z0-9_]{30,}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}\b"
    r"|\bsk-proj-[A-Za-z0-9_-]{32,}\b"
    r"|\bsk-[A-Za-z0-9]{32,}\b"
    r"|\bxox[baprs]-[A-Za-z0-9-]{20,}\b"
    r"|\bAIza[0-9A-Za-z_-]{35}\b"
    r")"
)
AUTHORIZATION_CREDENTIAL_RE = re.compile(
    r"(?P<prefix>\bAuthorization\s*[:=]\s*(?:Bearer|Basic)\s+)[A-Za-z0-9._~+/=-]{16,}",
    re.IGNORECASE,
)
CREDENTIAL_ASSIGNMENT_RE = re.compile(
    r"(?P<prefix>['\"]?\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|token|"
    r"client[_-]?secret|secret[_-]?key|password|passwd|x-amz-signature|"
    r"x-goog-signature)['\"]?\s*[:=]\s*)"
    r"(?P<quote>['\"]?)(?P<value>[^\s,&'\"]{12,})(?P=quote)",
    re.IGNORECASE,
)
PRIVATE_KEY_BLOCK_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.DOTALL,
)
SMARTY_ENTITY = r"&(?:[rl]squo|[rl]dquo|#821[67]|#x201[89]);"
SMARTY_ENTITY_IN_MATH_RE = re.compile(
    rf"(?:"
    rf"\$\$(?:(?!\$\$).)*?{SMARTY_ENTITY}(?:(?!\$\$).)*?\$\$"
    rf"|(?<!\$)\$(?!\$)[^$\n]*?{SMARTY_ENTITY}[^$\n]*?\$(?!\$)"
    rf"|\\\((?:(?!\\\)).)*?{SMARTY_ENTITY}(?:(?!\\\)).)*?\\\)"
    rf"|\\\[(?:(?!\\\]).)*?{SMARTY_ENTITY}(?:(?!\\\]).)*?\\\]"
    rf")",
    re.IGNORECASE | re.DOTALL,
)
SCRIPT_STYLE_BLOCK_RE = re.compile(
    r"<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>",
    re.IGNORECASE | re.DOTALL,
)
CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV = "CLOUDFLARE_WEB_ANALYTICS_TOKEN"
PUBLIC_METRICS_ENDPOINT_ENV = "INFANT83_PUBLIC_METRICS_ENDPOINT"
LEGACY_PUBLIC_METRICS_ENDPOINT_ENV = "AI_TECH_REVIEW_PUBLIC_METRICS_ENDPOINT"
DEFAULT_PUBLIC_METRICS_ENDPOINT = ""
PUBLIC_BASE_PATH = "/AI_Tech_Review/"
PUBLIC_BASE_URL = HUB_PUBLIC_URL
LEGACY_PUBLIC_BASE_URL = "https://infant83.github.io/AI_Tech_Review/"
PUBLIC_BASE_ALIASES = (PUBLIC_BASE_URL, LEGACY_PUBLIC_BASE_URL)
PUBLIC_SITE_ID = "ai-tech-review"
CLOUDFLARE_WEB_ANALYTICS_RE = re.compile(
    r"\s*<!-- Cloudflare Web Analytics -->.*?<!-- End Cloudflare Web Analytics -->\s*",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_METRICS_HEAD_RE = re.compile(
    r"\s*<!-- AI Tech Review Public Metrics Styles -->.*?<!-- End AI Tech Review Public Metrics Styles -->\s*",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_METRICS_SCRIPT_RE = re.compile(
    r"\s*<!-- AI Tech Review Public Metrics -->.*?<!-- End AI Tech Review Public Metrics -->\s*",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_ICON_RE = re.compile(
    r"\s*<!-- AI Tech Review Icons -->.*?<!-- End AI Tech Review Icons -->\s*",
    re.IGNORECASE | re.DOTALL,
)
AUTHORING_DISCLOSURE_BLOCK_RE = re.compile(
    r"\s*<!-- AI Tech Review Authoring Disclosure -->.*?"
    r"<!-- End AI Tech Review Authoring Disclosure -->\s*",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_METRICS_CSS_LINK_RE = re.compile(
    r"\s*<link\b(?=[^>]*\bhref=['\"][^'\"]*assets/public-metrics\.css(?:\?[^'\"]*)?['\"])[^>]*>",
    re.IGNORECASE,
)
PUBLIC_METRICS_JS_RE = re.compile(
    r"\s*<script\b(?=[^>]*\bsrc=['\"][^'\"]*assets/public-metrics\.js(?:\?[^'\"]*)?['\"])[^>]*>\s*</script>",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_METRICS_CONFIG_RE = re.compile(
    r"\s*<script\b[^>]*>\s*window\.AI_TECH_REVIEW_METRICS\s*=.*?</script>",
    re.IGNORECASE | re.DOTALL,
)
PUBLIC_ICON_LINK_RE = re.compile(
    r"\s*<link\b(?=[^>]*\bhref=['\"](?:data:,|[^'\"]*(?:favicon\.ico|(?:federlicht-favicon|ai-tech-review-icon)\.svg|apple-touch-icon\.png)(?:\?[^'\"]*)?)['\"])[^>]*>",
    re.IGNORECASE,
)
CANONICAL_LINK_RE = re.compile(
    r"\s*<link\b(?=[^>]*\brel=['\"][^'\"]*\bcanonical\b[^'\"]*['\"])[^>]*>",
    re.IGNORECASE,
)
OG_TITLE_RE = re.compile(
    r"\s*<meta\b(?=[^>]*\bproperty=['\"]og:title['\"])[^>]*>",
    re.IGNORECASE,
)


class FirstImageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.first_image: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.first_image or tag.lower() != "img":
            return
        attr_map = {name.lower(): value for name, value in attrs}
        src = attr_map.get("src")
        if src:
            self.first_image = src


class VideoEmbedParser(HTMLParser):
    """Collect native-video attributes, independently of surrounding prose."""

    def __init__(self) -> None:
        super().__init__()
        self.videos: list[dict[str, object]] = []
        self.hrefs: list[str] = []
        self.current: dict[str, object] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        values = {name.lower(): value or "" for name, value in attrs}
        if tag == "video":
            if self.current is not None:
                raise ValueError("Nested video elements are not supported")
            self.current = {"attrs": values, "sources": [], "tracks": []}
            self.videos.append(self.current)
        elif self.current is not None and tag in {"source", "track"}:
            self.current["sources" if tag == "source" else "tracks"].append(values)
        if tag == "a" and values.get("href"):
            self.hrefs.append(values["href"])

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "video":
            self.current = None


class PageMetadataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.html_lang = ""
        self.canonical_urls: list[str] = []
        self.alternates: dict[str, str] = {}
        self.language_links: dict[str, str] = {}
        self.current_languages: set[str] = set()
        self.title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.og_title = ""
        self.has_hub_link = False
        self.has_authoring_disclosure = False
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self._capture = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name.lower(): value or "" for name, value in attrs}
        if tag.lower() == "html":
            self.html_lang = values.get("lang", "").strip().lower()
            return
        if tag.lower() in {"title", "h1"}:
            self._capture = tag.lower()
        if tag.lower() == "meta" and values.get("property", "").lower() == "og:title":
            self.og_title = values.get("content", "").strip()
        classes = {part for part in values.get("class", "").split() if part}
        if values.get("id"):
            self.ids.add(values["id"].strip())
        if "authoring-disclosure" in classes:
            self.has_authoring_disclosure = True
        if tag.lower() == "a" and values.get("href"):
            self.hrefs.append(values["href"].strip())
        if tag.lower() == "a" and values.get("href", "").rstrip("/") in {base.rstrip("/") for base in PUBLIC_BASE_ALIASES}:
            self.has_hub_link = True
        if values.get("aria-current", "").lower() == "page" and values.get("lang"):
            self.current_languages.add(values["lang"].strip().lower())
        if tag.lower() == "a" and values.get("hreflang") and values.get("href"):
            self.language_links[values["hreflang"].strip().lower()] = values["href"].strip()
        if tag.lower() != "link":
            return

        rel_values = {part.lower() for part in values.get("rel", "").split()}
        href = values.get("href", "").strip()
        if "canonical" in rel_values and href:
            self.canonical_urls.append(href)
        if "alternate" in rel_values and href and values.get("hreflang"):
            self.alternates[values["hreflang"].strip().lower()] = href

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == self._capture:
            self._capture = ""

    def handle_data(self, data: str) -> None:
        if self._capture == "title":
            self.title_parts.append(data)
        elif self._capture == "h1":
            self.h1_parts.append(data)

    @property
    def title_text(self) -> str:
        return " ".join(" ".join(self.title_parts).split())

    @property
    def h1_text(self) -> str:
        return " ".join(" ".join(self.h1_parts).split())


class DisclosureMetadataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.fields: dict[str, str] = {}
        self.field_links: dict[str, list[str]] = {}
        self._section_depth = 0
        self._capture = ""
        self._parts: list[str] = []
        self._current_term = ""
        self._current_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        values = {name.lower(): value or "" for name, value in attrs}
        if tag == "section":
            if self._section_depth:
                self._section_depth += 1
            elif "authoring-disclosure" in values.get("class", "").split():
                self._section_depth = 1
            return
        if not self._section_depth:
            return
        if tag in {"dt", "dd"}:
            self._capture = tag
            self._parts = []
            if tag == "dd":
                self._current_links = []
        elif tag == "a" and self._capture == "dd" and values.get("href"):
            self._current_links.append(values["href"].strip())

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self._section_depth and tag == self._capture:
            # Inline reference links split text nodes; do not add spaces before
            # their punctuation in explicit version records. Legacy fields keep
            # their established normalization and rendered bytes.
            separator = (
                "" if tag == "dd" and self._current_term.casefold() in METHOD_VERSION_FIELD_NAMES
                else " "
            )
            value = " ".join(separator.join(self._parts).split())
            if tag == "dt":
                self._current_term = value
            elif self._current_term:
                self.fields[self._current_term] = value
                self.field_links[self._current_term] = list(self._current_links)
            self._capture = ""
            self._parts = []
        if tag == "section" and self._section_depth:
            self._section_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._section_depth and self._capture:
            self._parts.append(data)


def is_external_or_anchor(url: str) -> bool:
    stripped = url.strip()
    if not stripped or stripped.startswith("#"):
        return True
    parts = urlsplit(stripped)
    return bool(parts.scheme or parts.netloc) or stripped.startswith(("data:", "mailto:", "tel:", "javascript:"))


def split_local_url(url: str) -> tuple[str, str, str]:
    parts = urlsplit(html.unescape(url))
    return unquote(parts.path), parts.query, parts.fragment


def rebuild_local_url(filename: str, query: str, fragment: str) -> str:
    rebuilt = filename
    if query:
        rebuilt += f"?{query}"
    if fragment:
        rebuilt += f"#{fragment}"
    return rebuilt


def srcset_candidates(value: str) -> list[tuple[str, str]]:
    """Parse URL/descriptor candidates without splitting commas inside a URL.

    URLs run until ASCII whitespace, as in HTML srcset tokenization; trailing
    commas terminate a descriptor-free candidate. Descriptors accepted here are
    a single positive width or pixel density. Invalid input fails publication
    instead of accidentally copying the entire attribute as a filename.
    """
    value = html.unescape(value)
    position, length = 0, len(value)
    candidates: list[tuple[str, str]] = []
    whitespace = " \t\n\r\f"
    while position < length:
        while position < length and value[position] in whitespace + ",":
            position += 1
        if position >= length:
            break
        start = position
        while position < length and value[position] not in whitespace:
            position += 1
        url = value[start:position]
        descriptor = ""
        if url.endswith(","):
            url = url.rstrip(",")
        else:
            start = position
            while position < length and value[position] != ",":
                position += 1
            descriptor = value[start:position].strip()
            if position < length:
                position += 1
        if not url or (descriptor and not re.fullmatch(
                r"(?:[1-9][0-9]*w|(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)x)", descriptor)):
            raise ValueError("Invalid srcset candidate or descriptor")
        if descriptor.endswith("x") and float(descriptor[:-1]) <= 0:
            raise ValueError("Invalid srcset pixel density")
        candidates.append((url, descriptor))
    if not candidates:
        raise ValueError("Empty srcset")
    return candidates


def approved_video_assets(review: PublicReview | None, language: str) -> dict[str, str]:
    if review is None or review.folder != NOETHER_VIDEO_FOLDER:
        return {}
    return NOETHER_VIDEO_ASSETS.get(language, {})


def approved_data_assets(review: PublicReview | None, language: str) -> frozenset[str]:
    if review is None or review.folder != ATRL_DATA_FOLDER or language not in {"ko", "en"}:
        return frozenset()
    return ATRL_DATA_ASSETS


def approved_support_names(review: PublicReview | None, language: str) -> set[str]:
    return set(approved_video_assets(review, language).values()) | set(approved_data_assets(review, language))


def unpublished_local_text_reference(fragment: str, approved_names: Iterable[str] = ()) -> bool:
    approved_names = set(approved_names)
    for match in LOCAL_HREF_RE.finditer(fragment):
        raw_url = match.group("url")
        if is_external_or_anchor(raw_url):
            continue
        local_path = split_local_url(raw_url)[0]
        if local_path in approved_names:
            continue
        suffix = Path(local_path).suffix.lower()
        if suffix in {".md", ".txt", ".json", ".csv", ".py"}:
            return True
        if suffix == ".html" and Path(local_path).name.lower() != "index.html":
            return True
    return False


def strip_private_public_material(
    html_text: str, language: str, approved_names: Iterable[str] = (),
) -> str:
    approved_names = set(approved_names)
    def strip_list_item(match: re.Match[str]) -> str:
        item = match.group(0)
        if PRIVATE_MESSAGE_METADATA_RE.search(item) or unpublished_local_text_reference(item, approved_names):
            return ""
        return item

    def strip_anchor(match: re.Match[str]) -> str:
        anchor = match.group(0)
        if not unpublished_local_text_reference(anchor, approved_names):
            return anchor
        label = "private working file omitted" if language.lower().startswith("en") else "비공개 작업 파일 생략"
        return f'<span class="private-source-omitted">{label}</span>'

    stripped = HTML_LIST_ITEM_RE.sub(strip_list_item, html_text)
    return HTML_ANCHOR_RE.sub(strip_anchor, stripped)


def inject_public_local_note(html_text: str, language: str) -> str:
    html_text = PUBLIC_LOCAL_NOTE_RE.sub("\n", html_text)
    metrics_enabled = bool(public_metrics_endpoint())
    if language.lower().startswith("en"):
        metrics_note = (
            "<p class=\"metrics-disclosure\">Public views and average reading time are recorded only "
            "as aggregate values by page path, without personal identifiers.</p>"
            if metrics_enabled
            else ""
        )
        public_note = (
            "\n<section id=\"public-local-references\" class=\"public-note\">"
            "<p>This public HTML includes the article, figures, and public external references. "
            "Private working notes and message metadata are not published.</p>"
            f"{metrics_note}"
            "</section>\n"
        )
    else:
        metrics_note = (
            "<p class=\"metrics-disclosure\">공개 조회수와 평균 읽은 시간은 개인 식별 정보 없이 "
            "페이지 경로 단위의 집계값으로만 기록합니다.</p>"
            if metrics_enabled
            else ""
        )
        public_note = (
            "\n<section id=\"public-local-references\" class=\"public-note\">"
            "<p>공개 HTML에는 본문, 그림과 공개 외부 참고 링크만 포함합니다. "
            "비공개 작업 메모와 메시지 메타데이터는 게시하지 않습니다.</p>"
            f"{metrics_note}"
            "</section>\n"
        )
    if "</body>" in html_text:
        return html_text.replace("</body>", public_note + "</body>")
    return html_text


def public_asset_names(
    values: Iterable[object], *, review: PublicReview | None = None, language: str = "ko",
) -> list[str]:
    approved_names = approved_support_names(review, language)
    return sorted(
        {
            str(value)
            for value in values
            if Path(str(value)).suffix.lower() in PUBLIC_REVIEW_FILE_SUFFIXES
            or str(value) in approved_names
        }
    )


def prune_public_support_files(
    public_dir: Path, *, review: PublicReview | None = None, language: str = "ko",
) -> None:
    approved_names = approved_support_names(review, language)
    if not public_dir.exists():
        return
    for support_path in public_dir.iterdir():
        if not support_path.is_file() or support_path.name == "index.html":
            continue
        if support_path.suffix.lower() not in PUBLIC_REVIEW_FILE_SUFFIXES and support_path.name not in approved_names:
            support_path.unlink()


def credential_value_looks_secret(value: str) -> bool:
    lowered = value.lower()
    placeholders = (
        "example",
        "sample",
        "dummy",
        "your_",
        "your-",
        "replace",
        "redact",
        "changeme",
        "placeholder",
    )
    if any(marker in lowered for marker in placeholders) or value.startswith(("${", "{{", "<", "[")):
        return False
    if len(value) < 20:
        return False
    character_classes = sum(
        (
            any(character.islower() for character in value),
            any(character.isupper() for character in value),
            any(character.isdigit() for character in value),
            any(not character.isalnum() for character in value),
        )
    )
    return character_classes >= 2


def private_url(value: str) -> bool:
    candidate = html.unescape(value).rstrip(".,;!?")
    try:
        parts = urlsplit(candidate)
    except ValueError:
        return False
    if parts.scheme.lower() == "file" or parts.password is not None:
        return True
    hostname = (parts.hostname or "").lower().rstrip(".")
    if not hostname:
        return False
    if hostname == "localhost" or hostname.endswith((".localhost", ".internal", ".local", ".lan")):
        return True
    if hostname == "intranet" or hostname.startswith("intranet."):
        return True
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return any(address in network for network in PRIVATE_IP_NETWORKS)


def sanitize_public_text(text: str) -> str:
    def redact_assignment(match: re.Match[str]) -> str:
        value = match.group("value")
        if not credential_value_looks_secret(value):
            return match.group(0)
        quote = match.group("quote")
        return f'{match.group("prefix")}{quote}[credential removed]{quote}'

    def redact_private_link(match: re.Match[str]) -> str:
        return "[private link removed]" if private_url(match.group(0)) else match.group(0)

    sanitized = PRIVATE_KEY_BLOCK_RE.sub("[private key removed]", text)
    sanitized = AUTHORIZATION_CREDENTIAL_RE.sub(r"\g<prefix>[credential removed]", sanitized)
    sanitized = KNOWN_CREDENTIAL_RE.sub("[credential removed]", sanitized)
    sanitized = CREDENTIAL_ASSIGNMENT_RE.sub(redact_assignment, sanitized)
    sanitized = PRIVATE_URL_RE.sub(redact_private_link, sanitized)
    return INTERNAL_PATH_RE.sub("[local path removed]", sanitized)


_PUBLIC_TEXT_RISK_CACHE: dict[bytes, tuple[str, ...]] = {}


def public_text_risks(text: str) -> list[str]:
    # A candidate is validated at several layers. Reuse only exact text scans
    # inside this process; file reads, artifact hashes and deployment-secret
    # checks still run each time. Retain digests/findings, never source text.
    fingerprint = hashlib.sha256(text.encode("utf-8")).digest()
    if fingerprint in _PUBLIC_TEXT_RISK_CACHE:
        return list(_PUBLIC_TEXT_RISK_CACHE[fingerprint])
    risks: list[str] = []
    if INTERNAL_PATH_RE.search(text):
        risks.append("internal path")
    if PRIVATE_MESSAGE_METADATA_RE.search(text):
        risks.append("private message metadata")
    if PRIVATE_KEY_BLOCK_RE.search(text) or AUTHORIZATION_CREDENTIAL_RE.search(text):
        risks.append("credential-like secret")
    if KNOWN_CREDENTIAL_RE.search(text):
        risks.append("credential-like secret")
    if any(
        credential_value_looks_secret(match.group("value"))
        for match in CREDENTIAL_ASSIGNMENT_RE.finditer(text)
    ):
        risks.append("credential-like secret")
    if any(private_url(match.group(0)) for match in PRIVATE_URL_RE.finditer(text)):
        risks.append("private link")
    visible_math_text = SCRIPT_STYLE_BLOCK_RE.sub("", text)
    if SMARTY_ENTITY_IN_MATH_RE.search(visible_math_text):
        risks.append("smart-quote entity inside math")
    if re.search(r"W(?:&rsquo;|')?\s*<em\b", text, flags=re.IGNORECASE):
        risks.append("markdown emphasis inside math")
    result = list(dict.fromkeys(risks))
    if len(_PUBLIC_TEXT_RISK_CACHE) >= 4096:
        _PUBLIC_TEXT_RISK_CACHE.clear()
    _PUBLIC_TEXT_RISK_CACHE[fingerprint] = tuple(result)
    return result


def validate_video_text(source_path: Path) -> None:
    """Fail on private text instead of silently changing a timed/public master."""
    if source_path.stat().st_size > 512 * 1024:
        raise ValueError(f"Video text exceeds the reviewed size limit: {source_path.name}")
    try:
        text = source_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Video text is not UTF-8: {source_path.name}") from error
    risks = public_text_risks(html.unescape(text))
    if risks:
        raise ValueError(f"Unsafe video text in {source_path.name}: {', '.join(risks)}")
    if not text.strip():
        raise ValueError(f"Empty video text: {source_path.name}")
    if source_path.suffix.lower() != ".vtt":
        return
    if not re.match(r"\A\ufeff?WEBVTT(?:[ \t][^\r\n]*)?\r?\n", text):
        raise ValueError(f"Missing WEBVTT header: {source_path.name}")
    timestamp = r"(?:\d{2,}:)?\d{2}:\d{2}\.\d{3}"
    cues = re.findall(rf"^({timestamp})[ \t]+-->[ \t]+({timestamp})(?:[ \t].*)?$", text, re.MULTILINE)
    if not cues or len(cues) != text.count("-->"):
        raise ValueError(f"Invalid video caption timing: {source_path.name}")
    last_end = 0.0
    for start, end in cues:
        def seconds(value: str) -> float:
            parts = value.split(":")
            hours, minutes, secs = (["0"] + parts) if len(parts) == 2 else parts
            if int(minutes) >= 60 or float(secs) >= 60:
                raise ValueError(f"Invalid video caption timestamp: {source_path.name}")
            return int(hours) * 3600 + int(minutes) * 60 + float(secs)
        left, right = seconds(start), seconds(end)
        if left < last_end - .001 or right <= left:
            raise ValueError(f"Unordered video captions: {source_path.name}")
        last_end = right


def mp4_boxes(data: bytes, start: int = 0, end: int | None = None):
    """Read ISO-BMFF box boundaries; media decoding is a separate render QA."""
    end = len(data) if end is None else end
    while start < end:
        if start + 8 > end:
            raise ValueError("Truncated MP4 box header")
        size = int.from_bytes(data[start:start + 4], "big")
        kind = data[start + 4:start + 8]
        header = 8
        if size == 1:
            if start + 16 > end:
                raise ValueError("Truncated extended MP4 box")
            size, header = int.from_bytes(data[start + 8:start + 16], "big"), 16
        elif size == 0:
            size = end - start
        if size < header or start + size > end:
            raise ValueError("Invalid MP4 box size")
        yield kind, start + header, start + size
        start += size


def validate_video_binary(source_path: Path) -> None:
    """Check final-container metadata without depending on a local ffprobe."""
    data = source_path.read_bytes()
    if source_path.suffix.lower() == ".webp":
        if data[:4] != b"RIFF" or data[8:12] != b"WEBP" or int.from_bytes(data[4:8], "little") + 8 != len(data):
            raise ValueError(f"Invalid WebP poster: {source_path.name}")
        offset, image_chunks = 12, 0
        while offset < len(data):
            if offset + 8 > len(data):
                raise ValueError("Truncated WebP poster chunk")
            kind = data[offset:offset + 4]
            size = int.from_bytes(data[offset + 4:offset + 8], "little")
            end = offset + 8 + size
            if end > len(data) or kind not in {b"VP8 ", b"VP8L", b"VP8X", b"ALPH"}:
                raise ValueError(f"Unapproved WebP metadata/chunk in {source_path.name}")
            if kind == b"VP8X" and (size != 10 or data[offset + 8] & 0x2e):
                raise ValueError(f"Poster contains metadata or animation flags: {source_path.name}")
            image_chunks += kind in {b"VP8 ", b"VP8L"}
            offset = end + size % 2
        if offset != len(data) or image_chunks != 1:
            raise ValueError(f"Invalid static WebP poster: {source_path.name}")
        return
    if source_path.suffix.lower() != ".mp4":
        raise ValueError(f"Unapproved video binary: {source_path.name}")
    top = list(mp4_boxes(data))
    kinds = [kind for kind, _, _ in top]
    if any(k not in {b"ftyp", b"moov", b"mdat", b"free"} for k in kinds) or any(kinds.count(k) != 1 for k in (b"ftyp", b"moov", b"mdat")):
        raise ValueError(f"Unexpected MP4 container layout: {source_path.name}")
    if kinds[0] != b"ftyp" or kinds.index(b"moov") > kinds.index(b"mdat"):
        raise ValueError(f"MP4 must use fast start: {source_path.name}")

    def check_handler(start: int, end: int) -> None:
        name = data[start + 24:end].decode("utf-8", errors="replace").rstrip("\0")
        if public_text_risks(name) or name not in {"", "VideoHandler", "SoundHandler", "MetadataHandler"}:
            raise ValueError(f"Unsafe MP4 track metadata: {source_path.name}")

    def walk(start: int, end: int) -> None:
        for kind, left, right in mp4_boxes(data, start, end):
            if kind in {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts", b"dinf"}:
                walk(left, right)
            elif kind == b"udta":
                for child, a, b in mp4_boxes(data, left, right):
                    if child != b"meta":
                        raise ValueError(f"Unapproved MP4 user metadata: {source_path.name}")
                    for field, c, d in mp4_boxes(data, a + 4, b):
                        if field == b"hdlr":
                            check_handler(c, d)
                        elif field == b"ilst":
                            for item, e, f in mp4_boxes(data, c, d):
                                if item != b"\xa9too":
                                    raise ValueError(f"Unapproved MP4 metadata field: {source_path.name}")
                                for value, g, h in mp4_boxes(data, e, f):
                                    encoder = data[g + 8:h].decode("utf-8", errors="replace").rstrip("\0")
                                    if value != b"data" or not re.fullmatch(r"Lav[fc][0-9.]+(?: libx264)?", encoder):
                                        raise ValueError(f"Unapproved MP4 encoder metadata: {source_path.name}")
                        else:
                            raise ValueError(f"Unapproved MP4 metadata field: {source_path.name}")
            elif kind == b"hdlr":
                check_handler(left, right)
            elif kind == b"dref":
                references = list(mp4_boxes(data, left + 8, right))
                if len(references) != 1 or int.from_bytes(data[left + 4:left + 8], "big") != 1 or any(
                    entry != b"url " or data[a:b] != b"\0\0\0\1" for entry, a, b in references
                ):
                    raise ValueError(f"MP4 must not contain external data references: {source_path.name}")
            elif kind in {b"meta", b"uuid", b"name"} or kind.startswith(b"\xa9"):
                raise ValueError(f"Unapproved MP4 metadata: {source_path.name}")
    for kind, start, end in top:
        if kind == b"moov":
            walk(start, end)
        elif kind == b"free" and any(data[start:end]):
            raise ValueError(f"Nonempty MP4 padding metadata: {source_path.name}")


def validate_video_embed(
    text: str, directory: Path, review: PublicReview | None, language: str,
) -> set[str]:
    parser = VideoEmbedParser()
    parser.feed(text)
    if not parser.videos:
        return set()
    names = approved_video_assets(review, language)
    if not names or len(parser.videos) != 1:
        raise ValueError("Native video is approved only for the registered Noether abstract")
    record = parser.videos[0]
    attrs = record["attrs"]
    if not {"controls", "playsinline"} <= attrs.keys() or {"autoplay", "loop"} & attrs.keys() or attrs.get("preload") not in {"none", "metadata"}:
        raise ValueError("Video must have reader controls, inline playback and restrained preloading")

    def require_url(value: str, expected: str) -> None:
        if is_external_or_anchor(value) or split_local_url(value)[0] != expected:
            raise ValueError(f"Video reference must use the approved flat filename: {expected}")
    require_url(attrs.get("poster", ""), names["poster"])
    sources = ([attrs["src"]] if attrs.get("src") else []) + [s.get("src", "") for s in record["sources"]]
    if len(sources) != 1:
        raise ValueError("Video must have exactly one approved MP4 source")
    require_url(sources[0], names["video"])
    tracks = record["tracks"]
    if len(tracks) != 1 or tracks[0].get("kind") not in {"captions", "subtitles"} or tracks[0].get("srclang") != language:
        raise ValueError("Video must use its own language's caption timeline")
    require_url(tracks[0].get("src", ""), names["captions"])
    if not any(not is_external_or_anchor(url) and split_local_url(url)[0] == names["transcript"] for url in parser.hrefs):
        raise ValueError("Video requires its approved visual transcript link")
    directory_root = directory.resolve()
    for role, filename in names.items():
        source = directory / filename
        if source.is_symlink() or not source.is_file() or source.resolve().parent != directory_root:
            raise ValueError(f"Missing or nonlocal approved video asset: {filename}")
        if role in {"captions", "transcript"}:
            validate_video_text(source)
        else:
            validate_video_binary(source)
    return set(names.values())


def validate_public_data(source_path: Path) -> None:
    """Preserve reviewed data bytes; reject unsafe content rather than redact it."""
    if source_path.is_symlink() or not source_path.is_file():
        raise ValueError(f"Public data must be a regular file: {source_path.name}")
    try:
        text = source_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Public data is not UTF-8: {source_path.name}") from error
    risks = public_text_risks(html.unescape(text))
    if risks:
        raise ValueError(f"Unsafe public data in {source_path.name}: {', '.join(risks)}")


def copy_public_file(source_path: Path, dest_path: Path) -> None:
    if source_path.name in ATRL_DATA_ASSETS:
        validate_public_data(source_path)
        shutil.copy2(source_path, dest_path)
        return
    if source_path.suffix.lower() == ".vtt" or source_path.name in {
        names["transcript"] for names in NOETHER_VIDEO_ASSETS.values()
    }:
        validate_video_text(source_path)
        shutil.copy2(source_path, dest_path)
        return
    if source_path.suffix.lower() not in PUBLIC_TEXT_FILE_SUFFIXES:
        shutil.copy2(source_path, dest_path)
        return
    try:
        source_text = source_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Public text support file is not UTF-8: {source_path}") from error
    dest_path.write_text(sanitize_public_text(source_text), encoding="utf-8")
    shutil.copystat(source_path, dest_path)


def cloudflare_web_analytics_snippet(indent: int = 4) -> str:
    token = os.environ.get(CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV, "").strip()
    if not token:
        return ""

    beacon_config = json.dumps({"token": token}, separators=(",", ":"))
    beacon_config = (
        beacon_config.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("'", "&#39;")
    )
    pad = " " * indent
    return (
        f"\n{pad}<!-- Cloudflare Web Analytics -->"
        f"\n{pad}<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
        f"data-cf-beacon='{beacon_config}'></script>"
        f"\n{pad}<!-- End Cloudflare Web Analytics -->"
    )


def public_metrics_endpoint() -> str:
    endpoint = (
        os.environ.get(PUBLIC_METRICS_ENDPOINT_ENV)
        or os.environ.get(LEGACY_PUBLIC_METRICS_ENDPOINT_ENV)
        or DEFAULT_PUBLIC_METRICS_ENDPOINT
    )
    return validate_public_metrics_endpoint(endpoint)


def validate_public_metrics_endpoint(endpoint: str) -> str:
    endpoint = endpoint.strip().rstrip("/")
    if not endpoint:
        return ""
    parts = urlsplit(endpoint)
    if (
        parts.scheme.lower() not in {"http", "https"}
        or not parts.netloc
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
    ):
        raise ValueError(
            f"{PUBLIC_METRICS_ENDPOINT_ENV} must be an http(s) URL without credentials"
        )
    return endpoint


def published_variant_metrics_config(existing_html: str | None) -> dict[str, str] | None:
    """Read only the known public settings, never an old executable script."""
    if not existing_html:
        return None
    scripts = PUBLIC_METRICS_CONFIG_RE.findall(existing_html)
    if not scripts:
        return None
    if len(scripts) != 1:
        raise ValueError("Ambiguous published metrics settings")
    matches = re.findall(r'window\.AI_TECH_REVIEW_METRICS\s*=\s*(\{[^<]*?\})\s*;', scripts[0])
    if len(matches) != 1:
        raise ValueError("Ambiguous or malformed published metrics settings")
    config = json.loads(matches[0])
    if (not isinstance(config, dict) or set(config) != {"endpoint", "basePath", "siteId"}
            or not all(isinstance(value, str) for value in config.values())
            or config["basePath"] != PUBLIC_BASE_PATH or config["siteId"] != PUBLIC_SITE_ID):
        raise ValueError("Unsupported published metrics settings")
    endpoint = validate_public_metrics_endpoint(config["endpoint"])
    if not endpoint or private_url(endpoint) or urlsplit(endpoint).query or urlsplit(endpoint).fragment:
        raise ValueError("Published metrics endpoint must be a public base URL")
    return {**config, "endpoint": endpoint}


def restore_published_analytics() -> None:
    """Retain published, public analytics settings on a newly configured host."""
    index = SITE_DIR / "index.html"
    if not index.exists():
        return
    existing = index.read_text(encoding="utf-8")
    if not (os.environ.get(PUBLIC_METRICS_ENDPOINT_ENV) or os.environ.get(LEGACY_PUBLIC_METRICS_ENDPOINT_ENV)):
        match = re.search(r'window\.AI_TECH_REVIEW_METRICS\s*=\s*(\{[^<]*?\})\s*;', existing)
        if match:
            endpoint = json.loads(match.group(1)).get("endpoint", "")
            if endpoint:
                os.environ[PUBLIC_METRICS_ENDPOINT_ENV] = endpoint
                public_metrics_endpoint()  # Validate before rendering any output.
    if not os.environ.get(CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV):
        match = re.search(r"data-cf-beacon=['\"]([^'\"]+)['\"]", existing)
        if match:
            token = json.loads(html.unescape(match.group(1))).get("token", "")
            if token:
                os.environ[CLOUDFLARE_WEB_ANALYTICS_TOKEN_ENV] = token


def public_icon_links(asset_prefix: str = "", indent: int = 4) -> str:
    pad = " " * indent
    version = f"?v={ICON_ASSET_VERSION}"
    prefix = html.escape(asset_prefix, quote=True)
    return (
        f"\n{pad}<!-- AI Tech Review Icons -->"
        f"\n{pad}<link rel=\"icon\" href=\"{prefix}favicon.ico{version}\" sizes=\"any\">"
        f"\n{pad}<link rel=\"icon\" href=\"{prefix}assets/ai-tech-review-icon.svg{version}\" type=\"image/svg+xml\">"
        f"\n{pad}<link rel=\"apple-touch-icon\" href=\"{prefix}assets/apple-touch-icon.png{version}\">"
        f"\n{pad}<!-- End AI Tech Review Icons -->"
    )


def public_metrics_head(asset_prefix: str = "", indent: int = 4) -> str:
    pad = " " * indent
    href = f"{asset_prefix}assets/public-metrics.css"
    return (
        f"\n{pad}<!-- AI Tech Review Public Metrics Styles -->"
        f"\n{pad}<link rel=\"stylesheet\" href=\"{html.escape(href, quote=True)}\">"
        f"\n{pad}<!-- End AI Tech Review Public Metrics Styles -->"
    )


def public_metrics_scripts(asset_prefix: str = "", indent: int = 4, *,
                           fallback_config: dict[str, str] | None = None) -> str:
    endpoint = public_metrics_endpoint()
    settings = ({"endpoint": endpoint, "basePath": PUBLIC_BASE_PATH, "siteId": PUBLIC_SITE_ID}
                if endpoint else fallback_config)
    if not settings:
        return ""
    config = json.dumps(
        settings,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    config = config.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    script_src = f"{asset_prefix}assets/public-metrics.js"
    pad = " " * indent
    return (
        f"\n{pad}<!-- AI Tech Review Public Metrics -->"
        f"\n{pad}<script>window.AI_TECH_REVIEW_METRICS={config};</script>"
        f"\n{pad}<script defer src=\"{html.escape(script_src, quote=True)}\"></script>"
        f"\n{pad}<!-- End AI Tech Review Public Metrics -->"
    )


def inject_public_metrics(html_text: str, asset_prefix: str = "", *,
                          published_html: str | None = None) -> str:
    fallback = (published_variant_metrics_config(published_html)
                if not public_metrics_endpoint() else None)
    html_text = PUBLIC_METRICS_HEAD_RE.sub("", html_text)
    html_text = PUBLIC_METRICS_SCRIPT_RE.sub("", html_text)
    html_text = PUBLIC_METRICS_CSS_LINK_RE.sub("", html_text)
    html_text = PUBLIC_METRICS_CONFIG_RE.sub("", html_text)
    html_text = PUBLIC_METRICS_JS_RE.sub("", html_text)
    head = public_metrics_head(asset_prefix)
    scripts = public_metrics_scripts(asset_prefix, fallback_config=fallback)
    if head and "</head>" in html_text:
        html_text = re.sub(r"[ \t\r\n]*</head>", head + "\n  </head>", html_text, count=1)
    if scripts and "</body>" in html_text:
        html_text = re.sub(r"[ \t\r\n]*</body>", scripts + "\n  </body>", html_text, count=1)
    return html_text


def inject_public_icons(html_text: str, asset_prefix: str = "") -> str:
    html_text = PUBLIC_ICON_RE.sub("", html_text)
    html_text = PUBLIC_ICON_LINK_RE.sub("", html_text)
    icons = public_icon_links(asset_prefix)
    if icons and "</head>" in html_text:
        return re.sub(r"[ \t\r\n]*</head>", icons + "\n  </head>", html_text, count=1)
    return html_text


def inject_cloudflare_web_analytics(html_text: str) -> str:
    snippet = cloudflare_web_analytics_snippet()
    if not snippet:
        return html_text
    html_text = CLOUDFLARE_WEB_ANALYTICS_RE.sub("\n", html_text)
    if "</body>" not in html_text:
        return html_text + snippet + "\n"
    return re.sub(r"\n[ \t]*</body>", snippet + "\n  </body>", html_text, count=1)


def metric_path_for_href(href: str) -> str:
    path = f"{PUBLIC_BASE_PATH.rstrip('/')}/{href}".replace("\\", "/")
    return re.sub(r"/index\.html$", "/", path)


def public_url_for_href(href: str) -> str:
    relative = re.sub(r"/index\.html$", "/", href.replace("\\", "/"))
    return f"{PUBLIC_BASE_URL}{relative}"


def public_url_aliases(url: str) -> set[str]:
    """Accept only the same path on our legacy and current public domains."""
    aliases = {url}
    for source, target in ((LEGACY_PUBLIC_BASE_URL, PUBLIC_BASE_URL), (PUBLIC_BASE_URL, LEGACY_PUBLIC_BASE_URL)):
        if url.startswith(source):
            aliases.add(target + url[len(source):])
    return aliases


def asset_prefix_for_public_dir(public_dir: Path) -> str:
    relative = os.path.relpath(SITE_DIR, public_dir).replace("\\", "/")
    return "" if relative == "." else f"{relative.rstrip('/')}/"


def normalize_review_metadata(
    html_text: str,
    review: PublicReview,
    language: str,
    public_dir: Path,
) -> str:
    relative_dir = public_dir.resolve().relative_to(SITE_DIR.resolve())
    href = (relative_dir / "index.html").as_posix()
    canonical_url = public_url_for_href(href)
    metadata = PageMetadataParser()
    metadata.feed(html_text)
    display_title = review.title
    if language.lower().startswith("en"):
        display_title = metadata.h1_text or metadata.title_text or review.title

    normalized = CANONICAL_LINK_RE.sub("\n", html_text)
    normalized = OG_TITLE_RE.sub("\n", normalized)
    tags = (
        f'\n    <link rel="canonical" href="{html.escape(canonical_url, quote=True)}">'
        f'\n    <meta property="og:title" content="{html.escape(display_title, quote=True)}">'
    )
    if re.search(r"</head>", normalized, flags=re.IGNORECASE):
        return re.sub(
            r"[ \t\r\n]*</head>",
            tags + "\n  </head>",
            normalized,
            count=1,
            flags=re.IGNORECASE,
        )
    return normalized


def unique_dest_name(source_path: Path, used_names: set[str]) -> str:
    candidate = source_path.name
    if candidate not in used_names:
        used_names.add(candidate)
        return candidate
    index = 2
    while True:
        candidate = f"{source_path.stem}_{index}{source_path.suffix}"
        if candidate not in used_names:
            used_names.add(candidate)
            return candidate
        index += 1


def remove_tree(path: Path) -> None:
    if not path.exists():
        return
    for item in path.rglob("*"):
        try:
            mode = stat.S_IWRITE | stat.S_IREAD
            if item.is_dir():
                mode |= stat.S_IEXEC
            item.chmod(mode)
        except OSError:
            pass
    path.chmod(stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    shutil.rmtree(path)


def default_verification_scope(review: PublicReview, language: str) -> tuple[str, ...]:
    is_english = language.lower().startswith("en")
    if review.primary_sources_checked:
        if is_english:
            return (
                "primary and official sources listed in the article",
                "public links and final HTML",
            )
        return ("본문에 기재된 원문·공식 자료", "공개 링크와 최종 HTML")
    if is_english:
        return (
            "original source-verification record not retained",
            "current public links and final HTML checked",
        )
    return ("원 작성 세션의 출처 검증 기록 미보존", "현재 공개 링크와 최종 HTML 확인")


def authoring_disclosure_note(review: PublicReview, language: str) -> str:
    if language.lower().startswith("en"):
        return review.disclosure_note_en or (
            "Missing model, agent, or original verification details are marked as not retained "
            "and are not reconstructed by inference."
        )
    return review.disclosure_note_ko or (
        "보존되지 않은 모델·에이전트·원 작성 세션 검증 정보는 미보존으로 표시하며 "
        "추정해 재구성하지 않습니다."
    )


def provenance_value_is_default(value: object) -> bool:
    if isinstance(value, (list, tuple)):
        return not value or all(provenance_value_is_default(item) for item in value)
    text = str(value or "").strip().casefold()
    return not text or any(
        marker in text
        for marker in (
            "not retained",
            "record not retained",
            "미보존",
            "보존되지 않음",
        )
    )


def historical_disclosure_value(
    fields: dict[str, str] | None,
    labels: tuple[str, ...],
) -> str:
    if not fields:
        return ""
    normalized_labels = {label.casefold() for label in labels}
    for label, value in fields.items():
        if label.casefold() in normalized_labels:
            return value.strip()
    return ""


def explicit_method_version_fields(
    fields: dict[str, str] | None,
    language: str,
) -> tuple[tuple[str, str], ...]:
    """Use an explicitly recorded edition set without inventing missing dates."""
    labels = METHOD_VERSION_DISCLOSURE_LABELS[
        "en" if language.lower().startswith("en") else "ko"
    ]
    recorded = tuple(
        (label, historical_disclosure_value(fields, (label,))) for label in labels
    )
    return recorded if all(value for _, value in recorded) else ()


def render_method_version_rows(
    language: str,
    methods_href: str,
    historical_fields: dict[str, str] | None = None,
    historical_links: dict[str, list[str]] | None = None,
) -> str:
    is_english = language.lower().startswith("en")
    methods_url = html.escape(methods_href, quote=True)
    recorded = explicit_method_version_fields(historical_fields, language)
    if not recorded:
        label = "Editorial harness" if is_english else "편집 하네스"
        link_label = "public method" if is_english else "공개 방법서"
        return (
            f'          <div><dt>{label}</dt><dd>{html.escape(EDITORIAL_HARNESS_NAME)} '
            f'v{html.escape(EDITORIAL_HARNESS_VERSION)} · '
            f'<a href="{methods_url}">{link_label}</a></dd></div>'
        )

    rows = []
    for index, (label, value) in enumerate(recorded):
        observed_links = {
            href
            for field, links in (historical_links or {}).items()
            if field.casefold() == label.casefold()
            for href in links
        }
        if index == 0:
            link_label = "public method" if is_english else "공개 방법서"
            generated_suffix = " · " + link_label
            public_method_urls = {
                f"{base}{EDITORIAL_METHODS_HREF}".rstrip("/")
                for base in PUBLIC_BASE_ALIASES
            }
            has_recorded_method_link = any(
                href.rstrip("/") in public_method_urls
                or (
                    href == methods_href
                    and re.fullmatch(r"(?:\.\./)*methods(?:/index\.html|/)?", href)
                )
                for href in observed_links
            )
            # A refreshed public page already contains our generated method
            # suffix. Normalize exactly that suffix only when a valid method
            # link was actually recorded, then add one current link below.
            if has_recorded_method_link and value.endswith(generated_suffix):
                value = value[:-len(generated_suffix)]
        safe_value = html.escape(value)
        # Preserve only references actually linked in this source field. Other
        # HTML and link targets are never copied from the removed disclosure.
        source_links = {
            href for href in observed_links if re.fullmatch(r"#ref-[1-9][0-9]*", href)
        }

        def link_recorded_reference(match: re.Match[str]) -> str:
            target = "#ref-" + match.group(1)
            if target not in source_links:
                return match.group(0)
            return f'<a href="{target}">{match.group(0)}</a>'

        safe_value = re.sub(r"\[([1-9][0-9]*)\]", link_recorded_reference, safe_value)
        if index == 0:
            link_label = "public method" if is_english else "공개 방법서"
            safe_value += f' · <a href="{methods_url}">{link_label}</a>'
        rows.append(f'          <div><dt>{label}</dt><dd>{safe_value}</dd></div>')
    return "\n".join(rows)


def render_authoring_disclosure(
    review: PublicReview,
    language: str,
    methods_href: str,
    historical_fields: dict[str, str] | None = None,
    historical_links: dict[str, list[str]] | None = None,
) -> tuple[str, str]:
    is_english = language.lower().startswith("en")
    editor = review.responsible_editor_en if is_english else review.responsible_editor
    cutoff = review.evidence_cutoff or review.updated
    if is_english:
        roles = (
            tuple(f"{agent.name} — {agent.role}" for agent in review.agents)
            or review.agent_roles
            or ("individual agent-role roster not retained",)
        )
        scope = review.verification_scope or default_verification_scope(review, language)
        human_review_level = review.human_review_level
    else:
        roles = (
            tuple(f"{agent.name} — {agent.role_ko}" for agent in review.agents)
            or review.agent_roles_ko
            or ("원 작성 세션의 개별 에이전트 역할 기록 미보존",)
        )
        scope = review.verification_scope_ko or default_verification_scope(review, language)
        human_review_level = review.human_review_level_ko
    role_text = "; ".join(roles)
    system_text = (
        f"{review.ai_system}; {review.ai_model}"
        if is_english
        else f"{review.ai_system_ko}; {review.ai_model_ko}"
    )
    historical_system = historical_disclosure_value(
        historical_fields,
        ("AI system", "AI 시스템"),
    )
    configured_system = review.ai_system if is_english else review.ai_system_ko
    configured_model = review.ai_model if is_english else review.ai_model_ko
    if (
        historical_system
        and provenance_value_is_default(configured_system)
        and provenance_value_is_default(configured_model)
    ):
        system_text = historical_system
    historical_roles = historical_disclosure_value(
        historical_fields,
        ("Verifiable agent roles", "확인 가능한 에이전트 역할"),
    )
    configured_roles = roles if review.agents else (
        review.agent_roles if is_english else review.agent_roles_ko
    )
    if historical_roles and provenance_value_is_default(configured_roles):
        role_text = historical_roles
    scope_text = "; ".join(scope)
    note = authoring_disclosure_note(review, language)
    source_check_label = (
        "primary sources checked"
        if review.primary_sources_checked
        else "original verification record not retained"
    )
    source_check_label_ko = (
        "원문 우선 검증"
        if review.primary_sources_checked
        else "원 작성 세션 검증 기록 미보존"
    )
    methods_url = html.escape(methods_href, quote=True)
    method_rows = render_method_version_rows(
        language, methods_href, historical_fields, historical_links,
    )

    if is_english:
        strip = (
            '<p class="byline-disclosure">'
            f'{html.escape(editor)} · AI-assisted · {source_check_label} · '
            f'evidence cutoff {html.escape(cutoff)} · '
            f'<a href="{methods_url}">Methods &amp; agent disclosure</a></p>'
        )
        details = f"""
      <!-- AI Tech Review Authoring Disclosure -->
      <section class="authoring-disclosure" id="authoring-disclosure" aria-labelledby="authoring-disclosure-heading">
        <p class="disclosure-kicker">Authorship, AI assistance &amp; verification</p>
        <h2 id="authoring-disclosure-heading">How this review was made</h2>
        <dl>
          <div><dt>Responsible editor</dt><dd>{html.escape(editor)}</dd></div>
          <div><dt>AI system</dt><dd>{html.escape(system_text)}</dd></div>
          <div><dt>Verifiable agent roles</dt><dd>{html.escape(role_text)}</dd></div>
{method_rows}
          <div><dt>Verification scope</dt><dd>{html.escape(scope_text)}</dd></div>
          <div><dt>Human review record</dt><dd>{html.escape(human_review_level)}</dd></div>
          <div><dt>Evidence cutoff</dt><dd>{html.escape(cutoff)}</dd></div>
        </dl>
        <p class="disclosure-note">{html.escape(note)}</p>
      </section>
      <!-- End AI Tech Review Authoring Disclosure -->
"""
    else:
        strip = (
            '<p class="byline-disclosure">'
            f'{html.escape(editor)} · AI 보조 · {source_check_label_ko} · '
            f'근거 기준일 {html.escape(cutoff)} · '
            f'<a href="{methods_url}">작성 방법·에이전트 공개</a></p>'
        )
        details = f"""
      <!-- AI Tech Review Authoring Disclosure -->
      <section class="authoring-disclosure" id="authoring-disclosure" aria-labelledby="authoring-disclosure-heading">
        <p class="disclosure-kicker">Authorship, AI assistance &amp; verification</p>
        <h2 id="authoring-disclosure-heading">작성·검증 정보</h2>
        <dl>
          <div><dt>책임 편집자</dt><dd>{html.escape(editor)}</dd></div>
          <div><dt>AI 시스템</dt><dd>{html.escape(system_text)}</dd></div>
          <div><dt>확인 가능한 에이전트 역할</dt><dd>{html.escape(role_text)}</dd></div>
{method_rows}
          <div><dt>검증 범위</dt><dd>{html.escape(scope_text)}</dd></div>
          <div><dt>사람 검토 기록</dt><dd>{html.escape(human_review_level)}</dd></div>
          <div><dt>근거 기준일</dt><dd>{html.escape(cutoff)}</dd></div>
        </dl>
        <p class="disclosure-note">{html.escape(note)}</p>
      </section>
      <!-- End AI Tech Review Authoring Disclosure -->
"""
    return strip, details


def repair_disclosure_fragment_links(
    html_text: str,
    removed_ids: set[str] | None = None,
) -> str:
    metadata = PageMetadataParser()
    metadata.feed(html_text)
    removed_ids = removed_ids or set()
    disclosure_labels = {
        "작성 정보",
        "작성정보",
        "작성·검증 정보",
        "publication information",
        "how this review was made",
        "authorship and disclosure",
    }

    def replace_anchor(match: re.Match[str]) -> str:
        fragment = unquote(html.unescape(match.group("fragment")))
        label = html.unescape(re.sub(r"<[^>]+>", "", match.group("label"))).strip().casefold()
        if fragment in metadata.ids:
            return match.group(0)
        if fragment not in removed_ids and label not in disclosure_labels:
            return match.group(0)
        return f'{match.group("prefix")}#authoring-disclosure{match.group("middle")}{match.group("label")}</a>'

    return re.sub(
        r'(?P<prefix><a\b[^>]*\bhref=["\'])#(?P<fragment>[^"\']+)'
        r'(?P<middle>["\'][^>]*>)(?P<label>.*?)</a>',
        replace_anchor,
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )


def inject_review_navigation_and_disclosure(
    html_text: str,
    review: PublicReview,
    language: str,
    methods_href: str,
) -> str:
    is_english = language.lower().startswith("en")
    hub_label = "Review hub" if is_english else "리뷰 허브"
    marked_disclosure = AUTHORING_DISCLOSURE_BLOCK_RE.search(html_text)
    has_unmarked_disclosure = marked_disclosure is None and bool(
        re.search(
            r'<section\b[^>]*\bclass=["\'][^"\']*\bauthoring-disclosure\b[^"\']*["\']',
            html_text,
            flags=re.IGNORECASE,
        )
    )
    historical_fields: dict[str, str] | None = None
    historical_links: dict[str, list[str]] | None = None
    removed_ids: set[str] = set()
    if marked_disclosure:
        historical = DisclosureMetadataParser()
        historical.feed(marked_disclosure.group(0))
        historical_fields = historical.fields
        historical_links = historical.field_links
        removed_ids = set(
            re.findall(
                r'\bid=["\']([^"\']+)["\']',
                marked_disclosure.group(0),
                flags=re.IGNORECASE,
            )
        )
    has_hub_link = any(re.search(
        rf'<a\b[^>]*href=["\']{re.escape(base)}["\']',
        html_text,
        flags=re.IGNORECASE,
    ) for base in PUBLIC_BASE_ALIASES)
    if not has_hub_link:
        hub_link = (
            f'<a class="hub-link" href="{PUBLIC_BASE_URL}">{hub_label}</a>\n        '
        )
        html_text = re.sub(
            r'(<div class="topline-actions">\s*)',
            r"\1" + hub_link,
            html_text,
            count=1,
        )
        if 'class="hub-link"' not in html_text:
            fallback_nav = (
                f'<nav class="public-fallback-nav" aria-label="{SITE_NAME}">'
                f'<a class="hub-link" href="{PUBLIC_BASE_URL}">{hub_label}</a>'
                "</nav>"
            )
            html_text = re.sub(
                r"(<body\b[^>]*>)",
                r"\1\n  " + fallback_nav,
                html_text,
                count=1,
                flags=re.IGNORECASE,
            )

    html_text = AUTHORING_DISCLOSURE_BLOCK_RE.sub("\n", html_text)
    html_text = re.sub(
        r'\s*<p class="byline-disclosure">.*?</p>\s*',
        "\n",
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    strip, details = render_authoring_disclosure(
        review,
        language,
        methods_href,
        historical_fields,
        historical_links,
    )
    with_strip = re.sub(
        r'(<main class="content-grid">)',
        strip + r"\n  \1",
        html_text,
        count=1,
    )
    if with_strip == html_text:
        with_strip = re.sub(
            r"(<main\b[^>]*>)",
            strip + r"\n  \1",
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )
    if with_strip == html_text:
        with_strip = re.sub(
            r"(</header>)",
            r"\1\n  " + strip,
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )
    if with_strip == html_text:
        with_strip = re.sub(
            r"(<body\b[^>]*>)",
            r"\1\n  " + strip,
            html_text,
            count=1,
            flags=re.IGNORECASE,
    )
    html_text = with_strip
    if has_unmarked_disclosure:
        repaired = repair_disclosure_fragment_links(html_text, removed_ids)
        return re.sub(r"[ \t]+(?=\r?$)", "", repaired, flags=re.MULTILINE)
    if '<div class="footer">' in html_text:
        html_text = html_text.replace(
            '<div class="footer">',
            details + '      <div class="footer">',
            1,
        )
    elif re.search(r"</main>", html_text, flags=re.IGNORECASE):
        html_text = re.sub(
            r"</main>",
            details + "    </main>",
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )
    else:
        html_text = re.sub(
            r"</body>",
            details + "  </body>",
            html_text,
            count=1,
            flags=re.IGNORECASE,
        )
    repaired = repair_disclosure_fragment_links(html_text, removed_ids)
    return re.sub(r"[ \t]+(?=\r?$)", "", repaired, flags=re.MULTILINE)


def sanitize_for_public(
    html_text: str,
    dist_dir: Path,
    public_dir: Path,
    review: PublicReview,
    language: str = "ko",
    public_identity_dir: Path | None = None,
) -> tuple[str, list[str]]:
    copied: list[str] = []
    source_to_dest: dict[Path, str] = {}
    used_names: set[str] = {"index.html"}
    dist_root = dist_dir.resolve()
    video_files = validate_video_embed(html_text, dist_dir, review, language)
    data_files = approved_data_assets(review, language)
    approved_files = video_files | set(data_files)

    def copy_ref(raw_url: str) -> tuple[str, str | None]:
        if is_external_or_anchor(raw_url):
            return raw_url, None

        local_path, query, fragment = split_local_url(raw_url)
        if not local_path:
            return raw_url, None

        requested_path = dist_dir / local_path
        if local_path in data_files and requested_path.is_symlink():
            raise ValueError(f"Public data must be a regular file: {local_path}")
        source_path = requested_path.resolve()
        suffix = source_path.suffix.lower()
        if suffix in {".mp4", ".vtt"} or Path(local_path).name.startswith("noether-abstract-"):
            if local_path not in video_files:
                raise ValueError("Unapproved video asset filename or path")

        try:
            source_path.relative_to(dist_root)
        except ValueError:
            return raw_url, "data-blocked-ref"

        if suffix not in PUBLIC_REVIEW_FILE_SUFFIXES and local_path not in approved_files:
            return raw_url, "data-local-ref"

        if not source_path.exists() or not source_path.is_file():
            return raw_url, "data-missing-ref"

        if source_path not in source_to_dest:
            dest_name = unique_dest_name(source_path, used_names)
            source_to_dest[source_path] = dest_name
            copy_public_file(source_path, public_dir / dest_name)
            copied.append(dest_name)

        return rebuild_local_url(source_to_dest[source_path], query, fragment), None

    def replace_ref(match: re.Match[str]) -> str:
        raw_url = match.group("url")
        # External and anchor attributes are already escaped by their author.
        # Preserve their original bytes, as the pre-srcset publisher did.
        if is_external_or_anchor(raw_url) or not split_local_url(raw_url)[0]:
            return match.group(0)
        url, problem = copy_ref(raw_url)
        if problem:
            return f'{problem}="{html.escape(url, quote=True)}"'
        return f"{match.group('prefix')}{html.escape(url, quote=True)}{match.group('suffix')}"

    def replace_srcset(match: re.Match[str]) -> str:
        risks = public_text_risks(html.unescape(match.group("urls")))
        if risks:
            raise ValueError("Unsafe srcset: " + ", ".join(risks))
        rewritten = []
        for raw_url, descriptor in srcset_candidates(match.group("urls")):
            url, problem = copy_ref(raw_url)
            if problem:
                raise ValueError(f"Invalid local srcset asset ({problem})")
            rewritten.append(url + (" " + descriptor if descriptor else ""))
        quote = match.group("quote")
        return match.group("prefix") + quote + html.escape(", ".join(rewritten), quote=True) + quote

    sanitized = strip_private_public_material(html_text, language, approved_files)
    sanitized = LOCAL_REF_RE.sub(replace_ref, sanitized)
    sanitized = SRCSET_REF_RE.sub(replace_srcset, sanitized)
    sanitized = sanitize_public_text(sanitized)
    sanitized = sanitized.replace("<body>", '<body class="public-review">')
    sanitized = inject_public_local_note(sanitized, language)
    identity_dir = public_identity_dir or public_dir
    asset_prefix = asset_prefix_for_public_dir(identity_dir)
    sanitized = normalize_review_metadata(sanitized, review, language, identity_dir)
    sanitized = inject_review_navigation_and_disclosure(
        sanitized,
        review,
        language,
        f"{asset_prefix}{EDITORIAL_METHODS_HREF}",
    )
    sanitized = inject_public_icons(sanitized, asset_prefix)
    published_index = identity_dir / "index.html"
    if published_index.is_symlink():
        raise ValueError("Published metrics source must not be a symlink")
    published_html = published_index.read_text(encoding="utf-8") if published_index.is_file() else None
    sanitized = inject_public_metrics(sanitized, asset_prefix, published_html=published_html)
    return inject_cloudflare_web_analytics(sanitized), copied


def copy_public_support_files(
    dist_dir: Path, public_dir: Path, copied: list[str], *,
    review: PublicReview | None = None, language: str = "ko",
) -> list[str]:
    del dist_dir, public_dir
    return public_asset_names(copied, review=review, language=language)


def preserve_reviewed_legacy_images(
    dist_dir: Path, public_dir: Path, copied: list[str], review: PublicReview,
    language: str, previous_dir: Path,
) -> None:
    """Keep exact pinned public covers without registering a new article revision."""
    if language == "ko":
        prefix = Path(review.href).parent
    else:
        translation = next(item for item in review.translations if item.language == language)
        prefix = Path(review.translation_href(translation)).parent
    for name, checksum in reviewed_legacy_image_pins().items():
        relative = Path(name)
        if relative.parent != prefix or relative.name in copied:
            continue
        raw = None
        for directory in (dist_dir, previous_dir):
            source = directory / relative.name
            if directory.is_symlink() or source.is_symlink():
                raise ValueError("Symlink in reviewed legacy image source")
            if not source.exists():
                continue
            candidate = legacy_image_bytes(source)
            if hashlib.sha256(candidate).hexdigest() == checksum:
                raw = candidate
                break
        if raw is None:
            raise ValueError("Pinned legacy image has no verified source: " + name)
        destination = public_dir / relative.name
        if destination.exists() or destination.is_symlink():
            if destination.is_symlink() or legacy_image_bytes(destination) != raw:
                raise ValueError("Reviewed legacy image destination differs")
        else:
            destination.write_bytes(raw)


def publish_dist_variant(
    dist_index: Path,
    public_dir: Path,
    review: PublicReview,
    language: str,
    public_identity_dir: Path | None = None,
) -> tuple[str, list[str]]:
    public_dir.mkdir(parents=True, exist_ok=True)
    raw_html = dist_index.read_text(encoding="utf-8")
    public_html, copied_assets = sanitize_for_public(
        raw_html,
        dist_index.parent,
        public_dir,
        review,
        language,
        public_identity_dir,
    )
    (public_dir / "index.html").write_text(public_html, encoding="utf-8")
    copied_assets = copy_public_support_files(
        dist_index.parent, public_dir, copied_assets, review=review, language=language,
    )
    preserve_reviewed_legacy_images(
        dist_index.parent, public_dir, copied_assets, review, language,
        public_identity_dir or public_dir,
    )
    return public_html, copied_assets


def refresh_existing_public_variant(
    review: PublicReview,
    public_dir: Path,
    language: str,
) -> str:
    index_path = public_dir / "index.html"
    existing_html = index_path.read_text(encoding="utf-8")
    asset_prefix = asset_prefix_for_public_dir(public_dir)
    video_files = validate_video_embed(existing_html, public_dir, review, language)
    approved_files = video_files | set(approved_data_assets(review, language))
    refreshed = strip_private_public_material(existing_html, language, approved_files)
    refreshed = sanitize_public_text(refreshed)
    refreshed = inject_public_local_note(refreshed, language)
    refreshed = normalize_review_metadata(refreshed, review, language, public_dir)
    refreshed = inject_review_navigation_and_disclosure(
        refreshed,
        review,
        language,
        f"{asset_prefix}{EDITORIAL_METHODS_HREF}",
    )
    refreshed = inject_public_icons(refreshed, asset_prefix)
    refreshed = inject_public_metrics(refreshed, asset_prefix, published_html=existing_html)
    refreshed = inject_cloudflare_web_analytics(refreshed)
    index_path.write_text(refreshed, encoding="utf-8")
    prune_public_support_files(public_dir, review=review, language=language)
    return refreshed


def existing_translation_entries(
    review: PublicReview,
    existing_entry: dict[str, object] | None = None,
) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    prior_translations = {
        str(item.get("language")): item
        for item in ((existing_entry or {}).get("translations") or [])
        if isinstance(item, dict) and item.get("language")
    }
    for translation in review.translations:
        public_dir = review.translation_public_dir(translation)
        if not (public_dir / "index.html").exists():
            continue
        refresh_existing_public_variant(review, public_dir, translation.language)
        prior = prior_translations.get(translation.language)
        if prior is not None:
            assets = public_asset_names(prior.get("assets") or [], review=review, language=translation.language)
        else:
            assets = public_asset_names(
                (path.name for path in public_dir.iterdir()
                 if path.is_file() and path.name != "index.html"),
                review=review, language=translation.language,
            )
        href = review.translation_href(translation)
        entries.append(
            {
                "language": translation.language,
                "label": translation.label,
                "href": href,
                "metric_path": metric_path_for_href(href),
                "assets": assets,
            }
        )
    return entries


def build_review_manifest_entry(
    review: PublicReview,
    thumbnail: str,
    copied_assets: list[str],
    translations: list[dict[str, object]],
    existing_entry: dict[str, object] | None = None,
) -> dict[str, object]:
    agents = [
        {"name": agent.name, "role": agent.role, "role_ko": agent.role_ko}
        for agent in review.agents
    ]
    agent_roles = (
        [f"{agent.name} — {agent.role}" for agent in review.agents]
        or list(review.agent_roles)
        or ["individual agent-role roster not retained"]
    )
    agent_roles_ko = (
        [f"{agent.name} — {agent.role_ko}" for agent in review.agents]
        or list(review.agent_roles_ko)
        or ["원 작성 세션의 개별 에이전트 역할 기록 미보존"]
    )
    verification_scope = list(review.verification_scope) or list(
        default_verification_scope(review, "en")
    )
    verification_scope_ko = list(review.verification_scope_ko) or list(
        default_verification_scope(review, "ko")
    )
    entry: dict[str, object] = {
        "folder": review.folder,
        "title": review.title,
        "subtitle": review.subtitle,
        "date": review.date,
        "updated": review.updated,
        "category": review.category,
        "tags": list(review.tags),
        "summary": review.summary,
        "href": review.href,
        "metric_path": metric_path_for_href(review.href),
        "thumbnail": thumbnail,
        "assets": copied_assets,
        "translations": translations,
        "disclosure": {
            "responsible_editor": {
                "name_ko": review.responsible_editor,
                "name_en": review.responsible_editor_en,
            },
            "ai_assistance": {
                "system": review.ai_system,
                "system_ko": review.ai_system_ko,
                "model": review.ai_model,
                "model_ko": review.ai_model_ko,
                "agent_count": len(agents) if agents else None,
                "agents": agents,
                "agent_roles": agent_roles,
                "agent_roles_ko": agent_roles_ko,
            },
            "harness": {
                "name": EDITORIAL_HARNESS_NAME,
                "version": EDITORIAL_HARNESS_VERSION,
                "methods": EDITORIAL_METHODS_HREF,
            },
            "verification": {
                "evidence_cutoff": review.evidence_cutoff or review.updated,
                "primary_source_check": True if review.primary_sources_checked else None,
                "scope": verification_scope,
                "scope_ko": verification_scope_ko,
                "human_review_level": {
                    "ko": review.human_review_level_ko,
                    "en": review.human_review_level,
                },
            },
            "note": {
                "ko": authoring_disclosure_note(review, "ko"),
                "en": authoring_disclosure_note(review, "en"),
            },
        },
    }
    existing_disclosure = (existing_entry or {}).get("disclosure")
    if isinstance(existing_disclosure, dict):
        historical_ai = existing_disclosure.get("ai_assistance")
        disclosure = entry["disclosure"]
        if isinstance(historical_ai, dict) and isinstance(disclosure, dict):
            generated_ai = disclosure.get("ai_assistance")
            if isinstance(generated_ai, dict):
                for key, historical_value in historical_ai.items():
                    if provenance_value_is_default(generated_ai.get(key)):
                        generated_ai[key] = historical_value
    return entry


def preserve_published_review(
    review: PublicReview,
    existing_entry: dict[str, object] | None = None,
) -> dict[str, object]:
    public_index = review.public_dir / "index.html"
    if not public_index.exists():
        raise FileNotFoundError(f"Missing dist and published index for {review.folder}")

    existing_html = refresh_existing_public_variant(review, review.public_dir, "ko")
    parser = FirstImageParser()
    parser.feed(existing_html)
    if existing_entry is not None:
        thumbnail = str(existing_entry.get("thumbnail") or "")
        copied_assets = public_asset_names(existing_entry.get("assets") or [], review=review, language="ko")
    else:
        thumbnail = f"reviews/{review.folder}/{parser.first_image}" if parser.first_image else ""
        copied_assets = public_asset_names(
            (path.name for path in review.public_dir.iterdir()
             if path.is_file() and path.name != "index.html"),
            review=review, language="ko",
        )
    print(f"[public-site:preserve] {review.folder} (source dist missing or not selected)")
    return build_review_manifest_entry(
        review,
        thumbnail,
        copied_assets,
        existing_translation_entries(review, existing_entry),
        existing_entry,
    )


def publish_review(
    review: PublicReview,
    existing_entry: dict[str, object] | None = None,
) -> dict[str, object]:
    if not review.dist_index.exists():
        return preserve_published_review(review, existing_entry)

    missing_translation_indexes = [
        review.translation_dist_index(translation)
        for translation in review.translations
        if not review.translation_dist_index(translation).exists()
    ]
    if missing_translation_indexes:
        missing_list = ", ".join(str(path) for path in missing_translation_indexes)
        raise FileNotFoundError(
            f"Missing translation dist index for {review.folder}: {missing_list}"
        )

    public_dir = review.public_dir
    public_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(
        tempfile.mkdtemp(prefix=f".{review.folder}.publish-", dir=public_dir.parent)
    )
    try:
        public_html, copied_assets = publish_dist_variant(
            review.dist_index,
            staging_dir,
            review,
            "ko",
            public_dir,
        )

        parser = FirstImageParser()
        parser.feed(public_html)
        thumbnail = f"reviews/{review.folder}/{parser.first_image}" if parser.first_image else ""

        translation_entries: list[dict[str, object]] = []
        for translation in review.translations:
            dist_index = review.translation_dist_index(translation)
            translation_public_dir = staging_dir / translation.subdir
            _, translation_assets = publish_dist_variant(
                dist_index,
                translation_public_dir,
                review,
                translation.language,
                review.translation_public_dir(translation),
            )
            href = review.translation_href(translation)
            translation_entries.append(
                {
                    "language": translation.language,
                    "label": translation.label,
                    "href": href,
                    "metric_path": metric_path_for_href(href),
                    "assets": translation_assets,
                }
            )

        if public_dir.exists():
            remove_tree(public_dir)
        os.replace(staging_dir, public_dir)
    finally:
        if staging_dir.exists():
            remove_tree(staging_dir)

    return build_review_manifest_entry(
        review, thumbnail, copied_assets, translation_entries, existing_entry
    )


def render_translation_badges(item: dict[str, object]) -> str:
    translations = item.get("translations") or []
    if not isinstance(translations, list):
        return ""
    badges: list[str] = []
    for translation in translations:
        if not isinstance(translation, dict):
            continue
        href = str(translation.get("href") or "")
        language = str(translation.get("language") or "")
        label = str(translation.get("label") or language.upper())
        if not href or not language:
            continue
        badges.append(
            f'<a class="translation-badge" href="{html.escape(href, quote=True)}" '
            f'lang="{html.escape(language, quote=True)}" '
            f'hreflang="{html.escape(language, quote=True)}">{html.escape(label)}</a>'
        )
    return "".join(badges)


def render_review_card(item: dict[str, object]) -> str:
    return render_hub_card(item)



def render_latest_update(item: dict[str, object]) -> str:
    return render_hub_latest(item)



def render_category_chips(categories: list[str]) -> str:
    chips = ['<button type="button" class="category-chip active" data-category-filter="">전체</button>']
    chips.extend(
        f'<button type="button" class="category-chip" data-category-filter="{html.escape(category, quote=True)}">{html.escape(category)}</button>'
        for category in categories
    )
    return "\n".join(chips)


def render_index(
    manifest: list[dict[str, object]],
    preferred_category_order: list[str] | None = None,
    documents: list[dict] | None = None,
    language: str = "ko",
    page_number: int = 1,
) -> str:
    return render_hub(
        manifest, preferred_category_order, documents,
        site_dir=SITE_DIR, language=language,
        css_version=hashlib.sha256(SITE_CSS.encode("utf-8")).hexdigest()[:12],
        js_version=hashlib.sha256(SITE_JS.encode("utf-8")).hexdigest()[:12],
        preferences_version=hashlib.sha256(HUB_PREFERENCES_JS.encode("utf-8")).hexdigest()[:12],
        library_version=LIBRARY_ASSET_VERSION, page_number=page_number,
    )



def copy_icon_assets() -> None:
    required = {
        "favicon.ico": SITE_DIR / "favicon.ico",
        "ai-tech-review-icon.svg": ASSETS_DIR / "ai-tech-review-icon.svg",
        "apple-touch-icon.png": ASSETS_DIR / "apple-touch-icon.png",
        "favicon-16x16.png": ASSETS_DIR / "favicon-16x16.png",
        "favicon-32x32.png": ASSETS_DIR / "favicon-32x32.png",
        "favicon-64x64.png": ASSETS_DIR / "favicon-64x64.png",
    }
    missing = [name for name in required if not (ICON_SOURCE_DIR / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing generated icon assets: {', '.join(missing)}")
    for name, dest in required.items():
        shutil.copy2(ICON_SOURCE_DIR / name, dest)


SITE_CSS = (HUB_ASSET_SOURCE_DIR / "hub.css").read_text(encoding="utf-8")


PUBLIC_METRICS_CSS = """
.public-metrics {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: 18px 0 0;
  font-family: "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
  color: #171b1f;
}
.public-metrics-pill,
.card-metrics span,
.latest-metrics span {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  border: 1px solid rgba(13, 124, 102, 0.18);
  background: rgba(255, 255, 255, 0.78);
  color: #5c6670;
  font-size: 12px;
  font-weight: 750;
  line-height: 1.35;
}
.public-metrics-pill {
  min-height: 36px;
  padding: 8px 11px;
  border-radius: 999px;
}
.public-metrics strong,
.card-metrics strong,
.latest-metrics strong {
  color: #0d7c66;
  font-weight: 900;
}
.public-metrics[data-state="loading"] strong,
.card-metrics[data-state="loading"] strong,
.latest-metrics[data-state="loading"] strong {
  color: #8a949c;
}
.public-metrics[data-state="loading"],
.public-metrics[data-state="error"],
.card-metrics[data-state="loading"],
.card-metrics[data-state="error"],
.latest-metrics[data-state="loading"],
.latest-metrics[data-state="error"] {
  display: none;
}
.public-metrics[data-state="error"] .public-metrics-pill {
  border-color: rgba(92, 102, 112, 0.16);
  color: #7a858e;
}
.card-metrics,
.latest-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin: 10px 0 12px;
}
.card-metrics span,
.latest-metrics span {
  padding: 5px 8px;
  border-radius: 999px;
}
.public-review .public-metrics {
  width: min(980px, calc(100% - 36px));
  margin: 14px auto 18px;
  padding: 0;
}
.public-review .public-metrics-pill {
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 8px 24px rgba(15, 23, 31, 0.08);
}
.public-review .byline-disclosure {
  width: min(980px, calc(100% - 36px));
  margin: 14px auto 22px;
  padding: 11px 14px;
  border: 1px solid rgba(13, 124, 102, 0.2);
  border-radius: 10px;
  background: #f4faf8;
  color: #4f5e58;
  font-family: "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
  font-size: 13px;
  line-height: 1.6;
}
.public-review .public-fallback-nav {
  width: min(980px, calc(100% - 36px));
  margin: 12px auto 0;
  font-family: "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
  font-size: 13px;
  font-weight: 800;
}
.public-review .byline-disclosure a,
.public-review .authoring-disclosure a {
  color: #0d6f5c;
  font-weight: 750;
}
.public-review .authoring-disclosure {
  margin: 44px 0 24px;
  padding: 24px;
  border: 1px solid rgba(13, 124, 102, 0.22);
  border-radius: 12px;
  background: linear-gradient(135deg, #f5faf8, #fbfaf7);
}
.public-review .authoring-disclosure .disclosure-kicker {
  margin: 0 0 6px;
  color: #0d6f5c;
  font-family: "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
  font-size: 11px;
  font-weight: 850;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.public-review .authoring-disclosure h2 {
  margin: 0 0 16px;
}
.public-review .authoring-disclosure dl {
  display: grid;
  gap: 0;
  margin: 0;
}
.public-review .authoring-disclosure dl > div {
  display: grid;
  grid-template-columns: minmax(130px, 0.34fr) 1fr;
  gap: 16px;
  padding: 10px 0;
  border-top: 1px solid rgba(23, 33, 29, 0.1);
}
.public-review .authoring-disclosure dt {
  color: #273b34;
  font-weight: 800;
}
.public-review .authoring-disclosure dd {
  margin: 0;
}
.public-review .authoring-disclosure .disclosure-note {
  margin: 14px 0 0;
  color: #65716c;
  font-size: 0.88em;
}
@media (max-width: 680px) {
  .public-review .authoring-disclosure dl > div {
    grid-template-columns: 1fr;
    gap: 3px;
  }
}
@media (max-width: 680px) {
  .public-metrics {
    align-items: stretch;
  }
  .public-metrics-pill {
    flex: 1 1 140px;
    justify-content: center;
  }
}
"""


PUBLIC_METRICS_JS = """
(function () {
  const config = window.AI_TECH_REVIEW_METRICS || {};
  const endpoint = String(config.endpoint || "").replace(/\\/+$/, "");
  const basePath = String(config.basePath || "/AI_Tech_Review/");
  const siteId = String(config.siteId || "ai-tech-review");
  const isEnglish = (document.documentElement.lang || "").toLowerCase().startsWith("en");
  const locale = isEnglish ? "en-US" : "ko-KR";
  const isHttp = location.protocol === "https:" || location.protocol === "http:";

  if (!endpoint || !isHttp) {
    return;
  }

  const pagePath = canonicalPath(location.pathname);
  if (!pagePath.startsWith(basePath)) {
    return;
  }

  const pageWidget = insertPageWidget();
  const inlineMetricEls = Array.from(document.querySelectorAll("[data-inline-metrics][data-metric-path]"));
  const paths = Array.from(new Set([pagePath, ...inlineMetricEls.map((el) => canonicalPath(el.dataset.metricPath || ""))]));

  for (const el of inlineMetricEls) {
    el.dataset.state = "loading";
  }
  if (pageWidget) {
    pageWidget.dataset.state = "loading";
  }

  sendHitOnce()
    .catch(() => null)
    .then(() => loadSummary(paths))
    .then((summary) => {
      renderMetrics(summary);
      startEngagementTracking();
    })
    .catch(() => {
      if (pageWidget) {
        pageWidget.dataset.state = "error";
      }
      for (const el of inlineMetricEls) {
        el.dataset.state = "error";
      }
    });

  function canonicalPath(rawPath) {
    let path = String(rawPath || "").trim();
    if (!path) {
      return "";
    }
    if (/^https?:\\/\\//i.test(path)) {
      try {
        path = new URL(path).pathname;
      } catch {
        return "";
      }
    }
    if (!path.startsWith("/")) {
      path = "/" + path;
    }
    path = path.replace(/\\/index\\.html$/i, "/");
    if (path === basePath.replace(/\\/$/, "")) {
      path = basePath;
    }
    return path;
  }

  async function sendHitOnce() {
    const key = "ai-tech-review-hit:" + pagePath;
    try {
      if (sessionStorage.getItem(key)) {
        return;
      }
      sessionStorage.setItem(key, "1");
    } catch {
      // Some privacy modes block sessionStorage. Counting the page load is still acceptable.
    }
    await postJson("/hit", { path: pagePath });
  }

  async function loadSummary(metricPaths) {
    const url = new URL(endpoint + "/summary");
    url.searchParams.append("site", siteId);
    for (const path of metricPaths.filter(Boolean)) {
      url.searchParams.append("path", path);
    }
    const response = await fetch(url.toString(), { method: "GET", mode: "cors", cache: "no-store" });
    if (!response.ok) {
      throw new Error("metrics_summary_failed");
    }
    return response.json();
  }

  async function postJson(route, payload, keepalive) {
    const response = await fetch(endpoint + route, {
      method: "POST",
      mode: "cors",
      cache: "no-store",
      keepalive: Boolean(keepalive),
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error("metrics_post_failed");
    }
    return response.json();
  }

  function renderMetrics(summary) {
    const pages = summary.pages || {};
    const page = pages[pagePath] || {};
    const site = (summary.sites || {})[siteId] || {};

    if (pageWidget) {
      pageWidget.dataset.state = "ready";
      setText(pageWidget, "total", formatNumber(site.views || 0));
      setText(pageWidget, "page", formatNumber(page.views || 0));
      setText(pageWidget, "average", formatDuration(page.averageActiveSeconds || 0));
    }

    for (const el of inlineMetricEls) {
      const path = canonicalPath(el.dataset.metricPath || "");
      const item = pages[path] || {};
      el.dataset.state = "ready";
      setText(el, "views", formatNumber(item.views || 0));
      setText(el, "average", formatDuration(item.averageActiveSeconds || 0));
    }
  }

  function setText(root, field, value) {
    const target = root.querySelector(`[data-metric-field="${field}"]`);
    if (target) {
      target.textContent = value;
    }
  }

  function insertPageWidget() {
    if (document.querySelector("[data-public-metrics-widget]")) {
      return document.querySelector("[data-public-metrics-widget]");
    }
    const isReview = document.body.classList.contains("public-review");
    const widget = document.createElement("aside");
    widget.className = "public-metrics";
    widget.dataset.publicMetricsWidget = "true";
    widget.dataset.state = "loading";
    widget.setAttribute("aria-live", "polite");
    if (isReview && isEnglish) {
      widget.setAttribute("aria-label", "Public review metrics");
      widget.innerHTML = `<span class="public-metrics-pill"><strong data-metric-field="page">-</strong> review views</span>
         <span class="public-metrics-pill">Average reading time <strong data-metric-field="average">-</strong></span>
         <span class="public-metrics-pill"><strong data-metric-field="total">-</strong> total hub views</span>`;
    } else if (isReview) {
      widget.setAttribute("aria-label", "공개 리뷰 조회 통계");
      widget.innerHTML = `<span class="public-metrics-pill"><strong data-metric-field="page">-</strong> 이 리뷰 조회</span>
         <span class="public-metrics-pill">평균 읽은 시간 <strong data-metric-field="average">-</strong></span>
         <span class="public-metrics-pill"><strong data-metric-field="total">-</strong> 리뷰 허브 전체 조회</span>`;
    } else {
      widget.innerHTML = `<span class="public-metrics-pill"><strong data-metric-field="page">-</strong> 허브 조회</span>
         <span class="public-metrics-pill">평균 읽은 시간 <strong data-metric-field="average">-</strong></span>`;
    }

    if (isReview) {
      const topline = document.querySelector(".topline");
      if (topline) {
        topline.insertAdjacentElement("afterend", widget);
      } else {
        document.body.insertBefore(widget, document.body.firstChild);
      }
      return widget;
    }

    const search = document.querySelector(".top-search");
    if (search) {
      search.insertAdjacentElement("afterend", widget);
      return widget;
    }
    const stats = document.querySelector(".hero .stats");
    if (stats) {
      stats.insertAdjacentElement("afterend", widget);
      return widget;
    }
    return null;
  }

  function startEngagementTracking() {
    const IDLE_TIMEOUT_MS = 2 * 60 * 1000;
    const MAX_SESSION_ACTIVE_MS = 45 * 60 * 1000;
    let lastTick = performance.now();
    let lastInteractionAt = lastTick;
    let windowFocused = document.hasFocus ? document.hasFocus() : true;
    let activeMs = 0;
    let sessionActiveMs = 0;
    let maxScrollPercent = getScrollPercent();
    let lastReportedScrollPercent = 0;

    const markInteraction = () => {
      const now = performance.now();
      if (now - lastInteractionAt > 1000) {
        lastInteractionAt = now;
      }
    };

    const tick = () => {
      const now = performance.now();
      const visible = document.visibilityState === "visible";
      const focused = document.hasFocus ? document.hasFocus() : windowFocused;
      const recentlyActive = now - lastInteractionAt <= IDLE_TIMEOUT_MS;
      if (visible && windowFocused && focused && recentlyActive && sessionActiveMs < MAX_SESSION_ACTIVE_MS) {
        const delta = Math.max(0, now - lastTick);
        const allowed = Math.min(delta, MAX_SESSION_ACTIVE_MS - sessionActiveMs);
        activeMs += allowed;
        sessionActiveMs += allowed;
      }
      lastTick = now;
      maxScrollPercent = Math.max(maxScrollPercent, getScrollPercent());
    };

    const flush = (keepalive) => {
      tick();
      const activeSeconds = Math.floor(activeMs / 1000);
      const scroll = Math.round(maxScrollPercent);
      const hasActiveTime = activeSeconds >= 5;
      const hasNewScrollDepth = scroll >= 25 && scroll > lastReportedScrollPercent;
      if (!hasActiveTime && !hasNewScrollDepth) {
        return;
      }
      activeMs = 0;
      lastReportedScrollPercent = Math.max(lastReportedScrollPercent, scroll);
      maxScrollPercent = getScrollPercent();

      const payload = { path: pagePath, activeSeconds, maxScrollPercent: scroll };
      if (keepalive && navigator.sendBeacon) {
        const blob = new Blob([JSON.stringify(payload)], { type: "application/json" });
        navigator.sendBeacon(endpoint + "/engagement", blob);
        return;
      }
      postJson("/engagement", payload, keepalive).catch(() => {});
    };

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden") {
        flush(true);
      } else {
        markInteraction();
        lastTick = performance.now();
      }
    });
    window.addEventListener("blur", () => {
      flush(true);
      windowFocused = false;
      lastTick = performance.now();
    });
    window.addEventListener("focus", () => {
      windowFocused = true;
      markInteraction();
      lastTick = performance.now();
    });
    window.addEventListener("pagehide", () => flush(true));
    window.addEventListener("scroll", () => {
      markInteraction();
      maxScrollPercent = Math.max(maxScrollPercent, getScrollPercent());
    }, { passive: true });
    window.addEventListener("pointerdown", markInteraction, { passive: true });
    window.addEventListener("pointermove", markInteraction, { passive: true });
    window.addEventListener("wheel", markInteraction, { passive: true });
    window.addEventListener("touchstart", markInteraction, { passive: true });
    window.addEventListener("keydown", markInteraction);
    window.setInterval(() => flush(false), 15000);
  }

  function getScrollPercent() {
    const doc = document.documentElement;
    const body = document.body;
    const scrollTop = window.scrollY || doc.scrollTop || body.scrollTop || 0;
    const scrollHeight = Math.max(body.scrollHeight, doc.scrollHeight);
    const viewport = window.innerHeight || doc.clientHeight || 0;
    if (scrollHeight <= viewport) {
      return 100;
    }
    return Math.min(100, Math.max(0, ((scrollTop + viewport) / scrollHeight) * 100));
  }

  function formatNumber(value) {
    return new Intl.NumberFormat(locale).format(Number(value || 0));
  }

  function formatDuration(seconds) {
    const value = Number(seconds || 0);
    if (value <= 0) {
      return "-";
    }
    if (value < 60) {
      return isEnglish ? `${value}s` : `${value}초`;
    }
    return isEnglish ? `${Math.round(value / 60)} min` : `${Math.round(value / 60)}분`;
  }
})();
"""


SITE_JS = (HUB_ASSET_SOURCE_DIR / "hub.js").read_text(encoding="utf-8")


def load_existing_manifest() -> dict[str, dict[str, object]]:
    manifest_path = SITE_DIR / "manifest.json"
    if not manifest_path.exists():
        return {}
    raw_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw_manifest, list):
        raise ValueError(f"Expected a list in {manifest_path}")
    return {
        str(item["folder"]): item
        for item in raw_manifest
        if isinstance(item, dict) and item.get("folder")
    }


def load_existing_category_order() -> list[str]:
    index_path = SITE_DIR / "index.html"
    if not index_path.exists():
        return []
    text = index_path.read_text(encoding="utf-8")
    categories: list[str] = []
    for value in re.findall(r'<option\s+value="([^"]+)">', text, flags=re.IGNORECASE):
        category = html.unescape(value).strip()
        if category and category not in categories:
            categories.append(category)
    return categories


def page_specs(item: dict[str, object]) -> list[tuple[str, str]]:
    specs = [(str(item["href"]), "ko")]
    translations = item.get("translations") or []
    if isinstance(translations, list):
        for translation in translations:
            if not isinstance(translation, dict):
                continue
            href = str(translation.get("href") or "")
            language = str(translation.get("language") or "").lower()
            if href and language:
                specs.append((href, language))
    return specs


def validate_local_references(
    document_path: Path,
    text: str,
    sparse_tracked_paths: set[Path] | None = None,
) -> list[str]:
    errors: list[str] = []
    raw_urls = [match.group("url") for match in LOCAL_REF_RE.finditer(text)]
    for match in SRCSET_REF_RE.finditer(text):
        try:
            raw_urls.extend(url for url, _ in srcset_candidates(match.group("urls")))
        except ValueError as error:
            errors.append(f"invalid srcset in {document_path}: {error}")
    for raw_url in raw_urls:
        if is_external_or_anchor(raw_url):
            continue
        local_path = split_local_url(raw_url)[0]
        if local_path:
            resolved_path = (document_path.parent / local_path).resolve()
            if resolved_path.exists() or resolved_path in (sparse_tracked_paths or set()):
                continue
        errors.append(f"missing local href/src/poster/srcset in {document_path}: {raw_url}")
    return errors


def disclosure_field(
    disclosure: DisclosureMetadataParser,
    labels: tuple[str, ...],
) -> tuple[str, str]:
    normalized_labels = {label.casefold() for label in labels}
    for label, value in disclosure.fields.items():
        if label.casefold() in normalized_labels:
            return label, value
    return "", ""


def validate_disclosure(review_index: Path, text: str) -> list[str]:
    errors: list[str] = []
    disclosure = DisclosureMetadataParser()
    disclosure.feed(text)
    explicit_method_labels = tuple(
        recorded[0][0]
        for language in ("en", "ko")
        if (recorded := explicit_method_version_fields(disclosure.fields, language))
    )
    required_fields = {
        "responsible editor": ("Responsible editor", "책임 편집자"),
        "AI system": ("AI system", "AI 시스템"),
        "editorial harness": ("Editorial harness", "편집 하네스", *explicit_method_labels),
        "evidence cutoff": ("Evidence cutoff", "근거 기준일"),
    }
    observed: dict[str, tuple[str, str]] = {}
    for field_name, labels in required_fields.items():
        observed[field_name] = disclosure_field(disclosure, labels)
        if not observed[field_name][1].strip():
            errors.append(f"missing disclosure field in {review_index}: {field_name}")

    cutoff = observed["evidence cutoff"][1]
    cutoff_match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", cutoff)
    if cutoff and not cutoff_match:
        errors.append(f"invalid evidence cutoff in {review_index}: {cutoff!r}")
    elif cutoff_match:
        try:
            date.fromisoformat(cutoff_match.group(0))
        except ValueError:
            errors.append(f"invalid evidence cutoff in {review_index}: {cutoff!r}")

    harness_label = observed["editorial harness"][0]
    methods_index = (SITE_DIR / EDITORIAL_METHODS_HREF / "index.html").resolve()
    public_methods_urls = {
        f"{base}{EDITORIAL_METHODS_HREF}".rstrip("/")
        for base in PUBLIC_BASE_ALIASES
    }
    method_link_found = False
    for href in disclosure.field_links.get(harness_label, []):
        if is_external_or_anchor(href):
            if href.rstrip("/") in public_methods_urls:
                method_link_found = True
            continue
        local_path = split_local_url(href)[0]
        resolved = (review_index.parent / local_path).resolve()
        if resolved.is_dir():
            resolved /= "index.html"
        if resolved == methods_index:
            method_link_found = True
    if not method_link_found:
        errors.append(f"missing public method link in disclosure: {review_index}")
    return errors


def validate_public_support_files(
    public_dir: Path, *, review: PublicReview | None = None, language: str = "ko",
) -> list[str]:
    errors: list[str] = []
    video_names = approved_video_assets(review, language)
    if not public_dir.exists():
        return errors
    for support_path in sorted(public_dir.iterdir(), key=lambda path: path.name.lower()):
        if support_path.name in approved_data_assets(review, language):
            try:
                validate_public_data(support_path)
            except (OSError, ValueError) as error:
                errors.append(str(error))
            continue
        if support_path.is_file() and (
            support_path.suffix.lower() in {".mp4", ".vtt"}
            or support_path.name.startswith("noether-abstract-")
        ):
            if support_path.name not in video_names.values():
                errors.append(f"unapproved video asset in public output: {support_path.name}")
                continue
            try:
                if support_path.suffix.lower() in {".txt", ".vtt"}:
                    validate_video_text(support_path)
                else:
                    validate_video_binary(support_path)
            except (OSError, ValueError) as error:
                errors.append(str(error))
            continue
        if (
            not support_path.is_file()
            or support_path.name == "index.html"
            or support_path.suffix.lower() not in PUBLIC_TEXT_FILE_SUFFIXES
        ):
            continue
        try:
            support_text = support_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"public text support file is not UTF-8: {support_path}")
            continue
        for risk in public_text_risks(support_text):
            errors.append(f"{risk} left in public support file: {support_path}")
    return errors


def validate_public_page(
    href: str,
    expected_language: str,
    expected_alternates: dict[str, str],
    expected_title: str = "",
    sparse_tracked_paths: set[Path] | None = None,
    review: PublicReview | None = None,
) -> list[str]:
    errors: list[str] = []
    review_index = SITE_DIR / href
    if not review_index.exists():
        return [f"missing review index: {review_index}"]

    text = review_index.read_text(encoding="utf-8")
    errors.extend(validate_local_references(review_index, text, sparse_tracked_paths))
    try:
        validate_video_embed(text, review_index.parent, review, expected_language)
    except (OSError, ValueError) as error:
        errors.append(f"invalid video embed in {review_index}: {error}")

    if "data-missing-ref=" in text.lower():
        errors.append(f"data-missing-ref left in {review_index}")
    if "data-blocked-ref=" in text.lower():
        errors.append(f"data-blocked-ref left in {review_index}")
    if "data-local-ref=" in text.lower():
        errors.append(f"data-local-ref left in {review_index}")
    for risk in public_text_risks(text):
        errors.append(f"{risk} left in {review_index}")

    metadata = PageMetadataParser()
    metadata.feed(text)
    for link in metadata.hrefs:
        parts = urlsplit(html.unescape(link))
        if parts.scheme or parts.netloc or parts.path or not parts.fragment:
            continue
        fragment = unquote(parts.fragment)
        if fragment not in metadata.ids:
            errors.append(f"missing local fragment in {review_index}: #{fragment}")
    if metadata.html_lang != expected_language:
        errors.append(
            f"unexpected html lang in {review_index}: {metadata.html_lang!r} != {expected_language!r}"
        )
    if not metadata.has_hub_link:
        errors.append(f"missing review-hub link in {review_index}")
    if not metadata.has_authoring_disclosure:
        errors.append(f"missing authoring disclosure in {review_index}")
    else:
        errors.extend(validate_disclosure(review_index, text))
    if expected_title:
        observed_titles = {
            "title": metadata.title_text,
            "og:title": metadata.og_title,
            "h1": metadata.h1_text,
        }
        for label, observed in observed_titles.items():
            if observed != expected_title:
                errors.append(
                    f"title mismatch in {review_index} ({label}): "
                    f"{observed!r} != {expected_title!r}"
                )
    else:
        display_title = metadata.h1_text or metadata.title_text
        if not display_title:
            errors.append(f"missing display title in {review_index}")
        elif metadata.og_title != display_title:
            errors.append(
                f"title mismatch in {review_index} (og:title): "
                f"{metadata.og_title!r} != {display_title!r}"
            )
    if re.search(r"<td[^>]*>\s*\$\s*</td>", text, flags=re.IGNORECASE):
        errors.append(f"broken table cell containing only a dollar sign in {review_index}")

    expected_canonical = public_url_for_href(href)
    if len(metadata.canonical_urls) != 1 or metadata.canonical_urls[0] not in public_url_aliases(expected_canonical):
        errors.append(
            f"unexpected canonical in {review_index}: "
            f"{metadata.canonical_urls!r} != {[expected_canonical]!r}"
        )
    if expected_alternates:
        for language, expected_url in expected_alternates.items():
            if metadata.alternates.get(language) not in public_url_aliases(expected_url):
                errors.append(
                    f"unexpected hreflang {language} in {review_index}: "
                    f"{metadata.alternates.get(language)!r} != {expected_url!r}"
                )
        if expected_language not in metadata.current_languages:
            errors.append(f"missing visible current-language marker in {review_index}: {expected_language}")
        for language, expected_url in expected_alternates.items():
            if language in {"x-default", expected_language}:
                continue
            if metadata.language_links.get(language) not in public_url_aliases(expected_url):
                errors.append(
                    f"missing visible {language} language switch in {review_index}: {expected_url}"
                )
    return errors


def validate_manifest_disclosure(item: dict[str, object]) -> list[str]:
    errors: list[str] = []
    folder = str(item.get("folder") or "unknown review")
    disclosure = item.get("disclosure")
    if not isinstance(disclosure, dict):
        return [f"missing manifest disclosure: {folder}"]
    editor = disclosure.get("responsible_editor")
    ai_assistance = disclosure.get("ai_assistance")
    harness = disclosure.get("harness")
    verification = disclosure.get("verification")
    if not isinstance(editor, dict) or not any(
        str(editor.get(key) or "").strip() for key in ("name_ko", "name_en")
    ):
        errors.append(f"missing manifest responsible editor: {folder}")
    if not isinstance(ai_assistance, dict) or not any(
        str(ai_assistance.get(key) or "").strip() for key in ("system", "system_ko")
    ):
        errors.append(f"missing manifest AI system: {folder}")
    if (
        not isinstance(harness, dict)
        or not str(harness.get("name") or "").strip()
        or str(harness.get("methods") or "").strip() != EDITORIAL_METHODS_HREF
    ):
        errors.append(f"missing manifest harness/method link: {folder}")
    cutoff = str(verification.get("evidence_cutoff") or "") if isinstance(verification, dict) else ""
    try:
        date.fromisoformat(cutoff)
    except ValueError:
        errors.append(f"missing or invalid manifest evidence cutoff: {folder}")
    return errors


def validate_methods_page(sparse_tracked_paths: set[Path]) -> list[str]:
    methods_index = SITE_DIR / EDITORIAL_METHODS_HREF / "index.html"
    if not methods_index.exists():
        return [f"missing methods index: {methods_index}"]
    text = methods_index.read_text(encoding="utf-8")
    errors = validate_local_references(methods_index, text, sparse_tracked_paths)
    metadata = PageMetadataParser()
    metadata.feed(text)
    expected_canonical = f"{PUBLIC_BASE_URL}{EDITORIAL_METHODS_HREF}"
    if metadata.canonical_urls != [expected_canonical]:
        errors.append(
            f"unexpected canonical in {methods_index}: "
            f"{metadata.canonical_urls!r} != {[expected_canonical]!r}"
        )
    for risk in public_text_risks(text):
        errors.append(f"{risk} left in {methods_index}")
    return errors


def validate_public_site(manifest: list[dict[str, object]]) -> list[str]:
    errors: list[str] = []
    sparse_tracked_paths: set[Path] = set()
    sparse_listing = subprocess.run(
        ["git", "ls-files", "-t", "-z"],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if sparse_listing.returncode == 0:
        for raw_entry in sparse_listing.stdout.split(b"\0"):
            if not raw_entry.startswith(b"S "):
                continue
            relative_path = raw_entry[2:].decode("utf-8", errors="surrogateescape")
            sparse_tracked_paths.add((ROOT / relative_path).resolve())
    for item in manifest:
        registered_review = next((review for review in REVIEWS if review.folder == item.get("folder")), None)
        errors.extend(validate_manifest_disclosure(item))
        specs = page_specs(item)
        expected_alternates: dict[str, str] = {}
        if len(specs) > 1:
            expected_alternates = {
                language: public_url_for_href(href) for href, language in specs
            }
            expected_alternates["x-default"] = public_url_for_href(str(item["href"]))
        for href, language in specs:
            expected_title = str(item["title"]) if language == "ko" else ""
            errors.extend(
                validate_public_page(
                    href,
                    language,
                    expected_alternates,
                    expected_title,
                    sparse_tracked_paths,
                    registered_review,
                )
            )
            errors.extend(validate_public_support_files(
                (SITE_DIR / href).parent, review=registered_review, language=language,
            ))
    errors.extend(validate_methods_page(sparse_tracked_paths))
    errors.extend(validate_archive(SITE_DIR))
    archive_manifest = SITE_DIR / "archive-manifest.json"
    if archive_manifest.exists():
        for doc in json.loads(archive_manifest.read_text(encoding="utf-8"))["documents"]:
            if not doc.get("study_href"):
                continue
            study_root = SITE_DIR / doc["study_href"]
            study_index = study_root / "index.html"
            if study_index.exists():
                text = study_index.read_text(encoding="utf-8")
                errors.extend(validate_local_references(study_index, text, sparse_tracked_paths))
            for name in doc.get("study_assets", {}):
                path = study_root / name
                if path.is_file() and path.suffix in {".html", ".css", ".svg", ".json", ".py", ".txt"}:
                    errors.extend(f"{risk} left in lecture asset {name}" for risk in public_text_risks(path.read_text(encoding="utf-8")))
    for archive_page in (SITE_DIR / "archive/index.html", SITE_DIR / "archive/en/index.html",
                         SITE_DIR / "lectures/index.html", SITE_DIR / "lectures/en/index.html",
                         SITE_DIR / "briefings/index.html", SITE_DIR / "briefings/en/index.html"):
        if archive_page.exists():
            archive_text = archive_page.read_text(encoding="utf-8")
            errors.extend(validate_local_references(archive_page, archive_text, sparse_tracked_paths))
            errors.extend(f"{risk} left in {archive_page}" for risk in public_text_risks(archive_text))
    site_index = SITE_DIR / "index.html"
    if not site_index.exists():
        errors.append(f"missing site index: {site_index}")
        return errors
    index_text = site_index.read_text(encoding="utf-8")
    for risk in public_text_risks(index_text):
        errors.append(f"{risk} left in {site_index}")
    singleton_patterns = {
        "public metrics stylesheet": r"assets/public-metrics\.css",
        "favicon": r"favicon\.ico",
        "SVG favicon": r"ai-tech-review-icon\.svg",
        "apple-touch icon": r"apple-touch-icon\.png",
    }
    head_match = re.search(r"<head\b[^>]*>(.*?)</head>", index_text, flags=re.IGNORECASE | re.DOTALL)
    index_head = head_match.group(1) if head_match else index_text
    for label, pattern in singleton_patterns.items():
        count = len(re.findall(pattern, index_head, flags=re.IGNORECASE))
        if count != 1:
            errors.append(f"unexpected {label} count in {site_index}: {count}")
    metrics_script_count = len(re.findall(r"assets/public-metrics\.js", index_text, flags=re.IGNORECASE))
    metrics_config_count = len(re.findall(r"window\.AI_TECH_REVIEW_METRICS\s*=", index_text, flags=re.IGNORECASE))
    if metrics_script_count not in {0, 1} or metrics_config_count != metrics_script_count:
        errors.append(
            f"public metrics script/config must be absent together or appear once in {site_index}: "
            f"script={metrics_script_count}, config={metrics_config_count}"
        )
    for required in (
        f'<link rel="canonical" href="{HUB_PUBLIC_URL}">',
        f'<meta property="og:title" content="{SITE_NAME}">',
        '<meta name="twitter:card" content="summary_large_image">',
        'href="methods/"',
    ):
        if required not in index_text:
            errors.append(f"missing homepage metadata or methods link: {required}")
    english_index = SITE_DIR / "en/index.html"
    if not english_index.exists():
        errors.append("missing English homepage")
    else:
        english_text = english_index.read_text(encoding="utf-8")
        errors.extend(validate_local_references(english_index, english_text, sparse_tracked_paths))
        errors.extend(f"{risk} left in {english_index}" for risk in public_text_risks(english_text))
        for required in ('<html lang="en"', f'<link rel="canonical" href="{HUB_PUBLIC_URL}en/">', 'hreflang="ko"', 'hreflang="en"'):
            if required not in english_text:
                errors.append(f"missing English homepage metadata: {required}")
    return errors


def parse_with_search_options(parser: argparse.ArgumentParser, argv: Iterable[str] | None) -> argparse.Namespace:
    parser.add_argument("--search-profile", choices=("main-four-binary-v1", "main-four-binary-local-byte-v1"),
                        default="main-four-binary-v1", help="Search delivery profile (default %(default)s)")
    parser.add_argument("--indexed-search", action="store_true",
                        help="Build the on-demand search index with the main-four-binary-local-byte-v1 profile")
    args = parser.parse_args(argv)
    try:
        validate_search_options(args.search_profile, args.indexed_search)
    except ValueError as error:
        parser.error(str(error))
    return args


def validate_search_options(search_profile: str, indexed_search: bool) -> None:
    if type(indexed_search) is not bool:
        raise ValueError("indexed_search must be a boolean")
    if indexed_search and search_profile != "main-four-binary-local-byte-v1":
        raise ValueError("--indexed-search requires --search-profile main-four-binary-local-byte-v1")


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Publish the AI Tech Review static hub and registered review pages."
    )
    parser.add_argument(
        "--hub-only",
        action="store_true",
        help="Rebuild the hub and PDF archive while leaving published review files unchanged.",
    )
    parser.add_argument(
        "--review",
        action="append",
        default=[],
        metavar="SLUG",
        help=(
            "Publish only this registered review directory while preserving all other published "
            "review directories. May be repeated."
        ),
    )
    parser.add_argument("--preserve-existing", action="store_true",
                        help="Rebuild catalogs from registration sources; republish only new or explicitly selected reviews.")
    parser.add_argument("--revision", help="Exact Git revision stamped into the publication artifact")
    return parse_with_search_options(parser, argv)


def build_public_search(site: Path, args: argparse.Namespace) -> None:
    try:
        from .site_search import build_search
    except ImportError:
        from site_search import build_search
    if args.indexed_search:
        build_search(site, profile=args.search_profile, indexed=True)
    elif args.search_profile == "main-four-binary-v1":
        build_search(site)
    else:
        build_search(site, profile=args.search_profile)


def refresh_hub_summaries(manifest: list[dict[str, object]]) -> list[dict[str, object]]:
    """Use reviewed publishing copy even when rebuilding only the hub.

    Preserve publication dates, article revisions, assets and disclosures;
    editing a hub introduction does not republish the scientific article.
    """
    reviews = {review.folder: review for review in REVIEWS}
    return [{**item, "summary": reviews[str(item["folder"])].summary}
            if str(item.get("folder", "")) in reviews else dict(item)
            for item in manifest]


def refresh_registered_hub_metadata(manifest: list[dict[str, object]], selected_reviews: set[str]) -> list[dict[str, object]]:
    """Refresh safe display/search fields from the single registration source.

    Article identity, dates, assets and disclosures remain the published values.
    A title/translation change requires explicit article publication so that
    the linked article and the listing cannot silently contradict each other.
    """
    reviews = {review.folder: review for review in REVIEWS}
    result = []
    for item in manifest:
        folder = str(item.get("folder", ""))
        review = reviews.get(folder)
        if review is None:
            result.append(dict(item))
            continue
        if review.date != item.get("date"):
            raise ValueError("Original publication date must remain unchanged: " + folder)
        registered_languages = {translation.language for translation in review.translations}
        published_languages = {str(translation.get("language")) for translation in item.get("translations", [])}
        if (review.title != item.get("title") or registered_languages != published_languages) and folder not in selected_reviews:
            raise ValueError("Title or translation edits require an explicit article update: --review " + folder)
        result.append({**item, "title": review.title, "subtitle": review.subtitle,
                       "category": review.category, "tags": list(review.tags), "summary": review.summary})
    return result


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    if args.hub_only and args.review:
        print("[public-site:error] --hub-only cannot be combined with --review")
        return 2
    if args.hub_only and args.preserve_existing:
        print("[public-site:error] --hub-only cannot be combined with --preserve-existing")
        return 2
    if args.revision is not None and not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        print("[public-site:error] --revision must be the complete lowercase Git commit SHA")
        return 2
    selected_reviews = set(args.review)
    known_reviews = {review.folder: review for review in REVIEWS}
    unknown_reviews = sorted(selected_reviews - set(known_reviews))
    if unknown_reviews:
        for folder in unknown_reviews:
            print(f"[public-site:error] unknown review: {folder}")
        return 2

    preferred_category_order = load_existing_category_order() if selected_reviews or args.hub_only or args.preserve_existing else []
    existing_manifest = load_existing_manifest()
    if args.preserve_existing and set(existing_manifest) - set(known_reviews):
        print("[public-site:error] Published reviews are missing source registrations; restore their registrations before preparing a release")
        return 2
    if args.hub_only and not existing_manifest:
        print("[public-site:error] --hub-only requires an existing published review manifest")
        return 2
    restore_published_analytics()

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    REVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    copy_icon_assets()

    manifest: list[dict[str, object]] = list(existing_manifest.values()) if args.hub_only else []
    for review in (() if args.hub_only else REVIEWS):
        if args.preserve_existing and review.folder in existing_manifest and review.folder not in selected_reviews:
            manifest.append(dict(existing_manifest[review.folder]))
            continue
        if not selected_reviews or review.folder in selected_reviews:
            manifest.append(publish_review(review, existing_manifest.get(review.folder)))
            continue
        manifest.append(
            preserve_published_review(review, existing_manifest.get(review.folder))
        )
    manifest = (refresh_registered_hub_metadata(manifest, selected_reviews) if args.preserve_existing
                else refresh_hub_summaries(manifest))
    manifest.sort(key=lambda item: str(item["date"]), reverse=True)

    def decorate_archive(text: str, prefix: str) -> str:
        return inject_cloudflare_web_analytics(inject_public_metrics(inject_public_icons(text, prefix), prefix))

    documents = publish_archive(ROOT / "archive", SITE_DIR, PUBLIC_BASE_URL, decorate_archive)
    try:
        from .listing_images import build_listing_images
    except ImportError:
        from listing_images import build_listing_images
    build_listing_images(SITE_DIR, [str(item["thumbnail"]) for item in manifest if item.get("thumbnail")],
                         highlight_hrefs=[str(manifest[0]["thumbnail"])] if manifest and manifest[0].get("thumbnail") else [])
    try:
        from .listing_pagination import page_count, page_path, page_prefix
    except ImportError:
        from listing_pagination import page_count, page_path, page_prefix
    for language in ("ko", "en"):
        for page_number in range(1, page_count(len(manifest), "reviews") + 1):
            target = SITE_DIR / page_path("reviews", language, page_number)
            prefix = page_prefix("reviews", language, page_number)
            index_html = inject_public_icons(render_index(manifest, preferred_category_order, documents, language, page_number), prefix)
            index_html = inject_public_metrics(index_html, prefix)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(inject_cloudflare_web_analytics(index_html), encoding="utf-8")
    (SITE_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    (ASSETS_DIR / "site.css").write_text(SITE_CSS.strip() + "\n", encoding="utf-8")
    (ASSETS_DIR / "public-metrics.css").write_text(PUBLIC_METRICS_CSS.strip() + "\n", encoding="utf-8")
    (ASSETS_DIR / "public-metrics.js").write_text(PUBLIC_METRICS_JS.strip() + "\n", encoding="utf-8")
    (ASSETS_DIR / "site.js").write_text(SITE_JS.strip() + "\n", encoding="utf-8")
    (ASSETS_DIR / "hub-preferences.js").write_text(HUB_PREFERENCES_JS.strip() + "\n", encoding="utf-8")

    try:
        from .site_sitemap import build_sitemap, install_search_console_verification
    except ImportError:
        from site_sitemap import build_sitemap, install_search_console_verification
    for page in SITE_DIR.rglob("*.html"):
        if page.is_symlink():
            raise ValueError("Brand normalization cannot follow symlink HTML")
        original = page.read_bytes().decode("utf-8")
        normalized = normalize_brand_html(original)
        if normalized != original:
            page.write_bytes(normalized.encode("utf-8"))
    # Display normalization can change registered lecture HTML; refresh its
    # derived checksums before search validates the exact current bytes.
    refresh_registered_html_hashes(SITE_DIR)
    build_public_search(SITE_DIR, args)
    enrich_reader_engagement(SITE_DIR, revision=args.revision)
    build_sitemap(SITE_DIR)
    install_search_console_verification(SITE_DIR)
    validate_reader_artifact(SITE_DIR)

    errors = validate_public_site(manifest)
    if errors:
        for error in errors:
            print(f"[public-site:error] {error}")
        return 2

    print(f"[public-site] {SITE_DIR}")
    print(f"[public-site] reviews={len(manifest)}")
    print(f"[public-site] archive_documents={len(documents)}")
    for item in manifest:
        print(f"[review] {item['href']}")
    print("[public-site-check] ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
