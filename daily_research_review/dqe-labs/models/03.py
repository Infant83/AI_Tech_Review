"""Cubic amplitudes from fresh registers, checked by enumerating XOR outcomes."""
from itertools import product
from math import asin, isclose, sqrt


def norm2(state):
    return sum(abs(a) ** 2 for a in state)


def branch(state, weighted):
    # Accumulate only the amplitudes with all work bits clear.
    copies = 2 if weighted else 3
    inputs = state if weighted else [0.5] * 4
    result = [0] * 4
    total = 0
    for i, initial in enumerate(inputs):
        for work in product(range(4), repeat=copies):
            amp = initial
            for j in work:
                amp *= state[j]
            total += abs(amp) ** 2
            if all((j ^ i) == 0 for j in work):
                result[i] += amp
    assert isclose(total, 1)
    success = norm2(result)
    return success, [a / sqrt(success) for a in result]


x = [a / sqrt(6) for a in (1, 2, -1, 0)]
uniform, phi_u = branch(x, False)
weighted, phi_w = branch(x, True)
assert isclose(uniform, 11 / 144) and isclose(weighted, 11 / 36)
for state in (phi_u, phi_w):
    assert all(isclose(a, b / sqrt(66)) for a, b in zip(state, (1, 8, -1, 0)))

bars = [("균등", 3 / uniform), ("입력 가중", 3 / weighted)]
rows = [(f"{i:02b}", mass / 6, (mass / 6) ** 2)
        for i, mass in enumerate((1, 4, 1, 0))]
fix = 1
target = sum(p * z for _, p, z in rows)
_, prob, flag = rows[fix]
angle = 2 * asin(sqrt(flag))
assert isclose(target, weighted) and isclose(target - prob * flag, 1 / 108)
assert isclose(prob * flag / target, 32 / 33)


def y_test(state):
    # Apply inverse S then H on the low bit. Return P(0) minus P(1).
    difference = 0
    for i in (0, 2):
        a, b = state[i], -1j * state[i + 1]
        difference += (abs(a + b) ** 2 - abs(a - b) ** 2) / 2
    return difference


v = [a / sqrt(3) for a in (1, 1j, -1, 0)]
success, cubed = branch(v, True)
other = [a * abs(a) ** 2 for a in v]
other = [a / sqrt(norm2(other)) for a in other]
assert isclose(success, 1 / 9)
assert all(isclose(abs(a), abs(b)) for a, b in zip(cubed, other))
assert isclose(y_test(cubed), -2 / 3) and isclose(y_test(other), 2 / 3)

if __name__ == "__main__":
    print(bars, "mean U calls per acceptance")
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
