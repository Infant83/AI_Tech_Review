"""ATRL New Year review. Editable SVG geometry and bilingual evidence panels."""
from base64 import b64encode
from html import escape
import json
from math import cos, sin, radians, dist
from pathlib import Path

HERE = Path(__file__).resolve().parent


def refs(*ids):
    links = ','.join(f'<a role="doc-biblioref" href="#ref-{n}">{n}</a>' for n in ids)
    return f'<span class="cite">[{links}]</span>'


def geometry(tr):
    def panel(t):
        angle = radians(t)
        side = 123
        w, h = side * cos(angle), side * sin(angle)
        x, y = (250 - side - w) / 2, (180 + h) / 2
        pts = [(x, y), (x + side, y), (x + side + w, y - h), (x + w, y - h)]
        diag = dist(pts[1], pts[3]) / side
        pairs = sum(abs(dist(a, b) - side) < 1e-7 for i, a in enumerate(pts) for b in pts[:i])
        assert pairs == (5 if t == 60 else 4)
        shape = ' '.join(f'{u:.7f},{v:.7f}' for u, v in pts)
        dots = ''.join(f'<circle cx="{u:.7f}" cy="{v:.7f}" r="5.7"/>' for u, v in pts)
        path = f'M{x+27} {y} A27 27 0 0 0 {x+27*cos(angle)} {y-27*sin(angle)}'
        label = f'{t}° · {pairs}'+tr('쌍', ' pairs')
        dl = tr('대각선 길이', 'Diagonal')
        return f"""<div class="{'live' if t == 60 else 'orig'}">
        <svg role="img" viewBox="0 0 250 180" aria-label="{label}, {dl} {diag:.3f}">
          <path class="af-angle" d="{path}"/>
          <polygon points="{shape}"/>
          <line class="af-diag" x1="{x+side}" y1="{y}" x2="{x+w}" y2="{y-h}" stroke-dasharray="{'none' if t==60 else '6 6'}"/>
          {dots}
        </svg>
        <b>{label}</b><small>{dl} {diag:.3f}</small></div>"""

    return f"""<figure id="fig1" class="af-panel">
    <div class="af-title">{tr('네 변의 길이가 1일 때, 거리가 1인 쌍은 몇 개일까?', 'Four sides of length one. How many pairs are one unit apart?')}</div>
    <div class="af-pair">{panel(90)}{panel(60)}</div>
    <div class="af-controls af-range" hidden>
      <label for="theta">{tr('오른쪽 도형의 각도', 'Angle in the right panel')}</label>
      <span>60°</span><input type="range" min="60" max="90" step="1" id="theta" value="60"><span>90°</span>
      <button type="button" id="home">{tr('60°로', 'Reset to 60°')}</button>
    </div>
    <figcaption><b>{tr('그림 1. 다섯 번째 선분.', 'Figure 1. A fifth unit segment.')}</b>
    {tr('왼쪽 아래 꼭짓점의 각을 90°에서 60°로 좁히면 점선으로 그린 대각선의 길이가 정확히 1이 된다. 붉은 실선이 그때의 대각선이다. 편집부가 단위거리 문제를 설명하기 위해 네 점으로 구성한 예다', 'As the angle at the lower left closes from 90° to 60°, the dashed diagonal shrinks to exactly one unit and becomes a solid red line. ATRL constructed this four-point example to illustrate the unit distance problem')} {refs(6,7)}.</figcaption></figure>"""


