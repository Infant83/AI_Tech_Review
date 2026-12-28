"""A single accessible DQE directory for the lecture shelf and offline course."""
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


def directory(rows, language):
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
    dated = []
    for start in range(0, len(rows), 8):
        stop = min(start + 8, len(rows))
        dates = rows[start][0][:10] + " – " + rows[stop - 1][0][:10]
        marker = " open" if not start else ""
        units = "".join(unit for _, unit in rows[start:stop])
        dated.append(f'<details id="part{start+1}"{marker}><summary><strong>{start+1:02}–{stop:02}</strong>　{dates}</summary>'
                     f'<ol class="lecture-units" start="{start+1}">{units}</ol></details>')
    chips = ""
    if routes:
        chips = (f'<div class="dq-compare"><b>{"Compare cases" if en else "함께 읽기"}</b>'
                 f'{"".join(routes)}</div>')
    return f"""<div class="dq-directory">
    <style>{(HERE/'dqe_directory.css').read_text(encoding="utf-8")}</style>
    <div class="dq-panel" hidden>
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
    <div class="dq-dates">{''.join(dated)}</div>
    <p class="dq-note">{'Tags identify the methods and models in the original problems. The Qmod labs check selected steps on simulated inputs. They do not measure hardware performance.' if en else '기법·모형 태그는 원문에서 다룬 내용을 가리킵니다. Qmod 실습은 예제의 일부 계산을 검산합니다. 실제 양자 장비의 성능은 측정하지 않았습니다.'}</p>
    <script>{(HERE/'dqe_directory.js').read_text(encoding="utf-8")}</script>
    </div>"""
