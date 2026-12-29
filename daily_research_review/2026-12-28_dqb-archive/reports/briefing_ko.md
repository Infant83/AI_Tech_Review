IBM Kingston에서 16큐비트 회로 두 개를 각각 두 가지 방법으로 측정했다. 한쪽은 회로를 통째로 실행하고, 다른 쪽은 회로를 잘라 각 조각의 측정값으로 스핀 쌍들의 상관(ZZ)을 복원했다. 두 회로 사례 모두 연구진이 미리 고른 방법으로 잰 ZZ 항의 오차가 더 컸다. 그런데 에너지를 합산하자 두 번 다 그 방법이 더 정확했다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

에너지에는 자기장 방향의 자화(X)도 들어간다. 두 방법 모두 X는 회로를 자르지 않고 측정했다. **같은 방법으로 측정해도 같은 표본을 쓰지는 않았다.** 연구진은 방법마다 측정 횟수를 따로 배분하고 결과도 따로 뽑았다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

039번 회로에서 두 항이 정규화한 블록 내부 에너지에 보탠 오차를 따라가 보자. 회로를 자르자 ZZ 오차는 0.004465에서 0.006745로 커졌다. 반면 X 오차는 0.025071에서 0.021338로 줄었다. 네 값이 모두 양수여서 그대로 더하면 전체 오차는 0.029536에서 0.028083으로 줄어든다. 이 한 번의 관측만으로 회로를 자른 덕에 X가 더 정확해졌다고 말할 수는 없다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

앞서 오류완화의 순이득을 따질 때는 같은 비용으로 얻는 정확도를 물었다 <span class="citation">[<a href="#ref-2">2</a>]</span>. 이번에는 어느 항에서 차이가 났는지도 보자. 시간 조건을 충족한 12·16큐비트 네 비교에서 선택한 방법의 합산 과금량은 늘 회로를 통째로 실행할 때보다 63.36% 많았다. 네 비교 모두 전체 절대오차 차이의 조건부 95% 구간에 0이 들어갔다 <span class="citation">[<a href="#ref-1">1</a>]</span>. 다음에 같은 비용으로 비교한다면 X 측정값 한 묶음을 양쪽에 공통으로 썼을 때도 순위가 유지되는지 먼저 확인하고 싶다.

## 참고문헌

<span id="ref-1">[1]</span> M. Tsymbalista and I. Katernyak, When Is a Fixed Measurement Strategy Enough? Direct and Cut Execution for Pauli Groups under a Shared Time Budget, [arXiv:2612.40957v1](https://arxiv.org/abs/2612.40957v1) (2026), Sec. 5.6, Fig. 4 and Tables S1–S2.

<span id="ref-2">[2]</span> H.-J. Kim, 오류완화는 언제 순이득을 내는가, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/) (2026), 3절.

## 작성과 검증

원호 발행일, 한영 편집글 작성일과 추가 근거 확인일은 2026년 12월 28일이다. 편집부(AEDAUT)는 한영 원호를 대조하고 프리프린트의 표에서 두 항의 오차 합과 과금량 차이를 검산했다. 별도 AI 에이전트가 원 논문과 해석을 독립적으로 대조했다. 장치 실험을 재현하거나 독자 평가를 하지는 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성·검증 방법](https://infant83.io/AI_Tech_Review/methods/)
