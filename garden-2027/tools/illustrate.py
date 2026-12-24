#!/usr/bin/env python3
"""Isometric illustrations of a plan, in the style of illustration/: the house and today's garden come from
tools/draw_isometric.py, the design (beds, paths, sizes) from plans.py.

  python3 garden-2027/tools/illustrate.py                       # plan B+, garden and west lawn
  python3 garden-2027/tools/illustrate.py --plan b --view west

Heights, colours of flowers and furniture are the illustration's own. In the view from the garden the conifers and
the border shrubs that stand in front of the lounge are drawn see-through."""
import argparse, math, multiprocessing, os, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / 'tools')]
import plans as P
import draw_isometric as I

NAMES = {'b': 'Plan B: two garden rooms', 'c': 'Plan C: garden walk', 'b-plus': 'Plan B+: garden rooms with a gravel lounge'}
PERGOLA = {'b': (10.65, 16.85, 13.25, 20.15)}
WOOD, DARKWOOD, CUSHION = '#b98d5e', '#5a4636', '#e9e4d8'
FLOWERS = ['#9a7fc4', '#c9628a', '#e6b93f', '#f4f1ea', '#b04f78', '#8a78c8']


def prism(name, pts, z0, z1, color, top=None, **kw):
    it = I.Item(name, **kw)
    it.face([(u, v, z1) for u, v in pts], top or color, normal=(0, 0, 1))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        it.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], color)
    return it.finish()


def disc(x, y, r, n=28):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def outline(s, grow=0.0):
    """A plan shape as one polygon in (u, v)."""
    if isinstance(s, P.Circ):
        return disc(s.x, s.y, s.r + grow, 48)
    if isinstance(s, P.Way):
        w = s.w / 2 + grow
        return I.offset_polyline(s.l, w) + I.offset_polyline(s.l, -w)[::-1]
    return [tuple(p) for p in s.p]


