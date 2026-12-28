내일 한 시간 동안 풍력발전소가 전력 6 MWh를 공급하기로 했는데 바람이 약해 2 MWh만 생산했다. 나머지는 사 와야 한다. **그 한 시간에 전력 가격까지 뛴다면 오늘 얼마를 약정하겠는가?**

[문제 1쪽의 그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-28-daily-quantum-exercise.pdf#page=1)에는 네 가지 상황이 있다. 점선 두 개는 4 MWh와 6 MWh 입찰을 가리킨다. 각 행의 발전량에 맞춰 두 입찰의 정산액을 적고, 매입가를 확률가중평균으로 바꾼 뒤에도 같은 입찰을 고를지 살펴보자. [모범 해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-28-daily-quantum-exercise.pdf#page=2)에서 시작한다.

풍력 입찰에서는 약정보다 많이 생산할 때와 적게 생산할 때의 비용이 달라 예측 분포의 어느 지점을 택할지가 달라진다.<span class="citation">[<a href="#ref-1">1</a>]</span> 두 입찰은 어느 쪽이든 전량 체결된다고 가정한다. 이 가상 계약에서 발전사는 위험에 중립적이며, 다른 비용은 생략하고 기대 순정산액이 큰 쪽을 고른다. 양자 진폭 추정(QAE)으로 그 차이를 구할 때 허용 오차는 2천 원, 목표 성공 확률은 95% 이상이다. 입찰 마감까지 4초가 남았다.

<details><summary>입찰을 고르고 양자 추정의 정확도와 소요 시간을 확인하기</summary>
<h3>추가로 약정한 2 MWh는 어디서 오는가?</h3>
<p>금액은 천 원, 가격은 MWh당 천 원으로 계산한다. 발전량이 2 또는 4 MWh이면 추가 약정량을 모두 사야 한다. 매입가를 c라고 하면 6 MWh 입찰에서 4 MWh 입찰을 뺀 순정산액 차이는 d = 2(60 − c)다. 발전량이 6 또는 8 MWh이면 40에 팔 잉여 전력을 60에 약정할 수 있다.</p>
<p>네 행의 d는 차례로 −240, −40, 40, 40이다. 확률을 곱해 더하면 D = −24 − 8 + 12 + 16 = −4다. 기대 순정산액은 각각 4 MWh에서 29만 2천 원, 6 MWh에서 28만 8천 원이므로 4 MWh를 택한다. 매입가를 평균 90으로 통일하면 D = 0.3 × (−60) + 0.7 × 40 = 10이 되어 6 MWh로 바뀐다.</p>
<p>2 MWh 행에서 8 MWh 행으로 확률 u를 옮기면 D = −4 + 280u다. 1/70, 약 1.43%포인트를 옮기면 두 입찰이 동점이다.</p>
<h3>가격표만 맞바꾸는 추가 실험</h3>
<p>네 행을 확률에 따라 1장, 2장, 3장, 4장의 카드로 만들어 보자. 2 MWh 카드의 매입가 180을 8 MWh 카드 한 장의 80과 맞바꾼다. 발전량 분포도 가격 분포도 그대로다. 이제 추가 전력을 사야 하는 세 장에서 모두 d = −40이고 나머지 일곱 장에서는 d = 40이다. D는 16으로 바뀐다. 두 변수의 분포를 따로 정확히 맞혀도 어떤 시간에 비싸게 사야 하는지 놓치면 입찰이 뒤집힌다.</p>
<h3>정산액 차이를 큐비트로 읽는 법</h3>
<p>원래 네 행으로 돌아가 z = (d + 240)/280을 구하면 0, 5/7, 1, 1이다. 두 큐비트에 각 행의 확률 p의 제곱근을 진폭으로 넣는다. 행마다 0으로 시작한 표시 큐비트를 Y축으로 2 arcsin(√z)만큼 돌리면 그 행에서 1을 읽을 확률은 z다.<span class="citation">[<a href="#ref-2">2</a>]</span> 전체에서 1을 읽을 확률은 a = Σ pz = 236/280이다. D = 280a − 240이므로 a의 절대오차가 0.0062 이내면 금액 오차는 최대 1,736원이다.</p>
<p>이상적인 512점 QAE에서 한 번의 오차 상한은 π/512 + (π/512)² &lt; 0.0062이고, 이 범위에 들 확률은 적어도 8/π²이다.<span class="citation">[<a href="#ref-3">3</a>]</span> 독립적인 일곱 번 중 네 번 이상 범위에 들면 중앙값도 그 안에 든다. 성공 확률 8/π²로 이항분포를 계산하면 이 사건의 확률은 약 97.24%여서 문제에서 가정한 96% 이상과 양립한다.</p>
<p>512개 위상 격자점을 구별하는 큐비트 9개로 제어하는 그로버 반복 횟수는 실행당 1 + 2 + 4 + … + 256 = 511회다. 반복 한 번에 1 ms가 걸린다. 일곱 번을 차례로 실행하고 준비와 판독 등 전체 부대 시간 1.2초를 더하면 총 4.777초다. 네 행을 정확히 합산하는 고전 계산은 0.06초라서 이번에는 고전 계산을 택한다. 같은 조건에서 재시험할 기준은 반복당 2,800/3,577 ms 이하다. 반올림한 0.783 ms를 그대로 쓰면 4초를 조금 넘긴다.</p>
</details>

실제 예측 모형을 평가한다면 과거 입찰 시점에 알 수 있던 정보만으로 두 입찰을 다시 골라 보자. 같은 시간대의 실제 발전량과 매입가를 묶어 정산하고, 바람이 약했던 시간의 손익과 마감 준수율을 함께 비교하는 방법이다.

[Classiq 렉처 32의 PDF 5쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-16-classiq-qae-l032-notes-ko.pdf#page=5) 식 (3.1)과 (3.2)는 시나리오의 확률과 지급액을 각각 회로에 넣는 과정을 보여 준다. [양자 알고리즘 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/)에서 추정할 값에 따라 어떤 상태를 준비해야 하는지 살펴볼 수 있다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1214/13-STS445">P. Pinson, Wind energy: Forecasting challenges for its operational management, Stat. Sci. <strong>28</strong>, 564 (2013).</a> <a href="https://arxiv.org/pdf/1312.6471#page=9">Sec. 3.1, Eqs. (3.3)–(3.7).</a></li>
<li id="ref-2"><a href="https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.RYGate">IBM, RYGate, IBM Quantum Documentation (accessed 28 December 2026).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1090/conm/305/05215">G. Brassard, P. Høyer, M. Mosca, and A. Tapp, Quantum amplitude amplification and estimation, in <em>Quantum Computation and Information</em>, edited by S. J. Lomonaco, Jr., and H. E. Brandt, Contemp. Math. Vol. 305 (American Mathematical Society, Providence, RI, 2002), pp. 53–74.</a> <a href="https://arxiv.org/pdf/quant-ph/0005055#page=19">Fig. 1 and Theorem 12.</a></li>
</ol>

## 작성과 검증

2026년 12월 28일자 문제와 같은 날 작성한 안내다. 편집부(AEDAUT)가 두 쪽을 대조하고 고전 계산으로 독립 검산했다. 카드 실험과 중앙값의 확률 계산은 웹 해설에 추가했다. 계약과 수치, 실행 시간은 교육용 가정이다. 전력시장이나 양자 장치에서 시험하지 않았다. 운영팀(ADOPT)이 발행 검증을 지원했다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
