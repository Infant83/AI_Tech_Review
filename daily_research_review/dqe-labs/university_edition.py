"""Assemble the local university edition after TeX review and kernel execution."""
import argparse
import ast
from fractions import Fraction
from html.parser import HTMLParser
from importlib.metadata import version
import json
import math
from pathlib import Path
import subprocess
import sys
import re
import shutil
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile, ZIP_DEFLATED

import nbformat
from course import here, sha
from faculty_notebooks import build, lecture
from university_web import landing, preview


def require(value, item):
    if not value:
        raise ValueError(f"Check failed for {item}")


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def formal_checks(out):
    folder = here/'formal'
    receipt = read(folder/'review.json')
    require(receipt["formal"] == "PROVED_FOR_SPEC", "scope")
    names = set(receipt['lean']['axioms'])
    require(len(names) == 29 and names == set(receipt['rocq']['closed_under_global_context']), "claims")
    for tool in ['lean','rocq']:
        require(receipt[tool]['control'] == 'REJECTED' and receipt[tool]['status'] == 'CHECKED',tool)
    required = {'Flag.lean','Flag.v','cases.py','verify.py'}
    require(set(receipt["source_sha256"]) == required, 'proof sources')
    for name, digest in receipt["source_sha256"].items():
        require(sha(folder/name)==digest, name)
    for name in sorted(required | {'README.md','review.json'}):
        (out/'formal').mkdir(exist_ok=True)
        shutil.copyfile(folder/name, out/'formal'/name)
    replay = receipt['model_replay']
    require(len(replay)==24 and sum(x['rows'] for x in replay.values())==76,'scope of replay')
    return replay


def workbook(path, evidence, u, case, notes, sdk, solved):
    proof = read(evidence/(path.stem+'.json'))
    qmod = path.with_suffix('.qmod')
    require(proof['sha256']==sha(path) and proof['qmod_sha256']==sha(qmod),path)
    wanted = float(Fraction(case['solution' if solved else 'starter']))
    require(proof['sdk']==sdk and abs(proof['flag']-wanted)<1e-9, path)
    require(proof['tested']==(['answer'] if solved else ['starter','wrong','correct']), path)
    nb = nbformat.read(path,as_version=4)
    nbformat.validate(nb)
    current = build(nbformat.v4.new_notebook(),u,notes,solved,sdk)
    def content(b):
        return [(c.id,c.cell_type,c.source,c.metadata) for c in b.cells]
    require(content(current)==content(nb),f'stale notebook {path}')
    codes = [c for c in nb.cells if c.cell_type=='code']
    require([c.execution_count for c in codes]==list(range(1,1+proof['cells'])),path)
    outputs = [o for c in codes for o in c.outputs]
    require(all(o.output_type in ('display_data','stream') and o.get("name")!='stderr' for o in outputs),path)
    native = qmod.read_text(encoding='utf-8')
    require(native in ''.join(o.get('text','') for o in outputs),qmod)
    probs = ast.literal_eval(re.search(r'prepare_state\((\[[^\]]+\])', native)[1])
    rotations = re.findall(r'control\s*\(row\s*==\s*(\d+)\)\s*\{\s*RY\(([-+0-9.eE]+),\s*flag\)',native)
    require([int(i) for i,_ in rotations]==list(range(len(u.rows))) and len(probs)==len(u.rows),qmod)
    svg, = [o.data['image/svg+xml'] for o in outputs if o.output_type=='display_data']
    plot = ElementTree.fromstring(svg)
    for e in plot.iter():
        require(e.tag.split('}')[-1] in ['svg','g','text','rect','title'] and
                not any(a.lower().startswith('on') or 'href' in a for a in e.attrib), 'SVG')
    bars = plot.findall('.//{*}rect')[1:]
    require(len(bars)==2*len(u.rows),path)
    for i,(label,p,z) in enumerate(u.rows):
        expected = z if solved or i!=u.fix else 0
        require(math.isclose(probs[i],p,abs_tol=1e-14) and
                abs(math.sin(float(rotations[i][1])/2)**2-expected)<1e-12,qmod)
        for j,v in enumerate((p,p*expected)):
            require(abs(float(bars[2*i+j].attrib['width'])/370-v)<1e-12,(path,label))
    preview(path,nb,u,solved)
    return {k:proof[k] for k in ('file','sdk','cells','flag','tested','sha256','qmod_sha256')}


class Links(HTMLParser):
    def __init__(self,path):
        super().__init__()
        self.path=path

    def handle_starttag(self,tag,attrs):
        if tag!='a':
            return
        link = urlsplit(dict(attrs).get('href',''))
        require((link.scheme=='https' and link.netloc) or
                (not link.scheme and not link.netloc and not link.path.startswith('/')),self.path)
        if link.scheme or not link.path:
            return
        target = (self.path.parent/link.path).resolve()
        require(target.is_file() and target.is_relative_to(self.root),target)


