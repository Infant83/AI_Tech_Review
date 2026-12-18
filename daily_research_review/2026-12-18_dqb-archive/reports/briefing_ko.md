물 분자의 바닥상태 에너지를 구하려고 양자회로를 60단계에 걸쳐 키워 간다고 하자. 전자 배치를 찾는 데 쓸 수 있는 측정 기회는 6,000번이다. 마지막 회로에 모두 쓸까, 단계마다 100번씩 나눠 쓸까?

Rowland 등은 물 분자의 전자 구조를 작은 기저 집합(STO-3G)으로 나타냈다. 연산을 하나씩 추가해 가는 14큐비트 ADAPT 회로를 고전 컴퓨터로 모사했다. 측정에서 얻은 유효한 표본 하나는 전자가 어떤 궤도를 차지했는지 알려 준다. 같은 배치가 몇 번 나와도 계산에 넣을 때는 한 번만 센다. 연구진은 이 배치들과 기준 배치로 이루어진 공간에서 에너지 행렬(해밀토니안)을 고전 컴퓨터로 대각화했다. 이렇게 구한 가장 낮은 에너지가 바닥상태 에너지의 추정값이다. 앞 단계의 결과를 모으는 방식(ASQCI)에서 다음 단계로 가져가는 것은 **한 번이라도 발견한 전자 배치**다. 여러 단계의 에너지를 평균하지 않는다.<span class="citation">[<a href="#ref-1">1</a>]</span>

마지막 회로만 측정하는 방식(QSCI)이 처음에는 더 정확했다. 논문 그림 4에서 두 곡선이 교차한 60단계 무렵부터는 여러 회로의 표본을 모은 쪽이 평균 에너지 오차가 더 작았다. 두 방법에 주어진 측정 횟수는 같은 단계에서 비교할 때만 같다. 60단계에서 각각 6,000번이던 예산은 90단계에서 각각 9,000번으로 늘어난다.<span class="citation">[<a href="#ref-1">1</a>]</span>

여기서 눈여겨볼 것은 잡음 때문에 잃는 표본 수다. 연구진은 잡음이 섞인 표본을 무작위 배치로 대체하지 않고 버리는 모형을 썼다. 회로가 한 단계 길어질 때마다 표본이 살아남을 확률에 0.99를 곱한다. 60단계 회로에서는 그 확률이 약 55%다. 이 모형으로 계산하면 6,000번 중 마지막 회로에서만 측정할 때는 평균 **3,283개**, 각 단계에 나눠 쓸 때는 평균 **4,483개**의 표본이 남는다. 실제 장치에서 센 값은 아니다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

그렇다면 전자 배치를 1,200개 더 찾았을까? 같은 배치를 거듭 얻을 수 있으니 표본 수만으로는 알 수 없다. 얕은 회로에서는 표본을 더 많이 건질 수 있고, 깊은 회로에서는 회로를 다듬은 뒤에야 자주 나타나는 배치를 찾을 기회가 늘어난다. 어느 한 단계가 가장 유리한지 미리 안다면 거기에 측정을 집중하는 편이 나을 수도 있다.<span class="citation">[<a href="#ref-1">1</a>]</span>

[앞선 VQE 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)에서는 전자 배치를 고르는 일을 양자회로에 맡기고 에너지를 계산하는 일을 고전 컴퓨터에 맡겼다.<span class="citation">[<a href="#ref-3">3</a>]</span> 두 방식의 오차가 왜 역전됐는지 알아보려면 이번에는 **잡음을 겪고 남은 표본 수**를 같게 맞춰 볼 만하다. 그때도 앞 단계의 배치를 모은 쪽이 더 정확하다면, 어떤 배치가 새로 들어오면서 에너지를 얼마나 낮췄는지 추적할 수 있다.

## 참고문헌

<span id="ref-1">[1]</span> J. Rowland, M. Ramôa, J. W. Mullinax, S. Leichenauer, G. M. Rotskoff, N. M. Tubman, S. E. Economou, B. Rubenstein, and R. LaRose, ASQCI: Accumulated sample quantum configuration interaction, [arXiv:2612.27010v1](https://arxiv.org/abs/2612.27010v1) (2026).

<span id="ref-2">[2]</span> J. Rowland and R. LaRose, ASQCI GitHub, [asqci-noise.ipynb](https://github.com/rmlarose/asqci/blob/955cf77ffd5b2c97d76a7310bd26295bc835a43a/asqci-noise.ipynb), commit 955cf77ffd5b (2026).

<span id="ref-3">[3]</span> 김현중, VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/) (2026).

## 작성·검증

원호와 웹 편집일, 추가 근거 기준일은 2026년 12월 18일이다. 편집부(AEDAUT)는 원호 두 쪽과 논문 그림 4·식 (61), 저자들의 공개 코드, VQE 리뷰 9절을 대조했다. 독립 과학 감수에서 측정 조건과 수치를 확인했다. 두 기댓값은 편집부가 계산했고, 남은 표본 수를 맞추는 비교는 후속 제안이다. 연구를 재현하거나 사람 독자 평가를 수행하지 않았다. 원호의 제작 모델은 확인되지 않았다. {{AI_MODEL_DISCLOSURE}} 책임 편집자는 김현중이다. [작성 방법과 공개 기준](https://infant83.io/AI_Tech_Review/methods/).
