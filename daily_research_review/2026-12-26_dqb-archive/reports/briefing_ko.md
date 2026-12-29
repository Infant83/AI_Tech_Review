산화알루미늄을 한 층씩 쌓는 공정에서 트리메틸알루미늄과 오존이 반응하면, 같은 중간체에서 메틸기가 옮겨 갈 수도, 수소가 옮겨 갈 수도 있다. Provazza 연구진은 원자 사이의 상호작용을 계산하는 두 힘장으로 이 갈림길을 살폈다. 하나는 보정한 밀도범함수이론(DFT)으로 계산한 에너지와 힘을 배웠고, 다른 하나는 같은 자료에 고정밀 에너지를 더해 배웠다. 두 힘장이 500 K에서 예측한 자유에너지 장벽을 비교했다. 고정밀 자료를 더하자 메틸 이동 장벽은 1.49 kcal/mol 낮아졌다. 수소 이동 장벽은 7.23 kcal/mol 높았다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

어느 쪽 예측을 더 믿을 수 있을까? 학습과 모델 선택에서 빼 둔 고정밀 값 117개로 두 힘장을 평가했다. 고정밀 자료를 더한 쪽에서 상대에너지의 가중 평균절대오차가 6.1에서 3.5 kcal/mol로 줄었다. 그런데 별도의 시험 자료에 담긴 구조 2,383개에서 힘의 각 성분을 DFT와 비교한 평균절대오차는 28에서 263 meV/Å로 커졌다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

앞서 [머신러닝 포스필드](https://infant83.io/AI_Tech_Review/reviews/2026-11-06_machine-learning-force-fields/)에서 본 것처럼 원자에 작용하는 힘은 원자를 조금 움직였을 때 에너지가 어느 방향으로 얼마나 빠르게 변하는지에 달려 있다 <span class="citation">[<a href="#ref-2">2</a>]</span>. 두 위치의 에너지 차이가 맞아도 그 사이의 기울기는 다를 수 있다. 이번 비교에는 한 가지 사정이 더 있다. 에너지를 채점할 때는 고정밀 계산을 썼지만 힘의 기준은 여전히 DFT였다. 이 차이만으로 고정밀 자료를 추가한 힘장이 실제 힘에서 더 멀어졌다고 판정할 수 없다.

양자 장치의 몫도 자료 개수만으로는 가늠하기 어렵다. 고정밀 학습값 941개 가운데 양자 장치의 측정 기록을 활용한 것은 다섯 개다. 하지만 연구진은 이 다섯 값으로 만든 에너지 차이에 고정밀 손실 가중치의 3분의 1을 배정했다 <span class="citation">[<a href="#ref-1">1</a>]</span>. 그 비중이 예측 개선의 3분의 1을 뜻하지는 않는다. 내가 먼저 보고 싶은 비교는 같은 다섯 구조의 값을 전적으로 고전적인 계산으로 바꾸고 학습 가중치를 유지했을 때도 두 경로의 장벽이 이만큼 달라지는지다.

## 참고문헌

<span id="ref-1">[1]</span> J. Provazza, P. Lyngby, A. Marefat Khah, C. Egeberg, A. Hocken, J. Goings, L. Zhao, M. Roetteler, S. Smidstrup, and C. Chen, Quantum-enhanced machine-learned force fields: A hybrid end-to-end workflow for precursor design in semiconductor atomic layer deposition, [arXiv:2612.40116v1](https://arxiv.org/abs/2612.40116v1) (2026), [Table 1](https://arxiv.org/html/2612.40116v1#Sx1.T1), [Eq. (S7)](https://arxiv.org/html/2612.40116v1#as1_Sx6.E7), [Supplementary Table 14](https://arxiv.org/html/2612.40116v1#as1_Sx6.T14) and [Table 15](https://arxiv.org/html/2612.40116v1#as1_Sx6.T15).

<span id="ref-2">[2]</span> 김현중, 머신러닝 포스필드: 원자 사이의 힘에서 물질의 성질까지, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-06_machine-learning-force-fields/) (2026).

## 작성·검증

원호는 2026년 12월 26일자다. 편집부(AEDAUT)는 같은 날 한영 편집글을 쓰고 추가 근거를 확인했다. 원호 두 판과 논문 표·보충자료를 대조하고 두 장벽의 차이를 계산했다. 별도 AI 에이전트가 학습 가중치, 시험 자료와 기존 글의 설명을 독립적으로 확인했다. 원호 제작 모델은 확인되지 않았다. 장치 실험, 힘장 학습, 독자 실험은 수행하지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
