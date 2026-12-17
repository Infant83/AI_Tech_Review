"""Independent, standard-library arithmetic audit of L033's fixed model.

Run with Python 3; stdout is a public-safe JSON record. This implementation
does not import or execute the author's code, SDK, quantum algorithms, random
samplers, market services, PDF tools, or external numerical packages.
"""

import json
from math import ceil, exp, fsum, inf, isclose, log, pi, sin, sqrt
from statistics import NormalDist


NORMAL = NormalDist()
S0, K, RATE, VOL, TIME = 100.0, 100.0, 0.05, 0.2, 1.0
LOW, HIGH = -4.0, 4.0
COUNTS = (8, 16, 32, 64, 128)
IDENTITY_TOLERANCE = 1e-10
PRINTED_TOLERANCE = 6e-10
QUADRATURE_TOLERANCE = 1e-8


def cdf(z):
    if z == inf:
        return 1.0
    if z == -inf:
        return 0.0
    return NORMAL.cdf(z)


def phi(z):
    return exp(-z * z / 2) / sqrt(2 * pi)


def full_prices(spot=S0, strike=K, rate=RATE, vol=VOL, time=TIME):
    discount = exp(-rate * time)
    if time == 0:
        return max(spot - strike, 0), max(strike - spot, 0)
    if vol == 0:
        return max(spot - strike * discount, 0), max(strike * discount - spot, 0)
    if strike == 0:
        return spot, 0.0
    width = vol * sqrt(time)
    d2 = (log(spot / strike) + (rate - vol * vol / 2) * time) / width
    d1 = d2 + width
    return (spot * cdf(d1) - strike * discount * cdf(d2),
            strike * discount * cdf(-d2) - spot * cdf(-d1))


def adaptive_simpson(function, left, right, tolerance=1e-11):
    """Independent smooth-domain quadrature; not an error certification."""
    calls = 0

    def evaluate(x):
        nonlocal calls
        calls += 1
        return function(x)

    def recurse(a, b, fa, fm, fb, estimate, tol, depth):
        mid = (a + b) / 2
        fl, fr = evaluate((a + mid) / 2), evaluate((mid + b) / 2)
        first = (mid - a) * (fa + 4 * fl + fm) / 6
        second = (b - mid) * (fm + 4 * fr + fb) / 6
        delta = first + second - estimate
        if depth == 0:
            raise ValueError("adaptive quadrature depth exhausted")
        if abs(delta) <= 15 * tol:
            return first + second + delta / 15
        return (recurse(a, mid, fa, fl, fm, first, tol / 2, depth - 1)
                + recurse(mid, b, fm, fr, fb, second, tol / 2, depth - 1))

    middle = (left + right) / 2
    fa, fm, fb = evaluate(left), evaluate(middle), evaluate(right)
    answer = recurse(left, right, fa, fm, fb,
                     (right - left) * (fa + 4 * fm + fb) / 6,
                     tolerance, 20)
    return answer, calls


