# Classical Simulation of a 104-Qubit Protocol: Testing Magic-State Cultivation on JUPITER

<p class="dek">A failed attempt costs time. A measured qubit can free up memory. Both matter when simulating the preparation of a magic state.</p>

<p class="kicker">TECH REVIEW · 20 October 2026 · Quantum error correction and high-performance computing</p>

<figure class="hero"><img src="hero-v2.webp" alt="Three aligned paper lattices show a vermilion fold, a bright empty bay, and a new fold in the same place across time, with a fine graphite record continuing beside them."><figcaption>Translucent paper layers represent successive times; the vermilion folds and intervening vacancy symbolize storage being released after measurement and reused later. Fine dotted traces stand for retained classical measurement records. AI-generated conceptual illustration, not an exact circuit, qubit count, or simulation data.</figcaption></figure>

## 1. What survives a check

Suppose a quantum computer prepares a state for a gate, only to detect a fault at the last check. It discards the state and starts again. The time spent on that failed attempt still counts toward the cost of delivering one usable state.

In a classical simulation of the same process, a check can free up space. Once the simulator measures an auxiliary qubit, later operations may need only the outcome. The simulator can keep that classical record and reuse the storage for another qubit.

These demands on time and memory meet in a classical simulation of magic-state cultivation announced on 19 October 2026. Researchers at NVIDIA and the Jülich Supercomputing Centre used 8,192 GH200 GPUs on JUPITER. The protocol spanned **104 physical qubit locations**. The index of a complex amplitude in the distributed state vector was **45 bits** wide. [1,2,3]

## 2. From logical memory to computation: the role of magic states

Once a logical qubit can hold information reliably, the next task is to transform it. Conjugating a Pauli operator by a Clifford gate gives another member of the Pauli group, possibly with a change of sign. For stabilizer inputs, Clifford gates, Pauli measurements and stochastic Pauli noise, a classical simulator can efficiently track the operators that specify the state. [4]

One way to extend this set to universal quantum computation is to add the T gate. We follow the cultivation paper in defining the resource state by applying T to an equal superposition. [5]

$$
T=\operatorname{diag}(1,e^{i\pi/4}),\qquad
|T\rangle=T|+\rangle=
\frac{|0\rangle+e^{i\pi/4}|1\rangle}{\sqrt{2}}.
$$

With a supply of these nonstabilizer states, a computer can implement a logical T gate using Clifford operations, a measurement and a correction chosen from the outcome. Each such gate consumes a resource called a magic state. The next T gate needs a fresh one. [4,5]

Conventional distillation processes several imperfect states together to obtain a better one. In **cultivation**, Gidney, Shutty and Jones start with one state in a small error-correcting code, check it repeatedly and extend its protection. A failed check can end the attempt. [4,5,6]

A magic-state factory prepares these states on demand. Fidelity measures how close an accepted state is to the target. The acceptance rate is the fraction of attempts that deliver a state. If attempts are independent, each with success probability \(A\) and fixed cost \(C_{\rm trial}\), the mean number of attempts and cost per accepted state are

$$
\mathbb{E}[N_{\rm attempts}]=\frac1A,\qquad
C_{\rm accepted}=\frac{C_{\rm trial}}A.
$$

Halve the acceptance rate and the mean cost doubles in this model. In practice, stopping at the first check can cost much less than failing at the last. A factory that prepares states in parallel must also account for resets and time spent waiting in a buffer.

## 3. Watching faults spread in a small code

The circuit simulated on JUPITER starts in a distance-3 color code. A single fault can spread to several data qubits, making recovery difficult. Auxiliary measurements called flags warn of potentially harmful propagation. The circuit then grows into a distance-7 hybrid of a color code and a surface code, runs further rounds of error correction and ends with readout. The 104 locations include both data and auxiliary qubits used over that sequence. [1]

<figure><img src="cultivation_flow_en.svg" alt="Stages from a distance-3 color code through flag checks to a distance-7 hybrid code, correction and readout"><figcaption>An original conceptual diagram based on the public technical account, rather than a gate-by-gate circuit reproduction. Postselection incurs discard and retry costs. Subsequent use of the resource in a logical T operation is general application context, not an application algorithm executed in this announcement. [1,5]</figcaption></figure>

Code distance counts the fewest physical qubits on which a Pauli operator can act to change the logical state without detection. A circuit fault can affect several qubits. How many faults it takes to evade the checks therefore depends on gate order and on what the circuit measures. [7]

## 4. Why coherent phase errors and leakage differ

Small phase rotations in the same direction add angle by angle. Two Z flips, in contrast, undo each other. For random Z flips, what matters at the end is whether the number of flips was odd.

Prepare \(|+\rangle\), apply \(R_z(\theta)=e^{-i\theta Z/2}\) a total of \(r\) times, then measure X. In a second model, let a Z flip occur independently at each step. There is no intervening error correction. Set the flip probability to \(p=\sin^2(\theta/2)\) so that **the probability of measuring X = −1 after one step** is the same in both models. After several steps the two probabilities become

