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
os.environ['SOURCE_DATE_EPOCH'] = str(1798296000)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('루비 격자 불화물의 교환 결합과 중성원자 양자 시뮬레이션')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 26     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    양자재료와 중성원자 시뮬레이션',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+9,'같은 격자에서 서로 다른 질문을 던진 네 연구')
y=grid(y-3,[101,135,A-236],['연구','핵심 질문','방법과 결과'],a['comparison'],9.7)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+14)
y=caption(y+4,'2026년 12월 26일 조사   /   앞서 추적하던 연구 네 편을 이번에 비교했다. APS 네 저널에서 25–26일 새로 확인한 논문은 없다. Nature 계열과 Artificial Intelligence Review의 목록은 일부 기간 확인하지 못했다.')
end(1,y)
title(2,'01    /    결정 구조와 자성    ·    Jeschke 등 [1]과 Ghosh 등 [2]','삼각형을 채운 세 스핀의 고민')
y=section('삼각형 꼭짓점에 스핀 세 개를 놓고 이웃끼리 반대 방향을 선호하게 해 보자. 둘을 반대로 맞추면 셋째는 어느 쪽을 따라도 한 이웃과는 방향이 같다. 세 스핀이 평면에서 자유롭게 돌 수 있고 결합이 같다면, 두 개씩 120도를 이루는 절충이 가능하다.',139)
y=section('이런 삼각형이 사각형을 사이에 두고 이어져 육각형을 둘러싸면 루비 격자가 된다. 이웃의 방향을 모두 만족시키기 힘든 자석에서 스핀들이 어떻게 질서를 찾는지 물을 수 있는 무늬다. 이 무늬가 실제 결정에서 얼마나 고르게 이어지는지가 첫 질문이다.',y+7)
y=head(y+15,'같은 층 안에서도 결합마다 세기가 다르다')
y=para('연구진은 결정 구조를 바탕으로 여러 스핀 배치의 에너지를 밀도범함수 이론으로 계산했다. 이 에너지 차이를 이웃 스핀 두 개의 내적에 결합 상수 J를 곱해 더한 하이젠베르크 모형에 맞췄다. J가 양수이면 두 스핀이 반대일 때 에너지가 낮아진다. [1, 2]',y)
y=grid(y+7,[117,58,76,104,A-355],['결정','스핀','U (eV)','최솟값 (K)','최댓값 (K)'],[
['CsBaFe₃F₁₂','5/2','5.5','J6   22.04(3)','J1   47.98(3)'],
['CsBaCr₃F₁₂','3/2','2.0','J6   7.73(1)','J1   21.80(4)'],
['CsBaTi₃F₁₂','1/2','3.0','J6   1.2(1)','J10   87.9(2)']],10.1)
y=caption(y+17,'표 1   /   리뷰 재구성. [1, 2] 각 저자본 표 1과 그림 2에서 층 내 최근접 경로의 양 끝값을 골랐다. 철·크로뮴은 각각 7종, 티타늄은 12종이다. 각 결정에서 거리가 짧은 순으로 번호를 매겨 같은 번호가 같은 경로를 뜻하지는 않는다. K는 에너지를 볼츠만 상수로 나눈 단위다. 괄호는 원표의 끝자리 불확실성이다.')
y=head(y+15,'철에서 맞춘 에너지 척도')
y=para('한 이온의 전자 사이 반발을 나타내는 U에 따라 계산값이 달라진다. 철에서는 알려진 자기 질서 전이 온도를 참고해 U를 골랐다. 따라서 같은 온도를 계산이 잘 설명해도 이를 독립적인 예측 성공으로 세기는 어렵다. 크로뮴에는 이 계열에서 통상 쓰는 값을 택했다. [1]',y)
y=box('철과 크로뮴의 자성은 스핀을 고전적인 벡터로 근사해 살폈다. 스핀이 작은 티타늄에서 양자 요동이 어떤 차이를 만드는지 알려면 먼저 결합의 불균일성부터 설명해야 한다. [1, 2]',y+5)
end(2,y)
title(3,'02    /    전자구조    ·    Ghosh 등 [2]','0.0047 Å의 거리 차이와 64배의 결합비')
y=section('티타늄 이온 Ti2에서 두 이웃으로 가는 길을 비교해 보자. 가까운 Ti6으로 가는 경로 J6은 약하고 조금 더 먼 Ti4로 가는 J7은 강하다. 전자가 지나가는 플루오린 주변에서 무슨 일이 생길까?',139)
y=head(y+13,'가까운 이웃부터 차례로 본 교환 결합')
vals=[('1','3.7106','5.6(2)'),('2','3.7156','59.4(1)'),('3','3.7230','9.2(2)'),('4','3.7366','58.0(1)'),('5','3.7509','32.8(1)'),('6','3.7513','1.2(1)'),('7','3.7560','76.6(1)'),('8','3.7570','54.1(1)'),('9','3.7680','81.1(1)'),('10','3.7748','87.9(2)'),('11','3.8046','11.8(1)'),('12','3.8100','26.6(2)')]
x0=L+126;dx=(A-207)/90
text(L+6,y,'경로',9.4,'B',slate);text(L+49,y,'거리 (Å)',9.4,'B',slate);text(R-7,y,'J (K)',9.4,'B',slate,'right')
for i in [0,30,60,90]:
 x=x0+i*dx;line(x,y+7,x,y+253,gray,.8);text(x,y,str(i),9.6,'B',slate,'center')
