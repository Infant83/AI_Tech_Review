"""차량 세 대의 기본비와 게이트 비용. 단위는 만 원이다."""
from itertools import permutations, product
from math import isclose

base = [(2, 3, 9), (2, 6, 8), (9, 4, 2)]
plans = list(permutations((1, 2, 3)))

def indicators(plan):
    return int(plan[0] == 2), int(plan[1] == 1)

def total(plan, rate=2, minutes=2):
    x, y = indicators(plan)
    return sum(cost[route - 1] for cost, route in zip(base, plan)) + rate * minutes * x * y

bars = [("".join(map(str, plan)), total(plan)) for plan in plans]
assert [value for _, value in bars] == [10, 14, 11, 20, 15, 24]
assert min(plans, key=total) == (1, 2, 3)
assert min(plans, key=lambda p: total(p, rate=0)) == (2, 1, 3)
assert total((2, 1, 3), rate=1.5) == total((1, 2, 3)) == 10
assert total((2, 1, 3), minutes=1) == 9
assert total((2, 1, 3), minutes=90 / 60) == 10

rows = []
for x, y in product(range(2), repeat=2):
    count = sum(indicators(plan) == (x, y) for plan in plans)
    rows.append((f"xy {x}{y}", count / len(plans), x * y))
fix = 3
probability = sum(p * z for _, p, z in rows)
assert isclose(probability, 1 / 6) and isclose(0.25 / probability, 1.5)

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
