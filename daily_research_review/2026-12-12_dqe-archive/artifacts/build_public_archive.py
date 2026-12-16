"""Create a reviewed public derivative from caller-supplied private inputs.

Retain the supplied educational problem and figure, source links and credits.
Repair the two digit mappings, correct the slope and parity wording on page 2
and remove private issue history from page 3. Append the measurement assumptions,
published references and the captured editorial model record. Render only to a
private QA directory. No source digest, mail metadata or internal IDs are published.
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

EDIT_RECTS = {1: [], 2: [(118, 88, 474, 121), (229, 359, 242, 376)], 3: [(38, 674, 556, 696)]}
NIST = "https://www.nist.gov/publications/test-and-calibration-displacement-measuring-laser-interferometers"
ARTICLE = "https://www.nature.com/articles/s41566-017-0011-5"
DOI = "https://doi.org/10.1038/s41566-017-0011-5"
TITLE = "검사 시한을 맞춰도 기존 장비가 더 빠르다면"
HEADER = "2026-12-12 원호  /  2026-12-16 공개판 부록"
REFERENCES = [
    ("[1] J. A. Stone, Jr., Test and calibration of displacement measuring laser interferometers, in Proceedings of the 3rd International Conference on Mechanical Metrology (CIMMEC III), Gramado, Brazil (2014).", NIST),
    ("[2] S. Slussarenko, M. M. Weston, H. M. Chrzanowski, L. K. Shalm, V. B. Verma, S. W. Nam, and G. J. Pryde, Unconditional violation of the shot-noise limit in photonic quantum metrology, Nat. Photonics 11, 700 (2017).", DOI),
]
LINKS = [("[1] NIST 학회 논문", NIST), ("[2] 학술지 DOI", DOI)]
TIMING = [
    "기존 간섭계 C는 0.58405초 만에 검사를 마친다. 두 광자 간섭계 Q는 준비와 판독 등에 0.30초를 쓰므로, C보다 빨리 끝내려면 0.28405초보다 짧은 시간에 3,349쌍을 입사시켜야 한다.",
    "검출 효율과 대비, 고정 시간이 그대로라면 초당 입사하는 쌍의 수가 3,349 / 0.28405 = 11,790.177…을 넘어야 한다. 입사율을 정수로 정하면 초당 최소 11,791쌍이다. 3쪽의 초당 5,582쌍은 검사 시한인 0.90초에 맞추는 데 필요한 속도다.",
    "두 계산 모두 원점 부근에서 확률의 오차를 변위의 오차로 환산하고, 유효 사건 수를 기댓값으로 근사했다. 실제로 검출되는 광자쌍 수는 측정할 때마다 달라질 수 있다.",
]
NOTES = [
    "그림 1에서 Q의 주기는 C의 절반이다. 원점 기울기에는 간섭무늬의 대비도 곱해진다. Q의 대비가 0.90이므로 기울기의 비는 2에 0.90을 곱한 1.8이다. 이 때문에 2쪽 제목의 배수를 바로잡았다.",
    "두 광자를 모두 검출했을 때 한 출력에서 센 광자 수가 짝수(0개 또는 2개)인지 홀수(1개)인지 구별한다. 이 홀짝이 2쪽의 패리티다. 두 출력의 합은 늘 2개다. 두 광자가 한쪽으로 함께 나가도 두 개를 구별해 셀 수 있다고 가정했다.",
]
SCOPE = [
    "Stone [1]은 레이저 간섭계를 기준기와 비교해 길이에 비례하는 오차와 영점의 변화를 측정했다. Slussarenko 등 [2]은 복굴절에 따른 위상차를 측정하고 광자 손실과 여러 쌍이 함께 생기는 경우를 계산에 반영했다. 이 실험은 광자 수를 구별하지 않는 검출기 두 대의 신호를 세 가지로 분류했다.",
    "편집부는 NIST 논문과 [2]의 공개 원고(arXiv:1707.08977v2, 1–5쪽)를 대조했다. 그림 1과 검사 시간은 연습문제의 가정에서 계산한 값이다. 실제 스테이지나 양자 장비로 시험하지 않았다.",
]
CREDIT = "ATRL 편집부(AEDAUT)는 2026년 12월 16일에 근거를 확인하고 2쪽의 기울기와 판독 설명을 고쳤다. 원호 날짜와 그림, 출처 링크, 쪽번호를 유지하고 수식과 눈금의 숫자 복사 오류를 고쳤으며 3쪽 끝의 발행 이력을 삭제했다. 아래 기록은 공개 편집에 한정한다. 별도의 사람 감수는 확인되지 않았다."


def repair_text(doc):
    """Surgically replace two runs using glyphs already in the source subsets."""
    edits = [
        (87, b"bc2bd4b3bc2bb9fb0001c24b0001ca2b", b"bc2bd4b3bc2bb9fb00010012000f0019ca2b"),
        (107, b"c24b0001db97c620d553", b"e3570001db97c620d553"),
    ]
    for ref, old, new in edits:
        raw = doc.xref_stream(ref)
        assert raw.count(old) == 1
        doc.update_stream(ref, raw.replace(old, new))

    # Physically remove the final history runs, retaining the preceding credit
    # and both URI targets, without a masking layer or incremental updates.
    tail = doc.xref_stream(123)
    cut = tail.index(b".07058824 .35686276 .34509806 rg\n/F0 10 Tf\n1 0 0 -1 1 117.95001 Tm")
    assert b"[<db57bbf70001e433>]TJ" in tail[cut:] and tail[cut:].count(b"]TJ") == 2
    doc.update_stream(123, tail[:cut] + b"ET\nQ\n")

    # CID F6B2 appears once and F6B3 five times. Both render as ordinary
    # numerals in the source graph and equations but lack Unicode destinations.
    assert doc.xref_get_key(6, "ToUnicode") == doc.xref_get_key(20, "ToUnicode") == ("xref", "7 0 R")
    raw = doc.xref_stream(7)
    assert b"<f6b2>" not in raw and b"<f6b3>" not in raw and raw.count(b"endcmap") == 1
    doc.update_stream(7, raw.replace(b"endcmap", b"2 beginbfchar\n<f6b2> <0031>\n<f6b3> <0032>\nendbfchar\nendcmap"))

    # The inherited Noto Sans Math ToUnicode table includes unused non-BMP
    # destinations encoded as five hex digits. Encode them as UTF-16BE pairs.
    # The only used entry in this face, U+27E9, is already correct.
    assert doc.xref_get_key(101, "ToUnicode") == ("xref", "102 0 R")
    raw = doc.xref_stream(102)
    assert b"<05e2> <27e9>" in raw
    def surrogate(match):
        cp = int(match[1], 16)
        assert 0x10000 <= cp <= 0x10FFFF
        return b"<" + chr(cp).encode("utf-16-be").hex().encode("ascii") + b">"
    for first, last, start in re.findall(rb"<([\da-f]{4})> <([\da-f]{4})> <([\da-f]{5})>", raw):
        lo, hi = int(start, 16), int(start, 16) + int(last, 16) - int(first, 16)
        assert lo // 1024 == hi // 1024
    repaired, count = re.subn(rb"<([\da-f]{5})>", surrogate, raw)
    assert count == 488
    doc.update_stream(102, repaired)


def expected_text(page):
    return (page.get_text().replace("\uf6b2", "1").replace("\uf6b3", "2")
            .replace("기울기가 두 배여도", "기울기가 1.8배여도")
            .replace("두 출력의 광자 수 패리티", "한 출력의 광자 수 패리티"))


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
        fb.setupNameTable({"copyright": names[0], "familyName": "Noto Sans KR Public", "styleName": "Regular", "uniqueFontIdentifier": "NotoSansKRPublic-DQE20261212", "fullName": "Noto Sans KR Public Regular", "psName": "NotoSansKRPublic-Regular", "version": names[5] + "; document subset cubic-to-quadratic", "licenseDescription": names[13], "licenseInfoURL": names[14]})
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
    output = root / "dist/2026-12-12-daily-quantum-exercise.pdf"
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    headings = ["간섭무늬의 기울기와 광자 수의 홀짝", "참고문헌", "근거와 공개 편집 범위"]
    note_text = ("".join(TIMING + NOTES + SCOPE + headings) + TITLE + HEADER + CREDIT +
                 "".join(label for label, _ in LINKS) + model_note + "스테이지 변위와 두 광자 간섭 / 공개판 부록")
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
    assert source_links == [NIST] * 19 + [ARTICLE] * 13
    assert all(not p.get_links() for p in (original[0], original[1]))
    assert not original.get_xml_metadata() and original.embfile_count() == 0
    redaction = fitz.Rect(EDIT_RECTS[3][0])
    removed = original[2].get_text(clip=redaction)
    assert removed.startswith("최근 호") and not any(redaction.intersects(x["from"]) for x in original[2].get_links())
    assert sum(p.get_text().count("\uf6b2") for p in original) == 1
    assert sum(p.get_text().count("\uf6b3") for p in original) == 5
    assert "기울기가 두 배여도" in original[1].get_text() and "두 출력의 광자 수 패리티" in original[1].get_text()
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
    y = body(122, TIMING)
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
    write(41, 814, "스테이지 변위와 두 광자 간섭  /  공개판 부록", 9)
    write(531, 814, "4 / 4", 9, roman=True)
    public.set_metadata({
        "title": "Daily Quantum Exercise | 간섭무늬가 촘촘하면 검사도 빨라질까?",
        "author": "Daily Quantum Exercise", "subject": "2026-12-12 원호 | 2026-12-16 공개 편집판 | 정밀계측 · 스테이지 변위와 두 광자 간섭",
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
    assert all(form in "".join(extracted.split()) for form in ("−π/2", "π/2", "√[p(1−p)/M]", "kV/2", "기울기가1.8배여도", "한출력의광자수패리티", "|0,2⟩"))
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
    for entry in [text for text, _ in REFERENCES] + TIMING + NOTES + SCOPE + [CREDIT, model_note]:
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
    assert len(map_hashes(original) & map_hashes(final)) == 1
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
    assert len(fonts) == 6
    assert not any(char[0] == 0xfffd or char[1] == 0 for p in final for span in p.get_texttrace() for char in span["chars"])
    assert original[2].get_text(clip=fitz.Rect(0, 0, original[2].rect.width, EDIT_RECTS[3][0][1])) == final[2].get_text(clip=fitz.Rect(0, 0, final[2].rect.width, EDIT_RECTS[3][0][1]))
    info = {
        "document_id": "2026-12-12-daily-quantum-exercise",
        "public_sha256": sha(output), "public_bytes": output.stat().st_size,
        "page_count": 4, "source_page_count": 3, "edit_pages": [2, 3],
        "edit_rectangles_points_top_left_by_page": EDIT_RECTS, "appendix_page": 4,
        "edits": [
            "Page 2 heading: the slope at phase zero increases by a factor of 1.8, since the doubled phase is accompanied by 0.90 contrast.",
            "Page 2 readout: parity of photon number in one output when both photons are detected. The sum across both outputs is constant.",
            "Page 3: removed the final recent-topic block.",
            "Page 4: deadline versus matching C, local precision assumptions, parity, formal references, scope and captured role-specific AI disclosure.",
            "Repaired Unicode mappings without changing glyph outlines. Added issue metadata, removed the original document ID."
        ],
        "preserved": [
            "Original synthetic problem, Figure 1, all numerical answers, source credits and issue date, original page footers 1,2,3 and a distinct appendix 4/4.",
            "Identical 144-dpi pixels on page 1 and outside the declared edits on pages 2 and 3.",
            "All 32 HTTPS link fragments on page 3 retained in original order with unchanged coordinates. Two appendix links target NIST and the journal DOI.",
            "Original embedded font program bytes and the used math right angle bracket mapping."
        ],
        "source_uris_preserved": source_links, "uris": public_links,
        "unique_uri_count": len(set(public_links)), "uri_action_count": len(public_links),
        "strict_parse": "passed", "embedded_files": 0,
        "page_1_identical_except_digit_mapping": True, "page_2_identical_except_digit_mapping_and_declared_corrections": True,
        "page_3_extracted_text_identical_except_declared_removal": True,
        "source_link_coordinates_unchanged": True, "trailer_id_present": False,
        "unicode_mapping_review": {"status": "passed", "repaired_cmaps": 2,
                                   "numerals": "Added CID F6B2 -> U+0031 (one occurrence) and F6B3 -> U+0032 (five occurrences) on pp. 1 and 2.",
                                   "math": "Converted 488 unused five-hex-digit destination tokens to UTF-16BE surrogate pairs. The two U+27E9 glyphs in use are unchanged.",
                                   "unmapped_used_glyphs": 0},
        "prohibited_action_keys": sorted(found), "annotation_action_types": actions,
        "personal_address_or_private_path_scan": "passed for body, metadata, indirect objects, decoded streams and action targets",
        "xmp_metadata": False, "creation_and_modification_timestamps": "absent",
        "original_issue_date": "2026-12-12", "public_editing_date": "2026-12-16",
        "pixel_comparison_144_dpi": pixels,
        "visual_review": {"original_pages_rendered": [1,2,3], "public_pages_rendered": [1,2,3,4], "status": "pending final image inspection", "human_sentence_review": "not performed"},
        "ai_model_provenance": model, "ai_model_provenance_sha256": sha(args.ai_provenance),
        "rights_scope": "User-authorized publication of supplied educational issue. One synthetic interference plot retained; no third-party figure copied. Document font embedding only, no standalone font redistribution.",
        "font_embedding_review": {
            "source_korean_font_sha256": sha(args.font), "source_latin_font_sha256": sha(args.font_latin),
            "korean_source_names": name_records(TTFont(args.font)), "latin_source_names": name_records(TTFont(args.font_latin)),
            "modified_korean_subset": "Noto Sans KR Public; cubic outlines converted to quadratic at <=1 font-unit error, renamed; copyright/version/OFL names retained",
            "embedded_fonts": fonts, "original_font_programs_unchanged": True,
            "source_document_fonts": "Supplied Noto Sans CJK KR Regular/Bold OTF v2.004 document subsets retained with fsType 0 and Adobe copyright/version; license name IDs 13/14 absent in supplied CJK subsets, exact full-font identity not asserted. Supplied Noto Serif Regular v2.004 and Noto Sans Math Regular v2.001 retain Google copyright and OFL names. Added fonts retain complete copyright/version/OFL names."
        },
        "limitations": ["Synthetic stage, timing and graph. No experiment, QPU run or simulator benchmark. Reviewed NIST conference paper and Slussarenko et al. public manuscript arXiv:1707.08977v2 pp. 1-5 with journal metadata.", "Original document, raw session identifiers and QA renders remain private; allowlisted role-specific model IDs and reasoning settings disclosed"]
    }
    (root / "artifacts/public-pdf-qa.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"public_sha256": sha(output), "public_bytes": output.stat().st_size, "pages": len(final), "appendix_bottom": y, "outside_edit_pixels": [p["changed_pixels_outside_declared_edit"] for p in pixels]}))


if __name__ == "__main__":
    main()
