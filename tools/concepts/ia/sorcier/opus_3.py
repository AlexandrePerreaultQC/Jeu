"""Sorcier des pierres n° 3 d'Opus : le Sorcier-corbeau.

À force de parler aux corbeaux des pierres levées, il en devient un. Un crâne d'oiseau géant, recousu
de bronze, lui sert de masque ; des branches mortes lui font une couronne où veille son corbeau. Sa
cape est faite de plumes, ses côtes sont dehors, ses pieds sont des serres, et des feux follets verts
tournent autour du petit crâne qu'il serre dans chaque main.

python opus_3.py <copie du jeu> <dossier de sortie> [brouillon]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), HERE]
import numpy as np

import commun as C
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
rnd = random.Random(223)
FLESH = {name: (0.86, 1.04, 1.02) for name in ('derme_tete', 'derme_main')}
WISP = (96, 232, 128)

ROBE = ((0.03, 0.385, 0.340, 0.420), (0.45, 0.305, 0.258, 0.322), (0.95, 0.222, 0.168, 0.205), (1.05, 0.228, 0.172, 0.222), (1.25, 0.262, 0.182, 0.262), (1.40, 0.262, 0.160, 0.262), (1.50, 0.190, 0.128, 0.205), (1.58, 0.105, 0.112, 0.130))
HEAD_AT = (0.0, 1.618, -0.118)
SIGN = [  # corbeau stylisé peint sur le tablier, dans un carré de côté 2
    [(-0.95, 0.10), (-0.50, 0.34), (-0.18, 0.62), (0.10, 0.70), (0.34, 0.60), (0.80, 0.44), (0.36, 0.40)], [(0.36, 0.40), (0.30, 0.10), (0.10, -0.20), (-0.20, -0.40), (-0.70, -0.86)],
    [(-0.95, 0.10), (-0.30, 0.12), (0.06, 0.02)], [(-0.86, -0.12), (-0.28, -0.06), (0.02, -0.10)], [(-0.74, -0.32), (-0.24, -0.22), (-0.06, -0.24)], [(-0.10, -0.36), (-0.02, -0.72), (0.16, -0.72)], [(0.06, -0.24), (0.16, -0.60), (0.34, -0.60)], C.circle(0.06, 9, (0.18, 0.54)),
]


# =============================================================================
# Plumes
# =============================================================================

VANE = np.array([0.46, 0.84, 1.0, 1.02, 0.94, 0.70, 0.06])


def plume(bag, mat, P, up, width, closed=False, keel=0.13, bend=0.0):
    """Une plume : hampe en arête, deux barbes ; tuile S du pied à la pointe, V en travers."""
    n = len(P)
    T_, N, B = L.frames(P, up)
    f = L.arc_length(P)
    f = f / f[-1]
    w = width / 2 * np.interp(f, np.linspace(0, 1, len(VANE)), VANE)[:, None]
    left, mid, right = P - B * w * (1 - bend) - N * w * 0.10, P + N * w * keel, P + B * w * (1 + bend) - N * w * 0.10
    if closed:
        bag.grid(mat, np.stack([left, mid, right, P - N * w * keel * 0.55], 1), f, np.array([0.0, 0.5, 1.0, 0.5, 0.0]), closed=True, grads=np.repeat(f, 4))
    else:
        bag.grid(mat, np.stack([left, mid, right], 1), f, np.array([0.0, 0.5, 1.0]), grads=np.repeat(f, 3))


def plumage(bag, mat, field, roots, lengths, widths, lift=0.004, flare=0.030, steps=5, fan=0.0, seed=1, closed=False, way=(0, -1.0, 0), stiff=0.55):
    """Plumes couchées sur un volume, qui s'écartent de flare à la pointe. fan : ouverture en
    éventail selon x ; way : direction de tombée."""
    g = np.random.default_rng(seed)
    p = np.asarray(roots, float).reshape(-1, 3)
    n = len(p)
    ln = np.broadcast_to(np.asarray(lengths, float), (n,)) * g.uniform(0.88, 1.12, n)
    wd = np.broadcast_to(np.asarray(widths, float), (n,)) * g.uniform(0.90, 1.10, n)
    down = np.asarray(way, float) + np.stack([p[:, 0] * fan, np.zeros(n), np.zeros(n)], 1) + g.normal(0, 0.05, (n, 3))
    nor = field.normal(p, 0.016).astype(float)
    d = L.unit(down - nor * (down * nor).sum(1, keepdims=True))
    base = g.uniform(0.0, 0.006, n)
    pts, ups = [p - nor * 0.006], [nor]
    for k in range(steps):
        t = (k + 1) / steps
        q = pts[-1] + d * (ln / steps)[:, None]
        v, m = field.value(q).astype(float), field.normal(q, 0.016).astype(float)
        near = np.clip(1 - np.abs(v) / 0.10, 0, 1)[:, None]
        gap = lift + base + flare * t * t
        q = q + m * np.clip(gap - v, -0.012, 0.06)[:, None] * near
        u = L.unit(ups[-1] * stiff + m * near + 1e-6)
        d = L.unit((q - pts[-1]) * 0.6 / (ln / steps)[:, None] + 0.4 * L.unit(down))
        pts.append(q)
        ups.append(u)
    pts, ups = np.stack(pts, 1), np.stack(ups, 1)
    for i in range(n):
        plume(bag, mat, pts[i], ups[i], wd[i], closed, bend=g.uniform(-0.12, 0.12))


def around_rows(field, rows, start, seed=1, sway=0.0, center=(0.0, 0.0)):
    """Pieds de plumes en rangs autour d'un volume ; rows : (hauteur, nombre, ouverture devant)."""
    out = []
    for r, (y, count, gap) in enumerate(rows):
        span = math.tau - 2 * gap
        for k in range(count):
            a = gap + span * (k + (0.25 if r % 2 else 0.75)) / count
            p = field.around(y + sway * math.cos(a), a, center)
            if p is not None:
                out.append(p)
    return np.array(out)


def plume_tile(dark, mid, gloss, violet, shaft, seed=0):
    """Plume de corbeau : barbes couchées en biais, reflets bleu-vert et violets, bords effilochés."""
    def paint(u, v):
        x = (u - 0.5) * 2
        ax = np.abs(x)
        side = np.where(x > 0, 1.0, 7.0)
        slant = v * 34 - ax * 7.0
        barb = L.gnoise(np.stack([slant * 2.6, side, ax * 1.4], 1).astype(F), seed + 1)
        fine = L.gnoise(np.stack([slant * 7.0, side, ax * 3.0], 1).astype(F), seed + 2)
        n = L.fbm(np.stack([u * 2.2, v * 3.4, u * 0 + seed], 1).astype(F), 1.0, 3, seed + 3)
        c = L.mix(dark, mid, np.clip(0.45 + 0.55 * barb + 0.35 * fine + 0.35 * n, 0, 1))
        sheen = L.step(0.05, 0.75, 1 - np.abs(ax - 0.42) * 2.2 + 0.5 * n)
        c = L.mix(c, gloss, sheen * L.step(0.10, 0.45, v) * 0.55 * (0.7 + 0.3 * barb))
        c = L.mix(c, violet, L.step(0.25, 0.75, n + 0.35 * np.sin(v * 5 + seed)) * 0.42)
        slit = L.step(0.52, 0.80, L.gnoise(np.stack([slant * 0.85, side + 3, ax * 0.3], 1).astype(F), seed + 4)) * L.step(0.35, 0.80, ax)
        c = c * (1 - 0.72 * slit)[:, None]
        c = L.mix(c, np.minimum(np.asarray(mid, F) * 1.9, 255), L.step(0.80, 1.0, v) * 0.30 + L.step(0.93, 1.0, ax) * 0.30)
        w = 0.052 * (1 - 0.72 * v)
        c = L.mix(c, np.asarray(dark, F) * 0.35, L.step(w * 2.6, w * 1.2, ax) * 0.7)
        c = L.mix(c, shaft, L.step(w, w * 0.4, ax) * 0.85)
        return c * (0.34 + 0.66 * L.step(0.0, 0.34, v))[:, None]
    return paint


# =============================================================================
# Corps
# =============================================================================

def hem_line(a):
    """Bas en loques : longues déchirures irrégulières."""
    s = np.abs(((a * 11 / math.tau + 0.11 * np.sin(a * 3)) % 1) - 0.5) * 2
    q = np.abs(((a * 23 / math.tau + 0.17 * np.sin(a * 5 + 1)) % 1) - 0.5) * 2
    return 0.040 + 0.115 * np.clip(s - 0.45, 0, 1) ** 1.2 * (1 + 0.6 * np.sin(a * 2 + 2)) + 0.045 * np.clip(q - 0.40, 0, 1)


