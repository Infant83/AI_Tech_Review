# 준리만가설과 AI 수학: 소수 분포의 경계와 증명의 검증

<p class="dek">제타함수의 영점과 소수 개수의 오차를 잇는 원리부터 7/8·11/12 원고, 메타플렉틱 형식, Lean 검증과 알고리즘 응용의 범위까지</p>

<p class="kicker">TECH REVIEW · 2026년 10월 20일 · 해석적 수론과 AI 보조 연구</p>

<figure class="hero"><img src="hero-v2.webp" alt="복소평면의 세로 임계띠, 금색 중심선 위의 영점과 양옆의 진동 곡선을 그린 리만가설 개념 표지"><figcaption>금색 점과 중심선은 리만가설이 예측하는 비자명 영점의 위치 \(\operatorname{Re}s=1/2\)를 상징한다. 넓은 띠는 준리만 결과에서도 남는 후보 영역을 나타내며, 정확한 7/8·11/12 경계는 아래 도표에서 비교한다. 실제 영점·소수 데이터가 아닌 생성형 설명 그림이다.</figcaption></figure>

## 1. 소수의 위치를 얼마나 정확하게 설명할 수 있을까

소수는 100까지 세면 25개, 1,000까지 세면 168개다. 더 큰 수까지 갈수록 소수가 드물어진다는 사실은 이런 집계에서도 보인다. 그런데 소수를 일일이 세지 않고 그 개수를 어림했다면, 실제 개수와 얼마나 어긋날 수 있을까?

2026년 10월 19일 *Quanta Magazine*의 콘스탄틴 카카에스는 이 질문에 새 답을 제시한 두 원고를 수학자들이 어떻게 읽고 있는지 전했다. 흥미로운 대목은 더 약한 결론을 내놓은 짧은 원고에 관심이 쏠렸다는 점이다. [1]

OpenAI가 공개한 9월 30일 자 원고는 199쪽이다. 1부에서 리만 제타함수의 비자명 영점이 실수부 11/12보다 오른쪽에 없다는 결론을 얻고, 2부에서 그 경계를 7/8까지 왼쪽으로 옮긴다. [2] 사람이 가독성을 다듬은 10월 5일 자 원고는 49쪽에 걸쳐 11/12까지 가는 별도의 논증을 제시한다. [3,4]

**소수 개수의 오차를 더 작게 묶으려면 7/8이 유리하다. 논증이 어디서 힘을 얻는지 보려면 11/12부터 읽을 만하다.** 두 수의 공통점은 복소평면에서 아무리 높이 올라가도 경계가 실수부 1 쪽으로 밀리지 않는다는 것이다. 이 고정된 간격이 소수를 셀 때 어떤 차이를 만드는지부터 살펴보자. [2,3,5,6]

## 2. 제타함수가 소수와 만나는 자리

복소수 \(s=\sigma+it\)에서 \(\sigma\)는 실수부, \(t\)는 허수부다. 실수부가 1보다 큰 영역에서는 제타함수를 무한급수와 소수에 대한 무한곱으로 동시에 쓸 수 있다.

$$
\zeta(s)=\sum_{n=1}^{\infty}\frac{1}{n^s}
=\prod_{p\,\mathrm{prime}}\left(1-p^{-s}\right)^{-1},
\qquad \operatorname{Re}s>1.
$$

오일러 곱의 각 인자를 기하급수로 풀면 12를 만드는 방법은 2의 제곱과 3을 한 번씩 고르고 나머지 인자에서 1을 고르는 것뿐이다. 모든 양의 정수가 이렇게 한 번씩 나타나는 까닭은 소인수분해가 유일하기 때문이다. 위 급수와 곱이 모두 절대수렴하는 범위는 \(\operatorname{Re}s>1\)이다. 이 영역을 넘어 해석적으로 연속한 제타함수는 \(s=1\)에 단순극점을 갖는다. [5,6]

음의 짝수 −2, −4, …에 있는 영점은 자명한 영점이다. 관심의 중심인 비자명 영점은 \(0<\operatorname{Re}s<1\)인 임계띠에 놓인다. 리만가설은 그 위치를 띠의 중심선 하나로 좁힌다. 준리만가설은 어떤 고정된 \(\theta<1\)를 찾아 오른쪽 반평면에서 영점을 배제한다.

$$
\zeta(s)\ne0\quad\text{for}\quad
\operatorname{Re}s>\theta,\ s\ne1.
$$

