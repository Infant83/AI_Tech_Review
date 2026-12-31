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
os.environ['SOURCE_DATE_EPOCH'] = str(1798728000)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('카고메 스핀 모형의 시간발전과 제어 회로의 압축')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 31     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    양자 시뮬레이션과 응집물질',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+6,'회로에서 센 것과 실험에서 측정한 것')
y=grid(y-3,[107,119,A-226],['연구','질문','방법과 결과'],a['comparison'],9.65)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+16)
y=caption(y+5,'12월 31일 조사   /   새로 확인한 PRL 한 편을 중심으로 제어 방식, 게이트 구현, 물리량 측정을 다룬 선행 연구를 비교했다. 날짜가 따로 표시되지 않은 연구는 2026년 자료다. 판본과 출처는 7쪽에 적었다.')
end(1,y)

title(2,'카고메 격자    /    시간발전 회로 [1, 2]','두 경로가 같은 게이트를 쓰는 이유')
y=section('스핀들이 상호작용하면 양자상태가 시간에 따라 바뀐다. 이 변화를 정하는 연산자가 해밀토니안 H다. 에너지가 E로 정해진 상태는 시간이 흘러도 각 자리에 있는 스핀을 측정할 확률이 그대로다. 바뀌는 것은 위상이다. 위상이 돌아간 각도를 읽으려면 비교할 다른 경로가 필요하다.',139)
y=head(y+14,'한쪽은 앞으로, 다른 쪽은 뒤로')
rect(L,y,A,172,blue,6)
text(L+16,y+24,'보조 큐비트가 고르는 시간 방향',11,'B',navy)
text(R-16,y+24,'에너지 고유상태  ·  ℏ = 1',9.7,'K',slate,'right')
for i,(direction,phase,co) in enumerate([('앞으로   +t/2','위상  −Et/2',teal),('뒤로       −t/2','위상  +Et/2',navy)]):
 z=y+39+48*i
 pill(L+16,z,93,'경로 '+str(i+1),slate)
 arrow(L+116,z+16,L+143,z+16,slate)
 pill(L+151,z,145,direction,co)
 arrow(L+304,z+16,L+334,z+16,slate)
 pill(L+342,z,A-358,phase,co)
text(L+A/2,y+151,'경로 1의 위상에서 경로 2의 위상을 빼면  −Et',11.4,'B',navy,'center')
y=caption(y+192,'그림 1   /   편집부 개념도. [1] 식 (6)과 [2]의 두 경로를 에너지 E인 상태에 적용했다. 화살표는 계산 순서를 뜻한다. 위상은 한 바퀴를 돌면 같은 값으로 읽힌다. 이 그림은 에너지 측정 결과를 나타내지 않는다.')
y=head(y+17,'제어할 층만 남겨 두는 설계')
y=para('게이트 하나하나에 보조 큐비트를 연결해 켜고 끄려면 그만큼 연산이 더 든다. 두 경로의 위상차가 같다면 한쪽은 그대로 두고 다른 쪽만 t만큼 진행시켜도 되고, 양쪽을 반대 방향으로 절반씩 진행시켜도 된다. 두 번째 표현을 쓰면 두 경로를 함께 설계할 여지가 생긴다.',y)
y=para('연구진은 일부 층을 건너뛰면 한 방향으로, 전부 통과하면 반대 방향으로 진화하도록 게이트를 함께 조정했다. 이때 건너뛰는 층에만 제어가 필요하다. 앞선 연구에서는 이 방식으로 삼각 격자의 이징 모형을 다뤘다. 이번에는 교환 상호작용과 외부장이 있는 카고메 모형에 적용했다.',y+7)
y=box('회로를 처음 만들 때는 두 경로가 공유하는 층에 짧은 시간 조각을 차례로 적용하는 트로터 근사를 넣고, 제어할 층은 아무 변화도 일으키지 않는 항등 연산으로 시작했다. 이후 고전 컴퓨터로 두 경로의 오차를 함께 줄였다.',y+10)
end(2,y)

