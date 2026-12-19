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
os.environ['SOURCE_DATE_EPOCH'] = str(1797691200)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('레늄 트랜스몬의 에너지 손실과 전자구조 및 양자 모형')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 19     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 판단    /    초전도 회로 · 전자구조 · 양자 시뮬레이션',a['title'])
y=section(a['summary'][0],139)
y=section(a['summary'][1],y+9)
y=head(y+21,'네 연구에서 서로 다른 물리량을 비교하는 법')
y=grid(y-5,[100,140,A-240],['대상','연구 질문','근거와 적용 범위'],a['comparison'],9.8)
y=head(y+32,'12월 19일 조사 범위')
y=para('12월 18–19일자로 표시된 Nature 계열 연구 101편과 해설·리뷰 4편의 목록을 대조했다. 연구 49편을 새로 확인했다. Nature Communications는 연도별 목록으로 14편을 보완했으나 일부 페이지가 겹쳤다.',y,10,16.4)
y=para('전날 이후 APS 고정호에 추가된 18일자 논문은 PRL 3편, PRB 4편, PRX Quantum 1편이었다. PRX 같은 호에는 추가가 없었다. 별도로 확인한 Artificial Intelligence Review 최신 50편은 전날과 같았다. 선정한 네 편의 온라인 공개일은 모두 12월 18일이다.',y+6,10,16.4)
y=caption(y+12,'목록 대조 범위와 논문별로 읽은 범위는 다르다. 7쪽의 서지와 저자판 번호를 누르면 해당 자료가 열린다.')
end(1,y)
title(2,'측정    /    사파이어 위의 초전도 회로','407 μs는 어느 큐비트의 수명일까')
y=section('초전도 회로에 마이크로파를 가해 큐비트를 들뜨게 한 뒤 기다린다. 대기 시간을 바꿔 가며 들뜬 상태로 남은 비율을 측정하면 그 비율이 처음의 약 37%로 줄어드는 시간 T₁을 구할 수 있다. 같은 소자에서도 이 값은 하루 사이에 달라진다. [1]',139)
y=section('Yanhao Wang과 동료들은 사파이어 위에 900 °C에서 레늄 박막을 입혀 전극을 만들었다. 두 전극 사이에는 알루미늄과 얇은 절연막으로 만든 조지프슨 접합을 놓았다. 연구진은 20 mK에서 이 트랜스몬 다섯 개를 측정했다.',y+6)
y=head(y+20,'소자별 이완 시간    /    점은 평균, 가로선은 시간 표준편차')
top=y+18
x0=L+130;x1=R-96
def scale(v):return x0+(x1-x0)*v/500
for num in range(0,501,100):
 x=scale(num);line(x,top-8,x,top+139,gray,.65);text(x,top+154,str(num),9,'K',slate,'center')
text(L,top-15,'소자       주파수',9,'B',slate)
text(R,top-15,'T₁ (μs)',9,'B',teal,'right')
for i,(freq,m,e) in enumerate([('5.00',297,22),('5.45',277,18),('5.48',201,17),('5.26',206,39),('5.06',407,34)]):
 c=orange if i==4 else teal;ty=top+9+28*i
 text(L,ty+3,str(i+1)+'번',10,'B',c);text(L+38,ty+3,freq+' GHz',10,'K',ink)
 line(scale(m-e),ty,scale(m+e),ty,c,1.7)
 for v in (m-e,m+e):line(scale(v),ty-4,scale(v),ty+4,c,1.2)
 dots(scale(m),ty,4.1,c);text(R,ty+3,f'{m} ± {e}',10.4,'B',c,'right')
