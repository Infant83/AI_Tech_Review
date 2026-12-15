---
title: "생성형 AI를 통한 양자회로 설계와 최적화"
subtitle: "회로 생성 연구와 기업별 기술 자산을 비교하고 범용 에이전트 시대의 플랫폼 경쟁력을 전망합니다"
type: research review
author: "Agentic Tech Review Letters"
date created: 2026-10-19
date modified: 2026-12-16
issue date: 2026-10-19
status: published
language: ko
canonical url: "https://infant83.io/AI_Tech_Review/reviews/2026-10-19_generative-ai-quantum-circuit-design/"
alternate ko url: "https://infant83.io/AI_Tech_Review/reviews/2026-10-19_generative-ai-quantum-circuit-design/"
social image url: "https://infant83.io/AI_Tech_Review/reviews/2026-10-19_generative-ai-quantum-circuit-design/circuit_design_researcher_agent_hero_v4.webp"
evidence cutoff: "2026-10-19"
writing assistance: "OpenAI Codex"
editorial harness: "AI Tech Review Writing Harness"
tags:
  - quantum-circuit-synthesis
  - generative-ai
  - circuit-optimization
  - Classiq
  - reinforcement-learning
  - quantum-chemistry
---

# 생성형 AI를 통한 양자회로 설계와 최적화

입력 <i>x</i>가 주어졌을 때 가우스 함수 <i>e</i><sup>−<i>x</i>²</sup>의 값을 구하라고 하면 먼저 <i>x</i>를 제곱하는 게 자연스럽습니다. 그런데 Gu 등이 언어모델로 찾아낸 양자회로에는 그 제곱값을 따로 구해 두는 단계가 없습니다. 입력값이 어느 구간에 속하는지에 따라 계산을 달리하고, 함수값이 허용 오차보다 작은 구간에서는 아예 0을 답으로 씁니다. 이렇게 계산 순서와 중간값을 저장하는 방법을 바꾸자, 한꺼번에 필요한 논리 큐비트가 362개에서 139개로 줄었습니다.<span class="citation">[<a href="#ref-1">1</a>]</span>

<figure class="article-hero-figure">
<img src="../artifacts/circuit_design_researcher_agent_hero_v4.webp" width="1600" height="900" alt="편한 복장의 계산과학·물리 연구원이 AI 에이전트와 회로 설계를 검토하고, 후보 생성·검증·수정이 이어지는 일러스트" decoding="async">
<figcaption>그림 1. 계산과학·물리 연구원이 계산 목표와 자원 제약을 전달하고 회로 제안을 검토합니다. AI 에이전트는 후보를 작성하고 별도 도구의 검증·평가 결과를 받아 수정을 반복합니다.</figcaption>
</figure>

<small>AI로 제작한 개념 일러스트이며 실제 제품 화면·장치·실험 결과를 나타내지 않습니다.</small>

이 회로를 채택하려면 먼저 어느 범위의 입력에서 얼마만큼의 오차를 허용할지 정해야 합니다. 오차를 더 줄여야 한다면 0으로 처리했던 구간에서도 계산이 필요할 수 있습니다. 그래서 저는 회로를 줄였다는 말을 들으면 **그때 어떤 조건을 지켰는지**부터 봅니다.

분자의 바닥상태를 준비하는 연구자는 회로가 만들어 낸 상태의 에너지를 봅니다. 개발 도구를 고르는 연구자는 정확도가 같은 회로를 얻기까지 걸린 시간과 비용도 따집니다. 생성형 AI가 바꾼 설계 과정부터 살펴보고, 그 과정에서 전문 합성 도구에 비용을 지불할 만한 일은 무엇인지 생각해 보겠습니다.

## 1 양자회로 생성과 최적화의 범위

회로 설계자가 “두 수를 더하라”고 지시하면 덧셈을 어떤 게이트로 구현할지, 자리올림을 어디에 저장할지, 장치에서 서로 떨어진 큐비트를 어떻게 연결할지 결정해야 합니다. 이런 결정을 프로그램이 내릴 수 있도록 하는 것이 **양자 소프트웨어 설계 자동화**입니다.

이 글에서는 고전 컴퓨터에서 작동하는 AI가 양자 프로그램이나 회로를 설계하는 연구를 다룹니다. 양자회로로 이미지나 데이터를 생성하는 연구와는 AI와 양자회로가 맡는 역할이 다릅니다.

설계의 어느 단계에서 도움을 받느냐에 따라 성공의 기준도 달라집니다.

| 작업 | 입력과 산출물 | 성공을 판단할 기준 |
|---|---|---|
| 양자 코드 작성 | 자연어 요구 → Qmod·Qiskit·OpenQASM 프로그램 | 실행 가능한 문법, 요구한 계산의 구현 |
| 기능 및 유니터리 합성 | 함수·목표 연산 → 게이트열 | 같은 연산 또는 명시한 근사 오차 |
| 응용별 상태 준비 | 분자 Hamiltonian·최적화 문제 → 회로와 파라미터 | 에너지·해의 품질·상태 정확도 |
| 기존 회로 최적화 | 회로 → 더 적은 자원의 등가 회로 | 의미 보존과 비용 감소 |
| 장치별 컴파일 | 논리회로 → 연결망·네이티브 게이트에 맞는 회로 | 라우팅·오류·실행시간·장치 제약 |

자기회귀 방식의 대규모 언어모델(LLM)은 앞서 쓴 코드에 이어질 내용을 예측합니다. 확산모델은 잡음을 단계적으로 걷어 내면서 회로를 만듭니다. 강화학습으로는 어느 부분을 어떻게 고치면 보상이 커지는지 학습할 수 있습니다. 한 도구에 이들 방법과 기존의 수학적 분해·규칙 기반 최적화가 함께 쓰이기도 합니다. 어느 단계 덕분에 비용을 아꼈는지 알려면 이들이 맡은 일을 나눠 봐야 합니다.

## 2 Classiq의 합성 엔진과 생성형 AI

Classiq의 고수준 언어 **Qmod**에서는 덧셈에 쓸 게이트를 일일이 지정하는 대신, 어떤 값을 더해 어디에 둘지 기술할 수 있습니다. 합성 엔진은 주어진 큐비트 예산 안에서 구현을 고릅니다. 자리올림을 저장해 두면 다시 계산하는 수고를 덜 수 있지만 그동안 보조 큐비트를 다른 일에 쓸 수 없습니다. 결과를 남겨 둔 채 중간 계산만 거꾸로 수행해 보조 큐비트를 처음 상태로 돌려놓는 일을 **역계산**(uncomputation)이라고 합니다.<span class="citation">[<a href="#ref-2">2</a>, <a href="#ref-3">3</a>]</span>

Classiq는 2026년 4월에 소개한 **Quantum Engineering Agents**를 어디에서 쓸 수 있는지 7월에 발표했습니다. 당시 구독 계정의 플랫폼 Assistant는 Qmod 모델 작성과 합성까지 지원했습니다. 실행과 결과 해석은 그 범위에 들어 있지 않았습니다. Claude Code·Cursor·Cline·Codex 등과 연결하는 개발 환경(IDE) 플러그인은 기업 고객과 조기 이용 계정에 제공됐습니다.<span class="citation">[<a href="#ref-4">4</a>]</span>

<figure class="figure-panel">
<div class="figure-scroll" style="overflow-x: auto" role="region" aria-label="설명 그림: 좁은 화면에서 좌우로 이동하여 보기" tabindex="0">
<img src="../artifacts/circuit_generation_workflow.svg" width="1200" height="680" alt="요구사항에서 두 생성 경로를 거쳐 독립 검증과 장치별 평가를 반복하는 회로 설계 과정" loading="lazy" decoding="async">
</div>
<figcaption>그림 2. 문제와 제약에서 회로 후보를 만들고, 검증 결과와 자원 비용을 다음 탐색에 반영합니다. Classiq의 Qmod 합성 경로와 회로를 직접 생성하는 모델은 서로 다른 구현입니다. <a href="../artifacts/circuit_generation_workflow.svg">그림 크게 보기</a></figcaption>
</figure>

사람이 작성한 Qmod와 에이전트가 작성한 Qmod를 같은 합성기에 넣으면 요구사항을 정확하게 옮기는 데 걸린 시간과 수정 횟수를 비교할 수 있습니다. 반대로 같은 Qmod를 넣고 합성 설정을 바꿔 회로가 짧아졌다면 합성 단계에서 생긴 차이입니다. 두 효과를 한꺼번에 측정하면 언어모델 덕분에 줄어든 비용이 얼마인지 알기 어렵습니다.

회로를 비교할 때는 어디까지 컴파일했는지도 중요합니다. Classiq가 9월 30일 발표한 **Fault Tolerance Engine**은 Clifford+T 회로를 표면 부호(surface code) 위에서 언제, 어디에 배치할지 정하고 논리 오류와 자원량을 추정합니다. 오류정정에 많은 자원이 드는 T 게이트를 줄여도 연산 사이에 대기하거나 정보를 옮기는 시간이 길어지면 전체 일정은 그만큼 짧아지지 않습니다.<span class="citation">[<a href="#ref-5">5</a>, <a href="#ref-6">6</a>]</span>