def build_body():
    print('robe', flush=True)
    robe_ = C.Sheath(0.02, 1.62, lambda Y, Q: C.oval(Y, Q, ROBE) + C.drape(Y, Q, 0.98, 0.03, 19, 0.050, 33, gather=0.005, hollow=0.04) + 0.6 * C.drape(Y, Q, 1.06, 1.42, 15, 0.012, 35, wave=0.0, hollow=0.04) * (Y > 1.03))
    robe = L.Field(L.ticks(-0.52, 0.52, 0.0056 * STEP), L.ticks(0.02, 1.62, 0.0056 * STEP), L.ticks(-0.48, 0.52, 0.0056 * STEP))
    robe.shape(lambda X, Y, Z: np.maximum(robe_.dist(X, Y, Z), np.maximum(np.asarray(hem_line(np.arctan2(X, -Z)), F) - Y, Y - F(1.585))), (-0.6, 0.0, -0.6), (0.6, 1.7, 0.6), 0.004)
    # l'ourlet est creux : on voit la doublure et les serres
    robe.shape(lambda X, Y, Z: np.maximum(robe_.dist(X, Y, Z, -0.024), Y - F(0.34)), (-0.6, 0.0, -0.6), (0.6, 0.40, 0.6), 0.004, 'cut')
    skirt = robe.object('laine_loques', 'laine_loques', 7900, lambda p: np.where(p[:, 1] < 0.36, 1.15, np.where((p[:, 1] > 1.10) & (np.abs(np.arctan2(p[:, 0], -p[:, 2])) > 0.8), 0.25, 1.0)))
    L.cull(skirt, lambda p: (p[:, 1] > 1.52) | ((robe_.polar(p)[1] < robe_.polar(p)[2] - 0.012) & (p[:, 1] > 0.26)))

    # --- Tête et masque ---------------------------------------------------------------------------------
    print('tête', flush=True)
    fine = 0.0022 * STEP
    hf = L.Field(L.ticks(-0.130, 0.130, fine), L.ticks(1.40, 1.80, fine), L.ticks(-0.300, 0.060, fine))
    hd = C.old_head(hf, HEAD_AT, pitch=0.06, gaunt=1.25, nose=0.80, hook=1.0, brow=1.0, frown=1.0, age=1.15, slant=0.20, lids=0.44)
    hf.push(lambda p, n: 0.0010 * L.fbm(p, 60, 3, 4))
    s = hd.s
    at = lambda x, y, z: hd.at(x / s, y / s, -z / s)
    skull = hf.object('tete', 'derme_tete', 2600, lambda p: np.where(p[:, 1] < 1.615, 0.40, 1.0))
    inv = lambda p: (np.asarray(p, float) - hd.o) @ hd.R
    L.cull(skull, lambda p: (inv(p)[:, 1] > 0.045) | (p[:, 1] < 1.44) | (inv(p)[:, 2] > 0.02) & (inv(p)[:, 1] > -0.02))
    mf, notches = mask(at, hd)
    bone = mf.object('os_masque', 'os_masque', 4600, lambda p: np.where(p[:, 2] < HEAD_AT[2] - 0.03, 0.55, 1.0))
    L.cull(bone, lambda p: (hf.value(p) < -0.002) & (inv(p)[:, 1] < 0.10))

    eyes, metal, glow, small, hair, feather, wood, ivory, cords = (L.Kitbag() for _ in range(9))
    C.eyes(eyes, hd, ('lueur_oeil', 'lueur_oeil'))
    whole = C.Union(mf, hf, robe)
    for a, b in notches:  # agrafes de bronze sur la fêlure
        a, b = mf.settle([a, b])
        n = mf.normal((a + b) / 2, 0.02)[0].astype(float)
        L.tube(metal, 'metal_bronze', [a - n * 0.004, a + n * 0.0045, b + n * 0.0045, b - n * 0.004], 0.0026, 5)
        for q in (a, b):
            K.ball(metal, 'metal_bronze', q + n * 0.003, 0.0040, rows=3, sides=6)

    # --- Couronne de branches mortes ----------------------------------------------------------------------
    print('couronne', flush=True)
    twigs = {}
    for name, pts, radii in (
        ('a', [at(-0.060, 0.115, -0.020), at(-0.108, 0.190, 0.000), at(-0.128, 0.290, 0.035), at(-0.205, 0.385, 0.050), at(-0.222, 0.500, 0.028), at(-0.262, 0.565, 0.030)], (0.0225, 0.0200, 0.0165, 0.0130, 0.0085, 0.0025)),
        ('a1', [at(-0.108, 0.190, 0.000), at(-0.190, 0.215, -0.020), at(-0.268, 0.265, -0.030), at(-0.312, 0.345, -0.010)], (0.0150, 0.0120, 0.0085, 0.0022)),
        ('a2', [at(-0.128, 0.290, 0.035), at(-0.075, 0.375, 0.030), at(-0.082, 0.470, 0.060), at(-0.040, 0.545, 0.062)], (0.0140, 0.0110, 0.0080, 0.0022)),
        ('a3', [at(-0.205, 0.385, 0.050), at(-0.275, 0.415, 0.075), at(-0.330, 0.470, 0.070)], (0.0100, 0.0075, 0.0020)),
        ('a4', [at(-0.190, 0.215, -0.020), at(-0.232, 0.190, -0.055), at(-0.285, 0.205, -0.075)], (0.0085, 0.0062, 0.0018)),
        ('b', [at(0.062, 0.115, -0.020), at(0.098, 0.200, 0.010), at(0.170, 0.275, 0.030), at(0.255, 0.312, 0.020), at(0.312, 0.400, 0.034), at(0.360, 0.440, 0.030)], (0.0230, 0.0205, 0.0175, 0.0130, 0.0085, 0.0025)),
        ('b1', [at(0.098, 0.200, 0.010), at(0.072, 0.300, 0.045), at(0.118, 0.400, 0.070), at(0.095, 0.505, 0.066), at(0.135, 0.590, 0.070)], (0.0160, 0.0135, 0.0105, 0.0070, 0.0022)),
        ('b2', [at(0.118, 0.400, 0.070), at(0.180, 0.455, 0.085), at(0.200, 0.530, 0.080)], (0.0090, 0.0065, 0.0020)),
        ('b3', [at(0.255, 0.312, 0.020), at(0.320, 0.300, -0.015), at(0.372, 0.330, -0.030)], (0.0090, 0.0068, 0.0020)),
        ('c', [at(0.004, 0.140, 0.010), at(0.020, 0.215, 0.045), at(0.000, 0.300, 0.075), at(0.024, 0.385, 0.092)], (0.0150, 0.0115, 0.0080, 0.0022)),
    ):
        n = max(7, int(len(pts) * 2.6))
        P = L.spline(pts, n)
        g = np.random.default_rng(len(twigs) + 3)
        P[1:-1] += g.normal(0, 0.0045, (n - 2, 3))
        R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii) * g.uniform(0.86, 1.16, n)
        L.tube(wood, 'bois_mort', P, R, 7 if radii[0] > 0.012 else 5, up=(0.3, 0.2, 1))
        twigs[name] = P
    for name, count in (('a', 5), ('b', 5), ('a1', 3), ('b1', 4), ('a2', 2)):  # piquants et moignons
        P = twigs[name]
        for k in range(count):
            i = 2 + (k * 2) % (len(P) - 3)
            d = L.unit(np.array([math.sin(k * 2.3 + len(name)), 0.55 + 0.3 * math.cos(k), math.cos(k * 2.9)]))
            L.tube(wood, 'bois_mort', [P[i], P[i] + d * 0.020, P[i] + d * 0.034 + np.array([0, 0.008, 0])], [0.0068, 0.0046, 0.0012], 5)
    for q in range(2):  # liens de la couronne autour du crâne
        loop = [at(0.112 * math.sin(b), 0.096 + 0.018 * math.cos(b * 2 + q) + 0.013 * q, 0.004 - 0.122 * math.cos(b)) for b in np.arange(30) / 30 * math.tau]
        loop = K.smooth_line(np.array([p + mf.normal(p, 0.02)[0] * (0.0065 - mf.value(p)[0]) for p in loop]), 2, True)
        K.closed_tube(cords, 'corde', loop, 0.0072, 6, ref=K.CORD)
    for name, i in (('a', 1), ('b', 1), ('c', 1)):  # ligatures au pied des branches
        P = twigs[name]
        d = L.unit(P[i] - P[0])
        thick = 0.0150 if name == 'c' else 0.0215
        for h in (0.026, 0.036, 0.046, 0.056):
            e = L.unit(np.cross(d, [0, 0, 1.0]))
            w = np.cross(d, e)
            K.closed_tube(cords, 'corde', [P[0] + d * h + (e * math.cos(b) + w * math.sin(b)) * (thick + 0.0030) for b in np.arange(9) / 9 * math.tau], 0.0056, 5, ref=K.CORD)
    charms(small, cords, feather, twigs)
    raven(feather, small, glow, twigs['b'])

    # --- Cape : base sombre, rangs de plumes, grande queue ---------------------------------------------------
    print('plumes', flush=True)
    cape = L.Field(L.ticks(-0.36, 0.36, 0.0060 * STEP), L.ticks(0.80, 1.64, 0.0060 * STEP), L.ticks(-0.26, 0.38, 0.0060 * STEP))
    cape_ = C.Sheath(0.80, 1.64, lambda Y, Q: C.oval(Y, Q, ((0.80, 0.285, 0.235, 0.300), (1.10, 0.292, 0.222, 0.300), (1.30, 0.300, 0.206, 0.292), (1.42, 0.290, 0.176, 0.270), (1.50, 0.222, 0.146, 0.212), (1.58, 0.140, 0.128, 0.150), (1.64, 0.118, 0.110, 0.130))))
    cape.shape(lambda X, Y, Z: np.maximum(cape_.dist(X, Y, Z), Y - F(1.60)), (-0.5, 0.7, -0.5), (0.5, 1.7, 0.5), 0.004)
    front = lambda y: float(np.interp(y, (0.95, 1.30, 1.50, 1.56), (0.95, 0.72, 0.56, 0.66)))
    rows = [(y, n, front(y)) for y, n in ((1.06, 19), (1.13, 20), (1.20, 20), (1.27, 20), (1.34, 20), (1.405, 19), (1.460, 18), (1.510, 16), (1.555, 13))]
    for k, row in enumerate(rows):
        roots = around_rows(cape, [row], 0, k)
        plumage(feather, 'plume', cape, roots, 0.250 - 0.016 * k, 0.082 - 0.0036 * k, lift=0.004 + 0.002 * (k % 2), flare=0.030, seed=40 + k, steps=5 if k < 6 else 4, fan=0.10)
    # queue : longues plumes du dos, deux épaisseurs
    back = C.Union(robe, cape)
    for k, (count, y, ln, wd, span) in enumerate(((7, 1.13, 0.98, 0.112, 0.165), (6, 1.10, 0.78, 0.100, 0.150), (5, 1.13, 0.56, 0.092, 0.120))):
        roots = [cape.back(x, y) for x in np.linspace(-span, span, count)]
        plumage(feather, 'plume', back, roots, ln, wd, lift=0.010 + 0.010 * k, flare=0.055, steps=8, fan=0.75, seed=60 + k, closed=True)
    # fraise de plumes dressées derrière la tête
    ruff = []
    for k, (count, y, ln, tilt, wd) in enumerate(((19, 1.500, 0.225, 0.72, 0.062), (17, 1.525, 0.200, 0.34, 0.058), (16, 1.535, 0.150, 0.95, 0.052))):
        for i in range(count):
            a = 0.72 + (math.tau - 1.44) * (i + 0.5 * (k % 2)) / (count - 1 + 0.5 * (k % 2))
            p = cape_.point(y, a, -0.016)
            o = np.array([math.sin(a), 0, -math.cos(a)])
            j = 1 + 0.22 * math.sin(i * 2.7 + k)
            rear = 0.5 - 0.5 * math.cos(a)
            d = L.unit(o * tilt + np.array([0, 0.25 + 0.75 * rear, 0]))
            up_ = L.unit(np.cross(np.cross(d, o + np.array([0, -0.3, 0])), d))
            t = np.linspace(0, 1, 6)[:, None]
            P = p + d * ln * j * t * (0.80 + 0.35 * rear) + o * 0.040 * t ** 2 + np.array([0, -0.030, 0]) * t ** 2.5
            plume(feather, 'plume', P, np.broadcast_to(up_, (6, 3)), wd, closed=True, bend=0.06 * math.sin(i * 1.9))
    beard(hair, ivory, hd, whole, hf)
    ribs(ivory, cords, robe)
    girdle(metal, small, cords, glow, ivory, feather, robe)
    corps = [skirt, skull, bone] + eyes.objects('oeil', 85) + feather.objects('plumes', 70) + wood.objects('bois', 60) + cords.objects('cordes', 60) + ivory.objects('os', 60) + metal.objects('metal', 50) + small.objects('atours', 50) + hair.objects('poil', 70) + glow.objects('lueurs', 60)
    return corps, dict(robe=robe_, hd=hd, head=hf, inv=inv, at=at)


