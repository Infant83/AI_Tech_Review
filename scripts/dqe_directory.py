"""A single accessible DQE directory for the lecture shelf and offline course."""
import hashlib
import json
from html import escape
from pathlib import Path

if __package__:
    from .dqe_topics import APPLICATIONS, AREAS, COMMON, DECISIONS, METHODS, TOPICS
else:
    from dqe_topics import APPLICATIONS, AREAS, COMMON, DECISIONS, METHODS, TOPICS

HERE = Path(__file__).resolve().parent
FACETS = {
    "applications": (("응용 분야", "Application"), APPLICATIONS),
    "methods": (("기법·모형", "Method or model"), METHODS),
    "decisions": (("판단할 일", "Decision"), DECISIONS),
}
PATHS = {
    "pharma": (("제약 연구로 확장", "Transfer to pharma research"),
               ("제약 연구에 옮겨 본다면, 분자 예측은 새로운 골격의 화합물로 시험하고 합성 경로는 목표물과 부산물의 비율로 비교해 보세요. 원래 문제는 OLED 소재와 촉매를 다룹니다. 약효를 평가한 사례는 없습니다.",
                "For a pharmaceutical research project, test molecular predictions on unfamiliar scaffolds and compare synthesis routes by product and by-product fractions. The source cases concern OLED materials and catalysts. They provide no evidence of drug efficacy.")),
    "hhl": (("자산과 전력", "Portfolios and power"),
            ("두 사례 모두 선형계의 해를 정규화합니다. 투자 비중의 합을 1로 맞출 때와 선로 전력을 MW로 복원할 때 각각 어떤 정보가 필요할까요?",
             "Both solutions are normalized. What information lets you recover portfolio weights that sum to one, and what restores the line flow in megawatts?")),
    "maxcut": (("무선망과 반도체", "Wireless networks and chips"),
               ("두 그룹으로 나눌 때 무엇을 줄일까요? 통신에서는 간섭 점수와 단말 처리량을, 노광에서는 충돌 수와 수정 시간을 비교해 보세요.",
                "What matters in a two-way split? Compare interference scores with user throughput, then mask conflicts with repair time.")),
    "qae": (("검사와 보험·입찰", "Inspection, insurance and bids"),
            ("반려 여부는 사건 하나로 표시할 수 있습니다. 재보험 추가 회수액과 풍력 입찰의 정산액 차이는 어떻게 확률로 바꿀까요?",
             "A rejection can be flagged as a single event. How can we encode extra reinsurance recoveries and differences in wind bid settlements as probabilities?")),
}


def topic_info(issue_id, language):
    topic = TOPICS[issue_id]
    lang = int(language == "en")
    badges = []
    for key, (names, labels) in FACETS.items():
        for value in getattr(topic, key).split():
            label = labels[value][lang]
            badges.append(f'<span data-filter="{key}" data-value="{value}" '
                          f'title="{escape(names[lang])}">{escape(label)}</span>')
    area = COMMON if topic.area == "common" else AREAS[topic.area][0]
    return (f'<div class="dq-context" data-area="{topic.area}">'
            f'<div class="dq-tags"><b>{escape(area[lang])}</b>{"".join(badges)}</div>'
            f'<p>{escape(topic.scope[lang])}</p></div>')


def byline(key, language):
    topic = TOPICS[key]
    en = language == "en"
    app = APPLICATIONS[topic.applications.split()[0]][en]
    return escape(app + " · " + " · ".join(METHODS[v][en] for v in topic.methods.split()))


# Each tag has one primary teaching question. Links reuse the visible guide URL
# from the selected issue, including backdated supplements and offline copies.
TRACKS = (
    ("qubo anneal qaoa maxcut grover", ("조건에 맞는 조합 찾기", "Find a feasible combination"),
     ("누가 무엇을 맡을지 비트로 적고, 비용이 낮은 후보가 실제 제약도 지키는지 검사하세요.",
      "Code each choice as a bit. Check low-cost candidates against the actual constraints.")),
    ("vqe qpe dynamics", ("에너지로 물성 읽기", "From energy to properties"),
     ("기준 에너지를 정하고 작은 차이가 속도비, 전압, 전달 시간에 미치는 영향을 추적하세요.",
      "Pick an energy reference. Follow a small change into a rate ratio, voltage or transfer time.")),
    ("hhl ntca kernel inverse optics", ("측정값에서 원래 양 복원하기", "Recover a physical quantity"),
     ("확률에 남은 정보와 별도로 보관할 크기, 부호, 시간 정보를 구분하세요.",
      "Identify which magnitudes, signs and times must be retained separately from the probabilities.")),
    ("qae", ("오차와 의사결정", "Estimation and decisions"),
     ("사건이나 금액을 표시 확률로 바꾸고 오차가 판정 경계까지 닿는지 살펴보세요.",
      "Encode an event or a payment as a probability. Check if the uncertainty reaches the decision boundary.")),
)


