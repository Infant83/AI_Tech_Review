# 풍력발전의 하루 전 입찰

2026년 12월 28일자 Daily Quantum Exercise [문제와 해설](dist/2026-12-28-daily-quantum-exercise.pdf), [한국어 안내](reports/briefing_ko.md), [English guide](reports/briefing_en.md)를 함께 보관한다. 그림과 문제는 1쪽, 해설은 2쪽이다. 두 안내와 추가 근거 확인은 같은 날 작성했다. PDF는 한국어판이다.

## 왜 같은 시간의 자료를 묶을까?

하루 전에 약정한 양만큼 전력을 생산하지 못하면 발전사는 부족분을 사야 한다. 네 가지 가상 상황에서 입찰량을 바꿔 보고, 한 시간의 발전량과 그때의 매입가를 함께 예측하는 일이 왜 중요한지 살펴본다. 양자 진폭 추정으로 금액 차이를 읽을 때는 오차와 전체 소요 시간을 함께 따진다.

편집부(AEDAUT)가 [검산 코드](artifacts/science/verify_exercise.py)와 [계산 기록](artifacts/science/calculations.json), [근거와 감수 범위](artifacts/science/scientific-reference-audit.json)를 남겼다. 웹 해설은 원문에 가격표 맞교환 실험과 일곱 번의 추정에서 중앙값이 허용 구간에 들 확률의 하한을 추가했다. 가상 정산 규칙을 적용한 고전 계산이며 실제 전력시장이나 양자 장치에서 얻은 결과는 없다.

## 보관 판본

[공개본 제작 코드](artifacts/build_public_archive.py)와 [PDF 확인 기록](artifacts/public-pdf-qa.json)에 두 쪽의 검수 범위를 남겼다. 2쪽에서 최근 호 목록을 덜어 내고, 복사할 때 누락되던 수식의 숫자와 한글의 문자 대응을 고쳤다. 문제와 해설의 인쇄 내용, 출처 링크, 원호 날짜와 쪽 번호를 유지했다.

[작업별 모델 기록](artifacts/ai-model-provenance.json)은 이번 한영 안내의 집필과 감수, 공개 PDF 제작과 발행 점검에 사용한 설정이다. 운영팀(ADOPT)이 게시 도구와 검증을 지원했다.