여기서 고정된다는 말이 중요하다. 허수부가 커질수록 실수부 1에 가까워지는 고전적인 영점 배제 영역과 달리, 같은 \(\theta\)가 모든 높이에 적용되어야 한다. 제타함수의 함수방정식이 주는 반사 대칭을 함께 쓰면, 비자명 영점의 실수부는 \(1-\theta\)와 \(\theta\) 사이로 제한된다. [2,5]

| 구분 | 제타함수 비자명 영점의 실수부에 대한 범위 | 이 리뷰에서의 지위 |
|---|---|---|
| 임계띠 | 0과 1 사이 | 고전적 배경 |
| 11/12 대안 원고 | [1/12, 11/12] | 사람의 편집을 거친 별도 논증의 주장 |
| 7/8 원고 | [1/8, 7/8] | 더 강한 원고의 주장·공개 형식화 대상 |
| 리만가설 | 정확히 1/2 | 이번 결과가 해결하지 않은 가설 |

가령 실수부가 0.9인 비자명 영점이 있다고 가정하자. 0.9는 11/12보다 작고 7/8보다 크다. 따라서 이 가상의 영점은 짧은 원고의 경계 안에 들지만 긴 원고의 경계 밖에 놓인다. 실수부가 정확히 7/8이라면 긴 원고의 부등식도 그 영점을 배제하지 않는다.

<figure><img src="zero_regions_ko.svg" alt="11/12 및 7/8 원고의 영점 후보 영역과 리만가설의 실수부 1/2 직선을 비교하는 도식"><figcaption>제타함수의 비자명 영점이 남을 수 있는 영역을 비교한 설명 도표. 실제 영점을 측정하거나 수치 탐색해 찍은 그림이 아니다. 대칭을 적용한 띠의 경계는 포함하며, 모든 비자명 영점이 중심선에 놓인다는 것이 리만가설이다. [2,3,5]</figcaption></figure>

## 3. 복소평면의 경계가 소수 개수의 오차가 되는 이유

\(x\) 이하 소수의 개수를 \(\pi(x)\)라 하자. 소수정리는 \(\pi(x)\)가 \(x/\log x\)와 점근적으로 같다고 말한다. 더 정밀한 평균 근사에는 \(\operatorname{Li}_2(x)=\int_2^x dt/\log t\)를 쓴다. 여기서 로그는 자연로그다.

제타함수의 영점이 이 어림값과 어떻게 연결되는지는 체비쇼프 함수 \(\psi(x)\)에서 가장 잘 드러난다. 이 함수는 소수와 그 거듭제곱에 가중치를 붙여 더한다. 예를 들어 10까지 셀 때 2, 4, 8은 각각 2의 자연로그를 한 번씩 보탠다. 3과 9도 같은 방식으로 3의 자연로그를 두 번 보탠다.

$$
\psi(x)=\sum_{p^k\le x}\log p.
$$

이 합에서 매끄럽게 증가하는 주항 \(x\)를 빼면 영점들이 만드는 진동과 두 보정항이 남는다. 아래 명시적 공식에서 \(x>1\)이 소수의 거듭제곱과 일치할 때는 점프 직전과 직후의 평균을 쓴다. 그 밖에서는 원래 합과 같은 이 함수를 \(\psi_0(x)\)라 쓴다. 비자명 영점은 중복도만큼 세고, 합의 위아래 높이를 대칭으로 늘려 극한을 취한다. [5,6]

$$
\psi_0(x)=x-\sum_{\rho}\frac{x^{\rho}}{\rho}
-\log(2\pi)-\frac12\log(1-x^{-2}).
$$

영점 하나를 \(\rho=\beta+i\gamma\)라 쓰면 \(x^\rho=x^\beta e^{i\gamma\log x}\)다. 실수부 \(\beta\)가 진동의 크기 증가율을 정한다. 주항 \(x\)로 나누었을 때 이 항의 크기는 \(x^{\beta-1}/|\rho|\)다. \(\beta\)를 1에서 고정된 거리만큼 떼어 놓으면, 그 증가율을 주항보다 작게 제한할 수 있다.

