# Reading Energy Differences in Quantum Chemistry: Sparse References and Mixed Estimators

<p class="dek">How sparse references reduce energy-measurement costs — from projection geometry to the interpretation of Helios experiments</p>

<p class="kicker">TECH REVIEW · October 21, 2026 · Quantum chemistry · Quantum measurement · Scientific computing</p>

<figure class="hero"><img src="hero.webp" alt="A printmaking-inspired conceptual scene with a sparse reference plate and a finely textured residual plate placed against one larger target impression."><figcaption>A sparse reference plate and a separate residual plate are compared with one target impression, symbolizing energy estimation from the target state's overlaps with reference and residual states. This AI-generated conceptual illustration depicts no molecule, measurement apparatus or quantitative data; it does not imply that two shots suffice.</figcaption></figure>

## Can we measure the energy just once at each geometry?

When a photoexcited ruthenium complex changes shape, its electronic charge can redistribute. Which geometry has the lower energy? Suppose a quantum processor can prepare precisely the electronic state we want at each geometry.

An energy eigenstate has a definite energy. Why would it take thousands of measurements to determine it? Consider what the processor actually returns. If we ask whether every bit is zero at the end of a circuit, one run gives a yes or a no. What enters the energy estimate is the **probability** of a yes.

Lenihan and colleagues chose a sparse reference state that a classical computer could handle and calculated its energy up front. To estimate the correction they measured the all-zero probability in each of two circuits. The team applied this correction at each geometry and subtracted the two energies. How accurately did Quantinuum Helios recover the difference? We use the first version of the preprint, submitted on 19 October 2026. [1]

We built the two-level model and exercises below to vary the assumptions of this method one at a time.

## 1. Chemistry asks for small differences between large energies

The authors extracted a molecular model, H₂DBB–Ru, from a Ru-functionalized hafnium metal–organic framework. Let R<sub>0</sub> denote the relaxed triplet geometry and R<sub>x</sub> the geometry associated with singlet oxygen activation. The quantity of interest is **the energy at R<sub>x</sub> minus the energy at R<sub>0</sub>**. It makes a large contribution to the activation energy. [1, §2.2]

The balance between metal-to-ligand charge transfer (MLCT) and metal-centered (MC) character shifts between the two geometries. Several electronic configurations matter. This **multireference character** makes the electronic state difficult to describe with a single Slater determinant.

An active space \((n_e,n_o)\) means that \(n_e\) electrons are correlated within \(n_o\) selected spatial orbitals. Thus \((10,10)\) means ten electrons in ten orbitals. In the representation used here, with two spin orbitals per spatial orbital, this corresponds to 20 data qubits. The paper's 50-qubit circuit does not result from enlarging that active space to 50 orbitals.

CASCI is a reference calculation that diagonalizes the Hamiltonian using all allowed electronic configurations within specified orbitals and an active space. It provides a rigorous comparison within that space, but is not the exact energy of the real molecule including correlation outside the active space, basis-set effects, the environment, and nuclear motion. This study uses \((6,6),(8,8),(10,10)\) active spaces to evaluate the method. [1]

In these successively larger spaces, CASCI gives energy differences of about −6.3, −6.3 and +0.1 mHa. The last step reverses the ordering. Even a device that reproduced CASCI exactly in one space would leave open whether the ordering persists in a larger one. [1, Table S6]

One mHa is \(10^{-3}E_h\), or approximately 27.2114 meV. The paper's target of 1.6 mHa is approximately 43.54 meV. As an educational example, consider a simple Arrhenius relation \(k\propto e^{-E_a/(k_BT)}\) with identical prefactors. At 300 K, changing the barrier by 1.6 mHa changes the rate by a factor of approximately 5.39. This is a **sensitivity example** calculated using NIST constants, not an actual reaction-rate model or therapeutic-efficacy calculation for the Ru system. [2]

> If we overestimate both energies by 5 mHa, subtraction cancels the error. What if one estimate is further off than the other?

## 2. Why repeatedly measure a state with a definite energy?

Write the electronic Hamiltonian, mapped onto qubits, as a sum of Pauli strings.

$$
H=\sum_j c_jP_j,\qquad E=\sum_jc_j\langle P_j\rangle.
$$

Here \(P_j\) is a tensor product of I, X, Y, and Z, and \(c_j\) is a coefficient with units of energy. Strings that cannot share a measurement basis require separate circuits and shots. A shot is one execution from state preparation through measurement. If fixed compatible groups \(H_g\) are sampled independently of one another,

