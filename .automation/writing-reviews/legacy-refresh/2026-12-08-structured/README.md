# 2026-12-08 원고·출판 원본 감수 기록

대상은 `2026-10-06_quantum-quasiparticles-and-structured-computation`, 「엑시톤에서 최적해까지: 물리적 구조가 바꾸는 양자계산 비용」 한 편이다. Agentic Tech Review Letters(ATRL)의 편집부(AEDAUT)는 원 발행일과 과학 근거 기준일 **2026-10-06**을 보존하고, 이번 편집·서지 개정일 **2026-12-08**을 구분한다. 기준 커밋은 `bdbb1d1e5763bb418319dae2c098b26833231ef7`이다.

이 폴더의 아래 기록은 실제 읽은 원고·원출처와 빌더 정적 감수의 범위를 설명한다. 조직명이나 감수 역할은 사람 검토, 실험 재현 또는 배포 완료를 보증하지 않는다. 생성물의 최종 시각 검수, 실제 배포와 공개 URL 확인은 이 기록으로 완료 처리하지 않으며 별도의 실제 검증 기록이 필요하다.

- [BSE·기초 문헌 감수](final-foundations-acceptance.json): 한영 도입과 1–3절, BSE/GW, 자원표와 설명용 비용식을 대조했다. 주논문은 [arXiv:2610.02916v1](https://arxiv.org/html/2610.02916v1)의 기록된 절·표·부록 범위로 확인했다. 최신 판본 결과를 과거 글에 소급하지 않았다. [Onida 리뷰](https://doi.org/10.1103/RevModPhys.74.601)는 공식 서지·초록과 한 쪽 표지만 확인했으며 전문을 읽지 못했다. [Low–Chuang](https://doi.org/10.22331/q-2019-07-12-163)은 정규화·qubitization 관련 선택 구간을 읽었고 전체 증명 감수가 아니다.
- [동반 연구·워크숍 감수](final-companion-acceptance.json): MVC·ASPIRE·QML·SMP의 원 v1에서 실제 실행 방식, 수치 조건과 비교 한계를 확인했다. 각 논문의 실제 읽은 범위와 생략한 원자료·코드 범위를 JSON에 명시한다. 현재 [SaTQuML 잠정 일정](https://satquml.github.io/) 확인은 12월 8일의 서지 대조이며 10월 6일의 채택 확인으로 소급하지 않는다. 개별 OpenReview 결정은 직접 확인하지 못했다. 이 역할의 원고 해시는 이후 문체·역할 공개 정리 이전의 실제 감수 판본이며, 최종 문구는 다른 감수 역할이 별도로 재확인했다.
- [한영 문체·요약 감수](final-prose-acceptance.json): 최종 한영 원고 전체, 표·수식·인용·개정 이력과 실제 노출 요약을 읽었다. 원 논문 재감수와 생성물 시각 검수는 이 역할의 수행 범위가 아니다.
- [빌더 정적 감수](builder-independent-review.json): 기존 Markdown 원고에서 저장 모델 공개문·HTML·PDF로 이어지는 세 빌더를 읽었다. `--font-only`는 글꼴 갱신 후 과학 그림 재생성 전에 종료한다. MuPDF 변환·PDF 내부 인용 앵커의 실제 동작과 페이지 배치는 실행·렌더 검증에서 확인해야 한다.

한영 원고의 보호 수식 토큰은 **각 45개로 기준 판본과 순서까지 동일**하다. 기존 과학 자산 **48개(수식 SVG 45개, 설명 SVG 2개, 수식 map 1개)**도 기준 커밋과 바이트가 같다. 이 비교는 소스 불변성 확인이며 렌더 품질의 증명이 아니다. 한영 참고문헌 9개와 첫 인용 순서는 대응한다.

`original-editorial-registration.json`은 기존 작성·검증 기록을 보존한 사본이며 현재 수행을 증명하는 새 기록으로 바꾸지 않았다. `reference-manifest.json`은 공개 원출처·판본·정식 서지 목록이다. 비공개 자료·원 메일·개인 주소·첨부·내부 경로는 이 공개 기록에 포함하지 않는다.

## 실제 배포 확인 · 2026-12-08

소스 `f1400539b5fdbf57a2cf1eebaa466bf3ec28f734`의 [실제 워크플로](https://github.com/Infant83/AI_Tech_Review/actions/runs/47871183030)에서 build·deploy·notify-readers는 성공했고 recovery-copy는 사본 생성·업로드 뒤 보존 정리에서 실패했다. 응답에 기재된 총수 4·실제 수집 행 3 불일치로 삭제 시도 전에 중단됐으며 원 CI 결론 failure를 유지한다. 실제 검사는 1546건 중 1537건 통과·9건 제외·실패 0건이다. 독자 목록 111건을 동기화했으며 새 기사·대기 이벤트는 각각 0건이다. 같은 소스의 기존 CLI와 변경 없는 최신 세 사본 정책으로 별도 정리를 마쳤고, 독립적인 새 조회에서 유지 목록과 정확한 3/3 응답 및 보존 사본 메타데이터를 확인했다. CI 재실행·소스·정책 변경은 없었다. [운영 인계](operations-handoff.json)에 따로 남겼다. 최신 세 복구 사본은 실제 CI와 공급자 메타데이터로 확인했으며 전체 내려받기·복원은 하지 않았다.

[한국어](https://infant83.io/AI_Tech_Review/reviews/2026-10-06_quantum-quasiparticles-and-structured-computation/)·[English](https://infant83.io/AI_Tech_Review/reviews/2026-10-06_quantum-quasiparticles-and-structured-computation/en/)와 기존 PDF 세 경로를 포함해 109개 공개 파일을 봉인 해시와 대조했다. 총 110개 고유 경로·111회 요청이며 release 앞뒤 두 응답이 같았다. 원격 IAB에서 실제 한영 1280·390px 화면·양방향 언어 이동을 확인하고 검수 탭을 닫고 viewport를 복원했다. debugger 연결 실패로 제어·닫기에 실패한 Chrome 탭 하나는 도구 관리 정리를 기다린다. 실제 공개 Chrome 검수나 해당 탭의 닫힘은 주장하지 않는다.

누적 36/49편. 원 발행·근거 기준 2026-10-06, 편집 개정 2026-12-08, 모델 확인 UTC 2026-12-07을 구분한다. 기존 과학 SVG·수식·표지를 보존하고 기존 한영 PDF 7·9쪽 전부를 독립 검수했다. 새 PDF 언어판·표지·영상은 만들지 않았다. 다음 대상 `2026-10-17_noether-symmetry-conservation`는 이번 회차에 진행하지 않는다. [CI](ci-independent-review.json)·[HTTPS](live-verification.json)·[화면](browser-live-review.json)·[보존](candidate-independent-continuity.json)·[완료](publication-completion.json)에 실제 범위를 기록했다.
