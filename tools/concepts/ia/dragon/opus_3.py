"""Dragon de brume n° 3 d'Opus : le Dormeur sous la colline.

Il a dormi si longtemps que la colline a poussé sur lui : peau de roche craquelée et couverte de
lichens, dos d'herbe et de bruyère où tiennent encore un cercle de pierres levées et trois pins tordus,
racines pendues aux flancs, cornes de chêne pétrifié et voiles nervurées comme des feuilles mortes.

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

import ecailles as D
import coulee as G
import forme
import opus_lib as L
import opus_peinture as T

F = np.float32
S = D.S
STEP = 1.45 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=24)

ROCK = dict(dark=(34, 35, 34), mid=(84, 86, 81), light=(134, 134, 124), back=(52, 54, 46), belly=(118, 110, 94), belly_dark=(52, 48, 42), skin=(38, 37, 34))
BLOCKS = dict(tete=(13.0, 5, (1.0, 1.5, 0.8)), machoire=(14.0, 21, (1.0, 1.6, 0.8)), corps=(5.6, 3, (1.0, 1.9, 0.9)), cou=(8.0, 11, (1.0, 1.3, 1.0)), queue=(8.0, 12, (1.0, 1.3, 1.0)), bout=(6.5, 14, (1.0, 1.4, 1.0)), bras=(8.5, 31, (0.8, 1.4, 1.2)), paume=(14.0, 33, (1.0, 1.0, 1.0)), cuisse=(7.5, 41, (1.2, 0.9, 1.2)), jarret=(10.5, 43, (1.2, 0.9, 1.2)))      # blocs de roche : finesse, tirage, aplatis
MOSS = ((28, 34, 20), (62, 74, 38), (108, 116, 62))                          # fond, touffe, pointe
TURF = ((34, 42, 24), (72, 84, 44), (128, 130, 80))
EARTH = ((38, 28, 20), (92, 70, 48))
AMBER = ((52, 22, 6), (176, 84, 14), (246, 166, 48), (255, 236, 176))        # fond, corps, vif, cœur
EYE, GAZE = np.array([0.338, 0.118, 0.630]), np.array([0.78, 0.04, 0.62])
LIP = [(0.346, -0.070, 0.20), (0.342, -0.160, 0.40), (0.312, -0.206, 0.60), (0.280, -0.180, 0.82), (0.262, -0.224, 1.02), (0.246, -0.214, 1.20), (0.200, -0.170, 1.38), (0.100, -0.182, 1.520), (0, -0.196, 1.545)]
MENHIRS = ((0.10, 1.28, 0.92, 0.15), (-0.40, 0.62, 0.74, -0.35), (0.44, 0.18, 0.80, 0.30), (-0.30, -0.38, 0.98, -0.12), (0.20, -1.12, 0.62, 0.20))      # x, devant, hauteur, penchant
PINES = ((-0.16, 1.62, 0.92, -0.2), (0.34, 0.82, 1.25, 0.22), (-0.34, -1.30, 0.86, -0.25), (0.06, -0.62, 1.10, 0.10))


def lip_at(q):
    P = L.spline(np.array(LIP), 60)
    return np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])


def blocks(p, name):
    """Blocs de roche d'une pièce : distance au joint, tirage du bloc."""
    freq, seed, flat = BLOCKS[name]
    w = p * np.array(flat, F) + 0.10 / freq * np.stack([L.gnoise(p * F(freq * 1.7), seed + k) for k in range(3)], 1) + 0.03 / freq * np.stack([L.gnoise(p * F(freq * 7), seed + 5 + k) for k in range(3)], 1)
    d1, d2, ident = L.cells(w.astype(F), freq, seed)
    return d2 - d1, ident


def crags(f, name, high, keep=None):
    """Taille la peau en blocs : plaques bombées, fentes creuses. high en mètres du jeu."""
    def fn(p, n):
        e, ident = blocks(p, name)
        out = high * S * (0.80 * L.step(0.01, 0.16, e) + 0.55 * (ident - 0.5) - 0.62)
        return out if keep is None else out * keep(p)
    f.push(fn)


def build_head(bag, glow):
    print('tête', flush=True)
    f, h = D.block((-0.72, 0.72), (-0.50, 0.66), (-0.54, 1.72), 0.0140 * STEP)
    h.ell((0, 0.050, 0.18), (0.400, 0.300, 0.46), 0.06)
    h.ell((0, 0.000, -0.14), (0.370, 0.340, 0.30), 0.08)
    h.path([(0, 0.030, 0.45), (0, -0.005, 0.85), (0, -0.015, 1.20), (0, -0.020, 1.36)], [0.335, 0.285, 0.250, 0.205], 0.07, 26, flat=((0, 1, 0), 0.76))
    h.path([(0, 0.260, 0.56), (0, 0.200, 0.86), (0, 0.176, 1.12), (0, 0.190, 1.34)], [0.100, 0.076, 0.066, 0.070], 0.05, 26)
    for q, w, y in ((0.62, 0.115, 0.285), (0.80, 0.100, 0.245), (0.97, 0.094, 0.222), (1.13, 0.088, 0.212), (1.28, 0.078, 0.214)):                    # dalles du chanfrein
        h.box((0, y, q), (w, 0.034, 0.076), 0.020, 0.012, (0.24, 0.10 * math.sin(q * 19), 0.12 * math.sin(q * 31)))
    h.box((0.112, 0.092, 1.400), (0.082, 0.050, 0.115), 0.050, 0.030, (0.20, 0.35, -0.30), both=True)
    h.path([(0.322, -0.070, 0.42), (0.300, -0.096, 0.62), (0.258, -0.110, 0.84), (0.222, -0.120, 1.06), (0.176, -0.100, 1.28)], [0.056, 0.072, 0.072, 0.068, 0.062], 0.05, 30, both=True)
    h.path(LIP, [0.042, 0.058, 0.060, 0.054, 0.056, 0.052, 0.046, 0.050, 0.052], 0.045, 60, both=True)
    h.path([(0.150, 0.300, 0.94), (0.260, 0.318, 0.80), (0.372, 0.302, 0.56), (0.420, 0.260, 0.26), (0.390, 0.200, 0.0)], [0.054, 0.092, 0.106, 0.090, 0.050], 0.030, 36, both=True)       # surplomb des arcades
    h.ell((0.360, -0.050, 0.34), (0.120, 0.150, 0.200), 0.05, both=True)
    h.ell((0.352, -0.120, 0.08), (0.120, 0.200, 0.200), 0.06, both=True)
    h.path([(0.300, 0.004, 0.700), (0.372, -0.024, 0.540), (0.414, 0.040, 0.300)], [0.034, 0.064, 0.044], 0.035, 22, both=True)
    crags(f, 'tete', 0.036, keep=lambda p: 1 - 0.65 * L.step(0.020, 0.0, np.abs(p[:, 1] + 0.045)) * (p[:, 2] < -0.05))
    for s in (-1, 1):
        h.ell(EYE * (s, 1, 1) + (s * 0.034, 0.0, 0.014), (0.090, 0.062, 0.100), 0.04, None, 'cut')
        D.eye_socket(f, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.062, slant=0.26, tall=0.56, lid=0.024, hood=0.16)
    h.ell((0, -0.300, 0.84), (0.212, 0.170, 0.78), 0.020, None, 'cut')
    h.path([(0.076, 0.070, 1.560), (0.130, 0.098, 1.500), (0.186, 0.092, 1.420), (0.206, 0.066, 1.350)], [0.016, 0.034, 0.030, 0.014], 0.010, 18, 'cut', both=True)              # naseaux en fente
    for k in range(5):
        q = 1.28 - 0.125 * k
        h.stroke([(0.150 + 0.014 * k, 0.070, q + 0.060), (0.206 + 0.016 * k, 0.0, q), (0.236 + 0.016 * k, -0.090, q + 0.020)], 0.026, 0.020, 0.006, both=True)
    h.stroke([(0.420, -0.030, 0.200), (0.452, -0.140, 0.120), (0.420, -0.260, 0.080)], 0.026, 0.020, 0.005, both=True)
    cracks = [f.line(D.rig(p), 26) for p in ([(0.02, 0.34, 0.50), (0.10, 0.32, 0.34), (0.06, 0.36, 0.16), (0.16, 0.34, -0.04)], [(-0.30, 0.18, 0.80), (-0.26, 0.05, 0.92), (-0.28, -0.05, 0.86), (-0.27, -0.15, 0.96)], [(0.36, 0.0, 0.42), (0.40, -0.08, 0.30), (0.42, -0.10, 0.16)])]
    for q in cracks:
        f.stroke(q, 0.0050, 0.0080, 0.0, 0.5, 0, 0.004)
    g = random.Random(4)
    for s in (-1, 1):
        m = np.array([s, 1, 1])
        big = [(0.300, 0.230, -0.02), (0.560, 0.320, -0.16), (0.860, 0.350, -0.06), (1.060, 0.440, 0.26), (1.090, 0.620, 0.62), (0.990, 0.800, 0.88)]                                    # cornes de chêne, vers l'avant
        D.horn(bag, [np.array(p) * m for p in big], [0.185, 0.165, 0.140, 0.108, 0.066, 0.010], 0, 10, 20, 0.92, (0, 1, 0), mat='ecorce', twist=1.4)
        P = L.spline(np.array(big), 60)
        for at, way, ln, r in ((0.30, (0.50, 0.80, -0.70), 0.42, 0.070), (0.46, (0.90, -0.10, -0.50), 0.26, 0.054), (0.62, (0.80, 0.55, 0.10), 0.34, 0.050)):                                 # départs de branches cassées
            p, d = P[int(at * 59)], L.unit(np.array(way))
            D.horn(bag, [np.array(q) * m for q in (p, p + d * ln * 0.55 + (0, 0.03, 0), p + d * ln)], [r, r * 0.76, r * 0.44], 1, 7, 5, 0.95, (0, 0, 1), mat='ecorce')
        for pts, r in (([(0.360, -0.090, 0.02), (0.520, -0.120, -0.16), (0.600, -0.190, -0.40)], [0.080, 0.062, 0.006]), ([(0.340, -0.230, 0.06), (0.460, -0.330, -0.08), (0.520, -0.440, -0.26)], [0.062, 0.046, 0.005]), ([(0.250, 0.350, 0.70), (0.300, 0.450, 0.60), (0.320, 0.510, 0.46)], [0.054, 0.040, 0.005]), ([(0.390, 0.310, 0.42), (0.460, 0.420, 0.30), (0.490, 0.480, 0.14)], [0.060, 0.044, 0.005])):
            D.horn(bag, [np.array(q) * m for q in pts], r, 2, 7, 7, 0.9, (0, 1, 0), mat='ecorce')
    for q, ln, r in ((0.42, 0.090, 0.032), (0.50, 0.130, 0.040), (0.59, 0.230, 0.056), (0.69, 0.110, 0.038), (0.78, 0.160, 0.044), (0.88, 0.120, 0.040), (0.98, 0.210, 0.054), (1.08, 0.100, 0.036), (1.17, 0.140, 0.040)):
        x, y, z = lip_at(q)
        for s in (-1, 1):
            if s > 0 and q in (0.78, 1.17):                                                                                                                                           # dents perdues
                continue
            cut = 0.55 if (s < 0 and q == 0.98) else 1.0
            D.tooth(bag, (s * x * 0.92, y - 0.010, z), (s * (x * 0.96 + 0.010), y - 0.034 - ln * cut, z - 0.02), r, sides=6)
    for s in (-1, 1):
        D.eyeball(glow, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.062)
        for x, y, q, ln, many in ((0.424, 0.250, 0.30, 0.30, 3), (0.418, 0.205, 0.12, 0.42, 4), (0.392, -0.200, 0.16, 0.52, 5), (0.360, -0.260, -0.02, 0.60, 5)):                    # usnée pendue aux arcades et aux joues
            usnea(bag, (s * x, y, q), (s * 0.12, -1.0, -0.14), ln, g, many, 0.045, (s * 0.8, 0, 0.6))
    gorge = L.Field(L.ticks(-0.24 * S, 0.24 * S, 0.02 * S), L.ticks(-0.36 * S, 0.02 * S, 0.02 * S), L.ticks(-0.50 * S, 0.10 * S, 0.02 * S))
    gorge.ell(D.rig([(0, -0.160, 0.20)])[0], np.array([0.170, 0.100, 0.24]) * S, 0.002)
    moss_tufts(bag, f, [(g.uniform(-0.20, 0.20), 0.36, g.uniform(-0.30, 0.52)) for _ in range(9)], g, 0.10, 3)
    head = f.object('tete', 'ecaille_tete', 6200, lambda p: np.where(p[:, 2] < -0.20 * S, 0.7, 1.4) * (1 + 2.0 * (np.linalg.norm((np.abs(p) - D.rig([(0.145, 0.085, -1.46)])[0]) * np.array([1.0, 1.0, 1.0]), axis=1) < 0.12 * S)))
    return [head, gorge.object('gorge', 'lueur_gorge', 160)]


