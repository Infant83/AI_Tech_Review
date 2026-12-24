# 양자 소프트웨어의 두 경쟁 경로 · 2026년 12월 25일 개정

2026년 10월 25일 발행한 글의 국문과 영문을 함께 고쳤다. 10월 25일의 근거 기준일과 26일의 퇴고·참고문헌 정비 이력은 유지했다. 12월 25일에는 원문과 소프트웨어 문서의 판본을 대조하고 해설의 근거를 보강했다. 이번 개정은 10월의 제품을 대상으로 한 글이다.

## 설명과 근거

도입의 세 비트가 결론에서 맡는 역할을 분명히 했다. 명세와 검사가 같은 오류를 공유할 수 있으므로 정답은 원래 의뢰에서 따로 구해야 한다. 처음 진폭을 단위로 두면 부호를 한 곳만 바꾼 직후 평균은 3/4이다. 평균에 대한 반사로 진폭이 각각 5/2배와 1/2배가 된다. 초판 NumPy 예제를 분리해 다시 실행해 8개 성분과 두 오라클의 저장 결과를 대조했다. 수식 6개, 표지와 도표의 원본 및 모바일 파일은 유지했다.

- Goldfriend 등 [그림 3(b,c)](https://arxiv.org/html/2412.07372v2)의 결과는 상한 45와 90에서 실제 폭 44와 47, CX 1,480과 842다. 두 덧셈기의 임시 공간 사용법을 설명했다. 3큐비트 차이는 전체 회로의 폭 차이다.
- Cruz-Benito와 Faro [표 6](https://arxiv.org/html/2605.27210v1)의 34.4%는 모델별로 350문제 전체에서 가장 좋았던 설정을 고른 뒤 특정 범주에 속한 첫 시도 160건을 채점한 수치다. 55건은 환산값이다. 에이전트에 검사 결과를 돌려주고 재시도를 시키는 비교는 제안으로 남겼다.
- [10월의 IBM 안내](https://github.com/Qiskit/documentation/blob/371faa809c44afa339ba8b98b41283de01d651b2/docs/guides/functions.mdx)와 [Code Assistant 문서](https://github.com/Qiskit/documentation/blob/371faa809c44afa339ba8b98b41283de01d651b2/docs/guides/qiskit-code-assistant.mdx)를 인용했다. [11월 변경](https://quantum.cloud.ibm.com/docs/en/guides/changelog-qiskit-functions)은 10월의 제품 판단에 소급하지 않았다. [Classiq 설명](https://docs.classiq.io/user-guide/execution/cudaq_integration)에 맞춰 변환 함수가 합성 후 프로그램을 받는다고 명시했다.
- [Skoric 등 그림 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC10624853/)을 인용해 T 게이트의 조건부 보정과 해독 지연의 관계를 보완했다. 논리 CX 차이에 따른 실제 요금 변동이나 에이전트의 재실행 절감 효과는 측정하지 않았다.

## 감수와 출력

편집부(AEDAUT)의 집필·출력 담당은 root이다. qsoft_science는 교육 계산과 합성 논문의 수치, qsoft_aps는 원제·저자·버전과 인용 근거, qsoft_prose는 한영 논지와 문체를 검토했다. 사람의 문장별 승인, 독자 실험, 양자 장치 실행, 상용 서비스 벤치마크를 새로 실시한 기록은 없다. 기존 허브 요약은 도입과 결론에 부합해 유지했다.

국문 11쪽, 영문 12쪽 전체를 렌더링했다. 각 언어에서 164개 문단·표 셀 등 텍스트 요소를 PDF와 대조하고 19개 참고문헌의 최초 인용 순서와 52개 인용 이동을 확인했다. 각 판본의 참고문헌 URL 51개 중 48개는 HTTPS 200으로 응답했다. [1], [6], [19] DOI의 자동 조회는 각각 202, HTTP 목적지 리디렉션, 503으로 중단돼 Crossref 서지와 원문을 별도 대조했다. 기존 조회 설정, 한영 상호 링크, 공개 경로와 직전 PDF 두 파일을 보존했다.


## 공개 확인

[국문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/)과 [영문 개정판](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/en/)을 커밋 `9a361f2f3abff33383721ce65172827e1380aeaf`으로 배포했다. [배포 작업](https://github.com/Infant83/AI_Tech_Review/actions/runs/51623403216)과 [검증 기록](publication-completion.json)을 대조했다. 실서비스의 판본을 확인 전후에 대조하고 공개 경로 51개에서 한영 본문, 두 PDF와 보관본, 이전 두 판본, 목록·검색·문서 정보를 확인했다. Chrome의 두 화면 너비에서 두 언어의 본문과 인용 링크를 확인했다. 독자 반응이나 메일 수신 여부는 검사하지 않았다.

운영팀(ADOPT) 참고 사항으로 배포 기록 파일을 붙이기 전 용량은 1,111,183,214바이트였다. 현행 검색 자료의 gzip 전송량은 99,993바이트다.

초기 49편 중 47편을 마쳤다. 다음 글은 「평탄한 Chern 밴드의 상관 상태: 에너지 분산에서 양자 기하까지」이다.
