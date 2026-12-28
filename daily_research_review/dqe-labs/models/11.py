"""모든 세 시편 결과를 열거한다. 1은 시편 불량을 뜻한다."""
from itertools import product
from math import isclose, prod


def inspect(r):
    ship, count = 0.0, 0.0
    for trial in product((0, 1), repeat=3):
        a, b, c = trial
        chance = prod(r if x else 1 - r for x in trial)
        release = (a == 0) if a == b else (c == 0)
        assert release == (sum(trial) < 2)
        ship += chance * release
        count += chance * (2 + (a != b))
    assert isclose(ship, (1 - r) ** 2 * (1 + 2 * r))
    assert isclose(count, 2 + 2 * r * (1 - r))
    return ship, count


good, count_good = inspect(0.10)
bad, count_bad = inspect(0.80)
alpha, beta = 1 - good, bad
cluster = 0.10
rows = [("독립", 1 - cluster, alpha), ("군집", cluster, 0.10)]
fix = 1
mixed_alpha = sum(p * z for _, p, z in rows)
mixed_beta = (1 - cluster) * beta + cluster * (1 - 0.80)
bars = [("양호 독립", 100 * alpha), ("양호 혼합", 100 * mixed_alpha),
        ("불량 독립", 100 * beta), ("불량 혼합", 100 * mixed_beta)]
assert [round(v, 2) for _, v in bars] == [2.8, 3.52, 10.4, 11.36]
assert isclose(rows[0][1] * rows[0][2], 0.0252)
max_cluster = min((0.03 - alpha) / (0.10 - alpha), (0.11 - beta) / (0.20 - beta))
assert isclose(max_cluster, 1 / 36)

if __name__ == "__main__":
    print("평균 검사량", round(count_good, 2), round(count_bad, 2))
    print("오판율(%)", [(name, round(risk, 2)) for name, risk in bars])
    print("군집 비율 상한", max_cluster)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
