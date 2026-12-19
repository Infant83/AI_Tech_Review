#!/usr/bin/env python3
"""Verify the 16 December 2026 double-patterning exercise.

Run python3 verify_exercise.py to regenerate calculations.json. Only the
optional --pdf FILE check requires PyMuPDF. Decisions use integers and
fractions. Probabilities in the output are rounded for display.
"""
import argparse
import json
from fractions import Fraction as F
from itertools import product
from math import comb, dist
from pathlib import Path

NODES = "ABCD"
WEIGHTS = {"AB": 7, "AC": 2, "BC": 4, "AD": 3, "BD": 6}  # minutes
REGIONS, P, TARGET = 100, F(1, 2), F(99, 100)
DEADLINE, CLASSICAL, FIXED = 8500, 8000, 3000  # milliseconds per batch
REGION, READ = 20, 3  # milliseconds per region and per read, respectively


def mask_assignment():
    # Each edge occurs once. Off-diagonal QUBO coefficients below multiply
    # x_i x_j in an upper triangular matrix. The offset restores minutes.
    offset = sum(WEIGHTS.values())
    linear = {i: -sum(w for edge, w in WEIGHTS.items() if i in edge) for i in NODES}
    quadratic = {edge: 2 * w for edge, w in WEIGHTS.items()}
    assert offset == 22 and list(linear.values()) == [-12, -17, -6, -9]
    rows = {}
    for bits in product((0, 1), repeat=4):
        x = dict(zip(NODES, bits))
        spin = {i: 2 * x[i] - 1 for i in NODES}
        same = [e for e in WEIGHTS if x[e[0]] == x[e[1]]]
        minutes = sum(WEIGHTS[e] for e in same)
        cut = sum(w for (i, j), w in WEIGHTS.items() if x[i] != x[j])
        qubo = (offset + sum(a * x[i] for i, a in linear.items())
                + sum(b * x[i] * x[j] for (i, j), b in quadratic.items()))
        ising = sum(F(w, 2) * (1 + spin[i] * spin[j]) for (i, j), w in WEIGHTS.items())
        assert minutes == qubo == ising == offset - cut
        rows["".join(map(str, bits))] = {"repairs": same, "minutes": minutes}

    for bits, score in rows.items():
        assert rows["".join(str(1 - int(b)) for b in bits)] == score
    reps = {k: v for k, v in rows.items() if k[0] == "0"}
    assert len(rows) == 16 and len(reps) == 8
    time_min = min(v["minutes"] for v in rows.values())
    count_min = min(len(v["repairs"]) for v in rows.values())
    fastest = [k for k, v in rows.items() if v["minutes"] == time_min]
    fewest = [k for k, v in rows.items() if len(v["repairs"]) == count_min]
    assert fastest == ["0100", "1011"] and time_min == 5
    assert fewest == ["0011", "1100"] and count_min == 1
    assert reps["0100"]["repairs"] == ["AC", "AD"]
    assert reps["0011"]["repairs"] == ["AB"]

    # No CD edge. With A and B apart the two remaining choices are independent.
    apart = min(WEIGHTS["AC"], WEIGHTS["BC"]) + min(WEIGHTS["AD"], WEIGHTS["BD"])
    together = WEIGHTS["AB"]
    assert apart == min(v["minutes"] for k, v in reps.items() if k[1] == "1")
    assert together == min(v["minutes"] for k, v in reps.items() if k[1] == "0")
    # Sensitivity check. Vary only the cost of repairing AB.
    for w, expected in [(4, ["0011"]), (5, ["0011", "0100"]), (6, ["0100"])]:
        costs = {k: sum(w if e == "AB" else WEIGHTS[e] for e in v["repairs"])
                 for k, v in reps.items()}
        assert [k for k, cost in costs.items() if cost == min(costs.values())] == expected
    return {
        "edge_minutes": WEIGHTS, "bit_order": NODES,
        "qubo": {"offset": offset, "linear": linear, "upper_triangle": quadratic},
        "assignments_checked": len(rows), "representatives_A_zero": reps,
        "AB_same_min_minutes": together, "AB_different_min_minutes": apart,
        "minimum_count": count_min, "minimum_count_assignments": fewest,
        "minimum_minutes": time_min, "minimum_time_assignments": fastest,
        "minutes_saved": together - apart, "maximum_weighted_cut": offset - time_min,
        "AB_minutes_at_tie_with_other_weights_fixed": apart,
    }


def success(n, p=P):
    """Every region has at least one optimal sample among n independent reads."""
    return (1 - (1 - p)**n)**REGIONS


def elapsed(n):
    return FIXED + REGIONS * (REGION + n * READ)


