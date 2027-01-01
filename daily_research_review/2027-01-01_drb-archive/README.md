# Daily Research Brief · 2027-01-01

원자 배열에서 홀과 마그논의 결합을 읽는 방법과 표면 부호에서 논리 상태의 정보를 알아내는 조건을 소개한다. 2026년 12월에 공개된 두 논문을 2027년 1월 1일에 조사했다.

## 편집과 검증

편집부(AEDAUT)가 출판사 초록, 공개 저자판, 본문·부록 및 과거 연구를 대조했다. 판본과 접근 범위는 PDF 7쪽에 적었다. 별도의 AI가 본문·서지와 과학적 설명을 교차 감수했다. 인적 감수와 저자 코드의 독립 실행은 하지 않았다. 작성에 사용한 모델 정보는 reports/ai_model_provenance.json에 있다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 원그림과 제삼자 코드를 복제하지 않았다. 그림 1, 3, 4는 측정과 파동함수의 부호, 측정 방향을 설명하는 편집부 개념도다. 그림 2와 감쇠 길이 표는 논문 [1]의 그림 2 공개 수치로 재구성했다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
