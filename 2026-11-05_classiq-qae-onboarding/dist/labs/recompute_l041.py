#!/usr/bin/env python3
"""Check L041 frozen-core LiH energies using only the Python standard library.

The numerical inputs at the bottom come from L041's reference.json and
overlap.json. The full FCI values are comparison baselines from that package.
The calculation uses fixed RHF orbitals at each geometry and clamped nuclei.
No integral generation, platform SDK, or quantum execution is required.
"""

from itertools import product
import json
from math import atan2, comb, cos, hypot, isclose, sin, sqrt


ACTIVE_SPACES = ((1, 2), (1, 5), (1, 2, 5), (1, 2, 3, 4, 5))
EXPECTED_TOTALS = (
    (-7.862504478, -7.876677664, -7.881240698, -7.882277418),
    (-7.719204339, -7.724852768, -7.793415194, -7.793510989),
)


def symmetric_entry(rows, i, j):
    return rows[max(i, j)][min(i, j)]


def pair_index(i, j):
    return max(i, j) * (max(i, j) + 1) // 2 + min(i, j)


def integral(rows, p, q, r, s):
    return symmetric_entry(rows, pair_index(p, q), pair_index(r, s))


def add_diagonal(matrix, constant):
    return [
        [value + (constant if i == j else 0.0) for j, value in enumerate(row)]
        for i, row in enumerate(matrix)
    ]


def eigenvalues(matrix):
    """Find the eigenvalues of a small real symmetric matrix by Jacobi rotations."""
    size = len(matrix)
    rotated = [row.copy() for row in matrix]
    pivots = [(i, j) for i in range(size) for j in range(i + 1, size)]
    for _ in range(40 * size * size):
        i, j = max(pivots, key=lambda pair: abs(rotated[pair[0]][pair[1]]))
        a, b, d = rotated[i][i], rotated[i][j], rotated[j][j]
        if abs(b) < 1e-13:
            return sorted(rotated[k][k] for k in range(size))
        angle = atan2(2 * b, a - d) / 2
        c, s = cos(angle), sin(angle)
        for k in range(size):
            if k != i and k != j:
                old_i, old_j = rotated[k][i], rotated[k][j]
                rotated[k][i] = rotated[i][k] = c * old_i + s * old_j
                rotated[k][j] = rotated[j][k] = -s * old_i + c * old_j
        rotated[i][i] = c * c * a + 2 * c * s * b + s * s * d
        rotated[j][j] = s * s * a - 2 * c * s * b + c * c * d
        rotated[i][j] = rotated[j][i] = 0.0
    raise ArithmeticError("Jacobi rotations did not converge")


def population(mask):
    return bin(mask).count("1")


def ladder(mask, operators):
    sign = 1
    for mode, create in reversed(operators):
        bit = 1 << mode
        if bool(mask & bit) == create:
            return mask, 0
        sign *= (-1) ** population(mask & (bit - 1))
        mask ^= bit
    return mask, sign


def occupation_block(h, eri, orbitals, masks):
    """Evaluate the original fermionic terms directly on the requested masks."""
    width = len(orbitals)
    terms = []
    hcoef = lambda p, q: symmetric_entry(h, orbitals[p], orbitals[q])
    for p, q, spin in product(range(width), range(width), (0, width)):
        terms.append((hcoef(p, q), ((p + spin, True), (q + spin, False))))
    for (p, q, r, s), spin, other_spin in product(
        product(range(width), repeat=4), (0, width), (0, width)
    ):
        coefficient = integral(eri, orbitals[p], orbitals[q], orbitals[r], orbitals[s])
        operators = ((p + spin, True), (r + other_spin, True),
                     (s + other_spin, False), (q + spin, False))
        terms.append((coefficient / 2, operators))
    indices = {mask: i for i, mask in enumerate(masks)}
    matrix = [[0.0] * len(masks) for _ in masks]
    for column, mask in enumerate(masks):
        for coefficient, operators in terms:
            result, sign = ladder(mask, operators)
            if sign and result in indices:
                matrix[indices[result]][column] += coefficient * sign
    return matrix


def pair_block(one_body, eri, active):
    """Build the different-spin pair matrix in lecture order."""
    pairs = list(product(active, repeat=2))
    return [
        [
            one_body[max(i, k)][min(i, k)] * (j == l)
            + one_body[max(j, l)][min(j, l)] * (i == k)
            + integral(eri, i, k, j, l)
            for k, l in pairs
        ]
        for i, j in pairs
    ]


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


