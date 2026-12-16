#!/usr/bin/env python3
"""Check the 12 December 2026 stage exercise.

python3 verify_exercise.py regenerates calculations.json using the standard
library. Add --pdf FILE to compare Fig. 1 with the model using PyMuPDF.
Decisions use exact variances and times. Displayed roots are approximate.
"""
import argparse
import cmath
import json
from fractions import Fraction as F
from math import ceil, floor, isclose, pi, sin, sqrt
from pathlib import Path

SCALE = 50                  # nm per radian of round-trip phase
LIMIT = F(3, 5)             # nm, standard deviation at the origin
DEADLINE = F(9, 10)         # seconds from preparation to result
BUDGET = 10_000             # incident photons
LOCK = F(1, 10)             # |phase| < LOCK radians
ETA = F(4, 5)               # independent detection probability per photon
# k, visibility, incident units per second, fixed time in seconds
C = (1, F(1), 20_000, F(3, 20))
Q = (2, F(9, 10), 5_000, F(3, 10))


def probability(phi, k, visibility):
    return (1 + visibility * sin(k * phi)) / 2


def even_probability(phi, visibility):
    """A balanced splitter and one-port parity, conditional on both photons.

    Choose the real Hadamard convention for the final splitter and a -pi/4
    single-photon bias. Input arms carry |20> and |02> with equal amplitudes.
    Either bunched outcome gives even parity in port one, |11> gives odd.
    Model reduced visibility by mixing with a fully dephased fringe.
    """
    z = cmath.exp(2j * (phi - pi / 4))
    a20 = a02 = (1 + z) / (2 * sqrt(2))
    a11 = (1 - z) / 2
    even = abs(a20) ** 2 + abs(a02) ** 2
    assert isclose(even + abs(a11) ** 2, 1, abs_tol=1e-14)
    return visibility * even + (1 - visibility) / 2


def check_fringe(k, visibility):
    period = 2 * pi / k
    assert k * LOCK < pi / 2   # positive derivative on the entire lock interval
    grid = [pi * j / 120 for j in range(-120, 121)]
    p = [probability(phi, k, visibility) for phi in grid]
    for phi, value in zip(grid, p):
        assert abs(value - probability(phi + period, k, visibility)) < 1e-14
        if k == 2:
            assert abs(value - even_probability(phi, visibility)) < 1e-14
    assert p[120] == 0.5
    assert abs(min(p) - (1 - visibility) / 2) < 1e-14
    assert abs(max(p) - (1 + visibility) / 2) < 1e-14
    return {
        "phase_period_rad": period,
        "displacement_period_nm": period * SCALE,
        "origin_slope_per_rad": k * visibility / 2,
        "min_max_probability": [(1 - visibility) / 2, (1 + visibility) / 2],
        "probabilities_at_multiples_of_pi_over_4_from_minus_pi_to_pi":
            [round(value, 12) for value in p[::30]],
    }


def check_pdf(path):
    """Compare all vertices after mapping the printed axes to phase and p."""
    import fitz
    with fitz.open(path) as doc:
        paths = [d for d in doc[0].get_drawings() if len(d["items"]) == 240]
        assert len(paths) == 2
        for d, (k, visibility, _, _) in zip(paths, (C, Q)):
            assert (d["dashes"].replace(" ", "") == "[]0") == (k == 1)
            segments = d["items"]
            vertices = [segments[0][1]]
            for kind, start, end in segments:
                assert kind == "l" and start == vertices[-1]
                vertices.append(end)
            errors = []
            for j, (x, y) in enumerate(vertices):
                assert abs(x - (90 + 420 * j / 240)) < 1e-4
                phi = pi * (x - 300) / 210
                errors.append(abs((350 - y) / 86 - probability(phi, k, visibility)))
            assert max(errors) < 1e-6
            print(f"Fig. 1, k={k}, {len(vertices)} vertices, max error {max(errors):.3g}")


