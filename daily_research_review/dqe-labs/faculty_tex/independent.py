"""Produce self-contained DQE lecture sources. --qa also builds, checks and renders each PDF.

Run after the notebook exports. Example for one lecture, from this directory:
    python3 -B independent.py --unit 03 --qa "$QA/tex-qa"
Without --unit the current set is processed in order. QA needs XeLaTeX, PyMuPDF and
pdftoppm. Keep QA outside the package. Only main.tex and main.pdf belong in tex/.
"""
import argparse
import ast
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

import generate as book
from generate import course, esc, fill, src
from orientation import lesson
from methods import STEPS, SOURCES


EDITION = "2026.12.29"
SDK = re.search(r"^classiq==(\S+)", (course.here/"university/requirements.txt").read_text(), re.M)[1]
CREDIT = (r"ATRL 편집부(AEDAUT) \enspace / \enspace OpenAI Codex · GPT-6.3 Astra · Ultra \enspace / \enspace AI 집필·검산·조판"
          r"\\그림은 교육용 모형의 개념도와 계산 결과다. 실제 양자 장치 실험과 사람의 전문 감수는 수행하지 않았다.")


def check(ok, what):
    if not ok:
        raise ValueError(f"Independent lecture check failed: {what}")


def plain(value):
    return esc(value.replace("①", "1").replace("②", "2").replace("③", "3").replace("④", "4")
              .replace("⁴⁰", "^40").replace("⁴", "^4").replace("⁵", "^5")
              .replace("⁹", "^9").replace("⁻¹", "@INV@")).replace("@INV@", "$^{-1}$")


def native(folder, unit, kind, rows, fix):
    """Check SDK export against the selected lecture before quoting any code."""
    path = folder / unit.num / f"{unit.num}-{kind}.qmod"
    text = path.read_text(encoding='utf-8').strip()
    check(re.fullmatch(r"[A-Za-z0-9,.<>()= \n:;{}\[\]_+-]+", text), path.name)
    state = re.search(r"prepare_state\((\[[^\]]+\]),\s*0\.0,\s*row\);", text)
    check(state and "allocate(flag);" in text, path.name)
    probs = ast.literal_eval(state[1])
    blocks = re.findall(r"control \(row == (\d+)\) \{\s*RY\(([-+.0-9eE]+), flag\);\s*\}", text)
    check(len(probs) == len(rows) == len(blocks), path.name)
    for i, (_, p, z) in enumerate(rows):
        target = 0.0 if kind == "lab" and i == fix else z
        check(int(blocks[i][0]) == i and abs(probs[i] - p) < 1e-13 and
              abs(float(blocks[i][1]) - 2*math.asin(math.sqrt(target))) < 1e-13, (path.name, i))
    # Keep the original decimal literals, reflow only whitespace for the printed example.
    compact = re.sub(r"\{\s+RY\(([^;]+);\s*\}", r"{ RY(\1; }", text)
    return compact, blocks[fix][1], course.sha(path)


def basic(unit, starter, exact):
    data = book.chapter_data(unit, exact)
    notes = book.teaching[unit.num]
    # Keep the student question free of the first worked answer.
    if unit.i == 1:
        data["extension"] = data["extension"].replace("76 km 배차의", "앞에서 구한 최단 유효 배차의")
    docs = [re.search(r"\\bibitem\{" + name + r"\} [^\n]+", book.body)[0]
            for name in ("classiq", "ry", "ctrl")]
    refs = (r"\begingroup\renewcommand{\section}[2]{}\begin{thebibliography}{9}" + "\n"
            + r"\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}" + "\n"
            + "\n".join(docs) + "\n" + r"\end{thebibliography}\endgroup\par")
    data.update(graph=book.graph(unit), starter=starter, sdk=SDK, references=refs, credit=CREDIT,
                source=book.ref(unit)+r"\quad\code{exercise.pdf}", locator=plain(notes["source"]),
                question=plain(notes["question"]), feedback=plain(notes["feedback"]))
    return fill((src/"independent-unit.tex").read_text(), **data)


