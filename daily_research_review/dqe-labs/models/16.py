"""원점에서 유효 검출 수의 기댓값으로 변위 오차를 계산한다."""
from math import ceil, floor, isclose, sqrt

eta = 0.80
target = 0.60


def evaluate(k, contrast, rate, fixed):
    # 한 번에 k개를 입사시킨다. Q는 입사 횟수를 쌍 단위로 센다.
    detection = eta ** k
    slope = k * contrast / 2

    def sigma(n):
        return 50 / (2 * slope * sqrt(n * detection))

    n = ceil((50 / (2 * slope * target))**2 / detection)
    assert sigma(n) <= target < sigma(n - 1)
    assert k * n <= 10000
    return n, fixed + n / rate, sigma(10000 // k)


c, tc, sc = evaluate(1, 1, 20000, 0.15)
q, tq, sq = evaluate(2, 0.90, 5000, 0.30)
assert (c, q) == (8681, 3349)
assert (round(sc, 3), round(sq, 3)) == (0.559, 0.491)
assert tc < 0.90 < tq
bars = [("레이저 C", tc), ("두 광자 Q", tq)]

# 행은 광자별 검출 여부, 플래그는 유효한 + 기록이다.
rows = []
for key in ("00", "01", "10", "11"):
    p = eta ** key.count("1") * (1 - eta) ** key.count("0")
    rows.append((key, p, 0.5 if key == "11" else 0))
fix = 3
flag = sum(p * z for _, p, z in rows)
assert isclose(sum(p for _, p, _ in rows), 1)
assert isclose(flag * 5000, 1600) and isclose(flag / rows[fix][1], 0.5)
deadline = ceil(q / (0.90 - 0.30))
faster = floor(q / (tc - 0.30)) + 1
assert (deadline, faster) == (5582, 11791)

if __name__ == "__main__":
    print("최소 입사량(광자)", c, 2 * q, "소요 시간(초)", bars)
    print("입사 쌍당 + 확률", flag, "시한 및 속도 비교(쌍/초)", deadline, faster)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
