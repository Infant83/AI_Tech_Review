회로의 서로 먼 곳에 있는 게이트들이 상쇄될 수 있어도, 게이트 목록에서 그 관계를 찾아내기는 어렵다. Zhang, Chen, Zhai의 LuWu는 회로를 ZX 도식으로 옮겨 이 관계를 탐색한다. 도식의 연결을 바꾸되 같은 선형 연산을 보존하는 규칙만 허용한다. 잠시 회로 모양을 벗어난 뒤 다시 게이트 열로 읽을 수 있는 형태로 돌아오면서 비국소적인 상쇄를 찾는 방식이다. 언어모델 에이전트는 이 규칙들을 조합하는 최적화 절차를 탐색했고, 완성된 최적화기는 실행 중 언어모델을 호출하지 않는 결정론적 프로그램이다. [1,2]

12월 7일 v2의 비교에서는 입력 게이트가 5,000개 이하인 동일한 74개 회로를 같은 게이트 집합으로 환산했다. 입력과 출력의 깊이를 각각 합산해 구한 감소율은 LuWu 54%, GUOQ 15%, Quartz 12%였다. GUOQ와 Quartz에는 회로당 1시간의 고전 계산 예산을 주었다. 회로마다 구한 감소율의 평균과도, 전체 131개 평가 회로의 통계와도 구별해야 하는 수치다. 여기서 깊이는 장치에 배치하기 전의 연산 층수이므로, 실제 실행시간을 평가하려면 연결도에 따른 추가 연산과 게이트 시간을 함께 계산해야 한다. [1,2]

기존 [양자 소프트웨어 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/)는 문제의 명세, 회로의 동등성, 물리 실행의 정확도를 나누어 다뤘다. LuWu는 그중 회로의 동등성 유지를 탐색에 허용하는 변환 자체에 넣은 사례다. 어떤 입력 회로를 주어야 원하는 과학 문제를 푸는지 정하는 일은 여전히 앞 단계에 남는다. 이 연결은 AI에 맡길 탐색의 자유도를 설계하는 구체적인 방법을 보여 준다. [1–3]

## 참고문헌

[1] T. Zhang, L. Chen, and H. Zhai, An efficient, universal and scalable quantum circuit optimizer, [arXiv:2612.04231v2](https://arxiv.org/abs/2612.04231v2) (2026).

[2] T. Zhang, L. Chen, and H. Zhai, LuWu: An efficient, universal and scalable quantum circuit optimizer, version 2.0.0, [commit cc40dec0135367726e17dced0648664852c8ed20](https://github.com/ZhangTao1999/LuWu_Quantum_Compiler/tree/cc40dec0135367726e17dced0648664852c8ed20) (2026).

[3] 김현중, 양자 소프트웨어의 두 경쟁 경로: 회로 합성, AI 에이전트와 생태계의 주도권, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/) (2026).

## 작성·검증

원호 날짜는 2026-12-09이며 이 웹 편집글의 작성·추가 근거 확인일은 2026-12-14이다. 편집부(AEDAUT)가 원 DQB 전체와 LuWu v2 본문·공식 저장소의 해당 결과표를 대조하고 별도 역할이 과학 근거와 한영 문장을 감수했다. 저자 결과표의 합산 비율은 산술 대조했으며 컴파일러 벤치마크나 QPU 실험을 재실행하지 않았다. 원 DQB 제작 모델은 확인되지 않았고, 이 공개 편집 작업의 모델은 별도로 기록한다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이며 이번 작업에서 별도 사람 독자 평가나 문장 단위 사람 검토를 수행했다고 주장하지 않는다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