class Plan:
    def __init__(self, key, view):
        self.view, self.d = view, P.D[key]
        self.style = self.d.get('style', key)
        self.kind = P.classify(self.d)[1]
        self.pergola = self.d.get('pergola') or PERGOLA.get(key)
        plot = [tuple(p) for p in I.SITE['plot']['polygon']]
        self.plot = plot if I.area2(plot) > 0 else plot[::-1]
        self.site()

    def at(self, u, v):
        return self.kind.get((int((u - P.U0) / .1), int(v / .1)))

    def site(self):
        """Move and remove what the plan moves and removes."""
        s, d = I.SITE, self.d
        s['areas'] = [a for a in s['areas'] if a['id'] != 'slate-shed']      # B and C plant the bed by the shed wall
        gone = {b[0] for b in P.BOX} - set(d['box'])
        s['plants'] = [p for p in s['plants'] if p['id'] not in gone]
        ids = iter(['bed-cloche-1', 'bed-cloche-2'])
        for n, x, y, w, h in d['beds']:
            i = {'Herbs': 'bed-low', 'Vegetables': 'bed-long', 'Berries': 'box-black'}.get(n) or next(ids)
            next(p for p in s['planters'] if p['id'] == i).update(x=x, y=y, w=w, d=h)
        next(p for p in s['planters'] if p['id'] == 'compost-bin').update(x=d['compost'][0], y=d['compost'][1])

    # ---------------------------------------------------------------- on the ground
    def ground(self, cv, cam, stage):
        def flat(pts, col, stroke=None, sw=.8):
            pts = I.clip_convex(pts, self.plot)
            cv.poly([cam.p((u, v, 0)) for u, v in pts], col, 1, stroke, sw)
        d = self.d
        if stage == 'under':
            for s in d['soft']:
                if s.k == 'meadow':
                    flat(outline(s), '#a9b25e')
            return
        for s in d['soft']:
            if s.k != 'meadow':
                flat(outline(s), {'planting': '#7d8f55', 'shade': '#5f7a55', 'lawn': I.C['lawn']}[s.k])
        steel = '#8a5236'
        ways = [h for h in d['hard'] if isinstance(h, P.Way)]
        for w in ways:
            flat(outline(w, .06), steel)
        for w in ways:
            flat(outline(w), '#d8cbb4')
        for h in d['hard']:
            if h.k in ('gravel', 'paving') and h not in ways:
                flat(outline(h), '#d8cbb4' if h.k == 'gravel' else I.C['paving'], steel if h.k == 'gravel' else I.mul(I.C['paving'], .75), 1.2)
        rnd = random.Random(5)
        marks = []
        for (i, j), k in self.kind.items():
            q = (P.U0 + (i + rnd.random()) * .1, (j + rnd.random()) * .1, 0)
            inner = all(self.kind.get((i + a, j + b)) == k for a, b in ((4, 0), (-4, 0), (0, 4), (0, -4)))
            if k == 'gravel' and rnd.random() < .16 or k == 'meadow' and inner and rnd.random() < .30:
                marks.append((cam.near(q), k, q))
        for _, k, q in sorted(marks):
            x, y = cam.p(q)
            if k == 'gravel':
                cv.poly([(x - 1.2, y), (x, y - .6), (x + 1.2, y), (x, y + .6)], rnd.choice(['#b5a68c', '#efe6d4', '#a39479']))
            else:                      # long grass, some with a flower
                h = rnd.uniform(6, 13)
                cv.line([(x, y), (x + rnd.uniform(-3, 3), y - h)], rnd.choice(['#8d9c45', '#c3c274', '#7f9440', '#b3b45f']), 1.1)
                if rnd.random() < .13:
                    x, y = x + rnd.uniform(-2, 2), y - h
                    cv.poly(disc(x, y, 1.9, 7), rnd.choice(['#fbf8ea', '#8a78c8', '#e6b93f', '#d9667f']))

    # ---------------------------------------------------------------- standing on it
    def plants(self):
        rnd, out = random.Random(11), []
        cells = [(P.U0 + i * .1, j * .1, k) for (i, j), k in self.kind.items() if k in ('planting', 'shade')]
        rnd.shuffle(cells)
        taken = {}
        for u, v, k in cells:
            gap = .40 if k == 'planting' else .46
            near = [q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in taken.get((int(u // .5) + a, int(v // .5) + b), [])]
            if any(math.dist((u, v), q) < gap for q in near):
                continue
            edge = [self.at(u + a, v + b) for a, b in ((.25, 0), (-.25, 0), (0, .25), (0, -.25))]
            if 'gravel' in edge or 'paving' in edge:       # keep the paths open
                continue
            taken.setdefault((int(u // .5), int(v // .5)), []).append((u, v))
            it = I.Item('tuft')
            if k == 'shade':
                r, h = rnd.uniform(.2, .3), rnd.uniform(.25, .5)
                I.bush(it, (u, v, h / 2), r, h / 2, rnd.choice(['#4d7a50', '#6a9462', '#7fa39a', '#3f6b48']))
                bloom = rnd.random() < .3
                cols = ['#f2f4ee', '#a9bfe0']
            elif rnd.random() < .22:                        # ornamental grass
                h = rnd.uniform(.8, 1.25)
                fan = [(rnd.uniform(-.3, .3), rnd.uniform(-.3, .3)) for _ in range(11)]
                it.lines([[(u, v, 0), (u + a * .5, v + b * .5, h * .65), (u + a, v + b, h)] for a, b in fan],
                         rnd.choice(['#c2b06a', '#a7a75a', '#d0bd86']), 1.5)
                out.append(it.finish())
                continue
            else:
                r, h = rnd.uniform(.2, .3), rnd.uniform(.35, .75)
                I.bush(it, (u, v, h / 2), r, h / 2, rnd.choice(['#5f8a3e', '#6f9648', '#4f7a3c']))
                bloom = True
                # drifts: neighbours mostly share a colour
                cols = [FLOWERS[int((math.sin(u * .8 + 1.4 * math.sin(v * .6)) + 1) / 2 * 5.99)]] * 4 + [rnd.choice(FLOWERS)]
            if bloom:
                c = rnd.choice(cols)
                for n in range(6):
                    a, z = rnd.uniform(0, 6.28), h * rnd.uniform(.75, 1.15)
                    q = (u + r * .8 * math.cos(a), v + r * .8 * math.sin(a), z)
                    it.blob([(q[0] + x, q[1] + y, q[2] + w) for x, y, w in ((.07, 0, 0), (-.07, 0, 0), (0, .07, 0), (0, -.07, 0), (0, 0, .07), (0, 0, -.05))],
                            c, rank=1, flat=True)
            out.append(it.finish())
        return out

    def furniture(self):
        d, out = self.d, []
        B = lambda n, u0, v0, u1, v1, z0, z1, c, **k: out.append(I.box(n, u0, v0, u1, v1, z0, z1, c, **k))
        z = 0
        if d['furn'] == 'pergola':                          # plan B: timber deck with a sofa corner
            z = .15
            for h in d['hard']:
                if h.k == 'deck':
                    (u0, v0), (u1, v1) = h.p[0], h.p[2]
                    top = [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
                    B('deck', u0, v0, u1, v1, 0, z, WOOD, deco={'top': [('lines', I.slices(top, (1, 0, 0), .145), I.mul(WOOD, .72), .6)]})
            B('seat', 11.0, 19.1, 13.6, 19.9, z, z + .4, CUSHION); B('back', 11.0, 19.9, 13.6, 20.05, z, z + .75, DARKWOOD)
            B('seat', 11.0, 17.3, 11.8, 19.05, z, z + .4, CUSHION); B('back', 10.85, 17.3, 11.0, 19.9, z, z + .75, DARKWOOD)
            B('table', 12.2, 17.8, 13.3, 18.5, z, z + .35, WOOD)
        else:                                               # built-in L-shaped bench on gravel
            u0, v0, u1, v1 = d['bench']
            B('bench', u0, v0, u0 + .5, v1 - .5, 0, .4, WOOD); B('bench', u0, v1 - .5, u1, v1, 0, .4, WOOD)
            B('cushion', u0 + .05, v0 + .1, u0 + .47, v1 - .55, .4, .5, CUSHION); B('cushion', u0 + .55, v1 - .47, u1 - .1, v1 - .08, .4, .5, CUSHION)
            for k, c in enumerate(('#8a78c8', '#d8a03f')):
                B('pillow', u0 + .7 + .9 * k, v1 - .24, u0 + 1.12 + .9 * k, v1 - .08, .5, .84, c)
            B('table', u0 + 1.2, v1 - 2.1, u0 + 2.4, v1 - 1.3, 0, .4, WOOD)
        if self.pergola:
            u0, v0, u1, v1 = self.pergola
            for u in (u0 + .06, u1 - .06):
                for v in (v0 + .06, v1 - .06):
                    B('ppost', u - .06, v - .06, u + .06, v + .06, z, 2.3, DARKWOOD)
            for v in (v0 + .06, v1 - .06):
                B('beam', u0 - .1, v - .05, u1 + .1, v + .05, 2.3, 2.46, DARKWOOD)
            for k in range(8):
                u = u0 + .06 + k * (u1 - u0 - .12) / 7
                B('slat', u - .035, v0 - .15, u + .035, v1 + .15, 2.46, 2.58, DARKWOOD)
        # fire circle: a steel bowl and two curved benches
        x, y = d['fire']
        ring = lambda r, zz: [(a, b, zz) for a, b in disc(x, y, r, 20)]
        it = I.Item('fire')
        it.blob(ring(.28, 0) + ring(.42, .38), '#3a3a3c', stroke=False)
        it.blob(ring(.36, .38), '#1f1f20', rank=1, flat=True)
        for r, h, c, k in ((.24, .62, '#e2622a', 2), (.15, .45, '#f7b733', 3)):
            it.blob([(a, b, .4) for a, b in disc(x, y, r, 10)] + [(x, y, .4 + h)], c, rank=k, flat=True)
        out.append(it.finish())
        r, arcs = (1.5, ((-150, 120), (30, 120))) if self.style == 'c' else (1.6, ((-120, 70), (60, 100)))
        for a0, span in arcs:
            n = span // 10
            for k in range(n):
                a, b = (math.radians(a0 + span * q / n) for q in (k, k + 1))
                pts = [(x + q * math.cos(t), y + q * math.sin(t)) for q, t in ((r - .21, a), (r - .21, b), (r + .21, b), (r + .21, a))]
                out.append(prism('curved-bench', pts, 0, .44, WOOD))
        # for bees and birds
        x, y = P.BATH[self.style]
        it = I.Item('bird-bath')
        I.add_box(it, x - .07, y - .07, x + .07, y + .07, 0, .6, '#b9b6ad')
        it.blob([(a, b, .62) for a, b in disc(x, y, .2, 16)] + [(a, b, .76) for a, b in disc(x, y, .42, 20)], '#c9c6bd', rank=1)
        it.blob([(a, b, .77) for a, b in disc(x, y, .33, 20)], '#7fb9d6', rank=2, flat=True)
        out.append(it.finish())
        x, y = P.BEE
        B('bee-post', x - .04, y - .04, x + .04, y + .04, 0, 1.0, DARKWOOD)
        B('bee-hotel', x - .3, y - .13, x + .3, y + .13, 1.0, 1.6, '#d6a24a', top=DARKWOOD)
        out.append(prism('sand', [(P.SAND[0] + .68 * math.cos(t), P.SAND[1] + .47 * math.sin(t)) for t in [k * math.pi / 10 for k in range(20)]], 0, .06, '#e6cf94', cast=False))
        return out

    def change(self, items, cam):
        x, y = self.d['seat']
        side = lambda u, v: cam.R[0] * u - cam.R[1] * v     # left to right in the picture
        front = lambda u, v: cam.cx * u - cam.cy * v        # towards the viewer
        for it in items if self.view == 'garden' else ():
            u, v, _ = it.c
            ahead = front(u, v) - front(x, y)
            if (it.name.startswith('conifer') or it.name == 'shrub') and 0 < ahead < 9 and abs(side(u, v) - side(x, y)) < (6 if it.name != 'shrub' else 3.4):
                it.cast = it.name == 'shrub'
                if it.name != 'shrub':
                    it.faces = [f for f in it.faces if f['kind'] == 'hull']      # no trunk behind glass
                for f in it.faces:
                    f['alpha'] = .13 if it.name != 'shrub' else .25
        return items + self.furniture() + self.plants()


def draw(job):
    key, view, out = job
    plan = Plan(key, view)
    cv, cam, north = I.render(view, ground=plan.ground, change=plan.change)
    svg, _ = I.to_svg(cv, cam, north, view, NAMES[key], 'an idea of how it could look, sizes from the plan')
    f = pathlib.Path(out) / f'{key}-{view}.svg'
    f.write_text(svg)
    return f'{f.name}: {len(cv.ops)} shapes, {len(svg) // 1024} kB'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--plan', nargs='+', default=['b-plus'], choices=list(NAMES))
    ap.add_argument('--view', nargs='+', default=['garden', 'west'], choices=list(I.VIEWS))
    ap.add_argument('--out', default=str(HERE.parent / 'illustrations'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with multiprocessing.Pool(min(4, os.cpu_count() or 1)) as pool:
        for line in pool.imap(draw, [(k, v, a.out) for k in a.plan for v in a.view]):
            print(line)
