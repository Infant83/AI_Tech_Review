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
os.environ['SOURCE_DATE_EPOCH'] = str(1798814400)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('리드베리 원자 배열의 운동에너지 결합과 표면 부호의 논리 상태 측정')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2027. 01. 01     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def caption(y,s):return para(s,y,9.4,14.8,'K',slate)
def section(s,y):return para(s,y,11.5,20.0)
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
title(1,'핵심 요약    /    양자 시뮬레이션과 측정',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+6,'두 편의 연구와 배경이 된 두 가지 질문')
y=grid(y-3,[103,127,A-230],['연구','질문','방법과 결과'],a['comparison'],9.65)
y=para('12월 23일에 다룬 보조 원자 실험은 계산 도중 원자가 사라졌는지를 물었다. 이번에는 마지막 사진의 어두운 자리가 어떤 내부 상태를 나타내는지가 관건이다.',y+21)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+16)
y=caption(y+6,'2027년 1월 1일 조사   /   12월은 2026년이다. 12월 말 공개된 [1]과 [2]를 이번에 처음 확인했다. [3]과 [4]는 선행 연구다. 전자구조 계산과 양자 머신러닝의 후속 검토는 6쪽에 담았다.')
end(1,y)
title(2,'원자 하나에 세 상태를 담다    /    [1]','한 장의 사진에 남는 두 가지 답')
y=section('루비듐 원자 하나를 빛으로 만든 덫에 가두고 전자를 높은 에너지 준위로 들뜨게 만든다. 연구진은 이렇게 만든 리드베리 상태 세 가지에 각각 아래 스핀, 위 스핀, 홀이라는 역할을 맡겼다. 홀도 원자가 있는 자리다. 전자가 비어 있는 자리가 고체 안을 움직이는 모습을 원자의 내부 상태가 옮겨 가는 과정으로 구현했다.',139)
y=head(y+15,'어떤 상태를 골라 읽을까')
y=para('연구진은 특정 상태를 골라 다른 상태와 구별되도록 펄스를 가했다. 그 뒤 덫에 다시 잡힌 원자는 밝게, 잡히지 않은 원자는 어둡게 보인다. 아래 스핀만 밝게 보이는 설정에서는 홀과 위 스핀이 모두 어둡다. 두 자리가 어두울 때 가능한 조합은 네 가지다.',y)+3
rect(L,y,A,142,blue,5)
for i,(left,right,co,word) in enumerate([('홀','홀',slate,'따로 측정'),('홀','위',teal,'한 개씩'),('위','홀',teal,'한 개씩'),('위','위',slate,'따로 측정')]):
 x=L+23+i*122
 text(x+47,y+21,'위치 i       위치 j',9.2,'K',slate,'center')
 for j,t in enumerate([left,right]):
  u=x+22+50*j;dots(u,y+51,16.5,co)
  text(u,y+55,t,11,'B',white,'center')
 text(x+47,y+90,word,10.2,'B',co,'center')