def mask(at, hd):
    """Crâne de corbeau géant porté en masque : boîte ronde, orbites profondes, long bec."""
    s = 0.0025 * STEP
    f = L.Field(L.ticks(-0.135, 0.135, s), L.ticks(1.42, 1.83, s), L.ticks(-0.530, 0.045, s))
    turn = hd.angles
    f.ell(at(0, 0.052, 0.012), (0.101, 0.090, 0.112), 0.01, turn)
    f.ell(at(0, 0.052, -0.070), (0.083, 0.062, 0.062), 0.026, turn)
    # bec : arête haute, flancs plats, bout crochu
    wide = (hd.R @ np.array([1.0, 0, 0]), 0.66)
    f.path([at(0, 0.034, -0.080), at(0, 0.028, -0.160), at(0, 0.012, -0.245), at(0, -0.018, -0.320), at(0, -0.058, -0.372), at(0, -0.092, -0.386)], [0.066, 0.055, 0.044, 0.031, 0.016, 0.004], 0.020, 40, flat=wide)
    f.path([at(0, 0.088, -0.090), at(0, 0.080, -0.160), at(0, 0.054, -0.250), at(0, 0.010, -0.330), at(0, -0.046, -0.382)], [0.014, 0.0125, 0.0100, 0.0080, 0.0050], 0.014, 40)
    # arcades, joues, barre jugale
    f.path([at(0.018, 0.060, -0.140), at(0.052, 0.062, -0.128), at(0.088, 0.046, -0.080), at(0.100, 0.020, -0.030)], [0.010, 0.0135, 0.0130, 0.0100], 0.010, 26, both=True)
    f.path([at(0.034, -0.018, -0.165), at(0.058, -0.036, -0.112), at(0.084, -0.030, -0.050), at(0.092, 0.000, 0.004)], [0.0110, 0.0085, 0.0085, 0.0120], 0.008, 26, both=True)
    # orbites, narines, sutures
    f.ell(at(0.0500, 0.012, -0.125), (0.0315, 0.0290, 0.060), 0.006, turn, 'cut', both=True)
    f.ell(at(0.0800, 0.000, -0.085), (0.0280, 0.0220, 0.034), 0.006, turn, 'cut', both=True)
    f.path([at(0.036, 0.022, -0.205), at(0.035, 0.012, -0.240), at(0.030, -0.002, -0.272)], [0.0095, 0.0085, 0.0040], 0.004, 14, 'cut', both=True)
    # dessous : la place du visage
    f.ell(at(0, -0.075, -0.030), (0.080, 0.072, 0.125), 0.010, turn, 'cut')
    f.ell(at(0, -0.040, -0.215), (0.021, 0.026, 0.120), 0.008, turn, 'cut')
    for k in range(3):  # sutures du front
        y = 0.120 - 0.020 * k
        f.stroke(f.settle([at(x, y - 1.6 * x * x + 0.004 * math.sin(x * 260 + k), -0.100 + 0.6 * abs(x)) for x in np.linspace(-0.060, 0.060, 15)]), 0.0030, -0.0026, 0.0010, seed=k)
    crack = f.settle([at(*p) for p in ((-0.020, 0.140, -0.030), (-0.034, 0.128, -0.060), (-0.028, 0.110, -0.092), (-0.044, 0.094, -0.108), (-0.040, 0.080, -0.128))])
    f.stroke(crack, 0.0062, -0.0100, 0.0012, taper=0.5, wobble=0.004, seed=4)
    side = f.settle([at(*p) for p in ((0.030, 0.052, -0.180), (0.036, 0.034, -0.196), (0.030, 0.026, -0.222), (0.034, 0.006, -0.236), (0.028, -0.010, -0.256))])
    f.stroke(side, 0.0048, -0.0070, 0.0010, taper=0.5, wobble=0.003, seed=6)
    f.push(lambda p, n: 0.0017 * L.fbm(p, 34, 3, 5) + 0.0007 * L.fbm(p, 110, 2, 6))
    pins = []
    for q in (0.16, 0.42, 0.68):
        i = int(q * (len(crack) - 1))
        p, d = crack[i], L.unit(crack[min(i + 2, len(crack) - 1)] - crack[max(i - 2, 0)])
        n = f.normal(p, 0.02)[0].astype(float)
        e = L.unit(np.cross(d, n))
        pins.append((p - e * 0.0135, p + e * 0.0135))
    return f, pins


