"""Generate the four web variants of each editorial graphic for the spin review.

Ademi et al., doi:10.1038/s41565-026-02319-6. Figure 3 is a worked
example; Figure 5 uses the point estimates in Supplementary Table 3;
Figure 2 separates the reported transfers from a Methods Eq. (2) calculation.
No traced curves, fitted parameters or sampled pixels are used.
"""
from html import escape
from math import cos, radians, sin
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / 'figures'
INK, MUTED, TEAL, CLAY = '#102e46', '#3a5567', '#00645e', '#993e20'
GRID, MINT, PAPER, WHITE = '#c2d3d9', '#e0f1ee', '#f5f9fa', '#ffffff'
BELL = (('Ψ+', 67.1, 92.2), ('Ψ−', 64.7, 88.2),
        ('Φ+', 63.0, 85.5), ('Φ−', 61.1, 82.5))
FREQ_DIFF_MHZ = 1   # Assumed, for the example only.
DRIVE_MHZ = 50
PERIODS = 2.75


class Chart:
    def __init__(self, mobile, en, height, title):
        self.w = 360 if mobile else 860
        self.h = height
        self.mobile = mobile
        self.en = en
        label = escape(title, quote=True)
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{height}" '
            f'viewBox="0 0 {self.w} {height}" role="img" aria-label="{label}">',
            f'<title>{label}</title>',
            '<style>text{font-family:ReviewSans,ReviewSymbols,ReviewMath,Arial,sans-serif;'
            'font-variant-numeric:tabular-nums}</style>',
        ]
        self.box(0, 0, self.w, height, PAPER)

    def label(self, x, y, content, size, color=INK, bold=False, anchor='start'):
        self.items.append(
            f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" fill="{color}">{escape(str(content))}</text>')

    def line(self, x, y, x2, y2, color=GRID, width=1, dash='none'):
        self.items.append(
            f'<line x1="{x:g}" y1="{y:g}" x2="{x2:g}" y2="{y2:g}" stroke="{color}" '
            f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def box(self, x, y, w, h, fill):
        self.items.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"/>')

    def circle(self, x, y, r, fill, stroke='none', width=1):
        self.items.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="{width}"/>')

    def save(self, number):
        variant = 'mobile' if self.mobile else 'desktop'
        suffix = '_en' if self.en else ''
        path = OUTPUT / f'fig{number}_{variant}{suffix}.svg'
        path.write_text('\n'.join(self.items + ['</svg>', '']), encoding='utf-8')


def phase(mobile, en):
    c = Chart(mobile, en, 302 if mobile else 365,
              'At a 1 MHz frequency difference, the relative phase reaches 90° in 250 ns.'
              if en else '두 기준의 주파수 차이가 1 MHz이면 250 ns 뒤에 위상차가 90°가 된다.')
    left = 16 if mobile else 30
    c.label(left, 30 if mobile else 43, 'Relative phase of the two frames' if en else '두 기준의 위상차',
            18 if mobile else 26, INK, True)
    c.label(left if mobile else 830, 63 if mobile else 43, 'Δφ = 2π · Δf · t',
            18 if mobile else 26, TEAL, True, 'start' if mobile else 'end')
    c.label(c.w-left if mobile else left, 63 if mobile else 78,
            ('Assume ' if en else '') + f'Δf = {FREQ_DIFF_MHZ} MHz' + ('' if en else ' 가정'),
            15 if mobile else 20, MUTED, False, 'end' if mobile else 'start')
    c.label(c.w/2 if mobile else 830, 98 if mobile else 78,
            'Time t since alignment' if en else '두 기준을 맞춘 뒤 경과 시간 t',
            14 if mobile else 20, MUTED, False, 'middle' if mobile else 'end')
    y, r = (157, 41) if mobile else (181, 73)
    for i, ns in enumerate((0, 125, 250)):
        x = (65 + 115*i) if mobile else (160 + 270*i)
        deg = 360 * FREQ_DIFF_MHZ * ns / 1000
        a = radians(deg)
        c.circle(x, y, r, WHITE, '#829da8', 1.5)
        if deg:
            s = r * .77
            c.items.append(f'<path d="M{x} {y} h{s:g} A{s:g} {s:g} 0 0 0 '
                           f'{x+s*cos(a):g} {y-s*sin(a):g} Z" fill="#bde3db"/>')
        for angle in (0, 90, 180, 270):
            dx, dy = cos(radians(angle)), -sin(radians(angle))
            c.line(x+r*.88*dx, y+r*.88*dy, x+r*dx, y+r*dy, MUTED, 1.5)
        c.line(x, y, x+r*.83, y, CLAY, 5 if mobile else 7)
        ex, ey = x + r*.74*cos(a), y - r*.74*sin(a)
        c.line(x, y, ex, ey, TEAL, 3 if mobile else 4)
        c.circle(ex, ey, 4.5 if mobile else 6, TEAL)
        c.circle(x, y, 2.5 if mobile else 4, INK)
        c.label(x, 221 if mobile else 283, f'{ns} ns', 15 if mobile else 20, INK, False, 'middle')
        c.label(x, 250 if mobile else 315, f'{deg:g}°', 23 if mobile else 27, TEAL, True, 'middle')
    baseline = 281 if mobile else 343
    start = 24 if mobile else 208
    c.line(start, baseline, start+22, baseline, TEAL, 3)
    c.circle(start+22, baseline, 4, TEAL)
    c.label(start+33, baseline+5, 'Source frame' if en else '출발지 기준', 14 if mobile else 18, TEAL, True)
    start = 181 if mobile else 447
    c.line(start, baseline, start+22, baseline, CLAY, 5)
    c.label(start+31, baseline+5, 'Destination frame' if en else '도착지 기준', 14 if mobile else 18, CLAY, True)
    c.save(3)


def bell(mobile, en):
    values = ', '.join(f'{state} {raw:.1f}% / {corrected:.1f}%' for state, raw, corrected in BELL)
    c = Chart(mobile, en, 369 if mobile else 398,
              ('Bell-state fidelity, raw / corrected. ' if en else '벨 상태 충실도, 보정 전 / 보정 후. ') + values)
    c.label(16 if mobile else 30, 30 if mobile else 43,
            'Bell-state fidelity (%)' if en else '벨 상태 충실도 (%)', 19 if mobile else 26, INK, True)
    radius = 5 if mobile else 7
    y = 58 if mobile else 36
    for corrected, x in enumerate((24, 161) if mobile else (498, 647)):
        color = CLAY if corrected else TEAL
        c.circle(x, y, radius, WHITE if corrected else color, color, 2.5)
        text = ('Raw', 'Corrected') if en else ('보정 전', '보정 후')
        c.label(x+(14 if mobile else 18), y+(5 if mobile else 7), text[corrected],
                15 if mobile else 21, color, True)
    left, right, top, step = (51, 337, 104, 55) if mobile else (100, 814, 99, 62)
    bottom = top + 4*step

    def scale(pct):
        return left + (right-left)*(pct-40)/60

    c.box(left, top, right-left, bottom-top, WHITE)
    c.box(left, top, scale(50)-left, bottom-top, '#e6eef1')
    c.label(scale(50)+8, top-11, 'Separable bound 50%' if en else '분리 가능한 상태의 상한 50%',
            14 if mobile else 19, MUTED, True)
    for tick in range(40, 101, 10):
        bound = tick == 50
        x = scale(tick)
        c.line(x, top-19 if bound else top, x, bottom, MUTED if bound else GRID,
               2 if bound else 1, '5 4' if bound else 'none')
        c.label(x, bottom+(25 if mobile else 30), tick, 14 if mobile else 19,
                INK if bound else MUTED, bound, 'middle')
    c.line(left, bottom, right, bottom, MUTED, 1.5)
    for row, (state, raw, corrected) in enumerate(BELL):
        y = top + (row+.5)*step
        c.label(left-(10 if mobile else 24), y+(6 if mobile else 8), state,
                17 if mobile else 23, INK, True, 'end')
        for after, value in enumerate((raw, corrected)):
            x = scale(value)
            color = CLAY if after else TEAL
            c.circle(x, y, radius, WHITE if after else color, color, 2.5)
            c.label(x, y-(11 if mobile else 14), f'{value:.1f}', 15 if mobile else 20,
                    color, True, 'middle')
    c.save(5)


def times(mobile, en):
    lane_ns = PERIODS / DRIVE_MHZ * 1000
    c = Chart(mobile, en, 304 if mobile else 304,
              'Reported one-way transfers of 6.7 μs and 105 ns. Calculated fast lane drive of 55 ns.'
              if en else '보고된 편도 이동 시간은 6.7 μs와 105 ns, 계산한 고속 통로 구동 시간은 55 ns.')
    left = 16 if mobile else 30
    c.label(left, 31 if mobile else 42, 'One-way transfer from D3 to D4' if en else 'D3에서 D4까지 편도 이동 시간',
            18 if mobile else 26, INK, True)
    c.line(left, 48 if mobile else 62, c.w-left, 48 if mobile else 62, MUTED, 1.5)
    for i, (name, freq, duration) in enumerate((
            ('Slow transfer' if en else '저속 이동', '0.5 MHz', '6.7 μs'),
            ('Fast transfer' if en else '고속 이동', f'{DRIVE_MHZ} MHz', '105 ns'))):
        y = (79+i*72) if mobile else (106+i*65)
        c.label(left, y, name, 16 if mobile else 21, INK, True)
        c.label(left if mobile else 366, y+24 if mobile else y, freq, 15 if mobile else 21, MUTED)
        c.label(c.w-left, y+15 if mobile else y+4, duration,
                27 if mobile else 34, TEAL if i else INK, True, 'end')
        if not i:
            c.line(left, 120 if mobile else 127, c.w-left, 120 if mobile else 127)
    c.box(0, 198, c.w, c.h-198, MINT)
    c.label(left, 234 if mobile else 240,
            'Lane drive only, calculated' if en else '고속 통로 구동 시간 계산',
            15 if mobile else 21, TEAL, True)
    c.label(left, 273 if mobile else 277,
            f'{PERIODS} ' + ('cycles' if en else '주기') + f' / {DRIVE_MHZ} MHz',
            16 if mobile else 22, INK)
    c.label(c.w-left, 274 if mobile else 264, f'{lane_ns:g} ns', 26 if mobile else 34, TEAL, True, 'end')
    c.save(2)


if __name__ == '__main__':
    OUTPUT.mkdir(exist_ok=True)
    for chart in (phase, bell, times):
        for is_mobile in (False, True):
            for english in (False, True):
                chart(is_mobile, english)
