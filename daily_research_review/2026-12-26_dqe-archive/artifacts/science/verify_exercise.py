#!/usr/bin/env python3
"""Recompute the four-sample pump exercise and the additional binomial check.

Run python3 verify_exercise.py to write calculations.json. Add --pdf FILE
to check the two plotted series and worksheet in the PDF with PyMuPDF.
The arithmetic alone uses the Python standard library.
"""
import argparse
import json
from fractions import Fraction as F
from math import ceil, comb, exp, factorial, log
from pathlib import Path

WINDOWS = {"A": (3, -1, -1, -1), "B": (6, -2, -2, -2)}
L, FS, ALARM = 4, 1000, 5
TARGET = (1, 3)
EPSILON, ALPHA = F(1, 10), F(1, 20)
ACQUIRE, CLASSICAL, FIXED, SHOT, DEADLINE = 4, F(1, 5), 4, F(1, 20), 15


def dft(x):
    """Real and imaginary parts, using exp(-2 pi i / 4) = -i exactly."""
    assert len(x) == L == 4
    roots = [(1, 0), (0, -1), (-1, 0), (0, 1)]
    return [tuple(sum(value * roots[(j*k) % L][part] for j, value in enumerate(x))
                  for part in (0, 1)) for k in range(L)]


def window(x):
    norm2 = sum(v*v for v in x)
    assert norm2 > 0
    mean_square = F(norm2, L)
    coeff = dft(x)
    assert coeff[1] == (x[0]-x[2], x[3]-x[1])
    assert coeff[3] == (coeff[1][0], -coeff[1][1])
    weights = [re*re + im*im for re, im in coeff]
    assert sum(weights) == L * norm2
    contributions = [F(w, L**2) for w in weights]
    band = sum(contributions[k] for k in TARGET)
    # The inverse QFT acts on x / ||x||. Its normalization is 1 / sqrt(L).
    probabilities = [F(w, L*norm2) for w in weights]
    p = sum(probabilities[k] for k in TARGET)
    assert sum(probabilities) == 1 and band == mean_square*p

    # Orthogonal time-domain components for the zero-mean windows.
    assert sum(x) == 0
    a, b = F(x[0]-x[2], 2), F(x[1]-x[3], 2)
    tone = (a, b, -a, -b)
    nyquist = tuple(v-u for v, u in zip(x, tone))
    assert nyquist == tuple(nyquist[0]*(-1)**j for j in range(L))
    assert sum(u*v for u, v in zip(tone, nyquist)) == 0
    assert sum(v*v for v in tone)/L == band
    assert sum(v*v for v in nyquist)/L == mean_square - band == contributions[2]
    uncertainty = mean_square * EPSILON
    low, high = band - uncertainty, band + uncertainty
    assert (low >= ALARM) == (high >= ALARM) == (band >= ALARM)
    return {"samples": x, "squared_norm": norm2, "DFT_real_imag": coeff,
            "tone_250_Hz": tone, "nyquist_500_Hz": nyquist, "M": mean_square,
            "mean_square_by_bin": contributions, "S": band, "inspect": band >= ALARM,
            "uncorrected_bin_1_alone": contributions[1],
            "inspect_if_partner_omitted": contributions[1] >= ALARM,
            "inverse_QFT_probabilities": [str(v) for v in probabilities], "p": str(p),
            "S_error_limit_given_tolerance": uncertainty,
            "S_estimate_range_given_tolerance": [low, high]}


def signals():
    # An asymmetric probe would catch a swapped DFT sign even though A and B cannot.
    assert dft((0, 1, 0, 0))[1] == (0, -1)
    assert tuple(2*v for v in WINDOWS["A"]) == WINDOWS["B"]
    data = {name: window(x) for name, x in WINDOWS.items()}
    a, b = data.values()
    assert b["squared_norm"] == 4*a["squared_norm"] == 48
    assert (a["M"], a["S"], b["M"], b["S"]) == (3, 2, 12, 8)
    assert a["p"] == b["p"] == "2/3"
    assert not a["inspect"] and b["inspect"]
    assert not any(d["inspect_if_partner_omitted"] for d in data.values())
    return data