$$
P_{-}^{\rm coherent}=\sin^2\!\left(\frac{r\theta}{2}\right),\qquad
P_{-}^{\rm stochastic}=\frac{1-(1-2p)^r}{2}.
$$

For \(\theta=0.01\) radians and \(r=20\) steps, the probabilities are **0.997%** for coherent rotations and **0.0500%** for stochastic flips. The same one-step statistic has grown into a roughly twentyfold difference in this single-qubit example.

Leakage presents a different problem. If a physical element occupies a third level outside the two computational levels, an additional component is needed. As a pure-state illustration,

$$
|\psi\rangle=a|0\rangle+b|1\rangle+c|2\rangle,
\qquad |a|^2+|b|^2+|c|^2=1.
$$

The probability of remaining in the computational subspace is \(1-|c|^2\). Amplitude in the third level can change how the system responds to the next gate or measurement. The team modeled leakage by allowing a third level at selected sites and also included coherent phase errors. The technical account gives no numerical strengths for these noise sources. [1]

<figure><img src="noise_channels_en.svg" alt="Phase evolution within two computational levels contrasted with leakage into a third level"><figcaption>An educational schematic distinguishing phase error from leakage. The arrows and level coupling are generic examples, not the campaign's actual noise channel, rates or measured data.</figcaption></figure>

## 5. A circuit with 104 locations and 45-bit addresses

A state vector for an arbitrary pure state of n qubits contains \(2^n\) complex amplitudes. With all 104 qubits represented this way at once, even the address of an amplitude would take 104 bits. An address here means an index in the state vector, rather than a byte address in GPU memory. [1,8]

Follow the circuit through time. An auxiliary qubit in the first check and another in the last check can occupy different physical sites yet use the same storage if their lifetimes do not overlap. The researchers reordered operations to reduce the state that had to be kept in memory at any one time, preserving dependencies and measurement statistics. [1]

Sites that allow leakage call for another step. Five three-level systems, or qutrits, have \(3^5=243\) basis states. Allocating two bits to each qutrit takes ten bits. Read their five labels as the digits of a single base-three number and the whole group fits in eight bits. [1]

$$
j=\sum_{k=0}^{4}3^k\ell_k,\quad \ell_k\in\{0,1,2\},
\qquad 0\le j\le242,\quad
\lceil\log_2 243\rceil=8.
$$

Of the 256 addresses, 0 through 242 are used and 13 remain empty. Every valid amplitude has a place. The example explains the packing rule. The technical account does not give a breakdown of the 45 bits between two- and three-level systems. [1]

<figure><img src="memory_register_en.svg" alt="104 physical locations connected through measurement and storage reuse to a 45-bit encoded register and 512 TiB memory"><figcaption>An original explanation of physical locations versus simultaneously stored register size. Memory values are calculated for a complex128 state vector; they are not measurements of total job memory or runtime. Five qutrits packed into eight bits is the published encoding example. [1]</figcaption></figure>

## 6. What 512 TiB tells us

Let n now denote the number of bits in an encoded address. With complex128 storage at sixteen bytes per amplitude, state-vector memory is \(M(n)=16\times2^n\) bytes. The following values are independently calculated from that expression. TiB and PiB mean \(2^{40}\) and \(2^{50}\) bytes.

| Encoded register | State-vector memory only | Interpretation |
|---|---:|---|
| 40 bits | 16 TiB | 1/32 of the 45-bit case |
| 45 bits | 512 TiB | Configuration reported for JUPITER |
| 46 bits | 1 PiB | One additional bit doubles memory |
| 50 bits | 16 PiB | 32 times the 45-bit case |

With 45 address bits the vector holds \(2^{45}\) amplitudes, about 35.2 trillion. Split 512 TiB evenly across 8,192 GPUs and each stores **64 GiB**. One more address bit would raise that to 128 GiB per GPU for the same GPU count. These figures cover the state vector alone. The job also needs communication buffers and workspace, and the placement of operations affects the time spent exchanging amplitudes between GPUs. [1]

Could an approximate representation save more memory? The team used cuBLASMp and cuSOLVERMp to factor the state across selected partitions and study how much information a smaller representation could retain. **The reference simulation continued from the original state.** [1,9,10]

## 7. What does another check buy?

NVIDIA’s press release describes a 90% reduction in physical qubits. The original cultivation study measures cost in **qubit-rounds**, adding up the number of qubits used in each round. Keeping the same qubits busy for twice as many rounds doubles that cost. The release gives too little information to infer a qubit saving at a fixed target error rate and output rate with retries included. [2,5]

Chan and colleagues isolated the trade-off in a separate simulation. They followed cultivation in a distance-5 code until just before escape, the transfer to a larger code. With circuit-level depolarizing noise at \(p=10^{-3}\), adding Z flags **reduced the logical error rate among accepted trials by a factor of 4.9 and raised the mean number of attempts per accepted output to 1.36 times the original value.** [7]

