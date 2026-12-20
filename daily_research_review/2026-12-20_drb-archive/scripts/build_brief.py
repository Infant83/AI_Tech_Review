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
os.environ['SOURCE_DATE_EPOCH'] = str(1797777600)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('분자 진동과 전기적 반응의 계산, 관측량에 따른 오차')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 20     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def doi(j):return 'https://doi.org/'+refs[j-1][-1]
title(1,'핵심 판단    /    전자구조 · 분광학 · 양자 시뮬레이션',a['title'])
y=section(a['summary'][0],140)
y=section(a['summary'][1],y+8)
y=head(y+18,'무엇을 기준으로 예측을 평가했나')
y=grid(y-4,[104,143,A-247],['연구','질문','결과와 해석 범위'],a['comparison'],9.7)
y=caption(y+17,'[1]은 12월 20일 공개된 논문이다. 전날 목록에서 선별한 [2]와 [4]의 본문을 이번에 검토했다. [3]은 양자 프로세서가 계산한 물리량을 대조하기 위한 2022년 연구다.')
y=head(y+15,'12월 20일 조사 범위')
y=para('Nature 계열 연구 목록 13종에서 19–20일자 52편을 확인했다. 직전 목록에 없던 29편에는 19일자 8편이 포함된다. 리뷰·해설 목록 5종에서는 같은 기간의 새 글을 찾지 못했다. 확인한 목록에 한정한 집계다.',y,9.95,15.5)
y=para('PRL·PRX·PRX Quantum의 해당 호 197편과 PRB 114권 31–36호 295편은 전날과 같았다. Artificial Intelligence Review 최근 50편 중 새로 확인한 데이터베이스 질의 최적화 리뷰는 이번 비교에서 제외했다.',y+5,9.95,15.5)
y=caption(y+4,'Nature 공식 알림 두 건은 이전 조사와 본문이 같았다. 12월 20일 DQB의 분자 들뜬상태 초기 추정과 이번 진동 분광 계산을 구분했다. DOI와 판본은 7쪽에 표시했다.')
end(1,y)
title(2,'분자 분광학    /    Gönnheimer 연구진 [1]','봉우리의 위치와 세기는 어떻게 결정될까')
y=section('분자의 원자들을 조금 밀었다가 놓으면 원래 자리로 돌아가려는 힘이 작용한다. 힘이 클수록, 움직이는 원자의 질량이 작을수록 대체로 빠르게 진동한다. 세 분자가 모이면 분자 내부의 결합이 늘고 줄 뿐 아니라 이웃끼리 거리가 달라지고 서로 기울기도 한다.',139)
y=section('여러 원자가 한 주파수로 함께 움직이는 방식을 정상 진동 모드라고 부른다. 이 주파수가 스펙트럼에서 봉우리의 위치를 정한다. 어느 모드가 얼마나 강하게 나타날지는 전자 구름의 반응에 달려 있다.',y+7)
y=head(y+18,'한 가지 진동을 두 가지 빛으로 관찰한다')
y=grid(y-4,[100,224,A-324],['관찰 방법','원자가 움직일 때 변하는 양','세기를 계산하려면'],[
['적외선 흡수','양전하와 음전하가 얼마나 떨어져 있는지 나타내는 쌍극자 모멘트','진동 방향을 따라 쌍극자 모멘트가 변하는 비율을 구한다.'],
['라만 산란','전기장이 전자 구름을 얼마나 쉽게 변형하는지 나타내는 분극률','같은 방향을 따라 분극률이 변하는 비율을 구한다.']],9.9)
y=caption(y+17,'편집부 개념도  |  [1] 계산 방법과 보충 노트 4. 조화 근사에서 원자를 양쪽으로 조금씩 옮겨 변화율을 구했다. 분극률은 전기장의 방향에 따라 반응이 달라질 수 있어 여러 성분을 함께 다룬다.')
y=head(y+18,'전기장에 대한 계산 180만 건 이상')
y=section('에너지와 힘을 계산해 놓은 자료만으로는 전기장에 따른 반응을 직접 가르치기 어렵다. 연구진은 분자와 응집 환경의 전기적 반응을 모은 SPICE-α를 만들고, 하나의 모델 MACE-MDP가 쌍극자 모멘트와 분극률을 함께 예측하도록 훈련했다. 스펙트럼 자체를 정답으로 주지는 않았다.',y)
y=section('고립 분자 7,147개의 라만 일치도는 평균 0.97이었다. 원자 운동은 MACE-OFF23(L)이 계산했다. 같은 조합으로 분자 셋을 다루면 평균은 0.84로 낮아졌다. 두 집단은 조성이 다르므로, 이 차이만으로 세 분자 사이의 힘을 원인으로 지목하기는 어렵다.',y+7)
y=box('좀 더 직접적인 비교가 가능하다. 세 분자를 배치한 같은 시험 사례에서 전기적 반응 모델을 고정하고, 원자들이 어느 자리에 머물며 어떻게 진동하는지를 구하는 방법을 바꿔 본다.',y+8)
end(2,y)
title(3,'수치 대조    /    R-3B69','같은 69개 구조를 짝지어 보니')
y=section('결정에서 가져온 세 분자 조합 23종에 각각 세 가지 배치를 썼다. 연구진은 배치마다 에너지가 낮아지도록 원자 위치를 조정하고 그 주변의 에너지 곡률로 진동을 구했다. 이 과정을 기계학습 포텐셜 또는 DFT로 수행했다. 두 경우 모두 전기적 반응은 MACE-MDP가 맡았다. [1]',138)
y=head(y+15,'DFT 기준 스펙트럼과의 일치도   /   평균과 표준편차')
t=y+4; x0=L+151;x1=R-105;unit=(x1-x0)/1.10
for u in [0,.25,.50,.75,1]:
 x=x0+unit*u;line(x,t+11,x,t+158,teal if u==1 else gray,.8);text(x,t+2,str(u),8.4,'K',slate,'center')
