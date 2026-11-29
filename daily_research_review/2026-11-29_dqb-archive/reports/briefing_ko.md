수소화리튬(LiH) 분자에 전자는 네 개다. 전자가 움직일 수 있는 궤도를 더 세밀하게 표현하려고 계산 기저를 늘려도 전자 수는 그대로다. Naidu 등의 디랙 전파법은 이 조건을 관측량 계산에 활용한다. 관측량을 전자 생성 연산자가 앞에, 소멸 연산자가 뒤에 오는 정규순서로 전개하면, 계에 존재하는 전자보다 많은 전자를 소멸시키는 항은 기댓값에 기여하지 않는다. 입자 수를 보존하는 시간발전에서는 이런 항이 나중에 소멸 연산자가 더 적은 항으로 되돌아오는 일도 없어, 최종 기댓값의 오차 없이 제거할 수 있다.<span class="citation">[<a href="#ref-1">1</a>]</span>

이 규칙으로 남는 항의 수는 전자 수를 고정하고 스핀까지 구별한 궤도(모드) 수만 늘릴 때 다항식으로 제한된다. 전자와 모드를 함께 늘려 전자 수와 모드 수의 비인 채움률을 유지하는 경우에는 지수적으로 증가한다. 전자 수를 고정하면 상태공간의 차원 자체도 다항식으로 증가하므로, 이 분류만으로 다른 고전 계산보다 빠르다고 결론 내릴 수는 없다. 논문은 전기장을 끈 뒤 LiH 쌍극자의 시간 변화를 12–38개 스핀 모드로 계산했다. 이 계산에는 정확한 항 제거 외에 해밀토니안의 작은 항 삭제, 전파 중 작은 계수 삭제, 시간발전의 트로터 근사가 적용됐다. 잘라낸 해밀토니안의 정확 대각화와 일치하는 결과에도 원래 해밀토니안과의 차이는 남는다.<span class="citation">[<a href="#ref-1">1</a>]</span>

원자핵을 조금 옮겼을 때 분자의 에너지가 얼마나 달라지는지는 힘을 구하는 데 필요한 정보다. Matsumoto 등은 변화 전후의 두 시간발전을 양자 회로에서 간섭시키고, 그 신호에서 에너지 차이를 추정하는 방법을 제안했다. 변화량이 작고 초기상태에 목표 고유상태의 성분이 충분히 포함되며, 목표 준위를 다른 준위와 구별할 수 있는 비축퇴 조건에서 통계적 표본 수를 줄인다. 같은 에너지 차이 정밀도에 필요한 최장 시간발전은 두 에너지를 따로 추정하는 비교 방법과 같은 차수다. 연구진은 페르미–허바드 모형의 수치 모사와 자원 추정으로 방법을 평가했으며, 자원 합산에서 초기상태 준비 비용은 제외했다.<span class="citation">[<a href="#ref-2">2</a>]</span>

앞선 「관측량과 항의 크기에 맞춘 양자 동역학 계산」은 특정 점유량의 오차를 줄이는 근사가 다른 관측량에도 유리한지 검토했다. 이번 디랙 전파법에서는 입자 수 때문에 정확히 없어지는 항을 먼저 구별하고, 에너지 차이 추정에서는 필요한 변화량에 맞춰 측정과 후처리를 설계한다. LiH 쌍극자 진동을 같은 오차로 맞추는 데 필요한 메모리와 시간을 비교하려면, 원래 해밀토니안을 잘라낸 오차와 전파 과정에서 생긴 오차를 따로 확인해야 한다.<span class="citation">[<a href="#ref-1">1</a>–<a href="#ref-3">3</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://arxiv.org/abs/2611.32902v1">G. A. Naidu, M. D'Anna, A. Pérez-Salinas, J. Nys, and J. Carrasquilla, Dirac propagation for simulating fermionic observables under particle-number-conserving unitaries, arXiv:2611.32902v1 (2026).</a></li>
<li id="ref-2"><a href="https://arxiv.org/abs/2611.34266v1">N. Matsumoto, Y. O. Nakagawa, S. Kanasugi, Y. Hidaka, K. Maruyama, and H. Oshima, Quantum algorithm for direct estimation of energy-level differences via quantum dynamics simulation, arXiv:2611.34266v1 (2026).</a></li>
<li id="ref-3"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-10-26_observable-aware-quantum-dynamics/">H.-J. Kim, 관측량과 항의 크기에 맞춘 양자 동역학 계산, Agentic Tech Review Letters (26 October 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT) root가 원 DQB 2쪽 전체와 에너지 차이 논문의 방법·오차·자원 비교 구간, 기존 관측량 리뷰 본문을 읽고 집필했다. 독립 담당자가 디랙 전파법 v1의 본문·LiH 조건·부록을 대조하고 한영 원고를 감수했다. 별도 담당자는 PDI 연구의 출판사 등록 초록과 공개 보충자료를 확인했다. 해당 논문의 유료 본문은 확보하지 못했으며 전체 독해로 기록하지 않는다. 공개 PDF 제작자는 원본과 편집판의 전체 페이지·구조·링크를 검사했다. 실제 독해 범위와 재사용한 자료는 회차 감수 기록에 구분한다. Editorial Method v2026.08과 최신 공통 문체·과학 설명 기준을 적용했다. 원호·웹 작성·추가 근거 기준일은 2026년 11월 29일이다. 논문의 분자 계산·양자 회로·자원 추정·분광 실험을 재현하지 않았으며 사람 검토나 독자 평가는 수행하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 기록은 공개 편집판과 웹 편집글의 작업에 해당하며 원 DQB 작성 모델을 확인한 기록은 아니다.
