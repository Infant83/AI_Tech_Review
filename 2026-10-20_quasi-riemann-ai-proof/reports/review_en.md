# The Quasi-Riemann Hypothesis and AI Mathematics: Prime Distributions and Proof Verification

<p class="dek">From the link between zeta zeros and prime-counting errors to the 7/8 and 11/12 manuscripts, metaplectic forms, Lean verification, and the limits of algorithmic applications</p>

<p class="kicker">TECH REVIEW · October 20, 2026 · Analytic number theory and AI-assisted research</p>

<figure class="hero"><img src="hero-v2.webp" alt="Riemann-hypothesis concept illustration with a vertical critical strip, gold zeros on a central line, and oscillatory curves on both sides"><figcaption>Gold points on the central line symbolize RH’s predicted \(\operatorname{Re}s=1/2\) location for nontrivial zeros. The broad band evokes the wider region allowed by quasi-RH; the exact 7/8 and 11/12 boundaries are compared below. This AI-generated illustration contains no computed zero or prime data.</figcaption></figure>

## 1. How precisely can we describe the locations of primes?

There are 25 primes up to 100 and 168 up to 1,000. Even these small counts hint at how primes thin out. Suppose we estimate the count up to a much larger number without listing the primes. How far off could the estimate be?

On October 19, 2026, Konstantin Kakaes reported in *Quanta Magazine* on mathematicians working through two manuscripts that bear on this question. Much of their attention had gone to the shorter paper, the one making the weaker claim. [1]

OpenAI’s 199-page manuscript of September 30 argues in Part I that no nontrivial zero of the Riemann zeta function lies to the right of the line with real part 11/12. Part II moves that boundary left to 7/8. [2] The 49-page manuscript of October 5, edited by a human for readability, gives a separate argument for 11/12. [3,4]

**For a tighter bound on the counting error, 7/8 is the stronger result. To see where the argument gets its leverage, start with 11/12.** Both claims keep the boundary a fixed distance from the line with real part 1, however high we go in the complex plane. That fixed gap matters when we count primes. [2,3,5,6]

## 2. Where the zeta function meets the primes

For a complex number \(s=\sigma+it\), \(\sigma\) is the real part and \(t\) the imaginary part. In the region where the real part exceeds 1, the zeta function can be expressed both as an infinite series and as an infinite product over primes.

$$
\zeta(s)=\sum_{n=1}^{\infty}\frac{1}{n^s}
=\prod_{p\,\mathrm{prime}}\left(1-p^{-s}\right)^{-1},
\qquad \operatorname{Re}s>1.
$$

Expand each factor of the Euler product as a geometric series. To get the term for 12, we must choose the terms for the square of 2 and the first power of 3, and take 1 everywhere else. Unique factorization gives every positive integer exactly one such term. Both the series and the product converge absolutely for \(\operatorname{Re}s>1\). The analytic continuation of the zeta function has a simple pole at \(s=1\). [5,6]

The zeros at the negative even integers −2, −4, … are called trivial zeros. The nontrivial zeros of central interest lie in the critical strip \(0<\operatorname{Re}s<1\). The Riemann hypothesis narrows their location to the strip’s central line. The quasi-Riemann hypothesis instead seeks some fixed \(\theta<1\) that excludes zeros from the right half-plane.

$$
\zeta(s)\ne0\quad\text{for}\quad
\operatorname{Re}s>\theta,\ s\ne1.
$$

The word “fixed” matters. Unlike classical zero-free regions whose boundaries approach real part 1 as the imaginary part increases, the same \(\theta\) must apply at every height. Combining this with the reflection symmetry supplied by the zeta function’s functional equation confines the real parts of nontrivial zeros between \(1-\theta\) and \(\theta\). [2,5]

| Statement | Range for the real parts of nontrivial zeta zeros | Status in this review |
|---|---|---|
| Critical strip | Between 0 and 1 | Classical background |
| Alternative 11/12 manuscript | [1/12, 11/12] | Claim of a separate, human-edited argument |
| 7/8 manuscript | [1/8, 7/8] | Claim of the stronger manuscript and a target of the public formalization |
| Riemann hypothesis | Exactly 1/2 | A hypothesis not resolved by these results |

Imagine a nontrivial zero with real part 0.9. Since 0.9 lies below 11/12 but above 7/8, the shorter manuscript would allow this hypothetical zero and the longer one would rule it out. A zero exactly on the 7/8 line would still be consistent with the stronger bound.

