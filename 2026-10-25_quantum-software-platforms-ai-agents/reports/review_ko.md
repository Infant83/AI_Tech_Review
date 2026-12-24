# 양자 소프트웨어의 두 경쟁 경로: 회로 합성, AI 에이전트와 생태계의 주도권

<p class="dek">어느 후보를 찾을지 정하는 일부터 회로를 장치에 맞추는 일까지, Classiq와 Qiskit·CUDA-Q는 설계자에게 어떤 선택을 남길까?</p>

<p class="kicker">TECH REVIEW · 2026년 10월 25일 · 양자 프로그래밍·컴파일러·AI 에이전트</p>

<figure class="hero"><img src="hero.webp" alt="하나의 직조틀 위에서 전체 무늬 견본과 여러 실을 담은 북이 같은 날실과 이어지는 개념 장면"><figcaption>전체 무늬를 지정하는 견본과 여러 실을 조합하는 북은 고수준 합성과 도구 오케스트레이션을, 공통 날실은 실행·검증의 제약을 상징한다. 서로 다른 설계 행위가 같은 기반에서 만나는 장면이며 두 회사의 승패를 표시하지 않는다. 실제 양자 장치·회로·성능 데이터가 아닌 AI 생성 개념 일러스트.</figcaption></figure>

## 1. 기계가 정확하게 풀어 준, 잘못된 질문

여덟 개의 후보에서 정답 하나를 찾는 양자 프로그램을 만든다고 생각해 보자. 정답의 이름은 세 비트로 쓴 `101`이다. AI에게 프로그램 작성을 맡겼는데, 만들어진 회로는 `111`을 정답으로 표시한다. 문법은 맞고, 양자역학이 허용하는 연산이며, 계산도 정상적으로 끝난다. 좋은 기계일수록 엉뚱한 후보를 더 충실하게 찾아줄 수 있다.

회로를 검사하는 사람에게 “어느 후보를 표시하라는 지시를 받았나”라고 물어보자. 그에게도 AI가 작성한 명세만 건넸다면, 회로가 `111`을 정확히 표시한다는 검사 결과가 돌아올 것이다. 설계와 검사를 둘 다 자동화해도 처음의 실수는 이렇게 살아남는다.

Classiq에서는 함수와 양자 변수, 쓸 수 있는 자원을 모델에 적고 합성기에 회로 구현을 맡길 수 있다. Qiskit과 CUDA-Q를 쓰는 개발자는 알고리즘을 구성하는 연산과 컴파일·실행 도구를 골라 연결할 수 있다. 에이전트가 앞에서 요청을 받는다면 어느 쪽을 쓰든 사용자가 직접 써야 할 코드는 줄어들 수 있다. [1–5]

우리가 양자 소프트웨어의 경쟁에서 주목하는 것은 <strong>믿을 만한 답 하나를 얻는 데 드는 총비용</strong>이다. 회로를 고르느라 들인 시간도, 엉뚱한 답을 찾아내고 고친 시간도 여기에 들어간다. 2026년 10월 25일 초판의 논문과 공개 코드, 당시의 제품 문서를 기준으로 두 접근이 각각 어느 수고를 덜어 주는지 살펴보자.

## 2. “무엇을 계산할까”를 얼마나 오래 남겨 두는가

일반 프로그램에서 두 수를 더하는 표현은 짧다. 양자 프로그램에서는 그 수를 몇 큐비트로 나타낼지, 부호와 소수 자릿수는 무엇인지, 결과를 새 공간에 쓸지, 중간 계산에 쓴 공간은 어떻게 돌려놓을지가 함께 따라온다. 이 결정은 회로의 크기와 연산 수를 바꾼다.

Classiq의 고수준 양자 모델링 언어 Qmod는 이런 양자 변수와 함수 관계를 모델에 남긴다. Python의 문법을 빌려 작성하는 방식도 있으므로 사용자가 반드시 별도의 텍스트 언어부터 배워야 하는 것은 아니다. 다만 Python 표현을 썼다는 사실과 일반 Python 계산이 양자 상태 위에서 그대로 실행된다는 말은 다르다. 양자 숫자에는 유한한 비트 수와 표현 범위가 있고, 덧셈의 출력 폭이나 넘침의 처리는 프로그램의 의미에 참여한다. [1,2]

덧셈을 마치고도 임시 레지스터에 입력마다 다른 중간값이 남아 있다면 어떻게 될까. 임시 레지스터에 어느 경로를 거쳤는지 흔적이 남으면, 나중에 필요한 간섭이 일어나지 않을 수 있다. 결과는 남기고 중간 계산만 거꾸로 풀어 임시 공간을 처음 상태로 돌리는 절차를 역계산(uncomputation)이라 한다. Qmod는 타입과 데이터 의존성에 관한 규칙을 바탕으로 이 절차를 자동화한다. 덧셈의 출력에 몇 비트가 필요한지는 여전히 모델을 정의할 때 결정할 문제다. [2]

