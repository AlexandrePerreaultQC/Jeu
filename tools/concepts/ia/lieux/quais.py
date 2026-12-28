"""Ouvrages d'un port : quais de granite, môles, pont à bascule, grue à roue, cabanes sur pilotis, casiers, ancres."""
import numpy as np

from chantier import (UP, Bag, barrel, beam, block, boarding, boulder, coil, cord, crate, flags, flat_at, lantern, lashing, lathe, lengths, mix, net, plank, quad, rope, sheet,
                      shingles, spline, step, sweep, tints, tube, turn, unit)

GRANITE, WET, OAK = (0.80, 0.81, 0.83), (0.40, 0.46, 0.37), (0.72, 0.62, 0.50)


def courses(b, p, q, out, y0, y1, rng, long=(0.9, 1.7), high=0.50, thick=0.6, sea=0.25, tint=GRANITE, ends=0.0):
    """Mur de blocs de granite entre p et q (x, z) ; out : vers où il regarde ; sea : hauteur des algues."""
    p, q, o = np.array((p[0], 0, p[1]), float), np.array((q[0], 0, q[1]), float), unit(np.array((out[0], 0, out[1]), float))
    d = unit(q - p)
    L = np.linalg.norm(q - p)
    n = max(1, round((y1 - y0) / high))
    m = np.stack([d, UP, np.cross(d, UP)], 1)
    for k in range(n):
        h = (y1 - y0) / n
        y = y0 + (k + 0.5) * h
        s = -ends + (rng.uniform(-0.6, 0) if ends else 0.0)
        while s < L + ends - 0.05:
            w = min(rng.uniform(*long), L + ends - s)
            if L + ends - s - w < 0.45:
                w = L + ends - s
            wet = step(sea + 0.45, sea - 0.15, y + rng.uniform(-0.12, 0.12))
            c = mix(tints(rng, tint, 0.09, 0.014), tints(rng, WET, 0.08, 0.012), wet)
            block(b, 'roc', p + d * (s + w / 2) + UP * y - o * (thick / 2 + rng.uniform(-0.035, 0.03)), (w - 0.022, h - 0.018, thick), c, m, 0.045, 0.014, rng)
            s += w


def fender(b, p, out, y1, rng, y0=-1.7):
    """Pieu de défense, plus sombre et vert au ras de l'eau."""
    o = unit(np.array((out[0], 0, out[1]), float))
    a = np.array((p[0], 0, p[1]), float) + o * 0.16
    ys = np.array((y0, -0.1, 0.45, y1 + 0.42))
    tube(b, 'bois', a + UP * ys[:, None], (0.15, 0.15, 0.145, 0.13), 8, tint=np.array((WET, WET, (0.52, 0.47, 0.40), (0.66, 0.58, 0.48))) * 0.95, rng=rng)
    lathe(b, 'fer', [(0.142, -0.10), (0.146, 0.0), (0.09, 0.045), (0, 0.05)], 8, a + UP * (y1 + 0.42), tint=0.55)
    lashing(b, a + UP * (y1 + 0.16), UP, 0.137, width=0.13)


def bollard(b, at, rng, rope_=True):
    lathe(b, 'fer', [(0.20, 0), (0.17, 0.06), (0.13, 0.12), (0.125, 0.42), (0.19, 0.50), (0.19, 0.57), (0.10, 0.63), (0, 0.64)], 10, at, tint=0.42)
    if rope_:
        a = np.linspace(0, 2 * np.pi * 3, 28)
        cord(b, np.stack([np.cos(a) * 0.155, 0.17 + a / a[-1] * 0.16, np.sin(a) * 0.155], 1) + np.asarray(at, float), 0.024, 4)


