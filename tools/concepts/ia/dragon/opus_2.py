"""Dragon de brume n° 2 d'Opus : le Dragon des aurores.

Une vouivre fine et nocturne, couleur d'encre : bois de cerf en écorce de bouleau aux pointes de
lumière, crinière de nageoires en rubans, constellations sur les flancs et, tendue entre ses doigts,
une aurore boréale en guise de voile.

python opus_2.py <copie du jeu> <dossier de sortie> [brouillon]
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
import armurerie as R
import coulee as G
import forme
import opus_lib as L
import opus_peinture as T

F = np.float32
S = D.S
STEP = 1.45 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=24)

INK = dict(dark=(8, 11, 25), mid=(32, 46, 88), light=(96, 152, 164), back=(10, 15, 38), belly=(128, 142, 168), belly_dark=(34, 42, 70), skin=(11, 13, 27))
GREEN, TEAL, VIOLET, ROSE = (34, 142, 80), (8, 84, 96), (52, 26, 108), (104, 26, 88)      # aurore, du bord vers le haut
NIGHT = ((3, 5, 13), (12, 18, 38))                                                          # voile sans lumière
LIGHT = ((6, 34, 40), (12, 112, 92), (70, 214, 140), (214, 255, 226))                       # gorge, pointes : fond, corps, vif, cœur
EYE, GAZE = np.array([0.246, 0.118, 0.500]), np.array([0.84, 0.10, 0.53])
LIP = [(0.262, -0.040, 0.16), (0.256, -0.112, 0.34), (0.226, -0.150, 0.54), (0.186, -0.146, 0.78), (0.152, -0.164, 1.02), (0.126, -0.170, 1.24), (0.100, -0.158, 1.42), (0.046, -0.178, 1.545), (0, -0.192, 1.565)]
FINS = [2.02 - 0.36 * k for k in range(13)]                                 # nageoires du dos : f de leur pied


def lip_at(q):
    P = L.spline(np.array(LIP), 60)
    return np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])


def antler(bag, glow, s):
    """Bois de cerf : perche en écorce de bouleau, andouillers, pointes de lumière."""
    m = np.array([s, 1, 1])
    beam = [(0.200, 0.290, -0.02), (0.340, 0.560, -0.26), (0.500, 0.880, -0.58), (0.620, 1.230, -0.74), (0.620, 1.560, -0.66), (0.540, 1.820, -0.46)]
    girth = [0.088, 0.070, 0.060, 0.050, 0.038, 0.022]
    D.horn(bag, [np.array(p) * m for p in beam], girth, 0, 8, 16, 0.9, (0, 0, 1), mat='bois')
    P = L.spline(np.array(beam), 100)
    tips = [(P[-1], L.unit(P[-1] - P[-6]), 0.022, 0.26, (-0.02, 0.05, 0.05))]
    for at, way, ln, r in ((0.16, (0.10, 0.62, 0.90), 0.50, 0.046), (0.38, (0.62, 0.72, 0.34), 0.46, 0.042), (0.60, (0.88, 0.60, -0.28), 0.44, 0.038), (0.78, (0.74, 0.86, -0.42), 0.38, 0.032), (0.52, (-0.56, 0.90, -0.10), 0.30, 0.028)):
        p, d = P[int(at * 99)], L.unit(np.array(way))
        line = [p, p + d * ln * 0.45 + (0, -0.02, 0), p + d * ln + (0, 0.06, 0)]
        D.horn(bag, [np.array(q) * m for q in line], [r, r * 0.80, r * 0.52], 1, 5, 6, 0.9, (0, 0, 1), mat='bois')
        tips.append((np.array(line[2]), L.unit(line[2] - line[1]), r * 0.52, ln * 0.52, (0, 0.04, 0)))
    for p, d, r, ln, lift in tips:
        D.horn(glow, [(p - d * 0.02) * m, (p + d * ln * 0.5 + lift) * m, (p + d * ln + np.array(lift) * 3) * m], [r * 1.02, r * 0.66, 0.003], 0, 5, 5, 0.9, (0, 0, 1), mat='lueur_pointe')


def build_head(bag, glow):
    print('tête', flush=True)
    f, h = D.block((-0.56, 0.56), (-0.44, 0.56), (-0.52, 1.72), 0.0128 * STEP)
    h.ell((0, 0.060, 0.14), (0.300, 0.265, 0.42), 0.06)
    h.ell((0, 0.020, -0.14), (0.290, 0.300, 0.30), 0.08)
    h.path([(0, 0.050, 0.42), (0, -0.010, 0.80), (0, -0.045, 1.15), (0, -0.048, 1.44)], [0.240, 0.168, 0.126, 0.110], 0.07, 26, flat=((0, 1, 0), 0.92))
    h.path([(0, 0.262, 0.40), (0, 0.150, 0.80), (0, 0.082, 1.12), (0, 0.082, 1.42)], [0.052, 0.036, 0.030, 0.036], 0.05, 26)            # chanfrein creusé
    h.path([(0.110, -0.020, 1.14), (0.188, 0.012, 0.82), (0.282, 0.030, 0.48), (0.318, 0.050, 0.16)], [0.022, 0.034, 0.046, 0.036], 0.045, 30, both=True)       # pommettes en lame
    h.path([(0.110, 0.180, 0.80), (0.190, 0.242, 0.58), (0.264, 0.280, 0.32), (0.262, 0.300, 0.02), (0.200, 0.250, -0.20)], [0.026, 0.048, 0.056, 0.062, 0.050], 0.036, 36, both=True)       # arcades, jusqu'au pied des bois
    h.ell((0.074, 0.020, 1.455), (0.050, 0.050, 0.085), 0.035, both=True)
    h.path([(0.082, 0.052, 1.530), (0.112, 0.046, 1.460), (0.118, 0.006, 1.390)], [0.010, 0.020, 0.008], 0.010, 16, 'cut', both=True)                        # naseaux en virgule
    h.path([(0.246, -0.036, 0.36), (0.220, -0.070, 0.60), (0.176, -0.080, 0.84), (0.138, -0.094, 1.08), (0.108, -0.084, 1.30)], [0.046, 0.056, 0.052, 0.050, 0.050], 0.05, 30, both=True)
    h.path(LIP, [0.030, 0.040, 0.040, 0.036, 0.036, 0.034, 0.033, 0.036, 0.040], 0.040, 60, both=True)
    h.path([(0, 0.010, 1.480), (0, -0.070, 1.545), (0, -0.160, 1.572), (0, -0.236, 1.556)], [0.050, 0.056, 0.044, 0.014], 0.050, 16, flat=((1, 0, 0), 1.2))                         # bec
    h.ell((0.284, -0.050, 0.10), (0.086, 0.170, 0.190), 0.06, both=True)
    for s in (-1, 1):
        h.ell(EYE * (s, 1, 1) + (s * 0.030, 0.0, 0.012), (0.090, 0.062, 0.110), 0.05, None, 'cut')
        D.eye_socket(f, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.072, slant=0.36, tall=0.50, wide=1.16, lid=0.017, hood=0.12)
    h.ell((0, -0.254, 0.84), (0.124, 0.124, 0.80), 0.020, None, 'cut')
    for k in range(7):                                                                                                                    # rictus fin au-dessus des dents
        q = 1.30 - 0.100 * k
        h.stroke([(0.092 + 0.013 * k, 0.020 + 0.004 * k, q + 0.060), (0.126 + 0.015 * k, -0.036, q), (0.142 + 0.015 * k, -0.096, q + 0.010)], 0.015, 0.0110, 0.005, both=True)
    h.stroke([(0.140, 0.110, 0.860), (0.214, 0.052, 0.740), (0.268, 0.024, 0.600), (0.302, 0.044, 0.420)], 0.018, 0.014, 0.006, both=True)
    h.stroke([(0.318, -0.030, 0.240), (0.340, -0.120, 0.140), (0.310, -0.230, 0.090)], 0.020, 0.014, 0.005, both=True)
    for s in (-1, 1):
        antler(bag, glow, s)
        m = np.array([s, 1, 1])
        for pts, r in (([(0.240, 0.310, 0.46), (0.290, 0.390, 0.34), (0.310, 0.430, 0.20)], [0.034, 0.024, 0.003]), ([(0.300, 0.030, 0.10), (0.390, 0.040, -0.06), (0.440, 0.030, -0.24)], [0.040, 0.030, 0.003]), ([(0.310, -0.110, 0.06), (0.390, -0.150, -0.08), (0.430, -0.200, -0.24)], [0.036, 0.026, 0.003])):
            D.horn(bag, [np.array(p) * m for p in pts], r, 2, 6, 6, mat='bois')
        bones = []
        for k in range(7):                                                                                                                # collerette tendue, qui s'ouvre autour du cou
            a = math.radians(38 + 19.5 * k)
            out = np.array([s * math.sin(a), math.cos(a) * 0.92, 0.0])
            foot = np.array([0, 0.045, -0.06 - 0.03 * math.sin(a)]) + out * (0.275, 0.275, 1)
            ln = (0.62, 0.90, 1.08, 1.12, 1.02, 0.82, 0.54)[k]
            bones.append([foot, foot + out * ln * 0.40 + (0, 0, -ln * 0.24), foot + out * ln * 0.74 + (0, 0.02, -ln * 0.58)])
        D.fin(glow, 'lueur_nageoire', bones, (0.20, 0.24, 0.28, 0.28, 0.26, 0.22, 0.16), 0.034, 'bois', 2, 0, 7, 4, 0.26, (0, 0, 1), 5, 0.03, 0.05)
    for k, (q, ln) in enumerate(((0.20, 0.62), (-0.02, 0.86), (-0.24, 0.96))):                                                             # crinière
        D.veil(glow, 'lueur_ruban', (0, 0.300 - 0.03 * k, q), (0, 0.80, -0.70), ln, 0.20, (1, 0, 0), (0, -0.42, -0.30), 0.10, k * 1.7, 8, 2, 0.10, 0)
    g = random.Random(3)
    q = 0.30
    k = 0
    while q < 1.50:                                                                                                                       # dents en aiguilles, inégales
        ln = (0.075, 0.125, 0.060, 0.165, 0.080, 0.105)[k % 6] * (1.25 if q > 1.15 else 1.0) * g.uniform(0.85, 1.15)
        x, y, z = lip_at(q)
        for s in (-1, 1):
            D.tooth(bag, (s * x * 0.90, y - 0.004, z), (s * (x * 0.96 + 0.010), y - 0.028 - ln, z + 0.01), 0.0165 + 0.055 * ln, 0.14, 4)
        q += 0.058 + 0.05 * ln
        k += 1
    for s in (-1, 1):
        D.eyeball(glow, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.072)
    gorge = L.Field(L.ticks(-0.18 * S, 0.18 * S, 0.02 * S), L.ticks(-0.32 * S, 0.02 * S, 0.02 * S), L.ticks(-0.50 * S, 0.10 * S, 0.02 * S))
    gorge.ell(D.rig([(0, -0.140, 0.18)])[0], np.array([0.112, 0.080, 0.24]) * S, 0.002)
    freckles = [(s * x, y, q) for s in (-1, 1) for x, y, q in ((0.33, 0.10, 0.30), (0.33, 0.03, 0.40), (0.31, -0.02, 0.24), (0.27, -0.01, 0.62), (0.21, 0.02, 0.74), (0.17, 0.01, 0.90), (0.30, 0.17, 0.16), (0.30, -0.05, 0.50), (0.24, 0.0, 0.68), (0.32, 0.06, 0.12))]
    stars(glow, f, freckles, 0.017, g)
    head = f.object('tete', 'ecaille_tete', 6000, lambda p: np.where(p[:, 2] < -0.20 * S, 0.7, 1.4))
    return [head, gorge.object('gorge', 'lueur_gorge', 160)]


def build_jaw(bag, glow):
    print('mâchoire', flush=True)
    f, h = D.block((-0.38, 0.38), (-0.32, 0.32), (-0.30, 1.48), 0.0125 * STEP)
    ram = [(0.246, 0.040, -0.04), (0.222, -0.040, 0.26), (0.172, -0.044, 0.62), (0.130, -0.028, 0.92), (0.086, -0.016, 1.18), (0, -0.020, 1.300)]
    h.path(ram, [0.074, 0.072, 0.060, 0.052, 0.046, 0.046], 0.04, 40, both=True)
    h.ell((0, -0.074, 0.50), (0.170, 0.050, 0.64), 0.05)
    h.ell((0, -0.056, 1.18), (0.086, 0.060, 0.130), 0.04)
    h.ell((0.246, 0.080, 0.02), (0.062, 0.150, 0.140), 0.05, both=True)
    h.path([(0, -0.104, 0.10), (0, -0.120, 0.55), (0, -0.100, 1.05)], [0.040, 0.034, 0.026], 0.05, 20)
    h.ell((0, 0.056, 0.60), (0.118, 0.080, 0.62), 0.020, None, 'cut')
    h.path([(0, -0.024, 0.02), (0, 0.004, 0.36), (0, -0.002, 0.72), (0, 0.014, 1.00)], [0.076, 0.070, 0.052, 0.018], 0.02, 26, flat=((0, 1, 0), 0.42))
    h.stroke([(0, 0.05, 0.12), (0, 0.05, 0.50), (0, 0.04, 0.88)], 0.014, 0.014)
    P = L.spline(np.array(ram), 60)
    at = lambda q: np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])
    g = random.Random(8)
    q, k = 0.30, 0
    while q < 0.985:
        ln = (0.070, 0.115, 0.055, 0.090, 0.150, 0.065)[k % 6] * g.uniform(0.85, 1.15)
        x, y, z = at(q)
        for s in (-1, 1):
            D.tooth(bag, (s * x * 0.90, y + 0.030, z), (s * x * 0.95, y + 0.056 + ln, z + 0.012), 0.0160 + 0.055 * ln, -0.12, 4)
        q += 0.058 + 0.05 * ln
        k += 1
    for s in (-1, 1):
        for k, (x, y, q, ln) in enumerate(((0.214, -0.080, 0.22, 0.46), (0.176, -0.086, 0.50, 0.40), (0.128, -0.076, 0.80, 0.34))):
            D.veil(glow, 'lueur_ruban', (s * x, y, q), (s * 0.30, -0.56, -0.78), ln, 0.085, (s * 0.8, 0.6, 0.0), (0, -0.05, -0.20), 0.09, k * 2.1, 6, 2, 0.15, 0)
    D.veil(glow, 'lueur_ruban', (0, -0.090, 1.16), (0, -0.80, -0.60), 0.60, 0.085, (1, 0, 0), (0, 0.05, -0.40), 0.09, 0.4, 7, 2, 0.10, 0)
    return [f.object('machoire', 'ecaille_machoire', 2300)]


def stars(bag, f, spots, size, g):
    """Points de lumière dans la peau. spots : (x, y, f) près d'elle."""
    if not len(spots):
        return
    P = f.settle(D.rig(spots), 0.003 * S, 14).astype(float)
    N = f.normal(P, 0.02).astype(float)
    for p, n in zip(P, N):
        r = size * S * g.uniform(0.55, 1.3)
        a = L.unit(np.cross(n, (0.3, 0.2, 1.0)))
        b = np.cross(n, a)
        pts = [p + n * 0.0010] + [p + (a * math.cos(k * math.pi / 3) + b * math.sin(k * math.pi / 3)) * r + n * 0.0002 for k in range(6)]
        faces = [(0, k + 1, (k + 1) % 6 + 1) for k in range(6)]
        if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ n < 0:
            faces = [q[::-1] for q in faces]
        bag.add('lueur_etoile', np.array(pts), faces, [(0.02 if i == 0 else 0.98, 0.5) for q in faces for i in q])


