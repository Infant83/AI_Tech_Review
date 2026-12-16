The stage carrying a thin film has just stopped. Before the next inspection, the operator needs to know how far the mirror on the stage is from its target position. The 0.90-second clock includes preparing the light source and stabilizing the interferometer.

Allow 15 minutes for [the problem and Fig. 1 on page 1 of the Korean PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-12-daily-quantum-exercise.pdf#page=1). [Solutions start on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-12-daily-quantum-exercise.pdf#page=2). Both instruments have hypothetical specifications.

The curves cross at the center of the plot. If the mirror moves slightly, which curve shows the larger change in the fraction of outcomes labeled “+”? A steep slope makes a small displacement easier to see. But the two-photon instrument loses an entire observation if it misses either photon. Keep separate counts of **photons sent and usable observations**.

<details><summary>Check the calculations and the equipment decision</summary>
<h3>For the same number of incident photons</h3>
<p>At the origin both “+” probabilities are ½. Their slopes with respect to the round-trip phase φ are 0.50 rad⁻¹ for the laser interferometer (C) and 0.90 rad⁻¹ for the two-photon interferometer (Q). The relative phase in Q is 2φ, but the fringe visibility is 0.90, so the slope ratio is 1.8. The phase periods are 2π and π, respectively. An auxiliary sensor restricts the measurement to |φ| &lt; 0.10 rad, where each signal corresponds to a unique displacement.</p>
<p>Approximate the number of usable observations by its expectation M. The standard error of the fraction at the origin is 1/(2√M). Divide by the slope and multiply by 50 nm/rad to obtain the standard deviation of the displacement estimate. Of 10,000 incident photons, C detects 8,000 on average. Q receives 5,000 pairs and retains 5,000 × 0.80² = 3,200 intact pairs on average. The standard deviations are 0.559 nm for C and 0.491 nm for Q.</p>
<h3>For the same precision requirement</h3>
<p>Rounding the required inputs up to whole units, a standard deviation of at most 0.60 nm takes 8,681 photons for C or 3,349 pairs for Q. C takes 0.15 + 8,681/20,000 = 0.58405 s. Q takes 0.30 + 3,349/5,000 = 0.9698 s. Q can send only 3,000 pairs by the deadline, giving a standard deviation of 0.634 nm. Keep C under these assumptions.</p>
<h3>Two specifications for a new source</h3>
<p>Hold efficiency, visibility and overhead fixed. To meet the deadline Q needs at least 3,349/0.60 pairs per second, or 5,582 at a whole-number rate. To finish before C, Q must collect the pairs in less than 0.58405 − 0.30 = 0.28405 s. The rate must exceed 3,349/0.28405 pairs per second. The smallest whole-number rate is 11,791 pairs per second. The editorial team calculated this second threshold.</p>
<p>These local estimates use the expected sample size at the origin. The observed count fluctuates between runs. If a brighter source emits multiple pairs together often enough to lower visibility, recalculate the required number of pairs.</p>
</details>

A field trial could repeatedly apply a calibrated displacement and randomize the order of the two instruments. Record the spread of the readings, the offset of their mean from the reference and the fraction of runs that miss the deadline, including retries. The US National Institute of Standards and Technology (NIST) compares a test interferometer with a reference instrument and tracks drift in the zero reading over time.<span class="citation">[<a href="#ref-1">1</a>]</span>

Slussarenko and colleagues measured a phase shift due to birefringence. They analyzed three detection outcomes and accounted for photon loss. Their phase uncertainty fell below the shot-noise limit for the same number of independent photons used without loss.<span class="citation">[<a href="#ref-2">2</a>]</span> The exercise uses two outcomes for pairs in which both photons are detected. The time needed to return a displacement reading on an inspection line remains a separate experimental question.

[Figure 1 in the quantum circuits review](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/) and [Eq. (L1-6) on page 2 of the Korean photonics notes](https://infant83.io/AI_Tech_Review/archive/files/2026-11-27-photonic-fault-tolerant-computing-l001-notes-ko.pdf#page=2) show how recombining two amplitudes converts a relative phase into an outcome probability. Compare the slope of that cosine curve at the origin with the sine curve in this exercise to see why the operating point matters.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://www.nist.gov/publications/test-and-calibration-displacement-measuring-laser-interferometers">J. A. Stone, Jr., Test and calibration of displacement measuring laser interferometers, in Proceedings of the 3rd International Conference on Mechanical Metrology (CIMMEC III), Gramado, Brazil (2014).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41566-017-0011-5">S. Slussarenko, M. M. Weston, H. M. Chrzanowski, L. K. Shalm, V. B. Verma, S. W. Nam, and G. J. Pryde, Unconditional violation of the shot-noise limit in photonic quantum metrology, Nat. Photonics <strong>11</strong>, 700 (2017).</a></li>
</ol>

## Authorship and verification

The issue is dated 2026-12-12. The web edition and additional source checks are dated 2026-12-16. AEDAUT reviewed the three original pages, the plot and both guides, independently checking sample counts, precision and timing by classical calculation. We checked the calibration procedure in the [NIST paper](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=916311) and how the [author manuscript](https://arxiv.org/abs/1707.08977v2) accounts for losses and detection events. Page 2 clarifies the slope ratio and the output used for parity. Page 4 documents the edits. We ran no physical instrument or quantum processor. ADOPT supported registration and publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