$$
\operatorname{Var}(\widehat E)=\sum_g\frac{\operatorname{Var}_{\Psi}(H_g)}{N_g}.
$$

Covariances within each group are included in \(\operatorname{Var}(H_g)\). This expression does not instruct us to treat every Pauli measurement as an independent, single-string measurement.

For an exact energy eigenstate, \(\operatorname{Var}_{\Psi}(H)=0\). Yet the variance of each chosen measurement group need not vanish. Efficiently implementing a measurement in the Hamiltonian's eigenbasis is a different task from combining averages measured in several readily accessible Pauli bases. Quantum phase estimation is another way to read an energy, but requires longer coherent evolution and additional resources.

The method does not attempt to reconstruct the entire state. **First calculate what can be known classically, then measure only the quantities needed for the remaining energy correction.** This shift is the starting point of the mixed estimator.

## 3. Where does the Hamiltonian send the reference?

Let the normalized target state be \(\lvert\Psi\rangle\), and let \(\lvert\Phi\rangle\) be a sparse reference state that can be constructed classically. Sparse means that its set of selected electronic determinants, \(S_\Phi\), is small.

$$
\lvert\Phi\rangle=\sum_{x\in S_\Phi}a_x\lvert x\rangle,
\qquad \sum_x|a_x|^2=1.
$$

First calculate the reference energy. Then subtract from \(H\lvert\Phi\rangle\) the component parallel to the reference.

$$
E_\Phi=\langle\Phi|H|\Phi\rangle,\qquad
Q_\Phi=I-\lvert\Phi\rangle\langle\Phi\rvert,
$$

$$
\lvert R\rangle=Q_\Phi H\lvert\Phi\rangle,
\qquad r_\Phi=\sqrt{\langle R|R\rangle},
\qquad \lvert\Lambda\rangle=\frac{\lvert R\rangle}{r_\Phi}.
$$

The last definition applies only when \(r_\Phi>0\). Since \(\langle\Phi|\Lambda\rangle=0\), \(\Lambda\) is a normalized residual state orthogonal to the reference. The following is therefore an identity, not an approximation:

$$
\boxed{H\lvert\Phi\rangle
=E_\Phi\lvert\Phi\rangle+r_\Phi\lvert\Lambda\rangle.}
$$

The quantity \(r_\Phi\) is a magnitude with units of energy, not a probability. For Hermitian \(H\) and a normalized reference,

$$
r_\Phi^2=\langle\Phi|H^2|\Phi\rangle-E_\Phi^2.
$$

This is the energy variance in the reference state. If the reference is an eigenstate, the residual is zero. Its energy is already \(E_\Phi\), and there is no reason to define a separate \(\Lambda\). Conversely, a small residual alone does not establish proximity to the desired eigenstate: another, undesired eigenstate also has zero residual.

<figure><img src="projection_residual_en.svg" alt="The Hamiltonian acting on the reference is decomposed into a parallel reference component and an orthogonal residual, and both are compared with the target state."><figcaption>An educational diagram reconstructed directly from the relationships in equations (1)–(4) of the original paper. Orthogonality refers to the Hilbert-space inner product, not to molecular orientations or device wiring. The diagram is a conceptual cross-section showing the relationships for a real eigenstate; phases of complex states are addressed in the equations in the text. [1]</figcaption></figure>

Now multiply this identity on the left by \(\langle\Psi|\). Writing \(s=\langle\Psi|\Phi\rangle\ne0\) and \(h=\langle\Psi|\Lambda\rangle\), we obtain

$$
\boxed{E_{\rm ME}
=\frac{\langle\Psi|H|\Phi\rangle}{\langle\Psi|\Phi\rangle}
=E_\Phi+r_\Phi\frac hs.}
$$

If the target is an exact eigenstate, \(\langle\Psi|H=E\langle\Psi|\), so the numerator is \(E s\), and the ratio gives the exact eigenvalue. This algebraic exactness holds even when the reference is approximate. It requires a nonzero overlap, an exact target eigenstate, and exact classical constants and residual. We will examine an approximate target separately below. [1, §2.1]

> **Mixed estimator versus expectation value.** This expression differs from \(\langle\Psi|H|\Psi\rangle\). It is a “mixed” estimator because the numerator contains both the target and the reference. Replacing the mixed functional with the ordinary expectation value changes the later discussion of variational bounds.

