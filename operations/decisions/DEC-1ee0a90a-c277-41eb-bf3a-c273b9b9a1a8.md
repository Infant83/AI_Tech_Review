# P1 검색 용량 검토선과 제한된 전송 실험

- 상태: 현재 공개본의 위험 재평가와 비공개 실험 판단. 새 운영 포맷/배포 계약은 미채택이다.
- 주관: 운영팀(ADOPT), 보안파트 프로시커·독립 기술 검증. 편집부(AEDAUT)의 내용/발행 판단은 유지한다.
- 근거: [이번 실행](../runs/20261217T043431Z-3b4e249c-ba94-40cd-8d7c-9597f0f6bbc3.md), [P1 일감](../issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json), [현재 v5 계약](DEC-c4cc039e-d2ad-425f-b394-7fb21fe3f08d.md).
- 실제 기준 source: `602ac3e94a7c0e687f4fbf530242ce372b296b09`, [정상 CI](https://github.com/Infant83/AI_Tech_Review/actions/runs/49956377373).

## 현재 문제

완전한 v5 지연 요청 경로7자원의 gzip 합계는98,416B다.98,000B 재검토선을416B 넘었고100,000B 하드 한도까지1,584B가 남는다. 실제 CI/배포/독자 카탈로그/복구는 성공했다. 검토선 도달과 실제 열람·게시 차단을 구분한다. generic max99,958B인 동결v4와 현재 active v5를 혼동하지 않는다.

사용자 글·요약·원자료·검색 메타데이터13필드·행 순서/UTF16·랭킹을 줄이거나, 기존100k 기준·입출력/연산/시간 한도를 완화해 통과시키지 않는다. 기존 v1–v5 URL/bytes와 현재 source/실제 PDF·판본·필기를 보존한다. 조사·계획과 구현·검증·운영 배포의 상태는 따로 기록한다.

## 같은 source에서 확인한 결과

입력7자원은 공개 inventory의path/size/SHA에 맞는167,989B다. 원 v3 raw288,123B의 SHA256은 `347231228a27c8661de3379eeb7bac1dad48c24c8965b8f53f515fe37197d76c`, 데이터는238행×13필드다. 현재 여섯 runtime의 gzip 합계는17,817B, 현재 envelope는80,599B다. Python3.12.9/macOS x86_64·zlib1.2.12에서98,416B를 재현했다. 특정 환경에서의 일치는 모든 liblzma/zlib 버전의 bytes 재현성을 보장하지 않는다.

| 실험 | 실제 측정/검증 | 판단 |
| --- | --- | --- |
| fixed1MiB/lc3/lp0/pb2에서 preset6/9/9extreme | 각1회, 전체 하한 모형98,416/98,416/98,420B.6/9packed동일·extremepacked3B감소/전체4B증가. native bounded roundtrip·독립 기존 bytefork/Worker2고유 입력·원 bytes/238×13/검색60조건 보존. | 이득 없어 기각. 현재v5 encoder 설정을 바꾸지 않는다. |
| 운영팀이 유지보수하는 코드4개의 지역 변수명 축소 | pinned Terser5.44.1/Acorn8.19.0, compress:false·propertymangle:false·toplevel:false·함수/클래스명 보존.4파일 gzip4,919→4,422B·전체7자원 모형97,919B. vendor/bytefork/data 고정. | 검토선 여유81B뿐이며 binding/실행 동등성은 미검증이다. 기존 strictAST 출력의 통과로 해석하지 않으며 용량 대응으로 채택하지 않는다. |
| 원 raw 전체의UTF8→UTF16LE 전처리 후 fixedLZMA6 | 원288,123B→중간411,398B→packed77,788B. 새9키 envelope까지 포함한 경로 하한 모형96,694B(−1,722B). native strict역변환/원 SHA·bytes/13필드와 경계12개 확인. | 별도 방식의 가능성 근거다. 신규 변환기/worker/helper/loader·초기비용이 빠진 하한이므로 운영 비용·장기 성장 해결이나 v6 적용 완료가 아니다. |

첫 두 실험을 원본 수정이나 배포로 연결하지 않는다. UTF16LE 방식은 과거 UTF8 JSON 풀의UTF16 위치 계산이나 단어/숫자 사전과 다르다. 전체 원 raw를 이진 전처리한 뒤 정확히 역변환하며 풀/사전·정규화·분절·schema 재직렬화를 하지 않는다. 이 구분은 새 성능이나 호환성을 입증하는 근거가 아니다.

독립 확인은05:04:21.988Z 첫 실행 PASS다. 기존 bytefork/Worker의 새packed1건·중간 SHA/411,398B를 확인한 뒤 strict UTF16LE(ignoreBOM:true) 역변환과 쓰기 전288,123B 할당/전체205,699단위 소비·정확 written/원 SHA를 대조했다.238행×13필드·순서/UTF16·검색60조건·역변환8경계도 통과했다. 원 runtime/input19해시가 같고 재압축/제품 변경0이다. 이 실험용 inverse와 기존 worker의 조합은 새9키 v6 helper/loader·실제 UI 또는 변환까지 포함한 worker15초/heap 검증을 대신하지 않는다.

## UTF16LE 후속 검토의 한정 계약

아래는 다음 기존 회차에서 검토할 실험 계약이며 현재 브라우저가 지원하는 포맷이 아니다.

1. 원 raw는 기존 strict UTF8/v3 입력 검증을 통과하고2MiB 이하다. strict UTF8→UTF16LE는 scalar/개행/원 bytes를 보존해야 하며 정규화·BOM 삽입·데이터 축약이 없다.
2. 중간 UTF16LE는 짝수 길이·2MiB 이하, packed도2MiB 이하, outer는 기존8MiB 이하다. 초과 시 닫힌 실패이며 원 한도를 늘리거나 다른 포맷으로 자동 fallback하지 않는다. valid UTF8 raw2MiB가 UTF16LE에서는2MiB를 넘을 수 있으므로 이전 입력 공간 전체와의 호환은 아직 성립하지 않는다. 이 제약은 정식 범위 검토에서 별도로 판단해야 한다.
3. 후보 envelope는 정확한9개 순서키 `version,encoding,bytes,sha256,intermediateBytes,intermediateSha256,compressedBytes,compressedSha256,data`로 원 bytes/SHA·중간 bytes/SHA·packed bytes/SHA를 구분한다. 현재7키 v5를 이 의미로 재해석하지 않는다.
4. LZMA-alone header는 중간 bytes에 결속하고1MiB/lc3/lp0/pb2를 먼저 검증한다. 기존 bytefork의 실제 EOS·정확 소비·range0·유한 연산과2MiB 출력/1MiB dictionary 한도를 보존한다. native도8MiB memlimit·중간크기+1 출력·실제EOF/추가 입력 없음이 필요하다.
5. strict UTF16LE 역변환은 odd bytes·고립 surrogate를 거절하고 BOM 처리·astral/비정규화 문자열을 정확히 다룬다. UTF8 쓰기 전에 원 declared 크기(최대2MiB)의 출력 공간/유효 범위를 확보하고, 전체 입력 소비와 정확한 written 크기를 확인한다. encode 후 크기 검사만 하는 방식을 쓰기 전 상한 보장으로 취급하지 않는다. 원 bytes/SHA와 비교한 뒤 변경 없는 v3 codec/13필드·행 순서/검색으로 넘긴다. 중간 SHA가 원 SHA를 대신하지 않는다.
6. 미래 운영안은 역변환/원 SHA까지 worker15초·종료/취소/타이머 정리에 포함하는지 확인한다. 중간/원 출력 상한이 전체 프로세스 heap이나 모든 파이프라인의15초 상한 증명은 아니다. 변환 작업도 별도의 유한 입력/출력과 실패 경계를 가져야 한다.

## 다음 판단과 적용 경계

다음 기존12/17 18:30에는 새 source와 실제98k/100k 경계를 먼저 확인한다. UTF16LE의 신규 변환기/worker/helper/loader·초기 비용을 포함한 완전한 요청 경로와 입력 범위/실패 계약을 검토하고, 그 여유가 실제 증가 추세에 비해 충분한지 판단한다. 부분 비용이나 한 코퍼스 성공만으로 운영 포맷을 늘리지 않는다. 더 큰 여유를 주지 못하면 일회성 축소를 반복하기보다 로드맵의 검색 용량 구조를 다시 선택한다.

현재 v5·기존 호환 bytes/원 권한·일반 게시 경로는 유지한다. 미래 운영안을 선택할 경우 새 경로/명시 포맷, 실제 cutover의 v5 bytes 보존, 생성 경로/해시·전체 request closure/초기예산·원 데이터/검색/Unicode/위조·실패/취소·기존호환·독립검증·정확CI/실제HTTPS를 확인해야 한다. 이 문서는 구현/통합/배포 완료나 일반 게시의 새 승인자·검증 예외를 만들지 않는다. 개인DB·R2·새 과금/공개 범위는 이번 실험에서 바꾸지 않았다.
