"""Check both boarding-bridge proofs and reject a wrong ACE value. Offline only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
THEOREMS = "conflictGraph examples qubo optimum boundary monotone threshold deadline incompatible timeCap".split()
BUNDLE = "39f682b7ba292509969e5327ff5a053b1f68266784c7c7e33a56e1c638618773"
WORKER = "d8c3f7621af2c8764cf78c57b4cd65d56f397d0dfd48462c6ca4e1438b22a45b"
FALSE = "saved true false true false true = 19"
CONTROLS = {
    "lean": f"theorem falseControl : {FALSE} := by decide\n",
    "v": f"Theorem falseControl : {FALSE}.\nProof. reflexivity. Qed.\n",
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(args, work):
    check(digest(args.vsix) == BUNDLE and digest(args.worker) == WORKER, "Unexpected Rocq bundle")
    with zipfile.ZipFile(args.vsix) as z:
        for member in z.infolist():
            if member.filename.startswith("extension/wasm-bin/"):
                z.extract(member, work)
    for ext, control in CONTROLS.items():
        file = HERE / f"Bridge.{ext}"
        source = file.read_text(encoding="utf-8")
        check(not re.search(r"\b(sorry|sorryAx|admit|Admitted|axiom|Axiom|Parameter|native_decide|unsafe|opaque)\b", source),
              "Unexpected proof shortcut")
        check("saved true false true false true = 18" in source, "Missing true witness")
        check(re.findall(r"(?mi)^theorem (\w+)", source) == THEOREMS, "Theorem list")
        (work / file.name).write_bytes(file.read_bytes())
        (work / f"Reject.{ext}").write_text(source + "\n" + control, encoding="utf-8")

    def run(cmd, log, code=0):
        proc = subprocess.run(cmd, cwd=work, text=True, capture_output=True, timeout=205)
        (args.logs / log).write_text(proc.stdout, encoding="utf-8")
        if proc.stderr:
            (args.logs / (log + ".stderr")).write_text(proc.stderr, encoding="utf-8")
        check(proc.returncode == code, (proc.stdout + proc.stderr)[-1400:])
        return proc.stdout.strip()

    def rocq(name):
        r = json.loads(run([args.node, args.worker.resolve(), work / "extension/wasm-bin", f"{name}.v"], f"{name}.rocq.json"))
        check(r["completed"] and r["version"]["coq"] == "9.1.0", "Incomplete Rocq run")
        return r

    lean_version = run([args.lean, "--version"], "lean.version")
    node_version = run([args.node, "--version"], "node.version")
    lean = run([args.lean, "-j1", "Bridge.lean"], "Bridge.lean.log")
    axioms = {}
    for name in THEOREMS:
        lines = [line for line in lean.splitlines() if line.startswith(f"'{name}' ")]
        check(len(lines) == 1, lean)
        if lines[0] == f"'{name}' does not depend on any axioms":
            axioms[name] = []
        else:
            check(lines[0] == f"'{name}' depends on axioms: [propext]", lines[0])
            axioms[name] = ["propext"]
    check(len(lean.splitlines()) == len(THEOREMS), lean)
    proof = rocq("Bridge")
    diagnostics = proof["diagnostics"]
    check(all(x["severity"] >= 3 for x in diagnostics), [x for x in diagnostics if x["severity"] < 3][:5])
    lines = (work / "Bridge.v").read_text(encoding="utf-8").splitlines()
    closed = [lines[d["line"]-1] for d in diagnostics if d["message"] == "Closed under the global context"]
    check(closed == [f"Print Assumptions {name}." for name in THEOREMS], "Rocq assumption reports")
    for name in THEOREMS:
        check(any(d["message"] == f"{name} is defined" for d in diagnostics), f"Missing Rocq theorem {name}")
    bad = run([args.lean, "-j1", "Reject.lean"], "Reject.lean.log", 1)
    check(bad.count("error:") == 1 and "is false" in bad and FALSE in bad, bad)
    errors = [d["message"] for d in rocq("Reject")["diagnostics"] if d["severity"] < 3]
    check(len(errors) == 2 and 'Unable to unify "19" with "saved true false true false true"' in errors[0]
          and "in proof falseControl" in errors[1], errors)
    return {
        "scope": "Fixed 5-bit instance. Five minutes for preparation. Savings in 10,000 KRW. Integer equivalents of the independent-draw success criterion and deadline.",
        "formal": "PROVED_FOR_SPEC",
        "source_sha256": {name: digest(HERE / name) for name in ["Bridge.lean", "Bridge.v", "verify.py"]},
        "issue_sha256": digest(args.issue),
        "false_control": FALSE,
        "lean": {"version": lean_version, "status": "CHECKED", "axioms": axioms, "control": "REJECTED",
                 "diagnostic": "decide: " + FALSE + " is false"},
        "rocq": {"version": proof["version"], "node": node_version, "vsix_sha256": BUNDLE,
                 "worker_sha256": WORKER, "status": "CHECKED", "closed_under_global_context": THEOREMS,
                 "control": "REJECTED", "diagnostics": errors},
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--issue", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--logs", type=Path, required=True)
    cli.add_argument("--lean", default="lean")
    cli.add_argument("--node", default="node")
    cli.add_argument("--vsix", type=Path, required=True)
    cli.add_argument("--worker", type=Path, required=True)
    args = cli.parse_args()
    check(args.issue.is_file() and not args.out.exists(), "Check input and output paths")
    args.logs.mkdir(exist_ok=False, parents=True)
    with tempfile.TemporaryDirectory(dir=args.logs.resolve()) as tmp:
        report = verify(args, Path(tmp))
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Both provers accepted all ten theorems and rejected the incorrect ACE savings.")


if __name__ == "__main__":
    main()