def track_guide(selected, en):
    groups = []
    used = set()
    for tags, name, cue in TRACKS:
        links = []
        for idx, topic in enumerate(selected):
            if idx in used or not set(tags.split()).intersection(topic.methods.split()):
                continue
            used.add(idx)
            app = escape(APPLICATIONS[topic.applications.split()[0]][en])
            links.append(f'<a data-lesson-index="{idx}">{app}</a>')
        if links:
            groups.append(f'<div><b>{name[en]}</b><p>{cue[en]}</p>{"".join(links)}</div>')
    if len(used) != len(selected):
        raise ValueError("Add a teaching question for the new DQE method")
    title = ("Study by question" if en else "질문으로 찾는 학습 지도")
    blurb = ("Choose a question, trace the diagram into the equation and solve by hand. Then change one input in Qmod and explain the result in the original units."
             if en else "먼저 풀고 싶은 질문을 고르세요. 첫 그림을 식으로 옮겨 손으로 풀고, Qmod 실습에서 한 조건을 바꾼 뒤 원래 단위로 결과를 설명해 보세요.")
    return (f'<details class="dq-track"><summary>{title}</summary><p>{blurb}</p>'
            f'<div class="dq-tracks">{"".join(groups)}</div></details>')


def controls(rows, language):
    """rows is a chronological sequence of (issue id, complete li element)."""
    en = language == "en"
    selected = [TOPICS[key] for key, _ in rows]
    if len({key for key, _ in rows}) != len(rows):
        raise ValueError("Duplicate DQE topic row")
    filters, routes = [], []
    for key, (names, labels) in FACETS.items():
        values = [val for topic in selected for val in getattr(topic, key).split()]
        options = []
        for value, label in labels.items():
            if value not in values:
                continue
            options.append(f'<option value="{value}">{escape(label[en])} ({values.count(value)})</option>')
            if value in PATHS and values.count(value) > 1:
                name, hint = PATHS[value]
                routes.append(f'<button type="button" data-filter="{key}" data-value="{value}" '
                              f'data-hint="{escape(hint[en])}">{escape(name[en])}</button>')
        filters.append(f'<label>{names[en]}<select data-key="{key}">'
                       f'<option value="">{"All" if en else "전체"}</option>{"".join(options)}</select></label>')
    groups = []
    for area, (label, question) in AREAS.items():
        count = sum(topic.area == area for topic in selected)
        if not count:
            continue
        groups.append(f'<details data-field="{area}"><summary><strong>{escape(label[en])}</strong>'
                      f'<span class="dq-num">{count}</span><span class="dq-question">{escape(question[en])}</span></summary>'
                      '<ol class="lecture-units"></ol></details>')
    chips = ""
    if routes:
        chips = (f'<div class="dq-compare"><b>{"Compare cases" if en else "함께 읽기"}</b>'
                 f'{"".join(routes)}</div>')
    return f"""
    <style>{(HERE/'dqe_directory.css').read_text(encoding="utf-8")}</style>
    <div class="dq-panel" hidden>
      {track_guide(selected,en)}
      <div class="dq-toggle">
        <button type="button" data-view="area" aria-pressed="true">{'By field' if en else '분야별'}</button>
        <button type="button" data-view="date" aria-pressed="false">{'By issue date' if en else '원호 날짜순'}</button>
        <button type="button" class="dq-reset">{'Reset filters' if en else '필터 초기화'}</button>
      </div>
      <div class="dq-filters">{''.join(filters)}</div>
      {chips}
      <p class="dq-hint" hidden></p>
      <p class="dq-status" role="status" aria-live="polite"></p>
    </div>
    <div class="dq-fields" hidden>{''.join(groups)}<ol class="lecture-units dq-common"></ol></div>
    <p class="dq-note">{'Tags identify the methods and models in the original problems. The Qmod labs check selected steps on simulated inputs. They do not measure hardware performance.' if en else '기법·모형 태그는 원문에서 다룬 내용을 가리킵니다. Qmod 실습은 예제의 일부 계산을 검산합니다. 실제 양자 장비의 성능은 측정하지 않았습니다.'}</p>"""


