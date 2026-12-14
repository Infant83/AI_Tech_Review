The same occupation bit string describes a different physical state when the molecular orbitals it occupies change. Ghasemi’s SC-SQD samples electronic configurations with a quantum circuit, then updates the orbitals using a state reconstructed classically from those samples. Reduced density matrices describing one-electron and electron-pair correlations supply the orbital update. The changed orbitals define a new Hamiltonian and state-preparation circuit. [1]

The nitrogen experiment used IBM Heron r3, with ten active electrons in eight spatial orbitals of a 6-31G basis encoded into 16 qubits. For runs reaching an energy plateau, orbital updating lowered total energies by approximately 35–69 mHa relative to the initial fixed-orbital SQD calculation. A mean deviation below 1 mHa from CASCI, solved in each updated orbital basis, measures something different: the accuracy of state reconstruction in that basis. Each comparison needs its own reference. [1]

The selected configuration count did not systematically grow across iterations, but already represented a large fraction of the full 3,136-configuration space at fixed particle number and spin. Accuracy in this small active space does not establish strong compression of much larger spaces. At a stretched bond length of 2.1 Å, orbital gradients continued to fluctuate after the energy flattened. Energy changes and orbital stability expose different aspects of convergence. [1]

Our [CASH-QSE review](https://infant83.io/AI_Tech_Review/reviews/2026-09-10_cash-qse-classical-quantum-chemistry/en/) distinguished accuracy in fixed orbitals from calculations that also optimize the orbitals. SC-SQD connects that discussion to orbital feedback in a classical subspace calculation driven by quantum samples. An OLED singlet–triplet gap would require balanced treatment of both states and an assessment of the gap error. The nitrogen ground-state result provides a starting point for designing that test. [1,2]

## References

[1] F. Ghasemi, Self-consistent sample-based quantum diagonalization for orbital-optimized electronic structure, [arXiv:2612.12997v1](https://arxiv.org/abs/2612.12997v1) (2026).

[2] H.-J. Kim, Sharing the work of molecular calculation: Classical–quantum collaboration through CASH-QSE, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-10_cash-qse-classical-quantum-chemistry/en/) (2026).

## Authorship and verification

The original issue is dated December 11, 2026; this web editorial and additional evidence check are dated December 14, 2026. The editorial team (AEDAUT) compared the complete DQB with the relevant SC-SQD text, Figures 2–5, computational conditions and existing CASH-QSE discussion. Separate roles reviewed primary evidence, bilingual explanation and public output. No independent circuit, QPU or classical electronic-structure calculation was rerun, and no new OLED calculation was performed. The original DQB’s production model was not established. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor; no separate human reader study or sentence-by-sentence human review is claimed. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
