# Daily Quantum Exercise · 원호 순서로 읽는 24강

이 과정은 2026년 11월 14일부터 12월 28일까지의 DQE를 날짜순으로 따른다. 원호의 조건과 해설을 읽고 손으로 계산한 뒤, 판단에 쓰이는 확률을 Classiq Qmod에서 검산한다. 원호의 발표일과 보관 파일은 유지한다. 1~23강의 강의 작성일은 12월 29일이다. 풍력 입찰 강의는 12월 28일 시범판의 식별자를 유지한 채 24강으로 배치했다.

## 분야별로 읽기

독자가 내릴 결정에 따라 주 분야를 하나씩 정했다. 화학·소재 7강은 실험 후보 선정, 제조·공정 5강은 품질과 설비 판단, 금융·위험관리 3강은 투자·결제·보험, 물류·에너지·통신 8강은 자원 배정과 서비스 기준을 다룬다. 03강은 특정 산업을 전제하지 않는 공통 기초다. 기존 번호로 원호 순서를 따라갈 수도 있다.

- 04·12강의 HHL은 측정값에서 투자 비중과 선로 전력을 각각 복원하는 데 어떤 정보가 필요한지 묻는다.
- 09·18강의 MaxCut은 같은 분할 모형을 무선망과 노광 마스크에 적용할 때 달라지는 비용을 살핀다.
- 11·19·24강은 검사 오류와 계약별 금액 차이를 진폭 추정에 맞게 어떻게 표현하는지 비교한다.
- 07·10·22강은 제약 연구로 확장할 때 바꿔야 할 검증 조건을 묻는다. 원문은 OLED 분자와 촉매 사례다.

[분류표](../../scripts/dqe_topics.py)는 원호 ID를 키로 사용한다. 새 강의를 등록할 때 원호·강의와 대조한 응용 분야, 기법·모형, 판단할 일, 적용 범위의 한영 문장을 함께 추가한다. 기법 태그는 원문에 등장하는 방법을 가리킨다. Qmod에서 어디까지 구현했는지는 개별 강의에서 확인한다. [한영 목차](topic_index.py)는 기존 오프라인 강의 폴더를 인수로 받는다. [PDF 길잡이](field_guide.py)는 102쪽 합본과 새 출력 경로를 인수로 받아 기존 쪽수 뒤에 분야별 네 쪽을 붙인다.

## 원호 날짜순

