스핀 하나를 뒤집어 본 뒤 그 변화를 거절했다. 고전 컴퓨터라면 저장해 둔 배열로 돌아가면 된다. 양자컴퓨터에서는 수락 여부를 알아보려고 보조 큐비트를 읽는 순간, 그와 얽힌 스핀의 상태까지 달라질 수 있다. 뒤집는 연산을 거꾸로 해도 측정이 남긴 변화는 어떻게 지울까?<span class="citation">[<a href="#ref-1">1</a>]</span><span class="citation">[<a href="#ref-2">2</a>]</span>

일정한 온도에서 자석이 얼마나 자화되는지 계산하려면 에너지가 가장 낮은 상태만 보아서는 부족하다. 열에 들뜬 상태도 그 온도에 맞는 비중으로 계산에 들어가야 한다. 메트로폴리스 알고리즘은 상태를 바꾸어 보면서 에너지가 올라가는 제안도 때때로 받아들여 이 비중을 맞춘다. 거절한 자리에서 다음 시도를 어떻게 시작하느냐도 최종 분포를 결정한다.<span class="citation">[<a href="#ref-1">1</a>]</span><span class="citation">[<a href="#ref-2">2</a>]</span>

Temme 연구진은 거절 뒤에 측정을 반복해 출발점으로 돌아가는 절차를 고안했다.<span class="citation">[<a href="#ref-2">2</a>]</span> Jiang과 Irani는 첫 판정의 의미를 바꿨다. 이동 전후의 에너지를 여러 차례 추정하고 각각의 중앙값으로 수락 확률을 계산한다. 이 확률에 작은 계수 τ²을 곱해 보조 큐비트가 1로 읽힐 가능성을 낮춘다. 그러면 흔히 나오는 0이 두 에너지에 관해 드러내는 정보가 줄어 측정으로 인한 변화도 작아진다.<span class="citation">[<a href="#ref-1">1</a>]</span>

첫 결과가 1이면 이동을 받아들인다. 0이면 판정에 쓴 회전을 되감고 한 번 더 읽는다. 여기서 1이 나오면 이 경로도 수락으로 센다. 두 수락 경로가 전체 상태 변화에 기여하는 항은 τ의 제곱 차수에서 같다. 두 번 연속 0이 나올 때만 이동과 에너지 추정을 거꾸로 수행한다. 복원이 끝날 때까지 재시도할 필요가 없어진다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[앞서 살핀 열상태 준비법](https://infant83.io/AI_Tech_Review/reviews/2026-08-31_thermal-quantum-states-exciton-validation/)은 스핀과 접촉하는 작은 열저장고를 매번 초기화했다.<span class="citation">[<a href="#ref-3">3</a>]</span> 이번에는 한 단계에서 거절을 처리하는 일이 간단해졌다. 그래도 열평형에 이르기까지 몇 단계가 걸릴지는 따로 따져야 한다. 에너지 추정 정밀도와 제안 방식, 목표 오차를 고정해 같은 혼합 시간을 놓고 보면, τ를 절반으로 줄일 때 논문이 정한 반복 횟수는 네 배가 된다. 큰 자석에서도 빠르게 섞이는지는 여전히 열린 질문이다.<span class="citation">[<a href="#ref-1">1</a>]</span>

## 참고문헌

<ol class="reference-list"><li id="ref-1">J. Jiang and S. Irani, <a href="https://doi.org/10.1103/xxq6-d82l">Quantum Metropolis sampling via weak measurement</a>, PRX Quantum <strong>7</strong>, 043058 (2026).</li><li id="ref-2">K. Temme, T. J. Osborne, K. G. Vollbrecht, D. Poulin, and F. Verstraete, <a href="https://doi.org/10.1038/nature09770">Quantum Metropolis sampling</a>, Nature <strong>471</strong>, 87 (2011).</li><li id="ref-3">J. Lloyd and D. A. Abanin, <a href="https://doi.org/10.1103/cbrd-ssnm">Quantum thermal state preparation for near-term quantum processors</a>, Phys. Rev. X <strong>16</strong>, 031053 (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)는 [1]의 그림 1과 식 (6)–(9), 부록 B·C, [2]의 [저자본 v2](https://arxiv.org/html/0911.3635v2) 그림 3, [3]의 열저장고 초기화 방식을 대조했다. 네 배는 정리 2와 부록 식 (C7)의 반복 횟수를 정수로 올리기 전에 계산한 비율이다. 장치 실행과 별도 인적 감수는 없었다. {{AI_MODEL_DISCLOSURE}}
