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
os.environ['SOURCE_DATE_EPOCH'] = str(1797345900)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('초전도 큐비트의 동시 구동과 주파수 배치, 스핀 위상 보정과 결합 설계')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 15     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
 text(L,72,cat,10,'B',teal)
 sz=min(23.5,23.5*A/width(name,23.5,'B'));text(L,106,name,sz,'B',navy)
 line(L,793,R,793);text(L,812,'Agentic Tech Review Letters    /    편집부 AEDAUT',8.2,'B',slate);text(R,812,'Daily Research Brief     '+str(n)+'  /  6',8.2,'B',teal,'right')
def head(y,t):
 text(L,y,t,13.7,'B',teal);return y+23
def end(n,y):
 print(n,round(y,1));assert y<788,(n,y);doc.showPage()
def box(s,y,accent=teal):
 lines=wrap(s,A-32,10,'K');h=len(lines)*15.6+21
 rect(L,y,A,h,pale,4);rect(L,y,3,h,accent)
 return para(s,y+19,10,15.6,'K',navy,L+15,A-32)+17
def doi(j):return 'https://doi.org/'+refs[j-1][-1]
def caption(y,s):return para(s,y,9.1,14,'K',slate)
def section(y,s):return para(s,y,10.8,18.6)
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
tr='https://infant83.io/AI_Tech_Review/reviews/2026-12-15_spin-shuttling-shared-control/'
title(1,'핵심 판단   /   12월 14–15일 온라인 공개분과 후속 확인',a['title'])
y=para(a['summary'][0],140,12,20,'B',navy)
y=section(y+5,a['summary'][1])
y=box('우선 기획    '+a['plans'][0][0]+'  '+a['plans'][0][1],y+3)
y=head(y+14,'세 편의 새 연구와 한 편의 비교 실험')
ws=[107,151,A-258]
y=row(y-7,ws,['대상과 출처','질문','결과와 해석 범위'],navy,True)
for i,r in enumerate(a['comparison']):y=row(y,ws,r,blue if i%2==0 else white)
y=head(y+31,'어떤 연구를 골랐나')
y=section(y,'동시 구동을 시험한 초전도 칩에서 출발해, 다른 큐비트에 영향을 주는 경로를 제어선과 결합기에서 각각 살폈다. 준주기 사슬에서는 멀리 떨어진 스핀 사이의 상호작용 자체가 설계 대상이다.')
y=caption(y+5,'[1]·[3]은 PRX Quantum, [4]는 Physical Review B에 실렸다. [2]는 10월 Nature Physics의 비교 자료다. Nature 발행 알림에서 새로 추가한 논문은 없다.')
end(1,y)
title(2,'실험   /   Wesdorp 등 [1]','이웃에게 새는 신호까지 계산한 주파수 배치')
y=section(137,'제어선 하나에 보낸 마이크로파가 옆 큐비트에도 닿는다. 두 큐비트의 공명 주파수가 가까우면 약하게 새어 들어온 신호에도 이웃의 상태가 바뀔 수 있다. 주파수를 옮길 때는 이웃이 나에게, 또 내가 이웃에게 일으키는 오류를 함께 계산해야 한다.')
y=section(y+6,'연구진은 49개 중 자속으로 주파수를 조절할 수 없는 2개와 최고 주파수가 낮은 1개를 제외했다. 기준 배치에서는 이웃을 약 90 MHz 차이가 나는 두 그룹에 배정했다. 최적화할 때는 각 큐비트의 최고 주파수에서 출발해, 예상 오류가 작은 지점을 하나씩 찾았다.')
y=head(y+12,'16 ns 동안 90도 회전시킬 때의 평균 게이트 오류')
yt=y;rect(L,yt-6,A,182,blue,5)
x=L+116;dx=27
text(x,yt+15,'평균 오류  (×10⁻⁴)',9.6,'B',navy)
for i,c in enumerate([slate,teal]):
 rect(L+335+76*i,yt+7,12,8,c);text(L+352+76*i,yt+15,('개별 구동','동시 구동')[i],9,'B',c)
for i in range(0,13,2):
 xx=x+dx*i;line(xx,yt+26,xx,yt+148,gray,.7);text(xx,yt+164,str(i),9,'K',slate,'center')
for j,(g,v) in enumerate([('두 그룹 기준 배치',(4.3,10.2)),('주파수 최적화',(3.4,3.6))]):
 yy=yt+32+64*j;text(L+12,yy+26,g,10,'B',navy)
 for k,n in enumerate(v):
  c=[slate,teal][k];rect(x,yy+23*k,n*dx,14,c,1);text(x+n*dx+7,yy+23*k+11,str(n),10,'B',c)
