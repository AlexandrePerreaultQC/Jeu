"""Chevalier maudit n° 3 d'Opus : l'Armure aux neuf épées.

Ses compagnons l'ont trahi : neuf lames lui sont restées dans le dos, deux ressortent par la
poitrine. Il est revenu sans son corps. Un feu froid tient les plaques noires et or, regarde par le
masque d'orfèvre et achève la lame de son épée brisée.

python opus_3.py <copie du jeu> <dossier de sortie> [brouillon] [corps|arme]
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
import feu as B
import forme
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
FLAME = ((104, 240, 228), (14, 156, 174), (3, 38, 68))   # pied, corps, pointe de la flamme
GLEAM = (18, 104, 116)                                    # le métal qu'elle éclaire
BLACK = ((12, 13, 17), (60, 64, 74))
GILT = ((104, 66, 26), (224, 172, 86))
DUSK = ((12, 30, 40), (38, 78, 92))                       # le drap de la cape

# --- Mesures (hauteur, demi-largeur, devant, derrière) --------------------------------------------------
CHEST = ((1.040, 0.206, 0.168, 0.146), (1.100, 0.228, 0.190, 0.158), (1.170, 0.262, 0.226, 0.172), (1.270, 0.292, 0.250, 0.186), (1.360, 0.298, 0.228, 0.190), (1.430, 0.268, 0.176, 0.176), (1.490, 0.200, 0.138, 0.146), (1.545, 0.156, 0.122, 0.128))
WAIST = ((0.60, 0.345, 0.276, 0.262), (0.70, 0.318, 0.250, 0.238), (0.80, 0.282, 0.220, 0.210), (0.90, 0.238, 0.184, 0.176), (1.00, 0.206, 0.160, 0.152), (1.08, 0.210, 0.168, 0.154))
GORGET = ((1.515, 0.190, 0.166, 0.158), (1.550, 0.146, 0.132, 0.132), (1.595, 0.138, 0.136, 0.130), (1.625, 0.156, 0.156, 0.144))
HELM = ((1.585, 0.142, 0.112, 0.152), (1.680, 0.144, 0.150, 0.150), (1.770, 0.145, 0.178, 0.152), (1.850, 0.130, 0.158, 0.142), (1.905, 0.100, 0.120, 0.114), (1.945, 0.052, 0.064, 0.066), (1.966, 0.010, 0.013, 0.015))
CAPE = ((0.12, 0.470, 0.300, 0.500), (0.55, 0.375, 0.280, 0.375), (1.00, 0.312, 0.250, 0.272), (1.30, 0.318, 0.236, 0.226), (1.42, 0.296, 0.196, 0.208), (1.50, 0.205, 0.150, 0.172))
MASK_AT, MASK = np.array([0.0, 1.700, -0.026]), 0.60

# --- Les neuf épées : angle (degrés, 0 en haut), hauteur d'entrée, lame visible, garde, pommeau, métal ---
KILLERS = (
    dict(turn=-86, y=1.255, blade=0.40, wide=0.0235, guard='courbe', span=0.092, grip=0.105, knob='disque', metal='or', cord=0),
    dict(turn=-63, y=1.330, blade=0.44, wide=0.0270, guard='lobes', span=0.066, grip=0.095, knob='lobes', metal='bronze', cord=1),
    dict(turn=-41, y=1.250, blade=0.55, wide=0.0225, guard='droite', span=0.108, grip=0.130, knob='poire', metal='fer', cord=2),
    dict(turn=-21, y=1.385, blade=0.46, wide=0.0290, guard='pointes', span=0.112, grip=0.150, knob='losange', metal='or', cord=0),
    dict(turn=5, y=1.290, blade=0.56, wide=0.0250, guard='droite', span=0.094, grip=0.120, knob='anneau', metal='bronze', cord=1),
    dict(turn=25, y=1.395, blade=0.43, wide=0.0240, guard='courbe', span=0.098, grip=0.115, knob='disque', metal='fer', cord=2),
    dict(turn=45, y=1.270, blade=0.54, wide=0.0280, guard='lobes', span=0.070, grip=0.100, knob='lobes', metal='or', cord=0),
    dict(turn=66, y=1.345, blade=0.43, wide=0.0225, guard='pointes', span=0.104, grip=0.135, knob='poire', metal='bronze', cord=1),
    dict(turn=88, y=1.245, blade=0.41, wide=0.0260, guard='droite', span=0.100, grip=0.110, knob='disque', metal='fer', cord=2),
)
POINTS = ((-0.112, 1.262, (-0.16, -0.20, -1.0), 0.165), (0.104, 1.196, (0.22, -0.34, -1.0), 0.130))   # lames qui ressortent devant


# =============================================================================
# Corps
# =============================================================================

def low_edge(a):
    """Bas du plastron : pointe devant, droit derrière."""
    return 1.112 - 0.062 * np.exp(-(a / 0.30) ** 2) + 0.010 * np.cos(a * 2)


def build_chest():
    """Plastron et dossière noirs : arête, cannelures en éventail, bords roulés, trous des lames."""
    s_ = 0.0046 * STEP

    def radius(Y, Q):
        r = C.oval(Y, Q, CHEST)
        r = r + 0.018 * np.exp(-(Q / 0.075) ** 2) * L.step(1.05, 1.15, Y) * L.step(1.49, 1.38, Y)
        fan = np.clip(np.cos(Q / (0.30 + 1.00 * np.clip(Y - 1.03, 0, 1)) * 5.0), 0, 1) ** 3
        r = r + 0.0052 * fan * L.step(1.262, 1.235, Y + 0.09 * np.abs(Q)) * (np.cos(Q) > -0.2)
        spine = np.exp(-(((np.abs(Q) - math.pi) / 0.10) ** 2))
        return r - 0.012 * spine * L.step(1.10, 1.20, Y)
    armour = C.Sheath(1.02, 1.56, radius)
    f = L.Field(L.ticks(-0.330, 0.330, s_), L.ticks(1.030, 1.560, s_), L.ticks(-0.300, 0.240, s_))
    C.shell(f, armour, 0.0125, (-0.33, 1.03, -0.30), (0.33, 1.56, 0.24), 0.003, lambda X, Y, Z: np.maximum(low_edge(np.arctan2(X, -Z)).astype(F) - Y, Y - F(1.520)))
    for s in (-1, 1):
        f.ell((s * 0.350, 1.372, 0.0), (0.105, 0.112, 0.112), 0.004, None, 'cut')
    f.shape(lambda X, Y, Z: np.sqrt(armour.dist(X, Y, Z) ** 2 + (Y - low_edge(np.arctan2(X, -Z)).astype(F)) ** 2) - F(0.0088), (-0.33, 1.03, -0.30), (0.33, 1.15, 0.24), 0.004)
    f.shape(lambda X, Y, Z: np.sqrt(armour.dist(X, Y, Z) ** 2 + (Y - F(1.516)) ** 2) - F(0.0088), (-0.2, 1.49, -0.2), (0.2, 1.545, 0.2), 0.004)
    holes = []
    for s in (-1, 1):                                                            # bord roulé des emmanchures
        line, angles = [], np.linspace(0.45, math.pi - 0.35, 160)
        for b in np.linspace(0, math.tau, 41):
            y, z = 1.372 + 0.100 * math.cos(b), 0.100 * math.sin(b)
            pts = np.array([armour.point(y, a) for a in angles])
            k = int(np.argmin(np.abs(pts[:, 2] - z)))
            line.append((s * pts[k][0], y, pts[k][2]))
        line = K.smooth_line(np.array(line), 2)
        holes.append(line)
        f.path(line, 0.0088, 0.004, 80)
    spots = []
    for y in (1.486,):
        spots += [(armour.point(y, a), 0.0085, 0.0040) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    spots += [(armour.point(float(low_edge(np.array(a))) + 0.026, a), 0.0085, 0.0040) for a in np.linspace(0, math.tau, 24, endpoint=False)]
    f.lumps(spots)
    f.lumps([(armour.point(1.33, 0.95), 0.045, -0.010), (armour.point(1.18, -0.95), 0.040, -0.008), (armour.point(1.40, -2.4), 0.05, -0.011)])
    for x, y, way, _ in POINTS:                                                  # la tôle s'est ouverte en étoile
        p = f.front(x, y)
        for a in np.linspace(0, math.tau, 5, endpoint=False) + 0.5:
            f.stroke(f.line([p, p + (0.030 * math.cos(a), 0.030 * math.sin(a), 0), p + (0.054 * math.cos(a), 0.054 * math.sin(a), 0)], 10), 0.0085, 0.0070, 0.0050, taper=0.8)
    f.push(lambda p, n: 0.0006 * L.fbm(p, 26, 3, 3))
    return f, armour, holes


def build_helm():
    """Dôme du casque : cimier, bandeau, joues ; ouvert sur le masque."""
    fine = 0.0026 * STEP
    f = L.Field(L.ticks(-0.175, 0.175, fine), L.ticks(1.575, 2.010, fine), L.ticks(-0.215, 0.180, fine))
    skin = C.Sheath(1.57, 1.99, lambda Y, Q: C.oval(Y, Q, HELM) + 0.0040 * np.clip(np.cos(Q * 14), 0, 1) ** 2 * L.step(1.790, 1.805, Y) * L.step(1.955, 1.90, Y), pas=0.002)

    def keep(X, Y, Z):
        a = np.abs(np.arctan2(X, -Z))
        brow = F(1.768) + F(0.030) * np.clip(a / 0.9, 0, 1) - F(0.012) * np.exp(-(a / 0.12) ** 2)
        face = np.maximum(a * F(0.15) - F(0.150) - F(0.10) * np.clip(Y - 1.69, 0, 1), Y - brow)
        cheek = F(1.606) + F(0.030) * np.sin(np.clip((a - 0.9) / 2.2, 0, 1) * math.pi)
        return np.maximum(np.maximum(cheek - Y, Y - F(1.968)), -face).astype(F)
    C.shell(f, skin, 0.0110, (-0.175, 1.575, -0.215), (0.175, 2.0, 0.18), 0.002, keep)
    ring = [skin.point(1.797, a, 0.002) for a in np.linspace(0, math.tau, 65)]
    f.path(ring, 0.0110, 0.003, 128)
    crest = [(0, 1.790, -0.182), (0, 1.868, -0.158), (0, 1.930, -0.100), (0, 1.968, -0.020), (0, 1.960, 0.060), (0, 1.900, 0.124), (0, 1.800, 0.156), (0, 1.690, 0.158)]
    f.path(crest, [0.008, 0.0125, 0.0145, 0.0150, 0.0145, 0.0125, 0.0100, 0.0060], 0.004, 60)
    f.lumps([(skin.point(1.797, a, 0.012), 0.0075, 0.0040) for a in np.linspace(0, math.tau, 28, endpoint=False)])
    return f, skin, crest


def build_mask():
    """Masque d'orfèvre : visage de roi, yeux et bouche percés, sourcils tressés, moustache en crosses."""
    fine = 0.0022 * STEP
    f = L.Field(L.ticks(-0.128, 0.128, fine), L.ticks(1.395, 1.830, fine), L.ticks(-0.262, 0.020, fine))
    h = C.old_head(f, MASK_AT, scale=MASK, age=0.0, gaunt=0.55, frown=0.4, brow=0.85, hook=0.30, nose=0.70, slant=0.12, ears=False, neck=False)
    h.ell((0.070, -0.090, 0.132), (0.062, 0.086, 0.076), 0.055, both=True)                                     # joues pleines
    h.ell((0.080, -0.002, 0.174), (0.046, 0.032, 0.040), 0.010, both=True)                                      # paupières, puis l'amande percée
    h.path([(0.040, -0.016, 0.224), (0.058, 0.002, 0.226), (0.084, 0.012, 0.222), (0.112, 0.012, 0.204), (0.126, 0.004, 0.186)], [0.004, 0.0070, 0.0085, 0.007, 0.003], 0.004, 18, both=True)
    h.path([(0.040, -0.020, 0.224), (0.062, -0.024, 0.224), (0.088, -0.020, 0.218), (0.114, -0.006, 0.202)], [0.004, 0.0060, 0.0060, 0.003], 0.004, 16, both=True)
    h.ell((0.080, -0.005, 0.216), (0.0360, 0.0110, 0.060), 0.004, (0, -0.25, 0.17), 'cut', both=True)
    h.path([(-0.048, -0.193, 0.220), (-0.020, -0.180, 0.236), (0, -0.178, 0.240), (0.020, -0.180, 0.236), (0.048, -0.193, 0.220)], [0.0040, 0.0070, 0.0075, 0.0070, 0.0040], 0.004, 26, 'cut')
    # sourcils : deux arêtes qui plongent vers le nez, hachées au burin
    brow = [(0.006, 0.020, 0.268), (0.038, 0.046, 0.262), (0.082, 0.068, 0.236), (0.130, 0.066, 0.190), (0.168, 0.040, 0.128)]
    h.path(brow, [0.0095, 0.0125, 0.0135, 0.0110, 0.0040], 0.003, 40, both=True)
    P = L.spline(np.array(brow), 26)
    for k in range(2, 25):
        h.stroke([P[k] + (-0.006, -0.012, 0.010), P[k] + (0.000, 0.000, 0.016), P[k] + (0.006, 0.013, 0.008)], 0.0042, 0.0036, 0.0008, n=8, both=True)
    # longue moustache tombante, barbe en cinq mèches annelées
    h.path([(0.004, -0.144, 0.268), (0.040, -0.152, 0.252), (0.074, -0.184, 0.218), (0.093, -0.240, 0.184), (0.096, -0.312, 0.166)], [0.0100, 0.0155, 0.0150, 0.0125, 0.0030], 0.004, 36, both=True)
    for k in range(3):
        q = 0.0085 * k - 0.0085
        h.stroke([(0.010, -0.144 + q, 0.284), (0.041 + q * 0.4, -0.153 + q, 0.270), (0.076 + q, -0.186 + q * 0.6, 0.236), (0.096 + q, -0.240, 0.198), (0.097 + q * 0.4, -0.300, 0.176)], 0.0046, 0.0034, 0.0010, n=30, both=True)
    locks = []
    for x, ln, r in ((0.0, 0.265, 0.026), (0.050, 0.215, 0.022), (0.092, 0.150, 0.018)):
        for s in ((1, -1) if x else (1,)):
            top = np.array([s * x, -0.232 + 0.35 * x, 0.226 - 6.5 * x * x])
            line = [top + (s * 0.10 * x * q, -ln * q, 0.030 * math.sin(q * 2.2) - 0.050 * q * q) for q in np.linspace(0, 1, 9)]
            h.path(line, [r * 0.8, r, r * 1.0, r * 0.92, r * 0.84, r * 0.72, r * 0.58, r * 0.40, r * 0.10], 0.003, 40)
            P = L.spline(np.array(line), 40)
            for ph in (0.0, 2.1, 4.2):                                                # sillons en torsade
                h.stroke([p + (r * 0.95 * math.sin(k * 0.42 + ph) * (1 - k / 44), 0, r * 0.98 * math.cos(k * 0.42 + ph) * (1 - k / 44)) for k, p in enumerate(P)], 0.0058, 0.0050, 0.0018, n=50, taper=0.6)
            locks.append((h, P, r))
    f.push(lambda p, n: 0.0003 * L.fbm(p, 60, 2, 3))
    return f, h, locks