<figure><img src="zero_regions_en.svg" alt="Diagram comparing candidate zero regions in the 11/12 and 7/8 manuscripts with the real-part-1/2 line of the Riemann hypothesis"><figcaption>An explanatory comparison of the regions in which nontrivial zeta zeros may remain. It does not show measured zeros or points obtained through a numerical search. The strip boundaries obtained using symmetry are included; the Riemann hypothesis places every nontrivial zero on the central line. [2,3,5]</figcaption></figure>

## 3. Why a boundary in the complex plane controls prime-counting error

Let \(\pi(x)\) count the primes not exceeding \(x\). The prime number theorem states that \(\pi(x)\) is asymptotic to \(x/\log x\). A more precise average approximation uses \(\operatorname{Li}_2(x)=\int_2^x dt/\log t\). Logarithms here are natural logarithms.

The link to zeta zeros is easiest to see in Chebyshev’s function \(\psi(x)\), a weighted count of primes and their powers. Up to 10, each of 2, 4, and 8 contributes the natural logarithm of 2. The terms for 3 and 9 each contribute the natural logarithm of 3.

$$
\psi(x)=\sum_{p^k\le x}\log p.
$$

Subtract the smooth main term \(x\) and what remains is a sum of oscillations from the zeros and two correction terms. In the explicit formula below, \(\psi_0(x)\) takes the midpoint of each jump at a prime power and equals the original sum elsewhere. The formula holds for \(x>1\). Count each nontrivial zero with its multiplicity and take the limit as the upper and lower cutoffs in imaginary height recede symmetrically. [5,6]

$$
\psi_0(x)=x-\sum_{\rho}\frac{x^{\rho}}{\rho}
-\log(2\pi)-\frac12\log(1-x^{-2}).
$$

Writing a zero as \(\rho=\beta+i\gamma\) gives \(x^\rho=x^\beta e^{i\gamma\log x}\). Its real part \(\beta\) determines the growth rate of the oscillation’s amplitude. After dividing by the main term \(x\), the magnitude of this contribution is \(x^{\beta-1}/|\rho|\). Keeping \(\beta\) a fixed distance from 1 restricts that growth rate to be smaller than the main term’s.

Even if each contribution shrinks relative to the main term, there are infinitely many to add. We need estimates for the number of zeros up to a given height and for the error incurred by cutting off the sum there. With those standard estimates, a fixed \(1/2\le\theta<1\) such that every nontrivial zero satisfies \(\operatorname{Re}\rho\le\theta\) gives the following result for the prime count itself, for every \(\varepsilon>0\). [6]

$$
\pi(x)=\operatorname{Li}_2(x)
+O_{\theta,\varepsilon}\!\left(x^{\theta+\varepsilon}\right).
$$

The notation \(O_{\theta,\varepsilon}\) allows the bounding constant to depend on the fixed \(\theta\) and on \(\varepsilon\). It does not permit simply substituting \(\varepsilon=0\). This must also be distinguished from the stronger classical error \(O(\sqrt{x}\log x)\) implied by RH. Choosing a fixed small positive \(\varepsilon<1-\theta\) makes the error exponent smaller than 1—a substantial change delivered by a quasi-Riemann result.

<figure><img src="prime_error_en.svg" alt="Logarithmic plot comparing pure power factors corresponding to real-part exponents 11/12, 7/8, and 1/2"><figcaption>A comparison of the pure power factor \(x^{\beta-1}\), computed for this review. The plot omits zero-height factors, constants, logarithms, \(\varepsilon\), and sums over multiple zeros. It is therefore neither a bound on the actual error in \(\pi\) or \(\psi\) nor measured error data.</figcaption></figure>

## 4. Counting only primes that leave remainder 1 on division by 4

The new manuscripts’ statements extend beyond the zeta function alone. The 7/8 manuscript claims the same boundary for every Dirichlet \(L\)-function and every finite-order Hecke \(L\)-function over \(K=\mathbb Q(\sqrt{-3})\), allowing the pole at \(s=1\) associated with the principal character. The 11/12 manuscript proposes a weaker boundary for the same families. This does not prove the generalized Riemann hypothesis for all number fields or all automorphic \(L\)-functions. [2,3]

A Dirichlet character \(\chi\) is a periodic function that represents the multiplicative structure of residue classes through complex values. Introducing these weights initially gives the following series in its region of convergence.

$$
L(s,\chi)=\sum_{n=1}^{\infty}\frac{\chi(n)}{n^s},
\qquad \operatorname{Re}s>1.
$$

