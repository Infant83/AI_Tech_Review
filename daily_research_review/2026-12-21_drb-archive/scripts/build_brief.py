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
os.environ['SOURCE_DATE_EPOCH'] = str(1797864000)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('다이아몬드 스핀 센서의 측정 오차와 회로 학습 비용')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 21     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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

def dots(x,y,r,c):
 doc.setFillColor(color(c));doc.circle(x,H-y,r,fill=1,stroke=0)
def grid(y,cols,header,rows,sz=9.8):
 y=row(y,cols,header,navy,True,sz)
 for i,r in enumerate(rows):y=row(y,cols,r,blue if i%2==0 else white,False,sz)
 return y
title(1,'핵심 판단    /    양자 계측과 광자 인터페이스',a['title'])
y=section(a['summary'][0],138)
y=section(a['summary'][1],y+8)
y=head(y+16,'무엇을 재고, 무엇을 추정했나')
y=grid(y-4,[98,132,A-230],['논문','질문','방법과 판단 기준'],a['comparison'],9.65)
y=caption(y+17,'네 연구 모두 12월 21일 온라인 공개를 확인했다. [1, 2, 6]은 동료 심사를 마친 선공개본이다. [4]의 11월 2일은 게재 승인일이다. 참고문헌 번호를 따라 7쪽의 원문과 연결할 수 있다.')
y=head(y+13,'12월 21일 조사 범위')
y=para('Nature 계열 연구 목록 13종에서 20–21일자 73편을 확인했다. 직전 목록에 없던 52편 중 6편은 20일자다. 해설 목록 5종에서는 같은 기간의 새 글을 찾지 못했다. 확인한 목록에 한정한 집계다.',y,9.9,15.7)
y=para('고정된 호별 목록에서 PRL 7편과 PRX Quantum 1편이 추가됐다. PRX에는 변화가 없었고 PRB 114권 31–36호는 10편 늘어 305편이었다. Artificial Intelligence Review 최근 50편 중 새 풍력 예측 리뷰는 측정 문제와 거리가 있어 제외했다.',y+5,9.9,15.7)
y=caption(y+6,'Nature 발행 알림 두 건은 직전 조사와 같았다. 오늘의 Daily Quantum Brief에서 다룬 시간 진화 회로의 보정 비용과 이번 센서의 학습 비용을 구분했다.')
end(1,y)

def arrow(x,y,u,v,c,w=1.4,r=5):
 line(x,y,u,v,c,w);a=math.atan2(v-y,u-x)
 for a1 in (a-.48,a+.48):line(u,v,u-r*math.cos(a1),v-r*math.sin(a1),c,w)
title(2,'자기장 추정    /    Wang 등 [1]','스핀이 도는 각도와 신호의 크기')
y=section('다이아몬드 결정에서 탄소 원자 하나를 질소가 대신하고 그 옆자리가 비면 질소·공공(NV) 중심이 생긴다. 이 결함의 전자 스핀에서 두 에너지 준위를 고른다. 둘 사이의 에너지 차이가 자기장에 따라 달라져, 같은 시간을 기다려도 두 상태 사이의 위상차가 달라진다. 램지 측정은 이 위상차를 한쪽 상태가 관측될 확률로 바꾼다.',139)
y=section('연구진은 약 500 G의 바이어스 자기장에 더해진 0.25 G를 추정했다. 마이크로파 주파수를 조절해 자기장의 느린 변화를 모사했다. 한 번 재는 동안은 일정하고 측정 사이에는 가우스 분포를 따라 달라지는 잡음이다.',y+9)
y=head(y+18,'한 축의 신호만 줄어들면 각도가 변한 것처럼 보인다')
rect(L,y-5,A,157,blue,5)
for i,label in enumerate(['측정마다 다른 방향','평균을 낸 스핀','학습 뒤 새로 준비한 상태']):
 x=L+46+i*168;z=y+115
 if i:line(x-47,y+8,x-47,y+140,gray)
 text(x+38,y+16,label,10,'B',navy,'center')
 line(x-4,z,x+100,z,'#91ABBC');line(x,z+3,x,z-82,'#91ABBC')
 for angle in ([16,29,42,55,68] if i==0 else [42]):
  length=55 if i==1 else 84;t=math.radians(angle);u=x+length*math.cos(t);v=z-length*math.sin(t)
  if i:line(u,v,u,z,slate,.85);dots(u,z,2.4,slate)
  arrow(x,z,u,v,teal if i!=1 else orange,1.65 if i==0 else 2.4,6)
 dots(x,z,2.5,navy)
 text(x+38,y+139,['위상이 퍼진다','방향은 같아도 길이가 줄어든다','같은 방향의 순수 상태'][i],8.9,'K',slate,'center')
