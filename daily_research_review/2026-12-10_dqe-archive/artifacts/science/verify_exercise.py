#!/usr/bin/env python3
"""Recalculate the 10 December 2026 routing exercise with Python's standard library.

Run python3 verify_exercise.py to regenerate calculations.json.
Costs are in units of KRW 10,000. The clock and the success model are synthetic.
"""
import json
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

STOPS = "ABCD"
COST = {"AB": 11, "CD": 9, "AC": 8, "BD": 11, "AD": 12, "BC": 10}
INITIAL = ("AB", "CD")
INDEX = ("AC", "BD", "AD", "BC")
PAIRS = {
    (r, s): COST[r] + COST[s]
    for r, s in combinations(COST, 2)
    if sorted(r + s) == list(STOPS)
}


def dual_check(columns, prices):
    """Match a feasible integer cost to an LP lower bound on the same columns."""
    pi = dict(zip(STOPS, prices))
    reduced = {r: c - pi[r[0]] - pi[r[1]] for r, c in COST.items()}
    assert all(reduced[r] >= 0 for r in columns)
    feasible = {pair: c for pair, c in PAIRS.items() if set(pair) <= set(columns)}
    best = min(feasible, key=feasible.get)
    # Every exact cover x satisfies c.x = sum(pi) + sum(reduced[r] * x[r]).
    # Nonnegative x makes sum(pi) a lower bound even for fractional x.
    lower = sum(prices)
    assert feasible[best] == lower
    for (r, s), cost in PAIRS.items():
        assert reduced[r] + reduced[s] == cost - lower
    return {
        "registered_routes": columns,
        "prices_ABCD": prices,
        "reduced_costs": reduced,
        "negative_unregistered": [r for r in INDEX if r not in columns and reduced[r] < 0],
        "AC_plus_BD_reduced_cost": reduced["AC"] + reduced["BD"],
        "dual_lower_bound_on_registered_LP": lower,
        "optimal_integer_dispatch": best,
        "optimal_integer_cost": feasible[best],
    }


def one_iteration(initial_case):
    """One phase marking and reflection, evaluated as exact real amplitudes."""
    assert initial_case["registered_routes"] == INITIAL
    marked = initial_case["negative_unregistered"]
    amplitudes = [F(-1 if r in marked else 1, 2) for r in INDEX]
    mean = sum(amplitudes) / len(INDEX)
    final = [2 * mean - a for a in amplitudes]
    probabilities = [a * a for a in final]
    assert sum(probabilities) == 1
    success = sum(p for r, p in zip(INDEX, probabilities) if r in marked)
    # Boyer et al., Eq. (3) at j=1. Use the triple-angle identity.
    proportion = F(len(marked), len(INDEX))
    assert success == proportion * (3 - 4 * proportion) ** 2
    return {
        "marked": marked,
        "after_phase_flip": amplitudes,
        "mean_after_phase_flip": mean,
        "after_diffusion": final,
        "probability_by_route": dict(zip(INDEX, probabilities)),
        "ideal_success": success,
    }


def time_budget():
    """Independent, fresh trials with exactly one marked route in round one."""
    success, target = F(4, 5), F(99, 100)
    common, scan = F("0.20"), F("0.12")
    setup, trial, deadline = F("0.50"), F("0.10"), F(1)
    attempts = []
    miss = F(1)
    while 1 - miss < target:
        miss *= 1 - success
        worst_time = common + setup + (len(attempts) + 1) * trial
        attempts.append({
            "trials": len(attempts) + 1,
            "all_miss_probability": miss,
            "at_least_one_verified_hit": 1 - miss,
            "serial_budget_s": worst_time,
        })
    assert len(attempts) == 3 and attempts[-2]["at_least_one_verified_hit"] == F(24, 25)
    assert miss == F(1, 125) and 1 - miss == F(124, 125)
    assert common + scan == F(8, 25) < common + setup
    assert worst_time == deadline
    return {
        "scope": "First pricing round only, with one mark. No second round, fallback or final optimization time is supplied.",
        "verified_hit_per_independent_trial": success,
        "required_probability": target,
        "common_input_and_verification_s": common,
        "exact_scan_increment_s": scan,
        "exact_full_scan_including_common_s": common + scan,
        "one_time_quantum_setup_s": setup,
        "per_trial_s": trial,
        "attempt_budgets": attempts,
        "minimum_trials": len(attempts),
        "deadline_s": deadline,
        "remaining_time_at_minimum_trial_budget_s": deadline - worst_time,
    }


