"""Prepare one reviewed DQE lecture at a time, with no dependency on a collected book."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from dqe_lab_registry import REGISTRY, FILES, resolve, read_registry
from dqe_topics import TOPICS
from archive_documents import _reject_symlink_components


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read(path):
    _reject_symlink_components(path)
    return path.read_bytes()


def checked(ok, name):
    if not ok:
        raise ValueError(f"Review required for {name}")


def write(path, blob):
    _reject_symlink_components(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.is_file() and path.read_bytes() == blob:
        return
    with NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)


def encoded(data):
    return (json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()


def archive_files(num, wind=False, notebook_only=False):
    files = {'exercise.pdf','tex/main.pdf','tex/main.tex','README.md','requirements.txt',
             'index.html','start.html','solution.html'}
    for role in ['lab','solution']:
        files.update({f'{num}-{role}.ipynb',f'{num}-{role}.qmod'})
    if notebook_only:
        return files
    return files | ({'wind_reference.py'} if wind else {'model.py','check.py'})


def make_zip(folder, names, target):
    """Always enumerate reviewed inputs, never archive a working folder."""
    from io import BytesIO
    buffer = BytesIO()
    with ZipFile(buffer,'w') as package:
        for name in sorted(names):
            info=ZipInfo(name, (1980,1,1,0,0,0))
            info.external_attr = 0o100644 << 16
            package.writestr(info,read(folder/name),compress_type=ZIP_DEFLATED,compresslevel=9)
    write(target,buffer.getvalue())


def validate_zip(path, num, checker, pdf, issue, sdk):
    with ZipFile(path) as z:
        names=archive_files(num,checker=="wind",checker=="notebook")
        checked(set(z.namelist())==names and len(z.namelist())==len(names),path)
        checked(z.testzip() is None,path)
        checked(z.read('tex/main.pdf')==pdf and z.read('exercise.pdf')==issue,'PDF pair')
        checked(('classiq=='+sdk) in z.read('requirements.txt').decode().splitlines(),'Classiq version')
        for name in names:
            if name.endswith('.pdf'):
                continue
            content=z.read(name).decode('utf-8')
            checked(not any(token in content.lower() for token in [
                '/users/', '/private/', 'file://', 'mail.google.com', 'gmail.com',
                'client_secret', 'jupyter_token', '-----begin private key', 'localhost:']),name)
            if name.endswith('.html'):
                for link in re.findall(r'(?:src|href)="([^"]*)"',content):
                    checked(link.startswith('https://') or link.split('#')[0] in names,name+' '+link)
                checked('<script' not in content.lower(),name)
        for role in ('lab','solution'):
            stem=f'{num}-{role}'
            nb=json.loads(z.read(stem+'.ipynb'))
            cells=[c for c in nb['cells'] if c['cell_type']=='code']
            checked(cells and [c.get('execution_count') for c in cells]==list(range(1,len(cells)+1)),stem)
            outputs=[o for c in cells for o in c['outputs']]
            checked(all(o['output_type'] in ('stream','display_data') and o.get('name')!='stderr' for o in outputs),stem)
            stdout=''.join(''.join(o.get('text',[])) for o in outputs)
            checked('Classiq SDK '+sdk in stdout and z.read(stem+'.qmod').decode().strip() in stdout,stem)
            checked(any('image/svg+xml' in o.get('data',{}) for o in outputs),stem)
            if role=='lab':
                checked('시작 모형' in stdout and '회전 복원 성공' not in stdout,stem)


def validate_stage(stage):
    """Dry run can validate a single new or corrected lecture before registration."""
    rec_blob=read(stage/'record.json')
    record=json.loads(rec_blob)
    issue=record['issue_id']
    spec={key:record[key] for key in ['lecture_id','source','href','resources_sha256','number']}
    rows=read_registry()
    old=rows.get(issue)
    if old:
        for field in ('number','href','lecture_id','source'):
            checked(old[field]==spec[field],field)
    rows[issue]=spec
    resolve(rows)
    checked(record['checker'] in ('wind','rows','notebook'), 'checker')
    checked(issue in TOPICS, 'application, method and decision tags')
    original=read(ROOT/'archive/entries'/(issue+'.json'))
    doc=json.loads(original)
    lid=spec['lecture_id']
    entry=json.loads(read(ROOT/'archive/entries'/(lid+'.json')))
    checked(doc['series']=='daily-quantum-exercise' and doc['id']==issue and doc['public_reviewed'] is True,issue)
    checked(entry['series']=='lecture-notes' and entry['id']==lid and entry['public_reviewed'] is True,lid)
    checked(entry['file']=='files/'+lid+'.pdf' and all(entry[k] for k in ('title','title_en','summary','summary_en')),lid)
    checked(doc['date']==record['issue_date'] and digest(original)==record['entry_sha256'],issue)
    checked(re.fullmatch(r'files/[a-z0-9_-]+\.pdf',doc['file']),issue)
    issue_pdf=read(ROOT/'archive'/doc['file'])
    checked(digest(issue_pdf)==record['issue_sha256'],issue)
    dist=stage/'dist'
    data={f: read(dist/f) for f in FILES}
    for name, field in [('index.html','guide_ko'),('en/index.html','guide_en'),
                        ('notes.pdf','notes'),('resources.zip','resources')]:
        checked(digest(data[name])==record[field+'_sha256'],name)
    validate_zip(dist/'resources.zip',f"{spec['number']:02}",record['checker'],
                 data['notes.pdf'],issue_pdf,record['sdk'])
    for file in ['index.html','en/index.html']:
        html=data[file].decode()
        checked(all(x in html for x in ('resources.zip','notes.pdf','<details id="answer">','-lab.ipynb','-solution.ipynb',spec['href'])),file)
    return rec_blob, rows, spec, data, entry


def create_stage(stage, kit, issue, lid, sdk, checker):
    """Hash the reviewed per-issue source. No renumbering, release or publication."""
    rows=read_registry()
    checked(re.fullmatch(r"\d{4}-\d{2}-\d{2}-daily-quantum-exercise(?:-[a-z0-9]+)*",issue),issue)
    key=issue.replace('-daily-quantum-exercise','',1)
    spec=rows.get(issue,dict(lecture_id=lid,href=f'lectures/dqe-{key}/',
                           source=f'daily_research_review/dqe-labs/units/{key}/dist',
                           number=1+max((v['number'] for v in rows.values()),default=0)))
    checked(spec['lecture_id']==lid,lid)
    entry=read(ROOT/'archive/entries'/(issue+'.json'))
    doc=json.loads(entry)
    checked(re.fullmatch(r'files/[a-z0-9_-]+\.pdf',doc['file']),issue)
    dist=stage/'dist'
    num=f"{spec['number']:02}"
    make_zip(kit,archive_files(num,checker=='wind',checker=='notebook'),dist/'resources.zip')
    write(dist/'notes.pdf',read(kit/'tex/main.pdf'))
    rec=dict(spec,issue_id=issue,issue_date=doc['date'],entry_sha256=digest(entry),
             issue_sha256=digest(read(ROOT/'archive'/doc['file'])),checker=checker,sdk=sdk)
    for filename,key in [('index.html','guide_ko'),('en/index.html','guide_en'),
                         ('notes.pdf','notes'),('resources.zip','resources')]:
        rec[key+'_sha256']=digest(read(dist/filename))
    write(stage/'record.json',encoded(rec))


def register(stage, accepted=None):
    rec_blob,rows,spec,data,entry=validate_stage(stage)
    fingerprint=digest(rec_blob)
    if accepted is None:
        return fingerprint
    checked(accepted==fingerprint,stage)
    for name, blob in data.items():
        write(ROOT/spec['source']/name,blob)
    write(ROOT/'archive'/entry['file'],data['notes.pdf'])
    write(REGISTRY,encoded(rows))
    # Last operation. Missing or stale completion markers surface in the next reconciliation.
    write(HERE/'independent'/json.loads(rec_blob)['issue_id']/'record.json',rec_blob)
    return fingerprint


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',type=Path)
    cli.add_argument('--install-reviewed',metavar='RECORD_SHA256',
                     help='Install only this exact, previously inspected candidate in the current worktree')
    cli.add_argument('--prepare',type=Path,metavar='KIT')
    cli.add_argument('--issue')
    cli.add_argument('--lecture')
    cli.add_argument('--sdk')
    cli.add_argument('--checker',choices=['notebook','rows','wind'],default='notebook')
    args=cli.parse_args()
    if args.prepare:
        if args.install_reviewed or not all((args.issue,args.lecture,args.sdk)):
            cli.error('Use --prepare with --issue, --lecture and --sdk, separately from installation')
        create_stage(args.stage,args.prepare,args.issue,args.lecture,args.sdk,args.checker)
    print(register(args.stage,args.install_reviewed))
