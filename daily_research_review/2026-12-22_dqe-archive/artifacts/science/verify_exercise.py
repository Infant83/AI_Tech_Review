#!/usr/bin/env python3
"""Recalculate the 22 December 2026 dispatch exercise.

python3 verify_exercise.py regenerates calculations.json using the standard
library. Add --pdf FILE to check the diagram, costs and formula with PyMuPDF.
Costs are in units of KRW 10,000. The two clocks use minutes and milliseconds.
All decisions use exact arithmetic. Only reported approximations use floats.
"""
import argparse
import json
from fractions import Fraction as F
from itertools import combinations, permutations, product
from pathlib import Path

COST = ((2, 3, 9), (2, 6, 8), (9, 4, 2))
WINDOWS = {"A2": (2, 6), "B1": (4, 8)}  # half-open intervals in minutes
RATE, PENALTY = 2, 11
INDEX = range(3)
CELLS = tuple(product(INDEX, repeat=2))
LABELS = tuple("ABC"[i] + str(j + 1) for i, j in CELLS)
SHARED, EXACT, MAP, QUEUE, READ, DEADLINE = 100, 50, 250, 450, 2, 1000
P, TARGET, ALPHA = F(1, 50), F(19, 20), F(1, 20)


def dispatch():
    (a, b), (c, d) = WINDOWS.values()
    start, end = max(a, c), min(b, d)
    minutes = max(0, end - start)
    assert (start, end, minutes) == (4, 6, 2)
    costs = {}
    for routes in permutations(INDEX):
        key = "".join(str(j + 1) for j in routes)
        base = sum(COST[i][j] for i, j in enumerate(routes))
        overlap = minutes if routes[:2] == (1, 0) else 0
        costs[key] = {"base": base, "overlap_min": overlap, "total": base + RATE * overlap}
    assert [v["base"] for v in costs.values()] == [10, 14, 7, 20, 15, 24]
    assert [v["total"] for v in costs.values()] == [10, 14, 11, 20, 15, 24]
    # Only 213 has a nonzero slope. Compare it to the best constant alternative.
    alternative = min(v["base"] for v in costs.values() if not v["overlap_min"])
    tie = F(alternative - costs["213"]["base"], minutes)

    def best(rate):
        total = {k: v["base"] + rate * v["overlap_min"] for k, v in costs.items()}
        return [k for k, value in total.items() if value == min(total.values())]

    assert tie == F(3, 2) and best(tie) == ["123", "213"]
    assert best(0) == ["213"] and best(RATE) == ["123"]
    # Each group uses each vehicle-route cell once. Any additive table gives
    # equal sums. A joint fee charged only to 213 breaks this identity.
    groups = (("123", "231", "312"), ("132", "213", "321"))
    for group in groups:
        assert sorted((i, int(j) - 1) for k in group for i, j in enumerate(k)) == list(CELLS)
    sums = {field: [sum(costs[k][field] for k in g) for g in groups] for field in ("base", "total")}
    assert sums == {"base": [45, 45], "total": [45, 49]}
    return {"cost_matrix": COST, "gate_windows_min": WINDOWS, "intersection_min": [start, end],
            "rate_per_min": RATE, "dispatches": costs, "best_without_fee": best(0),
            "best_with_fee": best(RATE), "tie_rate_per_min": tie, "joint_best": best(tie),
            "cell_covering_groups": groups, "group_sums": sums}


