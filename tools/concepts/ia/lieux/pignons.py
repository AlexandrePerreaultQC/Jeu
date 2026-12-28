"""Maisons à pignon des ports du nord : bardage peint, toits d'ardoise, de bardeaux ou d'herbe, palans, arcades.

pignon(rng, …) rend un sac posé à l'origine, la façade vers +z, y = 0 au sol. Tout se règle par paramètres :
ajouter une maison, c'est ajouter une ligne dans la liste du village.
"""
import numpy as np

from chantier import (UP, Bag, barrel, beam, block, boulder, cord, crate, door, flat_at, lantern, lashing, lathe, mix, plank, quad, rope, rubble,
                      sheet, shingles, siding, slab, step, sweep, tints, tube, tufts, turn, unit, window)
from cote_1 import chimney_stack, stones_tint

FRONT = np.array((0.0, 0, 1))
SLATE, RUST, SILVER = (0.52, 0.56, 0.60), (0.80, 0.46, 0.33), (0.72, 0.68, 0.62)


def hatch(b, at, normal, s0, s1, y0, y1, rng, paint='bois', tint=0.7, trim=('blanc', 0.95), open_=0.0, wide=0.13):
    """Porte de chargement à deux battants ferrés. open_ : degrés d'ouverture vers dehors ; le grenier éclairé se voit alors."""
    w, h = (s1 - s0) / 2, y1 - y0
    basis = np.stack([at(1.0, 0.0) - at(0.0, 0.0), UP, unit(normal)], 1)
    for side in (0, 1):
        leaf = Bag()
        n = max(2, round(w / 0.17))
        for k in range(n):
            plank(leaf, paint, ((k + 0.5) * w / n, 0.01, 0), ((k + 0.5) * w / n, h - 0.01, 0), w / n - 0.005, 0.045, FRONT, tints(rng, tint, 0.06, 0.012), 0.008, rng, back=open_ > 0)
        for q in (0.17, 0.83):
            plank(leaf, 'fer', (0.0, q * h, 0.016), (w * 0.88, q * h, 0.016), 0.065, 0.014, FRONT, 0.55, 0.004)
        plank(leaf, paint, (0.05, 0.24 * h, 0.028), (w - 0.05, 0.76 * h, 0.028), 0.10, 0.028, FRONT, np.asarray(tint) * 0.85, 0.006, rng)
        b.merge(leaf.mirrored() if side else leaf, at(s1 if side else s0, y0, 0.01), matrix=basis @ turn(open_ if side else -open_))
    for s in (s0 - wide / 2, s1 + wide / 2):
        plank(b, trim[0], at(s, y0, 0.055), at(s, y1, 0.055), wide, 0.07, normal, trim[1], 0.012, rng)
    plank(b, trim[0], at(s0 - wide - 0.05, y1 + wide / 2, 0.07), at(s1 + wide + 0.05, y1 + wide / 2, 0.07), wide, 0.085, normal, trim[1], 0.012, rng)
    plank(b, 'bois', at(s0 - 0.10, y0 - 0.05, 0.16), at(s1 + 0.10, y0 - 0.05, 0.16), 0.10, 0.18, normal, 0.72, 0.012, rng)
    if open_:
        den(b, at, s0, s1, y0, y1, 0.9)
        lantern(b, at((s0 + s1) / 2, y1 - 0.08, -0.45), 0.9, pool=0, force=0.9)


