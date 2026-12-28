"""Render a publication calendar and reading list from reviewed public PDFs."""
from __future__ import annotations

import calendar
import hashlib
from datetime import date
import html
import json
from pathlib import Path
import re

try:
    from .site_search import search_head, search_form, search_results, search_script
    from .listing_pagination import page_count, page_path, page_prefix, page_directory, page_slice, pagination, pagination_script
    from .site_brand import SITE_NAME, SITE_STYLES_VERSION, render_brand_link
    from .briefing_routes import BRIEFING_SERIES, editorial_paths
    from .archive_documents import PAIRED_BRIEFING_SERIES, project_briefing_documents, briefing_pdf_variants
except ImportError:
    from site_search import search_head, search_form, search_results, search_script
    from listing_pagination import page_count, page_path, page_prefix, page_directory, page_slice, pagination, pagination_script
    from site_brand import SITE_NAME, SITE_STYLES_VERSION, render_brand_link
    from briefing_routes import BRIEFING_SERIES, editorial_paths
    from archive_documents import PAIRED_BRIEFING_SERIES, project_briefing_documents, briefing_pdf_variants

CALENDAR_DATA_HREF = "assets/briefing-calendar-v1.json"
CALENDAR_DATA_V2_HREF = "assets/briefing-calendar-v2.json"
CALENDAR_MAX_BYTES = 8_000_000

PUBLIC_FIELDS = ("id", "date", "series", "title", "title_en", "summary", "summary_en", "tags", "language", "href", "editorial_href", "editorial_en_href")


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def briefing_documents(documents: list[dict], prefix: str = "") -> list[dict]:
    """Do not serialize intake metadata or fields added by another document type."""
    result = []
    for source in project_briefing_documents(documents):
        if source["series"] not in BRIEFING_SERIES:
            continue
        doc = {key: source[key] for key in PUBLIC_FIELDS if key in source}
        for key in ("href", "editorial_href", "editorial_en_href"):
            if key in doc:
                doc[key] = prefix + doc[key]
        variants = briefing_pdf_variants(source) if "pdf_variants" in source else []
        if len(variants) > 1:
            doc["pdf_variants"] = [{key: prefix + item[key] if key == "href" else item[key]
                                    for key in ("id", "language", "href", "date")}
                                   for item in variants]
        result.append(doc)
    return sorted(result, key=lambda doc: (doc["date"], doc["id"]), reverse=True)


def calendar_months(documents: list[dict]) -> list[str]:
    """Include intervening empty months, without inventing publication records."""
    dates = [date.fromisoformat(doc["date"]) for doc in documents if doc["series"] in BRIEFING_SERIES]
    if not dates:
        return []
    first, last = min(dates), max(dates)
    start, end = first.year * 12 + first.month - 1, last.year * 12 + last.month - 1
    return [f"{number // 12:04d}-{number % 12 + 1:02d}" for number in range(end, start - 1, -1)]


def calendar_payload(issues: list[dict], months: list[str], *, include_pairs: bool = True) -> dict:
    """Group identical fields for compression without dropping either language."""
    payload = {"document_columns": {key: [doc.get(key) for doc in issues] for key in PUBLIC_FIELDS},
               "months": months, "latest_month": months[0] if months else ""}
    pairs = []
    if include_pairs:
        for doc in issues:
            variants = doc.get("pdf_variants", [])
            if variants:
                if doc["series"] not in PAIRED_BRIEFING_SERIES or len(variants) != 2 or {item["language"] for item in variants} != {"ko", "en"}:
                    raise ValueError("Invalid briefing calendar PDF pair")
                pairs.append({"id": doc["id"], **{item["language"]: item["href"] for item in variants}})
    if pairs:
        payload["pdf_pairs"] = pairs
    return payload


