# 양자 큐비트 플랫폼의 현재와 확장 과제

Tomer Itelson의 중성원자 입문 글을 출발점으로 트랩트 이온, 중성원자, 초전도 회로, 보소닉 부호화, 반도체 스핀, 광자, 결함 중심, Majorana 및 분자를 비교한 한국어 상세 리뷰입니다. 확인 기준일은 2026년 10월 19일입니다.

- [읽기용 HTML](reports/2026-10-19_quantum-qubit-platforms_final_review.html)
- [리뷰 원문](reports/2026-10-19_quantum-qubit-platforms_final_review.md)
- [구현 계층 개념도](artifacts/qubit_layers.svg)
- [물리 원리 도식](artifacts/qubit_mechanisms.svg)
- [원자 포획과 내부 상태와 얽힘](artifacts/atomic_physics.svg)
- [Transmon과 fluxonium의 에너지 모형](artifacts/circuit_energy_models.svg)
- [Dual-rail과 cat과 GKP와 tetron의 부호 공간](artifacts/qubit_encoding_spaces.svg)
- [새 물리 그림의 출처·모형·검산 조건](notes/physics_figure_notes.json)
- [성과 판독 기준 도식](artifacts/evidence_requirements.svg)
- [마요라나 성과와 검증 과제 도식](artifacts/majorana_evidence.svg)
- [마요라나 도식의 출처·측정 조건](notes/majorana_evidence_notes.json)
- [중성원자 장시간 오류정정 그래프](artifacts/toric_long_run.svg)
- [대표 일러스트](artifacts/qubit_platforms_hero_v1.webp)
- [일러스트 생성 프롬프트와 검수 기록](artifacts/hero_imagegen_manifest.json)
- [도표의 수치와 출처 및 해석 조건](notes/scientific_figure_notes.json)
- [출처 목록](notes/source_links.json)

논문마다 물리 큐비트와 논리 큐비트, 오류검출과 반복 오류정정, 후선택과 채택률, 실험과 시뮬레이션을 구분합니다. 온라인 공개일과 권호 연도가 다른 경우도 병기했습니다. Nature의 2026년 Majorana 관련 Matters Arising와 Reply를 함께 반영했습니다.

마요라나는 서로 다른 장치의 패리티 수명과 결맞는 제어를 구분하고, 2026년 7월 실험과 10월 이론·심사 상태 갱신까지 반영했습니다. 플랫폼별 비중은 가까운 실현 가능성과 성공 시 파급력에 따라 조정했습니다. 민간 조달·공모 자금·정부 지원·제조시설은 공식 공시와 발표에 근거한 선별 사례로, 기술 성능과 별도로 평가합니다.

각 플랫폼의 두 상태, 유효 해밀토니안과 근사, 단일·이중 큐비트 제어, 판독을 원형 논문에 근거해 보강했습니다. 새 회로 그림의 에너지는 명시한 매개변수의 설명용 수치 계산이며 장치 측정 자료가 아닙니다. Cat 기저, GKP 정규화, dual-rail 손실 검출, tetron 고정 패리티의 관례를 본문과 그림에서 통일했습니다.

공개 경로는 [AI Tech Review 리뷰 페이지](https://infant83.github.io/AI_Tech_Review/reviews/2026-10-19_quantum-qubit-platforms/)입니다. 표지 일러스트, 직접 제작한 개념도, 같은 논문 안의 적합값을 재도식화한 그래프를 구분합니다.

## 2026-12-17 개정

[Agentic Tech Review Letters 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-19_quantum-qubit-platforms/)은 2026-10-19의 원 발행일과 근거 기준일을 유지한다. 원자를 보충하는 일과 정보를 복구하는 일의 차이에서 출발해, 부호의 크기와 실행 시간에 따라 오류 억제의 효과를 비교하는 조건을 다듬었다. 탄화규소 논문의 출판일을 정정하고 이온의 논리 T 게이트에 관한 사전공개본과 이후 출판본의 추정값을 구분했다.

초판의 [출처 주소 122개](notes/source_links.json)와 [당시 검수 기록](notes/content_check.json)은 보존했다. [개정판 출처 대응표](notes/references-20261217.json)는 원래 주소의 순번을 본문과 캡션에 처음 인용한 순서대로 매긴 106개 서지 항목에 연결한다. [모델 설정 기록](artifacts/ai-model-provenance-20261217.json)은 개정에 참여한 역할에 적용된다. 표지와 그림, 허브 소개는 유지했다.
