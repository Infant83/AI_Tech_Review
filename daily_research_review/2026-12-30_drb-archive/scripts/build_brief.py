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
os.environ['SOURCE_DATE_EPOCH'] = str(1798641600)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('철·황 클러스터의 에너지 추정과 병렬 양자 계산의 비용')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 30     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    전자구조와 양자 계산',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+6,'에너지를 읽는 방법과 계산 비용을 세는 방법')
y=grid(y-3,[107,114,A-221],['연구','질문','방법과 결과'],a['comparison'],9.65)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+16)
y=caption(y+5,'12월 30일 조사   /   APS 고정 호에서 추가로 확인한 36편 중 세 편을 골랐다. [1]의 저자판은 앞서 효소 모형으로 다뤘다. 이번에는 출판본의 철·황 모형으로 장치 수와 총비용을 대조한다. 판본은 7쪽에 적었다.')
end(1,y)

title(2,'철·황 클러스터    /    [1, 2]','에너지를 읽는 데 왜 반복이 필요할까')
y=section('철 주변에는 에너지가 비슷한 궤도가 여럿 있다. 한 가지 전자 배치를 기준으로 삼으면 다른 배치가 바닥상태에 얼마나 섞이는지 놓치기 쉽다. 연구진이 선택한 [2Fe–2S]²⁻ 모형은 공간 궤도 20개에 위·아래 스핀 전자가 각각 15개다. 이 조건만으로도 가능한 배치가 약 2억 4천만 가지다.',139)
y=head(y+11,'시간이 흐르면 위상이 달라진다')
y=para('에너지가 정해진 상태는 시간에 따라 일정한 속도로 위상이 변한다. 보조 큐비트 하나로 진화한 상태와 진화하지 않은 상태를 간섭시키면 그 위상을 읽을 수 있다. 한 번 측정할 때 얻는 것은 0 또는 1이다. 어느 쪽이 얼마나 자주 나오는지 알아야 위상을 추정할 수 있다.',y)
y+=9
rect(L,y,A,143,blue,5)
text(L+14,y+21,'진화 시간',10,'B',navy)
text(L+104,y+21,'모형을 진화시키는 시간의 비',10,'B',navy)
text(L+344,y+21,'각 조건에서 할 일',10,'B',navy)
for i,(label,s) in enumerate([('t','실수부와 허수부 측정'),('2t','다시 준비해 반복 측정'),('4t','앞선 위상으로 후보 선택')]):
 z=y+43+i*36
 text(L+18,z+4,label,11.5,'B',teal)
 for k in range(2**i):rect(L+105+49*k,z-7,46,16,teal,2)
 text(L+344,z+4,s,10,'K',ink)
y=caption(y+161,'그림 1   편집부 개념도. [1] 식 (3)과 부록 A의 처음 세 진화 시간만 그렸다. 각 단계에서 두 성분을 따로 측정하고 앞 단계 결과로 위상의 모호함을 줄인다. 막대는 모형의 시간으로, 실제 장치의 실행 초수와는 다르다.')
y=head(y+14,'한 회로를 짧게 만드는 두 단계')
y=para('전자들의 운동과 상호작용을 작은 연산들로 나눠 시간 진화를 근사한다. Günther 연구진은 일부 항을 매번 적용하고 나머지는 무작위로 뽑아 처리했다. [2] Kanasugi 연구진은 어떤 항을 뽑을지 정하기 전에 해밀토니안을 표현하는 식부터 바꿨다.',y)+7
y=para('궤도 기준을 회전하고, 목표 전자 수에서 작용이 사라지는 항을 이용해 계수를 조정한다. 이 영역의 에너지 준위는 보존하면서 큰 가중치를 소수의 항에 모은다. 이렇게 하면 매번 적용할 항을 고른 뒤 무작위로 처리할 항들에 남는 가중치를 줄일 수 있다. 저자들은 이를 UWC라고 부른다. [1]',y)
y=box('정밀도의 범위   /   목표 1.6 mHa는 선택한 모형의 에너지에 대한 값이다. 1 mHa는 하트리의 천분의 일이다. 계산에서 생략한 궤도나 실제 화학 환경 때문에 생길 오차는 따로 평가해야 한다.',y+10)
end(2,y)

