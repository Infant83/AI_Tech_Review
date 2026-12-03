# Daily Quantum Brief · 2026년 12월 3일 공개 편집판

원호는 2026-12-03의 2쪽 문서다. 공개 편집판과 별도 한영 편집글의 작성·추가 근거 기준일도 2026-12-03이다. 공개 PDF는 원 과학 본문 2쪽에 편집주·참고문헌 2쪽을 더한 4쪽이다.

원 문서의 제호와 저자 메타데이터인 Daily Quantum Brief를 유지한다. 공개판 책임 편집자는 김현중이며 편집부(AEDAUT)가 AI 보조로 공개 편집과 한영 글을 작성했다. 이번 작업의 역할별 모델 설정은 [동결 기록](artifacts/ai-model-provenance.json)에 있다. 이 기록은 외부 원 DQB의 작성 모델을 식별하지 않는다. 미편집 원본·수집 자료·비공개 QA는 공개 저장소 밖에 보관하고 공개 배포물에 포함하지 않는다.

[Bruenning 등](https://arxiv.org/abs/2612.00460v1)의 허버드 사슬 비교는 U/t=4, 스핀별 전자 4개인 4,900개 점유배치 부문의 약 절반을 기준으로 한다. 저자 본문의 약 3%/17% 상대오차와 약 14%p 차이, 회로당 샷과 서로 다른 점유배치 수를 구별했다. [Turtle 등](https://arxiv.org/abs/2612.00335v1)의 분자 무잡음 상태 준비와 별도 모형의 QPU 결과도 구분한다. [de Andrade 등](https://arxiv.org/abs/2612.00353v1)의 4·9변수 전수검사, Optimi 최적 개수를 참고한 사례별 설정, 24변수의 상위 50만 후보 후처리와 동등하게 통제되지 않은 46.17시간/9.085초 비교를 편집주에 명시했다. 제출일·신규 목록 공개일을 구별하고 수집·메일·검색 경위는 실제 삭제했다.

첫 쪽 막대는 원 논문 본문 5쪽의 근삿값 두 개를 DQB가 자체 표시한 기존 도표다. 원 그림 3(c)의 곡선·디자인을 복제하거나 공개 데이터에서 새로 계산한 결과로 표시하지 않는다. 막대·배치를 보존하고 본문 5쪽/원 그림 6쪽의 캡션 근거를 명료하게 했다. 논문·데이터의 서로 다른 이용 조건은 공개판 manifest의 권리 설명을 따른다.

| 파일 | 내용 |
|---|---|
| [공개 PDF](dist/2026-12-03-daily-quantum-brief.pdf) | 정정과 편집주를 포함한 공개 아카이브 |
| [국문 편집글](reports/briefing_ko.md) · [영문 편집글](reports/briefing_en.md) | 같은 크기 부분공간의 점유배치와 에너지 오차 |
| [제목·별도 요약](reports/editorial-metadata.json) | 한영 웹 소개문 |
| [공개판 manifest](artifacts/public-archive-manifest.json) · [PDF QA](artifacts/public-pdf-qa.json) | 편집 영역·출처·권리·생성 결과 |
| [최종 문체·한영 감수](reports/editorial-final-review.json) · [빌더 정적 감수](reports/builder-static-review.json) | 실제 검토 범위·판정·판본 해시 |

현재 공개 PDF의 SHA256은 `b794c75b956fcac993e3e509084b28220b18d2e98aab423b056dfafdc4af9693`이며 QA 기록과 파일 bytes를 대조했다. 출처 대조·한영 문체 감수와 빌더 정적 검토를 원 연구 재현이나 사람 독자 평가로 해석하지 않는다. PDF 시각·독립 감수의 상태는 PDF QA의 해당 필드를 따른다.

실제 공개 확인을 마쳤다. [한글 편집글](https://infant83.io/AI_Tech_Review/briefings/2026-12-03/)·[English](https://infant83.io/AI_Tech_Review/briefings/2026-12-03/en/)·[공개 PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-03-daily-quantum-brief.pdf)는 배포 커밋 `a10d116114e1f858d706783367e7691f35b636b3`의 검수본과 일치한다. PDF는 4쪽·149,350바이트이며 위 SHA256과 같다.

최종 후보는 CI 고정판 Pillow 11.2.1로 생성했다. 기존 리뷰 62편·아카이브 219건·독자 카탈로그 104건을 기준으로 DQB 두 건을 추가하고, 기존 기사 자산·PDF 2,310개 경로의 바이트를 보존했다. 연속성·용량·전체 2,984파일 검사를 통과했으며 한영 일반 화면·390px 모바일·달력·검색을 확인했다. 구체적인 범위와 제한은 [후보 검사](reports/candidate-review-summary.json)와 [화면 확인](reports/candidate-browser-review.json)을 따른다.

[실제 Pages 실행 47021003386](https://github.com/Infant83/AI_Tech_Review/actions/runs/47021003386)의 build·deploy·recovery-copy·notify-readers가 모두 성공했다. CI 검사 1392건 중 1383건 통과·9건 제외·실패 0건이며, 실제 HTTPS 36개 경로와 한영 일반 화면·390px 모바일·날짜·검색·PDF 열기와 다운로드를 확인했다. 공개 아카이브 221건(DQB 101건), 리뷰 62편, 독자 카탈로그 104건이다. 새 독자 알림 항목·대기 이벤트는 0건이며 복구 사본은 기존 최신 3개 유지 정책을 따랐다. 상세 검증 범위와 제한은 [CI](reports/ci-publication-review.json)·[HTTPS](reports/live-verification.json)·[브라우저](reports/browser-live-review.json)·[독립 검토](reports/ci-independent-review.json)에 남겼다.
