Gravity from a foreground galaxy can bend light from a more distant one, stretching its image into an arc. A team tested whether a quantum classifier could spot strong gravitational lensing in 165 simulated images. With a coarse encoding of the pixels, it got 97 right. With an exact encoding, it got 97 right again <span class="citation">[<a href="#ref-1">1</a>]</span>.

The team reduced each image to 16 × 16 pixels and normalized the intensities to form the amplitudes of an eight-qubit state. They approximated that state with a matrix product state. Raising its bond dimension from 2 to 16 brought mean fidelity on the training images from 0.746 to 1.000. For each image, fidelity is the squared magnitude of the overlap between the exact and approximate states of the downsampled image. It gives no special weight to a faint arc that might distinguish a lens.

At bond dimensions of 2, 4, 8 and 16, the classifier got **97, 98, 96 and 97 images right**, respectively. We recovered these counts from the test accuracies in Table II. The matching totals at the two ends leave open which lenses each model missed <span class="citation">[<a href="#ref-1">1</a>]</span>.

In an earlier review, we asked how much useful information extra qubits carry <span class="citation">[<a href="#ref-2">2</a>]</span>. Here we can hold the inputs fixed and change the model that makes the final call. The team reduced features from a frozen convolutional neural network to eight principal components. Given those same inputs, logistic regression, a multilayer perceptron and a variational quantum circuit each achieved 92.7% test accuracy <span class="citation">[<a href="#ref-1">1</a>]</span>. The comparison used a single data split and noiseless circuit simulation. For a follow-up observing campaign, we would first give all three models the same false-positive budget and ask how many lenses each found that the other two missed.

## References

<span id="ref-1">[1]</span> F. Farsian, F. Schillirò, A. Bulgarelli, C. Burigana, V. Cardone, M. Meneghetti, G. Murante, N. Parmiggiani, A. Rizzo, G. Sarracino, R. Scaramella, V. Testa, T. Trombetti, and F. R. Vitello, Quantum Machine Learning for Strong Gravitational Lens Finding: A Study of Image Encodings, [arXiv:2612.39224v1](https://arxiv.org/abs/2612.39224v1) (2026), Tables I and II and Sec. VI F.

<span id="ref-2">[2]</span> H.-J. Kim, Designing the full cost of quantum computation, [Agentic Tech Review Letters](https://infant83.io/AI_Tech_Review/reviews/2026-09-09_quantum-resource-aware-workflows/en/#section-4-power-grid-learning-useful-information-in-added-qubits) (2026), Sec. 4.

## Authorship and verification

The source issue, both commentaries and the additional evidence check are dated December 29, 2026. The editorial team (AEDAUT) compared both source editions and checked the counts against the reported accuracies and test set size. A second AI agent independently checked the paper and its interpretation. We did not rerun the simulations or test reader comprehension. The model used to produce the source issue is unknown. {{AI_MODEL_DISCLOSURE}} Hyun-Jung Kim is the responsible editor. [Methods and disclosure](https://infant83.io/AI_Tech_Review/methods/)
