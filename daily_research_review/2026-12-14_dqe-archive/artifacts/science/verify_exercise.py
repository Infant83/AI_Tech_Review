#!/usr/bin/env python3
"""Reproduce the 14 December 2026 lithium insertion exercise.

Run python3 verify_exercise.py to regenerate calculations.json. Only the
optional --pdf FILE plot check needs PyMuPDF. All pass/fail decisions use
integers or rational arithmetic. Decimal displays are rounded for reading.
"""
import argparse
import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

# Energies are relative to Li metal, in meV per host formula unit.
# One electron is transferred per inserted Li, so slopes give mV.
E0, E1, XM = 0, -1000, F(1, 2)
DFT_D, DFT_BOUND = -12, 30
MID, ENV, SOLVER = -520, 6, 3
LIMIT = 20  # mV on each interval
DEADLINE, CLASSICAL = 10, 6  # hours
FIXED, ATTEMPT = F("2.2"), F("0.8")
P, TARGET = F("0.25"), F("0.95")


def electrode():
    mix = (1 - XM) * E0 + XM * E1
    initial = [DFT_D - DFT_BOUND, DFT_D + DFT_BOUND]
    assert initial[0] < 0 < initial[1]
    mean = -(E1 - E0)

    def profile(err):
        energy = MID + err
        d = energy - mix
        left = -(energy - E0) / XM
        right = -(E1 - energy) / (1 - XM)
        assert XM * left + (1 - XM) * right == mean
        assert left - right == -d / (XM * (1 - XM))
        return {"error_meV": err, "E_meV": energy, "d_meV": d,
                "V_left_mV": left, "V_right_mV": right, "drop_mV": left - right}

    # Each result is affine in the same two bounded errors. At their
    # corners all extrema are attained, including coincident signs.
    nominal = profile(0)
    corners = [profile(a + b) for a, b in product((-ENV, ENV), (-SOLVER, SOLVER))]
    ranges = {}
    for field in nominal:
        values = [row[field] for row in corners]
        ranges[field] = [min(values), max(values)]
    assert ranges["d_meV"] == [-29, -11]
    assert [nominal["V_left_mV"], nominal["V_right_mV"]] == [1040, 960]
    assert ranges["V_left_mV"] == [1022, 1058]
    assert ranges["V_right_mV"] == [942, 978]
    assert nominal["drop_mV"] == 80 and ranges["drop_mV"] == [44, 116]

    max_err = max(abs(row[key] - nominal[key]) for row in corners
                  for key in ("V_left_mV", "V_right_mV"))
    allowed = min(XM, 1 - XM) * LIMIT
    stable = ranges["d_meV"][1] < 0
    meets_limit = max_err <= LIMIT
    assert max_err == 18 and allowed == 10 and allowed - ENV == 4
    assert stable and meets_limit and CLASSICAL <= DEADLINE
    return {
        "temperature_K": 0, "competing_compositions": [0, XM, 1],
        "fixed_endpoints_meV_per_host": [E0, E1],
        "endpoint_mixture_at_midpoint_meV_per_host": mix,
        "initial_DFT_d_meV_per_host": DFT_D,
        "initial_absolute_bound_meV_per_host": DFT_BOUND,
        "initial_d_interval_meV_per_host": initial,
        "initial_stability_resolved": False,
        "mean_mV": mean,
        "refined_absolute_bounds_meV_per_host": {"model": ENV, "solver": SOLVER},
        "nominal": nominal, "joint_extrema": [corners[0], corners[-1]],
        "marginal_ranges": ranges,
        "midpoint_strictly_below_mixture": stable,
        "max_absolute_error_each_mV": max_err,
        "limit_each_mV": LIMIT, "both_voltages_within_limit": meets_limit,
        "largest_total_bound_for_voltage_spec_meV_per_host": allowed,
        "largest_solver_bound_with_model_fixed_meV_per_host": allowed - ENV,
        "classical_hours": CLASSICAL,
        "decision": "Use classical diagonalization. Proceed with trial synthesis given the stipulated result.",
    }


def success(n, p=P):
    """At least one verified success among n independent attempts."""
    value = 1 - (1 - p)**n
    # Mutually exclusive events indexed by the first success.
    assert value == sum((1 - p)**k * p for k in range(n))
    return value