def wind(unit, solved):
    """Retain the original seven-page lesson and replace the old command-line lab."""
    text = book.body[book.body.index(r"\chap{"):book.body.index(r"{\footnotesize\color{soft}ATRL")]
    pages = text.split(r"\newpage")
    check(len(pages) == 7, "wind sections")
    pages[0] = re.sub(r"^\\chap.*", lambda _: r"\chap{24강 \quad / \quad " + unit.issue["title"]
                      + "}{" + unit.title + "}", pages[0])
    pages[0] = re.sub(r"\\boxtext\{수업 흐름.*", lambda _: (
        r"\boxtext{학습 목표}{입찰 순위와 금액 정밀도를 따로 평가하고 마감을 지키는 계산법을 고른다. "
        r"기댓값과 조건부확률을 이용한다. 3쪽부터 풀이가 시작된다.}"), pages[0])
    pages[1] = pages[1].replace("7쪽에서 확인한다", "8쪽에서 확인한다")
    pages[2] = pages[2].replace("4쪽의 회전각", "5쪽의 회전각")
    pages[5] = pages[5].replace("5쪽은 이를 반복", "6쪽은 반복").replace("6쪽은 반복 측정한 실험이다", "6쪽은 반복 측정을 모의한 결과다")
    pages[3] = fill((src/"independent-wind-lab.tex").read_text(), solved=solved)
    pages[4] = pages[4].replace("실습 명령의 난수 씨앗", "노트북의 난수 씨앗")
    pages[4] = pages[4].replace(r"\input{curve.tex}", (course.wind/"reports/curve.tex").read_text().strip())
    pages[5] = pages[5].replace("문제에서 가정한 96", "원호에서 가정한 96")
    pages[6] += (r"{\footnotesize\color{soft}\textbf{DQE " + unit.date + "} " + unit.issue["title"]
                 + r"\quad\code{exercise.pdf} 2쪽 정산액 표와 환산식\quad Python 3.12 / Classiq " + SDK
                 + r"\par " + CREDIT + r"\par}")
    labels = ("문제와 가정", "손계산", "상태 준비", "Classiq 실습", "표본의 오차", "마감과 자원", "답과 토론")
    return "\n\\newpage\n".join(rf"\pdfbookmark[0]{{{label}}}{{wind{i}}}" + "\n" + page.strip()
                                for i, (label, page) in enumerate(zip(labels, pages)))


def introduction(unit):
    a = lesson(unit)
    key, title, step = STEPS[unit.i]
    citation, ref = SOURCES[key]
    def sentence(text):
        symbols = {"≥":r"$\ge$", "∞":r"$\infty$", "σ":r"$\sigma$", "Δ":r"$\Delta$",
                   "δ":r"$\delta$", "α":r"$\alpha$", "β":r"$\beta$", "γ":r"$\gamma$",
                   "∑":r"$\sum$", "ψ":r"$\psi$", "ρ":r"$\rho$", "ε":r"$\epsilon$",
                   "τ":r"$\tau$", "η":r"$\eta$", "μ":r"$\mu$", "ω":r"$\omega$",
                   "∝":r"$\propto$", "≠":r"$\ne$", "∈":r"$\in$", "†":r"$\dagger$",
                   "₁":r"$_1$", "₂":r"$_2$", "₀":r"$_0$", "↔":r"$\leftrightarrow$"}
        return "".join(symbols.get(c,c) for c in plain(text))
    parts = {k:sentence(a[k]) for k in ("background","algorithm","principle","caption",
                                        "formulation","scope","bridge")}
    return fill((src/"independent-intro.tex").read_text(), n=unit.num, title=plain(unit.title),
                methods=plain(a["method"][0]), area=plain(a["area"][0]), app=plain(a["app"][0]),
                step_title=sentence(title), step=sentence(step), citation=sentence(citation), reference=ref,
                pair=a["pair"], transfer=sentence(a["transfer"][0]), equation=a["equation"],
                locator=sentence(a["source"]), diagram=a["diagram"], labpage=5 if unit.i==24 else 4,
                last=8 if unit.i==24 else 5, **parts)


def source(unit, notebooks):
    if unit.i == 24:
        rows = [("2 MWh", .1, 0), ("4 MWh", .2, 5/7), ("6 MWh", .3, 1), ("8 MWh", .4, 1)]
        fix = 1
    else:
        rows, fix = unit.rows, unit.fix
    lab, _, lab_sha = native(notebooks, unit, "lab", rows, fix)
    solved, exact, solved_sha = native(notebooks, unit, "solution", rows, fix)
    text = wind(unit, solved) if unit.i == 24 else basic(unit, lab, exact)
    # Each file is editable and can be recompiled in isolation, even without the lab ZIP.
    heading = rf"DQE {unit.num}강 \quad / \quad 원호 {unit.date}"
    style = book.preamble.replace("양자계산과 의사결정 · 실습 강의노트",
                                  f"DQE {unit.num}강 · " + unit.title.replace("%", r"\%"))
    style = re.sub(r"^\\newcommand\{\\tocitem\}.*\n", "", style, flags=re.M)
    style = style.replace("양자계산과 의사결정", "대학 강의 독립판 " + EDITION)
    style = style.replace(r"DQE\qquad \color{ink}", heading + r"\qquad \color{ink}")
    style += "\n" + r"\usepackage{zref-savepos}\usetikzlibrary{positioning,shapes.geometric,backgrounds}" + "\n"
    start = (r"% UTF-8. Run twice: xelatex -no-shell-escape -halt-on-error main.tex" + "\n"
             r"\RequirePackage{fix-cm}" + "\n" + style + "\n"
             r"\begin{document}\renewcommand{\figurename}{그림}\color{ink}" + "\n")
    tex = start + introduction(unit) + text.rstrip() + "\n\\end{document}\n"
    check(not re.search(r"\\(?:input|include|VerbatimInput|write18)\b|@\w+@|/Users/|notebooks/|wind_", tex),
          unit.num)
    record = dict(num=unit.num, issue=unit.issue["id"], exercise_sha256=course.sha(unit.pdf),
                  lab_qmod_sha256=lab_sha, solution_qmod_sha256=solved_sha, rows=len(rows), fix=fix)
    return tex, record


