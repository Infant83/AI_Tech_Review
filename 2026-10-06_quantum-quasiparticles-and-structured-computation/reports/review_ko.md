# 엑시톤에서 최적해까지: 물리적 구조가 바꾸는 양자계산 비용

<p class="dek">다중 엑시톤의 Bethe–Salpeter 모형, 구조를 이용한 어닐링·상태준비, 그리고 공정한 검증의 조건</p>

<p class="kicker">RESEARCH LETTER · 2026년 10월 6일 · 물리적 소양을 갖춘 독자를 위한 해설</p>

<figure class="hero"><img src="hero.webp" alt="전자와 정공의 파동 묶음이 희소한 계산 구조로 이어지는 개념 일러스트"><figcaption>다중 엑시톤의 상관 구조를 계산에 맞는 표현으로 바꾸는 과정을 그린 개념 일러스트. 논문의 실제 데이터나 소자 구조를 재현한 그림은 아니다.</figcaption></figure>

## 1. 물질의 모든 전자를 계산해야 할까

OLED에서 전자와 정공이 만나 빛을 내는 과정을 생각해 보자. 관심 있는 것은 단순히 전자가 어디에 있는지가 아니다. 둘이 얼마나 강하게 결합하는지, 스핀 상태에 따라 에너지가 어떻게 달라지는지, 다른 여기와 만나 어떤 경로로 에너지를 잃는지가 중요하다. 이런 질문에는 전자들의 집단적 반응이 들어간다. 그러나 그것을 기술하기 위해 언제나 물질의 모든 전자를 하나하나 추적해야 하는 것은 아니다.

많은 물리 모형은 이 간극에서 출발한다. 배경의 복잡한 운동을 유효 질량이나 유전 응답에 담고, 관심 있는 소수의 자유도만 명시적으로 남긴다. 이때 ‘준입자’는 실제 입자가 하나 더 생겼다는 뜻이 아니라, 주변의 반응까지 포함하여 움직이는 유효한 들뜸을 뜻한다. 유효모형이 잘 작동하면 계산을 크게 줄일 수 있다. 반대로 생략한 물리가 관측량을 지배하면, 그 모형을 정확하게 풀어도 실험을 정확하게 예측하지 못한다.

BSE 양자계산 연구는 관심 있는 전자–정공을 남긴 모형에서 출발해 재료 여기상태의 계산 비용을 줄인다. <span class="citation">[<a href="#ref-1">1</a>]</span> 이처럼 계산할 대상을 정하는 일이 양자 알고리즘의 자원표에 앞선다. 그래프의 연결 구조를 이용한 어닐링과 얽힘을 이용한 상태준비에서도, 줄어든 연산이 어떤 답을 얻는 데 쓰이는지 함께 살펴야 개선의 의미가 분명해진다.

<aside class="note">원 발행일인 2026년 10월 6일의 검토 대상은 모두 같은 달 2일 제출된 프리프린트 v1 다섯 편이다. 각 연구가 수행한 실제 어닐러 실행, 고전 시뮬레이션, 공개 QPU 자료 재분석, 내결함성 자원추정을 구분해 비교한다.</aside>

## 2. 엑시톤은 두 입자의 문제가 아니라 배경을 품은 두 입자의 문제다

빛이 전자를 들뜨게 하면, 채워져 있던 상태에는 정공이 남는다. 정공은 양전하를 가진 별도 기본입자가 아니라 전자의 부재를 입자처럼 기술한 것이다. 전자와 정공은 Coulomb 인력으로 상관된다. 두 입자가 독립적으로 움직일 때의 에너지와 결합한 여기의 에너지가 다르면, 그 차이가 엑시톤 결합에 대한 정보를 준다.

여기서 주변 전자와 물질의 분극을 무시할 수 없다. 진공의 Coulomb 상호작용과 물질 안의 유효 상호작용은 다르다. GW 근사에서는 전자의 전파를 기술하는 Green 함수 \(G\)와 차폐된 상호작용 \(W\)로 자기 에너지를 근사한다. BSE(Bethe–Salpeter equation)는 이 준입자들을 바탕으로 전자–정공의 상관된 여기상태를 구한다. 기존 물질 계산에서 쓰이던 물리적 기술을 양자 알고리즘으로 옮기는 것이다. <span class="citation">[<a href="#ref-2">2</a>]</span>