def blade(bag, mat, p, n, ln, r, g, kind=0):
    """Brin d'herbe plié, deux faces ; p, n en unités du modèle."""
    a = g.uniform(0, math.tau)
    side = L.unit(np.cross(n, (math.cos(a), 0.2, math.sin(a))))
    lean = L.unit(np.cross(side, n)) * g.uniform(0.15, 0.7)
    tip = p + (n + lean) * ln
    mid = p + (n * 0.62 + lean * 0.30) * ln
    pts = np.array([p - side * r, p + side * r, mid + side * r * 0.62, mid - side * r * 0.62, tip])
    at = T.VARIANT * kind
    uv = [(at + 0.0, 0.0), (at + 0.0, 1.0), (at + 0.6, 0.8), (at + 0.6, 0.2), (at + 0.98, 0.5)]
    for faces in (((0, 1, 2, 3), (3, 2, 4)), ((3, 2, 1, 0), (4, 2, 3))):
        bag.add(mat, pts, faces, [uv[i] for q in faces for i in q])


def moss_tufts(bag, f, spots, g, ln, many=4, kind=0, r=0.020):
    P = f.settle(D.rig(spots), -0.01 * S, 20).astype(float)
    N = f.normal(P, 0.02).astype(float)
    for p, n in zip(P, N):
        n = L.unit(n + (0, 0.7, 0))
        for _ in range(many):
            blade(bag, 'herbe', p + np.array([g.uniform(-1, 1), 0, g.uniform(-1, 1)]) * 0.045 * S, n, ln * S * g.uniform(0.6, 1.35), r * S, g, kind if g.random() < 0.8 else 1)


def outward(rows):
    """Anneaux tournés pour que la peau regarde dehors."""
    n = np.cross(rows[0][1] - rows[0][0], rows[1][1] - rows[0][1])
    return rows if n @ (rows[0][0] - rows[0].mean(0)) > 0 else rows[:, ::-1]


def usnea(bag, foot, way, ln, g, many=4, spread=0.05, face=(1, 0, 0.4)):
    """Touffe d'usnée : mèches étroites qui pendent d'un même point, de longueurs inégales."""
    for k in range(many):
        p = np.asarray(foot, float) + np.array([g.uniform(-1, 1), g.uniform(-0.2, 0.2), g.uniform(-1, 1)]) * spread
        d = np.asarray(way, float) + np.array([g.uniform(-0.16, 0.16), 0, g.uniform(-0.16, 0.16)])
        D.veil(bag, 'usnee', p, d, ln * g.uniform(0.45, 1.10), 0.050 + 0.035 * g.random(), face, (g.uniform(-0.10, 0.10), 0, -0.08), 0.05, g.uniform(0, 6), 3, 1, 0.0, k % 2, ((0, 0.55), (0.30, 1.0), (0.70, 0.62), (1, 0.05)))


def menhir(bag, f, x, q, high, lean, g, word):
    """Pierre levée, ses runes tournées vers le flanc."""
    out = 1 if x > 0 else -1
    foot = np.array([x, D.crest(f, x, q) - 0.10, q])
    d = L.unit(np.array([lean, 1.0, g.uniform(-0.12, 0.12)]))
    face = np.array([out, 0.0, g.uniform(0.75, 1.25)])
    face = L.unit(face - d * (face @ d))
    right = -np.cross(d, face)                                                                        # repère (x, y, devant) : main gauche
    sides, rows = 9, 7
    a = np.arange(sides) / sides * math.tau
    at = lambda t: 0.200 * high * (1 - 0.30 * t)
    P = []
    rough = [g.uniform(-1, 1) for _ in range(sides * rows)]
    for i in range(rows):
        t = i / (rows - 1)
        w = at(t) * math.sqrt(max(1 - t ** 7, 0.05))
        P.append([foot + d * high * (t + 0.05 * rough[k] * (t > 0.6)) + (right * math.copysign(abs(math.cos(a[k])) ** 0.6, math.cos(a[k])) + face * math.copysign(abs(math.sin(a[k])) ** 0.6, math.sin(a[k])) * 0.52) * w * (1 + 0.10 * rough[i * sides + k]) for k in range(sides)])
    top = np.array(P[-1])
    P.append(list(top.mean(0) + d * 0.02 + 1e-4 * (top - top.mean(0))))
    P = np.array(P)
    bag.grid('pierre', outward(D.rig(P.reshape(-1, 3)).reshape(P.shape)), np.append(np.linspace(0, 0.98, rows), 1.0), np.linspace(0, 1, sides + 1), closed=True)
    for i, name in enumerate(word):                                                                    # traits de lumière, un peu au-dessus de la pierre
        t = 0.78 - 0.235 * i
        base = foot + d * high * t + face * at(t) * 0.52 * 1.13
        size = 0.205 * high
        for stroke in G.RUNES[name]:
            pts = [base + right * u * size + d * v * size for u, v in stroke]
            for p0, p1 in zip(pts, pts[1:]):
                e = L.unit(np.cross(p1 - p0, face)) * size * 0.13
                quad = D.rig([p0 - e, p0 + e, p1 + e, p1 - e])
                n = np.cross(quad[1] - quad[0], quad[2] - quad[0]) @ D.rig([face])[0]
                uv = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
                bag.add('lueur_rune', quad, [(0, 1, 2, 3) if n > 0 else (3, 2, 1, 0)], uv if n > 0 else uv[::-1])


