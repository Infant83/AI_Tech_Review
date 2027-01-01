# Daily Quantum Exercise · 원호 순서로 읽는 26강

이 과정은 2026년 11월 14일부터 2027년 1월 1일까지의 DQE를 날짜순으로 따른다. 원호의 조건과 해설을 읽고 손으로 계산한 뒤, 판단에 쓰이는 확률을 Classiq Qmod에서 검산한다. 원호의 발표일과 보관 파일은 유지한다. 1~23강의 강의 작성일은 12월 29일이다. 풍력 입찰 강의는 12월 28일 시범판의 식별자를 유지한 채 24강으로 배치했다.

## 독립 강의판

각 원호의 현재 렉처노트, TeX, 학생용과 해설용 Jupyter 노트북 및 Qmod는 각 원호 ID에 대응하는 개별 강의 단위로 관리한다. [독립 강의 운영과 갱신](INDEPENDENT.md)을 따르며, 아래의 합본과 이전 제작 절차는 최초 24강의 과거 판본 재현용이다. 기존 guide.py와 pages.py는 과거 dist를 다시 쓸 수 있으므로 원본 재현은 이전 커밋의 별도 작업 트리에서만 한다.

## 분야별로 읽기

독자가 내릴 결정에 따라 주 분야를 하나씩 정했다. 화학·소재 7강은 실험 후보 선정, 제조·공정 6강은 품질과 설비 판단, 금융·위험관리 3강은 투자·결제·보험, 물류·에너지·통신 9강은 자원 배정과 서비스 기준을 다룬다. 03강은 특정 산업을 전제하지 않는 공통 기초다. 기존 번호로 원호 순서를 따라갈 수도 있다.

- 04·12강의 HHL은 측정값에서 투자 비중과 선로 전력을 각각 복원하는 데 어떤 정보가 필요한지 묻는다.
- 09·18강의 MaxCut은 같은 분할 모형을 무선망과 노광 마스크에 적용할 때 달라지는 비용을 살핀다.
- 11·19·24강은 검사 오류와 계약별 금액 차이를 진폭 추정에 맞게 어떻게 표현하는지 비교한다.
- 21·25강은 두 배정이 겹칠 때 추가 비용으로 처리할지, 동시에 선택할 수 없게 할지 비교한다.
- 07·26강의 양자 커널은 분자 에너지를 예측하고 웨이퍼 재검 대상을 정하는 데 쓰인다. 숫자의 차이가 언제 현장의 선택까지 바꾸는지 비교한다.
- 07·10·22강은 제약 연구로 확장할 때 바꿔야 할 검증 조건을 묻는다. 원문은 OLED 분자와 촉매 사례다.

[분류표](../../scripts/dqe_topics.py)는 원호 ID를 키로 사용한다. 새 강의를 등록할 때 원호·강의와 대조한 응용 분야, 기법·모형, 판단할 일, 적용 범위의 한영 문장을 함께 추가한다. 기법 태그는 원문에 등장하는 방법을 가리킨다. Qmod에서 어디까지 구현했는지는 개별 강의에서 확인한다. [한영 목차](topic_index.py)는 기존 오프라인 강의 폴더를 인수로 받는다. [PDF 길잡이](field_guide.py)는 102쪽 합본과 새 출력 경로를 인수로 받아 기존 쪽수 뒤에 분야별 네 쪽을 붙인다.

## 원호 날짜순

