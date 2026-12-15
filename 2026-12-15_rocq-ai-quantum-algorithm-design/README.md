# AI가 양자 알고리즘을 설계할 때 증명기가 하는 일

Agentic Tech Review Letters · 2026-12-15 · Quantum Computing

[한국어](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_rocq-ai-quantum-algorithm-design/) · [English](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_rocq-ai-quantum-algorithm-design/en/) · [재현 방법과 코드](experiments/) · [표지 제작 기록](cover-art-brief.md)

## 근거와 검증 범위

[국문](reports/review_ko.md)과 [영문](reports/review_en.md)에는 같은 순서로 17개 문헌과 소프트웨어 자료를 인용했다. 원고의 두 질문은 어떤 성질이 유지되어야 회로를 바꿀 수 있는지, 그 성질을 지키면서 무엇을 줄이는 것이 유용한지다.

- 광화학 사례는 문헌 [1]의 3판과 [10]의 Lean 명세를 대조했다. 부록 H의 오차 정의와 비교 기준을 구분했다. 보조 큐비트가 포함된 6,033개와 가장 비싼 분기의 T 게이트 100,444,225,133개를 곱하면 약 6.06 × 10¹⁴이다. 8.22배는 논문의 수정된 기준에 대한 논리 자원 비용 비율이다.
- [7]의 도구 비교는 경시 수학의 결과다. [9,11–15]의 양자 응용에서는 증명의 대상과 전제를 구분했다. 연구진의 저장소 전체를 다시 빌드하거나 논문의 탐색을 재수행하지 않았다.
- 편집부 예제는 두 Rocq 파일의 정리 13개와 독립적인 파이썬 계산으로 검사했다. 그로버 예제에서 복구를 생략한 회로로 정상 회로의 정리를 증명하려고 하면 검사가 실패하는 것도 확인했다. 두 스핀 측정은 [16]의 알려진 회로를 다시 찾아 확인한 결과다. 판별 오류를 넣은 계산과 스핀 사슬로의 확장은 각각 설명용 모형과 후속 연구 제안이다.
- 2026년 12월 15일을 근거 기준일로 삼았다. 실물 양자 장치를 사용하지 않았다.

## 제작

[계산과 도표의 재현 절차](experiments/README.md)에 따라 생성한 SVG 6개를 원본과 바이트 단위로 대조했다. HTML 원본은 Python Markdown 3.7로, 각 9쪽 분량의 PDF는 Playwright, Chrome 및 sharp로 만들었다. 이 폴더에서 다음 순서로 실행한다.

```sh
python3 artifacts/build_review.py
node artifacts/print.cjs
```

글꼴과 브라우저 버전에 따라 줄바꿈 및 PDF 바이트가 바뀔 수 있다. 저장소의 발행 절차가 웹 원본에 사이트 공통 기능을 추가한다. HTML과 PDF의 제작 당시 해시는 [웹 자산](artifacts/production-html-manifest.json), [PDF](artifacts/production-pdf-manifest.json), [도표·표지](artifacts/figure-manifest.json)에 기록했다. 각 PDF의 본문용과 아카이브용 파일을 대조하고, 양쪽 언어에서 문헌 연결과 화면 너비 390px 및 1440px의 표시 상태, 목록과 검색 결과를 확인했다.