def pine(bag, f, x, q, high, lean, g):
    """Pin tordu par le vent : tronc penché, jupes de rameaux qui retombent, peignées vers l'arrière."""
    foot = np.array([x, D.crest(f, x, q) - 0.06, q])
    line = [foot, foot + np.array([lean * 0.20, 0.32, 0.03]) * high, foot + np.array([lean * 0.62, 0.68, -0.05]) * high, foot + np.array([lean * 0.80, 1.02, -0.17]) * high]
    D.horn(bag, line, [0.058 * high, 0.046 * high, 0.028 * high, 0.004], 1, 5, 6, mat='ecorce')
    P = L.spline(np.array(line), 40)
    tiers, points = 6, 6
    for i in range(tiers):
        k = i / (tiers - 1)
        c = P[int((0.30 + 0.62 * k) * 39)]
        reach = high * (0.40 - 0.31 * k ** 0.85) * g.uniform(0.9, 1.12)
        turn = g.uniform(0, math.tau)
        rim, inner = [], []
        for j in range(points * 2):
            a = turn + math.tau * j / (points * 2) + g.uniform(-0.12, 0.12)
            r = reach * (g.uniform(0.86, 1.16) if j % 2 == 0 else g.uniform(0.46, 0.60)) * (1 + 0.34 * math.cos(a + math.pi / 2))      # plus long derrière (q négatif)
            rim.append(c + np.array([math.cos(a) * r, -(0.36 if j % 2 == 0 else 0.20) * r - 0.02 * high, math.sin(a) * r]))
        top = c + np.array([0, 0.105 * high * (1 - 0.3 * k), 0])
        under = c - np.array([0, 0.03 * high, 0])
        ring = D.rig(rim)
        for tip, flip, at in ((D.rig([top])[0], False, 0.0), (D.rig([under])[0], True, T.VARIANT)):
            for j in range(points * 2):
                a, b = ring[j], ring[(j + 1) % (points * 2)]
                pts, uv = np.array([tip, a, b]), [(at + 0.02, 0.5), (at + (0.98 if j % 2 == 0 else 0.62), 0.5 if j % 2 == 0 else 0.0), (at + (0.62 if j % 2 == 0 else 0.98), 1.0 if j % 2 == 0 else 0.5)]
                up = np.cross(a - tip, b - tip)[1] > 0
                face = (0, 1, 2) if up != flip else (2, 1, 0)
                bag.add('rameau', pts, [face], [uv[n] for n in face])


def mushrooms(bag, f, spots, g):
    """Petits champignons de lumière."""
    P = f.settle(D.rig(spots), 0.0, 20).astype(float)
    N = f.normal(P, 0.02).astype(float)
    for p, n in zip(P, N):
        d = L.unit(n + (0, 0.9, 0))
        ln, r = g.uniform(0.07, 0.13) * S, g.uniform(0.045, 0.080) * S
        a = np.arange(6) / 6 * math.tau
        u = L.unit(np.cross(d, (0.3, 0.1, 1.0)))
        v = np.cross(d, u)
        ring = lambda up, k: p + d * up + k * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)
        rows = np.array([ring(-0.01 * S, r * 0.20), ring(ln * 0.76, r * 0.16), ring(ln * 0.70, r), ring(ln * 1.12, r * 0.10)])
        bag.grid('lueur_champignon', outward(rows), np.array([0.0, 0.40, 0.50, 1.0]), np.linspace(0, 1, 7), closed=True)


def roots(bag, f, lines, g, r=0.040, n=9, sides=4, ends=(-0.07, -0.02)):
    """Racines couchées sur la peau ; lines : points (x, y, f) proches d'elle ; ends : enfoncement (m)
    aux deux bouts, pour qu'elles sortent de la terre et y rentrent."""
    for k, pts in enumerate(lines):
        t = np.linspace(0, 1, n)
        P = f.line(D.rig(pts), n, 0.0)
        N = f.normal(P.astype(F), 0.02).astype(float)
        rr = np.interp(t, (0, 0.15, 0.6, 1), (1.20, 1.0, 0.62, 0.16)) * r * S * g.uniform(0.75, 1.3) * (1 + 0.16 * np.sin(np.arange(n) * 2.3 + k))
        P = P + N * (np.interp(t, (0, 0.14, 0.88, 1), (ends[0], 0.010, 0.006, ends[1])) * S)[:, None]
        L.tube(bag, 'racine', P, rr, sides, unit=True)


def hill_edge(x, q):
    """Hauteur (m du jeu) jusqu'où descend le tapis d'herbe sur le dos."""
    return 2.62 + 0.10 * np.sin(q * 3.1 + 1.0) + 0.08 * np.sin(q * 7.3 + np.sign(x) * 2.0) - 0.36 * L.step(-0.9, -2.4, q)


def build_body(bag, glow, g):
    print('tronc', flush=True)
    f, h = D.trunk(0.0235 * STEP, ribs=0.0, bulk=1.12, lean=-0.35)
    h.path([(0, 2.86, 1.75), (0, 2.94, 1.10), (0, 2.97, 0.30), (0, 2.90, -0.50), (0, 2.70, -1.30), (0, 2.42, -2.20)], [0.30, 0.46, 0.56, 0.54, 0.42, 0.24], 0.16, 40, flat=((0, 1, 0), 0.70))          # la colline
    crags(f, 'corps', 0.085, keep=lambda p: L.step(3.05, 2.55, p[:, 1] / S) * L.step(2.75, 2.4, np.abs(p[:, 2]) / S) * (0.35 + 0.65 * L.step(0.10, 0.45, np.abs(p[:, 0]) / S)))
    f.push(lambda p, n: 0.020 * S * L.fbm(p, 34, 3, 8) + 0.055 * S * L.gnoise(p * F(12), 9) * L.step(2.7, 3.0, p[:, 1] / S))
    for word, (x, q, high, lean) in zip((('th', 'o'), ('k', 'a'), ('s', 'o', 'f'), ('d', 'r', 'e'), ('k', 'i')), MENHIRS):      # « þoka, sof, dreki » : brume, dors, dragon
        menhir(glow, f, x, q, high, lean, g, word)
    for x, q, high, lean in PINES:
        pine(bag, f, x, q, high, lean, g)
    spots = []
    while len(spots) < 50:                                                                             # touffes d'herbe sur la colline
        x, q = g.uniform(-0.78, 0.78), g.uniform(-2.2, 1.9)
        y = f.top(x * S, -q * S)
        if y is not None and y[1] / S > hill_edge(x, q) - 0.04:
            spots.append((x, y[1] / S, q))
    moss_tufts(bag, f, spots, g, 0.18, 4, 0, 0.018)
    lines = []
    for s in (-1, 1):
        for k in range(6):
            q = 1.30 - 0.58 * k + g.uniform(-0.16, 0.16)
            w = g.uniform(-0.16, 0.16)
            lines.append([(s * 0.52, 2.92, q), (s * 0.84, 2.58, q + w * 0.5), (s * 0.90, 2.20, q + w), (s * 0.70, 1.80 + 0.1 * (k % 2), q + w * 2.2)])
    roots(bag, f, lines, g, 0.044, 9, 5)
    for k, pts in enumerate(lines):                                                                    # radicelles
        if k % 2 == 0:
            p = np.array(pts[1])
            roots(bag, f, [[p, p + (0, -0.22, 0.18), p + (0, -0.50, 0.24)]], g, 0.026)
    glowing = [(s * x, y, q) for s in (-1, 1) for x, y, q in ((0.74, 2.80, 0.42), (0.78, 2.72, 0.30), (0.62, 2.66, -0.92), (0.66, 2.60, -1.06))] + [(0.24, 3.4, 1.04), (0.02, 3.4, 1.12), (0.52, 3.3, 0.00), (-0.36, 3.2, -0.56)]
    mushrooms(glow, f, glowing, g)
    trunk = f.object('tronc', 'ecaille_corps', 7400)
    L.cull(trunk, lambda p: (p[:, 2] < -2.40 * S) | (p[:, 2] > 2.80 * S))
    return [trunk]


SHARDS = ([(-0.52, -0.08), (-0.56, 0.30), (-0.44, 0.62), (-0.30, 0.98), (-0.10, 0.90), (0.02, 0.64), (0.26, 0.56), (0.44, 0.22), (0.50, -0.08)],
          [(-0.46, -0.08), (-0.50, 0.42), (-0.40, 0.80), (-0.16, 0.74), (-0.04, 1.0), (0.14, 0.72), (0.30, 0.40), (0.46, 0.26), (0.54, -0.08)])      # profils des dalles


