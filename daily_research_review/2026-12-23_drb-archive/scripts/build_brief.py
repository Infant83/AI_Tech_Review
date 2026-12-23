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
os.environ['SOURCE_DATE_EPOCH'] = str(1798036800)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('중성원자의 손실 검출과 위상 보존, 93큐비트 최적화 실험의 판본 대조')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 23     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 판단    /    중성원자와 양자 회로의 판독',a['title'])
y=section(a['summary'][0],139)
y=section(a['summary'][1],y+8)
y=head(y+14,'세 실험이 읽어 낸 신호')
y=grid(y-3,[93,134,A-227],['실험','핵심 질문','측정과 해석'],a['comparison'],9.75)
y=caption(y+17,'[1, 3, 5]는 모두 12월 22일 온라인 공개됐다. 오늘 조사에서 새로 확인한 중성원자 두 편에 최적화 논문의 판본 대조를 더했다. 번호별 원문과 읽은 범위는 7쪽에 있다.')
y=head(y+15,'12월 23일 조사 범위')
y=para('Nature 계열 13개 저널의 22–23일자 연구 목록에서 94편 중 68편, 해설 목록 5종에서 3편 중 2편을 새로 확인했다. 공식 알림 두 건은 온라인 공개일과 대조했다. 호에 함께 실린 앞선 연구는 이번 신작에서 제외했다.',y,10,16.5)
y=para('직전 조회와 비교해 고정 호 목록에서 PRL 24편, PRB 28편, PRX와 PRX Quantum 각 1편이 늘었다. Artificial Intelligence Review 최근 50편 중 새 글은 AI 안전 문헌 지도 한 편이었다. 일부 목록의 반영 시차가 있어 다음 조회에서도 같은 날짜를 확인한다.',y+6,10,16.5)
y=box('우선 기획    같은 큐비트를 여러 차례 검사한 뒤 다음 게이트가 성공하는지 추적한다. 검사 중에 살아남은 원자만 셌을 때와 처음 준비한 원자를 모두 셌을 때 결론이 얼마나 달라질까?',y+10)
end(1,y)
title(2,'스트론튬    /    Tsai 등 [1]과 Chow 등 [2]','옆자리 원자에 물어본다')
y=section('원자에 빛을 비추면 튕겨 나온 광자가 검출기에 쌓인다. 광자가 많을수록 원자를 찾기는 쉽지만 원자도 그만큼 자주 반동을 받는다. 뜨거워진 원자는 다시 식혀야 하고, 심하면 빛으로 만든 덫에서 빠져나간다. 계산 도중에는 이 과정에 드는 시간과 교란이 모두 문제가 된다.',139)
y=section('2024년 Chow 연구진은 세슘 원자 두 개에 얽힘 게이트를 두 번 걸어 데이터 원자의 손실 여부를 이웃에 기록했다. [2, 그림 2] Tsai 연구진은 스트론튬 원자가 약속한 상태에 있을 때만 보조 원자가 밝아지도록 했다. 배열 전체에 촬영용 빛을 비춰도 신호를 내는 역할은 보조 원자가 맡는다.',y+8)
y=head(y+14,'같은 자리를 다시 확인할 때 바뀌는 원자')
y+=1;rect(L,y,A,130,blue,5)
text(L+16,y+21,'찬자리의 이상적 동작',9.7,'B',navy)
for i in range(4):
 x=L+162+94*i
 text(x,y+23,str(i+1)+'회',9.4,'B',slate,'center')
 dots(x,y+50,7,teal);dots(x,y+87,9,orange)
 line(x,y+59,x,y+76,slate,1)
 for n in range(6):
  f=math.pi*n/3
  line(x+12*math.cos(f),y+87+12*math.sin(f),x+16*math.cos(f),y+87+16*math.sin(f),orange,1.2)
 if i<3:arrow(x+11,y+50,x+81,y+50,teal)
 text(x,y+117,'새 보조 '+str(i+1),9.6,'B',navy,'center')
