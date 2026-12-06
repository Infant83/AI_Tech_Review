각 격자점에 최대 하나만 들어갈 수 있는 하드코어 보손 두 개를 격자 가운데 놓아 보자. 시간이 지나며 각 사이트가 차 있을 확률을 구하면 이들이 퍼지는 모습을 그릴 수 있다. D’Anna 등은 5×4 격자의 이 동역학을 얕은 회로로 압축해 Quantinuum H1에서 실행했다. 오늘 눈여겨볼 것은 그 점유수 분포를 얼마나 잘 따라갔으며, 오차를 계산할 때 어떤 측정 표본을 남겼는가다.<span class="citation">[<a href="#ref-1">1</a>]</span>

회로를 줄이는 준비는 고전 컴퓨터가 맡았다. 연구진은 짧은 시간의 목표 연산과 압축할 회로에서 파울리 연산자 X·Y·Z가 어떻게 변하는지 추적하고, 그 일치를 나타내는 국소 목적함수로 게이트 각도를 조정했다. t=0.4의 12층 목표 회로를 2층으로 압축한 뒤, 이 회로를 최대 세 번 이어 실행했다. 따라서 점유수는 압축 목적함수 자체와 구분되는 물리적 시험이다. 파울리 전파 계산에는 항의 절단과 수렴 확인이 필요하므로, 회로를 얕게 만든 고전 계산 비용도 따로 남는다.<span class="citation">[<a href="#ref-1">1</a>]</span>

저자판 표 II의 등방성 조건 Jy/Jx=1, T=1.2에서 실제 H1 압축 회로의 점유수 평균절대오차는 0.0062였다. 이는 20개 사이트의 점유수와 기준값 사이 절대차를 평균한 값이다. 입자수가 처음과 같은 2인 표본만 골랐고, 할당한 2천 샷 중 48.0%가 이 조건을 통과했다. 같은 후선택을 쓴 Trotter 회로의 잡음 에뮬레이터에서는 오차가 0.073, 보존 표본이 14.7%였다. 얕은 회로가 보인 개선은 이 측정 조건에서 읽어야 한다. 두 회로를 같은 칩에서 실행한 비교나 전체 상태의 충실도 측정으로 넓혀 해석할 수는 없다.<span class="citation">[<a href="#ref-1">1</a>]</span>

10월 26일 리뷰는 필요한 관측량에 맞춰 동역학 오차를 정의하는 문제를 다뤘고, 12월 5일 브리핑은 후속 처리 단계에 따라 알고리즘의 평가가 달라지는 사례를 살폈다. 오늘 결과는 회로 압축·측정·후선택을 거쳐 얻은 점유수에 그 질문을 잇는다. 다음 비교에서는 같은 초기 상태와 관측량의 목표 오차에 도달하기까지 고전 컴파일과 버린 샷을 포함한 시간을 재볼 수 있다. <span class="citation">[<a href="#ref-2">2</a>, <a href="#ref-3">3</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1">M. D’Anna, Y. Zhang, R. Wiersema, M. S. Rudolph, and J. Carrasquilla, Circuit compression for 2D quantum dynamics, <a href="https://doi.org/10.1126/sciadv.aed8045">Sci. Adv. 12, eaed8045 (2026)</a>.</li>
<li id="ref-2"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-10-26_observable-aware-quantum-dynamics/">H.-J. Kim, 관측량과 항의 크기에 맞춘 양자 동역학 계산, Agentic Tech Review Letters (26 October 2026).</a></li>
<li id="ref-3"><a href="https://infant83.io/AI_Tech_Review/briefings/2026-12-05/">H.-J. Kim, 국소 탐색 전후의 MaxCut 비교, Agentic Tech Review Letters (5 December 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root가 원 DQB 두 쪽 전체와 저자 v2의 방법·표 II, 관련 기존 글을 읽고 한영 편집글을 작성했다. dqb1206_sources는 주 논문·판본·공식 코드 내용을, dqb1206_secondary는 동반 PDF의 텐서망·커널 논문 본문과 부록을 독립 대조했다. dqb1206_prose의 원고·제목·요약·전체 공개 PDF 감수 범위는 동반 기록을 따른다. 원호·웹 작성·추가 근거 기준일은 2026년 12월 6일이다. 주 논문의 학술지 서지는 Crossref로 확인했고 수치는 <a href="https://arxiv.org/abs/2507.01883v2">저자 arXiv v2</a>의 Appendix C, 표 II로 확인했다. 출판사 본문의 표와 직접 대조하지 않았다. 원 연구를 재현하거나 별도 사람 심사·독자 평가를 실시하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 기록은 이번 공개 편집 작업의 설정이며 외부 원 DQB의 작성 모델을 식별하지 않는다.