def pauli_coefficients(matrix):
    coefficients = {}
    for letters in product("IXYZ", repeat=4):
        word = "".join(letters)
        trace = 0j
        for column in range(16):
            row, phase = pauli_action(word, column)
            trace += phase.conjugate() * matrix[row][column]
        coefficient = trace / 16
        if abs(coefficient.imag) > 1e-12:
            raise ArithmeticError(f"Nonreal coefficient for {word}")
        if abs(coefficient.real) > 1e-12:
            coefficients[word] = coefficient.real
    return coefficients


def close(actual, expected, tolerance=6e-10):
    if not isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance):
        raise AssertionError(f"{actual:.15g} differs from {expected:.15g} by more than {tolerance}")


def matrix_error(first, second):
    return max(abs(a - b) for row_a, row_b in zip(first, second) for a, b in zip(row_a, row_b))


def main():
    checks = []
    results = {}
    pointwise_errors = {}
    two_configurations = {}
    for (distance, full_fci, h, eri), expected in zip(FIXED_INPUTS, EXPECTED_TOTALS):
        nuclear = 3 / distance
        offset = nuclear + 2 * h[0][0] + integral(eri, 0, 0, 0, 0)
        effective = [
            [h[u][v] + 2 * integral(eri, u, v, 0, 0) - integral(eri, u, 0, 0, v)
             for v in range(u + 1)]
            for u in range(6)
        ]
        rhf = offset + 2 * effective[1][1] + integral(eri, 1, 1, 1, 1)
        all_pairs = list(product(range(1, 6), repeat=2))
        frozen_bits = (1 << 6) | 1
        frozen_masks = [frozen_bits | (1 << i) | (1 << (j + 6)) for i, j in all_pairs]
        projection = add_diagonal(occupation_block(h, eri, range(6), frozen_masks), nuclear)
        assert comb(6, 2) ** 2 == 225
        models = {}
        for active, expected_total in zip(ACTIVE_SPACES, expected):
            matrix = add_diagonal(pair_block(effective, eri, active), offset)
            indices = [all_pairs.index(pair) for pair in product(active, repeat=2)]
            restricted = [[projection[i][j] for j in indices] for i in indices]
            projection_error = matrix_error(matrix, restricted)
            close(projection_error, 0.0, 2e-13)
            total = eigenvalues(matrix)[0]
            close(total, expected_total)
            key = ",".join(str(index) for index in active)
            models[key] = {
                "dimension": len(matrix),
                "qubits_before_tapering": 2 * len(active),
                "lowest_total_Ha": total,
                "error_vs_supplied_FCI_mHa": (total - full_fci) * 1000,
                "max_projection_difference_Ha": projection_error,
            }
            checks.extend([
                f"R={distance}: {key} active contraction agrees with projected original terms",
                f"R={distance}: {key} lowest energy agrees with the rounded lecture table",
            ])
        results[str(distance)] = {
            "supplied_FCI_Ha": full_fci,
            "recomputed_RHF_expectation_Ha": rhf,
            "nuclear_Ha": nuclear,
            "frozen_core_offset_Ha": offset,
            "models": models,
        }
        pointwise_errors[distance] = {
            key: model["error_vs_supplied_FCI_mHa"] for key, model in models.items()
        }
        if distance == 3:
            close(offset, -6.801410042)
            close(effective[1][1], -0.774506288)
            close(rhf, -7.862246310)
            bare_matrix = add_diagonal(pair_block(h, eri, (1, 5)), offset)
            bare_energy = eigenvalues(bare_matrix)[0]
            close(bare_energy, -9.334117430)
            exchange_flip = 4 * integral(eri, 1, 0, 0, 1)
            close(exchange_flip, 0.053947670)
            checks.extend([
                "R=3: core offset, effective integral and RHF reference expectation",
                "R=3: energy produced by omitting the core contribution to the active h matrix",
                "R=3: exchange-sign exercise",
            ])
            for j, expected_gap, expected_coupling, expected_gain in (
                (2, 0.685509, 0.012940, 0.244),
                (5, 1.047641, 0.123792, 14.429),
            ):
                matrix = pair_block(effective, eri, (1, j))
                d = matrix[3][3] - matrix[0][0]
                v = matrix[0][3]
                gain = 2000 * v * v / (hypot(d, 2 * v) + d)
                close(d, expected_gap, 5e-7)
                close(v, expected_coupling, 5e-7)
                close(gain, expected_gain, 5e-4)
                two_configurations[str(j)] = {"gap_Ha": d, "coupling_Ha": v, "gain_mHa": gain}
                checks.append(f"R=3: orbital {j} two-configuration gap, coupling and gain")

            full_active = occupation_block(effective, eri, (1, 5), range(16))
            masks = (5, 9, 6, 10)
            selected = [[full_active[i][j] for j in masks] for i in masks]
            close(matrix_error(selected, pair_block(effective, eri, (1, 5))), 0.0, 1e-13)
            pauli = pauli_coefficients(full_active)
            assert len(pauli) == 27
            close(pauli["IIII"], -0.380175031)
            close(eigenvalues(selected)[0], -1.075267622)
            checks.extend([
                "R=3: one-of-each-spin JW block agrees with the spatial pair matrix",
                "R=3: 27 electronic Pauli terms and the electronic identity coefficient",
                "R=3: electronic ground energy before adding the frozen-core offset",
            ])

    errors_3, errors_6 = pointwise_errors[3], pointwise_errors[6]
    change_error = {key: errors_6[key] - errors_3[key] for key in errors_3}
    for key, expected in zip(change_error, (54.655, 63.180, -0.820, 0.121)):
        close(change_error[key], expected, 5e-4)
    under_difference_threshold = [key for key, value in change_error.items() if abs(value) <= 1]
    under_pointwise_threshold = [key for key in errors_3 if max(errors_3[key], errors_6[key]) <= 1]
    assert under_difference_threshold == ["1,2,5", "1,2,3,4,5"]
    assert under_pointwise_threshold == ["1,2,3,4,5"]
    checks.extend(["Signed two-point errors for all four models", "Both 1 mHa selection tests"])

    offset_error = results["3"]["models"]["1,5"]["lowest_total_Ha"] + 1
    close(offset_error, -6.876677664)
    error_components = errors_3["1,5"] - errors_3["1,2,3,4,5"], errors_3["1,2,3,4,5"]
    close(error_components[0], 5.599754, 5e-7)
    close(error_components[1], 0.226911, 5e-7)
    state_error = (-7.875 - results["3"]["models"]["1,5"]["lowest_total_Ha"]) * 1000
    close(state_error, 1.677664, 5e-7)
    close(state_error + errors_3["1,5"], 7.504329, 5e-7)
    assert (5 * 5 - 2 * 2, 2 * 2 * 3, 3 * 3) == (21, 12, 9)
    checks.extend([
        "Double-counted nuclear repulsion exercise",
        "Model error split into virtual and core contributions",
        "Model and state error exercise",
        "Old-new and new-new determinant count exercise",
    ])
    overlap_minima = {}
    for active, expected in (((1, 2), 0.6057617766556532), ((1, 5), 0.16585708063152726)):
        submatrix = [[CROSS_GEOMETRY_MO[i][j] for j in active] for i in active]
        gram = [
            [sum(row[i] * row[j] for row in submatrix) for j in range(2)]
            for i in range(2)
        ]
        smallest = sqrt(eigenvalues(gram)[0])
        close(smallest, expected, 1e-12)
        key = ",".join(str(index) for index in active)
        overlap_minima[key] = smallest
        checks.append(f"{key} cross-geometry minimum singular value from the supplied overlap")

    print(json.dumps({
        "unit": "L041",
        "status": "PASS",
        "scope": "Frozen-core LiH/STO-3G at 3 and 6 bohr. Active matrices up to 25 by 25, with separate direct projection and spin-pair assembly. Nuclear repulsion is included once in each total.",
        "inputs": "Fixed RHF integrals, supplied FCI comparison energies, and cross-MO overlap entries from the L041 reproducibility files reference.json and overlap.json.",
        "check_count": len(checks),
        "checks": checks,
        "observations": {
            "fixed_geometry_results": results,
            "two_configuration_results_at_3_bohr": two_configurations,
            "two_point_baseline_change_mHa": (FIXED_INPUTS[1][1] - FIXED_INPUTS[0][1]) * 1000,
            "two_point_signed_errors_mHa": change_error,
            "smallest_space_within_1_mHa_of_change": under_difference_threshold[0],
            "smallest_space_within_1_mHa_at_both_points": under_pointwise_threshold[0],
            "cross_geometry_minimum_overlap_singular_values": overlap_minima,
            "bare_h_total_at_3_bohr_Ha": bare_energy,
            "electronic_pauli_count": len(pauli),
            "electronic_identity_Ha": pauli["IIII"],
        },
        "not_rerun": [
            "Producer package replay or its PySCF RHF, integral generation, full FCI and CASCI calls",
            "AO cross-overlap generation or producer Lean and Rocq proofs",
            "Classiq SDK, synthesis, simulation, QPU, DFT or physical experiment",
        ],
    }, indent=2))


