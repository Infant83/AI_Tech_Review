1,7-아줄렌퀴논의 원자핵을 제자리에 두고 전자 하나를 더한다. 전자를 받은 음이온의 에너지에서 중성 분자의 에너지를 빼면 이 구조에서의 환원 에너지가 나온다. 두 값을 모두 30 meV씩 높게 계산했다면 뺄셈을 하는 순간 그 오차가 사라진다. 실제 분자 계산에서는 이런 상쇄가 얼마나 클까?

Wang 등은 중성 분자와 음이온에서 서로 대응하는 궤도 여섯 개를 골랐다. 각 상태에 맞춰 따로 최적화한 12큐비트 2층 회로를 고전 컴퓨터로 잡음 없이 모사했다. 회로에서 전자 배치를 상태마다 2만 5천 번씩 뽑고, 표본에 나타난 배치들로 범위를 좁혀 각 상태의 최저 에너지를 계산했다. 기준값은 각 상태에서 같은 여섯 궤도 안의 가능한 배치를 모두 써서 구했다.<span class="citation">[<a href="#ref-1">1</a>]</span>

연구진은 초기값을 바꿔 가며 회로 세 쌍을 준비했다. 각 쌍에서는 회로를 고정한 채 열두 번씩 표본을 새로 뽑았다. 이렇게 얻은 36쌍에서 중성 분자의 에너지가 기준값에서 가장 많이 벗어난 폭은 50.98 meV였다. 그런데 **환원 에너지의 오차는 어느 시행에서도 26.62 meV를 넘지 않았다.**<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

연구진이 정한 43.4 meV는 36회 전체의 오차를 제곱해 평균한 뒤 다시 제곱근을 취한 값(RMSE)에 적용하는 기준이다. 중성 분자의 RMSE는 40.11 meV였지만 일곱 번은 오차가 43.4 meV를 넘었다. 그중 50.98 meV나 빗나간 한 번을 보자. 그때도 음이온의 오차와 중성 분자의 오차 사이 거리는 26.62 meV 이하였다. 그러려면 음이온 쪽도 같은 방향으로 적어도 약 24.36 meV 빗나가야 한다. 50.98에서 26.62를 뺀 값이다. 두 최댓값이 다른 시행에서 나왔더라도 최소한 이만큼은 상쇄됐다.

그렇다면 전자를 받으면 분자의 에너지가 올라갈까, 내려갈까? 여섯 궤도 안에서 구한 기준값은 +0.3301 eV다. 36번 중 가장 큰 오차를 반영해도 부호는 양수다. 그런데 연구진이 이 기준값에 여섯 궤도 밖의 전자 상관 효과를 2차 섭동 이론(MP2)으로 추정해 더하자 −0.6826 eV가 나왔다.<span class="citation">[<a href="#ref-2">2</a>]</span> 같은 회로에서 표본을 더 뽑으면 첫 번째 값에 얼마나 가까워지는지 살필 수 있다. 두 번째 값이 실제 분자를 더 잘 설명하는지는 별도로 검증해야 한다.

[앞선 VQE 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에서는 유기 발광 다이오드(OLED) 분자의 단일항과 삼중항 사이 에너지 간격에서도 두 상태의 오차가 더해지거나 상쇄될 수 있다고 짚었다.<span class="citation">[<a href="#ref-3">3</a>]</span> 퀴논에서는 전자 수가 바뀌고, 여기서는 전자 수가 같은 두 스핀 상태를 비교한다. OLED 후보를 간격 순으로 고를 때는 각 분자의 두 상태 에너지를 간격 옆에 나란히 적어 두고 싶다. 계산에 넣는 궤도를 늘렸을 때 두 에너지가 함께 움직여 간격이 유지되는지, 한쪽만 크게 움직여 후보 순위까지 바뀌는지 볼 수 있기 때문이다.

## 참고문헌

<span id="ref-1">[1]</span> J. Wang, F. Zhang, W. Cao, D. Wang, B. Lei, M. Ji, and K. A. Soliman, Quantum-circuit simulations of quinone reduction in charge-state-aligned active spaces, [arXiv:2612.24440v1](https://arxiv.org/abs/2612.24440v1) (2026).

<span id="ref-2">[2]</span> J. Wang, F. Zhang, W. Cao, D. Wang, B. Lei, M. Ji, and K. A. Soliman, [Supporting Information](https://arxiv.org/src/2612.24440v1/anc/supporting_information.pdf) for Ref. [1], Tables S7, S20, S23, and S36 (2026).

<span id="ref-3">[3]</span> 김현중, VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/) (2026).

## 작성·검증

원호는 2026년 12월 17일자다. 편집부(AEDAUT)는 같은 날 이 글을 작성하고 추가 근거를 확인했다. 원호 두 쪽과 프리프린트 식 (1)·그림 3·본문 II.3, 보충표 S7·S20·S23·S36, VQE 리뷰의 여기상태 논의를 대조했다. 독립 과학 감수에서 표본 조건과 최댓값을 확인했다. 24.36 meV는 편집부가 반올림된 두 값으로 계산한 하한이다. OLED 후보 순위 점검은 후속 제안이다. 연구 재현이나 사람 독자 평가는 수행하지 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
