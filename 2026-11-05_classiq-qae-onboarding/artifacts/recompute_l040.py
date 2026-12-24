#!/usr/bin/env python3
"""Recompute L040's fixed-nuclei HeH+ example using only the standard library."""

from itertools import product
import json
from math import atan2, ceil, cos, isclose, sin


SOURCE = "https://infant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/labs/recompute_l039.py"
ONE_ELECTRON = (
    (-2.5606899024124634, -0.17337675032759478),
    (-0.17337675032759478, -1.3484639652879755),
)
REPULSION = (
    (0.942768908446816, 0.17337675032759878, 0.6526530945250999),
    (0.17337675032759878, 0.143313924717249, -0.04013342613372504),
    (0.6526530945250999, -0.04013342613372504, 0.7516210158129657),
)
NUCLEAR_REPULSION = 4 / 3
ORBITALS = range(2)
SPIN_OFFSETS = (0, 2)
ROUNDED_TOLERANCE = 6e-10


def population(mask):
    return bin(mask).count("1")


def apply_ladder(mask, operators):
    """Apply the listed (mode, create) operators from right to left."""
    sign = 1
    for mode, create in reversed(operators):
        bit = 1 << mode
        if bool(mask & bit) == create:
            return mask, 0
        sign *= (-1) ** (population(mask & (bit - 1)))
        mask ^= bit
    return mask, sign


def electronic_hamiltonian():
    matrix = [[0.0] * 16 for _ in range(16)]
    terms = []
    for p, q, spin in product(ORBITALS, ORBITALS, SPIN_OFFSETS):
        operators = ((p + spin, True), (q + spin, False))
        terms.append((ONE_ELECTRON[p][q], operators))
    for p, q, r, s, spin, other_spin in product(
        ORBITALS, ORBITALS, ORBITALS, ORBITALS, SPIN_OFFSETS, SPIN_OFFSETS
    ):
        operators = (
            (p + spin, True),
            (r + other_spin, True),
            (s + other_spin, False),
            (q + spin, False),
        )
        terms.append((REPULSION[p + q][r + s] / 2, operators))
    for column in range(16):
        for coefficient, operators in terms:
            row, sign = apply_ladder(column, operators)
            matrix[row][column] += coefficient * sign
    return matrix


def restrict(matrix, masks):
    return [[matrix[row][column] for column in masks] for row in masks]


def symmetric_eigenpairs(matrix):
    """Diagonalize a small real symmetric matrix with Jacobi rotations."""
    size = len(matrix)
    rotated = [row.copy() for row in matrix]
    vectors = [[float(row == column) for column in range(size)] for row in range(size)]
    pivots = [(i, j) for i in range(size) for j in range(i + 1, size)]
    for _ in range(400):
        if not pivots:
            break
        i, j = max(pivots, key=lambda pair: abs(rotated[pair[0]][pair[1]]))
        a, b, d = rotated[i][i], rotated[i][j], rotated[j][j]
        if abs(b) < 1e-14:
            break
        angle = atan2(2 * b, a - d) / 2
        c, s = cos(angle), sin(angle)
        for k in range(size):
            if k != i and k != j:
                old_i, old_j = rotated[k][i], rotated[k][j]
                rotated[k][i] = rotated[i][k] = c * old_i + s * old_j
                rotated[k][j] = rotated[j][k] = -s * old_i + c * old_j
            old_i, old_j = vectors[k][i], vectors[k][j]
            vectors[k][i] = c * old_i + s * old_j
            vectors[k][j] = -s * old_i + c * old_j
        rotated[i][i] = c * c * a + 2 * c * s * b + s * s * d
        rotated[j][j] = s * s * a - 2 * c * s * b + c * c * d
        rotated[i][j] = rotated[j][i] = 0.0
    else:
        raise ArithmeticError("Jacobi rotations did not converge")
    return sorted(
        (rotated[i][i], [vectors[j][i] for j in range(size)]) for i in range(size)
    )


def pauli_action(label, column):
    row, phase = column, 1 + 0j
    for mode, letter in enumerate(reversed(label)):
        bit = 1 << mode
        eigenvalue = -1 if column & bit else 1
        if letter == "X":
            row ^= bit
        elif letter == "Y":
            row ^= bit
            phase *= 1j * eigenvalue
        elif letter == "Z":
            phase *= eigenvalue
    return row, phase


