Where does the computation change when quantum samples enter an image generator? Lu and colleagues feed binary latent variables sampled by a quantum annealer into a classical decoder. They used 4,096 data spins and 462 field ancillas, then reused a bank of ten million stored samples during training. Training therefore did not require a QPU query at every update. The generation-cost table nevertheless includes QPU sampling and GPU decoding. [1]

Decoders with the same architecture were trained separately for their respective starting distributions. Image quality therefore reflects the combination of a prior and a decoder trained for it. Quantum priors generally improved on Bernoulli priors, with AFHQ an exception. Comparisons that include learned classical priors at matched quality would sharpen the question of what the quantum samples contribute. [1]

The time and energy table makes the accounting boundary visible. For CelebA at 64×64 resolution and a batch of 2,048, the reported time is about 749.4 µs per image, including 653.1 µs of GPU decoding. The energy estimate of 1,594 mJ per image applies assumed device power and the GPU's maximum board power. It excludes queueing, networking and training. This table alone cannot establish a total energy advantage over a classical generator at equal quality. [1]

Our [quantum-latent generative-model review](https://infant83.io/AI_Tech_Review/reviews/2026-10-23_quantum-latent-generative-models/en/) asked how a starting distribution changes molecular-design outcomes. This image experiment adds concrete comparison conditions: retraining for each prior and reusing stored samples. Extending the idea to materials design would require assessing gains in the desired properties alongside the costs of sampling, training and decoding. [1,2]

## References

[1] I. Lu, J. Q. Toledo-Marín, V. Vargas-Calderón, A. M. Bigvand, J. Raymond, M. Malekian, P. Farré, S. Sidhu, G. Fox, K. Kreis, R. Sheth, F. Hamze, K. Chern, and M. Amin, Performant generative AI with quantum priors, [arXiv:2612.15807v1](https://arxiv.org/abs/2612.15807v1) (2026).

[2] H.-J. Kim, Photonic quantum sampling and generative AI: Can starting distributions change molecular design?, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-10-23_quantum-latent-generative-models/en/) (2026).

## Authorship and verification

The original issue is dated December 12, 2026; this web editorial and additional evidence check are dated December 14, 2026. The editorial team (AEDAUT) compared the complete DQB with the relevant main-paper sections, Table 3, selected supplementary material and the existing review. Separate source, bilingual prose and output reviews are limited to their recorded scope. No training, sampling or performance assessment was rerun. The original DQB's production model was not established. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor; no separate human reader study or sentence-by-sentence human review is claimed. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
