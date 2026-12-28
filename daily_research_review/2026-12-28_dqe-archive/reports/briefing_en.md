A wind farm commits to delivering 6 MWh in one hour tomorrow. The wind drops and the farm generates only 2 MWh. It has to buy the rest. **How much would you offer today if the price of power could spike in that very hour?**

The dashed lines in [Figure 1 on page 1 of the Korean PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-28-daily-quantum-exercise.pdf#page=1) mark bids of 4 and 6 MWh. Read across each row to pair the output with the price of buying the shortfall. Compare the two bids, then try replacing all four prices with their weighted mean. Would you choose the same bid? The [worked solution begins on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-28-daily-quantum-exercise.pdf#page=2).

When a surplus and a shortfall carry different costs, those costs can determine which quantile of the wind forecast to bid.<span class="citation">[<a href="#ref-1">1</a>]</span> In this fictional contract either bid clears in full. A risk-neutral producer chooses the bid with higher expected net revenue. We ignore all other costs. Can quantum amplitude estimation (QAE) estimate the difference within 2,000 won with at least 95% probability? Bidding closes in four seconds.

<details><summary>Compare the bids and check the accuracy and timing of QAE</summary>
<h3>Where do the extra 2 MWh come from?</h3>
<p>Use thousands of won for money and thousands of won per MWh for prices. At outputs of 2 and 4 MWh, the farm must buy both extra units at price c. The change in net revenue from raising the bid from 4 to 6 MWh is d = 2(60 − c). At outputs of 6 and 8 MWh, the farm can sell those two units at the contract price of 60 instead of the surplus price of 40.</p>
<p>In row order, d takes the values −240, −40, 40 and 40. Weighting them gives D = −24 − 8 + 12 + 16 = −4. The 4 MWh bid earns an expected 292,000 won and the 6 MWh bid earns 288,000 won. Choose 4 MWh. Using the mean price of 90 in every row gives D = 0.3 × (−60) + 0.7 × 40 = 10, favoring 6 MWh.</p>
<p>Move probability u from the 2 MWh row to the 8 MWh row. The difference becomes D = −4 + 280u. The bids tie at u = 1/70, a shift of about 1.43 percentage points.</p>
<h3>Try swapping two price tags</h3>
<p>Make ten equally likely cards, one for the first row, two for the second, three for the third and four for the last. Swap the price of 180 on the 2 MWh card with the price of 80 on one 8 MWh card. The distribution of output stays the same. So does the distribution of prices. Now d is −40 on all three cards that require buying the extra power and 40 on the other seven. D rises to 16. A forecast can get both distributions right and still reverse the bid by missing when a shortfall coincides with a price spike.</p>
<h3>How can a qubit represent the difference?</h3>
<p>Return to the original four rows. Set z = (d + 240)/280 to obtain 0, 5/7, 1 and 1. Prepare two qubits with amplitude √p for each row of probability p. For each row, rotate a flag qubit initially in state 0 about the Y axis by 2 arcsin(√z). The conditional probability of measuring 1 is z.<span class="citation">[<a href="#ref-2">2</a>]</span> Across all rows, that probability is a = Σ pz = 236/280. Since D = 280a − 240, an absolute error of at most 0.0062 in a translates to at most 1,736 won.</p>
<p>In a single ideal run of 512-point QAE, the error is at most π/512 + (π/512)² &lt; 0.0062 with probability at least 8/π².<span class="citation">[<a href="#ref-3">3</a>]</span> If at least four of seven independent estimates fall in the interval, their median does too. At the lower bound of 8/π² per run, the binomial probability of four or more successes is about 97.24%, consistent with the exercise’s assumption of at least 96%.</p>
<p>Nine phase qubits resolve 512 grid points. Each run uses 1 + 2 + 4 + … + 256 = 511 controlled Grover iterations. At 1 ms per iteration, seven sequential runs plus 1.2 seconds of combined overhead including preparation and readout take 4.777 seconds. Use the exact classical sum, which takes 0.06 seconds in this exercise. For a retest at the same overhead, each iteration must take at most 2,800/3,577 ms. Using the rounded value of 0.783 ms would put the estimate just past the deadline.</p>
</details>

To test a forecast on historical bids, choose a bid using only information available before each cutoff. Settle both bids against the output and price recorded in the same hour. Compare net revenues in low-wind hours and track how often each method met the deadline.

[PDF page 5 of Classiq Lecture 32](https://infant83.io/AI_Tech_Review/archive/files/2026-12-16-classiq-qae-l032-notes-ko.pdf#page=5) shows how the circuit loads probabilities and payoffs in Eqs. (3.1) and (3.2). The [quantum algorithms review](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/) explains how the quantity you want to estimate determines which state to prepare.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1214/13-STS445">P. Pinson, Wind energy: Forecasting challenges for its operational management, Stat. Sci. <strong>28</strong>, 564 (2013).</a> <a href="https://arxiv.org/pdf/1312.6471#page=9">Sec. 3.1, Eqs. (3.3)–(3.7).</a></li>
<li id="ref-2"><a href="https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.RYGate">IBM, RYGate, IBM Quantum Documentation (accessed 28 December 2026).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1090/conm/305/05215">G. Brassard, P. Høyer, M. Mosca, and A. Tapp, Quantum amplitude amplification and estimation, in <em>Quantum Computation and Information</em>, edited by S. J. Lomonaco, Jr., and H. E. Brandt, Contemp. Math. Vol. 305 (American Mathematical Society, Providence, RI, 2002), pp. 53–74.</a> <a href="https://arxiv.org/pdf/quant-ph/0005055#page=19">Fig. 1 and Theorem 12.</a></li>
</ol>

## Authorship and verification

The exercise and this guide are dated 28 December 2026. The editorial team (AEDAUT) checked both pages and independently reproduced the calculations classically. The card swap and the median probability calculation are additions to the web guide. The contract, data and timings are hypothetical. No live market or quantum processor was used. The operations team (ADOPT) supported publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
