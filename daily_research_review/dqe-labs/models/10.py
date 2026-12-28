"""장벽 차이의 단위는 meV, 시간 단위는 초다."""
from math import ceil, exp, hypot, isclose, log, sqrt


def selectivity(d):
    return 1 / (1 + exp(-d / 30))


def vqe(shots, rate=100):
    # 구조별 표준오차는 같고 각 구조의 최종 측정은 독립이다.
    se = 10 * sqrt(10000 / shots)
    return center - bias - 2 * hypot(se, se), 330 + 2 * shots / rate


center = (720 + 30) - (640 + 10)
bias = 18
threshold = 30 * log(9)
assert center == 100 and isclose(selectivity(threshold), 0.9)
plans = {"CI": (center - bias, 160), "VQE 1만": vqe(10000), "VQE 4만": vqe(40000)}
assert [t for d, t in plans.values()] == [160, 530, 1130]
assert [k for k, (d, t) in plans.items() if d >= threshold and t <= 600] == ["CI"]
bars = [(k, d) for k, (d, t) in plans.items()]
assert [round(d, 2) for k, d in bars] == [82, 53.72, 67.86]
rows = [(k, 0.5, selectivity(d)) for k, d in bars[1:]]
fix = 1
flag = sum(p * z for _, p, z in rows)
assert isclose(flag, 0.8813330395755745)
assert isclose(rows[fix][2], 0.9056745349601122)
rate = ceil(80000 / (600 - 330))
assert rate == 297 and vqe(40000, rate)[1] <= 600 < vqe(40000, rate - 1)[1]

if __name__ == "__main__":
    for name, (gap, seconds) in plans.items():
        print(name, f"{gap:.2f} meV", f"{selectivity(gap):.2%}", seconds, "s")
    print("플래그 확률", flag, "최소 초당 샷 수", rate)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
