# 재보험 한도를 높이면 얼마나 더 돌려받을까?

2026년 12월 18일자 Daily Quantum Exercise의 [문제와 해설](dist/2026-12-18-daily-quantum-exercise.pdf)과 12월 20일에 편집한 [한국어 안내](reports/briefing_ko.md) 및 [영어 안내](reports/briefing_en.md)다. 1쪽은 문제, 2~3쪽은 해설이다. 4쪽에는 대형 손실이 날 확률을 바꿔 가며 추정 구간을 비교하는 표를 덧붙였다.

## 과학 감수와 활용

보험료를 더 낼 만큼 보상이 늘어나는지는 같은 손실에 두 계약을 적용해 비교할 수 있다. 확률 분포를 다시 정하면 추가 회수액의 기댓값이 달라진다. 반면 주어진 분포에서 양자 진폭 추정을 되풀이할 때 얻는 구간은 그 기댓값을 얼마나 정밀하게 추정할 수 있는지 보여 준다. 부록에서는 이 두 효과가 계약 선택에 미치는 영향을 구분했다.

편집부(AEDAUT)는 [검산 코드](artifacts/science/verify_exercise.py)로 합성 시나리오별 회수액과 기대 순비용, 오차와 계산 시간을 대조했다. [과학 감수 기록](artifacts/science/scientific-reference-audit.json)에 재보험 교육 자료와 양자 위험 분석 연구를 확인한 범위를 남겼다. 수치 검산은 고전 계산이다. 실제 보험 계약을 평가하거나 양자 장치에서 문제를 실행하지 않았다.

한영 안내에서는 양자 알고리즘 리뷰 그림 3의 성공 확률과 Classiq 금융 강의 36의 식 (18), (19)를 연결한다. 재보험 문제에 맞춰 확률, 지급액의 상한, 할인계수를 정하는 방법을 설명한다.

## PDF와 공개 범위

원호의 보상 곡선과 표, 근거 링크를 보존하고 3쪽의 발행 이력을 제거했다. 2쪽 수식의 숫자 0과 4를 복사할 때 생기는 문자 오류를 고쳤다. [PDF 검수 기록](artifacts/public-pdf-qa.json)에 공개 범위와 문서 구조, 전체 렌더링 확인 결과를 담았다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)은 이번 웹 집필·과학 감수·공개 PDF 제작·발행 검수의 클라이언트 설정을 보여 준다. 원 문제의 생성 모델이나 서버 가중치는 확인 범위에 포함하지 않았다. 별도 사람 감수 기록은 없다.

## 게시 검증

[검증 기록](artifacts/publication-qa.json)에 운영팀(ADOPT)의 기술 검사와 편집부(AEDAUT)의 공개 검수를 기록한다. 같은 날짜 DQB·DRB 및 한영 강의 자료의 기존 등록과 주소를 유지한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-18/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-18/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-18-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/50633490710)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-18`이며 공개 시각은 `2026-12-20T14:02:32Z`이다. 배포 소스는 `aec78914465e255b0ae7572ef7cbec6ca32ea598`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 19건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