text((x0+x1)/2,top+171,'에너지 이완 시간 T₁ (μs)',9.5,'B',slate,'center')
y=caption(top+192,'리뷰 재구성  |  [1] 출판판 표 I와 그림 1. 소자별 약 24시간의 변동 폭을 그렸다. 측정 한 번의 곡선 맞춤 오차와는 다르다. 4번은 저자판의 205 ± 40 μs에서 출판판의 206 ± 39 μs로 바뀌었다.')
y=head(y+21,'다섯 개를 평균하면 두 가지 답이 나온다')
y=section('표에 적힌 다섯 평균을 그대로 더해 나누면 277.6 μs다. 주파수가 조금씩 다르므로 연구진은 한 주기 동안 에너지를 얼마나 잘 유지하는지를 나타내는 내부 품질 계수 Q = 2πfT₁으로 바꿔 비교했다. 이 계수의 소자 간 평균은 910만이고 표준편차는 250만이다.',y)
y=box('논문의 289 ± 80 μs는 각 소자의 품질 계수를 5 GHz 기준으로 환산한 값의 평균과 소자 간 표준편차다. 위 그림에서 5번의 407 ± 34 μs는 한 소자 안에서 시간에 따라 달라진 값이다.',y+5)
end(2,y)
title(3,'손실의 위치    /    전기장과 재료','넓은 전극과 가느다란 선이 잃는 에너지')
y=section('레늄은 공기에 노출돼도 산화막이 잘 자라지 않는다. 연구진이 전자현미경으로 관찰한 박막에도 뚜렷한 산화층은 없었다. 다만 광전자 분광에서 레늄이 산소와 결합한 듯한 신호가 검출됐다. 산소가 전혀 없는 표면으로 간주할 수는 없다. [1, 그림 4]',139)
y=section('연구진은 전기장이 집중되는 위치가 다른 여러 공진 모드의 손실을 측정했다. 각 영역에 저장되는 에너지의 비율인 참여율 p를 전자기장 계산으로 구하고, 모드별 차이에서 표면 손실 계수 Γ를 추정했다. 한 영역의 표면이 전체 손실에 기여하는 크기는 두 수의 곱이다.',y+5)
y=head(y+19,'트랜스몬의 전체 에너지 손실에서 차지하는 비율')
t=y+5
for n,(label,v,c) in enumerate([('알루미늄 쪽 표면',38,orange),('레늄 쪽 표면',36,teal),('사파이어 내부',23,navy),('두 금속의 접촉면',2,slate)]):
 yt=t+26*n;text(L,yt+6,label,10,'B',ink);rect(L+118,yt-5,321,13,blue,2);rect(L+118,yt-5,321*v/40,13,c,2);text(R,yt+6,str(v)+'%',11,'B',c,'right')
for v in range(0,41,10):
 x=L+118+321*v/40;text(x,t+106,str(v)+'%',8.9,'K',slate,'center')
y=caption(t+127,'리뷰 재구성  |  [1] 표 II와 그림 3(c)의 모형 추정치. 막대는 전체 손실에 대한 비율이다. 패키지 관련 세 항목은 각각 1% 미만이어서 생략했다. 표의 반올림 비율을 그대로 사용했다.')
y=head(y+16,'면적이 작아도 전기장이 강하다')
y=grid(y-4,[110,130,131,A-371],['영역','참여율 p','손실 계수 Γ','곱 p × Γ'],[['레늄','1.088 × 10⁻⁴','3.6 × 10⁻⁴','3.92 × 10⁻⁸'],['알루미늄','4.78 × 10⁻⁵','8.7 × 10⁻⁴','4.16 × 10⁻⁸']])
y=caption(y+16,'편집부 검산  |  [1] 표 VI의 금속–공기·금속–기판·기판–공기 참여율을 영역별로 더하고 표 II의 계수 중심값을 곱했다. 세 열은 모두 무차원이다. 알루미늄 계수는 [2]의 보정값을 썼다.')
y=section('접합 주변에 전기장이 집중돼 알루미늄 영역의 참여율은 레늄 쪽의 44%에 이른다. 여기에 두 배가 넘는 손실 계수를 곱하니 두 영역의 기여가 비슷해졌다. 이 추정으로는 38%와 36%의 순위보다 두 영역이 모두 중요하다는 해석이 타당하다.',y+8)
y=box('표면 손실 계수는 레늄 (3.6 ± 0.6) × 10⁻⁴, 탄탈럼 (3.4 ± 1.2) × 10⁻⁴였다. 연구진은 앞선 탄탈럼 측정값을 레늄과 같은 계산 기준에 맞췄다. 세 계면을 묶은 값이므로 산화막 하나의 효과를 분리하기 어렵다. [1, 표 III]',y+4)
end(3,y)
title(4,'전자구조    /    고전 계산과 기계학습','물 15개로 검증한 오차, 500개로 따져 본 비용')
y=section('포도당 주위의 물 분자마다 전자들의 운동이 서로 영향을 준다. 물 분자를 늘릴 때마다 전체 전자의 상관관계를 같은 정밀도로 다시 계산하는 데는 큰 비용이 든다. Jessica A. Martinez B와 동료들은 물 한 분자에서 전자 두 개의 관계를 요약한 정보를 재사용했다. [4]',139)
y=section('두 전자 축약 밀도행렬(2-RDM)을 알면 전자 한 개 또는 두 개에 작용하는 연산자의 기댓값을 구할 수 있다. 연구진은 물 분자에 필요한 상관 정보를 기계학습으로 예측하고, 분자를 합쳤을 때 더 생기는 효과를 따로 계산했다. 이렇게 조각별 정보를 합치는 방법을 MB-RDM이라 부른다.',y+6)
y=head(y+19,'포도당 1개와 물 15개    /    분자당 전자에너지 차이')
y=grid(y-5,[142,105,106,A-353],['기저함수 집합','HF','MP2','MB-RDM'],[['6-31G*','195','7','1.41'],['6-31+G*','199.48','6.72','3.21']],10.5)
y=caption(y+17,'리뷰 재구성  |  [4] 그림 7(a)와 본문, 보충그림 22의 수치. 단위는 kcal/mol이다. 같은 기저에서 전체 계의 결합 클러스터 계산(CCSD)을 기준으로 전자에너지 차이의 크기를 16개 조각으로 나눴다. 화학 반응 에너지의 오차와는 구별된다.')
y=section('평균장 방법인 하트리–폭(HF)에 전자 상관을 섭동으로 보정한 MP2보다 MB-RDM이 두 비교에서 모두 기준값에 가까웠다. 다만 멀리 퍼진 전자 분포를 표현할 함수를 더하면 MB-RDM의 차이도 1.41에서 3.21로 늘었다.',y+8)
y=head(y+18,'포도당 1개와 물 500개    /    세 범위로 나눈 계산')
t=y-3
for i,(w,label,notes,c) in enumerate([(132,'포도당','단독 CCSD',navy),(163,'안쪽 물 15개','분자 간 효과에 MP2',teal),(192,'바깥 물 485개','물 한 분자씩 상관 항 반영',slate)]):
 x=L+[0,143,317][i];pill(x,t,w,label,c);text(x+w/2,t+51,notes,9.5,'B',ink,'center')
