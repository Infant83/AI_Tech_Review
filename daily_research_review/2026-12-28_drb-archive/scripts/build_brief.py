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
os.environ['SOURCE_DATE_EPOCH'] = str(1798468800)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('광자 게이트의 조건부 위상과 시간 모드')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 28     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    빛으로 계산할 때',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+8,'광자 연산을 다룬 두 연구와 양자 소자·재료의 세 질문')
y=grid(y-3,[108,113,A-221],['연구','질문','방법과 결과'],a['comparison'],9.65)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+17)
y=caption(y+6,'12월 28일 조사   /   APS 4개 저널의 발행 목록에서 새로 확인한 30건 중 3건을 골랐다. [4]는 23일 자료를 보완한 것이다. Nature 계열과 Artificial Intelligence Review의 최신 목록에는 확인하지 못한 구간이 있다.')
end(1,y)
title(2,'광자 두 개의 간섭    /    [1, 2]','두 광자가 만났다는 흔적')
y=section('약한 빛을 공진기 안의 양자점에 쏘면 빛이 조금 늦게 돌아온다. Tomm 연구진이 2023년에 보고한 실험에서 한 광자 신호의 정점은 약 144피코초, 두 광자를 동시에 검출한 신호의 정점은 약 66피코초 늦어졌다. 광자 수에 따라 같은 소자의 반응이 달라졌다. [2]',139)
y=head(y+15,'11에만 마이너스 부호를 붙이려면')
y=para('광자가 위 경로로 가면 0, 아래 경로로 가면 1이라 하자. 두 광자를 쓰면 00, 01, 10, 11이 모두 중첩될 수 있다. 제어 Z 게이트는 이 중 11의 진폭만 부호를 뒤집는다. 11만 따로 보내어 광자를 세면 부호는 보이지 않는다. 다른 경로와 다시 합쳐 어느 쪽에서 보강 간섭이 일어나는지 보면 차이가 드러난다.',y)
y+=13
rect(L,y,A,119,blue,5)
text(L+17,y+23,'입력 조합',10,'B',slate);text(L+17,y+61,'분할기 뒤',10,'B',slate);text(L+17,y+100,'목표 진폭',10,'B',slate)
for j,(s0,s1,s2) in enumerate([('00','두 광자 우회','+a'),('01','한 광자 진입','+b'),('10','한 광자 진입','+c'),('11','두 광자 뭉침','−d')]):
 x=L+139+99*j
 if j==3:rect(x-45,y+6,90,107,white,5)
 col=orange if j==3 else navy
 text(x,y+24,s0,13,'B',col,'center');text(x,y+61,s1,10.2,'B',col,'center');text(x,y+101,s2,15,'B',col,'center')
y=caption(y+137,'그림 1   편집부 개념도  |  [1] 저자판 그림 2와 게이트 정의. a, b, c, d는 각각의 입력 진폭이다. 0 경로는 두 1 경로가 만나는 첫 분할기를 우회한다. 공통 위상은 생략했다.')
y=head(y+14,'한 번에 한 광자만 흡수하는 방출체')
y=para('두 1 경로가 만나는 50 대 50 빔 분할기에 구별할 수 없는 광자 둘이 동시에 들어오면, 두 출구 중 하나로 함께 나간다. 각 출구로 하나씩 나갈 두 가능성의 진폭이 상쇄되기 때문이다. 다음 분할기는 두 광자를 다시 갈라 놓는다. 그 사이 같은 길에 뭉친 두 광자가 방출체를 만난다.',y)+8
y=para('두 준위를 가진 방출체는 이미 들떠 있으면 다시 들뜨지 못한다. 그래서 두 광자가 함께 얻는 위상은 따로 얻는 위상의 합과 다를 수 있다. 이 차이를 반 바퀴로 맞추는 것이 목표다. 문제는 산란이 두 광자의 주파수까지 서로 연관시켜, 따로 보낸 광자와 다른 모양의 펄스를 만들 수 있다는 점이다.',y)
y=box('이 실험과 설계는 어디서 만날까?   [2]는 광자 수가 시간 신호에 드러날 수 있음을 측정했다. [1]은 그런 구별의 단서를 줄이면서 상대 위상은 바꾸려는 별도의 이론 연구다.',y+12)
end(2,y)
title(3,'시간 모드 제어    /    [1]','한 번에 조금씩 위상을 쌓는 법')
y=section('한 번의 강한 산란으로 위상을 크게 바꾸면 파형까지 흐트러지기 쉽다. 연구진은 같은 방출체로 광자를 되돌려 보냈다. 산란 횟수를 늘리면서 빛의 중심 주파수를 방출체의 공명에서 더 멀리 잡으면 한 번의 상호작용이 약해진다. 필요한 위상은 여러 번에 나눠 얻는다.',139)
y=head(y+12,'산란과 산란 사이에 일어나는 일')
y+=1
for j,(t,label,co) in enumerate([('분산','주파수별로 지연',navy),('시간에 따른 위상','시각별로 위상 조정',teal),('분산','다시 지연 조정',navy)]):
 x=L+j*177
 pill(x,y,153,t,co);text(x+76.5,y+51,label,9.8,'B',slate,'center')
 if j!=2:arrow(x+156,y+16,x+174,y+16,slate)
