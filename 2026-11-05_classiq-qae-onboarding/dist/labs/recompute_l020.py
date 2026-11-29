#!/usr/bin/env python3
"""Independent finite classical checks for the public L020 archival review.

Standard library only; no SDK, network, synthesis, QPU, random sampling or shots.
This is a separate calculation from the source author's 27-check program.
The largest explicitly stored matrix is 8 by 8. Finite residuals do not certify
all inputs, prove the general theorems, or validate a physical implementation.
"""
import argparse
import cmath
import hashlib
import json
import math
import platform
from pathlib import Path

TOL = 1e-12


def eye(n):
    return [[complex(i == j) for j in range(n)] for i in range(n)]


def scale(a, c):
    return [[c * z for z in row] for row in a]


def add(a, b):
    return [[x + y for x, y in zip(ar, br)] for ar, br in zip(a, b)]


def dagger(a):
    return [[a[j][i].conjugate() for j in range(len(a))] for i in range(len(a[0]))]


def mm(a, b):
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def mv(a, v):
    return [sum(x * y for x, y in zip(row, v)) for row in a]


def inner(u, v):
    return sum(x.conjugate() * y for x, y in zip(u, v))


def norm(v):
    return math.sqrt(max(0.0, inner(v, v).real))


def normalized(v):
    return [x / norm(v) for x in v]


def difference(u, v):
    return [x - y for x, y in zip(u, v)]


def kron(a, b):
    return [[a[i][j] * b[k][l] for j in range(len(a[0])) for l in range(len(b[0]))]
            for i in range(len(a)) for k in range(len(b))]


def block(a):
    return [row[:2] for row in a[:2]]


def entry_residual(a, b):
    return max(abs(x - y) for ar, br in zip(a, b) for x, y in zip(ar, br))


def opnorm2(a):
    q = mm(dagger(a), a)
    tr = (q[0][0] + q[1][1]).real
    disc = math.sqrt(max(0.0, (q[0][0].real - q[1][1].real) ** 2 + 4 * abs(q[0][1]) ** 2))
    return math.sqrt(max(0.0, (tr + disc) / 2))