### A sparse reference does not automatically make the residual cheap

The number of determinants in \(H\Phi\) can exceed that in the reference. If we truncate the residual to a smaller \(\widetilde\Lambda\) for preparation, the exact identity above also becomes approximate. For the signed estimator with \(E_\Phi,r_\Phi,s\) held fixed, the Cauchy–Schwarz inequality gives

$$
|\widetilde E_{\rm ME}-E_{\rm ME}|
\le\frac{r_\Phi}{|s|}\,\|\widetilde\Lambda-\Lambda\|
$$

This is a worst-case alignment bound of the same form as equation (5) in the paper. Residual-truncation error, approximate-target error, device noise, and chemical errors from outside the active space are distinct contributions. A small denominator overlap also amplifies truncation error. The experiment selects determinants using classically obtained CASCI information, so it should not be read as independently discovering a molecular solution inaccessible to classical calculation. [1, §2.3; S2]

## 4. When can we avoid measuring the full phase?

In general, \(h,s\) are complex. Knowing two absolute values does not determine the phase of their complex ratio. For an exact eigenstate, however, \(E-E_\Phi\) is real. Moreover, if the target is **the lowest eigenstate in the same invariant symmetry subspace as the reference**, the variational principle fixes the sign:

$$
E-E_\Phi=r_\Phi h/s\le0.
$$

With the sign fixed, the two probabilities measured by the circuits,

$$
p=|h|^2=p_\Lambda,\qquad q=|s|^2=p_\Phi
$$

give the magnitude of the correction.

$$
\boxed{E_{\rm ME}=E_\Phi-r_\Phi\sqrt{p/q},\qquad q>0.}
$$

An exact eigenstate makes the ratio real. Being lowest in the symmetry sector makes the correction nonpositive. An excited eigenstate may require a positive correction, and an approximate state can even give a complex ratio.

The paper's treatment of a chemically excited triplet does not contradict this condition. The calculations target the **lowest triplet state** within the selected active space. This is a symmetry-sector problem, distinct from the molecule's overall singlet ground state. Choosing electron numbers \((N_\alpha,N_\beta)=(4,2),(5,3),(6,4)\) fixes \(M_S=1\), but fixing \(M_S\) alone does not guarantee total spin \(S=1\). State construction, spin checks, and symmetry conditions must be considered together. The negative branch cannot simply be applied to any higher MLCT or MC root. [1, §2.2]

### The probability read by a compute–uncompute circuit

Here we consider two independent CU circuits. If \(U_\Psi\lvert0\rangle=\lvert\Psi\rangle\) and \(U_\Phi\lvert0\rangle=\lvert\Phi\rangle\), prepare the target, apply the inverse reference-preparation circuit, and measure whether all bits are zero.

$$
\Pr(0^n)=|\langle0|U_\Phi^\dagger U_\Psi|0\rangle|^2
=|\langle\Phi|\Psi\rangle|^2=q.
$$

Replacing the inverse reference circuit with the inverse residual circuit gives \(p\). Having two circuit types does not mean that two shots suffice. Each must be repeated to estimate its probability to the required precision. A complicated reference or residual also makes its inverse circuit expensive. The original paper additionally compares signed-overlap measurements, classical shadows, and flagged CU. Methods that handle both probabilities in a single circuit require their own covariance and circuit-cost calculations. [1, §2.4; S3–S4]

## 5. A two-level example to work out by hand

Let us set aside the real molecule for a moment. The following is **a verifiable educational model developed for this review**, not data from the original paper. Choose an energy gap \(\Delta=100\,{\rm mHa}\) and a reference angle \(\theta=30^\circ\).

$$
H=\begin{pmatrix}0&0\\0&\Delta\end{pmatrix},\quad
\lvert\Psi_0\rangle=\begin{pmatrix}1\\0\end{pmatrix},\quad
\lvert\Phi\rangle=\begin{pmatrix}\cos\theta\\\sin\theta\end{pmatrix}.
$$

Direct multiplication and subtraction of the parallel component give

$$
E_\Phi=\Delta\sin^2\theta,\quad
r_\Phi=\Delta\sin\theta\cos\theta,\quad
\lvert\Lambda\rangle=\begin{pmatrix}-\sin\theta\\\cos\theta\end{pmatrix}
$$

