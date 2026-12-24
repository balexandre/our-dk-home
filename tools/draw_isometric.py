"""Draw an isometric illustration of the house and garden from data/home.json.

Every shape comes from the model (walls, openings, roof parts, site areas, fences,
planters, plants) and every colour from its `appearance` section, so the drawing
follows the model when it changes. Nothing is drawn that the model does not hold,
apart from the illustration's own touches: shadows, light, a soil base under the
plot and the board/brick/sheet lines.

  python3 tools/draw_isometric.py                 # garden side (looking north from the garden)
  python3 tools/draw_isometric.py --view street   # street side
  python3 tools/draw_isometric.py --view all      # all four corners
  python3 tools/draw_isometric.py --png preview.png   # also a quick raster preview (no AA)

Writes illustration/isometric-<view>.svg.

Frame: the model is in (u, v, z), u along the house towards the south-east, v towards
the garden. That frame is left-handed, so drawing works in X = u, Y = -v.
Painter's algorithm: every object is an item with its own faces; items are ordered by
separating axes on their bounding boxes (the usual isometric sort), roofs after what
they cover, and faces inside an item back to front.
"""
import argparse, json, math, pathlib, random, struct, zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
H = json.load(open(ROOT / 'data' / 'home.json'))
AP = H['appearance']
SITE = H['site']
ROOF = SITE['roof']

VIEWS = {  # camera direction in (u, v): where the viewer stands
    'garden': (1, 1),     # south: over the garden towards the terrace and the glass front
    'west': (-1, 1),      # west: the west gable, the young trees and the big lawn
    'street': (-1, -1),   # north: the entrance, the driveway and the garage door
    'east': (1, -1),      # east: the yard, the bike shelter, the garage and office
}
TITLES = {'garden': 'From the garden', 'west': 'From the west lawn',
          'street': 'From the street', 'east': 'From the yard'}


# ------------------------------------------------------------------ colours
def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(x))) for x in c)


def mul(h, f):
    return hexc(tuple(x * f for x in rgb(h)))


def vivid(h):
    """The illustration's palette: the model's colours a little brighter and more saturated,
    neutral greys turned cool (blue-grey), as in soft vector isometric art."""
    import colorsys
    r, g, b = (x / 255 for x in rgb(h))
    hh, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.05:                 # plain greys turn cool
        hh, s = 0.6, max(s, 0.09 if l < 0.6 else 0.035)
        l = l + (1 - l) * 0.10
    elif s < 0.14:               # tinted greys (the grey-green frames) keep their tint
        l = l + (1 - l) * 0.06
    elif 0.16 < hh < 0.45:       # greens: lush and fresh
        hh = hh + (0.27 - hh) * 0.35
        s = min(0.85, s * 1.75)
        l = l + (1 - l) * 0.16
    else:
        s = min(1.0, s * 1.3)
        l = l + (1 - l) * 0.10
    return hexc(tuple(x * 255 for x in colorsys.hls_to_rgb(hh, l, s)))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexc(tuple(x + (y - x) * t for x, y in zip(a, b)))


# ------------------------------------------------------------------ vectors (X, Y, Z = u, -v, z)
def X(p):
    return (p[0], -p[1], p[2])


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def norm(a):
    n = math.sqrt(dot(a, a)) or 1
    return (a[0] / n, a[1] / n, a[2] / n)


def newell(pts):
    """Normal of a planar polygon in XYZ (pts in uvz)."""
    P = [X(p) for p in pts]
    nx = ny = nz = 0
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return norm((nx, ny, nz))


def centroid(pts):
    n = len(pts)
    return tuple(sum(p[i] for p in pts) / n for i in range(3))


class Cam:
    def __init__(self, du, dv, elev=30, scale=42):
        cx, cy = du, -dv
        n = math.hypot(cx, cy)
        self.cx, self.cy = cx / n, cy / n
        self.R = (-self.cy, self.cx)
        self.ce, self.se = math.cos(math.radians(elev)), math.sin(math.radians(elev))
        self.C = (self.cx * self.ce, self.cy * self.ce, self.se)      # towards the camera
        self.scale = scale
        # light from the upper left of the picture, a little from behind
        R3, H3 = (self.R[0], self.R[1], 0), (self.cx, self.cy, 0)
        self.S = norm(tuple(-0.62 * r - 0.28 * h + 0.82 * z for r, h, z in zip(R3, H3, (0, 0, 1))))

    def p(self, q):
        x, y, z = X(q)
        d = self.cx * x + self.cy * y
        return ((self.R[0] * x + self.R[1] * y) * self.scale, (-z * self.ce + d * self.se) * self.scale)

    def near(self, q):
        x, y, z = X(q)
        return (self.cx * x + self.cy * y) * self.ce + z * self.se

    def shade(self, n):
        return 0.80 + 0.26 * max(0.0, dot(n, self.S)) - 0.06 * max(0.0, -dot(n, self.S))


# ------------------------------------------------------------------ geometry helpers
def hull(pts):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in pts))
    if len(pts) < 3:
        return pts
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def slices(poly, k, spacing, offset=0.0, margin=0.0):
    """Segments where planes k.p = c (c on a grid) cut a convex polygon (uvz)."""
    vals = [dot(k, p) for p in poly]
    lo, hi = min(vals) + margin, max(vals) - margin
    out = []
    c = math.ceil((lo - offset) / spacing) * spacing + offset
    while c < hi - 1e-6:
        hits = []
        for i in range(len(poly)):
            a, b, fa, fb = poly[i], poly[(i + 1) % len(poly)], vals[i], vals[(i + 1) % len(poly)]
            if (fa - c) * (fb - c) < 0 or (fa == c and fb != c):
                t = (c - fa) / (fb - fa)
                hits.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3)))
        if len(hits) >= 2:
            hits.sort(key=lambda h: (h[0], h[1], h[2]))
            out.append([hits[0], hits[-1]])
        c += spacing
    return out


def clip_convex(subject, clip):
    """Sutherland-Hodgman, 2D, clip polygon convex and counter-clockwise."""
    def inside(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0
    def inter(p, q, a, b):
        x1, y1, x2, y2, x3, y3, x4, y4 = *p, *q, *a, *b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = subject
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp, out = out, []
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q, a, b):
                if not inside(p, a, b): out.append(inter(p, q, a, b))
                out.append(q)
            elif inside(p, a, b):
                out.append(inter(p, q, a, b))
        if not out: break
    return out


def area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2


def is_convex(poly):
    s = 0
    for i in range(len(poly)):
        a, b, c = poly[i], poly[(i + 1) % len(poly)], poly[(i + 2) % len(poly)]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-9: continue
        if s and (cr > 0) != (s > 0): return False
        s = cr
    return True


def offset_polyline(pts, d):
    """Points of a polyline moved sideways by d (left of the direction of travel in u,v)."""
    out = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        out.append((p[0] - dy / n * d, p[1] + dx / n * d))
    return out


def resample(pts, step):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(L / step))
        for k in range(n):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(pts[-1])
    return out


# ------------------------------------------------------------------ items
class Item:
    def __init__(self, name, roof=False, cast=True, after=()):
        self.name, self.roof, self.cast, self.after = name, roof, cast, set(after)
        self.faces = []

    def face(self, pts, color, deco=(), rank=0, alpha=1.0, two_sided=False, normal=None,
             stroke=True, shade=True):
        self.faces.append(dict(kind='face', pts=pts, color=color, deco=list(deco), rank=rank,
                               alpha=alpha, two=two_sided, n=normal, stroke=stroke, shade=shade))
        return self.faces[-1]

    def blob(self, pts, color, rank=0, alpha=1.0, stroke=True, flat=False):
        """Silhouette of a cloud of 3D points (bushes, crowns, cones)."""
        self.faces.append(dict(kind='hull', pts=pts, color=color, rank=rank, alpha=alpha, stroke=stroke, flat=flat))

    def lines(self, segs, color, width=1.0, rank=0, alpha=1.0):
        self.faces.append(dict(kind='lines', segs=segs, color=color, width=width, rank=rank, alpha=alpha,
                               pts=[p for s in segs for p in s]))

    def finish(self):
        allp = [p for f in self.faces for p in f['pts']]
        self.bb = [min(p[i] for p in allp) for i in range(3)] + [max(p[i] for p in allp) for i in range(3)]
        c = centroid(allp)
        self.c = ((self.bb[0] + self.bb[3]) / 2, (self.bb[1] + self.bb[4]) / 2, (self.bb[2] + self.bb[5]) / 2)
        cX = X(c)
        for f in self.faces:
            if f['kind'] == 'face' and f['n'] is None:
                n = newell(f['pts'])
                if dot(n, sub(X(centroid(f['pts'])), cX)) < 0:
                    n = (-n[0], -n[1], -n[2])
                f['n'] = n
        return self