def killer(bag, at, way, side, spec):
    """Une des neuf épées, plantée dans le dos : lame, garde, poignée, pommeau."""
    d = L.unit(way)
    s = L.unit(np.asarray(side, float) - d * (np.asarray(side, float) @ d))
    t = np.cross(d, s)
    metal = 'metal_' + spec['metal']
    ln, w, span = spec['blade'], spec['wide'], spec['span']
    L.tube(bag, 'metal_lame', [at - d * 0.060, at + d * ln * 0.5, at + d * ln], [w * 0.92, w * 0.98, w], 4, flat=0.24, up=s, unit=True)
    g = at + d * ln
    kind = spec['guard']
    if kind == 'droite':
        L.tube(bag, metal, [g - s * span, g - s * span * 0.5, g, g + s * span * 0.5, g + s * span], [0.0115, 0.0085, 0.0130, 0.0085, 0.0115], 6, up=t, ref=0.0125)
        for q in (-1, 1):
            K.ball(bag, metal + '_boule', g + s * span * q, 0.0135, s, 4, 7)
    elif kind == 'courbe':
        L.tube(bag, metal, [g - s * span - d * 0.036, g - s * span * 0.62 - d * 0.006, g, g + s * span * 0.62 - d * 0.006, g + s * span - d * 0.036], [0.0050, 0.0095, 0.0140, 0.0095, 0.0050], 6, n=9, up=t, ref=0.0125)
    elif kind == 'pointes':
        L.tube(bag, metal, [g - s * span + d * 0.034, g - s * span * 0.55 + d * 0.004, g - d * 0.004, g + s * span * 0.55 + d * 0.004, g + s * span + d * 0.034], [0.0065, 0.0095, 0.0145, 0.0095, 0.0065], 6, n=9, up=t, ref=0.0125)
        for q in (-1, 1):
            for e in (-1, 0, 1):
                K.ball(bag, metal + '_boule', g + s * (span + 0.006 * (e == 0)) * q + d * (0.036 + 0.012 * e), 0.0090, s, 3, 5)
    else:                                                                       # garde courte à la nordique
        L.tube(bag, metal, [g - s * span, g - s * span * 0.7, g, g + s * span * 0.7, g + s * span], [0.0100, 0.0185, 0.0205, 0.0185, 0.0100], 6, up=t, flat=0.72, ref=0.0125)
    a, b = g + d * 0.010, g + d * (0.010 + spec['grip'])
    L.tube(bag, 'cuir_%d' % spec['cord'], [a, (a + b) / 2, b], [0.0128, 0.0150, 0.0120], 6, up=t, ref=0.0140)
    for p in (a + d * 0.004, b):
        L.tube(bag, metal, [p - d * 0.006, p, p + d * 0.006], [0.0125, 0.0175, 0.0125], 6, up=t, ref=0.0125)
    e = b + d * 0.018
    knob = spec['knob']
    if knob == 'disque':
        K.ball(bag, metal + '_boule', e + d * 0.010, 0.0300, t, 4, 9, 0.52)
        for q in (-1, 1):
            K.dome(bag, metal + '_boule', e + d * 0.010 + t * 0.0130 * q, t * q, 0.0125, 0.7, 7)
    elif knob == 'lobes':
        L.tube(bag, metal, [e - s * 0.036 - d * 0.006, e, e + s * 0.036 - d * 0.006], [0.0100, 0.0130, 0.0100], 6, up=t, ref=0.0125)
        for q, r in ((-0.022, 0.0125), (0.0, 0.0175), (0.022, 0.0125)):
            K.ball(bag, metal + '_boule', e + s * q + d * 0.016, r, s, 4, 6)
    elif knob == 'poire':
        L.tube(bag, metal, [e - d * 0.010, e + d * 0.010, e + d * 0.030, e + d * 0.044], [0.0120, 0.0240, 0.0220, 0.0060], 8, up=t, ref=0.0125)
    elif knob == 'losange':
        L.tube(bag, metal, [e - d * 0.010, e + d * 0.016, e + d * 0.044], [0.0090, 0.0290, 0.0050], 4, up=t, flat=0.7, ref=0.0125)
        K.ball(bag, metal + '_boule', e + d * 0.050, 0.0085, d, 3, 6)
    else:
        a_ = np.linspace(0, math.tau, 13)[:-1]
        K.closed_tube(bag, metal, [e + d * (0.020 + 0.022 * math.cos(q)) + s * 0.022 * math.sin(q) for q in a_], 0.0075, 5, ref=0.0125)
    return g