for \(0<\theta<\pi/2\) and \(\Delta>0\). Thus \(q=\cos^2\theta\) and \(p=\sin^2\theta\), so

$$
E_{\rm ME}=\Delta\sin^2\theta
-\Delta\sin\theta\cos\theta\sqrt{\frac{\sin^2\theta}{\cos^2\theta}}=0.
$$

| Quantity | Value in the educational example | Meaning |
|---|---:|---|
| Reference energy \(E_\Phi\) | 25 mHa | Energy obtained from the reference alone |
| Residual magnitude \(r_\Phi\) | 43.301270 mHa | Residual norm with units of energy |
| Reference probability \(q\) | 0.75 | Squared target–reference overlap |
| Residual probability \(p\) | 0.25 | Squared target–residual overlap |
| Correction \(-r_\Phi\sqrt{p/q}\) | −25 mHa | Correction using the sign condition |
| Mixed estimator | 0 mHa | Exact target eigenvalue |

<figure><img src="two_level_model_en.svg" alt="A reference at 30 degrees is projected in a two-level system with energies 0 and 100 mHa, yielding a 25 mHa reference energy and a negative correction."><figcaption>A two-level educational model developed for this review. Δ=100 mHa and θ=30° are illustrative choices, not parameters or observations for the Ru molecule or Helios. The matrix products, probabilities, and variance in the text were checked against independent numerical calculations.</figcaption></figure>

<!-- TWO_LEVEL_EXPLORER -->

In this example, \(p+q=1\). In a general Hilbert space, the target can have components outside the plane spanned by \(\Phi,\Lambda\), giving \(p+q\le1\); equality cannot be assumed. If equality is already known in this restricted model, one probability could be inferred from the other. We assume separate measurements here to practice the statistics of two independent CU circuits; the model establishes neither an optimal measurement protocol nor quantum acceleration. Also, at \(\theta=0\) the residual vanishes, so no residual state is defined. At \(\theta=90^\circ\), \(q=0\), and the mixed estimator itself cannot be used.

### Counterexample 1: even an exact target gives the wrong answer if the sign is wrong

Change the target to the excited state \(\lvert\Psi_1\rangle=(0,1)^T\). With the same reference, \(s=1/2\) and \(h=\sqrt3/2\). The signed ratio gives the correct result, \(25+75=100\,{\rm mHa}\). Forcing the negative branch instead gives \(25-75=-50\,{\rm mHa}\). The probability measurement is not at fault: **the sign assumption used to interpret those probabilities is wrong.**

### Counterexample 2: an approximate target can give an energy below the ground state

Tilt the target slightly to \(\lvert\Psi_\eta\rangle=(\cos\eta,\sin\eta)^T\), with \(\eta=-5^\circ\). Then

$$
E_{\rm ME}(\eta)=\frac{\Delta\sin\theta\sin\eta}{\cos(\theta-\eta)}
\simeq-5.319876\,{\rm mHa}.
$$

The ordinary expectation value in that state is \(\Delta\sin^2\eta\simeq0.759612\,{\rm mHa}\), above the ground-state energy. The mixed estimator, by contrast, lies below zero. Thus a mixed estimator for an approximate target is generally not a variational upper bound. A lower number is not evidence of a better wavefunction. This counterexample is an educational calculation isolating a mathematical property, not a reproduction of an error in the paper's experiments.

### Why use this method with an approximate target, then?

Let the exact target eigenstate be \(\Psi_0\), with energy \(E_0\). Align the phases and write \(\Psi=\Psi_0+\delta\Psi\) and \(\Phi=\Psi_0+\delta\Phi\). Subtracting \(E_0s\) from the numerator gives the identity

$$
E_{\rm ME}-E_0
=\frac{\langle\delta\Psi|(H-E_0)|\delta\Phi\rangle}
{\langle\Psi|\Phi\rangle}.
$$

The cross terms containing the exact eigenvector vanish. With sufficient overlap in the denominator, the product of the two state errors controls the discrepancy. A good reference can thus soften the effect of imperfect target preparation. This derivation uses the full residual and retains the sign and phase of the ratio. Truncating the residual or losing phase information in measurement requires a separate error analysis.

## 6. Which circuit deserves more shots?

We estimate the residual probability \(p\) from \(N_p\) trials and the reference probability \(q\) from \(N_q\) trials. Each trial is an independent Bernoulli measurement. Treat \(E_\Phi,r_\Phi\) as known constants. Differentiating \(f(p,q)=E_\Phi-r_\Phi\sqrt{p/q}\) gives

