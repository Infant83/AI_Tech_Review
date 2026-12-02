from pathlib import Path
import argparse
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser();ap.add_argument('--font',required=True);a=ap.parse_args()
out=Path(__file__).resolve().parents[1]/'artifacts/hubbard-map.png'
im=Image.new('RGB',(1800,540),'white');d=ImageDraw.Draw(im)
font=ImageFont.truetype(a.font,32);small=ImageFont.truetype(a.font,27)
navy='#17364b';teal='#247b83';pale='#e9f2f6'
def box(rect,lines):
 d.rounded_rectangle(rect,radius=18,fill=pale,outline=teal,width=3)
 x,y,x2,y2=rect;heights=48*len(lines);start=(y+y2-heights)/2
 for i,t in enumerate(lines):d.text(((x+x2)/2,start+i*48),t,font=font,fill=navy,anchor='mt')
def arrow(x1,y1,x2,y2):
 d.line((x1,y1,x2,y2),fill=teal,width=5);d.polygon([(x2,y2),(x2-20,y2-12),(x2-20,y2+12)],fill=teal)
box((35,165,470,365),['Untwisted ZnF2 bilayer','DFT: local stackings','Relax layer separation'])
box((570,165,1030,365),['Fit continuum model','Twist angle sets','moire band structure'])
box((1140,45,1760,235),['Lowest band: s orbital','Single-orbital Hubbard','U ~ 8t at 5.6 degrees'])
box((1140,300,1760,490),['Next two bands: px, py','Quarter-filled p doublet','Hartree-Fock: 2.4-4.6 degrees'])
arrow(470,265,565,265);d.line((1030,265,1080,265),fill=teal,width=5);d.line((1080,140,1080,395),fill=teal,width=5);arrow(1080,140,1135,140);arrow(1080,395,1135,395)
d.text((35,515),'Editorial schematic from reported model relations; not reproduced bands or data.',font=small,fill=navy,anchor='ls')
out.parent.mkdir(parents=True,exist_ok=True);im.save(out)