y=caption(t+74,'편집부 개념도  |  [4] 식 15–16과 그림 8(a–c). 칸의 폭은 분자 수와 무관하다. 모든 물 분자의 단분자 상관 정보는 기계학습이 공급한다. 전체 계의 평균장 계산은 그대로 남는다.')
y=box('물 500개에서는 전체 계의 HF 계산이 비용을 주도했다. 전체 MP2와 CCSD의 비교 비용은 추정치다. 이 규모에서 CCSD 대비 오차를 직접 확인하거나 양자 프로세서로 시간을 단축한 결과는 없다.',y+6)
end(4,y)
title(5,'양자 시뮬레이션    /    두 가지 이론 예측','경계의 상태는 몇 칸에 걸쳐 퍼질까')
y=section('사슬을 따라 강한 결합과 약한 결합이 번갈아 이어진다. 중간에서 둘의 순서가 뒤집히면 경계에 에너지가 0인 상태, 곧 영모드가 생길 수 있다. Gilles Parez와 동료들은 결합이 여러 칸에 걸쳐 천천히 바뀔 때 이 상태의 크기를 구했다. [5]',139)
y=section('두 자리씩 묶은 단위세포 N개에 끝자리 하나를 더한 열린 사슬을 생각하자. 같은 세포 안에서 입자가 옮겨 가는 진폭이 v, 이웃 세포로 가는 진폭이 w라면 영모드의 진폭 크기는 한 칸마다 v/w배가 된다. v가 더 큰 쪽에서 커지다가 w가 더 큰 쪽에서 줄어든다.',y+5)
y=head(y+15,'세포 수를 네 배로 늘릴 때 영모드 길이의 변화')
y=grid(y-5,[184,163,A-347],['경계 부근 v − w의 변화','길이의 증가 법칙','4N과 N의 길이 비'],[['위치에 대해 1차','N의 1/2제곱','2.00배'],['3차','N의 3/4제곱','2.83배'],['5차','N의 5/6제곱','3.17배']])
y=caption(y+16,'편집부 계산  |  [5] 저자판 v2 식 2·18. 상대 위치 n/N에 따른 결합 분포를 고정했다. 첫 비영 도함수 차수가 q일 때 4의 q/(q+1)제곱을 구했다. 세포 단위 진폭의 특성 길이에 대한 큰 N의 예측이다. 경계를 고정하고 사슬 양끝만 늘리면 적용할 수 없다.')
y=head(y+16,'사다리에서 상태를 옮길 때는 구동 경로가 중요하다')
y=section('Zhi-Han Zhang과 동료들은 두 줄의 사슬이 연결된 다른 모형에서 임계점을 두 번 지나 출발 조건으로 돌아왔다. 매번 구동에 들이는 시간을 바꾸고 영모드 사이의 최종 전이 확률과 내부의 들뜸 밀도가 진동하는 간격을 비교했다. [6] 이때의 관측량은 원자 실험에서 측정한 구름의 폭과 다르다. [7]',y)
y=grid(y,[106,142,138,A-386],['구동 경로','내부 들뜸 간격','영모드 전이 간격','간격의 비'],[['1번','0.7855','1.5700','약 2'],['3번','1.5667','1.5667','약 1']])
y=caption(y+15,'리뷰 재구성  |  [6] 저자판 그림 2와 [8] 공개 자료 v2의 그림 2 수치 열. 구동 시간 매개변수 τQ의 간격 0.05에서 양옆보다 큰 점들의 평균 간격을 계산했다. 자료의 모형 단위이며, 두 판의 계 크기는 같다고 가정하지 않았다. 2번은 영모드의 진동이 약해 비를 제시하지 않았다.')
y=para('원자 실험에서는 준비한 위상에 따라 1.7 ms 뒤 구름이 좁게 남거나 둘로 갈라졌다. [7, 그림 5] 상태를 준비하는 조건부터 맞춰야 폭을 비교할 수 있다. 이 실험이 위의 길이 법칙이나 전이 확률을 검증한 것은 아니다.',y+6,10,16.4)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1],140)
y=head(y+15,'한 소자의 14시간에서 출발한다')
y=section('Chenlu Wang 등의 탄탈럼 칩 Ta-4에서 Q3의 T₁은 14시간 평균 401 μs, 가장 길 때 503 μs였다. [3] 레늄 소자의 407 μs와 비교할 때는 최고치와 평균부터 구별해야 한다. 주파수와 공정도 달라 금속의 우열을 가리기 어렵다.',y)
y=head(y+14,'접합에서 멀어질수록 전기장은 어떻게 달라질까')
y=section('탄탈럼과 레늄 소자에서 접합 부근의 손실을 어떻게 계산했는지 비교한다. [1, 2] 두 계산이 알루미늄 손실 계수를 공유하므로 추정치의 유사성을 독립 검증으로 볼 수 없다.',y)
y=box('확인할 근거  |  전극과 기판 처리를 고정하고 접합 근처 배선 폭을 달리한 소자군에서 전기장 계산과 실측 T₁ 분포를 대조한다. 주파수와 접합 특성도 함께 기록해야 한다. 전극 금속만 바꾼 대조군에서는 같은 계산 기준과 같은 시간 통계를 적용한다.',y+3)
y=head(y+14,'함께 검토할 두 주제')
for j in (1,2):
 t,s=a['plans'][j];y=para(t,y,10.7,17.5,'B',navy);y=para(s,y+2,10,16)+9
