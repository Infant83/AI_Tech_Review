시간분해 분광 장비에 올릴 OLED 박막을 한 장만 고를 수 있다. 두 후보 중 분자 사이의 결합이 더 강한 쪽에 측정 시간을 쓰겠는가? [문제 1쪽의 그림 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-daily-quantum-exercise.pdf#page=1)에서 두 분자 아래에 그린 시간축을 먼저 보자.

분자가 빛을 흡수하면 전자와 그 전자가 떠난 자리에 생긴 정공이 서로 끌어당겨 한 쌍을 이룰 수 있다. 이 쌍을 여기자라고 한다. 이 문제에서는 처음에 주개 분자 D에 있던 여기 에너지를 이웃한 받개 분자 R에서 찾을 확률을 계산한다. 두 분자의 여기 에너지가 같은 공명 조건에서 진동과 탈위상, 여기자의 소멸은 생략한다. 두 후보의 해밀토니안은 모두 H = JX 꼴이다. 결합 세기 J는 A가 20 meV, B가 40 meV다.

매번 주개를 다시 여기한 뒤 이른 시점 t₁ 또는 늦은 시점 2t₁에 한 번 관측한다. 늦은 시점을 뽑을 확률 p는 0.40이다. **그렇게 고른 순간에 받개에서 여기자를 찾을 확률 S**가 큰 시료를 고른다. p를 바꿔도 같은 시료를 고를까? [PDF 해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-daily-quantum-exercise.pdf#page=2)에서 시작한다.

<details><summary>두 시료의 점수와 회로, 측정 오차가 순위에 미치는 영향 보기</summary>
<h3>받개에 도달한 뒤에도 시간은 흐른다</h3>
<p>X는 두 분자의 상태를 맞바꾸고 X² = I다. 주개에서 출발하면 시간 t에 받개에서의 진폭은 −i sin(Jt/ℏ), 확률은 sin²(Jt/ℏ)이다. t₁ = πℏ/(80 meV) ≈ 25.85 fs에서 A와 B의 확률은 각각 0.50과 1이다. 2t₁에서는 A가 1에 도달하는 동안 B의 여기는 이미 주개로 돌아와 받개 확률이 0이다.</p>
<p>따라서 S(A) = 0.5 + 0.5p, S(B) = 1 − p다. p = 0.40이면 0.70 대 0.60으로 A를 고른다. p = 1/3에서 동점이고 그보다 작으면 B가 앞선다. p를 0.30에서 0.50 사이로만 알고 이 범위 전체에서 같은 후보가 앞서야 한다면, 선정을 보류하고 두 시점을 어떤 비율로 관측할지부터 정한다.</p>
<h3>점수의 오차와 순위를 틀릴 확률</h3>
<p>한 샷마다 시점을 새로 뽑아 |0⟩에 X축 회전 Rx(2Jt/ℏ)을 적용하고 1이 나온 비율로 S를 추정한다. <a href="https://infant83.io/AI_Tech_Review/archive/files/2026-11-28-classiq-qae-l019-notes-ko.pdf#page=4">Classiq 강의 19 PDF 4쪽 식 (2.3)과 (2.4)</a>에서 회전각의 절반이 지수에 들어가는 것을 확인할 수 있다.</p>
<p>독립이고 편향이 없는 샷을 가정한다. 두 점수가 모두 오차 ±0.04 안에 들 확률을 95% 이상으로 만들려면 주어진 상한에서 후보당 N ≥ ln(80)/(2 × 0.04²)이면 된다. 1,370샷씩이면 충분하다. 두 후보에 고정 비용을 한 번만 더하면 0.30 + 2 × 1,370 × 0.00040 = 1.396초다. 가상의 시한 1.50초 안에 들지만, 이 문제에서는 정확한 답을 0.030초에 내는 고전 계산을 쓴다.</p>
<p>두 오차가 허용 범위 안이라면 점수 차이는 최대 0.08만큼 달라진다. 기준 조건에서는 실제 차이 0.10이 그보다 크다. 그런데 문제 PDF 4쪽처럼 p = 0.38이면 실제 점수는 A가 0.69, B가 0.62다. 1이 각각 895회와 900회 나오면 추정치는 약 0.6533과 0.6569다. 두 점수 모두 허용오차 안에 들면서 B가 앞선다.</p>
<p>이런 역전이 얼마나 흔할까? p를 0.38로 고정하고 두 후보의 샷도 서로 독립이라고 하자. B의 추정치가 A 이상이 되려면 B에서 A를 뺀 점수 차이가 참값보다 0.07 이상 커져야 한다. 두 표본평균의 차이에 회프딩 부등식 (2.7)을 적용하면 동점과 역전을 합친 확률은 exp(−1,370 × 0.07²) ≈ 0.00122 이하로 제한된다.<span class="citation">[<a href="#ref-1">1</a>]</span> 이는 모형에서 구한 상한이다. 샷 수를 늘려도 어느 시점을 더 자주 볼지는 정해지지 않는다.</p>
<p>진동이나 여러 개의 여기를 넣어 고전 계산이 느려지면 같은 모형과 관측 조건으로 다시 비교해 보자. 실제 장비에서 같은 정확도와 신뢰도를 지키면서 입력 준비부터 대기와 오류 완화, 후처리까지 1.50초 안에 끝내고 고전 계산보다 빨라야 한다.</p>
</details>

Lee 연구진은 분자 네 개의 여기자 모형을 두 큐비트에 담아 IBM 장비에서 시험했다. 변분 회로로 얻은 점유확률은 정확한 계산보다 느리게 진동했다.<span class="citation">[<a href="#ref-2">2</a>]</span> 특정 시점의 점유확률로 시료를 고른다면, 진동의 높이가 비슷해도 정점에 이르는 시간 차이가 문제가 된다. 분자 배열이 불규칙한 유기 반도체에서 더 먼 거리의 이동을 다룰 때는 Balzer와 Kassal의 수송 모형과도 비교해 볼 수 있다. 이 모형에는 여기가 여러 분자에 걸쳐 퍼지는 효과와 주변 분자 진동과의 결합이 들어 있다.<span class="citation">[<a href="#ref-3">3</a>]</span>

실제 박막 실험을 설계할 때는 [OLED 리뷰에서 다룬 광학 탈위상](https://infant83.io/AI_Tech_Review/reviews/2026-09-11_weekly-oled-inverse-design-excitonic-reliability/)을 떠올려 보자. 분자 사이의 위상 관계가 흐려지면 두 시점의 신호 차이가 어떻게 달라질지, 온도와 검출 방식을 기록하며 시험해 볼 수 있다. 소자 밖으로 나오는 광자 수를 주입한 전자 수로 나눈 외부양자효율은 같은 전류밀도에서 따로 측정해야 한다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1080/01621459.1963.10500830">W. Hoeffding, Probability inequalities for sums of bounded random variables, J. Am. Stat. Assoc. <strong>58</strong>, 13 (1963).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1021/acs.jctc.1c01296">C.-K. Lee, J. W. Z. Lau, L. Shi, and L. C. Kwek, Simulating energy transfer in molecular systems with digital quantum computers, J. Chem. Theory Comput. <strong>18</strong>, 1347 (2022).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1021/acs.jpclett.2c03886">D. Balzer and I. Kassal, Mechanism of delocalization-enhanced exciton transport in disordered organic semiconductors, J. Phys. Chem. Lett. <strong>14</strong>, 2155 (2023).</a></li>
</ol>

## 작성과 검증

2026년 12월 20일자 문제에 12월 21일 한영 안내와 근거 확인을 더했다. 편집부(AEDAUT)는 원본 3쪽과 공개판을 대조하고 고전 계산으로 독립 검산했다. 공개판 4쪽에 순위 역전 예를, 웹 해설에 그 확률의 상한을 덧붙였다. 물성값과 실행 시간은 교육용 가정이다. 실제 박막이나 양자 장치로 시험하지 않았다. 운영팀(ADOPT)이 발행 검증을 지원했다. 별도 사람 감수 기록은 없다.

{{AI_MODEL_DISCLOSURE}}
