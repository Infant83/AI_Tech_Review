# 다섯 번째 예제 · Your fifth test

이 기록을 복사해 연구실에서 바꾸고 싶은 조건 하나를 고르세요. 동료에게 보내기 전에 예상과 실행 결과를 구분하고 공개해도 되는 자료만 남깁니다. 예제 한 건의 예시를 먼저 적었습니다.

Copy this note and change one condition. Record your prediction before running the test. Retain only material you have permission to share.

## 앞선 예제 · A worked example

| 기록 / Record | 넷째 예제 / Fourth test |
|---|---|
| 주장 / Claim | 두 격자가 같은 천 수를 주면 최소 간격도 0.01 eV 이내에서 같을까? If the Chern numbers agree, will the sampled gaps agree within 0.01 eV? |
| 판본과 입력 / Version and inputs | [qwz.py](qwz.py), lower band, m = −1.95, N = 16, shifts 0 and ½ along both axes |
| 결과 / Observation | [qwz.csv](qwz.csv) · C = +1 on both grids. Minimum sampled gaps of 0.100 and 0.552 eV differ by 0.452 eV. |
| 함께 고친 주장 / Revision | 이 격자 쌍에서 천 수의 일치만으로 간격의 정확도를 보증할 수 없다. Here, agreement on topology leaves a large difference in the estimated gap. |
| 기여 / Credit | Hyun-Jung Kim, VASPBERRY 1.6.6. ATRL editorial team, offset experiment and comparison. |

## 동료에게 보낼 기록 · A note to a collaborator

- 검토할 주장과 이용 목적 / Claim and intended use
- 근거가 된 논문·코드 버전과 입력 / Source, version and input
- 바꿀 조건 하나와 나머지 고정 조건 / What will change and what stays fixed
- 실행 전 예측과 허용 오차, 그 이유 / Prediction, tolerance and rationale
- 실제로 얻은 값과 원자료 / Observation and data
- 달라진 결론 한 문장과 남은 질문 / Revised claim and outstanding question
- 각자 기여한 내용과 공개에 동의한 이름 / Contributions and names approved for publication

첫 제안으로 위상 전이에 조금 더 가까운 m = −1.99에서 같은 비교를 해 보세요. 어느 크기에서 두 천 수가 처음 일치할지, 그때 최소 간격의 오차는 어느 정도일지 따로 예측해 보세요. m = −2에서는 두 띠가 닿아 아래 띠만의 천 수를 정의할 수 없습니다.

For a starting point, try m = −1.99, closer to the transition. Predict which of the five grid sizes will first give matching integers, and how closely the gaps will agree there. At m = −2 the bands touch, so the isolated lower-band Chern number is undefined.
