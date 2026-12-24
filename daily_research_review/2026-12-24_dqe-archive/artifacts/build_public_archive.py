"""Create a reviewed public derivative from caller-supplied private inputs.

Keep the supplied catalyst exercise, figure, solution and scientific links.
Excise only the recent-issue history from page 2. Explain the fixed-center
VQE plan and the active-space assumptions on a new page.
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

EDIT_RECTS = {1: [], 2: [(38, 802, 390, 820)]}
PYSCF = "https://pyscf.org/user/mcscf.html"
PREPRINT = "https://arxiv.org/pdf/1304.3061"
JOURNAL = "https://doi.org/10.1038/ncomms5213"
TITLE = "120초 안에 VQE로 촉매 B를 고르려면"
HEADER = "2026-12-24  /  공개판 부록"
FOOTER = "낮은 반응 장벽을 얼마나 믿을 수 있을까?  /  공개판 부록"
LINKS = [
    ("[1] PySCF, Multi-configuration self-consistent field (MCSCF) (accessed 24 December 2026).", PYSCF),
    ("[2] A. Peruzzo, J. McClean, P. Shadbolt, M.-H. Yung, X.-Q. Zhou, P. J. Love, A. Aspuru-Guzik, and J. L. O’Brien, "
     "A variational eigenvalue solver on a photonic quantum processor, Nat. Commun. 5, 4213 (2014).", JOURNAL),
]
INTRO = [
    "고정비 25초를 빼면 네 구조를 측정할 시간은 95초다. 한 번에 1 ms가 걸리므로 구조마다 23,750번씩 측정할 수 있다. 이 시간 안에 두 장벽의 우열을 가리려면 모형의 편향이 얼마나 작아야 할까?",
    "장벽 차이 D의 추정값을 +2 kJ/mol로 고정하자. 네 에너지를 각각 N번씩 독립적으로 측정하면 정규 근사로 구한 D의 95% 구간 반폭은 2√(4000/N)이다. 편향의 절댓값 상한을 b라 하자. B를 승인하려면 아래 하한이 양수여야 한다.",
]
BOUND = "구간 하한 L = 2 − b − 2√(4000/N) > 0     (에너지 단위는 모두 kJ/mol)"
COLUMNS = ("구조당 샷 수 N", "전체 시간(초)", "통계 반폭", "b = 1.50일 때 L", "하한이 양수인가?")
INTERPRETATION = [
    "23,750샷에서 하한은 약 −0.321 kJ/mol이다. B를 승인하려면 b가 2 − 2√(4000/23750)보다 작아야 한다. 경곗값은 약 1.179217 kJ/mol이므로 상한이 1.17이면 통과하고 1.18이면 통과하지 못한다.",
    "b = 1.50이면 64,001샷에서야 하한이 양수가 된다. 그때도 하한은 약 0.00000391 kJ/mol이다. 이는 추정값을 고정해 세운 측정 계획이다. 실제 판정에는 새로 얻은 추정값과 검증한 편향 상한을 쓴다.",
]
EVIDENCE = [
    "2쪽 해설은 반응이 단일 단열 바닥상태에서 진행된다는 가정을 1쪽 조건에 더한다. 전이상태는 핵 좌표에 대한 안장점이다. 그 자리에 핵을 고정하고 전자 바닥상태 에너지를 구한다.",
    "CASCI는 고정한 활성 궤도에서 가능한 전자 배치를 모두 고려한다 [1]. 이 문제에서 정확히 푸는 범위는 α와 β 전자가 각각 두 개인 36차원 부문이다. 활성공간 밖의 효과는 모형 편향에 남을 수 있다.",
    "Peruzzo 등은 광자 장치로 HeH⁺의 핵간 거리에 따른 바닥상태 에너지를 구했다 [2]. 2쪽은 이 연구의 2013년 사전논문 그림 3과 4를 가리킨다. 표의 시간과 오차는 이 문제에서 가정한 값으로 계산했다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 24일에 계산과 출처를 대조했다. 원호의 그림과 쪽 번호, 출처 링크를 유지하고 2쪽의 최근 발행 이력을 삭제했다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."


def sensitivity():
    # Use integer milliseconds and test signs before rounding for display.
    assert (120_000 - 25_000) // 4 == 23_750
    rows = []
    for n in (4000, 23750, 64000, 64001):
        half = 2 * (Decimal(4000) / n).sqrt()
        lower = Decimal("0.50") - half
        ms = 25_000 + 4*n
        if n == 23750:
            threshold = 2 - half
            assert f"{threshold:.6f}" == "1.179217" and f"{lower:.3f}" == "-0.321"
            assert Decimal("1.17") < threshold < Decimal("1.18")
            assert 82**2 * n < 16_000 * 100**2 < 83**2 * n
        # 1/2 > 2 sqrt(4000/n) iff n > 16*4000, since n is positive.
        assert (lower > 0) == (n > 16*4000)
        assert (lower == 0) == (n == 64000)
        assert (ms <= 120_000) == (n <= 23750)
        if n == 64001:
            assert f"{lower:.8f}" == "0.00000391"
        rows.append((f"{n:,}", f"{Decimal(ms)/1000:.3f}", f"{half:.8f}",
                     f"{lower:.8f}".replace("-", "−"), "예" if lower > 0 else "아니요"))
    return rows


def edit_footer(doc):
    # Preserve the page label at its original position. The original form
    # starts at x=38 and the first digit of the label starts at x=406.938.
    stream = doc.xref_stream(89)
    label = b"00130001001000010013"
    prefix, body = stream.split(b"1 0 0 -1 1 10.45 Tm\n[<")
    suffix = label + b">]TJ\nET\nQ\n"
    assert body.endswith(suffix)
    doc.update_stream(89, prefix + b"1 0 0 -1 368.938 10.45 Tm\n[<" + suffix)
    return body.removesuffix(suffix).removesuffix(b"057405740001")


def check_figure(page):
    # Zero is at x=500 pt and consecutive ticks differ by 87 pt for 3 kJ/mol.
    marks = page.get_drawings()
    ticks = [int(m["rect"].x0) for m in marks if m["type"] == "s" and m["rect"].height == 96]
    assert ticks == [152, 239, 326, 413, 500]
    bars = [m["rect"] for m in marks if m["type"] == "f" and m["rect"].height == 9]
    assert [r.y0 for r in bars] == [199, 223, 247, 271]
    assert all(r.x1 == 500 for r in bars)
    assert [(r.x0-500)/29 for r in bars] == [-2, -6, -3, -11]
    for r, name, value in zip(bars, ["A · R", "A · TS", "B · R", "B · TS"], [-2, -6, -3, -11]):
        band = fitz.Rect(39, r.y0-5, 554, r.y1+5)
        assert "".join(page.get_text(clip=band).split()) == name.replace(" ", "") + str(value)
    return {"ticks_kJ_per_mol": [-12, -9, -6, -3, 0], "points_per_kJ_per_mol": 29,
            "corrections_kJ_per_mol": dict(zip(["A_R", "A_TS", "B_R", "B_TS"], [-2, -6, -3, -11])),
            "vector_bars_and_labels_verified": True}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "d2603524d05f307cacf6de8b3c4c209f436ed7dedc0b9d33a0bc8f1d6746c356":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2],
        "public_pages_rendered": [1, 2, 3],
        "status": "passed, both source pages and all three public pages visually reviewed in both engines",
        "checked_on": "2026-12-24",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 144 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, [79, 1612, 773, 1630]],
        "poppler_changed_pixels_by_source_page": [0, 4052],
        "poppler_changes_outside_declared_edits": [0, 0],
        "assessment": [
            "Page 1 retains the four bar endpoints, caption, units, source assumptions, all questions and original page number.",
            "Page 2 retains the solution, signed differences, roots, superscripts, shot threshold, serial times, links and original page number. Only the history in the footer changed.",
            "Page 3 shows the strict lower-bound test at four shot counts, with the 120-second row highlighted. The active-sector and single-state assumptions, sources, disclosure and page number are legible with no clipping."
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261224", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    assert model["checked_on"] == "2026-12-24"
    assert len(model["roles"]) == 4 and {r["role"] for r in model["roles"]} == {
        "authoring", "scientific-review", "pdf-production", "publication-audit"}
    disclosure = render_disclosure(model, "ko").replace(chr(96), "")
    model_note = disclosure.replace("AI 보조: ", "AI 보조  ").replace("; 확인일(UTC) ", "  /  확인일(UTC) ").replace(": ", "  /  ")
    root = Path(__file__).resolve().parents[1]
    assert not args.qa_dir.resolve().is_relative_to(root.parents[1].resolve()), "Use an external QA directory"
    assert not args.source_pdf.resolve().is_relative_to(root.parents[1].resolve()), "Keep the source outside Git"
    output = root / "dist/2026-12-24-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["전이상태에서 어떤 에너지를 구할까?", "참고문헌", "공개 편집과 검증 범위"]
    table = [COLUMNS, *sensitivity()]
    note_text = ("".join(INTRO + INTERPRETATION + EVIDENCE + headings) + BOUND + TITLE + HEADER + FOOTER + CREDIT +
                 "".join(cell for row in table for cell in row) + model_note)
    latin_text = "".join(label + url for label, url in LINKS) + "DAILY QUANTUM EXERCISE3 / 3−αβ⁺"
    korean, latin = args.qa_dir / "public-note-font.ttf", args.qa_dir / "public-reference-font.ttf"
    subset_font(args.font, korean, note_text, convert_cff=True)
    subset_font(args.font_latin, latin, latin_text)
    font, latin_font = fitz.Font(fontfile=str(korean)), fitz.Font(fontfile=str(latin))
    missing = {ch for ch in note_text if not font.has_glyph(ord(ch))}
    assert missing == set("−αβ⁺") and all(latin_font.has_glyph(ord(ch)) for ch in missing), missing
    assert all(latin_font.has_glyph(ord(ch)) for ch in latin_text)
    original, public = fitz.open(args.source_pdf), fitz.open(args.source_pdf)
    assert len(original) == 2
    source_links = [x["uri"] for p in original for x in p.get_links()]
    assert not original[0].get_links() and source_links == [PYSCF] * 18 + [PREPRINT] * 22
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[2][0])
    footer = original[1].get_text("blocks")[1][4]
    assert footer.endswith("2 / 2\n")
    removed = footer.removesuffix("2 / 2\n")
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[1].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google", source_text, re.I)
    assert not re.search(r"[\ue000-\uf8ff\ufffd]", source_text)
    private_run = edit_footer(public)
    figure = check_figure(original[0])
    page = public.new_page(width=original[0].rect.width, height=original[0].rect.height)
    page.insert_font(fontname="DqePublic", fontfile=str(korean))
    page.insert_font(fontname="DqeLatin", fontfile=str(latin))
    ink, teal = (0.095, 0.20, 0.28), (0.0, 0.385, 0.36)

    def write(x, y, text, size, paint=ink, *, roman=False):
        runs = [(text, True)] if roman else [(part, part[0] in missing) for part in re.findall(r"[^−αβ⁺]+|[−αβ⁺]+", text)]
        width = sum((latin_font if alt else font).text_length(part, fontsize=size) for part, alt in runs)
        assert 40 <= x <= 555 - width + .01 and 24 <= y <= 818, (x, y, width)
        for part, use_latin in runs:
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
        if row_index == 2:
            page.draw_rect((40, y-15, 555, y+6), color=None, fill=(.95, .975, .97))
        prev = 34
        for edge, cell in zip((132, 222, 324, 433, 540), row):
            width = font.text_length(cell, fontsize=10.5)
            assert edge - width > prev + 9
            prev = edge
            write(edge - width, y, cell, 10.5, teal if row_index == 0 else ink)
        y += 21
    page.draw_line((40, y-14), (555, y-14), color=(.60, .78, .74), width=.6)
    y = body(y + 9, INTERPRETATION, 10.7, 16.5, gap=6)
    write(41, y + 10, headings[0], 13, teal)
    y = body(y + 32, EVIDENCE, 10.5, 16, gap=6)
    write(41, y + 10, headings[1], 13, teal)
    y += 32
    for citation, url in LINKS:
        for i, line in enumerate(wrap(citation, latin_font, 9.6, 482)):
            write(58 if i else 42, y, line, 9.6, roman=True)
            y += 14
        width = latin_font.text_length(url, fontsize=9.3)
        write(58, y, url, 9.3, teal, roman=True)
        page.draw_line((58, y+3), (58+width, y+3), color=teal, width=.4)
        page.insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(56, y-10, 60+width, y+5), "uri": url})
        y += 21
    write(41, y + 8, headings[2], 13, teal)
    y = body(y + 29, [CREDIT, model_note], 9.8, 15, gap=6)
    assert y < 791, y
    page.draw_line((40, 795), (555, 795), color=(.60, .78, .74), width=.6)
    write(41, 814, FOOTER, 9)
    write(531, 814, "3 / 3", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 낮은 반응 장벽을 얼마나 믿을 수 있을까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-24 원호 및 공개 편집판 | 계산화학 · 촉매",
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
    assert not re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|/Users/|file:/{2}|authuser=|unsubscribe|mail\.google|최근 호", extracted + str(reader.metadata), re.I)
    assert original[0].get_text() == final[0].get_text()
    assert all(original[i].rect == final[i].rect for i in (0, 1))
    assert original[1].get_text().replace(removed, "") == final[1].get_text()
    assert not re.search(r"[\ue000-\uf8ff\ufffd]", extracted)
    assert figure == check_figure(final[0])
    required_math = (
        "그림1활성공간보정량δ(kJ/mol)", "A·R-2", "A·TS-6", "B·R-3", "B·TS-11",
        "α·β전자각2개", "0.50√(4000/N)", "D=장벽(A)−장벽(B)", "δ(TS)−δ(R)",
        "60−6+2=56", "62−11+3=54", "D=+2kJ/mol", "6×6=36개", "8큐비트",
        "√(4×0.50²)=1kJ/mol", "[−1.50,5.50]", "2−1.50−2√(4000/N)>0",
        "64,001샷", "[0.50,3.50]", "25+4×64,001×0.001=281.004초", "23,750샷", "HeH⁺",
        "1/2", "2/2", "3/3", "L=2−b−2√(4000/N)>0", "−0.321kJ/mol", "2−2√(4000/23750)",
        "1.179217kJ/mol", "0.00000391kJ/mol")
    for text in [extracted, "".join(p.get_text() for p in final)]:
        compact = "".join(text.split())
        assert all(form in compact for form in required_math), [form for form in required_math if form not in compact]
    assert not final[1].get_text(clip=redaction)
    assert final[1].get_text(clip=fitz.Rect(399, 802, 433, 820)).strip() == "2 / 2"
    for idx in {x[0] for p in final for x in p.get_fonts(full=True)}:
        cmap_ref = int(final.xref_get_key(idx, "ToUnicode")[1].split()[0])
        assert not re.search(rb"<[A-Fa-f0-9]{5}>", final.xref_stream(cmap_ref))
    assert reader.trailer.get("/ID") is None
    assert len(final[1].get_links()) == len(source_links)
    assert all(a["from"] == b["from"] for a, b in zip(original[1].get_links(), final[1].get_links()))
    assert sum(ann["from"].width == 0 for ann in final[1].get_links()) == 10
    for url in {PYSCF, PREPRINT}:
        assert any(ann["uri"] == url and not ann["from"].is_empty for ann in final[1].get_links())
    assert all(x["from"].width > 135 and x["from"].height >= 12 for x in final[2].get_links())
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
    assert len(map_hashes(original)) == 2 and map_hashes(original) <= map_hashes(final)
    assert original.xref_get_key(-1, "ID")[0] == "array"
    assert final.xref_get_key(-1, "ID")[0] == "null"
    for token in source_reader.trailer["/ID"]:
        identifier = token.original_bytes if hasattr(token, "original_bytes") else bytes(token)
        assert identifier not in output.read_bytes() and identifier.hex().encode() not in output.read_bytes().lower()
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
            assert tf["OS/2"].fsType == 0 and all(rec[str(i)] for i in [0, 5]), name
            if name in {"Noto Sans KR Public Regular", "Noto Sans Regular"}:
                assert all(rec[str(i)] for i in [0, 5, 13, 14])
    original_font_hashes = {hashlib.sha256(original.extract_font(x[0])[3]).hexdigest() for p in original for x in p.get_fonts(full=True)}
    final_font_hashes = {x["font_program_sha256"] for x in fonts}
    assert original_font_hashes <= final_font_hashes, "Source font programs changed"
    assert len(fonts) == len(final_font_hashes) == 4
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "figure_1": figure,
        "sensitivity_table": [dict(zip(COLUMNS, row)) for row in table[1:]],
        "document_id": "2026-12-24-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 3, "source_page_count": 2, "edit_pages": [2], "visible_edits_to_source_pages": [2],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 3,
        "edits": [
            "Excised the recent-issue history from page 2. Removed the original trailer identifiers and set clean publication metadata.",
            "Added the shot budget, strict bias limit, single adiabatic ground-state assumption, active-sector interpretation, references and editorial disclosure on page 3."
        ],
        "preserved": [
            "The problem and solution, four signed active-space corrections, original credits, dated running heads and page labels.",
            "Identical 144-dpi pixels on page 1 and outside the declared edit on page 2.",
            "All 40 original scientific link fragments, including ten zero-width fragments. Full-width appendix links to the PySCF manual and the published article DOI supplement the preprint link on page 2.",
            "Original embedded font programs."
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "source_link_fragment_count": len(source_links), "source_zero_width_link_fragments": 10,
        "source_and_appendix_url_review": "Checked PySCF CASCI, arXiv:1304.3061v1 Figures 3 and 4 and the corresponding 2014 Nature Communications publication on 2026-12-24. The title of the preprint linked on page 2 differs from the journal title, which includes photonic.",
        "strict_parse": "passed", "embedded_files": 0,
        "build_libraries": {name: version(name) for name in ("PyMuPDF", "fonttools", "pypdf")},
        "source_history_text_runs_absent": True,
        "version_history": "Single rewrite with garbage collection, no prior cross-reference chain",
        "source_text_except_declared_unicode_and_history_edits": "matched on pages 1 and 2",
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {
            "status": "passed", "repaired_cmaps": 0, "added_math_cmaps": 0,
            "verified_with": ["PyMuPDF", "pypdf"], "math_and_numeric_checks_per_engine": len(required_math),
            "source_mappings": "Retained both original ToUnicode maps unchanged. Signed quantities and superscripts extract correctly.",
            "unmapped_used_glyphs": 0, "malformed_five_digit_cmap_entries_remaining": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-24", "public_editing_date": "2026-12-24",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Original synthetic four-bar diagram and educational data retained. No third-party figure copied. Document font embedding only, no standalone font redistribution.",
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
            "source_document_fonts": "The supplied Noto Sans CJK KR Regular and Noto Serif Regular document subsets both have fsType 0 and copyright and version names. The CJK subset lacks license names 13/14. Both supplied programs are retained byte for byte. Full font identity is not asserted. Added Noto subsets retain copyright/version/OFL names."
        },
        "limitations": ["Synthetic barriers, independent energy errors and serial timings. No QPU measurements, solver benchmark or reaction-rate measurements.", "Role-specific client model settings cover public editing only."]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
