#!/usr/bin/env python3
"""Verify the 20 December 2026 resonant two-site OLED exercise.

Run python3 verify_exercise.py to regenerate calculations.json. Add --pdf FILE
to check the diagram and tables with PyMuPDF. The core calculation uses
only the standard library. Decision tests use integers and rational numbers.
Floating-point trigonometry provides independent consistency checks.
"""
import argparse
import cmath
import json
from fractions import Fraction as F
from math import ceil, cos, exp, isclose, log, pi, sin
from pathlib import Path

HBAR = F("658.2")  # meV fs, as rounded in the exercise
J = {"A": 20, "B": 40}  # meV
P_LATE = F("0.40")
EPS, ALPHA = F("0.04"), F("0.05")
SETUP, SHOT, CLASSICAL, DEADLINE = 300_000, 400, 30_000, 1_500_000  # microseconds


def dynamics():
    times = [k * pi * float(HBAR) / 80 for k in (1, 2)]
    assert [round(t, 2) for t in times] == [25.85, 51.69]
    result = {}
    for name, coupling in J.items():
        points = []
        for k, t in enumerate(times, start=1):
            # t = k pi hbar / (80 meV). Thus 4 theta/pi is integral.
            turns = F(k * coupling, 80)
            q = 4 * turns
            assert q.denominator == 1
            cos_twice = (1, 0, -1, 0)[int(q) % 4]
            prob = F(1 - cos_twice, 2)
            theta = coupling * t / float(HBAR)
            assert isclose(theta, pi * float(turns), abs_tol=1e-14)
            # |D> = (|+> + |->)/sqrt(2). Energies are +J, -J.
            plus, minus = cmath.exp(-1j * theta), cmath.exp(1j * theta)
            donor, acceptor = (plus + minus) / 2, (plus - minus) / 2
            angle = pi * float(2 * turns)
            assert abs(donor - cos(angle / 2)) < 1e-14
            assert abs(acceptor + 1j * sin(angle / 2)) < 1e-14
            assert abs(abs(acceptor)**2 - prob) < 1e-14
            assert abs(abs(donor)**2 + abs(acceptor)**2 - 1) < 1e-14
            points.append({"time_fs": round(t, 10), "theta_over_pi": turns,
                           "Rx_angle_over_pi": 2 * turns, "acceptor_probability": prob})
        result[name] = {"J_meV": coupling, "observations": points}
    assert [probabilities(v) for v in result.values()] == [[F(1, 2), 1], [1, 0]]
    return result


def probabilities(candidate):
    return [x["acceptor_probability"] for x in candidate["observations"]]


def scores(model, p):
    assert 0 <= p <= 1
    a, b = [(1 - p) * e + p * l for e, l in map(probabilities, model.values())]
    assert a == (1 + p) / 2 and b == 1 - p
    assert a - b == (3 * p - 1) / 2
    return a, b


def selection(model):
    # Solve for the tie and both contacts with a worst-case gap error of 2 eps.
    a0, b0 = scores(model, F(0))
    a1, b1 = scores(model, F(1))
    slope = (a1 - b1) - (a0 - b0)
    lo, tie, hi = [(b0 - a0 + d) / slope for d in (-2 * EPS, 0, 2 * EPS)]
    assert (lo, tie, hi) == (F(7, 25), F(1, 3), F(29, 75))
    cases = []
    for p in (lo, F("0.30"), tie, F("0.38"), hi, P_LATE, F("0.50")):
        a, b = scores(model, p)
        gap = a - b
        lower, upper = gap - 2 * EPS, gap + 2 * EPS
        assert (gap > 0) == (p > tie) and (gap < 0) == (p < tie)
        assert (lower > 0) == (p > hi) and (upper < 0) == (p < lo)
        cases.append({"p": str(p), "score_A": a, "score_B": b, "gap_A_minus_B": gap,
                      "estimated_gap_bounds_if_both_errors_within_tolerance": [lower, upper],
                      "exact_leader": "A" if gap > 0 else "B" if gap < 0 else "tie",
                      "strict_order_forced_by_error_bounds": lower > 0 or upper < 0})
    assert scores(model, F("0.30")) == (F("0.65"), F("0.70"))
    assert scores(model, F("0.50")) == (F("0.75"), F("0.50"))
    assert scores(model, F("0.38")) == (F("0.69"), F("0.62"))
    assert scores(model, P_LATE) == (F("0.70"), F("0.60"))
    return {"tie_p": str(tie), "strict_order_by_error_bounds_alone":
            {"B_if_p_below": str(lo), "A_if_p_above": str(hi)},
            "cases": cases, "constant_leader_over_p_0.30_to_0.50": False}