title(3,'물리 자원 추정    /    [1]','여섯 대를 써도 남는 649만 큐비트·시간')
y=section('한 대에 필요한 물리 큐비트가 약 8만 200개라면 50만 개 안에 여섯 대를 둘 수 있다. 여섯 대가 서로 얽힐 필요는 없다. 같은 회로의 반복 측정을 각자 맡고 측정 기록을 모으면 된다.',139)
y=head(y+12,'같은 양의 일을 여러 장치에 나눠 맡기면')
y+=1
rect(L,y,A,203,blue,5)
x=L+103;u=371/90
for v in [0,15,30,45,60,75,90]:
 line(x+u*v,y+24,x+u*v,y+162,gray,.7)
 text(x+u*v,y+177,str(v),9,'K',slate,'center')
text(L+13,y+44,'한 대',11,'B',navy)
rect(x,y+28,80.88*u,23,navy,2)
text(x+8,y+44,'80.88시간',10.4,'B',white)
text(L+13,y+104,'여섯 대',11,'B',teal)
for i in range(6):rect(x,y+68+15*i,13.488*u,12,teal,1)
text(x+74,y+96,'각각 약 13.5시간',11,'B',teal)
text(x+74,y+117,'한 줄은 물리 큐비트 약 80,200개를 쓰는 한 대',9.3,'K',ink)
text(x+74,y+138,'여섯 대 합계 약 481,200개',9.3,'K',ink)
text(x+185,y+195,'경과 시간 (시간)',9.3,'B',navy,'center')
y=caption(y+222,'그림 2   리뷰 재구성. [1] 표 IV·XVII(c)의 3.37일과 0.562일에 24를 곱했다. 막대 길이는 가동 시간에 비례한다. 장치 사이의 대기와 불균형을 제외한 추정이다. 원표의 반올림 때문에 약간의 차이가 난다.')
y=head(y+13,'한 번의 최장 시간과 전체 비용')
y=grid(y-3,[142,A-142],['어떤 값을 구하나','출판 표와 편집부의 단위 환산'],[
['한 회로의 최대 비용','80,200개 × 3.21초 ÷ 3,600 ≈ 71.5 큐비트·시간. 표에 실린 값은 71.6 큐비트·시간이다.'],
['한 대가 마칠 때까지','80,200개 × 3.37일 × 24시간/일 ≈ 649만 큐비트·시간.'],
['여섯 대가 마칠 때까지','6 × 80,200개 × 0.562일 × 24시간/일 ≈ 649만 큐비트·시간.']],9.7)
y=para('전체 시간은 각 회로의 실행 시간에 그 회로를 반복할 횟수를 곱한 뒤 합한다. 무작위 추출과 오류 상쇄 때문에 늘어나는 표본도 포함한다. 회로마다 길이가 달라서 3.37일을 3.21초로 나눈 몫으로는 실제 측정 횟수를 알 수 없다. [1] 식 (45)·(46)',y+19)
y=box('공통 조건   /   초전도 장치, 물리 오류율 0.1%, 표면 코드 주기 1 μs, 초기 상태의 바닥상태 확률 99% 초과, 시간 매개변수 ξ = 0.01. 초기 상태 준비 비용을 제외한 자원 추정이다.',y+6)
end(3,y)
title(4,'위상 추정과 진폭 추정    /    [1, 3]','병렬로 계산할 때 무엇을 연결해야 할까')
y=section('왼쪽 장치가 측정을 마친 뒤에야 오른쪽 장치를 켤 수 있는 상황을 생각해 보자. 독립적인 표본이라면 두 장치에서 순서대로 모아도 된다. 하지만 두 장치가 처음부터 하나의 양자 상태를 공유해야 한다면 준비 단계부터 설계가 달라진다.',139)
y=head(y+11,'두 연구에서 병렬이라는 말의 차이')
rect(L,y,A,190,blue,5)
for i,s in enumerate(['반복을 분담하는 위상 추정 [1]','얽힘을 쓰는 진폭 추정 [3]']):
 x=L+15+i*255
 text(x,y+24,s,11,'B',navy)
 for j in range(3):
  z=y+48+39*j
  if not i:
   pill(x,z,61,'준비',navy,9.8)
   arrow(x+64,z+16,x+82,z+16,slate)
  else:
   if j!=2:line(x+31,z+16,x+31,z+55,orange,2)
   dots(x+31,z+16,5,orange)
   arrow(x+38,z+16,x+82,z+16,slate)
  pill(x+86,z,76,'위상 측정' if not i else '위상 연산',teal,9.8)
  arrow(x+165,z+16,x+183,z+16,slate)
  text(x+187,z+20,'기록' if not i else '측정',9.8,'B',navy)
 text(x,y+175,'각자 실행한 뒤 기록을 합친다.' if not i else '주황색 선은 처음에 만든 얽힘이다.',9.6,'K',slate)
