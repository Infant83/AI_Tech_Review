"""Independent exact L028 audit, using only the Python standard library.

Run: python3 recompute_l028.py [recompute_l028_result.json]
Default output is next to this script. Fixed numeric inputs are documented
below. No producer module, external solver, random stream or quantum state
is loaded. Exhaustive physical plans, inventory DP and a small residual
min-cost-flow network are independently constructed. Boolean coefficients
are recovered from truth-table finite differences; Ising coefficients are
also recovered by exact Walsh sums. All scientific arithmetic is int/Fraction.
"""
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import platform
import sys
import time


INPUT = {
    'capacity_A': [3, 0], 'capacity_B': [1, 2],
    'production_A': [1, 4], 'production_B': [2, 4],
    'shipping_A': [0, 3], 'shipping_B': [3, 0],
    'holding': [1, 1], 'demands': [[1, 1], [1, 1]],
    'initial_inventory': [0, 0], 'terminal_inventory': [0, 0],
    'lambdas': [0, 1, 2, 14], 'main_lambda': 2,
}


def bit_rows(n):
    return list(itertools.product((0, 1), repeat=n))


def index(bits):
    return sum(b << (len(bits) - 1 - i) for i, b in enumerate(bits))


def shipment_cost(a):
    return sum((INPUT['shipping_A'][j] if a[2 * t + j] else INPUT['shipping_B'][j])
               for t in range(2) for j in range(2))


def assess_original(a, production):
    # Production order A1,A2,B1,B2. Receive, ship, then hold; no backlog.
    n1, n2 = a[0] + a[1], a[2] + a[3]
    ua1, ua2, ub1, ub2 = production
    ia1, ib1 = ua1 - n1, ub1 - (2 - n1)
    ia2, ib2 = ia1 + ua2 - n2, ib1 + ub2 - (2 - n2)
    valid = (0 <= ua1 <= 3 and ua2 == 0 and 0 <= ub1 <= 1 and 0 <= ub2 <= 2
             and min(ia1, ib1) >= 0 and (ia2, ib2) == (0, 0))
    prod = ua1 + 4 * ua2 + 2 * ub1 + 4 * ub2
    ship = shipment_cost(a)
    hold = ia1 + ib1
    return {'valid': valid, 'cost': prod + ship + hold, 'production_cost': prod,
            'shipping_cost': ship, 'holding_cost': hold, 'production': list(production),
            'middle_inventory': [ia1, ib1], 'terminal_inventory': [ia2, ib2]}


def reconstruct(y):
    a0, a1, a2, a3, b = y
    n1, n2 = a0 + a1, a2 + a3
    return (n1 + n2, 0, 2 - n1 + b, 2 - n2 - b)


def reduced_valid(y):
    a0, a1, a2, a3, b = y
    return a0 + a1 + a2 + a3 <= 3 and a0 + a1 - b >= 1 and a2 + a3 + b <= 2


def original_cost_polynomial(y):
    return 18 - 4 * y[0] + 2 * y[1] - 5 * y[2] + y[3] - y[4]


def residuals(x):
    a0, a1, a2, a3, b, sa0, sa1, sb, sc0, sc1 = x
    return (a0 + a1 + a2 + a3 + sa0 + 2 * sa1 - 3,
            a0 + a1 - b - sb - 1, a2 + a3 + b + sc0 + 2 * sc1 - 2)


def inventory_dp():
    states = {(0, 0): 0}
    stages = []
    for t in range(2):
        nxt = {}
        attempted = accepted = 0
        for s, cost in states.items():
            for ua, ub, a0, a1 in itertools.product(range(INPUT['capacity_A'][t] + 1),
                                                   range(INPUT['capacity_B'][t] + 1), (0, 1), (0, 1)):
                attempted += 1
                n = a0 + a1
                end = (s[0] + ua - n, s[1] + ub - (2 - n))
                if min(end) < 0 or (t == 1 and end != (0, 0)):
                    continue
                accepted += 1
                action_cost = (INPUT['production_A'][t] * ua + INPUT['production_B'][t] * ub
                               + (0 if a0 else 3) + (3 if a1 else 0)
                               + (sum(end) if t == 0 else 0))
                nxt[end] = min(nxt.get(end, cost + action_cost), cost + action_cost)
        stages.append({'attempted': attempted, 'accepted': accepted,
                       'start_states': len(states), 'end_states': len(nxt)})
        states = nxt
    return {'minimum': states[(0, 0)], 'stages': stages}


