"""Independently verify the L030 educational capstone with exact fractions.

Run with Python 3 and redirect stdout to reproduce the JSON result.
The calculation uses the stated synthetic contract and no external packages,
lecture-author code, SDK, random sampling, or hardware.
"""

import json
from fractions import Fraction
from itertools import product


BINARY_PAIRS = tuple(product((0, 1), repeat=2))
PROBABILITIES = (Fraction(3, 8), Fraction(3, 8), Fraction(1, 8), Fraction(1, 8))
TAIL_MASS = Fraction(1, 4)


def capped_tail_mean(losses, probabilities):
    remaining = TAIL_MASS
    weighted_loss = Fraction(0)
    for loss, mass in sorted(zip(losses, probabilities), reverse=True):
        use = min(remaining, mass)
        weighted_loss += loss * use
        remaining -= use
    if remaining:
        raise ValueError("The distribution does not cover the full tail.")
    return weighted_loss / TAIL_MASS


def threshold_tail_mean(losses, probabilities):
    return min(
        threshold
        + sum(
            mass * max(loss - threshold, 0)
            for loss, mass in zip(losses, probabilities)
        )
        / TAIL_MASS
        for threshold in set(losses)
    )


def weighted_mean(losses, probabilities):
    return sum(loss * mass for loss, mass in zip(losses, probabilities))


