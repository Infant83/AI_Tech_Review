"""Two-asset allocation. Variance is in squared percentage points."""
from fractions import Fraction
from math import asin, isclose, sqrt


def solve(shift):
    # Solve the shifted system exactly. Off-diagonal entries are one.
    a, b = 4 + shift, 2 + shift
    det = a * b - 1
    x, y = Fraction(b - 1, det), Fraction(a - 1, det)
    assert a * x + y == x + b * y == 1
    return x, y


def normalize(values):
    return tuple(value / sum(values) for value in values)


def variance(pair):
    a, b = pair
    return 4 * a * a + 2 * a * b + 2 * b * b


x, y = solve(0)
optimal = normalize((x, y))
measured = normalize((x * x, y * y))
equal = normalize((Fraction(1), Fraction(1)))
shifted = normalize(solve(1))
assert optimal == (Fraction(1, 4), Fraction(3, 4))
assert measured == (Fraction(1, 10), Fraction(9, 10))
assert variance(optimal) == Fraction(7, 4) and variance(equal) == 2
assert variance(measured) == Fraction(46, 25)
assert variance(shifted) - variance(optimal) == Fraction(1, 36)

bars = [(name, float(variance(pair)))
        for name, pair in [("균등", equal), ("측정 빈도", measured), ("최소분산", optimal)]]
# Scale both acceptance probabilities so the larger one equals one.
factors = [w / p for w, p in zip(optimal, measured)]
accept = [v / max(factors) for v in factors]
joint = [p * z for p, z in zip(measured, accept)]
assert normalize(joint) == optimal and sum(joint) == Fraction(2, 5)
rows = [(name, float(p), float(z))
        for name, p, z in zip(("첫째", "둘째"), measured, accept)]
fix = 1
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(angle, 1.2309594173407745) and isclose(target, 0.4)

if __name__ == "__main__":
    print(bars, "shifted variance =", variance(shifted))
    print(rows, f"P(flag=1) = {target:.6f}, angle = {angle:.9f} rad")