def verify():
    checks, residuals = [], {"identity": [], "printed": [], "quadrature": []}

    def near(actual, expected, kind="identity"):
        difference = abs(actual - expected)
        residuals[kind].append(difference)
        tolerance = {"identity": IDENTITY_TOLERANCE,
                     "printed": PRINTED_TOLERANCE,
                     "quadrature": QUADRATURE_TOLERANCE}[kind]
        return isclose(actual, expected, rel_tol=0, abs_tol=tolerance)

    def check(name, condition):
        checks.append({"name": name, "passed": bool(condition)})

    discount = exp(-RATE * TIME)
    drift, width = (RATE - VOL * VOL / 2) * TIME, VOL * sqrt(TIME)
    threshold = (log(K / S0) - drift) / width
    stock = lambda z: S0 * exp(drift + width * z)
    payoff = lambda z: max(stock(z) - K, 0)

    def interval_call(left, right, strike=K):
        boundary = (log(strike / S0) - drift) / width
        start = max(left, boundary)
        if right <= start:
            return 0.0
        return (S0 * (cdf(right - width) - cdf(start - width))
                - strike * discount * (cdf(right) - cdf(start)))

    call, put = full_prices()
    retained = cdf(HIGH) - cdf(LOW)
    truncated = interval_call(LOW, HIGH)
    lower_tail, upper_tail = interval_call(-inf, LOW), interval_call(HIGH, inf)
    cap = stock(HIGH) - K
    factor = discount * retained * cap
    lipschitz = width * stock(HIGH)

    check("risk-neutral stock moment discounts to the initial stock",
          near(discount * S0 * exp(drift + width * width / 2), S0))
    check("Black-Scholes call, put and full put-call parity",
          near(call, 10.4505835722, "printed")
          and near(put, 5.5735260223, "printed")
          and near(call - put, S0 - K * discount))
    check("exercise threshold and distinct stock-weighted normal probability",
          near(threshold, -.15) and near(-threshold, .15)
          and near(width - threshold, .35)
          and cdf(-threshold) != cdf(width - threshold))
    check("tilted-normal identity at three declared scalar points",
          all(near(exp(width * z) * phi(z), exp(width * width / 2) * phi(z - width))
              for z in (-4., 0., 4.)))
    check("retained mass, exact-form truncated call and tail decomposition",
          near(retained, .999936657516, "printed")
          and near(truncated, 10.4463614295, "printed")
          and near(call, truncated + lower_tail + upper_tail))
    check("canonical upper-tail loss obeys stock envelope; lower tail is zero",
          lower_tail == 0 and near(upper_tail, .004222142678, "printed")
          and upper_tail <= S0 * cdf(width - HIGH)
          and near(S0 * cdf(width - HIGH), .007234804393, "printed"))
    check("conditional renormalization changes the target until retained mass is restored",
          near(truncated / retained, 10.4470231699, "printed")
          and near(truncated / retained - truncated, .0006617404, "printed")
          and truncated / retained != truncated)

    grids = []
    for count in COUNTS:
        step = (HIGH - LOW) / count
        edges = [LOW + j * step for j in range(count + 1)]
        masses = [cdf(edges[j + 1]) - cdf(edges[j]) for j in range(count)]
        probabilities = [mass / retained for mass in masses]
        mids = [(edges[j + 1] + edges[j]) / 2 for j in range(count)]
        values = [payoff(z) for z in mids]
        normalized = [value / cap for value in values]
        success = fsum(q * f for q, f in zip(probabilities, normalized))
        price = discount * fsum(p * value for p, value in zip(masses, values))
        bound = discount * retained * lipschitz * step / 2
        grids.append(dict(N=count, a=success, price_CU=price,
                          cell_mass_sum=fsum(masses), conditional_mass_sum=fsum(probabilities),
                          minimum_mass=min(masses), minimum_loading=min(normalized),
                          maximum_loading=max(normalized),
                          absolute_midpoint_error_CU=abs(price - truncated),
                          sufficient_midpoint_bound_CU=bound))
        if count == 64:
            q64, f64, values64 = probabilities, normalized, values
    check("five CDF-mass grids normalize and keep every local payoff in range",
          all(0 <= grid["a"] <= 1 and grid["minimum_mass"] >= 0
              and 0 <= grid["minimum_loading"] <= grid["maximum_loading"] <= 1
              and near(grid["cell_mass_sum"], retained)
              and near(grid["conditional_mass_sum"], 1) for grid in grids))
    # Separately reconstruct every grid; nothing is read from the author's JSON.
    restoration_residuals = []
    for grid in grids:
        restoration_residuals.append(abs(factor * grid["a"] - grid["price_CU"]))
    check("all five unnormalized price sums equal DPB times success probability",
          all(near(factor * grid["a"], grid["price_CU"]) for grid in grids)
          and near(factor, 123.0164914360, "printed"))
    printed = ((.0903913527, 11.1196270687, .6732656392, 21.8133408563),
               (.0857438591, 10.5479087145, .1015472850, 10.9066704281),
               (.0849814520, 10.4541200578, .0077586283, 5.4533352141),
               (.0849925869, 10.4554898425, .0091284130, 2.7266676070),
               (.0849225739, 10.4468770873, .0005156578, 1.3633338035))
    check("all twenty printed finite-grid entries agree with independent sums",
          all(near(grid[key], shown, "printed")
              for grid, row in zip(grids, printed)
              for key, shown in zip(("a", "price_CU", "absolute_midpoint_error_CU",
                                     "sufficient_midpoint_bound_CU"), row)))
    check("Lipschitz sufficient bounds halve without requiring monotone actual errors",
          all(grid["absolute_midpoint_error_CU"] <= grid["sufficient_midpoint_bound_CU"]
              for grid in grids)
          and all(near(grids[j]["sufficient_midpoint_bound_CU"],
                       2 * grids[j + 1]["sufficient_midpoint_bound_CU"])
                  for j in range(4))
          and grids[2]["absolute_midpoint_error_CU"] < grids[3]["absolute_midpoint_error_CU"])
    quadrature, evaluations = adaptive_simpson(
        lambda z: discount * (stock(z) - K) * phi(z), threshold, HIGH)
    check("independent adaptive quadrature agrees with truncated closed form",
          near(quadrature, truncated, "quadrature"))
    cell_mass, midpoint_density = cdf(-3) - cdf(-4), phi(-3.5)
    check("exercise cell probability differs from midpoint density times width",
          near(cell_mass, .001318226790, "printed")
          and near(midpoint_density, .000872682695, "printed")
          and abs(cell_mass - midpoint_density) > 1e-4)
    check("lognormal density includes the coordinate Jacobian at three points",
          all(near(phi((log(stock(z) / S0) - drift) / width) / (width * stock(z))
                   * width * stock(z), phi(z)) for z in (-3.5, 0., 3.5)))

    moved = q64.copy()
    moved[0] -= 1e-6
    moved[-1] += 1e-6
    tv = fsum(abs(x - y) for x, y in zip(q64, moved)) / 2
    original = grids[3]
    moved_a = fsum(q * f for q, f in zip(moved, f64))
    transfer_price = factor * (moved_a - original["a"])
    check("extreme-cell probability transfer obeys the TV price bound",
          moved[0] >= 0 and near(fsum(moved), 1) and near(tv, 1e-6)
          and near(transfer_price, .0001203068, "printed")
          and abs(transfer_price) <= factor * tv + IDENTITY_TOLERANCE)
    rounded = [round(f * 256) / 256 for f in f64]
    rounded_a = fsum(q * f for q, f in zip(q64, rounded))
    rounding_price = factor * (rounded_a - original["a"])
    rounding_bound = factor * fsum(q * abs(a - b) for q, a, b in zip(q64, rounded, f64))
    check("one-over-256 payoff rounding changes the target within a weighted bound",
          near(rounded_a - original["a"], -.0000506302, "printed")
          and near(rounding_price, -.0062283446, "printed")
          and near(rounding_bound, .0629079374, "printed")
          and abs(rounding_price) <= rounding_bound and abs(rounding_price) > .005)
    squared_mass = fsum(q * q for q in q64)
    wrong_q_price = factor * fsum(q * q / squared_mass * f for q, f in zip(q64, f64))
    wrong_f_price = factor * fsum(q * f * f for q, f in zip(q64, f64))
    check("probability-as-amplitude and payoff-as-amplitude mistakes change the price",
          near(wrong_q_price, 7.6371569865, "printed")
          and near(wrong_f_price, 2.6479671884, "printed"))
    interval_radius = factor * 1e-4
    illustrative_interval = [original["price_CU"] - interval_radius,
                             original["price_CU"] + interval_radius]
    check("the illustrative probability interval maps to the stated currency interval",
          near(illustrative_interval[0], 10.4431881933, "printed")
          and near(illustrative_interval[1], 10.4677914916, "printed"))
    allocation = {"tail": .005, "midpoint": .025, "loading": .005, "AE": .015}
    constant = discount * retained * lipschitz * (HIGH - LOW) / 2
    sufficient_n = ceil(constant / allocation["midpoint"])
    allowed_a = allocation["AE"] / factor
    # Solve e*M^2 - pi*M - pi^2 >= 0; no large grid is constructed.
    sufficient_m = ceil(pi * (1 + sqrt(1 + 4 * allowed_a)) / (2 * allowed_a))
    ae_bound = lambda size: pi / size + pi * pi / (size * size)
    check("scalar error allocations give the stated sufficient integer sizes",
          near(fsum(allocation.values()), .05)
          and upper_tail <= allocation["tail"]
          and sufficient_n == 6981 and sufficient_m == 25768
          and constant / sufficient_n <= .025 < constant / (sufficient_n - 1)
          and ae_bound(sufficient_m) <= allowed_a < ae_bound(sufficient_m - 1)
          and near(.005 / factor, 4.0644956961722056e-5)
          and near(allowed_a, .00012193487088516616))
    next_power = lambda value: 1 << (value - 1).bit_length()
    check("binary-label and standard QPE counts are scalar bookkeeping only",
          next_power(sufficient_n) == 8192 and next_power(sufficient_m) == 32768
          and 8192 == 2**13 and sum(2**j for j in range(15)) == 32767
          and 32768 + 32767 == 65535 and near(8 / pi**2, .8105694691387022))
    check("zero-time, zero-volatility and zero-strike branches avoid division by zero",
          full_prices(time=0) == (0., 0.)
          and near(full_prices(vol=0)[0], 4.8770575499, "printed")
          and full_prices(strike=0) == (100., 0.))
    truncated_stock = S0 * (cdf(HIGH - width) - cdf(LOW - width))
    truncated_put = discount * K * (cdf(threshold) - cdf(LOW)) - S0 * (
        cdf(threshold - width) - cdf(LOW - width))
    check("truncated put-call parity uses truncated stock moment and retained mass",
          near(truncated - truncated_put, truncated_stock - K * discount * retained))
    changed_strike_lower_tail = interval_call(-inf, LOW, strike=1.)
    huge_strike = 2 * stock(HIGH)
    check("changed strike can create a positive lower tail or zero retained payoff",
          near(changed_strike_lower_tail, .001304448284, "printed")
          and changed_strike_lower_tail > 0 and interval_call(LOW, HIGH, huge_strike) == 0
          and full_prices(strike=huge_strike)[0] > 0)
    combined_a = fsum(q * f for q, f in zip(moved, rounded))
    bound_a = tv + fsum(q * abs(a - b) for q, a, b in zip(moved, rounded, f64))
    lower = factor * (combined_a - 1e-4) - original["sufficient_midpoint_bound_CU"] - factor * bound_a
    upper = factor * (combined_a + 1e-4) + original["sufficient_midpoint_bound_CU"] + factor * bound_a + upper_tail
    check("one-sided tail and deterministic input bounds give the stated CI mapping",
          abs(combined_a - original["a"]) <= bound_a + IDENTITY_TOLERANCE
          and lower <= call <= upper)
    check("angle-to-success map is Lipschitz on the declared physical angle range",
          all(abs(sin(y)**2 - sin(x)**2) <= abs(y - x) + IDENTITY_TOLERANCE
              for x, y in ((0., .01), (.3, .31), (.8, .81), (pi / 2 - .01, pi / 2))))

    return {
        "status": "PASS" if all(row["passed"] for row in checks) else "FAIL",
        "scope": "Independent standard-library scalar arithmetic, five finite CDF-mass grids and adaptive quadrature for a fixed educational no-dividend lognormal model.",
        "source_author_validation_suite_rerun": False,
        "arithmetic": "binary64; not exact real or certified interval arithmetic",
        "midpoint_grid_sizes": COUNTS,
        "total_midpoint_cells_constructed": sum(COUNTS),
        "adaptive_quadrature_function_evaluations": evaluations,
        "quadrature_is_a_finite_crosscheck_not_a_rigorous_error_certificate": True,
        "large_budget_grids_or_phase_grids_constructed": False,
        "quantum_statevectors_or_matrices": 0,
        "RNG_calls_or_samples_or_measurements": 0,
        "SDK_synthesis_AE_IQAE_QPE_QPU_market_services_run": False,
        "check_count": len(checks),
        "checks": checks,
        "tolerances": {"identity": IDENTITY_TOLERANCE, "printed": PRINTED_TOLERANCE,
                       "quadrature": QUADRATURE_TOLERANCE},
        "maximum_absolute_residuals": {name: max(values, default=0) for name, values in residuals.items()},
        "reference": {"full_call_CU": call, "full_put_CU": put,
                      "retained_mass": retained, "truncated_call_CU": truncated,
                      "conditional_call_CU": truncated / retained,
                      "upper_tail_CU": upper_tail, "lower_tail_CU": lower_tail,
                      "price_restoration_factor_CU": factor, "payoff_cap_CU": cap,
                      "adaptive_quadrature_CU": quadrature},
        "grids": grids,
        "perturbations": {"TV": tv, "TV_price_change_CU": transfer_price,
                          "rounding_price_change_CU": rounding_price,
                          "rounding_weighted_bound_CU": rounding_bound,
                          "wrong_probability_amplitudes_price_CU": wrong_q_price,
                          "wrong_payoff_amplitudes_price_CU": wrong_f_price},
        "budget": {"sufficient_integer_N": sufficient_n, "binary_N": next_power(sufficient_n),
                   "sufficient_integer_M": sufficient_m, "binary_M": next_power(sufficient_m),
                   "AE_allowed_probability_error": allowed_a,
                   "loading_allowed_probability_error": .005 / factor},
    }


if __name__ == "__main__":
    result = verify()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "PASS":
        raise SystemExit(1)