line(L+17,y+102,R-17,y+102)
text(W/2,y+125,'두 자리 모두 아래 스핀이 아닌 경우  −  홀 두 개  −  위 스핀 두 개  =  홀과 위 스핀 한 개씩',10.1,'B',navy,'center')
y=caption(y+161,'그림 1   /   편집부 개념도. [1] 저자판 v1의 측정 방법과 상관관계 복원식을 두 위치에 적용했다. 각 항은 같은 초기 조건에서 측정 설정을 바꿔 구한 확률이다. 그림의 색은 분류를 나타낸다.')
y=head(y+13,'둘의 순서를 몰라도 풀리는 문제')
y=para('가운데 두 경우의 확률을 더한 뒤 2로 나누면 두 자리의 순서를 평균한 결합 확률을 얻는다. 여기에 각 경우의 단독 점유 확률을 곱해 만든 독립 기준을 같은 방식으로 평균해 빼면 연결 상관이 된다. 양수라면 두 입자가 서로 무관하게 분포할 때보다 자주 함께 나타난다.',y)
y=para('실제로는 모든 자리에 같은 측정 설정을 쓴다. 이상적인 두 자리의 아홉 가지 조합을 구하는 연립방정식에서 독립인 식은 여덟 개다. 따라서 위치 i가 홀이고 j가 위 스핀인 확률을 그 반대 경우와 일반적으로 분리할 수 없다. 두 경우의 합은 결정된다.',y+7)
y=box('검출 오류가 있으면 세 설정에서 원자를 놓칠 확률도 달라진다. 저자들은 이 영향을 수치 모형에 포함했다. 위 식은 이상적인 관계이며 실제 사진에서 모든 상태를 정확히 식별한다는 뜻은 아니다.',y+7)
end(2,y)
title(3,'37개 원자로 만든 삼각 격자    /    [1]','서로 가까워도 한곳에 갇히지 않는다')
y=section('처음부터 이웃한 자리에 두 입자를 놓았다면, 움직일 수 없는 두 입자도 가까운 채로 남는다. 연구진은 두 입자를 붙잡아 두던 빛의 효과를 서서히 줄였다. 5마이크로초가 지난 다음 둘이 서로 얼마나 떨어져 있는지, 그리고 두 자리를 잇는 선분의 중점이 어디에 있는지를 따로 살폈다.',139)
y=head(y+13,'같은 준비 조건에서 읽은 거리와 중점')
rect(L,y,249,209,blue,5);rect(L+260,y,A-260,209,pale,5)
text(L+15,y+22,'가    홀을 기준으로 본 여섯 이웃',10.4,'B',navy)
text(L+275,y+22,'나    두 자리의 중점이 나온 좌표 수',10.4,'B',navy)
cx=L+124;cy=y+108
for dx,dy,v0 in a['neighbor_vectors']:
 x=cx+dx*3.2;u=cy-dy*3.2
 line(cx,cy,x,u,slate,1.0);dots(x,u,5.8,teal)
 text(cx+dx*5.63,cy-dy*4.52+3.4,f'{v0:.2f}',10.4,'B',navy,'center')
