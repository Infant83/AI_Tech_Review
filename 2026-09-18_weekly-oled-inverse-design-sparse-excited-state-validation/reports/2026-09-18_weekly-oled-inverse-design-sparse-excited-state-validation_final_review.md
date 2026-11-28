---
title: "희소한 여기상태 조건을 겨냥한 분자 역설계의 검증 기준"
subtitle: "2026년 9월 11–17일 연구 동향 | 생성 공간, 삼중항 환경, DMRG·에이전트 검증과 VQE 누설"
type: final review
author: "Hyun-Jung Kim"
date created: 2026-09-18
date modified: 2026-11-29
status: checked
language: ko
canonical url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/
alternate ko url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/
alternate en url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/en/
alternate x-default url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/
social image url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/sparse_excited_state_validation_hero-web.webp
tags:
  - OLED
  - molecular-inverse-design
  - excited-states
  - singlet-fission
  - triplet-coherence
  - DMRG
  - molecular-generation
  - VQE
---

# 희소한 여기상태 조건을 겨냥한 분자 역설계의 검증 기준

단일항 분열에서는 빛을 흡수한 분자의 단일항 여기가 두 삼중항 여기로 전환된다. 이 과정에 유리한 분자를 찾으려면 바닥상태의 구조뿐 아니라 여러 여기상태의 에너지 관계를 함께 계산해야 한다. Lv 등의 연구는 이 조건을 분자 생성과 예측에 반복해서 반영했다. 약 1억 개 구조를 생성한 뒤 예측 에너지와 합성 접근성으로 선별하고, 그 집합의 무작위 표본에서 90.8%가 TDDFT 에너지 기준을 충족했다고 보고했다. <span class="citation">[<a href="#ref-1">1</a>]</span>

OLED 분자 역설계에도 여러 여기상태를 함께 다뤄야 하는 어려움이 있다. 작은 단일항–삼중항 에너지 차이만으로 발광 효율이나 안정성을 정할 수는 없다. 전하가 이동한 상태와 분자 안에 국소화된 상태의 성격, 빛을 방출할 확률, 주변 분자와의 상호작용이 함께 중요하다. 이 리뷰는 2026년 9월 11–16일 공개된 프리프린트 여덟 편을 통해, 후보를 많이 생성한 다음 어떤 계산과 조건을 확인할지 검토한다. 과학적 근거 기준일은 원 발행 당시인 9월 17일이다.

![다수의 개념적 분자 후보가 계산 검증층을 지나 소수로 좁혀지고 중앙의 단일항 여기가 두 삼중항 여기로 전환되는 장면](../artifacts/sparse_excited_state_validation_hero-web.webp)

*그림 1. 원 발행 때 제작한 개념 일러스트. 후보 선별, 단일항 분열, 주변 핵스핀을 상징적으로 표현했다. 특정 분자의 정확한 구조나 측정한 재료 조직을 재현한 그림은 아니다. 이번 개정에서는 원 이미지를 유지했다.*

기존 영문 기술 브리프는 [PDF로 열거나 내려받을 수 있다](../artifacts/oled_inverse_design_weekly_brief_2026-09-18.pdf). PDF도 이번 정정과 작성 정보를 반영한 판본이다.

![선정한 여덟 논문을 OLED 역설계와의 관련성 및 검증 수준으로 배열한 근거 지도](../artifacts/evidence_map.svg)

*그림 2. 원 발행의 정성적 근거 지도. 위치는 OLED 설계 과정과의 관련성, 각 논문이 확인한 근거의 범위를 나타낸다. 논문 간 성능 순위는 아니다. 선정한 여덟 편은 근거 기준일 당시 모두 프리프린트였다. <span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>, <a href="#ref-3">3</a>, <a href="#ref-4">4</a>, <a href="#ref-5">5</a>, <a href="#ref-6">6</a>, <a href="#ref-7">7</a>, <a href="#ref-8">8</a>]</span>*

## 단일항 분열 후보 90.8%의 분모

Lv 등의 생성기는 에너지 계산을 통과한 분자를 다음 학습에 추가한다. 예측기는 가장 낮은 단일항 상태 S₁과 두 삼중항 상태 T₁, T₂의 에너지를 추정한다. 목표 조건은 E(S₁) ≥ 2E(T₁), E(T₂) ≥ 2E(T₁), E(T₁) ≥ 1.1 eV이다. 마지막 값은 저자들이 염두에 둔 실리콘 태양전지의 띠틈과 관련된 조건이다. 이를 OLED 발광체의 공통 설계 기준으로 적용해서는 안 된다. <span class="citation">[<a href="#ref-1">1</a>]</span>

