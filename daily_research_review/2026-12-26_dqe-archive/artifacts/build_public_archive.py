"""Rebuild the two-page public edition from a verified, privately held PDF.

Only the issue-history footer changes visually. Repair copying of three digit
variants and split one pair of adjacent Korean CIDs without moving any glyph.
Keep all QA images and the source PDF outside the publication tree.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

import fitz
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from ai_model_provenance import validate_public_provenance

ISSUE = "2026-12-26"
DOC_ID = ISSUE + "-daily-quantum-exercise"
TITLE = "진동이 두 배가 되면 양자 측정값도 달라질까?"
MATHWORKS = "https://www.mathworks.com/help/predmaint/ug/Rolling-Element-Bearing-Fault-Diagnosis.html"
QFTGATE = "https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate"
EDIT = (38, 802, 369, 820)
DIGITS = {0xF6B1: "0", 0xF6B3: "2", 0xF6B5: "4"}
REQUIRED = (
    "2026.12.26", "5(m/s²)²이상", "3,-1,-1,-1", "6,-2,-2,-2", "직사각창과주기연장",
    "X₁=(x₀−x₂)−i(x₁−x₃)", "X₃=X₁*", "2exp(−2n×0.10²)", "ln40≈3.689",
    "1,000/4=250Hz", "X₁=4,X₃=4", "S=(16+16)/16=2", "M=12,S=8",
    "(2,0,−2,0)", "(1,−1,1,−1)", "B=2A", "|Xₖ|²/(L‖x‖²)", "p=S/M=2/3", "S=Mp",
    "±0.3", "±1.2", "2exp(−0.02n)≤0.05", "n≥ln(40)/0.02=184.44…", "185샷이면충분하다",
    "4.2ms", "4+4+185×0.05=17.25ms", "140샷", "같은상한으로95%를보증할수없다",
    "고전경로를채택한다", "(15−8)/185=0.037837…ms", "RollingElementBearingFaultDiagnosis",
    "IBMQiskit,QFTGate", "1/2", "2/2",
)
PRIVATE = re.compile(
    r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/(?:Users|home|private/tmp)/|file:/{2}|"
    r"authuser=|unsubscribe|mail\.google|message-id:|mailto:|utm_\w+=|(?:token|signature|api_key)=",
    re.I,
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(text):
    return "".join(text.split())


def inspect_digits(doc):
    # The source has no Unicode mapping for these alternate digit forms.
    # Compare drawing commands to mapped digits in the same embedded CFF.
    font = TTFont(io.BytesIO(doc.extract_font(6)[3]))
    glyphs = font.getGlyphSet()

    def outline(cid):
        pen = RecordingPen()
        glyphs[font.getGlyphName(cid)].draw(pen)
        return pen.value

    assert b"<0009> <001b> <0028>" in doc.xref_stream(7)
    counts = Counter(gid for page in doc for span in page.get_texttrace()
                     for u, gid, *_ in span["chars"] if u == 0xFFFD)
    assert counts == {0xF6B1: 5, 0xF6B3: 4, 0xF6B5: 1}
    measurements = {}
    for cid, digit in DIGITS.items():
        regular = ord(digit) - 0x28 + 9
        expected, variant = outline(regular), outline(cid)
        assert [v[0] for v in expected] == [v[0] for v in variant]
        delta = max(abs(x - y) for a, b in zip(expected, variant)
                    for p, q in zip(a[1], b[1]) for x, y in zip(p, q))
        assert delta < 32
        measurements[digit] = dict(occurrences=counts[cid], source_cid=cid, regular_cid=regular,
                                   max_coordinate_delta_font_units=delta, same_contour_commands=True)
    return measurements


def edit(doc):
    # This form contains just the history and page label. The form's horizontal
    # origin is 38 pt. The first digit of the retained label starts at 371.802.
    prefix, body = doc.xref_stream(91).split(b"1 0 0 -1 1 10.54 Tm\n[<")
    label = b"00130001001000010013>]TJ\nET\nQ\n"
    assert body.endswith(b"057405740001" + label)
    doc.update_stream(91, prefix + b"1 0 0 -1 333.802 10.54 Tm\n[<" + label)
    cmap = doc.xref_stream(7)
    assert cmap.count(b"endcmap") == 1 and b"<f6b" not in cmap.lower()
    delta = b"3 beginbfchar\n<f6b1> <0030>\n<f6b3> <0032>\n<f6b5> <0034>\nendbfchar\n"
    doc.update_stream(7, cmap.replace(b"endcmap", delta + b"endcmap"))
    # Some extractors join the two adjacent CIDs for 채택 as a surrogate pair.
    # Split the hex operand in the same TJ array. No spacing or glyph change.
    text = doc.xref_stream(93)
    assert text.count(b"da3fded8") == 1
    assert b"<da3f> <cc44>" in cmap and b"<ded7> <ded8> <d0dc>" in cmap
    doc.update_stream(93, text.replace(b"da3fded8", b"da3f><ded8"))
    return body.removesuffix(b"057405740001" + label)


def figure(page):
    # Work in points from the page's top left. Each 99 pt is 1 ms and the
    # zero grid line is at y=270, with 13 pt per m/s².
    shapes = page.get_drawings()
    ticks = [m["rect"].y0 for m in shapes if m["rect"].width == 328]
    assert ticks == [296, 283, 270, 231, 192]
    lines = [m for m in shapes if len(m["items"]) == 3]
    markers = [m for m in shapes if m["type"] == "fs" and m["rect"].width == 6]
    assert len(lines) == 2 and len(markers) == 8
    assert [m["dashes"] for m in lines] == ["[] 0", "[ 4 3 ] 0"]
    series = {"A": [3, -1, -1, -1], "B": [6, -2, -2, -2]}
    for i, values in enumerate(series.values()):
        coords = [(90 + 99*j, 270 - 13*v) for j, v in enumerate(values)]
        segments = [(tuple(a), tuple(b)) for op, a, b in lines[i]["items"] if op == "l"]
        assert segments == list(zip(coords, coords[1:]))
        for m, (x, y) in zip(markers[4*i:4*i+4], coords):
            assert m["rect"] == fitz.Rect(x-3, y-3, x+3, y+3)
            assert [item[0] for item in m["items"]] == (["re"] if i else ["c"]*4)
    return {"sample_times_ms": [0, 1, 2, 3], "acceleration_m_s2": series,
            "vector_lines_and_markers_verified": True, "synthetic_samples": True}


def inspect_structure(doc, reader):
    assert len(reader.pages) == len(doc) == 2
    assert not reader.is_encrypted and not doc.needs_pass and not doc.embfile_count()
    assert not doc.get_xml_metadata() and not reader.trailer.get("/Prev")
    assert set(reader.trailer["/Root"]) == {"/Type", "/Pages"}
    assert not any(p.get_images() for p in doc)
    assert not PRIVATE.search("\n".join(p.get_text() for p in doc) + str(reader.metadata))
    forbidden = set(("/OpenAction /AA /JS /JavaScript /Launch /EmbeddedFiles /EmbeddedFile /XFA "
                     "/AcroForm /RichMedia /Filespec /EF /GoToR /SubmitForm /Next /Sound /Movie "
                     "/Collection /OCProperties /Metadata /Names /Encrypt /ImportData /GoToE").split())
    visited = set()

    def walk(obj):
        if hasattr(obj, "get_object"):
            obj = obj.get_object()
        if id(obj) in visited:
            return
        visited.add(id(obj))
        if isinstance(obj, dict):
            assert not forbidden.intersection(obj)
            for child in obj.values():
                walk(child)
        elif isinstance(obj, (list, tuple)):
            for child in obj:
                walk(child)
        elif isinstance(obj, str):
            assert not PRIVATE.search(obj)

    walk(reader.trailer)
    links = []
    for page in reader.pages:
        for ref in page.get("/Annots", []):
            ann = ref.get_object()
            assert set(ann) == {"/A", "/Rect", "/BS", "/Subtype", "/NM"}
            assert ann["/Subtype"] == "/Link" and re.fullmatch(r"fitz-L[0-9]+", ann["/NM"])
            action = ann["/A"].get_object()
            assert set(action) == {"/S", "/URI"} and action["/S"] == "/URI"
            links.append(str(action["/URI"]))
    assert not doc[0].get_links() and links == [MATHWORKS]*12 + [QFTGATE]*11
    boxes = doc[1].get_links()
    assert [a["uri"] for a in boxes] == links
    for url, positive in [(MATHWORKS, 11), (QFTGATE, 9)]:
        assert sum(a["uri"] == url and not a["from"].is_empty for a in boxes) == positive
    assert sum(a["from"].width == 0 for a in boxes) == 3
    assert not any(fitz.Rect(EDIT).intersects(a["from"]) for a in boxes)
    for ref in range(1, doc.xref_length()):
        desc = doc.xref_object(ref)
        assert not PRIVATE.search(desc)
        assert not forbidden.intersection(re.findall(r"/[A-Za-z]+", desc))
        if doc.xref_is_stream(ref):
            assert not PRIVATE.search(doc.xref_stream(ref).decode("latin1"))
    return [(a["uri"], tuple(a["from"])) for a in boxes]


def inspect_fonts(doc):
    fonts = []
    for ref in sorted({f[0] for p in doc for f in p.get_fonts(full=True)}):
        name, _, _, raw = doc.extract_font(ref)
        tf = TTFont(io.BytesIO(raw))
        rec = {str(k): sorted({n.toUnicode() for n in tf["name"].names if n.nameID == k})
               for k in (0, 1, 2, 5, 13, 14)}
        assert tf["OS/2"].fsType == 0 and rec["0"] and rec["5"]
        cmap = int(doc.xref_get_key(ref, "ToUnicode")[1].split()[0])
        assert not re.search(rb"<[A-Fa-f0-9]{5}>", doc.xref_stream(cmap))
        fonts.append(dict(embedded_name=name, font_program_sha256=sha(raw), fsType=0, name_records=rec))
    assert {f["embedded_name"] for f in fonts} == {"Noto Sans CJK KR Regular", "Noto Serif Regular"}
    assert len(fonts) == 2
    return fonts


def streams(document):
    return [document.xref_stream(i) for i in range(1, document.xref_length()) if document.xref_is_stream(i)]


def verify_text(old, new, old_reader, new_reader, removed):
    for i in range(2):
        old_text, new_text = old[i].get_text(), new[i].get_text()
        assert old_text.translate(DIGITS).replace(removed, "") == new_text
        a, b = [compact(r.pages[i].extract_text()) for r in (old_reader, new_reader)]
        expected = a.translate(DIGITS).replace(chr(0x9FED8), "채택").replace(compact(removed), "")
        assert expected == b
        assert compact(new_text) == b
        assert "2026.12.26" in b and f"{i+1}/2" in b
        assert not re.search(r"[\ud800-\uf8ff\ufffd\U00010000-\U0010ffff]", b)
        assert not PRIVATE.search(b) and "최근호" not in b and compact(removed) not in b
    for text in ("".join(page.get_text() for page in new), "".join(p.extract_text() for p in new_reader.pages)):
        assert all(s in compact(text) for s in REQUIRED), [s for s in REQUIRED if s not in compact(text)]
    assert not any(u == 0xFFFD or gid == 0 for p in new for span in p.get_texttrace()
                   for u, gid, *_ in span["chars"])
    assert not new[1].get_text(clip=fitz.Rect(EDIT))
    assert new[1].get_text(clip=fitz.Rect(370, 802, 395, 820)).strip() == "2 / 2"


def render_and_compare(old, new, qa_dir):
    results = []
    for i, (a, b) in enumerate(zip(old, new), 1):
        pages = []
        for label, page in [("original", a), ("public", b)]:
            pix = page.get_pixmap(dpi=144, alpha=False)
            pix.save(qa_dir / f"{label}-{i}.png")
            pages.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
        assert pages[0].size == pages[1].size
        diff = ImageChops.difference(*pages)
        bounds = diff.getbbox()
        colors = diff.getcolors(maxcolors=65536)
        assert colors is not None
        changed = sum(n for n, c in colors if c != (0, 0, 0))
        if i == 2:
            diff.paste((0, 0, 0), tuple(v*2 for v in EDIT))
            assert changed > 0
        assert not diff.getbbox(), diff.getbbox()
        results.append(dict(page=i, changed_pixels=changed, changed_pixel_bounds=bounds,
                            changed_pixels_outside_declared_edit=0))
    return results


def visual_review(digest):
    # Approval covers only the bytes rendered in both engines.
    if digest != "b96e2f90045d293092fc1b6945f66091c960b914a505a8675fed9a5c130d9c4d":
        return {"status": "new output, visual review required"}
    return {
        "status": "passed, both original and public pages inspected in both engines",
        "checked_on": ISSUE, "original_pages_rendered": [1, 2], "public_pages_rendered": [1, 2],
        "render_engines": ["PyMuPDF 1.26.7 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixels_by_source_page": [0, 3602],
        "poppler_changed_pixel_bounds_by_source_page": [None, [79, 1616, 702, 1633]],
        "poppler_changes_outside_declared_edits": [0, 0],
        "assessment": [
            "Page 1 retains both traces, markers, axis labels, sample values and units. The problem, DFT convention, negative exponent, timing assumptions and page number are legible.",
            "Page 2 retains the four parts of the solution, norm, superscripts, shot bound, time comparisons, maintenance criteria, credits, links and page number. Only the issue history was removed from the footer."
        ],
        "human_sentence_review": "not performed",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-pdf", type=Path, required=True)
    ap.add_argument("--expected-source-sha256", required=True)
    ap.add_argument("--ai-provenance", type=Path, required=True)
    ap.add_argument("--qa-dir", type=Path, required=True)
    ap.add_argument("--check-only", action="store_true", help="Compare a fresh build with the saved public files")
    args = ap.parse_args()
    if not __debug__:
        ap.error("Run without Python optimization so all PDF checks execute.")
    root = Path(__file__).resolve().parents[1]
    for path in (args.qa_dir, args.source_pdf):
        assert not path.resolve().is_relative_to(root.parents[1]), "Keep source PDF and rendered images outside Git"
    data = args.source_pdf.read_bytes()
    assert sha(data) == args.expected_source_sha256
    args.qa_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    model_bytes = args.ai_provenance.read_bytes()
    model = validate_public_provenance(json.loads(model_bytes))
    assert model["checked_on"] == ISSUE
    assert {r["role"] for r in model["roles"]} == {
        "authoring", "scientific-review", "pdf-production", "publication-audit"}
    pdf_role, = [r for r in model["roles"] if r["role"] == "pdf-production"]
    assert pdf_role["evidence_kind"] == "turn_context"
    creator = f'ATRL AEDAUT / {model["system"]} / {pdf_role["model_id"]} / {pdf_role["reasoning_effort"]}'
    original = fitz.open(stream=data, filetype="pdf")
    original_reader = PdfReader(io.BytesIO(data), strict=True)
    assert not original_reader.metadata
    links = inspect_structure(original, original_reader)
    digits = inspect_digits(original)
    plot = figure(original[0])
    footer = original[1].get_text("blocks")[1][4]
    assert footer.startswith("최근 호") and footer.endswith("2 / 2\n")
    removed = footer.removesuffix("2 / 2\n")
    doc = fitz.open(stream=data, filetype="pdf")
    private = edit(doc)
    doc.set_metadata({
        "title": "Daily Quantum Exercise | " + TITLE, "author": "Daily Quantum Exercise",
        "subject": ISSUE + " 원호 및 공개 편집판 | 설비 정비 · 펌프 진동", "creator": creator,
        "producer": "PyMuPDF " + fitz.VersionBind, "creationDate": "", "modDate": "", "keywords": ""})
    doc.xref_set_key(-1, "ID", "null")
    doc.del_xml_metadata()
    expected_streams = set(streams(doc))
    public = doc.tobytes(garbage=4, deflate=True, clean=False, no_new_id=True)
    doc.close()
    final = fitz.open(stream=public, filetype="pdf")
    reader = PdfReader(io.BytesIO(public), strict=True)
    assert inspect_structure(final, reader) == links
    assert not reader.trailer.get("/ID") and not final.metadata["creationDate"] and not final.metadata["modDate"]
    assert final.metadata["creator"] == creator and TITLE in final.metadata["title"]
    final_streams = streams(final)
    assert expected_streams == set(final_streams)
    decoded = b"\n".join(final_streams).lower()
    for token in original_reader.trailer["/ID"]:
        value = token.original_bytes if hasattr(token, "original_bytes") else bytes(token)
        assert value not in public and value.hex().encode() not in public.lower()
    assert len(private) > 200 and private not in decoded
    assert not any(private[j:j+24] in decoded for j in range(0, len(private)-23, 4))
    verify_text(original, final, original_reader, reader, removed)
    assert figure(final[0]) == plot
    fonts = inspect_fonts(final)
    assert fonts == inspect_fonts(original)
    assert all(a.rect == b.rect for a, b in zip(original, final))
    pixels = render_and_compare(original, final, args.qa_dir)
    digest = sha(public)
    output = root / "dist" / (DOC_ID + ".pdf")
    qa = root / "artifacts/public-pdf-qa.json"
    urls = [link[0] for link in links]
    record = {
        "document_id": DOC_ID, "public_sha256": digest, "public_bytes": len(public),
        "original_issue_date": ISSUE, "public_editing_date": ISSUE,
        "page_count": len(final), "source_page_count": len(original),
        "edit_pages": [1, 2], "visible_edits_to_source_pages": [2],
        "edit_rectangles_points_top_left_by_page": {1: [], 2: [EDIT]},
        "edits": [
            "Removed the recent-issue history from the second footer. Preserved the original page label. Removed source trailer IDs and set public metadata.",
            "Supplied three missing digit mappings for copying and searching on both pages. Separated two adjacent CIDs for 채택 in the same text array to prevent pypdf from treating them as a surrogate pair."
        ],
        "preserved": [
            "Original wording, question, solution, measurements, units, dates, source credits and page numbers.",
            "Original font programs, scientific glyphs, layout, vector figure, annotation targets and coordinates."
        ],
        "figure_1": plot,
        "source_uris_preserved": urls, "uris": urls, "unique_uri_count": len(set(urls)),
        "uri_action_count": len(links), "source_link_fragment_count": len(links),
        "source_zero_width_link_fragments": 3, "source_link_coordinates_unchanged": True,
        "links_checked_on": ISSUE,
        "source_url_review": [
            {"url": MATHWORKS, "title": "Rolling Element Bearing Fault Diagnosis",
             "scope": "Acceleration and envelope spectrum analysis in the MathWorks example.",
             "positive_area_fragments": 11, "zero_width_fragments": 1},
            {"url": QFTGATE, "title": "QFTGate",
             "scope": "The inverse of the IBM Qiskit QFT definition has the forward DFT sign used in this exercise.",
             "positive_area_fragments": 9, "zero_width_fragments": 2}
        ],
        "strict_parse": "passed", "embedded_files": 0, "prohibited_action_keys": [],
        "annotation_action_types": ["/URI"] * len(links),
        "source_history_text_runs_absent": True, "trailer_id_present": False,
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "version_history": "Single rewrite with garbage collection and no prior cross-reference chain",
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "build_libraries": {name: version(name) for name in ("PyMuPDF", "fonttools", "pypdf", "Pillow")},
        "source_text_except_declared_unicode_and_history_edits": "matched on pages 1 and 2",
        "unicode_mapping_review": {
            "status": "passed", "verified_with": ["PyMuPDF", "pypdf"],
            "repaired_cmaps": 1, "added_digit_mappings": len(digits),
            "alternate_digits": digits, "digit_occurrences_repaired_for_extraction": sum(v["occurrences"] for v in digits.values()),
            "unmapped_used_glyphs": 0, "math_and_numeric_checks_per_engine": len(REQUIRED),
            "adjacent_cids_split_without_moving_glyphs": "채택",
            "plain_text_agreement": "Entire text on both pages matched after removing whitespace."
        },
        "pixel_comparison_144_dpi": pixels, "visual_review": visual_review(digest),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(model_bytes),
        "rights_scope": "User-authorized educational issue. The supplied vector diagram depicts the exercise's own synthetic accelerations. No third-party figures or standalone fonts are included.",
        "font_embedding_review": {
            "font_dictionary_count": len(fonts), "embedded_fonts": fonts,
            "original_font_programs_unchanged": True,
            "family_license_reference": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE",
            "document_embedding_reference": "https://openfontlicense.org/ofl-faq/",
            "embedding_flags_reference": "https://learn.microsoft.com/en-us/typography/opentype/spec/os2",
            "source_document_fonts": "Noto Sans CJK KR and Noto Serif both retain copyright and version records and have fsType 0. The CJK subset lacks license name records 13 and 14. The family license and embedding guidance were checked separately. Full font identity is not asserted."
        },
        "limitations": [
            "The exercise uses synthetic windows and a serial time budget. Its 140-shot conclusion concerns the supplied conservative bound.",
            "Model settings describe public editing only. The PDF creator field identifies the PDF production role."
        ],
    }
    report = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    assert not PRIVATE.search(report)
    if args.check_only:
        assert output.read_bytes() == public and qa.read_text() == report
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(public)
        qa.write_text(report)
    print(json.dumps({"public_sha256": digest, "public_bytes": len(public), "reproduced": args.check_only,
                      "pixel_comparison_144_dpi": pixels}))


if __name__ == "__main__":
    main()
