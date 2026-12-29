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
os.environ['SOURCE_DATE_EPOCH'] = str(1798555200)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('허바드 모형의 스핀별 교환·상관 퍼텐셜과 양자 제어의 비용')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 29     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def doi(j):return "https://doi.org/"+refs[j-1][-1]
def caption(y,s):return para(s,y,9.1,14,'K',slate)
def section(s,y):return para(s,y,11.1,19.6)
def row(y,widths,words,co,header=False,sz=9.8):
 assert abs(sum(widths)-A)<.1
 ht=max(len(wrap(t,w-19,sz,'B' if (header or not i) else 'K')) for i,(t,w) in enumerate(zip(words,widths)))*15.4+15
 rect(L,y,A,ht,co);x=L
 for i,(t,w) in enumerate(zip(words,widths)):
  para(t,y+18,sz,15.4,'B' if (header or not i) else 'K',white if header else navy if not i else ink,x+9,w-19)
  x+=w
 line(L,y+ht,R,y+ht);return y+ht
def pill(x,y,w,s,c=teal,sz=10.5):
 assert width(s,sz,'B')<w-6
 rect(x,y,w,33,c,4);text(x+w/2,y+21,s,sz,'B',white,'center')
def anchor(y,s,url):
 text(L,y,s,9.6,'B',teal,url=url);return y+17
def dots(x,y,r,c):
 doc.setFillColor(color(c));doc.circle(x,H-y,r,fill=1,stroke=0)
def grid(y,cols,header,rows,sz=9.8):
 y=row(y,cols,header,navy,True,sz)
 for i,r in enumerate(rows):y=row(y,cols,r,blue if i%2==0 else white,False,sz)
 return y
def arrow(x,y,u,v,c):
 line(x,y,u,v,c,1.5);angle=math.atan2(v-y,u-x)
 for a0 in (-.54,.54):line(u,v,u-6*math.cos(angle+a0),v-6*math.sin(angle+a0),c,1.5)
title(1,'핵심 요약    /    양자 계산과 전자구조',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+6,'오늘의 두 연구와 계산의 출발점이 된 두 선행 연구')
y=grid(y-3,[105,116,A-221],['연구','질문','방법과 결과'],a['comparison'],9.65)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+16)
y=caption(y+5,'12월 29일 조사   /   APS에서 새로 확인한 45건 중 두 편을 골랐다. Nature 계열과 Artificial Intelligence Review는 12월 23일 이후 일부만 확인했다. 판본과 읽은 범위는 7쪽에 적었다.')
end(1,y)
title(2,'허바드 모형    /    [1]','어떤 전자를 더할 것인가')
y=section('한 자리에 전자가 둘이면 반발 에너지 U를 치른다. 전자는 옆자리로 옮겨 다니면서 에너지를 낮출 수도 있다. 이 두 효과의 경쟁을 다루는 허바드 모형에서는 전체 전자 수가 같아도 위쪽과 아래쪽 스핀의 수에 따라 바닥상태가 달라질 수 있다.',139)
y=head(y+12,'열두 자리의 절반을 채운다는 뜻')
y=para('한 자리는 위쪽과 아래쪽 스핀을 하나씩 받을 수 있다. 열두 자리에는 총 24개의 스핀 궤도가 있다. 전자 열두 개면 평균적으로 자리당 하나다. 모든 자리에 반드시 하나씩 있는 것은 아니다. 두 전자가 같은 자리에 모인 배치와 빈자리가 있는 배치도 양자 상태에 들어간다.',y)
y+=11
rect(L,y,A,140,blue,5)
text(L+15,y+22,'출발점  (위, 아래)',10,'B',slate);text(L+192,y+22,'더하는 전자',10,'B',slate);text(R-17,y+22,'도착점  (위, 아래)',10,'B',slate,'right')
for i,(start,action,co) in enumerate([('(5, 6)','위쪽 1개',teal),('(5, 5)','위쪽 1개와 아래쪽 1개',orange)]):
 a0=y+35+51*i
 pill(L+16,a0,91,start,co);arrow(L+120,a0+16,R-120,a0+16,co)
 rect(L+166,a0+3,175,25,blue);text(L+A/2,a0+20,action,10.6,'B',co,'center');pill(R-107,a0,91,'(6, 6)',co)
