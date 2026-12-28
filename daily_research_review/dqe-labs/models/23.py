"""네 점의 고전 DFT와 평균제곱 가속도. 입력 가속도 단위는 m/s²."""
from cmath import exp
from math import isclose, pi

def spectrum(x):
    n = len(x)
    power = [abs(sum(v * exp(-2j * pi * k * j / n)
                     for j, v in enumerate(x))) ** 2 / n ** 2 for k in range(n)]
    mean_square = sum(v * v for v in x) / n
    assert isclose(sum(power), mean_square)
    return mean_square, power[1] + power[3], [v / mean_square for v in power]

signal = [3, -1, -1, -1]
bars = []
for name, scale in (("A", 1), ("B", 2)):
    m, s, probabilities = spectrum([scale * v for v in signal])
    assert isclose(s / m, 2 / 3)
    bars.extend([(name + " 전체", m), (name + " 250 Hz", round(s, 12))])
assert [value for _, value in bars] == [3, 2, 12, 8]

# 두 펌프의 정규화된 스펙트럼은 같다.
rows = [(f"k = {k}", p, int(k in (1, 3))) for k, p in enumerate(probabilities)]
fix = 3
assert isclose(sum(p * z for _, p, z in rows), 2 / 3)
assert 12 * probabilities[1] < 5 <= 12 * (probabilities[1] + probabilities[3])
m, s, _ = spectrum([1.6 * v for v in signal])
assert isclose(s, 5.12) and isclose(s - m * 0.10, 4.352) and s - m * 0.10 < 5

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
