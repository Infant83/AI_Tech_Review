"""지시 순서대로 선택을 적는다. 모든 금액은 억 원 단위다."""
from itertools import product

orders = [(0, 1, 6), (1, 2, 5), (2, 0, 5), (0, 2, 3)]


def settle(bits, a=2):
    balance = [a, 0, 1]
    gross = 0
    for bit, (sender, receiver, cash) in zip(bits, orders):
        if bit == "1":
            balance[sender] -= cash
            balance[receiver] += cash
            gross += cash
    assert sum(balance) == a + 1
    return gross, balance  # 동시결제는 전부 반영한 뒤 잔액을 판정한다.


def feasible(a):
    possible = {}
    for bits in product("01", repeat=4):
        key = "".join(bits)
        value, balance = settle(key, a)
        if min(balance) >= 0:
            possible[key] = value
    return possible


assert not any([2, 0, 1][i] >= cash for i, _, cash in orders)
assert feasible(2) == {"0000": 0, "1110": 16}
assert feasible(0) == {"0000": 0}
assert settle("1110")[1] == [1, 1, 1]
assert min(a for a in range(5) if "1110" in feasible(a)) == 1
assert min(a for a in range(5) if "1111" in feasible(a)) == 4

bars = [(when + " " + bundle, settle(bits, a)[1][0])
        for when, a in [("예약 전", 2), ("예약 후", 0)]
        for bundle, bits in [("세 건", "1110"), ("네 건", "1111")]]
assert [b for _, b in bars] == [1, -2, -1, -4]
rows = [(bits, 1 / 4, int(min(settle(bits)[1]) >= 0))
        for bits in ("0000", "0001", "1110", "1111")]
fix = 2
flag = sum(p * z for _, p, z in rows)
paid = sum(p * z for key, p, z in rows if settle(key)[0] > 0)
assert flag == 0.5 and paid / flag == 0.5

if __name__ == "__main__":
    print("예약 전후 가능한 묶음과 처리 총액", feasible(2), feasible(0))
    print("A 잔액", bars, "플래그 확률", flag)
    from math import asin, sqrt
    print(f"row = {fix}, angle = {2 * asin(sqrt(rows[fix][2])):.12f} rad")
    print(f"P(flag=1) = {sum(p * z for _, p, z in rows):.12f}")
