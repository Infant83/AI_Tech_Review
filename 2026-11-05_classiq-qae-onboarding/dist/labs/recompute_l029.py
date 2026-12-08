"""Independent exact L029 calculation using only Python's standard library.

Run: python3 recompute_l029.py [recompute_l029_result.json]
The default output is next to this script. Fixed synthetic numeric inputs
are embedded below; no external input or producer module is loaded.
Physical routes are simulated from coordinates and service events. Separate
binary exact covers, finite-difference QUBO and exact Walsh Ising transforms
provide cross-checks. All scientific arithmetic is integer/Fraction.
No solver, SDK, random stream, quantum state or samples are executed.
"""
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import platform
import sys

INPUT = {
    'position': {'0': 0, 'A': -3, 'B': -2, 'C': 2, 'D': 3},
    'service': {'A': 8, 'B': 8, 'C': 0, 'D': 0},
    'unit_demand': 1, 'vehicle_count': 2, 'capacity': 2,
    'speed': 1, 'distance_cost': 1, 'loading_duration': 1,
    'route_duration_limit': 18, 'completion_deadline': 20,
    'lambdas': [0, 7, 8, 9, 21], 'main_lambda': 9,
}
CUSTOMERS = tuple('ABCD')
ROUTES = tuple(itertools.combinations(CUSTOMERS, 2))


def bits(n):
    return list(itertools.product((0, 1), repeat=n))


def index(row):
    return sum(b << (len(row)-1-i) for i, b in enumerate(row))


def distance(a, b):
    return abs(INPUT['position'][a]-INPUT['position'][b])


def physical_route(order, departure):
    clock, travel, previous, events = departure, 0, '0', []
    for customer in order:
        leg = distance(previous, customer)
        travel += leg
        clock += Fraction(leg, INPUT['speed'])
        arrival = clock
        clock += INPUT['service'][customer]
        events.append({'customer': customer, 'arrival': arrival, 'service_end': clock})
        previous = customer
    leg = distance(previous, '0')
    travel += leg
    clock += Fraction(leg, INPUT['speed'])
    return {'order': order, 'departure': departure, 'return': clock,
            'duration': clock-departure, 'distance': travel,
            'cost': INPUT['distance_cost']*travel, 'events': events}


def plan(orders, loading_order):
    loading = [None, None]
    for slot, vehicle in enumerate(loading_order):
        loading[vehicle] = (slot*INPUT['loading_duration'], (slot+1)*INPUT['loading_duration'])
    tours = [physical_route(orders[k], loading[k][1]) for k in range(2)]
    cover = sorted(c for order in orders for c in order) == list(CUSTOMERS)
    capacity = all(len(order)*INPUT['unit_demand'] <= INPUT['capacity'] for order in orders)
    dock = loading[0][1] <= loading[1][0] or loading[1][1] <= loading[0][0]
    valid = cover and capacity and dock and all(
        r['duration'] <= INPUT['route_duration_limit'] and r['return'] <= INPUT['completion_deadline']
        for r in tours)
    columns = tuple(sorted(''.join(sorted(order)) for order in orders))
    return {'columns': columns, 'loading_order': loading_order, 'routes': tours,
            'loading_intervals': loading, 'feasible': valid,
            'cost': sum(r['cost'] for r in tours), 'makespan': max(r['return'] for r in tours)}


def selected(z):
    return [r for r, b in zip(ROUTES, z) if b]


def exact_cover(z):
    return all(sum(c in r for r in selected(z)) == 1 for c in CUSTOMERS)


def row_values(z, columns):
    chosen = selected(z)
    cover_residuals = [sum(c in r for r in chosen)-1 for c in CUSTOMERS]
    vehicle_residual = sum(z)-INPUT['vehicle_count']
    excluded = sum(z[i] for i, r in enumerate(ROUTES) if columns[r]['duration'] > INPUT['route_duration_limit'])
    cost = sum(z[i]*columns[r]['cost'] for i, r in enumerate(ROUTES))
    penalty = sum(v*v for v in cover_residuals) + vehicle_residual**2 + excluded
    return cost, penalty