앞선 Classiq·AshN 리뷰에서 비교한 두 방법도 최적화의 출발점이 다릅니다. 하나는 함수의 구현을 고르고, 다른 하나는 장치가 직접 수행할 수 있는 게이트로 연산을 구현합니다.<span class="citation">[<a href="#ref-7">7</a>]</span>

## 3 최근 논문에서 확인되는 네 가지 접근

### 확산모델로 게이트와 회전각 생성

Fürrutter 등은 회로에서 게이트의 종류와 위치를 배열로 나타냈습니다. 확산모델은 원하는 얽힘이나 목표 연산을 조건으로 받아 잡음에서 출발해 이 배열을 완성합니다. 회로의 일부를 고정해 두고 나머지만 채울 수도 있습니다. 얽힘을 만드는 과제에서는 3–8큐비트로 학습한 모델을 9·10큐비트에 맞춰 추가로 훈련했습니다. 주어진 유니터리 연산을 합성하는 실험은 주로 3큐비트에서 진행했습니다. 학습 단계마다 양자 동역학을 모사할 필요는 없지만 학습 자료를 만들고 생성한 회로를 검증하는 비용은 남습니다.<span class="citation">[<a href="#ref-8">8</a>, <a href="#ref-9">9</a>]</span>

게이트 종류가 같아도 회전각이 달라지면 다른 연산이 됩니다. 2025년 6월 처음 공개되고 2026년 4월 22일에 출판된 후속 연구에서는 게이트의 종류와 연속적인 회전각을 함께 생성했습니다. 3–5큐비트에서는 생성한 회로의 각도를 수치적으로 다시 조정하자 정확도가 높아졌습니다. 따라서 목표 정확도에 이르는 시간에는 이 조정 과정도 포함해야 합니다.<span class="citation">[<a href="#ref-10">10</a>]</span>

장치에서 서로 연결된 큐비트가 정해져 있다면 후보를 만드는 단계에서부터 그 제약을 이용할 수 있습니다. 2026년 6월 28일 공개된 연구에서는 3큐비트 이징 모형과 XXZ 모형 등의 시간 진화를 구현할 때, 제어 Z(CZ) 게이트의 배치가 정해진 일곱 가지 회로 골격에서 하나를 고릅니다. 확산모델이 각 자리에 넣을 단일 큐비트 회전을 그 회전들이 이루는 공간인 **SU(2)** 위에서 생성하고, 마지막으로 수치 최적화를 합니다. 여기서 하드웨어를 고려했다는 말은 가능한 연결을 설계에 반영했다는 뜻입니다.<span class="citation">[<a href="#ref-11">11</a>]</span>

### Transformer로 응용에 맞는 연산 시퀀스 생성

분자의 바닥상태를 준비할 때는 같은 게이트열을 재현할 필요가 없습니다. 같은 초기 상태에서 출발해 에너지가 충분히 낮은 상태를 만들면 여러 게이트열이 답이 될 수 있습니다. Nakaji 등의 생성형 양자 고유값 풀이법(**GQE**)은 에너지가 낮은 상태를 만드는 연산의 순서를 학습해 다음 후보를 제안합니다. 2024년 공개되고 2025년 개정된 논문에는 소형 분자 모사와 함께 IBM의 127큐비트 장치에서 4큐비트를 사용한 수소 분자 실험이 실려 있습니다.<span class="citation">[<a href="#ref-12">12</a>]</span>

2026년 7월 24일 공개된 **ADAPT-GQE** 연구에서는 이미프라민(imipramine) 분자의 여러 입체 구조를 다뤘습니다. 연구진은 계산에 포함할 전자와 궤도의 범위인 활성공간을 달리해 12·14·16큐비트 회로를 만들었습니다. 에너지를 낮추는 연산자를 하나씩 골라 회로를 늘려 가는 ADAPT-VQE의 결과로 Transformer를 학습시키고, 강화학습과 지식 증류를 적용했습니다.<span class="citation">[<a href="#ref-13">13</a>]</span>

학습이 끝난 뒤에는 큐비트 수별로 입체 구조를 하나씩 골랐습니다. 연구진은 H100 GPU 한 대에서 Gemma가 후보 16개를 한꺼번에 만들고 상태벡터 모사로 각 후보의 에너지를 평가할 때까지 시간을 쟀습니다. 이 과정에 걸린 시간은 ADAPT-VQE로 회로를 찾는 데 걸린 시간의 약 930분의 1에서 8,800분의 1이었습니다. 학습용 회로를 만들고 모델을 훈련한 시간은 이 비교에 들어 있지 않습니다.<span class="citation">[<a href="#ref-13">13</a>]</span>

그렇게 빨리 찾은 회로가 실제 장치에서도 원하는 에너지를 줄까요? 연구진은 12큐비트 회로 두 개를 pytket으로 최적화해 양자처리장치(QPU) **Helios-1**에서 실행했습니다. 그중 Gemma가 생성한 회로의 에너지는 같은 활성공간에서 구한 기준값(CASCI)보다 이상적인 모사에서 **1.15 mHa**, 장치에서는 **200.4 mHa** 높았습니다. 여기서 1 mHa는 에너지 단위인 하트리의 1,000분의 1입니다. 장치 측정의 통계적 잡음으로 보고된 18.1 mHa와 기준값에서 벗어난 200.4 mHa는 서로 다른 양입니다.<span class="citation">[<a href="#ref-13">13</a>]</span>

조합최적화에서는 같은 탐색을 얼마나 자주 되풀이해야 하는지가 관건입니다. 7월 22일 공개된 **DQAOA-GPT** 연구는 결정변수가 100개인 문제에서 매번 일부 변수만 골라 작은 문제를 풀었습니다. 기존 DQAOA는 그때마다 회로의 각도를 거듭 조정합니다. DQAOA-GPT는 학습한 Transformer로 후보 10개를 만들고 모사해 가장 좋은 결과를 고릅니다.<span class="citation">[<a href="#ref-14">14</a>]</span>

단일 NVIDIA H200 GPU에서 한 번에 부분문제 하나씩 총 100회 반복했습니다. 부분문제를 4큐비트에서 12큐비트로 키우자 기존 방식의 소요 시간은 약 33.8초에서 684초로 늘었습니다. 생성과 모사, 평가를 포함한 DQAOA-GPT의 추론 시간은 약 28초를 유지했습니다. IonQ와 공동 연구진이 9월 16일 소개한 이 성과는 GPU에서 회로를 모사해 얻은 결과입니다.<span class="citation">[<a href="#ref-14">14</a>, <a href="#ref-15">15</a>]</span>

### 강화학습으로 등가 회로 탐색

오류정정 환경에서는 같은 연산을 수행하면서도 구현 비용이 큰 T 게이트를 덜 쓰는 회로가 유리할 수 있습니다. **AlphaTensor-Quantum**은 이 게이트 수(T-count)를 줄이는 문제를 텐서 분해로 바꾸고 심층 강화학습과 탐색으로 분해 방법을 찾습니다. 연구진은 유한체 곱셈 등에서 효율적인 구조를 찾았고 일부 산술·화학 계산의 구성요소에서는 사람이 설계한 최선의 결과와 같은 T-count를 얻었습니다. 큰 회로를 나눠 풀면 경계를 가로질러 게이트를 줄일 기회를 놓칠 수 있습니다. 응용별 학습과 탐색에도 계산이 듭니다.<span class="citation">[<a href="#ref-16">16</a>, <a href="#ref-17">17</a>]</span>

IBM의 Dubal 등은 최대 6큐비트를 다루는 작은 블록에서 파울리 연산을 더 효율적으로 배치하는 방법을 학습했습니다. 큰 회로를 처리할 때는 이렇게 학습한 도구로 해당 블록을 찾아 다시 합성합니다. 완성된 회로의 큐비트 수와 학습한 블록의 크기가 크게 다를 수 있는 이유입니다.<span class="citation">[<a href="#ref-18">18</a>, <a href="#ref-19">19</a>]</span>

### LLM이 코드를 제안하고 검증기가 탐색을 유도

첫머리의 가우스 함수로 돌아가 보겠습니다. 하버드대와 Anthropic의 Gu 등이 2026년 10월 15일 공개한 연구에서 Claude Mythos 5가 쓴 것은 회로를 만드는 프로그램입니다. 별도의 평가기가 프로그램이 만든 회로를 검사하고 자원량을 계산합니다. 탐색 과정에서는 이 결과를 참고해 다음 수정안을 고릅니다. 여덟 과제 가운데 일곱에서는 연구진이 비교 대상으로 삼은 구현보다 Toffoli 게이트와 최대 동시 논리 큐비트 수를 모두 줄였고, 모듈러 역원 계산에서는 두 자원 사이의 새로운 절충안을 찾았습니다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-20">20</a>, <a href="#ref-21">21</a>]</span>