정적 차폐와 Tamm–Dancoff 근사에서 단일 전자–정공 쌍의 BSE는 다음 도식으로 쓸 수 있다. 독립 준입자의 에너지 위에 상호작용이 더해지는 구조를 나타낸 설명식이다.

$$
\sum_{v'c'}\left[(\varepsilon_c-\varepsilon_v)\delta_{vv'}\delta_{cc'}+K_{vc,v'c'}\right]A^S_{v'c'}=\Omega_S A^S_{vc}.
$$

\(v\)는 점유 상태, \(c\)는 비점유 상태다. \(\varepsilon_c-\varepsilon_v\)는 독립 준입자 여기 에너지이고, \(K\)는 전자–정공 사이의 직접 상호작용과 교환을 담은 결합 항이다. \(A^S\)는 어떤 전자–정공 조합이 여기상태 \(S\)에 얼마나 참여하는지, \(\Omega_S\)는 그 상태의 에너지다. 요점은 상태의 이름이나 큐비트 수가 아니라 **독립 입자 에너지 위에 어떤 상관을 복원하느냐**에 있다.

이번 연구의 모형은 직접 상호작용에 차폐를 포함하고, 전자–정공 교환에는 bare Coulomb 항을 사용한다. 교환의 스핀 의존성은 단일항·삼중항 에너지 차이를 이해하는 데 중요하다. 다중 엑시톤으로 가면 전자–전자, 정공–정공 상호작용도 필요하다. ‘전자–정공 결합 에너지 하나’만으로 여러 여기 사이의 상관을 대표할 수 없는 이유다. <span class="citation">[<a href="#ref-1">1</a>]</span>

<figure><img src="model_ko.svg" alt="전체 전자 해밀토니안에서 GW 배경과 소수 전자 정공의 BSE 모형을 거쳐 논리 회로 자원으로 이어지는 계산 단계"><figcaption>리뷰의 설명 도표. 유효모형의 정확도와 그 모형을 푸는 알고리즘의 비용은 별도의 검증 대상이다. 단계마다 쓰는 자원도 따로 기록해야 한다.</figcaption></figure>

### OLED의 관측량에 맞는 모형을 고르기

OLED 연구자에게 이 틀이 흥미로운 이유는 단일항·삼중항 분리, 여기의 공간적 성격, 여러 여기 사이의 상관을 하나의 계산 언어로 연결할 가능성 때문이다. 하지만 이번 논문은 OLED 분자나 소자의 발광효율·수명을 검증하지 않았다. 유기물의 구조 변화, 환경 분극, 스핀–궤도 결합, 진동 결합, 비복사 경로까지 자동으로 포함되는 것도 아니다. 이 연결은 **리뷰어의 적용 해석**이다.

따라서 먼저 물어야 할 것은 ‘우리 분자를 몇 큐비트에 넣을 수 있는가’가 아니다. ‘관심 관측량에 BSE 근사가 적합한가, 어떤 물리를 추가해야 하는가’다. 예를 들어 에너지 준위차를 잘 맞추는 모형과 역계간전이 속도를 잘 맞추는 모형은 요구 조건이 다를 수 있다. 단일항–삼중항 간격을 좁히는 것과 소자 수명을 늘리는 것은 같은 검증 과제가 아니다.

## 3. 큰 절감 수치 뒤에도 남는 계산 비용

Chen·Sun·Chan은 소수의 전자–정공을 명시적으로 남긴 BSE 해밀토니안을 1차 양자화 궤도 표현으로 구성하고, 적분 분해와 결정 대칭을 이용해 양자회로 자원을 줄인다. 세 엑시톤(트리엑시톤)은 전자 3개와 정공 3개의 상관 문제다. 여기의 개수를 가리키므로 스핀 상태를 뜻하는 삼중항(triplet)과 구별한다. 정적 자기 에너지·정적 차폐·Tamm–Dancoff 근사를 사용한 미래 내결함성 자원분석이며 실제 QPU 실행은 없다. <span class="citation">[<a href="#ref-1">1</a>]</span>

