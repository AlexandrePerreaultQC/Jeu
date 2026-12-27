"""Chevalier maudit n° 2 d'Opus : le Chevalier aux ronces.

Il est tombé dans une roseraie et personne n'est venu le chercher. Les ronces ont poussé dans son
armure jusqu'à la tenir debout : il n'y a plus d'homme dedans, seulement un visage tressé derrière
la barbute, deux braises pour yeux, et dans la poitrine ouverte une rose qui luit comme un cœur.
Ses cornes sont des branches, sa cape un tabard cramoisi où grimpent les fleurs, son épée est
serrée par une tige.

python opus_2.py <copie du jeu> <dossier de sortie> [brouillon] [corps|arme]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
ONLY = [a for a in sys.argv[3:] if a in ('corps', 'arme')]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), HERE]
import numpy as np

import armurerie as R
import commun as C
import forme
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
import ronces as B

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
EMBER = ((196, 22, 14), (255, 150, 52))           # la braise, du bord au cœur
GLEAM = (150, 44, 22)                             # le métal qu'elle éclaire
PETALS = ((22, 2, 7), (120, 10, 22), (184, 40, 42))

# --- Mesures (hauteur, demi-largeur, devant, derrière) ----------------------------------------------------
ARMOUR = ((0.690, 0.304, 0.226, 0.214), (0.800, 0.262, 0.196, 0.188), (0.930, 0.206, 0.160, 0.154), (0.985, 0.210, 0.170, 0.156), (1.080, 0.246, 0.212, 0.172), (1.190, 0.284, 0.234, 0.186), (1.310, 0.302, 0.214, 0.192), (1.400, 0.284, 0.176, 0.176), (1.465, 0.214, 0.138, 0.146), (1.520, 0.156, 0.124, 0.130), (1.600, 0.166, 0.156, 0.146))
CAPE = ((0.18, 0.420, 0.300, 0.430), (0.60, 0.345, 0.280, 0.330), (1.00, 0.300, 0.250, 0.250), (1.30, 0.312, 0.236, 0.222), (1.42, 0.292, 0.196, 0.206), (1.50, 0.200, 0.150, 0.170))
HELM = ((1.510, 0.152, 0.186, 0.160), (1.570, 0.136, 0.172, 0.142), (1.680, 0.133, 0.164, 0.138), (1.780, 0.136, 0.160, 0.144), (1.850, 0.124, 0.142, 0.136), (1.905, 0.094, 0.106, 0.110), (1.942, 0.046, 0.054, 0.062), (1.962, 0.008, 0.010, 0.012))
HOLE = (-0.42, 1.215, 0.43, 0.162)                # brèche de la cuirasse : angle, hauteur, demi-tailles
EYES = (0.043, 1.729, -0.110)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def visor(x, y):
    """Ouverture en T de la barbute : distance signée (négative dedans)."""
    ax = np.abs(x)
    eye = np.maximum(np.abs(y - 1.732 - 0.10 * ax) - (0.040 - 0.14 * np.clip(ax - 0.05, 0, 1)), ax - 0.094)
    slit = np.maximum(ax - (0.052 + 0.10 * np.clip(1.690 - y, 0, 1)), np.maximum(y - 1.74, 1.40 - y))
    spike = np.maximum(ax - (0.0130 - 0.24 * np.clip(1.768 - y, 0, 1)), 1.716 - y)
    return np.maximum(smin(eye, slit, 0.018), -spike)


def breach(a, y):
    """Trou rongé dans la cuirasse, bords en dents."""
    q = np.hypot((a - HOLE[0]) / HOLE[2], (y - HOLE[1]) / HOLE[3])
    b = np.arctan2(y - HOLE[1], a - HOLE[0])
    jag = 0.10 * np.sin(b * 5 + 0.6) + 0.08 * np.sin(b * 11 + 2) + 0.05 * np.sin(b * 23)
    return (q - 1 + jag) * 0.115


# =============================================================================
# Corps
# =============================================================================

def build_steel():
    """Cuirasse, braconnière à lames, épaulières : un volume de tôle rongée."""
    s_ = 0.0046 * STEP

    def radius(Y, Q):
        r = C.oval(Y, Q, ARMOUR)
        r = r + 0.020 * np.exp(-(Q / 0.085) ** 2) * L.step(0.98, 1.10, Y) * L.step(1.50, 1.36, Y)      # arête du plastron
        r = r + 0.0105 * np.mod((0.930 - Y) / 0.0600, 1.0) * (Y < 0.930)                              # lames
        q = breach(Q, Y)
        r = r + 0.016 * np.exp(-np.clip(q, 0, 1) / 0.016) * (0.5 + 0.5 * np.sin(np.arctan2(Y - HOLE[1], Q - HOLE[0]) * 7))
        aq = np.abs(Q)
        edge = 1.200 + 0.125 * np.exp(-(Q / 0.24) ** 2) + 0.020 * np.cos(np.clip(aq, 0, 1.7) * 5.5)
        low = L.step(edge + 0.0035, edge - 0.0035, Y) * L.step(0.955, 0.965, Y) * L.step(1.80, 1.74, aq)
        r = r + 0.0105 * low                                                                            # renfort du plastron
        fan = np.clip(np.cos(Q / (0.42 + 1.10 * np.clip(Y - 0.95, 0, 1)) * 11.0), 0, 1) ** 4
        r = r + 0.0036 * fan * low * L.step(0.020, 0.045, edge - Y)                                     # cannelures en éventail
        r = r + 0.0045 * np.exp(-(((Y - 1.372 - 0.085 * np.abs(np.sin(Q))) / 0.0060) ** 2)) * (np.cos(Q) > 0)
        return r
    armour = C.Sheath(0.68, 1.62, radius)
    f = L.Field(L.ticks(-0.545, 0.545, s_), L.ticks(0.670, 1.720, s_), L.ticks(-0.275, 0.250, s_))

    def keep(X, Y, Z):
        a = np.arctan2(X, -Z)
        wave = F(0.704) + F(0.010) * np.sin(a * 7 + 1) + F(0.008) * np.sin(a * 17)
        return np.maximum(np.maximum(wave - Y, Y - F(1.598)), -breach(a, Y)).astype(F)
    C.shell(f, armour, 0.0125, (-0.36, 0.67, -0.275), (0.36, 1.62, 0.25), 0.003, keep)
    f.shape(lambda X, Y, Z: np.sqrt(armour.dist(X, Y, Z) ** 2 + (Y - F(1.592)) ** 2) - F(0.0085), (-0.2, 1.57, -0.2), (0.2, 1.62, 0.2), 0.004)
    # épaulière droite (+x), entière : dôme, passe-garde et deux lames
    for k in range(3):
        f.ell((0.356 + 0.036 * k, 1.474 - 0.054 * k, 0.002), (0.166 - 0.016 * k, 0.074, 0.160 - 0.008 * k), 0.003, (0, 0, -(0.26 + 0.14 * k)))
    f.shape(lambda X, Y, Z: np.maximum(np.abs(np.sqrt((X - F(0.36)) ** 2 + Z ** 2) - F(0.122) - (Y - F(1.55)) * F(0.35)) - F(0.0055), np.maximum(np.abs(Y - F(1.565)) - F(0.045), X - F(0.345) + np.abs(Z) * F(0.35))), (0.18, 1.50, -0.16), (0.38, 1.63, 0.16), 0.006)
    # épaulière gauche : il n'en reste que l'arrière
    for k in range(2):
        f.ell((-(0.356 + 0.036 * k), 1.468 - 0.056 * k, 0.010), (0.160 - 0.016 * k, 0.070, 0.154 - 0.008 * k), 0.003, (0, 0, 0.26 + 0.14 * k))

    def torn(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        n = L.pmap(lambda q: L.fbm(q, 17, 3, 7), p)
        d = np.maximum(p[:, 2] - F(0.030), p[:, 0] + F(0.262)) + 0.045 * n
        return d.reshape(X.shape).astype(F)
    f.shape(torn, (-0.545, 1.30, -0.275), (-0.225, 1.60, 0.12), 0.003, 'cut')
    f.ell((-0.392, 1.440, 0.0), (0.128, 0.076, 0.122), 0.006, None, 'cut')
    # rivets, bosses, crevasses de rouille
    spots = []
    for y in (1.452, 0.972):
        for a in np.linspace(0, math.tau, 26, endpoint=False):
            if breach(np.array(math.atan2(math.sin(a), math.cos(a))), np.array(y)) > 0.02:
                spots.append((armour.point(y, a), 0.0095, 0.0045))
    for a in np.linspace(-1.9, 1.9, 9):
        p = np.array([0.356, 1.474, 0]) + np.array([0.12 * math.sin(a) + 0.03, 0.0, -0.150 * math.cos(a)])
        spots.append((f.settle(p[None])[0], 0.0095, 0.0045))
    f.lumps(spots)
    g = random.Random(4)
    for _ in range(9):                                                          # coups reçus
        a, y = g.uniform(-1.3, 1.6), g.uniform(1.05, 1.42)
        f.lumps([(armour.point(y, a), g.uniform(0.030, 0.055), -g.uniform(0.006, 0.013))])
    for a, y, t_ in ((0.55, 1.30, 0.9), (0.30, 1.12, -0.7), (-1.05, 1.36, 0.5), (2.6, 1.20, 0.6)):   # estafilades
        c = armour.point(y, a)
        s = np.array([math.cos(a), 0, math.sin(a)])
        f.stroke(f.line([c - s * 0.055 - (0, 0.05 * t_, 0), c, c + s * 0.055 + (0, 0.05 * t_, 0)], 14), 0.0085, 0.0065, 0.0025)
    f.push(lambda p, n: 0.0011 * L.fbm(p, 34, 3, 3) - 0.0042 * L.step(0.32, 0.10, L.cells(p, 40, 6)[0]) * (L.cells(p, 40, 6)[2] > 0.80))
    return f, armour


def build_helm():
    """Barbute rongée, ouverte en T, trouée là où sortent les branches."""
    fine = 0.0024 * STEP
    f = L.Field(L.ticks(-0.185, 0.185, 0.0040 * STEP, (-0.150, 0.150, fine)), L.ticks(1.490, 2.010, fine), L.ticks(-0.220, 0.190, 0.0040 * STEP, (-0.215, 0.030, fine)))
    skin = C.Sheath(1.49, 2.00, lambda Y, Q: C.oval(Y, Q, HELM) + 0.012 * np.exp(-(Q / 0.10) ** 2) * L.step(1.76, 1.84, Y) * L.step(1.962, 1.91, Y) + 0.012 * np.exp(-((np.abs(Q) - math.pi) / 0.10) ** 2) * L.step(1.62, 1.75, Y) * L.step(1.962, 1.91, Y), pas=0.002)

    def keep(X, Y, Z):
        a = np.arctan2(X, -Z)
        low = F(1.520) + F(0.030) * np.sin(np.abs(a) * F(0.9)) ** 2 + F(0.004) * np.sin(a * 19)
        return np.maximum(np.maximum(low - Y, Y - F(1.966)), np.where(Z < 0, -visor(X, Y), F(-0.2))).astype(F)
    C.shell(f, skin, 0.0105, (-0.185, 1.49, -0.22), (0.185, 2.01, 0.19), 0.002, keep)
    f.shape(lambda X, Y, Z: np.sqrt(skin.dist(X, Y, Z, 0.001) ** 2 + visor(X, Y) ** 2) - F(0.0068) + np.where(Z < 0, F(0), F(1)) + np.maximum(F(1.525) - Y, 0), (-0.12, 1.50, -0.22), (0.12, 1.80, 0.0), 0.003)
    f.path([(0, 1.79, -0.176), (0, 1.885, -0.140), (0, 1.949, -0.060), (0, 1.971, 0.010), (0, 1.935, 0.095), (0, 1.84, 0.148)], [0.004, 0.0065, 0.0075, 0.0075, 0.0065, 0.004], 0.008, 40)
    for at, r in (((0.100, 1.862, 0.010), (0.040, 0.036, 0.040)), ((-0.100, 1.866, 0.000), (0.044, 0.040, 0.048)), ((-0.104, 1.846, -0.062), (0.030, 0.026, 0.034)), ((0.042, 1.920, 0.072), (0.026, 0.026, 0.028))):
        f.ell(at, r, 0.006, None, 'cut')
    spots = [(skin.point(1.795, a), 0.0070, 0.0036) for a in np.linspace(-2.9, 2.9, 23)] + [(skin.point(1.560, a), 0.0070, 0.0036) for a in np.linspace(0.62, math.tau - 0.62, 15)]
    f.lumps(spots)
    for s in (-1, 1):
        for k in range(4):                                                       # trous d'aération
            p = skin.point(1.640 - 0.024 * k, s * (0.62 + 0.05 * k))
            f.ell(p, (0.0052, 0.0052, 0.0160), 0.002, (0, -s * 0.6, 0), 'cut')
    f.lumps([(skin.point(1.85, 0.8), 0.045, -0.011), (skin.point(1.70, -2.2), 0.040, -0.009), (skin.point(1.62, 1.6), 0.036, -0.008)])
    f.stroke(f.line([skin.point(1.900, 0.35), skin.point(1.865, 0.50), skin.point(1.80, 0.58)], 14), 0.0075, 0.0070, 0.0030)
    f.push(lambda p, n: 0.0008 * L.fbm(p, 48, 3, 3) - 0.0034 * L.step(0.32, 0.10, L.cells(p, 60, 6)[0]) * (L.cells(p, 60, 6)[2] > 0.82))
    return f, skin


def face(briar, dark):
    """Visage tressé : les tiges suivent l'arcade, le nez, les pommettes, les lèvres et la mâchoire."""
    g = random.Random(12)
    K.ball(dark, 'lueur_fond', (0, 1.690, -0.002), 0.104, (0, 1, 0), 9, 14, 1.42)

    def both(pts, r, r1=None, n=9, j=0.0022):
        for s in (-1, 1):
            q = [(s * x + g.uniform(-j, j), y + g.uniform(-j, j), z + g.uniform(-j, j)) for x, y, z in pts]
            briar.stem(q, r, r1 or r * 0.8, n, 5, prick=0)
    both([(0.000, 1.750, -0.139), (0.040, 1.769, -0.133), (0.074, 1.760, -0.110), (0.096, 1.735, -0.070)], 0.0105)          # arcades
    both([(0.004, 1.762, -0.136), (0.044, 1.784, -0.126), (0.090, 1.768, -0.080)], 0.0085)
    both([(0.010, 1.706, -0.134), (0.036, 1.697, -0.130), (0.068, 1.704, -0.112), (0.094, 1.724, -0.070)], 0.0085)         # sous l'œil
    both([(0.014, 1.692, -0.132), (0.048, 1.679, -0.124), (0.086, 1.700, -0.080)], 0.0095)                                    # pommettes
    both([(0.003, 1.756, -0.140), (0.0065, 1.712, -0.152), (0.007, 1.684, -0.160), (0.017, 1.668, -0.146), (0.022, 1.680, -0.128)], 0.0085)   # nez
    both([(0.020, 1.672, -0.136), (0.038, 1.642, -0.128), (0.035, 1.600, -0.118), (0.052, 1.560, -0.090)], 0.0085)         # plis de la bouche
    both([(0.080, 1.690, -0.086), (0.070, 1.630, -0.088), (0.040, 1.585, -0.110), (0.0, 1.574, -0.126)], 0.0105)           # mâchoire
    both([(0.092, 1.750, -0.060), (0.086, 1.660, -0.066), (0.064, 1.570, -0.066), (0.060, 1.490, -0.050)], 0.0105)
    briar.stem([(-0.040, 1.626, -0.118), (-0.018, 1.638, -0.138), (0, 1.633, -0.143), (0.018, 1.638, -0.138), (0.040, 1.626, -0.118)], 0.0070, 0.0060, 11, 5, 0)
    briar.stem([(0.036, 1.618, -0.118), (0.014, 1.607, -0.138), (-0.014, 1.606, -0.138), (-0.036, 1.618, -0.118)], 0.0078, 0.0062, 11, 5, 0)
    for k in range(7):                                                            # brins du fond et du cou
        x = -0.075 + 0.025 * k
        briar.stem([(x * 0.8, 1.44, -0.060), (x * 1.1, 1.545, -0.102 + 5 * x * x), (x * 0.8 + 0.012 * math.sin(k * 2), 1.60, -0.116 + 6 * x * x), (x * 1.1, 1.67, -0.110 + 6 * x * x)], 0.0085, 0.0060, 10, 4, 0)


