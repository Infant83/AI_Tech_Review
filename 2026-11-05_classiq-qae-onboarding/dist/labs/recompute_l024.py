#!/usr/bin/env python3
"""Independent finite L024 check using integer and Fraction arithmetic.

Usage: python3 recompute_l024.py > l024-independent-classical-checks.json
Each named comparison represents one check. No author code is imported.
"""

from fractions import Fraction
from itertools import combinations, product
import json
import platform

BITS = tuple(product((0, 1), repeat=4))
ASSIGNMENTS = tuple(product((0, 1), repeat=3))
PAIR_INDICES = tuple(combinations(range(4), 2))
PAULI_TERMS = ((), *((i,) for i in range(4)), *PAIR_INDICES)
WORK = (2, 2, 3)
COSTS_LEFT = (2, 3, 4)
COSTS_RIGHT = (5, 2, 3)
CHECKS = []


def serialize(value):
    """Represent rational results losslessly in ordinary JSON."""
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, (tuple, list)):
        return [serialize(item) for item in value]
    if isinstance(value, dict):
        return {key: serialize(item) for key, item in value.items()}
    return value


def check(name, actual, expected):
    row = {"name": name, "passed": actual == expected,
           "actual": serialize(actual), "expected": serialize(expected)}
    if isinstance(actual, (int, Fraction)) and not isinstance(actual, bool):
        if isinstance(expected, (int, Fraction)) and not isinstance(expected, bool):
            row["exact_identity_residual"] = str(abs(actual - expected))
    CHECKS.append(row)


def load_and_cost(assignment):
    return (sum(work * bit for work, bit in zip(WORK, assignment)),
            sum(left if bit else right for left, right, bit in zip(COSTS_LEFT, COSTS_RIGHT, assignment)))


def feasible(assignment):
    left, _ = load_and_cost(assignment)
    return left <= 4 and sum(WORK) - left <= 4


def label(bits):
    return "".join(map(str, bits))


def f_penalty(bits, penalty_weight):
    left, cost = load_and_cost(bits[:3])
    return cost + penalty_weight * (left - 3 - bits[3]) ** 2


def qubo_coefficients(function):
    """Identify offset, individual terms and interactions from restricted values."""
    zero = function((0, 0, 0, 0))
    single = [function(tuple(int(j == i) for j in range(4))) - zero for i in range(4)]
    pair = [function(tuple(int(k in (i, j)) for k in range(4))) - zero - single[i] - single[j]
            for i, j in PAIR_INDICES]
    return (zero, *single, *pair)


def qubo_energy(coefficients, bits):
    offset, *terms = coefficients
    values = (*bits, *(bits[i] * bits[j] for i, j in PAIR_INDICES))
    return offset + sum(a * b for a, b in zip(terms, values))


def matrix_energy(offset, matrix, bits):
    return offset + sum(bits[i] * matrix[i][j] * bits[j]
                        for i in range(len(bits)) for j in range(len(bits)))


def spin_values(bits):
    spin = tuple(1 if bit == 0 else -1 for bit in bits)
    return (1, *spin, *(spin[i] * spin[j] for i, j in PAIR_INDICES))


def minima(score):
    scores = {label(bits): score(bits) for bits in BITS}
    best = min(scores.values())
    return best, [bits for bits, value in scores.items() if value == best]


def gadget(u, v, auxiliary):
    return u * v + auxiliary * (3 - 2 * (u + v))


