두 펌프의 진동을 그린 [그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=1)에서 세로축 숫자를 잠시 가려 보자. 각 파형의 가장 큰 값을 같은 높이에 맞추면 정비팀은 두 펌프를 어떻게 구별할 수 있을까?

이 공장의 가상 경보는 250 Hz 성분의 평균제곱 가속도가 5 (m/s²)² 이상이면 울린다. 가속도 표본 네 개를 두 큐비트의 진폭에 담아 **양자 푸리에 변환(QFT)으로 얻은 측정 기록만 남겨도 될까?** 센서가 첫 표본을 받는 순간부터 경보를 결정할 때까지 주어진 시간은 15 ms다.

[문제 1쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=1)에서 원과 사각형으로 표시한 점만 읽는다. 먼저 각 펌프의 경보 여부를 종이에 적고, 양자 회로를 한 번 측정하면 어떤 값이 나오는지 옆에 써 보자. [모범 해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=2)에서 시작한다.

실제 베어링에서는 여러 부품의 진동이 겹친다. MathWorks의 시험대 예제는 가속도 신호에서 충격의 반복을 찾기 위해 진폭의 변화를 따라가는 포락선의 주파수 성분을 살핀다.<span class="citation">[<a href="#ref-1">1</a>]</span> 이번 문제는 한 주파수만 감시한다. 현장에서는 회전수와 부하별로 실제 결함을 놓친 비율과 불필요한 점검 횟수를 따로 비교해야 한다.

<details><summary>두 펌프의 경보 판정과 측정 시간을 계산해 보기</summary>
<h3>한 주파수에 왜 두 칸을 더할까?</h3>
<p>1,000 Hz로 측정한 네 표본의 이산 푸리에 변환(DFT)에서 주파수 간격은 250 Hz다. 실수 신호에서는 +250 Hz와 −250 Hz에 해당하는 두 칸 k = 1, 3의 계수가 서로 켤레다.<span class="citation">[<a href="#ref-2">2</a>]</span> 정방향 변환에 계수를 곱하지 않으면 A에서 X₁ = (3 − (−1)) − i(−1 − (−1)) = 4이고 X₃ = 4다. 두 칸이 평균제곱에 기여하는 양은 S = (16 + 16)/4² = 2다.</p>
<p>B는 가속도가 두 배라서 S는 네 배인 8이다. 단위는 모두 (m/s²)²다. 기준 5에 따라 B만 점검한다. 양의 주파수 칸만 쓰고 짝의 기여를 빠뜨리면 B도 4로 계산해 경보를 놓친다.</p>
<h3>확률에 센서 단위를 되돌리는 법</h3>
<p>각 표본을 벡터의 길이 ‖x‖로 나누면 A와 B는 같은 상태가 된다. Qiskit의 정의에서 역 QFT를 쓰면 DFT와 지수 부호가 같고, k를 읽을 확률은 |Xₖ|²/(4‖x‖²)이다.<span class="citation">[<a href="#ref-3">3</a>]</span> 따라서 두 칸 중 하나를 읽을 확률 p는 전체 평균제곱 M = ‖x‖²/4 가운데 S가 차지하는 비율이다.</p>
<p>A와 B의 M은 각각 3과 12다. 한 번 측정하면 주파수 칸 번호 k 하나를 얻는다. 두 펌프 모두 p = 2/3이고 준비한 상태가 같으므로 측정을 반복해도 두 펌프를 구별할 수 없다. 창마다 M을 보관하면 S = Mp로 복원할 수 있다. M이 정확하고 p의 절대오차가 0.10 이하면 S의 오차는 각각 0.3과 1.2 이내다. 두 경보 판정은 그대로다.</p>
<h3>15 ms 안에 무엇을 보장할 수 있을까?</h3>
<p>상태를 다시 준비해 한 번 측정하는 과정을 한 샷으로 센다. 한 창에서 독립인 n샷 중 k = 1 또는 3이 나온 비율로 p를 추정한다. 호프딩 부등식을 두 꼬리에 적용하면 오차가 0.10을 넘을 확률은 2 exp(−0.02n) 이하다.<span class="citation">[<a href="#ref-4">4</a>]</span> 이를 0.05 이하로 만들려면 n ≥ ln(40)/0.02이므로 185샷이면 충분하다.</p>
<p>이 계획은 취득 4 ms, 고정비 4 ms, 샷당 0.05 ms를 합쳐 17.25 ms가 걸린다. 마감을 맞추려면 샷당 7/185 ms 이하여야 한다. 고전 계산은 두 쌍의 표본 차로 X₁을 직접 구해 취득을 포함한 4.2 ms 안에 끝난다. 이 문제의 시간 가정과 보증 방식에서는 고전 계산을 택한다.</p>
<h3>편집부 검산에서 더 살펴본 경우</h3>
<p>마감 안에 가능한 140샷에서 위 실패 확률 상한은 약 12.16%다. 실제 실패율이 그만큼이라는 뜻일까? 두 파형에 공통인 이상적인 값 p = 2/3을 대입해 보자. 140샷 가운데 k = 1 또는 3이 나온 횟수의 합이 80회 이상 107회 이하면 절대오차가 0.10 이하다. 이 구간의 이항확률을 더하면 성공 확률은 약 98.808%다.<span class="citation">[<a href="#ref-5">5</a>]</span> 이 계산은 주어진 p에서 한 창의 추정 정확도를 다룬다. p가 달라지면 다시 계산해야 한다. 실제 설비의 결함 검출률은 별도로 측정해야 한다.</p>
</details>

[Classiq 렉처 18의 PDF 4쪽, 식 (2.3) 아래 설명](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-classiq-qae-l018-notes-ko.pdf#page=4)에서 한 번 측정할 때 읽는 정수와 복소 계수를 구별해 보자. [양자 알고리즘 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/)는 고전 데이터를 양자 상태로 준비하고 결과를 읽는 시간까지 비교에 넣어야 하는 이유를 설명한다. [세 플랫폼의 진폭 변환 실습](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-17/ntca/)에서는 출력 확률이 일치해도 상대 위상과 성공 조건을 더 점검해야 하는 사례를 다룬다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://www.mathworks.com/help/predmaint/ug/Rolling-Element-Bearing-Fault-Diagnosis.html">MathWorks, Rolling Element Bearing Fault Diagnosis (accessed 26 December 2026).</a></li>
<li id="ref-2"><a href="https://numpy.org/doc/stable/reference/routines.fft.html">NumPy, Discrete Fourier Transform, NumPy Manual (accessed 26 December 2026).</a></li>
<li id="ref-3"><a href="https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate">IBM, QFTGate, IBM Quantum Documentation (accessed 26 December 2026).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1080/01621459.1963.10500830">W. Hoeffding, Probability inequalities for sums of bounded random variables, J. Am. Stat. Assoc. <strong>58</strong>, 13 (1963).</a></li>
<li id="ref-5"><a href="https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm">NIST/SEMATECH, Binomial Distribution, in e-Handbook of Statistical Methods, Sec. 1.3.6.6.18 (accessed 26 December 2026).</a></li>
</ol>

## 작성과 검증

2026년 12월 26일자 문제다. 같은 날 편집부(AEDAUT)가 원본 두 쪽과 공개판을 대조하고 고전 계산으로 독립 검산했다. 이항확률 비교는 웹 해설에 추가했다. 두 진동 기록은 합성 자료이며 시간은 교육용 가정이다. 실제 펌프나 양자 장치에서 시험하지 않았다. 운영팀(ADOPT)이 발행 검증을 지원했다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
