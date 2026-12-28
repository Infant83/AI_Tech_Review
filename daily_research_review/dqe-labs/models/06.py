"""Two one-hour dispatch intervals. Outputs are MW, costs are dollars."""
from itertools import product
from math import asin, isclose, sqrt

ranges = [(40, 80), (10, 50)]
prices, starts = (20, 35), (200, 20)


def dispatch(demand):
    # For each on/off pair, maximize the cheaper unit's output in its feasible interval.
    for on in product((0, 1), repeat=2):
        (a_lo, a_hi), (b_lo, b_hi) = [
            (flag * lo, flag * hi) for flag, (lo, hi) in zip(on, ranges)]
        a = min(a_hi, demand - b_lo)
        if a >= max(a_lo, demand - b_hi):
            yield a, demand - a


def costs(plan):
    variable = [sum(hour[i] for hour in plan) * prices[i] for i in range(2)]
    startup = [0, 0]
    previous = (0, 0)
    for hour in plan:
        for i in range(2):
            if previous[i] == 0 and hour[i] > 0:
                startup[i] += starts[i]
        previous = hour
    return variable + startup


def schedules(first):
    return sorted((sum(costs(plan)), plan)
                  for plan in product(dispatch(first), dispatch(90)))


total, plan = schedules(30)[0]
assert plan == ((0, 30), (80, 10)) and total == 3220
proposal = ((30, 0), (80, 10))
assert proposal[0][0] < ranges[0][0] and sum(costs(proposal)) == 2770
assert [bill for bill, _ in schedules(40)] == [2970, 3570]

bars = list(zip(["A 변동비", "B 변동비", "A 기동비", "B 기동비"], costs(plan)))
energy = sum(map(sum, plan))
rows = [(f"{t}구간 {name}", power / energy, price / max(prices))
        for t, hour in enumerate(plan, start=1)
        for name, power, price in zip("AB", hour, prices)]
fix = 2
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(target, 5 / 7)
assert isclose(target * energy * max(prices), sum(costs(plan)[:2]))

if __name__ == "__main__":
    print(bars, "total =", total, "alternative =", schedules(40))
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
