Suppose you build a quantum circuit in 60 steps to estimate the ground-state energy of a water molecule. You have 6,000 measurements to spend on finding electron configurations. Would you spend them all on the final circuit or take 100 measurements at each step?

Rowland and colleagues simulated a 14-qubit model of water in the STO-3G basis on a classical computer. They used ADAPT to add operations to a circuit one at a time. Each measurement can reveal which orbitals the electrons occupy. The researchers keep one copy of each distinct configuration and use a classical computer to diagonalize the Hamiltonian in the space spanned by those configurations and a reference configuration. The lowest eigenvalue gives the energy estimate. Their pooling method, ASQCI, **carries configurations forward**. It does not average the energies from successive steps.<span class="citation">[<a href="#ref-1">1</a>]</span>

At first, sampling only the latest circuit (QSCI) gave a more accurate energy. Around step 60, the curves for mean energy error in Fig. 4 crossed. Pooling samples from earlier circuits then gave the smaller error. The two budgets match at each step and grow together. By step 90 each method gets 9,000 measurements.<span class="citation">[<a href="#ref-1">1</a>]</span>

Consider how many samples survive the noise in this simulation. In this model a failed attempt yields no sample. The researchers omitted the term that would produce a uniformly random configuration. Each additional step multiplies the survival probability by 0.99. By step 60 it is about 55%. We calculated that, out of 6,000 attempts, **3,283 samples** would survive on average if all 6,000 attempts used the final circuit, compared with **4,483** if the attempts were spread evenly across the 60 circuits. These are expectations under the model, not counts from a quantum device.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

Did pooling uncover 1,200 more configurations? The count alone cannot tell us. A configuration can turn up many times. Earlier circuits yield more surviving samples, but a configuration that is rare at first may become much easier to find after the circuit improves. If you knew the best depth in advance, spending the entire budget there might work even better.<span class="citation">[<a href="#ref-1">1</a>]</span>

[Our earlier VQE review](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/en/) described how a quantum circuit can supply configurations for a classical energy calculation.<span class="citation">[<a href="#ref-3">3</a>]</span> To see what the early circuits contribute, we would next compare the two strategies **at the same number of surviving samples**. If pooling still gave a more accurate energy, we could trace which additional configurations lowered the energy and by how much.

## References

<span id="ref-1">[1]</span> J. Rowland, M. Ramôa, J. W. Mullinax, S. Leichenauer, G. M. Rotskoff, N. M. Tubman, S. E. Economou, B. Rubenstein, and R. LaRose, ASQCI: Accumulated sample quantum configuration interaction, [arXiv:2612.27010v1](https://arxiv.org/abs/2612.27010v1) (2026).

<span id="ref-2">[2]</span> J. Rowland and R. LaRose, ASQCI GitHub, [asqci-noise.ipynb](https://github.com/rmlarose/asqci/blob/955cf77ffd5b2c97d76a7310bd26295bc835a43a/asqci-noise.ipynb), commit 955cf77ffd5b (2026).

<span id="ref-3">[3]</span> H.-J. Kim, VQE today and beyond: Energy minimization, subspace methods, and digital validation, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/en/) (2026).

## Authorship and verification

The source issue, this web editorial and the evidence check are dated December 18, 2026. The editorial team (AEDAUT) checked both pages, Fig. 4 and Eq. (61) of the preprint, the authors’ public code and Sec. 9 of our VQE review. Independent scientific review covered the sampling conditions and numbers. We calculated the two expectations. Matching the surviving sample counts is our proposed test. We did not reproduce the research or conduct a human reader study. The production model of the original issue is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
