"""Two-van dispatch. Distances and penalty weights are in km."""
from itertools import combinations
from math import isclose

routes = [("AB", 42), ("CD", 45), ("AC", 37), ("BD", 44), ("AD", 36), ("BC", 40)]


def assess(choice):
    orders = "".join(routes[i - 1][0] for i in choice)
    distance = sum(routes[i - 1][1] for i in choice)
    violation = sum((orders.count(item) - 1) ** 2 for item in "ABCD")
    return distance, violation


pairs = list(combinations(range(1, 7), 2))
valid = [pair for pair in pairs if assess(pair)[1] == 0]
assert len(pairs) == 15 and valid == [(1, 2), (3, 4), (5, 6)]
best = min(assess(pair)[0] for pair in valid)
initial = assess((1, 2))[0]
saving = (initial - best) / initial
assert best == 76 and isclose(saving, 11 / 87)

# The boundary here compares just the two specified dispatches.
distance, errors = assess((3, 5))
tie = (best - distance) / errors
assert (distance, errors, tie) == (73, 2, 1.5)


def score(choice, weight):
    distance, errors = assess(choice)
    return distance + weight * errors


assert score((5,), 2) == 40 and score((), 2) == 8
selected = valid + [(3, 5)]
bars = [(f"R{i}+R{j}", assess((i, j))[0]) for i, j in selected]
rows = [(name, 1 / len(selected), int(assess(pair)[1] == 0))
        for (name, _), pair in zip(bars, selected)]
fix = 2
target = sum(p * z for _, p, z in rows)
assert target == 0.75 and rows[fix][1:] == (0.25, 1)

if __name__ == "__main__":
    print(bars, f"best = {best} km, saved = {saving:.1%}, tie = {tie} km")
    print(rows, f"P(flag=1) = {target}")
