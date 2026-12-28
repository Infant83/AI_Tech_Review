# DQE 독립 강의 운영

강의 한 편은 원호 하나를 읽고 해당 산업의 판단을 연습할 수 있는 단위다. 교재·실습·원문을 한 ZIP에 담아, 다른 강의나 합본을 받지 않아도 공부할 수 있게 한다. 학습자는 압축을 풀고 start.html을 연다. 렉처노트 목록에는 강의별 PDF, 웹 안내, 실습 ZIP, 필기용 리더, 원호를 제공한다. 네 분야와 공통 기초를 유지하며 응용·기법·판단 태그를 연결한다.

## 강의의 출발점과 풀이

첫 그림에서 독자가 찾아야 할 관계부터 정한다. 실제로 결정을 내려야 하는 사람의 상황과 바뀔 수 있는 입력을 소개한다. 명확한 질문을 던진 뒤 도식, 식, 계산 순서로 같은 대상과 단위를 추적한다. 예를 들어 배차표에서 두 열을 고르면 각 주문의 방문 횟수를 셀 수 있다. 누락과 중복이 합계에서 상쇄되므로 주문별 오차부터 제곱한다. 풀이에서는 이 벌점이 실제로 어떤 배차를 걸러내는지 손으로 확인한다.

- 기법의 이름과 작동 원리, 해에 필요한 전제, 고전 계산과의 분업을 쓴다. 원호가 검토한 전체 알고리즘, 작은 Qmod 회로가 검산하는 행, 파이썬의 모의 표본, 장비 검증 범위를 구별한다. 첫 쪽에 정답을 미리 적지 않는다. 원호와 강의의 문제·풀이 시작 쪽, 학생 실습과 해설 위치를 독립적으로 대조한다.
- QARL과 paper-figures 기준을 따른다. 독자가 셀 수 있는 요소, 축과 단위, 부호, 사건과 분모, 표본·모형·예시의 차이를 표시한다. 예시를 실제 입력과 구분한다. 출처 쪽과 다시 그린 범위를 기록한다. 색 없이도 선종류, 눈금과 채움이 읽히는지 확인한다. XeLaTeX 두 번과 전면 렌더 후 한영 웹·모바일도 같은 도식과 캡션으로 읽히는지 확인한다.
- 네 분야 및 공통 기초에 배치하고, 응용·기법·의사결정 태그와 연결한다. scripts/dqe_directory.py의 TRACKS는 제약, 물성, 측정값 복원, 오차와 판단이라는 네 질문으로 강의를 다시 연결한다. 새로운 기법을 넣을 때 해당 질문을 연결한다. 호별 비교 질문이 가리키는 강의가 실제로 열리고 두 예의 차이를 짚는지 확인한다. 이전 글 없이 한 강씩 풀 수 있어야 한다.
- 최초 24강의 제작 원본은 faculty_tex/origins의 호별 JSON과 TikZ, methods.py의 기법 설명·출처, orientation.py의 연결 질문이다. independent-intro.tex에서 그림의 좌표를 남겨 intro_web.py가 같은 PDF 영역에서 웹용 그림을 만든다. 수업용 보조 링크는 원호 날짜와 구별한다. 신규 호는 아래의 개별 등록 절차를 사용한다. 고정한 24강 목록을 늘려 새 원호를 덮어쓰지 않는다.

## 매 회차

- 기존 DQE 예약에서 원호 수집과 정정 대조를 마친 다음 아래 명령으로 전체 강의를 비교한다. Gmail 장애나 새 메일이 없을 때에도 기존 강의의 남은 작업을 확인한다. 지연 실행이나 다른 예약과의 경합 시 기존 시간 정책을 따른다. 강의 문제로 일상 원호 발행과 메일 조회 기준점을 되돌리지 않는다.
- `PRIVATE`는 저장소 밖 DQE 비공개 작업 폴더의 `lecture-series/independent`다. 명령은 저장소 루트에서 실행한다. 실제 원격 main과 공개 기준, 진행 중인 후보를 먼저 대조한다. 이전 후보가 아직 통합되지 않았으면 작업 내용을 보존하고 일상 원호에 미게시 강의를 섞어 푸시하지 않는다.
- `--anchor`는 새로 접수한 호를 표시하는 보조 기준이다. 이전 날짜에 추가된 호나 개정을 제외하지 않는다. 원호의 ID 전체로 특별편을 식별한다. 같은 날짜의 DQB·DRB는 별개다.