An odd prime leaves remainder 1 or 3 on division by 4. One character gives both classes weight 1. A second gives them weights 1 and −1, respectively. Both characters vanish on even numbers. Averaging the weights keeps 5, 13, and 17 and drops 3, 7, and 11. More generally, we can combine characters to select primes with remainder \(a\) modulo \(q\) when \(\gcd(a,q)=1\). The error in the count for a single class now depends on zeros of several \(L\)-functions. [3,6]

The proof moves to the number field \(\mathbb Q(\sqrt{-3})\), obtained by adjoining \(\sqrt{-3}\) to the rationals. Its integers, the Eisenstein integers, admit cubic and sextic residue characters. Hecke \(L\)-functions encode arithmetic weighted by characters over such fields. One feature of the short proof is especially revealing here — **what a sextic character does to a sixth power**. [3]

## 5. How sixth powers lead to 11/12

A zero of an \(L\)-function gives its reciprocal a pole. For the zeta function, the coefficients of the Dirichlet series for the reciprocal are the values of the Möbius function \(\mu(n)\). It vanishes when a prime square divides the positive integer n. Otherwise its value is \((-1)^r\) for \(r\) distinct prime factors. Section 2 of the 11/12 manuscript uses cancellation among such coefficients to limit where the reciprocal can have a pole. [3,6]

Over the Eisenstein integers, sextic characters change the phases of terms in a family of Möbius sums. To measure cancellation within each sum, the authors add up the squared magnitudes of these sums as the twisting parameter u varies. Poisson summation and the Gauss–Jacobi relation bring cubic Gauss sums into the estimate. [3]

The cubic Gauss sums can be interpreted as Fourier coefficients of Kubota’s cubic metaplectic theta function. Here metaplectic forms supply transformation laws connecting different summation representations. A Voronoi-type transformation for the theta function produces quadratic characters, the cubes of sextic characters, allowing the use of a quadratic large sieve to bound sums over multiple quadratic characters together. Möbius inversion removes the cubic factors needed for the transformation, while further Poisson transformations and recursion control the remainder. This recursion and the remainder estimates are among the difficult parts of the argument. [3,7]

The final calculation producing the exponent 11/12 can be presented more briefly. Here \(\mu_K\) extends the integer Möbius function through prime-ideal factorization. For a fixed finite-order Hecke character \(\nu\), a smooth weight \(W\) with compact support on the positive real axis, and \(u\in\mathcal O_K\), consider the following sum. [3]

$$
A_u(D)=\sum_{\mathfrak n}
\mu_K(\mathfrak n)\nu(\mathfrak n)\chi_{\mathfrak n}(u)
W\!\left(\frac{N\mathfrak n}{D}\right).
$$

The sum runs over nonzero integral ideals coprime to 2, 3, and the conductor of \(\nu\), with \(\chi_{\mathfrak n}(u)\) denoting a sextic residue character. Here \(N\) is the algebraic norm and \(H\) bounds the norms of the elements in the outer sum. For \(D\ge2\), \(0<\vartheta\le1/10\), and \(\varepsilon>0\), the manuscript gives the following mean-square bound. The implied constant in \(\ll\) may depend on \(\nu,W,\vartheta,\varepsilon\).

$$
\sum_{0<N(u)\le H}|A_u(D)|^2
\ll D^{1+\varepsilon}H,
\qquad H=D^{1+\vartheta}.
$$

Now select the terms with \(u=p^6\). Choose an Eisenstein prime element \(p\) generating a prime ideal and congruent to 1 modulo 3. The sextic character takes the value 1 on this sixth power unless the prime divides the ideal in the sum, in which case it gives 0. Accounting for the missing terms lets us compare the sum with \(A_1(D)\). Writing Y for \(H^{1/6}\), the paper makes this comparison for prime elements with norms in the interval (Y/2, Y]. [3]

$$
|A_1(D)|^2
\ll D^{1+\varepsilon}H^{5/6}+D^2H^{-1/3}.
$$

For small \(\vartheta>0\) and small losses, the exponent of D in the first term approaches 1 plus 5/6, or 11/6. In the second it is below 5/3. Taking the square root yields a bound of the form \(D^{11/12+\varepsilon}\), where \(\varepsilon\) absorbs the small losses. This makes the Mellin transform of the sum holomorphic to the right of 11/12. A zero there would give the reciprocal a pole, and one could choose a weight that leaves that pole intact, a contradiction. Going further to 7/8 takes an additional argument involving moments and compensating factors in the long manuscript. [2,3]