번호 | 원호 | 강의 노트 | 모형과 코드
---|---|---|---
01 | [2026-11-14](../../archive/files/2026-11-14-daily-quantum-exercise.pdf) | [73 km로 네 주문을 모두 보낼 수 있을까?](units/2026-11-14/dist/notes.pdf) | [실습 ZIP](units/2026-11-14/dist/resources.zip)
02 | [2026-11-16](../../archive/files/2026-11-16-daily-quantum-exercise.pdf) | [촉매 B가 여섯 배 빠르다고 확신할 수 있을까?](units/2026-11-16/dist/notes.pdf) | [실습 ZIP](units/2026-11-16/dist/resources.zip)
03 | [2026-11-17](../../archive/files/2026-11-17-daily-quantum-exercise-ntca.pdf) | [같은 세제곱 상태를 얻는 데 몇 번 걸릴까?](units/2026-11-17/dist/notes.pdf) | [실습 ZIP](units/2026-11-17/dist/resources.zip)
04 | [2026-11-18](../../archive/files/2026-11-18-daily-quantum-exercise.pdf) | [측정 빈도대로 주문하면 분산은 얼마일까?](units/2026-11-18/dist/notes.pdf) | [실습 ZIP](units/2026-11-18/dist/resources.zip)
05 | [2026-11-20](../../archive/files/2026-11-20-daily-quantum-exercise.pdf) | [10초 안에 정비 일정을 찾을 확률은?](units/2026-11-20/dist/notes.pdf) | [실습 ZIP](units/2026-11-20/dist/resources.zip)
06 | [2026-11-22](../../archive/files/2026-11-22-daily-quantum-exercise.pdf) | [발전량을 10 MWh 늘리면 비용도 늘까?](units/2026-11-22/dist/notes.pdf) | [실습 ZIP](units/2026-11-22/dist/resources.zip)
07 | [2026-11-24](../../archive/files/2026-11-24-daily-quantum-exercise.pdf) | [같은 분자로 훈련했는데 왜 예측은 다를까?](units/2026-11-24/dist/notes.pdf) | [실습 ZIP](units/2026-11-24/dist/resources.zip)
08 | [2026-11-26](../../archive/files/2026-11-26-daily-quantum-exercise.pdf) | [수요의 97.5%를 채워도 납기를 놓치는 날은?](units/2026-11-26/dist/notes.pdf) | [실습 ZIP](units/2026-11-26/dist/resources.zip)
09 | [2026-11-28](../../archive/files/2026-11-28-daily-quantum-exercise.pdf) | [간섭을 한 쌍에 남기면 더 빠를까?](units/2026-11-28/dist/notes.pdf) | [실습 ZIP](units/2026-11-28/dist/resources.zip)
10 | [2026-11-30](../../archive/files/2026-11-30-daily-quantum-exercise.pdf) | [촉매 계산을 10분 안에 믿을 수 있을까?](units/2026-11-30/dist/notes.pdf) | [실습 ZIP](units/2026-11-30/dist/resources.zip)
11 | [2026-12-02](../../archive/files/2026-12-02-daily-quantum-exercise.pdf) | [검사 두 번으로 출하를 결정해도 될까?](units/2026-12-02/dist/notes.pdf) | [실습 ZIP](units/2026-12-02/dist/resources.zip)
12 | [2026-12-04](../../archive/files/2026-12-04-daily-quantum-exercise.pdf) | [같은 측정 확률이 왜 30 MW와 60 MW일까?](units/2026-12-04/dist/notes.pdf) | [실습 ZIP](units/2026-12-04/dist/resources.zip)
13 | [2026-12-06](../../archive/files/2026-12-06-daily-quantum-exercise.pdf) | [잔액 3억 원으로 16억 원을 결제할 수 있을까?](units/2026-12-06/dist/notes.pdf) | [실습 ZIP](units/2026-12-06/dist/resources.zip)
14 | [2026-12-08](../../archive/files/2026-12-08-daily-quantum-exercise.pdf) | [더 정밀하게 재면 두 구조가 모두 탈락할까?](units/2026-12-08/dist/notes.pdf) | [실습 ZIP](units/2026-12-08/dist/resources.zip)
15 | [2026-12-10](../../archive/files/2026-12-10-daily-quantum-exercise.pdf) | [감소비용이 −2만 원이면 배차비도 그만큼 줄까?](units/2026-12-10/dist/notes.pdf) | [실습 ZIP](units/2026-12-10/dist/resources.zip)
16 | [2026-12-12](../../archive/files/2026-12-12-daily-quantum-exercise.pdf) | [광자를 아끼는 간섭계가 검사도 빨리 끝낼까?](units/2026-12-12/dist/notes.pdf) | [실습 ZIP](units/2026-12-12/dist/resources.zip)
17 | [2026-12-14](../../archive/files/2026-12-14-daily-quantum-exercise.pdf) | [평균 1 V인 전극에서 두 전압은 얼마나 벌어질까?](units/2026-12-14/dist/notes.pdf) | [실습 ZIP](units/2026-12-14/dist/resources.zip)
18 | [2026-12-16](../../archive/files/2026-12-16-daily-quantum-exercise.pdf) | [두 곳을 고쳐도 마스크 수정이 더 빠를까?](units/2026-12-16/dist/notes.pdf) | [실습 ZIP](units/2026-12-16/dist/resources.zip)
19 | [2026-12-18](../../archive/files/2026-12-18-daily-quantum-exercise.pdf) | [재보험료를 더 내도 되는 손실 확률은 얼마일까?](units/2026-12-18/dist/notes.pdf) | [실습 ZIP](units/2026-12-18/dist/resources.zip)
20 | [2026-12-20](../../archive/files/2026-12-20-daily-quantum-exercise.pdf) | [먼저 받개에 닿은 여기자는 어디로 갔을까?](units/2026-12-20/dist/notes.pdf) | [실습 ZIP](units/2026-12-20/dist/resources.zip)
21 | [2026-12-22](../../archive/files/2026-12-22-daily-quantum-exercise.pdf) | [게이트를 함께 쓰는 2분에 배차가 바뀔까?](units/2026-12-22/dist/notes.pdf) | [실습 ZIP](units/2026-12-22/dist/resources.zip)
22 | [2026-12-24](../../archive/files/2026-12-24-daily-quantum-exercise.pdf) | [반응물까지 보정하면 어떤 촉매가 앞설까?](units/2026-12-24/dist/notes.pdf) | [실습 ZIP](units/2026-12-24/dist/resources.zip)
23 | [2026-12-26](../../archive/files/2026-12-26-daily-quantum-exercise.pdf) | [같은 주파수 확률인데 왜 한 펌프만 점검할까?](units/2026-12-26/dist/notes.pdf) | [실습 ZIP](units/2026-12-26/dist/resources.zip)
24 | [2026-12-28](../../archive/files/2026-12-28-daily-quantum-exercise.pdf) | [풍력 입찰을 맞히면 금액도 맞을까?](../2026-12-28_dqe-lecture-wind/dist/notes.pdf) | [실습 ZIP](../2026-12-28_dqe-lecture-wind/dist/resources.zip)

