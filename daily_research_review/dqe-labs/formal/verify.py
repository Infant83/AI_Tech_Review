"""Run this study's paired proofs, reject one false control and reconcile the 24 lab inputs."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import zipfile

from cases import CASES, HERE, MARKERS, instances

VSIX_PIN = "39f682b7ba292509969e5327ff5a053b1f68266784c7c7e33a56e1c638618773"
WORKER_PIN = "d8c3f7621af2c8764cf78c57b4cd65d56f397d0dfd48462c6ca4e1438b22a45b"
NAMES = ["upper", "normalized", "restore", "boundary", "wind"] + [f"dqe{i:02}" for i in range(1, 25)]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def compare_models():
    # Separate high-precision numerical calculation; the provers see only the rounded levels.
    with localcontext() as ctx:
        ctx.prec = 60
        exp = Decimal("-1.8").exp()
        rates = [1/(1 + (-(82-2*s*Decimal(2).sqrt())/30).exp()) for s in (10, 5)]
        for i, expected in [(2, [exp, Decimal(1)]), (10, rates)]:
            _, _, scale, levels = CASES[i]
            require([round(x*scale) for x in expected] == levels, f"Decimal mismatch {i}")

    lab = HERE.parent
    results = {}
    for i, (k, weights, Z, levels) in CASES.items():
        P = sum(weights)
        literal = [(Fraction(w, P), Fraction(t, Z)) for w, t in zip(weights, levels, strict=True)]
        if i < 24:
            file = lab / "models" / f"{i:02}.py"
            model = runpy.run_path(str(file))
            require(model["fix"] == k, f"Repair index {i}")
            rows = [(p,z) for _,p,z in model["rows"]]
        else:
            folder = lab.parent / "2026-12-28_dqe-lecture-wind" / "lab"
            file = folder / "wind_reference.py"
            wind = runpy.run_path(str(file))
            probs, edits = wind["read_lab"](folder / "wind_solution.qmod")
            d, levels24, a, amount = wind["contract"](probs)
            rows = list(zip(probs, levels24, strict=True))
            require(d == [-240,-40,40,40] and a == Fraction(59,70) and amount == -4, "Wind contract")
            start, initial = wind["read_lab"](folder / "wind_starter.qmod")
            require(probs == start and rows == literal, "Wind input")
            for rotations, missing in [(initial, k), (edits, None)]:
                state = wind["state_vector"](probs, rotations)
                for j,(p,z) in enumerate(rows):
                    target = 0 if j == missing else p*z
                    require(abs(state[2*j+1]**2 - float(target)) <= 1e-14, "Wind control")
        errors = [abs(float(x) - float(y)) for pair, ref in zip(rows, literal, strict=True)
                  for x, y in zip(pair, ref, strict=True)]
        before = sum(p*z for j,(p,z) in enumerate(literal) if j != k)
        after = sum(p*z for p,z in literal)
        errors.extend([abs(float(before)-float(sum(p*z for j,(p,z) in enumerate(rows) if j != k))),
                       abs(float(after)-float(sum(p*z for p,z in rows)))])
        require(all(x <= 1e-14 for x in errors), f"Row or sum mismatch {i}")
        entry = dict(model=file.name, sha256=digest(file), rows=len(rows), fix=k, starter=str(before),
                     solution=str(after), max_float_difference=max(errors),
                     rounded_conditionals=i in (2, 10))
        if i == 24:
            entry["qmod"] = {p.name: digest(p) for p in sorted(folder.glob("wind_*.qmod"))}
        results[f"dqe{i:02}"] = entry
    return results


def prove(args, tmp):
    lean, node = shutil.which(args.lean), shutil.which("node")
    require(lean and node, "Need Lean and Node.js")
    require(digest(args.vsix) == VSIX_PIN and digest(args.worker) == WORKER_PIN, "Unexpected Rocq bundle")
    with zipfile.ZipFile(args.vsix) as archive:
        for member in archive.infolist():
            if member.filename.startswith("extension/wasm-bin/"):
                archive.extract(member, tmp)
    for ext, marker in MARKERS.items():
        file = HERE / f"Flag.{ext}"
        source = file.read_text(encoding="utf-8")
        require(source.endswith(instances(ext)) and source.count(marker) == 1, "Stale instances")
        require(not re.search(r"\b(sorry|sorryAx|admit|Admitted|axiom|Axiom|Parameter|native_decide)\b",
                              source), "Unexpected proof shortcut")
        require(source.count(")] = 59 ") == 1, "Missing control target")
        shutil.copyfile(file, tmp/file.name)
        (tmp / f"Reject.{ext}").write_text(source.replace(")] = 59 ", ")] = 60 "), encoding="utf-8")

    def run(cmd, bad=False):
        proc = subprocess.run(cmd, cwd=tmp, text=True, capture_output=True, timeout=205)
        require(proc.returncode == (1 if bad else 0), (proc.stdout + proc.stderr)[-1500:])
        return proc.stdout.strip()

    lean_log = run([lean, "Flag.lean"])
    axioms = {}
    for name in NAMES:
        lines = [s for s in lean_log.splitlines() if s.startswith(f"'{name}' ")]
        require(len(lines) == 1, f"Lean missing {name}")
        if lines[0] == f"'{name}' does not depend on any axioms":
            axioms[name] = []
        else:
            require(lines[0] == f"'{name}' depends on axioms: [propext]", lines[0])
            axioms[name] = ["propext"]
    require(len(lean_log.splitlines()) == len(NAMES), lean_log)
    failure = run([lean, "Reject.lean"], bad=True)
    require(failure.count("error:") == 1 and "is false" in failure and
            "flag [(1, 0), (2, 5), (3, 7), (4, 7)] = 60" in failure, failure)
    lean_result = dict(status="CHECKED", version=run([lean, "--version"]), axioms=axioms,
                       control="REJECTED", diagnostic="decide: wind flag = 60 is false")

    def rocq(file):
        result = json.loads(run([node, args.worker.resolve(), tmp/"extension/wasm-bin", file]))
        require(result["completed"] and result["version"]["coq"] == "9.1.0", "Incomplete Rocq run")
        return result

    ok = rocq("Flag.v")
    diagnostics = ok["diagnostics"]
    require(all(x["severity"] >= 3 for x in diagnostics), str(diagnostics))
    lines = (tmp/"Flag.v").read_text(encoding="utf-8").splitlines()
    closed = [lines[x["line"]-1] for x in diagnostics if x["message"] == "Closed under the global context"]
    require(closed == [f"Print Assumptions {name}." for name in NAMES], "Incomplete assumption report")
    for name in NAMES:
        require(any(x["message"] == f"{name} is defined" for x in diagnostics), f"Rocq missing {name}")
    bad = rocq("Reject.v")
    errors = [x["message"] for x in bad["diagnostics"] if x["severity"] < 3]
    require(len(errors) == 2 and 'Unable to unify "60" with "flag' in errors[0] and
            "in proof wind" in errors[1], str(errors))
    rocq_result = dict(status="CHECKED", version=ok["version"], node=run([node, "--version"]),
                       vsix_sha256=VSIX_PIN, worker_sha256=WORKER_PIN,
                       closed_under_global_context=NAMES, control="REJECTED", diagnostics=errors)
    return {"lean": lean_result, "rocq": rocq_result, "formal": "PROVED_FOR_SPEC"}


def main():
    home = Path.home()
    cache = home / ".cache/bisi-proof"
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="New JSON file")
    cli.add_argument("--lean", default=os.getenv("LEAN_BIN") or shutil.which("lean") or
                     str(cache / "lean-4.20.0-darwin/bin/lean"))
    cli.add_argument("--vsix", type=Path, default=os.getenv("ROCQ_VSIX") or
                     cache / "rocq/ejgallego.coq-lsp-0.2.4.vsix")
    cli.add_argument("--worker", type=Path, default=home / ".codex/skills/paper-workflow/scripts/rocq_worker.cjs")
    cli.add_argument("--proof-only", action="store_true", help="Omit Python model replay")
    args = cli.parse_args()
    require(tuple(CASES) == tuple(range(1,25)) and not args.out.exists(), "Check cases and output path")
    files = [HERE/name for name in ["Flag.lean", "Flag.v", "cases.py", "verify.py"]]
    report = {"scope": "Normalized rational flag sums and one-row repair. 02/10 use rounded z.",
              "source_sha256": {p.name: digest(p) for p in files},
              "model_replay": "NOT_RUN" if args.proof_only else compare_models()}
    with tempfile.TemporaryDirectory() as name:
        report.update(prove(args, Path(name)))
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Lean and Rocq verified {len(NAMES)} declarations each and rejected the false wind control.")


if __name__ == "__main__":
    main()
