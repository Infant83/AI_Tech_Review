#!/usr/bin/env python3
"""Exact eight-outcome audit of the educational December 2 DQE.

This is classical probability arithmetic, not IQAE, a circuit simulation,
physical inspection data, a measured runtime, or a QPU experiment.
"""

from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


BITS = list(product((0, 1), repeat=3))


def value(x):
    return {"exact": str(x), "decimal": float(x)}


def majority_reject(bits):
    return sum(bits) >= 2


def early_reject(bits):
    if bits[0] == bits[1]:
        return bool(bits[0])
    return bool(bits[2])


def distribution(p, common_weight):
    q = 1 - p
    result = {}
    for bits in BITS:
        iid = p ** sum(bits) * q ** (3 - sum(bits))
        common = p if bits == (1, 1, 1) else q if bits == (0, 0, 0) else F(0)
        result[bits] = (1 - common_weight) * iid + common_weight * common
    assert sum(result.values()) == 1
    for i in range(3):
        assert sum(prob for bits, prob in result.items() if bits[i]) == p
    return result


def audit_type(label, p):
    q = 1 - p
    iid = distribution(p, F(0))
    clustered = distribution(p, F(1, 10))
    reject_iid = sum(prob for bits, prob in iid.items() if majority_reject(bits))
    accept_iid = 1 - reject_iid
    reject_clustered = sum(prob for bits, prob in clustered.items() if majority_reject(bits))
    accept_clustered = 1 - reject_clustered
    iid_mean = sum((2 + int(bits[0] != bits[1])) * prob for bits, prob in iid.items())
    cluster_mean = sum((2 + int(bits[0] != bits[1])) * prob for bits, prob in clustered.items())
    assert accept_iid == q * q + 2 * p * q * q
    assert accept_iid == q ** 3 + 3 * p * q ** 2
    assert reject_iid == 3 * p ** 2 * q + p ** 3
    assert iid_mean == 2 + 2 * p * q
    assert reject_clustered == F(9, 10) * reject_iid + F(1, 10) * p
    assert cluster_mean == 2 + F(9, 10) * 2 * p * q
    joint_11 = sum(prob for bits, prob in clustered.items() if bits[0] and bits[1])
    pair_correlation = (joint_11 - p * p) / (p * q)
    assert pair_correlation == F(1, 10)
    return {
        "label": label,
        "marginal_defect_probability": value(p),
        "iid_acceptance": value(accept_iid),
        "iid_rejection": value(reject_iid),
        "iid_mean_destroyed_specimens": value(iid_mean),
        "iid_saving_relative_to_three": value(3 - iid_mean),
        "cluster_acceptance": value(accept_clustered),
        "cluster_rejection": value(reject_clustered),
        "cluster_mean_destroyed_specimens": value(cluster_mean),
        "cluster_pair_correlation": value(pair_correlation),
        "outcomes": [
            {"bits": "".join(map(str, bits)),
             "majority_reject": majority_reject(bits),
             "early_reject": early_reject(bits),
             "destroyed_specimens": 2 + int(bits[0] != bits[1]),
             "iid_probability": value(iid[bits]),
             "cluster_probability": value(clustered[bits])}
            for bits in BITS
        ],
    }