def _calendar_data_bytes(documents: list[dict], *, include_pairs: bool) -> bytes:
    """One exact public payload; no page-relative links or build-time metadata."""
    issues = briefing_documents(documents)
    if len(issues) > 10_000:
        raise ValueError("Briefing calendar exceeds the bounded record/month limit")
    # Browser String.length counts UTF-16 units, including two for astral text.
    units = lambda value: len(value.encode("utf-16-le", errors="surrogatepass")) // 2
    identities = set()
    for item in issues:
        if (not isinstance(item.get("id"), str) or not item["id"] or item["id"] in identities
                or item.get("language") not in {"ko", "en"}
                or not isinstance(item.get("title"), str) or not isinstance(item.get("summary"), str)
                or not isinstance(item.get("date"), str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item["date"])
                or not item.get("href") or "tags" not in item):
            raise ValueError("Invalid briefing calendar public record")
        try:
            date.fromisoformat(item["date"])
        except ValueError as error:
            raise ValueError("Invalid briefing calendar public date") from error
        identities.add(item["id"])
        for key, value in item.items():
            if key == "pdf_variants":
                # The archive projection already validates identity/date/hash;
                # only two public paths enter the sparse calendar extension.
                for variant in value:
                    href = variant["href"]
                    if (not isinstance(href, str) or not href or units(href) > 2_000
                            or re.search(r"[\\%?#\x00-\x20:]", href)
                            or any(part in {"", ".", ".."} for part in href.split("/"))):
                        raise ValueError("Invalid briefing calendar PDF path")
                continue
            if key == "tags":
                if not isinstance(value, list) or len(value) > 100 or any(not isinstance(tag, str) or units(tag) > 2_000 for tag in value):
                    raise ValueError("Invalid bounded briefing calendar tags")
            elif value is not None and (not isinstance(value, str) or units(value) > 100_000):
                raise ValueError("Invalid bounded briefing calendar value")
            if key in {"href", "editorial_href", "editorial_en_href"} and value is not None:
                if (not value or units(value) > 2_000 or re.search(r"[\\%?#\x00-\x20:]", value)
                        or any(part in {"", ".", ".."} for part in value.split("/"))):
                    raise ValueError("Invalid briefing calendar public path")
    months = calendar_months(issues)
    if len(months) > 1_200:
        raise ValueError("Briefing calendar exceeds the bounded record/month limit")
    raw = (json.dumps(calendar_payload(issues, months, include_pairs=include_pairs), ensure_ascii=False,
                      separators=(",", ":")) + "\n").encode("utf-8")
    if len(raw) > CALENDAR_MAX_BYTES:
        raise ValueError("Briefing calendar exceeds the bounded raw data limit")
    return raw


def calendar_data_bytes(documents: list[dict]) -> bytes:
    """Active exact payload: v2 only for an explicitly supported PDF pair."""
    return _calendar_data_bytes(documents, include_pairs=True)


def calendar_assets(documents: list[dict]) -> dict[str, bytes]:
    """Keep the canonical v1 representation available to existing loaders."""
    legacy = _calendar_data_bytes(documents, include_pairs=False)
    active = calendar_data_bytes(documents)
    result = {CALENDAR_DATA_HREF: legacy}
    if active != legacy:
        result[CALENDAR_DATA_V2_HREF] = active
    return result