def pauldron(bag, s, trims):
    """Épaulière flottante : dôme, trois lames, haute-pièce dressée près du cou."""
    centre = np.array([s * 0.372, 1.474, 0.0])
    B.cap(bag, 'metal_noir_dome', centre, (0.150, 0.092, 0.158), -s * 0.30, 3, 92, 7, 23, 0.0066)
    for k in range(3):
        c = centre + (s * (0.030 + 0.020 * k), -0.050 - 0.047 * k, 0.0)
        B.cap(bag, 'metal_noir_lame', c, (0.128 - 0.008 * k, 0.076, 0.152 - 0.008 * k), -s * (0.42 + 0.10 * k), 48, 96, 3, 19, 0.0060)
    rows = []
    for u in np.linspace(0, 1, 5):                                               # haute-pièce
        row = []
        for v in np.linspace(-1, 1, 11):
            a = v * 1.18
            tall = 0.128 * (1 - 0.42 * v * v) + 0.018 * math.exp(-((v + 0.30) / 0.22) ** 2)
            x = 0.318 - 0.058 * math.cos(a) + 0.016 * (1 - u)
            row.append((s * x, 1.545 + tall * (1 - u) - 0.030 * v * v, 0.118 * math.sin(a)))
        rows.append(row)
    P = np.array(rows)
    R.plate(bag, 'metal_noir_haute', P, 0.007, 0.0066, flip=B.facing(P, (-s, 0, 0)))
    K.dome(bag, 'metal_or_boule', centre + np.array([s * 0.028, 0.094, 0.0]), (s * 0.30, 1, 0), 0.022, 0.75, 8, 2)
    for a in (-0.9, 0.0, 0.9):
        p = centre + np.array([s * (0.105 + 0.028 * math.cos(a)), 0.030, -0.118 * math.sin(a)])
        K.dome(bag, 'metal_or_boule', p, (s * 0.9, 0.35, -math.sin(a) * 0.6), 0.0125, 0.7, 7)