dots(cx,cy,12,navy);text(cx,cy+3.5,'홀',9.8,'B',white,'center')
text(cx,y+191,'한 칸 14.7 μm   ·   연결 상관 × 10,000',9.3,'K',slate,'center')
u=L+278
text(u,y+55,'재포획된 원자가 35개인 사진 1,543장',9.7,'K',ink)
for j in range(121):
 x=u+((j%22)*9.65);v0=y+73+(j//22)*10
 rect(x,v0,7.8,7.8,teal if j<113 else '#B5CCD1',1)
text(u,y+151,'113곳에서 관측',12.2,'B',teal)
text(R-14,y+151,'8곳은 0회',10,'K',slate,'right')
text(u,y+173,'한 좌표에서 가장 많은 관측 횟수는 78회다.',9.35,'K',ink)
text(u,y+192,'한 칸은 중점이 놓일 수 있는 좌표 한 곳이다.',9.35,'K',ink)
y=caption(y+228,'그림 2   /   리뷰 재구성. [1] 출판본 그림 2e·f의 수치 표에서 다시 집계했다. 가는 변위마다 30쌍을 평균한 무차원 값이다. 반대 방향은 대칭이며 독립 표본이 아니다. 나는 횟수가 양수인 좌표부터 채운 집계도다. 실제 위치나 빈도를 나타낸 공간 지도가 아니다. 두 표에 개별 오차는 제공되지 않았다.')
y=head(y+17,'위치가 퍼진 것과 거리가 벌어진 것')
y=para('여섯 이웃 방향 모두 연결 상관이 양수였다. 더 멀리 떨어진 자리에서도 양수가 나왔지만 그중 가장 큰 값은 같은 눈금으로 3.70이었다. 이웃 자리의 최솟값 8.00보다 작다. 이 비교는 공개 표의 값을 대조한 결과로, 두 값의 차이에 통계적 유의성을 부여한 검정은 아니다.',y)
y=para('한편 두 점의 중점은 가능한 121곳 중 113곳에서 나타났다. 같은 중점을 갖는 자리 쌍이 여럿일 수 있다. 113이라는 수는 쌍이 이동한 거리도, 결합에 성공한 비율도 아니다. 두 관측을 함께 보면 가까이 머무는 쌍의 위치 자체가 격자에 넓게 퍼졌다는 해석을 뒷받침한다.',y+7)
y=para('중점 표에는 37개 중 35개를 다시 잡은 사진을 썼다. 홀과 뒤집힌 스핀을 각각 가려내는 두 측정 설정에서 같은 시간에 선별한 표본 수는 따로 691개와 1,357개였다.',y+7)
y=anchor(y+13,'공개 원자료    그림 2 설명과 Source Data    /    Fig_2_E, Fig_2_F, Postselected_counts','https://www.nature.com/articles/s41567-026-03494-y/figures/2')
end(3,y)
title(4,'결합을 만드는 운동에너지    /    [1, 3]','삼각형에서 부호 하나가 바뀌면')
y=section('보통은 입자가 서로 끌어당겨 가까이 있을 때 에너지가 낮아진다. 이 실험에서는 홀의 이동이 관건이다. 두 자리를 잇는 이동 항의 계수가 양수라서, 한 자리의 파동함수에 다른 자리와 반대 부호를 주면 에너지가 낮아진다. 이 조건을 삼각형의 세 변에 적용해 보자.',139)
rect(L,y+2,A,148,blue,5)
for i,(name,signs) in enumerate([('스핀이 모두 같은 방향일 때',['+','−','−']),('스핀 교환이 부호를 바꿀 때',['+','+','+'])]):
 x=L+A*(.25+.5*i);v=y+52
 text(x,y+24,name,10.6,'B',navy,'center')
 for u in (-1,1):line(x,v,x+u*47,v+54,teal,2)
 line(x-48,v+54,x+48,v+54,orange if not i else teal,2)
 for (xx,yy),sym in zip([(x,v),(x-47,v+54),(x+47,v+54)],signs):
  dots(xx,yy,13,navy);text(xx,yy+5,sym,14,'B',white,'center')
 text(x,y+139,'아래 변에서 두 부호가 같다' if not i else '세 변에서 같은 부호를 선호한다',9.4,'B',orange if not i else teal,'center')
line(W/2,y+18,W/2,y+135)
y=caption(y+168,'그림 3   /   편집부 개념도. [1] 확장 자료 그림 8과 저자판의 삼각형 모형. 기호는 홀이 세 위치에 있을 때의 진폭 부호다. 왼쪽은 세 변의 최저 에너지 조건을 동시에 만족시킬 수 없음을 보인 예다. 실제 파동함수를 그린 것은 아니다.')
y=para('뒤집힌 스핀과 이웃 스핀이 서로 자리를 바꾸면 파동함수의 부호가 바뀌는 단일항을 생각하자. 홀이 삼각형을 한 바퀴 돌면 두 스핀이 자리를 바꾼다. 여기서 나오는 마이너스 부호 때문에 홀의 유효 이동 계수를 음수로 쓸 수 있다. 이제 세 자리 진폭의 부호가 같을 때 세 변에서 모두 에너지가 내려간다. 이 이득이 홀과 마그논을 묶는다.',y+7)
y=head(y+13,'실험에서 본 쌍의 크기')
y=grid(y-3,[167,94,129,A-390],['격자와 준비 시간','거리의 정의','실험 감쇠 길이','바닥상태 계산'],[['19자리 사다리  ·  4 μs','자리 번호 차','2.90 ± 0.32','0.90 ± 0.04'],['37자리 평면  ·  5 μs','격자 경로 거리','2.18 ± 0.28','0.45 ± 0.02']],9.55)
y=caption(y+16,'리뷰 재구성   /   [1] 그림 2g 위쪽의 대칭화한 비연결 상관에 지수 함수를 맞춘 결과다. 단위는 격자 칸, ±는 Fig_2_G_fit의 xi_error_sites다. 거리 정의와 자료점 수가 다르다. 사다리는 18개, 평면은 6개다.')
y=para('각 격자에서 실험값은 바닥상태 계산보다 천천히 감소한다. 저자들은 준비 도중 더 높은 에너지 상태가 섞일 가능성과 검출 잡음을 지적했다. 두 격자의 수치 차이만으로 차원의 효과를 판정하기 어렵다.',y+7)
y=box('이 실험의 한 쌍은 홀 하나와 스핀 들뜸 하나다. 두 전하가 쌍을 이루는 현상이나 초전도 전류를 관찰한 결과로 확대할 수 없다.',y+7)
end(4,y)
title(5,'표면 부호의 논리 큐비트    /    [2, 4]','측정축을 고정해도 읽는 방향은 바뀐다')
y=section('큐비트 한 개의 상태를 공 안의 화살표라고 생각하자. 위아래로만 측정하면 화살표가 위를 향한 정도는 알 수 있지만, 옆으로 얼마나 기울었는지 알 수 없다. 그런데 큐비트 하나를 여러 물리 큐비트에 나눠 저장하면 같은 설정으로 더 많은 정보를 얻을 길이 생긴다.',139)
y=para('Eckstein 연구진은 표면 부호의 모든 물리 큐비트를 한 방향으로 오류 없이 사영 측정한다고 가정했다. 매번 새로 준비한 사본에서 얻은 결과열 전체에 부호화 연산의 수반을 적용한다. 이때 각각의 결과열이 어느 논리 방향을 측정한 것과 같은지 계산할 수 있다.',y+6)
y=head(y+14,'물리 큐비트의 측정축과 논리 방향의 분포')
rect(L,y,A,162,blue,5)
for i,(axis,meaning) in enumerate([('Z','두 극점'),('X + Z','평면 위의 고리'),('X + Y + Z','구면 전반으로 퍼짐')]):
 x=L+A*(i+.5)/3;v=y+80;r=36
 text(x,y+22,axis,11,'B',navy,'center')
 doc.setStrokeColor(color('#98B1C3'));doc.setLineWidth(.9)
 doc.circle(x,H-v,r,stroke=1,fill=0)
 line(x-r-10,v,x+r+10,v,'#98B1C3');line(x,v-r,x,v+r,'#98B1C3')
 if not i:
  for dy in (-r,r):dots(x,v+dy,4.4,teal)
 else:
  doc.setLineWidth(2);doc.setStrokeColor(color(teal));doc.circle(x,H-v,r,stroke=1,fill=0)
  if i==2:
   doc.setLineWidth(1.1)
   for h,b in [(13,r),(r,11),(25,r)]:doc.ellipse(x-h,H-v-b,x+h,H-v+b,stroke=1,fill=0)
 text(x,y+144,meaning,10.2,'B',navy,'center')
y=caption(y+181,'그림 4   /   편집부 개념도. [2] 출판본 그림 3·6과 식 (17)~(23). 방향 표기는 단위벡터로 정규화한다. 논리 큐비트와 최대 얽힘을 이룬 참조 큐비트로 분포를 조사했다. 선은 가능한 방향을 설명하며 표본이나 확률밀도를 복제하지 않았다.')
y=para('X와 Z의 중간 방향을 쓰면 논리 방향이 XZ 평면에 놓인다. 이 평면에 거울을 댄 것처럼 Y 성분만 반대인 두 상태는 같은 통계를 낸다. 반면 X, Y, Z의 비중을 같게 잡은 수치 계산에서는 방향이 구면 전체에 거의 고르게 걸쳤다. 임의의 입력 상태에서 각 결과열의 확률이 같다는 뜻은 아니다.',y+9)
y=para('Huang 연구진은 측정 결과를 여러 관측량의 추정에 다시 쓰는 방법을 고전 그림자라고 불렀다.[4] 여기서는 물리 측정축을 무작위로 바꾸지 않아도 결과열마다 다른 논리 방향을 얻는다. 대신 매번 부호를 새로 준비해야 한다. 측정이 끝나면 그 사본의 양자정보는 더 이상 메모리에 남지 않는다.',y+8)
y=para('저자들은 그림 6에서 각 분포를 표본 1만 개로 나타냈다. 유한한 표본으로 구면을 얼마나 고르게 덮었는지는 구면을 몇 구역으로 나눠 세느냐에 따라서도 달라진다.',y+6)
y=box('이상적으로 방향이 고르게 분포할 때, 같은 실패 확률에서 추정 오차의 허용 폭을 절반으로 줄이면 필요한 사본 수의 이론적 규모는 네 배가 된다. 장치의 판독 오류와 결과열 처리 시간을 포함한 실측 비용은 아직 모른다.',y+8)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section('대상 독자   /   '+a['plans'][0][1]+'. '+a['plans'][0][2],139)
y=head(y+7,'두 격자에서 확인할 증거')
y=grid(y-3,[122,A-122],['장면','확인할 근거와 남은 질문'],[['처음부터 이웃한 두 점','같은 간격으로 시작한 뒤 중점이 퍼지는 과정을 19자리 사다리의 그림 2b·c로 읽는다. 37자리 평면의 중점 분포와는 따로 비교한다.'],['부호가 달라지는 경로','Morera 등의 사다리 모형 [3]과 원자 배열의 이동 항 부호를 맞춰 본다. 통상적인 보손 사다리의 결론을 양의 이동 계수를 구현한 배열에 그대로 옮길 수 없다.'],['검출 오류가 남긴 흔적','원자 재포획 조건별 표본 수와 수치 모형에서의 감쇠 길이를 대조한다. 스핀을 하나 더 뒤집은 실험의 단일항 상관이 어떤 추가 근거를 주는지도 살핀다.']],9.8)
y=head(y+17,'다음 질문   /   '+a['plans'][1][0])
y=para(a['plans'][1][2]+' 오류 정정 연구자를 위해 XZ 평면에서 구별할 수 없는 두 입력을 고른다. 측정축의 Y 성분을 늘리면서 입력을 맞히는 데 필요한 사본 수를 비교해 본다.[2]',y)
y=head(y+12,'전자구조 계산의 속도를 비교할 때')
y=para('Scherbela 연구진의 FiRE는 신경망에서 가까운 전자끼리 정보를 주고받도록 범위를 제한한다. 고전 GPU에서 전자 파동함수를 최적화하는 방법이다. 전자 200개인 큐뮬렌 사슬에서 LapNet의 한 단계 소요 시간을 FiRE의 값으로 나누면 약 7.80이다. 출판 그림 2c의 수치를 편집부가 나눠 본 결과다. A100 한 대, 환산 배치 크기 512에서 얻은 값이다.[5]',y)
y=para('양자 머신러닝 리뷰 [6]의 분류를 빌리면 비교할 때 먼저 실행 환경과 고전 기준을 명시해야 한다. 여기서 비교한 두 방법은 모두 고전 계산이다. 전체 최적화에 필요한 단계 수와 목표 정확도는 따로 확인해야 한다.',y+7)
y=head(y+9,'후속 확인')
for w1,w2 in a['watch']:
 line(L,y-11,R,y-11)
 text(L,y+3,w1,9.3,'B',teal)
 y=para(w2,y+3,9.45,14.8,'K',ink,L+92,A-92)+8
end(6,y)
title(7,'원문과 판본    /    2027년 1월 1일 기준','외부 공유용 문안과 참고문헌')
y=box(a['share'],120)
y=para('APS 4종의 11개 호에서 751편을 대조했다. 새로 확인한 자료는 PRX Quantum 1편과 Nature 계열 18편이다. Nature 계열의 공식 피드는 12월 31일, AIR 목록은 23일까지 확인했다. 새해 첫 호와 연도별 목록 일부는 열리지 않았다.',y+4,9.7,15)+10
links=['https://www.nature.com/articles/s41567-026-03494-y','https://journals.aps.org/prxquantum/abstract/10.1103/tv5x-scmc','https://journals.aps.org/prresearch/abstract/10.1103/PhysRevResearch.6.023196','https://www.nature.com/articles/s41567-020-0932-7','https://www.nature.com/articles/s43588-026-01105-7','https://link.springer.com/article/10.1007/s10462-026-11744-x']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.5,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.4,13.5,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.6,14.4,'K',teal,L+24,A-24)+9
for i,(t,u) in enumerate([('[1] 저자판 v1','https://arxiv.org/html/2510.17183v1'),('[2] 저자판 v1','https://arxiv.org/html/2512.19786v1'),('[2] 코드·자료','https://zenodo.org/records/18001896'),('[5] 그림 2 수치','https://www.nature.com/articles/s43588-026-01105-7/figures/2')]):
 text(L+131*i,y+8,t,9.4,'B',teal,url=u)
y=caption(y+30,'[1]과 [2]의 저자판은 각각 2025년 10월 20일과 12월 22일에 처음 공개됐다. 편집부(AEDAUT)가 집필하고 별도의 AI가 한영 원고와 PDF를 교차 감수했다. 인적 감수나 실험·계산의 독립 재현은 하지 않았다.')
end(7,y)
doc.save()