$$
\frac{\partial f}{\partial p}=-\frac{r_\Phi}{2\sqrt{pq}},\qquad
\frac{\partial f}{\partial q}=\frac{r_\Phi\sqrt p}{2q^{3/2}}.
$$

First-order error propagation for large samples yields

$$
\sigma_E^2\simeq\frac{r_\Phi^2}{4}
\left[\frac{1-p}{qN_p}+\frac{p(1-q)}{q^2N_q}\right]
=\frac A{N_p}+\frac B{N_q}.
$$

Here \(A=r_\Phi^2(1-p)/(4q)\) and \(B=r_\Phi^2p(1-q)/(4q^2)\) have units of energy squared. We derived this expression directly using the same assumptions as the CU variance in S4 of the original paper. A small \(q\) destabilizes the denominator statistics. If the denominator event is never observed in any shot, this approximation cannot even be evaluated. Boundary probabilities and small samples require attention to the bias of the nonlinear ratio, bootstrap methods or confidence intervals, and the treatment of zero counts. [1, S4.4; S4.8–S4.9]

For a fixed number of accepted shots \(N=N_p+N_q\) with equal costs per shot, the Cauchy–Schwarz inequality gives the optimal allocation.

$$
N_p:N_q=\sqrt A:\sqrt B,\qquad
\sigma_{E,\min}^2=\frac{(\sqrt A+\sqrt B)^2}{N}
$$

Simply splitting the budget equally between the two circuits is not generally optimal.

In our two-level model, \(A=468.75\) and \(B=52.083333\) mHa². Splitting 10,000 accepted shots into **2,500 reference and 7,500 residual shots** gives a predicted standard error of 0.288675 mHa, down from 0.322749 mHa for an even split. We keep this order, reference first, when comparing shots submitted and retained on hardware.

Different time costs change the answer. If the average costs per accepted shot are \(c_p,c_q\), the allocation minimizing time at a fixed precision satisfies

$$
\frac{N_p}{N_q}=\sqrt{\frac{Ac_q}{Bc_p}}.
$$

In a simple model with a fixed cost per attempt, acceptance rate \(\alpha_j\), and time \(\tau_j\) per submitted shot, \(c_j\simeq\tau_j/\alpha_j\). In practice, preparation, inverse circuits, measurement, and reset take different times; early termination, calibration, and waiting can add further costs. **Minimizing shots and minimizing time are different optimization problems.**

## 7. An estimate of 400 shots and a hardware budget of 10,000

For R<sub>x</sub> in the \((6,6)\) active space, Fig. 6(d) estimates how many shots would give a standard error of 1.6 mHa **for one energy**, using ideal variances and optimal allocation. With classical shadows, increasing the reference from one determinant to eight takes the estimate from about 40,000 shots to 5,000. Keeping all eight and switching to CU brings it down to about 400. Both steps contribute to the hundredfold reduction. CU uses an approximate target state here. The grouped Pauli estimate of 694,194 shots uses variances from the CASCI state. [1, Fig. 6(d), Table S7]

On Helios-1 the \((10,10)\) calculation used a single reference determinant. For each geometry the team **submitted** 2,000 shots to the reference circuit and 8,000 to the residual circuit. After postselection, the standard error of an individual energy was 1.66–1.73 mHa. [1, Table 1, Table S8]

At a given check setting the two geometries together cost 20,000 submitted shots. The uncertainty left after subtraction also depends on how the estimates vary together.

<figure><img src="evidence_conditions_en.svg" alt="Panels distinguish an ideal 400-shot estimate for the 6,6 active space from a physical experiment with 10,000 submitted shots in the 10,10 active space, separating standard error from central-value deviation."><figcaption>Conditions reconstructed separately from Fig. 6, Table 1, and Fig. 8 of the original paper. The numbers 400 and 10,000 do not form a speed ratio for the same workload. Standard error describes finite-sample precision; deviation from CASCI describes central-value agreement. These are not results from an independent rerun of the original experiment. [1]</figcaption></figure>

Another large number is 50 qubits. The \((10,10)\) data register contains 20 qubits. Leakage detection alone uses 20 qubits in total; coherent parity checks (CPC) use 22; and measurement-based parity checks (MBPC) use 20 data qubits plus 30 auxiliary qubits, or 50 in total. Additional auxiliary checks do not imply a larger electronic active space, and stronger checks did not always improve the final energy difference. [1, §4.5; Table 1]