def raven(bag, small, glow, branch):
    """Corbeau vivant, perché sur la branche de droite, tête tournée vers l'avant."""
    foot = branch[int(len(branch) * 0.52)] + np.array([0, 0.013, 0])
    f = L.Field(L.ticks(foot[0] - 0.115, foot[0] + 0.115, 0.0028 * STEP), L.ticks(foot[1] - 0.05, foot[1] + 0.215, 0.0028 * STEP), L.ticks(foot[2] - 0.135, foot[2] + 0.215, 0.0028 * STEP))
    at = lambda x, y, z: foot + np.array([x * math.cos(0.45) - z * math.sin(0.45), y, x * math.sin(0.45) + z * math.cos(0.45)])
    lean = (0.62, -0.45, 0.0)
    f.ell(at(0, 0.070, 0.014), (0.040, 0.044, 0.070), 0.01, lean)
    f.ell(at(0, 0.098, -0.020), (0.032, 0.034, 0.036), 0.018)
    f.path([at(0, 0.100, -0.018), at(0, 0.132, -0.034), at(0, 0.150, -0.046)], [0.030, 0.024, 0.024], 0.012, 14)
    f.ell(at(0, 0.156, -0.052), (0.0235, 0.0225, 0.0280), 0.008)
    f.path([at(0, 0.155, -0.070), at(0, 0.154, -0.092), at(0, 0.147, -0.112), at(0, 0.137, -0.121)], [0.0125, 0.0105, 0.0066, 0.0016], 0.006, 16)
    f.path([at(0, 0.050, 0.060), at(0, 0.018, 0.120), at(0, -0.018, 0.180)], [0.030, 0.021, 0.014], 0.014, 14)
    for s in (-1, 1):
        f.ell(at(s * 0.035, 0.070, 0.030), (0.0135, 0.036, 0.076), 0.008, (0.66, -0.45, 0.0))
    for k in range(4):  # gorge hirsute
        for s in (-1, 1):
            f.stroke(f.settle([at(s * 0.006 * (k + 0.5), 0.128 - 0.004 * k, -0.054), at(s * 0.009 * (k + 0.5), 0.098 - 0.004 * k, -0.052)]), 0.006, 0.0050, 0.002, taper=0.7, seed=k)
    f.push(lambda p, n: 0.0010 * L.fbm(p, 60, 3, 3))
    body = f.object('corbeau', 'corbeau', 1100)
    bag_objects.append(body)
    for s in (-1, 1):  # rémiges et queue
        for k in range(4):
            a, b = at(s * (0.047 - 0.003 * k), 0.080 - 0.012 * k, 0.050 + 0.004 * k), at(s * (0.020 + 0.004 * k), -0.004 - 0.008 * k, 0.176 - 0.012 * k)
            m = (a + b) / 2 + np.array([0, 0.006, 0]) + (at(s * 0.012, 0, 0) - foot)
            plume(bag, 'plume', L.spline([a, m, b], 5), np.broadcast_to(L.unit(at(s * 1.0, 0.45, 0.1) - foot), (5, 3)), 0.030, closed=True)
    for k in range(5):
        a, b = at((k - 2) * 0.008, 0.036, 0.095), at((k - 2) * 0.017, -0.040 + 0.004 * abs(k - 2), 0.222 - 0.008 * abs(k - 2))
        plume(bag, 'plume', L.spline([a, (a + b) / 2 + np.array([0, 0.005, 0]), b], 5), np.broadcast_to(np.array([0, 1.0, 0.3]), (5, 3)), 0.030, closed=True)
    for s in (-1, 1):
        K.ball(glow, 'lueur_ambre', at(s * 0.0205, 0.160, -0.060), 0.0052, rows=4, sides=8)
        hip = at(s * 0.018, 0.040, 0.004)
        L.tube(small, 'serre', [hip, at(s * 0.018, 0.014, -0.004), at(s * 0.018, 0.002, -0.004)], [0.0062, 0.0042, 0.0046], 5)
        for q in (-0.5, 0.0, 0.5, math.pi):
            d = at(math.sin(q), 0, -math.cos(q)) - foot
            p = at(s * 0.018, 0.002, -0.004)
            L.tube(small, 'serre', [p, p + d * 0.013 + np.array([0, 0.003, 0]), p + d * 0.022 + np.array([0, -0.010, 0])], [0.0040, 0.0036, 0.0010], 4)


bag_objects = []


def charms(small, cords, feather, twigs):
    """Petites pierres trouées et plumes liées aux rameaux, tout contre le bois."""
    for name, i, r, drop in (('a1', -3, 0.0170, 0.030), ('a', -5, 0.0140, 0.026), ('b3', -3, 0.0150, 0.028), ('b1', -4, 0.0125, 0.026)):
        p = twigs[name][i]
        K.closed_tube(cords, 'corde', [p + np.array([0.0110 * math.cos(b), 0.0110 * math.sin(b), 0]) for b in np.arange(8) / 8 * math.tau], 0.0030, 4, (0, 0, 1), ref=K.CORD)
        q = p - np.array([0, drop + r, 0])
        L.tube(cords, 'corde', [p - np.array([0, 0.008, 0]), q + np.array([0, r, 0])], 0.0028, 4, ref=K.CORD)
        K.closed_tube(small, 'galet', [q + np.array([r * 0.82 * math.cos(b), r * math.sin(b), 0.002 * math.sin(b * 2)]) for b in np.arange(11) / 11 * math.tau], r * 0.46, 6, (0, 0, 1))
    for name, i, d in (('a3', -2, (-0.4, -1, 0)), ('b2', -2, (0.3, -1, 0.2)), ('a2', -3, (0.2, -1, -0.2))):
        p = twigs[name][i]
        d = L.unit(np.array(d))
        plume(feather, 'plume', np.array([p + d * 0.095 * t + np.array([0.010 * math.sin(t * 2.2), 0, 0]) for t in np.linspace(0, 1, 5)]), np.broadcast_to(np.array([0, 0, -1.0]), (5, 3)), 0.026, closed=True)


def beard(bag, ivory, hd, solid, head):
    """Barbe grise, rare et longue, deux tresses fines tenues par des osselets."""
    g = random.Random(5)
    for row, (count, span, f0, ln) in enumerate(((11, 0.100, 0.190, 0.150), (9, 0.070, 0.212, 0.215), (6, 0.040, 0.222, 0.265))):
        for k in range(count):
            x = span * (2 * (k + 0.5) / count - 1)
            a = hd.at(x, -0.236 - 0.030 * (1 - (x / 0.10) ** 2) - 0.006 * row, f0 - 4.0 * x * x)
            b = a + np.array([x * 0.22 + g.uniform(-0.010, 0.010), -ln * g.uniform(0.75, 1.20), -0.002 - 0.006 * row])
            sway = g.uniform(-0.012, 0.012)
            C.lock(bag, 'barbe', [a, a * 0.70 + b * 0.30 + np.array([sway * 0.5, 0, -0.022]), a * 0.35 + b * 0.65 + np.array([sway, 0, -0.018]), b], g.uniform(0.0125, 0.0180), up=np.broadcast_to(np.array([0, 0, -1.0]), (8, 3)), n=8, sides=4, solid=solid, lift=0.003 + 0.002 * row)
    for s in (-1, 1):
        for k in range(4):  # moustache mince
            a = hd.at(s * (0.012 + 0.016 * k), -0.148 - 0.004 * k, 0.252 - 0.010 * k)
            b = a + np.array([s * (0.014 + 0.007 * k), -0.098 + 0.016 * k, -0.002])
            C.lock(bag, 'barbe', [a, a * 0.5 + b * 0.5 + np.array([s * 0.009, 0.006, -0.010]), b], 0.0115, up=np.broadcast_to(np.array([0, 0, -1.0]), (7, 3)), n=7, sides=4, solid=solid, lift=0.004)
        top = hd.at(s * 0.052, -0.262, 0.190)  # tresse
        pts = [top + np.array([s * 0.004 * q, -0.030 * q, -0.012 * math.sin(min(q * 0.6, 1.5))]) for q in range(11)]
        pts = K.smooth_line(np.array([p + solid.normal(p, 0.02)[0] * max(0.012 - float(solid.value(p)[0]), 0) for p in pts]), 1)
        L.tube(bag, 'barbe', L.spline(pts, 21), [0.0072 * (1 + 0.22 * math.sin(i * math.pi)) * (1.15 if i % 2 else 0.82) for i in range(21)], 5, n=21, unit=True)
        for q in (3, 6, 9):
            d = L.unit(pts[q + 1] - pts[q - 1])
            L.tube(ivory, 'os_cotes', [pts[q] - d * 0.0085, pts[q] - d * 0.005, pts[q] + d * 0.005, pts[q] + d * 0.0085], [0.0084, 0.0104, 0.0104, 0.0084], 7)


