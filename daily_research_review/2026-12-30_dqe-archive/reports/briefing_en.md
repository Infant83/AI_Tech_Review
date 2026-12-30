Flight C leaves at 9:45 a.m. Flight D requests the same boarding bridge from 9:45 a.m. **Can the ground crew hand over the bridge as soon as C leaves?**

On [page 1 of the exercise](https://infant83.io/AI_Tech_Review/archive/files/2026-12-30-daily-quantum-exercise.pdf#page=1), each dark bar has an unfilled extension. The bridge remains occupied while the crew prepares it for the next flight. Flights that miss out use buses. Assume there are enough buses and that the savings from assigning flights to the bridge add up. The [worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-30-daily-quantum-exercise.pdf#page=2).

Try expressing the same timetable in two ways. Dynamic programming values a flight by looking back to the best schedule that can finish in time for it.<span class="citation">[<a href="#ref-1">1</a>]</span> A quadratic unconstrained binary optimization model (QUBO) for a quantum annealer assigns penalties to pairs that cannot share the bridge. Both methods can identify an impossible schedule as optimal if the preparation interval is misplaced.

<details><summary>Check the schedule, penalties and one-second deadline</summary>
<h3>Add five minutes to each departure</h3>
<p>A flight may arrive just as preparation ends. The crew finishes at 9:25 after A, in time for C. The bridge remains occupied until 9:50 after C. The conflicts are AB, BC, CD and DE. In units of KRW 10,000, the best savings through successive flights are 6, 10, 13, 16 and 18. Skipping E gives 16. Taking E adds 5 to the best value through C, which is 13. A, C and E save KRW 20,000 more than choosing B first for its high individual saving and then adding D.</p>
<h3>Count each conflicting pair</h3>
<p>Use five binary variables, each set to one for an assigned flight. Minimize the negative savings plus 11 units for each conflicting pair selected. Removing one flight in a conflict forfeits at most 10 units and removes at least 11 in penalties. If all five flights incur just one 11-unit penalty in total, the score becomes −34 + 11 = −23. That beats −18 for the feasible optimum. A single conflict flag therefore cannot implement this objective.</p>
<h3>Leave time for verification</h3>
<p>The goal is at least a 95% chance of returning a verified optimum within one second. With a fixed 0.50 seconds and 0.05 seconds per draw, ten draws fit. With independent draws and a 25% chance of an optimum per draw, the probability of at least one success in n draws is 1 − 0.75ⁿ. Ten draws give 94.37% and eleven give 95.78%. Including 0.50 seconds of fixed overhead, eleven take 1.05 seconds. Holding everything else fixed, the time per draw must be at most 500/11 ms, about 45.45 ms. Under these assumptions, choose dynamic programming, which returns the exact optimum in 0.08 seconds.</p>
</details>

In [Lesson 21 on dispatch](https://infant83.io/AI_Tech_Review/lectures/dqe-2026-12-22/en/), a product of two decisions also affected the cost. There, two vehicles could share a gate at the cost of extra labor. Here, paying more cannot connect two aircraft to one bridge at once. Would it make sense to exchange the cost terms between these models?

A small D-Wave 2000Q study considered passenger transit times across multiple gates.<span class="citation">[<a href="#ref-2">2</a>]</span> To test the bus model at an airport, start by counting how many bus trips each bridge assignment actually eliminates. If two flights share a bus, moving one flight to the bridge may save nothing.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://www.cs.princeton.edu/courses/archive/spr05/cos423/lectures/06dynamic-programming.pdf">K. Wayne, 6. Dynamic Programming, lecture slides for J. Kleinberg and É. Tardos, <em>Algorithm Design</em> (Addison-Wesley, 2005), Sec. 6.1, slides 8–9.</a></li>
<li id="ref-2"><a href="https://doi.org/10.1007/978-3-030-14082-3_9">T. Stollenwerk, E. Lobe, and M. Jung, Flight gate assignment with a quantum annealer, in <em>Quantum Technology and Optimization Problems</em>, edited by S. Feld and C. Linnhoff-Popien, Lecture Notes in Computer Science Vol. 11413 (Springer, Cham, 2019), pp. 99–110.</a> <a href="https://arxiv.org/pdf/1811.09465v2#page=6">arXiv:1811.09465 (2018), Fig. 4.</a></li>
</ol>

## Authorship and verification

The exercise and guide are dated 30 December 2026. The editorial team (AEDAUT) reviewed both pages and independently checked all 32 assignments and the success probabilities. The one-penalty counterexample is an addition to the web guide. The timetable, costs, probabilities and runtimes are hypothetical. No airport trial or quantum hardware run was conducted. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