y=caption(yt+195,'리뷰 재구성  |  [1] 출판판 그림 3(f)와 III B절에 제시한 평균 네 값. 46개 큐비트에서 무작위 벤치마킹으로 추정했다. 클리퍼드 연산당 오류를 π/2 펄스의 평균 개수인 2.167로 나눴다. 원 분포나 오차막대를 복제하지 않았다.')
y=section(y+4,'동시 구동 평균에서 개별 구동 평균을 빼면 그 차이는 5.9×10⁻⁴에서 0.2×10⁻⁴로 줄었다. 반올림된 평균으로 편집부가 계산한 차이다. 최적화 뒤의 작은 차이만으로 남은 간섭의 크기를 정밀하게 결정하기는 어렵다. 그림 3(f,g)에서 두드러지는 변화는 큰 오류를 내던 큐비트가 줄었다는 점이다.')
y=head(y+11,'46개를 더 좁은 주파수 범위에 배치하려면')
y=section(y,'주파수를 넓게 벌리는 데는 한계가 있다. 연구진은 20 ns 실험에서 12개 제어선의 펄스에 이웃을 자극할 주파수 성분이 적게 들어가도록 모양을 바꾸고 주파수도 다시 배정했다. 나머지 34개는 기존 펄스를 썼다. 최저와 최고 주파수의 차이가 197 MHz일 때 평균 오류는 개별 0.044%, 동시 0.047%였다.')
y=caption(y+5,'[1] 그림 6(a–e) 및 V절. 197 MHz는 큐비트 주파수의 전체 폭이다. 1,000개까지의 결과는 모사다. 위 16 ns의 결과와 197 MHz를 한 조건으로 합칠 수 없다.')
end(2,y)
title(3,'비교   /   위상 보정 [2]과 결합기 설계 [3]','이웃이 바꾼 위상을 어떻게 알아낼까')
y=section(137,'실리콘 스핀 큐비트 다섯 개가 제어선 하나를 공유한다. 한 스핀의 공명 주파수에서 벗어난 마이크로파도 에너지 준위 간격을 잠시 바꿀 수 있다. 그동안 스핀의 위상이 예상보다 더 돌거나 덜 돈다. 이를 교류 스타르크 효과로 설명할 수 있다.')
y=head(y+13,'가운데 스핀 Q3에서 비교한 세 가지 조건')
ws=[117,167,A-284]
y=row(y-6,ws,['구동한 이웃','Q3에 남는 변화','비교 방법'],navy,True)
for i,v in enumerate([['Q2만','왼쪽이 만든 위상 변화','신호 세기에 따른 변화량을 적합한다.'],['Q4만','오른쪽이 만든 위상 변화','다른 쪽도 같은 방식으로 구한다.'],['Q2와 Q4 함께','양쪽을 켰을 때의 실측값','위 두 적합값의 합과 잘 맞았다.']]):y=row(y,ws,v,blue if i%2==0 else white)
y=caption(y+18,'리뷰 재구성  |  Wu 등 [2] 출판판 그림 4(a–f)의 비교 절차. Q3는 이웃을 구동하는 동안 쉬고 있다. 곡선이나 위상 수치를 추정하지 않았다.')
y=section(y+5,'쌍으로 보정한 위상을 합산할 수 있으면 가능한 모든 구동 조합을 따로 재는 수고가 줄어든다. 연구진은 진폭도 따로 조정했다. 다섯 스핀을 동시에 구동한 250 ns와 500 ns 실험에서는 각각 네 스핀의 단일 큐비트 게이트 충실도가 99.9%를 넘었다. 그림 5(c)의 결과다.')
y=head(y+12,'주파수를 벌려 놓아도 두 큐비트를 얽을 수 있을까')
y=section(y,'Kim 연구진은 한 큐비트의 상태에 따라 다른 큐비트의 위상 회전 속도가 달라지는 교차 커 효과를 이용했다. 초전도 간섭계(SQUID)에 가하는 자속으로 결합을 바꾸면 두 모드를 강하게 섞지 않고도 조건부 위상을 줄 수 있다. 아래 수치는 모두 두 트랜스몬의 회로 모사에서 얻었다.')
y+=3
pill(L,y,126,'4.49 · 6.33 GHz',navy);pill(L+134,y,101,'22 ns CZ',navy);pill(L+243,y,A-243,'두 큐비트의 T₁을 1 ms로 가정',teal)
y+=52
text(L+117,y,'코히런트 오류 < 3×10⁻⁷',10.2,'B',navy,'center');text(L+243+(A-243)/2,y,'이완에 따른 1 − F ≈ 1.8×10⁻⁵',10.2,'B',teal,'center')
y=caption(y+21,'리뷰 재구성  |  [3] 출판판 표 I, 그림 1(d,e) 및 II절. 왼쪽은 제어 오차 계산, 오른쪽은 에너지 이완을 넣은 추정이다. CZ는 두 큐비트가 모두 1일 때 상대 위상을 π만큼 바꾸는 게이트다.')
y=section(y+5,'주변에 의도하지 않은 정전용량이 생기면 제삼의 큐비트도 영향을 받는다. 그림 4에서 연구진은 그 큐비트의 주파수가 연산에 쓰는 큐비트와 가까울 때 원치 않는 상호작용이 커지는 조건을 계산했다.')
end(3,y)
title(4,'양자재료   /   준주기 사슬의 세 스핀 [4]','퍼텐셜을 바꾸면 어느 두 스핀이 얽힐까')
y=section(139,'세 스핀 A, B, C는 자리를 지킨다. B는 A에서 233칸, C는 1,292칸 떨어져 있다. 두 스핀이 멀어질수록 결합이 약해질 것으로 예상하기 쉽지만, 둘 사이의 상호작용을 전자가 매개하면 전자가 어느 자리에 많이 분포하는지도 중요하다.')
y=section(y+7,'Joung 연구진은 규칙은 있지만 같은 모양이 주기적으로 반복되지는 않는 사슬을 계산했다. 이 모형에서는 전자 상태가 넓게 퍼지는 영역과 한정된 곳에 머무는 영역의 에너지 경계를 옮길 수 있다. 이 경계가 페르미 준위에 가까워지면 국소 환경이 닮은 두 위치에서 전자 상태의 진폭이 함께 커질 수 있다.')
y=head(y+14,'세 스핀의 위치와 두 쌍의 얽힘')
rect(L,y-3,A,146,blue,5)
xs=[L+41,L+41+(A-82)*233/1292,R-41]
line(xs[0],y+53,xs[2],y+53,slate,1.2)
for i,t in enumerate(['A · 646','B · 879','C · 1,938']):
 x=xs[i];text(x,y+26,t,10,'B',navy,'center');doc.setFillColor(color([navy,orange,teal][i]));doc.circle(x,H-y-53,6,fill=1,stroke=0)
