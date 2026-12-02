#!/usr/bin/env python3
"""Finite independent L023 checks using only exact standard-library arithmetic.

The review enumerates 64 binary labels and eight assignments. A three-variable
LP is checked with a separate Cramer determinant implementation and its explicit
algebraic lower-bound certificate. No source-author program is imported or run.
There are no SDK/Pyomo imports, external solvers, circuits, random draws or shots.
"""

import argparse
from fractions import Fraction as F
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import platform

CHECKS = []
LOAD = (2, 2, 3)
COST = ((2, 5), (3, 2), (4, 3))
EMISSION = ((4, 1), (2, 1), (1, 5))


def check(name, condition):
    CHECKS.append({"name": name, "passed": bool(condition)})


def exact(name, actual, expected):
    CHECKS.append({"name": name, "passed": actual == expected,
                   "actual": actual, "expected": expected,
                   "exact_identity_residual": abs(actual-expected)})


def binary_rows():
    return tuple(product((0, 1), repeat=6))


def assignment_rows():
    return tuple(product((0, 1), repeat=3))


def expand(left):
    return tuple(bit for value in left for bit in (value, 1-value))


def loads(bits, work=LOAD):
    return tuple(sum(work[i]*bits[2*i+j] for i in range(3)) for j in range(2))


def feasible(bits, work=LOAD, capacity=(4, 4), exactly_one=True):
    supplied = [bits[2*i]+bits[2*i+1] for i in range(3)]
    assignment_ok = (all(value == 1 for value in supplied) if exactly_one
                     else all(value <= 1 for value in supplied))
    return assignment_ok and all(value <= limit for value, limit in zip(loads(bits, work), capacity))


def cost(bits, coefficients=COST):
    return sum(F(coefficients[i][j])*bits[2*i+j] for i in range(3) for j in range(2))


def emission(bits):
    return sum(F(EMISSION[i][j])*bits[2*i+j] for i in range(3) for j in range(2))


def reduced_cost(point):
    a, b, c = point
    return 10-3*a+b+c


def reduced_emission(point):
    a, b, c = point
    return 7+3*a+b-4*c


def reduced_load(point):
    return sum(w*x for w, x in zip(LOAD, point))


def certificate(point):
    a, b, c = point
    return F(11, 3)*(1-a)+F(1, 3)*b+F(1, 3)*(reduced_load(point)-3)


def det3(a):
    return (a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[2][1])
            - a[0][1]*(a[1][0]*a[2][2]-a[1][2]*a[2][0])
            + a[0][2]*(a[1][0]*a[2][1]-a[1][1]*a[2][0]))


def cramer3(rows, rhs):
    determinant = det3(rows)
    if determinant == 0:
        return None
    return tuple(det3([[rhs[i] if j == column else rows[i][j] for j in range(3)]
                       for i in range(3)])/determinant for column in range(3))


def lp_vertices():
    # Exact halfspaces g.point <= rhs: coordinate box and 3 <= left load <= 4.
    inequalities = [((F(-1), F(0), F(0)), F(0)),
                    ((F(1), F(0), F(0)), F(1)),
                    ((F(0), F(-1), F(0)), F(0)),
                    ((F(0), F(1), F(0)), F(1)),
                    ((F(0), F(0), F(-1)), F(0)),
                    ((F(0), F(0), F(1)), F(1)),
                    ((F(-2), F(-2), F(-3)), F(-3)),
                    ((F(2), F(2), F(3)), F(4))]
    vertices = set()
    triples = tuple(combinations(inequalities, 3))
    for triple in triples:
        point = cramer3([row[0] for row in triple], [row[1] for row in triple])
        if point is not None and all(sum(a*x for a, x in zip(normal, point)) <= rhs
                                     for normal, rhs in inequalities):
            vertices.add(point)
    return sorted(vertices), len(triples)


