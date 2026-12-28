"""라만 간격과 양 끝점의 비교. 파수 단위는 1/cm다."""
from math import hypot


def predicted(a, b, g):
    # 대각값 차와 결합의 두 배로 고유값 간격을 구한다.
    gap = hypot(a - b, 2 * g)
    low, high = (a + b - gap) / 2, (a + b + gap) / 2
    assert low * high == a * b - g * g
    return gap - 2, gap + 2


def observed(error, upper=4090):
    # 끝점에서의 비교를 위해 0.1 단위 정수로 먼저 계산한다.
    center = upper - 3860
    return (center - 2 * error) / 10, (center + 2 * error) / 10


def overlap(a, b):
    return int(max(a[0], b[0]) <= min(a[1], b[1]))


models = {"A": predicted(390, 406, 6), "B": predicted(386, 410, 5)}
samples = {"첫 측정": observed(5), "재측정": observed(2)}
assert list(models.values()) == [(18, 22), (24, 28)]
assert list(samples.values()) == [(22, 24), (22.6, 23.4)]
bars = [(name, (lo + hi) / 2) for name, (lo, hi) in
        [*models.items(), *samples.items()]]
rows = [(test + " " + label, 0.25, overlap(data, interval))
        for test, data in samples.items() for label, interval in models.items()]
fix = 1
flag = sum(p * z for _, p, z in rows)
assert [z for _, _, z in rows] == [1, 1, 0, 0] and flag == 0.5
shifted = observed(2, 4084)
assert shifted == (22, 22.8)
assert [name for name, span in models.items() if overlap(span, shifted)] == ["A"]

if __name__ == "__main__":
    print("예측", models, "관측", samples)
    print("판정", rows, "플래그 확률", flag, "피크 이동 후", shifted)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
