황이 두 철 원자를 잇는 착물에서 총스핀이 0일 때부터 5일 때까지 각각 가장 낮은 에너지를 구했다. 여섯 값은 하나같이 기준 에너지보다 조금 높았다. 원호 PDF의 그림 1에서 눈여겨볼 곳은 양 끝이다. 총스핀 *S*가 0인 단일항은 0.952 mHa 높았고, *S*가 5인 상태는 0.117 mHa 높았다. 아래쪽 준위가 위쪽보다 더 많이 올라갔다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

[두 분자 구조의 에너지를 비교한 앞선 글](https://infant83.io/AI_Tech_Review/reviews/2026-10-21_sparse-reference-quantum-chemistry/)에서는 뺄셈을 하면 양쪽에 공통으로 들어간 오차가 사라지는 것을 보았다. 이번에는 분자 구조를 고정하고 스핀을 바꾼다. 여섯 준위가 똑같이 올라갔다면 간격은 그대로였을 것이다. 저자들이 공개한 에너지에서 양 끝의 차이를 직접 구해 보니, 기준 계산에서 12.514 mHa였던 간격이 **11.679 mHa**로 좁아졌다 <span class="citation">[<a href="#ref-2">2</a>]</span>. 1 mHa는 에너지 단위인 하트리의 1,000분의 1이다.

연구진은 IBM 시카고 양자 프로세서에서 전자 배치를 뽑았다. 전자 수가 맞는 측정 결과에서 서로 다른 공간 궤도 점유 패턴 21,040개를 얻었다. 같은 패턴에서도 전자들의 스핀을 결합하는 방식에 따라 총스핀이 달라질 수 있다. 연구진은 이 표본 하나로 여섯 총스핀 값을 모두 다뤘다. 총스핀마다 그 값에 맞는 기저함수를 만들고, 고전 컴퓨터로 각 부분공간의 최저 에너지를 구했다 <span class="citation">[<a href="#ref-1">1</a>,<a href="#ref-2">2</a>]</span>.

철 원자 사이의 자기적 상호작용을 나타내는 교환결합 상수 *J*는 여섯 점을 모두 써서 구한다. 가로축에 *S*(*S* + 1)을, 세로축에 단일항에서부터 잰 에너지 차이를 놓고 절편을 자유롭게 두고 직선을 맞추면 기울기가 *J*다. 그림 1은 이때 각 에너지에 들어간 **오차**를 그렸다. 오른쪽으로 갈수록 오차가 줄어들어, 에너지 차이로 그린 직선은 기준보다 완만해졌다.

전자 22개와 궤도 16개로 정한 활성공간에서 가능한 전자 배치를 모두 포함한 기준 계산(CASCI)은 *J*가 91.6 cm⁻¹이었다. 표본으로 고른 배치를 쓴 계산에서는 85.3 cm⁻¹이었다 <span class="citation">[<a href="#ref-1">1</a>]</span>. 원호의 6.9%는 논문에 표시된 두 수로 구한 감소율이다. 공개 데이터에서 반올림 전 에너지로 같은 직선을 다시 맞추면 6.81%가 나온다 <span class="citation">[<a href="#ref-2">2</a>]</span>. 준위마다 오차가 1 mHa 이내인지 확인하는 데서 그쳤다면, 스핀에 따라 오차가 한 방향으로 줄어드는 경향을 놓쳤을 것이다.

## 참고문헌

<span id="ref-1">[1]</span> H. Brunander, E. Ricci, and W. Dobrautz, Orbital-optimized SU(2) spin-adapted quantum-selected configuration interaction for transition-metal clusters, [arXiv:2612.47342v1](https://arxiv.org/abs/2612.47342v1) (2026), 식 (5), 그림 6과 8(c), 보충자료 표 S8과 S8절.

<span id="ref-2">[2]</span> H. Brunander, E. Ricci, and W. Dobrautz, Data for “Orbital-optimized SU(2) spin-adapted quantum-selected configuration interaction for transition-metal clusters”, version 1.1.3, [Zenodo](https://zenodo.org/records/25768111) (2026), doi:10.5281/zenodo.25768111, [study_c](https://github.com/AI-4-Quantum/spin-adapted-qsci-casscf-data/tree/18199642797946b90b31da0bf69cadad605881b3/prototype/study_c).

## 작성과 검증

원호 발행일과 한영 편집글 작성일, 추가 근거 확인일은 2027년 1월 1일이다. 편집부(AEDAUT)는 논문 첫 판과 보충자료를 대조했다. 공개 자료에서 같은 22전자·16궤도 활성공간을 쓴 에너지 12개를 읽고, 두 계산에서 각각 절편을 자유롭게 두고 기울기를 구했다. 별도 AI 에이전트가 원문과 계산을 독립적으로 확인했다. 장치 실험이나 독자 평가는 하지 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성·검증 방법](https://infant83.io/AI_Tech_Review/methods/)
