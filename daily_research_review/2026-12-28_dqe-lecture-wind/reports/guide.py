"""Rebuild the two static DQE lab guides. Run check.py first."""
import json
from pathlib import Path
from math import comb

root = Path(__file__).resolve().parents[1]
base = "https://infant83.io/AI_Tech_Review/lectures/dqe-wind-bids/"
data = json.loads((root / "reports/checked.json").read_text())
archive = json.loads((root.parents[1] / "archive/entries/2026-12-28-dqe-wind-bids-notes-ko.json").read_text())
assert data["N"] == 4096 and data["money_band"] == [3424, 3481] and data["bid_4_last"] == 3510
style = """
*{box-sizing:border-box}html{background:#f8faf8;color:#123140;font:17px/1.76 system-ui,sans-serif;word-break:keep-all;overflow-wrap:anywhere}
body{margin:0}a{color:#006b62;text-underline-offset:4px}a:focus-visible,summary:focus-visible,button:focus-visible{outline:3px solid #b64b10;outline-offset:4px}
main,.lab-nav,.credits{width:min(92%,790px);margin:auto}
.lab-nav,.tools,.samples{display:flex;align-items:center;flex-wrap:wrap;gap:.7rem}
.lab-nav{justify-content:space-between;padding:1rem 0;font-size:.91rem;border-bottom:2px solid #00756a}
.lab-nav a,.tools a{text-decoration:none;font-weight:650}.lab-nav a:hover,.tools a:hover{text-decoration:underline}
h1,h2{line-height:1.26;letter-spacing:-.035em;margin:0 0 .7em;text-wrap:balance}h1{font-size:clamp(1.85rem,5vw,2.85rem)}
h2{font-size:1.38rem;margin-top:2.3rem}h2 span,.kicker{color:#00695f;font-size:.8rem;letter-spacing:.11em;font-weight:750}
h2 span{display:block;margin-bottom:.55rem}.kicker{margin:2.3rem 0 .6rem}.lede{font-size:1.14rem}
.tools{margin:1.2rem 0}.tools a,button{background:#fff;border:1px solid #006b62;border-radius:.35rem;padding:.52rem .83rem;color:#006b62}
.tools a:first-child{background:#006b62;color:#fff}figure{margin:1.4rem 0}table{border-collapse:collapse;width:100%;text-align:right;font-variant-numeric:tabular-nums}
td,th{padding:.45em .48em;border-bottom:1px solid #c5d9d4}th{background:#e6f0ee;font-size:.9em}
td:first-child,th:first-child{text-align:left}.bar{display:inline-block;background:#0a786f;height:.68em;margin-right:.65em}
figcaption,.credits,.note{font-size:.87rem;color:#445e68;line-height:1.65;margin-top:.85rem}
pre{background:#153846;color:#f4faf8;padding:1rem;font-size:.87rem;overflow:auto;border-radius:.42rem;line-height:1.75}
code{font-family:ui-monospace,monospace;font-size:.91em}pre code{font-size:inherit}
details{background:#fff;border:1px solid #bfd6d1;padding:1rem 1.12rem;border-radius:.6rem;margin:1.2rem 0}
summary{font-size:1.03rem;color:#00685f;font-weight:730;cursor:pointer}svg{width:100%;height:auto;display:block}
#lab-range{width:100%;accent-color:#007569;cursor:pointer;min-height:32px}.result{display:block;background:#eaf4f2;padding:.8rem 1rem;margin-top:1rem;border-left:4px solid #007569;font-variant-numeric:tabular-nums}
button{font:inherit;font-size:.87rem;cursor:pointer}.samples{gap:.4rem}button:hover{background:#e7f3ef}
.credits{font-size:.82rem;margin:2.5rem auto 4rem;padding-top:1rem;border-top:1px solid #bad4d1}
@media(max-width:540px){html{font-size:16px}td,th{padding:.35em .2em;font-size:.85rem}.tools a{font-size:.91rem}details{padding:.95rem}.bar{display:none}pre{white-space:pre-wrap;word-break:break-word;font-size:.79rem}}
@media print{details>*{display:block}button,.lab-nav,.tools,#lab-range{display:none}figure,pre,details{break-inside:avoid}}
"""
js = """
(()=>{
 const slider=document.getElementById("lab-range"),out=document.getElementById("lab-result");
 const korean=document.documentElement.lang==="ko";
 function update(){
   const k=Number(slider.value), d=280000*k/4096-240000, error=Math.abs(d+4000);
   const money=v=>Math.round(v).toLocaleString(korean?"ko-KR":"en-US");
   const x=34+(k-3340)*2.5;
   document.getElementById("probe").setAttribute("x1",x);
   document.getElementById("probe").setAttribute("x2",x);
   document.getElementById("count").textContent=money(k);
   const bid=d<0?4:6;
   out.textContent=korean?
    '추정 차이 '+money(d)+'원 · '+bid+' MWh 선택 ('+(bid===4?'일치':'불일치')+') · 오차 '+money(error)+'원 ('+(error<=2000?'허용 범위 안':'허용 범위 밖')+')':
    'Estimated difference '+money(d)+' KRW · '+bid+' MWh ('+(bid===4?'correct':'wrong')+') · Absolute error '+money(error)+' KRW ('+(error<=2000?'within tolerance':'outside tolerance')+')';
 }
 slider.addEventListener('input',update);
 document.querySelectorAll('[data-count]').forEach(b=>b.addEventListener('click',()=>{slider.value=b.dataset.count;update()}));
 update();
})();
"""
norm = 70**4096
mass = {k: comb(4096, k) * 59**k * 11**(4096-k)/norm for k in range(3340,3561)}
x = lambda k: 34+(k-3340)*2.5
y = lambda k: 153-7100*mass[k]
curve = " ".join(f"{x(k)},{y(k):.2f}" for k in mass)
ticks = "".join(f'<text x="{x(k)}" y="177">{k}</text>' for k in (3340,3424,3481,3511,3560))