y=caption(y+171,'그림 1  |  편집부 개념도. [1] 그림 2c–d와 식 9의 대칭 잡음을 설명한다. 두 준위의 상태를 평면에 그렸다. 아래 축의 점은 그 축으로 투영한 성분이다. 방향과 길이는 설명용이며 실측값이 아니다.')
y=section('이 잡음 모형에서는 평균 화살표의 길이가 줄어도 방향에 자기장 정보가 남는다. 연구진은 스핀을 읽기 전에 두 회전각을 조절해 평균 화살표가 판독 축과 나란해지도록 했다. 목표 자기장의 값은 이 각도를 찾는 학습식에 들어가지 않는다.',y+10)
y=section('회전만으로 짧아진 화살표를 늘릴 수는 없다. 여러 번의 측정으로 회전각을 알아낸 다음, 별도로 준비한 기준 상태에 역회전을 가한다. 이렇게 가장 큰 가중치를 지닌 성분을 새로 준비해 자기장을 추정했다.',y+8)
y=box('잡음이 회전 방향 자체를 치우치게 하면 복원한 방향도 달라질 수 있다. 또 평균 화살표가 거의 사라지면 어느 쪽을 가리키는지 판단하기 어려워진다. 이 점이 다음 쪽의 반복 횟수와 연결된다.',y+7)
end(2,y)
title(3,'측정 예산    /    Wang 등 [1]','오차 0.05%를 얻기까지')
y=section('상대 잡음 70%는 자기장 변동의 표준편차가 0.25 G의 70%, 곧 0.175 G에 해당한다는 뜻이다. 이 조건에서 표준 램지 측정과 회로를 학습시킨 뒤의 추정값은 목표값에 얼마나 가까웠을까?',138)
y=head(y+17,'평균 추정값의 대칭 절대 백분율 오차')
y=grid(y,[144,117,A-261],['측정 방식','오차 (%)','비교 조건'],[['표준 램지 판독','10.61','잡음 모형에 따른 보정표를 쓰지 않음'],['회로 학습 후 판독','0.05','조건마다 두 개의 회전각을 다시 학습']])
y=caption(y+17,'표 1  |  [1] 그림 3b의 본문 수치와 식 5로 재구성했다. 평균 추정값과 목표값의 차이의 절댓값을 두 값의 산술평균으로 나눈 백분율이다. 목표값으로만 나누면 10.61%는 11.20%가 된다. 원 그림의 오차막대는 자기장 추정의 불확실성이다. 평균값의 오차가 작아도 개별 측정의 산포는 클 수 있다.')
y=head(y+19,'학습 한 번에 필요한 상태 준비와 측정')
for i,(item,val,note) in enumerate([('잡음 설정','200가지','설정당 1만 회'),('손실 한 번 평가','200만 회','회전각 두 개를 조절'),('8단계 학습','6,400만 회','손실을 모두 32번 평가')]):
 x=L+i*174;rect(x,y,159,81,blue if i<2 else pale,4)
 text(x+12,y+20,item,9.9,'B',slate);text(x+12,y+45,val,16,'B',navy if i<2 else teal);text(x+12,y+66,note,9.3,'K',ink)