def den(b, at, s0, s1, y0, y1, deep, tint=0.62, back='vitre'):
    """Dedans d'une ouverture : plancher, plafond, joues et fond, vus de dehors."""
    d = -deep
    quad(b, 'bois', at(s0, y0, 0), at(s1, y0, 0), at(s1, y0, d), at(s0, y0, d), tint)
    quad(b, 'bois', at(s0, y1, d), at(s1, y1, d), at(s1, y1, 0), at(s0, y1, 0), tint * 0.7)
    quad(b, 'bois', at(s0, y0, 0), at(s0, y0, d), at(s0, y1, d), at(s0, y1, 0), tint * 0.85)
    quad(b, 'bois', at(s1, y0, d), at(s1, y0, 0), at(s1, y1, 0), at(s1, y1, d), tint * 0.85)
    if back == 'vitre':
        quad(b, 'vitre', at(s0, y0, d), at(s1, y0, d), at(s1, y1, d), at(s0, y1, d), 0.55, ((0.3, 0.7), (0.7, 0.7), (0.7, 0.3), (0.3, 0.3)))
    else:
        quad(b, 'bois', at(s0, y0, d), at(s1, y0, d), at(s1, y1, d), at(s0, y1, d), tint)


def bracket(b, at, s, y, normal, rng, scale=1.0, light=False, reach=8.0, force=1.0, pool=2.6, out=0.42):
    """Lanterne pendue à une potence de fer."""
    p, q = at(s, y, 0.02), at(s, y + 0.06, out)
    tube(b, 'fer', [p + UP * 0.02, (p + q) / 2 + UP * 0.10, q], 0.016, 5, tint=0.45, caps=False)
    tube(b, 'fer', [p - UP * 0.28, (p + q) / 2 - UP * 0.06, q - UP * 0.01], 0.012, 4, tint=0.45, caps=False)
    plank(b, 'fer', p - UP * 0.36, p + UP * 0.14, 0.06, 0.016, normal, 0.45, 0.004)
    lantern(b, q, scale, light=light, reach=reach, force=force, pool=pool)


def sign(b, at, s, y, normal, rng, kind='poisson'):
    """Enseigne pendue de travers à sa potence : poisson, tonneau, ancre ou chope."""
    n = unit(normal)
    p, q = at(s, y, 0.0), at(s, y, 1.05)
    beam(b, 'fer', p, q, 0.035, 0.035, tint=0.45)
    tube(b, 'fer', [at(s, y - 0.42, 0.02), at(s, y - 0.10, 0.30), at(s, y - 0.01, 0.62)], 0.012, 4, tint=0.45, caps=False)
    side = unit(np.cross(UP, n))
    mid = at(s, y - 0.44, 0.60)
    for d in (-0.26, 0.26):
        cord(b, np.array((mid + n * d + UP * 0.43, mid + n * d + UP * 0.20)), 0.008, 3, 0.6)
    gold = (0.95, 0.74, 0.34)
    c = Bag()
    for face in (1, -1):
        plank(c, 'bois', (-0.38, 0, 0.022 * face), (0.38, 0, 0.022 * face), 0.46, 0.022, (0, 0, face), (0.30, 0.36, 0.38), 0.02, rng)
        if kind == 'poisson':
            t = np.linspace(0, 1, 9)
            w = np.interp(t, (0, 0.10, 0.40, 0.80, 0.90, 1.0), (0.01, 0.055, 0.105, 0.03, 0.05, 0.12))
            x = -0.30 + 0.60 * t
            v = np.concatenate([np.stack([x, w, 0 * x + 0.030 * face], 1), np.stack([x, -w, 0 * x + 0.030 * face], 1)])
            f = [q_ for i in range(8) for q_ in (((i, i + 10, i + 1), (i, i + 9, i + 10)) if face > 0 else ((i, i + 1, i + 10), (i, i + 10, i + 9)))]
            c.add('ocre', v, f, v[:, :2], gold)
        else:
            tube(c, 'ocre', [(0, 0.16, 0.030 * face), (0, -0.15, 0.030 * face)], 0.018, 5, tint=gold)
            tube(c, 'ocre', [(-0.10, 0.09, 0.030 * face), (0.10, 0.09, 0.030 * face)], 0.014, 5, tint=gold)
            tube(c, 'ocre', [(0.15 * np.sin(a), -0.02 - 0.14 * np.cos(a), 0.030 * face) for a in np.linspace(-1.25, 1.25, 9)], 0.017, 5, tint=gold)
    b.merge(c, mid, matrix=np.stack([n, UP, np.cross(n, UP)], 1))