y=caption(y+157,'그림 1   편집부 개념도  |  [1] 저자판 v2 식 (36)–(38). 숫자는 각 스핀의 전자 수다. 화살표는 에너지를 비교하는 방향을 뜻한다. 한 전자가 움직이는 시간 경로나 격자상의 위치를 나타내지 않는다.')
y=head(y+13,'어떤 에너지를 뺄 것인가')
y=para('연구진은 각 조합에서 바닥상태 에너지로부터 반발이 없을 때의 기준 에너지와 평균 밀도에서 계산한 하트리 에너지를 뺐다. 후자는 각 자리의 위쪽과 아래쪽 평균 점유수를 곱하고 U를 곱한 뒤 모두 더한 값이다. 남는 총 교환·상관 에너지를 여기서는 F라고 쓰자.',y)
y+=9
y=grid(y,[124,179,A-303],['바꾸는 수','교환·상관 에너지 차분','무엇을 나타내나'],[
['위쪽만 증가','F(6, 6) − F(5, 6)','아래쪽 여섯 개를 고정한 위쪽 스핀 퍼텐셜의 근사값'],
['두 방향 함께 증가','[F(6, 6) − F(5, 5)] / 2','스핀 균형을 유지하며 구한 전자 한 개당 변화량']])
y=box('첫 줄의 차분은 전자 수 전체에 대한 값이다. 열두 자리로 다시 나누지 않는다. 이 값 하나만으로 임의의 각 자리에서 전자가 느끼는 국소 퍼텐셜을 모두 알아낼 수는 없다.',y+13)
end(2,y)
title(3,'상태 준비    /    [1]','같은 열두 자리, 달라지는 회로의 길이')
y=section('연구진은 전자의 이동과 같은 자리에서의 반발을 나타내는 연산을 한 층으로 묶고, 이 층을 반복하며 에너지를 낮췄다. 아래쪽 전자를 여섯 개로 고정해도 전자를 더하기 전과 후 중 어느 쪽에 많은 층이 필요한지는 자리의 연결 방식에 따라 달라졌다.',139)
y=head(y+10,'정확한 바닥상태와 약 99%의 충실도에 도달한 층수')
y+=3
for i,(m,n,bef,aft) in enumerate([(1,12,14,12),(2,6,16,18),(3,4,30,19)]):
 yy=y+i*83
 rect(L,yy,A,78,blue if i!=1 else pale,4)
 text(L+13,yy+20,f'{m} × {n}',10.4,'B',navy)
 dx=min(16,125/(n-1));dy=14
 for ix in range(n):
  for iy in range(m):
   x0=L+76+(ix-(n-1)/2)*dx;y0=yy+46+(iy-(m-1)/2)*dy
   if ix<n-1:line(x0,y0,x0+dx,y0,slate,1.2)
   if iy<m-1:line(x0,y0,x0,y0+dy,slate,1.2)
   dots(x0,y0,2.65,navy)
 for j,(s0,count,c0) in enumerate([('(5, 6)',bef,teal),('(6, 6)',aft,orange)]):
  yt=yy+16+27*j;x=L+219
  text(L+166,yt+12,s0,10.2,'B',c0);rect(x,yt,count*7.95,16,c0,1)
  text(x+count*7.95+6,yt+12,str(count)+'층',10.2,'B',c0)
y+=249
for i in [0,10,20,30]:
 x=L+219+7.95*i;line(x,y,x,y+5,slate);text(x,y+17,str(i),9,'K',slate,'center')
text(L+153,y+17,'HVA 층수',9,'B',slate)
y=caption(y+38,'그림 2   리뷰 재구성  |  [1] 저자판 v2 부록 B 표 2·3의 Smin. 점은 자리, 선은 열린 경계에서 허용한 이웃 간 이동을 나타낸다. 반발 에너지와 이동 진폭의 비 U/t = 4. 세 초기화 중 에너지가 가장 낮은 결과다. 논문은 목표 0.99를 본문에서 이상, 표 설명에서 초과로 적었다. 표의 충실도는 소수 셋째 자리까지 제시됐다.')
y=head(y+10,'가능한 전자 배치가 적어도 더 많은 층이 들었다')
y=para('3×4에서 (5, 6)의 가능한 배치는 731,808개로 (6, 6)의 853,776개보다 적었다. 그래도 전자 열한 개 쪽이 더 많은 층을 썼다. 이 계산에는 H100 한 대와 가상 CPU 네 개로 약 18시간이 들었다고 저자들은 썼다. 가능한 배치의 수만으로 최적화 비용을 예측하기는 어렵다.',y)
y=box('층수는 이 변분 회로(HVA)와 탐색 절차에서 나온 값이다. 표 1에서 3×4의 (6, 6)은 초기 상태를 만드는 회전까지 다시 조정하면 18층에서 충실도 0.9913에 도달한다. 표 3의 19층을 이론적인 하한으로 해석할 수 없다.',y+5)
end(3,y)
title(4,'계산 결과와 실험    /    [1–3]','바닥상태가 비슷하면 차이도 정확할까')
y=section('교환·상관 에너지가 전자 수에 따라 완만하게 변하는 곳보다 급격하게 변하는 곳에서 전자 하나의 차이가 두드러진다. Hashim 연구진은 반 채움 근처에서 퍼텐셜이 가파르게 달라지는 모습을 확인했다. 유한한 격자에서 본 이 변화는 큰 계에서 예상하는 미분값의 불연속과 맞닿아 있다. [1]',139)
y=head(y+11,'전자에게 이웃 자리가 더 많아지면')
y=para('같은 열두 자리를 한 줄에서 두 줄, 세 줄로 바꾸면 전자가 옮겨 갈 수 있는 이웃이 늘어난다. 저자판 그림 8에서 U/t = 4일 때 자리당 교환·상관 에너지 최솟값의 절댓값은 한 줄에서 가장 크고 세 줄에서 가장 작았다. 이 경향만으로 무한한 물질의 전하 간극 크기를 정할 수는 없다.',y)
y=head(y+14,'오차는 어떻게 남는가')
y=para('각 조합에서 계산한 F와 기준값의 차이를 오차 e라고 하자. 위쪽 스핀 퍼텐셜의 오차는 e(6, 6) − e(5, 6)이다. 아래는 에너지의 단위를 이웃 간 이동 진폭 t로 잡은 가상의 예다.',y)+6
y=grid(y,[139,105,105,A-349],['가정','e(5, 6) / t','e(6, 6) / t','차분의 오차 / t'],[
 ['같은 만큼 높음','+0.02','+0.02','0.00'],
 ['도착점만 높음','0.00','+0.02','+0.02'],
 ['출발점만 높음','+0.02','0.00','−0.02']])
