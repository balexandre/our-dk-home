"""Seed data/home.json from the Home Assistant floor plan.

The HA dashboard plan (~/ha/ha-config/build_plan.py -> www/home/floorplan.svg) is
drawn at 60.3 SVG units per metre, origin at the west corner of the entrance wall,
x along the house towards the south-east, y from the entrance wall towards the
garden. The site plan (~/Repositories/ha/dashboard/siteplan.py) gives the plot
outline from an aerial photo at 18.8 px per metre.

Everything this script writes is tagged source="ha": an estimate. Scans and tape
measurements replace items one by one and change their source to "scan" or
"tape". Once a room has been scanned, edit home.json directly and stop re-running
this script (or run it with --force to start over).

Frame used everywhere in the project, in metres:
  u = along the house, west corner -> south-east     (plan x, to the right)
  v = entrance wall -> garden                        (plan y, downwards)
  z = up, 0 = finished floor of the ground level
"""
import json, math, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = 60.3  # HA SVG units per metre


def m(x):
    return round(x / S, 3)


def pt(x, y):
    return [m(x), m(y)]


def path_segments(d):
    """Segments of an SVG path made of M/H/V/Z commands (absolute), in metres."""
    segs, cur, start = [], None, None
    for cmd, num in re.findall(r'([MHVZ])\s*([-\d.\s]*)', d):
        n = [float(v) for v in num.split()] if num.strip() else []
        if cmd == 'M':
            cur = start = (n[0], n[1])
        elif cmd == 'H':
            nxt = (n[0], cur[1]); segs.append((cur, nxt)); cur = nxt
        elif cmd == 'V':
            nxt = (cur[0], n[0]); segs.append((cur, nxt)); cur = nxt
        elif cmd == 'Z':
            segs.append((cur, start)); cur = start
    return [[pt(*a), pt(*b)] for a, b in segs]


def path_polygon(d):
    return [s[0] for s in path_segments(d)]


def rect_poly(x, y, w, h):
    return [pt(x, y), pt(x + w, y), pt(x + w, y + h), pt(x, y + h)]


# ------------------------------------------------------------------ rooms
ROOMS = [
    ('catarina', 'Catarina', 'bedroom', 'wood', path_polygon('M0 0H200V225H115V265H0Z')),
    ('andre', 'André', 'bedroom', 'wood', path_polygon('M0 265H115V300H205V470H0Z')),
    ('tiago', 'Tiago', 'bedroom', 'wood', rect_poly(205, 300, 200, 170)),
    ('wc', 'WC', 'bathroom', 'tiles', rect_poly(200, 0, 90, 185)),
    ('hall', 'Hall', 'hall', 'stone', path_polygon('M290 0H405V300H115V225H200V185H290Z')),
    ('kitchen', 'Kitchen', 'kitchen', 'tiles', rect_poly(405, 0, 330, 170)),
    ('utility', 'Utility', 'utility', 'tiles', rect_poly(735, 0, 250, 160)),
    ('living', 'Living & dining', 'living', 'wood', path_polygon('M405 170H740V690H405Z')),
    ('bathroom', 'Bathroom (WC girls)', 'bathroom', 'tiles', rect_poly(740, 160, 245, 110)),
    ('main', 'Main bedroom', 'bedroom', 'wood', rect_poly(740, 270, 245, 200)),
    ('garage', 'Garage', 'garage', 'concrete', rect_poly(985, -428, 620, 308)),
    ('office', 'Office', 'office', 'concrete', rect_poly(1605, -428, 228, 308)),
]

# ------------------------------------------------------------------ walls
EXTERIOR = ['M0 0H985V470H740V690H405V470H0Z',
            'M985 -428H1833V-120H985Z']
INTERIOR = ['M200 0V225M115 225V265H0M115 265V300H405M205 300V470',
            'M200 185H290V0M290 185V225',
            'M405 0V470M405 170H498M562 170H735M735 0V160H985M740 160V470M740 270H985',
            'M1605 -428V-212M1605 -157V-120']
# a garden wall, not part of a building: joins the garage to the house, holds the metal door
GARDEN_WALLS = ['M985 -120V0']

# ------------------------------------------------------------------ openings
# kind, a, b, sill, head (m above floor)
def seg(d):
    return path_segments(d)


OPENINGS = []
for d in ['M60 0H140', 'M240 0H265', 'M465 0H525', 'M610 0H690', 'M985 175V255', 'M985 315V420',
          'M60 470H140', 'M260 470H340', 'M740 520V600']:
    OPENINGS.append(('window', seg(d)[0], 0.9, 2.1))
OPENINGS += [
    ('window', seg('M465 690H680')[0], 0.0, 2.1),           # big garden window / doors
    ('front-door', seg('M318 0H372')[0], 0.0, 2.1),
    ('door', seg('M770 0H824')[0], 0.0, 2.1),               # utility room entrance
    ('door', seg('M1692 -120H1746')[0], 0.0, 2.1),          # office door from the yard
    ('door', seg('M985 -88V-32')[0], 0.0, 1.9),             # metal garden door
    ('garage-door', seg('M985 -350V-200')[0], 0.0, 2.2),
    ('arch', seg('M498 170H562')[0], 0.0, 2.1),             # kitchen / living, open arch
    ('door', seg('M1605 -212V-157')[0], 0.0, 2.1),          # garage / office
]

