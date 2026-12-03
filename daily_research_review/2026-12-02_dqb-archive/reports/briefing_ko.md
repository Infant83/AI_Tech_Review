분자 188개의 결합망을 리드베리 원자 배열로 옮긴 뒤, 정해진 시점에서 원자 쌍의 들뜸·비들뜸 측정값이 얼마나 상관되는지 측정했다. Garrigues 등의 연구에서 이 상관값은 분류기에 넣을 새로운 구조 특징이 된다. 양자 장치는 특징을 만들고, 고전 모델은 이를 분자의 변이원성 예측에 사용한다. 분자의 전자상태를 직접 계산하는 작업과는 목적이 다르다.<span class="citation">[<a href="#ref-1">1</a>]</span>

원자·결합 속성을 유지하고 고리 정보와 무작위 보행으로 얻은 고전 특징을 사용한 ESA 모델의 이진 F1은 0.905였다. 같은 모델에 장치 특징을 단순히 이어 붙이면 0.907, 특징별 반영 비중을 학습하면 0.920이었다. 10겹 층화 교차검증과 다섯 시드에서 얻은 평균이며, 각 결과의 표준편차는 0.045, 0.047, 0.044다. 평균의 증가는 이 시행 간 편차보다 작다. 특징을 결합하는 방법에 따라서도 결과가 달라졌으므로, 개선을 해석할 때는 양자 측정값과 결합 방식의 기여를 함께 살펴야 한다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

측정에는 약 65만 샷과 7.5 QPU·일이 들었다. 전체 장치 자료는 네 시점에서 취득했지만, 공식 평가 코드의 설명에 따르면 위 ESA 비교에는 그중 세 시점의 반강자성형 특징을 사용했다. 같은 분자 그래프를 다른 물성 예측 과제에 다시 사용한다면 이미 취득한 특징의 비용을 나누어 부담할 여지가 있다. 새 분자의 특징은 다시 얻어야 한다. 이번 장치 시험의 대상은 MUTAG 분류이며, 큰 분자 집합의 예측 시간까지 비교한 결과는 아니다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

OLED 연구로 연결하려면 먼저 예측할 물성을 정해야 한다. 앞선 기작 중심 라벨 리뷰에서는 비슷한 전이 속도를 내는 분자도 서로 다른 전자상태와 진동 경로를 가질 수 있음을 설명했다. 결합망에서 만든 특징이 이런 차이의 예측에도 도움이 되는지 확인하려면, 학습에서 보지 않은 분자 골격을 따로 시험하고 고전 구조 특징과 전자구조 기술자에 어떤 예측 정보를 더하는지 비교할 필요가 있다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-3">3</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://arxiv.org/abs/2611.08821v1">M. Garrigues, I. O. Sokolov, M. Hecker, L. Moro, and S. Acheche, Neutral-atom quantum features as complementary structural encodings for graph learning, arXiv:2611.08821v1 (2026).</a></li>
<li id="ref-2"><a href="https://github.com/pasqal-io/Quantum-Graph-Features/blob/ec00573c1ac34c2ea0f079e9cd1cfd515a27fd5a/experiments/esa/README.md">Pasqal, ESA with gated fusion on MUTAG (paper Table 4), Quantum-Graph-Features, Git commit ec00573c1ac34c2ea0f079e9cd1cfd515a27fd5a (accessed 3 December 2026).</a></li>
<li id="ref-3"><a href="https://infant83.io/AI_Tech_Review/reviews/2026-08-28_weekly-oled-inverse-design-mechanism-aware-labels/">H.-J. Kim, OLED 분자 역설계를 위한 기작 중심 물성 라벨: 이성질체 ISC에서 확장형 DFT·ML까지 (28 August 2026; revised 9 November 2026).</a></li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root가 원 DQB 3쪽 전체와 연결한 기존 리뷰를 확인하고 한영 편집글을 작성했다. dqb1203_pasqal은 논문의 본문·표 4·관련 부록, 공식 코드의 평가 조건과 학회 기록을 독립 대조했다. dqb1203_secondary의 다른 두 연구 감수는 동반 공개 PDF 기록에 구분한다. 한영 원고·제목·별도 요약과 공개 PDF는 별도 감수 기록의 실제 범위를 따른다. 원호는 2026년 12월 2일, 웹 작성·추가 근거 기준일은 12월 3일이다. 원 연구의 장치 측정·모델 학습을 재현하거나 별도 사람 심사·독자 평가를 실시하지 않았다. {{AI_MODEL_DISCLOSURE}} 이 기록은 공개 편집 작업의 설정이며 외부 원 DQB의 작성 모델을 뜻하지 않는다.
