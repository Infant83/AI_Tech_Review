#!/usr/bin/env python3
"""Recheck the wind bidding exercise and the separate pairing experiment.

python3 verify_exercise.py writes calculations.json using the standard library.
Add --pdf FILE to verify the PDF's diagram, numerical inputs and solution with
PyMuPDF. Values are in MWh, thousands of won and milliseconds unless labeled.
"""
import argparse
import json
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import asin, comb, pi, sin, sqrt
from pathlib import Path

# Each tuple contains probability, generation, shortfall purchase price.
ROWS = ((F(1, 10), 2, 180), (F(2, 10), 4, 80), (F(3, 10), 6, 80), (F(4, 10), 8, 80))
BIDS = (4, 6)
SALE, SURPLUS = 60, 40
TOLERANCE, REQUIRED, ASSUMED = F("0.0062"), F("0.95"), F("0.96")
RUNS, M = 7, 512
CLASSICAL, OTHER, PER_ITERATION, DEADLINE = 60, 1200, 1, 4000


def settlement(b, x, c):
    amount = SALE*b + SURPLUS*max(0, x-b) - c*max(0, b-x)
    # Relative to a perfectly matched commitment, pay only the imbalance spread.
    assert amount == SALE*x - (SALE-SURPLUS)*max(0, x-b) - (c-SALE)*max(0, b-x)
    return amount


def marginal(rows, index):
    out = defaultdict(F)
    for row in rows:
        out[row[index]] += row[0]
    return dict(out)


def evaluate(rows):
    assert all(p >= 0 for p, _, _ in rows) and sum(p for p, _, _ in rows) == 1
    values = []
    for p, x, c in rows:
        s4, s6 = (settlement(b, x, c) for b in BIDS)
        assert x <= 4 or x >= 6  # The four generation values avoid the middle interval.
        d = s6-s4
        assert d == 2*(SALE-(c if x <= 4 else SURPLUS))
        values.append((p, x, c, s4, s6, d))
    totals = [sum(r[0]*r[i] for r in values) for i in (3, 4, 5)]
    assert totals[2] == totals[1]-totals[0]
    average_c = sum(p*c for p, _, c in rows)
    low = sum(p for p, x, _ in rows if x <= 4)
    conditional_c = sum(p*c for p, x, c in rows if x <= 4)/low
    assert totals[2] == 2*(SALE - low*conditional_c - (1-low)*SURPLUS)
    return {"rows": values, "E4": totals[0], "E6": totals[1], "D": totals[2],
            "price_mean": average_c, "price_mean_given_x_le_4": conditional_c}


def bids():
    base = evaluate(ROWS)
    assert [r[5] for r in base["rows"]] == [-240, -40, 40, 40]
    assert (base["E4"], base["E6"], base["D"]) == (292, 288, -4)
    assert base["price_mean_given_x_le_4"] == F(340, 3)
    mean = base["price_mean"]
    flat = evaluate([(p, x, mean) for p, x, c in ROWS])
    assert (mean, flat["E4"], flat["E6"], flat["D"]) == (90, 310, 320, 10)

    # Additional editorial experiment. Exchange the prices of two equal masses.
    (q, x0, high), *mid, (last, x1, low) = ROWS
    swapped = ((q, x0, low), *mid, (q, x1, high), (last-q, x1, low))
    assert all(marginal(ROWS, i) == marginal(swapped, i) for i in (1, 2))
    assert marginal(ROWS, 2) != marginal(flat["rows"], 2)
    changed = evaluate(swapped)
    assert (changed["price_mean"], changed["E4"], changed["E6"], changed["D"]) == (90, 312, 328, 16)
    assert changed["D"]-base["D"] == 2*q*(high-low) == 20

    # Task 2 changes probabilities while keeping each original (x, c) pair.
    slope = base["rows"][-1][5] - base["rows"][0][5]
    tie = -base["D"]/slope
    assert slope == 280 and 0 < tie == F(1, 70) < q
    for u in [0, tie/2, tie, (q+tie)/2, q]:
        shifted = evaluate(((q-u, x0, high), *mid, (last+u, x1, low)))
        assert shifted["D"] == base["D"]+slope*u
        assert (shifted["D"] > 0) == (u > tie)
        assert (shifted["D"] < 0) == (u < tie)
    return {"row_schema": ["probability", "MWh", "price", "S4", "S6", "d=S6-S4"],
            "paired": base, "fixed_mean_price": flat, "supplement_same_marginals": changed,
            "sensitivity": {"max_transfer": q, "slope": slope, "tie_transfer": tie,
                            "tie_percentage_points": tie*100}}


