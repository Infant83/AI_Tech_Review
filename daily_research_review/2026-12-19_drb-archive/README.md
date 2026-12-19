# Daily Research Brief · 2026-12-19

레늄 트랜스몬의 전극과 접합 주변에서 에너지를 잃는 이유를 설명한다. 전자구조와 두 격자 모형을 함께 검토했다. 한영 웹 편집글과 목록 요약은 같은 근거를 공유한다. 7쪽 한국어 PDF에는 논문 비교와 후속 기획이 포함되어 있다.

## 판본과 그림

- 2–3쪽은 Wang 등 [1]의 2026년 12월 18일 PRX Quantum 출판판 표 I–III·VI를 이용한 편집부 도표와 산술 대조다. 논문은 CC BY 4.0으로 공개됐다. 시간 표준편차와 소자 간 표준편차를 구분했다.
- 4쪽은 Martinez B 등 [4]의 선공개본과 보충그림 22가 보고한 값의 비교표 및 편집부 개념도다. 출판사 그림을 복제하거나 변형하지 않았다.
- 5쪽은 Parez 등 [5]의 식으로 계산한 비율과, Zhang 등 [6]의 별도 공개 데이터 [8]에서 구한 극대점의 간격이다. Zhang, Li, Kou의 Zenodo v2 자료는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)에 따라 출처를 표시하고 두 수치 열씩을 요약했다. 모사의 원그래프를 복원하지 않았다.
- 서지와 원문 링크는 `refs.json`, 도표별 수치·출처와 가공 내역은 `artifacts/source-figure-audit.json`에 있다. 과학적·기술적 대조와 독립 편집 검토를 거쳤다. 실험 재현이나 별도 인적 감수는 진행하지 않았다.

## 재생성

ReportLab과 나눔고딕 보통·굵은 글꼴 및 기호용 Arial Unicode를 사용한다. 아래 명령의 인자는 각 시스템에서 준비한 글꼴 파일을 가리킨다.

```sh
python3 scripts/build_brief.py --font "$REGULAR" --bold "$BOLD" --symbols "$SYMBOLS" --output 2026-12-19-drb.pdf
```