def antlers(briar, solid):
    """Deux ramures de ronce qui percent la barbute : tronc, tige torsadée et andouillers."""
    for s, seed, high in ((1, 3, 0.86), (-1, 8, 1.0)):
        g = random.Random(seed)
        up = lambda y: 1.90 + (y - 1.90) * high
        main = [(s * 0.040, 1.815, 0.016), (s * 0.104, 1.880, 0.012), (s * 0.182, 1.936, 0.030), (s * 0.262, up(2.020), 0.052), (s * 0.312, up(2.150), 0.040), (s * 0.300, up(2.290), 0.004), (s * 0.238, up(2.410), -0.046)]
        line = P, N, T_ = briar.stem(main, 0.0290, 0.0050, 22, 6, 0.036, 0.030)
        w = np.linspace(0, 1, 22)
        _, n, b = L.frames(P)
        r = (0.0290 + (0.0050 - 0.0290) * w) * 1.12
        for phase, turn_, thick in ((0.0, 13.0, 0.0105), (2.6, -9.0, 0.0085)):
            briar.stem(P + (np.cos(phase + w * turn_)[:, None] * n + np.sin(phase + w * turn_)[:, None] * b) * r[:, None], thick, 0.0028, 20, 4, 0.070, 0.017)
        for q, way, ln, rr in ((0.24, (-s * 0.05, 0.75, -0.80), 0.190, 0.0170), (0.40, (s * 0.10, 1.0, 0.30), 0.200, 0.0160), (0.55, (-s * 0.62, 0.95, -0.25), 0.190, 0.0145), (0.70, (s * 0.25, 0.90, -0.70), 0.150, 0.0115), (0.84, (-s * 0.85, 0.75, 0.10), 0.120, 0.0090)):
            k = int(q * 21)
            d = L.unit(way)
            bend = np.array([-s * 0.020, 0.024, -0.012]) * g.uniform(0.7, 1.4)
            tine = briar.stem([P[k], P[k] + d * ln * 0.45 + bend, P[k] + d * ln * 0.92 + (0, ln * 0.26, 0)], rr, 0.0024, 9, 5, 0.044, 0.020)
            if g.random() < 0.70:
                briar.hip(tine[0][-1], tine[2][-1] + (0, -0.3, 0), 0.0125)
            briar.leaf(tine, (0.52,), 0.064, 3)
        briar.leaf(line, (0.24, 0.40, 0.60, 0.80), 0.074, 5)
        for k in range(3):                                                        # nœud de tiges au pied de la corne
            a = k * 2.1
            at = np.array([s * (0.100 + 0.010 * k), 1.868 + 0.006 * k, 0.010])
            briar.stem([at + (s * 0.020 * math.sin(q + a), 0.034 * math.cos(q + a), 0.044 * math.sin(q + a + 0.5)) for q in np.linspace(0, 4.6, 8)], 0.0110, 0.0060, 12, 4, 0.060, 0.016)


