"""Build the reviewed A4 brief from the accompanying edition files."""
import argparse,json,os,math,re
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor as color
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
for name in ('font','bold','symbols','output'):ap.add_argument('--'+name,required=True)
args=ap.parse_args()
a=json.loads((root/'reports_data.json').read_text())
refs=json.loads((root/'refs.json').read_text())
for k,name in [('K',args.font),('B',args.bold),('U',args.symbols)]:fm.registerFont(TTFont(k,name))
navy='#102D48';teal='#006E70';orange='#AD501B';ink='#19354A';slate='#435D72';pale='#EBF5F5';blue='#EDF3F8';gray='#CEDEE6';white='#FFFFFF'
W,H=A4;L=43;R=W-L;A=R-L
# Deterministic document timestamp at the editing checkpoint, UTC.
os.environ['SOURCE_DATE_EPOCH'] = str(1797259680)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('초전도 큐비트, 오류 정정, 반응 속도 추정과 원자 모형')
def rect(x,y,w,h,c,rad=0):
 doc.setFillColor(color(c));doc.roundRect(x,H-y-h,w,h,rad,fill=1,stroke=0)
def line(x,y,x1,y1,c=gray,w=.65):
 doc.setStrokeColor(color(c));doc.setLineWidth(w);doc.line(x,H-y,x1,H-y1)
def parts(s,k):
 buf='';kind=k
 for c in s:
  q=k if ord(c) in fm.getFont(k).face.charToGlyph else 'U'
  if ord(c) not in fm.getFont(q).face.charToGlyph:raise ValueError((c,ord(c)))
  if q!=kind and buf:yield kind,buf;buf=''
  buf+=c;kind=q
 if buf:yield kind,buf
def width(s,sz,k='K'):return sum(fm.stringWidth(t,ff,sz) for ff,t in parts(s,k))
def text(x,y,s,sz=10,k='K',c=ink,align='left',url=None):
 w=width(s,sz,k)
 if align=='right':x-=w
 if align=='center':x-=w/2
 assert x>=12 and x+w<W-11,(x,y,w,s)
 old=x;doc.setFillColor(color(c))
 for ff,t in parts(s,k):
  doc.setFont(ff,sz);doc.drawString(x,H-y,t);x+=fm.stringWidth(t,ff,sz)
 if url:doc.linkURL(url,(old,H-y-2.6,x,H-y+sz+1),relative=0,thickness=0)
 return x
def wrap(s,w,sz,k):
 out=[];ln=''
 for t in s.split():
  if ln and width(ln+' '+t,sz,k)>w:out.append(ln);ln=''
  assert width(t,sz,k)<=w,(t,w)
  ln=(ln+' '+t).strip()
 if ln:out.append(ln)
 return out
def para(s,y,sz=10.5,ld=17.0,k='K',c=ink,x=L,w=A,url=None):
 for t in wrap(s,w,sz,k):
  text(x,y,t,sz,k,c,url=url);y+=ld
 return y
def title(n,cat,name):
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 14     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
 text(L,72,cat,10,'B',teal)
 sz=min(23.5,23.5*A/width(name,23.5,'B'));text(L,106,name,sz,'B',navy)
 line(L,793,R,793);text(L,812,'Agentic Tech Review Letters    /    편집부 AEDAUT',8.2,'B',slate);text(R,812,'Daily Research Brief     '+str(n)+'  /  7',8.2,'B',teal,'right')
def head(y,t):
 text(L,y,t,13.7,'B',teal);return y+23
def end(n,y):
 print(n,round(y,1));assert y<788,(n,y);doc.showPage()
def box(s,y,accent=teal):
 lines=wrap(s,A-32,10,'K');h=len(lines)*15.6+21
 rect(L,y,A,h,pale,4);rect(L,y,3,h,accent)
 return para(s,y+19,10,15.6,'K',navy,L+15,A-32)+17
def doi(j):return 'https://doi.org/'+refs[j-1][-1]
title(1,'핵심 판단    /    12월 11–14일 조사 · 10일 누락 보완',a['title'])
y=para(a['summary'][0],139,12,19,'B',navy);y=para(a['summary'][1],y+6,10.6,17.4);y=box('우선 기획   |   '+a['plans'][0][0]+'  ·  에너지 이완이 커진 첫 순간과 주파수 편이가 남는 동안을 나눠 살피고, 같은 충격이 여러 차례의 오류 정정에 미치는 영향을 묻는다.',y+1)
y=head(y+12,'논문 네 편의 질문과 근거')
x0=[L+10,L+117,L+278];ww=[92,145,A-291]
rect(L,y-11,A,27,navy,3)
for i,t in enumerate(['연구 대상','핵심 질문','보고된 결과와 해석 범위']):text(x0[i],y+6,t,9.6,'B',white)
y+=16
for idx,row in enumerate(a['comparison']):
 h=19+max(len(wrap(t,ww[i],9.6,'B' if not i else 'K')) for i,t in enumerate(row))*14.8
 rect(L,y,A,h,blue if idx%2==0 else white)
 for i,t in enumerate(row):para(t,y+17,9.6,14.8,'B' if i==0 else 'K',teal if i==0 else ink,x0[i],ww[i],doi([1,4,5,6][idx]) if i==0 else None)
 y+=h;line(L,y,R,y)