def slab(bag, foot, high, wide, thick, lean, g, kind=0):
    """Dalle dressée sur l'échine : ardoise fendue, bord ébréché."""
    x, y, q = foot
    outline = SHARDS[kind % len(SHARDS)]
    pts = [(np.array([lean * v * high, y + v * high * g.uniform(0.94, 1.06), q + (u - 0.45 * max(v, 0)) * wide])) for u, v in outline]
    centre = np.mean(pts, 0)
    n = len(pts)
    A = [p + (0, 0, 0) for p in pts]
    rim = [np.array([x + p[0], p[1], p[2]]) for p in A]
    left = [np.array([x + thick * 0.5 + (p[0] - 0) * 0.8, centre[1] + (p[1] - centre[1]) * 0.80, centre[2] + (p[2] - centre[2]) * 0.80]) for p in A]
    right = [np.array([x - thick * 0.5 + (p[0] - 0) * 0.8, centre[1] + (p[1] - centre[1]) * 0.80, centre[2] + (p[2] - centre[2]) * 0.80]) for p in A]
    at = T.VARIANT * kind
    uv = lambda p: (at + float(np.clip((p[1] - y) / high * 0.92 + 0.06, 0, 1)), float(np.clip((p[2] - q) / wide + 0.75, 0, 1)))
    for face, sign in ((left, 1), (right, -1)):
        ring = [D.rig([p])[0] for p in rim] + [D.rig([p])[0] for p in face] + [D.rig([centre + (x + sign * thick * 0.55 - centre[0], 0, 0)])[0]]
        coords = [uv(p) for p in rim] + [uv(p) for p in face] + [uv(centre)]
        faces = []
        for k in range(n - 1):
            faces += [(k, k + 1, n + k + 1, n + k), (n + k, n + k + 1, 2 * n)]
        pts_ = np.array(ring)
        a, b, c = pts_[faces[1][0]], pts_[faces[1][1]], pts_[faces[1][2]]
        if np.cross(b - a, c - a)[0] * sign < 0:
            faces = [f_[::-1] for f_ in faces]
        bag.add('dalle', pts_, faces, [coords[i] for f_ in faces for i in f_])


def build_neck(bag, g):
    f, h = D.segment(0.0165 * STEP, D.NECK, (0.480, 0.4465), nape=0.13)
    crags(f, 'cou', 0.050, keep=lambda p: L.step(-0.30, -0.05, p[:, 1] / S))
    for x, q, high, wide, lean, kind in ((0.03, 0.22, 0.66, 0.60, 0.10, 0), (-0.05, 0.72, 0.42, 0.44, -0.22, 1)):
        slab(bag, (x, 0.46, q), high, wide, 0.14, lean, g, kind)
    moss_tufts(bag, f, [(g.uniform(-0.24, 0.24), 0.56, 0.06 + 0.9 * k / 7) for k in range(8)], g, 0.14, 3)
    roots(bag, f, [[(0.30, 0.42, -0.04), (0.42, 0.26, 0.30), (0.34, 0.36, 0.66), (0.28, 0.38, 1.02)], [(-0.24, 0.46, -0.04), (-0.32, 0.38, 0.34), (-0.44, 0.16, 0.70), (-0.23, 0.42, 1.02)], [(-0.36, 0.32, 0.30), (-0.46, 0.06, 0.40), (-0.42, -0.20, 0.56)]], g, 0.032, 8, 4, (0.0, 0.0))      # racines qui courent d'un tronçon à l'autre
    return [f.object('cou', 'ecaille_cou', 1900)]


def build_tail(bag, g):
    f, h = D.segment(0.0170 * STEP, D.TAIL, (0.440, 0.3696), way=-1, swell=0.0, nape=0.12)
    crags(f, 'queue', 0.046, keep=lambda p: L.step(-0.30, -0.05, p[:, 1] / S))
    for x, q, high, wide, lean, kind in ((-0.03, -0.26, 0.52, 0.56, -0.08, 0), (0.06, -0.80, 0.30, 0.40, 0.24, 1)):
        slab(bag, (x, 0.42, q), high, wide, 0.13, lean, g, kind)
    moss_tufts(bag, f, [(g.uniform(-0.2, 0.2), 0.5, -0.08 - 0.96 * k / 7) for k in range(8)], g, 0.14, 3)
    roots(bag, f, [[(0.24, 0.40, 0.04), (0.38, 0.20, -0.36), (0.30, 0.30, -0.74), (0.20, 0.34, -1.12)], [(-0.30, 0.34, 0.04), (-0.26, 0.36, -0.40), (-0.38, 0.12, -0.78), (-0.25, 0.28, -1.12)]], g, 0.030, 8, 4, (0.0, 0.0))
    return [f.object('queue', 'ecaille_queue', 1450)]


def shard(bag, foot, way, ln, r, g, sides=5):
    """Éclat de roche pointu, planté dans la masse."""
    p, d = np.asarray(foot, float), L.unit(np.asarray(way, float))
    u = L.unit(np.cross(d, (0.3, 1.0, 0.2)))
    v = np.cross(d, u)
    a = np.arange(sides) / sides * math.tau + g.uniform(0, 1)
    ring = lambda t, k, skew: p + d * ln * t + r * k * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v * 0.72) + skew * u * r
    rows = np.array([ring(0, 1.0, 0), ring(0.55, 0.80, 0.10), ring(1.0, 0.07, 0.45)])
    rows = D.rig(rows.reshape(-1, 3)).reshape(rows.shape)
    bag.grid('pierre', outward(rows), np.array([0.30, 0.62, 0.95]), np.linspace(0, 1, sides + 1), closed=True)


def build_tip(bag, g):
    """Bout de queue : un rocher moussu serré dans ses racines et hérissé d'éclats, comme une masse."""
    f, h = D.block((-0.80, 0.80), (-0.72, 0.76), (-1.90, 0.46), 0.0215 * STEP)
    h.path([(0, 0, 0), (0, 0, -0.40), (0, 0.02, -0.75)], [0.3696, 0.29, 0.24], 0.03, 20)
    h.box((0.02, 0.05, -1.18), (0.42, 0.36, 0.46), 0.14, 0.05, (0.25, 0.35, 0.20))
    h.box((0.16, 0.22, -1.02), (0.26, 0.24, 0.28), 0.10, 0.04, (0.5, -0.4, 0.3))
    h.box((-0.18, -0.10, -1.36), (0.28, 0.26, 0.26), 0.10, 0.04, (-0.3, 0.6, 0.5))
    crags(f, 'bout', 0.070)
    for (x, y, q), ln, r in (((0.75, 0.40, 0.10), 0.52, 0.17), ((-0.85, 0.25, 0.10), 0.50, 0.16), ((0.10, 1.0, 0.05), 0.46, 0.17), ((0.55, -0.70, -0.10), 0.44, 0.15), ((-0.60, -0.62, -0.20), 0.40, 0.14), ((0.05, 0.20, -1.0), 0.50, 0.18), ((-0.45, 0.70, -0.55), 0.36, 0.13), ((0.62, 0.10, -0.75), 0.40, 0.14)):
        d = L.unit(np.array([x, y, q]))
        shard(bag, np.array([0.0, 0.05, -1.18]) + d * 0.36, d, ln, r, g)
    lines = []
    for k in range(6):
        a = math.tau * k / 6 + 0.2
        lines.append([(math.cos(a) * 0.28, math.sin(a) * 0.28, -0.40), (math.cos(a + 0.25) * 0.46, 0.05 + math.sin(a + 0.25) * 0.42, -0.84), (math.cos(a + 0.6) * 0.56, 0.05 + math.sin(a + 0.6) * 0.50, -1.26), (math.cos(a + 0.8) * 0.36, 0.05 + math.sin(a + 0.8) * 0.34, -1.62)])
    roots(bag, f, lines, g, 0.056, 9, 4)
    moss_tufts(bag, f, [(g.uniform(-0.3, 0.3), 0.6, g.uniform(-1.45, -0.80)) for _ in range(7)], g, 0.15, 3)
    return [f.object('bout', 'ecaille_bout', 1400)]


