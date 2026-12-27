"""Troll n° 3 d'Opus : le Pilleur de clochers.

Les trolls ne supportent pas le son des cloches : celui-ci les a toutes volées, et le reste du
sanctuaire avec. Un carillon au cou, un panneau de portail sculpté en tablier, un pagne de
bardeaux, et pour massue la plus grosse cloche au bout de son mouton. L'aube l'a surpris une fois :
des orgues de basalte lui ont poussé sur le dos, les épaules et le crâne, et la moitié de son
visage est restée de pierre ; il y a planté les cierges de l'autel.

python opus_3.py <copie du jeu> <dossier de sortie> [brouillon] [visage] [corps|arme]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
FACE = 'visage' in sys.argv[3:]  # la tête seule, pour la mettre au point
ONLY = [a for a in sys.argv[3:] if a in ('corps', 'arme')]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), os.path.dirname(HERE), HERE]
import numpy as np

import forme
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_orgues as O
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT and not FACE else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=24)
rnd = random.Random(33)
EARTH = dict(low=(53, 45, 42), high=(126, 109, 95), warm=(132, 84, 61), cool=(70, 67, 75))
HAIR = ((22, 18, 17), (58, 50, 45), (122, 112, 101))
HELD_UP = np.array([0.0, math.sin(0.5), math.cos(0.5)])
FLESH = {name: (0.80, 1.03, 1.08) for name in ('derme', 'derme_bras', 'derme_jambe')}
BELL_S, BELL_V = 0.36, 0.90  # taille peinte d'une cloche : du haut au bord puis dedans, et le tour


# --- Signes rupestres ----------------------------------------------------------

def _circle(r, n=22):
    return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.tau, n)]


SIGNS = [
    [[((0.05 + 0.036 * a) * math.cos(a), (0.05 + 0.036 * a) * math.sin(a)) for a in np.linspace(0, math.tau * 1.75, 40)]],
    [[(-0.44, 0.10), (-0.40, -0.06), (-0.28, -0.16), (0.26, -0.16), (0.40, -0.02), (0.46, 0.16)], [(-0.36, -0.28), (0.36, -0.28)]] + [[(x, -0.16), (x + 0.01, 0.07)] for x in (-0.24, -0.12, 0.0, 0.12, 0.24)],
    [_circle(0.40), _circle(0.25), _circle(0.09)],
    [[(-0.36, 0.06), (0.08, 0.08), (0.22, 0.20), (0.40, 0.14)], [(-0.34, -0.06), (0.12, -0.06)], [(-0.31, 0.04), (-0.34, -0.36)], [(-0.19, -0.05), (-0.17, -0.36)], [(0.03, -0.05), (0.01, -0.36)], [(0.13, 0.0), (0.17, -0.36)], [(0.25, 0.21), (0.18, 0.44)], [(0.22, 0.32), (0.34, 0.46)]],
    [[(-0.45, -0.22), (-0.30, 0.22), (-0.15, -0.22), (0.0, 0.22), (0.15, -0.22), (0.30, 0.22), (0.45, -0.22)]],
    [_circle(0.18)] + [[(0.27 * math.cos(a), 0.27 * math.sin(a)), (0.43 * math.cos(a), 0.43 * math.sin(a))] for a in np.arange(9) / 9 * math.tau],
    [[(-0.44, -0.08), (-0.40, -0.22), (-0.28, -0.32), (0.26, -0.32), (0.40, -0.18), (0.46, 0.0)], [(-0.36, -0.43), (0.36, -0.43)]] + [[(x, -0.32), (x + 0.01, -0.11)] for x in (-0.24, -0.12, 0.0, 0.12, 0.24)] + [[(0.13 * math.cos(a), 0.20 + 0.13 * math.sin(a)) for a in np.linspace(0, math.tau, 14)]] + [[(0.20 * math.cos(a), 0.20 + 0.20 * math.sin(a)), (0.30 * math.cos(a), 0.20 + 0.30 * math.sin(a))] for a in np.arange(7) / 7 * math.tau],
    [[(-0.42, 0.0), (-0.12, 0.17), (0.22, 0.0), (-0.12, -0.17), (-0.42, 0.0)], [(0.22, 0.0), (0.42, 0.16), (0.42, -0.16), (0.22, 0.0)]],
]


def sign(kind, x, y):
    """Distance (en parts de case) aux traits d'un signe gravé, x et y de -0,5 à 0,5."""
    p = np.stack([x, y, x * 0], 1).astype(F)
    d = np.full(len(x), 9.0, F)
    for line in SIGNS[kind % len(SIGNS)]:
        d = np.minimum(d, L.seg_dist(p, np.array([(a, b, 0) for a, b in line], F))[0])
    return d


# --- Cloches ---------------------------------------------------------------------

BELL = [(0.0, 0.03), (0.0, 0.34), (0.030, 0.455), (0.085, 0.515), (0.17, 0.545), (0.34, 0.580), (0.52, 0.640), (0.68, 0.730), (0.80, 0.830), (0.90, 0.935), (0.965, 1.0), (1.0, 0.995), (1.0, 0.90), (0.92, 0.83), (0.66, 0.62), (0.10, 0.42)]
BELL_LIGHT = (1, 2, 4, 6, 7, 8, 10, 11, 12, 14, 15)  # rangs gardés pour les petites


