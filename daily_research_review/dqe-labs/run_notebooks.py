"""Run each delivered notebook in a new kernel. Save only public learning outputs."""
import argparse
import hashlib
import json
from tempfile import TemporaryDirectory
from traitlets.config import Config
from pathlib import Path
import re
from xml.etree import ElementTree
import nbformat
from nbclient import NotebookClient
from faculty_notebooks import lecture

# Require a local kernel, with no external network access from the tutorial.
OFFLINE = """
import sys as _sys
def _check(event,args):
    if event == 'socket.connect' and isinstance(args[1], tuple) and args[1][0] not in ('127.0.0.1','::1','localhost'):
        raise RuntimeError("outbound network disabled")
_sys.addaudithook(_check)
"""


def run(path, sdk):
    raw = nbformat.read(path, as_version=4)
    nbformat.validate(raw)
    u = lecture(int(path.name[:2]))
    fixed = "solution" in path.name
    kept = len(raw.cells)
    if not fixed:
        # Test the student's actual rerun path from my_z through the final cell.
        # These synthetic attempts must never be saved in a learner's notebook.
        start = next(i for i,c in enumerate(raw.cells) if c.source.startswith("my_z = None"))
        target = float(u.rows[u.fix][2])
        assert target > 0 and u.rows[u.fix][1] > 0
        for value in (0.0, target):
            for c in raw.cells[start:kept]:
                if c.cell_type != "code":
                    continue
                code = c.source.replace("my_z = None", "my_z = " + repr(value))
                raw.cells.append(nbformat.v4.new_code_cell(code))
    # Prepend to the first cell and restore its exact source afterwards.
    first = next(cell for cell in raw.cells if cell.cell_type == "code")
    original = first.source
    first.source = OFFLINE + "\n" + original
    with TemporaryDirectory(dir="/tmp" if Path("/tmp").is_dir() else None) as ipc:
        config = Config()
        if Path("/tmp").is_dir():
            config.KernelManager.transport = "ipc"
            config.KernelManager.ip = str(Path(ipc) / "kernel")
        NotebookClient(raw, timeout=70, kernel_name="python3", allow_errors=False, config=config,
                       record_timing=False, resources={'metadata': {'path': str(path.parent)}}).execute()
    first.source = original
    if not fixed:
        replay = raw.cells[kept:]
        middle = len(replay)//2
        for part, expected in [(replay[:middle], "다시 계산해"), (replay[middle:], "회전 복원 성공")]:
            texts = "".join(o.get("text","") for c in part for o in c.outputs)
            assert expected in texts, texts
        raw.cells = raw.cells[:kept]
    codes = [c for c in raw.cells if c.cell_type == "code"]
    assert [c.execution_count for c in codes] == list(range(1,1+len(codes)))
    outputs = [out for c in codes for out in c.outputs]
    text = "".join(out.get("text", "") for out in outputs)
    assert not any(out.get("name") == "stderr" or out.output_type == "error" for out in outputs), text
    assert "Classiq SDK "+sdk in text and "qfunc main" in text
    native = text[text.index("qfunc main"):].split("\n}\n",1)[0] + "\n}\n"
    svg, = [out.data['image/svg+xml'] for out in outputs if "image/svg+xml" in out.get("data", {})]
    el = ElementTree.fromstring(svg)
    assert el.tag.endswith('svg') and 'script' not in svg.lower()
    wanted = sum(w*z for i,(_,w,z) in enumerate(u.rows) if fixed or i!=u.fix)
    actual = float(re.search(r'P\(flag=1\) = (\S+)',text)[1])
    assert abs(actual - wanted)<1e-9, (actual,wanted)
    assert len(el.findall('.//{*}rect')) == 1 + 2*len(u.rows)
    assert all(w > 0 or label+'   P(행,1)=0.00000000   P(1|행)=관측 불가' in text
               for label,w,z in u.rows)
    if not fixed:
        assert '시작 모형' in text
    else:
        assert '수정 후' in text
    # No execution timings, private kernel paths or session identifiers.
    raw.metadata = dict(kernelspec=dict(name='python3',display_name='Python 3',language='python'),
                        language_info=dict(name='python',version='3.12'))
    for c in codes:
        c.metadata.pop("execution",None)
    nbformat.validate(raw)
    saved = nbformat.writes(raw)
    assert not any(k in saved for k in ['/Users/','/private/','@gmail.', 'file://', 'client_secret','JUPYTER_TOKEN'])
    path.write_text(saved+"\n",encoding="utf-8")
    return raw, native, dict(file=path.name, sdk=sdk, cells=len(codes), flag=actual,
                             tested=['answer'] if fixed else ['starter', 'wrong', 'correct'],
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("folder", type=Path)
    cli.add_argument("--numbers", nargs="+", type=int, default=range(1,25))
    cli.add_argument("--version",required=True)
    cli.add_argument("--proof", type=Path,required=True)
    args=cli.parse_args()
    args.proof.mkdir(exist_ok=True, parents=True)
    for i in args.numbers:
        for tag in ["lab","solution"]:
            path = args.folder / f"{i:02}" / f"{i:02}-{tag}.ipynb"
            nb, native, record = run(path.absolute(), args.version)
            path.with_suffix(".qmod").write_text(native,encoding="utf-8")
            record["qmod_sha256"] = hashlib.sha256(native.encode()).hexdigest()
            (args.proof / f"{path.stem}.json").write_text(json.dumps(record,indent=2)+"\n")
            print(path.stem, record["flag"], flush=True)