def main():
    check("original feasible assignments and costs",
          {label(x): load_and_cost(x)[1] for x in ASSIGNMENTS if feasible(x)},
          {"001": 11, "110": 8})
    check("unpenalized cost range",
          (min(load_and_cost(x)[1] for x in ASSIGNMENTS), max(load_and_cost(x)[1] for x in ASSIGNMENTS)),
          (7, 12))
    check("minimum positive square penalty", min((load_and_cost(x)[0] - 3 - s) ** 2
                                                for (*x, s) in BITS if load_and_cost(x)[0] != 3 + s), 1)
    check("only consistent encoded feasible states", [label(x) for x in BITS
          if load_and_cost(x[:3])[0] == 3 + x[3]], ["0010", "1101"])
    check("feasible original decision with an inconsistent auxiliary", (feasible((1, 1, 0)), f_penalty((1, 1, 0, 0), 2)), (True, 10))
    check("QUBO exercise offset and two matrix conventions",
          (matrix_energy(1, ((1, 4), (0, 2)), (1, 1)), matrix_energy(1, ((1, 2), (2, 2)), (1, 1)),
           matrix_energy(1, ((1, 4), (4, 2)), (1, 1))), (8, 8, 12))

    square = qubo_coefficients(lambda bits: (load_and_cost(bits[:3])[0] - 3 - bits[3]) ** 2)
    qubo = qubo_coefficients(lambda bits: f_penalty(bits, 2))
    check("squared slack constraint coefficients", square, (9, -8, -8, -9, 7, 8, 12, -4, 12, -4, -6))
    check("penalized QUBO coefficients", qubo, (28, -19, -15, -17, 14, 16, 24, -8, 24, -8, -12))

    # The centered residual has no constant: q-3-s = -z_a-z_b-(3/2)z_c+z_s/2.
    residual_weights = (Fraction(-1), Fraction(-1), Fraction(-3, 2), Fraction(1, 2))
    mean_cost = Fraction(sum(COSTS_LEFT) + sum(COSTS_RIGHT), 2)
    spin_constant = mean_cost + 2 * sum(weight ** 2 for weight in residual_weights)
    fields = tuple(Fraction(right - left, 2) for left, right in zip(COSTS_LEFT, COSTS_RIGHT)) + (Fraction(0),)
    couplings = tuple(4 * residual_weights[i] * residual_weights[j] for i, j in PAIR_INDICES)
    ising = (spin_constant, *fields, *couplings)
    check("Ising offset", spin_constant, Fraction(37, 2))
    check("Ising local fields", fields, (Fraction(3, 2), Fraction(-1, 2), Fraction(-1, 2), 0))
    check("Ising pair terms", couplings, (4, 6, -2, 6, -2, -3))
    check("gate-term counts from nonzero coefficients", (sum(field != 0 for field in fields), len([j for j in couplings if j != 0])), (3, 6))

    upper = [[0] * 4 for _ in range(4)]
    symmetric = [[0] * 4 for _ in range(4)]
    for index, coefficient in enumerate(qubo[1:5]):
        upper[index][index] = symmetric[index][index] = coefficient
    for (i, j), coefficient in zip(PAIR_INDICES, qubo[5:]):
        upper[i][j] = coefficient
        symmetric[i][j] = symmetric[j][i] = Fraction(coefficient, 2)

    table = (28, 42, 11, 13, 13, 19, 20, 14, 9, 15, 16, 10, 10, 8, 41, 27)
    for bits, expected in zip(BITS, table):
        bit_label = label(bits)
        direct = f_penalty(bits, 2)
        check(f"{bit_label} direct objective versus manuscript", direct, expected)
        check(f"{bit_label} QUBO polynomial versus direct objective", qubo_energy(qubo, bits), direct)
        check(f"{bit_label} upper matrix versus symmetric matrix and direct objective",
              (matrix_energy(qubo[0], upper, bits), matrix_energy(qubo[0], symmetric, bits)), (direct, direct))
        spin = spin_values(bits)
        check(f"{bit_label} Ising versus direct objective", sum(c * x for c, x in zip(ising, spin)), direct)
        opposite = (spin_constant, *(-h for h in fields), *couplings)
        opposite_spin = (1, *(-z for z in spin[1:5]), *spin[5:])
        check(f"{bit_label} opposite spin convention", sum(c * x for c, x in zip(opposite, opposite_spin)), direct)
    levels = sorted(set(table))
    check("ground energy, maximum, span and first distinct gap", (levels[0], levels[-1], levels[-1] - levels[0], levels[1] - levels[0]), (8, 42, 34, 1))

    for weight, expected in ((Fraction(0), (7, ["1000", "1001"])),
                             (Fraction(1, 2), (Fraction(15, 2), ["1000"])),
                             (Fraction(1), (8, ["1000", "1101"])),
                             (Fraction(3, 2), (8, ["1101"])),
                             (Fraction(2), (8, ["1101"])),
                             (Fraction(6), (8, ["1101"]))):
        check(f"penalty minimizers at lambda {weight}", minima(lambda x: f_penalty(x, weight)), expected)
    competitor_bounds = [Fraction(8 - load_and_cost(x[:3])[1], (load_and_cost(x[:3])[0] - 3 - x[3]) ** 2)
                         for x in BITS if load_and_cost(x[:3])[0] != 3 + x[3]]
    check("exact sufficient strict threshold against all P-positive states", max(competitor_bounds), 1)

    def cost_and_emissions(x):
        a, b, c = x
        return load_and_cost(x)[1] + (7 + 3 * a + b - 4 * c)

    valid_objectives = {label(x): cost_and_emissions(x) for x in ASSIGNMENTS if feasible(x)}
    strict_bad_square = {label(x): cost_and_emissions(x) + 6 * (load_and_cost(x)[0] - 4) ** 2 for x in ASSIGNMENTS}
    check("correct weighted objectives on original feasible set", valid_objectives, {"001": 14, "110": 19})
    check("incorrect equality penalty changes the weighted minimizer", (strict_bad_square["001"], strict_bad_square["110"], min(strict_bad_square, key=strict_bad_square.get)), (20, 19, "110"))
    check("nine, one, one, one, one, nine minimum slack penalties outside original domain",
          [min((load_and_cost(x)[0] - 3 - s) ** 2 for s in (0, 1)) for x in ASSIGNMENTS if not feasible(x)],
          [9, 1, 1, 1, 1, 9])

    for u, v, aux in product((0, 1), repeat=3):
        expected = 0 if aux == u * v else 3 if u + v == 0 else 1
        check(f"product consistency table {u}{v}{aux}", gadget(u, v, aux), expected)
    for d in (-3, 0, 2):
        for bound in (abs(d), abs(d) + 1):
            value_matches = all(min(d * aux * w + bound * gadget(u, v, aux) for aux in (0, 1)) == d * u * v * w
                                for u, v, w in ASSIGNMENTS)
            check(f"projected gadget value d={d} M={bound}", value_matches, True)
        all_aux_consistent = all(d * u * v * w < d * (1 - u * v) * w + (abs(d) + 1) * gadget(u, v, 1 - u * v)
                                 for u, v, w in ASSIGNMENTS)
        check(f"strict auxiliary consistency d={d}", all_aux_consistent, True)
    check("weak bound at fixed 111 allows wrong auxiliary to tie", [1 * aux + gadget(1, 1, aux) for aux in (0, 1)], [1, 1])
    check("too small bound reduces fixed 111 projected value", min(aux + Fraction(1, 2) * gadget(1, 1, aux) for aux in (0, 1)), Fraction(1, 2))

    # Angles are expressed in turns, so no floating-point complex matrices
    # are needed. With gamma = 2*pi/CU, e^(-i*gamma*F) = +1 for all
    # integer energies. Dropping C = 37/2 then gives -1 on the active branch.
    full_turns = [(-f_penalty(bits, 2)) % 1 for bits in BITS]
    dropped_turns = [(spin_constant - f_penalty(bits, 2)) % 1 for bits in BITS]
    check("full cost layer at one turn per CU", full_turns, [0] * 16)
    check("constant removed changes active branch by a half-turn", dropped_turns, [Fraction(1, 2)] * 16)
    check("control |+> input, X-basis plus probability with branches (+1,+1) and (+1,-1)",
          (Fraction((1 + 1) ** 2, 4), Fraction((1 - 1) ** 2, 4)), (1, 0))
    check("sample RZ/RZZ angles factor two", (2 * fields[0], 2 * couplings[0]), (3, 8))
    check("uniform input retains its exact measurement probability through diagonal ±1 phases", [Fraction(1, 16) * (-1) ** 2] * 16, [Fraction(1, 16)] * 16)

    normalized_coefficients = tuple(Fraction(value, 12000) for value in qubo_coefficients(lambda x: f_penalty(x, 1000)))
    rounded_coefficients = tuple(Fraction(round(value * 1000), 1000) for value in normalized_coefficients)
    check("exact positive scaling preserves unique minimum", minima(lambda x: qubo_energy(normalized_coefficients, x)), (Fraction(1, 1500), ["1101"]))
    rounded_ground = minima(lambda x: qubo_energy(rounded_coefficients, x))
    check("coefficient rounding loses original preference", rounded_ground, (Fraction(1, 1000), ["0010", "1101"]))
    coefficient_l1 = sum(abs(old - new) for old, new in zip(normalized_coefficients, rounded_coefficients))
    errors = [abs(qubo_energy(normalized_coefficients, x) - qubo_energy(rounded_coefficients, x)) for x in BITS]
    check("coefficient L1 perturbation bound", coefficient_l1, Fraction(1, 480))
    check("maximum actual perturbation", max(errors), Fraction(1, 3000))
    check("uniform absolute-energy bound holds on each state", all(error <= coefficient_l1 for error in errors), True)
    normalized_levels = sorted({qubo_energy(normalized_coefficients, x) for x in BITS})
    rounded_levels = sorted({qubo_energy(rounded_coefficients, x) for x in BITS})
    check("exact normalized gap", normalized_levels[1] - normalized_levels[0], Fraction(1, 4000))
    check("rounded next distinct gap is different from ground-state tie", rounded_levels[1] - rounded_levels[0], Fraction(83, 1000))
    check("normalized gap is below twice the conservative bound", normalized_levels[1] - normalized_levels[0] > 2 * coefficient_l1, False)

    report = {
        "lesson": "L024",
        "check_groups": len(CHECKS),
        "passed": sum(row["passed"] for row in CHECKS),
        "failed": sum(not row["passed"] for row in CHECKS),
        "exact_rational_checks": True,
        "maximum_identity_residual": str(max(Fraction(row.get("exact_identity_residual", "0")) for row in CHECKS)),
        "tolerance": None,
        "arithmetic": "exact integers and fractions.Fraction",
        "runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
        "scope": {"original_assignments": len(ASSIGNMENTS), "encoded_cost_labels": len(BITS),
                  "largest_QUBO_coefficient_matrix_dimension": len(upper),
                  "cost_Hamiltonian_dense_matrix_built": False,
                  "unitary_or_statevector_built": False, "phase_method": "exact turns modulo 1 and analytic control amplitudes",
                  "source_author_suite_rerun": False, "SDK_or_solver_executed": False,
                  "provider_backend_QPU_or_physical_experiment": False, "random_draws": 0, "physical_or_synthetic_shots": 0},
        "checks": CHECKS,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(report["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