```sh
python3 -B scripts/dqe_lecture_queue.py --published "$PRIVATE/dqe-publication.json" --json
```

| 상태 | 다음 작업 |
|---|---|
| new | 원호 PDF·해설 위치를 확인하고 원호 날짜순으로 개별 강의안을 준비한다. |
| revision | 변경된 PDF, 원호 등록정보, 강의 원고·ZIP과 해시를 살피고 영향받은 항목만 수정·재검수한다. |
| blocked | 누락·잘못된 파일·중복 등록을 해결한다. 다른 독립 호는 계속 진행한다. |
| ready | 검토 자료와 로컬 기록이 일치한다. 그대로 재사용한다. |
| unknown / stale / unpublished | 실제 배포 상태를 비교한다. 이미 게시한 경우 검증만 복원하며 미배포 항목은 해당 후보에서 이어간다. |
| verified | 현재 자료에 대응하는 공개 검증 기록이 있다. 중복으로 올리지 않는다. |

오류, 처리한 단계, 참조한 원고의 해시, 재개 위치는 비공개 작업 폴더에 임시 파일 후 원자 교체로 남긴다. 메일 정보와 사용자 경로, QA 화면은 Git과 배포물에 넣지 않는다. 사이트 게시 전 한영 강의와 원호의 개정 상태를 재확인한다.

## 새 강의나 개정 강의

