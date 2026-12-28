"""Portable, explicit public search records and a small progressively enhanced UI.

Only public catalog metadata and headings/glossary terms from registered study
HTML are indexed. PDF bytes and private authoring sources are never discovered.
"""
from __future__ import annotations

try:
    from .site_brand import current_source_title
    from .site_search_wire import COVERAGE, MAX_WIRE_BYTES, decode_wire, encode_records_v3, decode_wire_v3
    from .site_search_gzip import canonical_json, decode_gzip_transport
    from .site_search_lzma import encode_lzma_transport, decode_lzma_transport
    from .site_search_binary import encode_binary_transport, decode_binary_transport
except ImportError:
    from site_brand import current_source_title
    from site_search_wire import COVERAGE, MAX_WIRE_BYTES, decode_wire, encode_records_v3, decode_wire_v3
    from site_search_gzip import canonical_json, decode_gzip_transport
    from site_search_lzma import encode_lzma_transport, decode_lzma_transport
    from site_search_binary import encode_binary_transport, decode_binary_transport

import argparse
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import shutil
if __package__:
    from . import site_search_index as indexed_search
else:
    import site_search_index as indexed_search
from urllib.parse import unquote, urlsplit

try:
    from .briefing_routes import BRIEFING_SERIES
except ImportError:
    from briefing_routes import BRIEFING_SERIES

try:
    from .hub_localization import localize_manifest
except ImportError:
    from hub_localization import localize_manifest

try:
    from . import site_search_local_profile as local_profile
except ImportError:
    import site_search_local_profile as local_profile

