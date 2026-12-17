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
os.environ['SOURCE_DATE_EPOCH'] = str(1797518400)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('키타예프 벌집 모형의 경계 상관과 고압 수소화물의 전이 온도')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 17     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def doi(j):return 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11214075/' if j==8 else 'https://doi.org/'+refs[j-1][-1]
def caption(y,s):return para(s,y,9.1,14,'K',slate)
def section(s,y):return para(s,y,10.8,18.6)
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
from reportlab.lib.utils import ImageReader
def sourceplot(number,x,y,w):
 img=ImageReader(str(root/'artifacts'/f'ali-fig{number}.png'))
 iw,ih=img.getSize(); h=w*ih/iw
 doc.drawImage(img,x,H-y-h,w,h)
 return y+h
def credit(n,panels,y):
 text(L,y,f'A. Ali et al. [1]   ·   PRX Quantum 7, 043052 (2026)   ·   Fig. {n}{panels}   ·   원도표 전체 발췌, 크기 조정',8.6,'K',slate,url=doi(1))
 text(R,y,'CC BY 4.0',8.8,'B',teal,'right',url='https://creativecommons.org/licenses/by/4.0/')
 return y+20
def subsection(x,y,t,w=226):
 return para(t,y,10.4,17.2,'K',ink,x,w)
title(1,'이번 호의 판단   /   EXECUTIVE SUMMARY',a['title'])
y=section(a['summary'][0],140)
y=section(a['summary'][1],y+5)
y=head(y+17,'새로 확인한 연구 여섯 편')
cols=[91,154,A-245]
y=row(y-6,cols,['연구','질문','확인한 결과와 조건'],navy,True)
for i,r in enumerate(a['comparison']):
 y=row(y,cols,r,white if i%2 else blue,sz=9.7)