def ladder(b, p, out, y1, rng, y0=-1.2):
    o = unit(np.array((out[0], 0, out[1]), float))
    d = np.cross(UP, o)
    a = np.array((p[0], 0, p[1]), float) + o * 0.10
    for s in (-0.22, 0.22):
        tube(b, 'fer', [a + d * s + UP * y0, a + d * s + UP * (y1 + 0.75), a + d * s + UP * (y1 + 0.80) - o * 0.45], 0.022, 5, tint=0.5)
    for y in np.arange(y0 + 0.2, y1 + 0.1, 0.32):
        tube(b, 'fer', [a - d * 0.22 + UP * y, a + d * 0.22 + UP * y], 0.016, 5, tint=0.5)


def quay(P, p, q, out, deep, rng, top=1.5, name='quai', bed=-1.7, planks=2.9, posts=3.4, slabs=1.05, skip=(), wet=True):
    """Quai le long de p-q, l'eau du côté « out » : mur, chapeau de bois, pieux, tablier de planches puis dalles sur « deep » mètres."""
    b = Bag()
    P0, P1 = np.array((p[0], 0, p[1]), float), np.array((q[0], 0, q[1]), float)
    o = unit(np.array((out[0], 0, out[1]), float))
    d, L = unit(P1 - P0), np.linalg.norm(P1 - P0)
    courses(b, p, q, out, bed, top - 0.16, rng)
    n = max(1, round(L / 4.2))
    for k in range(n):
        a, c = P0 + d * (L * k / n + 0.01), P0 + d * (L * (k + 1) / n - 0.01)
        beam(b, 'bois', a + o * -0.06 + UP * (top + 0.02), c + o * -0.06 + UP * (top + 0.02), 0.36, 0.34, tint=tints(rng, (0.62, 0.54, 0.45), 0.06), rng=rng)
    for s in np.arange(posts / 2, L, posts):
        if not any(a < s < c for a, c in skip):
            fender(b, (P0 + d * s)[[0, 2]], out, top, rng)
    for s in np.arange(posts, L - 1, posts * 2):
        bollard(b, P0 + d * s - o * 0.62 + UP * (top + 0.06), rng, rng.random() < 0.7)
    m = int(L / 0.31)
    for k in range(m):
        c = P0 + d * ((k + 0.5) * L / m) + UP * (top + 0.055 + rng.uniform(-0.010, 0.010))
        plank(b, 'bois', c - o * (0.25 + rng.uniform(0, 0.03)), c - o * (planks + rng.uniform(-0.10, 0.10)), L / m - 0.014, 0.05, UP, tints(rng, (0.82, 0.75, 0.65), 0.10, 0.012), 0.010, rng, caps=False)
    mid = (P0 + P1) / 2 - o * (deep / 2 + 0.1)
    a, c = P0 - o * 0.3, P1 - o * 0.3
    e, f = P1 - o * deep, P0 - o * deep
    ring = [v + UP * (top - 0.01) for v in (a, c, e, f)]
    if np.dot(np.cross(ring[1] - ring[0], ring[2] - ring[0]), UP) < 0:
        ring = ring[::-1]
    quad(b, 'terre', *ring, tint=0.62)
    wide = deep - planks
    m2 = P0 + d * L / 2 - o * (planks + wide / 2)
    yaw = np.degrees(np.arctan2(d[0], d[2]))
    if wide > 0.6:
        flags(b, lambda x, z: 0 * x + top - 0.01, (m2[0], m2[2]), wide, L, yaw, slabs, rng, tint=(0.74, 0.75, 0.77), high=0.05)
    P.objects.setdefault(name, Bag()).merge(b)
    lo, hi = np.minimum.reduce([v for v in ring]), np.maximum.reduce([v for v in ring])
    P.floors.append([lo[0], hi[0], lo[2], hi[2], top + 0.06])
    return b


