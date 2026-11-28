---
title: "Validation Criteria for Molecular Inverse Design under Sparse Excited-State Constraints"
subtitle: "Research trends, 11–17 September 2026 | chemical space, triplet environment, DMRG and agent validation, and VQE leakage"
type: final review
author: "Hyun-Jung Kim"
date created: 2026-09-18
date modified: 2026-11-29
status: checked
language: en
canonical url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/en/
alternate ko url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/
alternate en url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/en/
alternate x-default url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/
social image url: https://infant83.github.io/AI_Tech_Review/reviews/2026-09-18_weekly-oled-inverse-design-sparse-excited-state-validation/sparse_excited_state_validation_hero-web.webp
tags:
  - OLED
  - molecular-inverse-design
  - excited-states
  - singlet-fission
  - triplet-coherence
  - DMRG
  - molecular-generation
  - VQE
---

# Validation Criteria for Molecular Inverse Design under Sparse Excited-State Constraints

In singlet fission, a photoexcited singlet produces two triplet excitations. Finding suitable molecules therefore requires calculations of several excited-state energies as well as ground-state structures. Lv and colleagues repeatedly incorporated these requirements into molecular generation and prediction. After generating about 100 million structures, they screened for predicted energies and synthetic accessibility. In a random sample of the resulting population, 90.8% satisfied the TDDFT energy criteria. <span class="citation">[<a href="#ref-1">1</a>]</span>

OLED inverse design also requires several excited-state properties to be considered together. A small singlet–triplet energy gap alone cannot determine emission efficiency or stability. Charge-transfer and locally excited character, the probability of optical emission, and interactions with surrounding molecules also matter. This review uses eight preprints posted on 11–16 September 2026 to examine which calculations and conditions should be checked after generating candidates. The scientific evidence cutoff remains 17 September, as in the original publication.

![Conceptual molecular candidates pass through computational validation layers toward a smaller set, while a central singlet excitation branches into two triplet excitations](../artifacts/sparse_excited_state_validation_hero-web.webp)

*Figure 1. Conceptual illustration produced for the original publication. It symbolically represents candidate selection, singlet fission, and surrounding nuclear spins. It does not reproduce an exact molecular structure or measured material morphology. The original image is retained in this revision.*

The existing English technical brief is available to [open or download as a PDF](../artifacts/oled_inverse_design_weekly_brief_2026-09-18.pdf). Its revised edition incorporates the corrections and authorship information described here.

![Qualitative map of the eight selected papers by relevance to OLED inverse design and demonstrated validation level](../artifacts/evidence_map.svg)

*Figure 2. Qualitative evidence map from the original publication. Positions indicate relevance to an OLED design workflow and the scope of evidence established by each paper, rather than a performance ranking. All eight selected papers were preprints at the evidence cutoff. <span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>, <a href="#ref-3">3</a>, <a href="#ref-4">4</a>, <a href="#ref-5">5</a>, <a href="#ref-6">6</a>, <a href="#ref-7">7</a>, <a href="#ref-8">8</a>]</span>*

## The denominator behind the 90.8% singlet-fission result

Lv and colleagues add molecules that pass energy calculations to the generator's next training round. The predictor estimates the lowest singlet energy S₁ and two triplet energies T₁ and T₂. The target conditions are E(S₁) ≥ 2E(T₁), E(T₂) ≥ 2E(T₁), and E(T₁) ≥ 1.1 eV. The final threshold relates to the silicon photovoltaic band gap considered by the authors; it should not be adopted as a general OLED-emitter design requirement. <span class="citation">[<a href="#ref-1">1</a>]</span>

The large-scale screen first retained about 85 million of the approximately 100 million generated structures on predicted energy criteria. About 28 million then passed a DeepSA score threshold above 0.5. **The random 1% sample was drawn from the population that passed both filters.** Of those 275,582 candidates, 250,138 satisfied the energy criteria in TDDFT calculations using the Tamm–Dancoff approximation (TDA) at ωB97X-D/6-31G(d). The 90.8% refers to that sample. Combining these candidates with those retained during iterative training, then removing duplicates, yielded the final database of 283,559 molecules.

