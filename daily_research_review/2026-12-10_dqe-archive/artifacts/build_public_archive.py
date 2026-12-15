"""Create a reviewed public derivative from caller-supplied private inputs.

Preserves the source exercise, two synthetic scientific diagrams, source credit and
original issue date. Only the declared page-3 recent-topic block is removed.
A fourth public appendix gives formal references, source clarification, actual
review scope and a caller-supplied captured model disclosure. Private inputs,
source hash and rendered QA are not embedded in the public PDF or QA record.
"""
import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import fitz
from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from ai_model_provenance import render_disclosure, validate_public_provenance

EDIT_RECTS = [(38, 638, 558, 678)]
SCIP = "https://www.scipopt.org/scip/doc/html/VRP_MAIN.php"
PREPRINT = "https://arxiv.org/abs/quant-ph/9605034"
DOI = "https://doi.org/10.1002/%28SICI%291521-3978%28199806%2946%3A4/5%3C493%3A%3AAID-PROP493%3E3.0.CO%3B2-P"
TITLE = "쌍대가격을 달리 고르면"
HEADER = "2026-12-10 원호  /  2026-12-15 공개판 부록"
REFERENCES = [
    ("[1] A. Bley, Vehicle Routing, SCIP Doxygen Documentation, version 0.1 (accessed 15 December 2026).", SCIP),
    ("[2] M. Boyer, G. Brassard, P. Høyer, and A. Tapp, Tight bounds on quantum searching, Fortschr. Phys. 46, 493 (1998).", DOI),
]
LINKS = [("[1] SCIP 공식 문서", SCIP), ("[2] 학술지 DOI", DOI), ("[2] 원호의 프리프린트", PREPRINT)]
PAIR_NOTE = [
    "AB와 CD만 등록된 첫 회차에도 2쪽의 쌍대가격 (5, 6, 3, 6)을 쓸 수 있다. A와 B의 가격 합은 11만 원, C와 D의 가격 합은 9만 원이다. 각각 AB와 CD의 운행비와 같아, 두 경로만 허용한 문제에서 이 가격은 이미 최적이다.",
    "이때 AC의 감소비용은 0원이고 BD는 -1만 원이다. 문제에서 준 (6, 5, 4, 5)를 쓰면 각각 -2만 원과 1만 원이다. 따라서 처음에 어느 경로를 찾는지는 쌍대가격에 달려 있다.",
    "AC와 BD의 감소비용을 더하면 두 경로의 운행비에서 네 배송지의 가격을 한 번씩 뺀다. 처음에 어떤 최적 쌍대가격을 고르든 그 합계는 20만 원이다. 두 경로의 운행비는 19만 원이므로 감소비용의 합은 항상 -1만 원이다.",
]
NOTES = [
    "세 번 중 한 번이라도 표적을 찾을 확률 99.2%는 표적이 하나 있고 각 시행이 독립적으로 80%의 확률로 성공한다고 가정한 값이다. 세 번 다 실패해도 표적이 없다고 결론지을 수 없다. 1.00초와 0.32초는 첫 회차 탐색에 든 시간만 비교한 값이다. 경로를 추가해 다시 최적화하고 배차를 승인하는 시간은 따로 든다.",
    "3쪽의 쌍대가격 (5, 5, 3, 6)을 쓰면 여섯 경로 모두에서 두 배송지의 가격 합이 운행비를 넘지 않는다. 네 곳을 한 번씩 방문하는 배차라면 최소한 네 가격의 합인 19만 원이 든다. AC와 BD를 배정하면 이 금액에 네 곳을 모두 방문할 수 있으므로 더 싼 배차는 없다.",
]
SCOPE = [
    "SCIP 예제 문서 [1]의 0.1판에서 일부 경로로 시작해 동적계획법으로 새 경로를 찾는 절차를 확인했다. 네 배송지와 운행비, 탐색 시간은 이 연습문제를 위해 정한 값이다.",
    "Boyer 등 [2]의 1996년 프리프린트(v1) 1–3쪽에서 식 (2), (3)과 3.1절을 확인했다. 후보의 4분의 1이 표적일 때 이상적인 그로버 탐색은 한 번의 반복으로 표적을 찾는다. 1998년 학술지판은 서지를 대조했다. 실제 배차나 SCIP·양자 장치·시뮬레이터 성능 시험은 하지 않았다.",
]
CREDIT = "ATRL 편집부(AEDAUT)가 2026년 12월 15일에 근거를 재확인했다. 12월 10일자 원호의 문제와 해설, 그림 두 점, 출처 링크와 쪽번호를 유지하고 3쪽 끝의 최근 발행 이력을 삭제했다. 아래 기록은 이번 공개 편집에 한정한다. 사람이 문장별로 따로 검토했다는 기록은 없다."


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wrap(text, font, size, width):
    lines, line = [], ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if font.text_length(candidate, fontsize=size) > width and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def name_records(font):
    return {str(i): sorted({n.toUnicode() for n in font["name"].names if n.nameID == i}) for i in [0, 1, 2, 5, 13, 14]}


