# Daily Research Brief · 2026-12-14

초전도 큐비트의 초기 이완과 주파수 회복을 구분해 다룬다. 12월 11–14일 온라인 공개분과 10일 누락분에서 뽑은 네 연구의 방법과 독해 범위는 reports_data.json에 있다. 두 기획은 편집부(AEDAUT)의 제안이다.

## 도표의 출처와 작성

모든 도표는 편집부가 직접 그렸다. 논문 그림, 패널, 원곡선, 로고 및 원자료 파일을 전재하지 않았다. 원문 링크와 서지는 refs.json을 따른다.

* 2쪽은 Pinckney 등 [1] 출판판 표 I 및 그림 1(a)를 근거로 설계 갭 두 값과 측정 평균 주파수를 GHz로 비교한다. 결과의 비율 두 개는 본문에만 적었다.
* 3쪽은 Kubischta와 Teixeira [4] 공개판 v1 식 (8)–(10)에 물리 큐비트 수 5, 7, 9를 넣어 계산한 파울리 문자열 수다.
* 4쪽은 Kharazi 등 [5] 출판판 그림 8 및 식 (61)과 함께 보고된 최대 차이 세 값만 표시했다.
* 5쪽은 Ko 등 [6] 출판판 [그림 3 원자료](https://static-content.springer.com/esm/art%3A10.1038%2Fs43588-026-01074-x/MediaObjects/43588_2026_1074_MOESM4_ESM.xlsx) 중 3(b)의 세 모형에 대해 열별 1,001개 밀도값의 산술평균과 표본 표준편차를 다시 계산했다. 시계열의 변동 폭을 표시했다. 공개 원자료 SHA-256은 `93803647c3ff71c1db2217e81e6fcbe10f542345ea36c8f77670b9c5103e205e`이다.

## PDF 재작성

Python 3과 ReportLab을 사용한다. 글꼴 파일은 포함하지 않는다. 본문과 굵은 글자는 나눔고딕, 일부 기호는 Arial Unicode MS를 사용했다.

```
python3 scripts/build_brief.py --font "$REGULAR_FONT" --bold "$BOLD_FONT" --symbols "$SYMBOL_FONT" --output 2026-12-14-drb.pdf
```