title(3,'국소성과 검증    /    [1, 5]','12개에서 맞춘 게이트를 48개로 옮기다')
y=section('이웃한 스핀끼리만 직접 상호작용하면 한 자리에서 시작한 변화가 멀리까지 영향을 미치는 데 시간이 걸린다. 그동안은 작은 격자의 주변 환경이 큰 격자와 비슷하다. 연구진은 같은 국소 환경에서 같은 게이트를 반복하는 방식으로 큰 회로를 만들었다.',139)
y=head(y+12,'회로를 조정한 크기와 성능을 확인한 크기')
rect(L,y,A,164,blue,5)
for i,(n,k,lab) in enumerate([(12,2,'정확 대각화'),(27,3,'텐서망   D = 4'),(48,4,'텐서망   D = 3')]):
 x=L+85+i*169
 text(x,y+22,f'스핀 {n}개',11,'B',navy,'center')
 for aa in range(k):
  for bb in range(k):
   cx=x+(aa-(k-1)/2)*23
   cy=y+79+(bb-(k-1)/2)*21
   pts=[(cx,cy-7),(cx-7,cy+5),(cx+7,cy+5)]
   for p,q in zip(pts,pts[1:]+pts[:1]):line(*p,*q,gray,1.25)
   for p in pts:dots(*p,2.4,teal if i==0 else navy)
 text(x,y+145,lab,10.1,'B',teal,'center')
 if i<2:line(x+84,y+16,x+84,y+148,gray)
y=caption(y+183,'그림 2   /   리뷰 재구성. [1] 그림 1·3의 크기와 계산 조건을 표시했다. 삼각형 하나가 세 스핀인 단위 칸 하나다. 점은 스핀 수를 세기 위한 표시로, 단위 칸 사이의 결합과 주기 경계는 생략했다. 두 큰 계 모두 12개에서 출발했다.')
y=head(y+14,'약 1%라는 수치가 나온 과정')
y=para('연구진은 48개 스핀을 각각 독립적으로 정한 무작위 곱상태 20개를 준비했다. 각 상태에서 압축 회로와 더 촘촘한 4차 트로터 계산으로 모형 시간 t = 0.1까지 진행했다. 두 출력 상태의 내적을 절댓값으로 바꿔 제곱한 뒤, 그 값의 평균을 1에서 뺐다. 이 값이 평균 비충실도다.',y)
y=para('큰 격자에서는 얽힘을 텐서망의 연결에 나눠 담는 PEPS 계산을 썼다. 연결에 쓸 수 있는 차원 D가 작을수록 표현할 수 있는 상태가 제한된다. 48개에서는 27개보다 이 차원을 더 낮췄다. 저자들은 48개에서 오차가 커진 원인으로 계산 자원의 제약을 지목했다. 12개에서 정확히 대각화한 해밀토니안과 달리, 48개의 기준 계산에도 시간 분할과 텐서망 근사에 따른 오차가 남는다.',y+8)
y=box('연구진은 보충 그림 S3에서 파울리 연산자가 어떻게 바뀌는지도 추적했다. 이 방법으로 얻는 국소 비충실도는 전체 비용에 상한을 주는 별도 지표다. 식 (S38)의 상한 관계와 유한한 항만 남긴 수치 추정을 구분해야 한다.',y+10)
end(3,y)
title(4,'게이트 합성과 실험    /    [1, 3, 6]','회로 속 960개와 실험실의 한 개')
y=section('두 스핀 사이에 필요한 연산을 정했다면, 다음에는 장치가 수행할 수 있는 게이트로 바꿔야 한다. 임의의 두 큐비트 연산은 얽힘을 만드는 B 게이트 두 번과 단일 큐비트 회전으로 구성할 수 있다. 연구진이 B 게이트를 단위로 비용을 센 이유다. 다만 보조 큐비트까지 관여하는 제어 연산에는 이 두 번이라는 규칙을 바로 적용할 수 없다. 연구진은 이 부분을 BQSKit으로 따로 분해했다.',139)
y=head(y+10,'총량과 순서가 정해진 경로')
rect(L,y,A,128,blue,5)
for i,(label,n,co) in enumerate([('전체 회로',960,navy),('가장 긴 경로',476,teal)]):
 z=y+18+39*i
 text(L+13,z+16,label,10.3,'B',navy)
 w0=(A-156)*n/960
 rect(L+102,z,w0,22,co,2)
 text(L+109+w0,z+16,str(n),10,'B',co)
for j in range(5):
 x=L+102+(A-156)*j/4;line(x,y+88,x,y+93,slate)
 text(x,y+106,str(j*240),8.5,'K',slate,'center')
