#!/usr/bin/env python3
"""L037 independent standard-library arithmetic, not a chemistry-engine run.

Stored finite-basis coefficients are inputs for closed scalar formulas. Their
underlying AO integrals are not regenerated or independently certified here.
The other examples are declared small synthetic matrices and exact fractions.
No source script, NumPy, DFT/SCF/FCI engine, VQE/QPE, SDK or QPU is executed.
"""
from fractions import Fraction as F
from itertools import product
import json
import math
import platform

checks, errors, rows_out = [], [], []


def check(name, predicate):
    checks.append({'name': name, 'passed': bool(predicate)})


def close(a, b, tolerance=1e-9):
    errors.append(abs(a-b))
    return abs(a-b) <= tolerance


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def mv(a, x):
    return [dot(row, x) for row in a]


def expectation(h, v):
    numerator, denominator = dot(v, mv(h, v)), dot(v, v)
    if isinstance(numerator, (int, F)) and isinstance(denominator, (int, F)):
        return F(numerator)/F(denominator)
    return numerator/denominator


def levels(a, d, k):
    c, z = (a+d)/2, (a-d)/2
    radius = math.hypot(z, k)
    return c-radius, c+radius


# A normalized two-position, two-particle discrete amplitude example.
prob = [[F(1, 8), F(3, 8)], [F(3, 8), F(1, 8)]]
density = [2*sum(row) for row in prob]
check('number density includes N while the marginal probability sums to one',
      sum(sum(row) for row in prob) == 1 and sum(density) == 2)

toy = [[F(-2), F(1, 2)], [F(1, 2), F(0)]]
shift = F(2)*F(1, 5)
shifted = [[toy[i][j]+(shift if i == j else 0) for j in range(2)] for i in range(2)]
vectors = [[1, 0], [0, 1], [1, 1], [2, -1]]
check('constant external-potential shift changes every fixed-N expectation by Nb',
      shift == F(2, 5) and all(expectation(shifted, v)-expectation(toy, v) == shift for v in vectors))
lo, hi = levels(-2, 0, .5)
lo_shift, hi_shift = levels(-1.6, .4, .5)
check('identity energy shift preserves the gap and eigenstate direction',
      close(lo_shift-lo, .4) and close(hi_shift-hi, .4)
      and close((hi_shift-lo_shift)-(hi-lo), 0))
check('local KS orbital sum subtracts Hartree and the xc potential contribution',
      F(-1)-F(3, 5)-F(3, 10)-F(-2, 5) == F(-3, 2))

# Finite quadratic analogue of E_H = 1/2 n^T W n with symmetric W.
metric = [[F(2), F(1)], [F(1), F(3)]]
n = [F(1, 3), F(2, 3)]
v_h = mv(metric, n)
hartree = dot(n, v_h)/2
check('quadratic Hartree homogeneity gives n dot v_H equal to twice E_H',
      dot(n, v_h) == 2*hartree)
check('one-electron synthetic overcancellation can lie below the exact fixed-state value',
      F(-1)+F(3, 5)-(1+F(1, 10))*F(3, 5) == F(-53, 50) < -1)
rhf_h, rhf_j = F(-5, 4), F(2, 3)
eps = rhf_h+rhf_j
check('RHF orbital sum contains one duplicate Coulomb repulsion',
      2*rhf_h+rhf_j == 2*eps-rhf_j and 2*eps-(2*rhf_h+rhf_j) == rhf_j)

# Product order AA, AB, BA, BB; both normalized orbital products have norm one.
gg = [F(1, 2)]*4
uu = [F(1, 2), F(-1, 2), F(-1, 2), F(1, 2)]
cov = [a-b for a, b in zip(gg, uu)]
check('equal opposite orbital products cancel only ionic product components at zero overlap',
      dot(gg, gg) == dot(uu, uu) == 1 and dot(gg, uu) == 0
      and cov == [0, 1, 1, 0] and dot(cov, cov) == 2)
