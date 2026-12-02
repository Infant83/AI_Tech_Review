"""English labels for the preserved ideal H-phase-H educational calculation.

Uses the original layout, state-vector values and colors; accepts a licensed font
without storing an internal path. Never writes Korean assets.
"""
from pathlib import Path
import json
import argparse
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--font', type=Path, required=True, help='Licensed source font used for the original note')
font = parser.parse_args().font
fontManager.addfont(str(font))
plt.rcParams.update({'font.family': FontProperties(fname=font).get_name(),
                     'font.size': 12, 'axes.unicode_minus': False,
                     'svg.fonttype': 'path', 'svg.hashsalt': 'ATRL-TGate-English-20261202'})

H = np.array([[1,1],[1,-1]],dtype=complex)/math.sqrt(2)
zero = np.array([1,0],dtype=complex)
rows=[]
for deg in [0,45,90,180,270,360]:
    phase=np.diag([1,np.exp(1j*np.deg2rad(deg))])
    before=phase@H@zero
    after=H@before
    expected=(1+math.cos(math.radians(deg)))/2
    assert np.allclose(np.abs(before)**2,[.5,.5])
    assert abs(abs(after[0])**2-expected)<1e-12
    rows.append({'phase_degrees':deg,'before_final_H':[float(v) for v in np.abs(before)**2],
                 'after_final_H':[float(v) for v in np.abs(after)**2]})
stored=json.loads((OUT/'interference-values.json').read_text())
for actual, expected in zip(rows, stored):
    assert actual['phase_degrees']==expected['phase_degrees']
    for key in ['before_final_H','after_final_H']:
        assert np.allclose(actual[key],expected[key],atol=1e-12,rtol=0)

ink='#193f45'; muted='#536664'; teal='#236f73'; rust='#af502e'; line='#cfdbd5'; wash='#f3f5ee'
fig=plt.figure(figsize=(11.2,6.0),facecolor='#fbfaf5')
gs=fig.add_gridspec(2,2,height_ratios=[1,4],left=.075,right=.96,bottom=.13,top=.94,wspace=.37,hspace=.45)
top=fig.add_subplot(gs[0,:]);top.set_xlim(0,1);top.set_ylim(0,1);top.axis('off')
top.plot([.07,.93],[.44,.44],color=muted,lw=1.4,zorder=1)
top.text(.025,.44,r'$|0\rangle$',ha='left',va='center',color=ink,fontsize=14)
for x,label,width,color in [(.19,'H',.07,wash),(.43,'Phase φ',.14,'#e4ede7'),(.68,'H',.07,wash)]:
    patch=FancyBboxPatch((x-width/2,.17),width,.54,boxstyle='round,pad=0.015,rounding_size=0.04',facecolor=color,edgecolor=line,lw=1,zorder=2)
    top.add_patch(patch);top.text(x,.44,label,ha='center',va='center',color=ink,zorder=3)
top.text(.93,.72,'Measure 0 / 1',ha='right',color=ink)
top.text(.43,.95,'T gate: φ = 45°',ha='center',color=rust,fontsize=13)
top.text(.19,-.12,'Prepare superposition',ha='center',color=muted,fontsize=10)
top.text(.68,-.12,'Recombine amplitudes',ha='center',color=muted,fontsize=10)

phase_ax=fig.add_subplot(gs[1,0]);phase_ax.set_aspect('equal');phase_ax.axis('off')
a=np.linspace(0,2*np.pi,250)
phase_ax.plot(np.cos(a),np.sin(a),color=line,lw=1.2)
phase_ax.plot([-1.15,1.2],[0,0],color=line,lw=1)
phase_ax.plot([0,0],[-1.1,1.2],color=line,lw=1)
phase_ax.annotate('',xy=(1,0),xytext=(0,0),arrowprops={'arrowstyle':'->','color':muted,'lw':1.5})
t=math.pi/4
phase_ax.annotate('',xy=(math.cos(t),math.sin(t)),xytext=(0,0),arrowprops={'arrowstyle':'->','color':rust,'lw':2.5})
arc=np.linspace(0,t,60);phase_ax.plot(.43*np.cos(arc),.43*np.sin(arc),color=rust,lw=1.7)
phase_ax.text(.53,.19,'45°',color=rust,ha='center')
phase_ax.text(1.04,-.16,'Phase 0°',color=muted,ha='center',fontsize=10)
phase_ax.text(.68,.86,'Relative phase after T',color=ink,ha='center',fontsize=11)
phase_ax.text(0,-1.33,'Before final H: P(0) = P(1) = 50%',ha='center',color=ink,fontsize=11)
phase_ax.set_xlim(-1.35,1.4);phase_ax.set_ylim(-1.45,1.3)
phase_ax.set_title('A relative phase appears',loc='left',pad=10,color=ink,fontsize=14)

ax=fig.add_subplot(gs[1,1]);ax.set_facecolor('#fbfaf5')
degrees=np.linspace(0,180,361);prob=(1+np.cos(np.deg2rad(degrees)))/2
ax.plot(degrees,prob*100,color=teal,lw=2.5)
for deg,label,dy in [(0,'0° · 100%',-18),(45,'T · 85.4%',17),(90,'90° · 50%',15),(180,'180° · 0%',15)]:
    p=(1+math.cos(math.radians(deg)))/2*100
    ax.scatter([deg],[p],s=48,color=rust if deg==45 else teal,zorder=4)
    ax.annotate(label,(deg,p),xytext=(0,dy),textcoords='offset points',ha='center',color=ink,fontsize=10)
ax.set_xlim(-10,190);ax.set_ylim(-8,112)
ax.set_xticks([0,45,90,135,180]);ax.set_yticks([0,25,50,75,100])
ax.set_xlabel('Added relative phase φ (degrees)',labelpad=9,color=ink)
ax.set_ylabel('Probability of measuring 0 (%)',labelpad=9,color=ink)
ax.grid(axis='y',color=line,lw=.7);ax.set_axisbelow(True)
ax.spines[['top','right']].set_visible(False)
for name in ['left','bottom']:ax.spines[name].set_color(line)
ax.tick_params(colors=muted,length=0,pad=7)
ax.set_title('The final H changes probabilities',loc='left',pad=14,color=ink,fontsize=13)
fig.text(.075,.035,'Ideal one-qubit educational calculation · P(0) = [1 + cos(φ)] / 2 · state-vector check',fontsize=10,color=muted)
fig.savefig(OUT/'t-gate-interference-en.png',dpi=180,facecolor=fig.get_facecolor())
fig.savefig(OUT/'t-gate-interference-en.svg',facecolor=fig.get_facecolor(),metadata={'Date':None})
# Matplotlib emits trailing blanks in path data; normalize source whitespace.
svg_path=OUT/'t-gate-interference-en.svg'
svg_path.write_text('\n'.join(line.rstrip() for line in svg_path.read_text().splitlines())+'\n')
fig.canvas.draw()
renderer=fig.canvas.get_renderer()
texts=[obj for obj in fig.findobj(matplotlib.text.Text) if obj.get_visible() and obj.get_text()]
failures=[]
for obj in texts:
    box=obj.get_window_extent(renderer)
    if box.x0<0 or box.y0<0 or box.x1>fig.bbox.width or box.y1>fig.bbox.height:
        failures.append(obj.get_text())
assert not failures, failures
print('Verified state-vector probabilities; saved educational diagram.')