가우스 함수는 원점에서 멀어질수록 값이 빠르게 작아집니다. 크기가 같고 부호가 반대인 두 입력에서 함수값은 같습니다. 연구진이 찾은 회로는 이 대칭성을 이용해 고정소수점으로 나타낸 입력을 크기에 따라 1,024개 구간으로 나눠 처리합니다. 원점에 가까운 455개 구간에서는 이차식을 쓰고, 다음 59개에서는 상수로 근사합니다. 나머지 510개에서는 0을 써도 절대오차가 10<sup>−7</sup>보다 작다는 조건을 만족합니다. 이차식을 계산할 때도 제곱값을 따로 저장하지 않고 곱셈 결과를 출력에 바로 더합니다. 다항식의 계수를 담았던 큐비트는 나중에 자리올림을 저장하는 데 다시 썼습니다.<span class="citation">[<a href="#ref-1">1</a>]</span>

Toffoli 게이트는 두 제어 비트가 모두 1일 때 표적 비트를 뒤집습니다. 이 게이트를 몇 번 쓰는지와 동시에 몇 개의 논리 큐비트가 필요한지를 곱한 값이 논문의 **TQ 비용**입니다. 가우스 함수 회로에서 그 곱은 기존 구현의 24,000 × 362에서 1,583 × 139로, 약 **39분의 1**이 됐습니다. 실제 장치에서 걸리는 시간은 이 수치만으로 알 수 없습니다.<span class="citation">[<a href="#ref-1">1</a>]</span>

공개 자료에는 일부 정리의 Lean 증명과 무작위 입력 검사도 들어 있습니다. 가우스 함수 과제에서는 무작위 입력 9,000개를 검사했습니다. 이 표본 검사와 별개로, 연구진은 보충자료에서 주어진 입력 범위 −8 ≤ <i>x</i> &lt; 8 전체에 대한 최대 절대오차를 9.99 × 10<sup>−8</sup>로 보고했습니다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-21">21</a>]</span>

같은 논문은 Fe₂S₂ 계산에서 희소 표현을 쓰는 컴파일 방법의 한 단계인 alias–Select를 최적화했습니다. 이 단계의 TQ 비용은 기존 구현의 약 **4.1분의 1**로 줄었습니다. 더 큰 계산에는 이 밖의 연산이 필요하고, 다른 자원 추정에서 쓰는 DFTHC 방식은 이 비교에서 빠져 있습니다.<span class="citation">[<a href="#ref-1">1</a>]</span>

언어모델이 고칠 수 있는 것은 설계 규칙 자체이기도 합니다. **QuantumEvo** 연구에서 모델이 작성하고 개선한 코드는 이진 결정 다이어그램(BDD)으로 함수를 표현할 때 어떤 순서로 변수를 검사할지 정합니다. 이 순서에 따라 같은 함수도 표현의 크기가 달라지고, 이어서 합성할 회로도 달라집니다.<span class="citation">[<a href="#ref-22">22</a>]</span>

<figure class="figure-panel">
<div class="figure-scroll" style="overflow-x: auto" role="region" aria-label="설명 그림: 좁은 화면에서 좌우로 이동하여 보기" tabindex="0">
<img src="../artifacts/reported_results_boundaries.svg" width="1000" height="1100" alt="Anthropic의 Toffoli와 큐비트 감소, DQAOA-GPT의 생성 및 평가 시간, ADAPT-GQE의 이상적 모사와 실기기 에너지 오차를 독립된 세 패널로 비교한 그림" loading="lazy" decoding="async">
</div>
<figcaption>그림 3. A는 가우스 함수의 가역회로에 든 자원(Gu 등, 표 1과 보충자료 III.3)<span class="citation">[<a href="#ref-1">1</a>]</span>, B는 결정변수 100개인 문제에서 12큐비트 부분문제를 한 번에 하나씩 GPU로 모사하며 100회 반복한 총시간(DQAOA-GPT, 그림 3b)<span class="citation">[<a href="#ref-14">14</a>]</span>, C는 같은 12큐비트 회로를 모사하고 양자 장치에서 실행해 얻은 분자 에너지의 오차(ADAPT-GQE, 표 1)<span class="citation">[<a href="#ref-13">13</a>]</span>입니다. 각 논문의 보고값을 서로 다른 축에 다시 그렸습니다. <a href="../artifacts/reported_results_boundaries.svg">그림 크게 보기</a></figcaption>
</figure>

## 4 생성 성공률과 정확성 사이의 간격

입력이 0이면 0, 1이면 1을 내는 회로 두 개를 생각해 봅시다. 첫 회로는 입력을 그대로 두고 둘째 회로는 |1⟩ 성분의 진폭에만 −1을 곱합니다. 0이나 1을 따로 넣고 같은 기준으로 측정하면 두 회로의 차이가 드러나지 않습니다. 이번에는 |0⟩과 |1⟩의 진폭이 같은 중첩 상태를 넣어 봅시다. 둘째 회로에서만 두 진폭의 부호가 서로 달라집니다. 두 회로의 출력에 각각 아다마르 게이트를 적용하면 첫 회로에서는 |1⟩ 성분이, 둘째 회로에서는 |0⟩ 성분이 상쇄됩니다. 그래서 측정하면 각각 0과 1을 얻습니다. 양자회로의 등가성을 따질 때 **상대 위상**까지 확인하는 이유입니다. 입력에 따라 달라지는 중간값이 보조 큐비트에 남으면 이후의 간섭도 달라질 수 있습니다.

Saeedi 등은 파라미터 4,480만 개의 Transformer로 Clifford+T 회로를 생성했습니다. 두 회로의 작용이 얼마나 가까운지를 나타내는 과정 충실도가 0.999를 넘으면 등가로 판정했습니다. 이 기준은 모든 진폭에 똑같이 붙는 위상은 구별하지 않습니다. 20만 쌍으로 학습한 모델이 문제마다 후보 100개를 뽑아 검증했을 때, 최적화한 목표 회로가 1–9게이트이면 이 기준을 통과한 후보를 찾은 비율이 **87.5%**였고 26게이트 이상이면 **0%**였습니다(표 V).<span class="citation">[<a href="#ref-23">23</a>]</span>

후보를 늘리는 효과는 같은 논문의 표 III에서 확인할 수 있습니다. 길이를 구분하지 않고 시험 문제 200개를 합치면, 매번 확률이 가장 높은 토큰을 골라 회로 하나를 만들 때의 성공률은 **7.0%**였습니다. 문제마다 후보 200개를 뽑아 검증하면 **22.5%**까지 올랐습니다. 그만큼 더 많은 후보를 걸러 내는 비용이 듭니다.<span class="citation">[<a href="#ref-23">23</a>]</span>

**QUASAR** 논문에는 한 번의 생성 시도(pass@1)에 대해 **99.31%**와 **17.24%**가 함께 나옵니다. 앞의 수치는 문법에 맞는 회로의 비율입니다. 뒤의 수치는 회로의 출력 확률분포가 목표 분포에 얼마나 가까운지를 상대 엔트로피로 재서, 그 값이 연구진이 정한 0.1 이내에 든 비율입니다. 앞서 본 두 회로의 상대 위상 차이는 한 가지 측정 기준에서 얻은 출력 분포만으로는 놓칠 수 있습니다.<span class="citation">[<a href="#ref-24">24</a>]</span>

이 차이는 실제 장치에서 오히려 설계의 여지가 됩니다. 모든 입력에서 같은 연산을 해야 한다면 그에 맞춰 검증해야 하지만, 정해진 초기 상태에서 분자 에너지 하나를 측정할 때는 그 에너지의 오차가 중요합니다. 이상적인 계산에서 작은 오차를 허용해 회로를 짧게 하면 장치 잡음의 영향이 줄어 최종 측정값은 더 정확해질 수도 있습니다. 이때는 회로를 근사하며 생긴 오차와 장치에서 더해진 오차를 각각 살펴야 합니다.

## 5 산업계는 어떤 기능을 제품으로 제공하는가

<figure class="figure-panel">
<div class="figure-scroll" style="overflow-x: auto" role="region" aria-label="설명 그림: 좁은 화면에서 좌우로 이동하여 보기" tabindex="0">
<img src="../artifacts/company_technology_layers.svg" width="1000" height="1624" alt="개발 인터페이스부터 합성, 응용, 오류정정과 실행까지 기업들이 제공하는 기능을 기술층별로 배치한 지도" loading="lazy" decoding="async">
</div>
<figcaption>그림 4. 개발 도구에서 오류정정과 실행에 이르기까지 한 회사가 여러 단계에 참여하기도 합니다. 5절과 9절의 연구·제품 자료를 바탕으로 각 회사가 맡은 일을 배치했습니다. <a href="../artifacts/company_technology_layers.svg">그림 크게 보기</a></figcaption>
</figure>

