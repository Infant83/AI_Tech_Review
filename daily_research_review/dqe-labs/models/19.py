"""가상 재보험 계약. 계산은 억 원, 막대는 만 원을 단위로 한다."""
from math import isclose

losses = [20, 60, 120, 180]
prob = [0.70, 0.20, 0.08, 0.02]
premium = 2.2
cap_a, cap_b = 60, 100
scale = cap_b - cap_a

def recovery(loss, cap):
    return min(cap, max(0, loss - 40))

diff = [recovery(l, cap_b) - recovery(l, cap_a) for l in losses]
assert diff == [0, 0, 20, 40]
rows = [(f"{l}억 원", p, d / scale) for l, p, d in zip(losses, prob, diff)]
fix = 2
assert isclose(sum(p * z for _, p, z in rows), 0.06)

def mean_extra(q):
    weights = [prob[0] + prob[3] - q, prob[1], prob[2], q]
    assert min(weights) >= 0 and isclose(sum(weights), 1)
    return sum(p * d for p, d in zip(weights, diff))

bars = [(f"{100*q:.2f}%", round(10000 * (mean_extra(q) - premium)))
        for q in (0.020, 0.018, 0.0175, 0.015, 0.014)]
assert [value for _, value in bars] == [2000, 1200, 1000, 0, -400]
assert isclose((premium - mean_extra(0)) / scale, 0.015)
center, radius = mean_extra(0.0175), 0.003 * scale
assert center - radius < premium < center

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