영점 하나의 기여가 작아져도 더할 항은 무한히 많다. 높이에 따라 영점의 수가 얼마나 늘어나는지 추정하고, 합을 유한한 높이에서 끊을 때 생기는 오차까지 다스려야 한다. 이 표준 추정을 쓰면 고정된 \(1/2\le\theta<1\)에 대해 모든 비자명 영점이 \(\operatorname{Re}\rho\le\theta\)를 만족할 때 임의의 \(\varepsilon>0\)에 대해 소수 개수 자체에 다음 결과를 얻는다. [6]

$$
\pi(x)=\operatorname{Li}_2(x)
+O_{\theta,\varepsilon}\!\left(x^{\theta+\varepsilon}\right).
$$

\(O_{\theta,\varepsilon}\)는 상계에 들어가는 상수가 고정한 \(\theta\)와 \(\varepsilon\)에 의존할 수 있다는 뜻이다. \(\varepsilon=0\)을 그대로 넣는 표기가 아니다. RH가 주는 더 강한 고전적 오차 \(O(\sqrt{x}\log x)\)와도 구분해야 한다. 고정된 작은 양의 \(\varepsilon<1-\theta\)를 택하면 오차 상계에서 x의 지수 θ + ε가 1보다 작아진다.

<figure><img src="prime_error_ko.svg" alt="실수부 지수 11/12, 7/8, 1/2에 대응하는 x의 거듭제곱 성장인자를 로그 눈금으로 비교한 그래프"><figcaption>리뷰가 직접 계산한 순수 거듭제곱 인자 \(x^{\beta-1}\)의 비교. 영점 높이에 따른 인자, 상수·로그·\(\varepsilon\)와 여러 영점의 합을 포함하지 않으므로 실제 \(\pi\) 또는 \(\psi\)의 오차상계나 측정값이 아니다.</figcaption></figure>

## 4. 4로 나눈 나머지가 1인 소수만 세려면

새 원고의 명제는 제타함수 하나보다 넓다. 7/8 원고는 모든 디리클레 \(L\)-함수와 \(K=\mathbb Q(\sqrt{-3})\) 위의 유한 차수 헤케 \(L\)-함수에 같은 경계를 주장한다. 주특성에 대응하는 \(s=1\)의 극점은 허용한다. 11/12 원고도 같은 계열에서 더 약한 경계를 제시한다. 모든 수체나 모든 자동형 \(L\)-함수에 대한 일반화 리만가설을 증명한 것은 아니다. [2,3]

디리클레 특성 \(\chi\)는 나머지류의 곱셈 구조를 복소수 값으로 표현하는 주기적 함수다. 그 가중치를 넣으면, 처음에는 수렴 영역에서 다음을 얻는다.

$$
L(s,\chi)=\sum_{n=1}^{\infty}\frac{\chi(n)}{n^s},
\qquad \operatorname{Re}s>1.
$$

홀수인 소수를 4로 나누면 나머지는 1 또는 3이다. 한 특성은 두 부류 모두에 1을 주고, 다른 특성은 각각 1과 −1을 준다. 두 특성 모두 짝수에는 0을 준다. 두 가중치의 평균을 내면 첫 부류에만 1이 남는다. 5, 13, 17은 남고 3, 7, 11은 빠진다. 일반적으로 \(q\)로 나눈 나머지가 \(a\)이고 \(\gcd(a,q)=1\)인 소수를 고를 때도 특성을 조합한다. 나머지별 소수 개수의 오차에는 이 특성들에 대응하는 여러 \(L\)-함수의 영점이 함께 관여한다. [3,6]

증명에서는 유리수에 \(\sqrt{-3}\)을 첨가한 수체 \(\mathbb Q(\sqrt{-3})\)로 무대를 옮긴다. 이 수체의 정수인 아이젠슈타인 정수에는 3차와 6차 잉여 특성을 쓸 수 있다. 헤케 \(L\)-함수는 이런 수체에서도 특성으로 가중한 산술 정보를 담는다. 짧은 원고에서 특히 눈여겨볼 것은 **6차 특성이 여섯제곱에서 어떻게 단순해지는가**다. [3]

## 5. 여섯제곱을 골라 11/12를 얻는 과정

영점을 찾는 문제를 뒤집어 보자. \(L\)-함수에 영점이 있으면 그 역수에는 극점이 생긴다. 제타함수의 경우 역수를 디리클레 급수로 펼쳤을 때의 계수가 뫼비우스 함수 \(\mu(n)\)다. 양의 정수 n이 어떤 소수의 제곱으로 나누어떨어지면 그 값은 0이다. 그렇지 않고 서로 다른 소인수가 \(r\)개면 \((-1)^r\)이다. 11/12 원고의 2절은 이런 계수들이 합 안에서 얼마나 상쇄되는지를 이용해 역수에 극점이 생길 수 있는 범위를 좁힌다. [3,6]

