# 양자 회로를 탐색하고 검사하는 두 예제 · Searching and checking two quantum circuits

[한국어 리뷰](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_rocq-ai-quantum-algorithm-design/) · [English review](https://infant83.io/AI_Tech_Review/reviews/2026-12-15_rocq-ai-quantum-algorithm-design/en/)

이 폴더에서 실행한다. 파이썬은 표준 라이브러리만 쓴다. 증명에는 Rocq 9.1.0과 Stdlib를 사용했다. 편집부는 WebAssembly 환경의 coq-lsp 0.2.4로 두 파일을 끝까지 검사했다. 로컬에 Rocq를 설치했다면 아래 명령으로 각각 컴파일할 수 있다.

Run these commands from this directory. The Python scripts use only the standard library. We checked the files through the end with Rocq 9.1.0 and Stdlib via coq-lsp 0.2.4 in WebAssembly. With a local Rocq installation, the two files can be compiled separately.

```sh
rocq compile Oracle101.v
rocq compile BellEnergy.v
python3 simulate.py
python3 search.py
python3 -B draw.py . --out regenerated
python3 shots.py --out regenerated
```

### 그림 1 · Figure 1

- `Oracle101.v`의 7개 정리는 보조 비트의 복구 조건과 위상 표시를 검사한다. 처음에 같은 진폭을 주고 데이터에만 확산을 한 번 적용한다. 확률에 128을 곱한 정수는 100, 52, 4다. `simulate.py`로 진폭을 별도로 계산하면 101이 나올 확률은 복구했을 때 25/32, 복구를 생략했을 때 13/32, 잘못된 표적 111을 표시했을 때 1/32다.
- These seven statements check the basis action of the oracle and exact integer identities. The model starts with equal amplitudes and applies diffusion once to the data. The integers 100, 52 and 4 have denominator 128. The independent amplitude calculation gives 25/32, 13/32 and 1/32 for the target 101 with the work bit restored, left uncleared, or with 111 marked instead. Input 100 distinguishes the first two oracles even though both pass the test of the sign alone.

### 그림 2 · Figure 2

- `search.py`는 여섯 게이트에서 길이 0, 1, 2인 연산열 43개를 만든다. XX, YY, ZZ를 동시에 대각화하는 두 후보 중 첫 회로를 `BellEnergy.v`의 6개 정리로 검사했다. 기저 순서는 00, 01, 10, 11이다. 정규화 인자를 없애려고 기저 변환 행렬에 √2를 곱했으므로 양쪽에 그 행렬이 들어간 등식에는 2가 붙는다.
- Two of 43 sequences simultaneously diagonalize XX, YY and ZZ. Six statements check the first circuit, including a counterexample to a sign error. The basis order is 00, 01, 10, 11. The integer matrix M is √2 times the change of basis U, so the identity tested is Mᵀ diag(1, 1, 1, −3) M = 2 (XX + YY + ZZ). See Gokhale et al., Fig. 11, reference [16] in the review.

### 그림 3 · Figure 3

- `shots.py`는 상태 |0+⟩에서 독립적인 세 축 측정과 벨 측정의 평균제곱근오차를 비교한다. 세 축은 오류가 없고, 벨 측정에만 ‘11인가’라는 이진 기록이 독립적으로 1%씩 뒤집힌다고 가정했다. 측정한 데이터나 Rocq 정리에는 이 가정이 들어 있지 않다.
- The illustrative crossover at 14,901 preparations follows from comparing 9/N to 3.0396/N + 0.0004 in units of J². Only the Bell readout has an uncorrected 1% flip of the final binary flag. The result is specific to this model. No hardware measurements were made.

마지막 두 명령으로 그린 SVG 여섯 개는 [원본 도표](../artifacts/)와 바이트 단위로 대조할 수 있다. 각 파일의 `Print Assumptions` 결과는 13건 모두 `Closed under the global context`였다. 이 검사는 코드로 정의한 모형과 정리에 한정된다.

The last two commands regenerate all six SVGs for bytewise comparison with the [published figures](../artifacts/). All 13 assumption checks returned `Closed under the global context`. The proofs apply to the encoded models. The Python search, statistical assumptions and the mapping to a physical device require separate scrutiny.
