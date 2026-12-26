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
os.environ['SOURCE_DATE_EPOCH'] = str(1798123200)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('게르마늄 양자점의 전하와 스핀 회전, 마요라나 모드, 다이아몬드 결함과 분자 스핀 계측')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 24     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 판단    /    양자점과 스핀 계측',a['title'])
y=section(a['summary'][0],139)
y=section(a['summary'][1],y+8)
y=head(y+13,'같은 신호에서 구별해야 할 물리량')
y=grid(y-3,[95,121,A-216],['대상','연구 질문','근거와 의미'],a['comparison'],9.75)
y=head(y+23,'왜 이 네 편을 함께 읽었나')
y=section('스핀의 회전과 마요라나 모드의 겹침은 전하를 통해 간접적으로 짐작할 수 있다. 그 추정이 맞는지 확인하려면 비교할 물리량부터 골라야 한다. 다이아몬드와 분자 실험은 비교할 시간과 기준 상태를 바꾸면 해석이 어떻게 달라지는지 보여 준다.',y)
y=box('우선 기획은 게르마늄 양자점의 이동 경로를 정하는 문제다. 지난 스핀 이동 리뷰에서 살핀 얽힘 측정보다 한 단계 앞서, 어느 구간에서 추가로 스핀의 방향을 확인해야 할지 묻는다.',y+4)
y=caption(y+5,'12월 24일 조사  /  23–24일 온라인 공개 논문을 중심으로 PRL·PRB·PRX·PRX Quantum을 확인했다. Nature 계열과 Artificial Intelligence Review는 웹 목록에 접속 제약이 있어 공식 피드와 서지 색인으로 일부 보완했다.')
end(1,y)
title(2,'01    /    게르마늄의 정공 스핀    ·    고전 모의실험 [1, 2]','얼마나 도는지 알아도 축이 남는다')
y=section('정공은 전자가 빠진 자리가 양전하를 띤 입자처럼 움직이는 현상이다. 이웃 양자점으로 정공이 건너갈 때 스핀과 궤도 운동의 결합이 스핀을 돌릴 수 있다. Liu 연구진은 게르마늄 이중 양자점의 전류를 분광해 이 결합이 전기장에 따라 달라지는 것을 보였다. [2]',139)
y=section('점이 늘어나면 각 구간에서 일어나는 회전을 따로 알아내기 어렵다. Taylor 연구진은 2 × 2 배열의 허바드 모형을 대각화해 전압에 해당하는 퍼텐셜과 수직 자기장의 세기에 따른 네 점의 평균 정공 수를 계산했다. 그 분포를 그림처럼 읽는 신경망을 물리량별로 훈련했다. [1]',y+8)
y=head(y+14,'회전의 두 성분이 전하에 남긴 단서')
y=grid(y-3,[116,137,A-253],['추정 대상','새 모의 자료의 R²','결과를 읽는 법'],[
['회전 매개변수 θ','0.9428','스핀 반전 진폭의 크기는 |t sin θ|다. t는 터널링 세기다. θ의 평균 제곱 오차의 제곱근은 0.014였다.'],
['회전축 방향 φ','약 0','훈련 자료에서는 0.9999를 넘었다. 처음 본 그림에서는 평균을 답하는 것만큼만 맞혔다.']],9.8)
y=caption(y+16,'[1] 저자본 v1의 식 1, 그림 2·5와 표 1. θ의 기준 범위는 0–0.2, φ는 0–π/2이다. 결정계수 R²는 예측값이 자료의 변화를 얼마나 설명하는지 나타낸다. 1은 완전한 일치다. 게이트 성공률로 환산할 수 없다.')
y=head(y+15,'점마다 자기장에 다르게 반응한다면')
x0=L+160;span=A-240
for j,(t,v) in enumerate([('0.05',0.9223),('0.10',0.8620),('0.20',0.6703)]):
 yy=y+10+j*24
 text(L,yy,'기울기 상한   '+t+' rad',9.9,'K',ink)
 rect(x0,yy-10,span,11,blue,2);rect(x0,yy-10,v*span,11,teal,2)
 text(R-9,yy,'%.4f'%v,10.2,'B',navy,'right')
for v in [0,.25,.5,.75,1]:
 x=x0+v*span;line(x,y+62,x,y+67,slate);text(x,y+80,'%g'%v,9,'K',slate,'center')
