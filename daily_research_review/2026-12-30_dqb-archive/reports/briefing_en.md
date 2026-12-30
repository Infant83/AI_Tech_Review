Two calculations on IBM’s Pittsburgh quantum processor sought the ground-state energy of a line of 34 hydrogen atoms. The paper lists 80,000 evaluations for each. One calculation ran a single circuit 80,000 times. The other ran smaller circuits a total of **229,600 times** <span class="citation">[<a href="#ref-1">1</a>]</span>.

In our earlier look at sample-based quantum diagonalization (SQD), the quantum processor supplied candidate electron configurations. A classical computer then found the energy in the subspace built from those candidates <span class="citation">[<a href="#ref-2">2</a>]</span>. Jones and colleagues split the circuit for the entire chain into two spin sectors. To reconstruct the effect of gates that coupled the sectors, they ran each sector under several settings and combined the results with positive and negative weights. Terms can cancel, so matching the precision of the original circuit’s expectation value estimate takes more measurements <span class="citation">[<a href="#ref-1">1</a>]</span>.

For the smallest basis set, STO-3G, the team ran each of the two circuits 2,800 times in each of 41 settings. Pairing one outcome from each spin sector gives 114,800 pairs. Both sectors ran in sequence on one device. The smaller circuits can take a different amount of time per run, so the counts alone tell us little about elapsed time.

The classical solver drew 20 batches of 20,000 samples each from the recovered configurations and computed an energy for each batch. Comparing the lowest energies from the two approaches, we find that the uncut circuit closed **49.0%** of the energy gap from the Hartree–Fock approximation to the density matrix renormalization group (DMRG) reference. The split circuit closed **80.4%**.

The team ran the split circuit on August 31 and repeated the uncut calculation on November 10. The uncut circuit used 76 qubits including those needed for routing. Calibration records flagged high error rates on two links it used. The split circuit used 34 qubits at a time and avoided both links <span class="citation">[<a href="#ref-1">1</a>]</span>.

Would that advantage persist on other days? I would run the two circuits in alternation each day for several days, giving each the same amount of processor time. Which one gets closer to the reference energy?

## References

<span id="ref-1">[1]</span> G. M. Jones, A. K. Rao, J. R. Moore, S. J. Wagner, I. Shehzad, and H.-A. Jacobsen, Distributed Quantum-Centric Supercomputing for Electronic Structure, [arXiv:2612.41531v1](https://arxiv.org/abs/2612.41531v1) (2026), Eq. (8), Tables S5, S9 and S16–S18, and [distributed_LUCJ v1.0.0](https://doi.org/10.5281/zenodo.25612162).

<span id="ref-2">[2]</span> H.-J. Kim, VQE Today and Beyond: Energy Minimization, Subspace Methods, and Digital Validation, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/en/#section-9) (2026), Sec. 9.

## Authorship and verification

The issue, both commentaries and the additional evidence check are dated December 30, 2026. The editorial team (AEDAUT) checked the paper and supplement against run metadata and energy records from the public code release. A separate AI agent reviewed the sources and calculation conditions independently. We did not run the hardware experiment or conduct reader tests. The model used to produce the original issue is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/)