아이젠슈타인 정수에서 6차 특성으로 각 항의 위상을 바꿔 여러 뫼비우스 합을 만든다. 각 합 안에서 상쇄가 얼마나 일어났는지 보려고 원소 u를 바꿔 가며 합의 절댓값을 제곱해 더한다. 이 평균제곱을 추정하는 과정에서 푸아송 합산과 가우스–야코비 관계를 거치면 3차 가우스 합이 나타난다. [3]

이 3차 가우스 합은 Kubota의 3차 메타플렉틱 세타 함수의 푸리에 계수로 해석된다. 메타플렉틱 형식은 여기서 서로 다른 합산 표현을 연결하는 변환 법칙을 제공한다. 세타의 Voronoi형 변환을 거치면 6차 특성의 세제곱인 2차 특성이 나타나고, 여러 2차 특성에 대한 합을 함께 제한하는 이차 대형 체 부등식(quadratic large sieve)을 쓸 수 있다. 변환에 필요했던 세제곱 인자는 뫼비우스 반전으로 제거하며, 나머지 항은 추가 푸아송 변환과 재귀로 제어한다. 이 재귀와 나머지 추정이 논증의 어려운 부분이다. [3,7]

지수 11/12가 나오는 마지막 계산은 비교적 짧게 볼 수 있다. 여기서는 정수의 뫼비우스 함수를 소아이디얼 분해에 따라 확장한 \(\mu_K\)를 사용한다. 고정한 유한 차수 헤케 특성 \(\nu\), 양의 실수축에 콤팩트한 지지를 갖는 매끄러운 가중함수 \(W\), \(u\in\mathcal O_K\)에 대해 다음 합을 생각한다. [3]

$$
A_u(D)=\sum_{\mathfrak n}
\mu_K(\mathfrak n)\nu(\mathfrak n)\chi_{\mathfrak n}(u)
W\!\left(\frac{N\mathfrak n}{D}\right).
$$

합은 2, 3 및 \(\nu\)의 도체와 서로소인 0이 아닌 정수 아이디얼에 걸치며, \(\chi_{\mathfrak n}(u)\)는 6차 잉여 특성이다. \(N\)은 대수적 노름이고 \(H\)는 합에 넣을 원소의 노름 상한이다. \(D\ge2\), \(0<\vartheta\le1/10\), \(\varepsilon>0\)에서 원고의 평균제곱 상계는 다음과 같다. \(\ll\)의 숨은 상수는 \(\nu,W,\vartheta,\varepsilon\)에 의존할 수 있다.

$$
\sum_{0<N(u)\le H}|A_u(D)|^2
\ll D^{1+\varepsilon}H,
\qquad H=D^{1+\vartheta}.
$$

이제 \(u=p^6\)인 항을 고른다. 소아이디얼의 생성원인 아이젠슈타인 소원소 \(p\)는 3으로 나눈 나머지가 1이 되게 택한다. 이 소원소가 합의 아이디얼을 나누지 않으면 6차 특성값은 1이고, 나누면 0이다. 따라서 빠지는 항만 따져 보면 \(A_1(D)\)와 비교할 수 있다. Y를 \(H^{1/6}\)로 놓고 노름이 Y/2보다 크고 Y 이하인 소원소들에 대해 비교하면 다음 식을 얻는다. [3]

$$
|A_1(D)|^2
\ll D^{1+\varepsilon}H^{5/6}+D^2H^{-1/3}.
$$

\(\vartheta>0\)를 작게 택하고 손실도 작게 잡으면 첫 항에서 D의 지수는 1에 5/6을 더한 11/6에 가까워진다. 둘째 항의 지수는 5/3보다 작다. 제곱근을 취하면 \(D^{11/12+\varepsilon}\) 꼴의 상계를 얻는다. 여기서 \(\varepsilon\)은 작은 손실을 흡수하도록 다시 잡았다. 이 상계 덕분에 합의 멜린 변환은 실수부 11/12보다 오른쪽에서 정칙이다. 그곳에 영점이 있다면 역수의 극점이 사라지지 않도록 가중함수를 고를 수 있으므로 모순이 생긴다. 긴 원고는 7/8로 더 나아가기 위해 모멘트와 보상 인자를 다루는 별도의 논증을 전개한다. [2,3]