def flowers(b, at, s0, s1, y, normal, rng, tone=(0.86, 0.28, 0.24)):
    """Jardinière sous une fenêtre."""
    plank(b, 'bois', at(s0, y, 0.24), at(s1, y, 0.24), 0.17, 0.20, normal, (0.62, 0.50, 0.40), 0.012, rng, back=True)
    p = np.stack([at(s, y + 0.08, 0.14) for s in np.linspace(s0 + 0.08, s1 - 0.08, 5)])
    tufts(b, p, (0.16, 0.26), rng, tint=(0.82, 0.95, 0.70), wide=(1.0, 1.5))
    for s in np.linspace(s0 + 0.06, s1 - 0.06, 7):
        boulder(b, at(s, y + 0.17 + rng.uniform(-0.03, 0.05), 0.15 + rng.uniform(-0.05, 0.08)), (0.10, 0.09, 0.10), int(rng.integers(999)), 0, 'toile', tints(rng, tone, 0.12, 0.05), cuts=0, soft=1)


def sun(b, at, s, y, r, normal, rng, tint=(1.0, 0.93, 0.74), mat='ocre'):
    """Soleil de planches au haut du pignon."""
    for a in np.linspace(-84, 84, 11):
        d = np.radians(a)
        plank(b, mat, at(s + np.sin(d) * r * 0.24, y + np.cos(d) * r * 0.24, 0.05), at(s + np.sin(d) * r, y + np.cos(d) * r, 0.05), r * 0.20, 0.03, normal, tints(rng, tint, 0.05), 0.01, rng,
              ends=((0, 0), (0.02, 0.02)))
    p = np.array([at(s + np.sin(a) * r * 0.24, y + np.cos(a) * r * 0.24, 0.07) for a in np.linspace(-np.pi / 2, np.pi / 2, 9)])
    b.add(mat, np.vstack([at(s, y, 0.07)[None], p]), [(0, i + 1, i) for i in range(1, 9)], np.vstack([(0, 0), np.stack([np.arange(9) * 0.04, np.ones(9) * 0.1], 1)]), np.asarray(tint) * 0.9)
    plank(b, mat, at(s - r * 1.04, y - 0.04, 0.06), at(s + r * 1.04, y - 0.04, 0.06), 0.12, 0.05, normal, np.asarray(tint) * 0.92, 0.01, rng)


