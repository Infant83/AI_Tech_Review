"""Check L031's synthetic two-period model with Python's standard library.

Run with Python 3 and redirect stdout to reproduce the JSON result. The
published counts are treated as fixed inputs. This program neither generates
samples nor runs any author code, financial service, SDK, or hardware.
"""

import json
from fractions import Fraction
from math import log, sqrt


PATHS = ("UU", "UD", "DU", "DD")
STOCK = Fraction(100)
UP = Fraction(6, 5)
DOWN = Fraction(4, 5)
GROSS = Fraction(21, 20)
STRIKE = Fraction(100)
PHYSICAL_UP = Fraction(3, 4)
COUNTS = (
    (1609, 978, 953, 556), (1541, 962, 987, 606),
    (1608, 990, 975, 523), (1648, 958, 991, 499),
    (1602, 1023, 954, 517), (1617, 918, 979, 582),
    (1612, 971, 933, 580), (1584, 998, 973, 541),
    (1589, 1005, 923, 579), (1618, 938, 964, 576),
    (1589, 972, 956, 579), (1603, 1017, 925, 551),
)


def path_weights(up_probability):
    return [
        up_probability ** path.count("U") * (1 - up_probability) ** path.count("D")
        for path in PATHS
    ]


def mean(values, weights):
    return sum(value * weight for value, weight in zip(values, weights))


def hedge(stock, next_up, next_down):
    shares = (next_up - next_down) / (stock * (UP - DOWN))
    cash = (next_down - shares * stock * DOWN) / GROSS
    return shares, cash


def sample_stats(values, counts):
    count = sum(counts)
    estimate = mean(values, [Fraction(hits, count) for hits in counts])
    squared_deviations = sum(hits * (value - estimate) ** 2 for hits, value in zip(counts, values))
    sample_variance = squared_deviations / (count - 1)
    return estimate, sqrt(float(sample_variance / count))


