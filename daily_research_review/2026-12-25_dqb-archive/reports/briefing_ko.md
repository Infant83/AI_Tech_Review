스핀 세 개를 같은 축으로 재면 각각 위나 아래를 가리킨다. 첫째와 둘째가 같고 둘째와 셋째도 같다면 첫째와 셋째는 반드시 같다. 여러 번 측정해 각 쌍이 같은 방향을 가리킨 비율만 남겨도 이 규칙의 흔적은 사라지지 않는다. 앞의 두 쌍이 각각 90%씩 일치했다면 나머지 한 쌍도 적어도 80%는 일치해야 한다. 앞의 두 쌍 중 한 쌍이라도 어긋난 측정은 전체의 20%를 넘을 수 없기 때문이다.

Pérez 연구진은 원통 모양으로 연결한 스핀 64개의 양자 어닐링을 고전 컴퓨터로 모사했다. 일부가 겹치는 작은 영역을 따로 계산하고 그 결과를 합치는 방법(Log OC-CCS)을 썼다. 어닐링 시간 7 ns에서 스핀 2,016쌍의 상관관계를 기준 계산과 견준 평균 상대오차는 0.4258%였다. 그런데 **결합을 무작위로 정한 표본 20개 중 3개에서 세 스핀이 지켜야 할 확률 조건이 깨졌다.** 앞의 90%는 원리를 설명하기 위한 예다. 연구진은 스핀 세 개를 고르는 모든 조합에서 쌍별 일치와 불일치에 관한 네 가지 확률 조건을 검사했다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[앞서 살펴본 72스핀 사례](https://infant83.io/AI_Tech_Review/reviews/2026-09-04_quantum-advantage-evidence-ledger/)에서는 양자 장치의 측정값을 기준으로 삼았다.<span class="citation">[<a href="#ref-2">2</a>]</span> 이번 원통의 기준은 스핀 사이의 상관을 담을 수 있는 크기를 제한한 행렬곱상태(MPS) 계산이다. 기준을 바꾸면 평균 오차도 바뀔 수 있다. 반면 세 쌍의 확률이 서로 모순되는지는 기준값을 몰라도 가려낼 수 있다.

계산을 더 정교하게 해도 답이 거의 움직이지 않을 때는 어떨까. dos Reis는 127큐비트 킥 이징 회로의 열 번째 단계에서 62번 큐비트의 Z 기댓값을 계산했다. 계수의 절댓값이 큰 파울리 항부터 3천 개, 5천 개, 7천 개까지 남겨 세 번 계산했다. 양 끝점을 뺀 회전각 15곳에서 각각 세 추정값의 최댓값과 최솟값 차이는 0.02 이내였다. 그런데 마지막 값을 항을 자르지 않은 계산과 대조하자 최대 절대오차는 0.115였다.<span class="citation">[<a href="#ref-3">3</a>]</span>

스핀 모사를 맡긴다면 평균 오차 옆에 두 가지를 더 적어 달라고 하겠다. 어떤 측정 기록으로도 설명할 수 없는 상관관계가 몇 표본에서 나왔는지, 독립적으로 답을 구할 수 있는 작은 문제에서 계산을 멈춘 순간 실제 오차가 얼마였는지다. 첫 검사를 통과해도 두 번째 질문은 남는다.

## 참고문헌

<span id="ref-1">[1]</span> F. T. B. Pérez, P. Bermejo, and M. Cerezo, Classical Simulation of Quantum Annealing via Coherent Cores, [arXiv:2612.39709v1](https://arxiv.org/abs/2612.39709v1) (2026), [Table III](https://arxiv.org/html/2612.39709v1#A6.T3) and [Eq. (41)](https://arxiv.org/html/2612.39709v1#A7.E41).

<span id="ref-2">[2]</span> 김현중, 양자 우위의 경계는 계속 다시 그려진다, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-04_quantum-advantage-evidence-ledger/) (2026).

<span id="ref-3">[3]</span> R. dos Reis, When convergence tests mislead: Truncated simulations of the 127-qubit kicked-Ising circuit graded against exact values through ten steps, [arXiv:2612.39638v1](https://arxiv.org/abs/2612.39638v1) (2026), [Table II](https://arxiv.org/html/2612.39638v1#S3.T2) and [stopping-rule data](https://github.com/rmsreis/kicked-ising-classical-limits/blob/d8739a9e4f627647b287cd5dbf036884f611c8f8/results/stopping.json).

## 작성·검증

원호는 2026년 12월 25일자다. 편집부(AEDAUT)는 같은 날 한영 편집글을 쓰고 추가 근거를 확인했다. 두 언어의 원호와 프리프린트의 표·부록을 대조했다. 별도 AI 에이전트가 세 스핀의 확률 조건과 계산 중단 규칙의 공개 코드·수치를 독립적으로 확인했다. 장치 실험과 모사를 재현하거나 독자 실험을 하지는 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