def verify():
    checks = []

    def check(name, condition):
        if not condition:
            raise ValueError(name)
        checks.append(name)

    loss_table = []
    eligible_actions = 0
    for advance_stock, permit_reserved in BINARY_PAIRS:
        row = []
        for price_shock, time_shock in BINARY_PAIRS:
            feasible_losses = []
            for late_purchase, permit_activated in BINARY_PAIRS:
                stock_balances = advance_stock + late_purchase == 1
                ac_duration = 18 + time_shock
                ac_within_work_limit = ac_duration <= 18 + permit_activated
                both_within_deadline = max(1 + ac_duration, 2 + 18) <= 20
                if stock_balances and ac_within_work_limit and both_within_deadline:
                    fixed_shipping = 20
                    procurement_and_holding = 7 * advance_stock
                    late_procurement = (14 if price_shock else 4) * late_purchase
                    reservation_cost = 3 * permit_reserved
                    activation_cost = (2 if permit_reserved else 10) * permit_activated
                    feasible_losses.append(
                        fixed_shipping + procurement_and_holding + late_procurement
                        + reservation_cost + activation_cost
                    )
            eligible_actions += len(feasible_losses)
            row.append(min(feasible_losses))
        loss_table.append(row)

    means = [weighted_mean(row, PROBABILITIES) for row in loss_table]
    worst_losses = [max(row) for row in loss_table]
    tail_means = [capped_tail_mean(row, PROBABILITIES) for row in loss_table]
    approved = [
        list(policy)
        for policy, mean, tail in zip(BINARY_PAIRS, means, tail_means)
        if mean <= 31 and tail <= 33
    ]

    check("sixteen policy–scenario pairs each have feasible recourse", sum(map(len, loss_table)) == 16)
    check("twenty-four of sixty-four recourse proposals are feasible", eligible_actions == 24)
    check("the exact scenario loss table matches the lecture", loss_table == [
        [24, 34, 34, 44], [27, 29, 37, 39], [27, 37, 27, 37], [30, 32, 30, 32],
    ])
    check("the four policy means match", means == [Fraction(63, 2), Fraction(61, 2), 32, 31])
    check("the four policy worst costs match", worst_losses == [44, 39, 37, 32])
    check("the four policy upper-quarter tail means match", tail_means == [39, 38, 37, 32])
    check("support-point minimization agrees with capped tail mass",
          tail_means == [threshold_tail_mean(row, PROBABILITIES) for row in loss_table])
    check("the minimum-mean policy is (0, 1)", BINARY_PAIRS[means.index(min(means))] == (0, 1))
    check("the minimax policy is (1, 1)", BINARY_PAIRS[worst_losses.index(min(worst_losses))] == (1, 1))
    check("the acceptance contract admits only (1, 1)", approved == [[1, 1]])
    check("the accepting policy costs one-half more in mean",
          means[3] - means[1] == Fraction(1, 2))
    check("the accepting policy reduces upper-quarter tail mean by six",
          tail_means[1] - tail_means[3] == 6)
    check("reverse loading order misses the shocked AC deadline by one", 2 + 19 == 21)

    perfect_information = weighted_mean([min(column) for column in zip(*loss_table)], PROBABILITIES)
    information_value = min(means) - perfect_information
    check("the perfect-information lower bound is 109/4", perfect_information == Fraction(109, 4))
    check("the expected value of perfect information is 13/4", information_value == Fraction(13, 4))

    joint_probabilities = (Fraction(0), Fraction(1, 8), Fraction(1, 4))
    coupling_tails = []
    coupling_means = []
    for both_shocked in joint_probabilities:
        coupling = (
            Fraction(1, 4) + both_shocked,
            Fraction(1, 2) - both_shocked,
            Fraction(1, 4) - both_shocked,
            both_shocked,
        )
        coupling_tails.append(capped_tail_mean(loss_table[1], coupling))
        coupling_means.append(weighted_mean(loss_table[1], coupling))
    check("changing coupling preserves the mean of policy (0, 1)", coupling_means == [Fraction(61, 2)] * 3)
    check("changing coupling moves the tail means to 37, 38, and 39", coupling_tails == [37, 38, 39])

    loss_and_mass = list(zip(loss_table[0], PROBABILITIES))
    inclusive_tail_mass = sum(mass for loss, mass in loss_and_mass if loss >= 34)
    inclusive_tail_mean = sum(loss * mass for loss, mass in loss_and_mass if loss >= 34) / inclusive_tail_mass
    check("conditioning on all costs at or above VaR gives 36, not CVaR",
          inclusive_tail_mean == 36 and tail_means[0] == 39)

    raw_success_probability = Fraction(1, 2) * Fraction(4, 5)
    failure_probability = 1 - raw_success_probability
    target_failure = Fraction(1, 100)
    attempts = 1
    while failure_probability ** attempts > target_failure:
        attempts += 1
    check("ten IID attempts are the minimum in the stated example", attempts == 10)
    contribution_per_case = 1 - Fraction(1, 4)
    fixed_cost = 30
    break_even_tie = fixed_cost / contribution_per_case
    check("forty cases tie in the stated cost example", break_even_tie == 40)
    check("forty-one cases are the first strict saving",
          contribution_per_case * 40 - fixed_cost == 0 < contribution_per_case * 41 - fixed_cost)

    return {
        "scope": "Independent Python standard-library arithmetic for L030's synthetic educational contract.",
        "source_author_validation_suite_rerun": False,
        "sdk_synthesis_sampling_qpu_or_industrial_trial_run": False,
        "policy_order_advance_stock_permit_reservation": BINARY_PAIRS,
        "scenario_order_price_shock_service_time_shock": BINARY_PAIRS,
        "scenario_probabilities": list(map(str, PROBABILITIES)),
        "policy_scenario_pair_count": len(BINARY_PAIRS) ** 2,
        "recourse_proposals_checked": len(BINARY_PAIRS) ** 3,
        "feasible_recourse_proposals": eligible_actions,
        "loss_table_cu": loss_table,
        "mean_costs_cu": list(map(str, means)),
        "worst_costs_cu": worst_losses,
        "upper_quarter_tail_means_cu": list(map(str, tail_means)),
        "policies_meeting_mean_at_most_31_and_tail_at_most_33": approved,
        "perfect_information_lower_bound_cu": str(perfect_information),
        "expected_value_of_perfect_information_cu": str(information_value),
        "coupling_upper_quarter_tail_means_cu": list(map(str, coupling_tails)),
        "minimum_iid_attempts_in_example": attempts,
        "minimum_cases_for_strict_saving_in_example": int(break_even_tie) + 1,
        "check_count": len(checks),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
