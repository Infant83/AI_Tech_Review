# If we can each build it with AI, what is worth sharing?

*What PRL looks for in a paper, and a fourth test for VASPBERRY*

<figure class="hero"><img src="../artifacts/hero.webp" alt="Two people spread a transparent grid over a red peak in a mountain range made of layers of book pages."><figcaption>Two researchers shift a survey grid together. Where they take their measurements can change their estimate of the mountain’s height. AI-generated illustration.</figcaption></figure>

After I posted about VASPBERRY on LinkedIn, a thought struck me. If I were reading that post, would I download the software?

I spent years writing tens of thousands of lines of code for VASPBERRY to study the quantum states of electrons in crystals [1]. These days I can ask my AI agent to read the old code, track down bugs and add features. I’ve even hooked it up as a plugin for my research. I find myself trying ideas I once shelved as soon as I worked out how long they’d take.

But the colleague reading my post has an agent too. Suppose all they need is a plot in the format their lab uses. By the time they’ve learned to use my software, they could have the figure in hand. A change I’d been delighted with at my desk suddenly felt awkward as I tried to tell someone else about my work.

Suppose my colleague already has exactly the same code. **What would I still want to send them?**

## What one paper does for the next

In their December 7, 2026 editorial on the value of a paper, Robert Garisto and Rafael M. Fernandes of *Physical Review Letters* (PRL) made an unexpected detour into grammar. Look at the verbs, they suggested [2].

Each of PRL’s four criteria for publication has a verb. To meet at least one, a paper must open a field or a new line of inquiry, make a decisive contribution to solving a central problem, introduce a technique with far-reaching consequences, or spark exceptional interest among a broad range of physicists [3]. Try making “my paper” the subject of a sentence and choosing the verb that comes next. I find it surprisingly hard to finish that sentence by describing what I spent years doing.

The editors stress that even substantial use of generative AI need not deter anyone from submitting. In fields where AI has already accelerated research, a once difficult feat may now fall short of PRL’s criteria. They discourage submitting a partial result that another simple prompt to the same model could soon surpass. A proof that came easily would be welcome if others could build on it for years or if it opened an important new perspective [2].

Speed can do that too. Imagine a calculation that once took days at each pressure applied to a crystal. Now it takes minutes. A theorist who used to interpret the data after the experiment can suggest the next pressure while the experiment is still running. The team can spend precious time in the narrow interval where two theories disagree most sharply. The time saved has bought **a chance to choose the next measurement**.

### What if AI reviews a paper written with AI?

For substantive uses, the American Physical Society requires authors to say which AI tools they used, how they used them and how people directed and verified the work. That includes writing or debugging code when it materially affects results. Reviewers may use AI to organize their own thoughts while protecting confidentiality. Editors remain responsible for publication decisions [4]. The PRL editors offer a telling reason for restricting authorship to people. If I have an objection or a follow-up experiment in mind, can I invite the model, complete with the context of that particular conversation, to collaborate? [2]

Starting this year, *NEJM AI* will require at least one external expert review and one assessment by the handling editor using AI tools that protect confidentiality, for every original research paper sent for review [5].

Where AI enters the process matters. In a randomized trial at the 2025 International Conference on Learning Representations (ICLR), about 27% of reviewers who received AI feedback on their reviews revised them [6]. In a separate simulation, independent of the conference’s acceptance decisions, researchers had AI review 60 ICLR 2026 submissions, rewrite each once in response and then score them again. Without a single new experiment, scores rose by an average of 0.45 points on a ten-point scale across 24 conditions [7].

Better prose can give an overlooked finding its due. But when two theories explain the same result, an eloquent account of each leaves the reviewer with a question. What further test would tell them apart?

## Two rules agree until the fourth example

What comes after 1, 2, 4? Double each number and you get 8. Add 1, then 2, then 3 and you get 7. You could check those first three numbers forever and never learn which rule the puzzle setter had in mind.

Sören Arlt and colleagues put a similar problem to a language model [8]. They wanted to prepare a particular quantum state for each successively larger group of photons. They showed the model the target states for the three smallest cases and asked it to write a program that would design an optical experiment for a given size. A program that captured which parts of the apparatus to repeat would spare them a fresh search at every size.

