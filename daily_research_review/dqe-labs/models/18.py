"""네 패턴의 간격 수정 시간을 분 단위로 계산한다."""
from itertools import product

edges = {"AB": 7, "AC": 2, "BC": 4, "AD": 3, "BD": 6}
placements = list(product(range(2), repeat=4))

def score(bits, costs):
    mask = dict(zip("ABCD", bits))
    conflicts = [pair for pair in costs if mask[pair[0]] == mask[pair[1]]]
    time = sum(costs[pair] for pair in conflicts)
    assert time == sum(w * (1 - (mask[u] - mask[v]) ** 2)
                       for (u, v), w in costs.items())
    return time, len(conflicts)

scores = {bits: score(bits, edges) for bits in placements}
assert min(scores.values()) == (5, 2)
assert min((number, time) for time, number in scores.values()) == (1, 7)
same = min(time for (a, b, c, d), (time, _) in scores.items() if a == b)
split = [(f"CD {c}{d}", scores[0, 1, c, d][0])
         for c, d in product(range(2), repeat=2)]
bars = [("AB 00 최단", same)] + split
assert [t for _, t in bars] == [7, 5, 8, 7, 10]
rows = [(name, 0.25, int(time <= 7)) for name, time in split]
fix = 2
assert sum(p * z for _, p, z in rows) == 0.5

extra = dict(edges, CD=4)
best = min((score(x, extra)[0], x) for x in placements if x[0] == 0)
assert best == (7, (0, 1, 1, 0))

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