def build_jaw(bag, g):
    print('mâchoire', flush=True)
    f, h = D.block((-0.50, 0.50), (-0.38, 0.38), (-0.30, 1.50), 0.0135 * STEP)
    ram = [(0.318, 0.030, -0.04), (0.300, -0.056, 0.26), (0.256, -0.070, 0.62), (0.220, -0.056, 0.92), (0.156, -0.040, 1.16), (0, -0.040, 1.280)]
    h.path(ram, [0.102, 0.104, 0.092, 0.084, 0.080, 0.080], 0.04, 40, both=True)
    h.ell((0, -0.110, 0.52), (0.250, 0.070, 0.66), 0.05)
    h.ell((0, -0.100, 1.12), (0.160, 0.092, 0.160), 0.04)
    h.ell((0.316, 0.080, 0.02), (0.084, 0.180, 0.170), 0.05, both=True)
    crags(f, 'machoire', 0.030, keep=lambda p: L.step(0.012, -0.004, p[:, 1]))
    h.ell((0, 0.074, 0.60), (0.196, 0.112, 0.60), 0.020, None, 'cut')
    h.path([(0, -0.036, 0.02), (0, 0.002, 0.36), (0, -0.010, 0.72), (0, 0.004, 0.96)], [0.120, 0.118, 0.096, 0.044], 0.02, 26, flat=((0, 1, 0), 0.42))
    h.stroke([(0, 0.05, 0.12), (0, 0.05, 0.50), (0, 0.04, 0.86)], 0.020, 0.018)
    P = L.spline(np.array(ram), 60)
    at = lambda q: np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])
    for q, ln, r in ((0.34, 0.090, 0.032), (0.43, 0.120, 0.036), (0.53, 0.100, 0.034), (0.63, 0.160, 0.044), (0.735, 0.110, 0.036), (0.90, 0.100, 0.034)):
        x, y, z = at(q)
        for s in (-1, 1):
            D.tooth(bag, (s * x * 0.90, y + 0.050, z), (s * x * 0.94, y + 0.084 + ln, z - 0.015), r, -0.10, sides=6)
    for s, cut in ((-1, 1.0), (1, 0.62)):                                                              # défenses du bas, l'une cassée
        x, y, z = at(0.82)
        line = np.array([(s * (x + 0.020), y + 0.020, z), (s * (x + 0.085), y + 0.190, z + 0.045), (s * (x + 0.095), y + 0.380, z + 0.020), (s * (x + 0.050), y + 0.540, z - 0.040)])
        L.tube(bag, 'dent', D.rig(L.spline(line, 12)[:max(int(12 * cut), 3)]), np.interp(np.linspace(0, cut, max(int(12 * cut), 3)), (0, 0.4, 1), (0.074, 0.062, 0.006)) * S, 8, unit=True)
    rows = []
    for q0, ln, many, wide in ((1.10, 0.46, 4, 0.08), (0.94, 0.66, 5, 0.12), (0.74, 0.74, 5, 0.14), (0.50, 0.62, 5, 0.15), (0.26, 0.48, 4, 0.15)):                                     # barbe de racines
        for k in range(many):
            t = (k + g.uniform(-0.25, 0.25)) / (many - 1) * 2 - 1
            rows.append(((t * wide, -0.120 + 0.03 * t * t, q0 + g.uniform(-0.05, 0.05)), (t * 0.30, -1.0, -0.42), ln * g.uniform(0.65, 1.10) * (1 - 0.30 * t * t), 0.026))
    D.quills(bag, 'racine', rows, g, sag=0.12, sides=3, n=5)
    for k in range(5):
        usnea(bag, (g.uniform(-0.10, 0.10), -0.15, 0.22 + 0.18 * k), (g.uniform(-0.2, 0.2), -1.0, -0.30), 0.62, g, 4, 0.08, (1, 0, 0.5))
    return [f.object('machoire', 'ecaille_machoire', 2200)]


def build_wing(g):
    print('ailes', flush=True)
    f, h = D.arm(0.0205 * STEP)
    crags(f, 'bras', 0.036)
    bras, main = L.Kitbag(), L.Kitbag()
    tip = np.array(D.WRIST) + np.array(D.FINGERS[3])
    D.sail(bras, 'voile_bras', [(0, 0, 0), (0.8, 0.14, -0.14), D.ELBOW, (2.4, 0.20, 0.05), D.WRIST], [D.FLANK[0], D.FLANK[1], tip], 18, 10, 0.02, 0.24, 0.13, D.notches(18, {10: 0.05, 12: 0.09, 14: 0.03, 16: 0.08}), 0.5, 0.05, 4.0, slits=[(3, 6, 10, 0.042), (6, 11, 15, 0.046), (8, 4, 7, 0.030)], seed=3)
    D.horn(bras, [D.ELBOW, (1.72, 0.36, -0.62), (1.82, 0.42, -0.94)], [0.135, 0.095, 0.030], 1, 8, 6, mat='ecorce')
    moss_tufts(bras, f, [(0.35 + 0.34 * k, 0.40, -0.05 + 0.1 * math.sin(k)) for k in range(8)], g, 0.13, 3)
    for x, q, ln, many in ((0.55, -0.26, 0.50, 4), (1.35, -0.42, 0.72, 5), (2.10, -0.20, 0.54, 4)):                       # usnée pendue sous le bras
        usnea(bras, (x, 0.02, q + 0.05), (0.05, -1.0, -0.2), ln, g, many, 0.12, (0.2, 0, 1))
    fingers = [[(0, 0, 0), tuple(np.array(p) * 0.36 + (0, 0.10, 0)), tuple(np.array(p) * 0.70 + (0, 0.09, 0)), p] for p in D.FINGERS]
    for k, (line, p) in enumerate(zip(fingers, D.FINGERS)):
        r = np.interp(np.linspace(0, 1, 15), (0, 0.10, 0.30, 0.36, 0.42, 0.62, 0.68, 0.74, 1.0), np.array([0.135, 0.096, 0.074, 0.104, 0.070, 0.054, 0.076, 0.048, 0.020]) * (1.0 if k == 0 else 0.86))
        L.tube(main, 'branche', D.rig(L.spline(np.array(line), 15)), r * S, 7, unit=True)
        d = L.unit(np.array(p) - np.array(line[2]))
        D.horn(main, [np.array(p) - d * 0.05, np.array(p) + d * 0.16 + (0, 0.02, 0), np.array(p) + d * 0.30 + (0, -0.05, 0)], [0.040, 0.028, 0.004], 2, 5, 5, mat='ecorce')
    bites = (({2: 0.07, 4: 0.03, 6: 0.09, 8: 0.05}, [(3, 5, 9, 0.040), (6, 8, 11, 0.050)]), ({1: 0.04, 3: 0.08, 5: 0.03, 7: 0.10}, [(2, 8, 11, 0.042), (5, 5, 9, 0.034), (7, 10, 13, 0.044)]), ({2: 0.08, 5: 0.11, 7: 0.04}, [(4, 6, 10, 0.044), (6, 9, 12, 0.036)]))
    for k, (cuts, slits) in enumerate(bites):
        D.sail(main, 'voile_%d' % (k + 1), fingers[k], fingers[k + 1], 15, 9, 0.02, 0.20, 0.16, D.notches(9, cuts), None, 0.05, 3.0, slits=slits, seed=k)
    D.horn(main, [(0.02, 0.0, 0.05), (0.06, 0.03, 0.40), (0.10, -0.03, 0.66), (0.12, -0.14, 0.82)], [0.135, 0.112, 0.070, 0.006], 2, 8, 9, mat='ecorce')
    D.horn(main, [(-0.06, 0.04, 0.02), (-0.14, 0.20, 0.10), (-0.18, 0.30, 0.02)], [0.070, 0.050, 0.004], 2, 6, 5, mat='ecorce')
    palm, h = D.block((-0.30, 0.30), (-0.28, 0.28), (-0.30, 0.30), 0.0170 * STEP)
    h.ell((0, 0, 0), (0.205, 0.175, 0.205), 0.03)
    for p in D.FINGERS:
        d = L.unit(np.array(p))
        h.path([(0, 0, 0), d * 0.20 + (0, 0.02, 0)], [0.135, 0.092], 0.05, 6)
    crags(palm, 'paume', 0.030)
    return [f.object('bras_aile', 'ecaille_bras', 1500)] + bras.objects('aile', 60, fix=False), [palm.object('paume', 'ecaille_paume', 320)] + main.objects('main', 60, fix=False)


def build_legs(g):
    print('pattes', flush=True)
    a, h = D.thigh(0.0180 * STEP)
    h.path([(0, -0.10, 0.06), (0, -0.60, 0.22), (0, -0.98, 0.42)], [0.44, 0.37, 0.27], 0.10, 20)
    crags(a, 'cuisse', 0.056)
    bag = L.Kitbag()
    roots(bag, a, [[(0.40, -0.10, 0.20), (0.44, -0.40, 0.10), (0.34, -0.80, 0.30)], [(-0.40, -0.05, -0.05), (-0.44, -0.40, 0.20), (-0.30, -0.86, 0.36)], [(0.10, -0.20, 0.52), (0.18, -0.52, 0.56), (0.02, -0.86, 0.66)]], g, 0.038, 7, 4)
    moss_tufts(bag, a, [(0.05, -0.95, 0.72), (-0.1, -0.92, 0.7), (0.38, -0.25, 0.1), (-0.38, -0.25, 0.1)], g, 0.13, 3)
    thigh = [a.object('cuisse', 'ecaille_cuisse', 1500)] + bag.objects('cuisse', 60, fix=False)
    b, h = D.shin(0.0150 * STEP)
    h.path([(0, -0.10, -0.02), (0, -0.55, -0.22), (0, -0.86, -0.20)], [0.215, 0.185, 0.165], 0.06, 20)
    crags(b, 'jarret', 0.040, keep=lambda p: L.step(-1.10, -0.95, p[:, 1] / S))
    bag = L.Kitbag()
    for x, a_ in ((-0.17, -0.34), (0.0, 0.0), (0.17, 0.34)):
        d = np.array([math.sin(a_), 0, math.cos(a_)])
        p = np.array([x * 0.55, -1.0, 0.02]) + d * 0.40
        D.horn(bag, [p, p + d * 0.15 + (0, 0.030, 0), p + d * 0.28 + (0, -0.045, 0), p + d * 0.33 + (0, -0.110, 0)], [0.076, 0.066, 0.040, 0.006], 2, 7, 7, 0.8, (0, 1, 0), mat='ecorce')
    D.horn(bag, [(0, -1.02, -0.36), (0, -1.00, -0.52), (0, -1.08, -0.64)], [0.062, 0.046, 0.005], 2, 6, 6, 0.8, (0, 1, 0), mat='ecorce')
    roots(bag, b, [[(0.18, -0.10, 0.0), (0.16, -0.45, -0.10), (0.12, -0.85, -0.14)], [(-0.18, -0.20, -0.10), (-0.16, -0.55, -0.20), (-0.10, -0.90, -0.10)]], g, 0.028, 7, 4)
    usnea(bag, (0, -0.42, -0.36), (0, -0.9, -0.4), 0.42, g, 4, 0.07, (1, 0, 0.4))
    return thigh, [b.object('jarret', 'ecaille_jarret', 1900)] + bag.objects('jarret', 60, fix=False)


