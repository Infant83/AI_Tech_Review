"""Data contract shared by the Qmod, PDF and web renderers."""
import hashlib
import json
import math
import runpy
from pathlib import Path
from types import SimpleNamespace

here = Path(__file__).resolve().parent
root = here.parents[1]
base = 'https://infant83.io/AI_Tech_Review/'
# The first teaching edition is frozen by ID. A backdated supplement must not
# renumber notebooks, change replay cases, or make the first course unbuildable.
roster = json.loads((root/'scripts/dqe_lab_registry.json').read_text(encoding='utf8'))
docs = [json.loads((root/'archive/entries'/(key+'.json')).read_text(encoding='utf8'))
        for key, reg in sorted(roster.items(), key=lambda item:item[1]['number']) if reg['number'] <= 24]
assert len(docs)==24 and len({x['id'] for x in docs})==24
wind = here.parent/'2026-12-28_dqe-lecture-wind'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fmt(n, digits=7):
    return f'{n:.{digits}g}'.replace('e-0','e-').replace('e+0','e+').replace('-','−')

def get(i):
    issue=docs[i-1]
    date=issue['date']
    num=f'{i:02}'
    suffix=issue['id'].removeprefix(date+'-daily-quantum-exercise').lstrip('-')
    suffix=suffix+'/' if suffix else ''
    src=f'briefings/exercises/{date}/'+suffix
    slug='dqe-wind-bids' if i==24 else 'dqe-'+date
    ident='2026-12-28-dqe-wind-bids-notes-ko' if i==24 else '2026-12-29-dqe-'+date.replace('-','')+'-notes-ko'
    folder=wind if i==24 else here/'units'/date
    meta=dict(num=num,i=i,date=date,src=src,issue=issue,slug=slug,ident=ident,folder=folder,
              dest=folder/'dist',lab=folder/'lab',pdf=root/'archive'/issue['file'])
    if i==24:
        entry=json.loads((root/'archive/entries'/(ident+'.json')).read_text())
        return SimpleNamespace(**meta,title=entry['title'],title_en=entry['title_en'],
                               hook=entry['summary'],hook_en=entry['summary_en'])
    item=json.loads((here/'lessons'/f'{num}.json').read_text(encoding='utf-8'))
    path=here/'models'/f'{num}.py'
    data=runpy.run_path(str(path))
    bars,rows,fix=(data[k] for k in ['bars','rows','fix'])
    assert len(bars) in range(2,7) and all(math.isfinite(v) for k,v in bars)
    assert len(rows) in (2,4) and all(0<=p<=1 and 0<=z<=1 for k,p,z in rows)
    assert math.isclose(sum(p for k,p,z in rows),1.,rel_tol=1e-12)
    assert 0<=fix<len(rows) and rows[fix][1]*rows[fix][2]>0
    assert len(item['tasks'])==len(item['derive'])==3
    a=sum(p*z for k,p,z in rows)
    repaired=rows[fix][1]*rows[fix][2]
    starter=sum(p*z for j,(k,p,z) in enumerate(rows) if j!=fix)
    assert math.isclose(a,starter+repaired,abs_tol=1e-14)
    return SimpleNamespace(**meta,**item,model=path,bars=bars,rows=rows,fix=fix,
        a=a,starter=starter,extra=repaired,theta=2*math.asin(math.sqrt(rows[fix][2])))
