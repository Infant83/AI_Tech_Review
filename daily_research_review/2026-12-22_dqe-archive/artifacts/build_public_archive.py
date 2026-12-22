"""Create a reviewed public derivative from caller-supplied private inputs.

Preserve the supplied dispatch problem, figure, solution and references.
Repair the two unmapped route numbers and excise the history in the footer.
Add a worked example of deadline reliability under independent reads.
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

EDIT_RECTS = {1: [], 2: [(38, 805, 381, 822)]}
GOOGLE = "https://developers.google.com/optimization/assignment/linear_assignment"
DWAVE = "https://docs.dwavequantum.com/en/latest/quantum_research/embedding_intro.html"
TITLE = "100번 읽어 배차를 확정하려면?"
HEADER = "2026-12-22  /  공개판 부록"
FOOTER = "배차표에 없는 게이트 비용  /  공개판 부록"
LINKS = [
    ("[1] Google OR-Tools, Linear Sum Assignment Solver (accessed 22 December 2026).", GOOGLE),
    ("[2] D-Wave, Minor Embedding (accessed 22 December 2026).", DWAVE),
]
INTRO = [
    "추가 인력비까지 따진 최적 배차는 123이다. 어닐러가 표본 하나에서 이 배차를 찾을 확률을 p라고 하자. p가 일정하고 표본이 서로 독립이면 N번 모두 실패할 확률은 (1 − p)^N이다.",
    "한 번이라도 성공할 확률은 1 − (1 − p)^N이다. 100번 읽어서 이 확률이 95% 이상이 되려면 100번 모두 실패할 확률이 5% 이하여야 한다.",
]
BOUND = "100회 기준    p ≥ 1 − 0.05^(1/100)    /    최솟값은 약 2.951305%"
COLUMNS = ("고정 시간", "표본당 성공 확률 p", "1초 내 표본 수 N", "한 번 이상 성공할 확률", "95% 기준")
INTERPRETATION = [
    "표본당 목표 확률을 소수점 아래 두 자리까지 백분율로 정하면 2.96%부터 기준을 충족한다. 경곗값을 반올림한 2.95%로는 100번 안에 성공할 확률이 95%에 조금 못 미친다.",
    "p가 2%라면 149번 읽어야 한다. 한 번에 0.002초씩 차례로 읽는 데 0.298초가 걸리므로 고정 시간을 0.800초에서 0.702초 이하로 줄여야 한다. 고정 시간에는 입력 정리와 결과 검증에 쓰는 0.10초를 한 번 포함했다.",
]
EVIDENCE = [
    "표의 수치는 교육용 가정으로 계산했다. 실제 장비를 시험할 때는 독립적으로 실행한 배차 건마다 1초 안에 최적 배차를 찾아 검증했는지 기록한다. 표본 100개를 읽어도 배차 한 건은 한 번의 시험으로 센다.",
    "Google은 비용 행렬로 일대일 배정을 푸는 예를 제시한다 [1]. 이 문제에는 두 차량이 게이트를 함께 쓸 때만 드는 비용이 더 있다. 어닐러에서는 논리 변수 하나에 여러 큐비트를 쓸 수 있다 [2]. 변수 9개를 실제 장비에 어떻게 배치할지 정해야 필요한 물리 큐비트 수를 알 수 있다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 22일에 계산과 출처를 대조했다. 원호의 그림과 표, 쪽번호와 출처 링크를 유지하고 2쪽의 최근 발행 이력을 삭제했다. 수식을 복사할 때 깨지던 노선 번호 두 개를 고쳤다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."
DIGITS = {0xF6B2: "₁", 0xF6B3: "₂"}


def sensitivity():
    # Times are integer milliseconds. Rates are integer basis points.
    threshold = 1 - Decimal("0.05") ** Decimal("0.01")
    assert f"{threshold*100:.6f}" == "2.951305"
    assert Decimal("0.0295") < threshold < Decimal("0.0296")
    assert 100 + 250 + 450 == 800 and 1000 - 149 * 2 == 702
    rows = []
    for fixed, bp in [(800, 200), (800, 295), (800, 296), (704, 200), (702, 200)]:
        count = (1000 - fixed) // 2
        p = Decimal(bp) / 10000
        success = 1 - (1 - p) ** count
        # Compare exact fractions before rounding the displayed percentages.
        passes = 20 * (10000 - bp) ** count <= 10000 ** count
        assert passes == (success >= Decimal("0.95")) == ((fixed, bp) in {(800, 296), (702, 200)})
        rows.append((f"{fixed / 1000:.3f}초", f"{p:.2%}", f"{count}회",
                     f"{success:.4%}", "충족" if passes else "미달"))
    return rows


def cmap_pairs(mapping):
    pairs = [f"<{cid:04x}> <{char.encode('utf-16-be').hex()}>" for cid, char in mapping.items()]
    return "\n".join([f"{len(pairs)} beginbfchar", *pairs, "endbfchar", ""]).encode("ascii")


def repair_text(doc):
    # The private history and the page number occupy one TJ string. Move
    # directly to the start of the page label using its original advance.
    tail = doc.xref_stream(78)
    label = b"e36fcf1f057400130001001000010013"
    prefix, private = tail.split(b"1 0 0 -1 1 10.45 Tm\n[<")
    assert private.endswith(label + b">]TJ\nET\nQ\n")
    doc.update_stream(78, prefix + b"1 0 0 -1 365.626 10.45 Tm\n[<" + label + b">]TJ\nET\nQ\n")
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    assert not re.search(rb"<f6b[23]>", raw) and raw.count(b"endcmap") == 1
    doc.update_stream(7, raw.replace(b"endcmap", cmap_pairs(DIGITS) + b"endcmap"))


def expected_text(page):
    return page.get_text().translate(DIGITS)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "02e8b985b8d7f07122548105b0ec433652bbdfcbf499e8666a9b563fe67628b1":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2],
        "public_pages_rendered": [1, 2, 3],
        "status": "passed, both source pages and all three public pages visually reviewed in both engines",
        "checked_on": "2026-12-22",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, [81, 1618, 755, 1636]],
        "poppler_changed_pixels_by_source_page": [0, 3802],
        "poppler_changes_outside_declared_edits": [0, 0],
        "assessment": [
            "Page 1 retains all nine dispatch costs, half-open gate intervals [2,6) and [4,8), the caption and all four questions.",
            "Page 2 retains the six dispatch options, the congestion term, penalty and timing calculations, the two sources and the original solution page label. Only the recent-issue list was excised.",
            "Page 3 shows the five deadline scenarios, the independent-read assumption and the distinction between reads and dispatch trials. The sources, disclosure and footer are legible without clipping or overlap.",
            "A separate scientific reviewer checked both original pages and all three public pages and confirmed the route subscripts, calculated threshold and all five table rows."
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261222", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    assert not args.qa_dir.resolve().is_relative_to(root.parents[1].resolve()), "Use an external QA directory"
    assert not args.source_pdf.resolve().is_relative_to(root.parents[1].resolve()), "Keep the source outside Git"
    output = root / "dist/2026-12-22-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["실제 시험에서는 무엇을 셀까?", "참고문헌", "공개 편집과 검증 범위"]
    table = [COLUMNS, *sensitivity()]
    note_text = ("".join(INTRO + INTERPRETATION + EVIDENCE + headings) + BOUND + TITLE + HEADER + FOOTER + CREDIT +
                 "".join(cell for row in table for cell in row) + model_note)
    latin_text = "".join(label + url for label, url in LINKS) + "DAILY QUANTUM EXERCISE3 / 3−"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    missing = {ch for ch in note_text if not font.has_glyph(ord(ch))}
    assert missing == {"−"} and latin_font.has_glyph(0x2212), missing
    assert abs(font.text_length("−", fontsize=10) - latin_font.text_length("−", fontsize=10)) < .01
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 2
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert not original[0].get_links() and source_links == [GOOGLE] * 28 + [DWAVE] * 20
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[2][0])
    footer = original[1].get_text("blocks")[1][4]
    assert footer.endswith("해설　2 / 2\n")
    removed = footer.removesuffix("해설　2 / 2\n")
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[1].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google", source_text, re.I)
    assert [source_text.count(chr(c)) for c in DIGITS] == [1, 1]
    assert "4 xA₂ xB₁" in expected_text(original[1])
    repair_text(public)
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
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

    write(40, 31, "DAILY QUANTUM EXERCISE", 9.5, roman=True)
    write(554 - font.text_length(HEADER, fontsize=9.4), 31, HEADER, 9.4)
    page.draw_line((40, 48), (555, 48), color=teal, width=.8)
    write(40, 84, TITLE, 20, teal)
    y = body(111, INTRO, 10.7, 16.5, gap=5) + 5
    write(42, y, BOUND, 12.4, teal)
    y += 34
    for row_index, row in enumerate(table):
        if row_index == 0:
            page.draw_rect((40, y-15, 555, y+6), color=None, fill=(.89, .95, .93))
        for edge, cell in zip((102, 217, 320, 457, 539), row):
            width = font.text_length(cell, fontsize=10.5)
            write(edge - width, y, cell, 10.5, teal if row_index == 0 else ink)
        y += 21
    page.draw_line((40, y-14), (555, y-14), color=(.60, .78, .74), width=.6)
    y = body(y + 9, INTERPRETATION, 10.7, 16.5, gap=6)
    write(41, y + 10, headings[0], 13, teal)
    y = body(y + 32, EVIDENCE, 10.5, 16, gap=6)
    write(41, y + 10, headings[1], 13, teal)
    y += 32
    for citation, url in LINKS:
        write(42, y, citation, 9.6, roman=True)
        width = latin_font.text_length(url, fontsize=9.3)
        write(58, y + 14, url, 9.3, teal, roman=True)
        page.draw_line((58, y + 17), (58 + width, y + 17), color=teal, width=.4)
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(56, y + 4, 60 + width, y + 19), "uri": url})
        y += 35
    write(41, y + 8, headings[2], 13, teal)
    y = body(y + 29, [CREDIT, model_note], 9.8, 15, gap=6)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, FOOTER, 9)
    write(531, 814, "3 / 3", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 배차표에 없는 게이트 비용",
        "author": "Daily Quantum Exercise", "subject": "2026-12-22 원호 및 공개 편집판 | 물류 · 배차",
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
    assert len(final) == 3 and final.embfile_count() == 0 and not final.get_xml_metadata()
    assert not final.metadata.get("creationDate") and not final.metadata.get("modDate")
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|최근 주제", extracted + str(reader.metadata), re.I)
    assert expected_text(original[0]) == final[0].get_text()
    assert all(original[i].rect == final[i].rect for i in (0, 1))
    assert expected_text(original[1]).replace(removed, "") == final[1].get_text()
    assert not re.search(r"[\ue000-\uf8ff\ufffd]", extracted)
    required_math = (
        "2만원/분", "0.98^100", "0.98^148", "0.98^149", "[4,6)분", "123은2+6+2=10만원",
        "7+2r=10", "1.5만원/분", "E=Σijcijxij+4xA₂xB₁+11[Σi(Ri−1)²+Σj(Cj−1)²]",
        "19개결합", "512개비트열", "0.15초", "0.80초", "86.7%", "149회", "1.098초",
        "0.702초", "해설2/2", "1−(1−p)^N", "p≥1−0.05^(1/100)", "2.951305%", "94.9933%", "95.0446%",
        "94.9713%", "95.0718%", "0.298초", "3/3")
    for text in [extracted, "".join(p.get_text() for p in final)]:
        compact = "".join(text.split())
        assert all(form in compact for form in required_math), [form for form in required_math if form not in compact]
    assert not final[1].get_text(clip=redaction)
    assert final[1].get_text().count("xA₂ xB₁") == 1
    for idx in {x[0] for p in final for x in p.get_fonts(full=True)}:
        cmap_ref = int(final.xref_get_key(idx, "ToUnicode")[1].split()[0])
        assert not re.search(rb"<[A-Fa-f0-9]{5}>", final.xref_stream(cmap_ref))
    assert reader.trailer.get("/ID") is None
    assert len(final[1].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[1].get_links(), final[1].get_links()))
    assert sum(ann["from"].width == 0 for ann in final[1].get_links()) == 9
    for url in {GOOGLE, DWAVE}:
        assert any(ann["uri"] == url and not ann["from"].is_empty for ann in final[1].get_links())
    assert all(x["from"].width > 200 and x["from"].height >= 12 for x in final[2].get_links())
    public_links = [x["uri"] for p in final for x in p.get_links()]
    assert public_links[:len(source_links)] == source_links
    assert public_links == source_links + [url for _, url in LINKS]
    compact = "".join(extracted.split())
    assert "최근호" not in compact and all("".join(line.split()) not in compact for line in removed.splitlines() if len(line.strip()) > 10)
    for entry in [value for pair in LINKS for value in pair] + [BOUND] + INTRO + INTERPRETATION + EVIDENCE + [CREDIT, model_note]:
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
    final[2].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(args.qa_dir / "public-3.png")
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
    assert len(source_reader.pages) == 2 and len(reader.pages) == 3
    assert not source_reader.trailer.get("/Prev") and not reader.trailer.get("/Prev")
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
    assert len(map_hashes(original)) == 2 and len(map_hashes(original) & map_hashes(final)) == 1
    assert original.xref_get_key(-1, "ID")[0] == "null"
    private_run = original.xref_stream(78).split(b"[<")[1].split(b"057405740574")[0]
    public_streams = b"".join(final.xref_stream(i).lower() for i in range(1, final.xref_length()) if final.xref_is_stream(i))
    assert len(private_run) > 200 and private_run not in public_streams
    assert not any(private_run[start:start+24] in public_streams for start in range(0, len(private_run)-23, 4))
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
            if name == "Droid Sans Fallback Regular":
                assert tf["OS/2"].fsType == 8 and rec["1"] == ["Droid Sans Fallback"]
            else:
                assert tf["OS/2"].fsType == 0 and all(rec[str(i)] for i in [0, 5]), name
            if name in {"Noto Sans KR Public Regular", "Noto Sans Regular"}:
                assert all(rec[str(i)] for i in [0, 5, 13, 14])
    original_font_hashes = {hashlib.sha256(original.extract_font(x[0])[3]).hexdigest() for p in original for x in p.get_fonts(full=True)}
    final_font_hashes = {x["font_program_sha256"] for x in fonts}
    assert original_font_hashes <= final_font_hashes, "Source font programs changed"
    assert len(fonts) == len(final_font_hashes) == 5
    fallback_chars = [chr(char[0]) for p in final for span in p.get_texttrace()
                      if "Droid" in span["font"] for char in span["chars"]]
    assert set(fallback_chars) == {"^"}
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "sensitivity_table": [dict(zip(COLUMNS, row)) for row in table[1:]],
        "document_id": "2026-12-22-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 3, "source_page_count": 2, "edit_pages": [2], "visible_edits_to_source_pages": [2],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 3,
        "edits": [
            "Repaired Unicode extraction of the two subscript route numbers in the QUBO without altering their appearance.",
            "Excised recent-issue history from the page 2 footer. Added the page 3 comparison of success probability and fixed time, references and editorial disclosure.",
            "Set clean publication metadata. No source trailer ID or creation timestamps were present."
        ],
        "preserved": [
            "The supplied problem, diagram and caption, tables, solution, credits, issue date and original page numbering.",
            "Identical 144-dpi pixels on page 1 and outside the declared edit on page 2.",
            "All 48 original link fragments remain in place, including nine zero-width fragments. The appendix provides one full-width URL link to each of the same two official documents.",
            "Original embedded font programs."
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "source_link_fragment_count": len(source_links), "source_zero_width_link_fragments": 9,
        "source_and_appendix_url_review": "Both public HTTPS documentation pages checked on 2026-12-22. Each appendix URL is a single link using the same target as its page 2 reference.",
        "strict_parse": "passed", "embedded_files": 0,
        "build_libraries": {name: version(name) for name in ("PyMuPDF", "fonttools", "pypdf")},
        "source_history_text_runs_absent": True,
        "version_history": "Single rewrite with garbage collection, no prior cross-reference chain",
        "source_text_except_declared_unicode_and_history_edits": "matched on pages 1 and 2",
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {
            "status": "passed", "repaired_cmaps": 1, "added_math_cmaps": 0,
            "verified_with": ["PyMuPDF", "pypdf"], "math_and_numeric_checks_per_engine": len(required_math),
            "numerals": "F6B2 to U+2081 and F6B3 to U+2082, one occurrence each in the page 2 gate-cost product.",
            "unmapped_used_glyphs": 0, "malformed_five_digit_cmap_entries_remaining": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-22", "public_editing_date": "2026-12-22",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Original synthetic dispatch tables and gate occupancy diagram retained. No third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "font_dictionary_count": len(fonts), "distinct_font_program_count": len(final_font_hashes),
            "embedded_fonts": list({entry["font_program_sha256"]: entry for entry in fonts}.values()),
            "original_font_programs_unchanged": True,
            "family_license_reference": "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE",
            "document_embedding_reference": "https://openfontlicense.org/ofl-faq/",
            "embedding_flags_reference": "https://learn.microsoft.com/en-us/typography/opentype/spec/os2",
            "source_document_fonts": "The supplied Noto Sans CJK KR Regular and Bold document subsets have fsType 0 and Adobe copyright/version but no license records 13/14. The supplied Droid Sans Fallback document subset has fsType 8 (editable embedding), lacks copyright, version and license name records and is used only for the caret. All three supplied programs are retained byte for byte. Full font identity is not asserted. Added Noto subsets retain copyright/version/OFL names."
        },
        "limitations": ["Synthetic costs, timings and independent equal-probability reads. No QPU measurement, operational field trial or solver benchmark.", "Original document, session identifiers and QA renders remain private. Role-specific model IDs and reasoning settings disclosed."]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
