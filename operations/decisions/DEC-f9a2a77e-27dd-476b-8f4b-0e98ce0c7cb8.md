# 관리 이력과 새 입력의 공동 수명 진단 경계

- 주관: 운영팀(ADOPT)·보안파트 프로시커·독립 기술 검증.
- 상태: 구현 중인 한정 후보. 구현·전용 시험·독립 검증·정확 소스 CI·main 인수는 실행 기록으로 구분한다.
- 근거: [원 전체 이력 계약](DEC-426de316-3c95-4162-b345-c267d0b8d090.md), [관리 일감](../issues/OPS-4b849a94-be8d-4cf0-a73e-d12a21104824.json), [이번 실행](../runs/20261221T092833Z-8440cb3e-2898-4860-9329-7ca12ebc07b3.md).

원 계약의 `atrl-admin-bridge-preflight-v1` 진단 프로필에서 기존 C/P·지정 원 V1의 전체 이력을 읽고, 관측한 key가 부재인 경우에만 현재 source/request/baseline의 한 메모리 후보를 같은 수명 안에서 준비한다. 실제 운영 root/namespace를 배정하거나 생성하지 않는다. 외부 요청의 경로·actor는 권한이 아니며 운영자가 지정한 명시 입력만 사용한다. 두 운영 선택값은 None으로 보존한다.

원 outer의 카운터·180초와 하위 source/Git의 더 작은 한도를 유지한다. 요청 bytes를 한 번 frozen하고 원 `_FrozenRequest`를 같은 collector에 전달한다. request 파일 재독은 같은 bytes인지 확인하고 실제 읽기에 계상한다. retained context는 같은 source `_ReadBudget` adapter와 원 source/tracker·입력 identity·consumer/code/adapter 핀·전체 원 evidence/candidate를 유지한다. 최종 검증에서 새 adapter·parse·attest나 성공 dict로 교체하지 않는다. 기존 public candidate API의 형식·상태·오류 경계와189 검증을 보존한다.

공동 소유의 순서는 기존 코드 검증 문맥, 등록 수명, 협력 gate → C → P → 원 V1이다. observer FD와 원 reader 검증 closure의 수명을 구분한다. 전체 원 raw/mode·membership·빈 directory·세대/전이·frozen/claim/receipt/base/object/ref/pending/orphan·선택 V1을 대조하고 원 tuple로 분류한다. 완료 이력·충돌·미확정 경로는 source 없이 동작하며 fresh collector를 호출하지 않는다. fresh 경로는 같은 gate를 유지한 채 source/baseline의 정확한 정규 경로와 source common의 경로·device/inode를 함께 결속한다.

출력은 최대16KiB의 고정된 작은 진단 보고서다. 상태·근거 digest와 구조 수치만 포함하고 경로·principal·요청 key/patch·원문·base64·문맥 핸들을 반환하지 않는다. 같은 수명에 보유한 전체 근거를 자르거나 작은 보고서를 쓰기 permit으로 사용하지 않는다. 출력 직렬화 뒤 읽기가 남으므로 최종 read 합계를 미리 주장하지 않는다. 필요한 중간 수치는 직렬화 시점이라고 명시한다.

직렬화 후 잠금이 살아 있을 때 원 역사·코드/gate/store·쓰기 카운터와189 source 검증을 수행한다. V1/P/C/gate의 엄격한 close/lock 해제와 등록 목록 복원 뒤에도 retained source와 원 reader/observer·새 소유자 코드를 재검증하고 마지막 outer를 확인한다. cleanup/FD close·늦은 원본/도구·문맥·예산 변화는 결과 반환을 막는다. 예외에는 고정된 이유만 노출하고 원문·비공개 경로나 내부 문맥을 전달하지 않는다. 외부 callback/permit·새 CLI/API·writer는 추가하지 않는다.

이 후보의 상태는 역사 관측 또는 fresh 준비 관측이다. accepted·saved·published, 실제 fence/연속성, 전체 저장 가능성이나 원격 복구를 뜻하지 않는다. 원8/9/10/13 지도·형식·한도·기존7837 역사 API를 유지한다. 단건4MiB frozen 저장·객체1MiB·전체64MiB/항목·72E 읽기 증폭과 실제 root/loaded-code fence/API/writer의 후속은 별도·미활성이다. 새 과금·삭제/이전·외부 발송과 편집부(AEDAUT)의 내용·일반 게재 권한을 변경하지 않는다.
