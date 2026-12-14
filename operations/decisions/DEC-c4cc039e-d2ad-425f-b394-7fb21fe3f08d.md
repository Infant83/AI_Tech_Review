# 무손실 검색 LZMA 전송 v5의 한정 계약

- 상태: 기술 계약 채택·제품8de9 검증 뒤 정상main3a85 공개 완료. 네 작업·source 결속 CI·실제 HTTPS·공개 한영 Chrome을 확인했다.
- 담당: 운영팀(ADOPT) · 보안파트 프로시커. 편집부(AEDAUT)의 문안·과학 내용·발행 판단은 기존 권한을 유지한다.
- 근거: [P1 검색 용량](../issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json), [이번 실행](../runs/20261214T203930Z-82d2de08-13f4-404c-979d-b29b330ace3a.md), [DRB 인계](../events/EVT-f8c3eac6-2c57-41ac-8ed6-318dd0aaa3de.json).

## 선택 근거

채택 당시7313 v4의 완전한 경로는99,958B gzip으로100,000B hard까지42B 남는다. 이미 공개한 공통 core219B 절감은 인수한다. v3의 literal 표현 두 대안은 원값을 보존해도 비용이 악화되어 기각했다. 고정 LZMA1/preset6/dictionary1MiB와 제한된 byte 전용 디코더를 별도 v5로 구현한다. 원 v3 JSON bytes와13개 필드·행/key 순서·UTF16 값, 검색 코어·랭킹·표시와 자료 범위를 유지한다.

격리 시험은 원229행을 정확 복원했다. 디코더17군과 실제 Worker/transport9검사에서2MiB 경계·사전 순환·바이너리·종료/후행·크기·SHA·취소·시간 제한/정리를 확인했다. 첫 시험의 정상 입력 거절은 SDK의 UInt32 상태와 JS Number 비교를 맞춰 수정했으며 원 실패 근거도 보존한다. 제한된 변이 중 일부는 다른 유효 byte stream이었다. 엔트로피 디코더나 payload 자체의 SHA를 독립된 발행자 인증으로 해석하지 않는다.

private 출력 세 파일과 자료·기존 MiniSearch/core/v3 codec을 모두 포함한 추정은95,561B다. 새 loader/초기 HTML, 제품 경로의 전체 보존·회귀·브라우저·CI·실제 공개 확인은 이 수치에 포함된 완료가 아니다. 범용 장기 용량·실기기 지연·프로세스 peak RAM을 해결했다고 주장하지 않는다.

## 수신과 자원 경계

1. 새 v5의 일곱 key는 version/encoding/bytes/sha256/compressedBytes/compressedSha256/data다. 별도 경로에서 고정 LZMA-alone/base64와 canonical envelope를 사용한다. Python 표준 lzma의 고정 설정을 쓰며 플랫폼을 넘는 압축 bytes 동일성은 가정하지 않는다. 실제 후보와 CI 각각의 bytes·SHA·예산을 확인한다.
2. 압축 header는 property0x5D·dictionary1MiB·알려진 출력 크기가 envelope와 일치해야 한다. unknown size·상위 word·다른 property/dictionary는 모델·출력·사전 할당 전에 거절한다. 압축/복원 bytes는 각각2MiB 이하, 원 v3의 decoded JSON/UTF16·행/필드 제한과 loader의 기존8MiB 수신 상한을 유지한다.
3. 출력과 사전은 byte buffer로 미리 제한하고 literal/copy/flush 전에 한도를 검사한다. 입력 EOF는 오류다. 최대134,217,728의 유한 연산 예산을 적용한다. 실제 EOS 뒤 정확한 출력량·소비한 전체 입력·UInt32 range code0을 모두 요구하고 후행 byte/두 번째 stream을 거절한다. 원문 문자열로 임의 변환하지 않는다.
4. 동일 출처의 고정 Worker 하나에 전달한다. 압축과 복원 SHA/크기를 확인하고 부모에서도 복원 SHA를 다시 확인한 뒤 fatal UTF8·기존 v3 decoder를 사용한다. Worker 단계의15초 종료, 오류·messageerror·취소·단일 settle·리스너/타이머 정리를 유지한다. 부모의 SHA·JSON/v3 검증까지 포함한 총15초 또는 native/process heap의 엄격한 상한을 보장하는 규칙은 아니다.

## 출처와 호환