## 8. Postselection changes numerator and denominator together

Consider geometry \(R_x\) in the \((10,10)\) calculation on Helios-1. For the reference circuit \(s\) and the residual circuit \(h\), q and p are the fractions of accepted shots that returned all zeros. The last column gives the magnitude of the correction in units of the residual norm. [1, Table 1]

| Checks | Total qubits | Reference/residual acceptance | \(q=p_\Phi\) | \(p=p_\Lambda\) | \(\sqrt{p/q}\) |
|---|---:|---|---:|---:|---:|
| Leakage | 20 | 92.4% / 85.7% | 0.7829 ± 0.0096 | 0.0733 ± 0.0031 | 0.3059 ± 0.0068 |
| Leakage + CPC | 22 | 86.5% / 78.8% | 0.8242 ± 0.0092 | 0.0782 ± 0.0034 | 0.3080 ± 0.0069 |
| Leakage + MBPC | 50 | 85.2% / 78.8% | 0.8256 ± 0.0092 | 0.0773 ± 0.0034 | 0.3059 ± 0.0069 |

Each ± denotes one standard error. Multiplying by the leakage-only acceptance rates gives \(2000\times0.924=1848\) and \(8000\times0.857=6856\). Rounding the percentages shifts these counts by a few shots. Table S8 lists discarded shots in reverse order, 1,148 residual and 153 reference. Subtracting from the respective budgets gives the actual denominators of **1,847 reference shots and 6,852 residual shots**. [1, Table S8]

If noise shifts the probabilities to \(p(1+\epsilon_p),q(1+\epsilon_q)\), we can expand to first order in small relative errors.

$$
\sqrt{\frac{p(1+\epsilon_p)}{q(1+\epsilon_q)}}
\simeq\sqrt{p/q}\left[1+\frac{\epsilon_p-\epsilon_q}{2}\right]
$$

Similar relative errors partly cancel in the ratio. The first-order term vanishes when they are equal. A noiseless statevector calculation for the same approximate state gives q = 0.8974, p = 0.0957 and √(p/q) = 0.3266. Compare the first and last rows. Adding MBPC brings both probabilities closer to their noiseless values, yet the ratio stays at 0.3059 to four decimal places. [1, Table 1]

Which errors cancel when we subtract the energies? For \(\Delta E=E_x-E_0\), individual biases \(b_x,b_0\) give a bias of \(b_x-b_0\). The sampling variance depends on the covariance.

$$
\operatorname{Var}(\widehat{\Delta E})
=\sigma_x^2+\sigma_0^2-2\operatorname{Cov}(\widehat E_x,\widehat E_0)
$$

Independent samples at the two geometries give zero sampling covariance. The device may still tend to overestimate both energies, in which case some of the bias cancels in the difference.

Across settings on the noisy emulator Helios-1E and the Helios-1 processor, absolute deviations from CASCI span about 0.5–13 mHa for individual energies and 0.2–9 mHa for energy differences. A standard error describes sampling uncertainty within a setting. [1, Fig. 8]

Take the hardware run with leakage detection alone. The energies at R<sub>x</sub> and R<sub>0</sub> lay 6.464 and 10.259 mHa above CASCI in the same active space. Subtraction removes the common part and leaves 6.464 − 10.259 = **−3.795 mHa**. That discrepancy explains why the hardware estimate \(\Delta E=-3.676\,{\rm mHa}\) and the CASCI value of +0.119 mHa have opposite signs. Propagating the two independent sampling errors gives a standard error of 2.392 mHa. We calculated these numbers from the published tables. One observed discrepancy cannot establish the device bias. [1, Tables S6, S8]

## 9. From two geometries to thousands

Reading out two prepared states already takes considerable effort. To map the energy landscape as a molecule rotates about its bonds, another problem arises before readout. How can a circuit represent the Hamiltonian at each geometry? Cortes and colleagues found a shared low-rank representation of the electronic integrals and designed a single block encoding that selects among geometries. Their SVD-THC study estimates resources for fault-tolerant quantum circuits. [3]

Sampling two dihedral angles of alanine dipeptide at 72 values each gives 5,184 geometries. Consider the resources for a circuit that tests the energy against a threshold.