Which part of the earlier work enters the proof matters. In their 2024 paper, Dunn and Radziwiłł assume the generalized Riemann hypothesis (GRH) for their asymptotic formula over primes. The theta expansions and summation formulas used in the quasi-Riemann argument hold unconditionally. The distinction lies within a single paper. [2,7]

## 6. What changes for research on prime distributions?

How much does the exponent matter in a numerical estimate? In the October 8 revision of their preprint, Fiori and Jaskari assume that every nontrivial zeta zero has real part at most 7/8 to obtain the following error bound on the weighted sum \(\psi\). The logarithms are natural. [8]

$$
|\psi(x)-x|
<0.04934\,x^{3/4}(\log x)^2
+0.02636425\,x^{7/8},\qquad x\ge21.
$$

Dividing the right-hand side by \(x\), we obtain about 0.03850 at \(x=10^{12}\) and 0.0001770 at \(x=10^{24}\), or roughly **3.85% and 0.0177%**. These are rounded upper bounds on the deviation of \(\psi(x)\) relative to its main term. We did not measure the deviations by counting primes. The same formula does not apply directly to the prime count \(\pi(x)\).

Recall the primes that leave remainder 1 modulo 4. For arithmetic progressions in general, Corollary 1.2 in the short manuscript bounds the absolute difference between \(\pi(x;q,a)\) and \(\operatorname{Li}_2(x)/\varphi(q)\) by a constant times \(x^{11/12}\log x\). The same effectively computable absolute constant works for x ≥ 2, 1 ≤ q ≤ x and coprime a and q. Here \(\varphi(q)\) counts residue classes coprime to \(q\), two in the case of 4. The factor \(1/\varphi(q)\) can shrink the main term as \(q\) grows. A uniform absolute bound therefore gives no guarantee of small relative error throughout \(q\le x\). [3]

The bound also affects exceptional Landau–Siegel zeros. The possible presence of real zeros extremely close to real part 1 in \(L\)-functions of real Dirichlet characters has complicated the effectivity of many number-theoretic estimates. The public formalization scope also includes a statement giving a single constant \(c>0\) such that \(1-\beta\ge c/\log q\) for a primitive, nonprincipal real Dirichlet character \(\chi\) of conductor \(q\ge3\) and real zeros \(0<\beta<1\) of its \(L\)-function. This does not exclude all real zeros, and the scope document does not give an explicit value of \(c\). [9]

The difference between absolute and relative error also matters on short intervals. Subtract estimates of the prime count at the two endpoints and the main terms nearly cancel. The two errors need not cancel along with them. A stronger boundary for zeros alone tells us little about whether this method reaches shorter intervals than other approaches.

## 7. What happens at 1 in the Lean statement?

Look up the 7/8 bound for the zeta function in Lean and one detail stands out. There is no instruction to exclude the pole at 1. Lean’s kernel checks a proof term against a proposition as expressed in code. To compare that proposition with the one on paper, we need to read the definition of the zeta function in the library. [9,10]

The documentation for family 003 lists the 7/8 bounds for the zeta, Dirichlet and specified Hecke families, along with the gap for exceptional real zeros. Its scope omits the separate short proof and the later applications in the long manuscript. Comparator checks the solution theorem against the challenge statement and inspects the axioms used in the proof. [9,11]

The `sorry` in the challenge file `QuasiRiemannHypothesis.lean` marks a place for a proof. The configuration identifies where to look for the proof under comparison. It names `OAI.NumberTheory.DirichletL.Nonvanishing` as the solution module. [9,11]

The inspected Comparator configuration lists `propext`, `Quot.sound`, and `Classical.choice` as permitted axioms, with `enable_nanoda` set to false. The last value configures an additional kernel option; it does not mean that ordinary Lean checking is absent. The repository’s `review.status: unchecked` is likewise review metadata and cannot by itself be interpreted as a failed kernel check. This review inspected the public statements, definitions, and links between modules; it did not rebuild the entire library in a clean environment or independently run Comparator. [9,10,11]

<figure><img src="proof_path_en.svg" alt="Workflow from a natural-language theorem through auditing formal statements and definitions, checking a separate proof with a kernel, and assessing mathematical understanding and applications"><figcaption>A reconstruction of the public repository’s organization and the roles of formal verification. It is neither a record of a full Lean rebuild performed for this review nor an execution log of the proof-discovery process. [9,10,11]</figcaption></figure>

### Why a function can have a value at the pole at 1