def subset_font(source, output, text, convert_cff=False):
    opts = subset.Options()
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opts.name_languages = [0x409]
    opts.name_legacy = True
    opts.recalc_timestamp = False
    font = subset.load_font(str(source), opts)
    assert font["OS/2"].fsType == 0
    assert all(name_records(font)[str(k)] for k in [0, 5, 13, 14])
    sub = subset.Subsetter(options=opts)
    sub.populate(text=text)
    sub.subset(font)
    if convert_cff:
        # Keep copyright/version/OFL names in a TrueType SFNT embedded subset.
        # The source cubic outlines are approximated at <=1 font-unit error.
        # The modified family receives a distinct public-subset name.
        glyphset = font.getGlyphSet()
        glyfs = {}
        for name in font.getGlyphOrder():
            pen = TTGlyphPen(glyphset)
            glyphset[name].draw(Cu2QuPen(pen, max_err=1.0, reverse_direction=True))
            glyfs[name] = pen.glyph()
        fb = FontBuilder(font["head"].unitsPerEm, isTTF=True)
        fb.setupGlyphOrder(font.getGlyphOrder())
        fb.setupCharacterMap(font.getBestCmap())
        fb.setupGlyf(glyfs)
        fb.setupHorizontalMetrics(font["hmtx"].metrics)
        fb.setupHorizontalHeader(ascent=font["hhea"].ascent, descent=font["hhea"].descent)
        names = {i: next(n.toUnicode() for n in font["name"].names if n.nameID == i) for i in [0, 5, 13, 14]}
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261210", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
        fb.setupOS2(sTypoAscender=font["OS/2"].sTypoAscender, sTypoDescender=font["OS/2"].sTypoDescender, usWinAscent=font["OS/2"].usWinAscent, usWinDescent=font["OS/2"].usWinDescent, fsType=0)
        fb.setupPost(keepGlyphNames=False)
        fb.font.recalcTimestamp = False
        fb.font["head"].created = font["head"].created
        fb.font["head"].modified = font["head"].modified
        fb.save(output)
    else:
        subset.save_font(font, str(output), opts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-pdf", type=Path, required=True)
    ap.add_argument("--font", type=Path, required=True)
    ap.add_argument("--font-latin", type=Path, required=True)
    ap.add_argument("--expected-source-sha256", required=True)
    ap.add_argument("--ai-provenance", "--model-provenance", dest="ai_provenance", type=Path, required=True)
    ap.add_argument("--qa-dir", type=Path, required=True)
    args = ap.parse_args()
    if not __debug__:
        ap.error("Run without Python optimization so all PDF checks execute.")
    assert sha(args.source_pdf) == args.expected_source_sha256, "Unreviewed source version"
    model = validate_public_provenance(json.loads(args.ai_provenance.read_text()))
    assert len(model["roles"]) == 4 and {r["role"] for r in model["roles"]} == {
        "authoring", "scientific-review", "pdf-production", "publication-audit"}
    disclosure = render_disclosure(model, "ko").replace(chr(96), "")
    model_note = disclosure.replace("AI 보조: ", "AI 보조  ").replace("; 확인일(UTC) ", "  /  확인일(UTC) ").replace(": ", "  /  ")
    root = Path(__file__).resolve().parents[1]
    output = root / "dist/2026-12-10-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["배차 승인에 필요한 근거", "참고문헌", "근거와 공개 편집 범위"]
    note_text = ("".join(PAIR_NOTE + NOTES + SCOPE + headings) + TITLE + HEADER + CREDIT +
                 "".join(label for label, _ in LINKS) + model_note + "경로 생성과 배차 승인 / 공개판 부록")
    latin_text = "".join(c for c, _ in REFERENCES) + "DAILY QUANTUM EXERCISE4 / 4"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    assert all(font.has_glyph(ord(ch)) for ch in note_text)
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 3
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert source_links == [SCIP] * 15 + [PREPRINT] * 21
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    for rect in EDIT_RECTS:
        public[2].add_redact_annot(fitz.Rect(rect), fill=(1, 1, 1))
    public[2].apply_redactions(images=2, graphics=1, text=0)
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
    ink, teal = (0.095, 0.20, 0.28), (0.0, 0.385, 0.36)

    def write(x, y, text, size, paint=ink, *, roman=False):
        face = latin_font if roman else font
        width = face.text_length(text, fontsize=size)
        assert 40 <= x <= 555 - width + .01 and 24 <= y <= 818, (x, y, width)
        page.insert_text((x, y), text, fontname="DqeLatin" if roman else "DqePublic", fontsize=size, color=paint)

    def body(y, paragraphs, size=10.55, leading=16.3, gap=7):
        for text in paragraphs:
            for line in wrap(text, font, size, 509):
                write(42, y, line, size)
                y += leading
            y += gap
        return y

    write(41, 37, "DAILY QUANTUM EXERCISE", 10.5, roman=True)
    write(554 - font.text_length(HEADER, fontsize=9.4), 37, HEADER, 9.4)
    page.draw_line((40, 54), (555, 54), color=teal, width=.8)
    write(41, 91, TITLE, 21.5)
    y = body(122, PAIR_NOTE)
    write(41, y + 9, headings[0], 13, teal)
    y = body(y + 32, NOTES)
    write(41, y + 9, headings[1], 13, teal)
    y += 32
    for citation, _ in REFERENCES:
        for line in wrap(citation, latin_font, 9.3, 510):
            write(42, y, line, 9.3, roman=True)
            y += 14
        y += 4
    x = 42
    for label, url in LINKS:
        width = font.text_length(label, fontsize=9.3)
        write(x, y + 2, label, 9.3, teal)
        page.draw_line((x, y + 4), (x + width, y + 4), color=teal, width=.4)
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(x - 2, y - 10, x + width + 2, y + 6), "uri": url})
        x += width + 22
    write(41, y + 36, headings[2], 13, teal)
    y = body(y + 59, SCOPE + [CREDIT, model_note], 10.1, 15.3)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, "경로 생성과 배차 승인  /  공개판 부록", 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 유망한 경로 하나가 배차 비용을 낮출까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-10 원호 | 2026-12-15 공개 편집판 | 물류 · 배송 경로",
        "creator": "ATRL AEDAUT / Codex-assisted public archive", "producer": "PyMuPDF " + fitz.VersionBind,
        "creationDate": "", "modDate": "", "keywords": ""})
    public.xref_set_key(-1, "ID", "null")
    public.del_xml_metadata()
    # Supplied CJK font programs are already document subsets. Retain those
    # bytes exactly; attempting to subset their sparse CFF charstrings again
    # produces parser warnings for unused glyphs. The added fonts above are
    # explicitly subset before embedding.
    output.parent.mkdir(parents=True, exist_ok=True)
    public.save(output, garbage=4, deflate=True, clean=True, no_new_id=True)
    public.close()
    final = fitz.open(output)
    reader = PdfReader(output, strict=True)
    extracted = "\n".join(p.extract_text() for p in reader.pages)
    assert len(final) == 4 and final.embfile_count() == 0 and not final.get_xml_metadata()
    assert not final.metadata.get("creationDate") and not final.metadata.get("modDate")
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|최근 주제", extracted + str(reader.metadata), re.I)
    assert original[0].get_text() == final[0].get_text()
    assert original[1].get_text() == final[1].get_text()
    assert not final[2].get_text(clip=redaction)
    assert original[2].get_text().replace(removed, "") == final[2].get_text()
    assert reader.trailer.get("/ID") is None
    assert len(final[2].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[2].get_links(), final[2].get_links()))
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert public_links == source_links + [url for _, url in LINKS]
    compact = "".join(extracted.split())
    assert "최근호" not in compact and all("".join(line.split()) not in compact for line in removed.splitlines() if len(line.strip()) > 10)
    for entry in [text for text, _ in REFERENCES] + PAIR_NOTE + NOTES + SCOPE + [CREDIT, model_note]:
        assert "".join(entry.split()) in compact, entry
    for role in model["roles"]:
        if role.get("model_id"):
            assert role["model_id"] in extracted
    pixels = []
    for i, (old, new) in enumerate(zip(original, final), 1):
        before, after = old.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False), new.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        before.save(args.qa_dir / f"original-{i}.png")
        after.save(args.qa_dir / f"public-{i}.png")
        assert before.width == after.width and before.height == after.height
        a, b = before.samples, after.samples
        if i < 3:
            assert a == b
            changed = outside = 0
        else:
            changed = outside = 0
            for yy in range(before.height):
                start, end = yy*before.width*3, (yy+1)*before.width*3
                if a[start:end] == b[start:end]:
                    continue
                for xx in range(before.width):
                    k = start + xx*3
                    if a[k:k+3] != b[k:k+3]:
                        changed += 1
                        if not any(2*x0 <= xx < 2*x1 and 2*y0 <= yy < 2*y1 for x0,y0,x1,y1 in EDIT_RECTS):
                            outside += 1
            assert outside == 0, outside
        pixels.append({"page": i, "changed_pixels": changed, "changed_pixels_outside_declared_edit": outside})
    final[3].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(args.qa_dir / "public-4.png")
    prohibited_keys = {
        "/OpenAction", "/AA", "/JS", "/JavaScript", "/Launch", "/EmbeddedFiles",
        "/XFA", "/AcroForm", "/RichMedia", "/Filespec", "/EF", "/GoToR", "/SubmitForm",
        "/Next", "/Sound", "/Movie", "/Collection", "/OCProperties", "/Metadata", "/Names",
    }
    found, seen, actions = set(), set(), []
    def walk(obj):
        if hasattr(obj, "get_object"):
            obj = obj.get_object()
        if id(obj) in seen:
            return
        seen.add(id(obj))
        if isinstance(obj, dict):
            found.update(prohibited_keys.intersection(obj))
            for value in obj.values():
                walk(value)
        elif isinstance(obj, (list, tuple)):
            for value in obj:
                walk(value)
    walk(reader.trailer)
    assert not found
    for p in reader.pages:
        for ref in p.get("/Annots", []):
            an = ref.get_object()
            assert an["/Subtype"] == "/Link"
            action = an["/A"].get_object()
            assert action["/S"] == "/URI" and str(action["/URI"]).startswith("https://")
            actions.append(str(action["/S"]))
            assert str(action["/URI"]) == public_links[len(actions)-1]
    assert actions == ["/URI"] * len(public_links)
    assert not any(p.get_images() for p in final)
    assert final.xref_get_key(-1, "Prev")[0] == "null"
    # Also check unused indirect objects and uncompressed streams, not just the rendered page.
    all_objects = []
    for idx in range(1, final.xref_length()):
        all_objects.append(final.xref_object(idx))
        if final.xref_is_stream(idx):
            all_objects.append(final.xref_stream(idx).decode("latin1"))
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|/JavaScript|/EmbeddedFile|/Launch|/OpenAction", "\n".join(all_objects), re.I)
    def map_hashes(pdf):
        hashes = set()
        for xref in {row[0] for p in pdf for row in p.get_fonts(full=True)}:
            kind, ref = pdf.xref_get_key(xref, "ToUnicode")
            assert kind == "xref"
            hashes.add(hashlib.sha256(pdf.xref_stream(int(ref.split()[0]))).hexdigest())
        return hashes
    assert map_hashes(original) <= map_hashes(final)
    fonts, seen_xrefs = [], set()
    for p in final:
        for xref, _, _, name, *_ in p.get_fonts(full=True):
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            _, _, _, raw = final.extract_font(xref)
            assert raw, name
            tf = TTFont(io.BytesIO(raw))
            rec = name_records(tf)
            fonts.append({"embedded_name": name, "font_program_sha256": hashlib.sha256(raw).hexdigest(), "fsType": tf["OS/2"].fsType, "name_records": rec})
            assert tf["OS/2"].fsType == 0 and all(rec[str(i)] for i in [0, 5]), name
            if name in {"Noto Sans KR Public Regular", "Noto Sans Regular"}:
                assert all(rec[str(i)] for i in [0, 5, 13, 14]) and tf["OS/2"].fsType == 0
    original_font_hashes = {hashlib.sha256(original.extract_font(x[0])[3]).hexdigest() for p in original for x in p.get_fonts(full=True)}
    final_font_hashes = {x["font_program_sha256"] for x in fonts}
    assert original_font_hashes <= final_font_hashes, "Source font programs changed"
    assert len(fonts) == 5
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    assert original[2].get_text(clip=fitz.Rect(0, 0, original[2].rect.width, EDIT_RECTS[0][1])) == final[2].get_text(clip=fitz.Rect(0, 0, final[2].rect.width, EDIT_RECTS[0][1]))
    info = {
        "document_id": "2026-12-10-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_page": 3,
        "edit_rectangles_points_top_left": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Removed only page-3 recent-topic history",
            "Added public appendix with Bley documentation, formal Boyer et al. journal reference and original preprint link, scientific qualifications and captured editorial model disclosure",
            "Retained original scientific source links and added the published article DOI",
            "Added source credit and issue date to metadata. No original trailer ID, timestamps or XMP."
        ],
        "preserved": [
            "Scientific problem, solutions, original synthetic route-visit matrix and dispatch cost bars",
            "Exact 144-dpi pixels and extracted text of pages 1-2; page 3 pixels outside the sole declared redaction and scientific text above it",
            "Original issue date and source page footers 1,2,3; appendix explicitly 4/4",
            "All 36 original public HTTPS fragment-link actions in original order at unchanged rectangles for both original targets",
            "Source embedded font program bytes, all original ToUnicode maps and glyph outlines"
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "strict_parse": "passed", "embedded_files": 0,
        "page_1_extracted_text_identical": True, "page_2_extracted_text_identical": True,
        "page_3_extracted_text_identical_except_declared_removal": True,
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {"status": "passed", "modifications": 0, "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-10", "public_editing_date": "2026-12-15",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": {"original_pages_rendered": [1,2,3], "public_pages_rendered": [1,2,3,4], "status": "pending final image inspection", "human_sentence_review": "not performed"},
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Two synthetic scientific diagrams retained; no third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "embedded_fonts": fonts, "original_font_programs_unchanged": True,
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Supplied Noto Serif Regular v2.004 retains Google copyright and OFL names. Added fonts retain complete copyright/version/OFL names."
        },
        "limitations": ["Synthetic dispatch problem. No field operation, SCIP, QPU or simulator performance benchmark. Checked the official SCIP example documentation, Boyer et al. preprint selected pp. 1-3, Eqs. (2) and (3), Sec. 3.1, and journal metadata, not the entire journal paper.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
