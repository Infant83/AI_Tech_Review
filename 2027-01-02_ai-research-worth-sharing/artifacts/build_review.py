"""Regenerate the two publication sources with Python Markdown 3.10.2."""
from pathlib import Path
from html import escape as esc
import json
import re
import shutil
import markdown
from render_figures import fragments

ART = Path(__file__).resolve().parent
ROOT = ART.parent
BASE = "https://infant83.io/AI_Tech_Review/"
URL = BASE + "reviews/" + ROOT.name + "/"
R = json.loads((ROOT.parent / "publication" / "reviews" / (ROOT.name + ".json")).read_text())["review"]
META = json.loads((ART / "publication-metadata.json").read_text())
MODELS = [role for record in ("ai-model-provenance.json",)
          for role in json.loads((ART / record).read_text())["roles"]]
assert all(m["evidence_kind"] == "turn_context" and m["model_id"] in R["ai_model"] and m["reasoning_effort"] in R["ai_model"] for m in MODELS)
BRAND = "Agentic Tech Review Letters"

def render(lang):
    ko = lang == "ko"
    def tr(k, e): return k if ko else e
    text = (ROOT / "reports" / f"review_{lang}.md").read_text()
    title, dek = text.splitlines()[0][2:], text.splitlines()[2].strip("*")
    desc = META[lang]["description"]
    if ko: assert [title,dek,desc] == [R[k] for k in ("title","subtitle","summary")]
    article = markdown.markdown(text.split("\n\n", 2)[2], extensions=["tables", "sane_lists"])
    body,refs = article.split("<h2>"+tr("참고문헌","References")+"</h2>")
    cited = []
    def cite(m):
        numbers = m[1].split(",")
        cited.extend(map(int,numbers))
        return '<span class="cite">[' + ",".join(f'<a role="doc-biblioref" href="#ref-{n}">{n}</a>' for n in numbers) + ']</span>'
    body = re.sub(r"\[(\d+(?:,\d+)*)\]",cite,body.replace("../artifacts/",""))
    refs = re.sub(r"<p>\[(\d+)\]",r'<p id="ref-\1">[\1]',refs)
    assert list(dict.fromkeys(cited)) == list(range(1,17))
    assert re.findall('id="ref-([0-9]+)"',refs)==[str(i) for i in range(1,17)]
    assets = ["hero.webp"]
    for marker,markup in fragments(lang).items():
        key = "<p>[["+marker+"]]</p>"
        assert body.count(key) == 1, key
        body = body.replace(key, markup)
    web_url = URL+tr("","en/")+"#fig2"
    web_text = tr("웹에서 명단을 바꿔 보고 가상 자료 내려받기", "Try the interactive example and download the records")
    body = body.replace('<p class="af-download">',f'<p class="print-example"><a href="{web_url}">{web_text}</a></p><p class="af-download">')
    cover = tr("책장이 산맥으로 접힌 자리에서 두 사람이 봉우리 위에 투명한 격자를 펼친다.", "Two people unfold a transparent grid above a peak formed by the pages of a book.")
    caption = tr("한 사람이 정상에서 알아본 길이 다른 사람을 또 다른 봉우리로 이끈다. PRL 사설의 비유에서 착안한 AI 생성 삽화다.", "A route spotted from one summit can lead someone else to another. AI-generated illustration inspired by the closing image in the PRL editorial.")
    body = f'<figure class="hero"><img src="hero.webp" width="1664" height="936" alt="{cover}"><figcaption>{caption}</figcaption></figure>' + body
    script = (ART / "figures.js").read_text()
    body = re.sub(r'<h2>',r'</div><div class="leaf"><h2>',body)
    editor = R[tr("responsible_editor","responsible_editor_en")]
    model = R[tr("ai_model_ko","ai_model")]
    agent = " · ".join(a["name"]+" — "+a[tr("role_ko","role")] for a in R["agents"])
    rows = [
        (tr("책임 편집자","Responsible editor"),editor),
        (tr("AI 시스템","AI system"),"OpenAI Codex · " + model),
        (tr("에이전트 역할","Agent roles"),agent),
        (tr("편집·검수 방법서 기본판","Editorial/checking method"),"AI Tech Review Editorial Harness 2026.08"),
        (tr("이번에 적용한 보완","Applied supplements"),tr("2026-11-27 문체·그림 출처·모델 기록 보완","2026-11-27 updates on prose, figure sources and model records")),
        (tr("이번 원고 판본","Current manuscript"),tr("2027-01-02 개정 · QARL v1.3.4 감수","Revised 2027-01-02 · QARL v1.3.4 review")),
        (tr("공방 조직·운영 근거","Atelier organization/operations"),tr("ATRL 편집부(AEDAUT) · 운영팀(ADOPT)","ATRL Editorial (AEDAUT) and Operations (ADOPT)")),
        (tr("검증 범위","Verification scope")," ".join(R[tr("verification_scope_ko","verification_scope")])),
        (tr("사람 검토 기록","Human review record"),R[tr("human_review_level_ko","human_review_level")]),
        (tr("근거 기준일","Evidence cutoff"),R["evidence_cutoff"])]
    dl="".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k,v in rows)
    note=esc(R[tr("disclosure_note_ko","disclosure_note_en")])
    url, other = URL+tr("","en/"),URL+tr("en/","")
    doc = f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="author" content="{editor}"><meta name="evidence-cutoff" content="{R['date']}">
<meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{URL}hero.webp"><meta property="article:published_time" content="{R['date']}"><meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}"><link rel="alternate" hreflang="ko" href="{URL}"><link rel="alternate" hreflang="en" href="{URL}en/"><link rel="alternate" hreflang="x-default" href="{URL}"><link rel="stylesheet" href="review.css">
</head><body><header><a class="brand" href="{BASE}">{BRAND.upper()}</a><nav aria-label="{tr('언어와 다운로드','Language and downloads')}"><span lang="{lang}" aria-current="page">{tr("한국어","English")}</span><a href="{other}" hreflang="{tr("en","ko")}">{tr("English","한국어")}</a><a href="review_{lang}.pdf">PDF ↓</a><a href="{BASE}methods/">{tr('작성 원칙','Methods')}</a></nav></header>
<main class="paper"><article><div class="leaf"><div class="issue-meta">REVIEW &nbsp; / &nbsp; {R["date"]} &nbsp; / &nbsp; {tr("2027 신년 기획","NEW YEAR ESSAY 2027")}</div>
<h1>{esc(title)}</h1><p class="dek">{esc(dek)}</p>
<p class="byline-disclosure">{editor} · {tr("AI 보조 작성 · 근거 기준일","AI-assisted · Evidence through")} {R["date"]} · <a href="#authoring-disclosure">{tr("작성·검증 정보","Production and verification")}</a></p>
{body}</div>
<div class="leaf end"><h2 id="references">{tr('참고문헌','References')}</h2><div class="references">{refs}</div>
<!-- AI Tech Review Authoring Disclosure --><section id="authoring-disclosure" class="authoring-disclosure"><h2>{tr('작성·검증 정보','How this review was made')}</h2><dl>{dl}</dl><p>{note} <a href="{BASE}methods/">{tr('작성·검증 원칙','Methods and verification')}</a></p></section><!-- End AI Tech Review Authoring Disclosure --></div>
</article><div class="downloads"><a href="review_{lang}.pdf">{tr("한국어 PDF 내려받기","Download English PDF")}</a><a href="{other}">{tr("English version","한국어판")}</a></div></main><script>{script}</script></body></html>
'''
    dest=ROOT/"dist"/tr("","en")
    dest.mkdir(parents=True,exist_ok=True)
    for f in assets: shutil.copyfile(ART/f,dest/f)
    (dest/"review.css").write_text((ART/"review.css").read_text() + "\n" + (ART/"figures.css").read_text())
    (dest/"index.html").write_text(doc)
    return refs

if __name__=="__main__":
    assert render("ko")==render("en")
