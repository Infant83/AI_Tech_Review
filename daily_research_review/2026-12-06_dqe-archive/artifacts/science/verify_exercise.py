#!/usr/bin/env python3
"""Exact small classical audit of the December 6 settlement exercise.

Enumerates 16 payment subsets and 1,024 payment/balance-bit strings per
ledger. This is not QAOA, a circuit simulator, a banking ledger or a QPU run.
"""

from fractions import Fraction as F
from itertools import product, permutations
import json
from pathlib import Path


PAYMENTS = ((0, 1, 6), (1, 2, 5), (2, 0, 5), (0, 2, 3))
WEIGHTS = (6, 5, 5, 3)
NAMES = ["x1", "x2", "x3", "x4", "uA", "vA", "uB", "vB", "uC", "vC"]
BITS4 = list(product((0, 1), repeat=4))


def value(x):
    return {"exact": str(x), "decimal": float(x)}


def ending(start, selection):
    balances = list(start)
    for flag, (sender, receiver, amount) in zip(selection, PAYMENTS):
        if flag:
            balances[sender] -= amount
            balances[receiver] += amount
    assert sum(balances) == sum(start)
    return tuple(balances)


def sequential_orders(start, selection):
    chosen = [i for i, bit in enumerate(selection) if bit]
    feasible = []
    for order in permutations(chosen):
        balances = list(start)
        for i in order:
            sender, receiver, amount = PAYMENTS[i]
            if balances[sender] < amount:
                break
            balances[sender] -= amount
            balances[receiver] += amount
        else:
            feasible.append([i + 1 for i in order])
    return feasible


def expand_qubo(start, penalty):
    # residuals b(A)-s(A), b(B)-s(B), b(C)-s(C), with s=u+2v.
    coeff = [
        [-6, 0, 5, -3, -1, -2, 0, 0, 0, 0],
        [6, -5, 0, 0, 0, 0, -1, -2, 0, 0],
        [0, 5, -5, 3, 0, 0, 0, 0, -1, -2],
    ]
    constant = penalty * sum(c * c for c in start)
    linear = [penalty * sum(a[i] ** 2 + 2 * c * a[i]
                             for c, a in zip(start, coeff))
              - (WEIGHTS[i] if i < 4 else 0) for i in range(10)]
    quadratic = {(i, j): 2 * penalty * sum(a[i] * a[j] for a in coeff)
                 for i in range(10) for j in range(i + 1, 10)}
    quadratic = {key: val for key, val in quadratic.items() if val}
    return constant, linear, quadratic


def audit_ledger(start):
    rows = []
    for selection in BITS4:
        b = ending(start, selection)
        gross = sum(w * x for w, x in zip(WEIGHTS, selection))
        feasible = all(v >= 0 for v in b)
        orders = sequential_orders(start, selection)
        if feasible:
            assert all(v <= sum(start) for v in b)
        rows.append({"selection": "".join(map(str, selection)),
                     "gross_value_units": gross, "ending_balances_units": list(b),
                     "simultaneous_feasible": feasible,
                     "sequentially_feasible_order_count": len(orders)})
    feasible_rows = [row for row in rows if row["simultaneous_feasible"]]
    optimum = max(row["gross_value_units"] for row in feasible_rows)
    optimal = [row["selection"] for row in feasible_rows if row["gross_value_units"] == optimum]
    P = 20
    constant, linear, quadratic = expand_qubo(start, P)
    best = None
    optimal_bits = []
    residual_zero_count = 0
    for z in product((0, 1), repeat=10):
        selection, slack_bits = z[:4], z[4:]
        b = ending(start, selection)
        s = tuple(slack_bits[2 * i] + 2 * slack_bits[2 * i + 1] for i in range(3))
        residual_sq = sum((a - c) ** 2 for a, c in zip(b, s))
        gross = sum(w * x for w, x in zip(WEIGHTS, selection))
        E = -gross + P * residual_sq
        expanded = constant + sum(a * bit for a, bit in zip(linear, z))
        expanded += sum(a * z[i] * z[j] for (i, j), a in quadratic.items())
        assert E == expanded
        if residual_sq:
            assert E >= P - 19 > 0
        else:
            residual_zero_count += 1
            assert all(a >= 0 for a in b)
        if best is None or E < best:
            best, optimal_bits = E, ["".join(map(str, z))]
        elif E == best:
            optimal_bits.append("".join(map(str, z)))
    assert best == -optimum
    assert {s[:4] for s in optimal_bits} == set(optimal)
    return {"starting_balances_units": list(start), "total_available_units": sum(start),
            "subsets_checked": 16, "qubo_strings_checked": 1024,
            "subsets": rows, "feasible_selections": [r["selection"] for r in feasible_rows],
            "maximum_gross_value_units": optimum, "optimal_selections": optimal,
            "qubo_penalty": P, "qubo_minimum_energy": best,
            "optimal_qubo_strings": optimal_bits,
            "residual_zero_strings": residual_zero_count,
            "expanded_qubo": {"variable_order": NAMES, "constant": constant,
                              "linear": dict(zip(NAMES, linear)),
                              "quadratic": [{"variables": [NAMES[i], NAMES[j]], "coefficient": a}
                                            for (i, j), a in quadratic.items()]}}