Qiskit도 고수준 정보를 받는다. `HighLevelSynthesis`는 지원하는 추상 연산과 주석이 붙은 연산을 합성 방법으로 내리고, 사용 가능한 보조 큐비트를 합성기에 전달한다. 예를 들어 여러 제어 비트가 모두 1일 때 목표 비트를 뒤집는 MCX 연산은 하나의 고수준 객체로 둘 수 있다. 어느 분해를 쓸지는 보조 공간과 평가 기준에 따라 달라진다. [3]

두 도구로 덧셈을 구현할 때도 설계자가 어느 결정을 언제 내릴지가 다르다. Qmod 모델에는 두 수의 관계를 남겨 두고, Qiskit에서는 회로 안의 특정 연산을 어떤 플러그인으로 분해할지 정할 수 있다.

<figure><img src="program_paths_ko.svg" alt="고수준 함수 모델의 합성과 지원 연산·플러그인의 조합이 각각 구현 선택과 장치별 변환을 거쳐 실행·검증으로 이어지는 도식"><figcaption>공식 문서와 고정 코드에서 확인한 역할을 설명용으로 재구성했다. 에이전트는 두 경로의 도구를 호출할 수 있다. 실제 제품의 모든 내부 단계를 그린 아키텍처도나 성능 비교가 아니며, 전역 최적성·의도 정확성의 보장을 표시하지 않는다. 초판 당시 Classiq의 기본 흐름은 상위 프로그램 합성과 이후 타깃 변환을 구분한다. [2–4]</figcaption></figure>

가령 “이 두 수를 더하라”는 정보와 여유 공간을 함께 알면 여러 덧셈기를 비교할 수 있다. 게이트 순서만 적힌 회로를 넘겨받은 쪽은 어느 부분이 덧셈인지부터 찾아야 할 수도 있다. 회로를 만들어 내는 합성(synthesis)과 장치에 맞게 회로를 바꾸는 트랜스파일(transpilation)에는 모두 구현을 고르는 일이 들어간다.

## 3. 컴파일 검사가 답할 수 있는 질문

도입의 여덟 후보 예제를 조금 더 들여다보자. 세 큐비트의 계산 기저는 `000`부터 `111`까지다. 모든 후보의 진폭을 같게 준비한 뒤, 특정 후보에만 마이너스 부호를 붙이는 위상 오라클을 적용한다. 오라클은 알고리즘이 찾을 조건을 양자 연산으로 구현한 부분이다. [6]

$$
O_f|x\rangle=(-1)^{f(x)}|x\rangle.
$$

여기서 \(x\)는 후보의 세 비트, \(f(x)\)는 조건을 만족하면 1, 아니면 0인 함수다. 위상 오라클은 조건에 맞는 후보의 진폭 부호를 바꾼다. 확률은 진폭 크기의 제곱이므로 이 직후에 비트만 측정하면 여전히 여덟 후보가 각각 1/8이다. 부호를 제대로 바꿨는지는 그 측정 분포만으로 구별되지 않는다.

처음 진폭을 한 단위로 놓고 계산해 보자. 부호를 바꾼 직후에는 일곱 개가 1이고 하나가 −1이다. 평균은 3/4이다. 이 평균에서 −1까지의 거리는 7/4이다. 이 평균을 중심으로 각 진폭을 반사하는 확산 연산을 하면 −1이던 값은 5/2로, 1이던 값은 1/2로 바뀐다. 처음 확률 1/8에 이 배율의 제곱을 곱하면 표시한 후보의 확률은 25/32, 나머지는 각각 1/32다. [6,7]

초판에서는 이 값을 NumPy로 계산한 8차원 상태벡터와 대조했다. 두 오라클 모두 유니터리여서 상태 사이의 내적을 보존한다. 그런데 우리가 찾던 `101`의 확률은 `101`을 표시했을 때 **78.125%**, `111`을 표시했을 때 <strong>3.125%</strong>다. [7]

<figure><img src="oracle_semantics_ko.svg" alt="두 유니터리 오라클이 각각 101과 111을 표시할 때, 오라클 직후 균등 분포와 한 번의 Grover 반복 뒤 달라진 정답 확률을 비교한 교육 계산"><figcaption>리뷰가 독립적으로 실행한 이상적 3큐비트 상태벡터 계산. 기저 순서는 q2 q1 q0이며 의도한 답은 101이다. 오라클의 유니터리성, 확률 정규화와 25/32·1/32 값을 검사했다. Qiskit·Classiq·LLM을 실행한 벤치마크나 실제 QPU 결과가 아니다. [7]</figcaption></figure>

오라클과 확산을 한 번씩 적용한 것이 여기서의 Grover 반복 한 번이다. 두 분포에서 가장 높은 막대는 높이가 같다. 차이는 막대 아래에 적힌 세 글자에 있다. 사용자의 요청을 바탕으로 따로 만든 정답표를 AI가 명세에 적은 조건 \(f\)와 대조하면 오류를 찾을 수 있다. 명세와 회로가 같은 연산을 하는지는 그다음에 물을 수 있고, 장치가 회로를 얼마나 충실히 실행하는지는 다시 별도의 실험으로 확인해야 한다.