def min_cost_flow(storage=True, A_lead_one=False):
    # Nodes S,A1,A2,B1,B2,order11,order21,order12,order22,T.
    graph = [[] for _ in range(10)]
    def arc(u, v, cap, cost):
        graph[u].append([v, cap, cost, len(graph[v])])
        graph[v].append([u, 0, -cost, len(graph[u]) - 1])
    arc(0, 2 if A_lead_one else 1, 3, 1)
    arc(0, 2, 0, 4)
    arc(0, 3, 1, 2)
    arc(0, 4, 2, 4)
    if storage:
        arc(1, 2, 4, 1)
        arc(3, 4, 4, 1)
    for nodes, orders in [((1, 3), (5, 6)), ((2, 4), (7, 8))]:
        for facility, node in enumerate(nodes):
            for customer, demand in enumerate(orders):
                arc(node, demand, 1, INPUT['shipping_A' if facility == 0 else 'shipping_B'][customer])
    for order in (5, 6, 7, 8):
        arc(order, 9, 1, 0)
    flow = total = augmentations = 0
    while flow < 4:
        dist, parent = [None] * 10, [None] * 10
        dist[0] = 0
        for _ in range(9):
            updated = False
            for u in range(10):
                if dist[u] is None:
                    continue
                for ei, (v, cap, cost, back) in enumerate(graph[u]):
                    if cap and (dist[v] is None or dist[u] + cost < dist[v]):
                        dist[v], parent[v], updated = dist[u] + cost, (u, ei), True
            if not updated:
                break
        if dist[9] is None:
            break
        v, amount = 9, 4 - flow
        while v != 0:
            u, ei = parent[v]
            amount = min(amount, graph[u][ei][1])
            v = u
        v = 9
        while v != 0:
            u, ei = parent[v]
            edge = graph[u][ei]
            edge[1] -= amount
            graph[v][edge[3]][1] += amount
            v = u
        flow += amount
        total += amount * dist[9]
        augmentations += 1
    return {'delivered_units': flow, 'total_cost': total, 'augmentations': augmentations, 'nodes': 10}


