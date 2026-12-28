"""Portable static payload budgets; network/mobile timings are tested separately."""
from __future__ import annotations

import argparse
from datetime import date
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import zlib
from urllib.parse import unquote, urlsplit

PAGES = ("index.html", "en/index.html", "archive/index.html", "archive/en/index.html",
         "lectures/index.html", "lectures/en/index.html", "briefings/index.html", "briefings/en/index.html")
SEARCH_CLOSURES = {
    "v1": {"minisearch.js", "site-search-core.js", "search-records.json"},
    "v2": {"minisearch.js", "site-search-core.js", "site-search-wire.js", "search-records-v2.json"},
    "v3": {"minisearch.js", "site-search-core.js", "site-search-wire-v3.js", "search-records-v3.json"},
    "v5": {"minisearch.js", "site-search-core.js", "site-search-wire-v3.js", "site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v5.json"},
    "v6": {"site-search-runtime-v6.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v6.json"},
    "v7": {"site-search-runtime-v7.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v7.bin"},
    "v4": {"minisearch.js", "site-search-core.js", "site-search-wire-v3.js", "site-search-gzip-v4.js", "site-search-gzip-worker-v4.js", "search-records-v4.json"},
}
LOCAL_SEARCH_PROFILE = "main-four-binary-local-byte-v1"
SEARCH_PROFILE_CLOSURES = {
    LOCAL_SEARCH_PROFILE: {"site-search-runtime-v7-local.js", "site-search-lzma-worker-v7-local.js",
                           "site-search-lzma-byte-v7-local.js", "search-records-v7-local.bin"},
}
LOCAL_PROFILE_FILES = SEARCH_PROFILE_CLOSURES[LOCAL_SEARCH_PROFILE] | {"site-search-v7-local.js"}
LAZY_SEARCH = set().union(*SEARCH_CLOSURES.values(), *SEARCH_PROFILE_CLOSURES.values())
SEARCH_VERSION_ATTRIBUTES = {"data-search-version", "data-search-wire-version", "data-search-codec-version",
    "data-search-v3-codec-version", "data-search-worker-version", "data-search-byte-decoder-version", "data-search-runtime-version"}
CALENDAR_ASSET = "assets/briefing-calendar-v1.json"
CALENDAR_V2_ASSET = "assets/briefing-calendar-v2.json"
CALENDAR_ASSETS = {"briefing-calendar-v1": CALENDAR_ASSET, "briefing-calendar-v2": CALENDAR_V2_ASSET}
CALENDAR_MAX_BYTES = 8_000_000
# The pre-split loader at source 37419af3775f16efb7aa02b3496726089ab5b5e3.
# This measurement reference is not shipped as a second browser runtime. It
# reconstructs the old inline cost for the *current* public calendar records.
CALENDAR_INLINE_REFERENCE = {
    "version": 1,
    "loader_sha256": "09d0fc35799796536d04e1972ded8c5c0f50d15fcda7496b0c9f150980bf0c62",
    "loader_gzip_bytes": 5_532,
}