def bell(bag, mat, crown, down, r, high, sides=16, variant=0, chip=0.0, seed=1, face=None, rows=None):
    """Cloche : du cerveau (crown) à la bouche, dans la direction down. chip : éclat au bord ;
    rows : rangs de BELL à garder (petites cloches)."""
    g = random.Random(seed)
    d = L.unit(down)
    u = np.asarray(face if face is not None else (0, 0, -1), float)
    u = L.unit(u - d * (u @ d))
    w = np.cross(d, u)
    prof = [BELL[k] for k in rows] if rows else BELL
    a = np.arange(sides) / sides * math.tau
    gap = np.zeros(sides)
    if chip:
        k = g.randrange(sides)
        for j, q in ((-1, 0.45), (0, 1.0), (1, 0.8), (2, 0.25)):
            gap[(k + j) % sides] = chip * q
    P = []
    for h, q in prof:
        cut = np.maximum(h - (1 - gap), 0) if h > 0.6 else gap * 0
        P.append(np.asarray(crown) + ((h - cut) * high)[:, None] * d + q * r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    out = [p[0] for p in prof]
    n = out.index(1.0) + 1 if out.count(1.0) == 1 else 12
    S = np.array([0.80 * h for h in out[:n]] + [0.82 + 0.18 * (1 - h) for h in out[n:]]) * BELL_S
    bag.grid(mat, np.array(P), S + T.VARIANT * variant, np.linspace(0, 1, sides + 1) * BELL_V, closed=True)
    return np.asarray(crown) + d * high


def clapper(bag, mat, crown, down, r, high, full=True):
    """Battant : tige et boule qui dépasse un peu de la bouche."""
    d = L.unit(down)
    rows = ((0.30, 0.10), (0.78, 0.11), (0.86, 0.24), (0.95, 0.32), (1.04, 0.20), (1.10, 0.07)) if full else ((0.70, 0.11), (0.90, 0.31), (1.03, 0.22), (1.09, 0.06))
    L.tube(bag, mat, [np.asarray(crown) + d * high * q for q, _ in rows], [r * w for _, w in rows], 7 if full else 5)


def grelot(bag, mat, at, down, r, variant=0):
    """Petit grelot rond fendu."""
    d = L.unit(down)
    u = L.unit(np.cross(d, [0.31, 0.2, 0.93]))
    w = np.cross(d, u)
    a = np.arange(8) / 8 * math.tau
    P = [np.asarray(at) + d * r * (1 - math.cos(b)) * 1.02 + r * max(math.sin(b), 0.03) * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for b in np.linspace(0.05, math.pi, 6)]
    bag.grid(mat, np.array(P), np.linspace(0, 1, 6), np.linspace(0, 1, 9), closed=True)


def bronze(t, k):
    """Cloches de bronze : frise de signes en relief, filets, vert-de-gris, chocs brillants.
    S : du haut (0) au bord (0,80 × BELL_S), puis l'intérieur sombre."""
    v, u = t.S / BELL_S, t.V / BELL_V
    a = L.pmap(lambda p: L.fbm(p, 10, 4, 3 + k), t.P)
    fine = L.pmap(lambda p: L.fbm(p, 60, 3, 9 + k), t.P)
    c = L.mix((62, 45, 24), (134, 98, 50), L.step(-0.45, 0.45, a + 0.4 * fine))
    h = 0.0005 * fine
    rise = np.zeros(len(t), F)
    for y, wd, up_ in ((0.085, 0.010, 1.0), (0.118, 0.006, 0.7), (0.285, 0.006, 0.7), (0.312, 0.010, 1.0), (0.545, 0.007, 0.8), (0.665, 0.012, 1.1), (0.700, 0.006, 0.7), (0.772, 0.010, 0.9)):
        rise = np.maximum(rise, up_ * np.sqrt(np.clip(1 - ((v - y) / wd) ** 2, 0, 1)))
    cells = (9, 7, 11)[k % 3]
    x = u * cells
    i = np.floor(x).astype(int)
    band = L.step(0.128, 0.134, v) * L.step(0.276, 0.270, v)
    m = np.nonzero(band > 0)[0]
    if len(m):
        d = np.full(len(m), 9.0, F)
        for kind in range(cells):
            q = i[m] == kind
            if q.any():
                d[q] = sign(kind * 3 + k, (x[m][q] - kind - 0.5) * 1.12, -(v[m][q] - 0.202) / 0.142 * 1.10)
        rise[m] = np.maximum(rise[m], 0.9 * np.sqrt(np.clip(1 - (d / 0.052) ** 2, 0, 1)))
        c[m] = c[m] * 0.82
    # rang de festons sous la panse
    fest = np.abs(np.abs(((u * cells * 2) % 1) - 0.5) * 2 * 0.050 - (0.615 - v) * 0.9)
    rise = np.maximum(rise, 0.7 * np.sqrt(np.clip(1 - (fest / 0.007) ** 2, 0, 1)) * (v > 0.555) * (v < 0.625))
    h = h + 0.0036 * rise
    drip = L.pmap(lambda p: L.gnoise(p, 21 + k), np.stack([u * 34, v * 2.4, u * 0 + k], 1).astype(F))
    green = L.step(-0.10, 0.42, 0.9 * a + 0.55 * drip + 0.25 * fine - 0.55 * rise + 0.20 * L.step(0.78, 0.55, v))
    c = L.mix(c, L.mix((44, 86, 74), (108, 150, 128), L.step(-0.4, 0.5, fine + 0.4 * drip)), green * 0.86)
    c = L.mix(c, (188, 146, 82), L.step(0.55, 1.0, rise) * L.step(0.35, -0.15, a) * 0.60)
    dent = L.step(0.965, 0.995, L.pmap(lambda p: L.ridges(p, 13, 1, 31 + k), t.P)) * L.step(0.05, 0.4, a)
    c = L.mix(c, (186, 150, 92), dent * 0.7)
    lip = L.step(0.735, 0.785, v) * L.step(-0.2, 0.3, fine + 0.3)
    c = L.mix(c, (168, 128, 72), lip * 0.45)
    inner = L.step(0.803, 0.815, v)
    return L.mix(c, (22, 20, 18), inner * 0.86), h * (1 - inner)


def stolen_tiles():
    """Échantillons communs au corps et à la massue."""
    return {
        'corde': T.Swatch(lambda t: M.cord(t, (46, 36, 26), (118, 98, 70), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.5, wrap=True, lie='across'),
        'metal_chaine': T.Swatch(lambda t: M.iron(t, (46, 42, 40), (96, 90, 84), (104, 54, 30), 0.55, 4), 0.09, 0.04, 1.2, wrap=True, lie='across'),
    }


# =============================================================================
# Corps
# =============================================================================

def body():
    """Vieux troll noueux : épaules larges, thorax bardé de muscles secs, ventre dur."""
    f = L.Field(L.ticks(-0.74, 0.74, 0.0058 * STEP, (-0.27, 0.27, 0.0027 * STEP)),
                L.ticks(0.52, 1.92, 0.0058 * STEP, (1.24, 1.76, 0.0027 * STEP)),
                L.ticks(-0.66, 0.56, 0.0058 * STEP, (-0.62, -0.06, 0.0027 * STEP)))
    f.ell((0, 0.74, 0.0), (0.285, 0.165, 0.225), 0.05)
    f.ell((0, 0.935, -0.040), (0.312, 0.215, 0.246), 0.06)
    f.ell((0, 1.190, 0.015), (0.404, 0.275, 0.280), 0.06)
    f.ell((0, 1.365, 0.110), (0.408, 0.225, 0.255), 0.06)
    f.ell((0.410, 1.365, 0.015), (0.195, 0.158, 0.192), 0.05, both=True)
    f.ell((0, 1.440, -0.070), (0.205, 0.160, 0.190), 0.06)
    # pectoraux plats et larges, attachés à l'épaule
    f.ell((0.168, 1.264, -0.190), (0.182, 0.092, 0.074), 0.034, (0.20, 0.34, -0.20), both=True)
    f.ell((0.292, 1.326, -0.138), (0.108, 0.074, 0.074), 0.045, (0.1, 0.5, -0.45), both=True)
    # grand droit et obliques
    for y, z, w in ((1.108, -0.256, 0.074), (1.015, -0.262, 0.070), (0.925, -0.256, 0.066)):
        f.ell((0.070, y, z), (w, 0.050, 0.038), 0.022, both=True)
    for k in range(4):  # dentelés, en doigts sur les côtes
        f.ell((0.288 - 0.004 * k, 1.150 - 0.062 * k, -0.128 + 0.012 * k), (0.052, 0.024, 0.066), 0.020, (0.0, 0.75, 0.42), both=True)
    f.ell((0.262, 0.930, -0.085), (0.086, 0.090, 0.105), 0.045, both=True)
    f.path([(0.045, 1.352, -0.250), (0.20, 1.392, -0.196), (0.37, 1.440, -0.084)], [0.016, 0.021, 0.018], 0.040, 16, both=True)
    f.ell((0, 0.885, -0.300), (0.013, 0.020, 0.024), 0.018, None, 'cut')
    f.stroke(f.line([(0, 1.30, -0.30), (0, 1.20, -0.30), (0, 1.05, -0.30), (0, 0.93, -0.30)], 20), 0.015, 0.0080, 0.002, taper=0.4)
    for s in (-1, 1):
        f.stroke(f.line([(s * 0.03, 1.176, -0.31), (s * 0.15, 1.160, -0.30), (s * 0.29, 1.215, -0.21), (s * 0.35, 1.285, -0.12)], 18), 0.020, 0.0100, 0.003, wobble=0.004)
        for k, y in enumerate((1.062, 0.970)):
            f.stroke(f.line([(s * 0.01, y, -0.31), (s * 0.08, y - 0.004, -0.31), (s * 0.145, y + 0.012, -0.28)], 14), 0.013, 0.0070, 0.002, wobble=0.003, seed=k)
        f.stroke(f.line([(s * 0.150, 1.140, -0.29), (s * 0.158, 1.030, -0.29), (s * 0.138, 0.900, -0.29)], 16), 0.016, 0.0075, 0.002, wobble=0.004)
        for k in range(3):                                                            # plis de la taille
            f.stroke(f.line([(s * 0.17, 0.922 - 0.030 * k, -0.27), (s * 0.27, 0.908 - 0.034 * k, -0.20), (s * 0.33, 0.920 - 0.034 * k, -0.06)], 14), 0.012, 0.0048, 0.002, wobble=0.004, seed=k)
    return f


def head(f):
    """Vieux roi des roches : arcade en surplomb, nez en bec cassé, joues creuses, rictus."""
    h = A.Local(f, (0, 1.524, -0.235), pitch=0.03)
    h.ell((0, 0.046, -0.030), (0.160, 0.146, 0.182), 0.04)
    h.ell((0, 0.070, 0.084), (0.136, 0.078, 0.080), 0.035)
    h.path([(-0.152, -0.070, -0.02), (-0.150, -0.168, 0.070), (-0.088, -0.226, 0.180), (0, -0.238, 0.212), (0.088, -0.226, 0.180), (0.150, -0.168, 0.070), (0.152, -0.070, -0.02)], [0.046, 0.057, 0.054, 0.054, 0.054, 0.057, 0.046], 0.035, 30)
    h.ell((0, -0.175, 0.050), (0.138, 0.100, 0.140), 0.05)
    h.ell((0, -0.112, 0.138), (0.106, 0.064, 0.082), 0.035)
    h.ell((0.126, -0.040, 0.122), (0.052, 0.031, 0.055), 0.018, (0, -0.5, 0.36), both=True)          # pommettes
    h.ell((0.146, -0.116, 0.106), (0.030, 0.044, 0.046), 0.030, None, 'cut', both=True)              # joues creuses
    # arcade : lourde, en V, plus haute et plus en avant sur les côtés
    h.path([(-0.168, 0.030, 0.088), (-0.108, 0.064, 0.166), (-0.044, 0.036, 0.204), (0, 0.020, 0.202), (0.044, 0.036, 0.204), (0.108, 0.064, 0.166), (0.168, 0.030, 0.088)], [0.022, 0.036, 0.034, 0.027, 0.034, 0.036, 0.022], 0.016, 40)
    h.ell((0.080, -0.006, 0.214), (0.050, 0.030, 0.040), 0.016, None, 'cut', both=True)
    A.eye_hole(h, 0.080, -0.002, 0.152, 0.0320, wide=1.04, tall=0.50, slant=0.28, droop=0.07)
    # nez : arête, bosse de la fracture, bout large et crochu
    h.path([(0, 0.022, 0.194), (-0.004, 0.000, 0.244), (-0.010, -0.034, 0.288), (-0.005, -0.076, 0.316)], [0.022, 0.028, 0.031, 0.034], 0.012, 30)
    h.ell((-0.009, -0.016, 0.268), (0.029, 0.027, 0.024), 0.010)
    h.ell((-0.002, -0.098, 0.312), (0.043, 0.038, 0.043), 0.014)
    h.ell((0.044, -0.090, 0.262), (0.031, 0.027, 0.039), 0.010, (0, 0.2, -0.28), both=True)
    h.path([(0.024, -0.130, 0.294), (0.031, -0.112, 0.276), (0.036, -0.092, 0.254)], [0.011, 0.0145, 0.008], 0.005, 10, 'cut', both=True)
    # rictus : la lèvre se relève sur les défenses
    h.path([(-0.122, -0.170, 0.110), (-0.074, -0.150, 0.196), (0, -0.162, 0.236), (0.074, -0.150, 0.196), (0.122, -0.170, 0.110)], [0.007, 0.017, 0.015, 0.017, 0.007], 0.007, 34, 'cut')
    h.ell((0, -0.160, 0.156), (0.092, 0.022, 0.080), 0.01, None, 'cut')
    h.path([(-0.120, -0.152, 0.122), (-0.072, -0.126, 0.204), (0, -0.142, 0.240), (0.072, -0.126, 0.204), (0.120, -0.152, 0.122)], [0.009, 0.012, 0.013, 0.012, 0.009], 0.010, 34)
    h.path([(-0.120, -0.188, 0.122), (-0.074, -0.184, 0.210), (0, -0.190, 0.252), (0.074, -0.184, 0.210), (0.120, -0.188, 0.122)], [0.009, 0.016, 0.020, 0.016, 0.009], 0.010, 34)
    h.ell((0, -0.246, 0.220), (0.058, 0.040, 0.044), 0.02)
    h.path([(0.056, -0.078, 0.244), (0.102, -0.100, 0.204), (0.136, -0.150, 0.130), (0.138, -0.205, 0.100)], [0.012, 0.017, 0.014, 0.009], 0.018, 20, both=True)
    # oreilles pointues, couchées en arrière, bord roulé, une entaillée
    flat = ((-0.30, 0.12, 1.0), 0.28)
    h.path([(0.150, -0.002, -0.020), (0.230, 0.040, -0.044), (0.308, 0.072, -0.074), (0.396, 0.092, -0.112)], [0.036, 0.058, 0.042, 0.006], 0.02, 24, flat=flat, both=True)
    h.path([(0.180, 0.002, 0.004), (0.238, 0.036, -0.018), (0.306, 0.066, -0.050), (0.364, 0.084, -0.082)], [0.015, 0.037, 0.026, 0.005], 0.009, 20, 'cut', flat=(flat[0], 0.42), both=True)
    h.path([(0.184, -0.018, 0.006), (0.230, 0.002, -0.004), (0.272, 0.018, -0.024)], [0.009, 0.011, 0.004], 0.012, 12, both=True)
    h.ell((-0.312, 0.022, -0.07), (0.014, 0.024, 0.05), 0.006, (0, 0, 0.5), 'cut')
    # rides
    for k, (y, w) in enumerate(((0.098, 0.116), (0.118, 0.110))):
        h.stroke([(x * w, y - 0.012 * x * x - 0.012 * math.exp(-(x * 3) ** 2), 0.17) for x in np.linspace(-1, 1, 9)], 0.0098, 0.0054, 0.0030, wobble=0.004, seed=k)
    h.stroke([(0.012, 0.010, 0.234), (0.019, 0.048, 0.234), (0.010, 0.082, 0.205)], 0.0076, 0.0084, 0.002, both=True)
    for k in range(4):
        h.stroke([(0.116, -0.004 - 0.010 * k, 0.146), (0.142, 0.004 - 0.020 * k, 0.110), (0.163, 0.010 - 0.032 * k, 0.064)], 0.0058, 0.0038, 0.0014, both=True)
    for k in range(3):
        h.stroke([(0.040, -0.034 - 0.011 * k, 0.200), (0.078, -0.050 - 0.012 * k, 0.190), (0.118, -0.040 - 0.013 * k, 0.154)], 0.0062, 0.0046, 0.0018, both=True)
    for k in range(4):
        h.stroke([(0.030, 0.006 - 0.012 * k, 0.228), (-0.004, 0.000 - 0.012 * k, 0.270), (-0.034, 0.006 - 0.012 * k, 0.228)], 0.0050, 0.0036, 0.0012)
    h.stroke([(0.062, -0.070, 0.246), (0.106, -0.106, 0.198), (0.136, -0.166, 0.120), (0.124, -0.214, 0.108)], 0.0100, 0.0090, 0.0030, both=True)
    h.stroke([(0.108, -0.074, 0.184), (0.140, -0.114, 0.124), (0.148, -0.164, 0.080)], 0.0085, 0.0054, 0.0022, both=True)
    h.stroke([(-0.05, -0.214, 0.244), (0, -0.220, 0.258), (0.05, -0.214, 0.244)], 0.0100, 0.0062, 0.002)
    for x in (-0.058, -0.038, -0.018, 0.004, 0.024, 0.044, 0.062):
        h.stroke([(x, -0.178, 0.262), (x * 1.05, -0.194, 0.266), (x * 1.08, -0.208, 0.248)], 0.0044, 0.0020, 0.0008)
        h.stroke([(x, -0.122, 0.244), (x * 1.05, -0.138, 0.250)], 0.0040, 0.0020, 0.0006, n=8)
    h.lumps([(-0.036, -0.070, 0.33, 0.011, 0.009), (-0.028, -0.082, 0.34, 0.007, 0.006), (-0.114, -0.064, 0.17, 0.012, 0.009), (-0.102, -0.080, 0.18, 0.008, 0.006), (-0.054, 0.090, 0.18, 0.010, 0.007), (-0.040, -0.232, 0.26, 0.011, 0.008), (-0.122, -0.154, 0.13, 0.010, 0.007), (0.012, 0.106, 0.17, 0.008, 0.005)])
    return h


# --- Orgues --------------------------------------------------------------------------

def back_heights(x, y, top, near, gap, g):
    """Grandes orgues du dos : les plus hautes derrière la tête, en escalier vers les reins."""
    if abs(x) > 0.345 or y > 0.130 or (top is None and gap > 0.030):
        return None
    root = near if top is None else top
    crest = 0.625 - 0.95 * abs(x + 0.055) ** 1.05 - 1.02 * max(0.0, 0.055 - y) + g.uniform(-0.065, 0.045)
    if crest < root - 0.03 and abs(x) > 0.22:
        return None
    return (near - g.uniform(0.05, 0.20) if top is None else top - 0.20, max(root + g.uniform(0.030, 0.070), crest))


def crown_heights(x, y, top, near, gap, g):
    """Couronne de pierre : ras du front, plus haute vers la nuque et du côté pétrifié."""
    if top is None:
        return None
    e = math.hypot(x / 0.150, (y + 0.010) / 0.168)
    if e > 1.05 or e < 0.42 or y > (0.122 if x > 0.012 else 0.104):
        return None
    rim = float(L.step(0.45, 0.95, e))
    return top - 0.050, top + 0.012 + rim * (0.022 + 0.080 * float(L.step(0.09, -0.10, y)) + 0.022 * (x > 0) + 0.050 * float(L.step(0.03, 0.11, x)) * float(L.step(-0.08, 0.04, y))) + g.uniform(-0.012, 0.024)


def shoulder_heights(x, y, top, near, gap, g):
    e = math.hypot(x / 0.152, (y + 0.012) / 0.168)
    if top is None or e > 1.0 or (y > 0.085 and x < -0.04):  # cette place-là affleurerait dans le torse
        return None
    return top - 0.090, top + 0.026 + 0.125 * (1 - e) ** 0.9 + g.uniform(-0.018, 0.030)


def elbow_heights(x, y, top, near, gap, g):
    e = math.hypot(x / 0.066, y / 0.070)
    if top is None or e > 1.0:
        return None
    return top - 0.045, top + 0.016 + 0.062 * (1 - e) + g.uniform(-0.008, 0.016)


def shin_heights(x, y, top, near, gap, g):
    e = math.hypot(x / 0.074, (y - 0.02) / 0.150)
    if top is None or e > 1.0:
        return None
    return top - 0.045, top + 0.010 + 0.040 * (1 - e) + 0.10 * max(0.0, y) + g.uniform(-0.007, 0.012)


def swell(rock, share, shards):
    """Bourrelet de chair au pied des colonnes, puis éclats de pierre : facettes presque planes."""
    def fn(p, n):
        r = rock.value(p)
        w = share(p)
        off = np.zeros(len(p), F)
        m = np.nonzero(w > 0.02)[0]
        if len(m):
            i, _, edge, plane = shards(p[m])
            lean = np.clip((n[m] * shards.n[i]).sum(1), 0.5, 1)
            off[m] = np.clip(-plane / lean, -0.012, 0.012) * 0.90 * L.step(0.30, 0.62, w[m] + 0.55 * (shards.tone[i] - 0.5)) - 0.0022 * L.step(0.004, 0.0, edge) * w[m]
        return off + 0.0110 * np.exp(-(((r - 0.018) / 0.014) ** 2)) + 0.0024 * L.fbm(p, 19, 3, 3) * (1 - w)
    return fn


def candle(bag, wax, glow, at, up, high, r, seed=1):
    """Cierge coulé sur la pierre : flaque, fût, coulures, mèche et flamme."""
    g = random.Random(seed)
    n = L.unit(up)
    u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
    w = np.cross(n, u)
    a = np.arange(8) / 8 * math.tau
    ring_ = lambda q, h, jit=0.0: np.asarray(at) + n * h + (q * (1 + jit * np.sin(np.arange(8) * 2.3 + seed)))[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)
    lean = u * g.uniform(-0.06, 0.06) + w * g.uniform(-0.06, 0.06)
    rows = [(1.95, -0.004, 0.16), (1.75, 0.005, 0.14), (1.18, 0.010, 0.10), (1.02, high * 0.40, 0.05), (1.0, high * 0.92, 0.05), (0.84, high, 0.05), (0.05, high * 0.955, 0)]
    bag.grid(wax, np.array([ring_(np.full(8, r * q), h, j) + lean * max(h, 0) for q, h, j in rows]), np.array([0, 0.06, 0.12, 0.45, 0.90, 0.96, 1.0]), np.linspace(0, 1, 9), closed=True)
    for k in range(2):  # coulures
        b = g.uniform(0, math.tau)
        o = math.cos(b) * u + math.sin(b) * w
        top, low = np.asarray(at) + n * high * 0.96 + o * r * 0.90 + lean * high, np.asarray(at) + n * high * g.uniform(0.02, 0.45) + o * r * 1.12
        L.tube(bag, wax, [top, (top + low) / 2 + o * r * 0.12, low], [r * 0.14, r * 0.20, r * 0.27], 4, unit=True)
    base = np.asarray(at) + n * (high + 0.003) + lean * high
    f = r * 1.10
    b = np.arange(6) / 6 * math.tau
    P = [base + n * f * y + f * q * (np.cos(b)[:, None] * u + np.sin(b)[:, None] * w) + u * f * 0.10 * y * y * math.sin(seed) for y, q in ((0.0, 0.10), (0.45, 0.52), (1.05, 0.56), (1.9, 0.30), (3.0, 0.02))]
    bag.grid(glow, np.array(P), np.linspace(0, 1, 5), np.linspace(0, 1, 7), closed=True)
    return base + n * f * 1.2


def shingle_rows(bag, mat, field, rows, seed=1):
    """Pagne de bardeaux en pointe, rangs décalés ; rows : (haut, longueur, largeur, écart, nombre,
    part déjà cachée du bardeau peint)."""
    g = random.Random(seed)
    for r, (y, ln, wd, lift, count, skip) in enumerate(rows):
        for k in range(count):
            a = math.tau * (k + 0.5 * (r % 2)) / count + g.uniform(-0.02, 0.02)
            p = field.around(y, a)
            out = np.array([math.sin(a), 0, -math.cos(a)])
            s = np.array([math.cos(a), 0, math.sin(a)])
            low = field.around(y - ln * 0.9, a)
            q = p + out * lift
            tilt = 0.16 + 0.05 * r + g.uniform(-0.04, 0.06)
            if low is not None:
                tilt = max(tilt, ((low - p) @ out) / (ln * 0.9) + 0.06)
            down = L.unit(np.array([0, -1.0, 0]) + out * tilt + s * g.uniform(-0.07, 0.07))
            n = L.unit(np.cross(s, down))
            n = n * (1 if n @ out > 0 else -1)
            w, e = wd / 2 * g.uniform(0.90, 1.08), g.uniform(-0.012, 0.012)
            shape = [(-w, 0.0), (-w * 1.03, ln * 0.70 + e), (0.0, ln * g.uniform(0.94, 1.06)), (w * 1.03, ln * 0.70 - e), (w, 0.0)]
            th = 0.011
            front = [q + s * x + down * y_ for x, y_ in shape]
            back = [v - n * th for v in front]
            shift = T.VARIANT * g.randrange(4)
            uv = [(y_ + skip + shift, x) for x, y_ in shape]
            verts = front + back
            faces = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)]
            uvs = uv + uv[::-1]
            for i in range(4):
                faces.append((i, 5 + i, 6 + i, i + 1))
                uvs += [uv[i], (uv[i][0] + 0.004, uv[i][1]), (uv[i + 1][0] + 0.004, uv[i + 1][1]), uv[i + 1]]
            if np.cross(front[1] - front[0], front[2] - front[0]) @ n < 0:
                faces = [f[::-1] for f in faces]
                back_uv, i = [], 0
                for f in faces:
                    back_uv += uvs[i:i + len(f)][::-1]
                    i += len(f)
                uvs = back_uv
            bag.add(mat, verts, faces, uvs)


