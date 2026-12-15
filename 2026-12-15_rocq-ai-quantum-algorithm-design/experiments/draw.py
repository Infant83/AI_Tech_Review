"""Generate the four localized SVGs. Pass the directory containing search.py and simulate.py."""
from pathlib import Path
from html import escape
from fractions import Fraction as F
import argparse
import runpy

W = 800
paper, white, navy, muted = '#FBFAF6', '#FFFFFF', '#122D40', '#445D68'
teal, copper, rule = '#086964', '#95451E', '#C0CEC9'
sea, clay = '#E0F0EA', '#F8E5D5'
font = "Arial, 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif"
serif = "Georgia, 'Times New Roman', serif"

def rect(x,y,w,h,color,r=0):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')

def path(d,col=navy,sw=3,fill="none"):
    parts.append(f'<path d="{d}" fill="{fill}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')

def line(x,y,u,v,col=rule,sw=2):
    path(f'M{x} {y}L{u} {v}',col,sw)

def circle(x,y,r,color,stroke="none",sw=0):
    parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{sw}"/>')

def txt(x,y,s,size=30,weight=500,col=navy,a="middle",i=False):
    face = f' font-family="{serif}" font-style="italic"' if i else ''
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{col}" font-size="{size}" font-weight="{weight}"{face}>{escape(s)}</text>')

def start(lang, height, title, desc):
    parts.clear()
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" lang="{lang}" role="img" aria-labelledby="title desc" font-family="{font}">')
    parts.append(f'<title id="title">{escape(title)}</title>')
    parts.append(f'<desc id="desc">{escape(desc)}</desc>')
    rect(0,0,W,height,paper)
    rect(28,28,8,35,teal)
    txt(54,57,title,36,700,navy,'start')

def save(folder,fname):
    parts.append('</svg>')
    (folder/fname).write_text('\n'.join(parts)+'\n', encoding='utf-8')

def bell(lang,rows,folder):
    ko = lang == 'ko'
    title = '벨 측정으로 구하는 두 스핀의 에너지' if ko else 'Two-spin energy in the Bell basis'
    desc = ('첫 큐비트를 제어 비트로 CNOT을 적용하고, 첫 큐비트에 아다마르 게이트를 적용한 뒤 두 큐비트를 Z 기저에서 측정한다. 00, 01, 10에는 +J를, 11에는 −3J를 부여한다.' if ko else
            'Apply CNOT from qubit 1 to 2, then Hadamard on qubit 1. Measure both in the Z basis. Assign +J to 00, 01 and 10, and −3J to 11.')
    start(lang,640,title,desc)
    # Top wire controls CX. Classical output lines after Z measurements are double.
    for k,y in enumerate((143,225)):
        txt(28,y+10,('큐비트 ' if ko else 'Qubit ')+str(k+1),29,600,navy,'start')
        line(149,y,529,y,navy,3.6)
        rect(480,y-31,98,62,teal,8)
        txt(501,y+11,'Z',31,700,white)
        path(f'M524 {y+10}a21 21 0 0 1 42 0',white,2.8)
        line(545,y+12,557,y-16,white,3)
        circle(545,y+12,3.2,white)
        for d in (-4,4):
            line(578,y+d,652,y+d,teal,3)
        path(f'M650 {y-10}l15 10 -15 10Z',teal,2,teal)
        txt(711,y+12,'ab'[k],44,700,teal,i=True)
    txt(231,101,'CNOT',25,700,muted)
    line(231,143,231,225,navy,4)
    circle(231,143,12,navy)
    circle(231,225,22,paper,navy,4)
    line(210,225,252,225,navy,4)
    line(231,204,231,246,navy,4)
    rect(342,112,62,62,navy,7)
    txt(373,155,'H',34,700,white)
    txt(529,101,'측정' if ko else 'Measure',25,700,teal)
    txt(711,101,'결과' if ko else 'Bit',25,700,teal)
    xs=(104,250,382,514,680)
    rect(28,283,744,54,navy)
    for x,s in zip(xs,('ab','XX','YY','ZZ','에너지' if ko else 'Energy')):
        txt(x,320,s,30 if s!='ab' else 33,700,white,i=(s=='ab'))
    for j,vals in enumerate(rows):
        y=337+52*j
        is11=j==3
        rect(28,y,744,52,clay if is11 else white)
        if not is11:
            rect(590,y,182,52,sea)
        if j>0:
            line(29,y,771,y,rule,1.5)
        txt(xs[0],y+37,f'{j:02b}',32,700,copper if is11 else teal)
        for x,v in zip(xs[1:4],vals):
            txt(x,y+37,'+1' if v==1 else '−1',32,500)
        txt(xs[-1],y+37,'−3J' if sum(vals)==-3 else '+J',34,700,copper if is11 else teal)
    for x in (180,590):
        line(x,337,x,545,rule,1.5)
    line(29,545,771,545,navy,2)
    txt(33,605,'평균 에너지' if ko else 'Mean energy',29,600,muted,'start')
    txt(755,606,'J [1 − 4 P(11)]',41,700,navy,'end')
    save(folder,'bell-'+lang+'.svg')