y=caption(y+99,'그림 2  |  리뷰 재구성. [1] 표 2의 NV 실험. 단계마다 두 각도를 각각 두 방향으로 바꾸므로 손실 평가 횟수는 8 × 2 × 2 = 32다. 한 조건의 학습만 셌다. 마지막 상태 재구성과 판독은 별도다.')
y=section('연구진이 선택한 표본 수로 계산한 비용이다. 더 적은 횟수로도 같은 결과를 얻을 수 있는지는 열려 있다. 학습한 회로를 새로운 자기장에서 그대로 시험하지도 않았다. 우선 잡음 특성을 알고 보정한 램지 측정과 총시간을 맞춰 볼 필요가 있다.',y+12)
y=box('분산형 초전도 장치에 대한 결과는 수치 모사다. 4큐비트 예에서는 회로 변수 16개와 27단계를 사용했다. 손실 평가 864번에 각각 200만 회를 할당해 모사에서 17억 2,800만 회가 든다. 초전도 장치에서 실측한 비용은 아니다. [1] 표 2·그림 4',y+9)
end(3,y)

title(4,'마이크로파 센서    /    Duan 등 [2]','신호를 기록하는 시간을 늘리려면')
y=section('스핀은 마이크로파 신호에 맞춰 두 상태 사이를 오간다. 공명할 때는 신호가 강할수록 더 빠르게 오가므로 진동 속도로 진폭을 잴 수 있다. 주파수가 어긋나면 같은 진폭에서도 그 속도가 달라진다. 연구진은 공명 주파수 1.47 GHz에서 신호가 0.5 MHz 벗어난 경우를 시험했다.',138)
y=section('신호를 그대로 두고 센서에 주기적인 구동장을 걸었다. 이렇게 하면 구동 중인 두 상태의 유효 에너지 차이, 곧 플로케 준에너지 간격이 달라진다. 주파수 차이를 보상한 뒤에는 주변 잡음 때문에 스핀이 얼마나 빨리 위상 정보를 잃는지가 중요해진다.',y+8)
y=head(y+13,'주기적으로 구동한 센서에 보호 펄스를 더한 효과')
def bars(y,label,unit,mx,vals,ticks):
 text(L,y,label+'  ('+unit+')',10.7,'B',navy)
 x=L+112;w=308
 for v in ticks:
  u=x+w*v/mx;line(u,y+12,u,y+61,gray,.6)
  text(u,y+75,f'{v:,}',8.5,'K',slate,'center')
 for h,(s,v) in enumerate(zip(['주기 구동','구동 + 보호 펄스'],vals)):
  z=y+15+h*25;text(L,z+10,s,9.5,'K',ink);rect(x,z,w*v/mx,11,teal if h else slate)
  text(R-4,z+10,f'{v:,.1f}',10.4,'B',navy,'right')
 return y+94
