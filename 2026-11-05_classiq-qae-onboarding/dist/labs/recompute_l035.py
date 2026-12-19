"""Independent small classical arithmetic review of L035.

Standard library only. Run with Python 3; stdout is public-safe JSON. This
file never imports the producer suite or any SDK, solver, or market service.
Normalized-vector and spectral quantities below are classical formulas,
not executions of HHL, QPE, quantum circuits, tomography, or measurements.
"""

import cmath
from fractions import Fraction as F
from itertools import product
import json
from math import ceil, exp, log, pi, sqrt


TOL = 1e-10


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def mv(matrix, vector):
    return [dot(row, vector) for row in matrix]


def norm(vector):
    return sqrt(sum(abs(x)**2 for x in vector))


def solve(matrix, rhs):
    """Exact Gauss-Jordan elimination of at most eight coordinates."""
    n = len(rhs)
    rows = [[F(x) for x in row] + [F(value)] for row, value in zip(matrix, rhs)]
    for column in range(n):
        pivot = next((j for j in range(column, n) if rows[j][column]), None)
        if pivot is None:
            raise ValueError("singular matrix")
        rows[pivot], rows[column] = rows[column], rows[pivot]
        value = rows[column][column]
        rows[column] = [x / value for x in rows[column]]
        for j in range(n):
            if j != column:
                multiple = rows[j][column]
                rows[j] = [x - multiple * y for x, y in zip(rows[j], rows[column])]
    return [row[-1] for row in rows]


def kkt(covariance, constraints):
    n, q = len(covariance), len(constraints)
    return ([list(row) + [constraints[j][i] for j in range(q)]
             for i, row in enumerate(covariance)]
            + [list(row) + [0] * q for row in constraints])


def diagonal(values):
    return [[value if i == j else 0 for j in range(len(values))]
            for i, value in enumerate(values)]