text(L,y+80,'θ를 추정한 결정계수 R²',9.5,'B',teal)
y=caption(y+102,'그림 1  /  리뷰 재구성. [1] 보충표 2의 세 조건이다. 점마다 유효 자기장의 축이 기우는 각도를 0에서 각 상한 사이로 뽑았다. 국소 자기 반응의 크기도 0.9–1.1로 달라지는 모형이다. 표에는 오차막대가 없다.')
y=box('저자들이 비스듬한 방향의 자기장을 추가하고 θ 범위도 0–π/2로 넓히자 φ의 R²는 0.78이 됐다. 두 변화의 기여를 분리하려면 θ 범위를 고정한 비교가 필요하다. [1] 보충 그림 S4',y+6)
end(2,y)
title(3,'02    /    보조 양자점의 양자 정전용량    ·    이론 [3]','봉우리의 위치가 같을 때 높이를 보는 이유')
y=section('마요라나 모드 두 개를 사슬 양끝에 나눠 두려는 이유는 한쪽에만 생긴 교란이 저장한 정보를 쉽게 바꾸지 못하게 하기 위해서다. 전자 수가 짝수일 때와 홀수일 때 바닥상태의 에너지가 같아도, 두 모드가 양끝으로 잘 갈라졌는지는 따로 물어야 한다.',139)
y=section('Dourado 연구진은 사슬 한쪽 끝에 보조 양자점을 붙였다. 점의 에너지를 조금씩 바꾸면 바닥상태 에너지가 휘어지는 정도가 달라진다. 이 곡률에 반응하는 양자 정전용량을 이용하면 외부 전극에서 전자를 들여오지 않고도 짝수·홀수 상태를 비교할 수 있다.',y+8)
y=head(y+15,'사슬에서 센서까지')
rect(L,y-3,A,102,blue,5)
for dx,name,c in [(70,'보조 양자점',orange),(252,'사슬의 왼쪽 끝',teal),(426,'오른쪽 끝',teal)]:
 dots(L+dx,y+35,16,c)
 text(L+dx,y+40,str([70,252,426].index(dx)+1),11,'B',white,'center')
 text(L+dx,y+76,name,10,'B',navy,'center')
for a0,b0,label in [(88,234,'센서 결합  0.05'),(270,408,'사슬 안의 결합')]:
 line(L+a0,y+35,L+b0,y+35,slate,1.8);text(L+(a0+b0)/2,y+25,label,9.5,'K',slate,'center')
y=caption(y+118,'그림 2  /  편집부 개념도. [3] 저자본 v1 그림 1·2를 바탕으로 연결 관계만 그렸다. 0.05는 저자 모형의 에너지 단위로 쓴 터널링 세기다. 실제 길이나 파동함수의 모양은 나타내지 않았다.')
y=grid(y+3,[124,121,A-245],['사슬의 조건','짝수·홀수 봉우리','두 모드를 구별하는 단서'],[
['분할 0,  |M| = 1','같은 위치와 높이','에너지가 같고 센서가 닿는 끝에서 두 모드가 분리된 이상적인 경우다.'],
['분할 0,  |M| = 0.7','같은 위치, 다른 높이','에너지로는 같아 보여도 센서 쪽에서 두 모드가 겹쳐 짝수·홀수의 곡률이 달라진다.'],
['분할 0.2,  |M| = 1','다른 위치','에너지 차이로 봉우리가 갈라진다. 분할은 그림 2의 모형 단위로 표시했다.']],9.9)
y=caption(y+16,'리뷰 재구성  /  [3] 식 2–6과 그림 2a–f. |M|은 센서 쪽 끝에서 마요라나 모드의 분리 정도를 나타내는 국소 편극의 크기다. 사슬 양끝을 모두 측정한 값으로 해석할 수 없다.')
y=box('보조점과 사슬 사이에 전하 반발이 있으면 봉우리의 간격도 바뀐다. 보충 그림 S3의 반발 세기 0.25 사례처럼 센서의 영향까지 계산해야 한다. 이 모형만으로 소자의 위상 보호를 입증할 수는 없다.',y+7)
end(3,y)
title(4,'03    /    다이아몬드의 질소·빈자리 결함    ·    계산과 실험 [4, 6]','흔들리는 격자에서 스핀의 수명을 구하다')
y=section('다이아몬드에서 질소 원자 옆의 탄소 자리가 비면 그 주변에 전자 스핀을 가둘 수 있다. 온도가 올라가면 원자들이 진동하며 스핀이 느끼는 환경을 바꾼다. 원자를 고정한 채 주위 핵스핀의 영향만 계산하면 격자와 에너지를 주고받는 과정을 놓친다.',139)
y=section('Drigo 연구진은 스핀 분극을 고려한 밀도범함수 이론(DFT)으로 얻은 값을 이용해 두 모형을 훈련했다. 하나는 원자에 작용하는 힘과 에너지를, 다른 하나는 원자 배치에 따라 외부 자기장 없이도 스핀 준위가 갈라지는 정도와 방향을 예측한다. 격자가 떨릴 때 이 갈라짐이 시간에 따라 얼마나 비슷하게 이어지는지로 이완률을 구했다.',y+9)
y=head(y+15,'열평형으로 돌아가는 시간 T₁')
x0=L+120;span=238
for x in [0,.5,1,1.5,2]:
 xx=x0+x/2*span;line(xx,y,xx,y+129,gray)
 text(xx,y+146,'%g'%x,9.6,'K',slate,'center')
