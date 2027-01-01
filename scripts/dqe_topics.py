"""Bilingual editorial index. Methods refer to the original exercise.
Each row names the decision the lab can inform and the check still needed.
"""
from typing import NamedTuple

AREAS = {
    "materials": (("화학·소재", "Chemistry & materials"),
                  ("어떤 촉매, 박막, 전극을 다음 실험에 올릴까?",
                   "Which catalyst, film or electrode should go to the next experiment?")),
    "factory": (("제조·공정", "Manufacturing & process control"),
                ("세 번째 시편이 언제 필요할까? 어느 설비부터 정비할까?",
                 "When is a third specimen needed? Which machines need service first?")),
    "finance": (("금융·위험관리", "Finance & risk"),
                ("투자 비중, 결제 금액, 보험 한도를 어떻게 정할까?",
                 "How should we size a trade, settle payments or set an insurance limit?")),
    "networks": (("물류·에너지·통신", "Logistics, energy & telecom"),
                 ("차량, 발전기, 무선 채널을 어떻게 배정해야 서비스 기준을 지킬까?",
                  "How should we allocate vehicles, generators or channels to meet service targets?")),
}

# A method without an industry case remains available to every reader.
COMMON = ("공통 기초", "Shared technique")
APPLICATIONS = {
    "airport": ("공항 운영", "Airport operations"),
    "catalysis": ("촉매", "Catalysis"),
    "film": ("박막", "Thin films"),
    "oled": ("OLED", "OLED"),
    "battery": ("배터리", "Batteries"),
    "chips": ("반도체", "Semiconductors"),
    "metrology": ("정밀계측", "Metrology"),
    "inspection": ("품질검사", "Quality control"),
    "maintenance": ("설비 정비", "Maintenance"),
    "investment": ("자산운용", "Asset management"),
    "payments": ("지급결제", "Payments"),
    "insurance": ("재보험", "Reinsurance"),
    "sourcing": ("공급망", "Supply chains"),
    "routing": ("배차", "Dispatch"),
    "power": ("전력", "Power systems"),
    "wireless": ("무선 통신", "Wireless networks"),
    "qml": ("양자 머신러닝", "Quantum ML"),
    "pharma": ("제약 연구로 확장", "Transfer to pharma research"),
}
METHODS = {
    "vqe": ("VQE", "VQE"), "qpe": ("QPE", "QPE"),
    "kernel": ("양자 커널", "Quantum kernels"),
    "dynamics": ("시간발전", "Time evolution"),
    "qubo": ("QUBO", "QUBO"), "maxcut": ("MaxCut", "MaxCut"),
    "anneal": ("양자 어닐링", "Quantum annealing"),
    "qaoa": ("QAOA", "QAOA"), "grover": ("그로버 탐색", "Grover search"),
    "hhl": ("HHL", "HHL"), "qae": ("진폭 추정 QAE", "Amplitude estimation (QAE)"),
    "inverse": ("역 QFT", "Inverse QFT"),
    "optics": ("두 광자 간섭", "Two-photon interference"),
    "ntca": ("비선형 진폭 변환 NTCA", "NTCA · Nonlinear transformation of complex amplitudes"),
}
DECISIONS = {
    "screen": ("후보 선별", "Screen candidates"),
    "feasible": ("제약 충족", "Check feasibility"),
    "error": ("오차 판정", "Assess uncertainty"),
    "risk": ("비용·위험 비교", "Compare cost and risk"),
    "readout": ("측정값 해석", "Interpret measurements"),
    "deadline": ("시간·자원 산정", "Budget time and resources"),
}


class Topic(NamedTuple):
    area: str
    applications: str
    methods: str
    decisions: str
    scope: tuple[str, str]