def math_note(tr):
    return f"""<details open class="af-note" id="math-note"><summary>{tr('지수 1.014가 추측을 뒤집는 이유','Why an exponent of 1.014 breaks the conjecture')}</summary>
    <p>{tr('점의 수를 <i>n</i>이라 하자. 에르되시의 추측에 따르면 아무리 작은 양수 ε을 고르더라도, <i>n</i>이 충분히 크면 단위거리 쌍은 많아야 <i>n</i><sup>1+ε</sup>개다. ε을 0.01로 잡으면 어느 순간부터는 쌍의 수가 <i>n</i><sup>1.01</sup> 이하여야 한다.', 'Let <i>n</i> be the number of points. Pick any positive number ε, however small. Erdős’s conjecture would put the number of unit distances at or below <i>n</i><sup>1+ε</sup> for all sufficiently large <i>n</i>. Choose ε = 0.01 and the bound becomes <i>n</i><sup>1.01</sup>.')}</p>
    <p>{tr('첫 증명에 따르면 1보다 큰 지수 가운데 적어도 하나에 대해서는 이 한계가 무한히 자주 깨진다. 윌 소인은 지수를 1.014로 정해도 된다고 밝혔다. 무한히 많은 <i>n</i>에서 <i>n</i><sup>1.014</sup>개보다 많은 쌍을 만들 수 있으니, 앞서 1.01로 정한 한계도 그때마다 깨진다', 'The first disproof established a fixed exponent greater than one. Will Sawin gave an explicit value. For infinitely many <i>n</i>, there is an arrangement with more than <i>n</i><sup>1.014</sup> unit distances. However far out we go, the bound with exponent 1.01 fails again')} {refs(6,9)}.</p></details>"""