def knocker():
    """Heurtoir : gueule de bête en bronze qui tient l'anneau."""
    f = L.Field(L.ticks(-0.10, 0.10, 0.0022 * STEP), L.ticks(-0.11, 0.10, 0.0022 * STEP), L.ticks(-0.075, 0.03, 0.0022 * STEP))
    f.ell((0, 0, 0.004), (0.082, 0.082, 0.014), 0.004)
    f.path([(0.070 * math.cos(a), 0.070 * math.sin(a), -0.010) for a in np.linspace(0, math.tau, 30)], 0.0050, 0.004, 50)
    h = A.Local(f, (0, 0.004, -0.004))
    h.ell((0, 0, 0.012), (0.052, 0.050, 0.030), 0.012)
    h.ell((0, -0.014, 0.034), (0.026, 0.021, 0.022), 0.010)
    h.ell((0, -0.004, 0.050), (0.013, 0.009, 0.010), 0.005)
    h.path([(0.004, 0.016, 0.040), (0.024, 0.024, 0.036), (0.042, 0.012, 0.024)], [0.006, 0.009, 0.006], 0.005, 12, both=True)
    h.ell((0.021, 0.010, 0.038), (0.009, 0.0065, 0.010), 0.003, None, 'cut', both=True)
    h.ell((0.021, 0.010, 0.033), (0.0068, 0.0060, 0.0068), 0.002, both=True)
    h.path([(-0.030, -0.027, 0.026), (0, -0.031, 0.052), (0.030, -0.027, 0.026)], [0.004, 0.007, 0.004], 0.004, 14, 'cut')
    h.path([(0.026, 0.040, 0.012), (0.046, 0.056, 0.016), (0.052, 0.040, 0.022)], [0.010, 0.012, 0.007], 0.006, 12, both=True)
    for k in range(9):  # crinière gravée
        a = math.pi * (0.02 + 0.96 * k / 8)
        h.stroke([(0.044 * math.cos(a), 0.044 * math.sin(a), 0.020), (0.064 * math.cos(a + 0.18), 0.064 * math.sin(a + 0.18), 0.012)], 0.0050, 0.0042, 0.001, 0.4, 10)
    return f.object('heurtoir', 'metal_bronze', 860)


def face_share(q, n):
    """Part de pierre du visage, dans le repère de la tête (x, y, f) : la moitié +x, sauf le nez,
    la paupière et l'oreille."""
    x, y, f = q[:, 0], q[:, 1], q[:, 2]
    bound = 0.012 + 0.050 * L.step(0.045, -0.020, y)
    w = L.step(-0.010, 0.012, x - bound + 0.022 * n) * L.step(0.176, 0.160, x) * L.step(-0.235, -0.205, y + 0.02 * n) * L.step(-0.060, -0.030, f)
    lid = np.sqrt(((x - 0.080) / 0.042) ** 2 + ((y + 0.004) / 0.027) ** 2)
    lip = np.sqrt((x / 0.105) ** 2 + ((y + 0.168) / 0.036) ** 2)
    return w * L.step(0.80, 1.02, lid) * L.step(0.80, 1.05, lip)


