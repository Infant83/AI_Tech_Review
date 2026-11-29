"""Original explanatory diagram, not a reproduction of a source figure."""
from pathlib import Path
import json, argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
T=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--font',type=Path,required=True);args=ap.parse_args()
fp=FontProperties(fname=str(args.font))
fig,ax=plt.subplots(figsize=(10.6,4.4),dpi=180)
fig.patch.set_facecolor('white');ax.set_xlim(0,10.6);ax.set_ylim(0,4.4);ax.axis('off')
def text(x,y,s,size=11,color='#17364b',ha='center'):
 ax.text(x,y,s,fontproperties=fp,fontsize=size,color=color,ha=ha,va='center',linespacing=1.55)
def box(x,y,w,h,s,fc='#e9f2f6'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.12',linewidth=1,edgecolor='#b2cbd2',facecolor=fc));text(x+w/2,y+h/2,s)
def arrow(a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=14,color='#247b83',linewidth=1.4))
text(.15,4.1,'고정 시간 채널 U(t)의 학습',14,ha='left')
box(.2,2.65,2.6,.95,'무작위 곱상태 입력\n미지 동역학 → Pauli 측정')
box(3.65,2.65,2.6,.95,'국소 연산자 U†OU\n지지집합 탐색 → 계수 학습')
box(7.1,2.65,3.0,.95,'국소 표현을 전역 채널로\n묶고 회로로 구성')
arrow((2.95,3.12),(3.46,3.12));arrow((6.42,3.12),(6.92,3.12))
text(4.95,2.0,'국소 cluster 압축 + 중요한 항의 구조 학습',12)
box(.2,.45,4.4,.9,'전역 오차 $\\epsilon$을 위한 국소 정밀도\n대략 $\\epsilon/n$  ·  $M = O(\\log(n/\\epsilon))$',fc='#f1f7f7')
box(5.2,.45,4.9,.9,'해밀토니안 H의 계수 식별은 별도 목표\n한 시간의 작용을 배워도 H의 유일성을 뜻하지 않는다',fc='#f5f4ef')
fig.savefig(T/'artifacts/local-to-global.png',bbox_inches='tight',pad_inches=.12)
plt.close(fig)
facts={'type':'original_review_conceptual_diagram','source_doi':'10.1038/s41534-026-01422-9','edition':'Article in Press2026-11-28','basis':['mainFig1-2','mainEq4-12','mainMethods','SI Lemma3'], 'reproduction':False,'data_or_curves_generated':False,'arrow_meaning':'measurement, learning and construction order','scope':'K=1 is used for unrestricted constant-time lattice example; see report for multi-stage constraints','source_license':'CC BY-NC-ND4.0; original figure not copied','our_changes':'Independent layout and words describing reported computational relations'}
(T/'artifacts/figure-data.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2))
print('original diagram written')
