# Photonic Quantum Sampling and Generative AI: Can Starting Distributions Change Molecular Design?

<p class="dek">In 10,000 attempts, a generator trained on samples from a photonic device produced 642 more distinct, valid molecular graphs on average than one trained on Gaussian inputs. A third entry in the same table, a classical simulation of photon interference, helps explain what that gain means.</p>

<p class="kicker">TECH REVIEW · October 23, 2026 · Quantum optics, generative models, and molecular design</p>

<figure class="hero"><img src="hero.webp" alt="Two rows in which different patterns of light and dots pass through identically shaped transformations to produce different folded-ribbon candidates"><figcaption>Each row represents a separate training run with the same architecture and a different input distribution. The ribbons stand for candidates awaiting evaluation. AI-generated conceptual illustration.</figcaption></figure>

## 1. Why does molecular generation begin with random numbers?

Give a molecular generator 10,000 attempts. How many different molecules will it propose? A graph with too many bonds to a carbon atom can fail a chemical validity check. A valid molecule that appears a hundred times still takes up just one line on the shortlist. The length of that list is the first number I look for.

One influence on that list is easy to overlook. A generator starts with a vector of random numbers. No individual number tells us where to put an atom. Yet the generator repeatedly encounters some combinations of numbers more often than others as it learns.

Bacarreza and colleagues built these vectors from photon counts at the outputs of an optical circuit. Interference changes which counts occur together, shaping their **joint probability distribution**. The authors trained a separate classical neural network of the same architecture for each starting distribution. In their QM9 experiment on small molecules, the model trained on samples from a physical photonic processor produced a longer list than the model trained on Gaussian inputs. [1]

How much of that gain requires an optical device? The authors included a model trained on a classical simulation of photon interference in the same table. A two-photon example will help us read the three results together.

Mervin Praison’s account of a talk by Richard Murray prompted this review. I followed one thread from the talk into the ICML 2026 paper and its public code, tracing how a quantum device supplies inputs to a classical generator. [1, 2, 3]

## 2. Why the starting point can leave a trace in the result

In a molecular graph, nodes represent atoms and edges represent bonds. Random connections can violate valence rules. Even a graph that meets those rules may look quite unlike the small organic molecules in the training data. A generator has to learn where graphs resembling the training examples concentrate in this vast space. [4, 5]

A generative adversarial network (GAN) trains a generator and a discriminator together. The generator produces candidates, while the discriminator learns to distinguish generated results from training data. The generator is updated to reduce that difference. The input number vector is called a latent variable, and the probability law from which it is drawn is the latent distribution. A simple Gaussian distribution is a common starting point, but there is no requirement to use one fixed starting distribution. [6]

In compact notation,

$$
z\sim P_Z,\qquad x=g_\theta(z),\qquad P_X=(g_\theta)_\#P_Z.
$$

Here \(z\) is the input number vector, \(P_Z\) the starting distribution, and \(g_\theta\) the generator with learned parameters \(\theta\). The generated result is \(x\). The final expression denotes the output distribution obtained by passing the starting points through the generator. The same starting point can be sent to different destinations by different trained generators, and generators of the same kind can learn different parameters depending on which starting points they encounter and how often.

Imagine training a network to draw seven clusters of points in a plane. If most inputs lie near a single center, the generator has to distribute them among seven destinations. If the inputs already fall into several groups, it faces a different mapping problem. Which mapping is easier to learn depends on the arrangement of those groups, the size of the network and the time available for training. We will return to these seven clusters.

The quantum processor’s role in the diagram ends when it supplies a sample. A classical computer trains the generator and produces the molecular candidates. Since training starts afresh for each distribution, changing the inputs can also change the learned weights. [1]

<figure><img src="sampling_pipeline_en.svg" alt="Classical or photonic quantum latent samples enter a classical generator, after which the generated candidates are evaluated with separate metrics"><figcaption>The optical device supplies input samples. A classical computer trains a generator for each distribution and evaluates the results under common criteria. [1, 3]</figcaption></figure>

## 3. Two photons reveal a different probability rule

What is special about samples produced by photons? Consider the smallest example: one photon entering each input of an ideal 50:50 beam splitter, which divides light equally. If the two photons can be distinguished, their paths can be counted independently. They leave through separate outputs half the time, while the two possibilities in which both leave through the same output each have probability one quarter.