Consider a concrete example. The mathematical zeta function has a pole at \(s=1\), but Mathlib’s `riemannZeta : ℂ → ℂ` is a total function assigning a value to every complex input. The library version used assigns the following special value at that point, where \(\gamma\) is the Euler–Mascheroni constant. [12]

$$
\texttt{riemannZeta}(1)
=\frac{\gamma-\log(4\pi)}{2}\ne0.
$$

This does not remove the divergence of the analytic zeta function. It is a convention for defining the coded function on every input. The actual solution path handles \(s=1\) in a separate branch and applies the nonvanishing theorem for Dirichlet \(L\)-functions in the remaining cases. The absence of an \(s\ne1\) hypothesis in the challenge therefore does not, on its own, make the theorem incorrect. [12]

On paper we exclude 1. In code we give the function a value there and discharge that case separately. Reading the two lists of hypotheses side by side would miss the correspondence.

## 8. How much does the public record reveal about AI’s work?

OpenAI reports posing about 4,000 problems to an unreleased internal model. The repository expresses average compute per result as about three hours of ChatGPT Pro thinking with that model. The qualification that follows matters here. **The search for a zero-free region for the zeta function was an exception to the usual fixed procedure.** The public record does not give the total compute, exact model version or search history for this proof. [4]

The two manuscripts also illustrate a counting problem. Two arguments for related bounds make two papers. Whether to count them as separate results depends on the convention. *Quanta* reported that OpenAI’s October 6 announcement listed 377 results and 722 manuscripts. The repository on October 12 (UTC) lists 719 manuscripts in 372 families. Its history records three withdrawals related to the Hodge conjecture and revisions to other papers. None of these totals counts independently verified theorems. [1,4]

Other AI-mathematics examples help distinguish types of work. The AlphaProof IMO demonstration released in 2024 describes receiving human-formalized problems and searching and verifying within a formal language. Those conditions differ from an unreleased model’s exploration of research problems. Success rates or computation times from either setting cannot be transferred into reproducibility claims about the other. [13]

For a researcher building on these papers, the most useful comparison may be where the two arguments part company. Someone who needs only 11/12 can focus on the mean-square estimate in the short manuscript. Someone using the explicit error bound that depends on 7/8 has a particular reason to examine Part II of the long one. [2,3,8]

## 9. What further conditions do primality testing and cryptographic applications require?

Prime distribution, primality testing, and factorization are different problems. Asking how many primes occur near \(x\) concerns distribution. Deciding whether a given integer is prime concerns testing. Producing the prime factors of a given composite integer concerns factorization. A theorem giving better control over distribution does not by itself supply an algorithm for the last problem.

Miller’s 1976 analysis of primality testing assumed the Extended Riemann Hypothesis (ERH). [14] The introduction to the October 5 manuscript states that the weaker 11/12 bound also suffices for a deterministic polynomial-time implementation of Miller’s test. [3] Agrawal, Kayal and Saxena had already established unconditional deterministic polynomial-time primality testing in their 2004 paper. [15]

These running-time analyses concern primality testing. The materials reviewed here report no comparative experiment factoring RSA-sized composites.

## 10. What a researcher needs to build on the proof

| What to examine first | Question to ask | Example in this case |
|---|---|---|
| Precise scope of the theorem | Which functions, variables, boundaries, and exceptions are covered? | 7/8 and 11/12, the principal-character pole, and the specified Hecke family |
| Logic of the manuscript | Which lemmas are new, and which earlier results are used? | Möbius mean squares, theta transformations, and conditional conclusions versus unconditional tools |
| Formal statements and definitions | Do the paper and the code concern the same objects? | The total-function convention for `riemannZeta` and the branch at 1 |
| Verification record | Which checks were performed on which version? | We inspected public statements, definitions and settings. We did not rebuild Lean or run Comparator independently. |
| Transfer to applications | Are constants, effectivity, variable ranges, and algorithmic costs established? | An explicit \(\psi\) bound and absolute errors in arithmetic progressions |

A record of the target theorem, library version and verification command gives the next researcher a starting point. If someone has run that command, the outcome belongs alongside it so that others can reproduce the check.

To return to our estimate of the prime count, the crucial words in both claims are **at every height**. A fixed gap between the zeros and the line with real part 1 gives a fixed exponent below 1 in the counting error. Related \(L\)-functions extend the question to residue classes. As of October 20, 2026, our starting point for using an AI-generated argument would be to name the boundary the calculation needs and say exactly how far the evidence for it has been checked.

## References and source material

