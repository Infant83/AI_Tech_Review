# Daily Research Brief · 2026-12-25

스핀의 변화를 거절할 때 측정으로 바뀐 상태를 어떻게 처리하는지, 약측정에 따른 반복 비용은 무엇인지 살핀다. 한국어 보고서에는 주기계 전자구조 계산에서 두 점유수 최적화 방법의 종료 조건을 비교했다.

## 편집과 검증

편집부(AEDAUT)는 출판 본문과 초록, 저자들이 공개한 논문, 부록 및 관련 연구를 대조했다. 한영 문안과 서지, 그림과 PDF는 집필과 별도로 AI가 교차 검토했다. 실험 재현과 별도 인적 감수는 하지 않았다. 모델 기록은 reports/ai_model_provenance.json에 있다. 운영팀(ADOPT)의 기존 발행 절차를 따른다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 도표는 모두 보고된 수치와 관계를 바탕으로 직접 작성했다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
