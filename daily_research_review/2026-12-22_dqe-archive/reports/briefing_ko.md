물류센터에서 아침 배차를 확정할 때까지 1초가 남았다. 차량 A, B, C에 서로 다른 노선을 하나씩 맡긴다. 그런데 차량 두 대가 동시에 게이트를 쓰면 그 시간만큼 추가 인력이 필요하다. 이 인건비를 운행비 표의 어느 칸에 넣을 수 있을까?

[문제 1쪽의 그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=1)에서 A가 2번 노선을 맡을 때와 B가 1번을 맡을 때의 게이트 사용 시간을 읽어 보자. 출발 시각은 고정이고, 이 두 배정만 시간이 겹칠 수 있다. 두 차량을 함께 처리할 수 있으며 추가 인건비는 분당 2만 원이다. **분당 얼마부터 배차를 바꿀지** 먼저 생각해 보자. 다음으로 양자 어닐러에서 여러 번 읽은 결과 중 유효한 최적 배차를 하나라도 마감까지 얻을 확률을 구한다. [해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=2), [판독 성공률 계산은 3쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=3)에 있다.

<details><summary>배차 여섯 가지의 비용과 1초 안에 최적해를 얻을 확률 확인하기</summary>
<h3>한 칸에 넣을 수 없는 인건비</h3>
<p>차량 A, B, C가 맡은 노선 순서로 쓴다. 123, 132, 213, 231, 312, 321의 기본비는 차례로 10, 14, 7, 20, 15, 24만 원이다. 213에서만 두 차량이 4분부터 6분 직전까지 게이트를 함께 쓴다. 추가 단가 r을 만 원/분으로 쓰면 213은 7 + 2r, 123은 10이다. 분당 1만 5천 원에서 동점이다. 그보다 낮으면 213, 높으면 123을 고른다. 주어진 단가에서 213을 먼저 정한 뒤 인건비를 더하면 11만 원이 들어 1만 원을 더 쓴다.</p>
<p>Google OR-Tools의 선형 할당 예제에서는 선택한 칸의 비용을 더한다.<span class="citation">[<a href="#ref-1">1</a>]</span> 123·231·312와 132·213·321을 두 묶음으로 나눠 보자. 각 묶음이 표의 아홉 칸을 한 번씩 쓰므로 칸마다 고정한 비용의 합은 두 묶음에서 같아야 한다. 실제 총비용을 더하면 각각 45만 원과 49만 원이다. 어느 칸의 단가를 고쳐도 여섯 배차의 비용을 모두 맞출 수 없다.</p>
<h3>두 선택을 곱하면 무엇이 달라질까?</h3>
<p>차량 i가 노선 j를 맡으면 xᵢⱼ를 1, 아니면 0으로 둔다. 표의 단가를 cᵢⱼ, 각 행과 열의 합을 Rᵢ와 Cⱼ라 쓰면 두 선택이 겹칠 때만 곱 x(A,2)x(B,1)이 1이다. 다음 식을 최소화하는 문제가 제약 없는 이진 이차 최적화(QUBO)다. 단위는 만 원이다.</p>
<p>E = Σᵢⱼ cᵢⱼ xᵢⱼ + 4 x(A,2)x(B,1) + 11 [Σᵢ (Rᵢ − 1)² + Σⱼ (Cⱼ − 1)²].</p>
<p>잘못 배정하면 벌점만 적어도 11이다. 나머지 비용은 음수가 될 수 없고 유효한 123의 비용은 10이므로 충분하다. 9개 변수의 512가지 값을 모두 대입하면 유효한 배차의 최솟값은 10이고, 제약을 어긴 506가지 중 최솟값은 26이다. 같은 행에서 9쌍, 같은 열에서 9쌍, 게이트에서 한 쌍으로 결합은 19개다. 장치의 연결 구조에 맞추려면 한 변수를 물리 큐비트 여러 개로 묶어 나타낼 수도 있다.<span class="citation">[<a href="#ref-2">2</a>]</span></p>
<h3>판독 한 번과 배차 한 건의 성공률</h3>
<p>입력 정리와 검증에 0.10초, 변환과 장치 배치에 0.25초, 전송·대기·설정에 0.45초가 든다. 이 문제처럼 순서대로 처리하면 0.20초가 남아 0.002초짜리 판독과 복원을 100회 할 수 있다. 매번 독립적으로 유효한 최적해를 얻을 확률이 0.02이면 한 번 이상 성공할 확률은 1 − 0.98¹⁰⁰ ≈ 86.7%다. 95%를 채우려면 최소 149회, 총 1.098초가 필요하다. 이번에는 0.10 + 0.05 = 0.15초에 끝나는 고전 정확법을 쓴다.</p>
<p>판독 품질이 그대로라면 고정 시간을 0.702초 이하로 줄여 재시험한다. 100회로 고정하면 회당 성공률이 1 − 0.05^(1/100) 이상이어야 한다. 백분율 소수 둘째 자리로 목표를 정하면 2.96%다. 실제 장치에서는 후처리와 연산이 겹칠 수 있다.<span class="citation">[<a href="#ref-3">3</a>]</span> 입력부터 검증까지 시계로 재고 끊어진 큐비트 사슬을 보정하거나 다시 시도한 시간도 포함한다.</p>
<p>현장에서는 배차 요청 한 건을 시험 한 번으로 센다. 1초 안에 검증된 최적해를 돌려줘야 성공이다. 성공 확률 q가 일정한 독립 시험 n건을 미리 정해 모두 성공하면, q의 단측 95% 정확 이항 신뢰하한 L은 Lⁿ = 0.05를 만족한다.<span class="citation">[<a href="#ref-4">4</a>]</span> 58건이면 약 94.97%, 59건이면 약 95.05%다. 연속 성공이 나올 때까지 반복해서는 이 해석을 쓸 수 없다. 큰 문제에서는 같은 조건으로 두 배정의 동시 선택을 보조 변수로 넣은 정수계획법과 비교해 시간과 비용에 실제 이득이 있는지도 살핀다.</p>
</details>

