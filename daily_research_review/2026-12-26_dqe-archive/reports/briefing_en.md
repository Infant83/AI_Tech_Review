Cover the vertical scale in [Figure 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=1). If you resize each vibration trace so its peak reaches the same height, how could the maintenance crew tell the pumps apart?

In this exercise, a pump triggers an alarm when its 250 Hz component contributes at least 5 (m/s²)² to the mean square acceleration. You encode four readings in the amplitudes of two qubits. **Can the crew make the decision from the quantum Fourier transform (QFT) measurement record alone?** The clock starts with the first reading. The crew has 15 ms.

Use only the circles and squares in the [problem on page 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=1). Write down your alarm decision for each pump. Next to it, write what a single measurement of the circuit returns. The [worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-26-daily-quantum-exercise.pdf#page=2).

In a real machine, other components can mask repeated impacts in a bearing. The MathWorks test rig example tracks changes in vibration amplitude and examines the spectrum of that envelope for signs of repetition.<span class="citation">[<a href="#ref-1">1</a>]</span> Here the alarm monitors just one frequency. To evaluate it in service, compare the fraction of actual faults missed and the number of unnecessary inspections across shaft speeds and loads.

<details><summary>Work through the alarm decisions and the time budget</summary>
<h3>Why does one frequency need two bins?</h3>
<p>With four samples at 1,000 Hz, the discrete Fourier transform (DFT) has a bin spacing of 250 Hz. For a real signal, the coefficients at +250 Hz and −250 Hz form a conjugate pair in bins k = 1 and 3.<span class="citation">[<a href="#ref-2">2</a>]</span> Using the unscaled forward DFT, pump A gives X₁ = (3 − (−1)) − i(−1 − (−1)) = 4 and X₃ = 4. Their combined contribution to the mean square is S = (16 + 16)/4² = 2.</p>
<p>Pump B has twice the acceleration at every sample, so its contribution is four times as large, S = 8. In units of (m/s²)², only B reaches the threshold of 5. Counting the positive bin alone without accounting for its partner gives 4 for B and misses the alarm.</p>
<h3>How do you get back to sensor units?</h3>
<p>Dividing each vector by its length ‖x‖ prepares identical states for the two pumps. With Qiskit’s sign convention, the inverse QFT matches the sign in the DFT exponent. The probability of reading k is |Xₖ|²/(4‖x‖²).<span class="citation">[<a href="#ref-3">3</a>]</span> The probability p of reading either target bin is therefore the fraction of the total mean square M = ‖x‖²/4 contributed by S.</p>
<p>M is 3 for A and 12 for B. A single shot returns one bin index k. Both pumps give p = 2/3 and prepare the same state, so even repeated shots cannot distinguish them. Keep M for each window and recover S = Mp. If M is exact, an absolute error of at most 0.10 in p translates to errors of at most 0.3 and 1.2 in S. Neither alarm decision changes.</p>
<h3>What can you guarantee in 15 ms?</h3>
<p>One shot includes preparing the state again and measuring after the inverse QFT. Estimate p by the fraction of n independent shots that return 1 or 3 for a single window. Applying Hoeffding’s inequality to each tail bounds the probability of an error above 0.10 by 2 exp(−0.02n).<span class="citation">[<a href="#ref-4">4</a>]</span> To bring that bound down to 0.05, take n ≥ ln(40)/0.02. This makes 185 shots sufficient.</p>
<p>Acquisition takes 4 ms, fixed overhead takes another 4 ms, and each shot takes 0.05 ms. The total is 17.25 ms. To meet the deadline with this plan, each shot may take at most 7/185 ms. The classical calculation obtains X₁ directly from two sample differences and finishes in 4.2 ms including acquisition. Under these timing assumptions and the stated guarantee, choose the classical calculation.</p>
<h3>A further check on the bound</h3>
<p>The deadline allows 140 shots. The upper bound on the failure probability is then about 12.16%. How often would this estimator actually fail? Count every shot that returns 1 or 3. For the ideal p = 2/3 shared by these two traces, the absolute error is at most 0.10 when the combined count is 80 through 107 out of 140. Summing the binomial probabilities over that range gives about 98.808% success.<span class="citation">[<a href="#ref-5">5</a>]</span> This calculation concerns estimation accuracy in one window at this p. Recalculate it for other values of p. Fault detection on real equipment requires separate testing.</p>
</details>

[The paragraph after Eq. (2.3) on PDF page 4 of Classiq Lecture 18](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-classiq-qae-l018-notes-ko.pdf#page=4) distinguishes a single measured integer from the complex coefficients of the state. The [quantum algorithms review](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/) explains why a fair cost comparison includes input preparation and readout. The [three-platform amplitude exercise](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-17/ntca/en/) asks what else to check about relative phase and the conditions for success when output probabilities agree.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://www.mathworks.com/help/predmaint/ug/Rolling-Element-Bearing-Fault-Diagnosis.html">MathWorks, Rolling Element Bearing Fault Diagnosis (accessed 26 December 2026).</a></li>
<li id="ref-2"><a href="https://numpy.org/doc/stable/reference/routines.fft.html">NumPy, Discrete Fourier Transform, NumPy Manual (accessed 26 December 2026).</a></li>
<li id="ref-3"><a href="https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate">IBM, QFTGate, IBM Quantum Documentation (accessed 26 December 2026).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1080/01621459.1963.10500830">W. Hoeffding, Probability inequalities for sums of bounded random variables, J. Am. Stat. Assoc. <strong>58</strong>, 13 (1963).</a></li>
<li id="ref-5"><a href="https://www.itl.nist.gov/div898/handbook/eda/section3/eda366i.htm">NIST/SEMATECH, Binomial Distribution, in e-Handbook of Statistical Methods, Sec. 1.3.6.6.18 (accessed 26 December 2026).</a></li>
</ol>

## Preparation and verification

The exercise is dated December 26, 2026. That day AEDAUT compared both original pages with the public edition and checked the calculations independently by classical computation. The binomial comparison is an addition to the web solution. The signals are synthetic and the timings are illustrative. No pump or quantum processor was tested. ADOPT supported publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
