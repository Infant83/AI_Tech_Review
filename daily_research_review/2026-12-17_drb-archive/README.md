# Daily Research Brief · 2026-12-17

스핀 22개로 만든 벌집에서 신호의 방향을 바꾸다

## 그림과 판본

A. Ali, J. Gibbs, K. Kumaran, V. Muruganandam, B. Xiao, P. Kairys, G. B. Halász, A. Banerjee, and P. C. Lotshaw, [Probing chiral topological order of the Kitaev honeycomb on a trapped ion processor](https://doi.org/10.1103/wj7x-kwdg), PRX Quantum 7, 043052 (2026). Published by the American Physical Society. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

출판본 7쪽의 그림 3(a–c)과 8쪽의 그림 4(a, b)에서 각각 도표 전체를 발췌해 PDF 2·3쪽에 실었다. 여백과 원 캡션을 덜어 내고 크기를 조절했다. 축·범례·오차막대와 그림 안의 삽도는 유지했다. 한글 해설은 편집부가 썼다. 두 그림에서 별도의 제삼자 크레딧이나 이용 예외를 발견하지 못했다.

4쪽의 전하 이동량 표와 교환 결합 비 도표, 5쪽의 온도 눈금은 저자들이 보고한 값으로 편집부가 새로 만들었다. 27 K는 같은 시료의 두 근삿값을 뺀 차이다. 세 자료의 수치와 판본, 발췌한 두 그림의 위치와 파일 해시는 artifacts/source-figure-audit.json에 기록했다. 각 논문의 열람 범위는 PDF 7쪽에 있다.

## 판본과 재생성

한영 기사와 요약은 각각 reports/와 metadata.json에 있다. reports_data.json은 한국어 PDF의 내용 자료다. Python과 ReportLab을 설치하고 아래 글꼴에 해당하는 파일을 지정한다.

```sh
python3 scripts/build_brief.py --font NanumGothic-Regular.ttf --bold NanumGothic-Bold.ttf --symbols "Arial Unicode.ttf" --output 2026-12-17-drb.pdf
```

메일과 공개 PDF에는 같은 판본을 사용한다. 6쪽의 후속 주제 두 건은 편집부 제안이다. 인적 감수와 독립 실험 재현은 수행하지 않았다.
