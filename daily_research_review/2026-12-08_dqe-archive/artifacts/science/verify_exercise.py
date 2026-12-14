#!/usr/bin/env python3
"""Reproduce the synthetic Raman exercise using only the Python standard library.

Run: python3 verify_exercise.py
This checks classical arithmetic and interval/probability assumptions; it does not
execute a quantum circuit, simulate an actual thin film, or measure any runtime.
"""
from fractions import Fraction as F
from itertools import product
from math import isqrt
from pathlib import Path
import json


def exact(x):
    return str(F(x))


def interval(center, radius):
    return (center - radius, center + radius)


def closed_overlap(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def pair(a):
    return [float(x) for x in a]


def spectrum(a, d, g):
    squared_gap = (d - a) ** 2 + 4 * g ** 2
    gap = isqrt(squared_gap)
    assert gap * gap == squared_gap
    center = F(a + d, 2)
    return (center - F(gap, 2), center + F(gap, 2))


def verify():
    matrices = {'A': (390, 406, 6), 'B': (386, 410, 5)}
    eigenvectors = {'A': ((3, -1), (1, 3)), 'B': ((5, -1), (1, 5))}
    spectra = {}
    gaps = {}
    matrix_results = {}
    for label, (a, d, g) in matrices.items():
        values = spectrum(a, d, g)
        vectors = eigenvectors[label]
        for value, (x, y) in zip(values, vectors):
            assert a*x + g*y == value*x
            assert g*x + d*y == value*y
        assert sum(x*y for x, y in zip(*vectors)) == 0
        assert sum(values) == a + d
        assert values[0] * values[1] == a*d - g*g
        spectra[label] = values
        gaps[label] = values[1] - values[0]
        matrix_results[label] = {
            'matrix_H_over_hc_cm_inverse': [[a, g], [g, d]],
            'eigenvalues_cm_inverse': pair(values),
            'gap_cm_inverse': float(gaps[label]),
            'unnormalized_eigenvectors': [list(v) for v in vectors],
            'pauli_I_X_Z_cm_inverse': [float(F(a+d, 2)), g, float(F(a-d, 2))]
        }
    assert gaps == {'A': 20, 'B': 26}
    assert spectra == {'A': (388, 408), 'B': (385, 411)}
    peak_low, peak_high = F(386), F(409)
    observed_gap = peak_high - peak_low
    observation_results = {}
    model_radius = F(2)
    model_intervals = {k: interval(v, model_radius) for k, v in gaps.items()}
    for name, per_peak in [('initial', F(1, 2)), ('remeasured', F(1, 5))]:
        errors = [(hi-lo) for lo, hi in product((-per_peak, per_peak), repeat=2)]
        assert min(errors) == -2*per_peak and max(errors) == 2*per_peak
        for offset in (F(-100), F(0), F(7, 3)):
            assert (peak_high+offset) - (peak_low+offset) == observed_gap
        observed = interval(observed_gap, 2*per_peak)
        retained = [k for k, a in model_intervals.items() if closed_overlap(a, observed)]
        observation_results[name] = {
            'per_peak_error_bound_cm_inverse': float(per_peak),
            'gap_error_bound_cm_inverse': float(2*per_peak),
            'observed_interval_cm_inverse': pair(observed),
            'retained_candidates_closed_endpoint_rule': retained
        }
    assert observation_results['initial']['retained_candidates_closed_endpoint_rule'] == ['A', 'B']
    assert observation_results['remeasured']['retained_candidates_closed_endpoint_rule'] == []
    observed = interval(observed_gap, F(2, 5))
    assert observed == (F(113, 5), F(117, 5))
    failure_bound = lambda n: F(4, 2**n)
    n = next(n for n in range(1, 30) if failure_bound(n) <= F(1, 20))
    assert n == 7 and failure_bound(6) == F(1, 16)
    common, extra, per_trial = F(3), F(2), F(2, 5)
    trials = 4*n
    qpe_time = common+extra+trials*per_trial
    classical_time = common+F(1, 5)
    deadline = F(15)
    maximum_trial_time = (deadline-common-extra)/trials
    assert qpe_time == F(81, 5) and classical_time == F(16, 5)
    assert maximum_trial_time == F(5, 14)
    assert common+extra > classical_time
    epsilon = F(1, 4)
    readout_gap_radius = 2*epsilon
    nominal_qpe_intervals = {k: interval(v, model_radius+readout_gap_radius) for k, v in gaps.items()}
    assert all(not closed_overlap(a, observed) for a in nominal_qpe_intervals.values())
    nominal_gaps_to_observation = {
        'A': observed[0]-nominal_qpe_intervals['A'][1],
        'B': nominal_qpe_intervals['B'][0]-observed[1]
    }
    assert nominal_gaps_to_observation == {'A': F(1, 10), 'B': F(1, 10)}
    # Successful level estimates may move the central gap by +/-2 epsilon.
    # Then an interval centered there adds another +/-2 epsilon of readout uncertainty.
    corner_results = []
    for errors in product((-epsilon, epsilon), repeat=4):
        estimates = {}
        for index, label in enumerate(('A', 'B')):
            low, high = spectra[label]
            estimates[label] = high+errors[2*index+1]-low-errors[2*index]
        predicted = {k: interval(v, model_radius+2*epsilon) for k, v in estimates.items()}
        corner_results.append({
            'per_level_errors_cm_inverse': pair(errors),
            'estimated_gap_centers_cm_inverse': {k: float(v) for k, v in estimates.items()},
            'prediction_intervals_cm_inverse': {k: pair(v) for k, v in predicted.items()},
            'retained_candidates': [k for k, a in predicted.items() if closed_overlap(a, observed)]
        })
    counterexample = next(x for x in corner_results if x['estimated_gap_centers_cm_inverse'] == {'A': 20.5, 'B': 25.5})
    assert counterexample['retained_candidates'] == ['A', 'B']
    assert counterexample['prediction_intervals_cm_inverse'] == {'A': [18., 23.], 'B': [23., 28.]}
    # Worst prediction edges: 22+4 epsilon and 24-4 epsilon.
    separation = F(3, 5)
    uniform_epsilon_threshold = separation/4
    assert uniform_epsilon_threshold == F(3, 20)
    stability = []
    for e in (F(0), F(1, 10), F(149, 1000), F(3, 20), F(1, 4)):
        worst = {'A': interval(gaps['A']+2*e, model_radius+2*e),
                 'B': interval(gaps['B']-2*e, model_radius+2*e)}
        guaranteed_empty = all(not closed_overlap(a, observed) for a in worst.values())
        assert guaranteed_empty == (e < uniform_epsilon_threshold)
        stability.append({'epsilon_cm_inverse': float(e), 'guaranteed_empty_for_all_allowed_centers': guaranteed_empty,
                          'worst_A_upper_edge': float(worst['A'][1]), 'worst_B_lower_edge': float(worst['B'][0])})
    return {
        'issue_date': '2026-12-08', 'editorial_evidence_date': '2026-12-14',
        'scope': 'Synthetic classical verification; no actual spectrum, quantum circuit, QPU or runtime measurement.',
        'units': 'H/(hc) and its eigenvalues have wavenumber units cm^-1; E=hc times wavenumber. This matrix is not a force-constant dynamical matrix with eigenvalues omega^2.',
        'matrices': matrix_results,
        'observed_center_gap_cm_inverse': float(observed_gap),
        'model_gap_uncertainty_cm_inverse': float(model_radius),
        'model_intervals_cm_inverse': {k: pair(v) for k, v in model_intervals.items()},
        'measurement': observation_results,
        'common_additive_zero_shift_cancels': True,
        'common_scale_error_or_differential_drift_not_covered': True,
        'qpe': {
            'assumed_identifiable_effective_success_per_target_per_independent_trial': .5,
            'four_target_levels': 4,
            'minimum_trials_per_target_under_given_union_bound': n,
            'total_trials': trials,
            'failure_union_bound_at_n6': float(failure_bound(6)),
            'failure_union_bound_at_n7': float(failure_bound(7)),
            'success_lower_bound_at_n7': float(1-failure_bound(7)),
            'independent_all_four_exact_success_at_n7_if_independent_target_groups': float((1-F(1, 2**n))**4),
            'per_level_error_bound_cm_inverse': float(epsilon),
            'gap_readout_error_bound_cm_inverse': float(readout_gap_radius),
            'nominal_exact_center_intervals_cm_inverse': {k: pair(v) for k, v in nominal_qpe_intervals.items()},
            'nominal_remaining_gaps_cm_inverse': {k: float(v) for k, v in nominal_gaps_to_observation.items()},
            'data_qubits_per_two_state_candidate': 1,
            'phase_ancillas_and_error_correction_not_included_in_data_qubit_count': True
        },
        'time': {'classical_total_seconds': float(classical_time), 'qpe_total_seconds': float(qpe_time),
                 'deadline_seconds': float(deadline), 'qpe_fixed_cost_seconds': float(common+extra),
                 'maximum_trial_seconds_for_deadline_only_exact': exact(maximum_trial_time),
                 'maximum_trial_seconds_for_deadline_only': float(maximum_trial_time),
                 'fixed_qpe_cost_already_exceeds_classical_total': True},
        'decision_stability_supplement': {
            'meaning': 'Re-evaluate intervals around actual successful QPE estimates. Nominal exact-center separation alone does not guarantee the classical empty-candidate result.',
            'counterexample': counterexample,
            'uniform_per_level_threshold_cm_inverse': float(uniform_epsilon_threshold),
            'threshold_is_strict': True,
            'strictness_reason': 'Equality permits endpoint contact, which retains a candidate under the exercise rule.',
            'sufficient_for_all_allowed_estimate_centers_under_the_same_interval_rule': True,
            'not_an_extra_mandatory_hardware_specification': True,
            'corner_cases_enumerated': len(corner_results),
            'stability_checks': stability
        },
        'verification': 'PASS: eigenpairs, trace/determinant, all peak-error corners, closed interval decisions, union-bound minimum, serial costs and all sixteen QPE level-error corners.'
    }


if __name__ == '__main__':
    result = verify()
    destination = Path(__file__).with_name('calculations.json')
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print('Raman eigenpairs, interval decisions, QPE bounds, times and sixteen readout-error corners passed.')
