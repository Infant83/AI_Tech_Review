The buses are about to leave. Every new schedule assigns someone to drive two buses at once. If yesterday’s schedule still works, you can send the buses out on time. Finding your first feasible schedule and cutting the cost of one you already have call for different tests.

Ou studied constrained optimization problems with 156 binary variables on three IBM quantum processors.<span class="citation">[<a href="#ref-1">1</a>]</span> In our [Korean review of circuit optimization](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_classiq-ashn-circuit-compression/), we looked at how extra ancilla qubits could reduce the number of two-qubit gates.<span class="citation">[<a href="#ref-2">2</a>]</span> Here, synthesizing two rotations of the same mixer together instead of separately cut the total controlled-Z (CZ) count across 36 circuits from 2,504 to 2,060. What would that saving mean for our dispatcher?

Ou split each circuit’s 4,096 recorded shots into consecutive blocks of 64. Of the 2,304 blocks per method, 927 yielded no feasible solution with separate synthesis. That count fell to 866 with joint synthesis. An empty block scored 1, the same as the worst feasible solution. An optimum scored 0. Among blocks with a feasible solution, the best solution’s normalized gap from the optimum averaged about 0.43 for each method. The two sets of successful blocks differed.

Now keep the same feasible starting solution as a candidate alongside all 4,096 shots. The mean gap difference, joint minus separate, was +0.00214. The 95% confidence interval across 12 problem-generation seeds ran from −0.00823 to +0.01252, leaving the direction of the effect uncertain. Before replacing yesterday’s schedule, I would ask how often the search actually beat its cost.

## References

<span id="ref-1">[1]</span> C.-H. Ou, Eigenstate-Aligned Constraint-Typed Quantum Mixers for Hardware-Aware Constrained Optimization, [arXiv:2612.35036v1](https://arxiv.org/abs/2612.35036v1) (2026).

<span id="ref-2">[2]</span> H.-J. Kim, 양자 회로 최적화는 왜 필요한가: Classiq와 AshN을 대표 사례로 (in Korean), [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-08-27_classiq-ashn-circuit-compression/) (2026).

## Authorship and verification

The source issue and commentary are dated December 23, 2026. That day the editorial team (AEDAUT) checked both editions against Eq. (24), Table IV and the analysis that follows it, and Supplementary Sections S5 and S6 of the preprint. An independent agent checked the figures and aggregation rules. The bus example is hypothetical. We did not replicate the experiment or conduct a human reader study. The source issue’s production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
