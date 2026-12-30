"""Make the public DQE edition from the privately retained two-page original.

Run with Python 3, PyMuPDF, Pillow and pypdf. No external links are followed.
The input is not distributed. Only the redundant recent-issues line is removed.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re

import fitz
from PIL import Image, ImageChops
from pypdf import PdfReader

DOC = "2026-12-30-daily-quantum-exercise"
LINKS = ["https://www.cs.princeton.edu/courses/archive/spr05/cos423/lectures/06dynamic-programming.pdf",
         "https://arxiv.org/pdf/1811.09465"]
TITLE = "탑승교 한 곳을 어느 항공편에 내줄까?"
PRIVATE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:file|mailto):|/Users/|/home/|/private/tmp/|"
                     r"mail\.google|unsubscribe|message-id:|(?:token|signature|api_key|utm_source)=", re.I)
BLOCK = re.compile(r"/(?:JavaScript|JS|OpenAction|AA|Launch|RichMedia|GoToR|SubmitForm|ImportData|"
                   r"EmbeddedFile|EmbeddedFiles|FileAttachment|AcroForm|XFA|Sound|Movie|Rendition)\b")


def inspect(pdf, raw):
    assert len(pdf) == 2 and not pdf.needs_pass and not pdf.embfile_count()
    assert not pdf.get_xml_metadata() and not any(pdf.get_page_images(i) for i in range(2))
    assert len(PdfReader(io.BytesIO(raw), strict=True).pages) == 2
    for i in range(1, pdf.xref_length()):
        obj = pdf.xref_object(i)
        assert not BLOCK.search(obj) and not PRIVATE.search(obj)
        if re.search(r"/S\s*/URI\b", obj):
            assert any(url in obj for url in LINKS)
        if pdf.xref_is_stream(i) and "/Length1" not in obj:
            assert not PRIVATE.search(pdf.xref_stream(i).decode("latin1"))
    assert not PRIVATE.search(str(pdf.metadata))
    for page in pdf:
        assert not page.first_widget and not page.first_annot
        assert not PRIVATE.search(page.get_text())
        assert all(u != 0xfffd for run in page.get_texttrace() for u, *_ in run["chars"])
    assert [x["uri"] for p in pdf for x in p.get_links() if x["kind"] == fitz.LINK_URI] == LINKS
    assert sum(len(p.get_links()) for p in pdf) == 2


def rendered(page):
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def main(source, out):
    raw = source.read_bytes()
    with fitz.open(stream=raw, filetype="pdf") as original:
        inspect(original, raw)
        assert TITLE in original[0].get_text() and "2026.12.30" in original[0].get_text()
        assert original[1].get_contents()[-1] == 127
        assert original.xref_stream(127).startswith(b"\nq\nBT\n1 0 0 1 44 143.89 Tm")
        history = original[1].get_text("blocks")[-1][4]
        assert history.startswith("최근 호") and "12.28" in history
        with fitz.open(stream=raw, filetype="pdf") as edited:
            edited.update_stream(127, b"q\nQ\n")
            edited.set_metadata({"title": TITLE, "subject": "Daily Quantum Exercise · 2026-12-30",
                                 "author": "Agentic Tech Review Letters", "creator": "AEDAUT"})
            public = edited.tobytes(garbage=4, deflate=True, no_new_id=True)
        with fitz.open(stream=public, filetype="pdf") as pdf:
            inspect(pdf, public)
            assert original[0].get_text() == pdf[0].get_text()
            assert original[1].get_text().replace(history, "") == pdf[1].get_text()
            assert [p.get_links()[0]["from"] for p in original if p.get_links()] == [pdf[1].get_links()[0]["from"]]
            for before, after in zip(original[1].get_links(), pdf[1].get_links()):
                assert before["from"] == after["from"]
            boxes = [ImageChops.difference(rendered(original[i]), rendered(pdf[i])).getbbox() for i in range(2)]
            assert boxes[0] is None and boxes[1] and boxes[1][1] >= 1374 and boxes[1][3] <= 1402
            fonts = [pdf.extract_font(f[0])[3] for f in pdf[0].get_fonts()]
            assert fonts and fonts == [original.extract_font(f[0])[3] for f in original[0].get_fonts()]
    assert raw != public
    out.mkdir(parents=True, exist_ok=True)
    (out / (DOC + ".pdf")).write_bytes(public)
    print(json.dumps(dict(document_id=DOC, original_issue_date="2026-12-30", public_editing_date="2026-12-30",
                          public_sha256=hashlib.sha256(public).hexdigest(), public_bytes=len(public), page_count=2,
                          strict_parse="passed", original_font_programs_unchanged=True, links=LINKS,
                          changed_pixel_bounds_144dpi=boxes, edit="Removed recent-issues line on p. 2 and set public metadata.",
                          retained="All other text, formulas, graphics, credits, page order, targets and rectangles.",
                          rights_scope="Authorized educational edition with synthetic data and original chart. References linked only.",
                          checks="No private contact or path, script, launch action, widget, embedded file or additional URI found."), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    main(args.source, args.out)
