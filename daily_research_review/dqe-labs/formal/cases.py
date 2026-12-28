"""Independent integer encodings in original row order. Regenerate proof suffixes only on request."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
# (zero-based repaired row, weight numerators, conditional denominator, conditional numerators).
# Weight denominator = sum of the weights. Only 02 & 10 round conditional probabilities.
CASES = {
    1: (2, [1,1,1,1], 1, [1,1,1,0]),
    2: (0, [1,1], 10**15, [165298888221587,10**15]),
    3: (1, [1,4,1,0], 36, [1,16,1,0]),
    4: (1, [1,9], 3, [3,1]),
    5: (1, [9,1], 50**40, [50**40-45**40,50**40-49**40]),
    6: (2, [0,3,8,1], 7, [4,7,4,7]),
    7: (1, [1,1], 10, [1,6]),
    8: (1, [9,1], 4, [4,3]),
    9: (1, [1,1], 19, [5,6]),
    10: (1, [1,1], 10**15, [856991544191037,905674534960112]),
    11: (1, [9,1], 250, [7,25]),
    12: (1, [4,5], 10, [0,1]),
    13: (2, [1,1,1,1], 1, [1,0,1,0]),
    14: (1, [1,1,1,1], 1, [1,1,0,0]),
    15: (0, [1,1,1,1], 1, [1,0,0,0]),
    16: (3, [1,4,4,16], 2, [0,0,0,1]),
    17: (1, [175,81], 1024, [1024,781]),
    18: (2, [1,1,1,1], 1, [1,0,1,0]),
    19: (2, [35,10,4,1], 2, [0,0,1,2]),
    20: (0, [3,2,3,2], 2, [1,2,2,0]),
    21: (3, [3,1,1,1], 1, [0,0,0,1]),
    22: (1, [1,1,1,1], 24, [14,6,9,23]),
    23: (3, [0,1,1,1], 1, [0,1,0,1]),
    24: (1, [1,2,3,4], 7, [0,5,7,7]),
}

MARKERS = {'lean': '-- Instances from cases.py', 'v': '(* Instances from cases.py *)'}


def instances(ext):
    text = [MARKERS[ext]]
    sep = ',' if ext == 'lean' else ';'

    def render(rows):
        return '[' + sep.join(f'({w},{t})' for w,t in rows) + ']'

    for i, (k, weights, z, levels) in CASES.items():
        rows = list(zip(weights, levels, strict=True))
        w, t = rows[k]
        a = sum(u*v for j,(u,v) in enumerate(rows) if j != k)
        b = sum(u*v for u,v in rows)
        prop = f'verified {sum(weights)} {z} {render(rows[:k])} {w} {t} {render(rows[k+1:])} {a} {b}'
        name = f'dqe{i:02}'
        if ext == 'lean':
            text.append(f'''theorem {name} : {prop} := by
  unfold verified
  simp only [List.cons_append, List.nil_append, capped]
  decide
#print axioms {name}''')
        else:
            text.append(f'''Theorem {name} : {prop}.
Proof. unfold verified. cbn [app capped]. repeat split; discriminate. Qed.
Print Assumptions {name}.''')
    return '\n\n'.join(text) + '\n'


if __name__ == '__main__':
    for ext, marker in MARKERS.items():
        file = HERE / f'Flag.{ext}'
        prefix, found, _ = file.read_text(encoding='utf-8').partition(marker)
        if not found:
            raise ValueError(f'Missing marker {marker}')
        file.write_text(prefix + instances(ext), encoding='utf-8')