대규모 선별에서는 약 1억 개 생성 구조 가운데 예측 에너지 기준을 만족한 약 8,500만 개를 먼저 남겼다. 이어 DeepSA 점수가 0.5보다 큰 약 2,800만 개를 골랐다. **무작위 1% 표본은 이 두 필터를 통과한 집합에서 추출했다.** 그 275,582개를 Tamm–Dancoff 근사(TDA)를 적용한 ωB97X-D/6-31G(d) TDDFT로 계산해 250,138개가 에너지 기준을 충족했다. 90.8%는 이 표본에 대한 비율이다. 반복 학습 중 확보한 후보와 합치고 중복을 제거한 최종 데이터베이스에는 283,559개가 등록됐다.

이 결과는 계산 기준을 만족하는 분자를 생성 과정에서 농축할 수 있다는 근거다. 다만 DeepSA의 합성 접근성 점수는 실제 반응경로나 합성 성공을 확인한 결과가 아니다. TDDFT 표본 검사도 해당 계산법의 체계적 오차를 평가하지는 않는다. 저자들이 조건 충족과 연관 지은 `CN([O])N(C)[O]` 부분구조 역시 학습 집합에서의 통계적 관계로 해석해야 한다. 특정 부분구조의 효과가 다른 분자 골격이나 응집 상태에서도 유지되는지는 별도 계산과 실험이 필요하다.

## 삼중항의 위상 결맞음과 주변 핵스핀

분자를 고립시켜 계산할 때 생략한 상호작용이 재료 안에서는 중요해질 수 있다. Păunică와 Bayliss는 para-terphenyl 결정에 도입한 pentacene의 삼중항을 대상으로, 분자와 주변 핵스핀이 Hahn echo의 감쇠에 기여하는 정도를 계산했다. 핵스핀 묶음의 영향을 순차적으로 포함하는 generalized cluster-correlation expansion을 사용했다. <span class="citation">[<a href="#ref-2">2</a>]</span>

자기장이 없을 때는 pentacene 내부의 핵 약 여섯 개가 주요 감쇠 원인이었다. 분자 평면의 법선 방향으로 1 T 자기장을 가한 계산에서는 주변 약 45개 분자에 속한 수소 약 600개를 포함해야 했다. 이 조건에서 주변 분자의 핵스핀만 고려한 위상 결맞음 시간 T₂는 약 8.9 μs로 전체 계산과 비슷했고, pentacene 내부의 핵만 고려하면 약 65 μs였다. 영자기장 분할 계수 D가 커질수록 T₂가 길어진다는 결과는 해당 논문의 **자기장이 없는 계산**에 관한 것이다.

T₂는 스핀의 위상 관계가 유지되는 시간이다. OLED에서 삼중항 점유수가 줄어드는 수명이나 역계간 전이율과는 다른 물리량이다. 따라서 이 수치를 OLED 수명 예측에 대입할 수는 없다. 이 연구가 설계에 보태는 관점은 주변 물질의 선택이다. 분자 자체의 전자구조와 함께, 어떤 호스트에 넣었고 어떤 상호작용을 포함했는지 기록해야 서로 다른 계산을 비교할 수 있다.

## DMRG의 계산 크기를 줄이려면

여러 전자배치가 비슷하게 기여하는 분자는 저렴한 계산의 여기 에너지를 신뢰하기 어렵다. Golub과 Veis는 밀도행렬 재규격화군(DMRG) 계산에 기계학습 보정을 결합했다. DMRG에서 결합 차원 D는 전자 얽힘을 표현할 수 있는 크기를 정한다. 여기의 D는 앞 절의 스핀 분할 계수와 다른 기호다. 작은 D 계산의 절단 오차와 얽힘 정보를 이용해, 큰 D로 계산한 단일항 여기 에너지를 추정했다. <span class="citation">[<a href="#ref-3">3</a>]</span>

검증에는 octacene의 활성공간 (34전자, 34궤도)와 aza-[4]triangulene의 (36전자, 33궤도) 등이 포함됐다. Octacene에서는 D < 200인 경우를 제외하면 약 1 mHa 이내의 보정 정확도를 보고했다. Ovalene, aza-[4]triangulene, diazadibenz chrysene에서는 작은 D에서 약 6 mHa였던 오차가 D ≈ 200–500에서 약 1.6 mHa로 줄었다. 비교할 만한 정확도를 보정 없는 DMRG로 얻으려면 분자에 따라 D ≈ 3,000–8,000이 필요했다.

