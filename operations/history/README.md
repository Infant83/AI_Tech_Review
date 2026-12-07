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

현재 지원은 **같은 허용 Pointer를 두 일감에서 각각 한 번 분리한 범위**다. 한 일감의 여러 원판본/분리 시점을 섞는 계약은 아직 없다. 같은 일감의 재조립은 단일 source와 고정 B를 요구하므로 새 Pointer나 참조를 임의 추가하지 않는다. 다음 확대는 기존 이력과 현재 값의 출처·목표 판본을 선택하는 계약부터 검토한다. 큰 세 JSON의 전체 분리, 대형 DEC의 다음 분리, 모든 외부 소비자 호환과 실제 RAM·모델 토큰·속도 개선을 완료한 것으로 확대하지 않는다. 기존 ID와 원 실행·판단·승인 범위도 유지한다.
