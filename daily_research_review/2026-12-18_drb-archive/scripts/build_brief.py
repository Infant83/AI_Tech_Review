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
os.environ['SOURCE_DATE_EPOCH'] = str(1797604800)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('원자와 광자의 상관관계, 광자 손실과 측정 오류')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 18     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
from reportlab.lib.utils import ImageReader
def sourceplot(number,x,y,w):
 img=ImageReader(str(root/'artifacts'/f'ruscio-fig{number}.png'))
 iw,ih=img.getSize(); h=w*ih/iw
 doc.drawImage(img,x,H-y-h,w,h)
 return y+h
def credit(n,y):
 text(L,y,f'L. Ruscio et al. [1]   ·   Phys. Rev. Lett. 137, 250601 (2026)   ·   원그림 {n} 전체 발췌, 크기 조정',8.6,'K',slate,url=doi(1))
 text(R,y,'CC BY 4.0',8.8,'B',teal,'right',url='https://creativecommons.org/licenses/by/4.0/')
 return y+20
def subsection(x,y,t,w=220):
 return para(t,y,10.4,17.2,'K',ink,x,w)
title(1,'핵심 요약   /   EXECUTIVE SUMMARY',a['title'])
y=section(a['summary'][0],140)
y=section(a['summary'][1],y+5)
y=head(y+15,'양자 실험 세 편과 재료 계산 두 편')
cols=[85,144,A-229]
y=row(y-6,cols,['연구','질문','보고된 결과와 비교 조건'],navy,True)
for i,r in enumerate(a['comparison']):
 y=row(y,cols,r,white if i%2 else blue,sz=9.7)