학습 집합과 얽힘 양상이 다른 bis(phenalenyl)은 보정이 어려웠다. 큰 D 기준값으로 외삽하는 방법이므로, 정한 활성공간 바깥의 상관 효과나 실험값까지 자동으로 보정하는 것은 아니다. OLED 후보 선별에 활용한다면 모든 분자에 일률적으로 적용하기보다, 전하이동 상태와 국소 여기 상태가 섞이거나 다중참조 성격 때문에 TDDFT 결과가 불안정한 경우를 골라 재계산하는 편이 합리적이다.

## QALPA가 탐색한 물성 영역과 분자 크기

Hanna 등의 QALPA는 3차원 분자를 생성하는 확산모델에 능동학습을 결합한다. 회전·이동·반사에 대해 일관된 E(3) 대칭성을 갖는 기존 생성모델을 활용하고, 생성 구조를 계산해 다음 탐색에 반영한다. 저자들은 유연한 분자의 여러 배좌를 포함하는 alloQM을 구축했다. 241개 분자의 6,253개 배좌를 DFTB3와 다체 분산 보정(MBD)으로 계산한 자료다. <span class="citation">[<a href="#ref-4">4</a>]</span>

AlloQM과 QM7-X를 결합한 alloQMX는 47,790개 배좌를 담는다. 이 자료를 사용한 여섯 차례의 능동학습에서는 다체 분산 에너지와 HOMO–LUMO 간격을 탐색 좌표로 삼았다. 합성 접근성 지표 SA < 5, 두 물성의 목표값 대비 상대오차가 각각 15% 미만이라는 선별 조건을 통과한 추가 분자는 169개였다. SA는 계산 지표이며 합성 실증과 구분해야 한다.

H, C, N, O, P, S, Cl과 최대 78원자라는 범위는 **alloQM 데이터셋**을 설명한다. QALPA 전체의 생성 한계는 아니다. QM7-X와 Aquamarine을 사용한 별도 실험에서는 최대 102원자를 목표로 했다. 서로 다른 학습 자료와 시험 조건을 한 결과로 합치지 않는 것이 중요하다.

OLED 설계로 확장하려면 HOMO–LUMO 간격과 함께 실제 여기상태를 학습해야 한다. S₁·T₁ 에너지, 전하이동 성격, 배좌에 따른 변화를 목표로 삼고 매 학습 단계에서 같은 TDDFT/TDA 조건으로 라벨을 계산하는 방안을 생각할 수 있다. 이는 이 리뷰의 적용 제안이다. 해당 논문이 이 OLED 계산을 수행한 것은 아니다.

## 다중참조 계산 에이전트에 어떤 정보를 줄 것인가

Lee와 Rondinelli는 LLM 에이전트가 활성공간과 상태 평균을 정하고 ORCA 계산을 실행·분석하도록 했다. 결과는 QUESTDB의 수직 전이 558개와 비교했다. 에이전트가 계산을 끝냈더라도 목표 전이와 상태의 대응을 확인하지 못하면 정확도 평가에서 제외했다. 따라서 평균절대오차(MAE)는 **상태가 대응된 전이**에서의 값이고, coverage는 전체 558개 중 평가할 수 있었던 비율이다. <span class="citation">[<a href="#ref-5">5</a>]</span>

단계별 판단 지침을 추가하지 않은 기준 설정은 139개(24.9%)를 평가했고 MAE는 0.373 eV였다. 단계별 판단 지침을 제공하면 246개(44.1%), 0.339 eV였다. 문헌의 활성공간과 상태 평균 정보를 충분히 제공한 재현 설정에서는 378개(67.7%)와 0.023 eV를 보고했다. 마지막 오차는 주어진 계산 절차를 재현한 조건에서의 기준 계산 대비 차이다. 에이전트가 독자적으로 계산법을 발견한 정확도로 해석해서는 안 된다.

이 결과는 자동화할 계산 절차를 구체적으로 작성할 필요를 뒷받침한다. 활성공간 선택, 실패한 작업의 재시도, 상태 대응 기준을 판본별로 관리하고, 계산을 완료한 비율과 기준값에 대한 오차를 함께 제시해야 한다. 검토한 v1의 코드·데이터 공개 문구는 아직 임시 표시였으며, 이번 리뷰에서 저자의 실행 코드를 확보하거나 계산을 재현하지 않았다.

## 조각을 붙이는 생성모델의 성능 지표