def build(folder, qa, unit, tex):
    """Use clean auxiliary files and check the final pass before copying either output."""
    import fitz
    qa.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=qa) as work:
        scratch = Path(work)
        (scratch/"main.tex").write_text(tex, encoding="utf-8")
        for pass_no in [1, 2]:
            with (qa/f"pass{pass_no}.txt").open("wb") as log:
                subprocess.run(["xelatex", "-no-shell-escape", "-interaction=nonstopmode",
                                "-halt-on-error", "main.tex"], cwd=work, check=True,
                               stdout=log, stderr=subprocess.STDOUT)
        shutil.copyfile(scratch/"main.log", qa/"main.log")
        log = (qa/"main.log").read_text(encoding="utf8", errors="replace")
        warnings = [line for line in log.splitlines() if re.search(
            r"Overfull |Missing character|undefined|Font Warning|Warning:.*(?:Rerun|token|multiply)", line, re.I)]
        pdf = scratch/"main.pdf"
        subprocess.run(["pdftoppm", "-r", "110", "-png", str(pdf), str(qa/"page")], check=True)
        check(not warnings, (unit.num, warnings))
        with fitz.open(pdf) as doc:
            pages = 8 if unit.i == 24 else 5
            match = re.search(r"DQESIZE=(\d+),(\d+),(\d+)", log)
            aux = (scratch/"main.aux").read_text()
            pos = re.search(r"intrographic.*?posx\{(\d+)\}.*?posy\{(\d+)\}", aux)
            check(match and pos, "introductory diagram position")
            w, h, d, x, y = [int(s)*72/72.27/65536 for s in (*match.groups(), *pos.groups())]
            top = doc[0].rect.height-y
            bbox = [round(v,3) for v in (x-3,top-h-3,x+w+3,top+d+3)]
            check(100 < w < 460 and 40 < h+d < 164 and bbox[1]>80 and bbox[3]<510, (unit.num,bbox))
            check(len(doc) == pages and not doc.embfile_count() and not doc.is_encrypted, unit.num)
            check([x[2] for x in doc.get_toc()] == list(range(1, pages+1)), "bookmarks")
            check(doc.metadata["title"] == f"DQE {unit.num}강 · {unit.title}", doc.metadata["title"])
            fonts = {font[0] for p in doc for font in p.get_fonts()}
            check(fonts and all(doc.extract_font(f)[3] for f in fonts), "embedded fonts")
            for x in range(1, doc.xref_length()):
                check(not re.search(r"/(?:JavaScript|Launch|EmbeddedFile|OpenAction|Users/)|mailto:|file://",
                                    doc.xref_object(x)), f"unexpected PDF object {x}")
            urls = []
            for p in doc:
                check(len(p.get_text()) > 180 and all(8 < w[0] and w[2] < p.rect.width-8 and
                      8 < w[1] and w[3] < p.rect.height-8 for w in p.get_text("words")), f"page {p.number+1}")
                for link in p.get_links():
                    if "uri" in link:
                        check(link["uri"].startswith("https://"), link["uri"])
                        urls.append(link["uri"])
                    else:
                        check(0 <= link.get("page", -1) < pages, link)
            check((course.base+unit.src in urls) == (unit.i != 24), "original exercise URL")
            check(all((qa/f"page-{i}.png").is_file() for i in range(1, pages+1)), "missing render")
        for name in ["main.tex", "main.pdf"]:
            shutil.copyfile(scratch/name, folder/name)
        return dict(pages=pages, diagram_bbox=bbox, urls=urls, fonts=len(fonts), pdf_sha256=course.sha(pdf))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit", type=int, action="append", choices=range(1, len(course.docs)+1))
    parser.add_argument("--notebooks", type=Path, default=course.root/"output/DQE-University/notebooks")
    parser.add_argument("--out", type=Path, default=course.root/"output/DQE-Lectures")
    parser.add_argument("--qa", type=Path, help="Private build logs and rendered pages. Omit for TeX only.")
    args = parser.parse_args()
    if args.qa:
        args.qa = args.qa.resolve()
        check(args.out.resolve() not in (args.qa, *args.qa.parents), "QA inside package")
    proofs = []
    for i in sorted(set(args.unit or range(1, len(course.docs)+1))):
        unit = course.get(i)
        tex, record = source(unit, args.notebooks)
        folder = args.out / unit.num / "tex"
        folder.mkdir(parents=True, exist_ok=True)
        if args.qa:
            record.update(build(folder, args.qa/unit.num, unit, tex))
        else:
            (folder/"main.tex").write_text(tex, encoding="utf-8")
        record["tex_sha256"] = course.sha(folder/"main.tex")
        proofs.append(record)
        print(unit.num, record.get("pages", "source"), record["tex_sha256"], flush=True)
    if args.qa:
        (args.qa/"proof.json").write_text(json.dumps(proofs, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