def box_faces(u0, v0, u1, v1, z0, z1):
    return {
        'bottom': [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)],
        'top': [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)],
        'n': [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)],      # v = v0
        's': [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)],      # v = v1
        'w': [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)],      # u = u0
        'e': [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)],      # u = u1
    }


def add_box(item, u0, v0, u1, v1, z0, z1, color, top=None, deco=None, bottom=False, alpha=1.0, stroke=True):
    deco = deco or {}
    for k, pts in box_faces(u0, v0, u1, v1, z0, z1).items():
        if k == 'bottom' and not bottom:
            continue
        item.face(pts, top if (k == 'top' and top) else color, deco=deco.get(k, ()), alpha=alpha, stroke=stroke)
    return item


def box(name, u0, v0, u1, v1, z0, z1, color, top=None, **kw):
    return add_box(Item(name, cast=kw.pop('cast', True)), u0, v0, u1, v1, z0, z1, color, top, **kw).finish()


def sphere_pts(c, rx, rz, n=10, m=6):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m + 1):
            b = -math.pi / 2 + math.pi * j / m
            out.append((c[0] + rx * math.cos(b) * math.cos(a), c[1] + rx * math.cos(b) * math.sin(a),
                        c[2] + rz * math.sin(b)))
    return out


def bush(item, c, rx, rz, color, cam_free_light=(-0.35, 0.25, 0.45), rank=0, tone=1.0):
    """A rounded bush: dark body, lighter lit side, small highlight (light from the upper west-ish)."""
    item.blob(sphere_pts(c, rx, rz, 14, 8), mul(color, tone), rank=rank)


# ------------------------------------------------------------------ the model's numbers
TAN = math.tan(math.radians(ROOF['pitch']))
EAVE, OVER = ROOF['eave'], ROOF['overhang']
EDGE = EAVE - OVER * TAN                     # height of the roof surface at the outer eave
BAND_Z0 = AP['band']['z0']
C = {
    'brick': AP['brick']['color'], 'mortar': AP['brick']['mortar'], 'band': AP['band']['color'],
    'gable': AP['gable']['color'], 'joint': AP['gable']['joint'], 'roof': AP['roof']['color'],
    'fascia': AP['roof']['fascia'], 'soffit': AP['soffit']['color'], 'ceiling': AP['terraceCeiling']['color'],
    'post': AP['posts']['color'], 'bikepost': AP['posts']['bikeShelter'], 'frame': AP['windows']['frame'],
    'oframe': AP['windows'].get('officeDoorFrame', AP['windows']['frame']), 'glass': AP['windows']['glass'],
    'gdoor': AP['garageDoor']['color'], 'gate': AP['gardenGate']['color'], 'coping': AP['gardenGate']['coping'],
    'hedge': AP['hedge']['color'], 'ghedge': AP['gardenHedge']['color'], 'mulch': AP['gardenHedge']['mulch'],
    'fence': AP['fence']['color'], 'poly': AP['bikeShelterRoof']['color'], 'paving': AP['paving']['color'],
    'bark': AP['barkBed']['color'], 'shed': AP['shedWall']['color'],
    'gravel': AP['gravel']['color'], 'kerb': AP['gravel']['kerb'], 'wood': AP['planters']['wood'],
    'stone': AP['planters']['stone'], 'cover': AP['planters']['cover'], 'lawn': AP['lawn']['color'],
    'soil': '#6e5a45', 'trunk': '#6b5543', 'conifer': '#263d24', 'apple': '#b8352b', 'black': '#2a2b2d',
}


def chain(walls):
    """Centre-line polygon of walls that join end to end."""
    pts = [tuple(walls[0]['a'])]
    for w in walls:
        pts.append(tuple(w['b']))
    return pts[:-1]


def outer_outline(walls):
    pts = chain(walls)
    t = walls[0]['thickness'] / 2
    ccw = area2(pts) > 0
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        def nrm(d):
            n = math.hypot(*d)
            return (d[1] / n, -d[0] / n) if ccw else (-d[1] / n, d[0] / n)
        n1 = nrm((p[0] - a[0], p[1] - a[1])); n2 = nrm((b[0] - p[0], b[1] - p[1]))
        out.append((round(p[0] + (n1[0] + n2[0]) * t, 3), round(p[1] + (n1[1] + n2[1]) * t, 3)))
    return out


EXT_WALLS = [w for w in H['walls'] if w['kind'] == 'exterior']
GAR_WALLS = [w for w in H['walls'] if w['kind'] == 'garage']
OUTLINE = outer_outline(EXT_WALLS)
GAR_OUT = outer_outline(GAR_WALLS)
PART = {p['id']: p for p in ROOF['parts']}


def point_in(poly, p):
    x, y = p; inside = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


# ------------------------------------------------------------------ openings, drawn on wall faces
def wall_of(o):
    for w in H['walls']:
        if w['kind'] == 'interior':
            continue
        a, b = w['a'], w['b']
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        ok = True
        for q in (o['a'], o['b']):
            t = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / L2
            px, py = a[0] + t * dx, a[1] + t * dy
            if not (-0.01 <= t <= 1.01 and math.hypot(q[0] - px, q[1] - py) < 0.03):
                ok = False
        if ok:
            return w
    return None


def outward(w, mid):
    """Unit normal (u, v) of a wall pointing out of its building; both for a free-standing wall."""
    a, b = w['a'], w['b']
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    nl = (-dy / n, dx / n)
    if w['kind'] == 'garden':
        return [nl, (-nl[0], -nl[1])]
    body = OUTLINE if w['kind'] == 'exterior' else GAR_OUT
    probe = (mid[0] + nl[0] * 0.6, mid[1] + nl[1] * 0.6)
    return [(-nl[0], -nl[1])] if point_in(body, probe) else [nl]


def opening_deco(o):
    """Per side of the wall: (normal (u, v), [deco...]) for an opening."""
    w = wall_of(o)
    if not w:
        return []
    mid = ((o['a'][0] + o['b'][0]) / 2, (o['a'][1] + o['b'][1]) / 2)
    out = []
    for n in outward(w, mid):
        off = w['thickness'] / 2 + 0.004
        a = (o['a'][0] + n[0] * off, o['a'][1] + n[1] * off)
        b = (o['b'][0] + n[0] * off, o['b'][1] + n[1] * off)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        def at(s, z): return (a[0] + d[0] * s, a[1] + d[1] * s, z)
        def rect(s0, s1, z0, z1): return [at(s0, z0), at(s1, z0), at(s1, z1), at(s0, z1)]
        z0, z1 = o['sill'], o['head']
        deco = []
        kind = o['kind']
        if o.get('arch'):          # the arched garden gate: brick ring, dark iron
            r = L / 2
            ring = AP['gardenGate']['archRing']
            def arch(s0, s1, zt, rr, steps=14):
                spring = zt - rr
                pts = [at(s0, z0), at(s1, z0), at(s1, spring)]
                for i in range(1, steps):
                    t = math.pi * i / steps
                    pts.append(at((s0 + s1) / 2 + rr * math.cos(t), spring + rr * math.sin(t)))
                pts.append(at(s0, spring))
                return pts
            deco.append(('poly', arch(-ring, L + ring, z1 + ring, r + ring), mix(C['brick'], '#ffffff', 0.35), 1))
            deco.append(('poly', arch(0, L, z1, r), '#3b3a35', 1))
            bars = [[at(s, z0 + 0.03), at(s, z1 - r + math.sqrt(max(0, r * r - (s - r) ** 2)) - 0.04)]
                    for s in [L * k / 9 for k in range(1, 9)]]
            deco.append(('lines', bars, C['gate'], 1.1))
            deco.append(('lines', [[at(0.03, 0.9), at(L - 0.03, 0.9)], [at(0.03, z1 - r), at(L - 0.03, z1 - r)],
                                   [at(0.03, 0.12), at(L - 0.03, 0.12)]], C['gate'], 1.6))
        elif kind == 'garage-door':
            deco.append(('poly', rect(0, L, z0, z1), C['gdoor'], 1))
            deco.append(('lines', [[at(0.05, z), at(L - 0.05, z)] for z in [z0 + 0.27 * k for k in range(1, 8) if z0 + 0.27 * k < z1 - 0.1]],
                         mul(C['gdoor'], 0.78), 0.8))
            deco.append(('poly', rect(0.02, L - 0.02, z0, z0 + 0.12), mix(C['gdoor'], '#8a9a72', 0.35), 1))
        else:
            glazed = kind == 'window' or o.get('glazed')
            office = o.get('note') == 'office door from the yard'
            frame = C['oframe'] if office else C['frame']
            f = 0.06
            deco.append(('poly', rect(0, L, z0, z1), frame, 1))
            if glazed and office:     # one tall pane of frosted glass
                deco.append(('poly', rect(f, L - f, z0 + f, z1 - f), '#dfe6ea', 1))
            elif glazed:
                deco.append(('poly', rect(f, L - f, z0 + f, z1 - f), C['glass'], 1))
                # a soft sky reflection across the pane
                s0, s1 = f + (L - 2 * f) * 0.15, f + (L - 2 * f) * 0.55
                deco.append(('poly', [at(s0, z0 + f), at(s0 + 0.25, z0 + f), at(s1 + 0.25, z1 - f), at(s1, z1 - f)],
                             '#9fb3c8', 0.28))
                bars = []
                if o.get('leaves', 1) == 2 or L > 1.1:
                    nb = 2 if L < 2.5 else max(2, round(L / 0.9))
                    bars += [[at(L * k / nb, z0 + f), at(L * k / nb, z1 - f)] for k in range(1, nb)]
                if bars:
                    deco.append(('lines', bars, frame, 1.6))
            else:
                deco.append(('poly', rect(f, L - f, z0, z1 - f), mul(C['frame'], 1.25), 1))
                deco.append(('lines', [[at(L - 0.16, 1.0), at(L - 0.16, 1.06)]], '#c8c8c8', 1.6))
        out.append((n, deco))
    return out