y=caption(y+74,'그림 2   편집부 개념도  |  [1] 저자판 그림 1b와 보충 I.2의 연산 순서. 가로 길이는 소자 길이나 시간을 뜻하지 않는다.')
y=para('분산 소자는 주파수가 다른 성분의 도착 시간을 조절한다. 전기광학 변조기는 펄스 중심에서 시간상 멀어질수록 그 시간 차이의 제곱에 따라 위상을 바꾼다. 두 효과가 맞물리면 펄스가 가우스 모양에서 크게 벗어나지 않도록 붙들어 준다. 저자들이 말한 조화 가둠은 빛의 시간 모드에 작용한다.',y+7)
y=head(y+18,'산란 횟수별 제어 Z 게이트 충실도  (%)')
x0=L+129;x1=R-47;scale=(x1-x0)/30
for tick in range(70,101,5):
 x=x0+(tick-70)*scale;line(x,y+3,x,y+119,gray);text(x,y+134,str(tick),9,'B',slate,'center')
for j,(t,v,co) in enumerate([('가둠 없음  ·  17회',75,orange),('가둠 적용  ·  3회',91,teal),('가둠 적용  ·  5회',96,teal),('가둠 적용  ·  17회',99.2,teal)]):
 h=y+15+j*30;x=x0+(v-70)*scale
 text(L,h+3,t,10,'B',co);line(x0,h,x1,h,gray,.5);dots(x,h,4.3,co);text(x+9,h+3,str(v),10.2,'B',co)
y=caption(y+155,'그림 3   리뷰 재구성  |  [1] 저자판 그림 3a의 본문 설명과 초록에 적힌 근삿값. 원 세로축은 1 − F이며 여기서는 충실도 F를 가로축에 표시했다. 보고된 점만 그렸다. 각 홀수 횟수에서 대역폭·공명 이탈량과 해당 가둠 조건을 최적화했다.')
y=box('충실도는 무엇과 비교했나?   두 쌍의 얽힌 광자에서 한 쌍당 한 광자에 게이트를 걸었을 때 이상적인 출력과 얼마나 겹치는지를 계산했다. 파형의 기준은 광자 두 개가 독립적으로 산란하고 나온 모양이다. [1] 보충 I.4',y+10)
end(3,y)
title(4,'게이트와 측정    /    [1]','99.2%와 99.6%는 무엇이 다를까')
y=section('두 광자를 간섭시키는 장치의 쓰임을 바꾸면 네 가지 얽힌 상태 중 어느 것이 들어왔는지 알아낼 수도 있다. 이를 벨 상태 판별이라고 한다. 양자 중계기에서 멀리 떨어진 두 지점의 얽힘을 잇는 데 쓰이는 측정이다.',139)
y=head(y+12,'광자 수를 경로로 바꾸는 분류기')
y=para('한 광자와 두 광자가 서로 다른 출구로 나가도록 분할기 사이에 산란 장치를 넣는다. 광자가 따로 들어온 경우와 뭉쳐서 들어온 경우의 경로를 이렇게 나누고, 다시 간섭시켜 검출 위치로 벨 상태를 읽는다. 모형에서 분류가 실패하면 어느 상태인지 결론을 내리지 못했다는 신호가 남는다.',y)+8
y=grid(y,[143,79,79,A-301],['시간 모드를 가둔 설계','5회','17회','무엇과 비교했나'],[
['제어 Z 충실도','약 96%','약 99.2%','이상적 게이트를 적용한 출력과의 겹침'],
['벨 판별 성공 확률','약 98%','약 99.6%','네 상태 중 입력을 식별할 확률'],
['벨 판별 실패 확률','약 2%','약 0.4%','판별을 보류할 확률']])
y=caption(y+14,'그림 4   리뷰 재구성  |  [1] 저자판 그림 3a·4c,d의 설명과 초록. 뒤의 두 줄은 더하면 100%가 된다. 첫 줄은 별도 회로에서 얻은 Choi–Jamiołkowski 충실도다. 수치는 광학 부품을 모두 거친 실측 통과율을 주지 않는다.')
y=head(y+17,'다섯 번과 열일곱 번을 비교하는 또 하나의 기준')
y=para('매회 광자 하나가 살아남을 확률을 99%라고 가정해 보자. 두 광자가 같은 횟수만큼 통과하고 모든 손실이 서로 독립이라면, 두 광자가 모두 살아남을 확률은 0.99를 산란 횟수의 두 배만큼 곱한 값이다.',y)
y+=9
for j,n in enumerate([5,17]):
 h=y+31*j;v=.99**(2*n)
 text(L,h+11,f'{n}회',10,'B',navy)
 rect(L+52,h,362,12,blue,2);rect(L+52,h,v*362,12,teal if j==0 else orange,2)
 text(R,h+11,f'{v*100:.1f}%',11,'B',navy,'right')
