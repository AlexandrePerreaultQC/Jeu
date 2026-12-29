"""Ce que les villages côtiers ont en commun : bateaux, pontons, séchoirs, mâts, cabestan, filets.

Chaque fonction rend un sac (Bag) posé à l'origine, la proue ou la face vers +z.
"""
import numpy as np

from chantier import (UP, Bag, barrel, beam, boulder, cord, crate, fish, lantern, lashing, lathe, mix, net, oar, plank, rope, sheet, shield,
                      spline, step, strakes, sweep, tints, tube, turn, unit)

# Coupe d'une coque nordique, du plat-bord (1, 0) à la quille (0, 1) : flancs évasés, bouchains ronds, fond en V.
_SECTION = spline([(1.0, 0.0, 0), (1.035, 0.17, 0), (1.0, 0.36, 0), (0.89, 0.55, 0), (0.71, 0.715, 0), (0.48, 0.845, 0), (0.25, 0.935, 0), (0.045, 1.0, 0)], 80)
_FAR = np.linspace(0, 1, 80)


def section(f):
    return np.interp(f, _FAR, _SECTION[:, 0]), np.interp(f, _FAR, _SECTION[:, 1])


def curl(start, reach, high, turns=1.25, size=0.42, back=False):
    """Courbe d'une étrave : elle monte puis s'enroule en crosse. Dans le plan yz, vers +z (ou -z)."""
    y, z = start
    way = -1 if back else 1
    lift = [(0, y, z), (0, y + 0.30 * high, z + way * 0.62 * reach), (0, y + 0.72 * high, z + way * reach)]
    cy, cz = y + high, z + way * (reach - size * 0.75)
    a = np.linspace(-0.35, 2 * np.pi * turns, 11)
    r = size * np.linspace(1.0, 0.24, 11)
    spiral = [(0, cy + ri * np.sin(ai), cz + way * ri * np.cos(ai)) for ai, ri in zip(a, r)]
    return spline(lift + spiral, 46)


def beast(bag, path, wide, tall, mat='bois', tint=0.7, rng=None, tone=(0.86, 0.70, 0.36)):
    """Tête de l'étrave : un oiseau de mer au long bec, col cannelé et crête (dessin à nous)."""
    p = np.asarray(path, float)
    m = len(p)
    t = np.linspace(0, 1, m)
    w = np.interp(t, (0, 0.55, 0.72, 0.80, 0.90, 1.0), (wide, wide * 0.72, wide * 1.15, wide * 1.10, wide * 0.55, wide * 0.18))
    h = np.interp(t, (0, 0.55, 0.72, 0.80, 0.90, 1.0), (tall, tall * 0.80, tall * 1.25, tall * 1.10, tall * 0.46, tall * 0.16))
    sect = np.array([(-0.5, -0.32), (-0.5, 0.32), (-0.26, 0.5), (0.26, 0.5), (0.5, 0.32), (0.5, -0.32), (0.26, -0.5), (-0.26, -0.5)])
    sweep(bag, mat, p, sect, np.array((0.0, 0, 1)) if abs(p[1][2] - p[0][2]) < abs(p[1][1] - p[0][1]) else UP, tint, rng, flat=True, scale=np.stack([w, h], 1))
    d = unit(np.gradient(p, axis=0))
    k = int(0.76 * m)
    n = unit(np.cross(np.array((1.0, 0, 0)), d[k]))
    n = n if n[1] > 0 else -n
    for s in (-1, 1):                                                            # yeux cerclés
        e = p[k] + np.array((s * w[k] * 0.52, 0, 0)) + n * h[k] * 0.16
        b = Bag()
        lathe(b, 'fer', [(0.055, 0), (0.05, 0.018), (0.03, 0.022)], 8, tint=0.55)
        lathe(b, 'lueur', [(0.03, 0.016), (0.02, 0.030), (0, 0.034)], 8, tint=tone)
        bag.merge(b, e, matrix=turn(0, 0, -90 * s) * (tall / 0.26))
    for q in (0.50, 0.56, 0.62, 0.68):                                           # crête
        i = int(q * m)
        n = unit(np.cross(np.array((1.0, 0, 0)), d[i]))
        n = -n if np.dot(n, d[k]) > 0 else n
        base, tip = p[i] + n * h[i] * 0.42, p[i] + n * (h[i] * 0.5 + tall * 0.75) - d[i] * tall * 0.35
        plank(bag, mat, base, tip, tall * 0.42, 0.045, (1, 0, 0), np.asarray(tint) * 0.9, 0.01, rng, back=True, ends=((0, 0), (-tall * 0.28, 0.0)))
    return bag


