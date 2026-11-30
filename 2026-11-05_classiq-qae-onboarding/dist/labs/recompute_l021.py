#!/usr/bin/env python3
"""Independent finite classical checks for the L021 archival scientific review.

This program is separate from the source author's28-group program. It stores
only2x2/4x4 matrices and sums tiny theoretical probability supports. It does
not generate random or synthetic samples, execute shots, import an SDK,
construct a quantum-service request, or certify a general theorem for all inputs.
"""
import argparse
import cmath
import hashlib
import json
import math
import platform
from pathlib import Path

TOL = 1e-12


def mm(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def mv(a, v):
    return [sum(x * y for x, y in zip(row, v)) for row in a]


def adj(a):
    return [[complex(a[j][i]).conjugate() for j in range(len(a))] for i in range(len(a[0]))]


def add(a, b):
    return [[x + y for x, y in zip(ar, br)] for ar, br in zip(a, b)]


def mul(a, c):
    return [[c * x for x in row] for row in a]


def kron(a, b):
    return [[a[i][j] * b[k][l] for j in range(len(a[0])) for l in range(len(b[0]))]
            for i in range(len(a)) for k in range(len(b))]


def dot(u, v):
    return sum(complex(x).conjugate() * y for x, y in zip(u, v))


def expect(h, state):
    return dot(state, mv(h, state))


def trace(a):
    return sum(a[i][i] for i in range(len(a)))


def density(state):
    return [[x * complex(y).conjugate() for y in state] for x in state]


def rotate(pauli, theta):
    identity = [[1, 0], [0, 1]]
    return add(mul(identity, math.cos(theta / 2)), mul(pauli, -1j * math.sin(theta / 2)))


def energy(theta):
    return -0.2 + math.sin(theta) + 0.7 * math.cos(theta)


def gradient(theta):
    return math.cos(theta) - 0.7 * math.sin(theta)


def variance(theta, nx, nz):
    return math.cos(theta) ** 2 / nx + 0.49 * math.sin(theta) ** 2 / nz


def finite_energy_distribution(theta, count=2):
    """Theoretical count probabilities only; no measurement is sampled."""
    px, pz = (1 + math.sin(theta)) / 2, (1 + math.cos(theta)) / 2
    rows = []
    for kx in range(count + 1):
        for kz in range(count + 1):
            probability = (math.comb(count, kx) * px ** kx * (1 - px) ** (count - kx)
                           * math.comb(count, kz) * pz ** kz * (1 - pz) ** (count - kz))
            estimate = -0.2 + (2 * kx / count - 1) + 0.7 * (2 * kz / count - 1)
            rows.append((estimate, probability))
    return rows


def run():
    checks = []

    def eq(name, actual, expected):
        residual = abs(actual - expected)
        checks.append({"name": name, "kind": "identity", "residual": residual, "passed": residual <= TOL})

    def condition(name, passed, **values):
        checks.append({"name": name, "kind": "condition", "passed": bool(passed), **values})

    identity = [[1, 0], [0, 1]]
    x = [[0, 1], [1, 0]]
    y = [[0, -1j], [1j, 0]]
    z = [[1, 0], [0, -1]]
    h = [[0.5, 1], [1, -0.9]]
    r = math.sqrt(1.49)
    e0, e1 = -0.2 - r, -0.2 + r
    gamma = math.atan2(1, 0.7)
    optimum = gamma + math.pi
    for index, theta in enumerate([0, 0.37, -0.81, optimum]):
        state = mv(rotate(y, theta), [1, 0])
        eq("State%d norm" % index, dot(state, state), 1)
        eq("State%d matrix energy versus analytic expression" % index, expect(h, state), energy(theta))
        eq("State%d X expectation" % index, expect(x, state), math.sin(theta))
        eq("State%d Z expectation" % index, expect(z, state), math.cos(theta))
        condition("State%d variational upper bound" % index, energy(theta) >= e0 - TOL)
    eq("EX01 exact ansatz minimum", energy(optimum), e0)
    eq("EX01 Rz-only representation gap", 0.5 - e0, 0.7 + r)
    phi, theta = 0.47, 0.63
    state = mv(mm(rotate(z, phi), rotate(y, theta)), [1, 0])
    eq("Two-coordinate Bloch energy", expect(h, state), -0.2 + math.sin(theta) * math.cos(phi) + 0.7 * math.cos(theta))
    eq("Rz-only coordinate does not change energy", expect(h, mv(rotate(z, phi), [1, 0])), 0.5)
    h2 = add(mul(kron(z, z), -1), mul(kron(x, x), -0.6))
    bell_basis = [[1 / math.sqrt(2), 0, 0, 1 / math.sqrt(2)],
                  [1 / math.sqrt(2), 0, 0, -1 / math.sqrt(2)],
                  [0, 1 / math.sqrt(2), 1 / math.sqrt(2), 0],
                  [0, 1 / math.sqrt(2), -1 / math.sqrt(2), 0]]
    for index, (state, eigenvalue) in enumerate(zip(bell_basis, [-1.6, -0.4, 0.4, 1.6])):
        eq("H2 Bell%d eigenvector" % index, sum(abs(a - eigenvalue * b) ** 2 for a, b in zip(mv(h2, state), state)), 0)
    eq("EX02 product minimum attained", expect(h2, [1, 0, 0, 0]), -1)
    eq("EX02 product bound singular value", max(abs(c) for c in [0.6, 0, 1]), 1)
    eq("EX02 ansatz representation gap", -1 - (-1.6), 0.6)
    for index, theta in enumerate([0, 0.4, math.pi / 2]):
        state = [math.cos(theta / 2), 0, 0, math.sin(theta / 2)]
        eq("Entangled%d circuit state energy" % index, expect(h2, state), -1 - 0.6 * math.sin(theta))
    ground = [math.cos(optimum / 2), math.sin(optimum / 2)]
    eq("EX03 Hamiltonian quantum variance at ground", expect(mm(h, h), ground) - expect(h, ground) ** 2, 0)
    v_ground = variance(optimum, 1000, 1000)
    eq("EX03 separate-Pauli estimator variance", v_ground, 0.98 / 1.49 / 1000)
    eq("EX03 standard error", math.sqrt(v_ground), math.sqrt(0.0006577181208053691))
    hh = mul(add(x, z), 1 / math.sqrt(2))
    eq("X-basis readout via Hadamard", sum(abs(a - b) for ar, br in zip(mm(mm(hh, z), hh), x) for a, b in zip(ar, br)), 0)
    eq("ZZ andXX commute globally", sum(abs(v) for row in add(mm(kron(z,z),kron(x,x)),mul(mm(kron(x,x),kron(z,z)),-1)) for v in row), 0)
    condition("X andZ fail local commuting rule", abs(mm(x,z)[0][1] - mm(z,x)[0][1]) > 1)
    allocation_theta, total = 0.63, 2400
    wx, wz = abs(math.cos(allocation_theta)), 0.7 * abs(math.sin(allocation_theta))
    nx, nz = total * wx / (wx + wz), total * wz / (wx + wz)
    v_opt = variance(allocation_theta, nx, nz)
    eq("Known-variance continuous shot allocation minimum", v_opt, (wx + wz) ** 2 / total)
    condition("Optimal allocation improves equal allocation in selected case", v_opt < variance(allocation_theta, total / 2, total / 2))
    integer_nx = min([math.floor(nx), math.ceil(nx)], key=lambda n: variance(allocation_theta, n, total - n))
    condition("Integer allocation respects budget and continuous lower bound", integer_nx > 0 and total - integer_nx > 0 and variance(allocation_theta, integer_nx, total - integer_nx) >= v_opt - TOL)
    for index, theta in enumerate([0.17, 0.71, optimum]):
        worst_nx, worst_nz = total / 1.7, 0.7 * total / 1.7
        condition("Worst-case coefficient allocation bound%d" % index, variance(theta, worst_nx, worst_nz) <= 2.89 / total + TOL)
    eq("Ground weighted standard deviations are equal", abs(math.cos(optimum)), 0.7 * abs(math.sin(optimum)))
    rho = [[0.6, 0.2 + 0.1j], [0.2 - 0.1j, 0.4]]
    for index, pauli in enumerate([x, y, z]):
        theta = 0.37
        def objective(angle):
            gate = rotate(pauli, angle)
            return trace(mm(h, mm(mm(gate, rho), adj(gate))))
        gate = rotate(pauli, theta)
        rotated = mm(mm(gate, rho), adj(gate))
        derivative = -0.5j * trace(mm(h, add(mm(pauli, rotated), mul(mm(rotated, pauli), -1))))
        eq("Single-occurrence parameter shift for Pauli%d" % index,
           (objective(theta + math.pi / 2) - objective(theta - math.pi / 2)) / 2, derivative)
    eq("Single-gate shift at zero", (energy(math.pi / 2) - energy(-math.pi / 2)) / 2, 1)
    theta = 0.31
    shared = lambda a: energy(2 * a)
    true_shared_gradient = 2 * gradient(2 * theta)
    eq("EX04 naive shared-variable shift cancels", (shared(theta + math.pi / 2) - shared(theta - math.pi / 2)) / 2, 0)
    condition("EX04 shared-variable derivative not zero", abs(true_shared_gradient) > 0.5)
    eq("EX04 special double-angle correct shift", shared(theta + math.pi / 4) - shared(theta - math.pi / 4), true_shared_gradient)
    gatewise = ((energy(theta + math.pi / 2 + theta) - energy(theta - math.pi / 2 + theta))
                + (energy(theta + theta + math.pi / 2) - energy(theta + theta - math.pi / 2))) / 2
    eq("EX04 occurrence-wise chain rule", gatewise, true_shared_gradient)
    eq("EX04 derivative at zero", 2 * gradient(0), 2)
    for index, step in enumerate([0.1, 0.01]):
        fd = (energy(theta + step) - energy(theta - step)) / (2 * step)
        eq("Finite-difference exact sinc factor%d" % index, fd, math.sin(step) / step * gradient(theta))
    eq("Shift gradient independent energy variance", (0.49 / 1000 + 0.49 / 1000) / 4, 0.000245)
    fd_variance = lambda d: (variance(theta + d,1000,1000) + variance(theta - d,1000,1000)) / (4 * d*d)
    condition("Reducing finite-difference step amplifies fixed-budget variance", fd_variance(0.01) > 90 * fd_variance(0.1))
    eta = 0.2
    for index, theta in enumerate([0, 0.4, -1.1]):
        g = gradient(theta)
        condition("Exact-gradient descent bound%d" % index, energy(theta - eta*g) <= energy(theta) - eta*(1-r*eta/2)*g*g + TOL)
    gd_theta, updates = 0.0, 0
    gd_energies = [energy(gd_theta)]
    # Independent phase-form derivative; does not import the author's loop.
    while updates < 1000:
        g = -r * math.sin(gd_theta - gamma)
        if abs(g) <= 1e-10:
            break
        gd_theta -= eta * g
        updates += 1
        gd_energies.append(energy(gd_theta))
    eq("Independent GD stop-count check", updates, 89)
    condition("Independent exact GD descent and near-ground endpoint", all(b <= a + TOL for a,b in zip(gd_energies,gd_energies[1:])) and abs(energy(gd_theta)-e0) <= TOL and abs(gradient(gd_theta)) <= 1e-10)
    eq("EX05 maximum is stationary", gradient(gamma), 0)
    eq("EX05 maximum energy", energy(gamma), e1)
    condition("EX05 maximum has negative curvature", -math.sin(gamma) - 0.7*math.cos(gamma) < 0)
    sigma = 0.1
    for index, theta in enumerate([0.3,optimum]):
        g = gradient(theta)
        mean_energy = (energy(theta-eta*(g+sigma)) + energy(theta-eta*(g-sigma))) / 2
        upper = energy(theta) - eta*(1-r*eta/2)*g*g + r*eta*eta*sigma*sigma/2
        condition("Finite two-point noisy-gradient expectation bound%d" % index, mean_energy <= upper + TOL)
    for index, p in enumerate([0.1,0.5,1.0]):
        rho_p = add(mul(density(ground),1-p),mul(identity,p/2))
        eq("Depolarizing physical-state energy%d" % index, trace(mm(rho_p,h)), -0.2-(1-p)*r)
        condition("Depolarizing state remains above ground%d" % index, trace(mm(rho_p,h)).real >= e0-TOL)
    eq("EX06 depolarization p0.1 minimum", -0.2-0.9*r, -1.2985900054160333)
    qx, qz = 0.05, 0.15
    lx,lz = 1-2*qx,1-2*qz
    eq("EX06 readout sine coefficient", lx, 0.9)
    eq("EX06 readout cosine coefficient", 0.7*lz, 0.49)
    readout_theta = math.atan2(lx,0.7*lz)+math.pi
    condition("Anisotropic readout changes minimizing angle", abs(math.sin(readout_theta-optimum)) > 0.1)
    mu = math.sin(0.37)
    eq("Known readout correction restores expectation", lx*mu/lx, mu)
    condition("Readout correction increases finite mean variance", (1-(lx*mu)**2)/(1000*lx*lx) > (1-(lx*mu)**2)/1000)
    condition("Corrected finite outcome need not satisfy variational bound", -0.2-1/lx-0.7/lz < e0)
    distributions = [finite_energy_distribution(t,2) for t in [optimum,optimum+0.3]]
    for index,(theta,rows) in enumerate(zip([optimum,optimum+0.3],distributions)):
        mean = sum(v*p for v,p in rows)
        var = sum((v-mean)**2*p for v,p in rows)
        eq("Finite support%d probability mass" % index,sum(p for _,p in rows),1)
        eq("Finite support%d unbiased energy" % index,mean,energy(theta))
        eq("Finite support%d estimator variance" % index,var,variance(theta,2,2))
    below = sum(p for v,p in distributions[0] if v < e0)
    condition("Finite Pauli estimator can fall below true ground", below > 0)
    eq("All-minus estimate", -0.2-1-0.7, -1.9)
    expected_selected,expected_true_selected,probability = 0.0,0.0,0.0
    for a,pa in distributions[0]:
        for b,pb in distributions[1]:
            weight = pa*pb
            chosen = 0 if a <= b else 1
            expected_selected += weight*min(a,b)
            expected_true_selected += weight*energy([optimum,optimum+0.3][chosen])
            probability += weight
    eq("Two-candidate finite selection probability mass",probability,1)
    condition("Selection chooses favorable estimation noise",expected_selected < expected_true_selected-0.1)
    # Fresh independent supports have means equal to each fixed candidate energy.
    expected_holdout = 0.0
    for a,pa in distributions[0]:
        for b,pb in distributions[1]:
            chosen = 0 if a <= b else 1
            expected_holdout += pa*pb*sum(value*p for value,p in distributions[chosen])
    eq("Fresh holdout mean equals selected true-energy mean",expected_holdout,expected_true_selected)
    radius_per_term = math.sqrt(2*math.log(80)/1000)
    confidence_radius = 1.7*radius_per_term
    eq("EX07 per-term Hoeffding failure budget",2*math.exp(-1000*radius_per_term**2/2),0.025)
    gap = 2*r
    p_ground = 0.8
    mixed_energy = p_ground*e0+(1-p_ground)*e1
    eq("Known-gap population relation for two-level physical mixture",1-(mixed_energy-e0)/gap,p_ground)
    observed = mixed_energy+0.01
    lower_population = 1-(observed+confidence_radius-e0)/gap
    condition("EX07 confidence energy upper endpoint gives conservative population bound",0 <= lower_population <= p_ground)
    condition("Upper energy endpoint below ground diagnoses invalid confidence event",1-((e0-0.01)-e0)/gap > 1)
    eq("EX08 nominal gradient energy evaluations",2*3,6)
    eq("EX08 nominal shot total",20*(1+2*3)*2000+2000,282000)
    eq("Independent GD nominal gradient-only budget",(updates+1)*4000,360000)
    residuals=[c['residual'] for c in checks if c['kind']=='identity']
    return {'lesson':'L021','role':'independent archival scientific review',
            'scope':'Finite deterministic classical matrices, analytic derivatives and tiny theoretical probability sums; separate from the source author’s28-group program.',
            'runtime':{'implementation':platform.python_implementation(),'version':platform.python_version()},
            'tolerance':TOL,'maximum_dense_dimension':4,'random_draws':0,'physical_or_synthetic_shots':0,
            'finite_support_rows_per_candidate':9,'two_candidate_selection_pairs':81,
            'source_author_full_suite_or_cross_Python_reproduction_rerun':False,
            'SDK_import_model_synthesis_backend_QPU_DFT_physical_executed':False,
            'checks':checks,'check_groups':len(checks),'passed':sum(c['passed'] for c in checks),
            'failed':sum(not c['passed'] for c in checks),'maximum_identity_residual':max(residuals),
            'ground_energy':e0,'spectral_gap':gap,'ground_Pauli_estimator_variance_N1000_each':v_ground,
            'independent_GD_updates':updates,'independent_GD_gradient_evaluations':updates+1,
            'finite_selection_reported_mean':expected_selected,'finite_selected_true_energy_mean':expected_true_selected,
            'finite_independent_holdout_mean':expected_holdout,'Hoeffding_radius_N1000_each_failure0_05':confidence_radius,
            'limits':['Finite floating-point residuals are not a formal all-input certificate.',
                      'The theoretical finite distributions were enumerated, not sampled.',
                      'No large-random-circuit barren-plateau simulation or general VQE convergence proof was performed.',
                      'No measurement coverage, optimizer performance or physical device operation was verified.']}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=run()
    result['code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['check_groups','passed','failed','maximum_identity_residual']}))
    raise SystemExit(0 if result['failed']==0 else 1)