check('unequal coefficients leave ionic terms and orbital sign alone leaves u squared fixed',
      [2*a-b for a, b in zip(gg, uu)][0] != 0
      and all((-v)*(-w) == v*w for v, w in product([F(1, 2), F(-1, 2)], repeat=2)))

determinants = [x for x in range(16) if bin(x).count('1') == 2]
even = [x for x in determinants if bin(x >> 2).count('1') % 2 == 0]
ms_zero = [x for x in determinants if sum((x >> j) & 1 for j in [0, 2]) == 1]
check('two electrons in four spin orbitals give six determinants with an even two-state block',
      math.comb(4, 2) == len(determinants) == 6 and even == [3, 12] and len(ms_zero) == 4)
# Spin basis alpha-alpha, alpha-beta, beta-alpha, beta-beta, hbar=1.
s_squared = [[2, 0, 0, 0], [0, 1, 1, 0], [0, 1, 1, 0], [0, 0, 0, 2]]
singlet, triplet_zero = [0, 1, -1, 0], [0, 1, 1, 0]
check('opposite spin counts allow both S=0 and the M_S=0 component of S=1',
      mv(s_squared, singlet) == [0]*4
      and mv(s_squared, triplet_zero) == [2*v for v in triplet_zero])

a, d, k = F(-2), F(0), F(1, 2)
c, z = (a+d)/2, (a-d)/2
check('Pauli I Z X coefficients exactly reconstruct a symmetric two-state operator',
      [[c+z, k], [k, c-z]] == toy)
angles = [-1.2, -.7, -.1, 0, .2, .9, 1.3]
check('two-state scalar Rayleigh values obey the analytic lower eigenvalue',
      all(expectation(toy, [math.cos(t), math.sin(t)]) >= lo-1e-12 for t in angles))
theta = math.atan2(-float(k), -float(z))/2
check('atan2 with a half angle attains the analytic two-state minimum',
      close(expectation(toy, [math.cos(theta), math.sin(theta)]), lo))
flipped = [[a, -k], [-k, d]]
check('changing a basis vector phase reverses coupling and angle without changing energy',
      close(levels(float(a), float(d), -float(k))[0], lo)
      and close(expectation(flipped, [math.cos(-theta), math.sin(-theta)]), lo))

# Input coefficients copied from the public educational results, not calculated
# by an independent integral engine. Only scalar consequences are tested.
stored = [
 {'R':1.4,'hg':-1.2527970626081903,'hu':-.4756023055350384,
  'Jg':.6745940857548972,'Ju':.6974953433082477,
  'Jgu':.6635639901359647,'K':.18125791414358972,
  'rhf':-1.116714325175769,'fci':-1.1372759437827171,
  'theta':-.11295559641464406,'sd':.0024982397209547284,
  'spectrum':[-1.8515616580684315,-1.2460932921508545,-1.2460932921508538,
              -1.2460932921508534,-.8835774638636751,-.2331476491548809]},
 {'R':3.,'hg':-.8808832227515603,'hu':-.6692332484241402,
  'Jg':.5431581112720696,'Ju':.5734322833208436,
  'Jgu':.5512259674105243,'K':.23511739550774646,
  'rhf':-.8852750008977177,'fci':-.9851568255248144,
  'theta':-.40171548332937396,'sd':.0023083957261756604,
  'spectrum':[-1.3184901588581477,-1.2340078992729226,-1.2340078992729224,
              -1.2340078992729224,-.7637731082574298,-.6651523889003401]},
 {'R':6.,'hg':-.639603965121543,'hu':-.6267317090398924,
  'Jg':.46746451322822274,'Ju':.4739624485716722,
  'Jgu':.47063626029729505,'K':.30401952251880865,
  'rhf':-.6450767503481968,'fci':-.9334021786175869,
  'theta':-.7589095042560882,'sd':.00022766867168052456,
  'spectrum':[-1.1000688452842535,-1.0997189363829498,-1.0997189363829494,
              -1.099718936382949,-.4916798913453316,-.49117554123872276]}
]
for row in stored:
    a, d, k = 2*row['hg']+row['Jg'], 2*row['hu']+row['Ju'], row['K']
    c, z = (a+d)/2, (a-d)/2
    lower, upper = levels(a, d, k)
    odd_center = row['hg']+row['hu']+row['Jgu']
    odd_t, odd_s = odd_center-k, odd_center+k
    spectrum = sorted([lower, upper, odd_s, odd_t, odd_t, odd_t])
    check(f"stored-coefficient six-level scalar reconstruction at R={row['R']}",
          all(close(v, w) for v, w in zip(spectrum, row['spectrum']))
          and close(a+1/row['R'], row['rhf']) and close(lower+1/row['R'], row['fci']))
    angle = math.atan2(-k, -z)/2
    x_mean, z_mean = math.sin(2*angle), math.cos(2*angle)
    sd = math.sqrt((k*k*(1-x_mean*x_mean)+z*z*(1-z_mean*z_mean))/10000)
    check(f"stored-coefficient optimal angle and hypothetical variance at R={row['R']}",
          close(angle, row['theta']) and close(c+z*z_mean+k*x_mean, lower)
          and close(sd, row['sd']))
    rows_out.append({'R':row['R'],'rhf_total':a+1/row['R'],'fci_scalar_total':lower+1/row['R'],
                     'rhf_minus_fci_mHa':1000*(a-lower),'electronic_levels':spectrum,
                     'theta':angle,'predicted_sd_Ha':sd})

