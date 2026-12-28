"""공명하는 두 분자에서 한 여기자가 받개에 있을 확률."""
from cmath import exp
from math import isclose, pi, sin

hbar = 658.2  # meV fs
t = pi * hbar / 80
q = 0.40
bars, rows = [], []
for name, coupling in (("A", 20), ("B", 40)):
    for label, time, weight in (("t", t, 1 - q), ("2t", 2 * t, q)):
        theta = coupling * time / hbar
        population = sin(theta) ** 2
        # 에너지가 +J, -J인 두 고유상태의 상대위상으로 검산한다.
        amplitude = (exp(-1j * theta) - exp(1j * theta)) / 2
        assert isclose(abs(amplitude) ** 2, population, abs_tol=1e-14)
        z = round(population, 14)
        rows.append((f"{name} {label}", weight / 2, z))
        bars.append((f"{name} {label}", 100 * z))
fix = 0

def scores(late):
    p0, p1, p2, p3 = [z for _, _, z in rows]
    return (1 - late) * p0 + late * p1, (1 - late) * p2 + late * p3

assert scores(q) == (0.70, 0.60)
assert isclose(*scores(1 / 3))
assert isclose(sum(p * z for _, p, z in rows), 0.65)
a, b = scores(0.38)
assert a > b and a - 0.04 < b + 0.04

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