# =============================================================================
# Peinture
# =============================================================================

def moss(t, c, z, amount=1.0, seed=0, tones=MOSS):
    """Mousse : prise sur ce qui regarde le ciel et au creux des fentes, en coussins."""
    n = L.pmap(lambda p: L.fbm(p, 8, 4, seed + 51), t.P)
    g = L.pmap(lambda p: L.fbm(p, 110, 2, seed + 52), t.P)
    field = t.U + 0.75 * n + 0.16 * g + 0.22 * L.step(0.85, 0.45, t.O)
    k = L.step(0.50, 0.78, field) * amount
    tuft = np.clip(0.45 + 0.9 * g + 0.5 * n, 0, 1)
    m = L.mix(L.mix(tones[0], tones[1], L.step(0.0, 0.6, tuft)), tones[2], L.step(0.55, 1.0, tuft) * 0.75)
    return L.mix(c, m, k * 0.95), k


def lichen(t, c, seed=0, amount=1.0):
    """Rosettes de lichen, gris-vert pâle et orangées, au bord plus clair."""
    w = t.P + 0.004 * np.stack([L.pmap(lambda p: L.gnoise(p * F(140), seed + k), t.P) for k in range(3)], 1)
    for k, (freq, size, tone, edge) in enumerate(((15, 0.30, (104, 116, 98), (146, 154, 132)), (26, 0.26, (120, 84, 44), (152, 112, 62)), (20, 0.24, (122, 126, 116), (160, 162, 150)))):
        d1, d2, ident = L.pmap(lambda p: L.cells(p, freq, seed + 7 * k), w)
        r = size * (0.35 + 0.95 * ident)
        here = (ident > (0.62, 0.90, 0.74)[k]) * amount
        grain = L.pmap(lambda p: L.fbm(p, 170, 2, seed + 60 + k), t.P)
        on = L.step(0.05, -0.03, d1 - r + 0.16 * grain) * here
        c = L.mix(c, L.mix(tone, edge, np.clip(L.step(0.55, 1.0, d1 / np.maximum(r, 0.02)) + 0.6 * grain, 0, 1)), on * 0.70)
    return c


