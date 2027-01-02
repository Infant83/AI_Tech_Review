# If we can each build it with AI, what is worth sharing?

*How a paper changes the next experiment in the age of AI*

<figure class="hero"><img src="../artifacts/hero.webp" alt="Two people spread a transparent grid over a red peak in a mountain range made of layers of book pages."><figcaption>Two researchers shift a survey grid together. Where they take their measurements can change their estimate of the mountain’s height. AI-generated illustration.</figcaption></figure>

There is time for one more measurement. Where should the last point go?

Imagine a team measuring the electrical resistance of a crystal as they increase the pressure. Two theories fit every point so far. At the next pressure on the schedule, the difference between their predictions will be too small for the instrument to resolve.

Then a calculation arrives from another lab. Plotted on the same graph, the two curves briefly part company between two pressures the team has already tried. Here the gap is wide enough to measure. The experimentalists turn the pressure back down.

A single number crossed out and replaced in a lab notebook marks the passage of knowledge from one lab to another.

With AI, both groups can write their own software, draft papers and even review each other’s manuscripts. What do they still need from each other? **One group knew where the curves diverged. The other knew how small a difference the instrument could detect.** Together they devised an experiment that neither had planned.

## What one paper does for the next

In their December 7, 2026 editorial on the value of a paper, Robert Garisto and Rafael M. Fernandes of *Physical Review Letters* (PRL) made an unexpected detour into grammar. Look at the verbs, they suggested [1].

A paper can open a field or a new line of inquiry, make a decisive contribution to solving a central problem, introduce a technique with far-reaching consequences, or spark exceptional interest among a broad range of physicists. PRL asks that a paper meet at least one of these four criteria [2]. The paper is the subject of each verb. The change it describes often takes place in the lab of someone who reads it.

The editors stress that even substantial use of generative AI need not deter anyone from submitting. In fields where AI has already accelerated research, a once difficult feat may now fall short of PRL’s criteria. They discourage submitting a partial result that another simple prompt to the same model could soon surpass. A proof that came easily would be welcome if others could build on it for years or if it opened an important new perspective [1].

Suppose the pressure calculation takes three days. By the time the team knows where the curves diverge, the sample is out of the apparatus. Cut those days to minutes and the team can test the prediction while the crystal is still in place. **Part of the value of speed lies in the decision it makes possible.**

### What if AI reviews a paper written with AI?

For substantive uses, the American Physical Society requires authors to say which AI tools they used, how they used them and how people directed and verified the work. That includes writing or debugging code when it materially affects results. Reviewers may use AI to organize their own thoughts while protecting confidentiality. Editors remain responsible for publication decisions [3]. The PRL editors find a reason to reserve authorship for humans in what scientists do after reading a paper. When a result draws an objection or inspires a follow-up experiment, can anyone invite the model, complete with the context of the original conversation, to collaborate? [1]

Starting this year, *NEJM AI* will require at least one external expert review and one assessment by the handling editor using AI tools that protect confidentiality, for every original research paper sent for review [4].

Where AI enters the process matters. In a randomized trial at the 2025 International Conference on Learning Representations (ICLR), about 27% of reviewers who received AI feedback on their reviews revised them [5]. In a separate simulation, independent of the conference’s acceptance decisions, researchers had AI review 60 ICLR 2026 submissions, rewrite each once in response and then score them again. Without a single new experiment, scores rose by an average of 0.45 points on a ten-point scale across 24 conditions [6].

Better prose can give an overlooked finding its due. But when two theories explain the same result, an eloquent account of each leaves the reviewer with a question. What further test would tell them apart?

## Two rules agree until the fourth example

What comes after 1, 2, 4? Double each number and you get 8. Add 1, then 2, then 3 and you get 7. You could check those first three numbers forever and never learn which rule the puzzle setter had in mind.

Sören Arlt and colleagues put a similar problem to a language model [7]. They wanted to prepare a particular quantum state for each successively larger group of photons. They showed the model the target states for the three smallest cases and asked it to write a program that would design an optical experiment for a given size. A program that captured which parts of the apparatus to repeat would spare them a fresh search at every size.