def run():
    checks = []

    def equal(name, actual, expected):
        residual = abs(actual - expected)
        checks.append({"name": name, "kind": "identity", "residual": residual, "passed": residual <= TOL})

    def matrix(name, actual, expected):
        residual = entry_residual(actual, expected)
        checks.append({"name": name, "kind": "identity", "residual": residual, "passed": residual <= TOL})

    def condition(name, ok, **values):
        checks.append({"name": name, "kind": "condition", "passed": bool(ok), **values})

    identity = eye(2)
    h = [[0.5 + 0j, 1 + 0j], [1 + 0j, -0.9 + 0j]]
    alpha = 1.9
    k = scale(h, 1 / alpha)
    g = [complex(math.sqrt(p)) for p in (2 / 19, 10 / 19, 7 / 19, 0)]
    e0 = [1 + 0j, 0j, 0j, 0j]
    v = normalized(difference(e0, g))
    prep = add(eye(4), scale([[x * y.conjugate() for y in v] for x in v], -2))
    prep_full = kron(prep, identity)
    select = [[0j] * 8 for _ in range(8)]
    branches = [scale(identity, -1), [[0j, 1 + 0j], [1 + 0j, 0j]],
                [[1 + 0j, 0j], [0j, -1 + 0j]], identity]
    for j, a in enumerate(branches):
        for r in range(2):
            for c in range(2):
                select[2 * j + r][2 * j + c] = a[r][c]
    u = mm(mm(dagger(prep_full), select), prep_full)
    pi = [[complex(i == j and i < 2) for j in range(8)] for i in range(8)]
    reflection = add(scale(pi, 2), scale(eye(8), -1))
    walk = mm(reflection, u)
    equal("PREP state normalization", norm(g), 1)
    equal("PREP selected column", norm(difference(mv(prep, e0), g)), 0)
    matrix("PREP unitary", mm(dagger(prep), prep), eye(4))
    matrix("SELECT Hermitian", dagger(select), select)
    matrix("SELECT involution", mm(select, select), eye(8))
    matrix("Full encoding unitary", mm(dagger(u), u), eye(8))
    matrix("Full encoding Hermitian", dagger(u), u)
    matrix("Full encoding involution", mm(u, u), eye(8))
    matrix("Exact normalized good block", block(u), k)
    equal("Hamiltonian spectral norm", opnorm2(h), 0.2 + math.sqrt(1.49))
    condition("EX01 exact and approximate alpha1.2 impossible", opnorm2(h) > 1.2 + 0.01)
    weights_wrong = [4 / 153, 100 / 153, 49 / 153, 0]
    wrong = [[sum(weights_wrong[j] * branches[j][r][c] for j in range(4))
              for c in range(2)] for r in range(2)]
    condition("EX02 probability-as-amplitude changes block", entry_residual(wrong, k) > 0.1)
    positive_branch = add(k, scale(identity, 0.4 / alpha))
    equal("Negative SELECT sign is a physical block difference", opnorm2(add(positive_branch, scale(k, -1))), 0.4 / alpha)
    state0 = [1 + 0j, 0j]
    state1 = [0j, 1 + 0j]
    out0, out1 = mv(k, state0), mv(k, state1)
    p0, p1 = norm(out0) ** 2, norm(out1) ** 2
    equal("EX03 state0 success probability", p0, 125 / 361)
    equal("State1 success probability", p1, 181 / 361)
    equal("EX03 joint good-and-target1 probability", abs(out0[1]) ** 2, 100 / 361)
    equal("EX03 conditional target1 probability", abs(normalized(out0)[1]) ** 2, 4 / 5)
    equal("EX03 mean independent restart count", 1 / p0, 361 / 125)
    k2 = mm(k, k)
    matrix("EX04 explicit K squared", k2, scale([[1.25 + 0j, -0.4 + 0j], [-0.4 + 0j, 1.81 + 0j]], 1 / 3.61))
    matrix("EX04 coherent reused ancilla U squared block", block(mm(u, u)), identity)
    condition("EX04 coherent reuse differs from K squared", opnorm2(add(identity, scale(k2, -1))) > 0.7)
    matrix("EX04 inserted good projection gives product block", block(mm(mm(u, pi), u)), k2)
    p_two = norm(mv(k2, state0)) ** 2
    equal("Two projected successes joint probability", p_two, (1.25 ** 2 + 0.4 ** 2) / alpha ** 4)
    condition("Second conditional input matters", abs(p_two - p0 ** 2) > 0.01)
    matrix("Reflection involution", mm(reflection, reflection), eye(8))
    matrix("Walk unitary", mm(dagger(walk), walk), eye(8))
    matrix("Reverse walk ordering is inverse", mm(u, reflection), dagger(walk))
    matrix("EX04 walk squared Chebyshev block", block(mm(walk, walk)), add(scale(k2, 2), scale(identity, -1)))
    spectrum = []
    for index, lam in enumerate((-0.2 - math.sqrt(1.49), -0.2 + math.sqrt(1.49))):
        target = normalized([1 + 0j, complex(lam - 0.5)])
        good = target + [0j] * 6
        x = lam / alpha
        s = math.sqrt(1 - x * x)
        ug = mv(u, good)
        eta = [(a - x * b) / s for a, b in zip(ug, good)]
        equal("Sector%d normalized eta" % index, norm(eta), 1)
        equal("Sector%d orthogonal eta" % index, abs(inner(good, eta)), 0)
        equal("Sector%d eta outside good subspace" % index, norm(mv(pi, eta)), 0)
        basis = [good, eta]
        reduced = [[inner(row, mv(walk, col)) for col in basis] for row in basis]
        matrix("Sector%d signed two-dimensional walk" % index, reduced, [[complex(x), complex(s)], [complex(-s), complex(x)]])
        theta = math.acos(x)
        for sign in (-1, 1):
            state = [(a + sign * 1j * b) / math.sqrt(2) for a, b in zip(good, eta)]
            phase = (sign * theta / (2 * math.pi)) % 1
            equal("Sector%d sign%d actual walk eigenvector" % (index, sign),
                  norm(difference(mv(walk, state), [cmath.exp(sign * 1j * theta) * z for z in state])), 0)
            equal("Sector%d sign%d cosine energy decoding" % (index, sign), alpha * math.cos(2 * math.pi * phase), lam)
        spectrum.append({"lambda": lam, "theta": theta, "positive_phase_turns": theta / (2 * math.pi)})
    powers = eye(8)
    t_prev, t_current = identity, k
    for degree in range(7):
        if degree == 0:
            polynomial = identity
        elif degree == 1:
            polynomial = k
        else:
            polynomial = add(scale(mm(k, t_current), 2), scale(t_prev, -1))
            t_prev, t_current = t_current, polynomial
        matrix("Chebyshev compressed degree%d" % degree, block(powers), polynomial)
        powers = mm(powers, walk)
    delta = 0.019 / alpha
    beta = math.sqrt(p0)
    equal("EX05 normalized block error", delta, 0.01)
    equal("EX05 normalized vector upper bound", 2 * delta / beta, 0.02 * 19 / math.sqrt(125))
    angle = 0.03
    q = [[complex(math.cos(angle)), complex(-math.sin(angle))],
         [complex(math.sin(angle)), complex(math.cos(angle))]]
    k_tilde = mm(q, k)
    error = opnorm2(add(k_tilde, scale(k, -1)))
    w_tilde = mv(k_tilde, state0)
    actual_vector_error = norm(difference(normalized(w_tilde), normalized(out0)))
    condition("Conditional vector error inequality in physical contraction example",
              error < beta and actual_vector_error <= min(2, 2 * error / beta) + TOL,
              normalized_block_error=error, output_vector_error=actual_vector_error,
              bound=min(2, 2 * error / beta))
    condition("Success probability error inequality",
              abs(norm(w_tilde) ** 2 - p0) <= error * (2 * beta + error) + TOL)
    equal("EX06 phase turn for x=one-half", math.acos(0.5) / (2 * math.pi), 1 / 6)
    equal("EX06 flipped reflection reverses decoded energy", math.cos(2 * math.pi * (1 / 6 + 0.5)), -0.5)
    equal("EX07 T2 at zero", 2 * 0 ** 2 - 1, -1)
    equal("EX07 T3 at zero", 4 * 0 ** 3 - 3 * 0, 0)
    matrix("EX07 endpoints work without eta division", mm([[1 + 0j, 0j], [0j, -1 + 0j]], [[1 + 0j, 0j], [0j, -1 + 0j]]), identity)
    distance_target = 0.0005 / (2 * math.pi * alpha)
    condition("EX08 grid15 finer than sufficient assumed circular distance", 2 ** -15 < distance_target)
    for phase, perturbation in [(0.9999, 0.0003), (0.159743, -0.0002), (0.384424, 0.0007)]:
        shifted = (phase + perturbation) % 1
        circ = min(abs(shifted - phase), 1 - abs(shifted - phase))
        condition("Circular phase Lipschitz bound %.6f" % phase,
                  abs(alpha * math.cos(2 * math.pi * shifted) - alpha * math.cos(2 * math.pi * phase))
                  <= 2 * math.pi * alpha * circ + TOL)
    identity_residuals = [c["residual"] for c in checks if c["kind"] == "identity"]
    report = {"lesson": "L020", "role": "independent archival scientific review",
              "scope": "Finite deterministic classical matrices only; separate from the source author's 27-check suite.",
              "source_author_full_suite_rerun": False,
              "runtime": {"implementation": platform.python_implementation(), "version": platform.python_version()},
              "tolerance": TOL, "maximum_dense_dimension": 8, "random_draws": 0, "shots": 0,
              "SDK_import_model_synthesis_backend_QPU_physical_executed": False,
              "checks": checks, "check_groups": len(checks), "passed": sum(c["passed"] for c in checks),
              "failed": sum(not c["passed"] for c in checks),
              "maximum_identity_entry_or_vector_residual": max(identity_residuals),
              "spectrum": spectrum, "p0": p0, "p1": p1, "two_success_joint_probability": p_two,
              "EX08_sufficient_assumed_circular_distance": distance_target,
              "limits": ["Finite floating-point examples are not an all-input interval certificate.",
                         "No QPE, QSP, QSVT or SDK circuit was constructed or executed.",
                         "No general complexity theorem or practical quantum advantage was experimentally verified."]}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    result["code_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["check_groups", "passed", "failed", "maximum_identity_entry_or_vector_residual"]}))
    raise SystemExit(0 if result["failed"] == 0 else 1)