다이아몬드 \(N_k=1000\), 즉 2,000원자 모형의 수치를 보자. 고유값당 목표 정밀도는 0.1 eV다. ‘수백 논리 큐비트’와 ‘게이트 비용 최소화’는 서로 다른 선택이다.

| 계산 설정 | 논리 큐비트 | Toffoli 수 |
|---|---:|---:|
| BSE, Toffoli 최소화 | 33,000 | \(5.5\times10^{11}\) |
| BSE, 큐비트 최소화 | 266 | \(2.0\times10^{13}\) |
| 전체 해밀토니안, 2차 양자화 기준선 | — | \(3.7\times10^{17}\) |
| 전체 해밀토니안, 1차 양자화 기준선 | — | \(4.2\times10^{18}\) |

<p class="caption"><span class="citation">[<a href="#ref-1">1</a>]</span> Fig. 3·IV.2·Appendix F의 양자 알고리즘 자원추정. 공간군 대칭 적응을 사용하지 않은 설정이며, THC 적분 분해의 적합 기준은 단위격자당 MP2 에너지 오차 0.1 mEh다. 이 표에서 k점 1,000개에 해당하는 값은 외삽이다. BSE의 여기 에너지와 전체 해밀토니안의 초격자 총에너지 추정이며, 에너지 차 산출의 상수 오버헤드는 제외되어 있다. 2차 양자화는 활성전자 궤도 모형, 1차 양자화는 80 Ry 의사퍼텐셜 평면파 모형이다. 여기서 ‘전체’는 BSE로 줄이기 전의 해밀토니안을 뜻하며 핵심부 전자까지 근사 없이 다루는 all-electron 계산이라는 뜻이 아니다. 최신 알고리즘 전체를 망라한 기준선도 아니다.</p>

큐비트를 줄인 설정은 Toffoli 수가 약 36배 많다. 저장 공간을 아끼기 위해 데이터를 더 자주 불러오거나 연산을 반복하는, 계산에서 익숙한 공간–시간 절충이다. 또한 논리 큐비트는 물리 큐비트와 다르다. 오류정정 코드, 목표 실패확률, 논리 게이트 처리율, magic-state 공급과 배선을 정해야 실제 장치 규모와 시간을 말할 수 있다. 위 표만으로 실용적인 수행 시간을 계산할 수는 없다.

이 표현이 작은 레지스터에 들어가는 이유도 짚어 볼 만하다. 전자–정공 쌍의 수를 \(m\), 한 입자가 선택할 궤도 수를 규모 \(N\)으로 생각하면, 단순한 곱공간의 크기는 \(N^{2m}\) 수준이다. 각 입자의 궤도 번호를 이진수로 저장하는 레지스터는 약 \(2m\log_2N\) 비트면 된다. 따라서 고정 \(m\)에서 공간 표현은 크게 압축된다. 그러나 모든 진폭을 읽는 비용까지 작아지는 것은 아니다. 레지스터 크기와 유용한 답을 얻는 시간은 별개의 양이다. 이 계산은 반대칭화·대칭·보조 레지스터를 생략한 설명용 차원 세기이지 위 표의 큐비트 산출식은 아니다.

위 표에서 제외한 **초기상태 준비비용**도 실제 수행 계획에 필요하다. 위상추정은 목표 고유상태와 충분히 겹치는 입력이 있어야 원하는 에너지를 얻을 수 있다. 그 겹침이 작으면 같은 알고리즘을 더 많이 반복해야 한다. 이 조건은 총 비용을 바꿀 수 있다. BSE 모형과 적분 분해의 근사오차, 수치 고유값 정밀도 0.1 eV도 별개다. 모형이 생략한 물리를 회로를 오래 실행하는 것으로 되살릴 수는 없다. <span class="citation">[<a href="#ref-1">1</a>]</span>

일반적으로 블록 인코딩은 해밀토니안을 더 큰 유니터리의 일부에 \(H/\lambda\) 형태로 넣는 방법이다. 이때 \(\lambda\)는 정규화 크기다. 위상추정의 개략적인 비용 장부에는 다음 항목이 들어간다. <span class="citation">[<a href="#ref-3">3</a>]</span>

$$
C_{\rm total}\;\sim\; C_{\rm classical}
 + n_{\rm repeat}\left(C_{\rm prepare}+\frac{\lambda}{\epsilon}C_{\rm walk}\right)
 + C_{\rm output}.
