"""Short independent formulae at the boundary between the problem and Qmod.
Each block derives the target flag probabilities, then reads out a quantity with units.
"""
RECIPES = {
1: ("""# 선택한 두 경로의 주문표를 이어 붙인다. 누락과 중복은 따로 센다.
orders = ['ABCD', 'ACBD', 'ADBC', 'ACAD']
goal = [int(all(s.count(x) == 1 for x in 'ABCD')) for s in orders]""",
    "100 * a", "네 쌍 중 유효한 비율 (%)"),
2: ("""# 같은 온도와 전인자를 가정한다. 가장 작은 장벽에 대한 상대 속도다.
barrier = [0.70 - 0.06 + 0.12, 0.76 - 0.14 + 0.05]  # eV
goal = [exp(-(b - min(barrier)) / 0.050) for b in barrier]""",
    "joint[0] / joint[1]", "상대 속도 k(A)/k(B)"),
3: ("""# 주소를 고정한 뒤 독립인 두 작업 레지스터가 모두 00이어야 한다.
# p는 진폭의 제곱이다. 부호 정보가 빠진다는 점을 기억한다.
goal = [p_i ** 2 for p_i in p]""",
    "3 / a", "수락까지의 평균 U 호출 수 (회)"),
4: ("""# 양의 해가 1 대 3이므로 목표 비중도 이 비다.
# 측정 빈도에 수락률을 곱한 뒤 두 행의 비를 맞춘다.
goal = [1, 3 * p[0] / p[1]]""",
    "joint[1] / a", "수락된 자료에서 둘째 자산의 비중"),
5: ("""# 한 요청의 난이도는 변하지 않는다. 모두 실패할 확률부터 구한다.
n = (10_000 - 8_000) // 50  # ms
goal = [1 - (1-r)**n for r in (0.10, 0.02)]""",
    "100 * a", "10초 안에 성공할 요청의 비율 (%)"),
6: ("""# 발전량 비중은 p에, 단가의 상대 크기는 z에 담는다.
goal = [rate / 35 for rate in (20, 35, 20, 35)]""",
    "120 * 35 * a + 200 + 20", "두 기동비를 더한 총비용 (달러)"),
7: ("""# 두 커널 유사도의 계수는 서로 부호가 다르다.
s, t = 0.8, 0.2
goal = [(1-s)/2, (1+t)/2]""",
    "0.40 * a", "정공 재배열 에너지 예측 (eV)"),
8: ("""# A만 멈춰도 B와 C가 8상자를 채운다. 반대의 경우에는 A만 남는다.
goal = [min(boxes, 8) / 8 for boxes in (8, 6)]""",
    "8 * (1-a)", "하루 평균 부족량 (상자)"),
9: ("""# a,b,c,d의 같은 채널 쌍에 대해서만 간섭 가중치를 더한다.
edges = [(0,1,3), (0,2,4), (1,2,5), (1,3,4), (2,3,3)]
def score(bits):
    return sum(w for i,j,w in edges if bits[i] == bits[j])
goal = [score(bits) / 19 for bits in ('0110', '0011')]""",
    "19 * a", "두 시험안의 평균 간섭 점수 (점)"),
10: ("""# 표시용 67.86을 넣으면 마지막 자릿수까지 검산할 수 없다.
# 두 독립 오차의 분산을 더해 표준오차를 얻는다. 단위는 meV다.
low = [100 - 18 - 2*sqrt(2*se**2) for se in (10, 5)]
goal = [1/(1 + exp(-d/30)) for d in low]""",
     "100 * joint[1] / p[1]", "4만 샷 계획의 선택도 하한 (%)"),
11: ("""# 양호 로트에 한정한다. 군집이면 세 결과가 함께 바뀐다.
r = 0.1
goal = [3*r**2*(1-r) + r**3, r]""",
     "100 * a", "양호 로트의 반려율 (%)"),
12: ("""# 해의 성분 비가 2 대 1이다. 차이 모드의 정규화까지 포함한다.
x, y = 2, 1
goal = [0, (x-y)**2 / (2*(x*x+y*y))]""",
     "180 * sqrt(2*a)", "주입 180 MW일 때의 선로 전력 크기 (MW)"),
13: ("""# 각 은행의 입금과 출금을 모두 반영한 후 음수 잔액을 검사한다.
def possible(bits):
    b = [2, 0, 1]
    for bit, (i,j,v) in zip(bits, [(0,1,6), (1,2,5), (2,0,5), (0,2,3)]):
        if bit == '1':
            b[i] -= v
            b[j] += v
    return int(min(b) >= 0)
goal = [possible(s) for s in ('0000', '0001', '1110', '1111')]""",
     "100 * sum(joint[1:]) / a", "가능한 묶음 중 실제 거래가 있는 비율 (%)"),
14: ("""# 간격의 오차는 두 피크의 오차 한계를 더한다. 끝점 접촉도 허용한다.
gaps = [hypot(a-b, 2*g) for a,b,g in [(390,406,6), (386,410,5)]]
goal = [int(abs(23-gap) <= 2 + 2*err) for err in (0.5, 0.2) for gap in gaps]""",
     "4 * a", "관측과 예측 구간이 겹친 비교 수 (건)"),
15: ("""# 경로의 운행비에서 두 고객의 가격을 뺀 값이 음수인지 비교한다.
costs = [8, 11, 12, 10]  # AC, BD, AD, BC
price = dict(A=6, B=5, C=4, D=5)
goal = [int(c-price[i]-price[j] < 0)
        for (i,j),c in zip(['AC','BD','AD','BC'], costs)]""",
     "4 * a", "감소비용이 음수인 후보 수 (개)"),
16: ("""# 앞 세 행은 적어도 한 광자를 잃었다. 원점의 위상은 0 rad이다.
phi = 0
goal = [0, 0, 0, (1 + 0.9*sin(2*phi))/2]""",
     "5000 * a", "입사 5천 쌍에서 + 검출 기댓값 (건)"),
17: ("""# 첫 네 시도가 모두 실패한 경우에만 다섯 번을 더 시도한다.
goal = [1, 1 - (1-0.25)**5]""",
     "100 * joint[1]", "추가 시도가 보탠 성공률 (%p)"),
18: ("""# A=0, B=1을 고정한다. 같은 마스크에 남은 쌍만 수정한다.
def minutes(c,d):
    return (2 if c == 0 else 4) + (3 if d == 0 else 6)
goal = [int(minutes(c,d) <= 7) for c in (0,1) for d in (0,1)]""",
     "100 * a", "고정한 조건에서 7분 이내인 비율 (%)"),
19: ("""# 한도가 커질 때 추가로 회수하는 금액만 골라 40억 원으로 나눈다.
def recovery(loss, limit):
    return min(max(loss - 40, 0), limit)
goal = [(recovery(l,100)-recovery(l,60))/40 for l in (20,60,120,180)]""",
     "40 * a - 2.2", "B의 연간 기대 절감액 (억 원)"),
20: ("""# 시간의 단위는 fs, 결합 에너지의 단위는 meV다.
# 정확히 0 또는 1인 이상적 끝점은 부동소수 오차만 제거한다.
t = pi * 658.2 / 80
goal = [round(sin(j*time/658.2)**2, 14) for j in (20,40) for time in (t,2*t)]""",
     "sum(joint[:2]) / sum(p[:2])", "후보 A의 두 시점 가중 선별 점수"),
21: ("""# 가능한 여섯 배차에서 같은 x,y가 나온 횟수를 p가 보존한다.
goal = [x*y for x in (0,1) for y in (0,1)]""",
     "2 * 2 * a", "게이트 평균 추가비 (만 원)"),
22: ("""# A 장벽에서 B 장벽을 빼므로 B의 보정 부호는 한 번 더 뒤집힌다.
terms = [-(-2), -6, -3, -(-11)]  # kJ/mol
goal = [(v+12)/24 for v in terms]""",
     "60 - 62 + 4 * (24*a-12)", "보정한 A와 B의 장벽 차이 (kJ/mol)"),
23: ("""# 네 칸 중 +250 Hz와 −250 Hz를 함께 표시한다.
goal = [int(k in (1, 3)) for k in range(4)]""",
     "12 * a", "B 펌프의 250 Hz 평균제곱 가속도 ((m/s²)²)"),
24: ("""# 발전량 x와 부족분 매입가 c는 같은 시나리오의 한 쌍이다.
def cash(b,x,c):
    return 60*b + 40*max(x-b,0) - c*max(b-x,0)
d = [cash(6,x,c)-cash(4,x,c) for x,c in [(2,180),(4,80),(6,80),(8,80)]]
goal = [(v+240)/280 for v in d]""",
     "280 * a - 240", "6 MWh와 4 MWh의 기대 정산액 차이 (천 원)"),
}
