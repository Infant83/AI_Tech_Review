"""ATRL's lower-band QWZ mesh experiment. Run python qwz.py > reproduced.csv."""

import csv
import sys

import numpy as np


def plaquettes(m, n, shift):
    """Return signed cell fluxes, minimum sampled gap and smallest link modulus."""
    if m in (-2, 0, 2):
        raise ValueError("The two bands touch at this mass.")
    k = 2 * np.pi * ((np.arange(n) + shift) / n)
    x, y = np.meshgrid(k, k, indexing="ij")
    z = m + np.cos(x) + np.cos(y)
    b = np.sin(x) - 1j * np.sin(y)
    h = np.stack([z, b, b.conj(), -z], axis=-1).reshape(n, n, 2, 2)
    energy = np.sqrt(z**2 + abs(b)**2)

    # The lower-band projector P = (I - H/|d|)/2 needs no eigenvector phases.
    p = (np.eye(2) - h / energy[..., None, None]) / 2
    px, py = (np.roll(p, -1, axis=i) for i in (0, 1))
    pxy = np.roll(px, -1, axis=1)
    link_sq = min(np.trace(p @ q, axis1=-2, axis2=-1).real.min() for q in (px, py))
    if not np.isfinite(link_sq) or link_sq <= 1e-12:
        raise ValueError("Ill-conditioned overlap. Change the grid.")

    # tr(P0 P1 P2 P3) is the cyclic product of overlaps. A = i<u|du>.
    loop = np.trace(p @ px @ pxy @ py, axis1=-2, axis2=-1)
    flux = -np.angle(loop)
    if np.pi - abs(flux).max() < 1e-10:
        raise ValueError("Ambiguous phase at the branch cut. Change the grid.")
    return flux, 2 * energy.min(), np.sqrt(link_sq)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["series", "m", "N", "shift", "chern", "sampled_gap_eV",
                     "min_link", "max_abs_flux_rad", "branch_margin_rad",
                     "wrap_cell_flux_rad"])
    cases = [("control", m, 16, 0.0) for m in (-1.0, 1.0, 2.5)]
    cases += [("offset", -1.95, n, s) for n in (8, 12, 16, 32, 64) for s in (0.0, 0.5)]
    for series, m, n, s in cases:
        flux, gap, link = plaquettes(m, n, s)
        chern = flux.sum() / (2 * np.pi)
        peak = abs(flux).max()
        writer.writerow([series, m, n, s, chern, gap, link, peak, np.pi - peak,
                         flux[-1, -1]])


if __name__ == "__main__":
    main()
