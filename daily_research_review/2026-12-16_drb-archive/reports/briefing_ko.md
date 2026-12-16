수소 분자의 바닥상태 에너지를 구하는 실험에서 연구진은 양자회로를 세 번 조정했다. 첫 번째 조정에만 측정 110만 회가 들어갔다. 다음 두 번에는 각각 220만 회가 필요했다. Ferreira-Martins 연구진이 이온트랩 양자컴퓨터 IonQ Forte에서 수행한 실험의 측정 조건을 곱해 본 값이다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[변분 양자 고유값 풀이(VQE)](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에서는 양자칩에서 에너지를 측정하고 고전 컴퓨터가 다음 회전 각도를 정한다. 수소 분자의 전자 두 개가 네 스핀 궤도 중 어느 둘을 차지할지 고르는 방법은 여섯 가지다. 연구진은 이 여섯 배치가 양자 상태에 얼마나씩 섞이는지를 회로의 회전 각도로 조절했다. 이렇게 만든 상태의 에너지는 각 배치가 나타날 확률과 배치 사이의 간섭에 따라 달라진다. 그래서 측정 방법을 바꿔 가며 같은 상태를 거듭 준비해야 한다.<span class="citation">[<a href="#ref-1">1</a>]</span>

각도를 얼마나 움직이면 상태가 얼마나 달라질까? 지구본에서 경도를 1도 바꿔도 적도와 북극 근처에서 이동한 거리가 다르다. 양자 자연 기울기법은 이처럼 각도에 따라 달라지는 상태 사이의 거리를 고려해 에너지가 낮아지는 방향을 잡는다.<span class="citation">[<a href="#ref-2">2</a>]</span> 이번 연구진은 실수인 확률진폭 여섯 개를 고차원 단위 구면의 한 점으로 나타냈다. 이 좌표에서는 각도 변화와 거리를 잇는 계수를 식으로 구할 수 있다. 그만큼 양자칩에 물어볼 일이 줄어든다. 연구진의 최적화 방법인 EGT-CG는 앞선 탐색 방향을 이 구면의 새 위치로 옮겨 현재의 기울기와 결합한다.<span class="citation">[<a href="#ref-1">1</a>]</span>

에너지와 그 기울기를 구하는 일은 여전히 남는다. 한 단계에 에너지를 11번 추정하고, 추정할 때마다 다섯 가지 방식으로 측정했다. 이렇게 나뉜 55개 묶음에 처음에는 각각 2만 회, 다음 두 단계에는 각각 4만 회를 배정했다. 세 단계를 합친 550만 회는 오류를 줄이려고 일부 측정값을 걸러 내기 전의 횟수다. 회로를 얼마나 바꿀지 정하는 조건은 장치 잡음을 반영한 고전 모사로 검사했다.<span class="citation">[<a href="#ref-1">1</a>]</span>

논문에 실린 62.5%는 다른 계산에서 얻은 수치다. 특정 회전 게이트의 각도를 바꿔 가며 기울기를 구하는 네 항 공식을 기준으로 삼았다.<span class="citation">[<a href="#ref-3">3</a>]</span> 새 방법에서는 같은 측정값을 여러 각도에 공통으로 쓰고, 일부 회로는 회전 게이트를 덜 써도 된다. 저자들의 비용 모형에서 각도가 많아지면 한 번의 기울기 계산에 드는 비용이 기준의 8분의 3에 가까워진다.<span class="citation">[<a href="#ref-1">1</a>]</span> 실제 분자 계산에서 얼마나 절약되는지 알려면 두 방법으로 같은 에너지 오차에 도달할 때까지 측정한 횟수와 장치 사용 시간을 비교해야 한다.

## 참고문헌

<ol class="reference-list"><li id="ref-1">A. J. Ferreira-Martins, R. M. S. Farias, G. Camilo, T. O. Maciel, A. Tosta, R. Lin, A. Alhajri, T. Haug, and L. Aolita, <a href="https://doi.org/10.1038/s41534-026-01425-6">Quantum optimization with exact geodesic transport</a>, npj Quantum Inf. (2026).</li><li id="ref-2">J. Stokes, J. Izaac, N. Killoran, and G. Carleo, <a href="https://doi.org/10.22331/q-2020-05-25-269">Quantum natural gradient</a>, Quantum <strong>4</strong>, 269 (2020).</li><li id="ref-3">G.-L. R. Anselmetti, D. Wierichs, C. Gogolin, and R. M. Parrish, <a href="https://doi.org/10.1088/1367-2630/ac2cb3">Local, expressive, quantum-number-preserving VQE ansätze for fermionic systems</a>, New J. Phys. <strong>23</strong>, 113010 (2021).</li></ol>

## 작성·검증

편집부(AEDAUT)가 12월 16일 조기 공개본의 그림 5와 실험 방법, 보충식 S44를 저자판 v3와 대조했다. 측정 횟수는 보고된 조건으로 계산했다. 장치 실행 기록은 공개되지 않아 직접 대조하지 못했다. 별도 인적 감수는 없었다. 원호와 근거 기준일은 2026년 12월 16일이다. {{AI_MODEL_DISCLOSURE}}
