Running a disentangling circuit backwards gives a state-preparation circuit. Which qubit pair should be acted on first to keep it short? Tashev and colleagues’ policy uses all two-qubit reduced density matrices instead of the full wavefunction to choose the next gate location. The gate itself is calculated by diagonalizing the selected density matrix.<span class="citation">[<a href="#ref-1">1</a>]</span>

Once trained in a classical simulator, the policy is reused on new initial states. Across 1,000 six-qubit Haar-random states, the mean number of two-qubit gates fell from about 72 for a greedy policy to about 56 for RL. Both use a stopping threshold of 10⁻³ for the largest single-qubit entropy. This numerical comparison does not establish the same reduction in hardware time or total measurement cost.<span class="citation">[<a href="#ref-1">1</a>]</span>

A four-qubit trapped-ion experiment provides a different kind of evidence. The policy was tested on Bell–Bell, GHZ, W and shallow-circuit states. Measured entropies differed from noiseless calculations using the same gates. For a noisy state, single-qubit entropy also includes mixedness: its decline alone does not certify that the full state has become a pure product state. The 16-qubit results are classical simulations of structured, weakly entangled state families.<span class="citation">[<a href="#ref-1">1</a>]</span>

Finding useful operation sequences from local information matters for state preparation and adaptive control. The next comparison must include measurement. Each two-qubit density matrix requires several Pauli settings, and states are prepared again as the circuit grows. A proposed follow-up review will examine how policy reuse depends on the state family, noise, connectivity and total measurement budget. The PDF also compares superconducting-noise theory, conditional mechanical variance and complex zeros of bosonic wavefunctions.

## References

<ol class="reference-list"><li id="ref-1">P. Tashev, S. Petrov, M. T. Diaz, F. Metz, A. M. Green, N. M. Linke, and M. Bukov, <a href="https://doi.org/10.1103/byp8-29dg">Reinforcement learning to disentangle multiqubit quantum states from partial observations</a>, Phys. Rev. X <strong>16</strong>, 041069 (2026).</li></ol>

## Writing and verification

AEDAUT read the final abstract, introduction, main results, hardware/QST appendices and selected tables. Non-author reviewers cross-checked the science, editions and bilingual meaning. This does not constitute reading every appendix, proof and dataset in the 43-page paper or running the original code. The public GitHub repository was distinguished from the restricted final data/model archive. The PDF records the detailed sources, figures and access scope. The issue, main evidence cutoff and paper’s online date are December 7; earlier preprints are distinguished. No separate human line-by-line review is recorded. {{AI_MODEL_DISCLOSURE}}