$$

이는 본 리뷰의 설명용 비용식이며 논문의 정밀 자원 공식은 아니다. 각 \(C\)는 동일한 비용 또는 시간 단위로 환산한 양이며, CPU 연산 수와 Toffoli 수를 그대로 더하지 않는다. \(C_{\rm classical}\)은 한 번 수행하는 고전 전처리, \(C_{\rm prepare}\)는 매 시도에 필요한 상태준비, \(C_{\rm walk}\)는 한 번의 양자 walk 연산 비용이다. \(\epsilon\)은 에너지 정밀도, \(n_{\rm repeat}\)는 성공확률을 확보하기 위한 반복, \(C_{\rm output}\)은 전체 출력·후처리 비용이다. 게이트 하나의 비용을 줄이는 것, 정규화 크기를 줄이는 것, 상태준비를 쉽게 하는 것은 서로 다른 개선이다. 논문의 큰 절감은 중요한 설계 진전이지만, ‘고전 재료 계산을 이미 대체했다’는 뜻은 아니다.

## 4. 양자 어닐링: 좋은 해 하나와 다양한 좋은 해는 다른 목표다

양자 어닐링의 minimum vertex cover(MVC) 연구는 이 차이를 명료하게 보여 준다. 그래프의 모든 간선이 선택된 정점 하나 이상에 닿도록 하되 선택 정점 수를 최소화한다. 생산·배치·자원 할당의 제약을 단순화해 살펴볼 수 있는 그래프 모형이다. <span class="citation">[<a href="#ref-4">4</a>]</span>

설명용 이진 변수 \(x_i=1\)을 ‘정점 선택’으로 두면 다음 QUBO를 만들 수 있다.

$$
E(x)=A\sum_{(i,j)\in\mathcal E}(1-x_i)(1-x_j)+B\sum_i x_i,\qquad A>B>0.
$$

첫 항은 덮이지 않은 간선을 벌점으로, 둘째 항은 선택 정점 수를 비용으로 센다. 덮이지 않은 간선의 끝점 하나를 추가하면 \(B\)를 내는 대신 적어도 \(A\)의 벌점을 없애므로, 최적해에는 덮이지 않은 간선이 남지 않는다. 여러 정점 집합이 같은 최소 크기를 가질 수 있다. 사용자의 후속 제약이 아직 확정되지 않았다면, 같은 최적값을 갖는 다양한 후보를 확보하는 것도 유용하다.

연구는 Advantage2에서 고차수 정점의 어닐 진행을 지연시켜 이러한 표본 다양성을 바꾼다. BA \(m=2\), \(N=70\!–\!150\)의 120개 짝 비교에서 protocol당 1,000 reads를 사용했다. 같은 embedding의 zero-offset 기준선 대비 인증된 서로 다른 최적해는 평균 171.7→455.8개, Hamming 거리 기반 family는 22.5→80.0개였다. 인증은 모든 간선을 덮고 HiGHS ILP의 최소 정점 수와 일치하는지를 확인했다는 뜻이다. family는 \(0.1N\) 기준의 complete-linkage 군집이지 실제 동역학적 basin을 측정한 것은 아니다. <span class="citation">[<a href="#ref-4">4</a>]</span>

이 비교의 자료·분석 코드는 저자들이 공개한 v1.0.0 판본으로 연결한다. <span class="citation">[<a href="#ref-5">5</a>]</span>

같은 제어가 3-regular·ER 그래프에서는 반대 결과를 냈고, ER 최적해 support는 19.9→3.5로 줄었다. \(N=150\)의 50,000개 출력 표본 비교에서는 고전 simulated annealing이 19,040.15개로 이 방식의 15,929.55개보다 더 많은 최적해를 냈다. 이 비교는 시간 정규화가 아니지만, 양자 가속이나 보편적인 다양성 우위를 주장할 근거가 없다는 점은 분명하다. <span class="citation">[<a href="#ref-4">4</a>]</span>

적용할 때는 최저 목적함수 값, 제약 충족률, 후보 다양성, 전체 처리시간을 분리해 평가해야 한다. BA 그래프에서 늘어난 후보 다양성이 다른 그래프에도 이어지는지, 그 후보가 후속 제약을 해결하는 데 도움이 되는지를 각각 확인하는 비교다.