Classiq에서도 변수를 직접 해제하는 `free`를 쓸 때 그 변수가 0 상태로 돌아왔는지 확인할 책임은 프로그래머에게 있다. AI 도구인 Quantum Engineering Interface의 사용 지침은 생성한 코드를 검토하고 가능하면 이미 답을 아는 예와 대조하라고 권한다. Qiskit의 `Target`에 기록할 수 있는 정보는 장치의 지원 연산과 연결, 소요 시간과 오류 같은 속성이다. 여기에 정답표까지 들어 있지는 않다. [2,4,8]

## 4. 합성기가 만드는 차이: 공간을 빌려 연산을 줄인다

합성의 강점은 이미 정한 회로를 빠르게 적는 데서 끝나지 않는다. 같은 연산을 구현하는 여러 방식 중 자원 조건에 맞는 것을 고르는 데 있다. 보조 큐비트를 적게 쓰면 중간값을 자주 계산하고 지워야 할 수 있고, 더 많은 공간을 허용하면 다른 연산 구성이 가능해진다. 무엇을 아끼려는지에 따라 좋은 구현의 의미도 달라진다.

핵심 지표인 CX는 제어 X(CNOT) 연산으로, 제어 비트가 1일 때 목표 비트를 뒤집는다. Goldfriend 등의 합성 프리프린트는 구현 선택의 차이를 행렬의 블록 인코딩 사례로 보여 준다. 블록 인코딩은 필요한 행렬을 더 큰 유니터리 연산의 한 부분에 담는 방법이다. Figure 3의 \(N=20\)은 행렬 크기가 \(2^{20}\times2^{20}\)이라는 뜻이며 총 회로 큐비트 수가 아니다. 저자들은 CX 수를 줄이는 목적 아래, 폭 상한 45에서 실제 44큐비트·CX 1,480개, 상한 90에서 실제 47큐비트·CX 842개를 보고했다. 선택된 덧셈기 구현도 달라졌다. [9]

<figure><img src="synthesis_tradeoff_ko.svg" alt="Classiq 0.60.0 합성 논문에서 폭 상한 45와 90이 각각 실제 폭 44와 47, CX 수 1480과 842로 이어진 두 보고 결과"><figcaption>arXiv:2412.07372v2 Figure 3(b,c)의 저자 보고값 재도표. Classiq 0.60.0의 논리 회로 컴파일 결과이며 리뷰의 독립 실행이 아니다. 폭 상한과 실제 사용 큐비트를 구분한다. 두 점은 최적 경계 전체, 최신 제품 순위, 물리 속도나 양자우위를 나타내지 않는다. [7,9]</figcaption></figure>

그림 3(b)에서 합성기가 고른 양자 푸리에 변환(QFT) 덧셈기는 연구진의 구현에서 보조 큐비트를 따로 쓰지 않는다. 상한을 90으로 풀자 (c)에서는 자리올림을 다음 자리로 차례로 전달하는 덧셈기(ripple-carry adder)가 선택됐다. 이 구현은 자리올림에 임시 공간을 쓰는 대신 CX를 줄인다. 두 회로 전체를 비교하면 실제로 늘어난 폭은 3큐비트이고 줄어든 CX는 638개다. 장치에서 얼마나 빨라질지는 연결 구조와 게이트 시간, 잡음에 달려 있다. [9]

초판에서 확인한 Qiskit 2.6.1에도 이런 자원 선택의 일부가 들어 있다. 고정 코드의 MCX 기본 합성은 0 상태인 clean 보조 큐비트와 상태를 모르는 dirty 보조 큐비트의 가용성을 받고, 두 큐비트 연산 수와 T 연산 수 중 어느 기준을 사용하는지에 따라 적용 후보의 순서를 바꾼다. clean 공간은 알려진 0 상태에서 시작하고, dirty 공간은 상태를 몰라도 빌려 쓸 수 있지만 빌리기 전의 원래 상태로 돌려놓아야 한다. T는 상대위상을 π/4 바꾸는 게이트이며, 대표적인 오류정정 방식에서 구현 자원 부담이 큰 연산이다. 어느 수를 줄이는지에 따라 좋은 분해가 달라지는 까닭이다. [3]

Goldfriend 등은 부록 A.8에서 탐색할 후보를 줄이다 보면 최적해를 놓칠 수 있다고 설명한다. 앞의 두 점 사이에 다른 선택지가 얼마나 있는지는 그림 3에서 알 수 없다. 논문의 도구 비교에 쓰인 버전도 Classiq 0.60.0과 Qiskit 1.2.4였다. 10월에 조사한 도구들의 성능을 비교하려면 실험을 새로 설계해야 한다. [9]

버전의 차이는 사용법에도 남는다. 초판 당시 Classiq SDK 1.33.1의 기본 흐름은 합성된 상위 프로그램을 보존하고, 장치별 게이트·연결성 변환을 이후 단계로 분리한다. 기본 내보내기는 추가 변환을 생략하며, 설정을 지정한 내보내기·변환 후 지표 조회·실행에서 타깃 변환을 수행한다. 일반적인 근사 지표와 타깃 변환 뒤 지표도 구분해야 한다. 예전 논문과 오래된 설정 예제를 당시 API로 그대로 옮겨 설명하면 무엇을 최적화했는지가 흐려진다. 비교에는 입력 모델과 컴파일러 버전, 목적함수, 타깃과 탐색 시간을 함께 고정해야 한다. [2,10]

