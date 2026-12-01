#!/usr/bin/env python3
"""Small scalar checks of the synthetic catalyst/selectivity exercise.

Standard library only; no electronic Hamiltonian, CI, VQE or QPU is run.
Run: python3 verify_exercise.py --output calculations.json
"""

import argparse
from fractions import Fraction as Q
import json
import math
from pathlib import Path


def selectivity(d, thermal=0.030):
    return 1 / (1 + math.exp(-float(d) / thermal))


def build():
    ga, gb = Q(640, 1000), Q(720, 1000)
    ca, cb = Q(10, 1000), Q(30, 1000)
    thermal, bias = Q(30, 1000), Q(18, 1000)
    d0, d = gb - ga, (gb + cb) - (ga + ca)
    assert d0 == Q(8, 100) and d == Q(1, 10)
    # The common reactant free energy cancels algebraically in the barrier gap.
    for gr in (Q(-2), Q(0), Q(1, 3)):
        assert ((gb + cb - gr) - (ga + ca - gr)) == d
    threshold = float(thermal) * math.log(9)
    printed_threshold = thermal * Q(220, 100)  # Exercise ln(9) ≈ 2.20.
    assert printed_threshold == Q(66, 1000)
    assert math.isclose(selectivity(threshold), 0.9, abs_tol=1e-14)
    assert math.isclose(math.exp(threshold / float(thermal)), 9, abs_tol=1e-13)
    shared_time = 120 + 30
    ci_lower = d - bias
    ci_time = shared_time + 10
    quantum_fixed = shared_time + 180
    assert ci_lower == Q(82, 1000) and ci_time == 160 and quantum_fixed == 330
    cases = []
    for n, expected_time, expected_lower in (
            (10_000, 530, 0.0537157287525381),
            (40_000, 1130, 0.06785786437626905)):
        se_each = 0.010 * math.sqrt(10_000 / n)
        se_difference = math.sqrt(se_each**2 + se_each**2)
        lower = float(d - bias) - 2 * se_difference
        total = quantum_fixed + Q(2 * n, 100)
        assert total == expected_time
        assert math.isclose(lower, expected_lower, abs_tol=1e-14)
        cases.append({"shots_per_structure": n, "SE_each_eV": se_each,
                      "SE_difference_eV": se_difference,
                      "two_SE_difference_eV": 2 * se_difference,
                      "barrier_gap_lower_bound_eV": lower,
                      "selectivity_at_gap_lower_bound": selectivity(lower),
                      "total_time_seconds": total,
                      "passes_selectivity_model_threshold": lower >= threshold,
                      "passes_600_second_limit": total <= 600,
                      "remaining_additional_bias_budget_eV": lower - threshold,
                      "remaining_bias_budget_using_printed_threshold_eV": lower - float(printed_threshold)})
        assert (lower >= threshold) == (lower >= float(printed_threshold))
    assert not cases[0]["passes_selectivity_model_threshold"]
    assert cases[0]["passes_600_second_limit"]
    assert cases[1]["passes_selectivity_model_threshold"]
    assert not cases[1]["passes_600_second_limit"]
    assert float(ci_lower) >= threshold and ci_time <= 600
    available_measurement_time = 600 - quantum_fixed
    rate_for_40k = Q(80_000, available_measurement_time)
    assert rate_for_40k == Q(8000, 27)
    assert quantum_fixed + Q(80_000, 296) > 600
    assert quantum_fixed + Q(80_000, 297) <= 600
    # Optional scalar feasibility check over N: the assumed SE law is monotone.
    # SE_each = 1/sqrt(N) eV, so two-SE difference = 2*sqrt(2/N).
    n_min = math.ceil(8 / (float(d - bias) - threshold)**2)
    guard = lambda n: float(d - bias) - 2 * math.sqrt(2 / n)
    assert guard(n_min) >= threshold and guard(n_min - 1) < threshold
    n_max_in_time_at_100 = (600 - quantum_fixed) * 100 // 2
    assert n_max_in_time_at_100 == 13_500 and n_min > n_max_in_time_at_100
    assert math.comb(8, 4) == 70
    return {
        "issue_date": "2026-11-30",
        "execution": "Tiny scalar/Fraction arithmetic only; no CI, VQE, molecular simulation or QPU execution.",
        "uncorrected_gap_eV": d0,
        "corrected_gap_eV": d,
        "common_reactant_cancellation": "(GB−GR)−(GA−GR)=GB−GA for the same reactant reference.",
        "equal_prefactor_rate_ratio": math.exp(float(d / thermal)),
        "central_selectivity": selectivity(d),
        "ninety_percent_gap_eV_using_log9": threshold,
        "ninety_percent_gap_eV_using_printed_log9_2_20": printed_threshold,
        "central_downward_error_budget_eV": float(d) - threshold,
        "model_bias_bound_on_gap_eV": bias,
        "CI_case": {"gap_lower_bound_eV": ci_lower,
                    "selectivity_at_gap_lower_bound": selectivity(ci_lower),
                    "total_time_seconds": ci_time,
                    "passes_both_stipulated_criteria": True},
        "VQE_cases": cases,
        "mapping": {"active_electrons": 4, "spatial_orbitals": 4,
                    "spin_orbitals": 8, "direct_Jordan_Wigner_data_qubits": 8,
                    "four_electron_determinants_before_extra_spin_symmetry": 70,
                    "scope": "At most choose(8,4) determinants before additional spin-sector reduction; direct mapping excludes hardware and optional symmetry-reduction overhead. No actual Hamiltonian was constructed."},
        "VQE_fixed_total_seconds": quantum_fixed,
        "VQE_available_final_measurement_seconds": available_measurement_time,
        "minimum_effective_rate_for_40k_shots_per_structure": rate_for_40k,
        "minimum_integer_rate_for_40k_shots_per_structure": math.ceil(rate_for_40k),
        "minimum_integer_N_from_exact_log9_and_assumed_SE_law": n_min,
        "maximum_N_within_600_seconds_at_100_shots_per_second": n_max_in_time_at_100,
        "time_accuracy_intersection_at_assumed_100_shots_per_second": False,
        "statistical_scope": "Independent zero-covariance final measurements and 1/sqrt(N) standard-error scaling are assumptions. The bias bound applies once to the barrier difference. Subtracting two SE is the exercise's normal-approximation convention, not an independently established confidence procedure for the catalyst.",
        "chemical_scope": "The logistic selectivity applies to the stipulated irreversible competing single steps with common reactant and equal prefactors. Fixed-geometry electronic ground states may be used on one Born–Oppenheimer ground-state surface; a nuclear saddle is not necessarily an electronic excited state. Model selectivity is distinct from experimental yield.",
        "baseline_scope": "For each structure, compare solvers on the same fixed-orbital active-space Hamiltonian, geometry, basis and spin target. Larger-space DMRG or selected-CI comparisons require convergence and revalidation of the model-bias bound."
    }


def encode(value):
    if isinstance(value, Q):
        return value.numerator if value.denominator == 1 else str(value)
    raise TypeError(type(value).__name__)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("calculations.json"))
    args = parser.parse_args()
    args.output.write_text(json.dumps(build(), default=encode, ensure_ascii=False, indent=2) + "\n")
    print("Selectivity, gap-error, determinant-count and time-budget checks passed.")