def pauli_coefficients(matrix, qubits):
    coefficients = {}
    for letters in product("IXYZ", repeat=qubits):
        label = "".join(letters)
        trace = 0j
        for column in range(len(matrix)):
            row, phase = pauli_action(label, column)
            trace += phase.conjugate() * matrix[row][column]
        coefficient = trace / len(matrix)
        if abs(coefficient.imag) > 1e-12:
            raise ArithmeticError(f"Nonreal coefficient for {label}")
        if abs(coefficient.real) > 1e-12:
            coefficients[label] = coefficient.real
    return coefficients


def group_variance(ground_state, coefficients, labels):
    applied = [0j] * len(ground_state)
    for label in labels:
        for column, amplitude in enumerate(ground_state):
            row, phase = pauli_action(label, column)
            applied[row] += coefficients[label] * phase * amplitude
    mean = sum(amplitude * entry for amplitude, entry in zip(ground_state, applied))
    return sum(abs(entry) ** 2 for entry in applied) - abs(mean) ** 2


def check_close(actual, expected, tolerance=ROUNDED_TOLERANCE):
    if not isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance):
        raise AssertionError(f"{actual:.15g} differs from {expected:.15g} by more than {tolerance}")


def check_vector(actual, expected, tolerance=ROUNDED_TOLERANCE):
    if len(actual) != len(expected):
        raise AssertionError("Vector lengths differ")
    for value, target in zip(actual, expected):
        check_close(value, target, tolerance)


