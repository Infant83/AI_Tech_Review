# 운영 이력과 원본 찾기

[현재 일정](../SCHEDULE.md) · [월·주 요약](../summaries/README.md) · [기록 구조 일감](../issues/OPS-81053e89-75a3-43f0-9ef3-fb365f7a3478.json)

현재 문서에는 다음 행동과 미해결·권한·검증 요약을 유지한다. 지난 경과는 이 폴더의 원문과 원 실행에 연결한다. 로드맵·일정표의 첫 분리는 `development-roadmap-2026-12-05.md`와 `schedule-through-2026-12-05.md`에 있다. 아래 JSON 방식은 별도의 작은 시험 범위다.

## JSON 이력 분리의 첫 시험

CI 일감의 완료된 11/27 표지 배포 검증 한 분기를 분리했다. 다른 현재 상태·권한·미해결 실패·메일/API 확인 시각·복구·다음 행동을 유지하고, 원 Pointer와 정확한 값을 [12월 history payload](2026-12/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867-v81.json)에 보존했다. 월 폴더는 **분리 기록을 만든 월**이며 원 사건의 날짜나 실제 검증·승인 시각을 바꾸지 않는다. [실행·검증 기록](../runs/20261206T043314Z-ff1eaa80-9218-4fcb-80a6-395e3a77aeb5.md)에서 구현·실제 CI·공개 확인을 구별한다.

이력은 다음 관계로 이어진다. A와 B는 별도 복사본 파일이 아니라 같은 issue 파일의 고정 Git 판본이다.

```mermaid
flowchart LR
    C[현재 issue C] -->|snapshot revision| B[분리 직후의 고정 판본 B]
    C -->|history SHA| H[월별 history payload]
    B --> H
    H -->|원 commit·raw SHA·Pointer| A[분리 전 원본 판본 A]
```

- A는 분리 전의 커밋·파일·issue ID·record version·갱신 시각·raw SHA와 타입별 전체 값 해시로 고정한다.
- B는 선택한 과거 분기를 옮기고 history 참조·새 record version/갱신 시각을 기록한다. 그 밖의 현재 필드는 A와 같다. history는 A를 결속하고 자기 SHA나 미래 B의 커밋을 포함하지 않는다.
- 뒤의 C는 새 운영 관찰을 계속 기록한다. 과거 원본을 재조립할 때에는 C의 변경된 현재 값에 A를 덧씌우지 않고, C가 가리키는 고정 B를 먼저 읽는다. 이 참조는 B를 만든 뒤에 추가하므로 순환 해시가 생기지 않는다.