def constellations(f):
    """Dessins du ciel, un par flanc : étoiles (x, y, f) et traits qui les relient."""
    right = [(1.0, 2.95, 0.55), (1.0, 2.62, 0.30), (1.0, 2.70, -0.10), (1.0, 2.42, -0.42), (1.0, 2.50, -0.84), (1.0, 2.20, -1.10), (1.0, 2.02, -0.70), (1.0, 2.10, 0.05), (1.0, 1.86, 0.42)]
    left = [(-1.0, 2.80, 0.70), (-1.0, 2.56, 0.42), (-1.0, 2.34, 0.62), (-1.0, 2.20, 0.18), (-1.0, 2.44, -0.16), (-1.0, 2.14, -0.44), (-1.0, 2.40, -0.78), (-1.0, 2.62, -0.62), (-1.0, 2.20, -1.20), (-1.0, 1.90, -0.06)]
    links = {1: ((0, 1), (1, 2), (2, 3), (3, 4), (3, 6), (5, 6), (6, 7), (7, 1), (7, 8)), -1: ((0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 4), (5, 8), (3, 9))}
    lines = []
    for s, pts in ((1, right), (-1, left)):
        P = f.settle(D.rig(pts), 0.0, 30).astype(float)
        lines += [f.line(np.array([P[i], (P[i] + P[j]) / 2, P[j]]), 12) for i, j in links[s]]
    return right + left, lines