def compressed(path: Path) -> int:
    return len(gzip.compress(path.read_bytes(), mtime=0))


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.has_search = False
        self.search_formats = set()
        self.indexes = set()
        self.search_profiles = set()
        self.search_selections = set()
        self.search_declaration_errors = set()
        self.search_loaders = []
        self.images = []
        self.stack = []
        self.card_count = 0
        self.briefing_data = []
        self.briefing_script = None

    def handle_starttag(self, tag, attrs):
        names = [key for key, _ in attrs]
        if "data-site-search" in names:
            if names.count("data-search-format") > 1:
                self.search_formats.add("duplicate")
            guarded = SEARCH_VERSION_ATTRIBUTES | {"data-search-index", "data-search-index-version", "data-site-search", "data-search-format", "data-search-runtime-profile", "data-search-profile", "data-search-wire-sha256"}
            if any(names.count(name) > 1 for name in guarded):
                self.search_declaration_errors.add("Duplicate search profile/version attribute")
            for key, value in attrs:
                if key in SEARCH_VERSION_ATTRIBUTES and (type(value) is not str or not re.fullmatch(r"[a-f0-9]{12}", value)):
                    self.search_declaration_errors.add("Invalid search version attribute")
                if key == "data-search-wire-sha256" and (type(value) is not str or not re.fullmatch(r"[a-f0-9]{64}", value)):
                    self.search_declaration_errors.add("Invalid search wire hash attribute")
            if "data-search-profile" in names:
                self.search_declaration_errors.add("Unknown search profile attribute")
        attrs = dict(attrs)
        if tag == "script" and attrs.get("id") == "briefing-data":
            self.briefing_data.append([])
            self.briefing_script = len(self.briefing_data) - 1
        if "data-site-search" in attrs:
            self.has_search = True
            declared = attrs.get("data-search-format", "1")
            declared = declared if type(declared) is str else "bare" if declared is None else "non_string"
            self.search_formats.add(declared)
            profile = attrs.get("data-search-runtime-profile")
            if "data-search-runtime-profile" in attrs:
                profile = profile if type(profile) is str else "bare" if profile is None else "non_string"
                self.search_profiles.add(profile)
                if profile != LOCAL_SEARCH_PROFILE or declared != "7":
                    self.search_declaration_errors.add("Unknown or mismatched search runtime profile")
            index = attrs.get("data-search-index")
            version = attrs.get("data-search-index-version")
            if "data-search-index" in attrs or "data-search-index-version" in attrs:
                if (profile != LOCAL_SEARCH_PROFILE or not isinstance(index, str)
                        or not re.fullmatch(r"[a-f0-9]{64}", index)
                        or not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{12}", version)):
                    self.search_declaration_errors.add("Invalid indexed search declaration")
            self.indexes.add(index if isinstance(index, str) else "")
            self.search_selections.add((declared, profile))
        if tag == "script" and attrs.get("src"):
            self.urls.append(attrs["src"])
            if re.fullmatch(r"site-search(?:-v[0-9]+(?:-local)?)?\.js", Path(unquote(urlsplit(attrs["src"]).path)).name):
                self.search_loaders.append(attrs["src"])
        if tag == "link" and attrs.get("rel") in {"stylesheet", "preload", "modulepreload"} and attrs.get("href"):
            self.urls.append(attrs["href"])
        context = dict(self.stack[-1][1]) if self.stack else {}
        classes = set(attrs.get("class", "").split())
        if "review-card" in classes:
            self.card_count += 1
            context.update(card=self.card_count, article_id=attrs.get("data-article-id"))
        if "thumb" in classes and context.get("card"):
            context["image_role"] = "card"
        if "latest-media" in classes:
            context.update(image_role="highlight", article_href=attrs.get("href"))
        if tag == "img" and context.get("image_role"):
            self.images.append({**context, "attrs": attrs})
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append((tag, context))

    def handle_endtag(self, tag):
        if tag == "script":
            self.briefing_script = None
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self.briefing_script is not None:
            self.briefing_data[self.briefing_script].append(data)


def resource_file(site: Path, page: Path, url: str) -> Path:
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or parts.fragment or not parts.path:
        raise ValueError("Listing and local resources must use public relative paths")
    candidate = page.parent / parts.path
    target = candidate.resolve()
    if not target.is_relative_to(site.resolve()) or not target.is_file():
        raise ValueError("Missing or invalid local page resource")
    for path in (candidate.absolute(), *candidate.absolute().parents):
        if path == site.absolute():
            break
        if path.is_symlink():
            raise ValueError("Symlinked page resource")
    return target


def _validate_v2_calendar_values(columns: dict, months: list[str]) -> None:
    """Keep the new paired path within the browser's existing scalar bounds."""
    units = lambda value: len(value.encode("utf-16-le", errors="surrogatepass")) // 2
    identities, dates = set(), []
    for index, identity in enumerate(columns["id"]):
        for key, values in columns.items():
            value = values[index]
            if key == "tags":
                if (not isinstance(value, list) or len(value) > 100
                        or any(not isinstance(tag, str) or units(tag) > 2_000 for tag in value)):
                    raise ValueError("Invalid deferred briefing calendar tags")
            elif value is not None and (not isinstance(value, str) or units(value) > 100_000):
                raise ValueError("Invalid deferred briefing calendar value")
            if key in {"href", "editorial_href", "editorial_en_href"} and value is not None:
                if (not value or units(value) > 2_000 or re.search(r"[\\%?#\x00-\x20:]", value)
                        or any(part in {"", ".", ".."} for part in value.split("/"))):
                    raise ValueError("Invalid deferred briefing calendar path")
        if (not isinstance(identity, str) or not identity or identity in identities
                or columns["language"][index] not in {"ko", "en"}
                or columns["series"][index] not in {"weekly-review", "daily-research", "daily-quantum", "daily-quantum-exercise"}
                or not isinstance(columns["date"][index], str)
                or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", columns["date"][index])
                or not columns["href"][index]
                or any(not isinstance(columns[key][index], str) for key in ("title", "summary"))):
            raise ValueError("Invalid deferred briefing calendar record")
        try:
            dates.append(date.fromisoformat(columns["date"][index]))
        except ValueError as error:
            raise ValueError("Invalid deferred briefing calendar date") from error
        identities.add(identity)
    if dates:
        first, last = min(dates), max(dates)
        start, end = first.year * 12 + first.month - 1, last.year * 12 + last.month - 1
        expected = [f"{number // 12:04d}-{number % 12 + 1:02d}" for number in range(end, start - 1, -1)]
        if expected != months:
            raise ValueError("Deferred briefing calendar month range differs from records")


def page_payload(site: Path, relative: str) -> dict:
    root, page = site.resolve(), site / relative
    parser = Resources()
    markup = page.read_text(encoding="utf-8")
    parser.feed(markup)
    local, external = {page.resolve()}, []
    for url in parser.urls:
        parts = urlsplit(url)
        if parts.scheme or parts.netloc:
            external.append(url)
            continue
        target = resource_file(site, page, url)
        local.add(target)
    if LOCAL_SEARCH_PROFILE in parser.search_profiles:
        valid_loader = len(parser.search_loaders) == 1
        if valid_loader:
            source = parser.search_loaders[0]
            parts = urlsplit(source)
            valid_loader = not (parts.scheme or parts.netloc or parts.fragment or "%" in parts.path or "\\" in parts.path or parts.path.startswith("/"))
            if valid_loader:
                target = resource_file(site, page, source)
                loader = "assets/site-search-v8.js" if any(parser.indexes) else "assets/site-search-v7-local.js"
                valid_loader = (target == (site / loader).resolve()
                                and parts.query == "v=" + hashlib.sha256(target.read_bytes()).hexdigest()[:12])
        if not valid_loader:
            parser.search_declaration_errors.add("Local search profile requires one exact local loader/hash")
    elif any(Path(unquote(urlsplit(source).path)).name in {"site-search-v7-local.js", "site-search-v8.js"} for source in parser.search_loaders):
        parser.search_declaration_errors.add("Local search loader requires its exact runtime profile")
    report = {"gzip_bytes": sum(compressed(path) for path in local),
            "local_files": sorted(path.relative_to(root).as_posix() for path in local),
            "external_resources": sorted(external), "has_search": parser.has_search,
            "search_formats": sorted(parser.search_formats)}
    if any(parser.indexes):
        report["search_indexes"] = sorted(parser.indexes)
    if parser.search_profiles or parser.search_declaration_errors:
        report.update(search_profiles=sorted(parser.search_profiles),
                      search_selections=[list(pair) for pair in sorted(parser.search_selections, key=lambda pair: (pair[0], pair[1] or ""))],
                      search_declaration_errors=sorted(parser.search_declaration_errors))
    if len(parser.briefing_data) > 1:
        raise ValueError("Duplicate briefing calendar data descriptor")
    if parser.briefing_data:
        try:
            descriptor = json.loads("".join(parser.briefing_data[0]))
        except (ValueError, TypeError) as error:
            raise ValueError("Invalid briefing calendar JSON") from error
        if not isinstance(descriptor, dict):
            raise ValueError("Invalid briefing calendar data")
        # Full inline payloads remain compatible and have no delayed cost.
        if "format" not in descriptor and not ({"documents", "document_columns"} & descriptor.keys()):
            raise ValueError("Invalid briefing calendar data descriptor")
        if "format" in descriptor:
            required = {"format", "src", "sha256", "bytes", "prefix", "months", "latest_month"}
            prefix = "../" * (len(Path(relative).parts) - 1)
            digest = descriptor.get("sha256")
            asset = CALENDAR_ASSETS.get(descriptor.get("format")) if isinstance(descriptor.get("format"), str) else None
            if (set(descriptor) != required or asset is None
                    or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                    or descriptor.get("prefix") != prefix
                    or descriptor.get("src") != prefix + asset + "?sha=" + digest
                    or type(descriptor.get("bytes")) is not int
                    or not 1 <= descriptor["bytes"] <= CALENDAR_MAX_BYTES
                    or not isinstance(descriptor.get("months"), list)
                    or len(descriptor["months"]) > 1_200
                    or not all(isinstance(month, str) and re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", month)
                               for month in descriptor["months"])
                    or descriptor.get("latest_month") != (descriptor["months"][0] if descriptor["months"] else "")):
                raise ValueError("Invalid briefing calendar data descriptor")
            target = resource_file(site, page, descriptor["src"])
            if target != (site / asset).resolve() or target.stat().st_size != descriptor["bytes"]:
                raise ValueError("Briefing calendar length/path differs from descriptor")
            # Check length before reading, and stop if an in-flight replacement
            # grows. The generated public JSON is bounded independently of gzip.
            with target.open("rb") as stream:
                raw = stream.read(descriptor["bytes"] + 1)
            if len(raw) != descriptor["bytes"] or hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("Briefing calendar bytes differ from descriptor")
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeError, ValueError) as error:
                raise ValueError("Invalid deferred briefing calendar JSON") from error
            if (not isinstance(payload, dict) or payload.get("months") != descriptor["months"]
                    or payload.get("latest_month") != descriptor["latest_month"]):
                raise ValueError("Briefing calendar bootstrap differs from data")
            try:
                from .briefing_site import PUBLIC_FIELDS, calendar_descriptor
            except ImportError:
                from briefing_site import PUBLIC_FIELDS, calendar_descriptor
            columns = payload.get("document_columns")
            paired = descriptor["format"] == "briefing-calendar-v2"
            payload_keys = {"document_columns", "months", "latest_month"} | ({"pdf_pairs"} if paired else set())
            if (set(payload) != payload_keys
                    or not isinstance(columns, dict) or tuple(columns) != PUBLIC_FIELDS
                    or not isinstance(columns.get("id"), list) or len(columns["id"]) > 10_000
                    or any(not isinstance(values, list) or len(values) != len(columns["id"])
                           for values in columns.values())):
                raise ValueError("Invalid deferred briefing calendar columns")
            retained = None
            if paired:
                _validate_v2_calendar_values(columns, descriptor["months"])
                # One matched producer/runtime contract validates sparse pair
                # identities, native/opposite-language paths and exact keys.
                if calendar_descriptor(raw, prefix, descriptor["months"]) != descriptor:
                    raise ValueError("Invalid paired briefing calendar descriptor")
                legacy_payload = {key: value for key, value in payload.items() if key != "pdf_pairs"}
                legacy_raw = (json.dumps(legacy_payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                legacy = resource_file(site, page, prefix + CALENDAR_ASSET)
                if legacy.stat().st_size != len(legacy_raw):
                    raise ValueError("Retained briefing calendar v1 differs from paired projection")
                with legacy.open("rb") as stream:
                    retained_raw = stream.read(len(legacy_raw) + 1)
                if retained_raw != legacy_raw:
                    raise ValueError("Retained briefing calendar v1 differs from paired projection")
                retained = {"file": CALENDAR_ASSET, "raw_bytes": len(retained_raw),
                            "sha256": hashlib.sha256(retained_raw).hexdigest(),
                            "gzip_bytes": len(gzip.compress(retained_raw, mtime=0)),
                            "scope": "Retained artifact bytes, not an additional calendar request."}
            # Keep the exact former 12-column reference. It intentionally omits
            # v2 pair metadata and does not claim old-loader pairing support.
            reference_payload = {key: value for key, value in payload.items() if key != "pdf_pairs"}
            reference_payload["document_columns"] = dict(columns)
            for key in ("href", "editorial_href", "editorial_en_href"):
                if any(value is not None and not isinstance(value, str) for value in columns[key]):
                    raise ValueError("Invalid deferred briefing calendar URL column")
                reference_payload["document_columns"][key] = [prefix + value if value is not None else None for value in columns[key]]
            inline = json.dumps(reference_payload, ensure_ascii=False, separators=(",", ":"))
            inline = inline.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
            pattern = r'(<script\b(?=[^>]*\bid=[\"\x27]briefing-data[\"\x27])[^>]*>).*?(</script\s*>)'
            old_markup, replaced = re.subn(pattern, lambda match: match[1] + inline + match[2],
                                           markup, flags=re.IGNORECASE | re.DOTALL)
            old_version = CALENDAR_INLINE_REFERENCE["loader_sha256"][:12]
            old_markup, scripts = re.subn(r'(assets/briefings\.js\?v=)[a-f0-9]{12}',
                                          lambda match: match[1] + old_version, old_markup)
            loader = (site / "assets/briefings.js").resolve()
            if replaced != 1 or scripts != 1 or loader not in local:
                raise ValueError("Calendar reference requires the generated briefing loader and single descriptor")
            # Enrichment binds pageVersion to the undecorated HTML. Restore that
            # binding too; retaining the new stub's digest changes old HTML bytes.
            config_pattern = r'(<script\b(?=[^>]*\bid=[\"\x27]reader-engagement-config[\"\x27])[^>]*>)(.*?)(</script\s*>)'
            config_starts = re.findall(r'<script\b(?=[^>]*\bid=[\"\x27]reader-engagement-config[\"\x27])[^>]*>', old_markup, flags=re.I)
            configs = list(re.finditer(config_pattern, old_markup, flags=re.I | re.S))
            if len(config_starts) > 1 or len(configs) != len(config_starts):
                raise ValueError("Invalid or duplicate reader engagement config in calendar reference")
            if configs:
                try:
                    from .reader_engagement_publish import json_script, strip_engagement
                except ImportError:
                    from reader_engagement_publish import json_script, strip_engagement
                match = configs[0]
                try:
                    config = json.loads(match[2])
                except (ValueError, TypeError) as error:
                    raise ValueError("Invalid reader engagement config in calendar reference") from error
                if (not isinstance(config, dict) or not isinstance(config.get("pageVersion"), str)
                        or not re.fullmatch(r"[a-f0-9]{64}", config["pageVersion"])):
                    raise ValueError("Invalid reader engagement pageVersion in calendar reference")
                undecorated = strip_engagement(old_markup)
                if re.search(config_pattern, undecorated, flags=re.I | re.S):
                    raise ValueError("Reader engagement config is outside its generated block")
                config["pageVersion"] = hashlib.sha256(undecorated.encode("utf-8")).hexdigest()
                old_markup = old_markup[:match.start(2)] + json_script(config) + old_markup[match.end(2):]
            old_initial = (len(gzip.compress(old_markup.encode("utf-8"), mtime=0))
                           + sum(compressed(path) for path in local if path not in {page.resolve(), loader})
                           + CALENDAR_INLINE_REFERENCE["loader_gzip_bytes"])
            delayed = len(gzip.compress(raw, mtime=0))
            report["briefing_calendar"] = {
                "format": descriptor["format"], "file": asset,
                "raw_bytes": len(raw), "sha256": digest,
                "deferred_gzip_bytes": delayed, "max_deferred_gzip_bytes": 100_000,
                "cold_initial_plus_calendar_gzip_bytes": report["gzip_bytes"] + delayed,
                "warm_additional_body_gzip_bytes": 0,
                "warm_assumption": "Matching bytes already reusable in the browser cache; request/header/revalidation costs are not modeled.",
                "cold_growth_checked": True,
                "same_source_inline_initial_gzip_bytes": old_initial,
                "max_cold_initial_plus_calendar_gzip_bytes": old_initial + 5_000,
                "inline_reference": dict(CALENDAR_INLINE_REFERENCE),
            }
            if paired:
                report["briefing_calendar"]["retained_v1"] = retained
                report["briefing_calendar"]["inline_reference_scope"] = (
                    "Unchanged 12-column v1 source projection and recorded old loader cost; "
                    "excludes v2 pair metadata and does not establish old-loader pairing parity. "
                    "All active v2 bytes and current loader bytes are charged to the actual cold path.")
    return report


def listing_payload(site: Path, relative: str) -> dict | None:
    """Validate real listing URLs and estimate a bounded first-six image set.

    This is a static layout model, not browser network measurement. It checks
    every rendered cover, including cards beyond the first visible six, so a
    return to full original images cannot pass as a lightweight first page.
    """
    page = site / relative
    parser = Resources()
    parser.feed(page.read_text(encoding="utf-8"))
    if not parser.images:
        return None
    reviews = json.loads((site / "manifest.json").read_text(encoding="utf-8"))
    by_id = {entry["folder"]: entry for entry in reviews}
    by_href = {(site / variant["href"]).resolve(): entry for entry in reviews
               for variant in [entry, *entry.get("translations", [])]}
    registry_path = site / "assets/listing-images/manifest.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"images": {}}
    if not isinstance(registry, dict) or not isinstance(registry.get("images"), dict):
        raise ValueError("Invalid listing-image manifest")
    selected = []
    for image in parser.images:
        role, attrs = image["image_role"], image["attrs"]
        if role == "card":
            record = by_id.get(image.get("article_id"))
        else:
            record = by_href.get(resource_file(site, page, image.get("article_href", "")))
        if not record or not record.get("thumbnail"):
            raise ValueError("Rendered listing image has no registered source: " + relative)
        href = record["thumbnail"]
        source = resource_file(site, site / "index.html", href)
        entry = registry["images"].get(href, {})
        allowed = {}
        if source.stat().st_size <= 60_000:
            allowed[source] = None
        elif source.suffix.lower() == ".svg":
            # Large vectors are still valid vector art, but participate in the
            # same aggregate image budget as any other source.
            allowed[source] = None
        if entry:
            if entry.get("source_sha256") != hashlib.sha256(source.read_bytes()).hexdigest():
                raise ValueError("Listing-image source changed without rebuilding: " + href)
            for variant in entry.get("variants", []):
                variant_href = variant.get("href", "")
                if not re.fullmatch(r"assets/listing-images/[a-f0-9]{64}-w(?:480|960|1200)\.webp", variant_href):
                    raise ValueError("Invalid listing-image derivative path")
                path = resource_file(site, site / "index.html", variant_href)
                if (path.stat().st_size != variant.get("bytes")
                        or hashlib.sha256(path.read_bytes()).hexdigest() != variant.get("sha256")):
                    raise ValueError("Modified listing-image derivative: " + variant_href)
                allowed[path] = variant
        src = resource_file(site, page, attrs.get("src", ""))
        if src not in allowed:
            raise ValueError("Large original or unrelated cover served instead of a registered derivative: " + href)
        candidates = []
        for value in attrs.get("srcset", "").split(","):
            if not value.strip():
                continue
            match = re.fullmatch(r"\s*(\S+)\s+([1-9][0-9]*)w\s*", value)
            if not match:
                raise ValueError("Invalid listing-image srcset: " + href)
            path = resource_file(site, page, match[1])
            variant = allowed.get(path)
            if not variant or variant.get("width") != int(match[2]):
                raise ValueError("Unregistered or incorrect listing-image srcset width: " + href)
            candidates.append((int(match[2]), path))
        if src != source and not candidates:
            raise ValueError("Responsive listing-image srcset is missing: " + href)
        if len({width for width, _ in candidates}) != len(candidates):
            raise ValueError("Duplicate listing-image srcset width: " + href)
        if role == "highlight" or image.get("card", 0) <= 6:
            selected.append({"role": role, "src": src, "candidates": sorted(candidates)})

    def total(paths):
        return sum(path.stat().st_size for path in set(paths))

    def choose(image, width):
        if not image["candidates"]:
            return image["src"]
        return next((path for candidate_width, path in image["candidates"] if candidate_width >= width), image["candidates"][-1][1])

    def display_width(role, viewport):
        if role == "highlight":
            return viewport - 36 if viewport <= 700 else 600
        return viewport - 36 if viewport <= 560 else (viewport - 59) / 2 if viewport <= 960 else 376

    modeled = {f"viewport_{viewport}_{scale}x_bytes": total(choose(image, display_width(image["role"], viewport) * scale) for image in selected)
               for viewport, scale in [(360, 1), (1280, 1), (1280, 2)]}
    return {"validated_listing_images": len(parser.images), "modeled_first_cards": min(parser.card_count, 6),
            "default_bytes": total(image["src"] for image in selected),
            "variants_960_bytes": total(choose(image, 960) for image in selected), **modeled,
            "default_max_bytes": 650_000, "variants_960_soft_max_bytes": 800_000,
            "limits": "Deduplicated local image bytes for the first six cards plus highlight. Viewport estimates use current CSS at device scale1/2; actual browser selection/lazy loading is verified separately."}


def check_budget(site: Path, baseline: Path | None = None, *, baseline_payload: dict | None = None) -> dict:
    pages, failures, warnings = {}, [], []
    try:
        from .listing_pagination import is_page_path
    except ImportError:
        from listing_pagination import is_page_path
    if baseline_payload is not None and (not isinstance(baseline_payload, dict)
            or any((name not in PAGES and not is_page_path(name)) or type(value) is not int or value < 0 for name, value in baseline_payload.items())):
        raise ValueError("Baseline payload must map known page names to nonnegative gzip byte counts")
    indexes = set()
    has_search = False
    search_formats = set()
    search_profiles, search_selections = set(), set()
    valid_declarations = True
    try:
        from .listing_pagination import generated_paths
    except ImportError:
        from listing_pagination import generated_paths
    for name in dict.fromkeys((*PAGES, *sorted(generated_paths(site)))):
        if not (site / name).exists():
            continue
        report = page_payload(site, name)
        has_search = has_search or report["has_search"]
        if report["has_search"]:
            indexes.update(report.get("search_indexes", [""]))
        search_formats.update(report["search_formats"])
        search_profiles.update(report.get("search_profiles", []))
        search_selections.update(tuple(pair) for pair in report.get("search_selections", [[value, None] for value in report["search_formats"]]))
        for error in report.get("search_declaration_errors", []):
            failures.append(error + ": " + name)
            valid_declarations = False
        if any(Path(path).name in LAZY_SEARCH or Path(path).name == "site-search-index.js"
               or path.startswith("assets/search-index/") for path in report["local_files"]):
            failures.append("Search engine/index loaded before interaction: " + name)
        if set(CALENDAR_ASSETS.values()) & set(report["local_files"]):
            failures.append("Briefing calendar data loaded before interaction: " + name)
        calendar = report.get("briefing_calendar")
        if calendar:
            if calendar["deferred_gzip_bytes"] > calendar["max_deferred_gzip_bytes"]:
                failures.append("Deferred briefing calendar exceeds 100KB gzip: " + name)
            if calendar["cold_initial_plus_calendar_gzip_bytes"] > calendar["max_cold_initial_plus_calendar_gzip_bytes"]:
                failures.append("Initial plus first calendar exceeds same-source inline baseline +5KB: " + name)
        maximum = 100_000
        if baseline_payload is not None and name in baseline_payload:
            maximum = min(baseline_payload[name] + 5_000, 100_000)
        elif baseline and (baseline / name).is_file():
            maximum = min(page_payload(baseline, name)["gzip_bytes"] + 5_000, 100_000)
        report["max_gzip_bytes"] = maximum
        if report["gzip_bytes"] > maximum:
            failures.append("Initial HTML/JS/CSS exceeds budget: " + name)
        listing = listing_payload(site, name)
        if listing:
            report["listing_images"] = listing
            if listing["default_bytes"] > listing["default_max_bytes"]:
                failures.append("First six listing images and highlight exceed 650KB: " + name)
            if listing["variants_960_bytes"] > listing["variants_960_soft_max_bytes"]:
                warnings.append("960px listing image choices exceed 800KB; review quality and dimensions: " + name)
        pages[name] = report
    if search_formats - {"1", "2", "3", "4", "5", "6", "7"}:
        failures.append("Unknown search transport format")
    if LOCAL_SEARCH_PROFILE in search_profiles and search_selections != {("7", LOCAL_SEARCH_PROFILE)}:
        failures.append("Mixed search runtime profile declarations")
        valid_declarations = False
    # Every complete path remains bounded. The loader selects one before any
    # request and never automatically falls back across formats.
    formats = {"v1"}
    if "2" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-wire.js", "search-records-v2.json")):
        formats.add("v2")
    if "3" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-wire-v3.js", "search-records-v3.json")):
        formats.add("v3")
    if "4" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-gzip-v4.js", "site-search-gzip-worker-v4.js", "search-records-v4.json")):
        formats.add("v4")
    if "5" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-lzma-v5.js", "site-search-lzma-worker-v5.js", "site-search-lzma-byte-v5.js", "search-records-v5.json")):
        formats.add("v5")
    if "6" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-runtime-v6.js", "search-records-v6.json")):
        formats.add("v6")
    if "7" in search_formats or any((site / "assets" / name).exists() for name in ("site-search-runtime-v7.js", "search-records-v7.bin")):
        formats.add("v7")
    search_by_format = {}
    complete_formats = set()
    for name in sorted(formats):
        paths = [site / "assets" / leaf for leaf in sorted(SEARCH_CLOSURES[name])]
        if has_search:
            for path in paths:
                if not path.is_file() or path.is_symlink():
                    failures.append("Search widget requires missing/invalid lazy asset: " + path.name)
        search_by_format[name] = sum(compressed(path) for path in paths if path.is_file() and not path.is_symlink())
        if all(path.is_file() and not path.is_symlink() for path in paths):
            complete_formats.add(name)
    # A declaration is not required for a retained path to remain charged.
    # Even one local-profile public asset activates the complete four-file cost
    # requirement; declaring original7 cannot hide an expensive inactive path.
    local_present = (LOCAL_SEARCH_PROFILE in search_profiles
                     or any((site / "assets" / name).exists() or (site / "assets" / name).is_symlink()
                            for name in LOCAL_PROFILE_FILES))
    search_by_profile = {}
    complete_profiles = set()
    if local_present:
        paths = [site / "assets" / name for name in sorted(SEARCH_PROFILE_CLOSURES[LOCAL_SEARCH_PROFILE])]
        def regular_asset(path):
            return (path.is_file() and not path.is_symlink() and not site.is_symlink() and not (site / "assets").is_symlink()
                    and path.resolve().is_relative_to(site.resolve()))
        for path in paths:
            if not regular_asset(path):
                failures.append("Local search profile requires missing/invalid lazy asset: " + path.name)
        search_by_profile[LOCAL_SEARCH_PROFILE] = sum(compressed(path) for path in paths if regular_asset(path))
        if all(regular_asset(path) for path in paths):
            complete_profiles.add(LOCAL_SEARCH_PROFILE)
    # This describes HTML declarations and available files, not runtime validity
    # or overall success. Keep generic compatibility costs and gates unchanged.
    valid_selection = valid_declarations and not (search_formats - {"1", "2", "3", "4", "5", "6", "7"}) and not (search_profiles - {LOCAL_SEARCH_PROFILE})
    active_by_format = {"v" + value: search_by_format["v" + value]
                        for value in sorted(search_formats)
                        if "v" + value in complete_formats} if valid_selection and not search_profiles else {}
    active_by_profile = {value: search_by_profile[value] for value in sorted(search_profiles)
                         if value in complete_profiles} if valid_selection else {}
    active_complete = (has_search and bool(search_formats) and valid_selection
                       and (len(active_by_profile) == len(search_profiles) if search_profiles
                            else len(active_by_format) == len(search_formats)))
    active_costs = active_by_profile if search_profiles else active_by_format
    active_bytes = max(active_costs.values()) if active_complete else None
    active_search = {"declared_formats": sorted(search_formats),
                     "cost_status": "complete" if active_complete else "incomplete" if has_search else "not_present",
                     "gzip_by_format": active_by_format, "gzip_bytes": active_bytes,
                     "hard_headroom_bytes": 100_000 - active_bytes if active_bytes is not None else None,
                     "review_headroom_bytes": 98_000 - active_bytes if active_bytes is not None else None,
                     "scope": "HTML-declared required-resource closure costs only; complete does not establish semantic/runtime validity or overall budget success. Headrooms are informational."}
    if search_profiles:
        active_search.update(declared_profiles=sorted(search_profiles), gzip_by_profile=active_by_profile)
    search_bytes = max((*search_by_format.values(), *search_by_profile.values()))
    if search_bytes > 100_000:
        failures.append("Lazy metadata search exceeds 100KB gzip")
    elif search_bytes > 80_000:
        warnings.append("Lazy metadata search exceeds the 80KB growth warning")
    if any(indexes) or any((site / "assets" / name).exists() or (site / "assets" / name).is_symlink()
                           for name in ("site-search-index.js", "site-search-v8.js", "search-index")):
        if __package__:
            from . import site_search, site_search_index
        else:
            import site_search, site_search_index
        try:
            if len(indexes) != 1 or "" in indexes or not valid_selection or not active_complete:
                raise ValueError("Mixed or missing static index declarations")
            checked = site_search.validate_search_bundle(site)
            if checked["errors"]:
                raise ValueError(checked["errors"][0])
            measured = site_search_index.measure(site / "assets", compressed)
            worst = measured["max_sample_cold_bytes"]
            active_search = dict(measured, cost_status="complete", gzip_bytes=worst,
                                 hard_headroom_bytes=100_000 - worst, review_headroom_bytes=98_000 - worst,
                                 scope="Cold gzip for the most expensive audited first page. Full inventory, additional pages and frozen paths are separate. Arbitrary queries may load more term ranges.")
            search_bytes = max(search_bytes, worst)
            if max(worst, measured["max_sample_next_bytes"], measured["max_segment_bytes"]) > 100_000:
                failures.append("Static search query, page or single segment exceeds 100KB gzip")
            elif worst > 80_000:
                warnings.append("Static search first page exceeds the 80KB growth warning")
        except (ValueError, OSError, KeyError, TypeError) as exc:
            failures.append("Invalid static search index: " + str(exc))
    total_bytes = sum(path.stat().st_size for path in site.rglob("*") if path.is_file())
    if total_bytes > 800_000_000:
        warnings.append("Public artifact exceeds 800MB; finish media migration before Pages capacity is exhausted")
    elif total_bytes > 600_000_000:
        warnings.append("Public artifact exceeds 600MB; review object storage migration")
    icons = [site / "favicon.ico", site / "assets/ai-tech-review-icon.svg"]
    icon_bytes = sum(compressed(path) for path in icons if path.is_file())
    if icon_bytes > 30_000:
        failures.append("Browser favicon payload exceeds 30KB gzip")
    result = {"ok": not failures, "failures": failures, "warnings": warnings, "pages": pages,
            "lazy_search_gzip_bytes": search_bytes, "lazy_search_gzip_by_format": search_by_format,
            "lazy_search_files_by_format": {name: sorted(SEARCH_CLOSURES[name]) for name in sorted(formats)},
            "active_search": active_search,
            "browser_icons_gzip_bytes": icon_bytes, "public_artifact_bytes": total_bytes,
            "limits": "Local HTML/JS/CSS gzip estimates, delayed calendar bytes/cold sums and separate listing-image byte models exclude external fonts, edge scripts and API traffic. Calendar warm body zero is conditional on a reusable matching cached response; headers and revalidation are not modeled. The versioned pre-split loader measurement reconstructs same-source inline cost, not a prior deployment. No claim of mobile speed or measured network transfer."}
    if local_present:
        result.update(lazy_search_gzip_by_profile=search_by_profile,
                      lazy_search_files_by_profile={LOCAL_SEARCH_PROFILE: sorted(SEARCH_PROFILE_CLOSURES[LOCAL_SEARCH_PROFILE])},
                      native_gzip_backend={"implementation": "stdlib gzip.compress", "compresslevel": 9, "mtime": 0,
                                           "Python": sys.version, "zlib": zlib.ZLIB_VERSION, "cached_costs_used": False})
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--baseline-site", type=Path)
    parser.add_argument("--baseline-payload", type=Path, help="Previously deployed page-name to gzip-byte map")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output and args.output.resolve().is_relative_to(args.site.resolve()):
            raise ValueError("Payload report must stay outside public output")
        previous_payload = json.loads(args.baseline_payload.read_text(encoding="utf-8")) if args.baseline_payload else None
        result = check_budget(args.site, args.baseline_site, baseline_payload=previous_payload)
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
        print(payload, end="")
        return 0 if result["ok"] else 1
    except (ValueError, OSError) as error:
        print(json.dumps({"error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
