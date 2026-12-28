# 양자계산과 의사결정 · DQE 24강

압축을 모두 풀고 **index.html**을 열면 분야와 태그로 수업을 찾을 수 있다. **en.html**은 영문 목차다. 교재와 실습 설명은 한국어다. **tex/main.pdf**의 2쪽에서 강의를 선택한다. 각 강의의 첫 쪽에서 멈추고 먼저 풀어 보자. 해설은 다음 쪽에서 시작한다. 24강은 74쪽에서 조건을 읽고 75쪽의 손계산과 비교한다.

## JupyterLab 열기

Python 3.12를 설치한다. 압축을 푼 폴더에서 requirements.txt가 보이는 위치에 터미널을 열고 아래 명령을 한 줄씩 실행한다. 첫 설치에는 인터넷이 필요하다.

### macOS와 Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m jupyterlab
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m jupyterlab
```

두 번째부터는 마지막 줄만 실행한다. 브라우저의 파일 목록에서 **notebooks/01/01-lab.ipynb**를 열고 Python 3 커널을 고른다. 내려받은 파일의 코드를 검토한 뒤 **Run → Run All Cells**로 실행하면 새 그림도 표시된다. SDK 버전이 다르게 나오면 위 가상환경에서 JupyterLab을 시작했는지 확인한다.

## 한 강의를 공부하는 순서

1. 원호는 같은 폴더의 **exercise.pdf**다. 상황과 가정을 읽고 노트북 첫 빈칸에 예상과 이유를 적는다.
2. 학생용 **NN-lab.ipynb**에서 처음에는 `my_z = None`을 유지한다. 행 하나의 회전이 빠진 상태에서 밝은 막대와 진한 막대를 비교한다.
3. `None`을 자신이 구한 0~1 사이의 식으로 바꾼다. 중간에는 반올림하지 않는다. 해당 셀부터 마지막까지 다시 실행한다. 어떤 막대와 판정이 바뀌었는지 원래 단위로 적는다.
4. **NN-solution.ipynb**를 열어 계산, 조건을 바꾼 질문, 해설을 대조한다. 10강에서는 전체 표시 확률과 특정 계획의 선택도를 따로 읽어야 한다.
5. `.qmod` 두 파일은 실습과 해설의 저장 시점에 내보낸 소스다. 수정 후의 소스는 노트북의 `native`에 있다. 직접 고친 코드와 함께 보관하려면 새 이름으로 저장한다.

Classiq 계정과 원격 실행 없이 Python Qmod 모델 생성, 네이티브 Qmod 내보내기, 정해진 예의 진폭 계산과 모의 표본 추출을 마칠 수 있다. 컴파일된 회로의 비용과 실제 양자 장치 성능은 별도 실험이 필요하다. 정적 미리보기에서는 값을 바꿀 수 없다.

TeX 조판은 [편집 안내](tex/README.md), 감수 내역은 [검증 범위](QUALITY.md)와 [형식 검증](formal/README.md)에 정리했다.