def roof(b, rng, W, D, E, rise, over=0.34, front=0.48, back=0.30, cover='ardoise', tint=SLATE, moss=0.10, trim=('blanc', 0.95), finial='croisee', lace=False, row=0.34, wide=0.46):
    """Toit à deux pans : couverture, dessous de planches, rives, faîtage, épis."""
    R = E + rise * W / 2
    slope = np.hypot(1, rise)
    long, deep = (W / 2 + over) * slope, D + front + back
    n = np.array((rise, 1.0, 0)) / slope
    for s in (1, -1):
        t = np.array((-s, rise, 0)) / slope
        o = np.array((s * (W / 2 + over), E - over * rise, front if s > 0 else -D - back))
        along = np.array((0.0, 0, -s))
        m = n * (s, 1, 1)
        slab(b, 'bois', o - m * 0.005, along, t, deep, long, 0.075, 0.55, rng)
        if cover == 'gazon':
            u, v = np.linspace(0, deep, 9), np.linspace(0, long * 1.0, 7)
            U, V = np.meshgrid(u, v, indexing='ij')
            lift = 0.17 + 0.05 * np.sin(U * 1.7 + V * 1.1 + s) * np.sin(V * 2.3 + U) + 0.02
            lift = np.where(V < 0.01, 0.06, lift)
            p = o + U[..., None] * along + V[..., None] * t + lift[..., None] * m
            sheet(b, 'gazon', p, tint if len(np.shape(tint)) else 1.0, normals=np.broadcast_to(m, p.shape)) if np.dot(np.cross(np.gradient(p, axis=1)[4, 3], np.gradient(p, axis=0)[4, 3]), m) > 0 else \
                sheet(b, 'gazon', p[::-1], tint, normals=np.broadcast_to(m, p.shape))
            tube(b, 'bois', [o + t * 0.06 + m * 0.10, o + t * 0.06 + m * 0.10 + along * deep], 0.085, 7, tint=0.62, rng=rng)
            k = int(deep * long * 1.5)
            q = o + rng.uniform(0.1, deep - 0.1, k)[:, None] * along + (long * rng.uniform(0.03, 1.0, k) ** 0.8)[:, None] * t + m * 0.17
            tufts(b, q, (0.20, 0.46), rng, unit(m + UP), (1.0, 1.0, 0.84))
        else:
            shingles(b, o, along, t, deep, long, cover, tint, row, wide, 0.026, rng, mossy=(lambda x, y: moss * (1.3 - y)) if moss else None, spread=0.16)
        for z, w in ((front + 0.03, 0.27), (-D - back - 0.03, 0.22)):                                                  # rives
            a, c = np.array((s * (W / 2 + over + 0.03), E - (over + 0.03) * rise - 0.11, z)), np.array((0.0, R - 0.10, z))
            far = 0.52 if finial == 'croisee' and z > 0 else 0.0
            plank(b, trim[0], a, c + np.array((-s, rise, 0)) / slope * far, w, 0.05, FRONT if z > 0 else -FRONT, trim[1], 0.014, rng, back=True)
        if lace:
            count = int(long / 0.24)
            for k in range(count):
                c = np.array((s * (W / 2 + over), E - over * rise - 0.11, front + 0.012)) + t * (k + 0.5) * long / count - m * 0.13
                plank(b, trim[0], c, c - m * 0.13, 0.17, 0.028, FRONT, np.asarray(trim[1]) * 0.96, 0.006, rng, ends=((0, 0), (-0.05, -0.05)))
    cap = np.array(((-0.17, -0.17 * rise), (-0.15, -0.15 * rise + 0.055), (0, 0.075), (0.15, -0.15 * rise + 0.055), (0.17, -0.17 * rise)))
    y = R + (0.20 if cover == 'gazon' else 0.035)
    sweep(b, 'bois' if cover != 'ardoise' else 'ardoise', [(0, y, front + 0.05), (0, y, -D - back - 0.05)], cap, UP, 0.62, rng, flat=True)
    if finial == 'fleche':
        lathe(b, trim[0], [(0.075, -0.75), (0.075, 0.05), (0.13, 0.12), (0.06, 0.22), (0.09, 0.40), (0.0, 1.0)], 8, (0, R, front + 0.03), tint=trim[1])
    return R


