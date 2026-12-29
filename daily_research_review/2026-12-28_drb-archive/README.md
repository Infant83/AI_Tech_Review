# Daily Research Brief · 2026-12-28

한 방출체를 거듭 지나는 두 광자의 상대 위상과 펄스 모양을 살핀다. 제어 Z의 계산상 충실도, 별도 회로에서 벨 상태를 알아낼 확률, 광자 손실을 가정한 편집부의 산술 예를 구분했다.

## 편집과 검증

편집부(AEDAUT)가 출판사 초록, 공개 저자판, 보충자료 및 과거 연구를 대조했다. 판본과 접근 범위는 PDF 7쪽에 적었다. 별도의 AI가 본문·서지와 과학적 설명을 교차 감수했다. 인적 감수와 저자 코드의 독립 실행은 하지 않았다. 작성에 사용한 모델 정보는 reports/ai_model_provenance.json에 있다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 원그림과 제삼자 코드를 복제하지 않았다. 그림 1·2는 편집부 개념도이며 3–5는 원논문의 본문과 표가 밝힌 수치로 구성했다. 4쪽의 광자 생존율은 가정에 따른 계산이다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