SOURCE = Path(__file__).parent / "public_assets"
ASSETS = ("site-search-v7.js", "site-search-runtime-v7.js", "site-search-v6.js", "site-search-runtime-v6.js", "site-search-v5.js", "site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "lzma-js-LICENSE.txt", "site-search.js", "site-search-v3.js", "site-search-v4.js", "site-search-gzip-v4.js", "site-search-gzip-worker-v4.js", "site-search-core.js", "site-search-wire.js", "site-search-wire-v3.js", "site-search.css", "minisearch.js", "minisearch-LICENSE.txt", "listing-pages.js")
SCOPES = ("all", "reviews", "lectures", "briefings", "books")
LEGACY_SOURCE = SOURCE.parents[1] / "publication/search-compatibility/v1-0fa2a07.json"
LEGACY_SHA256 = "3d8616f8fd622eeddf0a462ab1f4e06a74e497ab100b4f01c47832259271f5de"
LEGACY_REVISION = "0fa2a07b73ce4afee3e4f326768930286dd7eead"
V2_SOURCE = SOURCE.parents[1] / "publication/search-compatibility/v2-62b5c47e.json"
V2_SHA256 = "78d37acf1e14ca55a0b8d5214b42012147417afec88900e38980a92dc203e263"
V2_REVISION = "62b5c47e69d3cd4ffa87eda6dc80f549976f7ac0"
V3_SOURCE = SOURCE.parents[1] / "publication/search-compatibility/v3-d5b7c050.json"
V3_SHA256 = "dd742736d4fd1be1be3caba48418596ab04e26569c21826098a7e0f62b77e830"
V3_REVISION = "d5b7c0501c08fe8b2aa1869f853403164cca8bd7"
V4_SOURCE = SOURCE.parents[1] / "publication/search-compatibility/v4-7313d707.json"
V4_SHA256 = "14beda214acda2b56909d9e62f3f73c267768bc7bd4d894652d16839e2ef2294"
V4_REVISION = "7313d707f193938aa146a8a570763ea6ade90831"
V5_SOURCE = SOURCE.parents[1] / "publication/search-compatibility/v5-bfe6f297.json"
V5_SHA256 = "56b9f866efe0e8d04fb84c77bb27206640113d3f7b1d9b3cc9fe1dcb0e748f38"
V5_REVISION = "bfe6f297bfb1467d3aa72ef3fc45f341b94c1d39"
V6_SOURCE = Path(__file__).with_name("search-records-v6-legacy.json")
V6_SHA256 = "bbb1bb53e6288b04149ad701f2556a04d3158107a6452e38bf9f64375cb3eda5"
V6_REVISION = "5454b0797ed86d594db4026647f8205d368076d9"
FROZEN_ASSETS = {"site-search.js": "9a1a3260dca7f7e7211988e1f1cbd086f313078aa712438e0b528146ba798629",
                 "site-search-wire.js": "b500ec6d804102af7657b16de73b43d1c38e77e0ad00b97fc08e81381de33653",
                 "site-search-v3.js": "d1a7f24d9915669e8c52a1a141a67c1b29cebd099195a9d7ab86d13a6b9170a6",
                 "site-search-wire-v3.js": "4f7d6badb2ca897ab5a3455fa14709d52119fa9a343fff5c539e147ca05967f2",
                 "site-search-v4.js": "81a7028ad0dcacb408b7a34715ec381e9f222c2fa58207aee984bbd70fb1d8c2",
                 "site-search-gzip-v4.js": "e47e287e2ef85a25a07f285d51c599a934009fa6e4480d9e82609e674e59e0d6",
                 "site-search-gzip-worker-v4.js": "c7085f6dd086e8ad4fe59b8a037b2c2876a51f625a7fb5abed4867a83c7c8c2c",
                 "site-search-v5.js": "fbc38ef5947a163bd88dc7e29b0ffe8922705ed9078b7fb1c0d30cd08a17f9a1",
                 "site-search-lzma-v5.js": "2b9d2c3117ce86383a0d5705048875dae6308b2d0f671faf699c4a534e1c3cbb",
                 "site-search-lzma-worker-v5.js": "8181100f76b77b57389fa2f18d245423b83f3907127408ef7d1cfb91abc69690",
                 "site-search-lzma-byte-v5.js": "b1098880a9791f4e1826667d9a18bc2959391bc6e76920e1fa9510a28a4d29ee",
                 "site-search-v6.js": "444771984f7a6da2629ce3a32900a82480b6b09907c1886293e32d1acdd88499",
                 "site-search-runtime-v6.js": "ed75a491b375345c0f716ce74384e434cdc4e5918ca50abe3ad4831aaa531efa"}
DATA_FILES = ("search-records.json", "search-records-v2.json", "search-records-v3.json", "search-records-v4.json", "search-records-v5.json", "search-records-v6.json", "search-records-v7.bin")
LEGACY_METADATA = {"revision": LEGACY_REVISION, "sha256": LEGACY_SHA256, "records": 192,
                   "freshness": "cutover snapshot; reload current page for latest v7"}
V2_METADATA = {"revision": V2_REVISION, "sha256": V2_SHA256, "records": 206,
               "freshness": "cutover snapshot; reload current page for latest v7"}
V3_METADATA = {"revision": V3_REVISION, "sha256": V3_SHA256, "records": 217,
               "freshness": "cutover snapshot; reload current page for latest v7"}
V4_METADATA = {"revision": V4_REVISION, "sha256": V4_SHA256, "records": 229,
               "freshness": "cutover snapshot; reload current page for latest v7"}
V5_METADATA = {"revision": V5_REVISION, "sha256": V5_SHA256, "bytes": 108404, "records": 244,
               "freshness": "cutover snapshot; reload current page for latest v7"}
V6_METADATA = {"revision": V6_REVISION, "sha256": V6_SHA256, "bytes": 109688, "records": 247,
               "freshness": "cutover snapshot; reload current page for latest v7"}
INDEX_STAMP_KEYS = ("data-search-index", "data-search-index-version")
STAMP_KEYS = ("data-site-search", "data-search-version", "data-search-format", "data-search-wire-version",
              "data-search-codec-version", "data-search-v3-codec-version", "data-search-worker-version", "data-search-byte-decoder-version", "data-search-runtime-version", "data-search-wire-sha256", "data-search-runtime-profile", "data-search-profile")
DEFAULT_PROFILE = "main-four-binary-v1"
LOCAL_PROFILE = local_profile.PROFILE
V7_SOURCE = SOURCE.parents[1] / local_profile.SNAPSHOT
V7_SHA256 = local_profile.V7_SHA256
V7_REVISION = local_profile.V7_REVISION
V7_METADATA = dict(local_profile.V7_METADATA)


def search_layout(profile=DEFAULT_PROFILE) -> dict:
    """Explicit delivery selection; protocol7 and the default remain unchanged."""
    if type(profile) is not str or profile not in {DEFAULT_PROFILE, LOCAL_PROFILE}:
        raise ValueError("Unknown search runtime profile")
    selected = profile == LOCAL_PROFILE
    return {"profile": profile,
            "assets": (*ASSETS, *local_profile.PUBLIC_ASSETS) if selected else ASSETS,
            "data": (*DATA_FILES, local_profile.PACKET) if selected else DATA_FILES,
            "current": local_profile.PACKET if selected else "search-records-v7.bin",
            "controller": local_profile.CONTROLLER if selected else "site-search-v7.js",
            "runtime": local_profile.RUNTIME if selected else "site-search-runtime-v7.js",
            "binary": local_profile.BINARY if selected else "site-search-binary-v7.js",
            "worker": local_profile.WORKER if selected else "site-search-lzma-worker-v5.js",
            "byte": local_profile.BYTE if selected else "site-search-lzma-byte-v5.js",
            "binary_paths": ("assets/search-records-v7.bin", "assets/" + local_profile.PACKET) if selected else ("assets/search-records-v7.bin",)}


def _manifest_layout(manifest) -> dict:
    if not isinstance(manifest, dict):
        raise ValueError("Search manifest must be an object")
    layout = search_layout(manifest.get("runtime_profile"))
    keys = {"version", "runtime_profile", "minisearch", "records", "legacy", "frozen_v2", "frozen_v3", "frozen_v4", "frozen_v5", "frozen_v6", "files"}
    if layout["profile"] == LOCAL_PROFILE:
        keys.add("frozen_v7")
        if "static_index" in manifest:
            keys.add("static_index")
    if (set(manifest) != keys or type(manifest.get("version")) is not int or manifest["version"] != 7
            or manifest.get("minisearch") != "7.2.0" or type(manifest.get("records")) is not int
            or not 0 <= manifest["records"] <= 10_000 or type(manifest.get("files")) is not dict
            or set(manifest["files"]) != set((*layout["assets"], *layout["data"]))
            or any(type(value) is not str or not re.fullmatch(r"[a-f0-9]{64}", value) for value in manifest["files"].values())
            or (layout["profile"] == LOCAL_PROFILE and not local_profile.typed_equal(manifest.get("frozen_v7"), V7_METADATA))):
        raise ValueError("Search asset allowlist/profile metadata differs")
    return layout


def frozen_v7_raw() -> bytes:
    return local_profile.frozen_v7_raw(SOURCE.parents[1])


def legacy_raw() -> bytes:
    if LEGACY_SOURCE.is_symlink() or LEGACY_SOURCE.parent.is_symlink():
        raise ValueError("Invalid legacy search snapshot")
    with LEGACY_SOURCE.open("rb") as handle:
        raw = handle.read(2 * 1024 * 1024 + 1)
    if hashlib.sha256(raw).hexdigest() != LEGACY_SHA256:
        raise ValueError("Legacy search snapshot differs from cutover pin")
    return raw


def frozen_v2_raw() -> bytes:
    if V2_SOURCE.is_symlink() or V2_SOURCE.parent.is_symlink():
        raise ValueError("Invalid v2 search snapshot")
    with V2_SOURCE.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) > MAX_WIRE_BYTES or hashlib.sha256(raw).hexdigest() != V2_SHA256:
        raise ValueError("V2 search snapshot differs from cutover pin")
    return raw


