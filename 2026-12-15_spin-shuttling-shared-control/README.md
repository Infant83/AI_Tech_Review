# 두 레지스터 사이로 스핀을 옮겨도 얽힘은 남았다

Agentic Tech Review Letters · 2026년 12월 15일 · Quantum Information

[한국어](dist/index.html) · [English](dist/en/index.html) · [한국어 PDF](dist/review_ko.pdf) · [English PDF](dist/en/review_en.pdf)

게르마늄 양자점에서 두 스핀을 먼저 얽고 한쪽을 다른 레지스터로 옮긴 실험을 다룬다. 측정 전에 가한 회복 연산과 측정 자료에 적용한 통계 보정을 구분한다. 실리콘에서의 비교 실험과 인텔의 공개 계획을 바탕으로 두 통로를 동시에 켜는 대조 실험을 제안한다.

## 원고와 근거

- [한국어 원고](reports/review_ko.md)와 [영문 원고](reports/review_en.md)에 같은 순서로 문헌 10건을 실었다.
- [Z. Ademi et al., Nat. Nanotechnol. 21, 1666 (2026)](https://doi.org/10.1038/s41565-026-02319-6)의 정식판과 [보충자료](https://static-content.springer.com/esm/art%3A10.1038%2Fs41565-026-02319-6/MediaObjects/41565_2026_2319_MOESM1_ESM.pdf)를 사용했다. 원그림 1·4의 크레딧과 이용 범위는 [원그림 기록](artifacts/source-figures/manifest.json)에 담았다.
- 그림 2는 논문에 보고된 이동 시간과 Methods 식 (2) 다음 문단의 설계 조건으로 계산한 구동 시간을 구별한다. 그림 3은 1 MHz의 차이를 가정한 계산이다. 그림 5는 보충표 3의 실험 추정치와 분리 가능 상태의 상한을 비교한다. 시료를 독립적으로 측정하거나 원시 자료를 다시 적합하지 않았다.
- [표지 기획](cover-art-brief.md)과 [제작 지시문](artifacts/hero-prompt.txt)을 보관한다. 메인 이미지는 AI로 제작한 개념도다.

## 조판과 검수

artifacts/build_figures.py로 한영 큰 화면·작은 화면 도표를 생성한다. build_fonts.py에는 font-coverage.json에 기록한 Noto Sans KR 보통·굵은 글꼴과 Noto Sans 및 Noto Sans Math를 각각 --regular, --bold, --symbols, --math로 전달한다. 글꼴 이용 조건은 artifacts/font-license.txt에 있다. build_review.py는 Python Markdown으로 두 언어의 HTML과 스타일을 만든다. AI 활용 정보는 집필과 제작 시점에 확보한 공개용 기록으로 고정했다.

Playwright와 Chrome을 사용하는 artifacts/render_publication.mjs는 REVIEW_NODE_MODULES에서 의존성을 찾고 REVIEW_QA_DIR에 검사 자료를 쓴다. --figures로 먼저 도표 경계를 검사한 뒤 인수 없이 실행하면 PDF를 제작한다. REVIEW_PYTHON에는 PyMuPDF, Pillow, fontTools를 사용할 수 있는 Python을 지정한다. fix_pdf_text.py는 변경 전후에 모든 쪽의 렌더링이 일치하는 경우에만 텍스트 매핑을 보완한다. 인쇄본과 아카이브의 해시는 [판본 기록](artifacts/production-pdf-manifest.json)에 있다.
