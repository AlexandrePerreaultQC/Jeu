"""Chaussures des habitants, dans le repère du genou (cheville à y = -0,335, sol à y = -0,412).

Le bas va sur la pièce « pied », la tige au-dessus de la cheville sur la pièce « tibia » ; les deux
se rejoignent par une boule autour de la cheville, pour que le pied plie sans trou."""
import math

import numpy as np

import opus_atours as K
import opus_lib as L

F = np.float32
ANKLE, GROUND = -0.335, -0.412

# Empreinte du pied droit : (x, z, rayon) du talon à la pointe ; l'extérieur est vers +x.
PRINT = [(0.000, 0.040, 0.0330), (0.004, 0.000, 0.0310), (0.008, -0.045, 0.0350), (0.006, -0.090, 0.0430), (0.000, -0.128, 0.0400), (-0.006, -0.158, 0.0300)]


def _footprint(width=1.0, long=1.0, point=0.0):
    p = [(x * width, z * long, r * width) for x, z, r in PRINT]
    if point:                                    # bout pointu (poulaine, soulier fin)
        p[-1] = (p[-1][0], p[-1][1], p[-1][2] * 0.82)
        p.append((-0.007, p[-1][1] - 0.030 - point * 0.4, 0.016))
        p.append((-0.007, p[-1][1] - 0.022 - point, 0.0065))
    return p