def build_body(bag, glow, g):
    print('tronc', flush=True)
    f, h = D.trunk(0.0235 * STEP, ribs=0.95, bulk=0.88, lean=0.9)
    crest = [(q, D.crest(f, 0.0, q)) for q in FINS]
    spots, lines = constellations(f)
    stars(glow, f, spots, 0.052, g)
    dust = []
    for _ in range(54):
        a, q = g.uniform(0.55, 2.0) * g.choice((-1, 1)), g.uniform(-2.2, 1.8)
        dust.append((math.sin(a) * 0.95, 2.3 + math.cos(a) * 0.95, q))
    stars(glow, f, dust, 0.022, g)
    tall = (0.62, 0.84, 1.00, 1.10, 1.14, 1.12, 1.06, 0.98, 0.90, 0.82, 0.74, 0.68, 0.62)
    bones = [[(0, y - 0.03, q), (0, y + ln * 0.42, q - ln * 0.20), (0, y + ln * 0.72, q - ln * 0.52)] for (q, y), ln in zip(crest, tall)]
    D.fin(glow, 'lueur_nageoire', bones, [0.26 * ln for ln in tall], 0.050, 'bois', 2, [0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2], 6, 3, 0.26)
    for s in (-1, 1):                                                                                 # rubans des épaules et des hanches
        for k, (x, y, q, ln) in enumerate(((0.78, 3.02, 0.92, 1.30), (0.62, 3.12, 0.56, 1.50), (0.90, 2.74, 1.16, 0.95), (0.42, 2.62, -1.05, 1.15), (0.34, 2.52, -1.45, 1.0))):
            D.veil(glow, 'lueur_ruban', (s * x, D.crest(f, s * x, q) - 0.06 if k != 2 else y, q), (s * 0.42, 0.56, -0.76), ln, 0.17, (s * 1.0, 0.3, 0.1), (s * 0.05, -0.34, -0.20), 0.11, k * 1.4, 9, 2, 0.12, 1 if k < 3 else 2)
    trunk = f.object('tronc', 'ecaille_corps', 4800)
    L.cull(trunk, lambda p: (p[:, 2] < -2.40 * S) | (p[:, 2] > 2.80 * S))
    return [trunk], lines


