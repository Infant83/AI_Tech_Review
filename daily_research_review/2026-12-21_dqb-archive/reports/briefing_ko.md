측정 기회가 500만 번이라면 그중 얼마를 이미 답을 아는 문제에 쓸까? Zhang 등은 초전도 큐비트 세 개로 두 스핀의 움직임을 모사하면서 이 선택을 했다.<span class="citation">[<a href="#ref-1">1</a>]</span> 알고 싶은 것은 두 스핀 사이의 결합이 시간에 따라 달라질 때, 시각 π/4에 첫 스핀을 Z축으로 측정하면 평균이 얼마인가였다.

연구진이 쓴 무편향 무작위 회로 컴파일러(URCC)는 시간 진화를 나타내는 전개식에서 회로를 뽑고 측정값마다 가중치를 달리해 평균을 낸다. 장치에서 돌릴 회로 중 겹치는 것을 합치면 74개다. 연구진은 각 회로에서 일부 회전 게이트를 바꿔 고전 컴퓨터로 답을 계산하기 쉬운 회로를 네 개씩 만들었다. 그 296개를 실제로 측정하면 이상적인 값과 장치가 내놓은 값을 짝지을 수 있다.

이 짝들을 이용해 직선 하나를 맞추고, 그 직선으로 원래 회로의 측정값을 보정했다. 이른바 **클리퍼드 피팅**에는 원래 회로와 변형한 회로가 같은 잡음 모형을 따른다는 가정이 들어 있다. 총 500만 회 안에서 측정을 나눠 썼을 때 원래 약 0.25였던 오차가 판독 오류를 완화하면 약 0.10으로, 피팅까지 적용하면 약 0.07로 줄었다.

[오류완화의 순이득을 다룬 글](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/)에서는 추가 측정에 드는 비용을 물었다.<span class="citation">[<a href="#ref-2">2</a>]</span> 이번에는 측정 횟수를 고정해도 준비할 회로가 74개에서 370개로 늘었다. 비교 대상인 cQDRIFT-4는 피팅 없이 회로 224개를 썼다. 두 방식 모두 회로당 CZ 게이트는 최대 여덟 개였다. 두 방식이 같은 오차에 도달하는 데 걸리는 시간을 견주려면 보정용 회로를 컴파일하고 장치에 올리는 시간도 재야 한다.

## 참고문헌

<span id="ref-1">[1]</span> X.-M. Zhang, C.-K. Hu, Z. Huo, C.-L. Liu, G.-X. Xie, G.-T. Hu, Y. Zhou, R.-Y. Zhou, H.-L. Yuan, K. Liu, Y. Li, Y. Shen, S. Liu, D. Tan, D. Yu, and X. Yuan, Unbiased quantum simulation of time-dependent many-body dynamics, [npj Quantum Inf.](https://doi.org/10.1038/s41534-026-01432-7) (2026), published online December 17, article in press.

<span id="ref-2">[2]</span> 김현중, 오류완화는 언제 순이득을 내는가, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/) (2026).

## 작성·검증

원호는 2026년 12월 21일자다. 편집부(AEDAUT)는 12월 21일에 이 글을 쓰고 추가 근거를 확인했다. 한영 원호와 출판 전 교정본의 그림 5, 방법 절 및 식 (25)를 확인했다. 논문에서 수치가 엇갈리는 cQDRIFT-5 회로 수는 비교에서 제외했다. 별도 에이전트가 주요 비교 조건과 수치를 대조했다. 연구 재현과 사람 독자 평가는 하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