| 기업 및 협업 | 제공하는 기능과 공개 상태 | 기술 평가에서 볼 부분 |
|---|---|---|
| **Classiq** | Qmod 합성 플랫폼, 자연어 Assistant·IDE 에이전트, 오류정정 자원 추정<span class="citation">[<a href="#ref-3">3</a>, <a href="#ref-4">4</a>, <a href="#ref-5">5</a>, <a href="#ref-6">6</a>]</span> | LLM의 모델 작성 효과와 합성 엔진의 회로 개선 효과를 분리 |
| **IBM Qiskit** | 강화학습을 이용한 라우팅과 블록 재합성 기능<span class="citation">[<a href="#ref-19">19</a>, <a href="#ref-25">25</a>, <a href="#ref-26">26</a>]</span> | 같은 장치와 시간 예산에서 표준 컴파일과 비교 |
| **Google DeepMind·Quantinuum** | AlphaTensor-Quantum 연구와 공개 예제<span class="citation">[<a href="#ref-16">16</a>]</span> | T-count 중심의 오류정정 설계 연구, 범용 상용 생성 서비스와 구분 |
| **Quantinuum·NVIDIA·Pfizer 등** | ADAPT-GQE 응용 연구 및 일부 실제 QPU 실행<span class="citation">[<a href="#ref-13">13</a>]</span> | 생성·학습 비용과 장치에서의 에너지 정확도 |
| **IonQ·ORNL·NVIDIA·UT** | DQAOA-GPT 연구 및 GPU 기반 벤치마크<span class="citation">[<a href="#ref-14">14</a>, <a href="#ref-15">15</a>]</span> | 변분 탐색 절감과 고전 최적화 솔버 대비 성능을 따로 평가 |
| **QMill** | Circuit Compression 제품, 2026년 7월 qBraid Lab 배포<span class="citation">[<a href="#ref-27">27</a>, <a href="#ref-28">28</a>]</span> | 회사의 정확한 기능 보존 주장과 공개 회로 사례, 독립 비교 범위 |
| **Haiqu** | 2026년 5월 AgenticOS 출시 발표, 기업 대상 조기 이용<span class="citation">[<a href="#ref-29">29</a>, <a href="#ref-30">30</a>]</span> | 특정 초기상태에 대한 근사 압축, 잡음 속 실행 결과와 오류 완화 |

IBM의 2024년 벤치마크(2025년 갱신)에는 서로 다른 비교에서 **24%**가 두 번 나옵니다. AI의 기여를 물을 때 볼 대목은 표준 Qiskit SDK에 AI 최적화 단계를 더한 비교입니다. IBM 장치의 헤비헥스(heavy-hex) 연결망에 맞춰 100큐비트 이상 회로를 컴파일할 때 2큐비트 게이트 수는 평균 24%, 회로 깊이는 평균 36% 줄었습니다. 여기서 깊이는 서로 겹쳐 실행할 수 있는 연산을 묶었을 때 차례로 거쳐야 할 단계 수입니다. 같은 글에서 Qiskit과 다른 컴파일러인 TKET을 대조한 수치와 비교 대상이 다릅니다.<span class="citation">[<a href="#ref-19">19</a>, <a href="#ref-31">31</a>]</span>

QMill과 Haiqu는 모두 회로를 압축하지만 4절의 구분이 그대로 적용됩니다. QMill은 회로의 기능을 정확히 보존한다고 밝히고, 공개 QASM 사례에서 Quarl과 같은 계산 예산을 썼다고 설명합니다. Haiqu가 문서에서 다루는 압축은 모든 큐비트를 0으로 시작했을 때 얻는 상태를 근사합니다. 두 회로가 이 입력에서 같은 상태를 만들어도 다른 입력에서는 결과가 달라질 수 있습니다.<span class="citation">[<a href="#ref-27">27</a>, <a href="#ref-29">29</a>]</span>

NVIDIA의 GPU는 생성모델을 학습시키는 데도, 모델이 내놓은 후보를 평가하는 데도 쓰였습니다. DQAOA-GPT에서 CUDA-Q로 회로를 모사한 과정이 한 예입니다. 한편 Q-CTRL의 Fire Opal은 이미 정해진 계산을 장치에서 실행할 때 오류의 영향을 줄이는 일을 자동화합니다.<span class="citation">[<a href="#ref-14">14</a>, <a href="#ref-32">32</a>]</span>

기업이 어떤 경로로 개발자를 만나려 하는지도 눈여겨볼 만합니다. QMill은 qBraid Lab에서 개발자가 압축 기능을 호출할 수 있도록 했습니다. Classiq는 2025년 5월 시리즈 C에서 1억 1천만 달러를 조달했고, 그해 11월 추가 투자 뒤 누적 투자액이 2억 달러를 넘었다고 발표했습니다. 이 자금으로 개발 환경과의 연동을 확대하더라도 고객이 계속 사용료를 낼지는 별개의 문제입니다.<span class="citation">[<a href="#ref-28">28</a>, <a href="#ref-33">33</a>, <a href="#ref-34">34</a>]</span>

IBM은 2026년 10월 13일, 오류정정 과정에서 오류 신호를 해석하는 **고전 디코더**(Relay-BP)를 에이전트로 설계한 사례를 소개했습니다. 독점 모델을 쓴 구성에서 FPGA용 고수준 합성(HLS) 도구가 추정한 디코더 지연시간은 수정 전 참조 설계의 약 **204분의 1**이었습니다. 양자회로 자체의 실행시간은 이 비교에서 측정하지 않았습니다.<span class="citation">[<a href="#ref-35">35</a>]</span>

## 6 성능을 비교할 때 고정할 조건

같은 기능과 정확도를 먼저 맞춘 뒤 자원을 비교해야 합니다. 고정한 큐비트 수에서 게이트가 얼마나 줄었는지, 큐비트를 늘려 더 짧은 회로를 얻었는지에 따라 선택이 달라집니다.

| 평가 항목 | 기록할 조건 |
|---|---|
| 정확성 | 전체 연산의 등가성, 주어진 입력에서의 상태 충실도, 관측량 오차 중 목표를 정하고 위상·보조 큐비트 복원 여부와 증명·표본 검사 범위를 기록 |
| 회로 자원 | 2큐비트 게이트·깊이·T·Toffoli·최대 큐비트 수를 각각 기록 |
| 장치 비용 | 같은 연결망과 기본 게이트 집합, 라우팅 후 회로, 게이트 시간·오류 및 측정 비용 |
| 생성 및 탐색 비용 | 학습 데이터, 모델 학습, 추론, 후보 수, 검증과 후처리 시간 |
| 기준선 | 최신의 강한 컴파일러·전문가 구현·응용별 고전 솔버와 같은 시간·정확도 예산 |
| 일반화 | 학습에 없던 회로 계열·분자·문제 크기·장치에서의 성능, 실패율과 seed |

실제로는 같은 유형의 문제를 몇 번 풀 것인지에 따라 선택이 달라집니다. 분자 하나의 구조를 한 번만 계산한다면 학습용 회로를 많이 만드는 동안 기존 방법으로 답을 얻을 수도 있습니다. 반면 같은 분자의 입체 구조를 수없이 바꿔 가며 계산한다면 학습 비용은 여러 번의 계산에 나눠 부담할 수 있습니다. 이때도 새 구조마다 후보를 검증하고 컴파일해 실행하는 비용은 반복해서 듭니다.

비교할 도구도 바뀝니다. 2026년 9월 공개된 **QSymb**는 기호 연산으로 회로를 바꿔 쓰는 규칙을 찾아내고 그 정당성을 보장하는 방법을 다룹니다. 학습을 거치지 않는 이런 방법을 비교에 포함해야 학습에 들인 비용이 얼마만큼의 이득으로 돌아왔는지 알 수 있습니다.<span class="citation">[<a href="#ref-36">36</a>]</span>

## 7 재료 및 분자 연구에서 검토할 실험

OLED 발광체를 연구한다면 바닥상태 에너지를 빨리 얻었다는 사실만으로는 후보 물질을 고르기 어렵습니다. 예컨대 단일항과 삼중항의 에너지 차이를 알려면 서로 다른 두 상태를 찾아야 합니다. 전하가 이동하는 들뜬 상태의 성격까지 구분하려면 각 회로가 어떤 상태를 준비했는지도 살펴야 합니다. 이미프라민의 바닥상태를 다룬 ADAPT-GQE 연구에서 가져올 만한 것은 **회로를 찾는 데 걸린 시간과 그 회로로 얻은 물성의 정확도를 따로 측정한 방식**입니다.<span class="citation">[<a href="#ref-13">13</a>]</span>

우선 작은 분자를 골라 분자 구조와 활성공간을 고정하고, 같은 에너지 오차에 도달할 때까지 ADAPT-VQE와 생성모델에 각각 얼마의 시간이 드는지 재는 실험을 제안합니다. 이어 장치의 연결망에 맞춘 뒤의 게이트 수를 기록하고 같은 회로를 잡음 모사나 실제 QPU에서 평가하는 순서입니다. 학습에 쓰지 않은 구조에서 성능을 확인한 다음 분자 계열 자체를 바꿔 보면, 학습 비용을 나눠 부담할 수 있는 범위도 가늠할 수 있습니다.

이 실험에 Classiq를 넣는다면 회로를 준비하는 시간에 모델 작성과 디버깅 시간도 포함하는 편이 좋습니다. 에너지 오차의 목표치를 만족한 회로를 얻기까지 연구자가 몇 번 개입했는지도 기록합니다. 연구실에서 도구를 고를 때는 기계가 계산하는 시간보다 연구자가 모델을 작성하고 오류를 고치는 시간이 더 중요할 수 있습니다.

## 8 범용 에이전트가 발전할 때 플랫폼에 남는 가치