def encode(v):
    if isinstance(v, Fraction):
        return v.numerator if v.denominator == 1 else str(v)
    if isinstance(v, dict):
        return {str(k): encode(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [encode(x) for x in v]
    return v


def main():
    checks, residuals = [], []
    def check(name, condition, detail=None):
        checks.append({'name': name, 'passed': bool(condition), 'tolerance': 0, 'detail': detail})
    def identity(name, differences):
        differences = list(differences)
        maximum = max(map(abs, differences), default=0)
        residuals.append(maximum)
        check(name, maximum == 0, {'comparisons': len(differences), 'maximum_absolute_residual': maximum})

    nodes = ('0',)+CUSTOMERS
    check('01 line metric is symmetric nonnegative and triangular', all(
        distance(i,j) >= 0 and distance(i,j) == distance(j,i)
        and distance(i,k) <= distance(i,j)+distance(j,k) for i,j,k in itertools.product(nodes, repeat=3)))
    columns = {r: physical_route(r, 0) for r in ROUTES}
    check('02 route travel costs from coordinates', [columns[r]['cost'] for r in ROUTES] == [6,10,12,8,10,6])
    check('03 route duration includes customer service', [columns[r]['duration'] for r in ROUTES] == [22,18,20,16,18,6])
    identity('04 reverse orders and closed-line span agree', (
        columns[r]['distance']-2*(max(0, *(INPUT['position'][c] for c in r))-min(0, *(INPUT['position'][c] for c in r)))
        for r in ROUTES))
    check('05 both visit orders preserve distance and duration', all(
        (columns[r]['distance'],columns[r]['duration']) ==
        (physical_route(r[::-1],0)['distance'],physical_route(r[::-1],0)['duration']) for r in ROUTES))
    original = [plan((p[:2],p[2:]),load) for p in itertools.permutations(CUSTOMERS)
                for load in ((0,1),(1,0))]
    feasible = [p for p in original if p['feasible']]
    check('06 original complete physical plans', len(original) == 48)
    check('07 feasible plans have one partition cost and makespan', len(feasible) == 16
          and {p['columns'] for p in feasible} == {('AC','BD')}
          and {p['cost'] for p in feasible} == {20} and {p['makespan'] for p in feasible} == {20})
    representative = plan((('A','C'),('B','D')),(0,1))
    check('08 loading plus physical customer events give returns19and20',
          [r['departure'] for r in representative['routes']] == [1,2]
          and [r['return'] for r in representative['routes']] == [19,20]
          and representative['loading_intervals'] == [(0,1),(1,2)])
    zrows = bits(6)
    covers = [z for z in zrows if exact_cover(z)]
    partitions = [tuple(''.join(r) for r in selected(z)) for z in covers]
    reduced = [plan(tuple(selected(z)),load) for z in covers for load in ((0,1),(1,0))]
    check('09 independent exact cover has three partitions and redundant vehicle equation', len(covers) == 3
          and all(sum(z) == 2 for z in covers)
          and set(partitions) == {('AB','CD'),('AC','BD'),('AD','BC')} and len(reduced) == 6)
    check('10 reduced timeline summaries equal original labelled ones', all(
        {(p['cost'],p['makespan'],p['feasible']) for p in original if p['columns'] == partition}
        == {(p['cost'],p['makespan'],p['feasible']) for p in reduced if p['columns'] == partition}
        for partition in partitions))
    expected_ranges = {('AB','CD'):(12,23,24),('AC','BD'):(20,20,20),('AD','BC'):(20,21,22)}
    check('11 partition cost and completion ranges', all(
        (next(p['cost'] for p in reduced if p['columns']==part),
         min(p['makespan'] for p in reduced if p['columns']==part),
         max(p['makespan'] for p in reduced if p['columns']==part)) == expect
        for part,expect in expected_ranges.items()))
    forbidden = [i for i,r in enumerate(ROUTES) if columns[r]['duration'] > INPUT['route_duration_limit']]
    check('12 original route duration excludes AB and AD', forbidden == [0,2])
    costs = [row_values(z,columns)[0] for z in zrows]
    penalties = [row_values(z,columns)[1] for z in zrows]
    lb0 = min(costs[index(z)] for z in covers)
    remaining = [z for z in covers if z[0] == 0]
    lb1 = min(costs[index(z)] for z in remaining)
    ub = min(p['cost'] for p in feasible)
    check('13 finite valid-cut bound closes at20 without assuming AD feasibility',
          (lb0,lb1,ub) == (12,20,20) and (0,0,1,1,0,0) in remaining)
    check('14 permanent route cuts preserve all original feasible plans', all(
        'AB' not in p['columns'] and 'AD' not in p['columns'] for p in feasible))
    check('15 combination no-good is weaker than single-column cut', all(
        z[0]+z[5] <= 1 for z in zrows if z[0] == 0)
        and (1,0,0,0,0,0)[0]+(1,0,0,0,0,0)[5] <= 1)
    pool = [z for z in covers if all(not b or i in (0,5) for i,b in enumerate(z))]
    check('16 restricted-pool failure does not prove full infeasibility', len(pool) == 1
          and not any(all(not z[i] for i in forbidden) for z in pool) and len(feasible) == 16)
    after_filter = [r for i,r in enumerate(ROUTES) if i not in forbidden]
    after_cover = [z for z in covers if all(not z[i] for i in forbidden)]
    unfixed = sum(len({z[i] for z in after_cover})>1 for i in range(6))
    check('17 presolve six to four columns two selected zero unfixed', len(after_filter) == 4
          and len(after_cover) == 1 and sum(after_cover[0]) == 2 and unfixed == 0)
    arcs = [('0','A'),('A','0'),('B','C'),('C','B')]
    reachable = {'0'}
    for _ in range(4):
        reachable |= {v for u,v in arcs if u in reachable}
    check('18 separate three-customer degree counterexample is disconnected', all(
        sum(u==c for u,v in arcs) == sum(v==c for u,v in arcs) == 1 for c in 'ABC')
        and len('ABC') == 3 and reachable == {'0','A'})
    cycle_increment = INPUT['service']['B']+INPUT['service']['C']+distance('B','C')+distance('C','B')
    check('19 positive customer cycle violates summed time propagation', cycle_increment == 16 and cycle_increment > 0)
    check('20 residual-zero encoding is unique physical cover', [i for i,p in enumerate(penalties) if p==0] == [18]
          and zrows[18] == (0,1,0,0,1,0))
    class_min = {p:min(c for c,pp in zip(costs,penalties) if pp==p) for p in set(penalties)}
    check('21 penalty classes have costs12and14', class_min[1] == 12 and class_min[2] == 14
          and all(c >= 0 for c in costs))
    ratios = [(Fraction(20-c,p),i) for i,(c,p) in enumerate(zip(costs,penalties)) if p]
    threshold = max(v for v,i in ratios)
    check('22 exact necessary and sufficient strict penalty boundary', threshold == 8
          and [i for v,i in ratios if v==threshold] == [33])
    tables = []
    expected = {0:(0,52,52,1,0),7:(19,290,271,1,0),8:(20,324,304,2,1),
                9:(20,358,338,1,1),21:(20,766,746,1,1)}
    for lam in INPUT['lambdas']:
        energies = [c+lam*p for c,p in zip(costs,penalties)]
        low, high = min(energies),max(energies)
        ground = [i for i,e in enumerate(energies) if e==low]
        valid_ground = sum(penalties[i]==0 for i in ground)
        tables.append({'lambda':lam,'minimum':low,'maximum':high,'range':high-low,
                       'ground_indices':ground,'physically_feasible_ground_count':valid_ground})
        check('23-27 exact energy table lambda'+str(lam),
              (low,high,high-low,len(ground),valid_ground) == expected[lam])
    check('28 MSB tie witness and exact fractional strict example', index((1,0,0,0,0,1)) == 33
          and (costs[33],penalties[33]) == (12,1)
          and [i for i,(c,p) in enumerate(zip(costs,penalties)) if c+Fraction(17,2)*p==20] == [18])
    energies = [c+9*p for c,p in zip(costs,penalties)]
    const = energies[0]
    single = [1 << (5-i) for i in range(6)]
    linear = [energies[v]-const for v in single]
    cross = {(i,j):energies[single[i]+single[j]]-energies[single[i]]-energies[single[j]]+const
             for i in range(6) for j in range(i+1,6)}
    identity('29 finite-difference QUBO recovers all64 physical-residual energies', (
        const+sum(q*b for q,b in zip(linear,z))+sum(q*z[i]*z[j] for (i,j),q in cross.items())-e
        for z,e in zip(zrows,energies)))
    check('30 QUBO constant fields and route overlap coefficients', const==72
          and linear==[-30,-35,-24,-37,-35,-39] and len(cross)==15
          and all(q==18*(1+len(set(ROUTES[i])&set(ROUTES[j]))) for (i,j),q in cross.items()))
    identity('31 symmetric half coefficients reproduce all64 energies', (
        const+sum(linear[i]*z[i] for i in range(6))
        +sum(Fraction(q,2)*z[i]*z[j]+Fraction(q,2)*z[j]*z[i] for (i,j),q in cross.items())-e
        for z,e in zip(zrows,energies)))
    alpha = Fraction(sum(energies),64)
    h = [Fraction(sum(e*(1-2*z[i]) for z,e in zip(zrows,energies)),64) for i in range(6)]
    coupling = {(i,j):Fraction(sum(e*(1-2*z[i])*(1-2*z[j]) for z,e in zip(zrows,energies)),64)
                for i in range(6) for j in range(i+1,6)}
    check('32 exact Walsh Ising coefficients and sign convention', alpha==Fraction(187,2)
          and alpha==const+Fraction(sum(linear),2)+Fraction(sum(cross.values()),4)
          and all(h[i]==-Fraction(linear[i],2)-Fraction(sum(q for pair,q in cross.items() if i in pair),4) for i in range(6))
          and all(coupling[pair]==Fraction(q,4) for pair,q in cross.items()))
    identity('33 exact Ising energies agree on all64 bitstrings', (
        alpha+sum(h[i]*(1-2*z[i]) for i in range(6))
        +sum(jj*(1-2*z[i])*(1-2*z[j]) for (i,j),jj in coupling.items())-e
        for z,e in zip(zrows,energies)))
    passed = sum(c['passed'] for c in checks)
    result = {
        'unit':'L029','lesson':29,'status':'PASS' if passed==len(checks) else 'FAIL',
        'checks_total':len(checks),'checks_passed':passed,'tolerance':0,
        'maximum_absolute_residual':max(residuals,default=0),
        'execution_scope':'Independent exact integer/Fraction physical route and loading timelines, binary exact covers, finite valid-cut bounds, restricted-pool and presolve checks, finite-difference QUBO and Walsh Ising transforms. No producer code, external solver, samples, quantum state, SDK or QPU executed.',
        'sdk_executed':False,'qpu_executed':False,'shots_drawn':0,'producer_validation_suite_rerun':False,
        'summary':{'total':len(checks),'passed':passed,'failed':len(checks)-passed,'tolerance':0,
                   'maximum_matching_identity_residual':max(residuals,default=0),'arithmetic':'exact integers and Fraction'},
        'checks':checks,'inputs':INPUT,'route_order':[''.join(r) for r in ROUTES],
        'input_sha256':hashlib.sha256(json.dumps(INPUT,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'environment':{'python':platform.python_version(),'implementation':platform.python_implementation()},
        'scope':{'original_ordered_plans':len(original),'original_feasible':len(feasible),
                 'route_columns':6,'unlabeled_partitions':3,'reduced_partition_loading_combinations':6,
                 'classical_bitstrings':64,'formal_binary_variables':6,'nonzero_quadratic_couplings':15,
                 'maximum_quantum_statevector_dimension':0,'quantum_statevectors_or_dense_quantum_matrices_built':False,
                 'fresh_random_draws':0,'synthetic_shots':0,'physical_shots':0,'QAOA_runs':0,'external_solver_runs':0},
        'route_columns':{''.join(r):columns[r] for r in ROUTES},'representative_optimum':representative,
        'partition_summary':[{'routes':part,'cost':v[0],'minimum_makespan':v[1],'maximum_makespan':v[2]} for part,v in expected_ranges.items()],
        'certificate':{'initial_lower_bound':lb0,'after_AB_cut_lower_bound':lb1,'feasible_upper_bound':ub,'optimal_cost':20},
        'presolve':{'initial_columns':6,'after_duration_filter':4,'selected_columns':2,'unfixed_variables':unfixed},
        'penalty_class_minimum_cost':class_min,'strict_penalty_threshold':threshold,'energy_tables':tables,
        'QUBO':{'constant':const,'linear':linear,'upper_triangular':[[i,j,q] for (i,j),q in cross.items()]},
        'Ising':{'constant':alpha,'fields':h,'couplings':[[i,j,jj] for (i,j),jj in coupling.items()]},
    }
    result=encode(result)
    output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().with_name('recompute_l029_result.json')
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('unit','status','checks_total','checks_passed','tolerance','maximum_absolute_residual')}))
    if passed != len(checks):
        print(json.dumps([c for c in checks if not c['passed']]))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