DECO_BY_NORMAL = {}   # filled per wall face below


def face_openings(face_pts, normal_uv):
    """Opening deco whose wall side matches this face (same plane, same outward normal)."""
    nu, nv = normal_uv
    # plane coordinate of the face
    if abs(nu) > 0.5:
        coord, idx = face_pts[0][0], 0
    else:
        coord, idx = face_pts[0][1], 1
    lo = [min(p[j] for p in face_pts) for j in range(3)]
    hi = [max(p[j] for p in face_pts) for j in range(3)]
    out = []
    for o in H['openings']:
        for n, deco in opening_deco(o):
            if abs(n[0] - nu) > 0.1 or abs(n[1] - nv) > 0.1:
                continue
            p0 = deco[0][1][0]
            j = 1 - idx
            if abs(p0[idx] - coord) < 0.02 and lo[j] - 0.01 <= p0[j] <= hi[j] + 0.01:
                out += deco
    return out


def brick_deco(pts, ztop=BAND_Z0, band=True):
    """Courses (every second one, faint), and the dark band from z0 up to the eave."""
    lo = min(p[2] for p in pts)
    deco = []
    clip = [(p[0], p[1], min(p[2], ztop)) for p in pts]
    segs = slices(clip, (0, 0, 1), AP['brick']['course'] * 2, offset=lo)
    deco.append(('lines', segs, C['mortar'], 0.4, 0.3))
    if band:
        bandp = [(p[0], p[1], ztop if p[2] <= ztop + 1e-6 else min(p[2], EAVE)) for p in pts]
        if max(p[2] for p in bandp) - ztop > 0.01:
            deco.append(('poly', bandp, C['band'], 1))
    return deco


def gable_deco(tri, axis):
    k = (1, 0, 0) if axis == 'u' else (0, 1, 0)
    return [('poly', tri, C['gable'], 1),
            ('lines', slices(tri, k, AP['gable']['boardWidth'], offset=0.0), C['joint'], 0.5, 0.55)]