def exp_minus_bounds(x):
    """Enclose exp(-x) using a positive rational series and a geometric tail."""
    assert 0 < x < 64
    term = total = F(1)
    for k in range(1, 65):
        term *= x / k
        total += term
    # First omitted term has index 65. All later ratios are at most x/66.
    tail = term * x / 65 / (1 - x / 66)
    return 1 / (total + tail), 1 / total


def sampling(model):
    # Two tails per candidate. The least N satisfying this sufficient bound
    # need not be the least possible sample size for the requested coverage.
    threshold = log(4 / float(ALPHA)) / (2 * float(EPS)**2)
    n = ceil(threshold)
    assert n == 1370
    assert 4 * exp_minus_bounds(2 * (n - 1) * EPS**2)[0] > ALPHA
    assert 4 * exp_minus_bounds(2 * n * EPS**2)[1] < ALPHA
    elapsed = SETUP + 2 * n * SHOT
    cap = (DEADLINE - SETUP) // (2 * SHOT)
    assert CLASSICAL < elapsed == 1_396_000 < DEADLINE and cap == 1500
    assert SETUP + 2 * cap * SHOT == DEADLINE
    # Feasible independent success counts with reversed order at p = 0.38.
    a, b = scores(model, F("0.38"))
    ka, kb = 895, 900
    ah, bh = F(ka, n), F(kb, n)
    assert 0 < a < 1 and 0 < b < 1 and 0 <= ka < kb <= n
    assert max(abs(ah - a), abs(bh - b)) <= EPS and ah < bh and a > b
    # For independent samples across and within candidates, Hoeffding (2.7)
    # applied to B minus A includes ties in the one-sided error event.
    rank_bounds = {}
    for label in ("0.38", "0.40"):
        sa, sb = scores(model, F(label))
        gap = sa - sb
        exponent = 2 * gap**2 / (F(1, n) + F(1, n))
        assert exponent == n * gap**2
        low, high = exp_minus_bounds(exponent)
        if label == "0.38":
            assert exponent == F("6.713")
            assert F("0.0012150") < low < high < F("0.0012151") < F("0.00122")
        rank_bounds[label] = {"positive_exponent_magnitude": exponent,
                              "tie_or_reversal_bound_approx": exp(-float(exponent))}
    return {
        "tolerance": EPS, "joint_failure_target": ALPHA,
        "threshold_approx": threshold, "sufficient_shots_per_candidate": n,
        "total_shots": 2 * n,
        "two_sided_union_bounds_approx": {str(m): 4 * exp(-2 * m * float(EPS)**2)
                                         for m in (n - 1, n)},
        "timing_microseconds": {"single_batch_setup": SETUP, "per_shot": SHOT,
                               "all_shots_and_setup": elapsed, "deadline": DEADLINE,
                               "exact_classical": CLASSICAL, "slack": DEADLINE - elapsed},
        "deadline_max_equal_shots_per_candidate": cap, "choice": "exact classical",
        "constructed_counts_p_0.38": {"A": ka, "B": kb, "means": [ah, bh],
                                    "errors": [ah - a, bh - b]},
        "one_sided_comparison": rank_bounds,
    }


def check_appendix(page, model):
    """Check each published ranking example against the two observation times."""
    words = page.get_text("words")
    for i, label in enumerate(("0.30", "0.38", "0.40", "0.50")):
        line = sorted(w for w in words if abs(w[1] - (168.9 + 21 * i)) < 1)
        cells = [w[4].replace("−", "-") for w in line]
        p = F(label)
        a, b = scores(model, p)
        gap = a - b
        assert len(cells) == 6 and list(map(F, cells[:4])) == [p, a, b, gap]
        bounds = "".join(cells[-2:])
        assert bounds.startswith("[") and bounds.endswith("]")
        assert list(map(F, bounds[1:-1].split(","))) == [gap - 2 * EPS, gap + 2 * EPS]
    example = sampling(model)["constructed_counts_p_0.38"]
    for value in example["means"]:
        assert f"{float(value):.4f}" in page.get_text()
    assert "895번" in page.get_text() and "900번" in page.get_text()
    print("Verified all four ranking examples, counts and rounded sample means.")