y=caption(y+15,'그림 3   편집부 산술 예  |  [1] 식 (37)에서 얻은 관계를 설명하기 위해 정한 값이다. 논문의 에너지 측정값이나 충실도에서 환산한 수치가 아니다.')
y=head(y+12,'여덟 자리의 실험으로 이백 자리를 다룬 방법')
y=para('Stanisic 연구진은 초전도 양자 장치 Rainbow에서 여덟 자리 사슬에 16큐비트를 사용했다. 그림 4의 화학 퍼텐셜은 전자 하나 차이의 총에너지로 구했다. 16큐비트 실험에서 스핀별 전자 수를 검사한 뒤 남은 실행은 7~29%였다. 이 비율은 선별에 든 비용을 보여 준다. [3]',y)+6
y=para('Sheridan 연구진은 이 실험의 자료를 밀도에 따라 보간해 200자리 사슬의 고전 계산에 썼다. 가둠 퍼텐셜 안에서 자리당 전자 수가 1 근처에 머무는 영역은 드러났지만, 저자들은 잡음이 섞인 자료의 보간이 미분값의 점프를 약 두 배로 키웠다고 지적했다. [2] 스핀을 나눠 계산할 때도 차분 자체를 검증할 이유다.',y)
end(4,y)
title(5,'양자 제어의 역설계    /    [4]','조절하는 시간은 66개, 펄스 구간은 198개')
y=section('빛이 세 원자에 함께 닿고 원자끼리 계속 상호작용한다. 첫 번째 원자의 상태에 따라 두 번째 원자만 뒤집고 세 번째 원자는 그대로 두려면 어떤 파형을 보내야 할까? Dall’Ara 연구진은 리드베리 원자 세 개를 모사해 이 문제를 풀었다.',139)
y=head(y+12,'한 층을 여러 구간으로 나누는 방법')
y=para('RALLY의 시간 최적화 방식에서는 빛의 주파수와 공명 주파수의 차이를 구간마다 무작위로 정해 둔다. 최적화기는 한 층에 배정할 시간만 바꾼다. 그 안에 세 구간이 있으면 각 구간은 그 시간의 3분의 1을 쓴다.',y)+9
rect(L,y,A,130,blue,5)
for i,count in enumerate([1,3]):
 x=L+118;w=206/count;z=y+i*58+16
 text(L+14,z+22,'한 층, '+str(count)+'구간',10.6,'B',navy)
 for j in range(count):
  pill(x+j*w,z,w-2,'시간 전체' if not i else '1 / 3',[teal,navy,orange][j],10)
 text(R-14,z+21,'66층  ×  '+str(count)+'  =  '+str(66*count)+'구간',10.6,'B',navy,'right')
