"""Time to a valid schedule. Draws are independent within a request type."""
from math import asin, ceil, isclose, log, sqrt

fixed_ms, per_draw_ms, deadline_ms = 8000, 50, 10000
budget = (deadline_ms - fixed_ms) // per_draw_ms
assert budget == 40
cases = [("보통", 0.9, 0.10), ("어려움", 0.1, 0.02)]
goal = 0.95


def chance(r, n):
    return 1 - (1 - r) ** n


bars, rows = [], []
for name, share, r in cases:
    n = ceil(log(1 - goal) / log(1 - r))
    assert chance(r, n - 1) < goal <= chance(r, n)
    bars.append((name, (fixed_ms + n * per_draw_ms) / 1000))
    # A request keeps its type through every draw.
    rows.append((name, share, chance(r, budget)))
assert [s for _, s in bars] == [9.45, 15.45]
fix = 1
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(target, 0.9421271649576137) and target < goal

routine, hard = (z for _, _, z in rows)
cutoff = (routine - goal) / (routine - hard)
test = 0.92 * routine + 0.08 * hard
assert isclose(cutoff, 0.08173014992696896)
assert isclose(test, 0.950745555377804) and test > goal

if __name__ == "__main__":
    print(bars, f"maximum difficult share = {cutoff:.5%}")
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