def build_body():
    print('volume du corps', flush=True)
    skin = body()
    hd = head(skin)
    grid = [L.ticks(-0.60, 0.60, 0.0060), L.ticks(0.90, 2.02, 0.0060), L.ticks(-0.45, 0.62, 0.0060)]
    rock = L.Field(*grid)
    print('orgues', flush=True)
    great = O.Organ(skin, (0, 1.30, 0.22), (0, 1.0, 0.26), (1, 0, 0), 0.088, back_heights, 0.42, spread=0.30, seed=17, first=0, jitter=0.24)
    crest = O.Organ(skin, hd.at(0, 0.06, -0.03), hd.R @ np.array([0, 1.0, 0.18]), (1, 0, 0), 0.046, crown_heights, 0.20, spread=0.9, seed=6, first=len(great.columns), joint=0.06, tilt=0.22, span=0.5)
    organs = (great, crest)
    for o in organs:
        o.carve(rock)
    print('  colonnes :', [len(o.columns) for o in organs], 'sommet %.3f' % max(o.summit(i)[1] for o in organs for i in range(len(o.columns))), flush=True)

    def local(p):
        q = (p - hd.o.astype(F)) @ hd.R.astype(F)
        return np.stack([q[:, 0], q[:, 1], -q[:, 2]], 1)

    def share(p, wide=0.0):
        """Part de pierre de la peau (wide : les fentes courent plus loin)."""
        n = L.fbm(p, 14, 3, 66)
        w = L.step(0.058 + wide, 0.004, rock.value(p) + 0.034 * n)
        m = np.nonzero((p[:, 1] > 1.26) & (p[:, 2] < -0.12) & (np.abs(p[:, 0]) < 0.22))[0]
        if len(m):
            w[m] = np.maximum(w[m], face_share(local(p[m]) + np.array([wide * 0.35, 0, 0], F), n[m]))
        return w

    in_head = lambda p: (p[:, 1] > 1.26) & (p[:, 2] < -0.05) & (np.abs(p[:, 0]) < 0.24)
    shards = O.Shards(skin, (-0.45, 1.00, -0.60), (0.45, 1.76, 0.50), lambda p: np.where(in_head(p), 0.031, 0.058) * (1 + 0.75 * L.fbm(p, 11, 2, 44)), lambda p: (share(p, 0.10) > 0.02) & (rock.value(p) > -0.012), seed=4)
    print('  éclats :', len(shards.s), flush=True)
    plain = skin.copy()
    skin.push(swell(rock, share, shards))

    def torso_weight(p):
        face = (p[:, 1] > 1.26) & (p[:, 2] < -0.17) & (np.abs(p[:, 0]) < 0.20)
        return np.where(face, 0.32, np.where((p[:, 1] > 1.40) & (p[:, 2] < -0.05), 0.60, 1.0))

    torso = skin.object('peau_corps', 'derme', 10850, torso_weight)
    L.cull(torso, lambda p: ((p[:, 1] < 0.74) & (np.abs(p[:, 0]) < 0.9)) | (rock.value(p) < -0.016))
    if FACE:
        L.cull(torso, lambda p: p[:, 1] < 1.22)

    # --- Yeux, dents, défenses cerclées ---------------------------------------------
    bag, teeth, stone = L.Kitbag(), L.Kitbag(), L.Kitbag()
    for o in organs:
        o.build(stone, 'basalte', skin)
    for s, mat in ((-1, 'lueur_oeil'), (1, 'oeil_mort')):
        A.eyeball(bag, mat, hd.at(s * 0.080, -0.002, 0.152), hd.R @ np.array([s * 0.10 - 0.04, -0.06, -1.0]), 0.0322, rings=6, sides=14)
    eyes = bag.objects('oeil', 85)
    for x, r, up in ((-0.058, 0.0100, 0.022), (-0.038, 0.0110, 0.018), (-0.016, 0.0115, 0.024), (0.007, 0.0105, 0.015), (0.029, 0.0115, 0.022), (0.051, 0.0105, 0.020)):
        f0 = 0.232 - 6.4 * x * x
        A.tooth(teeth, 'ivoire', hd.at(x, -0.186, f0 - 0.006), hd.at(x * 1.02, -0.182 + up, f0 + 0.004), r, flat=0.75, blunt=0.50, sides=5, n=4)
    for x, r, dn in ((-0.046, 0.0100, 0.017), (-0.024, 0.0110, 0.021), (0.0, 0.0120, 0.016), (0.022, 0.0100, 0.022), (0.043, 0.0105, 0.015)):
        f0 = 0.222 - 6.0 * x * x
        A.tooth(teeth, 'ivoire', hd.at(x, -0.136, f0 - 0.008), hd.at(x, -0.146 - dn, f0 + 0.002), r, flat=0.75, blunt=0.50, sides=5, n=4)
    for s, ln in ((-1, 1.0), (1, 0.62)):
        a, b = hd.at(s * 0.080, -0.196, 0.196), hd.at(s * (0.080 + 0.046 * ln), -0.196 + 0.168 * ln, 0.216 + 0.014 * ln)
        axis, thick = A.tooth(teeth, 'ivoire', a, b, 0.0215, flat=0.92, bend=0.16 * s, blunt=0.14 if s < 0 else 0.62, sides=9, n=9)
        for at_ in ((2.9, 3.6) if s < 0 else (4.4, 5.5)):  # deux anneaux d'or, enfilés sur l'axe de la défense
            i = int(at_)
            ax = L.unit(axis[i + 1] - axis[i])
            e = L.unit(np.cross(ax, [0, 0, 1.0]))
            g = np.cross(ax, e)
            mid, wide = axis[i] + (axis[i + 1] - axis[i]) * (at_ - i), float(np.interp(at_, np.arange(len(thick)), thick)) + 0.0032
            K.closed_tube(teeth, 'metal_or', [mid + (e * math.cos(q) + g * math.sin(q)) * wide for q in np.arange(9) / 9 * math.tau], 0.0050, 4, ax)
    teeth = teeth.objects('dents', 75)

    # --- Barbe, tresses, cheveux ------------------------------------------------------
    print('barbe et cheveux', flush=True)
    hang, metal, wax, roots = L.Kitbag(), L.Kitbag(), L.Kitbag(), []
    jaw = [(-0.148, -0.130, 0.030), (-0.146, -0.180, 0.085), (-0.106, -0.228, 0.162), (-0.056, -0.254, 0.212), (0, -0.264, 0.230), (0.056, -0.254, 0.212), (0.106, -0.228, 0.162), (0.146, -0.180, 0.085), (0.148, -0.130, 0.030)]
    for k, (dy, back_, ln, gap) in enumerate(((-0.026, 0.056, 0.165, 0.019), (-0.014, 0.026, 0.145, 0.016), (0.004, 0.0, 0.110, 0.0145))):
        line = plain.settle([hd.at(x, y + dy, f - back_) for x, y, f in jaw])
        roots.append((line, 0.030))
        K.fringe(hang, 'frange_poil', skin, line, [ln * 0.8, ln * 0.9, ln * 1.0, ln * 1.2, ln * 1.35, ln * 1.2, ln * 1.0, ln * 0.9, ln * 0.8], gap, rows=4, lift=0.008, puff=0.018, jag=0.64, lead=0.24, sway=0.20, seed=20 + k, sink=0.004, back=k == 0)
    line = plain.settle([hd.at(x, y, f) for x, y, f in ((-0.052, -0.200, 0.240), (-0.022, -0.208, 0.258), (0.022, -0.208, 0.258), (0.052, -0.200, 0.240))])
    roots.append((line, 0.034))
    K.fringe(hang, 'frange_poil', skin, line, [0.080, 0.110, 0.110, 0.080], 0.0115, rows=4, lift=0.010, puff=0.016, jag=0.62, lead=0.40, sway=0.16, seed=27, sink=0.004)
    for s in (-1, 1):  # moustache qui tombe de part et d'autre des défenses
        line = plain.settle([hd.at(s * x, y, f) for x, y, f in ((0.014, -0.128, 0.246), (0.040, -0.122, 0.234), (0.062, -0.120, 0.214))])
        roots.append((line, 0.020))
        K.fringe(hang, 'frange_poil', skin, line, [0.055, 0.080, 0.100], 0.0105, rows=4, puff=0.011, jag=0.62, way=hd.R @ np.array([s * 0.85, -0.55, -0.15]), gravity=0.40, sway=0.10, seed=30 + s, ends=False)
    crest_line = ((0.026, 0.050, 0.232), (0.058, 0.070, 0.226), (0.090, 0.084, 0.208), (0.120, 0.084, 0.180), (0.148, 0.066, 0.142), (0.168, 0.042, 0.108))
    for k, (dy, ln) in enumerate(((0.0, 0.062), (0.013, 0.050))):  # sourcil broussailleux, du seul côté vivant
        line = plain.settle([hd.at(-x, y + dy, f) for x, y, f in crest_line])
        roots.append((line, 0.022))
        K.fringe(hang, 'frange_poil', skin, line, [ln * 0.7, ln, ln * 1.25, ln * 1.45, ln * 1.2], 0.0092, rows=3, puff=0.008, jag=0.40, way=hd.R @ np.array([-0.72, 0.05 + 0.28 * k, -0.85]), gravity=0.34, sway=0.16, seed=60 + k, sink=0.004)
    side_line = [hd.at(*p) for p in ((0.152, 0.064, 0.030), (0.166, 0.046, -0.030), (0.150, 0.030, -0.110), (0.096, 0.020, -0.180), (0, 0.016, -0.205), (-0.096, 0.020, -0.180), (-0.150, 0.030, -0.110), (-0.166, 0.046, -0.030), (-0.152, 0.064, 0.030))]
    for k, (dy, ln, gap) in enumerate(((-0.030, 0.330, 0.028), (0.0, 0.270, 0.024), (0.030, 0.190, 0.022))):
        line = plain.settle(np.array(side_line) + np.array([0, dy, 0]))
        roots.append((line, 0.036))
        K.fringe(hang, 'frange_poil', skin, line, ln, gap, rows=4, puff=0.022, jag=0.46, lead=0.32, sway=0.20, seed=40 + k)
    braids = L.Kitbag()
    for s in (-1, 1):  # deux tresses baguées
        P = np.array([hd.at(s * 0.064, -0.246, 0.206), hd.at(s * 0.078, -0.300, 0.224), hd.at(s * 0.090, -0.362, 0.214), hd.at(s * 0.098, -0.425, 0.200)])
        P = L.spline(P, 12)
        lift = np.clip(0.030 - skin.value(P), 0, 0.08)
        P = P + np.array([0, 0, -1.0]) * lift[:, None]
        rad = np.linspace(0.027, 0.020, 12)
        L.tube(braids, 'tresse', P, rad, 7, up=np.broadcast_to(np.array([0, 0, -1.0]), (12, 3)), flat=1.25, unit=True)
        for i in (4, 9):
            d = L.unit(P[min(i + 1, 11)] - P[i - 1])
            e = L.unit(np.cross(d, [0, 0, 1.0]))
            g = np.cross(d, e)
            ring_ = lambda q, dy: [P[i] + d * dy + (e * math.cos(b) * 1.22 + g * math.sin(b)) * q for b in np.arange(9) / 9 * math.tau]
            metal.grid('metal_or', np.array([ring_(0.0235, -0.013), ring_(0.0288, -0.010), ring_(0.0288, 0.010), ring_(0.0235, 0.013)]), np.array([0, 0.004, 0.024, 0.028]), np.linspace(0, 0.18, 10), closed=True)
        end = P[-1]
        K.fringe(hang, 'frange_poil', skin, [end + np.array([math.cos(b) * 0.013, 0.006, math.sin(b) * 0.013]) for b in np.linspace(0, math.tau * 0.96, 7)], 0.060, 0.010, rows=2, puff=0.004, jag=0.7, way=(0, -1, 0), normals=(0, 0, -1), seed=50 + s, ends=False)
    # --- Cierges plantés sur les orgues -------------------------------------------------
    flows, used = [], set()
    for k, x in enumerate((-0.30, -0.175, -0.055, 0.075, 0.200, 0.315)):
        best = sorted((i for i in range(len(great.columns)) if i not in used), key=lambda i: abs(great.summit(i)[0] - x) * 2.2 - great.summit(i)[1])
        i = best[0]
        used.add(i)
        flows.append((great, i, 0.0225, (0.070, 0.108, 0.060, 0.092, 0.076, 0.056)[k]))
    for x, high in ((-0.115, 0.052), (0.120, 0.064)):
        i = min(range(len(crest.columns)), key=lambda i: abs(crest.summit(i)[0] - x) * 1.5 - crest.summit(i)[1])
        flows.append((crest, i, 0.0135, high))
    waxed, flames = [], []
    for k, (o, i, r, high) in enumerate(flows):
        at = o.summit(i, 0.002)
        high = min(high, 2.075 - 3.3 * r - at[1])
        flames.append(candle(wax, 'cire', 'lueur_flamme', at, L.unit(np.array([0, 1.0, 0]) + 0.25 * o.a), high, r, seed=k + 1))
        waxed.append((o.first + i, at, r))
    parts = [torso] + eyes + teeth + stone.objects('orgues', 24, fix=False)
    ear = hd.at(-0.238, -0.004, -0.030)  # anneaux à l'oreille vivante
    for k, r in enumerate((0.023, 0.018)):
        c = ear + np.array([-0.026 * k, -0.020 + 0.012 * k, 0.006 * k])
        K.closed_tube(metal, 'metal_or', [c + (0.62 * r * math.cos(b), r * math.sin(b), 0.78 * r * math.cos(b)) for b in np.arange(9) / 9 * math.tau], 0.0042, 4, (0.78, 0, -0.62))
    if not FACE:
        parts += build_gear(skin, rock, hd, hang, metal)
    parts += braids.objects('nattes', 60) + metal.objects('ferraille', 45) + wax.objects('lumieres', 60) + hang.objects('pend', 80, fix=False)
    recipes, swatches = body_paint(skin, rock, hd, organs, waxed, flames, roots, share, shards)
    pieces = {'troll_corps': parts}
    if not FACE:
        arm, arm_paint = build_arm()
        leg, leg_paint = build_leg()
        pieces['troll_bras'], pieces['troll_jambe'] = arm, leg
        recipes.update(arm_paint)
        recipes.update(leg_paint)
    mouth_at = hd.at(0, -0.160, 0.156)

    def regions(ob, p):
        if ob.name != 'peau_corps':
            return None
        face = (p[:, 1] > 1.26) & (p[:, 2] < -0.17) & (np.abs(p[:, 0]) < 0.20)
        throat = (((p - mouth_at) / np.array([0.104, 0.028, 0.088])) ** 2).sum(1) < 1
        ears = (p[:, 1] > 1.42) & (np.abs(p[:, 0]) >= 0.20) & (p[:, 2] < -0.05)
        return np.where(throat, 5, np.where(face, 4, np.where(ears, 3, np.where(p[:, 2] < 0.05, np.where(p[:, 1] > 1.12, 2, 1), 0))))

    def density(ob, p):
        n = len(p)
        if ob.name == 'peau_corps':
            return np.array([0.62, 1.30, 1.30, 1.6, 2.30, 0.8])[regions(ob, p)]
        for start, value in (('oeil', 3.4), ('dents', 1.9), ('portail_portail_dos', 0.45), ('portail', 1.55), ('heurtoir', 1.6), ('orgues_basalte', 0.90), ('peau_bras', 1.25), ('peau_jambe', 1.10), ('ongles', 1.0)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 1.0)

    print('peinture', flush=True)
    return T.finish(pieces, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


class Union:
    """Chair et pierre ensemble, pour poser chaînes et cloches."""

    def __init__(self, *fields):
        self.fields = fields

    def value(self, p):
        return np.min([f.value(p) for f in self.fields], 0)


def hung_bell(bells, metal, solid, at, out, r, high, sides, variant, chip, seed, rows=None):
    """Cloche pendue à un maillon, la panse au contact du corps."""
    c = np.asarray(at, float)
    out = L.unit(out)
    for _ in range(16):
        if float(solid.value(np.array([c + np.array([0, -high * 0.9, 0]) - out * r * 0.96]))[0]) > 0.003:
            break
        c = c + out * 0.008
    side = np.cross([0, 1.0, 0], out)
    for b0 in (-1, 1):  # anses
        K.closed_tube(metal, 'metal_anneau', [c + side * b0 * r * 0.15 + np.array([0, 0.010 + r * 0.24 * math.sin(b), 0]) + out * r * 0.22 * math.cos(b) for b in np.arange(7) / 7 * math.tau], max(r * 0.070, 0.0046), 3, side)
    bell(bells, 'metal_cloche', c, (0, -1, 0), r, high, sides, variant, chip, seed, -out, rows=rows)  # raccord de l'image contre le corps
    clapper(metal, 'metal_chaine', c, (0, -1, 0), r, high, rows is None)


def build_gear(skin, rock, hd, hang, metal):
    """Carillon au cou, cloches du dos, ceinture de pentures, heurtoir, tablier sculpté, bardeaux."""
    solid = Union(skin, rock)
    bells, belt, wood, door = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    # --- Carillon : lourde chaîne autour du cou, cinq cloches sur la poitrine --------
    half = [(0.190, 1.560, 0.095), (0.262, 1.530, 0.030), (0.305, 1.470, -0.060), (0.288, 1.375, -0.19), (0.228, 1.250, -0.27), (0.130, 1.150, -0.32), (0.0, 1.112, -0.33)]
    front = skin.line([(-x, y, z) for x, y, z in half] + half[-2::-1], 60)
    n = skin.normal(front, 0.03).astype(float)
    front = K.smooth_line(front + n * 0.018, 2)
    K.chain(metal, 'metal_chaine', front, 0.078, 0.0130, normals=n, seg=8, sides=4)
    marks = L.arc_length(front)
    for q, r, high, variant, seed, chip in ((0.0, 0.084, 0.132, 0, 3, 0.0), (-0.135, 0.064, 0.104, 1, 4, 0.12), (0.135, 0.067, 0.108, 2, 5, 0.0), (-0.268, 0.052, 0.086, 2, 6, 0.0), (0.268, 0.049, 0.082, 1, 7, 0.10)):
        i = int(np.argmin(np.abs(marks - marks[-1] / 2 - q)))
        hung_bell(bells, metal, solid, front[i] + n[i] * 0.006 + np.array([0, -0.030, 0]), n[i] * np.array([1, 0, 1]), r, high, 15 if r > 0.08 else 12, variant, chip, seed, rows=BELL_LIGHT)
    # --- Trois cloches pendues aux orgues du dos -------------------------------------------
    swag = L.spline(np.array([(-0.330, 1.330, 0.26), (-0.205, 1.180, 0.40), (0.0, 1.120, 0.46), (0.205, 1.190, 0.40), (0.330, 1.345, 0.26)]), 34)
    away = L.unit(np.stack([swag[:, 0] * 0.6, swag[:, 0] * 0, swag[:, 2]], 1))
    for _ in range(30):
        swag = swag + away * np.clip(0.020 - solid.value(swag), 0, 0.012)[:, None]
    swag = K.smooth_line(swag, 3)
    K.chain(metal, 'metal_chaine', swag, 0.078, 0.0130, normals=away, seg=8, sides=4)
    for i, r, high, variant, seed, chip in ((17, 0.142, 0.232, 0, 6, 0.0), (7, 0.096, 0.160, 1, 7, 0.14), (27, 0.084, 0.142, 2, 8, 0.0)):
        hung_bell(bells, metal, solid, swag[i] + np.array([0, -0.034, 0]), away[i], r, high, 19 if r > 0.12 else 14, variant, chip, seed)

    # --- Ceinture : cuir, plaques de penture, heurtoir ---------------------------------------
    waist = 0.822
    ring = K.smooth_line(K.ring(skin, waist, 48, tilt=0.016), 4, True)
    K.strap(belt, 'cuir_ceinture', skin, ring, 0.104, 0.014, lift=0.004, n=36, closed=True, smooth=5, hollow=0.04)
    wrap = np.concatenate([ring, ring[:8]])
    for k in range(7):
        i = int((k + 0.5) / 7 * 48)
        K.strap(belt, 'metal_penture', skin, wrap[i - 2 if i >= 2 else i:][:6], 0.078, 0.0075, lift=0.017, n=5, smooth=2, hollow=0.02)
    boss = knocker()
    p = skin.around(waist + 0.002, 0.0)
    m = L.unit(skin.normal(p, 0.05)[0].astype(float) * np.array([0, 0.3, 1]))
    at = p + m * 0.034
    R = L.aim(m)
    L.place(boss, at, matrix=R, scale=1.06)
    for a, r in ((-0.80, 0.027), (-1.02, 0.022), (0.84, 0.028), (2.3, 0.028), (3.9, 0.030)):  # grelots
        o = L.unit(np.array([math.sin(a), 0, -math.cos(a)]))
        wall = [skin.around(waist - q, a) + o * w for q, w in ((-0.008, 0.024), (0.030, 0.055), (0.066, 0.076), (0.098, 0.088))]
        L.tube(belt, 'corde', wall, 0.0062, 4, ref=K.CORD)
        c = wall[-1] + o * 0.006
        grelot(bells, 'metal_grelot', c, (0, -1, 0), r)

    # --- Pagne de bardeaux ----------------------------------------------------------------
    skirt = skin.copy()
    skirt.shape(lambda X, Y, Z: np.sqrt((X / 1.05) ** 2 + (Z / 0.90) ** 2) - 0.312 - 0.10 * np.clip(0.80 - Y, 0, 0.4), (-0.6, 0.53, -0.6), (0.6, 0.80, 0.6), 0.02)
    shingle_rows(wood, 'bardeau', skirt, ((0.655, 0.180, 0.118, 0.006, 21, 0.0), (0.725, 0.170, 0.118, 0.022, 20, 0.0), (0.795, 0.165, 0.118, 0.038, 20, 0.050)), seed=4)
    ring = K.ring(skirt, 0.600, 44)
    K.fringe(hang, 'frange_laine', skirt, ring, 0.140, 0.030, rows=3, puff=0.012, jag=0.60, sway=0.18, seed=61, closed=True)
    # --- Tablier : panneau de portail sculpté, bas cassé --------------------------------------
    v = np.concatenate(wood.parts['bardeau'][0])
    v = v[np.abs(v[:, 0]) < 0.15]
    y0, y1 = 0.762, 0.372
    slope = -0.17  # il s'écarte vers le bas
    z0 = float((v[:, 2] - slope * (y0 - v[:, 1]))[v[:, 1] < y0 + 0.02].min()) - 0.004
    g = random.Random(12)
    xs, ts = np.linspace(-1, 1, 11), np.linspace(0, 1, 6)
    half_ = lambda t: 0.112 + 0.014 * t
    tip = np.array([g.uniform(-0.034, 0.030) - 0.030 * abs(x) + (0.022 if k % 3 == 1 else 0) for k, x in enumerate(xs)])
    P = np.array([[(x * half_(t), y0 - (y0 - y1 + d) * t, z0 + slope * (y0 - y1 + d) * t + 0.022 * x * x) for x, d in zip(xs, tip)] for t in ts])
    S = np.array([[(y0 - y1 + d) * t for d in tip] for t in ts])
    V = xs * half_(0.5)
    door.nappe('portail', P, S, V)
    back = P + np.array([0, 0, 0.018])
    door.nappe('portail_dos', back[:, ::-1], S[:, ::-1], V[::-1])
    for edge_, s_ in ((0, 1), (-1, -1)):
        side = np.stack([P[:, edge_], back[:, edge_]], 1)[:, ::s_]
        door.nappe('portail_dos', side, np.repeat(S[:, edge_][:, None], 2, 1), np.array([0.30, 0.318]))
    low = np.stack([P[-1], back[-1]], 1)[::-1]
    door.nappe('portail_dos', low, np.repeat((V[::-1])[:, None], 2, 1) + 0.6, np.array([0.40, 0.418]))
    high_ = np.stack([P[0], back[0]], 1)
    door.nappe('portail_dos', high_, np.repeat(V[:, None], 2, 1) + 0.9, np.array([0.50, 0.518]))
    face_z = lambda y: z0 + slope * (y0 - y)
    for s in (-1, 1):  # deux pentures tiennent le panneau à la ceinture
        x = s * 0.080
        front_ = float(skin.around(waist, 0)[2]) - 0.020
        pts = [(x, waist + 0.034, front_ - 0.004), (x, waist - 0.010, front_ - 0.010), (x, y0 - 0.010, face_z(y0) - 0.010), (x, y0 - 0.060, face_z(y0 - 0.060) - 0.005), (x, y0 - 0.105, face_z(y0 - 0.105) - 0.001)]
        L.tube(belt, 'metal_fer', pts, [0.0052, 0.0058, 0.0055, 0.0050, 0.0030], 6, n=8, up=np.broadcast_to(np.array([0, 0, -1.0]), (8, 3)), flat=2.7)
        for q in (1, 3):
            K.dome(belt, 'metal_fer', np.array(pts[q]) + (0, 0, -0.004), (0, 0.1, -1), 0.0095, 0.7, 6, 1, 0.2, 1.1)
    # l'anneau du heurtoir pend devant le panneau
    ring_at = [(math.cos(a) * 0.054, waist - 0.070 + math.sin(a) * 0.056) for a in np.arange(18) / 18 * math.tau]
    K.closed_tube(belt, 'metal_or', [(x, y, min(at[2] - 0.050, face_z(min(y, y0)) - 0.014)) for x, y in ring_at], 0.0092, 6, (0, 0, -1))
    return [boss] + bells.objects('cloches', 55) + belt.objects('ceinture', 50) + wood.objects('pagne', 30) + door.objects('portail', 40)


def limb_paint(rock, share, shards, organs, body_, seed, extra=None):
    """Recettes d'un membre : la peau qui devient pierre, et ses colonnes."""
    def derme(t):
        c, h = A.hide(t, **EARTH, blotch=0.75, seed=seed, fold=1.4, grain=1.4)
        c, h = extra(t, c, h) if extra else (c, h)
        n = L.pmap(lambda p: L.fbm(p, 14, 3, 66), t.P)
        return O.crusted(t, c, h, L.pmap(share, t.P), shards, n, reach=L.pmap(lambda p: share(p, 0.050), t.P))
    return derme, lambda t: O.basalt(t, organs, body_, seed=seed)


def limb_share(rock):
    def share(p, wide=0.0):
        return L.step(0.040 + wide, 0.003, rock.value(p) + 0.026 * L.fbm(p, 14, 3, 66))
    return share


def build_arm():
    print('bras', flush=True)
    ax = (L.ticks(-0.23, 0.23, 0.0042 * STEP), L.ticks(-0.90, 0.24, 0.0042 * STEP), L.ticks(-0.26, 0.26, 0.0042 * STEP))
    af, rock = L.Field(*ax), L.Field(L.ticks(-0.24, 0.24, 0.006), L.ticks(-0.62, 0.40, 0.006), L.ticks(-0.26, 0.32, 0.006))
    A.wrist_and_arm(af, up=0.156, elbow=0.098, fore=0.138, wrist=0.086)
    grip = A.fist(af, 0.0350)
    cap = O.Organ(af, (0, 0.02, 0.02), (0, 1.0, 0.16), (1, 0, 0), 0.066, shoulder_heights, 0.18, spread=0.5, seed=23, first=0, joint=0.075)
    elbow = O.Organ(af, (0, -0.375, 0.10), (0, 0.55, 0.84), (1, 0, 0), 0.043, elbow_heights, 0.09, spread=1.6, seed=9, first=len(cap.columns), joint=0.05, tilt=0.25, span=0.3)
    organs = (cap, elbow)
    for o in organs:
        o.carve(rock)
    print('  colonnes du bras :', [len(o.columns) for o in organs], flush=True)
    share = limb_share(rock)
    shards = O.Shards(af, (-0.22, -0.60, -0.24), (0.22, 0.22, 0.24), lambda p: np.full(len(p), 0.044), lambda p: (share(p, 0.06) > 0.02) & (rock.value(p) > -0.010), seed=5)
    af.push(swell(rock, share, shards))
    arm = af.object('peau_bras', 'derme_bras', 3850, lambda p: np.where(p[:, 1] < -0.63, 0.55, 1.0))
    L.cull(arm, lambda p: rock.value(p) < -0.016)
    bag, nails, stone = L.Kitbag(), L.Kitbag(), L.Kitbag()
    for o in organs:
        o.build(stone, 'basalte_bras', af)
    # brassard : penture de porte cintrée, bords roulés, anneau
    ring = K.ring(af, -0.600, 26, center=(0, 0.0))
    K.strap(bag, 'metal_penture', af, ring, 0.112, 0.012, lift=0.003, n=24, closed=True, smooth=4, hollow=0.02)
    for y in (-0.546, -0.655):
        ring = K.ring(af, y, 18, center=(0, 0.0))
        out = L.unit((ring - ring.mean(0)) * np.array([1, 0, 1]))
        K.closed_tube(bag, 'metal_fer', ring + out * 0.010, 0.0085, 4, out)
    p = af.around(-0.600, math.pi * 0.5)
    for s in (-1, 1):
        q = np.array([s * abs(p[0]), p[1], p[2]])
        K.closed_tube(bag, 'metal_anneau', [q + np.array([s * (0.020 + 0.004 * math.sin(b)), -0.012 + 0.026 * math.sin(b), 0.026 * math.cos(b)]) for b in np.arange(10) / 10 * math.tau], 0.0060, 4, (1, 0, 0))
    # torque de bras : jonc torsadé en spirale, deux bouts en boule
    line, r_ = [], 0.0138
    for k in range(27):
        a = k / 26 * math.tau * 1.62 + 0.4
        y = -0.196 - 0.034 * k / 16.0
        p = af.around(y, a, (0, 0.022))
        line.append(p + af.normal(p, 0.02)[0] * r_ * 0.72)
    knob = ((0.010, 0.0100), (0.017, 0.0190), (0.028, 0.0225), (0.039, 0.0170), (0.046, 0.0050))
    ends = [[(line[i] + L.unit(line[i] - line[j]) * q + af.normal(line[i], 0.02)[0] * 0.006, w) for q, w in knob] for i, j in ((0, 1), (-1, -2))]
    chain_ = ends[0][::-1] + [(p, r_) for p in line] + ends[1]
    L.tube(bag, 'metal_torque', [p for p, _ in chain_], [w for _, w in chain_], 6)
    for tip, out, d in grip['tips']:
        A.nail(nails, 'corne', tip + out * 0.011 - grip['w'] * 0.010, grip['w'] + out * 0.10, out, 0.044, 0.050, 0.46, 0.24, 0.20, 0.45, rows=4)
    A.nail(nails, 'corne', grip['thumb'] + grip['w'] * 0.014 - grip['d'] * 0.018, grip['d'], grip['w'], 0.050, 0.056, 0.46, 0.24, 0.20, 0.45, rows=4)

    def extra(t, c, h):
        c, h = A.veins(t, c, h, 9, 1.1, L.step(-0.24, -0.36, t.P[:, 1]) * 0.9)
        c = L.mix(c, (146, 90, 72), L.step(-0.68, -0.80, t.P[:, 1]) * 0.42)
        return scarified(t, c, h, [((s * 0.140, -0.105, -0.092), (-math.sin(0.62), 0, -s * math.cos(0.62)), (0, 1, 0), 0.142, k) for s, k in ((-1, 3), (1, 6))])
    derme, stone_paint = limb_paint(rock, share, shards, organs, af, 3, extra)
    return [arm] + stone.objects('orgues_bras', 24, fix=False) + bag.objects('equip_bras', 50) + nails.objects('ongles_bras', 70), {'derme_bras': derme, 'basalte_bras': stone_paint}


def scarified(t, c, h, marks):
    """Signes incisés puis frottés d'ocre rouge, à demi effacés. marks : (centre, droite, haut, taille, signe)."""
    for centre, right, up, size, kind in marks:
        q = t.P - np.asarray(centre, F)
        x, y = (q @ np.asarray(right, F)) / size, (q @ np.asarray(up, F)) / size
        deep = np.abs(q @ np.cross(right, up).astype(F))
        m = np.nonzero((np.abs(x) < 0.55) & (np.abs(y) < 0.55) & (deep < size * 0.7))[0]
        if len(m) == 0:
            continue
        wob = 0.020 * L.gnoise(t.P[m] * 80, 3)
        d = sign(kind, x[m] + wob, y[m] + wob)
        old = (0.62 + 1.5 * L.fbm(t.P[m], 30, 3, 6)).clip(0.05, 0.92)
        cut = L.step(0.050, 0.022, d)
        c[m] = L.mix(c[m], (104, 38, 27), cut * old * 0.84)
        c[m] = L.mix(c[m], np.minimum(c[m] * 1.20, 255), L.step(0.030, 0.0, np.abs(d - 0.068)) * 0.22)
        h[m] = h[m] - 0.0020 * cut + 0.0009 * np.exp(-(((d - 0.068) / 0.020) ** 2))
    return c, h


def build_leg():
    print('jambes', flush=True)
    ax = (L.ticks(-0.21, 0.21, 0.0042 * STEP), L.ticks(-0.72, 0.18, 0.0042 * STEP), L.ticks(-0.40, 0.20, 0.0042 * STEP))
    lf, rock = L.Field(*ax), L.Field(L.ticks(-0.22, 0.22, 0.006), L.ticks(-0.70, 0.10, 0.006), L.ticks(-0.36, 0.22, 0.006))
    toes = A.foot(lf, toes=3, width=0.150, length=0.330, thigh=0.138, knee=0.108, calf=0.114, ankle=0.082)
    shin = O.Organ(lf, (0, -0.42, -0.06), (0, 0.50, -0.87), (1, 0, 0), 0.050, shin_heights, 0.20, spread=0.9, seed=14, first=0, joint=0.045, tilt=0.25, span=0.35)
    shin.carve(rock)
    print('  colonnes de la jambe :', len(shin.columns), flush=True)
    share = limb_share(rock)
    shards = O.Shards(lf, (-0.18, -0.66, -0.30), (0.18, -0.10, 0.18), lambda p: np.full(len(p), 0.042), lambda p: (share(p, 0.06) > 0.02) & (rock.value(p) > -0.010), seed=6)
    lf.push(swell(rock, share, shards))
    leg = lf.object('peau_jambe', 'derme_jambe', 2250, lambda p: np.where(p[:, 1] < -0.58, 0.6, 1.0))
    L.cull(leg, lambda p: (p[:, 1] > -0.015) | (rock.value(p) < -0.016))
    bag, nails, bells, stone = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    shin.build(stone, 'basalte_jambe', lf)
    for at_, r in toes:
        A.nail(nails, 'corne', at_ + (0, r * 0.55, 0.012), (0, -0.30, -1), (0, 1, -0.2), r * 1.45, 0.056, 0.42, 0.24, 0.22, 0.45, rows=4)
    ring = K.ring(lf, -0.585, 20, center=(0, 0.02))
    nor = lf.normal(ring, 0.02).astype(float)
    for dy in (0.010, -0.012):
        K.closed_tube(bag, 'corde', ring + nor * 0.008 + np.array([0, dy, 0]), 0.0112, 5, nor, ref=K.CORD)
    for a in (-0.75, 0.0, 0.75, math.pi):
        p = lf.around(-0.600, a, (0, 0.02))
        o = np.array([math.sin(a), 0, -math.cos(a)])
        grelot(bells, 'metal_grelot', p + o * 0.026 + np.array([0, 0.004, 0]), (0, -1, 0), 0.0250)

    def extra(t, c, h):
        mud = L.step(-0.58, -0.69, t.P[:, 1] + 0.07 * L.pmap(lambda p: L.fbm(p, 14, 3, 5), t.P))
        return L.mix(c, (70, 58, 48), mud * 0.55), h
    derme, stone_paint = limb_paint(rock, share, shards, (shin,), lf, 5, extra)
    return [leg] + stone.objects('orgues_jambe', 24, fix=False) + bag.objects('equip_jambe', 55) + nails.objects('ongles_jambe', 70) + bells.objects('grelots_jambe', 60), {'derme_jambe': derme, 'basalte_jambe': stone_paint}


def portal(t):
    """Panneau de portail : deux serpents et des anneaux qui s'entrelacent, encadrés d'un cordon ;
    fond passé au rouge, reliefs usés, goudron, bas éclaté. S : hauteur depuis le haut, V : travers."""
    wide = 0.119
    x, y = t.V / wide, t.S / wide
    P = np.stack([t.V, t.S, t.S * 0], 1).astype(F)
    n = L.pmap(lambda p: L.fbm(p, 9, 4, 3), P)
    grain = L.pmap(lambda p: L.fbm(p, 1.0, 4, 5), np.stack([t.V * 130, t.S * 11, t.S * 0], 1).astype(F))
    amp, period, band = 0.43, 1.72, 0.118
    parts = []  # (distance à l'axe, ordre de passage)
    for s in (0.0, math.pi):
        a = math.tau * y / period + s
        slope = amp * math.tau / period * np.cos(a)
        parts.append((np.abs(x - amp * np.sin(a)) / np.sqrt(1 + slope ** 2), np.cos(a)))
    turn = (y / (period / 2)) % 1 - 0.5
    parts.append((np.abs(np.hypot(x, turn * period / 2) - 0.375), np.zeros(len(t))))
    order = np.stack([np.where(d < band, o, -9.0) for d, o in parts])
    top = np.argmax(order, 0)
    d = np.stack([q for q, _ in parts])
    on = order.max(0) > -5
    mine = np.take_along_axis(d, top[None], 0)[0] / band
    others = np.where(np.arange(3)[:, None] == top[None], 9.0, np.where(order > -5, 9.0, d / band)).min(0)
    frame = np.abs(x) > 0.80
    body_ = on & ~frame
    prof = np.where(body_, np.sqrt(np.clip(1 - (mine * 0.94) ** 2, 0, 1)), 0.0)
    line = np.exp(-(((mine - 0.58) / 0.10) ** 2)) * body_                       # double contour
    ticks_ = (np.abs(((t.S * 95 + top * 0.5) % 1) - 0.5) < 0.16) * (mine < 0.42) * body_ * (top < 2)
    cordon = frame * np.sqrt(np.clip(1 - ((np.abs(x) - 0.90) / 0.088) ** 2, 0, 1))
    twist = np.sin((t.S * 260 + x * 9 * np.sign(x))) * cordon
    c = L.mix((58, 42, 31), (128, 101, 73), L.step(-0.45, 0.45, grain + 0.3 * n))
    base = L.mix((104, 36, 26), (60, 34, 27), L.step(-0.15, 0.30, n + 0.4 * grain))
    c = np.where((body_ | (cordon > 0.05))[:, None], c, base * (0.62 + 0.30 * grain)[:, None])
    c = L.mix(c, (172, 142, 104), np.clip(prof, 0, 1) ** 4 * body_ * 0.42 + L.step(0.75, 1.0, cordon) * 0.30)
    c = L.mix(c, (30, 21, 17), np.clip(0.75 * line + 0.62 * ticks_ + 0.55 * np.clip(-twist, 0, 1), 0, 1))
    c = L.mix(c, (28, 19, 16), L.step(1.42, 1.0, others) * (others > 0.98) * body_ * 0.55)
    c = L.mix(c, (34, 25, 21), L.step(0.05, 0.42, n) * 0.55)                      # goudron
    split = L.step(0.93, 0.99, L.pmap(lambda p: L.ridges(p, np.array([28, 2.4, 1], F), 1, 8), P))
    c = L.mix(c, (22, 16, 13), split * 0.85)
    for joint in (-0.34, 0.36):  # trois planches
        gap = L.step(0.020, 0.006, np.abs(x - joint - 0.004 * n))
        c, prof = L.mix(c, (18, 13, 11), gap * 0.9), prof * (1 - gap)
    fresh = L.step(0.345, 0.375, t.S + 0.030 * grain)                             # bois éclaté du bas
    c = L.mix(c, L.mix((132, 100, 66), (186, 150, 104), L.step(-0.4, 0.4, grain)), fresh * 0.82)
    return c, 0.0052 * prof * (1 - 0.8 * fresh) - 0.0016 * line - 0.0012 * ticks_ + 0.0044 * cordon + 0.0010 * twist + 0.0008 * grain - 0.0030 * split


def torsade(t, r=0.0138):
    """Jonc d'or torsadé, gorges noircies."""
    c, h = M.iron(t, (104, 72, 30), (188, 142, 70), (72, 54, 30), 0.26, 12, dents=0.3)
    q = (t.V / (math.tau * r) * 3 + t.S * 38) % 1
    dome = np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1))
    return c * (0.30 + 0.80 * dome)[:, None], h + 0.0026 * dome


