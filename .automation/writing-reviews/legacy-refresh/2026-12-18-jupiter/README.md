# JUPITER 매직상태 배양 리뷰 개정 검토

2026-12-18 편집부(AEDAUT) · 초기 목록 41번 · 기준 커밋 `901eb62e782787ad4b2209c8f6d4f18d2aa3055a`

## 편집과 근거

- 원 발행일과 근거 기준일은 2026-10-20이다. 시작할 때 실패한 준비 시도의 비용과 측정을 마친 보조 큐비트의 저장공간을 함께 설명했다. 화학 계산이 짧은 시간에 여러 T 게이트를 요구할 때 무엇을 더 알아야 하는지로 돌아온다. 제목·허브 소개·기존 도식·표지와 교육 계산은 유지했다.
- [NVIDIA 기술 글](https://nvidia.github.io/cuda-quantum/blogs/blog/2026/10/19/jupiter-magic-state-simulation/)의 10월 26일 수정과 [공식 발표](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Runs-Record-Simulation-of-Fault-Tolerant-Quantum-Computing-at-Jlich-Supercomputing-Centre/default.aspx)를 구별했다. 기술 글 안에서 한 차례 나온 8,912와 다른 대목의 8,192를 대조했다. 후자를 쓰면 45비트 인덱스에 복소 진폭당 16바이트로 총 512 TiB, 균등 분할 시 GPU당 64 GiB다. 104개는 프로토콜 전체의 물리 위치 수다. 작은 회로에서 두 방법의 측정 확률 차이를 비교한 범위를 명시했다.
- [Chan 등 그림 11](https://arxiv.org/abs/2609.17706v3)의 거리 5, 탈분극 잡음 확률 0.001, 더 큰 부호로 옮기기 직전이라는 조건에서 수락한 표본의 논리 오류율과 평균 시도 횟수를 구분했다. [Willow 실험](https://doi.org/10.1126/science.aee7961)의 0.9999(1)은 충실도 하한이며 약 8%에는 검증 단계의 선별이 포함된다. 온라인 공개와 후속 권호 정보를 구별했다.
- 한영판 모두 본문과 캡션의 첫 등장 순서로 문헌 12건을 연결했다. 자료 기탁자 순서와 논문 저자 순서를 각각 따랐다. 외부 및 관련 자료 링크 15개 중 13개는 HTTP 클라이언트에서 성공했다. NVIDIA 보도자료와 Science 도착 페이지는 이 경로로 403이어서 웹에서 별도로 확인했다.
- 독립 과학 감수와 한영 문체 감수에서 각각 원고와 수정안을 대조했다. 빌더와 배포 경로를 따로 검토했다. [개정 작업의 모델 설정](../../../../2026-10-20_jupiter-fault-tolerant-simulation/artifacts/ai-model-provenance-20261218.json)은 초판 기록과 구별한다. 원 실험과 대규모 모사는 재수행하지 않았고 사람 독자 평가를 진행하지 않았다.

## 공개 전 확인

- 양 언어 원고를 빌드해 각각 수식 22개와 이미지 29개의 파일·순서·대체 텍스트를 대조했다. 각 판 본문 인용 링크 35개와 문헌 12개의 도착지를 확인했다. PDF는 각각 8쪽 전체를 렌더링해 확인했다. 원 PDF 두 개는 SHA-256별 이전 판본으로 보존하고 각 새 PDF와 보관본의 바이트를 대조했다.
- 등록·보관·배포 관련 테스트 98개가 통과했다. 후보에서 리뷰 64편, 아카이브 267건의 ID를 보존했다. 한영 페이지의 독자 기능 설정은 articleVersion과 pageVersion만 달라졌다. 선행 웹 제호 변경의 두 항목은 [기존 선언 기록](declaration-transition-review.json)에 보존하고 직전 해시가 이번 변경의 시작 해시와 일치하는지 확인했다.
- Chrome 390×844와 1440×980에서 한영 본문·인용 도착지·그림·표·작성 정보와 페이지 폭을 확인했다. 후보에서는 외부 API와 쓰기 요청을 차단했으므로 실시간 조회수와 좋아요는 검증 범위에 포함하지 않았다.

## 공개 확인

[국문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-20_jupiter-fault-tolerant-simulation/)과 [영문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-20_jupiter-fault-tolerant-simulation/en/)을 커밋 `67dc7cab624ed8d838b5094bff4a06c18ce5d0ea`으로 배포했다. [배포 작업](https://github.com/Infant83/AI_Tech_Review/actions/runs/50100317893)과 [검증 기록](publication-completion.json)을 대조했다. 실서비스의 판본을 확인 전후에 대조하고 공개 경로 31개에서 한영 본문, 두 PDF와 보관본, 이전 두 판본, 목록·검색·문서 정보를 확인했다. Chrome의 두 화면 너비에서 두 언어의 본문과 인용 링크를 확인했다. 공개 지표와 좋아요 조회는 HTTP 200이었고, 로그인하지 않은 브라우저의 구독 조회는 401이었다. 구독·좋아요 변경과 메일 수신 검증은 하지 않았다. 공개 파일 목록에서 로컬 후보와 달랐던 항목은 reader-updates.json의 해당 글 빌드 시각뿐이었다.

운영팀(ADOPT) 참고 사항으로 검사 시점의 전체 파일 용량은 1,066,077,462바이트였다. 지연 검색 자료는 gzip 기준 v5가 98,681바이트, 구형 v4가 99,958바이트로 [기존 검색 전송량 관찰 건](../../../../operations/issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json)과 관련된다. 두 경고 모두 이번 배포 검사를 통과했다. 자료 이전이나 검색 형식 변경은 하지 않았다.

초기 49편 중 41편을 마쳤다. 다음 글은 「준리만가설과 AI 수학: 소수 분포의 경계와 증명의 검증」이다.
