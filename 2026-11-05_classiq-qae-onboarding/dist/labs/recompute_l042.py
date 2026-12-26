#!/usr/bin/env python3
"""Recompute selected L042 results for fixed-orbital H2/STO-3G.

The published lecture gives the model and counts. Full-precision one- and
two-electron integrals and the FCI comparison value are from its fixed reference
data. The grid counts are from its single recorded binomial search. Optionally
give the producer's trials.csv to reanalyze the 4,096 recorded repetitions.
This standalone check uses the Python standard library and draws no samples.
"""

from argparse import ArgumentParser
from csv import DictReader
from itertools import islice, product
import json
from math import atan2, ceil, cos, hypot, isclose, pi, sin, sqrt
from statistics import mean, stdev


DISTANCE = 1.4
NUCLEAR = 1 / DISTANCE
FCI_REFERENCE = -1.1372759436170439
OVERLAP = 0.659318206134864
H_DIAGONAL = (-1.2527970618358175, -0.47560229937425114)
# (gg|gg), (uu|uu), (gg|uu), (gu|gu). Real inversion symmetry
# makes h_gu and the ERIs with an odd number of u labels vanish.
G_SELF, U_SELF, DIRECT, EXCHANGE = (
    0.6745940843233695, 0.6974953466801823, 0.6635639912205483, 0.1812579147931084
)
ERI_PAIRS = (
    (G_SELF, 0.0, DIRECT),
    (0.0, EXCHANGE, 0.0),
    (DIRECT, 0.0, U_SELF),
)
MASKS = (5, 9, 6, 10)
TRAIN_N = 4096
FRESH_N = 16384
TRAIN_COUNTS = (
    (3920, 1198), (3955, 1238), (3964, 1262), (3968, 1301), (3979, 1374),
    (4001, 1472), (4020, 1459), (4027, 1562), (4031, 1613), (4042, 1613),
    (4054, 1670), (4066, 1673), (4064, 1739), (4079, 1744), (4081, 1785),
    (4088, 1812), (4092, 1884), (4093, 1892), (4095, 1980), (4096, 2034),
    (4096, 1979),
)
FRESH_COUNTS = (16092, 5788)


def ladder(mask, operators):
    sign = 1
    for mode, create in reversed(operators):
        bit = 1 << mode
        if bool(mask & bit) == create:
            return mask, 0
        sign *= (-1) ** bin(mask & (bit - 1)).count("1")
        mask ^= bit
    return mask, sign


def electronic_matrix():
    terms = [
        (coefficient, ((p + spin, True), (p + spin, False)))
        for p, coefficient in enumerate(H_DIAGONAL) for spin in (0, 2)
    ]
    for p, q, r, s in product(range(2), repeat=4):
        coefficient = ERI_PAIRS[p + q][r + s] / 2
        for spin, other_spin in product((0, 2), repeat=2):
            operators = ((p + spin, True), (r + other_spin, True),
                         (s + other_spin, False), (q + spin, False))
            terms.append((coefficient, operators))
    matrix = [[0.0] * 16 for _ in range(16)]
    for column in range(16):
        for coefficient, operators in terms:
            row, sign = ladder(column, operators)
            matrix[row][column] += coefficient * sign
    return matrix


def pauli_action(word, column):
    row, phase = column, 1 + 0j
    for mode, letter in enumerate(reversed(word)):
        bit = 1 << mode
        sign = -1 if column & bit else 1
        if letter == "X":
            row ^= bit
        elif letter == "Y":
            row ^= bit
            phase *= 1j * sign
        elif letter == "Z":
            phase *= sign
    return row, phase


def pauli_expansion(matrix):
    coefficients = {}
    reconstructed = [[0j] * 16 for _ in range(16)]
    for letters in product("IXYZ", repeat=4):
        word = "".join(letters)
        action = [pauli_action(word, column) for column in range(16)]
        coefficient = sum(
            phase.conjugate() * matrix[row][column]
            for column, (row, phase) in enumerate(action)
        ) / 16
        if abs(coefficient.imag) > 1e-12:
            raise ArithmeticError(f"Nonreal coefficient for {word}")
        if abs(coefficient.real) > 1e-12:
            coefficients[word] = coefficient.real
            for column, (row, phase) in enumerate(action):
                reconstructed[row][column] += coefficient.real * phase
    error = max(abs(matrix[i][j] - reconstructed[i][j])
                for i, j in product(range(16), repeat=2))
    return coefficients, error


def assert_close(actual, expected, tolerance=6e-10):
    if not isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance):
        raise AssertionError(f"{actual:.15g} differs from {expected:.15g} by more than {tolerance}")


def sample_estimate(m, z, x, n, counts):
    z_bar, x_bar = (2 * count / n - 1 for count in counts)
    return m + z * z_bar + x * x_bar