def frozen_v3_raw() -> bytes:
    if V3_SOURCE.is_symlink() or V3_SOURCE.parent.is_symlink():
        raise ValueError("Invalid v3 search snapshot")
    with V3_SOURCE.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) > MAX_WIRE_BYTES or hashlib.sha256(raw).hexdigest() != V3_SHA256:
        raise ValueError("V3 search snapshot differs from cutover pin")
    return raw


def frozen_v4_raw() -> bytes:
    if V4_SOURCE.is_symlink() or V4_SOURCE.parent.is_symlink():
        raise ValueError("Invalid v4 search snapshot")
    with V4_SOURCE.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) > MAX_WIRE_BYTES or hashlib.sha256(raw).hexdigest() != V4_SHA256:
        raise ValueError("V4 search snapshot differs from cutover pin")
    return raw


def frozen_v5_raw() -> bytes:
    if V5_SOURCE.is_symlink() or V5_SOURCE.parent.is_symlink():
        raise ValueError("Invalid v5 search snapshot")
    with V5_SOURCE.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) != V5_METADATA["bytes"] or hashlib.sha256(raw).hexdigest() != V5_SHA256:
        raise ValueError("V5 search snapshot differs from cutover pin")
    return raw


def frozen_v6_raw() -> bytes:
    if V6_SOURCE.is_symlink() or V6_SOURCE.parent.is_symlink():
        raise ValueError("Invalid v6 search snapshot")
    with V6_SOURCE.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) != V6_METADATA["bytes"] or hashlib.sha256(raw).hexdigest() != V6_SHA256:
        raise ValueError("V6 search snapshot differs from cutover pin")
    return raw


def validate_runtime_bundle() -> None:
    try:
        from .build_search_runtime_v7 import build_bundle_bytes, validate_bundle
    except ImportError:
        from build_search_runtime_v7 import build_bundle_bytes, validate_bundle
    errors = validate_bundle(repo_root=SOURCE.parents[1])
    if errors or (SOURCE / "site-search-runtime-v7.js").read_bytes() != build_bundle_bytes(repo_root=SOURCE.parents[1]):
        raise ValueError("Search runtime bundle differs from its exact component/source binding")


def search_entry_points(root: Path) -> set[str]:
    paths = {"index.html", "en/index.html", "archive/index.html", "archive/en/index.html", "lectures/index.html", "lectures/en/index.html", "briefings/index.html", "briefings/en/index.html"}
    for pattern in ("page/[0-9]*/index.html", "en/page/[0-9]*/index.html", "archive/page/[0-9]*/index.html", "archive/en/page/[0-9]*/index.html", "briefings/page/[0-9]*/index.html", "briefings/en/page/[0-9]*/index.html"):
        paths.update(path.relative_to(root).as_posix() for path in root.glob(pattern))
    return paths


class SearchForms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.duplicate_versions = False
        self.loaders = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            sources = [source for key, source in attrs if key == "src"]
            if any(re.fullmatch(r"site-search(?:-v[0-9]+(?:-local)?)?\.js",
                   posixpath.basename(unquote(urlsplit(source or "").path)).lower()) for source in sources):
                self.loaders.extend(sources)
        if tag == "form" and any(key == "data-site-search" for key, _ in attrs):
            names = [key for key, _ in attrs]
            self.duplicate_versions |= any(names.count(key) > 1 for key in STAMP_KEYS + INDEX_STAMP_KEYS)
            self.forms.append(dict(attrs))


def version(name: str) -> str:
    if name == local_profile.BYTE:
        # This logical output is derived/verified before profile build/validation.
        return local_profile.OUTPUT_SHA256[name][:12]
    return hashlib.sha256((SOURCE / name).read_bytes()).hexdigest()[:12]


def search_head(prefix: str = "") -> str:
    return f'<link rel="stylesheet" href="{prefix}assets/site-search.css?v={version("site-search.css")}">'


def search_script(prefix: str = "") -> str:
    return f'<script src="{prefix}assets/site-search-v7.js?v={version("site-search-v7.js")}" defer></script>'