def build_neck(glow, g):
    f, h = D.segment(0.0165 * STEP, D.NECK, (0.420, 0.391), cords=0.07, nape=0.075)
    bones = [[(0, 0.40, q), (0, 0.40 + ln * 0.42, q - ln * 0.24), (0, 0.40 + ln * 0.68, q - ln * 0.60)] for q, ln in ((0.02, 0.84), (0.35, 0.86), (0.68, 0.84), (1.01, 0.80))]
    D.fin(glow, 'lueur_nageoire', bones, (0.20, 0.22, 0.22, 0.20), 0.040, 'bois', 2, 0, 6, 3, 0.26)
    for s in (-1, 1):
        D.veil(glow, 'lueur_ruban', (s * 0.31, 0.26, 0.45), (s * 0.50, 0.30, -0.90), 0.80, 0.13, (s * 0.5, 0.9, 0.3), (s * 0.05, -0.30, -0.10), 0.11, s, 8, 2, 0.12, 0)
    stars(glow, f, [(s * 0.45, y, q) for s, y, q in ((1, 0.10, 0.20), (1, -0.08, 0.52), (1, 0.16, 0.84), (-1, 0.04, 0.34), (-1, 0.18, 0.62), (-1, -0.10, 0.90))], 0.024, g)
    return [f.object('cou', 'ecaille_cou', 1900)]


def build_tail(glow, g):
    f, h = D.segment(0.0170 * STEP, D.TAIL, (0.385, 0.3234), way=-1, swell=0.0, nape=0.07)
    bones = [[(0, 0.34, q), (0, 0.34 + ln * 0.42, q - ln * 0.26), (0, 0.34 + ln * 0.62, q - ln * 0.64)] for q, ln in ((0.02, 0.76), (-0.35, 0.74), (-0.72, 0.72), (-1.09, 0.70))]
    D.fin(glow, 'lueur_nageoire', bones, (0.18, 0.18, 0.18, 0.17), 0.036, 'bois', 2, 2, 5, 3, 0.26)
    stars(glow, f, [(s * 0.40, y, q) for s, y, q in ((1, 0.05, -0.25), (1, 0.12, -0.80), (-1, 0.0, -0.45), (-1, 0.14, -0.95))], 0.024, g)
    return [f.object('queue', 'ecaille_queue', 1500)]


def build_tip(glow):
    """Bout de queue : un éventail de longs rubans, comme une comète."""
    f, h = D.block((-0.40, 0.40), (-0.38, 0.40), (-1.30, 0.42), 0.0170 * STEP)
    h.path([(0, 0, 0), (0, 0, -0.45), (0, 0.02, -0.95), (0, 0.03, -1.20)], [0.3234, 0.23, 0.12, 0.07], 0.03, 20)
    bones = []
    for k in range(8):                                                                                # éventail tendu
        a = (k - 3.5) / 3.5
        foot = np.array([a * 0.09, 0.03, -0.80 - 0.32 * (1 - abs(a))])
        d = L.unit(np.array([a * 0.92, 0.12, -1.0]))
        ln = 2.15 - 0.70 * a * a
        bones.append([foot, foot + d * ln * 0.45 + (0, 0.03, 0), foot + d * ln + (a * 0.16, -0.06, 0)])
    D.fin(glow, 'lueur_nageoire', bones, [0.36] * 8, 0.040, 'bois', 2, 2, 8, 3, 0.24, (0, 1, 0), 5, 0.04, 0.05)
    bones = [[(0, y, q), (0, y + 0.26, q - 0.20), (0, y + 0.40, q - 0.48)] for q, y in ((-0.02, 0.28), (-0.34, 0.22), (-0.66, 0.16))]
    D.fin(glow, 'lueur_nageoire', bones, (0.16, 0.16, 0.14), 0.034, 'bois', 2, 2, 5, 3, 0.26)
    return [f.object('bout', 'ecaille_bout', 900)]


