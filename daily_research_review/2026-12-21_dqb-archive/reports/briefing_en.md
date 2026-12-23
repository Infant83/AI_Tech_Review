Given five million measurements, how many would you spend on problems you already know how to solve? Zhang and colleagues faced that choice when they simulated two interacting spins with three superconducting qubits.<span class="citation">[<a href="#ref-1">1</a>]</span> The coupling varied with time. They wanted the average result of measuring the first spin along the Z axis at time π/4.

Their unbiased random circuit compiler (URCC) samples circuits from an expansion of the time evolution and reweights their measurement outcomes. Merging duplicates left 74 distinct circuits to run on the device. For each one, the team changed some rotations to make four variants whose ideal answers were easy to compute classically. Measuring those 296 variants on the device gave them pairs of ideal and noisy values.

The researchers fitted a single straight line to those pairs and used it to correct the original estimates. This **Clifford fitting** step assumes that the variants and originals share a noise model. With the calibration shots included in the five million, the raw error of about 0.25 fell to about 0.10 after readout mitigation and to about 0.07 with the fit.

In [When Does Error Mitigation Pay Off?](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/en/) we asked what extra measurements cost.<span class="citation">[<a href="#ref-2">2</a>]</span> Here the shot budget stayed fixed while the number of distinct circuits rose from 74 to 370. The comparison method, cQDRIFT-4, used 224 circuits without Clifford fitting. Both methods allowed at most eight CZ gates per circuit. To compare how long the two methods take to reach the same error, we would also have to time compilation and loading of the calibration circuits.

## References

<span id="ref-1">[1]</span> X.-M. Zhang, C.-K. Hu, Z. Huo, C.-L. Liu, G.-X. Xie, G.-T. Hu, Y. Zhou, R.-Y. Zhou, H.-L. Yuan, K. Liu, Y. Li, Y. Shen, S. Liu, D. Tan, D. Yu, and X. Yuan, Unbiased quantum simulation of time-dependent many-body dynamics, [npj Quantum Inf.](https://doi.org/10.1038/s41534-026-01432-7) (2026), published online December 17, article in press.

<span id="ref-2">[2]</span> H.-J. Kim, When Does Error Mitigation Pay Off?, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-01_quantum-error-mitigation-net-benefit/en/) (2026).

## Authorship and verification

The source issue is dated December 21, 2026. The editorial team (AEDAUT) wrote this commentary and checked the evidence on December 21, 2026. We checked both editions against Fig. 5, the Methods and Eq. (25) of the article in press. We excluded the conflicting cQDRIFT-5 circuit counts. An independent agent checked the central comparison. We did not reproduce the study or conduct a human reader study. The original issue’s production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
