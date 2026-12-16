# Daily Research Brief · 2026-12-16

수소 분자의 바닥상태 에너지 추정에서 회로를 갱신하는 단계와 그 안에서 반복하는 측정 횟수를 구별한다. 12월 15–16일 온라인 공개된 논문 네 편과 8월 불순물 모형 실험을 비교했다. 10월 3일의 [VQE 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에서 소개한 최적화 과정을 이번 실험의 측정 단위로 나눴다.

## 도표와 출처

저자, 원제, 서지와 DOI는 [참고문헌](refs.json)에 있다. 편집부(AEDAUT)가 아래 계산과 도식을 직접 만들었다. 원그림, 개별 실험 데이터, 기존 곡선을 사용하지 않았다. 원고와 PDF의 근거 기준일은 2026년 12월 16일이다.

- 그림 1은 Ferreira-Martins 등 [1]의 조기 공개판 실험 방법에 있는 스핀 궤도 네 개, 전자 두 개로 점유 배치를 나열한 개념도다.
- 그림 2는 [1] 식 (5)와 보충 노트 11의 식 (S43), (S44) 및 [3]의 네 항 비교 기준에 따른 비용 모형이다. 회전 수를 고려한 손실함수 평가 비용을 단위로 썼다.
- 그림 3은 [1] 그림 5 설명과 실험 방법에 주어진 55개 묶음에 단계별 표본 수를 곱한 값이다. 단계별 횟수의 산술 대조만 수행했다. 에너지 곡선이나 오차막대를 추정하지 않았다. [1] 조기 공개본에는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)이 표시돼 있다.
- 그림 4는 Yang 등 [4]의 [저자판 v2](https://arxiv.org/html/2607.06847v2) 식 (11)에서 폭을 4분의 1로 줄일 때 제곱근 항의 비율만 계산했다. 같은 쪽의 표는 [5] 저자판 v2 그림 2a와 [6] 출판판 그림 7에서 계산과 측정의 역할을 대조했다. [7] 전이 온도는 출판판 그림 4의 보고값이다.

## 판본과 재생성

한영 기사와 요약은 각각 reports/와 metadata.json에 있다. reports_data.json은 한국어 PDF의 내용 자료다. Python과 ReportLab을 설치하고 아래 글꼴에 해당하는 파일을 지정한다.

```sh
python3 scripts/build_brief.py --font NanumGothic-Regular.ttf --bold NanumGothic-Bold.ttf --symbols "Arial Unicode.ttf" --output 2026-12-16-drb.pdf
```

메일과 공개 PDF에는 같은 판본을 사용한다. 5쪽의 후속 주제 두 건은 편집부 제안이다. 인적 감수와 독립 실험 재현은 수행하지 않았다.
