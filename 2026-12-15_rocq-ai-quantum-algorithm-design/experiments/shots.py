"""Illustrative RMSE for |0+>. Run Python 3 with --out DIR to redraw the two SVGs."""
import math
from fractions import Fraction as F
from pathlib import Path
from html import escape
import argparse

# For |0+> each of XX, YY and ZZ has mean zero and variance 1.
# Independent samples, N/3 per axis. All errors in the chart use |J| as the unit.
axes_num = 3 * 3
p = F(1,4)  # P(11) in the Bell readout
e = F(1,100)  # Independent flip of the binary event "11 vs other", once per shot
q = p*(1-e) + (1-p)*e
bias = -4*(q-p)
bell_num = 16*q*(1-q)
cross = (axes_num-bell_num)/(bias*bias)
assert (q,bias,bell_num,cross)==(F(255,1000), F(-2,100), F(30396,10000),14901)
assert cross.denominator==1 and cross%3==0
M = int(cross)

def separate(n):
    return math.sqrt(axes_num/n)

def joint(n):
    return math.sqrt(float(bell_num/n + bias*bias))

assert separate(M)==joint(M)
assert separate(M-3)>joint(M-3) and separate(M+3)<joint(M+3)

navy,muted,teal,copper,rule,paper='#122D40','#445D68','#086964','#95451E','#C0CEC9','#FBFAF6'
font = "Arial, 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif"
W,H=800,528
L,T,R,B=108,135,733,413
x0,x1=300,90000
y0,y1=.008,.21
def X(n): return L + (R-L)*math.log(n/x0)/math.log(x1/x0)
def Y(y): return B - (B-T)*math.log(y/y0)/math.log(y1/y0)

def render(lang,folder):
    ko=lang=='ko'
    title='에너지 추정 오차 (RMSE) / |J|' if ko else 'Energy RMSE / |J|'
    desc=('상태 |0+⟩에 대한 예시 계산. 가로축은 총 준비 횟수 N, 세로축은 에너지 추정 오차를 |J|로 나눈 값이고 양쪽 모두 로그 눈금이다. 11과 나머지 결과가 1%의 확률로 뒤바뀌면 벨 측정의 오차는 0.02에 수렴한다. N이 14,901을 넘으면 잡음 없이 세 축을 각각 측정할 때 오차가 더 작다.' if ko else
          'Illustrative calculation for |0+⟩. Both axes are logarithmic. With a 1% independent flip of the binary flag for 11, the Bell estimator approaches an RMSE of 0.02 in units of |J|. Beyond 14,901 preparations, separate noiseless measurements of the three axes have less error.')
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" lang="{lang}" aria-labelledby="title desc" font-family="{font}">',
         f'<title id="title">{escape(title)}</title>',f'<desc id="desc">{escape(desc)}</desc>',
         f'<rect width="{W}" height="{H}" fill="{paper}"/>',
         f'<rect x="28" y="24" width="8" height="35" fill="{teal}"/>']
    def text(x,y,s,sz=26,wt=500,fill=navy,a="middle"):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{a}" fill="{fill}" font-size="{sz}" font-weight="{wt}">{escape(s)}</text>')
    def path(d,fill=navy,sw=2,dash=None,cap='round'):
        pat=f' stroke-dasharray="{dash}"' if dash else ''
        svg.append(f'<path d="{d}" fill="none" stroke="{fill}" stroke-width="{sw}" stroke-linecap="{cap}" stroke-linejoin="round"{pat}/>')
    def line(x,y,u,v,fill=rule,sw=2,dash=None,cap='round'):
        path(f'M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}',fill,sw,dash,cap)
    text(54,54,title,33 if ko else 36,700,navy,'start')
    text(771,53,'예시 계산 · |0+⟩' if ko else 'Illustrative model · |0+⟩',27,600,muted,'end')
    line(33,98,83,98,teal,6)
    text(99,107,'세 축 개별 측정 · 무잡음' if ko else 'Three axes, no noise',27,600,teal,'start')
    line(415,98,465,98,copper,6,'16 12')
    text(481,107,'벨 측정 · 1% 판별 오류' if ko else 'Bell, 1% flag error',27,600,copper,'start')

    for v in (.2,.1,.05,.02,.01):
        line(L,Y(v),R,Y(v),rule,1.5)
        text(L-15,Y(v)+9,f'{v:.2f}',26,500,muted,'end')
    for n in (300,1200,6000,30000,90000):
        line(X(n),T,X(n),B,rule,1.5)
        text(X(n),B+35,f'{n:,}',26,500,muted)
    line(L,T,L,B,muted,2.4)
    line(L,B,R,B,muted,2.4)
    limit=Y(float(abs(bias)))
    line(L,limit,R,limit,copper,2.4,'2 7')
    svg.append(f'<rect x="{L+10}" y="{limit+9:.2f}" width="{251 if ko else 181}" height="34" fill="{paper}"/>')
    text(L+18,limit+35,'벨 측정의 극한값 0.02' if ko else 'Bell limit 0.02',26,600,copper,'start')

    # The displayed samples use integer N divisible by three. Keep dense points
    # near the origin and log-spaced points elsewhere, including the crossover.
    ns=sorted({x0,x1,M}|{3*round(x0*(x1/x0)**(j/300)/3) for j in range(301)})
    assert all(n%3==0 for n in ns)
    for f,col,dash in [(separate,teal,None),(joint,copper,'14 12')]:
        path('M'+' L'.join(f'{X(n):.2f} {Y(f(n)):.2f}' for n in ns),col,5.8,dash)
    x,y=X(M),Y(separate(M))
    line(x,y-9,x,y-72,navy,2.6)
    text(x,y-83,'N = 14,901',31,700,navy)
    svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="9" stroke="{paper}" stroke-width="3.5" fill="{navy}"/>')
    text(W/2,501,'총 상태 준비 횟수 N  (두 축 모두 로그 눈금)' if ko else 'Total preparations N  (both axes logarithmic)',28,600)
    svg.append('</svg>')
    (folder/f'shots-{lang}.svg').write_text('\n'.join(svg)+'\n',encoding='utf-8')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=Path('.'))
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    print(f'flag probability {float(q):.3f}; bias in units of J {float(bias):.2f}; scaled variance {float(bell_num):.4f}')
    for n in (x0,M,x1):
        print(n,separate(n),joint(n))
    for lang in ('ko','en'): render(lang,args.out)