def resources():
    cap = (DEADLINE - FIXED) // ATTEMPT
    n = 1
    while success(n) < TARGET:
        n += 1
    assert cap == 9 and n == 11
    assert FIXED + cap * ATTEMPT <= DEADLINE < FIXED + (cap + 1) * ATTEMPT
    assert success(cap) < success(n - 1) < TARGET <= success(n)
    cases = []
    for k in (cap, n - 1, n):
        prob = success(k)
        elapsed = FIXED + k * ATTEMPT
        cases.append({"attempts": k, "hours_if_all_used": elapsed,
                      "success": prob, "success_fraction": str(prob),
                      "within_deadline": elapsed <= DEADLINE,
                      "at_least_target": prob >= TARGET})
    # The mean of the geometric waiting time concerns unlimited retries.
    # A capped run also stops when the last available trial fails.
    mean_uncapped = FIXED + ATTEMPT / P
    mean_capped = FIXED + ATTEMPT * sum((1 - P)**k for k in range(cap))
    assert mean_capped == FIXED + ATTEMPT * success(cap) / P
    assert mean_capped < mean_uncapped == F("5.4") < CLASSICAL
    # Retest one parameter at a time, holding all others fixed.
    t_deadline, t_classical = [(budget - FIXED) / n for budget in (DEADLINE, CLASSICAL)]
    assert t_deadline == F(39, 55) and t_classical == F(19, 55)
    # Bracket the irrational root on a grid of 0.01 percentage point.
    lo, hi = 0, 10000
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if success(cap, F(mid, 10000)) >= TARGET:
            hi = mid
        else:
            lo = mid
    p_lo, p_hi = F(lo, 10000), F(hi, 10000)
    assert success(cap, p_lo) < TARGET <= success(cap, p_hi)
    assert (lo, hi) == (2831, 2832)
    return {
        "deadline_hours": DEADLINE, "fixed_hours": FIXED, "hours_per_attempt": ATTEMPT,
        "verified_success_per_attempt": P, "required_success": TARGET,
        "attempts_by_deadline": cap, "minimum_attempts_for_target": n, "cases": cases,
        "mean_hours_to_first_success_unlimited": mean_uncapped,
        "mean_hours_to_stop_by_cap_including_failures": mean_capped,
        "retest_fixed_probability": {
            "max_hours_per_attempt_by_deadline": str(t_deadline),
            "max_hours_per_attempt_within_classical_time": str(t_classical),
        },
        "retest_fixed_times": {
            "minimum_p_formula": "1 - (1 - target)^(1 / cap)",
            "minimum_p_approx": round(1 - float(1 - TARGET)**(1 / cap), 14),
            "adjacent_grid_tests": [{"p": p, "success_by_deadline": success(cap, p)}
                                    for p in (p_lo, p_hi)],
        },
    }


def check_pdf(path, data):
    """Read the vector markers, error bar and voltage bands in Figs. 1–2."""
    import fitz

    def center(rect):
        return (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2

    def near(x, y):
        assert abs(x - y) < 0.0001, (x, y)

    with fitz.open(path) as doc:
        for page, top, bottom, expected in (
                (0, 260, 370, ["20", "0", "-40", "0", "0.5", "1"]),
                (1, 650, 760, ["1.040", "0.960", "0", "0.5", "1"])):
            words = doc[page].get_text("words", sort=True)
            labels = [w[4].replace("−", "-") for w in words if top < w[1] < bottom
                      and w[4][0] in "0123456789-−"]
            assert labels == expected, labels
        graph1, graph2 = [doc[i].get_drawings() for i in (0, 1)]
        grid = sorted(d["rect"].y0 for d in graph1
                      if d["rect"].width > 380 and 250 < d["rect"].y0 < 360)
        assert len(grid) == 3
        scale = (grid[2] - grid[0]) / 60  # printed ticks +20, 0, -40 meV
        near(grid[1] - grid[0], 20 * scale)
        markers = sorted(center(d["rect"]) for d in graph1 if 290 < d["rect"].y0 < 320
                         and len(d["items"]) == 4 and d["items"][0][0] == "c")
        assert len(markers) == 3
        x0, xm, x1 = (m[0] for m in markers)
        assert x0 < xm < x1 and abs(xm - (x0 + x1) / 2) <= 1.5
        for (_, y), value in zip(markers, (0, data["initial_DFT_d_meV_per_host"], 0)):
            near((grid[1] - y) / scale, value)
        bar, = [d["rect"] for d in graph1 if d["rect"].height > 60 and d["rect"].width == 0]
        near(bar.x0, xm)
        caps = sorted(center(d["rect"]) for d in graph1 if d["rect"].width == 14)
        assert len(caps) == 2
        bounds = reversed(data["initial_d_interval_meV_per_host"])
        for (x, y), end, value in zip(caps, (bar.y0, bar.y1), bounds):
            near(x, xm)
            near(y, end)
            near((grid[1] - y) / scale, value)

        strokes, bands = [[d["rect"] for d in graph2 if d["type"] == kind
                           and d["rect"].width == 190] for kind in ("s", "f")]
        assert len(strokes) == len(bands) == 2
        near(strokes[0].x1, strokes[1].x0)
        # The labeled plateaus calibrate the vertical axis in mV.
        scale = (strokes[1].y0 - strokes[0].y0) / (1040 - 960)
        assert scale > 0
        for line, band, key in zip(strokes, bands, ("V_left_mV", "V_right_mV")):
            near(line.x0, band.x0)
            near(line.x1, band.x1)
            near(line.y0, line.y1)
            near(1040 - (line.y0 - strokes[0].y0) / scale, data["nominal"][key])
            for y, value in zip((band.y1, band.y0), data["marginal_ranges"][key]):
                near(1040 - (y - strokes[0].y0) / scale, value)
    print("Checked three markers, two bar caps, two plateaus and four band edges.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to retain all assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check the two plots with PyMuPDF.")
    args = parser.parse_args()
    result = {
        "issue_date": "2026-12-14", "editorial_evidence_date": "2026-12-17",
        "scope": "Synthetic three-composition model. Arithmetic only. No hardware or chemistry runs.",
        "electrode": electrode(), "serial_QPE": resources(),
    }
    if args.pdf:
        check_pdf(args.pdf, result["electrode"])
    text = json.dumps(result, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(text, encoding="utf-8")
    print("Verified stability, both voltages, their difference, timing and probability thresholds.")