The team generated 800 to 2,500 candidate programs for each of 20 families of quantum states and calculated the state each design would produce. **In twelve families, at least one program got all three examples right. In six of those, a program also got the next two sizes right.**

<figure id="fig-1"><img src="../artifacts/fourth-en.svg" alt="Of 20 families, eight failed at least one of the first three tests. Six of the remaining twelve also passed both new tests, yielding four known designs and two new ones."><figcaption><b>Figure 1. The examples given and the cases held back.</b> Each filled dot counts one family that passed the test in that column, scored by its best candidate. ATRL plotted all 20 families using the counts in the text and the explanations of Figs. 3 and 4 in S. Arlt et al. [8]. Original article licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</figcaption></figure>

In four of the final six families in Figure 1, the model rediscovered designs physicists already knew. The other two yielded new ways to arrange the optics. One design uses light to realize a chain of spins in a state where no two neighbors point up together. A physicist’s brief description of a rule about neighbors became a blueprint showing which components to repeat as the photon count grows.

One failure caught my eye. In the family called Dyck 1, the program began dropping terms from the target state at the fourth size. The apparatus would still produce a physically possible state. What rule had the program found that left out those particular terms? The resulting design might be just what another researcher needs.

That brought me back to VASPBERRY. As it happens, the public release comes with three small tests whose answers we know in advance.

## A half step on the map of a crystal

Imagine mapping the states of electrons in a crystal. The coordinates on this map are wave numbers that describe the electrons’ motion. By tracing how the quantum state changes as we move across the map, we can express its overall twist as a single integer, the **Chern number**. In certain two-dimensional insulators, this number tells us about the current that flows at right angles to an applied electric field.

The built-in demo in VASPBERRY 1.6.6 calculates the Chern number of the lower of two energy bands [1,9,10]. Setting *m*, a parameter that controls the gap between them, to −1, 1 and 2.5 gave the expected +1, −1 and 0. Our editorial team checked those answers with independent code. **We chose −1.95 for a fourth test** because the bands touch and the Chern number changes at −2.

<figure id="fig-2"><img src="../artifacts/grid-en.svg" alt="On a 12 × 12 grid the Chern number is 1 with the origin at a grid point and 0 with it at a cell center. At 16 × 16 both give 1, but the second grid overestimates the minimum gap at 0.552 eV."><figcaption><b>Figure 2. One model, two sets of samples.</b> Top, the 12 × 12 grids near the origin. Below, the Chern number and the smallest band gap sampled on each grid. ATRL’s independent model calculation [9,10]. <a href="https://github.com/Infant83/AI_Tech_Review/tree/main/2027-01-02_ai-research-worth-sharing/experiment">Code and data</a>.</figcaption></figure>

The grid on the left in Figure 2 samples the origin, where the bands come closest. Shifting it half a step along both axes leaves the origin unsampled on the right. The method compares quantum states at the four corners of each cell. We add the phase changes around all cells on the periodic map and divide by one full turn, 2π. Both grids yield integers. But widely spaced samples can miss a rapid change between them. With 144 points apiece, the left grid gave the correct answer, 1. The right gave 0. **A few more zeros after the decimal point would hardly give the error away.**

With 16 points per side, both grids gave 1. Yet the smallest gap on the right was 0.552 electron volts (eV), over five times the true minimum of 0.100 eV. Can a colleague trust my calculation enough to build on it? I’d first ask whether they want to identify a topological phase or estimate the energy needed to excite an electron into the upper band.

## Even if my colleague never uses my software

I think I’d send the fourth test first. My colleague can compare the two grids in their own code and learn where their calculation might go wrong without reading tens of thousands of lines of mine. Years later, working on an entirely different material, they might still think to ask whether the most important spot lies between the points they sampled.

Would I want to rewrite a painstakingly developed program every time? As a user, I’d want to know whether the new release still gets the old answers right and whether someone will help me investigate a result I doubt. To recover that history on my own, I’d have to live through much of the same trial and error. One of the pleasures of bringing old code back to life is that every time we add a feature, we can test it against all our past mistakes.

### When a second name belongs on a test

If I were building a place for researchers to share results, I’d like to take a single sentence from a paper’s conclusions and attach a record of the people who helped revise it. Alongside each version, we could keep the inputs, predictions and differences found by each group. Another lab’s agent could then run the same test. Imagine two labs discussing our calculation.

