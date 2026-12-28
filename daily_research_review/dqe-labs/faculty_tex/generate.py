"""Assemble the workbook locally from the original course and verified numerical models."""
from pathlib import Path
from math import sqrt, asin, sin, isclose
import shutil, sys, re, argparse, json, math
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent))
import course
records=(src/'lectures.txt').read_text().splitlines()
teaching=json.loads((src.parent/"teaching.json").read_text())
def save(path,s):
    (out/path).write_text(s.strip()+'\n',encoding='utf-8')
def fill(template,**kwargs):
    return re.sub(r'@(\w+)@',lambda m:str(kwargs[m[1]]),template)
def esc(s):
    tr={c:'\\'+c for c in '%#_&$'}
    tr.update({'~':r'\textasciitilde{}','²':r'$^{2}$','³':r'$^{3}$','×':r'$\times$','±':r'$\pm$',
               '√':r'$\surd$','−':r'$-$','≈':r'$\simeq$','≤':r'$\le$','→':r'$\to$','ℏ':r'$\hbar$',
               'λ':r'$\lambda$','θ':r'$\theta$','φ':r'$\phi$','π':r'$\pi$','<':r'$<$','>':r'$>$'})
    return re.sub(r'\^(\d+)',r'$^{\1}$',''.join(tr.get(x,x) for x in s))
def num(x):
    return f'{x:.7g}'
def axisnum(x):
    return f'{x:,.6g}'.replace(',',r'{,}')
def graph(c):
    vals=[x for _,x in c.bars]
    low=min(0,min(vals))
    high=max(0,max(vals))
    def pt(x): return f'{86*(x-low)/(high-low):.5f}'
    x0=pt(0)
    h=min(11,42/len(vals))
    ymax=(len(vals)-1)*h
    fig=[r'\begin{tikzpicture}[x=1mm,y=1mm,font=\small]',
        rf'\node[anchor=west,inner sep=0pt,font=\small\bfseries] at (0,{ymax+7.5}) {{{esc(c.axis)}}};']
    unit=10**math.floor(math.log10((high-low)/4))
    tick=unit*min([1,2,2.5,5,10],key=lambda z:abs((high-low)/(unit*z)-4))
    for j in range(math.ceil(low/tick),math.floor(high/tick)+1):
        x=tick*j
        fig.append(rf'\draw[cloud,line width=.55pt] ({pt(x)},-4)--({pt(x)},{ymax+4});')
        fig.append(rf'\node[below,font=\footnotesize,text=soft] at ({pt(x)},-4) {{$ {axisnum(x)} $}};')
    fig.append(rf'\draw[soft,line width=.7pt] ({x0},-4)--({x0},{ymax+4});')
    for j,(k,v) in enumerate(c.bars):
        y=ymax-h*j
        color='lagoon' if v>=0 else 'deep'
        fig+=[rf'\node[anchor=east,inner sep=0pt] at (-3,{y}) {{{esc(k)}}};',
              rf'\draw[cloud,line width=0.3pt] (0,{y})--(86,{y});',
              rf'\fill[{color}] ({x0},{y-1.65}) rectangle ({pt(v)},{y+1.65});',
              rf'\node[anchor=east,inner sep=0pt] at (109,{y}) {{$ {axisnum(v)} $}};']
        if v==0:
            fig.append(rf'\fill[ink] ({x0},{y}) circle(.65mm);')
    fig.append(r'\end{tikzpicture}')
    return '\n'.join(fig)
def ref(c):
    if c.i==24:
        return r'\textbf{DQE 2026-12-28}\quad 풍력발전의 하루 전 입찰\qquad\code{../notebooks/24/exercise.pdf}'
    return rf'\href{{{course.base}{c.src}}}{{\textbf{{DQE {c.date}}}\quad {esc(c.issue["title"])}}}'
def chapter_data(c,exact):
    goal,math,choice=records[(c.i-1)*3:c.i*3]
    rows=[]
    for j,(name,p,z) in enumerate(c.rows):
        theta=2*asin(sqrt(z))
        assert isclose(sin(theta/2)**2,z,abs_tol=1e-13)
        marker=r'\textbf{'+str(j)+'*}' if j==c.fix else str(j)
        rows.append(rf'{marker}& {esc(name)} & $ {num(p)} $ & $ {num(z)} $ & $ {num(theta)} $ & $ {num(p*z)} $ \\')
    return dict(n=c.num,date=c.date,title=esc(c.title),concept=esc(c.concept),
        goal=esc(goal),choice=esc(choice),math=math,tasks='\n'.join(r'\item '+esc(k) for k in c.tasks),
        derive='\n'.join(r'\step{'+str(j+1)+'} '+esc(k)+r'\par' for j,k in enumerate(c.derive)),
        rows='\n'.join(rows),fix=c.fix,exact=exact,source=ref(c),locator=esc(teaching[c.num]["source"].split(". ")[0].rstrip(".")+".").replace("①","1").replace("②","2"),
        zero=(r'$p_i=0$인 행의 $z_i$는 회로 설정값이다. 이 행이 관측되지 않으므로 조건부 빈도를 구할 수 없다.' if any(p==0 for k,p,z in c.rows) else ''),
        theta=num(c.theta),before=num(c.starter),delta=num(c.extra),after=num(c.a),
        **{name:esc(getattr(c,name)) for name in ('hook','given','caption','labtask','labanswer','encoding','extension','solution','limit')})
