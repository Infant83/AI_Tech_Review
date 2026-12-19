# 마스크에 남은 충돌이 적으면 수정도 빨라질까?

2026년 12월 16일자 Daily Quantum Exercise의 [문제와 해설](dist/2026-12-16-daily-quantum-exercise.pdf)과 12월 19일 편집한 [한국어 안내](reports/briefing_ko.md) 및 [영어 안내](reports/briefing_en.md)다. 1쪽에 문제, 2~3쪽에 해설, 4쪽에 판독 시간과 현장 검증에 관한 보충 설명을 실었다.

## 과학 감수와 활용

패턴 네 개를 두 마스크에 배정할 때 같은 마스크에 남은 충돌 건수와 간격을 고치는 시간이 어떻게 다른 선택으로 이어지는지 살핀다. 두 간격이 같은 패턴을 공유한다면 실제로는 한 번의 이동이 두 비용에 모두 영향을 줄 수 있다. 간격을 수정한 뒤 설계 규칙을 다시 검사해야 한다.

편집부(AEDAUT)는 [검산 코드](artifacts/science/verify_exercise.py)로 가상의 배정 16가지와 배치 성공률을 확인했다. [과학 감수 기록](artifacts/science/scientific-reference-audit.json)은 이중 패터닝 연구와 D-Wave의 시간 정의를 대조한 범위를 밝힌다. 계산은 고전 방식으로 재현했다. 노광 장비나 양자 프로세서로 실험하지 않았다.

웹 안내에서는 양자 알고리즘 리뷰의 그림 3에 나온 고리와 이번 삼각형의 차이를 설명한다. 접힌 해설에서는 11월 28일 무선 채널 배정 문제와 연결해 같은 모양의 그래프에서 가중치가 바뀔 때의 효과를 짚었다.

## PDF와 공개 범위

원호의 그림 두 개와 출처 링크를 보존하고 3쪽의 최근 발행 이력을 제거했다. 숫자와 수식의 위·아래 첨자가 복사될 때 생기던 문자 오류를 고쳤다. [PDF 검수 기록](artifacts/public-pdf-qa.json)에 공개 범위와 문서 구조, 전체 렌더링 확인 결과를 담았다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)은 웹 집필·과학 감수·공개 PDF 제작·발행 검수 시점의 클라이언트 설정을 나타낸다. 원 문제의 생성 모델이나 서버 가중치는 확인 범위에 포함하지 않았다. 별도 사람 감수 기록은 없다.

## 게시 검증

[검증 기록](artifacts/publication-qa.json)에 운영팀(ADOPT)의 기술 검사와 편집부(AEDAUT)의 공개 검수를 기록한다. 12월 16일 DQB·DRB와 강의 자료의 기존 등록과 주소를 유지한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-16/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-16/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-16-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/50495519931)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-16`이며 공개 시각은 `2026-12-19T14:09:37Z`이다. 배포 소스는 `856f4759e43b59c69dd456bc7be594b030eef121`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 18건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