번호 | 원호 | 강의 노트 | 모형과 코드
---|---|---|---
01 | [2026-11-14](../../archive/files/2026-11-14-daily-quantum-exercise.pdf) | [73 km로 네 주문을 모두 보낼 수 있을까?](units/2026-11-14/dist/notes.pdf) | [강의 ZIP](units/2026-11-14/dist/resources.zip)
02 | [2026-11-16](../../archive/files/2026-11-16-daily-quantum-exercise.pdf) | [촉매 B가 여섯 배 빠르다고 확신할 수 있을까?](units/2026-11-16/dist/notes.pdf) | [강의 ZIP](units/2026-11-16/dist/resources.zip)
03 | [2026-11-17](../../archive/files/2026-11-17-daily-quantum-exercise-ntca.pdf) | [같은 세제곱 상태를 얻는 데 몇 번 걸릴까?](units/2026-11-17/dist/notes.pdf) | [강의 ZIP](units/2026-11-17/dist/resources.zip)
04 | [2026-11-18](../../archive/files/2026-11-18-daily-quantum-exercise.pdf) | [측정 빈도대로 주문하면 분산은 얼마일까?](units/2026-11-18/dist/notes.pdf) | [강의 ZIP](units/2026-11-18/dist/resources.zip)
05 | [2026-11-20](../../archive/files/2026-11-20-daily-quantum-exercise.pdf) | [10초 안에 정비 일정을 찾을 확률은?](units/2026-11-20/dist/notes.pdf) | [강의 ZIP](units/2026-11-20/dist/resources.zip)
06 | [2026-11-22](../../archive/files/2026-11-22-daily-quantum-exercise.pdf) | [발전량을 10 MWh 늘리면 비용도 늘까?](units/2026-11-22/dist/notes.pdf) | [강의 ZIP](units/2026-11-22/dist/resources.zip)
07 | [2026-11-24](../../archive/files/2026-11-24-daily-quantum-exercise.pdf) | [같은 분자로 훈련했는데 왜 예측은 다를까?](units/2026-11-24/dist/notes.pdf) | [강의 ZIP](units/2026-11-24/dist/resources.zip)
08 | [2026-11-26](../../archive/files/2026-11-26-daily-quantum-exercise.pdf) | [수요의 97.5%를 채워도 납기를 놓치는 날은?](units/2026-11-26/dist/notes.pdf) | [강의 ZIP](units/2026-11-26/dist/resources.zip)
09 | [2026-11-28](../../archive/files/2026-11-28-daily-quantum-exercise.pdf) | [간섭을 한 쌍에 남기면 더 빠를까?](units/2026-11-28/dist/notes.pdf) | [강의 ZIP](units/2026-11-28/dist/resources.zip)
10 | [2026-11-30](../../archive/files/2026-11-30-daily-quantum-exercise.pdf) | [촉매 계산을 10분 안에 믿을 수 있을까?](units/2026-11-30/dist/notes.pdf) | [강의 ZIP](units/2026-11-30/dist/resources.zip)
11 | [2026-12-02](../../archive/files/2026-12-02-daily-quantum-exercise.pdf) | [검사 두 번으로 출하를 결정해도 될까?](units/2026-12-02/dist/notes.pdf) | [강의 ZIP](units/2026-12-02/dist/resources.zip)
12 | [2026-12-04](../../archive/files/2026-12-04-daily-quantum-exercise.pdf) | [같은 측정 확률이 왜 30 MW와 60 MW일까?](units/2026-12-04/dist/notes.pdf) | [강의 ZIP](units/2026-12-04/dist/resources.zip)
13 | [2026-12-06](../../archive/files/2026-12-06-daily-quantum-exercise.pdf) | [잔액 3억 원으로 16억 원을 결제할 수 있을까?](units/2026-12-06/dist/notes.pdf) | [강의 ZIP](units/2026-12-06/dist/resources.zip)
14 | [2026-12-08](../../archive/files/2026-12-08-daily-quantum-exercise.pdf) | [더 정밀하게 재면 두 구조가 모두 탈락할까?](units/2026-12-08/dist/notes.pdf) | [강의 ZIP](units/2026-12-08/dist/resources.zip)
15 | [2026-12-10](../../archive/files/2026-12-10-daily-quantum-exercise.pdf) | [감소비용이 −2만 원이면 배차비도 그만큼 줄까?](units/2026-12-10/dist/notes.pdf) | [강의 ZIP](units/2026-12-10/dist/resources.zip)
16 | [2026-12-12](../../archive/files/2026-12-12-daily-quantum-exercise.pdf) | [광자를 아끼는 간섭계가 검사도 빨리 끝낼까?](units/2026-12-12/dist/notes.pdf) | [강의 ZIP](units/2026-12-12/dist/resources.zip)
17 | [2026-12-14](../../archive/files/2026-12-14-daily-quantum-exercise.pdf) | [평균 1 V인 전극에서 두 전압은 얼마나 벌어질까?](units/2026-12-14/dist/notes.pdf) | [강의 ZIP](units/2026-12-14/dist/resources.zip)
18 | [2026-12-16](../../archive/files/2026-12-16-daily-quantum-exercise.pdf) | [두 곳을 고쳐도 마스크 수정이 더 빠를까?](units/2026-12-16/dist/notes.pdf) | [강의 ZIP](units/2026-12-16/dist/resources.zip)
19 | [2026-12-18](../../archive/files/2026-12-18-daily-quantum-exercise.pdf) | [재보험료를 더 내도 되는 손실 확률은 얼마일까?](units/2026-12-18/dist/notes.pdf) | [강의 ZIP](units/2026-12-18/dist/resources.zip)
20 | [2026-12-20](../../archive/files/2026-12-20-daily-quantum-exercise.pdf) | [먼저 받개에 닿은 여기자는 어디로 갔을까?](units/2026-12-20/dist/notes.pdf) | [강의 ZIP](units/2026-12-20/dist/resources.zip)
21 | [2026-12-22](../../archive/files/2026-12-22-daily-quantum-exercise.pdf) | [게이트를 함께 쓰는 2분에 배차가 바뀔까?](units/2026-12-22/dist/notes.pdf) | [강의 ZIP](units/2026-12-22/dist/resources.zip)
22 | [2026-12-24](../../archive/files/2026-12-24-daily-quantum-exercise.pdf) | [반응물까지 보정하면 어떤 촉매가 앞설까?](units/2026-12-24/dist/notes.pdf) | [강의 ZIP](units/2026-12-24/dist/resources.zip)
23 | [2026-12-26](../../archive/files/2026-12-26-daily-quantum-exercise.pdf) | [같은 주파수 확률인데 왜 한 펌프만 점검할까?](units/2026-12-26/dist/notes.pdf) | [강의 ZIP](units/2026-12-26/dist/resources.zip)
24 | [2026-12-28](../../archive/files/2026-12-28-daily-quantum-exercise.pdf) | [풍력 입찰을 맞히면 금액도 맞을까?](../2026-12-28_dqe-lecture-wind/dist/notes.pdf) | [강의 ZIP](../2026-12-28_dqe-lecture-wind/dist/resources.zip)
25 | [2026-12-30](../../archive/files/2026-12-30-daily-quantum-exercise.pdf) | [탑승교 한 곳의 시간표와 1초 마감](units/2026-12-30/dist/notes.pdf) | [강의 ZIP](units/2026-12-30/dist/resources.zip)
26 | [2027-01-01](../../archive/files/2027-01-01-daily-quantum-exercise.pdf) | [웨이퍼 재검, 열두 자리와 10초의 마감](units/2027-01-01/dist/notes.pdf) | [강의 ZIP](units/2027-01-01/dist/resources.zip)