for i,j,h,c in [(0,1,79,orange),(0,2,116,teal)]:
 line(xs[i],y+h,xs[j],y+h,c,1.5)
 for xx in [xs[i],xs[j]]:line(xx,y+h-4,xx,y+h+4,c,1.6)
 text((xs[i]+xs[j])/2,y+h+16,'AB · 233칸' if j==1 else 'AC · 1,292칸',9.8,'B',c,'center')
y=caption(y+163,'리뷰 재구성  |  [4] 저자판 v1 그림 3(a,b)의 격자 번호를 선형 간격으로 표시했다. 두 길이는 번호의 차이다. 선은 비교할 두 쌍을 가리킨다. 결합 세기나 얽힘이 이동한 경로를 뜻하지 않는다.')
y=section(y+6,'연구진은 사슬의 퍼텐셜을 바꾸는 매개변수 α를 조절해 각 조건에서 두 스핀의 얽힘을 나타내는 로그 네거티비티를 계산했다. α가 약 0.501에 아래쪽에서 가까워지면서 AB의 얽힘은 약해지고 AC의 얽힘은 점차 강해졌다. 경계를 막 넘어서자 먼 AC의 얽힘이 급감하고 AB의 얽힘이 다시 나타났다.')
y=caption(y+2,'일반화된 오브리–앙드레 모형, λ = −1.88, 절반 채움, T/t = 10⁻⁴, J_K/t = 0.05. t는 이웃 격자 사이의 전자 이동 에너지, J_K는 전자와 국소 스핀 사이의 교환 결합이다. α는 시간 변수가 아니다.')
y=head(y+15,'실제로 한쪽 스핀을 옮긴 경우')
y=section(y,'Ademi 연구진은 게르마늄 양자점 D2와 D3에서 먼저 두 스핀을 얽었다. D3의 정공을 D4로 옮긴 뒤 D2와 D4를 함께 측정해 두 레지스터에 걸쳐 얽힘이 남았는지 확인했다.[5] 사슬 계산에서 이에 대응하는 실험을 설계하려면, 퍼텐셜을 바꾸는 데 걸리는 시간과 그동안 유지되는 위상도 측정해야 한다.')
y=anchor(y+7,'관련 리뷰   ·   두 레지스터 사이로 스핀을 옮겨도 얽힘은 남았다   ↗',tr)
end(4,y)
title(5,'편집부 기획   /   후속 검토 제안',a['plans'][0][0])
y=para('단일 큐비트의 성능표로 병렬 연산을 설계하는 연구자와 회로 개발자를 위한 리뷰',140,11.8,18.6,'B',navy)
y=section(y+5,'같은 장치에서도 어떤 이웃을 동시에 켜느냐에 따라 오차가 달라진다. 이웃 하나씩을 켜서 얻은 정보로 더 큰 회로에서 생길 오류를 예측할 수 있다면, 모든 조합을 일일이 시험하지 않아도 된다. 어느 조건에서 그 예측이 깨지는지가 리뷰의 중심 질문이다.')
ws=[97,181,A-278]
y=row(y+4,ws,['전개','근거','더 확인할 자료'],navy,True)
for i,t in enumerate([['1  초전도 칩','[1]의 개별·동시 구동과 큰 오류를 보인 쌍을 비교한다.','실제 주파수 범위, 재보정 시간, 같은 위상이 반복되는 신호에서의 오차를 대조한다.'],['2  실리콘 스핀','[2]의 위상 변화 합산이 맞은 조건을 설명한다.','두 이웃의 출력을 바꿀 때 실측값과 예측값의 차이가 어떻게 변하는지 확인한다.'],['3  얽힘 연산','[3]의 회로에서 연산 대상이 아닌 이웃까지 살핀다.','같은 주파수 배치에서 단일·두 큐비트 게이트를 섞고 이웃의 누설과 위상을 측정한 실험을 찾는다.']]):y=row(y,ws,t,blue if i%2==0 else white)
y=head(y+31,'두 번째 기획   /   '+a['plans'][1][0])
y=section(y,a['plans'][1][1])
y=head(y+14,'외부 공유용 문안')
y=box(a['external'],y-6)
y=head(y+12,'다음에 확인할 자료')
for k,s in a['watch']:y=para(k+'   ·   '+s,y,9.8,15.7)+4
end(5,y)
title(6,'직접 출처와 검증 범위   /   2026년 12월 15일','이번 호에 사용한 판본과 조사 범위')
y=para('12월 15일 한국시간 기준. 논문 날짜는 온라인 공개일이다. 서지와 자료명을 누르면 원문으로 연결된다.',136,10.4,16.5,'K',navy)
y=head(y+10,'원논문과 독해 범위')
for i,(auth,t,j,d) in enumerate(refs):
 y=para(f'[{i+1}] {auth}, {t}, {j}.',y,9.4,13.6,'K',navy,url=doi(i+1))
 y=para(d+'    '+(a['reading'][i] if i<4 else '12월 15일 ATRL 심층 리뷰의 실험·서지 감수를 재사용했다.'),y+1,9.1,13.6,'K',teal,url=doi(i+1))+5