> **First lab**　With 16 points per side, we get the same Chern number on both grids for this model.
>
> **A colleague in the second lab**　I’m interested in the energy at which the material starts absorbing light. I checked the gaps between the bands at those same points and found different minima.
>
> **Joint revision**　Both grids give a Chern number of +1. To find the minimum band gap we need to look more closely near the origin.

Which transitions at the origin would a change in the polarization of light allow? A colleague who asks that question gives us a reason to calculate how strongly light couples the two bands. I’d like that colleague’s name and evidence to stay with the final figure. There’s a journal, *ReScience C*, that publishes independent replications of computational work. The international contributor taxonomy CRediT gives validation a role of its own [11,12].

I’d like to be a different kind of reader the next time someone posts about a project they built with AI. It’s hard to gauge the depth of someone’s understanding from a result on a screen. Sometimes a short question reveals the problem they’ve lived with for years. Why did you pick −1.95?

If I get a chance to write about VASPBERRY again this year, I’d like to share [the first three tests and the fourth](https://github.com/Infant83/AI_Tech_Review/tree/main/2027-01-02_ai-research-worth-sharing/experiment) together, with [room for a colleague’s contribution](https://github.com/Infant83/AI_Tech_Review/blob/main/2027-01-02_ai-research-worth-sharing/experiment/fifth-test.md).

**In your own research, what would the fifth test be?**

## References

[1] H.-J. Kim, [VASPBERRY, version 1.6.6, commit 2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d](https://github.com/Infant83/VASPBERRY/tree/2e7067b8b8b6d3ab444eef5bc025f4ce5720ca4d), GitHub (2026).

[2] R. Garisto and R. M. Fernandes, Editorial: Selectivity in the age of generative artificial intelligence, [Phys. Rev. Lett. **137**, 240001 (2026)](https://doi.org/10.1103/d8tq-vyd7).

[3] American Physical Society, [About Physical Review Letters](https://journals.aps.org/prl/about) (accessed 2 January 2027).

[4] American Physical Society, [Appropriate Use of AI Tools](https://journals.aps.org/authors/appropriate-use-ai-tools) (accessed 2 January 2027).

[5] I. S. Kohane, A new standard for AI-augmented peer review at NEJM AI, [NEJM AI **4**, AIe2601578 (2026)](https://doi.org/10.1056/AIe2601578).

[6] N. Thakkar, M. Yuksekgonul, J. Silberg, A. Garg, N. Peng, F. Sha, R. Yu, C. Vondrick, and J. Zou, A large-scale randomized study of large language model feedback in peer review, [Nat. Mach. Intell. **8**, 326 (2026)](https://doi.org/10.1038/s42256-026-01188-x).

[7] J. Baumann, J. Pei, S. Koyejo, and D. Hovy, Position: Stop automating peer review without rigorous evaluation, in [Proceedings of the 43rd International Conference on Machine Learning, Proc. Mach. Learn. Res. **306**, 169349 (2026)](https://proceedings.mlr.press/v306/baumann26a.html).

[8] S. Arlt, H. Duan, F. Li, S. M. Xie, Y. Wu, and M. Krenn, Meta-designing quantum experiments with language models, [Nat. Mach. Intell. **8**, 148 (2026)](https://doi.org/10.1038/s42256-025-01153-0).

[9] X.-L. Qi, Y.-S. Wu, and S.-C. Zhang, Topological quantization of the spin Hall effect in two-dimensional paramagnetic semiconductors, [Phys. Rev. B **74**, 085308 (2006)](https://doi.org/10.1103/PhysRevB.74.085308).

[10] T. Fukui, Y. Hatsugai, and H. Suzuki, Chern numbers in discretized Brillouin zone: Efficient method of computing (spin) Hall conductances, [J. Phys. Soc. Jpn. **74**, 1674 (2005)](https://doi.org/10.1143/JPSJ.74.1674).

[11] ReScience C, [Overview of the submission process](https://rescience.github.io/write/) (accessed 2 January 2027).

[12] National Information Standards Organization, [CRediT, Validation](https://credit.niso.org/contributor-roles/validation/) (accessed 2 January 2027).
