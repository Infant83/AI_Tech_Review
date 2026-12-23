철 원자 넷과 황 원자 넷이 모인 [4Fe–4S] 클러스터에서, 전자는 어느 궤도에 들어갈까? Kodali 등은 IBM 양자 장치로 전자의 점유 패턴을 여러 번 측정했다. 전자 수가 맞지 않는 측정값을 보정해도 한 회차에 얻은 패턴은 계산에 포함한 궤도에서 스핀별로 가능한 패턴의 약 2%였다. 그런데 두 회차 만에 연구진은 95%라는 목표에 도달했다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[분자를 계산하는 두 컴퓨터](https://infant83.io/AI_Tech_Review/reviews/2026-11-10_qunova-hivqe-quantum-chemistry/)에서는 양자 장치가 전자 배치 후보를 제안하고 고전 컴퓨터가 그중 일부를 골라 에너지를 구하는 과정을 살폈다.<span class="citation">[<a href="#ref-2">2</a>]</span> 이번 연구에서는 고전 컴퓨터가 한 측정에서 얻은 위쪽 스핀의 점유 패턴을 다른 측정에서 얻은 아래쪽 스핀의 패턴과 짝지었다. 이렇게 두 회차의 패턴을 모아 조합하면 양자 장치가 한 번도 보여 주지 않은 전자 배치까지 후보에 오른다.

후보 중에서 PrOSCI라는 방법으로 전자 배치 300만 개를 골라 에너지를 구해도, 선택에서 빠진 배치가 에너지에 미치는 영향이 남는다. 연구진은 섭동 이론으로 그 영향을 추정했다. 스핀 투영 전의 이 **2차 에너지 보정량** 가운데 모아 둔 패턴으로 만들 수 있는 배치의 몫이 95%였다. 연구진이 이 비율을 보고 내린 결정은 측정을 여기서 멈추자는 것이었다.

그 결정은 얼마나 좋았을까? 모든 패턴을 허용하고 똑같이 300만 개를 고른 대조 계산과 견줘 보자. 스핀을 투영하고 에너지를 보정한 뒤 두 값은 0.061밀리하트리(mEh)밖에 차이 나지 않았다. 그런데 별도로 구한 밀도행렬 재규격화군(DMRG) 기준값보다 각각 7.846 mEh와 7.785 mEh 높았다. 이 클러스터에서 후보를 더 넓게 찾아도 결과가 거의 같았다면, 이제 두 계산에 공통으로 남은 오차가 어디서 왔는지 살필 차례다.

## 참고문헌

<span id="ref-1">[1]</span> N. Kodali, S. Bhandary, D. Bhoumik, D. Vinayagamurthy, and P. Motamarri, Bridging classically selected and quantum-sampled configuration interaction through spin projection and orbital optimization, [arXiv:2612.29406v1](https://arxiv.org/abs/2612.29406v1) (2026).

<span id="ref-2">[2]</span> 김현중, 분자를 계산하는 두 컴퓨터: 양자 이득은 어디서 오는가, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-10_qunova-hivqe-quantum-chemistry/) (2026).

## 작성·검증

원호와 웹 편집글은 2026년 12월 22일자다. 편집부(AEDAUT)는 같은 날 한영 원호를 프리프린트의 표 2와 방법 절, 공개 코드 설명과 대조했다. 별도 에이전트가 주요 수치와 비교 조건을 확인했다. 원시 측정 자료는 확인하지 못했다. 실험 재현이나 사람 독자 평가는 하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
