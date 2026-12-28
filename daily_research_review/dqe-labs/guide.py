"""Build each guide from its issue and computed model. No remote assets or requests."""
from html import escape as h
from pathlib import Path
from course import here,get,fmt,base,wind,docs
from pages import prep,ctrl,ry,execute
import argparse,zipfile,json
style=(wind/'dist/index.html').read_text().split('<style>',1)[1].split('</style>',1)[0]
style+="""
.lab-block{background:#e7f3ef;padding:.7rem 1.1rem;border-radius:7px}
.circuit{background:#133846;color:white;padding:1rem;border-radius:.55rem;display:grid;gap:.55rem}
label{font-variant-numeric:tabular-nums}.circuit button{font-size:.86rem;padding:.44rem .72rem}
.score{background:#eef5f6;border-radius:.3rem;overflow:hidden;width:100%;height:1.25rem;margin:.5rem 0 .8rem}
.score div{background:#007366;height:100%}.score .before{background:#466475}
.lab-row{font-size:.86rem}th:first-child,td:first-child{max-width:38%}
.lab-row td:nth-child(2){text-align:left}
h1{max-width:23em} main a[href^="#"]{text-underline-offset:3px}
"""
js="""
(()=>{
 const q=s=>document.getElementById(s), slider=q('lab-range'), p=Number(slider.dataset.p);
 const base=Number(slider.dataset.before), target=Number(slider.dataset.theta);
 const fixed=v=>v.toPrecision(7).replace(/(\\.\\d*?)0+$/,'$1').replace(/\\.$/,'');
 function show(){
   const angle=Number(slider.value), z=Math.sin(angle/2)**2, a=base+p*z;
   q('angle').textContent=angle.toFixed(6);
   q('lab-result').textContent='z = '+fixed(z)+'   ·   p × z = '+fixed(p*z)+'   ·   P(flag = 1) = '+fixed(a);
   q('after-bar').style.width=(a*100)+'%';
 }
 slider.addEventListener('input',show);
 document.querySelectorAll('[data-angle]').forEach(b=>b.addEventListener('click',()=>{
   slider.value=b.dataset.angle==='answer'?target:Number(b.dataset.angle);
   show()
 }));
 show();
})();
"""
def write_zip(l):
    txt=f"""# DQE 실습 {l.num} · {l.title}

원호 {l.date} · 한국어 강의 3쪽과 함께 사용한다. 회로 파일의 각도는 라디안이다.

{l.hook}

{l.encoding}

{l.labtask}

## 계산과 실험

1. Python 3.12가 있는 환경에서 압축을 풀고 이 폴더로 이동한다. 아래 기본 실습은 표준 라이브러리만 사용한다.
2. `python3 model.py`로 고전 계산을 재현한다. `python3 check.py starter.qmod`로 시작 상태를 알아본다. 시작 파일에서 검사 불일치는 의도된 결과다.
3. `starter.qmod`를 `my.qmod`로 복사한다. row == {l.fix} 안의 RY 첫 인수만 2 asin(√z)의 숫자 값으로 수정한다. π는 pi 또는 소수로 넣는다. 그 밖의 값은 소수점 이하 9자리 이상으로 쓴다. 확률과 진폭을 구분한다.
4. `python3 check.py my.qmod --check --shots 4096 --seed 28`로 비교하고 seed를 바꾸어 결과를 기록한다. 주어진 모델, 코드 각도, 관측 빈도의 세 줄을 나누어 적는다. 계산기는 이 두 파일의 정해진 형식만 읽고 준비된 진폭과 조건부 회전을 계산한다. 숫자 각도와 pi만 지원하며 범용 Qmod 파서가 아니다. 표본은 로컬 의사난수다.
5. `solution.qmod`와 비교한다. 프로그램은 계산한 실수 진폭과 목표 진폭의 절대차가 각각 1e-7 이하인지 확인한다. 첫 번째 출력 변수 row는 0부터 센다. flag=1을 얻은 행 전체의 합 K를 기록한다.

## Classiq에서 직접 해 보기

[Model Editor](https://docs.classiq.io/getting-started)에 파일 내용을 붙여 넣는다. Synthesize로 합성하고 허용된 실행 한도를 확인한 뒤 [Execute](https://docs.classiq.io/user-guide/execution)에서 사용 가능한 이상적 시뮬레이터를 선택해 4,096회를 지정한다. 출력 변수 이름으로 row, flag를 확인한다. 특정 비트 위치를 flag로 가정하지 않는다.

Python 3.12 별도 환경에서 `python3 -m pip install classiq==1.42.0`과 `python3 sdk.py`를 실행하면 배포된 두 Qmod 파일을 SDK로 다시 생성해 비교한다. 이 과정은 원격 합성이나 장치 실행을 포함하지 않는다.

## 해설

{l.labanswer}

{l.limit}

## English lab

{l.hook_en}

Copy starter.qmod to my.qmod. In the branch for row {l.fix}, use a numerical RY angle of 2 asin(√z) radians with z = {l.rows[l.fix][2]:.16g}. Run `python3 check.py my.qmod --check --shots 4096 --seed 28` and compare with solution.qmod. The bundled checker models just these controlled rotations offline. To use Classiq, paste the edited model in Model Editor, synthesize and choose an available ideal simulator. Check the named outputs row and flag.

{l.insight_en}

ATRL · AEDAUT · 2026-12-29
"""
    (l.lab/'README.md').write_text(txt,encoding='utf-8')
    with zipfile.ZipFile(l.dest/'resources.zip','w') as zipout:
        for name in ['README.md','starter.qmod','solution.qmod','model.py','check.py','sdk.py']:
            z=zipfile.ZipInfo(name,(2026,12,29,0,0,0))
            z.external_attr=0o100644<<16
            zipout.writestr(z,(l.lab/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)

def render(l,en=False,offline=False):
    def t(a,b):return b if en else a
    lang=t('ko','en')
    name=t('index.html','en.html')
    p='' if offline or not en else '../'
    top=t('../#dqe','../../en/#dqe') if not offline else '../'+name+'#lab-'+l.num
    alt=t('en/','../') if not offline else t('en.html','index.html')
    canon=base+'lectures/'+l.slug+'/'
    full=canon+t('','en/')
    src='exercise.pdf' if offline else p+'../../'+l.src+t('','en/')
    title=h(t(l.title,l.title_en))
    desc=h(t(l.hook,l.hook_en))
    a=l.a;before=l.starter;label,pick,z=l.rows[l.fix]
    fields=''.join(f'<tr><th scope="row">{j}</th><td>{h(label) if not en else format(j,"0"+str(len(l.rows).bit_length()-1)+"b")}</td><td>{fmt(pr,8)}</td><td>{fmt(value,8)}</td></tr>' for j,(label,pr,value) in enumerate(l.rows))
    tasks=''.join(f'<li>{h(x)}</li>' for x in l.tasks)
    explanation=''.join(f'<p>{h(x)}</p>' for x in l.derive)
    source=t('원문 문제','Original exercise')
    problem=(f'<p>{h(l.given)}</p><ol>{tasks}</ol>' if not en else f'<p>Use the original exercise and the encoding table below. The address is a zero-based integer. For row {l.fix}, determine the rotation that produces the target conditional probability. Predict how much the total flag probability changes when that rotation is restored.</p>')
    extra=('<p>'+h(l.encoding)+'</p>') if not en else '<p>Prepare each row with probability p. Set z to the probability of measuring flag = 1 given that row. A controlled Y rotation by θ gives z = sin²(θ/2). The contribution of one row is p × z. If p is zero, z is a design value only. Read the named outputs, regardless of how the bit string is printed.</p>'
    reveal=(f'<h3>{h(l.concept)}</h3>{explanation}<p class="lab-block">{h(l.formula)}</p><p>{h(l.labanswer)}</p><p>{h(l.limit)}</p>' if not en else f'<p>{h(l.insight_en)}</p>')
    transfer=f'<h3>조건을 바꾸면</h3><p>{h(l.extension)}</p><p>{h(l.solution)}</p>' if not en else ''
    links=''
    for k,label2 in [(l.i-1,t('이전','Previous')),(l.i+1,t('다음','Next'))]:
        if k<1 or k>24:continue
        slug='dqe-wind-bids' if k==24 else 'dqe-'+docs[k-1]['date']
        link=('../'+f'{k:02}/'+name) if offline else p+'../'+slug+'/'+t('','en/')
        links+=f'<a href="{link}">{label2} · {k:02}</a>'
    return f"""<!doctype html><html lang="{lang}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | DQE {l.num} · ATRL</title><meta name="description" content="{desc}">
<link rel="canonical" href="{full}"><link rel="alternate" hreflang="ko" href="{canon}"><link rel="alternate" hreflang="en" href="{canon}en/">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{full}"><meta property="og:type" content="article">
<style>{style}</style></head><body>
<nav class="lab-nav" aria-label="{t('강의와 언어','Guide and language')}"><a class="up" href="{top}">← {t('렉처 노트 · DQE 실습','Lecture notes · DQE Labs')}</a><a class="switch" href="{alt}" hreflang="{t('en','ko')}">{t('English','한국어')}</a></nav>
<main>
<p class="kicker">DQE &nbsp; / &nbsp; {l.num} &emsp; {l.date} &nbsp; · &nbsp; QMOD</p>
<h1>{title}</h1><p class="lede">{desc}</p>
<div class="tools"><a href="{p}notes.pdf">{t('강의 노트 PDF · 4쪽','Korean PDF · 4 pages')}</a><a href="{p}resources.zip" download>Classiq Qmod ZIP ↓</a><a class="issue" href="{src}">{source} ↗</a></div>
<p class="note">{t('35분 수업 · 원문과 강의 모두 1쪽에 문제, 2쪽부터 해설이 있다. 강의 3쪽의 코드를 고치고 4쪽에서 검산한다.','35 minutes · Both Korean PDFs start with the problem on p. 1 and solutions on p. 2. For the lab, use pp. 3–4 and the English instructions in the ZIP.')}</p>
<h2>{t('어떻게 판단할까?','What would you measure?')}</h2>{problem}
<h2>{t('Classiq Qmod 실습','Classiq Qmod lab')}</h2>
{extra}<table class="lab-row"><thead><tr><th>row</th><th>{t('행의 뜻','Binary')}</th><th>p</th><th>z</th></tr></thead><tbody>{fields}</tbody></table>
<p>{t(h(l.labtask),'Copy starter.qmod to my.qmod. Replace the zero angle in the branch below with 2 asin(√z) radians. Use at least nine decimal places. Leave the state preparation unchanged.')}</p>
<p>{t(f'starter.qmod를 my.qmod로 복사한다. row == {l.fix}에서 RY의 첫 인수만 2 arcsin(√z)의 라디안 값으로 바꾼다. 소수점 이하 9자리 이상을 쓴다.','Save your file, then run the local checker with Python 3.12.')}</p>
<pre><code>control (row == {l.fix}) {{ RY(0.0, flag); }}

python3 check.py my.qmod --check --shots 4096 --seed 28</code></pre>
<p>{t('같은 폴더에서 Python 3.12로 검사한다. Classiq 계정이 있다면 Model Editor에서 합성하고 사용 가능한 이상적 시뮬레이터로 4,096번 측정해 보자. 출력 변수 flag가 1인 모든 행의 횟수를 합한다.','Optionally, paste the edited file in Classiq Model Editor, synthesize, and run 4,096 shots on an available ideal simulator. Sum all counts with flag = 1.')}</p>
<details id="answer"><summary>{t('풀이와 회전각 실험 열기','Reveal solution and test the angle')}</summary>{reveal}
<p><strong>RY({l.theta:.12f}, flag)</strong> · row {l.fix}</p>
<div class="circuit"><label for="lab-range">θ = <span id="angle">0</span> rad</label>
<input id="lab-range" type="range" min="0" max="{mathpi}" step="any" value="0" data-theta="{l.theta}" data-p="{pick}" data-before="{before}">
<div class="samples"><button data-angle="0">{t('시작','Start')}</button><button data-angle="answer">{t('완성','Solution')}</button><button data-angle="{mathpi/2}">π/2</button><button data-angle="{mathpi}">π</button></div></div>
<output aria-live="polite" id="lab-result" class="result">P(flag = 1) = {fmt(before)}</output>
<p>{t('시작과 현재의 표시 확률','Initial and current flag probabilities')}</p>
<div class="score"><div class="before" style="width:{before*100}%"></div></div>
<div class="score"><div id="after-bar" style="width:{before*100}%"></div></div>
<p class="note">{t('가로축은 0에서 1까지다. 선택한 행의 각도만 바꾸며 다른 행의 기여는 고정한다.','Scale from 0 to 1. Only the selected rotation changes. Contributions from the other rows stay fixed.')}</p>
<p>{t('이론값','Exact model')} · {fmt(before,9)} → {fmt(a,9)}</p>
{transfer}</details>
<p class="note">{t('참고 자료','References')} · <a href="{prep}">Classiq State Preparation</a> · <a href="{ctrl}">Control</a> · <a href="{ry}">IBM RYGate</a> · <a href="{execute}">Classiq Execution</a></p>
<nav class="lab-nav" aria-label="{t('순서','Sequence')}">{links}</nav></main>
<footer class="credits">ATRL · AEDAUT · {t('원호','Issue')} {l.date} · {t('강의','Lesson')} 2026-12-29<br>
{t('독립 AI 감수와 SDK 1.42.0 모델 내보내기, 교육용 로컬 계산을 거쳤다. 원격 합성과 실장비 실행은 하지 않았다.','Independent AI review, offline SDK 1.42.0 model exports and local educational calculations. No cloud synthesis or hardware run.')}<br>OpenAI Codex · GPT-6.3 Astra · Ultra</footer>
<script>{js}</script></body></html>"""
from math import pi as mathpi
if __name__=='__main__':
    import sys
    for i in list(map(int,sys.argv[1:])) or range(1,24):
        u=get(i)
        (u.dest/'en').mkdir(exist_ok=True,parents=True)
        write_zip(u)
        (u.dest/'index.html').write_text(render(u))
        (u.dest/'en/index.html').write_text(render(u,en=True))
