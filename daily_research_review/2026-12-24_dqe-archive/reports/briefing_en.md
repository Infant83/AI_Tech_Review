There is room to test just one catalyst in the reactor. A colleague suggests taking more measurements of the quantum circuit before ranking the two candidates. Which source of error would that extra time reduce?

In [Fig. 1 on page 1 of the Korean worksheet](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=1), find the ends of the bars for the reactant (R) and transition state (TS) of each catalyst. Each bar shows a correction to the electronic energy at one geometry. The team starts with density functional theory (DFT) for the full system and repeats the calculation at a higher level for a small fragment. The nuclear positions and thermal corrections stay fixed.

Assume a single rate-determining step, a common temperature and equal rate prefactors. **Can you identify the catalyst with the lower activation free energy in 120 seconds?** [The solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=2). [The supplement on page 3](https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-daily-quantum-exercise.pdf#page=3) compares the decision thresholds at different shot counts.

<details><summary>Work through the energy corrections and choose a catalyst</summary>
<h3>Compare the ends of each pair of bars</h3>
<p>The barrier is the free energy of the transition state relative to the reactant. Add δ(TS) − δ(R) to each baseline barrier. In kJ/mol, A gives 60 − 6 + 2 = 56 and B gives 62 − 11 + 3 = 54. A started lower. After correction D = barrier(A) − barrier(B) = +2, so B has the lower barrier. Stabilizing the reactant offsets part of the effect of stabilizing the transition state.</p>
<h3>Which electronic state is needed at the transition structure?</h3>
<p>The worksheet solution assumes the reaction follows a single adiabatic electronic ground state. The transition structure is a saddle point on the potential energy surface as the nuclei move.<span class="citation">[<a href="#ref-1">1</a>]</span> Fix the nuclei at each of the four geometries and find the lowest electronic energy for the specified electron count and spin projection.</p>
<p>The two α electrons can occupy four spatial orbitals in six ways. The same holds for the β electrons, giving 6 × 6 = 36 determinants. Here complete active space configuration interaction (CASCI) uses fixed orbitals and exact diagonalization in that space.<span class="citation">[<a href="#ref-2">2</a>]</span> For the variational quantum eigensolver (VQE), the Jordan–Wigner mapping records each spin orbital’s occupation on one qubit, giving eight data qubits before symmetry reduction.<span class="citation">[<a href="#ref-3">3</a>]</span> In the HeH⁺ calculation on <a href="https://infant83.io/AI_Tech_Review/archive/files/2026-12-24-classiq-qae-l040-notes-ko.pdf#page=8">page 8 of ATRL’s Classiq QAE lecture 40 (Korean)</a>, removing the electron count constraint gives a lower energy with three electrons than with the intended two.</p>
<h3>How close is the decision?</h3>
<p>Measure the four energies independently. With N shots per geometry, the standard error of D is √4 × 0.50√(4000/N). The exercise uses twice this error for its approximate 95% statistical half-width. Add the bound b on the absolute model bias in D to allow for the worst case. With N = 4,000 and b = 1.50 the interval is [−1.50, 5.50] kJ/mol.</p>
<p>Holding the estimate at 2, recommend B only if the lower endpoint L = 2 − b − 2√(4000/N) is positive. For b = 1.50, L is zero at 64,000 shots per geometry. The minimum is 64,001. Including 25 seconds of overhead, serial measurements for four geometries take 25 + 4 × 64,001 × 0.001 = 281.004 seconds.</p>
<p>The 120-second budget permits 23,750 shots per geometry. The lower endpoint is then about −0.321 kJ/mol. At the same central estimate, B would require b &lt; 2 − 8/√95 ≈ 1.1792 kJ/mol. Agreement between solvers in the same model cannot reveal effects that both omit. Track how the barrier difference changes with a larger active space, solvent and thermal corrections, then test the proposed bound against independent benchmarks.</p>
<p>Here CASCI takes eight seconds and supports testing B. The range [0.50, 3.50] reflects model bias alone. A bound of 2 or more would leave the ranking unresolved even with this solver. A real VQE decision would need a fresh estimate, a check on hardware bias and a time allowance for error mitigation.</p>
</details>

In the [November 30 catalyst exercise](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-30/en/), two pathways started from a common intermediate. Look for any energy shared by both candidates in today’s figure. That check tells you which errors to consider together.

[ATRL’s VQE review](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/en/) tracks the time spent preparing a circuit, measuring energy and adjusting circuit parameters. Peruzzo and colleagues measured the ground-state energy of HeH⁺ at different bond lengths on a photonic processor.<span class="citation">[<a href="#ref-4">4</a>]</span> For a catalyst, check the predicted ranking under matched reaction conditions by measuring the initial turnover frequency (TOF), the number of reactions per active site per second at the start.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1351/goldbook.T06471">IUPAC, Transition structure, in Compendium of Chemical Terminology, 5th ed. (IUPAC, 2025).</a></li>
<li id="ref-2"><a href="https://pyscf.org/user/mcscf.html">PySCF, Multi-configuration self-consistent field (MCSCF) (accessed 24 December 2026).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1063/1.4768229">J. T. Seeley, M. J. Richard, and P. J. Love, The Bravyi-Kitaev transformation for quantum computation of electronic structure, J. Chem. Phys. <strong>137</strong>, 224109 (2012).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1038/ncomms5213">A. Peruzzo, J. McClean, P. Shadbolt, M.-H. Yung, X.-Q. Zhou, P. J. Love, A. Aspuru-Guzik, and J. L. O’Brien, A variational eigenvalue solver on a photonic quantum processor, Nat. Commun. <strong>5</strong>, 4213 (2014).</a></li>
</ol>

## Preparation and verification

The exercise is dated December 24, 2026. That day AEDAUT compared both original pages with the public edition and independently checked the arithmetic by classical computation. Page 3 derives the bias bound needed to meet the deadline. Energies and timings are illustrative. No catalyst or quantum processor was tested for this exercise. ADOPT supported publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