## 수업 진행과 근거

25강에서는 시간표에서 얻은 충돌 쌍과 Qmod의 판정을 32개 배정에서 비교한다. [강의 제작과 근거](../2026-12-30_dqe-archive/README.md)에서 Lean·Rocq로 증명한 범위와 표본 가정을 확인할 수 있다.

각 강의에서는 원문에서 판단 하나를 골라 수치와 조건을 제시한다. 다른 입력, 표본 분할이나 제어 회전을 더한 실습은 교육용 모형이다. 1~23강은 1쪽의 문제를 먼저 풀고 2쪽의 그림과 식을 대조한다. 3쪽에서는 행마다 알려진 확률 p와 표시가 켜질 목표 확률 z를 구별한다. 4쪽에서 시작 회로와 완성 회로를 비교하고 한 가지 조건을 바꾼다. 24강에서는 같은 판단을 일곱 쪽에 걸쳐 측정 횟수와 마감 시간까지 확장한다.

실습은 계산한 조건부 확률을 Y축 회전으로 부호화한다. 회전 제어가 표현하는 계산과 고전적으로 미리 구한 입력, 실제 장치에서 추가로 검증해야 하는 부분은 강의별로 다르다. 원호의 상세 알고리즘과 문헌은 각 강의의 출처 링크에서 확인할 수 있다. 11월 17일의 세 플랫폼 예제는 [별권 원자료](../2026-11-17_dqe-ntca/artifacts/platforms)에 남아 있다.

