# 평탄한 Chern 밴드의 상관 상태: 에너지 분산에서 양자 기하까지

<p class="dek">ReAg₂Cl₆의 자기질서·스핀–궤도 결합과, 같은 Chern 수에서 갈리는 분수 Chern 절연체·전하밀도파</p>

<p class="kicker">TECH REVIEW · 2026년 10월 26일 · 계산재료과학·강상관·밴드 위상</p>

<figure class="hero"><img src="hero.webp" alt="같은 높이에 놓인 두 얇은 평면. 왼쪽에는 넓게 겹친 곡선, 오른쪽에는 규칙적으로 반복되는 밝은 패치가 보인다."><figcaption>같은 높이의 평평한 두 판 안에 서로 다른 무늬를 배치해, 작은 밴드폭만으로 다체 질서가 정해지지 않음을 상징한다. 실제 재료 구조·파동함수·계산 데이터가 아닌 AI 생성 개념 그림.</figcaption></figure>

단층 ReAg₂Cl₆의 두 번째 전도대는 폭이 32.1 meV이고 세 번째 전도대는 50.2 meV다. Bao 등은 다체 계산에 들어가면서 이 폭의 차이를 지웠다. 각 밴드의 에너지를 운동량에 관계없이 일정하게 놓고, 전자가 들어갈 자리의 3분의 1을 채웠다. 두 밴드의 Chern 수도 −1로 같다. 그런데 두 번째 전도대에서는 전하가 주기적으로 모이는 전하밀도파(charge-density wave, CDW)가, 세 번째에서는 분수 Chern 절연체(fractional Chern insulator, FCI)가 유력했다.[1]

평탄화할 때 저자들이 남겨 둔 것은 **운동량에 따라 달라지는 전자의 파동함수**다. 같은 원자에 있는 전자 사이의 반발이 각 밴드에서 어떻게 작용하는지 알려면 이 파동함수를 따라가야 한다. 이 연구의 첫 프리프린트는 2024년에 나왔다. 여기서 다루는 논문은 2026년 9월 25일 채택돼 10월 25일에 공개된 저자 원고다.[1]

## 밴드폭이 줄면 무엇이 달라지는가

한 밴드의 에너지 \(E_n(\mathbf k)\)가 Brillouin 영역에서 갖는 최댓값과 최솟값의 차이를 \(W\)라 하자. 밴드폭 W가 작으면 전자들이 서로 다른 운동량 상태를 골라 점유해도 운동에너지 차이가 작다. 이때 전자들이 서로를 피해서 얻는 상호작용 에너지의 이득이 그 차이를 웃돌 수 있다.

상호작용의 유효 크기 V가 커질 때는 이웃 밴드와의 에너지 간격 Δ도 살펴야 한다. V가 Δ에 가까워지면 다른 밴드까지 섞이기 쉽다. **W ≪ V ≪ Δ**라면 상호작용이 주도하는 문제를 한 밴드 안에서 풀어 볼 만하다. 실제 ReAg₂Cl₆에서 주변 환경의 유전 차폐를 거친 V가 이 범위에 드는지는 아직 확인할 문제다.[1,2]

## 에너지가 같아도 위상은 다를 수 있다

에너지가 같을 때 파동함수에는 얼마나 큰 차이가 남을까. 운동량 공간에서 고유상태를 작은 고리를 따라 옮길 때 얻는 Berry 위상을 고리 안의 면적으로 나누고 고리를 한 점으로 줄이면 그곳의 Berry 곡률을 얻는다. 고립된 밴드의 곡률을 Brillouin 영역 전체에 걸쳐 적분하고 2π로 나눈 정수가 Chern 수다.

우리가 별도로 계산한 두 궤도 교육 모형을 보자. \(\sigma_x,\sigma_y,\sigma_z\)는 두 궤도 공간의 Pauli 행렬이다. 첫 모형은 \(H_0(\mathbf k)=\sigma_z\)다. 두 에너지는 모든 k에서 −1과 +1이며, 낮은 밴드의 고유벡터는 k에 따라 변하지 않는다. 이 모형의 Chern 수는 0이다.

둘째 모형은 다음과 같이 정의한다. 격자상수를 1로 둔 운동량 \(k_x,k_y\)와 무차원 모형 에너지를 사용한다.

$$
\mathbf d(\mathbf k)=(\sin k_x,\sin k_y,-1+\cos k_x+\cos k_y),\qquad
H_{\mathrm{flat}}(\mathbf k)=\frac{\mathbf d(\mathbf k)\cdot\boldsymbol\sigma}{|\mathbf d(\mathbf k)|}.
$$