def verify():
    checks = []

    def check(name, condition):
        if not condition:
            raise ValueError(name)
        checks.append(name)

    q = (GROSS - DOWN) / (UP - DOWN)
    discount = GROSS ** -2
    probabilities = path_weights(q)
    stock_at_expiry = [STOCK * UP ** path.count("U") * DOWN ** path.count("D") for path in PATHS]
    payoffs = [max(spot - STRIKE, 0) for spot in stock_at_expiry]
    prices = [discount * payoff for payoff in payoffs]
    exact_price = mean(prices, probabilities)

    check("no-arbitrage inequality and risk-neutral up probability",
          DOWN < GROSS < UP and 0 < q < 1 and q == Fraction(5, 8))
    check("four risk-neutral path masses sum to one",
          probabilities == [Fraction(n, 64) for n in (25, 15, 15, 9)] and sum(probabilities) == 1)
    check("the four paths end at three prices and only UU pays",
          stock_at_expiry == [144, 96, 96, 64] and payoffs == [44, 0, 0, 0])
    check("terminal payoff expectation and one discount",
          mean(payoffs, probabilities) == Fraction(275, 16) and exact_price == Fraction(6875, 441))
    check("recombining terminal states preserves the European payoff",
          mean([prices[0], prices[1], prices[3]],
               [probabilities[0], probabilities[1] + probabilities[2], probabilities[3]]) == exact_price)
    conditional_value = [
        mean(payoffs[start:start + 2], [q, 1 - q]) / GROSS for start in (0, 2)
    ]
    check("risk-neutral backward induction agrees with the terminal sum",
          conditional_value == [Fraction(550, 21), 0]
          and mean(conditional_value, [q, 1 - q]) / GROSS == exact_price)
    initial_shares, initial_cash = hedge(STOCK, *conditional_value)
    up_shares, up_cash = hedge(STOCK * UP, *payoffs[:2])
    down_shares, down_cash = hedge(STOCK * DOWN, *payoffs[2:])
    check("initial hedge has the stated shares and debt",
          (initial_shares, initial_cash) == (Fraction(55, 84), -Fraction(22000, 441))
          and initial_shares * STOCK + initial_cash == exact_price)
    check("node hedges replicate all four terminal payoffs",
          (up_shares, up_cash, down_shares, down_cash)
          == (Fraction(11, 12), -Fraction(1760, 21), 0, 0)
          and [stock_at_expiry[i] * shares + GROSS * cash
               for i, (shares, cash) in enumerate([(up_shares, up_cash)] * 2 + [(down_shares, down_cash)] * 2)]
          == payoffs)
    check("both hedge rebalances are self-financing",
          GROSS * initial_cash - (up_shares - initial_shares) * STOCK * UP == up_cash
          and GROSS * initial_cash - (down_shares - initial_shares) * STOCK * DOWN == down_cash)

    discounted_stock = [discount * spot for spot in stock_at_expiry]
    physical_probabilities = path_weights(PHYSICAL_UP)
    physical_mean = mean(prices, physical_probabilities)
    check("discounted stock has mean 100 under pricing probability",
          mean(discounted_stock, probabilities) == STOCK
          and mean(discounted_stock, physical_probabilities) == Fraction(48400, 441))
    check("call price lies between its exact no-arbitrage bounds",
          STOCK - discount * STRIKE == Fraction(4100, 441) < exact_price < STOCK)
    check("zero and high strikes yield stock value and zero respectively",
          discount * mean(stock_at_expiry, probabilities) == STOCK
          and all(max(spot - 200, 0) == 0 for spot in stock_at_expiry))
    check("physical mean targets a different quantity",
          physical_mean == Fraction(1100, 49) and physical_mean - exact_price == Fraction(3025, 441))
    likelihood_ratios = [target / proposal for target, proposal in zip(probabilities, physical_probabilities)]
    check("importance reweighting recovers the price",
          likelihood_ratios == [Fraction(25, 36), Fraction(5, 4), Fraction(5, 4), Fraction(9, 4)]
          and mean(likelihood_ratios, physical_probabilities) == 1
          and mean([weight * price for weight, price in zip(likelihood_ratios, prices)],
                   physical_probabilities) == exact_price)
    check("incomplete market admits different call prices with the same stock mean",
          all(mean([80, 100, 120], [a, 1 - 2 * a, a]) == 100 for a in [Fraction(1, 4), Fraction(1, 3)])
          and [mean([0, 0, 20], [a, 1 - 2 * a, a]) for a in [Fraction(1, 4), Fraction(1, 3)]]
          == [5, Fraction(20, 3)])

    centered_y = [value - exact_price for value in prices]
    centered_z = [value - STOCK for value in discounted_stock]
    stock_variance = mean([z * z for z in centered_z], probabilities)
    covariance = mean([y * z for y, z in zip(centered_y, centered_z)], probabilities)
    beta = covariance / stock_variance
    controls = [value - beta * z for value, z in zip(prices, centered_z)]
    variance = mean([y * y for y in centered_y], probabilities)
    control_variance = mean([(value - exact_price) ** 2 for value in controls], probabilities)
    check("optimal fixed control coefficient preserves the pricing mean",
          beta == Fraction(825, 1196) and mean(controls, probabilities) == exact_price)
    check("exact variance reduction agrees with the lecture",
          variance == Fraction(24578125, 64827)
          and control_variance == Fraction(968000000, 19383273)
          and control_variance / variance == Fraction(512, 3887))
    check("actual support of the controlled payoff determines its narrower range",
          min(controls) == Fraction(130625, 14651) and max(controls) == Fraction(1271875, 43953)
          and max(controls) - min(controls) == Fraction(880000, 43953))
    first_sample_size = sum(COUNTS[0])
    factor = sqrt(log(40) / (2 * first_sample_size))
    radius = float(max(prices) - min(prices)) * factor
    control_radius = float(max(controls) - min(controls)) * factor
    check("Hoeffding radii for the two payoff ranges",
          abs(radius - 0.84688870) < 1e-8 and abs(control_radius - 0.42486055) < 1e-8)

    combined = [sum(column) for column in zip(*COUNTS)]
    check("published count table has the stated size and column totals",
          all(sum(counts) == 4096 for counts in COUNTS) and sum(combined) == 49152
          and combined == [19220, 11730, 11513, 6689])
    samples = [sample_stats(prices, counts) for counts in COUNTS]
    control_samples = [sample_stats(controls, counts) for counts in COUNTS]
    check("pooled payoff from the count table equals the mean of its equally sized rows",
          sample_stats(prices, combined)[0] == sum(value for value, _ in samples) / len(samples)
          and sample_stats(controls, combined)[0] == sum(value for value, _ in control_samples) / len(samples))
    check("first-row estimates and first-row approximate confidence bounds",
          abs(float(samples[0][0]) - 15.677260) < 5e-7
          and abs(float(control_samples[0][0]) - 15.513511) < 5e-7
          and abs(float(samples[0][0]) - 1.95996398454 * samples[0][1] - 15.08029231) < 1e-8
          and abs(float(control_samples[0][0]) - 1.95996398454 * control_samples[0][1] - 15.29866298) < 1e-8)
    observed_inclusions = [
        sum(abs(float(value - exact_price)) <= 1.95996398454 * se for value, se in series)
        for series in [samples, control_samples]
    ]
    check("published approximate intervals include the exact price in 12 and 9 rows",
          observed_inclusions == [12, 9])

    payoff_range = max(prices)
    ideal_probability = mean([value / payoff_range for value in prices], probabilities)
    erroneous_probability = probabilities[0] ** 2 / sum(mass ** 2 for mass in probabilities)
    check("ideal normalized payoff and squared-weight counterexample",
          ideal_probability == Fraction(25, 64) and payoff_range * ideal_probability == exact_price
          and erroneous_probability == Fraction(625, 1156) != ideal_probability)
    check("a tenth of a current currency unit maps to the stated probability error",
          Fraction(1, 10) / payoff_range == Fraction(441, 176000))

    return {
        "scope": "Independent exact arithmetic for L031 and recomputation from the printed synthetic count table.",
        "source_author_validation_suite_rerun": False,
        "random_paths_generated_for_this_check": 0,
        "sdk_synthesis_sampling_qpu_or_market_services_run": False,
        "path_order": PATHS,
        "pricing_up_probability": str(q),
        "pricing_path_probabilities": list(map(str, probabilities)),
        "discount_factor": str(discount),
        "risk_neutral_price_cu": str(exact_price),
        "physical_discounted_mean_cu": str(physical_mean),
        "difference_cu": str(physical_mean - exact_price),
        "control_coefficient": str(beta),
        "variances_cu_squared": [str(variance), str(control_variance)],
        "control_to_original_variance_ratio": str(control_variance / variance),
        "hoeffding_radii_cu_approx": [round(radius, 8), round(control_radius, 8)],
        "printed_count_table_totals": combined,
        "approximate_interval_inclusions_out_of_twelve": observed_inclusions,
        "ideal_indicator_probability": str(ideal_probability),
        "check_count": len(checks),
        "checks": checks,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