1. 원호 PDF와 실제 연구 근거에서 질문을 고른다. 독자가 바꿀 조건과 비교할 기준, 원래 단위로 환산한 결정, 결론의 한계를 정한다. QARL로 독립 감수를 진행하고 논리와 수치 지적을 원문·코드·그림에 반영한 뒤 재검증한다. Lean과 Rocq는 해당 수학 명제의 입력·가정과 증명 범위를 기록한다. 기존 증명 기록을 새 호에 일괄 적용하지 않는다.
2. 원호 ID, 원호 날짜, 강의 최초 발행일, 강의 ID, 주소와 강의 번호를 따로 보존한다. 새 강의 번호는 scripts/dqe_lab_registry.json의 최댓값 다음으로 정한다. 추가 접수한 과거 문제는 날짜순 자리에 표시하고 기존 번호와 필기 연결은 유지한다. 강의 ID는 최초 발행일-dqe-원호날짜8자리[-별권명]-notes-ko 형식을 쓴다. 신규 강의는 scripts/dqe_topics.py에 원호 전체 ID로 분야와 응용·알고리즘·판단 태그, 한영 적용 범위를 추가한다. 새 강의가 이전 실습을 대체하지 않게 한다.
3. `KIT`는 해당 강의의 공개 검수본만 모은 폴더다. 강의 번호를 두 자리 이상으로 표기한 NN을 사용한다. `tex/main.tex`와 `tex/main.pdf`, 검수한 원호 `exercise.pdf`, `NN-lab.ipynb`, `NN-solution.ipynb`, 두 노트북과 이름이 같은 네이티브 Qmod 파일, `requirements.txt`, `README.md`, `index.html`(실습 미리보기), `solution.html`, `start.html`을 준비한다. 기본 검사기는 노트북에 둔다. 별도 표 검산기는 --checker rows와 model.py·check.py, 풍력 검산기는 --checker wind와 wind_reference.py를 쓴다.
4. 강의는 대학 강의용 TeX와 벡터 그림을 사용한다. 문제와 해설 시작 쪽, 명확한 학습 목표와 출처, 작성·개정일을 표시한다. 전면 렌더 및 PDF 보안·권리 검토를 마친다. [제작과 검수](README.md#대학-강의판-제작과-검수)의 SDK 최신 정식 버전 확인, 새 커널에서 두 노트북과 오답·정답 재실행, Qmod와 그림 검산을 따른다. 교육용 계산·실제 장비·산업 적용의 구분을 보존한다.
5. [자료 등록 안내](../../archive/README.md)에 따라 강의 PDF와 한영 제목·요약을 lecture-notes 시리즈에 등록한다. 개정이면 기존 ID와 PDF 이전 판본 정책을 따른다. `STAGE/dist/index.html`과 `STAGE/dist/en/index.html`은 한영 공개 안내다. 각 페이지에는 원호·다른 언어·강의 목록·notes.pdf·resources.zip 링크와 두 노트북 파일명, 기본 접힌 `<details id="answer">`를 둔다. 이전·다음 링크는 필요한 경우에만 갱신한다. 기존 강의를 변경할 경우 그 호의 검수와 변경 증거도 갱신한다.

```sh
LAB=daily_research_review/dqe-labs
python3 -B "$LAB/independent_release.py" "$STAGE" --prepare "$KIT" --issue "$ISSUE" --lecture "$LID" --sdk "$SDK"
python3 -B "$LAB/independent_release.py" "$STAGE"
```

첫 명령은 해당 호의 자료만 조립하고 두 번째 명령은 같은 검사를 다시 실행한다. 대상 파일, 압축 해제 후 실행, 참조 경로, 해시와 검수 결과를 대조한다. `REVIEWED`는 감수한 **이 판본**의 record.json SHA-256이다. 같은 작업 트리에서 여러 신규 강의를 처리할 때는 한 번에 한 강씩 등록한다.

```sh
python3 -B "$LAB/independent_release.py" "$STAGE" --install-reviewed "$REVIEWED"
python3 -B scripts/dqe_lecture_queue.py --published "$PRIVATE/dqe-publication.json" --json
python3 -B -m unittest discover -s tests -p 'test_*dqe*.py'
python3 -B "$LAB/independent_index.py" --out output/DQE-Lectures
```

검수된 등록본에만 호별 record.json이 생긴다. 원호와 강의 원본을 포함해 네 공개 파일의 해시를 확인한다. 목록은 scripts/dqe_lab_registry.json의 명시적인 등록만 사용한다. 실습 ZIP의 경로와 SHA-256을 고정하며 공개 확장자 예외를 추가하지 않는다.

## 배포 확인

[배포 안내](../../PUBLICATION_WORKFLOW.md)에 따라 실제 직전 공개 판본을 기준으로 후보를 만든다. 모바일·데스크톱·언어 전환·태그와 검색·접힌 해설·PDF와 ZIP·필기 URL·배포 예산을 확인한다. 개정 시 변경된 문서와 운영 인계를 반영한다. 한도를 넘으면 정식 기준을 유지하고 원호별 재개 위치를 보존한다. 실제 배포와 build, deploy, recovery-copy, notify-readers 결과를 확인한 뒤 다음 명령을 실행한다. 이 명령은 공개 페이지에 메시지를 보내거나 게시하지 않는다.

```sh
python3 -B scripts/verify_dqe_lectures.py --site "$CANDIDATE/site" --published "$PRIVATE/dqe-publication.json" --issue "$ISSUE"
```

실제 게시한 여러 강의를 검사할 때만 --issue를 생략한다. 정상 응답의 한영 목록과 본문, 강의 PDF 두 경로와 원호 PDF, ZIP의 확인이 끝난 호만 비공개 공개 증거에 기록한다.

## 최초 24강을 재현할 때

기존 합본은 2026년 12월 28일까지의 24강을 고정한 판본이다. 새 강의를 만들 때 기존 합본을 다시 빌드할 필요가 없다. 해당 호만 다시 조판할 때는 output/DQE-University의 검토본을 입력으로 다음 명령을 쓴다. 예시는 10강이다. PDF 해시가 바뀌면 새 판본으로 검토한다.

```sh
python3 -B "$LAB/faculty_tex/independent.py" --unit 10 --out "$OUT" --qa "$QA"
python3 -B "$LAB/independent_pilot.py" --unit 10 --book output/DQE-University --out "$OUT" --stage "$CANDIDATES" --proof "$QA/proof.json"
```

두 번째 명령은 mistune, PyMuPDF, WebP를 지원하는 Pillow가 설치된 교재 제작 환경에서 실행한다. 기존 합본과 이전 Qmod 검산 파일의 판본 기록을 보존한다. 새 웹 등록은 위 독립 강의 절차에서 호별로 수행한다.
