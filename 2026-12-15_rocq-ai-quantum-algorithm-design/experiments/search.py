"""Enumerate all 0, 1, 2 gate changes of basis over six generators.

No external packages. Hadamards omit 1/sqrt(2) until final rescaling.
All intermediate real/imaginary parts are exactly representable small
integers; no approximate comparison or eigensolver is used.
"""
from itertools import product

I = [[1, 0], [0, 1]]
X = [[0, 1], [1, 0]]
Y = [[0, -1j], [1j, 0]]
Z = [[1, 0], [0, -1]]
H = [[1, 1], [1, -1]]
S = [[1, 0], [0, 1j]]

def kron(a, b):
    return [[x*y for x in row_a for y in row_b] for row_a in a for row_b in b]

def multiply(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]

def adjoint(a):
    return [[x.conjugate() for x in col] for col in zip(*a)]

unit = kron(I, I)
obs = [kron(p, p) for p in (X, Y, Z)]
gates = {
    "H1": kron(H, I), "H2": kron(I, H),
    "S1": kron(S, I), "S2": kron(I, S),
    "CX12": [unit[i] for i in (0, 1, 3, 2)],
    "CX21": [unit[i] for i in (0, 3, 2, 1)],
}

def inspect(seq):
    u = unit
    for name in seq:
        u = multiply(gates[name], u)
    scale = 2**sum(name.startswith("H") for name in seq)
    diag = []
    for p in obs:
        m = multiply(multiply(u, p), adjoint(u))
        if any(m[i][j] != 0 for i in range(4) for j in range(4) if i != j):
            return None
        assert all(m[i][i] in (scale, -scale) for i in range(4))
        diag.append([int(m[i][i].real) // scale for i in range(4)])
    return diag

if __name__ == "__main__":
    solutions = {}
    for length in range(3):
        for seq in product(gates, repeat=length):
            diag = inspect(seq)
            if diag is not None:
                solutions[seq] = diag
    print("Simultaneously diagonalizing circuits among 43 candidates:")
    for seq, diag in solutions.items():
        print(" -> ".join(seq), "  XX, YY, ZZ:", diag, "  sum:", list(map(sum, zip(*diag))))
    assert set(solutions) == {("CX12", "H1"), ("CX21", "H2")}
    assert list(map(sum, zip(*solutions[("CX12", "H1")]))) == [1, 1, 1, -3]
