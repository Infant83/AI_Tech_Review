"""Build independent self-contained DQE tutorials. Execute before packaging."""
import argparse
import copy
import json
import math
from pathlib import Path
from textwrap import dedent
import nbformat as nb
from course import get, here, root
from notebook_recipes import RECIPES


def lecture(i):
    u = get(i)
    if i != 24:
        return u
    u.concept = "풍력과 부족분 매입가의 결합분포"
    u.given = ("한 시간의 입찰량은 4 또는 6 MWh다. 계약 단가는 60, 초과분 판매가는 40이다. "
               "발전량과 부족분 매입가의 쌍은 (2,180), (4,80), (6,80), (8,80)이고 확률은 0.1, 0.2, 0.3, 0.4다. "
               "발전량의 단위는 MWh, 금액 단가는 천 원/MWh다. 전량 체결, 위험중립을 가정한다. 기대 차이의 허용 오차는 2천 원이며 요구 성공률은 95% 이상, 시한은 4초다.")
    u.tasks = ["생산량과 단가를 같은 행에 두고 입찰액별 순정산액을 구하라.",
               "부족분 매입가만 평균값으로 바꾸면 결정이 유지되는가?",
               "표시 확률의 오차를 정산액의 오차로 바꾸는 식을 써 보자."]
    u.encoding = ("6 MWh 입찰에서 4 MWh 입찰을 뺀 정산액 차이를 d(천 원)라고 한다. "
                  "최소 −240, 최대 40을 각각 0과 1에 대응시켜 z=(d+240)/280으로 바꾼다. "
                  "한 행은 발전량과 그때의 매입가를 함께 담아야 한다.")
    u.labtask = "행 1의 회전각을 복원하라. 약정량 선택이 같은 두 회로에서도 정산액이 얼마나 달라질 수 있을까?"
    u.labanswer = "행 1의 d는 −40이고 z는 5/7이다. 이 행의 기여분은 1/7이다. 전체 확률은 49/70에서 59/70으로, 기대 차이는 −44천 원에서 −4천 원으로 바뀐다."
    u.derive = ["계약의 순정산액은 60b+40 max(x−b,0)−c max(b−x,0)이다. 네 차이는 −240, −40, 40, 40천 원이다.",
                "매입가만 평균 90으로 바꾸면 차이는 −60, −60, 40, 40천 원이 된다. 기대 차이가 +10천 원으로 바뀌면서 6 MWh가 유리해진다.",
                "기대 차이 D=280a−240이므로 0.0062의 확률 오차는 1.736천 원으로 환산된다. 표본 빈도에는 이 오차 상한이 저절로 주어지지 않는다."]
    u.extension = "생산량 2 MWh인 행의 확률을 얼마만큼 8 MWh 행으로 옮겨야 두 입찰이 동점일까?"
    u.solution = "기대 차이가 이동량 1당 280천 원 늘어난다. 따라서 4/280, 약 1.43%포인트를 옮기면 된다."
    u.limit = "여기서는 표시 큐비트의 확률을 직접 계산하고 표본을 뽑는다. 양자 진폭 추정(QAE)의 제어 반복, 신뢰도 보장과 장비 지연은 포함되지 않는다."
    u.rows = [(f'{2+2*j} MWh', p, z) for j,(p,z) in enumerate(zip([.1,.2,.3,.4],[0.,5/7,1.,1.]))]
    u.fix = 1
    return u


def clean(s):
    return dedent(s).strip()


