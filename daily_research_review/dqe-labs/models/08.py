"""Supplier selection. Cost unit is 10,000 won. All quantities are boxes."""
from itertools import combinations
from math import asin, isclose, pi, sqrt

demand = 8
supply = {"A": (6, 12), "B": (4, 9), "C": (4, 11)}
policies = ["".join(subset) for n in range(4) for subset in combinations(supply, n)]
base = (0.70, 0.20, 0.10)
stress = (0.70, 0.05, 0.25)


def evaluate(policy, probabilities):
    fee = sum(supply[s][1] for s in policy)
    delivered = [sum(supply[s][0] for s in policy if s in active)
                 for active in ("ABC", "BC", "A")]
    missing = [max(0, demand - n) for n in delivered]
    loss = sum(p * n for p, n in zip(probabilities, missing))
    service = sum(p for p, n in zip(probabilities, missing) if n == 0)
    return fee + 10 * loss, service, 1 - loss / demand, missing


results = {key: evaluate(key, base) for key in policies}
bars = [(key, results[key][0]) for key in policies if len(key) >= 2]
assert [cost for _, cost in bars] == [31, 33, 28, 34]
eligible = [key for key, (_, service, _, _) in results.items()
            if service > 0.9 or isclose(service, 0.9)]
assert eligible == ["BC", "ABC"]
assert min(eligible, key=lambda key: results[key][0]) == "BC"
assert max(evaluate(key, stress)[1] for key in policies) == 0.75
assert evaluate("ABC", stress)[2] == 0.9375

# Merge only scenarios with identical fill fractions under ABC.
_, service, fill, missing = results["ABC"]
assert missing[:2] == [0, 0]
rows = [("전량 도착", sum(base[:2]), 1.0), ("공동 중단", base[2], 1 - missing[2] / demand)]
fix = 1
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(angle, 2 * pi / 3)
assert isclose(target, fill) and isclose(fill - service, 0.075)

if __name__ == "__main__":
    print(bars, f"ABC full delivery = {service:.1%}, fill = {fill:.1%}")
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
