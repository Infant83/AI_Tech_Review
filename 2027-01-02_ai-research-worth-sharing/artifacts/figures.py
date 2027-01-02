"""Generate the bilingual figures from published counts and the local CSV."""
import csv
from pathlib import Path
from math import cos, acos, pi
from html import escape

art = Path(__file__).resolve().parent
data = {(int(r['N']),float(r['shift'])): (round(float(r['chern'])),float(r['sampled_gap_eV']))
        for r in csv.DictReader((art.parent/'experiment'/'qwz.csv').open()) if r['series']=='offset'}
ink, blue, rust, rule = '#17384d','#126964','#a33f1c','#bbcbc8'

def start(height, title):
    global parts
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height}" viewBox="0 0 840 {height}" lang="{lang}"><title>{escape(title)}</title>',
    '<style>text{font-family:Arial,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;font-variant-numeric:tabular-nums}.num{font-family:Georgia,"Times New Roman",serif}</style>',
    '<rect width="100%" height="100%" fill="#f7f4eb"/>']
def save(name):
    (art/f'{name}-{lang}.svg').write_text('\n'.join(parts+['</svg>','']))
def tx(x,y,t,s=25,c=ink,b=500,a='middle',style=''):
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{c}" font-size="{s}" font-weight="{b}" class="{style}">{escape(str(t))}</text>')
def line(x,y,i,j,c=rule,w=1):
    parts.append(f'<path d="M{x} {y} L{i} {j}" stroke="{c}" stroke-width="{w}"/>')
def dot(x,y,r,c,edge='none',w=1):
    parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{edge}" stroke-width="{w}"/>')
def t(k,e): return k if lang=='ko' else e

def families():
    # Arlt et al., Results and discussion. Whole target families, not raw proposals.
    start(340,t('처음 세 크기와 그다음 두 크기','Three examples and two larger tests'))
    for col,(x,label,n) in enumerate([(146,t('목표 계열','Target families'),20),(423,t('세 크기까지 일치','Matched all three'),12),(690,t('다음 두 크기도 일치','Matched two more'),6)]):
        if col: line(x-132,24,x-132,308)
        tx(x,43,label,25,ink,650)
        tx(x,112,n,66,blue if col==2 else ink,500,'middle','num')
        for i in range(20):
            cx,cy=x+(i%5-2)*38,146+34*(i//5)
            if i>=n:
                dot(cx,cy,10,'none','#adbbb6',1.6)
            elif col==2 and i>=4:
                dot(cx,cy,13,'#e99a6f',rust,2)
                dot(cx,cy,5,rust)
            else:
                dot(cx,cy,11,[ink,'#376f7f',blue][col])
        tx(x,304,[t('후보 800~2,500개','800–2,500 each'),t('8개 계열 탈락','8 fell short'),t('기존 4 · 신규 2','4 known · 2 new')][col],24,ink if col<2 else rust,600)
    save('fourth')

def patch(cx,cy,shift):
    # Plot actual contours of the direct gap near Γ from H = d·σ, m = −1.95.
    step=2*pi/12
    scale=56/step
    m=-1.95
    parts.append(f'<clipPath id="panel{shift}"><rect x="{cx-183}" y="{cy-69}" height="138" width="366" rx="5"/></clipPath><g clip-path="url(#panel{shift})">')
    for gap,color in [(3.88,'#c6dcd9'),(3.4,'#d4e3dd'),(2.8,'#e5e9df'),(2.2,'#f1ebd9'),(1.6,'#fae3c4'),(1.1,'#ffce9f'),(.73,'#f5a474'),(.5,'#e77946'),(.3,'#b84f27'),(.16,'#76311c')]:
        xmax=acos(((gap/2)**2-m*m-2-2*m)/(2*m+2))
        points=[]
        for i in range(81):
            x=xmax*cos(pi*i/80)
            y=acos(min(1,max(-1,((gap/2)**2-m*m-2-2*m*cos(x))/(2*m+2*cos(x)))))
            points.append((cx+x*scale,y*scale))
        poly=' '.join(f'{x:.2f},{cy+d*y:.2f}' for d,pts in [(1,points),(-1,reversed(points))] for x,y in pts)
        parts.append(f'<polygon points="{poly}" fill="{color}"/>')
    coords=[(i+shift/2)*56 for i in range(-4,5)]
    for x in coords:
        line(cx+x,cy-100,cx+x,cy+100,'#7c918e',1.25)
        line(cx-200,cy+x,cx+200,cy+x,'#7c918e',1.25)
    for x in coords:
        for y in coords:
            if abs(x)<190 and abs(y)<79:dot(cx+x,cy+y,6.4,ink,'white',1.45)
    parts.append('</g>')

def grids():
    start(436,t('원점을 포함한 격자와 반 칸 이동한 격자','Grids through and around the origin'))
    for s,x in enumerate([220,620]):
        tx(x,34,[t('원점에 표본이 있다','Point at the origin'),t('원점이 네 점 사이에 있다','Origin between four points')][s],25,ink,650)
        patch(x,120,s)
    tx(420,219,t('짙은 점은 표본 · 붉은 중심은 두 띠가 가장 가까운 곳','Dark dots are samples. The bands are closest at the red center.'),23,ink,500)
    line(26,235,814,235,ink,1.8)
    labels=[t('한 변의 점 수','Points per side'),t('천 수  ·  원점 포함','C  ·  through origin'),t('천 수  ·  반 칸 이동','C  ·  shifted'),t('간격 (eV) · 원점 포함','Gap  ·  origin (eV)'),t('간격 (eV) · 반 칸 이동','Gap  ·  shifted (eV)')]
    for i,label in enumerate(labels):
        y=[264,305,341,383,419][i]
        tx(33,y,label,24,[ink,blue,rust,blue,rust][i],650,'start')
        for j,n in enumerate([8,12,16,32,64]):
            x=326+j*106
            if i==0: val=str(n)
            else:
                v=data[n,(i-1)%2/2][int(i>2)]
                val=('+'+str(v) if v>0 else '0') if i<=2 else f'{v:.3f}'
            if i==2 and val=='0':dot(x,y-8,17,'#f8d3b4')
            tx(x,y,val,25, [ink,blue,rust,blue,rust][i],600)
    for y in [275,352]:line(26,y,814,y)
    save('grid')

for lang in ['ko','en']:
    families()
    grids()
