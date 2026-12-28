"""세 모선의 DC 모형과 성공 조건을 포함한 결합확률."""
from math import isclose, sqrt


def solve(power):
    b = power / 1000
    y = b / 3
    x = 2 * y
    assert isclose(2 * x - y, b) and isclose(2 * y - x, 0)
    flow = 1000 * (x - y)
    assert isclose(1000 * x + flow, power)  # 모선 1에서 유출 합계
    r = (x*x + y*y) / (b*b)
    s = (x - y)**2 / (2 * (x*x + y*y))
    return flow, r, s


def limits(power, low=0.045, high=0.080):
    return power * sqrt(2 * low) - 5, power * sqrt(2 * high) + 5


flow, r, s = solve(180)
rows = [("실패", 1 - r, 0), ("성공", r, s)]
fix = 1
joint = sum(p * z for _, p, z in rows)
assert isclose(joint, 1 / 18)
for power in (90, 180):
    f, success, projection = solve(power)
    assert isclose(r, success) and isclose(s, projection)
    assert isclose(f, power * sqrt(2 * joint))
assert limits(90) == (22, 41) and limits(180) == (49, 77)
bars = [("직접 하한", flow - 5), ("직접 상한", flow + 5),
        ("확률 하한", limits(180)[0]), ("확률 상한", limits(180)[1])]
threshold = (55 / 180)**2 / 2
assert isclose(limits(180, threshold)[0], 50)
assert limits(180, 0.047)[0] > 50
assert round(180 * sqrt(2 * s), 2) == 80.50

if __name__ == "__main__":
    print("결합확률", joint, "180 MW 계획의 전력 구간", bars)
    print("경보 경계", threshold, "바뀐 하한(MW)", limits(180, 0.047)[0])
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