def cast_bronze(t):
    """Bronze fondu : fonds noircis et verdis, reliefs polis par les mains."""
    n = L.pmap(lambda p: L.fbm(p, 24, 3, 3), t.P)
    c = L.mix((84, 60, 30), (150, 112, 58), L.step(-0.4, 0.4, n))
    deep = np.clip(L.step(-10, -320, t.C1) + 0.7 * L.step(-5, -90, t.C2) + L.step(0.75, 0.35, t.O) * 0.5, 0, 1)
    c = L.mix(c, L.mix((26, 24, 18), (48, 84, 70), L.step(-0.1, 0.35, n)), deep * 0.88)
    return L.mix(c, (212, 170, 98), L.step(40, 260, t.C1) * 0.70), 0.0004 * n


def hinge_band(t):
    """Penture forgée : volutes en relief, rivets, bords soulignés, points de poinçon."""
    c, h = M.iron(t, (42, 40, 40), (92, 87, 82), (108, 56, 30), 0.52, 6)
    x = (t.S / 0.128) % 1 - 0.5
    y = t.V / 0.128
    p = np.stack([np.abs(x), y, x * 0], 1).astype(F)
    d = np.full(len(t), 9.0, F)
    for flip in (-1, 1):
        roll = [(0.0, 0.0)] + [(0.27 + (0.115 - 0.013 * a) * math.sin(a), flip * (0.165 - (0.115 - 0.013 * a) * math.cos(a))) for a in np.linspace(0.0, 5.6, 22)]
        d = np.minimum(d, L.seg_dist(p, np.array([(a, b, 0) for a, b in roll], F))[0])
    vine = np.sqrt(np.clip(1 - (d / 0.034) ** 2, 0, 1))
    rivet = np.sqrt(np.clip(1 - (np.hypot(np.abs(x), y) / 0.085) ** 2, 0, 1))
    rivet = np.maximum(rivet, np.sqrt(np.clip(1 - (np.hypot(0.5 - np.abs(x), y) / 0.070) ** 2, 0, 1)))
    rise = np.maximum(vine, rivet)
    c = L.mix(c, (30, 28, 28), L.step(0.075, 0.034, d) * (rise < 0.05) * 0.55)
    c = L.mix(c, (152, 146, 136), rise ** 3 * 0.55)
    return c, h + 0.0040 * rise


