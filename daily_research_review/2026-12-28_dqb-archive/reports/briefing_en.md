On IBM Kingston, researchers measured two 16-qubit circuits in two ways. They could run a circuit intact or cut it into fragments and reconstruct pairwise spin correlations (ZZ) from the fragment measurements. In both cases, the method they picked in advance gave a larger error in the ZZ contribution. Yet in both cases it gave a more accurate energy <span class="citation">[<a href="#ref-1">1</a>]</span>.

The energy also includes the magnetization along the applied field (X). Both plans measured X on the intact circuit. **They shared a measurement procedure but drew separate samples.** The researchers allocated shots separately for each plan and collected a fresh set of outcomes for each <span class="citation">[<a href="#ref-1">1</a>]</span>.

Take circuit 039. Cutting the circuit increased the error in the ZZ contribution to the normalized intrablock energy from 0.004465 to 0.006745. The error in the X contribution fell from 0.025071 to 0.021338. All four errors were positive, so we can simply add them within each plan. The total error fell from 0.029536 to 0.028083. This single comparison cannot tell us why the X estimate improved <span class="citation">[<a href="#ref-1">1</a>]</span>.

In our earlier review of error mitigation, we asked how much accuracy a fixed budget could buy <span class="citation">[<a href="#ref-2">2</a>]</span>. Here it also matters which term accounts for the gain. Across the four 12- and 16-qubit comparisons that met the timing criterion, the selected plans cost 63.36% more in total than always running the circuit intact. In all four, the conditional 95% interval for the difference in absolute energy errors included zero <span class="citation">[<a href="#ref-1">1</a>]</span>. In a follow-up at equal cost, we would first check whether the ranking holds when both plans use the same set of X outcomes.

## References

<span id="ref-1">[1]</span> M. Tsymbalista and I. Katernyak, When Is a Fixed Measurement Strategy Enough? Direct and Cut Execution for Pauli Groups under a Shared Time Budget, [arXiv:2612.40957v1](https://arxiv.org/abs/2612.40957v1) (2026), Sec. 5.6, Fig. 4 and Tables S1–S2.

<span id="ref-2">[2]</span> H.-J. Kim, When Does Error Mitigation Pay Off?, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/en/) (2026), Sec. 3.

## Authorship and verification

The source issue, both commentaries and the additional evidence check are dated December 28, 2026. The editorial team (AEDAUT) compared the two source editions and checked the sums of the component errors and the cost premium against the preprint. A second AI agent independently checked the paper and its interpretation. We did not repeat the hardware experiment or test reader comprehension. The model used to produce the source issue is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/)