def build_body():
    print('tôle', flush=True)
    steel, armour = build_steel()
    helm, skin = build_helm()
    print('drap', flush=True)
    sc = 0.0062
    cape_ = C.Sheath(0.16, 1.50, lambda Y, Q: C.oval(Y, Q, CAPE) + C.drape(Y, Q, 1.44, 0.20, 17, 0.056, 9, start=0.55, hollow=0.10))
    cape = L.Field(L.ticks(-0.50, 0.50, sc), L.ticks(0.14, 1.50, sc), L.ticks(-0.06, 0.50, sc))

    def rags(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        a = np.arctan2(X, -Z)
        p = np.stack([X.ravel(), Y.ravel() * 0.35, Z.ravel()], 1)
        n = L.pmap(lambda q: L.fbm(q, 13, 3, 5), p).reshape(X.shape)
        n2 = L.pmap(lambda q: L.fbm(q, 40, 2, 6), p).reshape(X.shape)
        low = 0.245 + 0.150 * n + 0.022 * n2 + 0.05 * np.abs(np.sin(a * 6))
        side = (1.74 + 0.07 * n + 0.10 * np.clip(0.9 - Y, 0, 1) - np.abs(a)) * 0.30
        q = np.stack([X.ravel(), Y.ravel() * 0.55, Z.ravel()], 1)
        d1, _, k = L.pmap(lambda v: L.cells(v, 7.5, 9), q)
        hole = ((0.38 * np.clip((k - 0.80) / 0.20, 0, 1) - d1) * 0.13).reshape(X.shape) + 0.006 * n2
        hole = np.where(Y < 0.95, hole, -1.0)
        return np.maximum(np.maximum(low - Y, side), np.maximum(hole, Y - 1.462)).astype(F)
    C.shell(cape, cape_, 0.0105, (-0.50, 0.14, -0.06), (0.50, 1.50, 0.50), 0.003, rags)
    solid = C.Union(steel, helm)
    back = C.Union(steel, cape)
    briar, woven = B.Briar(5), B.Briar(6, 'ronce_visage')
    dark, brass, roses, heart, small, eyes = (L.Kitbag() for _ in range(6))
    print('ronces', flush=True)
    face(woven, dark)
    for s in (-1, 1):
        K.ball(eyes, 'lueur_oeil', (s * EYES[0], EYES[1], EYES[2]), 0.0142, (s * 0.10, -0.05, -1), 7, 12)
    antlers(briar, helm)
    # cœur : une rose de braise dans la cage de ronces
    a0 = HOLE[0]
    out = np.array([math.sin(a0), 0, -math.cos(a0)])
    centre = np.array([out[0] * 0.122, HOLE[1] - 0.005, out[2] * 0.140])
    B.rose(heart, 'lueur_petale', centre, out + (0, 0.10, 0), 0.080, 4, ((1.0, 6, 1.22), (0.78, 5, 0.86), (0.56, 4, 0.48)), sepals=False)
    K.ball(dark, 'lueur_fond', centre - out * 0.085, 0.120, out, 7, 14, 0.55)
    side = np.array([math.cos(a0), 0, math.sin(a0)])
    g = random.Random(21)
    for k, x in enumerate((-0.105, -0.078, -0.050, 0.046, 0.074, 0.104, -0.020, 0.022)):   # barreaux de la cage
        deep = 0.030 if k < 6 else -0.075
        bow = 0.048 * (1 - abs(x) / 0.11) + deep
        c = centre + side * x
        briar.stem([c + (0, -0.215, 0) - out * 0.02 + side * g.uniform(-0.03, 0.03), c + (0, -0.105, 0) + out * bow + side * g.uniform(-0.014, 0.014), c + (0, 0.010, 0) + out * bow * 1.15, c + (0, 0.115, 0) + out * bow + side * g.uniform(-0.014, 0.014), c + (0, 0.205, 0) - out * 0.03 + side * g.uniform(-0.03, 0.03)], g.uniform(0.0085, 0.0120), None, 11, 4, 0.050, 0.017)
    # tiges qui sortent de la brèche et courent sur la tôle
    runs = [
        [(-0.150, 1.300, -0.200), (-0.055, 1.372, -0.200), (0.060, 1.392, -0.196), (0.165, 1.436, -0.120), (0.215, 1.500, -0.030)],
        [(-0.040, 1.120, -0.225), (0.050, 1.055, -0.215), (0.150, 1.050, -0.170), (0.232, 1.110, -0.060), (0.250, 1.200, 0.060)],
        [(-0.120, 1.090, -0.190), (-0.170, 0.985, -0.130), (-0.120, 0.880, -0.175), (0.010, 0.820, -0.215), (0.130, 0.790, -0.190), (0.235, 0.760, -0.090)],
        [(-0.180, 1.230, -0.170), (-0.262, 1.260, -0.070), (-0.290, 1.350, 0.010), (-0.330, 1.440, -0.020)],
        [(-0.165, 1.150, -0.165), (-0.232, 1.080, -0.060), (-0.222, 1.000, 0.060), (-0.150, 0.930, 0.140)],
        [(0.120, 1.440, -0.140), (0.165, 1.520, -0.080), (0.150, 1.590, 0.020), (0.060, 1.612, 0.130), (-0.060, 1.600, 0.130), (-0.158, 1.560, 0.030), (-0.130, 1.520, -0.110)],
        [(0.240, 1.440, -0.080), (0.330, 1.560, -0.050), (0.440, 1.500, -0.080), (0.470, 1.400, -0.100)],
    ]
    lines = [briar.stem(r, 0.0125 if k < 3 else 0.0105, 0.0050, 23, 5, 0.042, 0.021, solid) for k, r in enumerate(runs)]
    for k, line in enumerate(lines):
        briar.leaf(line, (0.36, 0.64, 0.92) if k != 5 else (0.25, 0.5, 0.75), 0.062, 5, solid=solid)
    # l'épaule gauche n'est plus qu'un nœud de tiges
    knot = np.array([-0.372, 1.458, -0.006])
    for k in range(11):
        n = L.unit((g.gauss(0, 1), g.gauss(0, 0.8), g.gauss(0, 1)))
        u = L.unit(np.cross(n, (0.3, 0.9, 0.2)))
        w = np.cross(n, u)
        r = np.array([0.132, 0.086, 0.126]) * g.uniform(0.80, 1.04)
        a1 = g.uniform(3.6, 5.6)
        a2 = g.uniform(0, 6)
        briar.stem([knot + r * (u * math.cos(a2 + a1 * q) + w * math.sin(a2 + a1 * q)) for q in np.linspace(0, 1, 9)], g.uniform(0.0100, 0.0165), None, 15, 5, 0.052, 0.024)
    K.ball(dark, 'ombre', knot, 0.092, (0, 1, 0), 6, 10, 0.80)
    # tiges qui grimpent dans la cape
    for k, (x, y0, y1) in enumerate(((-0.24, 0.42, 1.42), (-0.10, 0.34, 1.40), (0.05, 0.50, 1.44), (0.20, 0.38, 1.40), (0.29, 0.62, 1.36))):
        way = [(x + 0.055 * math.sin(q * 5 + k * 1.7) - x * 0.25 * q, y1 + (y0 - y1) * q) for q in np.linspace(0, 1, 7)]
        pts = [back.back(px, py) for px, py in way]
        pts = [p + (0, 0, 0.006) for p in pts if p is not None]
        line = briar.stem(pts, 0.0105, 0.0040, 21, 4, 0.052, 0.018, cape, 0.006)
        briar.leaf(line, (0.12, 0.30, 0.48, 0.68, 0.92), 0.066, 5, solid=cape)
    # roses
    bloom = lambda at, n, r, seed, small_=False: B.rose(roses, 'petale', at, n, r, seed, ((1.0, 5, 1.20), (0.66, 4, 0.66)) if small_ else ((1.0, 6, 1.28), (0.76, 5, 0.90), (0.52, 4, 0.50)), rows=3 if small_ else 4, cols=3 if small_ else 4)
    bloom((-0.418, 1.520, -0.118), (-0.45, 0.45, -0.80), 0.082, 3)
    bloom((-0.300, 1.556, -0.062), (0.05, 0.80, -0.60), 0.056, 6)
    bloom((-0.470, 1.452, -0.030), (-1.0, 0.15, -0.20), 0.052, 9, True)
    bloom(np.array([0.118, 1.838, -0.052]), (0.80, 0.35, -0.60), 0.052, 5)
    bloom(solid.front(0.062, 1.392) + (0, 0, -0.012), (0.10, 0.25, -1.0), 0.046, 7, True)
    bloom(solid.front(0.150, 0.800) + (0, 0, -0.012), (0.35, 0.10, -1.0), 0.044, 8, True)
    for x, y, r, seed in ((-0.150, 1.330, 0.064, 11), (0.060, 1.120, 0.056, 12), (0.215, 1.310, 0.050, 13), (-0.215, 0.880, 0.050, 14), (0.150, 0.700, 0.046, 15)):
        p = back.back(x, y)
        bloom(p + (0, 0, 0.012), (x * 0.8, 0.15, 1.0), r, seed, r < 0.060)
    # fruits qui luisent, au bout de petites branches
    for x, y, front in ((-0.215, 1.355, 1), (0.120, 1.045, 1), (0.250, 0.770, 1), (-0.200, 0.900, 1), (0.215, 1.455, 1), (-0.250, 1.100, 0), (0.000, 0.860, 0), (0.240, 0.980, 0), (-0.060, 0.560, 0), (0.120, 1.400, 0), (-0.300, 0.640, 0)):
        p = solid.front(x, y) if front else back.back(x, y)
        if p is not None:
            z = -1.0 if front else 1.0
            for q in range(2 if front else 1):
                briar.hip(p + (0.012 * q, 0.006 * q, 0), (x * 1.5 + 0.7 * q - 0.35, -0.55, z * 0.9), 0.0092)
    # tassettes, pan de tabard, ceinture
    print('plaques', flush=True)
    for s in (-1, 1):
        rows = []
        for u in np.linspace(0, 1, 6):
            row = []
            for v in np.linspace(-1, 1, 7):
                w = 0.088 * (1 - 0.10 * u)
                y = 0.735 - 0.235 * u * (1 - 0.16 * v * v)
                x = s * 0.146 + v * w
                z = -(0.216 + 0.040 * u) + 0.040 * v * v + 0.10 * max(abs(x) - 0.12, 0) - 0.012 * math.exp(-(v / 0.10) ** 2)
                row.append((x, y, z))
            rows.append(row)
        R.plate(small, 'rouille_plaque', np.array(rows), 0.006, 0.0055, shift=0.0 if s > 0 else 0.26)
        for v in (-0.5, 0.5):                                                       # courroies
            x = s * 0.146 + v * 0.088
            top = armour.point(0.790, math.atan2(x, 0.21), 0.008)
            L.tube(small, 'cuir', [top, (top + (x, 0.735, -0.226)) / 2 + (0, 0, -0.010), (x, 0.715, -0.238)], [0.0105] * 3, 4, flat=0.35, up=np.broadcast_to(np.array([0, 0, -1.0]), (3, 3)))
            K.dome(small, 'metal_laiton', (x, 0.712, -0.242), (0, 0.1, -1), 0.0085, 0.6, 7)
    flap(small, armour)
    opening = []                                                                    # bordure de laiton de la barbute
    for s in (1, -1):
        half = [(0.0685, 1.530), (0.0620, 1.600), (0.0565, 1.655), (0.0570, 1.684), (0.066, 1.696), (0.085, 1.702), (0.0970, 1.718), (0.0985, 1.752), (0.090, 1.775), (0.060, 1.780), (0.030, 1.776), (0.013, 1.766), (0.0055, 1.742), (0.0, 1.716)]
        opening.append([(s * x, y) for x, y in half])
    contour = opening[0] + opening[1][::-1][1:]
    pts = []
    for x, y in L.spline(np.array([(x, y, 0) for x, y in contour]), 64)[:, :2]:
        p = skin.point(y, math.asin(max(-0.95, min(0.95, x / 0.165))), 0.0045)
        pts.append((x, y, p[2]))
    L.tube(brass, 'metal_laiton', K.smooth_line(np.array(pts), 1), 0.0050, 5, up=(0, 0, -1.0))
    print('allègement', flush=True)
    tole = steel.object('cuirasse', 'rouille_cuirasse', 6300, lambda p: np.where((p[:, 2] < 0) & (p[:, 1] > 0.95), 0.7, 1.0), keep_largest=False)
    R.crumbs(tole)
    casque = helm.object('barbute', 'rouille_casque', 3000, lambda p: np.where(p[:, 2] < -0.03, 0.55, 1.0), keep_largest=False)
    R.crumbs(casque)
    drap = cape.object('cape', 'drap_cape', 3600, keep_largest=False)
    R.crumbs(drap)
    corps = [tole, casque, drap] + briar.objects('ronces') + woven.objects('visage') + roses.objects('roses', 60, fix=False) + heart.objects('coeur', 60, fix=False) + dark.objects('fond', 80) + brass.objects('bordure', 60) + small.objects('atours', 50, fix=False) + eyes.objects('yeux', 85)
    return corps, dict(steel=steel, armour=armour, skin=skin, cape=cape_, heart=centre)


def flap(bag, armour):
    """Pan de tabard entre les jambes, devant, déchiré du bas."""
    g = random.Random(6)
    rows, S = [], []
    cols = np.linspace(-1, 1, 7)
    cut = [g.uniform(-0.05, 0.05) - 0.05 * (k % 2) for k in range(7)]
    for u in np.linspace(0, 1, 11):
        w = 0.074 + 0.010 * u
        rows.append([(v * w, 0.790 - (0.420 + cut[k]) * u, -(0.205 + 0.018 * u + 0.012 * math.sin(v * 5.0 + 2.0 * u) * (0.3 + u))) for k, v in enumerate(cols)])
        S.append([(0.420 + c) * u for c in cut])
    B.sheet(bag, 'drap_pan', np.array(rows), np.array(S), cols * 0.080, 0.004)


# =============================================================================
# Bras et jambes
# =============================================================================

def build_arm():
    print('bras', flush=True)
    f = L.Field(L.ticks(-0.140, 0.140, 0.0032 * STEP), L.ticks(-0.840, 0.120, 0.0032 * STEP), L.ticks(-0.150, 0.180, 0.0032 * STEP))
    f.path([(0, -0.640, -0.003), (0, -0.590, -0.001), (0, -0.500, 0.004)], [0.044, 0.050, 0.076], 0.006, 16)
    f.path([(0, -0.555, 0.001), (0, -0.480, 0.004)], [0.041, 0.074], 0.004, 8, 'cut')
    f.path([(0, -0.370, 0.014), (0, -0.440, 0.008), (0, -0.570, 0.001)], [0.060, 0.066, 0.046], 0.006, 16)
    f.ell((0, 0.004, 0), (0.094, 0.092, 0.096), 0.01)
    f.path([(0, -0.020, 0), (0, -0.170, 0.004), (0, -0.320, 0.014)], [0.084, 0.074, 0.060], 0.010, 18)
    for k in range(4):                                                         # lames qui se couvrent
        y = -0.060 - 0.052 * k
        f.path([(0, y, 0.002 + 0.002 * k), (0, y - 0.050, 0.003 + 0.002 * k)], [0.086 - 0.004 * k, 0.0945 - 0.004 * k], 0.002, 4)
    f.ell((0, -0.350, 0.020), (0.074, 0.060, 0.078), 0.004)                    # cubitière à pointe
    f.path([(0, -0.352, 0.070), (0, -0.340, 0.158)], [0.030, 0.002], 0.010, 8)
    for s in (-1, 1):
        f.path([(s * 0.070, -0.300, 0.004), (s * 0.090, -0.350, -0.004), (s * 0.070, -0.402, 0.004)], [0.010, 0.022, 0.010], 0.006, 14, flat=((1, 0, 0), 0.5))
        f.stroke([(s * 0.099, -0.306, -0.002), (s * 0.101, -0.350, -0.006), (s * 0.099, -0.396, -0.002)], 0.006, 0.004, 0.002, n=12)
    grip = R.fist(f, 0.0190, 0.0205)
    f.path([(0, -0.600, -0.002), (0, -0.655, -0.010)], [0.040, 0.045], 0.012, 6)
    for p, o in R.knuckles(grip):
        f.ell(p - o * 0.004, (0.0135, 0.0135, 0.0135), 0.002)
    f.lumps([((0.060 * math.sin(a), -0.470, 0.004 - 0.066 * math.cos(a)), 0.0075, 0.0036) for a in np.linspace(0, math.tau, 9)] + [((0.092 * math.sin(a), -0.092, 0.002 - 0.092 * math.cos(a)), 0.0080, 0.0038) for a in np.linspace(0, math.tau, 9)])
    f.push(lambda p, n: 0.0010 * L.fbm(p, 40, 3, 5) - 0.0036 * L.step(0.32, 0.10, L.cells(p, 48, 6)[0]) * (L.cells(p, 48, 6)[2] > 0.80))
    arm = f.object('bras', 'rouille_bras', 3000, lambda p: np.where(p[:, 1] < -0.62, 0.55, 1.0))
    briar = B.Briar(31)
    roses = L.Kitbag()

    def coil(y0, y1, turns, start, r, n, **more):
        pts = []
        for q in np.linspace(0, 1, n):
            p = f.around(y0 + (y1 - y0) * q, start + math.tau * turns * q, (0.0, 0.004))
            if p is not None:
                pts.append(p)
        return briar.stem(pts, r, r * 0.55, n + 6, 5, solid=f, **more)
    one = coil(0.020, -0.590, 2.6, 0.4, 0.0110, 40, prick=0.045, size=0.021)
    two = coil(-0.060, -0.545, -1.9, 2.2, 0.0070, 30, prick=0.055, size=0.016)
    briar.leaf(one, (0.10, 0.26, 0.42, 0.60, 0.78), 0.056, 5, solid=f)
    briar.leaf(two, (0.30, 0.80), 0.050, 3, solid=f)
    p = f.around(-0.418, 0.15, (0.0, 0.004))
    B.rose(roses, 'petale', p + (0, 0, -0.010), (0.1, 0.25, -1.0), 0.040, 4, ((1.0, 5, 1.20), (0.66, 4, 0.66)), rows=3, cols=3)
    for a, y in ((0.9, -0.20), (3.6, -0.27), (5.2, -0.50)):
        q = f.around(y, a, (0.0, 0.004))
        briar.hip(q, (math.sin(a), -0.6, -math.cos(a)), 0.0088)
    return [arm] + briar.objects('ronces_bras') + roses.objects('roses_bras', 60, fix=False)


def build_leg():
    print('jambe', flush=True)
    f = L.Field(L.ticks(-0.130, 0.130, 0.0034 * STEP), L.ticks(-0.870, 0.050, 0.0034 * STEP), L.ticks(-0.330, 0.150, 0.0034 * STEP))
    f.path([(0, 0.02, 0), (0, -0.180, -0.004), (0, -0.340, -0.006)], [0.082, 0.086, 0.074], 0.02, 16)
    f.path([(0, -0.430, -0.006), (0, -0.540, 0.012), (0, -0.680, 0.010), (0, -0.790, 0.006)], [0.069, 0.078, 0.058, 0.050], 0.01, 24)
    f.path([(0, -0.470, -0.074), (0, -0.600, -0.062), (0, -0.745, -0.042)], [0.008, 0.0115, 0.008], 0.008, 16)
    for k in range(3):                                                          # lames de la cuisse
        y = -0.225 - 0.046 * k
        f.path([(0, y, -0.004), (0, y - 0.044, -0.005)], [0.082 - 0.003 * k, 0.0900 - 0.003 * k], 0.002, 4)
    f.ell((0, -0.402, -0.024), (0.079, 0.062, 0.076), 0.004)
    f.path([(0, -0.402, -0.080), (0, -0.388, -0.160)], [0.026, 0.002], 0.010, 8)                              # pointe du genou
    for s in (-1, 1):
        f.path([(s * 0.074, -0.352, 0.006), (s * 0.094, -0.402, 0.000), (s * 0.074, -0.452, 0.006)], [0.010, 0.024, 0.010], 0.006, 14, flat=((1, 0, 0), 0.5))
    f.path([(0.080 * math.sin(a) + 0, -0.468, -0.004 - 0.080 * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0080, 0.004, 64)
    f.ell((0, -0.806, 0.034), (0.046, 0.048, 0.048), 0.012)
    f.path([(0, -0.788, 0.010), (0, -0.792, -0.060), (0, -0.806, -0.130), (0, -0.818, -0.196), (0, -0.829, -0.268)], [0.050, 0.057, 0.053, 0.037, 0.007], 0.010, 30, flat=((0, 1, 0), 0.82))
    for k, z in enumerate((-0.060, -0.092, -0.124, -0.156)):
        w = 0.060 - 0.004 * k
        f.stroke(f.line([(-w, -0.835, z + 0.024), (-w * 0.7, -0.785, z + 0.006), (0, -0.750 - 0.012 * k, z), (w * 0.7, -0.785, z + 0.006), (w, -0.835, z + 0.024)], 18), 0.0080, 0.0050, 0.0026, taper=0.2)
    f.shape(lambda X, Y, Z: -(Y - F(R.SOLE)), (-0.2, -0.90, -0.35), (0.2, -0.80, 0.2), 0.003, 'keep')
    f.push(lambda p, n: 0.0011 * L.fbm(p, 36, 3, 5) - 0.0038 * L.step(0.32, 0.10, L.cells(p, 44, 6)[0]) * (L.cells(p, 44, 6)[2] > 0.80))
    leg = f.object('jambe', 'rouille_jambe', 2500)
    L.cull(leg, lambda p: p[:, 1] > 0.0)
    briar = B.Briar(41)
    pts = [f.around(-0.300 - 0.470 * q, 1.0 + math.tau * 2.1 * q, (0.0, 0.004)) for q in np.linspace(0, 1, 34)]
    line = briar.stem([p for p in pts if p is not None], 0.0070, 0.0135, 38, 5, 0.046, 0.021, f)
    briar.leaf(line, (0.14, 0.34, 0.55, 0.78), 0.054, 5, solid=f)
    q = f.around(-0.560, 0.5, (0.0, 0.004))
    briar.hip(q, (0.5, -0.5, -0.8), 0.0090)
    return [leg] + briar.objects('ronces_jambe')


# =============================================================================
# Peinture
# =============================================================================

def rusted(t, seed=0, sound=0.25, moss=0.04, edges=True):
    """Tôle rongée : rouille de plusieurs âges en croûtes, piqûres, restes d'acier, coulées."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 5.0, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 21, 4, seed + 2), P)
    g = L.pmap(lambda p: L.gnoise(p * 310, seed + 3), P) * t.fine(0.0032)
    k = 0.48 + 0.55 * a + 0.42 * b
    c = L.mix((30, 19, 17), (78, 42, 27), L.step(0.05, 0.55, k))
    c = L.mix(c, (108, 59, 35), L.step(0.52, 0.92, k) * 0.85)
    c = L.mix(c, (146, 98, 58), L.step(0.86, 1.18, k + 0.12 * g) * 0.50)
    c = c * (1 + 0.15 * g)[:, None]
    q = P + 0.010 * np.stack([L.pmap(lambda p, j=j: L.fbm(p, 60, 2, seed + 4 + j), P) for j in range(3)], 1)
    e1, e2, w = L.pmap(lambda p: L.cells(p, 28, seed + 7), q)
    crust = (w > 0.45) * L.step(0.015, 0.075, e2 - e1)
    d1, _, v = L.pmap(lambda p: L.cells(p, 95, seed + 8), P)
    pit = L.step(0.36, 0.10, d1) * (v > 0.52)
    c = c * (1 - 0.42 * pit)[:, None]
    c = L.mix(c, c * 1.18, crust * 0.7)
    h = 0.0011 * crust - 0.0011 * pit + 0.0004 * b + 0.0002 * g
    # l'acier qui tient encore, surtout sur les bosses
    s = L.step(0.10, 0.36, L.pmap(lambda p: L.fbm(p, 7.5, 4, seed + 9), P) - 0.36 + sound + np.clip(t.C1, -150, 220) * 0.0010 * edges) * (1 - 0.7 * pit)
    bare = L.mix((40, 41, 45), (122, 121, 120), np.clip(0.42 + 0.6 * a + 0.3 * b + 0.25 * t.U, 0, 1))
    c = L.mix(c, bare, s * 0.88)
    h = h * (1 - 0.6 * s)
    run = L.pmap(lambda p: L.fbm(p, np.array([42, 3.2, 42], F), 3, seed + 10), P)
    c = L.mix(c, (62, 30, 20), L.step(0.08, 0.50, run) * L.step(0.6, -0.4, t.U) * 0.55)
    if edges:                                                                  # tôle mince : courbure sans valeur
        c = L.mix(c, (20, 14, 13), np.clip(L.step(-14, -170, t.C1) * 0.65 + L.step(-6, -55, t.C2) * 0.35 + L.step(0.70, 0.30, t.O) * 0.40, 0, 0.92))
        c = L.mix(c, (176, 160, 140), L.step(90, 300, t.C1) * 0.45)
    if moss:
        c, h = M.mossy(t, c, h, (62, 76, 34), moss, seed + 13, up=0.45, thick=0.0016)
    return c, h


def crimson(t, seed=0, long_=1.0):
    """Tabard cramoisi passé, semé de roses d'or presque effacées."""
    c, h = C.cloth(t, (62, 10, 16), (128, 26, 30), seed, worn=(1.35, 12), dust=(92, 70, 52), fold=1.2)
    return c, h


def roseate(x, y, r):
    """Petite rose héraldique à cinq lobes : part couverte (0 à 1)."""
    d, a = np.hypot(x, y), np.arctan2(x, y)
    edge = r * (0.74 + 0.26 * np.cos(5 * a))
    ring_ = L.step(0.10, 0.05, np.abs(d / r - 0.34))
    return np.clip(L.step(1.05, 0.90, d / edge) - 0.75 * ring_, 0, 1)


def main():
    corps, info = build_body()
    bras = build_arm()
    jambe = build_leg()
    zero = lambda t: np.zeros(len(t), F)
    heart = info['heart'].astype(F)

    def warmed(t, c, reach=0.26, much=0.75):
        """La lueur du cœur sur ce qui l'entoure."""
        d = np.linalg.norm(t.P - heart, axis=1)
        v = L.unit(heart - t.P).astype(F)
        facing = np.clip((t.N * v).sum(1) * 0.7 + 0.5, 0, 1)
        return L.mix(c, np.asarray(GLEAM, F) + c * 0.55, L.step(reach, 0.07, d) * facing * much)

    def cuirasse(t):
        c, h = rusted(t, 2, 0.56, 0.05)
        # filets gravés le long de l'encolure et du plastron, dorure presque partie
        a, r, r0 = info['armour'].polar(t.P)
        y = t.P[:, 1]
        line = np.maximum(L.step(0.0036, 0.0018, np.abs(y - 1.436)), L.step(0.0036, 0.0018, np.abs(y - 0.990)))
        line = np.maximum(line, L.step(0.0034, 0.0016, np.abs(np.abs(a) * 0.2 - 0.034 - 0.10 * np.clip(y - 1.1, 0, 1))) * (y > 1.0) * (y < 1.43)) * (np.abs(r - r0) < 0.02)
        gilt = L.step(-0.15, 0.10, L.pmap(lambda p: L.fbm(p, 28, 3, 44), t.P))
        c, h = L.mix(c, (150, 108, 48), line * gilt * 0.75), h - 0.0010 * line
        return warmed(t, c), h

    def casque(t):
        c, h = rusted(t, 5, 0.54, 0.05)
        inside = t.P[:, 2] < -0.05
        glow_ = np.minimum(np.linalg.norm(t.P - np.array((EYES[0], EYES[1], EYES[2]), F), axis=1), np.linalg.norm(t.P - np.array((-EYES[0], EYES[1], EYES[2]), F), axis=1))
        return L.mix(c, np.asarray(GLEAM, F) + c * 0.4, L.step(0.060, 0.020, glow_) * inside * 0.55), h

    def cape(t):
        c, h = crimson(t, 3)
        sheath = info['cape']
        s = sheath.behind(t.P)
        dx, dy, k = C.scatter(s, t.P[:, 1], 8.5, 4, 0.10)
        on = roseate(dx, dy, 0.030) * (t.P[:, 1] < 1.40)
        worn = L.step(-0.10, 0.25, L.pmap(lambda p: L.fbm(p, 15, 3, 9), t.P))
        c, h = C.gold(t, c, h, on * worn * 0.75, 5, (92, 60, 28), (186, 144, 80), rise=0.0007)
        low = L.step(0.80, 0.25, t.P[:, 1] + 0.12 * L.pmap(lambda p: L.fbm(p, 9, 3, 11), t.P))
        return L.mix(c, (44, 30, 24), low * 0.55), h

    def pan(t):
        q = t
        c, h = crimson(q, 6)
        dx, dy = t.V, np.mod(t.S - 0.09, 0.115) - 0.0575
        on = roseate(dx, dy, 0.034)
        edge = L.step(0.0040, 0.0020, np.abs(np.abs(t.V) - 0.066))
        c, h = C.gold(t, c, h, np.maximum(on * 0.8, edge * 0.8), 7, (92, 60, 28), (192, 150, 84), rise=0.0007)
        return L.mix(c, (44, 30, 24), L.step(0.24, 0.42, t.S) * 0.55), h

    def plaque(t):
        c, h = rusted(t, 9, 0.56, 0.0, edges=False)
        v = np.abs(t.V)
        line = L.step(0.0030, 0.0014, np.abs(v - 0.066))
        s = np.mod(t.S, 0.26)
        dx, dy = t.V, s - 0.115
        on = roseate(dx, dy, 0.040)
        gilt = L.step(-0.20, 0.10, L.pmap(lambda p: L.fbm(p, 30, 3, 45), t.P))
        c = L.mix(c, (150, 108, 48), np.maximum(line, on) * gilt * 0.70)
        return c, h + 0.0014 * on - 0.0010 * line

    def ember(t):
        n = L.fbm(t.P, 70, 3, 3)
        return L.mix(*EMBER, L.step(-0.45, 0.45, n)), zero(t)

    def throat(t):
        """Fond du casque : noir, rougi par les braises derrière les yeux et la bouche."""
        d = np.min([np.linalg.norm((t.P - np.array(q, F)) * np.array([1, 1, 0.4], F), axis=1) / r for q, r in (((0.046, 1.728, -0.09), 0.046), ((-0.046, 1.728, -0.09), 0.046), ((0, 1.618, -0.09), 0.060), ((0, 1.55, -0.08), 0.070), (heart, 0.118))], 0)
        n = L.pmap(lambda p: L.fbm(p, 38, 3, 4), t.P)
        k = L.step(1.0, 0.05, d + 0.35 * n)
        return L.mix(L.mix((3, 2, 2), (92, 14, 6), L.step(0.0, 0.6, k)), (236, 88, 26), L.step(0.55, 1.0, k)), zero(t)

    recipes = {
        'rouille_cuirasse': cuirasse, 'rouille_casque': casque, 'drap_cape': cape,
        'rouille_bras': lambda t: rusted(t, 12, 0.52, 0.04), 'rouille_jambe': lambda t: rusted(t, 15, 0.48, 0.07),
        'ombre': lambda t: (L.mix((10, 7, 7), (44, 28, 20), L.step(0.1, 0.7, L.pmap(lambda p: L.ridges(p, np.array([40, 16, 40], F), 2, 3), t.P)) * 0.8), zero(t)),
        'rouille_plaque': plaque, 'lueur_fond': throat,
    }
    swatches = {
        'ronce': T.Swatch(lambda t: B.stem_paint(t, seed=3), 0.328, math.tau * B.REF, 1.5, wrap=True, lie='across'),
        'ronce_visage': T.Swatch(lambda t: B.stem_paint(t, ((58, 26, 17), (142, 78, 44)), (112, 78, 38), (156, 58, 30), 5), 0.328, math.tau * B.REF, 1.5, wrap=True, lie='across'),
        'epine': T.Swatch(B.thorn_tile((96, 34, 26), (206, 172, 128)), 0.03, 0.02, 1.2, unit=True),
        'feuille': T.Swatch(M.leaf_tile((22, 34, 18), (70, 92, 40), (116, 124, 66), 4), 0.055, 0.045, 1.6, unit=True),
        'petale': T.Swatch(B.petal_tile(*PETALS, 3), 0.09, 0.09, 1.7, unit=True),
        'lueur_petale': T.Swatch(B.petal_tile((255, 122, 34), (176, 28, 10), (64, 5, 7), 5, 0.1), 0.09, 0.09, 1.7, unit=True, shade=1.0),
        'lueur_oeil': T.Swatch(eye_tile, 0.05, 0.05, 1.0, unit=True, shade=1.0),
        'lueur_fruit': T.Swatch(hip_tile, 0.03, 0.04, 1.0, unit=True, shade=1.0),
        'metal_laiton': T.Swatch(lambda t: C.brass(t, (66, 48, 26), (150, 116, 62), 3, 0.55), 0.30, 0.045, 1.0, wrap=True, lie='across'),
        'cuir': T.Swatch(lambda t: M.leather(t, (44, 28, 20), (86, 56, 36), seed=4), 0.12, 0.08, 0.8, wrap=True),
        'drap_pan': T.Swatch(pan, 0.480, 0.170, 1.3, v0=-0.085),
    }

    def regions(ob, p):
        if ob.name == 'barbute':
            return np.where(p[:, 2] < -0.05, 0, 1)
        if ob.name == 'cuirasse':
            return np.where(p[:, 2] < 0, 0, 1)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'barbute':
            return np.where(p[:, 2] < -0.05, 1.7, 1.2)
        for start, value in (('cuirasse', 1.05), ('cape', 0.85), ('bras', 1.15), ('jambe', 0.9), ('fond', 0.6), ('atours', 1.1)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'chevalier_corps': corps, 'chevalier_bras': bras, 'chevalier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


def eye_tile(u, v):
    """Braise : cœur jaune, bord rouge sombre. v : du regard vers l'arrière."""
    n = L.gnoise(np.stack([np.cos(u * math.tau) * 3, np.sin(u * math.tau) * 3, v * 9], 1).astype(F), 3)
    c = L.mix((255, 214, 120), (255, 88, 20), L.step(0.03, 0.24, v + 0.04 * n))
    return L.mix(c, (96, 8, 6), L.step(0.24, 0.62, v + 0.05 * n))


def hip_tile(u, v):
    """Fruit d'églantier : rouge orangé qui luit, bout sombre."""
    n = L.gnoise(np.stack([np.cos(u * math.tau) * 2, np.sin(u * math.tau) * 2, v * 5], 1).astype(F), 4)
    c = L.mix((255, 104, 30), (206, 20, 12), np.clip(0.4 + 0.5 * n + 0.4 * v, 0, 1))
    return L.mix(c, (60, 10, 8), L.step(0.16, 0.04, v))


# =============================================================================
# Épée
# =============================================================================

def build_sword():
    """Longue épée rouillée et ébréchée ; la sève luit dans la gouttière, une ronce serre la lame."""
    print('épée', flush=True)
    f = L.Field(L.ticks(-0.165, 0.165, 0.0024 * STEP), L.ticks(-0.250, 1.225, 0.0024 * STEP), L.ticks(-0.050, 0.050, 0.0024 * STEP))

    def blade(X, Y, Z):
        y = Y - F(0.14)
        w = np.clip(F(0.0430) - y * F(0.0125), 0.004, 1) * np.clip((F(1.205) - Y) / F(0.150), 0.0, 1) ** F(0.75)
        w = w - F(0.0045) * np.clip(np.sin(Y * F(61)) * np.sin(Y * F(23) + 1) - F(0.45), 0, 1) * 2 - F(0.0014) * np.sin(Y * F(140))
        th = F(0.0120) - np.clip(y, 0, 1.1) * F(0.0045)
        groove = F(0.0052) * np.clip(1 - (X / F(0.0100)) ** 2, 0, 1) * (Y < F(0.900))
        d = (np.abs(X) / np.maximum(w, 0.002) + (np.abs(Z) + groove) / th - 1) * F(0.0105)
        return np.maximum(d, F(0.13) - Y)
    f.shape(blade, (-0.08, 0.120, -0.03), (0.08, 1.225, 0.03), 0.0005)
    f.path([(-0.142, 0.158, 0), (-0.080, 0.128, 0), (0, 0.134, 0), (0.080, 0.128, 0), (0.142, 0.158, 0)], [0.0125, 0.0105, 0.0150, 0.0105, 0.0125], 0.004, 36)
    for s in (-1, 1):
        f.ell((s * 0.146, 0.162, 0), (0.0165, 0.0165, 0.0150), 0.004)
    f.box((0, 0.132, 0), (0.024, 0.019, 0.018), 0.006, 0.006)
    f.path([(0, -0.130, 0), (0, -0.010, 0), (0, 0.118, 0)], [0.0145, 0.0180, 0.0155], 0.003, 16)
    f.ell((0, -0.166, 0), (0.0330, 0.0350, 0.0260), 0.006)
    for k in range(6):
        a = math.tau * k / 6
        f.stroke(f.line([(0.026 * math.cos(a), -0.142, 0.022 * math.sin(a)), (0.034 * math.cos(a), -0.166, 0.027 * math.sin(a)), (0.018 * math.cos(a), -0.194, 0.015 * math.sin(a))], 10), 0.0060, 0.0036, 0.001)
    f.push(lambda p, n: 0.0006 * L.fbm(p, 60, 3, 5) - 0.0024 * L.step(0.32, 0.10, L.cells(p, 60, 6)[0]) * (L.cells(p, 60, 6)[2] > 0.80))
    iron = f.object('epee_fer', 'rouille_epee', 1750)
    glow, roses = L.Kitbag(), L.Kitbag()
    for z in (-1, 1):
        L.tube(glow, 'lueur_seve', [(0, 0.165, z * 0.0074), (0.0012, 0.38, z * 0.0066), (-0.0014, 0.62, z * 0.0056), (0, 0.895, z * 0.0046)], [0.0052, 0.0046, 0.0036, 0.0008], 4, n=12, flat=0.45, up=np.broadcast_to(np.array([1.0, 0, 0]), (12, 3)))
    briar = B.Briar(51)
    pts = []
    for q in np.linspace(0, 1, 46):
        y = 0.105 + 0.760 * q
        a = 0.6 + math.tau * 3.6 * q
        w = 0.050 - 0.012 * q
        pts.append((w * math.cos(a), y, 0.0225 * math.sin(a)))
    line = briar.stem(pts, 0.0095, 0.0036, 44, 4, 0.044, 0.018, f, 0.006)
    briar.leaf(line, (0.10, 0.34, 0.62, 0.90), 0.046, 3, solid=f)
    grip_ = [(0.0185 * math.cos(a), y, 0.0185 * math.sin(a)) for y, a in zip(np.linspace(-0.110, 0.112, 20), np.linspace(0, math.tau * 2.2, 20))]
    briar.stem([(0.03, -0.150, 0.01)] + grip_[:3], 0.0050, 0.0040, 9, 4, 0)
    for z in (-1, 1):
        B.rose(roses, 'petale', (0.004 * z, 0.140, z * 0.020), (0.1, 0.3, z), 0.036, 3 + z, ((1.0, 5, 1.20), (0.66, 4, 0.66)), rows=3, cols=3)

    def fer(t):
        c, h = rusted(t, 21, 0.58, 0.0)
        x, y, z = t.P.T
        c = L.mix(c, np.asarray(GLEAM, F) + c * 0.5, L.step(0.020, 0.006, np.abs(x)) * (y > 0.15) * (y < 0.92) * 0.60)
        hold = (y > -0.125) & (y < 0.112)
        ph = np.mod(y / 0.021 + np.arctan2(x, z) / math.tau, 1)
        lap = L.step(0.0, 0.12, ph) * (1 - 0.4 * L.step(0.6, 1.0, ph))
        c = L.mix(c, np.asarray((74, 44, 30), F) * (0.45 + 0.65 * lap)[:, None], hold.astype(F))
        return c, h * (1 - hold) + 0.0022 * lap * hold
    recipes = {'rouille_epee': fer, 'lueur_seve': lambda t: (L.mix((206, 24, 12), (255, 140, 44), L.step(-0.4, 0.4, L.fbm(t.P, 34, 3, 5))), np.zeros(len(t), F))}
    swatches = {
        'ronce': T.Swatch(lambda t: B.stem_paint(t, seed=3), 0.328, math.tau * B.REF, 1.6, wrap=True, lie='across'),
        'epine': T.Swatch(B.thorn_tile((96, 34, 26), (206, 172, 128)), 0.03, 0.02, 1.2, unit=True),
        'feuille': T.Swatch(M.leaf_tile((22, 34, 18), (70, 92, 40), (116, 124, 66), 4), 0.055, 0.045, 1.6, unit=True),
        'petale': T.Swatch(B.petal_tile(*PETALS, 3), 0.09, 0.09, 1.4, unit=True),
        'lueur_fruit': T.Swatch(hip_tile, 0.03, 0.04, 1.0, unit=True, shade=1.0),
    }
    return T.finish({'epee': [iron] + glow.objects('seve', 60) + briar.objects('ronces_epee') + roses.objects('roses_epee', 60, fix=False)}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, swatches, up=(0, math.sin(0.5), math.cos(0.5)), lay=R.LAY, **dict(QUALITY, size=QUALITY['size'] // 2))


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        main()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_sword()
