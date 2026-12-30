# 검색7 전달 프로필과 원본 결속 질의 대조 계약

현행 일반 게시의 전달 경로는 [12/29 정적 색인 전환](#2026-12-29--정적-색인과-기존-검색-주소의-전환)을 따른다. [정오 운영 인수](../../operations/runs/20261229T042911Z-81374fee-7cd5-4ea4-8b0a-fa1bc6bb25e2.md)에서 실제 공개12ef와 고정 질의별 cold/next·전체파일·frozen 경로의 서로 다른 비용을 확인했다. 아래 §1–10의 Node/Workers·전체전송 가정과 날짜별 수치는 당시 설계·구현·제한으로 보존하며 현행 전체 코퍼스/임의질의100k 보장으로 해석하지 않는다. 이 계약의 정본 경로는 `publication/search-compatibility/search-delivery-query-contract.md`다.

운영팀(ADOPT)은 이 계약의 개발·독립 검증·운영 인계를 맡는다. 편집부(AEDAUT)의 내용·번역·과학 감수·개별 발행 권한을 유지한다. 서버 검색, 별도 서비스, 과금, 질의 저장·로깅은 선택하지 않았다.

## 1. 이미 확인한 것과 아직 확인하지 않은 것

현재 공개 `366179b5f54a08aa48f7cdc84f596155955d3f1d`의 정상 CI 비용은 활성7 `99,962B`, 하드여유 `38B`다. 초기104화면 최대 `70,060B`, 달력 `41,044B`, cold 최대 `111,104B`는 해당 정상 소스에 묶인 근거다. 원래100,000B 하드·cold 규칙을 통과했으며 현재 공개 장애로 분류하지 않는다. 이 수치는 다음 게시물의 수용 약속이나 일일 성장률이 아니다.

기존 guarded byte5의 local identifier만 바꾼 사적 출력은 `14,051B`, SHA-256 `65d249ad45ed4f57782ab4b71cb4fb025bc3de8ac7e6430267a487a53b3d30df`, gzip `4,951B`다. 기존 byte5 gzip `5,640B`와의 차이는 **총689B**다. 이 출력의 lexical-binding AST·함수명·공개 이름·속성·literal·연산자·제어 흐름·가드·라이선스 일치는 확인했지만 실제 decoder·Worker·브라우저 실행은 하지 않았다. 다시 인쇄·압축·AST 검사하지 않고 이 결과를 재사용한다.

`84,628 + 8,982 + 712 + 4,951 = 99,273B`는 기존 packet·runtime·Worker 비용에 새 byte 출력만 넣은 산술이다. 새 Worker·runtime·controller·경로 선택과 모든 실제 의존성의 비용이 빠졌으므로 채택 가능한 완성 closure가 아니다. 유한한 자원 절감과 장기 자료 성장은 별개다. URL4·5 literal의 `+683B` 악화와 Hangul2/새8 layout의 순276B 미채택, 실패한 recipe와 미수행 Worker 범위는 기존 기록을 재사용한다.

## 2. 먼저 구별할 전달 방식 두 가지

현재 `scripts/site_search.py`의 `LEGACY_METADATA`, `V2_METADATA`부터 `V6_METADATA`까지는 전환 시점 snapshot이며 현재 페이지를 다시 열어 최신7을 읽는다고 명시한다. **현재7은 아직 snapshot이 아니다.** 원 controller7은 고정 경로 `assets/search-records-v7.bin`을 요청하고, 그 경로에는 새 게시 때마다 최신 호환7 packet을 쓴다. HTML SHA는 빌드·캐시 힌트이며 packet은 자신의 header·SHA·크기·EOS로 검증된다.

| 선택 | 원7의 자료 범위 | 실제 남는 제약 |
| --- | --- | --- |
| L. 기존 최신7 packet을 공유 | 기존 controller/runtime/Worker5/byte5는 새 활성 프로필과 같은 최신 packet을 계속 읽는다. | 원7 closure도 계속 `8,982 + 712 + 5,640 + 최신packet`으로 계산한다. 현재38B 제약이 그대로 남는다. 새 byte의689B를 generic 최대나 원7의 성장 여유로 보고할 수 없다. |
| S. 자원 프로필을 분리하고 원7을 snapshot으로 전환 | 원7의 원래 경로·코드·packet을 검증한 전환 소스에 고정한다. 현재 페이지는 별도 활성7 프로필과 새 packet 경로를 읽는다. | 원7의 최신성 의미가 기존1–6처럼 전환 snapshot으로 바뀐다. 정확한 전환 소스·원13필드·행순서·coverage·SHA·크기·기존 URL과 stale/hot-cache 동작을 명시하고 검증해야 한다. 저장 증가와 새 closure 비용도 계산한다. |

서로 다른 이름의 byte/Worker만 추가하거나 원7 runtime에 선택 분기를 더해도 L의 성장 제약은 사라지지 않는다. 공유 runtime 증가가 원7 비용을 더 높일 수도 있다. S는 기존1–6의 생명주기와 맞는 검토 대상이지만 아직 선택·구현하지 않았다. 검증된 버전 전환은 기존 ADOPT 유지보수 권한 안의 작업이며 새로운 일반 발행 승인자를 만들지 않는다. 현재 부족한 것은 전환 범위·최신 소스·비용·캐시의 기술 근거다.

## 3. S를 선택할 때 사용할 고정 자산 배치

아래 이름은 구현 후보의 닫힌 경로 집합이다. 전달 **프로필** 식별자는 `main-four-binary-local-byte-v1`이며 Binary7 wire/protocol version은 계속 `7`이다. `ATRL7\n`, ordered6-key header, 원 v3 13필드·UTF16, preset6/dictionary1MiB, Worker5의 네 요청 키·두 응답 키와 모든 입력·출력·연산·취소·EOS 한도는 바꾸지 않는다. 형식8이나 새 codec을 암묵적으로 도입하지 않는다.

| 역할 | 보존할 원래 경로 | 제안하는 활성 프로필 경로 |
| --- | --- | --- |
| controller | `assets/site-search-v7.js` | `assets/site-search-v7-local.js` |
| 메인 네 멤버 runtime | `assets/site-search-runtime-v7.js` | `assets/site-search-runtime-v7-local.js` |
| Worker shim | `assets/site-search-lzma-worker-v5.js` | `assets/site-search-lzma-worker-v7-local.js` |
| guarded byte decoder | `assets/site-search-lzma-byte-v5.js` | `assets/site-search-lzma-byte-v7-local.js` |
| 자료 packet | `assets/search-records-v7.bin` | `assets/search-records-v7-local.bin` |

원 Worker5 SHA `8181100f76b77b57389fa2f18d245423b83f3907127408ef7d1cfb91abc69690`, byte5 SHA `b1098880a9791f4e1826667d9a18bc2959391bc6e76920e1fa9510a28a4d29ee`와 원 runtime7 SHA `83b0dc9b04e08d1f268d922f38ac07087d5ea1b98a20c8da59c97d56b7e10863`는 보존 대상이다. 원5·6 loader도 같은 Worker5/byte5를 계속 사용한다. query의 `?v=`만 바꾸어 같은 파일 경로에 두 본문을 제공한다고 가정하지 않는다.

S의 전환 packet은 구현 직전 최신의 검증된 공개/결합 소스에 다시 결속한다. 현재3661을 미래 전환 소스로 확약하지 않는다. 선택한 packet을 `publication/search-compatibility/v7-<전환소스앞8자>.bin`과 원래 공개7 경로에 정확히 보존하고 `V7_SOURCE`, `V7_SHA256`, `V7_REVISION`, `V7_METADATA`에 bytes·records·coverage·snapshot 범위를 둔다. 별도 활성 경로만 새 `build_records()` 결과로 갱신한다. 두 경로의 논리 용량과 복구 사본은 모두 계상한다.

### 코드와 생성 경로

1. `scripts/public_assets/site-search-v7-local.source.js`는 원 controller7의 흐름을 유지하고 packet·runtime 파일명을 새 경로로 선택한다. 현재 HTML은 `data-search-format="7"`과 `data-search-runtime-profile="main-four-binary-local-byte-v1"`을 함께 선언한다. 새 controller는 이 조합을 검증하며 메인 runtime을 항상 한 번 읽는다. 이미 있는 구6/구7 전역이 새 runtime 읽기를 생략하게 하지 않는다. 원 controller7 파일은 바꾸지 않는다.
2. `site-search-binary-v7-local.source.js`는 원 `site-search-binary-v7.source.js`와 **Worker basename 한 곳만** 다르다. `decodeAsync()`의 header·view 복사·hash·same-origin·메시지·timeout·signal·정리·fatal UTF8·v3 decoder 동작과 `{version:7, decodeAsync}` 공개 API를 유지한다. 새 helper도 `SiteSearchBinaryV7`을 제공한다. 원 helper와 원 runtime7은 그대로 둔다.
3. `site-search-lzma-worker-v7-local.source.js`는 원 Worker5 shim에서 import할 byte basename만 바꾼다. `decoderVersion`의12-hex 형식, `BoundedLzmaBytes.version === 1`, preflight와 compressed/raw SHA, 단일 처리·실패 응답·종료를 유지한다. eval·Blob Worker·자동 fallback·외부 출처는 추가하지 않는다.
4. 새 byte 출력은 이미 검증한 `14,051B` 아티팩트를 재사용한다. 읽기 원본을 복제하지 않고 원 guarded `site-search-lzma-byte-v5.source.js`와 원 printing-only `site-search-lzma-byte-v5.js`를 파생 입력으로 결속한다. 기존 `lzma-js-provenance.json`의 upstream·guard·MIT 정보를 보존하고 새 파생 경로를 별도 명세에 기록한다. `preflight`·`decodeBytes` 함수명, `LZMA`/`BoundedLzmaBytes` 전역·CommonJS export와 `limits`를 바꾸지 않는다.
5. 제안할 `scripts/build_search_local_profile.py`는 source-bound byte edit recipe에서 새 byte 기대값을 재생성하고, 검증된 원 runtime7에서 고정 Worker 문자열 한 곳만 치환해 새 runtime 기대값을 만든다. 원 `build_search_runtime_v7.build_bundle_bytes()`/`validate_bundle()` 결속을 먼저 확인하고 치환 위치·old bytes/SHA·횟수1·결과를 검증한다. 새로운 MiniSearch/core/v3 최적화나 재-minify는 필요하지 않다. 새 helper를 포함한 메인 네 멤버와 결과의 정상화 AST 결속도 별도로 검증한다. 기존 output 자신을 재생성의 입력/기대값으로 삼지 않는다.
6. `scripts/search-local-profile-v1.json`에는 byte 파생 입력·typed 고정 옵션·원 byte edit slices·Terser5.44.1/Acorn8.19.0 결속·AST/라이선스 증거, runtime의 원83b0 입력과 한 곳 치환, 새 파일별 source/output SHA·크기와 네 의존성을 둔다. publisher/CI는 이 기대 bytes를 읽기 전용으로 검증하며 자동 설치·인쇄·수선하지 않는다.
7. `scripts/print_listing_assets.cjs`는 현재19개를 모두 쓰는 도구다. 최소 변경안은 명시적 `--profile search-local-v1` 모드를 추가해 새 controller/helper/shim 세 쌍만 printing-only로 출력하고 `scripts/search-local-print-v1.json`에 기록하는 것이다. 기본19개 출력과 `print-only-listing-assets.json`, 원 runtime6/7의 입력 manifest는 이 모드가 건드리지 않는다. 새 byte의 mangling 결과를 compression:false/mangling:false인 원 printing manifest에 섞지 않는다.

### 현재 producer·validator·예산에 필요한 변경

| 기존 지점 | 필요한 닫힌 변경과 유지할 거절 |
| --- | --- |
| `site_search.ASSETS`, `DATA_FILES`, `FROZEN_ASSETS` | 새 공개 controller/runtime/Worker/byte 네 JS와 새 binary 경로를 추가한다. 새 Binary7 helper는 bundle 생성 입력이며 기본적으로 별도 공개 파일을 추가하지 않는다. S에서는 원7 controller/runtime/packet도 전환 pin으로 보존한다. 원1–6·Worker5·byte5 pin을 바꾸지 않는다. |
| `site_search.build_search()` | `build_records()`·`encode_records_v3()`·`encode_binary_transport()`로 만든 현재 packet은 새 활성 경로에 쓴다. 원7 경로는 snapshot bytes를 쓴다. 13필드·순서·URL·coverage와 모든 원본 등록을 그대로 유지한다. |
| `validate_runtime_bundle()` | 원 runtime7 결속과 별도로 새 `validate_profile()`를 호출한다. 원본·printing·byte 파생·한 곳 치환·source/output·라이선스 오류는 거절하며 수선하지 않는다. |
| `SearchForms.handle_starttag()`, `STAMP_KEYS`, `search_script()`, `_current_loader()` | 새 loader basename과 profile stamp를 정확히 인식한다. 현재 생성 entrypoint는 새 profile/loader/runtime/Worker/byte의 정확한 hash prefix 조합이어야 한다. 누락·중복·잘못된 상대경로·encoding/query·교차 profile 혼합을 거절한다. 원 cached HTML에 새 stamp가 없다는 이유로 원래7 loader를 바꾸거나 깨뜨리지 않는다. |
| `site_search._read_wire()`, `validate_search()` | 원래 binary 경로와 새 binary 경로를 정확히 구별한다. manifest version7 안에서 profile·현재 packet·원7 snapshot을 각각 검증하고 현재 packet의 full13 decoded값을 현재 `build_records()`와 대조한다. JSON으로 binary를 읽거나 새 profile을 version8로 해석하지 않는다. |
| `reader_engagement_publish.validate_public_artifact()` | `verified_search`는 기존 실제 `validate_search()` 성공 뒤에만 true다. 새 `.bin` 허용은 이 성공과 **두 정확한 검색 경로**에만 연결한다. 임의 `other.bin`, 미검증 `verify_search=False`, 잘못된 packet/source/manifest는 계속 거절한다. 일반 `.bin` 확장자 허용을 추가하지 않는다. |
| `prepare_publication.prepare_candidate()` | 현재 exact binary seed 사전 검사(1f5)를 유지하고 원/새 두 exact binary 중 하나가 있으면 복사 전에 실제 전체 검색 검증을 요구한다. 임의 다른 binary의 존재를 허용 근거로 삼지 않는다. |
| `site_payload_budget.SEARCH_CLOSURES`, `LAZY_SEARCH`, `Resources`, `check_budget()` | 기존v1–v7 완전 closure와 새 profile의 완전 closure를 각각 계산한다. 현재 HTML의 format7과 profile을 함께 선택한다. 잘못되거나 누락된 현재 profile을 generic 파일 존재만으로 complete라 하지 않는다. generic 최대는 모든 지원 closure의 최대다. |
| `reader_engagement_publish.build_updates()`, 등록·보존 선언 | 자산 경로·listing/search entrypoint 변경이 글·PDF·원호·필기·알림 내용 개정으로 승격되지 않는지 기존 정합성 경로로 검증한다. 새 공개 자산과 원7 snapshot의 정확한 전후 해시·보존·복구를 선언하고 동시 새 게시물을 유지한다. |

새 profile 비용은 새 runtime + 새 Worker + 새 byte + 새 현재 packet의 실제 gzip 합이다. 초기 HTML·새 controller의 실제 비용과 same-source cold/달력 검사는 별도다. 기존보고의 `lazy_search_gzip_by_format["v7"]`는 원7 비용을 보존하고 새 `lazy_search_gzip_by_profile`/`active_search.declared_profiles`로 새 profile을 구별하는 방식이 가능하다. 현재 예산은 HTML 선언뿐 아니라 지원 파일이 존재하는 형식도 열거한다. 새 profile도 파일 존재로 계산하며 inactive라는 이유로 generic 최대에서 빼지 않는다. 현재 generic 최대는 고정v5의99,975B이고 원7은99,962B다. schema 최종 이름은 구현 전에 고정하되 generic·active·보존 비용을 섞지 않는다. 모든 원래100k·cold 규칙과98k 정보선은 유지한다.

## 4. 자산 후보의 필요한 수용 근거

아래는 앞으로의 검사 범위이며 이번 계약 작성에서 실행하지 않았다.

- 원 Worker5/byte5·원7 controller/runtime와 선택한 snapshot의 raw SHA·크기·원13필드/UTF16/행순서가 유지된다. 새 byte는 저장한65d249 출력과 일치하며 source recipe로 독립 재생성된다. guard·ABI·라이선스와 새 runtime의 단일 경로 치환이 결속된다.
- 실제 새 decoder/Worker 경로에서 유효 tail과 경계 입력·손상·truncation·EOS·output/work cap·취소·15초 Worker 종료·실패/정리·메시지 형태를 기존 의미로 검증한다. AST 일치를 이 결과로 대체하지 않는다. 기존 호환 검사에서 이미 확인한 것을 무조건 다시 전부 돌리지 않고 바뀐 경로와 필요한 old/current 조합을 선택한다.
- 원7 HTML×hot cache, 원7 HTML×cold cache, 새 profile HTML×hot old globals, 새 HTML×cold, stale version hint, 새 페이지의 새 packet, profile/runtime/Worker/byte stamp 혼합·실패를 구별한다. S에서는 원7이 명시한 snapshot을 받고 현재 페이지 reload가 최신 활성 profile을 받는지 확인한다. 원7 URL을 최신이라고 보고하지 않는다.
- 실제 완성 후보에서 두7 closure·원1–6·초기/cold 예산과 모든 원본·판본·URL·ID·필기·catalog/update 관계를 확인한다. 정확 소스 CI, 기존 단일 정상 배포, 실제 HTTPS와 공개 브라우저는 그 뒤 별도 단계다. 구현을 배포·기기·실사용·실효quota·개인 DB 복원 완료로 올리지 않는다.

## 5. HTTP와 독립된 질의 대조 read model

장기 선택 A(정적 사전 색인/metadata)와 B(기존 Worker의 읽기 전용 질의)는 아직 선택하지 않았다. 먼저 두 선택이 같은 결과를 내는지 대조할 작은 순수 모듈을 만든다. 서버 endpoint·D1 쓰기·질의 로깅·새 브라우저 경로를 이 단계에 연결하지 않는다.

제안 파일은 `scripts/search_query_contract.cjs`, 독립 fixture는 `tests/helpers/search_query_contract_fixtures.cjs`, 검사는 `tests/search_query_contract.test.cjs`다. 기존 MiniSearch `7.2.0`, `site-search-core.js`, `site-search-wire-v3.js`를 주입하며 원 Core API를 고치지 않는다.

```text
bindQuerySnapshot({revision, rawV3, rawV3Sha256}, {MiniSearch, core, wire, yieldTask, now})
  -> Promise<BoundSnapshot>
evaluateQuery(snapshot, rawQuery, scope = "all", {signal, generation, isCurrent})
  -> BoundResult(identity, generation, originalRows)
pageQuery(boundResult, {offset = 0, count = 10, expectedIdentity, generation, isCurrent})
  -> {identity, total, offset, nextOffset, rows}
```

`revision`은 source40-hex, `rawV3Sha256`은 실제 canonical v3 raw bytes의 SHA다. canonical 원본은 `site_search_gzip.canonical_json()`의 compact JSON·UTF8/backslashreplace·마지막LF다. 필드 순서는 `id, scope, title, title_en, url, url_en, date, titles, topics, summary, summary_en, text, headings`이며 모두 원 string을 보존한다. raw bytes를 자신의 검증된 snapshot으로 보존하고 fatal UTF8·기존 v3 decoder의 13필드·행순서·UTF16·크기 제한을 거친다. 해시는 발행자 인증이 아니다. snapshot은 원본 row 전체와 source identity에 결속되며 caller의 이후 배열/객체 변경으로 질의 중 자료를 바꾸지 않는다. engine/vendor/core/wire source SHA도 대조 receipt에 둔다. `BoundResult`는 계산한 query/scope와 전체 원 결과를 immutable handle로 보유하며 다른 query의 다음 page와 섞지 않는다. 이를 서버 cursor나 질의 로그로 직렬화하는 것은 이번 단계가 아니다. 새 출력 프로젝션이 필요하면 full13 원본을 보존한 별도 명시 schema로 검토한다. BoundResult와 page는 원13필드를 그대로 보존하고, 일반 검색에는 기존 Core가 덧붙이는 score를14번째 키로 유지한다. 날짜·빈 query 결과는 원13필드만 가지며 score를 새로 붙이지 않는다.

### 그대로 대조할 의미

| 항목 | 대조 기준 |
| --- | --- |
| raw query / UI | `Core.search`에180 제한이나 새 정규화를 넣지 않는다. URL 초기화/popstate의 `(q || "").slice(0,180)`, input의 기존 `maxlength`, run의 trim은 UI 경계다. **slice는 NFKC 전의 UTF16 code units**다. 정규화 뒤 길이가 늘어도 다시 자르지 않는다. 원 Core의 raw 입력/coercion 영역을 그대로 둔다. |
| 검색어 처리 | 원 core의 NFKC, `toLocaleLowerCase("en-US")`, 공백 처리, QML/QEC/MLFF alias, Unicode tokenization, AND·boost·prefix·fuzzy:false를 사용한다. 전처리한 단어 집합을 임의로 줄이거나 제목만 검색하지 않는다. |
| 점수와 scope | 전체 snapshot으로 한 MiniSearch engine의 전역 통계를 만든다. 일반 검색은 전역 검색·점수 계산 뒤 scope를 필터한다. scope별 별도 index의 점수나 필터 먼저 적용한 BM25 통계로 대체하지 않는다. |
| date / empty | 원래 날짜 분기와 빈 query 분기는 original records를 scope/date 조건으로 고르고 date 내림차순·ID 오름차순으로 정렬한다. 일반 검색의 score를 인위적으로 붙이지 않는다. 일반 검색은 score 내림차순, date 내림차순, ID 오름차순이다. |
| 페이지 | 전체 원 결과를 결정한 뒤 offset/count로 나눈다. total은 필터 후 전체 결과 수, nextOffset은 같은 identity·질의·generation에 묶인다. 같은 결과를 이어붙였을 때 원 순서·중복 없음·종료가 정확해야 한다. snapshot이 바뀌면 이어 읽기를 조용히 혼합하지 않는다. |
| 취소·판본 | signal/generation은 계산 전후와 page 반환 직전에 확인한다. 완료한 동기 검색 CPU를 취소로 되돌렸다고 주장하지 않는다. 오래된 generation/identity는 명시적 stale/cancel 결과로 구별하고 빈 검색 결과로 위장하지 않는다. |
| safe URL / render | 현재 controller는 언어에 따라 `url_en` 또는 `url`을 원문 그대로 선택한다. books는 HTTPS, 다른 scope는 root와 같은 origin 및 root pathname prefix를 요구한다. 이 검사는 결과 page를 자른 뒤 render에서 링크를 건너뛰는 판단이며 total은 Core 결과 수를 유지한다. 순수 질의 모듈이 이를 이유로 원13필드·ID·질의 결과·total을 필터하거나 고치지 않는다. HTTP 요청이나 새 외부 URL 허용을 추가하지 않는다. summary230자 표시도 render 경계이며 원본/질의 row를 자르지 않는다. |

독립 fixture는 현재 corpus나 저장한 모델을 재생하지 않는 작은13필드 자료로 만든다. 다중 scope가 같은 term을 공유해 **전역 점수 후 scope 필터**와 scope별 재색인의 차이가 드러나야 한다. 한국어·영어 alias, NFKC가 길이를 늘리는 문자,180 경계의 astral/고립 surrogate, 공백·날짜·월·빈 query, 점수/date/ID 동점, 영문 URL 부재, book HTTPS·외부 origin·root 밖 경로를 포함한다. 판본 불일치·동일 query의 모든 page 합·page 사이 generation 변경·입력 객체 변경과 cancellation을 확인한다.

oracle은 바뀌지 않은 `core.create()`/`createAsync()`와 full13 원본이다. IDs·정확한 scores·키/값·순서·total·page 합과 UTF16 code units를 직접 비교한다. 임의의 epsilon이나 순위 허용 오차를 넣지 않는다. 구현자가 만든 serializer를 기대값으로 다시 읽는 검사는 근거가 아니다. Node fixture의 통과는 실제 browser/Worker·네트워크·플랫폼 Unicode/locale·서버 CPU/요금제 검증이 아니다.

## 6. 최소 다음 범위와 현재의 열린 결정

우선 재개할 수 있는 최소 구현은 **HTTP에서 분리된 위 query snapshot/oracle fixture 경계**다. 새 순수 모듈·독립 작은 fixture·의미 있는 대조만 작성하고 현재 publisher·controller·D1·production route를 연결하지 않는다. 기존 개발 권한 안의 가역적인 작업이며 운영 승인을 다시 받을 이유가 없다. Root가 기존 회차에서 소유·검토 순서를 원장에 연결한다. 구현·발행 날짜나 admission 목표를 이 문서가 배정하지 않는다.

유한 byte 자산 후보는 아래 기술 결정이 닫힌 뒤 별도 한정 구현을 선택할 수 있다.

1. L의 최신 공유 packet을 유지할지, S의 원7 snapshot/새 활성 경로 전환을 선택할지와 exact coverage·cutover 소스를 정한다. L을 유지하면38B 제약이 그대로라는 결과도 함께 인수한다. S의 최신성 의미를 숨기지 않는다.
2. 새 profile의 닫힌 파일·manifest·printing/byte recipe·runtime 한 곳 치환·native binary allowlist와 전체 비용을 확인한다. 저장한689B를 완성 절감으로 가정하지 않는다.
3. stale/hot-cache·HTML/loader/profile 조합과 old/current 자료 범위가 원 계약대로 동작한다는 독립 근거를 만든다. 준비된 후보만 기존 CI/통합/공개 검증 단계로 넘긴다.

서버 검색 선택, 실제 서비스 가용성·CPU/traffic/quota, 질의의 새 네트워크 전달/보존, 새 과금·서비스·권한 확대는 이 순수 경계 밖이다. 그런 안을 실제 선택할 때 해당 데이터 흐름·사용량·복구와 권한을 검토한다. 이번 설계는 서버 검색·유료 활성화·질의 로그·과학 원문 변경을 승인하거나 요구하지 않는다.

## 7. 12/27 재발과 로컬 page 전달 경계

기록 기준 main은 `ff2274d49f1338b5a72a09b52127fa8043f8e35b`, 실제 공개본은 `33d1c1812af1a75d2a1db7013e4374f67c8bf58f`다. S 전환은 이미 완료했고 현재 활성 검색은99,974B/하드여유26B다. 구1–7을 포함한 generic 최대99,993B와 구분한다. `be1619349550990ec309b7364ba57dbb9f5625e3`의 §5 순수 query snapshot/oracle도 구현·독립 검증·정확 source CI·source-only 인수까지 완료했다. 당시의16개 합성 검사군과 독립3군을 이번 새 성과로 다시 세지 않는다. 현재 HTTP·브라우저·publisher·D1에 연결하지 않았으며 A/B는 여전히 미선택이다.

편집부(AEDAUT)의12/25–27 DQB 세 호 결합 후보 `6aac29b351ef860c4947c12e445c4d0cd026e482`는 활성100,396B로396B 초과했다. 개별 호 투영100,191/100,135/100,144B도 초과한다. 현행 검사가 배포 전에 거절한 것이며 현재 공개 검색의 장애나 공급자 CI 실패로 표현하지 않는다. 새 본문·PDF 축약이나 범위 제외·상한 완화를 적용하지 않는다.

같은 후보의 packet SHA `150e4ccbc525657ec517f2f1b138879593be70d2c523bc4eabd544cf0c72b1cb`, 원 v3 `313,080B`/SHA `3d0eedcf23683f8f72e1946f76e93c8eec71dc2c7a7a8c9cd19231fb70407f10`를 사용한 한 번의 순차 비용 시험에서 preset6·1MiB/lc3/lp0/pb2를 유지하고 nice_len128/192/273만 바꾼 결과는100,450/100,465/100,454B였다. 기존 bounded native receiver로 원 bytes를 정확히 복원했지만 각각54/69/58B 악화되어 기각했다. native JSON의 gzip104,550B와 기존 MiniSearch/core/v3의9,912B 합114,462B도 새 receiver 비용 전부터 상한을 넘으므로 채택하지 않는다. 이 수치들은 비용 모형이며 생성기·프로필·배포 변경이나 실제 전송 측정이 아니다. 같은 시험을 다음 회차에 반복하지 않는다.

### 이번에 구현하는 독립 로컬 경계

`scripts/search_query_page_transport.cjs`는 기존 opaque `BoundResult`의 한 page를 고정 envelope로 직렬화하고 다시 읽는 순수 로컬 모듈이다. §5 모듈·MiniSearch·core·wire와 기존 검색 결과는 수정하지 않는다. 별도 HTTP·controller·Worker·cache·cursor·질의 로그·프로필 활성화는 추가하지 않는다.

```text
encodeQueryPage(boundResult, pageOptions, expectedSource, requestIdentity, maxBytes = 100000)
  -> owned Uint8Array
decodeQueryPage(bytes, expectedSource, requestIdentity, maxBytes = 100000)
  -> frozen envelope
```

envelope의 키 순서는 `version, source, request, total, offset, nextOffset, rows`이며 version은1이다. source는 순서가 고정된 `{revision, rawV3Sha256}`다. request는 신뢰한 로컬 호출자가 질의·generation과 짝지은64자리 소문자 hex 식별자다. 이 값은 인증·서버 cursor·질의 비밀보장의 근거가 아니고, 재사용한 식별자를 decoder가 자동 발견한다고 약속하지 않는다. raw query와 사용자 식별정보는 envelope에 넣지 않는다.

encoder는 임의 plain rows 대신 기존 `pageQuery()`의 opaque handle·원 취소/generation 검사와 명시적 source identity를 사용한다. 원 total·offset·nextOffset·13필드 순서/문자열·선택적 마지막 score를 보존한다. 날짜·빈 질의에 score를 추가하지 않고, offset이 total보다 큰 경우 원 offset과 빈 rows/null nextOffset을 유지한다. 전역 순위·total이나 unsafe URL을 전송 단계에서 다시 필터하지 않는다. 렌더의 언어별 링크 선택·안전 URL 판단은 기존 경계다.

UTF16의 고립 surrogate·결합 문자·비BMP 문자도 원 code units를 유지한다. finite score와 offset의 `-0`는 JSON 숫자 `-0`로 명시해 보존하고, JSON으로 정확히 보존할 수 없는 NaN/Infinity score는 닫힌 오류로 거절한다. 문자열별 escaped UTF8 길이를 먼저 계측하고 punctuation·LF를 포함한 공유 byte 상한 안에서만 문자열화·출력한다. 한 page 상한은1–100,000B다. 초과하면 필드 삭제·count 축소·빈 결과·묵시적 다음 page로 숨기지 않는다. 이는 wire 출력의 경계이며 전체 engine/snapshot·JSON parser·프로세스 peak heap이나 전체 검색 CPU 한도를 보장하지 않는다.

receiver는 intrinsic 길이와 nonshared ArrayBuffer brand를 확인한 뒤 상한 내 bytes만 복사한다. fatal UTF8·고정 키/행/숫자/범위·기대 source/request를 검사하고, 고정 canonical 재직렬화와 원 bytes의 완전 일치를 요구한다. 중복·알 수 없는 키·키/필드 순서 변경·잘림·BOM·후행 bytes·비정규 숫자와 잘못된 UTF8은 거절한다. 정상 JSON escape의 고립 surrogate는 거절하거나 정규화하지 않는다. 반환된 envelope/source/rows/각 row는 동결한다.

source SHA/request 일치는 **식별자 일치**다. 수신 row가 실제 oracle corpus의 멤버이거나 올바른 순위라는 증명, 서버 인증 또는 악의적인 sender에 대한 무결성 증명은 아니다. 신뢰한 encoder에서 나온 로컬 bytes의 roundtrip 시험과 실제 네트워크 신뢰 경계를 분리한다. 이 작은 모듈의 검증·정확 source CI·소스 인수는 기존 검색 일감과 실행 기록에 연결한다.

### 다음 실제 전달 선택에 필요한 근거

| 후보 | 다음 검증할 경계 | 지금 완료로 보지 않는 것 |
| --- | --- | --- |
| A 정적 사전 색인/metadata | 같은 full13 corpus·전역 score oracle과 비교하고 최악 질의의 모든 필요한 metadata/page·runtime·인덱스/고정 자원을 합친 원100k 전체 closure를 계상한다. | 작은 page가100k 안이라는 사실이나 단순 shard 분리는 전체 질의 비용 통과가 아니다. |
| B 기존 Worker 읽기 질의 | 위 로컬 경계를 재사용할 수 있으나 query의 실제 전송 표현/UTF16·source 전환·generation·응답/오류와 종료를 먼저 명시한다. 운영 연결 전에 실제 CPU/usage/quota·질의 개인정보/로그·동일출처/HTTPS·장애/복구를 확인한다. | 로컬 serializer는 서버·권한·서비스 가용성·실효quota 검증이나 B 채택이 아니다. |

다음 기존 안전 슬롯에서는 새 로컬 경계의 독립 검증·정확 source CI를 확인하고 source-only 인수를 판단한다. 이미 완료한 oracle/byte 자산/C2·D2/PDF·브라우저·한정 복원은 source와 입력이 같으면 재사용한다. 실제 quota와 네트워크 개인정보 조사는 B의 운영 연결 전 조건이며, 미연결 로컬 개발 전체를 막는 추가 승인 게이트가 아니다. source-only 코드 인수·A/B 채택·운영 연결·미게시 DQB 실제 게재는 각각 별도 사실이다. 공개 S를 계속 유지하며 모든 장기 P1 종료를 다른 독립 작업의 일괄 선행조건으로 만들지 않는다.


## 8. 12/27 저녁 로컬 request 전달 경계

이번 기준 main은 `fc200b0926f669a67e8a069b9075a6464e64a62e`다. §7 page 경계는 feature `2078a172b236f8ce318cc4c61887c062bade0749`의 정확 CI를 거쳐 `c4f0cafbcea2eb11a36d9703bfcb0b01a24e5169`로 source-only 인수되었다. 실제 공개본은 여전히 `33d1c1812af1a75d2a1db7013e4374f67c8bf58f`이고, 세 DQB 후보의100,396B/396B 초과도 그대로다. 이 절은 다음 미완료 경계인 **원문 질의 요청의 로컬 bytes 표현**만 구현한다.

```text
encodeQueryRequest({rawQuery, scope, offset, count}, expectedSource, requestIdentity, maxBytes = 4096)
  -> owned Uint8Array
decodeQueryRequest(bytes, expectedSource, requestIdentity, maxBytes = 4096)
  -> frozen envelope
```

`scripts/search_query_request_transport.cjs`의 wire 키는 `version, source, request, rawQuery, scope, offset, count` 순서이며 version은1이다. source는 기존 순서의 `{revision, rawV3Sha256}`, request는64자리 소문자 hex다. encoder options는 순서에 상관없이 네 own key만 요구하며 symbol·비열거 extra도 거절한다. rawQuery와 scope는 primitive string, offset은0 이상 safe integer, count는1 이상 safe integer로 명시한다. offset의 `-0`도 원 Number 값으로 보존한다. 자동 기본값·숫자/객체의 문자열 coercion은 추가하지 않는다.

문자열의 원 UTF16 code units를 보존한다. trim·NFKC·대소문자화·alias·180자 절단을 직렬화 단계에 넣지 않는다. 빈 scope·알 수 없는 scope·대소문자나 공백이 다른 scope도 `all`로 바꾸지 않고 기존 Core에 그대로 전달한다. 기존 Core의 임의 raw 입력/coercion 영역은 바꾸지 않는다. 이 모듈은 명시적인 string 요청을 위한 별도 typed wire 경계다. UI의180 code-unit slice와4,096B wire 상한은 서로 다른 조건이며,180을 넘는 문자열도 wire cap 안이면 보존한다.

4,096B는 모든 키·문자열의 escaped UTF8·구두점·마지막LF를 합친 요청 한 건의 상한이다. 호출자는1–4,096B 내에서 더 작은 cap을 고를 수 있다. 초과하면 원문 절단·필드 생략·count 축소·빈 query·빈 결과로 숨기지 않고 고정 code의 오류를 반환한다. 디코딩 전 intrinsic byte 길이와 nonshared backing brand를 확인해 작은 owned copy를 만든다. fatal UTF8·고정 schema·기대 source/request·정확 canonical bytes 일치를 요구하며 중복/추가/순서가 다른 키·잘림·BOM·후행 bytes·비정규 숫자는 거절한다. 정상 JSON escape의 고립 surrogate는 보존하고 envelope/source는 동결한다. 이 상한은 engine 전체·프로세스 peak heap·검색 CPU·전체 질의 전달 비용 한도가 아니다.

기존 page codec과 request codec은 `scripts/search_transport_json.cjs`의 작은 내부 canonical writer/byte-copy를 공유한다. helper는 검증한 고정 schema만 직렬화하며 schema·source·query 판단을 대신하지 않는다. page의 공개 exports·wire·키 순서·원 score/offset의 `-0`·상한·오류 code는 유지한다. 기존 page 구현과의 기계적 본문 대조와 필요한8개 회귀군으로 추출을 확인하고, request의7개 새 검사군 및 독립3개 in-memory roundtrip군을 별도로 구분한다. 같은 원 oracle·PDF·압축 모형 전체 검사를 새 성과로 반복 계상하지 않는다.

원문 query가 처음 포함되는 이 bytes는 이번 시험의 메모리 안에서만 다룬다. HTTP·URL·controller·Worker·publisher·D1·cache·cursor·질의 저장이나 로그에 연결하지 않는다. 오류에는 고정 code만 넣고 query를 덧붙이지 않는다. 신뢰한 호출자가 이미 선택한 snapshot의 identity를 기대값으로 주며, 요청의 source로 파일·DB·다른 snapshot을 자동 선택하지 않는다. decoded query를 기존 `evaluateQuery`에 정확히 한 번 넘기고 동일 `BoundResult`에서 page를 만든다는 연결은 독립 합성 fixture에서만 시험한다.

request identity는 호출자가 질의·generation과 짝지어 관리할 값이며 인증·재전송 방지·비밀보장이나 결과 정답 증명이 아니다. generation·signal·isCurrent는 신뢰한 로컬 호출자에게 남겨 wire로 직렬화하지 않는다. 기존 opaque 결과의 취소·stale 검사를 새 callback이나 request identity로 되살리지 않는다. 실제 프로세스·네트워크의 판본 교체·generation 매핑·응답/장애/종료와 보존 정책은 아직 구현하지 않았다.

이 구현과 정확 CI/source-only 인수는 P1 전달 경계를 한 단계 준비한 것이다. A 정적 전달/B 기존 Worker 질의는 미선택이며, 전체 원100k closure·실효quota·질의 네트워크 개인정보·동일출처HTTPS·CPU/usage·복구를 확인한 것으로 올리지 않는다. quota가 미확인이라는 이유로 미연결 로컬 개발 전체에 새 승인 단계를 만들지도 않는다. 다음 기존 슬롯에서는 A/B 선택에 필요한 한정 근거 또는 독립적으로 준비된 기술 수정의 최신 source 결속을 이어간다. 운영팀(ADOPT)의 기술 인수와 편집부(AEDAUT)의 실제 DQB/번역 발행을 구분한다.

## 9. 12/28 새벽 기존 Worker와 로그 경계의 읽기 근거

이번 회차의 주요 기술 작업은 새 serializer/서비스 구현이 아니라 **실제 운영 Worker·로그 경계와 야간 새 공개본을 A/B 선택 근거로 인수**한 것이다. 기준 source·실제 공개는 `1b3fd727299d73818ffaf31f93813c19d90797f9`이며 [실행](../../operations/runs/20261227T203337Z-4f3ee0b9-ebdb-47b5-84fe-f657fce142ed.md)에 stage와 조회 범위를 구분한다. 기술 근거 고정시각 `2026-12-27T20:49:24.581948+00:00`은 실행 종료시각이 아니다. §1–8의 원 입력·oracle·request/page wire·취소/generation·권한과 날짜별 결과를 바꾸지 않았다.

새 정상 [CI](https://github.com/Infant83/AI_Tech_Review/actions/runs/52126040928) attempt1의 build/deploy/recovery-copy/notify-readers와 필수16, 실제 HTTPS raw seal을 확인했다. 현재 S closure는99,983B/원100,000B 여유17B다. 기존6aac의100,396B/+396B는 해당 원소스의 미게시 거절 측정이며, **1b3와 세DQB를 동시 보존한 새 결합비용은 재계산하지 않았다**. +9B를 후보에 선형 가산하거나 당시 거절값을 fresh fit으로 바꾸지 않는다. b365/C2·D2도33d 기준 날짜별 근거이며1b3 재결속·현재15입력 전체fit을 완료로 쓰지 않는다.

기존 cache CLI의 인증과 실제100% serving 배포를 읽었다. 운영 runtime은 standard·compatibility date2026-08-06이다. 실제 settings GET200에서 `observability.enabled`·`logs.enabled`·`persist`·`invocation_logs`가 true, sampling0.1, `redact_query_string` false, logpush false임을 확인했다. 구독 조회는403/code10000으로 실제 plan·효과한도는 UNKNOWN이다. runtime의 standard 표기나 인증 성공만으로 유료 plan·CPU 한도·잔여quota를 추정하지 않는다. 새 설치·토큰/권한 확대·설정·배포·과금 변경은 없다.

기존 Worker의 고정 UTC24시간(2026-12-26T20:47:47+00:00–2026-12-27T20:47:47+00:00) GraphQL read query는 HTTP200/GraphQL errors0, 요청1,272·오류0과 CPU raw P50=380/P99=10,333을 반환했다. CPU 단위는 **UNVERIFIED이며 변환하지 않는다**. 이는 기존 운영 workload의 집계로 미래 검색·최악 질의 CPU·전체100k 비용·계정 요금제/효과한도 합격이 아니다. 원시 invocation·URL/query·ID/IP·credential은 읽기 결과나 공개 기록에 복제하지 않았다.

[공식 Workers Logs 기준](https://developers.cloudflare.com/workers/observability/logs/workers-logs/)은 invocation metadata에 redaction 후 request URL/query가 포함될 수 있고 기본 query-string 제거가 false임을 설명한다. 따라서 미래 검색어를 URL의 q 등으로 보내는 선택은 현재 실제 로그 설정과 개인정보/보존 경계를 함께 검토해야 한다. sampling0.1이나 앱의 오류명 제한은 비수집 증명이 아니다. 이 관찰은 **현재 검색어 노출 사고를 확정한 것이 아니며**, 새 검색 endpoint·질의 저장/로깅을 활성화하지 않았다. [공식 Observability 보존 기준](https://developers.cloudflare.com/observability/pricing/)의 기본7일과 실제계정/별도destination 설정도 구분한다.

A 정적 사전색인/metadata와 B 기존 Worker 읽기 질의는 아직 선택하지 않았다. A는 원 full13/global score oracle과 모든 필요한 metadata/page·runtime/index/고정 자원의 원100k 전체 closure를 확인해야 한다. B 운영 연결은 실제 plan·효과한도·CPU단위/새 질의 비용·개인정보/로그·동일출처 HTTPS·실패/복구의 남은 근거를 확인한다. 미연결 로컬 개발 전체에 새 승인 게이트를 만들지 않는다. 다음 기존12/28 13:30 계획·정식에서 원P1 지연과 남은 선택 근거 또는 기존 badge의 최신source 결속을 재평가한다. 오늘05:30에 원13 정식·주간·월간 검토를 반복하지 않았고, 콘텐츠·과학감수·개별 발행은 AEDAUT에 유지한다.

## 10. 12/29 새벽 격리 HTTP 시제품과 고정 코퍼스 검증

운영팀(ADOPT)은 예정된 B의 읽기 전용 질의 경계를 `scripts/search_query_http_preview.cjs`에 격리 구현했다. 신뢰한 호출자가 이미 결속한 snapshot 하나와 HTTPS origin·경로를 주입한다. Node의 Fetch `Request`를 받아 기존 request codec으로 해석하고, 원 Core 질의를 한 번 수행한 동일 결과를 기존 page codec의 bytes로 돌려준다. 새 query serializer·source lookup·응답 cache·파일/DB/네트워크·로그를 설치하지 않는다. 실제 Worker·router·wrangler 설정·브라우저·출판 프로필은 이 모듈을 import하지 않는다. CJS와 `node:crypto`를 쓰는 로컬 구현이며 Workers ESM 호환성과 운영 연결을 검증한 것이 아니다.

정확한 URL과 Origin, POST, JSON media type, encoding·framing·요청 식별자를 검사한다. 검색어를 URL에서 받지 않으며 오류에도 반사하지 않는다. Origin과 64자리 request identity는 인증·비밀보호·재전송 방지가 아니다. 요청은 신뢰한 고정 snapshot과 일치해야 하며 요청의 source로 다른 자료를 고르지 않는다. raw query·scope·offset·count를 trim·NFKC·대소문자화·UI180자 절단·기본 scope 대체 없이 기존 경계로 전달한다. 페이지 overflow를 count 축소나 빈 결과로 감추지 않는다.

실제 스트림 바이트와 선언 길이를 함께 확인한다. 기존 bounded-copy helper의 intrinsic typed-array 길이·nonshared backing·owned copy를 재사용해 일반 프로퍼티의 위장 길이가 복사 전 4,096B 제한을 우회하지 못하게 한다. 빈 chunk가 바이트를 쓰지 않는 무한 microtask 루프를 만들지 않도록 거절한다. body 읽기에는 기본 1,000ms의 로컬 timeout을 두고, trusted test 설정은 1–5,000ms만 받는다. 이는 검색 CPU의 강제 중단이나 공급자 wall-time 한도가 아니다. 취소·읽기 오류·초과·timeout에는 timer와 listener, 소유 reader를 정리하며 producer의 거절하거나 끝나지 않는 cancel promise를 기다리지 않는다. 이미 다른 reader가 잠근 body의 소유권을 빼앗지 않는다.

성공과 실패 응답에 no-store·nosniff·no-referrer·same-origin CORP를 적용하고 CORS 허용이나 credentials를 추가하지 않는다. 실패는 고정 text와 HTTP 상태로 구분하며 query·source·stack을 넣지 않는다. 동기 Core 작업의 강제 preemption, snapshot 판본 교체와 generation registry, 실제 플랫폼의 raw HTTP URL/header parsing·stream 동작·접근 권한·로그 수집·보존은 이번 로컬 경계 밖이다. POST와 앱의 무로깅만으로 운영 공급자의 비수집을 주장하지 않는다.

새 HTTP 검사 12군과 기존 oracle/request/page 검사 31군, 합계 43군을 통과했다. 독립 원 Core의 full13·전역 점수·순서·UTF16·source identity와 원문 전달·정확 한 번의 질의를 대조했다. 길이 위장·proxy/shared backing·4,096/4,097B·잘못된 길이/UTF8/canonical wire·origin/method·읽기 실패·abort/timeout·page overflow·고정 오류를 포함한다. 기존 CI의 검색 검사 목록에도 새 시험 파일을 연결해 이후 검증에서 누락되지 않게 했다. 기존 codec·가드·예산과 운영 설정은 유지했다.

고정 workload는 미게시 DQB 네 호를 포함한 `96f6496585f77908219315b770a0eaab8a07a16d`(base `9ef6df4…`)의 기존 packet이다. 원 packet 85,948B를 기존 native receiver로 한 번 복원한 rawV3 314,166B/SHA `639bf4f6…`의 268행을 재사용했다. 사이트/PDF를 재빌드하지 않았다. 합성 질의 16개와 전체 27페이지·268행을 독립 Core 기대값과 대조한 43회 HTTP 호출이 일치했다. 가장 큰 응답은 97,570B다. 전체 walk의 요청 7,792B와 응답 521,686B, 합계 **529,478B**는 원100,000B 전체 전달 수용을 충족한 근거가 아니다. 페이지별 cap과 모든 client/runtime·HTTP/TLS·질의 전달을 포함한 closure를 구분한다.

로컬 process CPU와 wall time을 별도로 측정했다. 모듈 로드·snapshot 결속, 첫 HTTP 호출, 그 뒤 42개 샘플을 구분하며 원 측정에서 첫 호출까지 포함했던 `warm` 요약은 후속 분리 집계로 설명한다. 이 숫자는 Node 환경의 관찰이며 provider CPU·heap peak·동시성·cold isolate·새 검색 workload의 수용이나 요금제·quota의 근거가 아니다. 같은 corpus·oracle·native decode·측정을 반복하지 않고 저장한 근거를 재사용한다.

§9의 CPU 단위 UNVERIFIED는 당시 읽기 상태로 보존한다. 이후 12/28 저녁 공식 GraphQL의 정확한 `cpuTimeP50/P99` field description을 읽어 단위가 microseconds임을 확인했고 독립 검토했다. 그 **기존** 24시간 집계의 raw380/10,333은 0.38ms/10.333ms로 환산되며 새 사용량·이번 시제품·실효 CPU 한도나 비용을 뜻하지 않는다.

준비 영문은 메타데이터상 17건이며 전체 fit은 UNKNOWN이다. 기존 네 DQB 후보의 100,648B/+648B, 새 미게시 DRB `7d1cc196…`(base `4b61713…`)의 보고값 100,043B/+43B와 DQE `d9384bbf…`(같은 base)의 100,143B/+143B는 각 입력의 별도 근거다. 초과분을 합산하거나 이 고정 DQB 코퍼스가 DRB·DQE·QAE와 17건 전부를 포함한다고 쓰지 않는다. 프로덕션 A/B 선택·서비스·유료 활성화·새 게시 승인은 만들지 않았으며, 후속 범위는 [기존 검색 일감](../../operations/issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json)과 현재 원장을 따른다. 편집부(AEDAUT)의 번역·감수·개별 게재 권한은 유지한다.

## 2026-12-29 · 정적 색인과 기존 검색 주소의 전환

DQE 전 강좌와 후속 증간을 지원하는 일반 발행에는 정적 색인을 쓴다. 기존 S의 마지막 공개본 1b3fd727(264건)을 고정했다. 이 문단이 종전 전체 전송을 가정한 A/B 후보의 비용 산정 방식에 우선한다. 기존 주소별 100,000바이트 검사와 초기 화면·달력 검사는 유지한다.

- 검색어·비기본 범위가 없는 최초 진입에서는 검색창에 초점을 주거나 검색을 조작하기 전에는 색인을 요청하지 않는다. 빈 입력에서도 검색창에 초점을 주면 카탈로그를 미리 읽으며, URL에 검색 상태가 있으면 자동 검색한다. 이는 기존 동작의 관찰 경계를 명확히 한 문구이며 초기/질의 예산이나 검사 기준을 변경하지 않는다. 공통 엔진과 카탈로그, 검색어가 걸치는 모든 단어 구간, 처음 10건의 원래 표시 자료까지 합산한다. ‘더 보기’는 다음 10건을 읽는다. 기준 카탈로그, 단어 구간, 결과 파일을 SHA-256으로 연결하고, 일치하지 않으면 결과를 섞지 않고 재시도와 새로고침을 안내한다. 파일 요청에 검색어·쿠키·리퍼러를 붙이지 않는다. 정적 파일 경로의 접근 양상으로 관심 분야를 추론할 가능성은 남는다.
- 13개 필드, 기존 개념어 확장, 날짜·범위 조건, 전 문서 통계, 동점 처리와 토큰 삽입 순서를 유지한다. 발행 때 공개 등록부로 색인을 다시 생성해 모든 바이트를 대조한다. 미사용 파일·변조·미등록 파일도 거부한다. 바뀐 카탈로그에서 제외하는 해시 경로만 교체 대상으로 인정한다.
- 발행 검사는 한국어·영어·날짜·분류·DQE를 포함한 고정 질의마다 전체 검색의 순위·점수와 실제 원자료를 대조한다. 비어 있는 캐시의 첫 결과와 다음 결과의 전송량을 각각 gzip 100,000바이트로 제한하고 첫 결과 80,000바이트부터 경고한다. 별도로 단일 조각의 상한도 검사한다. 모든 파일의 합과 검사한 요청별 합을 함께 기록한다. 이 수치는 모든 장문 질의의 상한이나 실측 속도를 뜻하지 않는다.
- 새 강의는 원래 등록 절차로 추가한다. 일반 Pages 빌드가 자동 재생성한다. 기존 엔진의 10,000건, 개별 JSON의 2MiB 한계와 카탈로그 증가를 관찰한다. 경고 구간에서는 카탈로그의 해시 목록과 문서 통계를 우선 점검한다. 검수 기준을 낮추거나 검색 대상을 축소하지 않는다.

### 12/30 · 격리 요청 수명 계량

`node scripts/search_index_request_meter.cjs INPUT.json`은 별도로 보존한 봉인 카탈로그·선택 파일과 같은 저장소의 index/runtime을 사용하는 오프라인 점검 도구다. 입력 JS는 실행하지 않으며 원본 소스는 수정하지 않는다. 정확한 source SHA에 결속한 메모리 계측 사본으로 `waiting[]`의 dispatch 뒤 길이를 관찰하고, 계측 없는 원본의 요청 순서·body bytes·반환 ID 재실행과 비교한다. fetch 동시성 최대와 대기열 최대는 다른 수치다.

요청 시작, reader가 반환한 비압축 bytes, request key별 최초/반복 EOF, stream 오류 이전 부분 bytes, 실제 signal abort와 reader cancel을 나눠 센다. EOF는 SHA·JSON 검증 또는 캐시 수락 성공이 아니다. 합성 소유 세대가 바뀐 때 이전 소유자만 쓰는 완료 bytes와 현재 소유자도 공유하는 bytes를 구분한다. 공유 bytes를 낭비로 부르거나 뒤의 캐시 재사용 이득을 부정하지 않는다. 128개 LRU를 넘긴 재조회·부분 stream 실패 후 재시도·signal abort의 작은 양성 대조군은 별도 회귀 시험에 있다.

이 도구는 실제 UI generation이나 네트워크 취소를 구현하지 않는다. 계량값은 gzip·HTTP/TLS wire·과금·속도·provider CPU가 아니며 고정10질의 예산, 전역 순위 oracle, 실제 브라우저/기기 또는 모든 경쟁 상황의 수락을 대체하지 않는다. source·카탈로그·선택 workload·준비 관찰과 계량 결과를 함께 보존하고 같은 입력의 검사를 일상 회차마다 반복하지 않는다.
