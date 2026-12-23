삼각형의 꼭짓점을 빨강과 파랑으로 칠하고, 양 끝의 색이 다른 변마다 1점씩 받자. 두 변에서 점수를 얻고 나면 나머지 한 변의 양 끝은 반드시 같은 색이다. [양자 회로를 읽는 물리학](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/)의 계산 도구에서 해 볼 수 있는 이 문제의 만점은 2점이다.<span class="citation">[<a href="#ref-1">1</a>]</span> 전체 변의 개수인 3으로 나누면 최적해를 찾아도 성적표에는 0.667이 찍힌다.

Im과 Park의 프리프린트에도 이런 성적표가 나온다.<span class="citation">[<a href="#ref-2">2</a>]</span> 저자들이 푼 가중 MaxCut에서는 간선의 양 끝이 서로 다른 집합에 속하면 그 간선의 가중치만큼 점수를 얻는다. 여기서는 모든 가중치가 양수다. 저자들은 얻은 점수를 모든 간선의 가중치 합으로 나눴다. 정점마다 이웃이 셋인 무작위 64정점 그래프 열 개에서 고전 국소 탐색을 거친 뒤의 평균은 IBM 양자 장치와 고전 계산을 결합한 IQP-IKQS가 0.9316, 고전 알고리즘인 Goemans–Williamson이 0.9272였다. 문제마다 실제 최적값을 분모로 쓰면 평균은 이보다 높아질 수 있다.

154정점으로 옮기자 Goemans–Williamson이 열 번 모두 1을 받았다. IBM Kingston 장치에서 가져온 연결망이 **이분 그래프**였기 때문이다. 이웃끼리 색이 다르도록 두 가지 색만으로 끝까지 칠할 수 있다. 양쪽 색을 갈라놓으면 가중치를 어떻게 뽑아도 모든 간선에서 점수를 얻는다.

두 실험 사이에는 정점 수와 함께 만점에 이르는 조건도 바뀌었다. 규모가 커질 때 계산법의 성능이 어떻게 달라지는지 보려면, 64정점에서 쓴 무작위 3-정규 그래프를 더 크게 만들어 같은 목표 점수에 도달하는 시간을 재고 싶다.

## 참고문헌

<span id="ref-1">[1]</span> 김현중, 양자 회로를 읽는 물리학, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/) (2026).

<span id="ref-2">[2]</span> C. Im and D. K. Park, Krylov-based quantum sampling for combinatorial optimization, [arXiv:2612.28270v1](https://arxiv.org/abs/2612.28270v1) (2026).

## 작성·검증

원호는 2026년 12월 19일자다. 편집부(AEDAUT)는 12월 21일에 이 글을 쓰고 추가 근거를 확인했다. 한영 원호와 논문 표 III·IV의 국소 탐색 후 평균을 확인했다. 삼각형의 점수는 설명용 계산이며, 같은 종류의 그래프를 키워 보는 비교는 제안이다. 별도 에이전트가 주요 비교 조건과 수치를 대조했다. 연구 재현과 사람 독자 평가는 하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
