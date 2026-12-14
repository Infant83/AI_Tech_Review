# Entanglement survives a spin’s journey between registers

*Four signals drive a shuttle in germanium. What would it take to use the same idea in Intel’s silicon chips?*

<figure class="hero"><img src="../artifacts/hero.png" alt="One spin qubit travels between two arrays of dots while the other stays on the left."><figcaption>Gold dots mark the two spin qubits. One stays on the left while a moving potential well carries the other to the right. Electrode counts and dimensions are schematic. AI-generated editorial illustration.</figcaption></figure>

On a germanium chip, researchers entangled two spins in the left register and moved one to the right. What happened to the spin that stayed behind? Its electrical environment changed and so did the rate at which it precessed in a magnetic field. The researchers had to adjust the phase references on both sides to measure the entangled state in the intended basis. [1]

A quantum dot confines charge in a tiny region defined by electric fields. A group of dots that can perform operations together forms a register. Packing dots close together makes it easier to couple neighboring spins, but leaves little space to route wires into the interior of an array. Spacing registers apart and moving spins between them as needed would leave room for control circuits.

<figure id="fig-1" class="source-result"><img src="../artifacts/source-figures/figure-1-desc.png" alt="Six quantum dots, the channel electrodes, spin resonances and local gate measurements in each register."><figcaption>Figure 1  |  Locate D2 and D3 at left and D4 at right. Panel a is a false-color scanning electron micrograph of a nominally identical device. Panel b shows the spin response at six sites. Panels c and d show how a local gate in each register shifts the phase depending on the state of its neighbor.<br>Z. Ademi et al. [1], <a href="https://www.nature.com/articles/s41565-026-02319-6/figures/1">Fig. 1</a> · © The Author(s) 2026 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · Entire figure, resized only</figcaption></figure>

Zarije Ademi and colleagues linked two registers of three quantum dots each with a 1.25 μm lane. The centers of dots D3 and D4 are 1.43 μm apart. In germanium, a missing electron behaves like a positively charged particle called a hole. The stationary qubit uses the spin state of three holes confined in D2. The mobile qubit starts as a single hole in D3.

Local rotations and a controlled-Z gate (CZ) entangled the spins in D2 and D3. The team kept one in D2 and moved the other to D4. They reversed the rotation induced by transport and adjusted both phase references before measuring the pair across the two registers. For all four target states, the fidelity cleared the 50% entanglement threshold even before statistical correction. [1]

## Shared electrodes, separate phase adjustments

The team moved the spin electrically, a process called shuttling. They connected every fourth electrode along the lane on the chip. Driving these four groups with voltages staggered by a quarter of a period moves an energy minimum down the channel. The hole travels in that minimum. A longer lane can reuse the same four drive signals. [1]

The two electrode layers couple differently to the hole. The team set the amplitudes to 160 mV for groups one and three and 192 mV for groups two and four. Other electrodes still control loading and unloading. Additional pulses counter the disturbance to nearby spins used for readout. The savings in control lines apply to the repeating section of the lane.

### When a fast trip rotates the spin

Spin and orbital motion are strongly coupled for holes in germanium. Changes in local strain and electrical confinement can shift the axis and rate of spin precession even in a uniform magnetic field. A spin can follow a slowly changing axis. In a fast transfer it may arrive rotated away from the intended orientation.

A reproducible rotation can be undone. The team adjusted the phase and duration of a recovery pulse until a spin prepared pointing down returned to that orientation. A rotation around the vertical axis leaves a downward spin pointing down. To find the angle this test misses, the team measured interference in a superposition of up and down. [1, Fig. 3c–f and Supplementary Fig. 7]

<figure id="fig-2"><picture><source media="(max-width: 680px)" srcset="../artifacts/figures/fig2_mobile_en.svg"><img src="../artifacts/figures/fig2_desktop_en.svg" alt="Reported one-way transfers of 6.7 μs and 105 ns. Calculated fast lane drive of 55 ns."></picture><figcaption>Figure 2  |  The text following Eq. (2) in the Methods of Ref. [1] gives 2.75 drive periods for a channel without disorder. At 50 MHz this corresponds to 55 ns. The paper reports 105 ns for the D3 to D4 transfer. Subtracting the two does not resolve the duration of each auxiliary step.</figcaption></figure>

