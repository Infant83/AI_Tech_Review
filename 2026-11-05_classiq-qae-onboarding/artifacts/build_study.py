# -*- coding: utf-8 -*-
"""Build a compact PDF series index and its explicit public unit registry."""
import hashlib
import html
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://infant83.io/AI_Tech_Review/'
TITLE = 'Classiq QAE 온보딩 시리즈'
EN_TITLE = 'Classiq QAE Onboarding Series'
SUMMARY = '양자 상태·측정·회로에서 출발해 분자 에너지·최적화·금융 예제로 이어지는 독립 과정입니다. 회차별 유도와 문제를 풀고 필기하며 고객 요구를 계산 문제로 옮기는 법과 결과 검증을 익힙니다.'
EN_SUMMARY = 'An independent course in quantum states, measurement, circuits, molecular energy, optimization and finance. Use the derivations, exercises and PDF notes to model customer questions and verify the results.'
INDEX_UPDATED = '2027-01-02'
PLANNED_NEXT = dict(
    id='L050', status='planned-not-published',
    topic='페르미–허바드 모형', topic_en='Fermi–Hubbard model')
DETAILS = {
    'L001': dict(
        short='문제 명세와 첫 검산', en='Problem specifications and first checks',
        summary='고객이 원하는 결과를 입력·출력·허용오차로 명세하고, 두 준위 모형의 고유값과 변분 상태의 에너지 기댓값을 비교합니다.',
        summary_en='Specify the desired result through inputs, outputs and tolerances, then compare the eigenvalues of a two-level model with the energy expectation of a variational state.',
        topics=['문제 명세', '고전 기준선', 'Hamiltonian', 'VQE', '제약·벌점', '금융·전자구조'],
        exercise_count=6, exercise_page=20, answer_page=21, glossary_page=22, reference_page=23,
        intro='고객이 원하는 물성이나 비용을 먼저 입력·출력·허용오차로 적는다. 두 준위 Hamiltonian의 정확 고유값과 변분 상태의 기댓값을 비교한 뒤, 같은 비교 조건을 최적화·금융·AMS/ADF·OLED 사례에 적용한다.'),
    'L002': dict(
        short='복소 벡터·기저·텐서곱', en='Complex vectors, bases and tensor products',
        summary='복소 내적과 기저 변환을 익히고, 텐서곱으로 두 큐비트 상태를 구성합니다. 기저를 바꾼 좌표와 실제 상태의 변화를 구별합니다.',
        summary_en='Learn complex inner products and changes of basis, then construct two-qubit states with tensor products. Distinguish a change of coordinates from a change of state.',
        topics=['복소 내적', '정규화', '상대 위상', '기저 변환', '텐서곱', 'AO 중첩 행렬'],
        exercise_count=8, exercise_page=16, answer_page=16, glossary_page=18, reference_page=19,
        intro='복소 내적의 켤레와 정규화에서 출발해 같은 상태의 좌표를 바꾸는 일과 상태 자체를 바꾸는 일을 구별한다. 두 큐비트의 계 순서와 텐서곱을 계산하고, 비직교 AO 기저의 겹침 행렬을 선택 읽기로 연결한다.'),
    'L003': dict(
        short='관측량·Pauli·유니터리', en='Observables, Pauli operators and unitaries',
        summary='에너지 행렬을 관측량으로 읽고 유니터리 시간발전으로 옮기는 과정을 다룹니다. Euler·Trotter 근사의 오차를 작은 행렬로 확인합니다.',
        summary_en='Study an energy matrix as an observable and use it to construct unitary time evolution. Examine Euler and Trotter approximation errors with small matrices.',
        topics=['선형 연산자', 'Hermitian', '고유값', 'Pauli 전개', '시간발전', 'Euler·Trotter'],
        exercise_count=8, exercise_page=15, answer_page=15, glossary_page=17, reference_page=18,
        intro='같은 에너지 행렬을 관측량으로 읽을 때와 게이트로 구현할 때 필요한 검사를 나눈다. 고유공간의 측정 확률, Pauli 전개, 정확한 시간발전과 세 회전 분해를 유도한 뒤 Euler 근사와 Trotter 곱공식의 오차를 비교한다.'),
    'L004': dict(
        short='밀도행렬·측정·얽힘', en='Density matrices, measurement and entanglement',
        summary='한 기저의 확률표가 같아도 양자상태는 다를 수 있습니다. 밀도행렬과 부분추적을 익히고, Bell 상태와 고전 혼합을 상관·얽힘 증인으로 구별합니다.',
        summary_en='Quantum states can differ even when one measurement basis gives the same probabilities. Learn density matrices and partial traces, then distinguish a Bell state from a classical mixture through correlations and an entanglement witness.',
        topics=['밀도행렬', '측정', '순도', '부분추적', 'Bell 상태', '얽힘 증인'],
        exercise_count=8, exercise_page=13, answer_page=14, glossary_page=15, reference_page=16,
        intro='한 기저의 확률표만으로 상태 전체를 정할 수 있는지 묻는다. 중첩과 고전 혼합을 밀도행렬로 표현하고 부분추적·Pauli 상관·얽힘 증인으로 Bell 상태와 분리 혼합을 비교한다.'),
    'L005': dict(
        short='확률·추정·샷·신뢰구간', en='Shot budgets, estimation and confidence intervals',
        summary='허용오차와 신뢰수준을 정해 필요한 샷 수를 계산합니다. 신뢰구간의 경계 사례를 살피고, 에너지 측정과 얽힘 검출에 표본 예산을 적용합니다.',
        summary_en='Calculate shot budgets from a chosen error tolerance and confidence level. Examine confidence intervals at the boundaries, then apply sampling budgets to energy estimation and entanglement detection.',
        topics=['Bernoulli·이항분포', '표준오차·편향', 'Hoeffding', 'Clopper–Pearson', '샷 배분', '얽힘 검출'],
        exercise_count=8, exercise_page=13, answer_page=13, glossary_page=15, reference_page=16,
        intro='반복 측정의 통계 오차와 샷을 늘려도 남는 편향을 구별한다. 고정 샷 신뢰구간의 포함률과 경계 실패를 확인하고, 에너지 측정의 샷 배분과 얽힘 검출의 신뢰 상한을 유도한다.'),
    'L006': dict(
        short='변분 원리·최적화·선택 편향', en='Variational bounds, optimization and selection bias',
        summary='같은 Hamiltonian의 정확한 에너지 기댓값이 바닥에너지보다 낮아질 수 없는 이유를 증명합니다. 수치 최적화와 유한 샷 추정을 비교하고, 가장 낮은 추정값을 고를 때 생기는 편향과 새 표본 검증을 살핍니다.',
        summary_en='Prove why the exact energy expectation of a fixed Hamiltonian cannot fall below its ground energy. Compare numerical optimization with finite-shot estimation, then examine bias from selecting the lowest estimate and validation with fresh samples.',
        topics=['Rayleigh 몫', '변분 원리', '수치 최적화', '선택 편향', '검증 표본', '비직교 기저·DFT'],
        exercise_count=8, exercise_page=12, answer_page=13, glossary_page=14, reference_page=15,
        intro='같은 Hamiltonian의 변분 상한을 고유값 전개로 증명하고 상태족 제한과 최적화 오차를 나눈다. 두 준위 모형에서 정확해·경사하강법·유한 샷 추정을 비교한 뒤, 최소 추정값 선택의 하향 편향과 새 표본 검증을 다룬다.'),
    'L007': dict(
        short='오라클·Grover·입출력 비용', en='Oracle queries, input/output and total cost',
        summary='오라클 질의 수의 개선과 실제 계산 시간의 차이를 살핍니다. Grover 회전과 역계산을 익히고, 입력 준비·반복 측정·고전 처리를 포함한 가상 비용 모형을 같은 조건에서 비교합니다.',
        summary_en='Distinguish fewer oracle queries from a shorter end-to-end computation. Learn Grover rotations and uncomputation, then compare a hypothetical cost model that includes input preparation, repeated measurements and classical processing under matched assumptions.',
        topics=['계산 복잡도', '오라클·역계산', 'Grover 회전', '상태 준비', '입출력·샷 예산', '전체 비용·상각'],
        exercise_count=8, exercise_page=12, answer_page=13, glossary_page=14, reference_page=15,
        intro='후보 수와 입력 길이, 오라클 질의·게이트·깊이·전체 시간을 구별한다. Grover 회전과 역계산을 유도하고 상태 준비·출력 통계·샷 예산을 전체 비용에 연결한다. 같은 입력·정확도·성공기준의 가상 비용 비교이며 실측 속도나 실용 도입 임계값을 뜻하지 않는다.'),
    'L008': dict(
        short='SDK·Studio·Qmod와 출력 검증', en='Synthesis, execution and validation of Classiq quantum programs',
        summary='한 Bell 예제와 설명용 SDK 코드로 선언·모델 생성·회로 합성·실행의 역할을 구별합니다. 계산 기저에서 같은 분포를 보이는 Bell 상태와 혼합상태를 비교하고, 여러 기저의 관측량과 샷 예산으로 출력을 검증하는 방법을 살핍니다.',
        summary_en='Use a Bell-state example and illustrative SDK code to distinguish declaration, model creation, synthesis and execution. Compare a Bell state with a mixture that has the same computational-basis distribution, then examine how measurements in multiple bases and shot budgets support output checks.',
        topics=['Python SDK·Studio·Qmod', '모델·합성·실행', 'Bell 상태·혼합상태', 'Pauli 관측량', 'fidelity·샷 예산', '판본·실행 기록'],
        exercise_count=8, exercise_page=13, answer_page=14, glossary_page=15, reference_page=16,
        intro='Python SDK·Studio·Qmod의 역할과 선언·모델 생성·회로 합성·실행의 차이를 Bell 예제로 설명한다. 계산 기저에서 같은 분포를 갖는 혼합상태와 비교하고, 세 기저의 fidelity 추정·샷 예산·판본과 실행 기록을 다룬다. SDK 코드는 설명용 미실행 예제다.'),
    'L009': dict(
        short='양자 자료형·할당·정밀도', en='Quantum data types, allocation and precision',
        summary='같은 비트열을 부호와 이진 소수점 위치에 따라 다르게 읽는 법을 익힙니다. 양자 자료형·할당·bind를 살피고, 고전 입력에 정한 반올림 규칙의 오차를 출력과 Hamiltonian 계수의 오차 예산에 연결합니다.',
        summary_en='Learn how sign and the binary-point position change the value represented by the same bit string. Study quantum data types, allocation and bind, then connect errors from a chosen rounding rule for classical inputs to error budgets for outputs and Hamiltonian coefficients.',
        topics=['QBit·QNum·QArray·Output', '2의 보수·고정소수점', '반올림·overflow', '할당·bind', '배열 공간', '출력·계수 오차 예산'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=18,
        intro='양자 자료형과 할당·bind의 생명주기를 익히고, 같은 비트열의 부호·이진 분수 해석을 비교한다. 표현범위·반올림·overflow를 유도하고, 고전 입력에 정한 반올림 규칙을 출력과 Hamiltonian 계수의 오차 예산에 적용한다. 두 SDK 예제는 설명용 미실행 코드다.'),
    'L010': dict(
        short='가역 산술·비교·정밀도', en='Reversible arithmetic, comparison and precision',
        summary='답을 별도 출력이나 상대위상에 남긴 뒤 중간 계산을 되돌리는 방법을 익힙니다. 자리올림 가산기와 비교기를 구성하고, 반올림 오차가 판정을 바꾸는 조건과 작업공간 정리에 드는 비용을 살핍니다.',
        summary_en='Learn how to preserve an answer in a separate output or a relative phase while reversing intermediate computations. Build carry-based adders and comparators, then examine when rounding changes a decision and what it costs to clean up workspace.',
        topics=['가역 함수·산술', '자리올림 가산기', '계산·사용·역계산', '중간 기록·간섭', '부호 비교·위상 표시', '정밀도·자원 비용'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        intro='가역 함수 확장과 자리올림 가산기를 구성하고, 답을 출력이나 상대위상에 남긴 뒤 중간 작업공간을 정리하는 과정을 유도한다. 부호가 있는 비교와 반올림 오차의 엄격한 판정 여유를 연결하고 논리 자원과 전체 계산 비용을 구별한다. SDK 예제는 설명용 미실행 코드다.'),
    'L011': dict(
        short='제어·역연산·계산과 역계산', en='Coherent control, phase and uncomputation',
        summary='단독 연산의 전체위상이 제어 뒤에는 상대위상으로 나타나는 이유를 익힙니다. Hadamard 검사와 제어·역계산의 순서를 계산하고, 작업공간 정리 조건과 반복 위상 오차를 살핍니다.',
        summary_en='Learn why the global phase of a standalone operation can become a relative phase under coherent control. Use Hadamard tests and controlled uncomputation to examine gate order, clean-workspace conditions and accumulated phase errors.',
        topics=['중첩 제어·역연산', '전체위상·상대위상', 'Hadamard 검사', '제어·계산·역계산', '작업공간 정리·AND·XOR', '반복 위상 오차·에너지 상수'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        intro='중첩 제어와 역연산의 순서, 전체위상이 조건부 상대위상으로 바뀌는 이유를 유도한다. Hadamard 검사의 실수·허수부, 제어를 배치하는 위치와 작업공간 정리의 별도 조건을 계산하고, 중첩 AND·순차 위상 XOR·반복 오차·에너지 상수 기준을 연결한다. SDK 예제는 설명용 미실행 코드다.'),
    'L012': dict(
        short='상태·분포 준비', en='State preparation, amplitudes and error budgets',
        summary='확률의 제곱근을 진폭으로 바꾸고 조건부 회전으로 상태를 준비하는 법을 익힙니다. 같은 확률표로는 알 수 없는 위상과 혼합 여부를 살피고, 준비 오차가 기대값에 미치는 영향과 고전 기준선을 포함한 전체 비용을 비교합니다.',
        summary_en='Learn to prepare a state from square-root probability amplitudes and conditional rotations. Examine phase and mixed-state information that one probability table leaves undetermined, then relate preparation errors to expectation values and compare total costs with a classical baseline.',
        topics=['확률·진폭·정규화', '조건부 회전·상태 준비', '위상·혼합상태', '거리·기대값 오차', 'Classiq 정밀도 계약', 'payoff·두 상태 모형·전체 비용'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        intro='확률과 진폭을 구별하고 조건부 회전으로 상태를 준비하는 과정을 유도한다. 같은 확률표에 남는 위상·혼합 상태의 차이와 준비 오차의 기대값 전달을 살피고, 금융 payoff·두 상태 물리 모형·고전 기준선과 전체 비용을 연결한다. Classiq 입력·정밀도 계약과 SDK 예제는 문서 기반이며 SDK 코드는 미실행이다.'),
    'L013': dict(
        short='양자 함수와 응용 라이브러리 조합', en='Composing quantum functions and adapting library examples',
        summary='준비·표식·역연산을 조합한 작은 회로에서 반환 확률과 기대값이 왜 다른지 익힙니다. 화학·임베딩과 선형계 응용 예제를 읽으며, 입력·출력의 의미와 원래 제약을 보존하고 고전 전처리부터 결과 복원까지 비용을 따져 봅니다.',
        summary_en='Compose preparation, marking and inverse operations in a small circuit, and learn why a return probability differs from an expectation value. Read chemistry, embedding and linear-system application examples to check input and output meanings, preserve the original constraints, and account for costs from classical preprocessing to result reconstruction.',
        topics=['양자 함수·입출력 계약', '준비·표식·역연산', '반환 확률·기대값', 'Library·노트북·backend', '화학·임베딩·선형계 응용', '판본·재현·전체 비용'],
        exercise_count=8, exercise_page=12, answer_page=12, glossary_page=14, reference_page=15,
        intro='준비·표식·역연산을 조합한 회로에서 반환 확률과 간섭 관측량을 유도한다. 화학·임베딩·선형계 응용 예제의 입력·출력과 고전·양자 역할을 읽고, 판본·제약·결과 복원과 전체 비용을 대조한다. 공식 HTML과 고정 노트북의 저장 판본 차이와 금융 우변 좌표의 검증 과제를 보존했으며, SDK·응용 예제는 미실행이다.'),
    'L014': dict(
        short='합성·제약·회로 자원', en='Circuit synthesis, constraints and resource costs',
        summary='작업공간을 늘리거나 게이트 표현을 바꿔 같은 위상 함수의 폭·깊이·게이트 수가 어떻게 달라지는지 익힙니다. 합성의 제약과 목적을 구별하고, 기본 게이트·연결성·반복 측정을 고려해 논리 자원과 전체 실행 비용의 관계를 살핍니다.',
        summary_en='See how workspace and gate choices change the width, depth and gate count of circuits for the same phase function. Distinguish synthesis constraints from objectives, and relate logical resources to total execution cost while accounting for the gate basis, connectivity and repeated measurements.',
        topics=['작업공간·위상 함수', '폭·깊이·게이트 수', '게이트 분해·연결성', '제약·목적함수', '변환 전후 지표', '측정 반복·전체 비용'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        intro='같은 위상 함수를 구현하는 회로의 작업공간·폭·깊이와 게이트 분해를 비교한다. 합성의 제약·목적함수·연결성을 구분하고 논리 자원, 변환 전후 지표와 반복 측정을 포함한 전체 실행 비용을 연결한다. Classiq 1.36.0 예제는 문서·선택 SDK 선언과 AST를 확인한 미실행 코드다.'),
    'L015': dict(
        short='실행·backend·재현성과 오류 진단', en='Execution, noise and reproducible result checks',
        summary='같은 회로의 결과가 달라지는 이유를 이상 상태·잡음·유한 샷으로 나누어 살핍니다. 두 큐비트 모형에서 측정 기저와 비트 대응을 확인하고, 신뢰구간·실행 기록·작은 재현 예제로 오류 원인을 좁히는 방법을 익힙니다.',
        summary_en='Explore why results from the same circuit differ through ideal states, noise and finite-shot sampling. Use a two-qubit model to check measurement bases and bit mappings, then learn to narrow down errors with confidence intervals, execution records and small reproducible examples.',
        topics=['상태·밀도행렬·관측량', '위상 잡음·판독 오류', '유한 샷·Wilson 구간', '비트 대응·결과 해석', 'Classiq 세션·job·결과', '최소 재현 예제·전체 비용'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        source_version='1.1',
        intro='이상 상태·위상 잡음·판독 오류·유한 샷을 작은 두 큐비트 모형으로 비교한다. Wilson 구간과 편향, 측정 기저·비트 대응, 실행 요청·job·결과와 최소 재현 기록을 연결한다. Classiq 1.36.0 예제는 문서·선택 배포 선언과 AST만 확인한 미실행 코드이며 합성 표본을 장치 측정값과 구별한다.'),
    'L016': dict(
        short='Oracle과 진폭 증폭', en='Oracles, amplitude amplification and iteration costs',
        summary='좋은 후보의 위상을 바꾸는 오라클과 두 반사가 성공확률을 높이는 원리를 익힙니다. 반복 수에 따른 과회전과 제어 연산의 부호를 확인하고, 한 번의 성공확률과 재시작·전체 비용을 함께 따져 봅니다.',
        summary_en='Learn how an oracle marks good candidates by phase and how two reflections amplify their probability. Examine overshoot and signs in controlled operations, then compare per-attempt success with restart and end-to-end costs.',
        topics=['비트·위상 오라클', '위상 되먹임·작업공간', '두 반사·진폭 증폭', '반복 수·과회전', '제어 연산·전체 부호', '질의·재시작·전체 비용'],
        exercise_count=8, exercise_page=11, answer_page=11, glossary_page=13, reference_page=14,
        intro='비트·위상 오라클과 작업공간 복원을 구별하고 두 반사의 곱에서 진폭 증폭을 유도한다. 알려진 초기 확률에서 반복 수·과회전·제어된 부호를 계산하고, 재시작과 상태 준비를 포함한 전체 비용을 비교한다. Classiq 1.36.0 예제는 공식 문서·선택 배포 선언과 AST를 대조한 미실행 코드다.'),
    'L017': dict(
        short='진폭 추정·신뢰구간·비용',
        en='Amplitude estimation, confidence intervals and total cost',
        summary='증폭된 관측 확률이 같아도 원래 사건의 확률은 다를 수 있습니다. 기존 신뢰구간으로 역함수의 가지를 정하는 법을 익히고, 목표 오차·실패확률과 회로 깊이·샷·전체 비용의 관계를 살핍니다.',
        summary_en='Different event probabilities can produce the same amplified measurement probability. Learn how an existing confidence interval resolves the inverse branch, and relate target error and failure probability to circuit depth, shots and total cost.',
        topics=['확률·진폭·오차 목표', '증폭 관측·가지 모호성', '신뢰구간·실패 예산', '고정 일정·적응형 IQAE', '질의·샷·깊이·전체 비용', 'SDK 실행 계약·응용 오차'],
        exercise_count=8, exercise_page=13, answer_page=13, glossary_page=15, reference_page=16,
        intro='증폭된 관측 확률에서 원래 사건 확률을 추정할 때 생기는 가지 모호성을 신뢰구간으로 해결한다. 고정 세 단계 교육 절차의 포함률과 폭 조건을 구별하고, 원논문 IQAE의 적응형 조건·Classiq 실행 계약·응용 오차와 전체 비용을 대조한다. SDK 예제는 설명용 미실행 코드다.'),
    'L018': dict(
        short='QFT·위상 추정·에너지',
        en='Quantum Fourier transform, phase estimation and energy',
        summary='위상 추정은 준비한 상태에 들어 있는 고유성분의 위상을 확률적으로 읽습니다. QFT의 부호·비트 순서와 유한 비트의 측정 분포를 확인하고, 시간·에너지 기준·오차가 복원한 에너지와 전체 계산 비용에 미치는 영향을 살핍니다.',
        summary_en='Phase estimation probabilistically reads the phases of the eigenstate components in a prepared state. Examine QFT signs, bit ordering and finite-bit measurement distributions, then see how the evolution time, energy reference and errors affect the recovered energy and total cost.',
        topics=['QFT·지수 부호·SWAP', '비트 순서·위상 되먹임', '유한 QPE 커널·성공확률', '고유상태 겹침·반복 준비', '에너지 기준·시간·alias', '거듭제곱·구현 오차·전체 비용'],
        exercise_count=8, exercise_page=14, answer_page=14, glossary_page=16, reference_page=17,
        intro='QFT의 지수 부호와 비트 순서·SWAP에서 출발해 위상 되먹임과 유한 QPE 커널을 유도한다. 입력 상태의 겹침·성공확률을 구별하고, 에너지 기준·시간·alias 가지와 구현 오차를 포함한 전체 비용을 계산한다. Classiq 예제는 자료형·호출·측정 해석을 대조한 미실행 코드다.'),
    'L019': dict(
        archive_summary='정확한 회전을 이어 붙인 근사회로도 원래 해밀토니안의 에너지 기댓값을 보존하지 않을 수 있습니다. 한 큐비트의 정확한 시간발전과 일차·대칭 이차 분해를 비교하며, 같은 총시간에서 절편 수·오차 목표와 회전·제어·전체 비용의 관계를 살핍니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Even a circuit built from exact rotations can change the energy expectation of the Hamiltonian it is meant to simulate. Compare a one-qubit exact evolution with first-order and symmetric second-order product formulas, then relate time steps and error targets to rotation counts, controlled evolution and overall cost. Independent Korean study notes with 8 exercises, worked answers and a glossary. Public edition: 21 pages.',
        short='시간발전·Trotter·에너지 보존',
        en='Hamiltonian time evolution and Trotter error',
        summary='정확한 회전을 이어 붙인 근사회로도 원래 해밀토니안의 에너지 기댓값을 보존하지 않을 수 있습니다. 한 큐비트의 정확한 시간발전과 일차·대칭 이차 분해를 비교하며, 같은 총시간에서 절편 수·오차 목표와 회전·제어·전체 비용의 관계를 살핍니다.',
        summary_en='Even a circuit built from exact rotations can change the energy expectation of the Hamiltonian it is meant to simulate. Compare a one-qubit exact evolution with first-order and symmetric second-order product formulas, then relate time steps and error targets to rotation counts, controlled evolution and overall cost.',
        topics=['Pauli 지수화·회전각', '비가환성·교환자·곱의 순서', '일차·대칭 이차 분해', '절편 수·연산자 오차·에너지', '제어 시간발전·상수항·QPE', '회전수·전체 비용·SDK 계약'],
        exercise_count=8, exercise_page=16, answer_page=16, glossary_page=18, reference_page=19,
        intro='정확한 Pauli 회전을 곱해도 비가환 Hamiltonian의 시간발전과 달라질 수 있음을 작은 행렬로 확인한다. 같은 총시간에서 일차·대칭 이차 분해의 오차와 에너지 보존을 비교하고, 절편 수·QPE의 제어 거듭제곱·전체 비용을 연결한다. Classiq 예제는 단위·부호·입력 계약을 대조한 미실행 코드다.'),
    'L020': {'archive_summary': '한 큐비트의 행렬을 LCU로 더 큰 유니터리 안에 담고, 후선택 확률과 오차를 계산합니다. 반사 보행의 고유위상·Chebyshev 변환을 유도하며, '
                        '행렬곱·에너지 복호·시간발전에 필요한 조건과 전체 비용을 살핍니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 23쪽 한국어 독립 학습 노트입니다.',
     'archive_summary_en': 'Use a one-qubit target example to build an LCU block encoding and track '
                           'postselection probability and error. Derive the reflected walk’s eigenphases and '
                           'Chebyshev compression, then examine the conditions and total costs of matrix '
                           'products, energy decoding and time evolution. Independent Korean study notes with 8 '
                           'exercises, worked answers and a glossary. Public edition: 23 pages.',
     'short': '블록 인코딩·LCU·qubitization',
     'en': 'Block encoding, LCU and qubitization',
     'summary': '한 큐비트의 행렬을 LCU로 더 큰 유니터리 안에 담고, 후선택 확률과 오차를 계산합니다. 반사 보행의 고유위상·Chebyshev 변환을 유도하며, 행렬곱·에너지 '
                '복호·시간발전에 필요한 조건과 전체 비용을 살핍니다.',
     'summary_en': 'Use a one-qubit target example to build an LCU block encoding and track postselection '
                   'probability and error. Derive the reflected walk’s eigenphases and Chebyshev compression, '
                   'then examine the conditions and total costs of matrix products, energy decoding and time '
                   'evolution.',
     'topics': ['LCU·PREP·SELECT',
                '블록 인코딩·정규화',
                '후선택·오차',
                '반사 보행·qubitization',
                'Chebyshev·QPE·코사인 복호',
                '전체 비용·SDK 계약'],
     'exercise_count': 8,
     'exercise_page': 17,
     'answer_page': 18,
     'glossary_page': 19,
     'reference_page': 22,
     'intro': '부호 있는 LCU와 PREP·SELECT로 한 큐비트 행렬의 블록 인코딩을 구성하고 후선택 확률·오차를 계산한다. 보조 공간을 재사용한 행렬곱의 반례와 반사 보행의 '
              '고유위상·Chebyshev 압축을 유도하며, 코사인 에너지 복호·시간발전과 전체 비용의 조건을 살핀다. Classiq 예제는 정적으로 대조한 미실행 코드다.'},
    'L021': {'archive_summary': '회로가 만들 수 있는 상태와 기울기·샷·잡음이 VQE의 에너지 최소화에 미치는 영향을 작은 행렬 모형으로 살핍니다. 학습 중 최솟값과 고른 후보의 '
                        '독립 검증을 구별하고, 측정·최적화·검증에 드는 평가 횟수와 명목 샷 예산을 계산합니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 23쪽 '
                        '한국어 독립 학습 노트입니다.',
     'archive_summary_en': 'Use small matrices and exact classical calculations to examine how circuit '
                           'expressivity, gradients, shots and noise affect VQE energy minimization. '
                           'Distinguish the lowest estimate seen during optimization from independent '
                           'validation of the selected candidate, and account for evaluation counts and '
                           'nominal shot budgets. Independent Korean study notes with 8 exercises, worked '
                           'answers and a glossary. Public edition: 23 pages.',
     'short': '변분·하이브리드 알고리즘',
     'en': 'VQE optimization, gradients and validation',
     'summary': '회로가 만들 수 있는 상태와 기울기·샷·잡음이 VQE의 에너지 최소화에 미치는 영향을 작은 행렬 모형으로 살핍니다. 학습 중 최솟값과 고른 후보의 독립 검증을 '
                '구별하고, 측정·최적화·검증에 드는 평가 횟수와 명목 샷 예산을 계산합니다.',
     'summary_en': 'Use small matrices and exact classical calculations to examine how circuit '
                   'expressivity, gradients, shots and noise affect VQE energy minimization. Distinguish '
                   'the lowest estimate seen during optimization from independent validation of the '
                   'selected candidate, and account for evaluation counts and nominal shot budgets.',
     'topics': ['상태족·표현 격차', 'VQE·변분 상한', '기울기·공유 매개변수', '측정·샷 배분', '잡음·독립 검증', '전체 비용·SDK 계약'],
     'exercise_count': 8,
     'exercise_page': 17,
     'answer_page': 18,
     'glossary_page': 19,
     'reference_page': 22,
     'intro': '작은 Hamiltonian과 회로 상태족으로 변분 에너지·표현 격차·기울기를 계산한다. 공유 매개변수의 parameter-shift 반례, 샷 배분·잡음·최소 선택과 '
              '독립 검증을 연결하고 평가 횟수·명목 샷 예산을 계산한다. Classiq 예제는 정적으로 대조한 미실행 코드다.'},
    'L022': {'archive_summary': '두 성분 선형계와 네 격자점 Poisson 문제를 고전 계산으로 풀어 HHL의 역수 회전·후선택과 유한 위상 추정의 영향을 살핍니다. 해 상태의 준비와 '
                        '벡터의 크기·부호 복원을 구별하고, 잔차와 이산화 오차를 나누어 확인하며 입력부터 측정까지의 비용을 검토합니다. 문제 8개와 해설·용어색인, 공개판 안내를 '
                        '포함한 22쪽 한국어 독립 학습 노트입니다.',
     'archive_summary_en': 'Use classical calculations on a two-component linear system and a Poisson problem '
                           'with four interior grid points to examine HHL reciprocal rotations, postselection '
                           'and finite phase estimation. Distinguish preparing the solution state from '
                           'recovering a vector’s magnitude and signs, separate linear-system residuals from '
                           'discretization error, and account for costs from input to measurement. Independent '
                           'Korean study notes with 8 exercises, worked answers and a glossary. Public edition: '
                           '22 pages.',
     'short': 'HHL 선형계와 Poisson 실습',
     'en': 'HHL solution states and Poisson linear systems',
     'summary': '두 성분 선형계와 네 격자점 Poisson 문제를 고전 계산으로 풀어 HHL의 역수 회전·후선택과 유한 위상 추정의 영향을 살핍니다. 해 상태의 준비와 벡터의 크기·부호 '
                '복원을 구별하고, 잔차와 이산화 오차를 나누어 확인하며 입력부터 측정까지의 비용을 검토합니다.',
     'summary_en': 'Use classical calculations on a two-component linear system and a Poisson problem with four '
                   'interior grid points to examine HHL reciprocal rotations, postselection and finite phase '
                   'estimation. Distinguish preparing the solution state from recovering a vector’s magnitude '
                   'and signs, separate linear-system residuals from discretization error, and account for costs '
                   'from input to measurement.',
     'topics': ['HHL·해 상태·출력 계약',
                'QPE·부호 복호·역수 회전',
                '후선택·유한 QPE·역계산 누설',
                'Poisson·경계조건·조건수',
                '잔차·이산화 오차·전처리',
                '전체 비용·Classiq 실행 계약'],
     'exercise_count': 8,
     'exercise_page': 17,
     'answer_page': 18,
     'glossary_page': 19,
     'reference_page': 21,
     'intro': '두 성분 선형계와 네 내부 격자점 Poisson 문제를 풀어 고유값 역수·QPE·후선택·역계산을 연결한다. 해 상태와 벡터 복원, 잔차와 이산화 오차를 구별하고 '
              '전처리·입출력·전체 비용을 살핀다. Classiq HHL·QSVT 예제는 정적으로 대조한 미실행 코드다.'},
    'L023': {'archive_summary': '작업을 누락하거나 용량을 넘긴 배정은 비용이 낮아도 쓸 수 없습니다. 세 작업을 두 거점에 배정하는 교육 모형에서 변수·목적·제약을 정하고, 정확해와 완화 '
                        '하한을 기준으로 해의 가능성과 품질을 확인합니다. 비용·배출의 선호와 작업 부하가 바뀔 때의 결정도 비교합니다. 문제 8개와 해설·용어색인, 공개판 안내를 '
                        '포함한 22쪽 한국어 독립 학습 노트입니다.',
     'archive_summary_en': 'A low-cost assignment is unusable if it leaves work unassigned or exceeds capacity. '
                           'Use a constructed three-job, two-depot model to define variables, objectives and '
                           'constraints, then assess feasibility and solution quality against exact solutions '
                           'and relaxation bounds. Compare how cost–emission preferences and changing workloads '
                           'alter the decisions. Independent Korean study notes with 8 exercises, worked answers '
                           'and a glossary. Public edition: 22 pages.',
     'short': '고객 요구와 최적화 모형',
     'en': 'When Does Optimization Solve the Customer’s Problem?',
     'summary': '작업을 누락하거나 용량을 넘긴 배정은 비용이 낮아도 쓸 수 없습니다. 세 작업을 두 거점에 배정하는 교육 모형에서 변수·목적·제약을 정하고, 정확해와 완화 하한을 기준으로 '
                '해의 가능성과 품질을 확인합니다. 비용·배출의 선호와 작업 부하가 바뀔 때의 결정도 비교합니다.',
     'summary_en': 'A low-cost assignment is unusable if it leaves work unassigned or exceeds capacity. Use a '
                   'constructed three-job, two-depot model to define variables, objectives and constraints, then '
                   'assess feasibility and solution quality against exact solutions and relaxation bounds. '
                   'Compare how cost–emission preferences and changing workloads alter the decisions.',
     'topics': ['고객 요구·변수·목적·제약',
                '이진 배정·용량·가능해',
                '정확해·LP 완화·최적성 경계',
                '단위·비용·배출·Pareto',
                '강건 조건·출력 분포',
                '벌점·Classiq 계약·전체 비용'],
     'exercise_count': 8,
     'exercise_page': 17,
     'answer_page': 18,
     'glossary_page': 19,
     'reference_page': 21,
     'intro': '세 작업을 두 거점에 배정하는 작성자 모형에서 변수·목적·제약·단위와 출력 수용조건을 고정한다. 정확 열거와 LP 하한, 비용·배출의 절충·강건 조건·출력 분포를 비교한다. '
              'Classiq 정식화·P-Median 예제는 정적 대조이며 SDK 실행이나 실제 고객 성과가 아니다.'},
    'L024': {'archive_summary': '세 작업을 두 거점에 배정하는 문제를 QUBO와 Ising 모형으로 바꾸며 부호와 상수항을 추적합니다. 네 비트의 에너지를 모두 비교해 벌점이 제약을 어긴 해를 밀어내는 조건을 찾고, '
                                 '계수를 반올림하면 비용이 다른 가능해가 동률이 되는 경우를 살핍니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 22쪽 한국어 독립 학습 노트입니다.',
              'archive_summary_en': 'Translate a three-job, two-depot assignment into QUBO and Ising models while tracking signs and '
                                    'constant terms. Compare every four-bit energy to find when a penalty excludes infeasible optima, '
                                    'then see how rounding the coefficients can make feasible assignments with different original costs '
                                    'tie. Independent Korean study notes with 8 exercises, worked answers and a glossary. Public '
                                    'edition: 22 pages.',
              'short': 'QUBO·Ising과 벌점',
              'en': 'Can a New Formulation Recover the Same Optimum?',
              'summary': '세 작업을 두 거점에 배정하는 문제를 QUBO와 Ising 모형으로 바꾸며 부호와 상수항을 추적합니다. 네 비트의 에너지를 모두 비교해 벌점이 제약을 어긴 해를 밀어내는 조건을 찾고, 계수를 '
                         '반올림하면 비용이 다른 가능해가 동률이 되는 경우를 살핍니다.',
              'summary_en': 'Translate a three-job, two-depot assignment into QUBO and Ising models while tracking signs and constant '
                            'terms. Compare every four-bit energy to find when a penalty excludes infeasible optima, then see how '
                            'rounding the coefficients can make feasible assignments with different original costs tie.',
              'topics': ['배정·QUBO·이진 슬랙', 'Ising·부호·상수항', '정확 벌점 임계값·계수 정밀도', '보조 곱·복호', '비용 위상·제어 간섭', 'Classiq 비용층의 정적 대조'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 21,
              'intro': '세 작업·두 거점의 배정 모형을 한 슬랙 비트로 늘려 QUBO와 Ising의 에너지를 상태별로 비교한다. 벌점의 충분조건과 정확한 임계값을 구별하고, 보조 곱·비용 위상·계수 반올림의 효과를 확인한다.'},
    'L025': {'archive_summary': '간선 하나에서 최적인 1층 QAOA의 각도를 삼각형에 적용하면 평균 절단값이 균등 무작위 배정보다 낮아집니다. 비용을 위상에 담고 혼합 연산으로 확률을 바꾸는 두 단계를 따라가며, '
                                 '평균 절단값과 최적 절단을 얻을 확률을 그래프별로 비교합니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 23쪽 한국어 독립 학습 노트입니다.',
              'archive_summary_en': 'Angles that are optimal for one layer of QAOA on a single edge produce a lower expected cut on a '
                                    'triangle than uniform random assignments do. Follow the cost phase and the mixer to see how they '
                                    'change measurement probabilities, then compare the expected cut and the probability of an optimal '
                                    'cut across small graphs. Independent Korean study notes with eight exercises, worked answers and a '
                                    'glossary. Public edition: 23 pages.',
              'short': 'QAOA 원리와 MaxCut',
              'en': 'How Does Encoding Cost in Phase Change the Chance of a Good Solution?',
              'summary': '간선 하나에서 최적인 1층 QAOA의 각도를 삼각형에 적용하면 평균 절단값이 균등 무작위 배정보다 낮아집니다. 비용을 위상에 담고 혼합 연산으로 확률을 바꾸는 두 단계를 따라가며, 평균 절단값과 '
                         '최적 절단을 얻을 확률을 그래프별로 비교합니다.',
              'summary_en': 'Angles that are optimal for one layer of QAOA on a single edge produce a lower expected cut on a triangle '
                            'than uniform random assignments do. Follow the cost phase and the mixer to see how they change measurement '
                            'probabilities, then compare the expected cut and the probability of an optimal cut across small graphs.',
              'topics': ['MaxCut·대각 비용',
                         '비용 위상·혼합 연산·간섭',
                         '단일 간선·삼각형·경로·정사각형',
                         '평균 절단값·최적해 확률·분산',
                         '층 수·각도·고전 기준선',
                         'Classiq QAOA 예제의 정적 대조'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 22,
              'intro': '단일 간선과 삼각형에서 비용 위상 뒤의 혼합 연산이 측정 확률을 바꾸는 과정을 계산한다. 평균 절단값, 최적 절단의 확률과 계산 비용을 그래프와 회로 설정에 따라 비교한다.'},
    'L026': {'archive_summary': '정확히 하나를 선택하는 문제에서 XY 교환은 선택 개수를 보존합니다. 다만 최적해에 이르려면 출발 상태와 교환으로 이동할 수 있는 경로도 살펴야 합니다. 벌점을 주는 방식과 허용 해 '
                                 '안에서 움직이는 방식을 예제로 비교하고, 회로를 한 번 실행해 허용 최적해를 얻을 확률과 전체 비용을 따져 봅니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 22쪽 한국어 '
                                 '독립 학습 노트입니다.',
              'archive_summary_en': 'In a problem that requires selecting exactly one item, XY exchange keeps the number of selections '
                                    'fixed. Reaching an optimum also depends on the starting state and the paths allowed by the mixer. '
                                    'The notes compare penalty-based and feasibility-preserving approaches, then examine the chance of '
                                    'measuring a feasible optimum in one circuit execution and the total cost. Independent Korean study '
                                    'notes with eight exercises, worked answers and a glossary. Public edition: 22 pages.',
              'short': '제약을 지키는 탐색',
              'en': 'Is It Enough to Search Only Feasible Solutions?',
              'summary': '정확히 하나를 선택하는 문제에서 XY 교환은 선택 개수를 보존합니다. 다만 최적해에 이르려면 출발 상태와 교환으로 이동할 수 있는 경로도 살펴야 합니다. 벌점을 주는 방식과 허용 해 안에서 움직이는 '
                         '방식을 예제로 비교하고, 회로를 한 번 실행해 허용 최적해를 얻을 확률과 전체 비용을 따져 봅니다.',
              'summary_en': 'In a problem that requires selecting exactly one item, XY exchange keeps the number of selections fixed. '
                            'Reaching an optimum also depends on the starting state and the paths allowed by the mixer. The notes '
                            'compare penalty-based and feasibility-preserving approaches, then examine the chance of measuring a '
                            'feasible optimum in one circuit execution and the total cost.',
              'topics': ['허용 해와 벌점 위상', 'XY 교환·해밍 무게 보존', 'W·Dicke 상태와 초기화', '이동 그래프·도달 가능성', '순서 있는 곱과 누출', '원시 성공 확률·고전 기준선·전체 비용'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 21,
              'intro': '한 항목을 고르는 예제에서 XY 교환과 X 혼합의 측정 분포를 계산하고, 허용 해만 남는 경우에도 초기 상태와 이동 그래프가 최적해를 제한하는 이유를 설명한다.'},
    'L027': {'archive_summary': '네 꼭짓점을 두 개씩 나누는 가중 MaxCut 예제에서 회로를 고르는 데 쓴 표본과 최종 점검에 쓰는 새 표본을 구분합니다. 평균 비용이 낮은 회로와 좋은 허용 해를 더 자주 내는 '
                                 '회로를 비교합니다. 같은 품질 목표와 불확실성을 기준으로 탐색부터 최종 결과까지 필요한 비용을 따져 봅니다. 문제 8개와 해설·용어색인, 공개판 안내를 포함한 22쪽 한국어 독립 학습 '
                                 '노트입니다.',
              'archive_summary_en': 'Use a weighted MaxCut problem with four vertices split into two equal groups to separate the '
                                    'samples used for choosing a circuit from fresh samples for validation. Compare circuits with low '
                                    'average costs and circuits that yield high-quality feasible solutions more often. Account for the '
                                    'cost of tuning and validation at the same quality target and uncertainty. Independent Korean study '
                                    'notes with eight exercises, worked answers and a glossary. Public edition: 22 pages.',
              'short': '최적화 실험과 튜닝 예산',
              'en': 'What Does It Really Cost to Get a Good Result?',
              'summary': '네 꼭짓점을 두 개씩 나누는 가중 MaxCut 예제에서 회로를 고르는 데 쓴 표본과 최종 점검에 쓰는 새 표본을 구분합니다. 평균 비용이 낮은 회로와 좋은 허용 해를 더 자주 내는 회로를 '
                         '비교합니다. 같은 품질 목표와 불확실성을 기준으로 탐색부터 최종 결과까지 필요한 비용을 따져 봅니다.',
              'summary_en': 'Use a weighted MaxCut problem with four vertices split into two equal groups to separate the samples used '
                            'for choosing a circuit from fresh samples for validation. Compare circuits with low average costs and '
                            'circuits that yield high-quality feasible solutions more often. Account for the cost of tuning and '
                            'validation at the same quality target and uncertainty.',
              'topics': ['네 비트 균형 MaxCut', '튜닝·독립 검증 예산', '선택 편향과 Wilson 신뢰구간', '벌점 평균·허용률·성공률', '정확 열거·무작위·국소 탐색', '목표 품질·성공까지의 전체 비용'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 21,
              'intro': '네 비트 균형 MaxCut에서 후보 선택과 최종 점검에 쓰는 표본을 나눠, 평균 비용과 좋은 허용 해를 얻을 확률, 목표 품질을 얻기까지의 비용을 대조한다.'},
    'L028': {'archive_summary': '두 거점이 두 기간의 수요를 제때 채우려면 어느 곳에서 보낼지와 언제 생산할지를 함께 정해야 합니다. 한 개를 미리 생산해 재고로 넘길 수 있을 때 이 예제의 최적비용은 9이며, 중간 '
                                 '재고를 금지하면 14입니다. 열거와 하한으로 정답을 확인하고, 이진 비용식의 해에서 생산·출하·재고를 다시 구해 원래 제약을 확인합니다. 문제 8개와 해설·용어색인, 공개판 안내를 '
                                 '포함한 22쪽 한국어 독립 학습 노트입니다.',
              'archive_summary_en': 'To fill all orders on time using two sites over two periods, choose both where to ship from and '
                                    'when to produce. In this example, making one unit early and carrying it as inventory brings the '
                                    'minimum cost to 9. Requiring zero inventory between periods raises it to 14. Check the optimum by '
                                    'enumeration and a lower bound, then recover production, shipments and inventory from a solution to '
                                    'the binary cost model. Independent Korean study notes with eight exercises, worked answers and a '
                                    'glossary. Public edition: 22 pages.',
              'short': '공급망 사례 I: 배정·재고·수요',
              'en': 'Does Choosing Where to Ship From Complete the Plan?',
              'summary': '두 거점이 두 기간의 수요를 제때 채우려면 어느 곳에서 보낼지와 언제 생산할지를 함께 정해야 합니다. 한 개를 미리 생산해 재고로 넘길 수 있을 때 이 예제의 최적비용은 9이며, 중간 재고를 '
                         '금지하면 14입니다. 열거와 하한으로 정답을 확인하고, 이진 비용식의 해에서 생산·출하·재고를 다시 구해 원래 제약을 확인합니다.',
              'summary_en': 'To fill all orders on time using two sites over two periods, choose both where to ship from and when to '
                            'produce. In this example, making one unit early and carrying it as inventory brings the minimum cost to 9. '
                            'Requiring zero inventory between periods raises it to 14. Check the optimum by enumeration and a lower '
                            'bound, then recover production, shipments and inventory from a solution to the binary cost model.',
              'topics': ['공급망 배정·기간별 수요', '생산 용량·재고·물량 보존', '정확 열거·동적 계획법', '최적성 하한·시간확장 흐름', 'QUBO 벌점과 슬랙 변수', '복호와 원 제약 재검사'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 21,
              'intro': '두 거점·두 기간의 교육용 공급망에서 생산·출하·재고를 함께 정한다. 최적값을 열거와 하한으로 확인하고 QUBO 최저 에너지의 결정값을 원 물량과 납기로 복원한다.'},
    'L029': {'archive_summary': '트럭 두 대가 고객 네 곳에 배송하고 상차장 하나를 나눠 씁니다. 이동 비용이 12인 가장 짧은 경로 조합은 한 차량의 작업 시간이 한도를 넘습니다. 방문 순서와 상차 일정을 함께 '
                                 '검사하면 모든 조건을 지키는 최적비용은 20입니다. 어떤 조건에서 경로 후보를 제외할 수 있는지 살피고, 복원한 일정과 하한을 맞춰 이 값을 확인합니다. 문제 8개와 해설·용어색인, '
                                 '공개판 안내를 포함한 22쪽 한국어 독립 학습 노트입니다.',
              'archive_summary_en': 'Two trucks serve four customers from a shared loading dock. The shortest pair of routes costs 12 in '
                                    'travel, but one truck exceeds its route-duration limit. Checking the routes and loading schedule '
                                    'together gives a minimum feasible cost of 20. The notes show when a route may be excluded and '
                                    'certify the optimum by matching a lower bound to a recovered schedule. Independent Korean study '
                                    'notes with eight exercises, worked answers and a glossary. Public edition: 22 pages.',
              'short': '공급망 사례 II: 라우팅·스케줄링·분해',
              'en': 'Do Shorter Routes Meet the Deadline?',
              'summary': '트럭 두 대가 고객 네 곳에 배송하고 상차장 하나를 나눠 씁니다. 이동 비용이 12인 가장 짧은 경로 조합은 한 차량의 작업 시간이 한도를 넘습니다. 방문 순서와 상차 일정을 함께 검사하면 모든 '
                         '조건을 지키는 최적비용은 20입니다. 어떤 조건에서 경로 후보를 제외할 수 있는지 살피고, 복원한 일정과 하한을 맞춰 이 값을 확인합니다.',
              'summary_en': 'Two trucks serve four customers from a shared loading dock. The shortest pair of routes costs 12 in travel, '
                            'but one truck exceeds its route-duration limit. Checking the routes and loading schedule together gives a '
                            'minimum feasible cost of 20. The notes show when a route may be excluded and certify the optimum by '
                            'matching a lower bound to a recovered schedule.',
              'topics': ['차량 경로와 서비스 시간', '공유 상차장과 배송 일정', '경로 열·집합 분할', '완화 하한·유효 절단', '제한 후보집합·복원', 'QUBO 벌점·고전 사전 단순화'],
              'exercise_count': 8,
              'exercise_page': 17,
              'answer_page': 18,
              'glossary_page': 19,
              'reference_page': 21,
              'intro': '트럭 두 대가 공용 상차장을 쓰는 예제에서 경로와 일정을 함께 검사한다. 거리만 고려한 비용 12의 계획을 제외하고 허용 일정의 비용 20과 하한을 대조한다.'},
    'L030': dict(
        short='최적화·공급망 고객 캡스톤',
        en='Optimization and Supply Chain Client Capstone',
        summary='가격과 배송 서비스 시간이 달라지는 네 시나리오에서 재고를 미리 확보할지, 초과근무 허가를 예약할지 결정합니다. '
                '평균 비용이 가장 낮은 계획은 꼬리 비용 상한을 넘습니다. 재고와 허가를 모두 확보하면 평균 비용은 0.5 CU 늘고, '
                '비용이 가장 큰 25%의 평균은 38 CU에서 32 CU로 내려갑니다. 납기 조건, 성공 확률과 전체 계산 비용을 '
                '고객 수용 기준에 연결합니다.',
        summary_en='Decide whether to procure inventory in advance and reserve an overtime permit across four scenarios '
                   'with different prices and delivery service times. The lowest-mean-cost plan exceeds the tail-cost cap. '
                   'Making both commitments increases mean cost by 0.5 cost units and reduces average cost in the worst quarter '
                   'from 38 to 32 cost units. Connect the original delivery constraints, success probability and total computational '
                   'cost to the client’s acceptance criteria.',
        topics=['선구매·초과근무 예약', '가격·서비스 시간 시나리오', '평균비용·꼬리위험', '원 배송 제약과 납기',
                '성공 확률과 전체 계산 비용', '고객 수용 기준'],
        exercise_count=8, exercise_page=17, answer_page=18, glossary_page=19, reference_page=21,
        intro='재고를 미리 확보하는 선택과 초과근무 허가 예약을 네 시나리오에서 비교한다. 평균비용과 비용 상위 25%의 평균을 '
              '계산해 꼬리비용 한도를 지키는 계획을 고르고, 배송 제약과 계산 비용을 고객 수용 기준에 연결한다.'),
    'L031': dict(
        short='복제 가격과 고전 Monte Carlo',
        en='Financial Models and Risk-Neutral Expectations',
        summary='두 기간 주가 모형에서 주식과 현금으로 콜옵션의 지급액을 복제합니다. 복제에 드는 비용으로 위험중립 확률과 '
                '옵션의 현재 가격을 구합니다. 정확한 가격인 약 15.59 통화 단위를 기준으로 고전 Monte Carlo의 표본 오차와 '
                '제어변량의 효과를 살핍니다. 같은 가격 기댓값을 보조 큐비트의 측정 확률로 표현하는 조건도 다룹니다.',
        summary_en='Match a call option’s payoff with stock and cash in a two-period stock model. Use replication to derive the '
                   'risk-neutral probabilities and the option’s present price. The exact price, about 15.59 currency units, provides '
                   'a benchmark for classical Monte Carlo and the effects of a control variate. The notes also show how to encode '
                   'the same pricing expectation as a measurement probability on an ancilla qubit.',
        archive_summary='두 기간 모형의 콜옵션을 주식과 현금으로 복제해 위험중립 확률과 현재 가격을 구합니다. '
                        '정확한 가격을 기준으로 고전 Monte Carlo의 표본 오차를 비교하고, 제어변량으로 분산을 줄이는 조건을 살핍니다. '
                        '문제 8개와 해설·용어색인을 포함한 25쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Replicate a call option with stock and cash in a two-period model to derive the risk-neutral '
                           'probabilities and present price. Use the exact price to check classical Monte Carlo estimates '
                           'and examine how a control variate reduces sampling variance. A 25-page Korean study note with '
                           'eight exercises, worked answers and a glossary.',
        topics=['무차익·복제와 자기금융', '위험중립 확률과 할인', '두 기간 이항모형의 콜옵션 가격',
                '고전 Monte Carlo·표본 오차', '제어변량과 유한표본 오차 한계', '기댓값의 진폭 인코딩'],
        exercise_count=8, exercise_page=20, answer_page=21, glossary_page=22, reference_page=24,
        intro='주식과 현금으로 지급액을 복제하고 위험중립 확률과 현재 가격을 구한다. 고전 Monte Carlo와 제어변량의 '
              '오차를 비교하고 같은 기댓값을 양자 회로의 측정 확률로 표현하는 조건을 살핀다.'),
    'L032': dict(
        short='양자 Monte Carlo 적분',
        en='What Changes When We Encode an Expectation for Amplitude Estimation?',
        summary='네 가지 상태의 지급액을 옮기고 배율을 조정해 보조 큐비트가 1일 확률을 만듭니다. '
                '모형에서 그 확률은 7/12이며, 원래 지급액의 기댓값 13/4를 복원할 수 있습니다. '
                '분포 준비, 지급액 인코딩과 진폭 추정을 각각 살피고, 유한 위상 격자의 확률 오차를 금액 오차로 '
                '환산해 전체 실행 비용을 따집니다.',
        summary_en='Shift and rescale payoffs in a four-state model to encode them in an ancilla’s probability of measuring one. '
                   'That probability is 7/12, from which the original expected payoff of 13/4 can be recovered. '
                   'Follow distribution preparation, payoff encoding and amplitude estimation, then translate finite-grid probability '
                   'error into monetary error and account for the total cost of the calculation.',
        archive_summary='네 가지 상태의 지급액이 주어졌을 때 분포 준비와 지급액 인코딩으로 보조 큐비트의 측정 확률을 만듭니다. '
                        '진폭 추정에서 얻는 확률을 원래 금액으로 복원하고, 위상 격자에 따른 오차와 전체 계산 비용을 살핍니다. '
                        '문제 8개와 해설·용어색인을 포함한 22쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Prepare a four-state distribution and encode its payoffs in an ancilla measurement probability. '
                           'Recover the original monetary value from amplitude estimation and examine finite-grid error and total '
                           'computational cost. A 22-page Korean study note with eight exercises, worked answers and a glossary.',
        topics=['분포 준비와 지급액 인코딩', '음수 지급액·이동·배율', '진폭 증폭과 추정',
                '유한 위상 격자의 출력', '확률 오차와 금액 오차', '질의 수와 전체 실행 비용'],
        exercise_count=8, exercise_page=17, answer_page=18, glossary_page=19, reference_page=21,
        intro='네 상태의 지급액을 이동하고 배율을 조정해 측정 확률로 인코딩한다. 유한 위상 격자에서 나오는 '
              '확률을 원래 금액으로 복원하고, 질의 수와 전체 실행 비용을 비교한다.'),
    'L033': dict(
        short='옵션 가격의 오차는 어디서 생기는가',
        en='European Option Pricing',
        summary='로그정규 주가 모형에서 콜옵션의 현재 가격을 구하고, 연속 분포를 잘라 유한한 확률표로 옮깁니다. '
                '남긴 구간의 확률과 할인·금액 배율을 다시 곱해 진폭 추정의 확률을 절단 구간의 가격으로 복원합니다. '
                '꼬리에서 잃은 금액과 이산화·준비·로딩·추정 오차를 같은 통화 단위로 비교하고, '
                'Black–Scholes 식과 고전 적분을 기준으로 필요한 정밀도와 전체 계산 비용을 살핍니다.',
        summary_en='Derive a call option’s present price in a lognormal stock-price model, then truncate the continuous '
                   'distribution to make a finite probability table. Recover the price on the retained interval from an '
                   'amplitude-estimation probability by restoring the retained probability mass, discount and monetary scale. '
                   'Compare tail, discretization, preparation, loading and estimation errors in the same currency units, '
                   'using the Black–Scholes formula and classical integration as benchmarks for precision and total cost.',
        archive_summary='로그정규 모형의 콜옵션 가격을 유도하고, 분포 절단과 확률표 정규화가 계산 대상에 미치는 영향을 살핍니다. '
                        '진폭 추정의 확률을 금액으로 복원하며 꼬리·이산화·준비·로딩·추정 오차를 같은 통화 단위로 비교합니다. '
                        '문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Derive the call price in a lognormal model and examine how truncation and probability-table '
                           'normalization change the quantity being computed. Convert an amplitude-estimation probability '
                           'back to a monetary value and compare tail, discretization, preparation, loading and estimation '
                           'errors in currency units. A 21-page Korean study note with eight exercises, worked answers and a glossary.',
        topics=['위험중립 로그정규 모형과 Black–Scholes 식', '분포 절단·조건부 평균·보존 질량',
                'CDF 셀 질량과 중점 이산화', '지급액 인코딩과 가격 복원',
                '꼬리·준비·로딩·추정 오차', '고전 기준선과 전체 계산 비용'],
        exercise_count=8, exercise_page=16, answer_page=17, glossary_page=18, reference_page=20,
        intro='로그정규 모형의 콜 가격을 유도하고, 분포를 잘라 만든 조건부 확률표에서 절단 가격을 복원한다. '
              '꼬리·이산화·준비·로딩·추정 오차를 금액 단위로 환산하고 같은 가격·오차에서 고전 기준선과 전체 비용을 비교한다.'),
    'L034': dict(
        short='꼬리의 5%를 어떻게 평균낼 것인가',
        en='How do we average the worst 5% of losses?',
        summary='손실이 50 통화 단위인 경우에 확률 4%가 몰려 있다면, 최악의 5%를 평균낼 때 그중 얼마를 넣어야 할까요. '
                '네 손실 시나리오에서 VaR 50과 기대초과손실 70을 계산하고, 경계에 놓인 확률의 일부를 포함하는 이유를 '
                '분위수 적분과 볼록 최적화로 설명합니다. 확률 추정의 오차가 위험 금액의 오차로 바뀌는 조건과 전체 계산 비용도 살핍니다.',
        summary_en='If four percent of the probability sits at a loss of 50 currency units, how much belongs in the worst five percent? '
                   'Calculate a VaR of 50 and an Expected Shortfall of 70 in four loss scenarios. Quantile integration and convex '
                   'optimization explain why only part of the probability at the cutoff enters the tail. Then examine how '
                   'probability-estimation error becomes monetary error and account for the full computational cost.',
        archive_summary='네 손실 시나리오에서 95% VaR 50과 기대초과손실 70을 구하고, 경계에 몰린 확률의 일부만 꼬리 평균에 넣는 '
                        '이유를 유도합니다. 분위수·볼록 최적화와 확률 오차의 금액 환산을 다룹니다. 문제 8개와 해설·용어색인을 '
                        '포함한 19쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Calculate a 95th-percentile VaR of 50 and an Expected Shortfall of 70 in four loss scenarios, and derive why only part '
                           'of the probability at the cutoff enters the tail average. Study quantiles, convex optimization and '
                           'conversion of probability error to monetary error. A 19-page Korean study note with eight exercises, '
                           'worked answers and a glossary.',
        english_archive_summary='Calculate a 95th-percentile VaR of 50 and an Expected Shortfall of 70 in four loss scenarios, and derive why only part '
                                'of the probability at the cutoff enters the tail average. Study quantiles, convex optimization and '
                                'conversion of probability error to monetary error. A 21-page English study note with eight exercises, '
                                'worked answers and a bilingual glossary.',
        topics=['손실의 부호·확률 법칙·분위수 규약', 'VaR·CVaR·기대초과손실',
                '임계 원자와 꼬리 확률질량', 'Rockafellar–Uryasev 볼록 목적함수',
                'CDF 역구간·진폭 추정·금액 오차', '공동 손실분포·고전 기준선·전체비용'],
        exercise_count=8, exercise_page=14, answer_page=15, glossary_page=16, reference_page=18,
        exercise_page_en=14, answer_page_en=15, glossary_page_en=16, reference_page_en=19,
        intro='네 시나리오에서 손실 분위수와 최악의 일정 확률질량의 평균을 구한다. 임계 원자의 일부를 포함하는 '
              '꼬리 평균을 볼록 목적함수와 연결하고, CDF·진폭 추정의 오차를 위험 금액의 오차로 환산한다.'),
    'L035': dict(
        short='포트폴리오 HHL과 제약 최적화의 구분',
        en='Portfolio HHL and constrained optimization',
        summary='세 자산의 목표 수익률과 예산을 맞추는 비중을 구하면 한 자산의 비중이 음수가 됩니다. '
                'HHL이 그 해를 양자상태로 준비해도 측정 확률만으로는 비중의 부호와 원래 크기를 알 수 없습니다. '
                '등식 제약의 선형계와 공매도 금지 제약, 해의 판독을 살피며 복원한 비중으로 예산·수익률·위험을 다시 검산합니다.',
        summary_en='Find weights that meet a budget and target return in a three-asset portfolio model; one weight is negative. '
                   'Even if HHL prepares the exact solution state, measurement probabilities alone do not retain the signs or '
                   'scale of those weights. Follow the equality-constrained linear system, the effect of a ban on short selling '
                   'and reconstruction of the solution, then recheck the original budget, return and risk.',
        archive_summary='세 자산의 평균–분산 모형에서 등식 제약의 해와 공매도 금지 해를 비교합니다. '
                        'HHL이 준비하는 정규화 상태에서 비중의 부호·크기를 복원하고, 원래 예산과 수익률을 다시 검사하는 '
                        '방법을 다룹니다. 문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Compare equality-constrained and long-only solutions in a three-asset mean–variance model. '
                           'Recover the signs and scale of the weights from an HHL solution state and recheck the original '
                           'budget and target return. A 21-page Korean study note with eight exercises, worked answers and a glossary.',
        topics=['평균–분산 모형과 KKT 조건', '등식 제약과 공매도 금지', '조건수·잔차·해 오차',
                'HHL·QPE·부호 있는 역수', '정규화 상태·부호·크기 복원', '우변 패딩·고전 기준선·전체비용'],
        exercise_count=8, exercise_page=15, answer_page=15, glossary_page=17, reference_page=19,
        intro='세 자산의 등식 제약과 공매도 금지 모형을 비교한다. HHL의 정규화 상태에서 비중의 부호와 크기를 '
              '복원하고 원래 예산·수익률·위험으로 해를 검증하며, 조건수와 출력·전체 비용을 살핀다.'),
    'L036': dict(
        short='금융 고객 캡스톤',
        en='Finance client capstone',
        summary='연속 비중을 정수 주문으로 바꾸면 예산과 목표 수익률을 다시 확인해야 합니다. '
                '세 자산의 가상 과제에서 주문의 허용 여부와 성공 확률을 검산하고, 같은 손실 사건도 위험 평가와 '
                '가격 계산에서는 다른 확률 법칙을 쓸 수 있음을 살핍니다. 오차와 신뢰수준·전체 비용을 정리해 '
                '고객에게 다음 실험의 진행 조건을 전달합니다.',
        summary_en='Turning continuous portfolio weights into integer orders requires fresh checks of the budget and target '
                   'return. In a synthetic three-asset case, check feasible orders and their success probabilities, then examine '
                   'how risk assessment and pricing can use different probability laws for the same loss event. Combine '
                   'error tolerances, confidence and total cost into conditions for the next client experiment.',
        archive_summary='세 자산의 가상 모형에서 정수 주문의 예산·수익률·벌점과 성공 확률을 비교합니다. '
                        '손실 사건의 경계와 위험·가격의 확률 법칙, 오차와 신뢰수준·전체 계산 비용을 고객의 인수 조건에 '
                        '연결합니다. 문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Compare budget, return, penalties and success probabilities for integer orders in a synthetic '
                           'three-asset case. Link loss-event boundaries, risk and pricing laws, error tolerances, confidence '
                           'and total cost to the client’s acceptance criteria. A 21-page Korean study note with eight '
                           'exercises, worked answers and a glossary.',
        topics=['정수 주문·연속 하한·가능해', 'QUBO·벌점 동점·허용성', 'QAOA의 비용 기댓값과 성공률',
                '손실 사건·위험 법칙·가격 법칙', '진폭 추정·오차·신뢰수준', '고전 기준선·전체비용·고객 인계'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='세 자산의 정수 주문과 손실 사건, 현재 가격을 고객 요구에 맞춰 명세한다. 벌점과 허용성·성공 확률을 '
              '검산하고 확률 법칙·오차·신뢰수준·전체 비용을 다음 실험의 인수 조건에 연결한다.'),
    'L037': dict(
        short='같은 분자, 어느 에너지인가?',
        en='One molecule, which energy?',
        summary='수소 분자를 최소 기저 STO-3G로 계산해 제한 하트리–폭(RHF)과 완전배치상호작용(FCI)의 총에너지를 '
                '비교합니다. 핵 사이가 멀어질 때 한 전자 배치만으로 놓치는 상관과, 궤도 에너지의 합이 총에너지와 '
                '다른 이유를 살핍니다. 전자수·대칭·해밀토니안·상수항을 맞춰 DFT와 양자 솔버의 결과가 같은 대상을 '
                '뜻하는지 확인합니다.',
        summary_en='Compare restricted Hartree–Fock (RHF) and full configuration interaction (FCI) total energies for H2 in '
                   'the minimal STO-3G basis. Examine the correlation missed by one electronic configuration as the nuclei '
                   'separate, and why the orbital-energy sum differs from the total molecular energy. Match electron number, '
                   'symmetry, Hamiltonian and constant terms when comparing DFT and quantum-solver results.',
        archive_summary='최소 기저 STO-3G의 수소 분자로 RHF와 FCI의 총에너지, 궤도 에너지의 합과 전자 상관을 살핍니다. '
                        'DFT·HF·양자 솔버를 비교할 때 전자수·대칭·해밀토니안·상수항을 맞추는 기준을 익힙니다. '
                        '문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Use H2 in the minimal STO-3G basis to compare RHF and FCI total energies and study orbital-energy '
                           'sums and electron correlation. Match electron number, symmetry, Hamiltonian and constant terms '
                           'when comparing DFT, HF and quantum solvers. A 21-page Korean study note with eight exercises, '
                           'worked answers and a glossary.',
        topics=['전자 에너지·핵 반발·총에너지', 'DFT·Kohn–Sham 궤도 합', 'RHF·전자 상관·FCI',
                'STO-3G 적분·전자수·스핀 대칭', '1큐비트 VQE·변분 상한·측정 오차',
                'Classiq 입력·상수항·고전 기준선·전체비용'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='최소 기저 수소 분자의 RHF와 FCI, 궤도 에너지 합과 총에너지를 비교한다. 전자수·대칭·해밀토니안과 '
              '상수항을 맞춰 DFT와 양자 솔버의 결과를 검증하고, 입력 명세와 전체 계산 비용을 살핀다.'),
    'L038': dict(
        short='전자 0.372개는 어디로 갔을까?',
        en='Where did 0.372 electrons go?',
        summary='HeH⁺의 밀도 행렬에 궤도 겹침을 반영해 전자 수를 복원하고, 고정핵 모형의 전자 적분을 Classiq 입력으로 옮깁니다.',
        summary_en='An overlap-weighted trace recovers the electron count in HeH⁺. Follow the clamped-nuclei integrals into Classiq input.',
        archive_summary='고정핵 HeH⁺에서 궤도 겹침을 포함해 전자 수를 복원하고, 기저를 바꿀 때 보존해야 할 에너지와 '
                        'Classiq에 넘길 전자 적분의 순서·계수를 확인합니다. 문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Recover the electron count of clamped-nuclei HeH⁺ with the orbital overlap, check energy invariance '
                           'under a basis change and track integral ordering and coefficients for Classiq input. '
                           'A 21-page Korean study note with eight exercises, worked answers and a glossary.',
        topics=['Born–Oppenheimer 근사·고정핵', 'HeH⁺·궤도 겹침·전자 수', '비직교 기저·직교화·투영',
                '전자 적분·기저 변환', '핵 반발·에너지 기준', 'Classiq 입력·적분 순서·계수'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='전자 수를 세는 데 궤도 겹침이 필요한 이유를 고정핵 HeH⁺로 확인한다. 기저 변환과 에너지 기준을 점검하고 '
              'Classiq 입력에 반영되는 적분 순서와 계수를 살핀다.'),
    'L039': dict(
        short='두 번째 준위는 왜 삼중항일까?',
        en='Why is the second level a triplet?',
        summary='고정핵 HeH⁺에서 네 행렬식으로 에너지 고유상태를 구하고, 총스핀으로 두 번째 준위가 삼중항임을 확인합니다.',
        summary_en='Build the fixed-nuclei HeH⁺ spectrum from four determinants and use total spin to identify the second level as a triplet.',
        archive_summary='고정핵 HeH⁺의 네 행렬식으로 에너지 고유상태를 구합니다. 총스핀으로 두 번째 준위의 삼중항과 '
                        '첫 들뜬 단일항을 구별합니다. 문제 8개와 해설·용어색인을 포함한 21쪽 한국어 독립 학습 노트입니다.',
        archive_summary_en='Build the fixed-nuclei HeH⁺ spectrum from four determinants. Use total spin to distinguish '
                           'the triplet at the second level from the first excited singlet. A 21-page Korean study note '
                           'with eight exercises, worked answers and a glossary.',
        topics=['제2양자화', '슬레이터 행렬식·반대칭화', '생성·소멸 연산자', 'HeH⁺·총스핀',
                '단일항·삼중항', '교환 적분·완전 배치 상호작용'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='고정핵 HeH⁺의 네 행렬식에서 에너지 고유상태를 구한다. 총스핀을 계산해 두 번째 준위의 삼중항과 '
              '첫 들뜬 단일항을 구별하며, 교환 적분과 같은 스핀 상태의 결합이 준위에 미치는 영향을 살핀다.'),
    'L040': dict(
        short='더 낮은 에너지가 왜 오답일까?',
        en='Why is the lower energy wrong?',
        summary='HeH⁺의 최저 에너지를 전자 수별로 비교하고, 알파·베타 전자가 하나씩인 네 준위를 두 큐비트에 남깁니다.',
        summary_en='Compare HeH⁺ energies by electron count and retain the four levels with one electron of each spin on two qubits.',
        archive_summary='고정핵 HeH⁺에서 요르단–비그너 변환으로 얻은 에너지를 전자 수별로 비교합니다. 두 스핀의 패리티를 고정해 '
                        '알파·베타 전자가 각 하나인 부분공간의 네 준위를 두 큐비트에 남깁니다. 21쪽 한국어 노트에 문제 8개와 해설을 담았습니다.',
        archive_summary_en='Use the Jordan–Wigner map to compare energies by electron count in fixed-nuclei HeH⁺. Fix the two spin parities '
                           'to retain the four levels for one alpha and one beta electron on two qubits. '
                           'A 21-page Korean study note with eight exercises and worked answers.',
        topics=['요르단–비그너 변환', '페르미온 점유와 패리티', '파울리 계수', 'HeH⁺·전자 수',
                '스핀 대칭 부분공간', '두 큐비트 축소'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='고정핵 HeH⁺의 페르미온 해밀토니안을 네 큐비트에 옮기고 전자 수별 최저 에너지를 비교한다. '
              '알파와 베타 전자의 패리티를 고정해 목표 부분공간의 네 에너지 준위를 두 큐비트에 남긴다.'),
    'L041': dict(
        short='어떤 두 궤도를 남길까?',
        en='Which two orbitals should we keep?',
        summary='LiH에서 코어를 동결하고 활성 궤도를 고릅니다. 같은 네 큐비트로 총에너지와 두 점 사이 에너지 차이의 오차를 비교합니다.',
        summary_en='Freeze the LiH core and choose an active space. On four qubits, compare errors in total energies and their difference.',
        archive_summary='LiH의 동결 코어와 활성 공간을 정해 FCI 기준과 비교합니다. 각 점의 총에너지 오차가 줄어도 두 점 사이의 에너지 차이가 덜 정확해질 수 있습니다.',
        archive_summary_en='Compare frozen-core active spaces for LiH with full configuration interaction. Better total energies can give a worse energy difference.',
        topics=['LiH', '활성 공간', '동결 코어', 'FCI'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='LiH의 동결 코어와 활성 공간을 정해 FCI 기준과 비교한다. 네 큐비트 모형에서 각 점의 총에너지 오차와 두 점 사이 에너지 차이의 오차를 살핀다.'),
    'L042': dict(
        short='바닥보다 낮은 에너지가 나왔다',
        en='Below the ground energy?',
        summary='수소 분자(H₂)의 VQE에서 유한 샷 추정값이 FCI 바닥 에너지보다 낮아지는 이유와 최저값 선택 편향을 살핍니다.',
        summary_en='In H₂ VQE, finite-shot estimates can fall below the FCI ground energy. See how selecting the lowest estimate adds bias.',
        archive_summary='같은 STO-3G 해밀토니안에서 정확한 변분 기댓값을 FCI와 비교합니다. 유한 샷과 최저값 선택이 에너지 추정에 미치는 영향을 고전 계산으로 확인합니다.',
        archive_summary_en='Compare exact variational expectations with FCI for the same STO-3G Hamiltonian. Classical calculations show how finite shots and minimum selection affect estimated energies.',
        topics=['H₂', 'VQE', 'FCI', '유한 샷', '선택 편향'],
        exercise_count=8, exercise_page=15, answer_page=16, glossary_page=17, reference_page=19,
        intro='수소 분자의 정확한 변분 기댓값을 FCI 바닥 에너지와 대조하고, 유한 샷과 최저값 선택이 에너지 추정에 미치는 영향을 살핀다.'),
    'L043': dict(
        short='짧은 회로의 숨은 비용',
        en='What does a shorter circuit cost?',
        summary='LiH에서 회로를 줄여도 다음 연산자를 고르는 비용이 남습니다.',
        summary_en='Shorter LiH circuits can still cost more to select.',
        archive_summary='LiH 두 거리에서 고정 회로와 ADAPT-VQE의 전체 평가 비용을 비교합니다.',
        archive_summary_en='Compare the total evaluation cost of fixed circuits and ADAPT-VQE for LiH at two distances.',
        topics=['LiH', 'UCC', 'ADAPT-VQE'],
        exercise_count=8, exercise_page=17, answer_page=18, glossary_page=19, reference_page=21,
        intro='LiH에서 결합 길이를 바꾸며 고정 회로와 ADAPT-VQE를 비교한다. 최종 회로 깊이와 후보를 고르는 비용을 함께 계산한다.'),
    'L044': dict(
        short='해리 곡선의 최저점은 왜 움직였을까?',
        en='Why did the minimum move?',
        summary='수소 분자의 결합 길이 15개에서 전자 상관과 탐색 오차를 비교합니다. 각도 5개를 시험하면 격자 최저점이 0.74 Å에서 0.80 Å로 옮겨가고, 17개에서는 0.74 Å로 돌아옵니다.',
        summary_en='Compare electron correlation and search error at 15 bond lengths in molecular hydrogen. A five-angle search shifts the grid minimum from 0.74 Å to 0.80 Å, and a 17-angle grid restores it.',
        archive_summary='수소 분자의 결합 길이 15개에서 전자 상관과 탐색 오차를 비교합니다. 각도 5개를 시험하면 격자 최저점이 0.74 Å에서 0.80 Å로 옮겨가고, 17개에서는 0.74 Å로 돌아옵니다.',
        archive_summary_en='Compare electron correlation and search error at 15 bond lengths in molecular hydrogen. A five-angle search shifts the grid minimum from 0.74 Å to 0.80 Å, and a 17-angle grid restores it.',
        topics=['H₂', 'FCI', '전자 상관', 'VQE'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='수소 분자의 결합 길이 15개에서 전자 상관과 탐색 오차를 비교합니다. 각도 5개를 시험하면 격자 최저점이 0.74 Å에서 0.80 Å로 옮겨가고, 17개에서는 0.74 Å로 돌아옵니다.',
    ),
    'L045': dict(
        short='에너지가 같으면 전자 밀도도 같을까?',
        en='Same energy, same electron density?',
        summary='수소 분자의 같은 에너지에서 서로 다른 전자 밀도와 쌍극자가 어떻게 가능한지 살핍니다. 하나의 관측량과 밀도행렬 전체에 필요한 샷 배분을 비교합니다.',
        summary_en='See how hydrogen states with the same energy can have different electron densities and dipoles. Compare shot allocations for one observable and for the full density matrix.',
        archive_summary='수소 분자의 같은 에너지에서 서로 다른 전자 밀도와 쌍극자가 어떻게 가능한지 살핍니다. 하나의 관측량과 밀도행렬 전체에 필요한 샷 배분을 비교합니다.',
        archive_summary_en='See how hydrogen states with the same energy can have different electron densities and dipoles. Compare shot allocations for one observable and for the full density matrix.',
        topics=['H₂', '1-RDM', 'Pauli', '측정 배분'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='수소 분자의 같은 에너지에서 서로 다른 전자 밀도와 쌍극자가 어떻게 가능한지 살핍니다. 하나의 관측량과 밀도행렬 전체에 필요한 샷 배분을 비교합니다.',
    ),
    'L046': dict(
        short='같은 오차, 다른 처방',
        en='Same error, different remedies',
        summary='같은 수소 분자의 바닥 에너지 오차도 표본에서 빠진 배치, 선별에서 버린 배치, 잘라낸 결합항에서 생길 수 있습니다. 대칭과 오차 예산으로 원인을 구별합니다.',
        summary_en='The same ground-energy error in molecular hydrogen can come from missed samples, discarded configurations or truncated couplings. Use symmetry and an error budget to diagnose the cause.',
        archive_summary='같은 수소 분자의 바닥 에너지 오차도 표본에서 빠진 배치, 선별에서 버린 배치, 잘라낸 결합항에서 생길 수 있습니다. 대칭과 오차 예산으로 원인을 구별합니다.',
        archive_summary_en='The same ground-energy error in molecular hydrogen can come from missed samples, discarded configurations or truncated couplings. Use symmetry and an error budget to diagnose the cause.',
        topics=['H₂', 'QSCI', '대칭', '오차 예산'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='같은 수소 분자의 바닥 에너지 오차도 표본에서 빠진 배치, 선별에서 버린 배치, 잘라낸 결합항에서 생길 수 있습니다. 대칭과 오차 예산으로 원인을 구별합니다.',
    ),
    'L047': dict(
        short='부분계에서 전체 에너지 구하기',
        en='From a fragment to the full energy',
        summary='LiH의 일부 전자를 두 큐비트로 계산하고, 환경 보정과 핵 반발을 더해 전체 에너지를 구합니다. 궤도 이동과 파울리 항 절단이 결과에 미치는 영향도 비교합니다.',
        summary_en='Solve a two-qubit fragment of LiH and restore its total energy with the environment correction and nuclear repulsion. Compare how orbital shifts and Pauli-term truncation change the result.',
        archive_summary='LiH의 일부 전자를 두 큐비트로 계산하고, 환경 보정과 핵 반발을 더해 전체 에너지를 구합니다. 궤도 이동과 파울리 항 절단이 결과에 미치는 영향도 비교합니다.',
        archive_summary_en='Solve a two-qubit fragment of LiH and restore its total energy with the environment correction and nuclear repulsion. Compare how orbital shifts and Pauli-term truncation change the result.',
        topics=['LiH', 'DFT–VQE', '투영 임베딩', '절단 오차'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='LiH의 일부 전자를 두 큐비트로 계산하고, 환경 보정과 핵 반발을 더해 전체 에너지를 구합니다. 궤도 이동과 파울리 항 절단이 결과에 미치는 영향도 비교합니다.',
    ),
    'L048': dict(
        short='한 비트를 더 쓰면 더 정확할까',
        en='Does one more bit help?',
        summary='LiH의 바닥 상태 에너지를 추정할 때 위상 비트를 하나 더 써도 허용 오차 안에 들어올 확률이 낮아질 수 있습니다. 초기 상태, 판독 격자, 반복 비용을 비교합니다.',
        summary_en='Adding a phase bit can lower the chance of estimating the LiH ground energy within tolerance. Compare the initial state, the readout grid and the cost of repeating the estimate.',
        archive_summary='LiH의 바닥 상태 에너지를 추정할 때 위상 비트를 하나 더 써도 허용 오차 안에 들어올 확률이 낮아질 수 있습니다. 초기 상태, 판독 격자, 반복 비용을 비교합니다.',
        archive_summary_en='Adding a phase bit can lower the chance of estimating the LiH ground energy within tolerance. Compare the initial state, the readout grid and the cost of repeating the estimate.',
        topics=['LiH', '양자 위상 추정', '초기 상태', '반복 비용'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='LiH의 바닥 상태 에너지를 추정할 때 위상 비트를 하나 더 써도 허용 오차 안에 들어올 확률이 낮아질 수 있습니다. 초기 상태, 판독 격자, 반복 비용을 비교합니다.',
    ),
    'L049': dict(
        short='상수 하나를 빼면 얼마나 절약할까',
        en='What does one constant cost?',
        summary='수소화 리튬의 에너지에서 알려진 상수항을 떼어 두면, 같은 1 mHa 눈금 오차 상한에서 위상 추정에 필요한 제어 워크가 8,191회에서 2,047회로 줄어듭니다. 회로 호출 수로 실행 시간을 추정하려면 어떤 가정이 더 필요한지 살펴봅니다.',
        summary_en='Setting aside a known constant in the lithium hydride Hamiltonian cuts the controlled walks from 8,191 to 2,047 at the same 1 mHa grid-error bound. The note follows the extra assumptions needed to turn that count into an estimate of runtime.',
        archive_summary='수소화 리튬의 에너지에서 알려진 상수항을 떼어 두면, 같은 1 mHa 눈금 오차 상한에서 위상 추정에 필요한 제어 워크가 8,191회에서 2,047회로 줄어듭니다. 회로 호출 수로 실행 시간을 추정하려면 어떤 가정이 더 필요한지 살펴봅니다.',
        archive_summary_en='Setting aside a known constant in the lithium hydride Hamiltonian cuts the controlled walks from 8,191 to 2,047 at the same 1 mHa grid-error bound. The note follows the extra assumptions needed to turn that count into an estimate of runtime.',
        topics=['LiH', '큐비트화', '양자 위상 추정', '자원 추정'],
        exercise_count=8,
        exercise_page=17,
        answer_page=18,
        glossary_page=19,
        reference_page=21,
        intro='수소화 리튬의 에너지에서 알려진 상수항을 떼어 두면, 같은 1 mHa 눈금 오차 상한에서 위상 추정에 필요한 제어 워크가 8,191회에서 2,047회로 줄어듭니다. 회로 호출 수로 실행 시간을 추정하려면 어떤 가정이 더 필요한지 살펴봅니다.',
    ),
}
REFERENCES = [
    ('Classiq, Quantum Application Engineer (accessed 5 November 2026).', 'https://www.classiq.io/positions/position-84_27e'),
    ('Classiq, Qmod Tutorial - Part I (accessed 5 November 2026).', 'https://docs.classiq.io/getting-started/classiq_tutorial/Qmod_tutorial_part1'),
    ('Classiq, Quantum Types (accessed 5 November 2026).', 'https://docs.classiq.io/qmod-reference/language-reference/quantum-types'),
    ('Classiq, Observe (accessed 5 November 2026).', 'https://docs.classiq.io/user-guide/execution/observe'),
    ('IBM Quantum Learning, Quantum information, Basics of Quantum Information: Single systems (accessed 5 November 2026).', 'https://quantum.cloud.ibm.com/learning/en/courses/basics-of-quantum-information/single-systems/quantum-information'),
    ('J. Watrous, The Theory of Quantum Information (Cambridge University Press, Cambridge, 2018).', 'https://cs.uwaterloo.ca/~watrous/TQI/'),
    ('J. Preskill, Lecture Notes for Ph219/CS219: Quantum Information, Chapter 2: Foundations I: States and Ensembles (July 2015).', 'https://www.preskill.caltech.edu/ph219/chap2_15.pdf'),
    ('A. M. Childs, Y. Su, M. C. Tran, N. Wiebe, and S. Zhu, Theory of Trotter error with commutator scaling, Phys. Rev. X 11, 011020 (2021).', 'https://doi.org/10.1103/PhysRevX.11.011020'),
]
CSS = '''*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#faf9f6;color:#20313c;font:17px/1.8 system-ui,-apple-system,sans-serif}header,main,footer{max-width:980px;margin:auto;padding:28px}header{padding-top:42px;border-bottom:1px solid #d9dedc}h1{font:700 clamp(29px,5vw,43px)/1.3 Georgia,serif;margin:16px 0}h2{font-size:25px;line-height:1.4;margin-top:0}h3{font-size:21px;line-height:1.5;margin:10px 0 16px;word-break:keep-all}a{color:#096e6b;text-underline-offset:3px}nav,.actions,.pdf-sections{display:flex;flex-wrap:wrap;gap:8px 12px}.eyebrow{color:#69776e;font-size:13px;letter-spacing:.06em}.meta,.pdf-sections{color:#5c6c70;font-size:14px}section{margin-bottom:38px;scroll-margin-top:24px}article{background:white;border:1px solid #d9dedc;padding:24px;margin:16px 0;border-radius:10px;scroll-margin-top:24px}.unit-summary{font-size:15px;line-height:1.75;color:#5c6c70;margin:0 0 12px}.actions a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;padding:2px 0;border:0;text-decoration:none;font-size:13px;font-weight:650}.actions .primary{color:#096e6b}.actions a:hover{text-decoration:underline;text-underline-offset:4px}.pdf-sections{margin-top:12px;gap:4px 20px}.pdf-sections a{display:inline-flex;align-items:center;min-height:44px}details{border-top:1px solid #d9dedc;padding-top:16px}summary{cursor:pointer;font-weight:650;min-height:44px}details p{font-size:14px;color:#5c6c70}ol.references{padding-left:24px;font-size:14px}.references li{padding:6px 0;overflow-wrap:anywhere}code{overflow-wrap:anywhere}footer{border-top:1px solid #d9dedc;font-size:14px}header p,article p,footer{word-break:keep-all;overflow-wrap:anywhere}@media(max-width:600px){body{font-size:16px}header,main,footer{padding:24px 18px}header{padding-top:28px}article{padding:18px}h2{font-size:23px}h3{font-size:20px}.actions{gap:0 16px}.actions a{font-size:13px;padding:2px 0}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}'''


def escape(value):
    return html.escape(str(value), quote=True)


def l020_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L020-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L020 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l021_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L021-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L021 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l021_review_scope(english=False):
    """Publish the frozen independent check scope, without running it in a build."""
    report = json.loads((ROOT / 'reports/l021-independent-classical-checks.json').read_text())
    count = report['check_groups']
    if report['failed'] or report['passed'] != count:
        raise ValueError('L021 independent checks are not a passing frozen record')
    maximum = report['maximum_dense_dimension']
    residual = format(report['maximum_identity_residual'], '.3g')
    tolerance = format(report['tolerance'], '.0e')
    if english:
        return f"<p>For L021, qae_l020_science reviewed all 22 educational pages, eight exercises and answers, 44 glossary concepts and six reference groups. It separately wrote and ran {count} deterministic Python standard-library conditions with matrices no larger than {maximum} by {maximum}; the maximum identity residual was {residual} against a {tolerance} tolerance. Its tiny theoretical distributions use two nominal trials per Pauli term, nine support rows per candidate and 81 two-candidate pairs; no shots or random draws were generated. The original author's 28-group program, two-Python-version comparison and further cross-check were not rerun. qae_l020_pdf checked privacy, preservation, prerequisite links and all 23 public pages for this L021 assignment. qae_heartbeat_consistency reviewed the introductions, unit records and links; root integrated publication. The received original PDF and ZIP matched the completed authoring files; the original ZIP is not republished. SDK import, model creation, synthesis, provider/QPU, physical or DFT calculations and human manuscript review were not performed. Finite examples do not establish general VQE convergence, measurement coverage or device performance. {l021_model_scope(english)}</p>"
    return f"<p>L021은 qae_l020_science가 원 교육22쪽·문제와 해설8개·용어44개·참고문헌6개를 읽고 표준 라이브러리로 별도 작성한 결정론적 고전 {count}조건을 검산했습니다. 최대{maximum}×{maximum}행렬에서 항등식의 최대 절대 잔차는{residual}로 허용오차{tolerance}보다 작았습니다. 작은 이론 확률분포는 Pauli 항별 명목 시행 수2·후보별 지지점9개·두 후보 쌍81개를 합산했으며 샷이나 난수를 생성하지 않았습니다. 원 작성자의28개 검사 묶음·두 Python 환경 대조·별도 교차 검산을 이번 재실행으로 표시하지 않습니다. qae_l020_pdf가 이번 L021 공개23쪽의 보존·정제·선수 링크·전체 조판을, qae_heartbeat_consistency가 한영 소개·등록·연결을 감수했고 root가 통합·게시를 맡았습니다. 수신한 원 PDF·ZIP은 완성 원본과 일치했으며 원 ZIP은 공개하지 않습니다. SDK import·모델 생성·합성·provider/QPU·실물·DFT 계산과 사람의 원고 감수는 수행하지 않았습니다. 유한 예제를 일반 VQE 수렴·측정 포함률·장치 성능의 검증으로 확대하지 않습니다. {l021_model_scope(english)}</p>"


def l022_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L022-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L022 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l022_review_scope(english=False):
    """Use the saved independent scope; compilation does not run calculations."""
    report = json.loads((ROOT / 'reports/l022-independent-classical-checks.json').read_text())
    count = report['check_groups']
    if report['failed'] or report['passed'] != count:
        raise ValueError('L022 independent checks are not a passing frozen record')
    maximum = report['maximum_dense_dimension']
    residual = format(report['maximum_identity_residual'], '.3g')
    tolerance = format(report['tolerance'], '.0e')
    if english:
        return f"<p>For L022, qae_l022_science reviewed the 21 educational pages, eight exercises and answers, 40 glossary terms and six reference groups. It separately wrote and ran {count} deterministic standard-library classical conditions, using dense matrices no larger than {maximum} by {maximum}; the maximum identity residual was {residual} against a {tolerance} tolerance. The original author's 26-group suite and two-Python-version comparison were not rerun. qae_l022_pdf checked the 22 public pages, privacy, preservation and prerequisite links; qae_poll_delta reviewed the source, introductions and publication metadata, and root integrated publication. The received PDF and ZIP matched the completed original files; the source ZIP is not republished. SDK, synthesis, provider simulation, QPU, industrial CFD, DFT and human manuscript review were not performed. These finite examples do not establish general HHL performance or an industrial CFD speedup. {l022_model_scope(english)}</p>"
    return f"<p>L022은 qae_l022_science가 원 교육21쪽·문제와 해설8개·용어40개·참고문헌6개를 검토하고 표준 라이브러리로 별도 작성한 결정론적 고전 {count}조건을 검산했습니다. 최대{maximum}×{maximum}행렬에서 항등식의 최대 절대 잔차는{residual}로 허용오차{tolerance}보다 작았습니다. 원 작성자의26개 검사 묶음·두 Python 환경 대조를 이번 재실행으로 표시하지 않습니다. qae_l022_pdf가 공개22쪽의 정제·보존·선수 링크·조판을, qae_poll_delta가 원문·한영 소개·발행 정보를 감수했고 root가 통합·게시를 맡았습니다. 수신 PDF·ZIP은 완성 원본과 일치했으며 원 ZIP은 공개하지 않습니다. SDK·합성·공급자 시뮬레이터·QPU·산업 CFD·DFT와 사람의 원고 감수는 수행하지 않았습니다. 유한 예제의 검산을 일반 HHL 성능이나 산업 CFD 속도 향상의 검증으로 확대하지 않습니다. {l022_model_scope(english)}</p>"


def l023_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L023-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L023 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l023_review_scope(english=False):
    """Read frozen exact-arithmetic results; never execute checks in compilation."""
    report = json.loads((ROOT / 'reports/l023-independent-classical-checks.json').read_text())
    count = report['check_groups']
    if report['failed'] or report['passed'] != count:
        raise ValueError('L023 independent checks are not a passing frozen record')
    if not report['exact_rational_checks'] or report['tolerance'] is not None or report['maximum_identity_residual'] != 0:
        raise ValueError('L023 disclosure requires the reviewed exact-arithmetic record')
    execution = report['execution_scope']
    labels = execution['full_binary_labels']
    assignments = execution['reduced_assignments']
    dimension = execution['LP_dimension']
    triples = execution['LP_active_triples']
    vertices = execution['LP_distinct_feasible_vertices']
    maximum = report['maximum_dense_dimension']
    if english:
        return f"<p>For L023, qae_l022_science reviewed the 21 educational pages, eight exercises and answers, 40 glossary terms and six reference groups. It separately wrote and ran {count} standard-library conditions using exact fractions.Fraction values and integers, with zero exact identity residual and no floating-point tolerance. The finite enumeration covers {labels} original binary labels and {assignments} reduced assignments; the {dimension}-variable LP uses {triples} active-constraint triples and {vertices} feasible vertices, with Cramer determinants no larger than {maximum} by {maximum}. The original author's 26-group suite and two-Python-version comparison were not rerun. qae_l022_pdf is responsible for the public edition's privacy, preservation, prerequisite links and full-page layout. qae_poll_delta reviewed the source and introductions and prepared the index and bundle code; root is responsible for separate code review, registration and publication integration. Original manuscripts and ZIPs are not republished. No Pyomo/Classiq import, external solver, model creation, synthesis, provider simulation, QPU, industrial optimization, DFT or human manuscript review was performed. These constructed finite cases do not establish general optimization performance or an industrial speedup. {l023_model_scope(english)}</p>"
    return f"<p>L023은 qae_l022_science가 원 교육21쪽·문제와 해설8개·용어40개·참고문헌6개를 검토하고 표준 라이브러리로 별도 작성한{count}조건을 정확한 fractions.Fraction 유리수와 정수로 검산했습니다. 항등식의 정확 잔차는0이며 부동소수점 허용오차를 적용하지 않았습니다. 원시 이진 문자열{labels}개·축약 배정{assignments}개를 열거했고, {dimension}변수 LP의 활성 제약 조합{triples}개와 가능 정점{vertices}개를 최대{maximum}×{maximum} Cramer 행렬식으로 대조했습니다. 원 작성자의26개 검사 묶음·두 Python 환경 대조를 이번 재실행으로 표시하지 않습니다. qae_l022_pdf가 공개판 정제·보존·선수 링크·전체 조판 검수를, qae_poll_delta가 원문·한영 소개 감수와 입구·bundle 코드 작성을 맡고 root가 코드의 별도 검토와 등록·발행 통합을 담당합니다. 원고·ZIP은 공개하지 않습니다. Pyomo/Classiq import·외부 솔버·모델 생성·합성·공급자 시뮬레이터·QPU·산업 최적화·DFT와 사람의 원고 감수는 수행하지 않았습니다. 작성자 구성 유한 모형의 검산을 일반 최적화 성능이나 산업 속도 향상의 검증으로 확대하지 않습니다. {l023_model_scope(english)}</p>"


def l024_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L024-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L024 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l024_review_scope(english=False):
    """Use the recorded classical checks and the frozen archival disclosure."""
    report = json.loads((ROOT / 'reports/l024-independent-classical-checks.json').read_text())
    count = report['check_groups']
    if type(count) is not int or count < 1 or report['failed'] or report['passed'] != count:
        raise ValueError('L024 independent checks are not a passing frozen record')
    if not report['exact_rational_checks'] or report['tolerance'] is not None or str(report['maximum_identity_residual']) != '0':
        raise ValueError('L024 disclosure requires the reviewed exact-arithmetic record')
    if english:
        return (f"<p>qae_l024_science reviewed the 21 educational pages, eight exercises and answers, 40 glossary terms and six reference groups. "
                f"It separately wrote and ran {count} standard-library checks with exact rational and integer arithmetic. "
                f"The finite checks cover eight original assignments and all 16 encoded states, the penalty threshold, auxiliary products, controlled-phase interference and rounding. "
                f"The original author’s 26-group suite and two-Python-version comparison have their own validation record. "
                f"qae_l024_pdf prepared the public PDF and checked all 22 pages and the prerequisite links. "
                f"qae_l024_bundle prepared the Korean and English introductions and the lecture index. Root integrated registration and publication. "
                f"The archival runs were classical calculations. SDK execution, synthesis, provider simulation, QPU, industrial optimization, "
                f"DFT and human manuscript review were outside their scope. {l024_model_scope(english)}</p>")
    return (f"<p>qae_l024_science는 원 교육 21쪽과 문제·해설 8개, 용어 40개, 참고문헌 6개를 검토했습니다. "
            f"표준 라이브러리로 별도 작성한 {count}개 조건은 정확 유리수와 정수로 계산했습니다. "
            f"원 배정 8개와 인코딩 상태 16개를 대조하고, 벌점 임계값·보조 곱·제어 위상 간섭과 계수 반올림을 확인했습니다. "
            f"원 작성자의 26개 검사 묶음과 두 Python 환경 대조는 원판 검증 기록에 해당합니다. "
            f"qae_l024_pdf는 공개판을 제작하고 22쪽 전체와 선수 링크를 검수했습니다. "
            f"qae_l024_bundle은 한영 소개와 회차 선택 화면을 준비했고 root가 등록과 발행을 통합했습니다. "
            f"이번에 실행한 것은 고전 검산입니다. SDK·합성·공급자 시뮬레이터·QPU·산업 최적화·DFT와 사람의 원고 감수는 수행하지 않았습니다. "
            f"{l024_model_scope(english)}</p>")


def l025_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L025-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L025 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l025_review_scope(english=False):
    report = json.loads((ROOT / 'reports/l025-independent-classical-checks.json').read_text())
    count = report['checks_total']
    residual = report['maximum_absolute_residual']
    tolerance = report['tolerance']
    if (report['unit'] != 'L025' or type(count) is not int or count < 1 or report['checks_passed'] != count
            or not 0 <= residual < tolerance or report['sdk_executed'] or report['qpu_executed']
            or report['shots_drawn'] != 0 or report['producer_validation_suite_rerun']):
        raise ValueError('L025 disclosure requires passing independent classical checks')
    if english:
        return ("<p>A separate text review checked the eight exercise and answer pairs, the notation, and the match between both diagrams and their sources. "
                f"The archive’s independent Python standard-library calculation passed all {count} checks. "
                f"It compares ideal-statevector and analytic results for a single edge, triangle, path and square. "
                f"The largest absolute residual was {residual:.2g}, with a tolerance of {tolerance:.0e}. "
                "The original author’s 25 check groups and the comparison across two Python versions are recorded separately. "
                "Classiq SDK use, synthesis, provider simulation, shots, QPU use and practical optimization were outside this calculation. "
                f"{l025_model_scope(english)}</p>")
    return ("<p>별도 텍스트 감수에서 문제와 해설 8쌍, 수식 표기, 그림 두 점과 각각의 출처가 일치하는지 확인했습니다. "
            f"이번 아카이빙의 독립 계산에서는 Python 표준 라이브러리로 {count}개 조건을 확인했습니다. "
            "단일 간선과 삼각형, 경로, 정사각형에서 이상적 상태벡터와 해석식의 결과를 대조했습니다. "
            f"최대 절대 잔차는 {residual:.2g}, 허용오차는 {tolerance:.0e}였습니다. "
            "원 작성자의 25개 검사 묶음과 두 Python 환경 대조는 별도 기록입니다. "
            "SDK·합성·공급자 시뮬레이터·샷·QPU·실제 고객 최적화는 이번 계산 범위에 포함되지 않습니다. "
            f"{l025_model_scope(english)}</p>")


def l026_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L026-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L026 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l026_review_scope(english=False):
    report = json.loads((ROOT / 'reports/l026-independent-classical-checks.json').read_text())
    count = report['checks_total']
    residual = report['maximum_absolute_residual']
    tolerance = report['tolerance']
    if (report['unit'] != 'L026' or count != 75 or report['checks_passed'] != count
            or not 0 <= residual < tolerance or report['sdk_executed'] or report['qpu_executed']
            or report['shots_drawn'] != 0 or report['producer_validation_suite_rerun']):
        raise ValueError('L026 disclosure requires passing independent classical checks')
    if english:
        return ("<p>A separate text review checked eight exercise and answer pairs, 47 glossary entries and both diagrams against their sources. "
                f"Independent calculations with the Python standard library passed all {count} checks. The largest absolute residual was {residual:.2g}, with a tolerance of {tolerance:.0e}. "
                "In the three-state example, the exponential of the summed mixer Hamiltonian and the ordered product of pair exchanges both preserve feasibility. At the same angles, their probabilities of finding the optimum are approximately 100% and 55%, respectively. "
                "The original author’s 25 check groups and comparison across two Python environments are documented separately. Classiq examples were reviewed statically. The independent calculation used no SDK, synthesis, provider simulation, QPU or actual shots. "
                f"{l026_model_scope(english)}</p>")
    return ("<p>별도 텍스트 감수에서 문제와 해설 8쌍, 용어 47개, 두 그림과 각각의 원본을 확인했습니다. "
            f"독립 계산에서는 Python 표준 라이브러리로 {count}개 조건을 검산했습니다. 최대 절대 잔차는 {residual:.2g}, 허용오차는 {tolerance:.0e}였습니다. "
            "세 상태 예제에서 합의 지수와 순서대로 적용한 쌍 교환은 모두 제약을 보존합니다. 같은 각도에서 최적해를 얻을 확률은 각각 약 100%와 55%입니다. "
            "원 작성자의 25개 검사 묶음과 두 Python 환경의 대조는 별도 기록입니다. Classiq 예제는 정적으로 대조했습니다. 독립 계산에 SDK·합성·공급자 시뮬레이터·QPU·실제 샷을 사용하지 않았습니다. "
            f"{l026_model_scope(english)}</p>")


def l027_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L027-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L027 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l027_review_scope(english=False):
    report = json.loads((ROOT / 'reports/l027-independent-classical-checks.json').read_text())
    summary, scope = report['summary'], report['scope']
    count = summary['total']
    residual = summary['maximum_identity_residual']
    tolerance = summary['identity_tolerance']
    if (report['status'] != 'PASS' or count != 30 or summary['passed'] != count or summary['failed'] != 0
            or not 0 <= residual < tolerance or scope['fresh_random_draws'] != 0
            or scope['new_synthetic_shots'] != 0 or scope['SDK_provider_QPU_runs'] != 0
            or scope['producer_code_import_or_execution'] is not False):
        raise ValueError('L027 disclosure requires passing independent classical checks')
    if english:
        return ("<p>A separate text review checked the eight exercise and answer pairs and the two diagrams against their sources. "
                f"An independent Python calculation passed all {count} checks with a maximum absolute residual of {residual:.2g} and a tolerance of {tolerance:.0e}. "
                "It recomputed four-bit probabilities with a Walsh–Hadamard transform and checked the archived count summaries, Wilson intervals and the calculated run count to reach a target success probability. The published input contains numerical data for these checks. "
                "The original author recorded 25 check groups and 24,576 classical synthetic draws for one execution of the 12-seed study. A portability run reused the same seeds. The independent calculation used the archived counts and drew no new samples. It used no Classiq SDK, synthesis, provider execution or QPU. "
                f"{l027_model_scope(english)}</p>")
    return ("<p>별도 텍스트 감수에서 문제와 해설 8쌍, 두 그림과 그 원본을 대조했습니다. "
            f"이번 독립 계산에서는 Python으로 {count}개 조건을 검산했습니다. 최대 절대 잔차는 {residual:.2g}, 허용오차는 {tolerance:.0e}였습니다. "
            "Walsh–Hadamard 변환으로 네 비트의 확률을 구하고, 보존된 횟수의 집계와 Wilson 구간, 목표 성공 확률에 필요한 반복 횟수를 다시 확인했습니다. 공개 입력에는 이 검산에 필요한 수치가 들어 있습니다. "
            "원 작성자는 25개 검사 묶음을 기록했고 시드 12개를 사용한 주 실행 한 번에서 고전 합성 샷 24,576개를 생성했습니다. 환경 대조에서도 같은 시드를 사용했습니다. 이번에는 보존된 횟수를 검산했고 새 표본을 뽑지 않았습니다. Classiq SDK를 사용하거나 회로 합성, 공급자 서비스, QPU를 실행한 결과는 아닙니다. "
            f"{l027_model_scope(english)}</p>")


def l028_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L028-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L028 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l028_review_scope(english=False):
    report = json.loads((ROOT / 'reports/l028-independent-classical-checks.json').read_text())
    count = report['checks_total']
    if (report['unit'] != 'L028' or report['status'] != 'PASS' or count != 32 or report['checks_passed'] != count
            or report['maximum_absolute_residual'] != 0 or report['tolerance'] != 0
            or report['sdk_executed'] or report['qpu_executed'] or report['shots_drawn'] != 0
            or report['producer_validation_suite_rerun']):
        raise ValueError('L028 disclosure requires passing independent exact classical checks')
    if english:
        return (f"<p>Independent Python calculations passed all {count} checks with exact integers and fractions. The tolerance and residual were both zero. "
                "The calculation enumerated 384 original candidate plans and 32 reduced decisions. Both yielded 14 feasible plans. It also evaluated all 1,024 assignments to the 10 binary variables, and checked the inventory dynamic program and an independent 10-node minimum-cost flow calculation. "
                "The optimal cost was 9 with inventory carried between periods and 14 with zero inventory between periods. The original author's 26 check groups and the replay in a second Python environment are recorded separately. "
                "The independent run constructed no quantum states and used no random draws, external solver, Classiq SDK, QAOA or QPU. "
                f"{l028_model_scope(english)}</p>")
    return (f"<p>독립 Python 계산은 정확한 정수와 유리수로 {count}개 조건을 검산했습니다. 허용오차와 잔차는 모두 0이었습니다. "
            "원래 계획 후보 384개와 축소 결정 32개를 열거해 두 경우 모두에서 허용 계획 14개를 얻었습니다. 이진 변수 10개의 배정 1,024개를 전수 계산하고 재고 동적 계획법과 10노드 최소 비용 흐름의 결과를 대조했습니다. "
            "기간 사이에 재고를 보관할 수 있을 때 최적비용은 9, 중간 재고가 0이어야 할 때는 14였습니다. 원 작성자의 검사 26개와 다른 Python 환경에서의 대조는 원판에서 확인할 수 있습니다. "
            "독립 계산에서는 양자 상태를 만들거나 난수 표본을 생성하지 않았습니다. 외부 솔버·Classiq SDK·QAOA·QPU를 실행하지 않았습니다. "
            f"{l028_model_scope(english)}</p>")


def l029_model_scope(english=False):
    """Read the fixed original and archival records; never infer build-time settings."""
    parts = []
    for label, name in [('Original authoring' if english else '원 작성', 'source-author'),
                        ('Archival work' if english else '이번 아카이빙', 'archive')]:
        record = json.loads((ROOT / 'artifacts' / ('ai-model-provenance-L029-' + name + '.json')).read_text())
        roles = record.get('roles', [])
        if not roles or any(row.get('evidence_kind') != 'turn_context' for row in roles):
            raise ValueError('L029 requires the reviewed original and archival turn-context records')
        rows = [row['role'] + ': ' + row['model_id'] + ' / ' + row['reasoning_effort'] for row in roles]
        parts.append(label + ': ' + '; '.join(rows))
    return escape(' '.join(parts))


def l029_review_scope(english=False):
    report = json.loads((ROOT / 'reports/l029-independent-classical-checks.json').read_text())
    count = report['checks_total']
    if (report['unit'] != 'L029' or report['status'] != 'PASS' or count != 33 or report['checks_passed'] != count
            or report['maximum_absolute_residual'] != 0 or report['tolerance'] != 0
            or report['sdk_executed'] or report['qpu_executed'] or report['shots_drawn'] != 0
            or report['producer_validation_suite_rerun']):
        raise ValueError('L029 disclosure requires passing independent exact classical checks')
    if english:
        return (f"<p>Independent Python calculations passed all {count} checks in exact integer and rational arithmetic with zero tolerance and zero residual. "
                "Sixteen of the 48 labeled plans satisfied the route and loading constraints. The feasible minimum cost was 20. The route-duration test raised the relaxed lower bound from 12 to 20. "
                "The calculation also checked all 64 strings for the six decision bits. Presolving the same instance fixed every bit. "
                "The original author's 26 check groups and the reported Python environment comparison are documented separately. The independent run used no quantum statevector, random draws, external solver, Classiq SDK, QAOA or QPU. "
                f"{l029_model_scope(english)}</p>")
    return (f"<p>독립 Python 계산은 정수와 유리수로 {count}개 조건을 검산했습니다. 허용오차와 잔차는 모두 0이었습니다. "
            "차량과 방문·상차 순서를 구분한 계획 48개 중 16개가 조건을 만족했습니다. 최적비용은 20이었고, 경로 시간 검사를 적용하자 완화 문제의 하한도 12에서 20으로 올라갔습니다. "
            "이진 변수 여섯 개의 배정 64개를 전수 계산했습니다. 같은 예제를 고전적으로 사전 단순화하면 이진 변수 값이 모두 결정됩니다. "
            "원 작성자의 26개 검사와 Python 환경 대조는 별도로 기록했습니다. 독립 계산에서는 양자 상태벡터를 만들거나 난수 표본을 생성하지 않았습니다. 외부 솔버·Classiq SDK·QAOA·QPU를 실행하지 않았습니다. "
            f"{l029_model_scope(english)}</p>")


def translated_unit_card(unit, english=False):
    prefix = '../' if english else ''
    editions = {'ko': unit, **{row['language']: row for row in unit['translations']}}
    selected = editions['en' if english else 'ko']
    rows = []
    for code in (('en', 'ko') if english else ('ko', 'en')):
        edition = editions[code]
        reader = ('../../reader/' if english else '../reader/') + '?id=' + edition['archive_id']
        if code == 'en':
            reader += '&lang=en'
        pdf = escape(prefix + edition['pdf'])
        label = 'English' if code == 'en' else '한국어'
        read = 'Read in English' if code == 'en' else '한국어로 읽기'
        pages = f"{edition['public_pages']} pages" if english else f"{edition['public_pages']}쪽"
        rows.append(f'''<div class="actions" role="group" aria-label="{label} PDF">
    <a class="primary" href="{escape(reader)}" lang="{code}">{read}</a>
    <a href="{pdf}" lang="{code}" aria-label="{label} PDF">PDF ↗</a>
    <a href="{pdf}" download aria-label="{label} {'Download' if english else '다운로드'}">{'Download' if english else '다운로드'} ↓</a>
    <span class="meta">{pages}</span></div>''')
    pdf = escape(prefix + selected['pdf'])
    sections = ''.join(f'<a href="{pdf}#page={selected[key]}">{label}</a>' for label, key in (
        (f"{unit['exercises']} exercises" if english else f"문제 {unit['exercises']}개", 'exercise_pdf_page'),
        ('Worked answers' if english else '해설', 'answer_pdf_page'),
        ('Glossary' if english else '용어색인', 'glossary_pdf_page')))
    return f'''<article id="unit-{unit['id'].lower()}">
  <p class="eyebrow">{unit['id']} · <time datetime="{unit['date']}">{unit['date']}</time> · 한국어 / English</p>
  <h3>{escape(unit['title_en'] if english else unit['title'])}</h3>
  <p class="unit-summary">{escape(unit['summary_en' if english else 'summary'])}</p>
  {''.join(rows)}
  <div class="pdf-sections">{sections}</div>
</article>'''


def unit_card(unit, english=False):
    if unit.get('translations'):
        return translated_unit_card(unit, english)
    prefix = '../' if english else ''
    reader = '../../reader/' if english else '../reader/'
    reader += '?id=' + unit['archive_id'] + ('&amp;lang=en' if english else '')
    pdf = prefix + unit['pdf']
    title = unit['title_en'] if english else unit['title']
    page_label = f"{unit['public_pages']} pages · Korean" if english else f"PDF {unit['public_pages']}쪽 · 한국어"
    actions = (
        ('Read &amp; annotate' if english else '필기하며 읽기', reader, 'primary', ''),
        ('Open PDF' if english else 'PDF 열기', pdf, '', ''),
        ('Download' if english else '다운로드', pdf, '', ' download'),
    )
    buttons = ''.join(f'<a class="{css}" href="{href}"{attr}>{label}</a>' for label, href, css, attr in actions)
    section_links = (
        (f"{unit['exercises']} exercises" if english else f"문제 {unit['exercises']}개", unit['exercise_pdf_page']),
        ('Worked answers' if english else '해설', unit['answer_pdf_page']),
        ('Glossary' if english else '용어색인', unit['glossary_pdf_page']),
    )
    sections = ''.join(f'<a href="{pdf}#page={page}">{label}</a>' for label, page in section_links)
    return f'''<article id="unit-{unit['id'].lower()}">
  <p class="eyebrow">{unit['id']} · <time datetime="{unit['date']}">{unit['date']}</time> · {page_label}</p>
  <h3>{escape(title)}</h3>
  <p class="unit-summary">{escape(unit['summary_en' if english else 'summary'])}</p>
  <div class="actions">{buttons}</div>
  <div class="pdf-sections">{sections}</div>
</article>'''


def course_page(units, english=False):
    language = 'en' if english else 'ko'
    prefix = '../' if english else ''
    home = '../../en/' if english else '../'
    alternate = '../' if english else 'en/'
    title = EN_TITLE if english else TITLE
    summary = EN_SUMMARY if english else SUMMARY
    latest = units[-1]['id']
    total_pages = sum(unit['public_pages'] for unit in units)
    original_pages = sum(unit['original_pages'] for unit in units)
    canonical = BASE + 'lectures/classiq-qae-onboarding/' + ('en/' if english else '')
    refs = ''.join(f'<li id="ref-{i}"><a href="{escape(url)}">{escape(text)}</a></li>' for i, (text, url) in enumerate(REFERENCES, 1))
    metadata = (f'<link rel="canonical" href="{canonical}"><meta property="og:title" content="{title}">'
                f'<meta property="og:description" content="{summary}"><meta property="og:url" content="{canonical}">') if english else ''
    if english:
        guide = ('Agentic Tech Review Letters (ATRL) independently developed this course for the Quantum Application Engineer (QAE) role. '
                 f'Read L001 through {latest} in order. Each PDF includes the derivations, exercises, worked answers and a glossary. '
                 'L034 is available in Korean and English. The <a href="../../classiq-talk-series/">Classiq webinar notes</a> form a separate series.')
        scope = f'''<p>The Korean editions preserve {original_pages} original educational pages and add one disclosure page per unit, giving {total_pages} pages. Personalized context and file-launch actions were removed. Earlier editions are preserved separately.</p>
<p>On 29 December 2026, ATRL shortened the authorship note. The lesson content, page numbers and scope of verification remain unchanged.</p>
<p>The original source ZIPs for L001–L003 were not retrieved. L004–L022 have local authoring records, which are not republished in this bundle. The original validation suites, including L004's 50, L005's 57, L006's 46, L007's 48, L008's 27, L009's 25, L010's 29, L011's 31, L012's 32, L013's 29, L014's 30, L015's 25, L016's 25, L017's 26, L018's 27, L019's 26, L020's 27, L021's 28 and L022's 26 checks and the generation of L015's 12,288 and L017's 3,072 synthetic samples, were not independently rerun for these archive updates. The supplementary script checks 20 finite-matrix conditions from L001–L003 using the Python standard library, with a Frobenius-norm Trotter comparison. No Classiq SDK, synthesis, QPU or molecular/DFT experiment was run.</p>
<p>Responsible editor: Hyun-Jung Kim. AI assistance: OpenAI Codex. Agent public_pdf_qa/auth_audit prepared L001–L003 and their partial recalculation. Agents qae_l004_public, qae_l005_public, qae_l006_public, qae_l007_public, qae_l008_public, qae_l009_public, qae_l010_public, qae_l011_public, qae_l012_public, qae_l013_public, qae_l014_public, qae_l015_public, l016_pdf, l017_pdf and l018_pdf checked the respective public editions for privacy, preservation, links and full-page rendering. Agent qae_l005_science separately reviewed L005’s central statistical derivations and selected numerical values. Agent qae_l006_science reviewed L006’s variational, optimization and selection-bias arguments and selected classical calculations. Agent qae_l007_science reviewed L007’s oracle, Grover and total-cost arguments and selected classical calculations. Agent qae_l008_science reviewed L008’s Bell-state and output-check arguments, selected classical calculations and current official SDK documentation. Agent qae_l009_science reviewed L009’s data types, number representations and error budgets, selected exact classical calculations and current official documentation. Agent qae_l010_science reviewed L010’s reversible arithmetic, uncomputation, comparison and precision arguments, selected classical calculations and current official documentation. Agent qae_l011_science reviewed L011’s coherent control, phase, inverse order and workspace-cleanup arguments, selected classical calculations and current official documentation. Agent qae_l012_science reviewed L012’s state preparation, amplitudes, mixed states and error-budget arguments, selected classical calculations and current official documentation. For L013, the same agent reviewed function composition, input/output contracts, selected classical calculations and versioned official application examples. Agent qae_l014_science reviewed L014’s synthesis, constraints and logical-resource arguments, selected classical calculations and current official documentation; root integrated publication. Agent qae_l015_science reviewed L015’s ideal-state, noise, finite-shot and reproducibility arguments, selected independent classical calculations and current official documentation. The L015 v1.1 reading-map correction is preserved. L016 covers oracles, amplification, iteration counts and costs; L017 covers amplitude estimation (AE/IQAE), confidence intervals and total cost. L018 covers the quantum Fourier transform, phase estimation and energy recovery. L019 covers Hamiltonian time evolution, product-formula error and energy expectation. L020 covers block encoding, LCU and qubitization. L021 covers VQE optimization, gradients and validation. L022 covers HHL solution states and Poisson linear systems. Agent l016_science reviewed L016’s mathematical arguments and selected independent classical calculations and official sources; l016_pdf checked the public PDF, and root integrated publication. Agent l017_science reviewed all L017 educational pages, problems and references, checked33 independently written standard-library conditions and selected primary papers, current official IQAE documentation and SDK1.37.0 source declarations. These checks distinguish coverage, target width, adaptive IQAE guarantees and the static SDK contract; no original-suite or SDK execution is claimed. Agent l017_pdf checked the public PDF, and root integrated publication. Agent l018_science reviewed all L018 educational pages, eight problems and six reference groups, and checked38 independently written standard-library conditions with matrices up to8 by8, a joint vector of16 amplitudes and a streaming512-point probability calculation. Selected primary-paper sections and current official QFT/QPE documentation and declarations were compared. Agent l018_pdf checked privacy, preservation, links and every public page, and root integrated publication. The original27-check suite, SDK, backend, QPU and physical experiments were not run for this update. The qae_course_index agent simplified this index on 6 November 2026. Exact original model and agent identifiers for L001–L018 were not retained. The checks reported here do not include human review of the manuscripts.</p>
<p>For L019, qae_l019_science reviewed all 20 educational pages, eight exercises and answers, 45 glossary entries and six references. It independently wrote and ran 40 Python standard-library checks with matrices no larger than 4 by 4; the maximum absolute matrix-element residual of the checked identities was 2.53e-14 against a 1e-12 tolerance. The original 26-check suite, its cross-environment comparison and quaternion checks were not rerun. qae_l019_pdf checked privacy, preserved educational content, prerequisite links and all 21 public pages. qae_1128_archive_audit independently checked the Korean and English introductions, unit identities, PDF hashes and annotation links; root integrated publication. No SDK import, model creation, synthesis, backend or provider-simulator execution, QPU, new random shots, DFT/physical-property calculation or human manuscript review was performed. Preserved original-thread records separately confirm L019 authoring as gpt-6.1-sol with ultra reasoning; this is a retrospective verification. The stored L019 archive record identifies editing, independent-review, pdf-production, publication-audit, scientific-review and source-review as gpt-6.1-sol with ultra reasoning, distinct from the original authoring role.</p>
<p>For L020, qae_l020_science read all 22 educational pages, eight exercises and answers, 44 glossary concepts and six reference groups. It independently wrote and ran 64 Python standard-library check groups with matrices no larger than 8 by 8; the maximum identity/vector residual was 1.78e-15 against a 1e-12 tolerance. The original 27-group suite, two-Python-version comparison and Fraction Chebyshev/spectral check were not rerun. qae_l020_pdf checked privacy, preservation, prerequisite links and all 23 public pages. qae_heartbeat_consistency independently checked the introductions, unit records and publication links; root integrated publication. SDK import, model creation, synthesis, backend, QPU, random shots, physical/DFT calculations and human manuscript review were not performed. Finite examples do not provide an all-input interval certificate. {l020_model_scope(english)}</p>
{l021_review_scope(english)}
{l022_review_scope(english)}
{l023_review_scope(english)}
{l024_review_scope(english)}
{l025_review_scope(english)}
{l026_review_scope(english)}
{l027_review_scope(english)}
{l028_review_scope(english)}
{l029_review_scope(english)}
<p>{'L030 connects scenario costs and delivery constraints to the client’s acceptance criteria. The supplementary code and results state the scope of the separate classical checks.' if english else 'L030은 시나리오별 비용과 납기 조건을 고객 수용 기준에 연결합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L031 uses a synthetic two-period market to compare replication, the exact option price and classical Monte Carlo. The accompanying code and results describe the separate checks.' if english else 'L031은 가상의 두 기간 시장에서 복제 비용으로 구한 옵션 가격을 고전 Monte Carlo 추정값과 대조합니다. 별도 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L032 uses a four-state payoff model to work through payoff encoding, amplitude estimation and conversion back to monetary units. The supplementary code and results describe the separate checks.' if english else 'L032는 네 상태의 지급액 모형에서 지급액 인코딩과 진폭 추정을 거쳐 원래 금액을 복원하는 과정을 다룹니다. 별도 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L033 derives a European call price in a lognormal model and follows truncation, probability-table normalization and recovery of a monetary value from a success probability. The supplementary code and results describe the separate classical checks.' if english else 'L033은 로그정규 모형의 유럽형 콜 가격을 유도하고, 분포 절단·확률표 정규화·진폭 추정 확률의 금액 복원을 살핍니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L034 is available in Korean and English. It uses four synthetic loss scenarios to explain the VaR cutoff, partial probability mass in Expected Shortfall and monetary error budgets. The supplementary code and results describe the separate classical checks.' if english else 'L034는 한국어·영어 PDF를 제공합니다. 네 가지 교육용 손실 시나리오로 VaR의 경계와 기대초과손실에 포함되는 확률질량, 금액 오차 예산을 설명합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L035 uses a synthetic three-asset portfolio to distinguish an equality-constrained linear solve from optimization with a ban on short selling. It follows the recovery of signed weights from an HHL solution state. The supplementary code and results describe the separate classical checks. This course archive provides the Korean PDF for L035.' if english else 'L035는 세 자산의 교육용 모형에서 등식 제약의 선형계와 공매도 금지 최적화를 구별하고, HHL 상태에서 부호 있는 비중을 복원하는 과정을 살핍니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L035는 한국어 PDF입니다.'}</p>
<p>{'L036 separates integer-order selection, loss probabilities and pricing in a synthetic finance case. The original PDF includes a classical Python state-vector illustration; the supplementary code and results document the separate classical checks. This course archive provides the Korean PDF for L036.' if english else 'L036은 가상 금융 사례의 정수 주문 선택·손실 확률·가격 계산을 각각의 요구에 맞춰 다룹니다. 원판은 Python의 고전 상태벡터 모사를 포함하며, 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L036은 한국어 PDF입니다.'}</p>
<p>{'L037 compares orbital and total energies, RHF and FCI in a fixed-basis H2 model, then checks energy references in selected DFT and Classiq examples. The supplementary code and results describe the separate classical checks. This course archive provides the Korean PDF for L037.' if english else 'L037은 고정 기저의 수소 분자에서 궤도·총에너지와 RHF·FCI를 비교하고, 선택한 DFT·Classiq 예제의 에너지 기준을 대조합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L037은 한국어 PDF입니다.'}</p>
<p>{'L038 recovers the electron count of clamped-nuclei HeH⁺ with orbital overlap and checks the transformation and ordering of the integrals passed to Classiq. The separate classical checks use numerical examples from the lecture. The archive provides the Korean PDF.' if english else 'L038은 고정핵 HeH⁺의 밀도 행렬에 궤도 겹침을 반영해 전자 수를 복원하고, Classiq에 넘길 적분의 기저 변환과 순서를 살핍니다. 별도 고전 검산은 강의의 수치 예제에 적용했습니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L039 builds the energy spectrum of fixed-nuclei HeH⁺ from four determinants. Total spin distinguishes the triplet at the second level from the first excited singlet. The archive provides the Korean PDF.' if english else 'L039는 고정핵 HeH⁺의 네 행렬식으로 에너지 준위를 구합니다. 총스핀을 계산해 두 번째 준위의 삼중항과 첫 들뜬 단일항을 구별합니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L040 uses the Jordan–Wigner map to compare the lowest energies by electron count. Fixing the two spin parities retains the four levels for one alpha and one beta electron on two qubits. The archive provides the Korean PDF.' if english else 'L040은 요르단–비그너 변환으로 전자 수별 최저 에너지를 비교합니다. 알파와 베타 전자의 패리티를 고정해 전자가 각각 하나인 부분공간의 네 준위를 두 큐비트에 남깁니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L041 uses a frozen-core LiH model to compare active spaces at the same qubit count. It follows the errors in total energies and in the difference between two bond lengths.' if english else 'L041은 동결 코어를 둔 LiH 모형에서 큐비트 수가 같은 활성 공간을 비교합니다. 각 점의 총에너지와 두 핵간 거리에서 얻은 에너지 차이의 오차를 살핍니다.'}</p>
<p>{'L042 compares an exact variational energy for H₂ with estimates from simulated shot counts. Separate classical checks independently confirm the spectrum, the count-based example and the aggregate statistics.' if english else 'L042는 수소 분자의 정확한 변분 에너지를 모의 샷의 추정값과 비교합니다. 별도 고전 검산으로 에너지 준위, 횟수 예제와 반복 실험의 집계를 확인했습니다.'}</p>
<p>References were checked on 5 November 2026 for official web content and source metadata; the books and papers were not newly reread in full. Each PDF retains its detailed references and original source-reading record. For L008–L022, current official documentation and distribution metadata were also checked during this archive update.</p>'''
        practice = ('<a href="../labs/reference_checks.py" download>Download supplementary code</a> · '
                    '<a href="../labs/results/reference-checks.json">Recorded results</a>')
        future = f"{PLANNED_NEXT['id']} · {PLANNED_NEXT['topic_en']} (planned)."
    else:
        guide = ('Agentic Tech Review Letters(ATRL)가 양자 응용 엔지니어(Quantum Application Engineer, QAE) 직무를 위해 독립적으로 집필한 과정입니다. '
                 f'L001부터 {latest}까지 차례로 선택하세요. 각 회차 PDF에 수식과 유도 과정, 문제와 해설, 용어색인이 있습니다. '
                 'L034는 한국어판과 영어판을 제공합니다. <a href="../classiq-talk-series/">Classiq 웨비나 다시보기 노트</a>는 별도 시리즈입니다.')
        scope = f'''<p>한국어판은 원판 교육 내용 {original_pages}쪽에 회차별 공개판 안내를 한 쪽씩 더해 총{total_pages}쪽입니다. 개인화 표현·메타데이터·파일 실행 링크를 정리했습니다. 이전 판본은 별도로 보존합니다.</p>
<p>2026년 12월 29일에 ATRL이 집필 안내 문구를 줄였습니다. 교육 내용과 기존 쪽번호, 검증 범위는 그대로입니다.</p>
<p>L001–L003 원판 ZIP은 수집하지 못했습니다. L004–L022 회차는 로컬 집필·검수 기록을 대조했으며 이 공개 묶음에 원고·ZIP을 추가하지 않았습니다. L004의 원판50개·L005의 원판57개·L006의 원판46개·L007의 원판48개·L008의 원판27개·L009의 원판25개·L010의 원판29개·L011의 원판31개·L012의 원판32개·L013의 원판29개·L014의 원판30개·L015의 원판25개·L016의 원판25개·L017의 원판26개·L018의 원판27개·L019의 원판26개·L020의 원판27개·L021의 원판28개·L022의 원판26개 검사와 L015의 합성 표본12,288개·L017의 합성 표본3,072개를 포함한 원판 전체 검증을 이번 아카이빙에서 독립 재실행한 것은 아닙니다. 보충 코드는 L001–L003 예제의 작은 행렬20개 조건을 별도로 재계산하며 Trotter 비교에는 Frobenius 노름을 씁니다. Classiq 합성·SDK·QPU나 실제 분자·DFT 실험을 수행한 자료로 표시하지 않습니다.</p>
<p>책임 편집자 김현중 · AI 보조 OpenAI Codex. public_pdf_qa/auth_audit가 L001–L003의 공개판 정제·부분검산을, qae_l004_public·qae_l005_public·qae_l006_public·qae_l007_public·qae_l008_public·qae_l009_public·qae_l010_public·qae_l011_public·qae_l012_public·qae_l013_public·qae_l014_public·qae_l015_public·l016_pdf·l017_pdf·l018_pdf가 해당 회차의 공개판 보존·개인정보·링크·전체 조판 검수를 맡았습니다. qae_l005_science는 L005의 핵심 통계 유도와 일부 수치를, qae_l006_science는 L006의 변분·최적화·선택 편향 논증과 일부 고전 계산을, qae_l007_science는 L007의 오라클·Grover·전체 비용 논증과 일부 고전 계산을, qae_l008_science는 L008의 Bell 상태·출력 검증 논증과 일부 고전 계산·현행 공식 SDK 문서를, qae_l009_science는 L009의 자료형·수 표현·오차 예산과 일부 정확 고전 계산·현행 공식 문서를, qae_l010_science는 L010의 가역 산술·역계산·비교·정밀도 논증과 일부 고전 계산·현행 공식 문서를, qae_l011_science는 L011의 중첩 제어·위상·역연산·작업공간 정리 논증과 일부 고전 계산·현행 공식 문서를, qae_l012_science는 L012의 상태 준비·진폭·혼합상태·오차 예산 논증과 일부 고전 계산·현행 공식 문서를 별도 검토했습니다. 같은 에이전트가 L013의 함수 조합·입출력 조건과 일부 고전 계산·판본을 고정한 공식 응용 예제를 검토했습니다. qae_l014_science는 L014의 합성·제약·논리 자원 논증과 일부 고전 계산·현행 공식 문서를 검토했습니다. qae_l015_science는 L015의 이상 상태·잡음·유한 샷·재현성 논증과 별도 고전 계산·현행 공식 문서를 검토했고 root가 통합·게시를 담당했습니다. L015 v1.1의 읽기 지도 정정을 보존합니다. L016은 오라클·진폭 증폭·반복 수와 비용을, L017은 진폭 추정 AE·IQAE·신뢰구간과 전체 비용을 다룹니다. L018은 양자 Fourier 변환·위상 추정과 에너지 복원을 다룹니다. L019는 Hamiltonian 시간발전·곱 분해 오차·에너지 기댓값을 다룹니다. L020은 block encoding·LCU·qubitization을, L021은 변분·하이브리드 알고리즘과 독립 검증을 다룹니다. L022는 HHL 해 상태와 Poisson 선형계를 다룹니다. l016_science는 L016의 수학적 논증과 별도 고전 계산·공식 출처를, l016_pdf는 공개판을 검수했고 root가 통합·게시를 담당했습니다. l017_science는 L017 전체 교육 페이지·문제·문헌과 별도로 작성한 표준 라이브러리33조건, 선택한 원논문·공식 IQAE 문서·SDK1.37.0 선언을 대조했습니다. 포함률·목표 폭·적응형 IQAE 보장·정적 SDK 계약을 구분했으며 원판 검사 묶음이나 SDK를 실행하지 않았습니다. l017_pdf는 공개판을 검수하고 root가 통합·게시합니다. l018_science는 L018 전체 교육 페이지·문제8개·참고문헌6개를 검토하고 표준 라이브러리로 별도 작성한38조건을 검산했습니다. 최대8×8행렬·16개 진폭의 결합 벡터와512점 확률의 순차 계산으로 확인했으며, 선택한 원논문 부분·공식 QFT/QPE 문서와 선언을 대조했습니다. l018_pdf는 공개판 보존·링크·전체 페이지를 검수하고 root가 통합·게시합니다. 원판27개 검사 묶음·SDK·backend·QPU·실물 실험을 이번에 실행한 것으로 표시하지 않습니다. 2026-11-06 회차 선택 화면 개편은 qae_course_index가 수행했습니다. L001–L018 원 작성 세션의 정확한 모델·에이전트 식별자는 남아 있지 않습니다. 여기서 보고한 검토 범위에는 사람의 원고 감수가 포함되지 않습니다.</p>
<p>L019는 qae_l019_science가 교육20쪽 전체·문제8개와 해설·용어45개·문헌6개를 검토했습니다. Python 표준 라이브러리로40조건을 별도 작성·실행했고, 최대4×4행렬에서 항등식의 행렬 원소 최대 절대 잔차2.53e-14가 허용오차1e-12보다 작음을 확인했습니다. 원판26개 검사 묶음과 서로 다른 실행 환경의 결과 대조·quaternion 검산을 재실행한 것은 아닙니다. qae_l019_pdf는 개인정보·교육 내용 보존·선수 링크와 공개판21쪽 전체를 검수했습니다. qae_1128_archive_audit는 한영 소개·회차 식별자·PDF 해시·필기 연결을 독립 대조하고 root가 등록·출판을 통합합니다. SDK import·모델 생성·합성·backend·provider simulator·QPU·새 난수 샷·실물·DFT/물성 계산이나 사람의 원고 감수는 수행하지 않았습니다. 보존된 원 작성 대화 기록을 소급 대조해 L019 원 작성 모델gpt-6.1-sol·추론 강도ultra를 별도로 확인했습니다. 저장된 공개용 기록에서 이번 편집·독립 감수·PDF 제작·발행 검수·과학 감수·원문 대조의 여섯 역할도 각각gpt-6.1-sol·ultra로 확인했으며 원 작성 역할과 구별합니다.</p>
<p>L020은 qae_l020_science가 원 교육22쪽·문제와 해설8개·용어44개·참고문헌6개를 읽고 표준 라이브러리로 별도 작성한64개 조건을 검산했습니다. 최대8×8행렬에서 항등식·벡터의 최대 절대 잔차는1.78e-15로 허용오차1e-12보다 작았습니다. 원판27개 검사 묶음·두 Python 판본 대조·Fraction Chebyshev/스펙트럼 검산은 이번에 재실행하지 않았습니다. qae_l020_pdf가 개인정보·원문 보존·선수 링크와 공개23쪽 전체를, qae_heartbeat_consistency가 소개·회차 등록·출판 연결을 검수했고 root가 통합했습니다. SDK import·모델 생성·합성·backend·QPU·난수 샷·실물·DFT 계산·사람의 원고 감수는 하지 않았으며, 유한 예제의 잔차를 모든 입력에 대한 구간 인증으로 해석하지 않습니다. {l020_model_scope(english)}</p>
{l021_review_scope(english)}
{l022_review_scope(english)}
{l023_review_scope(english)}
{l024_review_scope(english)}
{l025_review_scope(english)}
{l026_review_scope(english)}
{l027_review_scope(english)}
{l028_review_scope(english)}
{l029_review_scope(english)}
<p>{'L030 connects scenario costs and delivery constraints to the client’s acceptance criteria. The supplementary code and results state the scope of the separate classical checks.' if english else 'L030은 시나리오별 비용과 납기 조건을 고객 수용 기준에 연결합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L031 uses a synthetic two-period market to compare replication, the exact option price and classical Monte Carlo. The accompanying code and results describe the separate checks.' if english else 'L031은 가상의 두 기간 시장에서 복제 비용으로 구한 옵션 가격을 고전 Monte Carlo 추정값과 대조합니다. 별도 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L032 uses a four-state payoff model to work through payoff encoding, amplitude estimation and conversion back to monetary units. The supplementary code and results describe the separate checks.' if english else 'L032는 네 상태의 지급액 모형에서 지급액 인코딩과 진폭 추정을 거쳐 원래 금액을 복원하는 과정을 다룹니다. 별도 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L033 derives a European call price in a lognormal model and follows truncation, probability-table normalization and recovery of a monetary value from a success probability. The supplementary code and results describe the separate classical checks.' if english else 'L033은 로그정규 모형의 유럽형 콜 가격을 유도하고, 분포 절단·확률표 정규화·진폭 추정 확률의 금액 복원을 살핍니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L034 is available in Korean and English. It uses four synthetic loss scenarios to explain the VaR cutoff, partial probability mass in Expected Shortfall and monetary error budgets. The supplementary code and results describe the separate classical checks.' if english else 'L034는 한국어·영어 PDF를 제공합니다. 네 가지 교육용 손실 시나리오로 VaR의 경계와 기대초과손실에 포함되는 확률질량, 금액 오차 예산을 설명합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다.'}</p>
<p>{'L035 uses a synthetic three-asset portfolio to distinguish an equality-constrained linear solve from optimization with a ban on short selling. It follows the recovery of signed weights from an HHL solution state. The supplementary code and results describe the separate classical checks. This course archive provides the Korean PDF for L035.' if english else 'L035는 세 자산의 교육용 모형에서 등식 제약의 선형계와 공매도 금지 최적화를 구별하고, HHL 상태에서 부호 있는 비중을 복원하는 과정을 살핍니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L035는 한국어 PDF입니다.'}</p>
<p>{'L036 separates integer-order selection, loss probabilities and pricing in a synthetic finance case. The original PDF includes a classical Python state-vector illustration; the supplementary code and results document the separate classical checks. This course archive provides the Korean PDF for L036.' if english else 'L036은 가상 금융 사례의 정수 주문 선택·손실 확률·가격 계산을 각각의 요구에 맞춰 다룹니다. 원판은 Python의 고전 상태벡터 모사를 포함하며, 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L036은 한국어 PDF입니다.'}</p>
<p>{'L037 compares orbital and total energies, RHF and FCI in a fixed-basis H2 model, then checks energy references in selected DFT and Classiq examples. The supplementary code and results describe the separate classical checks. This course archive provides the Korean PDF for L037.' if english else 'L037은 고정 기저의 수소 분자에서 궤도·총에너지와 RHF·FCI를 비교하고, 선택한 DFT·Classiq 예제의 에너지 기준을 대조합니다. 별도 고전 검산의 범위는 보충 코드와 결과에서 확인할 수 있습니다. 이 과정 아카이브의 L037은 한국어 PDF입니다.'}</p>
<p>{'L038 recovers the electron count of clamped-nuclei HeH⁺ with orbital overlap and checks the transformation and ordering of the integrals passed to Classiq. The separate classical checks use numerical examples from the lecture. The archive provides the Korean PDF.' if english else 'L038은 고정핵 HeH⁺의 밀도 행렬에 궤도 겹침을 반영해 전자 수를 복원하고, Classiq에 넘길 적분의 기저 변환과 순서를 살핍니다. 별도 고전 검산은 강의의 수치 예제에 적용했습니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L039 builds the energy spectrum of fixed-nuclei HeH⁺ from four determinants. Total spin distinguishes the triplet at the second level from the first excited singlet. The archive provides the Korean PDF.' if english else 'L039는 고정핵 HeH⁺의 네 행렬식으로 에너지 준위를 구합니다. 총스핀을 계산해 두 번째 준위의 삼중항과 첫 들뜬 단일항을 구별합니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L040 uses the Jordan–Wigner map to compare the lowest energies by electron count. Fixing the two spin parities retains the four levels for one alpha and one beta electron on two qubits. The archive provides the Korean PDF.' if english else 'L040은 요르단–비그너 변환으로 전자 수별 최저 에너지를 비교합니다. 알파와 베타 전자의 패리티를 고정해 전자가 각각 하나인 부분공간의 네 준위를 두 큐비트에 남깁니다. 아카이브는 한국어 PDF를 제공합니다.'}</p>
<p>{'L041 uses a frozen-core LiH model to compare active spaces at the same qubit count. It follows the errors in total energies and in the difference between two bond lengths.' if english else 'L041은 동결 코어를 둔 LiH 모형에서 큐비트 수가 같은 활성 공간을 비교합니다. 각 점의 총에너지와 두 핵간 거리에서 얻은 에너지 차이의 오차를 살핍니다.'}</p>
<p>{'L042 compares an exact variational energy for H₂ with estimates from simulated shot counts. Separate classical checks independently confirm the spectrum, the count-based example and the aggregate statistics.' if english else 'L042는 수소 분자의 정확한 변분 에너지를 모의 샷의 추정값과 비교합니다. 별도 고전 검산으로 에너지 준위, 횟수 예제와 반복 실험의 집계를 확인했습니다.'}</p>
<p>공식 웹 자료와 서지·판본 정보는 2026-11-05 확인했습니다. 교재·논문 전체를 이번에 다시 정독한 기록은 아닙니다. 회차별 상세 참고문헌과 원판의 읽은 위치는 각 PDF에 보존했습니다. L008–L022의 SDK 예제와 판본 정보는 이번 아카이빙에서 공식 문서·배포 메타데이터와도 대조했습니다.</p>'''
        practice = ('<a href="labs/reference_checks.py" download>보충 코드 다운로드</a> · '
                    '<a href="labs/results/reference-checks.json">실행 결과</a>')
        future = f"{PLANNED_NEXT['id']} 「{PLANNED_NEXT['topic']}」은 다음 계획 회차입니다."
    return f'''<!doctype html>
<html lang="{language}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | AI Tech Review Letters</title><meta name="description" content="{summary}">
{metadata}
<link rel="alternate" hreflang="ko" href="{BASE}lectures/classiq-qae-onboarding/">
<link rel="alternate" hreflang="en" href="{BASE}lectures/classiq-qae-onboarding/en/">
<link rel="alternate" hreflang="x-default" href="{BASE}lectures/classiq-qae-onboarding/">
<link rel="stylesheet" href="{prefix}notes.css?v=20261121-l012">
</head><body>
<header><nav><a href="{home}">{'Lecture notes' if english else '렉처 노트'}</a><a href="{alternate}" lang="{'ko' if english else 'en'}">{'한국어' if english else 'English'}</a></nav>
<p class="eyebrow">{'INDEPENDENT STUDY · KOREAN PDFs + L034 IN ENGLISH' if english else '독립 학습 과정 · 한국어 PDF + L034 영어판'}</p>
<h1>{title}</h1><p>{summary}</p>
<p class="meta">L001–{latest} · {f'{len(units)} units · Korean PDFs {total_pages} pages' if english else f'{len(units)}회차 · 한국어 PDF {total_pages}쪽'}</p></header>
<main>
<section id="study-guide"><h2>{'Reading order' if english else '학습 순서'}</h2><p>{guide}</p></section>
<section id="units"><h2>{'Choose a unit' if english else '회차 선택'}</h2>{''.join(unit_card(u, english) for u in units)}</section>
<section id="practice"><h2>{'Supplementary code' if english else '보충 코드'}</h2><p>{practice}</p><p class="meta">{'20 separately recalculated conditions from L001–L003 examples; Python standard library only.' if english else 'L001–L003 예제에서 별도로 재계산한 20개 조건입니다. Python 표준 라이브러리만 사용합니다.'}</p></section>
<section><h2>{'L020 independent classical checks' if english else 'L020 별도 고전 검산'}</h2><p>{'64 finite-matrix conditions, separate from the original author’s 27-group suite.' if english else '원 작성자의 27개 검사 묶음과 별도로 작성한 유한 행렬 64개 조건입니다.'}</p><p><a href="{prefix}labs/recompute_l020.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l020-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L021 independent classical checks' if english else 'L021 별도 고전 검산'}</h2><p>{'101 deterministic classical conditions, separate from the original author’s 28-group suite; tiny theoretical distributions are enumerated without shots.' if english else '원 작성자의 28개 검사 묶음과 별도로 작성한 결정론적 고전 101조건입니다. 작은 이론 확률분포를 합산했으며 샷을 생성하지 않았습니다.'}</p><p><a href="{prefix}labs/recompute_l021.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l021-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L022 independent classical checks' if english else 'L022 별도 고전 검산'}</h2><p>{'118 independent finite classical conditions for solution states, phase estimation and Poisson systems; separate from the original author’s 26-group suite.' if english else '해 상태·위상 추정·Poisson 선형계에 대해 원 작성자의26개 검사 묶음과 별도로 작성한 유한 고전118조건입니다.'}</p><p><a href="{prefix}labs/recompute_l022.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l022-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L023 independent exact classical checks' if english else 'L023 별도 정확 고전 검산'}</h2><p>{'Exact Fraction/integer checks of formulation, feasibility, LP bounds and decision contracts; separate from the original author’s 26-group suite.' if english else '요구 정식화·가능해·LP 경계·의사결정 조건에 대해 원 작성자의26개 검사 묶음과 별도로 작성한 정확 유리수·정수 검산입니다.'}</p><p><a href="{prefix}labs/recompute_l023.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l023-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L024 independent exact classical checks' if english else 'L024 별도 정확 고전 검산'}</h2><p>{'Compare the QUBO and Ising energies, the penalty threshold and how rounding can change the optima.' if english else 'QUBO와 Ising 에너지를 대조하고, 벌점 임계값과 계수 반올림이 최적해에 미치는 영향을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l024.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l024-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L025 independent classical checks' if english else 'L025 별도 고전 검산'}</h2><p>{'Compare QAOA cut distributions and analytic expectations for small graphs.' if english else '작은 그래프에서 QAOA의 절단값 분포와 해석식으로 구한 기댓값을 비교합니다.'}</p><p><a href="{prefix}labs/recompute_l025.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l025-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L026 independent classical checks' if english else 'L026 별도 고전 검산'}</h2><p>{'Check feasibility, reachable states and measurement probabilities in small examples.' if english else '작은 예제로 허용 여부와 도달 가능한 상태, 측정 확률을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l026.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l026-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L027 independent classical checks' if english else 'L027 별도 고전 검산'}</h2><p>{'Check objective and success probabilities and the cost of reaching a target on a four-bit graph.' if english else '네 비트 그래프에서 비용 기댓값과 성공 확률, 목표에 이르는 데 드는 비용을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l027.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/recompute_l027_input.json">{'Numerical input' if english else '수치 입력'}</a> · <a href="{prefix}labs/results/l027-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L028 independent classical checks' if english else 'L028 별도 고전 검산'}</h2><p>{'Check exact supply-chain costs, binary penalties and recovery of the original quantities.' if english else '공급망 비용과 이진 벌점을 정확히 계산하고 원래 물량이 복원되는지 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l028.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l028-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L029 independent classical checks' if english else 'L029 별도 고전 검산'}</h2><p>{'Check routes, shared-dock schedules, lower bounds and exact binary penalties.' if english else '경로와 상차 일정을 검산하고 최적성 하한과 이진 벌점을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l029.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l029-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L030 independent classical checks' if english else 'L030 별도 고전 검산'}</h2><p>{'Compare mean and tail costs across the four scenarios and check the client’s acceptance criteria.' if english else '네 시나리오에서 평균비용과 꼬리비용을 비교하고 고객 수용 기준을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l030.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l030-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L031 independent classical checks' if english else 'L031 별도 고전 검산'}</h2><p>{'Check replication, the risk-neutral price and the control variate in a two-period model.' if english else '두 기간 모형의 복제, 위험중립 가격과 제어변량을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l031.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l031-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L032 independent classical checks' if english else 'L032 별도 고전 검산'}</h2><p>{'Check payoff normalization, recovery of the expectation and finite-grid outputs.' if english else '지급액 정규화, 기댓값 복원과 유한 위상 격자 출력을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l032.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l032-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L033 independent classical checks' if english else 'L033 별도 고전 검산'}</h2><p>{'Check the lognormal call price, retained probability mass, truncation and discretization errors and recovery of monetary values.' if english else '로그정규 콜 가격과 보존 확률, 절단·이산화 오차와 금액 복원을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l033.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l033-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L034 independent classical checks' if english else 'L034 별도 고전 검산'}</h2><p>{'Check the VaR cutoff, partial-atom Expected Shortfall, the convex objective and monetary error conversion.' if english else 'VaR 경계와 원자 일부를 포함하는 기대초과손실, 볼록 목적함수와 금액 오차 환산을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l034.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l034-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L035 independent classical checks' if english else 'L035 별도 고전 검산'}</h2><p>{'Check constrained portfolio weights, the linear-system residual, signed-state reconstruction and the original budget and return.' if english else '제약이 있는 포트폴리오 비중과 선형계 잔차, 상태에서의 부호 복원과 원래 예산·수익률을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l035.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l035-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L036 independent classical checks' if english else 'L036 별도 고전 검산'}</h2><p>{'Check integer orders, penalty ties, loss-event boundaries and the conversion of probabilities into monetary values.' if english else '정수 주문과 벌점 동점, 손실 사건의 경계와 확률의 금액 환산을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l036.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l036-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L037 independent classical checks' if english else 'L037 별도 고전 검산'}</h2><p>{'Check H2 energy references, the fixed-basis spectrum, one-qubit energy recovery and constant-term corrections.' if english else '수소 분자의 에너지 기준과 고정 기저 스펙트럼, 1큐비트 에너지 복원과 상수항 보정을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l037.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l037-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L038 independent classical checks' if english else 'L038 별도 고전 검산'}</h2><p>{'Check the overlap-weighted electron count, energy reference and integral transformation with the lecture’s numerical examples.' if english else '강의 수치 예제로 궤도 겹침을 반영한 전자 수, 에너지 기준과 적분 변환을 검산합니다.'}</p><p><a href="{prefix}labs/recompute_l038.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l038-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L039 independent classical checks' if english else 'L039 별도 고전 검산'}</h2><p>{'Recompute fixed-nuclei HeH⁺ energy gaps in the singlet and triplet spin sectors.' if english else '고정핵 HeH⁺의 단일항과 삼중항 스핀 구역에서 에너지 간격을 다시 계산합니다.'}</p><p><a href="{prefix}labs/recompute_l039.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l039-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L040 independent classical checks' if english else 'L040 별도 고전 검산'}</h2><p>{'Check electron counts and spin-parity reduction with classical calculations.' if english else '고전 계산으로 전자 수와 스핀 패리티를 고정한 축소 행렬을 확인합니다.'}</p><p><a href="{prefix}labs/recompute_l040.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l040-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L041 independent classical checks' if english else 'L041 별도 고전 검산'}</h2><p>{'Compare active-space errors in the LiH example.' if english else 'LiH 예제의 활성 공간별 오차를 비교합니다.'}</p><p><a href="{prefix}labs/recompute_l041.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l041-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section><h2>{'L042 independent classical checks' if english else 'L042 별도 고전 검산'}</h2><p>{'Recompute the H₂ energy spectrum and the estimates from recorded shot counts.' if english else '수소 분자의 에너지 준위와 기록된 샷의 에너지 추정값을 재계산합니다.'}</p><p><a href="{prefix}labs/recompute_l042.py">{'Python code' if english else 'Python 코드'}</a> · <a href="{prefix}labs/results/l042-independent-classical-checks.json">{'Results and scope' if english else '결과와 범위'}</a></p></section>
<section id="references"><details><summary>{'Sources and publication scope' if english else '출처와 작성 범위'}</summary>{scope}<ol class="references">{refs}</ol>
<p><a href="{'../../../' if english else '../../'}methods/">AI Tech Review Editorial Harness 2026.08</a> · <a href="{prefix}unit-registry.json">{'Unit registry' if english else '회차 등록부'}</a></p><p>{future}</p></details></section>
</main><footer><a href="{home}">{'Lecture notes' if english else '렉처 노트 목록'}</a> · <a href="{alternate}">{'Korean series' if english else 'English'}</a></footer>
</body></html>
'''


def main():
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    reports = json.loads((ROOT / 'reports/pdf-production-qa.json').read_text())
    units = []
    for record in reports['units']:
        unit = record['unit']
        detail = DETAILS[unit]
        document_id = Path(record['file']).stem
        if hashlib.sha256((dist / record['file']).read_bytes()).hexdigest() != record['public_sha256']:
            raise ValueError('Public PDF differs from approved edition: ' + record['file'])
        units.append(dict(
            id=unit, date=record['date'], title=record['title'], title_en=detail['en'], archive_id=document_id,
            summary=detail['summary'], summary_en=detail['summary_en'],
            status='available', language='ko', pdf=record['file'], public_pages=record['public_pages'],
            original_pages=record['source_pages'], sha256=record['public_sha256'], topics=detail['topics'],
            exercises=detail['exercise_count'], exercise_pdf_page=detail['exercise_page'], answer_pdf_page=detail['answer_page'],
            glossary_pdf_page=detail['glossary_page'], reference_pdf_page=detail['reference_page']))
        translations = []
        for translated in record.get('translations', []):
            if translated.get('language') != 'en' or translations:
                raise ValueError('A course unit supports one explicit English PDF translation')
            filename = translated['file']
            if hashlib.sha256((dist / filename).read_bytes()).hexdigest() != translated['public_sha256']:
                raise ValueError('Translated PDF differs from approved edition: ' + filename)
            translations.append(dict(
                language='en', archive_id=Path(filename).stem, pdf=filename, date=translated['date'],
                title=translated['title'], summary=detail['summary_en'],
                public_pages=translated['public_pages'], original_pages=translated['source_pages'],
                sha256=translated['public_sha256'],
                **{role + '_pdf_page': detail[role + '_page_en']
                   for role in ('exercise', 'answer', 'glossary', 'reference')}))
        if translations:
            units[-1]['translations'] = translations
    registry = dict(
        format='ai-tech-review-course-registry', version=1, series_id='classiq-qae-onboarding', updated=INDEX_UPDATED,
        title=TITLE, title_en=EN_TITLE, summary=SUMMARY, summary_en=EN_SUMMARY,
        official_Classiq_course=False, latest_unit=units[-1]['id'], units=units,
        planned_next=PLANNED_NEXT,
        source_zip_available=False, original_validation_suite_independently_rerun=False)
    (ROOT / 'unit-registry.json').write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    shutil.copyfile(ROOT / 'unit-registry.json', dist / 'unit-registry.json')
    (dist / 'notes.css').write_text(CSS + '\n', encoding='utf-8')
    for name in ['reference_checks.py', 'results/reference-checks.json']:
        target = dist / 'labs' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'labs' / name, target)
    shutil.copyfile(ROOT / 'artifacts/recompute_l020.py', dist / 'labs/recompute_l020.py')
    shutil.copyfile(ROOT / 'reports/l020-independent-classical-checks.json', dist / 'labs/results/l020-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l021.py', dist / 'labs/recompute_l021.py')
    shutil.copyfile(ROOT / 'reports/l021-independent-classical-checks.json', dist / 'labs/results/l021-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l022.py', dist / 'labs/recompute_l022.py')
    shutil.copyfile(ROOT / 'reports/l022-independent-classical-checks.json', dist / 'labs/results/l022-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l023.py', dist / 'labs/recompute_l023.py')
    shutil.copyfile(ROOT / 'reports/l023-independent-classical-checks.json', dist / 'labs/results/l023-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l024.py', dist / 'labs/recompute_l024.py')
    shutil.copyfile(ROOT / 'reports/l024-independent-classical-checks.json', dist / 'labs/results/l024-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l025.py', dist / 'labs/recompute_l025.py')
    shutil.copyfile(ROOT / 'reports/l025-independent-classical-checks.json', dist / 'labs/results/l025-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l026.py', dist / 'labs/recompute_l026.py')
    shutil.copyfile(ROOT / 'reports/l026-independent-classical-checks.json', dist / 'labs/results/l026-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l027.py', dist / 'labs/recompute_l027.py')
    shutil.copyfile(ROOT / 'artifacts/recompute_l027_input.json', dist / 'labs/recompute_l027_input.json')
    shutil.copyfile(ROOT / 'reports/l027-independent-classical-checks.json', dist / 'labs/results/l027-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l028.py', dist / 'labs/recompute_l028.py')
    shutil.copyfile(ROOT / 'reports/l028-independent-classical-checks.json', dist / 'labs/results/l028-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l029.py', dist / 'labs/recompute_l029.py')
    shutil.copyfile(ROOT / 'reports/l029-independent-classical-checks.json', dist / 'labs/results/l029-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l030.py', dist / 'labs/recompute_l030.py')
    shutil.copyfile(ROOT / 'reports/l030-independent-classical-checks.json', dist / 'labs/results/l030-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l031.py', dist / 'labs/recompute_l031.py')
    shutil.copyfile(ROOT / 'reports/l031-independent-classical-checks.json', dist / 'labs/results/l031-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l032.py', dist / 'labs/recompute_l032.py')
    shutil.copyfile(ROOT / 'reports/l032-independent-classical-checks.json', dist / 'labs/results/l032-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l033.py', dist / 'labs/recompute_l033.py')
    shutil.copyfile(ROOT / 'reports/l033-independent-classical-checks.json', dist / 'labs/results/l033-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l034.py', dist / 'labs/recompute_l034.py')
    shutil.copyfile(ROOT / 'reports/l034-independent-classical-checks.json', dist / 'labs/results/l034-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l035.py', dist / 'labs/recompute_l035.py')
    shutil.copyfile(ROOT / 'reports/l035-independent-classical-checks.json', dist / 'labs/results/l035-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l036.py', dist / 'labs/recompute_l036.py')
    shutil.copyfile(ROOT / 'reports/l036-independent-classical-checks.json', dist / 'labs/results/l036-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l037.py', dist / 'labs/recompute_l037.py')
    shutil.copyfile(ROOT / 'reports/l037-independent-classical-checks.json', dist / 'labs/results/l037-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l038.py', dist / 'labs/recompute_l038.py')
    shutil.copyfile(ROOT / 'reports/l038-independent-classical-checks.json', dist / 'labs/results/l038-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'artifacts/recompute_l039.py', dist / 'labs/recompute_l039.py')
    shutil.copyfile(ROOT / 'artifacts/recompute_l040.py', dist / 'labs/recompute_l040.py')
    shutil.copyfile(ROOT / 'artifacts/recompute_l041.py', dist / 'labs/recompute_l041.py')
    shutil.copyfile(ROOT / 'artifacts/recompute_l042.py', dist / 'labs/recompute_l042.py')
    shutil.copyfile(ROOT / 'reports/l039-independent-classical-checks.json', dist / 'labs/results/l039-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'reports/l040-independent-classical-checks.json', dist / 'labs/results/l040-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'reports/l041-independent-classical-checks.json', dist / 'labs/results/l041-independent-classical-checks.json')
    shutil.copyfile(ROOT / 'reports/l042-independent-classical-checks.json', dist / 'labs/results/l042-independent-classical-checks.json')
    (dist / 'index.html').write_text(course_page(units), encoding='utf-8')
    (dist / 'en').mkdir(exist_ok=True)
    (dist / 'en/index.html').write_text(course_page(units, english=True), encoding='utf-8')
    # A presentation-only edit does not rewrite the previous source-check record.
    entries = []
    for unit in units:
        detail = DETAILS[unit['id']]
        entries.append(dict(
            id=unit['archive_id'], date=unit['date'], series='lecture-notes',
            title='Classiq QAE ' + unit['id'] + ': ' + unit['title'],
            summary=detail.get('archive_summary', detail['intro'] + f' {unit["exercises"]}개 문제와 해설·용어색인, 공개판 안내를 포함한 {unit["public_pages"]}쪽 한국어 독립 학습 노트입니다.'),
            language='ko', file='files/' + unit['pdf'], tags=['양자컴퓨팅', 'Classiq', 'QAE', '선형대수', '렉처 노트'],
            public_reviewed=True, title_en='Classiq QAE ' + unit['id'] + ': ' + unit['title_en'],
            summary_en=detail.get('archive_summary_en', f'Independent Korean study notes on {unit["title_en"].lower()}, with {unit["exercises"]} exercises, worked answers and a glossary. Public edition: {unit["public_pages"]} pages.'),
            source_title='Classiq QAE 독립 학습 과정 · ' + unit['id'] + ' v' + detail.get('source_version', '1.0')))
        for translated in unit.get('translations', []):
            entries.append(dict(
                id=translated['archive_id'], date=translated['date'], series='lecture-notes',
                title='Classiq QAE ' + unit['id'] + ': ' + translated['title'],
                summary=detail['english_archive_summary'], language='en', file='files/' + translated['pdf'],
                tags=['Quantum Computing', 'Classiq', 'QAE', 'VaR', 'Expected Shortfall', 'Lecture Notes'],
                public_reviewed=True, translation_of=unit['archive_id'],
                source_title='Classiq QAE Independent Study Course · ' + unit['id'] + ' v' + detail.get('source_version', '1.0')))
    (ROOT / 'reports/archive-entries.json').write_text(json.dumps(entries, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Built compact PDF series index and registry for', len(units), 'units')


if __name__ == '__main__':
    main()
