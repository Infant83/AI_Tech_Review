오전 9시 45분에 C편이 떠난다. D편도 9시 45분부터 탑승교를 쓰고 싶다. **운항표에서 두 시각이 맞닿으면 바로 다음 편을 받을 수 있을까?**

[문제 1쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-30-daily-quantum-exercise.pdf#page=1)의 짙은 막대 끝에는 빈 칸이 붙어 있다. 지상 직원이 다음 편을 준비하는 동안에도 탑승교는 한 곳뿐이다. 다섯 편 중 탑승교를 쓰지 못한 편에는 버스를 보낸다. 버스가 충분하고 편별 절감액을 더할 수 있다고 가정하자. [모범 해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-30-daily-quantum-exercise.pdf#page=2)에서 시작한다.

같은 운항표를 두 방식으로 표현해 보자. 동적계획법에서는 한 편을 고를 때 그보다 앞서 끝낼 수 있는 일정의 가치를 이용한다.<span class="citation">[<a href="#ref-1">1</a>]</span> 양자 어닐러에 넘길 제약 없는 이차 이진 최적화 모형(QUBO)에서는 함께 고를 수 없는 두 편에 벌점을 매긴다. 준비시간을 어디에 넣는지에 따라 두 방법 모두 엉뚱한 시간표를 최적으로 판단할 수 있다.

<details><summary>배정과 벌점, 1초 마감의 계산 확인하기</summary>
<h3>출발 시각에서 5분을 더한다</h3>
<p>준비가 끝나는 순간에는 다음 편을 받을 수 있다. A는 9시 25분에 준비를 마쳐 C와 이어진다. C는 9시 50분까지 탑승교를 차지한다. 충돌하는 쌍은 AB, BC, CD, DE다. 각 편까지의 최대 절감액은 차례로 6, 10, 13, 16, 18만 원이다. 마지막 E를 빼면 16만 원, 넣으면 C까지의 13만 원에 5만 원을 더한다. A·C·E를 배정하면 가장 비싼 B부터 고른 B·D보다 2만 원 더 아낀다.</p>
<h3>충돌은 한 쌍씩 센다</h3>
<p>배정하면 1인 변수 다섯 개를 쓴다. 절감액 합에 음수를 붙이고 네 쌍 중 함께 선택한 쌍마다 11만 원을 더해 최솟값을 찾는다. 충돌하는 편 하나를 빼면 최대 10만 원을 포기하고 적어도 11만 원의 벌점을 없앤다. 다섯 편을 모두 골랐을 때 벌점 11만 원을 한 번만 더하면 점수가 −34 + 11 = −23(만 원)이 된다. 최적 배정의 −18만 원보다 낮으므로 충돌 여부만으로는 이 목적식을 구현할 수 없다.</p>
<h3>검증까지 끝낼 시간은 얼마인가?</h3>
<p>목표는 1초 안에 검증을 마친 최적안을 얻을 확률 95% 이상이다. 고정 시간 0.50초와 표본당 0.05초를 더하면 10회까지 가능하다. 표본마다 독립적으로 25% 확률로 최적해를 얻는다고 두면 n회 중 한 번 이상 성공할 확률은 1 − 0.75ⁿ이다. 10회는 94.37%, 11회는 95.78%다. 11회에는 1.05초가 걸린다. 다른 조건이 같다면 표본 한 번에 허용되는 시간은 500/11 ms, 약 45.45 ms다. 이 가정에서는 0.08초에 정확해를 내는 동적계획법을 택한다.</p>
</details>

[21강 배차 실습](https://infant83.io/AI_Tech_Review/lectures/dqe-2026-12-22/)에서도 두 선택의 곱이 비용을 바꿨다. 그때는 추가 인건비를 내면 게이트를 함께 쓸 수 있었다. 여기서는 돈을 더 내도 동시에 두 항공기를 연결할 수 없다. 두 사례의 비용 항을 바꿔 써도 되는지 생각해 보자.

실제 D-Wave 2000Q 연구는 여러 게이트를 오가는 승객의 이동시간을 다룬 소규모 사례다.<span class="citation">[<a href="#ref-2">2</a>]</span> 공항에서 이 문제를 시험한다면 먼저 탑승교를 배정한 덕분에 버스 운행을 실제로 몇 번 취소할 수 있었는지 기록하자. 두 편이 버스를 공유한다면 한 편의 배정만 바꿔서는 운행비가 줄지 않을 수 있다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://www.cs.princeton.edu/courses/archive/spr05/cos423/lectures/06dynamic-programming.pdf">K. Wayne, 6. Dynamic Programming, lecture slides for J. Kleinberg and É. Tardos, <em>Algorithm Design</em> (Addison-Wesley, 2005), Sec. 6.1, slides 8–9.</a></li>
<li id="ref-2"><a href="https://doi.org/10.1007/978-3-030-14082-3_9">T. Stollenwerk, E. Lobe, and M. Jung, Flight gate assignment with a quantum annealer, in <em>Quantum Technology and Optimization Problems</em>, edited by S. Feld and C. Linnhoff-Popien, Lecture Notes in Computer Science Vol. 11413 (Springer, Cham, 2019), pp. 99–110.</a> <a href="https://arxiv.org/pdf/1811.09465v2#page=6">arXiv:1811.09465 (2018), Fig. 4.</a></li>
</ol>

## 작성과 검증

원호와 웹 안내는 2026년 12월 30일자다. 편집부(AEDAUT)가 원호 두 쪽을 검토하고 32개 배정과 성공 확률을 독립적으로 검산했다. 벌점을 한 번만 매기는 반례는 웹에서 추가했다. 시간표·절감액·확률·소요 시간은 교육용 가정이다. 실제 공항이나 양자 장비에서 측정하지 않았다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