text(L+16,y+54,'같은 데이터 원자',10.3,'B',teal)
text(L+16,y+91,'빛을 내는 보조 원자',10.3,'B',orange)
y=caption(y+148,'편집부 개념도    [1] 그림 2a–d 및 보충자료 I. 가로 화살표는 시간 순서다. 데이터 원자가 없으면 보조 원자는 어둡다. 각 회차에 모은 신호를 같은 가중치로 더해 두 경우를 구별한다.')
y=head(y+15,'99%에 가까워진 것은 어떤 확률인가')
y=section('데이터 원자가 있다면 들뜬 시계 상태에 있도록 준비했다. 실험팀은 원자가 있는 경우를 맞히는 확률과 없는 경우를 맞히는 확률을 따로 구했다. 두 경우에 같은 비중을 두거나, 있을 확률을 90%로 가정했다. 두 기준 모두 한 번에 약 90%였던 판별 정확도가 최대 네 번의 신호를 모으자 99%에 가까워졌다.',y)
y=box('가열을 검사할 때에는 한 번만 읽었다. 진동 에너지를 양자 단위로 나타낸 평균 점유수는 읽기 전 0.002(−0.002, +0.005), 한 번 읽은 뒤 0.010(±0.007)이었다. 괄호는 1σ 불확도다. 네 번을 모두 거친 뒤의 온도는 이 측정으로 알 수 없다. [1, 그림 2e]',y+6)
y=section('별도 냉각 실험에서는 원자의 진동 에너지를 한 양자만큼 덜어 내도록 설계한 회로로 보조 원자의 전자 상태에 진동 정보를 넘겼다. 한 번 실행한 뒤 원하는 전자 상태와 진동 바닥상태를 함께 갖춘 비율이 높아졌다. 다만 평균 7.3 ± 0.2%는 다른 전자 상태에 남았다. [1, 그림 4b 및 보충 그림 S2]',y+9)
end(2,y)
title(3,'중첩의 보존    /    Tsai 등 [1]','위상은 원자의 진동에 맡긴다')
y=section('두 전자 상태에 각각 실린 파동이 나중에 합쳐질 때 얼마나 서로를 키우거나 지울지는 상대 위상에 달려 있다. 보조 원자가 두 상태를 구별해 버리면 그 간섭을 잃을 수 있다. 연구진은 데이터 원자가 어느 전자 상태에 있었든, 검사하는 동안에는 같은 상태에 있도록 만들었다.',139)
y=head(y+14,'두 성분을 다시 만날 수 있게 하는 경로')
rect(L,y,A,147,blue,5)
for i,(h,s1,s2) in enumerate([('처음','위 상태 · 진동 0','아래 상태 · 진동 0'),('빈자리 검사 중','위 상태 · 진동 0','위 상태 · 진동 1'),('정보를 되돌린 뒤','위 상태 · 진동 0','아래 상태 · 진동 0')]):
 x=L+14+174*i
 text(x+66,y+21,h,10,'B',navy,'center')
 for j,l in enumerate((s1,s2)):
  v=y+33+43*j;pill(x,v,132,l,teal if j==0 else navy,10)
  if i<2:arrow(x+137,v+16,x+168,v+16,slate)
