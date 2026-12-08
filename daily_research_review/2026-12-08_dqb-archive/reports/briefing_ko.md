물 분자의 에너지를 측정하고 스핀별 전자 수가 맞는 결과만 남겼더니, 정확한 바닥상태보다 낮은 추정값을 얻었다. Broderick 등의 프리프린트가 IBM Heron r3 장치에서 보고한 결과다. STO-3G 기저의 물을 14큐비트로 나타내고, 각 측정 회로에서 같은 제한 하트리–폭(RHF) 상태를 준비했다. 후선택한 에너지는 RHF 기준보다 0.07±0.01 하트리, 같은 모형의 정확한 바닥상태보다 약 0.02 하트리 낮았다.<span class="citation">[<a href="#ref-1">1</a>]</span>

이 실험에서 바꾼 것은 시험 파동함수가 아니라 측정 결과의 처리 방식이었다. 에너지를 구하려면 해밀토니안의 여러 항을 각기 다른 궤도 회전 회로로 측정한 뒤 더해야 한다. 회로마다 잡음의 영향이 다르면 각 항이 평가하는 유효 상태도 달라질 수 있다. 그 합은 하나의 물리적 상태가 가진 에너지라는 보장을 잃는다. 저자들은 이러한 회로별 잡음 차이가 비변분 편향을 만들고, 후선택이나 전자배치 복구가 이를 키울 수 있음을 장치 결과와 잡음 모형으로 분석했다. 약 101만 샷을 확보한 물 사례에서도, 측정 횟수의 증가와 체계적 편향의 해소는 별개의 문제다.<span class="citation">[<a href="#ref-1">1</a>]</span>

같은 논문의 90° 비틀린 스틸벤에서는 전자배치를 복구한 값이 RHF 아래로 내려갔지만, 선택한 활성공간의 정확한 바닥상태보다 높았다. RHF 선과 정확한 바닥상태 선 사이에는 전자상관을 더 잘 표현하는 상태가 가질 수 있는 에너지 범위가 있다. 다만 여기서도 준비한 상태는 RHF로 고정했으므로, RHF보다 낮은 측정값만으로 더 좋은 파동함수를 찾았다고 해석할 수는 없다.<span class="citation">[<a href="#ref-1">1</a>]</span>

기존 VQE 리뷰의 변분 원리는 같은 해밀토니안에 대한 한 물리적 상태의 정확한 기대값에 성립한다.<span class="citation">[<a href="#ref-2">2</a>]</span> HI-VQE·SQD처럼 표본으로 전자배치를 고르고 그 부분공간의 해밀토니안을 고전적으로 정확히 구성·대각화하는 방식은 이 조건을 다시 갖춘다. 잡음이 어떤 배치를 고르는지에 영향을 주더라도, 올바른 부분공간에서 충분히 수렴한 에너지는 변분 상한을 유지한다.<span class="citation">[<a href="#ref-3">3</a>]</span> 표본을 복구한다는 같은 말 뒤에도 에너지를 만드는 계산은 다를 수 있다. 분자 에너지의 개선을 판단하려면, 낮아진 숫자와 함께 그 숫자가 어떤 상태와 추정 절차에 대응하는지도 설명해야 한다.

## References

<ol class="reference-list">
<li id="ref-1">D. R. Broderick, Q. Wang, K. J. Sung, G. O. Jones, Y. Kawashima, Y.-y. Ohnishi, T. Gujarati, M. R. Hermes, L. Gagliardi, and M. Motta, Circuit-dependent noise induces a non-variational bias in energy estimation on quantum computers, <a href="https://arxiv.org/html/2612.06436v1">arXiv:2612.06436v1 [quant-ph] (2026)</a>.</li>
<li id="ref-2"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/">H.-J. Kim, VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증, Agentic Tech Review Letters (3 October 2026; revised 7 December 2026).</a></li>
<li id="ref-3"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-11-10_qunova-hivqe-quantum-chemistry/">H.-J. Kim, 분자를 계산하는 두 컴퓨터: 양자 이득은 어디서 오는가, Agentic Tech Review Letters (10 November 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root는 원 DQB 두 쪽 전체를 읽고 시각 확인했으며 공개판을 편집했다. dqb1208_research는 주 논문의 v1 본문·보충자료·원그림 1과 공식 코드·데이터의 선택된 부분, 관련 기존 글의 변분성 논의를 독립 대조했다. dqb1208_secondary는 원호의 동반 세 논문의 판본·주요 수치·계산 조건을 대조했다. dqb1208_prose는 원호 전체 텍스트, 주 논문의 관련 본문과 이 대조 기록, 기존 VQE·희소 기준상태·HI-VQE 글의 관련 대목을 읽고 한영 원고·제목·별도 요약을 작성·교정했다. 주 논문은 arXiv v1 프리프린트이며 학술지 게재·동료평가를 확인한 자료로 표시하지 않는다. 원호 날짜와 웹 편집글 작성일·추가 근거 기준일은 각각 2026년 12월 8일이다. 원 연구의 장치 실험·벤치마크를 재현하거나 별도 사람 심사·독자 평가를 실시하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 설정 기록은 이번 공개 편집 작업의 범위이며 외부 원 DQB의 작성 모델을 식별하지 않는다.