def build_wing(g):
    print('ailes', flush=True)
    f, h = D.arm(0.0205 * STEP)
    bras, main = L.Kitbag(), L.Kitbag()
    tip = np.array(D.WRIST) + np.array(D.FINGERS[3])
    D.sail(bras, 'lueur_voile_bras', [(0, 0, 0), (0.8, 0.14, -0.14), D.ELBOW, (2.4, 0.20, 0.05), D.WRIST], [D.FLANK[0], D.FLANK[1], tip], 20, 10, 0.02, 0.24, 0.15, None, 0.5, 0.07, 5.0)
    for k, (p, way, ln) in enumerate((((1.60, 0.36, -0.52), (0.25, 0.60, -0.90), 0.86), ((1.20, 0.34, -0.36), (0.05, 0.66, -0.86), 0.62), ((2.05, 0.32, -0.24), (0.40, 0.50, -0.80), 0.58))):
        D.veil(bras, 'lueur_ruban', p, way, ln * 1.35, 0.15, (1, 0.2, 0.2), (0, -0.30, -0.10), 0.11, k * 1.6, 8, 2, 0.10, 1)
    stars(bras, f, [(0.4, 0.4, 0.05), (0.75, 0.42, -0.08), (1.1, 0.40, -0.15), (2.0, 0.40, 0.0), (2.4, 0.36, 0.12), (2.8, 0.30, 0.28)], 0.026, g)
    fingers = [[(0, 0, 0), tuple(np.array(p) * 0.36 + (0, 0.10, 0)), tuple(np.array(p) * 0.70 + (0, 0.09, 0)), p] for p in D.FINGERS]
    for k, (line, p) in enumerate(zip(fingers, D.FINGERS)):
        r = np.interp(np.linspace(0, 1, 15), (0, 0.10, 0.30, 0.36, 0.42, 0.62, 0.68, 0.74, 1.0), np.array([0.105, 0.072, 0.054, 0.074, 0.050, 0.038, 0.054, 0.034, 0.014]) * (1.0 if k == 0 else 0.86))
        L.tube(main, 'phalange', D.rig(L.spline(np.array(line), 15)), r * S, 7, unit=True)
        d = L.unit(np.array(p) - np.array(line[2]))
        D.veil(main, 'lueur_ruban', np.array(p) - d * 0.10, d, 1.15, 0.13, (0, 1, 0), (0, -0.16, -0.20), 0.12, k * 1.2, 9, 2, 0.15, 0)
    for k in range(3):
        D.sail(main, 'lueur_voile_%d' % (k + 1), fingers[k], fingers[k + 1], 16, 10, 0.02, 0.20, 0.28, None, None, 0.07, 4.0)
    D.horn(main, [(0.02, 0.0, 0.05), (0.06, 0.03, 0.40), (0.10, -0.03, 0.66), (0.12, -0.14, 0.82)], [0.100, 0.082, 0.050, 0.004], 2, 7, 9, mat='bois')
    D.horn(main, [(-0.06, 0.04, 0.02), (-0.14, 0.20, 0.10), (-0.18, 0.30, 0.02)], [0.052, 0.036, 0.003], 2, 5, 5, mat='bois')
    palm, h = D.block((-0.26, 0.26), (-0.24, 0.24), (-0.26, 0.26), 0.0170 * STEP)
    h.ell((0, 0, 0), (0.160, 0.140, 0.160), 0.03)
    for p in D.FINGERS:
        d = L.unit(np.array(p))
        h.path([(0, 0, 0), d * 0.20 + (0, 0.02, 0)], [0.108, 0.070], 0.05, 6)
    return [f.object('bras_aile', 'ecaille_bras', 1300)] + bras.objects('aile', 60, fix=False), [palm.object('paume', 'ecaille_paume', 260)] + main.objects('main', 60, fix=False)


def build_legs(g):
    print('pattes', flush=True)
    a, h = D.thigh(0.0180 * STEP)
    bag = L.Kitbag()
    for k, (y, q) in enumerate(((-0.30, -0.22), (-0.62, -0.08))):
        D.veil(bag, 'lueur_ruban', (0, y, q), (0.05, -0.25, -0.95), 0.80, 0.13, (1, 0, 0), (0, 0.10, 0), 0.11, k * 2.0, 7, 2, 0.10, 2)
    stars(bag, a, [(x, y, q) for x in (-0.45, 0.45) for y, q in ((-0.10, 0.10), (-0.36, 0.0), (-0.52, 0.26), (-0.80, 0.30))], 0.024, g)
    thigh = [a.object('cuisse', 'ecaille_cuisse', 1100)] + bag.objects('cuisse', 60, fix=False)
    b, h = D.shin(0.0150 * STEP)
    bag = L.Kitbag()
    for x, a_ in ((-0.17, -0.34), (0.0, 0.0), (0.17, 0.34)):
        d = np.array([math.sin(a_), 0, math.cos(a_)])
        p = np.array([x * 0.55, -1.0, 0.02]) + d * 0.40
        D.horn(bag, [p, p + d * 0.16 + (0, 0.035, 0), p + d * 0.30 + (0, -0.045, 0), p + d * 0.36 + (0, -0.110, 0)], [0.060, 0.050, 0.028, 0.004], 2, 6, 7, 0.75, (0, 1, 0), mat='bois')
    D.horn(bag, [(0, -1.02, -0.36), (0, -1.00, -0.52), (0, -1.08, -0.64)], [0.050, 0.036, 0.004], 2, 6, 6, 0.75, (0, 1, 0), mat='bois')
    for k, (y, q, ln) in enumerate(((-0.36, -0.30, 0.60), (-0.56, -0.38, 0.72), (-0.74, -0.40, 0.56))):
        D.veil(bag, 'lueur_ruban', (0, y, q + 0.05), (0, 0.10, -1.0), ln * 1.25, 0.12, (1, 0, 0), (0, 0.16, 0), 0.11, k * 1.5, 7, 2, 0.10, 2)
    return thigh, [b.object('jarret', 'ecaille_jarret', 1900)] + bag.objects('jarret', 60, fix=False)


# =============================================================================
# Peinture
# =============================================================================

