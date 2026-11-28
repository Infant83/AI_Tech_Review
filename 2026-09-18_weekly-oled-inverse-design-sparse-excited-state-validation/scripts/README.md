# Existing issue rebuild

This adapter updates only the two existing web pages and the existing English
technical brief. It preserves the original 18 September 2026 publication and
17 September 2026 evidence cutoff; the editorial revision is dated 29 November
2026. It creates no new PDF language, cover or video.

```sh
python3 scripts/build_technical_brief_pdf.py \
  --font-regular "$ATRL_FONT_REGULAR" \
  --font-bold "$ATRL_FONT_BOLD" \
  --font-italic "$ATRL_FONT_ITALIC" \
  --font-bold-italic "$ATRL_FONT_BOLD_ITALIC" \
  --font-symbols "$ATRL_FONT_SYMBOLS" \
  --image-cache-dir "$ATRL_PRIVATE_RASTER_CACHE" \
  --qa-report "$ATRL_PRIVATE_PDF_QA" \
  --created-at "$ATRL_EDITION_CREATED_AT" \
  --replace-output
python3 scripts/build_review.py
```

Run from this issue directory; supply the existing isolated Python dependencies
through the caller's `PYTHONPATH` if necessary. The PDF adapter uses ReportLab,
pypdf and the shared Markdown converter. Font paths and QA/raster-cache
directories stay outside the public repository. The English brief contains one
existing hero image. The two original web SVGs are checked by hash but are not
added to the brief.

The PDF reads the frozen public model record at
`artifacts/ai-model-provenance.json` through the shared provenance validator and
disclosure renderer. It never reads local configuration or private session logs
during production. Earlier writing-time models remain unconfirmed.

The web adapter uses the common Markdown parser and HTML packager with this
issue's fixed original templates. Retired section fragments must be assigned to
their continuing discussion in `rendering-settings.json`; a missing fragment
stops the build. Source assets are hash checked before and after packaging.
The public publisher adds its normal colophon from the review registration.

After PDF creation, render and directly inspect every page, verify strict text
extraction, citations, metadata, URI actions and the three unchanged source
images. After web packaging, inspect both languages and their actual public
file paths. Production does not itself certify visual QA or publish anything.