## 5. 에이전트는 무엇을 맡고, 무엇을 맡기나

에이전트에게 “이 회로를 다른 장치에서도 돌려 달라”고 주문해 보자. 어떤 도구를 부를 수 있는지 알아내는 일, 회로를 새 장치의 연결 구조에 맞춰 바꾸는 일, 그 결과를 제출할 권한을 얻는 일은 각각 다른 곳에서 해결한다. [8,11]

| 구성 요소 | 구체적으로 하는 일 | 비교할 때 남겨야 할 질문 |
|---|---|---|
| 모델 컨텍스트 프로토콜(MCP) 서버 | 에이전트에 도구·자료와 호출 형식을 제공 | 실제로 호출하는 합성기·검사기·실행 서비스는 무엇인가? |
| AI skill | 특정 작업의 지침·자료·절차를 에이전트에 제공 | 출시된 작업인가, 앞으로 제공할 계획인가? |
| Qiskit Function | 구조화한 입력을 받아 회로·응용 작업을 수행하는 서비스 | 접근 조건·작업 범위·결과 지표는 무엇인가? |
| 코딩 모델·에이전트 | 코드와 계획을 생성하고 도구를 선택·반복 호출 | 명세·구현·결과의 오류를 무엇으로 찾아내는가? |

2026년 10월 당시 IBM은 Qiskit Functions를 프리뷰로 제공했다. Premium과 Flex 플랜, IBM Quantum Platform API를 경유하는 On-Prem 플랜 사용자가 대상이었다. 공개 SDK를 설치한 사람도 이 서비스를 쓰려면 해당 접근 권한이 필요했다. Qiskit의 AI 트랜스파일러에서 회로 블록을 다시 합성하거나 큐비트를 배치하고 연결 경로를 고르는 일에는 강화학습을 이용하는 패스가 쓰인다. 코드를 쓰는 언어 모델은 이 최적화 도구를 호출할 수 있다. [11,12]

같은 회사의 서비스라도 지원 시기는 달랐다. IBM은 2026년 5월 29일 호스팅 방식의 Qiskit Code Assistant 프리뷰를 종료했다. 10월 문서에는 공개 모델을 로컬에서 쓰는 방법이 남아 있었다. 당시 Qiskit Skills에는 Runtime 코드 이전 작업이 포함됐고, 더 넓은 문제 매핑과 최적화는 로드맵에 있었다. Classiq는 외부 코딩 도구에서 연결할 수 있는 MCP와 스킬을 소개하면서 Quantum Engineering Interface의 베타·구독 조건과 기업용 Quantum Engineer Plugin의 접근 조건을 따로 명시했다. [8,11]

그렇다면 모델이 처음 만든 코드가 검사를 통과하는 경우는 얼마나 될까. Cruz-Benito와 Faro는 Qiskit QuantumKatas에서 26개 범주 350문제를 시뮬레이터로 채점했다. 각 모델에 일곱 가지 프롬프트 설정을 시험하고, 전체 350문제에서 가장 좋은 성적을 낸 설정을 모델별로 골랐다. 이때 논리식을 참으로 만드는 변수의 조합을 Grover 탐색으로 찾는 범주(SolveSATWithGrover)의 첫 시도 통과율은 <strong>34.4%</strong>였다. 표 6의 비율을 16개 모델과 10문제의 조합 160건에 적용하면 55건이 통과한 셈이다. [13]

실패한 코드에 검사 결과를 돌려주면 몇 건을 고칠 수 있을까. 앞에서 본 `111` 회로라면 “유니터리 검사를 통과했다”는 피드백만으로는 고칠 이유조차 찾기 어렵다. 반면 “기대했던 `101`의 확률이 3.125%에 그쳤다”는 기록이 있으면 오라클이 표시한 후보부터 확인할 수 있다. 첫 시도를 채점한 표에서 한 걸음 더 나아가 에이전트를 평가하려면, 어떤 정보를 주었을 때 오류를 고쳤는지와 거기에 든 수고를 함께 기록해야 한다.

## 6. 하드웨어 기업과 손잡는 두 방식은 서로 교차한다

소프트웨어와 하드웨어를 함께 만드는 기업은 장치의 지원 연산과 실행 제약을 도구에 반영할 수 있다. 여러 장치를 연결하는 플랫폼은 다른 기계를 시험하는 비용과 인터페이스의 파편화를 줄이려 한다. 두 방식에는 서로 다른 강점이 있지만 회사들을 두 개의 닫힌 편으로 나누면 실제 연결을 놓친다.

