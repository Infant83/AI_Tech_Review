"""Independent arithmetic and exact-model checks for Classiq QAE L026.

Python 3.9+ standard library only. The vectors have at most 16 elements.
Taylor summation is compared with a spectral expression in the one-hot sector.
"""
import cmath
import json
import math

TOLERANCE = 1e-12
EDGES = ((0, 1), (1, 2), (0, 2))


def basis(size, index):
    return [complex(i == index) for i in range(size)]


def weight(index):
    return bin(index).count("1")


def wire(n, q):
    return 1 << (n - 1 - q)


def w_state(n):
    return [complex(1 / math.sqrt(n) if weight(i) == 1 else 0) for i in range(1 << n)]


def probs(state):
    return [abs(a) ** 2 for a in state]


def weight_probability(state, wanted):
    return math.fsum(p for i, p in enumerate(probs(state)) if weight(i) == wanted)


def xy_pair(state, n, edge, beta):
    left, right = (wire(n, q) for q in edge)
    swap_mask = left | right
    c, s = math.cos(beta), -1j * math.sin(beta)
    return [
        c * amp + s * state[i ^ swap_mask] if bool(i & left) != bool(i & right) else amp
        for i, amp in enumerate(state)
    ]


def xy_generator(state, n, edges):
    result = [0j] * len(state)
    for u, v in edges:
        left, right = wire(n, u), wire(n, v)
        for i, amplitude in enumerate(state):
            if bool(i & left) != bool(i & right):
                result[i ^ left ^ right] += amplitude
    return result


def star_generator(state):
    result = [0j] * len(state)
    for i in (1, 2, 4):
        result[i] = state[0]
        result[0] += state[i]
    return result


def exp_action(state, generator, beta):
    total = list(state)
    term = list(state)
    for order in range(1, 55):
        term = [(-1j * beta / order) * a for a in generator(term)]
        total = [a + b for a, b in zip(total, term)]
    return total


def rotate_pair_pauli(state, pauli, beta):
    # On two qubits, YY reverses both bits with a minus sign on equal bits.
    c, s = math.cos(beta / 2), -1j * math.sin(beta / 2)
    return [c * a + s * state[i ^ 3] * (-1 if pauli == "YY" and i in (0, 3) else 1)
            for i, a in enumerate(state)]


def multiply_x_mixer(state, n, beta):
    c, s = math.cos(beta), -1j * math.sin(beta)
    for q in range(n):
        flip = wire(n, q)
        state = [c * a + s * state[i ^ flip] for i, a in enumerate(state)]
    return state


def cost_phase(state, costs, gamma):
    return [a * cmath.exp(-1j * gamma * cost) for a, cost in zip(state, costs)]


def pair_product(state, n, edges, beta, repetitions=1):
    for _ in range(repetitions):
        for edge in edges:
            state = xy_pair(state, n, edge, beta / repetitions)
    return state


def vector_error(left, right):
    return max(abs(a - b) for a, b in zip(left, right))