# ------------------------------------------------------------------ the scene
def build(rng):
    items = []
    main = PART['main']; liv = PART['living']; gar = PART['garage']
    mu0, mv0, mu1, mv1 = main['box'][0] + OVER, main['box'][1] + OVER, main['box'][2] - OVER, main['box'][3] - OVER
    vm = (main['box'][1] + main['box'][3]) / 2
    mtop = EDGE + (vm - main['box'][1]) * TAN
    # living wing: the outline that reaches past the main wing
    lu = [p[0] for p in OUTLINE if p[1] > mv1 + 0.01]
    lu0, lu1, lv1 = min(lu), max(lu), max(p[1] for p in OUTLINE)
    um = (liv['box'][0] + liv['box'][2]) / 2
    ltop = EDGE + (um - liv['box'][0]) * TAN
    def lroof(u):   # living roof surface height
        return EDGE + (um - abs(u - um) - liv['box'][0]) * TAN

    # --- main wing: a five-sided prism (walls + gable ends) under the roof
    it = Item('main-wing')
    apex = mtop - 0.04
    west = [(mu0, mv0, 0), (mu0, mv1, 0), (mu0, mv1, EAVE), (mu0, vm, apex), (mu0, mv0, EAVE)]
    east = [(mu1, mv0, 0), (mu1, mv1, 0), (mu1, mv1, EAVE), (mu1, vm, apex), (mu1, mv0, EAVE)]
    for pts, nu in ((west, -1), (east, 1)):
        wall = [p for p in pts if p[2] <= EAVE]
        tri = [(pts[0][0], mv1, EAVE), (pts[0][0], vm, apex), (pts[0][0], mv0, EAVE)]
        rect_ = [(pts[0][0], mv0, 0), (pts[0][0], mv1, 0), (pts[0][0], mv1, EAVE), (pts[0][0], mv0, EAVE)]
        it.face(pts, C['brick'], deco=brick_deco(rect_) + gable_deco(tri, 'v') + face_openings(rect_, (nu, 0)))
    for v, nv in ((mv0, -1), (mv1, 1)):
        r = [(mu0, v, 0), (mu1, v, 0), (mu1, v, EAVE), (mu0, v, EAVE)]
        it.face(r, C['brick'], deco=brick_deco(r) + face_openings(r, (0, nv)))
    it.face([(mu0, mv0, EAVE), (mu1, mv0, EAVE), (mu1, vm, apex), (mu0, vm, apex)], C['roof'])
    it.face([(mu0, mv1, EAVE), (mu1, mv1, EAVE), (mu1, vm, apex), (mu0, vm, apex)], C['roof'])
    items.append(it.finish())

    # --- living wing: walls, the south gable clad only over the walls, open over the terrace
    it = Item('living-wing')
    gE = lroof(lu1)
    south = [(lu0, lv1, 0), (lu1, lv1, 0), (lu1, lv1, gE), (um, lv1, ltop - 0.04), (lu0, lv1, EAVE)]
    srect = [(lu0, lv1, 0), (lu1, lv1, 0), (lu1, lv1, EAVE), (lu0, lv1, EAVE)]
    sgab = [(lu0, lv1, EAVE), (lu1, lv1, EAVE), (lu1, lv1, gE), (um, lv1, ltop - 0.04)]
    it.face(south, C['brick'], deco=brick_deco(srect) + gable_deco(sgab, 'u') + face_openings(srect, (0, 1)))
    erect = [(lu1, mv1, 0), (lu1, lv1, 0), (lu1, lv1, EAVE), (lu1, mv1, EAVE)]
    eface = [(lu1, mv1, 0), (lu1, lv1, 0), (lu1, lv1, gE), (lu1, mv1, gE)]
    eclad = [(lu1, mv1, EAVE), (lu1, lv1, EAVE), (lu1, lv1, gE), (lu1, mv1, gE)]
    it.face(eface, C['brick'], deco=brick_deco(erect) + gable_deco(eclad, 'v') + face_openings(erect, (1, 0)))
    wrect = [(lu0, mv1, 0), (lu0, lv1, 0), (lu0, lv1, EAVE), (lu0, mv1, EAVE)]
    it.face(wrect, C['brick'], deco=brick_deco(wrect) + face_openings(wrect, (-1, 0)))
    it.face([(lu0, mv1, 0), (lu1, mv1, 0), (lu1, mv1, gE), (um, mv1, ltop - 0.04), (lu0, mv1, EAVE)], C['brick'])
    it.face([(lu0, mv1, EAVE), (lu0, lv1, EAVE), (um, lv1, ltop - 0.04), (um, mv1, ltop - 0.04)], C['roof'])
    it.face([(lu1, mv1, gE), (lu1, lv1, gE), (um, lv1, ltop - 0.04), (um, mv1, ltop - 0.04)], C['roof'])
    items.append(it.finish())

    # --- main roof: two slopes, black fascias, barge boards on the gables
    u0, v0, u1, v1 = main['box']
    it = Item('roof-main', roof=True, after={'garden-wall', 'coping'})   # its corner overhangs the arch wall
    ridge = lambda u: (u, vm, mtop)
    for ve in (v0, v1):
        sl = [(u0, ve, EDGE), (u1, ve, EDGE), ridge(u1), ridge(u0)]
        segs = slices(sl, (1, 0, 0), 0.22, offset=u0)
        it.face(sl, C['roof'], deco=[('lines', segs, mul(C['roof'], 0.72), 0.5, 0.8)])
        it.face([(u0, ve, EDGE - 0.2), (u1, ve, EDGE - 0.2), (u1, ve, EDGE), (u0, ve, EDGE)], C['fascia'], rank=1)
    for ue in (u0, u1):
        for ve in (v0, v1):
            it.face([(ue, ve, EDGE - 0.2), (ue, ve, EDGE), (ue, vm, mtop), (ue, vm, mtop - 0.2)], C['fascia'], rank=1)
    items.append(it.finish())

    # --- living roof: where it rises above the main roof (the valleys run corner to ridge)
    L0, Lv0, L1, Lv1 = liv['box']
    it = Item('roof-living', roof=True)
    # main south slope z = EDGE + (v1 - v) tan; living west slope z = EDGE + (u - L0) tan
    wsl = [(L0, v1, EDGE), (L0, Lv1, EDGE), (um, Lv1, ltop), (um, vm + (v1 - vm) - (um - L0), ltop)]
    wsl[3] = (um, v1 - (um - L0), ltop)
    esl = [(L1, v1, EDGE), (L1, Lv1, EDGE), (um, Lv1, ltop), (um, v1 - (L1 - um), ltop)]
    for sl in (wsl, esl):
        segs = slices(sl, (0, 1, 0), 0.22, offset=Lv1)
        it.face(sl, C['roof'], deco=[('lines', segs, mul(C['roof'], 0.72), 0.5, 0.8)])
    for ue in (L0, L1):
        it.face([(ue, v1, EDGE - 0.2), (ue, Lv1, EDGE - 0.2), (ue, Lv1, EDGE), (ue, v1, EDGE)], C['fascia'], rank=1)
    for ue in (L0, L1):
        it.face([(ue, Lv1, EDGE - 0.2), (ue, Lv1, EDGE), (um, Lv1, ltop), (um, Lv1, ltop - 0.2)], C['fascia'], rank=1)
    items.append(it.finish())

    # the terrace ceiling, seen through the open gable: white panels under the east slope
    if liv.get('soffit'):
        su, sv = liv['soffit']['from']
        it = Item('terrace-ceiling', cast=False)
        g = lambda u: EDGE + (L1 - u) * TAN - 0.12
        cl = [(su, Lv1 - OVER, EAVE), (su, Lv1 - OVER, g(su)), (L1 - (EAVE + 0.12 - EDGE) / TAN, Lv1 - OVER, EAVE)]
        it.face([(su, sv, EAVE), (su, Lv1 - OVER, EAVE), (su, Lv1 - OVER, g(su)), (su, sv, g(su))], C['ceiling'])
        items.append(it.finish())

    # chimney: from the roof surface up
    for c in ROOF.get('chimneys', []):
        it = Item('chimney', after={'roof-living', 'roof-main'})
        cu0, cu1, cv0, cv1 = c['x'] - c['w'] / 2, c['x'] + c['w'] / 2, c['y'] - c['d'] / 2, c['y'] + c['d'] / 2
        base = lambda u: lroof(u) if L0 <= u <= L1 and c['y'] > v1 else EDGE + (vm - abs(c['y'] - vm) - v0) * TAN
        P = lambda u, v, z: (u, v, z)
        top = c['top']
        col = '#e4e0d8'
        it.face([P(cu0, cv0, top), P(cu1, cv0, top), P(cu1, cv1, top), P(cu0, cv1, top)], mul(col, 0.9))
        for (a, b) in (((cu0, cv0), (cu1, cv0)), ((cu1, cv0), (cu1, cv1)), ((cu1, cv1), (cu0, cv1)), ((cu0, cv1), (cu0, cv0))):
            it.face([P(a[0], a[1], base(a[0]) - 0.02), P(b[0], b[1], base(b[0]) - 0.02), P(b[0], b[1], top), P(a[0], a[1], top)], col,
                    deco=[('poly', [P(a[0], a[1], top - 0.18), P(b[0], b[1], top - 0.18), P(b[0], b[1], top), P(a[0], a[1], top)], '#3a3b3e', 1)])
        items.append(it.finish())

    # --- posts (terrace and bike shelter)
    for p in ROOF.get('posts', []):
        u, v = p[0], p[1]; h = p[2] if len(p) > 2 else EAVE
        col = C['bikepost'] if u > mu1 else C['post']
        items.append(box('post', u - 0.06, v - 0.06, u + 0.06, v + 0.06, 0, h, col))

    # --- garage and office: brick box, flat roof slab with a black fascia
    gu0, gv0 = min(p[0] for p in GAR_OUT), min(p[1] for p in GAR_OUT)
    gu1, gv1 = max(p[0] for p in GAR_OUT), max(p[1] for p in GAR_OUT)
    gh = GAR_WALLS[0]['height']
    it = Item('garage')
    f = box_faces(gu0, gv0, gu1, gv1, 0, gh)
    for k, nrm in (('n', (0, -1)), ('s', (0, 1)), ('w', (-1, 0)), ('e', (1, 0))):
        it.face(f[k], C['brick'], deco=brick_deco(f[k], ztop=gh, band=False) + face_openings(f[k], nrm))
    it.face(f['top'], C['roof'])
    items.append(it.finish())
    ru0, rv0, ru1, rv1 = gar['box']
    items.append(box('garage-roof', ru0, rv0, ru1, rv1, gar['height'], gar['height'] + 0.16, C['fascia'], top=mix(C['roof'], '#ffffff', 0.08)))

    # --- garden wall with the arched gate and its metal coping
    for w in H['walls']:
        if w['kind'] != 'garden':
            continue
        t = w['thickness'] / 2
        a, b = w['a'], w['b']
        wu0, wu1 = min(a[0], b[0]) - (t if a[0] == b[0] else 0), max(a[0], b[0]) + (t if a[0] == b[0] else 0)
        wv0, wv1 = min(a[1], b[1]) - (t if a[1] == b[1] else 0), max(a[1], b[1]) + (t if a[1] == b[1] else 0)
        it = Item('garden-wall')
        f = box_faces(wu0, wv0, wu1, wv1, 0, w['height'])
        for k, nrm in (('w', (-1, 0)), ('e', (1, 0)), ('n', (0, -1)), ('s', (0, 1))):
            it.face(f[k], C['brick'], deco=brick_deco(f[k], ztop=w['height'], band=False) + face_openings(f[k], nrm))
        it.face(f['top'], C['brick'])
        items.append(it.finish())
        items.append(box('coping', wu0 - 0.03, wv0, wu1 + 0.03, wv1, w['height'], w['height'] + 0.05, C['coping']))

    # --- bike shelter roof: clear blue polycarbonate falling away from the garage
    for l in ROOF.get('leanTos', []):
        bu0, bv0, bu1, bv1 = l['box']
        it = Item('lean-to', roof=True, cast=False)
        pl = [(bu0, bv0, l['high']), (bu0, bv1, l['high']), (bu1, bv1, l['low']), (bu1, bv0, l['low'])]
        it.face(pl, C['poly'], alpha=0.55, two_sided=True,
                deco=[('lines', slices(pl, (0, 1, 0), 0.16, offset=bv0), mix(C['poly'], '#ffffff', 0.5), 0.6, 0.8)])
        items.append(it.finish())

    # --- hedges, fence, the neighbour's shed wall
    plot = [tuple(p) for p in SITE['plot']['polygon']]
    pc = (sum(p[0] for p in plot) / len(plot), sum(p[1] for p in plot) / len(plot))
    ground_extra = []
    for fnc in SITE['fences']:
        pts = [tuple(p) for p in fnc['points']]
        if fnc['kind'] == 'fence':
            (fu0, fv0), (fu1, fv1) = pts[0], pts[-1]
            it = Item('fence')
            th = 0.05
            h = fnc['h']
            u_ = fu0 - th
            fb = box_faces(u_, min(fv0, fv1), fu0, max(fv0, fv1), 0, h)
            for k in ('w', 'e'):
                face = fb[k]
                low = [(p[0], p[1], min(p[2], h - 0.36)) for p in face]
                lat = [(p[0], p[1], max(p[2], h - 0.34)) for p in face]
                deco = [('lines', slices(low, (0, 0, 1), 0.12, offset=0.0), mul(C['fence'], 0.7), 0.5, 0.9),
                        ('poly', lat, mix(C['fence'], '#ffffff', 0.12), 1),
                        ('lines', slices(lat, (0, 0.7071, 0.7071), 0.09) + slices(lat, (0, 0.7071, -0.7071), 0.09),
                         mul(C['fence'], 0.62), 0.6, 1),
                        ('lines', [[(face[0][0], v, 0), (face[0][0], v, h)] for v in
                                   [min(fv0, fv1) + 1.8 * i for i in range(int(abs(fv1 - fv0) / 1.8) + 1)]],
                         mul(C['fence'], 0.55), 1.6, 1)]
                it.face(face, C['fence'], deco=deco)
            it.face(fb['top'], mul(C['fence'], 0.8))
            it.face(fb['n'], C['fence']); it.face(fb['s'], C['fence'])
            items.append(it.finish())
        elif fnc['kind'] == 'wall':     # vertical boards; in short pieces, so each sorts well against what stands by it
            (u0, v0), (u1, v1) = pts[0], pts[-1]
            L = math.hypot(u1 - u0, v1 - v0)
            du, dv = (u1 - u0) / L, (v1 - v0) / L
            n = max(1, round(L))
            for k in range(n):
                it = Item('shed-wall')
                for side, q in box_faces(L * k / n, -0.06, L * (k + 1) / n, 0.06, 0, fnc['h']).items():
                    if side == 'bottom' or (side == 'w' and k) or (side == 'e' and k < n - 1):
                        continue
                    pp = [(u0 + s * du - t * dv, v0 + s * dv + t * du, z) for s, t, z in q]
                    boards = [('lines', slices(pp, (du, dv, 0), 0.14, offset=0.0), mul(C['shed'], 0.72), 0.5, 0.9)]
                    it.face(pp, mul(C['shed'], 0.7) if side == 'top' else C['shed'], deco=boards if side in 'ns' else [])
                items.append(it.finish())
        elif fnc.get('style') == 'informal':
            wdt = fnc.get('width', 0.9)
            # plant it inside the plot: move the line in by half the width
            inner = offset_polyline(pts, wdt / 2)
            if sum(point_in(plot, p) for p in inner) < len(inner) / 2:
                inner = offset_polyline(pts, -wdt / 2)
            # mulch bed
            ground_extra.append((offset_polyline(inner, wdt * 0.75) + list(reversed(offset_polyline(inner, -wdt * 0.75))), C['mulch']))
            samples = resample(inner, 0.72)
            for u, v in samples:
                if rng.random() < 0.07:
                    continue
                hh = rng.uniform(1.5, 2.5) * fnc['h'] / 1.8
                rx = wdt / 2 * rng.uniform(0.95, 1.45)
                col = mix(C['ghedge'], rng.choice(['#4f6b35', '#2f4a26', '#5b6e3a', '#3d5a2e', '#6b7a3a']), 0.45)
                it = Item('shrub')
                bush(it, (u + rng.uniform(-0.15, 0.15), v + rng.uniform(-0.15, 0.15), hh - rx * 1.1), rx, min(rx * 1.15, hh / 2), col)
                items.append(it.finish())
        else:   # clipped hedge, flat top and sides, planted inside the plot line
            wdt = 0.8
            (a0, b0), (a1, b1) = pts[0], pts[-1]
            if abs(b0 - b1) < 1e-6:       # runs along u
                inside_dir = 1 if pc[1] > b0 else -1
                vv0, vv1 = sorted((b0, b0 + inside_dir * wdt))
                n = max(1, round(abs(a1 - a0) / 4))
                for k in range(n):
                    s0 = min(a0, a1) + abs(a1 - a0) * k / n
                    s1 = min(a0, a1) + abs(a1 - a0) * (k + 1) / n
                    items.append(box('hedge', s0, vv0, s1, vv1, 0, fnc['h'], C['hedge'], top=mul(C['hedge'], 1.25), stroke=False))
            else:
                inside_dir = 1 if pc[0] > a0 else -1
                uu0, uu1 = sorted((a0, a0 + inside_dir * wdt))
                items.append(box('hedge', uu0, min(b0, b1), uu1, max(b0, b1), 0, fnc['h'], C['hedge'], top=mul(C['hedge'], 1.25)))

    # --- planters and covers
    for p in SITE['planters']:
        u0_, v0_ = p['x'] - p['w'] / 2, p['y'] - p['d'] / 2
        u1_, v1_ = p['x'] + p['w'] / 2, p['y'] + p['d'] / 2
        mat = p.get('material', 'wood')
        col = C['wood'] if mat == 'wood' else C['stone'] if mat == 'stone' else C['black']
        it = Item('planter')
        add_box(it, u0_, v0_, u1_, v1_, 0, p['h'], col, top=mul(col, 1.3) if p.get('kind') == 'compost' else '#5a4330')
        cover = p.get('cover')
        if cover == 'cloche':
            prof = [(p['x'] + p['w'] / 2 * 0.95 * math.cos(a), p['h'] + p['coverH'] * 0.6 * math.sin(a)) for a in [k * math.pi / 10 for k in range(11)]]
            for vv in (v0_ + 0.03, v1_ - 0.03):
                pass
            ends = [[(uu, v0_ + 0.03, zz) for uu, zz in prof], [(uu, v1_ - 0.03, zz) for uu, zz in prof]]
            it.blob(ends[0] + ends[1], C['cover'], rank=1, alpha=0.92)
            it.lines([[a, b] for a, b in zip(ends[0][1:-1:2], ends[1][1:-1:2])], mul(C['cover'], 0.8), 0.5, rank=1.1)
        elif cover == 'hoops':
            n = 5
            segs = []
            for k in range(n):
                vv = v0_ + 0.1 + (p['d'] - 0.2) * k / (n - 1)
                arc = [(p['x'] + p['w'] / 2 * math.cos(a), vv, p['h'] + p['coverH'] * 0.75 * math.sin(a)) for a in [j * math.pi / 12 for j in range(13)]]
                segs += [[arc[j], arc[j + 1]] for j in range(12)]
            top = [(p['x'], v0_ + 0.1, p['h'] + p['coverH'] * 0.75), (p['x'], v1_ - 0.1, p['h'] + p['coverH'] * 0.75)]
            segs.append(top)
            it.lines(segs, '#f4f5f6', 1.3, rank=1)
            # a few greens in the bed
        if mat != 'black plastic':
            for k in range(3 if cover != 'cloche' else 0):
                cu = p['x'] + rng.uniform(-p['w'] / 4, p['w'] / 4); cv = p['y'] + rng.uniform(-p['d'] / 3, p['d'] / 3)
                bush(it, (cu, cv, p['h'] + 0.12), 0.16, 0.12, '#5d8a3a', rank=0.5)
        items.append(it.finish())

    # --- plants: box shrubs, trees
    for pl in SITE['plants']:
        u, v = pl['x'], pl['y']
        if pl.get('kind') == 'tree':
            it = Item(pl['id'])
            d, h = pl['d'], pl['h']
            trunk = pl.get('trunk', 0.08)
            if pl.get('species') == 'conifer':
                # stacked cones, dark green, the lit side a little lighter
                r = d / 2
                add_box(it, u - trunk / 2, v - trunk / 2, u + trunk / 2, v + trunk / 2, 0, h * 0.12, C['trunk'])
                for k, (z0, z1, f) in enumerate([(0.06, 0.55, 1.0), (0.30, 0.78, 0.76), (0.54, 1.0, 0.5)]):
                    ring = [(u + r * f * math.cos(a), v + r * f * math.sin(a), h * z0) for a in [j * math.pi / 8 for j in range(16)]]
                    it.blob(ring + [(u, v, h * z1)], C['conifer'], rank=1 + k)
                    it.blob([(u - r * f * 0.7, v + r * f * 0.2, h * (z0 + 0.03)), (u - r * f * 0.1, v + r * f * 0.7, h * (z0 + 0.03)),
                             (u, v, h * z1)], mul(C['conifer'], 1.12), rank=1.1 + k, stroke=False, flat=True)
            elif pl.get('species') in ('hazel', 'weeping'):
                # a weeping crown: a dome with curtains hanging down to the lawn
                r = d / 2
                add_box(it, u - trunk / 2, v - trunk / 2, u + trunk / 2, v + trunk / 2, 0, h * 0.85, C['trunk'])
                for k in range(9):
                    a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
                    cu, cv = u + r * 0.62 * math.cos(a), v + r * 0.62 * math.sin(a)
                    bush(it, (cu, cv, h * 0.45), r * 0.42, h * 0.42, '#5f7d3c', rank=1)
                bush(it, (u, v, h * 0.78), r * 0.62, h * 0.26, '#6b8a45', rank=2)
            else:
                r = d / 2
                zc = h - r * 0.9
                add_box(it, u - trunk / 2, v - trunk / 2, u + trunk / 2, v + trunk / 2, 0, zc, C['trunk'])
                base = '#4f7436' if pl['id'] == 'tree-apple' else '#5e8a3e'
                bush(it, (u, v, zc), r, r * 0.9, base, rank=1)
                for k in range(4 if r > 1 else 2):
                    a = rng.uniform(0, 2 * math.pi)
                    bush(it, (u + r * 0.45 * math.cos(a), v + r * 0.45 * math.sin(a), zc + rng.uniform(-0.1, 0.4) * r),
                         r * 0.55, r * 0.5, base, rank=1.5 + k * 0.01, tone=rng.uniform(0.95, 1.1))
                if pl['id'] == 'tree-apple':
                    for k in range(16):
                        a = rng.uniform(0, 2 * math.pi); b = rng.uniform(-0.4, 0.8)
                        q = (u + r * 0.92 * math.cos(a) * math.cos(b), v + r * 0.92 * math.sin(a) * math.cos(b), zc + r * 0.85 * math.sin(b))
                        it.blob(sphere_pts(q, 0.09, 0.09, 6, 3), C['apple'], rank=3)
            items.append(it.finish())
            if pl.get('ring'):
                ground_extra.append(([(u + pl['ring'] / 2 * math.cos(a), v + pl['ring'] / 2 * math.sin(a)) for a in [k * math.pi / 12 for k in range(24)]], C['mulch']))
        else:
            it = Item(pl['id'])
            bush(it, (u, v, pl['h'] / 2), pl['d'] / 2, pl['h'] / 2, '#46703a')
            items.append(it.finish())

    # kerb blocks between the slate strip and the lawn
    for a in SITE['areas']:
        if a['id'] == 'stone-strip':
            ku = min(p[0] for p in a['polygon'])
            kv0, kv1 = min(p[1] for p in a['polygon']), max(p[1] for p in a['polygon'])
            items.append(box('kerb', ku - 0.1, max(kv0, gv1 + 0.05) if False else kv0, ku, kv1, 0, 0.1, C['kerb'], cast=False))

    return items, ground_extra