def build_body():
    print('plastron', flush=True)
    chest, armour, holes = build_chest()
    helm, skin, crest = build_helm()
    print('masque', flush=True)
    mask, h, locks = build_mask()
    waist, collar = C.Sheath(0.58, 1.12, lambda Y, Q: C.oval(Y, Q, WAIST)), C.Sheath(1.50, 1.64, lambda Y, Q: C.oval(Y, Q, GORGET))
    print('drap', flush=True)
    sc = 0.0064
    fold = C.Sheath(0.10, 1.50, lambda Y, Q: C.oval(Y, Q, CAPE) + C.drape(Y, Q, 1.44, 0.12, 15, 0.070, 4, start=0.55, hollow=0.12))
    cape = L.Field(L.ticks(-0.56, 0.56, sc), L.ticks(0.10, 1.50, sc), L.ticks(-0.06, 0.60, sc))

    def rags(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        a = np.arctan2(X, -Z)
        p = np.stack([X.ravel(), Y.ravel() * 0.22, Z.ravel()], 1)
        n = L.pmap(lambda q: L.fbm(q, 12, 3, 8), p).reshape(X.shape)
        low = 0.215 + 0.170 * n + 0.100 * np.abs(np.sin(a * 7.0 + 0.6)) ** 1.5             # longues pointes
        side = (1.70 + 0.05 * n + 0.10 * np.clip(0.9 - Y, 0, 1) - np.abs(a)) * 0.30
        return np.maximum(np.maximum(low - Y, side), Y - 1.462).astype(F)
    C.shell(cape, fold, 0.0110, (-0.56, 0.10, -0.06), (0.56, 1.50, 0.60), 0.003, rags)
    back = C.Union(chest, cape)

    metal, gold, fire, eyes, dark = (L.Kitbag() for _ in range(5))
    g = random.Random(11)
    print('plaques', flush=True)
    # hausse-col, lames de la taille, braconnière, tassettes
    B.hoop(metal, 'metal_noir_col', collar, 1.624, 1.520, 0.0, 0.0066, n=5, m=27)
    for k, (y, tilt) in enumerate(((1.078, 0.010), (1.026, -0.008))):
        B.hoop(metal, 'metal_noir_ceinte', waist, y, y - 0.036, 0.004, 0.0052, tilt=tilt, n=3, m=27, off=-0.004)
    for k in range(3):
        B.hoop(metal, 'metal_noir_jupe', waist, 0.960 - 0.070 * k, 0.884 - 0.070 * k, 0.014, 0.0064, wave=lambda q: -0.010 * abs(math.sin(q * 4.0)), n=4, m=35, off=0.004 * k)
    for s in (-1, 1):
        for x0, turn, wide, ln in ((0.128, 0.0, 0.092, 0.250), (0.292, 1.15, 0.084, 0.205)):
            rows = []
            for u in np.linspace(0, 1, 7):
                row = []
                for v in np.linspace(-1, 1, 7):
                    w = wide * (1.0 - 0.16 * u) * (1 - 0.70 * max(0.0, (u - 0.62) / 0.38) ** 1.6)
                    y = 0.772 - ln * u + 0.018 * v * v * (1 - u)
                    lx, lz = v * w, -(0.026 * (1 - v * v)) - 0.030 * u
                    if turn:
                        ox, oz = x0, -0.075
                    else:
                        ox, oz = x0, -0.232
                    row.append((s * (ox + lx * math.cos(turn) - lz * math.sin(turn)), y, oz + lx * math.sin(turn) + lz * math.cos(turn)))
                rows.append(row)
            P = np.array(rows)
            R.plate(metal, 'metal_noir_tassette', P, 0.007, 0.0062, flip=B.facing(P, (s * math.sin(turn), 0, -math.cos(turn))))
            mid = P[3, 3]
            n_ = np.array([s * math.sin(turn), 0, -math.cos(turn)])
            K.dome(gold, 'metal_or_boule', mid + n_ * 0.004, n_, 0.0165, 0.7, 9)
            for v in (1, 5):                                                          # charnières dorées
                q = P[0, v]
                K.dome(gold, 'metal_or_boule', q + (0, -0.014, 0) + n_ * 0.003, n_, 0.0095, 0.7, 7)
    for s in (-1, 1):
        pauldron(metal, s, gold)
    # serpents d'or repoussés sur le plastron, qui se croisent sous la gorge
    print('orfèvrerie', flush=True)
    p = chest.front(0.0, 1.318)
    sun = L.unit((0, 0.10, -1.0))
    K.disc(gold, 'metal_or_soleil', p + sun * 0.010, sun, (0, 1, 0), 0.088, 0.20, 28, 0.014, (0.0, 0.22, 0.46, 0.72, 1.0))
    R.orb(eyes, 'lueur_oeil', p + sun * 0.024, 0.0170, sun, 5, 10, 0.75)
    for k in range(12):
        a = math.tau * k / 12
        K.dome(gold, 'metal_or_boule', p + sun * 0.014 + (0.0775 * math.sin(a), 0.0775 * math.cos(a), 0), sun, 0.0072, 0.8, 5)
    for s in (-1, 1):
        way = [(0.206, 1.448), (0.170, 1.418), (0.190, 1.376), (0.158, 1.348), (0.118, 1.372), (0.088, 1.366)]
        pts = np.array([chest.front(s * x, y) for x, y in way])
        P = chest.settle(L.spline(pts, 28), 0.0065)
        N = chest.normal(P, 0.02).astype(float)
        P[-6:] += np.outer(np.linspace(0, 1, 6), (0, 0, -0.016))
        L.tube(gold, 'metal_or_ecaille', P, np.interp(np.linspace(0, 1, 28), (0, 0.15, 0.55, 0.82, 0.93, 1.0), (0.0050, 0.0095, 0.0120, 0.0105, 0.0150, 0.0060)), 7, up=N, ref=0.0125)
        side = L.unit(np.cross(P[27] - P[23], N[25]))
        for e in (-1, 1):
            K.ball(eyes, 'lueur_perle', P[25] + N[25] * 0.0110 + side * 0.0085 * e, 0.0042, N[25], 3, 6)
    # fibules de la cape
    for s in (-1, 1):
        p = np.array([s * 0.214, 1.438, -0.128])
        n_ = L.unit((s * 0.55, 0.35, -1.0))
        K.disc(gold, 'metal_or_fibule', p + n_ * 0.016, n_, (0, 1, 0), 0.047, 0.22, 16, 0.012)
        K.dome(gold, 'metal_or_boule', p + n_ * 0.026, n_, 0.0125, 0.8, 8)
        for k in range(8):
            a = math.tau * k / 8
            u = L.unit(np.cross(n_, (0, 1, 0)))
            v = np.cross(n_, u)
            K.dome(gold, 'metal_or_boule', p + n_ * 0.018 + (u * math.cos(a) + v * math.sin(a)) * 0.034, n_, 0.0066, 0.8, 5)
    # anneaux de la barbe, bords de l'ouverture du casque
    for h_, P, r in locks:
        for q in (0.40, 0.68):
            k = int(q * 39)
            at, d = h_.at(*P[k]), L.unit(h_.at(*P[k + 1]) - h_.at(*P[k - 1]))
            w = r * MASK * (1.02 - 0.72 * q ** 2.2) * 1.06
            L.tube(gold, 'metal_noir_bague', [at - d * 0.0065, at, at + d * 0.0065], [w, w * 1.16, w], 7, ref=0.0125)
    edge = [skin.point(y, a, 0.002) for a, y in ((-1.10, 1.606), (-1.085, 1.690), (-1.10, 1.752), (-0.98, 1.792))]
    for s in (-1, 1):
        L.tube(gold, 'metal_or', [(s * abs(x), y, z) for x, y, z in edge], [0.0070, 0.0070, 0.0070, 0.0050], 5, n=10, ref=0.0125)
    L.tube(gold, 'metal_or', L.spline(np.array(crest) + (0, 0.004, 0), 26), 0.0072, 5, ref=0.0125)
    K.dome(gold, 'metal_or_boule', (0, 1.972, 0.030), (0, 1, 0.25), 0.026, 0.8, 9, 2)
    # les neuf épées
    print('épées', flush=True)
    wounds = []
    for spec in KILLERS:
        a = math.radians(spec['turn'])
        x = 0.118 * math.sin(a)
        p = back.back(x, spec['y'])
        d = L.unit((math.sin(a) * 0.92, math.cos(a) * 0.80 + 0.10, 0.46 + 0.16 * math.cos(a)))
        killer(metal, p, d, np.cross(d, (0.12 * math.sin(a * 3), 0.05, 1.0)), spec)
        wounds.append(p)
        for k in range(3):                                                        # le feu fuit par la plaie
            o = d + np.array([g.uniform(-0.7, 0.7), g.uniform(0.0, 0.9), g.uniform(-0.1, 0.5)])
            B.tongue(fire, p + d * 0.004 + np.array([g.uniform(-1, 1), g.uniform(-1, 1), 0]) * 0.012, o, g.uniform(0.085, 0.165), 0.0165, g, n=7, sides=4)
    exits = []
    for x, y, way, ln in POINTS:
        p, d = chest.front(x, y), L.unit(way)
        s = L.unit(np.cross(d, (0.25, 1.0, 0)))
        L.tube(metal, 'metal_lame', [p - d * 0.050, p + d * ln * 0.45, p + d * ln * 0.80, p + d * ln], [0.0245, 0.0225, 0.0150, 0.0012], 4, flat=0.24, up=s, unit=True)
        exits.append(p)
        for k in range(4):
            a = math.tau * k / 4 + 0.5
            o = np.array([0.75 * math.cos(a), 0.75 * math.sin(a) + 0.55, -0.55])
            B.tongue(fire, p + (0.020 * math.cos(a), 0.020 * math.sin(a), 0.004), o, g.uniform(0.060, 0.115), 0.0130, g, n=7, sides=4)
    # yeux et bouche : le feu regarde
    for s in (-1, 1):
        R.orb(eyes, 'lueur_oeil', h.at(s * 0.080, -0.005, 0.172), 0.0250, h.R @ np.array([s * 0.10, -0.03, -1.0]), 7, 12)
    R.orb(eyes, 'lueur_gorge', h.at(0, -0.184, 0.180), 0.0300, (0, 0, -1), 5, 10, 0.8)
    # --- le feu : colonne du corps, cou, hanches, aigrette du casque
    print('feu', flush=True)
    sb = 0.0062 * STEP
    body = L.Field(L.ticks(-0.36, 0.36, sb), L.ticks(0.70, 1.70, sb), L.ticks(-0.20, 0.20, sb))
    body.path([(0, 0.760, 0), (0, 0.900, 0), (0, 1.040, 0), (0, 1.160, 0)], [0.200, 0.168, 0.150, 0.165], 0.03, 30, flat=((0, 0, 1), 0.72))
    body.path([(0, 1.400, 0.0), (0, 1.520, 0.0), (0, 1.590, 0.0), (0, 1.660, 0.002)], [0.150, 0.104, 0.098, 0.110], 0.03, 24)
    for s in (-1, 1):                                                             # sous les épaulières
        body.path([(s * 0.200, 1.400, 0), (s * 0.290, 1.420, 0), (s * 0.345, 1.438, 0)], [0.085, 0.082, 0.070], 0.03, 16)
    body.push(lambda p, n: 0.014 * L.fbm(p * np.array([1, 0.45, 1], F), 15, 3, 5) + 0.006 * L.gnoise(p * np.array([44, 11, 44], F), 6))
    for k in range(7):                                                            # flammes du cou, jamais devant le masque
        a = 1.15 + (math.tau - 2.30) * k / 6
        B.tongue(fire, (0.112 * math.sin(a), 1.606, 0.004 - 0.106 * math.cos(a)), (0.62 * math.sin(a), 1.0, -0.62 * math.cos(a)), g.uniform(0.10, 0.19), 0.024, g, n=8, sides=4)
    for s in (-1, 1):                                                             # flammes des épaules
        for k in range(6):
            B.tongue(fire, (s * (0.255 + 0.012 * k), 1.468 - 0.010 * k, -0.095 + 0.040 * k), (-s * 0.10 + s * 0.05 * k, 1.0, -0.35 + 0.18 * k), g.uniform(0.13, 0.25), 0.026, g, n=8, sides=4)
        for k in range(4):                                                        # et des hanches
            a = s * (0.5 + 0.55 * k)
            p = waist.point(1.000, a, -0.012)
            B.tongue(fire, p, (math.sin(a) * 0.55, 1.0, -math.cos(a) * 0.55), g.uniform(0.075, 0.125), 0.018, g, n=7, sides=4)
    for k in range(15):                                                           # aigrette
        q = k / 14
        a = g.uniform(-0.55, 0.55)
        B.tongue(fire, (0.012 * math.sin(a * 5), 1.968 - 0.030 * q, 0.008 + 0.062 * q), (math.sin(a) * 0.75, 1.0 - 0.45 * q, 0.10 + 1.05 * q), g.uniform(0.26, 0.42) * (1.0 - 0.18 * q), 0.0340, g, n=9, sides=5, curl=(0, 0.20, 0.22), sway=0.36)
    print('allègement', flush=True)
    plastron = chest.object('plastron', 'metal_noir_plastron', 3900, lambda p: np.where(p[:, 2] < 0, 0.75, 1.1), keep_largest=False)
    R.crumbs(plastron)
    casque = helm.object('casque', 'metal_noir_casque', 2450, keep_largest=False)
    R.crumbs(casque)
    visage = mask.object('masque', 'metal_or_masque', 4700, lambda p: np.where(p[:, 2] < -0.10, 0.6, 1.2), keep_largest=False)
    R.crumbs(visage, 200)
    L.cull(visage, lambda p: p[:, 2] > -0.035)
    drap = cape.object('cape', 'drap_cape', 2950, keep_largest=False)
    R.crumbs(drap)
    coeur = body.object('brasier', 'lueur_brasier', 1150, keep_largest=False)
    L.cull(coeur, lambda p: (p[:, 1] > 1.18) & (p[:, 1] < 1.36) & (np.abs(p[:, 0]) < 0.16))
    corps = [plastron, casque, visage, drap, coeur] + metal.objects('plaques', 50, fix=False) + gold.objects('orfevrerie', 60) + fire.objects('flammes', 75) + eyes.objects('yeux', 85)
    return corps, dict(chest=chest, armour=armour, holes=holes, skin=skin, cape=fold, wounds=np.array(wounds), exits=np.array(exits), h=h, waist=waist, collar=collar)


# =============================================================================
# Bras et jambes
# =============================================================================

ARM_GAPS = (-0.010, -0.312, -0.424, -0.612)
LEG_GAPS = (-0.350, -0.452, -0.776)


def build_arm():
    print('bras', flush=True)
    f = L.Field(L.ticks(-0.140, 0.140, 0.0032 * STEP), L.ticks(-0.840, 0.020, 0.0032 * STEP), L.ticks(-0.150, 0.170, 0.0032 * STEP))
    for k in range(4):                                                            # arrière-bras à lames
        y = -0.066 - 0.054 * k
        f.path([(0, y, 0.002 + 0.002 * k), (0, y - 0.054, 0.003 + 0.002 * k)], [0.0800 - 0.0025 * k, 0.0900 - 0.0035 * k], 0.002, 4)
    f.path([(0, -0.030, 0.002), (0, -0.100, 0.002)], [0.066, 0.060], 0.002, 6, 'cut')
    f.path([(0, -0.255, 0.009), (0, -0.330, 0.012)], [0.050, 0.070], 0.002, 6, 'cut')
    f.ell((0, -0.366, 0.020), (0.0720, 0.0460, 0.0760), 0.004)                 # cubitière ailée
    f.path([(0, -0.366, 0.074), (0, -0.352, 0.146)], [0.026, 0.002], 0.012, 8)
    for s in (-1, 1):
        for k in range(5):
            a = -1.05 + 0.52 * k
            f.path([(s * 0.066, -0.366 + 0.012 * math.sin(a), 0.010 + 0.012 * math.cos(a)), (s * 0.086, -0.366 + 0.066 * math.sin(a), 0.004 - 0.056 * math.cos(a))], [0.012, 0.0085], 0.004, 8, flat=((1, 0, 0), 0.55))
        f.ell((s * 0.082, -0.366, 0.010), (0.012, 0.020, 0.020), 0.004)
    f.path([(0, -0.446, 0.008), (0, -0.500, 0.006), (0, -0.590, 0.0)], [0.076, 0.069, 0.051], 0.003, 20)     # canon d'avant-bras
    f.path([(0, -0.425, 0.008), (0, -0.470, 0.007)], [0.074, 0.050], 0.002, 6, 'cut')
    f.path([(0.0785 * math.sin(a), -0.446, 0.008 - 0.0785 * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0068, 0.003, 64)
    for k in range(10):
        a = math.tau * k / 10
        f.stroke(f.line([(0.075 * math.sin(a), -0.470, 0.007 - 0.075 * math.cos(a)), (0.052 * math.sin(a), -0.580, 0.0 - 0.052 * math.cos(a))], 12), 0.0085, 0.0040, 0.0026, taper=0.3)
    grip = R.fist(f, 0.0190, 0.0205)
    f.path([(0, -0.632, -0.004), (0, -0.668, -0.010)], [0.049, 0.046], 0.006, 6)
    f.path([(0.050 * math.sin(a), -0.634, -0.004 - 0.050 * math.cos(a)) for a in np.linspace(0, math.tau, 25)], 0.0062, 0.003, 40)
    nubs = R.knuckles(grip)
    for p, o in nubs:
        f.path([p - o * 0.006, p + o * 0.012], [0.0120, 0.0030], 0.002, 5)
    f.push(lambda p, n: 0.0005 * L.fbm(p, 34, 3, 5))
    arm = f.object('bras', 'metal_noir_bras', 2750, lambda p: np.where(p[:, 1] < -0.62, 0.6, 1.0), keep_largest=False)
    R.crumbs(arm)
    e = L.Field(L.ticks(-0.10, 0.10, 0.0040 * STEP), L.ticks(-0.66, 0.10, 0.0040 * STEP), L.ticks(-0.10, 0.11, 0.0040 * STEP))
    e.path([(0, 0.010, 0), (0, -0.080, 0.002), (0, -0.200, 0.006), (0, -0.312, 0.012), (0, -0.366, 0.016), (0, -0.424, 0.010), (0, -0.520, 0.004), (0, -0.612, -0.002), (0, -0.650, -0.006)], [0.074, 0.052, 0.040, 0.056, 0.036, 0.058, 0.034, 0.044, 0.030], 0.02, 60)
    e.push(lambda p, n: 0.010 * L.fbm(p * np.array([1, 0.45, 1], F), 22, 3, 5) + 0.004 * L.gnoise(p * np.array([60, 14, 60], F), 6))
    glow = e.object('feu_bras', 'lueur_membre', 620)
    fire, g = L.Kitbag(), random.Random(23)
    for y, r, count, ln in ((0.000, 0.060, 6, 0.105), (-0.318, 0.050, 4, 0.080), (-0.430, 0.052, 4, 0.085), (-0.616, 0.038, 3, 0.060)):
        for k in range(count):
            a = math.tau * (k + g.uniform(0, 0.5)) / count
            B.tongue(fire, (r * math.sin(a), y - 0.012, 0.004 - r * math.cos(a)), (0.75 * math.sin(a), 1.0, -0.75 * math.cos(a)), ln * g.uniform(0.8, 1.25), 0.0165, g, n=6, sides=4)
    return [arm, glow] + fire.objects('flammes_bras', 75)


def build_leg():
    print('jambe', flush=True)
    f = L.Field(L.ticks(-0.130, 0.130, 0.0034 * STEP), L.ticks(-0.870, 0.030, 0.0034 * STEP), L.ticks(-0.310, 0.150, 0.0034 * STEP))
    f.path([(0, 0.00, 0), (0, -0.180, -0.004), (0, -0.330, -0.006)], [0.082, 0.085, 0.074], 0.004, 16)            # cuissot
    f.path([(0, -0.300, -0.006), (0, -0.352, -0.006)], [0.044, 0.068], 0.002, 6, 'cut')
    for k in range(3):
        y = -0.212 - 0.040 * k
        f.path([(0, y, -0.004), (0, y - 0.038, -0.005)], [0.0820 - 0.003 * k, 0.0900 - 0.0035 * k], 0.002, 4)
    f.ell((0, -0.402, -0.022), (0.0770, 0.0420, 0.0760), 0.004)                                                # genouillère ailée
    f.path([(0, -0.402, -0.080), (0, -0.386, -0.150)], [0.024, 0.002], 0.012, 8)
    for s in (-1, 1):
        for k in range(5):
            a = -1.05 + 0.52 * k
            f.path([(s * 0.070, -0.402 + 0.012 * math.sin(a), -0.004), (s * 0.090, -0.402 + 0.062 * math.sin(a), 0.006 + 0.052 * math.cos(a))], [0.012, 0.0085], 0.004, 8, flat=((1, 0, 0), 0.55))
        f.ell((s * 0.086, -0.402, 0.000), (0.012, 0.020, 0.020), 0.004)
    f.path([(0, -0.474, -0.004), (0, -0.540, 0.012), (0, -0.680, 0.010), (0, -0.752, 0.006)], [0.071, 0.079, 0.058, 0.055], 0.004, 24)   # grève
    f.path([(0, -0.450, -0.004), (0, -0.500, 0.0)], [0.070, 0.044], 0.002, 6, 'cut')
    f.path([(0, -0.500, -0.072), (0, -0.610, -0.062), (0, -0.735, -0.046)], [0.008, 0.0115, 0.008], 0.008, 16)
    for y, r, z in ((-0.474, 0.0735, -0.004), (-0.752, 0.0575, 0.006)):
        f.path([(r * math.sin(a), y, z - r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0066, 0.003, 64)
    f.ell((0, -0.818, 0.030), (0.046, 0.030, 0.046), 0.010)
    f.path([(0, -0.806, 0.010), (0, -0.804, -0.060), (0, -0.810, -0.130), (0, -0.820, -0.196), (0, -0.830, -0.276)], [0.047, 0.055, 0.052, 0.036, 0.006], 0.010, 30, flat=((0, 1, 0), 0.72))
    for k, z in enumerate((-0.052, -0.084, -0.116, -0.148)):
        w = 0.060 - 0.004 * k
        f.stroke(f.line([(-w, -0.835, z + 0.024), (-w * 0.7, -0.795, z + 0.006), (0, -0.760 - 0.012 * k, z), (w * 0.7, -0.795, z + 0.006), (w, -0.835, z + 0.024)], 18), 0.0080, 0.0050, 0.0026, taper=0.2)
    f.shape(lambda X, Y, Z: -(Y - F(R.SOLE)), (-0.2, -0.90, -0.35), (0.2, -0.80, 0.2), 0.003, 'keep')
    f.push(lambda p, n: 0.0005 * L.fbm(p, 32, 3, 5))
    leg = f.object('jambe', 'metal_noir_jambe', 2250, keep_largest=False)
    R.crumbs(leg)
    L.cull(leg, lambda p: p[:, 1] > -0.02)
    e = L.Field(L.ticks(-0.09, 0.09, 0.0040 * STEP), L.ticks(-0.83, -0.27, 0.0040 * STEP), L.ticks(-0.09, 0.09, 0.0040 * STEP))
    e.path([(0, -0.290, -0.006), (0, -0.352, -0.006), (0, -0.402, -0.010), (0, -0.456, -0.004), (0, -0.560, 0.006), (0, -0.700, 0.008), (0, -0.776, 0.008), (0, -0.815, 0.008)], [0.040, 0.057, 0.036, 0.058, 0.034, 0.032, 0.043, 0.028], 0.02, 50)
    e.push(lambda p, n: 0.010 * L.fbm(p * np.array([1, 0.45, 1], F), 22, 3, 8) + 0.004 * L.gnoise(p * np.array([60, 14, 60], F), 9))
    glow = e.object('feu_jambe', 'lueur_membre', 420)
    fire, g = L.Kitbag(), random.Random(29)
    for y, r, count, ln in ((-0.356, 0.052, 4, 0.080), (-0.462, 0.052, 4, 0.085), (-0.782, 0.040, 4, 0.070)):
        for k in range(count):
            a = math.tau * (k + g.uniform(0, 0.5)) / count
            B.tongue(fire, (r * math.sin(a), y - 0.010, -r * math.cos(a)), (0.75 * math.sin(a), 1.0, -0.75 * math.cos(a)), ln * g.uniform(0.8, 1.25), 0.0160, g, n=6, sides=4)
    return [leg, glow] + fire.objects('flammes_jambe', 75)


# =============================================================================
# Peinture
# =============================================================================

def black(t, seed=0):
    """Acier noirci : reflets bleutés, arêtes usées jusqu'au métal clair."""
    return R.steel(t, BLACK[0], BLACK[1], seed, polish=1.15, scratch=0.8, soot=(7, 8, 11), tint=(26, 34, 46), edge=2.0, hammer=0.22)


def golden(t, seed=0, low=GILT[0], high=GILT[1], copper=0.30, grime=1.0, shine=0.65):
    """Or battu : grandes plages claires, creux brun rouge, arêtes vives, quelques rayures."""
    a = L.pmap(lambda p: L.fbm(p, 6.0, 3, seed + 1), t.P)
    b = L.pmap(lambda p: L.fbm(p, 44, 3, seed + 2), t.P)
    c = L.mix(low, high, np.clip(0.54 + 0.45 * a + 0.22 * b + 0.26 * t.U, 0, 1))
    c = L.mix(c, (168, 92, 44), L.step(0.10, 0.55, L.pmap(lambda p: L.fbm(p, 9, 3, seed + 3), t.P)) * copper)
    s = L.pmap(lambda p: L.gnoise(p, seed + 4), t.P * np.array([40, 330, 60], F))
    c = c * (1 + 0.14 * L.step(0.55, 0.8, s) - 0.14 * L.step(0.5, 0.8, -s))[:, None]
    c = L.mix(c, (52, 30, 16), np.clip(L.step(-10, -150, t.C1) * 0.75 + L.step(-5, -55, t.C2) * 0.35 + L.step(0.72, 0.30, t.O) * 0.40, 0, 0.92) * grime)
    c = L.mix(c, (252, 220, 150), L.step(60, 260, t.C1) * shine)
    return c, 0.0002 * b


def main():
    corps, info = build_body()
    bras = build_arm()
    jambe = build_leg()
    zero = lambda t: np.zeros(len(t), F)
    sources = [np.concatenate([info['wounds'], info['exits']]).astype(F)]

    def lit(t, c, much=0.8, reach=0.13):
        """Lueur du feu froid autour des plaies."""
        d = np.min([np.linalg.norm(t.P - q, axis=1) for q in sources[0]], 0)
        return L.mix(c, np.asarray(GLEAM, F) + c * 0.6, L.step(reach, 0.02, d) * much)

    def gilded(t, c, h, on, seed=5, relief=None):
        """Or incrusté dans l'acier noir."""
        g_, _ = golden(t, seed)
        worn = L.step(-0.62, -0.25, L.pmap(lambda p: L.fbm(p, 22, 3, seed + 60), t.P))
        k = np.clip(on, 0, 1) * (0.30 + 0.70 * worn)
        return L.mix(c, g_ * (0.62 + 0.38 * (relief if relief is not None else 1.0))[..., None] if relief is not None else g_, k), h + 0.0008 * np.clip(on, 0, 1) * (1 if relief is None else relief)

    def band(t, c, h, u, v, half, period, seed=5, rails=True):
        """Tresse d'or entre deux filets, sur un fond noirci."""
        inside = L.step(half * 1.30, half * 1.22, np.abs(v))
        c = L.mix(c, (9, 9, 12), inside * 0.75)
        on, high = B.plait(u, v, half, period)
        c, h = gilded(t, c, h, on, seed, 0.35 + 0.65 * high)
        if rails:
            c, h = gilded(t, c, h, L.step(half * 0.10, half * 0.06, np.abs(np.abs(v) - half * 1.24)), seed)
        return c, h

    def plastron(t):
        c, h = black(t, 2)
        a, r, r0 = info['armour'].polar(t.P)
        y = t.P[:, 1]
        out = np.abs(r - r0) < 0.014
        s = a * r0
        low = low_edge(a)
        c, h = band(t, c, h, s, np.where(out, y - low - 0.026, 9), 0.0150, 0.088, 6)
        c, h = band(t, c, h, s, np.where(out, y - 1.486, 9), 0.0125, 0.076, 7)
        rim = np.maximum(L.step(0.0100, 0.0070, np.abs(y - low)), L.step(0.0100, 0.0070, np.abs(y - 1.516)))
        rim = np.maximum(rim, L.step(0.0125, 0.0095, R.near_lines(t.P, info['holes'], 0.03)))
        c, h = gilded(t, c, h, rim, 8)
        ray = np.abs(np.mod(a / (0.30 + 1.00 * np.clip(y - 1.03, 0, 1)) * 5.0 / math.tau, 1.0) - 0.5)
        fine_ = L.step(0.045, 0.020, np.abs(ray - 0.27)) * L.step(1.262, 1.245, y + 0.09 * np.abs(a)) * (y > low + 0.05) * out * (np.cos(a) > -0.2)
        c, h = gilded(t, c, h, fine_ * 0.85, 9)
        rad, ang = np.hypot(t.P[:, 0], y - 1.318), np.arctan2(t.P[:, 0], y - 1.318)
        beam = L.step(0.10, 0.05, np.abs(np.mod(ang * 16 / math.tau, 1.0) - 0.5) * (0.6 + 4 * rad)) * L.step(0.092, 0.096, rad) * L.step(0.190, 0.176, rad + 0.030 * np.mod(np.floor(ang * 16 / math.tau), 2)) * out * (t.P[:, 2] < 0)
        c, h = gilded(t, c, h, beam, 10)
        inside = r < r0 - 0.008
        c = L.mix(c, L.mix((4, 26, 34), (10, 84, 96), L.step(1.45, 1.10, y)), inside * 0.8)
        return lit(t, c), h

    def casque(t):
        c, h = black(t, 12)
        a, r, r0 = info['skin'].polar(t.P)
        y = t.P[:, 1]
        c, h = band(t, c, h, a * 0.145, y - 1.797, 0.0105, 0.066, 13, rails=False)
        rib = np.abs(np.mod(a * 14 / math.tau, 1.0) - 0.5)
        c, h = gilded(t, c, h, L.step(0.075, 0.045, np.abs(rib - 0.5)) * (y > 1.815) * (y < 1.945), 14)
        c, h = band(t, c, h, np.where(np.abs(a) > 1.0, a * 0.150, 0), np.where(np.abs(a) > 1.02, y - 1.655, 9), 0.0170, 0.094, 15)
        ridge = L.step(0.0165, 0.0135, np.abs(t.P[:, 0])) * (r > r0 + 0.0030) * (y > 1.62)
        notch = L.step(0.10, 0.22, np.abs(np.mod(np.arctan2(y - 1.80, t.P[:, 2]) / 0.085, 1.0) - 0.5))
        c, h = gilded(t, c * (1 - 0.0 * notch)[:, None], h, ridge, 16)
        c = c * (1 - 0.45 * ridge * (1 - notch))[:, None]
        low = L.step(1.66, 1.60, y)
        return L.mix(c, np.asarray(GLEAM, F) + c * 0.5, low * 0.45), h

    def masque(t):
        c, h = golden(t, 21, (146, 98, 42), (228, 180, 94), 0.10, grime=0.55, shine=0.38)
        q = np.stack([(t.P - np.asarray(MASK_AT, F))[:, k] for k in range(3)], 1) / F(MASK)
        x, y = np.abs(q[:, 0]), q[:, 1]
        front_ = q[:, 2] < -0.06
        # contour gravé de la tempe, diadème tressé sous le casque
        cut = np.zeros(len(x), F)
        for k in range(3):
            cut = np.maximum(cut, L.step(0.0030, 0.0013, np.abs(np.hypot(x - 0.150, y - 0.015) - 0.030 - 0.011 * k)) * (x > 0.125) * (y > -0.02))
        on, high = B.plait(q[:, 0], y - 0.112, 0.0190, 0.110)
        crown = (y > 0.084) * (y < 0.142) * front_
        cut = np.maximum(cut * front_, crown * (1 - on) * L.step(0.030, 0.026, np.abs(y - 0.112)) * 0.9)
        c = L.mix(c, (50, 28, 14), cut * 0.80)
        hot = np.min([np.linalg.norm((q - np.array(p, F)) * np.array(w, F), axis=1) for p, w in (((0.080, -0.005, -0.206), (1, 1.6, 0.6)), ((-0.080, -0.005, -0.206), (1, 1.6, 0.6)), ((0, -0.182, -0.226), (0.8, 2.0, 0.6)))], 0)
        c = L.mix(c, (18, 112, 122), L.step(0.060, 0.030, hot) * 0.70)
        return L.mix(c, (44, 188, 192), L.step(0.038, 0.016, hot) * 0.60), h - 0.0007 * cut

    def cape(t):
        c, h = C.cloth(t, DUSK[0], DUSK[1], 3, worn=(1.25, 12), dust=(70, 82, 82), fold=1.25, patchy=0.25)
        sheath = info['cape']
        s, y = sheath.behind(t.P), t.P[:, 1]
        a = np.abs(np.arctan2(t.P[:, 0], -t.P[:, 2]))
        r = np.hypot(t.P[:, 0], t.P[:, 2])
        worn = L.step(-0.30, 0.10, L.pmap(lambda p: L.fbm(p, 14, 3, 9), t.P))
        edge = (a - 1.66) * r
        on1, z1 = B.plait(y, edge - 0.050, 0.026, 0.150)
        on2, z2 = B.plait(s, np.where(edge > 0.090, y - 0.445, 9), 0.030, 0.170)
        rails = np.maximum(np.max([L.step(0.0036, 0.0020, np.abs(edge - q)) for q in (0.016, 0.084)], 0), np.max([L.step(0.0036, 0.0020, np.abs(y - q)) for q in (0.405, 0.485)], 0) * (edge > 0.084))
        rad, ang = np.hypot(s, y - 0.840), np.arctan2(s, y - 0.840)
        on3, z3 = B.plait(ang * 0.128, rad - 0.128, 0.034, math.tau * 0.128 / 9)
        on4, z4 = B.plait(ang * 0.050, rad - 0.050, 0.022, math.tau * 0.050 / 5)
        rails = np.maximum(rails, np.max([L.step(0.0036, 0.0020, np.abs(rad - q)) for q in (0.084, 0.172)], 0))
        on = np.maximum.reduce([on1, on2, on3, on4, rails])
        z = np.maximum.reduce([z1 * on1, z2 * on2, z3 * on3, z4 * on4, 0.6 * rails])
        c, h = C.gold(t, c, h, on * worn * 0.85, 5, (84, 58, 28), (206, 160, 86), rise=0.0009)
        c = c * (0.72 + 0.28 * np.where(on > 0.3, z, 1.0))[:, None]
        low = L.step(0.75, 0.18, y + 0.12 * L.pmap(lambda p: L.fbm(p, 9, 3, 11), t.P))
        c = L.mix(c, (14, 20, 24), low * 0.55)
        return lit(t, c, 0.85, 0.16), h

    def lame(half, period, seed, at=None):
        """Lame d'armure : bord doré, tresse au milieu ou à la hauteur at."""
        def paint(t):
            c, h = black(t, seed)
            mid = at if at is not None else None
            if mid is not None:
                c, h = band(t, c, h, t.V, t.S - mid, half, period, seed + 1, rails=False)
            return c, h
        return paint

    def tassette(t):
        c, h = black(t, 31)
        v = np.abs(t.V)
        edge = L.step(0.0030, 0.0016, np.abs(v - 0.070 * (1 - 0.25 * L.step(0.10, 0.25, t.S))))
        rad, ang = np.hypot(t.V, t.S - 0.122), np.arctan2(t.V, t.S - 0.122)
        on, z = B.plait(ang * 0.040, rad - 0.040, 0.016, math.tau * 0.040 / 6)
        c, h = gilded(t, c, h, on, 32, 0.35 + 0.65 * z)
        on, z = B.plait(t.S, t.V, 0.011, 0.060)
        c, h = gilded(t, c, h, on * (t.S > 0.182), 33, 0.35 + 0.65 * z)
        return gilded(t, c, h, edge, 34)

    def dome(t):
        c, h = black(t, 41)
        x, z = np.abs(t.P[:, 0]) - 0.372, t.P[:, 2]
        rad, ang = np.hypot(x - 0.010, z), np.arctan2(z, x - 0.010)
        on, k = B.plait(ang * 0.082, rad - 0.082, 0.022, math.tau * 0.082 / 8)
        c, h = gilded(t, c, h, on, 42, 0.35 + 0.65 * k)
        ribs = L.step(0.060, 0.030, np.abs(np.abs(np.mod(ang * 16 / math.tau, 1.0) - 0.5) - 0.5)) * L.step(0.112, 0.118, rad)
        rails = np.max([L.step(0.0030, 0.0016, np.abs(rad - q)) for q in (0.052, 0.110)], 0)
        return gilded(t, c, h, np.maximum(rails, ribs * 0.8), 43)

    def limb(gaps, golds, plaits, seed):
        """Bras ou jambe : bords dorés aux hauteurs golds, tresses (hauteur, demi-largeur, pas)."""
        def paint(t):
            c, h = black(t, seed)
            y = t.P[:, 1]
            a = np.arctan2(t.P[:, 0], -t.P[:, 2])
            r = np.hypot(t.P[:, 0], t.P[:, 2])
            for y0, half, turns, rad in plaits:
                c, h = band(t, c, h, a * rad, np.where(r > rad * 0.80, y - y0, 9), half, math.tau * rad / turns, seed + 3)
            on = np.max([L.step(w + 0.0012, w - 0.0008, np.abs(y - y0)) for y0, w in golds], 0)
            c, h = gilded(t, c, h, on, seed + 4)
            d = np.min([np.linalg.norm(t.P * np.array([0.35, 1, 0.35], F) - np.array([0, q, 0], F), axis=1) for q in gaps], 0)
            gold_ = L.step(60, 150, c.max(1))                       # l'or garde sa couleur
            return L.mix(c, np.asarray(GLEAM, F) + c * 0.40, L.step(0.058, 0.022, d) * (0.60 - 0.42 * gold_)), h
        return paint

    fire = lambda t: B.fire(t, *FLAME, 3)
    recipes = {
        'metal_noir_plastron': plastron, 'metal_noir_casque': casque, 'metal_or_masque': masque, 'drap_cape': cape,
        'metal_noir_col': lame(0.0150, 0.082, 51, 0.062), 'metal_noir_ceinte': lame(0.0085, 0.054, 53, 0.022), 'metal_noir_jupe': lame(0.0150, 0.086, 55, 0.044),
        'metal_noir_tassette': tassette, 'metal_noir_dome': dome, 'metal_noir_lame': lame(0.0125, 0.074, 57, 0.040), 'metal_noir_haute': lame(0.0160, 0.090, 59, 0.052),
        'metal_noir_bras': limb(ARM_GAPS, ((-0.120, 0.0040), (-0.174, 0.0040), (-0.228, 0.0040), (-0.282, 0.0045), (-0.446, 0.0075), (-0.634, 0.0070)), ((-0.545, 0.0135, 6, 0.060),), 61),
        'metal_noir_jambe': limb(LEG_GAPS, ((-0.250, 0.0040), (-0.290, 0.0040), (-0.329, 0.0045), (-0.474, 0.0075), (-0.752, 0.0075)), ((-0.140, 0.0180, 7, 0.085), (-0.545, 0.0170, 7, 0.079)), 63),
        'lueur_brasier': fire, 'lueur_membre': lambda t: B.fire(t, *FLAME, 5, size=0.7),
    }
    flame = B.flame_tile(*FLAME, 3)
    wrap = lambda t, low, high, seed: C.brass(t, low, high, seed, 0.12)
    ingots = {'or': GILT, 'bronze': ((66, 44, 24), (158, 108, 60)), 'fer': ((40, 42, 48), (138, 142, 148)), 'noir': ((14, 15, 19), (66, 72, 84))}
    swatches = {
        'lueur_flamme': T.Swatch(flame, 0.14, 0.09, 1.7, unit=True, shade=1.0),
        'lueur_oeil': T.Swatch(eye_tile, 0.05, 0.05, 1.0, unit=True, shade=1.0),
        'lueur_gorge': T.Swatch(eye_tile, 0.04, 0.05, 0.8, unit=True, shade=1.0),
        'lueur_perle': T.Swatch(eye_tile, 0.02, 0.02, 0.6, unit=True, shade=1.0),
        'metal_lame': T.Swatch(blade_tile, 0.24, 0.07, 1.2, unit=True),
        'metal_or_ecaille': T.Swatch(scales, 0.150, math.tau * 0.0125, 1.7, wrap=True, lie='across'),
        'metal_or_fibule': T.Swatch(brooch, 0.094, 0.094, 1.5, v0=-0.047),
        'metal_or_soleil': T.Swatch(sun_disc, 0.176, 0.176, 1.7, v0=-0.088),
        'metal_noir_bague': T.Swatch(lambda t: wrap(t, *ingots['noir'], 8), 0.10, math.tau * 0.0125, 0.9, wrap=True, lie='across'),
    }
    for k, name in enumerate(('or', 'bronze', 'fer')):
        low, high = ingots[name]
        swatches['metal_' + name] = T.Swatch(lambda t, low=low, high=high, k=k: wrap(t, low, high, 5 + k), 0.20, math.tau * 0.0125, 1.0, wrap=True, lie='across')
        swatches['metal_%s_boule' % name] = T.Swatch(nub(low, high, 9 + k), 0.05, 0.06, 0.9, unit=True)
    for k, (low, high) in enumerate((((30, 18, 14), (86, 48, 34)), ((22, 26, 34), (62, 76, 92)), ((52, 40, 24), (134, 108, 72)))):
        swatches['cuir_%d' % k] = T.Swatch(lambda t, low=low, high=high: grip(t, low, high), 0.090, math.tau * 0.0140, 1.2, wrap=True, lie='across')

    def regions(ob, p):
        if ob.name == 'plastron':
            return np.where(p[:, 2] < 0, 0, 1)
        if ob.name == 'masque':
            return np.zeros(len(p), int)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'masque':
            return np.where(p[:, 1] > 1.54, 1.75, 1.15)
        for start, value in (('plastron', 1.05), ('casque', 1.20), ('cape', 0.85), ('bras', 1.10), ('jambe', 0.88), ('feu_', 0.55), ('brasier', 0.45), ('plaques', 0.95)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'chevalier_corps': corps, 'chevalier_bras': bras, 'chevalier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


# --- Tuiles ----------------------------------------------------------------------------------------------------

def eye_tile(u, v):
    """Œil de feu : cœur blanc, iris vif, bord de nuit. v : du regard vers l'arrière."""
    n = L.gnoise(np.stack([np.cos(u * math.tau) * 3, np.sin(u * math.tau) * 3, v * 9], 1).astype(F), 3)
    c = L.mix((214, 255, 246), (34, 206, 210), L.step(0.05, 0.22, v + 0.04 * n))
    return L.mix(c, (4, 52, 80), L.step(0.22, 0.56, v + 0.05 * n))


def blade_tile(u, v):
    """Lame ancienne : gouttière sombre au milieu des plats, tranchants clairs, ébréchures, rouille."""
    q = np.abs(np.mod(u * 2 + 0.5, 1.0) - 0.5) * 2                  # 1 sur les plats, 0 aux tranchants
    n = L.fbm(np.stack([u * 9, v * 3.0, u * 0], 1).astype(F), 1.6, 3, 5)
    s = L.gnoise(np.stack([u * 60, v * 5, u * 0 + 2], 1).astype(F), 6)
    c = L.mix((104, 108, 114), (168, 170, 172), np.clip(0.5 + 0.5 * n + 0.25 * s, 0, 1))
    c = L.mix(c, (62, 64, 72), L.step(0.74, 0.86, q) * 0.75)
    c = L.mix(c, (212, 214, 214), L.step(0.16, 0.04, q) * 0.7)
    c = L.mix(c, (112, 62, 36), L.step(0.18, 0.55, n) * 0.55)
    return L.mix(c, (18, 78, 88), L.step(0.30, 0.04, v) * 0.75)


def scales(t):
    """Serpent d'or : écailles en quinconce."""
    c, h = C.brass(t, *GILT, 4, 0.05)
    turn = t.V / (math.tau * 0.0125)
    x, y = turn * 8, t.S / 0.0125
    row = np.floor(y)
    x = x + 0.5 * np.mod(row, 2)
    d = np.hypot((np.mod(x, 1) - 0.5) * 1.15, np.mod(y, 1) - 0.15)
    edge = L.step(0.42, 0.62, d)
    return c * (1 - 0.62 * edge)[:, None], h - 0.0009 * edge


def brooch(t):
    """Fibule ronde : tresse en couronne."""
    c, h = C.brass(t, *GILT, 6, 0.05)
    x, y = t.V, t.S - 0.047
    rad, ang = np.hypot(x, y), np.arctan2(x, y)
    on, z = B.plait(ang * 0.028, rad - 0.030, 0.0125, math.tau * 0.028 / 7)
    hole = L.step(0.0170, 0.0180, rad) * L.step(0.0440, 0.0430, rad)
    c = L.mix(c, (36, 22, 14), hole * (1 - on) * 0.85)
    return c, h + 0.0010 * on * z


def sun_disc(t):
    """Médaillon au soleil : deux couronnes tressées, de courts rayons droits au centre, fond noirci."""
    c, h = C.brass(t, *GILT, 7, 0.05)
    x, y = t.V, t.S - 0.088
    rad, ang = np.hypot(x, y), np.arctan2(x, y)
    a, za = B.plait(ang * 0.062, rad - 0.0605, 0.0120, math.tau * 0.062 / 11)
    b, zb = B.plait(ang * 0.030, rad - 0.0340, 0.0085, math.tau * 0.030 / 7)
    field = L.step(0.0475, 0.0485, rad) * L.step(0.0735, 0.0725, rad) * (1 - a) + L.step(0.0245, 0.0255, rad) * L.step(0.0435, 0.0425, rad) * (1 - b)
    c = L.mix(c, (22, 18, 18), np.clip(field, 0, 1) * 0.90)
    ray = L.step(0.10, 0.20, np.abs(np.mod(ang * 12 / math.tau, 1.0) - 0.5)) * (rad < 0.024)
    c = L.mix(c, (40, 24, 14), ray * 0.6)
    return L.mix(c, (20, 128, 138), L.step(0.026, 0.015, rad) * 0.8), h + 0.0010 * np.maximum(a * za, b * zb)


def nub(low, high, seed):
    """Clou, perle ou pommeau : lumière au pôle, creux au pied."""
    def paint(u, v):
        n = L.gnoise(np.stack([np.cos(u * math.tau) * 2, np.sin(u * math.tau) * 2, v * 4], 1).astype(F), seed)
        c = L.mix(high, low, np.clip(L.step(0.10, 0.95, v) + 0.25 * n, 0, 1))
        return c * (1 - 0.45 * L.step(0.78, 1.0, v))[:, None]
    return paint


def grip(t, low, high):
    """Poignée ficelée : tours serrés, fil doré."""
    ph = np.mod(t.S / 0.0125 + t.V / (math.tau * 0.0140), 1.0)
    lap = L.step(0.0, 0.16, ph) * (1 - 0.5 * L.step(0.55, 1.0, ph))
    n = L.fbm(t.P, 90, 2, 3)
    c = L.mix(low, high, np.clip(0.25 + 0.65 * lap + 0.3 * n, 0, 1))
    wire = L.step(0.10, 0.05, np.abs(ph - 0.06))
    return L.mix(c, (176, 128, 62), wire * 0.8), 0.0018 * lap


# =============================================================================
# Épée
# =============================================================================

def build_sword():
    """Grande épée brisée : l'acier s'arrête à mi-lame, le feu froid continue jusqu'à la pointe."""
    print('épée', flush=True)
    s_ = 0.0024 * STEP
    f = L.Field(L.ticks(-0.175, 0.175, s_), L.ticks(-0.255, 0.620, s_), L.ticks(-0.050, 0.050, s_))

    def blade(X, Y, Z):
        w = np.clip(F(0.0520) - (Y - F(0.14)) * F(0.010), 0.004, 1)
        snap = F(0.520) + F(0.55) * X + F(0.030) * np.sin(X * F(190)) + F(0.016) * np.sin(X * F(420) + 1) - F(1.2) * np.abs(Z)
        w = w - F(0.0030) * np.clip(np.sin(Y * F(71)) * np.sin(Y * F(29) + 1) - F(0.45), 0, 1) * 2
        groove = F(0.0052) * np.clip(1 - ((np.abs(X) - F(0.0125)) / F(0.0075)) ** 2, 0, 1)
        d = (np.abs(X) / w + (np.abs(Z) + groove) / F(0.0125) - 1) * F(0.0115)
        return np.maximum(np.maximum(d, F(0.13) - Y), (Y - snap) * F(0.75))
    f.shape(blade, (-0.08, 0.120, -0.03), (0.08, 0.62, 0.03), 0.0005)
    f.box((0, 0.160, 0), (0.030, 0.034, 0.0150), 0.006, 0.006)                    # talon
    for s in (-1, 1):                                                           # garde : deux serpents tournés vers la lame
        f.path([(0, 0.128, 0), (s * 0.052, 0.122, 0), (s * 0.108, 0.138, 0), (s * 0.140, 0.182, 0), (s * 0.128, 0.220, 0)], [0.0170, 0.0120, 0.0125, 0.0120, 0.0150], 0.004, 34)
        f.ell((s * 0.122, 0.232, 0), (0.0155, 0.0230, 0.0145), 0.006, (0, 0, s * 0.35))
        f.path([(s * 0.112, 0.246, 0), (s * 0.096, 0.258, 0)], [0.0085, 0.0020], 0.003, 6)
        for k in range(6):
            q = 0.030 + 0.016 * k
            f.stroke(f.line([(s * q, 0.120 + 0.4 * max(q - 0.07, 0), -0.02), (s * (q + 0.006), 0.134 + 0.4 * max(q - 0.07, 0), -0.02)], 8), 0.0050, 0.0030, 0.001)
    f.path([(0, -0.135, 0), (0, -0.010, 0), (0, 0.118, 0)], [0.0150, 0.0185, 0.0160], 0.003, 16)
    f.path([(-0.034, -0.158, 0), (0, -0.150, 0), (0.034, -0.158, 0)], [0.0100, 0.0135, 0.0100], 0.004, 12)     # pommeau à lobes
    for x, r, y in ((-0.024, 0.0135, -0.178), (0.0, 0.0200, -0.186), (0.024, 0.0135, -0.178)):
        f.ell((x, y, 0), (r, r * 1.1, r * 0.9), 0.003)
    f.push(lambda p, n: 0.0003 * L.fbm(p, 60, 3, 5))
    iron = f.object('epee_fer', 'metal_epee', 1900, keep_largest=False)
    R.crumbs(iron)
    fire, g = L.Kitbag(), random.Random(41)
    n = 22
    y = np.linspace(0.300, 1.220, n)
    t = np.linspace(0, 1, n)
    x = 0.012 * np.sin(t * 13) * t
    r = 0.0500 * np.sqrt(np.clip(t / 0.22, 0, 1)) * (1 - 0.26 * t) * np.clip((1 - t) / 0.26, 0, 1) ** 0.7 * (1 + 0.10 * np.sin(t * 23))
    L.tube(fire, 'lueur_lame', np.stack([x, y, 0 * y], 1), np.maximum(r, 0.0008), 8, flat=0.26, up=(1.0, 0, 0), unit=True)
    for k in range(9):                                                          # langues qui courent sur la lame
        s = 1 if k % 2 else -1
        q = 0.44 + 0.070 * k + g.uniform(-0.02, 0.02)
        B.tongue(fire, (s * 0.026, q, g.uniform(-0.006, 0.006)), (s * g.uniform(0.16, 0.34), 1.0, g.uniform(-0.12, 0.12)), g.uniform(0.10, 0.17), 0.0150, g, n=7, sides=4, curl=(-s * 0.10, 0.2, 0), sway=0.18)
    for z in (-1, 1):                                                           # feu dans les gouttières
        for s in (-1, 1):
            L.tube(fire, 'lueur_lame', [(s * 0.0125, 0.200, z * 0.0085), (s * 0.0125, 0.330, z * 0.0080), (s * 0.0120, 0.500, z * 0.0072)], [0.0022, 0.0042, 0.0050], 4, flat=0.5, up=(1.0, 0, 0), unit=True)
    for s in (-1, 1):
        for z in (-1, 1):
            K.ball(fire, 'lueur_perle', (s * 0.121, 0.236, z * 0.0135), 0.0044, (0, 0, z), 3, 6)

    def fer(t):
        x, y, z = t.P.T
        c, h = black(t, 71)
        g_, hg = golden(t, 72)
        gold_ = (np.maximum(y - 0.128, 0) < 0.012) & (np.abs(x) < 0.03) & (y > 0.114) | ((np.abs(x) > 0.030) & (y > 0.10) & (np.abs(x) > 0.055 * np.clip((y - 0.10) / 0.06, 0, 1))) | (y < -0.138)
        c = np.where(gold_[:, None], g_, c)
        steel_ = (y > 0.196) & (np.abs(x) < 0.056)
        edge = L.step(0.022, 0.044, np.abs(x)) * steel_
        c = L.mix(c, (150, 156, 164), edge * 0.62)
        on, k = B.plait(y, x, 0.0070, 0.050)
        c, h = L.mix(c, g_, on * steel_ * (y < 0.40) * 0.0), h
        hold = (y > -0.132) & (y < 0.114)
        ph = np.mod(y / 0.019 + np.arctan2(x, z) / math.tau, 1)
        lap = L.step(0.0, 0.12, ph) * (1 - 0.4 * L.step(0.6, 1.0, ph))
        c = L.mix(c, np.asarray((46, 38, 40), F) * (0.45 + 0.75 * lap)[:, None], hold.astype(F))
        c = L.mix(c, (190, 140, 70), (L.step(0.09, 0.05, np.abs(ph - 0.06)) * hold) * 0.85)
        c = L.mix(c, (24, 150, 158), L.step(0.36, 0.53, y) * 0.62)
        return c, h * (1 - hold) + 0.0020 * lap * hold

    flame = B.flame_tile(FLAME[0], (28, 188, 198), (6, 84, 116), 6)
    recipes = {'metal_epee': fer}
    swatches = {
        'lueur_lame': T.Swatch(flame, 0.30, 0.09, 1.7, unit=True, shade=1.0),
        'lueur_flamme': T.Swatch(B.flame_tile(*FLAME, 3), 0.14, 0.09, 1.5, unit=True, shade=1.0),
        'lueur_perle': T.Swatch(eye_tile, 0.02, 0.02, 0.6, unit=True, shade=1.0),
    }
    return T.finish({'epee': [iron] + fire.objects('feu', 75)}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, swatches, up=(0, math.sin(0.5), math.cos(0.5)), lay=R.LAY, **dict(QUALITY, size=QUALITY['size'] // 2))


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        main()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_sword()
