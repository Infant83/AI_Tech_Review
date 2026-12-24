반응기에서 시험할 수 있는 촉매는 한 종류뿐이다. 계산으로 두 후보의 순위를 정하려는데, 동료가 양자 회로를 더 많이 측정하자고 한다. 그 시간을 써서 줄일 수 있는 오차는 무엇일까?

[문제 1쪽 그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=1)에서 촉매마다 반응물(R)과 전이상태(TS)의 막대 끝을 짚어 보자. 가로축은 각 구조에서 전자에너지를 얼마나 보정했는지 나타낸다. 밀도범함수이론(DFT)으로 계산한 계 전체에서 작은 조각만 더 정밀하게 다시 계산했다. 핵의 위치와 열 보정은 그대로 둔다.

두 촉매의 온도와 속도식의 전인자는 같고 한 단계가 반응 속도를 결정한다고 가정한다. **활성화 자유에너지가 더 낮은 촉매를 120초 안에 가려낼 수 있을까?** [해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=2)에서 시작하고 [3쪽 부록](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=3)에서 측정 횟수에 따른 판정 기준을 비교한다.

<details><summary>에너지 보정부터 촉매 선택까지 계산해 보기</summary>
<h3>두 막대 끝의 차이를 읽는다</h3>
<p>장벽은 전이상태와 반응물의 자유에너지 차이다. 따라서 기준 장벽에 δ(TS) − δ(R)를 더한다. 단위는 모두 kJ/mol이다. A는 60 − 6 + 2 = 56, B는 62 − 11 + 3 = 54다. 보정 전에는 A가 낮았고, 보정 뒤에는 D = 장벽(A) − 장벽(B) = +2로 B가 낮다. 반응물의 에너지도 내려가면 전이상태가 안정해진 효과가 그만큼 줄어든다.</p>
<h3>전이상태에서 어떤 전자 상태를 구할까?</h3>
<p>원호 해설은 하나의 단열 전자 바닥상태를 따라가는 반응을 가정한다. 전이 구조는 핵의 위치에 따라 그린 퍼텐셜 에너지면의 안장점이다.<span class="citation">[<a href="#ref-1">1</a>]</span> 네 구조 각각에서 핵을 고정하고 지정한 전자 수와 스핀 투영을 갖는 가장 낮은 전자에너지를 구한다.</p>
<p>고정된 공간 궤도 네 개 중 α 전자가 둘을 차지하는 방법은 여섯 가지다. β 전자도 같으므로 행렬식은 6 × 6 = 36개다. 여기서는 궤도를 고정하는 완전 활성공간 배치 상호작용법(CASCI)으로 이 행렬을 정확히 대각화한다.<span class="citation">[<a href="#ref-2">2</a>]</span> 변분 양자 고유값 풀이법(VQE)에서는 요르단–비그너 변환으로 스핀 궤도마다 점유 여부를 기록해 대칭 축소 전 데이터 큐비트 8개를 쓴다.<span class="citation">[<a href="#ref-3">3</a>]</span> <a href="https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-classiq-qae-l040-notes-ko.pdf#page=8">ATRL의 Classiq QAE 렉처 40, 8쪽</a>에서 HeH⁺의 전자 수를 제한하지 않으면 전자 세 개의 해가 두 개의 해보다 낮아지는 예를 확인할 수 있다.</p>
<h3>승인 기준에 얼마나 모자랄까?</h3>
<p>네 에너지를 서로 독립적으로 측정한다. 구조당 N회 측정하면 D의 표준오차는 √4 × 0.50√(4000/N)이다. 문제에서 정한 정규 근사의 95% 반폭은 이 값의 두 배다. D에 남는 모형 편향의 절댓값 상한 b는 최악의 경우를 고려해 반폭에 더한다. N = 4,000과 b = 1.50이면 구간은 [−1.50, 5.50]이다.</p>
<p>추정 중심을 2로 유지할 때 하한 L = 2 − b − 2√(4000/N)이 양수여야 B를 추천한다. b = 1.50이면 N = 64,000에서 L = 0이므로 최소 64,001회가 필요하다. 고정 시간 25초와 네 구조의 직렬 측정 시간을 더하면 25 + 4 × 64,001 × 0.001 = 281.004초다.</p>
<p>120초 안에는 구조당 23,750회까지 가능하고 이때 하한은 약 −0.321 kJ/mol이다. 같은 중심에서 추천하려면 b &lt; 2 − 8/√95 ≈ 1.1792 kJ/mol이어야 한다. 두 계산법이 같은 모형에서 일치해도 그 모형이 빠뜨린 효과의 크기는 알 수 없다. 더 넓은 활성공간과 용매·열 보정을 적용해 두 장벽의 차이가 얼마나 움직이는지 보고, 독립적인 기준 자료로 편향 상한을 검증해야 한다.</p>
<p>이 사례에서는 8초에 끝나는 CASCI로 B를 추천한다. [0.50, 3.50]은 모형 편향만 반영한 범위다. b가 2 이상이면 이 방법으로도 순위를 확정할 수 없다. 실제 VQE 판정에는 다시 측정한 중심값과 장치 오차, 오류 완화 비용까지 반영해야 한다.</p>
</details>

[11월 30일 촉매 문제](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-30/)에서는 두 반응 경로가 같은 중간체에서 갈라졌다. 이번 그림에서는 두 후보가 공유하는 에너지가 있는지 살펴보자. 오차를 계산할 때 어떤 항을 함께 다뤄야 할지 판단하는 단서다.

[ATRL의 VQE 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)는 회로를 준비하고 에너지를 읽고 회로를 다시 조정하는 데 드는 시간을 짚는다. Peruzzo 연구진은 광자 장치로 HeH⁺의 결합 거리를 바꾸며 바닥상태 에너지를 구했다.<span class="citation">[<a href="#ref-4">4</a>]</span> 실제 촉매를 평가할 때는 같은 반응 조건에서 반응 초기에 활성점 하나당 1초 동안 일어나는 반응 횟수인 전환빈도(TOF)를 측정해 계산으로 예상한 순위와 대조해야 한다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1351/goldbook.T06471">IUPAC, Transition structure, in Compendium of Chemical Terminology, 5th ed. (IUPAC, 2025).</a></li>
<li id="ref-2"><a href="https://pyscf.org/user/mcscf.html">PySCF, Multi-configuration self-consistent field (MCSCF) (accessed 24 December 2026).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1063/1.4768229">J. T. Seeley, M. J. Richard, and P. J. Love, The Bravyi-Kitaev transformation for quantum computation of electronic structure, J. Chem. Phys. <strong>137</strong>, 224109 (2012).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1038/ncomms5213">A. Peruzzo, J. McClean, P. Shadbolt, M.-H. Yung, X.-Q. Zhou, P. J. Love, A. Aspuru-Guzik, and J. L. O’Brien, A variational eigenvalue solver on a photonic quantum processor, Nat. Commun. <strong>5</strong>, 4213 (2014).</a></li>
</ol>

## 작성과 검증

2026년 12월 24일자 문제다. 같은 날 편집부(AEDAUT)가 원본 두 쪽과 공개판을 대조하고 주어진 수치를 고전 계산으로 독립 검산했다. 공개판 3쪽에는 측정 시한에서 허용되는 편향의 조건을 덧붙였다. 에너지와 시간은 교육용 가정이다. 촉매 실험과 양자 장치 실행은 하지 않았다. 운영팀(ADOPT)이 발행 검증을 지원했다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