## 제작과 검산

- `lessons/NN.json`은 강의 본문과 한영 안내다. `models/NN.py`는 표준 라이브러리로 검산할 수 있는 고전 모형이다. 항목별로 원호를 대조하고 작성자와 다른 AI 검토자가 문제와 해설의 수치, 단위, 개념과 영문 안내를 확인했다. 21강의 동점 시간 질문은 60초와 90초의 비교가 분명하도록 고쳤다.
- Python 3.12와 Classiq SDK 1.42.0에서 `python3 export_labs.py`를 실행한다. 결과는 각 강의의 lab 폴더에 생성된다. 인증, 원격 합성, 실장비 실행은 포함하지 않는다. 각 ZIP의 sdk.py는 SDK로 두 파일을 다시 생성한다. check.py는 고정된 예제의 숫자 회전각만 검사한다. model.py와 check.py는 SDK 없이 실행할 수 있다.
- ReportLab, 나눔고딕 Regular·Bold·ExtraBold, DejaVu Sans와 Mono를 준비하고 `python3 pages.py`와 `python3 guide.py`를 차례로 실행한다. 폰트 폴더는 DQE_KO_FONTS와 DQE_LATIN_FONTS로 지정할 수 있다. 첫 번째 그림은 각 모형의 원자료, 두 번째 그림은 시작 파일과 수정 파일의 기댓값 비교다. 강의 번호를 인수로 줘 개별 재생성할 수 있다. 24강은 [이전 제작 도구](../2026-12-28_dqe-lecture-wind/README.md)를 따른다.
- 배포할 PDF와 실습 파일은 전면 렌더와 압축 해제, 로컬 계산과 해시 대조 후 별도 등록한다. [검산 기록](artifacts/checks.json)과 [모델 기록](artifacts/ai-model-provenance.json)은 과학적 검토와 소프트웨어 검증의 범위를 나타낸다. 웹 공개 여부는 별도 배포 검사로 판단한다.

## 대학 강의판 제작과 검수

이 판은 첫 24강에 대한 별도 강의판이다. 원호를 날짜순으로 매핑한 뒤 응용·기법·현장 판단 태그로 탐색한다. 구판 106쪽과 독립적으로 조판한다. 후속 강의를 추가할 때에는 원호와 정정 관계를 확인하고 범위와 개수, 목차와 쪽 번호, 표와 증명 사례, 검증 기록을 함께 갱신한다.

