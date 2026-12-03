"""Package the revised manuscripts in the September 25 article's own web layout.

Templates derive from the recorded baseline, preserving its CSS, navigation and
two-column structure. This adapter uses the shared Markdown parser and flat-file
packager. PDF production and public-site publication remain separate steps.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import html
import json
import re
import shutil
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
TOPIC = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

from ai_model_provenance import render_disclosure, validate_public_provenance
from html_to_dist import package_html
from markdown_to_html import build_context, build_markdown_html, render_link_items
from publish_public_site import inject_public_metrics, public_metrics_scripts

AI_MODEL_TOKEN = "{{AI_MODEL_DISCLOSURE}}"
HEADING_RE = re.compile(r'<h([2-4]) id="([^"]+)">(.*?)</h\1>', re.S)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_assets(settings: dict) -> None:
    # The original hero remains byte-identical. Evidence-summary labels may be
    # corrected for this revision, as explicitly recorded in the settings.
    for name, record in settings["protected_assets"].items():
        if digest(TOPIC / "artifacts" / name) != record["sha256"]:
            raise ValueError("Protected article image changed: " + name)
    for name in settings["expected_images"]:
        if not (TOPIC / "artifacts" / name).is_file():
            raise ValueError("Required article image is missing: " + name)


def legacy_headings(body: str, toc: str, settings: dict, language: str) -> tuple[str, str]:
    aliases = settings["legacy_anchors"][language]
    occupied = set(re.findall(r'\bid="([^"]+)"', body))
    generated = {}

    def heading(match: re.Match) -> str:
        level, identifier, content = match.groups()
        label = " ".join(html.unescape(re.sub(r"<[^>]+>", "", content)).split())
        # The old Korean renderer used generic IDs such as _1 and _2. Prefix
        # current heading IDs so these legacy URLs can stay at their correct
        # continuing discussion even when the new heading order changes.
        current = "section-" + identifier
        if current in occupied:
            raise ValueError("Conflicting current heading ID: " + current)
        occupied.add(current)
        generated[identifier] = current
        prefix = "".join(
            '<span class="legacy-anchor" id="' + html.escape(old, quote=True)
            + '" aria-hidden="true"></span>'
            for old in aliases.get(label, [])
        )
        return prefix + f'<h{level} id="{html.escape(current, quote=True)}">{content}</h{level}>'

    body = HEADING_RE.sub(heading, body)
    for old, current in generated.items():
        for quote in ('"', "'"):
            body = body.replace(f'href={quote}#{old}{quote}', f'href={quote}#{current}{quote}')
            toc = toc.replace(f'href={quote}#{old}{quote}', f'href={quote}#{current}{quote}')
    return body, toc


def model_disclosure(source: Path, provenance: dict, language: str) -> tuple[str, str]:
    raw = source.read_text(encoding="utf-8")
    if raw.count(AI_MODEL_TOKEN) != 1:
        raise ValueError("Each source manuscript must contain exactly one " + AI_MODEL_TOKEN)
    text = render_disclosure(provenance, language)
    rendered, _ = build_markdown_html(text)
    if not (rendered.startswith("<p>") and rendered.endswith("</p>")):
        raise ValueError("Expected a single-paragraph saved model disclosure")
    return text, rendered[3:-4]


def finalize_body(body: str, settings: dict, language: str) -> str:
    label = "Scroll table horizontally" if language == "en" else "표 좌우로 보기"
    body = body.replace(
        "<table>", '<div class="table-scroll" tabindex="0" role="region" aria-label="'
        + label + '"><table>'
    ).replace("</table>", "</table></div>")
    body = re.sub(
        r'<p>(<img\b[^>]+>)</p>\s*<p><em>((?:Figure|그림) \d+\..*?)</em></p>',
        r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S
    )
    body = re.sub(r'<li><span id="(ref-[1-4])"></span>\s*', r'<li id="\1">', body)
    body = re.sub(r'<ol>\s*(<li id="ref-1">)', r'<ol class="references">\1', body)
    body = body.replace('<a href="#ref-', '<a class="citation" href="#ref-')
    images = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)
    names = [Path(urlsplit(html.unescape(url)).path).name for url in images]
    if sorted(names) != sorted(settings["expected_images"]):
        raise ValueError("Keep exactly the original hero and evidence-summary images")
    return body


def apply_template(template: str, values: dict[str, str]) -> str:
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    if re.search(r"\{\{[A-Z_]+\}\}", template):
        raise ValueError("An unfilled template field remains")
    return template


def check_fragments(output: str, settings: dict, language: str) -> None:
    identifiers = re.findall(r'\bid="([^"]+)"', output)
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Duplicate fragment IDs in " + language + " output")
    missing = set(settings["original_ids"][language]) - set(identifiers)
    if missing:
        raise ValueError("Map retired fragments to their continuing discussion: " + ", ".join(sorted(missing)))
    absent = {html.unescape(value) for value in re.findall(r'href="#([^"]+)"', output)} - set(identifiers)
    if absent:
        raise ValueError("Unresolved article fragments: " + ", ".join(sorted(absent)))


def main() -> None:
    settings = json.loads((SCRIPT_DIR / "rendering-settings.json").read_text(encoding="utf-8"))
    provenance_path = ROOT / settings["ai_provenance"]
    if not provenance_path.is_file():
        raise ValueError("The saved final AI model provenance record is required")
    provenance = validate_public_provenance(json.loads(provenance_path.read_text(encoding="utf-8")))
    verify_assets(settings)
    base = settings["canonical_base"] + "reviews/" + TOPIC.name + "/"
    for language, suffix, subdir in [("ko", "", ""), ("en", "_en", "en")]:
        source = TOPIC / "reports" / f"{TOPIC.name}_final_review{suffix}.md"
        disclosure, disclosure_html = model_disclosure(source, provenance, language)
        context = build_context(source, "final-review")
        body = context.body_html
        if body.count(AI_MODEL_TOKEN) != 1:
            raise ValueError("The source disclosure token was not preserved by Markdown parsing")
        body = body.replace(AI_MODEL_TOKEN, disclosure_html)
        body, toc = legacy_headings(body, context.toc_html, settings, language)
        body = finalize_body(body, settings, language)
        meta = (
            "Materials AI &middot; Original 25 September 2026 &middot; Revised 4 December 2026 &middot; Evidence cutoff 24 September 2026"
            if language == "en" else
            "Materials AI &middot; 원 발행 2026.09.25 &middot; 개정 2026.12.04 &middot; 근거 기준 2026.09.24"
        )
        footer = (
            "Agentic Tech Review Letters &middot; Editorial revision 4 December 2026. Original publication and evidence cutoff retained."
            if language == "en" else
            "Agentic Tech Review Letters &middot; 2026년 12월 4일 편집 개정. 원 발행일과 근거 기준일을 보존했습니다."
        )
        title_id = settings["title_ids"][language]
        values = {
            "TITLE": html.escape(context.title), "TITLE_ID": html.escape(title_id, quote=True),
            "DESCRIPTION": html.escape(context.subtitle, quote=True), "AUTHOR": html.escape(context.author, quote=True),
            "CANONICAL": base + ("en/" if language == "en" else ""),
            "ALTERNATE_KO": base, "ALTERNATE_EN": base + "en/", "ALTERNATE_DEFAULT": base,
            "SOCIAL_IMAGE": base + "generative_validation_hero-web.webp",
            "PUBLISHED_DATE": settings["original_publication"], "MODIFIED_DATE": settings["revision_date"],
            "ARTICLE_BODY": '<p class="meta">' + meta + "</p>\n" + body,
            "REVISION_FOOTER": footer, "TOC": toc,
            "LINK_ITEMS": render_link_items([link for link in context.links if not link.href.startswith("#")], language),
        }
        template = (SCRIPT_DIR / f"web-template-{language}.html").read_text(encoding="utf-8")
        output = apply_template(template, values)
        output = output.replace("</style>", """
    .table-scroll{max-width:100%;margin:24px 0;overflow-x:auto;-webkit-overflow-scrolling:touch}
    .table-scroll table{display:table;min-width:100%;margin:0}
    .table-scroll:focus-visible{outline:2px solid var(--teal);outline-offset:4px}
    .legacy-anchor,.references li,.reference-list li,li[id^="ref-"],h1,h2,h3,h4{scroll-margin-top:110px}
    main figure{margin:28px 0}
    .final-article figure img{max-width:100%;height:auto}
    .final-article figcaption{margin-top:10px;color:var(--muted);font-size:.94rem;line-height:1.65}
    .reference-list,.references,.final-article{overflow-wrap:anywhere}
    .citation{white-space:nowrap}
    .meta{color:var(--muted);font-size:.92rem!important}
    .topline-actions{min-width:0;flex-wrap:wrap;justify-content:flex-end}
    .topline-actions>a:last-child{max-width:100%;overflow-wrap:anywhere}
    @media(max-width:680px){.topline-actions{justify-content:flex-start}}
  </style>""", 1)
        check_fragments(output, settings, language)
        source_html = source.with_suffix(".html")
        source_html.write_text(output, encoding="utf-8")
        result = package_html(source_html, TOPIC / "dist" / subdir)
        if result.missing_refs:
            raise ValueError("Missing packaged article assets: " + ", ".join(result.missing_refs))
        # The shared packager has already flattened each downloadable Markdown
        # copy. Resolve the same saved disclosure in those copies, leaving the
        # reproducible source manuscript's exact token in place.
        packaged_md = TOPIC / "dist" / subdir / source.name
        if not packaged_md.is_file():
            raise ValueError("The article Markdown download was not packaged")
        markdown = packaged_md.read_text(encoding="utf-8")
        if markdown.count(AI_MODEL_TOKEN) != 1:
            raise ValueError("The packaged Markdown disclosure token is missing")
        packaged_md.write_text(markdown.replace(AI_MODEL_TOKEN, disclosure), encoding="utf-8")
        if language == "en":
            shutil.copy2(packaged_md, TOPIC / "dist" / source.name)
        prefix = "../../../" if language == "en" else "../../"
        metrics = public_metrics_scripts(prefix, fallback_config=settings["public_metrics"][language])
        for destination in [source_html, result.html_output, result.index_output]:
            if destination is not None:
                destination.write_text(inject_public_metrics(destination.read_text(encoding="utf-8"), prefix, published_html=metrics), encoding="utf-8")
    verify_assets(settings)
    print("Built the two article pages; hero, historical dates and legacy fragments retained")


if __name__ == "__main__":
    main()
