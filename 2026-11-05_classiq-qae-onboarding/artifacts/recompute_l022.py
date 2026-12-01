#!/usr/bin/env python3
"""Independent finite classical checks for L022; Python standard library only.

This is an archival review implementation, not the source author's 26-group
program. It neither imports that program nor executes an SDK, a provider
simulator, random samples, shots, a quantum device or an industrial CFD solver.
The QPE calculation uses a Fourier/Walsh kernel on at most eight phase values;
it does not construct a joint gate-level circuit statevector.
"""

import argparse
import cmath
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import platform

TOL = 1e-12
CHECKS = []


def close(name, actual, expected, tol=TOL):
    residual = float(abs(actual - expected))
    CHECKS.append({"name": name, "kind": "identity", "passed": residual <= tol,
                   "absolute_residual": residual, "tolerance": tol})


def truth(name, condition):
    CHECKS.append({"name": name, "kind": "condition", "passed": bool(condition)})


def dot(a, b):
    return sum(complex(x).conjugate() * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(dot(a, a).real)


def mv(a, v):
    return [sum(x * y for x, y in zip(row, v)) for row in a]


def mm(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def adjoint(a):
    return [[complex(x).conjugate() for x in row] for row in zip(*a)]


def compare_vectors(name, actual, expected):
    close(name, max(abs(x - y) for x, y in zip(actual, expected)), 0)


def poisson_apply(v):
    """No dense matrix; retain rational arithmetic for rational inputs."""
    scale = (len(v) + 1) ** 2
    return [scale * (2 * x - (v[i-1] if i else 0)
                    - (v[i+1] if i+1 < len(v) else 0))
            for i, x in enumerate(v)]


def poisson_solve(rhs):
    """Fraction-valued Thomas elimination for the declared SPD stencil."""
    n = len(rhs)
    scale = (n+1) ** 2
    diagonal = [F(2)] * n
    right = [F(x) / scale for x in rhs]
    for i in range(1, n):
        ratio = -1 / diagonal[i-1]
        diagonal[i] += ratio
        right[i] -= ratio * right[i-1]
    result = [F(0)] * n
    result[-1] = right[-1] / diagonal[-1]
    for i in range(n-2, -1, -1):
        result[i] = (right[i] + result[i+1]) / diagonal[i]
    return result


def kernel(phi, size, k, ell):
    # Q_phi = inverse Fourier * phase diagonal * tensor Hadamards.
    # Compute a column on demand, avoiding a dense 8-by-8 array.
    return sum(cmath.exp(2j * math.pi * r * (phi - k / size))
               * (-1 if bin(r & ell).count("1") % 2 else 1)
               for r in range(size)) / size


def qpe_summary(m):
    size = 2**m
    values = [8 * (k if k < size/2 else k-size) / size for k in range(size)]
    filters = [0 if value == 0 else .5/value for value in values]
    phases = [1/8, 3/8]
    success_vectors = []
    second_moments = []
    for j, phi in enumerate(phases):
        amplitudes = [kernel(phi, size, k, 0) for k in range(size)]
        close("qpe_m%d_eigen%d_distribution" % (m, j),
              sum(abs(a)**2 for a in amplitudes), 1)
        v = [sum(kernel(phi, size, k, ell).conjugate() * filters[k] * amplitudes[k]
                 for k in range(size)) for ell in range(size)]
        moment = sum(abs(a)**2 * f*f for a, f in zip(amplitudes, filters))
        close("qpe_m%d_eigen%d_uncompute_norm" % (m, j), dot(v, v).real, moment)
        close("qpe_m%d_eigen%d_phase_zero_moment" % (m, j), v[0],
              sum(abs(a)**2 * f for a, f in zip(amplitudes, filters)))
        truth("qpe_m%d_eigen%d_nonnegative_leakage" % (m, j),
              moment - abs(v[0])**2 >= -TOL)
        success_vectors.append(v)
        second_moments.append(moment)
    beta = 1/math.sqrt(2)
    p = sum(second_moments)/2
    joint = sum(abs(v[0])**2 for v in success_vectors)/2
    rho = [[beta**2 * sum(success_vectors[j][ell] * success_vectors[k][ell].conjugate()
                         for ell in range(size))/p for k in range(2)] for j in range(2)]
    target = [3/math.sqrt(10), 1/math.sqrt(10)]
    fidelity = dot(target, mv(rho, target)).real
    purity = sum(abs(x)**2 for row in rho for x in row)
    close("qpe_m%d_reduced_state_trace" % m, rho[0][0] + rho[1][1], 1)
    return {"m": m, "signed_filter": filters, "p_flag": p, "p_flag_phase_zero": joint,
            "phase_leakage": p-joint, "fidelity_to_ideal": fidelity, "purity": purity}


def run():
    a = [[2, 1], [1, 2]]
    for rhs, expected, z in (([1, 0], [F(2, 3), F(-1, 3)], .6),
                             ([0, 1], [F(-1, 3), F(2, 3)], -.6)):
        key = "rhs%d%d" % tuple(rhs)
        x = [(2*rhs[0]-rhs[1])/3, (-rhs[0]+2*rhs[1])/3]
        compare_vectors(key+"_solve", x, expected)
        compare_vectors(key+"_residual", mv(a, x), rhs)
        state = [v/norm(x) for v in x]
        close(key+"_ideal_success", norm(x)**2, 5/9)
        close(key+"_pauli_X", 2*state[0]*state[1], -.8)
        close(key+"_pauli_Z", state[0]**2-state[1]**2, z)
        close(key+"_half_C_success", .25*norm(x)**2, 5/36)
    for lam in (1, 3):
        eigen = [1/math.sqrt(2), (1 if lam == 3 else -1)/math.sqrt(2)]
        compare_vectors("toy_eigenvalue_%d" % lam, mv(a, eigen), [lam*x for x in eigen])
    close("toy_condition_number", 3/1, 3)
    for lam in (-2, 1, 3):
        theta = 2*math.asin(1/lam)
        close("rotation_signed_%s" % lam, math.sin(theta/2), 1/lam)
        close("rotation_unit_norm_%s" % lam, math.cos(theta/2)**2 + math.sin(theta/2)**2, 1)
    truth("rotation_C_above_min_is_not_valid_on_whole_support", abs(1.01/1) > 1)
    for lam, k in ((1, 1), (3, 3), (-2, 6)):
        signed = k if k < 4 else k-8
        close("signed_decode_%d" % lam, signed, lam)
    close("Nyquist_decodes_minus_Lambda", 8*(4-8)/8, -4)
    close("offgrid_probability_is_not_deterministic",
          abs(kernel(1/8, 4, 0, 0))**2, (2+math.sqrt(2))/8)
    qpe = [qpe_summary(m) for m in (2, 3)]
    close("offgrid_flag_probability_radical", qpe[0]["p_flag"], 9/256)
    close("offgrid_joint_probability_radical", qpe[0]["p_flag_phase_zero"],
          (19-8*math.sqrt(2))/2048)
    close("offgrid_fidelity_reported_digits", qpe[0]["fidelity_to_ideal"], .37429212778905824)
    close("offgrid_purity", qpe[0]["purity"], 179/324)
    close("exact_grid_flag_probability", qpe[1]["p_flag"], 5/36)
    close("exact_grid_joint_probability", qpe[1]["p_flag_phase_zero"], 5/36)
    close("exact_grid_leakage", qpe[1]["phase_leakage"], 0)
    close("exact_grid_fidelity", qpe[1]["fidelity_to_ideal"], 1)
    close("EX04_flag", .5*(1**2+0**2), .5)
    close("EX04_joint", (.5*(1+0))**2, .25)
    close("EX04_leakage", .5-.25, .25)
    signed_y = [1/math.sqrt(2), -.5/math.sqrt(2)]
    close("signed_matrix_success", norm(signed_y)**2, 5/8)
    signed_state = [x/norm(signed_y) for x in signed_y]
    close("signed_matrix_X", 2*signed_state[0]*signed_state[1], -.8)
    close("wrong_absolute_inverse_changes_X_sign", -2*signed_state[0]*signed_state[1], .8)
    for kappa in (1, 3, 10):
        close("kappa%d_uniform_rhs_probability" % kappa,
              norm([1/math.sqrt(2), 1/(math.sqrt(2)*kappa)])**2,
              (1+kappa**-2)/2)
        close("kappa%d_high_mode_worst_probability" % kappa, (1/kappa)**2, kappa**-2)

    poisson = {}
    for n in (4, 9):
        h = F(1, n+1)
        positions = [h*i for i in range(1, n+1)]
        quadratic = [z*(1-z) for z in positions]
        direct = poisson_solve([2]*n)
        truth("poisson_n%d_exact_quadratic_solution" % n, direct == quadratic)
        truth("poisson_n%d_exact_quadratic_stencil" % n, poisson_apply(quadratic) == [2]*n)
        quartic = [z-z**4 for z in positions]
        rhs = [12*z*z for z in positions]
        discrete = poisson_solve(rhs)
        error = [u-v for u, v in zip(discrete, quartic)]
        expected_error = [-h*h*z*(1-z) for z in positions]
        truth("poisson_n%d_quartic_exact_error" % n, error == expected_error)
        truth("poisson_n%d_quartic_exact_discrete_residual" % n, poisson_apply(discrete) == rhs)
        max_error = max(abs(e) for e in error)
        close("poisson_n%d_quartic_max_error" % n, max_error, F(6, 625) if n == 4 else F(1, 400))
        poisson[str(n)] = {"h": float(h), "max_quartic_nodal_error": float(max_error)}
    u = [F(4, 25), F(6, 25), F(6, 25), F(4, 25)]
    truth("poisson_norm_u_squared_exact", sum(x*x for x in u) == F(104, 625))
    y = [x/4 for x in u]
    truth("poisson_norm_y_squared_exact", sum(x*x for x in y) == F(13, 1250))
    close("poisson_rhs_norm", norm([2]*4), 4)
    lambdas = [100*math.sin(k*math.pi/10)**2 for k in range(1, 5)]
    kappa = lambdas[-1]/lambdas[0]
    close("poisson_kappa_cotangent", kappa, (math.cos(math.pi/10)/math.sin(math.pi/10))**2)
    close("poisson_kappa_radical", kappa, 5+2*math.sqrt(5))
    for k, lam in enumerate(lambdas, 1):
        eigen = [math.sqrt(2/5)*math.sin(i*k*math.pi/5) for i in range(1, 5)]
        compare_vectors("poisson_eigen_residual_%d" % k, poisson_apply(eigen), [lam*x for x in eigen])
        close("poisson_eigen_norm_%d" % k, norm(eigen), 1)
    p_poisson = lambdas[0]**2 * float(sum(v*v for v in y))
    close("poisson_ideal_success", p_poisson, .9483372193770501)
    close("poisson_high_mode_success", (lambdas[0]/lambdas[-1])**2, kappa**-2)
    truth("poisson_success_inside_spectral_bounds", kappa**-2 <= p_poisson <= 1)
    changed = [F(24, 25), F(21, 25), F(16, 25), F(9, 25)]
    truth("EX05_changed_boundary_solution", poisson_solve([27, 2, 2, 2]) == changed)
    truth("EX05_changed_boundary_stencil", poisson_apply(changed) == [27, 2, 2, 2])
    close("EX05_changed_rhs_norm", norm([27, 2, 2, 2]), math.sqrt(741))
    truth("EX05_changed_rhs_norm_is_not_four", norm([27, 2, 2, 2]) != 4)
    unit = [float(v)/norm(u) for v in u]
    raw_r = norm([2-v for v in poisson_apply(unit)])
    restored_r = norm([2-v for v in poisson_apply([norm(u)*v for v in unit])])
    truth("unit_state_requires_scale_for_original_residual", raw_r > 1)
    close("restored_original_residual", restored_r, 0)
    perturbation = [.001, -.002, .003, -.004]
    residual = norm(poisson_apply(perturbation))
    truth("residual_absolute_error_bound", norm(perturbation) <= residual/lambdas[0])
    truth("residual_relative_error_bound", norm(perturbation)/norm(u) <= kappa*residual/4)
    close("Jacobi_constant_scaling_keeps_condition", (lambdas[-1]/50)/(lambdas[0]/50), kappa)

    b = [[1, 2], [0, 1]]
    zero = [0, 0]
    dilation = [[0, 0]+b[0], [0, 0]+b[1],
                [b[0][0], b[1][0], 0, 0], [b[0][1], b[1][1], 0, 0]]
    compare_vectors("dilation_RHS_upper_solution_lower", mv(dilation, zero+[-1, 1]), [1, 1]+zero)
    close("nonnormal_B_condition_from_singular_values", (math.sqrt(2)+1)/(math.sqrt(2)-1), 3+2*math.sqrt(2))
    truth("nonnormal_B_eigenvalue_ratio_not_condition", 1 != 3+2*math.sqrt(2))
    complex_b = [[1, 1j], [0, 1]]
    proper = [[0, 0]+complex_b[0], [0, 0]+complex_b[1],
              [1, 0, 0, 0], [-1j, 1, 0, 0]]
    wrong = [[0, 0]+complex_b[0], [0, 0]+complex_b[1],
             [1, 0, 0, 0], [1j, 1, 0, 0]]
    truth("EX07_adjoint_dilation_is_Hermitian", proper == adjoint(proper))
    truth("EX07_transpose_dilation_not_Hermitian", wrong != adjoint(wrong))
    compare_vectors("EX07_complex_dilation_solution", mv(proper, [0, 0, 1-1j, 1]), [1, 1, 0, 0])
    # Congruence for a nontrivial exact-rational lower triangular L.
    lower = [[2, 0], [1, 1]]
    lower_inv = [[.5, 0], [-.5, 1]]
    spd = mm(lower, adjoint(lower))
    preconditioned = mm(mm(lower_inv, spd), adjoint(lower_inv))
    compare_vectors("congruence_Cholesky_identity_row0", preconditioned[0], [1, 0])
    compare_vectors("congruence_Cholesky_identity_row1", preconditioned[1], [0, 1])
    original_x = [1, -2]
    right = mv(spd, original_x)
    z = mv(adjoint(lower), original_x)
    compare_vectors("congruence_transformed_equation", mv(preconditioned, z), mv(lower_inv, right))
    compare_vectors("congruence_solution_reconstruction", mv(adjoint(lower_inv), z), original_x)
    close("EX08_expected_attempts", 1000/.25, 4000)
    close("EX08_calls_per_attempt", 2*sum(2**r for r in range(3)), 14)
    close("EX08_expected_base_U_calls", (1000/.25)*2*(2**3-1), 56000)
    for p in (.25, 5/9):
        delta = .01
        tries = math.ceil(math.log(delta)/math.log(1-p))
        truth("retry_bound_%s" % p, (1-p)**tries <= delta < (1-p)**(tries-1))
    # Finite deterministic reciprocal surrogate; not the QPE distribution.
    true_eigs = [1.1, 3.1]
    estimated_eigs = [1., 3.]
    eps = max(abs(x-y) for x, y in zip(true_eigs, estimated_eigs))
    bound = eps/(min(true_eigs)*(min(true_eigs)-eps))
    err = max(abs(1/x-1/y) for x, y in zip(true_eigs, estimated_eigs))
    truth("deterministic_reciprocal_bound", err <= bound+TOL)
    true_y = [1/(math.sqrt(2)*x) for x in true_eigs]
    approx_y = [1/(math.sqrt(2)*x) for x in estimated_eigs]
    vector_error = norm([x-y for x, y in zip(true_y, approx_y)])
    state_error = norm([x/norm(true_y)-y/norm(approx_y) for x, y in zip(true_y, approx_y)])
    truth("deterministic_normalized_vector_bound", state_error <= 2*vector_error/norm(true_y))
    close("unsigned_SDK_toy_success_both_modes", .5+.5/4, .625)
    return {"toy": {"condition_number": 3, "ideal_C1_success": 5/9},
            "finite_QPE_kernel": qpe,
            "Poisson": {"eigenvalues": lambdas, "condition_number": kappa,
                        "ideal_constant_rhs_success": p_poisson,
                        "original_vector_norm": norm(u), "unit_state_raw_residual": raw_r,
                        "restored_vector_residual": restored_r, "quartic": poisson},
            "deterministic_surrogate": {"true_eigenvalues": true_eigs,
                                        "estimated_eigenvalues": estimated_eigs,
                                        "normalized_rhs_eigenbasis": [1/math.sqrt(2)]*2,
                                        "reciprocal_error": err, "reciprocal_bound": bound,
                                        "normalized_state_error": state_error}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = run()
    failed = sum(not row["passed"] for row in CHECKS)
    report = {"lesson": "L022", "review_type": "independent finite classical recomputation",
              "program_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
              "check_groups": len(CHECKS), "passed": len(CHECKS)-failed, "failed": failed,
              "tolerance": TOL,
              "maximum_identity_residual": max(row.get("absolute_residual", 0) for row in CHECKS),
              "maximum_dense_dimension": 4,
              "execution_scope": {"maximum_dense_matrix_dimension": 4, "maximum_phase_vector_length": 8,
                  "maximum_Thomas_vector_length": 9, "joint_gate_statevector_constructed": False,
                  "QPE_kernel_evaluated_classically": True, "random_draws": 0,
                  "physical_or_synthetic_shots": 0, "source_author_suite_rerun": False,
                  "SDK_provider_QPU_industrial_CFD_DFT_executed": False,
                  "all_input_formal_or_interval_certificate": False},
              "selected_results": results, "checks": CHECKS}
    payload = json.dumps(report, ensure_ascii=False, indent=2)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
