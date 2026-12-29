Measure three spins along the same axis. Each points up or down. If the first matches the second and the second matches the third, the first must match the third. Even if we keep only the fraction of matches for each pair, that rule leaves a trace. Suppose the first two pairs each agree 90% of the time. The remaining pair must agree at least 80% of the time, since at most 20% of the trials can have a mismatch in either of the first two pairs.

Pérez and colleagues simulated quantum annealing on a cylinder of 64 spins. Their classical algorithm, Log OC-CCS, solves small overlapping regions separately and combines the results. At an annealing time of 7 ns, the mean relative error in the vector of 2,016 pair correlations was just 0.4258% against a reference calculation. Yet **in 3 of 20 random coupling instances, the correlations violated a probability constraint for three spins.** The 90% example illustrates the idea. For each triple, the authors checked four inequalities, one for each combination of agreement and disagreement in the first two pairs.<span class="citation">[<a href="#ref-1">1</a>]</span>

[In the 72-spin case we covered earlier](https://infant83.io/AI_Tech_Review/reviews/2026-09-04_quantum-advantage-evidence-ledger/en/), measurements from a quantum processor served as the reference.<span class="citation">[<a href="#ref-2">2</a>]</span> For the cylinder, the reference was a matrix product state (MPS) calculation with a finite bond dimension, which limits the correlations it can represent. A different reference could change the mean error. We can spot a contradiction among the three pairs without any reference at all.

What if the answer barely changes as we refine the calculation? At step ten of a 127-qubit kicked Ising circuit, dos Reis estimated the expectation of Z on qubit 62 while keeping up to 3,000, 5,000 and 7,000 of the Pauli strings with the largest coefficients in absolute value. At each of the 15 rotation angles between the two endpoints, the three estimates spanned at most 0.02. Comparing the last estimate at each angle with an untruncated calculation gave a maximum absolute error of 0.115.<span class="citation">[<a href="#ref-3">3</a>]</span>

I would ask for two more entries beside the mean error in a spin simulation. How often did the estimated correlations rule out any possible joint distribution of outcomes? On smaller problems with an independent answer, how far off was the calculation when it stopped? Passing the first check still leaves the second question open.

## References

<span id="ref-1">[1]</span> F. T. B. Pérez, P. Bermejo, and M. Cerezo, Classical Simulation of Quantum Annealing via Coherent Cores, [arXiv:2612.39709v1](https://arxiv.org/abs/2612.39709v1) (2026), [Table III](https://arxiv.org/html/2612.39709v1#A6.T3) and [Eq. (41)](https://arxiv.org/html/2612.39709v1#A7.E41).

<span id="ref-2">[2]</span> H.-J. Kim, The Boundary of Quantum Advantage Keeps Moving, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-04_quantum-advantage-evidence-ledger/en/) (2026).

<span id="ref-3">[3]</span> R. dos Reis, When convergence tests mislead: Truncated simulations of the 127-qubit kicked-Ising circuit graded against exact values through ten steps, [arXiv:2612.39638v1](https://arxiv.org/abs/2612.39638v1) (2026), [Table II](https://arxiv.org/html/2612.39638v1#S3.T2) and [stopping-rule data](https://github.com/rmsreis/kicked-ising-classical-limits/blob/d8739a9e4f627647b287cd5dbf036884f611c8f8/results/stopping.json).

## Authorship and verification

The source issue is dated December 25, 2026. The editorial team (AEDAUT) wrote both commentaries and checked additional evidence that day. We compared both source editions with the preprints, tables and appendices. A second AI agent independently checked the three-spin constraint and the public code and data for the stopping rules. We did not repeat hardware experiments, rerun simulations or conduct reader trials. The production model for the source issue is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
