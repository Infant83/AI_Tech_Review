같은 크기의 행렬을 풀어도, 그 안에 어떤 전자배치를 포함했느냐에 따라 에너지의 정확도는 달라진다. Bruenning 등은 격자점 여덟 개인 허버드 사슬에서 이 차이를 시험했다. 전자 반발 세기 U는 이동 에너지 척도 t의 네 배로 두었다. 스핀 방향별 전자 수를 네 개씩 고정한 4,900개 점유배치 가운데 약 절반을 대각화했을 때, 바닥상태 에너지의 상대오차는 무잡음 모사에서 약 3%, 실제 양자 장치의 표본에서 약 17%였다. 두 값은 저자가 본문에 요약한 근삿값이다.<span class="citation">[<a href="#ref-1">1</a>]</span>

표본 기반 크릴로프 양자 대각화(SKQD)는 시간에 따라 진화시킨 상태를 측정해 점유배치 후보를 얻고, 고전 컴퓨터가 그 후보들의 부분공간에서 에너지를 구하는 방법이다. 이번 장치 비교에는 IBM의 ibm-phoenix를 사용했다. 반복 측정은 같은 배치를 여러 번 반환할 수 있고, 잡음은 에너지를 설명하는 데 덜 유용한 배치의 선택 확률도 바꾼다. 회로 집합을 고정하고 반복 측정을 늘리면 정확도가 개선됐지만, 서로 다른 점유배치 수를 맞춰 비교하면 개선이 작았다. 측정을 늘려 더 큰 행렬을 푸는 일과, 같은 크기의 행렬에 더 유용한 배치를 고르는 일은 구분해서 평가해야 한다.<span class="citation">[<a href="#ref-1">1</a>]</span>

CASH-QSE 리뷰에서도 고전적으로 확보한 파동함수 성분에 어떤 양자 보정 상태를 더할지가 계산의 정확도와 측정량을 좌우했다. SKQD는 점유배치를 표본으로 선택한다는 점에서 방법이 다르지만, 작은 계산공간의 크기와 그 공간이 담는 물리적 정보를 함께 평가해야 한다는 질문을 잇는다. 편집부가 분자 여기상태에 대해 제안하는 비교는, 같은 수의 점유배치를 선택하게 한 뒤 바닥상태 에너지와 단일항·삼중항 에너지 차이의 오차를 함께 조사하는 것이다. 한 상태에 유리한 배치가 다른 상태도 고르게 표현하는지 시험할 수 있다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://arxiv.org/abs/2612.00460v1">M. Bruenning, A. Chakraborty, and P. Laurell, Benchmarking sample-based Krylov quantum diagonalization for Hubbard models on near-term superconducting quantum computers, arXiv:2612.00460v1 (2026).</a></li>
<li id="ref-2"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-09-10_cash-qse-classical-quantum-chemistry/">H.-J. Kim, 분자 계산의 일을 나누는 법: CASH-QSE로 이해하는 고전·양자 협업 (10 September 2026; revised 20 November 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root가 원 DQB 2쪽 전체와 CASH-QSE의 기존 논의를 확인하고 한영 편집글을 작성했다. dqb1203_chemistry는 SKQD와 이중 여기 상태 준비 논문의 본문·관련 그림·실험 조건을 독립 대조했다. dqb1203_secondary의 설비 배치 연구 감수는 동반 공개 PDF 기록에 구분한다. 한영 원고·제목·별도 요약과 공개 PDF는 별도 감수 기록의 실제 범위를 따른다. 원호·웹 작성·추가 근거 기준일은 2026년 12월 3일이다. 원 연구의 상태벡터·장치 실험·분자 계산을 재현하거나 별도 사람 심사·독자 평가를 실시하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 기록은 공개 편집 작업의 설정이며 외부 원 DQB의 작성 모델을 뜻하지 않는다.