벡터를 그 길이로 나누면 모든 운동량에서 두 에너지는 다시 −1과 +1이 된다. 반면 벡터가 가리키는 방향은 살아 있어 낮은 밴드의 고유벡터가 운동량에 따라 달라진다. 이웃한 고유벡터의 겹침을 이용하는 Fukui–Hatsugai–Suzuki 방법으로 +kx, +ky 순서로 격자 면을 돌면 낮은 밴드에서 C=−1을 얻는다.[3,4] 이 교육 계산에는 NumPy 2.0.2를 썼다.[5,6]

<figure><picture><source media="(max-width: 640px)" srcset="flatness-and-topology_mobile_ko.svg"><img src="flatness-and-topology_ko.svg" alt="동일한 두 수평 에너지 밴드와 위상 모형의 운동량별 Berry 곡률을 비교한 독립 교육 계산"></picture><figcaption>그림 1. 두 모형의 밴드폭은 0, 밴드 간격은 2다. 낮은 밴드의 Chern 수는 각각 0과 −1이다. 오른쪽은 둘째 모형에서 41×41 격자의 각 면을 도는 위상을 면적으로 나눠 추정한 곡률이다. 이런 평탄화는 일반적으로 장거리 홉을 도입한다. 두 모형은 ReAg₂Cl₆와 별개로 계산한 교육용 예다. [3,4,5]</figcaption></figure>

31×31, 61×61, 121×121 격자에서 각각 같은 정수값을 얻었다. 수치 밴드폭은 1.6×10⁻¹⁵ 이하였고, 각 k의 고유벡터에 임의 위상을 곱해도 결과는 유지됐다. 별도 검토에서는 고유벡터 링크를 쓰지 않는 해석적 Berry 곡률 적분으로 부호와 값을 확인했다.

## 자기질서가 만드는 격자와 SOC가 여는 틈

저자들이 단층 ReAg₂Cl₆에 제안한 반강자성 상태에서는 이웃한 Re 스핀이 한 평면에서 120°씩 어긋난다. 이 반강자성 질서를 넣은 계산에서 자기 단위격자는 원래의 √3×√3 크기로 커진다. 그만큼 작아진 Brillouin 영역에 Re 5d의 {a₁g, e_g} 궤도에서 유래한 밴드를 그리면 여러 갈래가 같은 운동량으로 접혀 온다.[1]

밴드를 접어 그리는 것만으로 전자의 에너지가 바뀌지는 않는다. 여기서는 방향이 주기적으로 달라지는 교환장이 접혀 온 상태들을 실제로 섞는다. 공면 스핀의 스칼라 스핀 키랄리티 S₁·(S₂×S₃)는 0이다. 저자들의 모형에서 교환장을 넣어도 남던 교차점에 틈을 여는 것은 이 자기 배경에서 작용하는 스핀–궤도 결합(spin–orbit coupling, SOC)이다.[1]

이렇게 얻은 고립된 밴드들 가운데 세 개는 Chern 수까지 같다. 앞의 교육 모형에서는 에너지를 같게 해도 곡률의 적분값이 달랐다. 이번에는 적분값도 같으니, 적분하기 전에 무엇이 달랐는지 볼 차례다.

## 같은 Chern 수와 채움에서 왜 다른 상이 나오는가

서로 다른 운동량의 Bloch 파동함수는 직교한다. 두 상태의 내부 구조를 비교하려면 평면파 인자를 떼고 **단위격자마다 반복되는 부분**을 겹쳐 본다. 운동량을 조금 옮길 때 정규화한 두 주기 함수의 겹침 절댓값 제곱이 1에서 줄어드는 이차항을 양자계량(quantum metric)이 정한다. 이웃한 상태들이 얼마나 달라지는지, 작은 고리를 돌 때 위상이 얼마나 쌓이는지가 각각 양자계량과 Berry 곡률에 담긴다.

이 겹침은 전자 사이에 운동량이 오갈 때도 등장한다. 한 밴드에 투영한 밀도 연산자에서 운동량 q를 전달하는 성분을 간략히 쓰면 다음과 같다.

$$
\bar\rho_{\mathbf q}=\sum_{\mathbf k}\langle u(\mathbf k+\mathbf q)|u(\mathbf k)\rangle\,c^\dagger_{\mathbf k+\mathbf q}c_{\mathbf k}.
$$