[반도체 마스크 배정 문제](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-16/)에서는 두 패턴을 같은 마스크에 놓을 때 드는 수정 시간을 셌다. 여기서는 두 차량을 동시에 처리할 수 있는지부터 현장에 물어보자. 한 대만 통과할 수 있다면 겹치는 배정을 금지하거나 출발 시각을 다시 정해야 한다.

[D-Wave 분자 역설계 실험](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_dwave-molecular-inverse-design-benchmark/)에서는 후보를 고를 때 쓴 점수와 이후 전자구조 계산으로 얻은 값을 따로 비교했다. 배차 때 예상한 추가 인건비와 실제 지급액을 대조하고, 출발이 몇 분 늦어졌는지 기록하면 고정 시각 가정이 맞았는지 확인할 수 있다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://developers.google.com/optimization/assignment/linear_assignment">Google OR-Tools, Linear Sum Assignment Solver (accessed 22 December 2026).</a></li>
<li id="ref-2"><a href="https://docs.dwavequantum.com/en/latest/quantum_research/embedding_intro.html">D-Wave, Minor Embedding (accessed 22 December 2026).</a></li>
<li id="ref-3"><a href="https://docs.dwavequantum.com/en/latest/quantum_research/operation_timing.html">D-Wave, Operation and Timing (accessed 22 December 2026).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1093/biomet/26.4.404">C. J. Clopper and E. S. Pearson, The use of confidence or fiducial limits illustrated in the case of the binomial, Biometrika <strong>26</strong>, 404 (1934).</a></li>
</ol>

## 작성과 검증

2026년 12월 22일자 문제다. 같은 날 편집부(AEDAUT)가 원본 두 쪽과 공개판을 대조하고 고전 계산으로 독립 검산했다. 공개판 3쪽에 판독 성공률의 경계값을, 웹 해설에 비용표 검산과 현장 시험 설계 예를 덧붙였다. 비용·시간·성공률은 교육용 가정이다. 실제 배차나 양자 장치 실험은 하지 않았다. 운영팀(ADOPT)이 발행 검증을 지원했다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
