# Daily Research Brief · 2026-12-18

Agentic Tech Review Letters · 편집부(AEDAUT)

한국어 보고서 7쪽의 편집 원고는 `reports_data.json`과 `scripts/build_brief.py`에 있다. 서지는 `refs.json`, 그림별 출처와 표의 계산 근거는 `artifacts/source-figure-audit.json`에 수록했다. `reports/briefing_ko.md`와 `reports/briefing_en.md`는 웹용 짧은 글이다. 목록 요약은 `metadata.json`에 별도로 보존했다.

## 광자가 남긴 측정값

L. Ruscio, L. A. Pettersson, P. Thomas, S. Paesani, O. Morin, A. S. Sørensen, and G. Rempe, [Loss-Tolerant Quantum Correlations between Atomic and Photonic Qubits](https://doi.org/10.1103/h874-cszl), Phys. Rev. Lett. **137**, 250601 (2026). © 2026 the authors. Published by the American Physical Society under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

출판본 2쪽 그림 2(a–d)와 4쪽 그림 3 전체를 각각 발췌해 크기를 조정했다. 원그림의 기호, 색, 범례, 눈금과 오차막대를 유지하고 한국어 설명을 그림 바깥에 썼다. 별도 제삼자 크레딧이 붙은 패널은 없었다. 표 III로 논리 손실률을 계산했다. 3쪽과 6쪽의 수치가 각각 선택한 한 기준과 두 기준 모두에 접근할 수 있는 경우를 구분한다.

5쪽의 이상 구조 비율은 T. L. Tompa 등의 [공개 결과표](https://huggingface.co/datasets/ev-tlt/MACE_finetuning_supplementary/tree/8923f4fa19fde4f2bbcdbe9dea53181c4f70361f/rss-eval)를 토대로 재계산했다. 저자 생성 결과는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)으로 제공된다. 입력 구조는 포함하지 않았다. 실험이나 구조 탐색 자체를 재현하지 않았다.

## 조판

Python과 ReportLab을 사용한다. NanumGothic Regular, NanumGothic Bold, 기호 글꼴 Arial Unicode의 경로를 순서대로 지정한다. PDF의 글꼴은 부분 임베드되며 별도의 글꼴 파일은 배포하지 않는다.

```sh
python3 scripts/build_brief.py --font "$REGULAR" --bold "$BOLD" --symbols "$SYMBOLS" --output 2026-12-18-drb.pdf
```
