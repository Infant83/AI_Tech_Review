# Quantum dynamics tailored to observables and Hamiltonian scales

<p class="dek">To predict the final Z expectation more accurately, should we sample more Z rotations? A one-qubit example shows how the order of rotations and the probabilities of choosing them affect different errors.</p>

<p class="kicker">TECH REVIEW · 26 October 2026 · Quantum dynamics · Hamiltonian simulation · Computational science</p>

<figure class="hero"><img src="hero.webp" alt="A broad green arc and small ochre slivers on the left of ivory paper; on the right, fine traces are viewed through a narrow tilted aperture."><figcaption>A broad arc with small slivers evokes unequal Hamiltonian terms; an oriented aperture evokes a target observable. The two design choices are shown side by side in an AI-generated conceptual illustration, not an actual circuit or calculation result.</figcaption></figure>

Suppose we draw 200 random circuits to estimate how many electrons remain in one orbital. Now we want the occupation of a second orbital. Can we keep the circuits and just change what we measure at the end?

Reusing the circuits would save work. The catch is that a sampling rule tailored to the first observable can leave a bias in the second **that persists no matter how many more circuits we draw**. We can calculate the size of that bias for two observables, Z and X, on a single qubit.

Two October 2026 preprints examine choices we make when building a circuit. In StateDRIFT, Coyle and colleagues use the initial state and the target observable to decide how often to sample each rotation [1]. Piñeiro Moreno and colleagues use the norms of the Hamiltonian terms to decide how to arrange the rotations and divide up their durations [2]. Let us start by splitting the largest rotation between the two ends of a step.

## Where do we measure the error?

A Hamiltonian H fixes the evolution of a state over a time T. In units with ħ=1, the exact propagator is U(T)=exp(−iHT). Suppose a circuit implements an approximation Ũ.

If the circuit must work for every normalized input, we can ask for the greatest distance between the two output vectors. This gives the operator 2-norm error ‖U−Ũ‖. For a single initial state |ψ₀⟩, we may only need the output distance for that state. Specifying an observable O, such as the occupation of an orbital, narrows the target further to the expectation value

$$
f(T)=\langle\psi_0|U^{\dagger}(T)\,O\,U(T)|\psi_0\rangle.
$$

A small distance between output vectors bounds the difference in their predictions for O. Agreement on one occupation tells us less. Changing just the relative phase of the two amplitudes of a qubit, for example, leaves the Z expectation unchanged but can alter the X expectation.

## Why place half of the large term at each end?

Consider H=H₀+α(H₁+H₂), where the three operators H₀, H₁ and H₂ have comparable norms and |α| is small. Divide T into N steps of duration δ=T/N. The Lie product L applies the three rotations in sequence. The Partial–Strang product P divides the H₀ rotation into two equal parts [2].

$$
\begin{aligned}
L(\delta)&=e^{-iH_0\delta}e^{-i\alpha H_1\delta}e^{-i\alpha H_2\delta},\\
P(\delta)&=e^{-iH_0\delta/2}e^{-i\alpha H_1\delta}e^{-i\alpha H_2\delta}e^{-iH_0\delta/2}.
\end{aligned}
$$

The rightmost factor acts first. Placing the H₀ rotation first or last gives opposite signs for the leading error due to its ordering relative to the smaller rotations. In P, the two half steps cancel this term of order αδ². The middle two rotations still occur in just one order. If H₁ and H₂ do not commute, an error of order α²δ² remains.

This makes P a **first-order formula** in general. A full Strang step, symmetric through the middle as well, is second order. P also retains an error term linear in α. With constants C₁ and C₂ set by the operators, the following bounds show how the two contributions accumulate over N steps. Appendix B of the preprint examines where they cross over [2].

$$
\begin{aligned}
\|U(\delta)-P(\delta)\|&\le C_1\alpha^2\delta^2+C_2|\alpha|\delta^3+\cdots,\\
\|U(T)-P(\delta)^N\|&\le C_1\alpha^2T^2/N+C_2|\alpha|T^3/N^2+\cdots.
\end{aligned}
$$

At fixed α, doubling N halves the first contribution and quarters the second. At fixed N, halving |α| quarters the first and halves the second. Making the small terms smaller can therefore leave the contribution linear in |α| in control of the error.

Piñeiro Moreno and colleagues used double factorization for five molecular Hamiltonians in the STO-3G basis and split the dominant one-body term between the ends of each step. For each molecule they generated ten initial states by applying Haar-random orbital rotations to the Hartree–Fock determinant. At T=1 atomic unit and N=100, Partial–Strang reduced the **mean output-state ℓ₂ error** by a factor of 4.5 to 8 relative to the Lie formula [2]. This is the second of our three measures. The number of native gates needed for each rotation depends on the implementation.