y=bars(y+1,'실험에서 얻은 결맞음 시간','μs',180,[17.9,162.5],[0,45,90,135,180])
y=bars(y,'모형으로 구한 진폭 추정의 최대 양자 피셔 정보','μs²',3600,[42.5,3419.2],[0,900,1800,2700,3600])
y=caption(y,'그림 3  |  리뷰 재구성. [2] 그림 3a–b와 보충자료의 대표값. 위는 실험에서 얻은 라비 진동의 결맞음 시간, 아래는 측정한 결맞음 특성을 모형에 넣어 구한 각 조건의 최댓값이다. 인용한 값에 별도 오차는 제시되지 않았다. 두 막대쌍의 단위와 가로축이 다르다. 보호 펄스는 스핀을 주기적으로 뒤집어 느린 잡음이 남긴 위상차를 상쇄한다.')
y=section('양자 피셔 정보는 진폭이 조금 바뀌었을 때 스핀 상태를 얼마나 잘 구별할 수 있는지를 나타낸다. 위상이 유지되는 동안 이 정보가 관측 시간의 제곱에 비례해 커지는 구간을 늘린 것이 보호 펄스의 효과다.',y+9)
y=box('편집부 계산  |  결맞음 시간은 약 9.1배, 최대 정보는 약 80.5배다. 같은 횟수만큼 독립적으로 반복한 국소 불편 추정에서 표준편차의 이론적 하한은 정보의 제곱근에 반비례한다. 각자 최댓값일 때 하한의 비는 약 1/9이다. 실제 한 시간 동안 얻은 오차는 따로 측정해야 한다. [2, 3]',y+6)
end(4,y)
title(5,'스핀과 빛    /    Köster 등 [4] · Rosenthal 등 [5] · Lv 등 [6]','빛으로 어느 스핀인지 알 수 있을까')
y=section('멀리 떨어진 양자 프로세서를 빛으로 연결하려면 스핀 상태에 따라 광자의 거동이 바뀌어야 한다. Köster 연구진은 주석·공공(SnV) 중심을 넣은 다이아몬드 막에서 빛이 강해지는 공진 모드를 선택했다. 5 K에서 자기장을 걸지 않았을 때 공명하면 투과광이 96 ± 2% 줄었다. [4]',138)
y=head(y+13,'두 스핀에 대응하는 투과율의 차이')
y=para('코일에 9 A를 흘리자 두 광학 전이가 308 ± 12 MHz 벌어졌다. 한 전이에 빛의 주파수를 맞춰도 다른 전이가 영향을 미친다. 공진기 주파수까지 바꾸면 그 영향을 조절할 수 있다.',y,10.2,16.2)
y=grid(y+4,[167,95,86,A-348],['공진기와의 주파수 차','맞춘 전이','스핀 대비','근거'],[['+0.9 GHz 부근','위쪽','0.87','실험 조건에서 모형 추정'],['−2.3 GHz 부근','아래쪽','0.91','모형이 예측한 최적값']],9.45)
y=caption(y+17,'표 2  |  [4] 그림 5d–f와 부록 H 그림 9의 리뷰 재구성. 주파수 차는 선택한 전이에서 공진기 주파수를 뺀 값이다. 스핀 대비는 기준 투과율로 나눈 두 투과율의 차이 크기다. 반올림한 결합·선폭을 식 G2에 넣어 0.870과 0.906을 확인했다. 두 행은 빛을 맞춘 전이도 다르다.')
y=para('스핀을 한 번에 맞힐 확률은 두 스핀에서 검출되는 광자 수의 분포가 얼마나 겹치는지에 달렸다. 별도 실험에서 Rosenthal 연구진은 50 μs 동안 검출한 광자가 한 개 이상인지로 스핀을 판별했다. 단발 판독 충실도 87.4%는 전하와 공명 조건을 앞뒤로 확인해 전체 시도 중 7.4–7.7%를 남긴 결과다. [5]',y+8,10.2,16.3)
y=head(y+12,'광자를 기다리는 시간과 저장한 정보의 질')
y=para('Lv 연구진은 유로퓸 이온을 넣은 결정에서 자기장 변화에 둔감한 조건을 골랐다. 약해진 광흡수를 효율적으로 쓰는 에코 방식에 스핀을 보호하는 펄스를 결합했다. [6]',y,10.2,16.2)
y=grid(y+3,[79,141,A-220],['시간','관측량','시험한 입력과 분석'],[['5.6초','충실도 88.0 ± 1.3%','시간 구간으로 부호화한 네 상태. 큐비트당 평균 광자 수 1.16, 모형의 고전 한계 82.1%.'],['27.6 ± 0.5초','저장 효율의 1/e 수명','주로 고전광으로 얻은 효율의 감쇠를 맞춘 값.'],['42초','신호 대 잡음비 5.54 ± 1.38','늦은 시간 구간만 사용. 평균 광자 수 4.14로 나눈 단일 광자 환산값은 1.34 ± 0.33.']],9.1)
y=caption(y+17,'표 3  |  [6] 그림 2d·4·5와 본문에서 재구성했다. 42초에 네 상태를 복원해 충실도를 측정한 결과는 없다.')
end(5,y)

