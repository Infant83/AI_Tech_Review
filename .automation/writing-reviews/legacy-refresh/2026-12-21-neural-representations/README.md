# 신경망을 이해한다는 것 · 2026년 12월 21일 개정

편집부(AEDAUT)는 2026년 10월 23일의 발행일과 근거 기준일을 보존했다. 이번 개정은 한영 본문과 참고문헌, 도식의 내장 글꼴, 기존 PDF와 보관본을 대상으로 한다. 표지와 도식의 과학적 내용, 원래의 독자용 소개와 주소는 유지했다.

## 무엇을 읽고 무엇을 시험했나

댈러스가 속한 주의 주도를 묻는 같은 문장으로 시작해 왜 오스틴 대신 새크라멘토가 나왔는지 추적한다. [실험](https://transformer-circuits.pub/2025/attribution-graphs/biology.html)과 [방법](https://transformer-circuits.pub/2025/attribution-graphs/methods.html)에서 문장 완성, 국소 대체모델의 보정과 고정한 값, 특징에 가한 개입을 나눠 확인했다. 결말에서는 [페르소나 벡터 연구](https://arxiv.org/abs/2507.21509v3)의 투영값과 행동 변화가 어긋나는 사례를 다시 불러온다.

- [문법 과제](https://proceedings.mlr.press/v306/arora26c.html)의 노드는 뉴런과 토큰 위치의 조합이다. 기본 모델의 네 과제와 별도 지시 조정 모델의 설명 실험을 구별했다. 공개 평가 코드와 논문의 평균 대체 기준도 대조했다.
- [Goodfire](https://already-clean.goodfire.com/)에서 활성의 방향별 설명 비율과 각 915개 예시에서의 강한 반응 비율을 구분했다. [AuditBench v4](https://arxiv.org/abs/2602.22755v4)의 성공 기준과 보조 모델이 더 수행한 작업을 두 수치 곁에 두었다.
- 학회 논문집과 기존 원고 판본을 대조하고 ADAG의 DOI를 병기했다. 12월의 서지 보완은 10월 연구 결과와 구별한다. DOI의 리디렉션이 HTTP를 거쳐 [학회 논문 페이지](https://proceedings.colm.cc/paper_files/paper/2026/hash/5a437d77270d5588a84d63a851a3fdeb-Abstract-Conference.html)에 바로 연결한다. 관련 인터뷰는 공개된 도입부와 요약만 확인했다.

과학 감수, 한영 문체 감수, 출처와 서지 확인을 각각 별도 에이전트에 맡겼다. 개정 집필과 결과 대조는 주 에이전트가 담당했다. 원 실험을 재현하거나 사람 독자 평가를 진행하지 않았다.

## 제작과 검증

- 한영 원고에서 같은 순서로 문헌 13편을 인용한다. PDF에는 각 47개 인용 링크가 있다. 이 중 5개는 작성 이력에 있다. 공개 웹에서는 공통 작성 이력으로 교체되므로 본문과 그림에 남는 42개를 원고와 대조한다.
- 표지는 PDF에 넣을 때만 원 해상도 JPEG로 압축했다. 양쪽 도식 세 개씩은 내장 글꼴 이외의 바이트가 이전 판본과 같다. 한글 글꼴 누락과 PDF 내부 목적지, 외부 HTTPS 링크, 실행 동작·첨부 여부를 검사하고 국문 12쪽, 영문 13쪽 전체를 렌더링해 검토했다. 기존 두 PDF는 각 해시로 보존한다.
- 배포용 HTML은 주제 폴더의 `artifacts/build_review.mjs --public-links`로 재생성한다. 첫 로컬 후보에서 발견한 언어 전환 주소를 바로잡았다. [기존 변경 기록](declaration-transition-review.json)은 두 HTML의 앞선 변경 내역을 보존한다.

## 공개 확인

[국문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-23_neural-representations-interpretability/)과 [영문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-23_neural-representations-interpretability/en/)을 커밋 `b00eddf9b2cb6928bba99a95b2c65f7d17137927`으로 배포했다. [배포 작업](https://github.com/Infant83/AI_Tech_Review/actions/runs/50650251600)과 [검증 기록](publication-completion.json)을 대조했다. 실서비스의 판본을 확인 전후에 대조하고 공개 경로 32개에서 한영 본문, 두 PDF와 보관본, 이전 두 판본, 목록·검색·문서 정보를 확인했다. Chrome의 두 화면 너비에서 두 언어의 본문과 인용 링크를 확인했다. 독자 반응이나 메일 수신 여부는 검사하지 않았다.

운영팀(ADOPT) 참고 사항으로 배포 기록 파일을 붙이기 전 용량은 1,066,414,816바이트였다. 검색 자료의 gzip 전송량은 v6가 99,496바이트, v5가 99,975바이트다. [기존 검색 용량 기록](../../../../operations/issues/OPS-b3d47d16-ebee-451d-a6c8-98f5f83296db.json)의 기준을 유지했다.

초기 49편 중 44편을 마쳤다. 다음 글은 「AI 시대의 보안 전환: PHP 사태에서 새 기반의 설계까지」이다.
