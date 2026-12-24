양자 회로를 250만 번 측정한 기록이 있다. 에너지를 더 정확히 알고 싶다면 회로를 새로 짜서 다시 측정할까, 손에 있는 기록을 다른 방법으로 풀어 볼까?

Ricci와 Dobrautz는 전자가 고리 모양으로 연결된 22개 자리 사이를 오가는 반채움 허바드 모형에서 두 방법을 모두 시험했다.<span class="citation">[<a href="#ref-1">1</a>]</span> 표본 기반 양자 대각화(SQD)에서는 양자 회로가 전자 배치의 후보를 뽑고, 고전 컴퓨터가 그 배치들로 나타낼 수 있는 가장 낮은 에너지를 구한다. 연구진은 회로를 바꿔 더 다양한 배치를 뽑는 한편, 적은 배치로도 바닥상태를 잘 나타낼 수 있도록 에너지 계산에 쓰는 연산자도 바꿨다. 두 변화를 결합한 방법을 TC-SQD라고 부른다.

전자가 이웃 자리로 이동하는 진폭을 t, 두 전자가 한 자리를 차지할 때 드는 에너지를 U라 하자. U가 3t일 때 IBM의 ibm_phoenix에서 회로마다 50만 번씩 다섯 차례 측정한 기록을 합쳤다. 기존 SQD로 구한 에너지는 베테 안자츠(Bethe ansatz)로 계산한 기준값에서 1.354t만큼 벗어났다. 회로만 바꾸면 오차가 1.730t로 커졌고, 회로와 계산법을 모두 바꾸면 0.357t로 줄었다. 그런데 **기존 회로의 기록에 새 계산법을 적용했을 때 0.188t로 가장 가까웠다.**

같은 기록을 썼는데 왜 계산 결과가 달라질까? 스핀별 전자 수가 맞지 않는 측정값을 복원할 때 연구진은 각 궤도에 전자가 있을 확률을 이용했다. 이 확률도 새 연산자로 다시 계산한다. 그러자 총운동량이 0인 서로 다른 전자 배치의 수가 108,899개에서 109,080개로 달라졌다.<span class="citation">[<a href="#ref-2">2</a>]</span>

[앞서 살펴본 변분 원리](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에 따르면 원래 해밀토니안을 일부 배치에서 정확히 대각화한 최저 에너지는 참값보다 낮아질 수 없다.<span class="citation">[<a href="#ref-3">3</a>]</span> 변환한 연산자는 비에르미트라서 일부 배치만 쓰면 이 보장이 사라진다. 여기서 비교할 값은 기준 에너지까지의 거리다. 그 거리로 보면 격자 여섯 종류에 U/t를 1과 3으로 두고 계산한 12개 조건 중 9개에서 TC-SQD가 가장 정확했다. 나머지는 U가 3t인 14, 18, 22개 자리의 고리였다. 세 경우 모두 기존 회로의 표본을 다시 쓰는 쪽이 더 정확했다.

**원호 2쪽 정정.** 논문 본문과 원호는 두 단계를 함께 바꿨을 때 오차가 10~1,000배 줄었다고 요약한다. 그림 6의 공개 수치로 기존 오차를 새 오차로 나누면 22개 자리에서 U가 3t일 때 약 3.79배다. 원호에 나온 표본 변경 효과 1.1~3배도 이 사례에서는 반대로 나타났다. 그림에는 조건마다 최대 측정 횟수에서 두 단계를 바꾼 방식이 기존 SQD보다 가장 유리했던 실행을 실었다. 평균적인 개선 폭이나 계산 속도를 보여 주지는 않는다.<span class="citation">[<a href="#ref-1">1</a>,<a href="#ref-2">2</a>]</span>

## 참고문헌

<span id="ref-1">[1]</span> E. Ricci and W. Dobrautz, Sample-based quantum diagonalization of similarity-transformed Hamiltonians for strongly correlated systems, [arXiv:2612.37285v1](https://arxiv.org/abs/2612.37285v1) (2026), [Fig. 6](https://arxiv.org/pdf/2612.37285v1#page=9).

<span id="ref-2">[2]</span> W. Dobrautz, Data and scripts for “Sample-Based Quantum Diagonalization of Similarity-Transformed Hamiltonians for Strongly Correlated Systems”, version v1.0.0, [Zenodo](https://doi.org/10.5281/zenodo.25506859) (2026), [Fig. 6 data](https://github.com/AI-4-Quantum/tc-sqd-data/blob/v1.0.0/fig6_hw_bars/data/points_paper.json) and [plotting code](https://github.com/AI-4-Quantum/tc-sqd-data/blob/v1.0.0/fig6_hw_bars/script/fig_hw_bars.py).

<span id="ref-3">[3]</span> 김현중, VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/) (2026).

## 작성·검증

원호는 2026년 12월 24일자다. 편집부(AEDAUT)는 같은 날 한영 편집글을 쓰고 추가 근거를 확인했다. 원호 양 언어판과 논문 그림 6, 보충자료 표 S1, 공개 데이터와 작도 코드를 대조했다. 별도 AI 에이전트도 12개 조건의 오차비와 22자리 고리에서 U/t = 3일 때의 계산표 두 개를 독립적으로 검산했다. 장치 실험이나 사람 독자 평가는 수행하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
