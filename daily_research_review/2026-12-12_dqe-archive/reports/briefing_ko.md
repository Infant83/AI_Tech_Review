박막을 얹은 이동대(스테이지)가 멈췄다. 다음 검사를 시작하려면 스테이지에 달린 거울이 목표 위치에서 얼마나 벗어났는지 알아야 한다. 담당자에게 허용된 0.90초에는 광원을 준비하고 간섭계를 안정시키는 시간도 들어간다.

[PDF 1쪽의 문제와 그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-12-daily-quantum-exercise.pdf#page=1)을 보고 15분 동안 풀어 보자. [해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-12-daily-quantum-exercise.pdf#page=2)에서 시작한다. 두 장비의 사양은 교육용으로 정했다.

그림 가운데서 두 곡선은 같은 높이를 지난다. 거울이 조금 움직일 때 ‘+’로 분류되는 검출 결과의 비율은 어느 쪽에서 더 크게 바뀔까? 가파른 곡선에서는 작은 움직임도 신호에 크게 나타난다. 단, 두 광자 간섭계는 쌍을 이룬 광자 중 하나라도 놓치면 그 쌍을 표본에 넣지 못한다. **보낸 광자 수와 변위 추정에 쓸 수 있는 표본 수**를 각각 적어 보자.

<details><summary>검산과 장비 선택 근거 보기</summary>
<h3>같은 빛을 보냈을 때</h3>
<p>원점에서 ‘+’ 확률은 두 장비 모두 ½이다. 왕복 위상 φ에 대한 기울기는 레이저 간섭계(C)가 0.50 rad⁻¹, 두 광자 간섭계(Q)가 0.90 rad⁻¹이다. 두 광자가 만드는 상대위상은 2φ이지만 간섭무늬의 대비가 0.90이어서 기울기 비는 1.8이다. 위상 주기는 각각 2π와 π다. 보조 센서로 |φ| &lt; 0.10 rad인 범위를 찾으면 같은 신호를 내는 다른 위치와 혼동하지 않는다.</p>
<p>유효 표본 수를 기댓값 M으로 근사하면 원점에서 비율의 표준오차는 1/(2√M)이다. 이를 기울기로 나누고 50 nm/rad를 곱하면 변위의 표준편차를 얻는다. 광자 1만 개를 보내면 C는 평균 8,000건을 검출한다. Q에서 두 광자가 모두 검출되는 쌍은 5,000쌍 중 평균 5,000 × 0.80² = 3,200쌍이다. 표준편차는 C가 0.559 nm, Q가 0.491 nm다.</p>
<h3>같은 정밀도를 요구할 때</h3>
<p>표준편차를 0.60 nm 이하로 맞추는 데 필요한 최소 입사량을 올림하면 C는 8,681광자, Q는 3,349쌍이다. C는 0.15 + 8,681/20,000 = 0.58405초가 걸린다. Q는 0.30 + 3,349/5,000 = 0.9698초가 걸린다. 시한 안에 Q가 보낼 수 있는 3,000쌍으로는 표준편차가 0.634 nm다. 주어진 조건에서는 C를 유지한다.</p>
<h3>광원 사양서에 쓸 두 가지 기준</h3>
<p>검출 효율과 대비, 고정 시간이 그대로라면 시한을 지키는 데 Q는 초당 3,349/0.60쌍이 필요하다. 정수로는 초당 5,582쌍부터다. 반면 C보다 먼저 결과를 내기 위해 Q가 수집에 쓸 수 있는 시간은 0.58405 − 0.30 = 0.28405초 미만이다. 초당 3,349/0.28405쌍을 넘어야 하므로 정수로는 11,791쌍부터다. 이 두 번째 기준은 편집부가 추가로 계산했다.</p>
<p>두 기준은 유효 표본 수의 기댓값을 쓴 원점 근방의 추정치다. 매번 그만큼 검출된다는 보장은 없다. 광원을 더 밝게 했을 때 여러 쌍이 함께 방출돼 대비가 낮아지면 필요한 쌍 수부터 다시 구해야 한다.</p>
</details>

장비를 시험한다면 같은 크기의 변위를 반복해서 주고 측정 순서를 무작위로 바꿔 볼 수 있다. 결과가 얼마나 흩어지는지, 평균이 기준값에서 얼마나 벗어나는지, 재시도까지 포함해 몇 번이나 마감 시각을 넘겼는지 따로 기록한다. 미국 국립표준기술연구소(NIST)의 교정 절차는 기준 간섭계와 시험 장비를 비교하면서 시간이 지날수록 영점이 얼마나 변하는지도 살핀다.<span class="citation">[<a href="#ref-1">1</a>]</span>

Slussarenko 등은 복굴절로 생긴 위상차를 측정했다. 검출 신호를 세 종류로 나누고 광자 손실을 감안해도 위상 불확도는 샷 잡음 한계보다 작았다. 이때 기준은 같은 수의 광자를 손실 없이 하나씩 독립적으로 쓸 때의 정밀도다.<span class="citation">[<a href="#ref-2">2</a>]</span> 연습문제에서는 광자 두 개가 모두 검출된 사건만 두 부류로 나눈다. 박막 검사 장비가 결과를 돌려주는 시간은 별도로 측정해야 한다.

[양자 회로 리뷰의 그림 1](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/)과 [광자 양자정보 강의 2쪽 식 (L1-6)](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-photonic-fault-tolerant-computing-l001-notes-ko.pdf#page=2)에서는 두 진폭을 다시 합칠 때 상대위상이 측정 확률을 어떻게 바꾸는지 계산한다. 그 예의 코사인 곡선과 이 문제의 사인 곡선에서 원점의 기울기를 비교해 보면, 간섭계를 어느 위치에 맞춰 두는지가 왜 중요한지 알 수 있다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://www.nist.gov/publications/test-and-calibration-displacement-measuring-laser-interferometers">J. A. Stone, Jr., Test and calibration of displacement measuring laser interferometers, in Proceedings of the 3rd International Conference on Mechanical Metrology (CIMMEC III), Gramado, Brazil (2014).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41566-017-0011-5">S. Slussarenko, M. M. Weston, H. M. Chrzanowski, L. K. Shalm, V. B. Verma, S. W. Nam, and G. J. Pryde, Unconditional violation of the shot-noise limit in photonic quantum metrology, Nat. Photonics <strong>11</strong>, 700 (2017).</a></li>
</ol>

## 작성·검증 범위

원호는 2026-12-12, 웹 편집과 추가 근거 확인은 2026-12-16이다. AEDAUT은 원본 3쪽과 도표, 한영 안내를 대조하고 표본 수·정밀도·검사 시간을 고전 계산으로 독립 검산했다. [NIST 논문](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=916311)의 교정 절차와 [광학 실험 논문의 공개 원고](https://arxiv.org/abs/1707.08977v2)에서 손실과 검출 사건을 세는 방식을 확인했다. 공개판 2쪽의 기울기 표현과 패리티를 측정하는 출력을 바로잡고 4쪽에 편집 내역을 실었다. 실제 장비나 양자 프로세서로 실험하지 않았다. ADOPT은 등록과 공개 검증을 지원했다. 별도의 사람 감수는 확인되지 않았다.

{{AI_MODEL_DISCLOSURE}}