def calendar_descriptor(raw: bytes, prefix: str, months: list[str]) -> dict:
    payload = json.loads(raw)
    if not isinstance(payload, dict) or set(payload) not in (
            {"document_columns", "months", "latest_month"},
            {"document_columns", "months", "latest_month", "pdf_pairs"}):
        raise ValueError("Invalid briefing calendar payload")
    paired = "pdf_pairs" in payload
    columns = payload["document_columns"]
    if (len(raw) > CALENDAR_MAX_BYTES or not isinstance(columns, dict) or set(columns) != set(PUBLIC_FIELDS)
            or not isinstance(columns["id"], list) or len(columns["id"]) > 10_000
            or any(not isinstance(values, list) or len(values) != len(columns["id"]) for values in columns.values())
            or payload["months"] != months or len(months) > 1_200
            or payload["latest_month"] != (months[0] if months else "")):
        raise ValueError("Invalid briefing calendar columns or months")
    if paired:
        pairs = payload["pdf_pairs"]
        if not isinstance(pairs, list) or not pairs or len(pairs) > len(columns["id"]):
            raise ValueError("Invalid briefing calendar PDF pairs")
        rows = {identity: index for index, identity in enumerate(columns["id"])}
        seen = set()
        for pair in pairs:
            if (not isinstance(pair, dict) or set(pair) != {"id", "ko", "en"}
                    or not isinstance(pair["id"], str) or len(pair["id"]) > 120
                    or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*", pair["id"])
                    or pair["id"] not in rows or pair["id"] in seen):
                raise ValueError("Invalid briefing calendar PDF pair identity")
            index = rows[pair["id"]]
            native = columns["language"][index]
            if (columns["series"][index] not in PAIRED_BRIEFING_SERIES or native not in {"ko", "en"}
                    or not isinstance(columns["date"][index], str) or not pair["id"].startswith(columns["date"][index] + "-")
                    or any(not isinstance(pair[lang], str) or len(pair[lang]) > 2_000
                           or not pair[lang].startswith("archive/files/") or not pair[lang].endswith(".pdf")
                           or re.search(r"[\\%?#\x00-\x20:]", pair[lang])
                           or any(part in {"", ".", ".."} for part in pair[lang].split("/")) for lang in ("ko", "en"))
                    or pair[native] != columns["href"][index] or pair["ko"] == pair["en"]
                    or pair[native] != f"archive/files/{pair['id']}.pdf"
                    or pair["en" if native == "ko" else "ko"] != f"archive/files/{pair['id']}-{'en' if native == 'ko' else 'ko'}.pdf"):
                raise ValueError("Invalid briefing calendar PDF pair paths")
            seen.add(pair["id"])
    version = "2" if paired else "1"
    asset = CALENDAR_DATA_V2_HREF if paired else CALENDAR_DATA_HREF
    digest = hashlib.sha256(raw).hexdigest()
    return {"format": "briefing-calendar-v" + version, "src": prefix + asset + "?sha=" + digest,
            "sha256": digest, "bytes": len(raw), "prefix": prefix,
            "months": months, "latest_month": months[0] if months else ""}


def month_label(month: str, language: str = "ko") -> str:
    year, number = map(int, month.split("-"))
    return f"{calendar.month_name[number]} {year}" if language == "en" else f"{year}년 {number}월"


def briefing_title(document: dict, language: str = "ko") -> str:
    return (document.get("title_en") or document["title"]) if language == "en" else document["title"]


def briefing_title_language(document: dict, language: str = "ko") -> str:
    return "en" if language == "en" and document.get("title_en") else document["language"]


def briefing_reading_href(document: dict, language: str = "ko") -> str:
    return document.get("editorial_en_href" if language == "en" else "editorial_href") or _pdf_variants(document, language)[0]["href"]


def briefing_has_editorial(document: dict, language: str = "ko") -> bool:
    return bool(document.get("editorial_en_href" if language == "en" else "editorial_href"))


def briefing_reading_target(document: dict, language: str = "ko") -> str:
    return "" if briefing_has_editorial(document, language) else ' target="_blank" rel="noopener"'


def _pdf_variants(document: dict, language: str) -> list[dict]:
    variants = document.get("pdf_variants") or [{"language": document["language"], "href": document["href"]}]
    return sorted(variants, key=lambda item: item["language"] != language)


def _pdf_actions(document: dict, language: str, *, detail: bool = False) -> str:
    en = language == "en"
    paired = bool(document.get("pdf_variants"))
    parts = []
    for variant in _pdf_variants(document, language):
        label = ({"ko": "Korean PDF", "en": "English PDF"} if en else {"ko": "한국어 PDF", "en": "영어 PDF"})[variant["language"]]
        # Keep the original Korean singleton wording, while identifying a
        # Korean-only file explicitly on English pages.
        read = f"Read {label}" if en else f"{label} 읽기" if paired else "PDF 읽기"
        download = f"Download {label}" if en else f"{label} 다운로드" if paired else "PDF 다운로드" if detail else "다운로드"
        css = ' class="briefing-read"' if detail else ""
        parts.append(f'<a{css} href="{escape(variant["href"])}" target="_blank" rel="noopener">{read} ↗</a> <a href="{escape(variant["href"])}" download>{download} ↓</a>')
    return " ".join(parts)