def mole(P, path, wide, top, rng, name='mole', bed=-1.9, rocks=None, heads=(False, False)):
    """Môle de blocs, dallé, le long d'une ligne brisée [(x, z)] ; rocks : côté (+1 droite, -1 gauche) des enrochements."""
    b = Bag()
    for p, q in zip(path[:-1], path[1:]):
        p3, q3 = np.array((p[0], 0, p[1]), float), np.array((q[0], 0, q[1]), float)
        d = unit(q3 - p3)
        s = np.cross(UP, d)
        L = np.linalg.norm(q3 - p3)
        for e in (-1, 1):
            a, c = p3 + s * e * wide / 2, q3 + s * e * wide / 2
            courses(b, a[[0, 2]], c[[0, 2]], (s * e)[[0, 2]], bed, top - 0.02, rng, ends=0.35, thick=0.7, high=0.56, long=(1.0, 2.0))
        n = max(1, round(L / 1.25))
        for k in range(n):
            cuts = np.sort(np.concatenate([[-wide / 2 + 0.05, wide / 2 - 0.05], rng.uniform(-0.25, 0.25, 1) + (-0.5 if k % 2 else 0.5)]))
            for u, v in zip(cuts[:-1], cuts[1:]):
                c = p3 + d * ((k + 0.5) * L / n) + s * (u + v) / 2 + UP * (top - 0.02 + rng.uniform(-0.02, 0.02))
                block(b, 'roc', c, (v - u - 0.03, 0.26, L / n - 0.03), tints(rng, GRANITE, 0.08, 0.012), np.stack([s, UP, np.cross(s, UP)], 1), 0.04, 0.02, rng)
        fill = [p3 + s * wide * 0.42 + UP * (top - 0.14), p3 - s * wide * 0.42 + UP * (top - 0.14), q3 - s * wide * 0.42 + UP * (top - 0.14), q3 + s * wide * 0.42 + UP * (top - 0.14)]
        quad(b, 'terre', *(fill if np.dot(np.cross(fill[1] - fill[0], fill[2] - fill[0]), UP) > 0 else fill[::-1]), tint=0.5)
        if rocks:
            for k in range(int(L * 1.5)):
                far = rng.uniform(0.2, 2.6)
                z = rng.uniform(0, L)
                r = rng.uniform(0.8, 1.7)
                c = p3 + d * z + s * rocks * (wide / 2 + far) + UP * (0.75 - far * 0.55 + rng.uniform(-0.2, 0.2))
                low = c[1] < 0.35
                boulder(b, c, (r * 1.2, r * 0.9, r), int(rng.integers(9999)), 1, tint=tints(rng, (0.50, 0.54, 0.47) if low else (0.76, 0.78, 0.80), 0.08, 0.012), cuts=9)
        lo, hi = np.minimum(p3, q3) - wide * 0.4, np.maximum(p3, q3) + wide * 0.4
        P.floors.append([lo[0], hi[0], lo[2], hi[2], top + 0.12])
    P.objects.setdefault(name, Bag()).merge(b)
    return b