## What does one extra exponential buy?

For one qubit we can count the extra rotations directly. The original calculation used NumPy 2.0.2 to compare exact 2×2 evolution with four approximations for H=Z+0.2X+0.2Y at T=1 [3, 4]. Here X, Y and Z are Pauli matrices and the initial state is cos(1.05/2)|0⟩+exp(0.38i)sin(1.05/2)|1⟩. The last row uses λ=1/2−√3/6 in Eq. (22) of the preprint to cancel the leading error term linear in α [2].

| Formula | State ℓ₂ error at N=16 | Exponentials after merging adjacent identical terms |
|---|---:|---:|
| First-order Lie | 0.01485170 | 48 |
| First-order Partial–Strang | 0.00238632 | 49 |
| Fully symmetric second-order Strang | 0.00017549 | 65 |
| Second-order λ formula | 0.00001408 | 129 |

<figure><picture><source media="screen and (max-width: 640px)" srcset="product_formula_comparison_mobile_en.svg"><img src="product_formula_comparison_en.svg" alt="An independent teaching calculation separates state-propagation error versus step count from propagator error versus the relative norm scale"></picture><figcaption>Figure 1. The first panel varies the step count N at α=0.2 and plots the output-state distance. The second varies α at N=64 and plots the operator 2-norm error. Both calculations use T=1 [4].</figcaption></figure>

Joining 16 copies of P brings the last H₀ half step of each copy next to the first half step of the next. Merging these pairs takes the count from 64 exponentials to 49. Just one more exponential than the Lie formula cuts the state error by a factor of about six here. Yet both log–log slopes are close to −1 from N=32 to 256. **Methods of the same order can have quite different errors.** The two second-order methods have slopes near −2 and require more rotations at a given N.

The original article called the agreement between the state distance and the operator error a coincidence. It follows from the rotations. Since X, Y and Z are traceless, the exact evolution and all four approximations here are 2×2 unitaries with determinant one. The relative rotation U†Ũ has eigenvalues exp(±iθ). Both eigendirections give the same squared output distance, 2−2cos θ, so every normalized input attains the maximum. Larger systems can have several distinct pairs of eigenphases.

## What changes when we draw rotations at random?

Now draw just one of Z, X and Y at each step. For a general Hamiltonian H=ΣⱼcⱼPⱼ with Pauli strings Pⱼ, standard qDRIFT draws term j with probability qⱼ proportional to |cⱼ|. It then applies exp(−icⱼδPⱼ/qⱼ). For a fixed term, halving its probability doubles the magnitude of its rotation angle when selected. This preserves the correct first-order term in the average short-time expansion [1].

Higher orders still depend on the probabilities. StateDRIFT uses commutators to estimate how the observable responds to rotations in the initial state. To retain terms that may grow in importance later, the authors mix a portion of the coefficient-based distribution back in [1].

Draw M independent circuits and average their exact expectation values. The **mean squared error (MSE) of the average is bias²+V/M**. Bias is the ensemble mean minus the exact target value. V measures how much the expectation varies from circuit to circuit. Drawing more circuits reduces only V/M. On hardware, estimating each expectation from a finite number of measurement shots introduces additional noise.

## Can we reuse a distribution tuned for Z to estimate X?

Return to our qubit and its initial state, now with T=0.4 and N=4. For each of three distributions we calculated the expected error of an average over 200 independent circuits. To find the two tailored distributions, we evaluated the MSE against the known exact evolution, keeping each probability at or above 20% of its baseline value. The table rounds probabilities to six decimal places. This teaching example relies on knowing the answer. The search carries no guarantee of global optimality and does not implement the StateDRIFT allocation rule [4].

| Sampling distribution q(Z,X,Y) | MSE of the Z expectation | MSE of the X expectation |
|---|---:|---:|
| Coefficient-based (0.714286, 0.142857, 0.142857) | 0.00151577 | 0.00127419 |
| Z-targeted search (0.315497, 0.354291, 0.330211) | 0.00078901 | 0.00464612 |
| X-targeted search (0.776217, 0.041251, 0.182531) | 0.00485711 | 0.00084950 |

<figure><picture><source media="screen and (max-width: 640px)" srcset="observable_sampling_comparison_mobile_en.svg"><img src="observable_sampling_comparison_en.svg" alt="Bias squared and trajectory variance show an improvement for the targeted observable and a penalty for the other observable"></picture><figcaption>Figure 2. For each distribution, the two contributions to the MSE of Z and X are shown on the same linear scale. The plot uses M=200. Increasing M reduces V/M while the squared bias stays fixed [4].</figcaption></figure>