| 5,184 alanine dipeptide geometries | Circuit qubits | Toffoli reduction relative to sliced-THC |
|---|---:|---:|
| sliced-THC baseline | 1,191 | 1× |
| SVD-THC, Toffoli-optimal | 8,498 | Approximately 201× |
| SVD-THC, qubit-comparable | 1,330 | 108× |

The setting that minimizes Toffoli count uses 8,498 qubits. Accounting for Clifford operations and data movement through active volume reduces the advantage to 22.1× at the same setting. The authors used the minimal STO-3G basis. On this grid, compression and truncation changed the CCSD correlation energy by at most 0.569 mHa relative to the uncompressed Hamiltonian. The 0.6 mHa tolerance applies to that comparison. [3, Tables 3, 7, §VI]

Cheaper access to geometries still leaves state preparation and readout to pay for. Even substantial shot savings could be outweighed by the fixed cost of compression on a small ensemble. Evaluating both ideas together would require timing each stage for the same chemical problem and error target.

<figure><img src="cost_chain_en.svg" alt="A workflow connects electronic structure and reference construction, circuit synthesis, quantum preparation and overlap measurement, postselection, and energy-difference calculation to assess total cost."><figcaption>A workflow constructed for this review by connecting the two papers. Time, memory, and acceptance rates must be measured separately at each stage. This is not a pipeline that has validated OLED or catalyst performance, or a speedup from combining the two methods. [1,3]</figcaption></figure>

## 10. What should the next study show?

Lenihan and colleagues showed how designing a sparse reference and overlap measurements together can reduce measurement variance. They tested the approach on a trapped-ion processor. How much of that saving survives across the full calculation?

Consider increasing the determinant count at fixed geometry and active space. Shot savings may come at the expense of more classical work and longer inverse circuits. Recording the time spent on AI-assisted selection of determinants and circuits, preparation depth, submitted and accepted shots, circuit time and residual discrepancies would reveal where the savings disappear. Comparisons with CASSCF/NEVPT2 or selected CI also need a common physical problem and error target.

Application to OLEDs and photoactive transition-metal molecules is **a follow-up proposal from this review**. Initial tests could ask whether the reference maintains good overlap along a torsional path, whether the same sign and symmetry assumptions hold as electronic-state character changes, and whether the comparison survives inclusion of dynamic correlation and environmental effects. The paper should not be described as validating OLED devices or therapeutic efficacy.

These results leave three questions for further work.

1. What does a “better reference” optimize: lower variational energy, a smaller residual, larger target overlap, or a shorter preparation circuit? Can you construct an example in which these goals conflict?
2. If an accurate energy difference results from fortuitous cancellation of device biases, what tests would establish whether it remains reliable at other geometries?
3. Could comparing total time at equal precision change the ranking of CU, classical shadows, and Pauli measurements? What changes when several references can be reused?

## 11. Exercises with worked solutions

### Exercise 1 — Derive the residual norm

For normalized \(\Phi\), set \(R=(H-E_\Phi)\Phi\) and derive \(r_\Phi^2=\langle H^2\rangle_\Phi-E_\Phi^2\). Explain what \(r_\Phi=0\) means and whether it guarantees the desired ground state.

**Solution.** Since \(\langle(H-E_\Phi)^2\rangle=\langle H^2\rangle-2E_\Phi\langle H\rangle+E_\Phi^2\) and \(\langle H\rangle=E_\Phi\), the result follows. Zero variance means \((H-E_\Phi)\Phi=0\): the reference is an eigenstate. It does not guarantee that it is the lowest eigenstate in the desired symmetry sector. When the residual vanishes, \(\Lambda=R/r_\Phi\) is not defined.

### Exercise 2 — Find the sign for an exact excited state

In the two-level model, choose the target \(\Psi_1=(0,1)^T\) and calculate \(s,h,E_{\rm ME}\). Why does applying the negative-square-root formula give −50 mHa?

**Solution.** We have \(s=\sin30^\circ=1/2\) and \(h=\cos30^\circ=\sqrt3/2\), so the signed ratio is \(\sqrt3\). The energy is \(25+43.301270\sqrt3=100\) mHa. Measuring only the probabilities and forcing the negative sign instead subtracts the same correction magnitude, 75, giving −50. The assumption that the target is the lowest state in the relevant space has failed.

### Exercise 3 — Allocate a fixed shot budget optimally