for i,(k,v,sd,c) in enumerate([('라만   ·   OFF23(L)',.84,.14,navy),('라만   ·   DFT',.98,.02,teal),('적외선   ·   OFF23(L)',.76,.24,navy),('적외선   ·   DFT',.98,.02,teal)]):
 yy=t+29+i*36+(8 if i>1 else 0);text(L,yy+3,k,10.1,'B',c)
 lo=x0+(v-sd)*unit;hi=x0+(v+sd)*unit;line(lo,yy,hi,yy,c,1.8)
 for x in [lo,hi]:line(x,yy-5,x,yy+5,c,1.5)
 dots(x0+v*unit,yy,4.2,c);text(R,yy+3,f'{v:.2f}  ±  {sd:.2f}',10.5,'B',c,'right')
line(L,t+82,R,t+82,gray)
y=caption(t+181,'리뷰 재구성  |  [1] 표 1의 반올림 수치. 점은 69개 구조의 평균, 선은 평균에서 양쪽으로 한 표준편차다. 점수는 0에서 1 사이이며 1에 가까울수록 모양이 비슷하다. 표준편차는 구조 간 산포를 나타낸다.')
y=head(y+18,'개별 점수로 다시 계산한 평균 차이')
y=grid(y-4,[106,109,105,97,A-417],['분광법','OFF23(L)','DFT','평균 차이','상승 건수'],[['라만','0.8351','0.9798','+0.1447','69 / 69'],['적외선','0.7636','0.9845','+0.2210','69 / 69']],10.1)
y=caption(y+17,'편집부 검산  |  저자 저장소 c6c6af6의 R-3B69 점수표 네 개를 구조 이름으로 짝지었다. 반올림 전의 점수를 뺐다. 69개는 독립된 물질 수가 아니며 모델을 재학습하지 않았다.')
y=section('일치도는 같은 주파수 눈금에 놓은 두 세기 벡터 사이 각도의 코사인을 제곱한 값이다. 강한 봉우리가 조금만 밀려도 낮아지며, 모든 세기에 같은 배수를 곱해도 달라지지 않는다. 점수만으로 절대 세기를 평가할 수 없는 이유다.',y+8)
y=box('DFT 조합은 기준 계산과 진동 정보를 공유한다. 해당 시험에서 구조와 진동 계산의 영향을 가려낼 수 있지만, 실험과의 일치도를 뜻하지 않는다. DFT 최적화 뒤 22개 구조에서 허수 진동수가 남았다. 그 크기가 30 cm⁻¹ 미만인 해당 모드는 제외했다. [1]',y+6)
end(3,y)
title(4,'전기적 반응    /    물과 수소 분자','전자 구름이 얼마나 쉽게 변형될까')
y=section('Park 연구진은 전기적 반응의 정답을 직접 주지 않고 에너지와 힘으로 모형을 훈련했다. 각 원자 주위의 전하 분포를 전하량과 쌍극자 등으로 표현하고, 먼 원자들이 만드는 전기장에 따라 분포가 바뀌는 효과를 더했다. 그러면 전기장에 따른 쌍극자의 변화를 구할 수 있다. [2]',137)
y=head(y+14,'액체 물에서 변화의 방향과 값의 크기를 따로 대조했다')
y=grid(y-4,[137,131,A-268],['물 분자와 배치 수','대조한 기준','모형과 기준값의 관계'],[
['64개 × 604개 배치','RPBE-D3 계산','에너지와 힘을 학습한 훈련 자료다.'],
['32개 × 1,000개 배치','PBE 분극률','방향 평균값은 상관계수 0.86, 체계적 차이 11.0 Å³ (24.7%). 방향에 따른 성분은 상관계수 0.89.']],9.9)
y=caption(y+17,'리뷰 재구성  |  [2] 그림 2(c, d)와 방법 절. 훈련과 대조에 서로 다른 DFT 근사를 썼다. 전기적 반응을 환산하는 데는 물의 고주파 유전율 실험값 1.78을 사용했다.')
y=section('배치가 바뀔 때 값이 함께 커지고 작아져도 평균값은 한쪽으로 치우칠 수 있다. 반면 분극률에 일정한 값만큼 차이가 나도 변화율을 구하면 그 차이는 사라진다. 물의 저주파 라만 봉우리에서 관측한 상대 세기 차이를 곧바로 24.7%로 설명할 수 없는 까닭이다.',y+7)
y=head(y+17,'초전도 큐비트로 구한 것은 주파수에 따른 반응이다')
y=section('Huang 연구진은 2022년 수소 분자에 대해 두 큐비트로 전자 상태를 표현했다. 결합 길이를 고정한 뒤 가하는 전기장의 주파수를 바꿔 가며 동적 분극률을 계산했다. 공간 대칭을 이용한 오차 완화로 같은 최소 기저에서 모든 전자 배치를 고려한 계산과 더 잘 맞았다. 일부 주파수에서는 차이가 남았다. [3]',y)
t=y+6
for i,label in enumerate(['평형 길이','평형의 2배','평형의 3배']):
 x=L+i*171;rect(x,t,164,62,blue,4);text(x+82,t+16,label,9.5,'B',navy,'center');u=15*(i+1);line(x+82-u,t+39,x+82+u,t+39,slate,1.4)
 for dx in [-u,u]:dots(x+82+dx,t+39,7,teal)