title(6,'리뷰 기획    /    편집부 제안','측정 시간의 쓰임을 묻는 두 기획')
y=head(142,'우선 기획    ·    '+a['plans'][0][0])
y=section(a['plans'][0][1],y)
y=para('두 연구는 각각 느리게 흔들리는 자기장과 마이크로파 진폭을 다뤘다. 지금의 숫자를 직접 견주기 어려우므로, 다음과 같은 비교 실험을 제안한다. [1–3]',y+7)
y=grid(y+6,[119,A-119],['글의 구성','확인할 자료와 판정 방법'],[['신호를 맞춘다','같은 스핀과 같은 신호에 두 방법을 적용할 수 있는지 먼저 확인한다. 회로와 펄스가 그 물리량을 보존하는지 따지고 신호가 변하는 간격을 정한다.'],['시간을 배분한다','표준 판독과 잡음 보정, 회로 학습, 보호 펄스의 대조군을 둔다. 초기화·제어·측정·재학습 시간을 기록해 한 시간 동안 쓸 수 있는 표본 수를 센다.'],['모르는 값을 잰다','학습 때 숨긴 신호로 바꿔 평균의 편향과 반복 측정의 표준편차를 따로 표시한다. 회로를 새로 학습할 때와 그대로 쓸 때의 결과를 비교한다.']],9.7)
y=head(y+24,'두 번째 기획    ·    '+a['plans'][1][0])
y=section(a['plans'][1][1]+' [4–6]',y)
y=head(y+15,'외부 공유용 문안')
y=para(a['external'],y,10.4,16.9)
y=head(y+15,'다음 조사')
for label,body in a['watch']:
 text(L,y,label,9.55,'B',teal)
 y=para(body,y,9.55,15.2,'K',ink,L+86,A-86)+7
end(6,y)
title(7,'참고문헌    /    2026년 12월 21일 기준','원논문과 검증 범위')
y=para('서지 항목을 누르면 원문으로 연결된다. [1, 2, 6]은 선공개본이다. 보고값과 일부 산술을 대조했다. 저자들의 실험·학습을 재현하거나 공개 코드를 실행하지 않았다.',136,10.1,16)+12
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.15,12.9,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+1,9.1,13.5,'K',teal,L+24,A-24)+9
y=head(y+10,'공개 자료와 그림 출처')
for x,t,url in [(L,'[2] 그림 3 코드','https://doi.org/10.5281/zenodo.22255259'),(L+126,'[4] 분석 자료','https://doi.org/10.5281/zenodo.24284949'),(L+251,'CC BY-NC-ND 4.0','https://creativecommons.org/licenses/by-nc-nd/4.0/'),(L+401,'CC BY 4.0','https://creativecommons.org/licenses/by/4.0/')]:
 text(x,y,t,9.5,'B',teal,url=url)
y=caption(y+21,'[1, 2, 6] 논문에는 CC BY-NC-ND 4.0이, [4]에는 CC BY 4.0이 적용된다. 그림과 표는 편집부가 연구의 원리, 본문에 보고된 값과 산술 대조를 바탕으로 새로 그렸다. 원 그림과 코드를 복제하지 않았다.')
y=box('Artificial Intelligence Review [7]의 분류를 참고해 학습 방법과 실행 장치를 구별했다. 표 15와 본문에 적힌 정확도·학습 시간에 차이가 남아 해당 수치는 인용하지 않았다.',y+6)
end(7,y)
doc.save()
