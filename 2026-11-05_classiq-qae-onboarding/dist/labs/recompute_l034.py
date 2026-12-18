"""Independent exact arithmetic checks for L034's educational loss model.

Python standard library only. Run this file with Python 3 and redirect stdout
to obtain the JSON record. No producer workbook/code is imported or executed.
No random samples, market data, SDK, solver, or quantum algorithm is used.
"""

from fractions import Fraction as Q
from itertools import product
import json


ALPHA = Q(19, 20)
LOSSES = {Q(0): Q(9, 10), Q(10): Q(1, 25),
          Q(50): Q(1, 25), Q(100): Q(1, 50)}


def canonical(rows):
    result = {}
    for loss, mass in rows:
        if mass < 0:
            raise ValueError("negative mass")
        if mass:
            result[loss] = result.get(loss, Q(0)) + mass
    if sum(result.values()) != 1:
        raise ValueError("total mass must equal one")
    return dict(sorted(result.items()))


def below(law, point, inclusive=True):
    return sum((mass for loss, mass in law.items()
                if loss < point or (inclusive and loss == point)), Q(0))


def hinge(law, point):
    return sum((mass * max(loss - point, 0) for loss, mass in law.items()), Q(0))


def objective(law, point, alpha=ALPHA):
    return point + hinge(law, point) / (1 - alpha)


def risk(law, alpha=ALPHA):
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between zero and one")
    cutoff = next(loss for loss in sorted(law) if below(law, loss) >= alpha)
    return cutoff, objective(law, cutoff, alpha)


def descending_tail(law, alpha=ALPHA):
    remaining, contributions = 1 - alpha, {}
    for loss in sorted(law, reverse=True):
        take = min(remaining, law[loss])
        contributions[loss] = take
        remaining -= take
        if remaining == 0:
            break
    return sum((x * mass for x, mass in contributions.items()), Q(0)) / (1 - alpha), contributions


def slopes(law, point, alpha=ALPHA):
    return ((below(law, point, False) - alpha) / (1 - alpha),
            (below(law, point) - alpha) / (1 - alpha))


def transformed(law, function):
    return canonical((function(loss), mass) for loss, mass in law.items())


def distance(first, second):
    return sum((abs(first.get(x, 0) - second.get(x, 0))
                for x in first.keys() | second.keys()), Q(0)) / 2


def cdf_distance(first, second):
    return max(abs(below(first, x) - below(second, x))
               for x in first.keys() | second.keys())


def band(law, radius, alpha=ALPHA):
    points = sorted(law)
    upper = [min(1, below(law, x) + radius) for x in points]
    lower = [max(0, below(law, x) - radius) for x in points]
    upper[-1] = lower[-1] = Q(1)  # known complete finite support
    return (next(x for x, f in zip(points, upper) if f >= alpha),
            next(x for x, f in zip(points, lower) if f >= alpha))


def envelope_vertices(law, alpha=ALPHA):
    """Enumerate finite risk-envelope vertices, not a numerical LP solver."""
    points = sorted(law)
    cap = 1 / (1 - alpha)
    values = []
    for free in range(len(points)):
        others = [j for j in range(len(points)) if j != free]
        for choices in product((Q(0), cap), repeat=len(others)):
            weights = dict(zip(others, choices))
            used = sum((law[points[j]] * weights[j] for j in others), Q(0))
            weights[free] = (1 - used) / law[points[free]]
            if 0 <= weights[free] <= cap:
                values.append(sum((law[x] * weights[j] * x
                                   for j, x in enumerate(points)), Q(0)))
    return values


