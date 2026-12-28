"""반응물과 전이상태를 함께 보정하다. 에너지 단위는 kJ/mol이다."""
from math import floor, isclose, sqrt

base_a, base_b = 60, 62
ar, at, br, bt = -2, -6, -3, -11
a, b = base_a + at - ar, base_b + bt - br
bars = [("A 기준", base_a), ("B 기준", base_b), ("A 보정", a), ("B 보정", b)]
assert (a, b) == (56, 54)

terms = [("A 반응물", -ar), ("A 전이상태", at), ("B 반응물", br), ("B 전이상태", -bt)]
rows = [(name, 0.25, (u + 12) / 24) for name, u in terms]
fix = 1
probability = sum(p * z for _, p, z in rows)
assert isclose(probability, 13 / 24)
assert isclose(base_a - base_b + 4 * (24 * probability - 12), a - b)

def lower(n, bias=1.5):
    return a - b - bias - 2 * sqrt(4000 / n)

need = floor(4000 * (2 / (a - b - 1.5)) ** 2) + 1
available = (120 - 25) * 1000 // 4
assert need == 64001 and lower(need - 1) == 0 < lower(need)
assert available == 23750 and lower(available) < 0 < (a - b - 1.5)
assert lower(available, 1.18) < 0 < lower(available, 1.17)

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
