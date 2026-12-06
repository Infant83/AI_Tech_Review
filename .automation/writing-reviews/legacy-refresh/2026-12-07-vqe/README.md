# 2026년 12월 7일 순차 개편

대상: `2026-10-03_vqe-energy-subspaces-and-digital-validation`, 「VQE의 현재와 다음 단계: 에너지 최소화, 부분공간 계산, 디지털 검증」.

에이전틱 편집·저술팀(Agentic Editorial and Authoring Team, AEDAUT)이 최초 49편의 순서에 따라 한 편을 개정한다. 원 발행일·당시 근거 기준일 2026-10-03과 편집 개정·추가 대조일 2026-12-07을 구별한다. 이 기록의 원고·후보 감수와 실제 배포 확인은 별개다.

한영 설명에서 Rayleigh–Ritz 관계와 QPE의 위상 축적을 구체화하고, 문맥상 불필요하게 반복된 보편 명제 부정을 줄였다. 기존 13개 본문 구획과 읽기 안내, 수식 9개, 400스핀·두 스핀 설명 예제와 인터랙티브 기능을 보존한다. 제목·부제와 한영 허브 요약은 본문과 맞아 유지한다. 기존 표지·도표를 유지하며 없는 PDF·새 언어판·영상은 추가하지 않는다.

참고문헌 20건은 본문 최초 인용 순서로 배치하고 원제·전저자·정식 출판 정보와 읽은 판본을 정리했다. Peruzzo·Huggins·Gonthier·ADAPT의 축약된 제목, QSE의 출판 저자명, iQCC·SQD 출판 정보를 바로잡았다. HI-VQE·SKQD·Deep QSCI의 전체 저자와 원제를 적고 SKQD v3를 고정했다. 수치 조건은 기존 논문 판본과 일치했으며 새 연구 결과를 추가하지 않았다. IBM·DecaQ 현행 문서는 이번 재확인 날짜를 표시한다.

독립 기초 VQE 원문·APS 감수, 부분공간 원문·APS 감수, 한영 문체 감수와 작성·통합을 별도 AI 에이전트가 맡았다. 실제 기록된 모델·추론 강도는 [공개용 모델 기록](ai-model-provenance.json)에 둔다. 최초 작성 모델은 소급 추정하지 않는다. 빌더는 저장한 공개용 기록만 렌더하며 세션·설정 파일을 조회하지 않는다. [원문 감수](source-review-summary.json)·[기초 과학 최종 감수](final-foundations-acceptance.json)·[부분공간 최종 감수](final-subspaces-acceptance.json)·[문체 최종 감수](final-prose-acceptance.json)·[빌더 정적 감수](builder-independent-review.json)에 실제 범위를 구별했다.

기존 검증 코드를 다시 실행해 4스핀 조밀 대각화, 400스핀 항 수·곱상태 에너지, 두 스핀 분석해와 HI-VQE 표의 차이를 확인했다. 이 계산은 설명 예제 검증이며 회사 엔진·전자구조·양자 장치·OLED 소자 결과의 독립 재현이 아니다. DecaQ 첨부 백서 전문은 여전히 확보하지 못했다. Tilly 리뷰는 초록·출판 서지 범위로 확인했으며 전문을 읽었다고 기록하지 않는다. 사람 독자 평가나 문장 단위 사람 검토를 수행하지 않았다.

과거 제호 표시 변경의 두 HTML 해시는 실제 기준 배포본과 정확히 이어지는 이번 내용 개정 선언으로 관리한다. 다른 표시 변경 선언을 보존하며 [전환 기록](declaration-transition-review.json)에 대조했다. 공개 배포·HTTPS·화면·자료 보존 결과는 검증을 마친 뒤 별도 기록한다.

후보의 현재 모델·역할 공개도 별도로 대조했다. 현재 모델 필드는 이번 개정의 GPT-6.1 Sol·ultra만 나타내고, 최초 작성 모델 미확인은 별도 이력으로 남긴다. 실제 네 참여자를 네 역할 행으로 등록해 목록의 인원수와 본문의 공개가 일치한다. [등록 정보 최종 감수](metadata-correction-acceptance.json)에 검증 범위를 기록했다.

## 실제 배포 확인 · 2026-12-07

소스 `159eb94eb5e54152df673cf9deb57c26cbc24ef7`의 [실제 워크플로](https://github.com/Infant83/AI_Tech_Review/actions/runs/47674473313)에서 build·deploy·recovery-copy·notify-readers 네 작업이 모두 성공했다. 실제 검사는 1523건 중 1514건 통과·9건 제외·실패 0건이다. 독자 목록 110건을 동기화했으며 새 기사·대기 이벤트는 각각 0건이다. 기존 최신 세 복구 사본 보존을 실제 CI 기록과 공급자 메타데이터로 확인했으며 전체 파일을 별도로 내려받거나 복원하지 않았다.

[한국어](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/)·[English](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/en/)를 포함해 21개 공개 파일의 봉인 해시를 확인했다. release 앞뒤 두 요청은 같은 소스를 가리켰다. 총 22개 고유 경로·23회 요청이며 한영 1280·390px 화면, 양방향 언어 이동과 가로 넘침 부재를 실제 브라우저에서 확인했다.

누적 35/49편을 마쳤다. 원 발행일·근거 기준일 2026-10-03과 편집 개정일 2026-12-07을 구분하며 기존 자산과 모든 아카이브·PDF를 보존했다. 없는 PDF와 새 언어판·표지·영상은 만들지 않았다. 다음 대상은 `2026-10-06_quantum-quasiparticles-and-structured-computation`이며 이번 회차에는 진행하지 않는다. [CI](ci-independent-review.json)·[HTTPS](live-verification.json)·[화면](browser-live-review.json)·[자료 보존](candidate-independent-continuity.json)·[완료](publication-completion.json)에 확인 범위와 제한을 기록했다.