def verify():
    checks, residuals = [], []

    def near(actual, expected, tolerance=TOL):
        error = abs(actual - expected)
        if tolerance == TOL:
            residuals.append(float(error))
        return error <= tolerance

    def check(name, condition):
        checks.append({"name": name, "passed": bool(condition)})

    C = [[1, 1, 1], [0, 1, 2]]
    I = diagonal([1, 1, 1])
    K = kkt(I, C)
    b = [0, 0, 0, 1, F(9, 5)]
    z = solve(K, b)
    w, multipliers = z[:3], z[3:]
    f = lambda vector, covariance=I: dot(vector, mv(covariance, vector)) / 2
    check("exact five-coordinate equality KKT solve and original feasibility",
          z == [F(-1, 15), F(1, 3), F(11, 15), F(1, 15), F(-2, 5)]
          and mv(K, z) == b and mv(C, w) == [1, F(9, 5)])
    check("one-dimensional completed square and positive feasible curvature",
          all(f([t - F(4, 5), F(9, 5) - 2*t, t])
              == 3 * (t - F(11, 15))**2 + F(49, 150)
              for t in (F(0), F(11, 15), F(4, 5), F(9, 10), F(1)))
          and dot([1, -2, 1], mv(I, [1, -2, 1])) == 6
          and 2*f(w) == F(49, 75))
    long_only = [F(0), F(1, 5), F(4, 5)]
    long_lambda, nu = [F(2, 5), F(-3, 5)], [F(2, 5), F(0), F(0)]
    stationarity = [long_only[i] + sum(C[j][i] * long_lambda[j] for j in range(2)) - nu[i]
                    for i in range(3)]
    check("long-only active-constraint certificate has all required signs and complementarity",
          stationarity == [0, 0, 0] and mv(C, long_only) == [1, F(9, 5)]
          and all(x >= 0 for x in long_only + nu)
          and all(x*y == 0 for x, y in zip(long_only, nu))
          and f(long_only) == F(17, 50) and f(long_only) - f(w) == F(1, 75))
    clipped = [F(0), F(5, 16), F(11, 16)]
    check("clipping and normalizing solves a different return contract",
          sum(clipped) == 1 and dot(C[1], clipped) == F(27, 16) != F(9, 5))
    feasible = [(a, d, 10-a-d) for a in range(11) for d in range(11-a)
                if d + 2*(10-a-d) == 18]
    check("exact tenth-grid feasible allocations and objective values",
          feasible == [(0, 2, 8), (1, 0, 9)]
          and [F(sum(x*x for x in row), 200) for row in feasible] == [F(17, 50), F(41, 100)])
    all_counts = list(product(range(16), repeat=3))
    def energy(row, penalty, divisor=1):
        mismatch = (sum(row)-10)**2 + (row[1]+2*row[2]-18)**2
        return F(sum(x*x for x in row), 200) + penalty * F(mismatch, divisor**2)
    minima = []
    for penalty, divisor in ((F(7, 20), 1), (F(35), 10)):
        best = min(energy(row, penalty, divisor) for row in all_counts)
        minima.append([row for row in all_counts if energy(row, penalty, divisor) == best])
    check("both sufficient penalty conventions select feasible global minima in the 4096-point domain",
          minima == [[(0, 2, 8)], [(0, 2, 8)]] and F(7, 20) > F(17, 50)
          and F(35, 100) > F(17, 50))
    low_target = solve(K, [0, 0, 0, 1, F(3, 5)])[:3]
    check("a 0.6 equality target differs from the inactive lower-bound target",
          low_target == [F(8, 15), F(1, 3), F(2, 15)]
          and dot(C[1], [F(1, 3)]*3) == 1 > F(3, 5)
          and f([F(1, 3)]*3) == F(1, 6))
    singular_cov = diagonal([0, 1, 1])
    check("singular covariance can retain positive curvature on the constraint nullspace",
          dot([1, -2, 1], mv(singular_cov, [1, -2, 1])) == 5
          and mv(kkt(singular_cov, C), solve(kkt(singular_cov, C), b)) == b)
    alternative = solve(kkt(diagonal([1, 1, 4]), C), b)[:3]
    regularized = solve(kkt(diagonal([2, 2, 5]), C), b)[:3]
    uniform_scaled = solve(kkt(diagonal([2, 2, 2]), C), b)[:3]
    check("nonuniform covariance regularization changes holdings while uniform scaling does not",
          alternative == [F(-14, 45), F(37, 45), F(22, 45)]
          and regularized == [F(-16, 75), F(47, 75), F(44, 75)]
          and uniform_scaled == w and alternative != regularized)

    conditioning_rows = []
    for epsilon in (F(1), F(1, 100), F(1, 10000)):
        ce = [[1, 1, 1], [1 + epsilon*x for x in C[1]]]
        ze = solve(kkt(I, ce), [0, 0, 0, 1, 1 + epsilon*F(9, 5)])
        transformed_lambda = [multipliers[0] - multipliers[1]/epsilon,
                              multipliers[1]/epsilon]
        # Stable two-by-two Gram spectrum; avoid cancellation in the small root.
        trace = float(6 + 6*epsilon + 5*epsilon*epsilon)
        determinant = float(6*epsilon*epsilon)
        rho_large = (trace + sqrt(trace*trace - 4*determinant)) / 2
        rho_small = determinant / rho_large
        largest = (1 + sqrt(1 + 4*rho_large)) / 2
        gap = 2*rho_small / (sqrt(1 + 4*rho_small) + 1)
        conditioning_rows.append({"epsilon": epsilon, "condition_2": largest/gap,
                                  "holdings_block_probability": dot(w, w)/dot(ze, ze)})
        check(f"exact constraint-row transformation at epsilon={epsilon}",
              ze[:3] == w and ze[3:] == transformed_lambda)
    check("constraint scaling changes conditioning and encoded holdings mass",
          near(conditioning_rows[0]["condition_2"], 16.38, .005)
          and near(conditioning_rows[1]["condition_2"], 3.04e4, 50)
          and near(conditioning_rows[2]["condition_2"], 3.00e8, 5e5)
          and conditioning_rows[0]["holdings_block_probability"] > conditioning_rows[1]["holdings_block_probability"]
          > conditioning_rows[2]["holdings_block_probability"] > 0)
    duplicate = kkt(I, [[1, 1, 1], [1, 1, 1]])
    rejected = False
    try:
        solve(duplicate, [0, 0, 0, 1, 1])
    except ValueError:
        rejected = True
    check("zero row-scaling loses the return condition and leaves a singular multiplier system",
          rejected and mv(C, [F(1, 3)]*3) == [1, 1])

    eigenpairs = [(1., [1/sqrt(6), -2/sqrt(6), 1/sqrt(6), 0., 0.])]
    for rho in (4 - sqrt(10), 4 + sqrt(10)):
        u = [3., rho - 3]
        u = [x/norm(u) for x in u]
        for theta in ((1 - sqrt(1 + 4*rho))/2, (1 + sqrt(1 + 4*rho))/2):
            h = [sum(C[j][i]*u[j] for j in range(2))/(theta-1) for i in range(3)]
            vector = h + u
            length = norm(vector)
            eigenpairs.append((theta, [x/length for x in vector]))
    spectrum = sorted(theta for theta, _ in eigenpairs)
    check("analytic five-mode spectrum, eigenvectors and orthonormality satisfy the original KKT matrix",
          all(near(value, theta*x) for theta, vector in eigenpairs
              for value, x in zip(mv(K, vector), vector))
          and all(near(dot(a, d), 1. if i == j else 0.)
                  for i, (_, a) in enumerate(eigenpairs) for j, (_, d) in enumerate(eigenpairs))
          and sum(theta < 0 for theta in spectrum) == 2)
    g, spectral_radius = min(abs(x) for x in spectrum), max(abs(x) for x in spectrum)
    signed = [sum(dot(vector, b)/theta * vector[i] for theta, vector in eigenpairs) for i in range(5)]
    unsigned = [sum(dot(vector, b)/abs(theta) * vector[i] for theta, vector in eigenpairs) for i in range(5)]
    check("signed spectral inversion returns the exact solve and absolute reciprocals do not",
          all(near(x, float(y)) for x, y in zip(signed, z))
          and norm([x - y for x, y in zip(mv(K, unsigned), b)]) > .1
          and near(spectral_radius/g, 5.93538, .000005))
    z_norm2, b_norm2 = dot(z, z), dot(b, b)
    success_probability = g*g*float(z_norm2/b_norm2)
    check("ideal success probability uses the full solution and normalized right-hand side",
          z_norm2 == F(184, 225) and b_norm2 == F(106, 25)
          and z_norm2/b_norm2 == F(92, 477)
          and near(success_probability, .0569, .00005))
    padded = [row + [0]*3 for row in K] + [[0]*5 + row for row in diagonal([1, 1, 1])]
    check("identity padding preserves all original coordinates without adding zero eigenvalues",
          solve(padded, b + [0]*3) == z + [0]*3)
    shifted = [[value + (4 if i == j else 0) for j, value in enumerate(row)]
               for i, row in enumerate(K)]
    shifted_z = solve(shifted, b)
    check("solving a shifted matrix without undoing its shift changes the original portfolio",
          shifted_z[:3] == [F(-17, 205), F(-45, 205), F(-73, 205)]
          and sum(shifted_z[:3]) < 0 and mv(K, shifted_z) != b)
    delta = 8/128
    decoded = []
    for theta in spectrum:
        phase = (theta/8) % 1
        label = round(phase*64) % 64
        estimate = 8 * (label/64 if label < 32 else label/64 - 1)
        decoded.append({"eigenvalue": theta, "nearest_label": label, "decoded": estimate})
    check("signed nearest-bin phase labels obey the conditional reciprocal bound and safe rotation cap",
          all(abs(row["decoded"] - row["eigenvalue"]) <= delta for row in decoded)
          and all(abs(1/row["decoded"] - 1/row["eigenvalue"]) <= delta/(g*(g-delta))
                  for row in decoded)
          and max(abs(g/row["decoded"]) for row in decoded) > 1
          and max(abs((g-delta)/row["decoded"]) for row in decoded) <= 1)

    y = [float(x)/sqrt(float(z_norm2)) for x in z]
    a = [1, 1, 1, 0, 0]
    recovered = []
    for phase in (1., -1., -1j, cmath.exp(1j*pi/3)):
        trial = [phase*x for x in y]
        denominator = dot(a, trial)
        recovered.append([x/denominator for x in trial])
    check("a budget anchor recovers signed scale and cancels a common complex phase",
          all(near(x, float(original)) for row in recovered for x, original in zip(row, z))
          and near(abs(dot(a, y)), 15/sqrt(184)) and abs(dot(a, y)) > 1)
    holdings_mass = sum(x*x for x in y[:3])
    probabilities = [F(1, 147), F(25, 147), F(121, 147)]
    check("holdings measurement probabilities erase signs and fail the original return target",
          near(holdings_mass, 147/184)
          and dot(C[1], probabilities) == F(89, 49) != F(9, 5)
          and dot(C[1], [F(1, 17), F(5, 17), F(11, 17)]) == F(27, 17))
    u = [x/sqrt(3) for x in a]
    D = abs(dot(u, y))**2
    numerators = []
    for i in range(3):
        v = [float(j == i) for j in range(5)]
        signed_mean, choice_mass = 0., 0.
        for sign in (1, -1):
            direction = [x + sign*d for x, d in zip(u, v)]
            norm2 = dot(direction, direction)
            choice_mass += norm2/4
            signed_mean += sign * abs(dot(direction, y))**2 / 4
        numerators.append(signed_mean)
        check(f"projection-mixture scalar identity recovers signed holding {i}",
              near(choice_mass, 1.) and near(signed_mean/(sqrt(3)*D), float(w[i])))
    check("the denominator and A interference term have their stated values",
          near(D, 75/184) and near(numerators[0], -15/(184*sqrt(3))))
    h, failure = .01, .05
    shot_rows = []
    for requested in (1, 3):
        per_mean = ceil(2/h**2 * log(2*(requested+1)/failure))
        family_bound = 2*(requested+1)*exp(-per_mean*h*h/2)
        shot_rows.append({"numerators": requested, "accepted_samples_per_mean": per_mean,
                          "total_accepted_samples": (requested+1)*per_mean})
        check(f"Hoeffding union-bound design count for {requested} numerators plus one denominator",
              per_mean == {1: 87641, 3: 101504}[requested]
              and family_bound <= failure < 2*(requested+1)*exp(-(per_mean-1)*h*h/2))
    ratio_bound = h*(1/sqrt(3) + abs(float(w[0])))/(D-h)
    check("ratio-error bound contains all four simultaneous-error box corners",
          all(abs((numerators[0] + sn*h)/(sqrt(3)*(D + sd*h)) - float(w[0])) <= ratio_bound + TOL
              for sn, sd in product((-1, 1), repeat=2))
          and near(ratio_bound, .0162, .00005))
    eta = .0001
    trial = y.copy()
    trial[0] += eta
    stable_bound = (1 + sqrt(3)*sqrt(float(z_norm2))) * eta / (abs(dot(a, y))-sqrt(3)*eta)
    check("the budget-division stability bound holds for a declared amplitude perturbation",
          norm([x/dot(a, trial)-float(original) for x, original in zip(trial, z)]) <= stable_bound)

    # Multiplier-first synthetic four-asset system. Use its block equation,
    # avoiding construction or solution of the 16-by-16 Hermitian embedding.
    R = [0, 1, 2, 3]
    W6 = [[0, 0] + R, [0, 0, 1, 1, 1, 1]] + [
        [R[i], 1] + diagonal([1]*4)[i] for i in range(4)]
    four_rhs = [F(9, 5), 1, 0, 0, 0, 0]
    aligned = solve(W6, four_rhs)
    displaced = solve(W6, [0, 0, F(9, 5), 1, 0, 0])
    check("multiplier-first block layout restores the aligned targets and exposes shifted zeros",
          aligned[2:] == [F(8, 50), F(11, 50), F(14, 50), F(17, 50)]
          and displaced[2:] == [F(7, 50), F(-1, 50), F(-19, 50), F(13, 50)]
          and dot(R, aligned[2:]) == F(9, 5) and sum(aligned[2:]) == 1
          and dot(R, displaced[2:]) == 0 and sum(displaced[2:]) == 0)
    vector_correct, vector_wrong = [0]*8 + four_rhs + [0]*2, [0]*10 + four_rhs
    check("the two RHS layouts have nonzeros at the stated original slot indices",
          [i for i, x in enumerate(vector_correct) if x] == [8, 9]
          and [i for i, x in enumerate(vector_wrong) if x] == [10, 11])
    lookup = [F(-1, 2), F(0), F(1, 2), F(1, 4)]
    check("the unexecuted two-dimensional reading example has the stated signed success branch",
          [lookup[0]*F(3, 5), lookup[3]*F(4, 5)] == [F(-3, 10), F(1, 5)]
          and sum(x*x for x in (F(3, 5), F(4, 5))) == 1)
    return {
        "status": "PASS" if all(row["passed"] for row in checks) else "FAIL",
        "check_count": len(checks), "checks": checks,
        "scope": "Separate standard-library classical exact linear solves and finite arithmetic, analytic spectral/vector formulas, conditional phase rounding and hypothetical readout budgets for L035's synthetic portfolio models.",
        "source_author_validation_suite_rerun": False, "producer_scripts_executed": False,
        "largest_matrix_dimension": 8, "longest_slot_vector": 16,
        "integer_count_assignments_in_one_penalty_domain": len(all_counts),
        "penalty_conventions_checked": 2,
        "canonical": {"weights": w, "multipliers": multipliers, "half_variance": f(w),
                      "ideal_postselection_probability": success_probability,
                      "spectrum": spectrum, "condition_2": spectral_radius/g},
        "constraint_scaling": conditioning_rows,
        "phase_nearest_bin_rows": decoded,
        "readout": {"D": D, "numerators": numerators, "ratio_error_bound": ratio_bound,
                    "shot_design_counts": shot_rows},
        "tolerance": TOL, "maximum_float_identity_residual": max(residuals, default=0),
        "exact_Fraction_solve_residual": 0,
        "SDK_QPU_RNG_or_measurements_run": False,
        "execution_scope": {name: 0 for name in (
            "SDK_imports", "HHL_QPE_AE_IQAE_QAOA_algorithm_runs", "quantum_circuit_simulations",
            "RNG_calls", "physical_shots", "tomography_or_amplitude_access_experiments",
            "QPU_runs", "provider_backend_runs", "market_requests", "external_solver_runs")},
        "quantum_state_preparation_not_executed": True,
        "normalized_vectors_are_classical_algebra_not_circuit_simulation": True,
        "source_author_float_roundoff_tables_not_reproduced_by_exact_solves": True,
    }


def encode(value):
    if isinstance(value, F):
        return value.numerator if value.denominator == 1 else str(value)
    if isinstance(value, dict):
        return {key: encode(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [encode(item) for item in value]
    return value


if __name__ == "__main__":
    result = verify()
    print(json.dumps(encode(result), ensure_ascii=False, indent=2))
    if result["status"] != "PASS":
        raise SystemExit(1)