y=head(y+30,'조사 범위');y=para(a['coverage'],y,9.6,14.8);y=para(a['context'],y+4,9.6,14.8,'K',slate)
end(1,y)
def chart(which,y):
 rect(L,y,A,160,blue,4);x=L+126;w=A-243
 def ticks(vals,lo,hi):
  for n in vals:
   xx=x+(n-lo)/(hi-lo)*w;line(xx,y+32,xx,y+132,gray,.6);text(xx,y+148,str(n),8.3,'K',slate,'center')
 def row(t,i):
  v=y+48+i*34;text(L+12,v+3,t,9.3,'B',navy);return v
 def dot(xx,yy):
  doc.setFillColor(color(navy));doc.circle(xx,H-yy,3.25,fill=1,stroke=0)
 if which=='gap':
  text(L+12,y+19,'설계 갭 차이 / h',9,'B',navy)
  for i,(t,c) in enumerate([('접합 양쪽',teal),('M1 경계',orange),('평균 주파수',navy)]):
   xx=x+i*92;rect(xx,y+12,8,7,c);text(xx+13,y+19,t,8.7,'B',c)
  text(R-12,y+19,'단위 GHz',8.7,'B',slate,'right');ticks([0,2,4,6,8,10],0,10)
  for i,(t,j,m,q) in enumerate([('No-JJ-GE',2.8,.2,4.185),('JJ-Only',10.,.1,5.252),('JJ&M1',7.,3.,5.207)]):
   v=row(t,i);rect(x,v-9,j*w/10,6.5,teal);rect(x,v+4,m*w/10,6.5,orange);dot(x+q*w/10,v+1)
   for dx,num,c in [(81,f'{j:.1f}',teal),(47,f'{m:.1f}',orange),(0,f'{q:.3f}',navy)]:text(R-13-dx,v+4,num,9,'B',c,'right')
 elif which=='parity':
  for i,(t,c) in enumerate([('일반 열거',slate),('대칭 적용',teal)]):
   xx=x+98*i;rect(xx,y+12,9,7,c);text(xx+13,y+19,t,9,'B',c)
  text(L+12,y+19,'물리 큐비트 수',9,'B',navy);text(R-12,y+19,'검사 대상 수',9,'B',slate,'right');ticks([0,90,180,270,360],0,360)
  for i,n in enumerate([5,7,9]):
   v=row(f'n = {n}',i);tot=3*n+9*n*(n-1)//2;rect(x,v-9,tot*w/360,7,slate);rect(x,v+3,3*n*w/360,7,teal)
   text(R-62,v+3,str(tot),10,'B',slate,'right');text(R-15,v+3,str(3*n),10,'B',teal,'right')
 elif which=='well':
  text(L+12,y+19,'역온도',9,'B',navy);text(x,y+19,'반응 플럭스의 최대 절대 차이 (%)',9,'B',teal);ticks([0,1,2,3,4],0,4)
  for i,(beta,t) in enumerate([(1,'3.4'),(5,'2.2'),(10,'0.95')]):
   v=row(f'β = {beta}',i);rect(x,v-6,float(t)*w/4,12,teal);text(R-16,v+4,t+'%',10,'B',navy,'right')
 else:
  text(L+12,y+19,'원자 모형',9,'B',navy);text(x,y+19,'밀도 (g/cm³)',9,'B',teal);text(R-10,y+19,'평균 ± 표준편차',9,'B',slate,'right');ticks([1.4,1.5,1.6,1.7,1.8],1.4,1.8)
  for i,(t,avg,sd) in enumerate([('TensorNet-MatQ',1.730986,.016756),('GRACE-2L-OAM',1.486143,.021320),('QET-MatQ',1.641347,.016071)]):
   v=row(t,i);m=x+(avg-1.4)/.4*w;d=sd/.4*w;line(m-d,v,m+d,v,teal,1.7)
   for z in [m-d,m+d]:line(z,v-4,z,v+4,teal,1.5)
   dot(m,v);text(R-10,v+3,f'{avg:.3f} ± {sd:.3f}',9.4,'B',navy,'right')
 return y+178
