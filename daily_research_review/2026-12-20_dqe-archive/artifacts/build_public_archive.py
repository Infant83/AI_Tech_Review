"""Create a reviewed public derivative from caller-supplied private inputs.

Keep the original synthetic exercise, diagram, results and references.
Fix Unicode maps without changing visible math, remove the recent-issue
line and append a dated worked example of shot error and sample ranking.
The source file, its digest, mail and renderings remain private.
"""
import argparse
import hashlib
import io
import json
import re
import sys
from decimal import Decimal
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

EDIT_RECTS = {1: [], 2: [], 3: [(38, 719, 555, 739)]}
PREPRINT = "https://arxiv.org/abs/2101.06879v3"
PUBMED = "https://pubmed.ncbi.nlm.nih.gov/36802583/"
LEE = "https://doi.org/10.1021/acs.jctc.1c01296"
BALZER = "https://doi.org/10.1021/acs.jpclett.2c03886"
TITLE = "두 점수가 허용오차 안에 있어도 순위가 바뀔까?"
HEADER = "2026-12-20 원호  /  2026-12-21 공개판 부록"
FOOTER = "두 분자 사이의 여기자 이동  /  공개판 부록"
REFERENCES = [
    ("[1] C.-K. Lee, J. W. Z. Lau, L. Shi, and L. C. Kwek, Simulating energy transfer in molecular systems with digital quantum computers, J. Chem. Theory Comput. 18, 1347 (2022).", "18", LEE),
    ("[2] D. Balzer and I. Kassal, Mechanism of delocalization-enhanced exciton transport in disordered organic semiconductors, J. Phys. Chem. Lett. 14, 2155 (2023).", "14", BALZER),
]
LINKS = [("[1] Lee 등 논문 DOI", LEE), ("[2] Balzer와 Kassal 논문 DOI", BALZER)]
INTRO = [
    "늦게 관측할 확률 p를 정하고 두 후보의 점수를 추정한다. 각 점수의 오차가 모두 0.04 이내라면 한쪽은 높게, 다른 쪽은 낮게 추정해도 점수 차이의 오차는 0.08 이내다. 실제 격차 |1.5p − 0.5|가 0.08보다 크면 이 조건에서 순위가 유지된다.",
]
COLUMNS = ("고정한 p", "S(A)", "S(B)", "S(A) − S(B)", "오차를 감안한 추정 차이의 범위")
INTERPRETATION = [
    "p = 0.40이면 A가 0.10 앞선다. 두 오차가 모두 허용 범위 안에 들면 추정 점수도 A가 최소 0.02 높다.",
    "p = 0.38이면 A가 0.07 앞선다. 후보마다 1,370번 측정해 1을 A에서 895번, B에서 900번 얻었다고 하자. 추정값은 각각 약 0.6533과 0.6569다. 둘 다 오차는 0.04 이내인데 B가 앞선다. 이런 역전이 얼마나 자주 일어나는지는 이 예만으로 알 수 없다.",
    "3쪽의 95% 보장은 p를 고정하고 독립적으로 측정할 때 두 점수가 함께 허용오차 안에 들 확률에 관한 것이다. p를 0.30에서 0.50 사이로만 알면 정확한 점수로도 어느 후보가 늘 앞선다고 할 수 없다.",
]
EVIDENCE = [
    "1쪽의 ‘같은 H’는 두 후보에 H = JX라는 같은 식을 쓴다는 뜻이다. 결합 세기 J는 A가 20 meV, B가 40 meV다. 3쪽의 1.396초는 두 후보를 합쳐 고정 시간 0.30초를 한 번만 더한 값이다.",
    "Lee 등 [1]은 네 분자의 단일 여기를 두 큐비트에 담아 IBM 장치에서 계산했다. Balzer와 Kassal [2]은 무질서한 유기 반도체에서 여기자의 이동을 고전적으로 모사했다. 이 문제의 분자쌍과 실행 시간은 교육용 가정이며, 점수 S만으로 소자의 외부양자효율을 알 수 없다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 21일에 계산과 출처를 대조했다. 원호의 그림과 표, 쪽번호, 출처 링크를 유지하고 3쪽의 최근 발행 이력을 삭제했다. 수식을 복사할 때 숫자와 아래첨자가 바뀌던 오류도 고쳤다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."

DIGITS = {0xF6B1: "0", 0xF6B2: "1", 0xF6B3: "2", 0xF6B5: "4", 0xF6B6: "5", 0xF6B9: "8"}


def sensitivity():
    # Arithmetic bounds on the estimated difference, conditional on both
    # score errors being <= 0.04. They are not measured confidence limits.
    def fmt(value):
        return f"{value:.2f}".replace("-", "−")

    rows = []
    tol = Decimal("0.04")
    for percent in (30, 38, 40, 50):
        p = Decimal(percent) / 100
        a, b = (1 - p) / 2 + p, 1 - p
        gap = a - b
        low, high = gap - 2 * tol, gap + 2 * tol
        assert gap == Decimal("1.5") * p - Decimal("0.5")
        assert (low > 0 or high < 0) == (percent in (40, 50))
        if percent == 38:
            ahat, bhat = Decimal(895) / 1370, Decimal(900) / 1370
            assert a > b and ahat < bhat and max(abs(ahat-a), abs(bhat-b)) <= tol
            assert (f"{ahat:.4f}", f"{bhat:.4f}") == ("0.6533", "0.6569")
        rows.append((fmt(p), fmt(a), fmt(b), fmt(gap), f"[{fmt(low)}, {fmt(high)}]"))
    return rows


def cmap_pairs(mapping):
    pairs = [f"<{cid:04x}> <{char.encode('utf-16-be').hex()}>" for cid, char in mapping.items()]
    return "\n".join([f"{len(pairs)} beginbfchar", *pairs, "endbfchar", ""]).encode("ascii")


def repair_text(doc):
    # Remove the final two text runs after the references and their links.
    tail = doc.xref_stream(163)
    cut = tail.index(b".05490196 .3647059 .34901963 rg\nBT\n/F0 9.9 Tf\n1 0 0 -1 1 98.55599 Tm")
    assert tail[cut:].count(b"]TJ") == 2 and tail[:cut].endswith(b"S\n")
    doc.update_stream(163, tail[:cut] + b"Q\n")

    # Resolve the six missing numeral variants shared by the two CJK fonts.
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    assert not re.search(rb"<f6b[123569]>", raw) and raw.count(b"endcmap") == 1
    doc.update_stream(7, raw.replace(b"endcmap", cmap_pairs(DIGITS) + b"endcmap"))

    # A separate map is required for the lowered x, since the font also
    # supplies ordinary x in exp(). Keep all source font programs intact.
    prefix = raw[:raw.index(b"endcodespacerange\n") + len(b"endcodespacerange\n")]
    suffix = raw[raw.index(b"endcmap"):]
    cmap = doc.get_new_xref()
    doc.update_object(cmap, "<<>>")
    doc.update_stream(cmap, prefix.replace(b"Adobe-Identity-UCS", b"DQE-Index-UCS") +
                      cmap_pairs({0x0059: "ₓ"}) + suffix)
    obj = doc.get_new_xref()
    doc.update_object(obj, doc.xref_object(6))
    doc.xref_set_key(obj, "ToUnicode", f"{cmap} 0 R")
    assert doc.xref_get_key(156, "Resources") == ("xref", "138 0 R")
    doc.xref_set_key(138, "Font/Idx", f"{obj} 0 R")
    stream = doc.xref_stream(156)
    assert stream.count(b"/F1 9.462 Tf") == 1 and b"423.60948 32.008 Tm\n[<0059>]TJ" in stream
    doc.update_stream(156, stream.replace(b"/F1 9.462 Tf", b"/Idx 9.462 Tf"))

    # The math CMap encodes supplementary characters as five hex digits.
    # Subset this map to the sole glyph used, the closing ket bracket.
    assert doc.xref_get_key(84, "ToUnicode") == ("xref", "85 0 R")
    math = doc.xref_stream(85)
    assert len(re.findall(rb"<[a-f0-9]{5}>", math)) == 488 and b"<05e2> <27e9>" in math
    doc.update_stream(85, prefix.replace(b"Adobe-Identity-UCS", b"DQE-Ket-UCS") +
                      cmap_pairs({0x05E2: "⟩"}) + suffix)


def expected_text(page):
    return page.get_text().translate(DIGITS).replace("Rx(2Jt/ℏ)", "Rₓ(2Jt/ℏ)")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "e60eb4ad778a35091b7420df73817f7a00cc062545fd5f08c90e08017bf2106b":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2, 3],
        "public_pages_rendered": [1, 2, 3, 4],
        "status": "passed, all three source pages and all four public pages visually reviewed in both engines",
        "checked_on": "2026-12-21",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, None, [82, 1450, 1023, 1471]],
        "poppler_changed_pixels_by_source_page": [0, 0, 5675],
        "poppler_changes_outside_declared_edits": [0, 0, 0],
        "assessment": [
            "Page 1 retains equal energy levels, donor and acceptor labels, coupling values, 60/40 timing weights and all four questions.",
            "Page 2 retains the amplitudes, probability table, score formulas and distinction between sample selection and device efficiency.",
            "Page 3 retains the rotation, sufficient shot count, time budget and source links. Only the recent-issue line was removed.",
            "A separate scientific reviewer checked all seven pages, including the four comparisons on page 4, the illustrative rank reversal, its limits and the cited works.",
            "The added table, mathematical minus signs, references, editorial scope and footer are readable without clipping or overlap.",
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261220", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    output = root / "dist/2026-12-20-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["계산 조건과 관련 연구", "참고문헌", "공개 편집과 검증 범위"]
    table = [COLUMNS, *sensitivity()]
    note_text = ("".join(INTRO + INTERPRETATION + EVIDENCE + headings) + TITLE + HEADER + FOOTER + CREDIT +
                 "".join(cell for row in table for cell in row) + "".join(label for label, _ in LINKS) + model_note)
    latin_text = "".join(c for c, _, _ in REFERENCES) + "DAILY QUANTUM EXERCISE4 / 4−"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    bold = args.qa_dir / "public-reference-bold.ttf"
    subset_font(args.font_latin_bold, bold, "1814")
    volume_font = fitz.Font(fontfile=str(bold))
    assert all(volume_font.has_glyph(ord(ch)) for ch in "1814")
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    missing = {ch for ch in note_text if not font.has_glyph(ord(ch))}
    assert missing == {"−"} and latin_font.has_glyph(0x2212), missing
    assert abs(font.text_length("−", fontsize=10) - latin_font.text_length("−", fontsize=10)) < .01
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 3
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert source_links == [PREPRINT] * 19 + [PUBMED] * 15
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[3][0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert [source_text.count(chr(c)) for c in DIGITS] == [3, 2, 6, 1, 2, 1]
    assert source_text.count("Rx(") == 1
    math_glyphs = [ch[:2] for p in original for span in p.get_texttrace()
                   if span["font"] == "NotoSansMath-Regular" for ch in span["chars"]]
    assert math_glyphs == [(0x27E9, 0x05E2)] * 9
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
        # Use the embedded Latin font for a mathematical minus. The Korean
        # font lacks this glyph, and a hyphen would not encode the formula.
        for part in re.findall(r"[^−]+|−", text):
            use_latin = roman or part == "−"
            page.insert_text((x, y), part, fontname="DqeLatin" if use_latin else "DqePublic",
                             fontsize=size, color=paint)
            x += (latin_font if use_latin else font).text_length(part, fontsize=size)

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
    write(41, 90, TITLE, 20, teal)
    y = body(118, INTRO, 10.5, 16.0, gap=0) + 10
    # Use the same signed difference A minus B in every column.
    for row_index, row in enumerate(table):
        if row_index == 0:
            page.draw_rect((40, y-15, 555, y+6), color=None, fill=(.89, .95, .93))
        for edge, cell in zip((105, 177, 245, 343, 538), row):
            width = font.text_length(cell, fontsize=10.4)
            write(edge - width, y, cell, 10.4, teal if row_index == 0 else ink)
        y += 21
    page.draw_line((40, y-14), (555, y-14), color=(.60, .78, .74), width=.6)
    y = body(y + 8, INTERPRETATION, 10.5, 16.0, gap=5)
    write(41, y + 9, headings[0], 13, teal)
    y = body(y + 30, EVIDENCE, 10.2, 15.6, gap=5)
    write(41, y + 9, headings[1], 13, teal)
    y += 32
    for citation, issue_volume, _ in REFERENCES:
        for line in wrap(citation, latin_font, 9.3, 510):
            before, volume, after = line.partition(issue_volume) if issue_volume + ", " in line else (line, "", "")
            write(42, y, before, 9.3, roman=True)
            if volume:
                assert before.endswith(("Comput. ", "Lett. ")) and after.startswith((", 1347", ", 2155"))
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
    write(41, y + 32, headings[2], 13, teal)
    y = body(y + 53, [CREDIT, model_note], 9.9, 15.0, gap=6)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, FOOTER, 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 결합이 더 강한 분자쌍을 먼저 측정할까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-20 원호 | 2026-12-21 공개 편집판 | OLED 소재 · 여기자 동역학",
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
        "2t₁", "H=JX", "X²=I", "t₁=πℏ/(80meV)", "ℏ=658.2meV·fs", "4exp(−2N×0.04²)", "25.85fs",
        "|D⟩", "|R⟩", "P(R,t)=sin²(Jt/ℏ)", "π/4,π/2", "P(R,2t₁)", "S(A)=0.5(1−p)+p=0.5+0.5p",
        "S(B)=1−p", "p=1/3", "Rₓ(2Jt/ℏ)", "N≥ln(80)/(2×0.04²)", "1,369.38", "1,370샷",
        "0.30+2×1,370×0.00040=1.396초", "0.030초", "1.50초", "|1.5p−0.5|", "0.6533", "0.6569")
    for text in [extracted, "".join(p.get_text() for p in final)]:
        compact = "".join(text.split())
        assert all(form in compact for form in required_math), [form for form in required_math if form not in compact]
    assert not final[2].get_text(clip=redaction)
    assert final[2].get_text().count("Rₓ(") == 1
    for idx in {x[0] for p in final for x in p.get_fonts(full=True)}:
        cmap_ref = int(final.xref_get_key(idx, "ToUnicode")[1].split()[0])
        assert not re.search(rb"<[A-Fa-f0-9]{5}>", final.xref_stream(cmap_ref))
    assert expected_text(original[2]).replace(removed, "") == final[2].get_text()
    assert reader.trailer.get("/ID") is None
    assert len(final[2].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[2].get_links(), final[2].get_links()))
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert public_links == source_links + [url for _, url in LINKS]
    compact = "".join(extracted.split())
    assert "최근호" not in compact and all("".join(line.split()) not in compact for line in removed.splitlines() if len(line.strip()) > 10)
    for entry in [text for text, _, _ in REFERENCES] + INTRO + INTERPRETATION + EVIDENCE + [CREDIT, model_note]:
        assert "".join(entry.split()) in compact, entry
    for row in table:
        assert "".join("".join(row).split()) in compact, row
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
            assert set(ann) == {"/A", "/Rect", "/BS", "/Subtype", "/NM"}
            assert set(ann["/A"]) == {"/S", "/URI"} and re.fullmatch(r"fitz-L[0-9]+", ann["/NM"])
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
    assert len(map_hashes(original)) == 3 and len(map_hashes(original) & map_hashes(final)) == 1
    assert original.xref_get_key(-1, "ID")[0] == "array"
    source_tail = original.xref_stream(163)
    private_runs = re.findall(rb"\[<([0-9a-f]+)>\]TJ", source_tail[source_tail.index(b"1 0 0 -1 1 98.55599 Tm"):])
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
    assert len(fonts) == 8 and len(final_font_hashes) == 7
    bold_volumes = [span["text"] for block in final[3].get_text("dict")["blocks"]
                    for line in block["lines"] for span in line["spans"] if "Bold" in span["font"]]
    assert bold_volumes == ["18", "14"]
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "sensitivity_table": [dict(zip(COLUMNS, row)) for row in table[1:]],
        "document_id": "2026-12-20-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_pages": [1, 2, 3], "visible_edits_to_source_pages": [3],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Repaired Unicode text extraction for 15 occurrences of six variant digits, the rotation subscript and the ket bracket font without altering their visible glyphs.",
            "Page 3: excised the recent-issue history. Page 4: ranking stability under simultaneous shot errors, clarification of the common Hamiltonian form and shared overhead, references and scope of AI assistance.",
            "Replaced metadata and removed the source trailer ID."
        ],
        "preserved": [
            "The synthetic exercise, the energy and timing diagram and the numerical table, numerical answers, credits, original issue date and footers. The appendix is separately dated.",
            "Identical 144-dpi pixels on pages 1 and 2 and outside the declared edit on page 3.",
            "All 34 original page 3 link fragments kept in their original locations and order. The appendix links to the two journal DOIs.",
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
            "status": "passed", "repaired_cmaps": 2, "added_math_cmaps": 1,
            "verified_with": ["PyMuPDF", "pypdf"], "math_and_numeric_checks_per_engine": len(required_math),
            "numerals": "F6B1 -> 0 (3), F6B2 -> 1 (2), F6B3 -> 2 (6), F6B5 -> 4 (1), F6B6 -> 5 (2), F6B9 -> 8 (1).",
            "rotations": "Mapped the lowered x in the X-axis rotation on page 3 to the Unicode subscript without changing ordinary x.",
            "math_fallback": "Removed 488 malformed five-digit entries from the math CMap by subsetting it to the sole used glyph U+27E9, the closing ket bracket. All nine occurrences verified.",
            "unmapped_used_glyphs": 0, "malformed_five_digit_cmap_entries_remaining": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-20", "public_editing_date": "2026-12-21",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Original synthetic energy and timing schematic and probability table retained. No third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "bold_latin_font_sha256": sha(args.font_latin_bold),
            "bold_latin_source_names": name_records(TTFont(args.font_latin_bold)),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "font_dictionary_count": len(fonts), "distinct_font_program_count": len(final_font_hashes),
            "embedded_fonts": list({entry["font_program_sha256"]: entry for entry in fonts}.values()),
            "original_font_programs_unchanged": True,
            "family_license_reference": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE",
            "document_embedding_reference": "https://openfontlicense.org/ofl-faq/",
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Existing Noto Serif and Noto Sans Math fallbacks and added fonts retain copyright/version/OFL names."
        },
        "limitations": ["Resonant two-state model with synthetic couplings and timings. Conditional error bounds only. No device, QPU or simulator trial, empirical reversal probability or efficiency measurement.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
