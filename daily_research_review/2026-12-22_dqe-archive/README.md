# 게이트 인건비를 더해도 가장 싼 배차일까?

2026년 12월 22일자 Daily Quantum Exercise [문제와 해설](dist/2026-12-22-daily-quantum-exercise.pdf)과 같은 날 작성한 [한국어 안내](reports/briefing_ko.md), [English guide](reports/briefing_en.md)를 보관한다. 문제와 게이트 사용 그림은 1쪽, 해설은 2쪽, 판독 성공률과 고정 시간을 비교하는 부록은 3쪽이다.

## 차량 한 대의 운행비와 두 대가 함께 만드는 비용

차량 세 대에 서로 다른 노선을 맡긴다. 두 차량이 게이트를 함께 쓸 때만 인력이 더 필요하다. 운행비 표의 한 칸에 비용을 더하는 방법이 언제 한계에 부딪히는지 살펴보고, 양자 어닐러를 쓰려면 검증까지 포함한 시간을 어떻게 재야 하는지 따진다. 웹 해설은 여섯 배차를 두 묶음으로 나눠 검산하고, 현장 시험에서 배차 한 건을 성공으로 세는 기준을 제안한다.

편집부(AEDAUT)의 [독립 검산 코드](artifacts/science/verify_exercise.py), [계산 결과](artifacts/science/calculations.json), [과학 감수 기록](artifacts/science/scientific-reference-audit.json)에 가정과 근거를 구분했다. 비용과 시간, 성공 확률은 교육용 가정이다. 이 문제에서는 고전 계산으로 검산했고 실제 배차나 양자 장치 시험을 하지 않았다.

## 공개판과 검증

원호의 날짜와 표, 그림, 쪽 번호, 공식 문서 링크를 유지했다. 2쪽 하단에서 최근 발행 이력을 삭제하고 수식을 복사할 때 노선 번호가 잘못 추출되는 문제를 고쳤다. 부록에는 두 출처의 전체 주소를 다시 실었다. 자세한 변경과 대조 결과는 [PDF 검수 기록](artifacts/public-pdf-qa.json)에 있다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)은 웹 집필·과학 감수·공개 PDF 제작·발행 검수의 클라이언트 설정을 다룬다. 원호 생성 모델과 서버 가중치는 확인 범위에 들어 있지 않다. 별도 사람 감수 기록은 없다.

[게시 검증 기록](artifacts/publication-qa.json)에 편집부와 운영팀(ADOPT)의 검사 결과를 남긴다. 같은 날의 Classiq 강의 38을 비롯한 기존 자료의 등록과 주소를 보존한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-22/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-22/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/51074240126)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-22`이며 공개 시각은 `2026-12-22T14:07:09Z`이다. 배포 소스는 `0ca007405697dca6ee9a8d6af191729c5856eaff`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 21건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