def exp_interval(x):
    """Enclose exp(x) by a Taylor sum and a geometric majorant for its tail."""
    assert 0 < x < 32
    lower = sum(x**i / factorial(i) for i in range(31))
    upper = lower + x**31 / factorial(31) / (1 - x/32)
    return lower, upper


def plan():
    rate = 2*EPSILON**2
    cutoff = log(2/ALPHA)/rate
    n = ceil(cutoff)
    cap = (DEADLINE - ACQUIRE - FIXED) // SHOT
    # Certify both sides of the integer crossover without floating-point logs.
    assert exp_interval(rate*(n-1))[1] < 2/ALPHA < exp_interval(rate*n)[0]
    assert (n, cap) == (185, 140)
    elapsed = lambda m: ACQUIRE + FIXED + SHOT*m
    assert elapsed(cap) == DEADLINE < elapsed(cap+1)
    assert elapsed(n) == F("17.25") and ACQUIRE + CLASSICAL == F("4.2")
    max_shot = F(DEADLINE - ACQUIRE - FIXED, n)
    assert F("0.037837") < max_shot == F(7, 185) < F("0.037838")
    cases = []
    for m in (cap, n-1, n):
        lo, hi = exp_interval(rate*m)
        assert (2/lo <= ALPHA) == (2/hi <= ALPHA) == (m >= n)
        cases.append({"shots": m, "two_sided_failure_bound_approx": 2*exp(-rate*m),
                      "certified_by_supplied_bound": m >= n, "quantum_ms": elapsed(m),
                      "fits_deadline": elapsed(m) <= DEADLINE})
    return {"per_window": True, "tolerance": EPSILON, "failure_limit": ALPHA,
            "acquisition_ms": ACQUIRE, "classical_extra_ms": CLASSICAL,
            "classical_total_ms": ACQUIRE + CLASSICAL, "quantum_extra_fixed_ms": FIXED,
            "per_shot_ms": SHOT, "deadline_ms": DEADLINE, "shot_cap": cap,
            "bound_cutoff_approx": cutoff, "sufficient_shots_by_bound": n,
            "max_ms_per_shot_at_sufficient_count": str(max_shot),
            "max_us_per_shot_approx": 1000*float(max_shot), "cases": cases}


def pointwise(n, p):
    """Exact binomial sum, cross-checked by repeated Bernoulli convolution."""
    assert n == 140 and p == F(2, 3)
    accepted = [k for k in range(n+1) if abs(F(k, n)-p) <= EPSILON]
    assert accepted == [k for k in range(n+1) if 238 <= 3*k <= 322]
    assert accepted == list(range(80, 108))
    weights = [comb(n, k)*2**k for k in range(n+1)]
    row = [1]
    for _ in range(n):
        row = [failure + 2*hit for failure, hit in zip(row+[0], [0]+row)]
    assert row == weights and sum(row) == 3**n
    coverage = F(sum(weights[k] for k in accepted), 3**n)
    assert 1-ALPHA < F("0.98808013") < coverage < F("0.98808014")
    return {"scope": "Additional calculation for one ideal window at the specified p. "
                     "The event concerns error in p, not fault-detection performance.",
            "shots": n, "p": str(p), "target_count_inclusive": [min(accepted), max(accepted)],
            "probability_exact": str(coverage), "probability_approx": float(coverage),
            "passes_per_window_target": coverage >= 1-ALPHA}