def atan_enclosure(q):
    # The first omitted term bounds the alternating series for atan(1/q).
    terms = [F((-1)**k, (2*k+1)*q**(2*k+1)) for k in range(17)]
    return sum(terms[:-1]), sum(terms)


def majority(p):
    value = sum(comb(7, j)*p**j*(1-p)**(7-j) for j in range(4, 8))
    # Verify the same sufficient event by enumerating all 128 success strings.
    check = sum(p**sum(bits)*(1-p)**(7-sum(bits))
                for bits in product((0, 1), repeat=7) if sum(bits) >= 4)
    assert value == check
    return value


def estimate(base):
    d = [r[-1] for r in base["rows"]]
    lo, width = min(d), max(d)-min(d)
    z = [F(y-lo, width) for y in d]
    assert (lo, width) == (-240, 280) and z == [0, F(5, 7), 1, 1]
    a = sum(r[0]*v for r, v in zip(ROWS, z))
    assert a == F(59, 70) and width*a+lo == base["D"]
    # Independent check using the controlled R_y angle for each address.
    angles = [2*asin(sqrt(v)) for v in z]
    flag = sum(p*sin(angle/2)**2 for (p, _, _), angle in zip(ROWS, angles))
    assert abs(float(a)-flag) < 1e-14
    assert width*TOLERANCE == F(217, 125) < 2 < abs(base["D"])

    # Brassard et al., Theorem 12 (k=1) with 2 sqrt(a(1-a)) <= 1.
    # Machin's formula and alternating sums enclose pi by rational endpoints.
    l5, h5 = atan_enclosure(5)
    l239, h239 = atan_enclosure(239)
    lower, upper = 16*l5-4*h239, 16*h5-4*l239
    assert 3 < lower < upper < F(22, 7)
    worst = lambda x: x/M+(x/M)**2
    assert worst(upper) < worst(F(22, 7)) < TOLERANCE
    assert F("0.00617357270446") < worst(lower) < worst(upper) < F("0.00617357270447")
    one = 8/upper**2
    assert F("0.81056946913870") < one < 8/lower**2 < F("0.81056946913871")
    # Four hits in the target interval suffice for the median. This increasing
    # event is bounded below by independent trials at the common lower bound.
    assert RUNS == 7
    bound_min, bound_max = majority(one), majority(8/lower**2)
    assert REQUIRED < ASSUMED < F("0.97236205749511") < bound_min < bound_max < F("0.97236205749512")
    return {"z": z, "a": a, "D_scale": width, "D_offset": lo, "abs_a_tolerance": TOLERANCE,
            "D_error_limit": width*TOLERANCE, "D_error_limit_KRW": width*TOLERANCE*1000,
            "required_probability": REQUIRED, "stipulated_probability_floor": ASSUMED,
            "ideal_QAE": {"M": M, "k": 1, "single_error_ceiling_approx": round(worst(pi), 14),
                          "single_success_lower_bound_approx": round(float(one), 14),
                          "median_success_lower_bound_approx": round(float(bound_min), 14),
                          "event": "At least four of seven independent estimates are in range. "
                                   "This is sufficient for the median and gives a lower bound."}}


