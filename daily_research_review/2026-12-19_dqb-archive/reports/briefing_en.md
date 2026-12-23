Color the corners of a triangle red or blue. Score one point for each side whose ends have different colors. Once two sides score, the third must join corners of the same color. You can try this in [The Physics Behind Quantum Circuits](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/).<span class="citation">[<a href="#ref-1">1</a>]</span> The best score is two. Divide by the number of sides, and even a perfect solution earns just 0.667.

Im and Park use a similar scorecard in their preprint on weighted MaxCut.<span class="citation">[<a href="#ref-2">2</a>]</span> Each edge carries a positive weight. A partition earns that weight if the endpoints fall on opposite sides. The authors divide the score by the sum of all edge weights. On ten random 64-vertex graphs with three neighbors per vertex, the hybrid IQP-IKQS method using IBM hardware averaged 0.9316 after classical local search. The classical Goemans–Williamson algorithm averaged 0.9272. Dividing by the actual optimum for each instance could raise those averages.

At 154 vertices, Goemans–Williamson scored 1 on every one of the ten instances. The researchers took the connections from IBM’s Kingston processor. This graph is **bipartite**. Two colors suffice to give every pair of neighbors different colors. Separating the color classes collects every weight, whatever positive values the researchers draw.

Changing the graph also changed what it took to earn a perfect score. To isolate the effect of size, I’d time how long each method takes to reach the same target on progressively larger random 3-regular graphs.

## References

<span id="ref-1">[1]</span> H.-J. Kim, The Physics Behind Quantum Circuits, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/) (2026).

<span id="ref-2">[2]</span> C. Im and D. K. Park, Krylov-based quantum sampling for combinatorial optimization, [arXiv:2612.28270v1](https://arxiv.org/abs/2612.28270v1) (2026).

## Authorship and verification

The source issue is dated December 19, 2026. The editorial team (AEDAUT) wrote this commentary and checked the evidence on December 21, 2026. We compared both editions with the post-search means in Tables III and IV. The triangle is a worked example. The scaling test is a proposal. An independent agent checked the central comparison. We did not reproduce the study or conduct a human reader study. The original issue’s production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