양자 전문가가 좋은 코딩 에이전트에 논문과 요구사항을 주고 회로를 합성하도록 한다면, 별도의 플랫폼에 비용을 낼 이유는 무엇일까요. 공개 도구만으로 요구한 정확도와 실행 조건을 충분히 만족하는 과제에서는 전용 플랫폼을 생략할 수 있습니다. 이 가능성을 경쟁력 평가의 기준선에 포함해야 합니다.

IBM의 **Qiskit MCP Servers**를 이용하면 코딩 에이전트가 회로 작성과 최적화, 장치 선택, 작업 실행을 위한 도구를 호출할 수 있습니다. Classiq 플러그인으로도 개발 환경을 떠나지 않고 Qmod 모델을 작성하고 합성기를 부를 수 있습니다.<span class="citation">[<a href="#ref-37">37</a>, <a href="#ref-38">38</a>, <a href="#ref-39">39</a>]</span>

사용자에게는 두 경우가 비슷해 보일 수 있습니다. 그러나 에이전트가 Classiq를 호출한다면 사용자가 일하는 화면만 바뀌어도 합성 엔진은 그대로 쓰입니다. 공개 도구를 조합해 같은 결과를 낸다면 Classiq를 거치지 않게 됩니다. 한 걸음 더 나아가 QuantumEvo처럼 합성 규칙을 찾는 방법까지 새로 만든다면 경쟁은 엔진의 성능으로 옮겨갑니다.<span class="citation">[<a href="#ref-22">22</a>]</span>

<figure class="figure-panel">
<div class="figure-scroll" style="overflow-x: auto" role="region" aria-label="설명 그림: 좁은 화면에서 좌우로 이동하여 보기" tabindex="0">
<img src="../artifacts/circuit_design_layers.svg" width="1000" height="1452" alt="같은 전문가 요구와 범용 에이전트에서 공개 도구 경로와 Classiq 합성 엔진 경로로 나뉜 뒤 동일한 검증과 장치 평가로 합류하는 비교 구조" loading="lazy" decoding="async">
</div>
<figcaption>그림 5. 에이전트가 Classiq를 이용하는 경우와 공개 도구로 우회하는 경우를 구분했습니다. 두 경로의 가치는 같은 요구·정확도·장치·시간 예산에서 비교해야 합니다. 공개 기술에 기초한 평가 설계이며 두 경로의 성능을 직접 측정한 결과는 아닙니다. <a href="../artifacts/circuit_design_layers.svg">그림 크게 보기</a></figcaption>
</figure>

### 기술층별로 다른 대체 압력

아래 평가는 공개된 기술을 바탕으로 한 경쟁력 분석입니다. 기술의 존재, 경쟁사보다 나은 성능, 고객이 계속 비용을 지불하는 사업적 방어력은 각각 구분합니다.

| 기술층 | 범용 에이전트와 공개 도구로 가능한 일 | 유료 제품이 추가로 입증할 가치 |
|---|---|---|
| 자연어 인터페이스와 코드 작성 | 문서 검색, 예제 수정, SDK 호출, 결과 설명 | 양자 요구 해석의 오류 감소와 개발시간 절감. 인터페이스 자체의 대체 압력은 큼 |
| 고수준 언어와 중간 표현 | 기능·타입·제어 구조를 유지하는 프로그램 생성 | 큰 문제에서도 의미와 구조를 보존하며 컴파일하는 확장성 |
| 합성 및 자원 배분 | 구현 후보 선택, 보조 큐비트·역계산·라우팅 탐색 | 같은 정확도와 시간 예산에서 더 나은 회로를 얻는 성공률과 일관성 |
| 정확성 검증 | 공개 등가성 검사기·시뮬레이터·형식 검증 도구 활용 | 지원하는 회로 범위, 큰 문제의 검사 비용, 실패 설명과 재현 가능한 검증 기록 |
| 장치와 오류정정 비용 | 공개된 연결망·오류율·자원 모델을 이용한 평가 | 실제 장치 조건을 반영한 예측 정확도, 보정과 실행 결과를 반영하는 개선 |
| 반복 연구와 기업 운영 | 실행 스크립트·실험 이력·캐시·도구 연결 자동화 | 업데이트 후에도 재현되는 결과, 유지보수와 지원에 드는 총비용 절감 |

가령 **Qrisp**에도 보조 큐비트를 관리하는 기능이 있습니다. 컴파일러 문서에서 자동 역계산은 사용자가 켜야 하는 실험적 옵션입니다. **MQT QCEC**는 회로끼리 등가인지 검사하는 공개 도구입니다. 이런 도구를 직접 조합하는 연구자에게는 어떤 크기의 회로까지 처리하는지, 검사가 끝나지 않으면 어디서 원인을 찾을 수 있는지가 중요합니다.<span class="citation">[<a href="#ref-40">40</a>, <a href="#ref-41">41</a>, <a href="#ref-42">42</a>, <a href="#ref-43">43</a>, <a href="#ref-44">44</a>]</span>

### Classiq가 방어할 수 있는 자산과 아직 확인할 부분

게이트를 한 줄씩 적은 긴 프로그램에서는 같은 계산을 수천 번 반복하는 구조가 잘 드러나지 않습니다. Classiq가 2026년 9월에 소개한 Qmod-to-Qmod 컴파일러는 함수의 계층과 반복문을 유지한 채 프로그램을 변환합니다. CUDA-Q로 옮길 때도 반복을 미리 풀어 쓰지 않고 매개변수를 받는 짧은 프로그램으로 내보낼 수 있습니다. 큰 문제에서 컴파일러가 다루는 표현의 크기를 줄이는 방법입니다.<span class="citation">[<a href="#ref-45">45</a>]</span>

이 설계가 주는 이득을 알려면 지금 비교하려는 도구에서 같은 문제를 풀어야 합니다. Goldfriend 등의 합성 연구가 비교한 판본은 Classiq 0.60.0, Qiskit 1.2.4, PyTket 1.34.0, PennyLane 0.39.0입니다. 당시 고수준에서 구현을 고르는 방식이 보인 이점을 범용 에이전트와 공개 도구를 조합한 경우에도 유지할 수 있을지가 남은 질문입니다.<span class="citation">[<a href="#ref-46">46</a>]</span>

데이터도 종류에 따라 가치가 달라집니다. 공개 논문·예제 라이브러리와 합성 회로 자료는 경쟁자가 확보하거나 새로 만들 수 있습니다. 반면 재현하기 어려운 실패 사례, 장치별 실행 결과, 비용 모델의 오차를 보정한 기록은 제품 개선에 유용할 수 있습니다. 고객 자료를 재사용할 권리와 실제 성능 향상이 확보돼야 데이터 우위가 됩니다. 공개 자료만으로 Classiq가 이런 독점적 데이터 우위를 이미 확보했다고 단정할 수는 없습니다.

저는 기존 Qmod 코드를 다른 언어로 옮기기 힘들다는 점보다는, 장치나 라이브러리가 바뀌어도 검증을 마친 회로를 꾸준히 얻을 수 있다는 점에 더 무게를 둡니다. 코드 변환은 에이전트가 도울 수 있어도 변환한 회로의 정확성과 비용은 다시 확인해야 하기 때문입니다.

## 9 기업별 기술 자산과 경쟁 압력

기업마다 수익을 얻으려는 기술층이 다릅니다. 아래의 방어 가능성은 제품 기능과 공개 결과에 기초한 조건부 판단이며, 업체별 매출·계약가격·고객 유지율을 비교한 순위는 아닙니다.

| 기업 | 차별화할 수 있는 자산 | 에이전트 시대의 방어 조건과 압력 |
|---|---|---|
| **Classiq** | 고수준 합성, 자원 배분, 구조를 보존하는 컴파일, 장치 간 구현 선택 | 같은 에이전트에 공개 도구를 준 경우보다 검증된 결과의 총비용이 낮아야 함. 프롬프트·문서 검색·Qmod 코드 작성만으로는 차별화가 약함 |
| **IBM** | Qiskit 생태계, AI pass, Runtime과 자사 QPU의 연결 | 에이전트가 기존 SDK와 장치 서비스를 사용하게 만들 수 있음. SDK 사용 증가가 유료 장치·서비스 수요로 전환되는지는 별도 문제 |
| **NVIDIA** | GPU 시뮬레이션·학습·실행 인프라와 CUDA-Q, 오류정정 컴파일 인프라 | 에이전트와 생성모델이 많아질수록 평가·시뮬레이션 수요를 확보할 기회. 소프트웨어 계층의 공개는 전문 업체의 기능 가격을 압박할 수 있음 |
| **Quantinuum** | TKET 컴파일러, 분자 응용 연구, 실제 QPU와 실행 소프트웨어의 결합 | 공개 TKET 자체의 독점성보다 장치·응용·컴파일의 결합 결과로 경쟁. AI 생성 회로도 기존 컴파일러를 사용하므로 상호 보완 가능 |
| **QMill** | 회로 압축 엔진과 API 배포 | 같은 기능·허용시간에서 최신 공개 최적화보다 나은 결과가 반복돼야 함. 공개된 몇 개 회로의 우수성만으로 범용 우위가 정해지지 않음 |
| **Haiqu** | 근사 상태 압축, 오류 완화, 실행을 통합하는 소프트웨어 | 같은 목표 관측량 오차와 실행 예산에서 실기기 이득을 입증해야 함. 자연어 연구 에이전트는 독자적 방어 근거가 약함 |
| **Q-CTRL 및 Qedma** | 장치 오류 억제·완화와 실행 성능 관리 | 실제 장치의 정확도·QPU 시간에서 반복 가능한 이득이 구매 이유. 하드웨어 업체의 기본 기능 확대와 오픈 도구가 경쟁 압력 |

