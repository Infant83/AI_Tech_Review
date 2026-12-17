Half the lithium sites in an electrode are occupied. Is every particle half full? Mix equal amounts of the host in its empty and fully lithiated forms and you get the same overall composition. Before making a separate sample, the team wants to know **whether a single phase at the midpoint is more stable than that mixture**.

Try the [15-minute problem on page 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-14-daily-quantum-exercise.pdf#page=1) of the Korean PDF. In Fig. 1, the line d = 0 represents mixtures of the two end phases. Does the middle error bar cross that line? Join the three points in order. How do the two slopes change if you move the middle point up a little? The [worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-14-daily-quantum-exercise.pdf#page=2).

<details><summary>Check phase stability, voltage errors and the computing deadline</summary>
<h3>The gap between the two voltages</h3>
<p>Only three compositions compete in this model at 0 K. Mixing equal numbers of host formula units of the two end phases gives −0.500 eV per host formula unit. The initial density functional theory (DFT) estimate puts the energy difference d between the middle phase and the mixture anywhere from −42 to +18 meV. Either could be more stable. The refined energy is −0.520 eV. Adding the model and solver error bounds gives 6 + 3 = 9 meV, so d lies between −29 and −11 meV. The middle phase is more stable throughout.</p>
<p>Add the straight line joining the endpoint energies back to d to recover the insertion energy E. One electron moves per inserted lithium, so the voltage is −ΔE/Δx in these units. The first interval gives 0.520/0.5 = 1.040 V and the second gives 0.480/0.5 = 0.960 V. Raise the midpoint energy by 9 meV and the first voltage falls by 18 mV while the second rises by 18 mV. The intervals have equal width, so the mean stays at 1.000 V even as the gap shrinks from 80 to 44 mV. Lower the energy by 9 meV instead and the gap grows to 116 mV.</p>
<p>A tolerance of 20 mV per interval allows at most 10 meV of midpoint error. Reserving 6 meV for the model leaves 4 meV for the solver. Its proposed bound of 3 meV leaves just 1 meV to spare.</p>
<h3>Can the team get a verified energy in ten hours?</h3>
<p>Quantum phase estimation (QPE) uses the relative phase produced by controlled time evolution to estimate an energy eigenvalue of the active-space Hamiltonian. Each independent attempt has a probability of 0.25 of returning a verified ground-state energy. The probability of at least one success in n attempts is 1 − 0.75ⁿ. Reaching 95% takes 11 attempts. With 2.2 hours of setup and 0.8 hours per attempt, only 9 fit into 10 hours. The chance of success is 92.49%.</p>
<p>With no cap on attempts, stopping at the first success takes 2.2 + 0.8/0.25 = 5.4 hours on average. Despite that shorter mean, the risk of missing the deadline favors classical exact diagonalization. It solves the same active-space problem in six hours. If it returns the stipulated refined energy, make the intermediate sample.</p>
<p>To meet the approval criterion in nine attempts, QPE needs a per-attempt probability of at least 1 − 0.05^(1/9). For example, 28.32% would suffice if the timing stayed the same.</p>
</details>

For a real screening project, the Materials Project Battery Explorer lets you filter by average voltage and stability of the discharged state, then inspect the materials in each voltage step.<span class="citation">[<a href="#ref-1">1</a>]</span> Shahpouri and Kalantarian related a small kink in the voltage plateau of lithium manganese oxide (LiMn₂O₄) to a feature in its electronic density of states.<span class="citation">[<a href="#ref-2">2</a>]</span> With a sample in hand, a team could measure voltage at low current and look for changes in diffraction patterns at compositions near a kink.

Repeating a calculation cannot recover the effects of orbitals left out of the model. [Section 1 of the CASH-QSE review](https://infant83.io/AI_Tech_Review/reviews/2026-09-10_cash-qse-classical-quantum-chemistry/en/#section-1) explains how an active space selects electrons and orbitals for detailed treatment. [Equation (7.3) in Classiq lecture L018](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-classiq-qae-l018-notes-ko.pdf#page=9) (in Korean) separates the initial ground-state weight from the probability of resolving the phase within the allowed window. The exercise includes verification in the success probability as well.

Aspuru-Guzik and colleagues used a classical computer to simulate a quantum algorithm for water and lithium hydride.<span class="citation">[<a href="#ref-3">3</a>]</span> The fault-tolerant quantum runtimes in this exercise are hypothetical.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://docs.materialsproject.org/apps/explorer-apps/battery-explorer/tutorial">Materials Project, Battery Explorer, Tutorial (accessed 17 December 2026).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41598-024-65230-x">E. Shahpouri and M. M. Kalantarian, Origin of electrochemical voltage range and voltage profile of insertion electrodes, Sci. Rep. <strong>14</strong>, 14311 (2024).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1126/science.1113479">A. Aspuru-Guzik, A. D. Dutoi, P. J. Love, and M. Head-Gordon, Simulated quantum computation of molecular energies, Science <strong>309</strong>, 1704 (2005).</a></li>
</ol>

## Preparation and verification

The original issue is dated 2026-12-14. The web edition and additional source checks are dated 2026-12-17. AEDAUT checked all three original pages, both figures and the bilingual guides and independently reproduced the calculations classically. The worked solution above adds the range of the voltage gap, the error budget, the mean time to success and the per-attempt probability threshold. No electrode experiment or quantum processor run took place. ADOPT supported registration and publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
