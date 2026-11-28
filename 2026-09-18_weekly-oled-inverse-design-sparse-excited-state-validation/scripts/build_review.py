"""Compile the two existing manuscripts into the article's original web layout.

The fixed templates preserve the existing CSS and navigation. Shared Markdown
and dist packagers perform body parsing and asset copying; the public publisher
remains responsible for its standard authorship and model colophon.
"""
from pathlib import Path
import hashlib
import html
import json
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
TOPIC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from markdown_to_html import build_context
from html_to_dist import package_html
from publish_public_site import inject_public_metrics, public_metrics_scripts


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    settings = json.loads(Path(__file__).with_name("rendering-settings.json").read_text())
    for name, record in settings["protected_assets"].items():
        if digest(TOPIC / "artifacts" / name) != record["sha256"]:
            raise ValueError("Existing scientific image changed: " + name)
    for lang, suffix, subdir in [("ko", "", ""), ("en", "_en", "en")]:
        source = TOPIC / "reports" / f"{TOPIC.name}_final_review{suffix}.md"
        context = build_context(source, "final-review")
        body = context.body_html
        aliases = settings["legacy_anchors"][lang]
        used = set(re.findall(r'\bid="([^"]+)"', body))

        def heading(match):
            level, identifier, content = match.groups()
            label = html.unescape(re.sub("<[^>]+>", "", content))
            prefix = ""
            for old in aliases.get(label, []):
                if old not in used:
                    prefix += f'<span class="legacy-anchor" id="{html.escape(old, quote=True)}" aria-hidden="true"></span>'
                    used.add(old)
            return prefix + f'<h{level} id="{identifier}">{content}</h{level}>'
        body = re.sub(r'<h([2-4]) id="([^"]+)">(.*?)</h\1>', heading, body, flags=re.S)
        title_id = settings["original_headings"][lang][0]["id"]
        title = f'<h1 id="{html.escape(title_id, quote=True)}">{html.escape(context.title)}</h1>'
        for identifier in settings["intro_anchors"][lang]:
            title += f'<span class="legacy-anchor" id="{html.escape(identifier, quote=True)}" aria-hidden="true"></span>'
            used.add(identifier)
        used.add(title_id)
        expected = {row["id"] for row in settings["original_headings"][lang] if row["id"]}
        if expected - used:
            raise ValueError("Map retired headings to their continuing discussion: " + ", ".join(sorted(expected - used)))
        label = "Scroll table horizontally" if lang == "en" else "\ud45c \uc88c\uc6b0\ub85c \ubcf4\uae30"
        body = body.replace("<table>", f'<div class="table-scroll" tabindex="0" role="region" aria-label="{label}"><table>').replace("</table>", "</table></div>")
        # Keep each original scientific image with its actual caption.
        body = re.sub(
            r'<p>(<img\b[^>]+>)</p>\s*<p><em>((?:Figure|\uadf8\ub9bc) \d+\..*?)</em></p>',
            r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S)
        if len(re.findall(r"<img\b", body)) != 3:
            raise ValueError("Keep the three original article images")
        meta = ('Materials AI &middot; Original 18 September 2026 &middot; Revised 29 November 2026 &middot; Evidence cutoff 17 September 2026'
                if lang == "en" else
                'Materials AI &middot; \uc6d0 \ubc1c\ud589 2026.09.18 &middot; \uac1c\uc815 2026.11.29 &middot; \uadfc\uac70 \uae30\uc900 2026.09.17')
        template = Path(__file__).with_name(f"web-template-{lang}.html").read_text()
        output = template.replace("{{ARTICLE_BODY}}", f'<p class="meta">{meta}</p>\n{title}\n{body}')
        footer = ('Agentic Tech Review Letters &middot; Editorial revision 29 November 2026. Original publication and evidence cutoff retained.'
                  if lang == "en" else
                  'Agentic Tech Review Letters &middot; 2026\ub144 11\uc6d4 29\uc77c \ud3b8\uc9d1 \uac1c\uc815. \uc6d0 \ubc1c\ud589\uc77c\uacfc \uadfc\uac70 \uae30\uc900\uc77c\uc744 \ubcf4\uc874\ud588\uc2b5\ub2c8\ub2e4.')
        output = output.replace("{{REVISION_FOOTER}}", footer)
        output = output.replace("</style>", """
        .table-scroll{max-width:100%;overflow-x:auto}
        .table-scroll:focus-visible{outline:2px solid var(--teal);outline-offset:4px}
        .legacy-anchor,.references li{scroll-margin-top:110px}
        main figure{margin:28px 0}
        figcaption{color:#5b6780;line-height:1.65}
        .reference-list, main{overflow-wrap:anywhere}
        .citation{white-space:nowrap}
        </style>""", 1)
        if "{{" in output:
            raise ValueError("An unfilled template field remains")
        source.with_suffix(".html").write_text(output)
        result = package_html(source.with_suffix(".html"), TOPIC / "dist" / subdir)
        if result.missing_refs:
            raise ValueError(result.missing_refs)
        # Preserve the two existing downloadable Markdown aliases.
        shutil.copy2(source, TOPIC / "dist" / source.name)
        prefix = "../../../" if lang == "en" else "../../"
        metrics = public_metrics_scripts(prefix, fallback_config=settings["public_metrics"][lang])
        for destination in [source.with_suffix(".html"), result.html_output, result.index_output]:
            if destination is not None:
                destination.write_text(inject_public_metrics(destination.read_text(), prefix, published_html=metrics))
    for name, record in settings["protected_assets"].items():
        if digest(TOPIC / "artifacts" / name) != record["sha256"]:
            raise ValueError("An original image changed during packaging")
    print("Built the two existing article pages from Markdown; images and historical dates retained")


if __name__ == "__main__":
    main()

