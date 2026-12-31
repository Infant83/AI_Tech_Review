스핀이 12개일 때 찾은 연산 순서를 48개짜리 격자에 그대로 반복해도 될까. 꼭짓점을 공유하는 삼각형이 이어지는 카고메 격자에서는 가까운 스핀끼리 서로 영향을 준다. 아주 짧은 시간에는 멀리 떨어진 스핀의 영향이 작다. Karacan 연구진은 이 점에 착안해 작은 격자에서 조정한 양자 게이트를 큰 격자의 같은 자리에 반복해 놓았다.<span class="citation">[<a href="#ref-1">1</a>]</span>

연구진이 만든 회로에는 시간의 방향을 고르는 큐비트가 하나 있다. 한쪽에서는 스핀들이 일정 시간 앞으로 변하고, 다른 쪽에서는 같은 시간만큼 거꾸로 변한다. 두 경로의 상대 위상에 에너지 정보가 담긴다. 모든 게이트에 이 큐비트를 연결하면 회로가 길어진다. 앞선 연구에서 Karacan은 두 경로가 대부분의 연산을 공유하도록 설계하고 일부 층에만 제어를 걸었다.<span class="citation">[<a href="#ref-2">2</a>]</span>

이번 연구에서 48개 스핀의 두 경로를 만드는 데 필요한 두 큐비트 B 게이트는 모두 960개였다. 연구진은 모형의 시간 t = 0.1에서 무작위로 고른 곱상태 20개를 각각 두 방식으로 변화시켰다. 하나는 압축한 회로를 모사하는 계산이고, 다른 하나는 시간을 더 잘게 나눈 4차 트로터 계산이다. 두 출력 상태가 얼마나 겹치는지로 평가한 평균 비충실도는 약 1%였다. 두 계산 모두 고전 컴퓨터에서 수행했고, 48개 스핀을 표현할 때 담을 수 있는 얽힘의 양에도 한계가 있었다.<span class="citation">[<a href="#ref-1">1</a>]</span>

논문이 증명한 수렴 조건은 제어를 붙이기 전의 문제에 적용된다. 국소 상호작용이 병진 대칭을 이루고 시간 간격이 충분히 짧을 때, 최소 깊이 회로의 초기 게이트를 어떻게 골라야 최적화가 수렴하는지 밝혔다. 저자들은 시간 방향을 선택하는 회로를 이 정리의 범위에서 제외했다.<span class="citation">[<a href="#ref-1">1</a>]</span> 따라서 48개 스핀의 결과를 더 긴 시간으로 확장하려면 작은 격자의 경계가 계산에 영향을 주기 시작하는 시점부터 살펴야 한다.

실제 장치에서 같은 회로가 얼마나 정확할지도 별도의 질문이다. Chen 연구진은 초전도 큐비트 한 쌍에 40나노초 펄스를 가해 B 게이트 하나의 오차를 0.50%로 측정했다.<span class="citation">[<a href="#ref-3">3</a>]</span> 이 측정에는 카고메 회로에 쓰이는 다른 큐비트 쌍의 편차나 여러 게이트를 동시에 켰을 때의 간섭이 들어 있지 않다. 실제 장치에서 압축의 효과를 살피려면 어떤 관측량을 읽을지도 정해야 한다.

[12월 6일에 다룬 실험](https://infant83.io/AI_Tech_Review/briefings/2026-12-06/)에서 D’Anna 연구진은 이온트랩 장치로 보손 두 개가 5×4 격자에 어떻게 퍼지는지 추적했다.<span class="citation">[<a href="#ref-4">4</a>]</span> 입자 수가 보존된 표본을 골라 각 자리가 차 있을 확률을 구했다. 카고메 회로를 장치에 옮긴다면 두 스핀 사이의 상관관계를 이처럼 직접 비교해 볼 수 있다. 회로를 줄인 뒤에도 관심 있는 물리량을 얼마나 정확히 읽을 수 있는지 묻는 방법이다.

## 참고문헌

<ol class="reference-list"><li id="ref-1">E. Karacan, I. N. M. Le, M. D’Anna, J. Carrasquilla, C. B. Mendl, and I. Rojkov, <a href="https://doi.org/10.1103/5m48-dc9z">Near-optimal quantum time evolution circuits via provably convergent compression</a>, Phys. Rev. Lett. <strong>137</strong>, 270603 (2026).</li><li id="ref-2">E. Karacan, <a href="https://doi.org/10.1103/j26w-w48j">Phase estimation with compressed controlled time evolution</a>, Phys. Rev. A <strong>113</strong>, 042420 (2026).</li><li id="ref-3">Z. Chen, W. Liu, Y. Ma, W. Sun, R. Wang, H. Wang, H. Xu, G. Xue, H. Yan, Z. Yang, J. Ding, Y. Gao, F. Li, Y. Zhang, Z. Zhang, Y. Jin, H. Yu, J. Chen, and F. Yan, <a href="https://doi.org/10.1038/s41567-025-02990-x">Efficient implementation of arbitrary two-qubit gates using unified control</a>, Nat. Phys. <strong>21</strong>, 1489 (2025).</li><li id="ref-4">M. D’Anna, Y. Zhang, R. Wiersema, M. S. Rudolph, and J. Carrasquilla, <a href="https://doi.org/10.1126/sciadv.aed8045">Circuit compression for 2D quantum dynamics</a>, Sci. Adv. <strong>12</strong>, eaed8045 (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)가 [1]의 출판 초록과 [저자판 v2](https://arxiv.org/html/2605.17067v2)의 정리 1, 그림 3, 제어 회로에 관한 후주와 보충자료를 대조했다. [2]의 [저자판 v2](https://arxiv.org/html/2511.21225v2)에서 두 경로의 구성을, [3]의 출판본 그림 4a에서 게이트 오차를 확인했다. [4]는 [저자판 v2](https://arxiv.org/html/2507.01883v2) 부록 C와 표 II를 재확인했다. 계산을 독립 실행하지 않았다. {{AI_MODEL_DISCLOSURE}}