Qiskit은 IBM이 발전시키는 공개 소프트웨어이며, Quantinuum은 자사 장치를 가지면서도 공개 TKET와 다른 인터페이스의 연결을 제공한다. Classiq의 여러 백엔드 지원과 공개 예제는 합성 서비스·SDK 전체의 오픈소스 공개를 뜻하지 않는다. NVIDIA는 여러 QPU를 연결하는 CUDA-Q의 공개 도구와 GPU·실행 기반을 함께 제공한다. **하드웨어를 소유하는지, 소스가 공개됐는지, 여러 장치로 옮길 수 있는지는 세 가지 별개의 속성이다.** [5,10,14–16]

| 접점 | 공식 자료에서 확인한 연결 | 이 연결만으로는 정해지지 않는 것 |
|---|---|---|
| Classiq → 다른 회로 도구 | QASM 등으로 내보내기, 합성된 Classiq 프로그램(`qprog`)을 CUDA-Q 커널로 변환 | 모든 프로그램·기능·장치에서 무수정 실행되는지 |
| Qiskit → Quantinuum | TKET 회로로 변환해 Nexus를 통해 장치에 제출하는 경로 | pytket에서 가능한 모든 장치 기능을 Qiskit에서도 쓰는지 |
| NVIDIA CUDA-Q | Python·C++의 하이브리드 프로그램, 여러 QPU·CPU/GPU 시뮬레이션과 실행 기반 | QPU 중립성이 GPU 환경과 실행 의존성까지 없애는지 |
| Amazon Braket | 여러 하드웨어와 시뮬레이터에 접근하는 클라우드 접점 [17] | 각 장치의 기능·가격·대기·정확도가 같아지는지 |
| Azure Quantum·QIR | 제공자별 실행 환경, 언어와 타깃 사이의 공통 중간 표현 [18] | 같은 표현을 받아들이는 모든 타깃이 같은 기능·성능을 내는지 |

Classiq와 CUDA-Q를 잇는 함수 `qprog_to_cudaq_kernel`이 받는 것은 합성된 프로그램이다. 이 경로에선 Classiq가 이미 덧셈기 같은 구현을 고른 뒤 CUDA-Q가 실행을 맡을 수 있다. 한편 Quantinuum의 예제에서는 Qiskit 회로를 TKET 회로로 바꿔 Nexus를 통해 제출한다. Quantinuum은 이 경로에서 쓸 수 있는 기능이 pytket으로 접근할 때와 다를 수 있다고 설명한다. [5,15]

QIR처럼 공통 중간 표현을 만드는 노력은 새 언어와 새 하드웨어 사이에 매번 독립적인 번역기를 만드는 중복을 줄인다. 그 아래에는 여전히 지원 연산, 제어 흐름, 배치·라우팅, 오류정정·실행 체계가 있다. 같은 고수준 의미를 보존하는 이동과, 같은 자원·물리 성능을 유지하는 이동은 각각 시험해야 한다. 파트너 로고의 수는 연결의 범위를 보여 줄 수 있어도 성능이나 지속적인 사용량을 대신 측정하지는 못한다. [16–18]

## 7. 쉬운 우회로는 기술을 없앨까, 기술의 위치를 바꿀까

새 도구의 학습 비용이 높으면 개발자는 익숙한 Python과 기존 라이브러리를 조합하는 길을 택할 수 있다. 에이전트가 그 조합을 대신하면 우회로를 만드는 비용도 낮아진다. 이것은 전문 합성 플랫폼이 설명해야 할 경쟁 압력이다. 어떤 모델을 쓰든 같은 결과를 더 적은 수고로 얻는 도구가 있다면 사용자는 그것을 선택할 이유가 있다.

동시에 에이전트는 Qmod 학습의 부담도 줄일 수 있다. 사용자가 자연어로 요청하면 에이전트가 모델을 만들어 전문 합성기를 호출하는 구성이 가능하다. 사용자와 만나는 인터페이스를 에이전트가 맡고, 전문 엔진이 그 뒤에서 회로 구현을 고르는 것이다. 그 엔진이 만드는 회로의 품질과 계산 비용은 전문 합성기를 선택할 구체적인 기준이 된다.

가령 실험실에서 쓰던 코드를 다른 플랫폼으로 옮긴다고 하자. 에이전트가 새 문법으로 코드를 옮겨 주더라도, 몇 달 전 발견한 오류를 잡아내는 테스트와 그때의 입력까지 옮겨야 다음 버전에서 같은 문제가 되풀이되는지 알 수 있다. 이 비용은 새 프로그램을 처음부터 짜 보는 시연에는 잘 드러나지 않는다.

기존 생태계에 쌓인 코드와 검증 자료는 새 기술보다 덜 화려하지만 옮기기 어렵다. 문법을 익히는 비용이 낮아질수록, 오히려 오래 쓰면서 얻은 검증 자료를 어느 도구에서 계속 활용할 수 있는지가 더 중요해질 수 있다.

## 8. 세 가지 전망을 구별할 관측

우리는 앞으로의 양자 소프트웨어에서 에이전트가 작업의 입구를 맡고, 전문 합성기와 실행 플랫폼이 그 뒤에서 결합하는 혼합형 구조에 더 무게를 둔다. 아래 세 경로는 각 역할이 어떤 조건에서 힘을 얻고, 어떤 결과로 경쟁력을 평가받을지를 정리한다.