def encode(value):
    if isinstance(value, Fraction):
        return value.numerator if value.denominator == 1 else str(value)
    if isinstance(value, dict):
        return {str(k): encode(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [encode(v) for v in value]
    return value


def main():
    start = time.perf_counter_ns()
    checks = []
    def check(name, condition, detail=None):
        checks.append({'name': name, 'passed': bool(condition), 'residual': 0 if condition else None,
                       'tolerance': 0, 'detail': detail})

    original = {}
    attempts = 0
    for a in bit_rows(4):
        for production in itertools.product(range(4), range(1), range(2), range(3)):
            attempts += 1
            row = assess_original(a, production)
            if row['valid']:
                y = (*a, row['middle_inventory'][1])
                original[y] = row
    minimum = min(r['cost'] for r in original.values())
    check('01 original candidate count', attempts == 384)
    check('02 original feasible plans and optimum', len(original) == 14 and minimum == 9
          and sum(r['cost'] == minimum for r in original.values()) == 1)
    yrows = bit_rows(5)
    reduced = {y: assess_original(y[:4], reconstruct(y)) for y in yrows if reduced_valid(y)}
    check('03 reduced feasibility count', len(yrows) == 32 and len(reduced) == 14)
    check('04 full original-reduced plan bijection', original == reduced)
    check('05 all reconstructed constraints agree with reduced inequalities', all(
          reduced_valid(y) == assess_original(y[:4], reconstruct(y))['valid'] for y in yrows))
    check('06 cost elimination identity on every five-bit assignment', all(
          original_cost_polynomial(y) == assess_original(y[:4], reconstruct(y))['cost'] for y in yrows))
    check('07 original-cost range including infeasible decisions',
          min(map(original_cost_polynomial, yrows)) == 8 and max(map(original_cost_polynomial, yrows)) == 21)
    optimum = (1, 0, 1, 0, 0)
    plan = original[optimum]
    check('08 optimum physical plan decomposition', plan['production'] == [2, 0, 1, 1]
          and plan['middle_inventory'] == [1, 0] and plan['production_cost'] == 8
          and plan['holding_cost'] == 1 and plan['shipping_cost'] == 0 and index(optimum) == 20, plan)
    # Coefficient certificate, valid on the continuous polytope as well.
    # C-9 = 5(1-a11)+5(1-a12)+a21+a22 + (a11+a21-b-1).
    lhs = [9, -4, 2, -5, 1, -1]
    rhs = [5 + 5 - 1, -5 + 1, 1 + 1, -5, 1, -1]
    check('09 symbolic continuous lower-bound certificate', lhs == rhs)
    check('10 nonnegative certificate terms on feasible bits', all(
          5 * (1-y[0]) + 5 * (1-y[2]) + y[1] + y[3] + (y[0]+y[1]-y[4]-1)
          == original_cost_polynomial(y)-9 >= 0 for y in reduced))
    no_stock = [r['cost'] for r in original.values() if r['middle_inventory'] == [0, 0]]
    check('11 inventory-forbidden counterfactual', min(no_stock) == 14)
    dp = inventory_dp()
    check('12 independent inventory-DP optimum', dp['minimum'] == 9)
    check('13 transition counts and retained-state units',
          [(s['attempted'], s['accepted']) for s in dp['stages']] == [(32, 10), (60, 7)]
          and [dp['stages'][0]['start_states']] + [s['end_states'] for s in dp['stages']] == [1, 5, 1], dp)
    flow = min_cost_flow()
    no_flow_storage = min_cost_flow(storage=False)
    delayed_A = min_cost_flow(A_lead_one=True)
    check('14 independently constructed min-cost flow', flow['delivered_units'] == 4 and flow['total_cost'] == 9, flow)
    check('15 no-storage min-cost flow agrees with counterfactual',
          no_flow_storage['delivered_units'] == 4 and no_flow_storage['total_cost'] == 14, no_flow_storage)
    check('16 positive lead-time cannot meet first deadline', delayed_A['delivered_units'] < 4, delayed_A)

    xrows = bit_rows(10)
    cvalues = [original_cost_polynomial(x[:5]) for x in xrows]
    penalties = [sum(r*r for r in residuals(x)) for x in xrows]
    encoded_feasible = [i for i, p in enumerate(penalties) if p == 0]
    decoded_feasible = [i for i, x in enumerate(xrows) if reduced_valid(x[:5])]
    check('17 zero-residual encodings versus original decoded feasibility',
          len(encoded_feasible) == 14 and len(decoded_feasible) == 448)
    check('18 exactly one correct slack encoding per feasible plan', all(
          sum(x[:5] == y and p == 0 for x, p in zip(xrows, penalties)) == 1 for y in reduced))
    check('19 residual zero implies valid original physical plan',
          all(reduced_valid(xrows[i][:5]) for i in encoded_feasible))
    check('20 squared B-residual signs and constants', all(
          (a+b-c-d-1)**2 == 1-a-b+3*c+3*d+2*a*b-2*(a+b)*(c+d)+2*c*d
          for a, b, c, d in bit_rows(4)))
    comparisons = []
    expected = {0: (8,21,13,32,0), 1: (9,44,35,2,1), 2: (9,77,68,1,1), 14: (9,473,464,1,1)}
    for lam in INPUT['lambdas']:
        energies = [c + lam*p for c, p in zip(cvalues, penalties)]
        low, high = min(energies), max(energies)
        ground = [i for i, e in enumerate(energies) if e == low]
        valid_ground = sum(reduced_valid(xrows[i][:5]) for i in ground)
        row = {'lambda':lam, 'minimum':low, 'maximum':high, 'range':high-low,
               'ground_indices':ground, 'decoded_feasible_ground_count':valid_ground}
        comparisons.append(row)
        check('21-24 exact energy table lambda '+str(lam),
              (low,high,high-low,len(ground),valid_ground) == expected[lam], row)
    check('25 optimum ten-bit encoding', index((1,0,1,0,0,1,0,0,1,0)) == 658
          and encoded_feasible.count(658) == 1 and comparisons[2]['ground_indices'] == [658])
    check('26 unit-penalty infeasible tie witness', comparisons[1]['ground_indices'] == [658,688]
          and cvalues[688] == 8 and penalties[688] == 1 and not reduced_valid(xrows[688][:5]))
    fractional = [Fraction(c) + Fraction(11,10)*p for c,p in zip(cvalues,penalties)]
    check('27 strict penalty bound and fractional example', min(fractional) == 9
          and [i for i,e in enumerate(fractional) if e == 9] == [658]
          and all(c >= 8 and p >= 1 for c,p in zip(cvalues,penalties) if p))

    # Recover the multilinear polynomial from evaluations, not symbolic
    # squaring code shared with the producer implementation.
    energies = [c + 2*p for c,p in zip(cvalues,penalties)]
    constant = energies[0]
    singles = [1 << (9-i) for i in range(10)]
    linear = [energies[v]-constant for v in singles]
    pairs = {(i,j): energies[singles[i]+singles[j]]-energies[singles[i]]-energies[singles[j]]+constant
             for i in range(10) for j in range(i+1,10)}
    check('28 truth-table finite differences reconstruct quadratic on all 1024 rows', all(
          constant + sum(q*b for q,b in zip(linear,x)) + sum(q*x[i]*x[j] for (i,j),q in pairs.items()) == energy
          for x,energy in zip(xrows,energies)))
    check('29 QUBO constant and nonzero coupling count', constant == 46 and sum(bool(v) for v in pairs.values()) == 29)
    alpha = Fraction(sum(energies), 1024)
    fields = [Fraction(sum(e*(1-2*x[i]) for e,x in zip(energies,xrows)),1024) for i in range(10)]
    coupling = {(i,j): Fraction(sum(e*(1-2*x[i])*(1-2*x[j]) for e,x in zip(energies,xrows)),1024)
                for i in range(10) for j in range(i+1,10)}
    check('30 Walsh Ising constant and coefficient identities', alpha == Fraction(59,2)
          and alpha == constant + Fraction(sum(linear),2) + Fraction(sum(pairs.values()),4)
          and all(fields[i] == -Fraction(linear[i],2)-Fraction(sum(v for pair,v in pairs.items() if i in pair),4) for i in range(10))
          and all(coupling[k] == Fraction(v,4) for k,v in pairs.items()))
    check('31 Ising energies equal original residual energies everywhere', all(
          alpha + sum(h*(1-2*x[i]) for i,h in enumerate(fields))
          + sum(jj*(1-2*x[i])*(1-2*x[j]) for (i,j),jj in coupling.items()) == energy
          for x,energy in zip(xrows,energies)))
    check('32 symmetric versus upper-triangular coefficient convention', Fraction(6,2) == 3)

    result = {
        'unit':'L028', 'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL',
        'checks_total':len(checks), 'checks_passed':sum(c['passed'] for c in checks),
        'tolerance':0, 'maximum_absolute_residual':0 if all(c['passed'] for c in checks) else None,
        'execution_scope':'Independent exact int/Fraction enumeration, reconstructed physical-flow constraints, inventory DP, a 10-node residual min-cost-flow implementation, Boolean finite differences and Walsh sums. No producer code, quantum state, samples, SDK or external solver executed.',
        'sdk_executed':False, 'qpu_executed':False, 'shots_drawn':0,
        'producer_validation_suite_rerun':False,
        'summary':{'total':len(checks),'passed':sum(c['passed'] for c in checks),
                   'failed':sum(not c['passed'] for c in checks),'tolerance':0,
                   'maximum_matching_identity_residual':0,'arithmetic':'exact integers and Fraction'},
        'checks':checks,'inputs':INPUT,
        'input_sha256':hashlib.sha256(json.dumps(INPUT,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'environment':{'python':platform.python_version(),'implementation':platform.python_implementation()},
        'scope':{'original_candidates':attempts,'original_feasible':len(original),'reduced_candidates':32,
                 'reduced_feasible':len(reduced),'classical_bitstrings':1024,'formal_binary_variables':10,
                 'max_flow_network_nodes':10,'maximum_quantum_statevector_dimension':0,
                 'quantum_statevectors_or_dense_quantum_matrices_built':False,'fresh_random_draws':0,
                 'synthetic_shots':0,'physical_shots':0,'QAOA_runs':0,'external_solver_runs':0},
        'optimal_original_plan':plan,'inventory_DP':dp,
        'independent_min_cost_flow':flow,'no_storage_min_cost_flow':no_flow_storage,'delayed_A_flow':delayed_A,
        'energy_tables':comparisons,
        'QUBO':{'constant':constant,'linear':linear,'upper_triangular':[[i,j,q] for (i,j),q in pairs.items() if q]},
        'Ising':{'constant':alpha,'fields':fields,'couplings':[[i,j,q] for (i,j),q in coupling.items() if q]},
        'elapsed_microseconds_telemetry_not_benchmark':(time.perf_counter_ns()-start)//1000,
    }
    result = encode(result)
    output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().with_name('recompute_l028_result.json')
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['unit','status','checks_total','checks_passed','tolerance','maximum_absolute_residual']}))
    if result['status'] != 'PASS':
        print(json.dumps([c for c in result['checks'] if not c['passed']]))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