def _current_loader(source: str, entrypoint: str, profile=DEFAULT_PROFILE, indexed=False) -> bool:
    loader = indexed_search.CONTROLLER if indexed else search_layout(profile)["controller"]
    parsed = urlsplit(source)
    if (parsed.scheme or parsed.netloc or parsed.fragment or parsed.path.startswith("/")
            or "\\" in parsed.path or "%" in parsed.path
            or parsed.query != "v=" + version(loader)):
        return False
    target = posixpath.normpath(posixpath.join(posixpath.dirname(entrypoint), parsed.path))
    return target == "assets/" + loader


def search_form(prefix: str = "", language: str = "ko", scope: str = "all") -> str:
    en = language == "en"
    if scope not in SCOPES:
        raise ValueError("Unknown search scope")
    labels = ("All", "Reviews", "Lectures", "Briefings", "Books") if en else ("전체", "리뷰", "렉처", "브리핑", "외부 서적")
    options = "".join(f'<option value="{key}"{" selected" if key == scope else ""}>{label}</option>' for key, label in zip(SCOPES, labels))
    return f'''<form class="site-search" role="search" data-site-search data-root="{prefix}" data-default-scope="{scope}" data-engine-version="{version('minisearch.js')}" data-core-version="{version('site-search-core.js')}" action="{prefix}{'en/' if en else ''}" method="get">
      <label class="site-search-scope"><span class="sr-only">{'Search section' if en else '검색 범위'}</span><select name="scope" aria-label="{'Search section' if en else '검색 범위'}">{options}</select></label>
      <div class="site-search-field"><label class="sr-only" for="site-search-input">{'Search titles and topics' if en else '제목·주제 검색'}</label><input id="site-search-input" name="q" type="search" placeholder="{'Search titles or topics' if en else '제목·주제 검색'}" autocomplete="off" maxlength="180" aria-controls="site-search-results"><button type="submit" aria-label="{'Search' if en else '검색'}" title="{'Search' if en else '검색'}"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/></svg></button></div>
    </form>'''


def search_results(language: str = "ko") -> str:
    en = language == "en"
    return f'''<section class="site-search-results" id="site-search-results" data-site-search-results hidden aria-labelledby="site-search-heading">
      <div class="site-search-heading"><h2 id="site-search-heading">{'Search results' if en else '검색 결과'}</h2><button type="button" data-search-clear>{'Clear search' if en else '검색 지우기'}</button></div>
      <p data-search-status role="status" aria-live="polite"></p><div data-search-list></div><button type="button" data-search-more hidden>{'Show more' if en else '더 보기'}</button>
    </section>'''


def _public_file(root: Path, href: str) -> Path:
    parsed = urlsplit(href)
    path = unquote(parsed.path)
    if parsed.scheme or parsed.netloc or path.startswith("/") or "\\" in path or any(p in {"..", "."} for p in path.split("/")) or "%" in path:
        raise ValueError("Search source must use a relative public path")
    candidate = root / path
    if candidate.is_dir():
        candidate /= "index.html"
    if not candidate.resolve().is_relative_to(root.resolve()) or candidate.is_symlink():
        raise ValueError("Search source must remain inside public output")
    if any(parent.is_symlink() for parent in candidate.parents if parent != root and root in parent.parents):
        raise ValueError("Symlinked search source")
    return candidate


class StudyHeadings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = None
        self.headings = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "svg", "nav", "header", "footer"}:
            self.skip += 1
        if not self.skip and tag in {"h1", "h2", "h3", "h4", "dt"}:
            self.heading = [tag, attrs.get("id", ""), []]

    def handle_endtag(self, tag):
        if tag in {"script", "style", "svg", "nav", "header", "footer"} and self.skip:
            self.skip -= 1
        if self.heading and tag == self.heading[0]:
            title = " ".join("".join(self.heading[2]).split())
            if title:
                self.headings.append((self.heading[1], title[:240]))
            self.heading = None

    def handle_data(self, text):
        if not self.skip and self.heading:
            self.heading[2].append(text)


def _read_json(path: Path, fallback):
    if not path.exists():
        return fallback
    if path.is_symlink():
        raise ValueError("Symlinked search catalog")
    return json.loads(path.read_text(encoding="utf-8"))


def _read_wire(root: Path, name="search-records-v7.bin"):
    path = _public_file(root, "assets/" + name)
    with path.open("rb") as handle:
        raw = handle.read(MAX_WIRE_BYTES + 1)
    if len(raw) > MAX_WIRE_BYTES:
        raise ValueError("Search wire exceeds raw byte limit")
    if name in {"search-records-v7.bin", local_profile.PACKET}:
        return None, raw
    def nonfinite(_value):
        raise ValueError("Nonfinite search wire JSON")
    return json.loads(raw.decode("utf-8"), parse_constant=nonfinite), raw


