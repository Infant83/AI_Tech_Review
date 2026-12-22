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
os.environ['SOURCE_DATE_EPOCH'] = str(1797950400)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('두 입자의 교환 위상과 초기 상태의 겹침, 잡음이 있는 회로의 측정')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 22     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def doi(j):return 'https://arxiv.org/abs/2612.12646v1' if j==5 else "https://doi.org/"+refs[j-1][-1]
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
def arrow(x,y,u,v,c):
 line(x,y,u,v,c,1.5);angle=math.atan2(v-y,u-x)
 for a0 in (-.54,.54):line(u,v,u-6*math.cos(angle+a0),v-6*math.sin(angle+a0),c,1.5)
title(1,'핵심 판단    /    양자 시뮬레이션과 측정',a['title'])
y=section(a['summary'][0],138)
y=section(a['summary'][1],y+8)
y=head(y+16,'각 실험에서 직접 확인한 것')
y=grid(y-4,[87,128,A-215],['주제','질문','방법과 해석'],a['comparison'],9.65)
y=caption(y+17,'[1]은 12월 22일, [3, 4]는 21일 온라인에 공개됐다. [2]는 배경 연구이고 [5]는 12월 8일자 프리프린트다. 번호별 서지와 원문 링크는 7쪽에 있다.')
y=head(y+15,'12월 22일 조사 범위')
y=para('Nature 계열 연구 목록 13종의 21–22일자 95편 중 49편을 새로 확인했다. 해설 목록 5종에서 같은 기간 확인한 4편은 이번 주제와 거리가 있었다. 공식 메일 알림 2건에는 변경이 없었다.',y,10,15.9)
y=para('고정 호 목록에서 PRL 11편과 PRB 13편이 추가됐다. PRX와 PRX Quantum은 같은 호에서 추가분이 없었다. Artificial Intelligence Review 최근 50편 중 새 글 2편은 직접 관련이 약했다. 목록의 갱신 시점과 페이지 이동에 따라 뒤늦게 확인되는 논문이 있다.',y+6,10,15.9)
end(1,y)
title(2,'입자 교환    /    Qin 등 [1]과 Kwan 등 [2]','입자 둘이 자리를 바꾸면')
y=section('두 입자가 서로를 지나친 경로와 그렇지 않은 경로가 같은 목적지에 이른다. 두 경로가 그곳에서 서로를 얼마나 강화하거나 약화할지는 파동함수의 위상 차이에 달려 있다. 입자를 교환할 때 더해지는 위상도 그 차이에 들어간다.',138)
y=head(y+18,'빛으로 만든 격자에서 일어난 일')
y=section('Kwan 연구진은 격자의 한 자리에 이미 원자가 있는지에 따라 다른 원자가 옆으로 이동할 때 얻는 위상을 조절했다. 이렇게 만든 애니온 두 개가 서로 상호작용할 때에는 교환 위상의 부호를 바꾸자 원자가 퍼지는 방향도 반대로 바뀌었다.',y)
y=grid(y+5,[135,151,A-286],['교환 위상 θ','분포가 치우친 쪽','두 경우에 공통인 조건'],[['−π/2','오른쪽','루비듐 원자 2개, U = 1.9(4) J'],['+π/2','왼쪽','루비듐 원자 2개, U = 1.9(4) J']])
y=caption(y+16,'리뷰 재구성 1    [2] 저자 공개본 v1 그림 5C. U는 같은 자리에 있는 두 원자의 상호작용 에너지, J는 이웃 자리로 이동하는 세기다. 괄호는 원문에 제시된 마지막 자릿수의 불확실성이다.')
y=head(y+17,'방향이 반대인 두 사슬을 연결하면')
y=section('Qin 연구진의 이론 모형에서는 한 사슬에서 왼쪽으로, 다른 사슬에서 오른쪽으로 이동할 때의 진폭이 더 크다. 가로대를 건너는 과정에는 다른 자리의 입자 배치에 따라 달라지는 위상이 붙을 수 있다. 교환이 에너지와 시간 변화에 영향을 주는 경로다.',y)
y+=6; rect(L,y,A,101,blue,5)
for i in range(10):
 x=L+39+i*33
 line(x,y+29,x,y+71,slate,1.05)
 if i<9:
  arrow(x+26,y+29,x+7,y+29,teal)
  arrow(x+7,y+71,x+26,y+71,orange)
 for v,c in [(29,teal),(71,orange)]:dots(x,y+v,4.1,c)
