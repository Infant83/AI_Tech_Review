초전도 칩에서 큐비트 하나의 주파수를 정하는 엔지니어에게는 두 가지 계산이 필요하다. 이웃의 제어선에서 새어 들어오는 마이크로파가 이 큐비트를 얼마나 흔들까. 반대로 이 큐비트를 돌리려고 신호를 보낼 때 이웃은 얼마나 영향을 받을까.

IQM의 Wesdorp 연구진은 두 방향의 영향을 함께 계산해 큐비트의 주파수를 하나씩 조정했다. 비교 기준으로 이웃한 큐비트의 주파수를 약 90 MHz 차이가 나는 두 그룹에 나눠 배정했다. 이 배치에서 46개 큐비트에 각자 다른 무작위 연산을 동시에 시키자, 16 ns 동안 상태를 90도 회전시키는 게이트의 평균 오류가 개별 구동 때의 0.043%에서 0.102%로 커졌다. 주파수를 다시 배정한 뒤에는 개별 구동에서 0.034%, 동시 구동에서 0.036%였다.<span class="citation">[<a href="#ref-1">1</a>]</span>

오류 분포를 보면 어느 큐비트가 이득을 봤는지 알 수 있다. 한 제어선의 신호가 다른 큐비트에 강하게 전달되는 쌍이 서로 가까운 주파수를 쓰면, 한쪽을 겨냥한 펄스에 다른 쪽도 반응하기 쉽다. 연구진이 주파수를 바꾸자 처음부터 잘 작동하던 큐비트의 성능은 대체로 유지됐고, 동시 구동에서 큰 오류를 내던 쪽이 크게 개선됐다. 대신 칩에서 쓰는 최저 주파수와 최고 주파수 사이가 벌어졌다. 별도의 20 ns 실험에서는 주파수를 다시 배정하고 제어선 12개에 보낼 펄스에서 간섭을 일으키는 주파수 성분을 줄였다. 그 결과 197 MHz 범위에서 동시 구동 평균 오류를 0.047%로 측정했다.<span class="citation">[<a href="#ref-1">1</a>]</span>

실리콘 스핀 큐비트에서는 이웃이 남긴 흔적을 위상으로 측정한 사례가 있다. Wu 연구진은 가운데 스핀을 구동하지 않은 채 양옆의 스핀을 하나씩 구동했다. 이때 가운데 스핀에 생긴 두 위상 변화의 적합값을 더하자 양옆을 동시에 구동할 때 측정한 위상 변화와 잘 맞았다.<span class="citation">[<a href="#ref-2">2</a>]</span> 이처럼 쌍으로 잰 값이 여러 큐비트를 한꺼번에 구동할 때도 맞아야 보정에 드는 수고를 줄일 수 있다. 다음에 눈여겨볼 대목은 한 번 정한 주파수 배치가 두 큐비트를 얽는 연산을 섞은 회로에서도 효과를 내는지다.

## 참고문헌

<ol class="reference-list"><li id="ref-1">J. J. Wesdorp et al., <a href="https://doi.org/10.1103/qhss-mgkt">Mitigating crosstalk errors for simultaneous single-qubit gates on a superconducting quantum processor</a>, PRX Quantum <strong>7</strong>, 043051 (2026).</li><li id="ref-2">Y.-H. Wu, L. C. Camenzind, P. Bütler, I. K. Jin, A. Noiri, K. Takeda, T. Nakajima, T. Kobayashi, G. Scappucci, H.-S. Goan, and S. Tarucha, <a href="https://doi.org/10.1038/s41567-026-03466-2">Simultaneous high-fidelity single-qubit gates in a spin qubit array</a>, Nat. Phys. (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)가 Wesdorp 등의 출판판 본문과 그림 2·3·6의 설명을 공개 저자판 v1과 대조했다. Wu 등의 10월 연구는 출판판 그림 4·5와 본문을 확인했다. 오류는 무작위 벤치마킹에서 추정한 단일 큐비트 게이트당 평균값이다. 편집부는 원자료를 재분석하지 않았다. 별도 인적 감수는 없었다. 원호와 근거 기준일은 2026년 12월 15일이다. {{AI_MODEL_DISCLOSURE}}