The team generated 800 to 2,500 candidate programs for each of 20 families of quantum states and calculated the state each design would produce. **In twelve families, at least one program got all three examples right. In six of those, a program also got the next two sizes right.**

<figure id="fig-1"><img src="../artifacts/fourth-en.svg" alt="Of 20 families, eight failed at least one of the first three tests. Six of the remaining twelve also passed both new tests, yielding four known designs and two new ones."><figcaption><b>Figure 1. The examples given and the cases held back.</b> Each filled dot counts one family that passed the test in that column, scored by its best candidate. ATRL plotted all 20 families using the counts in the text and the explanations of Figs. 3 and 4 in S. Arlt et al. [7]. Original article licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</figcaption></figure>

In four of the final six families in Figure 1, the model rediscovered designs physicists already knew. The other two yielded new ways to arrange the optics. One design uses light to realize a chain of spins in a state where no two neighbors point up together. A physicist’s brief description of a rule about neighbors became a blueprint showing which components to repeat as the photon count grows.

For the family called Dyck 1, the program began dropping terms from the target state at the fourth size. The apparatus would still produce a physically possible state. What rule had the program found that left out those particular terms? A failed prediction for one group could be a pattern worth investigating for another.

Sometimes the fourth answer looks every bit as tidy as the first three. What would prompt anyone to question it?

## A half step on the map of a crystal

Imagine mapping the states of electrons in a crystal. The coordinates on this map are wave numbers that describe the electrons’ motion. By tracing how the quantum state changes as we move across the map, we can express its overall twist as a single integer, the **Chern number**. In certain two-dimensional insulators, this number tells us about the current that flows at right angles to an applied electric field.

VASPBERRY 1.6.6, an open program for studying electronic states in crystals, comes with three examples whose answers are known [8]. In a two-band model, setting the parameter *m* to −1, 1 and 2.5 gives lower-band Chern numbers of +1, −1 and 0, respectively [9,10]. The editorial team verified all three with the built-in demo and an independent implementation. **We chose −1.95 for a fourth test** because the bands touch and the Chern number changes at −2.

<figure id="fig-2"><img src="../artifacts/grid-en.svg" alt="On a 12 × 12 grid the Chern number is 1 with the origin at a grid point and 0 with it at a cell center. At 16 × 16 both give 1, but the second grid overestimates the minimum gap at 0.552 eV."><figcaption><b>Figure 2. One model, two sets of samples.</b> Top, the 12 × 12 grids near the origin. Below, the Chern number and the smallest band gap sampled on each grid. ATRL’s independent model calculation [9,10]. <a href="https://github.com/Infant83/AI_Tech_Review/tree/main/2027-01-02_ai-research-worth-sharing/experiment">Code and data</a>.</figcaption></figure>

The grid on the left in Figure 2 samples the origin, where the bands come closest. Shifting it half a step along both axes leaves the origin unsampled on the right. The method compares quantum states at the four corners of each cell. We add the phase changes around all cells on the periodic map and divide by one full turn, 2π. Both grids yield integers. But widely spaced samples can miss a rapid change between them. With 144 points apiece, the left grid gave the correct answer, 1. The right gave 0. **Both values are integers. That fact alone gives no clue as to which is wrong.**

With 16 points per side, both grids gave 1. Yet the smallest gap on the right was 0.552 electron volts (eV), over five times the true minimum of 0.100 eV. What this discrepancy means for the next experiment depends on whether the lab wants to identify a topological phase or estimate the energy needed to excite an electron into the upper band.

## Who chose the last point?

Suppose each lab asks its own AI agent to write the code. If both programs use the same grid that misses the origin, the results can agree to the last decimal place and both be wrong. Independently written programs can share a hidden assumption.