text(L+361,y+32,'한쪽 사슬의 우세 방향',9.8,'B',teal)
text(L+361,y+53,'사슬 사이 결합 Jp',9.8,'B',slate)
text(L+361,y+74,'맞은편 사슬의 우세 방향',9.8,'B',orange)
line(L+337,y+50,L+354,y+50,slate)
y=caption(y+118,'편집부 개념도    [1] 저자 공개본 v2 식 2–4. 두 줄에 열 자리씩 있다. 화살표는 더 큰 이동 진폭의 방향을 표시했다. 반대 방향으로도 이동할 수 있다. 그림은 양자칩의 배선도가 아니다.')
y=box('광격자 실험 [2]에서 측정한 것은 원자의 위치 분포다. 사다리 모형 [1]에서는 결합을 갑자기 바꾼 뒤 두 입자의 상태 전체가 처음과 얼마나 비슷한지 물었다.',y+6)
end(2,y)
title(3,'IBM 양자 프로세서    /    Qin 등 [1]','여덟 개의 0이 알려 주는 것')
y=section('양방향 이동 진폭이 다른 비에르미트 모형에서는 에너지가 복소수일 수 있다. 에너지의 허수부가 큰 성분은 상대적으로 빨리 자란다. 결합을 바꾼 뒤 가장 빨리 자라는 두 성분도 처음의 비중이 작으면, 그 영향이 커지기까지 시간이 걸린다. 그동안 초기 상태와의 겹침이 1에 가깝게 유지된다.',138)
y=head(y+16,'열한 시점마다 회로를 새로 맞췄다')
y=section('두 입자가 서로 다른 자리에 있을 때의 배치는 20 × 19 ÷ 2 = 190가지다. 같은 자리에 놓인 20가지를 더하면 210가지다. 이를 여덟 큐비트로 표시하면 256개 문자열 중 46개가 남는다. 입자 수를 고정했기 때문에 가능한 절약이다.',y)
y+=6
for i,(label,sub,c) in enumerate([('고전 수치 계산','81개 시점의 상태',navy),('회로 최적화','11개 시점별 준비',teal),('양자칩 측정','초기 상태와 비교',orange)]):
 x=L+176*i;pill(x,y,156,label,c);text(x+78,y+50,sub,10,'B',c,'center')
 if i<2:arrow(x+159,y+16,x+173,y+16,slate)
y=caption(y+74,'편집부 개념도    [1] v2 보충자료 S9, 식 S97–S110. 모형 시간 0부터 5,000까지 500 간격으로 골랐다. 각 시점의 목표 진폭을 수치로 구한 뒤 L-BFGS-B로 회로 각도를 조절했다. 이 시간축은 실제 칩의 실행 시간과 다르다.')
y=section('각 시점의 상태를 준비한 뒤 초기 상태를 준비하는 회로를 거꾸로 실행한다. 전부 0이 될 확률은 두 상태의 겹침 크기를 제곱한 값이다. 회로당 2만 번 측정한 결과에서 전부 0인 비율의 제곱근을 구하면 겹침을 추정할 수 있다.',y+8)
y=head(y+13,'같은 칩에서 달랐던 두 조건')
y=grid(y-3,[109,135,120,A-364],['교환 위상','결합 Jp 변화','회로 깊이','두 큐비트 연산 수'],[['애니온 0.4π','0.035 → 0.045','112','약 70'],['보손 0','0.120 → 0.124','152','98']])
y=caption(y+16,'리뷰 재구성 2    [1] v2 그림 4·7과 S9. Jp는 논문 모형의 단위, 깊이와 연산 수는 IBM Berlin용으로 변환한 겹침 측정 회로 기준이다. 각 조건에서 전이 지점을 사이에 두고 결합을 바꿨다.')
y=box('수치 계산에서 애니온은 모형 시간 약 1,000까지 겹침이 1에 가까웠다. 보손의 겹침은 그 사이에도 변했다. 연구진은 잡음을 보정한 측정에서 애니온의 높은 초기 겹침과 이후 감소를 확인했다. 목표 상태를 준비하는 회로의 계산상 충실도 약 0.99는 실기에서 잰 겹침과 구별해야 한다.',y+5)
end(3,y)

title(4,'잡음의 영향    /    Qin 등 [1]과 Pereira 등 [3]','연산을 더한 뒤 되돌리는 이유')
y=section('어떤 회로를 실행하고 곧바로 그 역회로를 실행하면 이상적으로는 원래 상태로 돌아온다. 실제 장치에는 연산 오류가 남는다. Qin 연구진은 겹침을 측정하는 회로 전체에 이런 쌍을 덧붙여 잡음을 의도적으로 키웠다.',138)
y=head(y+15,'첫 시점에서 잡음 배율을 세 가지로 바꾼 결과')
y+=1;rect(L,y,A,151,blue,5);x0=L+102;w=300
for i in range(6):
 xx=x0+w*i/5;line(xx,y+12,xx,y+97,gray)
 text(xx,y+112,f'{i/5:.1f}',8.9,'K',slate,'center')