Nguyen 등의 Fraglingo는 다음에 붙일 분자 조각과 결합 위치를 함께 예측한다. 성장 중인 분자를 현재 결합 위치를 기준으로 표현하고, 학습한 연속 표현에 가까운 조각을 검색해 연결한다. BFE는 BRICS로 나눈 조각에 byte-pair encoding을 적용하는 분절 방식이다. <span class="citation">[<a href="#ref-6">6</a>]</span>

학습 분자 1만 개, 조각 어휘 500개, 매개변수 약 640만 개인 조건에서 BFE 모델은 RDKit이 유효한 분자 표현으로 처리한 비율 100%를 기록했다. 일곱 물성을 모두 허용폭 안에 맞춘 Joint@1×는 69.65%, 허용폭을 두 배로 한 Joint@2×는 97.75%였고, 평균적으로 7개 중 6.56개를 만족했다. 엄격한 허용폭은 logP ±1, 분자량 ±50 Da, 약물 유사성 지표 QED ±0.15, 극성 표면적(TPSA) ±20 Å², 수소결합 주개 수 ±1·받개 수 ±2, 회전 가능한 결합 수 ±2이다. 이 수치들은 여기상태나 반응경로의 성공률을 뜻하지 않는다.

학습을 다시 하지 않고 조각 라이브러리를 500개에서 2,000개로 늘릴 수도 있었다. 다만 평균 물성 만족 개수는 6.56개에서 6.16개로 줄었다. 조각 선택의 대조학습 목적함수를 평균제곱오차로 바꾸는 시험에서는 Joint@1×가 26.85%였다. 학습 분자를 10만 개에서 100만 개로 늘린 비교에서도 동시 물성 제어가 일관되게 개선되지는 않았다. 분자 수와 조각 수를 늘리는 것만으로 목표 조건을 더 정확히 맞추지는 못한 셈이다.

실제 합성 가능한 조각과 반응을 어휘로 정하고, 결합에 따른 비틀림과 여기상태 예측의 불확실성을 함께 평가하는 후속 연구를 검토할 수 있다. 현재 결과는 그 연구를 위한 생성 방법과 시험 조건을 제공한다.

## TDDFT 라벨에는 응답 계산의 일관성도 필요하다

Moldabekov 등은 비국소 교환–상관 퍼텐셜을 사용하는 TDDFT의 응답을 살폈다. 궤도에 의존하는 퍼텐셜과 응답 커널을 일관되게 취급하지 않으면, 더 정교한 함수형을 쓰고도 스펙트럼이 나빠질 수 있다. 상온 fcc 알루미늄의 운동량 전달 q = 0.93 Å⁻¹ 조건에서는 보정 전 r2SCAN과 HSE06의 플라스몬 에너지 이동이 실험값을 1.5 eV 이상 과대평가했다. <span class="citation">[<a href="#ref-7">7</a>]</span>

저자들은 비국소 Kohn–Sham 해밀토니안에 맞는 f-sum 규칙을 회복하도록 커널 보정항을 도입했다. Al·Si·C와 웜 덴스 상태의 알루미늄의 X선 톰슨 산란·전자 에너지 손실 스펙트럼을 비교했으며, GPAW 구현에서 추가적인 점근 계산비용이 들지 않는다고 보고했다. 검증한 것은 주기적 물질의 집단적 밀도 응답이다. 이 1.5 eV를 분자 여기 에너지의 일반 오차로 사용할 수는 없다.

생성모델이 학습한 계산값을 평가할 때도 함수형 이름만 기록해서는 부족하다. 퍼텐셜, 응답 커널, 유사퍼텐셜의 조합과 관련 보존 규칙의 검사를 함께 기록해야 계산 오차의 원인을 추적할 수 있다.

## VQE의 조건부 에너지와 전자 수 보존

Chen의 VQE 연구는 최적화한 에너지와 준비한 상태가 서로 다른 조건을 만족할 수 있음을 다룬다. 목표 전자 수를 갖는 부분공간으로의 사영을 P라고 하면, 누설 확률은 Λ = 1 − ⟨ψ|P|ψ⟩이다. 사영 에너지는 그 부분만 남기고 확률을 다시 정규화한 E<sub>proj</sub> = ⟨ψ|PHP|ψ⟩/⟨ψ|P|ψ⟩이다. 분모가 0이면 이 값은 정의되지 않는다. 좋은 사영 에너지를 얻더라도 목표 전자 수의 상태를 높은 확률로 준비했다는 보장은 없다. <span class="citation">[<a href="#ref-8">8</a>]</span>