y=head(y+28,'다음 리뷰에서 따져 볼 비용')
y=section('양자 연결망에서 기다리는 시간은 광자가 사라진 시행과 잘못된 값을 낸 시행에 모두 들어간다. 한 번의 시도에 걸리는 시간도 광자 수와 함께 늘어날 수 있다. 두 방식을 같은 시간 동안 가동하면 올바른 상관을 몇 번이나 얻을 수 있을까?',y)
y=caption(y+5,'다섯 편 모두 2026년 12월 17일 온라인 공개됐다. 조사 기준일은 한국시간 12월 18일이다. 논문별 열람 범위와 원문 링크는 7쪽에 실었다. [4, 5]는 제일원리 계산을 활용한 고전 시뮬레이션이다.')
end(1,y)
title(2,'광자 손실   /   원자와 빛의 상관관계 [1]','두 광자의 측정값을 곱하면')
y=section('광자 하나가 큐비트 하나를 운반할 때 그 광자가 사라지면 검출기에는 아무 기록도 남지 않는다. 알 수 없는 양자 상태를 미리 복제해 둘 수도 없다. 여러 광자를 얽히게 하면 어떨까. 같은 측정값을 얻는 방법이 여럿이라면 남은 광자에 맞춰 그중 하나를 쓸 수 있다.',139)
y=section('연구진은 거울 사이에 가둔 루비듐 원자 두 개가 광자를 차례로 내놓게 했다. 아래 육각형에서 검은 점 E는 두 원자가 함께 맡은 큐비트다. 다른 다섯 점은 광자다. 선은 이들을 얽히게 한 연산을 뜻한다. 실제로는 광자가 시간차를 두고 검출기에 도착한다.',y+5)
y+=4
b=sourceplot(2,L,y,270)
x=L+285
text(x,y+15,'어떤 광자가 남았을까',12.6,'B',teal)
t=subsection(x,y+40,'회색 점은 잃은 광자다. (a)에서 남은 3번의 편광을 Z 기준으로, 5번은 X 기준으로 측정한다. 두 결과는 각각 +1 또는 −1이다. 곱 Z₃X₅가 다섯 광자를 하나로 취급한 논리 큐비트의 Z 측정값이다.')
t=subsection(x,t+7,'(b)에서는 3번이 없다. 남은 세 광자의 X₁Z₂X₅가 같은 역할을 한다. 부호가 정한 상관관계 덕분에 결과를 바꾸지 않고 3번에 대한 의존성을 없앨 수 있다.')
y=credit('2(a–d)',max(b,t)+13)
y=caption(y,'초록은 논리 Z, 파랑은 논리 X를 구하는 조합이다. X와 Z는 편광을 측정하는 서로 다른 기준이다. (b)와 (c)는 같은 광자를 잃었지만 서로 다른 기준을 택한 예다. (d)에서는 X₂X₃로 논리 X를 구한다. 두 기준은 별도 시행에서 측정했다.')
y=head(y+13,'두 개만 남는 열 가지 경우 가운데')
y=section('두 광자를 고르는 방법은 열 가지다. 측정 기준을 하나 정하면 열 가지 중 두 경우에만 값을 구할 수 있다. 세 광자가 남으면 가능한 열 가지 조합 중 여덟 가지로 늘어난다. 다섯 광자를 모두 검출한 시행만 남겨서는 이런 차이를 관찰할 수 없다.',y)
y=box('2014년 Bell 연구진은 경로에 담은 큐비트 하나를 지우고 상태를 얼마나 잘 복원하는지 살폈다. 2024년 Thomas 연구진은 두 원자로 고리 형태의 얽힘 구조를 만들었다. 이번에는 실제로 광자를 잃은 시행을 포함해 결과를 얻을 확률을 따졌다. [6, 7, 1]',y+2)
end(2,y)
title(3,'광자 손실   /   결과가 없을 때와 틀릴 때 [1]','측정값을 더 자주 얻고도 정답은 줄었다')
y=section('가로축은 검출되지 않은 광자의 비율이다. 세로축은 선택한 기준에서 논리 큐비트의 측정값을 얻지 못한 비율이다. 광자 하나에만 정보를 담는다면 두 비율이 같아 검은 점선 위에 놓인다. 측정점이 이 선보다 아래에 있을수록 부호를 쓴 이득이 크다.',139)
y+=5
b=sourceplot(3,L,y,292);x=L+308
text(x,y+15,'확대 그림의 빨간 원',12.5,'B',teal)
t=para('X와 Z를 따로 측정한 뒤 두 비율을 각각 평균했다. 물리 손실은 48.1 ± 0.1%, 논리 손실은 46.1 ± 0.4%다. 오차막대는 1표준편차다.',y+39,10.3,17,'K',ink,x,A-308)
t=para('삼각형은 가로축만 가장 잘 검출된 광자의 손실률 47.4%로 바꾼 비교다. 빨간 곡선은 각 광자가 같은 확률로 독립적으로 사라진다고 가정한 모형이다. 점선과 만나는 지점이 50%다.',t+6,10.3,17,'K',ink,x,A-308)
y=credit('3',max(b,t)+12)
y=caption(y,'파랑은 X, 초록은 Z다. 오른쪽 위로 이어지는 추가 점들은 검출 기록을 확률적으로 더 지워 손실을 늘린 결과다. 실제 광자마다 검출률이 달라 평균점이 모형의 곡선과 정확히 겹치지는 않는다.')
y=head(y+12,'시행 수로 다시 계산한 논리 손실률')
cols=[65,105,100,110,A-380]
y=row(y-5,cols,['기준','조건 충족','다섯 개 검출','결과를 얻음','결과가 없음'],navy,True)
for v in [['X','8,038','377','4,356','45.81%'],['Z','8,000','338','4,290','46.38%']]:
 y=row(y,cols,v,blue if v[0]=='X' else white)
