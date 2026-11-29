# Chemical Bayesian optimization and transfer learning

Original review and evidence cutoff: 2026-09-19. Editorial revision and source recheck: 2026-11-30. Korean canonical with an English translation.

This is a methods explainer and public-code review prompted by Thijs Stuyver's announcement of *Robust Transfer Learning for Bayesian Optimization of Chemical Reactions* in Digital Discovery, DOI [10.1039/D6DD00527F](https://doi.org/10.1039/D6DD00527F).

## Original review: evidence and limits (2026-09-19)

| Claim | Checked source | Scope |
|---|---|---|
| Publication and authors | Author's LinkedIn post; Crossref publisher DOI record | Journal article exists. Precise online date not inferred from DOI creation time. |
| Positive and negative transfer, two-phase protocol | Complete abstract registered for preprint v2, DOI 10.26434/chemrxiv.15006440/v2 | Qualitative author claims; journal full-text changes unverified. |
| Dimension-aware GP prior and earlier study | ACS publisher-hosted Figshare abstract; Crossref DOI 10.1021/acs.jctc.6c00251 | Earlier paper published online 2026-05-15, JCTC 22(11), 5594–5608. |
| Prior formulas and implementation settings | TL-ChemBO commit a35276cdbf8b8c6dde4d71c224b918e04ddf52c2 | Read-only code inspection and limited construction probes. |
| A+B task labels at start of C | `transfer_loop.py`, same commit | Probe confirms both historical A and initial target B are assigned training. No assertion about final journal intent. |
| Thirty iterations, batch one, P 5/10/15 | `transfer_loop.py` and `run.sh`, same commit | Settings, not reported gains or universal choices. |
| Existing experimental table lookup | `base/benchmarking.py`, `base/transfer_utils.py` | Retrospective simulation; no full campaign independently run. |
| OLED application and future switching rules | Review analysis | Proposals; no OLED results claimed. |

The final journal full text and supplement could not be inspected because of access restrictions. Figure-level gains, uncertainty intervals, precise stress-test outcomes and changes from the preprint remain unverified. Performance plots and gain percentages are deliberately absent. The transfer tutorial repository was empty at inspection and was not used as evidence.

## Rebuild

Run `python3 build.py` from this directory. It uses standard Python and the checked-in web illustration to assemble `dist/` and deterministic explanatory SVGs. Publish from the repository root with:

```sh
python3 scripts/prepare_publication.py --output output/publication-candidate --review 2026-09-19_transfer-learning-chemical-bayesian-optimization
```

`verify_source.py` accepts the path to a checkout of the pinned TL-ChemBO commit. It requires pandas. It extracts the inspected functions using Python's AST, substitutes minimal dependencies, checks task labels and prior construction, and fits no GP. It does not reproduce benchmark performance.

## Public assets

Only the final bilingual HTML, WebP hero and language-specific SVGs are referenced by the pages and copied to the public review directory. No downloaded paper, private conversation, raw browsing capture or source API response is distributed.

Original 2026-09-19 record: Responsible editor: Hyun-Jung Kim. AI assistance: one Codex agent. Exact model identifier not retained. Human publication authorization is not represented as a line-by-line review. Editorial Harness 2026.08 and scientific-stop-slop-ko publication copyediting applied.

Copyediting audit: repetitive emphasis and unsupported performance language removed; prior formulas, task labels, iteration counts and scope retained; final journal performance and supplementary details remain unverified.

## Editorial revision (2026-11-30)

The original access limitation above describes the September edition. During this revision, an independent reviewer reached the final open-access RSC HTML and read the main sections, methods, tables and figure captions. Selected extracted text/captions from SI pages 2, 3, 5, 6, 7, 9, 10 and 13 were checked. The whole SI was not visually audited. The ACS predecessor remains abstract/bibliography-only; the exact ChemRxiv v2 abstract and version were checked without a full preprint-PDF comparison. LogEI formal proceedings metadata and selected method sections were checked. These current scopes are recorded in the dated manuscript and [primary-source audit](../.automation/writing-reviews/legacy-refresh/2026-11-30-chemical-bo/source-review-primary.json).

The revised prose begins with a ligand change and the choice of the next experiment. Repeated ranking, device-demonstration and automatic-switching disclaimers were reduced while the fixed-code conditions, uniform-coordinate assumption, two dimension-dependent priors, retrospective lookup, AUC definition and OLED evaluation proposal remain. The final paragraph now distinguishes switch timing from task-label assignment. The original bilingual titles and approved hub summaries are preserved; the subtitle describes the method directly.

Five formal references follow first citation order. The duplicate ACS collection route is merged into its paper, and all five LogEI authors and the formal NeurIPS reference are supplied. Existing `ref1`–`ref6` fragment destinations remain available: list ordering supplies citation numbers while the original fragment IDs are retained, with `ref5` an alias for the prior paper.

The existing task-label/hyperprior construction probe was rerun; a small static AUC calculation checked its definition. No complete BO campaign, GP fitting or OLED experiment was run. All existing illustration and SVG bytes are preserved, and no PDF, cover or video was added. The pinned commit differs from the Zenodo v1.0.0 tag by README only; the reviewed commit is cited explicitly rather than relabelled as that archive version.

The current build reads the [frozen model record](../.automation/writing-reviews/legacy-refresh/2026-11-30-chemical-bo/ai-model-provenance-final.json) and substitutes the canonical manuscript disclosure token. It does not read the CI host's Codex settings. Four current editorial roles have recorded `gpt-6.1-sol` / `ultra` client turn settings, checked on 2026-11-29 UTC for the 2026-11-30 KST revision. The original unknown exact model and single-agent assistance remain historical records. No line-by-line human review or reader study is claimed.

Source manuscript and scientific/prose checks are distinct from candidate generation and actual deployment verification. Current publication evidence is maintained in the [dated sequential-review audit](../.automation/writing-reviews/legacy-refresh/2026-11-30-chemical-bo/README.md).
