열두 자리에 전자 열한 개를 놓고 가장 낮은 에너지의 상태를 찾는 데 회로 30층이 들었다. 전자를 하나 더 놓자 19층이면 됐다. 열두 자리를 세 줄에서 두 줄로 바꾸자 순서가 뒤집혔다. 열한 개일 때 16층, 열두 개일 때 18층이었다. Hashim 연구진이 양자 회로를 고전 컴퓨터로 시뮬레이션해 얻은 결과다.<span class="citation">[<a href="#ref-1">1</a>]</span>

이 연구에서 전자가 움직이는 무대는 허바드 모형이다. 전자는 이웃한 자리로 옮겨 갈 수 있고, 스핀이 서로 반대인 전자 둘이 한 자리를 차지하면 에너지가 올라간다. 전자들이 서로를 피해 자리를 고르는 효과까지 계산하려면 가능한 배치를 함께 다뤄야 한다. 밀도범함수이론에서는 이런 다체 효과를 전자가 느끼는 유효 퍼텐셜에 담아 계산을 줄이려 한다.

그 퍼텐셜에서 교환과 상관이 맡는 몫을 어떻게 알아낼까? Sheridan 연구진은 여덟 자리 사슬의 양자 장치 실험 데이터를 이용해 전자 밀도에 따른 교환·상관 에너지를 근사했다. 이 근사를 넣어 200자리 사슬의 밀도 분포를 계산한 곳은 고전 컴퓨터였다.<span class="citation">[<a href="#ref-2">2</a>]</span><span class="citation">[<a href="#ref-3">3</a>]</span>

Hashim 연구진은 여기에 스핀의 방향을 구별하는 질문을 더했다. 아래쪽 스핀 전자를 여섯 개로 고정하고 위쪽 스핀 전자를 다섯 개에서 여섯 개로 늘린다. 두 경우 모두 바닥상태 에너지에서 상호작용이 없을 때의 에너지와 평균 밀도로 계산한 반발 에너지를 뺀다. 이렇게 남은 교환·상관 에너지가 얼마나 달라졌는지로 위쪽 스핀에 대한 퍼텐셜을 추정할 수 있다.<span class="citation">[<a href="#ref-1">1</a>]</span>

연구진은 같은 자리에 있는 두 전자의 반발 에너지를 이웃 자리 간 이동 진폭의 네 배로 두고, 초기값을 세 번 달리해 에너지가 가장 낮게 나온 시도를 골랐다. 앞의 층수는 두 상태를 각각 정확한 바닥상태와 약 99%의 충실도로 준비하기 위해 저자들이 보고한 변분 회로의 반복 횟수다. 실제 장치에서 걸리는 시간은 따로 재야 한다. 어느 격자에서든 전자 열두 개일 때의 결과만 보면 차분의 한쪽을 놓친다. 두 교환·상관 에너지를 같은 양만큼 과대평가하면 빼는 순간 오차가 사라진다. 한쪽만 높게 나오면 그 오차가 그대로 퍼텐셜에 남는다.

## 참고문헌

<ol class="reference-list"><li id="ref-1">H. A. Hashim, V. Turkowski, and E. R. Mucciolo, <a href="https://doi.org/10.1103/ztdc-mg1x">Quantum algorithms to determine spin-resolved exchange-correlation potential for strongly correlated materials</a>, Phys. Rev. B <strong>114</strong>, 355135 (2026).</li><li id="ref-2">E. Sheridan, L. Mineh, R. A. Santos, and T. Cubitt, <a href="https://doi.org/10.48550/arXiv.2402.18534">Enhancing density functional theory using the variational quantum eigensolver</a>, arXiv:2402.18534v1 (2024).</li><li id="ref-3">S. Stanisic, J. L. Bosse, F. M. Gambetta, R. A. Santos, W. Mruczkiewicz, T. E. O’Brien, E. Ostby, and A. Montanaro, <a href="https://doi.org/10.1038/s41467-022-33335-4">Observing ground-state properties of the Fermi-Hubbard model using a scalable algorithm on a quantum computer</a>, Nat. Commun. <strong>13</strong>, 5743 (2022).</li></ol>

## 작성·검증

편집부(AEDAUT)는 [1]의 출판 초록과 [저자판 v2](https://arxiv.org/html/2603.16605v2)를 대조했다. 수치와 식은 저자판 표 3, 식 (36)–(38)을 따랐다. [2]의 그림 4·8과 [3]의 그림 4에서 계산과 실험의 역할을 확인했다. 오차의 상쇄는 편집부의 해석이다. [1]의 출판 전문 및 별도 보충자료는 확인하지 못했다. 계산 재현과 별도 인적 감수는 하지 않았다. {{AI_MODEL_DISCLOSURE}}
