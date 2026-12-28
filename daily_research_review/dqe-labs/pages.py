"""Four-page classroom notes. All marks drawn from the lesson models, in PDF points."""
from pathlib import Path
import os,re,math,sys,subprocess
from functools import lru_cache
from itertools import groupby
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from course import get,fmt,base
K=Path(os.environ.get('DQE_KO_FONTS',str(Path.home()/'Library/Fonts')))
L=Path(os.environ['DQE_LATIN_FONTS']) if 'DQE_LATIN_FONTS' in os.environ else Path(subprocess.check_output(['kpsewhich','DejaVuSans.ttf'],text=True).strip()).parent
for k,name in [('ko',K/'NanumGothic-Regular.ttf'),('kb',K/'NanumGothic-Bold.ttf'),('ke',K/'NanumGothic-ExtraBold.ttf'),('eq',L/'DejaVuSans.ttf'),('eb',L/'DejaVuSans-Bold.ttf'),('code',L/'DejaVuSansMono.ttf')]:
    pm.registerFont(TTFont(k,str(name)))
def font(ch,face):
    for f in [face,'eb' if face in ('kb','ke') else 'eq','ko']:
        if ord(ch) in pm.getFont(f).face.charToGlyph:return f
    raise ValueError(f'No glyph {ch} ({ord(ch):x})')
@lru_cache(maxsize=16384)
def parts(s,face):
    return [(f,''.join(run)) for f,run in groupby(s,lambda c:font(c,face))]
def width(s,size,face='ko'):
    return sum(pm.stringWidth(t,f,size) for f,t in parts(str(s),face))
def wrap(s,w,size,face='ko'):
    lines=[];cur=''
    for word in s.split():
        if width(word,size,face)>w: raise ValueError('Text too wide '+word)
        if cur and width(cur+' '+word,size,face)>w:lines.append(cur);cur=''
        cur=(cur+' '+word).strip()
    if cur:lines.append(cur)
    return lines
