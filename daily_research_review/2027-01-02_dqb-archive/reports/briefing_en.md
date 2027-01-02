Select seven stocks from fourteen. One way of tuning the circuit takes 33 evaluations of the objective function per update. Another takes 213. Give both methods 40 updates and one already has a much larger computational budget <span class="citation">[<a href="#ref-1">1</a>]</span>.

In Fig. 3 of [How Quantum Algorithms Reframe a Problem](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/), the quantum approximate optimization algorithm (QAOA) made an optimal solution more likely at a given set of rotation angles <span class="citation">[<a href="#ref-2">2</a>]</span>. What does it cost to find the angles?

Fourteen stocks make 91 pairs. Suppose every pair has a nonzero coupling. At depth one, partial multi-angle QAOA (PMA) uses 14 individual stock parameters, one shared across all pairs and one for the mixer. That makes 16. Each coupling scales the shared parameter, so the actual rotation angles can differ. Full-Cost gives each pair its own parameter, bringing the total to 106.

To estimate a gradient, the researchers nudged each parameter up and down in turn. That takes two evaluations per parameter, plus one more to check the objective after updating all the parameters together. Hence 33 evaluations for one PMA update and 213 for Full-Cost. After evaluating the starting point, a budget of 1,320 evaluations buys 40 PMA updates or six Full-Cost updates. The remaining 42 evaluations cannot pay for a seventh.

Figure 1 in the issue PDF shows the results after training the circuits through depth six. The researchers compared the two methods on the same 900 problems, with portfolios drawn from six to fourteen stocks. At each depth, the researchers capped both methods at the number of evaluations needed for 40 PMA updates. Under that cap, Full-Cost was 14.3 percentage points less likely than PMA to yield an optimal solution on average. With 240 updates apiece, Full-Cost led by 4.8 percentage points. Both comparisons used the same PMA runs. What changed was how much computation Full-Cost could spend tuning its extra parameters. The results come from noiseless classical simulations. Which method would find an optimum more often in a fixed amount of time on quantum hardware remains open.

## References

<span id="ref-1">[1]</span> S. Hu, X. Li, and Z. Liu, Partial Multi-Angle QAOA for Constrained Portfolio Optimization: Trade-off between Solution Quality and Training Cost, [arXiv:2612.49846v1](https://arxiv.org/abs/2612.49846v1) (2026), Tables 1–3, Eqs. (30), (38), and (44), Secs. 4.2–4.3.

<span id="ref-2">[2]</span> [How Quantum Algorithms Reframe a Problem](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/), Fig. 3 (2026).

## Authorship and verification

The issue, both commentaries and the additional evidence check are dated January 2, 2027. The editorial team (AEDAUT) recomputed the probability differences and update costs from the first preprint. We could not verify a peer-reviewed edition. A separate AI agent checked the paper and arithmetic independently. We did not rerun the training, perform hardware experiments or conduct reader tests. The original production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure (in Korean)](https://infant83.io/AI_Tech_Review/methods/)
