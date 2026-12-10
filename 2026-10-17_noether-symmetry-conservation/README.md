# Noether’s theorems in scientific computing

Bilingual AI Tech Review, prepared for public publication on 2026-10-17. Korean is canonical; English is provided alongside it. Public review: https://infant83.github.io/AI_Tech_Review/reviews/2026-10-17_noether-symmetry-conservation/ . Both PDFs are also registered in the document archive.

## Contents

- `reports/review_ko.md`, `reports/review_en.md`: complete article sources.
- `artifacts/hero.webp`: AI-generated conceptual cover, not experimental evidence.
- `artifacts/symmetry_*.svg`, `artifacts/integrator_*.svg`: deterministic explanatory figures.
- `artifacts/build_review.mjs`: self-contained bilingual HTML and static SVG equation generation.
- `artifacts/build_fonts.py`: local, openly licensed font subsets used by both HTML and PDF.
- `artifacts/build_pdf.py`: complete-article PDF output and desktop/mobile browser checks.
- `artifacts/build_figures.py`, `artifacts/oscillator_data.csv`, `artifacts/oscillator_results.json`: original numerical illustration and reproducible values.
- `figure-manifest.json`: cover prompt, built-in image-generation method, saved asset paths and figure provenance.
- `notes/source_checks.md`: local scholarly and bibliographic checking record.
- `dist/index.html`, `dist/review_ko.pdf`: Korean deliverables.
- `dist/en/index.html`, `dist/en/review_en.pdf`: English deliverables.
- `tmp/pdfs/`: local visual-QA material; excluded from deliverables.

## Rebuild

Use Node.js with `marked`, `mathjax-full` 3.2.2 and `playwright`; Chrome must be installed for PDF printing. Python fontTools and brotli are required for WOFF2 subsets. Matplotlib is used by the separate numerical-illustration builder. Dependency directories and font input paths are supplied at runtime and are not embedded as host paths in final output.

```sh
python artifacts/build_fonts.py --regular /path/to/open-font-regular.ttf --bold /path/to/open-font-bold.ttf
python artifacts/build_figures.py --font /path/to/open-font-regular.ttf
node artifacts/build_review.mjs
python artifacts/build_pdf.py --node /path/to/node --modules /path/to/node_modules
```

If dependencies are not installed next to the package, set `NOETHER_NODE_MODULES` to a directory containing `mathjax-full`, and `CODEX_PRIMARY_RUNTIME_NODE_MODULES` to the directory containing `marked` and `playwright`. For font input, use a compatible openly licensed Korean font, such as Nanum Gothic; the subset builder retains the font’s embedded copyright and licensing information in `artifacts/font-license.txt` and the deliverables.

The HTML builder uses relative language/PDF links by default. Supply `--public-base=https://.../` for canonical, hreflang, Open Graph and cross-language URLs. Openly licensed font subsets and their full license are embedded in the generated CSS so public assets do not depend on sibling font files. No upload, public-site registration, commit or deployment is performed by these builders. The registered review is published through the repository's existing GitHub Pages workflow.

## Editorial boundaries

Responsible editor: Hyun-Jung Kim / 김현중. AI assistance: OpenAI Codex. Actual roles are recorded as `root` (synthesis and writing), `academic_sources` (academic source checking), `applications_sources` (applications and primary-source research), and `review_format` (format, typesetting and output checks). The exact authoring-model identifier was not retained. The user requested the topic and writing; no line-by-line human approval is claimed. The review follows AI Tech Review Editorial Harness 2026.08.

The article distinguishes reported scientific results, explanatory reconstructions and proposed applications. The numerical illustration is a teaching example rather than a reproduction of a cited experiment. Fonts, equations and local figures are bundled so no browser-side math service or external font download is needed.

## Explanation revision on 22 October 2026

The original eleven-section scope and fourteen references are retained. The revision applies the shared explanation guidance to the article itself. Its central argument is that symmetry supplies constraints for model design and tests for computed results, while physical-model accuracy, learned-function accuracy and numerical integration remain separate questions. The conceptual cover and existing video files are unchanged.

This section also serves as the article's explanation brief; a duplicate planning document is unnecessary.