The slow one-way transfer took 6.7 μs. The fast sequence cut that time to 105 ns. Yet the sensors in this setup needed a 100–300 μs wait after large pulses before readout. Signal integration took another 1–20 μs depending on the pair. Taking the reciprocal of 105 ns would substantially overstate the rate of measured entangled pairs. [1]

## Why the departure time matters

A controller tracks a precessing spin to set the phase of its next pulse. Picture the reference frames at the two ends as clocks. Start them together and let them run at different rates. When the spin arrives, a pulse timed to the destination clock alone can rotate it about the wrong axis.

The team aligned the two frames by updating the reference phase of subsequent pulses at the destination, a virtual Z rotation. A separate recovery operation undid the rotation induced by the journey itself. Even the stationary spin in D2 required a phase adjustment because its precession frequency changed with its electrical environment. [1, Supplementary Sections 6 and 7]

<figure id="fig-3"><picture><source media="(max-width: 680px)" srcset="../artifacts/figures/fig3_mobile_en.svg"><img src="../artifacts/figures/fig3_desktop_en.svg" alt="At a 1 MHz frequency difference, the relative phase reaches 90° in 250 ns."></picture><figcaption>Figure 3  |  In this editorial example, the references differ by 1 MHz and drift 90° apart in 250 ns after alignment. This calculation isolates relative phase. It does not estimate the recovery angle of the device. [1, Supplementary Fig. 9]</figcaption></figure>

Adding a gate before a move can change the phase at departure. The team varied a buffer at the beginning of each sequence to hold the shuttle start time constant. For repeated round trips they also inserted a physical wait before the next departure. The distinction matters to a circuit scheduler. A phase update changes the timing reference of future pulses, whereas a wait consumes time. [1]

### What a distance of 43 μm means

One round trip and its recovery formed a cycle. The interference contrast of a superposition faded over successive cycles, with a fitted characteristic scale of 15.08 ± 0.43 cycles. Multiplying by the round-trip distance, 2 × 1.43 μm, gives about 43 μm. This is the cumulative travel associated with a drop to about 37% of the initial contrast. The spin repeatedly crossed the same lane, encountering the end points and recovery operation on each trip. Errors from all these steps contribute. [1, Fig. 3g–i]

## Why the lowest raw fidelity, 61.1%, matters

Finding opposite spins in every measurement along one axis would still leave a simple explanation. A random mixture of the two opposite configurations gives the same result. Measurements along other axes reveal the relative phase of a quantum superposition.

<figure id="fig-4" class="source-result"><img src="../artifacts/source-figures/figure-4-desc.png" alt="Pulse sequence and the magnitude and phase of density matrix elements for four Bell states before statistical correction."><figcaption>Figure 4  |  In panel a, the brown box covers the transfer of one spin and its recovery. The sequence ends with joint state tomography. Panels b–e show the uncorrected density matrices for Φ+, Φ−, Ψ+ and Ψ−. Height encodes magnitude and color encodes phase. The sign change within each pair changes the color of the off-diagonal entries.<br>Z. Ademi et al. [1], <a href="https://www.nature.com/articles/s41565-026-02319-6/figures/4">Fig. 4</a> · © The Author(s) 2026 · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · Entire figure, resized only</figcaption></figure>

Bell states are four standard maximally entangled states of two qubits. Fidelity here measures the overlap of the reconstructed state with its target Bell state. Take Φ+, an equal superposition of both spins down and both up. Its overlap amplitude with a pair known to be down is 1/√2. Squaring gives a fidelity of one half.

No product state can do better. For any direction chosen for the first spin, the probability of that outcome in a Bell state is one half. Requiring a particular outcome for the second spin cannot increase the probability. A statistical mixture of product states obeys the same bound. Under the assumptions of two-qubit tomography, a fidelity above one half therefore certifies entanglement.

The team combined three measurement axes for each spin into nine settings, repeated each 5,000 times, and used maximum likelihood to reconstruct the joint state. The lowest uncorrected value, 61.1% for Φ−, was 11.1 percentage points above the bound. [1, Supplementary Section 8]

## Two estimates from the same experiment

The four Bell states averaged 64.0% fidelity before correction and 87.1% afterward. The key to the difference is what happened to the reference states used for calibration.