def body_paint(skin, rock, hd, organs, waxed, flames, roots, share, shards):
    """Recettes et échantillons du corps."""
    lips = [hd.pts([(-0.120, -0.188, 0.122), (-0.074, -0.184, 0.210), (0, -0.190, 0.252), (0.074, -0.184, 0.210), (0.120, -0.188, 0.122)]), hd.pts([(-0.120, -0.152, 0.122), (-0.072, -0.126, 0.204), (0, -0.142, 0.240), (0.072, -0.126, 0.204), (0.120, -0.152, 0.122)])]

    def derme(t):
        c, h = A.hide(t, **EARTH, blotch=0.75, seed=0, belly=(1.16, 0.90, (132, 114, 96), 0.45), fold=1.4, grain=1.4)
        rosy, wine = (142, 76, 58), (54, 31, 34)
        c = A.tone(c, t, hd.at(-0.002, -0.080, 0.305), (0.066, 0.058, 0.06), rosy, 0.66)
        for s in (-1, 1):
            c = A.tone(c, t, hd.at(s * 0.080, -0.002, 0.178), (0.054, 0.036, 0.05), wine, 0.70)
            c = A.tone(c, t, hd.at(s * 0.126, -0.044, 0.155), (0.050, 0.034, 0.06), rosy, 0.38)
            c = A.tone(c, t, hd.at(s * 0.300, 0.062, -0.050), (0.120, 0.068, 0.06), rosy, 0.44)
        lip = np.minimum(L.seg_dist(t.P, lips[0])[0], L.seg_dist(t.P, lips[1])[0])
        c = L.mix(c, (110, 54, 50), L.step(0.026, 0.010, lip) * 0.62)
        mouth = np.linalg.norm((t.P - hd.at(0, -0.160, 0.156).astype(F)) / np.array([0.106, 0.029, 0.090], F), axis=1)
        c = L.mix(c, (40, 13, 16), L.step(1.02, 0.80, mouth))
        for pts, wd in (([(0.09, 1.330, -0.31), (0.19, 1.250, -0.32), (0.31, 1.205, -0.24)], 0.0062), ([(0.11, 1.300, -0.31), (0.21, 1.215, -0.32), (0.32, 1.172, -0.24)], 0.0052)):
            c, h = A.scar(t, c, h, skin.line(pts, 20), wd, color=(168, 130, 112))
        c, h = A.scar(t, c, h, skin.line([hd.at(-0.030, 0.100, 0.17), hd.at(-0.062, 0.040, 0.20), hd.at(-0.110, -0.064, 0.17)], 20), 0.0044, color=(168, 128, 112))
        scalp = (t.P - hd.o.astype(F)) @ hd.R.astype(F)
        c = L.mix(c, HAIR[1], L.step(0.085, 0.135, scalp[:, 1] + 0.10 * np.clip(scalp[:, 2] + 0.06, -0.2, 0.3)) * (np.abs(scalp[:, 0]) < 0.19) * 0.80)
        n = L.pmap(lambda p: L.fbm(p, 14, 3, 66), t.P)
        fuzz = L.pmap(lambda p: L.fbm(p, 60, 2, 67), t.P)
        for line, far in roots:  # poils ras autour des racines
            near = np.nonzero(np.all((t.P > line.min(0) - far) & (t.P < line.max(0) + far), 1))[0]
            d = L.seg_dist(t.P[near], line)[0] + 0.35 * far * fuzz[near]
            c[near] = L.mix(c[near], (40, 33, 30), L.step(far, far * 0.30, d) * 0.86)
        c, h = O.crusted(t, c, h, L.pmap(share, t.P), shards, n, reach=L.pmap(lambda p: share(p, 0.085), t.P))
        return O.candlelit(t.P, c, flames), h

    def eye(t, alive):
        a, th = t.S, t.V * math.tau
        x, y = a * np.cos(th), a * np.sin(th)
        q = np.stack([x * 9, y * 9, x * 0], 1).astype(F)
        c = L.mix((150, 132, 108) if alive else (126, 122, 114), (74, 48, 42) if alive else (74, 70, 68), L.step(0.28, 0.72, a + 0.06 * L.gnoise(q, 3)))
        fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
        if alive:
            ir = L.mix((236, 156, 46), (156, 50, 16), L.step(0.08, 0.38, a + 0.05 * fib)) * (0.86 + 0.36 * fib)[:, None]
            c = L.mix(c, ir, L.step(0.420, 0.390, a))
            c = L.mix(c, (24, 8, 4), L.step(0.055, 0.0, np.abs(a - 0.412)) * 0.9)
            c = L.mix(c, (6, 3, 2), L.step(0.115, 0.095, np.hypot(x * 1.5, y * 0.80)))
        else:  # l'œil pris par l'aube : laiteux, fendu
            c = L.mix(c, L.mix((186, 190, 184), (124, 130, 128), 0.5 + 0.8 * fib), L.step(0.420, 0.385, a) * 0.85)
            p = np.stack([x + 0.018 * L.gnoise(q, 8), y + 0.018 * L.gnoise(q, 9), x * 0], 1).astype(F)
            d = np.full(len(t), 9.0, F)
            for line, thin in (([(-0.46, 0.17), (-0.20, 0.06), (0.03, -0.05), (0.24, -0.03), (0.48, -0.15)], 1.0), ([(-0.20, 0.06), (-0.10, 0.26), (-0.16, 0.46)], 1.6), ([(0.03, -0.05), (0.00, -0.24), (0.12, -0.44)], 1.4), ([(0.24, -0.03), (0.34, 0.14)], 2.0)):
                d = np.minimum(d, L.seg_dist(p, np.array([(a_, b_, 0) for a_, b_ in line], F))[0] * thin)
            c = L.mix(c, (44, 40, 40), L.step(0.030, 0.010, d) * 0.85)
        c = c * (1 - 0.62 * L.step(0.05, 0.42, y))[:, None]
        return L.mix(c, (255, 252, 240), L.step(0.052, 0.034, np.sqrt((x - 0.12) ** 2 + (y - 0.13) ** 2))), np.zeros(len(t), F)

    def bardeau(t, k):
        """Bardeau fendu : veines, goudron rouge délavé, clou, bord usé."""
        low, high, tar = (((66, 50, 38), (128, 104, 78), (88, 32, 23)), ((58, 50, 44), (118, 106, 92), (70, 28, 22)), ((52, 40, 32), (108, 88, 66), (98, 38, 26)), ((74, 66, 56), (142, 130, 110), (62, 42, 33)))[k]
        q = np.stack([t.S * 5, t.V * 46, t.S * 0 + k * 3], 1).astype(F)
        grain = L.pmap(lambda p: L.fbm(p, 1.0, 4, k), q)
        c = L.mix(low, high, L.step(-0.4, 0.45, grain))
        coat = L.pmap(lambda p: L.fbm(p, np.array([30, 9, 30], F), 4, 7 + k), t.P)
        c = L.mix(c, np.asarray(tar, F) * (0.85 + 0.3 * grain)[:, None], L.step(-0.16, 0.02, coat - 1.2 * (t.S - 0.09)) * 0.80)
        split = L.step(0.93, 0.99, L.pmap(lambda p: L.ridges(p, np.array([0.35, 1.1, 1], F), 1, 5 + k), q))
        c = L.mix(c, (24, 18, 14), split * 0.8)
        d = np.hypot(t.S - 0.052, t.V)
        c = L.mix(c, (58, 40, 30), L.step(0.030, 0.006, np.hypot((t.S - 0.052) * (0.55), t.V)) * 0.5)
        c = L.mix(c, (96, 88, 80), L.step(0.0082, 0.0066, d))
        tip = t.S - 0.170 * 0.70 - (0.170 * 0.30) * (1 - np.abs(t.V) / 0.059)   # vers le bord en pointe
        c = L.mix(c, (158, 134, 102), np.maximum(L.step(-0.013, -0.002, tip + 0.004 * grain) * L.step(0.030, 0.010, tip), L.step(0.150, 0.210, t.S) * 0.5) * 0.36)
        c = c * (0.30 + 0.70 * L.step(0.030, 0.105, t.S))[:, None]    # ombre du rang du dessus
        edge = L.step(0.050, 0.059, np.abs(t.V))
        return c * (1 - 0.35 * edge)[:, None], 0.0010 * grain - 0.0026 * split + 0.0030 * L.step(0.0082, 0.004, d)

    def plait(u, v):
        """Tresse à trois brins : lobes bombés, en chevrons, poils dans le sens du brin."""
        w = (u + 0.25) % 0.5
        x, right = np.abs(w - 0.25) * 4, w > 0.25                       # x : 0 au milieu, 1 au bord
        y = v * 4.4 + 0.5 * right - 0.70 * x
        f, k = y % 1, np.floor(y) + 9.0 * right
        n = L.fbm(np.stack([f * 1.6 + k * 3.1, x * 1.4, k * 0.7], 1).astype(F), 1.0, 3, 5)
        swollen = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))
        c = L.mix(np.asarray(HAIR[1], F) * 0.72, np.asarray(HAIR[2], F) * 0.80, np.clip(0.25 + 0.60 * swollen + 0.45 * n, 0, 1))
        return c * ((0.90 + 0.10 * np.sin(f * 24 + 2.0 * n)) * (0.13 + 0.92 * swollen ** 0.9) * (0.55 + 0.45 * L.step(0.0, 0.30, x)))[:, None]

    def flame(u, v):
        c = L.mix((206, 92, 22), (232, 178, 88), L.step(0.02, 0.30, v))
        c = L.mix(c, (216, 116, 30), L.step(0.55, 1.0, v))
        return L.mix(c, (96, 70, 110), L.step(0.14, 0.0, v) * 0.7)

    def wax(u, v):
        n = L.fbm(np.stack([u * 9, v * 5, u * 0], 1).astype(F), 1.0, 3, 4)
        c = L.mix((150, 132, 96), (210, 194, 154), L.step(-0.3, 0.4, n + 0.7 * v))
        c = c * (0.92 + 0.10 * np.sin(u * 40 + 5 * n))[:, None]
        return L.mix(c, (236, 190, 116), L.step(0.70, 1.0, v) * 0.65)

    recipes = {
        'derme': derme, 'lueur_oeil': lambda t: eye(t, True), 'oeil_mort': lambda t: eye(t, False),
        'basalte': lambda t: O.basalt(t, organs, skin, seed=11, wax=waxed, flames=flames),
        'ivoire': lambda t: M.ivory(t, (132, 104, 62), (212, 196, 152), 3),
        'metal_bronze': cast_bronze,
        'portail': portal, 'portail_dos': lambda t: M.timber(t, (52, 38, 28), (112, 86, 60), 7, axis=1, rings=60),
    }
    swatches = {
        **stolen_tiles(),
        'frange_poil': T.Swatch(M.strand_tile(*HAIR, 5, 42, gap=0.70), 0.26, 0.26, 1.35, unit=True),
        'frange_laine': T.Swatch(M.strand_tile((26, 22, 20), (62, 52, 44), (104, 92, 78), 7, 34, gap=0.60), 0.15, 0.26, 1.0, unit=True),
        'tresse': T.Swatch(plait, 0.24, 0.17, 1.4, unit=True),
        'metal_cloche': T.Swatch(lambda t: t.by_variant(bronze), BELL_S, BELL_V, 0.72, variants=3),
        'metal_grelot': T.Swatch(lambda u, v: grelot_paint(u, v), 0.09, 0.18, 1.0, unit=True),
        'metal_or': T.Swatch(lambda t: M.iron(t, (96, 66, 28), (180, 134, 64), (74, 56, 30), 0.34, 12, dents=0.4), 0.12, 0.18, 1.3, wrap=True, lie='across'),
        'metal_torque': T.Swatch(torsade, 0.158, math.tau * 0.0150, 1.5, wrap=True, lie='across'),
        'metal_anneau': T.Swatch(lambda t: M.iron(t, (66, 46, 24), (146, 108, 56), (60, 104, 88), 0.50, 9, dents=0.4), 0.10, 0.06, 1.1, wrap=True, lie='across'),
        'metal_fer': T.Swatch(lambda t: M.iron(t, (44, 41, 40), (92, 86, 80), (104, 54, 30), 0.50, 6), 0.30, 0.065, 1.2, wrap=True, lie='across'),
        'metal_penture': T.Swatch(hinge_band, 0.512, 0.150, 1.15, wrap=True, lie='across', v0=-0.075),
        'cuir_ceinture': T.Swatch(lambda t: M.leather(t, (46, 28, 22), (98, 60, 42), width=0.104, seed=7), 0.80, 0.140, 1.0, wrap=True, lie='across', v0=-0.004),
        'bardeau': T.Swatch(lambda t: t.by_variant(bardeau), 0.232, 0.132, 1.05, v0=-0.066, variants=4),
        'cire': T.Swatch(wax, 0.10, 0.10, 1.2, unit=True), 'lueur_flamme': T.Swatch(flame, 0.05, 0.05, 1.0, unit=True, shade=1.0),
        'corne': T.Swatch(lambda t: M.horn(t, (46, 42, 42), (112, 102, 92), 6, (36, 32, 32)), 0.068, 0.084, 1.3, v0=-0.042),
    }
    return recipes, swatches