def bascule(rng, span=9.0, wide=2.6, rise=0.35, paint=('blanc', (0.95, 0.93, 0.88)), band=('rouge', (0.92, 0.88, 0.84)), open_=0.0):
    """Pont à deux volées le long de x, centré ; y = 0 au tablier. Portiques, fléaux à contrepoids, chaînes. open_ : degrés de levée."""
    b = Bag()
    for e in (-1, 1):
        h = Bag()                                                                          # côté droit ; l'autre en miroir
        x0 = span / 2 + 0.25                                                                 # la charnière
        tip = 0.06
        lift = lambda x: rise * (1 - ((x / x0) ** 2))
        leaf = Bag()
        n = int((x0 - tip) / 0.27)
        for k in range(n):
            x = x0 - (k + 0.5) * (x0 - tip) / n
            plank(leaf, 'bois', (x, lift(x) + 0.05, -wide / 2), (x, lift(x) + 0.05, wide / 2), (x0 - tip) / n - 0.012, 0.06, UP, tints(rng, (0.80, 0.72, 0.61), 0.09), 0.010, rng, back=True)
        xs = np.linspace(tip, x0 + 0.3, 7)
        for z in (-wide / 2 + 0.12, 0, wide / 2 - 0.12):
            sweep(leaf, 'bois', np.stack([xs, lift(np.minimum(xs, x0)) - 0.12, 0 * xs + z], 1), np.array(((-0.08, -0.12), (-0.08, 0.12), (0.08, 0.12), (0.08, -0.12))), UP, 0.62, rng, flat=True)
        for z in (-wide / 2 + 0.03, wide / 2 - 0.03):
            for x in np.linspace(tip + 0.15, x0 - 0.35, 5):
                beam(leaf, paint[0], (x, lift(x), z), (x, lift(x) + 1.0, z), 0.075, 0.075, tint=paint[1], rng=rng)
            for y in (0.55, 1.0):
                sweep(leaf, paint[0], np.stack([xs[:-1], lift(xs[:-1]) + y, 0 * xs[:-1] + z], 1), np.array(((-0.045, -0.04), (-0.045, 0.04), (0.045, 0.04), (0.045, -0.04))), UP, paint[1], rng, flat=True)
        ring = np.array((x0 * 0.26, lift(x0 * 0.26) + 0.05, 0))
        up = turn(0, 0, 0)
        h.merge(leaf)
        px, top = x0 + 0.55, 4.7
        for z in (-wide / 2 - 0.22, wide / 2 + 0.22):                                          # portique
            beam(h, paint[0], (px, -0.25, z), (px - 0.10, top, z), 0.30, 0.30, tint=paint[1], rng=rng)
            for y0, y1 in ((0.9, 1.35), (2.4, 2.85)):
                beam(h, band[0], (px - 0.005, y0, z), (px - 0.015, y1, z), 0.325, 0.325, tint=band[1], rng=rng)
            tube(h, 'bois', [(px + 1.9, -0.3, z), (px + 0.05, 2.7, z)], 0.09, 7, tint=OAK, rng=rng)
            lathe(h, paint[0], [(0.24, top), (0.24, top + 0.07), (0.05, top + 0.42), (0, top + 0.44)], 4, (px - 0.10, 0, z), tint=paint[1], facets=True)
        beam(h, paint[0], (px - 0.1, top - 0.22, -wide / 2 - 0.35), (px - 0.1, top - 0.22, wide / 2 + 0.35), 0.26, 0.30, tint=paint[1], rng=rng)
        beam(h, band[0], (px - 0.1, top - 0.75, -wide / 2 - 0.2), (px - 0.1, top - 0.75, wide / 2 + 0.2), 0.16, 0.18, tint=band[1], rng=rng)
        for z in (-0.75, 0.75):                                                                # croix de Saint-André du fronton
            tube(h, paint[0], [(px - 0.1, top - 0.70, z), (px - 0.1, top - 0.26, -z)], 0.045, 5, tint=paint[1])
        a, c = np.array((x0 * 0.27, top + 0.72)), np.array((px + 3.1, top - 0.62))               # fléaux
        for z in (-wide / 2 + 0.05, wide / 2 - 0.05):
            beam(h, paint[0], (*a, z), (*c, z), 0.20, 0.26, tint=paint[1], rng=rng)
            cord(h, np.array(((a[0] + 0.05, a[1] - 0.12, z), (x0 * 0.26, lift(x0 * 0.26) + 0.1, z))), 0.026, 5, 0.55)
            lashing(h, (a[0] + 0.05, a[1], z), (1, -0.2, 0), 0.16, width=0.12)
        for q in (0.0, 0.33, 0.62):
            m = a + (c - a) * q
            beam(h, paint[0], (*m, -wide / 2), (*m, wide / 2), 0.14, 0.16, tint=paint[1], rng=rng)
        crate(h, (c[0] - 0.35, c[1] - 0.45, 0), (1.0, 0.85, wide + 0.1), rng, (0.72, 0.62, 0.50), slats=3)       # contrepoids : une caisse de pierres
        for k in range(9):
            boulder(h, (c[0] - 0.35 + rng.uniform(-0.3, 0.3), c[1] + 0.42 + rng.uniform(-0.05, 0.08), -wide / 2 + (k + 0.5) * wide / 9), (0.42, 0.36, 0.42), int(rng.integers(999)), 1, tint=tints(rng, 0.80 * np.ones(3), 0.08))
        cord(h, np.array(((c[0] - 0.35, c[1] - 0.45, 0), (c[0] - 0.40, 0.95, 0))), 0.018, 4)
        lantern(h, (px - 0.36, top - 0.40, wide / 2 + 0.10), 1.25, light=e > 0, reach=9, force=1.2, pool=2.8)
        lantern(h, (px - 0.36, top - 0.40, -wide / 2 - 0.10), 1.25, pool=2.8, force=1.2)
        b.merge(h if e > 0 else h.mirrored())
    return b