def main():
    original, reserved = audit_ledger((2, 0, 1)), audit_ledger((0, 0, 1))
    assert original["feasible_selections"] == ["0000", "1110"]
    assert original["maximum_gross_value_units"] == 16
    assert ending((2, 0, 1), (1, 1, 1, 0)) == (1, 1, 1)
    assert all(not sequential_orders((2, 0, 1), x) for x in BITS4 if any(x))
    assert reserved["feasible_selections"] == ["0000"]
    assert reserved["maximum_gross_value_units"] == 0
    assert ending((0, 0, 1), (1, 1, 1, 0)) == (-1, 1, 1)
    assert ending((1, 0, 1), (1, 1, 1, 0)) == (0, 1, 1)
    common = F(4, 5) + F(1, 5)
    classical_total = common + F(3, 10)
    quantum_fixed = common + F(1) + F(1, 2)
    shots = 20 * 100 + 500
    quantum_total = quantum_fixed + F(shots, 1000)
    rate = F(shots, 1) / (F(4) - quantum_fixed)
    integer_rate = -(-rate.numerator // rate.denominator)
    assert classical_total == F(13, 10) and quantum_total == 5
    assert rate == F(5000, 3) and integer_rate == 1667
    assert quantum_fixed + F(shots, 1667) <= 4
    assert quantum_fixed + F(shots, 1666) > 4
    feasible = original["feasible_selections"]
    hamming = sum(a != b for a, b in zip(feasible[0], feasible[1]))
    assert hamming == 3
    result = {
        "scope": "Exact classical enumeration and expanded-polynomial checking. No banking transaction, quantum circuit, QAOA simulator, SDK or QPU was executed.",
        "issue_date": "2026-12-06", "review_date": "2026-12-07",
        "currency_unit": "One unit = KRW100000000 (one hundred million won). Gross settlement is not new money, net settlement or a quantified liquidity saving.",
        "ledgers": [original, reserved],
        "optimal_bundle_minimum_starting_A_units": 1,
        "penalty_sufficient_condition": "P>19 makes any integer residual violation have E>=P−19>0, while the feasible empty bundle has E=0. P=20 is sufficient, not a necessary or tight penalty bound.",
        "balance_encoding_scope": "Two bits per bank represent0..3 because the original feasible total ending balance is3. After reservation the total is1, still represented. A different total or monetary granularity requires revisiting bit widths.",
        "logical_resource_count": {"payment_bits": 4, "balance_bits": 6, "total_binary_variables": 10, "direct_data_qubits": 10, "complete_physical_resource_estimate": False},
        "synthetic_serial_time": {"classical_seconds": value(classical_total), "QAOA_shots": shots, "QAOA_fixed_seconds": value(quantum_fixed), "QAOA_total_seconds": value(quantum_total), "deadline_seconds": 4, "minimum_effective_shots_per_second": value(rate), "minimum_integer_shots_per_second": integer_rate, "scope": "Fixed supplied shot count and serial stages; faster shots alone do not ensure a feasible optimum is sampled."},
        "feasible_mixer_connection": {"payment_Hamming_distance_between_the_two_feasible_selections": hamming, "single_payment_flip_feasible_graph_has_two_isolated_vertices": True, "scope": "A hard feasibility-preserving mixer must connect suitable states; standard penalty-QUBO X mixing can traverse infeasible bitstrings. No mixer circuit was synthesized."},
        "future_evaluation": {"95_of_100": "An empirical success fraction, not a95% confidence statement or future guarantee.", "zero_optimum": "Report feasible value0 separately; an achieved/optimum ratio is undefined.", "certified_upper_bound": "For maximization, feasible value at least99% of a certified upper bound is a sufficient certificate relative to the optimum, but a loose bound can make the target unattainable."},
    }
    Path(__file__).with_name("calculations.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("Sixteen subsets and 1,024 QUBO strings per ledger, polynomial identity, reserve change and serial-time checks passed.")


if __name__ == "__main__":
    main()