## 5. 상태준비: 짧은 회로가 시작점의 비용까지 없애지는 않는다

어닐링이 어떤 해를 출력할지 조절했다면, 상태준비는 계산을 어떤 입력에서 시작할지 다룬다. ASPIRE는 목표 상태의 MPS(matrix product state) 표현과 장치 연결성을 이용해 상태준비 회로를 고전적으로 설계한다. 장거리 얽힘을 더 효율적으로 제거하고 가능한 연산을 병렬 배치하려는 접근이다. 장거리 상관이 있는 사례에서는 대체로 더 얕고 정확하지만, 최근접 이웃만 허용된 일부 조건에서는 비교 방법과 동률 또는 열세다. 실제 QPU 실행은 없다. <span class="citation">[<a href="#ref-6">6</a>]</span>

MPS는 계를 둘로 나누었을 때 필요한 Schmidt 성분의 수를 bond dimension으로 제한하는 고전 표현이다. 큰 상태 벡터를 모두 저장하지 않아도 되는 대신, 표현할 수 있는 얽힘에 조건이 붙는다. 이미 다루기 쉬운 MPS가 주어졌다면 그 구조를 회로에 반영할 수 있다. 그러나 임의의 어려운 상태를 값싸게 알아내는 해결책은 아니다. 목표 상태를 얻고 압축하고 회로를 최적화하는 비용도 계산 장부에 들어가야 한다.

30큐비트 사례의 잡음 평가는 모사이며, 12큐비트의 hardware-learned 잡음 모형도 실제 QPU 실행과 다르다. 단일 큐비트 게이트를 무잡음으로 두고 회로 선택은 무잡음 MPS에서 수행한다. 작은 오류율 \(p=10^{-4}\)는 현재 운영점이 아닌 전망 조건이다. <span class="citation">[<a href="#ref-6">6</a>]</span> 따라서 위 BSE 논문의 빠진 상태준비 비용을 ASPIRE가 해결했다고 연결할 수는 없다. 입자 대칭, 목표 상태, 초기 겹침, 연결성 조건이 서로 맞는지 별도의 검증이 필요하다.

## 6. 비교 조건이 정하는 개선의 의미

### 정규화가 ‘강건함’의 뜻을 바꿀 때

Quantum attention 감수 연구는 4큐비트 exact statevector와 합성 전력망 궤적을 사용한다. 입력 scaling의 순위가 공격 예산을 맞추는 방식에 따라 뒤집혔고, 어느 비교도 scaling 자체의 인과적 강건성 이득을 확립하지 못했다. 실제 QPU·현장 전력망 검증은 없다. <span class="citation">[<a href="#ref-7">7</a>]</span>

간단히 입력을 \(x\), 인코딩을 \(\phi(x)\)라고 쓰자. 작은 물리 입력 교란 \(\delta x\)가 회로에 주는 변화는 대략 \(J_\phi\delta x\)다. scaling은 이 Jacobian도 바꾼다. 같은 \(\lVert\delta x\rVert\)를 허용하는 실험은 물리 입력에서의 내성을 묻는다. 인코딩 변화량의 상한을 맞추는 실험은 회로가 받는 교란의 예산을 비교한다. 논문이 맞춘 것은 실제 양자상태 거리 자체가 아니라 인코더 민감도 상한이다. 두 비교는 질문이 다르므로, 전처리가 교란을 압축했다는 결과를 곧바로 ‘양자 학습기가 더 안전하다’고 해석할 수 없다.

OLED 스펙트럼·공정 센서에도 이 문제가 그대로 등장한다. 데이터의 단위, 정규화, encoder sensitivity를 고정하지 않으면 모델 구조와 전처리 효과가 섞인다. 실제 QPU를 쓰려면 여기에 shots, 잡음, 학습시간과 데이터 입력비용까지 더해야 한다.

