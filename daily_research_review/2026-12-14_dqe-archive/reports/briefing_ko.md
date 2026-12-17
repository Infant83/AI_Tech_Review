전극 속 리튬 자리가 절반만 차 있다. 모든 입자에 리튬이 절반씩 들어 있다는 뜻일까? 리튬이 없는 입자와 가득 찬 입자가 모체의 양을 기준으로 반씩 섞여 있어도 평균 조성은 같다. 전극 개발팀은 **중간 조성의 단일상이 이 혼합물보다 안정한지** 알아야 시편을 따로 만들지 결정할 수 있다.

[PDF 1쪽의 15분 문제](https://infant83.io/AI_Tech_Review/archive/files/2026-12-14-daily-quantum-exercise.pdf#page=1)에서 그림 1의 가로선 d = 0은 두 끝상을 섞은 경우다. 가운데 점의 오차 막대가 이 선을 가로지르는지 확인하자. 세 점을 차례로 이은 뒤 가운데 점을 조금 위로 옮기면 양쪽 선분의 기울기는 각각 어떻게 달라질까? [해설은 2쪽](https://infant83.io/AI_Tech_Review/archive/files/2026-12-14-daily-quantum-exercise.pdf#page=2)에서 시작한다.

<details><summary>상 안정성, 전압 오차와 계산 시한을 함께 검산하기</summary>
<h3>두 구간의 전압 차이</h3>
<p>0 K에서 세 조성만 경쟁한다고 가정한다. 모체의 양을 기준으로 두 끝상을 반씩 섞으면 에너지는 화학식 단위당 (0 − 1.000)/2 = −0.500 eV다. 초기 밀도범함수이론(DFT) 계산에서 중간상과 혼합물의 에너지 차이 d는 −42~+18 meV여서 어느 쪽이 안정한지 알 수 없다. 정밀 계산값 −0.520 eV에 모형과 계산의 최대 오차 6 + 3 = 9 meV를 적용하면 d는 −29~−11 meV다. 중간상이 이 범위 내내 더 안정하다.</p>
<p>그림의 d에 두 끝상을 잇는 직선의 에너지를 더하면 삽입 에너지 E가 된다. 리튬 하나가 들어갈 때 전자 하나가 이동하므로 이 단위에서 전압은 −ΔE/Δx다. 첫 구간은 0.520/0.5 = 1.040 V, 다음 구간은 0.480/0.5 = 0.960 V다. 중간점의 에너지가 9 meV 올라가면 첫 전압은 18 mV 내리고 둘째는 18 mV 오른다. 두 구간의 폭이 같아 평균은 여전히 1.000 V지만 두 전압의 차이는 80 mV에서 44 mV로 줄어든다. 반대로 9 meV 내려가면 차이는 116 mV까지 커진다.</p>
<p>각 전압의 허용오차가 20 mV이므로 중간점 에너지의 오차는 최대 10 meV까지 허용된다. 모형에 6 meV를 배정하면 계산에 쓸 수 있는 몫은 4 meV다. 계산 오차의 상한이 3 meV이므로 여유는 1 meV다.</p>
<h3>열 시간 안에 검증된 값을 얻을 확률</h3>
<p>양자 위상 추정(QPE)은 제어된 시간발전으로 생긴 상대위상을 측정해 활성공간 해밀토니안의 에너지 고유값을 추정한다. 독립 시행마다 검증된 바닥상태 에너지를 얻을 확률이 0.25라면 n회 안에 한 번 이상 성공할 확률은 1 − 0.75ⁿ이다. 95%에 도달하려면 11회가 필요하다. 준비에 2.2시간, 한 번에 0.8시간이 걸려 10시간 안에는 9회만 가능하다. 성공 확률은 92.49%다.</p>
<p>시행 횟수에 제한을 두지 않고 첫 성공에서 멈추면 QPE의 평균 소요 시간은 2.2 + 0.8/0.25 = 5.4시간이다. 평균은 짧아도 시한을 넘길 위험이 커서, 이 문제에서는 같은 활성공간의 에너지를 6시간에 구하는 고전 정확 대각화를 선택한다. 가정한 정밀 계산값을 얻으면 중간 조성의 시편을 합성한다.</p>
<p>QPE가 아홉 번의 기회로 승인 기준을 충족하려면 시행당 성공 확률이 1 − 0.05^(1/9) 이상이어야 한다. 예를 들어 시행 시간이 그대로라면 28.32%로 충분하다.</p>
</details>

실제로 후보를 좁힐 때는 Materials Project의 Battery Explorer에서 평균 전압과 방전 상태의 안정성으로 검색한 뒤, 전압 곡선의 각 구간에서 어떤 물질이 관여하는지 확인할 수 있다.<span class="citation">[<a href="#ref-1">1</a>]</span> Shahpouri와 Kalantarian은 리튬 망가니즈 산화물(LiMn₂O₄)의 전압 곡선이 평탄한 구간에서 살짝 꺾이는 현상을 전자 상태밀도의 변화와 연결했다.<span class="citation">[<a href="#ref-2">2</a>]</span> 시편을 만들었다면 낮은 전류에서 전압을 재고, 꺾이는 조성 부근에서 회절 무늬가 어떻게 달라지는지 함께 조사해 볼 수 있다.

계산을 반복해도 처음부터 제외한 전자 궤도의 효과가 새로 들어오지는 않는다. [CASH-QSE 리뷰 1절](https://infant83.io/AI_Tech_Review/reviews/2026-09-10_cash-qse-classical-quantum-chemistry/#section-1)은 어떤 전자와 궤도를 자세히 계산할지 정하는 활성공간을 설명한다. [Classiq 강의 L018의 식 (7.3)](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-classiq-qae-l018-notes-ko.pdf#page=9)은 초기 상태에 바닥상태가 얼마나 섞였는지와 위상을 허용 범위 안에서 찾을 확률을 구분한다. 이 문제의 시행당 성공률에는 결과 검증까지 포함된다.

Aspuru-Guzik 등은 물과 수소화리튬의 에너지를 구하는 양자 알고리즘을 고전 컴퓨터로 모사했다.<span class="citation">[<a href="#ref-3">3</a>]</span> 이 연습문제의 오류보정 양자컴퓨터 실행 시간은 교육용 가정이다.

## 참고문헌

<ol class="reference-list">
<li id="ref-1"><a href="https://docs.materialsproject.org/apps/explorer-apps/battery-explorer/tutorial">Materials Project, Battery Explorer, Tutorial (accessed 17 December 2026).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41598-024-65230-x">E. Shahpouri and M. M. Kalantarian, Origin of electrochemical voltage range and voltage profile of insertion electrodes, Sci. Rep. <strong>14</strong>, 14311 (2024).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1126/science.1113479">A. Aspuru-Guzik, A. D. Dutoi, P. J. Love, and M. Head-Gordon, Simulated quantum computation of molecular energies, Science <strong>309</strong>, 1704 (2005).</a></li>
</ol>

## 작성·검증 범위

원호는 2026-12-14, 웹 편집과 추가 근거 확인은 2026-12-17이다. AEDAUT은 교육용 가상 전극의 원본 3쪽과 그림, 한영 안내를 대조하고 고전 계산으로 독립 검산했다. 전압 차이의 범위, 오차 배분, 평균 소요 시간과 시행당 성공률 기준은 접힌 해설에서 추가로 계산했다. 이번 연습에서 전극 실험이나 양자 프로세서 실행은 없었다. ADOPT은 등록과 게시 검증을 지원했다. 별도의 사람 감수는 확인되지 않았다.

{{AI_MODEL_DISCLOSURE}}