def render(en):
    pick = lambda ko, english: english if en else ko
    lang = pick("ko","en")
    p = pick("", "../")
    title = archive[pick("title", "title_en")]
    desc = archive[pick("summary", "summary_en")]
    canonical = base + pick("", "en/")
    rows = "".join(f'<tr><td>{i}</td><td>{prob}%</td><td><span class="bar" style="width:{mwh*8}%"></span>{mwh}</td><td>{price:,}</td></tr>'
                   for i,(prob,mwh,price) in enumerate([(10,2,180000),(20,4,80000),(30,6,80000),(40,8,80000)]))
    money, bid = (f'{100*data[key]:.2f}%' for key in ("accurate_amount","correct_bid"))
    return f"""<!doctype html>
<html lang="{lang}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | DQE · ATRL</title><meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}"><link rel="alternate" hreflang="ko" href="{base}"><link rel="alternate" hreflang="en" href="{base}en/">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="article">
<style>{style}</style></head>
<body>
<nav class="lab-nav" aria-label="{pick('강의와 언어','Lecture and language')}"><a class="up" href="{pick('../#dqe','../../en/#dqe')}">← {pick('렉처 노트 · DQE 실습','Lecture notes · DQE Labs')}</a>
<a class="switch" hreflang="{pick('en','ko')}" href="{pick('en/','../')}">{pick('English','한국어')}</a></nav>
<main>
<p class="kicker">DQE &nbsp; / &nbsp; 24 &emsp; CLASSIQ &nbsp; · &nbsp; QMOD</p>
<h1>{title}</h1>
<p class="lede">{pick('내일 바람이 약할 때 전력 가격까지 오르면, 약정량에 못 미친 발전사는 비싼 값에 부족분을 사야 한다. 어느 입찰이 유리한지 고르고, 그 선택으로 얼마를 더 벌 수 있는지도 추정해 보자.','When wind drops and electricity prices rise together, a producer may have to buy the shortfall at a premium. Choose a day-ahead bid, then estimate how much that choice is worth.')}</p>
<div class="tools"><a href="{p}notes.pdf">{pick('강의 노트 PDF · 7쪽','Korean lecture PDF · 7 pages')}</a><a href="{p}resources.zip" download>Classiq Qmod ZIP ↓</a>
<a class="issue" href="{p}../../briefings/exercises/2026-12-28/{pick('','en/')}">{pick('원문 문제','Source exercise')} ↗</a></div>
<p class="note">{pick('45분 수업 · 원문과 강의 노트 모두 1쪽에 문제, 2쪽부터 해설이 있다. 강의 노트 4쪽에서 코드를 고치고 5쪽에 결과를 적는다.','45 minutes · Both Korean PDFs start with the problem on p. 1 and solutions on p. 2. Edit the code on p. 4 of the lecture and log your estimates on p. 5. The lab README is in Korean.')}</p>
<h2><span>01 &nbsp;/&nbsp; 10 MIN</span>{pick('4 MWh와 6 MWh 중 얼마를 약정할까?','Should you sell 4 or 6 MWh?')}</h2>
<p>{pick('한 시간 동안 약정한 전력은 MWh당 6만 원에 판다. 남는 전력은 4만 원에 팔고 모자란 전력은 아래 단가에 사 온다. 같은 행에서 두 입찰의 순정산액을 구한 뒤 6 MWh에서 4 MWh의 정산액을 빼자. 이 차이의 기댓값을 D라 한다.','The contract pays KRW 60,000 per MWh for one hour. Sell surplus at KRW 40,000 per MWh and buy a shortfall at the price in that same row. Compute net proceeds under each bid. Let D be the expected proceeds for 6 MWh minus those for 4 MWh.')}</p>
<figure><table><thead><tr><th scope="col">row</th><th scope="col">{pick('확률','Chance')}</th><th scope="col">{pick('발전량','Output')}<br>MWh</th><th scope="col">{pick('매입가','Buy price')}<br>KRW/MWh</th></tr></thead><tbody>{rows}</tbody></table>
<figcaption>{pick('네 가지 가상 시나리오. 모든 매입가를 확률가중평균으로 바꾸면 같은 결정을 내릴까?','Four hypothetical scenarios. Would you choose the same bid if you used the probability-weighted average price in every row?')}</figcaption></figure>
<h2><span>02 &nbsp;/&nbsp; 20 MIN</span>{pick('Qmod의 회전각 한 곳을 고쳐 보자','Repair one rotation in Qmod')}</h2>
<p>{pick('ZIP을 풀고 시작 파일을 my_wind.qmod로 복사한다. 행별 차이 d를 천 원 단위로 쓰고 z = (d + 240) / 280으로 바꾼다. row가 1일 때 flag가 1로 관측될 확률이 z가 되도록 RY의 각도를 정하자. 회전각 θ와 이 확률은 sin²(θ/2) = z로 연결된다.','Extract the ZIP and copy wind_starter.qmod to my_wind.qmod. For each row, express the difference d in thousands of won and set z = (d + 240) / 280. For row 1, choose an RY angle θ that makes the probability of flag = 1 equal to z. Use sin²(θ/2) = z.')}</p>
<pre><code>control (row == 1) {{
  RY(0.0, flag);
}}</code></pre>
<p>{pick('편집한 파일을 저장한다. Python 3.12로 같은 폴더에서 아래 명령을 실행하자. 첫 명령은 각 행의 진폭을 대조한다. 둘째 명령은 이상적인 상태에서 직접 측정을 모의한다.','Save your edit. Run these commands from the same directory with Python 3.12. The first checks all eight amplitudes. The second simulates direct measurements of the ideal state.')}</p>
<pre><code>python3 wind_reference.py my_wind.qmod --check
python3 wind_reference.py my_wind.qmod --shots 4096 --seed 28</code></pre>
<p>{pick('Classiq 계정이 있다면 코드를 Model Editor에 붙여 넣고 Synthesize로 합성한 다음, Execute에서 사용 가능한 이상적 시뮬레이터를 골라 4,096회를 지정한다. 행 번호와 무관하게 출력 변수 flag가 1인 횟수를 모두 더한 값이 K다.','Optionally paste the model into the Classiq Model Editor, click Synthesize, then choose an available ideal simulator and 4,096 shots under Execute. Sum counts for the named output flag = 1 across every row to obtain K.')}</p>
<h2><span>03 &nbsp;/&nbsp; 15 MIN</span>{pick('같은 측정 결과를 두 기준으로 채점하자','Score a single batch in two ways')}</h2>
<p>{pick('4,096번 중 3,500번 표시가 켜졌다고 하자. 추정 차이는 280,000 × K / 4,096 − 240,000원이다. 입찰을 맞혔는가? 금액 오차도 2천 원 이내인가?','Suppose 3,500 of 4,096 shots return flag = 1. Estimate D in won as 280,000 × K / 4,096 − 240,000. Did you pick the right bid? Is the estimate within KRW 2,000?')}</p>
<details id="answer"><summary>{pick('풀이와 측정 결과 비교 열기','Reveal solution and explore the counts')}</summary>
<p>{pick('4 MWh는 평균 292,000원, 6 MWh는 288,000원이다. 평균 매입가만 쓰면 D가 −4,000원에서 +10,000원으로 뒤집힌다. 행 1의 조건부 확률은 5/7이다. 행 1과 표시 1이 함께 나올 확률은 1/7이다.','Expected proceeds are KRW 292,000 and 288,000 for the 4 and 6 MWh bids. A single mean buy price reverses D from −4,000 to +10,000 won. The flag probability given row 1 is 5/7. The joint probability of row 1 and flag 1 is 1/7.')}</p>
<pre><code>RY(2 * asin(sqrt(5) / sqrt(7)), flag);</code></pre>
<p>{pick('표시가 켜질 확률은 59/70이다. 독립적인 이상적 측정에서 입찰을 맞힐 확률은 약','The flag probability is 59/70. For independent ideal shots, the probability of selecting the better bid is about')} <strong>{bid}</strong>{pick('이지만 금액 기준을 통과할 확률은 약 ',' and the probability of meeting the monetary tolerance is about ')}<strong>{money}</strong>{pick('다.','.')}</p>
<figure><svg viewBox="0 0 620 192" role="img" aria-labelledby="plot-title"><title id="plot-title">{pick('표시 횟수의 이항분포와 허용 구간','Binomial probabilities and the tolerance interval')}</title>
<rect x="{x(3424)}" width="{x(3481)-x(3424)}" y="16" height="137" fill="#d3eee7"/>
<path d="M34 153H584" stroke="#385462"/><path d="M{x(3511)} 10V153" stroke="#ad4709" stroke-width="2" stroke-dasharray="6 4"/>
<polyline points="{curve}" fill="none" stroke="#007368" stroke-width="3"/><line id="probe" x1="434" x2="434" y1="10" y2="153" stroke="#102f42" stroke-width="3"/>
<g fill="#123140" font-family="system-ui" text-anchor="middle" font-size="18">{ticks}</g></svg>
<figcaption>{pick('가로축은 표시 횟수 K, 세로축은 각 횟수의 이항확률이다. 색칠한 3,424~3,481회가 금액 허용 구간이다. 점선인 3,511회부터 입찰이 바뀐다. 실선 표식을 옮겨 보자.','The horizontal axis is K. The curve connects individual binomial probabilities. Shading marks counts 3,424 through 3,481. The bid changes at the dashed line, 3,511. Move the solid marker.')}</figcaption></figure>
<label for="lab-range">K = <strong id="count">3,500</strong> / 4,096</label>
<input id="lab-range" type="range" min="3340" max="3560" value="3500" step="1">
<div class="samples">{''.join(f'<button type="button" data-count="{k}">{k:,}</button>' for k in (3453,3485,3500,3511))}</div>
<output class="result" id="lab-result" aria-live="polite">{pick('추정 차이 −742원 · 4 MWh 선택 · 오차 3,258원','Estimated difference −742 KRW · 4 MWh · Absolute error 3,258 KRW')}</output>
<p>{pick('씨앗 28과 3으로 각각 3,453회와 3,485회가 나온다. 두 표본을 비교하고, 4초 안에 계산해야 한다면 강의 6쪽의 시간표에서 어느 방식을 고를지 토론하자.','Seeds 28 and 3 give counts of 3,453 and 3,485 in the local model. Compare the two batches. Use the timeline on p. 6 to choose a method under a four-second deadline.')}</p>
</details>
<p class="note">{pick('더 읽기','Read more')} · <a href="https://arxiv.org/pdf/1312.6471#page=9">Pinson, §3.1</a> · <a href="https://docs.classiq.io/user-guide/execution">Classiq Execution</a> · <a href="https://arxiv.org/pdf/quant-ph/0005055#page=19">Brassard et al., Thm. 12</a></p>
<nav class="lab-nav" aria-label="{pick('순서','Sequence')}"><a href="{p}../dqe-2026-12-26/{pick('','en/')}">{pick('이전','Previous')} · 23</a></nav>
</main>
<footer class="credits">ATRL · AEDAUT · DQE 2026.12.28 · {pick('강의 수정','Revised')} 2026.12.29<br>
{pick('교육용 가정과 로컬 계산이다. 독립 AI 감수와 Classiq SDK 1.42.0의 모델 작성·내보내기를 확인했다. 클라우드 합성, 실제 장치, 전체 양자 진폭 추정 실행은 하지 않았다.','Teaching assumptions and local calculations. Independently reviewed by AI. Classiq SDK 1.42.0 model creation and export were verified offline. No cloud synthesis, hardware run or full amplitude estimation was performed.')}<br>
OpenAI Codex · GPT-6.3 Astra · Ultra</footer>
<script>{js}</script></body></html>
"""

for en in (False, True):
    directory = root / "dist" / ("en" if en else "")
    directory.mkdir(parents=True,exist_ok=True)
    (directory / "index.html").write_text(render(en),encoding="utf-8")