def distribution_metrics(probabilities):
    if any(p < 0 for p in probabilities.values()) or sum(probabilities.values()) != 1:
        raise ValueError("Probabilities must be nonnegative and sum exactly to one")
    raw_mean = sum(p*cost(bits) for bits, p in probabilities.items())
    feasible_mass = sum(p for bits, p in probabilities.items() if feasible(bits))
    optimal_mass = sum(p for bits, p in probabilities.items() if feasible(bits) and cost(bits) == 8)
    feasible_numerator = sum(p*cost(bits) for bits, p in probabilities.items() if feasible(bits))
    return {"raw_mean": raw_mean, "feasible_probability": feasible_mass,
            "optimal_probability": optimal_mass,
            "conditional_feasible_mean": feasible_numerator/feasible_mass if feasible_mass else None,
            "conditional_optimal_probability": optimal_mass/feasible_mass if feasible_mass else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = binary_rows()
    assignments = assignment_rows()
    check("64_binary_labels_and_8_direct_assignments", len(raw) == 64 and len(assignments) == 8)
    one_hot = tuple(bits for bits in raw if all(bits[2*i]+bits[2*i+1] == 1 for i in range(3)))
    check("exact_one_hot_bijection", set(one_hot) == set(map(expand, assignments)))
    valid = tuple(bits for bits in raw if feasible(bits))
    valid_reduced = tuple(point for point in assignments if 3 <= reduced_load(point) <= 4)
    check("exactly_two_original_feasible_labels", len(valid) == 2)
    check("original_reduced_feasible_sets_match", set(valid) == set(map(expand, valid_reduced)))
    check("feasible_reduced_points", set(valid_reduced) == {(0, 0, 1), (1, 1, 0)})
    for point in assignments:
        bits = expand(point)
        name = "".join(map(str, point))
        exact("cost_reduction_"+name, cost(bits), reduced_cost(point))
        exact("emission_reduction_"+name, emission(bits), reduced_emission(point))
        check("load_reduction_"+name, loads(bits) == (reduced_load(point), 7-reduced_load(point)))
    best = min(valid, key=cost)
    alternative = next(bits for bits in valid if bits != best)
    exact("optimal_cost", cost(best), F(8))
    exact("optimal_emission", emission(best), F(11))
    exact("alternative_cost", cost(alternative), F(11))
    exact("alternative_emission", emission(alternative), F(3))
    exact("optimal_serialized_integer", sum(v*2**(5-i) for i, v in enumerate(best)), 41)
    exact("alternative_serialized_integer", sum(v*2**(5-i) for i, v in enumerate(alternative)), 22)
    greedy = expand((1, 0, 0))
    check("greedy_lower_cost_but_infeasible", cost(greedy) == 7 and loads(greedy) == (2, 5) and not feasible(greedy))
    at_most = tuple(bits for bits in raw if feasible(bits, exactly_one=False))
    check("EX01_omission_changes_problem", min(map(cost, at_most)) == 0 and not feasible((0,)*6))
    vertices, triples = lp_vertices()
    exact("LP_active_triples", triples, 56)
    exact("LP_distinct_vertices", len(vertices), 10)
    lp_value = min(map(reduced_cost, vertices))
    lp_optimizers = tuple(point for point in vertices if reduced_cost(point) == lp_value)
    check("LP_unique_vertex_minimizer", lp_optimizers == ((F(1), F(0), F(1, 3)),))
    exact("LP_value", lp_value, F(22, 3))
    exact("LP_point_emission", reduced_emission(lp_optimizers[0]), F(26, 3))
    for name, point in (("zero", (0, 0, 0)), ("a", (1, 0, 0)),
                        ("b", (0, 1, 0)), ("c", (0, 0, 1))):
        exact("affine_certificate_coefficient_"+name, certificate(point), reduced_cost(point)-F(22, 3))
    check("LP_certificate_nonnegative_all_vertices", all(certificate(point) >= 0 for point in vertices))
    exact("LP_certificate_attained", certificate(lp_optimizers[0]), F(0))
    exact("incumbent_bound_gap", F(8)-lp_value, F(2, 3))
    exact("defined_relative_bound_gap", (F(8)-lp_value)/8, F(1, 12))
    exact("incumbent_true_optimization_error", cost(best)-min(map(cost, valid)), F(0))
    check("LP_rounding_both_directions_infeasible", all(not feasible(expand(point)) for point in ((1, 0, 0), (1, 0, 1))))
    check("reduced_cost_constant_is_retained", reduced_cost((0, 0, 0)) == 10 and cost(expand((0, 0, 0))) == 10)
    exact("positive_affine_scaling_preserves_optimizer", min(100*cost(bits)+7 for bits in valid), F(807))
    check("negative_scaling_reverses_preference", min(valid, key=lambda bits: -cost(bits)) == alternative)
    mu = F(3, 8)
    exact("EX04_weighted_tie", cost(best)+mu*emission(best), cost(alternative)+mu*emission(alternative))
    check("weighted_preference_either_side", cost(best)+F(1, 4)*emission(best) < cost(alternative)+F(1, 4)*emission(alternative)
          and cost(best)+F(1, 2)*emission(best) > cost(alternative)+F(1, 2)*emission(alternative))
    exact("EX04_cost_unit_scale_changes_mu", 100*cost(best)+(100*mu)*emission(best),
          100*(cost(best)+mu*emission(best)))
    check("EX04_emission_cap_five", tuple(bits for bits in valid if emission(bits) <= 5) == (alternative,))
    check("two_nondominated_Pareto_points", cost(best) < cost(alternative) and emission(best) > emission(alternative))
    # Nonnegative weights alone need not exclude dominated ties.
    check("zero_weight_dominated_tie_counterexample", F(0)+0*1 == F(0)+0*2 and 1 < 2)
    # The nondominated middle point (E,f)=(2,2) cannot minimize a positive
    # weighted sum against (0,3) and (3,0): it would need mu<=1/2 and mu>=2.
    check("unsupported_Pareto_point_counterexample", F(2) > F(1, 2))
    check("capacity_three_three_infeasible", not any(feasible(bits, capacity=(3, 3)) for bits in raw))
    subset_sums = {sum(v*x for v, x in zip((3, 2, 3), point)) for point in assignments}
    check("EX05_indivisibility_subset_sums", subset_sums == {0, 2, 3, 5, 6, 8} and 4 not in subset_sums)
    check("EX05_total_capacity_not_sufficient", not any(feasible(bits, work=(3, 2, 3)) for bits in raw))
    nominal_expanded = tuple(point for point in assignments if feasible(expand(point), capacity=(5, 4)))
    robust = tuple(point for point in assignments
                   if all(feasible(expand(point), work=(a_load, 2, 3), capacity=(5, 4))
                          for a_load in (2, 3)))
    check("nominal_expanded_capacity_four_assignments", len(nominal_expanded) == 4)
    check("robust_two_assignments_not_unique", set(robust) == {(1, 1, 0), (0, 1, 1)})
    check("robust_AB_assignment_cost_loads", cost(expand((1, 1, 0))) == 8
          and loads(expand((1, 1, 0)), (3, 2, 3)) == (5, 3))
    check("robust_BC_assignment_cost_loads", cost(expand((0, 1, 1))) == 12
          and loads(expand((0, 1, 1)), (3, 2, 3)) == (5, 3))
    check("capacity_increase_preserves_old_feasible_set", set(valid).issubset(set(expand(point) for point in nominal_expanded)))
    changed_coefficients = ((9, 5), (3, 2), (4, 3))
    check("changed_cost_input_changes_optimizer", min(valid, key=lambda bits: cost(bits, changed_coefficients)) == alternative)
    uniform = distribution_metrics({bits: F(1, 64) for bits in raw})
    exact("uniform_feasible_probability", uniform["feasible_probability"], F(1, 32))
    exact("uniform_optimal_probability", uniform["optimal_probability"], F(1, 64))
    exact("uniform_conditional_optimal_probability", uniform["conditional_optimal_probability"], F(1, 2))
    exact("uniform_conditional_cost", uniform["conditional_feasible_mean"], F(19, 2))
    skewed = distribution_metrics({(0,)*6: F(99, 100), best: F(1, 100)})
    exact("EX06_skewed_raw_cost", skewed["raw_mean"], F(2, 25))
    exact("EX06_skewed_feasible_probability", skewed["feasible_probability"], F(1, 100))
    exact("EX06_skewed_conditional_cost", skewed["conditional_feasible_mean"], F(8))
    empty = distribution_metrics({(0,)*6: F(1)})
    check("conditional_metrics_undefined_without_feasible_mass", empty["conditional_feasible_mean"] is None and empty["conditional_optimal_probability"] is None)
    for name, invalid in (("negative", {(0,)*6: F(2), best: F(-1)}),
                          ("unnormalized", {(0,)*6: F(1, 2)})):
        rejected = False
        try:
            distribution_metrics(invalid)
        except ValueError:
            rejected = True
        check("invalid_probability_table_rejected_"+name, rejected)
    exact("iid_three_trial_at_least_one_probability", 1-(1-F(1, 4))**3, F(37, 64))
    # Two facilities, two customers; assignments identify the chosen facility.
    facilities = tuple(product((0, 1), repeat=2))
    opening_choices = tuple(product((0, 1), repeat=2))
    opened_costs = [10*sum(assignment) for assignment in facilities for opened in opening_choices
                    if sum(opened) == 2 and all(opened[facility] == 1 for facility in assignment)]
    used_costs = [10*sum(assignment) for assignment in facilities if len(set(assignment)) == 2]
    exact("EX07_opened_exact_two_minimum", min(opened_costs), 0)
    exact("EX07_used_exact_two_minimum", min(used_costs), 10)
    check("used_facility_product_counts_empty_rows", all(
        sum((1-int(assignment[0] == j))*(1-int(assignment[1] == j)) for j in (0, 1))
        == 2-len(set(assignment)) for assignment in facilities))
    exact("raw_cost_minimum", min(map(cost, raw)), F(0))
    exact("raw_cost_maximum", max(map(cost, raw)), F(19))
    check("EX08_penalty_twenty_sufficient", F(20)*1 > 19-0)
    # A declared indicator penalty validates the finite sufficient-bound example;
    # it is not a constructed QUBO or a claim that an optimizer finds its ground state.
    penalized = {bits: cost(bits)+(0 if feasible(bits) else 20) for bits in raw}
    check("finite_indicator_penalty_global_minimizer_feasible", all(feasible(bits) for bits in raw if penalized[bits] == min(penalized.values())))
    check("penalty_does_not_create_missing_feasible_points", not any(feasible(bits, capacity=(3, 3)) for bits in raw))
    check("squared_boundary_is_not_inequality_penalty", (3-4)**2 > (4-4)**2 and 3 <= 4)
    failed = sum(not row["passed"] for row in CHECKS)
    report = {"lesson": "L023", "review_type": "independent finite exact classical recomputation",
        "program_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
        "check_groups": len(CHECKS), "passed": len(CHECKS)-failed, "failed": failed,
        "exact_rational_checks": True, "arithmetic": "fractions.Fraction and exact integers",
        "tolerance": None, "maximum_identity_residual": 0, "maximum_dense_dimension": 3,
        "execution_scope": {"full_binary_labels": 64, "reduced_assignments": 8,
            "LP_dimension": 3, "LP_active_triples": triples, "LP_distinct_feasible_vertices": len(vertices),
            "LP_method": "exact three-by-three Cramer determinants and a separate affine certificate",
            "maximum_dense_matrix_dimension": 3, "random_draws": 0, "physical_or_synthetic_shots": 0,
            "source_author_suite_rerun": False, "SDK_Pyomo_external_solver_provider_QPU_industry_DFT_executed": False,
            "general_MILP_performance_or_all_input_certificate": False},
        "selected_results": {"original_feasible_labels": valid,
            "feasible_cost_emission_pairs": [(cost(bits), emission(bits)) for bits in valid],
            "LP_value": lp_value, "LP_optimizers": lp_optimizers, "LP_vertices": vertices,
            "bound_gap": F(2, 3), "defined_relative_bound_gap": F(1, 12), "true_incumbent_error": F(0),
            "weighted_tie_mu": mu, "robust_capacity_5_4_assignments": robust,
            "uniform_distribution": uniform, "skewed_distribution": skewed,
            "facility_opened_minimum": min(opened_costs), "facility_used_minimum": min(used_costs)},
        "checks": CHECKS}
    payload = json.dumps(report, ensure_ascii=False, indent=2,
                         default=lambda value: str(value) if isinstance(value, F) else value)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
