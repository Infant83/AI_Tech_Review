"""L027 independent stdlib audit, with no producer code or fresh sampling.

The X mixer is diagonalized with a Walsh-Hadamard transform. This differs
from pairwise state updates and the producer's Hamming-kernel alternate.
Recorded categorical histograms are treated as data, not regenerated shots.
Run: python3 recompute_l027.py [recompute_l027_input.json] [recompute_l027_result.json]

Input is frozen numeric data: graph/protocol constants, published table/figure
values, and recorded tuning/holdout/classical histograms. This program audits
those data and independently calculates all 16 QAOA distributions; it does not
regenerate the original random stream or execute the original 25-check suite.
"""
import cmath
import hashlib
import itertools
import json
import math
from pathlib import Path
from fractions import Fraction
import platform
import sys
import time


def main():
    started = time.perf_counter()
    here = Path(__file__).resolve().parent
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here / 'recompute_l027_input.json'
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else here / 'recompute_l027_result.json'
    inp = json.loads(input_path.read_text())
    tol = 1e-12
    checks = []

    def exact(name, condition, detail=None):
        checks.append({'name': name, 'kind': 'exact/data', 'passed': bool(condition), 'detail': detail})

    def near(name, errors, limit=tol, rounded=False):
        residual = max([abs(float(x)) for x in errors] or [0.0])
        checks.append({'name': name, 'kind': 'printed rounding' if rounded else 'floating identity',
                       'passed': residual <= limit, 'residual': residual, 'tolerance': limit})

    n, dimension = inp['n'], 2 ** inp['n']
    bits = [tuple((x >> (n - 1 - i)) & 1 for i in range(n)) for x in range(dimension)]
    weights = [sum(b) for b in bits]
    cuts = [sum(w for i, j, w in inp['edges'] if b[i] != b[j]) for b in bits]
    costs = [-c + inp['penalty'] * (h - inp['target_weight']) ** 2 for c, h in zip(cuts, weights)]
    feasible = [x for x in range(dimension) if weights[x] == inp['target_weight']]
    optimum = max(cuts[x] for x in feasible)
    good = [x for x in feasible if cuts[x] == optimum]
    exact('01 exhaustive feasible cut table', {format(x, '04b'): cuts[x] for x in feasible} ==
          {'0011': 6, '0101': 10, '0110': 8, '1001': 8, '1010': 10, '1100': 6})
    exact('02 complete objective range and uniform mean', min(costs) == -10 and max(costs) == 24
          and sum(costs) == 0 and all(costs[x] == 0 for x in range(dimension) if weights[x] in (1, 3)))
    exact('03 feasible baseline and all-state baseline',
          Fraction(len(good), len(feasible)) == Fraction(1, 3)
          and Fraction(sum(cuts[x] for x in feasible), len(feasible)) == 8
          and Fraction(len([x for x in feasible if cuts[x] >= 8]), len(feasible)) == Fraction(2, 3)
          and Fraction(len(feasible), dimension) == Fraction(3, 8))
    exact('04 optimal complement pair', good == [5, 10] and cuts == list(reversed(cuts)))

    # H^tensor n is real orthogonal. H X_i H = Z_i, so the eigenvalue
    # of sum_i X_i in transformed coordinate k is n-2*HammingWeight(k).
    signs = [[(-1 if sum(bits[k][i] * bits[x][i] for i in range(n)) % 2 else 1)
              for x in range(dimension)] for k in range(dimension)]

    def hadamard(vector):
        return [sum(signs[k][x] * vector[x] for x in range(dimension)) / math.sqrt(dimension)
                for k in range(dimension)]

    def distribution(gamma, beta):
        vector = [cmath.exp(-1j * gamma * f) / math.sqrt(dimension) for f in costs]
        spectral = hadamard(vector)
        rotated = [v * cmath.exp(-1j * beta * (n - 2 * weights[k])) for k, v in enumerate(spectral)]
        return [abs(v) ** 2 for v in hadamard(rotated)]

    def metrics(probs):
        return {'mean_F': sum(p * f for p, f in zip(probs, costs)),
                'p_F': sum(probs[x] for x in feasible), 'q10': sum(probs[x] for x in good),
                'q8': sum(probs[x] for x in feasible if cuts[x] >= 8)}

    candidates = []
    for gi, bi in itertools.product(inp['angles_pi_over_8'], repeat=2):
        probabilities = distribution(gi * math.pi / 8, bi * math.pi / 8)
        candidates.append({'g': gi, 'b': bi, 'probabilities': probabilities, **metrics(probabilities)})
    near('05 all grid states normalized', [sum(c['probabilities']) - 1 for c in candidates])
    near('06 zero-angle and complement invariants',
         [p - 1 / dimension for c in candidates if c['g'] == 0 or c['b'] == 0 for p in c['probabilities']]
         + [c['probabilities'][x] - c['probabilities'][dimension - 1 - x] for c in candidates for x in range(dimension)])
    near('07 independent spectral probabilities versus producer data',
         [p - ref for c, r in zip(candidates, inp['producer_candidate_data'])
          for p, ref in zip(c['probabilities'], r['probabilities'])])
    near('08 all grid exact metrics versus producer data',
         [err for c, r in zip(candidates, inp['producer_candidate_data']) for err in
          (c['mean_F'] - r['exact_audit']['mean_F'], c['p_F'] - r['exact_audit']['P_feasible'],
           c['q10'] - r['exact_audit']['good_raw_probabilities']['10'],
           c['q8'] - r['exact_audit']['good_raw_probabilities']['8'])])
    near('09 objective ranking versus raw-success ranking',
         [candidates[10]['mean_F'] + 4, candidates[10]['q10'] - .25,
          candidates[11]['mean_F'] + 3, candidates[11]['q10'] - .53125])
    exact('10 raw histogram sizes', len(inp['recorded_repeats']) == 12 and all(
          len(r['training']) == 16 and all(len(t['counts']) == dimension and sum(t['counts']) == 32
                                         and all(type(v) is int and v >= 0 for v in t['counts']) for t in r['training'])
          and sum(r['validation']['counts']) == 512 and sum(r['classical_uniform']['counts']) == 1024
          for r in inp['recorded_repeats']))

    def count_metrics(counts):
        return {'sum': sum(k * f for k, f in zip(counts, costs)),
                'feasible': sum(counts[x] for x in feasible), 'good': sum(counts[x] for x in good)}

    # Solve the score quadratic directly rather than copying the published
    # center/half-width implementation.
    def interval(k, shots):
        phat, z = k / shots, inp['z']
        a, b, c = 1 + z * z / shots, -(2 * phat + z * z / shots), phat * phat
        root = math.sqrt(b * b - 4 * a * c)
        return ((-b - root) / (2 * a), (-b + root) / (2 * a))

    rows = []
    validation_errors, interval_errors, figure_errors, selected_ok = [], [], [], []
    for record, table, plot in zip(inp['recorded_repeats'], inp['table'], inp['plot_errorbars_10dec']):
        sums = [count_metrics(t['counts'])['sum'] for t in record['training']]
        chosen = min(range(len(sums)), key=lambda j: (sums[j], j))
        selected_ok.append(chosen == record['chosen_before_validation']['index'] == 4 * table['g'] + table['b'])
        v = count_metrics(record['validation']['counts'])
        published = record['validation']['metrics']
        validation_errors.extend([v['sum'] - published['objective_sum'], v['feasible'] - published['feasible_count'],
                                  v['good'] - published['good_counts']['10']])
        lo, hi = interval(v['good'], 512)
        reference_interval = record['validation']['wilson95_marginal_approximate']['good_10']
        interval_errors.extend([lo - reference_interval[0], hi - reference_interval[1]])
        qhat = v['good'] / 512
        figure_errors.extend([qhat - plot['qhat'], hi - qhat - plot['up'], qhat - lo - plot['down']])
        rows.append({'seed': record['repeat_seed'], 'chosen': chosen, 'g': table['g'], 'b': table['b'],
                     'feasible': v['feasible'], 'success': v['good'], 'qhat': qhat,
                     'qexact': candidates[chosen]['q10'], 'training_mean': sums[chosen] / 32,
                     'validation_mean': v['sum'] / 512, 'exact_mean': candidates[chosen]['mean_F'],
                     'interval': [lo, hi], 'table': table})
    exact('11 selection uses training counts with first-index ties', all(selected_ok))
    near('12 all holdout metric numerators recomputed', validation_errors)
    exact('13 printed table integer counts', all(r['feasible'] == r['table']['feasible']
          and r['success'] == r['table']['success'] for r in rows))
    near('14 printed table four-decimal probabilities',
         [err for r in rows for err in (r['qhat'] - r['table']['qhat_printed'], r['qexact'] - r['table']['qexact_printed'])],
         5.00001e-5, True)
    near('15 twelve score intervals versus producer data', interval_errors)
    near('16 figure ten-decimal points and asymmetric error bars', figure_errors, 5.0001e-11, True)
    misses = [i for i, r in enumerate(rows, 1) if not r['interval'][0] <= r['qexact'] <= r['interval'][1]]
    exact('17 exactly repeats nine and ten miss their reference', misses == [9, 10], misses)
    aggregate = {name: sum(r[key] for r in rows) / len(rows) for name, key in
                 [('training', 'training_mean'), ('validation', 'validation_mean'), ('exact', 'exact_mean')]}
    aggregate['training_bias'] = aggregate['training'] - aggregate['exact']
    aggregate['validation_difference'] = aggregate['validation'] - aggregate['exact']
    ref = inp['producer_aggregate_reference']
    near('18 descriptive means and differences recomputed',
         [aggregate['training'] - ref['mean_chosen_training_F'], aggregate['validation'] - ref['mean_validation_F'],
          aggregate['exact'] - ref['mean_selected_exact_F'], aggregate['training_bias'] - ref['mean_training_minus_selected_exact_F'],
          aggregate['validation_difference'] - ref['mean_validation_minus_selected_exact_F']])
    near('19 published six-decimal descriptions',
         [aggregate[k] - v for k, v in inp['published_descriptive_6dec'].items()], 5.0001e-7, True)
    classical_successes = sum(count_metrics(r['classical_uniform']['counts'])['good'] for r in inp['recorded_repeats'])
    exact('20 uniform classical record total', classical_successes == 3984
          and Fraction(classical_successes, 12288) == Fraction(83, 256))

    requests = 0
    cache = {}
    def objective(x):
        nonlocal requests
        requests += 1
        if x not in cache:
            cache[x] = cuts[x]
        return cache[x]
    current, trace = 3, [3]
    objective(current)
    while True:
        neighbors = sorted(current ^ (1 << (n - 1 - i)) ^ (1 << (n - 1 - j))
                           for i in range(n) if bits[current][i] for j in range(n) if not bits[current][j])
        values = [(objective(x), x) for x in neighbors]
        score, target = min(values, key=lambda pair: (-pair[0], pair[1]))
        if score <= cache[current]:
            break
        current = target
        trace.append(current)
    exact('21 greedy path and real request/cache ledger', trace == [3, 5] and requests == 9 and len(cache) == 6
          and requests - len(cache) == 3, {'trace': trace, 'requests': requests, 'unique': len(cache), 'hits': requests - len(cache)})
    lo, hi = interval(128, 512)
    near('22 Wilson exercise eight-decimal endpoints', [lo - .21444819, hi - .28927530], 5.0001e-9, True)
    z, phat, shots = inp['z'], .25, 512
    near('23 Wilson quadratic and score boundary identity',
         [abs(phat - q) - z * math.sqrt(q * (1 - q) / shots) for q in (lo, hi)])
    alpha, width = inp['alpha'], 34
    eps = width * math.sqrt(math.log(2 / alpha) / (2 * 512))
    union_eps = width * math.sqrt(math.log(2 * 16 / alpha) / (2 * 32))
    near('24 Hoeffding and union-bound inversion',
         [2 * math.exp(-2 * 512 * eps * eps / width ** 2) - alpha,
          32 * math.exp(-2 * 32 * union_eps * union_eps / width ** 2) - alpha])
    upper = -math.expm1(math.log(alpha) / 512)
    near('25 exact zero-success inversion', [(1 - upper) ** 512 - alpha])
    attempts = math.ceil(math.log(alpha) / math.log1p(-1 / 3))
    exact('26 TTS minimal integer attempts', attempts == 8 and (2 / 3) ** 8 <= alpha < (2 / 3) ** 7)
    bias = sum(Fraction(min(a, b), 4) for a, b in itertools.product((-1, 1), repeat=2))
    exact('27 two-candidate selection bias', bias == Fraction(-1, 2))
    exact('28 budget counts and units', 16 * 32 + 512 == 1024 and 12 * (16 * 32 + 512) == 12288
          and 12 * 1024 * 2 == 24576 and sum(sum(t['counts']) for r in inp['recorded_repeats'] for t in r['training']) == 6144)
    exact('29 classical samples all feasible', all(count == 0 or weights[x] == 2
          for r in inp['recorded_repeats'] for x, count in enumerate(r['classical_uniform']['counts'])))
    near('30 normal quantile and Hoeffding printed scales',
         [inp['z'] - __import__('statistics').NormalDist().inv_cdf(.975),
          eps - 2.0406859315548314])

    identities = [c['residual'] for c in checks if c['kind'] == 'floating identity']
    result = {'unit': 'L027', 'status': 'PASS' if all(c['passed'] for c in checks) else 'FAIL',
              'checks_total': len(checks), 'checks_passed': sum(c['passed'] for c in checks),
              'tolerance': tol, 'maximum_absolute_residual': max(identities),
              'execution_scope': 'Independent stdlib four-qubit Walsh-Hadamard spectral calculation, exact integer enumeration, score quadratic, and audit of frozen recorded histograms. No new sampling or producer code execution. Rounded display checks use separately declared tolerances; the reported maximum residual covers unrounded floating identities.',
              'sdk_executed': False, 'qpu_executed': False, 'shots_drawn': 0,
              'producer_validation_suite_rerun': False,
              'checks': checks, 'summary': {'total': len(checks), 'passed': sum(c['passed'] for c in checks),
              'failed': sum(not c['passed'] for c in checks), 'identity_tolerance': tol,
              'maximum_identity_residual': max(identities), 'printed_rounding_tolerances_separate': True},
              'method': 'Independent Walsh-Hadamard spectral X mixer; integer exhaustive cuts; score quadratic; data-only histograms, no producer code.',
              'input_sha256': hashlib.sha256(input_path.read_bytes()).hexdigest(),
              'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'environment': {'python': platform.python_version(), 'implementation': platform.python_implementation()},
              'scope': {'max_qubits': n, 'max_state_dimension': dimension, 'max_dense_transform_dimension': dimension,
                        'grid_points': len(candidates), 'recorded_repeats_audited': len(rows),
                        'recorded_tuning_histograms_audited': 192, 'fresh_random_draws': 0, 'new_synthetic_shots': 0,
                        'SDK_provider_QPU_runs': 0, 'producer_code_import_or_execution': False},
              'exact_classical': {'cuts': cuts, 'F': costs, 'feasible': feasible, 'optimal': good},
              'candidates': candidates, 'records_recomputed': rows, 'aggregates': aggregate,
              'inference': {'Hoeffding_F_radius': eps, 'Hoeffding_indicator_radius': eps / width,
                            'union_radius': union_eps, 'Wilson_128_of_512': [lo, hi],
                            'zero_success_upper': upper, 'TTS_q_one_third_95pct': attempts,
                            'missed_individual_Wilson_intervals': misses},
              'elapsed_seconds': time.perf_counter() - started}
    output_path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'summary': result['summary'], 'elapsed_seconds': result['elapsed_seconds']}))
    if result['status'] != 'PASS':
        print(json.dumps([c for c in checks if not c['passed']]))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
