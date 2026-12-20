#!/usr/bin/env python3
"""Recalculate the annual aggregate reinsurance exercise for 18 December 2026.

Run python3 verify_exercise.py to regenerate calculations.json using the
standard library. Add --pdf FILE to check the plotted curves and tables with
PyMuPDF. All decisions use integers and rational arithmetic. Only the PDF
geometry uses tolerances. A monetary unit is KRW 100 million (억 원).
"""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

UNIT = 100_000_000
ATTACHMENT, A, B = 40, 60, 100
LIMIT = B - A
PREMIUM = F("2.20")
LOSSES = (20, 60, 120, 180)
BASE = tuple(F(p, 100) for p in (70, 20, 8, 2))
HALF_WIDTH, COVERAGE = F("0.003"), F("0.95")


def recovery(loss, cap):
    return min(cap, max(0, loss - ATTACHMENT))


def added(loss):
    """The extra layer starts where contract A is exhausted."""
    return max(0, loss - (ATTACHMENT + A)) - max(0, loss - (ATTACHMENT + B))


def scenario_table():
    assert sum(BASE) == 1 and min(BASE) >= 0
    rows = []
    for loss, p in zip(LOSSES, BASE):
        a, b = (recovery(loss, cap) for cap in (A, B))
        d = b - a
        assert d == added(loss) and 0 <= d <= LIMIT
        rows.append([loss, p, a, b, d, p * d])
    assert [r[2:5] for r in rows] == [[0, 0, 0], [20, 20, 0],
                                        [60, 80, 20], [60, 100, 40]]
    for x in (0, 39, 40, 41, 99, 100, 101, 139, 140, 141, 180):
        assert recovery(x, B) - recovery(x, A) == added(x)
    assert [added(x) for x in (100, 101, 139, 140, 141)] == [0, 1, 39, 40, 40]

    loss, a, b, d = [sum(r[1] * r[j] for r in rows) for j in (0, 2, 3, 4)]
    assert (loss, a, b, d) == (F("39.2"), 10, F("12.4"), F("2.4"))
    assert d == b - a == sum(r[-1] for r in rows)
    # Only the premium difference is specified. A's premium cancels.
    delta = PREMIUM + (loss - b) - (loss - a)
    assert delta == PREMIUM - d == F("-0.20")
    assert delta * UNIT == -20_000_000
    return {
        "attachment": ATTACHMENT, "limits_A_B": [A, B],
        "extra_annual_premium_B": PREMIUM,
        "columns": ["loss", "p", "recovery_A", "recovery_B", "D", "pD"],
        "rows": rows, "mean_loss": loss, "mean_recovery_A": a,
        "mean_recovery_B": b, "mean_D": d, "mean_cost_B_minus_A": delta,
        "mean_saving_B_in_KRW": int(-delta * UNIT),
    }


def interval(center, scale):
    return [(center - HALF_WIDTH) * scale, (center + HALF_WIDTH) * scale]


def estimation(table):
    # Check squared amplitudes, avoiding rounded square roots.
    success = [F(r[4], LIMIT) for r in table["rows"]]
    assert success == [0, 0, F(1, 2), 1]
    joint = [[p * (1 - q), p * q] for p, q in zip(BASE, success)]
    assert sum(zero + one for zero, one in joint) == 1
    center = sum(one for _, one in joint)
    assert center == table["mean_D"] / LIMIT == F("0.060")
    # Negative control. Using D/40 as the amplitude would square it again.
    wrong = sum(p * q**2 for p, q in zip(BASE, success))
    assert wrong == F("0.040") and wrong * LIMIT < PREMIUM
    direct = interval(center, LIMIT)
    assert interval(center, 1) == [F("0.057"), F("0.063")]
    assert direct == [F("2.28"), F("2.52")] and direct[0] > PREMIUM
    a = interval(table["mean_recovery_A"] / A, A)
    b = interval(table["mean_recovery_B"] / B, B)
    separate = [b[0] - a[1], b[1] - a[0]]
    assert separate == [F("1.92"), F("2.88")]
    assert separate[0] < PREMIUM < separate[1]
    assert (separate[1] - separate[0]) / 2 == HALF_WIDTH * (A + B) == F("0.48")
    assert (direct[1] - direct[0]) / 2 == HALF_WIDTH * LIMIT == F("0.12")
    # The two marginal miss events may be disjoint. No independence assumed.
    joint_lower_bound = 1 - 2 * (1 - COVERAGE)
    assert joint_lower_bound == F("0.90")
    return {
        "scale_D": LIMIT, "conditional_p_one": success,
        "joint_p_zero_one_by_scenario": joint, "p_one": center,
        "assumed_normalized_half_width": HALF_WIDTH,
        "assumed_marginal_coverage": COVERAGE,
        "normalized_interval_D": interval(center, 1), "interval_D": direct,
        "interval_A": a, "interval_B": b, "interval_B_minus_A": separate,
        "half_width_direct": HALF_WIDTH * LIMIT,
        "half_width_separate_worst_case": HALF_WIDTH * (A + B),
        "simultaneous_coverage_lower_bound": joint_lower_bound,
        "wrong_p_one_if_D_over_scale_were_amplitude": wrong,
    }