계산은 STO-3G와 Jordan–Wigner 변환을 사용한 잡음 없는 상태벡터 모사다. 네 분자 모두 8큐비트로 표현했지만 활성공간은 같지 않다. H₄는 4전자·4공간궤도 전체를 사용했다. H₆와 BeH₂는 가장 낮은 이중 점유 궤도를 동결한 (4전자, 4궤도), LiH는 같은 방식의 (2전자, 4궤도)다. 이 세 분자는 동결한 궤도 다음의 네 공간궤도만 활성공간에 유지했다. 사영은 저장된 상태벡터에서 계산했으며, 별도 물리 회로로 구현한 결과가 아니다.

BeH₂와 LiH에서는 각각 200개 매개변수 최적화 결과가 모두 1.6 × 10⁻³ Ha의 화학적 정확도 안에 들었지만, 평균 누설 확률은 각각 0.398과 0.426이었다. H₄의 30매개변수 hardware-efficient 회로에서는 평균 누설이 0.9574, 평균 사영 에너지 오차가 0.0818 Ha였다. 이 H₄ 결과는 화학적 정확도에 도달하지 않았다. 전자 수를 보존하는 UCC 계열은 누설을 구조적으로 막지만, 그 제약만으로 에너지 정확도까지 정해지지는 않는다.

적응형 생성자 선택은 H₄ 사슬의 생성자 수 m = 16에서 한 번에 고르는 방식보다 평균 사영 오차를 9.49 × 10⁻⁴ Ha에서 1.45 × 10⁻⁴ Ha로 줄였다. 여기서 200회는 서로 독립적인 적응형 회로 구성 200회가 아니다. 분자와 생성자 수마다 한 번 구성한 순서를 고정하고 저장된 매개변수를 조금씩 바꿔 최종 최적화를 반복했다. 선택 과정과 초기값, 최적화 절차가 달라 전체 계산 예산이 같은 비교로 볼 수 없다.

향후 분자 활성공간에 VQE를 적용한다면 원 에너지와 사영 에너지, 전자 수·스핀 보존, 회로 깊이, 측정 횟수, 고전 기준 계산을 함께 제시해야 한다. 이 논문의 수치는 실제 양자장치의 잡음·측정·배선 비용을 평가한 결과와 구분한다.

## 후보를 고른 다음의 계산 계획

![분자 조각 생성과 저비용 선별, 여기상태 재계산, 다중참조 검증, 호스트 환경 평가를 연결한 제안 절차](../artifacts/proposed_workflow.svg)

*그림 3. 선정 문헌을 바탕으로 원 리뷰에서 제안한 OLED 역설계 절차. 각 논문의 결과를 연결한 연구 계획이며, 이 전체 과정을 수행해 얻은 실험 결과는 없다.*

먼저 전자 주개–받개 골격 12–24종을 정하고, 반응 가능한 조각의 연결로 1,000–5,000개 후보를 만드는 소규모 시험을 제안한다. xTB/DFTB로 구조를 최적화하고 보정한 여기상태 예측기를 사용해 S₁, T₁, 단일항–삼중항 간격 ΔE<sub>ST</sub>, 진동자 세기, 전하이동·국소 여기 성격을 함께 선별한다. 여기서 진동자 세기는 광학 전이의 세기를 나타낸다.

상위 1%는 같은 배좌 집합과 TDDFT/TDA 조건으로 다시 계산한다. 예측이 불확실하거나 상태의 에너지 순서가 바뀌는 10–20개는 DMRG와 기계학습 보정 또는 다중참조 계산으로 확인한다. 학습·검증 집합은 분자 골격과 연결 모티프를 기준으로 나눠, 비슷한 분자가 양쪽에 포함돼 생기는 낙관적인 평가를 줄인다. 호스트 2–3종과의 조합에서는 분자 간 거리와 비틀림을 바꾸고 초미세 상호작용·스핀–궤도 결합의 관련 지표를 조사한다.

이 숫자들은 원 리뷰가 제안한 시험 규모다. 계산이나 합성을 실행했다는 뜻이 아니다. 각 단계에서 남은 후보 수, 학습 분포에서 벗어난 정도, 실패한 계산, 확인 가능한 합성경로를 기록하면 어느 조건 때문에 후보가 탈락했는지 구분할 수 있다. 이후 합성·소자 평가에 넘길 후보도 이 기록을 근거로 정한다.