1. K. Kakaes, [AI proved the quasi-Riemann hypothesis. What happens now?](https://www.quantamagazine.org/ai-proved-the-quasi-riemann-hypothesis-what-happens-now-20261019/), Quanta Magazine (19 October 2026).
2. OpenAI, [The quasi-Riemann hypothesis: A zero-free half-plane Re(s) > 7/8](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-September-30-2026/paper.pdf), OpenAI Math Release preprint, 30 September 2026, Theorems 1.1 and 3.1, commit 1581d4c.
3. OpenAI, [The quasi-Riemann hypothesis](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-October-5-2026/paper2.pdf), OpenAI Math Release preprint, 5 October 2026, Theorem 1.1, Corollary 1.2 and Secs. 2–3, [commit 1581d4c](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/preprints/The-Quasi-Riemann-Hypothesis-October-5-2026/README.md).
4. OpenAI, [Sharing AI progress in mathematics](https://openai.com/index/sharing-ai-progress-in-mathematics/) (6 October 2026, updated 15 October 2026). OpenAI, [openai/math](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/README.md) and [revision history](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/history.md), commit 1581d4c.
5. E. Bombieri, [Problems of the Millennium: The Riemann hypothesis](https://www.claymath.org/wp-content/uploads/2022/05/riemann.pdf), Clay Mathematics Institute, pp. 1–4, 8.
6. A. V. Sutherland, Number Theory I, MIT 18.785 (Fall 2019), [Problem Set 8, Problems 0(b) and 1(e)–(f)](https://math.mit.edu/classes/18.785/2019fa/ProblemSet8.pdf), [Lecture 17](https://math.mit.edu/classes/18.785/2019fa/LectureNotes17.pdf) and [Lecture 18](https://math.mit.edu/classes/18.785/2019fa/LectureNotes18.pdf).
7. A. Dunn and M. Radziwiłł, Bias in cubic Gauss sums: Patterson’s conjecture, [Ann. Math. **200**, 967 (2024)](https://doi.org/10.4007/annals.2024.200.3.3).
8. A. Fiori and M. Jaskari, Explicit bounds for the prime number theorem, [arXiv:2609.23222v2](https://arxiv.org/html/2609.23222v2) (8 October 2026), Theorem 1.4 and p. 5.
9. OpenAI, [The quasi-Riemann hypothesis](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/docs/003.md), family 003, [challenge](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/QuasiRiemannHypothesis.lean), [configuration](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/QuasiRiemannHypothesis.json) and [formalization catalogue](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/formalization.yaml), openai/math, commit 1581d4c.
10. J. Avigad, L. de Moura, S. Kong, and S. Ullrich, Theorem Proving in Lean 4, [Axioms and Computation](https://lean-lang.org/theorem_proving_in_lean4/Axioms-and-Computation/).
11. Lean FRO, [Comparator](https://github.com/leanprover/comparator). OpenAI, [ComparatorChallenges](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/ComparatorChallenges/README.md), openai/math, commit 1581d4c.
12. The Mathlib Community, [ZetaAsymp.lean](https://github.com/leanprover-community/mathlib4/blob/d13f23b723b8a846827a245b89c10fc7d3f11612/Mathlib/NumberTheory/Harmonic/ZetaAsymp.lean#L419), mathlib4, commit d13f23b. OpenAI, [Dirichlet.lean](https://github.com/openai/math/blob/1581d4cbdd69a0faf34b2089614fe2a814316a6a/lean/OAI/NumberTheory/DirichletL/Hecke/Dirichlet.lean#L171), openai/math, commit 1581d4c.
13. AlphaProof and AlphaGeometry teams, [AI achieves silver-medal standard solving International Mathematical Olympiad problems](https://deepmind.google/blog/ai-solves-imo-problems-at-silver-medal-level/), Google DeepMind (25 July 2024).
14. G. L. Miller, [Riemann’s hypothesis and tests for primality](https://www.cs.cmu.edu/~glmiller/Publications/Papers/Mi76.pdf), [J. Comput. Syst. Sci. **13**, 300 (1976)](https://doi.org/10.1016/S0022-0000%2876%2980043-8).
15. M. Agrawal, N. Kayal, and N. Saxena, [PRIMES is in P](https://annals.math.princeton.edu/2004/160-2/p12), [Ann. Math. **160**, 781 (2004)](https://doi.org/10.4007/annals.2004.160.781).

<p class="downloads"><a href="review_en.pdf">English PDF</a> · <a href="../index.html">Korean review</a> · <a href="../review_ko.pdf">Korean PDF</a></p>