def ribs(ivory, cords, robe):
    """Côtes d'un animal cousues sur la robe, en plastron."""
    for k in range(5):
        y = 1.395 - 0.063 * k
        for s in (-1, 1):
            pts = []
            for a in np.linspace(0.10, 1.10 - 0.05 * k, 7):
                p = robe.around(y + 0.040 * math.sin(a * 1.2) - 0.012 * math.cos(a * 2), s * a)
                pts.append(p + robe.normal(p, 0.03)[0] * (0.0120 + 0.014 * math.sin(a * 1.6)))
            L.tube(ivory, 'os_cotes', L.spline(pts, 10), np.interp(np.linspace(0, 1, 10), (0, 0.10, 0.55, 1), (0.0150, 0.0108, 0.0142, 0.0080)) * (1 + 0.05 * np.sin(np.arange(10) * 2.1 + k)), 7, n=10, flat=0.86)
    line = [robe.front(0, y) + np.array([0, 0, -0.012]) for y in np.linspace(1.425, 1.115, 9)]
    L.tube(ivory, 'os_cotes', line, [0.015, 0.020, 0.015, 0.020, 0.015, 0.019, 0.014, 0.017, 0.008], 8, n=9)
    for k in range(5):  # points de corde en croix
        y = 1.395 - 0.063 * k
        for s in (-1, 1):
            q = robe.front(s * 0.030, y - 0.008)
            c = np.array([q[0], q[1], q[2] - 0.016])
            L.tube(cords, 'corde', [c + np.array([-s * 0.024, 0.017, 0.004]), c + np.array([0, 0, -0.004]), c + np.array([s * 0.016, -0.017, 0.006])], 0.0036, 4, ref=K.CORD)


def girdle(metal, small, cords, glow, ivory, feather, robe):
    """Corde à trois tours, tablier peint, lanterne à feu follet, fioles, herbes, crâne et livre."""
    for k, y in enumerate((0.990, 1.006, 1.022)):
        ring = K.smooth_line(K.ring(robe, y, 40), 3, True)
        ring = ring + robe.normal(ring, 0.03) * (0.0085 + 0.002 * (k % 2))
        K.closed_tube(cords, 'corde', ring, 0.0088, 6, ref=K.CORD)
    # tablier de cuir peint
    rows, cols = 11, 7
    P = np.zeros((rows, cols, 3))
    S = np.zeros((rows, cols))
    for i, t in enumerate(np.linspace(0, 1, rows)):
        y = 0.985 - 0.56 * t
        for j, x in enumerate(np.linspace(-1, 1, cols)):
            w = 0.098 + 0.034 * t
            yy = y - (0.030 * (1 - x * x) + 0.016 * math.sin(j * 2.6)) * t ** 3
            q = robe.front(x * w, yy)
            P[i, j] = (x * w, yy, q[2] - 0.013 - 0.006 * math.sin(t * 6 + x * 2))
            S[i, j] = 0.56 * t
    P = np.stack([np.concatenate([K.smooth_line(P[:, j], 2)], 0) for j in range(cols)], 1)
    v = np.linspace(-0.120, 0.120, cols)
    small.grid('cuir_tablier', np.concatenate([P, (P + np.array([0, 0, 0.006]))[:, ::-1]], 1), np.linspace(0, 0.56, rows), np.concatenate([v, v[::-1], v[:1]]), closed=True)
    for j in range(cols):  # osselets au bas du tablier
        p = P[-1, j]
        L.tube(cords, 'corde', [p + np.array([0, 0.010, -0.004]), p + np.array([0, -0.014, -0.003])], 0.0024, 4, ref=K.CORD)
        L.tube(ivory, 'os_cotes', [p + np.array([0, -0.012, -0.003]), p + np.array([0, -0.018, -0.003]), p + np.array([0, -0.036, -0.002]), p + np.array([0, -0.043, -0.002])], [0.0048, 0.0062, 0.0034, 0.0058], 5)
    # boucle : crâne de petit oiseau
    p = robe.front(0, 1.006)
    birdskull(ivory, glow, p + np.array([0, 0.004, -0.034]), L.turn(0.34), 0.052)
    # lanterne à la hanche gauche, posée contre la robe
    a = -0.95
    q = robe.around(0.965, a)
    o = np.array([math.sin(a), 0, -math.cos(a)])
    K.lantern(metal, 'metal_fer', 'lueur_follet', q + o * 0.052 - np.array([0, 0.018, 0]), 0.036, 0.082)
    L.tube(metal, 'metal_fer', [q + o * 0.014 + np.array([0, 0.040, 0]), q + o * 0.044 + np.array([0, 0.018, 0]), q + o * 0.052 - np.array([0, 0.016, 0])], 0.0044, 5)
    # fioles bouchées
    for k, a in enumerate((0.66, 0.92, 1.17)):
        q = robe.around(0.930 - 0.012 * (k % 2), a)
        o = np.array([math.sin(a), 0, -math.cos(a)])
        c = q + o * 0.026
        prof = ((0.038, 0.0095), (0.030, 0.0085), (0.018, 0.0110), (0.004, 0.0190), (-0.022, 0.0205), (-0.034, 0.0140))
        L.tube(glow if k == 1 else small, 'lueur_fiole' if k == 1 else 'verre_fiole', [c + np.array([0, h, 0]) for h, _ in prof], [r for _, r in prof], 9)
        L.tube(small, 'liege', [c + np.array([0, h, 0]) for h in (0.034, 0.050)], [0.0082, 0.0092], 7)
        K.closed_tube(cords, 'corde', [c + np.array([0.0105 * math.cos(b), 0.026, 0.0105 * math.sin(b)]) for b in np.arange(9) / 9 * math.tau], 0.0032, 4, ref=K.CORD)
        L.tube(cords, 'corde', [c + np.array([0, 0.026, 0]) - o * 0.010, q + o * 0.012 + np.array([0, 0.064, 0])], 0.0030, 4, ref=K.CORD)
    # touffe d'herbes sèches et plumes au côté droit
    a = 1.48
    q = robe.around(0.985, a)
    o = np.array([math.sin(a), 0, -math.cos(a)])
    for k in range(9):
        d = L.unit(np.array([0.16 * math.sin(k * 2.4), -1, 0.16 * math.cos(k * 1.7)]))
        e = q + o * (0.024 + 0.010 * math.sin(k)) + d * (0.150 + 0.030 * math.sin(k * 3.1))
        L.tube(small, 'herbe', [q + o * 0.024 + np.array([0, 0.030, 0]), q + o * 0.028, (q + o * 0.030 + e) / 2, e], [0.0042, 0.0036, 0.0060, 0.0014], 4, n=6)
    # deux longues plumes au bord du tablier
    for s in (-1, 1):
        for k in range(2):
            a = robe.front(s * (0.120 + 0.022 * k), 0.985) + np.array([0, 0, -0.012])
            t = np.linspace(0, 1, 7)
            pts = np.array([[a[0] + s * 0.030 * q, a[1] - (0.36 - 0.07 * k) * q, 0] for q in t])
            pts[:, 2] = [robe.front(x, y)[2] - 0.014 - 0.012 * q for (x, y, _), q in zip(pts, t)]
            plume(feather, 'plume', K.smooth_line(pts, 2), np.broadcast_to(np.array([0, 0, -1.0]), (7, 3)), 0.052, closed=False)


def birdskull(ivory, glow, at, turn, size, mat='os_cotes'):
    """Petit crâne d'oiseau : boîte ronde, bec pointu, orbites qui luisent."""
    p = lambda x, y, z: np.asarray(at, float) + turn @ (np.array([x, y, z]) * size)
    prof = ((0.62, 0.10), (0.52, 0.36), (0.25, 0.54), (-0.08, 0.55), (-0.32, 0.44), (-0.46, 0.33), (-0.62, 0.24), (-1.05, 0.13), (-1.42, 0.02))
    L.tube(ivory, mat, [p(0, 0.02 - 0.05 * max(-z - 0.4, 0) - 0.22 * max(-z - 0.9, 0), z) for z, _ in prof], [r * size for _, r in prof], 9, up=turn @ np.array([0, 1.0, 0]), flat=0.96)
    for s in (-1, 1):
        n = turn @ L.unit(np.array([s * 0.86, 0.10, -0.50]))
        c = p(s * 0.36, 0.08, -0.26)
        K.disc(ivory, 'creux', c + n * size * 0.045, n, (0, 1, 0), size * 0.25, 0.10, 9, 0.002, rings=(0.0, 1.0))
        K.ball(glow, 'lueur_follet_point', c + n * size * 0.050, size * 0.105, rows=4, sides=7)