def crane(rng, load='caisse'):
    """Grue de quai : tourelle de planches sur un rond de pierre, flèche double, roue de carrier. La flèche vers +z, y = 0 au quai."""
    b = Bag()
    r = 1.75
    for k in range(3):                                                                        # rond de granite
        n = 11
        for i in range(n):
            a = (i + 0.5 * (k % 2)) * 2 * np.pi / n
            block(b, 'roc', (np.sin(a) * (r - 0.25), 0.19 + k * 0.38, np.cos(a) * (r - 0.25)), (2 * np.pi * r / n - 0.03, 0.365, 0.52), tints(rng, GRANITE, 0.08, 0.012), turn(np.degrees(a)), 0.045, 0.02, rng)
    lathe(b, 'bois', [(r - 0.02, 1.13), (r - 0.02, 1.27), (0, 1.27)], 12, tint=(0.60, 0.52, 0.43), facets=True)
    sides, w = 8, 1.34                                                                         # tourelle à huit pans
    for i in range(sides):
        a = (i + 0.5) * 2 * np.pi / sides
        n = np.array((np.sin(a), 0, np.cos(a)))
        half = w * np.tan(np.pi / sides)
        s_axis = np.cross(UP, n)
        at = flat_at(n * w + UP * 1.27 - s_axis * half, n)
        hole = [(half - 0.24, half + 0.24, 1.25, 1.85)] if i in (2, 5) else []
        boarding(b, at, n, lambda s: 2.7, 2 * half, hole, 'rouge', (0.95, 0.90, 0.86), 0.18, rng=rng)
        if hole:
            quad(b, 'vitre', at(half - 0.24, 1.25, -0.04), at(half + 0.24, 1.25, -0.04), at(half + 0.24, 1.85, -0.04), at(half - 0.24, 1.85, -0.04), 1.0, ((0.1, 0.9), (0.9, 0.9), (0.9, 0.1), (0.1, 0.1)))
            for s in (half - 0.28, half + 0.28):
                plank(b, 'blanc', at(s, 1.2, 0.04), at(s, 1.9, 0.04), 0.09, 0.05, n, 0.94, 0.01, rng)
            for y in (1.2, 1.9):
                plank(b, 'blanc', at(half - 0.36, y, 0.05), at(half + 0.36, y, 0.05), 0.09, 0.05, n, 0.94, 0.01, rng)
        c = (np.sin(a + np.pi / sides) * w / np.cos(np.pi / sides), np.cos(a + np.pi / sides) * w / np.cos(np.pi / sides))
        beam(b, 'blanc', (c[0], 1.25, c[1]), (c[0], 3.98, c[1]), 0.15, 0.15, up=n, tint=0.94, rng=rng)
    eave, tip = w / np.cos(np.pi / sides) + 0.38, 6.6
    for i in range(sides):                                                                     # toit en cône
        a0, a1 = i * 2 * np.pi / sides, (i + 1) * 2 * np.pi / sides
        p, q = np.array((np.sin(a0) * eave, 3.78, np.cos(a0) * eave)), np.array((np.sin(a1) * eave, 3.78, np.cos(a1) * eave))
        s_axis = unit(q - p)
        L = np.linalg.norm(q - p)
        t = (p + q) / 2
        long = np.linalg.norm(np.array((0, tip, 0)) - t)
        t_axis = unit(np.array((0, tip, 0)) - t)
        shingles(b, p, s_axis, t_axis, L, long, 'ardoise', (0.52, 0.56, 0.60), 0.32, 0.36, 0.024, rng, clip=lambda s, u, L=L, long=long: abs(s - L / 2) < L / 2 * (1 - u / long) + 0.10)
        b.add('bois', [p, q, (0, tip - 0.03, 0)], ((0, 1, 2), (0, 2, 1)), ((0, 0), (L / 2.4, 0), (L / 4.8, long / 0.6)), 0.45)
        tube(b, 'bois', [p + UP * 0.03, (0, tip + 0.02, 0)], 0.055, 5, tint=0.55, rng=rng)
    lathe(b, 'fer', [(0.09, 0), (0.12, 0.10), (0.03, 0.22), (0.02, 0.9), (0, 0.92)], 8, (0, tip - 0.02, 0), tint=0.5)
    b.add('fer', [(0.0, tip + 0.55, 0.0), (0.75, tip + 0.62, 0), (0.75, tip + 0.86, 0), (0, tip + 0.84, 0)], ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)), ((0, 0), (1, 0), (1, 0.3), (0, 0.3)), (0.72, 0.58, 0.34))
    foot, head = np.array((0, 3.1, 1.0)), np.array((0, 8.9, 6.1))                                # flèche
    for s in (-1, 1):
        beam(b, 'bois', foot + (s * 0.42, 0, 0), head + (s * 0.12, 0, 0), 0.20, 0.30, tint=(0.70, 0.60, 0.48), rng=rng, seg=3, bow=0.12)
        rope(b, head + (s * 0.10, 0.1, 0), (s * 0.4, tip - 0.9, -0.6), 0.05, 0.022)
        beam(b, 'bois', (s * 0.42, 2.9, -1.0), foot + (s * 0.42, 0, 0), 0.20, 0.26, tint=(0.66, 0.56, 0.45), rng=rng)
    for q in (0.18, 0.40, 0.62, 0.84):
        m = foot + (head - foot) * q
        w2 = 0.42 + (0.12 - 0.42) * q
        beam(b, 'bois', m + (-w2, 0.04, 0), m + (w2, 0.04, 0), 0.10, 0.12, tint=0.62, rng=rng)
    tube(b, 'bois', [(0, 4.0, 1.25), (0, 5.9, 3.0), foot + (head - foot) * 0.66], 0.08, 7, tint=0.62, rng=rng)
    wheel = Bag()
    lathe(wheel, 'bois', [(0.0, -0.06), (0.24, -0.06), (0.19, 0.0), (0.24, 0.06), (0.0, 0.06)], 12, tint=(0.55, 0.44, 0.34))
    b.merge(wheel, head + (0, -0.05, 0.10), roll=90)
    y = 1.9
    cord(b, np.array((head + (0, -0.05, 0.34), (0, y + 1.0, head[2] + 0.34))), 0.028, 5)
    cord(b, np.array((head + (0, 0.18, 0.05), foot + (0, 0.55, 0.2))), 0.024, 5)
    c = np.array((0, y, head[2] + 0.34))
    if load == 'caisse':
        crate(b, c, (1.2, 0.75, 0.85), rng)
        for s in (-1, 1):
            for q in (-1, 1):
                cord(b, np.array((c + (0, 1.05, 0), c + (s * 0.61, 0.75, q * 0.43), c + (s * 0.61, 0, q * 0.43))), 0.018, 4)
    else:                                                                                       # filet de tonneaux
        for s, z, h in ((-0.3, 0.1, 0), (0.3, 0.1, 0), (0, -0.2, 0.55)):
            barrel(b, c + (s, h, z), 0.29, 0.72, rng)
    for x in (-1.72, 1.72):                                                                    # roues de carrier, de part et d'autre
        cx = np.array((x, 2.55, -0.15))
        for d in (-0.34, 0.34):
            a = np.linspace(0, 2 * np.pi, 21)
            sweep(b, 'bois', np.stack([0 * a + x + d, cx[1] + 1.45 * np.cos(a), cx[2] + 1.45 * np.sin(a)], 1), np.array(((-0.05, -0.08), (-0.05, 0.08), (0.05, 0.08), (0.05, -0.08))), np.stack([0 * a, np.cos(a), np.sin(a)], 1), (0.74, 0.62, 0.48), rng, flat=True, caps=False)
            for k in range(4):
                t = k * np.pi / 4 + 0.2
                e = np.array((0, np.cos(t), np.sin(t))) * 1.42
                plank(b, 'bois', cx + (d, 0, 0) - e, cx + (d, 0, 0) + e, 0.10, 0.05, (np.sign(d), 0, 0), 0.66, 0.008, rng, back=True)
        for k in range(26):
            t = k * 2 * np.pi / 26
            e = np.array((0, np.cos(t), np.sin(t)))
            plank(b, 'bois', cx + e * 1.40 + (-0.36, 0, 0), cx + e * 1.40 + (0.36, 0, 0), 0.24, 0.035, -e, tints(rng, (0.80, 0.70, 0.56), 0.08), 0.008, rng, back=True)
        tube(b, 'fer', [cx + (-0.55, 0, 0), cx + (0.55, 0, 0)], 0.06, 7, tint=0.5)
    lantern(b, (0, 3.72, eave + 0.02), 1.3, light=True, reach=10, force=1.3, pool=3.4)
    return b