def build_records(site_dir: Path) -> list[dict]:
    root = Path(site_dir)
    reviews = _read_json(root / "manifest.json", [])
    archive = _read_json(root / "archive-manifest.json", {"documents": [], "external_resources": []})
    records = []
    review_titles = {re.sub(r"\s+", " ", str(item["title"])).strip().casefold() for item in reviews}
    english_items = {item["folder"]: item for item in localize_manifest(reviews, root, "en")}
    for item in reviews:
        english = english_items[item["folder"]]
        available = english.get("english_available") is True
        titles = item["title"] + (" " + english["title"] if available else "")
        text = " ".join(str(item.get(key, "")) for key in ("subtitle", "summary"))
        if available:
            text += " " + english.get("subtitle", "") + " " + english.get("summary", "")
            review_titles.add(re.sub(r"\s+", " ", english["title"]).strip().casefold())
        records.append({"id": item["folder"], "scope": "reviews", "title": item["title"], "title_en": english["title"] if available else "", "url": item["href"], "url_en": english.get("english_href", "") if available else "", "date": item["date"], "titles": titles, "topics": " ".join([item.get("category", ""), *item.get("tags", [])]), "summary": item.get("summary", ""), "summary_en": english.get("summary", "") if available else "", "text": text, "headings": ""})
    try:
        from .archive_documents import project_briefing_documents
    except ImportError:
        from archive_documents import project_briefing_documents
    documents = project_briefing_documents(archive.get("documents", []))
    grouped_units = {unit["document_id"]: item["id"] for item in documents for unit in item.get("study_series", {}).get("units", []) if unit["document_id"] != item["id"]}
    translations = {item["translation_of"]: item for item in documents
                    if item.get("translation_of") and item["series"] == "lecture-notes"}
    for item in documents + archive.get("external_resources", []):
        series = item["series"]
        if item["id"] in grouped_units or item.get("translation_of"):
            continue
        if series == "article" and re.sub(r"\s+", " ", item["title"]).strip().casefold() in review_titles:
            continue
        scope = "lectures" if series == "lecture-notes" else "books" if series == "external-book" else "briefings" if series in BRIEFING_SERIES else "reviews"
        href = item.get("book_url") if scope == "books" else item.get("editorial_href") or item.get("study_href") or item["href"]
        headings = ""
        if scope == "lectures" and item.get("study_href"):
            path = _public_file(root, item["study_href"])
            if path.exists():
                parser = StudyHeadings()
                parser.feed(path.read_text(encoding="utf-8"))
                manifest_path = path.parent / "chapter-manifest.json"
                if manifest_path.exists():
                    manifest = _read_json(manifest_path, {})
                    pages = manifest.get("pages")
                    if manifest.get("version") != 1 or manifest.get("course_href") != item["study_href"] or not isinstance(pages, list) or not 1 <= len(pages) <= 500:
                        raise ValueError("Invalid public lecture chapter manifest")
                    approved = item.get("study_assets", {})
                    if approved.get("chapter-manifest.json") != hashlib.sha256(manifest_path.read_bytes()).hexdigest():
                        raise ValueError("Unregistered lecture chapter manifest")
                    seen_pages = set()
                    for page in pages:
                        leaf_href = page.get("href", "")
                        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.html", leaf_href) or leaf_href in seen_pages:
                            raise ValueError("Invalid lecture chapter search source")
                        seen_pages.add(leaf_href)
                        leaf = _public_file(root, item["study_href"] + leaf_href)
                        if not leaf.is_file() or approved.get(leaf_href) != hashlib.sha256(leaf.read_bytes()).hexdigest():
                            raise ValueError("Unregistered or changed lecture chapter")
                        parser.feed(leaf.read_text(encoding="utf-8"))
                # Every chapter repeats its course sidebar. Deduplicate before
                # the size cap so repeated navigation cannot displace glossary
                # terms at the end of the original course.
                headings = " ".join(dict.fromkeys(title for _, title in parser.headings))[:20000]
        grouped = item.get("study_series", {})
        if grouped:
            headings += " " + " ".join(" ".join(str(unit.get(key, "")) for key in ("number", "title", "title_en", "summary", "summary_en")) for unit in grouped.get("units", []))
        title, title_en = grouped.get("title", item["title"]), grouped.get("title_en", item.get("title_en", ""))
        summary, summary_en = grouped.get("summary", item["summary"]), grouped.get("summary_en", item.get("summary_en", ""))
        href_en = item.get("editorial_en_href") or item.get("study_en_href", "")
        date = item["date"]
        tags = item.get("tags", [])
        translation = translations.get(item["id"])
        if translation:
            editions = {edition["language"]: edition for edition in (item, translation)}
            title, title_en = editions["ko"]["title"], editions["en"]["title"]
            summary, summary_en = editions["ko"]["summary"], editions["en"]["summary"]
            if item.get("study_href"):
                href = item["study_href"]
                href_en = href + "en/"
            else:
                href = "lectures/#" + item["id"]
                href_en = "lectures/en/#" + item["id"]
            date = max(date, translation["date"])
            tags = list(dict.fromkeys(tags + translation.get("tags", [])))
        records.append({"id": item["id"], "scope": scope, "title": title, "title_en": title_en, "url": href, "url_en": href_en, "date": date, "titles": title + " " + title_en, "topics": " ".join(tags) + " " + item.get("author", ""), "summary": summary, "summary_en": summary_en, "text": summary + " " + summary_en + " " + current_source_title(item.get("source_title", "")), "headings": headings})
    seen = set()
    for record in records:
        if record["id"] in seen:
            raise ValueError(f'Duplicate search publication ID: {record["id"]}')
        seen.add(record["id"])
        if record["scope"] != "books" and not _public_file(root, record["url"]).is_file():
            raise ValueError(f'Search destination missing: {record["id"]}')
        if record["scope"] == "books" and not record["url"].startswith("https://"):
            raise ValueError("External books must use HTTPS")
    # Group similar metadata to improve transfer compression; the search core
    # independently ranks results and orders date/empty-query browsing.
    return sorted(records, key=lambda item: (item["scope"], item["date"], item["id"]), reverse=True)