예를 들어 TKET의 핵심 소스는 공개돼 있습니다. 에이전트가 TKET을 호출한 횟수만 알아서는 Quantinuum이 얻는 수익을 계산할 수 없습니다. IBM에서도 공개 SDK 이용과 유료 장치·관리 서비스 이용은 구별해야 합니다.<span class="citation">[<a href="#ref-37">37</a>, <a href="#ref-38">38</a>, <a href="#ref-47">47</a>, <a href="#ref-48">48</a>]</span>

오류정정 비용을 추정할 때도 선택지가 늘었습니다. NVIDIA가 2026년 9월 14일 발표한 **CUDA-Q Logical**은 논리 프로그램에서 오류정정 코드와 물리적 실행 일정, 자원 추정으로 이어지는 과정을 다룹니다. Classiq의 오류정정 기능을 평가할 때 비교할 수 있는 공개 도구입니다. 두 도구를 동일한 조건에서 직접 비교한 결과는 이번 자료에 없습니다.<span class="citation">[<a href="#ref-49">49</a>, <a href="#ref-50">50</a>]</span>

정확도와 시간이 엇갈리는 사례도 있습니다. 2026년 8월 공개된 연구는 IBM Pittsburgh 장치에서 횡자기장 이징 모형의 자화와 상관관계를 측정했습니다. 두 관측량과 세 가지 큐비트 수를 조합한 여섯 경우를 종합하면 Qedma의 QESEM이 Q-CTRL보다 평균절대오차가 작았습니다. 그 대신 보고된 QPU 사용 시간은 Q-CTRL의 7.5–11.1배였습니다. 어떤 서비스를 택할지는 허용할 오차와 확보한 장치 시간에 달려 있습니다. 이 논문은 저자 한 명이 Q-CTRL의 유료 자문을 맡았다는 이해관계를 공개했습니다.<span class="citation">[<a href="#ref-51">51</a>]</span>

## 10 앞으로의 전망과 플랫폼 선택 기준

**공개 도구와 에이전트가 일반적인 작업을 충분히 해결하는 경우**, 코드 작성과 도구 연결의 가격은 압박받을 가능성이 큽니다. 연구자는 여러 합성기와 검증기를 비교해 선택할 수 있고, 전문 업체는 사용하기 쉬운 통합 환경·지원 또는 특수한 최적화 성능으로 경쟁하게 됩니다. 새로운 합성 규칙과 휴리스틱까지 AI가 발견하면 엔진의 성능 격차도 빠르게 바뀔 수 있습니다.

**복잡한 제약에서 전문 합성기의 이점이 유지되는 경우**, 범용 에이전트는 그 엔진을 사용하는 창구가 될 수 있습니다. Classiq에 유리한 조건은 큰 문제, 제한된 큐비트 예산, 반복 컴파일과 장치 변경에서 개발·검증·실행 비용을 일관되게 줄이는 것입니다. 화면의 사용자가 줄더라도 API 호출이 늘어날 수 있지만, 에이전트가 대체 엔진을 쉽게 고를수록 가격과 교체 가능성을 놓고 경쟁해야 합니다.

**실제 QPU 운영과 오류정정 구현이 주요 비용을 결정하는 경우**, 정확한 장치 모델, 보정, 오류 관리, 논리회로의 공간·시간 배치가 더 중요해질 수 있습니다. IBM·Quantinuum의 장치 통합, NVIDIA의 컴퓨팅 인프라, Q-CTRL·Qedma의 실행 관리가 이 국면의 자산입니다. Classiq의 장치 중립적 합성이 가치 있으려면 여러 실행 환경에서 이득을 유지해야 합니다. 어느 국면이 언제 우세해질지는 실제 장치와 고객 업무의 발전에 달려 있습니다.

### 같은 에이전트로 추가 가치를 측정

플랫폼 선택은 다음 세 조건을 비교하면 구체화할 수 있습니다.

| 비교 조건 | 확인할 효과 |
|---|---|
| A 동일한 범용 에이전트와 공개 SDK·합성기·검증기 | 자체 구성으로 달성할 수 있는 기준선 |
| B 동일한 에이전트에 Classiq 도구 추가 | A와 비교해 Classiq 도구가 더하는 이득 |
| C Classiq가 제공하는 기본 개발 방식 | 제품을 그대로 사용할 때의 개발·지원 편의. 내부 모델이 다르면 엔진 성능 비교와 구분 |

세 조건에 같은 과제와 목표 정확도, 장치, 전문가의 수정 시간, 추론·컴파일 예산을 배정합니다. 도구를 조정할 때 보지 않은 과제로 반복해 비교하되, 새로 만든 비공개 과제를 섞더라도 상용 모델의 학습 이력까지 확인했다고 가정할 수는 없습니다. A와 B의 차이에는 모델 작성, 검증, 개발 도구 연동의 효과가 모두 들어갑니다. 합성 엔진만 비교하려면 입력 명세와 검증기도 고정해야 합니다.

회로 자원과 함께 실패·시간 초과, 검증 비용, 전문가 개입, 도구 요금과 유지보수 시간을 기록합니다. 검증 결과가 불확정인 회로를 성공으로 세지 않고, 출력된 회로를 실제 제출할 형태로 변환한 뒤에도 의미를 확인해야 합니다.

처음의 가우스 함수 회로라면 저는 A와 B에서 각각 같은 입력 범위와 오차 조건에서 큐비트를 얼마나 아꼈는지부터 보겠습니다. 하지만 다음 달에 다른 함수를 구현해야 한다면 한 가지를 더 묻겠습니다. **새 함수에 맞춰 검증기를 준비하고, 실패한 회로를 고치고, 장치에 올릴 수 있는 결과를 다시 얻는 데 비용이 얼마나 들까요?** 이 비용을 여러 과제에서 꾸준히 줄여 준다면 범용 에이전트를 쓰는 연구자에게도 전문 합성기를 구입할 이유가 생깁니다.

## 주요 논문의 공개와 출판 기록

아래 표는 연구가 공개된 흐름을 보여 줍니다. IEEE QCE 2026 프로그램에 실린 두 연구의 수치는 각각 표에 적은 프리프린트 판본을 따랐습니다.<span class="citation">[<a href="#ref-52">52</a>]</span>

| 연구 | 공개·출판 시점 | 이 글에서 살핀 내용 |
|---|---|---|
| 확산모델 <span class="citation">[<a href="#ref-8">8</a>]</span> | arXiv 2023-11-03, Nature Machine Intelligence 2024-05-20 | 확산모델을 이용한 회로 생성의 대표 연구 |
| GQE <span class="citation">[<a href="#ref-12">12</a>]</span> | arXiv 2024-01-17, v2 2025-09-30 | 에너지 피드백을 이용한 연산 시퀀스 생성 |
| AlphaTensor-Quantum <span class="citation">[<a href="#ref-16">16</a>]</span> | arXiv 2024-02-22, Nature Machine Intelligence 2025-03-20 | 강화학습과 텐서 분해를 이용한 T-count 최적화 |
| Classiq 합성 <span class="citation">[<a href="#ref-46">46</a>]</span> | arXiv 2024-12-10, v2 2025-01-22 | Classiq의 고수준 합성과 기존 성능 비교 범위 |
| 파울리 네트워크 <span class="citation">[<a href="#ref-18">18</a>]</span> | arXiv 2025-03-18 | 작은 블록의 학습과 큰 회로 후처리 |
| 다중모달 확산모델 <span class="citation">[<a href="#ref-10">10</a>]</span> | arXiv 2025-06-02, MLST 정식 출판 2026-04-22 | 게이트 종류와 회전각의 공동 생성 |
| QUASAR <span class="citation">[<a href="#ref-24">24</a>]</span> | arXiv 2025-10-01, 프리프린트 | 문법과 회로 품질 지표 구분 |
| 리 군 확산모델 <span class="citation">[<a href="#ref-11">11</a>]</span> | arXiv 2026-06-28, 프리프린트 | 회로 골격과 연속 게이트를 분리한 생성 |
| Qrisp <span class="citation">[<a href="#ref-40">40</a>, <a href="#ref-53">53</a>]</span> | IWQC 2024-09-11, arXiv 2026-06-30 | 고수준 최적화·메모리 관리의 공개 대안 |
| 자기회귀 생성 <span class="citation">[<a href="#ref-23">23</a>]</span> | arXiv 2026-07-14 v1, IEEE QCE 2026 프로그램 | 자기회귀 생성의 정확성 문제 |
| DQAOA-GPT <span class="citation">[<a href="#ref-14">14</a>]</span> | arXiv 2026-07-22 v1, IEEE QCE 2026 프로그램 | 조합최적화 회로 생성과 변분 탐색 비용 |
| ADAPT-GQE <span class="citation">[<a href="#ref-13">13</a>]</span> | arXiv 2026-07-24, 프리프린트 | ADAPT-GQE와 일부 실제 QPU 실행 |
| 오류 관리 비교 <span class="citation">[<a href="#ref-51">51</a>]</span> | arXiv 2026-08-05, 프리프린트 | 실행 관리 서비스의 정확도와 QPU 시간 비교 |
| QSymb <span class="citation">[<a href="#ref-36">36</a>]</span> | arXiv 2026-09-01, Proc. ACM Program. Lang. 2026년 10월 | 비학습 기호 재작성 비교군 |
| QuantumEvo <span class="citation">[<a href="#ref-22">22</a>]</span> | arXiv 2026-09-04, 프리프린트 | 합성 휴리스틱 자체를 생성하는 QuantumEvo |
| CUDA-Q Logical <span class="citation">[<a href="#ref-50">50</a>]</span> | arXiv 2026-09-11, 프리프린트 | 오류정정 컴파일과 자원 추정의 공개 인프라 |
| 언어모델을 이용한 회로 탐색 <span class="citation">[<a href="#ref-1">1</a>]</span> | arXiv 2026-10-15, 프리프린트 | 검증기를 이용한 LLM 회로 설계 탐색 |