# The display uses system fonts in the notebook front end. Labels and values
# remain available in the text output and never require remote images.
PLOT = '''
from html import escape
from IPython.display import display, SVG

def profile(labels, weights, marked):
    """가로축 0~1. 배경은 p, 진한 막대는 p×z다. 왼쪽에는 논리 주소를 쓴다."""
    h = 96 + 42*len(labels)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 690 {h}" width="100%" role="img">',
             '<title>행 선택 확률과 플래그 1의 결합확률</title>',
             '<rect width="100%" height="100%" rx="10" fill="#f5f8fa"/>',
             '<g font-family="system-ui,sans-serif" font-size="14" fill="#133449">',
             '<text x="18" y="26" font-weight="bold">행과 사례</text>',
             '<text x="195" y="26" font-weight="bold">행 선택 확률 p</text>',
             '<text x="355" y="26" fill="#00645e" font-weight="bold">그중 표시된 몫 p × z</text>',
             '<text x="668" y="26" text-anchor="end">p × z</text>']
    for i,(label,w,m) in enumerate(zip(labels,weights,marked)):
        y = 44 + i*42
        parts += [f'<text x="18" y="{y+16}">{i} · {escape(label)}</text>',
                  f'<rect x="195" y="{y}" width="{370*w}" height="22" fill="#bdd0dd"/>',
                  f'<rect x="195" y="{y+5}" width="{370*m}" height="12" fill="#007268"/>',
                  f'<text x="668" y="{y+16}" text-anchor="end">{m:.6f}</text>']
    for k in range(5):
        x = 195 + 370*k/4
        parts += [f'<text x="{x}" y="{h-25}" text-anchor="middle">{k/4:g}</text>']
    display(SVG("".join(parts) + '</g></svg>'))

profile(labels, p, joint)
'''


