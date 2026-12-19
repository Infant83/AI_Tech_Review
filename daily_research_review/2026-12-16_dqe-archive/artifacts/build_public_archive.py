"""Create a reviewed public derivative from caller-supplied private inputs.

Keep the problem, both figures, source credits and original science links.
Map the shifted math runs and variant digits to Unicode without changing
their appearance. Remove the recent-issue line and append a dated note.
The source file, its digest, mail and renderings remain private.
"""
import argparse
import hashlib
import io
import json
import re
import sys
from importlib.metadata import version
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

EDIT_RECTS = {1: [], 2: [], 3: [(38, 681, 555, 700)]}
IBM = "https://research.ibm.com/publications/simultaneous-layout-migration-and-decomposition-for-double-patterning-technology"
TIMING = "https://docs.dwavequantum.com/en/latest/quantum_research/operation_timing.html"
DOI = "https://doi.org/10.1109/TCAD.2010.2079990"
TITLE = "8.5초 안에 구역마다 몇 번 읽을 수 있을까?"
HEADER = "2026-12-16 원호  /  2026-12-19 공개판 부록"
REFERENCES = [
    ("[1] C.-H. Hsu, Y.-W. Chang, and S. R. Nassif, Simultaneous layout migration and decomposition for double patterning technology, IEEE Trans. Comput.-Aided Des. Integr. Circuits Syst. 30, 284 (2011).", DOI),
    ("[2] D-Wave, Operation and Timing (accessed 19 December 2026).", TIMING),
]
LINKS = [("[1] IEEE 논문 DOI", DOI), ("[2] D-Wave 기술 문서", TIMING)]
READS = [
    "임베딩과 접속에 3.0초, 100개 구역의 입력과 프로그래밍, 통신, 후처리에 2.0초를 쓰면 표본을 얻는 데 3.5초가 남는다. 판독을 포함해 표본 하나에 0.003초가 걸린다. 100곳에서 한 번씩 더 읽을 때마다 0.3초가 더 든다.",
    "구역당 11회면 총 8.3초, 12회면 8.6초가 걸린다. 모든 구역에 같은 횟수를 배정하면 11회가 한계다.",
    "한 번에 최적해를 얻을 확률이 1/2이고 각 판독이 독립이라면, 한 구역에서 11번 모두 실패할 확률은 1/2,048이다. 100곳 모두 성공할 확률은 2,047/2,048을 100번 곱한 약 95.23%다. 99% 이상을 달성하려면 구역당 최소 14회가 필요해 전체 계산 시간이 9.2초로 늘어난다.",
    "14회씩 읽되 임베딩과 접속에 드는 시간을 2.3초로 줄이면 계산에 정확히 8.5초가 걸린다. 이 시간을 1.8초로 줄여도 고전 정확법과 같은 8.0초가 걸린다. 더 빨리 끝내려면 고정 시간이 1.8초보다 짧아야 한다.",
]
CHECKS = [
    "그림 2에서 AC와 AD를 고치는 데 드는 5분은 배정이 끝난 뒤의 작업 시간이다. 패턴 A를 옮기면 두 간격이 함께 바뀔 수 있다. Hsu 등 [1]은 도형을 옮길 때 생길 수 있는 충돌까지 고려해 도형의 위치와 마스크 배정을 함께 정했다. 실제로는 간격을 고친 뒤 모든 구역에서 설계 규칙 위반이 0건인지 확인해야 한다.",
    "D-Wave [2]는 양자 프로세서를 사용하는 시간과 대기·후처리 등을 포함한 서비스 시간을 구분한다. 문제의 8.5초는 입력부터 배정 결과를 돌려받기까지의 시한이다. 현장에서는 통신 시간도 여기에 포함해 재야 한다.",
]
SCOPE = [
    "그림 1과 2의 충돌 관계와 수정 시간, 두 방식의 계산 시간과 판독 성공률은 교육용으로 정한 값이다. 이 부록의 계산은 그 가정을 따른다. 실제 공정이나 양자 프로세서, 시뮬레이터에서 측정한 값은 없다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 19일에 수치와 출처를 대조했다. 원호의 그림과 쪽번호, 출처 링크를 유지하고 3쪽의 최근 발행 이력을 삭제했다. 숫자와 수식의 위·아래 첨자를 복사할 때 생기는 문자 오류를 고쳤다. 아래 기록은 공개 편집 작업에 한정한다. 별도의 사람 감수는 확인되지 않았다."

DIGITS = {0xF6B1: "0", 0xF6B2: "1", 0xF6B3: "2", 0xF6B4: "3", 0xF6B7: "6"}
SUPERSCRIPT = {0x033F: "⁻", 0x004F: "ⁿ", 0x0011: "⁰", 0x0012: "¹", 0x0014: "³", 0x0015: "⁴"}
SUBSCRIPT = {0x004A: "ᵢ", 0x004B: "ⱼ"}


def cmap_pairs(mapping):
    lines = [f"<{cid:04x}> <{ord(char):04x}>" for cid, char in mapping.items()]
    return "\n".join([f"{len(lines)} beginbfchar", *lines, "endbfchar", ""]).encode("ascii")


def repair_text(doc):
    # Excise both final text runs. The preceding source credit remains live.
    tail = doc.xref_stream(122)
    cut = tail.index(b"0 .37254904 .38431374 rg\n/F0 10 Tf\n1 0 0 -1 1 127.5 Tm")
    assert b"[<db57bbf70001e433>]TJ" in tail[cut:] and tail[cut:].count(b"]TJ") == 2
    doc.update_stream(122, tail[:cut] + b"ET\nQ\n")

    # The shifted runs use the same CIDs as ordinary letters and digits.
    # Share the original font programs and give those runs their own maps.
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    assert not re.search(rb"<(?:f6b1|f6b2|f6b3|f6b4|f6b7)>", raw) and raw.count(b"endcmap") == 1
    doc.update_stream(7, raw.replace(b"endcmap", cmap_pairs(DIGITS) + b"endcmap"))
    head = raw[:raw.index(b"endcodespacerange\n") + len(b"endcodespacerange\n")]
    for label, mapping, targets in [
        ("Exponent", SUPERSCRIPT, [("Exp", 6)]),
        ("Index", SUBSCRIPT, [("Idx", 6), ("IdxBold", 20)]),
    ]:
        cmap = doc.get_new_xref()
        doc.update_object(cmap, "<<>>")
        prefix = head.replace(b"Adobe-Identity-UCS", b"DQE-" + label.encode() + b"-UCS")
        doc.update_stream(cmap, prefix + cmap_pairs(mapping) + raw[raw.index(b"endcmap"):])
        for name, original in targets:
            obj = doc.get_new_xref()
            doc.update_object(obj, doc.xref_object(original))
            doc.xref_set_key(obj, "ToUnicode", f"{cmap} 0 R")
            doc.xref_set_key(35, f"Font/{name}", f"{obj} 0 R")
    for xref, old, new, count in [
        (81, b"/F1 8.798 Tf", b"/Exp 8.798 Tf", 6),
        (118, b"/F1 9.13 Tf", b"/Exp 9.13 Tf", 5),
        (108, b"/F1 9.13 Tf", b"/Idx 9.13 Tf", 9),
        (108, b"/F0 9.13 Tf", b"/IdxBold 9.13 Tf", 5),
    ]:
        assert doc.xref_get_key(xref, "Resources") == ("xref", "35 0 R")
        stream = doc.xref_stream(xref)
        assert stream.count(old) == count
        doc.update_stream(xref, stream.replace(old, new))


def expected_text(page):
    # Independent check against the original text, sizes and positions.
    text = []
    for block in page.get_text("dict")["blocks"]:
        for line in block["lines"]:
            for span in line["spans"]:
                part = span["text"].translate(DIGITS)
                if round(span["size"], 3) in {8.798, 9.13}:
                    if span["flags"] & 1:
                        part = part.translate(str.maketrans("−n0134", "⁻ⁿ⁰¹³⁴"))
                    else:
                        assert page.number == 1 and part in {"i", "j", "ij"}
                        part = part.translate(str.maketrans("ij", "ᵢⱼ"))
                text.append(part)
            text.append("\n")
    return "".join(text)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "f43e052395d4dfd2e74a7382889c3e6a8270196f8afba6b45f2695ce99c4dbd1":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2, 3],
        "public_pages_rendered": [1, 2, 3, 4],
        "status": "passed, all three source pages and all four public pages visually reviewed in both engines",
        "checked_on": "2026-12-19",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, None, [82, 1374, 1076, 1395]],
        "poppler_changed_pixels_by_source_page": [0, 0, 6354],
        "poppler_changes_outside_declared_edits": [0, 0, 0],
        "assessment": [
            "Page 1 retains all four vertices and five weighted edges. The page 2 bars and labels reproduce the 7 to 5 ratio.",
            "Every raised exponent, lowered index and variant digit retains its original appearance. Both text extractors return the intended math.",
            "Page 3 retains the solution, original source credit, links and footer. Only the recent-issue line is absent.",
            "The dated appendix separates assignment runtime from repair time and reports the 11-read success rate, timing thresholds, references and editorial model scope. No clipping, missing glyphs or overlaps observed.",
        ],
    }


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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261216", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    ap.add_argument("--font-latin-bold", type=Path, help="Defaults to NotoSans-Bold.ttf next to the Latin font")
    ap.add_argument("--expected-source-sha256", required=True)
    ap.add_argument("--ai-provenance", "--model-provenance", dest="ai_provenance", type=Path, required=True)
    ap.add_argument("--qa-dir", type=Path, required=True)
    args = ap.parse_args()
    if args.font_latin_bold is None:
        args.font_latin_bold = args.font_latin.with_name("NotoSans-Bold.ttf")
    if not __debug__:
        ap.error("Run without Python optimization so all PDF checks execute.")
    assert sha(args.source_pdf) == args.expected_source_sha256, "Unreviewed source version"
    model = validate_public_provenance(json.loads(args.ai_provenance.read_text()))
    assert len(model["roles"]) == 4 and {r["role"] for r in model["roles"]} == {
        "authoring", "scientific-review", "pdf-production", "publication-audit"}
    disclosure = render_disclosure(model, "ko").replace(chr(96), "")
    model_note = disclosure.replace("AI 보조: ", "AI 보조  ").replace("; 확인일(UTC) ", "  /  확인일(UTC) ").replace(": ", "  /  ")
    root = Path(__file__).resolve().parents[1]
    assert not args.qa_dir.resolve().is_relative_to(root.parents[1].resolve()), "Use an external QA directory"
    assert not args.source_pdf.resolve().is_relative_to(root.parents[1].resolve()), "Keep the source outside Git"
    output = root / "dist/2026-12-16-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["마스크 배정과 계산 시간의 현장 검증", "참고문헌", "근거와 공개 편집 범위"]
    note_text = ("".join(READS + CHECKS + SCOPE + headings) + TITLE + HEADER + CREDIT +
                 "".join(label for label, _ in LINKS) + model_note + "이중 패터닝과 마스크 배정 / 공개판 부록")
    latin_text = "".join(c for c, _ in REFERENCES) + "DAILY QUANTUM EXERCISE4 / 4"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    bold = args.qa_dir / "public-reference-bold.ttf"
    subset_font(args.font_latin_bold, bold, "30")
    volume_font = fitz.Font(fontfile=str(bold))
    assert all(volume_font.has_glyph(ord(ch)) for ch in "30")
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    missing = {ch for ch in note_text if not font.has_glyph(ord(ch))}
    assert not missing, missing
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 3
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert source_links == [IBM] * 24 + [TIMING] * 11
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[3][0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert [source_text.count(chr(c)) for c in DIGITS] == [4, 2, 5, 1, 1]
    repair_text(public)
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
    page.insert_font(fontname="DqeVolume", fontfile=str(bold))
    ink, teal = (0.095, 0.20, 0.28), (0.0, 0.385, 0.36)

    def write(x, y, text, size, paint=ink, *, roman=False):
        face = latin_font if roman else font
        width = face.text_length(text, fontsize=size)
        assert 40 <= x <= 555 - width + .01 and 24 <= y <= 818, (x, y, width)
        page.insert_text((x, y), text, fontname="DqeLatin" if roman else "DqePublic", fontsize=size, color=paint)

    def body(y, paragraphs, size=10.7, leading=17.2, gap=8):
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
    y = body(122, READS)
    write(41, y + 9, headings[0], 13, teal)
    y = body(y + 32, CHECKS)
    write(41, y + 9, headings[1], 13, teal)
    y += 32
    for citation, _ in REFERENCES:
        for line in wrap(citation, latin_font, 9.3, 510):
            before, volume, after = line.partition("30")
            write(42, y, before, 9.3, roman=True)
            if volume:
                assert before.endswith("Syst. ") and after.startswith(", 284")
                x = 42 + latin_font.text_length(before, fontsize=9.3)
                page.insert_text((x, y), volume, fontname="DqeVolume", fontsize=9.3, color=ink)
                write(x + volume_font.text_length(volume, fontsize=9.3), y, after, 9.3, roman=True)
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
    y = body(y + 59, SCOPE + [CREDIT, model_note], 10.2, 15.7)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, "이중 패터닝과 마스크 배정  /  공개판 부록", 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 같은 마스크에 남길 충돌은 어느 것인가?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-16 원호 | 2026-12-19 공개 편집판 | 반도체 제조 · 노광",
        "creator": "ATRL AEDAUT / Codex-assisted public archive", "producer": "PyMuPDF " + fitz.VersionBind,
        "creationDate": "", "modDate": "", "keywords": ""})
    public.xref_set_key(-1, "ID", "null")
    public.del_xml_metadata()
    # Supplied CJK font programs are already document subsets. Retain those
    # bytes exactly; attempting to subset their sparse CFF charstrings again
    # produces parser warnings for unused glyphs. The added fonts above are
    # explicitly subset before embedding.
    output.parent.mkdir(parents=True, exist_ok=True)
    # The stream edits above already excised the history. Preserve numeric
    # text offsets verbatim. Reformatting TJ can alter subpixel kerning.
    public.save(output, garbage=4, deflate=True, clean=False, no_new_id=True)
    public.close()
    final = fitz.open(output)
    reader = PdfReader(output, strict=True)
    extracted = "\n".join(p.extract_text() for p in reader.pages)
    assert len(final) == 4 and final.embfile_count() == 0 and not final.get_xml_metadata()
    assert not final.metadata.get("creationDate") and not final.metadata.get("modDate")
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|최근 주제", extracted + str(reader.metadata), re.I)
    assert expected_text(original[0]) == final[0].get_text()
    assert expected_text(original[1]) == final[1].get_text()
    assert not re.search(r"[\ue000-\uf8ff\ufffd]", extracted)
    required_math = (
        "100×2⁻ⁿ", "(1−2⁻ⁿ)¹⁰⁰", "2¹³=8,192", "2¹⁴=16,384", "(1−u)¹⁰⁰≤exp(−100u)",
        "exp(−0.0122)≈0.988", "AC(2분)", "AD(3분)", "BD(6분)", "1−(xᵢ−xⱼ)²",
        "F(x)=Σwᵢⱼ(1−xᵢ−xⱼ+2xᵢxⱼ)", "sᵢ=2xᵢ−1", "wᵢⱼ(1+sᵢsⱼ)/2",
        "(1/2)ⁿ", "100/2ⁿ≤0.01", "2ⁿ≥10,000", "(1−1/8,192)¹⁰⁰≈98.79%",
        "(1−1/16,384)¹⁰⁰≈99.39%", "2,047/2,048", "95.23%", "8.3초", "8.6초", "9.2초")
    for text in [extracted, "".join(p.get_text() for p in final)]:
        compact = "".join(text.split())
        assert all(form in compact for form in required_math)
    assert not final[2].get_text(clip=redaction)
    assert expected_text(original[2]).replace(removed, "") == final[2].get_text()
    assert reader.trailer.get("/ID") is None
    assert len(final[2].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[2].get_links(), final[2].get_links()))
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert public_links == source_links + [url for _, url in LINKS]
    compact = "".join(extracted.split())
    assert "최근호" not in compact and all("".join(line.split()) not in compact for line in removed.splitlines() if len(line.strip()) > 10)
    for entry in [text for text, _ in REFERENCES] + READS + CHECKS + SCOPE + [CREDIT, model_note]:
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
        if not EDIT_RECTS[i]:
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
                        if not any(2*x0 <= xx < 2*x1 and 2*y0 <= yy < 2*y1 for x0,y0,x1,y1 in EDIT_RECTS[i]):
                            outside += 1
            assert changed > 0 and outside == 0, (i, changed, outside)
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
    source_reader = PdfReader(args.source_pdf, strict=True)
    assert not source_reader.metadata and not source_reader.is_encrypted and not reader.is_encrypted
    assert set(source_reader.trailer["/Root"]) == set(reader.trailer["/Root"]) == {"/Type", "/Pages"}
    walk(source_reader.trailer)
    assert not found and not any(p.get_images() for p in original)
    source_actions = []
    for source_page in source_reader.pages:
        for ref in source_page.get("/Annots", []):
            ann = ref.get_object()
            assert ann["/Subtype"] == "/Link" and ann["/A"]["/S"] == "/URI"
            source_actions.append(str(ann["/A"]["/URI"]))
    assert source_actions == source_links
    seen.clear()
    walk(reader.trailer)
    assert not found
    for p in reader.pages:
        for ref in p.get("/Annots", []):
            an = ref.get_object()
            assert an["/Subtype"] == "/Link" and re.fullmatch(r"fitz-L[0-9]+", an["/NM"])
            assert set(an) == {"/A", "/Rect", "/BS", "/Subtype", "/NM"} and set(an["/A"]) == {"/S", "/URI"}
            action = an["/A"].get_object()
            assert action["/S"] == "/URI" and str(action["/URI"]).startswith("https://")
            actions.append(str(action["/S"]))
            assert str(action["/URI"]) == public_links[len(actions)-1]
    assert actions == ["/URI"] * len(public_links)
    assert not any(p.get_images() for p in final)
    assert final.xref_get_key(-1, "Prev")[0] == "null"
    # Also check unused indirect objects and uncompressed streams, not just the rendered page.
    all_objects = []
    for document in (original, final):
        for idx in range(1, document.xref_length()):
            all_objects.append(document.xref_object(idx))
            if document.xref_is_stream(idx):
                all_objects.append(document.xref_stream(idx).decode("latin1"))
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|/JavaScript|/EmbeddedFile|/Launch|/OpenAction", "\n".join(all_objects), re.I)
    def map_hashes(pdf):
        hashes = set()
        for xref in {row[0] for p in pdf for row in p.get_fonts(full=True)}:
            kind, ref = pdf.xref_get_key(xref, "ToUnicode")
            assert kind == "xref"
            hashes.add(hashlib.sha256(pdf.xref_stream(int(ref.split()[0]))).hexdigest())
        return hashes
    assert len(map_hashes(original)) == 1 and map_hashes(original).isdisjoint(map_hashes(final))
    source_tail = original.xref_stream(122)
    private_runs = re.findall(rb"\[<([0-9a-f]+)>\]TJ", source_tail[source_tail.index(b"[<db57bbf70001e433>"):])
    public_streams = b"".join(final.xref_stream(i).lower() for i in range(1, final.xref_length()) if final.xref_is_stream(i))
    assert len(private_runs) == 2 and not any(run in public_streams for run in private_runs)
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
            if name in {"Noto Sans KR Public Regular", "Noto Sans Regular", "Noto Sans Bold"}:
                assert all(rec[str(i)] for i in [0, 5, 13, 14]) and tf["OS/2"].fsType == 0
    original_font_hashes = {hashlib.sha256(original.extract_font(x[0])[3]).hexdigest() for p in original for x in p.get_fonts(full=True)}
    final_font_hashes = {x["font_program_sha256"] for x in fonts}
    assert original_font_hashes <= final_font_hashes, "Source font programs changed"
    assert len(fonts) == 8 and len(final_font_hashes) == 5
    assert any(span["text"] == "30" and "Bold" in span["font"]
               for block in final[3].get_text("dict")["blocks"] for line in block["lines"] for span in line["spans"])
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "document_id": "2026-12-16-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_pages": [1, 2, 3], "visible_edits_to_source_pages": [3],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Repaired Unicode text extraction for variant digits and shifted math runs without altering their visible glyphs.",
            "Page 3: excised the recent-issue history. Page 4: read budget, batch reliability, checks in practice, references and role-specific AI disclosure.",
            "Replaced metadata and removed the source trailer ID."
        ],
        "preserved": [
            "The synthetic exercise, both vector figures, numerical answers, credits, original issue date and footers. The appendix is separately dated.",
            "Identical 144-dpi pixels on pages 1 and 2 and outside the declared edit on page 3.",
            "All 35 original page 3 link fragments kept in their original locations and order. The appendix links to the journal DOI and the D-Wave documentation.",
            "Original embedded font programs."
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "strict_parse": "passed", "embedded_files": 0,
        "build_libraries": {name: version(name) for name in ("PyMuPDF", "fonttools", "pypdf")},
        "source_history_text_runs_absent": True,
        "version_history": "Single rewrite with garbage collection, no prior cross-reference chain",
        "source_text_except_declared_unicode_and_history_edits": "matched on pages 1 through 3",
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {
            "status": "passed", "repaired_cmaps": 1, "added_math_cmaps": 2,
            "verified_with": ["PyMuPDF", "pypdf"], "math_and_numeric_checks_per_engine": len(required_math),
            "numerals": "Shared regular and bold map. F6B1 -> 0 (4), F6B2 -> 1 (2), F6B3 -> 2 (5), F6B4 -> 3 (1), F6B7 -> 6 (1).",
            "exponents": "Mapped all 6 raised runs on page 1 and 5 on page 3 to superscript characters.",
            "indices": "Mapped all 14 lowered runs on page 2 to subscript i and j, retaining the original regular and bold outlines.",
            "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-16", "public_editing_date": "2026-12-19",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Two original synthetic diagrams retained. No third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "bold_latin_font_sha256": sha(args.font_latin_bold),
            "bold_latin_source_names": name_records(TTFont(args.font_latin_bold)),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "font_dictionary_count": len(fonts), "distinct_font_program_count": len(final_font_hashes),
            "embedded_fonts": list({entry["font_program_sha256"]: entry for entry in fonts}.values()),
            "original_font_programs_unchanged": True,
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Added fonts retain complete copyright/version/OFL names."
        },
        "limitations": ["Synthetic independent additive spacing repairs, independent samples with probability 1/2, fixed equal reads and serial processing. No production layout test, QPU run or simulator benchmark.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