def grelot_paint(u, v):
    """Grelot de laiton : ceinture, fente en croissant, patine."""
    n = L.fbm(np.stack([u * 7, v * 5, u * 0], 1).astype(F), 1.0, 3, 3)
    c = L.mix((86, 60, 26), (178, 134, 64), L.step(-0.4, 0.4, n))
    c = L.mix(c, (66, 104, 86), L.step(0.05, 0.45, n + 0.3 * np.sin(u * 19)) * 0.6)
    c = L.mix(c, (206, 164, 92), np.exp(-(((v - 0.50) / 0.035) ** 2)) * 0.7)
    c = L.mix(c, (30, 20, 12), np.exp(-(((np.abs(v - 0.50) - 0.055) / 0.014) ** 2)) * 0.6)
    slit = (np.abs(((u * 2) % 1) - 0.5) < 0.045) * (v > 0.66)
    return L.mix(c, (12, 8, 6), slit * 0.9)


# =============================================================================
# Massue : la cloche et son mouton
# =============================================================================

def build_bell():
    print('cloche', flush=True)
    f = L.Field(L.ticks(-0.16, 0.16, 0.0036 * STEP), L.ticks(-0.32, 1.60, 0.0050 * STEP), L.ticks(-0.16, 0.22, 0.0036 * STEP))
    f.path([(0, -0.225, 0), (0, 0.10, 0), (0, 0.34, 0.002), (0, 0.60, 0.008)], [0.047, 0.047, 0.050, 0.060], 0.02, 24)
    # mouton : grosse poutre chantournée où la cloche était pendue
    f.box((0, 1.020, 0.030), (0.068, 0.440, 0.062), 0.016, 0.040)
    f.box((0, 1.110, 0.095), (0.058, 0.210, 0.052), 0.016, 0.030)
    f.ell((0, 1.330, 0.110), (0.060, 0.070, 0.056), 0.020)
    f.ell((0, 0.880, 0.110), (0.060, 0.070, 0.056), 0.020)
    for y in (0.690, 1.440):
        f.path([(-0.10, y, -0.052), (0.10, y, -0.052)], 0.026, 0.008, 4, 'cut')
        f.path([(-0.10, y, 0.104), (0.10, y, 0.104)], 0.026, 0.008, 4, 'cut')
    plain = f.copy()
    for s in (-1, 1):  # entailles et frise gravée sur les flancs
        for k in range(9):
            y = 0.760 + 0.075 * k
            f.stroke(f.settle([(s * 0.075, y, 0.0), (s * 0.075, y + 0.034, 0.030), (s * 0.075, y, 0.060)]), 0.0075, 0.0075, 0.001, 0.3)
        for z in (-0.016, 0.076):
            f.stroke(f.settle([(s * 0.075, 0.70 + 0.05 * k, z) for k in range(15)]), 0.0060, 0.0065, 0.001, 0.2)
    f.push(lambda p, n: 0.0016 * L.fbm(p, np.array([40, 9, 40], F), 3, 3) - 0.0060 * L.step(0.92, 0.99, L.ridges(p + 0.02 * L.gnoise(p * 6, 4)[:, None], np.array([15, 2.4, 15], F), 1, 8)))
    wood = plain.object('mouton', 'chene', 1500, lambda p: np.where(p[:, 1] > 0.60, 0.7, 1.0), detail=f)
    bells, iron, studs = L.Kitbag(), L.Kitbag(), L.Kitbag()
    crown_, down = np.array([0.0, 1.110, -0.088]), np.array([0.0, 0.04, -1.0])
    r, high = 0.212, 0.350
    bell(bells, 'metal_cloche', crown_, down, r, high, 32, 0, 0.13, 5, face=(0, 1, 0))
    clapper(iron, 'metal_chaine', crown_, down, r, high)
    for q in (-1, 1):  # anses couronnées, passées dans les brides
        for s in (-1, 1):
            L.tube(bells, 'metal_anse', [crown_ + np.array([s * 0.030, q * 0.028, 0.010]) + np.array([s * 0.018 * math.sin(b), q * 0.030 * math.sin(b), 0.052 * (1 - math.cos(b)) * 0.5]) for b in np.linspace(0, math.pi, 7)], 0.0135, 6)
    for y in (0.985, 1.235):  # brides de fer qui sanglent la cloche au mouton
        ring = [(0.078, y, -0.052), (0.082, y, 0.020), (0.076, y, 0.100), (0.052, y, 0.156), (-0.052, y, 0.156), (-0.076, y, 0.100), (-0.082, y, 0.020), (-0.078, y, -0.052), (-0.040, y + (1.11 - y) * 0.35, -0.074), (0.040, y + (1.11 - y) * 0.35, -0.074)]
        P = L.spline(ring + ring[:1], 27)[:-1]
        K.strap(iron, 'metal_fer', plain, P, 0.044, 0.010, lift=0.001, n=17, closed=True, smooth=1, hollow=0.02)
        for x, z, n_ in ((0.086, 0.030, (1, 0, 0)), (-0.086, 0.030, (-1, 0, 0)), (0.0, 0.166, (0, 0, 1))):
            K.dome(studs, 'metal_clou', (x, y, z), n_, 0.0135, 0.7, 6, 1, 0.3, 1.2)
    for y, wd in ((0.640, 0.050), (1.462, 0.040)):
        ring = K.smooth_line(K.ring(plain, y, 22, center=(0, 0.02)), 2, True)
        K.strap(iron, 'metal_fer', plain, ring, wd, 0.0095, n=13, closed=True, smooth=2, hollow=0.02)
    for x, y, z, w in ((0.0, 1.475, 0.030, (0, 1, 0)), (0.045, 1.440, -0.012, (0.6, 0.7, -0.4)), (-0.045, 1.440, -0.012, (-0.6, 0.7, -0.4)), (0.0, 1.42, 0.10, (0, 0.6, 0.8)), (0.076, 0.790, 0.03, (1, 0.1, 0)), (-0.076, 0.790, 0.03, (-1, 0.1, 0)), (0.076, 1.360, 0.03, (1, 0.2, 0)), (-0.076, 1.360, 0.03, (-1, 0.2, 0))):
        c = plain.settle((x, y, z))[0]
        K.spike(studs, 'metal_clou', c, w, 0.0165, 0.082, sides=4, collar=False)
        n_ = plain.normal(c, 0.02)[0].astype(float)
        K.dome(studs, 'metal_clou', c + n_ * 0.001, n_, 0.026, 0.22, 6, 1, 0.3, 1.12)
    # chaîne rompue enroulée au col
    P = []
    for k in range(40):
        a = k / 39 * math.tau * 1.7
        y = 0.480 + 0.050 * k / 39 * 1.7
        p = plain.around(y, a)
        P.append(p + L.unit(np.array([p[0], 0, p[2]])) * 0.014)
    K.chain(iron, 'metal_chaine', np.array(P), 0.064, 0.0104, normals=L.unit(np.array(P) * np.array([1, 0, 1])), seg=8, sides=4)
    ring = K.smooth_line(K.ring(plain, -0.215, 18), 2, True)
    K.strap(iron, 'metal_fer', plain, ring, 0.046, 0.0080, n=10, closed=True, smooth=3, hollow=0.05)
    grip_y = np.linspace(-0.190, 0.330, 24)
    around = [max(float(np.linalg.norm(plain.around(y, a)[[0, 2]])) for a in np.arange(8) / 8 * math.tau) for y in grip_y]
    L.tube(iron, 'poignee', np.stack([grip_y * 0, grip_y, grip_y * 0], 1), np.array(around) + 0.0050 + 0.0018 * (np.arange(24) % 2), 9, caps=False)
    club = [wood] + bells.objects('cloche', 60) + iron.objects('fer', 50) + studs.objects('pointes', 40)

    def chene(t):
        c, h = M.timber(t, (54, 40, 29), (122, 96, 68), 5, axis=1, rings=58, crack=1.0)
        c = L.mix(c, (96, 88, 78), L.step(-0.05, 0.4, L.pmap(lambda p: L.fbm(p, 6, 3, 8), t.P)) * 0.5)
        flank = L.step(0.045, 0.060, np.abs(t.P[:, 0])) * L.step(0.69, 0.71, t.P[:, 1]) * L.step(1.42, 1.40, t.P[:, 1]) * L.step(-0.020, -0.012, t.P[:, 2]) * L.step(0.080, 0.072, t.P[:, 2])
        flake = L.pmap(lambda p: L.fbm(p, np.array([30, 8, 30], F), 4, 11), t.P)
        c = L.mix(c, (96, 34, 26), L.step(-0.14, 0.0, flake) * flank * 0.85)
        return M.lichens(t, c, h, (150, 152, 128), 0.20, 24, 19)

    def grip_wrap(t):
        """Lanière de cuir en biais, tour sur tour."""
        c, h = M.leather(t, (44, 28, 22), (98, 62, 42), seed=12)
        ph = (t.S / 0.031 + t.V / 0.34) % 1
        lap = L.step(0.0, 0.10, ph) * (1 - 0.35 * L.step(0.55, 1.0, ph))
        c = c * (0.40 + 0.60 * lap)[:, None]
        return L.mix(c, (140, 98, 68), np.exp(-(((ph - 0.13) / 0.035) ** 2)) * 0.45), h + 0.0030 * lap

    recipes = {
        'chene': chene,
        'metal_clou': lambda t: M.iron(t, (56, 52, 50), (108, 102, 96), (104, 54, 30), 0.45, 8, dents=0.5),
        'metal_anse': lambda t: M.iron(t, (66, 46, 24), (146, 108, 56), (60, 104, 88), 0.55, 9, dents=0.4),
    }
    swatches = {**stolen_tiles(), 'poignee': T.Swatch(grip_wrap, 0.54, 0.36, 1.1),
                'metal_cloche': T.Swatch(lambda t: t.by_variant(bronze), BELL_S, BELL_V * 1.0, 1.55, variants=1),
                'metal_fer': T.Swatch(lambda t: M.iron(t, (44, 41, 40), (92, 86, 80), (104, 54, 30), 0.55, 6), 0.42, 0.065, 1.3, wrap=True, lie='across')}
    density = lambda ob, p: np.full(len(p), 1.0)
    return T.finish({'massue_troll': club}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, swatches, density=density, up=HELD_UP, lay=((1, 0, 0), (0, 0, 1), (0, -1, 0)), **QUALITY)


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        build_body()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_bell()
