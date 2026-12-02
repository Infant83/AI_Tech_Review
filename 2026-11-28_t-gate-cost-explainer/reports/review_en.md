# Why Quantum Computers Try to Use Fewer T Gates

From a 45-degree phase shift to the cost of quantum chemistry

Designing a quantum computer to calculate a molecule's energy leads researchers to count a seemingly modest operation with great care: the T gate. Alongside the number of qubits, they ask how many T gates a calculation needs. The recent ELOTE study explored ways to reduce that count with an AI coding agent. To understand why this matters, we first need to see what a T gate does to a quantum state.

A qubit has probabilities of yielding 0 and 1 when measured, and a relative phase between those two components. Just as the phase difference between two waves determines how they reinforce or cancel one another, the components of a quantum state interfere differently depending on the operations that follow.

A T gate leaves the 0 component unchanged and shifts the phase of the 1 component by 45 degrees. Applied to a state with equal component magnitudes, it acts as follows:

(|0⟩ + |1⟩)/√2 → (|0⟩ + e^(iπ/4)|1⟩)/√2

Here |0⟩ and |1⟩ are the states corresponding to measurement outcomes 0 and 1. The factor e^(iπ/4) rotates the direction of a complex amplitude by 45 degrees. Its magnitude is 1, so an immediate measurement still gives 0 and 1 with equal, 50% probabilities. The changed relative phase affects subsequent operations. [Definition of the T gate](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.TGate)

For example, start with a qubit in 0 and apply H to create a superposition with equal component magnitudes. H, the Hadamard gate, forms new amplitudes by adding and subtracting the original ones. Apply T, then H again: the probabilities are now about 85.4% for 0 and 14.6% for 1. Leaving out T and applying H twice returns the qubit to 0. When the final H combines the amplitudes, the phase difference introduced by T changes the result.

In the figure, generalizing the middle phase shift to φ gives the probability P(0)=[1+cosφ]/2. Substituting the T gate's φ=45 degrees gives the probabilities above. The arrows inside the circle represent the relative phase of the two amplitudes in the complex plane. This is an ideal one-qubit educational calculation, checked by comparing sequential gate-matrix multiplication on a state vector with the analytic formula.

This small phase shift also changes the range of operations available to a quantum computer. H, the 90-degree phase gate S, and CNOT, which couples two qubits, are examples of Clifford gates. Circuits restricted to qubits initialized in 0, these gates and 0/1 measurements can create entanglement while remaining efficiently simulable on a classical computer. T is a non-Clifford operation, outside that set. Adding T to the Clifford gates gives the Clifford+T set, which can approximate any quantum unitary to a specified accuracy. [Gottesman's account of stabilizer operations](https://arxiv.org/abs/quant-ph/9807006)

The implementation cost of this small rotation depends on error correction. Consider a protected logical qubit. Its information is distributed across several physical qubits, and that protection must be maintained during computation. Widely studied designs, including the surface code, implement T operations by supplying specially prepared auxiliary quantum states.

These auxiliaries are called magic states. The state (|0⟩+e^(iπ/4)|1⟩)/√2, obtained above by applying T to an equal superposition, is one example. Auxiliary states must be prepared to sufficient quality; distillation uses several imperfect states to obtain a more accurate one. Coupling such a state to a logical qubit, followed by measurements and corrections, implements the desired T operation. Behind a single gate symbol lie auxiliary qubits, preparation and checking procedures. [Magic states and universal quantum computation](https://doi.org/10.1103/PhysRevA.71.022316)

Reducing the T count can therefore ease the burden of preparing and supplying these states. Estimating actual runtime also requires considering how many T operations can run in parallel, how quickly auxiliary states can be supplied, and the target logical error rate.

Quantum chemistry amplifies this cost because its calculations require rotations through many different angles. One approach to finding a molecule's energy implements time evolution under its Hamiltonian, the operator describing the electrons' energies and interactions. An energy eigenstate acquires a phase at a rate proportional to its energy. Quantum phase estimation (QPE) prepares an auxiliary qubit in superposition and applies controlled time evolution only to its 1 component. Energy information then appears as a relative phase between the auxiliary qubit's 0 and 1 components, allowing interference to be used to estimate the energy.

A Trotter product formula approximates this time evolution as a sequence of small rotations. Each angle depends on the interaction strength and the time step. If the circuit requires a rotation of 13.7 degrees, a combination of Clifford+T gates must approximate it to the chosen accuracy. Eight repetitions of T about the same axis return to the identity, but combining T with operations such as H that change the axis produces a much wider range of rotations. Approximating a general rotation more precisely usually requires more T gates. [Clifford+T synthesis of rotations](https://arxiv.org/abs/1403.2975v3)

ELOTE's question now becomes concrete: how precisely must each rotation be implemented to obtain the final energy at the required accuracy? Excess precision spends T gates. Allowing too much error, however, changes the energy we set out to calculate.

The ELOTE preprint by Mantilla Calderón and colleagues, released on November 24, 2026, fixes the input to the exact ground state and validates candidate circuits with classical computation. Its cost metric T₉₅ is an estimated logical T-gate count that includes QPE calls and repetitions, sufficient for at least a 95% probability of obtaining one or more energy estimates that meet the accuracy criterion. Initial-state preparation and the full error-corrected device require separate resource assessment.

The AI agent modified the circuit-generation code. It jointly explored combining terms that contribute to the same operation, changing the approximation to time evolution, and assigning different synthesis precisions to individual rotations. Across 115 molecular Hamiltonians with 4-16 qubits, the median reduction in T₉₅ was 85.35% relative to a corrected second-order product-formula baseline with uniform precision. Errors relative to each molecular model's reference energy remained within the chemical-accuracy criterion of about 1 kcal/mol, or 1.6 millihartree (mHa). A further 76 larger models with 18-22 qubits also passed the accuracy criterion. [The ELOTE paper](https://arxiv.org/html/2611.33509v1)

The question to take from this study is where a calculation needs its precision. An absolute molecular energy, the energy difference between two structures and a reaction energy require different error management. Defining that physical target and its validation criteria enables an agent to select valid circuits. Following the effort to save T gates shows how designing a quantum computer extends from building hardware to specifying the accuracy of the answer we need and constructing a calculation that delivers it.

References

[1] IBM Quantum, TGate, Qiskit API reference.
[2] D. Gottesman, The Heisenberg Representation of Quantum Computers, arXiv:quant-ph/9807006 (1998).
[3] S. Bravyi and A. Kitaev, Universal quantum computation with ideal Clifford gates and noisy ancillas, Phys. Rev. A 71, 022316 (2005).
[4] N. J. Ross and P. Selinger, Optimal ancilla-free Clifford+T approximation of z-rotations, Quantum Information and Computation 16, 901 (2016).
[5] L. Mantilla Calderón, J. F. Gonthier, A. Zook, K. Nakaji, T. L. Patti, and A. Aspuru-Guzik, Reducing T gates in product formulas with agent loops, arXiv:2611.33509v1 (2026).
