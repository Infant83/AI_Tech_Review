Double patterning prints a circuit layout in two exposures. In this 15-minute problem, nearby features need a spacing repair only if they share a mask. Assume repair times add up and fixes create no new conflicts. **Which spacings would save the most work if the team could keep them as drawn?**

Try coloring the four dots in [Fig. 1 on page 1 of the Korean PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-16-daily-quantum-exercise.pdf#page=1) with two colors, one per mask. Circle each line whose ends have the same color. Count the circled lines, then add up their repair times in minutes. Compare the two scores when A and B have the same color and when they differ. The [worked solution begins on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-16-daily-quantum-exercise.pdf#page=2).

In [Fig. 3 of our quantum algorithms review](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/#fig-3), the four dots formed a ring. Alternating colors put the ends of every line on opposite sides. Try going around one triangle in this exercise. Maximizing the total weight of the lines that cross between colors is the weighted MaxCut problem. Each weight here measures minutes of work saved by separating a pair.

<details><summary>Check the mask assignment and the time for 100 regions</summary>
<h3>Why two repairs can be faster</h3>
<p>Give A and B the same color and AB costs 7 minutes to fix. Coloring C and D the other way leaves just that one repair. If A and B differ, one line from C and one from D must each incur a cost. No line joins C to D, so we can choose the cheaper repair in each pair, AC and AD. Put A, C and D together and B on the other mask for a total of 2 + 3 = 5 minutes. Both spacings involve A. On a real layout, check whether moving A once could fix both spacings. Adding two separate repair times could then overestimate the work.</p>
<p>The <a href="https://infant83.io/AI_Tech_Review/briefings/exercises/2026-11-28/en/">wireless channel exercise</a> also had two triangles sharing an edge. There, putting both ends of the shared edge on the same channel minimized the interference score. Changing the weights can change the best assignment even when the graph stays the same.</p>
<p>With mask labels xᵢ equal to 0 or 1, the expression 1 − (xᵢ − xⱼ)² equals 1 only for matching labels. Weight each term by its repair time wᵢⱼ and minimize F = Σ wᵢⱼ(1 − xᵢ − xⱼ + 2xᵢxⱼ) over the five edges. A quantum annealer can tackle this quadratic unconstrained binary optimization problem (QUBO). Approval requires fixing the spacings and running a design rule check (DRC) with zero violations across all regions.</p>
<h3>How often does the entire batch succeed?</h3>
<p>Assume every read is independent and has a 1/2 chance of returning an optimum. Keep the least costly assignment from n reads in each region. The probability of missing an optimum anywhere in the batch is at most 100 × 2⁻ⁿ. At 14 reads this bound is about 0.61%. To test whether 13 suffice, calculate the exact chance of success in all 100 regions, (1 − 2⁻ⁿ)¹⁰⁰. It rises from 98.79% at 13 reads to 99.39% at 14. The 99% target therefore requires at least 14 reads per region under this uniform allocation.</p>
<p>In this hypothetical trial, setup takes 3.0 seconds, each region adds 0.020 seconds, and each sample including readout takes 0.003 seconds. Serial processing on the annealer takes 3.0 + 100 × 0.020 + 1,400 × 0.003 = 9.2 seconds. At 11 reads per region the batch takes 8.3 seconds. At 12 it takes 8.6 seconds. The 8.5-second deadline thus allows only 11 reads per region, dropping batch success to 95.23%. Choose the exact classical solver, which returns optimal assignments for all 100 regions in 8.0 seconds total. At 14 reads per region, fixed overhead per batch must fall to at most 2.3 seconds to meet the deadline and below 1.8 seconds to beat the classical solver. Repairs and final checks follow the computation.</p>
</details>

Moving a feature changes the gaps to its neighbors. Hsu and colleagues represented potential conflicts and layout constraints as graphs and used integer linear programming to choose feature positions and mask assignments together.<span class="citation">[<a href="#ref-1">1</a>]</span> A design team could log the geometry before and after each edit alongside the time spent. That would let them test when it makes sense to add individual repair times.

D-Wave distinguishes time on the quantum processor from the time a user experiences, including queues and communication.<span class="citation">[<a href="#ref-2">2</a>]</span> On a test set of regions with new weights, record the time from input to returned assignments alongside the fraction of batches in which every region reached its optimum.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1109/TCAD.2010.2079990">C.-H. Hsu, Y.-W. Chang, and S. R. Nassif, Simultaneous layout migration and decomposition for double patterning technology, IEEE Trans. Comput.-Aided Des. Integr. Circuits Syst. <strong>30</strong>, 284 (2011).</a></li>
<li id="ref-2"><a href="https://docs.dwavequantum.com/en/latest/quantum_research/operation_timing.html">D-Wave, Operation and Timing (accessed 19 December 2026).</a></li>
</ol>

## Preparation and verification

The original issue is dated 2026-12-16. The web edition and additional source checks are dated 2026-12-19. AEDAUT checked the three original pages, both figures and the bilingual guides. Independent classical calculations covered all 16 assignments and the batch probabilities in this hypothetical example. Page 4 of the public PDF and the web solution add the number of reads that fit the deadline and the resulting success rate. No lithography experiment or quantum processor run took place. ADOPT supported registration and publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
