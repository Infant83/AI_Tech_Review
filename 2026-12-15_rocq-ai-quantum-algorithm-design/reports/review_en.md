# What a proof assistant can check when AI designs a quantum algorithm

*Two circuits checked in Rocq and a lower-cost photochemistry algorithm found with Lean*

<figure class="hero"><img src="../artifacts/hero.webp" alt="A red sheet of paper lifts from two overlapping sets of ripples on water, retaining the pattern on the right."><figcaption>The paper carries away the imprint of one set of ripples. It represents a work qubit that still holds a record of an intermediate calculation. AI-generated conceptual illustration.</figcaption></figure>

We removed one gate from a quantum circuit that marked the right answer among eight candidates. Only the right answer picked up a minus sign, just as it should. At that point, the probability of measuring each candidate was unchanged. The next operation was supposed to make the right answer more likely. After a single application, the success probability was 78.125% for the original circuit and just 40.625% for the shorter one.

We had added a qubit for temporary storage to an example from our [earlier review of quantum software](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/en/). The gate that seemed dispensable had been erasing the record left on that qubit. When we ask AI to shorten a circuit, even specifying what must stay the same takes some care.

Researchers at Google DeepMind and Google Quantum AI faced a similar problem as they sought to reduce the cost of a photochemistry calculation. The circuit they studied needs 5,616 qubits just to hold particle coordinates. How could the team judge a design proposed by AI when running circuits of that size was out of reach? **They required the AI agents to submit both a design and a proof that it met the specifications** [1].

## What tools should a research agent have?

Suppose an AI system proposes a new crystal structure. To see whether the structure is likely to persist, we can calculate the magnitude and direction of the force on each atom, then watch how the energy changes as the atoms move. A machine-learned interatomic potential makes it practical to repeat this calculation for many candidates. Recalculating promising structures with density functional theory (DFT) can guide the next round of proposals and reveal where the learned potential needs refinement [2,3].