원 발행판은 저자의 NeurIPS 2026 SaTQuML long oral 채택 표기와 워크숍의 non-archival 성격을 구분했다. 2026년 12월 8일의 서지 재확인에서는 공식 12월 12일 잠정 프로그램에 이 논문과 네 저자의 발표 편성도 확인했다. v1 저자 코멘트의 12–13일 표기를 공식 일정으로 적었던 문장은 정리했다. OpenReview의 개별 결정문은 여전히 직접 확인하지 못했으며, 워크숍 발표를 NeurIPS 본회의 논문이나 공식 proceedings 게재로 표시하지 않는다. <span class="citation">[<a href="#ref-7">7</a>, <a href="#ref-8">8</a>]</span>

### 더 나은 후처리와 더 나은 하드웨어를 구분하기

하나의 회로 오류가 세 개 이상의 syndrome 검출 사건을 함께 만들면, 둘씩 연결하는 matching graph만으로는 그 상관을 온전히 표현하기 어렵다. SMP는 이런 hyperedge 오류의 국소 패턴을 읽어 matching graph의 가중치를 갱신하되, 뒤의 matching solver는 유지한다. Willow 공개 실험자료를 고전적으로 다시 decoding한 결과이며 새 QPU 실험은 아니다. \(d=7\), 13-round 메모리의 SI1000 사전확률 모형을 디코더에 적용한 Willow 공개 자료 재분석에서 실패확률은 correlated MWPM 2.487%, SMP 결합 2.265%, Harmony-51 2.026%다. SMP는 해당 MWPM 기준선을 개선했지만, 비교표에서는 Harmony-51 앙상블의 실패확률이 더 낮다. 이 값은 **13-round 전체** 실패확률이지 round당 오류율이 아니다. <span class="citation">[<a href="#ref-9">9</a>]</span>

센서의 잔차에서 상관을 더 잘 읽어 진단을 개선해도 센서 자체가 바뀐 것은 아니듯, decoding 개선과 장치 개선은 별개다. 전처리의 점근적 계산복잡도가 낮다는 것과 실제 제어 주기 안에서 끝난다는 것도 다르다. 논리 계산으로 연결하려면 오류율뿐 아니라 실시간 latency를 함께 확인해야 한다.

## 7. 연구에 쓸 비용 장부

BSE의 Toffoli 수와 어닐러가 찾은 최적해의 개수는 서로 다른 결과를 평가한다. 각 연구의 개선을 연구자가 필요로 하는 관측량과 전체 처리 비용에 연결하려면, 모형에서 출력까지의 조건을 함께 기록해야 한다. OLED·DFT·ML 연구와 최적화 업무에서는 다음 장부를 사용할 수 있다.

| 먼저 정할 것 | 확인할 질문 | 기록할 비용·기준선 |
|---|---|---|
| 관측량과 물리 모형 | 에너지, 스핀 분리, 속도, 수명 중 무엇을 맞추는가? | GW·BSE·active space의 근사와 실험 검증 |
| 입력과 상태준비 | 목표 상태·특징은 어떻게 확보하는가? | 고전 준비·압축·인코딩·초기 겹침 |
| 계산 실행 | QPU인가, 모사인가, 공개 데이터 재분석인가? | 논리/물리 큐비트, gates, shots, 잡음 |
| 출력과 비교 | 정확도·최적값·다양성·실패확률 중 무엇이 좋아졌는가? | 강한 고전·기존 양자 기준선, 동일 예산 |
| 실용성 | 전체 흐름이 더 빠르고 믿을 만한가? | wall-clock, 후처리, latency, 실패·재시도 |

이 표는 리뷰어의 제안이며 논문들이 모두 수행한 실험 목록이 아니다. 특히 유효모형의 물리오차, 수치해의 오차, 장치오차를 하나의 ‘정확도’로 합치지 않는 것이 중요하다. 문제를 더 작게 만든 대가와 알고리즘을 더 잘 푼 이득을 각각 확인해야 한다.

BSE 표의 266 논리 큐비트 설정에서 실제 재료 계산으로 나아가려면, 목표 관측량에 맞는 모형과 입력 상태부터 정해야 한다. 그 모형의 에너지를 0.1 eV 정밀도로 추정하는 비용에 상태준비·반복·후처리를 더하고, 생략한 물리가 관측량에 주는 오차를 별도로 대조하는 것이다. **검증된 물리적 근사를 계산 구조로 옮기는 일**은 이렇게 모형의 타당성과 실행 비용을 연결하는 설계가 된다.



## 참고문헌과 원문