def qubo(plan):
    # Expand six squared constraints with x² = x and keep the constant.
    blocks = [tuple(range(3*i, 3*i + 3)) for i in INDEX] + [tuple(range(j, 9, 3)) for j in INDEX]
    linear = [COST[i][j] - 2 * PENALTY for i, j in CELLS]
    offset = len(blocks) * PENALTY
    edges = {pair: 2 * PENALTY for block in blocks for pair in combinations(block, 2)}
    gate = tuple(LABELS.index(k) for k in WINDOWS)
    assert len(edges) == 18 and gate not in edges
    fee = RATE * plan["dispatches"]["213"]["overlap_min"]
    edges[gate] = fee
    assert len(edges) == 19 and fee == 4
    # The linear alternative uses z = a AND b. The inequalities leave only ab.
    for a, b in product((0, 1), repeat=2):
        assert [z for z in (0, 1) if a + b - 1 <= z <= min(a, b)] == [a * b]

    valid, invalid = {}, []
    for x in product((0, 1), repeat=9):
        expanded = offset + sum(h * v for h, v in zip(linear, x))
        expanded += sum(w * x[i] * x[j] for (i, j), w in edges.items())
        rows = [x[i:i + 3] for i in (0, 3, 6)]
        violations = sum((sum(r) - 1)**2 for r in rows + list(zip(*rows)))
        assert violations % 2 == 0
        base = sum(row[j] * costs[j] for row, costs in zip(rows, COST) for j in INDEX)
        cost = base + fee * rows[0][1] * rows[1][0]
        assert cost >= 0 and expanded == cost + PENALTY * violations
        if violations:
            invalid.append((cost, violations, "".join(map(str, x))))
        else:
            key = "".join(str(row.index(1) + 1) for row in rows)
            valid[key] = expanded
    assert valid == {k: v["total"] for k, v in plan["dispatches"].items()}
    assert len(valid) == 6 and len(invalid) == 506
    optimum = min(valid.values())
    lowest_bad = min(c + PENALTY * v for c, v, _ in invalid)
    assert optimum == 10 < PENALTY < lowest_bad == 26
    assert min(v for _, v, _ in invalid) == 2
    # Every infeasible string must cost strictly more than the optimum.
    cutoff = max(F(optimum - c, v) for c, v, _ in invalid)
    tied = [bits for c, v, bits in invalid if c + cutoff * v == optimum]
    assert cutoff == 3 and tied == ["000100001", "100000001"]
    assert min(c + 4 * v for c, v, _ in invalid) > optimum
    return {"bit_order": LABELS, "penalty": PENALTY, "offset": offset, "linear": linear,
            "quadratic_unordered_pairs": len(edges),
            "quadratic": {LABELS[i] + " " + LABELS[j]: w for (i, j), w in sorted(edges.items())},
            "bitstrings": len(valid) + len(invalid), "feasible": len(valid),
            "minimum_infeasible_residual": 2, "minimum_infeasible_energy": lowest_bad,
            "minimum_energy": optimum, "minimizers": [k for k, e in valid.items() if e == optimum],
            "strict_penalty_must_exceed": cutoff, "infeasible_ties_at_cutoff": tied}


def timing():
    fixed = SHARED + MAP + QUEUE
    cap = (DEADLINE - fixed) // READ
    assert SHARED + EXACT == 150 and fixed == 800 and cap == 100
    # All n reads fit. Success means at least one feasible optimum among them.
    def success(n, p=P):
        return 1 - (1 - p)**n

    n = next(k for k in range(1, 1000) if success(k) >= TARGET)
    assert n == 149 and success(cap) < success(n - 1) < TARGET < success(n)
    limit = DEADLINE - n * READ
    assert fixed + n * READ == 1098 and limit == 702
    assert (DEADLINE - limit - 1) // READ == n - 1
    # Exact integer-power comparisons bracket the per-read threshold.
    assert success(cap, F("0.0295130496")) < TARGET < success(cap, F("0.0295130497"))
    low, high = F("0.0295"), F("0.0296")
    assert success(cap, low) < TARGET < success(cap, high)
    return {"common_ms": SHARED, "exact_total_ms": SHARED + EXACT, "annealer_fixed_ms": fixed,
            "mapping_ms": MAP, "transfer_wait_setup_ms": QUEUE, "per_read_ms": READ,
            "deadline_ms": DEADLINE, "per_read_success": P, "target": TARGET,
            "reads_by_deadline": cap, "minimum_reads": n, "total_ms_for_minimum_reads": fixed + n * READ,
            "fixed_ms_limit_at_current_p": limit, "fixed_ms_reduction": fixed - limit,
            "iid_read_success_by_count": {str(k): success(k) for k in (cap, n - 1, n)},
            "per_read_threshold_at_100_approx": 1 - float(1 - TARGET)**(1 / cap),
            "success_at_100_by_per_read_probability": {"0.0295": success(cap, low),
                                                        "0.0296": success(cap, high)}}


