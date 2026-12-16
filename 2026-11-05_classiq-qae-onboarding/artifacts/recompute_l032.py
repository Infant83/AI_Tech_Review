"""Recalculate L032's four-state example with the Python standard library.

Run with Python 3 and redirect stdout to reproduce the JSON result. Exact
probability and cost arithmetic uses fractions. The phase-grid calculation
uses floating-point complex exponentials and generates no samples.
"""

import cmath
import json
from fractions import Fraction
from math import asin, isclose, pi, sin, sqrt


PROBABILITIES = tuple(Fraction(n, 8) for n in (1, 2, 3, 2))
PAYOFFS = (-2, 1, 4, 7)
DISCOUNT = Fraction(400, 441)


def weighted_sum(values, probabilities=PROBABILITIES):
    return sum(value * mass for value, mass in zip(values, probabilities))


def phase_grid(phase, size):
    """Evaluate the inverse Fourier amplitude for each possible readout."""
    return [
        abs(sum(cmath.exp(2j * pi * step * (phase - readout / size))
                for step in range(size)) / size) ** 2
        for readout in range(size)
    ]


def close(actual, expected, tolerance=1e-9):
    return isclose(actual, expected, rel_tol=0, abs_tol=tolerance)


def verify():
    checks = []

    def check(name, condition):
        if not condition:
            raise ValueError(name)
        checks.append(name)

    low, high = min(PAYOFFS), max(PAYOFFS)
    span = high - low
    normalized = [Fraction(value - low, span) for value in PAYOFFS]
    joint_success = [probability * payoff for probability, payoff in zip(PROBABILITIES, normalized)]
    success = sum(joint_success)
    expected_payoff = weighted_sum(PAYOFFS)
    present_value = DISCOUNT * expected_payoff
    conditional = [mass / success for mass in joint_success]

    check("input masses are positive and sum to one", all(mass > 0 for mass in PROBABILITIES)
          and sum(PROBABILITIES) == 1)
    check("signed payoffs map into the unit interval",
          normalized == [0, Fraction(1, 3), Fraction(2, 3), 1])
    check("Born success mass and affine reconstruction",
          success == Fraction(7, 12) and low + span * success == expected_payoff == Fraction(13, 4))
    check("discount is applied once after restoring the payoff shift",
          present_value == Fraction(1300, 441) and span * success == Fraction(21, 4))
    check("post-selected labels have the stated conditional distribution",
          conditional == [0, Fraction(1, 7), Fraction(3, 7), Fraction(3, 7)])

    direct_variance = weighted_sum([(payoff - expected_payoff) ** 2 for payoff in PAYOFFS])
    flag_variance = span ** 2 * success * (1 - success)
    conditional_noise = span ** 2 * weighted_sum([value * (1 - value) for value in normalized])
    check("the variance of each payoff representation is exact",
          direct_variance == Fraction(135, 16) and flag_variance == Fraction(315, 16))
    check("total variance accounts for the extra Bernoulli noise",
          conditional_noise == Fraction(45, 4) and flag_variance - direct_variance == conditional_noise)
    chebyshev_denominator = Fraction(1, 5) * Fraction(1, 4) ** 2
    check("the stated Chebyshev sufficient sample counts follow from the variances",
          direct_variance / chebyshev_denominator == 675 and flag_variance / chebyshev_denominator == 1575)
    squared_total = sum(mass ** 2 for mass in PROBABILITIES)
    wrong_probabilities = [mass ** 2 / squared_total for mass in PROBABILITIES]
    wrong_amplitudes = weighted_sum(normalized, wrong_probabilities)
    check("using input probabilities as amplitudes leads to another mean",
          wrong_amplitudes == Fraction(17, 27) and low + span * wrong_amplitudes == Fraction(11, 3))
    check("using payoff fractions as amplitudes squares those fractions",
          weighted_sum([value ** 2 for value in normalized]) == Fraction(4, 9))

    angle = asin(sqrt(float(success)))
    powers = (0, 1, 2, 4, 7)
    power_successes = [sin((2 * step + 1) * angle) ** 2 for step in powers]
    tabulated = (0.5833333333, 0.2592592593, 0.8713991770, 0.9989838947, 0.2054795533)
    check("single-step Grover probability from the triple-angle identity",
          success * (3 - 4 * success) ** 2 == Fraction(7, 27))
    check("the amplified probability table agrees with the two-dimensional rotation",
          all(close(value, expected) for value, expected in zip(power_successes, tabulated)))
    check("a single amplified probability can have two different inputs",
          all(probability * (3 - 4 * probability) ** 2 == 1 for probability in [Fraction(1, 4), 1]))
    check("changing the representative sign changes the control interference probabilities",
          [(1 + expectation) / 2 for expectation in [1 - 2 * success, 2 * success - 1]]
          == [Fraction(5, 12), Fraction(7, 12)])

    grid_results = []
    for size in (16, 32):
        positive_phase = phase_grid(angle / pi, size)
        negative_phase = phase_grid(1 - angle / pi, size)
        masses = [(left + right) / 2 for left, right in zip(positive_phase, negative_phase)]
        restored = [sin(pi * slot / size) ** 2 for slot in range(size)]
        errors = [abs(value - float(success)) for value in restored]
        theorem_bound = 2 * pi * sqrt(float(success * (1 - success))) / size + pi ** 2 / size ** 2
        observed_small_error_mass = sum(mass for mass, err in zip(masses, errors) if err <= 0.05)
        observed_bound_mass = sum(mass for mass, err in zip(masses, errors) if err <= theorem_bound)
        check(f"phase-grid probabilities normalize and mirror each other at M={size}",
              close(sum(masses), 1, 1e-12)
              and all(close(masses[slot], masses[-slot], 1e-12) for slot in range(1, size)))
        check(f"the recomputed probability of the stated bound at M={size} exceeds 8/pi squared",
              observed_bound_mass >= 8 / pi ** 2)
        grid_results.append({
            "size": size,
            "phase_kernel_mass_sum": sum(masses),
            "mean_restored_probability": weighted_sum(restored, masses),
            "mean_absolute_probability_error": weighted_sum(errors, masses),
            "mass_with_error_at_most_0_05": observed_small_error_mass,
            "bhmt_bound": theorem_bound,
            "mass_within_bhmt_bound": observed_bound_mass,
            "controlled_power_blocks": size.bit_length() - 1,
            "primitive_reflection_iterate_calls": size - 1,
            "state_preparation_calls": size,
            "inverse_state_preparation_calls": size - 1,
        })

    expected_grid_outputs = (
        (0.5597174721, 0.1358867523, 0, 0.2321564004, 0.8299885017),
        (0.5945992591, 0.0247119742, 0.9309887583, 0.1064399146, 0.9589761598),
    )
    for grid, expected in zip(grid_results, expected_grid_outputs):
        values = (grid["mean_restored_probability"], grid["mean_absolute_probability_error"],
                  grid["mass_with_error_at_most_0_05"], grid["bhmt_bound"],
                  grid["mass_within_bhmt_bound"])
        check(f"printed phase-table statistics agree at M={grid['size']}",
              all(close(actual, shown) for actual, shown in zip(values, expected)))

    check("the two binary phase grids use 15 and 31 primitive Q calls",
          [sum(2 ** bit for bit in range(grid["controlled_power_blocks"])) for grid in grid_results]
          == [15, 31])
    check("initial preparation adds one A call to the iterate ledger",
          [grid["state_preparation_calls"] + grid["inverse_state_preparation_calls"] for grid in grid_results]
          == [31, 63])

    monetary_scale = DISCOUNT * span
    allowed_probability_error = Fraction(1, 10) / monetary_scale
    moved_mass = Fraction(1, 100)
    shifted = (PROBABILITIES[0] - moved_mass, *PROBABILITIES[1:-1], PROBABILITIES[-1] + moved_mass)
    tv = sum(abs(left - right) for left, right in zip(shifted, PROBABILITIES)) / 2
    rounded = (0, Fraction(3, 10), Fraction(7, 10), 1)
    rounding_error = weighted_sum(rounded) - success
    check("the shift between extremal payoffs saturates the total-variation bound",
          sum(shifted) == 1 and tv == moved_mass
          and weighted_sum(PAYOFFS, shifted) - expected_payoff == span * tv == Fraction(9, 100))
    check("function-grid rounding alters the intended mean independently of inference",
          rounding_error == Fraction(1, 240) and span * rounding_error == Fraction(3, 80))
    check("the exact budget converts currency to probability and reserves input error",
          monetary_scale == Fraction(400, 49) and allowed_probability_error == Fraction(49, 4000)
          and allowed_probability_error - tv == Fraction(9, 4000)
          and Fraction(1, 10) - monetary_scale * tv == Fraction(9, 490))

    return {
        "scope": "Independent arithmetic and deterministic scalar phase-grid calculations for a four-state synthetic model.",
        "source_author_validation_suite_rerun": False,
        "full_statevector_or_matrix_recomputed": False,
        "random_samples_or_measurements_generated": 0,
        "sdk_synthesis_iqae_qpu_or_market_services_run": False,
        "input_probabilities": list(map(str, PROBABILITIES)),
        "synthetic_payoffs_cu": PAYOFFS,
        "normalized_expectation": str(success),
        "payoff_mean_cu": str(expected_payoff),
        "discounted_mean_cu": str(present_value),
        "payoff_and_flag_variances_cu_squared": [str(direct_variance), str(flag_variance)],
        "post_selected_label_probabilities": list(map(str, conditional)),
        "grover_powers_and_probabilities": list(zip(powers, power_successes)),
        "phase_grid_results": grid_results,
        "allowed_probability_error_for_point_one_cu": str(allowed_probability_error),
        "check_count": len(checks),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
