An extra inspection costs KRW 10,000. Missing one defective wafer costs KRW 100,000. **How far can the team lower the score threshold to catch more defects if it can inspect at most twelve wafers?**

Read the defective and good wafer counts in each score band on [page 1 of the exercise](https://infant83.io/AI_Tech_Review/archive/files/2027-01-01-daily-quantum-exercise.pdf#page=1). Every wafer sent back incurs a fee. Among wafers that bypass inspection, only defective ones incur a loss. The team has ten seconds to select wafers from a synthetic batch of 100. It can set the threshold to either 0.4 or 0.7, so a whole band enters or leaves the list together. The [worked solution starts on page 2](https://infant83.io/AI_Tech_Review/archive/files/2027-01-01-daily-quantum-exercise.pdf#page=2).

In a study of real wafer maps, researchers designed features that preserved pattern information under rotation and changes in scale.<span class="citation">[<a href="#ref-1">1</a>]</span> Here the team must decide which wafers to inspect. A quantum kernel measures how closely the state encoding a wafer resembles the state encoding a training example called a support vector. Researchers estimated this similarity on a superconducting processor using artificial data.<span class="citation">[<a href="#ref-2">2</a>]</span> A classical computer takes a weighted sum of the three kernel values and adds an intercept to obtain the score. More independent measurements reduce the standard error of each estimate, but the inspection team has to wait longer for its list.

<details><summary>Check the costs, measurement budget and deployment decision</summary>
<h3>What does one more band buy?</h3>
<p>In units of KRW 10,000, R reinspections and M missed defects cost R + 10M. At 0.7 the team checks seven wafers and misses one defective wafer, costing KRW 170,000. Lowering the threshold to 0.4 adds seven checks and catches one more defect. This brings the cost to KRW 140,000. It saves KRW 30,000 but requires at least 14 slots. The classical radial basis function support vector machine (RBF-SVM) checks eight, misses one and costs KRW 180,000.</p>
<h3>How many shots fit into ten seconds?</h3>
<p>Prepare two qubits in 00, apply the wafer feature circuit and then the inverse feature circuit for a support vector. Estimate the kernel from the frequency of 00 as in <a href="https://arxiv.org/pdf/1804.11326#page=3">Fig. 2(c)</a>. Pairing 100 wafers with three support vectors gives 300 pairs. At 256 sequential shots per pair, the batch needs 76,800 shots. At 0.10 ms per shot, it takes 10.68 seconds including three seconds of overhead. With a uniform allocation, 233 shots per pair take 9.99 seconds and 234 take 10.02. For independent shots and a kernel strictly between zero and one, the standard error at 233 shots is about 1.048 times that at 256.</p>
<h3>When one wafer crosses the threshold</h3>
<p>At 0.7, hold all other decisions fixed. Adding one good wafer erases the cost advantage. Dropping one defective wafer leaves six inspections and two misses, costing KRW 260,000. The score bands do not tell us how close each score lies to the threshold. We cannot assume that fewer shots preserve the list. For now, use the classical model, which returns its list in 0.6 seconds.</p>
</details>

In [Lesson 7 on OLED molecules](https://infant83.io/AI_Tech_Review/lectures/dqe-2026-11-24/en/), changing the kernel shifted the predicted hole reorganization energy. Here, equal shifts in score can have very different costs depending on which wafers cross the threshold. In a hardware trial, keep the production list in use and generate a second list alongside it. For each lot, record the latency and verify the labels of all wafers. Compare the costs of the wafers on which the two lists disagree.

## References

<ol class="reference-list">
<li id="ref-1"><a href="https://doi.org/10.1109/TSM.2014.2364237">M.-J. Wu, J.-S. R. Jang, and J.-L. Chen, Wafer map failure pattern recognition and similarity ranking for large-scale data sets, IEEE Trans. Semicond. Manuf. <strong>28</strong>, 1 (2015).</a></li>
<li id="ref-2"><a href="https://doi.org/10.1038/s41586-019-0980-2">V. Havlíček, A. D. Córcoles, K. Temme, A. W. Harrow, A. Kandala, J. M. Chow, and J. M. Gambetta, Supervised learning with quantum-enhanced feature spaces, Nature <strong>567</strong>, 209 (2019).</a></li>
</ol>

## Authorship and verification

The exercise and guide are dated January 1, 2027. AEDAUT reviewed both pages and independently checked the counts, costs, shot budget and standard errors. The guide adds the two single-wafer comparisons. The scores come from a synthetic, ideal statevector example. Costs and times are assumptions. No production lots or quantum hardware were tested for this exercise. No separate human review was recorded.

{{AI_MODEL_DISCLOSURE}}