def chapter(c):
    save(f'figures/{c.num}.tex',graph(c))
    sol=(c.lab/'solution.qmod').read_text()
    pattern=rf'control \(row == {c.fix}\) \{{\s+RY\(([^,]+), flag\);\s+\}}'
    exact=re.search(pattern,sol)[1]
    assert isclose(float(exact),c.theta,abs_tol=1e-13)
    assert float(re.search(pattern,(c.lab/'starter.qmod').read_text())[1])==0.
    txt=fill((src/'unit.tex').read_text(),**chapter_data(c,exact))
    save(f'lectures/{c.num}.tex',txt)
wind=course.wind
preamble,body=(wind/'reports/notes.tex').read_text().split(r'\begin{document}')
preamble=preamble[:preamble.index(r'\setmainhangulfont')]+r'''\IfFontExistsTF{Asta Sans}{
  \setmainhangulfont{Asta Sans}[BoldFont={Asta Sans Bold}]
  \setsanshangulfont{Asta Sans}[BoldFont={Asta Sans Bold}]
}{\IfFontExistsTF{Noto Sans CJK KR}{
  \setmainhangulfont{Noto Sans CJK KR}\setsanshangulfont{Noto Sans CJK KR}
}{\setmainhangulfont{UnDotum}\setsanshangulfont{UnDotum}}}
'''+preamble[preamble.index(r'\definecolor'):]
preamble=preamble.replace('bookmarks=false','bookmarks=true,bookmarksopen=true').replace('풍력 입찰과 양자 진폭 추정','양자계산과 의사결정 · 실습 강의노트')
preamble=preamble[:preamble.index(r'\lhead')] + (src/'style.tex').read_text()+preamble[preamble.index(r'\renewcommand\headrule'):]
def make_wind():
    shutil.copy2(wind/'reports/curve.tex',out/'figures/curve.tex')
    for f in ['wind_starter.qmod','wind_solution.qmod','wind_reference.py']:
        shutil.copy2(c.lab/f,out/'wind'/f)
    s=body[body.index(r'\chap{'):body.index(r'{\footnotesize\color{soft}ATRL')]
    for a,b in [
        (r'\chap{도입',r'\chap{24강'),
        ('수업 흐름 \\enspace 45분','학습 목표'),
        ('기댓값과 확률을 아는 독자를 위한 실습이다. 손계산 10분, 회로와 Qmod 실습 20분, 측정 결과 토론 15분으로 진행한다. 2쪽부터 풀이가 시작된다.',r'입찰 순위와 금액 정밀도를 따로 평가하고 마감을 지키는 계산법을 고른다. \code{24-lab.ipynb}로 먼저 실습하고 \code{24-solution.ipynb}로 대조한다.'),
        ('7쪽에서','마지막 토론에서'),('4쪽의 회전각','다음 쪽의 회전각'),('5쪽은','앞의 표본 실험은'),
        ('실습 ZIP을 풀고 파일이 있는 폴더에서 시작하자.',r'교재 소스의 \code{wind} 폴더에서 시작하자.'),
        ('../lab/wind_solution.qmod','wind/wind_solution.qmod'),('{curve.tex}','{figures/curve.tex}'),
        ('문제에서 가정한 96','원호에서 가정한 96')]:
        s=s.replace(a,b)
    prefix=r'''\clearpage\renewcommand\unitname{24강 \quad 풍력 입찰과 진폭 추정}
\phantomsection\label{ch24}\pdfbookmark[0]{24강 풍력 입찰과 진폭 추정}{lecture24}
'''
    save('lectures/24.tex',prefix+s+r'{\footnotesize '+ref(c)+'\\par}')

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=course.root/'output/DQE-University/tex')
    ap.add_argument('--sample',type=int,choices=range(1,25))
    args=ap.parse_args()
    out=args.out.resolve()
    for d in [out/'lectures',out/'figures',out/'wind']:
        d.mkdir(parents=True,exist_ok=True)
    assert len(records)==23*3
    shutil.copy2(src/'README-tex.md',out/'README.md')
    save('style.tex',r'\RequirePackage{fix-cm}'+'\n'+preamble)
    c=course.get(24)
    make_wind()
    links=[]
    for i in range(1,25):
        z=course.get(i)
        if i<24:
            chapter(z)
        name=esc(z.concept) if i<24 else '풍력 입찰과 진폭 추정'
        links.append(rf'\tocitem{{{z.num}}}{{{name}}}{{{z.date[5:].replace("-",".")}}}')
    save('contents.tex','\n'.join(links))
    save('introduction.tex',(src/'introduction.tex').read_text())
    units=[args.sample] if args.sample else range(1,25)
    toc='' if args.sample else r'\input{introduction}'
    save('main.tex',r'''\input{style}
\begin{document}
\renewcommand{\figurename}{그림}
\color{ink}
'''+toc+'\n'+'\n'.join(rf'\input{{lectures/{i:02}}}' for i in units)+'\n\\end{document}')
