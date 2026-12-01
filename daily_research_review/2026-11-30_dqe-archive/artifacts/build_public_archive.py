"""Create a reviewed public derivative from caller-supplied private inputs.

Preserves the source exercise, two synthetic scientific diagrams, source credit and
original issue date. Only the declared page-3 recent-topic block and Unicode mapping only is removed.
A fourth public appendix gives formal references, source correction, actual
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

EDIT_RECTS = [(38, 568, 558, 606)]
TITLE = "참고문헌과 공개판 안내"
REFERENCES = [
    ("[1] VASP Software GmbH, Part 1: Basic transition states, VASP Tutorials (accessed 30 November 2026).", "https://vasp.at/tutorials/latest/transition_states/part1/"),
    ("[2] PySCF developers, Multi-configuration self-consistent field (MCSCF), PySCF 2.15 documentation (accessed 30 November 2026).", "https://pyscf.org/user/mcscf.html"),
    ("[3] P. J. J. O'Malley et al., Scalable quantum simulation of molecular energies, Phys. Rev. X 6, 031007 (2016).", "https://doi.org/10.1103/PhysRevX.6.031007"),
]
ORIGINAL_ARXIV_URI = "https://arxiv.org/abs/1512.06860"
NOTES = [
    "원호 발행일: 2026-11-30. 공개판 편집: 2026-11-30 / ATRL 편집부(AEDAUT).",
    "Daily Quantum Exercise의 문제·해설과 교육용 에너지도·막대그림 2개를 보존했습니다. 원 3쪽의 후미 학습 이력을 삭제하고 이 부록을 추가했습니다. 원 1-3쪽의 1/3-3/3 표시는 원호의 구성을 뜻하며, 이 부록은 공개판의 4번째 쪽입니다.",
    "원 3쪽의 2015년 공개·2017년 개정은 프리프린트 이력입니다. 참고문헌 [3]에는 2016년에 정식 발행된 학술지 서지를 기재하고 원호의 프리프린트 연결도 유지했습니다.",
    "첫 쪽 CAS의 전자 수 4는 원래 출력에서 정상 표시되지만 복사 문자맵에서 누락되어 있어 복사값을 4로 보완했습니다. 같은 문자맵의 보충 문자 변환 규칙도 표준 UTF-16BE로 정리했습니다. 글자 윤곽·수식·배치는 바꾸지 않았습니다.",
    "과학 감수의 실제 열람 범위는 함께 게시한 한영 안내와 작성 기록에 남겼습니다. 사람의 문장별 검토나 실제 촉매·QPU·시뮬레이터 성능 시험은 이번 공개판 작업에서 수행하지 않았습니다.",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wrap(text, font, size, width, cjk=False):
    lines, line = [], ""
    for word in list(text) if cjk else text.split(" "):
        candidate = line + ("" if cjk or not line else " ") + word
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
    font = subset.load_font(str(source), opts)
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE30", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
        fb.setupOS2(sTypoAscender=font["OS/2"].sTypoAscender, sTypoDescender=font["OS/2"].sTypoDescender, usWinAscent=font["OS/2"].usWinAscent, usWinDescent=font["OS/2"].usWinDescent, fsType=0)
        fb.setupPost(keepGlyphNames=False)
        fb.save(output)
    else:
        subset.save_font(font, str(output), opts)


def repair_tounicode(doc):
    """Normalize scalar destinations to UTF-16BE without changing glyphs.

    The supplied producer emitted scalar non-BMP hex instead of UTF-16BE and
    omitted the alternate four glyph's CID. Expand ranges into valid bfchar
    entries and add only that visually verified existing glyph mapping.
    """
    repaired, seen = [], set()
    for xref in sorted({f[0] for page in doc for f in page.get_fonts(full=True)}):
        kind, ref = doc.xref_get_key(xref, "ToUnicode")
        if kind != "xref":
            continue
        cmap_xref = int(ref.split()[0])
        if cmap_xref in seen:
            continue
        seen.add(cmap_xref)
        raw = doc.xref_stream(cmap_xref).decode("ascii")
        mapping, state = {}, None
        for line in raw.splitlines():
            if "beginbfrange" in line:
                state = "range"
                continue
            if "endbfrange" in line or "endbfchar" in line:
                state = None
                continue
            if "beginbfchar" in line:
                state = "char"
                continue
            vals = re.findall(r"<([0-9a-fA-F]+)>", line)
            if state == "range" and len(vals) == 3:
                start, end, value = [int(v, 16) for v in vals]
                for cid in range(start, end+1):
                    mapping[cid] = value + cid-start
            elif state == "char" and len(vals) == 2:
                mapping[int(vals[0], 16)] = int(vals[1], 16)
        assert len(mapping) == 44073 and 0xF6B5 not in mapping
        assert all(0 <= value <= 0x10FFFF and not 0xD800 <= value <= 0xDFFF for value in mapping.values())
        supplementary = sum(value > 0xFFFF for value in mapping.values())
        mapping[0xF6B5] = ord("4")
        lines = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap", "/CIDSystemInfo <</Registry(Adobe)/Ordering(UCS)/Supplement 0>> def", "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def", "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
        entries = sorted(mapping.items())
        for offset in range(0, len(entries), 100):
            chunk = entries[offset:offset+100]
            lines.append(str(len(chunk)) + " beginbfchar")
            for cid, value in chunk:
                lines.append("<%04x> <%s>" % (cid, chr(value).encode("utf-16-be").hex()))
            lines.append("endbfchar")
        lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end", ""]
        doc.update_stream(cmap_xref, "\n".join(lines).encode("ascii"))
        repaired.append({"source_mapping_count": len(mapping)-1, "supplementary_scalar_destinations_normalized": supplementary, "added_mapping": "CID F6B5 to Unicode0034, existing visually verified numeral four; glyph program unchanged"})
    assert len(repaired) == 1
    return {"status": "passed", "repaired_maps": repaired, "scope": "ToUnicode semantic mapping only; no glyph, layout, formula or image change"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-pdf", type=Path, required=True)
    ap.add_argument("--font", type=Path, required=True)
    ap.add_argument("--font-latin", type=Path, required=True)
    ap.add_argument("--expected-source-sha256", required=True)
    ap.add_argument("--ai-provenance", "--model-provenance", dest="ai_provenance", type=Path, required=True)
    ap.add_argument("--qa-dir", type=Path, required=True)
    args = ap.parse_args()
    assert sha(args.source_pdf) == args.expected_source_sha256, "Unreviewed source version"
    model = validate_public_provenance(json.loads(args.ai_provenance.read_text()))
    disclosure = render_disclosure(model, "ko").replace("`", "")
    model_note = "이번 공개판의 편집·감수 설정 / " + disclosure
    root = Path(__file__).resolve().parents[1]
    output = root / "dist/2026-11-30-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    labels = ["원문 열기", "[3] 원호의 프리프린트 진입점"]
    note_text = "".join(NOTES) + TITLE + "참고문헌공개판 편집과 확인 범위" + "".join(labels) + model_note + "DAILY QUANTUM EXERCISE2026-11-30 / 공개판 부록4 / 4"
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
    assert set(source_links) == {REFERENCES[0][1], REFERENCES[1][1], ORIGINAL_ARXIV_URI} and len(source_links) == 51
    for rect in EDIT_RECTS:
        public[2].add_redact_annot(fitz.Rect(rect), fill=(1, 1, 1))
    public[2].apply_redactions(images=2, graphics=1, text=0)
    unicode_audit = repair_tounicode(public)
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
    ink, teal = (0.075, 0.16, 0.22), (0, 0.42, 0.4)
    page.insert_text((42, 39), "DAILY QUANTUM EXERCISE", fontname="DqeLatin", fontsize=9, color=teal)
    header = "2026-11-30 / 공개판 부록"
    page.insert_text((553-font.text_length(header, fontsize=9), 39), header, fontname="DqePublic", fontsize=9, color=teal)
    page.draw_line((42, 51), (553, 51), color=(0.60, 0.78, 0.74), width=0.6)
    page.insert_text((42, 86), TITLE, fontname="DqePublic", fontsize=21, color=ink)
    page.insert_text((42, 122), "참고문헌", fontname="DqePublic", fontsize=12.3, color=teal)
    y = 143
    for citation, url in REFERENCES:
        for line in wrap(citation, latin_font, 9.3, 507):
            page.insert_text((44, y), line, fontname="DqeLatin", fontsize=9.3, color=ink)
            y += 13.6
        label = "원문 열기"
        page.insert_text((44, y), label, fontname="DqePublic", fontsize=9, color=teal)
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(44, y-10, 44+font.text_length(label, fontsize=9), y+3), "uri": url})
        y += 24
    label = labels[1]
    page.insert_text((44, y), label, fontname="DqePublic", fontsize=9, color=teal)
    page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(44, y-10, 44+font.text_length(label, fontsize=9), y+3), "uri": ORIGINAL_ARXIV_URI})
    y += 35
    page.insert_text((42, y), "공개판 편집과 확인 범위", fontname="DqePublic", fontsize=12.3, color=teal)
    y += 23
    for text in NOTES + [model_note]:
        for line in wrap(text, font, 9.2, 507):
            page.insert_text((44, y), line, fontname="DqePublic", fontsize=9.2, color=ink)
            y += 14
        y += 8
    assert y < 780, y
    page.draw_line((42, 799), (553, 799), color=(0.60, 0.78, 0.74), width=0.6)
    page.insert_text((42, 816), "2026-11-30 / 공개판 부록", fontname="DqePublic", fontsize=8, color=teal)
    page.insert_text((529, 816), "4 / 4", fontname="DqeLatin", fontsize=8, color=teal)
    public.set_metadata({"title": "Daily Quantum Exercise | 촉매 실험 한 자리를 배정할 수 있을까", "author": "Daily Quantum Exercise", "subject": "2026-11-30 | 공개 보관판: 원호 3쪽과 참고문헌·AI 활용 안내 부록", "creator": "ATRL AEDAUT / Codex-assisted public archive", "producer": "PyMuPDF 1.26.4", "creationDate": "", "modDate": "", "keywords": ""})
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
    assert original[0].get_text().replace(chr(0xF6B5), "4") == final[0].get_text()
    assert original[1].get_text() == final[1].get_text()
    assert "CAS(4전자" in final[0].get_text()
    assert "최근" not in extracted
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert set(public_links) == set(source_links + [REFERENCES[2][1]]) and len(public_links) == len(source_links) + 4
    assert "Scalable quantum simulation of molecular energies" in " ".join(extracted.split())
    for role in model["roles"]:
        if role.get("model_id"):
            assert role["model_id"] in extracted
    pixels = []
    for i, (old, new) in enumerate(zip(original, final), 1):
        before, after = old.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False), new.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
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
    prohibited_keys = {"/OpenAction", "/AA", "/JS", "/JavaScript", "/Launch", "/EmbeddedFiles", "/XFA", "/AcroForm", "/RichMedia"}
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
    assert actions == ["/URI"] * (len(source_links) + 4)
    fonts, seen_xrefs = [], set()
    for p in final:
        for xref, _, _, name, *_ in p.get_fonts(full=True):
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            _, _, _, raw = final.extract_font(xref)
            if not raw:
                continue
            tf = TTFont(io.BytesIO(raw))
            rec = name_records(tf)
            fonts.append({"embedded_name": name, "font_program_sha256": hashlib.sha256(raw).hexdigest(), "fsType": tf["OS/2"].fsType, "name_records": rec})
            if name in {"Noto Sans KR Public Regular", "Noto Sans Regular"}:
                assert all(rec[str(i)] for i in [0, 5, 13, 14]) and tf["OS/2"].fsType == 0
    info = {"document_id": "2026-11-30-daily-quantum-exercise", "source_sha256": "retained in private run record", "public_sha256": sha(output), "public_bytes": output.stat().st_size, "page_count": 4, "source_page_count": 3, "edit_page": 3, "edit_rectangles_points_top_left": EDIT_RECTS, "appendix_page": 4, "edits": ["Removed only page-3 recent-topic history", "Added fourth-page appendix with formal APS references, actual PySCF 2.15 documentation, formal 2016 publication distinct from arXiv history, and actual review disclosure", "Retained original scientific source links and added published DOI for the original O Malley paper", "Added captured allowlisted editorial model and reasoning disclosure", "Removed source timestamps/XMP and replaced anonymous metadata with source credit/original issue date"], "preserved": ["Scientific problem, solutions, tables and two original synthetic energy/error diagrams", "Exact144dpi pixels ofpages1-2 andpixels outside declaredpage3 edit; text preserved apart from documented CAS numeral Unicode fix", "Original issue date andoriginalpagefooters1/3 through3/3; appendix explicitly4/4", "Three original public HTTPS source targets and all 51 source fragment-link actions"], "source_uris_preserved": source_links, "uris": public_links, "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links), "strict_parse": "passed", "embedded_files": 0, "page_1_extracted_text_identical_except_documented_CAS_numeral_Unicode_fix": True, "page_2_extracted_text_identical": True, "unicode_mapping_review": unicode_audit, "prohibited_action_keys": sorted(found), "annotation_action_types": actions, "personal_address_or_private_path_scan": "passed for body and metadata", "xmp_metadata": False, "original_creation_timestamps_removed": True, "pixel_comparison_144_dpi": pixels, "visual_review": {"original_pages_rendered": [1, 2, 3], "public_pages_rendered": [1, 2, 3, 4], "status": "pending actual final image inspection", "human_sentence_review": "not performed"}, "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance), "rights_scope": "User-authorized publication of supplied educational issue. Two original diagrams explicitly labeled synthetic in source; no third-party figures copied. Embedded document font subsets only, no standalone font redistribution.", "font_embedding_review": {"source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin), "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)), "modified_korean_subset": "Noto Sans KR Public; used cubic glyphs converted to quadratic outlines with <=1 font-unit approximation and renamed; copyright/version/OFL metadata retained", "embedded_fonts": fonts, "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType0 and Adobe copyright/version; source subset license nameIDs13/14 absent, exact full source-font identity not asserted. Added fonts carry complete OFL names."}, "limitations": ["No actual QPU, simulator performance benchmark or catalyst experiment executed", "Original source, raw session identifiers and render QA remain private; allowed role-specific model IDs and reasoning settings are disclosed."]}
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