Now let the photons arrive together, indistinguishable in polarization, spectrum and every other relevant degree of freedom. Two alternatives could put one photon in each output. Both photons could be transmitted or both could be reflected. At an ideal balanced beam splitter the corresponding amplitudes have equal magnitude and opposite signs, so they cancel. The photons emerge together, with a probability of one half for each output port. This is ideal Hong–Ou–Mandel interference. [7]

<figure><img src="hom_interference_en.svg" alt="Comparison of the probabilities of three photon-number outputs of a beam splitter for distinguishable and completely indistinguishable photons"><figcaption>One photon enters each input of an ideal lossless 50:50 beam splitter. When the photons are indistinguishable and their wave packets overlap fully, the coincidence probability falls to zero. [7]</figcaption></figure>

With more output ports, the number vector becomes an occupation-number vector recording how many photons appear at each port. For indistinguishable photons in an ideal linear optical system, calculating output probabilities involves a matrix function called the permanent, which sums amplitudes associated with different paths. Research on the computational complexity of boson sampling asks when drawing approximate samples from such a distribution is difficult for a classical computer. The hardness claims depend on the circuit family, errors, photon loss, and assumptions in computational complexity. They do not guarantee that a particular small circuit cannot be calculated classically. [1, 8]

Look at either output alone. The mean count is one photon in both experiments. Read the two outputs together and the probability of (1, 1) has fallen from one half to zero. The joint outcome reveals what the means conceal. This is why the authors also simulated light travelling through an optical network with distinguishable photons. [1]

## 4. When a complex starting distribution remains complex at the output

A quantum input distribution does not necessarily leave its properties intact at the output. A generator that maps every input to the same number makes the point immediately: all the input’s complex structure disappears during the transformation. The theory must therefore first establish which generators preserve information about the starting point.

Section 3 and Appendix A of the ICML paper place conditions on an efficiently computable generator and its inverse. The starting point must be recoverable efficiently from the output, and Lipschitz conditions are needed to prevent small output errors from being amplified uncontrollably by the inverse transformation. The theory begins with a family of distributions that can be sampled efficiently with quantum computation but are assumed not to admit efficient classical approximate sampling. The inverse function’s Lipschitz constant must also be controlled uniformly across problem sizes. Under these conditions, if the output could be sampled easily by a classical computer, the inverse transformation would also make the original quantum distribution easy to sample. [1]

The theorem concerns the cost of sampling as a problem grows. Increasing the number of valid molecules on QM9 calls for a different ability. What matters here is which patterns in the training data the generator can learn in the time available.

A starting distribution can make some patterns easier to learn. The paper describes this as an inductive bias. Think of the seven clusters again and how much it could help if groups in the input lined up with groups in the target. A classically generated distribution could have this property too. [1]

## 5. What the extra 642 graphs represent

QM9 contains small organic molecules with at most nine nonhydrogen atoms. The authors used a modified MolGAN generator to attempt 10,000 molecular graphs. In Table 4, **# Valid** counts distinct graphs that pass the chemical validity checks. **# Novel** counts the subset also absent from the training set. [1, 4, 5]

Two lists of similar length can contain very different kinds of molecules. The Fréchet ChemNet Distance (FCD) compares means and covariances after embedding the generated molecules and a reference set in the feature space of the ChemNet network. Smaller values indicate a closer match in those features. [9]

The PT-2 samples yielded **1,962 ± 75** distinct, valid graphs on average, compared with **1,320 ± 53** for Gaussian inputs. The difference is 642. Restrict the count to molecules absent from training and the means become 1,084 ± 45 and 768 ± 35, a difference of 316. Each uncertainty is the standard error of the mean across 20 training seeds. The hardware runs reused samples collected from a single optical circuit setting. [1]

<figure><img src="qm9_results_en.svg" alt="Redrawn reported values comparing valid, unique molecule counts and FCD for five latent distributions in the QM9 experiment"><figcaption>Means and standard errors from Table 4 of the ICML paper, replotted for 32-dimensional inputs, 10,000 attempts and 20 training seeds. Higher counts of distinct valid molecules and lower FCD are preferable. [1]</figcaption></figure>