y=caption(y+14,'리뷰 재구성  |  보충자료 표 III. 두 차례의 융합과 검출 시차 조건, 0번 광자의 X 검출, 원자 검출(X는 두 원자, Z는 한 원자)을 요구했다. 각 행에서 1 − 결과를 얻은 수 / 조건 충족 수를 계산해 두 비율을 평균하면 46.09%다.')
y=head(y+11,'오류가 의심되는 결과를 제외하면')
y=section('오류를 걸러 내면 원자와 논리 광자 사이의 벨 상태 충실도 하한이 70.5%에서 75.0%로 올랐다. 한 기준만 측정할 수 있는 경우에도 표본이 공정하다는 가정이 들어간다. 이때 논리 손실률은 X에서 47.8%, Z에서 52.1%로 높아진다. 75.0%와 앞의 손실률 46.1%는 서로 다른 선별 조건에서 얻은 값이다.',y)
y=caption(y+3,'연구진은 원자 스핀을 흔드는 자기장 변동, 융합에 쓰인 두 광자를 구별할 수 있는 정도, 원자와 편광을 조작할 때의 오차를 원인으로 꼽았다. 충실도 하한을 그대로 개별 답이 맞을 확률로 사용할 수는 없다.')
end(3,y)
title(4,'광원과 양자 회로   /   제어가 바꾼 것','빛을 내는 전자의 위치를 전압으로 바꾸다')
y=section('한 전자의 스핀을 이용해 얽힌 광자를 차례로 내보내려면 다음 광자를 낼 때까지 스핀이 얼마나 회전하는지 알아야 한다. 자기장이 같아도 전자가 머무는 곳에 따라 이 속도는 달라진다. 그 차이를 결정하는 무차원 수가 전자의 g 인자다. [2]',140)
y=section('Lienhart 연구진은 위아래로 포갠 두 반도체 양자점에 전압을 걸었다. 전자가 아래쪽에서 위쪽으로 이동할 때, 전자 둘과 정공 하나가 결합한 상태에서 나오는 빛의 스펙트럼으로 전자와 정공의 자기장 반응을 분리했다. 시료 면과 나란한 자기장 6, 7, 8 T에서 얻은 결과다.',y+4)
cols=[169,108,109,A-386]
y=row(y+3,cols,['전자 g 인자의 크기','아래쪽','위쪽','증가량'],navy,True)
y=row(y,cols,['분광 실험','0.336 ± 0.008','0.389 ± 0.003','0.053'],blue)
y=row(y,cols,['8밴드 k·p 계산','0.398','0.424','0.026'],white)
y=caption(y+15,'리뷰 재구성  |  [2] 그림 5(a)·9와 본문. 계산은 두 양자점 사이 AlGaAs 장벽의 알루미늄 몰분율 0.33, 자기장 0.1 T 조건이다. 실험 오차는 스펙트럼 맞춤과 분광기 분해능을 반영한다. 증가량은 논문에 반올림해 실린 양 끝값의 차이다.')
y=section('계산도 전자의 변화 방향을 맞혔지만 그 폭은 측정값의 절반가량이었다. 정공에 대해서는 변화 방향도 달랐다. 전압으로 스핀의 회전 속도를 조절하려면 실제 소자에서 이를 먼저 보정해야 한다는 뜻이다. 이 실험에서 2쪽의 광자 부호를 구현한 것은 아니다.',y+5)
y=head(y+12,'짧은 회로를 여러 번 실행하는 방법 [3]')
y=section('Zhang 연구진은 스핀 둘의 결합이 시간에 따라 변할 때 첫 스핀의 Z 성분 평균을 구했다. 초전도 큐비트 둘로 스핀을, 하나로 보조 큐비트를 구현했다. 무작위로 뽑은 짧은 회로의 결과에 가중치를 곱하는 URCC 방법은 이상적인 조건에서 추정값의 기댓값이 목표값과 같다. 실제 측정에는 잡음과 표본 오차가 남는다.',y)
cols=[158,114,111,A-383]
y=row(y+3,cols,['총 500만 회 측정','보정 전','판독 보정','추가 보정'],navy,True)
y=row(y,cols,['URCC의 관측량 오차','약 0.25','약 0.10','약 0.07'],pale)
y=caption(y+15,'리뷰 재구성  |  [3] 그림 5와 방법. 각주파수 8, 모형 시간 π/4. 마지막 열은 클리퍼드 회로로 잡음을 추정하는 비용을 총 측정 수에 포함했다. URCC와 비교군 cQDRIFT-4의 회로당 최근접 CZ 게이트는 최대 8개다. 비교군에는 추가 보정을 적용하지 않았다. CZ 30개인 cQDRIFT-15는 이상적인 계산값으로만 비교했다.')
y=box('회로의 길이를 제한하면 긴 시간 동안 상태를 유지할 필요는 줄지만, 서로 다른 회로를 얼마나 자주 실행하고 보정을 위해 얼마나 많은 측정을 할지는 여전히 남는다. 게이트 수만으로 계산이 더 빨라졌다고 결론짓기는 어렵다.',y+2)
end(4,y)
title(5,'재료 계산   /   학습 자료와 구조 탐색','소금물에 맞춘 모형으로 결정을 찾는다면')
y=section('염화 이온에서 조금씩 멀어질 때 물 분자의 산소가 얼마나 촘촘히 분포하는지를 그리면 이온 주위의 물 분자 배열을 알 수 있다. Tompa 연구진은 300 K에서 물 332분자와 염화나트륨 여섯 쌍을 모사했다. 소금물에 맞춰 미세조정한 원자 간 퍼텐셜 모형은 기준 시뮬레이션의 분포를 잘 재현했다. [4]',139)
y=section('이제 원자를 무작위로 배치한 뒤 모형이 예측하는 에너지가 낮아지는 쪽으로 위치와 격자를 조절한다. 모형이 원자 두 개가 비정상적으로 가까워진 배열에 낮은 에너지를 매기면 탐색은 그 오류를 오히려 좋은 해로 받아들인다. 그래서 연구진은 구조 탐색까지 직접 시험했다.',y+4)
y=head(y+10,'무작위 구조 500개 중 이상 구조로 분류된 수')
cols=[228,138,A-366]
y=row(y-4,cols,['MACE 모형의 학습 방식','0.1 GPa','50 GPa'],navy,True)
for i,d in enumerate([['기반 모형 그대로','43개  (8.6%)','50개  (10.0%)'],['전체 매개변수 미세조정','101개  (20.2%)','172개  (34.4%)'],['저랭크 적응  (LoRA)','73개  (14.6%)','287개  (57.4%)'],['기존 자료의 계산값도 함께 학습','38개  (7.6%)','57개  (11.4%)'],['기존 자료에 대한 기반 모형의 예측도 학습','35개  (7.0%)','43개  (8.6%)']]):
 y=row(y,cols,d,blue if not i%2 else white)
