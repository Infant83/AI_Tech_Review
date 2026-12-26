# 펌프 진동 경보에 양자 푸리에 변환을 쓴다면

2026년 12월 26일자 Daily Quantum Exercise [문제와 해설](dist/2026-12-26-daily-quantum-exercise.pdf)과 같은 날 작성한 [한국어 안내](reports/briefing_ko.md), [English guide](reports/briefing_en.md)를 보관한다. 센서의 가속도 기록과 문제는 1쪽, 해설은 2쪽이다.

## 센서에서 어떤 값을 남겨야 할까?

250 Hz 성분의 평균제곱 가속도에 따라 베어링을 점검하는 가상 공장이다. 두 펌프의 진동을 표본 네 개씩으로 표현해 주파수 성분을 구하고, 같은 기록을 두 큐비트의 진폭에 담아 측정하는 경우와 비교한다. 경보 시한은 첫 표본을 받은 뒤 15 ms다.

편집부(AEDAUT)의 [검산 코드](artifacts/science/verify_exercise.py)와 [계산 기록](artifacts/science/calculations.json), [과학 감수 기록](artifacts/science/scientific-reference-audit.json)에 가정과 근거를 남겼다. 웹 해설에는 확률 상한과 두 입력에서 계산한 이항확률을 비교하는 예를 추가했다. 진동은 합성 자료이며 처리 시간은 교육용 가정이다. 실제 펌프나 양자 장치에서 얻은 결과는 포함하지 않는다.

## 공개판과 검증

원호의 그림과 식, 두 쪽의 구성과 출처 링크를 보존하고 2쪽 하단에서 이전 호 목록을 지웠다. 수식의 일부 숫자를 복사할 때 나타나던 문자 문제와 수정 범위는 [PDF 검수 기록](artifacts/public-pdf-qa.json)에 남겼다.

[역할별 모델 기록](artifacts/ai-model-provenance.json)에는 한영 집필·과학 감수·공개 PDF 제작·발행 검수의 클라이언트 설정을 담았다. 원호 생성 모델과 서버 가중치는 확인 범위 밖이다. 별도 사람 감수 기록은 없다.

[게시 검증 기록](artifacts/publication-qa.json)에 편집부와 운영팀(ADOPT)의 확인 결과를 남긴다. 같은 날 발행한 Classiq QAE 렉처 42와 기존 브리핑의 등록 및 주소를 보존한다.

[한국어 안내](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-26/) · [English](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-26/en/) · [문제와 해설 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf)

[배포 기록](https://github.com/Infant83/AI_Tech_Review/actions/runs/51956882656)에서 빌드, 배포, 복구 사본, 독자용 목록 동기화가 모두 성공했다. 원호 날짜는 `2026-12-26`이며 공개 시각은 `2026-12-26T14:09:37Z`이다. 배포 소스는 `0b7cd32fd7663934317ebfc08493363621d07d41`이다. 실제 한영 주소의 본문과 PDF를 내려받아 검수한 사본과 SHA-256을 대조했다. 첫 호와 별도 기획호를 포함해 DQE 23건의 PDF가 모두 등록 해시와 일치했다. 독자별 알림 수신 여부는 확인 범위에 포함하지 않았다.
