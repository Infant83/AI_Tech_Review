"""Create a reviewed public derivative from caller-supplied private inputs.

Preserve the problem, both figures and original scientific links. Repair the
digit and ligature text mappings, clarify the time bound and remove private
issue history from page 3. Append the voltage difference calculation, exact
time bounds, sources and captured editorial model record. The original issue,
its digest, mail records and page renders must stay outside the repository.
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

EDIT_RECTS = {1: [], 2: [], 3: [(38, 691, 556, 713), (232, 466, 314, 483)]}
TUTORIAL = "https://docs.materialsproject.org/apps/explorer-apps/battery-explorer/tutorial"
ELECTRODE = "https://www.nature.com/articles/s41598-024-65230-x"
SIMULATION = "https://arxiv.org/abs/quant-ph/0604193"
DOI_DFT = "https://doi.org/10.1038/s41598-024-65230-x"
DOI_QPE = "https://doi.org/10.1126/science.1113479"
TITLE = "두 구간의 전압은 적어도 얼마나 다를까?"
HEADER = "2026-12-14 원호  /  2026-12-17 공개판 부록"
REFERENCES = [
    ("[1] Materials Project, Battery Explorer, Tutorial (accessed 17 December 2026).", TUTORIAL),
    ("[2] E. Shahpouri and M. M. Kalantarian, Origin of electrochemical voltage range and voltage profile of insertion electrodes, Sci. Rep. 14, 14311 (2024).", DOI_DFT),
    ("[3] A. Aspuru-Guzik, A. D. Dutoi, P. J. Love, and M. Head-Gordon, Simulated quantum computation of molecular energies, Science 309, 1704 (2005).", DOI_QPE),
]
LINKS = [("[1] Battery Explorer", TUTORIAL), ("[2] Scientific Reports DOI", DOI_DFT), ("[3] Science DOI", DOI_QPE)]
VOLTAGES = [
    "두 끝점의 에너지를 고정하고 중간 조성의 에너지만 1 meV 낮춰 보자. 그림 2의 첫 구간에서는 전압이 2 mV 오르고, 다음 구간에서는 2 mV 내린다. 평균 전압은 그대로지만 두 구간의 전압 차이는 4 mV 커진다.",
    "정밀 계산의 오차를 고려하면 중간상의 에너지는 양 끝상을 반씩 섞은 혼합물보다 모체 화학식 단위당 11~29 meV 낮다. 따라서 첫 구간의 전압이 다음 구간보다 최소 44 mV, 최대 116 mV 높다.",
    "전압 차이가 가장 작을 때 첫 구간의 전압은 1.022 V, 다음 구간은 0.978 V다. 그림 2에서 첫 번째 띠의 아래쪽 경계와 두 번째 띠의 위쪽 경계가 이 경우에 해당한다.",
]
TIMING = [
    "한 번에 성공할 확률이 0.25인 독립 시행을 11번까지 허용하면 적어도 한 번 성공할 확률이 95%를 넘는다. 고정 시간 2.2시간을 빼면 10시간 중 7.8시간을 쓸 수 있다. 한 번에 걸리는 시간의 상한은 7.8 / 11 = 39/55시간이다.",
    "고전법에 걸리는 6시간 안에 같은 횟수를 확보하려면 한 번에 3.8 / 11 = 19/55시간 이내여야 한다. 정확히 이 값일 때 11번의 시행과 준비에 쓸 시간은 총 6시간이다. 3쪽의 0.709시간과 0.345시간은 각 상한을 소수 셋째 자리까지 반올림한 값이다.",
]
SCOPE = [
    "Materials Project [1]는 평균 전압과 안정성으로 전극 후보를 거르는 방법을 소개한다. Shahpouri와 Kalantarian [2]은 밀도범함수 이론으로 삽입 전극의 전압 곡선을 분석했다. Aspuru-Guzik 등 [3]은 고전 컴퓨터로 양자 위상 추정을 모사해 물과 수소화 리튬 분자의 바닥상태 에너지를 구했다.",
    "그림 1과 2는 가상 전극의 에너지와 전압을 나타낸다. 계산 시간과 성공 확률은 문제에서 정한 가정에 따른다. 전극을 합성하거나 양자 장비로 시험하지 않았다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 17일에 출처와 수치를 확인했다. 3쪽의 6시간 조건을 명확히 하고 최근 발행 이력을 삭제했다. 원호 날짜와 그림, 쪽번호, 출처 링크를 보존하고 수식의 숫자와 학술지명의 문자 복사 오류를 고쳤다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."


def repair_text(doc):
    """Use only existing glyphs in the supplied font programs on pages 1–3."""
    raw = doc.xref_stream(121)
    # Equal-width replacement: the inequality covers all runs within six hours.
    old = b"0017d0d7b9ffbaf70001c1d4c75bd56f0001c213c61fc86f"
    new = b"0017d0d7b9ff0001d56fbeafd3cb0001be58beafc61fc86f"
    assert raw.count(old) == 1 and len(new) == len(old)
    doc.update_stream(121, raw.replace(old, new))

    # Remove both final history runs, retaining the preceding source text
    # and its links. No masking layer or incremental revisions.
    tail = doc.xref_stream(123)
    cut = tail.index(b"0 .3647059 .38431374 rg\n/F0 10 Tf\n1 0 0 -1 1 116.20001 Tm")
    assert b"[<db57bbf70001e433>]TJ" in tail[cut:] and tail[cut:].count(b"]TJ") == 2
    doc.update_stream(123, tail[:cut] + b"ET\nQ\n")

    # Three unmapped digit variants and the fi ligature in Scientific.
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    mapping = b"4 beginbfchar\n<e65f> <00660069>\n<f6b1> <0030>\n<f6b2> <0031>\n<f6b6> <0035>\nendbfchar\n"
    assert not re.search(rb"<(?:e65f|f6b1|f6b2|f6b6)>", raw) and raw.count(b"endcmap") == 1
    doc.update_stream(7, raw.replace(b"endcmap", mapping + b"endcmap"))


def expected_text(page):
    return (page.get_text().replace("\uf6b1", "0").replace("\uf6b2", "1").replace("\uf6b6", "5")
            .replace("\ue65f", "fi").replace("6시간과 동률이 되려면", "6시간 이내에 끝내려면"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_review(output):
    # A recorded review applies only to the exact public bytes inspected.
    # Rebuilding different bytes cannot confer the previous visual approval.
    if sha(output) != "e64b32f318d13001cb765af94b0ea01b0faa417c045771a9398733c69fa4deda":
        return {"status": "new output, visual review required"}
    return {
        "original_pages_rendered": [1, 2, 3],
        "public_pages_rendered": [1, 2, 3, 4],
        "status": "passed, all three source pages and all four public pages visually reviewed in both engines",
        "checked_on": "2026-12-17",
        "human_sentence_review": "not performed",
        "render_engines": ["PyMuPDF 1.26.4 at 144 dpi", "Poppler 26.11.0 at 130 dpi"],
        "poppler_changed_pixel_bounds_by_source_page": [None, None, [74, 847, 940, 1279]],
        "poppler_changes_outside_declared_edits": [0, 0, 0],
        "assessment": [
            "The source energy plot and uncertainty bar on page 1 and both voltage bands on page 2 are unchanged.",
            "Page 3 preserves the original source credit, links and footers. The six-hour inequality is legible and the recent-issue line is absent.",
            "The appendix gives the closest permitted voltage pair, both trial-duration limits, references and a disclosure limited to the public editorial work. No clipping, missing glyphs or overlaps observed.",
            "A separate scientific reviewer checked the voltage bounds, timing, source credits and references on page 4.",
        ]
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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261214", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    output = root / "dist/2026-12-14-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["양자 위상 추정에 쓸 수 있는 시간", "참고문헌", "근거와 공개 편집 범위"]
    note_text = ("".join(VOLTAGES + TIMING + SCOPE + headings) + TITLE + HEADER + CREDIT +
                 "".join(label for label, _ in LINKS) + model_note + "리튬 삽입 전극의 평형 전압 / 공개판 부록")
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
    assert source_links == [TUTORIAL] * 10 + [ELECTRODE] * 5 + [SIMULATION] * 11
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[3][0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    source_text = "".join(p.get_text() for p in original)
    assert [source_text.count(c) for c in "\uf6b1\uf6b2\uf6b6\ue65f"] == [7, 3, 4, 1]
    assert "6시간과 동률이 되려면" in source_text
    repair_text(public)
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
    y = body(122, VOLTAGES)
    write(41, y + 9, headings[0], 13, teal)
    y = body(y + 32, TIMING)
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
    write(41, 814, "리튬 삽입 전극의 평형 전압  /  공개판 부록", 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 평균 전압이 같아도 중간 조성을 합성할까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-14 원호 | 2026-12-17 공개 편집판 | 배터리 · 전극 설계",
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
    assert expected_text(original[0]) == final[0].get_text()
    assert expected_text(original[1]) == final[1].get_text()
    assert not re.search(r"[\ue000-\uf8ff\ufffd]", extracted)
    assert all(form in "".join(extracted.split()) for form in (
        "E(0)=0,E(1)=−1.000", "E(0.5)=−0.520", "V(0→0.5)", "V(0.5→1)", "ScientificReports(2024)",
        "6시간이내에끝내려면", "exp(−iHt/ℏ)", "95.78%", "92.49%", "39/55시간", "19/55시간"))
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
    for entry in [text for text, _ in REFERENCES] + VOLTAGES + TIMING + SCOPE + [CREDIT, model_note]:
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
    assert b"db57bbf70001e433" not in b"".join(final.xref_stream(i).lower() for i in range(1, final.xref_length()) if final.xref_is_stream(i))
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
    assert len(fonts) == 4
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    info = {
        "document_id": "2026-12-14-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_pages": [1, 2, 3], "visible_edits_to_source_pages": [3],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Page 3: use an inequality for the 6 h time bound and remove the final recent-issue history.",
            "Page 4: voltage difference, exact limits on trial duration, references, scope and captured role-specific AI disclosure.",
            "Repaired text mapping for three digits and one ligature. Added public issue metadata and removed the source trailer ID."
        ],
        "preserved": [
            "Synthetic problem, both original vector figures, numerical answers, source credits, original issue date and footers. Appendix 4/4 has a separate date.",
            "Identical 144-dpi pixels on pages 1 and 2 and outside the declared edits on page 3.",
            "All 26 original page 3 link fragments kept in their original locations and order. Three appendix links to the tutorial and two journal DOIs.",
            "Original embedded font programs."
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "strict_parse": "passed", "embedded_files": 0,
        "page_1_identical_except_digit_mapping": True, "page_2_identical_except_digit_mapping": True,
        "page_3_identical_except_ligature_timing_and_declared_removal": True,
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {
            "status": "passed", "repaired_cmaps": 1,
            "numerals": "Shared regular/bold map. F6B1 -> 0 (7 times), F6B2 -> 1 (3 times), F6B6 -> 5 (4 times) on pages 1 and 2.",
            "ligature": "E65F -> fi (one ligature in Scientific Reports on page 3).",
            "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-14", "public_editing_date": "2026-12-17",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": visual_review(output),
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. Two original synthetic diagrams retained; no third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "embedded_fonts": fonts, "original_font_programs_unchanged": True,
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Added fonts retain complete copyright/version/OFL names."
        },
        "limitations": ["Three compositions, fixed endpoints, 0 K, one electron per Li, synthetic data and timings. No electrode synthesis, experiment, QPU run or simulator benchmark by the editors.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