y=head(y+32,'어떤 측정으로 모형을 가려낼까')
y=section('자석 내부의 결합을 추정하는 방법은 여럿이다. 평균 자화가 비슷한 모형을 고른 뒤, 경계에서 자극이 어느 쪽으로 더 잘 퍼지는지를 비교하는 리뷰를 제안한다. 고압 수소화물에서는 저항을 어느 시점에 판정하는지가 구조 예측을 평가할 때 중요하다.',y)
y=caption(y+7,'12월 16–17일 온라인 공개분을 한국시간 17일에 대조했다. [2]는 2025년의 중성원자 실험이다. 7쪽에 자료별 판본과 열람 범위, 출처 링크를 모았다.')
end(1,y)
title(2,'양자 시뮬레이션   /   PRX QUANTUM','경계의 세 점에서 방향을 알아내는 법')
y=section('자석에서 스핀들이 어떤 질서를 이루는지 알아보려면 흔히 자화부터 잰다. 그런데 스핀 하나하나가 어느 방향을 선호하는지 조사해도 드러나지 않는 질서가 있다. 키타예프 모형에서는 계 전체의 위상 질서가 가장자리를 따라 한쪽으로 전파되는 들뜸으로 나타날 수 있다. [1, 9]',140)
y=section('Ali 연구진은 벌집 가장자리에서 왼쪽 L, 가운데 C, 오른쪽 R을 골랐다. C에 자극을 준 뒤 L과 R에 어떤 흔적이 남는지 보려면 처음 C와 나중에 측정한 양쪽 스핀의 z 성분 사이의 상관을 구하면 된다. 아래에서 분홍색은 왼쪽, 청록색은 오른쪽, 주황색은 C 자체의 신호다.',y+6)
y=sourceplot(3,L,y+6,A)
y=credit(3,'(a–c)',y+15)
y=caption(y,'가로축은 모형 시간, 세로축은 두 시점의 스핀 상관의 절댓값이다. 점선은 수치 기준해, 실선은 잡음 없는 회로 모사다. 육각형은 장치 측정값, 별은 조건에 맞는 표본을 선별한 값이다. 물리적으로 가능한 상관의 크기는 1 이하다. 세 회로의 유한한 측정 결과를 조합하다 보면 추정값이나 오차막대가 1을 넘을 수 있다.')
y=head(y+15,'가운데 패널과 오른쪽 패널에서 색의 순서가 뒤바뀐다')
y=section('결합 방향에 따라 두 스핀의 x, y, z 중 어느 성분끼리 결합할지가 정해진다. (a)에서는 z 결합이 다른 두 결합보다 여섯 배 강하다. 좌우 신호에 뚜렷한 차이가 없다. 세 결합을 같게 한 (b)에서는 시간이 지나며 왼쪽 상관이 커지고 오른쪽 상관은 작아진다. (c)에서는 반대다.',y)
y=box('J = 0, 경계장 h = 0.1. (a)는 Kx = Ky = −1/6, Kz = −1이고 (b, c)는 모두 −1이다. 자기장 효과를 나타내는 세 스핀 항의 계수 V는 (a, b)에서 +0.3, (c)에서 −0.3이다. 연구진은 h와 V를 따로 조절했다. (a, b)는 H2-1, (c)는 H2-2로 실행했다. (c)의 첫 시점은 오른쪽 신호가 크게 요동해 재측정했다.',y+4)
end(2,y)
title(3,'양자 시뮬레이션   /   상호작용과 회로 비용','실제 자석에 한 걸음 더 다가가면')
y=section('실제 자석에서는 한 방향의 결합에서도 세 성분이 모두 상호작용할 수 있다. 하이젠베르크 교환 J가 그 예다. 이 항을 더하면 키타예프 모형을 정확히 풀 수 있게 해 주던 성질이 깨진다. 그래도 가장자리 신호에는 한쪽으로 흐르던 성질이 남을까? [1, 9]',141)
top=y+4; bot=sourceplot(4,L,top,217)
x=L+240;w=A-240
text(x,top+18,'같은 장치로 비교한 두 세기',13,'B',teal)
z=subsection(x,top+43,'두 패널 모두 퀀티넘 H2-1에서 측정했다. 세 방향의 키타예프 결합은 모두 −1, V = 0.3, h = 0.1로 고정했다. 가로축은 모형 시간, 세로축은 상관의 절댓값이다.',w)
z=subsection(x,z+9,'(a) J = 0.05에서 분홍색 L과 청록색 R이 벌어진다. (b) J = 0.2에서는 두 신호가 가까워진다. 주황색은 C이고, 점선과 실선은 각각 수치 기준해와 잡음 없는 회로 모사다. 육각형은 표본 선별 전 측정값이다.',w)
z=subsection(x,z+9,'시간이 0보다 큰 각 지점에서 실수부용 회로 하나와 허수부용 회로 두 개를 각각 750회 실행했다. 세 회로의 결과를 합쳐 상관을 구했다. 첫 시점은 따로 측정한 ZZ 에너지 자료에서 얻었다.',w)
z=para('출판본 식 (10)과 부록 A. 원도표의 오차막대를 보존했다. 음영과 선에 별도 신뢰수준을 부여하지 않았다.',z+5,9,14,'K',slate,x,w)
y=credit(4,'(a, b)',max(bot+15,z+5))
y=head(y+8,'한 단계에 들어간 두 큐비트 게이트가 두 배로 늘었다')
y=section('ZZ 회전 게이트는 두 스핀의 z 성분을 결합한다. 한 시간 단계에 들어간 이 게이트의 수는 그림 3에서 54개, 그림 4에서 108개였다. 연구진은 비슷한 수의 게이트로 비슷한 시간까지 가려고 시간 간격을 0.10에서 0.15로 늘렸다. 이 수에는 초기 상태를 만드는 비용이 빠져 있다. [1, 표 II]',y)
y=box('22개 스핀의 고전 계산으로 구한 바닥상태를 기준으로 준비 회로를 조정했다. 여기서 관측한 비대칭은 위상 질서의 단서다. 체른 수나 물질의 열전도도를 직접 측정하지 않았으며, 고전 계산보다 빠르다는 비교도 없다.',y+3)
end(3,y)