| Relationship to explain | Article passage | Figure or quantity to read | Connection to the next question |
|---|---|---|---|
| A valid conservation law can expose a numerical artifact | §§1–3 introduce the spring, action, canonical momentum and the conserved charge | The same spring exchanges kinetic and elastic energy; the action assigns a value to each candidate path | Which assumptions and boundaries make a conserved quantity constant? |
| Local conservation permits changes inside an open region | §4 interprets the continuity equation before the symmetry diagram | Read its three conditions in sequence, then distinguish the two theorems | Does a whole expanding spacetime have the required time symmetry? |
| The discrete update changes energy accumulation | §6 defines dimensionless coordinates and derives Euler's per-step increase | Read the logarithmic energy ratio first, then the linear enlargement near one; both axes show E/E₀ | Does a learned model preserve the right function, and does its integrator preserve the intended motion? |
| A structural constraint supplies a useful but limited test | §§7–11 distinguish learned Hamiltonians, force symmetry and quantum verification | Interpret the Hamilton equations, energy gradients, retained probability and practical comparison table | Return to the initial question: identify what is conserved and diagnose why a computation departs from it |

The source recheck corrected the continuity-equation caption, clarified energy exchange in reduced chemical/thermal models, specified the translationally invariant interaction potential, and separated direct sample rejection from the quantum experiment's expectation-value post-processing. First-use terms retain disciplinary names and symbols with concrete explanations.

Original publication remains 17 October 2026. The revised article and source recheck are dated 22 October 2026. Human line-by-line approval and a reader-comprehension study have not been performed.

Final local checks: Korean 14-page and English 16-page PDFs were rendered and visually inspected in full, with equation/figure pages checked at readable resolution. A literal emphasis marker and an isolated Korean sentence ending were repaired and rechecked. Desktop/mobile HTML at 1440/390 px has no missing assets or horizontal overflow; language, anchor and PDF links resolve. PDF metadata, text and annotations contain no private host paths. The publisher's six privacy unit tests pass. The numerical CSV, results JSON and conceptual cover remain byte-for-byte unchanged. `noether_revision_reader` independently summarized the revised argument without planning notes; `noether_output_qa` performed the complete output inspection. QA images and support reports remain in ignored local `tmp/` folders rather than public deliverables.

The cover was created with the built-in `image_gen` tool and saved as `artifacts/hero.webp` (1600 × 900). The complete final prompt is retained in [figure-manifest.json](figure-manifest.json): it requests a text-free conceptual scientific editorial illustration of repeated brass rings and a continuous blue ribbon, evoking symmetry under translation, rotation and time evolution. The cover is not scientific data.

## Editorial revision - 2026-12-10

AEDAUT retained the original publication date (17 October 2026), scientific evidence cutoff (22 October 2026), teaching calculation, formulas, figures, cover and existing bilingual videos. The present primary-source recheck was on 9 December 2026 UTC (10 December in Korea). Three unraised performance caveats were removed from each language, and APS first-use numbering, original titles, author credits and formal bibliography were corrected.

The existing Korean15-page and English18-page PDFs were regenerated and every page was independently opened. Existing archive copies use the same PDFs. Revision model settings are recorded in `artifacts/ai-model-provenance-20261210.json`; original missing models are not reconstructed. No experiment, video generation or human reader study was added. Candidate and actual publication status are recorded in [the sequential audit](../.automation/writing-reviews/legacy-refresh/2026-12-10-noether/README.md). Publication of source `092e6e5e188f15fc37bd2a320128e65dceb0ed23` is verified in [workflow run 48367845678](https://github.com/Infant83/AI_Tech_Review/actions/runs/48367845678): build, deploy, notify-readers and backup verification/upload succeeded. The original workflow and recovery-copy failure at keep-three retention remain recorded; retention is pending with ADOPT in [the existing issue](../operations/issues/OPS-e700c2f8-42ac-4223-a572-ec8a0bc29867.json). Scoped HTTPS and recorded browser checks passed under successor release `f8d3ef01c2264dbb31a0b8536a81506c1573ee09`; original source and current verified release are distinguished.