def aurora(seed, across=5.0, curtains=((0.50, 0.10, 0.9, 0.26, 0.62), (0.91, 0.040, 1.4, 0.40, 1.0)), hem=True, tones=(GREEN, TEAL, VIOLET, ROSE)):
    """Voile d'aile : une aurore. u d'un os à l'autre, v du poignet au bord ; curtains : (place du
    bord vif, ampleur de son ondulation, ondes, hauteur des rayons, force)."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        ray = L.gnoise(np.stack([u * across * 2.2, v * 0.7, u * 0 + seed], 1).astype(F), seed)
        fine = L.gnoise(np.stack([u * across * 8.5, v * 0.8, u * 0 + seed], 1).astype(F), seed + 1)
        n = L.fbm(np.stack([u * (0.3 + v) * 2.2, v * 2.4, u * 0 + seed * 1.7], 1).astype(F), 1.6, 3, seed + 2)
        fan = L.gnoise(np.stack([u * across * 3.4, v * 0.5, u * 0], 1).astype(F), seed + 3)
        c = L.mix(NIGHT[0], NIGHT[1], np.clip(0.45 + 0.7 * n + 0.45 * fan, 0, 1))
        net = L.ridges(np.stack([u * (0.5 + v) * 7, v * 8, u * 0], 1).astype(F), 1.0, 1, seed + 5)
        c = L.mix(c, (3, 5, 13), L.step(0.88, 0.98, net) * 0.6)
        for place, wave, turns, reach, force in curtains:
            edge = place + wave * np.sin(u * turns * math.tau + seed * 2.1) + 0.030 * ray
            d = edge - v
            tall = reach * np.clip(0.75 + 0.75 * ray + 0.35 * fine, 0.25, 1.6)
            glow = np.where(d > 0, np.exp(-d / tall * 1.6), np.exp(d / 0.012)) * np.clip(0.56 + 0.56 * ray + 0.52 * fine, 0.05, 1.25) * force
            t = np.clip(d / reach, 0, 1.4)
            tint = L.mix(L.mix(L.mix(tones[0], tones[1], L.step(0.05, 0.40, t)), tones[2], L.step(0.35, 0.85, t)), tones[3], L.step(0.80, 1.3, t) * 0.6)
            c = c + tint * glow[:, None]
        bone = np.minimum(u, 1 - u) * (0.2 + v)
        c = c * (0.30 + 0.70 * L.step(0.0, 0.10, bone))[:, None]
        if hem:
            c = c + np.asarray(tones[0], F) * (L.step(0.965, 0.985, v) * 0.50)[:, None]
        return np.clip(c, 0, 255)
    return paint


def ribbon_tile(tones, seed):
    """Ruban de nageoire : encre au pied, rayons au milieu, lumière au bord et à la pointe."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        ray = L.gnoise(np.stack([u * 7, v * 1.1, u * 0 + seed], 1).astype(F), seed)
        fine = L.gnoise(np.stack([u * 19, v * 1.6, u * 0 + seed], 1).astype(F), seed + 1)
        c = L.mix(NIGHT[0], NIGHT[1], np.clip(0.5 + 0.6 * ray, 0, 1))
        side = np.abs(u - 0.5) * 2
        rise = np.clip(L.step(0.30, 1.0, v + 0.16 * ray) * (0.45 + 0.55 * ray + 0.45 * fine), 0, 1)
        rim = L.step(0.72, 0.98, side) * L.step(0.04, 0.35, v)
        tint = L.mix(tones[1], tones[0], L.step(0.25, 0.95, v))
        c = c + tint * np.clip(rise * 0.85 + rim * 0.70, 0, 1.1)[:, None]
        spine = L.step(0.10, 0.02, side) * L.step(0.9, 0.5, v)
        return np.clip(c * (1 - 0.55 * spine)[:, None], 0, 255)
    return paint


def birch(kind, seed=0):
    """Bois : écorce de bouleau argentée, lenticelles sombres, pied rugueux. kind 2 : griffe noire."""
    if kind == 2:
        return D.horn_tile((26, 28, 40), (72, 80, 104), (16, 18, 30), 6, 7, 0.35)

    def paint(u, v):
        q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
        ring = np.stack([np.cos(q), np.sin(q)], 1)
        n = L.fbm(np.stack([ring[:, 0], ring[:, 1], v * 6], 1).astype(F), 1.2, 4, seed)
        cord = L.gnoise(np.stack([ring[:, 0] * 4, ring[:, 1] * 4, v * 3.0], 1).astype(F), seed + 1)
        slit = L.gnoise(np.stack([ring[:, 0] * 2.2, ring[:, 1] * 2.2, v * 46], 1).astype(F), seed + 2)
        c = L.mix((74, 82, 98), (176, 184, 194), np.clip(0.50 + 0.6 * n + 0.45 * cord, 0, 1))
        c = L.mix(c, (34, 36, 48), L.step(0.34, 0.52, slit + 0.35 * n) * 0.85)
        c = c * (1 - 0.35 * L.step(0.15, 0.55, -cord))[:, None]
        c = L.mix(c, L.mix((38, 38, 48), (120, 118, 124), np.clip(0.5 + n + 0.5 * cord, 0, 1)), L.step(0.16, 0.02, v + 0.05 * n) * 0.9)
        return np.clip(L.mix(c, (52, 80, 78), L.step(0.45, 1.0, v) * (0.9 if kind else 0.35)), 0, 255)
    return paint


