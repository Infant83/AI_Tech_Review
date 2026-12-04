#!/usr/bin/env python3
"""Tiny exact classical audit of the December 4 educational power-flow DQE.

No MATPOWER, AC-flow solver, HHL circuit, simulator, QPU or device timing is run.
"""

from fractions import Fraction as F
from math import isqrt
import json
from pathlib import Path


def value(x):
    return {"exact": str(x), "decimal": float(x)}


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def multiply(matrix, vector):
    return tuple(dot(row, vector) for row in matrix)


def solve2(matrix, vector):
    a, b = matrix[0]
    c, d = matrix[1]
    det = a * d - b * c
    x = ((d * vector[0] - b * vector[1]) / det,
         (a * vector[1] - c * vector[0]) / det)
    assert multiply(matrix, x) == vector
    return x


def exact_sqrt(x):
    a, b = isqrt(x.numerator), isqrt(x.denominator)
    assert a * a == x.numerator and b * b == x.denominator
    return F(a, b)


def decision(interval):
    low, high = interval
    if high <= 50:
        return "pass"
    if low > 50:
        return "alarm"
    return "refine analysis"


def main():
    B = ((F(2), F(-1)), (F(-1), F(2)))
    assert multiply(B, (F(1), F(1))) == (F(1), F(1))
    assert multiply(B, (F(1), F(-1))) == (F(3), F(-3))
    j_low, j_high = F(9, 200), F(2, 25)
    lower_factor = exact_sqrt(2 * j_low)
    upper_factor = exact_sqrt(2 * j_high)
    assert (lower_factor, upper_factor) == (F(3, 10), F(2, 5))
    plans = []
    for injection in (90, 180):
        b = (F(injection, 1000), F(0))
        x = solve2(B, b)
        norm_b_sq, norm_x_sq = dot(b, b), dot(x, x)
        norm_b = exact_sqrt(norm_b_sq)
        r = norm_x_sq / norm_b_sq  # specified inverse-rotation constant C=1
        s = (x[0] - x[1]) ** 2 / (2 * norm_x_sq)
        joint = r * s
        assert x[0] == 2 * x[1] and x[1] > 0
        assert r == F(5, 9) and s == F(1, 10) and joint == F(1, 18)
        assert joint == (x[0] - x[1]) ** 2 / (2 * norm_b_sq)
        flow = 1000 * (x[0] - x[1])
        assert 1000 * norm_b * exact_sqrt(2 * joint) == flow
        to_slack_from_1, to_slack_from_2 = 1000 * x[0], 1000 * x[1]
        assert flow + to_slack_from_1 == injection
        assert to_slack_from_2 - flow == 0
        assert to_slack_from_1 + to_slack_from_2 == injection
        exact_band = (flow - 5, flow + 5)
        quantum_dc = (1000 * norm_b * lower_factor,
                      1000 * norm_b * upper_factor)
        quantum_band = (quantum_dc[0] - 5, quantum_dc[1] + 5)
        plans.append({
            "injection_MW": injection,
            "b_rad": [value(v) for v in b],
            "x_rad": [value(v) for v in x],
            "norm_b_squared_rad2": value(norm_b_sq),
            "norm_x_squared_rad2": value(norm_x_sq),
            "normalized_input_direction": [1, 0],
            "normalized_solution": "(2,1)/sqrt(5)",
            "success_probability_r": value(r),
            "conditional_difference_projection_s": value(s),
            "joint_probability_j": value(joint),
            "monitored_flow_1_to_2_MW": value(flow),
            "other_flows_to_slack_MW": [value(to_slack_from_1), value(to_slack_from_2)],
            "slack_injection_MW": -injection,
            "classical_model_error_band_MW": [value(v) for v in exact_band],
            "classical_decision": decision(exact_band),
            "quantum_DC_band_MW": [value(v) for v in quantum_dc],
            "quantum_model_error_band_MW": [value(v) for v in quantum_band],
            "quantum_decision": decision(quantum_band),
        })
    assert [p["classical_decision"] for p in plans] == ["pass", "alarm"]
    assert [p["quantum_decision"] for p in plans] == ["pass", "refine analysis"]
    threshold = F(55, 180) ** 2 / 2
    assert threshold == F(121, 2592) and j_low < threshold < F(1, 18)
    assert 180 * exact_sqrt(2 * threshold) - 5 == 50
    assert decision((F(50), F(77))) == "refine analysis"
    common, fixed, attempts, rate, deadline = F(1), F(2), 4000, F(500), F(8)
    classical_total = common + F(1, 5)
    quantum_total = common + fixed + attempts / rate
    minimum_rate = attempts / (deadline - common - fixed)
    assert classical_total == F(6, 5) and quantum_total == 11 and minimum_rate == 800
    # A meaningful comparison with an existing review: same spectrum and
    # computational-basis probabilities, different relative amplitude sign.
    plus = ((F(2), F(1)), (F(1), F(2)))
    other = solve2(plus, (F(1), F(0)))
    n2 = dot(other, other)
    other_s = (other[0] - other[1]) ** 2 / (2 * n2)
    assert other == (F(2, 3), F(-1, 3)) and other_s == F(9, 10)
    assert tuple(v * v / n2 for v in other) == (F(4, 5), F(1, 5))
    result = {
        "scope": "Exact two-by-two classical Fraction arithmetic and interval/decision propagation. No power-flow software, quantum circuit, simulator, QPU or measured runtime.",
        "matrix": [[str(v) for v in row] for row in B],
        "eigenvalues": [1, 3], "spectral_condition_number": 3,
        "inverse_rotation_constant_C": 1,
        "plans": plans,
        "joint_interval": {"confidence": "95%, supplied by exercise", "L": value(j_low), "U": value(j_high), "same_interval_for_both_proportional_inputs": True, "conditional_probability_identity": "j=P(flag=1) P(difference|flag=1); no independence assumption."},
        "alarm_certification": {"strict_condition": "L > (55/180)^2/2", "boundary": value(threshold), "at_boundary": "The conservative lower MW bound equals50, so strict alarm is not certified.", "current_lower_bound_certifies_alarm": False},
        "synthetic_time": {"classical_seconds": value(classical_total), "quantum_seconds": value(quantum_total), "deadline_seconds": value(deadline), "total_attempts_including_failed_flags": attempts, "current_attempts_per_second": value(rate), "minimum_rate_with_unchanged_attempt_count": value(minimum_rate), "precision_change_requires_new_attempt_budget": True},
        "sign_scope": "The joint projection probability determines only magnitude. Here known B,b imply x1=2x2>0 and hence positive1-to-2 flow; no additional sign measurement is needed for this instance. Unknown signed quantities need a known phase/reference or other justified prior information.",
        "normalized_input_reuse": "Reuse the input specification, state-preparation circuit and common probability estimate; each measured attempt needs a freshly prepared register.",
        "matrix_scaling": "For general inverse-rotation constant C, j=C^2(x1-x2)^2/(2||b||^2). Matrix rescaling must be tracked consistently with C; the displayed recovery formula assumes C=1.",
        "related_matrix_comparison": {"matrix": [[2, 1], [1, 2]], "solution_for_b_1_0": [value(v) for v in other], "normalized_solution": "(2,-1)/sqrt(5)", "computational_basis_probabilities": [value(F(4, 5)), value(F(1, 5))], "conditional_difference_projection": value(other_s), "interpretation": "Same eigenvalues/condition number and basis probabilities as today's solution, but relative sign changes the difference-mode observable. This is a hand-calculated cross-reading, not a new QPU result."},
    }
    Path(__file__).with_name("calculations.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("Two-plan DC balance, success/joint probability, MW intervals, strict alarm and synthetic time checks passed.")


if __name__ == "__main__":
    main()