y=head(y+12,'외부 공유용 문안')
y=para(a['external'],y,10.4,17)
y=head(y+15,'다음 조사에서 확인할 사항')
for t,s in a['watch']:
 text(L,y,t,9.5,'B',teal);y=para(s,y,9.5,14.2,'K',ink,L+84,A-84)+5
end(6,y)
title(7,'참고문헌    /    2026년 12월 19일 기준','원논문과 읽은 판본')
y=para('Artificial Intelligence Review의 양자 머신러닝 리뷰 [9]가 분류한 화학 사례 [10]는 양자화학으로 얻은 값을 고전 커널 회귀로 학습했다. 무엇을 학습하는지와 어느 장치에서 학습하는지를 구별해야 [4] 같은 전자구조 모형의 계산 비용을 비교할 수 있다.',134,9.9,15)
y+=12
links={1:'2603.11188v1',4:'2603.06882v2',5:'2608.11021v2',6:'2606.13200v2',10:'1707.04146v5'}
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=doi(j))
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.05,12.5,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+1,8.95,12.6,'K',teal,L+24,A-24-(95 if j in links else 0))
 if j in links:text(R,y-12.6,links[j],8.9,'B',teal,'right',url='https://arxiv.org/abs/'+links[j])
 y+=5
for x,t,url in [(L,'[2] 손실 자료','https://doi.org/10.6084/m9.figshare.25426141.v2'),(L+112,'[4] 공개 데이터','https://doi.org/10.5281/zenodo.19372691'),(L+234,'[4] 코드','https://doi.org/10.5281/zenodo.22105026'),(L+329,'[8] CC BY 4.0','https://creativecommons.org/licenses/by/4.0/')]:
 text(x,y+7,t,9.4,'B',teal,url=url)
y=caption(y+29,'편집부가 원자료와 표의 수치로 도표를 새로 작성했다. 서지와 저자판 번호는 해당 자료로 연결된다. 실험 재현이나 별도 인적 감수는 진행하지 않았다.')
end(7,y)
doc.save()
