"""두 채널 배정의 전수 비교와 가중 간섭 확률."""
from itertools import product
from math import isclose


def scores(bc):
    # 비트 순서는 A, B, C, D다. AD는 가중치가 없다.
    edges = {(0, 1): 3, (0, 2): 4, (1, 2): bc, (1, 3): 4, (2, 3): 3}
    return {"".join(x): sum(w for (i, j), w in edges.items() if x[i] == x[j])
            for x in product("01", repeat=4)}


cost = scores(5)
p5 = {"0110": 18, "0011": 22}
seconds = 0.8 + 0.1 + 0.2
assert [x for x in p5 if p5[x] >= 20 and seconds <= 5] == ["0011"]
assert [x for x in cost if cost[x] == min(cost.values())] == ["0110", "1001"]
total = cost["0000"]
assert total - min(cost.values()) == 14

bars = [(x, cost[x]) for x in p5]
rows = [(x, 1 / len(bars), f / total) for x, f in bars]
fix = 1
flag = sum(p * z for _, p, z in rows)
assert isclose(flag * total, 5.5)
assert isclose(flag - rows[fix][1] * rows[fix][2], 5 / 38)

# 가운데 가중치를 바꾸어 두 경우의 최소 점수와 동점 여부를 확인한다.
for w in (5, 6, 7):
    results = scores(w)
    assert min(f for x, f in results.items() if x[1] == x[2]) == w
    assert min(f for x, f in results.items() if x[1] != x[2]) == 6

if __name__ == "__main__":
    print("간섭 점수", bars, "플래그 확률", flag, "평균 점수", flag * total)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
