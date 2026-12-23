#!/usr/bin/env python3
"""Check selected Classiq QAE L039 results using a spatial-orbital calculation.

ATRL's public L038 supplementary calculation provides the one- and two-electron
integrals for fixed-nuclei HeH+ at 1.5 bohr in STO-3G.
https://infant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/labs/recompute_l038.py

L039 v1.0, pp. 4–16, provides the occupation convention, spectra, and error
examples used for comparison. This calculation constructs the spatial Hamiltonian
and splits it into exchange-symmetric and exchange-antisymmetric blocks.
"""

from itertools import product
import json
from math import atan2, cos, isclose, sin, sqrt


ONE_ELECTRON = (
    (-2.5606899024124634, -0.17337675032759478),
    (-0.17337675032759478, -1.3484639652879755),
)

# Unique real integrals in the basis of orbital pairs (00, 01, 11).
REPULSION = (
    (0.942768908446816, 0.17337675032759878, 0.6526530945250999),
    (0.17337675032759878, 0.143313924717249, -0.04013342613372504),
    (0.6526530945250999, -0.04013342613372504, 0.7516210158129657),
)

PAIRS = ((0, 0), (0, 1), (1, 1))
SPATIAL_STATES = tuple(product(range(2), repeat=2))
REPORTED_LEVELS_HA = (-2.854795096, -2.066481365, -1.852163210, -0.530146353)


def integral(p, q, r, s):
    left = PAIRS.index(tuple(sorted((p, q))))
    right = PAIRS.index(tuple(sorted((r, s))))
    return REPULSION[left][right]


def spatial_hamiltonian():
    return [
        [ONE_ELECTRON[i][k] * (j == l) + (i == k) * ONE_ELECTRON[j][l]
         + integral(i, k, j, l)
         for k, l in SPATIAL_STATES]
        for i, j in SPATIAL_STATES
    ]


def matrix_element(matrix, left, right):
    return sum(left[i] * value * right[j]
               for i, row in enumerate(matrix)
               for j, value in enumerate(row))


def jacobi_eigenvalues(matrix):
    """Diagonalize a small real symmetric matrix with plane rotations."""
    values = [row.copy() for row in matrix]
    count = len(values)
    off_diagonal = [(i, j) for i in range(count) for j in range(i + 1, count)]
    for _ in range(100):
        i, j = max(off_diagonal, key=lambda pair: abs(values[pair[0]][pair[1]]))
        coupling = values[i][j]
        if abs(coupling) < 1e-15:
            return sorted(values[index][index] for index in range(count))
        first, second = values[i][i], values[j][j]
        angle = atan2(2 * coupling, first - second) / 2
        c, s = cos(angle), sin(angle)
        values[i][i] = c * c * first + 2 * c * s * coupling + s * s * second
        values[j][j] = s * s * first - 2 * c * s * coupling + c * c * second
        values[i][j] = values[j][i] = 0.0
        for k in range(count):
            if k in (i, j):
                continue
            first, second = values[k][i], values[k][j]
            values[k][i] = values[i][k] = c * first + s * second
            values[k][j] = values[j][k] = -s * first + c * second
    raise RuntimeError("Jacobi diagonalization did not converge")


def annihilate(mode, occupied):
    """Apply annihilation to an ordered list of occupied fermion modes."""
    if mode not in occupied:
        return (), 0
    index = occupied.index(mode)
    return occupied[:index] + occupied[index + 1:], (-1) ** index


def occupation_after_swap(occupied):
    permutation = (0, 2, 1, 3)
    new_modes = tuple(permutation[mode] for mode in occupied)
    inversions = sum(a > b for i, a in enumerate(new_modes) for b in new_modes[i + 1:])
    return sum(1 << mode for mode in new_modes), (-1) ** inversions