이 대목에서 선행연구의 어떤 부분을 빌렸는지도 중요하다. Dunn과 Radziwiłł의 2024년 논문에서 소수에 대한 점근식은 일반화 리만가설(GRH)을 가정한다. 준리만 원고가 쓰는 세타 함수의 전개와 합산 공식은 그 가정 없이 성립한다. 같은 논문의 두 결과에 서로 다른 조건이 붙어 있다. [2,7]

## 6. 소수 분포 연구에는 무엇이 달라질까

지수의 차이가 실제 계산에서 얼마나 클까. 피오리와 야스카리의 10월 8일 개정 원고는 제타함수의 모든 비자명 영점이 실수부 7/8 이하에 있다는 가정 아래, 앞서 본 가중 소수 합 \(\psi\)의 오차에 다음 상계를 준다. 로그는 자연로그다. [8]

$$
|\psi(x)-x|
<0.04934\,x^{3/4}(\log x)^2
+0.02636425\,x^{7/8},\qquad x\ge21.
$$

우변을 \(x\)로 나누어 계산해 보니 \(x=10^{12}\)에서는 약 0.03850, \(x=10^{24}\)에서는 약 0.0001770이었다. 백분율로는 약 <strong>3.85%와 0.0177%</strong>다. 두 값은 각각 \(\psi(x)\)가 주항에서 벗어날 수 있는 상대적 크기의 상한을 반올림한 수치다. 실제로 소수를 세어 오차를 측정하지 않았고, 소수 개수 \(\pi(x)\)에는 이 식을 그대로 쓸 수 없다.

4로 나눈 나머지가 1인 소수의 예로 돌아가자. 11/12 원고의 따름정리 1.2는 일반적인 산술진행에서 소수 개수 \(\pi(x;q,a)\)와 주항 \(\operatorname{Li}_2(x)/\varphi(q)\)의 차이의 절댓값을 \(x^{11/12}\log x\)의 상수배로 제한한다. x가 2 이상이고 1 ≤ q ≤ x이며 a와 q가 서로소일 때 같은 상수를 쓸 수 있고, 그 상수는 원리상 계산할 수 있다. \(\varphi(q)\)는 \(q\)와 서로소인 나머지류의 수로, 4의 경우 2다. 주항에는 \(1/\varphi(q)\)가 곱해져 있어 \(q\)가 커지면 주항이 작아질 수 있다. 이 때문에 모든 \(q\le x\)에서 절대오차를 같은 식으로 제한해도 상대오차까지 고르게 작다고 보장할 수는 없다. [3]

같은 경계는 란다우–지겔 예외적 영점 문제에도 영향을 준다. 실수 디리클레 특성의 \(L\)-함수에 실수부 1에 지나치게 가까운 실수 영점이 있을 가능성은 여러 수론적 추정의 효과성을 어렵게 했다. 공개 형식화 범위에는 원시 비주특성인 실수 디리클레 특성 \(\chi\)의 도체 \(q\ge3\)와 그 \(L\)-함수의 실수 영점 \(0<\beta<1\)에 대해, 하나의 상수 \(c>0\)로 \(1-\beta\ge c/\log q\)를 얻는 진술도 포함된다. 이는 모든 실수 영점을 없앤다는 뜻이 아니며, 해당 문서에는 \(c\)의 명시적 값도 없다. [9]

절대오차와 상대오차의 차이는 소수를 아주 짧은 구간에서 셀 때도 드러난다. 구간 양 끝에서 각각 소수 개수를 어림한 다음 두 값을 빼면 주항은 작아지지만, 양 끝의 오차가 그만큼 줄어든다는 보장은 없다. 영점의 경계를 좁히는 일과 가장 짧은 구간에서 소수를 찾는 일 사이에는 이처럼 간극이 남는다.

## 7. Lean의 정리에서 1을 찾아보면

공개된 Lean 코드에서 제타함수의 7/8 경계를 찾아보면 눈에 띄는 점이 있다. 극점인 1을 빼라는 조건이 보이지 않는다. Lean의 커널은 코드로 적은 명제와 증명 항이 맞는지 검사한다. 그래서 종이에 적은 정리와 대조할 때는 먼저 코드가 제타함수를 어떻게 정의하는지 읽어야 한다. [9,10]