y=caption(y+147,'그림 4   리뷰 재구성  |  [4] 식 (1)과 그림 5. 폭은 한 층의 시간 배분, 색은 구간 구분이다. 주파수 차이는 표시하지 않았다. 66과 198은 편집부가 층수와 층당 구간 수를 곱한 결과다.')
y=head(y+13,'성공률의 분모는 최적화를 시도한 횟수다')
y=para('저자들은 66개 층의 시간을 L-BFGS-B 알고리즘으로 조절했다. 그림 5에서는 최적화가 끝난 뒤 얻은 총시간에 따라 결과를 묶었다. 각 점은 최소 100번의 탐색 중 목표 연산과의 차이를 나타내는 지표 J_u가 0.001 이하가 된 비율이다. 같은 최종 시간대에서 층당 한 구간보다 세 구간을 쓸 때 목표에 더 자주 도달한 영역이 보인다.',y)+8
y=para('목표는 첫 두 원자에 제어 반전 연산을 하고 세 번째 원자에는 항등 연산을 하는 것이다. 최적화가 해를 찾은 빈도를 장치에서 게이트를 실행한 횟수 대비 성공률로 읽으면 안 된다. 전체 구간 수가 늘어도 각 층의 길이가 바뀔 수 있어 전체 시간이 세 배가 된다고 볼 수도 없다.',y)
y=box('계산 설계에서 빠지기 쉬운 비용   /   허바드 계산은 전자 수를 바꿔 상태를 다시 준비해야 한다. 파형 최적화에서는 시간 변수 하나가 여러 구간을 움직인다. 두 사례 모두 논문에서 세는 단위와 장치가 수행할 동작을 먼저 연결해야 한다.',y+7)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2]+' ',139)
y=head(y+12,'측정 시간을 고정한 비교')
y=grid(y,[123,A-123],['구성','확인할 근거와 비교 조건'],[
['1   두 상태의 준비','U/t = 4에서 (5, 6)과 (6, 6)의 회로 반복 수, 초기 상태 재조정 여부, 컴파일 후 2큐비트 연산 수를 대조한다. [1]'],
['2   오차의 방향','정확 대각화로 구한 교환·상관 에너지와 두 근사값을 각각 비교한다. 전자 수 선별 전후에 남은 측정과 두 오차의 차이를 함께 그린다. [1, 3]'],
['3   밀도 분포의 변화','같은 가둠 퍼텐셜에서 차분과 보간의 영향을 분리한다. 밀도가 1 근처에 머무는 영역의 폭과 그 경계가 계산 방법에 따라 얼마나 움직이는지 확인한다. [2]']])
y=box('후속 실험   /   두 상태에 측정을 반씩 배정할 때와 분산이 큰 쪽을 더 많이 잴 때를 비교한다. 선별로 버린 실행도 예산에 넣는다.',y+13)
y=head(y+12,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 위한 제안이다. '+a['plans'][1][2]+' 세 번째 원자가 영향을 받은 정도도 잰다. [4]',y)
y=head(y+13,'리뷰의 분류를 원논문에 대조하면')
y=para('AIR 리뷰 [5]와 허바드 연구 [1]가 인용한 광자 실험 [6]은 헬륨 수소 이온의 바닥상태 에너지를 구했다. 분자 에너지 오차로 머신러닝 분류 정확도나 격자 퍼텐셜 오차를 판단할 수 없다.',y)
y=head(y+13,'다음 조사')
y=grid(y-3,[94,A-94],['연구','남은 질문'],a['watch'],9.4)
end(6,y)
title(7,'원문과 판본    /    2026년 12월 29일 기준','외부 공유용 문안과 참고문헌')
y=box(a['share'],124)
y=para('고정 호와 최근 목록에서 PRL 19건, PRB 25건, PRX Quantum 1건을 새로 확인했다. 이 중 10건은 전날 발행분이다. PRX에서 추가 확인한 논문은 없다. Nature 계열과 AIR는 공식 목록 접근이 제한돼 최신 논문 유무를 판단하지 않았다.',y+4,9.85,15.5)+11
links=['https://journals.aps.org/prb/abstract/10.1103/ztdc-mg1x','https://arxiv.org/html/2402.18534v1','https://arxiv.org/abs/2112.02025','https://journals.aps.org/prxquantum/abstract/10.1103/wc67-wdlm','https://api.crossref.org/works/10.1007/s10462-026-11744-x','https://arxiv.org/abs/1304.3061']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.7,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.3,13.3,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.4,14.2,'K',teal,L+24,A-24)+10
for i,(t,u) in enumerate([('[1] 저자판 v2','https://arxiv.org/html/2603.16605v2'),('[4] 저자판 v2','https://arxiv.org/html/2603.08948v2'),('[4] 해밀토니안','https://github.com/marcodallara/RALLY'),('[3] 실험 해설','https://www.bristol.ac.uk/news/2022/october/quantum-computing-breakthrough.html')]):
 text(L+131*i,y+8,t,9.4,'B',teal,url=u)
y=caption(y+32,'편집부(AEDAUT)가 집필하고 별도의 AI가 한영 원고와 PDF를 교차 감수했다. 별도 인적 감수나 저자 계산 재현은 하지 않았다. 표와 그림은 공개 수치와 설명으로 재구성했다.')
end(7,y)
doc.save()