def hoist(b, rng, R, rise, trim, cover, tint, load='baril', drop=4.0, front=0.48):
    """Palan au bout du faîte : auvent, poutre, poulie, corde et sa charge."""
    w, far = 0.80, front + 1.30
    slope = np.hypot(1, rise)
    for s in (1, -1):
        t = np.array((-s, rise, 0)) / slope
        m = np.array((s * rise, 1.0, 0)) / slope
        o = np.array((s * w, R - w * rise, far if s > 0 else front - 0.02))
        along = np.array((0.0, 0, -s))
        slab(b, 'bois', o - m * 0.004, along, t, far - front + 0.02, w * slope, 0.05, 0.5, rng)
        shingles(b, o, along, t, far - front + 0.02, w * slope, cover if cover != 'gazon' else 'bois', tint if cover != 'gazon' else 0.7, 0.30, 0.42, 0.024, rng)
        plank(b, trim[0], np.array((s * (w + 0.03), R - (w + 0.03) * rise - 0.07, far + 0.03)), np.array((0, R - 0.07, far + 0.03)), 0.19, 0.045, FRONT, trim[1], 0.012, rng, back=True)
        tube(b, 'bois', [(s * 0.46, R - 2.15, 0.02), (s * 0.46, R - 1.45, 0.62), (s * 0.42, R - 0.80, far - 0.25)], (0.06, 0.06), 6, 5, tint=0.62, rng=rng)
    beam(b, 'bois', (0, R - 0.50, -0.4), (0, R - 0.50, far - 0.06), 0.18, 0.22, tint=(0.66, 0.55, 0.44), rng=rng)
    z = far - 0.34
    wheel = Bag()
    lathe(wheel, 'bois', [(0.0, -0.05), (0.19, -0.05), (0.15, 0.0), (0.19, 0.05), (0.0, 0.05)], 12, tint=(0.58, 0.46, 0.35))
    b.merge(wheel, (0, R - 0.86, z), roll=90)
    for s in (-1, 1):
        plank(b, 'fer', (s * 0.075, R - 0.58, z), (s * 0.075, R - 1.10, z), 0.06, 0.012, (s, 0, 0), 0.5, 0.003, back=True)
    y = R - 0.86 - drop
    cord(b, np.array(((0, R - 0.86, z + 0.17), (0, y + 0.95, z + 0.17))), 0.020, 5)
    cord(b, np.array(((0, R - 0.86, z - 0.17), (0.0, R - 2.4, 0.10))), 0.016, 5)
    c = np.array((0, y, z + 0.17))
    if load == 'baril':
        for s in (-0.34, 0.34):
            barrel(b, c + (s, 0, 0), 0.30, 0.74, rng)
        for s in (-1, 1):
            cord(b, np.array((c + (0, 0.95, 0), c + (s * 0.40, 0.72, 0.28), c + (s * 0.36, 0.0, 0.30))), 0.016, 4)
            cord(b, np.array((c + (0, 0.95, 0), c + (s * 0.40, 0.72, -0.28), c + (s * 0.36, 0.0, -0.30))), 0.016, 4)
    elif load == 'caisse':
        crate(b, c, (0.95, 0.62, 0.7), rng)
        for s in (-1, 1):
            for q in (-1, 1):
                cord(b, np.array((c + (0, 1.0, 0), c + (s * 0.49, 0.62, q * 0.36), c + (s * 0.49, 0.0, q * 0.36))), 0.016, 4)
    elif load == 'balle':
        boulder(b, c + UP * 0.32, (1.0, 0.66, 0.70), int(rng.integers(999)), 2, 'toile', (0.80, 0.72, 0.56), cuts=2, rough=0.03, soft=1)
        for s in (-0.25, 0.25):
            a = np.linspace(0, 2 * np.pi, 11)
            cord(b, np.stack([0 * a + s, c[1] + 0.32 + 0.35 * np.cos(a), c[2] + 0.37 * np.sin(a)], 1), 0.018, 4)
            cord(b, np.array((c + (0, 1.0, 0), c + (s, 0.66, 0))), 0.016, 4)
    else:
        tube(b, 'fer', [c + (0, 0.95, 0), c + (0, 0.80, 0), c + (0.09, 0.72, 0), (c + (0, 0.64, 0)), c + (-0.08, 0.72, 0)], 0.018, 5, 9, tint=0.55)


