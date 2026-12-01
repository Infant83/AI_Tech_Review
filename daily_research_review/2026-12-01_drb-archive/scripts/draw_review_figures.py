"""Build an editorial schematic and optionally crop the attributed APS figures.

The schematic contains no simulated or reconstructed experimental data.
Source: Liu et al., doi:10.1103/f66n-c6sm; author manuscript
arXiv:2511.22066v1, Eqs. (4)-(10). Original manuscript panels are not reused.
"""
from pathlib import Path
import argparse
from PIL import Image, ImageDraw, ImageFont

TOPIC = Path(__file__).resolve().parents[1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', type=Path, required=True)
    ap.add_argument('--source-pdf', type=Path)
    a = ap.parse_args()
    out = TOPIC / 'artifacts'
    out.mkdir(exist_ok=True)
    im = Image.new('RGB', (1800, 650), 'white')
    d = ImageDraw.Draw(im)
    fonts = {s: ImageFont.truetype(str(a.font), s) for s in [26, 30, 34, 39, 43]}
    navy, teal, ink = '#17364b', '#247b83', '#263640'
    def text(x, y, t, size=34, color=ink):
        d.text((x, y), t, font=fonts[size], fill=color)
    def box(rect, fill):
        d.rounded_rectangle(rect, radius=20, fill=fill, outline='#cfdae0', width=3)
    def arrow(points):
        d.line(points, fill=teal, width=6)
        x, y = points[-1]
        d.polygon([(x, y), (x-20, y-12), (x-20, y+12)], fill=teal)
    text(45, 26, 'Two contributions to valley coupling', 43, navy)
    text(45, 84, 'Editorial schematic based on the author manuscript v1; not to scale', 26)
    box((45, 162, 580, 302), '#e9f2f6')
    text(72, 182, 'Interface coupling', 39, navy)
    text(72, 242, 'Large momentum transfer: 2 k0', 30)
    box((45, 365, 580, 505), '#e6f3ef')
    text(72, 386, 'Strain-enabled channel', 39, teal)
    text(72, 445, 'Small momentum transfer: 2 k1', 30)
    arrow([(583, 232), (650, 232), (650, 325), (705, 325)])
    arrow([(583, 435), (650, 435), (650, 325), (705, 325)])
    box((710, 229, 1195, 425), '#f1f4f5')
    text(745, 252, 'Complex amplitude U_V', 34, navy)
    text(745, 318, 'E_VS = 2 |U_V|', 39, teal)
    text(745, 377, 'Two low-lying valley states', 26)
    arrow([(1198, 326), (1285, 326)])
    d.line((1330, 225, 1698, 225), fill=navy, width=6)
    d.line((1330, 425, 1698, 425), fill=navy, width=6)
    text(1350, 170, 'E0 + |U_V|', 34)
    text(1350, 443, 'E0 - |U_V|', 34)
    d.line((1740, 225, 1740, 425), fill=teal, width=4)
    d.line((1724, 225, 1754, 225), fill=teal, width=4)
    d.line((1724, 425, 1754, 425), fill=teal, width=4)
    text(1330, 295, 'Valley splitting', 34, teal)
    text(45, 561, 'The amplitudes interfere: weak strain can initially reduce the splitting.', 30)
    im.save(out / 'si-valley-concept.png')
    if a.source_pdf:
        import fitz
        doc = fitz.open(a.source_pdf)
        for n, rect, name in [
            (7, (310, 382, 565, 650), 'matchgate-fig2.png'),
            (8, (313, 43, 566, 222), 'matchgate-fig4.png'),
        ]:
            doc[n-1].get_pixmap(matrix=fitz.Matrix(4, 4), clip=fitz.Rect(rect)).save(out/name)

if __name__ == '__main__':
    main()