| 조건부 전망 | 어떤 조건에서 힘을 얻나 | 무엇을 보면 판단이 바뀌나 |
|---|---|---|
| 공개 도구와 에이전트의 조합이 기본 작업 환경으로 확산 | 자주 쓰는 함수·검사·타깃 변환이 충분하고 연결·유지 비용이 낮음 | 전문가 개입 시간, 성공한 과제의 총비용, 새 타깃으로 옮기는 수정량 |
| 전문 합성기가 에이전트 뒤의 핵심 도구로 남음 | 큰 산술·오라클·자원 재사용에서 충분한 고전적 탐색 비용을 들이고도 경쟁력 있는 회로를 만듦 | 현행 버전·같은 정밀도·같은 컴파일 시간의 비교, 폭·연산 수의 교환과 그 재현성 |
| 하드웨어와 실행 기반의 통합이 더 큰 가치를 가짐 | 실제 장치의 제어·실시간 피드백·오류정정과 응용이 강하게 결합 | 실행 지연과 데이터 이동, 오류정정 비용, 실제 결과의 정확도·재시도·가동 조건 |

Classiq–CUDA-Q와 Qiskit–TKET는 서로 다른 역할이 이미 연결된 사례다. 양쪽 모두 에이전트가 호출할 수 있는 기능도 확장하고 있다. 이런 연결은 범용 에이전트가 작업의 입구를 맡고, 전문 합성기는 회로 구현을, 실행 플랫폼은 자원 접근과 운영을 담당하는 구성과 잘 맞는다. 이 경우 사용자에게 보이는 브랜드와 실제 계산 비용을 낮추는 기술의 제공자가 달라질 수 있다. 공개 도구의 조합이 같은 예산에서 전문 합성기의 성과를 반복해서 따라잡는다면, 그 전문 계층의 차별성은 줄어들 것이다.

가까운 단계에서는 문서 탐색과 코드 작성의 자동화가 빠르게 퍼질 수 있다. 이때 자연어 인터페이스만의 차이는 줄어들고, 지원하는 기능과 실패를 수정하는 절차가 더 드러날 것이다. 더 큰 양자 알고리즘에서는 산술·상태 준비·오라클의 비용이 전문 합성의 필요를 키울 수 있다. 동시에 기존 SDK의 고수준 함수와 합성 플러그인도 발전하므로 어느 회사의 독점 영역이라고 미리 정할 수 없다.

내결함성 계산에서는 다음 연산을 시작하기까지 걸리는 시간에도 주목해야 한다. 예를 들어 매직상태와 양자 순간이동을 이용해 T 게이트를 구현할 때는 측정 결과에 따라 S 게이트로 보정할지 결정해야 한다. 고전 디코더가 오류 정보를 해석해야 그 결정을 믿을 수 있으므로, 해독이 늦어지면 다음 비클리퍼드 연산이 기다려야 할 수 있다. 매직상태의 공급 속도와 디코더의 응답 시간은 논리 큐비트 수나 CX 수만으로 알 수 없다. [19]

이런 제약은 에이전트와 실행 도구의 역할을 가르는 기준이기도 하다. CUDA-Q로 고전 계산과 양자 계산을 연결하거나 Classiq로 오류정정 자원을 추정하는 단계와, 장치가 정해진 시간 안에 측정값을 해독하고 제어에 반영하는 단계에는 서로 다른 검증이 필요하다. [5,14,18,19]

## 9. 다음 비교는 “성공한 계산 하나”를 끝까지 세어야 한다

더 설득력 있는 비교는 같은 문제 정의와 오라클, 수치 정밀도와 허용 오차에서 시작한다. 각 도구의 현행 버전과 사용할 수 있는 함수·플러그인, 타깃의 연산·연결 조건을 기록한 뒤, 설계와 컴파일에 쓸 시간을 맞춘다. 합성기가 더 오래 탐색해서 얻은 회로와 에이전트가 한 번에 만든 회로를 같은 비용이라고 세어서는 안 된다.

그다음 프로그램이 의도한 조건을 구현하는지 작은 정답 사례와 동등성·상태 검사로 확인한다. 논리 회로 지표와 장치별 변환 뒤의 지표를 구분하고, 실제 장치에서는 샷 수·오류 완화·재시도·대기·데이터 이동을 함께 기록한다. 성능의 평균뿐 아니라 실패한 과제와 사람이 고친 시간도 남겨야 한다. 모든 검사를 큰 문제에서 쉽게 수행할 수 있다는 뜻은 아니다. 어떤 부분을 정확히 확인했고 어떤 부분을 표본·모형으로 추정했는지를 공개해야 한다.

우리라면 같은 예산으로 검사를 통과한 과제가 몇 개인지부터 세겠다. 총비용을 그 수로 나누되, 실패한 시도에 들어간 비용도 분자에 남긴다. 통과한 과제가 하나도 없다면 그 사실과 소진한 예산을 그대로 적는다. 다음 버전이나 다른 장치에서도 같은 과제를 돌려 보면 처음에 만들어 둔 검사가 얼마나 오래 쓸모를 갖는지 알 수 있다.