저장소의 003번 묶음은 제타함수, 디리클레 함수족, 앞서 본 헤케 함수족의 7/8 경계와 예외적 실수 영점의 간격을 형식화 대상으로 밝힌다. 짧은 원고의 별도 논증과 긴 원고 후반의 응용은 이 목록에 없다. Comparator는 비교 기준으로 주어진 명제와 풀이 모듈의 정리를 대조하고 어떤 공리를 썼는지 검사한다. [9,11]

비교 기준인 `QuasiRiemannHypothesis.lean`의 `sorry`는 풀이가 들어갈 자리를 표시한다. 실제로 어느 증명을 대조할지는 설정 파일이 알려 준다. 이 경우 풀이 모듈로 `OAI.NumberTheory.DirichletL.Nonvanishing`을 지정했다. [9,11]

확인한 Comparator 설정은 `propext`, `Quot.sound`, `Classical.choice`를 허용공리로 열거하며, 해당 설정의 `enable_nanoda`는 false다. 마지막 값은 추가 커널 옵션의 설정값이지, 기본 Lean 검사가 없다는 뜻이 아니다. 저장소의 `review.status: unchecked` 역시 검토 메타데이터이며 그것만으로 커널 검사가 실패했다고 해석할 수 없다. 이 리뷰는 공개 진술·정의·연결 경로를 읽어 확인했으며, 전체 라이브러리를 깨끗한 환경에서 다시 빌드하거나 Comparator를 독립 실행하지는 않았다. [9,10,11]

<figure><img src="proof_path_ko.svg" alt="자연어 정리에서 형식 진술과 정의를 검토하고 별도 증명을 커널로 검사한 뒤 수학적 이해와 응용을 확인하는 과정"><figcaption>공개 저장소의 구성과 형식 검증의 역할을 재구성한 도식. 이 리뷰에서 전체 Lean 재빌드를 실행했다는 기록이나 증명 발견 과정의 실행 로그가 아니다. [9,10,11]</figcaption></figure>

### 극점인 1에도 함수 값이 있는 이유

구체적인 예를 보자. 수학의 제타함수는 \(s=1\)에서 극점을 가지지만, Mathlib의 `riemannZeta : ℂ → ℂ`는 모든 복소수에 값을 주는 총함수다. 사용한 라이브러리 버전은 그 점에 다음의 특별한 값을 부여한다. \(\gamma\)는 Euler–Mascheroni 상수다. [12]

$$
\texttt{riemannZeta}(1)
=\frac{\gamma-\log(4\pi)}{2}\ne0.
$$

이는 해석적 제타함수의 발산을 없앴다는 뜻이 아니다. 코드의 함수를 전체 입력에 정의하기 위한 관례다. 실제 solution 경로는 \(s=1\)을 별도 분기로 처리하고, 나머지 경우에는 디리클레 \(L\)-함수의 비영점 정리를 적용한다. 따라서 challenge에 \(s\ne1\) 조건이 없다는 이유만으로 잘못된 정리라고 판단하면 안 된다. [12]

종이 위의 정리에서는 1을 제외했고, 코드에서는 1에 값을 정하고 그 경우를 따로 처리했다. 두 진술을 나란히 놓고 조건을 하나씩 지워 보는 것만으로는 찾기 어려운 대응이다.

## 8. AI가 한 일은 공개 기록으로 어디까지 알 수 있을까

OpenAI는 미공개 내부 모델에 약 4,000개의 문제를 제시했다고 밝혔다. 저장소 설명에는 결과 한 건에 든 평균 계산량을 해당 모델의 ChatGPT Pro thinking 약 3시간으로 환산한 수치가 나온다. 같은 문단에 딸린 예외가 여기서 중요하다. **제타함수의 영점 배제 영역을 찾는 연구는 통상적인 고정 절차를 따르지 않았다.** 공개 자료로는 이 증명을 찾는 데 든 총 계산량이나 정확한 모델 버전, 탐색 경로를 알 수 없다. [4]

두 원고는 발표 수치를 읽을 때도 좋은 예다. 같은 문제에 대한 논증이 두 편이면 원고는 두 편이지만, 무엇을 결과 한 건으로 셀지는 따로 정해야 한다. *Quanta*는 10월 6일 발표를 결과 377건과 원고 722편으로 보도했다. 10월 12일(UTC) 저장소에는 원고 719편이 관련 주제 372묶음으로 정리돼 있다. 이력에는 호지 추측 관련 원고 세 편의 철회와 다른 원고의 수정도 나온다. 이 수치들만으로 검증을 마친 정리가 몇 개인지는 알 수 없다. [1,4]

