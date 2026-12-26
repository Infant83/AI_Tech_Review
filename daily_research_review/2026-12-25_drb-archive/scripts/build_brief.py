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
os.environ['SOURCE_DATE_EPOCH'] = str(1798209600)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('양자 메트로폴리스의 약측정과 혼합 시간, 주기계 전자구조 계산의 수렴')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 25     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    양자 열상태와 전자구조',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+9,'이번에 읽은 두 논문과 비교 기준')
y=grid(y-3,[100,142,A-242],['연구','핵심 질문','방법과 결과'],a['comparison'],9.7)
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+14)
y=caption(y+4,'조사일 2026년 12월 25일   /   APS의 24일 온라인 공개 논문 두 편을 새로 골랐다. [2, 3]은 선행 연구다. Nature 계열과 Artificial Intelligence Review의 최신 목록은 접속 장애로 일부 기간을 확인하지 못했다.')
end(1,y)
title(2,'01    /    양자 메트로폴리스    ·    Jiang과 Irani [1]','첫 번째 0은 거절이 아니다')
y=section('온도가 정해진 자석이 평균적으로 얼마나 자화되는지 알려면 가장 낮은 에너지 상태만 계산해서는 부족하다. 열에 들뜬 상태도 그 온도에서 나타나는 비중만큼 반영해야 한다. 이 비중을 담은 양자 상태를 깁스 상태라고 한다.',139)
y=section('메트로폴리스 방법은 무작위로 스핀을 뒤집어 보고, 에너지가 올라가는 변화도 가끔 받아들인다. 고전적인 규칙에서 에너지 증가량이 ΔE이면 수락 확률은 exp(−βΔE)다. β는 역온도이며, 에너지가 내려가거나 같으면 항상 받아들인다. 양자 버전에서는 이 규칙을 바탕으로 최대 두 번 판정한다.',y+8)
y=head(y+16,'보조 큐비트 하나로 세 가지 경로를 만든다')
y=para('회로 U는 에너지 추정, 이동 제안, 새 에너지 추정을 이 순서로 수행한다. 판정 회전 W는 두 추정값 묶음의 중앙값에서 계산한 고전 수락률 f를 쓴다. 각 추정값 쌍이 주어졌을 때 첫 판정이 1일 확률은 τ²f다. τ가 작으면 에너지 차이가 달라도 대부분 0이 나온다. 이 결과로 얻는 정보가 적은 만큼 상태도 덜 흔들린다.',y)
y+=10
rect(L,y,A,149,blue,5)
pill(L+12,y+54,99,'U 다음 W',navy)
pill(L+155,y+54,105,'첫 측정',teal)
arrow(L+113,y+70,L+151,y+70,navy)
pill(R-137,y+10,123,'1    수락',teal)
pill(R-137,y+58,123,'01    대체 수락',teal)
pill(R-137,y+106,123,'00    거절 후 U†',orange)
line(L+261,y+71,L+275,y+71,navy,1.5)
line(L+275,y+27,L+275,y+104,navy,1.5)
arrow(L+275,y+27,R-140,y+27,navy)
text(L+303,y+20,'1',10,'B',navy)
text(L+282,y+88,'0',10,'B',navy)
rect(L+187,y+95,135,31,white,4)
text(L+254,y+115,'W† 뒤 두 번째 측정',10,'B',navy,'center')
line(L+322,y+110,L+344,y+110,navy,1.5)
line(L+344,y+75,L+344,y+123,navy,1.5)
arrow(L+344,y+75,R-140,y+75,navy)
arrow(L+344,y+123,R-140,y+123,navy)
y=caption(y+166,'그림 1  /  편집부 개념도. [1] 출판본 그림 1과 부록 B 알고리즘 1의 판정 순서만 그렸다. †는 해당 연산의 역연산, 01과 00은 시간순 측정값이다. 가지의 길이는 확률에 비례하지 않는다.')
y=section('첫 측정이 0이면 W만 되돌리고 다시 읽는다. 이때 1이 나오는 경로가 전체 상태 변화에 기여하는 항은 첫 수락 경로와 τ² 차수에서 같고, 차이는 τ⁴ 차수에서 나타난다. 그래서 이 경로를 수락으로 처리해도 근사 오차를 계산할 수 있다. [1, 식 (7)–(9)]',y+9)
y=box('00에서 U를 되감아도 매번 측정 전 상태로 정확히 돌아간다는 보장은 없다. 논문이 오차를 제한한 대상은 세 경로의 확률을 모두 반영해 여러 번 갱신한 상태다.',y+5)
end(2,y)
title(3,'02    /    정확도와 비용    ·    이론 분석 [1, 2, 7]','측정을 약하게 하면 걸음이 작아진다')
y=section('Temme 연구진이 2011년에 제안한 방식은 거절 후 두 종류의 측정을 번갈아 가며 출발 상태를 다시 찾았다. 에너지 추정의 오차를 줄이면서도 에너지 눈금을 옮겼을 때 오차 분포의 모양이 그대로라는 가정이 분석에 쓰였다. [2]',139)
y=section('Chen 연구진은 이 조건들을 동시에 요구하는 특정 연속적인 제자리 위상 추정 회로가 존재할 수 없음을 보였다. 모든 복원 방식에 적용되는 결론은 아니다. Jiang과 Irani는 홀수 번의 추정에서 중앙값을 취하면서 오차 분포의 이동 불변성을 가정하지 않았다. [1, 7]',y+7)
y=head(y+15,'같은 혼합 시간에 맞춰 반복하면')
y=para('혼합 시간은 어떤 상태에서 출발해도 목표 오차 안에서 정상상태에 가까워지기까지 유효 동역학에 걸리는 시간이다. 한 번의 갱신에서 앞서는 변화량은 τ²에 비례한다. 논문은 반복 수 K를 혼합 시간에 맞춰 K = 혼합 시간 / τ²로 잡았다.',y)
y+=8
rect(L,y,A,141,blue,5)
text(L+14,y+20,'매개변수',9.7,'B',navy)
text(L+110,y+20,'상대 반복 수 K / K₀   (배)',9.7,'B',navy)
for j in range(5):
 x=L+110+78*j;line(x,y+31,x,y+110,gray,.9)
 text(x,y+126,str(j),9.8,'B',slate,'center')