title(4,'계산과 관측   /   위상 질서와 교환 결합','같은 위상 질서도 측정 방법은 다르다')
y=section('벌집 경계 신호를 해석할 때 비교할 만한 실험이 있다. 2025년 중성원자 연구진은 여러 지점에서 잰 상관으로 실험 상태를 설명할 해밀토니안을 추정했다. 그 모형에서 체른 수를 계산해 0에서 1로 바뀌는 과정을 조사했다. 이 정수는 서로 다른 위상 상태를 가려낸다. [1, 2]',142)
y=head(y+15,'전하가 얼마나 이동했는지로 위상을 구별한다')
y=section('Chen 연구진은 2° 비튼 두 층의 MoTe₂를 3 × 4개의 모아레 셀로 나타냈다. 정공 채움이 2/3일 때 에너지가 비슷한 세 상태가 있다. 도넛처럼 양 끝을 연결한 계산 영역에 자속 한 양자를 넣으면 시작 상태가 다른 상태로 바뀔 수 있다. 연구진은 이때 옆 방향으로 이동한 전하를 분극의 위상 변화로 구했다. [3]',y)
y+=1
cols=[153]+[(A-153)/3]*3
y=row(y,cols,['시작 상태의 운동량 K','(0, 0)','(1, 0)','(2, 0)'],navy,True)
y=row(y,cols,['이동 전하의 크기 / e','0.667','0.664','0.667'],pale)
y=caption(y+16,'리뷰 재구성  ·  Chen 등 [3], 저자판 v1 그림 2(a) 본문. e는 기본전하다. 경계 위상을 2π만큼 바꿨다. 세 값은 서로 다른 상태에 대한 고전 신경망 변분 몬테카를로 계산값이다. 각 상태의 분수 응답과 세 상태 전체의 체른 수는 구분해야 한다.')
y=head(y+16,'어느 원소를 넣을지 결정하는 데 쓰는 스핀 모형')
y=section('Ono 연구진은 삼각격자 자석 X₂BaCo(PO₄)₂에서 수직 방향과 평면 내 스핀 성분의 교환 결합 비 Δ를 계산했다. X를 바꾸면 코발트 주변의 결정장과 스핀궤도 결합이 경쟁하는 조건도 변한다. 두 결합이 같아지는 Δ = 1을 경계로 어느 성분의 결합이 더 강한지 달라진다. [4]',y)
y+=6
rect(L,y,A,126,blue,5)
text(L+16,y+19,'X',9.8,'B',navy)
text(L+65,y+19,'교환 결합 비   Δ = Jzz / Jxy',9.8,'B',navy)
x=L+65;dx=303
for i,(el,val) in enumerate(zip(['Na','K','Rb','Cs'],[1.1,.8,.6,.4])):
 yy=y+35+19*i;text(L+16,yy+3,el,10,'B',navy)
 rect(x,yy-5,dx*val,10,teal);text(x+dx*val+9,yy+3,f'{val:.1f}',9.5,'B',ink)
for v in (0,.5,1):
 line(x+v*dx,y+25,x+v*dx,y+102,orange if v==1 else slate,.8)
 text(x+v*dx,y+116,str(v),9,'B',orange if v==1 else slate,'center')
y=caption(y+144,'리뷰 재구성  ·  Ono 등 [4], 저자판 v2 표 S1의 계산치. 밀도범함수 이론과 바니에 궤도에서 출발해 강결합 전개로 구했다. 일부는 가상 치환 구조다. Na 화합물의 선행 연구 추정치는 약 1.7로 계산값과 차이가 있다.')
y=box('삼각격자에서 얻은 Δ를 벌집의 J에 그대로 넣을 수는 없다. 양자 시뮬레이터로 재료를 연구하려면 우선 결정 구조에 맞는 격자를 고르고, 그 위에서 어느 결합을 얼마나 바꿔 볼지 정해야 한다. 이때 제일원리 계산은 실험할 범위를 좁혀 준다.',y+3)
end(4,y)
title(5,'재료 역설계   /   NATURE','저항이 떨어지기 시작한 뒤의 27 K')
y=section('란타넘과 스칸듐, 수소를 함께 압축한 연구 세 편이 12월 16일에 공개됐다. 270 K 부근의 전이는 물이 어는 온도에 가까워 눈길을 끈다. 이때 저항이 얼마나 줄었을까. Du 연구진이 시료 하나에 전극 네 개를 붙여 측정한 결과를 보자. [5–7]',140)
top=y+4
rect(L,top,A,138,blue,5)
text(L+17,top+21,'시료 S1    /    압력 246 GPa    /    온도 변화율 0.1 K/분',10.3,'B',navy)
def temp(t):return L+37+(t-220)*(A-74)/60
yy=top+88
line(temp(220),yy,temp(280),yy,slate,1)
for t in range(220,281,10):
 x=temp(t)
 line(x,yy-4,x,yy+4,slate,1);text(x,yy+18,str(t),9.3,'K',ink,'center')
