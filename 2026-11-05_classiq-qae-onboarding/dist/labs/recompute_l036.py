#!/usr/bin/env python3
"""Independent L036 synthetic arithmetic. Standard library; no source-code imports.

Exact finite checks are distinguished from binary64 scalar design calculations.
The eight selected one-layer coefficients use a Hamming-distance sum, not a
full-state-vector evolution, SDK, quantum backend, RNG or measurement run.
"""
from fractions import Fraction as F
from itertools import product
import cmath
import json
import math
import platform

checks = []
float_residuals = []


def check(name, condition):
    checks.append({"name": name, "passed": bool(condition)})


def near(a, b, tol=1e-10):
    error = abs(a-b)
    float_residuals.append(error)
    return error <= tol


def dot(a, b):
    return sum((x*y for x, y in zip(a, b)), F(0))


def matvec(a, x):
    return [dot(row, x) for row in a]


def solve(a, b):
    rows = [[F(x) for x in row]+[F(v)] for row, v in zip(a, b)]
    n = len(rows)
    for j in range(n):
        k = next(i for i in range(j, n) if rows[i][j])
        rows[j], rows[k] = rows[k], rows[j]
        pivot = rows[j][j]
        rows[j] = [v/pivot for v in rows[j]]
        for i in range(n):
            if i != j:
                factor = rows[i][j]
                rows[i] = [x-factor*y for x, y in zip(rows[i], rows[j])]
    return [row[-1] for row in rows]


def raw(y):
    u = sum(y)-10
    v = y[1]+2*y[2]-14
    return sum(x*x for x in y), u*u+v*v


def energy(y, rho):
    g, violation = raw(y)
    return g+rho*violation


orders = list(product(range(16), repeat=3))
feasible = sorted((raw(y)[0], y) for y in orders if raw(y)[1] == 0)
K = [[1, 0, 0, 1, 0], [0, 1, 0, 1, 1], [0, 0, 1, 1, 2],
     [1, 1, 1, 0, 0], [0, 1, 2, 0, 0]]
rhs = [0, 0, 0, 1, F(7, 5)]
z = solve(K, rhs)
w, lam = z[:3], z[3:]
check("exact five-coordinate KKT solution and zero residual",
      z == [F(2, 15), F(1, 3), F(8, 15), -F(2, 15), -F(1, 5)]
      and matvec(K, z) == rhs)
null = [1, -2, 1]
check("orthogonal feasible direction yields the continuous lower bound",
      dot(w, null) == 0 and dot(w, w)/2 == F(31, 150)
      and all(dot([a+q*b for a, b in zip(w, null)],
                  [a+q*b for a, b in zip(w, null)])/2
              == F(31, 150)+3*q*q for q in [F(-2), F(-1, 3), F(0), F(3, 7), F(2)]))
probabilities = [a*a/dot(w, w) for a in w]
check("solution block mass and measurement probabilities differ from holdings",
      dot(w, w)/dot(z, z) == F(93, 106)
      and probabilities == [F(4, 93), F(25, 93), F(64, 93)]
      and sum(probabilities) == 1 and dot([0, 1, 2], probabilities) == F(51, 31))
rounding = [round(10*a) for a in w]
spares = [tuple(rounding[j]+(i == j) for j in range(3)) for i in range(3)]
check("rounding leaves nine lots and three spare choices have distinct returns",
      rounding == [1, 3, 5] and sum(rounding) == 9
      and [F(y[1]+2*y[2], 10) for y in spares] == [F(13, 10), F(7, 5), F(3, 2)])
check("finite nonnegative ten-lot domain contains exactly four target orders",
      len(orders) == 4096 and sum(sum(y) == 10 for y in orders) == 66
      and feasible == [(42, (1, 4, 5)), (44, (2, 2, 6)), (52, (0, 6, 4)), (58, (3, 0, 7))])
check("integer restriction and feasible runner-up gaps have different sizes",
      F(42, 200)-F(31, 150) == F(1, 300) and F(44-42, 200) == F(1, 100))