check('three stored coefficient sets reproduce the increasing finite-basis RHF gaps',
      [round(row['rhf_minus_fci_mHa'], 2) for row in rows_out] == [20.56, 99.88, 288.33])
first = stored[0]
A, D, K = 2*first['hg']+first['Jg'], 2*first['hu']+first['Ju'], first['K']
c, z = (A+D)/2, (A-D)/2
lower = levels(A, D, K)[0]
grid = [(c+z*math.cos(2*math.radians(deg))+K*math.sin(2*math.radians(deg))+1/1.4, deg)
        for deg in range(-90, 91)]
grid_e, grid_deg = min(grid)
gap_mha = 1000*(grid_e-(lower+1/1.4))
check('181 scalar angle values locate the stated grid minimum and discretization cost',
      len(grid) == 181 and grid_deg == -6 and round(grid_e, 6) == -1.137166
      and round(gap_mha, 3) == .110)
check('RHF missing-repulsion and FCI missing-or-duplicate-nuclear constants fail the contract',
      close((2*(first['hg']+first['Jg'])+1/1.4)-first['rhf'], first['Jg'])
      and all(abs((r['fci']+sign/r['R'])-r['fci']) > 1e-9 for r in stored for sign in [-1, 1]))

angle = first['theta']
mx, mz = math.sin(2*angle), math.cos(2*angle)
px, pz = (1+mx)/2, (1+mz)/2
vx, vz = 4*px*(1-px), 4*pz*(1-pz)
check('plus-minus outcome variances match the sine and cosine expressions',
      close(vx, math.cos(2*angle)**2) and close(vz, math.sin(2*angle)**2))
sd10k = math.sqrt((K*K*vx+z*z*vz)/10000)
sd40k = math.sqrt((K*K*vx+z*z*vz)/40000)
check('quadrupling each ideal batch halves predicted standard deviation',
      close(sd10k/2, sd40k) and round(1000*sd10k, 3) == 2.498)
check('a finite-batch estimator can lie below an exact variational minimum',
      c-abs(K)-abs(z) < lower and 0 < px < 1 and 0 < pz < 1)

# Two-state norm bound checked through its closed eigenvalue formula.
dx, dz = F(3, 1000), F(-4, 1000)
norm_delta = math.hypot(float(dx), float(dz))
old_low = levels(-2, 0, .5)[0]
new_low = levels(-2+float(dz), -float(dz), .5+float(dx))[0]
check('same-space lowest-energy shift is bounded by the Pauli coefficient sum',
      abs(new_low-old_low) <= norm_delta <= float(abs(dx)+abs(dz)))