Allocate 10,000 accepted shots in the baseline two-level model. If an accepted shot of the residual circuit costs four times as much as one of the reference circuit, how does the time-minimizing allocation ratio change?

**Solution.** Since \(A/B=9\), equal costs give \(N_p/N_q=3\), or 7,500:2,500, with a standard error of 0.288675 mHa. If \(c_p=4c_q\), then \(N_p/N_q=\sqrt{9/4}=1.5\). This ratio minimizes time at the target precision; it must be distinguished from the ratio that minimizes variance at a fixed total of 10,000 shots.

### Exercise 4 — Separate acceptance rates from uncertainty in an energy difference

Submit 2,000 reference shots and 8,000 residual shots, accepting 90% and 80%, respectively. Find the expected accepted counts. If the independent statistical standard errors of two geometries are both 1.7 mHa, what is the standard error of their difference? If their central-value biases are +8 and +6 mHa, what is the bias of the difference?

**Solution.** The expected accepted counts are 1,800 and 6,400. The statistical standard error is \(\sqrt{1.7^2+1.7^2}=2.404163\) mHa. The bias of the difference is +2 mHa. A small bias and a small sampling error bar are separate properties. This example does not reproduce the paper's raw counts.

### Exercise 5 — Evaluate the claim of a 201-fold improvement

Correct a sentence that describes the 201-fold SVD-THC improvement as a physical runtime improvement. Include the setting with a comparable number of qubits and another cost metric.

**Solution.** “For the specified energy-thresholding circuit on 5,184 alanine dipeptide geometries, Toffoli-optimal SVD-THC requires about 1/201 as many Toffoli gates as sliced-THC, but increases the circuit-qubit count from 1,191 to 8,498. The 1,330-qubit setting reduces Toffoli count by 108×, while the 8,498-qubit setting improves active volume by 22.1×. This is not a measurement of total physical runtime including error correction, factories, and waiting.” A combined speedup for the two papers cannot be calculated from these figures either.

## 12. Can we rank the two geometries?

Return to the two geometries. The standard error was about 1.7 mHa for each energy. After subtraction, the standard error of 2.392 mHa dwarfs the 0.119 mHa separation that CASCI gives in the same space. More shots can shrink the sampling error. They cannot settle the change in ordering as the active space grows.

A sparse reference lets us **focus measurements on a correction** to an energy we already know. To judge what that correction tells us about the chemistry, compare the uncertainty and the discrepancy left after subtraction with the energy gap we are trying to resolve.

## References

1. C. Lenihan, K. Panchagnula, L. Erhart, J. Guhit, C. A. Gaggioli, G. Greene-Diniz, G. Laude, M. C. Rowe, F. Finger, P. Kalidindi, E. Rinaldi, M. Muuronen, C. Mulakala, T. M. Soini, E. Shishenina, D. Muñoz Ramo, and D. Z. Manrique, [Measurement-efficient energy estimator for quantum chemistry of photodynamic materials](https://arxiv.org/html/2610.26689v1), [arXiv:2610.26689v1](https://arxiv.org/abs/2610.26689v1) (2026).
2. National Institute of Standards and Technology, [2022 CODATA recommended values of the fundamental physical constants](https://physics.nist.gov/cuu/pdf/all.pdf) (accessed 20 December 2026).
3. C. L. Cortes, A. J. Jenkins, W. Pol, D. Rocca, M. Steudtner, G.-L. R. Anselmetti, M. Degroote, N. Moll, R. Santagati, M. Streif, and M. R. Hermann, [Efficient block encodings for ensembles of molecular Hamiltonians](https://arxiv.org/html/2610.25968v1), [arXiv:2610.25968v1](https://arxiv.org/abs/2610.25968v1) (2026).

This review grew out of the [21 October Daily Quantum Brief](https://infant83.io/AI_Tech_Review/archive/files/2026-10-21-daily-quantum-brief.pdf). For background on measurement bases and probabilities, see the [independent study notes on quantum machine learning](https://infant83.io/AI_Tech_Review/lectures/quantum-machine-learning/).

The equations, two-level examples, and numerical calculations of optimal shot allocation were checked with code developed for this review. These checks verify the educational mathematics; they do not constitute independent reruns of the Ru molecule's electronic structure, the paper's optimization and device circuits, or its QPU shots. The generated cover is a conceptual illustration. The exact structures and numerical values in the explanatory figures and exercises were produced deterministically.
