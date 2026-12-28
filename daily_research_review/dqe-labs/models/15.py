"""배송지별 쌍대가격을 대입하고 두 차량의 배차를 전수 비교한다."""
from itertools import combinations

cost = {"AB": 11, "CD": 9, "AC": 8, "BD": 11, "AD": 12, "BC": 10}


def reduced(prices):
    value = dict(zip("ABCD", prices))
    return {route: c - sum(value[x] for x in route) for route, c in cost.items()}


def dispatch(routes):
    return [(a + " + " + b, cost[a] + cost[b])
            for a, b in combinations(routes, 2) if set(a + b) == set("ABCD")]


initial = reduced((6, 5, 4, 5))
updated = reduced((5, 6, 3, 6))
trial = ("AC", "BD", "AD", "BC")
assert [initial[k] for k in trial] == [-2, 1, 1, 1]
assert [updated[k] for k in trial] == [0, -1, 1, 1]
assert dispatch(("AB", "CD", "AC")) == [("AB + CD", 20)]
bars = dispatch(cost)
assert [v for _, v in bars] == [20, 19, 22]
best = min(v for _, v in bars)
assert initial["AC"] + initial["BD"] == updated["AC"] + updated["BD"] == best - 20
prices = (5, 5, 3, 6)
assert min(reduced(prices).values()) >= 0 and sum(prices) == best

rows = [(k, 0.25, int(initial[k] < 0)) for k in trial]
fix = 0
flag = sum(p * z for _, p, z in rows)
assert flag == 0.25 and rows[fix][2] == 1
assert [k for k in trial if updated[k] < 0] == ["BD"]

if __name__ == "__main__":
    print("배차별 비용(만 원)", bars, "절감률", (20 - best) / 20)
    print("첫 가격에서의 행", rows, "플래그 확률", flag)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
