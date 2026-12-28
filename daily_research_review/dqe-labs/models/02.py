"""Compare two barriers. All input energies are in eV."""
from math import asin, exp, isclose, sqrt

dft = (0.70, 0.76)
corrections = [(-0.12, -0.06), (-0.05, -0.14)]  # reactant, transition state
barriers = [energy + ts - reactant
            for energy, (reactant, ts) in zip(dft, corrections)]
thermal = 0.050
gap = barriers[0] - barriers[1]
ratio = exp(gap / thermal)
assert all(isclose(x, y) for x, y in zip(barriers, (0.76, 0.67)))
assert isclose(ratio, exp(1.8))

# The uncertainty inputs already refer to each barrier, not each geometry.
model_error, solver_error = 0.040, 0.020
radius = 2 * (model_error + solver_error)
gap_range = gap - radius, gap + radius
cutoff = gap / 2 - solver_error
assert isclose(gap_range[0], -0.030) and isclose(gap_range[1], 0.210)
assert isclose(cutoff, 0.025)
assert isclose(barriers[0] - (cutoff + solver_error), 0.715)
assert isclose(barriers[1] + (cutoff + solver_error), 0.715)

bars = [(name + stage, value) for name, raw, corrected in zip("AB", dft, barriers)
        for stage, value in [(" DFT", raw), (" 보정", corrected)]]
rates = [exp(-energy / thermal) for energy in barriers]  # common prefactor set to one
rows = [(name, 0.5, rate / max(rates)) for name, rate in zip("AB", rates)]
fix = 0
angle = 2 * asin(sqrt(rows[fix][2]))
target = sum(p * z for _, p, z in rows)
assert isclose(angle, 0.8373924837962128)
assert isclose(target, (1 + 1 / ratio) / 2)

if __name__ == "__main__":
    print(bars, f"k(B)/k(A) = {ratio:.5f}, model cutoff = {cutoff:.3f} eV")
    print(rows, f"P(flag=1) = {target:.9f}, angle = {angle:.9f} rad")