def hull_shape(L, half, deep, sheer=(0.0, 1.0), rocker=0.55, fine=2.2):
    """Coque à flot : S(t, f), t de la proue (+z) à la poupe, f du plat-bord à la quille ; y = 0 sous la quille au milieu."""
    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        s = 2 * t - 1
        a = np.abs(s)
        b = half * np.maximum(1 - a ** fine, 0) ** 0.80 + 0.03
        top = deep + sheer[0] * a ** 2 + sheer[1] * a ** 3.2
        low = rocker * deep * a ** 3.4 + (top - rocker * deep - 0.10) * step(0.90, 1.0, a) * 0.85
        x, y = section(f)
        x = x * (1 - 0.25 * a ** 3 * np.sin(np.pi * f))
        return np.stack([b * x, top + (low - top) * y, -s * L / 2 * (1 - 0.04 * a ** 2 * y)], -1)
    return S


def boat(rng, L=5.2, half=0.82, deep=0.62, mat='goudron', tint=(1.0, 0.95, 0.9), count=5, inside=(0.62, 0.55, 0.47), rail=None, oars=True, thwarts=3):
    """Barque à clins : bordé, membrures, bancs, plat-bord clair, rames couchées."""
    b = Bag()
    S = hull_shape(L, half, deep, (0.10, 0.42), 0.45)
    strakes(b, mat, S, count, 0.022, 15, tint, rng, 0.10, 2.4, L, down=False, inside=('bois', inside))
    t = np.linspace(0.02, 0.98, 19)
    for s in (-1, 1):
        g = S(t, 0 * t) * (s, 1, 1)
        sweep(b, 'bois', g + UP * 0.01, np.array(((-0.035, -0.03), (-0.035, 0.03), (0.035, 0.03), (0.035, -0.03))), UP, rail or tints(rng, (0.85, 0.78, 0.68), 0.05), rng, flat=True)
    for q in np.linspace(0.16, 0.84, 6):
        f = np.linspace(0.04, 1, 8)
        r = S(np.full(8, q), f) - (0, -0.03, 0)
        r[:, 0] = np.maximum(r[:, 0] - 0.035, 0)
        r = np.vstack([r, r[::-1][1:] * (-1, 1, 1)])
        sweep(b, 'bois', r, np.array(((-0.03, -0.02), (-0.03, 0.02), (0.03, 0.02), (0.03, -0.02))), np.array((0.0, 0, 1)), tints(rng, (0.72, 0.62, 0.50), 0.06), rng, flat=True, caps=False)
    for q in np.linspace(0.28, 0.72, thwarts):
        w = S(np.array(q), np.array(0.28))
        plank(b, 'bois', (-w[0] + 0.02, w[1], w[2]), (w[0] - 0.02, w[1], w[2]), 0.24, 0.035, UP, tints(rng, (0.80, 0.70, 0.58), 0.06), 0.008, rng, back=True)
    keel = S(np.linspace(0, 1, 33), np.ones(33)) * (0, 1, 1)
    tip = [S(np.array(float(q)), np.array(0.0)) * (0, 1, 1) + (0, 0.20, way * 0.05) for q, way in ((0, 1), (1, -1))]
    keel = np.vstack([tip[0], keel, tip[1]])
    d = unit(np.gradient(keel, axis=0))
    keel = keel + np.stack([0 * d[:, 0], d[:, 2], -d[:, 1]], 1) * 0.03                  # vers dehors : dessous au milieu, devant aux bouts
    sweep(b, 'bois', keel, np.array(((-0.038, -0.06), (-0.038, 0.05), (0.038, 0.05), (0.038, -0.06))), np.array((0.0, -1.0, 0.001)), tints(rng, (0.62, 0.52, 0.42), 0.05), rng, flat=True)
    if oars:
        for s in (-1, 1):
            y = S(np.array(0.5), np.array(0.24))[1]
            oar(b, (s * 0.22 * half, y + 0.06, -L * 0.30), (s * 0.40 * half, y + 0.10, L * 0.33), rng)
    return b