오른쪽에서 \(c^\dagger,c\)는 전자를 만들고 없앤다. 전자가 k에서 k+q로 옮겨 갈 때 각 운동량에서 구한 주기 함수 \(u(\mathbf k)\) 사이의 겹침이 그 과정의 진폭에 곱해진다. 이 식에서는 기저 원자의 위치에 따른 위상과 궤도별 구조를 생략했다. 실제 계산은 같은 원자 자리의 서로 다른 궤도·스핀 상태 사이에 작용하는 반발을 다룬다. 투영하면 궤도별·스핀별 파동함수 성분이 형상 인자(form factor)로 들어가므로 같은 반발도 밴드마다 다른 가중치로 작용한다.[1]

저자들은 가전자대(VB)와 두 전도대(CB)를 하나씩 골라 분산을 없애고 각 밴드 안에서 다체 Hamiltonian을 정확대각화했다. 채움은 ν=1/3으로, 자기 단위격자 4×6개에 전자 8개, 3×9개에 전자 9개를 놓았다. 각 행에서 밴드폭은 평탄화하기 전의 값이다.[1]

| 밴드 | 전자구조에서 보고한 폭 W | 단일입자 C | 분산을 제거한 ν=1/3 모형의 판정 |
|---|---:|---:|---|
| VB | 20.8 meV | −1 | FCI 근거 |
| 두 번째 CB | 32.1 meV | −1 | CDW 근거 |
| 세 번째 CB | 50.2 meV | −1 | FCI 근거 |

표에서 가장 폭이 좁은 가전자대와 가장 넓은 세 번째 전도대가 같은 쪽에 놓인다. 두 폭 모두 다체 계산에서는 0이다. **50.2 meV의 분산을 견뎌 냈는지**는 이 표가 답할 수 없는 문제다.

## 세 개의 낮은 준위만 보고 FCI라고 부를 수 없는 이유

논문에서 가장 눈길을 끄는 대목은 두 번째 전도대가 작은 계에서는 FCI의 예측에 잘 맞는다는 점이다. 세 밴드 모두 낮은 에너지에 세 상태가 모인다. 전하가 주기적으로 모여도 무늬의 시작 위치가 다른 세 배치가 생길 수 있다. 4×6 격자에서는 세 상태의 운동량까지 세 밴드 모두 Laughlin형 FCI의 예측과 맞는다. 크기와 모양을 바꿔 3×9 격자로 옮기자 두 번째 전도대에서만 운동량이 어긋났다.[1]

그렇다면 4×6 격자 자체에서도 차이를 찾을 수 있을까. 저자들은 낮은 세 상태를 같은 비율로 섞고 여덟 전자 중 다섯의 자유도를 수학적으로 지웠다. 남은 세 전자의 축약 밀도행렬에서 고유값 λ를 구해 ξ=−ln λ로 나타낸 것이 입자 얽힘 스펙트럼(particle entanglement spectrum, PES)이다. 가중치가 큰 성분일수록 ξ가 작다.[1]

자기 단위격자 수를 \(N_{\mathrm{uc}}\), 해당 밴드의 전자 수를 \(N_e\), 남겨 둔 전자 수를 \(N_A\)라 쓰면 \(N_{\mathrm{uc}}=24, N_e=8, N_A=3\)이다. 전하가 정해진 여덟 자리에 있다면 그중 세 자리를 고르는 경우를 세고 무늬의 시작 위치 세 가지를 곱하면 된다. Laughlin형 상태에서는 24개 궤도를 고리처럼 늘어놓고 연속한 어느 세 궤도에도 전자가 하나를 넘지 않도록 세 자리를 고른다. 이 (1,3) 배제 규칙은 훨씬 많은 조합을 허용한다.

$$
\mathcal N_{\mathrm{Laughlin}}=\frac{24}{24-2\times3}\binom{24-2\times3}{3}=1088,\qquad
\mathcal N_{\mathrm{CDW}}=3\binom{8}{3}=168.
$$

공개 자료에서 낮은 얽힘 준위를 세어 논문의 밴드별 판정과 대조했다. 가전자대와 세 번째 전도대는 각각 1,088개, 두 번째 전도대는 168개에 해당한다. 바닥상태의 운동량으로는 구별되지 않던 세 밴드 중 두 번째 전도대의 준위 수만 전하밀도파의 예측과 맞는다.[1,7]

<figure><picture><source media="(max-width: 640px)" srcset="pes-counting_mobile_ko.svg"><img src="pes-counting_ko.svg" alt="Laughlin형과 세 배치 전하밀도파의 낮은 입자 얽힘 준위 수 1088과 168을 비교한 원자료 계수 대조"></picture><figcaption>그림 2. K. Bao의 Figure 4.xlsx [7]에서 낮은 가지를 다시 세어 조합식과 비교했다(<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>). G·O·W열 순으로 1,088·1,088·168개다. 각 틈 안에서 문턱을 ±0.1 옮겨도 같다. 뒤 두 묶음의 머리글 4(d)·4(f) 순서는 논문의 밴드별 계수와 어긋난다. 밴드 구분은 논문 본문을 따랐다. [1,5,7]</figcaption></figure>

