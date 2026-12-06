# Daily Quantum Brief · 2026년 12월 6일 공개 편집판

원호·웹 작성·추가 근거 기준일은 2026-12-06이다. 원 과학 본문 2쪽에 계산 조건·개정 기록과 정식 참고문헌 2쪽을 더한 공개판이다. 원 제호·저자 메타데이터 Daily Quantum Brief와 과학 URI 8개를 보존했다. 공개판 책임 편집자는 김현중이며 에이전틱 편집·저술팀(Agentic Editorial and Authoring Team, AEDAUT)이 AI 보조로 편집·저술했다. 외부 원 DQB의 제작 모델과 이번 작업의 [역할별 모델 기록](artifacts/ai-model-provenance.json)은 구별한다.

[D’Anna 등](https://arxiv.org/abs/2507.01883v2)의 5×4 하드코어 보손 격자에서, Jy/Jx=1·T=1.2의 점유수 평균절대오차는 실제 H1 압축 회로가 0.0062, Trotter 잡음 에뮬레이터가 0.073이었다. 입자수 조건을 통과한 표본은 각각 48.0%·14.7%다. 같은 칩에서 두 회로를 실행한 시험과 구별하며, 30×30은 별도 고전 수치 계산이다. 저널 서지·12월 4일 발행일은 Crossref로, 방법·표 II 수치는 저자 v2로 확인했다. 출판사 본문과 저자판의 일치는 직접 검증하지 않았다.

동반 자료에서는 관측량 중심 텐서망 수축의 1차원 물리계·시간별 재최적화 비용과 양자 커널의 GPU 실행·전이적 전처리 조건을 명시했다. 원본의 개인 메일·강연 수신과 검색 경위 문단은 실제 삭제했다. 과학 본문·수치·도표·링크와 원 크레딧을 보존하며 원문·원그림·예시 코드를 묶어 재배포하지 않는다. 원본과 QA 이미지는 비공개 보관한다.

한영 편집글 「보손 확산의 점유수 오차와 유효 표본」은 [10월 26일 관측량별 오차 논의](https://infant83.io/AI_Tech_Review/reviews/2026-10-26_observable-aware-quantum-dynamics/)와 [12월 5일 처리 단계별 비교](https://infant83.io/AI_Tech_Review/briefings/2026-12-05/)를 이어받는다. 회로에 맞춘 국소 목적함수와 실행 뒤 확인한 점유수, 고전 컴파일·측정·후선택 비용을 구분한다. 기존 리뷰 본문의 실질적 확장이나 새 심층 기획을 추가하지 않는다.

| 자료 | 범위 |
|---|---|
| [공개 PDF](dist/2026-12-06-daily-quantum-brief.pdf) · [QA](artifacts/public-pdf-qa.json) | 4쪽·110,849바이트, SHA256 `0e50223fcd4b4b4d6f1369d629bc34afa3d003ddcb98a082845046b7ad8d2d17` |
| [한국어](reports/briefing_ko.md) · [English](reports/briefing_en.md) · [제목·별도 요약](reports/editorial-metadata.json) | 날짜별 짧은 편집글 원고 |
| [주 논문 근거](reports/source-main.json) · [동반 논문 근거](reports/source-secondary.json) | 실제 읽은 범위·판본·방법·코드·권리 |

독립 과학·문체 감수와 전체 PDF 시각 검수는 원 연구의 실험 재현이나 별도 사람 심사·독자 평가를 뜻하지 않는다. 원고·PDF 검수, 후보 검증, 실제 공개 확인은 각 단계의 증거에 따라 따로 기록한다.

## 실제 공개 확인

[한국어](https://infant83.io/AI_Tech_Review/briefings/2026-12-06/) · [English](https://infant83.io/AI_Tech_Review/briefings/2026-12-06/en/)의 실제 HTTPS·Chrome 화면을 확인하고, [공개 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-06-daily-quantum-brief.pdf)는 HTTPS로 확보해 검수본의 바이트 수·SHA256과 대조했다. 배포 소스는 `92ad2f63f078170e9d49ae13b9c7f10ba5b1b45f`이며 [실제 Pages 실행](https://github.com/Infant83/AI_Tech_Review/actions/runs/47596608455)의 build·deploy·notify-readers·recovery-copy 작업이 모두 성공했다. 실제 CI 검사는 1,501건 중 1,492건 통과·9건 제외·TODO 0건·실패 0건이다.

기존 리뷰 62편·독자 자료 110건과 기존 리뷰·PDF·브리핑 2,384개 경로를 보존했다. 새 DQB를 더해 공개 아카이브는 233건에서 234건이 되었다. 공개 PDF의 110,849바이트와 SHA256은 검수본과 일치하며, 실제 HTTPS에서 받은 배포물 seal과 검토 후보도 바이트 단위로 일치했다. 복구 사본의 CI 검증·최근 3개 보존과 로컬 복원 미실시 범위는 [CI 감수](reports/ci-independent-review.json), 실제 URL·화면의 확인 범위는 [HTTPS](reports/live-verification.json)와 [Chrome](reports/browser-live-review.json) 기록에 구분했다. 이 기록은 원 연구의 실험 재현이나 사람 독자 평가를 뜻하지 않는다.