y=caption(y+15,'리뷰 재구성  |  [4] 저자판 v2 그림 10과 공개 집계표. 기반 모형은 MACE-OMat-0-medium, 미세조정용 자료는 963개다. Na·Cl·O·H로 구성한 열 가지 조성에서 각 50개씩 시험했다. 원자 간 거리, 부피, 에너지 등의 기준으로 분류한 건수를 500으로 나눴다. 구조 탐색 자체를 다시 수행하지는 않았다.')
y=section('50 GPa에서 기반 모형의 예측도 함께 학습한 방식은 일반 미세조정보다 이상 구조가 129개 적었다. 이 검사를 통과한 후보 사이의 에너지 순위까지 신뢰하려면 밀도범함수이론(DFT) 등으로 에너지를 다시 비교해야 한다.',y+4)
y=head(y+11,'이산화티타늄에서 전하가 건너뛴 자리 [5]')
y=section('전하가 주변 격자를 변형시키고 그 변형과 함께 움직이는 상태를 폴라론이라 한다. Ahart 연구진은 제일원리 계산으로 신경망 두 개를 학습시켰다. 하나는 에너지와 힘으로 원자들의 움직임을 계산하고, 다른 하나는 원자별 스핀 자기모멘트로 전하의 위치를 추적한다. 아나타제 결정의 경우 비물리적인 장거리 도약이 섞일 수 있어 둘째 이웃으로 정공이 옮겨 간 경로를 골랐다.',y)
y=box('600 K에서 5 ns 동안 모사한 정공 도약은 7,607회였다. 드문 경로를 처음부터 학습에서 뺐다면, 긴 모사에서 그 경로가 나타나지 않았다는 사실만으로 실제 물질에서도 그 경로가 닫혀 있다고 판단하기 어렵다.',y+2)
end(5,y)
title(6,'편집부 제안   /   다음 리뷰 기획',a['plans'][0][0])
y=section(a['plans'][0][1],140)
y=box('원자와 광자에서 얻은 측정값의 부호가 기대한 관계를 따를 때를 한 번의 성공으로 세어 보자. 결과가 없는 시행과 결과가 틀린 시행은 성공 횟수에는 모두 0으로 기여한다. 두 실패를 줄이기 위해 손봐야 할 장치가 다르다. [1]',y+2)
y=head(y+13,'같은 시간 동안 두 광원을 시험한다면')
for i,t in enumerate([
 '광자 한 개를 쓰는 기준 실험과 다섯 개를 쓰는 실험에서 상태 준비를 시도한 시점부터 시간을 잰다. 두 차례의 융합에 실패한 시행과 검출기를 다시 맞추는 시간도 포함한다.',
 '측정 기준별로 준비 조건을 통과한 횟수, 측정값을 구한 횟수, 원자와의 상관이 맞은 횟수를 센다. 오류 검출로 버린 시행을 따로 표시하고, 같은 광자 손실에서 자기장 안정화가 정답 수를 얼마나 늘리는지 살핀다.',
 '두 기준 중 어느 쪽이든 고를 수 있어야 한다면 손실률은 X에서 58.0%, Z에서 59.3%가 된다. 미리 한 기준을 고르는 통신과 뒤늦게 기준을 정하는 통신을 구분해 초당 성공 횟수를 비교한다.']):
 text(L,y,str(i+1).zfill(2),11.4,'B',teal)
 y=para(t,y,10.4,17.2,'K',ink,L+33,A-33)+5