def main():
    checks = []

    def verify(name, actual, expected, tolerance=1e-12):
        if not isclose(actual, expected, rel_tol=0, abs_tol=tolerance):
            raise ValueError(f"{name} failed: {actual} != {expected}")
        checks.append(name)

    hamiltonian = spatial_hamiltonian()
    exchange = tuple(SPATIAL_STATES.index((j, i)) for i, j in SPATIAL_STATES)
    verify("Hermitian spatial Hamiltonian", max(
        abs(hamiltonian[i][j] - hamiltonian[j][i])
        for i, j in product(range(4), repeat=2)), 0)
    verify("Particle exchange symmetry", max(
        abs(hamiltonian[i][j] - hamiltonian[exchange[i]][exchange[j]])
        for i, j in product(range(4), repeat=2)), 0)

    normalization = 1 / sqrt(2)
    singlet_spatial = (
        (1, 0, 0, 0), (0, normalization, normalization, 0), (0, 0, 0, 1)
    )
    triplet_spatial = (0, normalization, -normalization, 0)
    triplet_electronic = matrix_element(hamiltonian, triplet_spatial, triplet_spatial)
    singlet_block = [[matrix_element(hamiltonian, left, right)
                      for right in singlet_spatial] for left in singlet_spatial]
    for index, vector in enumerate(singlet_spatial, start=1):
        verify(f"Singlet-triplet coupling {index}", matrix_element(
            hamiltonian, vector, triplet_spatial), 0)
    nuclear_repulsion = 2 / 1.5
    singlets = [level + nuclear_repulsion for level in jacobi_eigenvalues(singlet_block)]
    triplet = triplet_electronic + nuclear_repulsion
    levels = sorted([(level, 0) for level in singlets] + [(triplet, 2)])
    reported_spin_squared = (0, 2, 0, 0)
    for index, ((energy, spin_squared), reported_energy, reported_spin) in enumerate(
        zip(levels, REPORTED_LEVELS_HA, reported_spin_squared), start=1
    ):
        verify(f"Total energy of level {index}", energy, reported_energy, 6e-10)
        verify(f"Total spin squared of level {index}", spin_squared, reported_spin)

    triplet_gap = triplet - singlets[0]
    singlet_gap = singlets[1] - singlets[0]
    reported_tolerance_ha = 6e-10
    verify("Triplet gap", triplet_gap, 0.788313732, reported_tolerance_ha)
    verify("First excited singlet gap", singlet_gap, 1.002631886, reported_tolerance_ha)
    verify("Gap shortfall from selecting the wrong sector",
           singlet_gap - triplet_gap, 0.214318, 5e-7)
    verify("Triplet from the exchange integral", triplet_electronic,
           ONE_ELECTRON[0][0] + ONE_ELECTRON[1][1]
           + integral(0, 0, 1, 1) - integral(0, 1, 1, 0))
    rhf_total = hamiltonian[0][0] + nuclear_repulsion
    verify("FCI correlation energy", singlets[0] - rhf_total, -0.009517533,
           reported_tolerance_ha)
    verify("Half-strength repulsion error at the RHF determinant",
           -integral(0, 0, 0, 0) / 2, -0.471384454, reported_tolerance_ha)

    configurations = ((0, 2), (0, 3), (1, 2), (1, 3))
    phase = [occupation_after_swap(config)[1] for config in configurations]
    unsigned_error = max(abs((phase[i] * phase[j] - 1) * hamiltonian[i][j])
                         for i, j in product(range(4), repeat=2))
    verify("Unsigned orbital-permutation matrix error", unsigned_error,
           0.427020353, reported_tolerance_ha)
    for configuration, expected_mask, expected_phase in (((0, 2), 3, 1), ((1, 2), 6, -1), ((0, 3), 9, 1)):
        mask, sign = occupation_after_swap(configuration)
        verify(f"Reordered mask for {configuration}", mask, expected_mask)
        verify(f"Reordered sign for {configuration}", sign, expected_phase)

    for first, second, expected in ((0, 2, 1), (2, 0, -1)):
        remaining, first_sign = annihilate(first, (0, 2))
        _, second_sign = annihilate(second, remaining)
        verify(f"Two-step annihilation starting at mode {first}",
               first_sign * second_sign, expected)
    verify("Singlets from four spatial orbitals", 4 + (4 * 3) / 2, 10)
    verify("Spin-squared variance of one open-shell determinant", (0 ** 2 + 2 ** 2) / 2 - 1 ** 2, 1)
    verify("Tutorial Hamiltonian spin commutator element", (0.2 - 0) * -1, -0.2)

    print(json.dumps({
        "unit": "L039",
        "status": "PASS",
        "source_credit": "ATRL Classiq QAE L038 public reference integrals and L039 v1.0 pp. 4–16",
        "scope": "Python standard-library calculation for fixed-nuclei HeH+ at 1.5 bohr in STO-3G",
        "check_count": len(checks),
        "checks": checks,
        "observations": {
            "levels_hartree_and_spin_squared": levels,
            "triplet_gap_hartree": triplet_gap,
            "first_excited_singlet_gap_hartree": singlet_gap,
            "wrong_spin_gap_shortfall_hartree": singlet_gap - triplet_gap,
            "unsigned_permutation_matrix_error_hartree": unsigned_error,
            "nuclear_repulsion_hartree": nuclear_repulsion,
        },
        "not_rerun": [
            "producer source package", "SCF or PySCF", "Lean or Rocq", "Classiq SDK",
            "circuit synthesis or simulation", "QPU", "physical experiment",
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