TOPICS = {
    "2026-11-14-daily-quantum-exercise": Topic(
        "networks", "routing", "qubo anneal", "feasible deadline",
        ("주문마다 한 번씩 방문하는지 세어 본다. 실제 배차 시험에서는 주문 변경부터 검증된 일정이 나올 때까지 시간을 잰다.",
         "Count visits to each order. In a dispatch trial, measure the time from an order change to a verified plan.")),
    "2026-11-16-daily-quantum-exercise": Topic(
        "materials", "catalysis", "vqe", "screen error",
        ("반응 장벽의 오차가 속도비를 얼마나 바꾸는지 계산한다. 후보를 고르기 전에 별도 계산으로 장벽 차이를 확인한다.",
         "Translate barrier uncertainty into a range of rate ratios. Check the barrier difference independently before choosing a catalyst.")),
    "2026-11-17-daily-quantum-exercise-ntca": Topic(
        "common", "qml", "ntca", "readout deadline",
        ("PennyLane·Qiskit·Classiq에서 두 경로의 수락 한 건당 평균 상태 준비 횟수를 비교한다. 출력의 상대위상은 따로 검사해야 한다.",
         "Compare expected state preparations per accepted result for two routes in PennyLane, Qiskit and Classiq. Test relative phases separately.")),
    "2026-11-18-daily-quantum-exercise": Topic(
        "finance", "investment", "hhl", "readout risk",
        ("측정 빈도로 주문할 때와 목표 비중으로 주문할 때의 분산을 비교한다. 공매도가 가능하면 각 성분의 부호까지 복원해야 한다.",
         "Compare portfolio variance under measured frequencies and target weights. Short selling also requires recovering the sign of each component.")),
    "2026-11-20-daily-quantum-exercise": Topic(
        "factory", "maintenance", "qubo anneal", "deadline feasible",
        ("표본 한 건의 성공률로 정비 요청 한 건이 마감 안에 처리될 확률을 계산한다. 표본이 서로 영향을 주면 요청별 기록으로 다시 추정한다.",
         "Estimate the chance of meeting a maintenance deadline from single draws. If draws are correlated, re-estimate success from complete requests.")),
    "2026-11-22-daily-quantum-exercise": Topic(
        "networks", "power", "qaoa", "feasible risk",
        ("발전기별 최소 출력과 기동비를 함께 비교한다. 기동 조합을 정한 뒤에도 시간대별 수요를 맞출 수 있는지 확인한다.",
         "Compare minimum output and startup costs. Once generators are selected, check that dispatch can meet demand in every period.")),
    "2026-11-24-daily-quantum-exercise": Topic(
        "materials", "oled qml pharma", "kernel", "screen error",
        ("OLED 분자의 재배열 에너지를 예측한다. 새 분자군을 선별할 때는 훈련에 쓰지 않은 구조에서 오차를 다시 잰다.",
         "Predict reorganization energy for OLED molecules. Before screening a new family, measure error on structures held out of training.")),
    "2026-11-26-daily-quantum-exercise": Topic(
        "networks", "sourcing", "qubo anneal qaoa", "risk feasible",
        ("평균 수요 충족률과 전량 납품 확률을 각각 구한다. 공급사가 물류 거점을 공유하면 함께 멈추는 날을 반영한다.",
         "Calculate the expected fill rate and the chance of a full delivery separately. Include joint outages when suppliers share a hub.")),
    "2026-11-28-daily-quantum-exercise": Topic(
        "networks", "wireless", "maxcut qubo qaoa", "screen readout",
        ("가중 간섭 점수로 채널 후보를 비교한다. 실제 부하를 재현한 뒤 처리량이 낮은 단말의 성능을 확인한다.",
         "Compare channel plans by weighted interference. Replay the load and check throughput for users at the low end of the distribution.")),
    "2026-11-30-daily-quantum-exercise": Topic(
        "materials", "catalysis pharma", "vqe", "screen error",
        ("두 경로의 장벽 오차가 생성물 선택도에 미치는 영향을 따진다. 실험에서는 같은 온도와 낮은 전환율에서 생성물 비율을 비교한다.",
         "Trace uncertainty in two barriers to product selectivity. Compare product fractions experimentally at the same temperature and low conversion.")),
    "2026-12-02-daily-quantum-exercise": Topic(
        "factory", "film inspection", "qae", "risk deadline",
        ("반복형 진폭 추정(IQAE)의 오차를 반영해 조기 종료 시 오판율이 기준에 드는지 본다. 결함이 한곳에 몰리면 채취 위치별로 출하 위험을 다시 계산한다.",
         "Check whether early stopping meets error limits after accounting for uncertainty in iterative amplitude estimation (IQAE). If defects cluster, revisit shipment risk using sampling locations.")),
    "2026-12-04-daily-quantum-exercise": Topic(
        "networks", "power", "hhl", "readout feasible",
        ("입력 크기를 반영해 선로 전력을 복원한다. 전력 크기의 오차 구간 전체를 50 MW 한도와 비교한다.",
         "Restore the input scale to recover line power from a normalized solution. Compare the entire uncertainty interval for the flow magnitude with the 50 MW limit before issuing an alert.")),
    "2026-12-06-daily-quantum-exercise": Topic(
        "finance", "payments", "qubo qaoa", "feasible risk",
        ("동시에 처리할 지급 지시의 총액을 비교한다. 지시를 묶을 때는 결제 직후 각 은행의 잔액을 따로 확인한다.",
         "Compare the value of payments settled together. Check each bank’s balance immediately after settling the batch.")),
    "2026-12-08-daily-quantum-exercise": Topic(
        "materials", "film metrology", "qpe", "screen error",
        ("라만 피크 간격의 예측 구간과 관측 구간을 겹쳐 본다. 다음 증착 조건을 고르려면 남는 구조가 하나인지 확인한다.",
         "Compare predicted and observed intervals for Raman peak spacing. Check whether a single structure survives before choosing deposition conditions.")),
    "2026-12-10-daily-quantum-exercise": Topic(
        "networks", "routing", "grover", "screen feasible",
        ("감소비용으로 추가할 경로를 찾는다. 두 차량이 모든 주문을 나누어 맡을 때의 총비용으로 절감액을 확인한다.",
         "Use reduced cost to identify a route worth adding. Check savings against the total cost of two vehicles covering all orders.")),
    "2026-12-12-daily-quantum-exercise": Topic(
        "factory", "metrology film inspection", "optics", "error deadline",
        ("변위 오차에 광자 손실이 미치는 영향을 계산한다. 장비를 고를 때는 같은 변위를 반복해서 재고 준비 시간도 포함한다.",
         "Estimate how photon loss affects displacement precision. Before switching instruments, repeat a fixed displacement and include setup time.")),
    "2026-12-14-daily-quantum-exercise": Topic(
        "materials", "battery", "qpe", "screen error",
        ("전극의 두 구간 전압과 중간 조성의 안정성을 함께 본다. 시편 합성 판단은 세 조성만 고려한 0 K 평형 가정에 한정된다.",
         "Examine two voltage steps and the stability of the intermediate composition. The synthesis decision assumes just three competing compositions at 0 K.")),
    "2026-12-16-daily-quantum-exercise": Topic(
        "factory", "chips", "maxcut qubo anneal", "risk feasible",
        ("노광 마스크의 충돌마다 수정 시간을 다르게 매긴다. 배정을 고른 뒤 수정된 간격이 설계 규칙에 맞는지 검사한다.",
         "Weight each mask conflict by repair time. After selecting an assignment, verify the corrected spacings against design rules.")),
    "2026-12-18-daily-quantum-exercise": Topic(
        "finance", "insurance", "qae", "risk error",
        ("손실 규모별 추가 회수액의 기댓값을 보험료 인상분과 비교한다. 큰 손실이 발생할 확률은 실제 손실 기록으로 검증한다.",
         "Compare the expected extra recovery across loss scenarios with the premium increase. Check the assumed probability of large losses against claims history.")),
    "2026-12-20-daily-quantum-exercise": Topic(
        "materials", "oled film", "dynamics", "readout screen",
        ("관측 시각을 바꿔 여기자 이동을 비교한다. 소자 효율을 판단하려면 소멸 과정과 빛이 밖으로 나오는 비율도 필요하다.",
         "Compare exciton transfer at different observation times. Device efficiency also depends on exciton decay and how much light escapes.")),
    "2026-12-22-daily-quantum-exercise": Topic(
        "networks", "routing", "qubo anneal", "risk feasible",
        ("두 차량이 동시에 게이트를 쓰는 경우의 인건비를 더한다. 다른 물류센터에 적용할 때는 동시 사용 자체가 허용되는지 먼저 확인한다.",
         "Add staffing costs for shared gate time. Before transferring the model to another depot, check whether simultaneous access is allowed.")),
    "2026-12-24-daily-quantum-exercise": Topic(
        "materials", "catalysis pharma", "vqe", "screen error",
        ("반응물과 전이상태 보정을 함께 적용해 촉매 순위를 비교한다. 같은 조건에서 초기 전환빈도를 재서 추천을 검증한다.",
         "Rank catalysts after correcting both reactant and transition-state energies. Test the recommendation with initial turnover frequencies under matched conditions.")),
    "2026-12-26-daily-quantum-exercise": Topic(
        "factory", "maintenance", "inverse", "readout error",
        ("주파수 비중과 원래 진동의 크기를 결합해 점검 대상을 고른다. 경보 뒤에 실제로 베어링 결함이 있었는지 기록한다.",
         "Combine spectral weight with the original vibration scale to select pumps for inspection. Record whether inspection confirms bearing damage.")),
    "2026-12-28-daily-quantum-exercise": Topic(
        "networks", "power", "qae", "risk deadline",
        ("풍력 발전량과 부족분 매입가를 짝지어 입찰별 정산액을 비교한다. 입찰 시한에는 상태 준비와 반복 측정 시간도 포함한다.",
         "Pair wind output with shortfall prices to compare bid settlements. Include state preparation and repeated measurements in the bidding deadline.")),
    "2026-12-30-daily-quantum-exercise": Topic(
        "networks", "airport", "qubo anneal", "feasible deadline",
        ("준비시간을 포함해 탑승교를 배정한다. 검증까지 걸린 시간과 실제로 취소한 버스 운행을 확인한다.",
         "Include turnaround time in bridge assignments. Check the time to verify the schedule and which bus trips it actually avoids.")),
    "2027-01-01-daily-quantum-exercise": Topic(
        "factory", "chips inspection", "kernel", "risk deadline error",
        ("웨이퍼를 재검할 때 비용과 놓친 결함을 함께 센다. 커널 측정 횟수를 줄이면 어느 웨이퍼의 점수가 문턱을 넘을지 확인한다.",
         "Count both reinspection costs and missed defects. Check which wafer scores cross the threshold when the kernel uses fewer shots.")),
}