def instrument(k, visibility, rate, fixed):
    # Here k also equals the number of incident photons in one trial.
    survival = ETA ** k
    slope = k * visibility / 2
    # The three per-trial probabilities are s*p, s*(1-p), 1-s.
    # At phi=0 the rejected outcome has zero derivative.
    terms = [(survival / 2, survival * slope),
             (survival / 2, -survival * slope), (1 - survival, F(0))]
    information = sum(dp**2 / p for p, dp in terms)
    assert information == survival * (k * visibility) ** 2

    def case(n):
        count = n * survival
        variance = SCALE**2 * F(1, 4) / count / slope**2
        assert variance == SCALE**2 / (n * information)
        acquisition = F(n, rate)
        return {
            "incident_trials": n,
            "incident_photons": k * n,
            "expected_usable_events": count,
            "phase_sd_rad": sqrt(variance) / SCALE,
            "displacement_sd_nm": sqrt(variance),
            "acquisition_s": acquisition,
            "total_s": fixed + acquisition,
            "precision_pass": variance <= LIMIT**2,
            "time_pass": fixed + acquisition <= DEADLINE,
            "budget_pass": k * n <= BUDGET,
        }

    threshold = (SCALE / LIMIT) ** 2 / information
    minimum = ceil(threshold)
    cap = BUDGET // k
    timed_cap = floor(rate * (DEADLINE - fixed))
    assert case(minimum)["precision_pass"] and not case(minimum - 1)["precision_pass"]
    assert case(timed_cap)["time_pass"] and not case(timed_cap + 1)["time_pass"]
    return {
        "trial_unit": "photon" if k == 1 else "pair",
        "k": k, "visibility": visibility,
        "incident_trials_per_s": rate, "fixed_s": fixed,
        "usable_probability_per_trial": survival,
        "fringe": check_fringe(k, visibility),
        "phase_information_per_incident_photon_rad_minus_2": information / k,
        "phase_information_per_acquisition_second_rad_minus_2": information * rate,
        "full_photon_budget": case(cap),
        "precision_threshold_in_trials": threshold,
        "one_trial_short": case(minimum - 1),
        "minimum_for_precision": case(minimum),
        "most_trials_within_time_and_budget": case(min(timed_cap, cap)),
        "all_three_feasible": minimum <= min(timed_cap, cap),
    }


def verify():
    c, q = instrument(*C), instrument(*Q)
    assert c["all_three_feasible"] and not q["all_three_feasible"]
    assert c["full_photon_budget"]["expected_usable_events"] == 8000
    assert q["full_photon_budget"]["expected_usable_events"] == 3200
    assert q["most_trials_within_time_and_budget"]["incident_trials"] == 3000
    c_best, q_best = (a["minimum_for_precision"] for a in (c, q))
    n = q_best["incident_trials"]
    assert c_best["incident_trials"] == 8681 and n == 3349
    assert c_best["total_s"] == F("0.58405") and q_best["total_s"] == F("0.9698")
    fixed = q["fixed_s"]
    meet = n / (DEADLINE - fixed)
    tie = n / (c_best["total_s"] - fixed)
    assert 5581 < meet <= 5582 and 11790 <= tie < 11791
    assert fixed + F(n, 5582) <= DEADLINE < fixed + F(n, 5581)
    assert fixed + F(n, 11791) < c_best["total_s"] <= fixed + F(n, 11790)
    slope_ratio = q["fringe"]["origin_slope_per_rad"] / c["fringe"]["origin_slope_per_rad"]
    assert slope_ratio == F(9, 5)
    return {
        "issue_date": "2026-12-12",
        "editorial_evidence_date": "2026-12-16",
        "scope": "Synthetic inputs. Local error propagation at phase zero using expected event counts. No hardware trials.",
        "displacement_nm_per_rad": SCALE,
        "exclusive_absolute_phase_limit_rad": LOCK,
        "exclusive_absolute_displacement_limit_nm": SCALE * LOCK,
        "detection_probability_per_photon": ETA,
        "incident_photon_limit": BUDGET,
        "standard_deviation_limit_nm": LIMIT,
        "deadline_s": DEADLINE,
        "C": c, "Q": q,
        "Q_over_C_origin_slope": slope_ratio,
        "Q_retest_with_visibility_efficiency_and_overhead_unchanged": {
            "incident_pairs": n,
            "minimum_pairs_per_s_to_meet_deadline": meet,
            "minimum_integer_rate_to_meet_deadline": ceil(meet),
            "pairs_per_s_to_tie_fastest_qualifying_C": tie,
            "minimum_integer_rate_to_beat_fastest_qualifying_C": floor(tie) + 1,
        },
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to retain all checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Optionally check Fig. 1 with PyMuPDF.")
    args = parser.parse_args()
    result = verify()
    if args.pdf:
        check_pdf(args.pdf)
    output = json.dumps(result, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(output, encoding="utf-8")
    print("Verified the two fringes, local precision, resource limits and rate thresholds.")
