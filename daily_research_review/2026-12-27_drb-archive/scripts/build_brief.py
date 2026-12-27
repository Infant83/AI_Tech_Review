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
os.environ['SOURCE_DATE_EPOCH'] = str(1798382400)
doc=canvas.Canvas(args.output,pagesize=A4,invariant=True,pageCompression=1,initialFontName='K')
doc.setTitle('Daily Research Brief | '+a['date']+' | '+a['title']);doc.setAuthor('Agentic Tech Review Letters');doc.setCreator('ATRL Editorial');doc.setSubject('보조 큐비트의 대칭성과 장거리 양자 상태 전송')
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
 rect(0,0,W,5,teal);text(L,34,'ATRL',14,'B',navy);text(L+51,34,'DAILY RESEARCH BRIEF',9.4,'B',teal);text(R,34,'2026. 12. 27     /     RESEARCH     '+str(n).zfill(2),8.6,'B',slate,'right');line(L,46,R,46)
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
title(1,'핵심 요약    /    양자 정보와 장거리 상호작용',a['title'])
y=139
for p in a['summary']:y=section(p,y)+7
y=head(y+9,'보조 큐비트에 거는 조건이 다른 네 이론 연구')
y=grid(y-3,[99,122,A-221],['연구','출발 조건','방법과 결과'],a['comparison'],9.7)
y=caption(y+13,'거리 지수 α는 거리 r인 두 자리의 결합 세기 상한이 1/r^α에 비례할 때의 지수다. 위의 두 PRX 결과는 서로 다른 지수 범위의 예다. 같은 장치에서 측정한 속도 차이를 뜻하지 않는다.')
y=box('우선 기획   /   '+a['plans'][0][0]+'  ·  '+a['plans'][0][2],y+12)
y=caption(y+4,'2026년 12월 27일 조사   /   24일에 선별을 보류했던 [1]을 자세히 읽었다. 25–27일 APS 네 저널에서 추가 발행분을 확인하지 못했다. Nature 계열과 Artificial Intelligence Review는 공식 목록에 접근하지 못해 일부 자료만 대조했다.')
end(1,y)
title(2,'01    /    상태를 보존하며 한 자리를 비우기    ·    [1, 2]','세 큐비트의 정보를 두 자리에 담는 법')
y=section('세 큐비트가 모두 같은 순수 상태에 있다. 어떤 상태인지는 모른다. 세 자리를 서로 바꿔도 상태가 달라지지 않는다는 사실만으로 세 자리 중 하나를 0으로 만들 수 있을까?',139)
y=para('세 자리를 0과 1로 적으면 문자열이 여덟 개다. 이 중 001, 010, 100은 자리만 뒤바뀐 경우다. 세 자리를 맞바꿔도 상태가 같으려면 이 세 문자열의 복소 진폭이 서로 같아야 한다. 011, 101, 110도 마찬가지다.',y+6)
y=head(y+16,'1이 몇 개인가에 따라 네 가지로 나뉜다')
y=grid(y-3,[73,213,A-286],['1의 수','같은 진폭을 갖는 문자열','두 자리의 부호 예시'],[['0개','000','00'],['1개','001, 010, 100','01'],['2개','011, 101, 110','10'],['3개','111','11']],10.3)
y=caption(y+14,'리뷰 재구성   /   [1] 부록 B의 대칭 부분공간. 각 행은 그 문자열들을 같은 비중으로 더해 길이를 1로 맞춘 하나의 기저 상태다. 오른쪽은 기저를 구별하는 편집부의 부호 예시다. 행을 고르거나 1의 개수를 측정하지 않는다.')
y=head(y+19,'남은 한 자리는 왜 항상 0일까')
y=para('대칭 부분공간의 네 기저를 두 큐비트의 네 기저에 하나씩 대응시키고 마지막 큐비트는 언제나 0으로 두자. 서로 직교하는 네 상태를 옮기는 연산은 가역적으로 만들 수 있다. 네 상태의 중첩도 상대 위상을 잃지 않고 옮겨진다. 어떤 순수 상태를 세 번 준비했는지 알아낼 필요가 없다.',y)
y=box('적용 조건   /   같은 순수 상태를 세 번 준비하면 충분하다. 더 일반적으로는 한 묶음의 상태가 대칭 부분공간 안에만 있으면 된다. 임의의 세 큐비트에는 여덟 차원이 모두 필요할 수 있어 두 자리로 압축할 수 없다.',y+9)
end(2,y)
title(3,'02    /    사슬 위의 양자 상태 전송    ·    [1, 2]','1번의 정보가 10번에 도착하기까지')
y=section('목적지인 10번도 처음에는 보조 큐비트다. 1번은 건드리지 않고 나머지 아홉 자리를 세 개씩 끊는다. 각 묶음을 대칭 부분공간에 준비했다면, 앞에서 본 연산으로 맨 오른쪽 자리가 0이 된다.',139)
u=y+11
rect(L,u,A,179,blue,5)
xpos=lambda i: L+34+49*(i-1)
for b in (2,5,8):
 x=xpos(b)-21;rect(x,u+29,140,47,white,6)
 text(x+70,u+19,'묶음 '+str((b+1)//3),9.4,'B',teal,'center')
 arrow(x+70,u+80,x+70,u+102,slate)
for i in range(1,11):
 x=xpos(i);q=i in (4,7,10)
 text(x,u+46,str(i),9.1,'B',slate,'center')
 dots(x,u+62,7,orange if i==1 else teal)
 if i in (1,4,7):line(x+12,u+124,xpos(i+3)-12,u+124,teal,1.8)
 dots(x,u+124,12 if q or i==1 else 5,orange if i==1 else teal if q else slate)
 if q or i==1:text(x,u+128,'0' if q else 'ψ',11,'B',white,'center')
text(L+15,u+162,'주황  ·  입력       청록  ·  전송에 쓸 세 자리       작은 점  ·  보조 정보가 남은 여섯 자리',9.7,'B',navy)
y=caption(u+195,'편집부 개념도   /   [1] 부록 B의 그림 4 계산 조건. 위는 압축 전, 아래는 압축 후다. 선은 전송에 쓰는 자리의 간격만 보여 준다. 실제 장치 배선이나 시간을 표시하지 않았다.')
y=head(y+18,'네 자리에 걸쳐 하나의 상태를 보낸다')
y=para('연구진은 1번과 4번에 입력의 두 진폭을 나누어 부호화하고, 7번과 10번에는 두 자리가 함께 0이거나 함께 1인 중첩을 만든다. 양쪽 묶음 사이의 결합으로 상대 위상을 바꾸고 부호화를 풀면 10번에서 처음의 상태를 얻는다. 이 과정에 쓰는 다중 큐비트 얽힘을 GHZ 상태라고 한다.',y)
y=para('거리가 세 배가 되면 쓸 수 있는 결합 세기는 원래의 1/3^α로 줄어든다. 그래도 세 칸이라는 간격이 일정하면 사슬 길이에 따른 시간 증가율은 유지된다. 압축에 드는 시간이나 약해진 결합 때문에 같은 길이에서 실제 소요 시간은 달라질 수 있다.',y+7)
y=box('편집부 계산   /   세 묶음이 각각 4차원이므로 허용 공간은 4 × 4 × 4 = 64차원이다. 아홉 자리가 모두 0인 한 상태만 요구하면 1차원, 아무 상태나 허용하면 512차원이다. 이 비율로 성공 확률을 계산할 수는 없다.',y+7)
end(3,y)
title(4,'03    /    전송이 가능하려면    ·    [1] 그림 4','두 연산의 순서를 바꾸면 무슨 일이 생길까')
y=section('전송이 끝난 뒤 열째 자리에서 읽는 값은 첫째 자리의 입력에 민감해야 한다. 이 관계를 알아보려면 열째 자리의 측정 연산을 시간상 처음으로 되돌려 표현하고, 첫째 자리에 가하는 연산과 순서를 바꿔 본다. 두 순서의 차이를 교환자라고 한다.',139)
w=360;h=w*1212/1600
img=str(root/'artifacts'/'15lg-dl56-fig4.png');x=(W-w)/2;y+=6
doc.drawImage(img,x,H-y-h,w,h)
y=caption(y+h+20,'[1] T. Upadhyaya, Y. Hong, T. C. Mooney, A. V. Gorshkov, Phys. Rev. Lett. 137, 260802 (2026), Fig. 4. 출판판 전체를 비율에 맞춰 축소하고 한국어 설명을 덧붙였다. 원제는 7쪽 [1]에 수록했다.')
text(L,y+1,'10.1103/15lg-dl56',9.4,'B',teal,url=doi(1))
text(L+103,y+1,'CC BY 4.0',9.4,'B',teal,url='https://creativecommons.org/licenses/by/4.0/')
text(L+179,y+1,'저자 계산 코드',9.4,'B',teal,url='https://github.com/tweshu/robust-quantum-state-transfer')
y=head(y+30,'초록색 점선이 파란색 점선보다 높은 이유')
y=para('세로축은 교환자의 크기를 나타내는 정규화된 p-노름이다. 가로축은 크기를 집계하는 방식에 쓰이는 1/p로, 로그 눈금이다. 두 축 모두 단위가 없다. 왼쪽에서는 가장 강한 영향이 두드러지고, 오른쪽 끝인 p = 2에서는 전체에 걸친 제곱평균의 제곱근을 본다.',y)
y=para('파란색은 아홉 자리를 모두 0으로 준비하는 방식, 초록색은 세 자리씩 압축하는 방식이다. 실선은 저자들의 수치 계산이고 점선은 정확한 전송에 필요한 최솟값의 하한이다. 더 넓은 공간에서 전송을 보장하려면 더 많은 방향에서 입력의 영향이 드러나야 한다.',y+5)
y=box('편집부 산술 대조   /   p = 2일 때 점선의 높이는 2 × √(허용 차원 / 512)다. 허용 차원이 1이면 약 0.088, 64면 약 0.707이다. 이 수치는 전송에 걸린 시간이나 충실도가 아니다.',y+5)
end(4,y)
title(5,'04    /    준비 조건과 속도    ·    [1–4]','어디까지 냉각하면 충분할까')
y=section('거의 언제나 0이 나오는 큐비트를 준비했다고 하자. 세 자리 중 한 곳이 들떠 001이 되는 경우가 드물게라도 생긴다. 001 하나만으로는 세 자리를 서로 바꿔도 같은 상태가 되지 않는다. 이 차이가 완벽한 전송을 요구할 때는 결정적이다.',139)
y=head(y+15,'아주 드문 경우까지 포함할 때')
y=para('각 자리에서 0과 1이 모두 나올 확률이 있고 열상태를 독립적으로 준비하면, 아홉 자리의 512가지 문자열 모두에 확률이 배정된다. 모든 입력을 오차 없이 보내려면 단 하나의 드문 경우에도 실패해선 안 된다. 그래서 이 조건에서는 보조계가 어떤 상태이든 전송할 수 있어야 한다. [1, 보충자료 S1]',y)
y=head(y+16,'작은 오차를 받아들일 때')
y=para('같은 저자들은 2월의 전송 논문 초고와 12월의 출판 사이에 별도 원고를 공개했다. 외부와 얽힌 입력까지 포함해 실제 전송과 이상적인 전송이 가장 많이 달라지는 경우를 따진다. 두 채널의 차이를 나타내는 다이아몬드 노름의 절반을 정해 둔 오차 이하로 제한한다. [4]',y)
y=para('핵심은 0과 1이 나올 확률의 차이다. 이 차이가 사슬을 늘려도 일정한 양수라면, 여러 자리에 흩어진 편향을 한 곳에 모아 그 자리를 거의 0으로 만들 수 있다. 저자들의 일차원 모형에서 1 < α < 2일 때 이 준비와 전송을 합친 시간의 상한은 사슬 길이의 로그를 거듭제곱한 꼴이다. [4]',y+7)
y=head(y+17,'거리가 달라지면 결합도 달라진다')
y=grid(y-3,[110,A-110],['초기화한 자리','정확한 전송을 위한 두 가지 설계  /  [1] 그림 3과 5'],[
['양쪽 끝에 모음','각 끝에서 여러 자리를 얽은 뒤 양쪽 묶음 사이의 모든 쌍이 함께 위상을 바꾸게 한다. 거리가 멀어 약해진 결합을 많은 쌍이 보완한다.'],
['일정한 간격','준비된 자리만 골라 짧은 사슬처럼 쓴다. 간격이 넓어지면 그만큼 한 단계에 쓸 수 있는 결합도 약해진다.']],9.8)
y=box('두 배치의 준비된 자리 수를 맞춰 비교한 논문 예에서는 양 끝을 쓰는 방법이 빠르다. 각 배치에서 가능한 가장 빠른 방법을 모두 찾은 것은 아니다. 열상태 원고도 실제 장치의 냉각 시간이나 제어 오차를 측정하지 않았다.',y+13)
end(5,y)
title(6,'리뷰 기획    /    독자와 검증할 질문',a['plans'][0][0])
y=para(a['plans'][0][1]+'를 위한 기획이다. '+a['plans'][0][2],139,11,18)
y=head(y+17,'한 장치에서 두 배치를 비교하려면')
y=grid(y-4,[93,A-93],['구성','확인할 근거와 비교 조건'],[
['1   전송 경로','두 방식에서 동시에 결합할 수 있는 큐비트 쌍을 표시한다. [1–3]'],
['2   준비 비용','같은 거리 지수에서 두 배치의 결합 세기와 준비·복호화 시간을 비교한다. [1]'],
['3   열과 오차','들뜸 확률과 자리 간 상관을 따로 측정한 자료를 찾는다. 허용 오차를 고정한 뒤 준비 시간을 포함해 이웃 교환보다 빨라지는 길이가 있는지 묻는다. [4]']],9.8)
y=head(y+18,'두 번째 기획   /   '+a['plans'][1][0])
y=para(a['plans'][1][1]+'를 위해 양자 기계학습 리뷰 [5]의 표 11·21을 원논문 [6]의 표 1까지 따라갔다. 연구진은 수소 분자의 여러 시험 결합 길이에서 얻은 바닥상태 에너지 오차를 더한 뒤 네 번의 초기화에 걸쳐 평균과 표준편차를 냈다.',y)
y=para('같은 학습 결합 길이를 쓴 4큐비트·32변수 Qiskit 모의실험에서 중간 측정을 썼을 때 0.1178 ± 0.1061, 뺐을 때 2.2755 ± 0.0677이었다. 한 지점의 평균 오차나 고전 모델 대비 성능으로 읽을 수 없다. 원자료에서 평가 지점 수와 각 잔차를 확인하는 것이 다음 과제다.',y+6)
y=head(y+14,'외부 공유용 문안')
y=box(a['share'],y-4)
y=head(y+14,'다음 조사에서 확인할 자료')
y=grid(y-5,[90,A-90],['주제','후속 확인'],a['watch'],9.5)
end(6,y)
title(7,'참고문헌    /    2026년 12월 27일 기준','원논문과 검증 범위')
y=para('APS 네 저널의 최근 목록과 고정호를 비교했다. Nature 계열의 검색 색인과 Artificial Intelligence Review의 기존 자료를 보완해 읽었다. 12월 23일 이후 두 저널군의 목록에는 확인하지 못한 구간이 남아 있다.',136,10,15.5)+12
links=['https://journals.aps.org/prl/abstract/10.1103/15lg-dl56','https://journals.aps.org/prx/abstract/10.1103/PhysRevX.11.031016','https://journals.aps.org/prx/abstract/10.1103/PhysRevX.10.031009','https://arxiv.org/html/2608.19315v1','https://api.crossref.org/works/10.1007/s10462-026-11744-x','https://www.mdpi.com/1099-4300/22/8/828']
for j,(authors,name,jr,identifier) in enumerate(refs,1):
 url=links[j-1]
 line(L,y-6,R,y-6);text(L,y+6,f'[{j}]',9.7,'B',teal,url=url)
 y=para(f'{authors}, {name}, {jr}.  {identifier}',y+6,9.45,13.8,'K',navy,L+24,A-24,url=url)
 y=para(a['reading'][j-1],y+2,9.6,14.6,'K',teal,L+24,A-24)+13
y=head(y+8,'판본과 근거')
y=para('그림 4의 대칭 방식 하한에 쓰인 지수에서 2월 원고의 L + 1이 출판판에서는 L − 1로 바뀌었다. 출판판과 저자의 계산 코드가 일치한다. 4쪽의 산술 대조는 출판판을 따랐다. L은 전체 자리 수다.',y,9.8,15.2)
y=caption(y+6,'[1]의 저자가 4월에 발표한 세미나 소개는 연구 배경으로만 참조했다. 편집부(AEDAUT)가 집필하고 별도 AI가 한영 원고와 PDF를 교차 감수했다. 별도의 인적 감수나 실험 재현은 없었다.')
for i,(t,u) in enumerate([('2월 저자본','https://arxiv.org/html/2602.22312v1'),('출판판 보충자료','https://journals.aps.org/prl/supplemental/10.1103/15lg-dl56'),('QuICS 세미나','https://quics.umd.edu/events/robustness-runtime-tradeoff-quantum-state-transfer'),('[6] 저자본','https://arxiv.org/abs/1912.06184v5')]):
 text(L+123*i,y+10,t,9.4,'B',teal,url=u)
end(7,y+16)
doc.save()