def recompute():
    checks = []

    def check(name, actual, expected, tolerance=TOLERANCE):
        error = abs(actual - expected)
        checks.append({"name": name, "error": error, "tolerance": tolerance,
                       "passed": error <= tolerance})

    for edge in EDGES:
        for i in range(8):
            state = basis(8, i)
            evolved = xy_pair(state, 3, edge, 0.7)
            generated = exp_action(state, lambda a: xy_generator(a, 3, (edge,)), 0.7)
            check(f"pair {edge}, basis {i}: exponential", vector_error(evolved, generated), 0)
            check(f"pair {edge}, basis {i}: weight", weight_probability(evolved, weight(i)), 1)
    for i in range(4):
        state = basis(4, i)
        xx = rotate_pair_pauli(state, "XX", 0.7)
        yyxx = rotate_pair_pauli(xx, "YY", 0.7)
        check(f"two Pauli rotations, basis {i}", vector_error(yyxx, xy_pair(state, 2, (0, 1), 0.7)), 0)
    intermediate = rotate_pair_pauli(basis(4, 0), "XX", 0.7)
    check("intermediate XX leakage from weight zero", abs(intermediate[3]) ** 2, math.sin(0.35) ** 2)

    prepared = xy_pair(basis(8, 4), 3, (0, 1), math.acos(1 / math.sqrt(3)))
    prepared = xy_pair(prepared, 3, (1, 2), math.pi / 4)
    corrected = list(prepared)
    corrected[2] *= 1j
    corrected[1] *= -1
    initial = w_state(3)
    check("two-pair preparation with relative phases", vector_error(corrected, initial), 0)
    check("phase-blind preparation probabilities", vector_error(probs(prepared), probs(initial)), 0)

    gamma, beta = 2 * math.pi / 3, 4 * math.pi / 9
    costs = [((i >> 1) & 1) + (i & 1) for i in range(8)]
    phased = cost_phase(initial, costs, gamma)
    exact = exp_action(phased, lambda a: xy_generator(a, 3, EDGES), beta)
    uniform_coeff = sum(phased[i] for i in (4, 2, 1)) / 3
    projected = [cmath.exp(1j * beta) * (a + (cmath.exp(-3j * beta) - 1) * uniform_coeff)
                 if weight(i) == 1 else 0j for i, a in enumerate(phased)]
    check("dense exponential and spectral expression", vector_error(exact, projected), 0)
    check("exact optimum phase", exact[4], cmath.exp(1j * 11 * math.pi / 18))
    check("exact feasible probability", weight_probability(exact, 1), 1)
    check("exact objective expectation", math.fsum(p*c for p,c in zip(probs(exact), costs)), 0)
    product = pair_product(phased, 3, EDGES, beta)
    product_opt = abs(product[4]) ** 2
    check("ordered product remains feasible", weight_probability(product, 1), 1)
    check("ordered product differs from exact sum at published angles", float(product_opt < 0.6), 1)

    columns = [basis(8, i) for i in (4, 2, 1)]
    exact_cols = [exp_action(col, lambda a: xy_generator(a, 3, EDGES), 0.7) for col in columns]
    errors = []
    for r in (1, 2, 4, 8, 16):
        approximate = [pair_product(col, 3, EDGES, 0.7, r) for col in columns]
        errors.append(math.sqrt(math.fsum(abs(a - b) ** 2 for A, B in zip(exact_cols, approximate)
                                         for a, b in zip(A, B))))
    check("sampled Trotter refinement decreases the sector Frobenius error",
          float(all(a > b for a, b in zip(errors, errors[1:]))), 1)
    check("ordered product and exact sum differ at coarse splitting", float(errors[0] > 0.01), 1)

    x_state = multiply_x_mixer(initial, 3, math.pi / 4)
    sectors = [weight_probability(x_state, k) for k in range(4)]
    for k, expected in enumerate((3/8, 1/8, 1/8, 3/8)):
        check(f"X mixer weight {k}", sectors[k], expected)
    check("X mixer penalty expectation", math.fsum(p*(k-1)**2 for k,p in enumerate(sectors)), 2)
    check("mean attempts for 100 feasible independent samples", 100 / sectors[1], 800)
    check("uniform feasible 95 percent attempt count", math.ceil(math.log(0.05) / math.log(2/3)), 8)
    check("zero penalty phase on positive W", vector_error(cost_phase(initial, [(weight(i)-1)**2 for i in range(8)], 2), initial), 0)

    disconnected = pair_product(w_state(4), 4, ((0, 1), (2, 3)), 0.43, 3)
    check("disconnected W4 holds right component mass",
          abs(disconnected[1]) ** 2 + abs(disconnected[2]) ** 2, 1/2)
    left = pair_product(basis(16, 8), 4, ((0, 1), (2, 3)), 0.43, 3)
    check("disconnected left basis cannot move right", abs(left[1]) + abs(left[2]), 0)
    star = exp_action(initial, star_generator, math.pi / (2 * math.sqrt(3)))
    check("star mixer reaches the allowed vacuum with phase", star[0], -1j)
    check("star mixer stays in the inequality feasible space",
          weight_probability(star, 0) + weight_probability(star, 1), 1)
    return {
        "unit": "L026",
        "execution_scope": "Independent Python standard-library ideal vectors, finite-sector Frobenius errors and analytical acceptance costs",
        "sdk_executed": False,
        "qpu_executed": False,
        "shots_drawn": 0,
        "producer_validation_suite_rerun": False,
        "tolerance": TOLERANCE,
        "checks_passed": sum(c["passed"] for c in checks),
        "checks_total": len(checks),
        "maximum_absolute_residual": max(c["error"] for c in checks),
        "exact_sum_success_probability": abs(exact[4]) ** 2,
        "ordered_product_success_probability": product_opt,
        "ordered_product_feasible_probability": weight_probability(product, 1),
        "x_mixer_weight_probabilities": sectors,
        "expected_raw_trials_for_100_feasible": 100 / sectors[1],
        "trotter_repetitions": [1, 2, 4, 8, 16],
        "one_hot_sector_frobenius_errors": errors,
        "checks": checks,
    }


if __name__ == "__main__":
    result = recompute()
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["checks_passed"] != result["checks_total"]:
        raise SystemExit(1)