line(L+254,y+12,L+254,y+176,gray)
y=caption(y+210,'그림 3   편집부 개념도. [1] 식 (46) 전후 설명과 [3] 저자판 그림 1을 바탕으로 세 갈래씩 예시했다. 화살표는 연산 순서다. 오른쪽의 각 갈래가 물리적으로 다른 프로세서에 있어야 하는 것은 아니다.')
y=head(y+14,'깊이를 줄이면 얼마나 많은 큐비트가 필요할까')
y=para('Oshio 연구진은 특정 결과가 나올 확률 a를 추정한다. 여러 갈래에 걸쳐 GHZ라는 얽힌 상태를 한 번 준비한 뒤 각 갈래에서 위상 연산을 수행한다. 논문에서 목표 평균제곱근오차를 ε, 확률을 담는 회로의 큐비트 수를 n으로 둔다.',y)+11
y=grid(y,[124,A-124],['저자판 정리 1','로그 깊이 구성을 택한 경우'],[
['회로의 폭과 깊이','1/ε을 올림한 수만큼 갈래를 둔다. 갈래마다 n + 1개 큐비트가 필요하고, 최대 깊이는 O(log(1/ε))이다.'],
['전체 질의 수','확률을 담는 연산과 역연산을 모두 합쳐 O((1/ε) log(1/ε))회다. 이 횟수를 장치 시간으로 바꾸려면 한 번의 구현 비용이 필요하다.']],9.6)
y=box('검증 범위   /   저자판 그림 2는 n = 2, 두 확률값, 조건별 100회 시행이다. 완전 병렬 방식은 Qiskit으로 모사했고 순차 방식은 이상적인 분포에서 표집했다. 얽힘을 원격으로 만드는 실험 시간은 알 수 없다.',y+12)
end(4,y)

title(5,'전자구조의 기준값    /    [1, 4, 5]','계산을 멈출 때 오차는 어떻게 알까')
y=section('양자 위상 추정에는 목표 정밀도를 입력한다. 그렇다면 고전 계산에서 파동함수를 계속 개선할 때는 정확한 답에 얼마나 다가갔는지 무엇으로 가늠할까? Loehr와 Clark이 택한 허바드 모형에서는 에너지와 함께 그 값이 얼마나 흩어지는지 살폈다.',139)
y=head(y+11,'신경망이 전자 배치에 따라 궤도를 바꾼다')
y=para('전자가 옆자리로 옮겨 갈 때의 에너지 척도를 t로 둔다. 두 전자가 같은 자리에 있을 때의 반발 에너지는 8t다. 연구진은 4×8 격자의 양끝을 주기적으로 잇고, 자리마다 하나씩 채운 상태에서 전자 여덟 개당 하나를 뺐다. 신경망이 다른 전자들의 위치에 맞춰 궤도를 바꾸게 해 전자 사이의 상관을 표현했다.',y)+10
rect(L,y,A,125,blue,5)
text(L+15,y+23,'4×8 격자   /   자리당 에너지 (t)',10.5,'B',navy)
for i,(s,v,k) in enumerate([('대칭을 반영해 직접 최적화','−0.768337(2)',teal),('분산이 0인 지점으로 외삽','−0.768416',navy)]):
 z=L+15+250*i
 text(z,y+52,s,10.3,'B',k)
 text(z,y+80,v,18,'B',k)