def summarize_trials(path, m, z, x, energy, ground):
    estimates = {"search": [], "selected_expectation": [], "fresh": []}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in islice(DictReader(stream), 4097):
            index = int(row["t_centrad"])
            assert -20 <= index <= 0
            train = tuple(int(row[f"train_{axis}plus"]) for axis in ("Z", "X"))
            fresh = tuple(int(row[f"fresh_{axis}plus"]) for axis in ("Z", "X"))
            assert all(0 <= count <= TRAIN_N for count in train)
            assert all(0 <= count <= FRESH_N for count in fresh)
            estimates["search"].append(sample_estimate(m, z, x, TRAIN_N, train))
            estimates["selected_expectation"].append(energy(index / 100))
            estimates["fresh"].append(sample_estimate(m, z, x, FRESH_N, fresh))
    truth = estimates["selected_expectation"]
    assert len(truth) == 4096
    summary = {}
    for name, values in estimates.items():
        summary[name] = {
            "mean_minus_FCI_mHa": 1000 * mean(value - FCI_REFERENCE for value in values),
            "sample_SD_mHa": 1000 * stdev(values),
            "below_FCI": sum(value < FCI_REFERENCE for value in values),
            "mean_minus_selected_expectation_mHa": 1000 * mean(
                value - exact for value, exact in zip(values, truth)
            ),
        }
    assert min(truth) >= ground
    for name, expected in {
        "search": (-5.109, 2.283, 4081, -6.248),
        "selected_expectation": (1.139, 1.602, 0, 0.0),
        "fresh": (1.084, 2.593, 1432, -0.055),
    }.items():
        observed = tuple(summary[name].values())
        for value, target in zip(observed, expected):
            assert_close(value, target, 0.0005)
    return summary


