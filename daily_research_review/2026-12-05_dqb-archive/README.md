# Daily Quantum Brief · 2026년 12월 5일 공개 편집판

원호·웹 작성·추가 근거 기준일은 2026-12-05다. 원 과학 본문 2쪽에 계산 조건·개정 기록과 정식 참고문헌 2쪽을 더한 4쪽 공개판이다. 원 제호·저자 메타데이터 Daily Quantum Brief와 과학 URI 8개를 보존했다. 공개판 책임 편집자는 김현중이며 편집부(AEDAUT)가 AI 보조로 편집·저술했다. 외부 원 DQB의 제작 모델과 이번 작업의 [역할별 모델 기록](artifacts/ai-model-provenance.json)은 구별한다.

[Gince 등](https://arxiv.org/abs/2612.04502v1)의 완전 그래프 시험에서는 같은 국소 탐색을 적용한 뒤 γMF와 GW의 평균 에너지 순위가 바뀌었다. 두 방법은 모두 고전 계산이다. 원호의 자체 막대 도표와 수치 −6.8%·+4.1%를 보존하고, 각 단계의 GW가 기준임을 설명한다. 그림 설명의 ‘시드 간 표준오차’를 ‘무작위 그래프 10개 평균의 표준오차’로 정정했다. K는 무작위 판독 후보 수이며 전체 실행시간 예산과 다르다.

동반 자료에서는 QAOA의 조건부 잔여 에너지 상한, MPS 준비의 수치적 깊이 경향, Qrunch의 모사와 두 구조의 장치 시험을 구분했다. 세 논문의 정식 제목·전 저자·v1 서지와 구현 공개 범위를 확인했다. 개인 메일·검색 경위는 실제 삭제하고, 2쪽의 긴 제목은 글자 크기를 줄여 온전히 표시했다. 원본·원 메일·QA 이미지는 비공개로 보존하며 공개 저장소에 포함하지 않는다. 논문 전문·원그림·코드·기업 자료 묶음은 재배포하지 않는다.

별도 한영 편집글 「국소 탐색 전후의 MaxCut 비교」는 [11월 30일 초기해 논의](https://infant83.io/AI_Tech_Review/briefings/2026-11-30/)와 [12월 1일 학습 비용 논의](https://infant83.io/AI_Tech_Review/briefings/2026-12-01/)를 이어받는다. 서로 다른 문제·장치의 수치를 하나의 성능 비교로 합치지 않는다. 다른 기존 본문과 승인 대기 기획의 범위를 유지한다.

| 자료 | 범위 |
|---|---|
| [공개 PDF](dist/2026-12-05-daily-quantum-brief.pdf) · [QA](artifacts/public-pdf-qa.json) | 4쪽·215,297바이트, SHA256 `bf85b265e4cabefe8f80b948ecb62755f642148b1a7315d7b44ac590a40af0e7` |
| [한국어](reports/briefing_ko.md) · [English](reports/briefing_en.md) · [제목·별도 요약](reports/editorial-metadata.json) | 날짜별 짧은 편집글 원고 |
| [MaxCut 근거](reports/source-majorana.json) · [나머지 근거](reports/source-secondary.json) | 읽은 범위·판본·방법·코드·권리 |

출처 대조와 한영·PDF 감수는 원 연구의 실험 재현이나 별도 사람 심사·독자 평가를 뜻하지 않는다. 등록·후보 검증과 실제 공개 확인은 각각의 수행 후 구분해 기록한다.

브리핑 목록의 배포 검사에서 한 페이지가 기존 초기 전송 상한을 189바이트 초과해, 공통 빌더의 달력 JSON을 같은 필드의 열 배열로 저장하도록 조정했다. 클라이언트는 이를 기존 문서 형식으로 복원하며 이전 배열 형식도 지원한다. 한영 제목·요약·링크·날짜·태그와 기존 100KB 상한을 유지한다. 관련 기존 검사와 한영·선택 링크 보존 검사를 합친 60건이 통과했다. 최종 전송량과 실제 달력·검색 동작은 후보·공개 검증에서 별도로 확인한다.

## 실제 공개 확인

[한국어](https://infant83.io/AI_Tech_Review/briefings/2026-12-05/)·[English](https://infant83.io/AI_Tech_Review/briefings/2026-12-05/en/)의 실제 HTTPS와 Chrome 화면을 확인했다. [공개 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-05-daily-quantum-brief.pdf)는 HTTPS로 확보해 검수본의 바이트 수·SHA256과 대조했다. 배포 소스는 `2998e79b407fc669caf7082b5a050e9105a3415b`이며 [실제 Pages 실행](https://github.com/Infant83/AI_Tech_Review/actions/runs/47468531750)의 build·deploy·recovery-copy·notify-readers 네 작업은 모두 성공했다. 실제 검사는 1476건 중 1467건 통과·9건 제외·실패 0건이다.

기존 62개 리뷰·229개 아카이브 항목·108개 독자 항목과 2,376개 기존 리뷰·PDF·브리핑 배포 경로의 보존을 확인했다. 새 DQB를 더해 아카이브는 230건이다. 한영 본문·요약·모바일·언어 이동·인용·달력·검색·목록과 별도 PDF 경로를 확인했으며, 실제 PDF의 215,297바이트와 SHA256은 검수본과 같다. 목록 7쪽의 초기 전송량은 로컬 후보에서 98,588바이트, 실제 CI에서 98,588바이트로 기존 100,000바이트 상한을 통과했다. 복구 사본의 실제 CI 검증·최근 3개 보존과 로컬 복원 미실시, 공급자 메타데이터의 한계는 [CI 감수](reports/ci-independent-review.json)에 구분했다. 자세한 범위는 [HTTPS](reports/live-verification.json)와 [화면](reports/browser-live-review.json) 기록을 따른다.
