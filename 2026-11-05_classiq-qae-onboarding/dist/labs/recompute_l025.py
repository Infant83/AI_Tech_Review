"""Recompute small ideal MaxCut examples from the L025 equations.

Uses the Python standard library and explicit tensor-product matrix elements.
Run with Python 3.9 or newer to emit the result JSON. No SDK or shots are used.
"""
import cmath
import json
import math


TOLERANCE = 1e-12
PI = math.pi
TRIANGLE_ANGLE = math.atan(1 / math.sqrt(2))
GRAPHS = (
    ("single_edge", 2, ((0, 1),), PI / 2, PI / 8, 1, 1, 1, 0),
    ("triangle", 3, ((0, 1), (1, 2), (0, 2)), TRIANGLE_ANGLE,
     TRIANGLE_ANGLE / 2, 2, 2, 1, 0),
    ("path3", 3, ((0, 1), (1, 2)), PI / 3, PI / 8, 2,
     1 + 3 * math.sqrt(3) / 8, 11 / 32 + 3 * math.sqrt(3) / 16, 17 / 64),
    ("square", 4, ((0, 1), (1, 2), (2, 3), (0, 3)), PI / 4, PI / 8,
     4, 3, 17 / 32, 5 / 4),
)


def cut_values(n, edges):
    """Bit q0 is the leftmost bit of the basis label."""
    labels = [format(i, f"0{n}b") for i in range(2**n)]
    return [sum(x[u] != x[v] for u, v in edges) for x in labels]


def mix(state, n, beta):
    """The matrix element is a product over matching and differing bits."""
    keep = math.cos(beta)
    flip = -1j * math.sin(beta)
    kernels = [keep ** (n - d) * flip**d for d in range(n + 1)]
    return [
        sum(kernels[bin(x ^ y).count("1")] * amplitude
            for y, amplitude in enumerate(state))
        for x in range(2**n)
    ]


def cost_phase(state, costs, gamma):
    return [a * cmath.exp(-1j * gamma * c) for a, c in zip(state, costs)]


def layer(state, n, costs, gamma, beta):
    return mix(cost_phase(state, costs, gamma), n, beta)


def probabilities(state):
    return [abs(a)**2 for a in state]


def mean(weights, values):
    return math.fsum(w * v for w, v in zip(weights, values))


def statistics(weights, costs):
    average = mean(weights, costs)
    optimum = max(costs)
    return {
        "mean_cut": average,
        "variance_cut": mean(weights, [(c - average)**2 for c in costs]),
        "optimal_probability": mean(weights, [c == optimum for c in costs]),
    }


def closed_form(name, gamma, beta):
    if name == "single_edge":
        return (1 + math.sin(4 * beta) * math.sin(gamma)) / 2
    if name == "triangle":
        interference = 0.75 * math.sin(4 * beta) * math.sin(2 * gamma)
        common_neighbor = 1.5 * (math.sin(2 * beta) * math.sin(gamma))**2
        return 1.5 + interference - common_neighbor
    if name == "path3":
        return 1 + math.sin(4 * beta) * math.sin(gamma) * (1 + math.cos(gamma)) / 2
    return 2 + math.sin(4 * beta) * math.sin(2 * gamma)