def build_search(site_dir: Path, profile=DEFAULT_PROFILE, *, indexed=False) -> dict:
    root = Path(site_dir)
    layout = search_layout(profile)
    assets = root / "assets"
    if assets.is_symlink():
        raise ValueError("Symlinked search assets directory")
    assets.mkdir(exist_ok=True, parents=True)
    # Downgrading an S seed would silently make the frozen original7 URL live
    # again. Such rollback requires separate continuity/cutover evidence.
    manifest_path = assets / "search-assets.json"
    if manifest_path.is_symlink():
        raise ValueError("Symlinked search manifest")
    if profile == DEFAULT_PROFILE:
        prior = _read_json(manifest_path, {})
        if (isinstance(prior, dict) and prior.get("runtime_profile") == LOCAL_PROFILE
                or any((assets / name).exists() for name in (*local_profile.PUBLIC_ASSETS, local_profile.PACKET))):
            raise ValueError("Cannot downgrade a local-profile search seed to the default live7 path")
    # A seeded rebuild must never turn an already frozen URL back into a live one.
    indexed = indexed or (assets / indexed_search.DIRECTORY).exists()
    if indexed and profile != LOCAL_PROFILE:
        raise ValueError("Static index requires the local7 compatibility assets")
    records = build_records(root)
    legacy = legacy_raw()
    frozen_v2 = frozen_v2_raw()
    frozen_v3 = frozen_v3_raw()
    frozen_v4 = frozen_v4_raw()
    frozen_v5 = frozen_v5_raw()
    frozen_v6 = frozen_v6_raw()
    validate_runtime_bundle()
    local_assets = local_profile.profile_assets(SOURCE.parents[1]) if profile == LOCAL_PROFILE else {}
    frozen_v7 = frozen_v7_raw() if profile == LOCAL_PROFILE else None
    for name, checksum in FROZEN_ASSETS.items():
        if hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() != checksum:
            raise ValueError("Frozen search asset differs from cutover pin")
    if indexed:
        raw = indexed_search.snapshot()
        index = indexed_search.materialize(assets, records, write=True)
        layout["controller"] = indexed_search.CONTROLLER
    else:
        raw = encode_binary_transport(canonical_json(encode_records_v3(records)))
    for name in (*layout["assets"], *layout["data"], "search-assets.json"):
        destination = assets / name
        if destination.is_symlink() or (destination.exists() and not destination.is_file()):
            raise ValueError("Search assets must be regular files")
    for name in layout["assets"]:
        if name in local_assets:
            (assets / name).write_bytes(local_assets[name])
        else:
            shutil.copyfile(SOURCE / name, assets / name)
    (assets / "search-records.json").write_bytes(legacy)
    (assets / "search-records-v2.json").write_bytes(frozen_v2)
    (assets / "search-records-v3.json").write_bytes(frozen_v3)
    (assets / "search-records-v4.json").write_bytes(frozen_v4)
    (assets / "search-records-v5.json").write_bytes(frozen_v5)
    (assets / "search-records-v6.json").write_bytes(frozen_v6)
    (assets / "search-records-v7.bin").write_bytes(frozen_v7 if frozen_v7 is not None else raw)
    if profile == LOCAL_PROFILE:
        (assets / local_profile.PACKET).write_bytes(raw)
    records_sha = hashlib.sha256(raw).hexdigest()
    records_version = records_sha[:12]
    # Version the catalog URL in each generated entry point. The same revision
    # always fetches the same catalog, while new posts cannot reuse old JSON.
    for relative in sorted(search_entry_points(root)):
        page = _public_file(root, relative)
        if page.is_file():
            if page.is_symlink():
                raise ValueError("Symlinked search entry point")
            text = page.read_text(encoding="utf-8")
            def stamp(match):
                tag = re.sub(r'''\sdata-search-(?:index|index-version|version|format|wire-version|codec-version|v3-codec-version|worker-version|byte-decoder-version|runtime-version|runtime-profile|profile|wire-sha256)=(?:"[^"]*"|'[^']*'|[^\s>]+)''', "", match.group(0), flags=re.I)
                return tag[:-1] + (f' data-search-version="{LEGACY_SHA256[:12]}" data-search-format="7" data-search-wire-version="{records_version}"'
                                   f' data-search-runtime-version="{version(layout["runtime"])}" data-search-codec-version="{version(layout["binary"])}" data-search-v3-codec-version="{version("site-search-wire-v3.js")}"'
                                   f' data-search-worker-version="{version(layout["worker"])}" data-search-byte-decoder-version="{version(layout["byte"])}" data-search-wire-sha256="{records_sha}"'
                                   + (f' data-search-runtime-profile="{profile}"' if profile == LOCAL_PROFILE else "")
                                   + (f' data-search-index="{index["catalog"]}" data-search-index-version="{version(indexed_search.ENGINE)}"' if indexed else "") + ">")
            changed = re.sub(r'<form\b[^>]*\bdata-site-search(?=\s|>)[^>]*>', stamp, text)
            changed = re.sub(r'''(?P<prefix><script\b[^>]*\bsrc=(?P<quote>["'])[^"']*?assets/)site-search(?:-v[345678](?:-local)?)?\.js\?v=[a-f0-9]{12}(?P=quote)''',
                             lambda match: match["prefix"] + layout["controller"] + "?v=" + version(layout["controller"]) + match["quote"], changed, flags=re.I)
            if changed != text:
                page.write_text(changed, encoding="utf-8")
    manifest = {"version": 7, "runtime_profile": profile, "minisearch": "7.2.0", "records": len(records),
                "legacy": dict(LEGACY_METADATA), "frozen_v2": dict(V2_METADATA), "frozen_v3": dict(V3_METADATA), "frozen_v4": dict(V4_METADATA), "frozen_v5": dict(V5_METADATA), "frozen_v6": dict(V6_METADATA),
                "files": {name: hashlib.sha256((assets / name).read_bytes()).hexdigest() for name in (*layout["assets"], *layout["data"])}}
    if profile == LOCAL_PROFILE:
        manifest["frozen_v7"] = dict(V7_METADATA)
    if indexed:
        manifest["static_index"] = index
    (assets / "search-assets.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _validate_profile_inventory(root: Path, layout: dict) -> None:
    if root.is_symlink() or (root / "assets").is_symlink():
        raise ValueError("Symlinked search output root")
    allowed = set(layout["binary_paths"])
    binaries = set()
    for path in root.rglob("*"):
        if path.suffix.lower() == ".bin":
            if path.is_symlink() or not path.is_file():
                raise ValueError("Invalid search binary path")
            binaries.add(path.relative_to(root).as_posix())
    if binaries != allowed:
        raise ValueError("Search binary path allowlist differs")
    if layout["profile"] == DEFAULT_PROFILE and any((root / "assets" / name).exists()
            for name in (*local_profile.PUBLIC_ASSETS, local_profile.PACKET)):
        raise ValueError("Mixed default/local search profile assets")


def _validate_search_result(site_dir: Path) -> dict:
    root = Path(site_dir)
    path = root / "assets/search-assets.json"
    failure = lambda errors: {"errors": errors, "profile": None, "binary_paths": (), "root_binding": None, "manifest_sha256": None}
    if not path.exists():
        return failure(["missing search asset manifest"])
    errors = []
    try:
        manifest_path = _public_file(root, "assets/search-assets.json")
        with manifest_path.open("rb") as stream:
            manifest_raw = stream.read(1024 * 1024 + 1)
        if len(manifest_raw) > 1024 * 1024:
            raise ValueError("Search manifest exceeds limit")
        def unique(pairs):
            value = {}
            for key, item in pairs:
                if key in value:
                    raise ValueError("Duplicate search manifest key")
                value[key] = item
            return value
        def nonfinite(_value):
            raise ValueError("Nonfinite search manifest value")
        manifest = json.loads(manifest_raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite)
        layout = _manifest_layout(manifest)
        _validate_profile_inventory(root, layout)
        validate_runtime_bundle()
        local_assets = local_profile.profile_assets(SOURCE.parents[1]) if layout["profile"] == LOCAL_PROFILE else {}
        data = {name: _read_wire(root, name) for name in layout["data"]}
        current_name = layout["current"]
        _envelope, wire_raw = data[current_name]
        for name, checksum in manifest["files"].items():
            target = _public_file(root, "assets/" + name)
            observed = data[name][1] if name in data else target.read_bytes()
            if not target.is_file() or hashlib.sha256(observed).hexdigest() != checksum:
                errors.append(f"search asset missing or changed: {name}")
            elif name in layout["assets"] and target.read_bytes() != (local_assets[name] if name in local_assets else (SOURCE / name).read_bytes()):
                errors.append(f"search asset differs from source: {name}")
            if name in FROZEN_ASSETS and checksum != FROZEN_ASSETS[name]:
                errors.append(f"frozen search asset differs from cutover pin: {name}")
        if errors:
            return failure(errors)
        expected = build_records(root)
        if data["search-records.json"][1] != legacy_raw() or manifest.get("legacy") != LEGACY_METADATA:
            errors.append("legacy search snapshot differs from cutover pin")
        frozen_wire, frozen_raw = data["search-records-v2.json"]
        if frozen_raw != frozen_v2_raw() or manifest.get("frozen_v2") != V2_METADATA or len(decode_wire(frozen_wire)["records"]) != 206:
            errors.append("v2 search snapshot differs from cutover pin")
        frozen_wire_v3, frozen_raw_v3 = data["search-records-v3.json"]
        if (frozen_raw_v3 != frozen_v3_raw() or manifest.get("frozen_v3") != V3_METADATA
                or len(decode_wire_v3(frozen_wire_v3)["records"]) != 217):
            errors.append("v3 search snapshot differs from cutover pin")
        frozen_v4, frozen_raw_v4 = data["search-records-v4.json"]
        if (frozen_raw_v4 != frozen_v4_raw() or manifest.get("frozen_v4") != V4_METADATA
                or len(decode_wire_v3(json.loads(decode_gzip_transport(frozen_raw_v4)))["records"]) != 229):
            errors.append("v4 search snapshot differs from cutover pin")
        frozen_raw_v5 = data["search-records-v5.json"][1]
        if (frozen_raw_v5 != frozen_v5_raw() or manifest.get("frozen_v5") != V5_METADATA
                or len(decode_wire_v3(json.loads(decode_lzma_transport(frozen_raw_v5)))["records"]) != 244):
            errors.append("v5 search snapshot differs from cutover pin")
        frozen_raw_v6 = data["search-records-v6.json"][1]
        if (frozen_raw_v6 != frozen_v6_raw() or manifest.get("frozen_v6") != V6_METADATA
                or len(decode_wire_v3(json.loads(decode_lzma_transport(frozen_raw_v6, version=6)))["records"]) != 247):
            errors.append("v6 search snapshot differs from cutover pin")
        if layout["profile"] == LOCAL_PROFILE:
            frozen_packet = data["search-records-v7.bin"][1]
            if frozen_packet != frozen_v7_raw():
                errors.append("v7 search snapshot differs from cutover pin")
            else:
                frozen_raw = decode_binary_transport(frozen_packet)
                frozen = decode_wire_v3(json.loads(frozen_raw))
                if (len(frozen_raw) != V7_METADATA["raw_bytes"]
                        or hashlib.sha256(frozen_raw).hexdigest() != V7_METADATA["raw_sha256"]
                        or len(frozen["records"]) != V7_METADATA["records"]
                        or frozen.get("coverage") != COVERAGE):
                    errors.append("v7 search snapshot differs from cutover records/raw pin")
        actual = decode_wire_v3(json.loads(decode_binary_transport(wire_raw)))
        indexed = "static_index" in manifest
        if indexed:
            if (wire_raw != indexed_search.snapshot() or len(actual["records"]) != indexed_search.CUTOVER["records"]
                    or manifest["records"] != len(expected)
                    or not local_profile.typed_equal(manifest["static_index"], indexed_search.materialize(root / "assets", expected))):
                errors.append("Static search catalog or compatibility snapshot differs")
        elif any((root / "assets" / name).exists() or (root / "assets" / name).is_symlink()
                 for name in (indexed_search.DIRECTORY, indexed_search.ENGINE, indexed_search.CONTROLLER)):
            errors.append("Undeclared static search index")
        elif actual != {"version": 1, "coverage": COVERAGE, "records": expected} or manifest.get("records") != len(expected):
            errors.append("search records do not match public catalogs")
        stamps = {"data-search-format": "7", "data-search-version": LEGACY_SHA256[:12],
                  "data-search-wire-version": manifest["files"][current_name][:12],
                  "data-search-codec-version": version(layout["binary"]),
                  "data-search-v3-codec-version": version("site-search-wire-v3.js"),
                  "data-search-worker-version": version(layout["worker"]),
                  "data-search-byte-decoder-version": version(layout["byte"]),
                  "data-search-wire-sha256": manifest["files"][current_name]}
        stamps["data-search-runtime-version"] = manifest["files"][layout["runtime"]][:12]
        if layout["profile"] == LOCAL_PROFILE:
            stamps["data-search-runtime-profile"] = LOCAL_PROFILE
        if indexed:
            stamps["data-search-index"] = manifest["static_index"]["catalog"]
            stamps["data-search-index-version"] = version(indexed_search.ENGINE)
        for relative in sorted(search_entry_points(root)):
            page = _public_file(root, relative)
            if not page.is_file():
                continue
            parser = SearchForms()
            parser.feed(page.read_text(encoding="utf-8"))
            if (parser.duplicate_versions or not parser.forms
                    or any(any(form.get(key) != value for key, value in stamps.items()) or "data-search-profile" in form
                           or (not indexed and ("data-search-index" in form or "data-search-index-version" in form))
                           or (layout["profile"] == DEFAULT_PROFILE and "data-search-runtime-profile" in form) for form in parser.forms)):
                errors.append("search form transport/version differs: " + relative)
            if len(parser.loaders) != 1 or not _current_loader(parser.loaders[0], relative, layout["profile"], indexed):
                errors.append("search loader transport/version differs: " + relative)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        errors.append("invalid search output: " + (type(exc).__name__ if isinstance(exc, OSError) else str(exc)))
    if errors:
        return failure(errors)
    try:
        if manifest_path.read_bytes() != manifest_raw:
            return failure(["search manifest changed during validation"])
    except OSError:
        return failure(["search manifest disappeared during validation"])
    return {"errors": [], "profile": layout["profile"], "binary_paths": layout["binary_paths"],
            "root_binding": hashlib.sha256(str(root.resolve()).encode("utf-8")).hexdigest(),
            "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest()}


def validate_search_bundle(site_dir: Path) -> dict:
    """One real native validation; closed paths are exposed only after success.

    Opaque root/manifest hashes bind the result to this examined artifact snapshot,
    not to a producer identity or a later mutable directory state.
    """
    return _validate_search_result(site_dir)


def validate_search(site_dir: Path) -> list[str]:
    """Preserve the existing errors-list API without decoding a second time."""
    return validate_search_bundle(site_dir)["errors"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path(__file__).resolve().parents[1] / "site")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--profile", choices=(DEFAULT_PROFILE, LOCAL_PROFILE), default=DEFAULT_PROFILE)
    args = parser.parse_args()
    result = validate_search(args.site) if args.validate else build_search(args.site, profile=args.profile)
    print(json.dumps(result, ensure_ascii=False))
    if args.validate and result:
        raise SystemExit(1)