for i,(name,v,e,label,c) in enumerate([('400 K   계산',1.23,.27,'1.23 ± 0.27',teal),('400 K   측정 [4]',1.75,.22,'1.75 ± 0.22',orange),('600 K   계산',.55,.13,'0.55 ± 0.13',teal),('600 K   측정 [6]',.340,.050,'0.340 ± 0.050',orange)]):
 yy=y+14+30*i+(9 if i>1 else 0);xx=x0+v/2*span;u=e/2*span
 text(L,yy+4,name,10,'B',c)
 line(xx-u,yy,xx+u,yy,c,1.7)
 for k in (-u,u):line(xx+k,yy-5,xx+k,yy+5,c,1.2)
 dots(xx,yy,4,c);text(R-5,yy+4,label+' ms',10.2,'B',c,'right')
line(L,y+63,R,y+63,gray)
text(R-6,y+146,'T₁  (ms)',10,'B',navy,'right')
y=caption(y+169,'그림 3  /  리뷰 재구성. [4] 저자본 v2 그림 4 위 패널과 본문의 값, [6] 단일 결함 실험을 같은 단위로 표시했다. 가로 막대는 각 출처의 ± 보고값이다. 계산은 궤적을 구간으로 나눠 오차를 추정했다. 실험과 계산의 오차를 같은 신뢰구간으로 간주하지 않았다.')
y=section('400 K에서는 계산이 실험보다 0.52 ms 짧다. 600 K에서는 반대로 0.21 ms 길다. 두 차이는 편집부가 중심값을 빼서 얻었다. 서로 다른 시료와 측정법이 섞여 있어 온도에 따라 오차 부호가 바뀌는 원인까지 밝힐 수는 없다.',y+14)
y=box('계산에는 원자 10,648개의 고전적 운동을 16 ns 동안 추적한 결과와 고온에서의 선형응답 이론을 썼다. 밀리초 동안 스핀을 직접 따라간 계산은 아니다. 위상이 흐트러지는 시간 T₂를 계산할 때는 자기 잡음의 영향도 고려했다. 연구진이 300–400 K에서 새로 측정한 양은 T₁이다.',y+8)
end(4,y)
title(5,'04    /    광학 집게에 가둔 불화칼슘 분자    ·    계측 실험 [5]','50 ms와 100 ms의 기준은 다르다')
y=section('같은 미세한 회전을 여러 분자로 측정하면 분자 수를 늘릴수록 오차가 줄어든다. Holland 연구진은 분자 수를 그대로 두고 오차를 더 줄였다. 분자마다 생기는 흔들림이 측정하려는 방향에서 서로 상쇄되도록 분자들을 얽히게 했다. 이것이 스핀 압축이다.',139)
y=section('연구진은 2.1 μm 간격으로 늘어선 여덟 자리에 불화칼슘 분자를 가두고, 두 회전준위를 스핀으로 사용했다. 분자끼리 쌍극자 상호작용으로 들뜸을 교환하는 동안 마이크로파 펄스로 원치 않는 위상 변화를 줄였다.',y+8)
y=head(y+13,'흔들림과 신호의 크기를 함께 비교하면')
y=para('스핀의 흔들림이 작아져도 회전에 대한 신호가 함께 약해지면 도움이 되지 않는다. 와인랜드 지표 ξ²는 측정 방향의 분산에 분자 수를 곱하고 평균 집단 스핀 길이의 제곱으로 나눈다. 표준양자한계는 1이며 작을수록 좋다.',y,10.6,17.5)
y=grid(y+3,[143,140,A-283],['여덟 분자를 고른 자료','최대 계측 이득','ξ²로 바꾼 중심값'],[
['측정 오류 보정 전','2.2 ± 0.3 dB','약 0.60'],
['측정 오류 보정 후','3.0 ± 0.3 dB','약 0.50']],10.2)
y=caption(y+16,'그림 4  /  리뷰 재구성. [5] 저자본 v1 그림 2d의 XX 상호작용 조건이다. 두 행 모두 빈자리가 없는 배열을 골랐다. 식별·검출 과정의 오류 보정만 다르다. ±는 300회 부트스트랩 표준편차다. 편집부는 이득 G의 중심값을 10의 (−G/10)제곱으로 환산했다.')
y=head(y+15,'저장한 두 상태를 나란히 놓은 실험')
y=section('연구진은 분자 간 상호작용이 약한 초미세준위로 정보를 옮겼다가 다시 꺼냈다. 이번에는 준비 오류가 검출된 경우만 빼고, 빈자리가 있는 배열도 남겼다. 전송 직후부터 이미 잡음의 영향이 있었다.',y)
y=grid(y+3,[132,108,A-240],['무엇과 비교했나','이득을 본 시간','물리적 의미'],[
['표준양자한계','50 ms 초과','저장한 압축 상태 자체가 ξ² < 1을 유지했다.'],
['따로 저장한 비얽힘 상태','약 100 ms','기준 상태도 잡음에 노출된다. 이 상태보다 나은 정밀도를 더 오래 유지했다.']],9.75)
y=caption(y+15,'[5] 그림 4e·f와 공개 데이터 설명. 두 상태의 실제 저장 시각은 조금씩 다르다. 100 ms 동안 3.0 dB를 유지했다는 뜻으로 읽으면 초기 이득과 저장 실험의 조건이 뒤섞인다.')
y=anchor(y+6,'Dryad  /  공개 자료와 판본별 설명    10.5061/dryad.ttdz08mdv','https://doi.org/10.5061/dryad.ttdz08mdv')
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+' [1–3]',138)
y=head(y+14,'같은 전하 그림을 주는 두 경로를 구별하는 순서')
y=grid(y-3,[108,A-108],['글의 구성','확인할 근거와 비교 방법'],[
['전압을 바꿀 때','[2]에서 전류 분광으로 구한 스핀궤도 길이와 [1]에서 추정한 각도가 어떤 소자 조건을 알아야 연결되는지 살핀다. 같은 단위로 바꾸기 전에 소자의 구조와 점 사이 거리를 확인한다.'],
['자기장을 돌릴 때','자기장 방향 하나와 두 개, 좁은 θ 범위와 넓은 범위를 각각 조합해 네 경우를 견준다. 각 양자점에서 실측한 자기 반응을 넣고, 훈련에 쓰지 않은 소자에서 방향 오차와 측정 시간을 함께 잰다.'],
['센서를 붙일 때','[3]에서 보조 양자점과 사슬 사이의 반발을 바꾼다. 정전용량 봉우리의 위치와 높이 중 무엇이 센서의 영향에 더 민감한지 비교한다. 이 검사를 스핀 회전의 직접 검증과 구별한다.']],9.8)
y=head(y+20,'두 번째 기획    ·    '+a['plans'][1][0])
y=section(a['plans'][1][1]+' [4–6]',y)
y=head(y+10,'공유용 브리프')
y=box(a['share'],y-4)
y=head(y+9,'다음 조사')
for label,body in a['watch']:
 text(L,y,label,9.6,'B',teal)
 y=para(body,y,9.6,15.5,'K',ink,L+82,A-82)+7
