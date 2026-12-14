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

EDIT_RECTS = [(38, 606, 558, 629)]
TITLE = "참고문헌과 공개판 안내"
REFERENCES = [
    ("[1] C. Lee, H. Yan, L. E. Brus, T. F. Heinz, J. Hone, and S. Ryu, Anomalous lattice vibrations of single- and few-layer MoS₂, ACS Nano 4, 2695 (2010).", "https://doi.org/10.1021/nn1003937"),
    ("[2] S. McArdle, A. Mayorov, X. Shan, S. Benjamin, and X. Yuan, Digital quantum simulation of molecular vibrations, Chem. Sci. 10, 5725 (2019).", "https://doi.org/10.1039/c9sc01313j"),
]
ORIGINAL_ARXIV_URIS = ["https://arxiv.org/abs/1005.2509", "https://arxiv.org/abs/1811.04069"]
NOTES = [
    "원호 발행일: 2026-12-08. 공개판 편집·추가 근거 확인: 2026-12-14 / ATRL 편집부(AEDAUT).",
    "문제는 1쪽, 해설은 2-3쪽입니다. 원호의 과학 본문·수식·교육용 라만 피크도와 구간 그림을 보존하고 3쪽 후미의 최근 학습 이력만 삭제했습니다. 원호 쪽번호 1·2·3은 유지하며 이 부록은 공개판의 4번째 쪽입니다.",
    "두 행렬·모드 결합·관측·오차·계산 시간은 교육용 합성 입력입니다. Lee 등의 실제 MoS2 라만 측정과 AFM 층수 확인은 배경 근거이며, 이 문제의 가상 구조 A·B나 결합값을 검증한 실험이 아닙니다. 공통 영점 이동의 소거와 피크별 최악 오차를 구별하며 구간을 통계적 신뢰구간으로 해석하지 않습니다.",
    "McArdle 등의 분자 진동 수치 모사 연구와 이 문제의 박막 판정은 구별됩니다. 원호의 오류정정 QPE 시간은 가상 예산이며 실장비 실행 결과가 아닙니다. 정식 학술지 서지와 DOI를 보완하고 원래 프리프린트 연결도 유지했습니다. [2]의 정식 출판은 2019년이며 이번 감수에서 읽은 arXiv v3는 2020년 개정본입니다.",
    "네 준위의 공동 성공률 계산은 준위별 독립 반복, 유효 결과 확률과 오차 한계를 문제에서 준 대로 가정합니다. 4*(1/2)^n은 한 준위라도 빠질 확률의 합집합 상한입니다. 이 상한으로 구한 충분한 반복 횟수와 실제 장치의 공동 성공률 실증을 구별합니다.",
    "3쪽의 0.1 cm^-1 틈은 정확 고유값과 같은 추정 중심을 가정한 예입니다. 허용 오차 안의 다른 중심에서는 후보가 관측과 겹칠 수도 있어 실제 추정 중심으로 다시 판정해야 합니다. 시행당 약 0.357초는 시한만 맞추는 조건입니다. 양자 경로의 고정비 5초부터 고전 경로의 전체 3.2초보다 깁니다.",
    "원출처 감수는 Lee 프리프린트 v1의 선택 본문 1-5쪽, McArdle v3의 선택 본문 3-7쪽과 정식 출판 등록에 한정합니다. 모든 부록·증명을 전부 검토하지 않았습니다. 독립 계산과 상세 열람 범위는 한영 안내·작성 기록에 남깁니다. 실제 박막 측정·양자 회로·QPU·시뮬레이터 성능 시험은 수행하지 않았습니다.",
    "아래 모델 정보는 원호 최초 작성이 아닌 이번 공개 편집·감수에 한정합니다. 사람의 문장별 검토는 이번 작업에서 수행하지 않았습니다.",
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261208", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
        fb.setupOS2(sTypoAscender=font["OS/2"].sTypoAscender, sTypoDescender=font["OS/2"].sTypoDescender, usWinAscent=font["OS/2"].usWinAscent, usWinDescent=font["OS/2"].usWinDescent, fsType=0)
        fb.setupPost(keepGlyphNames=False)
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
    assert sha(args.source_pdf) == args.expected_source_sha256, "Unreviewed source version"
    model = validate_public_provenance(json.loads(args.ai_provenance.read_text()))
    disclosure = render_disclosure(model, "ko").replace("`", "")
    model_note = "이번 공개판의 편집·감수 설정 / " + disclosure
    root = Path(__file__).resolve().parents[1]
    output = root / "dist/2026-12-08-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    labels = ["원문 열기", "[1] 원호의 프리프린트", "[2] 원호의 프리프린트"]
    note_text = "원호2026-12-14" + "".join(NOTES) + TITLE + "참고문헌공개판 편집과 확인 범위" + "".join(labels) + model_note + "DAILY QUANTUM EXERCISE2026-12-08 / 공개판 부록4 / 4"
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
    assert set(source_links) == set(ORIGINAL_ARXIV_URIS) and len(source_links) == 18
    for rect in EDIT_RECTS:
        public[2].add_redact_annot(fitz.Rect(rect), fill=(1, 1, 1))
    public[2].apply_redactions(images=2, graphics=1, text=0)
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
    ink, teal = (0.075, 0.16, 0.22), (0, 0.42, 0.4)
    page.insert_text((42, 39), "DAILY QUANTUM EXERCISE", fontname="DqeLatin", fontsize=9, color=teal)
    header = "2026-12-08 원호 / 2026-12-14 공개판"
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
    for label, url in zip(labels[1:], ORIGINAL_ARXIV_URIS):
        page.insert_text((44, y), label, fontname="DqePublic", fontsize=9, color=teal)
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(44, y-10, 44+font.text_length(label, fontsize=9), y+3), "uri": url})
        y += 17
    y += 18
    page.insert_text((42, y), "공개판 편집과 확인 범위", fontname="DqePublic", fontsize=12.3, color=teal)
    y += 23
    for text in NOTES + [model_note]:
        for line in wrap(text, font, 9.2, 507):
            page.insert_text((44, y), line, fontname="DqePublic", fontsize=9.2, color=ink)
            y += 14
        y += 8
    assert y < 780, y
    page.draw_line((42, 799), (553, 799), color=(0.60, 0.78, 0.74), width=0.6)
    page.insert_text((42, 816), "2026-12-08 원호 / 2026-12-14 공개판", fontname="DqePublic", fontsize=8, color=teal)
    page.insert_text((529, 816), "4 / 4", fontname="DqeLatin", fontsize=8, color=teal)
    public.set_metadata({"title": "Daily Quantum Exercise | 두 라만 피크로 박막 구조를 확정할 수 있을까?", "author": "Daily Quantum Exercise", "subject": "2026-12-08 원호 | 2026-12-14 공개 편집판: 과학 원호 3쪽과 참고문헌·AI 활용 안내 부록", "creator": "ATRL AEDAUT / Codex-assisted public archive", "producer": "PyMuPDF 1.26.4", "creationDate": "", "modDate": "", "keywords": ""})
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
    assert "최근 호" not in final[2].get_text()
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert set(public_links) == set(source_links + [REFERENCES[0][1], REFERENCES[1][1]]) and len(public_links) == len(source_links) + 4
    assert "Digital quantum simulation of molecular vibrations" in " ".join(extracted.split())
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
    original_font_hashes = {hashlib.sha256(original.extract_font(x[0])[3]).hexdigest() for p in original for x in p.get_fonts(full=True)}
    final_font_hashes = {x["font_program_sha256"] for x in fonts}
    assert original_font_hashes <= final_font_hashes, "Source font programs changed"
    assert not any(char[0] == 0xfffd for p in final for span in p.get_texttrace() for char in span["chars"])
    assert original[2].get_text(clip=fitz.Rect(0, 0, original[2].rect.width, EDIT_RECTS[0][1])) == final[2].get_text(clip=fitz.Rect(0, 0, final[2].rect.width, EDIT_RECTS[0][1]))
    info = {
        "document_id": "2026-12-08-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_page": 3,
        "edit_rectangles_points_top_left": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Removed only page-3 recent-topic history",
            "Added public appendix with formal Lee and McArdle bibliography, original preprint links, scientific qualifications and captured editorial model disclosure",
            "Retained original scientific source links and added two published DOIs",
            "Replaced anonymous metadata with source credit and original issue date; timestamps and XMP absent"
        ],
        "preserved": [
            "Scientific problem, solutions, original synthetic Raman peak diagram and interval figure",
            "Exact 144-dpi pixels and extracted text of pages 1-2; page 3 pixels outside the sole declared redaction and scientific text above it",
            "Original issue date and source page footers 1,2,3; appendix explicitly 4/4",
            "All 18 original public HTTPS fragment-link actions in original order and both original targets",
            "Source embedded font program bytes, all original ToUnicode maps and glyph outlines"
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "strict_parse": "passed", "embedded_files": 0,
        "page_1_extracted_text_identical": True, "page_2_extracted_text_identical": True,
        "unicode_mapping_review": {"status": "passed", "modifications": 0, "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-08", "public_editing_date": "2026-12-14",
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
        "limitations": ["No actual thin-film measurement or QPU/circuit/simulator performance benchmark performed", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