text(L+13,y+106,'B 게이트 수',9,'B',slate)
y=caption(y+146,'그림 3   /   리뷰 재구성. [1] 결론과 보충 VI절. 48개 스핀, t = 0.1의 같은 제어 회로에서 집계한 수다. 경로에 있는 476개는 전체 960개에 포함된다. 단일 큐비트 회전이나 배선에 드는 시간은 나타내지 않는다.')
y=head(y+10,'1회의 게이트 오차를 측정한 실험')
y=para('Chen 연구진은 초전도 큐비트 두 개 사이의 교환 상호작용을 조절하면서 한쪽을 구동했다. 무작위 연산을 섞은 회로의 길이에 따라 측정 분포가 이상적인 예측에서 얼마나 벗어나는지 살폈다. 이 교차 엔트로피 벤치마킹에서 40 ns 펄스로 만든 B 게이트 하나의 오차는 0.50%였다. [3, 그림 4a]',y)
y=grid(y+5,[134,A-134],['다른 연산의 오차','[3] 그림 4b–d와 원자료 대조'],[['임의의 두 큐비트 연산','B 게이트 두 번과 단일 큐비트 회전으로 합성한 연산의 평균 오차는 논문에서 1.34%다.'],['편집부 산술 대조','원자료 9행의 153개 값을 모두 평균하면 1.3416%다. 그림 4c 설명은 152개로 적어 표본 수 차이는 미해결이다.']],9.4)
y=box('0.50%를 960번 누적해 장치의 성공률을 예측할 근거는 부족하다. 칩에서 동시에 동작하는 쌍의 간섭과 제어 오차가 어떻게 쌓이는지 따로 측정해야 한다. [1]에서 다룬 이온트랩용 B 게이트는 구현 제안이다.',y+14)
end(4,y)

title(5,'양자 프로세서에서 읽은 물리량    /    [4]','두 입자를 모두 찾은 표본에서 읽은 것')
y=section('격자 가운데에서 출발한 입자 두 개가 얼마 뒤 어디에 있는지 알고 싶다면 각 자리가 차 있을 확률을 구하면 된다. D’Anna 연구진은 한 자리에 입자가 하나까지만 들어가는 하드코어 보손을 5×4 격자에 놓고, 압축한 회로를 이온트랩 장치 Quantinuum H1에서 실행했다.',139)
y=head(y+13,'측정값을 고르는 단계가 결과에 들어간다')
rect(L,y,A,143,blue,4)
for i,(s,t,u) in enumerate([('측정 배정','2,000회','등방성 조건'),('입자 수가 2인 표본','48.0%','전체 배정 대비'),('자리별 점유율','0.0062','평균절대오차')]):
 x=L+85+i*169
 text(x,y+36,s,10.3,'B',slate,'center')
 text(x,y+80,t,18,'B',navy if not i else teal,'center')
 text(x,y+112,u,10,'K',slate,'center')
 if i<2:arrow(x+65,y+73,x+102,y+73,orange)
y=caption(y+163,'그림 4   /   리뷰 재구성. [4] 저자판 v2 부록 C, 표 II. 가로와 세로의 결합 비가 1이고 모형 시간 T = 1.2일 때다. 화살표는 분석 순서다. 마지막 수는 20개 자리에서 각각 기준 점유율과의 절대차를 구해 평균한 값이다.')
y=head(y+14,'비교 대상이 달라지면 질문도 달라진다')
y=para('같은 표에서 트로터 회로의 평균절대오차는 0.073이고 입자 수 조건을 통과한 비율은 14.7%다. 이 열은 장치의 잡음을 모사한 에뮬레이터에서 구했다. 두 열의 차이에는 회로와 실행 환경이 함께 바뀐 효과가 들어갈 수 있다.',y)
y=para('카고메 계산은 상태 전체의 겹침을 물었다. 점유율은 상태의 한 측면만 드러낸다. 두 상태가 같은 위치에 같은 확률로 입자를 놓더라도, 서로 다른 입자 배치 사이의 상대 위상은 다를 수 있다. 그래서 점유율만으로 전체 상태의 비충실도를 정할 수 없다.',y+9)
y=box('후속 실험 제안   /   작은 카고메 격자에서 특정 이웃 쌍의 스핀 상관관계를 골라 정확 대각화와 비교한다. 측정값을 걸러 낼 때는 선택 기준과 통과 비율을 함께 공개하고, 모든 표본을 쓴 결과도 나란히 제시한다.',y+10)
y=anchor(y+10,'관련 글    12월 6일 Daily Quantum Brief    /    격자에서 두 입자를 추적한 실험','https://infant83.io/AI_Tech_Review/briefings/2026-12-06/')
end(5,y)