1. QARL에서 원호와 근거가 뒷받침하는 주장, 가정과 한계를 분리한다. 학습 목표에 맞게 학생이 직접 결정할 질문을 쓰고 예상 오개념과 검산 질문, 원문의 위치를 teaching.json에 남긴다. 다른 검토자는 원문부터 별도 계산한다. 질문의 분모, 부호, 단위, 동점 처리, 확률 0, 반올림 시점과 해설 선노출을 살핀다.
2. 매 개정 시 PyPI의 [공식 SDK 배포 정보](https://pypi.org/pypi/classiq/json)에서 최신 정식 비철회판과 Python 호환성을 확인한다. 실제 새 환경에 설치하고 Classiq의 상태 준비, 제어문과 모델 내보내기 문서에 비춰 코드를 다시 점검한다. 사용한 버전을 university/requirements.txt에 고정한다. 과거 판본의 기록은 보존한다.
3. [형식 검증 안내](formal/README.md)에 따라 명제를 점검하고 Lean과 Rocq를 각각 실행한다. 합격한 새 기록을 기존 기록과 대조하고 새 판의 formal/review.json에 반영한다. 양쪽의 거짓 대조 거부, 공리, 증명한 범위와 입력 해시를 확인한다. 지수함수 반올림과 물리·산업 모형의 타당성은 별도 근거가 필요하다.
4. 대학 강의용 TeX에서는 문제, 근거, 도식의 축과 단위, 검산, 응용의 한계가 이어져야 한다. XeLaTeX 두 번 실행 후 전 쪽을 렌더한다. PDF의 차례·책갈피·글꼴·링크·개인정보·첨부·자동 실행 및 원호 파일을 확인한다. 교재와 각 노트북에서 행의 순서, 회전각과 해석이 일치하는지 검토한다.
5. 노트북은 새 커널에서 실행한다. 학생용에서는 최초 실행, 오답과 정답 입력 후 재실행을 확인한다. 해설용에서는 도메인 식과 행별 기여분을 검산한다. Qmod의 주소와 회전, 도표, 실제 단위로 돌아오는 환산식까지 대조한다. 수정한 항목의 검사를 다시 수행한다. 검수 파일은 공개 폴더 밖에 둔다.
6. 조립 후 압축파일의 CRC, 해시, 설치와 실행, 한영 목차와 모바일, 미리보기와 내려받기를 점검한다. 공개 후보는 별도로 게시 절차에 따라 검증한다. 원호, 이전 판본과 새 강의판의 공개 여부를 구분한다.

### 재현 명령

이 폴더에서 새 출력 폴더 OUT과 비공개 검수 폴더 QA를 절대경로로 지정한다. REVIEWED는 원호마다 issue와 issue_sha256을 담은 기존 검수 목록 JSON이다. PDF_SHA는 렌더와 검수를 끝낸 PDF의 SHA-256이다. Python 3.12 가상환경을 활성화하고 python3와 Jupyter의 python3 커널이 같은 환경인지 확인한다. 조판 도구와 증명기는 별도 설치한다.

```sh
python3 -m pip install -r university/requirements.txt
SDK=$(python3 -c 'from importlib.metadata import version; print(version("classiq"))')
python3 faculty_tex/generate.py --out "$OUT/tex"
mkdir -p "$QA/tex"
(cd "$OUT/tex" && xelatex -output-directory="$QA/tex" -no-shell-escape -halt-on-error main.tex && xelatex -output-directory="$QA/tex" -no-shell-escape -halt-on-error main.tex)
cp "$QA/tex/main.pdf" "$OUT/tex/main.pdf"
python3 faculty_notebooks.py "$OUT/notebooks" --sdk-version "$SDK"
python3 run_notebooks.py "$OUT/notebooks" --proof "$QA/executed" --version "$SDK"
python3 -B -m unittest discover -s ../../tests -p 'test_dqe_university.py'
python3 university_edition.py "$OUT" --evidence "$QA/executed" --reviewed "$REVIEWED" --tex-sha256 "$PDF_SHA"
```

TeX 보조 파일과 로그는 검수 폴더에 보관한다. 강의판에는 원고와 검수한 PDF를 담는다. 모든 검사가 끝나기 전에는 이전 배포 파일을 덮어쓰지 않는다. 설치와 수업 진행은 [학생 안내](university/README.md)를 따른다.