def recompute():
    checks = []
    canonical = {}

    def check(name, value, expected):
        error = abs(value - expected)
        checks.append({"name": name, "error": error, "passed": error <= TOLERANCE})

    for name, n, edges, gamma, beta, cmax, goal, optimal_prob, var in GRAPHS:
        costs = cut_values(n, edges)
        m = len(edges)
        initial = [1 / math.sqrt(2**n)] * 2**n
        state = layer(initial, n, costs, gamma, beta)
        p = probabilities(state)
        stats = statistics(p, costs)
        canonical[name] = dict(stats, gamma=gamma, beta=beta, max_cut=max(costs))
        check(name + " exact exhaustive maximum", max(costs), cmax)
        check(name + " uniform mean", mean(probabilities(initial), costs), m / 2)
        check(name + " cost phase probability invariance",
              max(abs(v - 1 / 2**n) for v in probabilities(cost_phase(initial, costs, gamma))), 0)
        reverse = probabilities(cost_phase(mix(initial, n, beta), costs, gamma))
        check(name + " reverse order uniform", max(abs(v - 1 / 2**n) for v in reverse), 0)
        check(name + " normalization", math.fsum(p), 1)
        check(name + " complement symmetry", max(abs(a - b) for a, b in zip(p, reversed(p))), 0)
        check(name + " canonical mean", stats["mean_cut"], goal)
        check(name + " canonical optimal probability", stats["optimal_probability"], optimal_prob)
        check(name + " canonical variance", stats["variance_cut"], var)
        identity = layer(state, n, costs, 0, 0)
        check(name + " zero second layer", max(abs(a - b) for a, b in zip(identity, state)), 0)
        for i, (g, b) in enumerate(((gamma, beta), (0.17, 0.31), (0.61, -0.23)), 1):
            value = mean(probabilities(layer(initial, n, costs, g, b)), costs)
            check(f"{name} closed form at angle pair {i}", value, closed_form(name, g, b))
        gamma_off, beta_off = -m * gamma, 2 * beta
        translated = [a * cmath.exp(1j * gamma_off * c / m) for a, c in zip(initial, costs)]
        shifted = mix(translated, n, beta_off / 2)
        check(name + " normalized positive-phase and RX convention",
              max(abs(a - b) for a, b in zip(shifted, state)), 0)

    triangle_costs = cut_values(3, GRAPHS[1][2])
    uniform_triangle = [1 / math.sqrt(8)] * 8
    transferred = statistics(
        probabilities(layer(uniform_triangle, 3, triangle_costs, PI / 2, PI / 8)),
        triangle_costs,
    )
    check("triangle with single-edge angles mean", transferred["mean_cut"], 3 / 4)
    check("triangle with single-edge angles success", transferred["optimal_probability"], 3 / 8)

    triangle = probabilities(layer(uniform_triangle, 3, triangle_costs,
                                   TRIANGLE_ANGLE, TRIANGLE_ANGLE / 2))
    cuts_a = cut_values(3, ((0, 1),))
    cuts_b = cut_values(3, ((1, 2),))
    q_a, q_b = mean(triangle, cuts_a), mean(triangle, cuts_b)
    cov = mean(triangle, [a * b for a, b in zip(cuts_a, cuts_b)]) - q_a * q_b
    check("triangle Bernoulli edge variance", q_a * (1 - q_a), 2 / 9)
    check("triangle adjacent edge covariance", cov, -1 / 9)
    check("triangle total variance from edge covariances", 3 * q_a * (1 - q_a) + 6 * cov, 0)

    edge_costs = cut_values(2, GRAPHS[0][2])
    edge = statistics(probabilities(layer([0.5] * 4, 2, edge_costs, PI / 4, PI / 8)),
                      edge_costs)
    check("edge pi/4 ideal shot variance", edge["variance_cut"], 1 / 8)
    check("edge pi/4 ideal iid standard error at N=1000",
          math.sqrt(edge["variance_cut"] / 1000), math.sqrt(1 / 8000))
    return {
        "unit": "L025",
        "execution_scope": "Independent standard-library ideal statevector and closed-form checks",
        "sdk_executed": False,
        "qpu_executed": False,
        "shots_drawn": 0,
        "producer_validation_suite_rerun": False,
        "tolerance": TOLERANCE,
        "checks_passed": sum(c["passed"] for c in checks),
        "checks_total": len(checks),
        "maximum_absolute_residual": max(c["error"] for c in checks),
        "canonical": canonical,
        "triangle_at_single_edge_angles": transferred,
        "checks": checks,
    }


if __name__ == "__main__":
    result = recompute()
    print(json.dumps(result, indent=2, allow_nan=False))
    if result["checks_passed"] != result["checks_total"]:
        raise SystemExit(1)
