Two vans must split four stops between them. Change the first van’s route and the second van inherits a different pair of stops. When a search recommends a new route, what else does the dispatcher need to calculate before reporting a saving?

[Open the route table on page 1](https://infant83.io/AI_Tech_Review/archive/files/2026-12-10-daily-quantum-exercise.pdf#page=1) of the Korean PDF. Allow 15 minutes for the exercise. [Solutions start on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-10-daily-quantum-exercise.pdf#page=2). The routes, costs, per-trial success probability and timings are teaching assumptions.

When there are too many routes to list, a planner can start with a small pool and add candidates as the calculation proceeds. Each new variable for selecting a route adds a column to the planning model, hence the name **column generation**. The SCIP vehicle routing example uses dynamic programming to find routes to add.<span class="citation">[<a href="#ref-1">1</a>]</span>

Here each van visits exactly two stops. First allow fractional route choices. In this linear program, the requirement to visit each stop once has a value called its **dual price**. Subtract both stops’ prices from the route cost to obtain its **reduced cost**. Try marking routes with negative reduced cost for Grover search. How much a given number of iterations helps depends on the fraction of routes marked.<span class="citation">[<a href="#ref-2">2</a>]</span>

<details><summary>Check the route pairs, Grover search and evidence for dispatch</summary>
<h3>Which stops are left for the second van?</h3>
<p>One cost unit is ₩10,000. With initial prices (A, B, C, D)=(6, 5, 4, 5), route AC has reduced cost 8−6−4=−2. BD, AD and BC each score +1. If we add only AC, no route in the pool covers the remaining stops B and D together. The vans still have to take AB and CD at a cost of 11+9=20.</p>
<p>After adding AC, use the given prices (5, 6, 3, 6). BD now scores 11−6−6=−1. Once BD joins the pool, the vans can take AC and BD together. AB+CD costs 20, AC+BD costs 19 and AD+BC costs 22. Choosing AC+BD saves ₩10,000, or 5%. Treating the magnitude of the first negative score as a saving would double the estimate.</p>
<h3>Why the same table can give different numbers of marked routes</h3>
<p>We tried an alternative starting point. With only AB and CD in the pool, any prices that sum to 11 on AB and 9 on CD meet both constraints at equality and reach the same optimum of 20. Starting with the second price vector marks BD first. In either case, adding the reduced costs of AC and BD subtracts every stop’s price exactly once, giving 19−20=−1.</p>
<p>In the order AC, BD, AD, BC, the original prices give amplitudes (−½, ½, ½, ½) after the phase flip. Reflecting about the mean of ¼ gives (1, 0, 0, 0). One ideal iteration therefore returns AC with certainty. Now take another optimal set of initial prices, (5, 6, 3.5, 5.5). Both AC and BD score −0.5. Flipping both signs gives a mean of zero. After one reflection the total probability of a marked route stays at ½. A comparison of search methods should record the dual prices and how many routes they mark, even when the route table is identical.</p>
<h3>When can the vans leave?</h3>
<p>For one marked route the exercise assumes an independent 0.8 chance of a verified hit per trial. Two misses have probability 4% and three have probability 0.8%. Allowing three attempts raises the chance of a hit to 99.2%, above the 99% target. The first search takes at most 1.00 s in sequence, using the entire one-second allowance. That includes 0.20 s for input and verification, 0.50 s for oracle construction, compilation, queuing and communication, and 3×0.10 s for trials. A complete classical scan takes 0.20+0.12=0.32 s. Both budgets cover the first search only.</p>
<p>Three misses can still leave a cheaper plan undiscovered. Here we can approve AC+BD by comparing all three plans. There is another way to prove it. At prices (5, 5, 3, 6), the two prices on each of the six routes sum to at most its cost. Every plan visits each stop once, so it costs at least 5+5+3+6=19. AC+BD attains that bound. In a larger problem, even an exact check that no negative reduced cost remains may leave a gap between the linear relaxation and the best feasible integer plan. Branching is one way to close it.</p>
<p>For larger networks, the exercise proposes a test. Require zero constraint violations and a match to the certified minimum cost, then ask whether the planner with quantum search reaches approval faster than the classical planner in at least 99% of trials. That benchmark measures speed across dispatch decisions, separate from the chance of finding a route.</p>
</details>

A field trial could compare a classical planner with one that uses quantum search to propose routes, holding orders, vehicle capacities, delivery windows and costing rules fixed. Timing from order intake to dispatch approval would count the cost of trying again after a failed search and of certifying the final assignment.

[Figure 3 in our quantum algorithms review](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/#fig-3) shows how the choice of a marking rule works for a graph partitioning problem, MaxCut. In the [Korean Classiq QAE lecture L007](https://infant83.io/AI_Tech_Review/archive/files/2026-11-13-classiq-qae-l007-notes-ko.pdf#page=4), PDF page 4 explains how to undo intermediate work after marking. [Page 10](https://infant83.io/AI_Tech_Review/archive/files/2026-11-13-classiq-qae-l007-notes-ko.pdf#page=10) examines when several queries can share the cost of preparing an input.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://www.scipopt.org/scip/doc/html/VRP_MAIN.php">A. Bley, Vehicle Routing, SCIP Doxygen Documentation, version 0.1 (accessed 15 December 2026).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1002/%28SICI%291521-3978%28199806%2946%3A4/5%3C493%3A%3AAID-PROP493%3E3.0.CO%3B2-P">M. Boyer, G. Brassard, P. Høyer, and A. Tapp, Tight bounds on quantum searching, Fortschr. Phys. 46, 493 (1998).</a></li>
</ol>

## Authorship and verification

The exercise is dated 10 December 2026. The web edition and additional source review are dated 15 December 2026. AEDAUT reviewed the three original pages, both figures and the bilingual guide, and independently checked the pairings, prices, amplitudes, probabilities and timings by classical calculation. We checked SCIP’s formulation and pricing discussion and Eqs. (2) and (3) in Secs. 2 and 3 of the [Boyer et al. preprint](https://arxiv.org/abs/quant-ph/9605034v1). The alternative starting prices are an editorial extension. No fleet trial or quantum hardware run took place. Page 4 records the public edits and references. ADOPT supports registration and publication checks. No separate human review is documented.

{{AI_MODEL_DISCLOSURE}}