def rock(t, hide, seed, name, gap=0.050):
    """Peau de roche : écailles larges et usées, blocs fendus, strates. Le ventre garde ses plaques."""
    c, h, z = D.scaly(t, hide, ROCK, seed, 0.45, 0.13, folds=0.35)
    n = L.pmap(lambda p: L.fbm(p, 9, 4, seed + 31), t.P)
    grit = L.pmap(lambda p: L.fbm(p, 120, 2, seed + 32), t.P)
    e, ident = (np.concatenate(v) for v in zip(*[blocks(q, name) for q in np.array_split(t.P, max(len(t.P) // 200000, 1))]))
    plain = L.mix(ROCK['dark'], ROCK['light'], np.clip(0.44 + 0.55 * n + 0.42 * grit + 0.34 * (ident - 0.5), 0, 1))
    k = np.where(z['belly'], 0.12, 0.58)
    c = L.mix(c, plain, k)
    warm = L.step(0.62, 0.90, ident)
    c = L.mix(c, c * np.array([1.10, 1.0, 0.86], F), warm)
    strata = np.sin(t.P[:, 1] / S * 38 + 6 * n + ident * 9)
    c = c * (1 + 0.09 * strata * (k > 0.2))[:, None]
    split = L.step(gap, gap * 0.30, e) * np.where(z['belly'], 0.35, 1.0)
    c = L.mix(c, (17, 16, 14), split * 0.84)
    c = L.mix(c, ROCK['light'], L.step(gap, gap * 1.7, e) * L.step(gap * 3.6, gap * 1.8, e) * L.step(-0.2, 0.3, grit + n) * np.where(z['belly'], 0.0, 0.26))
    return c, h * (1 - 0.8 * split) * 0.8 - split * 0.0018 + 0.0005 * grit, z


def leaf(seed, low=(56, 38, 24), high=(122, 92, 50), vein=(156, 126, 78), green=0.35, side=9.0):
    """Voile d'aile en feuille morte : nervure au milieu, nervures obliques, réseau fin, bords roussis."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        p = np.stack([u * (0.25 + v) * 2.0, v * 2.4, u * 0 + seed * 1.3], 1).astype(F)
        n, g = L.fbm(p, 1.7, 4, seed), L.fbm(p, 24, 2, seed + 1)
        c = L.mix(low, high, np.clip(0.42 + 0.70 * n + 0.22 * g + 0.20 * np.sin(math.pi * u), 0, 1))
        c = L.mix(c, (70, 74, 38), L.step(-0.10, 0.60, L.fbm(p, 0.9, 4, seed + 9) + 0.10 * g) * green)
        mid = np.abs(u - 0.5) * (0.22 + v)
        wob = 0.05 * L.gnoise(np.stack([u * 5, v * 7, u * 0 + seed], 1).astype(F), seed + 2)
        slant = v * side - np.abs(u - 0.5) * 3.4 + wob * 4
        rib = np.abs(slant - np.round(slant)) / side * 1.0
        d1, d2, ident = L.cells(np.stack([u * (0.35 + v) * 17, v * 24, u * 0 + seed], 1).astype(F), 1.0, seed + 3)
        c = c * (0.95 + 0.10 * ident)[:, None]
        c = L.mix(c, vein, L.step(0.10, 0.02, d2 - d1) * 0.36)
        c = c * (1 - 0.34 * L.step(0.024, 0.010, rib) * L.step(0.004, 0.010, rib))[:, None]
        c = L.mix(c, vein, L.step(0.0065, 0.0020, rib) * 0.80)
        c = L.mix(c, np.asarray(vein, F) * 1.08, L.step(0.015 * (1.15 - v), 0.006 * (1.15 - v), mid) * 0.9)
        bone = np.minimum(u, 1 - u) * (0.2 + v)
        c = L.mix(c, np.asarray(low, F) * 0.5, L.step(0.10, 0.0, bone) * 0.8)
        burnt = L.step(0.72, 1.0, v + 0.30 * n + 0.08 * g)
        c = L.mix(c, L.mix((44, 26, 16), (96, 50, 22), np.clip(0.5 + g, 0, 1)), burnt * 0.75)
        spots = L.step(0.40, 0.55, L.fbm(p, 5.5, 2, seed + 5))
        return np.clip(L.mix(c, (32, 22, 16), spots * 0.6), 0, 255)
    return paint


def bark(kind, seed=0):
    """Écorce : 0 chêne pétrifié des grandes cornes, 1 branche cassée et tronc, 2 épine de corne usée."""
    def paint(u, v):
        q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
        ring = np.stack([np.cos(q), np.sin(q)], 1)
        n = L.fbm(np.stack([ring[:, 0] * 1.2, ring[:, 1] * 1.2, v * 7], 1).astype(F), 1.0, 4, seed)
        cord = L.ridges(np.stack([ring[:, 0] * (4.2 if kind == 0 else 3.0), ring[:, 1] * (4.2 if kind == 0 else 3.0), v * (5.0 if kind == 0 else 2.6)], 1).astype(F), 1.0, 2, seed + 1)
        g = L.fbm(np.stack([ring[:, 0] * 9, ring[:, 1] * 9, v * 60], 1).astype(F), 1.0, 2, seed + 2)
        c = L.mix((44, 36, 30), (142, 126, 104), np.clip(0.50 + 0.7 * n + 0.30 * g, 0, 1))
        c = L.mix(c, (18, 14, 12), L.step(0.62, 0.92, cord) * (0.92 if kind < 2 else 0.45))
        c = L.mix(c, (178, 164, 138), L.step(0.50, 0.30, cord) * L.step(0.1, 0.5, g + n) * 0.4)
        if kind == 0:                                                                                   # mousse au pied, pointe usée et polie
            c = L.mix(c, L.mix(MOSS[0], MOSS[2], np.clip(0.4 + g + n, 0, 1)), L.step(0.34, 0.06, v + 0.22 * n) * 0.85)
            c = L.mix(c, L.mix((120, 104, 82), (208, 194, 164), np.clip(0.5 + 0.8 * n + 0.4 * g, 0, 1)), L.step(0.62, 0.95, v + 0.10 * n) * 0.85)
        if kind == 1:                                                                                   # cassure claire
            c = L.mix(c, (176, 146, 104), L.step(0.93, 0.98, v) * 0.8)
        if kind == 2:
            c = L.mix(c, (190, 176, 148), L.step(0.45, 1.0, v) * 0.6)
        return np.clip(c * (0.6 + 0.4 * L.step(0.0, 0.08, v))[:, None], 0, 255)
    return paint


def standing(u, v):
    """Pierre levée : granit, coulures, lichen, mousse au pied et à la tête."""
    q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
    p = np.stack([np.cos(q), np.sin(q), v * 3.2], 1).astype(F)
    n, g = L.fbm(p, 1.6, 4, 3), L.fbm(p, 13, 2, 4)
    c = L.mix((58, 58, 58), (150, 148, 140), np.clip(0.46 + 0.6 * n + 0.45 * g, 0, 1))
    c = c * (1 - 0.30 * L.step(0.15, 0.5, L.gnoise(np.stack([p[:, 0] * 3, p[:, 1] * 3, v * 0.8], 1).astype(F), 5)))[:, None]
    d1, d2, ident = L.cells(p, 2.6, 7)
    c = L.mix(c, (176, 182, 152), L.step(0.36, 0.28, d1 + 0.15 * g) * (ident > 0.55) * 0.75)
    c = L.mix(c, L.mix(MOSS[0], MOSS[2], np.clip(0.45 + g + n, 0, 1)), np.maximum(L.step(0.28, 0.06, v + 0.25 * n), L.step(0.86, 1.0, v + 0.2 * n) * 0.8) * 0.92)
    return np.clip(c, 0, 255)


def slate(seed):
    """Dalle d'ardoise ; v en hauteur, u en travers."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        p = np.stack([u * 2.0, v * 2.0, u * 0 + seed], 1).astype(F)
        n, g = L.fbm(p, 1.8, 4, seed), L.fbm(p, 18, 2, seed + 1)
        leafs = np.sin((u * 1.2 + v * 0.35) * 52 + 7 * n)
        c = L.mix((44, 45, 46), (128, 126, 118), np.clip(0.44 + 0.6 * n + 0.3 * g + 0.16 * leafs, 0, 1))
        c = L.mix(c, (178, 172, 156), L.step(0.80, 1.0, v + 0.14 * n) * 0.45)
        d1, d2, ident = L.cells(p, 3.4, seed + 3)
        c = L.mix(c, (150, 158, 126), L.step(0.34, 0.24, d1 + 0.16 * g) * (ident > 0.6) * 0.75)
        return np.clip(L.mix(c, L.mix(MOSS[0], MOSS[2], np.clip(0.45 + g + n, 0, 1)), L.step(0.46, 0.12, v + 0.3 * n) * 0.92), 0, 255)
    return paint


def fringe(seed):
    """Usnée : barbe de lichen pâle, brins en long."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        s = L.gnoise(np.stack([u * 16 + 0.6 * np.sin(v * 9), v * 2.0, u * 0 + seed], 1).astype(F), seed)
        g = L.gnoise(np.stack([u * 40, v * 14, u * 0 + seed], 1).astype(F), seed + 1)
        return L.mix(L.mix((52, 58, 42), (142, 152, 116), np.clip(0.45 + 0.75 * s + 0.35 * g, 0, 1)), (178, 184, 150), L.step(0.6, 1.0, v) * 0.35) * (0.62 + 0.38 * L.step(0, 0.2, v))[:, None]
    return paint


def main():
    g = random.Random(17)
    keys = ('tete', 'machoire', 'corps', 'cou', 'queue', 'bout')
    bags = {k: L.Kitbag() for k in keys}
    glow = {k: L.Kitbag() for k in ('tete', 'corps')}
    groups = dict(tete=build_head(bags['tete'], glow['tete']), machoire=build_jaw(bags['machoire'], g), corps=build_body(bags['corps'], glow['corps'], g))
    print('cou et queue', flush=True)
    groups['cou'], groups['queue'], groups['queue_bout'] = build_neck(bags['cou'], g), build_tail(bags['queue'], g), build_tip(bags['bout'], g)
    bras, main_ = build_wing(g)
    groups['cuisse'], groups['jarret'] = build_legs(g)
    for name in keys:
        groups['queue_bout' if name == 'bout' else name] += bags[name].objects(name, 50, fix=False)
    for name, bag in glow.items():
        groups[name] += bag.objects(name + '_lueur', 60, fix=False)
    groups['aile_d'], groups['main_d'] = bras, main_
    for side, obs in (('aile_g', bras), ('main_g', main_)):
        groups[side] = [D.mirrored(ob, side + '_' + ob.name, shared=not ob.material_slots[0].material.name.startswith('ecaille')) for ob in obs]
    pieces = {'dragon_' + k: groups[k] for k in ('corps', 'cou', 'queue', 'queue_bout', 'tete', 'machoire', 'aile_d', 'aile_g', 'main_d', 'main_g', 'cuisse', 'jarret')}

    skins = dict(
        tete=D.Hide([(0, -0.02, 1.70), (0, 0.0, 1.25), (0, 0.03, 0.75), (0, 0.06, 0.20), (0, 0.04, -0.55)], [0.190, 0.240, 0.320, 0.410, 0.400], 26),
        machoire=D.Hide([(0, -0.04, 1.45), (0, -0.05, 0.80), (0, -0.04, 0.0), (0, 0.0, -0.35)], [0.150, 0.240, 0.330, 0.350], 22, belly=0.42, rows=2.0),
        corps=D.Hide([(0, 2.72, 2.75), (0, 2.68, 2.10), (0, 2.30, 1.0), (0, 2.22, 0.0), (0, 2.14, -1.2), (0, 2.04, -2.3), (0, 2.02, -3.15)], [0.48, 0.52, 0.92, 0.82, 0.68, 0.48, 0.44], 34, belly=0.66, rows=2.0),
        cou=D.Hide([(0, 0, 1.5), (0, 0, -0.5)], [0.43, 0.50], 28, belly=0.80, rows=2.5, fit=(0.5, 1.5, 10)),
        queue=D.Hide([(0, 0, 0.5), (0, 0, -1.6)], [0.46, 0.35], 24, belly=0.70, rows=2.0, fit=(0.5, 1.6, 10)),
        bout=D.Hide([(0, 0, 0.45), (0, 0.02, -2.0)], [0.38, 0.38], 22),
        bras=D.Hide([(-0.55, -0.05, 0.02), (0, 0, 0), D.ELBOW, D.WRIST, (3.80, 0.08, 0.66)], [0.34, 0.33, 0.20, 0.15, 0.15], 16),
        paume=D.Hide([(-0.30, 0, 0), (0.30, 0, 0)], [0.20, 0.18], 12),
        cuisse=D.Hide([(0, 0.60, -0.30), (0, 0.05, -0.05), (0, -0.40, 0.14), D.KNEE, (0, -1.40, 0.62)], [0.45, 0.48, 0.42, 0.30, 0.25], 20, up=(1, 0, 0)),
        jarret=D.Hide([(0, 0.35, 0.10), (0, 0, 0), (0, -0.60, -0.27), (0, -0.88, -0.24), (0, -1.0, 0.10), (0, -1.05, 0.80)], [0.22, 0.23, 0.18, 0.16, 0.14, 0.12], 14, up=(1, 0, 0)),
    )

    def tete_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        lip = L.spline(np.array(LIP), 60)[::-1]
        ly, lx = np.interp(q, lip[::-1, 2], lip[::-1, 1]), np.interp(q, lip[::-1, 2], lip[::-1, 0])
        eye = np.min([np.linalg.norm(t.P - D.rig([EYE * (s, 1, 1) + GAZE * (s, 1, 1) * 0.05])[0].astype(F), axis=1) for s in (-1, 1)], 0) / S
        c, h, z = rock(t, skins['tete'], 3, 'tete')
        c = lichen(t, c, 1)
        c, k = moss(t, c, z, 1.0 - 0.75 * L.step(0.95, 1.35, q), 1)
        c = c * (1 - 0.55 * L.step(0.19, 0.08, eye))[:, None]
        c = L.mix(c, (12, 9, 7), L.step(0.098, 0.066, eye) * 0.88)
        c = G.glow_on(c, L.step(0.084, 0.058, eye) * 0.40, (150, 70, 12), 0.6)
        gum = (t.N[:, 1] < -0.05) & (np.abs(x) < lx * 0.90) & (y < ly + 0.12) & (q > 0.10)
        c = np.where(gum[:, None], L.mix((38, 22, 18), (112, 70, 54), np.clip(0.45 + 0.4 * z['noise'] + 0.25 * np.sin(q * 70), 0, 1)), c)
        c = G.glow_on(c, gum * L.step(0.95, 0.30, q) * 0.8, (170, 78, 14), 0.6)
        nose = np.linalg.norm(np.stack([np.abs(x) - 0.145, y - 0.090, q - 1.465], 1) * np.array([0.7, 1.6, 0.7]), axis=1)
        return L.mix(c, (10, 8, 7), L.step(0.075, 0.030, nose) * L.step(0.95, 0.6, t.O) * 0.9), np.where(gum, 0, h)

    def machoire_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        c, h, z = rock(t, skins['machoire'], 5, 'machoire')
        c = lichen(t, c, 2)
        inside = (t.N[:, 1] > 0.15) & (np.abs(x) < 0.250 - 0.120 * np.clip(q, 0, 1.3)) & (q > -0.02) & (q < 1.12)
        tongue = L.mix((62, 38, 30), (142, 94, 72), np.clip(0.5 + z['noise'] + 0.4 * z['grain'], 0, 1))
        c = np.where(inside[:, None], L.mix(tongue, (40, 24, 20), L.step(0.075, 0.140, np.abs(x))), c)
        return G.glow_on(c, inside * L.step(0.75, 0.05, q) * 0.8, (176, 82, 14), 0.6), np.where(inside, 0, h)

    def corps_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        c, h, z = rock(t, skins['corps'], 7, 'corps', 0.040)
        c = lichen(t, c, 3)
        c, k = moss(t, c, z, 1.0, 3)
        n = L.pmap(lambda p: L.fbm(p, 16, 4, 71), t.P)
        g = L.pmap(lambda p: L.fbm(p * np.array([1.0, 0.25, 1.0], F), 150, 2, 72), t.P)
        d = y - hill_edge(x, q) + 0.16 * n + 0.05 * g
        soil = L.step(-0.10, -0.02, d) * L.step(0.16, 0.04, d)                                        # tranche de terre au bord du tapis
        c = L.mix(c, L.mix(EARTH[0], EARTH[1], np.clip(0.45 + 0.8 * n + 0.5 * g, 0, 1)), soil * 0.95)
        lawn = L.step(0.0, 0.07, d)
        dry = np.clip(0.42 + 0.9 * n + 0.55 * g, 0, 1)
        grass = L.mix(L.mix(TURF[0], TURF[1], L.step(0.0, 0.62, dry)), TURF[2], L.step(0.55, 1.0, dry) * 0.8)
        heath = L.step(0.18, 0.40, L.pmap(lambda p: L.fbm(p, 11, 3, 73), t.P)) * L.step(-0.05, 0.35, g)
        grass = L.mix(grass, (112, 70, 92), heath * 0.55)                                              # bruyère
        c = L.mix(c, grass, lawn * 0.97)
        return c, h * (1 - np.maximum(lawn, soil))

    def skin(name, seed, green=1.0, seams=0.0):
        def paint(t):
            c, h, z = rock(t, skins[name], seed, name)
            if seams:                                                                                  # ambre au fond des joints du ventre
                v = z['b'] / skins[name].rows + 0.10 * np.cos(z['ang']) + 0.05 * z['noise']
                e = v - np.floor(v)
                c = G.glow_on(c, z['belly'] * (L.step(0.14, 0.02, e) + L.step(0.95, 1.0, e)) * seams, (176, 84, 16), 0.5)
            c = lichen(t, c, seed)
            c, k = moss(t, c, z, green, seed)
            return c, h * (1 - 0.7 * k)
        return paint

    recipes = {
        'ecaille_tete': tete_, 'ecaille_machoire': machoire_, 'ecaille_corps': corps_, 'ecaille_cou': skin('cou', 9, 1.0, 0.75), 'ecaille_queue': skin('queue', 11),
        'ecaille_bout': skin('bout', 13), 'ecaille_bras': skin('bras', 15), 'ecaille_paume': skin('paume', 16, 0.8), 'ecaille_cuisse': skin('cuisse', 17), 'ecaille_jarret': skin('jarret', 19, 0.7),
        'lueur_gorge': lambda t: (G.heat(np.clip(0.50 + 0.45 * L.fbm(t.P, 30, 3, 4), 0, 1), AMBER), 0.0),
    }
    several = lambda tiles, shade: lambda t: t.by_variant(lambda q, k: (tiles[k](q.V, q.S) * F(shade), np.zeros(len(q), F)))
    blades = [lambda u, v: L.mix(L.mix((34, 42, 22), (82, 94, 48), L.step(0.0, 0.6, v)), (146, 144, 90), L.step(0.6, 1.0, v)) * (1 - 0.25 * L.step(0.12, 0.0, np.abs(np.asarray(u) - 0.5)))[:, None],
              lambda u, v: L.mix(L.mix((52, 46, 26), (140, 122, 70), L.step(0.0, 0.6, v)), (196, 176, 118), L.step(0.6, 1.0, v)) * (1 - 0.25 * L.step(0.12, 0.0, np.abs(np.asarray(u) - 0.5)))[:, None]]

    def needles(seed, shade=1.0):
        """Rameau : v du tronc à la pointe, u en travers ; aiguilles en épi, bouts plus clairs."""
        def paint(u, v):
            u, v = np.asarray(u, F), np.asarray(v, F)
            side = np.abs(u - 0.5) * 2
            n = L.gnoise(np.stack([u * 5, v * 5, u * 0 + seed], 1).astype(F), seed + 1)
            comb = np.sin((v - side * 0.30) * 110 + 3.0 * L.gnoise(np.stack([u * 7, v * 7, u * 0 + seed], 1).astype(F), seed))
            c = L.mix((18, 30, 22), (48, 70, 46), np.clip(0.45 + 0.20 * comb + 0.45 * n + 0.45 * (v - 0.4), 0, 1))
            c = L.mix(c, (104, 124, 84), L.step(0.55, 1.0, v) * np.clip(0.45 + 0.5 * comb, 0, 1) * 0.55)
            return L.mix(c, (44, 34, 26), L.step(0.14, 0.02, side) * L.step(0.8, 0.2, v) * 0.7) * F(shade)
        return paint
    swatches = {
        'ecorce': T.Swatch(None, 0.46, 0.18, 0.9, unit=True, variants=3),
        'branche': T.Swatch(bark(1, 8), 0.90, 0.14, 0.8, unit=True),
        'racine': T.Swatch(lambda u, v: bark(1, 12)(u, np.asarray(v) * 0.9) * F(0.86), 0.34, 0.07, 0.9, unit=True),
        'dent': T.Swatch(D.tooth_tile((74, 54, 34), (178, 158, 118), (212, 198, 164)), 0.09, 0.06, 1.0, unit=True),
        'pierre': T.Swatch(standing, 0.24, 0.20, 1.0, unit=True),
        'dalle': T.Swatch(None, 0.17, 0.12, 1.0, unit=True, variants=2),
        'usnee': T.Swatch(None, 0.17, 0.05, 0.9, unit=True, variants=2),
        'herbe': T.Swatch(None, 0.06, 0.012, 1.0, unit=True, variants=2),
        'rameau': T.Swatch(None, 0.12, 0.08, 1.0, unit=True, variants=2),
        'lueur_oeil': T.Swatch(D.eye_tile((255, 196, 74), (196, 92, 12), (44, 16, 4), 0.080), 0.05, 0.05, 1.4, unit=True, shade=1.0),
        'lueur_rune': T.Swatch(lambda u, v: L.mix(L.mix((196, 100, 16), (104, 36, 2), L.step(0.06, 0.26, np.abs(np.asarray(u) - 0.5))), (9, 6, 5), L.step(0.24, 0.34, np.abs(np.asarray(u) - 0.5))), 0.03, 0.02, 1.0, unit=True, shade=1.0),
        'lueur_champignon': T.Swatch(lambda u, v: L.mix(L.mix(L.mix((40, 30, 20), (84, 56, 26), L.step(0.0, 0.40, v)), (118, 58, 10), L.step(0.42, 0.52, v)), (66, 26, 6), L.step(0.56, 0.80, v)), 0.04, 0.03, 1.0, unit=True, shade=1.0),
        'voile_bras': T.Swatch(leaf(1, side=7.0), 0.80, 0.62, 0.62, unit=True),
        'voile_1': T.Swatch(leaf(2), 0.95, 0.62, 0.55, unit=True),
        'voile_2': T.Swatch(leaf(3, green=0.30), 0.95, 0.62, 0.55, unit=True),
        'voile_3': T.Swatch(leaf(4, green=0.55), 0.88, 0.50, 0.55, unit=True),
    }
    swatches['ecorce'].recipe = several([bark(0, 1), bark(1, 4), bark(2, 6)], 0.95)
    swatches['dalle'].recipe = several([slate(3), slate(8)], 0.95)
    swatches['usnee'].recipe = several([fringe(1), fringe(5)], 0.95)
    swatches['herbe'].recipe = several(blades, 0.95)
    swatches['rameau'].recipe = several([needles(1), needles(4, 0.55)], 0.95)

    def density(ob, p):
        f = {'tete': 2.4, 'machoire': 1.9, 'tronc': 0.95, 'cou': 1.35, 'queue': 1.05, 'bout': 1.0, 'bras_aile': 1.0, 'paume': 1.0, 'cuisse': 1.0, 'jarret': 1.25}.get(ob.name, 0.6)
        if ob.name == 'tete':
            return np.where(p[:, 2] < 0.02, f, f * 0.55)
        return np.full(len(p), f)

    print('peinture', flush=True)
    T.finish(pieces, os.path.join(DEST, 'dragon.png'), os.path.join(DEST, 'dragon.glb'), recipes, swatches, density=density, grow=1 / S, **QUALITY)


if __name__ == '__main__':
    forme.clear()
    main()