text((L+R)/2,yy+39,'온도 (K)',9.6,'B',navy,'center')
for t,lab,c in [(237,'저항 0   약 237 K',teal),(264,'하강 시작   약 264 K',orange)]:
 x=temp(t)
 text(x,top+46,lab,10.5,'B',c,'center')
 line(x,top+54,x,yy,c,1.8);doc.setFillColor(color(c));doc.circle(x,H-yy,4.1,fill=1,stroke=0)
line(temp(237),top+67,temp(264),top+67,slate,.75)
rect(temp(250.5)-26,top+59,52,16,blue)
text(temp(250.5),top+70,'약 27 K',10,'B',navy,'center')
y=caption(top+156,'리뷰 재구성  ·  Du 등 [5], 출판본 그림 2a의 두 온도만 표시했다. 약 27 K는 편집부가 두 값을 뺀 결과다. 저항 0은 측정 분해능 이내라는 뜻이다. 냉각과 가열 사이의 이력 차이는 약 0.25 K였다.')
y=head(y+16,'시료 안에 여러 결정이 섞여 있었다')
y=section('S1의 회절 패턴에서는 육방정 LaSc₂H₂₄형의 기여가 가장 컸지만 LaH₁₀형 구조와 정체를 모르는 피크도 있었다. 전류가 통과하는 일부만 초전도 상태가 돼도 전극 사이의 전압이 사라질 수 있다. 어느 결정이 고온 전이를 일으켰는지 알려면 전류가 흐른 경로와 구조를 함께 확인해야 한다. [5]',y)
cols=[98,157,A-255]
y=row(y+4,cols,['연구와 압력','보고된 저항 0 최고 온도','해석에 영향을 주는 조건'],navy,True)
for i,rowdata in enumerate([
 ['Du [5] 240–260 GPa','243 K','여러 측정 중 최댓값이다. 위에 표시한 S1 측정에서는 약 237 K였다.'],
 ['Song [6] 195–268 GPa','냉각 262 K, 가열 287 K','14개 시료를 썼다. 온도계와 시료가 열평형에 도달하는 시간에 따라 온도 판독이 달라진다.'],
 ['Wu [7] 187–272 GPa','약 236 K','중수소 치환에 따라 전이가 낮아졌다. 제안된 입방정 구조의 수소 함량은 불확실하다.']]):
 y=row(y,cols,rowdata,blue if i%2==0 else white,sz=9.5)