text(L+A/2,y+132,'두 색은 한 원자에 함께 있는 중첩의 두 성분을 나타낸다.',9.8,'B',slate,'center')
y=caption(y+165,'편집부 개념도    [1] 그림 3a–b와 보충자료 I·III. 위와 아래는 두 전자 상태, 0과 1은 덫 안의 가장 낮은 두 진동 준위다. 화살표는 이상적인 상태 변환을 뜻한다.')
y=section('두 성분의 차이가 진동으로 옮겨 가면 보조 원자는 데이터 원자가 있기만 하면 밝아진다. 이때 얽힘 게이트는 한 번 쓴다. 두 성분을 같은 크기와 위상으로 섞어 준비한 실험에서, 찬자리와 빈자리의 비중을 같게 두고 판별한 정확도는 88%였다. [1, 그림 3c]',y+8)
y=head(y+14,'간섭을 확인한 마지막 펄스')
y=section('연구진은 보조 원자를 촬영한 뒤 진동에 저장한 두 성분을 전자 상태로 되돌렸다. 마지막 펄스의 위상을 바꾸자 특정 전자 상태가 나올 확률이 오르내렸다. 얽힘 게이트와 촬영을 뺀 대조 실험에도 이런 진동이 나타났다. 측정을 거쳐도 상대 위상 정보가 남아 있다는 뜻이다. [1, 그림 3d]',y)
y=box('정보를 옮기는 단계에도 손실이 있다. 보충자료 III에서 연구진은 진동을 한 단계 올리며 전자 상태를 바꾸는 전이의 충실도를 약 92%로 보고했다. 이 전이와 빈자리 판별, 임의의 큐비트 상태 복원은 각각 다른 시험이다.',y+6)
y=section('다음 질문은 이 중첩을 여러 번 검사해도 간섭무늬가 얼마나 선명한가다. 앞쪽의 반복 실험에서는 데이터 원자의 상태를 정해 뒀기 때문에 여기서 필요한 위상 정보를 시험할 수 없었다.',y+11)
end(3,y)
title(4,'루비듐    /    Šumarac 등 [3]과 Xu 등 [4]','20 μm 밖에서 들뜸을 읽다')
y=section('루비듐 원자 구름에 두 빛을 함께 쏘면 원래는 흡수되던 빛이 통과할 수 있다. 이때 빛은 원자들의 들뜸과 섞인 채 구름을 지나간다. 근처에 전자가 매우 높은 에너지 준위로 올라간 리드베리 원자가 있으면 이 과정이 달라진다. 통과한 광자 수에 이웃의 상태가 드러나는 이유다.',139)
y=section('Xu 연구진은 2021년 같은 원자 집단 안에서 리드베리 큐비트를 준비하고 읽었다. [4] 이번에는 검출을 맡은 구름을 따로 뒀다. 제어광의 세기와 두 집단의 거리는 신호의 크기뿐 아니라 들뜸이 검출기 쪽으로 옮겨 갈 가능성도 바꾼다. [3]',y+8)
y=head(y+13,'같은 원자 집단에 다시 준비한 상태')
y=grid(y-2,[117,128,106,A-351],['실험','한 번의 검출 시간','준비 횟수','준비와 검출을 합친 점수'],[
['단일 판독','30 μs','1회','47 ± 5%'],
['반복 판독','10 μs','20회','79 ± 4%']],9.7)
y=caption(y+17,'리뷰 재구성 1    [3] 그림 3a–c와 본문 V절. 원자 집단 간 거리 20 μm, 제어장의 라비 주파수 20 MHz. 오차는 저자 표기 47(5)%, 79(4)%를 풀어 썼다. 무작위 추측을 0%로 놓은 척도다.')
y=section('반복 실험의 검출 구간만 더하면 200 μs다. 매번 상태를 준비하는 시간은 여기에 더해야 한다. 이 점수는 준비와 검출을 함께 평가한다. 스트론튬의 88%는 원자가 있을 때와 없을 때를 반씩 섞으면 무작위로 골라도 평균 50%가 나오는 척도다. 두 숫자를 나란히 놓고 어느 장치가 더 정확한지 가릴 수는 없다.',y+10)
y=head(y+12,'검출기를 더 붙이면 어떻게 될까')
y=section('연구진은 검출기를 19 μm 거리에 여럿 놓아 보았다. 들뜸이 이웃으로 옮겨 갈 수 있는 조건에서 검출기 하나당 신호 대 잡음비는 떨어졌고, 모두 합쳐도 큰 차이가 없었다. [3, 그림 8 및 부록 K]',y)
y=box('부록 J의 99%를 넘는 단일 판독 전망에는 집광 효율 개선, 7–8 μm로 거리 단축, 들뜸 준위 변경과 준비 오차 감소와 검출기 네 개 등 여러 조건이 들어간다. 검출기만 늘려서는 전망을 뒷받침할 수 없다.',y+6)
end(4,y)
title(5,'판본 대조    /    Montañez-Barrera 등 [5]','93큐비트의 점수를 다시 계산하면')
y=section('가중 최대 절단(MaxCut) 문제에서는 그래프의 점들을 두 편으로 나눠 양쪽을 잇는 선의 가중치 합을 최대화한다. 한 번의 측정은 분할 하나를 준다. LR-QAOA는 층마다 회전각을 미리 정해 두므로, 장치별로 각도를 다시 학습하는 부담을 줄여 같은 과제를 비교할 수 있다.',139)
y=section('오늘 DQB에서 살핀 저자본의 56큐비트 실험과 별도로 출판본에는 이온 장치 Helios-1이 등장한다. 93개 꼭짓점이 모두 연결된 문제를 3층 회로로 풀었다. 점 두 개를 잇는 선은 93 × 92 ÷ 2 = 4,278개다. 층마다 각 선에 ZZ 연산을 하나씩 쓰면 논문의 12,834개와 맞는다.',y+8)
y=head(y+13,'완전 연결 그래프   /   Helios-1, 3층, 10회 측정')
y=grid(y-2,[143,94,102,A-339],['출처','근사비 r','유효 근사비','무작위 기준 표본 묶음'],[
['출판 본문 · 그림 4b','0.884','0.089','방법 절에 100개'],
['공개 노트북 출력','0.87473','0.04863','코드에 50개']],9.8)
y=caption(y+17,'리뷰 재구성 2    [5] 그림 4b 관련 본문과 식 11, 공개 저장소 판본 9990214의 FC-Figures.ipynb 네 번째 셀. 비율은 무차원이다. 아래 링크는 이 판본에 고정했다.')
y=section('근사비는 평균 가중치 합을 기준해의 값으로 나눈 수다. 공개 파일에서 10개 결과의 평균은 1,552.99이고 저장된 기준값은 1,775.4다. 논문은 이 문제의 기준해를 고전 최적화 도구 CPLEX로 구했다. 둘을 나누면 노트북의 0.87473이 나온다. 무작위 평균에 표준편차의 세 배를 더한 기준선은 노트북에서 0.86832다.',y+9)
y=section('유효 근사비는 기준선에서 최적값 1까지 남은 거리 중 장치가 얼마나 나아갔는지를 잰다. 반올림 전 값으로 (근사비 − 기준선) ÷ (1 − 기준선)을 계산하면 0.04863이다. 두 자료 모두 기준선은 넘었다. 강한 고전 최적화 기법과의 비용 비교는 별도로 필요하다.',y+6)
y=box('편집부 검산    무작위 표본 묶음 수만으로 근사비 자체의 차이는 설명되지 않는다. 공개 파일이 출판 수치에 쓰인 동일 실행인지 확인할 수 없어 두 결과를 구분했다.',y+6)
text(L,y+6,'저자 노트북   /   FC-Figures.ipynb',9.7,'B',teal,url='https://github.com/alejomonbar/LR-QAOA-QPU-Benchmarking/blob/9990214264bf52ff950f26f33d52dd012a66527f/examples/FC-Figures.ipynb')
text(L+263,y+6,'공개 집계 자료   /   93_FC.npy',9.7,'B',teal,url='https://github.com/alejomonbar/LR-QAOA-QPU-Benchmarking/blob/9990214264bf52ff950f26f33d52dd012a66527f/Data/quantinuum_helios_1/93_FC.npy')
end(5,y+14)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+' [1–3]',138)
y=head(y+13,'먼저 확인할 세 가지')
y=grid(y-3,[108,A-108],['글의 구성','확인할 근거와 독자가 할 수 있는 판단'],[
['빈자리의 비용','실제 원자 손실률을 정한 뒤, 빈자리를 놓친 경우와 멀쩡한 자리를 비었다고 한 경우를 따로 센다. [1] 그림 2의 두 신호 분포와 [2]의 세 가지 판독 결과를 대조한다.'],
['남은 정보','[1] 그림 3의 간섭 진폭을 같은 시간 동안 기다린 대조군과 견준다. 원자가 살아남은 경우의 대비와 처음 준비한 모든 원자를 기준으로 한 성공률을 함께 묻는다.'],
['다음 연산까지','[3] 그림 3에서 측정 대상과 재사용한 원자 집단을 구분한다. 상태 준비와 보조 원자 이동, 판독, 냉각을 포함한 시간과 다음 연산의 성공률을 같은 조건에서 조사한다.']],9.85)
y=head(y+19,'두 번째 기획    ·    '+a['plans'][1][0])
y=section(a['plans'][1][1]+' [5]',y)
y=head(y+12,'공유용 브리프')
y=box(a['share'],y-4)
y=head(y+12,'다음 조사')
for label,body in a['watch']:
 text(L,y,label,9.6,'B',teal)
 y=para(body,y,9.6,15.5,'K',ink,L+82,A-82)+7