def validation():
    # Separate hypothetical experiment. Each trial includes the entire dispatch.
    # For n/n successes the one-sided exact lower limit L satisfies L**n = alpha.
    n = next(k for k in range(1, 1000) if TARGET**k <= ALPHA)
    assert n == 59 and TARGET**59 < ALPHA < TARGET**58
    assert F("0.95049239")**n < ALPHA < F("0.95049240")**n
    # One failure at the same fixed n would fail the criterion.
    tail = TARGET**n + n * (1 - TARGET) * TARGET**(n - 1)
    assert tail > ALPHA
    return {"scope": "Hypothetical fixed-size independent runs with a common success probability. "
                     "A verified optimal feasible dispatch must be returned by the deadline.",
            "one_sided_confidence": 1 - ALPHA, "required_lower_limit": TARGET,
            "minimum_all_success_run_count": n,
            "lower_limit_approx": {f"{k}/{k}": float(ALPHA)**(1 / k) for k in (n - 1, n)},
            "tail_at_target": {"58/58": TARGET**58, "59/59": TARGET**59, "at_least_58/59": tail}}


def check_pdf(path, plan):
    """Check original diagram geometry and both tables without rasterizing."""
    import pymupdf

    def row(page, y):
        return [w[4] for w in sorted(page.get_text("words")) if abs(w[1] - y) < 1]

    with pymupdf.open(path) as pdf:
        assert len(pdf) in (2, 3)
        problem, answer = pdf[0], pdf[1]
        assert "".join(row(problem, 162)) == "차량/노선1번2번3번"
        for i, costs in enumerate(COST):
            assert row(problem, 187.8 + i * 25.8) == ["ABC"[i], *map(str, costs)]
        paths = problem.get_drawings()
        ticks = sorted(d["rect"].x0 for d in paths if d["rect"].width == 0
                       and d["rect"].y0 == 302 and d["rect"].y1 == 357)
        assert ticks == list(range(140, 481, 68))
        words = problem.get_text("words")
        for i, x in enumerate(ticks):
            assert [w[4] for w in words if abs((w[0]+w[2])/2 - x) < 3
                    and abs(w[1] - 284) < 1] == [str(2*i)]
        assert row(problem, 284)[-1] == "분"
        for i, (name, (lo, hi)) in enumerate(WINDOWS.items()):
            y = 308 + 25*i
            assert "".join(row(problem, y - 2)) == "→".join(name)
            bar, = [d["rect"] for d in paths if d["rect"].y0 == y and d["type"] == "f"]
            assert (bar.x0, bar.x1) == (ticks[lo//2], ticks[hi//2])
        costs = plan["dispatches"]
        assert row(answer, 165.9) == ["배차", *costs]
        for field, y in (("base", 191.7), ("total", 234.6)):
            assert list(map(int, row(answer, y)[1:])) == [v[field] for v in costs.values()]
        s = "".join(answer.get_text().split()).replace("₂", "2").replace("₁", "1")
        if len(pdf) == 2:  # Original subscripts use two private-use code points.
            s = s.replace("\uf6b3", "2").replace("\uf6b2", "1")
        assert "E=Σijcijxij+4xA2xB1+11[Σi(Ri−1)²+Σj(Cj−1)²]" in s
        if len(pdf) == 3:
            page = pdf[2]
            assert "xA₂ xB₁" in answer.get_text()
            threshold = timing()["per_read_threshold_at_100_approx"]
            assert "p ≥ 1 − 0.05^(1/100)" in page.get_text()
            assert f"{100 * threshold:.6f}%" in page.get_text()
            scenarios = [(800, P), (800, F("0.0295")), (800, F("0.0296")), (704, P), (702, P)]
            for i, (ms, p) in enumerate(scenarios):
                n = (DEADLINE - ms) // READ
                chance = 1 - (1 - p)**n
                assert row(page, 234.82 + 21 * i) == [
                    f"{ms / 1000:.3f}초", f"{float(p * 100):.2f}%", f"{n}회",
                    f"{float(chance * 100):.4f}%", "충족" if chance >= TARGET else "미달"]
            print("Verified the per-read threshold and all five scenarios on the appendix page.")
    print("Verified both cost tables, gate labels, tick and bar coordinates, and penalized objective.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to keep checks enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check the exercise PDF with PyMuPDF.")
    args = parser.parse_args()
    plan = dispatch()
    result = {"issue_date": "2026-12-22", "editorial_evidence_date": "2026-12-22",
              "scope": "Synthetic data. Classical enumeration and probability calculations. "
                       "No solver benchmark, QPU run or observed dispatches.",
              "cost_unit_KRW": 10000, "dispatch": plan, "qubo": qubo(plan),
              "serial_timing": timing(), "end_to_end_validation": validation()}
    if args.pdf:
        check_pdf(args.pdf, plan)
    output = json.dumps(result, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(output, encoding="utf-8")
    print("Verified six dispatches, 512 binary states, two timing thresholds and exact validation limits.")