A finding can travel between labs even when the software stays put. A researcher who uses [the fourth example](https://github.com/Infant83/AI_Tech_Review/tree/main/2027-01-02_ai-research-worth-sharing/experiment) to shift the grid in their own code might remember, years later and for an entirely different material, to look for something important between the points they sampled.

Experience survives in old software in much the same way. A lab that tests each new feature against the problems it once got wrong can spare newcomers years of trial and error. A note explaining the choice of −1.95 gives them something more. In a different model, they can look for the conditions just before two bands touch.

### The people behind a single sentence

What if a reader could trace the history of a single sentence in a paper’s conclusions? Imagine two groups discussing the calculation in Figure 2.

> **Electronic structure researcher**　With 16 points per side, we get the same Chern number on both grids.
>
> **Colleague studying light absorption**　I want to know the energy at which absorption begins. I checked the band gaps at those same points and found different minima.
>
> **Joint revision**　Both grids give a Chern number of +1. Finding the minimum band gap requires a closer look near the origin.

Which transitions at the origin would a change in the polarization of light allow? The colleague’s interest in optics gives both groups a reason to calculate how strongly light couples the two states.

The journal *ReScience C* publishes independent replications of computational work. The international contributor taxonomy CRediT gives validation a role of its own [11,12]. A platform for sharing results could keep [a record](https://github.com/Infant83/AI_Tech_Review/blob/main/2027-01-02_ai-research-worth-sharing/experiment/fifth-test.md) of the software version and inputs, the original prediction, the observation that changed it and the person who made it. When another lab’s agent reruns the test and gets a different answer, the researchers know whom to call and what to ask.

Back in the lab notebook, a few words beside the last measurement could tell the next reader why the team chose that pressure and which aspect of the two theories was in doubt. **Where in the paper will readers find the names of the people who chose that point?**

## References

[1] R. Garisto and R. M. Fernandes, Editorial: Selectivity in the age of generative artificial intelligence, [Phys. Rev. Lett. **137**, 240001 (2026)](https://doi.org/10.1103/d8tq-vyd7).

[2] American Physical Society, [About Physical Review Letters](https://journals.aps.org/prl/about) (accessed 2 January 2027).

[3] American Physical Society, [Appropriate Use of AI Tools](https://journals.aps.org/authors/appropriate-use-ai-tools) (accessed 2 January 2027).

[4] I. S. Kohane, A new standard for AI-augmented peer review at NEJM AI, [NEJM AI **4**, AIe2601578 (2026)](https://doi.org/10.1056/AIe2601578).

[5] N. Thakkar, M. Yuksekgonul, J. Silberg, A. Garg, N. Peng, F. Sha, R. Yu, C. Vondrick, and J. Zou, A large-scale randomized study of large language model feedback in peer review, [Nat. Mach. Intell. **8**, 326 (2026)](https://doi.org/10.1038/s42256-026-01188-x).

[6] J. Baumann, J. Pei, S. Koyejo, and D. Hovy, Position: Stop automating peer review without rigorous evaluation, in [Proceedings of the 43rd International Conference on Machine Learning, Proc. Mach. Learn. Res. **306**, 169349 (2026)](https://proceedings.mlr.press/v306/baumann26a.html).

[7] S. Arlt, H. Duan, F. Li, S. M. Xie, Y. Wu, and M. Krenn, Meta-designing quantum experiments with language models, [Nat. Mach. Intell. **8**, 148 (2026)](https://doi.org/10.1038/s42256-025-01153-0).

[8] H.-J. Kim, [VASPBERRY, version 1.6.6, commit 2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d](https://github.com/Infant83/VASPBERRY/tree/2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d), GitHub (2026).

[9] X.-L. Qi, Y.-S. Wu, and S.-C. Zhang, Topological quantization of the spin Hall effect in two-dimensional paramagnetic semiconductors, [Phys. Rev. B **74**, 085308 (2006)](https://doi.org/10.1103/PhysRevB.74.085308).

[10] T. Fukui, Y. Hatsugai, and H. Suzuki, Chern numbers in discretized Brillouin zone: Efficient method of computing (spin) Hall conductances, [J. Phys. Soc. Jpn. **74**, 1674 (2005)](https://doi.org/10.1143/JPSJ.74.1674).

[11] ReScience C, [Overview of the submission process](https://rescience.github.io/write/) (accessed 2 January 2027).

[12] National Information Standards Organization, [CRediT, Validation](https://credit.niso.org/contributor-roles/validation/) (accessed 2 January 2027).