y=caption(y+65,'편집부 계산 예시   |   막대 전체가 100%다. 99%는 설명을 위한 가정이다. 각 경로의 실제 손실은 측정해야 한다.')
y=box('광자 두 개를 검출해도 원하는 위상이 생겼는지는 별도로 확인해야 한다. 반대로 충실도가 높아도 광자 쌍이 얼마나 자주 도착하는지는 알 수 없다. 위의 두 비율을 곱해 게이트 성공률이라 부를 수 없는 이유다.',y+12)
end(4,y)
title(5,'양자재료와 제일원리 계산    /    [3, 4]','빛을 흡수한 뒤 원자는 어디로 움직일까')
y=section('결함이 빛을 흡수하면 전자가 자리를 옮기고 빈자리인 정공이 남는다. 주변 원자에 걸리는 힘도 바뀐다. 이 힘을 따라 원자들이 움직인 뒤에야 빛을 낸다면, 결함의 발광 스펙트럼을 예측하려면 전자가 들뜬 상태의 구조가 필요하다.',139)
y=head(y+12,'정공이 결함 주변에 남는다는 가정')
y=para('Jin 연구진은 전자와 정공의 상호작용을 다루는 베테–살피터 방정식(BSE)에서 원자에 작용하는 힘을 구했다. 원자마다 세 방향으로 조금씩 움직여 전자의 반응을 따로 계산하는 부담을 줄여, 원자가 수백 개인 모형에도 이 방법을 적용했다. [3]',y)+7
y=para('단층 육방정 질화붕소(h-BN)의 탄소 이합체에서는 시간 의존 밀도범함수 이론(TDDFT)에 반국소 근사 PBE를 쓰면 이완 후 정공이 넓게 퍼졌다. BSE로 전자와 정공의 인력을 다루거나 혼성 범함수에서 출발하면 정공이 결함 근처에 남았다. 이 차이는 이완 구조와 발광 예측을 함께 바꾼다.',y)+8
y=head(y+6,'힘을 한 번 구하는 비용  (A100 GPU·시간)')
y=grid(y-1,[147,93,92,83,A-415],['결함과 모형 크기','TDDFT / PBE','TDDFT / 혼성','BSE / PBE','BSE / 혼성'],[
['다이아몬드 NV⁻  ·  511원자','2.4','55','175','500'],['h-BN 탄소 쌍  ·  288원자','1.9','41','99','178']],9.15)
y=caption(y+14,'그림 5   리뷰 재구성  |  [3] 7월 저자판 보충표 SIII, 그림 2c,d와 보충 S5. 혼성 출발점은 다이아몬드 DDH, h-BN DDHα다. NERSC Perlmutter에서 힘을 한 번 평가한 총 GPU 사용량이며 구조 최적화 전체 시간과 구별된다.')
y=head(y+17,'스핀 모형을 고를 때도 남는 질문')
y=para('Wang 연구진이 CsCr₃Sb₅의 40 K 단결정 X선 회절로 찾은 전하밀도파의 주기는 4 × 1이다. 이 구조 안에서 유난히 짧은 크로뮴 쌍이 생긴다. 연구진이 이 주기를 고정하고 원자 위치를 이완한 밀도범함수 계산에서는 쌍 내부의 반강자성 결합이 두드러졌다. [4]',y)+8
y=para('주기 제약을 풀면 계산은 4 × 2를 더 안정하다고 예측했다. 그래도 가까운 두 스핀이 반대 방향을 선호하는 쌍은 남았다. 유효 해밀토니안을 만들 때 쌍 내부 결합을 우선 남길 근거가 된다. 층간 결합의 부호까지 결정됐다고 보기는 어렵다.',y)
y=caption(y+7,'[4] 저자판 그림 2·4·5. 구조는 회절로 정했고 결합의 우선순위는 계산에서 얻었다. 두 연구 모두 고전 계산을 썼다.')
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=para(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139,11,18)
y=head(y+11,'산란 다섯 번과 열일곱 번을 같은 광원에서 비교한다면')
y=grid(y-4,[100,A-100],['구성','확인할 근거와 비교 조건'],[
['1   펄스의 흔적','[2]의 지연 추정법과 [1]의 파형 기준을 같은 기준 시계에 맞춰 대조한다.'],
['2   위상과 손실','산란 횟수·대역폭·공명 이탈량별로 간섭 위상과 동시 검출률을 제시한다. [1]'],
['3   회로의 비용','입력 쌍의 수를 고정하고 스위치와 변조기의 손실, 검출 효율과 주기를 잰다.']])
y=head(y+20,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 대상으로 한다. '+a['plans'][1][2]+' 같은 결함에서 네 가지 방법의 구조 이완 경로와 발광선의 변화를 비교하고 실제 분광 자료로 후보 선별 순서가 바뀌는지 확인한다. [3]',y)
y=head(y+15,'비교 기준 점검   /   최적화에 쓴 횟수와 얻은 성능')
y=para('Artificial Intelligence Review의 11월 양자 머신러닝 리뷰는 최적화 사례로 파라미터를 다른 그래프에 옮겨 쓰는 QAOA 연구를 소개한다. [6] 표 12·21과 원논문 초록에는 기대값 계산이 39,774회, 원논문 수치 검증 절에는 39,744회로 적혀 있다. 정확한 합계는 보류한다.',y)+6
y=para('24개 정점의 가중 그래프 996개 중 113개에서 깊이 p = 10의 옮긴 파라미터를 그대로 쓴 평균 근사비가 고전 Goemans–Williamson 방법보다 높았다. [7] 그림 6의 모의 계산이다. 실제 양자 장치에서 더 빨랐다는 결론은 내릴 수 없다.',y)
y=head(y+14,'다음 조사에서 확인할 사항')
y=grid(y-3,[103,A-103],['연구','남은 질문'],a['watch'],9.4)
end(6,y+8)
title(7,'원문과 판본    /    2026년 12월 28일 기준','외부 공유용 문안과 참고문헌')
y=box(a['share'],124)
y=para('PRL 7건, PRB 21건, PRX와 PRX Quantum 각 1건을 고정호와 최근 목록에서 새로 확인했다. 아래 날짜는 온라인 공개일을 따른다. Nature 계열과 Artificial Intelligence Review는 12월 23일 이후 일부만 확인했다.',y+4,9.85,15.5)+11
links=['https://journals.aps.org/prl/abstract/10.1103/szts-rbjy','https://arxiv.org/abs/2205.03309','https://journals.aps.org/prb/abstract/10.1103/5pgk-jxxb','https://arxiv.org/html/2604.15935v1','https://journals.aps.org/prb/abstract/10.1103/fksq-jpyh','https://api.crossref.org/works/10.1007/s10462-026-11744-x','https://pmc.ncbi.nlm.nih.gov/articles/PMC10955914/']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.7,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.3,13.3,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.4,14.2,'K',teal,L+24,A-24)+10
for i,(t,u) in enumerate([('[1] 저자본·보충','https://arxiv.org/html/2603.10805v1'),('[1] 예제 코드','https://github.com/lovepettersson/PhotonPhotonGatesHarmonicTrap'),('[3] 저자본·보충','https://arxiv.org/html/2607.20728v1'),('[7] 출판 서지','https://api.crossref.org/works/10.1038/s44172-023-00061-8')]):
 text(L+131*i,y+8,t,9.4,'B',teal,url=u)
y=caption(y+32,'편집부(AEDAUT)가 집필하고 별도의 AI가 한영 원고와 PDF를 교차 감수했다. 별도 인적 감수나 저자 계산 재현은 하지 않았다. 표와 그림은 공개 수치와 설명으로 재구성했다.')
end(7,y)
doc.save()