def verify():
    checks = []

    def check(name, condition):
        checks.append({"name": name, "passed": bool(condition)})

    d, tau = canonical(LOSSES.items()), 1 - ALPHA
    cutoff, es = risk(d)
    mean = sum((x * mass for x, mass in d.items()), Q(0))
    check("canonical masses sum to one and the expected loss is 22/5 CU",
          sum(d.values()) == 1 and mean == Q(22, 5))
    check("right-continuous CDF, lower VaR and strict comparator conventions",
          [below(d, x) for x in d] == [Q(9, 10), Q(47, 50), Q(49, 50), 1]
          and cutoff == 50 and below(d, cutoff, False) < ALPHA <= below(d, cutoff)
          and below(d, Q(50)) == Q(49, 50) and below(d, Q(50), False) == Q(47, 50))
    strict_mass = 1 - below(d, cutoff)
    boundary_take = tau - strict_mass
    check("the canonical ES uses three quarters of the 50 CU atom",
          strict_mass == Q(1, 50) and boundary_take == Q(3, 100)
          and boundary_take / d[cutoff] == Q(3, 4) and es == 70)
    tail_value, tail_alloc = descending_tail(d)
    cumulative, integral = Q(0), Q(0)
    for x, mass in d.items():
        integral += x * max(Q(0), cumulative + mass - max(ALPHA, cumulative))
        cumulative += mass
    check("quantile-integral overlap, tail fill and minimized hinge formulas agree",
          integral / tau == tail_value == es == 70
          and sum(tail_alloc.values()) == tau)
    inclusive_mean = sum(x * p for x, p in d.items() if x >= cutoff) / (1 - below(d, cutoff, False))
    strict_mean = sum(x * p for x, p in d.items() if x > cutoff) / strict_mass
    check("inclusive and strict conditional means differ from the atom-corrected ES",
          inclusive_mean == Q(200, 3) and strict_mean == 100
          and inclusive_mean != es != strict_mean)
    tabulated = ((Q(0), Q(22, 5), Q(88), (Q(-19), Q(-1))),
                 (Q(10), Q(17, 5), Q(78), (Q(-1), Q(-1, 5))),
                 (Q(50), Q(1), Q(70), (Q(-1, 5), Q(3, 5))),
                 (Q(100), Q(0), Q(100), (Q(3, 5), Q(1))))
    check("all four RU amounts, hinge means and one-sided slopes match the tables",
          all(hinge(d, t) == h and objective(d, t) == value and slopes(d, t) == slope
              for t, h, value, slope in tabulated))
    test_thresholds = tuple(map(Q, (-10, 0, 5, 10, 20, 30, 50, 75, 100, 110)))
    check("RU piecewise-linear slopes select the unique 95-percent minimizer",
          min(objective(d, t) for t in test_thresholds) == es
          and [t for t in test_thresholds if slopes(d, t)[0] <= 0 <= slopes(d, t)[1]] == [Q(50)]
          and all(slopes(d, left)[1] <= slopes(d, right)[0]
                  for left, right in zip(test_thresholds, test_thresholds[1:])))
    boundary_alpha = Q(47, 50)
    check("94-percent lower VaR is 10 but all thresholds from 10 through 50 minimize RU",
          risk(d, boundary_alpha) == (Q(10), Q(200, 3))
          and all(objective(d, t, boundary_alpha) == Q(200, 3)
                  for t in map(Q, (10, 20, 30, 50)))
          and slopes(d, Q(10), boundary_alpha)[0] < 0
          and slopes(d, Q(50), boundary_alpha)[1] > 0)
    check("the EN workbook's 96- and 99-percent examples have the stated ES",
          risk(d, Q(24, 25)) == (Q(50), Q(75))
          and risk(d, Q(99, 100)) == (Q(100), Q(100))
          and 1 - below(d, Q(100)) == 0)
    check("cash translation and nonnegative scaling respect the loss convention",
          risk(transformed(d, lambda x: x - 75)) == (cutoff - 75, es - 75)
          and all(risk(transformed(d, lambda x: scale * x)) == (scale * cutoff, scale * es)
                  for scale in (Q(0), Q(1, 3), Q(3))))
    raised = transformed(d, lambda x: x + (5 if x >= 50 else 0))
    perturbed_losses = transformed(d, lambda x: x + (Q(3, 2) if x >= 50 else Q(-1)))
    check("coupled monotonicity and the uniform loss-perturbation envelope hold in selected examples",
          risk(raised)[0] >= cutoff and risk(raised)[1] >= es
          and abs(risk(perturbed_losses)[1] - es) <= Q(3, 2))
    vertices = envelope_vertices(d)
    check("finite risk-envelope vertex enumeration attains the same ES",
          bool(vertices) and max(vertices) == es
          and sum(d[x] * z for x, z in zip(d, (Q(0), Q(0), Q(15), Q(20)))) == 1)

    p = Q(1, 25)
    individual = {Q(0): 1 - p, Q(100): p}
    joint = [(x, y, px * py) for x, px in individual.items() for y, py in individual.items()]
    summed = canonical((x + y, mass) for x, y, mass in joint)
    check("four independent joint scenarios give the sum law and violate VaR subadditivity",
          summed == {Q(0): Q(576, 625), Q(100): Q(48, 625), Q(200): Q(1, 625)}
          and risk(individual)[0] == 0 and risk(summed)[0] == 100)
    portfolio_rows = []
    for weight in (Q(1, 4), Q(1, 2), Q(3, 4)):
        portfolio = canonical((weight * x + (1 - weight) * y, mass) for x, y, mass in joint)
        portfolio_rows.append({"weight_A": weight, "ES_CU": risk(portfolio)[1]})
    check("same-law ES subadditivity and three portfolio convexity examples hold",
          risk(individual)[1] == 80 and risk(summed)[1] == Q(516, 5) <= 160
          and all(row["ES_CU"] <= 80 for row in portfolio_rows)
          and portfolio_rows[1]["ES_CU"] == Q(258, 5))
    common = {Q(0): 1 - p, Q(200): p}
    exclusive = {Q(0): 1 - 2 * p, Q(100): 2 * p}
    check("identical marginals permit different aggregate ES under three dependence laws",
          risk(common)[1] == 160 and risk(exclusive)[1] == 100
          and 100 < risk(summed)[1] < 160)
    uniform_var, uniform_es = 100 * ALPHA, 100 * (1 + ALPHA) / 2
    step = tau / 8
    uniform_sum = sum(100 * (ALPHA + (Q(j) + Q(1, 2)) * step) * step for j in range(8)) / tau
    uniform_objective = lambda t: t + (100 - t)**2 / (200 * tau)
    check("uniform analytic VaR, ES, eight midpoint cells and RU square identity agree",
          uniform_var == 95 and uniform_es == uniform_sum == Q(195, 2)
          and all(uniform_objective(t) - uniform_es == (t - uniform_var)**2 / (200 * tau)
                  for t in map(Q, (0, 50, 95, 100))))

    bands = [(radius, band(d, radius)) for radius in (Q(1, 200), Q(1, 50), Q(1, 25))]
    check("simultaneous CDF bands use the known support cap and yield the three stated brackets",
          [row[1] for row in bands] == [(50, 50), (10, 50), (10, 100)])
    witness_low = {Q(0): Q(9, 10), Q(10): Q(11, 200), Q(50): Q(1, 40), Q(100): Q(1, 50)}
    witness_high = {Q(0): Q(9, 10), Q(10): Q(1, 25), Q(100): Q(3, 50)}
    check("wider CDF bands have explicit laws attaining distinct quantile endpoints",
          cdf_distance(d, witness_low) == Q(3, 200) <= Q(1, 50)
          and risk(witness_low)[0] == 10 and risk(d)[0] == 50
          and cdf_distance(d, witness_high) == Q(1, 25) and risk(witness_high)[0] == 100)
    distant = [{Q(0): Q(47, 50), Q(high): Q(3, 50)} for high in (1000, 100000)]
    check("a sparse CDF without a known support cap cannot certify a finite upper quantile",
          all(all(below(law, t) == Q(47, 50) for t in (0, 10, 50, 100)) for law in distant)
          and [risk(law)[0] for law in distant] == [1000, 100000])
    epsilon = Q(1, 1000000)
    before = {Q(0): ALPHA, Q(100): tau}
    after = {Q(0): ALPHA - epsilon, Q(100): tau + epsilon}
    check("a one-millionth CDF perturbation can move lower VaR across a 100 CU gap",
          risk(before)[0] == 0 and risk(after)[0] == 100
          and distance(before, after) == cdf_distance(before, after) == epsilon)

    threshold, cap = Q(50), Q(50)
    normalized = hinge(d, threshold) / cap
    halfwidth = Q(1, 10000)
    interval = [threshold + cap / tau * (normalized + sign * halfwidth) for sign in (-1, 1)]
    check("normalized hinge probability maps to the RU interval with the threshold offset",
          normalized == Q(1, 50) and cap / tau == 1000
          and interval == [Q(699, 10), Q(701, 10)])
    transfer = Q(1, 10000)
    moved = d.copy()
    moved[Q(0)] -= transfer
    moved[Q(100)] += transfer
    check("probability transfer changes hinge, fixed RU and optimized ES within the TV envelope",
          hinge(moved, threshold) - hinge(d, threshold) == Q(1, 200)
          and objective(moved, threshold) - objective(d, threshold) == Q(1, 10)
          and risk(moved) == (Q(50), Q(701, 10))
          and distance(d, moved) == transfer
          and abs(risk(moved)[1] - es) <= 100 * transfer / tau == Q(1, 5))
    f = {x: max(x - threshold, 0) / cap for x in d}
    shifted_f = {x: min(1, value + Q(1, 1000)) for x, value in f.items()}
    loaded_mean = sum(moved[x] * shifted_f[x] for x in d)
    # A chosen deterministic estimate, not an AE or sampling output.
    estimated_mean = loaded_mean + Q(1, 10000)
    combined_error = abs(threshold + cap / tau * estimated_mean - es)
    combined_bound = cap / tau * (transfer + Q(1, 1000) + Q(1, 10000))
    check("combined preparation, function and estimate errors obey the fixed-threshold contract",
          combined_error <= combined_bound and combined_bound == Q(6, 5))
    check("the monetary budget leaves an AE probability tolerance of 3/50000",
          (Q(1, 10) - Q(1, 50) - Q(1, 50)) / (cap / tau) == Q(3, 50000))
    asset = transformed(d, lambda x: 100 - x)
    check("asset-to-loss CDF reversal needs a strict complement at atoms",
          all(below(d, t) == 1 - below(asset, 100 - t, False)
              for t in map(Q, (0, 10, 25, 50, 100)))
          and risk(d, Q(47, 50))[0] == 10
          and 100 - risk(asset, Q(3, 50))[0] == 50)
    duplicated = canonical(((Q(100), Q(1, 50)), (Q(50), Q(1, 50)),
                            (Q(0), Q(9, 10)), (Q(10), Q(1, 25)),
                            (Q(50), Q(1, 50)), (Q(999), Q(0))))
    check("duplicate support, order changes and zero-mass labels preserve both risk values",
          duplicated == d and risk(duplicated) == (cutoff, es))
    return {
        "status": "PASS" if all(c["passed"] for c in checks) else "FAIL",
        "scope": "One independent exact Fraction computation of finite loss laws, atom-corrected ES, RU slopes/envelope vertices, CDF brackets, perturbations and a uniform analytic example; shared by both language editions.",
        "source_author_validation_suite_rerun": False,
        "producer_workbook_executed": False,
        "arithmetic": "int/Fraction; no binary-floating-point model arithmetic",
        "check_count": len(checks), "checks": checks,
        "tolerance": 0, "maximum_matching_identity_residual": 0,
        "canonical_loss_atoms": 4, "independent_Bernoulli_joint_scenarios": len(joint),
        "uniform_quantile_integration_cells": 8,
        "risk_envelope_feasible_vertices_evaluated": len(vertices),
        "SDK_QPU_RNG_or_measurements_run": False,
        "execution_scope": {name: 0 for name in (
            "SDK_imports", "AE_IQAE_QPE_algorithm_runs", "quantum_statevectors_or_matrices",
            "RNG_calls", "synthetic_draws", "physical_shots", "provider_backend_runs",
            "QPU_runs", "market_data_requests", "external_solver_runs")},
        "canonical": {"mean_loss_CU": mean, "VaR_CU": cutoff, "ES_CU": es,
                      "boundary_atom_fraction_used": boundary_take / d[cutoff],
                      "conditional_ge_CU": inclusive_mean, "conditional_gt_CU": strict_mean},
        "joint_law": {"sum_distribution": list(summed.items()), "individual_ES_CU": risk(individual)[1],
                      "sum_ES_CU": risk(summed)[1], "portfolio_rows": portfolio_rows},
        "cdf_bands": bands,
        "uniform": {"VaR_CU": uniform_var, "ES_CU": uniform_es},
        "perturbation": {"ES_after_transfer_CU": risk(moved)[1], "TV_price_envelope_CU": 100 * transfer / tau,
                         "combined_error_CU": combined_error, "combined_bound_CU": combined_bound},
        "illustrative_fixed_threshold_RU_interval_CU": interval,
    }


def encode(value):
    if isinstance(value, Q):
        return value.numerator if value.denominator == 1 else str(value)
    if isinstance(value, dict):
        return {key: encode(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [encode(item) for item in value]
    return value


if __name__ == "__main__":
    result = verify()
    print(json.dumps(encode(result), ensure_ascii=False, indent=2))
    if result["status"] != "PASS":
        raise SystemExit(1)