for i,(label,val) in enumerate([('1배',.893230),('3배',.741843),('5배',.582674)]):
 v=y+26+i*29;text(L+15,v+3,label,10,'B',navy);rect(x0,v-6,w*val,12,teal,1)
 text(x0+w*val+8,v+3,f'{val:.6f}',9.4,'B',navy)
text(L+251,y+136,'판독 오차를 보정한 겹침 크기  P   (무차원)',10,'B',navy,'center')
y=caption(y+168,'리뷰 재구성 3    [1] v2 보충자료 식 S111–S113의 첫 시점. 배율은 회로를 접어 정한 값이다. 막대는 판독 오차를 M3 방식으로 보정한 수치다. 해당 식에는 배율별 오차막대 수치가 없다.')
y=section('1배에서는 원래 회로를 실행했다. 3배와 5배에서는 각각 한 쌍과 두 쌍의 연산·역연산을 더했다. 세 값을 직선에 맞추고 배율을 0으로 연장하면 겹침은 약 0.9722다. 저자들이 보고한 0.972166과 반올림 범위에서 일치한다. 이 값은 세 점에서 직선 관계를 가정해 추정한 절편이다.',y+8)
y=head(y+15,'잡음 때문에 사라지는 규칙성')
y=section('Pereira 연구진은 VTT Q50의 큐비트 세 개로 서로 다른 회로 세 종류를 시험했다. 각 회로 뒤에 무작위 연산과 역연산을 쌍으로 더하면서, 여러 입력이 어떤 출력으로 변하는지 측정해 회로의 작용을 복원했다. 이 작용의 고유값은 반복 실행할 때 각 성분의 크기와 위상이 어떻게 바뀌는지 알려 준다.',y)
y=section('연산 쌍을 늘리자 복소평면 위의 고유값들이 안쪽으로 모였다. 처음에 무리를 지은 경우와 고르게 퍼진 경우의 수축 양상도 달랐다. 개별 고유값이 돌아가는 속도까지 판별하기에는 측정이 불안정했다. [3, 그림 5]',y+7)
y=box('편집부 해석    두 실험 모두 이상적인 결과를 보존하면서 연산을 늘렸다. 한쪽은 잡음의 영향을 줄여 겹침을 추정하고, 다른 쪽은 그 영향이 커지면서 회로의 특성이 사라지는 과정을 추적했다.',y+5)
end(4,y)
title(5,'마이크로파와 빛    /    Weaver 등 [4]과 Arnold 등 [5]','얽힘 한 쌍을 받기까지')
y=section('서로 다른 냉동기에 든 초전도 양자칩을 광섬유로 연결하려면 마이크로파 신호를 빛으로 바꿔야 한다. 변환 중에 빛을 잃으면 성공 신호를 오래 기다린다. 잡음이 신호처럼 검출되면 성공으로 판단한 쌍의 품질도 떨어진다. [4]',138)
y=head(y+15,'한 소자의 두 작동 조건')
y=section('Arnold 연구진은 마이크로파와 빛을 기계 진동으로 연결했다. 광펌프를 계속 켜 두면 변환 효율을 높일 수 있지만 흡수된 빛이 소자를 데운다. 펌프를 짧게 켜고 식을 시간을 두면 열에 의한 잡음을 줄일 수 있다.',y)
y=grid(y+4,[118,168,A-286],['1차원 변환기','광 구동','보고한 성능'],[['연속 구동','펌프 2 μW, 신호 5.213 GHz','최대 변환 효율 (10.66 ± 0.51)%'],['펄스 구동','광펄스 폭 40 ns, 간격 60 μs','변환 효율 0.15%에서 입력으로 환산한 부가 잡음 0.13개']])
y=caption(y+16,'리뷰 재구성 4    [5] v1 초록, 그림 2b·e와 4c, 보충자료 VI.3. 효율은 입출력 광자 수의 비로, 부가 잡음은 입력 신호에 섞인 것으로 환산한 평균 잡음 양자 수로 나타냈다. 0.13은 최대 효율에서 잰 값이 아니다.')
y=head(y+14,'냉동기와 냉동기를 연결한 설계 예시')
y=grid(y-2,[156,95,117,A-368],['[4] 보충표 S6','병렬 링크','공급 시간','정제 전 충실도'],[['예시 2  두 광자와 메모리','1개','400 μs','91%'],['예시 3  한 광자 방식','20개','15 μs','91%']])
y=caption(y+16,'리뷰 재구성 5    [4] 보충자료 III절과 표 S6의 설계 추정. 저장 결맞음 시간은 각각 2.5 ms와 200 μs다. 프로토콜과 소자 조건이 달라 공급 시간 차이를 병렬화만으로 설명할 수 없다.')
y=section('설계 예시 3의 초기 충실도 91%를 99%까지 높이는 계산에는 얽힘을 네 번 정제하는 과정이 더 들어간다. 한 쌍을 남기려면 16쌍을 투입하고, 이를 병렬로 처리하려면 변환기 쌍이 20 × 16 = 320개 필요하다. 정제가 실패하면 기다리는 시간도 길어진다.',y+7)
y=box('15 μs는 정제 전 시나리오의 공급 시간이다. 실제 원격 얽힘을 그 시간 안에 충실도 99%로 공급했다는 결론은 낼 수 없다. [5]는 별도로 수행한 변환기 실험이다.',y+4)
end(5,y)
title(6,'리뷰 기획    /    편집부 제안',a['plans'][0][0])
y=section(a['plans'][0][1]+' [1–3]',138)
y=head(y+16,'먼저 확인할 세 가지')
y=grid(y-3,[124,A-124],['글의 구성','확인할 근거와 독자가 할 수 있는 판단'],[
['입자의 경로','원자 두 개의 위치 분포를 잰 광격자 실험에서 출발한다. 사다리 모형에서는 경계의 입자 상관과 전체 상태의 겹침이 언제 다른 정보를 주는지 [1] 그림 4와 [2] 그림 5에서 찾는다.'],
['회로에 담긴 정보','시점마다 필요한 목표 진폭과 최적화 반복 횟수, 준비 충실도를 기록한다. 시간 진화를 회로로 직접 구현하는 방법과 비교하려면 두 방법에 같은 상태 오차를 허용하고, 고전 계산 시간도 포함한다.'],
['같은 조건의 대조','교환 위상마다 결합을 같은 폭으로 바꾼 경우와 각각의 전이점을 가로지른 경우를 나눈다. 같은 깊이로 맞춘 회로의 원시 계수와 보정값을 대조해 통계 오차와 장치 오차를 구별한다.']],9.85)
y=head(y+23,'두 번째 기획    ·    '+a['plans'][1][0])
y=section(a['plans'][1][1]+' [4, 5]',y)
y=head(y+15,'외부 공유용 문안')
y=para(a['external'],y,10.45,17)
y=head(y+14,'다음 조사')
for label,body in a['watch']:
 text(L,y,label,9.6,'B',teal)
 y=para(body,y,9.6,15.5,'K',ink,L+87,A-87)+7
