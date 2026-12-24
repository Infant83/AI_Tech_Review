#!/usr/bin/env python3
"""Reproduce the 24 December 2026 catalyst exercise using standard Python.

Run python3 verify_exercise.py to regenerate calculations.json. With PyMuPDF
installed, add --pdf FILE to check the diagram and numeric worksheet as well.
All comparisons use rational arithmetic. Square roots in the output are for
display only. Energies are in kJ/mol, times in milliseconds.
"""
import argparse
import json
from fractions import Fraction as F
from itertools import product
from math import comb, sqrt
from pathlib import Path


LABELS = ("A R", "A TS", "B R", "B TS")
DELTA = (-2, -6, -3, -11)
BASE = {"A": 60, "B": 62}
SIGNS = (-1, 1, 1, -1)
ORBITALS, ALPHA, BETA = 4, 2, 2
REF_SHOTS, REF_SE, MULTIPLIER, BIAS = 4000, F(1, 2), 2, F(3, 2)
DEADLINE, CASCI, FIXED, PER_SHOT = 120000, 8000, 25000, 1
STRUCTURES = len(LABELS)


def barriers():
    """Use zero for the uncorrected reactant of each candidate separately."""
    shifts, levels, corrected = {}, {}, {}
    for i, (candidate, base) in enumerate(BASE.items()):
        r, ts = DELTA[2*i:2*i+2]
        shifts[candidate] = ts - r
        levels[candidate] = (r, base + ts)
        corrected[candidate] = base + shifts[candidate]
        assert corrected[candidate] == levels[candidate][1] - levels[candidate][0]
    assert levels == {"A": (-2, 54), "B": (-3, 51)}
    assert corrected == {"A": 56, "B": 54}
    initial = BASE["A"] - BASE["B"]
    center = corrected["A"] - corrected["B"]
    assert center == initial + sum(s*d for s, d in zip(SIGNS, DELTA))
    assert initial == -2 and center == 2
    return {"baseline": BASE, "delta": dict(zip(LABELS, DELTA)),
            "change_in_barrier": shifts, "corrected_R_TS": levels,
            "corrected_barriers": corrected, "D_initial": initial, "D_center": center,
            "lowest_baseline": min(BASE, key=BASE.get),
            "lowest_corrected": min(corrected, key=corrected.get)}


def sector():
    """Count occupation strings first, then check against binomial coefficients."""
    qubits = 2*ORBITALS
    counts = {"all": 0, "four_electrons": 0, "alpha2_beta2": 0}
    for occupations in product((0, 1), repeat=qubits):
        a = sum(occupations[:ORBITALS])
        b = sum(occupations[ORBITALS:])
        counts["all"] += 1
        counts["four_electrons"] += a + b == ALPHA + BETA
        counts["alpha2_beta2"] += (a, b) == (ALPHA, BETA)
    assert counts["all"] == 2**qubits == 256
    assert counts["four_electrons"] == comb(qubits, ALPHA + BETA) == 70
    assert counts["alpha2_beta2"] == comb(ORBITALS, ALPHA)*comb(ORBITALS, BETA) == 36
    return {"spatial_orbitals": ORBITALS, "alpha": ALPHA, "beta": BETA,
            "spin_projection": (ALPHA - BETA)/2, "occupation_strings": counts,
            "CASCI_dimension": counts["alpha2_beta2"], "JW_data_qubits_before_reduction": qubits,
            "scope": "Fixed spin projection, no projection onto a specified total spin. "
                     "The exercise assumes a single adiabatic electronic ground-state surface."}


def time_ms(n):
    return FIXED + STRUCTURES*PER_SHOT*n


def variance(n):
    """Variance of the difference for independent errors across structures."""
    assert n > 0
    per_structure = REF_SE**2 * F(REF_SHOTS, n)
    return sum(s*s*per_structure for s in SIGNS)


def passes(center, n, bias):
    """Compare the lower limit to zero exactly, checking the sign before squaring."""
    assert bias >= 0 and n > 0
    return center > bias and (center - bias)**2 > MULTIPLIER**2 * variance(n)


def scenario(center, n, bias):
    v = variance(n)
    h = MULTIPLIER*sqrt(v)
    return {"shots_each": n, "total_shots": STRUCTURES*n, "elapsed_ms": time_ms(n),
            "fits_deadline": time_ms(n) <= DEADLINE, "absolute_D_bias_bound": bias,
            "SE_each": sqrt(v/STRUCTURES), "SE_D": sqrt(v), "statistical_half_width": h,
            "interval_approx": [float(center-bias)-h, float(center+bias)+h],
            "lower_strictly_positive": passes(center, n, bias)}


