수소 분자의 바닥상태를 찾는 계산이 끝났을 때, Gan 등은 각 회로에서 마지막으로 선택한 회전각을 저장했다. 변분 양자 고유값 풀이법(VQE)에서는 이 각도를 바꾸며 에너지가 낮은 전자 상태를 찾는다. 잡음은 탐색 도중에 각도를 고르는 데도, 마지막에 고른 각도로 에너지를 측정할 때도 영향을 준다. 저장한 각도로 회로 전체를 잡음 없이 다시 모사하면, 탐색이 어떤 상태를 찾아냈는지 평가할 수 있다.<span class="citation">[<a href="#ref-1">1</a>,<a href="#ref-2">2</a>]</span>

연구진은 두 수소 원자의 거리를 0.74 Å로 두고, 오류 정정 부호를 쓴 회로와 쓰지 않은 회로를 각각 학습시켰다. 두 큐비트 분자 모형에 19큐비트 부호화 절차를 적용한 논리 수준의 고전 모사다. 오류가 남긴 신호를 완벽하게 읽고 단일 오류를 복구한다고 가정했다. 클리퍼드 연산과 비클리퍼드 자원 준비의 잡음 강도를 각각 0.05와 0.002로 두고 난수 시드 20쌍을 비교했다. 측정 횟수를 제한한 계산에서 부호화를 하자 평균절대오차가 344.6에서 149.6밀리하트리(mHa)로 줄었다.<span class="citation">[<a href="#ref-1">1</a>]</span>

저장한 회전각으로 무잡음 에너지를 다시 계산하자, 정확한 바닥상태 에너지보다 비부호화 회로에서 평균 38.04 mHa, 부호화 회로에서 18.75 mHa 높았다. 부호화 회로가 찾아낸 상태의 에너지가 약 19.3 mHa 낮았다. 이 차이는 최적화 방법의 설정에 따라 달라졌다.<span class="citation">[<a href="#ref-1">1</a>]</span>

각 회로에서 회전각이 같아도 잡음이 있으면 평균 에너지가 무잡음 값에서 벗어난다. 이 **실행 편향**이 부호화로 176.5 mHa 줄었다. 여기에 학습으로 얻은 19.3 mHa를 더하면 195.8 mHa다. 이 합은 측정 횟수의 제약 없이 계산한 두 평균 에너지의 차이여서, 앞서 제한된 횟수로 측정한 평균절대오차의 감소량 195.0 mHa와 조금 다르다. 실행 편향이 개선의 약 90%를 설명한다는 해석은 이 195.8 mHa를 기준으로 한다.<span class="citation">[<a href="#ref-1">1</a>,<a href="#ref-2">2</a>]</span>

[앞선 VQE 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에서는 OLED 발광체의 단일항과 삼중항 사이 에너지 간격을 구할 때 두 상태의 오차가 서로 상쇄될 수 있다고 설명했다. 작은 분자 모형에서라면 각 상태의 회전각을 저장해 두고 위 대조를 해 볼 만하다. 잡음 때문에 두 에너지가 똑같이 높아지면 그 간격은 무잡음 계산과 같다. 두 상태의 편향을 따로 구하면 에너지 간격에서 실행 오차가 얼마나 상쇄됐는지 알 수 있다.<span class="citation">[<a href="#ref-3">3</a>]</span>

## 참고문헌

<span id="ref-1">[1]</span> Y. Gan, Y. Li, Y. Yu, J. Cheng, G. Li, Z. Wu, Z. Zimborás, V. S. Batista, and J. Liu, Logical encoding, error mitigation, and optimization in variational eigensolvers: A two-qubit H₂ case study of the NISQ-to-early-fault-tolerant transition, [arXiv:2612.17841v1](https://arxiv.org/abs/2612.17841v1) (2026).

<span id="ref-2">[2]</span> Y. Gan, Y. Li, Y. Yu, J. Cheng, G. Li, Z. Wu, Z. Zimborás, V. S. Batista, and J. Liu, Code and data: Logical encoding, error mitigation and optimization in a two-qubit H₂ VQE, [Zenodo](https://doi.org/10.5281/zenodo.24983892) (2026).

<span id="ref-3">[3]</span> 김현중, VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/) (2026).

## 작성·검증

원호는 2026년 12월 15일자이며 웹 편집글 작성일과 추가 근거 확인일도 이날이다. 편집부(AEDAUT)는 원호 두 쪽과 Gan 등의 프리프린트 제4절·부록 B, 공개 자료와 기존 리뷰를 대조했다. 독립 과학 감수에서 공개 노트북의 관련 부분과 수치표를 확인했다. 수소 분자 결과는 저자 보고값이며 OLED 대조는 편집부의 제안이다. 실제 장치 실행, 연구 재현이나 사람 독자 평가는 하지 않았다. 원호 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
