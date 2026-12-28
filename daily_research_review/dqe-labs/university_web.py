"""Offline companion to the TeX course. Previews use only saved, checked outputs."""
from html import escape as h
import sys
from xml.etree import ElementTree

import mistune
from course import root, get, wind

sys.path.insert(0, str(root/'scripts'))
from dqe_directory import directory, topic_info

STYLE = (wind/'dist/index.html').read_text(encoding='utf-8').split('<style>',1)[1].split('</style>',1)[0]
EXTRA = """
*{box-sizing:border-box}
.links{display:flex;flex-wrap:wrap;gap:0 1rem;font-size:14px}
.links a{padding:.45rem 0}.links a:first-child{font-weight:700}
.tools{font-size:15px}.kicker{margin-top:1.45rem}.lede{font-size:1rem;max-width:68ch}
h1{max-width:23em}main a[href^="#"]{text-underline-offset:3px}
.read pre{padding:1em;font-size:14px;overflow:auto;line-height:1.65;border-radius:4px}
.read pre.input{background:#f1f5f6;color:#173646;border-left:3px solid #9eb5c0}
.read pre.output{border:1px solid #cbdfdc;color:#15514f;background:#fff}
.read pre code{background:transparent;padding:0;color:inherit;font-size:inherit;white-space:pre}
.read figure{margin:1rem 0;overflow:auto}.read svg{display:block}.read .narrow{display:none}
@media(max-width:720px){
.read figure svg{display:none}
.read .narrow{display:block;background:#f1f6f7;font-size:14px;padding:1rem;border-radius:6px}
.read .key{display:flex;flex-wrap:wrap;gap:.3rem .9rem;font-size:13px}
.read .key span:before{content:"";display:inline-block;width:12px;height:9px;margin-right:5px;background:#bdd0dd}
.read .key span:last-child:before{background:#007268}
.read .case{display:flex;justify-content:space-between;gap:.5rem;margin:.7rem 0 .15rem;align-items:baseline}
.read .case span{font-variant-numeric:tabular-nums;white-space:nowrap}
.read .bar{height:21px;display:flex;align-items:center;background:linear-gradient(to right,#bdd0dd var(--p),#fff var(--p));border-bottom:1px solid #b4c5cc}
.read .bar i{display:block;height:11px;background:#007268}
.read .axis{display:flex;justify-content:space-between;font-size:12px;color:#435e6a}
}
.read .mathline{padding:1rem;border-inline-start:3px solid #007268;background:#eff8f6}
.read details{margin:1em 0}.read summary{cursor:pointer;color:#00665c;font-weight:700}
.read{overflow-wrap:anywhere;word-break:keep-all}.read .links{margin-bottom:1.35rem}
.read .note{color:#3c5968;font-size:15px}.read li{margin-bottom:.4rem}
@media(max-width:500px){.read pre{font-size:13px}.read h1{font-size:26px}.lab-nav{flex-wrap:wrap}}
"""
MARKDOWN = mistune.create_markdown(escape=True)
MATH = """<p>행 번호는 0부터 시작한다. pᵢ는 그 행을 고를 확률, zᵢ는 그 행에서 표시할 비율이다.
주소 i에서 |0⟩을 Rᵧ(θᵢ)로 돌리면 |1⟩의 진폭은 sin(θᵢ/2)이다.</p>
<div class="mathline">θᵢ = 2 arcsin √zᵢ &nbsp; · &nbsp; P(i, 1) = pᵢ sin²(θᵢ/2)
&nbsp; · &nbsp; a = P(1) = ∑ᵢ pᵢ zᵢ</div>
<p>0 ≤ θᵢ ≤ π 범위를 쓴다. pᵢ = 0이면 그 행의 기여분은 0이다. 이때 표본에서 그 행의 조건부확률을 추정할 수 없다.</p>"""


def page(lang, title, nav, body, css=''):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · DQE · ATRL</title><style>{STYLE}{EXTRA}</style></head><body>
<nav class="lab-nav"><b>ATRL · DQE LABS</b>{nav}</nav>
<main class="{css}">{body}</main><footer class="credits">Agentic Tech Review Letters · AEDAUT</footer></body></html>"""


def narrow_plot(svg):
    """Reflow the checked SVG. Keep a common 0–1 axis even for very small values."""
    el = ElementTree.fromstring(svg)
    bars = el.findall('.//{*}rect')[1:]
    rows = el.findall('.//{*}text')[4:-5]
    assert len(rows) == len(bars)
    blocks = ['<div class="narrow"><div class="key"><span>행 선택 확률 p</span><span>표시된 몫 p × z</span></div>']
    for i in range(0,len(bars),2):
        p, joint = (float(rect.attrib['width'])/370 for rect in bars[i:i+2])
        label, printed = (h(node.text) for node in rows[i:i+2])
        assert abs(float(printed)-joint)<5.01e-7
        blocks.append(f'<div class="case"><b>{label}</b><span>{printed}</span></div>'
                      f'<div class="bar" style="--p:{100*p}%"><i style="width:{100*joint}%"></i></div>')
    return ''.join(blocks)+'<div class="axis"><span>0</span><span>0.5</span><span>1</span></div></div>'


def preview(path, nb, unit, solution):
    number = unit.num
    name = '해설' if solution else '학생 실습'
    jump = 5 + 3*(unit.i-1)
    blocks = [f"""<p class="kicker">DQE &nbsp; / &nbsp; {number} &nbsp; / &nbsp; {name} 미리보기</p>