기준은 [LZMA-JS의 고정 commit](https://github.com/LZMA-JS/LZMA-JS/blob/8f98fe85a1ef78ab6e9d26ab85ce338f50095a23/src/lzma-d.js)과 [MIT license](https://github.com/LZMA-JS/LZMA-JS/blob/8f98fe85a1ef78ab6e9d26ab85ce338f50095a23/LICENSE)다. 원 파일 SHA-256은5995a52fee48eb099976d754de8dda1d5d2b8f0400c2393faefacc4bbf7e6f7b다. upstream의 마지막 commit은2017년이며 이번 코드는 로컬에서 유지하는 제한 fork다. byte 출력·고정 header/사전·쓰기/연산·EOS 검사를 명시하고 저작권/라이선스를 보존한다. [SDK의 UInt32 상태와 완료 검사](https://github.com/ip7z/7zip/blob/main/C/LzmaDec.h), [LZMA 파일 형식](https://github.com/tukaani-project/xz/blob/master/doc/lzma-file-format.txt)을 대조했다. 출력 도구의 AST 동일성은 이 fork의 읽기 원본과 출력 사이의 증명이다.

v1–v3의 기존 pin과 loader/codec을 유지한다. v4는 실제7313의229행·116,214B·SHA14beda214acda2b56909d9e62f3f73c267768bc7bd4d894652d16839e2ef2294를 별도 pin으로 보존하고 기존 v4 loader/gzip helper/Worker bytes를 고정한다. 새 문서는 v5 전체 최신 자료를 선택한다. 캐시된 구 형식의 snapshot coverage와 새 문서의 최신 coverage를 구분하며 형식 사이 자동 fallback이나 재시도 loop를 추가하지 않는다. 명시적인 재시도는 같은 v5 경로만 사용한다.

## 제품 인수 조건과 다음 단계

- 모든 v1–v4의 완전한 경로는 기존100,000B gate를 통과해야 한다. v5는 MiniSearch/core/v3 codec/새 helper/Worker/byte decoder/자료 일곱 자원을 모두 합산해 같은 hard와 기존98,000B 재검토선을 확인한다. loader와 초기 HTML은 별도로 기존 초기/증가·달력 cold 기준을 검사한다. frozen v4가 generic max로 남으면 active v5 수치와 구분한다.
- 실제 현재 corpus의 원 bytes·모든 값과 sync/async 전체 결과 ID/순서/점수/범위가 같아야 한다. cached loader·오류/취소·한영·모바일 폭·실제 Worker와 공개 원본/PDF/ID/URL/갱신 연속성을 검증한다.
- 원본·등록·지속 출판 요청·backend는 바꾸지 않는다. 생성 allowlist에는 필요한 새 경로만 명시하고 기존 단일 출판·동시 게시 보존·복구·HTTPS 확인을 적용한다.
- 합의한 ADOPT 권한에서 구현·독립 검증을 진행한다.07:30 경계에 닿으면 안전한 단계에서 정확 source/수정 범위/검증·재개 지점을 보존해 기존13:30 회차로 잇는다. 새 예약·상주 감시·일반 게시 추가 승인자는 만들지 않는다.

## 제품 후보 검증

8de9의 전체 후보와 source 결속 비main CI49397716805가 통과했다. active v5 95,413B, 초기 최대68,682B이며 기존 v1–v4와402PDF/30판본·원값/순위·갱신/카탈로그를 보존했다. 실제 로컬 Chrome 한영/320·1280폭, 전체229×13 복원·115순위 대조·오류/명시 재시도/지우기·구판HTML의 v4 수신을 확인했다. 최초 격리95,561B와 제품95,413B, 로컬 검증과 실제 배포는 구분한다. 세부 근거와 시험의 한계는 이번 실행에 연결한다.

## 정상 공개 확인

정상main3a85/run49401613412 attempt1 네 작업과 source 결속 검증 ZIP7,480B의 provider digest/크기/CRC/멤버가 통과했다. active95,413B·초기68,682B와 실제 HTTPS stable baseline·새 자산/구판/달력/PDF 표본·공개 한영 Chrome1280/320폭의 같은 결과 ID를 확인하고 프로필을 종료했다. 기존402PDF/30판본·2029리뷰/학습 경로·248갱신 글/113카탈로그를 보존했다. 전체 공개 논리합1,020,986,309B는7313보다145,552B 늘어 검색 전송4,545B 감소와 구분한다. 전체 용량/80KB 경고·실기기/다른 엔진/장기 성장과 DB 복원 미확인은 남는다. 정확 SHA·시각·복구3개 metadata와 다음13:30 인계는 이번 실행에 연결한다.
