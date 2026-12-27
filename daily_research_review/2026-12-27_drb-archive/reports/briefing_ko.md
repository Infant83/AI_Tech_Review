열 개의 큐비트가 한 줄로 놓여 있다. 첫째에 담긴 미지의 양자 상태를 열째로 보내려 한다. 나머지 아홉 개 중 처음부터 0이라고 장담할 수 있는 자리가 없다. 그래도 조건이 맞으면 세 자리를 확실하게 0으로 만들 수 있다. 단서는 이웃한 세 큐비트가 서로 어떤 관계에 있느냐다.<span class="citation">[<a href="#ref-1">1</a>]</span>

가령 큐비트 사이의 거리 r에 따라 세기가 1/r²로 줄어드는 상호작용을 제어할 수 있다고 하자. 여러 큐비트에 걸쳐 정보를 부호화하면 사슬이 길어져도 한 칸씩 넘길 때보다 전송 시간이 더 천천히 늘어난다. 이때 널리 쓰이는 한 가지 방법은 입력을 제외한 모든 자리를 0으로 준비하는 데서 출발한다.<span class="citation">[<a href="#ref-2">2</a>]</span> 반대로 보조 큐비트가 어떤 상태에 있든 전송이 정확해야 한다면, 정보가 퍼지는 속도에 더 엄격한 제약이 따를 수 있다.<span class="citation">[<a href="#ref-3">3</a>]</span>

우파디야야와 동료들은 두 조건 사이에 어떤 선택이 있는지 살폈다. 아홉 자리를 세 개씩 끊어 보자. 한 묶음 안에서 세 큐비트가 똑같은 순수 상태로 준비됐다면 그 상태가 무엇인지 몰라도 좋다. 묶음마다 다른 상태여도 된다. 이런 세 큐비트의 상태는 자리를 맞바꿔도 달라지지 않는다.<span class="citation">[<a href="#ref-1">1</a>]</span>

이렇게 자리를 바꿔도 변하지 않는 상태들이 이루는 공간을 대칭 부분공간이라고 한다. 이 대칭성 덕분에 세 자리가 담은 정보를 두 자리에 옮겨 담을 수 있다. 예를 들어 001, 010, 100이 같은 진폭으로 겹쳐 있으면 세 문자열에 따로 값을 줄 필요가 없다. 1이 하나인 경우를 이렇게 묶고 나면 1이 0개, 1개, 2개, 3개인 네 경우에 각각 하나씩 진폭이 남는다. 두 큐비트면 이 네 진폭을 모두 보존할 수 있다. 가역 연산으로 정보를 모으면 세 번째 자리가 0으로 남는다. 어느 경우인지 측정할 필요도 없다.

논문의 열 자리 예시에서는 이 연산으로 4번, 7번, 10번을 확보했다. 첫째 자리까지 합치면 세 칸 간격으로 전송에 쓸 네 자리가 생긴다.<span class="citation">[<a href="#ref-1">1</a>]</span> 간격이 벌어지면 상호작용이 약해진다. 그래도 거리의 거듭제곱에 따라 결합이 약해지는 모형에서 간격을 세 칸으로 고정하면, 사슬이 길어질 때 전송 시간이 늘어나는 양상은 기존 방식과 같다. 특정 장치에서 두 방식에 걸리는 시간까지 같다는 뜻은 아니다.<span class="citation">[<a href="#ref-1">1</a>]</span><span class="citation">[<a href="#ref-2">2</a>]</span>

아홉 개를 같은 온도로 냉각하면 어떨까. 각각에 작은 들뜸 확률이 독립적으로 남는다면, 세 큐비트의 상태가 대칭 부분공간에만 놓인다는 보장이 사라진다. 이때는 얼마나 작은 전송 오차를 받아들일지도 중요해진다. 같은 연구진은 8월에 공개한 별도 원고에서 허용 오차를 정한 뒤 열상태의 보조 큐비트를 활용하는 방법을 분석했다.<span class="citation">[<a href="#ref-4">4</a>]</span>

## 참고문헌

<ol class="reference-list"><li id="ref-1">T. Upadhyaya, Y. Hong, T. C. Mooney, and A. V. Gorshkov, <a href="https://doi.org/10.1103/15lg-dl56">Robustness-run-time trade-off for quantum state transfer</a>, Phys. Rev. Lett. <strong>137</strong>, 260802 (2026).</li><li id="ref-2">M. C. Tran, A. Y. Guo, A. Deshpande, A. Lucas, and A. V. Gorshkov, <a href="https://doi.org/10.1103/PhysRevX.11.031016">Optimal state transfer and entanglement generation in power-law interacting systems</a>, Phys. Rev. X <strong>11</strong>, 031016 (2021).</li><li id="ref-3">M. C. Tran, C.-F. Chen, A. Ehrenberg, A. Y. Guo, A. Deshpande, Y. Hong, Z.-X. Gong, A. V. Gorshkov, and A. Lucas, <a href="https://doi.org/10.1103/PhysRevX.10.031009">Hierarchy of linear light cones with long-range interactions</a>, Phys. Rev. X <strong>10</strong>, 031009 (2020).</li><li id="ref-4">T. Upadhyaya, T. C. Mooney, Y. Hong, and A. V. Gorshkov, <a href="https://doi.org/10.48550/arXiv.2608.19315">Thermal throttling of quantum state transfer</a>, arXiv:2608.19315v1 (2026).</li></ol>

## 작성·검증

편집부(AEDAUT)는 [1] 출판판의 그림 4와 부록 B, 보충자료 S1을 [2]의 식 (2), [3]의 초기 상태 조건 및 [4]의 [8월 공개본](https://arxiv.org/html/2608.19315v1)과 대조했다. 네 진폭에 관한 설명은 대칭성을 풀어 쓴 것이다. [4]는 동료평가 전 원고다. 저자 코드를 재실행하거나 장치 실험을 하지 않았으며 별도 인적 감수는 없었다. {{AI_MODEL_DISCLOSURE}}