def pot(rng, r=0.27, long=0.72):
    """Casier à homards : arceaux d'osier, lattes et filet."""
    b = Bag()
    for z in np.linspace(-long / 2, long / 2, 3):
        a = np.linspace(-np.pi / 2, np.pi / 2, 9)
        tube(b, 'bois', np.stack([np.sin(a) * r, 0.05 + np.cos(a) * r * 1.15, 0 * a + z], 1), 0.014, 3, tint=(0.70, 0.56, 0.42), rng=rng, caps=False)
    for k in range(4):
        plank(b, 'bois', (-r + (k + 0.5) * r / 2, 0.05, -long / 2 - 0.02), (-r + (k + 0.5) * r / 2, 0.05, long / 2 + 0.02), 0.10, 0.02, UP, tints(rng, (0.72, 0.62, 0.50), 0.08), 0.004, rng, caps=False)
    for a in np.linspace(-1.35, 1.35, 6):
        x, y = np.sin(a) * (r + 0.012), 0.05 + np.cos(a) * (r + 0.012) * 1.15
        plank(b, 'bois', (x, y, -long / 2 - 0.02), (x, y, long / 2 + 0.02), 0.045, 0.014, (np.sin(a), np.cos(a), 0), tints(rng, (0.74, 0.62, 0.48), 0.10), 0.004, rng, back=True, caps=False, sides=False)
    a = np.linspace(-np.pi / 2, np.pi / 2, 7)
    for z in (-long / 2, long / 2):
        P = np.stack([np.stack([np.sin(a) * r, 0.05 + np.cos(a) * r * 1.15, 0 * a + z], 1), np.stack([np.sin(a) * r * 0.25, 0.10 + np.cos(a) * r * 0.5, 0 * a + z * 0.62], 1)], 1)
        sheet(b, 'filet', P, (0.62, 0.72, 0.62))
    return b