def render_calendar(documents: list[dict], month: str, language: str = "ko", *, prefix: str = "") -> str:
    """A Monday-first native table, also readable with scripting disabled."""
    en = language == "en"
    year, number = map(int, month.split("-"))
    days = {}
    for doc in briefing_documents(documents, prefix):
        days.setdefault(doc["date"], []).append(doc)
    rows = []
    for week in calendar.Calendar(firstweekday=0).monthdayscalendar(year, number):
        cells = []
        for day in week:
            if not day:
                cells.append('<td class="calendar-pad" aria-hidden="true"></td>')
                continue
            iso = f"{month}-{day:02d}"
            issues = days.get(iso, [])
            topic_label = (f"{len(issues)} briefings: " if en else f"브리핑 {len(issues)}건: ") + "; ".join(briefing_title(doc, language) for doc in issues)
            label = f"{iso} · " + (topic_label if issues else ("No registered briefing" if en else "등록된 브리핑 없음"))
            links = "".join(f'<a href="{escape(briefing_reading_href(doc, language))}" lang="{escape(briefing_title_language(doc, language))}"{briefing_reading_target(doc, language)} title="{escape(briefing_title(doc, language))}">{escape(briefing_title(doc, language))}</a>' for doc in issues)
            badge = f'<span class="day-count" aria-hidden="true">{len(issues)}</span>' if issues else ""
            cells.append(f'<td class="calendar-day{" has-briefing" if issues else ""}"><button class="day-select" type="button" data-date="{iso}" aria-label="{escape(label)}" aria-pressed="false"{" disabled" if not issues else ""}><span class="day-number">{day}</span>{badge}</button><div class="day-topics">{links}</div></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return "".join(rows)


def render_detail(documents: list[dict], language: str = "ko") -> str:
    return _render_detail(briefing_documents(documents), language)


def _render_detail(documents: list[dict], language: str = "ko") -> str:
    en = language == "en"
    if not documents:
        return '<p class="briefing-detail-empty">' + ("No registered briefing for this selection." if en else "선택한 조건에 등록된 브리핑이 없습니다.") + '</p>'
    cards = []
    for doc in documents:
        summary = (doc.get("summary_en") or doc["summary"]) if en else doc["summary"]
        summary_language = "en" if en and doc.get("summary_en") else doc["language"]
        tags = "".join(f'<span>{escape(tag)}</span>' for tag in doc["tags"])
        editorial = briefing_has_editorial(doc, language)
        reading = briefing_reading_href(doc, language)
        pdf_actions = _pdf_actions(doc, language, detail=True)
        read_label = ("Read briefing" if editorial else "Read PDF") if en else "브리핑 읽기"
        target = briefing_reading_target(doc, language)
        main_action = f'<a class="briefing-read" href="{escape(reading)}"{target}>{read_label} ↗</a> ' if editorial else ""
        cards.append(f'<article class="briefing-detail-issue"><h4 lang="{escape(briefing_title_language(doc, language))}"><a href="{escape(reading)}"{target}>{escape(briefing_title(doc, language))}</a></h4><p lang="{summary_language}">{escape(summary)}</p><div class="briefing-tags">{tags}</div>{main_action}{pdf_actions}</article>')
    return "".join(cards)


def render_briefings(documents: list[dict], base_url: str, language: str = "ko", navigation: str = "", asset_version: str = "", page_number: int = 1, *, calendar_data: bytes | None = None) -> str:
    en = language == "en"
    script_version = hashlib.sha256((Path(__file__).parent / "assets" / "briefings.js").read_bytes()).hexdigest()[:12]
    prefix = page_prefix("briefings", language, page_number)
    issues = briefing_documents(documents, prefix)
    months = calendar_months(issues)
    latest_month = months[0] if months else ""
    latest_date = issues[0]["date"] if issues else ""
    title = "Briefings" if en else "브리핑"
    description = ("Explore research briefings by publication date and topic. Choose a day on the calendar or browse the reading list."
                   if en else "날짜별로 연구의 흐름을 살펴봅니다. 달력에서 발행일과 주제를 확인하거나, 목록에서 읽을 브리핑을 찾으세요.")
    canonical = base_url + page_directory("briefings", language, page_number)
    alternate = prefix + page_directory("briefings", "ko" if en else "en", page_number)
    options = "".join(f'<option value="{month}">{month_label(month, language)}</option>' for month in months)
    weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] if en else list("월화수목금토일")
    headers = "".join(f'<th scope="col">{name}</th>' for name in weekdays)
    rows = []
    for doc in page_slice(issues, "briefings", page_number):
        summary = (doc.get("summary_en") or doc["summary"]) if en else doc["summary"]
        summary_language = "en" if en and doc.get("summary_en") else doc["language"]
        searchable = " ".join(str(doc.get(key, "")) for key in ("title", "title_en", "summary", "summary_en", "date")) + " " + " ".join(doc["tags"])
        tags = "".join(f'<span>{escape(tag)}</span>' for tag in doc["tags"])
        series = {"weekly-review": "Weekly review" if en else "주간 브리핑",
                  "daily-research": "Daily Research Brief", "daily-quantum": "Daily Quantum Brief",
                  "daily-quantum-exercise": "Daily Quantum Exercise"}[doc["series"]]
        pdf_language = " · ".join(
            ({"ko": "Korean PDF", "en": "English PDF"} if en else {"ko": "한국어 PDF", "en": "영어 PDF"})[variant["language"]]
            for variant in _pdf_variants(doc, language))
        reading = briefing_reading_href(doc, language)
        editorial_action = (f'<a href="{escape(reading)}">{"Read briefing" if en else "브리핑 읽기"} →</a>' if briefing_has_editorial(doc, language) else "")
        pdf_actions = _pdf_actions(doc, language)
        rows.append(f'''<article class="briefing-row" data-id="{escape(doc['id'])}" data-date="{escape(doc['date'])}">
          <div class="briefing-date"><time datetime="{doc['date']}">{doc['date']}</time><span>{series}</span></div>
          <div class="briefing-row-body"><h3 lang="{escape(briefing_title_language(doc, language))}"><a href="{escape(reading)}"{briefing_reading_target(doc, language)}>{escape(briefing_title(doc, language))}</a></h3><p lang="{summary_language}">{escape(summary)}</p><div class="briefing-tags">{tags}</div></div>
          <div class="briefing-row-actions"><span>{pdf_language}</span>{editorial_action}{pdf_actions}</div>
        </article>''')
    if calendar_data is None and any(doc.get("pdf_variants") for doc in issues):
        calendar_data = calendar_data_bytes(documents)
    payload = json.dumps(calendar_payload(issues, months) if calendar_data is None else calendar_descriptor(calendar_data, prefix, months), ensure_ascii=False, separators=(",", ":"))
    # Raw text script elements do not honor HTML entities. Escape their delimiters.
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    empty_message = "No briefings have been published yet." if en else "아직 등록된 브리핑이 없습니다."
    calendar_section = f'''<section class="briefing-calendar-wrap" aria-labelledby="briefing-calendar-title">
        <div class="briefing-calendar-heading"><button id="briefing-prev" type="button" aria-label="{'Previous month' if en else '이전 달'}"{' disabled' if len(months) < 2 else ''}>←</button><h2 id="briefing-calendar-title">{month_label(latest_month, language)}</h2><button id="briefing-next" type="button" aria-label="{'Next month' if en else '다음 달'}" disabled>→</button></div>
        <p class="briefing-calendar-help">{'Select a date to see its topics below. Topic links open the briefing; PDF links remain available.' if en else '날짜를 선택하면 주제가 표시됩니다. 제목을 누르면 브리핑을 읽을 수 있고 PDF도 따로 열 수 있습니다.'}</p>
        <table class="briefing-calendar" aria-labelledby="briefing-calendar-title"><thead><tr>{headers}</tr></thead><tbody id="briefing-calendar">{render_calendar(documents, latest_month, language, prefix=prefix)}</tbody></table>
        <p class="briefing-calendar-legend"><span aria-hidden="true">●</span> {'Published briefing · blank dates have no registered issue' if en else '브리핑 발행일 · 빈 날짜는 등록된 문서가 없습니다'}</p>
      </section>''' if months else f'<p class="briefing-detail-empty">{empty_message}</p>'
    detail = _render_detail([doc for doc in issues if doc["date"] == latest_date], language)
    return f'''<!doctype html><html lang="{language}"><head>
      <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
      <title>{title} | {SITE_NAME}</title><meta name="description" content="{description}">
      <link rel="canonical" href="{canonical}">
      <link rel="alternate" hreflang="ko" href="{base_url}{page_directory('briefings', 'ko', page_number)}"><link rel="alternate" hreflang="en" href="{base_url}{page_directory('briefings', 'en', page_number)}"><link rel="alternate" hreflang="x-default" href="{base_url}{page_directory('briefings', 'ko', page_number)}">
      <meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{description}"><meta property="og:url" content="{canonical}">
      <link rel="stylesheet" href="{prefix}assets/site.css?v={SITE_STYLES_VERSION}"><link rel="stylesheet" href="{prefix}assets/archive.css?v={asset_version}"><link rel="stylesheet" href="{prefix}assets/briefings.css?v={asset_version}">
      {search_head(prefix)}
      </head><body class="briefings-page">
      <header class="site-header"><nav class="topbar" aria-label="{'Main navigation' if en else '주요 링크'}">{render_brand_link(prefix)}<span class="topbar-links"><a href="{prefix}methods/">{'Editorial methods' if en else '작성·검증 원칙'}</a><a href="{alternate}" lang="{'ko' if en else 'en'}" hreflang="{'ko' if en else 'en'}">{'한국어' if en else 'English'}</a></span></nav>
      {navigation}{search_form(prefix, language, "briefings")}<section class="briefing-hero"><p class="section-kicker">Day by day · Research briefings</p><h1>{title}</h1><p>{description}</p><div class="briefing-hero-meta"><span>{str(len(issues)) + ' published briefings' if en else str(len(issues)) + '건의 브리핑'}</span>{f'<span>{"Latest issue" if en else "최근 발행"} <time datetime="{latest_date}">{latest_date}</time></span>' if latest_date else ''}<a href="#briefing-board">{'Browse list' if en else '목록으로 보기'} ↓</a></div></section></header>
      <main>{search_results(language)}
      <div class="briefing-tools" role="search">
        <label><span>{'Publication month' if en else '발행 월'}</span><select id="briefing-month"{' disabled' if not months else ''}>{options}</select></label>
        <label class="briefing-search legacy-search-hidden"><span>{'Search topics' if en else '주제 검색'}</span><input id="briefing-search" type="search" placeholder="{'Title, keyword or date…' if en else '제목, 키워드, 날짜로 검색…'}" autocomplete="off"></label>
        <label class="briefing-scope"><input id="briefing-all-months" type="checkbox"><span>{'All months' if en else '전체 기간'}</span></label><button type="button" id="briefing-reset">{'Reset' if en else '초기화'}</button>
      </div>
      <div class="briefing-layout">{calendar_section}<section class="briefing-detail" id="briefing-day-panel" aria-labelledby="briefing-day-heading"><p class="section-kicker">{'Selected day / preview' if en else '날짜별 브리핑'}</p><h3 id="briefing-day-heading">{latest_date or ('No issues yet' if en else '발행 대기')}</h3><div id="briefing-day-content">{detail}</div></section></div>
      <section class="briefing-board" id="briefing-board" aria-labelledby="briefing-board-title"><div class="briefing-board-heading"><div><p class="section-kicker">Reading list</p><h2 id="briefing-board-title">{'Briefing list' if en else '브리핑 목록'}</h2><p id="briefing-filter-label">{'Newest first' if en else '최신 발행순'}</p></div><button type="button" id="briefing-clear-day" hidden>{'Show whole month' if en else '월 전체 보기'}</button></div>
        <p id="briefing-count" role="status">{len(issues)} {'briefings' if en else '건의 브리핑'}</p><div id="briefing-list">{''.join(rows)}</div><div id="briefing-empty" class="briefing-empty"{' hidden' if issues else ''}><p>{'No matching briefings. Try another month or search all months.' if en else '조건에 맞는 브리핑이 없습니다. 다른 달을 선택하거나 전체 기간으로 검색해 보세요.'}</p></div>
        {pagination("briefings", language, page_number, len(issues))}
        <button type="button" id="briefing-more" class="archive-more" hidden>{'Show more briefings' if en else '브리핑 더 보기'}</button>
        <noscript><p>{'Use the page links to browse all briefings. Calendar selection and search require JavaScript.' if en else '페이지 링크로 전체 브리핑을 읽을 수 있습니다. 날짜 선택과 검색은 JavaScript를 켜면 사용할 수 있습니다.'}</p></noscript>
      </section><footer class="archive-note"><p>{'Dates follow each document’s publication date. PDFs retain their original language and content. Only publicly registered issues appear here.' if en else '달력은 문서에 표기된 발행일 기준입니다. 공개 등록된 브리핑만 표시하며, 각 PDF는 발행 당시의 내용으로 보관합니다.'}</p><a href="{prefix}archive/{'en/' if en else ''}">{'All-document archive' if en else '전체 자료 아카이브'} →</a></footer>
      </main>{pagination_script(prefix)}<script type="application/json" id="briefing-data">{payload}</script><script src="{prefix}assets/briefings.js?v={script_version}" defer></script>
      {search_script(prefix)}
      </body></html>'''


