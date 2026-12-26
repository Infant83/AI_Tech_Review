[두 레지스터 사이에서 스핀을 옮긴 실험](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_spin-shuttling-shared-control/)을 다룰 때, 우리는 이동을 마친 뒤에도 두 스핀의 얽힘이 남았는지 살폈다. 이번에는 이동 경로를 고르는 단계로 돌아가 보자. 게르마늄 양자점 사이를 지나는 정공의 스핀이 얼마나, 어느 축을 중심으로 회전할지 미리 알 수 있을까?<span class="citation">[<a href="#ref-1">1</a>]</span>

양자점에 걸어 주는 전압을 바꾸면 정공이 한쪽에 몰리기도 하고 이웃으로 넘어가기도 한다. 이렇게 전하가 어디에 얼마나 모이는지를 그린 것이 전하 안정도 그림이다. 스핀과 궤도 운동이 결합하면 스핀이 뒤집히며 건너가는 경로도 생긴다. 이 결합은 전기장으로 조절할 수 있다. 2022년 He Liu 연구진은 게르마늄 이중 양자점에서 전류가 흐르는 조건을 분광법으로 조사해 그 변화를 관측했다.<span class="citation">[<a href="#ref-2">2</a>]</span>

Jacob Taylor 연구진은 양자점 네 개를 정사각형으로 놓은 모형에서 자기장의 세기를 바꿔 가며 전하 안정도 그림을 계산했다. 이 그림으로 훈련한 신경망은 새 모의 자료에서도 스핀 반전의 세기를 정하는 각도 θ를 잘 추정했다. 예측값과 모형에 넣은 값을 비교한 결정계수 R²는 0.9428이었다. 그런데 같은 종류의 그림으로 회전축의 방향 φ를 맞히는 시험에서는 평균값을 답하는 수준에 머물렀다.<span class="citation">[<a href="#ref-1">1</a>]</span>

회전을 되돌릴 때는 어느 축을 중심으로 돌았는지도 알아야 한다. 연구진이 자기장을 비스듬히 거는 조건을 더하고 θ의 범위도 넓히자 φ의 결정계수는 0.78로 올랐다. 두 조건이 함께 바뀌었다. 실제 칩에서 측정 방향을 하나 더 늘릴 가치가 있는지 알려면 같은 범위의 θ에서 두 방법을 겨뤄 봐야 한다.<span class="citation">[<a href="#ref-1">1</a>]</span>

Rodrigo Dourado 연구진이 마요라나 상태를 조사한 모형에서도 신호의 어느 부분을 읽느냐가 중요했다. 보조 양자점의 에너지를 바꾸면서 전자 수가 짝수일 때와 홀수일 때의 양자 정전용량을 각각 계산했다. 두 곡선이 같은 자리에서 정점에 이르러도 높이는 달라질 수 있었다. 두 바닥상태의 에너지가 같아도 한쪽 끝에서 두 마요라나 모드가 겹칠 수 있기 때문이다.<span class="citation">[<a href="#ref-3">3</a>]</span> 우리가 소자 보정에 앞서 먼저 묻고 싶은 것은 이것이다. 똑같은 답을 내놓는 두 소자를 구별하려면 신호에서 무엇을 더 읽어야 할까?

## 참고문헌

<ol class="reference-list"><li id="ref-1">J. R. Taylor, K. Laubscher, and S. Das Sarma, <a href="https://doi.org/10.1103/tzgq-ndgn">Predicting spin-orbit coupling in hole spin qubit arrays with vision-transformer-based neural networks on a generalized Hubbard model</a>, Phys. Rev. B <strong>114</strong>, 334110 (2026).</li><li id="ref-2">H. Liu, T. Zhang, K. Wang, F. Gao, G. Xu, X. Zhang, S.-X. Li, G. Cao, T. Wang, J. Zhang, X. Hu, H.-O. Li, and G.-P. Guo, <a href="https://doi.org/10.1103/PhysRevApplied.17.044052">Gate-tunable spin-orbit coupling in a germanium hole double quantum dot</a>, Phys. Rev. Appl. <strong>17</strong>, 044052 (2022).</li><li id="ref-3">R. A. Dourado, R. Aguado, J. Danon, M. Leijnse, and R. Seoane Souto, <a href="https://doi.org/10.1103/jtqv-t3zk">Assessing Majorana states and qubits through quantum capacitance</a>, Phys. Rev. B <strong>114</strong>, 345421 (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)는 세 논문의 출판 초록과 [Taylor 등 저자본 v1](https://arxiv.org/html/2604.05052v1)의 표 1·그림 5 및 보충 그림 S4, [Dourado 등 저자본 v1](https://arxiv.org/html/2606.21580v1)의 그림 2와 S3을 대조했다. 같은 각도 범위에서의 비교는 편집부의 제안이다. 모형을 다시 학습시키거나 실험을 재현하지 않았다. 별도 인적 감수는 없었다. {{AI_MODEL_DISCLOSURE}}
