정점 여섯 개를 두 무리로 나누어, 두 무리 사이를 잇는 간선의 가중치 합을 크게 만드는 MaxCut 문제를 생각해 보자. Sharma 등은 같은 그래프와 같은 양자 회로를 두고 각도를 조정하는 세 방법을 비교했다. 강화학습은 잡음이 섞인 측정값을 칼만 필터로 평활한 뒤 다음 조정 방향을 골랐다. 이때 제어기를 미리 학습시키는 과정과, 학습을 마친 제어기로 답을 찾는 과정의 비용이 크게 달랐다.<span class="citation">[<a href="#ref-1">1</a>]</span>

깊이 1인 회로의 고전 모사에서 강화학습은 낮을수록 좋은 정규화 비용의 목표값 0.306까지 평균 29.5회, 유한차분 QAOA는 41.0회가 걸렸다. 이 평균에는 60회 안에 목표에 도달하지 못한 시행을 60회로 처리한 값이 포함된다. 그런 시행의 비율은 각각 25%와 58%였다. 비교는 정점 6개, 탈분극 확률 0.01, 판독 오류 확률 0.02, 측정당 1,024샷으로 짝지은 12회 시행이다. <span class="citation">[<a href="#ref-1">1</a>]</span>

평가 전에 제어기는 같은 문제에서 에피소드 120개를 학습했다. 저자들은 회당 60단계의 학습과 60단계 평가를 합쳐 회로 호출 7,260회를 집계했다. QAOA의 전체 60단계 평가는 300회였다. 이 수치는 목표에 도달할 때까지의 호출 수와 구별된다. 별도의 깊이 실험에서도 같은 학습 예산으로 깊이를 2–4까지 늘리자 QAOA가 더 낮은 비용을 얻었다. 학습한 제어기를 여러 문제에 재사용할 수 있다면 사전 비용을 나누어 부담할 여지가 있다. 이번 연구가 시험한 것은 같은 문제에서의 학습과 평가이며, 다른 그래프로의 전이는 아직 검증하지 않았다.<span class="citation">[<a href="#ref-1">1</a>]</span>

11월 30일 브리핑에서는 광자 장치가 제공한 초기해에 같은 고전 탐색을 적용해 그 기여를 살폈다. 이번에는 제어기가 평가에 들어오기까지 치른 학습 비용이 추가된다. 실제 최적화에 쓸 방법을 고를 때에는 학습 자료를 얻고 회로를 호출하는 시간까지 합산한 뒤, 같은 시간 제한에서 고전 솔버가 얻는 해와 비교해야 한다. 평가 중 반복 횟수의 감소는 그 전체 비교에 필요한 한 가지 성과다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1140/epjqt/s40507-026-00577-w">S. Sharma, A. K. Lamba, G. M. Upadhyay, and S. Akashe, Convergence-guided quantum combinatorial optimization via deep Q-network reinforcement learning and adaptive Kalman filtering under simulated NISQ noise, EPJ Quantum Technol. 13, 127 (2026).</a></li>
<li id="ref-2"><a href="https://infant83.io/AI_Tech_Review/briefings/2026-11-30/">H.-J. Kim, 35자산 최적화의 초기해와 후속 탐색, Agentic Tech Review Letters (30 November 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root가 원 DQB 3쪽 전체와 앞선 한영 편집글을 확인하고 집필했다. 비작성 원전 담당자는 Sharma 최종 게재본의 방법·평가·학습 자원·한계 관련 구간을 대조했다. 다른 두 담당자의 에너지 차이·다중 상태 원문 감수는 공개 PDF와 동반 기록에 구분한다. 한영 도입·본문·제목·별도 요약은 독립 감수 기록의 실제 범위를 따른다. 원호·웹 작성·추가 근거 기준일은 2026년 12월 1일이다. 연구의 강화학습·회로 모사·QPU 실행을 새로 재현하거나 별도 사람 검토·독자 평가를 실시하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 기록은 현재 공개 편집 작업에 해당하며 외부 원 DQB의 작성 모델을 뜻하지 않는다.