Divide 642 by the Gaussian baseline of 1,320 and the increase is 48.6%. Divide by all 10,000 attempts and the yield rises from 13.20% to 19.62%, a gain of 6.42 percentage points. The 32-dimensional distinguishable-photon simulation yielded 1,638 ± 102. Against that row, the difference is 324 graphs, or 19.8%. These percentages use the published means. I had no paired seed-level observations from which to estimate confidence intervals for the ratios.

The second row of Table 4 deserves a closer look. A classical simulation of interfering photons yielded **1,903 ± 66** graphs. FCD was also close, at 1.414 ± 0.07 for the simulation and 1.410 ± 0.07 for PT-2, compared with 1.823 ± 0.07 for Gaussian inputs. Appendix E.2 reports 20 sets of circuit parameters for the 32-dimensional boson sampler simulation. The PT-2 data came from one fixed circuit. At this size, simulating the photon statistics gave similar means to using the device. The table leaves open both statistical equivalence and the cost of simulating larger circuits. [1]

## 6. Changing the circuit and the training conditions

In Table 8 of Appendix H the authors simulated a 1–3–9 circuit with three different delay lengths. The PT-2 in Table 4 used a 1–1 circuit with two equal delays. For Table 8 they raised the learning rate tenfold, set the probability of augmenting the data by permuting atom order to 0.2 and cut training from 20,000 steps to 10,000. FCD was 1.554 for Gaussian inputs and 1.623 for simulated interfering photons. The authors reported no statistically significant difference among the three distributions in this setting. With both the circuit and training conditions different, we cannot isolate which change accounts for the contrast with Table 4. [1]

Quantum distributions did not always help in image generation either. The StyleGAN experiment on CIFAR-10 showed no improvement, and experiments with a diffusion-based GAN demonstrated that different distributions could be used without reporting a clear performance advantage. If a classical model with Gaussian inputs can resolve a difficulty through a suitable architecture and training method, the reason for adding another device must be reconsidered. [1]

There is thus a gap between computational complexity and application quality that experiments must bridge. Even if reproducing every detail of a distribution is difficult, a classical approximation to just the statistics the generator actually uses might still achieve similar quality. This motivates comparisons with trainable classical priors, normalizing flows, and noise-aware photonic simulations. The comparisons in this paper should not be read as the ultimate performance of every possible classical model. [1]

## 7. A small classical run illustrates the effect of the starting distribution

Back to the seven clusters. For the original review we ran a small CPU experiment using the authors’ public code and a separately implemented control. We compared Gaussian inputs with two classical simulations, one with distinguishable photons and one with interfering photons. Our simulated circuit used eight input photons and 16 time bins in a single loop. Figure 1 of the paper used a 1–3–9 multiloop circuit. [3, 10]

WGAN-GP models with the same architecture were each trained for 5,000 steps. The generator maps a 16-dimensional input through two hidden layers of 256 neurons to a point in the plane. We used one training seed, 20261023, a batch size of 32, and a learning rate of 0.0005. The distinguishable-photon control, whose photons independently follow the same optical transformation, was implemented separately. Exact enumeration of small two-photon cases and unitarity checks were used to verify probability and photon-number conditions. The simulation is small enough to run on a classical computer.

<figure><img src="toy_latents_en.svg" alt="Comparison of output points from three classically trained generators targeting seven clusters, with diagnostic regions around the centers"><figcaption>Single-seed CPU experiment from the original review. Each panel shows 1,500 evenly subsampled points. The percentages use all 10,000 evaluation points for each model. [3, 10]</figcaption></figure>

In the original review, we counted points within a radius of 0.75 of any center in the dimensionless coordinates of this example. Out of 10,000 evaluation points, the Gaussian model placed 7,050 (70.50%) inside the circles. The distinguishable-photon simulation placed 8,087 (80.87%) there and the simulation with interference placed 9,520 (95.20%). We chose this diagnostic to see how tightly the points clustered.

All three generators found the cluster locations. Where they differed was in the points left between the clusters. A single seed shows how large that difference can look in one run. The authors also found cases in which longer training narrowed the gap on a small example. [1]

