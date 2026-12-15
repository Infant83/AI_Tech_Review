# Daily Research Brief · 2026-12-15

초전도 큐비트 46개의 동시 구동을 다룬다. 12월 14일과 15일 온라인 공개분에서 고른 세 논문과 10월 실리콘 스핀 실험을 비교했다. 게르마늄의 스핀 이동 실험은 [기존 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_spin-shuttling-shared-control/)에서 확인한 내용을 인용했다. 두 후속 기획은 편집부(AEDAUT)의 제안이다.

## 도표와 출처

편집부가 보고된 수치와 관계로 새로 구성했다. 논문 그림, 곡선, 사진, 원자료 파일 및 제삼자 도판은 포함하지 않았다. 저자와 원제, DOI는 [참고문헌](refs.json)에 있다.

- 2쪽은 Wesdorp 등 [1] 출판판 그림 3(f)와 III B절의 평균 네 값을 같은 눈금으로 표시했다. 두 배열의 평균 차이는 인쇄된 수치로 계산했다. 20 ns와 197 MHz는 별도 실험이다.
- 3쪽 위 표는 Wu 등 [2] 출판판 그림 4(a–f)의 위상 변화 측정과 비교 조건을 요약했다. 아래는 Kim 등 [3] 출판판 표 I, 그림 1(d,e) 및 II절의 회로 모사와 에너지 이완 가정을 구분했다. [1]과 [3]의 출판판에는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)이 표시돼 있다.
- 4쪽은 Joung 등 [4]의 [저자판 v1](https://arxiv.org/html/2507.06305v1) 그림 3(a,b)에 해당하는 격자 번호 세 개에서 거리를 계산했다. 선은 두 거리의 비교용이다. 출판판 그림은 사용하지 않았다.

## PDF 재작성

Python 3과 ReportLab, 나눔고딕 Regular·Bold, 일부 기호에는 Arial Unicode MS를 사용했다. 글꼴 파일은 배포하지 않는다.

```
python3 scripts/build_brief.py --font "$REGULAR_FONT" --bold "$BOLD_FONT" --symbols "$SYMBOL_FONT" --output 2026-12-15-drb.pdf
```
