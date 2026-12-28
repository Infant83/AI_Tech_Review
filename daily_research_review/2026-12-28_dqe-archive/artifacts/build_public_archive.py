"""Rebuild the two-page public edition from a verified, privately held PDF.

Only the issue-history footer changes visually. Repair copying of six digit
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

ISSUE = "2026-12-28"
DOC_ID = ISSUE + "-daily-quantum-exercise"
TITLE = "바람이 약한 날, 부족분도 비싸진다면?"
PINSON = "https://backend.orbit.dtu.dk/ws/files/61111946/pinson13_windstat.pdf"
BRASSARD = "https://arxiv.org/pdf/quant-ph/0005055"
EDIT = (35, 802, 354, 822)
DIGITS = {0xF6B1 + n: str(n) for n in (0, 1, 2, 4, 5, 8)}
REQUIRED = (
    "2026.12.28", "에너지·풍력입찰", "바람이약한날,부족분도비싸진다면?", "4또는6MWh",
    "오차2천원이내,성공확률95%이상", "4초안에", "부족분매입가(천원/MWh)",
    "MWh당60천원", "40천원/MWh", "위험중립·전량체결", "교육용합성사례", "절대오차0.0062",
    "0.06초", "무잡음QAE", "7회의중앙값", "반복당1ms", "7회종합96%이상",
    "60b+40max(x−b,0)−cmax(b−x,0)", "x≤4", "d=2(60−c)", "x≥6", "d=2(60−40)",
    "D=0.1(−240)+0.2(−40)+0.7(40)=−4천원", "4MWh를약정한다", "292천원과288천원",
    "90천원/MWh", "D=0.3×(−60)+0.7×40=+10천원", "D(u)=−4+[40−(−240)]u",
    "u=1/70", "1.429%p", "z=(d+240)/280", "0,5/7,1,1", "2arcsin(√z)", "a=E[z]=236/280",
    "D=280a−240", "280×0.0062=1.736천원", "1.2+7×511×0.001=4.777초", "고전합산을채택한다",
    "(4−1.2)/3577초", "약0.783ms", "판정은분수값기준", "위상큐비트9개", "실장비성공률은미측정",
    "Pinson(2013),WindEnergy:ForecastingChallenges", "Brassard등(2000),그림1·정리12",
    "π/512+(π/512)²<0.0062", "8/π²이상", "1/2", "2/2",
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

    assert b"<000c> <0020> <002b>" in doc.xref_stream(7)
    counts = Counter(gid for page in doc for span in page.get_texttrace()
                     for u, gid, *_ in span["chars"] if u == 0xFFFD)
    assert counts == {0xF6B1: 2, 0xF6B2: 2, 0xF6B3: 4, 0xF6B5: 1, 0xF6B6: 2, 0xF6B9: 1}
    measurements = {}
    for cid, digit in DIGITS.items():
        regular = ord(digit) - 0x2B + 12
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
    # origin is 36 pt. The first digit of the retained label starts at 355.024.
    prefix, body = doc.xref_stream(80).split(b"1 0 0 -1 1 10.36 Tm\n[<")
    label = b"00130001001000010013>]TJ\nET\nQ\n"
    assert body.endswith(b"057405740001" + label)
    doc.update_stream(80, prefix + b"1 0 0 -1 319.024 10.36 Tm\n[<" + label)
    cmap = doc.xref_stream(7)
    assert cmap.count(b"endcmap") == 1 and b"<f6b" not in cmap.lower()
    mappings = "".join(f"<{cid:04x}> <{ord(digit):04x}>\n" for cid, digit in DIGITS.items())
    delta = f"{len(DIGITS)} beginbfchar\n{mappings}endbfchar\n".encode("ascii")
    doc.update_stream(7, cmap.replace(b"endcmap", delta + b"endcmap"))
    # Some extractors join the two adjacent CIDs for 채택 as a surrogate pair.
    # Split the hex operand in the same TJ array. No spacing or glyph change.
    text = doc.xref_stream(82)
    assert text.count(b"da3fded8") == 1
    assert b"<da3f> <cc44>" in cmap and b"<ded7> <ded8> <d0dc>" in cmap
    doc.update_stream(82, text.replace(b"da3fded8", b"da3f><ded8"))
    return body.removesuffix(b"057405740001" + label)


def figure(doc):
    # Page 1 uses 25 points per MWh from x = 150. Check the chart geometry,
    # the labels in each row and the corresponding arithmetic in the answer.
    shapes = doc[0].get_drawings()
    assert len(shapes) == 8
    bars, bids = shapes[2:6], shapes[6:]
    rows = [b[4].splitlines() for b in doc[0].get_text("blocks")[5:9]]
    values = [b[4].splitlines() for b in doc[1].get_text("blocks")[6:10]]
    scenarios = []
    for i, (bar, row, answer) in enumerate(zip(bars, rows, values)):
        p, x, cost = 10 * (i + 1), 2 * (i + 1), 180 if i == 0 else 80
        assert row == [f"{p}%", str(x), str(cost)]
        y = 208 + 31 * i
        box = fitz.Rect(150, y, 150 + 25*x, y+11)
        assert bar["type"] == "f" and bar["items"] == [("re", box, 1)]
        settlements = [60*b + 40*max(x-b, 0) - cost*max(b-x, 0) for b in (4, 6)]
        d = settlements[1] - settlements[0]
        assert answer == [str(x), *map(str, settlements), f"{d:+d}"]
        scenarios.append(dict(probability_percent=p, generation_MWh=x, shortfall_price_kKRW_per_MWh=cost,
                              settlement_kKRW_by_bid_MWh=dict(zip(("4", "6"), settlements)), difference_kKRW=d))
    assert len(scenarios) == 4
    for bid, line in zip([4, 6], bids):
        x = 150 + 25 * bid
        assert line["type"] == "s" and line["dashes"] == "[ 2 3 ] 0"
        assert line["items"] == [("l", fitz.Point(x, 199), fitz.Point(x, 328))]
    return {"bid_lines_MWh": [4, 6], "scenarios": scenarios, "vector_bars_and_bid_lines_verified": True,
            "synthetic_scenarios": True, "answer_table_recalculated": True}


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
    assert not doc[0].get_links() and links == [PINSON]*28 + [BRASSARD]*17
    boxes = doc[1].get_links()
    assert [a["uri"] for a in boxes] == links
    for url, positive in [(PINSON, 23), (BRASSARD, 14)]:
        assert sum(a["uri"] == url and not a["from"].is_empty for a in boxes) == positive
    assert sum(a["from"].width == 0 for a in boxes) == 8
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
    assert {f["embedded_name"] for f in fonts} == {"Noto Sans CJK KR Regular"}
    assert len(fonts) == 1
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
        assert "2026.12.28" in b and f"{i+1}/2" in b
        assert not re.search(r"[\ud800-\uf8ff\ufffd\U00010000-\U0010ffff]", b)
        assert not PRIVATE.search(b) and "최근호" not in b and compact(removed) not in b
    for text in ("".join(page.get_text() for page in new), "".join(p.extract_text() for p in new_reader.pages)):
        assert all(s in compact(text) for s in REQUIRED), [s for s in REQUIRED if s not in compact(text)]
    assert not any(u == 0xFFFD or gid == 0 for p in new for span in p.get_texttrace()
                   for u, gid, *_ in span["chars"])
    assert not new[1].get_text(clip=fitz.Rect(EDIT))
    assert new[1].get_text(clip=fitz.Rect(355, 802, 376, 822)).strip() == "2 / 2"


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
    # The visual review applies only to the bytes inspected in both engines.
    if digest != "daeb1e948b41611e6fa75f6d51769622cbc135afcbb2c1e70498b1b1e6b6ced4":
        return {"status": "new output, visual review required"}
    return {
        "status": "passed, both original and public pages inspected in both engines",
        "checked_on": ISSUE, "original_pages_rendered": [1, 2], "public_pages_rendered": [1, 2],
        "render_engines": ["PyMuPDF 1.26.7 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixels_by_source_page": [0, 3457],
        "poppler_changed_pixel_bounds_by_source_page": [None, [75, 1617, 669, 1634]],
        "poppler_changes_outside_declared_edits": [0, 0],
        "assessment": [
            "Page 1 preserves four bars with two dashed bid levels. Each probability, generation quantity and price aligns with its scenario. All four questions, units and page label are legible.",
            "Page 2 preserves all settlement rows and signs. The last column heading wraps the unit across two lines, as printed in the source. The four solutions, equations, credit lines, links and page label remain legible.",
            "Printed values confirmed in the sensitivity term (−240), the conversion D = 280a − 240 and the QAE bound π/512 + (π/512)² < 0.0062. Only the history line before the second page label changed visibly."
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
    plot = figure(original)
    footer = original[1].get_text("blocks")[1][4]
    assert footer.startswith("최근 호") and footer.endswith("2 / 2\n")
    removed = footer.removesuffix("2 / 2\n")
    doc = fitz.open(stream=data, filetype="pdf")
    private = edit(doc)
    doc.set_metadata({
        "title": "Daily Quantum Exercise | " + TITLE, "author": "Daily Quantum Exercise",
        "subject": ISSUE + " 원호 및 공개 편집판 | 에너지 · 풍력 입찰", "creator": creator,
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
    assert len(private) == 200 and private not in decoded
    assert not any(private[j:j+24] in decoded for j in range(0, len(private)-23, 4))
    verify_text(original, final, original_reader, reader, removed)
    assert figure(final) == plot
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
        "edit_pages": [2], "visible_edits_to_source_pages": [2],
        "edit_rectangles_points_top_left_by_page": {1: [], 2: [EDIT]},
        "edits": [
            "Removed the recent-issue history from the second footer. Preserved the original page label. Removed source trailer IDs and set public metadata.",
            "Supplied six missing digit mappings for copying and searching on page 2. Separated two adjacent CIDs for 채택 in the same text array to prevent pypdf from treating them as a surrogate pair."
        ],
        "preserved": [
            "Original wording, question, solution, synthetic scenarios, units, dates, source credits and page numbers.",
            "Original font programs, scientific glyphs, layout, vector figure, annotation targets and coordinates."
        ],
        "figure_1": plot,
        "source_uris_preserved": urls, "uris": urls, "unique_uri_count": len(set(urls)),
        "uri_action_count": len(links), "source_link_fragment_count": len(links),
        "source_zero_width_link_fragments": 8, "source_link_coordinates_unchanged": True,
        "links_checked_on": ISSUE,
        "source_url_review": [
            {"url": PINSON, "title": "Wind Energy: Forecasting Challenges for Its Operational Management",
             "scope": "Asymmetric imbalance costs in wind power trading. The exercise supplies its own synthetic joint scenarios.",
             "positive_area_fragments": 23, "zero_width_fragments": 5, "http_get": 200, "content_type": "application/pdf"},
            {"url": BRASSARD, "title": "Quantum Amplitude Amplification and Estimation",
             "scope": "Figure 1 and Theorem 12 of the 2000 preprint specify ideal amplitude estimation and the single-run bound.",
             "positive_area_fragments": 14, "zero_width_fragments": 3, "http_get": 200, "content_type": "application/pdf"}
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
        "rights_scope": "User-authorized educational issue. The supplied vector chart and table use the exercise's own synthetic wind and price scenarios. Both papers are cited and linked. The DTU cover sheet permits sharing the publication URL and restricts further distribution of the paper. No third-party paper, third-party figure or standalone font is included.",
        "font_embedding_review": {
            "font_dictionary_count": len(fonts), "embedded_fonts": fonts,
            "original_font_programs_unchanged": True,
            "family_license_reference": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE",
            "document_embedding_reference": "https://openfontlicense.org/ofl-faq/",
            "embedding_flags_reference": "https://learn.microsoft.com/en-us/typography/opentype/spec/os2",
            "source_document_fonts": "The Noto Sans CJK KR subset retains copyright and version records and has fsType 0. It lacks license name records 13 and 14. Checked the Noto CJK family license (SIL OFL 1.1), the OFL guidance on embedding fonts in documents and the OpenType embedding flag. Full font identity is not asserted."
        },
        "limitations": [
            "Prices, scenario probabilities and serial runtimes are hypothetical. The amplitude estimation bound assumes ideal operation.",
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