y=caption(t+78,'편집부 개념도  |  [3] 그림 2(b–d). 점은 수소 원자핵, 간격은 상대 결합 길이다. 세 계산 모두 감쇠 매개변수는 0.1 원자단위였다. 이 세 점으로 평형 부근의 라만 세기를 결정한 실험은 아니다.')
end(4,y)
title(5,'고전 모사    /    Aarts 연구진 [4]','작은 고리가 맞아도 전체의 요동은 다르다')
y=section('격자 위에 놓인 장의 배치를 무작위로 뽑아 평균을 내면 양자장 이론의 예측을 계산할 수 있다. 이때 격자의 작은 사각형을 한 바퀴 돌았을 때 얻는 값과 격자 전체가 서로 다른 위상 상태를 얼마나 자주 탐색하는지는 표본의 서로 다른 면을 시험한다.',138)
y=section('연구진은 2차원 U(2) 이론에서 역결합 매개변수 β가 2일 때 만든 배치 10만 개로 확산 모형을 훈련했다. β를 18로 바꾼 뒤, 잡음을 걷어 내는 단계마다 무작위 힘을 더해 배치를 갱신하는 랑주뱅 절차를 몇 번 반복할지 달리했다.',y+7)
y=head(y+16,'16 × 16 격자   /   단계마다 갱신하는 횟수를 열 배로 늘리면')
y=grid(y-4,[138,120,123,A-381],['관측량','250회','2,500회','해석적 기준값'],[
['2 × 2 윌슨 고리','0.61824(7)','0.6187(5)','0.618647'],['위상 감수성','0.00837(5)','0.00645(9)','0.006399']],10.2)
y=caption(y+15,'리뷰 재구성  |  [4] 표 I의 무차원 격자 값. 괄호는 마지막 자릿수의 보고 불확도다. 위상 감수성은 전체 위상 전하를 제곱한 값의 평균을 격자 넓이로 나눈 양이다.')
y=head(y+15,'기준값에 대한 상대 편차의 크기')
t=y+3
for i,(k,p,c) in enumerate([('윌슨 고리    250회',abs(.61824/.618647-1)*100,navy),('윌슨 고리    2,500회',abs(.6187/.618647-1)*100,teal),('위상 감수성    250회',abs(.00837/.006399-1)*100,navy),('위상 감수성    2,500회',abs(.00645/.006399-1)*100,teal)]):
 v=t+22*i;text(L,v+2,k,9.4,'B',c);line(L+148,v-1,L+440,v-1,gray);dots(L+148+(math.log10(p)+3)*58.4,v-1,3.8,c);text(R,v+2,(f'{p:.4f}' if i<2 else f'{p:.2f}')+'%',9.4,'B',c,'right')