def experiment(lang, tr):
    raw = (HERE / f'example-{lang}.json').read_bytes()
    experiment = json.loads(raw)
    obs = experiment['observations']
    assigned = obs['assigned']
    pc = set(obs['screen_opened_on_computer'])
    phone = set(obs['screen_opened_on_phone'])
    known = pc | phone
    checks = experiment['checks']
    assert sorted(pc & phone) == checks['recorded_on_both_devices'] == ['D']
    assert sorted(set(assigned) - known) == checks['no_record_on_either_device'] == ['C','G','I']
    assert len(assigned) == len(set(assigned)) == checks['assigned_count'] == 12
    assert len(pc) == checks['unique_people_in_computer_log'] == 7 and len(phone) == 3
    assert len(known) == checks['unique_people_in_combined_logs'] == 9
    buttons = ''
    for group, name, msg in [
        (assigned, tr('기능 배정', 'Assigned'), tr('기능을 배정받은 사람','Assigned the feature')),
        (pc, tr('컴퓨터 기록', 'Computer logs'), tr('컴퓨터 기록에서 확인한 사람','Recorded on a computer')),
        (known, tr('휴대전화도 포함', 'Include phones'), tr('두 기기의 기록을 합친 순인원','Distinct people across both logs')),
    ]:
        buttons += f"""<button type="button" aria-pressed="{'true' if group is known else 'false'}" data-group="{''.join(sorted(group))}" data-text="{escape(msg)}">{name}</button>"""
    people = ''
    for k in assigned:
        pc_device = '<g class="af-desktop"><rect x="5" y="8" width="27" height="17" rx="2"/><path d="M18.5 25v5m-7 0h14"/></g>' if k in pc else ''
        smartphone = '<g class="af-phone" transform="translate('+('25' if k in pc else '14')+ ' 9)"><rect width="11.5" height="21" rx="2.4"/><path d="M4 17h3.5"/></g>' if k in phone else ''
        devices = pc_device + smartphone or '<path class="af-dash" d="M13 19h14"/>'
        description = (tr('두 기기', 'both devices') if k in pc & phone else tr('컴퓨터', 'computer') if k in pc else
                       tr('휴대전화','phone') if k in phone else tr('기록 없음','no record'))
        cls = ('dual ' if k in pc & phone else '') + ('on' if k in known else '')
        people += f"""<div class="{cls}" data-person="{k}"><span>{k}</span><svg role="img" viewBox="0 0 40 38" aria-label="{description}">{devices}</svg></div>"""
    figure = f"""<figure id="fig2" class="af-panel">
    <div class="af-title">{tr('같은 열두 명을 세는 세 가지 방법','Three ways to count the same twelve people')} <span>· {tr('가상 예시','Fictional example')}</span></div>
    <div class="af-controls af-tabs" role="group" aria-label="{tr('집계 기준','Counting rule')}" hidden>{buttons}</div>
    <div class="roll">{people}</div>
    <div class="total" aria-live="polite" aria-atomic="true"><span>{msg}</span><b>{len(known)}{tr('명','')}</b></div>
    <div class="af-static">{tr('배정 12명　·　컴퓨터 7명　·　휴대전화 3명　·　중복 1명　·　순인원 9명','12 assigned　·　7 on computers　·　3 on phones　·　1 on both　·　9 unique')}</div>
    <figcaption><b>{tr('그림 2. 두 기기에 남은 한 사람의 기록.', 'Figure 2. One person, two devices.')}</b>
    {tr('컴퓨터에서 화면을 연 일곱 명과 휴대전화에서 연 세 명 가운데 D는 양쪽에 모두 있다. 가로줄을 그은 세 사람은 어느 기기에도 기록이 없다. 편집부가 만든 이 예에서는 기기를 바꿔도 같은 사람에게 같은 기호를 썼다.', 'D appears among the seven people who opened the screen on a computer and the three who opened it on a phone. A dash means neither log records an opening. In this ATRL example each person has the same identifier across devices.')}</figcaption></figure>"""
    note = f"""<details open class="af-note" id="example"><summary>{tr('그림 2를 내 에이전트로 다시 풀어 보기','Try Figure 2 with your own agent')}</summary>
    <p>{tr('이번에는 기기마다 사용자 기호가 달라 두 명단을 대조할 수 없다고 하자. 컴퓨터 기록은 일곱 명, 휴대전화 기록은 세 명이다. 각 명단 안에는 중복이 없다. 화면을 연 기록이 있는 사람은 적어도 몇 명이고 많아야 몇 명일까?', 'Suppose identifiers now vary by device. You can count seven people on computers and three on phones, each listed once per device, but cannot match people across logs. What are the smallest and largest possible numbers of people with at least one recorded opening?')}</p>
    <p class="af-download"><a href="data:application/json;base64,{b64encode(raw).decode()}" download="ATRL-example.json">{tr('가상 기록과 검산 기준, 후속 질문 내려받기 (JSON)','Download the fictional logs, checks and follow-up question (JSON)')}</a></p>
    <details open><summary>{tr('답과 근거','Answer and reasoning')}</summary>
    <p>{tr('두 명단에 겹친 사람은 두 번씩 셌다. 7명과 3명을 더한 뒤 겹친 수만큼 빼면 된다. 겹친 사람이 0명, 1명, 2명, 3명이라면 순인원은 각각 10명, 9명, 8명, 7명이다.', 'Adding seven and three counts each person on both lists twice. Subtract the overlap once. If zero, one, two or three people appear in both logs, the distinct counts are ten, nine, eight or seven, respectively.')}</p></details></details>"""
    return figure, note


def river(mode):
    # Schematic only. Same gauge layout and target station in each panel.
    paths = """<g fill="none" stroke="#4e8593" stroke-width="4" stroke-linecap="round">
      <path d="M56 13C68 52 104 39 113 70S166 96 156 117Q146 137 171 154"/>
      <path d="M141 16C141 44 110 50 113 70M32 60C39 100 79 77 105 100Q125 120 156 117M198 39C202 75 160 68 156 117"/>
    </g>"""
    for x,y in [(56,13),(141,16),(32,60),(198,39)]:
        paths += f'<circle cx="{x}" cy="{y}" r="6" fill="{("#0b5d56" if mode else "#fcfaf4")}" stroke="#0b5d56" stroke-width="2.3"/>'
    paths += '<path d="M156 106l11 11-11 11-11-11Z" fill="'+('#a6421d' if mode==2 else '#fcfaf4')+'" stroke="#a6421d" stroke-width="2.7"/>'
    return '<svg aria-hidden="true" viewBox="0 0 230 165">'+paths+'</svg>'