# ------------------------------------------------------------------ ordering
def order(items, cam):
    du = 1 if cam.cx > 0 else -1
    dv = 1 if cam.cy < 0 else -1          # camera on the +v side
    n = len(items)
    sb = []
    for it in items:
        P = [cam.p(p) for f in it.faces for p in f['pts']]
        sb.append((min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P)))
    names = {}
    for i, it in enumerate(items):
        names.setdefault(it.name, []).append(i)
    before = [set() for _ in range(n)]     # before[j] = items to draw before j
    eps = 1e-3
    for i in range(n):
        for j in range(i + 1, n):
            a, b = items[i], items[j]
            if sb[i][2] <= sb[j][0] or sb[j][2] <= sb[i][0] or sb[i][3] <= sb[j][1] or sb[j][3] <= sb[i][1]:
                continue
            first = None
            if a.name in b.after: first = i
            elif b.name in a.after: first = j
            elif b.roof and not a.roof and b.bb[0] < a.c[0] < b.bb[3] and b.bb[1] < a.c[1] < b.bb[4] and a.bb[5] <= b.bb[5] + 0.05:
                first = i
            elif a.roof and not b.roof and a.bb[0] < b.c[0] < a.bb[3] and a.bb[1] < b.c[1] < a.bb[4] and b.bb[5] <= a.bb[5] + 0.05:
                first = j
            elif a.bb[3] <= b.bb[0] + eps: first = i if du > 0 else j
            elif b.bb[3] <= a.bb[0] + eps: first = j if du > 0 else i
            elif a.bb[4] <= b.bb[1] + eps: first = i if dv > 0 else j
            elif b.bb[4] <= a.bb[1] + eps: first = j if dv > 0 else i
            elif a.bb[5] <= b.bb[2] + eps: first = i
            elif b.bb[5] <= a.bb[2] + eps: first = j
            else:
                first = i if cam.near(a.c) <= cam.near(b.c) else j
            second = j if first == i else i
            before[second].add(first)
    out, done = [], [False] * n
    indeg = [len(b) for b in before]
    after = [[] for _ in range(n)]
    for j in range(n):
        for i in before[j]:
            after[i].append(j)
    import heapq
    heap = [(cam.near(items[i].c), i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    while len(out) < n:
        if not heap:     # a cycle: break it at the farthest item left
            i = min((k for k in range(n) if not done[k]), key=lambda k: cam.near(items[k].c))
            indeg[i] = 0
            heapq.heappush(heap, (cam.near(items[i].c), i))
        _, i = heapq.heappop(heap)
        if done[i]:
            continue
        done[i] = True
        out.append(items[i])
        for j in after[i]:
            indeg[j] -= 1
            if indeg[j] == 0 and not done[j]:
                heapq.heappush(heap, (cam.near(items[j].c), j))
    return out


# ------------------------------------------------------------------ drawing
class Canvas:
    def __init__(self):
        self.ops = []       # ('poly', pts, fill, alpha, stroke, sw) | ('line', pts, color, width, alpha) | ('shadow', pts)

    def poly(self, pts, fill, alpha=1.0, stroke=None, sw=0.7):
        if len(pts) >= 3:
            fill = vivid(fill) if isinstance(fill, str) else (fill[0], vivid(fill[1]), vivid(fill[2]))
            self.ops.append(('poly', pts, fill, alpha, vivid(stroke) if stroke else None, sw))

    def line(self, pts, color, width=1.0, alpha=1.0):
        self.ops.append(('line', pts, vivid(color), width, alpha))


def draw_item(cv, it, cam):
    faces = []
    for f in it.faces:
        if f['kind'] == 'face':
            n = f['n']
            vis = dot(n, cam.C)
            if vis <= 1e-6:
                if not f['two']:
                    continue
                n = (-n[0], -n[1], -n[2])
            faces.append((f['rank'], cam.near(centroid(f['pts'])), f, n))
        else:
            faces.append((f['rank'], cam.near(centroid(f['pts'])), f, None))
    faces.sort(key=lambda t: (t[0], t[1]))
    for _, _, f, n in faces:
        if f['kind'] == 'face':
            k = cam.shade(n) if f['shade'] else 1
            up = n[2] > 0.6
            fill = ('lin', mul(f['color'], k * (1.04 if up else 1.07)), mul(f['color'], k * (0.96 if up else 0.88)))
            edge = mix(mul(f['color'], k), '#ffffff', 0.25 if up else 0.12)
            cv.poly([cam.p(p) for p in f['pts']], fill, f['alpha'], edge if f['stroke'] else mul(f['color'], k), 0.7)
            for d in f['deco']:
                if d[0] == 'poly':
                    if d[2] == C['glass']:
                        cv.poly([cam.p(p) for p in d[1]], ('lin', mul('#8cc0e6', k), mul('#2a4a6e', k)), 1)
                    else:
                        cv.poly([cam.p(p) for p in d[1]], mul(d[2], k), d[3] if len(d) > 3 else 1)
                elif d[0] == 'lines':
                    w = d[3] if len(d) > 3 else 0.6
                    a = d[4] if len(d) > 4 else 1
                    for s in d[1]:
                        cv.line([cam.p(p) for p in s], mul(d[2], k), w, a)
        elif f['kind'] == 'hull':
            h = hull([cam.p(p) for p in f['pts']])
            if f.get('flat'):
                cv.poly(h, f['color'], f['alpha'])
            else:   # a glossy round form: lit from the upper left
                cv.poly(h, ('rad', mix(mul(f['color'], 1.25), '#f6ffd0', 0.30), mul(f['color'], 0.62)), f['alpha'])
        else:
            for s in f['segs']:
                cv.line([cam.p(p) for p in s], f['color'], f['width'], f['alpha'])


def shadow_of(it, cam):
    S = cam.S
    pts = []
    for f in it.faces:
        for p in f['pts']:
            x, y, z = X(p)
            if z < 0.01:
                pts.append(cam.p(p)); continue
            t = z / S[2]
            gx, gy = x - S[0] * t, y - S[1] * t
            pts.append(cam.p((gx, -gy, 0)))
            pts.append(cam.p(p[:2] + (0,)))
    return hull(pts)


def render(view, rng_seed=7, labels=False, ground=None, change=None):
    """`ground(cv, cam, stage)` paints extra ground: 'under' right on the lawn, 'over' on top of the beds but
    below the paving. `change(items, cam)` returns the standing items to draw. garden-2027 uses both."""
    cam = Cam(*VIEWS[view])
    rng = random.Random(rng_seed)
    items, ground_extra = build(rng)
    if change:
        items = change(items, cam)
    cv = Canvas()

    # the whole plot sits on the paper like a model: a soft shadow under it
    plot0 = [tuple(p) for p in SITE['plot']['polygon']]
    sx, sy = cam.p((cam.S[0] * -1.4, cam.S[1] * 1.4, 0)), cam.p((0, 0, 0))
    dx, dy = sx[0] - sy[0], sx[1] - sy[1]
    cv.ops.append(('drop', [(x + dx, y + dy + 10) for x, y in (cam.p((u, v, -0.7)) for u, v in plot0)]))

    # ground: a soil base under the plot, the lawn, beds, gravel, paving, the terrace slab
    plot = [tuple(p) for p in SITE['plot']['polygon']]
    ccw = area2(plot) > 0
    sides = []
    for i in range(len(plot)):
        a, b = plot[i], plot[(i + 1) % len(plot)]
        q = [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], -0.7), (a[0], a[1], -0.7)]
        n = newell(q)
        # outward in (u,v): right of the travel direction when the polygon runs counter-clockwise
        dx, dy = b[0] - a[0], b[1] - a[1]
        out_uv = (dy, -dx) if ccw else (-dy, dx)
        nX = norm((out_uv[0], -out_uv[1], 0))
        if dot(nX, cam.C) > 0:
            sides.append((cam.near(centroid(q)), q, nX))
    for _, q, nX in sorted(sides):
        k = cam.shade(nX)
        cv.poly([cam.p(p) for p in q], mul(C['soil'], k), 1, mul(C['soil'], k * 0.75), 0.5)
        cv.poly([cam.p(p) for p in [q[0], q[1], (q[1][0], q[1][1], -0.08), (q[0][0], q[0][1], -0.08)]], mul(C['lawn'], k * 0.9), 1)
    cv.poly([cam.p((u, v, 0)) for u, v in plot], C['lawn'], 1, mul(C['lawn'], 0.75), 0.8)
    # mowing stripes
    if is_convex(plot):
        clip = plot if ccw else list(reversed(plot))
        umin, umax = min(p[0] for p in plot), max(p[0] for p in plot)
        vmin, vmax = min(p[1] for p in plot), max(p[1] for p in plot)
        w = 1.6
        k = 0
        s = umin
        while s < umax:
            if k % 2 == 0:
                band = clip_convex([(s, vmin), (s + w, vmin), (s + w, vmax), (s, vmax)], clip)
                if band:
                    cv.poly([cam.p((u, v, 0)) for u, v in band], mix(C['lawn'], '#ffffff', 0.06), 1)
            s += w; k += 1
    if ground:
        ground(cv, cam, 'under')
    for poly, col in ground_extra:
        cv.poly([cam.p((u, v, 0)) for u, v in poly], col, 1)
    kinds = {'bark': 0, 'gravel': 0, 'paving': 1, 'deck': 2}
    over = ground
    for a in sorted(SITE['areas'], key=lambda a: kinds.get(a['kind'], 1)):
        if over and kinds.get(a['kind'], 1) > 0:
            over(cv, cam, 'over')
            over = None
        poly = [tuple(p) for p in a['polygon']]
        col = {'gravel': C['gravel'], 'bark': C['bark']}.get(a['kind'], C['paving'])
        if a['kind'] == 'deck':     # one step up
            hgt = 0.15
            ccwa = area2(poly) > 0
            ss = []
            for i in range(len(poly)):
                p0, p1 = poly[i], poly[(i + 1) % len(poly)]
                dx, dy = p1[0] - p0[0], p1[1] - p0[1]
                out_uv = (dy, -dx) if ccwa else (-dy, dx)
                nX = norm((out_uv[0], -out_uv[1], 0))
                if dot(nX, cam.C) > 0:
                    q = [(p0[0], p0[1], 0), (p1[0], p1[1], 0), (p1[0], p1[1], hgt), (p0[0], p0[1], hgt)]
                    ss.append((cam.near(centroid(q)), q, nX))
            for _, q, nX in sorted(ss):
                cv.poly([cam.p(p) for p in q], mul(col, cam.shade(nX) * 0.9), 1)
            top = [cam.p((u, v, hgt)) for u, v in poly]
            cv.poly(top, mix(col, '#ffffff', 0.1), 1, mul(col, 0.75), 0.6)
            for s in slices([(u, v, hgt) for u, v in poly[:4]], (1, 0, 0), 0.4) + slices([(u, v, hgt) for u, v in poly[:4]], (0, 1, 0), 0.4):
                cv.line([cam.p(p) for p in s], mul(col, 0.85), 0.5, 0.7)
            continue
        cv.poly([cam.p((u, v, 0)) for u, v in poly], col, 1, mul(col, 0.8), 0.6)
        if a['kind'] == 'paving':
            gp = [(u, v, 0) for u, v in poly]
            if is_convex(poly):
                for s in slices(gp, (1, 0, 0), 0.4) + slices(gp, (0, 1, 0), 0.4):
                    cv.line([cam.p(p) for p in s], mul(col, 0.88), 0.45, 0.8)
        else:   # slate or bark chips
            chips = ['#6b4c39', '#3a281d', '#7a5a44'] if a['kind'] == 'bark' else ['#5b5c60', '#3d3e41', '#7a6a4a']
            r2 = random.Random(3)
            u0, u1 = min(p[0] for p in poly), max(p[0] for p in poly)
            v0, v1 = min(p[1] for p in poly), max(p[1] for p in poly)
            for _ in range(int((u1 - u0) * (v1 - v0) * 5)):
                q = (r2.uniform(u0, u1), r2.uniform(v0, v1), 0)
                if not point_in(poly, q[:2]):
                    continue
                x, y = cam.p(q)
                cv.poly([(x - 1.3, y), (x, y - 0.7), (x + 1.3, y), (x, y + 0.7)], r2.choice(chips), 0.9)

    # shadows of everything standing, as one translucent layer
    shadows = [shadow_of(it, cam) for it in items if it.cast]
    cv.ops.append(('shadows', shadows, [cam.p((u, v, 0)) for u, v in plot]))

    for it in order(items, cam):
        draw_item(cv, it, cam)

    # a compass: north is a direction in (u, v)
    nu, nv = H['meta']['north']
    return cv, cam, (nu, nv)


