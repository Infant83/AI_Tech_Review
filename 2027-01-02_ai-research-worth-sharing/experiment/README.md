# A half-step changes the answer

Move all 144 sampling points on a 12 × 12 grid by half a step in each direction.
The computed Chern number changes from +1 to 0. The Hamiltonian stays the same.
This ATRL experiment asks how much confidence an integer alone warrants.

## Reproduce the table

Run these commands in the directory containing [qwz.py](qwz.py).
Only the Python standard library and NumPy are needed.

```sh
python3 -m pip install numpy
python3 qwz.py > reproduced.csv
```

Compare the 13 rows with [qwz.csv](qwz.csv) using an absolute tolerance of
10⁻¹² per numeric field. We generated the table with Python 3.12.9 and NumPy
2.6.0 and repeated the calculation with Python 3.9.6 and NumPy 2.0.2.
The CSV retains floating-point residuals. For example, the shifted 12 × 12
calculation yields about 7 × 10⁻¹⁷.

## What changes under the shift?

We use the lower band of the square-lattice Qi–Wu–Zhang model [1] in the
convention of the VASPBERRY demonstration [2]. With Pauli matrices σ, lattice
constant 1 Å and energy scale 1 eV, the dimensionless Hamiltonian is

```text
H = d · σ
d = (sin kx, sin ky, m + cos kx + cos ky)
kx, ky = 2π(j + shift)/N,  j = 0, …, N−1 independently on each axis.
```

At m = −1.95 the bands come closest at Γ, the origin. The gap there is
2|m + 2| = 0.10 eV. The lower-band Chern number is +1 with the convention
below. One way to check the sign is to count where the unit vector d/|d|
points north. Only Γ qualifies, and the local orientation there is positive.

| N per axis | C, Γ sampled | C, shifted by ½ step | Minimum gap sampled on shifted grid (eV) |
|---:|---:|---:|---:|
| 8  | +1 | 0  | 1.102 |
| 12 | +1 | 0  | 0.733 |
| 16 | +1 | +1 | 0.552 |
| 32 | +1 | +1 | 0.289 |
| 64 | +1 | +1 | 0.168 |

The shift places Γ at the center of a cell. Its four corners all have
d_z = m + 2 cos(π/N). At N = 12 this is negative everywhere on the sampled
grid. At N = 16 the nearest four points reach positive d_z. The signed phase
of that cell moves from −2.944 to +2.974 radians, on opposite sides of the
phase wrap. Even at N = 64, where both grids give +1, the shifted grid
overestimates the minimum gap by about 68%.

## How to check the calculation

The script uses the Fukui–Hatsugai–Suzuki construction [3]. For each cell
it multiplies four lower-band projectors in counterclockwise order
(+x, +y, −x, −y) with periodic boundaries. The trace equals the cyclic
product of neighboring eigenvector overlaps. For the Berry connection
A = i⟨u|∇ₖu⟩ the flux is the **negative** principal argument of this
product. Summing all cell fluxes and dividing by 2π gives `chern`.

`min_link` is the smallest magnitude of a neighboring-state overlap.
`max_abs_flux_rad` gives the largest absolute cell flux and
`branch_margin_rad` its distance from π. `wrap_cell_flux_rad` records the
signed flux through the cell crossing both periodic boundaries. Γ is its
upper-right corner for zero shift and its center for half a step.
These phases describe whole cells.

The three `control` rows use the [released input](https://github.com/Infant83/VASPBERRY/blob/2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d/validation/models/fukui-chern/input.json).
We ran the unmodified VASPBERRY demo separately. For m = −1, +1, +2.5 it
returned +1, −1, 0 on a 16 × 16 grid containing Γ. We compared its
eigenvector implementation with the projector calculation at all 768 cell
centers. The largest absolute phase difference was below 1.6 × 10⁻¹⁵ rad.
Both implementations use the same discrete method. ATRL added the ten
`offset` rows to test its sensitivity to sampling.

To repeat the optional demo, run the following from the root of the exact
source revision [2] in a fresh Python environment. Choose a new output
directory for each run.

```sh
python3 -m pip install -r requirements-transport.txt
python3 validation/models/fukui-chern/run.py --output-dir ../qwz-control
```

The demo writes `summary.csv` and `plaquettes.csv`. At fractional cell
center ((i + ½)/16, (j + ½)/16), compare `flux_rad` with
`qwz.plaquettes(m, 16, 0)[0][i, j]`. Both calculations use analytic model
states. Testing material wavefunctions or VASP file handling would require
separate inputs. The software project's recommended research papers [4,5]
provide context for its applications.

## References

[1] X.-L. Qi, Y.-S. Wu, and S.-C. Zhang, Topological quantization of the spin Hall effect in two-dimensional paramagnetic semiconductors, [Phys. Rev. B **74**, 085308 (2006)](https://doi.org/10.1103/PhysRevB.74.085308).

[2] Hyun-Jung Kim, [VASPBERRY, version 1.6.6, commit 2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d (2026)](https://github.com/Infant83/VASPBERRY/tree/2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d).

[3] T. Fukui, Y. Hatsugai, and H. Suzuki, Chern numbers in discretized Brillouin zone: Efficient method of computing (spin) Hall conductances, [J. Phys. Soc. Jpn. **74**, 1674 (2005)](https://doi.org/10.1143/JPSJ.74.1674).

[4] H.-J. Kim, C. Li, J. Feng, J.-H. Cho, and Z. Zhang, Competing magnetic orderings and tunable topological states in two-dimensional hexagonal organometallic lattices, [Phys. Rev. B **93**, 041404(R) (2016)](https://doi.org/10.1103/PhysRevB.93.041404).

[5] S.-W. Kim, H.-J. Kim, S. Cheon, and T.-H. Kim, Circular dichroism of emergent chiral stacking orders in quasi-one-dimensional charge density waves, [Phys. Rev. Lett. **128**, 046401 (2022)](https://doi.org/10.1103/PhysRevLett.128.046401).