def decision(center):
    assert variance(REF_SHOTS) == 1 and not passes(center, REF_SHOTS, BIAS)
    assert center > BIAS and MULTIPLIER**2 * variance(1) == 16000
    # For n > 0 and center > bias, require n > 16000/(center-bias)^2.
    cutoff = MULTIPLIER**2 * variance(1) / (center - BIAS)**2
    nmin = cutoff.numerator // cutoff.denominator + 1
    assert cutoff == 64000 and nmin == 64001
    assert MULTIPLIER**2 * variance(nmin - 1) == (center - BIAS)**2
    assert not passes(center, nmin - 1, BIAS) and passes(center, nmin, BIAS)
    cap = (DEADLINE - FIXED) // (STRUCTURES*PER_SHOT)
    assert cap == 23750 and time_ms(cap) == DEADLINE < time_ms(cap + 1)
    assert time_ms(nmin) == 281004 and not passes(center, cap, BIAS)
    assert CASCI <= DEADLINE and center - BIAS == F(1, 2)
    assert center + BIAS == F(7, 2) and center - 2 == 0
    rows = [scenario(center, n, BIAS) for n in (REF_SHOTS, cap, nmin - 1, nmin)]
    assert rows[0]["interval_approx"] == [-1.5, 5.5]
    assert rows[2]["interval_approx"] == [0.0, 4.0]
    h2 = MULTIPLIER**2 * variance(cap)
    assert h2 == F(64, 95)
    # At the deadline the allowed bound must be strictly below 2 - 8/sqrt(95).
    # Certify the decimal enclosure before printing rounded approximations.
    assert passes(center, cap, F("1.17921731833"))
    assert not passes(center, cap, F("1.17921731834"))
    tests = [scenario(center, cap, F(b)) for b in ("1.17", "1.18")]
    assert [s["lower_strictly_positive"] for s in tests] == [True, False]
    return {"model": {"reference_shots_each": REF_SHOTS, "reference_SE_each": REF_SE,
                      "independent_coefficients": dict(zip(LABELS, SIGNS)),
                      "SE_multiplier": MULTIPLIER, "absolute_D_bias_bound": BIAS,
                      "VQE_fixed_ms": FIXED, "per_shot_ms": PER_SHOT, "budget_ms": DEADLINE},
            "CASCI": {"elapsed_ms": CASCI, "D_model_range": [center - BIAS, center + BIAS],
                      "bias_bound_where_lower_is_zero": center, "candidate_for_experiment": "B"},
            "VQE": {"strict_count_cutoff": cutoff, "minimum_shots_each": nmin,
                    "minimum_elapsed_ms": time_ms(nmin), "maximum_shots_each": cap, "cases": rows},
            "fixed_center_deadline_extension": {
                "strict_upper_limit_on_bias_bound": "2 - 8/sqrt(95)",
                "limit_approx": center - sqrt(h2), "hypothetical_bounds": tests,
                "scope": "The limit describes the bias control needed at the original center and "
                         "cost. It gives no evidence that this control has been achieved."}}


def check_pdf(path, results):
    """Inspect the plotted values and worksheet without rendering the PDF."""
    import fitz

    with fitz.open(path) as pdf:
        assert len(pdf) in (2, 3)
        problem, solution = pdf[0], pdf[1]
        words = sorted(problem.get_text("words"))

        def row(y):
            return [w[4] for w in words if abs(w[1] - y) < 1]

        ticks = sorted(d["rect"].x0 for d in problem.get_drawings()
                       if d["rect"].width == 0 and d["rect"].y0 == 194 and d["rect"].y1 == 290)
        values = list(range(-12, 1, 3))
        assert row(174) == [*map(str, values), "δ"]
        assert ticks == [500 + 29*v for v in values]
        for i, (label, delta) in enumerate(zip(LABELS, DELTA)):
            candidate, geometry = label.split()
            assert row(194+24*i) == [candidate, "·", geometry, str(delta)]
            bar, = [d["rect"] for d in problem.get_drawings()
                    if d["type"] == "f" and d["rect"].y0 == 199+24*i]
            assert bar.height == 9 and (bar.x0, bar.x1) == (ticks[-1]+29*delta, ticks[-1])
        for page, tokens in (
            (problem, ["δ(kJ/mol)", "A60kJ/mol/B62kJ/mol", "α·β전자각2개", "0.50√(4000/N)",
                       "1.50kJ/mol", "120초", "8초", "25초", "샷당1ms"]),
            (solution, ["δ(TS)−δ(R)", "60−6+2=56", "62−11+3=54", "D=+2kJ/mol",
                        "6×6=36", "8큐비트", "√(4×0.50²)=1", "[−1.50,5.50]",
                        "2−1.50−2√(4000/N)>0", "64,000", "64,001", "[0.50,3.50]",
                        "25+4×64,001×0.001=281.004초", "23,750샷"])):
            compact = "".join(page.get_text().split())
            for token in tokens:
                assert token in compact, token
        if len(pdf) == 3:
            words = sorted(pdf[2].get_text("words"))
            for i, case in enumerate(results["VQE"]["cases"]):
                assert row(234.82 + 21*i) == [
                    f"{case['shots_each']:,}", f"{case['elapsed_ms']/1000:.3f}",
                    f"{case['statistical_half_width']:.8f}",
                    f"{case['interval_approx'][0]:.8f}".replace("-", "−"),
                    "예" if case["lower_strictly_positive"] else "아니요"]
            compact = "".join(pdf[2].get_text().split())
            assert "L=2−b−2√(4000/N)>0" in compact
            assert "2−2√(4000/23750)" in compact
            extension = results["fixed_center_deadline_extension"]
            assert f"{extension['limit_approx']:.6f}kJ/mol" in compact
            assert "1.17이면통과하고1.18이면통과하지못한다" in compact
            print("Verified all four appendix rows and the strict bias condition.")
    print("Verified the four correction bars, problem data and solution values.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use standard Python without optimization to keep assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check the exercise PDF with PyMuPDF.")
    args = parser.parse_args()
    energy = barriers()
    result = {"issue_date": "2026-12-24", "editorial_evidence_date": "2026-12-24",
              "scope": "Synthetic exercise. Fixed center, one bias bound on D, all other biases "
                       "set to zero. No electronic structure calculation, hardware run or TOF test.",
              "energy_unit": "kJ/mol", "barriers": energy, "state_space": sector(),
              "decision": decision(energy["D_center"])}
    if args.pdf:
        check_pdf(args.pdf, result["decision"])
    output = json.dumps(result, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(output, encoding="utf-8")
    print("Verified barrier ranking, sector dimensions, strict shot threshold and deadline.")