def verify():
    assert PAIRS == {("AB", "CD"): 20, ("AC", "BD"): 19, ("AD", "BC"): 22}
    first = dual_check(INITIAL, (6, 5, 4, 5))
    updated = (5, 6, 3, 6)
    ac_only = dual_check(INITIAL + ("AC",), updated)
    final = (5, 5, 3, 6)
    both = dual_check(INITIAL + ("AC", "BD"), final)
    full = dual_check(tuple(COST), final)
    assert [first["reduced_costs"][r] for r in INDEX] == [-2, 1, 1, 1]
    assert [ac_only["reduced_costs"][r] for r in INDEX] == [0, -1, 1, 1]
    assert full["reduced_costs"] == {"AB": 1, "CD": 0, "AC": 0, "BD": 0, "AD": 1, "BC": 2}
    assert first["optimal_integer_cost"] == ac_only["optimal_integer_cost"] == 20
    assert both["optimal_integer_cost"] == full["optimal_integer_cost"] == 19
    saving = first["optimal_integer_cost"] - full["optimal_integer_cost"]
    relative = F(saving, first["optimal_integer_cost"])
    assert saving == 1 and relative == F(1, 20)

    # Editorial examples: change only the optimal dual of the original two columns.
    alternatives = {
        "BD_first": dual_check(INITIAL, updated),
        "two_marks": dual_check(INITIAL, (5, 6, F(7, 2), F(11, 2))),
    }
    initial_cases = {"given_AC_first": first, **alternatives}
    assert all(case["AC_plus_BD_reduced_cost"] == -1 for case in initial_cases.values())
    assert [alternatives["two_marks"]["reduced_costs"][r] for r in INDEX] == [
        F(-1, 2), F(-1, 2), F(3, 2), F(1, 2)
    ]
    ideal = {name: one_iteration(case) for name, case in initial_cases.items()}
    assert ideal["given_AC_first"]["after_diffusion"] == [1, 0, 0, 0]
    assert ideal["BD_first"]["after_diffusion"] == [0, 1, 0, 0]
    assert ideal["two_marks"]["marked"] == ["AC", "BD"]
    assert ideal["two_marks"]["ideal_success"] == F(1, 2)
    return {
        "issue_date": "2026-12-10",
        "editorial_evidence_date": "2026-12-15",
        "scope": "Synthetic costs, exact arithmetic and analytic probabilities. No solver, circuit, hardware or measured runtime.",
        "cost_unit_KRW": 10000,
        "route_costs": COST,
        "complete_dispatches": {"+".join(pair): cost for pair, cost in PAIRS.items()},
        "certificates": {"initial": first, "AC_added": ac_only, "AC_BD_added": both, "all_routes": full},
        "saving": saving,
        "fraction_saved": relative,
        "editorial_alternatives_at_initial_columns": alternatives,
        "first_round_route_order": INDEX,
        "index_qubits_excluding_workspace": 2,
        "initial_amplitudes": [F(1, 2)] * len(INDEX),
        "one_ideal_iteration": ideal,
        "stipulated_independent_trials": time_budget(),
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization so that all assertions are checked.")
    result = verify()
    data = json.dumps(result, indent=2, default=float) + "\n"
    Path(__file__).with_name("calculations.json").write_text(data, encoding="utf-8")
    print("Verified dispatches, dual bounds, three optimal starting price vectors, probabilities and first-round times.")