def bounds(cv):
    xs, ys = [], []
    for op in cv.ops:
        if op[0] in ('poly', 'line', 'drop'):
            for x, y in op[1]:
                xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def to_svg(cv, cam, north, view, name='Our home', note='isometric, drawn from data/home.json'):
    x0, y0, x1, y1 = bounds(cv)
    m, top = 70, 110
    W, Hh = x1 - x0 + 2 * m, y1 - y0 + m + top
    ox, oy = m - x0, top - y0
    f = lambda pts: ' '.join('%.1f,%.1f' % (x + ox, y + oy) for x, y in pts)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {Hh:.0f}" width="{W:.0f}" height="{Hh:.0f}" '
           f'font-family="Georgia, \'Times New Roman\', serif">',
           '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
           '<stop offset="0" stop-color="#e3f0fa"/><stop offset="1" stop-color="#fbfaf5"/></linearGradient>'
           '<filter id="soft" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="3"/></filter>'
           '<filter id="drop" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="14"/></filter></defs>',
           f'<rect width="{W:.0f}" height="{Hh:.0f}" fill="url(#sky)"/>']
    grads = {}

    def paint(fill):
        if isinstance(fill, str):
            return fill
        key = fill
        if key not in grads:
            gid = 'g%d' % len(grads)
            if fill[0] == 'lin':
                grads[key] = (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
                              f'<stop offset="0" stop-color="{fill[1]}"/><stop offset="1" stop-color="{fill[2]}"/></linearGradient>')
            else:
                grads[key] = (f'<radialGradient id="{gid}" cx="0.38" cy="0.32" r="0.75" fx="0.36" fy="0.28">'
                              f'<stop offset="0" stop-color="{fill[1]}"/><stop offset="1" stop-color="{fill[2]}"/></radialGradient>')
        return 'url(#%s)' % grads[key].split('"')[1]

    body = []
    for op in cv.ops:
        if op[0] == 'poly':
            _, pts, fill, a, stroke, sw = op
            s = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ''
            o = f' fill-opacity="{a:.2f}"' if a < 1 else ''
            body.append(f'<polygon points="{f(pts)}" fill="{paint(fill)}"{o}{s}/>')
        elif op[0] == 'line':
            _, pts, col, w, a = op
            o = f' stroke-opacity="{a:.2f}"' if a < 1 else ''
            body.append(f'<polyline points="{f(pts)}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"{o}/>')
        elif op[0] == 'drop':
            body.append(f'<polygon points="{f(op[1])}" fill="#2c4466" opacity="0.18" filter="url(#drop)"/>')
        elif op[0] == 'shadows':
            body.append(f'<clipPath id="plotclip"><polygon points="{f(op[2])}"/></clipPath>')
            body.append('<g clip-path="url(#plotclip)"><g opacity="0.26" filter="url(#soft)">')
            for pts in op[1]:
                if len(pts) >= 3:
                    body.append(f'<polygon points="{f(pts)}" fill="#24406a"/>')
            body.append('</g></g>')
    out.append('<defs>' + ''.join(grads.values()) + '</defs>')
    out += body
    # title and compass
    title = TITLES[view]
    out.append(f'<text x="{m}" y="58" font-size="34" fill="#2b2d31">{name}</text>')
    out.append(f'<text x="{m}" y="86" font-size="17" fill="#6b6e72" font-style="italic">{title} · {note}</text>')
    nu, nv = north
    a = cam.p((nu, nv, 0)); o = cam.p((0, 0, 0))
    dx, dy = a[0] - o[0], a[1] - o[1]
    L = math.hypot(dx, dy); dx, dy = dx / L, dy / L
    cx, cy, r = W - m - 30, 62, 30
    out.append(f'<g stroke="#2b2d31" fill="none" stroke-width="1.2"><circle cx="{cx}" cy="{cy}" r="{r}" stroke-opacity="0.35"/></g>')
    tip = (cx + dx * r * 0.9, cy + dy * r * 0.9)
    l = (cx - dy * 7 - dx * 8, cy + dx * 7 - dy * 8); rr = (cx + dy * 7 - dx * 8, cy - dx * 7 - dy * 8)
    out.append(f'<polygon points="{tip[0]:.1f},{tip[1]:.1f} {l[0]:.1f},{l[1]:.1f} {cx:.1f},{cy:.1f} {rr[0]:.1f},{rr[1]:.1f}" fill="#2b2d31"/>')
    nx, ny = cx + dx * (r + 14), cy + dy * (r + 14)
    out.append(f'<text x="{nx:.1f}" y="{ny + 6:.1f}" font-size="16" text-anchor="middle" fill="#2b2d31">N</text>')
    out.append('</svg>')
    return '\n'.join(out), (W, Hh, ox, oy)


