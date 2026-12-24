# 촉매 선택의 오차 예산

2026년 12월 24일자 Daily Quantum Exercise [문제와 해설](dist/2026-12-24-daily-quantum-exercise.pdf)과 같은 날 작성한 [한국어 안내](reports/briefing_ko.md), [English guide](reports/briefing_en.md)를 보관한다. 반응물과 전이상태를 비교하는 그림과 문제는 1쪽, 해설은 2쪽, 120초 동안 가능한 측정과 편향 상한 계산은 3쪽이다.

## 실험 한 자리를 어디에 쓸까?

두 촉매의 반응 장벽 차이를 구한 뒤 오차를 감안해도 실험 후보가 하나로 정해지는지 살핀다. 같은 전자 모형을 더 정밀하게 푸는 일과 그 모형이 반응을 충분히 설명하는지 검증하는 일을 구분한다. 실험에서는 반응 초기의 전환빈도를 측정해 예상한 순위와 대조할 수 있다.

편집부(AEDAUT)의 [독립 검산 코드](artifacts/science/verify_exercise.py), [계산 결과](artifacts/science/calculations.json), [과학 감수 기록](artifacts/science/scientific-reference-audit.json)에 조건과 근거를 남겼다. 네 에너지는 독립적으로 측정한다고 가정한다. 양자 회로의 측정 횟수는 장벽 차이의 추정값을 고정한 계획치다. 에너지와 시간은 가상의 수치이며 실제 전자구조 계산이나 양자 장치·반응기 실험을 수행하지 않았다.

## 공개판과 검증

원호의 날짜, 그림, 식과 쪽 번호를 보존하고 해설 하단의 이전 발행 이력을 지웠다. 2쪽의 사전논문과 공식 문서 링크를 유지하고 3쪽에 출판 논문의 서지와 부록을 덧붙였다. 변경 내용과 렌더링 대조 범위는 [PDF 검수 기록](artifacts/public-pdf-qa.json)에 있다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)은 한영 집필·과학 감수·공개 PDF 제작·발행 검수의 클라이언트 설정을 다룬다. 원호 생성 모델과 서버 가중치는 확인 범위에 들어 있지 않다. 별도 사람 감수 기록은 없다.

[게시 검증 기록](artifacts/publication-qa.json)에 편집부와 운영팀(ADOPT)의 확인 결과를 남긴다. 같은 날짜의 Daily Quantum Brief와 Classiq QAE 렉처 40을 포함한 기존 자료의 등록과 주소를 보존한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-24/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-24/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/51599023067)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-24`이며 공개 시각은 `2026-12-24T14:07:34Z`이다. 배포 소스는 `11ab713a0e7703859dfd235036b89f4cf7e622bf`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 22건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
