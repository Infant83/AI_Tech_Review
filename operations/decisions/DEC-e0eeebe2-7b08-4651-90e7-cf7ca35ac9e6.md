# 운영 기록의 목표 판본 조회 · 두 원판본의 한정 연결

- 주관: 운영팀(ADOPT), 보안파트 프로시커·독립 기술 검증.
- 연결: [기록 계층화 일감](../issues/OPS-81053e89-75a3-43f0-9ef3-fb365f7a3478.json) · [기존 v1 조회/복원 계약](../history/README.md) · [이번 실행](../runs/20261208T092822Z-d1538143-5de7-45e1-a80f-9403f8f9265a.md).
- 범위: 별도 읽기 전용 v2 API와 완료 분기 하나의 실제 이관. 전체 이력의 자동 병합·기존 raw-object 호환·실제 RAM/토큰 절감은 완료 조건이 아니다.

## 기존 조회를 유지하는 이유

기존 `operations_history.py`는 CI와 FCC에서 같은 허용 Pointer를 각각 한 번 옮긴 범위다. `reconstruct`는 하나의 source A와 고정 B를 요구하고 복원 시 v1 `history_refs`를 제거한다. 뒤의 A2에는 첫 이관의 참조가 이미 있으므로, 그 코드를 일반 다중 이관으로 확대하면 A2에 있어야 할 참조까지 지워진다.

기존 v1 파일·FORMAT/SCOPE·명령/API·두 archive bytes/SHA·a822/efc snapshot은 바꾸지 않는다. 새 코드는 [operations_history_v2.py](../../scripts/operations_history_v2.py), 검사는 [test_operations_history_v2.py](../../tests/test_operations_history_v2.py)로 분리한다. 새 FORMAT은 `atrl-operations-history-v2`, SCOPE는 `operations_history_target_lookup_v2`다.

## 이번 두 판본과 첫 추가 분기

| 구분 | 고정 근거 |
| --- | --- |
| A1/H1/B1 | FCC v76, source `e389d19cb7cca58f9d3f2d73ee9672bfd01af3b8` / 기존 v1 archive / snapshot `efc404b3640b1f96fd587303756a4a0bdc0faeba` |
| A2 | main `4902149573706eceb5f06233b1b0b1c4f69c5ef0`의 FCC v80. 원 raw SHA `aa5035e298e868ebd32be896fe6ea7db74323e2d282d71f01a6ef4302427bb7e` |
| H2 | [FCC v80의 새 한정 archive](../history/2026-12/OPS-fcc466c7-bb55-499e-80a9-7dacf9417131-v80-v2.json), Pointer `/verification/evening_20261207` |
| B2/C2 | B2는 이관만 반영한 고정 판본, C2는 B2의 Git/raw/typed seal과 이후 현재 관찰을 연결한 판본. 실제 해시는 이번 실행에서 확정한다. |

선택한 분기는 완료된 운영 이관·역변환 근거이며 compact JSON811B다. 현재 체크포인트·권한·열린 실패·과학/편집 내용을 옮기지 않는다. 원 값의 `source_pointer`, `archive_reference`, `archive_SHA`는 **과거 payload**이며 새 제어 Pointer가 아니다. 내부의 상대 링크/참조 문자열을 다시 해석하거나 바꾸지 않는다. 크기와 한정된 직접 참조 검색만으로 삭제 가능성이나 외부 소비자 부재를 증명하지 않는다.

## 정확한 목표의 의미

`lookup_at(issue_path, pointer, target_revision, *, root)`와 `reconstruct_at(issue_path, target_revision, *, root)`는 선언된 원 source A의 전체40hex Git commit을 요구한다. 약칭·브랜치·tag·자동 최신 선택·다른 판본의 값 병합은 없다.

| 목표/Pointer | 기대 결과 |
| --- | --- |
| A1 / 기존 legacy Pointer | 당시 값과 A1 출처 |
| A1 / 새 evening Pointer | `pointer_missing` |
| A2 / 새 evening Pointer | 당시 값과 A2 출처 |
| A2 / 이미 옮겨진 legacy Pointer | `pointer_missing`; A1에서 채우지 않는다. |

목표의 다른 필드도 현재 C2에서 가져오지 않고 선택한 원 A에서 읽는다. A2의 v1 `history_refs`와 더 오래된 Pointer의 부재는 그 판본의 일부다. 결과를 원래 issue·판본·Pointer 문맥으로 읽으며 새 현재 값이나 새 승인으로 승격하지 않는다.