This supports concentrating molecules that satisfy computational criteria through generation. However, a DeepSA accessibility score does not establish a reaction route or successful synthesis, and the TDDFT sample does not assess systematic errors in the calculation method itself. The reported association of the `CN([O])N(C)[O]` substructure with successful candidates is also a statistical relationship within the studied data. Whether its effect persists across other scaffolds or condensed-phase environments requires further calculations and experiments.

## Triplet phase coherence and surrounding nuclear spins

Interactions omitted for an isolated molecule can become consequential in a material. Păunică and Bayliss calculated how the molecule and its nuclear-spin environment contribute to Hahn-echo decay for photoexcited pentacene in a para-terphenyl crystal. Their generalized cluster-correlation expansion progressively includes contributions from clusters of nuclear spins. <span class="citation">[<a href="#ref-2">2</a>]</span>

At zero magnetic field, about six guest nuclei were the principal source of decoherence. With a 1 T field normal to the molecular plane, approximately 600 hydrogen nuclei across about 45 host molecules were required. Under that field condition, the host-only coherence time T₂ was about 8.9 μs, close to the full calculation, whereas the guest-only value was about 65 μs. The increase in T₂ with the zero-field splitting parameter D concerns the paper's **zero-field calculation**.

T₂ measures the persistence of spin phase relationships. It differs from the lifetime of a triplet population or the reverse intersystem-crossing rate relevant to OLEDs, so these numbers cannot be inserted into an OLED lifetime prediction. The design perspective contributed here concerns the surrounding material: recording the host and the interactions included in a calculation is necessary for comparing molecular behavior in different environments.

## Reducing the size of a DMRG calculation

Low-cost excited-state calculations become difficult to trust when several electronic configurations contribute substantially. Golub and Veis combine density matrix renormalization group (DMRG) calculations with machine-learning corrections. The DMRG bond dimension D sets the capacity for representing electronic entanglement; it is distinct from the spin-splitting parameter in the preceding section. Truncation errors and entanglement descriptors from small-D calculations are used to estimate singlet excitation energies at a large-D reference. <span class="citation">[<a href="#ref-3">3</a>]</span>

The tests include octacene with an active space of (34 electrons, 34 orbitals) and aza-[4]triangulene with (36 electrons, 33 orbitals). For octacene, the authors report refinement within about 1 mHa except at D < 200. For ovalene, aza-[4]triangulene, and diazadibenz chrysene, errors reaching about 6 mHa at small D fall to approximately 1.6 mHa at D ≈ 200–500. Comparable accuracy from uncorrected DMRG requires D ≈ 3,000–8,000, depending on the molecule.

Bis(phenalenyl), whose entanglement pattern differs from the training distribution, is harder to correct. Extrapolation toward a large-D reference does not automatically account for correlations outside the chosen active space or recover experimental values. In OLED screening, a reasonable use would be selective recalculation of candidates with unstable TDDFT predictions due to charge-transfer/local-excitation mixing or multireference character, rather than uniform application to every candidate.

## The property regions and molecular sizes explored by QALPA

Hanna and colleagues' QALPA combines active learning with diffusion-based generation of three-dimensional molecules. It uses an existing E(3)-equivariant generator, consistent with rotations, translations, and reflections, and evaluates generated structures to guide subsequent exploration. The authors also construct alloQM, covering 6,253 conformers of 241 flexible molecules calculated with DFTB3 and many-body dispersion (MBD). <span class="citation">[<a href="#ref-4">4</a>]</span>

Combining alloQM with QM7-X produces alloQMX, with 47,790 conformers. Six active-learning steps use many-body dispersion energy and the HOMO–LUMO gap as navigation coordinates. The process accepts 169 additional molecules under the filters SA < 5 and relative errors below 15% for each of the two target properties. SA is a computational accessibility metric and should be distinguished from synthesis evidence.