# ------------------------------------------------------------------ furniture
# id, name, room, kind, (x, y, w, d) in HA units, height m, z m (bottom)
FURNITURE = [
    ('bed-catarina', 'Bed', 'catarina', 'bed', (20, 20, 85, 130), 0.5, 0),
    ('bed-andre', 'Bed', 'andre', 'bed', (15, 395, 125, 62), 0.5, 0),
    ('desk-andre', 'Gaming desk', 'andre', 'desk', (150, 310, 45, 70), 0.75, 0),
    ('bed-tiago', 'Bed', 'tiago', 'bed', (305, 330, 85, 125), 0.5, 0),
    ('bed-main', 'Double bed', 'main', 'bed', (840, 290, 130, 120), 0.5, 0),
    ('bath', 'Bath', 'bathroom', 'bath', (935, 172, 40, 88), 0.6, 0),
    ('counter-back', 'Kitchen counter', 'kitchen', 'counter', (420, 12, 280, 28), 0.9, 0),
    ('counter-side', 'Kitchen counter', 'kitchen', 'counter', (420, 40, 28, 110), 0.9, 0),
    ('dining-table', 'Dining table', 'living', 'table', (528, 585, 110, 60), 0.75, 0),
    ('sofa', 'Sofa', 'living', 'sofa', (612, 330, 68, 140), 0.85, 0),
    ('coffee-table', 'Coffee table', 'living', 'table', (520, 365, 60, 70), 0.45, 0),
    ('tv', 'LG OLED 77"', 'living', 'tv', (411, 335, 9, 130), 0.98, 0.9),
    ('av-receiver', 'Yamaha AV receiver', 'living', 'media', (424, 375, 22, 50), 0.45, 0),
    ('desk-office', 'Office desk', 'office', 'desk', (1625, -408, 130, 44), 0.75, 0),
]

# ------------------------------------------------------------------ site
# Site plan frame -> house frame (inverse of siteplan.px)
ORIGIN, SP_SCALE = (377.0, 229.0), 18.8
U, V = (0.842, 0.539), (-0.539, 0.842)
PLOT_PX = [(345, 47), (930, 460), (860, 575), (760, 700), (680, 800), (350, 778), (90, 740), (52, 715),
           (65, 475), (115, 455), (135, 390), (150, 300), (170, 215), (200, 150), (230, 108), (300, 68)]


def from_aerial(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return [round((dx * U[0] + dy * U[1]) / SP_SCALE, 2), round((dx * V[0] + dy * V[1]) / SP_SCALE, 2)]


def build():
    walls = []
    for group, kind, t in [(EXTERIOR, 'exterior', 0.30), (INTERIOR, 'interior', 0.10), (GARDEN_WALLS, 'garden', 0.20)]:
        for d in group:
            for a, b in path_segments(d):
                walls.append({'id': f'w{len(walls) + 1}', 'kind': kind, 'a': a, 'b': b,
                              'thickness': t, 'height': 1.9 if kind == 'garden' else None, 'source': 'ha'})
    return {
        'meta': {
            'name': 'Home',
            'units': 'm',
            'frame': 'u along the house (west corner -> south-east), v from the entrance wall towards the garden, z up',
            'north': [-0.539, -0.842],
            'ceilingHeight': 2.5,
            'sources': {
                'ha': 'estimate from the Home Assistant dashboard plan (60.3 units/m)',
                'scan': 'iPad LiDAR room scan (RoomPlan)',
                'tape': 'measured by hand (tape or laser)',
                'product': 'manufacturer dimensions',
            },
        },
        'rooms': [{'id': i, 'name': n, 'type': t, 'floor': f, 'polygon': p, 'source': 'ha'}
                  for i, n, t, f, p in ROOMS],
        'walls': walls,
        'openings': [{'id': f'o{k + 1}', 'kind': kind, 'a': ab[0], 'b': ab[1], 'sill': sill, 'head': head,
                      'source': 'ha'} for k, (kind, ab, sill, head) in enumerate(OPENINGS)],
        'furniture': [{'id': i, 'name': n, 'room': r, 'kind': k,
                       'x': m(x + w / 2), 'y': m(y + d / 2), 'w': m(w), 'd': m(d), 'h': h, 'z': z, 'rot': 0,
                       'source': 'ha'} for i, n, r, k, (x, y, w, d), h, z in FURNITURE],
        'site': {
            'plot': {'polygon': [from_aerial(*p) for p in PLOT_PX], 'source': 'aerial'},
            'areas': [
                {'id': 'driveway', 'name': 'Driveway', 'kind': 'paving',
                 'polygon': [[-9.5, -7.1], [16.2, -7.1], [16.2, 0], [-9.5, 0]], 'source': 'ha'},
                {'id': 'terrace', 'name': 'Covered terrace', 'kind': 'deck',
                 'polygon': rect_poly(740, 470, 121, 211), 'source': 'ha'},
                {'id': 'yard', 'name': 'Yard', 'kind': 'paving',
                 'polygon': [[16.34, -1.99], [30.4, -1.99], [29.6, 6.2], [19.5, 6.2], [16.34, 4.2]], 'source': 'ha'},
            ],
        },
    }


if __name__ == '__main__':
    out = ROOT / 'data' / 'home.json'
    if out.exists() and '--force' not in sys.argv:
        sys.exit(f'{out} exists; it may hold scanned data. Re-run with --force to overwrite it.')
    home = build()
    out.write_text(json.dumps(home, indent=1, ensure_ascii=False) + '\n')
    print(f"wrote {out}: {len(home['rooms'])} rooms, {len(home['walls'])} walls, "
          f"{len(home['openings'])} openings, {len(home['furniture'])} furniture")