Rosenfeld and colleagues prepared and measured states on Willow, a superconducting quantum processor. Cultivation reduced infidelity by about a factor of 40 relative to the freshly injected state. After filtering out detection events during preparation and verification, the team retained about 8% of attempts and reported **a fidelity of at least 0.9999(1)**. The verification step also removes data, so that 8% cannot be used directly as a factory acceptance rate. [11,12]

## 8. Where two simulations agreed

The figure of about \(10^{-13}\) in the technical account measures agreement between **two predictions of measurement probabilities**. At the NVIDIA Accelerated Quantum Research Center (NVAQC), the team simulated small packed circuits with a state vector and independently with a tensor network. The predictions agreed to that level when the team tightened the tensor-network truncation threshold. This comparison leaves the logical error rate of the 104-location protocol undetermined. [1]

One paragraph in the technical account gives a GPU count of 8,912. We use 8,192, the count shared by the introduction, the memory calculation and the official release. [1,2]

The public accounts give no wall time, GPU-hours, sample count, acceptance rate, logical error rate or uncertainty intervals in the full run. [1,2] I would especially like to see the same circuit run with and without flags at several noise strengths. Alongside the error rate of accepted states, I would record how far each rejected attempt got. That would reveal the cost of the extra checks.

## 9. When a chemistry calculation waits for its next T gate

Imagine a quantum algorithm for a molecular energy that needs few T gates for a while and then many in quick succession. A factory might meet average demand yet run out of buffered states during the burst. The computation then waits for the next state to pass its checks. Relaxing the checks to speed up supply could push the computation over its failure budget.

For a chemistry or materials calculation, I would ask **when the T gates are needed** as well as how many there are. Set that schedule alongside the yield, output error and retry times from a cultivation simulation calibrated to the device’s phase errors and leakage. One could then decide where to add checks and how many factories to run in parallel. JUPITER shows how to begin testing the preparation circuit needed for that decision.

This review grew out of the [20 October 2026 Daily Quantum Brief](https://infant83.io/AI_Tech_Review/archive/files/2026-10-20-daily-quantum-brief.pdf). [Browse the archive](https://infant83.io/AI_Tech_Review/archive/en/).

## References

1. A. Holmes, B. Kloss, N. Pancotti, and K. Svore, [Advancing Fault-Tolerant Quantum Computing with GPU-Accelerated Simulation](https://nvidia.github.io/cuda-quantum/blogs/blog/2026/10/19/jupiter-magic-state-simulation/), NVIDIA Quantum (2026).
2. NVIDIA, [NVIDIA Runs Record Simulation of Fault-Tolerant Quantum Computing at Jülich Supercomputing Centre](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Runs-Record-Simulation-of-Fault-Tolerant-Quantum-Computing-at-Jlich-Supercomputing-Centre/default.aspx) (2026).
3. Jülich Supercomputing Centre, [JUPITER](https://www.fz-juelich.de/en/jsc/systems/supercomputers/jupiter) (accessed 18 December 2026).
4. S. Bravyi and A. Kitaev, Universal quantum computation with ideal Clifford gates and noisy ancillas, [Phys. Rev. A **71**, 022316 (2005)](https://doi.org/10.1103/PhysRevA.71.022316).
5. C. Gidney, N. Shutty, and C. Jones, Magic state cultivation: growing T states as cheap as CNOT gates, [arXiv:2409.17595v1](https://arxiv.org/abs/2409.17595v1) (2024).
6. C. Gidney, C. Jones, and N. Shutty, Data for “Magic state cultivation: growing T states as cheap as CNOT gates”, [Zenodo, v1 (2024)](https://doi.org/10.5281/zenodo.13777072).
7. T. Chan, A. Strikis, Z. Sun, and Z. Cai, Diagnosing and restoring the degraded fault distance of magic state cultivation, [arXiv:2609.17706v3](https://arxiv.org/abs/2609.17706v3) (2026).
8. NVIDIA, [cuStateVec: A High-Performance Library for State Vector Quantum Simulators](https://docs.nvidia.com/cuda/cuquantum/latest/custatevec/index.html) (accessed 18 December 2026).
9. NVIDIA, [cuBLASMp: A High-Performance CUDA Library for Distributed Dense Linear Algebra](https://docs.nvidia.com/cuda/cublasmp/index.html) (accessed 18 December 2026).
10. NVIDIA, [cuSOLVERMp](https://docs.nvidia.com/cuda/cusolvermp/) (accessed 18 December 2026).
11. E. Rosenfeld *et al.*, Magic state cultivation on a superconducting quantum processor, [Science **394**, 1007 (2026)](https://doi.org/10.1126/science.aee7961).
12. E. Rosenfeld and C. Gidney, [Bringing the magic: Google breaks open a bottleneck in quantum computing](https://blog.google/innovation-and-ai/models-and-research/quantum-computing/magic-state-cultivation-quantum-computing/), Google (2026).
