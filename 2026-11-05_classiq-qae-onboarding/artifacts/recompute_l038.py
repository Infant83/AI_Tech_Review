#!/usr/bin/env python3
"""Check selected Classiq QAE L038 results with embedded inputs and Python.

Source: Agentic Tech Review Letters, Classiq QAE L038, v1.0,
"Where did 0.372 electrons go?" (2026-12-22), pp. 4–16, and the numerical
handoff accompanying the note. The excerpt covers HeH+ clamped at 1.5 bohr
in STO-3G, with spin-summed restricted Hartree–Fock density coefficients.
The reference spin sector places one electron of each spin.
"""

from itertools import product
import json


DENSITY_AO = [[1.5464819054860106, 0.35529830531317214], [0.35529830531317214, 0.08162842727780885]]
OVERLAP_AO = [[1.0000000000000002, 0.5233484957216211], [0.523348495721621, 1.0]]
COEFFICIENTS = [[0.8793412038242069, 0.7771536319986628], [0.2020252797025769, -1.156025305446561]]
ONE_ELECTRON_AO = [[-2.5835673069889236, -1.3882939196152142], [-1.3882939196152142, -1.7080172162952354]]
ONE_ELECTRON_MO = [[-2.5606899024124634, -0.17337675032759478], [-0.173376750327595, -1.3484639652879755]]
REPULSION_AO = [[[[1.055712940021262, 0.430353578322721], [0.430353578322721, 0.5818829212310126]], [[0.430353578322721, 0.21204851469792507], [0.21204851469792507, 0.3553889145135267]]], [[[0.430353578322721, 0.21204851469792507], [0.21204851469792507, 0.3553889145135267]], [[0.5818829212310126, 0.3553889145135267], [0.3553889145135267, 0.7746059442114872]]]]
REPULSION_MO = [[[[0.942768908446816, 0.17337675032759878], [0.17337675032759867, 0.6526530945250999]], [[0.1733767503275986, 0.143313924717249], [0.14331392471724896, -0.04013342613372504]]], [[[0.1733767503275986, 0.14331392471724896], [0.14331392471724896, -0.040133426133725135]], [[0.6526530945250998, -0.04013342613372516], [-0.04013342613372515, 0.7516210158129657]]]]
REPORTED_ENERGY = {'e1': -5.121379804824927, 'e2': 0.9427689084468158, 'el': -4.178610896378111, 'nn': 1.3333333333333333, 'total': -2.845277563044778}
REPORTED_ALPHA_BETA_SECTOR = [[-4.178610896378111, 3.913536161803677e-15, 3.913536161803677e-15, 0.143313924717249], [3.635980405647388e-15, -3.2565007731753393, 0.14331392471724896, -0.2135101764613199], [3.635980405647388e-15, 0.14331392471724896, -3.2565007731753393, -0.2135101764613199], [0.14331392471724896, -0.21351017646132014, -0.21351017646132014, -1.9453069147629856]]
REPORTED_OCCUPATION_MASK = 5


def matmul(left, right):
    return [[sum(a * b for a, b in zip(row, col)) for col in zip(*right)]
            for row in left]


def trace(matrix):
    return sum(row[index] for index, row in enumerate(matrix))


def max_abs_difference(left, right):
    return max(abs(a - b) for left_row, right_row in zip(left, right)
               for a, b in zip(left_row, right_row))