def sensitivity(table):
    """Move mass only from loss 180 to loss 20. Recenter on each exact mean."""
    initial = table["mean_D"]
    tie = (initial - PREMIUM) / LIMIT
    assert tie == F("0.005")
    assert (tie - HALF_WIDTH, tie + HALF_WIDTH) == (F("0.002"), F("0.008"))
    cases = []
    # The grid includes both interval contact points and the exact tie.
    for bp in range(201):
        shift = F(bp, 10_000)
        p = (BASE[0] + shift, BASE[1], BASE[2], BASE[3] - shift)
        assert sum(p) == 1 and min(p) >= 0
        d = sum(w * added(x) for w, x in zip(p, LOSSES))
        assert d == initial - LIMIT * shift
        costs = [extra + sum(w * (x - recovery(x, cap)) for w, x in zip(p, LOSSES))
                 for cap, extra in ((A, 0), (B, PREMIUM))]
        assert costs[1] - costs[0] == PREMIUM - d
        exact = "B" if costs[1] < costs[0] else "A" if costs[1] > costs[0] else "tie"
        assert exact == ("B" if shift < tie else "A" if shift > tie else "tie")
        a = d / LIMIT
        lo, hi = interval(a, LIMIT)
        choice = "B" if lo > PREMIUM else "A" if hi < PREMIUM else "unresolved"
        assert choice == ("B" if bp < 20 else "A" if bp > 80 else "unresolved")
        if bp == 20:
            assert [p[-1], d, lo, hi] == list(map(F, ("0.018", "2.32", "2.20", "2.44")))
        if bp == 25:
            assert p == tuple(map(F, ("0.7025", "0.20", "0.08", "0.0175")))
            assert a == F("0.0575") and interval(a, 1) == [F("0.0545"), F("0.0605")]
            assert [d, lo, hi] == list(map(F, ("2.30", "2.18", "2.42")))
            assert (d - PREMIUM) * UNIT == 10_000_000
        if bp == 50:
            assert p[-1] == F("0.015") and d == PREMIUM
        if bp in (0, 20, 25, 50, 80, 81, 200):
            cases.append({
                "shift_percentage_points": 100 * shift, "probabilities": p,
                "mean_D": d, "mean_cost_B_minus_A": PREMIUM - d,
                "exact_choice": exact, "p_one": a, "normalized_interval": interval(a, 1),
                "interval_D": [lo, hi], "strict_interval_choice": choice,
            })
    return {
        "assumptions": "Transfer probability from loss 180 to 20. Recenter each hypothetical interval at the new exact mean with the same normalized half-width.",
        "grid_points_checked": 201, "step_percentage_points": F("0.01"),
        "tie_shift_percentage_points": 100 * tie,
        "tie_probability_loss_180": BASE[-1] - tie, "cases": cases,
    }


def timing():
    fixed, calls, per_call = 600, 400, 2
    deadline, classical = 1500, 40
    direct = fixed + calls * per_call
    separate = 2 * direct
    assert classical < direct == 1400 < deadline < separate == 2800
    return {
        "fixed_per_estimate": fixed, "calls_per_estimate": calls,
        "per_call": per_call, "direct": direct, "two_serial_including_setup_twice": separate,
        "deadline": deadline, "exact_classical": classical, "choice": "exact classical",
    }


def check_appendix(page, cases):
    """Compare the displayed probabilities, recoveries, bounds and savings."""
    words = page.get_text("words")
    ranges = (40, 180, 300, 440, 555)
    for i, case in enumerate(cases[:4]):
        line = sorted(w for w in words if abs(w[1] - (191 + 21 * i)) < 1)
        cells = ["".join(w[4] for w in line if x <= w[0] < stop)
                 for x, stop in zip(ranges, ranges[1:])]
        tail, mean, bounds, savings = cells
        assert tail.endswith("%") and F(tail[:-1]) / 100 == case["probabilities"][-1]
        assert mean.endswith("억원") and F(mean[:-2]) == case["mean_D"]
        assert bounds.startswith("[") and bounds.endswith("]억원")
        assert list(map(F, bounds[1:-3].split(","))) == case["interval_D"]
        if savings == "0원":
            amount = 0
        else:
            assert savings.endswith("만원")
            amount = 10_000 * int(savings[:-2].replace(",", ""))
        assert amount == -UNIT * case["mean_cost_B_minus_A"]
    print("Verified all 16 cells of the public sensitivity table.")


