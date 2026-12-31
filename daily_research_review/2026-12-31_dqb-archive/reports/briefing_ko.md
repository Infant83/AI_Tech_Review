연구진이 구성한 반합성 시험 문제 185건 중 두 방법이 모두 운전 조건과 수요를 충족한 143건을 골랐다. 이 발전 계획들을 기준 비용과의 격차가 작은 순서로 정렬했다. 정가운데인 **72번째**에는 발전기 여섯 대를 대상으로 한 아홉 구간짜리 문제가 왔다. 같은 문제들을 다른 방법으로 풀어 다시 정렬하니 이번에는 발전기 네 대를 대상으로 한 스물네 구간짜리 문제가 그 자리를 차지했다 <span class="citation">[<a href="#ref-1">1</a>,<a href="#ref-2">2</a>]</span>.

발전 계획을 짤 때는 어떤 발전기를 켤지, 켠 발전기마다 얼마씩 전기를 생산할지 정한다. [11월 22일 연습 문제](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-22/)에서는 첫 시간 수요가 30 MW인데 변동비가 더 낮은 발전기를 켜면 최소 40 MW를 내야 했다. Halffmann 연구진은 D-Wave Advantage 양자 어닐러에서 운전 조건을 어기면 벌점이 붙도록 문제를 설계했다. 한 방법에서는 벌점을 고정했고, 다른 방법에서는 반복해서 조정했다. 두 방법 모두 고전 컴퓨터로 가동 상태와 출력을 맞추고, 모든 조건과 수요를 충족한 계획 중 가장 저렴한 것을 골랐다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

연구진은 각 계획의 운전비가 고전 최적화 프로그램 Gurobi로 구한 기준 비용에서 몇 퍼센트나 벗어나는지 절댓값으로 계산했다. 두 방법 모두 계획을 찾은 143건에서 이 격차의 중앙값은 고정 벌점일 때 35.32%, 반복 조정할 때 32.26%였다. 두 표의 72번째 값을 빼면 **3.06%p**다.

같은 발전기와 수요를 놓고 비교하면 얼마나 달라질까? 편집부가 공개 자료에서 문제별로 두 격차를 먼저 빼 보니 114건에서 격차가 줄고 7건은 그대로였으며 22건은 늘었다. 감소 폭을 순서대로 세웠을 때 가운데 온 문제에서는 격차가 19.2419%에서 18.5165%로 줄었다. 감소 폭은 **0.73%p**였다 <span class="citation">[<a href="#ref-2">2</a>]</span>.

반복 조정으로 37건에서 추가로 계획을 찾았다. 이 37건의 격차 중앙값은 69.53%로, 합친 180건의 중앙값을 40.28%까지 끌어올렸다. 고정 벌점으로는 이 37건의 비용을 비교할 계획조차 얻지 못했다. 다만 전체 185건에서 양자 장치 판독 횟수의 중앙값도 100회에서 2,900회로 늘었다. Gurobi는 185건 모두에서 더 빨랐다 <span class="citation">[<a href="#ref-1">1</a>]</span>. 다음 비교에서는 두 방법에 같은 시간을 주고 그 안에 쓸 수 있는 계획을 얻은 문제 수부터 세어 보고 싶다.

## 참고문헌

<span id="ref-1">[1]</span> P. Halffmann, D. Ribes Marzá, M. Trebing, P. Crespo del Granado, and T. González Grandón, A multiobjective optimization framework for penalty calibration in quantum annealing, [arXiv:2612.46761v1](https://arxiv.org/abs/2612.46761v1) (2026), 5.2절과 6.1절, 식 (28), 표 1–3, 부록 B.

<span id="ref-2">[2]</span> Unit Commitment Benchmark Instances and Results, [final_statistics.xlsx](https://github.com/GrafFenryl/EnerQuant-Penalty-Factor-Optimization/blob/1212e8c4e3d6456dd8d3b745e340f82b601f24c4/final_statistics.xlsx), GrafFenryl/EnerQuant-Penalty-Factor-Optimization, GitHub, 1212e8c (2026).

## 작성과 검증

원호 발행일, 한영 편집글 작성일과 추가 근거 확인일은 2026년 12월 31일이다. 편집부(AEDAUT)는 논문 첫 판과 공개 통계표를 대조하고 문제별 차이를 계산했다. Statistics 시트에서 같은 문제의 고정 벌점과 반복 다목적 보정 결과를 짝지어 고전 보정 후의 최선 비용을 비교했다. 별도 AI 에이전트가 원문과 집계를 독립적으로 검토했다. 장치 실험이나 독자 평가는 하지 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성·검증 방법](https://infant83.io/AI_Tech_Review/methods/)
