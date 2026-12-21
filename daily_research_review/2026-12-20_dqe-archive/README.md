# 관측 시점에 따라 어떤 OLED 박막을 고를까?

2026년 12월 20일자 Daily Quantum Exercise [문제와 해설](dist/2026-12-20-daily-quantum-exercise.pdf)과 12월 21일에 편집한 [한국어 안내](reports/briefing_ko.md), [English guide](reports/briefing_en.md)를 함께 보관한다. 원호 1쪽에 문제와 그림이 있고 2~3쪽에 해설이 있다. 공개판 4쪽은 두 추정치가 각각 허용오차 안에 들어도 후보의 순위가 바뀌는 예를 다룬다.

## 선별 실험과 계산

두 분자의 결합 세기는 받개에서 여기자를 찾을 확률이 얼마나 빠르게 변하는지 결정한다. 어느 순간을 얼마나 자주 관측하는지 정해야 박막 두 장의 점수를 비교할 수 있다. 관측 시점의 가중치를 모르는 경우와 가중치를 고정한 뒤 유한한 횟수만큼 측정하는 경우를 구분했다. 웹 해설에서는 회프딩 부등식으로 두 표본평균의 순서가 바뀌거나 동점이 될 확률의 상한도 구한다.

편집부(AEDAUT)는 [독립 검산 코드](artifacts/science/verify_exercise.py)와 [계산 결과](artifacts/science/calculations.json), [과학 감수 기록](artifacts/science/scientific-reference-audit.json)을 남겼다. Classiq 강의 19 PDF 4쪽의 회전 공식, OLED 리뷰에서 다룬 검출 방식과 광학 탈위상을 연결했다. 원논문의 장치 시험과 여기서 수행한 고전 계산의 범위를 구분한다. 물성값과 시간은 교육용 가정이며 실제 박막의 외부양자효율이나 양자 장치의 성능을 측정하지 않았다.

## 공개판과 검증

원호의 그림과 표, 쪽 번호와 근거 링크를 보존했다. 수식의 숫자와 아래첨자 등을 복사할 때 생기는 문자 오류를 고치고 3쪽에서 최근 발행 이력을 삭제했다. 부록에서는 두 후보에 같은 해밀토니안 형식을 쓰되 서로 다른 결합 세기를 대입하고, 고정 시간은 두 후보를 합쳐 한 번만 더한다고 명시했다. [PDF 검수 기록](artifacts/public-pdf-qa.json)에 변경과 시각 대조 범위를 정리했다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)은 웹 집필·과학 감수·공개 PDF 제작·발행 검수의 클라이언트 설정을 다룬다. 원호 생성 모델과 서버 가중치는 확인 범위에 들어 있지 않다. 별도 사람 감수 기록은 없다.

[게시 검증 기록](artifacts/publication-qa.json)에 편집부와 운영팀(ADOPT)의 검사 결과를 남긴다. 같은 날짜의 연구 브리핑과 Classiq 강의 36을 포함해 기존 등록과 주소를 보존한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-20/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-20/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/50814344057)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-20`이며 공개 시각은 `2026-12-21T13:57:11Z`이다. 배포 소스는 `0d0e26d2574b53e5ed6f8b656dae3ceb2153c8d2`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 20건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