def check_pdf(path):
    """Read numeric tokens, axes, connectors and eight vector marker positions."""
    import fitz

    with fitz.open(path) as pdf:
        assert len(pdf) in (2, 3)
        chart, solution = pdf[0], pdf[1]
        drawings, words = chart.get_drawings(), chart.get_text("words")
        axes = {int(w[4]): w[1] for w in words if w[0] == 54 and 180 < w[1] < 290}
        grid = [d["rect"].y0 for d in drawings
                if d["rect"].x0 == 83 and d["rect"].x1 == 411 and not d["rect"].height]
        assert sorted(axes) == [-2, -1, 0, 3, 6]
        assert sorted(grid) == sorted(270-13*y for y in axes)
        assert all(abs(axes[y] + 8 - (270-13*y)) < 1 for y in axes)
        ticks = sorted((w[0]+3, int(w[4])) for w in words if 300 < w[1] < 301 and w[0] < 400)
        assert ticks == [(90+99*i, i) for i in range(L)]
        for label, mark, dash in (("A", "c", "[] 0"), ("B", "re", "[ 4 3 ] 0")):
            centers = [(x, 270-13*WINDOWS[label][i]) for x, i in ticks]
            markers = [d["rect"] for d in drawings if d["type"] == "fs"
                       and d["items"][0][0] == mark and d["rect"].width == 6]
            assert sorted((r.x0+3, r.y0+3) for r in markers if r.height == 6) == centers
            line, = [d for d in drawings if d["dashes"] == dash and d["rect"].x0 == 90
                     and d["rect"].x1 == 387 and len(d["items"]) == 3]
            assert [(tuple(a), tuple(b)) for _, a, b in line["items"]] == list(zip(centers, centers[1:]))
        for page, tokens in (
            (chart, ["5(m/s²)²이상", "15ms", "A실선·원3,-1,-1,-1", "B점선·사각형6,-2,-2,-2",
                     "L=4", "1,000Hz", "X₁=(x₀−x₂)−i(x₁−x₃)", "k=1,3", "0.10이하", "95%이상",
                     "2exp(−2n×0.10²)", "취득4ms", "추가0.2ms", "추가4ms", "샷당0.05ms"]),
            (solution, ["1,000/4=250Hz", "(9+1+1+1)/4=3", "S=(16+16)/16=2", "M=12,S=8",
                        "(2,0,−2,0)", "(1,−1,1,−1)", "B=2A", "p=S/M=2/3", "S=Mp", "±0.3", "±1.2",
                        "2exp(−0.02n)≤0.05", "ln(40)/0.02=184.44", "4.2ms", "4+4+185×0.05=17.25ms",
                        "140샷", "(15−8)/185=0.037837"])):
            compact = "".join(page.get_text().split())
            if len(pdf) == 2:
                # Some legacy digit glyphs use private-use Unicode code points.
                compact = compact.translate({0xF6B1: "0", 0xF6B3: "2", 0xF6B5: "4"})
            for token in tokens:
                assert token in compact, token
    print("Checked the plotted samples, worksheet inputs and solution on pages 1 and 2.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization so that all checks are enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check the PDF worksheet with PyMuPDF.")
    args = parser.parse_args()
    windows, timing = signals(), plan()
    extra = pointwise(timing["shot_cap"], F(windows["A"]["p"]))
    result = {"issue_date": "2026-12-26", "editorial_evidence_date": "2026-12-26",
              "scope": "Synthetic calibrated signals, rectangular window and periodic extension. "
                       "Independent ideal shots, exact M and assumed serial costs. No QPU or plant trial.",
              "sample_unit": "m/s²", "mean_square_unit": "(m/s²)²", "sample_rate_Hz": FS,
              "samples_per_window": L, "bin_spacing_Hz": FS//L, "target_bins": TARGET,
              "alarm_at_or_above": ALARM, "windows": windows, "timing": timing,
              "pointwise_binomial": extra}
    if args.pdf:
        check_pdf(args.pdf)
    output = json.dumps(result, indent=2, default=float, ensure_ascii=False, allow_nan=False)
    Path(__file__).with_name("calculations.json").write_text(output+"\n", encoding="utf-8")
    print("Verified spectra, inverse QFT probabilities, alerts, timing and binomial coverage.")