y=head(y+28,'계산한 전이 온도와 비교하려면')
y=section('He 등은 2024년 250 GPa의 육방정 LaSc₂H₂₄에서 전자와 격자 진동의 결합을 계산했다. 전자 사이의 유효 반발을 나타내는 μ*를 0.16에서 0.10으로 낮추자 예측값은 296 K에서 331 K로 올랐다. 구조와 조성이 일치하는지 모르는 상태에서 이 예측값과 저항 하강 시작점의 차이를 계산 오차로 돌리기는 어렵다. [8]',y)
end(5,y)
title(6,'편집부 제안   /   다음 리뷰','자화 곡선이 같은 두 자석, 경계에서도 같을까')
y=section('자화 측정으로 스핀 모형을 정하거나 양자컴퓨터로 물질을 모사하려는 독자를 위한 기획이다. 11월 13일에 다룬 염화루테늄(α-RuCl₃) 연구에서는 비슷한 자화 곡선을 내놓은 후보들도 비열을 다르게 예측했다. 자화에 맞는 후보를 하나 더 찾는 일보다, 후보 사이의 차이를 가장 선명하게 드러낼 측정을 찾는 편이 유용할 수 있다.',140)
y=anchor(y+3,'앞선 논의    /    2026년 11월 13일 Daily Research Brief 열기','https://infant83.io/AI_Tech_Review/briefings/research/2026-11-13/')
y=box(a['plans'][0][1]+' Ali 등의 결과는 비교해 볼 관측량을 제안한다. 실제 염화루테늄에서 이 방법을 검증하는 일은 남아 있다.',y+1)
y=head(y+14,'후보를 가려낼 수 있는지 확인할 세 단계')
for i,t in enumerate([
 '같은 자기장 방향과 온도 범위의 자화 자료에 맞춘 모형을 고른다. 그때 사용하지 않은 비열 자료를 각 모형이 얼마나 잘 예측하는지 확인해 기존의 판별력을 정한다.',
 '벌집의 크기와 모양, 경계장, 측정 위치를 맞춘다. 추가 교환항을 포함한 각 모형에서 같은 시각의 왼쪽과 오른쪽 상관 크기를 뺀다. 측정점이 달라져도 차이가 유지되는지 계산한다.',
 '후보 간 차이를 유한 크기 효과와 회로 근사 오차, 측정 불확도와 비교한다. 차이가 충분히 크면 실제 자석에서 대응하는 동적 상관을 어떤 실험으로 확인할 수 있는지 검토한다.']):
 text(L,y,str(i+1).zfill(2),11.4,'B',teal)
 y=para(t,y,10.4,17.2,'K',ink,L+33,A-33)+5
y=head(y+11,'두 번째 기획    /    '+a['plans'][1][0])
y=section(a['plans'][1][1]+' 동일한 압력에서 얻은 회절, 전기 저항, 자기장에 따른 변화가 어느 결정 구조를 함께 지지하는지 비교한다.',y)
y=head(y+14,'외부 공유용 브리프')
y=section(a['external'],y)
y=head(y+14,'다음 조사에서 확인할 내용')
for name,s in a['watch']:
 text(L,y,name,9.8,'B',teal)
 y=para(s,y,9.7,15,'K',ink,L+84,A-84)+4
end(6,y)
title(7,'조사와 감수   /   출처','논문과 확인한 판본')
y=para('12월 17일 한국시간 기준으로 Nature 계열 연구 목록 13개와 리뷰·해설 목록 5개, APS 네 저널의 16–17일 공개분을 대조했다. 직전 조사보다 PRL 4건, PRX와 PRX Quantum 각 1건, PRB 25건이 늘었다. PRB 114권 31–36호에서 총 265건을 확인했다. [1, 3, 5–7]은 16일, [4]는 17일 온라인 공개됐다.',135,9.65,15.4)
y=para('Artificial Intelligence Review 최신 50편에서 새로 확인한 운전자 졸음 연구는 이번 비교에서 제외했다. 11월 12일 양자 머신러닝 리뷰의 파일은 앞선 판과 같았다. 표 15와 본문의 수치 차이는 여전히 확인이 필요하다.',y+4,9.65,15.4)
y+=10
links={1:'2507.08939v3',3:'2604.08702v1',4:'2606.06111v2',6:'2510.01273v2'}
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6)
 text(L,y+7,f'[{j}]',9.5,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+7,9.05,12.45,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+1,8.95,12.5,'K',teal,L+24,A-24-(99 if j in links else 0))
 if j in links:
  ver=links[j];text(R,y-12.5,ver,8.95,'B',teal,'right',url='https://arxiv.org/'+('pdf/' if j==6 else 'html/')+ver)
 y+=6
y=caption(y+5,'논문 서지와 오른쪽 저자판 번호를 누르면 원자료가 열린다. [1]의 원시 측정값은 공개 내려받기가 제한돼 있다. 편집부는 출판 자료와 명시한 저자판을 대조했다. 장치 실험이나 수치 계산을 독립적으로 재현하지 않았다.')
end(7,y)
doc.save()