end(6,y)
title(7,'참고문헌    /    2026년 12월 22일 기준','원논문과 검증 범위')
y=para('서지에서 원문으로 연결된다. [2]의 출판사 페이지에 접근이 제한되면 아래 광격자 실험 공개본을 이용할 수 있다. 편집부는 배치 수와 회로 수치, 외삽과 링크 자원 산술을 대조했다. 실험을 재현하거나 저자 코드를 실행하지 않았다.',136,10.2,16.5)+13
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.4,'B',teal,url=doi(j))
 if j==5:identifier=''
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.25,13.4,'K',navy,L+24,A-24,url=doi(j))
 y=para(a['reading'][j-1],y+2,9.2,13.9,'K',teal,L+24,A-24)+11
y=head(y+9,'공개 판본과 그림 출처')
for x,t,url in [(L,'[1] 저자본 v2','https://arxiv.org/html/2603.17494v2'),(L+119,'[2] 광격자 실험','https://arxiv.org/abs/2306.01737v1'),(L+249,'[3] 수치 계산 코드','https://zenodo.org/records/25058286'),(L+390,'[4] 저자본 v1','https://arxiv.org/abs/2505.00542v1')]:
 text(x,y,t,9.5,'B',teal,url=url)
y=caption(y+22,'그림과 표는 편집부가 논문에 명시된 값과 관계로 새로 작성했다. 원 그림이나 곡선을 복제하지 않았다. [3] 논문에는 CC BY 4.0이 적용된다. 보충자료는 각 저널의 논문 페이지에서 찾을 수 있다.')
y=box('Artificial Intelligence Review [6]의 조사 대상 논문과 저자들이 따로 수행한 분류 실험을 구분했다. 표 15와 본문의 수치 차이가 남아 성능 비교에 쓰지 않았다.',y+6)
end(7,y)
doc.save()
