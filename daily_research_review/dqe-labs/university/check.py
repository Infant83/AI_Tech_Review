"""Offline check of the numeric rotations in this exercise's Qmod template only."""
from argparse import ArgumentParser
from pathlib import Path
from math import sin, cos, asin, sqrt, pi, isfinite, isclose
import random
import re
from model import rows, fix

def compare(text):
    # Permit numeric edits to RY. Reject unrelated changes instead of silently ignoring them.
    pat = r'RY\(\s*([-+.\deE]+|pi)\s*,\s*flag\)'
    original = Path(__file__).with_name('solution.qmod').read_text(encoding='utf-8')
    if re.sub(pat,'RY(..., flag)',text).split()!=re.sub(pat,'RY(..., flag)',original).split():
        raise ValueError('Keep the template and edit only the RY angle. Use radians.')
    angles = [pi if s=='pi' else float(s) for s in re.findall(pat,text)]
    assert len(angles)==len(rows) and all(isfinite(a) for a in angles)
    matches = True
    joint = []
    for i,((label,p,z),theta) in enumerate(zip(rows,angles)):
        v = [sqrt(p)*cos(theta/2),sqrt(p)*sin(theta/2)]
        target = [sqrt(p*(1-z)), sqrt(p*z)]
        matches &= all(abs(a-b)<1e-7 for a,b in zip(v,target))
        joint.extend(a*a for a in v)
        print(f'{i}  {label}   p={p:.8g}   z(angle)={sin(theta/2)**2:.9g}   P(row,1)={joint[-1]:.9g}')
    assert isclose(sum(joint),1.0,abs_tol=1e-12)
    actual=sum(joint[1::2])
    expected=sum(p*z for _,p,z in rows)
    print(f'P(flag=1)={actual:.12g}    target={expected:.12g}')
    print('MATCH' if matches else 'CHECK ANGLE', '· row',fix)
    return joint,matches

if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--shots',type=int,default=0)
    ap.add_argument('--seed',type=int,default=28)
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    if not 0<=args.shots<=1000000:
        ap.error('Choose 0 to 1000000 shots')
    joint,ok=compare(args.file.read_text(encoding='utf-8'))
    if args.shots:
        obs=random.Random(args.seed).choices(range(len(joint)), weights=joint, k=args.shots)
        counts=[[obs.count(2*i),obs.count(2*i+1)] for i in range(len(rows))]
        k=sum(b for a,b in counts)
        print('Counts [flag=0,flag=1] by row',counts)
        print('K =',k,'  K/N =',k/args.shots)
    if args.check and not ok: raise SystemExit(1)
