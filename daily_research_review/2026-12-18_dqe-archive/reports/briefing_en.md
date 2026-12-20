An insurer can raise its reinsurance limit by KRW 4 billion for an extra KRW 220 million a year. Is it worth paying? Pick an annual loss in [Fig. 1 on page 1 of the Korean PDF](https://infant83.io/AI_Tech_Review/archive/files/2026-12-18-daily-quantum-exercise.pdf#page=1). The vertical gap between the solid and dashed lines is **the extra amount the insurer would recover**. Each unit on either axis is KRW 100 million.

In this 15-minute exercise, a fictional insurer has annual aggregate excess of loss coverage. The insurer adds up losses over the year before applying the threshold.<span class="citation">[<a href="#ref-1">1</a>]</span> Both contracts reimburse losses above KRW 4 billion. Contract A pays at most KRW 6 billion and B at most KRW 10 billion. Compare the premium plus expected retained losses, ignoring capital costs, discounting and taxes.

Annual losses of KRW 2, 6, 12 and 18 billion have probabilities of 70%, 20%, 8% and 2%, respectively. Weight each vertical gap by its probability and add them up. Would you make the same choice if some probability shifted from the largest loss to the smallest? The [worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2026-12-18-daily-quantum-exercise.pdf#page=2).

<details><summary>Check the extra recovery, the contract choice and the uncertainty</summary>
<h3>Estimating the difference directly</h3>
<p>Both contracts pay the same amount in the first two cases. B pays an extra KRW 2 billion on a loss of KRW 12 billion and an extra KRW 4 billion on a loss of KRW 18 billion. In millions of won, the expected extra recovery is 0.08 × 2,000 + 0.02 × 4,000 = 240. After the extra premium of 220 million won, B reduces expected annual net cost by 20 million won.</p>
<p>Divide the extra recovery D by its maximum of KRW 4 billion. Prepare two qubits indexing the four losses with amplitudes equal to the square roots of their probabilities. For each loss, set the probability of reading 1 on an auxiliary qubit to the scaled recovery. At a loss of KRW 12 billion, that probability is 1/2 and the corresponding conditional amplitude is 1/√2. Across all four losses the probability of reading 1 is 240/4,000 = 0.060.</p>
<p>Assume a quantum amplitude estimation (QAE) procedure whose intervals have 95% coverage over repeated trials and a half-width of 0.003. For the examples shown here, we place the center at the exact answer. Scaling [0.057, 0.063] back to money gives 228 to 252 million won. Even the lower endpoint exceeds the extra premium. Estimating each recovery separately, scaled by its own limit, gives a worst-case half-width of (6,000 + 10,000) × 0.003 = 48 million won when both intervals cover their targets. The range of 192 to 288 million won contains the extra premium. Two individual 95% intervals have joint coverage of at least 90% without assumptions about dependence.</p>
<h3>When the exact calculation favors a contract but the interval cannot settle the choice</h3>
<p>Reduce the probability of the largest loss from 2% to 1.75% and raise the probability of the smallest to 70.25%. The expected extra recovery is now 230 million won. B still saves 10 million won in expectation. A fresh estimate under the same centering and width assumptions gives a range of 218 to 242 million won, which straddles the premium.</p>
<p>The expected costs tie when the largest loss has probability 1.50%. Moving probability δ from a case with 4,000 million won in extra coverage to one with none reduces the expected extra recovery by 4,000δ million won. Solving 240 − 4,000δ = 220 gives δ = 0.005, or 0.50 percentage points. A larger shift favors A.</p>
<p>With the assumed timings, one QAE estimate takes 0.60 + 400 × 0.002 = 1.40 seconds. Paying setup twice for two serial estimates takes 2.80 seconds in total, beyond the 1.50-second deadline. For the original distribution, choose B using the exact classical weighted sum. It takes 0.04 seconds for four rows.</p>
</details>

In [Fig. 3 of our quantum algorithms review](https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/#fig-3), the target is the probability of reading an optimal solution from a prepared state. Here the same idea lets us estimate a monetary expectation. Try substituting the difference in recoveries for the payoff in Eqs. (18) and (19) on [page 10 of Classiq finance lecture 36, in Korean](https://infant83.io/AI_Tech_Review/archive/files/2026-12-20-classiq-qae-l036-notes-ko.pdf#page=10). Use the largest extra recovery as the scale, set the discount factor to one and use the annual loss probabilities in place of the lecture’s pricing probabilities.

Woerner and Egger tested a Treasury bill model on IBM quantum hardware and simulated a two-asset model.<span class="citation">[<a href="#ref-2">2</a>]</span> The runtimes and precision here are hypothetical. For a larger portfolio, one could benchmark against a classical calculation that applies both contracts to each sampled loss. Before investing in a narrower interval, check whether the choice changes across plausible probabilities of a large loss supported by historical data.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://www.soa.org/globalassets/assets/files/edu/2019/fall/girr-supplement-friedland.pdf">J. Friedland, Fundamentals of General Insurance Actuarial Analysis 2019 Supplement (Society of Actuaries, 2020), Appendix H, Secs. H.4.3 and H.4.4, pp. 38–39.</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41534-019-0130-6">S. Woerner and D. J. Egger, Quantum risk analysis, npj Quantum Inf. <strong>5</strong>, 15 (2019).</a></li>
</ol>

## Preparation and verification

The original issue is dated 2026-12-18. The web edition and additional source checks are dated 2026-12-20. AEDAUT checked the recovery curves and table across the three original pages, reviewed both guides and independently reproduced the calculations classically. Page 4 of the public PDF and the web solution add a sensitivity example. No actual insurance data or quantum hardware were used. ADOPT supported registration and publication checks. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