## 8. How to read an announcement about generating proteins

Moving from small-molecule graphs to proteins changes both the object being generated and the evaluation method. NVIDIA’s original Proteína is a flow-matching model that generates coordinates for a protein’s Cα backbone. It follows a learned flow from random coordinates to propose protein-like backbones. Predicting an existing structure from a protein sequence and proposing a new structural candidate are different tasks. [11]

In October 2026, ORCA announced an extension of Proteína using PT-3 and 32 NVIDIA Hopper GPUs. It described device resources of 64 photons and 128 optical modes, reported a 20% improvement in the proportion of useful proteins, and stated that the secondary-structure composition had changed. NVIDIA also presents this result as ORCA’s report. These resource counts must not be reinterpreted as numbers of error-corrected logical qubits. [12, 13]

To understand the background to this announcement, consider the original Proteína evaluation method. The public materials do not establish whether the PT-3 extension followed the procedure below unchanged. The key is what designability measures. For each generated backbone, the original Proteína paper proposes eight sequences with ProteinMPNN and folds them with ESMFold. A backbone is counted as passing if the best-matching structure has a self-consistency RMSD (scRMSD) below 2 Å. An ångström is 0.1 nm. To calculate scRMSD, corresponding Cα atoms in the generated and repredicted backbones are optimally aligned by rotation and translation, and the root mean square of their positional differences is taken. Passing this test means that a computationally consistent sequence–structure pair was obtained; synthesis, stability, binding strength, and therapeutic efficacy are separate questions for subsequent experiments. [11]

In the material available to this review on October 23, 2026, I could not reconstruct the reported 20% for PT-3 the way I could recover 642 from two entries in Table 4. The announcement left the baseline value, denominator, exact evaluation protocol and matched compute budget unclear. A change in the mix of secondary structures alone tells us little about the extent of any gain in diversity or novelty. [12, 13]

A separate PT-2 peptide study included laboratory measurements. As the table shows, the objects generated and the properties assessed differ from the PT-3 announcement, so those measurements cannot verify its 20% figure. [14]

| Study | Generation and evaluation target | Evidence established in this review |
|---|---|---|
| ICML / PT-2 QM9 | Small-molecule graphs; valid, unique, and outside-training-set candidates; FCD | Peer-reviewed paper and tables comparing device samples, classical simulation, and classical controls [1] |
| PT-2 peptides | MHC-binding peptide sequences, with separate complex-stabilization tests | A separate preprint and code; not combined with the Proteína results [14] |
| PT-3 Proteína extension | Protein-backbone generation and claimed improvement in designability | Vendor and partner announcements; detailed evaluation and reproduction materials for the extension were not identified in this investigation [12, 13] |

## 9. How to count the 40 minutes of sampling

An optical trial does not always yield a sample for the generator. The researchers populated all 32 input time bins on PT-2 and discarded trials with fewer than 16 detected photons. In Appendix B they describe the retained events as approximating the interference of roughly 16 photons with randomized input positions across 32 channels. [1]

Collecting 500,000 samples at one fixed circuit setting took 40 minutes. Charge the whole collection to one training run and its share is 40 minutes. Allocate it equally across 20 runs and the share is two minutes per run. The device still spent 40 minutes collecting samples. Only the number of runs sharing that cost changes in this illustration. [1]

The comparison I would like to see next measures how long it takes to collect the same number of distinct, valid candidates absent from training, with FCD in a comparable range. I would include optical control and detection, discarded trials, communication, storage and GPU training. The classical simulation would also have to account for sample preparation at the same circuit size and under the same reuse policy.

The extra 642 graphs give us a reason to design the starting distribution. The 1,903 graphs from classical simulation tell us where to look next for a reason to use hardware. As circuits grow, can a photonic processor preserve that quality while reducing the time or energy needed to produce the shortlist? That would make a stronger case for its use in molecular design.

## References and reproduction materials