for j,(name,factor) in enumerate([('τ₀',1),('τ₀ / 2',4)]):
 v=y+40+39*j
 text(L+17,v+16,name,11,'B',navy)
 rect(L+110,v,78*factor,22,teal if not j else navy,2)
 text(L+119+78*factor,v+16,str(factor)+'배',10.5,'B',navy)
y=caption(y+157,'그림 2  /  리뷰 재구성. [1] 정리 2와 부록 식 (C7)에서 기준 τ₀의 반복 수를 K₀로 놓고 정수로 올리기 전에 계산했다. 같은 해밀토니안과 온도에서 위상 추정 정밀도, 제안 분포, 혼합의 허용 오차를 고정했다.')
y=section('τ를 절반으로 줄이면 첫 수락 확률은 같은 에너지 쌍에서 4분의 1이 된다. 총수락률에는 두 번째 판정도 들어간다. 한편 같은 혼합 시간까지 누적되는 이산화 오차의 상한 중 τ²에 비례하는 부분은 4분의 1로 작아진다. 에너지 추정이 남기는 오차까지 이 비율로 줄지는 않는다.',y+11)
y=box('반복 수를 실제 실행 시간으로 바꾸려면 단계마다 에너지를 얼마나 정밀하게 구하는지 알아야 한다. 추정에 쓰는 비트 수나 반복 수를 바꾸면 혼합 시간 자체도 달라질 수 있다. [1, 부록 C]',y+6,orange)
end(3,y)
title(4,'03    /    혼합 속도    ·    출판본 부록 J [1]','다섯 스핀에서 계산한 간격의 의미')
y=section('스핀의 에너지가 서로 비슷하면, 측정 정밀도가 조금 모자라는 것만으로도 두 상태를 구별하기 어렵다. 이때 열평형으로 다가가는 속도까지 급격히 느려질까? 저자들은 속도를 가늠할 수 있는 보조 생성자의 스펙트럼 간격을 계산했다.',139)
y=section('생성자는 상태가 시간에 따라 어떻게 달라지는지를 정한다. 정상상태에 대응하는 값은 0이다. 거기서 가장 느리게 사라지는 변화에 해당하는 값까지의 간격이 작으면 그 변화가 오래 남는다. 여기서는 열평형의 상세균형 조건을 만족하도록 구성한 보조 생성자 L(KMS)를 본다.',y+7)
y=head(y+12,'정밀도를 달리하며 비교한 두 모형')
y=grid(y-3,[120,191,A-311],['출판본 그림','스핀 사이 상호작용','계산한 간격의 범위'],[
['그림 3(a)','세 축의 결합 세기가 같은 1차원 하이젠베르크 사슬','시험한 모든 점에서 0.53 초과'],
['그림 3(b)','축별 세기가 다르고 위치에 따라 자기장이 다른 사슬','시험한 모든 점에서 0.66 초과']],10.1)
y=caption(y+19,'표 1  /  리뷰 재구성. 저자들이 그림 3(a, b) 본문에 제시한 경계값이다. 두 값은 각각의 정확한 최솟값이 아니므로 두 모형의 간격 차이를 0.13으로 읽을 수 없다.')
y=para('두 경우 모두 스핀 수는 5, 역온도 β는 1이다. 에너지 스펙트럼이 [0.03, 0.93] 안에 들어가도록 조정했다. 한 자리의 파울리 X, Y, Z 중 하나를 모든 자리와 축에 걸쳐 균등하게 뽑았다. 에너지 추정 횟수 g는 5, 7, 9, 31이고 비트 수 r은 4부터 12까지다.',y+8)
y=head(y+14,'무엇을 더 확인해야 할까')
y=section('이 범위에서 r을 늘려도 간격이 한 방향으로만 변하지는 않았다. 중요한 다음 비교는 같은 온도와 정확도에서 스핀 수를 키웠을 때다. 그때도 간격이 유지되는지, 실제 갱신을 기술하는 생성자 L과의 차이가 얼마나 되는지를 함께 봐야 한다.',y)
y=box('고전 컴퓨터로 보조 생성자를 정확 대각화한 결과다. 자석의 바닥상태와 들뜬상태 사이의 에너지 갭이나 실제 양자 프로세서에서 측정한 초당 처리량을 뜻하지 않는다.',y+5,orange)
end(4,y)
title(5,'04    /    주기계 전자구조    ·    Luo 등 [4–6]','에너지가 더 낮아도 멈추지 못한 계산')
y=section('결합이 끊어지거나 여러 전자 배치의 에너지가 비슷해지면, 어느 궤도에 전자가 얼마나 들어 있는지가 중요해진다. 축소 밀도행렬 범함수 이론은 한 입자 밀도행렬의 고유벡터인 자연 궤도와 그 고윳값인 점유수를 함께 최적화한다. 점유수는 0과 1 사이의 분수도 될 수 있다.',139)
y=section('Luo 연구진은 이 방법을 주기계 평면파 코드로 구현했다. 점유수의 범위와 전자 수를 지키는 두 방법을 비교했다. SPG는 갱신한 점유수를 허용 범위로 다시 투영한다. 이 연구의 1차 EBI는 다른 변수로부터 제약을 충족하는 점유수를 만든다. 점유수가 0이나 1에 가까워지면 변수를 바꿔도 점유수의 변화가 작아져 계산이 정체될 수 있다.',y+8)
y=head(y+14,'나트륨에서 50회 뒤의 총에너지')
y=grid(y-3,[132,168,A-300],['점유수 갱신','총에너지 (Ry)','수렴 기준 충족 여부'],[
['SPG','−84.61019266','미충족'],['1차 EBI','−84.59587115','미충족']],10.5)
y=caption(y+19,'표 2  /  리뷰 재구성. [4] 저자본 v1 표 4의 Na 행과 각주. 거듭제곱 범함수 [5]의 지수 α = 0.65, 평면파 절단 에너지 70 Ry, 2 × 2 × 2 k점 격자에서 궤도 갱신 방식은 같다. Ry는 리드베리 에너지 단위다.')
y=box('편집부 산술 대조   /   두 결과의 차이는 0.01432151 Ry다. 연구진의 종료 기준은 같은 방법 안에서 연속한 두 반복의 에너지 차이가 10⁻⁸ Ry보다 작은지다. 표의 두 행을 빼서는 그 기준을 검사할 수 없다.',y+6)
y=para('나트륨에서 초기값만 바꾸어 본 추가 시험도 있다. 궤도는 고정하고 페르미 준위 근처의 점유수를 흔들었다. SPG는 약 70번의 내부 반복 안에 같은 에너지로 돌아왔고, EBI는 500번 뒤에도 초기값에 따라 다른 에너지에 머물렀다. 앞 표의 외부 반복과는 세는 단위가 다르다. [4, IV.1절]',y+6)
y=section('분자를 대상으로 한 Yao 연구진의 비교에서는 1차 경사하강과 EBI의 조합이 좋은 결과를 냈다. 이번 나트륨 사례로 최적화 방법의 보편적인 순위를 매기기는 어렵다. [6]',y+8)
y=section('양자 계산의 비교값을 만들 때도 이 구분이 필요하다. 고전 계산이 멈춘 이유를 먼저 확인하고 같은 물리량을 비교해야 한다. 여기서 두 계산은 모두 고전 계산이며, 출판 초록에 추가된 NiO에 저자본의 나트륨 결과를 적용할 근거는 없다.',y+7)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139)
y=head(y+9,'스핀 하나를 따라가는 세 장면')
y=grid(y-4,[126,A-126],['장면','확인할 근거'],[
['1    거절의 비용','한 번의 스핀 반전을 예로 들어 Temme의 반복 복원과 두 번째 수락을 비교한다. [2] 저자본 그림 3과 [1] 알고리즘 1에서 실제로 읽는 큐비트를 표시한다.'],
['2    근사 오차','[1] 식 (7)–(9)에서 두 수락 경로가 공통으로 남기는 항과 사라지지 않는 오차를 나눈다. [7] 부록 H에서 이동 불변성의 가정을 대조한다.'],
['3    전체 비용','8월에 검토한 열저장고 방식 [3]과 같은 계·온도·목표 오차가 가능한지 본다. 제어된 시간 진화, 보조 큐비트, 초기화와 혼합에 드는 비용을 따로 센다.']],9.75)
y=head(y+26,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 대상으로 한다. '+a['plans'][1][2]+' [4]의 표 2와 4에서 범함수를 바꿔도 같은 결론이 남는지 확인한다.',y)
y=head(y+15,'외부 공유용 문안')
y=box(a['share'],y-8)
y=head(y+11,'다음 조사에서 확인할 점')
for name,desc in a['watch']:
 text(L,y,name,9.75,'B',teal)
 y=para(desc,y,9.8,15.6,'K',ink,L+74,A-74)+5
end(6,y)
title(7,'참고문헌    /    2026년 12월 25일 기준','원논문과 검증 범위')
y=para('12월 24일과 25일을 겹쳐 PRL, PRB, PRX, PRX Quantum의 최신 목록과 고정호를 대조했다. Nature 계열, Nature Communications와 Artificial Intelligence Review는 23일부터의 목록을 모두 확인하지 못했다. 이번 조사에서 추가로 검증한 관련 AI 리뷰는 없다. [6]은 서지 기록으로 연결한다.',136,10.2,16.5)+12
def source(j):
 return {1:'https://journals.aps.org/prxquantum/abstract/'+refs[0][-1],2:'https://arxiv.org/html/0911.3635v2',3:'https://journals.aps.org/prx/abstract/'+refs[2][-1],4:'https://journals.aps.org/prb/abstract/'+refs[3][-1],5:'https://journals.aps.org/prb/abstract/'+refs[4][-1],6:'https://api.crossref.org/works/10.1021/acs.jpca.2c02345',7:'https://arxiv.org/html/2303.18224v2'}[j]
for j,(authors,name,jr,identifier) in enumerate(refs,1):

 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=source(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.25,13.2,'K',navy,L+24,A-24,url=source(j))
 y=para(a['reading'][j-1],y+1,9.2,13.6,'K',teal,L+24,A-24)+8
y=head(y+7,'판본과 그림 출처')
for i,(j,edition) in enumerate([(1,'2406.16023v1'),(2,'0911.3635v2'),(4,'2607.27679v1'),(7,'2303.18224v2')]):
 text(L+i*127,y,'['+str(j)+'] '+edition,9.5,'B',teal,url='https://arxiv.org/html/'+edition)
y=caption(y+22,'편집부가 논문의 관계와 공개 수치로 도식과 표를 새로 만들었다. [1] 부록 J의 수치는 출판본, [4]의 수치는 위 저자본 기준이다. 원 패널이나 곡선을 옮기지 않았다. 결과를 독립적으로 재현하지 않았다.')
y=box('열상태를 만드는 절차를 비교한 [1–3]과 바닥상태 에너지를 최소화한 [4]의 목적은 다르다. 이번 비교는 각 방법의 종료 조건과 그 근거에 초점을 두었다.',y+5)
end(7,y)
doc.save()