def validate_briefings(site_dir: Path, documents: list[dict]) -> list[str]:
    errors = []
    root = site_dir / "briefings"
    first_page = root / "index.html"
    paginated = first_page.is_file() and 'data-list-pagination' in first_page.read_text(encoding="utf-8")
    total = len(briefing_documents(documents))
    pages = page_count(total, "briefings") if paginated else 1
    expected_files = {page_path("briefings", lang, number).removeprefix("briefings/") for lang in ("ko", "en") for number in range(1, pages + 1)}
    editorial_files = {}
    for doc in project_briefing_documents(documents):
        if doc.get("series") not in BRIEFING_SERIES:
            continue
        try:
            ko_path, en_path = editorial_paths(doc["date"], doc["series"], doc["id"])
        except ValueError:
            errors.append(f"invalid briefing editorial registration: {doc['id']}")
            continue
        expected_paths = {ko_path, en_path}
        declared = doc.get("editorial_assets", {})
        if doc.get("editorial_href") or doc.get("editorial_en_href") or declared:
            if (doc.get("editorial_href") != ko_path
                    or doc.get("editorial_en_href") != en_path
                    or not isinstance(declared, dict) or set(declared) != expected_paths
                    or any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) for value in declared.values())
                    or editorial_files.keys() & declared.keys()):
                errors.append(f"invalid briefing editorial registration: {doc['id']}")
                continue
            editorial_files.update(declared)
            expected_files.update(path.removeprefix("briefings/") for path in declared)
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    if actual != expected_files:
        errors.append("briefing output differs from allowlist")
    for relative, digest in editorial_files.items():
        page = site_dir / relative
        if not page.is_file() or page.is_symlink() or hashlib.sha256(page.read_bytes()).hexdigest() != digest:
            errors.append(f"briefing editorial missing or changed: {relative}")
    for lang in ("ko", "en"):
        for number in range(1, pages + 1):
            relative = page_path("briefings", lang, number).removeprefix("briefings/")
            page = root / relative
            if not page.is_file():
                errors.append(f"missing briefing page: {relative}"); continue
            text = page.read_text(encoding="utf-8")
            match = re.search(r'<script type="application/json" id="briefing-data">(.*?)</script>', text, re.S)
            try:
                payload = json.loads(match.group(1)) if match else None
            except json.JSONDecodeError:
                payload = None
            prefix = page_prefix("briefings", lang, number)
            expected = briefing_documents(documents, prefix)
            if isinstance(payload, dict) and payload.get("format") in {"briefing-calendar-v1", "briefing-calendar-v2"}:
                raw = calendar_data_bytes(documents)
                for asset, content in calendar_assets(documents).items():
                    data_path = site_dir / asset
                    if not data_path.is_file() or data_path.is_symlink() or data_path.read_bytes() != content:
                        errors.append(f"briefing calendar asset missing or changed: {relative}: {asset}")
                expected_payload = calendar_descriptor(raw, prefix, calendar_months(expected))
            else:
                expected_payload = calendar_payload(expected, calendar_months(expected))
            if payload != expected_payload:
                errors.append(f"briefing data differs from public registry: {relative}")
            cards = page_slice(expected, "briefings", number) if paginated else expected
            if paginated and re.findall(r'class="briefing-row" data-id="([^"]+)"', text) != [row["id"] for row in cards]:
                errors.append(f"briefing page cards differ from registered slice: {relative}")
            for doc in cards:
                for variant in _pdf_variants(doc, lang):
                    if f'href="{escape(variant["href"])}"' not in text:
                        errors.append(f"briefing PDF absent from {relative}: {doc['id']}: {variant['language']}")
                if f'href="{escape(briefing_reading_href(doc, lang))}"' not in text:
                    errors.append(f"briefing reading link absent from {relative}: {doc['id']}")
    for name in ("briefings.css", "briefings.js"):
        source = Path(__file__).parent / "assets" / name
        output = site_dir / "assets" / name
        if not output.is_file() or output.read_bytes() != source.read_bytes():
            errors.append(f"briefing asset missing or changed: {name}")
    return errors