In mathematics, a proof checker can give an AI system reason to reconsider an idea. On November 20, [Levent Alpöge announced](https://alpo.ge/remark.pdf) that he and Claude had found a proof of the Riemann hypothesis. Andrew Sutherland at MIT checked whether the published Lean code proved the statements originally posed, which axioms the proofs used, and whether independently written checkers accepted them. In a December 4 statement, the Clay Mathematics Institute described the work ahead for mathematicians seeking to understand the argument in depth [4,5]. The Google team had posted the first version of its quantum program discovery paper on November 6, two weeks before Alpöge’s announcement. The two fields had arrived independently at similar ways of doing research [1].

**Rocq is an interactive theorem prover long known as Coq.** As in Lean, we can define mathematical objects and functions, then state the properties they must satisfy. We might require the bit that stores an intermediate result to return to its initial value for every input. Once the proof is complete, a small checker called the kernel verifies that the argument establishes the stated property [6].

### Feedback while the proof is still taking shape

For an agent working on a proof, it helps to know exactly what remains to be shown. The agent can inspect the available assumptions and outstanding goals, search for a relevant theorem, try applying it, and backtrack if it gets stuck. A failed proof attempt leaves the question open. Finding an input that violates the specification, as we do below, gives the designer a concrete reason to change the program.

Viennot and colleagues varied the tools available to the same model, Claude Sonnet 5, over two runs on each of 244 competition mathematics problems. Each attempt allowed 300 seconds and 200 tool calls. The success rate was 50% when the agent could only compile a whole file, 72% with an existing interactive interface, and 80% with an interface that improved search and feedback. All three setups used Rocq. These results in mathematics suggest that researchers designing tools for quantum algorithms should also test what feedback helps an agent most when a proof stalls [7,8].

## How a record on one qubit changes the interference

Three bits <i>a, b, c</i> label the candidates from 000 to 111. Grover’s search assigns all eight the same initial amplitude. Amplitudes are numbers that can reinforce or cancel one another. The squared magnitude of an amplitude gives the probability of measuring the corresponding outcome. Real numbers suffice here. The operation that changes the sign of the amplitude for 101 alone is called a phase oracle [9].

First, the circuit tests whether <i>a</i> is 1 and <i>b</i> is 0. It records the result in a work qubit, or ancilla, <i>w</i>. Only 100 and 101 give <i>w</i> = 1. Of those two, only 101 also has <i>c</i> = 1, so its amplitude changes sign. The circuit then applies the same reversible test a second time to return <i>w</i> to 0. Undoing an intermediate calculation this way is called uncomputation.

<figure id="fig-1"><img src="../artifacts/oracle-en.svg" alt="After diffusion the probability of 101 is 25 segments out of 32 with the ancilla restored, 13 without restoration, and 1 if the circuit marks 111 instead."><figcaption>Figure 1. Each segment represents a probability of 1/32. Separate calculations stopped just before or just after diffusion. We computed the amplitudes of four ideal qubits and checked the resulting probabilities against an integer calculation in Rocq.</figcaption></figure>

The next operation, diffusion, reflects each amplitude about the mean. Set aside the common factor of 1/√8 for a moment. With the ancilla restored, the eight numbers sum to 7 − 1 = 6. The amplitude for 101 goes from −1 to 2 × (6/8) − (−1) = 5/2. Restoring the common factor and squaring gives 25/32.

If we skip uncomputation, diffusion acts on the data without mixing the branches for <i>w</i> = 0 and <i>w</i> = 1. Omitting the same factor of 1/√8, the eight amplitudes sum to 6 in the first branch and 0 in the second. In the first branch the amplitude for 101 goes from 0 to 3/2. In the second it goes from −1 to 1. Because the ancilla distinguishes the two outcomes, we **add their probabilities** to get 9/32 + 4/32 = 13/32. Both circuits pass a test that checks only the sign of the target. Require the ancilla to return to 0 as well, and even 100, an unmarked input, supplies a counterexample.

## Two meanings of 0.01 in a photochemistry simulation

In the model of C₂₃H₂₀N₃O that Shirobokov and colleagues studied in Lean, 187 electrons and 47 nuclei move together. Each particle has three spatial coordinates, each encoded in eight bits. That accounts for the 234 × 3 × 8 = 5,616 qubits needed to store positions. The specification also fixes the grid spacing and how the model caps the Coulomb interaction at short distances [1,10].

Let <i>H</i> be the Hamiltonian, the operator that represents the energy of this model. The task is to evolve any initial state for one femtosecond. In units where ℏ = 1, the evolution operator is exp(−<i>iHt</i>). The target state has every ancilla at 0. The researchers allowed a single global phase factor to multiply all amplitudes of the target state. With that freedom, the Euclidean distance between the circuit output and the target had to be at most 0.01 for every input.

The output splits into two orthogonal components. In one, every ancilla is 0. In the other, at least one ancilla is 1. We can square the two contributions and add them, just as we would for the lengths of the legs of a right triangle [1].

<div class="equation">(Total error)² = (error in the restored component)² + (size of the unrestored component)²</div>

The earlier cost estimate used 0.01 as the bound on the error in the first component alone. Appendix H of the paper shows that the earlier allocation of error gives an upper bound of about 0.041 on the total error. The actual error was not measured. The new design had to keep the total error within 0.01, including both components.

### A cheaper way to move coordinates

To compute the interaction between a pair of particles, the earlier design swapped their coordinates into the registers used for the calculation and then swapped them back. The new design records the selected coordinate bits in an auxiliary register. That register remains correlated with the original, so the operation never creates an independent copy of an unknown quantum state. After the calculation, the circuit measures the auxiliary bits in the X basis and corrects the phase according to the result. In each step of the quantum walk, routing fell from about 46,800 T gates to 25,102, of which 24,194 recorded coordinates and 908 erased the record. The team also used piecewise polynomials to approximate the reciprocal of the distance and changed how the circuit assigns weights according to nuclear charge [1].

| One femtosecond of evolution | Logical qubits × T gates |
|---|---:|
| Cost derived from the original publication | 6.77 × 10¹⁵ |
| Revised baseline incorporating subsequent work | 4.98 × 10¹⁵ |
| Upper bound verified in Lean for the AI design | 6.06 × 10¹⁴ |

The reported **factor of 8.22** is the second figure divided by the third. The new design uses 6,033 logical qubits, including 417 ancillas. The cost accounts for about 100.4 billion T gates along the most expensive measurement branch. T gates are costly to implement on an error-corrected quantum computer. This comparison excludes initial state preparation and final readout. For some rotations the researchers established the cost by proving that an implementation of the required precision exists, without compiling a full sequence of gates. How long a quantum device would take to simulate that femtosecond of molecular motion remains unknown [1,10].

## Where Rocq can help

Trying thousands of circuit variations would be a daunting prospect if we had to prove from scratch each time that the ancilla returns to 0. The uncomputation step in our Grover example suggests a more general result. Whatever condition <i>p</i> we test, starting with 0 and applying exclusive OR twice with the same result takes us back to 0. We can reuse the argument whenever the intervening operation uses that bit only as a control and preserves the inputs needed to evaluate the condition again.

<div class="equation">0 ⊕ p(x) ⊕ p(x) = 0</div>

We proved this identity in Rocq for any input type and any Boolean condition. Even when AI proposes a much larger circuit, a designer can bring the proof along and concentrate on the parts that still need an argument.

Hietala and colleagues developed SQIR, a language for giving quantum programs a precise mathematical meaning, and proved the correctness of Grover’s search and quantum phase estimation [9]. With VOQC, the team’s circuit optimizer, the object of proof is **the rule for transforming a circuit**. The theorem <code>optimize_preserves_semantics</code> in the public code states that optimizing a well-typed circuit preserves its operation up to a global phase [11,12]. That qualification matters when the circuit becomes part of a larger one. Multiplying the whole operation by −1 leaves measurement probabilities unchanged in isolation. If the operation runs only when a control qubit is 1, the minus sign becomes a relative phase between the two branches.

### How errors add up in a simulation

In the QBlue project, Joshi and colleagues start with particle interactions expressed as a sum of Pauli terms and build a circuit for time evolution [13]. One theorem in the public code addresses what happens when we divide the evolution into <i>r</i> time intervals. Suppose the error in each interval is at most ε/<i>r</i>, each successive operation keeps the distance between any two inputs from increasing, and each ideal step preserves the conditions needed for the next. Then the total error is at most ε [14].

For example, we could divide an error budget of 0.01 over 100 steps, allowing 0.0001 per step. If an AI agent finds a shorter circuit for one step, the new task is to show that it stays within that allowance. The theorem about combining errors is ready to use again. Establishing the 0.0001 bound for the replacement circuit still takes a separate proof.

One quantum research team has already used generative AI with Rocq. Deng and colleagues report that under human direction, AI helped them write a formal proof of security for finite keys in the BB84 quantum key distribution protocol [15]. In Google’s Lean study, agents proposed new programs and competed to reduce their cost. For a team building a Rocq environment for materials research, the distinction matters. Will the agents help to prove a design correct, or will they also search for a better design?

## Measuring the energy of two spins in one setting

One place we would start in materials research is with a practical question. Can we shorten the time spent repeatedly preparing and measuring the same quantum state? Even when we know exactly which physical quantity we want, we may have several ways to measure it.

Consider the following interaction between two spins. The coupling constant <i>J</i> has units of energy. XX stands for the tensor product of two Pauli X operators, one acting on each spin. The same convention applies to YY and ZZ.

<div class="equation">H = J (XX + YY + ZZ)</div>

Measuring each spin along the X axis gives +1 or −1. Multiply the two results on each run and average the products to estimate the expectation value of XX. Repeating the procedure along the Y and Z axes gives us the other two terms in the energy. But on the pair of spins, XX and ZZ commute. Applying them in either order gives −YY. If we can measure the first two together, their outcomes determine the third [16].

<figure id="fig-2"><img src="../artifacts/bell-en.svg" alt="A CNOT from the first qubit to the second is followed by a Hadamard on the first. The outcome 11 scores −3J and the other three outcomes each score J."><figcaption>Figure 2. The two bits from a Bell measurement give outcomes for all three spin correlations. We recovered the circuit described in Fig. 11 of Gokhale et al. [16] by searching over gate sequences and calculated the energy assigned to each outcome.</figcaption></figure>

First apply a CNOT, which flips the second qubit when the first is 1. Then apply a Hadamard gate to the first qubit. An ordinary Z measurement of both qubits now gives the sign of XX in the first bit and the sign of ZZ in the second. If <i>p</i> is the fraction of runs that give 11, the estimated mean energy is <b>J(1 − 4<i>p</i>)</b>.

We used Python to enumerate all 43 sequences of length zero, one, or two drawn from six gates. Two sequences diagonalized all three operators simultaneously. For the circuit in Fig. 2, we used Rocq to check all 16 matrix entries of the identity relating the energy operator to the scores after the change of basis. The identity holds for every input state. The search recovered a known circuit. The proof established what its outputs tell us.

## When more measurements change the choice

Going from three measurement settings to one sounds attractive. Would it cut the experiment to a third of the time? Suppose we can prepare the two spins in the same state |0+⟩ on every run. The first spin is certain to give +1 along Z and the second is certain to give +1 along X. The expectation values of XX, YY, and ZZ are all zero.

Divide <i>N</i> independent preparations equally among the three axes. The product of the two outcomes has variance 1 on each axis. Adding the three independent averages, each based on <i>N</i>/3 measurements, gives an energy estimate with variance 9<i>J</i>²/<i>N</i>. In the Bell measurement, the probability of 11 is 1/4, giving a variance of 3<i>J</i>²/<i>N</i>. For other states, the covariances between the three observables and the allocation of measurements across axes can change the comparison [17].

Now introduce a small error in the Bell measurement alone. Suppose a binary flag records whether the outcome is 11. On each run the flag flips independently with probability 1%, and we leave the error uncorrected. The probability of recording 11 rises from 0.25 to 0.255. That shifts the mean of the energy estimate by −0.02<i>J</i>. Repetition leaves this bias intact.

<figure id="fig-3"><img src="../artifacts/shots-en.svg" alt="The Bell measurement gives a smaller error below 14,901 preparations. Above that point, separate noiseless measurements give a smaller error."><figcaption>Figure 3. An illustrative calculation shows how a readout error can change the choice of measurement. Both axes are logarithmic. The vertical axis gives the root mean square error (RMSE) divided by |J|. Only the Bell measurement has a 1% error in the flag for 11. The separate measurements are ideal.</figcaption></figure>

The two possible scores differ by 4<i>J</i>, giving a variance coefficient of 16 × 0.255 × 0.745 = 3.0396. Mean squared error is the sum of the variance and the squared bias. In units of <i>J</i>², it is 9/<i>N</i> for separate measurements and 3.0396/<i>N</i> + 0.0004 for the Bell measurement. The two are equal at 14,901 preparations. At 90,000 preparations the root mean square error is 1% of |<i>J</i>| for separate measurements and about 2.08% for the Bell measurement. The crossover depends on how we defined the flag and the error rate we chose. On real hardware we would need to measure the errors and the cost of correcting them for both methods.

## What the next researcher can reuse

A natural extension to materials research would be a chain of spins with the same interaction between neighbors. We could measure disjoint pairs in parallel using the circuit in Fig. 2. On adjacent bonds, however, two pairs share the middle spin. Consider XX on spins one and two and ZZ on spins two and three. Only at the second spin do X and Z meet, so reversing the order of the two operations changes the sign. Here the recipe for a single pair stops working.

An AI agent could group the terms that can be measured together, design a circuit for each group, and allocate a fixed number of measurements across the groups. The proof assistant could check that the procedure recovers every interaction term with the correct coefficient and leaves the work qubits ready for reuse. In the lab, researchers could alternate between the three-axis method and the new design on the same day, comparing **the time it takes to reach the same error tolerance**, including state preparation and calibration.

In the Google study, agents found a way to improve their score by exploiting how Toffoli gates were counted, without improving the circuit. The researchers revised the scoring rules [1]. Our example shows how a request to minimize the number of settings could lead an agent astray when the actual goal is to save time in the lab.

For a molecule or a solid, we also have to decide which physics to include. The electronic orbitals left out of a calculation can shift the relative energies of two spin states by more than the gap between them. Even a precise solution of the chosen model may then leave the more stable state in doubt. The active space chosen for cytochrome P450 in Appendix I of the Google paper illustrates the problem [1]. Quantum chemistry calculations and spectroscopy can help establish which additional orbitals matter.

A circuit that AI found useful for one material may be less useful for another. **A theorem that spells out when the circuit can be reused** gives the next researcher a head start. In moving from two spins to three, we can keep the proof for a single pair and turn our attention to the spin the two bonds share. That is where we see the value of a proof assistant as a research tool for AI.

Our [reproduction materials and methods](https://github.com/Infant83/AI_Tech_Review/tree/main/2026-12-15_rocq-ai-quantum-algorithm-design/experiments) include 13 theorems checked in Rocq 9.1 and the Python code for the search and calculations. We separately reviewed the translation of the circuit models and the statistical calculation in Fig. 3.

## References

[1] S. Shirobokov *et al.*, Discovering formally verified quantum programs with AI, [arXiv:2611.09822v3](https://arxiv.org/abs/2611.09822v3) (2026).

[2] I. Batatia *et al.*, A foundation model for atomistic materials chemistry, [J. Chem. Phys. **163**, 184110 (2025)](https://doi.org/10.1063/5.0297006).

[3] A. Merchant, S. Batzner, S. S. Schoenholz, M. Aykol, G. Cheon, and E. D. Cubuk, Scaling deep learning for materials discovery, [Nature **624**, 80 (2023)](https://doi.org/10.1038/s41586-023-06735-9).

[4] A. Sutherland, [Verification files for the Lean proof of the Riemann Hypothesis](https://math.mit.edu/~drew/grh/), Massachusetts Institute of Technology (27 November 2026).

[5] Clay Mathematics Institute, [Millennium Prize Problems Update](https://www.claymath.org/news/millennium-prize-problems-update/) (4 December 2026).

[6] The Rocq Prover, [About The Rocq Prover](https://rocq-prover.org/about) (accessed 15 December 2026).

[7] J. Viennot, G. Baudart, and M. Lelarge, Growing an agent/prover interface: Evolutionary tool design for cost-efficient theorem proving in Rocq and Lean, [arXiv:2609.39544v3](https://arxiv.org/abs/2609.39544v3) (2026).

[8] LLM4Rocq, [rocq-mcp](https://github.com/LLM4Rocq/rocq-mcp/tree/b83780f08535c2c140ec4e1cb8228f35fa0a3720), GitHub, b83780f (2026).

[9] K. Hietala, R. Rand, S.-H. Hung, L. Li, and M. Hicks, Proving quantum programs correct, in *12th International Conference on Interactive Theorem Proving (ITP 2021)*, [LIPIcs **193**, 21:1–21:19 (2021)](https://doi.org/10.4230/LIPIcs.ITP.2021.21).

[10] Google DeepMind, [QuantumComputation, Photochemistry.lean](https://github.com/google-deepmind/formal-quantum-computation/blob/a88de8ff65d78af564b2373088ca369dc95f6547/QuantumComputationDiscoveries/Algorithms/Photochemistry.lean#L598-L664), GitHub, a88de8f (2026).

[11] K. Hietala, R. Rand, S.-H. Hung, X. Wu, and M. Hicks, A verified optimizer for quantum circuits, [Proc. ACM Program. Lang. **5**, POPL, 37 (2021)](https://doi.org/10.1145/3434318).

[12] SQIR Developers, [SQIR, VOQC/Main.v](https://github.com/inQWIRE/SQIR/blob/134fb942265091baa3e3972f78f72da41827351f/VOQC/Main.v#L599-L624), GitHub, 134fb94 (accessed 15 December 2026).

[13] B. Joshi, Z. D. Tagba, Z. X. Chong, and L. Li, Verification and evaluation of a comprehensive quantum simulation compiler, [arXiv:2611.28388v1](https://arxiv.org/abs/2611.28388v1) (2026).

[14] Qafny, [QBlue, QBlueLCU_IntegratedErrorTheorems.v](https://github.com/qafny/particleSystem/blob/b6775ea1592e2c8db9c705cc591f3ab170be38c9/coq/QBlueLCU_IntegratedErrorTheorems.v#L198-L257), GitHub, b6775ea (2026).

[15] R. Deng, Z. Ji, J. Zhang, and L. Zhou, FVQKD: A formal verification of quantum key distribution security in Rocq, [arXiv:2610.30645v2](https://arxiv.org/abs/2610.30645v2) (2026).

[16] P. Gokhale, O. Angiuli, Y. Ding, K. Gui, T. Tomesh, M. Suchara, M. Martonosi, and F. T. Chong, O(N³) measurement cost for variational quantum eigensolver on molecular Hamiltonians, [IEEE Trans. Quantum Eng. **1**, 3102324 (2020)](https://doi.org/10.1109/TQE.2020.3035814).

[17] T.-C. Yen, A. Ganeshram, and A. F. Izmaylov, Deterministic improvements of quantum measurements with grouping of compatible operators, non-local transformations, and covariance estimates, [npj Quantum Inf. **9**, 14 (2023)](https://doi.org/10.1038/s41534-023-00683-y).