def check_pdf(path, rows, cases):
    """Test the labeled paths against the contracts and locate every table cell."""
    import pymupdf

    with pymupdf.open(path) as doc:
        assert len(doc) in (3, 4)
        if len(doc) == 4:
            check_appendix(doc[3], cases)
        figure, table = doc[0], doc[1]
        words = figure.get_text("words")
        lines = figure.get_drawings()
        ticks = sorted(d["rect"].x0 for d in lines if d["rect"].height == 4
                       and d["rect"].width == 0)
        grid = sorted((d["rect"].y0 for d in lines if d["rect"].width == 405
                       and d["rect"].height == 0), reverse=True)
        xs, ys = {}, {}
        for x in ticks:
            label, = [w[4] for w in words if w[4].isdigit() and abs(w[0] - x) < 9
                      and 0 < w[1] - grid[0] < 10]
            xs[int(label)] = x
        for y in grid:
            label, = [w[4] for w in words if w[4].isdigit() and w[0] < ticks[0] - 10
                      and abs((w[1] + w[3]) / 2 - y) < 4]
            ys[int(label)] = y
        assert list(xs) == [0, 40, 100, 140, 180] and list(ys) == [0, 60, 100]
        x_scale = (xs[180] - xs[0]) / 180
        y_scale = (ys[0] - ys[100]) / 100
        for x, pos in xs.items():
            assert abs(pos - xs[0] - x_scale * x) < 0.001
        for y, pos in ys.items():
            assert abs(pos - ys[0] + y_scale * y) < 0.001
        legend = "".join(figure.get_text().split())
        assert all(s in legend for s in ("실선A·점선B", "회수액(억원)", "연간총손실L(억원)"))
        paths = [d for d in lines if len(d["items"]) == 4]
        assert len(paths) == 2
        caps = []
        for d in paths:
            cap = {"[] 0": A, "[ 5 3 ] 0": B}[d["dashes"]]
            caps.append(cap)
            for (op, start, end), left, right in zip(d["items"], xs, list(xs)[1:]):
                assert op == "l"
                for point, loss in ((start, left), (end, right)):
                    assert abs(point.x - xs[loss]) < 0.001
                    assert abs(point.y - ys[recovery(loss, cap)]) < 0.001
                for loss in LOSSES:
                    if left <= loss <= right:
                        y = start.y + (end.y - start.y) * (loss - left) / (right - left)
                        assert abs((ys[0] - y) / y_scale - recovery(loss, cap)) < 0.001
        assert sorted(caps) == [A, B]

        words = table.get_text("words")
        header = ["손실L", "확률", "A회수액", "B회수액", "차이D", "확률×D"]
        columns = [53, 135, 209, 300, 394, 465, 555]
        for i in range(5):
            line = sorted(w for w in words if abs(w[1] - (266.8 + 28 * i)) < 1)
            cells = ["".join(w[4] for w in line if x - 1 <= w[0] < stop - 1)
                     for x, stop in zip(columns, columns[1:])]
            if i == 0:
                assert cells == header
            else:
                assert list(map(F, cells)) == rows[i - 1]
    print("Checked figure scales, legend, both paths, six headers and 24 numeric cells.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to keep checks active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Verify Figure 1 and tables on page 2 and, if present, page 4.")
    args = parser.parse_args()
    table = scenario_table()
    output = {
        "issue_date": "2026-12-18", "editorial_evidence_date": "2026-12-20",
        "scope": "Synthetic exercise. Exact classical sums. The centers, interval widths, nominal coverage and costs are assumptions. No QPU run or circuit simulation.",
        "monetary_unit_KRW": UNIT, "annual_contracts": table,
        "estimation": estimation(table), "sensitivity": sensitivity(table),
        "timing_ms": timing(),
    }
    if args.pdf:
        check_pdf(args.pdf, table["rows"], output["sensitivity"]["cases"])
    text = json.dumps(output, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(text, encoding="utf-8")
    print("Verified expected costs, encoding, interval comparisons, tail shifts and timing.")
