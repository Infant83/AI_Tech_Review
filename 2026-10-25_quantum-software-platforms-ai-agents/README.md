# Quantum software platforms and AI agents

Bilingual AI Tech Review published on 2026-10-25. Korean is canonical; the English edition preserves the same conditions, evidence levels, reported values and verification limits.

Public destinations: [한국어 리뷰](https://infant83.github.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/), [English edition](https://infant83.github.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/en/), and [document archive](https://infant83.github.io/AI_Tech_Review/archive/). The original GitHub Pages addresses currently redirect to the service domain infant83.io.

## Contents

- `reports/review_ko.md`, `reports/review_en.md`: complete article manuscripts.
- `artifacts/hero.webp`: original AI-generated conceptual cover, distinct from a device, circuit or quantitative benchmark.
- `artifacts/check_oracle.py`, `artifacts/oracle_results.json`: independent NumPy teaching calculation and its results.
- `artifacts/synthesis_reported.json`: attributed historical compiler values reported in the cited preprint.
- `artifacts/build_figures.py`: 12 original, outlined SVG figures, comprising three concepts in two languages and desktop/mobile layouts.
- [Figure provenance and scope](artifacts/FIGURE_PROVENANCE.md): original geometry, source data, labels and license boundaries.
- `artifacts/build_review.mjs`: bilingual HTML, content-hashed SVG equations and a strict asset allowlist.
- `artifacts/build_fonts.py`: renamed openly licensed WOFF2 subsets, with the complete source license retained.
- `artifacts/build_pdf.py`: complete A4 PDFs and desktop/mobile browser checks.
- `dist/index.html`, `dist/review_ko.pdf`: Korean outputs.
- `dist/en/index.html`, `dist/en/review_en.pdf`: English outputs.

Private source captures and research notes remain in ignored `notes/`. Screenshots, page renders and local checks remain in ignored `tmp/`. Those files do not enter the public article output.

## Rebuild

Dependencies: Node.js with `marked`, `mathjax-full` 3.2.2 and `playwright`; Chrome for PDF printing; Python with NumPy, Matplotlib, fontTools and brotli. PDF inspection uses pypdf, Pillow and Poppler. Runtime and font paths are supplied as arguments or environment variables, rather than embedded in public outputs.

From this package directory:

```sh
python artifacts/check_oracle.py
python artifacts/build_figures.py --font /path/to/NanumGothic-Regular.ttf --bold /path/to/NanumGothic-Bold.ttf
node artifacts/build_review.mjs --check-math-stability
python artifacts/build_fonts.py --regular /path/to/NanumGothic-Regular.ttf --bold /path/to/NanumGothic-Bold.ttf
node artifacts/build_review.mjs --public-base=https://infant83.github.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/
python artifacts/build_pdf.py --node /path/to/node --modules /path/to/node_modules
```

Set `REVIEW_NODE_MODULES` and/or `CODEX_PRIMARY_RUNTIME_NODE_MODULES` for Node dependencies installed outside this package. Both HTML and PDF builds support selecting one language. Rebuild font subsets after changing either manuscript or the disclosure.

Equation filenames and internal SVG IDs depend on TeX content and display mode. Adding an unrelated equation therefore leaves existing equation bytes unchanged. Figure text is converted to glyph outlines, while article text uses two WOFF2 subsets embedded in CSS. The full Nanum Gothic SIL Open Font License is embedded in the generated CSS and retained separately in production sources.

Only final HTML, PDF, CSS, `hero.webp` and referenced approved SVGs enter each language's `dist/` directory. The only figure stems are `program_paths`, `oracle_semantics` and `synthesis_tradeoff`; responsive variants use explicit `src` attributes. PDF printing selects desktop figures. Public canonical and cross-language links retain directory trailing slashes and absolute public destinations.

## Verification and publication record

Responsible editor: 김현중 / Hyun-Jung Kim. AI assistance: OpenAI Codex; the exact authoring-model identifier was not retained. The review follows Editorial Harness 2026.08 and Scientific Explanation and Visual Communication Principles 1.0 (2026-10-22). Topic, writing and public posting were requested; no line-by-line human approval is claimed.

The production record assigns Korean writing, the original cover, the NumPy example, ecosystem research and publication integration to `root`; Qiskit HLS/Target/agent documentation and scientific audit to `academic_sources`; benchmark denominators to `academic_sources/theory_crosscheck`; Classiq papers, SDK, guarantees, reported data and full English translation to `applications_sources`; original bilingual figures, typesetting and output QA to `review_format`. `applications_sources/translation_audit` independently crosschecked bilingual sources, notation, equations and conditions. Independent explanation and conceptual-cover review, and publication audit are assigned to `publish_audit`.

The NumPy result is an ideal three-qubit teaching calculation, not a QPU, vendor or LLM benchmark. The two Classiq points are author-reported compilation results for historical Classiq 0.60.0; this review did not execute synthesis or establish current performance, global optimality or physical quantum advantage. No account, paid API or QPU was invoked.

The short byline uses `p.byline-disclosure`; the full record uses the standard authoring-disclosure comment markers for centralized publication replacement. These builders do not register archive entries, commit, upload or deploy. A video is not added by default.

## Final local checks

The final PDFs have 11 Korean pages and 13 English pages. All 24 pages were rendered and visually inspected. Desktop/390px output, the original cover and three responsive figure pairs, six equations, 18 references, seven actual production roles, canonical/hreflang, embedded fonts and web-only PDF links passed. There are no missing images, literal emphasis markers, PDF attachments or private paths.

The isolated publication checkout passed 90 repository tests: 89 passed and one optional Python-Markdown test was skipped because its dependency is unavailable. The reviewed PDFs were copied without any byte change from the production workspace. Concurrent, unrelated site-feature edits were excluded from this publication.

An independent final publication audit passed after restoring prior review files: the public-site validator returned no errors, all 46 prior review and 78 prior archive records were preserved, and each language has four byte-identical PDF copies. SVG path-line trailing spaces were normalized in production and reading copies; parsed XML geometry, attributes and text were unchanged, and the generator now applies the same normalization. The finalized PDFs were unchanged.

## Live publication · 2026-10-25

The [Korean review](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/) and [complete English edition](https://infant83.io/AI_Tech_Review/reviews/2026-10-25_quantum-software-platforms-ai-agents/en/) are published with their PDFs in the review and document-archive catalogs. Publication source commit: `559225822b74613910ffe884f1866c91d4fecae0`. The [publish workflow](https://github.com/Infant83/AI_Tech_Review/actions/runs/40158428322) and [Pages deployment](https://github.com/Infant83/AI_Tech_Review/actions/runs/40158506190) succeeded.

Both original language addresses followed the existing redirect to infant83.io, returned HTTP 200 at their final destinations and matched the local reading copies. All 39 checked files—including review assets, both PDFs, archive copies, the hub and catalogs—matched their reviewed local SHA256 values. Domain settings and unrelated site-feature work were not changed by this publication.

Live Chrome QA also passed on the resolved infant83.io pages in both languages at 1440×1000 and 390×844. The cover and all images loaded, all three responsive figure pairs selected correctly, Korean → English → Korean links were clicked successfully, and both PDF links were correct. Document overflow, page errors and console errors/warnings were zero. Screenshots and detailed QA records remain outside public distribution.

## Prose revision · 2026-10-26

The approved revision changes five Korean paragraphs and their English counterparts: the interpretation of the synthesis resource tradeoff, the QuantumKatas result, the possible division of work between an agent and a specialized engine, and two paragraphs presenting the conditional outlook. The opening `101`/`111` example, the return to `101` in the conclusion, and the original contrasts about accumulated verification records and the total cost of a successful calculation are retained.

The October 26 prose-audit harness supplement was applied within the existing scientific structure. The original publication date, October 25 evidence cutoff, Editorial Harness 2026.08 record and original production-role roster remain intact. A dated revision note distinguishes this editing work from the original production: `root` integrated the edits, output and publication; `english_update` reviewed the English correspondence; `publication_audit` reviewed publication consistency. The user selected the proposed revision for publication; this does not imply a new reader-comprehension study or independent scientific experiment.

Both manuscripts retain their titles, heading structure, equations, tables, figures, captions and 18 references. An independent bilingual comparison confirmed that exactly the approved five paragraphs changed in each language. Font subsets were rebuilt for the revised text and disclosure. The updated PDFs contain 10 Korean pages and 13 English pages; all 23 pages were rendered and visually inspected. Desktop and 390px browser checks found no missing images, page errors or horizontal overflow. The four copies of each language's PDF—in the topic output, public review, source archive and public archive—have identical SHA256 values, and the archive catalog records the updated sizes and hashes.

The publication was prepared in an isolated checkout. Unrelated review HTML refreshed by the central publisher was restored, and unpublished interface-design and global editorial-guideline changes were excluded.

## APS references · 2026-10-26

References now follow the numbered Physical Review format in the APS Journals Style Guide for Authors, February 2026. The 18 related-source groups are ordered by first citation in the text and captions, with bracketed labels and working citation links. The Korean and English editions use the same original-language bibliographic text. Explanatory audit sentences and translated link descriptions have been removed from the reference list; the existing authoring and verification disclosures retain the production record.

The preferred Qiskit overview citation names its 12 authors; the TKET overview names its six authors and links the published journal article. The CUDA-Q author is the development team named in the cited commit's CITATION.cff. Other preferred software citations and the inspected code versions remain identifiable. The manuscript titles, scientific text, equations, tables and figure geometry are unchanged apart from citation numbers and the reference heading. The source-level reference manifest records the old/new numbering and final bibliographic entries and is excluded from the website asset allowlist.

`aps_standard_audit` checked the official APS format, `software_credit_metadata` checked the cited projects' author and citation records, and `bibliography_source_index` checked original documentation titles and the final bilingual correspondence. `root` integrated reference typography, output and publication. The updated PDFs have 11 Korean pages and 13 English pages; all 24 pages were rendered and visually inspected. Each PDF contains 21 public citation links and no file-URL links or attachments. All four PDF copies per language are byte-identical.

The citation standard is recorded in the repository's reference-style guide and linked from the authoring instructions and editorial policy. The original publication date and October 25 scientific evidence cutoff remain intact; the dated reference revision is recorded separately.

## 2026-12-25 한영 개정

정답표를 명세와 독립적으로 만드는 이유와 두 덧셈기의 자원 차이를 풀었다. QuantumKatas의 통과 건수는 표 6에서 환산했다. 초판의 제품 판단과 근거 기준일을 유지하고, 2026년 12월 25일에 문서 판본과 디코더 지연의 근거를 보강했다. 3큐비트 교육 계산만 다시 실행했다. 10월판의 표지와 그림, 수식, 발행일과 작성 이력을 보존했다. [참고문헌 기록](artifacts/reference-manifest.json)은 한영 공통 19개 항목과 이번 개정 전후 원고의 해시를 담는다. [개정판 모델 기록](artifacts/ai-model-provenance-20261225.json)의 확인일은 UTC 기준이다.