이번 A는 [9c9c53c2의 CI v81](https://github.com/Infant83/AI_Tech_Review/blob/9c9c53c2f80af237db29ec8f012f2eb26d44acfb/operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json), B는 [a822d4cf의 CI v82](https://github.com/Infant83/AI_Tech_Review/blob/a822d4cfe669ddbc346373ea0fd80428775a797a/operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json), C는 [현재 CI 일감](../issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json)이다. 선택한 원 Pointer는 `/verification/legacy_cover_deployment_20261127`이다. 실제 A/B 및 관찰을 갱신한 C/B/A의 전체 타입별 재조립 비교와 전용 19검사를 통과했다. A→B의 current JSON 1,572B 감소와 history 2,775B 추가는 저장 공간 절감이나 실제 메모리 개선 측정이 아니다.

조회는 현재 값과 보존된 과거 값을 구별하고 원래 issue·Pointer 문맥을 함께 반환한다. 과거 payload의 상대 경로와 참조 문자열을 history 폴더 기준으로 다시 해석하거나 새 경로로 기계 치환하지 않는다. 사라진 과거 객체를 raw JSON에서 직접 꺼내던 소비자는 새 명시적 조회 계약을 사용해야 한다. 이를 기존 raw-object 형태와 같은 호환성이라고 표시하지 않는다.

현재 값은 다음처럼 읽는다. 이 조회는 current JSON만 확인하며 archive나 과거 Git 판본의 검증을 수행하지 않는다.

```sh
python3 scripts/operations_history.py lookup operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json /verification/status
```

분리한 과거 값과 그 아래 값은 원 Pointer로 요청한다. 결과에는 원 issue·판본·Pointer 문맥이 포함된다.

```sh
python3 scripts/operations_history.py lookup operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json /verification/legacy_cover_deployment_20261127/actual_Python
python3 scripts/operations_history.py reconstruct operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json
```

과거 조회에는 원 A의 로컬 Git 객체가, 전체 재조립에는 참조된 고정 B도 필요하다. shallow clone 등에서 필요한 판본이 없으면 읽기 실패로 남기고 자동 fetch나 추정 복원을 하지 않는다. 재조립 결과를 보관할 때에는 보호한 별도 출력 폴더를 사용하며 현재 issue 파일 위에 바로 쓰지 않는다.

## 두 번째 일감으로의 한정 확대

12/7에는 같은 완료 Pointer를 파일·저장 관리 일감에서도 분리했다. A는 [e389의 FCC v76](https://github.com/Infant83/AI_Tech_Review/blob/e389d19cb7cca58f9d3f2d73ee9672bfd01af3b8/operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json), B는 [efc404b3의 FCC v77](https://github.com/Infant83/AI_Tech_Review/blob/efc404b3640b1f96fd587303756a4a0bdc0faeba/operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json), C는 [현재 FCC](../issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json)다. [FCC 원판본에 결속한 이력](2026-12/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131-v76.json)과 고정 B를 참조하며 기존 CI 이력·a822 snapshot 참조는 유지한다. [실행 근거](../runs/20261207T092905Z-07a858d7-2d2f-480e-8c74-ae42fccb6de9.md)에 실제 A/B/C 전체 타입별 역변환과 독립 검토를 연결했다.

두 일감의 보존 값은 같지만 원 issue·판본 문맥이 다르므로 CI 이력을 FCC 원본 대신 재사용하지 않는다. 실제로 같은 값을 가진 CI archive로 바꾼 격리 입력은 거절됐다. 현재 값 조회는 과거 파일이나 Git 객체가 없어도 현재 문맥으로 읽고, 과거를 검증한 것처럼 표시하지 않는다.

```sh
python3 scripts/operations_history.py lookup operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json /verification/legacy_cover_deployment_20261127
python3 scripts/operations_history.py reconstruct operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json
```

이번에는 기존 도구·허용 Pointer를 그대로 사용한 운영 data/docs 변경이다. 현재 파일은 A→B에서1,560B 줄었고 이력 파일2,775B가 추가됐다. 원본 보존과 현재 탐색의 분리이며 전체 저장량·RAM·모델 토큰·속도가 줄었다는 측정은 아니다. 사이트 입력/runtime·CI·공개 아티팩트를 바꾸지 않아 새 전체 빌드·배포는 수행하지 않았다. 알려진 FCC 직접 소비자는 없었으나 외부 소비자 부재까지 보증하지 않는다.

## 검증과 복구의 범위

분리 전후의 모든 원 키·타입·값을 독립 재조립해 비교한다. 누락과 null, 숫자와 불리언, 배열 순서와 Unicode를 구분한다. 원 raw SHA는 원본 Git blob을 식별하며, 타입별 동일성과 원 파일 bytes 재작성의 동일성은 별개다. 원본 bytes의 직접 복구는 고정한 A의 Git blob을 사용한다.

읽기 도구는 archive/snapshot의 제어 참조·SHA·source·Pointer와 원본을 검증하며 중복/중첩 이동·잘못된 타입·과도한 참조·외부 파일 경로·심볼릭/하드 링크·변조를 거절한다. 보존 payload 안의 원 참조 문자열은 바꾸지 않으며, 그 일반 링크 그래프나 모든 순환 관계를 감사하는 도구는 아니다. 로컬 Git 조회는 고정한 commit과 public issue 경로에 한정하고 네트워크 취득이나 원본 쓰기를 하지 않는다. 전체 재조립은 명시적으로 요청한 때만 수행하며 기본 탐색에서 과거 전체를 자동으로 펼치지 않는다.

기존 v1 지원은 **같은 허용 Pointer를 두 일감에서 각각 한 번 분리한 범위**다. v1의 재조립은 단일 source와 고정 B를 계속 요구하며 새 Pointer나 참조를 v1에 임의 추가하지 않는다. 아래 v2도 큰 세 JSON의 전체 분리, 대형 DEC의 다음 분리, 모든 외부 소비자 호환과 실제 RAM·모델 토큰·속도 개선을 완료한 것으로 확대하지 않는다. 기존 ID와 원 실행·판단·승인 범위도 유지한다.

## 두 원판본을 선택하는 읽기 전용 v2

[한정 계약](../decisions/DEC-e0eeebe2-7b08-4651-90e7-cf7ca35ac9e6.md)에 따라 FCC의 완료된 `/verification/evening_20261207` 한 분기를 [v80 v2 archive](2026-12/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131-v80-v2.json)로 옮겼다. [이번 실행](../runs/20261208T092822Z-d1538143-5de7-45e1-a80f-9403f8f9265a.md)은 구현·33검사·실제 두 source의 조회/역변환·독립 검증·원격 CI와 소스 인수를 구별한다. 기존 v1 코드·명령·archive와 efc/a822 snapshot은 그대로다.

| 선택할 원 source | 의미 |
| --- | --- |
| [A1 e389, FCC v76](https://github.com/Infant83/AI_Tech_Review/blob/e389d19cb7cca58f9d3f2d73ee9672bfd01af3b8/operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json) | 첫 legacy 분기가 있던 원본. 뒤의 evening 분기는 아직 없다. |
| [A2 4902, FCC v80](https://github.com/Infant83/AI_Tech_Review/blob/4902149573706eceb5f06233b1b0b1c4f69c5ef0/operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json) | 첫 v1 참조와 legacy 분기의 부재를 유지하며, 새 evening 분기가 있던 원본. |

새 API는 전체40hex 원 source를 명시한다. 현재 C의 값이나 다른 판본에서 값을 채워 넣지 않으며, 그 source에 없던 Pointer는 `pointer_missing`이다. `history_refs_v2`는 기존 `history_refs`와 별도이며 이번 한 항목만 지원한다. 세 번째 cut·자동 최신 선택/계보 병합은 후속이다.

```sh
python3 -B - <<'PY'
from scripts.operations_history_v2 import lookup_at
issue = "operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json"
target = "4902149573706eceb5f06233b1b0b1c4f69c5ef0"
result = lookup_at(issue, "/verification/evening_20261207/source_pointer", target)
print(result["origin"]["revision"], result["value"])
PY
```

`lookup_at`은 선택한 H/A를 검증하며 B를 읽거나 전체 역변환을 실행하지 않는다. snapshot/transition 검증 여부는 false다. 전체 역변환은 `reconstruct_at(issue, target)`을 명시한 때만 수행하며, C의 세 snapshot seal과 고정 B를 검증해 전체 typed A와 비교한다. B2는 [b825117b의 FCC v81](https://github.com/Infant83/AI_Tech_Review/blob/b825117b1fa52d587cb28a768adcf8a66beae8c9/operations/issues/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131.json)이다. A2의 기존 v1 참조를 지우거나 옛 legacy 값을 다시 채워 복원하지 않는다. 원 파일 bytes의 직접 복구는 고정 A의 Git blob을 사용한다.

현재 값은 기존 v1 `lookup`으로 계속 조회할 수 있고 과거 Git/archive가 없어도 동작한다. 새 API는 선택하지 않은 H1/A1을 A2 조회·복원에 요구하지 않으며 자동 fetch·쓰기·원본 변경이 없다. 이번 A2→B2 current JSON 감소414B와 새 H2 1,809B는 저장량·RAM·토큰·속도 절감 측정이 아니다.

## 고정 두 분기의 기간묶음 v3

12/16에는 [별도 한정 계약](../decisions/DEC-4c3f81eb-bd0d-4915-966f-196b2468e26f.md)에 따라 P1 한 일감의 완료된 두 분기를 [한 H](2026-12/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db-v37-cohort-v3.json)에 보존했다. [실행·검증](../runs/20261216T042957Z-4e34de23-0224-493c-9cfe-2bc1110af80d.md)은 구현·합성 검사·실제 이관/독립 전체 typed 비교·정확 CI·소스 인수를 구분한다. 기존 v1/v2와 FCC의 두 원판본·archive/snapshot은 그대로다.

| 고정한 근거 | 판본 |
| --- | --- |
| 원 A/P1 v37 | `5c79b49237ccac4603ddfb6642066485d3a930da`, raw99,815B/SHA37283c82…14db9 |
| 이관 B/P1 v38 | `c509988f141ff90ce15931a90475f6af15eaf186`, raw98,138B. 두 제거·미봉인 CONTROL·version/시각만 바뀐다. |
| 봉인 C/P1 v39 | `21cee1d3325c77bb025fcf34662931b707013432`, raw98,399B. B의 Git/raw/typed 세 seal을 함께 기록한다. 이후 현재 업무 값은 계속 갱신한다. |
| H | `OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db-v37-cohort-v3.json`,3,583B/SHA5f4a361d…5d1146 |

고정 Pointer는 `/verification/printer_lineage_delivery_20261205_midday`, `/verification/prepared_entry_source_budget_20261206` 두 개다. 한국시간12/5 낮~12/6 새벽의 이 두 완료 기술 검증만 선택했으며 날짜에 속한 모든 분기를 묶은 것은 아니다. 현재 P1/용량 경고·권한·다음 행동·열린 실패는 이동하지 않는다.

```sh
python3 -B - <<'PYCODE'
from scripts.operations_history_v3 import lookup_at, reconstruct_at
issue = "operations/issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json"
original = "5c79b49237ccac4603ddfb6642066485d3a930da"
result = lookup_at(issue, "/verification/prepared_entry_source_budget_20261206", original)
print(result["origin"]["revision"], result["value"])
# 전체 원판본이 필요한 경우에만 명시한다.
# restored = reconstruct_at(issue, original)
PYCODE
```

현재 값은 기존 `operations_history.lookup`으로 C만 읽는다. 옮긴 두 과거 Pointer를 자동 라우팅하거나 flat JSON과 같은 호환을 제공하지 않는다. 새 v3 `lookup_at`은 C의 봉인 문법과 H/A만 검증하고 B를 읽지 않아 snapshot/transition 검증 false다. `reconstruct_at`만 고정 B의 세 seal·한정 전이와 전체 typed A를 확인한다. A에 없던 값은 `pointer_missing`, 선언되지 않은 다른 목표는 `unknown_target`이며 C의 최신 값으로 채우지 않는다. 필요한 Git/archive 부재는 실패하며 자동 fetch하지 않는다.

기존2MiB/파일·누적8MiB·30초·64depth/50,000nodes와 출력2MiB를 한 Reader에서 유지한다. 첫56검사·독립4군과 실제 원 A의1,564노드/모든 키·타입·값을 검증했다. B/C만 반영한 현재 JSON의 감소1,677B/1,416B와 H 추가3,583B는 별개다. C+H 논리합은 원 A보다2,167B 늘었고 후속 현재 관찰도 파일을 늘릴 수 있다. 전체 저장량·RAM/토큰·속도 절감 측정은 아니다. 다른 issue/Pointer·혼합 cut·FCC 세 번째 cut·일반 계보는 이번 지원 범위가 아니다.

## DEC5e30의 완료 B1 한 구간 · 별도 원문 계약

이 계약은 기존 [DEC5e30](../decisions/DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1.md)의 완료된 B1 이력 한 구간만 다룬다. 기존 JSON v1/v2/v3의 API·형식·기본 조회·원 typed 값과 이력·seal을 바꾸거나 일반 Markdown/계보 도구로 확대하지 않는다. 실제 cut·검증·소스 인수 여부는 [기록 구조 일감](../issues/OPS-81053e89-75a3-43f0-9ef3-fb365f7a3478.json)과 연결된 실행을 따른다.

- 원 A는 `bc91164e14ccdd90fc0a9f3d8d70181b7da480aa`의 같은 DEC 경로다. 전체158,239B/SHA256 `80d7c1dd243cef97b3a512748ae7087e253167e1763485372c84521cfe2d18d1`, Git blob `1d5e2e2f8dff6408f38d16ef1b7310aa427d2d93`를 고정했다.
- 선택 구간은 UTF8 bytes `[17403,33079)`·15,676B/SHA256 `1fb2cc641b509276ded181b8ec06bd1c3848f160cf45db10a8127ed3bb507a54`다. [H 원문](DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1-B1-through-2026-11-22.md)은 이 bytes 자체이며 새 머리말·공백/개행 정규화·본문 요약이 없다. 두 `../runs/` 링크도 그대로다. 이력과 결정 파일은 같은 깊이에 있어 원 링크의 상대 의미가 유지된다.
- B는 이 구간만 여덟 원 제목/앵커·순서를 유지한 원문 링크 stub으로 바꾼다. 원문 앞17,403B와 뒤125,160B·현재 계약/권한은 실제 cut 시 원 A와 정확히 같아야 한다. [별도 명세](DEC-5e30f3a0-1003-4432-bda1-688bdb73ceb1-B1-through-2026-11-22.json)는 A·범위·H·고정 B와 stub의 경로/크기/해시를 결속하며 자신의 해시나 미래 B 커밋을 담지 않는다.

`scripts/operations_markdown_history.py`는 고정 한 구간의 **순수 bytes 함수**다. `plan_cut(A_raw, source_revision)`은 B/H/명세 bytes를 만들고, `reconstruct(B_raw, H_raw, manifest_raw)`는 명시적으로 요청한 고정 B만 역변환한다. 함수는 파일·Git·링크·네트워크를 읽거나 쓰지 않고 기본 조회에서 전체 이력을 펼치지 않는다. 명세 JSON의 중복/알 수 없는 필드·잘못된 타입/범위·해시·stub 변경과 다른 source/profile을 거절한다.

순수 함수에 전달한 revision은 기록된 pin이며 Git의 해당 커밋에 실제 bytes가 속한다는 증명이 아니다. 실제 cut 전 운영자와 독립 검증자는 최신 Git A의 경로/blob/raw SHA·크기와 변경 소유·CAS를 별도로 대조한다. H의 원문 bytes·stub·구간 밖 bytes·모든 원 제목/링크와 전체 byte 역변환을 독립 비교한 뒤 한 번의 실제 splice를 적용한다. Git 원판본이 없으면 자동 fetch하거나 추정 복원하지 않는다.

이후 현재 C의 구간 밖 계약은 정상적으로 갱신할 수 있다. 저장소 검사는 H/명세·원 Git A와 계획된 고정 B의 역변환, 현재 stub 보존만 확인하며 미래 C의 모든 bytes를 B에 동결하지 않는다. 바뀐 C를 역변환에 넣으면 실패한다. 옛 A 전체가 필요한 운영자는 실제 cut 뒤 기록한 **명시적 고정 B Git 판본**의 bytes를 별도로 읽어 전달해야 하며 최신 C와 H를 섞어 옛 A인 것처럼 반환하지 않는다. 이 도구는 그 B를 자동 탐색하거나 새 계보·그래프를 만들지 않는다.

이번 분리는 원 증거 보존과 현재 탐색의 구분이다. 실제 cut과 파일 크기 변화는 실행에서 별도로 기록하며 전체 저장량·RAM·모델 토큰·속도 개선이나 운영 writer/API·발행·복구 활성화로 표현하지 않는다.