check("changed target fails at ten lots but twenty lots give a suboptimal witness",
      F(29, 20)*10 != int(F(29, 20)*10)
      and sum((1, 9, 10)) == sum((2, 7, 11)) == 20
      and 9+2*10 == 7+2*11 == 29
      and sum(x*x for x in (2, 7, 11)) == 174 < 182 == sum(x*x for x in (1, 9, 10)))


def decode(number):
    return tuple(sum(((number >> (4*i+j)) & 1)*(2**j) for j in range(4)) for i in range(3))


check("little-endian four-bit blocks bijectively represent all 4096 orders",
      {decode(x) for x in range(4096)} == set(orders)
      and decode(1 << 4) == (0, 1, 0) and decode(1 << 8) == (0, 0, 1))
minima = {}
for rho in [0, 3, 4, 5, 43]:
    r = [2**(k % 4) for k in range(12)]
    asset = [k//4 for k in range(12)]
    b = [asset[k]*r[k] for k in range(12)]
    h = [r[k]**2+rho*(r[k]**2+b[k]**2-20*r[k]-28*b[k]) for k in range(12)]
    pairs = [(k, l, 2*((asset[k] == asset[l])*r[k]*r[l]+rho*(r[k]*r[l]+b[k]*b[l])))
             for k in range(12) for l in range(k+1, 12)]
    correct = True
    for number in range(4096):
        bits = [(number >> k) & 1 for k in range(12)]
        expanded = 296*rho+sum(v*x for v, x in zip(h, bits))+sum(v*bits[k]*bits[l] for k, l, v in pairs)
        correct &= expanded == energy(decode(number), rho)
    check(f"exact constant linear and pair QUBO expansion on 4096 strings at rho={rho}", correct)
    scores = [(energy(y, rho), y) for y in orders]
    minimum = min(value for value, _ in scores)
    minima[str(rho)] = [minimum, [list(y) for value, y in scores if value == minimum]]
check("single B bit preserves the constant and half-matrix pair convention",
      energy((0, 1, 0), 5) == 1251 == 1480-229
      and 1+5*(1+1-20-28) == -229
      and 1+5*(1-20) == -94 and 2*5 == 10 == 5+5)
identity_valid = True
for y in orders:
    zz = [a-b for a, b in zip(y, (1, 3, 5))]
    e, s = sum(zz), zz[1]+2*zz[2]
    identity_valid &= energy(y, 4) == 43+dot(zz, zz)+4*e*e-6*e+4*s*(s-1)
check("integer penalty identity and exact threshold cover all 4096 orders",
      identity_valid and min(energy(y, 4) for y in orders) == 42
      and max(F(42-g, rr) for y in orders for g, rr in [raw(y)] if rr) == 4
      and minima['4'] == [42, [[1, 4, 5], [2, 3, 5]]])
check("strictly above four removes the tie while invalid and feasible runners-up differ",
      minima['5'] == minima['43'] == [42, [[1, 4, 5]]]
      and sorted(set(energy(y, 5) for y in orders))[1] == 43
      and all(raw(y)[1] for y in orders if energy(y, 5) == 43)
      and feasible[1][0] == 44)
uniform_mean = F(sum(energy(y, 5) for y in orders), 4096)
check("untrained probabilities include every invalid outcome in the denominator",
      uniform_mean == 2225 and F(len(feasible), 4096) == F(1, 1024)
      and F(1, 4096)/F(4, 4096) == F(1, 4))
n_hit = math.ceil(math.log(.05)/math.log1p(-1/4096))
check("independent optimum hit budget is the first integer reaching 95 percent",
      n_hit == 12270 and (n_hit-1)*math.log1p(-1/4096) > math.log(.05)
      and n_hit*math.log1p(-1/4096) <= math.log(.05))

losses = [F(0), F(2), F(5), F(12)]
P = [F(7, 10), F(1, 5), F(1, 20), F(1, 20)]
Q = [F(1, 2), F(1, 4), F(3, 20), F(1, 10)]
D, cap = F(49, 50), F(10)
payoff = [F(0), F(0), F(0), cap]
check("strict and inclusive exceedance differ exactly by boundary mass",
      sum(p for p, l in zip(P, losses) if l > 5) == F(1, 20)
      and sum(p for p, l in zip(P, losses) if l >= 5) == F(1, 10))


def risk(law, alpha):
    cumulative = F(0)
    for l, p in zip(losses, law):
        cumulative += p
        if cumulative >= alpha:
            q = l
            break
    es_formula = q+sum(p*max(l-q, 0) for l, p in zip(losses, law))/(1-alpha)
    remaining, tail_total = 1-alpha, F(0)
    for l, p in reversed(list(zip(losses, law))):
        amount = min(p, remaining)
        tail_total += l*amount
        remaining -= amount
    assert remaining == 0
    return q, es_formula, tail_total/(1-alpha)


check("exact discrete quantile and two independent ES constructions retain partial atoms",
      risk(P, F(9, 10)) == (2, F(17, 2), F(17, 2))
      and risk(P, F(17, 20)) == (2, F(19, 3), F(19, 3)))
shifted = [F(7, 10), F(19, 100), F(6, 100), F(1, 20)]
check("moving boundary mass changes 90 percent VaR while leaving ES fixed",
      risk(shifted, F(9, 10)) == (5, F(17, 2), F(17, 2)))
price, wrong = D*dot(Q, payoff), D*dot(P, payoff)
check("pricing law discount and flag probability give original currency values",
      price == F(49, 50) and wrong == F(49, 100)
      and dot(Q, [h/cap for h in payoff]) == F(1, 10)
      and (price-wrong)/F(1, 20) == F(49, 5))
tv = sum(abs(a-b) for a, b in zip(P, Q))/2
corner_shifts = [abs(D*dot([a-b for a, b in zip(P, Q)], hs)) for hs in product((0, cap), repeat=4)]
check("bounded-payoff total variation bound is tight on all 16 payoff vertices",
      max(corner_shifts) == D*cap*tv and abs(price-wrong) <= D*cap*tv)
theta = 2*math.asin(math.sqrt(.05))
check("known-probability RY scalar identity has the correct half angle",
      near(math.sin(theta/2)**2, .05) and near(math.cos(theta/2)**2, .95))
price_bounds = {}
for M in [256, 512, 1024]:
    point = 9.8*(2*math.pi*.3/M+math.pi**2/M**2)
    uniform = 9.8*(math.pi/M+math.pi**2/M**2)
    price_bounds[str(M)] = [point, uniform]
check("canonical AE pointwise and uniform currency budgets obey the stated contract",
      round(price_bounds['512'][0], 5) == .03645
      and [round(price_bounds[str(M)][1], 5) for M in [256, 512, 1024]] == [.12174, .06050, .03016]
      and price_bounds['512'][1] > .04 and price_bounds['1024'][1]+.01 < .05)
p0 = 8/math.pi**2
median = {str(n): sum(math.comb(n, j)*p0**j*(1-p0)**(n-j) for j in range(n//2+1, n+1))
          for n in [1, 3, 5, 7]}
check("independent median lower bound needs seven runs rather than rounded five",
      median['3'] < median['5'] < .95 < median['7']
      and round(median['5'], 6) == .949876 and round(median['7'], 6) == .972362)
mc_n = math.ceil(math.log(40)/(2*(.04/9.8)**2))
check("two-sided bounded-sample design count satisfies its sufficient inequality",
      mc_n == 110713 and 2*math.exp(-2*mc_n*(.04/9.8)**2) <= .05
      and 2*math.exp(-2*(mc_n-1)*(.04/9.8)**2) > .05)
check("expanded powers count preparations separately without duplicating G cost",
      sum(2**j for j in range(10)) == 1023
      and 7*1023 == 7161 and 7*(1+1023) == 7168)
upper = 1-.05**(1/59)
check("zero successes invert the fixed-n binomial model and do not imply impossibility",
      near((1-upper)**59, .05) and round(upper, 6) == .049508 and 0 < upper < .05)
check("doubling payoff and cap preserves amplitude and doubles currency outputs",
      dot(Q, [(2*h)/(2*cap) for h in payoff]) == F(1, 10)
      and D*dot(Q, [2*h for h in payoff]) == F(49, 25)
      and D*(2*cap) == 2*(D*cap))

# Matrix element of exp(-i beta sum X) depends only on Hamming distance d.
# Summing the 4096 cost phases for four outputs avoids a full state-vector run.
encoded = [decode(n) for n in range(4096)]
energies = [energy(y, 5) for y in encoded]
targets = [n for n, y in enumerate(encoded) if raw(y)[1] == 0]
optimal_target = encoded.index((1, 4, 5))
selected = []
for divisor, rounded_f, rounded_star in [(1024, 2.754, .731), (8192, 2.509, .635)]:
    gamma, beta = math.pi/divisor, -math.pi/8
    kernels = [math.cos(beta)**(12-d)*(-1j*math.sin(beta))**d for d in range(13)]
    amplitudes = {}
    for target in targets:
        terms = [cmath.exp(-1j*gamma*e)*kernels[bin(target ^ n).count('1')]
                 for n, e in enumerate(energies)]
        amplitudes[target] = complex(math.fsum(v.real for v in terms), math.fsum(v.imag for v in terms))/64
    pf = sum(abs(a)**2 for a in amplitudes.values())
    ps = abs(amplitudes[optimal_target])**2
    check(f"four selected scalar one-layer coefficients agree with rounded table at gamma=pi/{divisor}",
          round(1000*pf, 3) == rounded_f and round(1000*ps, 3) == rounded_star and 0 < ps <= pf <= 1)
    selected.append({'gamma_over_pi':f'1/{divisor}', 'beta_over_pi':'-1/8',
                     'feasible_probability':pf,'optimal_probability':ps})
check("selected optimal probability decreases between the two published angle settings",
      selected[1]['optimal_probability'] < selected[0]['optimal_probability'])

result = {
    'status':'PASS' if all(c['passed'] for c in checks) else 'FAIL',
    'python_version':platform.python_version(),
    'check_count':len(checks),'checks':checks,
    'scope':'Independent exact five-coordinate solve, finite order/QUBO arithmetic, discrete risk and price calculations, scalar confidence/resource budgets, and eight selected ideal one-layer scalar coefficients.',
    'source_author_validation_suite_rerun':False,'source_author_full_statevector_suite_rerun':False,
    'producer_scripts_executed':False,'SDK_QPU_RNG_or_measurements_run':False,'largest_matrix_dimension':5,
    'integer_order_assignments':4096,'QUBO_expansion_penalties':5,
    'QUBO_expansion_cases':4096*5,'selected_scalar_amplitudes':8,
    'exact_Fraction_solve_residual':0,'tolerance':1e-10,
    'maximum_float_identity_residual':max(float_residuals),
    'rounded_table_checks':'Match published rounding bins; no tolerance-based equality to rounded values.',
    'canonical':{'weights':[str(x) for x in w],'multipliers':[str(x) for x in lam],
                 'continuous_half_variance':'31/150','integer_optimum':[1,4,5],
                 'minima':minima,'uniform_mean_cost':str(uniform_mean)},
    'prices':{'correct':str(price),'wrong_law':str(wrong),'amplitude':'1/10'},
    'price_bounds':price_bounds,'median_success_bounds':median,
    'iid_hit95':n_hit,'zero_upper_59':upper,'Hoeffding_sufficient_count':mc_n,
    'selected_one_layer_coefficients':selected,
    'execution_scope':{'SDK_imports':0,'quantum_backend_runs':0,'quantum_device_runs':0,
        'full_statevector_simulations':0,'selected_ideal_qaoa_scalar_amplitude_evaluations':8,
        'AE_IQAE_HHL_algorithm_executions':0,'RNG_calls':0,'physical_shots':0,
        'market_requests':0,'external_solver_runs':0,'Lean_runs':0,'Rocq_runs':0},
    'boundaries':['No producer code imported or executed.','Eight selected ideal scalar coefficients are classical partial simulation, not measurement or full state-vector evolution.','The full fifteen-angle producer state-vector table and its mean costs were not rerun.','Sample, AE and resource budgets are analytic design calculations, not observed runtime or coverage.','Finite exact checks and algebraic review are not machine-checked universal proofs.']
}
print(json.dumps(result,ensure_ascii=False,indent=2))
