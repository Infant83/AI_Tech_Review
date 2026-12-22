# 활성7 runtime의 한정 local-name 최적화

2026-12-22 운영팀(ADOPT)의 P1 검색 용량 과제에 적용한다. 실제1bf56567의 활성7은99,975B/하드여유25B이고 하드 실패는 없다. 새벽의 runtime 단독 −1,629B 비용 모형과 작은 실제 bundle 비교는 준비 근거이며 전체 후보·실제 Worker/cache·CI·공개 비용의 완료가 아니다. 이번 한 후보는 활성7의 local binding 이름과 출력 공백만 다루며 일반 printing-only 규칙이나 편집부(AEDAUT)의 콘텐츠 권한을 바꾸지 않는다.

## 생성과 계보

1. 기존 네 멤버와 그 순서, `.source.js`/printing manifest, MiniSearch7.2.0·MIT/vendor/license를 먼저 정확한 원 bytes로 결속한다. 공유 원 멤버·독립 프린터17쌍·구판1–6·packet7/v3·같은 Worker5/byte5는 보존한다.
2. 명시적 로컬 유지보수 도구만 고정 Terser5.44.1로 `compress:false`, local-name mangling, `toplevel:false`, property mangling 없음, 함수/클래스 이름·license/preserve 고지를 보존하는 후보를 만든다. 고정 도구·버전·코드/의존성·옵션과 원 입력·출력을 기록한다. 새 설치·CI 중 최적화/생성은 하지 않는다.
3. 원본과 최적화 출력의 Acorn AST를 binding 이름 대응, literal·property·control-flow·공개 global/함수/클래스 이름 기준으로 대조한다. local binding 이름과 허용된 출력 표현 외의 변화를 통과시키지 않는다. 이는 한정 변환 검증이며 브라우저·비동기·Worker 회귀를 대신하지 않는다.
4. 정확한 입력/변경 slice·순서·한도·출력·도구와 옵션에 결속한 canonical byte-edit recipe를 저장한다. Python 생성기는 매번 원 네 멤버를 새로 조합하고 이 recipe로 기대 bytes를 재구성한다. 검증 대상 최종 runtime 자신을 기대값으로 읽지 않는다. 변경된 입력·recipe/provenance·출력·manifest·symlink/탈출 등은 거절하고 수선하지 않는다.
5. bundle manifest는 원 멤버 구간이 **최적화 전 입력**의 구간임을 명시한다. 최적화한 출력이 원 멤버의 정확한 연속 bytes인 것처럼 표시하지 않는다. 입력·변환 recipe·최종 출력의 SHA/크기를 각각 기록하고 고정 ATRL header/footer·라이선스 보존을 검증한다.

publisher/CI의 기존 `build_bundle_bytes`/`validate_bundle` API는 읽기 검증만 수행한다. private npm cache나 Node optimizer 설치·실행을 공개 후보 생성의 조건으로 두지 않는다. 명시적 로컬 생성과 실제 검증·배포 상태는 [실행](../runs/20261222T042845Z-1ff99a8c-f508-4c60-aab3-0aa3332b817c.md)에 구분한다.

실제 첫 생성의 runtime은28,582B이고 source-only recipe는2,525개 수정/405,335B다. recipe는 결정적 로컬 재현과 입력 결속을 위한 Git 관리 자료이며 공개 ASSETS에는 넣지 않는다. 공개 전송·공개 논리 파일량과 저장소의 생성 근거 추가량은 별도 계상하며 전체 저장량 절감으로 보고하지 않는다.

## 동작과 용량

형식7·원 v3의13필드·UTF16 문자열/순서·검색 ID와 랭킹·동점·표시 정보, Worker의 같은 출처/해시·크기·EOF·취소·15초 제한·종료, loader/cache/재시도와 구 HTML 동작을 보존한다. 실제 새 생성 bundle을 검증하며 standalone helper나 복원 stub의 결과만으로 전체 bundle/Worker 성공을 세지 않는다. 기존 네트워크·CSP·운영 API·개인 필기/ID/URL·PDF·정상 알림 연결과 현재 동시 게시물을 보존한다.

고정1–7 각각의 완전한 closure·초기/달력 deferred/cold·전체 논리 bytes를 실제 후보로 계상한다. 이번 후보의 한정 목표는 현재1bf5 대비 활성7 closure를 최소1,000B 줄이는 것이다. 이 목표는 이 후보의 채택 판단이며 일반 게시 게이트가 아니다. 기존100,000B 하드·80k 경고·98k 정보 검토선과 같은 source cold+5k를 유지하고, 고정5의 generic 최대와 활성7을 따로 보고한다. 유한 절감을 장기 성장·실효quota·새 영문 쌍의 실제 용량/원격 복원 완료로 확대하지 않는다.

실제 독립 검사·정확 소스 CI·현재 main/공개본 인수·기존 단일 배포와 실제 HTTPS 확인을 순서대로 적용한다. 새 문제나 회귀가 있으면 미배포 후보와 중단 지점을 보존한다. 되돌릴 때에는 기준 f5431d4c의 한정 생성/출력/검사 경로와 최신 동시 게시물을 함께 보존하며 옛 site 전체나 원본·필기·DB를 덮지 않는다. 추가 상시 승인자·예약·상주 감시·과금·삭제/이전·테스트 푸시는 만들지 않는다.
