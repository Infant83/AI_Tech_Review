먼 은하의 빛이 앞쪽 은하의 중력에 휘면, 그 모습이 활처럼 길게 늘어져 보일 수 있다. 이런 강한 중력렌즈 효과가 있는지 모의 영상 165장에서 가려내는 시험에서, 양자회로에 픽셀을 거칠게 담아도 정교하게 담아도 맞힌 수는 97장이었다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

연구진은 영상을 16 × 16 픽셀로 줄이고 밝기 값을 정규화해 8큐비트 상태의 진폭으로 삼았다. 이 상태를 근사하는 행렬곱상태의 결합 차원을 2에서 16으로 키우자 훈련 영상에서 잰 평균 충실도는 0.746에서 1.000으로 올랐다. 충실도는 축소 영상 전체를 나타내는 정확한 상태와 근사 상태의 내적에 절댓값을 취해 제곱한 값이다. 렌즈를 알아보는 데 중요한 희미한 호에 따로 가중치를 주지는 않는다.

결합 차원 2, 4, 8, 16에서 맞힌 수는 차례로 **97장, 98장, 96장, 97장**이다. 표 II의 시험 정확도에서 역산한 값이다. 두 끝에서 총점은 같아도 어느 렌즈를 놓쳤는지는 이 표로 알 수 없다 <span class="citation">[<a href="#ref-1">1</a>]</span>.

앞서 우리는 큐비트를 늘릴 때 유용한 입력 정보도 늘어나는지 물었다 <span class="citation">[<a href="#ref-2">2</a>]</span>. 이번에는 입력을 고정하고 마지막에 판정을 내리는 모델을 바꿔 보자. 학습을 마친 합성곱 신경망의 특징을 주성분 여덟 개로 줄여 건네자 로지스틱 회귀, 다층 퍼셉트론, 변분 양자회로 모두 시험 정확도 92.7%를 기록했다 <span class="citation">[<a href="#ref-1">1</a>]</span>. 한 번 나눈 자료와 무잡음 회로 모사에서 얻은 결과다. 관측 후보를 추릴 때라면 세 모델이 잘못 올린 후보 수를 똑같이 맞춘 뒤, 각 모델만 찾아낸 렌즈가 몇 개인지부터 보고 싶다.

## 참고문헌

<span id="ref-1">[1]</span> F. Farsian, F. Schillirò, A. Bulgarelli, C. Burigana, V. Cardone, M. Meneghetti, G. Murante, N. Parmiggiani, A. Rizzo, G. Sarracino, R. Scaramella, V. Testa, T. Trombetti, and F. R. Vitello, Quantum Machine Learning for Strong Gravitational Lens Finding: A Study of Image Encodings, [arXiv:2612.39224v1](https://arxiv.org/abs/2612.39224v1) (2026), 표 I·II와 VI F절.

<span id="ref-2">[2]</span> H.-J. Kim, 양자 계산의 전체 비용을 설계하다, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-09_quantum-resource-aware-workflows/#section-4-qml) (2026), 4절.

## 작성과 검증

원호 발행일, 한영 편집글 작성일과 추가 근거 확인일은 2026년 12월 29일이다. 편집부(AEDAUT)는 한영 원호를 대조하고 논문에 실린 정확도와 시험 영상 수로 정답 수를 검산했다. 별도 AI 에이전트가 원 논문과 해석을 독립적으로 대조했다. 모사를 재현하거나 독자 평가를 하지는 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성·검증 방법](https://infant83.io/AI_Tech_Review/methods/)