for n,r in enumerate(a['papers'],2):
 title(n,f"{r['kind']}     /     온라인 {r['date']}     [{r['ref']}]",r['title'])
 y=para(r['intro'],137);y=head(y+9,r['sub']);y=chart(r['chart'],y-7)
 y=para(r['cap'],y,9.1,13.8,'K',slate);y=para(r['p1'],y+8);y=head(y+10,r['sub2']);y=para(r['p2'],y);y=box(r['note'],y+4)
 y=para(r['scope'],y+1,9.1,13.5,'K',slate);text(L,y+6,'원논문   /   '+r['doi'],9.3,'B',teal,url=doi(r['ref']))
 end(n,y+10)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=para(a['plans'][0][1],139,11.4,18.6,'B',navy);y=head(y+14,'소자에서 논리 정보까지')
for i,s in enumerate(a['outline']):
 text(L,y+1,f'0{i+1}',11.8,'B',teal);y=para(s,y,10.6,17.4,'K',ink,L+33,A-33)+11
y=box('검토할 근거   |   19–203 μs는 논문 그림 4(d, h)의 이완·들뜸 반응을 맞춘 구간이다. 가장 낮은 에너지 구간의 JJ-Only 이완 결과는 잡음에 민감하다. 주파수의 회복을 비교한 그림 6(b)와 구분해 검토한다.',y)
y=head(y+17,'두 번째 기획    /    '+a['plans'][1][0]);y=para(a['plans'][1][1],y)
y=head(y+18,'외부 공유용 문안');y=para(a['external'],y,10.8,17.7)
y=head(y+13,'다음 조사에서 확인할 쟁점')
for s in a['watchlist']:
 text(L,y,'•',10,'B',teal);y=para(s,y,9.6,14.5,'K',ink,L+13,A-13)+4
end(6,y)
title(7,'근거와 판본    /    원제와 아래 자료명을 누르면 출처가 열립니다','어떤 결과를 어디까지 확인했나')
y=137
for j,(authors,title0,journal,key) in enumerate(refs,1):
 text(L,y,f'[{j}]',9.5,'B',teal);y=para(authors+', '+title0+', '+journal+'.',y,9.1,13.3,'K',ink,L+23,A-23,doi(j));text(L+23,y,'DOI   '+key,8.8,'B',teal,url=doi(j));y+=21
y=head(y+5,'공개 저자판과 관련 자료')
for t,url in [('접합 실험 v3 · 12월 11일','https://arxiv.org/abs/2603.13460v3'),('오류 정정 이론 v1 · 8월 6일','https://arxiv.org/abs/2608.06304v1'),('반응 속도 v2 · 6월 18일','https://arxiv.org/abs/2601.15523v2'),('전하 모형 v3 · 8월 15일','https://arxiv.org/abs/2511.07249v3'),('APS 해설 · 5월 4일','https://physics.aps.org/articles/v19/62'),('오류 정정 조건 · 정리 3.2','https://arxiv.org/abs/quant-ph/9604034'),('QET 그림 3 원자료','https://static-content.springer.com/esm/art%3A10.1038%2Fs43588-026-01074-x/MediaObjects/43588_2026_1074_MOESM4_ESM.xlsx'),('MatQ 학습 자료','https://huggingface.co/datasets/materialyze/matq'),('AIR 양자 머신러닝 리뷰','https://link.springer.com/article/10.1007/s10462-026-11744-x')]:
 if t.startswith('접합'):i=0
 col=i%3;xx=L+col*171
 text(xx,y,t,8.75,'B',teal,url=url);i+=1
 if i%3==0:y+=19
y=para('5월의 APS 해설은 선행연구 [3]에 관한 논평이다. [2]와 [3]은 초록 및 관련 해설을 대조했다. 공개 저자판 날짜는 모두 2026년이며 각 논문의 정식 온라인 공개일은 2–5쪽에 표시했다.',y+1,9.6,14.7)
y=head(y+8,'리뷰 선별과 검증 범위');y=para(a['air'],y,9.6,14.7)
y=para('그림은 모두 편집부가 보고값·공개 수치·식으로 새로 그린 리뷰 재구성이다. 원그림과 곡선은 복제하지 않았다. 실험 및 알고리즘의 독립 재현은 하지 않았다. 조사 기준일 2026년 12월 14일.',y+5,9.6,14.7)
y=para('편집부(AEDAUT)  ·  OpenAI Codex를 이용해 집필하고 원문·서지·한영 대응을 교차 감수했다. 별도 사람의 문장별 검토는 기록되지 않았다.',y+6,9,13,'K',slate)
end(7,y)
doc.save()
