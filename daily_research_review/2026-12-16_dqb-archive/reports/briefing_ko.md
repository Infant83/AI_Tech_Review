+1과 −1을 67개 늘어놓고 이 수열의 복사본을 오른쪽으로 한 칸 밀어 보자. 겹친 자리에서 부호가 같으면 1을 더하고 다르면 1을 뺀다. 두 경우가 비슷한 횟수로 나타나면 합은 0에 가깝다. 한 칸부터 66칸까지 이렇게 구한 합을 각각 제곱해 더한 값이 수열의 점수다. 어떤 거리로 밀어도 원래 수열과의 상관값이 0에 가까울수록 점수가 낮아진다.<span class="citation">[<a href="#ref-1">1</a>]</span>

Machiraju와 Sreekuttan L S는 특정한 대칭 조건을 만족하는 수열만 뽑도록 양자 회로를 설계했다. 가운데 자리를 기준으로 좌우 한 칸의 부호는 서로 반대이고, 두 칸은 같고, 세 칸은 다시 반대다. 연구진은 점수 계산식에서 영향이 큰 항 40개를 골라 계수를 회로에 넣었다. 대조 회로에서는 같은 항의 계수에 무작위로 +1이나 −1을 곱했다. 두 회로가 쓰는 2큐비트 게이트 수는 같았다.<span class="citation">[<a href="#ref-1">1</a>]</span>

IBM의 킹스턴(ibm_kingston) 장치에서 조건별로 14만 번씩 수열을 뽑아 전체 식으로 채점했다. 문제의 계수를 넣은 쪽이 평균 2,123.5점으로 대조군의 2,141.8점보다 낮았다. 그런데 **한 개만 남기면 선택이 바뀐다.** 두 조건에서 가장 낮은 점수는 각각 553점과 465점이었다. 다른 장치인 페즈(ibm_fez)에서도 평균은 같은 방향으로 움직였고, 최저점은 각각 505점과 489점이었다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[앞서 분자 18개 중 세 개를 고른 실험](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_dwave-molecular-inverse-design-benchmark/)에서도 비슷한 갈림길이 있었다. 밀도범함수이론(DFT)으로 계산한 분자 궤도 에너지 간격이 목표인 6.0 eV에서 얼마나 벗어나는지 살폈다. 가능한 조합을 모두 따져 선택 점수를 최적화한 세 분자는 평균 오차가 0.620 eV로, D-Wave 양자 장치가 고른 세 분자의 0.761 eV보다 작았다. 목표에 가장 가까운 분자는 양자 장치가 고른 쪽에 있었다. 오차는 0.1192 eV였다.<span class="citation">[<a href="#ref-2">2</a>]</span>

이 결과만으로 어느 회로가 좋은 수열을 더 자주 낼지는 알기 어렵다. 수열 하나만 있어도 쓸 수 있는 경우라면, 먼저 용도에 맞는 점수 상한을 정해 두자. 14만 번씩 여러 차례 새로 뽑아 **그 상한을 만족하는 수열이 하나라도 나온 묶음의 비율**을 비교할 수 있다. 뽑은 수열을 고전 컴퓨터로 더 다듬는다면, 같은 탐색 시간을 주고 그 비율이 어떻게 달라지는지도 따로 잴 수 있다.

## 참고문헌

<span id="ref-1">[1]</span> K. Machiraju and Sreekuttan L S, BloqSeed: a matched-control hardware test of a quantum seeding stage for low-autocorrelation binary sequences up to N = 67, [arXiv:2612.22202v1](https://arxiv.org/abs/2612.22202v1) (2026).

<span id="ref-2">[2]</span> 김현중, D-Wave 분자 역설계 실험: QPU가 고른 후보를 DFT까지 확인해 보니, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_dwave-molecular-inverse-design-benchmark/) (2026).

## 작성·검증

원호는 2026년 12월 16일자다. 편집부(AEDAUT)는 같은 날 웹 편집글을 쓰고 추가 근거를 확인했다. 원호 두 쪽과 BloqSeed 프리프린트의 식 (1), 표 2·4, 기존 분자 설계 리뷰의 그림 6 설명과 계산 결과를 대조했다. 독립 과학 감수에서 회로 조건과 수치표를 확인했다. 장치 실험은 후보를 뽑는 단계까지이며, 묶음별 성공률을 후속 탐색 전후로 비교하는 방법은 편집부의 제안이다. 실험을 재현하거나 사람 독자 평가를 수행하지 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