for i,(k,d,j) in enumerate(vals):
 yy=y+21+20.2*i;hi=k in ('6','7');clr=orange if hi else teal;key='B' if hi else 'K';u=clr if hi else navy
 text(L+6,yy,'J'+k,10,key,u);text(L+49,yy,d,10,key,u);text(R-7,yy,j,10,key,u,'right')
 rect(x0,yy-8,float(j.split('(')[0])*dx,8.8,clr)
y=caption(y+272,'그림 1   /   리뷰 재구성. [2] 표 1의 결합 중심값을 0부터 표시했다. 괄호는 원표의 끝자리 불확실성이다. 주황색은 본문에서 비교한 두 경로다. 전자 상호작용 U = 3 eV, 훈트 결합 0.64 eV에서 스핀 배치 80개의 에너지를 맞췄다. U는 실험에서 얻은 퀴리·바이스 온도 −41.9 K와 일치하도록 정했다.')
y=head(y+14,'두 가지 효과가 거의 상쇄되는 길')
y=para('각 티타늄의 전자 하나가 차지한 d 궤도는 층 안을 향한다. 플루오린을 거쳐 이웃의 같은 종류 궤도로 전자가 가상으로 오가면 반대 스핀이 유리하다. 반면 이웃의 빈 궤도로 움직이면 그 이온 안에서 스핀을 평행하게 만드는 훈트 결합의 효과가 나타난다.',y)
y=para('저자들의 궤도 계산에서는 층 안에서 경로가 많이 꺾일수록 첫 효과가 약해지고 두 번째가 커진다. J6처럼 둘이 거의 상쇄되면 작은 차이가 남는다. 전체 결합각 하나만으로는 설명하기 어려운 이유다.',y+5)
y=box('편집부 계산   /   3.7560 − 3.7513 = 0.0047 Å. 중심값의 비는 76.6 ÷ 1.2 ≈ 63.8이다. 분모가 작아 이 비는 작은 변화에도 민감하다. 두 길이의 차이가 결합비를 결정한다는 뜻은 아니다.',y+5,orange)
end(3,y)
title(4,'03    /    스핀의 낮은 에너지 들뜸    ·    Ghosh 등 [2]','두 결합을 빼면 평면이 사슬로 갈라진다')
y=section('가장 약한 두 결합 J1과 J6은 같은 사각형에 속한다. 격자 전체에서 이 두 종류의 연결을 없애면 육각형이 모두 끊긴다. 남는 것은 결정의 c축을 따라 삼각형과 사각형이 번갈아 이어지는 사슬이다. 결정 속 티타늄이 움직인 것은 아니다.',139)
y=head(y+15,'생략한 결합과 남은 사슬의 들뜸')
y+=5
rect(L,y,A,140,blue,5)
ox=L+153
for j in [0,2,4,6]:
 xx=ox+j*45;line(xx,y+22,xx,y+117,'#B6C9D6',.7);text(xx,y+16,str(j),9,'B',slate,'center')
text(R-13,y+16,'단위 K',9.4,'B',slate,'right')
for i,(label,val,s,c) in enumerate([('뺀 결합  J1',5.6,'5.6(2)',orange),('뺀 결합  J6',1.2,'1.2(1)',orange),('사슬의 스핀 갭',3.8,'약 3.8',teal)]):
 yy=y+41+i*34;text(L+13,yy,label,10.4,'B',navy);rect(ox,yy-10,45*val,11,c);text(R-14,yy,s,10.2,'B',c,'right')