# =============================================================================
# Bras et jambes
# =============================================================================

SLEEVE = ((-0.62, 0.120, 0.104, 0.170), (-0.36, 0.098, 0.092, 0.122), (-0.08, 0.104, 0.100, 0.106), (0.045, 0.090, 0.090, 0.092), (0.105, 0.030, 0.030, 0.030))


def build_arm():
    print('bras', flush=True)
    low = lambda a: -0.455 - 0.085 * (0.5 - 0.5 * np.cos(a)) + 0.060 * np.abs(((np.abs(a) * 9 / math.tau) % 1) - 0.5) * 2 + 0.018 * np.cos(a * 13)
    sl = C.Sheath(-0.70, 0.13, lambda Y, Q: C.oval(Y, Q, SLEEVE) + 0.012 * np.cos(Q * 6) * np.clip((-Y - 0.10) / 0.4, 0, 1) + 0.006 * np.cos(Q * 11 + 0.4) * 0, pas=0.002)
    f = L.Field(L.ticks(-0.16, 0.16, 0.0038 * STEP), L.ticks(-0.62, 0.15, 0.0038 * STEP), L.ticks(-0.15, 0.24, 0.0038 * STEP))
    C.shell(f, sl, 0.0105, (-0.25, -0.75, -0.2), (0.25, 0.14, 0.30), 0.003, lambda X, Y, Z: np.maximum(np.asarray(low(np.arctan2(X, -Z)), F) - Y, Y - F(0.050)))
    f.ell((0, 0.006, 0), (0.104, 0.100, 0.102), 0.02)
    sleeve = f.object('laine_manche', 'laine_manche', 1900)
    L.cull(sleeve, lambda p: (sl.polar(p)[1] < sl.polar(p)[2] - 0.0070) & (p[:, 1] > low(sl.polar(p)[0]) + 0.10) & (p[:, 1] < 0.03))
    hf = L.Field(L.ticks(-0.115, 0.115, 0.0021 * STEP), L.ticks(-0.915, -0.36, 0.0021 * STEP), L.ticks(-0.150, 0.095, 0.0021 * STEP))
    tips, c = C.orb_hand(hf, thin=0.90, orb=0.070, reach=1.12, knots=1.12)
    hf.path([(0, -0.340, 0.008), (0, -0.440, 0.004), (0, -0.560, 0.0)], [0.040, 0.036, 0.029], 0.014, 16)
    hf.push(lambda p, n: 0.0008 * L.fbm(p, 70, 3, 5))
    hand = hf.object('main', 'derme_main', 2500, lambda p: np.where(p[:, 1] < -0.62, 0.45, 1.0))
    L.cull(hand, lambda p: p[:, 1] > -0.400)
    glow, nails, ivory, cords, feather, wraps = (L.Kitbag() for _ in range(6))
    birdskull(ivory, glow, c + np.array([0, 0.002, 0.012]), np.eye(3), 0.054)
    for k in range(3):  # feux follets en orbite, symétriques deux à deux
        n = L.unit(np.array([(0.62, -0.62, 0.0)[k], 0.72 if k < 2 else 0.95, (0.30, 0.30, -0.55)[k]]))
        u = L.unit(np.cross(n, [0, 0, 1.0]))
        w = np.cross(n, u)
        q = np.linspace(0.2, 0.2 + math.tau * 0.70, 15)
        L.tube(glow, 'lueur_follet_trait', [c + (u * math.cos(b) + w * math.sin(b)) * (0.0600 - 0.004 * i / 14) for i, b in enumerate(q)], 0.0060 * np.sin(np.linspace(0.10, math.pi * 0.97, 15)) ** 0.7 + 0.0006, 5, unit=True)
    for at, e, out, w in tips:
        A.nail(nails, 'griffe', at - e * 0.012 + out * w * 0.40, e, out, w * 2.2, 0.036, 0.52, 0.42, 0.30, 0.95, rows=5)
    # bandelettes de l'avant-bras
    for k in range(5):
        ring = K.ring(hf, -0.430 - 0.028 * k, 12, tilt=0.010 * (1 if k % 2 else -1))
        K.strap(wraps, 'bandelette', hf, ring, 0.033, 0.0032, lift=0.001, n=10, closed=True, smooth=1, hollow=0.05)
    # plumes : trois rangs à l'épaule, puis grandes plumes derrière le bras comme une aile
    for k, (y, count, ln, wd) in enumerate(((-0.165, 12, 0.200, 0.072), (-0.110, 12, 0.185, 0.070), (-0.055, 12, 0.170, 0.068), (0.000, 11, 0.150, 0.064), (0.046, 10, 0.125, 0.060), (0.080, 8, 0.095, 0.060))):
        roots = [f.around(y, (j + 0.5 * (k % 2)) * math.tau / count) for j in range(count)]
        plumage(feather, 'plume', f, roots, ln, wd, lift=0.004, flare=0.030, steps=4, seed=70 + k)
    top = f.top(0, 0)
    for j in range(8):
        a = math.tau * (j + 0.5) / 8
        o = np.array([math.sin(a), 0, -math.cos(a)])
        P = np.array([top + o * 0.112 * t + np.array([0, 0.007 + 0.004 * (j % 2) - 0.056 * t * t, 0]) for t in np.linspace(0, 1, 5)])
        plume(feather, 'plume', P, np.broadcast_to(np.array([0, 1.0, 0]), (5, 3)), 0.062)
    for k in range(6):  # aile
        y = -0.120 - 0.068 * k
        for s in (-1, 1):
            p = f.around(y, s * (math.pi - 0.30))
            ln = 0.250 + 0.030 * k if k < 4 else 0.335 - 0.035 * (k - 4)
            t = np.linspace(0, 1, 7)
            P = np.array([p + np.array([s * 0.012 * q, -ln * q, 0.075 * math.sin(q * 1.9) * (1 - 0.25 * q)]) for q in t])
            plume(feather, 'plume', P, np.broadcast_to(L.unit(np.array([s * 0.85, 0.05, 0.40])), (7, 3)), 0.070, closed=True)
    bras = [sleeve, hand] + feather.objects('plumes_bras', 70) + ivory.objects('os_bras', 60) + glow.objects('lueurs_bras', 60) + nails.objects('griffes', 70) + wraps.objects('bandes', 60)
    return bras, dict(sheath=sl, low=low, orb=c)


def build_leg():
    """Jambe bandée qui finit en serre de corbeau : trois doigts devant, un derrière."""
    print('jambes', flush=True)
    f = L.Field(L.ticks(-0.16, 0.16, 0.0032 * STEP), L.ticks(-0.72, 0.06, 0.0036 * STEP), L.ticks(-0.32, 0.16, 0.0032 * STEP))
    f.path([(0, 0.02, 0.0), (0, -0.20, -0.008), (0, -0.36, -0.010)], [0.082, 0.070, 0.050], 0.02, 14)
    f.path([(0, -0.36, -0.010), (0, -0.50, 0.022), (0, -0.625, 0.020), (0, -0.655, 0.004)], [0.050, 0.036, 0.030, 0.036], 0.014, 18)
    claws = L.Kitbag()
    for a, ln in ((-0.52, 0.185), (0.0, 0.215), (0.52, 0.185), (math.pi, 0.095)):
        d = np.array([math.sin(a), 0, -math.cos(a)])
        o = np.array([0, -0.655, 0.004])
        pts = [o + d * 0.010, o + d * ln * 0.34 + (0, 0.010, 0), o + d * ln * 0.58 + (0, -0.012, 0), o + d * ln * 0.80 + (0, 0.002, 0), o + d * ln + (0, -0.018, 0)]
        f.path(pts, [0.026, 0.0205, 0.0185, 0.0185, 0.0130], 0.007, 26)
        for t in (0.34, 0.58, 0.80):
            f.ell(o + d * ln * t + (0, -0.018, 0), (0.017, 0.012, 0.017), 0.008)
        e = o + d * ln + np.array([0, -0.016, 0])
        A.tooth(claws, 'griffe', e - d * 0.012 + np.array([0, 0.006, 0]), e + d * 0.052 + np.array([0, -0.020, 0]), 0.0135, 0.80, -0.35, 7, 0.12, 6)
    f.shape(lambda X, Y, Z: -(Y - F(-0.695)), (-0.2, -0.75, -0.40), (0.2, -0.665, 0.2), 0.004, 'keep')
    for k in range(9):  # écailles en travers du tarse
        f.stroke(f.line([(-0.034, -0.505 - 0.016 * k, -0.010), (0, -0.500 - 0.016 * k, -0.030), (0.034, -0.505 - 0.016 * k, -0.010)], 9), 0.0065, 0.0032, 0.0015, seed=k)
    leg = f.object('serre_jambe', 'serre_pied', 1700, lambda p: np.where(p[:, 1] < -0.45, 0.5, 1.6))
    L.cull(leg, lambda p: p[:, 1] > 0.0)
    wraps = L.Kitbag()
    for k in range(3):
        ring = K.ring(f, -0.415 - 0.028 * k, 12, center=(0, 0.004), tilt=0.010 * (1 if k % 2 else -1))
        K.strap(wraps, 'bandelette', f, ring, 0.034, 0.0034, lift=0.001, n=10, closed=True, smooth=1, hollow=0.05)
    return [leg] + claws.objects('serres', 60) + wraps.objects('bandes_jambe', 60)


