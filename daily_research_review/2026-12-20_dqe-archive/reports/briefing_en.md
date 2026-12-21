Only one OLED film can go on the time-resolved spectrometer. Would you give the slot to the film with stronger coupling between its molecules? Start with the time axis below the two molecules in [Fig. 1 on page 1 of the Korean worksheet](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-daily-quantum-exercise.pdf#page=1).

When a molecule absorbs light, an electron and the hole it leaves behind can form a bound pair called an exciton. Here the excitation starts on the donor molecule D. We want to know how likely we are to find it on the neighboring acceptor R. The two molecules have equal excitation energies. The model leaves out vibrations, loss of phase coherence and decay. Both candidates have a Hamiltonian of the form H = JX, with coupling J of 20 meV for A and 40 meV for B.

Prepare the donor excitation afresh for each trial. Observe once, either at t₁ or at 2t₁, with probability p = 0.40 of drawing the later time. Choose the film with the higher **probability S of finding the excitation on R at the sampled time**. Would you make the same choice if you changed p? [The worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-daily-quantum-exercise.pdf#page=2).

<details><summary>Compare the scores, build the circuit and check the risk of a ranking error</summary>
<h3>What happens after the excitation reaches the acceptor?</h3>
<p>X exchanges the two states and X² = I. Starting on D gives an amplitude of −i sin(Jt/ℏ) on R at time t, hence a probability of sin²(Jt/ℏ). At t₁ = πℏ/(80 meV) ≈ 25.85 fs, the acceptor probabilities are 0.50 for A and 1 for B. By 2t₁, A reaches 1 while the excitation in B has returned to the donor, leaving the acceptor probability at 0.</p>
<p>Weighting the two times gives S(A) = 0.5 + 0.5p and S(B) = 1 − p. At p = 0.40, A wins by 0.70 to 0.60. The scores tie at p = 1/3 and B leads below that value. Suppose p could be anywhere from 0.30 to 0.50 and a film must lead throughout that range to qualify. Put the choice on hold until you settle how often to observe at each time.</p>
<h3>How often could a ranking go wrong?</h3>
<p>Draw a new time for every shot, apply Rx(2Jt/ℏ) to |0⟩ and estimate S by the fraction of shots that return 1. <a href="https://infant83.io/AI_Tech_Review/archive/files/2026-11-28-classiq-qae-l019-notes-ko.pdf#page=4">Equations (2.3) and (2.4) on PDF page 4 of Classiq lecture 19 (Korean)</a> show how the half angle in the rotation operator sets the circuit angle.</p>
<p>Assume independent, unbiased shots. The supplied bound gives N ≥ ln(80)/(2 × 0.04²) per film to put both estimates within ±0.04 of their targets with at least 95% probability. A sufficient count is 1,370 per film. Charging the fixed cost once for both gives 0.30 + 2 × 1,370 × 0.00040 = 1.396 seconds. That meets the hypothetical 1.50-second deadline. We would use the exact classical calculation here because it takes just 0.030 seconds.</p>
<p>When both estimates meet the tolerance, the gap can shift by up to 0.08. The original gap of 0.10 survives. On page 4 of the worksheet, setting p = 0.38 instead gives true scores of 0.69 for A and 0.62 for B. Suppose A returns 895 ones and B returns 900. The estimates, about 0.6533 and 0.6569, both meet the tolerance, yet B comes out ahead.</p>
<p>How common could that outcome be? Fix p at 0.38 and assume independence across the two sets of shots as well. For B to tie or beat A, the estimated difference B minus A must exceed its true value by at least 0.07. Applying Hoeffding’s inequality (2.7) to the difference between two sample means bounds the probability of a tie or reversal by exp(−1,370 × 0.07²) ≈ 0.00122.<span class="citation">[<a href="#ref-1">1</a>]</span> This is an upper bound under the model. Collecting more shots still leaves the choice of sampling times to the experimenter.</p>
<p>If vibrations or multiple excitations make the classical calculation expensive, repeat the comparison with the same model and sampling rule. Require the hardware to meet the accuracy and confidence targets and beat the classical runtime within 1.50 seconds, including preparation, queueing, error mitigation and postprocessing.</p>
</details>

Lee and colleagues encoded a four-molecule exciton model in two qubits on IBM hardware. The populations from their variational circuit oscillated more slowly than the exact solution predicted.<span class="citation">[<a href="#ref-2">2</a>]</span> If you choose a film by its population at a particular instant, the time of a peak matters even when its height looks right. For transport in larger disordered organic semiconductors, one might also compare against the model of Balzer and Kassal, which allows the excitation to spread over several molecules and couple to vibrations in its surroundings.<span class="citation">[<a href="#ref-3">3</a>]</span>

The [OLED review on optical dephasing](https://infant83.io/AI_Tech_Review/reviews/2026-09-11_weekly-oled-inverse-design-excitonic-reliability/en/) suggests a follow-up for real films. Record the temperature and detection method and test how the contrast between the two signals changes as the molecules lose phase coherence. External quantum efficiency measures how many photons leave the device per electron injected. Compare that quantity separately at the same current density.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1080/01621459.1963.10500830">W. Hoeffding, Probability inequalities for sums of bounded random variables, J. Am. Stat. Assoc. <strong>58</strong>, 13 (1963).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1021/acs.jctc.1c01296">C.-K. Lee, J. W. Z. Lau, L. Shi, and L. C. Kwek, Simulating energy transfer in molecular systems with digital quantum computers, J. Chem. Theory Comput. <strong>18</strong>, 1347 (2022).</a></li>
<li id="ref-3"><a href="https://doi.org/10.1021/acs.jpclett.2c03886">D. Balzer and I. Kassal, Mechanism of delocalization-enhanced exciton transport in disordered organic semiconductors, J. Phys. Chem. Lett. <strong>14</strong>, 2155 (2023).</a></li>
</ol>

## Preparation and verification

The worksheet is dated December 20, 2026. AEDAUT prepared the bilingual guides and checked the sources on December 21. The team compared the three original pages with the public edition and independently reproduced the calculations classically. Page 4 adds a ranking reversal example. The web solution adds a probability bound. The parameters and runtimes are illustrative. No film or quantum processor was tested for this exercise. ADOPT supported publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
