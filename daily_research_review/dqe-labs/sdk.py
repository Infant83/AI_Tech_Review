"""Write the two native models from model.py, or check existing exports offline."""
import sys
from math import asin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from classiq import Output, QNum, QBit, prepare_state, control, allocate, RY, qfunc, create_model, write_qmod

def build(rows, fix, starter):
    probabilities = [float(p) for label,p,z in rows]
    angles = [0.0 if starter and i == fix else float(2*asin(sqrt(z)))
              for i,(name,p,z) in enumerate(rows)]
    bits = len(rows).bit_length()-1

    @qfunc
    def main(row: Output[QNum[bits]], flag: Output[QBit]):
        prepare_state(probabilities, 0.0, row)
        allocate(flag)
        for i in range(len(angles)):
            control(row == i, lambda: RY(angles[i], flag))
    return main

def export(rows, fix, folder):
    for label in ('starter','solution'):
        model = create_model(build(rows, fix, label == 'starter'))
        write_qmod(model, label, directory=folder, decimal_precision=16)

if __name__ == '__main__':
    from model import rows, fix
    with TemporaryDirectory() as directory:
        export(rows, fix, Path(directory))
        for name in ('starter.qmod','solution.qmod'):
            if (Path(directory)/name).read_bytes() != Path(__file__).with_name(name).read_bytes():
                sys.exit(f'SDK output differs for {name}')
            print(name, 'OK')
