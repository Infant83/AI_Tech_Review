"""Teaching introductions for the first independent edition, keyed by stable lecture number."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'scripts'))
from dqe_topics import TOPICS, AREAS, COMMON, METHODS, APPLICATIONS

# Paired questions are optional reading. No exercise depends on another ZIP.
PAIRS = [
    (1, 15, "새 경로가 싸도 함께 출발할 경로를 찾아야 하는 이유는 무엇일까?",
     "Why does a cheap route still need a compatible partner?"),
    (2, 22, "반응물과 전이 상태의 에너지가 함께 움직이면 속도비는 어떻게 달라질까?",
     "How do shifts in both the reactant and transition state affect a rate ratio?"),
    (3, 5, "성공한 결과만 모으면 준비 횟수와 마감 위험 중 무엇을 놓치게 될까?",
     "What do accepted outcomes leave out about repeated preparations and deadlines?"),
    (4, 12, "정규화한 해에서 투자 비중과 선로 전력을 각각 어떻게 복원할까?",
     "What restores portfolio weights and megawatts from a normalized solution?"),
    (6, 13, "발전기를 켜거나 결제를 묶을 때 가능한 선택지가 어떻게 달라질까?",
     "How does starting a generator or grouping payments change the feasible choices?"),
    (7, 20, "분자 특성의 예측값만으로 에너지가 언제 전달되는지 알 수 있을까?",
     "What else would a molecular property prediction need to tell us about transfer times?"),
    (8, 11, "같은 평균이라도 한 날이나 한 묶음에 실패가 몰리면 판단이 달라질까?",
     "How do failures clustered on a day or in a batch change decisions at a fixed average?"),
    (9, 18, "두 그룹 사이를 가르는 선에 간섭과 수정 시간을 각각 어떻게 반영할까?",
     "How can a cut represent interference in one case and repair time in another?"),
    (10, 17, "두 차이에 같은 에너지가 들어가면 오차가 줄어들까, 커질까?",
     "When two differences share an energy, do its errors cancel or reinforce each other?"),
    (14, 16, "무엇을 더 정밀하게 재야 두 후보를 가려낼 수 있을까?",
     "Which measurement needs greater precision to distinguish two candidates?"),
    (19, 24, "계약이나 입찰의 우열을 가릴 때와 금액을 보고할 때 필요한 정밀도는 같을까?",
     "Does ranking two contracts or bids require the same precision as quoting amounts?"),
]
RELATED = {i:(j,ko,en) for a,b,ko,en in PAIRS for i,j in [(a,b),(b,a)]}
RELATED[21]=(1,"주문을 한 번씩 배송해도 게이트 사용 시간이 겹치면 어떤 비용이 생길까?",
             "Which cost can a shared gate add even when each order is served once?")
RELATED[23]=(12,"크기 정보가 사라진 두 분포에서 진동의 세기와 선로 전력을 어떻게 되찾을까?",
             "What restores vibration magnitude and line flow after normalization?")
KEYS = set("background algorithm principle formulation equation caption scope bridge background_en principle_en source".split())


def lesson(unit):
    folder = HERE/'faculty_tex/origins'
    text = json.loads((folder/(unit.num+'.json')).read_text(encoding='utf-8'))
    diagram = (folder/(unit.num+'.tex')).read_text(encoding='utf-8').strip()
    if set(text) != KEYS or not all(isinstance(s,str) and s.strip() for s in text.values()):
        raise ValueError(f"Incomplete introduction {unit.num}")
    if diagram.count(r'\begin{tikzpicture}')!=1 or not diagram.endswith(r'\end{tikzpicture}'):
        raise ValueError(f"Expected one editable diagram for {unit.num}")
    topic = TOPICS[unit.issue['id']]
    area = COMMON if topic.area=='common' else AREAS[topic.area][0]
    app = APPLICATIONS[topic.applications.split()[0]]
    method = [' · '.join(METHODS[k][lang] for k in topic.methods.split()) for lang in (0,1)]
    pair, ko, en = RELATED[unit.i]
    return dict(**text, diagram=diagram, area=area, app=app, method=method,
                pair=f'{pair:02}', transfer=(ko,en))
