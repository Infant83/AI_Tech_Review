# Daily Research Brief · 2026-12-27

보조 큐비트가 어떤 상태에 있는지 모를 때도 양자 상태를 정확히 전송할 수 있는 조건을 살핀다. 열 자리 사슬에서 세 자리씩 가역적으로 압축하는 예와, 오차를 허용한 별도 열상태 연구를 구별한다.

## 편집과 검증

편집부(AEDAUT)는 출판사 색인과 초록, 저자들이 공개한 논문, 부록 및 관련 연구를 대조했다. 한영 문안과 서지, 그림과 PDF는 집필과 별도로 AI가 교차 검토했다. 실험 재현과 별도 인적 감수는 하지 않았다. 모델 기록은 reports/ai_model_provenance.json에 있다. 운영팀(ADOPT)의 기존 발행 절차를 따른다.

## 자료 구성

reports/briefing_ko.md와 reports/briefing_en.md는 각각의 웹 편집글이다. metadata.json에 목록 제목과 요약, refs.json에 공통 서지, reports_data.json에 보고서 자료를 둔다. artifacts/source-figure-audit.json에는 원자료 위치와 편집 범위를 기록했다. 2·3·5쪽의 표와 모식도는 편집부가 직접 작성했다.

## 4쪽 원그림

[Twesh Upadhyaya, Yifan Hong, T. C. Mooney, and Alexey V. Gorshkov, Robustness-Run-Time Trade-Off for Quantum State Transfer, Phys. Rev. Lett. 137, 260802 (2026), Fig. 4](https://doi.org/10.1103/15lg-dl56). Published by the American Physical Society under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [원본 PNG](https://journals.aps.org/prl/article/10.1103/15lg-dl56/deliverable/3be0361a-56ed-482e-b3c2-615ab722b4b3)를 artifacts/15lg-dl56-fig4.png에 그대로 보관했다. PDF에서는 비율을 유지해 크기만 조정하고 별도 한국어 설명을 덧붙였다.

## 한국어 PDF 재생성

Python 3과 ReportLab 환경에서 scripts/build_brief.py에 --font, --bold, --symbols, --output을 지정한다. 이 판은 나눔고딕 Regular·Bold와 Arial Unicode 글꼴을 사용했다. 같은 판본의 서체와 도구가 필요하며 글꼴 파일은 배포하지 않는다. 결과는 A4 7쪽이다.
