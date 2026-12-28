"""Kernel ridge regression on two synthetic molecules. Energies are in eV."""
from math import asin, isclose, sqrt

labels, reference = (0.10, 0.30), 0.17
mean = sum(labels) / len(labels)
d, off = 1 + 0.50, 0.50
u, v = (label - mean for label in labels)
# Invert the regularized training matrix explicitly.
det = d * d - off * off
a = (d * u - off * v) / det
b = (d * v - off * u) / det
assert isclose(a, -0.10) and isclose(b, 0.10)


def predict(s, t):
    return mean + s * a + t * b


s, t = 0.8, 0.2
quantum, classical = predict(s, t), predict(0.6, 0.4)
tolerance = abs(classical - reference)
assert isclose(abs(quantum - reference), 0.030) and isclose(tolerance, 0.010)
limits = sorted((reference + sign * tolerance - mean - t * b) / a
                for sign in (-1, 1))
assert isclose(limits[0], 0.4) and isclose(limits[1], 0.6)
assert isclose(predict(0.5, t), reference)

bars = [("양자 커널", quantum), ("DFT", reference), ("고전 커널", classical)]
# Offset both signed terms before averaging their flag probabilities.
rows = [("분자 1", 0.5, (1 - s) / 2), ("분자 2", 0.5, (1 + t) / 2)]
fix = 1
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(target, 0.35) and isclose(0.4 * target, quantum)
assert isclose(0.4 * rows[0][1] * rows[0][2], 0.02)

if __name__ == "__main__":
    print(bars, "similarity limits =", limits)
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
