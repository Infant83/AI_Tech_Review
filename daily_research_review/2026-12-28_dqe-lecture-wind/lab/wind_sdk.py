"""두 원본 .qmod 파일을 Python Qmod로 다시 생성해 대조한다.

Classiq SDK 1.42.0에서 확인했다. 합성, 클라우드 실행, 인증을 요청하지 않는다.
"""
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from classiq import (
    Output, QBit, QNum, RY, allocate, control, create_model, prepare_state,
    qfunc, write_qmod,
)
from classiq.qmod.symbolic import asin, pi, sqrt


def wind(theta):
    @qfunc
    def main(row: Output[QNum[2]], flag: Output[QBit]):
        prepare_state([0.1, 0.2, 0.3, 0.4], 0.0, row)
        allocate(flag)
        control(row == 1, lambda: RY(theta, flag))
        control(row >= 2, lambda: RY(pi, flag))

    return main


main = wind(2 * asin(sqrt(5) / sqrt(7)))


def check_examples():
    print("Classiq SDK", version("classiq"))
    with TemporaryDirectory() as tmp:
        for name, entry in [("wind_starter", wind(0.0)), ("wind_solution", main)]:
            model = create_model(entry)
            write_qmod(model, name, directory=Path(tmp), decimal_precision=16)
            generated = (Path(tmp) / f"{name}.qmod").read_text(encoding="utf-8")
            original = Path(__file__).with_name(f"{name}.qmod")
            if generated != original.read_text(encoding="utf-8"):
                raise SystemExit(f"{original.name} 대조 실패. 원본과 SDK 버전을 확인하세요.")
            print(original.name, "· SDK가 생성한 코드와 일치")


if __name__ == "__main__":
    check_examples()