def check_pdf(path, model):
    import pymupdf

    def norm(s):
        return "".join(s.split()).replace("\uf6b3", "2")

    def center(w):
        return (w[0] + w[2]) / 2, (w[1] + w[3]) / 2

    with pymupdf.open(path) as pdf:
        assert len(pdf) in (3, 4)
        if len(pdf) == 4:
            check_appendix(pdf[3], model)
        page = pdf[0]
        words = page.get_text("words")
        paths = page.get_drawings()
        levels = sorted(((d["rect"], d["dashes"]) for d in paths
                        if d["rect"].height == 0 and 285 < d["rect"].y0 < 305),
                        key=lambda item: item[0].x0)
        assert [x[1] for x in levels] == ["[] 0", "[ 3 3 ] 0", "[] 0"]
        left, link, right = [x[0] for x in levels]
        assert left.y0 == link.y0 == right.y0
        assert left.x1 < link.x0 < link.x1 < right.x0
        for rect, label, offset in ((left, "주개D", 13), (link, "J", -20), (right, "받개R", 13)):
            group = sorted(w for w in words if rect.x0 <= center(w)[0] <= rect.x1
                           and abs(center(w)[1] - rect.y0 - offset) < 3)
            assert norm("".join(w[4] for w in group)) == label
        legend = norm(page.get_text())
        for name, j in J.items():
            assert f"후보{name}J={j}meV" in legend
        marker = sorted(center(d["rect"]) for d in paths if d["items"][0][0] == "c")
        assert len(marker) == 3 and marker[0][0] + marker[2][0] == 2 * marker[1][0]
        axis, = [d["rect"] for d in paths if 340 < d["rect"].y0 < 360 and d["rect"].width > 300]
        for (x, y), t, wgt in zip(marker, ["0", "t₁", "2t₁"], ["", "60%", "40%"]):
            assert axis.x0 <= x <= axis.x1 and y == axis.y0 == axis.y1
            labels = [w for w in words if abs(center(w)[0] - x) < 10]
            assert [norm(w[4]) for w in labels if 0 < center(w)[1] - y < 20] == [t]
            assert "".join(w[4] for w in labels if 0 < y - center(w)[1] < 24) == wgt

        table = pdf[1].get_text("words")
        columns = [53, 125, 226, 330, 437, 555]
        for i in range(3):
            row = sorted(w for w in table if abs(w[1] - (278.7 + 31 * i)) < 1)
            fields = [norm("".join(w[4] for w in row if x <= w[0] < end))
                      for x, end in zip(columns, columns[1:])]
            if i == 0:
                assert fields == ["후보", "J(meV)", "P(R,t₁)", "P(R,2t₁)", "S(p=0.40)"]
            else:
                key = "AB"[i - 1]
                assert fields[0] == key
                assert list(map(F, fields[1:])) == [J[key], *probabilities(model[key]),
                                                    scores(model, P_LATE)[i - 1]]
    print("Verified level and time markers, labels, couplings and both table rows.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to retain all assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check Figure 1, the page 2 table and any public appendix.")
    args = parser.parse_args()
    model = dynamics()
    output = {
        "issue_date": "2026-12-20", "editorial_evidence_date": "2026-12-21",
        "scope": "Synthetic inputs. Exact finite comparisons and numerical cross-checks. No QPU run, shot sampling, spectroscopy or device test.",
        "hbar_meV_fs": HBAR, "baseline_p_late": P_LATE, "dynamics": model,
        "selection": selection(model), "sampling": sampling(model),
    }
    if args.pdf:
        check_pdf(args.pdf, model)
    text = json.dumps(output, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(text, encoding="utf-8")
    print("Verified time evolution, scores, error bounds, constructed counts and timings.")