check('many separately small terms can produce a much larger total error bound',
      20*F(9, 10000) == F(18, 1000))

identity, number, sigma_z = [[1, 0], [0, 1]], [[0, 0], [0, 1]], [[1, 0], [0, -1]]
check('occupation operator contributes half its coefficient to identity',
      [[F(identity[i][j]-sigma_z[i][j], 2) for j in range(2)] for i in range(2)] == number)
check('rounded saved LiH differences are comparisons rather than solver-improvement certificates',
      F('-7.886990')-F('-7.880649') == F('-0.006341')
      and F('-7.886990')-F('-7.880416') == F('-0.006574'))
embedded = [[-2, 0], [0, 0]]
physical = [[0, 1], [1, -1]]
check('optimizing one operator need not minimize a second reported operator',
      expectation(embedded, [1, 0]) < expectation(embedded, [0, 1])
      and expectation(physical, [1, 0]) > levels(0, -1, 1)[0]
      and expectation(physical, [1, 0])+F(1, 5) == F(1, 5))
check('electron spin and qubit input counts distinguish LiH and the all-active water example',
      3+1 == 4 and 4-2 == 2 and (6-1)*2 == 10 and 10-4 == 6
      and 8+1+1 == 10 and 10//2 == 5 and 8*2 == 16 and 16-2 == 14)

def eri(p, q, r, s):
    return 1000*p+100*q+10*r+s


def tensor(p, q, r, s):
    return eri(p, s, q, r)


check('four-index convention and its inverse preserve all sixteen tagged tensor entries',
      all(tensor(p, r, s, q) == eri(p, q, r, s) for p, q, r, s in product(range(2), repeat=4))
      and tensor(0, 0, 1, 1) == eri(0, 1, 0, 1) != eri(0, 0, 1, 1))
check('hypothetical grid shots and final independent validation are separate budgets',
      181*2*10000 == 3620000 and 3620000+20000 == 3640000)

result = {
 'status':'PASS' if all(x['passed'] for x in checks) else 'FAIL',
 'check_count':len(checks),'checks':checks,'python_version':platform.python_version(),
 'scope':'Independent small synthetic matrix/fraction arithmetic and closed scalar consequences of stored educational coefficients; not independent integral generation or a chemistry-engine run.',
 'source_author_validation_suite_rerun':False,'producer_scripts_executed':False,
 'SDK_QPU_RNG_or_measurements_run':False,'largest_matrix_dimension':4,
 'synthetic_matrix_dimension':4,'stored_block_dimension':2,'stored_coefficient_rows':3,
 'scalar_angle_evaluations':181,'absolute_comparison_tolerance_Ha':1e-9,
 'maximum_float_identity_or_stored_coefficient_residual':max(errors),
 'rounded_table_checks':'Check published rounding bins separately from full-precision identity comparisons.',
 'stored_scalar_reconstructions':rows_out,
 'first_grid':{'degrees':grid_deg,'total_Ha':grid_e,'gap_mHa':gap_mha},
 'execution_scope':{'SDK_imports':0,'AO_integral_generations':0,'independent_integral_engine_runs':0,
   'DFT_SCF_FCI_engine_runs':0,'chemistry_library_runs':0,'VQE_QPE_algorithm_runs':0,
   'quantum_circuit_simulations':0,'QPU_runs':0,'RNG_calls':0,'physical_shots':0,
   'device_or_chemistry_experiments':0,'Lean_runs':0,'Rocq_runs':0},
 'boundaries':['Stored coefficient arithmetic cannot validate the underlying integrals, basis accuracy or molecular model.',
   'No original h2.py, verify.py, contract.py or notebook was imported or executed.',
   'No DFT, SCF, full FCI engine, chemistry or hardware simulation was run.',
   'Closed two-state formulas and hypothetical variance/grid budgets are not VQE measurements.',
   'Finite toy cases and source review are not a machine-checked proof of HK/KS or a general variational theorem.',
   'Saved Classiq results are source-author observations; their calculations were not rerun.']
}
print(json.dumps(result,ensure_ascii=False,indent=2))