AI 수학의 다른 사례도 작업의 종류를 구분하는 데 도움이 된다. 2024년 공개된 AlphaProof의 IMO 시연은 사람이 형식화한 문제를 입력으로 받아 형식 언어 안에서 탐색·검증하는 과정을 설명한다. 그 조건과 미공개 모델의 연구문제 탐색은 서로 다르다. 어느 한쪽의 성공률이나 소요시간을 다른 쪽의 재현 성능으로 옮길 수 없다. [13]

이 사례에서 특히 값진 작업은 두 원고의 논증이 어디까지 함께 가는지 밝히는 일이라고 본다. 11/12까지만 필요하다면 짧은 원고의 평균제곱 추정에 집중할 수 있다. 7/8에 의존하는 오차식을 쓰려는 연구자에게는 긴 원고의 2부가 결정적이다. [2,3,8]

## 9. 소수 판정과 암호 응용은 어떤 조건을 더 요구할까

소수 분포, 소수 판정, 인수분해는 서로 다른 문제다. \(x\) 부근에 소수가 얼마나 있는지는 분포의 질문이다. 주어진 정수가 소수인지 결정하는 것은 판정의 질문이다. 주어진 합성수의 소인수를 출력하는 것은 인수분해다. 분포를 더 잘 통제하는 정리만으로 마지막 문제를 푸는 알고리즘이 주어지는 것은 아니다.

밀러는 1976년 소수 판정의 실행시간을 분석할 때 확장 리만가설(ERH)을 가정했다. [14] 10월 5일 원고는 이보다 약한 11/12 경계로도 밀러 판정법의 결정적 다항시간 구현이 가능하다고 서론에 적었다. [3] 한편 아그라왈, 카얄, 삭세나는 이미 2004년 논문에서 이런 가정 없이도 소수를 결정적 다항시간에 판정할 수 있음을 보였다. [15]

이런 실행시간 분석은 주어진 수가 소수인지 판정하는 문제를 다룬다. 검토한 자료에는 RSA에 쓰이는 크기의 합성수를 실제로 인수분해해 성능을 비교한 실험이 없다.

## 10. 다른 연구자가 논증을 이어 쓰려면

| 먼저 확인할 대상 | 확인할 질문 | 이번 사례에서의 예 |
|---|---|---|
| 정리의 정확한 범위 | 어떤 함수·변수·경계·예외를 다루는가? | 7/8과 11/12, 주특성의 극점, 지정한 헤케 함수족 |
| 원고의 논리 | 어느 보조정리가 새롭고 어떤 선행 결과를 쓰는가? | 뫼비우스 평균제곱, 세타 변환, 조건부 결과와 무조건부 도구의 구분 |
| 형식 진술과 정의 | 논문이 말하는 대상과 코드가 같은가? | `riemannZeta`의 총함수 관례와 1에서의 분기 |
| 검증 실행 기록 | 어떤 판본에서 어디까지 직접 확인했는가? | 공개 진술·정의와 Comparator 설정 대조. Lean 재빌드와 Comparator 독립 실행은 하지 않음 |
| 응용으로의 이전 | 상수·효과성·변수 범위·알고리즘 비용이 확보됐는가? | 명시적 \(\psi\) 상계와 산술진행의 절대오차 |

논문과 코드를 보관할 때도 이 차이가 남아야 한다. 예컨대 대상 정리와 라이브러리 판본, 검증 명령을 기록해 두면 다음 연구자는 어디서 시작할지 안다. 실제로 실행했다면 그 결과까지 남겨야 다음 사람이 같은 검사를 재현할 수 있다.

처음에 물었던 소수 개수의 오차로 돌아가면, 두 원고가 주는 답에서 가장 중요한 말은 **어느 높이에서나**다. 제타함수의 영점이 실수부 1에서 일정한 거리만큼 떨어져 있으면 소수 개수의 오차를 제한하는 x의 지수를 1 아래로 고정할 수 있다. 나머지별로 셀 때는 관련 \(L\)-함수들에 같은 조건이 필요하다. 2026년 10월 20일 현재, 이 주장을 다른 계산에 가져다 쓸 때 어느 경계가 필요한지, 그 경계를 뒷받침하는 논증은 어디까지 확인했는지를 함께 밝히는 것이 AI가 제시한 증명을 읽는 출발점이라고 본다.