def pots(rng, rows=(4, 3, 2)):
    b = Bag()
    for k, n in enumerate(rows):
        for i in range(n):
            b.merge(pot(rng), ((i - (n - 1) / 2) * 0.62 + rng.uniform(-0.03, 0.03), k * 0.37, rng.uniform(-0.06, 0.06)), rng.uniform(-5, 5))
    coil(b, (rows[0] * 0.33 + 0.25, 0.0, 0.2), 0.20, 3)
    return b


def anchor(rng, high=1.7):
    """Ancre à jas appuyée au sol."""
    b = Bag()
    tube(b, 'fer', [(0, 0.05, 0), (0, high, 0)], (0.065, 0.05), 7, tint=0.42)
    beam(b, 'bois', (-0.75, high * 0.86, 0), (0.75, high * 0.86, 0), 0.13, 0.15, tint=(0.62, 0.52, 0.42), rng=rng)
    a = np.linspace(-1.15, 1.15, 11)
    tube(b, 'fer', np.stack([np.sin(a) * 0.66, 0.72 - np.cos(a) * 0.66, 0 * a], 1), (0.045, 0.075, 0.045), 7, tint=0.42)
    for s in (-1, 1):
        e = np.array((s * np.sin(1.15) * 0.66, 0.72 - np.cos(1.15) * 0.66, 0))
        plank(b, 'fer', e + (s * -0.16, -0.06, 0), e + (s * 0.10, 0.20, 0), 0.22, 0.03, (0, 0, 1), 0.45, 0.02, rng, back=True)
    tube(b, 'fer', [(0.10 * np.sin(q), high + 0.10 - 0.10 * np.cos(q), 0) for q in np.linspace(0, 2 * np.pi, 11)], 0.022, 5, tint=0.45, caps=False)
    return b