# =============================================================================
# Peinture
# =============================================================================

def main():
    corps, info = build_body()
    corps += bag_objects
    bras, sleeve = build_arm()
    jambe = build_leg()
    hd, robe, inv = info['hd'], info['robe'], info['inv']
    zero = lambda t: np.zeros(len(t), F)

    def loques(t):
        c, h = C.cloth(t, (20, 18, 20), (60, 53, 54), 2, nap=1.4, fold=1.25, worn=(1.45, 14), dust=(70, 62, 56), hem=(0.04, 0.36), mud=(46, 38, 32), patchy=0.45)
        a, r, R = robe.polar(t.P)
        y, s = t.P[:, 1], robe.behind(t.P)
        inner = L.step(R - 0.010, R - 0.015, r) * L.step(0.40, 0.34, y)
        c = L.mix(c, (58, 20, 20), inner * 0.85)
        # rapiéçages cousus
        x, v, k = C.scatter(s, y, 5.2, 7, 0.5)
        patch = np.maximum(np.abs(x) / (0.045 + 0.02 * k), np.abs(v) / (0.060 - 0.02 * k))
        on = (k > 0.62) * L.step(1.0, 0.97, patch) * (y < 0.95) * (y > 0.22) * (1 - inner)
        weave = L.pmap(lambda p: L.gnoise(p, 9), np.stack([s * 260, y * 260, s * 0], 1).astype(F))
        tint = L.mix((52, 34, 36), (76, 66, 50), (k * 7.7) % 1)
        c = L.mix(c, tint * (1 + 0.22 * weave)[:, None], on * 0.9)
        run = np.where(np.abs(x) / (0.045 + 0.02 * k) > np.abs(v) / (0.060 - 0.02 * k), v, x)
        seam = (k > 0.62) * L.step(0.045, 0.0, np.abs(patch - 0.93)) * (np.sin(run * 420) > -0.1) * (y < 0.95) * (y > 0.22) * (1 - inner)
        c = L.mix(c, (150, 132, 96), seam * 0.8)
        h = h + 0.0012 * on + 0.0008 * seam
        # signes tracés à la cendre au bas de la robe
        return c, h

    def os_masque(t):
        c, h = M.ossuary(t, (138, 122, 94), (222, 210, 182), 4, crack=1.0)
        q = inv(t.P)
        x, y, z = q[:, 0], q[:, 1], q[:, 2]
        beak = L.step(-0.150, -0.215, z)
        n = L.pmap(lambda p: L.fbm(p, np.array([30, 30, 12], F), 4, 8), t.P)
        c = L.mix(c, L.mix((46, 40, 36), (92, 80, 66), np.clip(0.5 + 0.8 * n, 0, 1)), beak * L.step(-0.60, 0.20, n + 0.9 * beak - 0.45) * 0.88)
        stripe = L.pmap(lambda p: L.gnoise(p, 9), np.stack([x * 260, y * 160, z * 18], 1).astype(F))
        c = c * (1 + 0.10 * stripe * beak)[:, None]
        # ocre : trois traits partent de chaque orbite, un losange au front
        ink = np.zeros(len(t), F)
        ax = np.abs(x)
        for k in range(3):
            ink = np.maximum(ink, C.line_mask(ax, y, [[(0.074 + 0.010 * k, 0.050 + 0.014 * k), (0.060 + 0.004 * k, 0.086 + 0.012 * k), (0.030 + 0.004 * k, 0.110 + 0.012 * k)]], 0.0075))
        ink = np.maximum(ink, L.step(0.0046, 0.0026, np.abs(ax * 1.35 + np.abs(y - 0.112) - 0.024)) * (z < 0.0))
        dry = L.step(-0.35, 0.10, L.pmap(lambda p: L.fbm(p, 48, 3, 10), t.P))
        c = L.mix(c, (128, 40, 26), ink * dry * (z < 0.05) * 0.92)
        # suie des orbites, lueur verte qui baigne l'os
        d = np.linalg.norm(np.stack([(ax - 0.050) / 0.034, (y - 0.012) / 0.031, (z + 0.115) / 0.060], 1), axis=1)
        c = c * (1 - 0.62 * L.step(1.50, 0.92, d))[:, None]
        c = L.mix(c, (92, 190, 104), L.step(1.25, 0.70, d) * 0.45)
        return c, h

    def local(p):
        q = (p - hd.o.astype(F)) @ hd.R.astype(F) / F(hd.s)
        return q[:, 0], q[:, 1], -q[:, 2]

    def tete(t):
        c, h = A.hide(t, (104, 100, 98), (172, 164, 154), (168, 122, 112), (108, 112, 128), blotch=0.45, scale=2.4, pore=0.7, dirt=(0.58, 0.52, 0.54))
        x, y, f = local(t.P)
        lip = np.linalg.norm(np.stack([x / 0.070, (y + 0.178) / 0.024, (f - 0.225) / 0.05], 1), axis=1)
        c = L.mix(c, (92, 62, 70), L.step(1.1, 0.7, lip) * 0.70)
        for k in (-1, 1):
            c = A.tone(c, t, hd.at(k * 0.080, -0.002, 0.190), np.array((0.100, 0.092, 0.11)) * hd.s, (24, 22, 26), 1.0, 0.35)
        war = np.maximum(C.line_mask(np.abs(x), y, [[(0.0, -0.225), (0.0, -0.300)], [(0.030, -0.225), (0.026, -0.290)]], 0.010), 0)
        c = L.mix(c, (34, 32, 38), war * (f > 0.1) * 0.7)
        return A.veins(t, c, h, 6, 3.4, 0.6, height=0.0005)

    def main_(t):
        c, h = A.hide(t, (74, 72, 78), (142, 136, 134), (140, 104, 100), (84, 90, 108), blotch=0.5, scale=2.4, pore=0.5, seed=3)
        c, h = A.veins(t, c, h, 6, 3.0, 0.9, height=0.0007)
        d = np.linalg.norm(t.P - sleeve['orb'].astype(F), axis=1)
        c = L.mix(c, (34, 32, 38), L.step(-0.80, -0.90, t.P[:, 1]) * 0.75)
        return L.mix(c, np.asarray(WISP, F) * 0.75, L.step(0.076, 0.060, d) * 0.40), h

    def manche(t):
        c, h = C.cloth(t, (20, 18, 20), (58, 51, 52), 15, nap=1.4, fold=1.2, worn=(1.45, 14), dust=(70, 62, 56), patchy=0.4)
        a, r, R = sleeve['sheath'].polar(t.P)
        c = L.mix(c, (58, 20, 20), L.step(R - 0.004, R - 0.007, r) * (t.P[:, 1] < -0.05) * 0.8)
        return c, h

    def corbeau(t):
        """Plumage du corbeau : petites plumes en écailles, reflets."""
        d1, d2, k = L.pmap(lambda p: L.cells(p, np.array([90, 70, 60], F), 4), t.P)
        c = L.mix((10, 11, 15), (40, 46, 58), np.clip(0.9 - d1 * 1.2 + 0.2 * k, 0, 1))
        n = L.pmap(lambda p: L.fbm(p, 16, 3, 5), t.P)
        c = L.mix(c, (26, 78, 88), L.step(-0.1, 0.5, n) * 0.40)
        c = L.mix(c, (60, 44, 96), L.step(0.1, 0.6, -n) * 0.35)
        c = c * (0.55 + 0.45 * L.step(0.0, 0.18, d2 - d1))[:, None]
        return c, 0.0008 * (0.5 - d1)

    def pied(t):
        d1, d2, k = L.pmap(lambda p: L.cells(p, 62, 14), t.P)
        c = L.mix((34, 32, 34), (98, 90, 82), np.clip(0.35 + 0.7 * k + 0.25 * t.U, 0, 1))
        edge = L.step(0.16, 0.02, d2 - d1)
        c = c * (1 - 0.55 * edge)[:, None]
        c = L.mix(c, (34, 28, 24), L.step(-0.60, -0.70, t.P[:, 1]) * 0.35)
        return c, -0.0010 * edge

    recipes = {
        'laine_loques': loques, 'laine_manche': manche, 'os_masque': os_masque, 'derme_tete': tete, 'derme_main': main_, 'corbeau': corbeau, 'serre_pied': pied, 'lueur_oeil': green_eye,
        'metal_bronze': lambda t: C.brass(t, (74, 46, 26), (186, 128, 74), 3, green=0.65, bright=(232, 184, 122)),
        'metal_fer': lambda t: M.iron(t, (40, 40, 44), (96, 96, 102), amount=0.55, seed=5),
        'os_cotes': lambda t: M.ossuary(t, (130, 114, 86), (214, 200, 168), 6, crack=0.8),
        'galet': lambda t: M.rock(t, (74, 78, 84), (150, 152, 150), seed=4, speck=0.4, cell=26),
        'verre_fiole': lambda t: (L.mix((58, 30, 24), (150, 74, 40), np.clip(0.45 + 0.6 * t.U + 0.5 * L.pmap(lambda p: L.fbm(p, 40, 2, 4), t.P), 0, 1)), zero(t)),
        'lueur_fiole': lambda t: (L.mix((36, 120, 62), (170, 255, 150), np.clip(0.4 + 0.9 * L.pmap(lambda p: L.fbm(p, 46, 3, 4), t.P), 0, 1)), zero(t)),
        'liege': lambda t: M.timber(t, (94, 66, 42), (168, 126, 84), 3),
        'serre': lambda t: (L.mix((26, 26, 30), (78, 76, 78), np.clip(0.4 + 0.6 * t.U, 0, 1)), zero(t)),
        'creux': lambda t: (np.tile(np.array([[22, 26, 22]], F), (len(t), 1)), zero(t)),
    }
    swatches = {
        'plume': T.Swatch(plume_tile((10, 11, 14), (44, 47, 56), (28, 74, 82), (54, 42, 78), (112, 104, 94), 5), 0.26, 0.085, 1.5, unit=True),
        'barbe': T.Swatch(C.hair_tile((52, 50, 54), (104, 102, 106), (176, 176, 176), 5, 15), 0.22, 0.06, 1.2, unit=True),
        'bois_mort': T.Swatch(lambda t: M.bark(t, (58, 52, 48), (142, 132, 118), (26, 22, 20), 7, across=150, along_=16, deep=0.6, lichen=(136, 146, 120)), 0.60, 0.150, 1.0, wrap=True, lie='across'),
        'corde': T.Swatch(lambda t: M.cord(t, (88, 70, 46), (170, 142, 98), K.CORD, seed=4), 0.30, math.tau * K.CORD, 1.0, wrap=True),
        'cuir_tablier': T.Swatch(apron, 0.58, 0.260, 1.35, v0=-0.130),
        'bandelette': T.Swatch(bandage, 0.24, 0.040, 1.2, v0=-0.020, wrap=True, lie='across'),
        'griffe': T.Swatch(lambda t: M.horn(t, (18, 17, 20), (74, 70, 72), 6, dirt=(30, 26, 24)), 0.060, 0.050, 1.1, v0=-0.025),
        'herbe': T.Swatch(lambda t: (L.mix((74, 72, 38), (158, 146, 84), np.clip(0.3 + 0.8 * t.G + 0.5 * L.fbm(t.P, 60, 2, 4), 0, 1)), np.zeros(len(t), F)), 0.24, 0.030, 0.8, wrap=True),
        'lueur_follet': T.Swatch(M.lamp_tile((26, 60, 36), (110, 210, 120), (226, 255, 196), 6, 3), 0.09, 0.22, 1.1, unit=True),
        'lueur_follet_point': T.Swatch(lambda u, v: np.tile(np.array([[96, 240, 120]], F), (len(u), 1)), 0.02, 0.02, 0.5, unit=True),
        'lueur_follet_trait': T.Swatch(lambda u, v: L.mix((24, 120, 62), (120, 250, 132), np.sin(np.clip(v, 0, 1) * math.pi) ** 1.5), 0.20, 0.03, 0.8, unit=True),
        'lueur_ambre': T.Swatch(lambda u, v: L.mix((255, 190, 70), (20, 12, 8), L.step(0.24, 0.10, v)), 0.016, 0.03, 0.8, unit=True),
    }
    face_at = hd.at(0, -0.05, 0.2)

    def regions(ob, p):
        if ob.name == 'laine_loques':
            return np.where(p[:, 2] > 0.03, 1, 0)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'tete':
            return np.where(np.linalg.norm(p - face_at, axis=1) < 0.14, 2.4, 0.8)
        for start, value in (('oeil', 4.0), ('os_masque', 2.3), ('main', 1.5), ('corbeau', 1.6), ('laine_loques', 0.74), ('laine_manche', 0.7), ('serre_jambe', 1.0), ('os', 1.0), ('atours', 1.0), ('lueurs', 1.0), ('cordes', 0.8)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'sorcier_corps': corps, 'sorcier_bras': bras, 'sorcier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


def apron(t):
    """Tablier de cuir roux, cousu, corbeau peint à la chaux, traces de mains et de cendre."""
    c, h = M.leather(t, (52, 34, 24), (112, 76, 50), 0.240, stitch=0.022, seed=12)
    x, y = t.V, 0.230 - t.S
    lines = C.line_mask(x / 0.098, y / 0.098, SIGN, 0.085)
    moon = L.step(0.0044, 0.0024, np.abs(np.hypot(x, y) - 0.112))
    dots = np.zeros(len(t), F)
    for k in range(12):
        a = math.tau * k / 12
        dots = np.maximum(dots, L.step(0.0052, 0.0034, np.hypot(x - 0.112 * 0.86 * math.cos(a) * 1.2, y - 0.112 * 0.86 * math.sin(a) * 1.2)))
    ink = np.maximum(np.maximum(lines, moon), dots * (np.abs(x) < 0.112))
    band = t.S - 0.430
    z = np.abs(((t.V / 0.030) % 1) - 0.5) * 0.030
    ink = np.maximum(ink, L.step(0.0034, 0.0018, np.abs(band - z)))
    ink = np.maximum(ink, L.step(0.0030, 0.0016, np.abs(np.abs(band - 0.008) - 0.022)))
    dry = L.step(-0.45, 0.05, L.pmap(lambda p: L.fbm(p, 44, 3, 13), t.P))
    c = L.mix(c, (206, 198, 176), ink * dry * 0.88)
    return L.mix(c, (52, 44, 38), L.step(0.40, 0.58, t.S + 0.05 * L.fbm(t.P, 14, 3, 14)) * 0.45), h + 0.0005 * ink * dry


def bandage(t):
    """Bandelettes de lin sale, bords effilochés."""
    n = L.pmap(lambda p: L.fbm(p, 26, 3, 5), t.P)
    warp = L.gnoise(np.stack([t.S * 60, t.V * 700, t.S * 0], 1).astype(F), 6) + L.gnoise(np.stack([t.S * 700, t.V * 60, t.S * 0], 1).astype(F), 7)
    c = L.mix((96, 82, 62), (170, 156, 126), np.clip(0.5 + 0.8 * n, 0, 1)) * (1 + 0.14 * warp)[:, None]
    edge = L.step(0.0100, 0.0150, np.abs(t.V) + 0.002 * L.gnoise(np.stack([t.S * 300, t.S * 0, t.S * 0], 1).astype(F), 8))
    return L.mix(c, (58, 46, 34), edge * 0.7), 0.0003 * warp


def green_eye(t):
    """Œil qui luit vert au fond du masque, pupille étroite."""
    a, th = t.S, t.V * math.tau
    x, y = a * np.cos(th), a * np.sin(th)
    fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
    c = L.mix((40, 96, 52), (14, 30, 20), L.step(0.36, 0.80, a))
    c = L.mix(c, L.mix((150, 255, 120), (34, 168, 70), L.step(0.04, 0.38, a + 0.06 * fib)), L.step(0.44, 0.40, a))
    return L.mix(c, (6, 20, 10), L.step(1.0, 0.8, np.hypot(x / 0.055, y / 0.150))), np.zeros(len(t), F)


if __name__ == '__main__':
    main()