1. O. Bacarreza, T. Farnsworth, A. Makarovskiy, H. Wallner, T. Hicks, S. Sempere-Llagostera, J. J. Price, R. J. A. Francis-Jones, and W. R. Clements, Quantum latent distributions in deep generative models, in [Proceedings of the 43rd International Conference on Machine Learning, Proc. Mach. Learn. Res. 306, 4740–4760 (2026)](https://proceedings.mlr.press/v306/bacarreza26a.html).
2. M. Praison, [A Quantum Computer Beside the GPUs](https://mer.vin/news/a-quantum-computer-beside-the-gpus/), mer.vin (20 October 2026).
3. ORCA Computing, Quantum latent distributions in deep generative models, [quantum-latent-distributions, commit b950127](https://github.com/orcacomputing/quantum-latent-distributions/tree/b950127d3584561fee4aea4af566bcce697d6946) (2026).
4. N. De Cao and T. Kipf, MolGAN: An implicit generative model for small molecular graphs, ICML Workshop on Theoretical Foundations and Applications of Deep Generative Models, [arXiv:1805.11973v1](https://arxiv.org/abs/1805.11973v1) (2018).
5. R. Ramakrishnan, P. O. Dral, M. Rupp, and O. A. von Lilienfeld, Quantum chemistry structures and properties of 134 kilo molecules, [Sci. Data 1, 140022 (2014)](https://doi.org/10.1038/sdata.2014.22).
6. I. J. Goodfellow, J. Pouget-Abadie, M. Mirza, B. Xu, D. Warde-Farley, S. Ozair, A. Courville, and Y. Bengio, Generative adversarial nets, in [Advances in Neural Information Processing Systems 27](https://papers.nips.cc/paper_files/paper/2014/hash/f033ed80deb0234979a61f95710dbe25-Abstract.html) (Curran Associates, 2014), pp. 2672–2680.
7. C. K. Hong, Z. Y. Ou, and L. Mandel, Measurement of subpicosecond time intervals between two photons by interference, [Phys. Rev. Lett. 59, 2044 (1987)](https://doi.org/10.1103/PhysRevLett.59.2044).
8. S. Aaronson and A. Arkhipov, The computational complexity of linear optics, [Theory Comput. 9, 143 (2013)](https://doi.org/10.4086/toc.2013.v009a004).
9. K. Preuer, P. Renz, T. Unterthiner, S. Hochreiter, and G. Klambauer, Fréchet ChemNet Distance: A metric for generative models for molecules in drug discovery, [J. Chem. Inf. Model. 58, 1736 (2018)](https://doi.org/10.1021/acs.jcim.8b00234).
10. AI Tech Review Letters, Figure data and limited CPU experiment, [Photonic sampling and quantum latent generative models, commit c71d6e9](https://github.com/Infant83/AI_Tech_Review/tree/c71d6e9ca5c8299e37c2004bd4f1fed50b73aa5b/2026-10-23_quantum-latent-generative-models/artifacts) (2026).
11. T. Geffner, K. Didi, Z. Zhang, D. Reidenbach, Z. Cao, J. Yim, M. Geiger, C. Dallago, E. Kucukbenli, A. Vahdat, and K. Kreis, Proteina: Scaling flow-based protein structure generative models, in [International Conference on Learning Representations (2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f4e9121ad30cd4e5528042fbfd835b3f-Abstract-Conference.html), pp. 98803–98851.
12. ORCA Computing, [ORCA Computing launches PT-3, the first quantum computer built for commercial quantum advantage](https://orcacomputing.com/orca-computing-launches-pt-3-the-first-quantum-computer-built-for-commercial-quantum-advantage/) (15 October 2026).
13. A. Hills, [NVIDIA Announces New Investments in the UK Startup Ecosystem](https://blogs.nvidia.com/blog/uk-ecosystem-deployment/), NVIDIA Blog (13 October 2026).
14. E. S. Engdal, J. Funk, O. Bacarreza, L. Machado, K. H. Johansen, J. Kemming, T. Farnsworth, V. Brasas, R. Y. L. Lefèvre-Morand, M. Slysz, O. L. Nørregaard, O. A. D. A. Sandberg, A. Makarovskiy, P. Lodahl, C. G. Acevedo-Rocha, K. Kurowski, S. R. Hadrup, W. R. Clements, and T. P. Jenkins, Hybrid quantum-classical de novo design of MHC-binding peptides, [bioRxiv 2026.07.09.736951 (2026)](https://doi.org/10.64898/2026.07.09.736951), preprint.