ink='#103143';teal='#006F66';faint='#E7F4F1';muted='#43606D';line='#C6DBD9';paper='#FFFFFF';orange='#9B471C';sand='#FFF2E6';back='#F1F5F7'
W,H=A4
prep='https://docs.classiq.io/qmod-reference/library-reference/core-library-functions/prepare_state_and_amplitudes/prepare_state_and_amplitudes'
ctrl='https://docs.classiq.io/qmod-reference/language-reference/statements/control'
ry='https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.RYGate'
execute='https://docs.classiq.io/user-guide/execution'
class Pages:
    def __init__(self,path,title):
        self.c=Canvas(str(path),pagesize=A4,invariant=1,pageCompression=1)
        self.c.setTitle(title);self.c.setAuthor('ATRL · AEDAUT')
        self.c.setCreator('ATRL DQE Labs');self.c.setSubject('Classiq Qmod')
    def text(self,x,y,s,size=11,face='ko',color=ink,align='left',maxw=None):
        c=self.c;s=str(s);w=width(s,size,face)
        if maxw and w>maxw:
            size*=maxw/w
            if size<7.4:raise ValueError(('font size',size,s))
            w=maxw
        if align=='right':x-=w
        if align=='mid':x-=w/2
        assert x>15 and x+w<W-15 and 18<y<822,(s,x,y,w,size)
        c.setFillColor(HexColor(color))
        for f,run in parts(s,face):
            c.setFont(f,size);c.drawString(x,H-y,run);x+=pm.stringWidth(run,f,size)
    def rect(self,x,y,w,h,color,r=0):
        self.c.setFillColor(HexColor(color));self.c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)
    def rule(self,x,y,x2,y2,color=line,lw=0.65):
        self.c.setLineWidth(lw);self.c.setStrokeColor(HexColor(color));self.c.line(x,H-y,x2,H-y2)
    def paragraph(self,y,s,x=47,w=501,size=11,lead=18,face='ko',color=ink,cap=100):
        lines=wrap(s,w,size,face)
        while len(lines)>cap and size>9.6:
            size-=.2;lines=wrap(s,w,size,face)
        if len(lines)>cap:raise ValueError((s,cap,len(lines)))
        for l in lines:
            self.text(x,y,l,size,face,color)
            y+=lead
        return y
    def tag(self,y,label):
        self.text(47,y,label,13.1,'ke',teal)
    def box(self,y,height,tag,s,cap=3):
        self.rect(46,y,503,height,faint,7)
        self.text(60,y+20,tag,10.5,'ke',teal)
        self.paragraph(y+40,s,x=60,w=473,size=10.4,lead=16,cap=cap)
    def link(self,x,y,label,url,size=9.2):
        self.text(x,y,label,size,'kb',teal)
        w=width(label,size,'kb');self.rule(x,y+2,x+w,y+2,teal,.45)
        self.c.linkURL(url,(x,H-y-3,x+w,H-y+size+1),relative=0,thickness=0)
        return x+w+15
    def start(self,u,n,label,title):
        self.text(47,36,'ATRL',11,'eb',teal);self.text(96,36,'DQE 실습   /   '+u.num,10,'ke')
        self.text(548,36,f'{u.date}     ·     CLASSIQ  QMOD',8.4,'eb',muted,'right')
        self.rule(47,48,548,48,teal,1.15)
        self.text(47,80,label,10.7,'ke',teal)
        self.text(47,118,title,23,'ke',maxw=501)
        self.rule(47,789,548,789)
        self.text(47,809,'Agentic Tech Review Letters    /    '+u.date+'   원문     ·     2026-12-29   강의',8.4,'kb',muted)
        self.text(548,809,f'{n}    /    4',9,'eb',teal,'right')
    def chart(self,u,y,h):
        self.rect(46,y,503,h,back,6)
        self.text(59,y+22,u.axis,10.2,'ke',muted)
        vals=[v for _,v in u.bars];hi=max(0,*vals);lo=min(0,*vals)
        assert hi>lo
        def xpos(n):return 204+(n-lo)/(hi-lo)*266
        hstep=(h-46)/len(vals)
        self.rule(xpos(0),y+33,xpos(0),y+h-13,muted,.85)
        for j,(lab,v) in enumerate(u.bars):
            cy=y+33+hstep*(j+.5);left,right=sorted([xpos(0),xpos(v)])
            self.text(59,cy+3.5,lab,9.8,'kb',ink,maxw=92)
            col=teal if v>=0 else orange
            if v:self.rect(left,cy-min(6,hstep*.28),right-left,min(12,hstep*.56),col)
            self.text(xpos(v)+(6 if v>=0 else -6),cy+3.2,fmt(v,6),9.4,'kb',col,'left' if v>=0 else 'right',maxw=63 if v>=0 else 49)
        return y+h
    def lesson(self,u):
        self.start(u,1,'수업을 시작하며   /   문제와 예상',u.title)
        y=self.paragraph(155,u.hook,size=12.3,lead=21,face='kb',cap=4)
        y+=19;self.tag(y,'계산에 쓸 조건')
        y=self.paragraph(y+26,u.given,size=11.1,lead=18.4,cap=8)
        y+=16;self.tag(y,'첫 판단을 적어 보자')
        for i,t in enumerate(u.tasks):
            y+=29
            self.rect(47,y-13,23,21,faint,4);self.text(58.5,y+1,str(i+1),10,'eb',teal,'mid')
            y=self.paragraph(y,t,81,463,11.1,17.9,'kb',cap=3)
            self.rule(81,y+13,547,y+13);y+=21
        assert y<677,(u.num,y,'p1')
        self.box(682,80,'수업 순서    /    35분 제안','손계산 10분 → 해설과 그림 5분 → Qmod 실습 15분 → 조건 변경 5분. 원문과 강의 모두 1쪽에 문제, 2쪽부터 해설이 있다. 3쪽의 실습에서는 확률과 각도에 주의하자.',2)
        self.c.showPage()
        self.start(u,2,'01    /    풀이와 비교',u.concept)
        y=153
        for i,row in enumerate(u.derive):
            self.text(47,y,f'0{i+1}',10,'eb',teal)
            y=self.paragraph(y,row,78,469,10.95,17.8,cap=6)+10
        self.rect(47,y-5,501,42,ink,5)
        self.text(297.5,y+21,u.formula,14.3,'kb',paper,'mid',477)
        top=y+56
        height=min(211,662-top)
        assert height>=max(109,46+len(u.bars)*16),(u.num,height,'p2')
        end=self.chart(u,top,height)
        self.paragraph(end+20,'그림 1    '+u.caption,size=9.9,lead=15.7,color=muted,cap=4)
        self.link(47,759,'원문 문제와 해설  ↗',base+'archive/'+u.issue['file'])
        self.link(185,759,'원호의 연구 배경과 참고문헌  ↗',base+u.src)
        self.c.showPage()
        self.start(u,3,'02    /    Classiq Qmod 실습','측정 결과에 어떤 의미를 담을까?')
        y=self.paragraph(152,u.encoding,size=10.95,lead=17.6,cap=6)
        y+=8
        self.rect(47,y,501,25,ink,2)
        for x,s in [(63,'row'),(115,'행의 뜻'),(348,'선택 확률 p'),(521,'조건부 확률 z')]:
            self.text(x,y+16,s,9.55,'kb',paper,'left' if x<300 else 'right')
        for j,(label,p,z) in enumerate(u.rows):
            y+=25
            self.rect(47,y,501,25,faint if j==u.fix else (back if j%2==0 else '#FAFCFC'))
            self.text(67,y+16,str(j),10,'eb',teal)
            self.text(115,y+16,label,10,'kb',maxw=143)
            self.text(348,y+16,fmt(p,9),10,'kb',ink,'right')
            self.text(521,y+16,fmt(z,9),10,'kb',ink,'right')
        y+=47
        self.paragraph(y,'표 1    색칠한 행의 각도를 채운다. p = 0인 행의 z는 회로 설정이며 표본에서 추정할 수 없다.',size=9.4,lead=15,color=muted,cap=1)
        y+=31;self.tag(y,'회전각을 라디안으로 계산하자')
        y=self.paragraph(y+23,'행을 확률 p로 준비하면 각 진폭은 √p다. 표시 큐비트 flag를 0으로 준비하고, 해당 행에서만 Y축으로 θ만큼 회전한다. 이때 1이 나올 확률 z는 sin²(θ/2)다. 0부터 π 사이에서 θ = 2 arcsin(√z)를 쓴다.',size=10.55,lead=16.9,cap=4)
        y+=4
        self.rect(47,y,501,56,ink,5)
        self.text(61,y+21,f'control (row == {u.fix}) {{ RY(0.0, flag); }}',11.2,'code',paper)
        self.text(61,y+41,'python3 check.py my.qmod --check --shots 4096 --seed 28',10,'code','#B8F2E3')
        y+=77
        y=self.paragraph(y,f'starter.qmod를 my.qmod로 복사한다. row == {u.fix}의 RY 첫 인수에 각도를 소수점 아래 9자리 이상으로 넣는다. prepare_state의 오차 인수는 그대로 둔다. 파일을 저장하고 같은 폴더에서 위 명령으로 검사한다.',size=10.35,lead=16.5,cap=4)
        assert y<=644,(u.num,y,'p3')
        self.box(647,95,'측정 전에 예상하자',u.labtask,4)
        self.text(47,765,'예상 각도 θ  ______________           예상 P(flag = 1)  ______________           관측 K  __________ / 4,096',9.8,'kb',muted)
        self.c.showPage()
        self.start(u,4,'03    /    검산과 응용','같은 조건에서 결과를 비교하자')
        y=self.paragraph(151,u.labanswer,size=10.8,lead=17.4,cap=6)
        self.rect(47,y+3,501,103,back,6)
        self.text(61,y+23,f'row = {u.fix}     ·     θ = {u.theta:.12f} rad     ·     p × z = {fmt(u.extra,9)}',11,'ke')
        for j,(name,val) in enumerate([('시작',u.starter),('완성',u.a)]):
            cy=y+47+j*23
            self.text(61,cy+4,name,10,'kb')
            self.rect(108,cy-5,300,10,'#D8E3E6')
            if val:self.rect(108,cy-5,val*300,10,teal if j else muted)
            self.text(531,cy+3,fmt(val,10),10,'kb',ink,'right')
        y=self.paragraph(y+125,'그림 2    두 회로에서 표시가 1일 확률. 막대의 왼쪽 끝은 0, 바탕의 오른쪽 끝은 1이다. 모든 행의 p × z를 더하면 이론값을 얻는다. 4,096회 중 표시가 1인 횟수 K를 4,096으로 나눠 비교하자.',size=9.55,lead=15.8,color=muted,cap=3)
        self.tag(y+9,'실험에서 판단할 수 있는 범위')
        y=self.paragraph(y+32,u.limit,size=10.65,lead=17.2,cap=5)
        self.tag(y+9,'조건 하나를 바꾸면')
        y=self.paragraph(y+32,u.extension,size=10.8,lead=17.5,face='kb',cap=4)+4
        y=self.paragraph(y,u.solution,size=10.55,lead=17.1,cap=6)
        assert y<675,(u.num,y,'p4')
        self.rule(47,680,548,680)
        x=self.link(47,701,'Classiq · 상태 준비',prep)
        x=self.link(x,701,'조건부 연산',ctrl);x=self.link(x,701,'실행 안내',execute);self.link(x,701,'IBM · Y축 회전',ry)
        self.paragraph(723,'강의용 모형과 로컬 모의 측정이다. SDK 1.42.0에서 모델 생성과 내보내기를 대조했다. 원격 합성과 실제 양자 장치 실행은 하지 않았다. 원문과 논문 출처는 2쪽 아래에서 확인할 수 있다.',size=9.2,lead=14.5,color=muted,cap=2)
        self.text(47,765,'ATRL 편집부(AEDAUT)    /    AI 집필·독립 검산    /    OpenAI Codex · GPT-6.3 Astra · Ultra',9,'kb',muted)
        self.c.showPage();self.c.save()

if __name__=='__main__':
    for i in (list(map(int,sys.argv[1:])) or range(1,24)):
        u=get(i)
        u.dest.mkdir(exist_ok=True,parents=True)
        Pages(u.dest/'notes.pdf',u.title).lesson(u)
        print(u.num,u.title)