## 수업 진행과 근거

각 강의에서는 원문에서 판단 하나를 골라 수치와 조건을 제시한다. 다른 입력, 표본 분할이나 제어 회전을 더한 실습은 교육용 모형이다. 1~23강은 1쪽의 문제를 먼저 풀고 2쪽의 그림과 식을 대조한다. 3쪽에서는 행마다 알려진 확률 p와 표시가 켜질 목표 확률 z를 구별한다. 4쪽에서 시작 회로와 완성 회로를 비교하고 한 가지 조건을 바꾼다. 24강에서는 같은 판단을 일곱 쪽에 걸쳐 측정 횟수와 마감 시간까지 확장한다.

실습은 계산한 조건부 확률을 Y축 회전으로 부호화한다. 회전 제어가 표현하는 계산과 고전적으로 미리 구한 입력, 실제 장치에서 추가로 검증해야 하는 부분은 강의별로 다르다. 원호의 상세 알고리즘과 문헌은 각 강의의 출처 링크에서 확인할 수 있다. 11월 17일의 세 플랫폼 예제는 [별권 원자료](../2026-11-17_dqe-ntca/artifacts/platforms)에 남아 있다.

## 제작과 검산

- `lessons/NN.json`은 강의 본문과 한영 안내다. `models/NN.py`는 표준 라이브러리로 검산할 수 있는 고전 모형이다. 항목별로 원호를 대조하고 작성자와 다른 AI 검토자가 문제와 해설의 수치, 단위, 개념과 영문 안내를 확인했다. 21강의 동점 시간 질문은 60초와 90초의 비교가 분명하도록 고쳤다.
- Python 3.12와 Classiq SDK 1.42.0에서 `python3 export_labs.py`를 실행한다. 결과는 각 강의의 lab 폴더에 생성된다. 인증, 원격 합성, 실장비 실행은 포함하지 않는다. 각 ZIP의 sdk.py는 SDK로 두 파일을 다시 생성한다. check.py는 고정된 예제의 숫자 회전각만 검사한다. model.py와 check.py는 SDK 없이 실행할 수 있다.
- ReportLab, 나눔고딕 Regular·Bold·ExtraBold, DejaVu Sans와 Mono를 준비하고 `python3 pages.py`와 `python3 guide.py`를 차례로 실행한다. 폰트 폴더는 DQE_KO_FONTS와 DQE_LATIN_FONTS로 지정할 수 있다. 첫 번째 그림은 각 모형의 원자료, 두 번째 그림은 시작 파일과 수정 파일의 기댓값 비교다. 강의 번호를 인수로 줘 개별 재생성할 수 있다. 24강은 [이전 제작 도구](../2026-12-28_dqe-lecture-wind/README.md)를 따른다.
- 배포할 PDF와 실습 파일은 전면 렌더와 압축 해제, 로컬 계산과 해시 대조 후 별도 등록한다. [검산 기록](artifacts/checks.json)과 [모델 기록](artifacts/ai-model-provenance.json)은 과학적 검토와 소프트웨어 검증의 범위를 나타낸다. 웹 공개 여부는 별도 배포 검사로 판단한다.