<ol class="reference-list">
<li id="ref-1"><a href="https://arxiv.org/html/2610.02916v1">J. Chen, J. Sun, and G. K.-L. Chan, Quasiparticle quantum simulation of materials with the Bethe-Salpeter equation, arXiv:2610.02916v1 [quant-ph] (2026).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1103/RevModPhys.74.601">G. Onida, L. Reining, and A. Rubio, Electronic excitations: density-functional versus many-body Green’s-function approaches, Rev. Mod. Phys. 74, 601 (2002).</a></li>
<li id="ref-3"><a href="https://doi.org/10.22331/q-2019-07-12-163">G. H. Low and I. L. Chuang, Hamiltonian simulation by qubitization, Quantum 3, 163 (2019).</a></li>
<li id="ref-4"><a href="https://arxiv.org/html/2610.03379v1">J. Kang and N. Han, Degree-conditioned anneal offsets reshape certified-optimum sampling for minimum vertex cover, arXiv:2610.03379v1 (2026).</a></li>
<li id="ref-5"><a href="https://github.com/o773h/dcosqa-mvc-data/releases/tag/v1.0.0">J. Kang and N. Han, Data and analysis code for: Degree-conditioned anneal offsets reshape certified-optimum sampling for minimum vertex cover, version 1.0.0 (2026).</a></li>
<li id="ref-6"><a href="https://arxiv.org/pdf/2610.03528v1">F. Hasselgren and M. L. Sims-Goh, Breaking the chain: Geometry-native state preparation with ASPIRE, arXiv:2610.03528v1 (2026).</a></li>
<li id="ref-7"><a href="https://arxiv.org/html/2610.02641v1">O. Friedewald, S. Alla, A. Shiri Sichani, and C.-R. Shyu, When normalization selects the sign: Auditing robustness ablations in quantum attention, arXiv:2610.02641v1 (2026).</a></li>
<li id="ref-8"><a href="https://satquml.github.io/">SaTQuML 2026 Organizers, SaTQuML: Secure and trustworthy quantum machine learning, workshop website (accessed 8 December 2026).</a></li>
<li id="ref-9"><a href="https://arxiv.org/html/2610.02734v1">S. Wang, Y. Yan, Z. Xia, C. Shi, H. Yuan, and X.-B. Wang, SMP: A general hyperedge-based framework for circuit-level quantum error correction, arXiv:2610.02734v1 (2026).</a></li>
</ol>

<p class="reading">이어 읽기: <a href="https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/">VQE의 원리·부분공간 방법·디지털 검증</a> · <a href="https://infant83.io/AI_Tech_Review/reviews/2026-10-02_weekly-oled-inverse-design-triplet-state-control/">청색 OLED의 삼중항 준위 제어와 분자 역설계</a></p>

<p class="downloads"><a href="review_ko.pdf">한국어 PDF 내려받기</a> · <a href="en/review_en.pdf">English PDF</a></p>


## 작성·검수와 개정 이력

초판 발행일과 과학 근거 기준일은 2026-10-06이다. 당시 종합·한국어 저술, BSE·어닐링 원문 대조, 동반 연구 감수, 영어판, 표지의 다섯 AI 역할이 기록돼 있으며 정확한 최초 모델 식별자는 미보존이다. 기존 표지·도표·설명용 수식과 수치는 유지했다.

2026-12-08 개정은 한영 문체·인용 순서·정식 서지를 정리하고, 원 v1의 자원표 조건과 Willow 자료의 디코더 prior를 명료화했다. 워크숍의 현재 잠정 편성 확인은 이번 서지 대조이며 과거의 채택 확인으로 소급하지 않는다. root는 한영 원고와 출판 원본 통합을 맡았다. legacy1208_preflight는 BSE·기초 문헌을, legacy1208_secondary는 동반 네 연구와 워크숍 정보를, legacy1208_prose는 한영 문체를 대조했다. HTML·PDF 재생성과 실제 공개 URL 확인 결과는 별도 검증 기록에 남긴다. Onida 리뷰는 공식 서지·초록 범위로 확인했으며 전문을 읽지 못했다. 코드·원 실험을 재현하거나 문장 단위 사람 검토·독자 평가를 실시하지 않았다.

{{AI_MODEL_DISCLOSURE}}
