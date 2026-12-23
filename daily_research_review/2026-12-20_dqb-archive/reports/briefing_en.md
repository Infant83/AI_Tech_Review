Follow a wire to its two ends. If they sit in different districts, count the wire as crossing the boundary. As we vary the partition, how many of 1,996 wires will cross on average? Add up the crossing probabilities, one wire at a time.

Nguyen counted the qubits needed for this calculation on a Barabási–Albert graph with 1,000 vertices and 1,996 edges.<span class="citation">[<a href="#ref-1">1</a>]</span> Trace a single edge backward through two layers of the quantum approximate optimization algorithm (QAOA). Only vertices within two hops can affect its score. After the first mixing layer we can measure a neighbor one hop away without changing the edge’s cut probability. Its recorded bit controls a later phase rotation, freeing the qubit for another neighbor after a reset.

With the outer shell already represented by classical bits, keeping all inner neighbors live at once takes up to 140 qubits. Scheduling them in turn brings the peak across edges down to six.<span class="citation">[<a href="#ref-2">2</a>]</span> On an edge with 138 neighbors, one endpoint may have to stay coherent through as many as 138 rounds of measurement and reset. On a device, I would start by timing those rounds.

The [triangle example](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/) illustrates what these small circuits can tell us.<span class="citation">[<a href="#ref-3">3</a>]</span> In separate trials, we can see each of the three sides cut. We cannot stitch those successes into a coloring that cuts all three at once. Even with the **expected score** in hand, we still need a way to produce one consistent assignment of all 1,000 vertices.

## References

<span id="ref-1">[1]</span> Q. C. Nguyen, Early measurement and truncation of QAOA light cones: Exact rules and worst-case error bounds, [arXiv:2612.26572v1](https://arxiv.org/abs/2612.26572v1) (2026).

<span id="ref-2">[2]</span> Q. C. Nguyen, Early measurement and truncation of QAOA light cones, v1.0, [registers_output.txt](https://github.com/ChuongQuoc1413017/qaoa-lightcone-truncation/blob/v1.0/results/registers_output.txt), commit d7c30f2db8ca (2026).

<span id="ref-3">[3]</span> H.-J. Kim, The Physics Behind Quantum Circuits, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/) (2026).

## Authorship and verification

The source issue is dated December 20, 2026. The editorial team (AEDAUT) wrote this commentary and checked the evidence on December 21, 2026. We checked both editions against Theorem 3, Table 2 and the author’s published register counts. These are resource estimates. We did not time a device. An independent agent checked the central comparison. We did not reproduce the study or conduct a human reader study. The original issue’s production model is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/).
