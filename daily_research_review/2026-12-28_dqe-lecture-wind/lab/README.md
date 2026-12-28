# 4 MWh를 생산한 날의 표시 큐비트

[2026년 12월 28일 풍력 입찰 문제](https://infant83.io/AI_Tech_Review/archive/files/2026-12-28-daily-quantum-exercise.pdf#page=1)에서 4 MWh를 생산한 날에는 6 MWh를 약정한 발전사가 2 MWh를 더 사야 한다. 4 MWh만 약정했을 때보다 순정산액이 4만 원 적다. 그런데 시작 파일은 이때의 차이를 가장 큰 손실인 24만 원과 똑같이 처리한다. **회전각 하나를 고쳐서 이 손실을 회로에 반영해 보자.**

## 1. 잘못된 행 찾기

이 폴더에서 터미널을 열고 실행한다. 기본 실습에는 Python 3.12 표준 라이브러리만 있으면 된다. Windows에서는 `python3` 대신 `py -3.12`를 쓸 수 있다.

```sh
python3 wind_reference.py wind_starter.qmod
```

`wind_reference.py`는 두 예제에 쓰인 Qmod 구문을 해석해 실수 진폭 여덟 개를 계산한다. 출력에서 `계약`은 계약식으로 따로 구한 기댓값이고 `회로`는 파일에 지정한 회전을 적용한 결과다. 시작 파일에서는 각각 −4천 원, −44천 원이다. 두 값의 부호만 확인하면 오류를 놓친다.

| row | 주소 | 발전량 (MWh) | 매입가 (천 원/MWh) | 확률 p | 차이 d (천 원) | 목표 z |
|---:|:---:|---:|---:|---:|---:|---:|
| 0 | 00 | 2 | 180 | 0.1 | −240 | 0 |
| 1 | 01 | 4 | 80 | 0.2 | −40 | 5/7 |
| 2 | 10 | 6 | 80 | 0.3 | +40 | 1 |
| 3 | 11 | 8 | 80 | 0.4 | +40 | 1 |

이 가상 계약에서는 약정한 전력을 MWh당 6만 원에 팔고, 남으면 4만 원에 팔고, 모자라면 표의 매입가로 사 온다. 각 행의 d는 6 MWh 입찰의 순정산액에서 4 MWh 입찰의 순정산액을 뺀 값이다. 최소값 −240을 0, 최대값 40을 1에 대응시키면 `z = (d + 240) / 280`이다. `flag = 1`의 **조건부확률**을 z로 정한다. 따라서 손실이 있는 행에서도 1을 관측할 수 있다.

## 2. 한 줄 바꾸기

`wind_starter.qmod`를 복사해 `my_wind.qmod`로 저장한다. [Classiq의 상태 준비 함수](https://docs.classiq.io/qmod-reference/library-reference/core-library-functions/prepare_state_and_amplitudes/prepare_state_and_amplitudes) `prepare_state`에는 표의 **확률 p**를 넣는다. 회로가 준비하는 진폭은 √p다. 두 번째 인수 `0.0`은 상태 준비의 근사 오차 허용치를 0으로 둔다.

[두 비트 정수](https://docs.classiq.io/qmod-reference/language-reference/quantum-types) `row`는 부호 없는 정수 0부터 3까지를 나타낸다. 표에서는 큰 자릿수를 왼쪽에 썼다. [조건부 연산](https://docs.classiq.io/qmod-reference/language-reference/statements/control) `control`은 주소를 중간에 측정하지 않고 조건에 맞는 주소에서만 표시 큐비트를 회전시킨다.

1. `row == 1` 안의 `RY(0.0, flag);`에서 각도만 바꾼다. [Y축 회전](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.RYGate) 뒤에 1을 관측할 확률은 sin²(θ/2)이다. 0부터 π 사이에서 sin²(θ/2) = 5/7을 만족하는 θ를 라디안으로 적는다. `asin`과 `sqrt`를 쓸 수 있다.
2. `row >= 2`에는 왜 같은 각도 π를 써도 될까? 주소 00에는 왜 회전이 필요 없을까?
3. 다음 명령으로 네 행을 대조한다. 각 행의 목표 진폭은 표시가 0일 때 √[p(1−z)], 1일 때 √(pz)다. `--check`는 목표 진폭과의 차이가 한 곳이라도 10⁻¹²을 넘으면 종료 코드 1을 돌려준다.

```sh
python3 wind_reference.py my_wind.qmod --check
```

**검산.** `row = 1`에서 `P(1|row)`는 5/7이다. 전체 시행에서 `row = 1`과 `flag = 1`을 함께 관측할 확률은 0.2 × 5/7 = 1/7이다. 같은 행에서 `flag = 0`일 확률을 전체 시행 기준으로 쓰면 2/35다. 두 수의 합이 0.2로 돌아오는지 확인한다.

`P(row,1)` 열을 합치면 a = 0 + 1/7 + 3/10 + 4/10 = 59/70이다. 기대 차이는 D = 280a − 240 = −4천 원이므로 4 MWh를 택한다. 시작 파일에서 빠졌던 1/7이 금액으로 4만 원이다. [완성한 Qmod 파일](wind_solution.qmod)과 비교해 보자.

## 3. 표본으로 입찰을 정하면

```sh
python3 wind_reference.py wind_solution.qmod --shots 4096 --seed 28
python3 wind_reference.py wind_solution.qmod --shots 4096 --seed 3
python3 wind_reference.py wind_solution.qmod --shots 100 --seed 1
```

각 시행에서 같은 상태를 준비한 뒤 주소와 표시를 한 번씩 함께 측정한다고 가정한다. 표시가 1인 횟수를 전체 시행 횟수로 나누면 â다. 표본에서 추정한 금액은 D̂ = 280â − 240이다. 다음은 **로컬 난수 모의 측정** 결과다.

| 시행 수 | 시드 | 표시가 1인 횟수 | D̂ (천 원) | 입찰 | 금액 오차 2천 원 이내 |
|---:|---:|---:|---:|---:|:---:|
| 4,096 | 28 | 3,453 | −3.9551 | 4 MWh | 예 |
| 4,096 | 3 | 3,485 | −1.7676 | 4 MWh | 아니요 |
| 100 | 1 | 87 | +3.6000 | 6 MWh | 아니요 |

두 번째 표본은 입찰을 맞혔지만 허용 오차를 넘겼다. 세 번째 표본은 선택도 바뀌었다. 시드는 차이를 관찰하도록 골랐다. 세 결과로 성공률을 추정할 수는 없다. 이 실습에서는 양자 진폭 추정(QAE)에 쓰일 **상태를 준비한 뒤 직접 측정**한다. 위 시행 수는 QAE의 위상 격자점 수나 그로버 반복 횟수와 구별한다.

**더 해 보기.** 완성한 회로에서 회전각을 그대로 두고 확률 목록만 `[0.08, 0.2, 0.3, 0.42]`로 바꾼다. 첫 행에서 마지막 행으로 2%포인트를 옮겼다. 모의 측정을 끄고 실행하면 D가 −4 + 280 × 0.02 = +1.6천 원으로 바뀐다. 확률을 옮겨도 회전각이 그대로인 이유를 각 행의 계약 조건으로 설명해 보자.

## Classiq에서 확인하기

- **기본 실습의 범위.** `wind_reference.py`는 예제의 `main`, 네 개의 십진 확률, `allocate`, `row == i` 또는 `row >= i`로 제어한 `RY`만 지원한다. 로컬 벡터에서는 (row, flag) 순으로 위치를 `2 × row + flag`로 정했다. Classiq 결과에서는 출력 변수 `row`, `flag`와 횟수 `counts`를 확인한다. 장치가 표시하는 비트열의 특정 자리가 `flag`라고 가정하지 않는다.
- **SDK로 원본 대조.** Python 3.12 가상환경에서 아래 두 명령으로 [Classiq SDK 1.42.0](https://pypi.org/project/classiq/1.42.0/)을 설치하고 원본 대조를 실행한다. `wind_sdk.py`는 Python Qmod에서 [`create_model`과 `write_qmod`](https://docs.classiq.io/sdk-reference/synthesis)로 두 예제를 임시 폴더에 생성하고 배포 원본과 대조한다. 학생이 고친 파일은 2절의 명령으로 검사한다.

```sh
python3 -m pip install "classiq==1.42.0"
python3 wind_sdk.py
```

- **선택 실습.** Classiq 계정에서 기존 [Model Editor](https://docs.classiq.io/getting-started)를 사용할 수 있다면 완성한 `.qmod` 내용을 붙여 넣고 **Synthesize**로 회로를 확인한다. 사용 가능한 시뮬레이터와 계정의 실행 한도를 확인한 뒤 **Execute**에서 시뮬레이터와 시행 횟수를 지정하고 **Run**을 누른다. 전체 횟수로 나눈 (row, flag) = (1, 1)의 빈도와, row = 1인 횟수로만 나눈 빈도를 비교한다. 표본 수가 적어 row = 1이 없으면 조건부 빈도는 계산할 수 없다.

**검증 범위** · 2026년 12월 28일에 원문 문제와 해설, 공식 문서, Python 3.12.9에서의 SDK 모델 생성과 두 원본 일치, 실습 계산기의 상태벡터와 표본 수를 확인했다. Classiq 서버의 네이티브 구문 분석·게이트 합성, 클라우드 시뮬레이터, 실제 장치 및 전체 QAE 실행은 수행하지 않았다.