line(L+15,y+92,R-15,y+92,gray)
text(L+15,y+113,'두 값의 간격    0.000079 t     /     외삽값의 절댓값으로 나누면 약 0.0103%',10.1,'B',orange)
y=caption(y+144,'그림 4   리뷰 재구성. [4] 저자판 v1의 그림 5와 본문 III.2. H100 GPU를 이용한 변분 몬테카를로 계산이다. 128개 행렬식을 쓴 직접 최적화 값의 괄호는 저자 표기다. 차이와 비율은 편집부가 계산했다.')
y=para('에너지가 정해진 고유상태에서는 에너지 분산이 0이다. 연구진은 여러 근삿값에서 분산이 작아질 때의 추세를 직선으로 연장했다. 이렇게 구한 절편에는 변분 계산의 상한 보장이 없다. 두 값이 가깝다는 사실만으로 정확한 바닥상태 에너지와의 차이가 그만큼이라고 결론 낼 수 없다.',y+7)
y=head(y+13,'다시 철·황 모형으로 돌아가면')
y=para('Low 연구진의 양자 시뮬레이션은 같은 20궤도 모형에 논리 큐비트 463개와 Toffoli 게이트 3,990만 회를 추산했다. [5] Kanasugi 연구진은 이 수치를 이용해 완전한 오류 내성 방식에 물리 큐비트 약 149만 개와 0.47시간이 든다고 계산했다. [1] 표 XXII',y)
y=box('비교 조건   /   이 환산에는 CCZ 상태를 공급하는 설비 네 곳과 거의 순수한 바닥상태를 가정했다. [5]의 위상 추정 오차 배분도 다르다. 3쪽의 추정과 속도 순위를 매기거나 허바드 모형의 고전 계산과 성능을 겨룬 결과로 볼 수 없다.',y+9)
end(5,y)

title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139)
y=head(y+11,'반복 측정에 얼마를 더해야 하나')
y=grid(y,[118,A-118],['구성','확인할 근거와 비교 조건'],[
['1   출발 상태','같은 30전자 모형에서 초기 상태를 고르는 고전 계산과 양자 회로로 준비하는 시간을 따로 센다. 바닥상태 확률 99% 초과를 어떤 자료로 보장하는지도 확인한다. [1]'],
['2   반복 횟수','진화 시간별로 준비·측정·초기화 시간을 잰다. 버린 실행과 오류 상쇄에 쓰인 시간도 더한다. [1, 2]'],
['3   장치 수','한 대와 여섯 대에 같은 측정 묶음을 배정한다. 마지막 장치가 끝난 시각과 장치별 큐비트·시간의 합을 비교한다. [1, 3]']],9.8)
y=box('판단 기준   /   준비 시간이 일정하다면 한 대의 추가 가동 시간은 준비 시간과 총 실행 횟수의 곱이다. 여섯 대가 준비 장치를 공유할 때는 대기 시간도 센다.',y+13)
y=head(y+13,'기획 2   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 위한 제안이다. '+a['plans'][1][2]+' 연결이 느릴 때의 비용도 따진다. [1, 3]',y)
y=head(y+13,'리뷰가 제안한 비교 기준')
y=para('AIR의 양자 머신러닝 리뷰 [6]에서 준비 비용, 깊이, 반복 측정과 오차 예산을 비교 항목으로 뽑았다. 선별한 160편의 검색 기간은 2015년 1월부터 2025년 6월까지다.',y)
y=head(y+13,'다음 조사')
y=grid(y-3,[93,A-93],['대상','남은 질문'],a['watch'],9.3)
end(6,y)

title(7,'원문과 판본    /    2026년 12월 30일 기준','외부 공유용 문안과 참고문헌')
y=box(a['share'],123)
y=para('APS 고정 호에서 PRL 15편, PRB 20편, PRX Quantum 1편을 추가 확인했다. 이 중 9편은 29일 발행분이다. PRX의 추가분은 없었다. Nature 계열 목록은 24일, AIR는 23일까지 표시돼 그 이후 발행 여부는 열어 둔다.',y+4,9.85,15.5)+11
links=['https://journals.aps.org/'+j+'/abstract/'+v[3] for j,v in zip(['prxquantum','prxquantum','prl','prb','prx'],refs)]+['https://link.springer.com/article/10.1007/s10462-026-11744-x']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.7,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.3,13.3,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.4,14.2,'K',teal,L+24,A-24)+10
for i,(t,u) in enumerate([('[1] 저자판 v3','https://arxiv.org/html/2603.22778v3'),('[3] 저자판 v3','https://arxiv.org/html/2508.06121v3'),('[4] 저자판 v1','https://arxiv.org/html/2510.26906v1'),('[1] 공개 코드','https://github.com/FujitsuResearch/early-ftqc-qpe-resource')]):
 text(L+131*i,y+8,t,9.4,'B',teal,url=u)
y=caption(y+32,'[1] 공개 저장소의 3월판 계산표에는 3.09초와 3.39일이 적혀 있다. 본문은 출판 표를 따랐다. 편집부(AEDAUT)가 집필하고 별도의 AI가 한영 원고와 PDF를 교차 감수했다. 인적 감수나 저자 계산 재현은 하지 않았다.')
end(7,y)
doc.save()