end(6,y)
title(7,'참고문헌    /    2026년 12월 24일 기준','원논문과 검증 범위')
y=para('저자 공개본의 그림과 수치는 출판본과 달라질 수 있다. [5]는 저자본으로, [7]은 서지 정보로 연결한다. 나머지는 출판사 원문으로 연결한다. 모형 재훈련, 데이터 파일의 재분석과 실험 재현은 하지 않았다.',136,10.2,16.5)+12
def source(j):
 return {5:'https://arxiv.org/html/2606.02500v1',7:'https://api.crossref.org/works/'+refs[6][-1]}.get(j,doi(j))
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=source(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.25,13.2,'K',navy,L+24,A-24,url=source(j))
 y=para(a['reading'][j-1],y+1,9.2,13.6,'K',teal,L+24,A-24)+8
y=head(y+7,'저자 공개본과 그림 출처')
for i,(j,edition) in enumerate([(1,'2604.05052v1'),(3,'2606.21580v1'),(4,'2605.04294v2'),(5,'2606.02500v1')]):
 text(L+i*127,y,'['+str(j)+'] '+edition,9.5,'B',teal,url='https://arxiv.org/html/'+edition)
y=caption(y+22,'편집부가 공개된 수치와 관계를 바탕으로 모든 그림과 표를 새로 그렸다. 원논문의 그림은 옮기지 않았다. 그림·표 번호는 별도 표시가 없으면 해당 저자본 기준이다.')
y=box('Artificial Intelligence Review [7]의 분류에 비춰 보면 [1]은 고전 신경망으로 양자 소자를 연구한 사례다. 신경망을 실행하는 데 양자 프로세서를 사용하지 않았다.',y+5)
end(7,y)
doc.save()