The elements H, C, N, O, P, S, and Cl and the maximum size of 78 atoms describe **the alloQM dataset**, rather than a universal QALPA generation limit. A separate experiment using QM7-X and Aquamarine targets molecules up to 102 atoms. These training sets and test conditions should not be combined into a single result.

An OLED extension would require learning actual excited-state properties alongside the HOMO–LUMO gap. One could target S₁ and T₁ energies, charge-transfer character, and conformer dependence, using the same TDDFT/TDA labeling protocol in every round. This is the reviewer's proposed adaptation; the paper did not perform that OLED calculation.

## What information a multireference calculation agent needs

Lee and Rondinelli let an LLM agent select active spaces and state averaging, then execute and analyze ORCA calculations. They compare results against 558 QUESTDB vertical transitions. Even a completed calculation is excluded from the error evaluation if the resulting state cannot be matched to the intended transition. Mean absolute error (MAE) therefore applies to **identity-matched transitions**, while coverage is the fraction of all 558 transitions that could be scored. <span class="citation">[<a href="#ref-5">5</a>]</span>

The baseline without an added decision ladder scores 139 transitions (24.9%), with an MAE of 0.373 eV. A decision ladder yields 246 (44.1%) and 0.339 eV. A replication setting supplied with detailed published active-space and state-averaging information reports 378 (67.7%) and 0.023 eV. The last error measures agreement with reference calculations under a supplied workflow; it does not establish the accuracy of an agent independently discovering a calculation method.

These results support specifying automated workflows explicitly. Active-space selection, recovery from failed jobs, and state-matching criteria should be versioned, with completion coverage reported alongside reference errors. The inspected v1 still contains a placeholder for code and data availability. This review did not obtain runnable author code or reproduce those calculations.

## What fragment-generation metrics establish

Nguyen and colleagues' Fraglingo jointly predicts the next molecular fragment and its attachment. It represents the growing molecule from the current attachment site's perspective and retrieves a fragment close to the learned continuous representation. BFE is the segmentation method that applies byte-pair encoding to BRICS fragments. <span class="citation">[<a href="#ref-6">6</a>]</span>

With 10,000 training molecules, a 500-fragment vocabulary, and about 6.4 million parameters, the BFE model achieves 100% RDKit validity. Joint@1×, the fraction satisfying all seven prescribed property tolerances, is 69.65%; doubling those tolerances gives Joint@2× = 97.75%. The average is 6.56 satisfied properties out of seven. The strict tolerances are logP ±1, molecular weight ±50 Da, the drug-likeness descriptor QED ±0.15, topological polar surface area (TPSA) ±20 Å², hydrogen-bond donors ±1 and acceptors ±2, and rotatable bonds ±2. These are not success rates for excited-state criteria or reaction routes.

The fragment library can expand from 500 to 2,000 entries without retraining, but the mean number of satisfied properties falls from 6.56 to 6.16. Replacing the contrastive retrieval objective with mean squared error gives Joint@1× = 26.85% in the ablation. Increasing training data from 100,000 to one million molecules also does not consistently improve joint control. More molecules or more fragments alone therefore do not ensure more accurate conditioning.

A follow-up could define a vocabulary of synthetically compatible fragments and reactions, then assess attachment-induced torsion together with excited-state predictive uncertainty. The present work provides a generation method and benchmark conditions for developing such a study.

## TDDFT labels also require consistent response calculations

Moldabekov and colleagues examine TDDFT response with nonlocal exchange–correlation potentials. Inconsistent treatment of an orbital-dependent potential and response kernel can worsen a spectrum despite using a more elaborate functional. For ambient fcc aluminum at momentum transfer q = 0.93 Å⁻¹, uncorrected r2SCAN and HSE06 overestimate the experimental plasmon energy shift by more than 1.5 eV. <span class="citation">[<a href="#ref-7">7</a>]</span>

The authors introduce an additive kernel correction that restores the f-sum rule for the nonlocal Kohn–Sham Hamiltonian. They compare with X-ray Thomson scattering and electron energy-loss spectra for Al, Si, C, and warm dense aluminum, and report no added asymptotic computational cost in their GPAW implementation. These tests concern collective density response in periodic materials. The 1.5 eV discrepancy is not a general molecular excitation-energy error.

