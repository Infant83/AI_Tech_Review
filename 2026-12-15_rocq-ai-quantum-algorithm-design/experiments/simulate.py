"""Exact rational check on a,b,c and one ancilla w. Run with Python 3."""
from fractions import Fraction

# Basis |abcw>. Factor 1/sqrt(8) is common to all amplitudes.
A, B, C, W = 8, 4, 2, 1
TARGET = 0b101

def flip(state, controls, target):
    return [state[i ^ target] if i & controls == controls else state[i]
            for i in range(16)]

def oracle(label):
    state = [Fraction(i % 2 == 0) for i in range(16)]
    if label != "wrong":
        state = flip(state, 0, B)              # X on b for a negative control
    state = flip(state, A | B, W)              # Toffoli, compute into w
    state = [-amp if i & (C | W) == (C | W) else amp
             for i, amp in enumerate(state)]    # CZ(c,w)
    if label != "dirty":
        state = flip(state, A | B, W)          # undo the Toffoli
    if label != "wrong":
        state = flip(state, 0, B)
    return state

def diffuse(state):
    # D acts on abc only. The two w branches have separate averages.
    means = [sum(state[w::2]) / 8 for w in (0, 1)]
    return [2 * means[i % 2] - amp for i, amp in enumerate(state)]

def probabilities(state):
    probs = [(state[2*x]**2 + state[2*x + 1]**2) / 8 for x in range(8)]
    assert sum(probs) == 1
    return probs

if __name__ == "__main__":
    print("case   before D   after D   P(abc=101) after D")
    for name, num in (("clean", 25), ("dirty", 13), ("wrong", 1)):
        psi = oracle(name)
        before = probabilities(psi)
        assert all(p == Fraction(1, 8) for p in before)
        after = probabilities(diffuse(psi))
        assert after[TARGET] == Fraction(num, 32)
        print(f"{name:<6} {str(before[TARGET]):<10} {str(after[TARGET]):<9} {float(after[TARGET]):.3%}")
