#!/usr/bin/env python3
"""Working drawing of the pergola lounge in plan b-plus: from above and from the side, with sizes in cm.
Positions come from plans.py. Writes ../plans/lounge-drawing.svg."""
import pathlib
import plans as P
D = P.D['b-plus']
G = next(h for h in D['hard'] if h.o.get('name') == 'Lounge + pergola').p
X0, Y0, X1, Y1 = *G[0], *G[2]
bu0, bv0, bu1, bv1 = D['bench']
pu0, pv0, pu1, pv1 = D['pergola']
K = 100                                     # px per metre
o = []
INK, WOOD, DARK, RED = '#2a2723', '#d2a878', '#5a4636', '#a34824'


def r(x, y, w, h, f, s=INK, sw=1, extra=''):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{f}" stroke="{s}" stroke-width="{sw}" {extra}/>')


def t(x, y, s, size=15, anchor='middle', rot=0, w=400, col=INK):
    tr = f' transform="rotate({rot} {x:.1f} {y:.1f})"' if rot else ''
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{w}" fill="{col}"{tr}>{s}</text>')


def dim(x0, y0, x1, y1, m):
    """dimension line, value in cm"""
    s = f'{m * 100:.0f}'
    horiz = abs(y0 - y1) < .1
    a, b = ((0, 5), (0, -5)) if horiz else ((5, 0), (-5, 0))
    o.append(f'<path d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}' + ''.join(f'M{x + a[0]:.1f} {y + a[1]:.1f}L{x + b[0]:.1f} {y + b[1]:.1f}' for x, y in ((x0, y0), (x1, y1))) + f'" stroke="{RED}" fill="none"/>')
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    t(mx, my - 6, s, 14, col=RED) if horiz else t(mx - 6, my, s, 14, rot=-90, col=RED)


# ---------------------------------------------------------------- from above
ox, oy = 90, 130
x, y = (lambda u: ox + (u - X0) * K), (lambda v: oy + (v - Y0) * K)
t(ox - 40, 50, 'From above', 22, 'start', w=600)
r(x(X0), y(Y0), (X1 - X0) * K, (Y1 - Y0) * K, '#e8e1d3', '#9a5a3a', 3)
r(x(bu0), y(bv0), 50, (bv1 - bv0) * K, WOOD); r(x(bu0), y(bv1 - .5), (bu1 - bu0) * K, 50, WOOD)
o.append(f'<path d="M{x(bu0):.1f} {y(bv1 - .5):.1f}h50" stroke="{WOOD}" stroke-width="3"/>')
r(x(bu0 + 1.2), y(bv1 - 2.1), 120, 80, '#c8a57a'); t(x(bu0 + 1.8), y(bv1 - 1.66), 'Table 120 x 80')
for v in (pv0 + .06, pv1 - .06):
    r(x(pu0 - .1), y(v) - 10, (pu1 - pu0 + .2) * K, 20, DARK, DARK, 1, 'fill-opacity=".45"')
for k in range(8):
    r(x(pu0 + .06 + k * (pu1 - pu0 - .12) / 7) - 2.3, y(pv0 - .15), 4.6, (pv1 - pv0 + .3) * K, DARK, DARK, 1, 'fill-opacity=".45"')
for u in (pu0 + .06, pu1 - .06):
    for v in (pv0 + .06, pv1 - .06):
        r(x(u) - 6, y(v) - 6, 12, 12, INK)
t(x(bu1) - 60, y(bv1 - .2), 'Bench'); t(x(14.2), y(17.7), 'Gravel')
dim(x(X0), oy - 42, x(X1), oy - 42, X1 - X0); dim(ox - 40, y(Y0), ox - 40, y(Y1), Y1 - Y0)
yb = y(Y1) + 32
dim(x(pu0 + .06), yb, x(pu1 - .06), yb, pu1 - pu0 - .12); t(x(pu0 + 1.3), yb + 20, 'between post centres', 13)
dim(x(bu0), yb + 48, x(bu1), yb + 48, bu1 - bu0); t(x((bu0 + bu1) / 2), yb + 68, 'bench, long side', 13)
xr = x(X1) + 34
dim(xr, y(pv0 + .06), xr, y(pv1 - .06), pv1 - pv0 - .12); t(xr + 18, y((pv0 + pv1) / 2), 'between post centres', 13, rot=-90)
dim(xr + 52, y(bv0), xr + 52, y(bv1), bv1 - bv0); t(xr + 70, y((bv0 + bv1) / 2), 'bench, short side', 13, rot=-90)
# ---------------------------------------------------------------- from the patio side
ex, gy = 760, 420
h = lambda z: gy - z * K
e = lambda u: ex + (u - pu0) * K
t(ex - 40, 50, 'From the patio side', 22, 'start', w=600)
r(ex - 60, gy, 460, 4, '#d8cbb4', 'none'); r(ex - 60, gy + 4, 460, 15, '#a9a39a', 'none'); r(ex - 60, gy + 19, 460, 92, '#c9b49c', 'none')
r(e(bu0), h(.45), (bu1 - bu0) * K, 45, WOOD)
for u in (pu0 + .06, pu1 - .06):
    r(e(u) - 15, gy, 30, 90, '#c4c4c0', '#77756f')
    r(e(u) - 5.75, h(2.445), 11.5, 239.5, DARK)
    s = 1 if u < 12 else -1
    o.append(f'<path d="M{e(u):.1f} {h(1.8):.1f}L{e(u) + s * 50:.1f} {h(2.32):.1f}" stroke="{DARK}" stroke-width="9"/>')
r(e(pu0 - .1), h(2.445), (pu1 - pu0 + .2) * K, 14.5, '#6d5645')
for k in range(8):
    r(e(pu0 + .06 + k * (pu1 - pu0 - .12) / 7) - 2.3, h(2.565), 4.6, 12, DARK)
dim(e(pu0 - .1), h(2.565) - 22, e(pu1 + .1), h(2.565) - 22, pu1 - pu0 + .2)
dim(e(pu0) - 36, h(2.3), e(pu0) - 36, h(0), 2.3)
dim(e(bu1) + 22, h(.45), e(bu1) + 22, h(0), .45)
dim(e(pu0) - 36, gy, e(pu0) - 36, gy + 90, .9)
t(e(12.05), h(1.62), 'Slats 45 x 120 mm', 13)
t(e(12.05), h(1.44), 'about 35 cm apart', 13); t(e(12.05), h(1.12), 'Corner braces 45 x 95 mm', 13); t(e(12.05), h(.94), 'on all four posts, both ways', 13)
t(e(12.05), gy + 52, 'Concrete footing', 13); t(e(12.05), gy + 70, '30 cm across, 90 cm deep', 13)
W, H = 1190, 640
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI, Helvetica, Arial, sans-serif">'
       f'<rect width="{W}" height="{H}" fill="#fffefb"/>' + '\n'.join(o) + '</svg>')
(pathlib.Path(__file__).resolve().parent.parent / 'plans' / 'lounge-drawing.svg').write_text(svg)