def sacks(rng, n=6):
    b = Bag()
    for k in range(n):
        r = 0 if k < n * 0.65 else 1
        x = (k if r == 0 else k - n * 0.65 + 0.5) * 0.52
        boulder(b, (x + rng.uniform(-0.04, 0.04), 0.17 + r * 0.30, rng.uniform(-0.08, 0.08)), (0.60, 0.36, 0.80), int(rng.integers(999)), 2, 'toile', tints(rng, (0.70, 0.66, 0.58), 0.08), turn(rng.uniform(-12, 12)), 2, 0.05, 1.0)
        cord(b, np.array([(x + np.sin(a) * 0.07, 0.20 + r * 0.30 + np.cos(a) * 0.07, 0.40) for a in np.linspace(0, 6.28, 7)]), 0.012, 4)
    return b


def steps(b, x, z0, z1, y0, y1, wide, rng, parapet=True, tint=GRANITE):
    """Escalier droit, de (z0, y0) au pied à (z1, y1) en haut, centré en x."""
    n = max(2, round(abs(y1 - y0) / 0.175))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        y = y0 + (y1 - y0) * (k + 1) / n
        cut = wide * rng.uniform(0.36, 0.64)
        for a, w in ((-wide / 2, cut), (-wide / 2 + cut, wide - cut)):
            block(b, 'roc', (x + a + w / 2, y - 0.22, z), (w - 0.02, 0.44, abs(z1 - z0) / n + 0.05), tints(rng, tint, 0.07, 0.010), None, 0.035, 0.012, rng)
    if parapet:
        m = max(2, round(abs(z1 - z0) / 1.15))
        for s in (-1, 1):
            for k in range(m):
                z = z0 + (z1 - z0) * (k + 0.5) / m
                y = y0 + (y1 - y0) * (k + 0.5) / m
                block(b, 'roc', (x + s * (wide / 2 + 0.24), y + 0.10, z), (0.46, 1.35, abs(z1 - z0) / m - 0.02), tints(rng, tint, 0.08, 0.012), None, 0.05, 0.03, rng)