# Short questions for the two lecture shelves. Keep the full archive/guide titles.
CARD_TITLES = {
    "2026-11-14-daily-quantum-exercise": ("73 km로 네 주문을 다 보낼 수 있을까?", "Can 73 km cover all four orders?"),
    "2026-11-16-daily-quantum-exercise": ("촉매 B는 정말 6배 빠를까?", "Is catalyst B really six times as fast?"),
    "2026-11-17-daily-quantum-exercise-ntca": ("진폭을 세제곱하려면 몇 번 호출할까?", "How many calls to cube the amplitudes?"),
    "2026-11-18-daily-quantum-exercise": ("관측 확률 90%, 투자 비중도 90%?", "90% probability, 90% portfolio weight?"),
    "2026-11-20-daily-quantum-exercise": ("10초 안에 정비 일정을 찾을 확률은?", "Can 95% of schedules be ready in 10 s?"),
    "2026-11-22-daily-quantum-exercise": ("10 MWh 더 생산하면 비용이 줄까?", "Can 10 more MWh cost less in total?"),
    "2026-11-24-daily-quantum-exercise": ("두 커널의 재배열 에너지 예측 차이", "Why do kernels predict different reorganization energies?"),
    "2026-11-26-daily-quantum-exercise": ("물량 97.5% 충족, 전량 받은 날은?", "97.5% fill rate. How often is demand met in full?"),
    "2026-11-28-daily-quantum-exercise": ("간섭을 한 쌍에 몰면 더 빨라질까?", "Can concentrating interference improve throughput?"),
    "2026-11-30-daily-quantum-exercise": ("10분 안에 선택도 90%를 확인할 수 있을까?", "Can we verify 90% selectivity in 10 min?"),
    "2026-12-02-daily-quantum-exercise": ("시편 두 개로 출하를 결정해도 될까?", "Can two film tests clear a shipment?"),
    "2026-12-04-daily-quantum-exercise": ("같은 측정 확률, 30 MW일까 60 MW일까?", "Same probability, 30 MW or 60 MW?"),
    "2026-12-06-daily-quantum-exercise": ("3억 원으로 16억 원을 결제할 수 있을까?", "Can ₩300 million settle ₩1.6 billion?"),
    "2026-12-08-daily-quantum-exercise": ("라만 피크로 두 구조를 모두 배제할까?", "Can Raman peaks rule out both structures?"),
    "2026-12-10-daily-quantum-exercise": ("감소비용 −2만 원, 실제 절감액은?", "Reduced cost of −₩20,000. How much is saved?"),
    "2026-12-12-daily-quantum-exercise": ("광자를 아끼면 검사도 빨라질까?", "Do fewer photons mean faster tests?"),
    "2026-12-14-daily-quantum-exercise": ("평균 1 V인 두 전압의 간격은?", "How far apart are the plateaus if they average 1 V?"),
    "2026-12-16-daily-quantum-exercise": ("마스크 두 곳을 고치면 더 빠를까?", "Are two mask fixes faster than one?"),
    "2026-12-18-daily-quantum-exercise": ("재보험료를 더 낼 만한 손실 확률은?", "When does extra reinsurance pay off?"),
    "2026-12-20-daily-quantum-exercise": ("여기자는 아직 받개에 있을까?", "Is the exciton still on the acceptor?"),
    "2026-12-22-daily-quantum-exercise": ("게이트 공유 2분, 배차가 바뀔까?", "Can 2 min of gate sharing change dispatch?"),
    "2026-12-24-daily-quantum-exercise": ("반응물 보정으로 촉매 순위가 바뀔까?", "Can reactant corrections flip catalyst rankings?"),
    "2026-12-26-daily-quantum-exercise": ("한 펌프에서만 250 Hz 경보가 울린 이유", "Why does only one pump trigger a 250 Hz alarm?"),
    "2026-12-28-daily-quantum-exercise": ("풍력 입찰을 맞히면 정산액도 맞을까?", "Right wind bid, right settlement?"),
    "2026-12-30-daily-quantum-exercise": ("준비 5분이 탑승교 배정을 바꿀까?", "Can five minutes change a bridge assignment?"),
    "2027-01-01-daily-quantum-exercise": ("10초 안에 어느 웨이퍼를 다시 검사할까?", "Which wafers can we flag in ten seconds?"),
}
