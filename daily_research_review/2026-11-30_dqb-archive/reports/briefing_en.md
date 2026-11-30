Of 30 starting solutions returned by a photonic device for a 35-asset allocation problem, 27 reached a best-known value after classical search. Applying the same search to uniformly random starts brought 26 of 30 to that value. The test used synthetic data, 0–3 lots per asset and no total-capital constraint. Hegade and colleagues provide a concrete control for assessing what a useful starting solution contributes.<span class="citation">[<a href="#ref-1">1</a>]</span>

The objective contains third- and fourth-order terms describing joint variation among assets. An annealer restricted to quadratic objectives would need auxiliary variables and penalties. The hybrid photonic–electronic Dirac-3S device accepts higher-order terms directly; electronic feedback adjusts subsequent optical losses using photon-number measurements. Its returned solutions also involve an undisclosed internal correction. They therefore need to be distinguished from the classical search subsequently added by the authors.<span class="citation">[<a href="#ref-1">1</a>]</span>

After inspecting the results, the authors designed moves that change up to three asset holdings together. Successful device-seeded searches took 1–8 steps, versus 12–20 for successful random-seeded searches. This motivates examining whether the device supplies useful starting points. These counts alone do not establish which source of starting solutions is more likely to succeed. A speed comparison would need the time spent evaluating candidates and calling the device. The target is a best-known value rather than a certified global optimum.<span class="citation">[<a href="#ref-1">1</a>]</span>

In the 28 November QSSD briefing, quantum circuits supplied candidates that classical bit flips improved. The present study adds a controlled change of starting solutions. In both cases, keeping the follow-up rules and target fixed helps identify the candidate generator's contribution. Resources needed to represent a higher-order objective and the ability to reach a target within a common time budget are separate outcomes worth measuring.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://arxiv.org/abs/2611.34429v1">N. N. Hegade, P. Chandarana, S. Wagner, B. Qawami, and W. Dyk, Native higher-order optimization with entropy quantum computing, arXiv:2611.34429v1 (2026).</a></li>
<li id="ref-2"><a href="https://infant83.io/AI_Tech_Review/briefings/2026-11-28/en/">H.-J. Kim, Quantum Optimization by Updating 152 of 10,000 Variables, Agentic Tech Review Letters (28 November 2026).</a></li>
</ol>

## Authorship and verification

AEDAUT's root reviewed the text and figure on both original DQB pages and the earlier bilingual QSSD editorial before writing. An independent source reviewer checked relevant v1 text, Tables II–VI, methods and timing appendices of Hegade and colleagues. Two other reviewers' GAS-SCF and TyxonQ source and pinned-code checks are distinguished in the public PDF and interest-map records; the three studies are not combined into one experimental result. The accompanying record specifies independent checks of the paired text, titles and separate summaries. The issue date, web authoring date and additional evidence cutoff are 30 November 2026. No new device, optimization or electronic-structure experiment, separate human review or reader study was conducted. {{AI_MODEL_DISCLOSURE}} This record covers AEDAUT's public editorial work, not the original DQB's external authorship model.