def oracle(lang,results,amps,folder):
    ko=lang=='ko'
    title='보조 큐비트의 복구와 101의 검출 확률' if ko else 'How the ancilla affects P(101)'
    desc=('세 회로 모두 확산 직전에 따로 측정하면 101의 확률은 1/8이다. 데이터를 한 번 확산하면 101을 표시하고 보조 큐비트를 복구했을 때 25/32, 복구를 생략했을 때 13/32, 111을 표시하고 복구했을 때 1/32이다. 복구를 생략하면 100과 101에서만 보조 큐비트가 1로 남는다.' if ko else
          'Separate runs stopped before diffusion all give 1/8 for 101. One diffusion on the data gives 25/32 when 101 is marked and the ancilla restored, 13/32 without restoration, and 1/32 if 111 is marked and the ancilla restored. Without restoration, the ancilla remains 1 only for 100 and 101.')
    start(lang,704,title,desc)
    # Each row has a common denominator of 32, including the pre-diffusion control.
    x0,pitch=264,12
    def bars(y,counts,control=False):
        j=0
        for n,c in zip((*counts,32-sum(counts)),(muted if control else teal,copper,'#DAE2DF')):
            for _ in range(n):
                x=x0+j*pitch
                rect(x,y-15,pitch-1.9,30,c,1.2)
                if c==copper:
                    path(f'M{x+1} {y+5}l8 -10',white,2)
                j+=1
        assert j==32
    txt(28,111,'확산 전 · 세 회로 모두' if ko else 'Before · all three',25,600,muted,'start')
    bars(102,[4,0],True)
    txt(769,113,'1/8',32,700,muted,'end')
    line(29,143,771,143,rule,2)
    txt(28,182,'데이터를 한 번 확산한 뒤' if ko else 'After one diffusion on the data',30,700,navy,'start')
    txt(771,182,'P(101)',30,700,navy,'end')
    rowlabels=(('101 표시 · 복구','101 표시 · 복구 생략','111 표시 · 복구') if ko else
               ('101 · restore w','101 · skip undo','111 · restore w'))
    for j,(label,counts) in enumerate(zip(rowlabels,results)):
        y=222+58*j
        if j==1: rect(16,y-27,768,54,clay,5)
        color=copper if j==1 else navy
        txt(28,y+10,label,26 if ko else 28,700 if j==1 else 600,color,'start')
        bars(y,counts)
        txt(769,y+11,str(sum(counts))+'/32',33,700,color,'end')
    line(29,376,771,376,rule,2)
    txt(28,421,'복구를 생략했을 때의 진폭' if ko else 'Amplitudes without uncomputation',32,700,copper,'start')
    txt(28,461,'확산 직전 · 단위 1/√8' if ko else 'Before diffusion · units of 1/√8',26,600,muted,'start')
    x=148
    rect(x+5*64-29,477,58,146,clay,4)
    for k in range(8):
        txt(x+k*64,508,f'{k:03b}',25,700,copper if k==5 else muted)
    line(634,478,634,623,rule,2)
    txt(708,471,'확산 후' if ko else 'After',26,600,muted)
    txt(708,508,'P(101, w)',27,700,navy)
    for w in (0,1):
        y=546+52*w
        c=teal if w==0 else copper
        txt(28,y+10,f'w = {w}',28,700,c,'start')
        for k,v in enumerate(amps[w]):
            if v:
                rect(x+k*64-25,y-20,50,40,c,6)
            txt(x+k*64,y+10,{0:'0',1:'+1',-1:'−1'}[v],28,600 if v else 400,white if v else muted)
        txt(708,y+11,str(results[1][w])+'/32',32,700,c)
    line(29,636,771,636,rule,2)
    txt(28,680,'두 확률의 합' if ko else 'Sum over w',28,600,muted,'start')
    txt(770,681,'9/32 + 4/32 = 13/32',34,700,navy,'end')
    save(folder,'oracle-'+lang+'.svg')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('examples',type=Path)
    ap.add_argument('--out',type=Path,default=Path('.'))
    args=ap.parse_args()
    # Compute all displayed signs and probabilities directly from the two demos.
    search=runpy.run_path(str(args.examples/'search.py'))
    rows=list(zip(*search['inspect'](('CX12','H1'))))
    assert [sum(r) for r in rows]==[1,1,1,-3]
    assert all((x,y,z)==((-1)**a,-(-1)**(a+b),(-1)**b)
               for i,(x,y,z) in enumerate(rows) for a,b in [divmod(i,2)])
    sim=runpy.run_path(str(args.examples/'simulate.py'))
    results=[]
    for label in ('clean','dirty','wrong'):
        psi=sim['oracle'](label)
        assert sim['probabilities'](psi)==[F(1,8)]*8
        if label=='dirty': amps=(psi[::2],psi[1::2])
        after=sim['diffuse'](psi)
        nums=[after[2*0b101+w]**2*4 for w in (0,1)]
        assert all(z.denominator==1 for z in nums)
        results.append([int(z) for z in nums])
    assert results==[[25,0],[9,4],[1,0]]
    args.out.mkdir(parents=True,exist_ok=True)
    for lang in ('ko','en'):
        bell(lang,rows,args.out)
        oracle(lang,results,amps,args.out)

parts=[]
if __name__=='__main__':
    main()