def date_groups(rows, *, shelf=False):
    dated = []
    for start in range(0, len(rows), 8):
        stop = min(start + 8, len(rows))
        first, last = rows[start][0][:10], rows[stop - 1][0][:10]
        dates = first if first == last else f"{first} – {last}"
        numbers = f"{stop:02}" if start + 1 == stop else f"{start+1:02}–{stop:02}"
        marker = " open" if not shelf and not start else ""
        units = "".join(unit for _, unit in rows[start:stop])
        heading = f'<strong>{numbers}</strong>　{dates}'
        if shelf:
            heading = (f'<strong>{numbers}</strong><span>{dates}</span>'
                       '<span class="series-chevron" aria-hidden="true"></span>')
        dated.append(f'<details id="part{start+1}"{marker}><summary>{heading}</summary>'
                     f'<ol class="lecture-units" start="{start+1}">{units}</ol></details>')
    return f'<div class="dq-dates">{"".join(dated)}</div>'


def deferred_asset(issue_ids, language):
    """One versioned, same-origin enhancement, only requested on a topic visit."""
    shell = controls([(key, "") for key in issue_ids], language)
    info = [topic_info(key, language) for key in issue_ids]
    # Both HTML fragments come from the same escaped editorial source as the offline copy.
    body = f"""const root = document.querySelector('#dqe .dq-directory')
const dates = root.querySelector('.dq-dates')
const notes = {json.dumps(info, ensure_ascii=False)}
const rows = [...dates.querySelectorAll('li')]
if (rows.length !== notes.length) throw Error('DQE directory version mismatch')
const template = document.createElement('template')
template.innerHTML = {json.dumps(shell, ensure_ascii=False)}
rows.forEach((row, i) => {{
  const node = row.querySelector('.lecture-unit-meta')
  row.querySelector('.dq-info').insertAdjacentHTML('afterend', notes[i])
  node.remove()
}})
root.prepend(template.content)
root.append(root.querySelector('.dq-note'))
root.querySelector('.dq-launch').remove()
initDirectory(root)
""" + (HERE/'dqe_directory.js').read_text(encoding="utf-8")
    return f"assets/dqe-fields-{language}.js", body


def directory(rows, language, *, prefix=None):
    dates = date_groups(rows, shelf=prefix is not None)
    if prefix is None:
        script = (HERE/'dqe_directory.js').read_text(encoding="utf-8")
        return (f'<div class="dq-directory">{controls(rows, language)}'
                f"{dates}<script>{script}\ninitDirectory(document.currentScript.parentElement)</script></div>")
    en = language == "en"
    asset, content = deferred_asset([key for key, _ in rows], language)
    version = hashlib.sha256(content.encode()).hexdigest()[:16]
    src = escape(prefix + asset + "?v=" + version)
    buttons = []
    for key, (label, _) in AREAS.items():
        count = sum(TOPICS[issue].area == key for issue, _ in rows)
        if count:
            buttons.append(f'<a class="lecture-primary" href="#dqe/field={key}">{escape(label[en])} ({count})</a>')
    return f"""<div class="dq-directory">
      {dates}
      <details class="dq-launch" hidden>
        <summary><strong>{'Find by field or method' if en else '분야·기법별로 찾기'}</strong><span class="series-chevron" aria-hidden="true"></span></summary>
        <div class="lecture-actions">{''.join(buttons)}
          <a class="lecture-primary" href="#dqe/all">{'All fields &amp; tags' if en else '전체 분야와 태그'} →</a></div>
        <p role="status" hidden>{'Could not load the filters. Use the date groups above.' if en else '태그를 불러오지 못했습니다. 위의 회차별 링크를 이용하세요.'}</p>
      </details>
      <script data-fields="{src}">{(HERE/'dqe_shelf.js').read_text(encoding="utf-8")}</script>
    </div>"""