# Each case contains distance (bohr), full FCI reference (Ha), lower triangle
# of h, and the lower triangle of the ERIs ordered by orbital-pair index.
FIXED_INPUTS = (
    (
        3, -7.882504329372313,
        (
            (-4.729969055511869,),
            (0.10596041779082266, -1.4974699721161604),
            (0.16710804994686404, 0.03324177465823423, -1.126391229590774),
            (6.455451411123169e-18, -9.37153617784143e-18, 1.7248771742892893e-17, -1.1369682151588698),
            (3.302626200707723e-17, -5.905930734329317e-17, 1.398917472305527e-17, -1.9473646638234104e-32, -1.1369682151588705),
            (-0.033693247281607115, -0.05620913624088609, 0.03068074565055195, 5.978659741899461e-17, -1.3161316869470756e-16, -0.9488118268543184),
        ),
        (
            (1.6585280691395925,),
            (-0.11229129856123016, 0.013486917438387053),
            (0.36822530061907205, 0.006330880774740291, 0.4881763081066353),
            (-0.13846740007460343, 0.011252506100102384, -0.016012398488805594, 0.021645656155277977),
            (0.013189866421121986, -0.0033841471089877664, -0.04836900130425795, 0.0001836196968118723, 0.012940014725275853),
            (0.39568336480900884, -0.011109413191380818, 0.22396821229959352, 0.0018461571768276532, 0.007319650741854929, 0.33801258484375307),
            (-7.078425170190877e-18, 1.334364466618878e-18, 5.169349566114491e-20, 2.0412559066984424e-19, 1.4215754167320514e-19, -1.7304654486471415e-18, 0.009818028637533872),
            (1.5328351528450198e-17, -5.89398874479376e-19, -9.603538186096272e-18, -3.4456908688064324e-19, 4.719475186560727e-18, 8.09434577056556e-18, 0.007498649366333213, 0.023491273442725395),
            (-8.558107291220226e-18, 6.713814098312296e-19, -3.3791199759831703e-19, -6.192720670003425e-19, 1.7294099942433704e-19, -1.0563682054020561e-17, 0.010255665034606622, 0.019266402976431448, 0.041279584057294955),
            (0.39631823192020854, -0.004383541763593959, 0.27078698381884325, -0.004971391918381688, 0.005631892652510807, 0.2820221053649861, 1.4053265175736908e-18, 1.4787721138896e-17, -2.0863853820845082e-18, 0.3129455111594094),
            (-2.6267650452789255e-17, 2.9657390021474286e-18, -1.900831243681213e-18, 2.0835064892005405e-18, -6.05874412520743e-19, -3.874717979651531e-18, -8.881552925766878e-19, -2.4356506048728535e-19, -5.199065914966586e-19, -9.473024329537469e-19, 0.009818028637533878),
            (2.9505268153987796e-17, -5.937664671745349e-19, 5.62820069877853e-18, -1.611604357121984e-18, 1.32509612164938e-18, 1.3094725095728804e-17, -9.71461480536085e-19, -2.2060963633247852e-18, -1.9407519948473224e-18, 1.958676955873708e-17, 0.007498649366333217, 0.023491273442725415),
            (-5.192393079202606e-18, -2.526086446366163e-19, -7.144971495380561e-18, -7.937793041140936e-19, -6.279797372489068e-19, -1.0150043655189277e-17, -1.8403189669602417e-18, -1.2216330988686248e-18, -2.881155447546223e-18, -2.8430360867276086e-18, 0.010255665034606625, 0.01926640297643146, 0.041279584057294975),
            (-5.4993957592162604e-17, 6.103014714239728e-18, -1.2567538186503244e-17, 6.01967178942073e-18, 8.248696514064737e-18, -1.1340338018958213e-17, 1.950596194478807e-18, 5.026985875466426e-18, 4.3877571693988114e-18, -1.734723475976807e-17, 7.58704196588444e-19, 2.697903559728292e-18, 1.434838752314637e-18, 0.01686913951369102),
            (0.39631823192020876, -0.00438354176359396, 0.2707869838188434, -0.0049713919183816966, 0.005631892652510843, 0.28202210536498634, -1.1208187560319457e-19, 9.391914019439415e-18, -4.956062886713768e-18, 0.27920723213202747, 2.9538899560038695e-18, 2.964074130966996e-17, 5.932478252070045e-18, -2.775557561562891e-17, 0.3129455111594097),
            (0.05201678548791713, -0.008834356897618372, -0.006754419450651339, -0.002236764929221607, 0.0016403169260491364, 0.010353901208906469, -2.0077491550842162e-19, 4.551450774087423e-19, 4.033432586413507e-19, 0.0005457488950144778, 9.001271240956998e-19, 1.5094216379649117e-18, 3.181084604705011e-18, -5.421010862427504e-20, 0.0005457488950144781, 0.008403861050330865),
            (-0.04003241315752877, 0.004814699302560155, 0.12743960565641763, 0.0004136003077657877, -0.0344528139301953, -0.012084305958981106, -6.818296363208712e-19, -1.7832837886903526e-17, 2.8006274900578527e-18, -0.015652938088249455, 5.018090878285254e-19, -1.1088633837448889e-17, 3.555965414412648e-18, 1.1251008108311083e-33, -0.015652938088249465, 0.00014130644772503495, 0.12379245132230458),
            (0.017617575821199775, -0.003732843393281754, -0.05130273810047858, 0.0044087787231674915, 0.009281641195294212, 0.03598553402906428, 8.177071863877472e-19, 6.695867804741395e-18, 1.8080667755912984e-18, 0.0021298459622542507, 3.499294948803966e-18, 1.0188037182128425e-17, 1.4361145191763924e-17, 6.291243669419648e-34, 0.002129845962254252, 0.004296362748026132, -0.03178825184961171, 0.026420396669137727),
            (-1.7654594628356478e-17, -1.111797384686961e-18, -3.817757247548864e-17, 1.5230064680685933e-18, 5.432485887551768e-18, -8.162797067790322e-18, -0.006101695498093715, -0.019574717101532524, -0.013745426593618855, -1.7106799560526612e-17, 4.8850808849671185e-19, 9.527958634849861e-19, 1.2358889442555019e-18, -3.1436688157551477e-19, -1.4561259956730715e-17, 4.826089045173381e-19, -1.3923099577203092e-17, 4.0673686774821015e-18, 0.019699645996787966),
            (5.199696172236056e-17, -1.99665335745038e-18, 1.3382744776288327e-17, 1.610935380517313e-18, 6.847298960577685e-18, 4.7175846502628526e-17, -3.541152201032882e-21, 5.383166663457686e-19, -5.914215306566695e-19, 3.418725936653966e-17, -0.006101695498093718, -0.019574717101532538, -0.013745426593618866, -1.2727698018979624e-18, 3.355852560338866e-17, 1.3273005705346375e-19, -1.403846161763624e-17, 8.665467805987882e-19, -1.734723475976807e-18, 0.019699645996787977),
            (0.3617572641377132, 0.0033856086640816985, 0.4543329191371278, -0.011338990569641341, -0.04320537325598157, 0.2415154221985425, -7.424422644921979e-19, -1.1619725177069706e-17, -2.172605367323548e-18, 0.26829115267899895, -3.925174958709086e-18, -2.334535522898464e-18, -1.0450708117274361e-17, 5.2457670874296184e-33, 0.26829115267899906, -0.0029665576940689727, 0.13501007746468863, -0.044015157371682906, -3.5187823273887686e-17, 2.297809603654424e-17, 0.4542065850796399),
        ),
    ),
    (
        6, -7.793859059834126,
        (
            (-4.564333358500823,),
            (0.10576837109219318, -1.077340690735119),
            (0.15334873910824667, -0.04118026596329123, -1.039168408778013),
            (5.598257642815895e-17, 7.01697407784109e-18, -5.768178510630699e-17, -1.033424503328732),
            (-1.3472494735923899e-17, 7.742752105691618e-17, -7.240046564290516e-17, 5.204170427930422e-17, -1.033424503328732),
            (0.03259355688303135, -0.08562390870770391, 0.004083062198031939, 2.7241267809087855e-16, -1.5867870740755419e-16, -1.0123663908477383),
        ),
        (
            (1.6600433983734646,),
            (-0.10544645342781973, 0.01087998067344452),
            (0.2651977979973184, -0.0003219176729271589, 0.39229490753719376),
            (-0.14261344794463532, 0.012644715777874274, -0.00678169662537727, 0.02090599166853618),
            (0.0756708410633585, -0.0028281020516965952, -0.09751670029807111, -0.0014597475541090579, 0.07581986543966159),
            (0.35800651186342647, -0.0065825528827619245, 0.23699201092678238, -0.0014812701067137854, 0.008538114625259491, 0.2879730270805653),
            (-6.12625824833873e-17, 7.510740700232592e-18, 2.5407511001602074e-18, 3.798265401822837e-18, -3.7529031746575696e-18, -1.1171782594142187e-17, 0.00977773720559336),
            (7.199429952719923e-17, -7.277346523312222e-19, -1.2275938928132083e-16, -5.327759613452278e-18, 8.66101872267407e-17, -3.373679104230057e-17, 0.00793866288481975, 0.02245292909230787),
            (-2.879229091818863e-17, 1.3249819192191954e-18, 9.312826907448859e-17, -4.0759936065442955e-18, -6.162765821047135e-17, -1.3838850895102798e-17, 0.01050870653226671, 0.025265161050767666, 0.039988622273317585),
            (0.39635407175988974, -0.0036512236019813297, 0.2113662099798916, -0.005003369949861063, 0.04236795009158801, 0.26109867146237997, 7.679180096353155e-18, 6.543219456824042e-17, 7.660335434951653e-18, 0.3129455111594094),
            (1.5035416734485996e-17, -1.3287629023344558e-18, 5.227302704737077e-19, -7.860590655596103e-19, 1.4193384253572005e-18, 3.1277322031936365e-18, -4.670394860123581e-19, -3.6775213679626015e-19, -4.858533957308381e-19, 4.0849240607910687e-19, 0.00977773720559336),
            (-2.033399295369135e-17, 2.4128014767723537e-19, -2.4148975178833086e-17, 1.5731285705958468e-18, 8.042508040395053e-18, -1.0213399305966611e-17, -3.9084536497305825e-19, -1.0583295150999188e-18, -1.1955628429606936e-18, -1.588772682080701e-17, 0.00793866288481975, 0.02245292909230787),
            (2.4931276797912288e-17, 2.781639798463965e-19, 2.3153344328400682e-17, 8.983946220606034e-19, 2.238948850140411e-18, 2.7125805273760877e-17, -5.214558581853541e-19, -1.2663123774045192e-18, -1.9783585950103863e-18, 1.7923360940510206e-17, 0.01050870653226671, 0.025265161050767666, 0.039988622273317585),
            (-1.9073547192822248e-17, 1.2795473202669353e-19, -1.0277343725305204e-17, 1.7600267816451552e-19, -1.877251945658681e-18, -1.2523243427484304e-17, -1.2062257368709324e-18, -2.9535988145162558e-18, -2.0834808690249164e-18, -1.615461237003402e-17, 4.773952994100983e-18, 1.5115458831413583e-17, 8.973976537670985e-18, 0.016869139513691043),
            (0.39635407175988974, -0.0036512236019813297, 0.2113662099798916, -0.005003369949861063, 0.04236795009158801, 0.26109867146237997, -1.868725891848816e-18, 3.5201276905413265e-17, -1.0287617640390359e-17, 0.2792072321320274, -2.003959067662756e-18, -2.1794924449839517e-17, 1.3756399202460355e-17, -1.4311468676808665e-17, 0.3129455111594094),
            (-0.044045745353739306, 0.006509514528951863, 0.005656271012991475, 0.0019160859902867585, -0.003263239067384075, -0.009215713656179432, -3.0408626447506466e-18, -6.1324127068600076e-18, -7.06316297356726e-18, -0.0011599909686817646, 9.631723379178246e-19, 9.539094482563292e-19, 2.2915088863158963e-18, 5.590417451878438e-20, -0.0011599909686817646, 0.009038141278548021),
            (0.08877237214347214, -0.00013964644950189677, -0.08541132103258701, -0.005068557945678047, 0.07861217664934646, -0.012413757141504556, -5.714100187265931e-18, 9.421417662032678e-17, -8.242621188291618e-17, 0.04901548513110874, 1.55185843685292e-18, 7.592424362660411e-18, 4.309092049710687e-18, -2.276824562219564e-18, 0.04901548513110874, 0.004293997984422834, 0.11316100862280484),
            (-0.04729286283519525, 0.0023528215543751427, 0.0855154630167674, -0.00353559279388108, -0.05950975549980827, -0.025312682216558195, -7.180855836092937e-18, -9.07438442995295e-17, 1.150006277966463e-17, -0.02469663202875799, 2.148012184806127e-18, 1.2734751534139542e-18, 1.0318076726506703e-17, 1.2468324983583366e-18, -0.02469663202875799, 0.007033249088063316, -0.050215556644088534, 0.06515322919031247),
            (-1.5468399737061377e-16, 3.370118052957936e-18, 6.74450944942838e-17, -1.925249287037042e-18, -9.726265570839037e-17, -7.46120008798919e-17, 0.0036104129908413694, 0.013365759939158969, 0.005522848803981941, -1.082450567025159e-16, -1.7726275365199566e-19, -6.390722010095439e-19, -2.613584730914191e-19, 1.2937820285519909e-18, -9.948352234300401e-17, 2.6729391804655635e-18, -9.938228939021593e-17, 6.381889138709176e-17, 0.016171656522811332),
            (5.856787111623558e-17, -6.39674012138132e-19, 3.701950257625842e-17, 2.6069103348545634e-19, 5.017767872896192e-18, 4.559592357247925e-17, -1.7900519217789764e-19, -6.701519026741828e-19, -3.0544842485261404e-19, 4.1913698219849997e-17, 0.0036104129908413694, 0.013365759939158969, 0.005522848803981941, -4.380767179756018e-18, 4.450126227695393e-17, -3.2826363757351473e-19, 3.3142025887605926e-18, -2.0350793086253052e-19, -8.13151629364101e-19, 0.016171656522811332),
            (0.3453048475112954, -0.0013447193406811956, 0.32900071040957557, -0.007533457803320942, -0.04046838478557602, 0.25662900119638216, -5.550929705783842e-18, -7.794949299129331e-17, 3.5936176300577185e-17, 0.2508068712003451, 1.5294599464844523e-18, -1.7597158921148922e-17, 2.3323542637393284e-17, -1.2143064331837647e-17, 0.2508068712003451, 0.004773305648666418, -0.0205200540063721, 0.03535815959790782, -2.7712940326589246e-17, 4.527397670736215e-17, 0.32207492885465216),
        ),
    ),
)

# Cross-MO overlap between the supplied 3 and 6 bohr orbital bases.
CROSS_GEOMETRY_MO = (
    (0.9999887396114159, 0.0029328583852402407, 0.0010627049322749196, -1.2381250285980878e-18, -1.2076391752652395e-18, -0.0007868711840240742),
    (-0.003143475735844236, 0.6941004797327984, 0.11803601088762257, 3.4999524369048995e-16, 4.750317020572491e-17, 0.5783728886480067),
    (-0.0014915049244819197, 0.20908428593138986, 0.902917949193365, 6.283146974407025e-17, -2.8642875576749464e-16, -0.36065378816330645),
    (1.1112982417225893e-18, 4.713119773654584e-17, -7.456407265727679e-17, 0.8186284915979346, 0.5743234217268968, -6.824870198132998e-16),
    (5.946828318772607e-20, 1.0790762756615215e-17, 4.2339017143884697e-16, -0.5743234217268971, 0.8186284915979348, 5.767981715647906e-16),
    (-0.002852103489270964, -0.19571520525077404, -0.010942596018871712, -3.2731576977672035e-16, 1.266257605916432e-16, -0.40054023666511696),
)


if __name__ == "__main__":
    main()