def zip_checked(out,files,suffix):
    archive = out.with_name(out.name+suffix+'.zip')
    with TemporaryDirectory(dir=out.parent) as temp:
        staging = Path(temp)/archive.name
        with ZipFile(staging,'w',compression=ZIP_DEFLATED) as z:
            for f in files:
                z.write(f,out.name+'/'+f.relative_to(out).as_posix())
        with ZipFile(staging) as z:
            require(len(z.namelist())==len(files) and z.testzip() is None,archive)
        staging.replace(archive)
    print(archive.name, len(files),sha(archive))


def assemble(out, evidence, reviewed, tex_digest):
    sdk = version('classiq')
    require(sha(out/'tex/main.pdf')==tex_digest,'PDF review')
    # Rebuild only the TeX sources. A reviewed PDF must travel with its own inputs.
    with TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(here/'faculty_tex/generate.py'), '--out', tmp],check=True)
        for src in Path(tmp).rglob('*'):
            if src.is_file():
                require(sha(src)==sha(out/'tex'/src.relative_to(tmp)),src.name)
    require(len(list((out/'tex/lectures').glob('*.tex')))==24,'chapters')
    require(len(list((out/'tex/figures').glob('*.tex')))==24,'figures')
    reviews = {r['issue']:r for r in read(reviewed)}
    notes = read(here/'teaching.json')
    replay = formal_checks(out)
    for name in ['README.md','QUALITY.md','requirements.txt']:
        shutil.copyfile(here/'university'/name,out/name)
    for line in (out/'requirements.txt').read_text().splitlines():
        name, pin = line.split("==")
        require(version(name)==pin, line)
    readme = (out/'README.md').read_text(encoding='utf-8')
    howto = readme[readme.index("## JupyterLab"):readme.index("TeX 조판은")]
    howto = howto.replace("원호는 같은 폴더의 **exercise.pdf**다.", "원문 PDF가 필요하면 전체 교재 꾸러미의 같은 강의 폴더에서 찾는다.")
    (out/'JUPYTER.md').write_text("# DQE · JupyterLab\n\n"+howto.rstrip()+"\n",encoding='utf-8')
    report = []
    for i in range(1,25):
        u = lecture(i)
        case = replay['dqe'+u.num]
        home = out/'notebooks'/u.num
        model = (here/'models' if i!=24 else out/'tex/wind') / case['model']
        require(sha(model)==case['sha256'] and case['fix']==u.fix and case['rows']==len(u.rows),model)
        for name, digest in case.get("qmod",{}).items():
            require(sha(out/'tex/wind'/name)==digest,name)
        require(u.issue['public_reviewed'] and reviews[u.issue['id']]['issue_sha256']==sha(u.pdf),u.pdf)
        shutil.copyfile(u.pdf,home/'exercise.pdf')
        item = dict(num=u.num,issue=u.issue['id'],exercise_sha256=sha(u.pdf))
        for tag in ('lab','solution'):
            item[tag]=workbook(home/f'{u.num}-{tag}.ipynb',evidence,u,case,notes[u.num],sdk,tag=='solution')
        report.append(item)
    (out/'execution.json').write_text(json.dumps(report,indent=2)+'\n')
    landing(out,sdk)
    for page in out.rglob('*.html'):
        checker = Links(page)
        checker.root = out
        checker.feed(page.read_text(encoding='utf-8'))
    files = sorted(p for p in out.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
    allowed = {'.md','.tex','.qmod','.pdf','.ipynb','.json','.txt','.lean','.v','.py','.html'}
    for p in files:
        require(not p.is_symlink() and p.suffix in allowed and
                not any(s.startswith('.') for s in p.relative_to(out).parts),p)
        if p.suffix!='.pdf':
            text=p.read_text(encoding='utf-8')
            require(not any(s in text for s in ('/Users/','/private/','/home/','file://','@gmail.','mail.google.com','JUPYTER_TOKEN')),p)
    require(len([p for p in files if p.suffix=='.ipynb'])==48,'notebook count')
    manifest = out/'SHA256SUMS.txt'
    manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(out).as_posix()}\n' for p in files))
    zip_checked(out,files+[manifest],'')
    zip_checked(out,[p for p in files if out/'tex' in p.parents or p==out/'notebooks/24/exercise.pdf'],'-TeX')
    zip_checked(out,[p for p in files if p.suffix=='.ipynb' or
                     (p.suffix=='.qmod' and out/'notebooks' in p.parents) or p.name in ('requirements.txt','JUPYTER.md')],'-Jupyter')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('out',type=Path)
    cli.add_argument('--evidence',type=Path,required=True)
    cli.add_argument('--reviewed',type=Path,required=True)
    cli.add_argument('--tex-sha256',required=True)
    args = cli.parse_args()
    assemble(args.out.resolve(), args.evidence, args.reviewed, args.tex_sha256)