for j,n in enumerate(['0.001','0.01','0.1','1','10','100%']):
 x=L+148+58.4*j;text(x,t+85,n,8.4,'K',slate,'center')
y=caption(t+107,'편집부 검산  |  가로축은 한 칸에 열 배씩 커지는 로그 눈금이다. 표의 중심값과 기준값 차이의 절댓값을 기준값으로 나눴다. 통계적 유의성이나 실행 시간의 비율을 나타내지 않는다.')
y=box('32 × 32와 64 × 64 격자에서는 β = 18일 때 250회 결과만 실렸다. 큰 계에서도 2,500회로 충분한지, 양자 장치와 비교해 얼마나 빠른지는 이 표에서 판단할 수 없다.',y+6)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안','분광 계산에서 먼저 고칠 부분을 찾는 법')
y=head(143,'우선 기획    /    '+a['plans'][0][0])
y=section(a['plans'][0][1],y)
y=section('결정 구조가 다른 두 시료를 구별하는 장면에서 시작한다. 파라세타몰은 두 결정형의 라만 스펙트럼 차이가 계산에서 분명했다. 아스피린은 차이가 작았다. 연구진은 결정에 맞춰 조정한 포텐셜로 원자를 움직이고 MACE-MDP로 분극률을 계산했다. 분자 셋의 조화 근사 결과와 구분할 대목이다. [1]',y+7)
y=section('이어서 격자가 팽창할 때 300 cm⁻¹ 아래의 집단 진동이 특히 민감하게 달라진 선행 연구를 짚는다. [5] 같은 온도와 결정형에서 진동 계산만 바꾼 경우와, 원자의 경로를 고정하고 분극률 계산만 바꾼 경우를 나눠 봉우리의 위치와 상대 세기를 대조한다.',y+6)
y=box('확인할 근거  |  수소 분자에서 같은 기저와 같은 전기장 주파수를 쓰고 평형점 양쪽의 가까운 결합 길이에서 분극률을 구한다. 변위 폭에 따른 차분 오차, 양자 회로의 측정 횟수와 오차 완화 비용을 기록한다. 이 검증을 결정 계산으로 곧장 확대할 수는 없다.',y+7)
y=head(y+15,'후속 기획    /    '+a['plans'][1][0])
y=section(a['plans'][1][1],y)
y=head(y+14,'외부 공유용 문안')
y=para(a['external'],y,10.4,17)
y=head(y+13,'다음 조사에서 확인할 사항')
for t,s in a['watch']:
 text(L,y,t,9.6,'B',teal);y=para(s,y,9.6,15,'K',ink,L+84,A-84)+5
end(6,y)
title(7,'참고문헌    /    2026년 12월 20일 기준','원논문과 검증 범위')
y=para('서지 항목을 누르면 DOI로 연결된다. [1, 2]는 동료 심사를 거친 선공개본이다. 수치와 그림 번호는 이번에 확인한 판본을 따랐다. 저자 공개 코드와 예제는 열람 범위에 포함했으며 재학습과 장치 실험은 수행하지 않았다.',136,10.1,16)+12
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.15,12.9,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+1,9.1,13.5,'K',teal,L+24,A-24)+9
y=head(y+10,'공개 자료와 그림 출처')
for x,t,url in [(L,'[1] 점수표 4종','https://github.com/Nilsgoe/Benchmark-MACE-MDP/tree/c6c6af6283904ea89fae3607adc5000873c74d68/R-3B69'),(L+122,'[2] LES 코드','https://github.com/ChengUCB/extended_les_fit'),(L+245,'[4] 코드 v1.0.0','https://doi.org/10.5281/zenodo.24131871'),(L+383,'CC BY 4.0','https://creativecommons.org/licenses/by/4.0/')]:
 text(x,y,t,9.5,'B',teal,url=url)
y=caption(y+23,'[1, 2, 4]의 논문 이용 조건은 CC BY 4.0이다. 편집부가 논문의 수치와 공개 표의 집계로 새 도표를 제작했다. [3]은 결합 길이의 비율만 그린 자체 개념도다. 원 그림이나 소프트웨어를 복제하지 않았다.')
y=box('양자 머신러닝 리뷰 [6]은 알고리즘과 응용 분야를 구분하는 참고 자료다. 표 15와 본문의 정확도·실행 시간 차이가 해소됐는지 확인할 때까지 수치 인용은 보류한다. 이번 비교에는 계산 장치와 관측량을 따로 표시했다.',y+7)
end(7,y)
doc.save()