def pignon(rng, W=5.6, D=11.0, floors=3, storey=2.5, base=0.5, rise=1.2, paint='rouge', tint=1.0, trim=('blanc', (0.95, 0.94, 0.90)), leaf=('bois', (0.46, 0.36, 0.28)), roof_='ardoise', slate=SLATE,
           kind='entrepot', arcade=0.0, shop=False, sides=(2, 2), shutters=None, shutter_tint=0.92, load='baril', drop=4.0, open_=None, chimney=0.62, moss=0.12, finial='croisee', lace=False, motif=None,
           flower=False, board=0.18, light=True, badge=None, step_=True, columns=2, back=False, brick=None):
    """Maison à pignon sur la rue. kind : entrepot (portes de chargement et palan au milieu) ou maison (porte et fenêtres) ;
    arcade : profondeur du passage couvert du rez-de-chaussée ; shop : étal ouvert sous l'arcade ; open_ : étage dont les battants sont ouverts."""
    b = Bag()
    E = base + floors * storey + 0.25
    R = E + rise * W / 2
    N = FRONT
    c = W / 2
    first = base + storey                                                              # plancher du premier
    at = flat_at((-c, 0, 0), N)

    def span(y):
        half = c if y <= E else max((R - y) / rise, 0)
        return c - half, c + half
    holes, glass, doors = [], [], []
    mid = 0.66 if kind == 'entrepot' else 0.0
    start = 1 if arcade else 0
    for k in range(start, floors):
        y = base + k * storey
        if kind == 'entrepot' and k > 0:
            doors.append((c - mid, c + mid, y + 0.10, y + 2.02, k))
        lanes = [c + s * (mid + (c - mid) * 0.53) for s in (-1, 1)] if (kind == 'entrepot' or columns == 2) else [c, *(c + s * c * 0.60 for s in (-1, 1))]
        if k == 0:
            lanes = [c + s * (0.62 + (c - 0.62) * 0.54) for s in (-1, 1)]
        for s in lanes:
            w = min(0.42, (c - mid) * 0.27)
            glass.append((s - w, s + w, y + 0.82, y + 1.98))
    top = E + 0.42
    room = (R - top - 1.0) / rise                                                         # le grenier
    if kind == 'entrepot' and room > 0.75:
        doors.append((c - 0.52, c + 0.52, top - 0.20, top + 1.34, floors))
    elif room > 0.45 and motif is None:
        glass.append((c - 0.34, c + 0.34, top, top + 0.95))
    entry = None
    if not arcade:
        entry = (c - 0.52, c + 0.52, base - 0.02, base + 2.05)
        holes.append(entry)
    holes += [g[:4] for g in glass] + [d[:4] for d in doors]
    low = first - 0.10 if arcade else base
    siding(b, at, N, span, R, holes, paint, tint, board, rng, base=low)
    for k in range(start + 1, floors + 1):                                                   # bandeaux
        y = base + k * storey + (0.25 if k == floors else 0.0)
        plank(b, trim[0], at(0, y, 0.05), at(W, y, 0.05), 0.20 if k == floors else 0.13, 0.05, N, trim[1], 0.012, rng)
    for s in (0.10, W - 0.10):                                                               # planches d'angle
        plank(b, trim[0], at(s, low, 0.05), at(s, E, 0.05), 0.20, 0.05, N, trim[1], 0.012, rng)
    for g in glass:
        window(b, at, N, *g, trim[0], trim[1], (2, 3), rng, shutters, shutter_tint, wide=0.10)
        if flower and g[2] < base + storey + 1.0 and g[2] > base + 0.5:
            flowers(b, at, g[0] - 0.05, g[1] + 0.05, g[2] - 0.20, N, rng)
    for s0, s1, y0, y1, k in doors:
        hatch(b, at, N, s0, s1, y0, y1, rng, leaf[0], leaf[1], trim, 104 if open_ == k else 0)
    if motif == 'soleil':
        sun(b, at, c, E + 0.40, min(1.05, (R - E - 0.4) * 0.62), N, rng)
    # Le rez-de-chaussée : porte sur la rue, ou arcade.
    if arcade:
        inner = flat_at((-c, 0, -arcade), N)
        d0 = (c + 0.42, c + 1.42) if shop else (c - 0.55, c + 0.55)
        ports = [(*d0, base - 0.35, base + 1.75)]
        panes = [] if shop else [(c + s * (0.55 + (c - 0.55) * 0.55) - 0.40, c + s * (0.55 + (c - 0.55) * 0.55) + 0.40, base + 0.45, base + 1.55) for s in (-1, 1)]
        bay = [(0.35, c + 0.10, base + 0.40, base + 1.75)] if shop else []
        siding(b, inner, N, lambda y: (0.0, W), first, ports + panes + bay, paint, np.asarray(tint) * 0.94, board, rng, base=base - 0.30)
        for g in panes:
            window(b, inner, N, *g, trim[0], trim[1], (2, 2), rng, wide=0.09)
        door(b, inner, N, *ports[0], leaf[0], leaf[1], rng, 0, frame_mat=trim[0], frame_tint=trim[1], wide=0.12)
        for s0, s1, y0, y1 in bay:                                                          # l'étal
            den(b, inner, s0, s1, y0, y1, 1.3, 0.72, 'bois')
            for y in (y0 + 0.42, y0 + 0.86):
                plank(b, 'bois', inner(s0, y, -1.02), inner(s1, y, -1.02), 0.05, 0.26, N, 0.7, 0.008, rng)
                for s in np.arange(s0 + 0.18, s1 - 0.1, 0.27):
                    if rng.random() < 0.8:
                        lathe(b, 'roc' if rng.random() < 0.5 else 'bois', [(0.05, 0), (0.095, 0.07), (0.085, 0.16), (0.05, 0.20), (0.06, 0.23), (0, 0.23)], 7, inner(s, y + 0.03, -1.14), tint=tints(rng, (0.80, 0.55, 0.38), 0.2, 0.08))
            plank(b, 'bois', inner(s0 - 0.12, y0 - 0.03, 0.42), inner(s1 + 0.12, y0 - 0.03, 0.42), 0.07, 0.55, N, (0.80, 0.68, 0.52), 0.012, rng)
            for s in np.arange(s0 + 0.15, s1, 0.33):
                boulder(b, inner(s, y0 + 0.10, 0.18 + rng.uniform(-0.08, 0.1)), (0.24, 0.19, 0.24), int(rng.integers(999)), 1, ('toile', 'poisson', 'ocre')[int(rng.integers(3))], tints(rng, (0.88, 0.74, 0.52), 0.14, 0.06), soft=1)
            lantern(b, inner((s0 + s1) / 2, y1 - 0.02, -0.55), 1.0, light=light, reach=6.5, force=0.9, pool=0)
        posts = 4 if W > 5.4 else 3
        for s in np.linspace(0.13, W - 0.13, posts):                                         # poteaux, contrefiches
            tube(b, 'bois', [at(s, 0, -0.14), at(s, low - 0.18, -0.14)], (0.125, 0.115), 8, tint=(0.70, 0.60, 0.49), rng=rng)
            block(b, 'roc', at(s, 0.10, -0.14), (0.40, 0.24, 0.40), 0.82, turn(rng.uniform(-10, 10)), 0.04, 0.02, rng)
            for d in (-1, 1):
                if 0 < s + d * 0.6 < W:
                    tube(b, 'bois', [at(s, low - 0.95, -0.14), at(s + d * 0.34, low - 0.42, -0.14), at(s + d * 0.62, low - 0.20, -0.14)], 0.055, 6, tint=(0.66, 0.56, 0.45), rng=rng)
        beam(b, 'bois', at(0.0, low - 0.10, -0.10), at(W, low - 0.10, -0.10), 0.24, 0.24, tint=(0.70, 0.60, 0.48), rng=rng)
        for s in np.linspace(0.3, W - 0.3, 6):
            beam(b, 'bois', at(s, low - 0.02, 0.0), at(s, low - 0.02, -arcade), 0.12, 0.16, tint=0.52, rng=rng)
        quad(b, 'bois', at(0, low + 0.05, -arcade), at(W, low + 0.05, -arcade), at(W, low + 0.05, 0), at(0, low + 0.05, 0), 0.5)
        lantern(b, at(W * 0.27 if shop else c, low - 0.20, -arcade * 0.50), 1.1, light=light, reach=8.0, force=1.1, pool=2.8)
        if badge:
            sign(b, at, W - 0.5, low + 0.85, N, rng, badge)
    else:
        door(b, at, N, *entry, leaf[0], leaf[1], rng, 0, frame_mat=trim[0], frame_tint=trim[1], wide=0.13)
        if step_:
            for k in range(2):
                h = base * (2 - k) / 2 - 0.02
                block(b, 'roc', at(c, h / 2, 0.20 + 0.34 * k), (1.7 + 0.25 * k, h, 0.38), tints(rng, 0.84 * np.ones(3), 0.05), None, 0.035, 0.015, rng)
        for s in (-1, 1):                                                                      # petit auvent
            plank(b, trim[0], at(c + s * 0.95, base + 2.10, 0.42), at(c, base + 2.62, 0.42), 0.13, 0.04, N, trim[1], 0.01, rng)
            a, d = at(c + s * 1.0, base + 2.08, 0), at(c, base + 2.64, 0)
            quad(b, 'bois', *((a + FRONT * 0.48, d + FRONT * 0.48, d, a) if s < 0 else (d + FRONT * 0.48, a + FRONT * 0.48, a, d)), tint=0.6, two=True)
            tube(b, trim[0], [at(c + s * 0.80, base + 1.62, 0.02), at(c + s * 0.80, base + 1.98, 0.16), at(c + s * 0.80, base + 2.12, 0.40)], 0.035, 5, tint=trim[1], rng=rng)
        bracket(b, at, c + 1.12, base + 1.95, N, rng, 1.0, light=light)
        if badge:
            sign(b, at, 0.55, base + storey + 0.05, N, rng, badge)
    # Les côtés, l'arrière, le pied de pierre.
    for k, (normal, corner) in enumerate((((-1, 0, 0), (-c, 0, -D)), ((1, 0, 0), (c, 0, 0)))):
        wall = flat_at(corner, normal)
        near, ground = (lambda y: ((0, D - arcade) if y < first - 0.05 else (0, D)) if arcade else (0, D)), base
        far = (lambda y: ((arcade, D) if y < first - 0.05 else (0, D)) if arcade else (0, D))
        panes = []
        if sides[k]:
            for f in range(floors):
                y = base + f * storey
                for q in (np.arange(sides[k]) + 0.5) / sides[k]:
                    s = arcade * (1 if k else 0) + q * (D - arcade)
                    panes.append((s - 0.38, s + 0.38, y + 0.85, y + 1.90))
        siding(b, wall, normal, near if k == 0 else far, E + 0.02, panes, paint, np.asarray(tint) * 0.97, board if sides[k] else 0.34, rng, base=ground)
        for g in panes:
            window(b, wall, normal, *g, trim[0], trim[1], (2, 2), rng, wide=0.09)
        for s in (0.09, D - 0.09):
            y0 = first - 0.1 if arcade and ((s > 1) == (k == 0)) else ground
            plank(b, trim[0], wall(s, y0, 0.05), wall(s, E, 0.05), 0.18, 0.05, normal, trim[1], 0.012, rng)
        rubble(b, wall, D, base, (0.60, 0.32), rng, depth=(0.03, 0.10), tint=stones_tint(rng))
    rear = flat_at((c, 0, -D), -N)
    panes = [(c + s * c * 0.5 - 0.38, c + s * c * 0.5 + 0.38, base + f * storey + 0.85, base + f * storey + 1.9) for f in range(floors) for s in (-1, 1)] if back else []
    siding(b, rear, -N, span, R, panes, paint, np.asarray(tint) * 0.94, board if back else 0.34, rng, base=base)
    for g in panes:
        window(b, rear, -N, *g, trim[0], trim[1], (2, 2), rng, wide=0.09)
    rubble(b, rear, W, base, (0.60, 0.32), rng, tint=stones_tint(rng))
    if not arcade:
        rubble(b, at, W, base, (0.50, 0.28), rng, [(c - 0.68, c + 0.68, -1, 9)], tint=stones_tint(rng))
    roof(b, rng, W, D, E, rise, cover=roof_, tint=slate, moss=moss, trim=trim, finial='' if kind == 'entrepot' else finial, lace=lace)
    if kind == 'entrepot':
        hoist(b, rng, R, rise, trim, roof_, slate, load, drop)
    if chimney:
        x = c * 0.42
        chimney_stack(b, (x, R - x * rise - 0.55, -D * chimney), 0.70, 0.55 + x * rise + 0.75, rng, tint=brick if brick is not None else None)
    return b