<div class="links"><a download href="{path.name}">노트북 내려받기 ↓</a>
<a download href="{path.stem}.qmod">Qmod ↓</a><a href="exercise.pdf">원문 문제</a>
<a href="../../tex/main.pdf#page={jump}">강의노트 {jump}쪽</a></div>
<p class="note">저장된 실행 결과입니다. 직접 값을 바꾸려면 <a href="../../start.html">설치 안내</a>에 따라 JupyterLab에서 노트북을 여세요.</p>"""]
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            prefix, sep, rest = cell.source.partition("행 번호는 0부터 시작한다.")
            # A particle immediately after a closing punctuation mark can hide the bold span.
            prefix = prefix.replace("**의 환산식은", "** 항목의 환산식은").replace("**의 표시 비율", "** 행의 표시 비율")
            blocks.append(MARKDOWN(prefix))
            if sep:
                assert rest.rstrip().endswith("추정할 수 없다.") and r'\theta_i' in rest
                blocks.append(MATH)
            continue
        source = '<pre class="input"><code>'+h(cell.source)+'</code></pre>'
        if cell.metadata.get('jupyter',{}).get('source_hidden'):
            source = '<details><summary>직접 풀어 본 뒤 검산 코드 보기</summary>'+source+'</details>'
        if 'def profile(labels, weights, marked)' in cell.source:
            source = '<details><summary>그림을 그리는 Python 코드</summary>'+source+'</details>'
        blocks.append(source)
        for o in cell.outputs:
            if o.output_type == "stream":
                blocks.append('<pre class="output">'+h(o.text)+'</pre>')
            else:
                svg = o.data["image/svg+xml"]
                blocks.append('<figure aria-label="행별 선택확률과 결합확률">'+svg+narrow_plot(svg)+'</figure>')
    other, label = ('lab','학생 실습으로 돌아가기') if solution else ('solution','다 푼 뒤 해설 보기')
    blocks.append(f'<p><a href="{number}-{other}.html">{label} →</a></p>')
    nav = f'<a href="../../index.html#lab-{number}">전체 강의</a>'
    path.with_suffix('.html').write_text(page('ko',name+' · '+unit.title,nav,''.join(blocks),'read'),encoding='utf-8')


def index(en, sdk):
    def t(a,b):
        return b if en else a
    lang = t('ko','en')
    title = t("양자계산과 의사결정", "Quantum computing for decision making")
    rows = []
    for i in range(1,25):
        u = get(i)
        pre = f'notebooks/{u.num}/{u.num}'
        key = u.issue['id']
        jump = 5 + 3*(i-1)
        rows.append((key,f"""<li id="lab-{u.num}">
          <h3><span>{u.num}</span><a href="{pre}-lab.html">{h(t(u.title,u.title_en))}</a></h3>
          {topic_info(key,lang)}
          <div class="links">
            <a href="tex/main.pdf#page={jump}">{t('교재','Notes')} {jump}{t('쪽','')}</a>
            <a href="notebooks/{u.num}/exercise.pdf">{t('원문','Exercise')} · {u.date}</a>
            <a href="{pre}-lab.html">{t('실습 미리보기','Preview')}</a>
            <a download href="{pre}-lab.ipynb">{t('학생용','Lab')} ↓</a>
            <a href="{pre}-solution.html">{t('해설 보기','Solution preview')}</a>
            <a download href="{pre}-solution.ipynb">{t('해설용','Solution')} ↓</a>
          </div></li>"""))
    alt = f'<a hreflang="{t("en","ko")}" href="{t("en.html","index.html")}">{t("English","한국어")}</a>'
    body = f"""<p class="kicker">DAILY QUANTUM EXERCISE &nbsp; / &nbsp; 24 LABS</p>
<h1>{title}</h1><p class="lede">{t('배송 경로를 고르거나 풍력 입찰액을 정할 때, 회로의 어느 값을 읽어야 할까요? 문제를 먼저 풀고 한 행의 회전각을 고쳐 판단이 달라지는지 살펴보세요.', 'Which measurement informs a delivery route or a wind bid? Solve the exercise, repair one rotation and see whether your decision changes. Notes and notebooks are in Korean.')}</p>
<div class="tools"><a href="notebooks/01/01-lab.html">{t('1강 시작','Start with 01')} →</a>
<a href="tex/main.pdf">{t('교재 80쪽','Notes · 80 pp.')}</a>
<a href="start.html">{t('설치와 실행','Set up')} · Classiq {sdk}</a>
<a href="quality.html">{t('검증 범위','Review scope')}</a></div>
<section id="dqe" aria-label="{t('강의 목차','Course directory')}">{directory(rows,lang)}</section>"""
    return page(lang,title,alt,body)


def landing(out,sdk):
    for en,filename in [(False,'index.html'),(True,'en.html')]:
        (out/filename).write_text(index(en,sdk),encoding='utf-8')
    for source,dest,title in [('README.md','start.html','설치와 실행'),('QUALITY.md','quality.html','검증 범위')]:
        content = MARKDOWN((out/source).read_text(encoding='utf-8')).replace('href="QUALITY.md"', 'href="quality.html"')
        (out/dest).write_text(page('ko',title,'<a href="index.html">전체 강의</a>',content,'read'),encoding='utf-8')