In the distribution that improved the Z estimate, the probability of choosing a Z rotation actually fell from 0.714 to 0.315. Measuring Z and rotating about Z play different roles. A final rotation about Z leaves the Z component unchanged. An earlier one can affect the final Z component through subsequent X and Y rotations.

Now try the same distribution for X. The exact expectation is about 0.42849, but the ensemble mean is 0.36803. Squaring the difference gives about **0.003655**. That squared bias alone exceeds the entire MSE of 0.00127419 for 200 draws from the baseline distribution. At this depth and with this sampling rule, no number of additional circuits can close the gap [4].

Four steps allow 3⁴=81 paths. The original calculation obtained the mean by iterating the density-matrix channel 𝓔(ρ)=ΣⱼqⱼUⱼρUⱼ†. For the second moment, two copies shared the same choice of rotation at every step. Independent choices would give the square of the mean instead of the mean of the square. The original enumeration checked the 27 paths at three steps. A separate Bloch-sphere rotation calculation checked the four-step results to within 1.06×10⁻¹⁵. For this revision we summed all 81 four-step paths for each distribution to verify the table.

## What do 983 gates represent?

For a molecule whose exact evolution is unknown, we need a way to choose probabilities without the answer. In their molecular tests, Coyle and colleagues minimized the magnitude of the bias estimated through fourth order in the time step. They capped the estimated variance at 105% of the standard qDRIFT value. For water at T=1 atomic unit, the omitted terms mattered even when the retained terms canceled. The authors shortened the evolution time for water to 0.5 atomic units in Fig. 6 [1].

For BeH₂, the team prepared a state at the equilibrium bond length of 1.330 Å and evolved it under the Hamiltonian for a stretched geometry of 2.660 Å for T=1 atomic unit. The 14-qubit model used the STO-3G basis and the Jordan–Wigner transformation. The team tracked the change in the sum of spin-orbital occupations weighted by their indices [1].

At each depth they sampled 5,000 paths. They chose the first depth at which the absolute estimated bias plus two standard errors fell below half the magnitude of the occupation change and stayed below it at every deeper point tested. At the selected depths, the **expected number of two-qubit gates for time evolution along one path** was 11,201 for standard qDRIFT and 983 for StateDRIFT [1].

The benchmark used separate Hartree–Fock orbitals for the two geometries without aligning them. Interpreting the result as electron motion during bond stretching would require a consistent mapping of orbitals and observables. Assessing the full cost also requires accounting for the work of estimating initial-state information and the effect of those estimates on the sampling probabilities.

## A flat band can hide large rotations

Can we tell which terms are small just by looking at the bands? In the two-orbital model H(k)=A[cos(k)Z+sin(k)X], the energies are ±A for every k. Each band has zero width. Yet at k=π/4 the two terms both have norm |A|/√2 and the norm of their commutator is A². The rotation axis varies with k even though the energies stay fixed [4].

<figure><picture><source media="screen and (max-width: 640px)" srcset="flat_band_norm_counterexample_mobile_en.svg"><img src="flat_band_norm_counterexample_en.svg" alt="A teaching counterexample compares flat energy bands with varying Hamiltonian components"></picture><figcaption>Figure 3. Energies and Hamiltonian components of the two-orbital model. The orange and teal curves in the second panel show A cos(k) and A sin(k). Their combined vector has constant length even as the components change [4].</figcaption></figure>

For flat-band dynamics, I would start by asking which orbital occupation we want to read and at what time. Then we can split the projected Hamiltonian into the terms we can implement and examine their norms and commutators. If we plan to reuse circuits designed for one orbital to study another, we need to check the bias that will remain for each orbital even after many more draws.

## References and reproducible material

1. B. Coyle, J. H. Fetherolf, A. Márquez Romero, S. Scali, G. Buonaiuto, and J. Kirsopp, Problem-aware sampling for bias and variance reduction in randomised Hamiltonian simulation, [arXiv:2610.31515v1](https://arxiv.org/abs/2610.31515v1).
2. C. A. Piñeiro Moreno, P. Krause, and A. Bande, Norm-aware product formulas for Hamiltonian simulations, [arXiv:2610.31070v1](https://arxiv.org/abs/2610.31070v1).
3. C. R. Harris *et al.*, [Array programming with NumPy](https://doi.org/10.1038/s41586-020-2649-2), Nature **585**, 357 (2020); NumPy, [NumPy 2.0.2 release (Aug 26, 2024)](https://github.com/numpy/numpy/releases/tag/v2.0.2) (2024).
4. AI Tech Review, AI_Tech_Review, GitHub (2026), commit [97f86f5](https://github.com/Infant83/AI_Tech_Review/tree/97f86f51d417ff369f189e09c1257e09fa36d6ac/2026-10-26_flat-bands-and-targeted-dynamics/artifacts).