def stripes(count, a, b):
    return [a if k % 2 else b for k in range(count)]


def sail(bag, top_left, top_right, drop, belly=0.9, stripe=(0.66, 0.24, 0.19), cloth=(0.93, 0.90, 0.82), bands=9, rng=None, foot=1.0, rows=9, way=None):
    """Voile carrée gonflée, à bandes verticales ; belly : creux vers « way »."""
    a, b = np.asarray(top_left, float), np.asarray(top_right, float)
    way = unit(np.cross(b - a, UP) if way is None else way)
    u, v = np.linspace(0, 1, bands * 2 + 1), np.linspace(0, 1, rows)
    U, V = np.meshgrid(u, v, indexing='ij')
    wide = 1 + (foot - 1) * V
    mid = (a + b) / 2
    P = mid + (b - a) * ((U - 0.5) * wide)[..., None] - UP * (drop * V * (1 - 0.06 * np.sin(np.pi * U)))[..., None]
    P = P + way * (belly * np.sin(np.pi * np.clip(U, 0.02, 0.98)) ** 0.8 * np.sin(np.pi * (0.15 + 0.78 * V)) + 0.03 * np.sin(U * 40))[..., None]
    cols = [np.asarray(stripe if (k // 2) % 2 else cloth) for k in range(len(u) - 1)]
    sheet(bag, 'toile', P, columns=cols)
    for line in (P[0], P[-1], P[:, -1]):
        cord(bag, line, 0.022, 4, 0.9)
    return P


def furled(bag, a, b, r=0.20, tint=(0.88, 0.84, 0.75), rng=None, ties=5, sag=0.10):
    """Voile ferlée sur sa vergue, serrée par des garcettes."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, 15)
    p = a + (b - a) * t[:, None] - UP * (0.12 + sag * np.sin(np.pi * t))[:, None]
    k = r * (0.55 + 0.45 * np.sin(np.pi * t) ** 0.5) * (1 + 0.16 * np.sin(t * ties * 2 * np.pi))
    sect = np.array([(np.cos(x) * (1 + 0.10 * np.cos(5 * x)), np.sin(x) * (0.85 + 0.10 * np.sin(4 * x))) for x in -np.linspace(0, 2 * np.pi, 9, endpoint=False)])
    sweep(bag, 'toile', p, sect, UP, tint, rng, scale=np.stack([k, k], 1))
    for q in (np.arange(ties) + 0.25) / ties:
        c = a + (b - a) * q - UP * (0.12 + sag * np.sin(np.pi * q))
        lashing(bag, c, b - a, r * 0.80, width=0.07)
    return bag


def longship(rng, L=17.0, half=1.85, deep=1.35, stripe=(0.62, 0.22, 0.18), shields=((0.62, 0.20, 0.15), (0.88, 0.84, 0.74)), sail_up=True, mast=8.6, tint=(0.64, 0.50, 0.37), deck=None):
    """Navire long à flot (y = 0 : la ligne d'eau) : proue sculptée, boucliers, mât, voile et gréement.
    deck : hauteur d'un pont de planches où l'on marche (version de jeu), à la place du fond et des bancs."""
    b = Bag()
    S = hull_shape(L, half, deep, (0.25, 1.05), 0.30, 2.6)
    strakes(b, 'bois', S, 9, 0.040, 27, tint, rng, 0.07, 3.4, L, down=False, inside=('bois', (0.50, 0.44, 0.37)), rivets=0.0)
    t = np.linspace(0.015, 0.985, 31)
    for s in (-1, 1):
        g = S(t, 0 * t) * (s, 1, 1)
        sweep(b, 'bois', g + UP * 0.02, np.array(((-0.05, -0.05), (-0.05, 0.05), (0.05, 0.05), (0.05, -0.05))), UP, (0.72, 0.60, 0.46), rng, flat=True)
    keel = S(np.linspace(0, 1, 33), np.ones(33)) * (0, 1, 1) - UP * 0.05
    sweep(b, 'goudron', keel, np.array(((-0.06, -0.09), (-0.06, 0.09), (0.06, 0.09), (0.06, -0.09))), np.array((0.0, 0, 1)), 0.9, rng, flat=True)
    top = float(S(np.array(0.0), np.array(0.0))[1])
    bow = curl((top - 0.55, L / 2 - 0.30), 1.15, 2.3, 0.62, 0.40)
    beast(b, bow, 0.17, 0.27, 'bois', (0.62, 0.50, 0.38), rng)
    stern = curl((top - 0.55, -L / 2 + 0.30), 0.95, 2.0, 1.25, 0.46, back=True)
    k = np.linspace(1, 0.28, len(stern))
    sweep(b, 'bois', stern, np.array([(-0.5, -0.4), (-0.5, 0.4), (-0.3, 0.5), (0.3, 0.5), (0.5, 0.4), (0.5, -0.4), (0.3, -0.5), (-0.3, -0.5)]) * (0.16, 0.26), np.array((0.0, 0, -1)), (0.62, 0.50, 0.38), rng, flat=True, scale=np.stack([k, k], 1))
    if deck is not None:
        f = np.linspace(0, 0.8, 41)
        for q in np.arange(0.10, 0.901, 0.30 / L):
            e = S(np.full(41, q), f)
            w = float(np.interp(-deck - 0.42 * deep, -e[:, 1], e[:, 0])) - 0.05
            y = deck + 0.42 * deep + rng.uniform(-0.008, 0.008)
            plank(b, 'bois', (-w, y, e[0, 2]), (w, y, e[0, 2]), 0.285, 0.05, UP, tints(rng, (0.76, 0.64, 0.50), 0.08), 0.012, rng)
    for q in np.linspace(0.14, 0.86, 9) if deck is None else ():                  # plancher et bancs
        w = S(np.array(q), np.array(0.62))
        z0 = w[2]
        plank(b, 'bois', (0, w[1], z0 + L * 0.044), (0, w[1], z0 - L * 0.044), 1.85 * w[0], 0.05, UP, tints(rng, (0.70, 0.60, 0.48), 0.06), 0.01, rng, caps=False)
        w = S(np.array(q), np.array(0.30))
        plank(b, 'bois', (-w[0] + 0.12, w[1], z0), (w[0] - 0.12, w[1], z0), 0.30, 0.05, UP, tints(rng, (0.76, 0.64, 0.50), 0.06), 0.01, rng, back=True)
    n = 11 if shields else 0
    for s in (-1, 1):
        for i, q in enumerate(np.linspace(0.20, 0.80, n)):
            p, r = S(np.array(q), np.array(0.0)), S(np.array(q), np.array(0.16))
            out = unit(np.array((1.0, 0.22, 0)))
            shield(b, ((r[0] + 0.10) * s, p[1] - 0.12, p[2]), out * (s, 1, 1), 0.40, rng, shields if i % 2 else shields[::-1], 4 if i % 2 else 2)
    foot = float(S(np.array(0.5), np.array(0.62))[1])
    head = np.array((0, foot + mast, 0.35))
    tube(b, 'bois', [(0, foot - 0.4, 0.35), (0, foot + mast * 0.5, 0.35), head], (0.15, 0.13, 0.07), 9, tint=(0.80, 0.68, 0.52), rng=rng)
    yard = head - UP * 0.75
    w = 3.5
    tube(b, 'bois', [yard + (-w, 0, 0.14), yard + (0, 0, 0.14), yard + (w, 0, 0.14)], (0.045, 0.085, 0.045), 7, tint=(0.78, 0.66, 0.50), rng=rng)
    if sail_up is None:
        pass
    elif sail_up:
        P = sail(b, yard + (-w * 0.96, -0.08, 0.16), yard + (w * 0.96, -0.08, 0.16), mast * 0.66, 1.55, stripe, rng=rng, bands=9, way=(0, 0, 1))
        for s, c in ((-1, P[0, -1]), (1, P[-1, -1])):
            e = S(np.array(0.72), np.array(0.0)) * (s, 1, 1)
            rope(b, c, e, 0.05, 0.016)
    else:
        furled(b, yard + (-w * 0.94, 0, 0.14), yard + (w * 0.94, 0, 0.14), rng=rng)
    for s in (-1, 1):
        for q in (0.56, 0.62):
            rope(b, head - UP * 0.35, S(np.array(q), np.array(0.0)) * (s, 1, 1), 0, 0.016)
        rope(b, yard + (s * w, 0, 0.14), S(np.array(0.90), np.array(0.0)) * (s, 1, 1), 0.1, 0.012)
    rope(b, head, bow[14], 0, 0.018)
    rope(b, head, stern[10], 0, 0.018)
    pen = [head + UP * 0.02 + np.array((0, 0.32 * k0, 0)) for k0 in (1, 0)]
    pennant(b, pen[0], (0.35, 0, -1), 1.6, 0.40, stripe)
    lantern(b, stern[18] + (0, 0.02, 0.10), 1.3, light=False, pool=0)
    for q, x in ((0.30, 0.5), (0.68, -0.55), (0.72, 0.35)):
        w = S(np.array(q), np.array(0.62))
        (barrel if x > 0 else crate)(b, (x, w[1] + 0.02 if deck is None else deck + 0.42 * deep + 0.03, w[2]), rng=rng)
    out = Bag()
    return out.merge(b, (0, -0.42 * deep, 0))


def pennant(bag, at, way, long=1.6, wide=0.4, tint=(0.62, 0.22, 0.18), wave=0.16, seed=0, tails=True):
    """Flamme au vent, à deux pointes."""
    at, d = np.asarray(at, float), unit(way)
    side = unit(np.cross(d, UP))
    u, v = np.linspace(0, 1, 9), np.array((0.0, 0.5, 1.0))
    U, V = np.meshgrid(u, v, indexing='ij')
    high = wide * (1 - 0.72 * U)
    notch = np.where(np.isclose(V, 0.5), 1 - 0.28 * (U > 0.99), 1.0) if tails else 1.0
    P = at + d * (long * U * notch)[..., None] - UP * (V * high + 0.10 * U * U * long)[..., None] + side * (wave * U * np.sin(U * 7 + seed))[..., None]
    return sheet(bag, 'toile', P, tint)


def mast(rng, high=9.5, r=0.13, yard=None, nest=False, flag=(0.62, 0.22, 0.18), steps=0, tint=(0.70, 0.60, 0.49), stones=True, wind=(1, 0, -0.25)):
    """Mât planté au village : calé de pierres, haubané, avec sa vergue et sa flamme."""
    b = Bag()
    lean = rng.uniform(-0.12, 0.12, 2)
    top = np.array((lean[0], high, lean[1]))
    tube(b, 'bois', [(0, -0.4, 0), top * 0.5, top], (r * 1.15, r, r * 0.55), 9, tint=tint, rng=rng)
    if stones:
        for a in np.linspace(0, 2 * np.pi, 7, endpoint=False) + rng.uniform(0, 1):
            boulder(b, (np.sin(a) * 0.42, 0.10, np.cos(a) * 0.42), (0.50, 0.42, 0.42), int(rng.integers(9999)), 1, tint=tints(rng, 0.85 * np.ones(3), 0.08))
    if yard:
        y, w = yard
        c = top * y / high
        tube(b, 'bois', [c + (-w, -0.05, 0.12), c + (0, 0, 0.12), c + (w, -0.05, 0.12)], (0.04, 0.075, 0.04), 7, tint=tint, rng=rng)
        lashing(b, c, UP, r, width=0.22)
    if nest:
        y = high * 0.80
        c = top * 0.80
        lathe(b, 'bois', [(0.28, y - 0.10), (0.62, y), (0.68, y + 0.45), (0.70, y + 0.90)], 10, (c[0], 0, c[2]), per=tints(rng, (0.70, 0.60, 0.48), 0.08, 0.02, 10), rng=rng)
        lathe(b, 'bois', [(0.70, y + 0.90), (0.64, y + 0.90), (0.62, y + 0.45), (0.56, y + 0.02), (0.0, y + 0.02)], 10, (c[0], 0, c[2]), tint=0.45)
        for k in (0.12, 0.72):
            rr = 0.645 + 0.05 * k
            tube(b, 'bois', [(c[0] + np.sin(a) * rr, y + k, c[2] + np.cos(a) * rr) for a in np.linspace(0, 2 * np.pi, 13)], 0.030, 4, tint=0.55, caps=False)
    for k in range(steps):
        y = 0.7 + k * 0.42
        c = top * y / high
        beam(b, 'bois', c + (-0.26, 0, 0), c + (0.26, 0, 0), 0.05, 0.05, tint=0.6, rng=rng)
    if flag is not None:
        pennant(b, top + (0, 0.02, 0), wind, 1.9, 0.42, flag, seed=int(rng.integers(9)))
        lathe(b, 'fer', [(0.06, high), (0.06, high + 0.05), (0, high + 0.11)], 7, (top[0], 0, top[2]), tint=0.7)
    return b, top


def pier(ground, path, wide=2.4, high=1.15, rng=None, bay=2.6, rail=(), tint=(0.74, 0.68, 0.60), posts=1.0, end=True):
    """Ponton sur pieux, le long d'un chemin [(x, z)] en ligne droite par morceaux ; ground donne le fond."""
    b = Bag()
    for part, (p, q) in enumerate(zip(path[:-1], path[1:])):
        p, q = np.array((p[0], 0, p[1]), float), np.array((q[0], 0, q[1]), float)
        d = unit(q - p)
        side = np.cross(UP, d)
        L = np.linalg.norm(q - p)
        n = max(1, round(L / 0.27))
        for k in range(n):
            if rng.random() < 0.012:
                continue
            c = p + d * ((k + 0.5) * L / n) + UP * (high + rng.uniform(-0.012, 0.012))
            w = wide / 2 + rng.uniform(0.0, 0.10, 2)
            y = side * rng.uniform(-0.02, 0.02)
            plank(b, 'bois', c - side * w[0] + y, c + side * w[1] + y, L / n - 0.02, 0.06, UP, tints(rng, tint, 0.10, 0.012), 0.012, rng)
        for s in (-1, 1):
            beam(b, 'bois', p + side * s * wide * 0.36 + UP * (high - 0.16), q + side * s * wide * 0.36 + UP * (high - 0.16), 0.14, 0.20, tint=0.55, rng=rng)
        m = max(1, round(L / bay))
        for k in range(m + 1):
            c = p + d * (k * L / m)
            if part and k == 0:
                continue
            beam(b, 'bois', c - side * (wide / 2 + 0.18) + UP * (high - 0.36), c + side * (wide / 2 + 0.18) + UP * (high - 0.36), 0.16, 0.18, tint=0.55, rng=rng)
            for s in (-1, 1):
                a = c + side * s * (wide / 2 + 0.06)
                g = float(ground(a[0], a[2])) - 0.5
                up = high + (rng.uniform(0.55, 0.85) if (k % 2 == 0 or k == m) else -0.05) * posts
                lean = rng.uniform(-0.05, 0.05, 2)
                tube(b, 'bois', [(a[0] + lean[0], g, a[2] + lean[1]), (a[0], high * 0.4, a[2]), (a[0], up, a[2])], (0.13, 0.13, 0.115), 8, tint=mix((0.34, 0.35, 0.30), (0.62, 0.56, 0.49), np.array((0, 0.55, 1))[:, None]), rng=rng)
                if up > high:
                    lashing(b, (a[0], high + 0.30, a[2]), UP, 0.122, width=0.10)
        for s in rail:
            for y in (0.95,):
                beam(b, 'bois', p + side * s * (wide / 2 + 0.06) + UP * (high + y), q + side * s * (wide / 2 + 0.06) + UP * (high + y), 0.09, 0.09, tint=0.72, rng=rng, seg=3, bow=-0.03)
    return b


def rack(rng, long=7.0, high=3.0, wide=2.6, rows=3, fill=0.85, tint=(0.70, 0.64, 0.57)):
    """Séchoir à poissons : chevalets croisés, perches, morues pendues deux à deux."""
    b = Bag()
    n = max(2, round(long / 2.4) + 1)
    for x in np.linspace(-long / 2, long / 2, n):
        for s in (-1, 1):
            tube(b, 'bois', [(x + rng.uniform(-0.06, 0.06), -0.2, s * wide / 2), (x, high, -s * 0.16), (x, high + 0.40, -s * 0.34)], (0.075, 0.06, 0.05), 7, tint=tints(rng, tint, 0.08), rng=rng)
        lashing(b, (x, high - 0.05, 0), (1, 0, 0), 0.10, width=0.16)
        beam(b, 'bois', (x + 0.07, high * 0.42, -wide * 0.32), (x + 0.07, high * 0.42, wide * 0.32), 0.06, 0.07, tint=0.65, rng=rng)
    bars = [(high + 0.10, 0.0)]
    for r in range(1, rows):
        y = high - r * (high - 1.1) / rows
        z = wide / 2 * (1 - y / high) + 0.06
        bars += [(y, z), (y, -z)]
    for y, z in bars:
        tube(b, 'bois', [(-long / 2 - 0.4, y, z), (0, y - 0.04, z), (long / 2 + 0.4, y, z)], (0.04, 0.045, 0.035), 6, tint=tints(rng, tint, 0.08), rng=rng)
        for x in np.arange(-long / 2 + 0.2, long / 2 - 0.1, 0.27):
            if rng.random() < fill:
                fish(b, (x + rng.uniform(-0.05, 0.05), y - 0.03, z + 0.05), rng.uniform(0.50, 0.72), yaw=rng.uniform(50, 130), rng=rng)
    return b


def capstan(rng):
    """Cabestan à bras : on y hale les coques."""
    b = Bag()
    lathe(b, 'bois', [(0.42, 0), (0.42, 0.12), (0.26, 0.20), (0.22, 0.55), (0.27, 0.86), (0.33, 0.92), (0.33, 1.12), (0.0, 1.14)], 12, per=tints(rng, (0.62, 0.52, 0.41), 0.07, 0.015, 12), rng=rng)
    for k in range(4):
        a = k * np.pi / 2 + 0.4
        d = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'bois', [d * 0.2 + UP * 1.02, d * 1.55 + UP * 1.06], (0.05, 0.035), 6, tint=0.78, rng=rng)
    a = np.linspace(0, 2 * np.pi * 5, 46)
    cord(b, np.stack([np.sin(a) * 0.265, 0.30 + a / a[-1] * 0.36, np.cos(a) * 0.265], 1), 0.036, 5)
    for s in (-1, 1):
        beam(b, 'bois', (s * 0.55, 0.08, -1.0), (s * 0.55, 0.08, 1.0), 0.22, 0.22, tint=0.55, rng=rng)
        beam(b, 'bois', (-0.75, 0.10, s * 0.75), (0.75, 0.10, s * 0.75), 0.20, 0.20, tint=0.5, rng=rng)
    return b


def pole_net(rng, long=4.0, high=2.0, floats=7, bays=1):
    """Filet mis à sécher entre des perches."""
    b = Bag()
    for k in range(bays + 1):
        x = (k - bays / 2) * long
        tube(b, 'bois', [(x, -0.3, 0), (x + rng.uniform(-0.08, 0.08), high + 0.25, rng.uniform(-0.06, 0.06))], (0.065, 0.045), 7, tint=tints(rng, (0.70, 0.64, 0.56), 0.08), rng=rng)
    for k in range(bays):
        x0, x1 = (k - bays / 2) * long, (k + 1 - bays / 2) * long
        net(b, ((x0, high, 0), (x1, high, 0), (x1 - 0.2, 0.25, 0.35), (x0 + 0.2, 0.18, 0.30)), 0.30, floats=floats, rng=rng)
    return b
