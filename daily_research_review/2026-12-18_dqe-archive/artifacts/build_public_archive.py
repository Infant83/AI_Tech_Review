"""Create a reviewed public derivative from caller-supplied private inputs.

Keep the synthetic scenario, chart, table, source credits and links.
Repair digit mappings without altering the page appearance. Remove the
recent-issue line and append a dated comparison under new distributions.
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

EDIT_RECTS = {1: [], 2: [], 3: [(38, 685, 555, 705)]}
SOA = "https://www.soa.org/globalassets/assets/files/edu/2019/fall/girr-supplement-friedland.pdf"
PREPRINT = "https://arxiv.org/abs/1806.06893"
DOI = "https://doi.org/10.1038/s41534-019-0130-6"
TITLE = "추가 보험료가 추정 구간에 들어올 때"
HEADER = "2026-12-18 원호  /  2026-12-20 공개판 부록"
FOOTER = "연간 손실과 재보험 한도  /  공개판 부록"
REFERENCES = [
    ("[1] J. Friedland, Fundamentals of General Insurance Actuarial Analysis 2019 Supplement (Society of Actuaries, 2020), Appendix H, Secs. H.4.3 and H.4.4, pp. 38–39.", SOA),
    ("[2] S. Woerner and D. J. Egger, Quantum risk analysis, npj Quantum Inf. 5, 15 (2019).", DOI),
]
LINKS = [("[1] 미국계리사회 교육자료", SOA), ("[2] 학술지 논문 DOI", DOI)]
INTRO = [
    "180억 원 손실의 확률을 낮추고 그만큼 20억 원 손실의 확률을 높여 보자. 각 분포에서 차액 D의 기댓값을 양자 진폭 추정(QAE)으로 새로 구한다고 가정한다. 비교를 위해 각 구간의 중심은 정확한 기댓값에 맞췄다. 반폭은 모두 40억 원의 0.003배인 1,200만 원이다.",
]
COLUMNS = ("180억 원 손실 확률", "기대 추가 회수액", "95% 추정 구간", "B의 기대 절감액")
INTERPRETATION = [
    "확률을 2.00%에서 1.80%로 낮추면 구간의 하한이 추가 보험료 2.20억 원에 닿는다. 두 계약의 기대 순비용이 같아지는 손익분기점은 이 확률이 1.50%까지 낮아졌을 때다.",
    "그 사이인 1.75%에서는 B를 고르면 연평균 1천만 원을 아낀다. 그런데 추정 구간은 2.18억 원에서 2.42억 원까지 걸쳐 있어 이 구간만으로는 어느 계약이 유리한지 가릴 수 없다.",
    "문제에서는 손실 분포를 고정한 채 추정을 반복하면 구간의 95%가 참기댓값을 포함한다고 가정했다. 표에서는 구간의 중심을 미리 정했으므로 이 네 행으로 포함률을 검증할 수 없다. 실제로 180억 원의 손실이 날 확률은 별도의 자료로 확인해야 한다.",
]
EVIDENCE = [
    "Friedland [1]는 한 해의 누적손실이 정해진 금액을 넘을 때 재보험사가 초과분을 부담하는 계약을 설명한다. Woerner와 Egger [2]는 단기 국채 모형을 IBM 양자 장치에서, 두 자산 모형을 시뮬레이터에서 시험했다.",
    "그림 1과 2쪽 표의 계약 조건과 손실 분포는 교육용으로 정했다. QAE의 정밀도와 계산 시간도 가정한 값이다. 이 재보험 문제로 양자 장치나 시뮬레이터에서 성능을 측정하지 않았다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 20일에 계산과 출처를 확인했다. 원호의 그림과 표, 쪽번호, 출처 링크를 유지하고 3쪽의 최근 발행 이력을 삭제했다. 2쪽 수식의 숫자 0과 4를 복사할 때 생기는 문자 오류를 고쳤다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."

DIGITS = {0xF6B1: "0", 0xF6B5: "4"}


def sensitivity():
    # Exact decimal arithmetic in units of 100 million KRW per year.
    loss = [20, 60, 120, 180]
    a, b = ([min(k, max(0, amount - 40)) for amount in loss] for k in (60, 100))
    assert a == [0, 20, 60, 60] and b == [0, 20, 80, 100]
    premium, half = Decimal("2.20"), Decimal("0.003") * 40
    rows = []
    for basis_points in (0, 20, 25, 50):
        probs = [Decimal(x) / 10000 for x in (7000 + basis_points, 2000, 800, 200 - basis_points)]
        assert sum(probs) == 1 and min(probs) >= 0
        mean = sum(p * (rb - ra) for p, ra, rb in zip(probs, a, b))
        assert mean == Decimal("2.40") - Decimal(basis_points) * 40 / 10000
        low, high = mean - half, mean + half
        assert (low > premium) == (basis_points == 0)
        assert (low == premium) == (basis_points == 20)
        assert (mean == premium) == (basis_points == 50)
        rows.append((f"{100*probs[-1]:.2f}%", f"{mean:.2f}억 원", f"[{low:.2f}, {high:.2f}]억 원",
                     f"{(mean-premium)*10000:,.0f}만 원" if mean != premium else "0원"))
    return rows


def repair_text(doc):
    # Excise only the two text runs after the final scientific reference.
    tail = doc.xref_stream(182)
    cut = tail.index(b".07058824 .39215688 .34901963 rg\nBT\n/F0 9.8 Tf\n1 0 0 -1 1 147.391 Tm")
    assert tail[cut:].count(b"]TJ") == 2 and tail[:cut].endswith(b"S\n")
    doc.update_stream(182, tail[:cut] + b"Q\n")

    # The same Unicode map serves both CJK font dictionaries. These
    # previously unmapped glyph IDs occur only in page 2's formulas.
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    assert not re.search(rb"<(?:f6b1|f6b5)>", raw) and raw.count(b"endcmap") == 1
    pairs = [f"<{cid:04x}> <{ord(char):04x}>" for cid, char in DIGITS.items()]
    addition = "\n".join([f"{len(pairs)} beginbfchar", *pairs, "endbfchar", ""]).encode("ascii")
    doc.update_stream(7, raw.replace(b"endcmap", addition + b"endcmap"))


def expected_text(page):
    return page.get_text().translate(DIGITS)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "9869c9f7765bc3cbd3db13d666f0a2b40e6424164a3ff1d7f3447c094890134c":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2, 3],
        "public_pages_rendered": [1, 2, 3, 4],
        "status": "passed, all three source pages and all four public pages visually reviewed in both engines",
        "checked_on": "2026-12-20",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, None, [82, 1381, 975, 1402]],
        "poppler_changed_pixels_by_source_page": [0, 0, 5560],
        "poppler_changes_outside_declared_edits": [0, 0, 0],
        "assessment": [
            "Page 1 retains the recovery curves, shared segment, breakpoints and solid and dashed plateaus.",
            "The figures in the page 2 table, formulas and square roots match the source. The repaired numbers copy correctly.",
            "Page 3 retains the solution, credits and links. Only the recent-issue line was removed.",
            "Page 4 separates the interval threshold from the break-even probability. A separate scientific reviewer checked the four rows and the scope of the assumed coverage.",
            "The added table, APS references, credit, model disclosure and footer are legible without overlap or clipping.",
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261218", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    output = root / "dist/2026-12-18-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["재보험 계약과 양자 계산의 근거", "참고문헌", "공개 편집과 검증 범위"]
    table = [COLUMNS, *sensitivity()]
    note_text = ("".join(INTRO + INTERPRETATION + EVIDENCE + headings) + TITLE + HEADER + FOOTER + CREDIT +
                 "".join(cell for row in table for cell in row) + "".join(label for label, _ in LINKS) + model_note)
    latin_text = "".join(c for c, _ in REFERENCES) + "DAILY QUANTUM EXERCISE4 / 4"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    bold = args.qa_dir / "public-reference-bold.ttf"
    subset_font(args.font_latin_bold, bold, "5")
    volume_font = fitz.Font(fontfile=str(bold))
    assert all(volume_font.has_glyph(ord(ch)) for ch in "5")
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    missing = {ch for ch in note_text if not font.has_glyph(ord(ch))}
    assert not missing, missing
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 3
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert source_links == [SOA] * 19 + [PREPRINT] * 17
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[3][0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert [source_text.count(chr(c)) for c in DIGITS] == [5, 4]
    assert all(not any(chr(c) in original[i].get_text() for c in DIGITS) for i in (0, 2))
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
    write(41, 90, TITLE, 21.5, teal)
    y = body(119, INTRO, gap=0) + 11
    # Use right-aligned numerical columns. Retain even the zero savings
    # and both endpoints to distinguish a tie from an inconclusive range.
    for row_index, row in enumerate(table):
        if row_index == 0:
            page.draw_rect((40, y-15, 555, y+6), color=None, fill=(.89, .95, .93))
        for edge, cell in zip((151, 278, 414, 531), row):
            width = font.text_length(cell, fontsize=10.4)
            write(edge - width, y, cell, 10.4, teal if row_index == 0 else ink)
        y += 21
    page.draw_line((40, y-14), (555, y-14), color=(.60, .78, .74), width=.6)
    y = body(y + 9, INTERPRETATION, gap=6)
    write(41, y + 9, headings[0], 13, teal)
    y = body(y + 31, EVIDENCE, 10.4, 16.5, gap=6)
    write(41, y + 9, headings[1], 13, teal)
    y += 32
    for citation, _ in REFERENCES:
        for line in wrap(citation, latin_font, 9.3, 510):
            before, volume, after = line.partition("5") if "Quantum Inf." in line else (line, "", "")
            write(42, y, before, 9.3, roman=True)
            if volume:
                assert before.endswith("Quantum Inf. ") and after.startswith(", 15")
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
    y = body(y + 59, [CREDIT, model_note], 10.2, 15.7)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, FOOTER, 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 보상 한도를 40억 원 높일 가치가 있을까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-18 원호 | 2026-12-20 공개 편집판 | 금융 · 보험 리스크",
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
        "R(K,L)=min[K,max(0,L−40)]", "D/40=1/2", "a=ΣpD/40=2.40/40=0.060", "진폭은1/√2",
        "1.60+0.80=연2.40억원", "2.20−2.40=−0.20억원", "[0.057,0.063]", "[2.28,2.52]억원",
        "δ=0.20/40=0.005", "1.5%로0.5%포인트", "(60+100)×0.003=0.48억원", "[1.92,2.88]억원",
        "90%이상", "0.60+400×0.002=1.40초", "2.80초", "0.04초", "1.50초", "1.75%", "[2.18,2.42]억원",
        "1,000만원", "1.80%", "[2.20,2.44]억원", "1.50%", "[2.08,2.32]억원")
    for text in [extracted, "".join(p.get_text() for p in final)]:
        compact = "".join(text.split())
        assert all(form in compact for form in required_math), [form for form in required_math if form not in compact]
    assert not final[2].get_text(clip=redaction)
    assert final[1].get_text().count("D/40") == 3
    assert expected_text(original[2]).replace(removed, "") == final[2].get_text()
    assert reader.trailer.get("/ID") is None
    assert len(final[2].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[2].get_links(), final[2].get_links()))
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert public_links == source_links + [url for _, url in LINKS]
    compact = "".join(extracted.split())
    assert "최근호" not in compact and all("".join(line.split()) not in compact for line in removed.splitlines() if len(line.strip()) > 10)
    for entry in [text for text, _ in REFERENCES] + INTRO + INTERPRETATION + EVIDENCE + [CREDIT, model_note]:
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
    assert len(map_hashes(original)) == 1 and map_hashes(original).isdisjoint(map_hashes(final))
    assert original.xref_get_key(-1, "ID")[0] == "array"
    source_tail = original.xref_stream(182)
    private_runs = re.findall(rb"\[<([0-9a-f]+)>\]TJ", source_tail[source_tail.index(b"1 0 0 -1 1 147.391 Tm"):])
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
    assert len(fonts) == 5 and len(final_font_hashes) == 5
    assert any(span["text"] == "5" and "Bold" in span["font"]
               for block in final[3].get_text("dict")["blocks"] for line in block["lines"] for span in line["spans"])
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "sensitivity_table": [dict(zip(COLUMNS, row)) for row in table[1:]],
        "document_id": "2026-12-18-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_pages": [2, 3], "visible_edits_to_source_pages": [3],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Repaired Unicode text extraction for variant digits 0 and 4 in the recovery and oracle formulas without altering their visible glyphs.",
            "Page 3: excised the recent-issue history. Page 4: compare four distributions and hypothetical intervals, document references and role-specific AI assistance.",
            "Replaced metadata and removed the source trailer ID."
        ],
        "preserved": [
            "The synthetic exercise, the recovery chart and numerical table, numerical answers, credits, original issue date and footers. The appendix is separately dated.",
            "Identical 144-dpi pixels on pages 1 and 2 and outside the declared edit on page 3.",
            "All 36 original page 3 link fragments kept in their original locations and order. The appendix links to the Society of Actuaries supplement and the journal DOI.",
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
            "status": "passed", "repaired_cmaps": 1, "added_math_cmaps": 0,
            "verified_with": ["PyMuPDF", "pypdf"], "math_and_numeric_checks_per_engine": len(required_math),
            "numerals": "Shared regular and bold map. F6B1 -> 0 (5), F6B5 -> 4 (4). All affected glyphs occur on page 2.",
            "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-18", "public_editing_date": "2026-12-20",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Original synthetic recovery chart and numerical table retained. No third-party figure copied. Document font embedding only, no standalone font redistribution.",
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
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Added fonts retain complete copyright/version/OFL names."
        },
        "limitations": ["Hypothetical annual reinsurance, loss probabilities, timing and intervals centered at exact expectations. No empirical coverage test, QPU run or simulator benchmark.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
