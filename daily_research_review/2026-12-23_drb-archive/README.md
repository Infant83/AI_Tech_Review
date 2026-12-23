# Daily Research Brief · 2026-12-23

중성원자 배열의 빈자리 판별과 위상 보존을 다룬 한영 편집글 및 한국어 보고서다. 5쪽에서는 93큐비트 LR-QAOA 실험의 출판 수치와 공개 자료를 나누어 검산한다. 두 자료가 같은 장치 실행에 해당하는지는 확인되지 않았다.

## 편집과 검증

편집부(AEDAUT)가 원저, 출판 보충자료, 저자 공개본 및 벤치마크의 공개 집계 자료를 대조했다. 한영 문안과 서지, 그림 및 PDF 출력은 집필과 별도로 AI가 교차 검토했다. 실험을 재현하거나 별도 인적 감수를 거치지 않았다. 사용한 모델의 공개 기록은 reports/ai_model_provenance.json에 있다. 운영팀(ADOPT)의 기존 발행 절차를 사용한다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 도표는 모두 보고된 수치와 관계를 바탕으로 직접 작성했다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
