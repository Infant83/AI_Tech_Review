전선 하나를 따라 양 끝까지 가 보자. 두 끝이 서로 다른 구역에 속하면 이 전선은 구역 경계를 한 번 가로지르는 것으로 센다. 두 구역으로 나누는 방법을 바꿔 가며 전선 1,996개 가운데 평균 몇 개가 경계를 가로지를지 계산하려면 각 전선이 그렇게 될 확률을 더하면 된다. 그 확률들을 구할 때 모든 전선을 한꺼번에 다룰 필요는 없다.

Nguyen은 정점 1,000개와 간선 1,996개가 있는 바라바시–알베르트 그래프에서 이 계산에 필요한 큐비트를 세었다.<span class="citation">[<a href="#ref-1">1</a>]</span> 두 층의 양자 근사 최적화 알고리즘(QAOA)에서 간선 하나를 골라 거꾸로 회로를 따라가면, 그 간선의 점수에 영향을 줄 수 있는 이웃은 두 걸음 안에 있다. 한 걸음 떨어진 이웃은 첫 번째 혼합층 직후에 측정해도 그 간선이 잘릴 확률은 그대로다. 측정값을 고전 비트로 남겨 다음 위상 회전을 결정하면, 큐비트는 초기화해서 다른 이웃에 쓸 수 있다.

바깥쪽 이웃을 고전 비트로 처리한 뒤 안쪽 이웃을 한꺼번에 놓으면, 가장 넓은 회로에 큐비트 140개가 필요하다. 순서를 짜서 재사용하자 간선별 최대 폭이 여섯 개로 줄었다.<span class="citation">[<a href="#ref-2">2</a>]</span> 그 대신 이웃이 138개인 간선에서는 측정과 초기화를 많게는 138번 반복하는 동안 한쪽 끝의 큐비트가 결맞음을 유지해야 한다. 실제 장치라면 이 시간을 먼저 재 볼 만하다.

[삼각형 예제](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/)로 돌아가면 작은 회로가 주는 답의 범위도 선명해진다.<span class="citation">[<a href="#ref-3">3</a>]</span> 세 변을 따로 시험하면 각 변이 잘리는 경우를 모두 볼 수 있다. 그렇다고 그 세 결과를 이어 붙여 세 변을 모두 자르는 색칠을 만들 수는 없다. **평균 점수**를 계산한 다음, 함께 성립하는 정점 1,000개의 배정을 어떻게 얻을지가 남는다.

## 참고문헌

<span id="ref-1">[1]</span> Q. C. Nguyen, Early measurement and truncation of QAOA light cones: Exact rules and worst-case error bounds, [arXiv:2612.26572v1](https://arxiv.org/abs/2612.26572v1) (2026).

<span id="ref-2">[2]</span> Q. C. Nguyen, Early measurement and truncation of QAOA light cones, v1.0, [registers_output.txt](https://github.com/ChuongQuoc1413017/qaoa-lightcone-truncation/blob/v1.0/results/registers_output.txt), commit d7c30f2db8ca (2026).

<span id="ref-3">[3]</span> 김현중, 양자 회로를 읽는 물리학, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/) (2026).

## 작성·검증

원호는 2026년 12월 20일자다. 편집부(AEDAUT)는 12월 21일에 이 글을 쓰고 추가 근거를 확인했다. 한영 원호와 프리프린트의 정리 3·표 2, 저자가 공개한 간선별 회로 폭의 집계 결과를 대조했다. 회로 폭은 자원 추정치이며 실제 장치의 실행 시간은 측정하지 않았다. 별도 에이전트가 주요 비교 조건과 수치를 대조했다. 연구 재현과 사람 독자 평가는 하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
