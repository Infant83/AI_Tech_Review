광자 보손 샘플링에서는 여러 광자가 간섭한 뒤 어느 출력으로 나오는지를 표본화한다. 입력 광자를 늘리는 일은 어렵지만, 손실과 구별 가능성이 커지면 고전 컴퓨터가 모사해야 할 간섭의 규모는 작아질 수 있다. 장치가 만드는 분포의 난도와 그 샘플 하나에 쓰는 에너지를 함께 따져야 하는 이유다. Soret 등의 새 연구는 냉각·광원·검출·제어 전력을 고전 모사의 비용과 연결해 이 문제를 계산했다.[1]

공개 저자판 v1의 최적화 모형에서는 샘플당 에너지의 교차점이 평균 유효 지표 M≈15, 실행 시간의 교차점이 M≈18에서 나타난다. 두 교차점 사이에는 광자 장치가 더 느리면서 에너지는 적게 쓰는 구간이 있다. M은 손실과 부분 구별 가능성을 포함해 정의한 지표이며 입력 광자 수가 아니다. 이 수치는 정식 논문의 공개 초록과 함께 읽은 2026년 1월 저자판에서 확인한 값이다. 정식 전문·SI와의 전면 대조는 남아 있고, 고전 알고리즘과 하드웨어 효율·광학 전송률을 바꾸면 비교도 달라진다. 별도로 제시한 24입력·51모드 장치는 이 가능성을 시험하기 위한 설계다.[1]

스핀에서는 상태를 저장하고 조작할 물리적 조건을 설계한다. McIntyre와 Loss는 실리콘 ¹²³Sb 핵의 여덟 준위에서 잡음에 둔감한 두 준위를 골라 spin Kerr-cat 큐비트로 쓰는 방법을 계산했다. 초 단위 위상 결맞음은 잡음 모형의 전망이며, 빠른 전자–핵스핀 게이트의 높은 충실도에는 전기장 기울기를 더 키우는 조건이 붙는다.[2] Benjamin 등은 네 양자점을 묶은 Hubbard tripod의 유효 스핀1을 연결해 AKLT 상호작용을 설계했다. 두 묶음에서 원하는 결합 비율을 맞춘 뒤에도, 세 묶음의 연결 기하에 따라 다음 이웃·다중 스핀 항이 달라진다. 터널링의 크기와 어느 점을 잇는지를 함께 정해야 한다.[3]

Gao 등의 상온 hBN 실험은 전자와 강하게 결합한 ¹³C 핵스핀을 선택적으로 제어하고, 핵 메모리를 이용한 상관 분광에서 1 kHz의 주파수 측정 정밀도를 보고했다. Bell 구조의 상태 토모그래피는 공식 SI에 명시된 pseudo-pure 근사 아래 읽어야 한다. 차분 신호에 나타나지 않는 항등 배경을 제외해 재구성한 성분의 충실도를 전체 물리 혼합상태의 충실도로 바로 옮길 수는 없다. 이를 연결하려면 분극과 두 전자스핀 manifold의 교정 조건을 확인해야 한다.[4]

준비한 상태와 판독한 관측량의 관계는 [Fock 공간의 상태 준비·판독 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-11-28_fock-space-state-preparation-readout/)에서도 다룬 문제다. 이번 광자·스핀 연구에서는 손실을 포함한 샘플의 난도, 보호된 준위의 잡음 민감도, 재구성에서 제외한 혼합 성분이 각각 성과의 해석을 정한다. 실제 장치의 비용과 기능을 판단하는 데 필요한 조건들이다.

### 참고문헌

[1] A. Soret, N. Dridi, S. C. Wein, V. Giesz, S. Mansfield, and P.-E. Emeriau, [Quantum energetic advantage before computational advantage in boson sampling](https://doi.org/10.1103/8jyg-m72v), Phys. Rev. Lett. 137, 230602 (2026).

[2] Z. M. McIntyre and D. Loss, [Spin Kerr-cat qubits](https://doi.org/10.1103/z3dj-95j6), PRX Quantum 7, 043043 (2026).

[3] C. Benjamin, D. Varjas, G. Széchenyi, J. Romhányi, and L. Oroszlány, [Affleck-Kennedy-Lieb-Tasaki Hamiltonian from Hubbard tripods](https://doi.org/10.1103/4fzt-g74g), Phys. Rev. B 114, 345108 (2026).

[4] X. Gao, S. Dikshit, Z. Ge, S. Vaidya, Z. Xie, P. Ju, and T. Li, [Room-temperature quantum entanglement in a van der Waals material](https://doi.org/10.1038/s41563-026-02805-1), Nat. Mater. (2026).

### 작성·검증

편집부(AEDAUT)가 정식 PRB·PRX Quantum 전문, PRL의 공식 초록과 공개 arXiv:2601.08068v1, hBN의 공식 초록·캡션·SI 선택절과 공개 arXiv:2509.23170v1을 읽고 집필·번역했다. 모형의 수치와 실험 관측량, 공개 저자판과 최종판을 구분했다. hBN SI 전체와 원자료를 분석하거나 원 실험·알고리즘·모형을 독립 실행하지 않았다. 상세한 판본·독해 범위·피규어 크레딧과 후속 기획은 PDF에 담았다. 비작성 담당자가 원문·조건·서지·한영 대응과 실제 PDF를 교차 감수했다. {{AI_MODEL_DISCLOSURE}} 별도 사람의 문장 단위 감수는 기록되지 않았다. 원호와 근거 기준일은 2026-12-04, 웹 작성일은 2026-12-05다.