def timing():
    bits = M.bit_length()-1
    assert bits == 9 and 2**bits == M
    controlled = sum(2**j for j in range(bits))
    total = RUNS*controlled
    assert (controlled, total) == (511, 3577)
    elapsed = lambda t: OTHER + total*t
    limit = F(DEADLINE-OTHER, total)
    assert CLASSICAL < DEADLINE < elapsed(PER_ITERATION) == 4777
    assert elapsed(limit) == DEADLINE and limit == F(2800, 3577)
    assert elapsed(F("0.783")) == F("4000.791") > DEADLINE
    return {"phase_qubits": bits, "runs": RUNS, "controlled_Q_per_run": controlled,
            "controlled_Q_total": total, "per_iteration_ms": PER_ITERATION,
            "other_ms_across_all_runs": OTHER, "classical_ms": CLASSICAL,
            "ideal_QAE_ms": elapsed(PER_ITERATION), "deadline_ms": DEADLINE,
            "max_iteration_ms": limit, "max_iteration_ms_approx": round(float(limit), 12),
            "elapsed_at_0.783_ms": elapsed(F("0.783"))}


def check_pdf(path, base):
    import fitz
    with fitz.open(path) as doc:
        assert len(doc) == 2
        chart, solution = doc[0], doc[1]
        drawings = chart.get_drawings()
        bars = [d["rect"] for d in drawings if d["type"] == "f" and d["rect"].height == 11]
        lines = [d["rect"] for d in drawings if d["dashes"] == "[ 2 3 ] 0"]
        assert len(bars) == 4 and len(lines) == 2
        assert [tuple(line) for line in lines] == [(150+25*b, 199, 150+25*b, 328) for b in BIDS]
        for i, ((p, x, c, s4, s6, d), bar) in enumerate(zip(base["rows"], bars)):
            assert tuple(bar) == (150, 208+31*i, 150+25*x, 219+31*i)
            row = [w for w in chart.get_text("words") if abs(w[1]-(202+31*i)) < 1]
            assert [(w[0], w[4]) for w in row] == [(50, f"{int(100*p)}%"), (bar.x1+5, str(x)), (440, str(c))]
            cells = [int(w[4]) for w in solution.get_text("words") if abs(w[1]-(220+23.224*i)) < 1]
            assert cells == [x, s4, s6, d]
        for page, tokens in (
            (chart, ["4또는6MWh", "2천원이내", "성공확률95%이상", "4초안에",
                     "60천원", "40천원/MWh", "위험중립·전량체결", "0.0062", "0.06초",
                     "독립실행7회의중앙값", "511회", "반복당1ms", "1.2초", "96%이상"]),
            (solution, ["60b+40max(x−b,0)−cmax(b−x,0)", "−4천원", "292천원과288천원",
                        "90천원/MWh", "+10천원", "D(u)=−4+[40−(−240)]u", "1/70", "1.429%p",
                        "z=(d+240)/280", "0,5/7,1,1", "2arcsin(√z)", "236/280", "D=280a−240",
                        "280×0.0062=1.736천원", "1.2+7×511×0.001=4.777초",
                        "(4−1.2)/3577초", "0.783ms", "판정은분수값기준", "위상큐비트9개",
                        "π/512+(π/512)²<0.0062", "8/π²"])):
            text = "".join(page.get_text().split())
            # Legacy old-style numeral glyphs can appear in the private-use area.
            text = text.translate({0xF6B1+i: str(i) for i in range(10)})
            for token in tokens:
                assert token in text, token


def encode(value):
    if isinstance(value, F):
        return value.numerator if value.denominator == 1 else str(value)
    raise TypeError(type(value))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Please run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    args = parser.parse_args()
    results = bids()
    base = results["paired"]
    output = {"issue_date": "2026-12-28",
              "scope": "One synthetic hour, full acceptance, risk neutrality and no other costs. "
                       "All timings are assumptions. No hardware or market test.",
              "units": "Generation and bids in MWh, prices in thousand KRW/MWh, settlements in thousand KRW.",
              "numbers": "Exact fractions unless marked approximate.",
              "bids": results, "estimate": estimate(base), "timing": timing()}
    if args.pdf:
        check_pdf(args.pdf, base)
        print("Verified page 1 bars, bid markers and labels, page 2 table and numerical claims.")
    content = json.dumps(output, indent=2, ensure_ascii=False, default=encode, allow_nan=False)
    Path(__file__).with_name("calculations.json").write_text(content+"\n", encoding="utf-8")
    print("Verified settlement, both comparisons, transfer, ideal QAE bounds and timing.")