<figure id="fig-5"><picture><source media="(max-width: 680px)" srcset="../artifacts/figures/fig5_mobile_en.svg"><img src="../artifacts/figures/fig5_desktop_en.svg" alt="Bell-state fidelity, raw / corrected. Ψ+ 67.1% / 92.2%, Ψ− 64.7% / 88.2%, Φ+ 63.0% / 85.5%, Φ− 61.1% / 82.5%"></picture><figcaption>Figure 5  |  Editorial plot of the two experimental columns in Supplementary Table 3 of [1]. Dots mark estimates. The dashed line marks the separable bound. The separate bootstrap means and uncertainties are discussed below.</figcaption></figure>

Preparing four known spin configurations, such as both spins down or only one up, and recording how each is read out gives a matrix for correcting errors. Here the researchers also sent the mobile spin of each reference pair through the lane and applied the recovery operation before measuring it. The matrix therefore captures some imperfections in transfer and recovery along with preparation and readout errors.

A reference spin pointing vertically tells us little about an extra rotation around the vertical axis. The authors cite errors in the final Z rotation as an example that escapes the correction. Subtracting 87.1% from unity would not isolate the error probability of the shuttle. [1]

### Reading the uncertainty

For Ψ+, the corrected experimental estimate was 92.2%. A separate analysis of 5,000 bootstrap samples gave a mean of 92.0 ± 1.4%. The interval spans two standard deviations on either side of the mean, with the correction matrix held fixed across resamples.

For Φ−, the lowest uncorrected bootstrap mean was 61.1 ± 1.1%. Even the lower end of that interval, 60.0%, exceeds 50%. The evidence for entanglement thus stands on the uncorrected measurements independently of how we interpret the correction matrix. [1]

## What silicon experiments have established

The distinctive feature of the germanium experiment comes into focus when we ask where the two spins were at the time of measurement. Silicon teams had already moved one member of a pair and brought two mobile spins together to perform a gate.

### Bringing a pair back together

Tom Struck and colleagues used four groups of electrodes in silicon to take one electron away from its partner, bring it back and measure the pair together. They observed coherence after repeated trips over a nominal total of 3.36 μm. They put a lower bound of 2.4 μm on the distance actually traveled. Ademi and colleagues left the mobile spin at its destination and measured across the two registers. That let them reconstruct the state of the separated pair. [1,2]

### Bringing two mobile spins close enough to interact

Yuta Matsumoto and colleagues moved two electrons in silicon by 120 nm each to control their interaction. Interleaved randomized benchmarking with postselection (about 250 of 800 shots per sequence on average) gave an estimated controlled-Z gate fidelity of 98.86 ± 0.29%. This measures a two-qubit operation. The germanium study measured a Bell state after transfer. The silicon team tuned each electrode’s DC voltage individually and identified shared control over long channels as a next step. [3]

### Repeating a hop on an Intel-fabricated device

At Sandia National Laboratories, Natalie D. Foster and colleagues used a triple quantum dot in Si/SiGe fabricated by Intel. They moved one electron repeatedly between two neighboring dots, then measured the probability of the pair returning to its initial spin singlet. Varying the number of hops at fixed total time helped separate the effect of adding another hop from the loss of coherence over time. [4]

At nearly zero external field, with spin echo and fixed total time, the team used error bars for up to about 1,000 hops to estimate an additional error below 0.0001 per hop. [4, Fig. 3g] That estimate concerns repeated transfers across the same neighboring dots. The fixed-time control offers a useful way to isolate transport errors when testing a longer shared link.

## What to test against Intel’s roadmap

The most relevant idea for Intel is linking regions of a processor with only a few repeating drive signals. In November 2026 Intel described 33-qubit systems in the lab, with plans to power on a 243-qubit computer in 2028 and a 657-qubit system to follow in 2029. Intel did not identify these counts as logical qubits. Its public plans do not establish that it has adopted this germanium implementation. [5]

### Two places to save control lines

A 2018 crossbar design coauthored by Intel researchers proposed sharing control lines across silicon dots and moving electrons for computation. Intel’s Horse Ridge II provides multigate pulsing at cryogenic temperatures. The germanium researchers grouped electrodes on the qubit chip itself. They did not report using Intel’s controller. These approaches address wiring at different points in a system. [1,6,7]

### Setting one electron per dot at a common voltage