def build(template, u, notes, solved, version):
    book = copy.deepcopy(template)
    book.cells.clear()
    def add(kind, source):
        cell = (nb.v4.new_markdown_cell if kind == 'md' else nb.v4.new_code_cell)(clean(source))
        cell.id = f"dqe-{u.num}-{'answer' if solved else 'lab'}-{len(book.cells)+1:02}"
        book.cells.append(cell)
    def md(s):
        add("md",s)
    def code(s):
        add("code",s)
    r = u.fix
    names = [label for label,_,_ in u.rows]
    prob = [float(p) for _,p,_ in u.rows]
    angles = [float(2*math.asin(math.sqrt(z))) if j!=r else 0. for j,(_,_,z) in enumerate(u.rows)]
    recipe, formula, measure = RECIPES[u.i]
    expected = sum(float(p*z) for _,p,z in u.rows)
    objective = '풀이와 검산' if solved else '학생 실습'
    badge = ' · '.join(x for x in u.issue['tags'] if x!='Exercise')
    md(f"""# {u.num}　{u.title}

**{objective}**　|　DQE · {u.date}　|　{badge}

{u.hook}

**이 강의에서 배울 것**

{u.concept}에 관한 문제를 풀고, 회로에서 얻은 값으로 **{measure}** 항목을 어떻게 구하는지 설명한다. 마지막에는 입력 조건을 바꾸어 판단이 유지되는지 확인한다.

대학 학부 수준의 조건부확률과 Python 리스트를 가정한다. **문제 → 행과 각도 → Qmod 모델 → 검산 → 적용 범위** 순서로 위에서 아래까지 실행한다. Classiq {version}과 Python 3.12로 검수했다. 일단 설치하고 나면 외부 연결 없이 실행된다.""")
    md("## 1　무엇을 결정할까?\n\n" + u.given + "\n\n" +
       "\n".join(f"{j}. {s}" for j,s in enumerate(u.tasks,1)) +
       "\n\n**자료 범위**　" + notes['source'] + " 계산은 교육용 예제에 한정한다.")
    if solved:
        md("### 손계산의 순서\n\n" + "\n\n".join(f"**{j}**　{s}" for j,s in enumerate(u.derive,1)))
    else:
        md("### 내 가설\n\n아래 두 줄에 예상과 이유를 적자. 먼저 **무엇을 분모로 썼는지** 한 문장으로 설명하고 회로를 확인한다.")
        code('예상 = ""  # 계산한 값과 단위를 함께 기록한다.\n근거 = ""  # 어떤 가정이 달라지면 판단이 달라질까?')
    md("## 2　문제에서 회로로\n\n"+u.encoding+"\n\n**바꿔 볼 것**　"+u.labtask+
       r"""

행 번호는 0부터 시작한다. 주소 확률을 $p_i$, 해당 행에서 표시할 비율을 $z_i$라고 두자. 주소 $i$에서 $|0\rangle$을 $R_y(\theta_i)$로 돌리면 $|1\rangle$의 진폭은 $\sin(\theta_i/2)$이다.

$$\theta_i=2\arcsin\sqrt{z_i},\qquad P(i,1)=p_i\sin^2(\theta_i/2),\qquad a=P(1)=\sum_i p_i z_i.$$

$0\leq\theta_i\leq\pi$ 범위를 쓴다. $p_i=0$이면 그 행의 기여분은 0이다. 이때 표본에서 그 행의 조건부확률을 추정할 수 없다.""")
    code(f"""from math import asin, cos, exp, fsum, hypot, isclose, pi, sin, sqrt

# 배열의 인덱스가 Qmod의 논리 주소 row다. 상태 준비에는 확률을 넘긴다.
labels = {names!r}
p = {prob!r}
repair = {r}  # {names[r]}에 해당하는 행
initial = {angles!r}  # 라디안. 지정한 행에서만 회전이 누락된 시작 모형이다.
assert len(p) == len(labels) == len(initial)
assert min(p) >= 0 and isclose(fsum(p), 1.0, abs_tol=1e-14)
for i, (label, w, angle) in enumerate(zip(labels, p, initial)):
    note = ' ← 수정할 행' if i == repair else ''
    print(f'주소 {{i}}  {{label}}   p={{w:.7g}}   θ={{angle:.8g}} rad{{note}}')""")
    if solved:
        md("### 행의 조건을 다시 계산한다\n\n"+u.labanswer+"\n\n중간값은 식 그대로 계산하고, 숫자를 출력할 때만 자릿수를 줄인다.")
        code(recipe+"\nassert len(goal) == len(p) and all(0 <= v <= 1 for v in goal)\nmy_z = goal[repair]")
    else:
        md(f"### 행 {r}의 값을 정하자\n\n{notes['pitfall']}\n\n처음에는 그대로 실행해 어느 행의 기여분이 빠졌는지 보자. 그다음 `None`을 계산한 식으로 바꾸고 이 셀부터 끝까지 다시 실행한다. `my_z`에는 각도 대신 0~1의 비율을 쓴다.")
        code("my_z = None  # 직접 고칠 곳. 예를 들어 절반이라면 1/2를 쓴다.\n# 인쇄된 근사 각도를 복사하면 정밀 검산에서 오차가 날 수 있다.")
    code("""angles = initial.copy()  # 재실행해도 기존 회전이 누적되지 않는다.
if my_z is not None:
    if not 0 <= my_z <= 1:
        raise ValueError('조건부 비율은 0과 1 사이여야 합니다.')
    angles[repair] = 2 * asin(sqrt(my_z))
print(f'적용할 회전각 {angles[repair]:.12g} rad')""")
    md("""## 3　Python Qmod를 네이티브 Qmod로 옮기기

한 주소를 고르면 플래그에 무엇을 기록해야 할까? `row`는 여러 경우를 동시에 표현하는 주소 레지스터이고 `flag`는 판정이나 크기를 기록하는 한 큐비트다.

1. `prepare_state`는 입력 확률의 제곱근을 진폭으로 준비한다. 두 번째 인수 0.0은 근사 오차 허용치다.
2. `allocate`가 새 플래그를 영 상태로 만든다.
3. `control`은 주소를 중간에 읽지 않고 해당 주소에서만 `RY`를 적용한다.
4. `create_model`과 `write_qmod`는 모델과 소스를 만든다. 다음 셀은 로그인, 원격 합성, 유료 실행을 요청하지 않는다.""")
    sdk = """from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from classiq import (Output, QBit, QNum, RY, allocate, control, create_model,
                     prepare_state, qfunc, write_qmod)

print("Classiq SDK", version("classiq"))
bits = len(p).bit_length() - 1
assert 2**bits == len(p)  # 예제는 주소가 두 개 또는 네 개다.

@qfunc
def main(row: Output[QNum[bits]], flag: Output[QBit]):
    prepare_state(p, 0.0, row)    # p의 순서가 논리 주소의 순서다.
    allocate(flag)                # 각 행에서 같은 플래그를 사용한다.
    for i in range(len(angles)):
        # 이 루프는 모델을 작성할 때 펼쳐진다. 한 주소에 회전 하나가 대응한다.
        control(row == i, lambda: RY(angles[i], flag))

# 임시 폴더만 사용한다. 생성된 텍스트는 native 변수에 남는다.
with TemporaryDirectory() as tmp:
    model = create_model(main)
    write_qmod(model, "trial", directory=Path(tmp), decimal_precision=16)
    native = (Path(tmp) / 'trial.qmod').read_text(encoding='utf-8')
print(native)"""
    code(sdk)
    md(f"""**소스 읽기**　출력의 `control (row == {r})` 바로 안쪽 `RY`를 찾자. 이 회전이 **{names[r]}**의 표시 비율을 바꾼다. 주소와 회전이 어떻게 연결되는지 확인하자.

각 행의 결합확률 `joint[i]`를 모두 더하면 전체 확률 `a`다. **{measure}**의 환산식은 `{formula}`이다. 식에서 특정 행을 따로 쓰는지, 무엇을 분모로 삼는지 표시하자.

`native`를 텍스트로 복사하면 Classiq 모델 편집기에서 읽을 수 있다. 별도 실행에는 계정과 자원 한도가 적용될 수 있다.""" +
       (" 이 노트북은 네 행을 따로 쓴다. 원호의 실습 파일은 각도가 같은 마지막 두 행을 `row >= 2`로 묶었다." if u.i==24 else ""))
    md("## 4　내보낸 회로와 손계산 비교\n\n아래 계산기는 방금 만든 예제의 숫자 각도와 행 번호만 읽는다. 두 실수 진폭의 제곱합으로 정규화를 점검한다. 범용 Qmod 실행기나 양자 장비에서 얻은 측정값과는 구별해야 한다.")
    code(r'''import re

# 출력된 Qmod의 각 회전과 행을 짝지어 잘못된 제어 주소도 점검한다.
pairs = re.findall(r'control\s*\(row\s*==\s*(\d+)\)\s*\{\s*RY\(([-+0-9.eE]+),\s*flag\)', native)
assert sorted(int(k) for k,v in pairs) == list(range(len(p))), 'Qmod의 제어 주소를 확인하세요.'
theta = dict((int(k),float(v)) for k,v in pairs)
state = [(sqrt(w)*cos(theta[i]/2), sqrt(w)*sin(theta[i]/2))
         for i,w in enumerate(p)]  # 행마다 (flag=0, flag=1)의 진폭 쌍이다.
assert isclose(fsum(x*x+y*y for x,y in state), 1.0, abs_tol=1e-12)
joint = [y*y for x,y in state]
a = fsum(joint)
for i, value in enumerate(joint):
    conditional = f'{value / p[i]:.8f}' if p[i] > 0 else '관측 불가'
    print(f'{labels[i]}   P(행,1)={value:.8f}   P(1|행)={conditional}')
print(f'P(flag=1) = {a:.10f}')''')
    md("### 그림 1　어느 행이 전체 확률에 기여하는가?\n\n연한 막대 전체가 그 행을 뽑는 확률이고, 안쪽의 가는 막대가 그 행과 플래그 1이 함께 나타나는 확률이다. 가는 막대의 길이를 더해 앞 셀의 마지막 값과 대조한다.")
    code(PLOT)
    if solved:
        code(f"""# 행별 검사가 있어야 두 행의 반대 방향 오차가 서로 상쇄되는 일을 잡을 수 있다.
for i, (w, z) in enumerate(zip(p, goal)):
    assert isclose(joint[i], w*z, rel_tol=1e-11, abs_tol=1e-13), labels[i]
assert isclose(a, {expected!r}, rel_tol=1e-11, abs_tol=1e-13)
before = fsum(w*sin(t/2)**2 for w,t in zip(p, initial))
assert isclose(a-before, p[repair]*goal[repair], abs_tol=1e-12)
print(f'수정 전 {{before:.9g}} → 수정 후 {{a:.9g}}')
value = {formula}
print(f'{measure} = {{value:.10g}}')""")
    else:
        code(f"""# 보충 검산용 셀. 입력한 값이 맞는지 문제의 조건을 다시 계산해서 확인한다.
{recipe}
if my_z is None:
    print('현재는 시작 모형입니다. {r}번 행을 수정한 뒤 다시 실행하세요.')
elif all(isclose(joint[k], p[k]*goal[k], rel_tol=1e-10, abs_tol=1e-12) for k in range(len(p))):
    print('회전 복원 성공. 아래 질문에 답하면서 원래 단위로 환산해 보세요.')
else:
    print('다시 계산해 보세요. 주소 확률과 그 행에서의 표시 비율을 구별했나요? 중간값은 반올림하지 말고 식을 그대로 쓰세요.')""")
        book.cells[-1].metadata["jupyter"] = {"source_hidden": True}
    md("""## 5　유한한 표본에서 보이는 차이

한 번의 모의 측정에서는 한 행과 플래그 값 하나만 얻는다. 독립적으로 같은 상태를 다시 준비한다고 가정한다. 아래 빈도는 전체 확률 `a`만 추정한다. 행별 값이 필요한 환산식에는 주소도 함께 집계해야 한다. `shots`를 256과 4096으로 바꾸고 시드도 바꿔 보자. 오차의 전형적인 크기와 이번 한 번의 오차를 구분한다.""")
    code("""from random import Random

shots = 4096
seed = 29
rng = Random(seed)
# 2*i는 행 i에서 플래그 0, 2*i+1은 플래그 1이다. 장비 비트 순서를 가정하지 않는다.
weights = [amp*amp for pair in state for amp in pair]
draws = rng.choices(range(len(weights)), weights=weights, k=shots)
freq = sum(v % 2 for v in draws) / shots
spread = sqrt(a*(1-a)/shots)  # 주어진 a에서 독립 시행으로 얻는 빈도의 표준편차
print(f'표본 빈도 {freq:.6f}   이론값 {a:.6f}   빈도의 표준편차 {spread:.6f}')""")
    extension = u.extension
    if not solved and u.i == 1:
        extension = extension.replace("76 km 배차의", "앞에서 구한 최단 유효 배차의")
    md("## 6　현장에 적용하기 전에\n\n다음 두 질문은 위의 회로를 그대로 두고 종이에 풀어 보자.\n\n**검산 질문**　"+notes["question"]+
       "\n\n**조건을 바꿔 보기**　"+extension+
       ("\n\n### 검산과 해석\n\n"+notes["feedback"]+"\n\n"+u.solution if solved else
        "\n\n계산 과정과 함께 한 문단으로 답하자. 두 질문을 먼저 풀고 나서 짝이 되는 풀이 노트북으로 확인한다.")+
       "\n\n**적용 범위**　"+u.limit)
    md("""### 더 읽기

[Classiq 상태 준비](https://docs.classiq.io/qmod-reference/library-reference/core-library-functions/prepare_state_and_amplitudes/prepare_state_and_amplitudes) · [조건부 연산](https://docs.classiq.io/qmod-reference/language-reference/statements/control) · [모델 내보내기](https://docs.classiq.io/sdk-reference/synthesis) · [Y축 회전 행렬](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.RYGate)

ATRL · Daily Quantum Exercise · 대학 강의 실습""")
    nb.validate(book)
    return book


def generate(path, template, version):
    notes = json.loads((here / "teaching.json").read_text(encoding="utf-8"))
    for i in range(1,25):
        u = lecture(i)
        target = path / u.num
        target.mkdir(parents=True, exist_ok=True)
        for solved, label in ((False, "lab"), (True, "solution")):
            book = build(template, u, notes[u.num], solved, version)
            nb.write(book, target / f"{u.num}-{label}.ipynb")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--template", type=Path)
    parser.add_argument("--sdk-version", required=True)
    args = parser.parse_args()
    source = json.loads(args.template.read_text(encoding="utf-8")) if args.template else nb.v4.new_notebook()
    source["cells"] = []
    generate(args.destination, nb.from_dict(source), args.sdk_version)