y=head(y+7,'논문과 함께 확인한 자료')
for i,(s,u) in enumerate([('Wesdorp 등  v1','2603.11018v1'),('Wu 등  v2','2507.11918v2'),('Kim 등  v1','2602.03186v1'),('Joung 등  v1','2507.06305v1')]):
 text(L+i*128,y,s,9.7,'B',teal,url='https://arxiv.org/abs/'+u)
y=anchor(y+19,'Wesdorp 등   ·   그림별 데이터와 분석 코드 안내   /   10.5281/zenodo.23261018','https://doi.org/10.5281/zenodo.23261018')
y=head(y+12,'정기 검토와 보류 항목')
y=para('Nature 계열 연구·종합 목록 13개와 리뷰·해설 목록 5개를 살폈다. 휘어진 자성 위상절연체의 수송과 밀도범함수 계산은 재료 연구로, 양자 키 분배의 수치 해석은 통신 연구로 분류했다. 두 논문은 초록에서 병렬 게이트의 성능을 직접 판단할 근거를 찾지 못했다.',y,9.9,15.5)
y=para('APS 최근 목록과 고정 호를 대조했다. 직전 기록에 비해 PRL 18편, PRX 3편, PRX Quantum 2편, PRB 20편이 추가됐다. PRB 114권 31–36호의 누적 대조는 223편이다. 오늘의 DQB에서 다룬 분자 에너지 계산과 펄스 제어 모사는 새 후보에서 제외했다.',y+4,9.9,15.5)
y=para('Artificial Intelligence Review의 최근 50편 중 새로 확인한 확률 구성 신경망 리뷰는 직접 관련성이 낮았다. 11월 12일 양자 머신러닝 리뷰는 저자 자체 시험의 표 15와 본문이 달라 수치를 인용하지 않았다. 출판사와 Crossref에서 정정 표시는 확인하지 못했다.',y+4,9.9,15.5)
text(L,y+6,'AIR   ·   12월 15일 신경망 리뷰',9.4,'B',teal,url='https://doi.org/10.1007/s10462-026-11771-8')
text(L+216,y+6,'11월 12일 양자 머신러닝 리뷰',9.4,'B',teal,url='https://doi.org/10.1007/s10462-026-11744-x')
y=caption(y+28,'도표는 편집부가 직접 작성했다. 원 패널과 실험 곡선을 전재하지 않았다. 수치 대조는 보고값의 산술과 판본 비교에 한정했다. 개별 논문의 실험이나 모형을 독립적으로 재현하지 않았다.')
end(6,y)
doc.save()