선정한 여덟 편은 생성 모델, 계산값의 정확도, 환경과 자동화의 여러 문제를 다룬다. OLED 발광체의 합성, 열화와 작동 수명, 실제 양자장치에서의 설계를 검증한 문헌 묶음은 아니다. 다음 연구의 우선순위는 새로운 생성 구조를 더 확보하는 데만 두기보다, 현재 유망한 후보가 계산법·배좌·호스트를 바꿔도 목표 조건을 유지하는지 확인하는 데 둘 만하다.

## 참고문헌

<ol class="references">
<li id="ref-1">L. Lv, L. Fu, S. Zhou, L. Zhao, and J. Zhao, Navigating sparse singlet fission chemical space: An intelligent generative-predictive paradigm, <a href="https://arxiv.org/abs/2609.15136v1">arXiv:2609.15136v1 (2026)</a>.</li>
<li id="ref-2">E. Păunică and S. L. Bayliss, Understanding the spin coherence of molecular photoexcited triplet states from first principles, <a href="https://arxiv.org/abs/2609.16851v1">arXiv:2609.16851v1 (2026)</a>.</li>
<li id="ref-3">P. Golub and L. Veis, Fast and accurate excitation energies from density matrix renormalization group calculations improved by machine learning, <a href="https://arxiv.org/abs/2609.12616v1">arXiv:2609.12616v1 (2026)</a>.</li>
<li id="ref-4">M. Hanna, J. Cremer, Z. Erarslan, and L. Medrano Sandonas, QALPA: Property-guided diffusion modeling for efficient exploration of chemical spaces of flexible molecules, <a href="https://arxiv.org/abs/2609.16527v1">arXiv:2609.16527v1 (2026)</a>.</li>
<li id="ref-5">V. C. Lee and J. M. Rondinelli, Can autonomous LLM agents execute multireference quantum chemistry calculations?, <a href="https://arxiv.org/abs/2609.13357v1">arXiv:2609.13357v1 (2026)</a>.</li>
<li id="ref-6">T. Nguyen, J. Kim, Z. Wang, and H. Ji, Fraglingo: Molecular design via attachment-aware autoregressive fragment generation, <a href="https://arxiv.org/abs/2609.13519v1">arXiv:2609.13519v1 (2026)</a>.</li>
<li id="ref-7">Z. A. Moldabekov, M. Pavanello, T. D. Gawne, J. Vorberger, and T. Dornheim, Nonempirical time-dependent density functional theory framework for nonlocal exchange–correlation potentials, <a href="https://arxiv.org/abs/2609.18584v1">arXiv:2609.18584v1 (2026)</a>.</li>
<li id="ref-8">Y.-C. Chen, Energy is not enough: Leakage-aware ansatz criterion for variational quantum eigensolvers, <a href="https://arxiv.org/abs/2609.13521v1">arXiv:2609.13521v1 (2026)</a>.</li>
</ol>

## 작성·검증 및 수정 기록

Agentic Tech Review Letters(ATRL). 책임 편집자: 김현중(Hyun-Jung Kim). 원 발행일은 2026년 9월 18일, 당시 근거 기준일은 9월 17일이다. 원 발행에는 OpenAI Codex를 사용했으나 정확한 모델 식별자는 보존되지 않았다. 당시 단일 에이전트 작성·검증과 표지 제작 기록은 과거 판본의 이력으로 유지한다.

2026년 11월 29일 편집부(AEDAUT)가 선정된 여덟 논문의 고정 v1을 다시 대조하고 한영 문체·서지를 개정했다. 단일항 분열 90.8%의 분모, QALPA 데이터셋의 78원자 범위, DMRG와 VQE의 활성공간, 자기장 및 최적화 반복 조건을 명확히 했다. 다중참조 에이전트 논문의 시도 횟수별 42%·75%는 v1의 분모 설명이 일치하지 않아 이 판본에서 제외했다. 원 논문의 수치를 새 실험 결과로 갱신한 것이 아니며, 9월 이후 연구를 추가한 개정도 아니다.

이번 편집·독립 원문 대조·문체 감수·PDF 및 게시 검증에는 OpenAI Codex의 gpt-6.1-sol, 추론 강도 ultra를 사용했다. 실제 참여 역할과 대조 범위는 별도 개정 기록에 남겼다. 공식 코드 일부는 정적으로 확인했으며 전자구조 계산·생성 모델·VQE를 독립 실행하지 않았다. 소자 실험, 사람의 문장 단위 검토나 독자 평가는 수행하지 않았다. 새 표지나 영상도 제작하지 않았다.