# ------------------------------------------------------------------ quick raster preview (no anti-aliasing)
def to_png(cv, size, path, scale=0.5):
    W, Hh, ox, oy = size
    w, h = int(W * scale), int(Hh * scale)
    img = bytearray(bytes((240, 245, 248)) * (w * h))

    def tr(pts): return [((x + ox) * scale, (y + oy) * scale) for x, y in pts]

    def spans(pts):
        ys = [p[1] for p in pts]
        y0, y1 = max(0, math.ceil(min(ys) - 0.5)), min(h - 1, math.floor(max(ys) - 0.5))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
                if (ya <= yc) != (yb <= yc):
                    xs.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                a, b = max(0, math.ceil(xs[k] - 0.5)), min(w - 1, math.floor(xs[k + 1] - 0.5))
                if b >= a:
                    yield y, a, b

    def fill(pts, col, alpha):
        if not isinstance(col, str):
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            bx0, by0 = min(xs), min(ys)
            bw, bh = max(1e-3, max(xs) - bx0), max(1e-3, max(ys) - by0)
            c1, c2 = rgb(col[1]), rgb(col[2])
            for y, a, b in spans(pts):
                for x in range(a, b + 1):
                    if col[0] == 'lin':
                        t = (y + 0.5 - by0) / bh
                    else:
                        t = math.hypot((x + 0.5 - bx0) / bw - 0.38, (y + 0.5 - by0) / bh - 0.32) / 0.75
                    t = max(0.0, min(1.0, t))
                    i = (y * w + x) * 3
                    for k in range(3):
                        c = c1[k] + (c2[k] - c1[k]) * t
                        img[i + k] = int(img[i + k] * (1 - alpha) + c * alpha)
            return
        c = rgb(col)
        if alpha >= 0.99:
            for y, a, b in spans(pts):
                i = (y * w + a) * 3
                img[i:i + (b - a + 1) * 3] = bytes(c) * (b - a + 1)
        else:
            for y, a, b in spans(pts):
                for x in range(a, b + 1):
                    i = (y * w + x) * 3
                    for k in range(3):
                        img[i + k] = int(img[i + k] * (1 - alpha) + c[k] * alpha)

    def seg(p, q, wd):
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * wd / 2, dx / L * wd / 2
        return [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]

    for op in cv.ops:
        if op[0] == 'poly':
            fill(tr(op[1]), op[2], op[3])
        elif op[0] == 'line':
            pts = tr(op[1])
            for i in range(len(pts) - 1):
                fill(seg(pts[i], pts[i + 1], max(0.8, op[3] * scale)), op[2], op[4] * 0.8)
        elif op[0] == 'drop':
            fill(tr(op[1]), '#2c4466', 0.14)
        elif op[0] == 'shadows':
            mask = bytearray(w * h)
            clipm = bytearray(w * h)
            for y, a, b in spans(tr(op[2])):
                clipm[y * w + a:y * w + b + 1] = b'\x01' * (b - a + 1)
            for pts in op[1]:
                if len(pts) >= 3:
                    for y, a, b in spans(tr(pts)):
                        mask[y * w + a:y * w + b + 1] = b'\x01' * (b - a + 1)
            for i in range(w * h):
                if mask[i] and clipm[i]:
                    j = i * 3
                    img[j] = int(img[j] * 0.74 + 0x24 * 0.26 * 0.6); img[j + 1] = int(img[j + 1] * 0.76 + 0x40 * 0.26 * 0.6); img[j + 2] = int(img[j + 2] * 0.8 + 0x6a * 0.26)
    raw = b''.join(b'\x00' + bytes(img[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + \
        chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    pathlib.Path(path).write_bytes(png)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--view', default='garden', choices=list(VIEWS) + ['all'])
    ap.add_argument('--out', default=str(ROOT / 'illustration'))
    ap.add_argument('--png', help='also write a quick raster preview here (one view)')
    ap.add_argument('--png-scale', type=float, default=0.5)
    args = ap.parse_args()
    views = list(VIEWS) if args.view == 'all' else [args.view]
    outdir = pathlib.Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    for v in views:
        cv, cam, north = render(v)
        svg, size = to_svg(cv, cam, north, v)
        p = outdir / f'isometric-{v}.svg'
        p.write_text(svg)
        print(f'{p.relative_to(ROOT) if p.is_relative_to(ROOT) else p}: {len(cv.ops)} shapes, {size[0]:.0f} x {size[1]:.0f}')
        if args.png:
            png = pathlib.Path(args.png)
            if len(views) > 1:
                png = png.with_name(f'{png.stem}-{v}{png.suffix}')
            to_png(cv, size, png, args.png_scale)


if __name__ == '__main__':
    main()