## 참고문헌과 원문

1. K. Kakaes, [AI proved the quasi-Riemann hypothesis. What happens now?](https://www.quantamagazine.org/ai-proved-the-quasi-riemann-hypothesis-what-happens-now-20261019/), Quanta Magazine (19 October 2026).
2. OpenAI, [The quasi-Riemann hypothesis: A zero-free half-plane Re(s) > 7/8](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-September-30-2026/paper.pdf), OpenAI Math Release preprint, 30 September 2026, Theorems 1.1 and 3.1, commit 1581d4c.
3. OpenAI, [The quasi-Riemann hypothesis](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-October-5-2026/paper2.pdf), OpenAI Math Release preprint, 5 October 2026, Theorem 1.1, Corollary 1.2 and Secs. 2–3, [commit 1581d4c](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-October-5-2026/README.md).
4. OpenAI, [Sharing AI progress in mathematics](https://openai.com/index/sharing-ai-progress-in-mathematics/) (6 October 2026, updated 15 October 2026). OpenAI, [openai/math](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/README.md) and [revision history](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/history.md), commit 1581d4c.
5. E. Bombieri, [Problems of the Millennium: The Riemann hypothesis](https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf), Clay Mathematics Institute, pp. 1–4, 8.
6. A. V. Sutherland, Number Theory I, MIT 18.785 (Fall 2019), [Problem Set 8, Problems 0(b) and 1(e)–(f)](https://math.mit.edu/classes/18.785/2019fa/ProblemSet8.pdf), [Lecture 17](https://math.mit.edu/classes/18.785/2019fa/LectureNotes17.pdf) and [Lecture 18](https://math.mit.edu/classes/18.785/2019fa/LectureNotes18.pdf).
7. A. Dunn and M. Radziwiłł, Bias in cubic Gauss sums: Patterson’s conjecture, [Ann. Math. **200**, 967 (2024)](https://doi.org/10.4007/annals.2024.200.3.3).
8. A. Fiori and M. Jaskari, Explicit bounds for the prime number theorem, [arXiv:2609.23222v2](https://arxiv.org/html/2609.23222v2) (8 October 2026), Theorem 1.4 and p. 5.
9. OpenAI, [The quasi-Riemann hypothesis](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/docs/003.md), family 003, [challenge](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/QuasiRiemannHypothesis.lean), [configuration](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/QuasiRiemannHypothesis.json) and [formalization catalogue](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/formalization.yaml), openai/math, commit 1581d4c.
10. J. Avigad, L. de Moura, S. Kong, and S. Ullrich, Theorem Proving in Lean 4, [Axioms and Computation](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/).
11. Lean FRO, [Comparator](https://github.com/leanprover/comparator). OpenAI, [ComparatorChallenges](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/README.md), openai/math, commit 1581d4c.
12. The Mathlib Community, [ZetaAsymp.lean](https://github.com/leanprover-community/mathlib4/blob/d13f23b723b8a846827a245b89c10fc7d3f11612/Mathlib/NumberTheory/Harmonic/ZetaAsymp.lean#L419), mathlib4, commit d13f23b. OpenAI, [Dirichlet.lean](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/OAI/NumberTheory/DirichletL/Hecke/Dirichlet.lean#L171), openai/math, commit 1581d4c.
13. AlphaProof and AlphaGeometry teams, [AI achieves silver-medal standard solving International Mathematical Olympiad problems](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/), Google DeepMind (25 July 2024).
14. G. L. Miller, [Riemann’s hypothesis and tests for primality](https://www.cs.cmu.edu/~glmiller/Publications/Papers/Mi76.pdf), [J. Comput. Syst. Sci. **13**, 300 (1976)](https://doi.org/10.1016/S0022-0000%2876%2980043-8).
15. M. Agrawal, N. Kayal, and N. Saxena, [PRIMES is in P](https://annals.math.princeton.edu/2004/160-2/p12), [Ann. Math. **160**, 781 (2004)](https://doi.org/10.4007/annals.2004.160.781).

<p class="downloads"><a href="review_ko.pdf">한국어 PDF</a> · <a href="en/index.html">English review</a> · <a href="en/review_en.pdf">English PDF</a></p>
