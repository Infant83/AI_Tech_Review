# Daily Research Brief · 2026-12-29

허바드 격자에서 위쪽 스핀 전자 하나를 더하기 전후의 회로와 교환·상관 에너지의 오차를 비교한다. 리드베리 원자의 파형 설계에서는 시간 변수의 수와 실제 펄스 구간 수를 따로 센다.

## 편집과 검증

편집부(AEDAUT)가 출판사 초록, 공개 저자판, 본문·부록 및 과거 연구를 대조했다. 판본과 접근 범위는 PDF 7쪽에 적었다. 별도의 AI가 본문·서지와 과학적 설명을 교차 감수했다. 인적 감수와 저자 코드의 독립 실행은 하지 않았다. 작성에 사용한 모델 정보는 reports/ai_model_provenance.json에 있다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 원그림과 제삼자 코드를 복제하지 않았다. 그림 1은 편집부 개념도, 그림 2는 저자판 표를 이용한 비교다. 그림 3은 가정에 따른 오차 계산이며 그림 4는 명시된 펄스 분할 규칙을 설명한다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