`111`을 충실히 찾는 회로를 유료 장치에서 실행하면 계산 시간과 사용료가 든다. `101`을 찾는 일이 목적이었다면 그 비용은 남고, 성공 건수는 늘지 않는다. 앞서 별도로 살펴본 블록 인코딩 회로에서 CX 638개를 줄이면 장치 사용료가 얼마나 달라질까. 에이전트가 명세의 오류를 먼저 발견한다면 재실행을 몇 번 피할 수 있을까. 두 경우 모두 설계에서 검증까지 과제 하나를 끝까지 추적해야 답할 수 있다.

## 참고문헌

1. M. Vax, P. Emanuel, E. Cornfeld, I. Reichental, O. Opher, O. Roth, T. Michaeli, L. Preminger, L. Gazit, A. Naveh, and Y. Naveh, [Qmod: Expressive high-level quantum programming](https://doi.org/10.1109/QSW67625.2025.00026), in *2025 IEEE International Conference on Quantum Software (QSW)* (IEEE, 2025), pp. 141–150.
2. Classiq, [Qmod - the quantum modeling language](https://docs.classiq.io/qmod-reference) (accessed 26 October 2026); Classiq, [Quantum numbers and arithmetics](https://docs.classiq.io/user-guide/modeling/quantum-numbers-arithmetics) (accessed 26 October 2026); Classiq, [Uncomputation](https://docs.classiq.io/qmod-reference/language-reference/uncomputation) (accessed 26 October 2026); Classiq, [Quantum variables](https://docs.classiq.io/qmod-reference/language-reference/quantum-variables) (accessed 26 October 2026); Classiq, [Quantum program synthesis](https://docs.classiq.io/user-guide/synthesis) (accessed 26 October 2026); Classiq, [Quantum program transpilation](https://docs.classiq.io/user-guide/synthesis/quantum-program-transpilation) (accessed 26 October 2026).
3. A. Javadi-Abhari, M. Treinish, K. Krsulich, C. J. Wood, J. Lishman, J. Gacon, S. Martiel, P. D. Nation, L. S. Bishop, A. W. Cross, B. R. Johnson, and J. M. Gambetta, Quantum computing with Qiskit, [arXiv:2405.08810v3](https://arxiv.org/abs/2405.08810v3); Qiskit, version 2.6.1, GitHub (2026), commit [2c4e509](https://github.com/Qiskit/qiskit/tree/2c4e5090d4eed225c8aab14e015864b0f8e26139); Qiskit, [hls_plugins.py](https://github.com/Qiskit/qiskit/blob/2c4e5090d4eed225c8aab14e015864b0f8e26139/qiskit/transpiler/passes/synthesis/hls_plugins.py) (2026); Qiskit, [high_level_synthesis.py](https://github.com/Qiskit/qiskit/blob/2c4e5090d4eed225c8aab14e015864b0f8e26139/qiskit/transpiler/passes/synthesis/high_level_synthesis.py) (2026); IBM Quantum, [Circuit synthesis](https://quantum.cloud.ibm.com/docs/en/api/qiskit/synthesis) (accessed 26 October 2026); IBM Quantum, [TGate](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.TGate) (accessed 26 October 2026).
4. IBM Quantum, [Target](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.transpiler.Target) (accessed 26 October 2026); IBM Quantum, [Transpiler](https://quantum.cloud.ibm.com/docs/en/api/qiskit/transpiler) (accessed 26 October 2026).
5. Classiq, [CUDA-Q integration](https://docs.classiq.io/user-guide/execution/cudaq_integration) (accessed 26 October 2026); Classiq, [Synthesis](https://docs.classiq.io/sdk-reference/synthesis#export) (accessed 26 October 2026); Classiq, [Supported cloud providers](https://docs.classiq.io/user-guide/execution/cloud-providers) (accessed 26 October 2026).
6. L. K. Grover, [A fast quantum mechanical algorithm for database search](https://doi.org/10.1145/237814.237866), in *Proceedings of the Twenty-Eighth Annual ACM Symposium on Theory of Computing* (ACM, 1996), pp. 212–219.
7. AI Tech Review, AI_Tech_Review, GitHub (2026), commit [d208e87](https://github.com/Infant83/AI_Tech_Review/tree/d208e87569d8fd6bbf79aef9a7e80192a04a8f5a/2026-10-25_quantum-software-platforms-ai-agents/artifacts).
8. Classiq, [Quantum Engineering Interface](https://docs.classiq.io/user-guide/ai/quantum-engineering-interface) (accessed 26 October 2026); Classiq, [Quantum Engineer Plugin](https://docs.classiq.io/user-guide/ai/quantum-engineer-plugin) (accessed 26 October 2026); Classiq, [AI Agent in Studio](https://docs.classiq.io/user-guide/ai/studio-agent) (accessed 26 October 2026); Classiq, [Limitations and Troubleshooting](https://docs.classiq.io/user-guide/ai/quantum-engineering-interface/limitations) (accessed 25 December 2026).
9. T. Goldfriend *et al.*, Design and synthesis of scalable quantum programs, [arXiv:2412.07372v2](https://arxiv.org/abs/2412.07372v2).
10. Classiq Technologies, [classiq](https://pypi.org/project/classiq/1.33.1/), version 1.33.1 (2026); Classiq, Classiq: End to end platform for developing quantum software, GitHub (2026), commit [2bfd835](https://github.com/Classiq/classiq-library/tree/2bfd835e73b6882fcc515a725098b04766c238e7); Classiq, [LICENSE.txt](https://github.com/Classiq/classiq-library/blob/2bfd835e73b6882fcc515a725098b04766c238e7/LICENSE.txt) (2026); Classiq, [Changelog](https://docs.classiq.io/release-notes) (accessed 26 October 2026); Classiq, [Quantum program constraints](https://docs.classiq.io/user-guide/synthesis/constraints) (accessed 26 October 2026).
11. Qiskit, Qiskit MCP servers, GitHub (2026), commit [b763581](https://github.com/Qiskit/mcp-servers/tree/b763581b5a2958a172092c02cc6ac32bcbd46be9); Qiskit, Qiskit AI skills, GitHub (2026), commit [a5499c7](https://github.com/Qiskit/skills/tree/a5499c7c24f51633cbd0a5e7ea5902841e5b983e); IBM Quantum, [Introduction to Qiskit Functions](https://github.com/Qiskit/documentation/blob/371faa809c44afa339ba8b98b41283de01d651b2/docs/guides/functions.mdx), commit 371faa8 (2026); IBM Quantum, [Qiskit Code Assistant](https://github.com/Qiskit/documentation/blob/371faa809c44afa339ba8b98b41283de01d651b2/docs/guides/qiskit-code-assistant.mdx), commit 371faa8 (2026); IBM Quantum, [IBM Quantum Compute Service changelog](https://quantum.cloud.ibm.com/docs/en/guides/changelog-quantum-compute-service) (accessed 26 October 2026).
12. D. Kremer, V. Villar, H. Paik, I. Duran, I. Faro, and J. Cruz-Benito, Practical and efficient quantum circuit synthesis and transpiling with reinforcement learning, [arXiv:2405.13196v2](https://arxiv.org/abs/2405.13196v2); IBM Quantum, [AI-powered transpiler passes](https://quantum.cloud.ibm.com/docs/en/guides/ai-transpiler-passes) (accessed 26 October 2026); Qiskit, qiskit_ibm_transpiler, GitHub (2026), commit [3aa0a92](https://github.com/Qiskit/qiskit-ibm-transpiler/tree/3aa0a9245ecce9184d9ecb850eb763e8af2f7a6a).
13. J. Cruz-Benito and I. Faro, Qiskit QuantumKatas: Adapting Microsoft’s quantum computing exercises for LLM evaluation, [arXiv:2605.27210v1](https://arxiv.org/abs/2605.27210v1); Quantum Katas Benchmark, GitHub (2026), commit [f930496](https://github.com/qiskit-community/Qiskit-QuantumKatas/tree/f93049650950bab00a8a1681f304a38fb0c02ad3).
14. The CUDA-Q development team, CUDA-Q, GitHub (2026), commit [de8b705](https://github.com/NVIDIA/cuda-quantum/tree/de8b70540bf0c9f2822a63b06b682ad0caf5ef5d); NVIDIA, [CUDA-Q](https://nvidia.github.io/cuda-quantum/latest/index.html) (accessed 26 October 2026).
15. Quantinuum, [Using Qiskit with Quantinuum devices](https://docs.quantinuum.com/systems/trainings/alternate_pathways/qiskit_h2.html) (accessed 26 October 2026).
16. S. Sivarajah, S. Dilkes, A. Cowtan, W. Simmons, A. Edgington, and R. Duncan, t|ket⟩: A retargetable compiler for NISQ devices, [Quantum Sci. Technol. **6**, 014003 (2021)](https://doi.org/10.1088/2058-9565/ab8e92); Quantinuum, tket, GitHub (2026), commit [4a554cb](https://github.com/Quantinuum/tket/tree/4a554cbc2699de2f95da18eb3c30ff0961bcc536); Quantinuum, [What is tket?](https://docs.quantinuum.com/tket/user-guide/manual/manual_intro.html) (accessed 26 October 2026).
17. Amazon Web Services, [What is Amazon Braket?](https://docs.aws.amazon.com/braket/latest/developerguide/what-is-braket.html) (accessed 26 October 2026).
18. Microsoft, [Quantum computing providers on Azure Quantum](https://learn.microsoft.com/en-us/azure/quantum/qc-target-list) (accessed 26 October 2026); Microsoft, [Quantum intermediate representation](https://learn.microsoft.com/en-us/azure/quantum/concepts-qir) (accessed 26 October 2026); Classiq, [Fault-tolerance engine](https://docs.classiq.io/user-guide/error-correction) (accessed 26 October 2026).
19. L. Skoric, D. E. Browne, K. M. Barnes, N. I. Gillespie, and E. T. Campbell, Parallel window decoding enables scalable fault tolerant quantum computation, [Nat. Commun. **14**, 7040 (2023)](https://doi.org/10.1038/s41467-023-42482-1).
