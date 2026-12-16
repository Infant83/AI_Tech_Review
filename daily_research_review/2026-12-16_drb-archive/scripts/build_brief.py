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
os.environ['SOURCE_DATE_EPOCH'] = str(1797432000)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('변분 양자 회로의 측정 비용과 전자구조 계산')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 16     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
def pair(y,w,s,t):
 rect(L,y,w,45,pale,4);rect(L+w+7,y,A-w-7,45,blue,4)
 for x,ww,txt in [(L,w,s),(L+w+7,A-w-7,t)]:
  assert width(txt,11,'B')<ww-12
  text(x+ww/2,y+27,txt,11,'B',navy,'center')
 return y+66
def graph(y,rows,full,marks,unit):
 start=L+90;length=A-167
 for j,(name,value,label,c) in enumerate(rows):
  v=y+j*32
  text(L,v+13,name,10,'B',navy)
  rect(start,v,length,17,blue,2);rect(start,v,length*value/full,17,c,2)
  text(R,v+13,label,10.6,'B',c,'right')
 bottom=v+26;line(start,bottom,start+length,bottom,slate)
 for tick in marks:
  x=start+length*tick/full;line(x,bottom,x,bottom+4,slate)
  text(x,bottom+16,str(tick),8.6,'K',slate,'center')
 text(R,bottom+16,unit,8.5,'B',slate,'right');return bottom+38
title(1,'핵심 판단    /    2026년 12월 15–16일 온라인 공개분',a['title'])
y=para(a['summary'][0],139,12,19.5,'B',navy)
y=section(y+4,a['summary'][1])
y=box('우선 기획    '+a['plans'][0][0]+'  '+a['plans'][0][1],y+3)
y=head(y+12,'같은 계산에서도 목표에 따라 달라지는 검증 방법')
ws=[99,146,A-245]
y=row(y-6,ws,['논문과 대상','확인할 질문','결과와 조건'],navy,True,9.6)
for i,r in enumerate(a['comparison']):y=row(y,ws,r,blue if i%2==0 else white,sz=9.6)
y=caption(y+23,'[1]·[4]·[5]·[7]은 이번에 검토한 온라인 공개분이다. 8월에 발표한 [6]은 양자칩으로 물질의 전자 상태를 계산한 범위를 비교하기 위해 골랐다. [2]·[3]은 기울기 계산의 선행 연구다.')
end(1,y)
title(2,'측정과 비용    /    Ferreira-Martins 등 [1]','각도 다섯 개로 전자 두 개의 상태를 바꾸다')
y=section(139,'수소 분자의 전자 두 개를 네 개의 스핀 궤도에 하나씩 배치하는 방법은 여섯 가지다. 각 궤도가 비었는지, 전자가 있는지를 0과 1로 표시하면 네 자리 중 두 자리가 1이다. 연구진은 네 큐비트로 이 여섯 배치의 중첩을 준비했다.')
for i,t in enumerate(['1100','1010','1001','0110','0101','0011']):
 x=L+i*(A+5)/6
 rect(x,y, (A+5)/6-5,51,blue,4)
 for j,k in enumerate(t):
  doc.setFillColor(color(teal if k=='1' else white));doc.setStrokeColor(color(teal if k=='1' else slate));doc.setLineWidth(.75);doc.circle(x+16+j*16,H-y-16,5,fill=1,stroke=1)
 text(x+40,y+40,t,10,'B',navy,'center')
