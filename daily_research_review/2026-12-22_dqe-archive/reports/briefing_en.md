A dispatcher has one second to assign trucks A, B and C to three different routes. The depot needs extra staff whenever two trucks share the gate. Which cell in the truck-by-route cost table should carry that charge?

Start with [Fig. 1 on page 1 of the Korean worksheet](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=1). Truck A on route 2 uses the gate from minute 2 to minute 6. Truck B on route 1 uses it from minute 4 to minute 8. Each interval excludes its end. Departures are fixed and only these two assignments can overlap. The depot can serve both trucks at once for an extra ₩20,000 per minute of overlap. **At what rate per minute would you change the dispatch?** Next, calculate the chance that a quantum annealer returns at least one valid, optimal plan by the deadline. [The solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=2). [Page 3 compares success rates per read](https://infant83.io/AI_Tech_Review/archive/files/2026-12-22-daily-quantum-exercise.pdf#page=3).

<details><summary>Compare the six dispatches and check the odds of success within one second</summary>
<h3>Can a fixed price per cell cover staffing?</h3>
<p>Read the digits in truck order A, B, C. In units of ₩10,000, plans 123, 132, 213, 231, 312 and 321 cost 10, 14, 7, 20, 15 and 24 before the surcharge. Only 213 puts both trucks at the gate together, from minute 4 up to minute 6. At a rate r in these units per minute, 213 costs 7 + 2r and 123 costs 10. They tie at ₩15,000 per minute. Choose 213 below that rate and 123 above it. Selecting 213 first and adding the charge afterward costs ₩110,000, an extra ₩10,000 at the stated rate.</p>
<p>The linear assignment example in Google OR-Tools sums the costs of selected cells.<span class="citation">[<a href="#ref-1">1</a>]</span> Group 123, 231 and 312 together, then group 132, 213 and 321. Each group uses all nine cells once. Any table of fixed assignment costs must therefore give the groups equal sums. The totals with staffing are ₩450,000 and ₩490,000. No change to the cell prices can reproduce all six costs.</p>
<h3>How to charge for two decisions together</h3>
<p>Set xᵢⱼ to 1 if truck i takes route j and 0 otherwise. Let cᵢⱼ be the cell price, Rᵢ the row sum of the bits and Cⱼ the column sum. The product x(A,2)x(B,1) is 1 only when both assignments occur. Minimizing this expression in units of ₩10,000 gives a quadratic unconstrained binary optimization problem (QUBO).</p>
<p>E = Σᵢⱼ cᵢⱼ xᵢⱼ + 4 x(A,2)x(B,1) + 11 [Σᵢ (Rᵢ − 1)² + Σⱼ (Cⱼ − 1)²].</p>
<p>Every invalid plan incurs a penalty of at least 11. All other costs are nonnegative and valid plan 123 costs 10, so the penalty suffices. Testing all 512 settings of the nine bits gives minima of 10 for valid plans and 26 for the 506 invalid ones. Nine pairs share a row, nine share a column and one shares the gate, giving 19 couplings. Mapping them to the hardware may require a chain of physical qubits for one variable.<span class="citation">[<a href="#ref-2">2</a>]</span></p>
<h3>One read versus one dispatch request</h3>
<p>Allow 0.10 s for input and verification, 0.25 s for conversion and embedding, and 0.45 s for communication, queuing and setup. With serial stages, 0.20 s remains for 100 reads at 0.002 s each including decoding. Each independent read has a 0.02 chance of returning a valid optimum. The chance of at least one success is 1 − 0.98¹⁰⁰ ≈ 86.7%. Reaching 95% takes at least 149 reads and 1.098 s. Use the exact classical solver here. It finishes in 0.10 + 0.05 = 0.15 s.</p>
<p>At the same success rate per read, retest if fixed time falls to 0.702 s or less. With 100 reads the required success probability per read is at least 1 − 0.05^(1/100). A percentage target with two decimal places must reach 2.96%. On real hardware, postprocessing can overlap with computation.<span class="citation">[<a href="#ref-3">3</a>]</span> Time the whole request through verification, including repairs to broken chains and retries.</p>
<p>In a field trial, count a request as successful if it returns a verified optimum on time. Fix the number n of independent requests in advance and assume a common success probability q. If all succeed, the exact one-sided 95% lower confidence limit L for q solves Lⁿ = 0.05.<span class="citation">[<a href="#ref-4">4</a>]</span> It is about 94.97% for 58 successes in 58 requests and 95.05% for 59 in 59. Waiting for a winning streak invalidates this interpretation. For a larger fleet, compare time and cost under identical conditions against an integer program with a binary variable for the joint assignment.</p>
</details>

In the [mask assignment exercise](https://infant83.io/AI_Tech_Review/briefings/exercises/2026-12-16/en/), putting two patterns on the same mask incurred repair time. At the depot, first ask if two trucks can actually pass together. If only one fits, rule out overlapping assignments or allow departure times to move.

The [D-Wave molecular design experiment](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_dwave-molecular-inverse-design-benchmark/en/) compared selection scores with electronic structure calculations on the chosen molecules. At the gate, compare the expected staffing charge with the extra wages paid and record departure delays to check the assumption of fixed times.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://developers.google.com/optimization/assignment/linear_assignment">Google OR-Tools, Linear Sum Assignment Solver (accessed 22 December 2026).</a></li>
<li id="ref-2"><a href="https://docs.dwavequantum.com/en/latest/quantum_research/embedding_intro.html">D-Wave, Minor Embedding (accessed 22 December 2026).</a></li>
<li id="ref-3"><a href="https://docs.dwavequantum.com/en/latest/quantum_research/operation_timing.html">D-Wave, Operation and Timing (accessed 22 December 2026).</a></li>
<li id="ref-4"><a href="https://doi.org/10.1093/biomet/26.4.404">C. J. Clopper and E. S. Pearson, The use of confidence or fiducial limits illustrated in the case of the binomial, Biometrika <strong>26</strong>, 404 (1934).</a></li>
</ol>

## Preparation and verification

The worksheet is dated December 22, 2026. That day AEDAUT compared both original pages with the public edition and independently checked the arithmetic using classical computation. Page 3 adds the success threshold per read. The web solution adds a cost table check and a proposed field test. Costs, timings and probabilities are illustrative. No trucks were dispatched and no quantum processor was tested for this exercise. ADOPT supported publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