end(6,y)
title(7,'참고문헌    /    2026년 12월 23일 기준','원논문과 검증 범위')
y=para('각 서지를 누르면 원문으로 연결된다. 편집부는 실험 조건과 판본을 대조하고 5쪽에 표시한 산술을 검산했다. 원자 실험의 개별 측정 자료는 저자에게 요청해야 한다. 저자 코드를 실행하거나 실험을 재현하지 않았다.',136,10.2,16.5)+12
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.25,13.4,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+2,9.2,13.9,'K',teal,L+24,A-24)+11
y=head(y+8,'공개 판본과 그림 출처')
for x,t,url in [(L,'[1] 저자본 v1','https://arxiv.org/abs/2603.21643v1'),(L+121,'[1] 보충자료','https://journals.aps.org/prl/supplemental/10.1103/8ncv-2mcx/SM.pdf'),(L+246,'[3] 저자본 v1','https://arxiv.org/abs/2601.06345v1'),(L+370,'[5] 저자본 v2','https://arxiv.org/abs/2502.06471v2')]:
 text(x,y,t,9.5,'B',teal,url=url)
y=caption(y+22,'[1, 3]의 출판 논문은 CC BY 4.0으로 공개됐다. 모든 표와 개념도는 편집부가 보고된 관계와 수치로 새로 그렸다. 원 그림이나 실험 곡선은 복제하지 않았다.')
y=box('Artificial Intelligence Review [6]는 논문을 분류하는 기준으로 참고했다. 양자 회로를 고전 컴퓨터에서 모사한 연구와 실제 장치에서 측정한 연구를 구분해 비교했다.',y+6)
end(7,y)
doc.save()