Assessing the calculated labels learned by a generator requires more than a functional name. Recording the potential, response kernel, pseudopotential combination, and relevant conservation checks helps identify the source of calculation errors.

## Conditional VQE energies and electron-number conservation

Chen's VQE study examines how optimized energy and prepared-state validity can meet different criteria. If P projects onto the target electron-number subspace, leakage is Λ = 1 − ⟨ψ|P|ψ⟩. The projected energy retains and renormalizes only that component: E<sub>proj</sub> = ⟨ψ|PHP|ψ⟩/⟨ψ|P|ψ⟩. It is undefined when the denominator is zero. A good projected energy does not establish a high probability of preparing the target electron number. <span class="citation">[<a href="#ref-8">8</a>]</span>

The calculations use noiseless statevectors, STO-3G, and the Jordan–Wigner transformation. All four encodings have eight qubits, but their active spaces differ. H₄ uses all four electrons and four spatial orbitals. H₆ and BeH₂ freeze the lowest doubly occupied orbital to use (4 electrons, 4 orbitals); LiH uses (2 electrons, 4 orbitals) with the same freezing procedure. These three cases retain only the next four spatial orbitals after the frozen orbital. Projection is evaluated on stored statevectors rather than implemented as an additional physical circuit.

For BeH₂ and LiH, all 200 final parameter-optimization runs meet the 1.6 × 10⁻³ Ha chemical-accuracy threshold for projected energy, while mean leakage is 0.398 and 0.426, respectively. A 30-parameter hardware-efficient ansatz for H₄ has mean leakage 0.9574 and mean projected error 0.0818 Ha. That H₄ result does not reach chemical accuracy. UCC families enforce electron-number conservation structurally, but the constraint alone does not determine energy accuracy.

At generator budget m = 16 for the H₄ chain, adaptive selection reduces mean projected error from 9.49 × 10⁻⁴ Ha for one-shot selection to 1.45 × 10⁻⁴ Ha. Here, 200 runs do not mean 200 independent adaptive constructions. A sequence is constructed once per molecule and budget, then held fixed while final optimization is repeated with small perturbations to stored parameters. The selection, initialization, and optimization procedures differ, so this is not a comparison at equal total computational effort.

Future molecular active-space VQE reports should include raw and projected energies, electron-number and spin conservation, circuit depth, measurement counts, and classical references. The paper's numerical results should be distinguished from evaluations of noise, sampling, and routing costs on a real quantum device.

## A calculation plan after candidate selection

![Proposed sequence of fragment generation, low-cost screening, excited-state recalculation, multireference validation, and host-environment evaluation](../artifacts/proposed_workflow.svg)

*Figure 3. OLED inverse-design workflow proposed in the original review from the selected literature. It is a research plan connecting the papers' results; no experimental result from executing this entire workflow is claimed.*

A small trial could begin with 12–24 donor–acceptor scaffolds and generate 1,000–5,000 candidates through reaction-compatible fragment attachments. Geometry optimization with xTB/DFTB and a calibrated excited-state surrogate would screen S₁, T₁, the singlet–triplet gap ΔE<sub>ST</sub>, oscillator strength, and charge-transfer/local-excitation character jointly. Oscillator strength describes the strength of an optical transition.

The top 1% would be recalculated using the same conformer ensemble and TDDFT/TDA protocol. A subset of 10–20 candidates with uncertain predictions or reversed state ordering would receive DMRG plus machine-learning refinement or multireference calculations. Training and validation sets would be separated by scaffold and attachment motif to reduce optimistic evaluations caused by close structural relatives appearing in both. For two or three host choices, distance and torsion scans would accompany relevant hyperfine and spin–orbit-coupling descriptors.

These numbers are the trial sizes proposed by the original review, not completed calculations or syntheses. Recording survivors at each step, distance from the training distribution, failed calculations, and available synthesis routes would identify why candidates were rejected. Those records would also support selection for subsequent synthesis and device evaluation.