y=caption(y,'[1] 보충자료 표 III의 첫 열부터 이미 두 융합이 성공한 경우만 센다. 이 표만으로는 전체 시도당 성공률이나 두 방식의 초당 성공 횟수를 비교할 수 없다. 위 절차는 편집부의 검증 제안이다.')
y=head(y+13,'두 번째 기획    /    '+a['plans'][1][0])
y=section(a['plans'][1][1],y)
y=head(y+13,'외부 공유용 브리프')
y=section(a['external'],y)
y=head(y+12,'다음 조사에서 확인할 내용')
for name,s in a['watch']:
 text(L,y,name,9.8,'B',teal)
 y=para(s,y,9.7,15,'K',ink,L+87,A-87)+4
end(6,y)
title(7,'조사와 감수   /   출처','논문과 확인한 판본')
y=para('한국시간 12월 18일에 Nature 계열 연구 목록 13개와 리뷰·해설 목록 5개를 확인했다. 연도별 목록을 함께 대조해 17–18일 연구 111편을 확인했다. APS에서는 직전 조사보다 PRL 15건, PRX Quantum 1건, PRB 26건이 늘었고 PRX는 같았다. PRB 114권 31–36호 누계는 291건이다.',135,9.65,15.4)
y=para('Artificial Intelligence Review 최신 50편은 직전 목록과 같았다. 11월 12일 양자 머신러닝 리뷰의 파일도 같았다. 표 15와 본문 사이의 수치 차이가 있어 성능 비교에는 쓰지 않았다. [1–5]의 온라인 공개일은 12월 17일이다.',y+4,9.65,15.4)
y+=10
links={1:'2611.21753v1',2:'2608.06647v1',4:'2606.12704v2',5:'2606.01763v1'}
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6)
 text(L,y+7,f'[{j}]',9.5,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+7,9.05,12.45,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+1,8.95,12.5,'K',teal,L+24,A-24-(99 if j in links else 0))
 if j in links:
  ver=links[j];text(R,y-12.5,ver,8.95,'B',teal,'right',url='https://arxiv.org/abs/'+ver)
 y+=6
y=head(y+9,'데이터와 코드    /    항목을 누르면 원자료가 열린다')
for x,t,url in [(L,'[1] 융합 이후의 기록','https://doi.org/10.5281/zenodo.24598869'),(L+126,'[2] 이론 계산','https://doi.org/10.5281/zenodo.25212168'),(L+234,'[3] 게이트 수 계산','https://github.com/Hannihilation/Adiabatic-Gate-Count'),(L+364,'[4] 구조 탐색 집계표','https://huggingface.co/datasets/ev-tlt/MACE_finetuning_supplementary/tree/8923f4fa19fde4f2bbcdbe9dea53181c4f70361f/rss-eval')]:
 text(x,y,t,9.5,'B',teal,url=url)
y=caption(y+20,'각 서지와 저자판 번호는 원문으로 연결된다. [5]의 아나타제 학습 구조 수는 저널판 1,150개, 저자판 1,170개로 달랐다. 편집부는 논문과 공개 자료의 수치를 대조했다. 실험과 모사를 재현하거나 별도의 인적 감수를 거치지는 않았다.')
end(7,y)
doc.save()