def _chain2d(X, Z, line, grow=0.0):
    """Distance à plat à une empreinte."""
    best = None
    for (ax, az, ar), (bx, bz, br) in zip(line, line[1:]):
        ex, ez = bx - ax, bz - az
        k = np.clip(((X - ax) * ex + (Z - az) * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.hypot(X - ax - k * ex, Z - az - k * ez) - (ar + (br - ar) * k)
        if best is None:
            best = d
        else:
            h = np.maximum(0.012 - np.abs(best - d), 0) / 0.012
            best = np.minimum(best, d) - h * h * 0.003
    return best - grow


def field(kind='soulier', shaft=0.12, width=1.0, long=1.0, sole=0.009, heel=0.0, point=0.0, calf=1.0, loose=0.0, cuff=0.0, step=0.0019, seed=1, bumps=1.0):
    """Volume d'une chaussure. kind : soulier, botte, sabot, bandes ; shaft : hauteur de la tige
    au-dessus du sol ; heel : talon (m) ; cuff : revers (m) ; loose : tige affaissée (plis)."""
    top = GROUND + shaft
    f = L.Field(L.ticks(-0.115, 0.115, step), L.ticks(GROUND - 0.004, max(top, ANKLE + 0.06) + 0.03, step), L.ticks(-0.27 - point, 0.125, step))
    line = _footprint(width, long, point)
    wood = kind == 'sabot'
    base = GROUND + sole
    if wood:                                     # sabot : bout pointu qui se relève
        line = [(x * width, z * long, r * width) for x, z, r in ((0.000, 0.040, 0.0335), (0.004, 0.000, 0.0320), (0.007, -0.045, 0.0365), (0.005, -0.090, 0.0430), (0.000, -0.132, 0.0400), (-0.004, -0.170, 0.0290), (-0.005, -0.200, 0.0170), (-0.005, -0.222, 0.0075))]
    # le dessus : une voûte dont la hauteur dépend de la place le long du pied
    zs = np.array([0.075, 0.045, 0.010, -0.030, -0.075, -0.120, -0.160, -0.190, -0.215 - point])
    hs = np.array([0.075, 0.092, 0.098, 0.088, 0.066, 0.050, 0.041, 0.034, 0.016 + point * 0.25])
    if wood:
        zs = np.array([0.080, 0.050, 0.015, -0.020, -0.048, -0.080, -0.120, -0.160, -0.195, -0.225, -0.236])
        hs = np.array([0.066, 0.070, 0.074, 0.084, 0.090, 0.084, 0.066, 0.050, 0.038, 0.024, 0.014])
    toe = lambda Z: 0.030 * np.clip((-Z / F(long) - F(0.128)) / F(0.10), 0, 1.15) ** 2 if wood else 0 * Z

    def upper(X, Y, Z):
        Y = Y - toe(Z)
        flat = _chain2d(X, Z, line)
        h = np.interp(Z.ravel(), zs[::-1] * long, hs[::-1]).reshape(Z.shape).astype(F)
        y = np.clip((Y - base) / np.maximum(h, 0.01), -1, 1.6)
        # rentre vers le haut comme une demi-ellipse
        inset = 0.034 * width * (1 - np.sqrt(np.clip(1 - np.clip(y, 0, 1) ** 2.2, 0, 1)))
        side = flat + inset
        over = (Y - base - h) * F(0.8)
        return np.maximum(np.maximum(side, over), F(GROUND + 0.004) - Y)
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.shape(upper, lo, hi, 0.006)
    # la semelle, un peu plus large, avec son talon
    grow = 0.0042 if not wood else 0.002

    def under(X, Y, Z):
        Y = Y - toe(Z)
        flat = _chain2d(X, Z, line, grow)
        slab = np.maximum(Y - F(base + 0.001), F(GROUND) - Y)
        return np.maximum(flat, slab)
    f.shape(under, lo, hi, 0.0022)
    if wood or heel:
        arch = lambda X, Y, Z: np.maximum(np.abs(Z + 0.020) - 0.034 - 0 * X, Y - F(GROUND + (0.014 if wood else heel * 0.8)))
        f.shape(arch, lo, hi, 0.004, 'cut')
    if kind in ('soulier', 'botte', 'bandes'):
        r = np.array([0.046, 0.043, 0.047, 0.056]) * calf
        hgt = np.array([ANKLE - 0.030, ANKLE + 0.045, ANKLE + 0.115, ANKLE + 0.22])
        ys = np.linspace(ANKLE - 0.030, max(top, ANKLE + 0.02), 9)
        rr = np.interp(ys, hgt, r) + loose * 0.4
        f.path([(0.001, y, 0.013) for y in ys], rr, 0.016, 24)
        if loose:                                # cuir affaissé en accordéon au-dessus de la cheville
            rnd = np.random.default_rng(seed)

            def sag(P, N):
                a = np.arctan2(P[:, 0], -P[:, 2])
                h = P[:, 1] - ANKLE
                w = L.step(-0.035, 0.0, h) * L.step(0.13, 0.05, h)
                ph = h / 0.030 + 0.30 * np.sin(a + 1.0) + 0.16 * np.sin(2 * a + 2.1) + 0.5 * L.gnoise(P * 24, seed)
                return (loose * w * (np.abs(np.sin(ph * math.pi)) ** 0.7 - 0.45)).astype(F)
            f.push(sag, (lo[0], ANKLE - 0.05, -0.10), hi)
        cut_y = top
        f.shape(lambda X, Y, Z: Y - F(cut_y) + 0 * X + 0 * Z, lo, hi, 0.004, 'keep')
        if cuff:
            y1 = top - cuff
            rc = float(np.interp(top - cuff / 2, hgt, r)) + loose * 0.4 + 0.006
            f.path([(0.001, y1, 0.013), (0.001, top - 0.002, 0.013)], [rc + 0.003, rc + 0.005], 0.002, 6)
            f.shape(lambda X, Y, Z: Y - F(top + 0.004) + 0 * X + 0 * Z, lo, hi, 0.004, 'keep')
        # plis de marche sur le cou-de-pied et le bout
        for k, (z, y, w) in enumerate(((-0.030, 0.070, 0.045), (-0.045, 0.062, 0.050), (-0.108, 0.046, 0.040), (-0.120, 0.042, 0.038))):
            q = f.line([(-w * width, base + y * 0.55, z * long + 0.010), (0, base + y + 0.01, z * long), (w * width, base + y * 0.55, z * long + 0.008)], 18)
            f.stroke(q, 0.0065, 0.0022 * bumps, 0.0012 * bumps, 0.5)
        if kind != 'bandes':                     # couture du talon et claque rapportée
            q = f.line([(-0.050 * width, base + 0.006, -0.040), (-0.036 * width, base + 0.055, -0.045), (0.0, base + 0.082, -0.052), (0.040 * width, base + 0.055, -0.040), (0.052 * width, base + 0.006, -0.034)], 30)
            f.stroke(q, 0.0034, 0.0020, 0.0008, 0.0)
            f.stroke(f.line([(0.0, base + 0.01, 0.09), (0.0, ANKLE + 0.01, 0.07)], 14), 0.0032, 0.0018, 0.0006, 0.0)
    if wood:                                     # sabot : ouverture, bout relevé, copeaux du ciseau
        f.ell((0.002, base + 0.092, 0.016), (0.0315 * width, 0.064, 0.050), 0.006, op='cut')

        def chip(P, N):
            d, _, k = L.cells(P, np.array([70, 70, 34], F), seed)
            return (-0.0011 * bumps * L.step(0.5, 0.1, d) + 0.0008 * (k - 0.5)).astype(F)
        f.push(chip)
        q = f.line([(-0.036 * width, base + 0.052, -0.060), (-0.020 * width, base + 0.080, -0.074), (0.0, base + 0.090, -0.078), (0.022 * width, base + 0.080, -0.072), (0.040 * width, base + 0.052, -0.056)], 24)
        f.stroke(q, 0.0040, 0.0016, 0.0008, 0.2)                              # filet taillé autour de l'ouverture
    if kind == 'bandes':                         # chiffons enroulés autour du pied et de la cheville
        def wrap(P, N):
            h = P[:, 1] - GROUND
            z = -P[:, 2]
            a = np.arctan2(P[:, 0], np.where(h > 0.09, -P[:, 2], h - 0.03))
            run = np.where(h > 0.085, h * 1.0, 0.085 + (z + 0.02) * 0.9)
            ph = run / 0.027 + 0.42 * np.sin(a + 0.6) + 0.35 * L.gnoise(P * 15, seed + 2)
            saw = ph % 1
            return (0.0042 * (saw - 0.45) * L.step(0.0, 0.08, saw) * L.step(0.004, 0.02, h) + 0.0012 * L.gnoise(P * 60, seed + 3)).astype(F)
        f.push(wrap)
    return f


def _keep(f, side, r=0.047):
    """Coupe à la cheville : side 1, le pied ; -1, la tige."""
    g = f.copy()

    def d(X, Y, Z):
        ball = np.sqrt(X ** 2 + (Y - F(ANKLE)) ** 2 + (Z - F(0.013)) ** 2) - F(r)
        return np.minimum((Y - F(ANKLE)) * F(side), ball)
    g.shape(d, [a[0] for a in g.ax], [a[-1] for a in g.ax], 0.003, 'keep')
    return g


def shoe(h, mat, kind='soulier', shaft=0.12, tris=(900, 500), **more):
    """Ajoute la paire (pied droit, repris en miroir) à un Habitant. Rend le volume."""
    f = field(kind, shaft, step=0.0021 * h.step, **more)
    top = GROUND + shaft
    if top < ANKLE + 0.050:
        h.pieces['pied_d'].append(f.object('chaussure', mat, tris[0]))
    else:
        h.pieces['pied_d'].append(_keep(f, 1).object('chaussure', mat, tris[0]))
        h.pieces['tibia_d'].append(_keep(f, -1).object('tige', mat, tris[1]))
    h.dense.setdefault(mat, 0.9)
    return f


def foot_sock(h, mat, r=0.0400, piece='pied_d', tris=320, instep=True, z=0.012):
    """Le pied en bas ou en chaussette, vu par l'ouverture d'un sabot : cheville, talon, cou-de-pied.
    r, z : rayon et milieu du bas à la cheville, que la cheville du pied continue. instep : le
    cou-de-pied aussi ; dans un soulier fermé, il traverserait l'empeigne."""
    st = 0.0024 * h.step
    f = L.Field(L.ticks(-0.062, 0.062, st), L.ticks(GROUND + 0.016, ANKLE + 0.058, st), L.ticks(-0.140, 0.082, st))
    f.ell((0.001, ANKLE, z), np.array([0.965, 0.965, 0.965]) * r, 0.004)
    f.path([(0.001, ANKLE - 0.002, z + 0.001), (0.002, GROUND + 0.044, 0.022)], np.array([0.95, 0.84]) * r, 0.012, 10)
    if instep:
        f.path([(0.001, ANKLE - 0.004, 0.000), (0.003, GROUND + 0.062, -0.045), (0.003, GROUND + 0.046, -0.100)], np.array([0.84, 0.84, 0.72]) * r, 0.020, 14)
    h.pieces[piece].append(f.object('pied_en_bas', mat, tris))


def laces(h, f, mat, y0=None, count=4, wide=0.020, r=0.0021, eyelets=None):
    """Lacet croisé sur le cou-de-pied, avec son nœud."""
    bag = L.Kitbag()
    base = GROUND
    rows = []
    for k in range(count):
        t = k / max(count - 1, 1)
        z, y = -0.088 + 0.066 * t, base + 0.070 + 0.050 * t
        a = f.cast((-wide * (0.8 + 0.3 * t), y + 0.08, z - 0.04), (0, -0.72, 0.62))
        b = f.cast((wide * (0.8 + 0.3 * t), y + 0.08, z - 0.04), (0, -0.72, 0.62))
        if a is not None and b is not None:
            rows.append((a, b))
    for (a, b), (c, d) in zip(rows, rows[1:]):
        for p, q in ((a, d), (b, c)):
            mid = f.settle([(p + q) / 2], 0.003)[0]
            K.rope(bag, mat, [p, mid, q], r, 7, 5)
    if eyelets:
        for a, b in rows:
            for p in (a, b):
                K.dome(bag, eyelets, p, f.normal([p])[0], 0.0036, 0.5, 6, 2)
    if rows:
        a, b = rows[-1]
        c = f.settle([(a + b) / 2], 0.003)[0]
        n = f.normal([c])[0].astype(float)
        for s in (-1, 1):
            p1, p2 = f.settle([c + np.array([s * 0.024, 0.004, 0.0]), c + np.array([s * 0.020, -0.016, 0.0])], 0.0045)
            K.rope(bag, mat, [c, p1, p2, c], r, 9, 5)
            e = f.settle([c + np.array([s * 0.030, -0.030, -0.010])], 0.002)[0]
            K.rope(bag, mat, [c, c + np.array([s * 0.014, -0.010, -0.006]) + n * 0.005, e], r, 7, 5)
    h.add('pied_d', bag, 'lacets')


def leg_wraps(h, mat, top=-0.075, low=-0.330, radius=None, gap=0.040, tris=800, seed=1, knots=None):
    """Bandes molletières : la jambe serrée dans une bande de laine en spirale (repère du genou)."""
    k = h.b['limb']
    s = 0.0022 * h.step
    f = L.Field(L.ticks(-0.085, 0.085, s), L.ticks(low - 0.02, top + 0.03, s), L.ticks(-0.085, 0.100, s))
    r = np.array(radius or (0.064, 0.066, 0.056, 0.049)) * k
    ys = np.linspace(top, low, 4)
    f.path([(0, ys[0], 0.004), (0, ys[1], 0.013), (0, ys[2], 0.014), (0, ys[3], 0.013)], r, 0.01, 24)

    def spiral(P, N):
        a = np.arctan2(P[:, 0], -P[:, 2])
        ph = (P[:, 1] - low) / gap + a / math.tau + 0.10 * np.sin(2 * a + seed) + 0.10 * L.gnoise(P * 18, seed)
        saw = ph % 1
        return (0.0042 * (0.62 - saw) * L.step(0.0, 0.07, saw) + 0.0010 * L.gnoise(P * 48, seed + 1)).astype(F)
    f.push(spiral)
    f.shape(lambda X, Y, Z: np.maximum(Y - F(top), F(low) - Y) + 0 * X + 0 * Z, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.005, 'keep')
    h.pieces['tibia_d'].append(f.object('molletiere', mat, tris))
    if knots:
        bag = L.Kitbag()
        for y in (top - 0.016, low + 0.055):
            K.coil(bag, knots, f, y, y - 0.010, 2.0, 0.0030, center=(0.0, 0.012), sides=5, seed=seed)
        h.add('tibia_d', bag, 'liens_jambe')
    return f


def spiral_paint(t, gap=0.040, low=-0.330, seed=1, axis=(0.0, 0.0)):
    """Coordonnées (le long de la bande, en travers 0-1) d'une bande molletière, pour la peinture."""
    a = np.arctan2(t.P[:, 0] - axis[0], -(t.P[:, 2] - axis[1]))
    ph = (t.P[:, 1] - low) / gap + a / math.tau + 0.10 * np.sin(2 * a + seed) + 0.10 * L.gnoise(t.P * 18, seed)
    return (np.floor(ph) + a / math.tau) * 0.36, ph % 1