## 참고문헌

<span id="ref-1">[1]</span> A. Gu, A. H. Kemeny, S. F. Yelin, and M. D. Lukin, Discovering state-of-the-art quantum circuits with large language models, [arXiv:2610.22367v1](https://arxiv.org/abs/2610.22367v1) (2026).

<span id="ref-2">[2]</span> Classiq, [Quantum Software Engineering, Not Quantum Circuit Design](https://www.classiq.io/product) (accessed 16 December 2026).

<span id="ref-3">[3]</span> M. Vax, P. Emanuel, E. Cornfeld, I. Reichental, O. Opher, O. Roth, T. Michaeli, L. Preminger, L. Gazit, A. Naveh, and Y. Naveh, Qmod: Expressive high-level quantum programming, in [2025 IEEE International Conference on Quantum Software (QSW)](https://doi.org/10.1109/QSW67625.2025.00026) (IEEE, 2025), pp. 141–150.

<span id="ref-4">[4]</span> Classiq, [Classiq's Quantum Engineering Agents, Now in Your IDE and the Platform](https://www.classiq.io/insights/classiqs-quantum-engineering-agents-now-in-your-ide-and-the-platform) (July 2026).

<span id="ref-5">[5]</span> Classiq Technologies Ltd., [Classiq Introduces Fault Tolerance Engine to Bridge Quantum Applications and Fault-Tolerant Hardware](https://www.globenewswire.com/news-release/2026/09/30/3371729/0/en/classiq-introduces-fault-tolerance-engine-to-bridge-quantum-applications-and-fault-tolerant-hardware.html) (30 September 2026).

<span id="ref-6">[6]</span> R. Cohen, [Introducing Classiq’s Fault Tolerance Engine](https://www.classiq.io/insights/introducing-classiqs-fault-tolerance-engine) (accessed 16 December 2026).

<span id="ref-7">[7]</span> H.-J. Kim, [양자 회로 최적화는 왜 필요한가: Classiq와 AshN을 대표 사례로](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_classiq-ashn-circuit-compression/), AI Tech Review (2026).

<span id="ref-8">[8]</span> F. Fürrutter, G. Muñoz-Gil, and H. J. Briegel, Quantum circuit synthesis with diffusion models, [Nat. Mach. Intell. **6**, 515 (2024)](https://doi.org/10.1038/s42256-024-00831-9).

<span id="ref-9">[9]</span> F. Fürrutter, G. Muñoz-Gil, and H. J. Briegel, [genQC · Generative Quantum Circuits](https://github.com/FlorianFuerrutter/genQC/tree/04d147893740461c0a4fa8b12442f30d58987a47), GitHub, commit 04d147893740 (accessed 16 December 2026).

<span id="ref-10">[10]</span> F. Fürrutter, Z. Chandani, I. Hamamura, H. J. Briegel, and G. Muñoz-Gil, Synthesis of discrete–continuous quantum circuits with multimodal diffusion models, [Mach. Learn. Sci. Technol. **7**, 025065 (2026)](https://doi.org/10.1088/2632-2153/ae5b21).

<span id="ref-11">[11]</span> J. Singh, Lie group diffusion models for hardware-aware quantum circuit synthesis, [arXiv:2606.29636v1](https://arxiv.org/abs/2606.29636v1) (2026).

<span id="ref-12">[12]</span> K. Nakaji, L. B. Kristensen, R. Kemmoku, J. A. Campos-Gonzalez-Angulo, M. Ghazi Vakili, H. Huang, M. Bagherimehrab, C. Gorgulla, F. Wong, A. McCaskey, J.-S. Kim, T. Nguyen, P. Rao, Q. Gao, M. Sugawara, N. Yamamoto, and A. Aspuru-Guzik, The generative quantum eigensolver (GQE) and its application for ground state search, [arXiv:2401.09253v2](https://arxiv.org/abs/2401.09253v2) (2025).

<span id="ref-13">[13]</span> A. Koziell-Pipe, J. Brewer, J. Guhit, M. H. Farag, K. Panchagnula, G. Laude, F. Finger, C. Gaggioli, L. Szulakowska, O. J. Backhouse, C. Papalitsas, J. G. Mustakis, T. Soini, D. Muñoz Ramo, S. Clark, E. Kyoseva, and E. Rinaldi, Learning to prepare molecular ground states with transformer models, [arXiv:2607.22468v1](https://arxiv.org/abs/2607.22468v1) (2026).

<span id="ref-14">[14]</span> S. Kim, A. Rijal, Y. Alexeev, N. Bauer, M. Roetteler, M. Yoon, G. Siopsis, and I.-S. Suh, DQAOA-GPT: AI-accelerated distributed quantum optimization for combinatorial problems, [arXiv:2607.20225v1](https://arxiv.org/abs/2607.20225v1) (2026).

<span id="ref-15">[15]</span> IonQ, [IonQ, ORNL, NVIDIA, and the University of Tennessee, Knoxville Show AI Method Reduces Quantum Optimization Trade Off](https://www.ionq.com/news/ionq-ornl-nvidia-and-the-university-of-tennessee-knoxville-show-ai-method-reduces-quantum-optimization-trade-off) (16 September 2026).

<span id="ref-16">[16]</span> F. J. R. Ruiz, T. Laakkonen, J. Bausch, M. Balog, M. Barekatain, F. J. H. Heras, A. Novikov, N. Fitzpatrick, B. Romera-Paredes, J. van de Wetering, A. Fawzi, K. Meichanetzidis, and P. Kohli, Quantum circuit optimization with AlphaTensor, [Nat. Mach. Intell. **7**, 374 (2025)](https://doi.org/10.1038/s42256-025-01001-1).

<span id="ref-17">[17]</span> Google DeepMind, [AlphaTensor-Quantum](https://github.com/google-deepmind/alphatensor_quantum/tree/3def81a2a42666416a4a8041eea6e1bc98bc8e9f), GitHub, commit 3def81a2a426 (accessed 16 December 2026).

<span id="ref-18">[18]</span> A. Dubal, D. Kremer, S. Martiel, V. Villar, D. Wang, and J. Cruz-Benito, Pauli network circuit synthesis with reinforcement learning, [arXiv:2503.14448v1](https://arxiv.org/abs/2503.14448v1) (2025).

<span id="ref-19">[19]</span> IBM Quantum, [AI-powered transpiler passes](https://quantum.cloud.ibm.com/docs/en/guides/ai-transpiler-passes) (accessed 16 December 2026).

<span id="ref-20">[20]</span> Anthropic, [Designing more efficient quantum circuits with Claude](https://www.anthropic.com/research/designing-efficient-quantum-circuits) (16 October 2026).

<span id="ref-21">[21]</span> A. Gu, A. H. Kemeny, S. F. Yelin, and M. D. Lukin, [uncompute](https://github.com/andigu/uncompute/tree/64b5a13aa249f1360846657392e6c66817b26d0f), GitHub, commit 64b5a13aa249 (accessed 16 December 2026).

<span id="ref-22">[22]</span> Y. Sim, F. Berto, C. Hua, J. Park, and C. Kwon, LLM-driven algorithm design for quantum circuit synthesis based on binary decision diagrams, [arXiv:2609.05327v1](https://arxiv.org/abs/2609.05327v1) (2026).

<span id="ref-23">[23]</span> M. Saeedi, E. Richter, and P. Hartke, When close enough is not enough: Autoregressive drift in quantum circuit synthesis, [arXiv:2607.12780v1](https://arxiv.org/abs/2607.12780v1) (2026).

<span id="ref-24">[24]</span> C. Yu, V. Uotila, S. Deng, Q. Wu, T. Shi, S. Jiang, L. You, and B. Zhao, QUASAR: Quantum assembly code generation using tool-augmented LLMs via agentic RL, [arXiv:2510.00967v1](https://arxiv.org/abs/2510.00967v1) (2025).

<span id="ref-25">[25]</span> Qiskit, [qiskit_ibm_transpiler](https://github.com/Qiskit/qiskit-ibm-transpiler/tree/3aa0a9245ecce9184d9ecb850eb763e8af2f7a6a), GitHub, commit 3aa0a9245ecc (accessed 16 December 2026).

<span id="ref-26">[26]</span> D. Kremer, V. Villar, H. Paik, I. Duran, I. Faro, and J. Cruz-Benito, Practical and efficient quantum circuit synthesis and transpiling with reinforcement learning, [arXiv:2405.13196v2](https://arxiv.org/abs/2405.13196v2) (2025).

<span id="ref-27">[27]</span> C. Leite, [Blog by Clayton Leite: QMill sets a world record in quantum circuit compression](https://qmill.com/blog-by-clayton-leite-qmill-sets-a-world-record-in-quantum-circuit-compression/) (15 October 2025).

<span id="ref-28">[28]</span> R. Hill, [QMill Circuit Compression is Now Available on qBraid Lab](https://qbraid.com/press/qmill-circuit-compression-is-now-available-on-qbraid-lab) (16 July 2026).

<span id="ref-29">[29]</span> Haiqu, [Compression](https://docs.haiqu.ai/core_features/compression) (accessed 16 December 2026).

<span id="ref-30">[30]</span> Haiqu, [Haiqu Launches Agentic Quantum Operating System for Enterprise Applications R&D](https://haiqu.ai/blog/haiqu-launches-agentic-quantum-operating-system-for-enterprise-applications-r-d) (6 May 2026).

<span id="ref-31">[31]</span> P. Nation, D. Kremer, B. Johnson, and R. Mandelbaum, [Qiskit leads quantum software development kits in performance, testing shows](https://www.ibm.com/quantum/blog/qiskit-performance) (16 September 2024).

<span id="ref-32">[32]</span> Q-CTRL, [Fire Opal overview](https://docs.q-ctrl.com/fire-opal/discover/adopt/fire-opal-overview) (accessed 16 December 2026).

<span id="ref-33">[33]</span> Classiq Technologies Ltd., [Classiq Raises $110M in Largest-Ever Quantum Software Funding Round](https://www.globenewswire.com/news-release/2025/05/12/3078993/0/en/Classiq-Raises-110M-in-Largest-Ever-Quantum-Software-Funding-Round.html) (12 May 2025).

<span id="ref-34">[34]</span> Classiq Technologies Ltd., [IonQ, AMD and Qualcomm Ventures Join Classiq Strategic Up-Round](https://www.globenewswire.com/news-release/2025/11/13/3187136/0/en/ionq-amd-and-qualcomm-ventures-join-classiq-strategic-up-round.html) (13 November 2025).

<span id="ref-35">[35]</span> P. Hess, [Making AI-driven chip design affordable with open agent factories and distributed inference at scale](https://research.ibm.com/blog/open-agent-factories-and-distributed-inference-for-chip-design) (13 October 2026).

<span id="ref-36">[36]</span> W. Qiang and R. Gu, Synthesis of compact and expressive quantum-circuit optimizations, [Proc. ACM Program. Lang. **10**, 318 (2026)](https://doi.org/10.1145/3839450).

<span id="ref-37">[37]</span> IBM Quantum, [Qiskit MCP Servers](https://quantum.cloud.ibm.com/docs/en/guides/qiskit-mcp-servers) (accessed 16 December 2026).

<span id="ref-38">[38]</span> Qiskit, [Qiskit MCP Servers](https://github.com/Qiskit/mcp-servers/tree/b763581b5a2958a172092c02cc6ac32bcbd46be9), GitHub, commit b763581b5a29 (accessed 16 December 2026).

<span id="ref-39">[39]</span> Classiq, [Quantum Engineer Plugin](https://docs.classiq.io/user-guide/ai/quantum-engineer-plugin) (accessed 16 December 2026).

<span id="ref-40">[40]</span> R. Seidel, Automatic quantum function parallelization and memory management in Qrisp, in [6th International Workshop on Quantum Compilation, Berlin, Germany](https://quantum-compilers.github.io/iwqc2024/papers/IWQC2024_paper_16.pdf) (2024).

<span id="ref-41">[41]</span> Eclipse Qrisp, [qrisp.QuantumSession.compile](https://qrisp.eu/reference/Core/generated/qrisp.QuantumSession.compile.html) (accessed 16 December 2026).

<span id="ref-42">[42]</span> L. Burgholzer, T. Peham, and R. Wille, [MQT QCEC - A tool for Quantum Circuit Equivalence Checking](https://github.com/munich-quantum-toolkit/qcec/tree/c814e44658ef617c05b94219d0d46af0b8580a7d), GitHub, commit c814e44658ef (accessed 16 December 2026).

<span id="ref-43">[43]</span> L. Burgholzer and R. Wille, QCEC: A JKQ tool for quantum circuit equivalence checking, [Software Impacts **7**, 100051 (2021)](https://doi.org/10.1016/j.simpa.2020.100051).

<span id="ref-44">[44]</span> L. Burgholzer and R. Wille, Advanced equivalence checking for quantum circuits, [IEEE Trans. Comput.-Aided Des. Integr. Circuits Syst. **40**, 1810 (2021)](https://doi.org/10.1109/TCAD.2020.3032630).

<span id="ref-45">[45]</span> M. Vax, [Qmod-to-Qmod: A New Compiler Architecture](https://www.classiq.io/insights/qmod-to-qmod-a-new-compiler-architecture) (1 September 2026).

<span id="ref-46">[46]</span> T. Goldfriend *et al.*, Design and synthesis of scalable quantum programs, [arXiv:2412.07372v2](https://arxiv.org/abs/2412.07372v2) (2025).

<span id="ref-47">[47]</span> Quantinuum, [tket](https://github.com/Quantinuum/tket/tree/4a554cbc2699de2f95da18eb3c30ff0961bcc536), GitHub, commit 4a554cbc2699 (accessed 16 December 2026).

<span id="ref-48">[48]</span> S. Sivarajah, S. Dilkes, A. Cowtan, W. Simmons, A. Edgington, and R. Duncan, t|ket⟩: A retargetable compiler for NISQ devices, [Quantum Sci. Technol. **6**, 014003 (2021)](https://doi.org/10.1088/2058-9565/ab8e92).

<span id="ref-49">[49]</span> NVIDIA, [NVIDIA Expands Open Source CUDA-Q Platform for Fault-Tolerant Quantum Computing](https://nvidianews.nvidia.com/news/nvidia-expands-open-source-cuda-q-platform-for-fault-tolerant-quantum-computing) (14 September 2026).

<span id="ref-50">[50]</span> A. McCaskey, J. Lietz, A. Holmes, K. Nakaji, V. Kliuchnikov, Y. Hong, A. Wilson, A. Paz, B. Heim, B. Schmitt, and K. M. Svore, CUDA-Q Logical: Retargetable compilation for fault-tolerant quantum computing, [arXiv:2609.13388v1](https://arxiv.org/abs/2609.13388v1) (2026).

<span id="ref-51">[51]</span> D. Sierra-Sosa, B. Garcia-Zapirain, C. Marquez, and K. Garces, Quantum error management in practice: A cross-stack benchmark, [arXiv:2608.05202v1](https://arxiv.org/abs/2608.05202v1) (2026).

<span id="ref-52">[52]</span> IEEE Quantum Week, [QCE26 Technical Paper Schedule](https://qce.quantum.ieee.org/2026/qce26-schedule/paper-schedule/) (2026).

<span id="ref-53">[53]</span> R. Seidel, Automatic quantum function parallelization and memory management in Qrisp, [arXiv:2606.31837v1](https://arxiv.org/abs/2606.31837v1) (2026).

## 작성 및 검증 범위

**2026년 10월 19일 초판.** 이 날짜까지 공개된 논문과 기업 자료를 바탕으로 작성했습니다. 8–10절의 플랫폼 경쟁력과 미래 시나리오는 저자의 해석입니다. 같은 에이전트로 플랫폼을 비교하는 실험은 제안 단계입니다. 모델을 새로 훈련하거나 논문의 회로를 독립적으로 재현하지 않았고, 고객 환경에서 제품을 직접 평가하지도 않았습니다.

**2026년 12월 16일 개정.** 원 발행일과 근거 기준일을 유지했습니다. 가우스 함수 회로가 중간값을 줄이는 방법과 상대 위상이 중요한 이유를 풀어 쓰고, 자원 추정·GPU 모사·양자 장치 측정의 조건을 구분했습니다. Qrisp의 워크숍 발표와 QSymb의 정식 출판을 반영하고 원 논문과 코드의 판본을 밝혔습니다. 문서 열람일은 서지 확인 시점입니다. 제품에 관한 설명은 초판 당시를 기준으로 합니다.

초판과 개정판 모두 OpenAI Codex의 도움을 받았습니다. 초판의 정확한 모델 식별자는 남아 있지 않습니다. 이번 개정에서는 별도 에이전트들이 주요 논문과 기업 자료를 대조하고 한국어 본문을 감수했습니다. 별도의 문장 단위 사람 검토는 기록되지 않았습니다. 참여 역할과 모델 기록은 이 페이지의 작성 정보에서 확인할 수 있습니다.