y=caption(y+68,'그림 1   채운 원은 전자가 있는 궤도다. 왼쪽부터 네 궤도를 고정된 순서로 표시했다. 원의 면적은 확률과 무관하다. 편집부 개념도. [1] 실험 방법의 전자 수와 궤도 수로 열거했다.')
y=head(y+21,'에너지를 낮추는 방향을 고르는 법')
y=section(y,'여섯 배치에 실수인 확률진폭을 하나씩 준다. 여섯 수의 제곱을 더하면 1이므로 가능한 상태는 고차원 단위 구면 위에 놓인다. 한 점을 지정하는 데 각도 다섯 개면 충분하다. 이때 각도를 똑같이 바꿔도 출발점에 따라 상태가 달라지는 정도가 다르다.')
y=section(y+3,'양자 자연 기울기법은 이 차이를 반영하려고 각도 변화와 상태 사이의 거리를 잇는 계량 텐서를 쓴다. 일반 회로에서는 이를 추정하는 데에도 측정이 필요하다. 이 연구의 좌표에서는 대각 성분만 남고 그 값도 각도로 계산된다. 연구진은 구면을 따라 앞서 유용했던 탐색 방향을 새 위치로 옮겨 현재의 기울기와 결합했다. 이 방법이 EGT-CG다. [1, 2]')
y=head(y+19,'기울기 한 번에 드는 이론 비용')
y=pair(y-5,A*.47,'기준   4M','제안   1.5 × (M + 1)')
y=section(y,'M은 조절할 각도의 수다. 기준은 기븐스 회전 하나에 네 항을 쓰는 매개변수 이동 규칙이다. 제안법은 현재 에너지를 한 번만 추정해 공유하고 일부 보조 회로의 길이를 줄인다. M이 5라면 위 식의 값은 20과 9다. M이 커질 때 비용의 비는 3/8, 절감률은 62.5%에 접근한다.')
y=caption(y+2,'그림 2   리뷰 재구성. [1] 식 (5), 보충 노트 11 식 (S43–S44), [3]. 단위는 온전한 손실함수 한 번의 평가 비용이다. 회전 수에 비례해 비용을 매긴 저자 모형으로, 짧은 회로에도 한 번이 드는 실제 호출 횟수와는 다르다.')
end(2,y)
title(3,'이온트랩 실험    /    IonQ Forte [1]','한 단계에 55개 측정 묶음이 필요했다')
y=section(139,'에너지는 전자 배치의 확률과 배치 사이 간섭에 모두 의존한다. 궤도의 점유만 반복해서 측정하면 간섭을 알 수 없다. 연구진은 같은 회로에서 측정 직전의 회전을 바꿔 다섯 가지 방식으로 상태를 조사했다. 에너지와 기울기를 구하기 위해 한 단계에 에너지를 11번 추정했다. 그래서 측정 묶음이 55개가 됐다.')
y=graph(y+6,[('첫째 단계',110,'110만 회',teal),('둘째 단계',220,'220만 회',navy),('셋째 단계',220,'220만 회',navy)],250,[0,50,100,150,200,250],'단위  만 회')
y=caption(y,'그림 3   H₂ 회로의 단계별 측정 횟수. [1] 그림 5 설명과 실험 방법으로 리뷰 재구성. 단계마다 55개 묶음에 각각 2만·4만·4만 회를 곱했다. 표본을 선별하기 전 명목 합계이며, 장치 로그를 다시 센 값은 아니다.')
y=box('55 × (20,000 + 40,000 + 40,000) = 5,500,000회.  연구진은 측정 편향을 줄이고 전자 수 조건을 적용했다. 평균 약 10%의 표본을 제외했다고 보고했다.',y+3)
y=head(y+15,'양자칩에서 정한 방향과 고전 모사로 정한 이동 폭')
y=section(y,'연구진은 장치에서 얻은 에너지와 기울기로 세 번 갱신했다. 이동 폭이 에너지를 충분히 낮추고 기울기도 적절히 바꾸는지 확인하는 강한 울프 조건은 장치 잡음을 반영한 고전 모사로 검사했다. 그러므로 550만 회만으로 다른 방법과 전체 학습 시간을 비교할 수는 없다.')
y=section(y+3,'조기 공개본은 세 단계 뒤의 상대 에너지 오차를 서론에서는 약 4%, 결과 절에서는 약 5%로 적었다. 그림 5의 Adam 비교는 잡음 없이 유한한 표본을 쓴 모사다. 저자들이 같은 장치에서 두 방법의 소요 시간을 비교한 값은 없다.')
y=head(y+17,'삼수소 양이온에서는 이미 정한 각도를 썼다')
y=section(y,'H₃⁺의 결합 길이 여섯 곳에서 고전 컴퓨터로 미리 최적화한 회로를 실행했다. 길이마다 측정 방식 7개를 각각 1만 번씩 써서 총 42만 회다. 편향 보정에 전자 수 선별을 더하자 상대 오차 범위가 10–30%에서 2–4%로 줄었다. 이 경우에도 화학적 정확도에는 이르지 못했다. [1] 그림 4')
end(3,y)
title(4,'비교 연구    /    양자 상태와 재료의 관측값','에너지 하나로 답하기 어려운 질문들')
y=section(138,'바닥상태 에너지를 구할 때는 정확한 값과 얼마나 차이가 나는지 물을 수 있다. 물질이 전류를 흘리는지 알고 싶다면 전자를 더하거나 뺄 때 어떤 에너지에서 응답하는지도 알아야 한다. 목표가 바뀌면 양자칩에서 측정할 양도 바뀐다.')
y=head(y+21,'작은 영역에서 열평형을 확인할 수 있을까  [4]')
y=section(y,'Yang 연구진은 주기적으로 구동하는 계에서 여러 시점의 상태를 겹쳐 특정 위상 범위의 성분을 골랐다. 시간별 상태가 서로 충분히 덜 겹치고 플로케 고유상태 열화 가설이 성립하면, 크기를 고정한 작은 영역의 관측값이 무한온도 열평형 값에 가까워진다.')
y=pair(y+3,A*.47,'위상 필터 폭   1/4배','상한의 제곱근 항   1/2배')
y=caption(y-3,'그림 4   리뷰 재구성. [4] 저자판 v2 식 (11)의 무차원 폭에 대한 제곱근 의존성만 계산했다. 전형적 상한의 해당 항이 변하는 비율이다. 실측 오차가 절반으로 줄거나 계 전체가 열상태에 이른다는 뜻으로 확대할 수 없다.')
y=head(y+16,'산화물의 전자 사이에서 차폐가 달라진다면  [5, 6]')
y=section(y,'한 전자가 움직이면 주변 전자들이 재배열돼 다른 전자가 느끼는 힘이 달라진다. 이 차폐는 변화가 빠른지 느린지에 따라서도 달라진다. Yeh 연구진은 망가니즈 원자 주변의 강한 국소 상관과 차폐를 서로 맞을 때까지 갱신했다.')
ws=[114,182,A-296]
y=row(y,ws,['대상','계산 또는 측정','무엇을 판정했나'],navy,True)
y=row(y,ws,['SrMnO3 [5]','고전 컴퓨터에서 자기일관 GW와 GW+EDMFT를 비교했다.','앞의 계산은 금속, 국소 상관까지 반영한 뒤에는 상자성 모트 절연체가 됐다.'],blue)
y=row(y,ws,['불순물 모형 [6]','불순물 궤도 1개와 환경 궤도 3개. IBM Sherbrooke에서 상관함수의 일부를 측정했다.','불순물의 XX 상관함수 실수부에서 한 기저 상태에 해당하는 행렬 원소를 구했다.'],pale)
y=caption(y+19,'[5] 저자판 v2 그림 2a. 이상적 입방정, 역온도 15 eV⁻¹, 10 × 10 × 10 k점. 국소 보정에 쓴 Mn 궤도 3개와 5개는 큐비트 수와 구별된다. [6] 그림 7은 별개의 모형 실험이다.')
y=head(y+15,'초전도 전이 온도를 직접 잰 경우  [7]')
y=section(y,'Lesser 연구진은 이웃한 원자의 전자친화도 차이와 거리 등을 이용해 후보를 좁혔다. 합성할 수 있는 PtPb3Bi를 골라 자기 감수율과 수송 특성을 측정했다. 그림 4에서 전이 온도는 예측 2.93 K, 측정 2.98 K였다. 큐비트 재료로서의 손실은 이 실험으로 판단할 수 없다.')
end(4,y)
title(5,'리뷰 기획    /    편집부 제안','같은 에너지 오차에 도달하기까지')
y=head(141,'01    '+a['plans'][0][0])
y=section(y,'양자화학 계산을 설계하거나 계산 자원을 배정하는 독자를 위한 기획이다. 기존 VQE 리뷰는 양자회로가 표현할 수 있는 상태와 에너지 최소화의 관계를 설명했다. 이번에는 동일한 에너지 오차를 얻을 때까지 필요한 일에 초점을 맞춘다.')
y=anchor(y+2,'관련 글    10월 3일 VQE 리뷰  /  에너지 최소화와 부분공간 계산','https://infant83.io/AI_Tech_Review/reviews/2026-10-03_vqe-energy-subspaces-and-digital-validation/')
y=box('첫 장면    물 분자는 평평한 좌표에서 계산한 켤레기울기법과 EGT-CG가 모두 10단계 만에 화학적 정확도에 이르렀다. H₅에서는 EGT-CG가 4단계 만에 도달했고 앞의 방법은 문턱 부근에 머물렀다. 두 사례 모두 고전 수치 모사다. [1] 그림 2a, b',y+1)
y=section(y+5,'먼저 두 분자에서 최저 에너지 상태의 축퇴 여부와 초기 상태를 살핀다. 이어서 수소 분자의 55개 측정 묶음을 회로별로 나눈다. 마지막에는 측정으로 기울기를 구할 때와 고전적으로 미분할 때의 비용을 구분하고, 이동 폭을 정하려고 추가로 평가한 에너지도 센다.')
y=section(y+4,'필요한 근거는 회로별 게이트 수, 실제 표본 수와 폐기율, 반복마다 시험한 이동 폭, 장치와 고전 컴퓨터의 실행 기록이다. [1] 보충표 S1의 선 탐색 비용에는 기울기 추정용 호출이 빠져 있다. 공개된 최적화 코드만으로 당시의 총비용을 복원할 수는 없다.')
y=head(y+23,'02    '+a['plans'][1][0])
y=section(y,'불순물 모형은 관심 있는 궤도를 주변 환경과 연결해 다룬다. [6]에서 실제로 측정한 한 성분부터 시작해 [5]의 계산에 필요한 전자 전파와 차폐의 주파수별 응답까지 범위를 넓힌다. 측정 잡음을 바꿔 넣었을 때 에너지 틈이 열리는지에 대한 판단이 유지되는지 비교하는 방안을 제안한다.')
y=head(y+21,'외부 공유용 문안')
y=section(y,a['external'])
y=head(y+21,'다음 조사에서 확인할 자료')
for k,t in a['watch']:y=para(k+'    '+t,y,9.6,15.4,'K',slate)+3
end(5,y)
title(6,'근거    /    2026년 12월 16일 조사','판본과 근거를 확인한 범위')
y=para('Nature 계열 연구 목록 13개와 해설·리뷰 목록 5개를 대조했다. 새로 수신한 Nature Communications 안내의 스핀 결맞음 연구는 용액 속 분자 운동을 측정해 큐비트 제어 후보에서 제외했다.',136,10.2,16)
y=para('APS에서 PRL 12편, PRX 1편, PRB 17건(정정 2건 포함)을 추가로 확인했다. PRX Quantum 추가분은 없었다. PRB 114권 31–36호의 240건을 대조했다. 논문 날짜는 온라인 공개일 기준이다.',y+4,10.2,16)
y=para('Artificial Intelligence Review 최신 50편 중 새 한 편은 영상 분류 등에 쓰는 희소 표현을 다뤘다. 11월 12일 양자 머신러닝 리뷰의 초록과 갱신 기록에서 표 15와 본문 차이에 대한 정정은 찾지 못했다.',y+4,10.2,16)
y=anchor(y,'AIR    Abu Zitar 등  /  10.1007/s10462-026-11744-x','https://link.springer.com/article/10.1007/s10462-026-11744-x')
y=head(y+18,'원논문과 비교 자료    /    제목과 DOI에 원문 연결')
for j,(auth,t,journal,identifier) in enumerate(refs,1):
 au=auth.split(',')[0]+' et al.'
 y=para('['+str(j)+']  '+au+'   '+t,y,9.5,12.7,'B',navy,url=doi(j))
 y=para(journal+'   '+identifier,y+1,9,12.6,'B',teal,url=doi(j))
 y=para(a['reading'][j-1],y+1,9.2,13,'K',slate)+6
y=head(y+9,'보충자료와 구현')
for x,l,u in [(L,'[1] 보충 노트 11','https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01425-6/MediaObjects/41534_2026_1425_MOESM1_ESM.pdf'),(L+105,'Qiboml v0.1.1','https://qibo.science/qiboml/stable/advanced/optimizers.html'),(L+205,'[4] 저자판 v2','https://arxiv.org/html/2607.06847v2'),(L+300,'[5] 저자판 v2','https://arxiv.org/html/2603.12336v2'),(L+395,'[7] GP-Tc 코드','https://github.com/ai-materials-institute/GP-Tc')]:
 text(x,y,l,9.5,'B',teal,url=u)
y=caption(y+21,'편집부가 원문과 산술을 대조했다. 원그림은 옮기지 않았다. 공개 코드를 실행하거나 실험을 재현하지 않았다. 작성·감수에 OpenAI Codex를 사용했고 별도 인적 감수는 없었다.')
end(6,y)
doc.save()