y=caption(y+159,'그림 2   /   리뷰 재구성. [2] 표 1과 그림 5a·d, 본문에서 가져온 서로 다른 에너지 척도다. 주황색은 전체 모형에서 지정한 두 교환 상수, 청록색은 둘을 뺀 사슬에서 외삽한 들뜸 에너지다. 동일한 물리량의 오차 범위로 읽거나 값을 서로 더해서는 안 된다.')
y=head(y+14,'3.8 K를 어떻게 얻었나')
y=para('사슬의 바닥상태에서는 가장 강한 J10으로 이어진 두 스핀이 총스핀이 0인 짝을 이루는 경향이 크다. 이 상태에서 스핀을 들뜨게 하려면 에너지가 얼마나 필요한가? 연구진은 고전 컴퓨터로 밀도행렬 재규격화군(DMRG) 계산을 수행했다. 최대 240개 자리의 사슬을 다루고, 양자 얽힘을 표현하는 내부 차원을 최대 1,600까지 늘렸다.',y)
y=para('사슬의 단위세포 수의 역수를 가로축에 놓으면 무한히 긴 사슬은 0에 해당한다. 유한한 사슬에서 얻은 들뜸 에너지를 직선으로 연장한 절편은 약 0.043 J10이다. J10이 87.9 K이므로 곱하면 3.78 K가 된다.',y+6)
y=head(y+14,'실제 시료에서는')
y=para('0.1 T와 1 T에서 2–350 K 구간의 자기 감수성을 측정했다. 2 K까지 자기 질서의 징후는 보이지 않았고, 스핀 갭이 있으면 기대할 저온의 감수성 감소도 뚜렷하지 않았다. 저자들은 사슬 사이의 결합, 교환의 방향 의존성, 결함 등을 가능한 원인으로 꼽았다.',y)
y=box('편집부 판단   /   J1은 J10의 약 6%에 그치지만 사슬의 스핀 갭보다 크다. 실제 틈의 변화는 결합이 어떤 들뜸을 섞는지에 달려 있다. 두 수의 대소만으로 틈이 닫힐지는 결정할 수 없다.',y+6,orange)
end(4,y)
title(5,'04    /    아날로그 양자 시뮬레이션    ·    Semeghini 등 [3]과 Vu 등 [4]','원자 219개로 읽은 것은 무엇인가')
y=section('삼각형들이 꼭짓점에서 만나는 카고메 격자를 그린 뒤 각 변의 가운데에 루비듐 원자를 하나씩 놓는다. 이 점들만 보면 루비 격자다. 레이저가 원자를 높은 에너지의 리드베리 상태로 들뜨게 하면, 이웃 원자가 함께 들뜨기 어려워진다. [3]',139)
y=head(y+15,'꼭짓점에서 세는 수와 원자에서 세는 수')
rect(L,y,A,123,blue,4)
x=L+86
for i,(u,v) in enumerate([(-57,-33),(57,-33),(57,33),(-57,33)]):
 line(x,y+56,x+u,y+56+v,navy,1.7);dots(x+u*.54,y+56+v*.54,6,orange if i==0 else teal)
dots(x,y+56,3.6,navy)
text(x,y+107,'변 넷에 원자 네 개',9.3,'B',navy,'center')
for i,(c,txt) in enumerate([(orange,'들뜬 원자'),(teal,'들뜨지 않은 원자')]):
 xx=L+177+124*i;dots(xx,y+23,4.6,c);text(xx+10,y+26,txt,9.5,'B',navy)