def main():
    assert all(early_reject(bits) == majority_reject(bits) for bits in BITS)
    # Reversible majority flag = XOR of the three pairwise AND terms.
    # This checks its Boolean truth table; no quantum circuit is executed.
    assert all(((a & b) ^ (a & c) ^ (b & c)) == int(majority_reject((a, b, c)))
               for a, b, c in BITS)
    good = audit_type("good lot", F(1, 10))
    bad = audit_type("bad lot", F(4, 5))
    alpha, beta = F(7, 250), F(13, 125)
    alpha_cluster, beta_cluster = F(22, 625), F(71, 625)
    assert good["iid_rejection"]["exact"] == str(alpha)
    assert bad["iid_acceptance"]["exact"] == str(beta)
    assert good["cluster_rejection"]["exact"] == str(alpha_cluster)
    assert bad["cluster_acceptance"]["exact"] == str(beta_cluster)
    alpha_limit, beta_limit = F(3, 100), F(11, 100)
    half_width = F(1, 100)
    alpha_upper, beta_upper = alpha + half_width, beta + half_width
    assert alpha <= alpha_limit and beta <= beta_limit
    assert alpha_cluster > alpha_limit and beta_cluster > beta_limit
    assert alpha_upper > alpha_limit and beta_upper > beta_limit
    max_common_half_width = min(alpha_limit - alpha, beta_limit - beta)
    assert max_common_half_width == F(1, 500)
    common, quantum_fixed = F(2), F(3)
    calls_per_type, types = 1200, 2
    seconds_per_equivalent_call = F(1, 250)
    classical_total = common + F(1, 10)
    quantum_total = common + quantum_fixed + types * calls_per_type * seconds_per_equivalent_call
    assert classical_total == F(21, 10)
    assert quantum_total == F(73, 5)
    deadline = F(10)
    call_time_limit = (deadline - common - quantum_fixed) / (types * calls_per_type)
    assert call_time_limit == F(1, 480)
    result = {
        "scope": "Exact classical enumeration of eight triples under each of two educational conditional lot models. No IQAE, quantum simulator, QPU, physical inspection or measured timing executed.",
        "decision_equivalence_all_eight_outcomes": True,
        "majority_flag_boolean_truth_table_checked": True,
        "conditional_lot_types": [good, bad],
        "risk_definitions": {"alpha": "P(reject | good lot)", "beta": "P(accept | bad lot)", "not": "Neither is a posterior lot-quality probability; no lot-type prevalence is supplied."},
        "risk_limits": {"alpha": value(alpha_limit), "beta": value(beta_limit)},
        "iid_risks": {"alpha": value(alpha), "beta": value(beta), "both_pass": True},
        "cluster_risks": {"alpha": value(alpha_cluster), "beta": value(beta_cluster), "both_pass": False},
        "risk_to_limit_ratios": {"iid_alpha": value(alpha / alpha_limit), "cluster_alpha": value(alpha_cluster / alpha_limit), "iid_beta": value(beta / beta_limit), "cluster_beta": value(beta_cluster / beta_limit)},
        "stipulated_simultaneous_interval": {"coverage": "95% jointly, supplied by the exercise rather than inferred from two individual intervals", "half_width": value(half_width), "alpha_upper": value(alpha_upper), "beta_upper": value(beta_upper), "both_upper_limits_pass": False},
        "proposed_precision_requirement": {"alpha_available_margin": value(alpha_limit - alpha), "beta_available_margin": value(beta_limit - beta), "maximum_common_half_width_at_exact_centers": value(max_common_half_width)},
        "synthetic_time_budget": {"seconds": {"common": value(common), "classical_total": value(classical_total), "quantum_additional_fixed": value(quantum_fixed), "per_equivalent_call": value(seconds_per_equivalent_call), "quantum_total": value(quantum_total), "deadline": value(deadline), "per_call_limit_if_count_unchanged": value(call_time_limit)}, "types": types, "calls_per_type": calls_per_type, "total_equivalent_calls": types * calls_per_type, "per_call_limit_milliseconds": value(1000 * call_time_limit), "classical_meets_deadline": True, "quantum_meets_deadline": False, "precision_caveat": "The tighter half-width changes the required call count in a real IQAE resource estimate. The 1/480-second limit is conditional on keeping the supplied count and fixed overhead unchanged."},
    }
    output = Path(__file__).with_name("calculations.json")
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Eight-outcome decisions, conditional risks, clustering, ASN, confidence margins and synthetic time checks passed.")


if __name__ == "__main__":
    main()
