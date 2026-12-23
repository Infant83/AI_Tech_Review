Which orbitals do the electrons occupy in a cluster of four iron and four sulfur atoms? Kodali and colleagues repeatedly measured occupation patterns on an IBM quantum processor. Even after correcting samples with the wrong electron count, each round covered only about 2% of the possible patterns for each spin in the chosen orbitals. Yet two rounds brought the team to its 95% target.<span class="citation">[<a href="#ref-1">1</a>]</span>

In [Two computers for molecular chemistry](https://infant83.io/AI_Tech_Review/reviews/2026-11-10_qunova-hivqe-quantum-chemistry/en/), we followed how a quantum processor suggests electron configurations and a classical computer selects some of them to calculate an energy.<span class="citation">[<a href="#ref-2">2</a>]</span> Here the classical computer could pair the spin-up pattern from one measurement with the spin-down pattern from another. Recombining patterns collected over both rounds brought configurations into consideration that the processor had never returned in a single measurement.

The team used a method called PrOSCI to select three million configurations. Those left out still affect the energy. The researchers estimated their contribution using second-order perturbation theory. Before spin projection, configurations they could build from the collected patterns accounted for **95% of the energy correction**. That was the team's signal to stop measuring.

Was it a good time to stop? In a control calculation, the team allowed all possible patterns and again selected three million configurations. After spin projection and energy correction, the two estimates differed by just 0.061 millihartree (mEh). Yet they were 7.846 and 7.785 mEh, respectively, above a separate density matrix renormalization group (DMRG) reference. Widening the choice of candidates barely changed the answer for this cluster. That leaves a more pressing question. What accounts for the error the two calculations share?

## References

<span id="ref-1">[1]</span> N. Kodali, S. Bhandary, D. Bhoumik, D. Vinayagamurthy, and P. Motamarri, Bridging classically selected and quantum-sampled configuration interaction through spin projection and orbital optimization, [arXiv:2612.29406v1](https://arxiv.org/abs/2612.29406v1) (2026).

<span id="ref-2">[2]</span> H.-J. Kim, Two computers for molecular chemistry: where could quantum advantage come from? [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-10_qunova-hivqe-quantum-chemistry/en/) (2026).

## Authorship and verification

The source issue and commentary are dated December 22, 2026. On that date the editorial team (AEDAUT) checked both editions against Table 2 and the Methods of the preprint and read the public code documentation. An independent agent checked the central figures and comparison. We could not verify the raw measurement data. We did not replicate the experiment or conduct a human reader study. The source issue’s production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