para('왼쪽 꼭짓점에는 들뜬 변이 하나 닿는다. 실험에서 레이저의 주파수 차이와 구동 세기의 비 Δ/Ω가 4 부근일 때, 배열 내부 꼭짓점의 약 80%가 이 조건을 만족했다. 내부 원자의 약 1/4이 들떴다.',y+52,10.1,15.7,'K',ink,L+172,A-188)
y=caption(y+141,'그림 3   /   편집부 개념도. [3] 그림 1A–E와 식 (1)에 근거한 국소 예시다. 원자 간격 a = 3.9 μm, 봉쇄 반경 2.4a, Ω/(2π) = 1.4 MHz. 원자 들뜸 밀도를 셀 때 가장자리 세 층을 제외했다.')
y=para('점유 통계만으로는 여러 배열이 양자적으로 겹쳐 있는지 알기 어렵다. 이를 살피기 위해 연구진은 닫힌 경로를 따라 들뜸의 홀짝을 읽고, 서로 다른 배열을 연결하는 연산의 상관관계도 측정했다. [3, 그림 2·3]',y+7)
y=head(y+14,'같은 준비 과정을 두 계산법으로 따라가면')
y=grid(y-3,[174,100,A-274],['계산 방법 또는 기준','얽힘 지표 γ','근거와 조건'],[
['자스트로 파동함수','약 0.38','219개 자리, 열린 경계, 준비 종료 시점'],
['근사 대칭 신경망 양자상태','약 0.60','같은 배열과 시점, 두 계산 모두 영역 크기 4'],
['이상적인 위상 질서','ln 2 ≈ 0.69','이론적 기준값']],9.6)
y=caption(y+17,'표 2   /   리뷰 재구성. [4] 그림 2b, 보충 그림 S3b. 영역별 2차 레니 엔트로피를 조합한 위상 얽힘 엔트로피다. 두 계산의 차이는 파동함수 표현에 따른 민감도를 보여 준다. 219개 원자에서 직접 측정한 수치는 아니다.')
y=box('별도의 384개 자리 계산은 경계를 주기적으로 이었다. Ω를 고정하고 주파수 차이를 Ω 단위로 −2에서 4.5까지 선형으로 바꾸자 중간 속도에서 γ가 ln 2에 가까워졌다. 같은 끝점의 바닥상태 계산에서는 들뜬 원자가 규칙적인 무늬를 이룬다. 준비한 상태와 평형을 구분해야 한다. [4, 그림 3b·5a]',y+4)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139)
y=head(y+12,'결합 하나를 뺄 때 달라지는 것')
y=grid(y-3,[114,A-114],['구성','확인할 근거와 제안'],[
['1    전자의 경로','[1, 2]의 표 1과 그림 2에서 경로 번호를 이온 쌍으로 바꿔 읽는다. 티타늄에서 플루오린 위치와 점유 궤도에 따라 어떤 경로가 약해지는지 보충자료와 대조한다.'],
['2    사슬의 끝','[2] 그림 5d의 크기별 틈을 출발점으로 삼는다. J1과 J6을 따로, 또 함께 복원하고 사슬 수와 길이를 바꿨을 때 외삽한 틈이 유지되는지 비교할 계산을 설계한다.'],
['3    결정과 장치','사슬에 수직인 방향의 들뜸 분산을 비탄성 중성자 산란으로 구별할 수 있을지 본다. [3, 4]의 원자 들뜸 억제만으로는 두 스핀이 방향을 맞바꾸는 항을 어떻게 구현할지 정해지지 않는다.']],9.8)
y=head(y+27,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 위한 글이다. '+a['plans'][1][2]+' [3]의 닫힌 경로와 [4]의 부분 영역을 같은 배열에 표시하고, 실험에서 직접 얻는 양과 파동함수 계산으로 추정하는 양을 가려낸다.',y)
y=head(y+15,'외부 공유용 문안')
y=box(a['share'],y-4)
y=head(y+14,'다음 조사에서 확인할 자료')
y=grid(y-5,[90,A-90],['주제','후속 확인'],a['watch'],9.65)
end(6,y)
title(7,'참고문헌    /    2026년 12월 26일 기준','원논문과 검증 범위')
y=para('12월 24–26일의 Physical Review Letters, Physical Review B, Physical Review X와 PRX Quantum을 고정호와 대조했다. Nature 계열과 Artificial Intelligence Review는 공식 목록 접속 오류로 23일 이후의 전체 범위를 확인하지 못했다. 추가로 검증한 관련 AI 리뷰는 없다.',137,10.4,17.5)+14
eds=['2605.28821v1','2612.02449v1','2104.04119v1','2512.09040v2']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url='https://arxiv.org/html/'+eds[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.7,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.6,14.3,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.6,14.8,'K',teal,L+24,A-24)+14
y=head(y+5,'도표와 저자 공개본')
for i,edition in enumerate(eds):
 text(L+i*127,y,'['+str(i+1)+'] '+edition,9.5,'B',teal,url='https://arxiv.org/html/'+edition)
y=caption(y+23,'각 참고문헌의 링크는 도표를 대조한 저자본으로 연결된다. 그림과 표는 해당 판본의 수치 및 물리적 관계로 편집부가 새로 그렸다. 출판사 원그림이나 곡선을 복제하지 않았다. [1]의 데이터와 코드 공개 기록은 확인했으며 파일을 실행하거나 실험을 재현하지 않았다.')
y=box('근거 해석   /   [1]과 [2]에는 공통 저자 세 명이 있다. 두 연구는 물질을 바꿔 비교할 수 있는 연속 연구다. [3]의 실험과 [4]의 수치 계산은 티타늄 결정의 스핀 갭을 독립적으로 검증한 결과가 아니다.',y+7)
end(7,y)
doc.save()