두 FCI 후보의 차이는 경계조건을 비트는 자속을 넣어 보면 드러난다. 10월에 검토한 보충자료 그림 S20에서 가전자대는 자속을 하나씩 고정해 보면 낮은 세 상태와 들뜬상태 사이에 틈이 있다. 그러나 자속을 바꿔 가며 모든 스펙트럼을 겹쳐 보면 공통으로 비는 에너지 구간이 사라진다. 세 번째 전도대에는 그 구간이 남는다. 이 기준에서는 세 번째 전도대 쪽 근거가 더 강하다.[1]

## 계산재료 연구에서 먼저 비교할 것

다음 계산에서 먼저 확인하고 싶은 값은 세 번째 전도대의 50.2 meV다. 투영에 쓴 파동함수와 상호작용을 그대로 두고, 없앴던 분산을 조금씩 되살려 보자. 모든 자속에 공통인 에너지 간격이 사라지는 밴드폭과 낮은 얽힘 준위 수가 바뀌는 밴드폭이 일치할까? 두 지점을 비교해야 이 밴드에서 평탄화가 결과에 얼마나 큰 몫을 했는지 알 수 있다.

AI로 후보를 고를 때도 W만으로 순위를 매기면 이 비교를 해 보기 전에 세 번째 전도대를 놓치기 쉽다. 서로 다른 자기질서의 에너지 차이, 밴드 사이의 간격, Chern 수와 파동함수, 차폐된 상호작용을 함께 남겨 두는 편이 좋다. 기판과 무질서, 밴드 혼합의 영향을 살피고 계를 더 키워야 작은 모형에서 본 질서가 실제 물질의 유한온도에서도 살아남는지 물을 수 있다.

함께 읽을 [양자 동역학 계산 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-10-26_observable-aware-quantum-dynamics/index.html)는 이렇게 정한 모형과 관측량을 어떤 오차 기준으로 계산할지 다룬다.

## 참고문헌

1. K. Bao, R. Shi, H. Wang, J. Guo, and J. Wang, [Flat Chern bands and correlated states in spiral magnet](https://doi.org/10.1038/s42005-026-02924-w), Commun. Phys. (2026), Article in Press, 25 October, including Supplemental Material, Sec. S3.2, Fig. S20. First preprint by the same authors, [Consecutive flat Chern bands and correlated states in monolayer Re(AgX₃)₂](https://arxiv.org/abs/2409.01741v1), arXiv:2409.01741v1 (2024). See also [version 3](https://arxiv.org/abs/2409.01741v3) (2025).
2. K. Sun, Z. Gu, H. Katsura, and S. Das Sarma, [Nearly flatbands with nontrivial topology](https://doi.org/10.1103/PhysRevLett.106.236803), Phys. Rev. Lett. **106**, 236803 (2011).
3. X.-L. Qi, Y.-S. Wu, and S.-C. Zhang, [Topological quantization of the spin Hall effect in two-dimensional paramagnetic semiconductors](https://doi.org/10.1103/PhysRevB.74.085308), Phys. Rev. B **74**, 085308 (2006).
4. T. Fukui, Y. Hatsugai, and H. Suzuki, [Chern numbers in discretized Brillouin zone: Efficient method of computing (spin) Hall conductances](https://doi.org/10.1143/JPSJ.74.1674), J. Phys. Soc. Jpn. **74**, 1674 (2005).
5. AI Tech Review, [평탄밴드와 관측량에 맞춘 동역학 리뷰](https://github.com/Infant83/AI_Tech_Review/tree/97f86f51d417ff369f189e09c1257e09fa36d6ac/2026-10-26_flat-bands-and-targeted-dynamics), GitHub (2026), commit 97f86f5.
6. C. R. Harris *et al.*, [Array programming with NumPy](https://doi.org/10.1038/s41586-020-2649-2), Nature **585**, 357 (2020); NumPy Developers, [NumPy](https://github.com/numpy/numpy/tree/v2.0.2), version 2.0.2 (2024).
7. K. Bao, [Supplementary Data for “Flat Chern bands and correlated states in spiral magnet”](https://doi.org/10.5281/zenodo.21199721), Zenodo (2026), dataset record 21199721.