def main():
    g = random.Random(11)
    keys = ('tete', 'machoire', 'corps', 'cou', 'queue', 'bout')
    bags = {k: L.Kitbag() for k in keys}
    lit = {k: L.Kitbag() for k in keys}
    groups = dict(tete=build_head(bags['tete'], lit['tete']), machoire=build_jaw(bags['machoire'], lit['machoire']))
    groups['corps'], lines = build_body(bags['corps'], lit['corps'], g)
    print('cou et queue', flush=True)
    groups['cou'], groups['queue'], groups['queue_bout'] = build_neck(lit['cou'], g), build_tail(lit['queue'], g), build_tip(lit['bout'])
    bras, main_ = build_wing(g)
    groups['cuisse'], groups['jarret'] = build_legs(g)
    for name in keys:
        for bag, tag in ((bags[name], ''), (lit[name], '_lueur')):
            if bag.parts:
                groups['queue_bout' if name == 'bout' else name] += bag.objects(name + tag, 50, fix=False)
    groups['aile_d'], groups['main_d'] = bras, main_
    for side, obs in (('aile_g', bras), ('main_g', main_)):
        groups[side] = [D.mirrored(ob, side + '_' + ob.name, shared=not ob.material_slots[0].material.name.startswith('ecaille')) for ob in obs]
    pieces = {'dragon_' + k: groups[k] for k in ('corps', 'cou', 'queue', 'queue_bout', 'tete', 'machoire', 'aile_d', 'aile_g', 'main_d', 'main_g', 'cuisse', 'jarret')}

    skins = dict(
        tete=D.Hide([(0, -0.05, 1.70), (0, -0.04, 1.25), (0, 0.0, 0.80), (0, 0.05, 0.20), (0, 0.04, -0.55)], [0.110, 0.130, 0.200, 0.310, 0.320], 40, back=0.16),
        machoire=D.Hide([(0, -0.03, 1.45), (0, -0.04, 0.80), (0, -0.03, 0.0), (0, 0.0, -0.35)], [0.090, 0.160, 0.240, 0.260], 30, belly=0.42, rows=2.0),
        corps=D.Hide([(0, 2.72, 2.75), (0, 2.68, 2.10), (0, 2.34, 1.0), (0, 2.26, 0.0), (0, 2.14, -1.2), (0, 2.04, -2.3), (0, 2.02, -3.15)], [0.42, 0.46, 0.76, 0.68, 0.58, 0.42, 0.39], 56, back=0.10, belly=0.55, rows=3.2),
        cou=D.Hide([(0, 0, 1.5), (0, 0, -0.5)], [0.38, 0.435], 44, belly=0.66, rows=3.0, fit=(0.5, 1.5, 15)),
        queue=D.Hide([(0, 0, 0.5), (0, 0, -1.6)], [0.405, 0.30], 40, belly=0.58, rows=2.0, fit=(0.5, 1.6, 18)),
        bout=D.Hide([(0, 0, 0.45), (0, 0.02, -1.30)], [0.33, 0.08], 30, belly=0.58, rows=2.0),
        bras=D.Hide([(-0.55, -0.05, 0.02), (0, 0, 0), D.ELBOW, D.WRIST, (3.80, 0.08, 0.66)], [0.34, 0.33, 0.20, 0.15, 0.15], 26),
        paume=D.Hide([(-0.30, 0, 0), (0.30, 0, 0)], [0.16, 0.14], 16),
        cuisse=D.Hide([(0, 0.60, -0.30), (0, 0.05, -0.05), (0, -0.40, 0.14), D.KNEE, (0, -1.40, 0.62)], [0.45, 0.46, 0.38, 0.25, 0.22], 34, up=(1, 0, 0)),
        jarret=D.Hide([(0, 0.35, 0.10), (0, 0, 0), (0, -0.60, -0.27), (0, -0.88, -0.24), (0, -1.0, 0.10), (0, -1.05, 0.80)], [0.22, 0.22, 0.15, 0.13, 0.13, 0.12], 20, up=(1, 0, 0)),
    )

    def sheen(t, c, z, amount=1.0, seed=0):
        """Reflets d'aurore pris dans l'écaille, en bandes obliques, et ciel violet sur le dos."""
        n = L.pmap(lambda p: L.fbm(p, 5, 3, seed + 60), t.P)
        band = np.sin(z['b'] * 0.62 + z['turn'] * 2.6 + 5 * n)
        k = L.step(0.35, 0.95, band) * (0.35 + 0.65 * z['lift']) * z['k'] * amount
        c = L.mix(c, L.mix((12, 72, 88), (30, 122, 104), np.clip(0.5 + n + 0.6 * (z['tone'] - 0.5), 0, 1)), k * 0.50)
        return L.mix(c, (74, 60, 140), np.clip(t.U, 0, 1) ** 2 * L.step(0.3, 0.9, z['lift']) * z['k'] * 0.30 * amount)

    def tete_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        lip = L.spline(np.array(LIP), 60)[::-1]
        ly, lx = np.interp(q, lip[::-1, 2], lip[::-1, 1]), np.interp(q, lip[::-1, 2], lip[::-1, 0])
        rim = np.sqrt((np.abs(x) - lx) ** 2 + (y - ly) ** 2)
        eye = np.min([np.linalg.norm(t.P - D.rig([EYE * (s, 1, 1) + GAZE * (s, 1, 1) * 0.05])[0].astype(F), axis=1) for s in (-1, 1)], 0) / S
        soft = np.maximum(L.step(0.115, 0.075, eye), L.step(0.050, 0.024, rim) * (q > 0.14))
        c, h, z = D.scaly(t, skins['tete'], INK, 3, soft=soft, folds=0.6)
        c = sheen(t, c, z, 0.9, 1)
        c = L.mix(c, L.mix((13, 15, 30), (52, 60, 92), np.clip(0.4 + z['noise'] + 0.4 * z['grain'], 0, 1)), soft * 0.75)
        c = c * (1 - 0.60 * L.step(0.19, 0.08, eye))[:, None]                                                    # orbites creusées d'ombre
        c = L.mix(c, (5, 7, 15), L.step(0.104, 0.070, eye) * 0.85)
        c = G.glow_on(c, L.step(0.088, 0.064, eye) * 0.28, (20, 120, 92), 0.6)
        beak = L.step(0.020, -0.012, 1.480 - q + 0.7 * np.clip(y + 0.06, -0.02, 0.3) + 0.03 * z['noise'])                  # proue de corne noire
        fibre = L.pmap(lambda p: L.gnoise(p * np.array([46, 5, 46], F) / S, 8), t.P)
        c = L.mix(c, L.mix((8, 10, 20), (62, 74, 104), np.clip(0.34 + 0.6 * fibre + 0.5 * z['noise'] - 1.0 * (y + 0.12), 0, 1)), beak)
        h = h * (1 - beak)
        gum = (t.N[:, 1] < -0.05) & (np.abs(x) < lx * 0.90) & (y < ly + 0.12) & (q > 0.06)
        ribs = np.sin(q * 80)
        c = np.where(gum[:, None], L.mix((26, 16, 40), (92, 54, 104), np.clip(0.45 + 0.4 * z['noise'] + 0.25 * ribs, 0, 1)), c)
        c = G.glow_on(c, gum * L.step(0.95, 0.30, q) * 0.7, (20, 118, 92), 0.6)
        nose = np.linalg.norm(np.stack([np.abs(x) - 0.112, y - 0.036, q - 1.455], 1), axis=1)
        return L.mix(c, (5, 6, 14), L.step(0.046, 0.020, nose) * L.step(0.9, 0.5, t.O) * 0.8), np.where(gum, 0, h)

    def machoire_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        c, h, z = D.scaly(t, skins['machoire'], INK, 5, folds=0.6)
        c = sheen(t, c, z, 0.8, 2)
        inside = (t.N[:, 1] > 0.15) & (np.abs(x) < 0.176 - 0.100 * np.clip(q, 0, 1.3)) & (q > -0.02) & (q < 1.18)
        tongue = L.mix((44, 26, 66), (112, 70, 128), np.clip(0.5 + z['noise'] + 0.4 * z['grain'], 0, 1))
        c = np.where(inside[:, None], L.mix(tongue, (28, 16, 42), L.step(0.045, 0.090, np.abs(x))), c)
        return G.glow_on(c, inside * L.step(0.75, 0.05, q) * 0.75, (20, 124, 96), 0.6), np.where(inside, 0, h)

    def skin(name, seed, amount=1.0, seams=0.0, sky=()):
        def paint(t):
            c, h, z = D.scaly(t, skins[name], INK, seed, folds=0.45)
            c = sheen(t, c, z, amount * np.where(z['belly'], 0.0, 1.0), seed)
            if skins[name].belly:                                                                              # nacre : reflets froids et roses sur les plaques
                hue = np.sin(z['b'] * 1.1 + 6 * z['noise'] + z['ang'] * 2)
                c = np.where(z['belly'][:, None], c * (1 + 0.10 * np.stack([-hue, hue * 0.4, hue], 1)), c)
                v = z['b'] / skins[name].rows + 0.10 * np.cos(z['ang']) + 0.05 * z['noise']
                e = v - np.floor(v)
                c = G.glow_on(c, z['belly'] * (L.step(0.16, 0.02, e) + L.step(0.94, 1.0, e)) * seams, (20, 130, 100), 0.5)
            if len(sky):                                                                                       # traits des constellations
                d = R.near_lines(t.P, sky, 0.02)
                c = L.mix(c, (108, 196, 180), L.step(0.0030, 0.0014, d) * 0.80)
                c = G.glow_on(c, L.step(0.016, 0.0, d) * 0.22, (20, 96, 96), 0.8)
            return c, h
        return paint

    recipes = {
        'ecaille_tete': tete_, 'ecaille_machoire': machoire_, 'ecaille_corps': skin('corps', 7, 1.0, 0.35, lines), 'ecaille_cou': skin('cou', 9, 1.0, 0.65), 'ecaille_queue': skin('queue', 11, 1.0, 0.3),
        'ecaille_bout': skin('bout', 13, 1.0), 'ecaille_bras': skin('bras', 15, 1.0), 'ecaille_paume': skin('paume', 16, 0.8), 'ecaille_cuisse': skin('cuisse', 17, 1.0), 'ecaille_jarret': skin('jarret', 19, 0.8),
        'lueur_gorge': lambda t: (G.heat(np.clip(0.50 + 0.45 * L.fbm(t.P, 30, 3, 4), 0, 1), LIGHT), 0.0),
    }
    ribbons = [ribbon_tile((GREEN, TEAL), 1), ribbon_tile((TEAL, VIOLET), 2), ribbon_tile((VIOLET, ROSE), 3)]
    barks = [birch(0, 1), birch(1, 4), birch(2)]
    several = lambda tiles, shade: lambda t: t.by_variant(lambda q, k: (tiles[k](q.V, q.S) * F(shade), np.zeros(len(q), F)))
    swatches = {
        'bois': T.Swatch(None, 0.46, 0.14, 0.9, unit=True, variants=3),
        'lueur_ruban': T.Swatch(None, 0.26, 0.09, 0.9, unit=True, variants=3),
        'dent': T.Swatch(D.tooth_tile((60, 66, 84), (186, 198, 208), (232, 242, 244)), 0.05, 0.04, 1.0, unit=True),
        'phalange': T.Swatch(D.bone_tile((14, 19, 38), (44, 60, 104), (120, 158, 176), seed=3), 0.90, 0.10, 0.8, unit=True),
        'lueur_oeil': T.Swatch(D.eye_tile((132, 246, 176), (20, 142, 98), (2, 22, 30), 0.060), 0.05, 0.05, 1.4, unit=True, shade=1.0),
        'lueur_pointe': T.Swatch(lambda u, v: L.mix(L.mix((24, 38, 38), (22, 122, 84), L.step(0.0, 0.50, v)), (110, 236, 168), L.step(0.50, 1.0, v)), 0.10, 0.03, 0.8, unit=True, shade=1.0),
        'lueur_etoile': T.Swatch(lambda u, v: L.mix(L.mix((170, 244, 214), (20, 104, 92), L.step(0.06, 0.40, v)), (7, 13, 26), L.step(0.34, 0.85, v)), 0.04, 0.02, 1.0, unit=True, shade=1.0),
        'lueur_nageoire': T.Swatch(None, 0.34, 0.12, 0.8, unit=True, variants=3),
        'lueur_voile_bras': T.Swatch(aurora(1, 7.0, ((0.40, 0.05, 1.3, 0.24, 0.55), (0.66, 0.06, 1.0, 0.26, 0.80), (0.95, 0.025, 1.7, 0.30, 0.95))), 0.80, 0.62, 0.62, unit=True, shade=1.0),
        'lueur_voile_1': T.Swatch(aurora(2), 0.95, 0.62, 0.55, unit=True, shade=1.0),
        'lueur_voile_2': T.Swatch(aurora(3, 5.0, ((0.46, 0.08, 1.1, 0.28, 0.65), (0.88, 0.05, 1.2, 0.44, 1.0))), 0.95, 0.62, 0.55, unit=True, shade=1.0),
        'lueur_voile_3': T.Swatch(aurora(4, 4.0), 0.88, 0.50, 0.55, unit=True, shade=1.0),
    }
    swatches['bois'].recipe = several(barks, 0.92)
    swatches['lueur_ruban'].recipe = several(ribbons, 1.0)
    one = ((0.93, 0.025, 1.0, 0.52, 0.95),)
    swatches['lueur_nageoire'].recipe = several([aurora(5, 2.4, one), aurora(6, 2.4, one, True, (TEAL, (30, 52, 116), VIOLET, ROSE)), aurora(7, 2.4, one, True, ((74, 44, 150), VIOLET, (84, 22, 92), ROSE))], 1.0)

    def density(ob, p):
        f = {'tete': 2.5, 'machoire': 2.0, 'tronc': 0.95, 'cou': 1.35, 'queue': 1.05, 'bout': 0.9, 'bras_aile': 1.0, 'paume': 1.0, 'cuisse': 1.0, 'jarret': 1.25}.get(ob.name, 0.6)
        if ob.name == 'tete':
            return np.where(p[:, 2] < 0.02, f, f * 0.55)
        return np.full(len(p), f)

    print('peinture', flush=True)
    T.finish(pieces, os.path.join(DEST, 'dragon.png'), os.path.join(DEST, 'dragon.glb'), recipes, swatches, density=density, grow=1 / S, **QUALITY)


if __name__ == '__main__':
    forme.clear()
    main()
