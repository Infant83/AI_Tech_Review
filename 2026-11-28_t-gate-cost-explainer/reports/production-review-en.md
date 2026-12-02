# T-gate lecture note: English companion production

December 2, 2026 · Editorial team (AEDAUT), with production checks supporting the operations team (ADOPT)

## Edition and preserved scope

The companion title is **Why Quantum Computers Try to Use Fewer T Gates**, matching the established English catalog title. Its subtitle is **From a 45-degree phase shift to the cost of quantum chemistry**. The English edition is dated December 2; the source edition and original source/calculation checks remain dated November 28. The English manuscript translates the Korean note's explanation and five references rather than presenting a new research update.

The translation preserves the 45-degree relative phase, H-T-H probabilities, stabilizer-circuit assumptions, magic-state supply costs, controlled-evolution account of QPE, rotation synthesis, and ELOTE's logical T-cost metric. It retains the exact-ground-state input and classical validation, 95% success requirement, 115 Hamiltonians at 4-16 qubits, median 85.35% reduction against the corrected second-order/uniform-precision baseline, chemical-accuracy threshold, and 76 larger 18-22-qubit cases. The integration editor checked the English draft and clarified approximate universality as approximation of a quantum **unitary**, with author credit to Mantilla Calderón and colleagues.

The Korean manuscript, print/source HTML, fonts, diagram assets and PDF were not edited. The final check explicitly preserved these original hashes:

- `reports/review_ko.md`: `584efcc3c99ffc57adf69dcc9bc5d322bac9f514a658cac3a1763edc93f1bb34`
- `dist/index.html`: `1b7c14920775ce9911fe9d3dd4f587b87fab7873e252b2ac350d2a7ea579b71e`
- `dist/t-gate-explainer-ko.pdf`: `1f015dbf63121fea3852356b1df6d88d869ad265e5edae904566d2baa64d8552`

## Figure, fonts and layout

The English diagram uses the original layout, palette, phase values and ideal state-vector calculation. Its labels, axes and explanatory text were translated. Gate-matrix products and P(0)=[1+cosφ]/2 agree at six stored phase settings to within 10⁻¹². The English plot script checks all text against the figure boundary. The PDF contains the complete 2015×1080 English PNG with exactly the source RGB pixels. This is the note's educational calculation, with no external experimental figure added.

The original licensed Noto font-subset bytes already contain the Latin characters and mathematical symbols needed by the English note. Coverage was verified and the unchanged subsets were embedded. The English companion retains the original 10pt body, 8pt references and 7.4pt production information; it runs to four A4 pages. The first page explains phase and interference, the second pairs the diagram with Clifford gates and error correction, the third connects quantum chemistry to ELOTE, and the fourth holds references, related reading and production information. The last word and citation of each referenced paragraph are bound by a nonbreaking space to prevent an isolated citation line.

## Frozen output and checks

- Final PDF: `dist/en/t-gate-explainer-en.pdf`
- Pages: 4
- Bytes: 191,144
- SHA-256: `4f1ad2955a81ccb3ffcebde8dac5b20cb22fda41df9bf977e4865c8be3a26d2a`

Chrome source proofs at 1440px and 390px passed image-loading, formula, citation and document-overflow checks. All five internal citation destinations resolve to the reference page. The PDF has eight distinct HTTPS destinations: the five primary references, the Korean sibling reader, and English versions of the two related quantum reviews. This production check validates the addresses and internal PDF targets; publication and live HTTPS checks belong to the integration record.

The final PDF was rendered with Poppler and all four pages were visually read, including formulas, figure labels and axes, T₉₅, numerical conditions, references, related links and production information. The integration editor also reviewed all four proof pages. No clipping, overlap, blank page or missing glyph was found. Metadata normalization changed no page pixels in either MuPDF or Poppler. NUL characters, replacement characters, private/file URIs, embedded attachments and JavaScript objects are all absent. Exact checks are preserved in `artifacts/production-pdf-manifest-en.json`; font and HTML records use the corresponding `*-en.json` manifests.

## Models and publication boundary

Start, final and completion captures use this worker's own `CODEX_THREAD_ID`; a parent-session identity was not substituted. The final interval records translation, figure production and PDF production as model `gpt-6.1-sol`, reasoning effort `ultra`, evidence kind `turn_context`. The completion-window public settings are byte-identical to the record compiled into the frozen PDF. Original Korean authoring/source-review model records remain separate from the English work. Public records contain only the allowed model/role fields; conversation identifiers, private evidence and settings remain outside the repository.

No ELOTE benchmark was independently rerun and no separate line-by-line human review was claimed. This production task did not modify the archive registry, publish the companion or send email. Those actions are the integration editor's responsibility under the user's publication request.