def main():
    from pathlib import Path

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=Path, help="optional L042 trials.csv")
    args = parser.parse_args()
    checks = []

    matrix = electronic_matrix()
    total_sector = [[matrix[i][j] + (NUCLEAR if i == j else 0.0) for j in MASKS] for i in MASKS]
    a, b, d = total_sector[0][0], total_sector[1][1], total_sector[3][3]
    k = total_sector[0][3]
    expected_sector = [[a, 0, 0, k], [0, b, k, 0], [0, k, b, 0], [k, 0, 0, d]]
    assert all(abs(total_sector[i][j] - expected_sector[i][j]) < 1e-13
               for i, j in product(range(4), repeat=2))
    for actual, expected in zip((a, b, d, k), (-1.116714325, -0.350549656, 0.460576462, 0.181257915)):
        assert_close(actual, expected)
    assert ladder(5, ((1, True), (3, True), (2, False), (0, False))) == (10, 1)
    checks.extend(["Four-state total Hamiltonian", "Ordered double-excitation sign"])

    coefficients, rebuild_error = pauli_expansion(matrix)
    assert len(coefficients) == 15
    assert rebuild_error < 1e-13
    assert_close(coefficients["IIII"], -0.812441970)
    assert_close(coefficients["XXYY"], 0.045314479)
    checks.extend(["Fifteen electronic Pauli words and reconstruction", "Electronic identity and XXYY"])

    g_norm = 1 / sqrt(2 * (1 + OVERLAP))
    u_norm = 1 / sqrt(2 * (1 - OVERLAP))
    assert_close(g_norm, 0.548934, 5e-7)
    assert_close(u_norm, 1.211464, 5e-7)
    checks.append("Bonding and antibonding normalization from AO overlap")

    def expectation(t):
        c, s = cos(t), sin(t)
        return a * c * c + d * s * s + 2 * k * c * s

    probes = [expectation(t) for t in (0, pi / 2, pi / 4)]
    m = (probes[0] + probes[1]) / 2
    z = (probes[0] - probes[1]) / 2
    x = probes[2] - m
    radius = hypot(z, x)
    angle = atan2(-x, -z) / 2
    ground = m - radius
    odd_minimum = b - k
    assert odd_minimum > a >= ground
    assert_close(odd_minimum, -0.531807570)
    assert_close(angle, -0.112955596)
    assert_close(ground, FCI_REFERENCE, 1e-12)
    assert_close(expectation(angle), ground, 1e-12)
    assert_close(expectation(-angle), -1.056074394)
    assert_close(ground - NUCLEAR, -1.851561658)
    assert_close(ground + NUCLEAR, -0.422990229)
    checks.extend([
        "Odd sector lies above the even-sector minimum",
        "Three-angle recovery and exact energy versus supplied FCI",
        "Opposite amplitude sign raises energy with unchanged occupations",
        "Single and double nuclear-offset exercise",
    ])

    logical_masks = tuple(mask ^ 5 for mask in (0, 15))
    assert logical_masks == (5, 10)
    assert tuple(pauli_action("IIZI", mask)[1] for mask in logical_masks) == (1, -1)
    assert tuple(pauli_action("XXXX", mask)[0] for mask in logical_masks) == logical_masks[::-1]
    assert sin(2 * angle) < 0
    checks.append("Bit action of ideal preparation and logical X and Z probes")

    def se(t, n):
        return hypot(z * sin(2 * t), x * cos(2 * t)) / sqrt(n)

    assert_close(1000 * se(angle, TRAIN_N), 3.9035, 5e-5)
    per_axis = ceil((se(angle, 1) / 0.001) ** 2)
    assert per_axis == 62413
    checks.append("Fixed-angle standard error and shot requirement")

    grid = [index / 100 for index in range(-20, 1)]
    search_estimates = [sample_estimate(m, z, x, TRAIN_N, counts) for counts in TRAIN_COUNTS]
    chosen_index = min(range(len(grid)), key=search_estimates.__getitem__)
    chosen = grid[chosen_index]
    if chosen != -0.14:
        raise AssertionError(f"Different search winner: {chosen}")
    best_grid = min(grid, key=expectation)
    assert best_grid == -0.11
    state_energy = expectation(chosen)
    search = search_estimates[chosen_index]
    fresh = sample_estimate(m, z, x, FRESH_N, FRESH_COUNTS)
    assert_close(search, -1.139577539)
    assert_close(fresh, -1.141794839)
    numerators = tuple(2 * count - FRESH_N for count in FRESH_COUNTS)
    assert numerators == (15800, -4808)
    assert sum(value ** 2 for value in numerators) > FRESH_N ** 2
    length = hypot(*numerators) / FRESH_N
    assert_close(length, 1.008017, 5e-7)
    assert search < ground < state_energy and fresh < ground
    fresh_z_score = (fresh - state_energy) / se(chosen, FRESH_N)
    assert_close(fresh_z_score, -2.616, 0.0005)
    checks.extend([
        "Recorded 21-point search and exact grid winner",
        "Search and fresh energy estimates from counts",
        "Fresh counts exceed the Bloch bound by an integer test",
        "Fresh estimate is lower than the ground value while its state expectation is higher",
        "Fresh estimate error in fixed-angle standard errors",
    ])

    shots = 2 * (len(grid) * TRAIN_N + FRESH_N)
    assert (shots, (4096 + 1) * shots) == (204800, 839065600)
    checks.append("Equivalent shots for the single run and all stored runs")

    observations = {
        "electronic_pauli_count": len(coefficients),
        "pauli_rebuild_difference_Ha": rebuild_error,
        "electronic_identity_Ha": coefficients["IIII"],
        "four_state_spectrum_Ha": sorted((ground, m + radius, b - k, b + k)),
        "exact_optimum_angle_rad": angle,
        "exact_optimum_total_Ha": ground,
        "opposite_angle_total_Ha": expectation(-angle),
        "ideal_optimum_SE_at_4096_shots_per_axis_mHa": 1000 * se(angle, TRAIN_N),
        "ideal_shots_per_axis_for_1_mHa_SE": per_axis,
        "noiseless_grid_winner_rad": best_grid,
        "recorded_grid_winner_rad": chosen,
        "recorded_winner_exact_error_vs_ground_mHa": 1000 * (state_energy - ground),
        "recorded_search_error_vs_ground_mHa": 1000 * (search - ground),
        "recorded_fresh_error_vs_ground_mHa": 1000 * (fresh - ground),
        "recorded_fresh_error_vs_state_mHa": 1000 * (fresh - state_energy),
        "recorded_fresh_Z_X_norm": length,
        "recorded_fresh_error_in_fixed_angle_SEs": fresh_z_score,
        "equivalent_shots_all_stored_runs": (4096 + 1) * shots,
    }
    if args.trials:
        observations["reaggregated_4096_recorded_trials"] = summarize_trials(
            args.trials, m, z, x, expectation, ground
        )
        checks.append("Reaggregated all 4,096 recorded trials from winner and validation counts")

    print(json.dumps({
        "unit": "L042",
        "status": "PASS",
        "scope": "Fixed-integral H2/STO-3G at 1.4 bohr, all two electrons active, (1,1) spin sector, 16 by 16 electronic Fock matrix, logical two-state optimum, and stored simulated shot counts.",
        "inputs": "Producer L042 reference integrals and FCI comparator, recorded grid and validation counts, and optional trials.csv counts. Nuclear repulsion is added once to totals.",
        "check_count": len(checks),
        "checks": checks,
        "observations": observations,
        "not_rerun": [
            "Producer package replay, PySCF RHF/integral generation/FCI/CASCI",
            "PCG64 binomial draws and Lean/Rocq proof replay",
            "Classiq SDK, synthesis, external quantum simulator, QPU, DFT, or physical experiment",
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
