"""풍력 입찰 실습 전용 상태벡터 계산기. Python 표준 라이브러리만 쓴다.

두 .qmod 파일의 정해진 형식만 해석한다. Classiq 합성기나 범용 파서가 아니다.
벡터의 위치는 2 * row + flag로 정했다. 장치의 물리적 비트 순서와 무관하다.
"""
import argparse
import ast
import math
import operator
import random
import re
from bisect import bisect_right
from fractions import Fraction
from itertools import accumulate
from pathlib import Path

# (한 시간 발전량 [MWh], 부족분 매입가 [천 원/MWh])
SCENARIOS = [(2, 180), (4, 80), (6, 80), (8, 80)]


def settlement(bid, x, cost):
    return 60 * bid + 40 * max(x - bid, 0) - cost * max(bid - x, 0)


def contract(probabilities):
    """실습 회로와 독립적으로 계약에서 d, z, a, D를 유리수로 구한다."""
    d = [settlement(6, x, c) - settlement(4, x, c) for x, c in SCENARIOS]
    z = [Fraction(value + 240, 280) for value in d]
    a = sum(p * t for p, t in zip(probabilities, z))
    D = sum(p * value for p, value in zip(probabilities, d))
    return d, z, a, D


def state_vector(probabilities, rotations):
    # 준비 직후, 각 행의 (flag=0, flag=1) 진폭은 (√p, 0)이다.
    state = [v for p in probabilities for v in (math.sqrt(p), 0.0)]
    for condition, cutoff, theta in rotations:
        c, s = math.cos(theta / 2), math.sin(theta / 2)
        for row in range(4):
            if condition(row, cutoff):
                j = 2 * row
                x, y = state[j], state[j + 1]
                state[j], state[j + 1] = c * x - s * y, s * x + c * y
    return state


def sample(joint, shots, seed):
    """기저 상태를 한 번씩 뽑을 때마다 같은 초기 상태에서 시작한다."""
    cumulative = list(accumulate(joint))
    rng = random.Random(seed)
    counts = [0] * 8
    for _ in range(shots):
        index = bisect_right(cumulative, rng.random() * cumulative[-1])
        counts[index] += 1
    return counts


def report(probabilities, rotations, shots, seed):
    d, z, target_a, target_D = contract(probabilities)
    state = state_vector(probabilities, rotations)
    joint = [v * v for v in state]
    a = math.fsum(joint[1::2])
    print("row  bits    d    z      P(row,0)   P(row,1)   P(1|row)  진폭 대조")
    errors = []
    for r, p in enumerate(probabilities):
        j = 2 * r
        zero, one = joint[j:j + 2]
        conditional = f"{one / (zero + one):.7f}" if p else "    —    "
        goal = (math.sqrt(p * (1 - z[r])), math.sqrt(p * z[r]))
        if any(abs(state[j + k] - goal[k]) > 1e-12 for k in (0, 1)):
            errors.append(r)
        status = "확인 필요" if r in errors else "일치"
        print(f"{r:>2}    {r:02b}  {d[r]:>4}  {str(z[r]):>3}    "
              f"{zero:.7f}  {one:.7f}  {conditional}  {status}")
    print(f"계약  a = {target_a}  D = {target_D} 천 원")
    print(f"회로  a = {a:.12f}  280a − 240 = {280*a - 240:+.9f} 천 원")
    if errors:
        print(f"목표 진폭과 다른 row = {errors}. 해당 행의 조건과 회전각을 확인하세요.")
    if shots:
        counts = sample(joint, shots, seed)
        ones = sum(counts[1::2])
        print(f"모의 측정 (seed {seed})  행별 [n₀, n₁] = "
              f"{[counts[i:i+2] for i in range(0, 8, 2)]}")
        print(f"표본  â = {ones}/{shots} = {ones/shots:.12f}  "
              f"D̂ = {280*ones/shots - 240:+.9f} 천 원")
    return not errors


# 아래는 배포 예제의 입력 형식에 한정한 판독부다.
_ARITHMETIC = {ast.Add: operator.add, ast.Sub: operator.sub,
               ast.Mult: operator.mul, ast.Div: operator.truediv}
_FUNCTIONS = {"sqrt": math.sqrt, "asin": math.asin}
_COMPARE = {"==": operator.eq, ">=": operator.ge}


def angle(node):
    """숫자, pi, 사칙연산, sqrt, asin만 허용한다. 입력을 코드로 실행하지 않는다."""
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id == "pi":
        return math.pi
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -angle(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _ARITHMETIC:
        return _ARITHMETIC[type(node.op)](angle(node.left), angle(node.right))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCTIONS and len(node.args) == 1 and not node.keywords):
        return _FUNCTIONS[node.func.id](angle(node.args[0]))
    raise ValueError("회전각에는 숫자, pi, 사칙연산, asin, sqrt만 쓸 수 있습니다.")


def read_lab(path):
    text = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf-8"))
    main = re.fullmatch(
        r"\s*qfunc\s+main\s*\(\s*output\s+row\s*:\s*qnum<2>\s*,"
        r"\s*output\s+flag\s*:\s*qbit\s*\)\s*\{\s*"
        r"prepare_state\s*\(\s*\[([0-9.,\s]+)\]\s*,\s*0(?:\.0+)?\s*,\s*row\s*\)\s*;"
        r"\s*allocate\s*\(\s*flag\s*\)\s*;\s*(.*?)\s*\}\s*", text, re.S)
    if not main:
        raise ValueError("실습 파일의 main, prepare_state, allocate 형식을 유지하세요.")
    p = [Fraction(x.strip()) for x in main[1].split(",")]
    if len(p) != 4 or min(p) < 0 or sum(p) != 1:
        raise ValueError("확률은 합이 1인 음이 아닌 십진수 네 개여야 합니다.")
    control = re.compile(
        r"control\s*\(\s*row\s*(==|>=)\s*([0-3])\s*\)\s*\{\s*"
        r"RY\s*\(([^,;{}]+),\s*flag\s*\)\s*;\s*\}\s*")
    blocks, rotations = main[2], []
    while blocks:
        match = control.match(blocks)
        if not match:
            raise ValueError("이 계산기는 예제 형식의 control과 RY만 지원합니다.")
        theta = angle(ast.parse(match[3].strip(), mode="eval").body)
        if not math.isfinite(theta):
            raise ValueError("유한한 회전각을 입력하세요.")
        rotations.append((_COMPARE[match[1]], int(match[2]), theta))
        blocks = blocks[match.end():]
    return p, rotations


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, help="이 실습의 .qmod 파일")
    cli.add_argument("--shots", type=int, default=0, help="모의 측정 횟수 (기본 0)")
    cli.add_argument("--seed", type=int, default=28, help="난수 시드 (기본 28)")
    cli.add_argument("--check", action="store_true", help="목표 진폭과 다르면 종료 코드 1")
    args = cli.parse_args()
    if args.shots < 0:
        cli.error("측정 횟수는 0 이상이어야 합니다.")
    try:
        matches = report(*read_lab(args.file), args.shots, args.seed)
    except (ArithmeticError, OSError, SyntaxError, ValueError) as error:
        cli.error(str(error))
    if args.check and not matches:
        raise SystemExit(1)