def batch():
    n = 1
    while success(n) < TARGET:
        n += 1
    bound_n = 1
    while REGIONS * (1 - P)**bound_n > 1 - TARGET:
        bound_n += 1
    cap = (DEADLINE - FIXED - REGIONS * REGION) // (REGIONS * READ)
    assert n == bound_n == 14 and cap == 11
    assert elapsed(cap) == 8300 <= DEADLINE < elapsed(cap + 1) == 8600
    assert success(cap) < success(13) < TARGET <= success(14)
    assert [round(100 * success(k), 2) for k in (11, 13, 14)] == [
        F("95.23"), F("98.79"), F("99.39")]

    cases = []
    for k in range(cap, n + 1):
        miss = (1 - P)**k
        bound = REGIONS * miss
        # Independent regions. Inclusion-exclusion counts batches with
        # at least one miss. Its first term alone is the union bound.
        fail = sum((-1)**(j + 1) * comb(REGIONS, j) * miss**j
                   for j in range(1, REGIONS + 1))
        assert 1 - fail == success(k) and fail <= bound
        cases.append({
            "reads_per_region": k, "total_reads": k * REGIONS,
            "region_failure": str(miss), "batch_failure_upper_bound": bound,
            "batch_success": 1 - fail, "elapsed_ms": elapsed(k),
            "within_deadline": elapsed(k) <= DEADLINE,
            "meets_probability": success(k) >= TARGET,
        })

    variable = elapsed(n) - FIXED
    assert variable == 6200 and elapsed(n) == 9200 > DEADLINE >= CLASSICAL
    assert DEADLINE - variable == 2300 and CLASSICAL - variable == 1800
    # With the original times fixed, bracket the required per-read hit
    # probability on a grid with spacing of 0.01 percentage point.
    lo, hi = F("0.5669"), F("0.5670")
    assert success(cap, lo) < TARGET <= success(cap, hi)
    return {
        "serial_regions": REGIONS, "equal_reads_per_region": True,
        "per_read_probability": P, "batch_target": TARGET,
        "deadline_ms": DEADLINE, "exact_classical_ms": CLASSICAL,
        "fixed_ms": FIXED, "per_region_ms": REGION, "per_read_ms": READ,
        "minimum_uniform_reads_per_region": n, "sufficient_by_union_bound": bound_n,
        "maximum_uniform_reads_per_region_by_deadline": cap, "cases": cases,
        "required_reads_variable_ms": variable,
        "deadline_fixed_ms_inclusive": DEADLINE - variable,
        "faster_than_classical_fixed_ms_exclusive": CLASSICAL - variable,
        "chosen_method": "exact classical",
        "retest_at_deadline_cap": {
            "minimum_p_formula": "1 - (1 - target^(1 / regions))^(1 / cap)",
            "adjacent_grid_tests": [{"p": p, "batch_success": success(cap, p)}
                                    for p in (lo, hi)],
        },
    }


def check_pdf(path, data):
    """Recover the graph and cost labels from the PDF and test the two bar lengths."""
    import fitz

    def center(r):
        return (r[0] + r[2]) / 2, (r[1] + r[3]) / 2

    with fitz.open(path) as doc:
        lines, bars = (page.get_drawings() for page in (doc[0], doc[1]))
        words = [w for w in doc[0].get_text("words") if 260 < w[1] < 400 and w[0] < 355]
        nodes = {}
        for d in lines:
            if d["items"][0][0] == "c":
                r = d["rect"]
                label, = [w[4] for w in words if r.contains(fitz.Point(center(w)))]
                nodes[center(r)] = label
        assert sorted(nodes.values()) == list(NODES)
        weights = [w for w in words if w[4].isdigit()]
        edges = {}
        for d in lines:
            if d["type"] == "s" and 260 < d["rect"].y0 < 400:
                (op, start, end), = d["items"]
                assert op == "l"
                edge = "".join(sorted((nodes[tuple(start)], nodes[tuple(end)])))
                midpoint = center(d["rect"])
                label, = [w for w in weights if dist(center(w), midpoint) < 22]
                assert edge not in edges
                edges[edge] = int(label[4])
        assert len(weights) == len(edges) == 5 and edges == WEIGHTS

        bars = sorted((d["rect"] for d in bars if 370 < d["rect"].y0 < 475),
                      key=lambda r: r.y0)
        assert len(bars) == 2 and bars[0].x0 == bars[1].x0
        for r, relation, cost, pairs in (
                (bars[0], "=", data["AB_same_min_minutes"], "AB"),
                (bars[1], "≠", data["AB_different_min_minutes"], "AC,AD")):
            row = [w for w in doc[1].get_text("words") if abs(center(w)[1] - r.y0) < 10]
            label = "".join(w[4] for w in sorted(row))
            assert label == f"A{relation}B{cost}분({pairs})", label
            assert r.height == 0 and r.width == 39 * cost
    print("Verified four nodes, five labeled edges and two labeled bar lengths.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to retain all assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Check the two figures using PyMuPDF.")
    args = parser.parse_args()
    result = {
        "issue_date": "2026-12-16", "editorial_evidence_date": "2026-12-19",
        "scope": "Synthetic inputs. Exact enumeration and arithmetic. No device, simulation or design rule check.",
        "assignment": mask_assignment(), "batch": batch(),
    }
    if args.pdf:
        check_pdf(args.pdf, result["assignment"])
    text = json.dumps(result, indent=2, default=float, allow_nan=False) + "\n"
    Path(__file__).with_name("calculations.json").write_text(text, encoding="utf-8")
    print("Verified assignments, QUBO and Ising costs, batch reliability and timing.")
