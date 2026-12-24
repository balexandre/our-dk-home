#!/usr/bin/env python3
"""Amounts for building a plan, measured on the drawing: areas, edging, digging, gravel, and the timber of the lounge.

  python3 garden-2027/tools/amounts.py            # plan b-plus; the numbers used in ../build.html"""
import math, sys
import plans as P

BASE, TOP = .15, .04            # m: compacted stable gravel, chippings
T_BASE, T_TOP = 2.1, 1.8        # t/m3: compacted in place; 1.8 is what builders' merchants' coverage figures come to


def layers(d):
    return ([l for l in d['soft'] if l.k == 'meadow'] + [P.BED] + [l for l in d['soft'] if l.k != 'meadow']
            + [P.STONE, P.SLATE_NW] + d['hard'] + P.PAV + [P.Poly('house', P.HOUSE)])


def main(key='b-plus'):
    d = P.D[key]
    L = layers(d)

    def at(x, y):
        if not P.inpoly(P.PLOT, x, y):
            return 'out', None
        k = 'lawn', None
        for l in L:
            if l.has(x, y):
                k = l.k, l
        return k

    step, area = .05, {}
    for j in range(int(28.1 / step)):
        for i in range(int(37 / step)):
            k, l = at(P.U0 + (i + .5) * step, (j + .5) * step)
            if k in ('gravel', 'planting', 'shade', 'meadow'):
                n = (k, l.o.get('name') or ('path' if isinstance(l, P.Way) else '%.1f,%.1f' % tuple(l.p[0]) if hasattr(l, 'p') else ''))
                area[n] = area.get(n, 0) + step * step
    for n, a in sorted(area.items()):
        print('  %-9s %-18s %6.1f m2' % (*n, a))
    beds = sum(w * h for *_, w, h in d['beds']) + .8 * .8
    gross = sum(a for (k, _), a in area.items() if k == 'gravel')
    net = gross - beds
    print(f'gravel {gross:.1f} m2, less beds and compost bin {beds:.1f} = {net:.1f} m2 to dig and fill')
    print(f'dig {net * (BASE + TOP):.1f} m3 ({net * (BASE + TOP) * 1.25:.0f} m3 loose)')
    print(f'base {net * BASE:.1f} m3 = {net * BASE * T_BASE:.1f} t; top {net * TOP:.1f} m3 = {net * TOP * T_TOP:.1f} t')

    # steel edging: every place where gravel, a border or the shade bed meets something soft; the bark bed has its edge
    done, edge = [], {}     # done: places measured on earlier shapes, so a shared edge counts once
    soft = {'gravel', 'planting', 'shade', 'lawn', 'meadow'}
    for l in d['soft'] + d['hard']:
        if l.k not in ('gravel', 'planting', 'shade'):
            continue
        mine = set()
        if isinstance(l, P.Circ):
            ring = [(l.x + l.r * math.cos(t / 90 * math.pi), l.y + l.r * math.sin(t / 90 * math.pi)) for t in range(180)]
        elif isinstance(l, P.Way):
            n = []
            for s in (1, -1):
                side = []
                for a, b in zip(l.l, l.l[1:]):
                    q = math.dist(a, b) or 1
                    for p in (a, b):
                        side.append((p[0] - (b[1] - a[1]) / q * s * l.w / 2, p[1] + (b[0] - a[0]) / q * s * l.w / 2))
                n += side[::s]
            ring = n
        else:
            ring = l.p
        for a, b in zip(ring, ring[1:] + ring[:1]):
            q = math.dist(a, b)
            for i in range(int(q / .02)):
                t = (i + .5) / int(q / .02)
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                nx, ny = -(b[1] - a[1]) / q * .05, (b[0] - a[0]) / q * .05
                (k1, l1), (k2, l2) = at(x + nx, y + ny), at(x - nx, y - ny)
                if k1 == k2 or not {k1, k2} <= soft or not {k1, k2} & {'gravel', 'planting', 'shade'}:
                    continue
                if (x < 0 and y < 15.2 and 'shade' not in (k1, k2)):       # along the bark bed's own steel edge
                    continue
                c = (round(x / .06), round(y / .06))
                if any((c[0] + i_, c[1] + j_) in m for m in done for i_ in (-1, 0, 1) for j_ in (-1, 0, 1)):
                    continue
                mine.add(c)
                pair = '/'.join(sorted((k1, k2)))
                edge[pair] = edge.get(pair, 0) + q / int(q / .02)
        done.append(mine)
    print('edging', {k: round(v, 1) for k, v in edge.items()}, 'total %.1f m' % sum(edge.values()))
    return net


if __name__ == '__main__':
    main(*sys.argv[1:])