def main():
    checks = []
    matrix = electronic_hamiltonian()

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    check(
        "The Fock matrix is real symmetric",
        all(abs(matrix[i][j] - matrix[j][i]) < 1e-13 for i, j in product(range(16), repeat=2)),
    )
    check(
        "The Fock matrix preserves both spin populations",
        all(
            abs(matrix[i][j]) < 1e-13
            for i, j in product(range(16), repeat=2)
            if any(population(i & mask) != population(j & mask) for mask in (3, 12))
        ),
    )
    sectors = [[mask for mask in range(16) if population(mask) == n] for n in range(5)]
    dimensions = [len(masks) for masks in sectors]
    check("The N=0 through N=4 sectors have dimensions 1, 4, 6, 4, 1",
          dimensions == [1, 4, 6, 4, 1])
    minima = [symmetric_eigenpairs(restrict(matrix, masks))[0][0] + NUCLEAR_REPULSION
              for masks in sectors]
    check_vector(minima, (1.333333333, -1.251666021, -2.854795096, -3.033324277, -2.466599949))
    checks.append("The five sector minima match the lecture table")
    gap = minima[2] - minima[3]
    check_close(gap, 0.178529181)
    check("The global minimum belongs to the wrong charge sector", minima.index(min(minima)) == 3)

    masks = [((1 << alpha) | (1 << beta)) for beta in (3, 2) for alpha in (1, 0)]
    check("The stated reduced basis has masks 10, 9, 6, 5", masks == [10, 9, 6, 5])
    odd_pair = [mask for mask in range(16)
                if population(mask & 3) % 2 == population(mask & 12) % 2 == 1]
    check("Odd alpha and beta parities select the same four masks", set(masks) == set(odd_pair))
    check("The two CNOTs give fixed parity bits at modes 1 and 3",
          all(((mask ^ ((mask & 5) << 1)) & 10) == 10 for mask in masks))
    check("Even total parity alone admits eight masks",
          sum(population(mask) % 2 == 0 for mask in range(16)) == 8)
    for modes, odd_dimension, fixed_dimension in ((3, 16, 9), (4, 64, 16)):
        odd_masks = [mask for mask in range(1 << modes) if population(mask) % 2 == 1]
        one_particle = [mask for mask in odd_masks if population(mask) == 1]
        check(f"With {modes} modes per spin, odd parity admits more than the (1,1) sector",
              len(odd_masks) ** 2 == odd_dimension and len(one_particle) ** 2 == fixed_dimension)

    full_coefficients = pauli_coefficients(matrix, 4)
    check("The full electronic Hamiltonian has 27 Pauli terms", len(full_coefficients) == 27)
    full_examples = {"IIII": -2.904560254, "IIIZ": 0.754154658,
                     "IIXX": -0.053377544, "XXXX": 0.035828481}
    check_vector([full_coefficients[p] for p in full_examples], list(full_examples.values()))
    checks.append("Four full electronic Pauli coefficients match the lecture table")

    reduced = restrict(matrix, masks)
    reduced_coefficients = pauli_coefficients(reduced, 2)
    expected_reduced = {"II": -3.159229839, "IZ": 0.558325995, "ZI": 0.558325995,
                        "ZZ": 0.097270934, "XX": 0.143313925, "IX": -0.106755088,
                        "XI": -0.106755088, "XZ": -0.106755088, "ZX": -0.106755088}
    check("The reduced electronic Hamiltonian has the nine stated Pauli terms",
          set(reduced_coefficients) == set(expected_reduced))
    check_vector([reduced_coefficients[p] for p in expected_reduced], list(expected_reduced.values()))
    checks.append("All nine reduced electronic Pauli coefficients match the lecture")
    check_vector((reduced[0][1], reduced[2][3]), (-0.213510176, 0.0))
    checks.append("The two controlled flip entries match the lecture example")
    eigenpairs = symmetric_eigenpairs(reduced)
    levels = [value + NUCLEAR_REPULSION for value, _ in eigenpairs]
    check_vector(levels, (-2.854795096, -2.066481365, -1.852163210, -0.530146353))
    check_close(levels[0], minima[2], 1e-12)
    checks.append("The four reduced levels match the lecture and preserve the target ground energy")
    eigenvalue, ground_state = eigenpairs[0]
    check_close(sum(value * value for value in ground_state), 1.0, 1e-12)
    residual = max(
        abs(sum(entry * value for entry, value in zip(row, ground_state))
            - eigenvalue * ground_state[index])
        for index, row in enumerate(reduced)
    )
    check("The normalized reduced ground vector solves the original eigenvalue equation",
          residual < 1e-12)

    groups = {"ZZ": ("IZ", "ZI", "ZZ"), "XX": ("IX", "XI", "XX"),
              "XZ": ("XZ",), "ZX": ("ZX",)}
    variances = {name: group_variance(ground_state, reduced_coefficients, labels)
                 for name, labels in groups.items()}
    variance_sum = sum(variances.values())
    check_close(variance_sum, 0.08650098551928, 1e-12)
    checks.append("Four setting variances including within-setting covariance sum to the lecture value")
    shots = {str(target): 4 * ceil(variance_sum / target ** 2)
             for target in (0.001, 0.0005)}
    check("The ideal equal-allocation shot totals match both standard-error targets",
          list(shots.values()) == [346004, 1384016])

    targets = [((2, True), (0, False)), ((2, True), (1, False))]
    observed_hopping_signs = [apply_ladder(mask, ops)[1] for mask, ops in zip((3, 3), targets)]
    check("The intervening occupied mode changes the hopping sign",
          observed_hopping_signs == [-1, 1])

    print(json.dumps({
        "unit": "L040",
        "status": "PASS",
        "numerical_input_credit": SOURCE,
        "scope": "Independent classical calculation from archived L039 integrals for fixed-nuclei HeH+ at 1.5 bohr in STO-3G. Energies include nuclear repulsion once; Pauli coefficients are electronic.",
        "check_count": len(checks),
        "checks": checks,
        "observations": {
            "sector_dimensions": dimensions,
            "sector_minimum_total_energies_Ha": minima,
            "target_above_global_minimum_Ha": gap,
            "reduced_masks": masks,
            "full_pauli_count": len(full_coefficients),
            "reduced_pauli_coefficients_Ha": reduced_coefficients,
            "reduced_total_energies_Ha": levels,
            "ideal_setting_variances_Ha_squared": variances,
            "ideal_variance_sum_Ha_squared": variance_sum,
            "equal_allocation_total_shots_by_target_Ha": shots,
        },
        "not_rerun": [
            "Producer package replay or integral generation with PySCF",
            "Producer Lean or Rocq proofs",
            "Classiq SDK, synthesis, and circuit simulation",
            "QPU, DFT, or physical experiment",
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