The eight papers address generation, calculated-label accuracy, environmental effects, and automation. They do not collectively validate OLED-emitter synthesis, degradation and operating lifetime, or design on real quantum devices. A useful next priority is to test whether currently promising candidates retain their target properties when the calculation method, conformer, or host changes, alongside any further expansion of the generated library.

## References

<ol class="references">
<li id="ref-1">L. Lv, L. Fu, S. Zhou, L. Zhao, and J. Zhao, Navigating sparse singlet fission chemical space: An intelligent generative-predictive paradigm, <a href="https://arxiv.org/abs/2609.15136v1">arXiv:2609.15136v1 (2026)</a>.</li>
<li id="ref-2">E. Păunică and S. L. Bayliss, Understanding the spin coherence of molecular photoexcited triplet states from first principles, <a href="https://arxiv.org/abs/2609.16851v1">arXiv:2609.16851v1 (2026)</a>.</li>
<li id="ref-3">P. Golub and L. Veis, Fast and accurate excitation energies from density matrix renormalization group calculations improved by machine learning, <a href="https://arxiv.org/abs/2609.12616v1">arXiv:2609.12616v1 (2026)</a>.</li>
<li id="ref-4">M. Hanna, J. Cremer, Z. Erarslan, and L. Medrano Sandonas, QALPA: Property-guided diffusion modeling for efficient exploration of chemical spaces of flexible molecules, <a href="https://arxiv.org/abs/2609.16527v1">arXiv:2609.16527v1 (2026)</a>.</li>
<li id="ref-5">V. C. Lee and J. M. Rondinelli, Can autonomous LLM agents execute multireference quantum chemistry calculations?, <a href="https://arxiv.org/abs/2609.13357v1">arXiv:2609.13357v1 (2026)</a>.</li>
<li id="ref-6">T. Nguyen, J. Kim, Z. Wang, and H. Ji, Fraglingo: Molecular design via attachment-aware autoregressive fragment generation, <a href="https://arxiv.org/abs/2609.13519v1">arXiv:2609.13519v1 (2026)</a>.</li>
<li id="ref-7">Z. A. Moldabekov, M. Pavanello, T. D. Gawne, J. Vorberger, and T. Dornheim, Nonempirical time-dependent density functional theory framework for nonlocal exchange–correlation potentials, <a href="https://arxiv.org/abs/2609.18584v1">arXiv:2609.18584v1 (2026)</a>.</li>
<li id="ref-8">Y.-C. Chen, Energy is not enough: Leakage-aware ansatz criterion for variational quantum eigensolvers, <a href="https://arxiv.org/abs/2609.13521v1">arXiv:2609.13521v1 (2026)</a>.</li>
</ol>

## Authorship, verification, and revision record

Agentic Tech Review Letters (ATRL). Responsible editor: Hyun-Jung Kim. Originally published on 18 September 2026, with an evidence cutoff of 17 September. The original work used OpenAI Codex, but its exact model identifier was not retained. Its single-agent authorship and checking, and its original illustration-production record, remain part of the historical edition.

On 29 November 2026, the editorial team (AEDAUT) rechecked the eight fixed v1 manuscripts and revised the bilingual prose and references. The revision clarifies the denominator of the 90.8% singlet-fission result, the 78-atom dataset scope in QALPA, DMRG and VQE active spaces, and magnetic-field and optimization-repeat conditions. The earlier 42%/75% attempt-count statements for the multireference agent were removed because v1 describes their denominators inconsistently. These are corrections to the account of the original sources, not new experimental results or an addition of post-September research.

This editing, independent source and prose review, PDF work, and publication verification used OpenAI Codex, gpt-6.1-sol, with ultra reasoning effort. The revision audit records the actual roles and inspected scope. Selected official code was read statically; electronic-structure calculations, generators, and VQE were not independently executed. No device experiment, line-by-line human review, or reader evaluation was performed. No new cover or video was produced.