In a study of 300 mm wafers, Intel researchers tuned one dot at a time. From those measurements they calculated which common voltage would load one electron into the largest number of dots in each 12-dot device. On the wafer with a 50 nm SiGe barrier, the median fraction predicted to meet that condition was 63%. It highlights the spread of operating voltages within an array but cannot predict transport success. [8]

Intel’s manufacturing strategy centers on electrons in silicon. Its researchers have also used three electron spins to encode one qubit on Tunnel Falls. The team applied parallel exchange pulses to two such qubits in six dots. Extending a single-hole transfer protocol to this encoding would require deciding which electrons move and how the information shared among three spins survives. [9]

### Turn on the neighboring lane

We propose comparing one active lane in silicon with two lanes operating simultaneously. Using the labels in Figure 1, measure the raw Bell fidelity between D2 and D4 on the first lane and the phase shift at D2 in both cases. In an idle control of equal duration, measure fidelity at D2 and D3, where the pair remains. Record the number of individually tuned signals per lane and the time spent recalibrating.

Such measurements would also help connect circuit synthesis and hardware, an aim Intel described when announcing its agreement to acquire Classiq. [10] Scheduling transfers in parallel saves little if phase adjustments and readout delays absorb the gain. A useful test is whether activating the second lane delivers more pairs in the same time while preserving the entanglement across the first.

## References

[1] [Z. Ademi, M. Bassi, C. X. Yu, S. D. Oosterhout, Y. Matsumoto, S. L. de Snoo, A. Sammak, L. M. K. Vandersypen, G. Scappucci, C. Déprez, and M. Veldhorst, Distributing entanglement between semiconductor qubit registers using a shared-control shuttling link, Nat. Nanotechnol. 21, 1666 (2026).](https://doi.org/10.1038/s41565-026-02319-6)

[2] [T. Struck, M. Volmer, L. Visser, T. Offermann, R. Xue, J.-S. Tu, S. Trellenkamp, Ł. Cywiński, H. Bluhm, and L. R. Schreiber, Spin-EPR-pair separation by conveyor-mode single electron shuttling in Si/SiGe, Nat. Commun. 15, 1325 (2024).](https://doi.org/10.1038/s41467-024-45583-7)

[3] [Y. Matsumoto, M. De Smet, L. Tryputen, S. L. de Snoo, S. V. Amitonov, A. Sammak, M. Rimbach-Russ, G. Scappucci, and L. M. K. Vandersypen, Two-qubit logic and teleportation with mobile spin qubits in silicon, Nature 653, 391 (2026).](https://doi.org/10.1038/s41586-026-10423-9)

[4] [N. D. Foster, J. D. Henshaw, M. Rudolph, D. R. Luhman, and R. M. Jock, Dephasing and error dynamics affecting a singlet-triplet qubit during coherent spin shuttling, npj Quantum Inf. 11, 63 (2025).](https://doi.org/10.1038/s41534-025-00996-0)

[5] [Intel, Quantum Computing Explained: What It Is And How It works (November 19, 2026).](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/quantum-computing-explained.html)

[6] [R. Li, L. Petit, D. P. Franke, J. P. Dehollain, J. Helsen, M. Steudtner, N. K. Thomas, Z. R. Yoscovits, K. J. Singh, S. Wehner, L. M. K. Vandersypen, J. S. Clarke, and M. Veldhorst, A crossbar network for silicon quantum dot qubits, Sci. Adv. 4, eaar3960 (2018).](https://doi.org/10.1126/sciadv.aar3960)

[7] [Intel, Intel Debuts 2nd-Gen Horse Ridge Cryogenic Quantum Control Chip (December 3, 2020).](https://www.intel.com/content/www/us/en/newsroom/news/2nd-gen-horse-ridge-cryogenic-quantum-control-chip.html)

[8] [S. Neyens et al., Probing single electrons across 300-mm spin qubit wafers, Nature 629, 80 (2024).](https://doi.org/10.1038/s41586-024-07275-6)

[9] [M. T. Mądzik et al., Operating two exchange-only qubits in parallel, Nature 647, 870 (2025).](https://doi.org/10.1038/s41586-025-09767-5)

[10] [Intel, Intel to Acquire Classiq to Create a Full-stack Quantum Computing Platform (October 26, 2026).](https://www.intel.com/content/www/us/en/newsroom/news/corporate/intel-classiq-accelerate-scalable-quantum-computing.html)
