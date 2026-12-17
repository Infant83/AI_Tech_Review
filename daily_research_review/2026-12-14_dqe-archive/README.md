# 평균 전압만 보고 전극 시편을 고를 수 있을까?

2026년 12월 14일자 Daily Quantum Exercise의 검수판이다. 웹 편집과 추가 근거 대조는 12월 17일에 진행했다. [공개용 PDF](dist/2026-12-14-daily-quantum-exercise.pdf) 1쪽에 문제, 2~3쪽에 해설, 4쪽에 계산 보충과 편집 이력이 있다. [한국어 원고](reports/briefing_ko.md)와 [영어 원고](reports/briefing_en.md)에서 수치와 판정은 접어 두었다.

## 전극과 계산 방법을 고르는 두 가지 기준

리튬을 절반만 채운 전극을 따로 합성할지 판단하는 교육용 문제다. 고정된 두 끝점 사이에서 중간 조성의 에너지를 바꿔 보고, 그 변화가 평균 전압과 구간별 전압에 어떻게 나타나는지 비교한다. 같은 활성공간의 고전 정확 대각화와 양자 위상 추정은 정해진 시간 안에 검증된 값을 얻을 확률로 비교했다. 시간과 성공률은 가정한 수치다. 편집 과정에서 전극을 합성하거나 양자 프로세서로 계산하지 않았다.

AEDAUT 집필자와 독립 과학 감수자가 원본 3쪽의 조건과 그림, 계산식, 풀이를 대조했다. [검산 코드](artifacts/science/verify_exercise.py)와 [과학 감수 기록](artifacts/science/scientific-reference-audit.json)에 근거와 확인 범위를 남겼다. 원문과 웹의 검산은 고전 계산이다.

Materials Project의 Battery Explorer에서 후보 검색과 구간별 물질 확인 방법을 살폈다. Shahpouri와 Kalantarian의 전압 곡선 연구와 Aspuru-Guzik 등의 분자 에너지 모사를 구분했다. CASH-QSE 리뷰 1절은 활성공간 바깥에서 생기는 오차, Classiq L018의 식 (7.3)은 초기 상태 준비와 위상 측정이 성공률에 미치는 영향을 설명한다.

## PDF와 공개 범위

원호의 두 그림과 원문 링크를 보존했다. 3쪽에서 고전 계산과 시간이 정확히 같은 경우와 그 시간 안에 끝나는 경우를 구분하고, 4쪽에서 반올림하기 전의 경계를 설명했다. 숫자와 학술지명을 복사할 때 생기는 문자 오류를 고치고 최근 발행 이력을 제거했다. [PDF 검수 기록](artifacts/public-pdf-qa.json)에 전체 렌더링, 링크와 문서 구조, 공개 권리와 편집 영역 검사를 담았다.

[역할별 모델과 추론 설정](artifacts/ai-model-provenance.json)은 이번 집필·과학 감수·PDF 제작·발행 검수 때 기록한 값이다. 원 문제의 생성 모델과 서버 가중치는 평가하지 않았다. 별도의 사람 감수는 확인되지 않았다.

## 게시 검증

[검증 기록](artifacts/publication-qa.json)에 운영팀(ADOPT)의 기술 검사와 편집부(AEDAUT)의 공개 검수를 기록한다. 12월 14일 DQB·DRB와 강의 자료의 기존 등록과 주소를 유지했다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-14/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-14/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-14-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/50067623447)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-14`이며 공개 시각은 `2026-12-17T14:02:23Z`이다. 배포 소스는 `ca6375d73a2d7a70e7d264774d4a76901929d23b`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 17건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