`lookup_at`은 선택한 H/A와 제어 참조를 검증하고 해당 값을 반환한다. B2를 읽거나 전체 역변환을 자동 실행하지 않으며, transition 검증 완료로 표시하지 않는다. A2 조회/복원은 관련 없는 H1/A1을 읽지 않는다. A1 선택 시에만 v1 seal과 원 source를 검증한다. 기존 현재 값 `lookup`은 여전히 과거 Git/archive 없이 동작한다.

## 새 제어와 순환 없는 봉인

현재 JSON에는 `history_refs_v2` 한 항목만 허용한다. 필드는 `scope`, `source_revision`(A2), `legacy_source_revision`(A1), `archive_path`, `archive_sha256`, `source_pointer`, `destination_pointer`와 C2의 `snapshot_revision`, `snapshot_raw_sha256`, `snapshot_typed_sha256`다. 기존 v1 `history_refs`에는 넣지 않는다.

A1/A2는 달라야 한다. `legacy_source_revision`은 선택을 위한 routing 값이며 독립된 권한이 아니다. A2 경로에서는 선택하지 않은 A1의 객체 존재를 요구하지 않고, A1을 선택할 때 원 v1 source와 일치함을 검증한다. 알 수 없는/중복 목표나 다른 issue의 seal로 대체하면 거절한다.

H2는 정확히 `format`, `schema_version: 2`, 기존 일곱 source 필드, 한 개 `moves`, `controlBefore`를 갖는다. `controlBefore`는 `history_refs_v2`가 A2에 없었음(`present:false`)을 명시하며 실제 A2와 대조한다. source는 원 raw SHA와 타입별 전체 값 SHA를 함께 결속한다. H2에는 자기 SHA나 미래 B2 해시를 넣지 않는다.

B2에는 선택 분기 제거·v2 참조 추가·record version/갱신 시각만 반영한다. snapshot 세 필드는 모두 없고, 이 상태를 완성된 조회 seal로 사용하지 않는다. 이 미봉인 참조 형태는 고정 B2 검증 내부에만 허용하며 공개 API의 현재 참조는 세 필드 전부를 요구한다. B2 커밋 뒤 C2에 세 필드를 함께 추가한다. 이후 현재 상태 변경은 C2에서 이어간다.

`reconstruct_at(A2)`는 고정 B2의 commit·raw·typed seal을 확인하고, **이번 `history_refs_v2`만** 제거한다. H2의 분기와 A2의 version/시각을 복원한 결과 전체가 A2와 타입별로 같아야 한다. v1 참조나 다른 현재 필드를 일괄 제거/덮어써 맞추지 않는다. 원 파일의 정확한 bytes 복구는 고정 A의 Git blob이며 typed 결과를 다시 쓴 bytes와 구분한다.

## 예산·거절·검증

한 호출은 v1/v2 경로 선택부터 H/A/B 읽기와 마지막 검증까지 **하나의 Reader**를 공유한다. 원 v1 공개 함수를 중첩 호출해 새 예산을 만들지 않는다. 기존2MiB/파일·완전한 응답 출력, 누적8MiB·30초, 입력 JSON별 depth64/nodes50,000과 Git 명령 한도를 유지한다. 이번은 v1 하나+v2 하나의 두 cut이며 세 번째 cut·일반 계보 순회는 후속 계약이다. 이 값은 전체 프로세스 peak RAM이나 물리 I/O의 측정이 아니다.

중복/nonfinite JSON·변조 SHA·다른 issue/원판본·부분/대체 snapshot·제어 추가/누락·모호한 target·경로 탈출·심볼릭/하드 링크·예산/마지막 기한 초과는 한정된 오류로 거절한다. 누락한 Git 객체는 자동 fetch나 현재 값으로 보충하지 않는다. 원본·Git/ref·archive·현재 issue를 쓰는 API가 아니다.

기존19검사와 두 v1 결과 불변, 위 A1/A2 조회 행렬, 각 목표의 독립 전체 typed 역변환, 이후 C의 현재 값 불개입, 관련 없는 옛 archive/객체·B2가 없는 조회, 필요한 B2가 없는 복원 거절, 위 실패/예산 경계를 검사한다. 실제 A2→B2와 C2→B2→A2의 모든 키·타입·값은 구현자 외에 대조한다. 구현·합성 시험·실제 이관·원격 CI·소스 인수는 이번 실행에서 별도로 기록한다.