title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139)
y=head(y+8,'첫 번째 단서   /   최적화가 수렴하는 조건')
y=para('국소적이고 병진 대칭인 해밀토니안의 시간발전을 아주 짧게 나눈다. [1] 정리 1은 최소 깊이 회로에서 각 초기 게이트를 생성하는 연산자의 크기에 상한을 둔다. 이 조건 아래에서 경사하강법이 수렴하는 이유를 설명하고, 짧은 회로를 이어 붙였을 때 필요한 게이트 수를 따진다. 저자들이 얻은 상한은 스핀 수와 시간의 곱에 오차 허용치 등으로 정해지는 로그의 거듭제곱이 붙는 형태다.',y)
y=para('후주의 제어 회로 논의와 보충 VII절을 함께 읽는다. 정리 1과 따름정리 3은 제어 회로를 범위에서 제외한다. 고전 최적화에 필요한 반복 횟수도 따로 확인해야 한다.',y+7)
y=head(y+13,'두 번째 단서   /   경계와 수치 근사를 분리하는 대조')
y=grid(y-3,[105,A-105],['바꿀 조건','검증할 근거와 판단 기준'],[['학습 격자와 시간','[1, 2, 5]의 국소성 조건을 비교한다. 더 큰 격자에서 다시 맞춘 회로와 12개에서 옮긴 회로의 상관관계가 언제 갈라지는지 본다.'],['검증 계산의 정밀도','초기 상태와 회로를 고정하고 PEPS 결합 차원, 트로터 간격, 파울리 전파에서 버리는 항의 기준을 하나씩 바꾼다.']],9.5)
y=head(y+21,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 위한 제안이다. '+a['plans'][1][2]+' [1, 3, 4]의 서로 다른 기기 조건을 구분한다.',y)
y=para('AIR의 양자 머신러닝 리뷰 [7]는 실제 장치와 모사 연구를 함께 다루며 회로 깊이와 잡음을 주요 제약으로 꼽았다. 검색은 2025년 6월까지다. 이번 기획에는 두 실행 환경을 구분하는 비교 기준만 가져온다.',y+6)
y=head(y+12,'다음 조사')
y=grid(y-3,[89,A-89],['대상','남은 질문'],a['watch'],9.25)
end(6,y)

title(7,'원문과 판본    /    2026년 12월 31일 기준','외부 공유용 문안과 참고문헌')
y=box(a['share'],120)
y=para('APS 고정 호에서 PRL 1편, PRB 10편, PRX 1편이 추가됐다. PRX Quantum은 최신 목록 첫 쪽 접근이 막혀 호 목록과 피드를 대조했다. Nature 계열의 최신 표시일은 24일, AIR는 23일로 그 이후는 미확정이다.',y+4,9.7,15)+10
links=['https://journals.aps.org/prl/abstract/10.1103/5m48-dc9z','https://journals.aps.org/pra/abstract/10.1103/j26w-w48j','https://www.nature.com/articles/s41567-025-02990-x','https://arxiv.org/html/2507.01883v2','https://journals.aps.org/prxquantum/abstract/10.1103/PRXQuantum.3.040302','https://arxiv.org/abs/quant-ph/0312193','https://link.springer.com/article/10.1007/s10462-026-11744-x']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.5,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.15,13.1,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.2,13.7,'K',teal,L+24,A-24)+9
for i,(t,u) in enumerate([('[1] 저자판 v2','https://arxiv.org/html/2605.17067v2'),('[2] 저자판 v2','https://arxiv.org/html/2511.21225v2'),('[1] 관련 코드','https://github.com/erenaykrcn/ccU'),('PRB 후속 논문','https://journals.aps.org/prb/abstract/10.1103/zd64-w5j8/')]):
 text(L+131*i,y+8,t,9.4,'B',teal,url=u)
y=caption(y+30,'[1] 관련 코드에서 확인한 27개 스핀 예제는 48개 조건과 다르다. 편집부(AEDAUT)가 집필하고 별도의 AI가 한영 원고와 PDF를 교차 감수했다. 인적 감수나 저자 계산 재현은 하지 않았다.')
end(7,y)
doc.save()
