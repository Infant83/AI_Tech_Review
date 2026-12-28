"""리튬 삽입 에너지와 시간 예산. 에너지 단위는 모체 화학식 단위당 meV."""
from math import isclose

left, middle, right = 0, -520, -1000
bound = 6 + 3
mixture = (left + right) / 2
assert middle + bound < mixture and bound / 0.5 <= 20

def voltages(e):
    return (left - e) / 0.5, (e - right) / 0.5  # mV, 전자 1개/Li

bars = []
for e in (middle + bound, middle, middle - bound):
    first, second = voltages(e)
    assert (first + second) / 2 == 1000
    bars.append((f"{e} meV", first - second))
assert [v for _, v in bars] == [44, 80, 116]

# 세 자리 소수 시간까지 정수로 다뤄 시한에서의 반올림을 피한다.
available = 10000 - 2200
attempts = available // 800
fail = 0.75
need = 1
while 1 - fail ** need < 0.95:
    need += 1
assert (attempts, need) == (9, 11)
assert available // 710 == 10 and (need * 710 - available) * 3600 == 36 * 1000

miss = fail ** 4
rows = [("4회 내 성공", 1 - miss, 1.0),
        ("4회 모두 실패", miss, 1 - fail ** (attempts - 4))]
fix = 1
assert isclose(sum(p * z for _, p, z in rows), 1 - fail ** attempts)

if __name__ == "__main__":
    from math import asin, sqrt
    print(bars)
    print(rows)
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