def main():
    passed = []

    def verify(name, actual, expected, tolerance=1e-12):
        if abs(actual - expected) >= tolerance:
            raise ValueError(f"{name}: {actual} != {expected} (tolerance {tolerance})")
        passed.append(name)

    d, s, c = DENSITY_AO, OVERLAP_AO, COEFFICIENTS
    g, h = REPULSION_MO, ONE_ELECTRON_MO
    ds = matmul(d, s)
    diagonal_sum = trace(d)
    overlap_contribution = trace(ds) - diagonal_sum
    verify("AO density trace", diagonal_sum, 1.6281103327638196)
    verify("AO cross terms", overlap_contribution, .37188966723618)
    verify("AO electron count", trace(ds), 2)
    verify("MO normalization", max_abs_difference(matmul(list(zip(*c)), matmul(s, c)),
                                                    [[1, 0], [0, 1]]), 0)
    verify("AO projector", max_abs_difference(matmul(ds, d),
                                                [[2 * value for value in row] for row in d]), 0)
    verify("AO projector ordering", (ds[0][1] - ds[1][0]) / 2, .38331443, 1e-8)

    h_recomputed = matmul(list(zip(*c)), matmul(ONE_ELECTRON_AO, c))
    verify("One-electron AO to MO transform", max_abs_difference(h, h_recomputed), 0)
    indices = tuple(product(range(2), repeat=4))
    eri_max_error = max(
        abs(g[p][q][r][s_index] - sum(
            c[a][p] * c[b][q] * c[k][r] * c[l][s_index] * REPULSION_AO[a][b][k][l]
            for a, b, k, l in indices))
        for p, q, r, s_index in indices
    )
    verify("Four-index AO to MO transform", eri_max_error, 0)

    phase = (1, 1j)

    def rephased_integral(p, q, r, s_index):
        return (phase[p].conjugate() * phase[q] * phase[r].conjugate()
                * phase[s_index] * g[p][q][r][s_index])

    verify("Phase flips (01|01)", rephased_integral(0, 1, 0, 1), -g[0][1][0][1])
    verify("Phase preserves (01|10)", rephased_integral(0, 1, 1, 0), g[0][1][1][0])
    verify("Phase preserves (00|11)", rephased_integral(0, 0, 1, 1), g[0][0][1][1])
    verify("Phase rotates h01", 1j * h[0][1], -.17337675032759478j)

    nuclear_repulsion = 2 / 1.5
    electronic_energy = 2 * h[0][0] + g[0][0][0][0]
    total_energy = electronic_energy + nuclear_repulsion
    verify("Nuclear repulsion", nuclear_repulsion, REPORTED_ENERGY["nn"])
    verify("RHF electronic energy", electronic_energy, REPORTED_ENERGY["el"])
    verify("RHF total energy", total_energy, REPORTED_ENERGY["total"])
    verify("Double prefactor error", -g[0][0][0][0] / 2, -.471384454223408)

    pairs = tuple(product(range(2), repeat=2))
    sector = [[h[p][q] * (r == s_index) + (p == q) * h[r][s_index] + g[p][q][r][s_index]
               for q, s_index in pairs] for p, r in pairs]
    sector_max_error = max_abs_difference(sector, REPORTED_ALPHA_BETA_SECTOR)
    verify("Alpha-beta spin-sector matrix", sector_max_error, 0)
    verify("Occupation mask", (1 << 0) | (1 << 2), REPORTED_OCCUPATION_MASK)

    verify("Crossing minimum gap", 2 * .2, .4)
    verify("Crossing derivative coupling", 1 / (2 * .2), 2.5)
    verify("Exercise minimum gap", 2 * .1, .2)
    verify("Exercise derivative coupling", 1 / (2 * .1), 5)
    s_synthetic = [[1, .5], [.5, 1]]
    d_synthetic = [[2 / 3, 2 / 3], [2 / 3, 2 / 3]]
    verify("Synthetic density trace", trace(d_synthetic), 4 / 3)
    verify("Synthetic overlap-weighted trace", trace(matmul(d_synthetic, s_synthetic)), 2)
    verify("Synthetic squared density trace", trace(matmul(d_synthetic, d_synthetic)), 16 / 9)

    result = {
        "unit": "L038",
        "status": "PASS",
        "source_credit": "Agentic Tech Review Letters, Classiq QAE L038 v1.0 numerical handoff",
        "scope": "Selected classical arithmetic using the producer's numerical matrices and the examples in pp. 4–16.",
        "check_count": len(passed),
        "checks": passed,
        "observations": {
            "density_trace": diagonal_sum,
            "overlap_contribution": overlap_contribution,
            "electron_count": trace(ds),
            "nuclear_repulsion_Ha": nuclear_repulsion,
            "electronic_energy_Ha": electronic_energy,
            "total_energy_Ha": total_energy,
            "four_index_transform_max_difference_Ha": eri_max_error,
            "spin_sector_matrix_max_difference_Ha": sector_max_error,
        },
        "not_rerun": [
            "Gaussian primitive integrals and full self-consistent field convergence",
            "The producer's PySCF comparison and fault injections",
            "Classiq SDK, circuit synthesis, simulator and QPU",
            "Physical experiment",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