def hydrology(tr):
    panels = ''
    for i,(pct, label) in enumerate([
        (0, tr('지역 기록 제외','No local records')),
        (72, tr('같은 수계의 이웃만','Connected gauges only')),
        (100, tr('해당 지점도 포함','Target gauge included')),
    ]):
        value = f'{pct}%' if pct else tr('기준','Baseline')
        panels += f"""<div><span>{label}</span>{river(i)}<b>{value}</b>
        <div class="af-track" aria-hidden="true"><i style="width:{pct}%"></i></div></div>"""
    return f"""<figure id="fig3" class="af-panel">
    <div class="af-title">{tr('이웃 관측소의 기록으로 얻은 예측 성능 개선 폭','How much of the gain in forecast skill came from nearby gauges?')}</div>
    <div class="af-rivers">{panels}</div>
    <figcaption><b>{tr('그림 3. 같은 하천망에서 이어지는 관측 기록.', 'Figure 3. Gauges on the same river network.')}</b>
    {tr('마름모가 예측 지점이다. 기호를 채운 곳의 유량 기록을 학습에 넣었다. 해당 지점까지 포함했을 때의 클링–굽타 효율(KGE) 개선 폭을 100%로 두면 같은 하천망의 이웃 기록만 추가해도 그중 72%를 얻었다. 구글 연구진이 보고한 비율로 편집부가 그린 개념도다', 'The diamond marks the forecast site. Filled symbols indicate gauges that supplied training records. The full gain in Kling–Gupta efficiency (KGE) with the target gauge included sets the 100% reference. Other gauges on the same river network recovered 72% of that gain. ATRL schematic using the ratio reported by Google Research')} {refs(2)}.</figcaption></figure>"""


def bihar(tr):
    panels = ''
    # Rounded point estimates, ref. 15, p. 2, Figure 1, first comparison.
    for title, pct, areas in [(tr('기존 전달 방식','Usual channels'),35,159),
                              (tr('지역 전달자 추가','With local messengers'),44,160)]:
        marks = ''
        for i in range(100):
            x, y = 11 + i%10 * 20, 8 + i//10 * 16
            if i < pct:
                marks += f'<path d="M{x-6} {y-1}l6-5 6 5v7h-12Z" fill="#0a655d"/>'
            else:
                marks += f'<circle cx="{x}" cy="{y+1}" r="2.8" fill="#a3b3af"/>'
        panels += f"""<div><span>{title}</span><b>{tr('약 ', '≈ ')}{pct}%</b>
        <svg aria-hidden="true" viewBox="0 0 202 162">{marks}</svg>
        <small>{tr(f'판차야트 {areas}곳',f'{areas} panchayats')}</small></div>"""
    return f"""<figure id="fig4" class="af-panel">
    <div class="af-title">{tr('한 우기에 홍수 경보를 한 번 이상 받았다고 답한 가구','Households reporting at least one flood alert in a monsoon season')}</div>
    <div class="af-homes">{panels}</div>
    <figcaption><b>{tr('그림 4. 비하르주 북부에서 경보가 닿은 집.', 'Figure 4. Who heard the warning in northern Bihar?')}</b>
    {tr('각 집단을 100가구로 환산했다. 집 모양은 경보를 받았다고 답한 가구를 표시한다. 편집부가 예일대 정책 보고서 그림 1의 첫 항목에서 반올림한 추정치를 가져와 다시 그렸다', 'Each panel scales its group to 100 households. House symbols show the share reporting an alert. ATRL plotted the rounded estimates for the first outcome in Figure 1 of the Yale policy brief')} {refs(14,15)}.</figcaption></figure>"""


def fragments(lang):
    if lang not in ('ko','en'):
        raise ValueError(lang)
    def tr(ko, en):
        return ko if lang == 'ko' else en
    memory, example = experiment(lang, tr)
    return {'geometry': geometry(tr), 'math-note': math_note(tr), 'memory': memory,
            'example': example, 'hydrology': hydrology(tr), 'bihar': bihar(tr)}
