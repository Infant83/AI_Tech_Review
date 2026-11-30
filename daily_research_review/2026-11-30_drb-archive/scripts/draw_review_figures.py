"""Replot the authors' published numeric table; no Hamiltonian calculation."""
from pathlib import Path
import argparse,csv,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
T=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--font',type=Path,required=True);a=p.parse_args()
f=FontProperties(fname=str(a.font));rows=list(csv.DictReader((T/'artifacts/ge-splitting.csv').open()))
fig,ax=plt.subplots(figsize=(9,4.1),dpi=180)
for xi in [100,125,150,175,200]:
 q=[r for r in rows if int(r['xi_nm'])==xi]
 ax.plot([float(r['x_Si_percent'])for r in q],[float(r['splitting_GHz'])for r in q],marker='o',markersize=3,lw=1.2,label=rf'$\xi={xi}$ nm')
ax.set_xlabel('하부 장벽의 Si 함량 x (%)',fontproperties=f,fontsize=11)
ax.set_ylabel(r'Andreev spin splitting $\Delta E/h$ (GHz)',fontsize=11)
ax.set_xlim(0,10);ax.set_ylim(bottom=0);ax.legend(ncol=2,fontsize=9);ax.grid(alpha=.2)
fig.tight_layout();fig.savefig(T/'artifacts/ge-strain-data.png',bbox_inches='tight');plt.close(fig)
print('replotted105publishedpoints')
