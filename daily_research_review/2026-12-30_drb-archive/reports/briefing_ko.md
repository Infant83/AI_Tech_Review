양자 프로세서가 한 번에 견뎌야 하는 시간은 길어야 3.21초다. 그렇게 짧은 계산을 한 대에서 모두 마치려면 3.37일이 걸린다. Kanasugi 연구진이 철 두 개와 황 두 개가 핵심을 이루는 [2Fe–2S]²⁻ 클러스터 모형의 바닥상태 에너지를 구하는 데 필요한 자원을 추산한 결과다.<span class="citation">[<a href="#ref-1">1</a>]</span>

철 주변의 전자들은 에너지가 비슷한 여러 궤도에 걸쳐 분포한다. 어떤 궤도에 전자를 놓을지 한 가지 배치만 골라서는 이들이 서로 영향을 주며 만드는 낮은 에너지 상태를 설명하기 어렵다. 연구진은 공간 궤도 20개에 전자 30개를 두고, 이 모형의 에너지를 1.6밀리하트리의 정밀도로 추정하는 문제를 택했다.

양자 위상 추정은 상태가 시간에 따라 얼마나 빠르게 위상을 쌓는지로 에너지를 읽는다. 이때 전자들의 운동과 상호작용을 나타내는 수많은 항을 매번 모두 계산하면 한 회로가 길어진다. Günther 연구진은 일부 항만 매번 적용하고 나머지는 무작위로 뽑는 방법을 연구했다.<span class="citation">[<a href="#ref-2">2</a>]</span> Kanasugi 연구진은 여기서 한 걸음 더 나아갔다. 전자 수가 같은 영역의 에너지 준위는 그대로 두고, 소수의 항에 큰 가중치가 모이도록 식을 바꿨다. 그만큼 무작위로 처리할 항들의 부담이 작아진다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[앞선 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/)에서는 효소 모형으로 최장 회로와 전체 계산 시간의 차이를 살폈다. 이번에는 기계를 여섯 대로 늘려 보자. 진화 시간을 달리해 가며 위상을 읽을 때 각 조건에서 측정을 반복해야 한다. 이 반복을 여섯 대가 고르게 나눠 맡으면 약 13.5시간 뒤에 결과를 모을 수 있다. 기계 사이에 얽힘을 만들 필요도 없다.

여기서 줄어든 것은 결과를 기다리는 시간이다. 한 대에 필요한 물리 큐비트 약 8만 200개에 3.37일을 시간으로 바꿔 곱하면 약 649만 큐비트·시간이다. 여섯 대에서는 큐비트 수가 여섯 배, 각 장치의 가동 시간은 6분의 1이어서 곱은 그대로다. 반면 Oshio 연구진의 진폭 추정법은 여러 갈래의 큐비트를 처음부터 하나의 얽힌 상태로 준비한다.<span class="citation">[<a href="#ref-3">3</a>]</span> 독립적으로 측정을 나눌 수 있는 장치 여섯 대가 이 작업까지 해낼지는 장치 사이의 연결에 달려 있다.

위 시간은 초전도 장치의 물리 오류율을 0.1%, 표면 코드 한 주기를 1마이크로초로 둔 추정치다. 초기 상태에서 바닥상태가 나올 확률이 99%를 넘는다고 가정했고 그 상태를 준비하는 시간은 빠져 있다.<span class="citation">[<a href="#ref-1">1</a>]</span> 측정을 반복할 때마다 그 준비도 되풀이해야 한다. 다음으로 알고 싶은 수치는 한 번의 준비에 드는 시간이다.

## 참고문헌

<ol class="reference-list"><li id="ref-1">S. Kanasugi, R. Toshio, K. Maruyama, and H. Oshima, <a href="https://doi.org/10.1103/863w-jxzp">Enabling chemically accurate quantum phase estimation in the early fault-tolerant regime via unitary weight concentration</a>, PRX Quantum <strong>7</strong>, 043061 (2026).</li><li id="ref-2">J. Günther, F. Witteveen, A. Schmidhuber, M. Miller, M. Christandl, and A. W. Harrow, <a href="https://doi.org/10.1103/ynxb-p2xq">Phase estimation with partially randomized time evolution</a>, PRX Quantum <strong>7</strong>, 020332 (2026).</li><li id="ref-3">K. Oshio, K. Wada, and N. Yamamoto, <a href="https://doi.org/10.1103/kj68-lpjp">Near-Heisenberg-limited parallel amplitude estimation with logarithmic-depth circuits</a>, Phys. Rev. Lett. <strong>137</strong>, 270601 (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)는 [1]의 식 (45)·(46), 표 II·IV·XVII(c)를 [저자판 v3](https://arxiv.org/html/2603.22778v3)와 대조했다. [2]의 초록과 [3]의 출판 초록 및 [저자판 정리 1](https://arxiv.org/html/2508.06121v3)을 확인했다. 시간 환산과 곱셈은 편집부가 검산했다. 장치 실험이나 계산 재현, 별도의 인적 감수는 하지 않았다. {{AI_MODEL_DISCLOSURE}}
