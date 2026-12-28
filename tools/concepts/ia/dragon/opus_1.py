"""Dragon de brume n° 1 d'Opus : le Vieux Roi des glaces.

Une vouivre de mille hivers : écailles d'ardoise blanchies de givre, couronne de cornes dont l'une est
brisée, ailes trouées, harpons cassés dans l'échine et cristaux de glace poussés entre les épines.

python opus_1.py <copie du jeu> <dossier de sortie> [brouillon]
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
import meteore as E
import opus_lib as L
import opus_peinture as T

F = np.float32
S = D.S
STEP = 1.45 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=24)

ICE = ((10, 30, 48), (30, 96, 134), (104, 184, 214), (230, 248, 255))      # glace : fond, corps, vif, cœur
HIDE = dict(dark=(19, 22, 29), mid=(60, 68, 80), light=(150, 160, 168), back=(33, 37, 47), belly=(126, 132, 134), belly_dark=(52, 55, 62), skin=(24, 25, 32))
FROST = (206, 218, 228)
EYE, GAZE = np.array([0.292, 0.128, 0.590]), np.array([0.80, 0.10, 0.58])
LIP = [(0.292, -0.060, 0.22), (0.288, -0.140, 0.40), (0.262, -0.178, 0.58), (0.232, -0.158, 0.80), (0.206, -0.196, 1.00), (0.184, -0.186, 1.18), (0.138, -0.146, 1.38), (0.066, -0.168, 1.530), (0, -0.206, 1.575)]
SPINES = [(1.95 - 0.375 * k) for k in range(13)]                            # épines du dos : f de leur pied


def lip_at(q):
    P = L.spline(np.array(LIP), 60)
    return np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])


def stump(bag, points, radii, sides=11):
    """La corne brisée : un moignon à la cassure en biais, la moelle à nu."""
    P = L.spline(D.rig(points), 9)
    r = L.spread(radii, 9) * S
    T_, N_, B_ = L.frames(P, np.broadcast_to(np.array([0, 1.0, 0]), P.shape))
    a = np.arange(sides) / sides * math.tau
    ring = lambda k, grow, off: P[k] + r[k] * grow * (np.cos(a)[:, None] * N_[k] * 0.9 + np.sin(a)[:, None] * B_[k]) + T_[k] * (np.broadcast_to(off, a.shape) * S)[:, None]
    jag = 0.120 * np.cos(a + 0.7) + np.array([0.070, -0.050, 0.045, -0.060, 0.090, -0.055, 0.020, -0.075, 0.060, -0.030, 0.045])[:sides]
    rows = [ring(k, 1.0, 0.0) for k in range(8)] + [ring(8, 1.0, jag), ring(8, 0.72, jag * 0.8 - 0.012)]
    bag.grid('corne', np.array(rows)[::-1], (T.VARIANT * 3 + np.append(np.linspace(0.0, 0.66, 9), 0.70))[::-1], np.linspace(0, 1, sides + 1), closed=True)
    core = [ring(8, 0.74, jag * 0.8 - 0.016), ring(8, 0.40, jag * 0.5 - 0.050), ring(8, 0.02, -0.070)]
    bag.grid('corne', np.array(core)[::-1], (T.VARIANT * 3 + np.array([0.80, 0.90, 0.99]))[::-1], np.linspace(0, 1, sides + 1), closed=True)


def build_head(bag, glow):
    print('tête', flush=True)
    f, h = D.block((-0.62, 0.62), (-0.46, 0.60), (-0.52, 1.72), 0.0135 * STEP)
    h.ell((0, 0.06, 0.20), (0.345, 0.290, 0.44), 0.06)
    h.ell((0, 0.01, -0.12), (0.330, 0.320, 0.30), 0.08)
    h.path([(0, 0.05, 0.45), (0, 0.01, 0.85), (0, -0.01, 1.22), (0, -0.03, 1.42)], [0.290, 0.228, 0.186, 0.152], 0.07, 26, flat=((0, 1, 0), 0.80))
    h.path([(0, 0.27, 0.52), (0, 0.190, 0.86), (0, 0.165, 1.12), (0, 0.180, 1.36)], [0.070, 0.050, 0.044, 0.050], 0.05, 26)
    h.path([(0.262, 0.205, 0.70), (0.185, 0.130, 0.96), (0.128, 0.118, 1.27)], [0.052, 0.040, 0.034], 0.045, 22, both=True)
    for q, w in ((0.70, 0.052), (0.83, 0.048), (0.96, 0.046), (1.09, 0.044), (1.22, 0.042)):                # écussons du chanfrein
        h.ell((0, 0.235 - 0.10 * (q - 0.70) / 0.52 * 0.8, q), (w, 0.030, 0.060), 0.014, (0.30, 0, 0))
    h.ell((0.100, 0.090, 1.43), (0.062, 0.058, 0.090), 0.035, both=True)                                       # naseaux
    h.path([(0.118, 0.098, 1.500), (0.140, 0.112, 1.450), (0.132, 0.086, 1.395)], [0.016, 0.024, 0.012], 0.012, 14, 'cut', both=True)
    h.path([(0.082, 0.130, 1.500), (0.128, 0.146, 1.450), (0.150, 0.118, 1.385)], [0.012, 0.018, 0.010], 0.016, 14, both=True)
    h.path([(0.268, -0.050, 0.40), (0.246, -0.070, 0.60), (0.206, -0.090, 0.82), (0.170, -0.100, 1.04), (0.130, -0.080, 1.26)], [0.050, 0.066, 0.064, 0.060, 0.056], 0.05, 30, both=True)     # mur de la lèvre
    h.path(LIP, [0.034, 0.046, 0.050, 0.043, 0.045, 0.041, 0.036, 0.040, 0.050], 0.045, 60, both=True)              # babines
    h.path([(0, 0.060, 1.500), (0, -0.040, 1.580), (0, -0.150, 1.600), (0, -0.236, 1.572)], [0.060, 0.066, 0.052, 0.022], 0.035, 16, flat=((1, 0, 0), 1.25))      # proue en bec
    h.path([(0.150, 0.262, 0.86), (0.236, 0.290, 0.70), (0.312, 0.284, 0.48), (0.346, 0.240, 0.22), (0.330, 0.190, 0.0)], [0.040, 0.072, 0.080, 0.064, 0.040], 0.035, 36, both=True)       # arcades
    h.ell((0.306, -0.030, 0.36), (0.110, 0.130, 0.190), 0.05, both=True)                                       # joues, muscle de la mâchoire
    h.ell((0.302, -0.100, 0.10), (0.110, 0.190, 0.190), 0.06, both=True)
    h.path([(0.284, 0.010, 0.640), (0.330, -0.010, 0.500), (0.366, 0.050, 0.300)], [0.026, 0.050, 0.034], 0.035, 22, both=True)    # pommette
    for s in (-1, 1):
        h.ell(EYE * (s, 1, 1) + (s * 0.030, 0.0, 0.010), (0.088, 0.066, 0.100), 0.05, None, 'cut')
        D.eye_socket(f, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.066, slant=0.30, tall=0.58, lid=0.020, hood=0.10)
    h.ell((0, -0.268, 0.84), (0.160, 0.150, 0.80), 0.020, None, 'cut')                                        # palais
    # gerçures, rictus au-dessus des babines, sillons autour de l'œil
    for k in range(6):
        q = 1.30 - 0.105 * k
        h.stroke([(0.120 + 0.012 * k, 0.075, q + 0.045), (0.165 + 0.012 * k, 0.010 - 0.008 * k, q), (0.190 + 0.012 * k, -0.075 - 0.006 * k, q + 0.012)], 0.020, 0.0150, 0.006, both=True)
    h.stroke([(0.190, 0.150, 0.800), (0.262, 0.060, 0.700), (0.300, 0.030, 0.560), (0.330, 0.050, 0.440)], 0.022, 0.016, 0.006, both=True)
    h.stroke([(0.230, 0.050, 0.800), (0.284, -0.040, 0.620), (0.330, -0.080, 0.440)], 0.022, 0.014, 0.005, both=True)
    h.stroke([(0.340, -0.020, 0.200), (0.372, -0.120, 0.120), (0.350, -0.230, 0.080)], 0.024, 0.016, 0.005, both=True)
    scars = [f.line(D.rig([(-0.075, 0.235, 0.98 - 0.075 * k), (-0.165, 0.130, 0.92 - 0.075 * k), (-0.225, 0.005, 0.84 - 0.075 * k), (-0.235, -0.100, 0.76 - 0.075 * k)]), 26) for k in range(3)]    # trois coups de griffe
    for q in scars:
        f.stroke(q, 0.0042, 0.0050, 0.0014, 0.5, 0, 0.002)
    # cornes
    crown = [(0.205, 0.255, 0.06), (0.300, 0.500, -0.22), (0.420, 0.690, -0.66), (0.480, 0.730, -1.14), (0.440, 0.660, -1.58), (0.380, 0.640, -1.84)]
    D.horn(bag, [(-x, y, q) for x, y, q in crown], [0.132, 0.124, 0.104, 0.080, 0.050, 0.004], 0, 9, 16, 0.86, (0, 1, 0))
    stump(bag, crown[:3], (0.132, 0.126, 0.108))
    for s in (-1, 1):
        m = np.array([s, 1, 1])
        horns = (
            ([(0.300, 0.130, -0.02), (0.470, 0.170, -0.30), (0.600, 0.060, -0.64), (0.620, -0.110, -0.90), (0.560, -0.230, -1.06)], [0.092, 0.084, 0.064, 0.036, 0.004], 1, 8, 12),
            ([(0.330, -0.060, 0.00), (0.500, -0.110, -0.20), (0.600, -0.230, -0.44)], [0.068, 0.054, 0.004], 2, 6, 8),
            ([(0.320, -0.200, 0.06), (0.440, -0.310, -0.08), (0.500, -0.430, -0.26)], [0.052, 0.040, 0.004], 2, 6, 7),
            ([(0.250, 0.330, 0.64), (0.290, 0.430, 0.52), (0.310, 0.490, 0.38)], [0.044, 0.032, 0.003], 2, 6, 6),
            ([(0.316, 0.320, 0.46), (0.370, 0.440, 0.32), (0.400, 0.510, 0.14)], [0.052, 0.040, 0.003], 2, 6, 6),
            ([(0.338, 0.268, 0.24), (0.430, 0.380, 0.06), (0.480, 0.440, -0.14)], [0.056, 0.042, 0.003], 2, 6, 6),
            ([(0.352, 0.060, 0.34), (0.420, 0.090, 0.24), (0.460, 0.095, 0.12)], [0.036, 0.026, 0.003], 2, 5, 5),
            ([(0.120, 0.300, -0.02), (0.150, 0.460, -0.26), (0.165, 0.500, -0.52)], [0.062, 0.046, 0.003], 2, 6, 7),
        )
        for pts, r, kind, sides, n in horns:
            D.horn(bag, [np.array(q) * m for q in pts], r, kind, sides, n)
    D.horn(bag, [(0, 0.200, 1.36), (0, 0.330, 1.34), (0, 0.420, 1.24)], [0.056, 0.040, 0.003], 2, 6, 7, 0.8, (0, 0, 1))
    D.horn(bag, [(0, 0.300, 0.36), (0, 0.440, 0.22), (0, 0.520, 0.02)], [0.060, 0.044, 0.003], 2, 6, 7, 0.6, (1, 0, 0))
    # crocs du haut
    for q, ln, r in ((0.40, 0.085, 0.024), (0.45, 0.110, 0.028), (0.50, 0.090, 0.026), (0.55, 0.150, 0.034), (0.60, 0.215, 0.044), (0.655, 0.120, 0.030), (0.70, 0.085, 0.026), (0.745, 0.110, 0.028), (0.79, 0.190, 0.040), (0.84, 0.120, 0.030), (0.885, 0.095, 0.026), (0.935, 0.120, 0.028), (0.98, 0.085, 0.024)):
        x, y, z = lip_at(q)
        for s in (-1, 1):
            D.tooth(bag, (s * x * 0.93, y - 0.012, z), (s * (x * 0.97 + 0.008), y - 0.030 - ln, z - 0.02), r)
    for s in (-1, 1):
        D.eyeball(glow, EYE * (s, 1, 1), GAZE * (s, 1, 1), 0.066)
    gorge = L.Field(L.ticks(-0.20 * S, 0.20 * S, 0.02 * S), L.ticks(-0.34 * S, 0.02 * S, 0.02 * S), L.ticks(-0.50 * S, 0.10 * S, 0.02 * S))
    gorge.ell(D.rig([(0, -0.150, 0.20)])[0], np.array([0.130, 0.090, 0.24]) * S, 0.002)
    head = f.object('tete', 'ecaille_tete', 6200, lambda p: np.where(p[:, 2] < -0.20 * S, 0.7, 1.4))
    return [head, gorge.object('gorge', 'lueur_gorge', 160)], dict(h=h, scars=scars)


def build_jaw(bag):
    """Mâchoire, dans le repère de sa charnière."""
    print('mâchoire', flush=True)
    f, h = D.block((-0.42, 0.42), (-0.34, 0.34), (-0.30, 1.50), 0.0130 * STEP)
    ram = [(0.270, 0.030, -0.04), (0.250, -0.050, 0.26), (0.205, -0.060, 0.62), (0.165, -0.045, 0.92), (0.112, -0.030, 1.18), (0, -0.030, 1.300)]
    h.path(ram, [0.088, 0.088, 0.076, 0.068, 0.062, 0.062], 0.04, 40, both=True)
    h.ell((0, -0.092, 0.52), (0.200, 0.062, 0.66), 0.05)
    h.ell((0, -0.080, 1.16), (0.120, 0.074, 0.150), 0.04)
    h.ell((0.268, 0.080, 0.02), (0.074, 0.170, 0.160), 0.05, both=True)
    h.path([(0, -0.130, 0.10), (0, -0.150, 0.55), (0, -0.135, 1.05)], [0.050, 0.046, 0.036], 0.05, 20)
    h.ell((0, 0.060, 0.60), (0.150, 0.094, 0.62), 0.020, None, 'cut')
    h.path([(0, -0.030, 0.02), (0, 0.006, 0.36), (0, -0.006, 0.72), (0, 0.010, 0.98)], [0.095, 0.092, 0.074, 0.030], 0.02, 26, flat=((0, 1, 0), 0.42))      # langue
    h.stroke([(0, 0.05, 0.12), (0, 0.05, 0.50), (0, 0.04, 0.88)], 0.018, 0.016)
    for k in range(5):
        h.stroke([(0.235 - 0.022 * k, 0.010, 0.30 + 0.17 * k), (0.270 - 0.022 * k, -0.070, 0.28 + 0.17 * k), (0.200 - 0.018 * k, -0.140, 0.24 + 0.17 * k)], 0.018, 0.011, 0.004, both=True)
    P = L.spline(np.array(ram), 60)
    at = lambda q: np.array([np.interp(q, np.linspace(0, 1, 60), P[:, k]) for k in range(3)])
    for q, ln, r in ((0.32, 0.080, 0.022), (0.38, 0.095, 0.024), (0.44, 0.115, 0.027), (0.50, 0.090, 0.024), (0.555, 0.105, 0.026), (0.61, 0.125, 0.028), (0.665, 0.090, 0.024), (0.72, 0.100, 0.025), (0.785, 0.175, 0.038), (0.84, 0.095, 0.024), (0.90, 0.080, 0.022), (0.96, 0.080, 0.022)):
        x, y, z = at(q)
        for s in (-1, 1):
            D.tooth(bag, (s * x * 0.90, y + 0.040, z), (s * x * 0.94, y + 0.070 + ln, z - 0.015), r, -0.10)
    for s in (-1, 1):
        for x, y, q, ln in ((0.262, -0.090, 0.20, 0.24), (0.230, -0.110, 0.44, 0.20), (0.190, -0.110, 0.68, 0.17), (0.145, -0.095, 0.92, 0.14)):         # épines de la mâchoire
            D.horn(bag, [(s * x, y, q), (s * (x + 0.055), y - ln * 0.55, q - ln * 0.45), (s * (x + 0.060), y - ln, q - ln * 1.05)], [0.036, 0.026, 0.003], 2, 5, 6)
    g = random.Random(5)
    rows = []
    for q0, ln, many, wide in ((1.18, 0.38, 4, 0.05), (1.06, 0.54, 5, 0.07), (0.92, 0.64, 6, 0.09), (0.76, 0.60, 6, 0.10), (0.58, 0.48, 5, 0.10)):          # barbe de piquants givrés
        for k in range(many):
            t = (k + g.uniform(-0.25, 0.25)) / (many - 1) * 2 - 1
            rows.append(((t * wide, -0.095 + 0.03 * t * t, q0 + g.uniform(-0.04, 0.04)), (t * 0.34, -1.0, -0.62 - 0.25 * abs(t)), ln * g.uniform(0.70, 1.10) * (1 - 0.35 * t * t), 0.0185))
    D.quills(bag, 'barbe', rows, g, sag=-0.10)
    return [f.object('machoire', 'ecaille_machoire', 2300)]


def shards(bag, f, spots, g, size=1.0):
    """Glace poussée entre les écailles : grappes de cristaux posées sur la peau."""
    for x, y, q, ln, lean in spots:
        p = f.settle(D.rig([(x, y, q)]), 0.0, 14)[0].astype(float)
        n = f.normal(p[None], 0.02)[0].astype(float)
        for k in range(5):
            a = math.tau * k / 5 + g.uniform(-0.4, 0.4)
            side = np.array([math.cos(a), 0.0, math.sin(a)]) * (0.0 if k == 0 else 1.0)
            way = L.unit(n + side * 0.55 + np.array([0, 0.25, lean]))
            l_ = ln * S * (1.0 if k == 0 else g.uniform(0.45, 0.75)) * size
            E.crystal(bag, 'lueur_cristal', p + side * ln * S * 0.16 - way * l_ * 0.15, way, l_, l_ * g.uniform(0.15, 0.21), g)


def harpoon(bag, p, d, ln, g):
    """Harpon cassé : douille de fer dans la plaie, ligature de corde, hampe éclatée."""
    side = L.unit(np.cross(d, (0.2, 0.1, 1.0)))
    other = np.cross(d, side)
    bend = side * 0.03
    L.tube(bag, 'hampe', D.rig([p + d * 0.10, p + d * ln * 0.55 + bend, p + d * ln]), np.array([0.043, 0.041, 0.038]) * S, 7, 6, unit=True)
    L.tube(bag, 'metal_fer', D.rig([p - d * 0.10, p + d * 0.06, p + d * 0.22, p + d * 0.24]), np.array([0.074, 0.066, 0.056, 0.044]) * S, 7, caps=True, unit=True)
    turns = np.linspace(0, 1, 34)
    coil = [p + d * (0.26 + 0.13 * t) + bend * t * 0.5 + (side * math.cos(t * 5 * math.tau) + other * math.sin(t * 5 * math.tau)) * 0.050 for t in turns]
    L.tube(bag, 'corde', D.rig(coil), np.full(len(coil), 0.0135 * S), 4, unit=True)
    for e in range(4):                                                                            # bout éclaté
        a = e * 1.7
        off = (side * math.cos(a) + other * math.sin(a)) * 0.020
        D.horn(bag, [p + d * (ln - 0.05) + off, p + d * (ln + g.uniform(0.05, 0.20)) + off * 1.5], [0.021, 0.002], 0, 4, 2, mat='hampe')


def build_body(bag, g):
    print('tronc', flush=True)
    f, h = D.trunk(0.0235 * STEP, ribs=0.75)
    crest = [(q, D.crest(f, 0.0, q)) for q in SPINES]
    flank = []
    for s in (-1, 1):                                                                             # un rang d'écussons cornus par flanc, puis un rang bas à l'épaule
        for k in range(10):
            q = 1.50 - 0.42 * k
            x = s * (0.40 - 0.016 * k)
            flank.append((np.array([x, D.crest(f, x, q), q]), 0.30 - 0.010 * k))
    normals = f.normal(D.rig([p for p, _ in flank]), 0.02) * np.array([1, 1, -1])
    for q, y in crest:
        h.path([(0, y - 0.05, q + 0.16), (0, y + 0.05, q), (0, y - 0.05, q - 0.18)], [0.06, 0.085, 0.05], 0.05, 10)
    for (p, ln), n in zip(flank, normals):
        h.path([p - n * 0.04 + (0, 0, 0.12), p + n * 0.02, p - n * 0.03 + (0, 0, -0.16)], [0.05, 0.075, 0.04], 0.05, 10)
    for k, (q, y) in enumerate(crest):
        ln = (0.40, 0.56, 0.70, 0.78, 0.74, 0.80, 0.70, 0.72, 0.60, 0.58, 0.50, 0.46, 0.42)[k] * 0.86
        if k in (4, 8):                                                                           # deux épines cassées
            D.horn(bag, [(0, y - 0.04, q), (0, y + ln * 0.42, q - 0.05), (0, y + ln * 0.62, q - 0.12)], [0.150, 0.112, 0.070], 1, 7, 5, 0.34, (0, 0, 1))
            D.horn(bag, [(0, y + ln * 0.55, q - 0.05), (0, y + ln * 0.78, q - 0.10)], [0.050, 0.004], 1, 5, 2, 0.5, (0, 0, 1))
            continue
        D.horn(bag, [(0, y - 0.04, q), (0, y + ln * 0.40, q - 0.05), (0, y + ln * 0.80, q - 0.22), (0, y + ln * 1.0, q - 0.50)], [0.160, 0.124, 0.070, 0.004], 1, 7, 8, 0.30, (0, 0, 1))
    for (p, ln), n in zip(flank, normals):
        D.horn(bag, [p, p + n * 0.10 + (0, 0, -ln * 0.42), p + n * 0.13 + (0, 0, -ln)], [0.074, 0.050, 0.003], 2, 5, 5, 0.62, tuple(n))
    for s in (-1, 1):
        for pts, r in (([(0.84, 2.96, 1.05), (0.98, 3.22, 0.92), (1.02, 3.42, 0.68)], [0.085, 0.060, 0.004]), ([(0.66, 3.08, 0.70), (0.76, 3.34, 0.52), (0.78, 3.50, 0.26)], [0.080, 0.058, 0.004]), ([(0.92, 2.72, 1.22), (1.12, 2.86, 1.20), (1.24, 2.96, 1.06)], [0.070, 0.048, 0.004])):
            D.horn(bag, [np.array(p) * (s, 1, 1) for p in pts], r, 1, 6, 7)
    shards(bag, f, [(0.16, 3.05, 1.40, 0.52, 0.3), (-0.22, 3.00, 0.62, 0.62, 0.3), (0.20, 2.85, -0.10, 0.50, 0.4), (-0.18, 2.70, -0.85, 0.46, 0.4), (0.26, 2.95, 0.30, 0.36, 0.2), (-0.30, 2.60, -1.30, 0.34, 0.4), (0.14, 2.52, -1.62, 0.36, 0.5)], g)
    for x, q, lean, ln in ((-0.46, 0.18, (-0.42, 1.0, -0.42), 1.30), (0.34, -0.55, (0.30, 1.0, -0.62), 0.98), (-0.34, -1.05, (-0.30, 1.0, -0.10), 0.70)):
        harpoon(bag, np.array([x, D.crest(f, x, q), q]), L.unit(np.array(lean)), ln, g)
    trunk = f.object('tronc', 'ecaille_corps', 4700)
    L.cull(trunk, lambda p: (p[:, 2] < -2.40 * S) | (p[:, 2] > 2.80 * S))
    return [trunk]


def build_neck(bag):
    f, h = D.segment(0.0165 * STEP, D.NECK, D.NECK_R)
    for q in (0.22, 0.72):
        D.horn(bag, [(0, 0.36, q), (0, 0.62, q - 0.06), (0, 0.80, q - 0.22), (0, 0.84, q - 0.36)], [0.115, 0.088, 0.046, 0.004], 1, 7, 8, 0.38, (0, 0, 1))
        for s in (-1, 1):
            D.horn(bag, [(s * 0.34, 0.24, q + 0.10), (s * 0.46, 0.33, q - 0.04), (s * 0.50, 0.37, q - 0.20)], [0.062, 0.044, 0.003], 2, 5, 6, 0.7, (s, 1, 0))
            D.horn(bag, [(s * 0.42, 0.02, q - 0.06), (s * 0.52, 0.03, q - 0.18), (s * 0.55, 0.03, q - 0.32)], [0.050, 0.034, 0.003], 2, 5, 5, 0.7, (s, 1, 0))
    return [f.object('cou', 'ecaille_cou', 1900)]


def build_tail(bag):
    f, h = D.segment(0.0170 * STEP, D.TAIL, D.TAIL_R, way=-1, swell=0.0)
    for q in (-0.26, -0.80):
        D.horn(bag, [(0, 0.32, q), (0, 0.56, q - 0.08), (0, 0.70, q - 0.26), (0, 0.72, q - 0.40)], [0.105, 0.080, 0.042, 0.004], 1, 7, 7, 0.38, (0, 0, 1))
        for s in (-1, 1):
            D.horn(bag, [(s * 0.32, 0.20, q + 0.06), (s * 0.42, 0.27, q - 0.08), (s * 0.45, 0.30, q - 0.24)], [0.054, 0.038, 0.003], 2, 5, 5, 0.7, (s, 1, 0))
    return [f.object('queue', 'ecaille_queue', 1500)]


def build_tip(bag, g):
    f, h = D.block((-0.42, 0.42), (-0.40, 0.42), (-1.30, 0.42), 0.0170 * STEP)
    h.path([(0, 0, 0), (0, 0, -0.45), (0, 0.02, -0.95), (0, 0.03, -1.15)], [0.353, 0.26, 0.15, 0.10], 0.03, 20)
    for k in range(4):
        for s in (-1, 1):
            q, ln = -0.34 - 0.20 * k, 0.74 - 0.10 * k
            D.horn(bag, [(s * (0.20 - 0.03 * k), 0.02, q), (s * (0.20 + ln * 0.55), 0.10, q - 0.16), (s * (0.20 + ln * 0.92), 0.14, q - 0.46)], [0.100 - 0.012 * k, 0.076 - 0.010 * k, 0.004], 1, 7, 7, 0.45, (0, 1, 0))
    D.horn(bag, [(0, 0.03, -1.05), (0, 0.10, -1.45), (0, 0.16, -1.95)], [0.115, 0.076, 0.004], 0, 7, 9, 0.6, (0, 1, 0))
    for q in (-0.30, -0.66):
        D.horn(bag, [(0, 0.20, q), (0, 0.44, q - 0.12), (0, 0.52, q - 0.36)], [0.090, 0.062, 0.004], 1, 7, 6, 0.4, (0, 0, 1))
    shards(bag, f, [(0.02, 0.2, -0.95, 0.34, 0.5), (0.02, -0.2, -0.90, 0.28, 0.5)], g)
    return [f.object('bout', 'ecaille_bout', 1000)]


def build_wing():
    """Aile droite : bras et main ; l'autre est son miroir."""
    print('ailes', flush=True)
    f, h = D.arm(0.0205 * STEP)
    bras, main = L.Kitbag(), L.Kitbag()
    tip = np.array(D.WRIST) + np.array(D.FINGERS[3])
    D.sail(bras, 'voile_bras', [(0, 0, 0), (0.8, 0.14, -0.14), D.ELBOW, (2.4, 0.20, 0.05), D.WRIST], [D.FLANK[0], D.FLANK[1], tip], 18, 10, 0.02, 0.24, 0.17, D.notches(18, {11: 0.10, 13: 0.05, 15: 0.13}), 0.5, 0.05, 4.0, slits=[(4, 6, 12, 0.045), (7, 10, 15, 0.035)], seed=3)
    D.horn(bras, [D.ELBOW, (1.68, 0.34, -0.66), (1.80, 0.36, -1.02)], [0.115, 0.075, 0.004], 1, 7, 7)
    for x, y, q, ln in ((0.55, 0.32, 0.02, 0.24), (1.02, 0.36, -0.06, 0.22), (2.02, 0.38, 0.0, 0.20), (2.52, 0.32, 0.18, 0.17)):
        D.horn(bras, [(x, y - 0.04, q), (x + 0.08, y + ln * 0.5, q - 0.06), (x + 0.20, y + ln * 0.8, q - 0.14)], [0.056, 0.040, 0.003], 2, 5, 5)
    fingers = [[(0, 0, 0), tuple(np.array(p) * 0.36 + (0, 0.10, 0)), tuple(np.array(p) * 0.70 + (0, 0.09, 0)), p] for p in D.FINGERS]
    for k, (line, p) in enumerate(zip(fingers, D.FINGERS)):
        r = np.interp(np.linspace(0, 1, 15), (0, 0.10, 0.30, 0.36, 0.42, 0.62, 0.68, 0.74, 1.0), np.array([0.120, 0.085, 0.066, 0.092, 0.062, 0.046, 0.066, 0.042, 0.018]) * (1.0 if k == 0 else 0.86))
        L.tube(main, 'phalange', D.rig(L.spline(np.array(line), 15)), r * S, 7, unit=True)
        d = L.unit(np.array(p) - np.array(line[2]))
        D.horn(main, [np.array(p) - d * 0.05, np.array(p) + d * 0.16 + (0, 0.02, 0), np.array(p) + d * 0.32 + (0, -0.05, 0)], [0.036, 0.026, 0.003], 2, 5, 5)
    rips = (({2: 0.05, 5: 0.12, 7: 0.04}, [(3, 5, 10, 0.040), (6, 8, 12, 0.030)]),
            ({3: 0.10, 6: 0.05, 8: 0.09}, [(2, 7, 12, 0.036), (5, 4, 9, 0.050), (7, 9, 15, 0.060)]),
            ({2: 0.09, 4: 0.03, 6: 0.14}, [(3, 8, 15, 0.075), (6, 5, 10, 0.040)]))
    for k, (cuts, slits) in enumerate(rips):
        D.sail(main, 'voile_%d' % (k + 1), fingers[k], fingers[k + 1], 15, 9, 0.02, 0.20, 0.20, D.notches(9, cuts), None, 0.05, 3.0, slits=slits, seed=k)
    D.horn(main, [(0.02, 0.0, 0.05), (0.06, 0.03, 0.40), (0.10, -0.03, 0.66), (0.12, -0.14, 0.82)], [0.115, 0.095, 0.058, 0.004], 2, 7, 9)              # griffe du pouce : il marche dessus
    D.horn(main, [(-0.06, 0.04, 0.02), (-0.14, 0.20, 0.10), (-0.18, 0.30, 0.02)], [0.060, 0.042, 0.003], 2, 5, 5)
    palm, h = D.block((-0.26, 0.26), (-0.24, 0.24), (-0.26, 0.26), 0.0170 * STEP)
    h.ell((0, 0, 0), (0.175, 0.150, 0.175), 0.03)
    for p in D.FINGERS:
        d = L.unit(np.array(p))
        h.path([(0, 0, 0), d * 0.20 + (0, 0.02, 0)], [0.120, 0.080], 0.05, 6)
    arm_ = [f.object('bras_aile', 'ecaille_bras', 1300)] + bras.objects('aile', 60, fix=False)
    hand = [palm.object('paume', 'ecaille_paume', 260)] + main.objects('main', 60, fix=False)
    return arm_, hand


def build_legs():
    print('pattes', flush=True)
    a, h = D.thigh(0.0180 * STEP)
    bag = L.Kitbag()
    for y, q in ((-0.62, 0.62), (-0.86, 0.72)):
        D.horn(bag, [(0, y, q - 0.10), (0, y + 0.04, q + 0.06), (0, y + 0.14, q + 0.16)], [0.060, 0.042, 0.003], 2, 5, 5)
    thigh = [a.object('cuisse', 'ecaille_cuisse', 1100)] + bag.objects('cuisse', 60)
    b, h = D.shin(0.0150 * STEP)
    bag = L.Kitbag()
    D.foot_claws(bag)
    D.horn(bag, [(0, -0.48, -0.36), (0, -0.40, -0.62), (0, -0.28, -0.82)], [0.080, 0.056, 0.004], 1, 6, 7)
    return thigh, [b.object('jarret', 'ecaille_jarret', 1900)] + bag.objects('jarret', 60)


# =============================================================================
# Peinture
# =============================================================================

def frost(t, c, z, amount=1.0, seed=0):
    """Givre : pris sur ce qui regarde le ciel, écaille par écaille, plus épais sur leur pointe."""
    n = L.pmap(lambda p: L.fbm(p, 9, 4, seed + 41), t.P)
    g = L.pmap(lambda p: L.fbm(p, 95, 2, seed + 42), t.P)
    field = t.U + 0.62 * n + 0.30 * (z['tone'] - 0.5) * z['k'] + 0.26 * (z['lift'] - 0.45) * z['k'] + 0.16 * g
    k = L.step(0.66, 0.96, field) * amount
    c = L.mix(c, L.mix((118, 142, 164), FROST, np.clip(0.52 + 0.75 * g + 0.45 * n, 0, 1)), k * 0.88)
    dust = L.step(0.22, 0.70, field) * L.step(0.10, 0.62, g + 0.25 * n) * amount                               # poudre fine sur les pentes
    return L.mix(c, FROST, dust * 0.34), k


def stump_tile(u, v):
    """Corne brisée : l'écorce de la corne (v < 0,72), puis la moelle poreuse et givrée."""
    q, v = np.asarray(u) * math.tau, np.asarray(v)
    p = np.stack([np.cos(q) * 5, np.sin(q) * 5, v * 24], 1).astype(F)
    n, g = L.fbm(p, 1.0, 4, 12), L.fbm(p, 6.0, 2, 13)
    bark = D.horn_tile((58, 52, 48), (150, 138, 120), (92, 78, 64), 19, 6, 0.6, 1.8)(u, np.minimum(v, 0.72)) * (1 - 0.35 * L.step(0.10, 0.45, n))[:, None]
    core = L.mix(L.mix((34, 24, 22), (128, 98, 76), np.clip(0.5 + 0.9 * n + 0.5 * g, 0, 1)), (196, 210, 220), L.step(0.30, 0.55, g + 0.4 * n) * 0.8)
    return np.where((v > 0.74)[:, None], core * (1 - 0.6 * L.step(0.82, 1.0, v))[:, None], bark)


def iron(u, v):
    """Fer de harpon, rouillé et piqué."""
    q = np.asarray(u) * math.tau
    p = np.stack([np.cos(q) * 1.4, np.sin(q) * 1.4, np.asarray(v) * 5], 1).astype(F)
    n, g = L.fbm(p, 1.0, 4, 3), L.fbm(p, 9.0, 2, 4)
    return L.mix(L.mix((48, 50, 54), (112, 114, 116), np.clip(0.4 + 0.7 * n + 0.4 * g, 0, 1)), (104, 58, 30), L.step(0.02, 0.40, n + 0.4 * g) * 0.75)


def main():
    g = random.Random(7)
    bags = {k: L.Kitbag() for k in ('tete', 'machoire', 'corps', 'cou', 'queue', 'bout')}
    glow = L.Kitbag()
    tete, info = build_head(bags['tete'], glow)
    machoire = build_jaw(bags['machoire'])
    corps = build_body(bags['corps'], g)
    print('cou et queue', flush=True)
    cou, queue, bout = build_neck(bags['cou']), build_tail(bags['queue']), build_tip(bags['bout'], g)
    bras, main_ = build_wing()
    cuisse, jarret = build_legs()
    tete += glow.objects('yeux', 70, fix=False)
    groups = dict(tete=tete, machoire=machoire, corps=corps, cou=cou, queue=queue, queue_bout=bout, cuisse=cuisse, jarret=jarret)
    for name, bag in bags.items():
        groups['queue_bout' if name == 'bout' else name] += bag.objects(name, 50, fix=False)
    groups['aile_d'], groups['main_d'] = bras, main_
    for side, obs in (('aile_g', bras), ('main_g', main_)):
        groups[side] = [D.mirrored(ob, side + '_' + ob.name, shared=not ob.material_slots[0].material.name.startswith('ecaille')) for ob in obs]
    pieces = {'dragon_' + k: groups[k] for k in ('corps', 'cou', 'queue', 'queue_bout', 'tete', 'machoire', 'aile_d', 'aile_g', 'main_d', 'main_g', 'cuisse', 'jarret')}

    skins = dict(
        tete=D.Hide([(0, -0.02, 1.70), (0, 0.0, 1.25), (0, 0.03, 0.75), (0, 0.06, 0.20), (0, 0.04, -0.55)], [0.150, 0.190, 0.270, 0.360, 0.360], 34, back=0.20),
        machoire=D.Hide([(0, -0.04, 1.45), (0, -0.05, 0.80), (0, -0.04, 0.0), (0, 0.0, -0.35)], [0.120, 0.200, 0.280, 0.300], 28, belly=0.42, rows=2.0),
        corps=D.Hide([(0, 2.72, 2.75), (0, 2.68, 2.10), (0, 2.30, 1.0), (0, 2.22, 0.0), (0, 2.14, -1.2), (0, 2.04, -2.3), (0, 2.02, -3.15)], [0.46, 0.50, 0.86, 0.76, 0.64, 0.46, 0.42], 46, back=0.15, belly=0.60, rows=2.6),
        cou=D.Hide([(0, 0, 1.5), (0, 0, -0.5)], [0.41, 0.47], 36, belly=0.72, rows=3.0, fit=(0.5, 1.5, 12)),
        queue=D.Hide([(0, 0, 0.5), (0, 0, -1.6)], [0.44, 0.33], 32, belly=0.62, rows=2.0, fit=(0.5, 1.6, 14)),
        bout=D.Hide([(0, 0, 0.45), (0, 0.02, -1.25)], [0.36, 0.10], 26, belly=0.62, rows=2.0),
        bras=D.Hide([(-0.55, -0.05, 0.02), (0, 0, 0), D.ELBOW, D.WRIST, (3.80, 0.08, 0.66)], [0.34, 0.33, 0.20, 0.15, 0.15], 22),
        paume=D.Hide([(-0.30, 0, 0), (0.30, 0, 0)], [0.17, 0.15], 16),
        cuisse=D.Hide([(0, 0.60, -0.30), (0, 0.05, -0.05), (0, -0.40, 0.14), D.KNEE, (0, -1.40, 0.62)], [0.45, 0.46, 0.38, 0.25, 0.22], 28, up=(1, 0, 0)),
        jarret=D.Hide([(0, 0.35, 0.10), (0, 0, 0), (0, -0.60, -0.27), (0, -0.88, -0.24), (0, -1.0, 0.10), (0, -1.05, 0.80)], [0.22, 0.22, 0.15, 0.13, 0.13, 0.12], 18, up=(1, 0, 0)),
    )

    def tete_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        lip = L.spline(np.array(LIP), 60)[::-1]
        ly, lx = np.interp(q, lip[::-1, 2], lip[::-1, 1]), np.interp(q, lip[::-1, 2], lip[::-1, 0])
        rim = np.sqrt((np.abs(x) - lx) ** 2 + (y - ly) ** 2)
        eye = np.min([np.linalg.norm(t.P - D.rig([EYE * (s, 1, 1) + GAZE * (s, 1, 1) * 0.05])[0].astype(F), axis=1) for s in (-1, 1)], 0) / S
        soft = np.maximum.reduce([L.step(0.115, 0.070, eye), L.step(0.060, 0.030, rim) * (q > 0.20)])
        c, h, z = D.scaly(t, skins['tete'], HIDE, 3, soft=soft)
        c = L.mix(c, L.mix((26, 26, 33), (74, 72, 80), np.clip(0.4 + z['noise'] + 0.4 * z['grain'], 0, 1)), soft * 0.75)
        c, k = frost(t, c, z, 0.95 - 0.7 * L.step(0.9, 1.3, q), 1)
        for line in info['scars']:                                                                            # cicatrices : fond sombre, bords soulevés, effilées
            d, along = L.seg_dist(t.P, line)
            w = np.sin(math.pi * np.clip(along / L.arc_length(line)[-1], 0.02, 0.98)) ** 0.6
            edge = L.step(0.0075, 0.0058, d / np.maximum(w, 0.05)) * L.step(0.0028, 0.0040, d / np.maximum(w, 0.05))
            c = L.mix(c, L.mix((92, 84, 90), (158, 150, 152), np.clip(0.5 + z['grain'], 0, 1)), edge * 0.80)
            c = L.mix(c, (44, 22, 28), L.step(0.0036, 0.0022, d / np.maximum(w, 0.05)) * 0.92)
        c = L.mix(c, (10, 13, 20), L.step(0.100, 0.066, eye) * 0.85)                                              # paupières noires, lueur au ras de l'œil
        c = G.glow_on(c, L.step(0.082, 0.060, eye) * 0.26, (24, 104, 150), 0.6)
        beak = L.step(0.020, -0.012, 1.490 - q + 0.9 * np.clip(y + 0.09, -0.02, 0.3) + 0.03 * z['noise'])             # proue de corne
        fibre = L.pmap(lambda p: L.gnoise(p * np.array([46, 5, 46], F) / S, 8), t.P)
        c = L.mix(c, L.mix((18, 19, 24), (84, 86, 92), np.clip(0.36 + 0.5 * fibre + 0.4 * z['noise'] - 1.2 * (y + 0.10), 0, 1)), beak)
        h = h * (1 - beak)
        gum = (t.N[:, 1] < -0.05) & (np.abs(x) < lx * 0.90) & (y < ly + 0.12) & (q > 0.10)
        ribs = np.sin(q * 75)
        c = np.where(gum[:, None], L.mix((44, 16, 26), (124, 56, 62), np.clip(0.45 + 0.4 * z['noise'] + 0.25 * ribs, 0, 1)), c)
        c = G.glow_on(c, gum * L.step(0.95, 0.30, q) * 0.7, (36, 120, 160), 0.6)
        nose = np.linalg.norm(np.stack([np.abs(x) - 0.135, y - 0.100, q - 1.45], 1), axis=1)
        return L.mix(c, (12, 11, 16), L.step(0.050, 0.020, nose) * L.step(0.9, 0.5, t.O) * 0.8), np.where(gum, 0, h)

    def machoire_(t):
        x, y, q = t.P[:, 0] / S, t.P[:, 1] / S, -t.P[:, 2] / S
        c, h, z = D.scaly(t, skins['machoire'], HIDE, 5)
        inside = (t.N[:, 1] > 0.15) & (np.abs(x) < 0.200 - 0.110 * np.clip(q, 0, 1.3)) & (q > -0.02) & (q < 1.17)
        n = z['noise']
        tongue = L.mix((92, 38, 46), (150, 74, 78), np.clip(0.5 + n + 0.4 * z['grain'], 0, 1))
        c = np.where(inside[:, None], L.mix(tongue, (50, 18, 28), L.step(0.055, 0.110, np.abs(x)))[:], c)
        return G.glow_on(c, inside * L.step(0.75, 0.05, q) * 0.75, (40, 128, 168), 0.6), np.where(inside, 0, h)

    def skin(name, seed, icy=1.0, seams=0.0):
        def paint(t):
            c, h, z = D.scaly(t, skins[name], HIDE, seed)
            c, k = frost(t, c, z, icy, seed)
            if seams:                                                                                          # froid qui passe entre les plaques du ventre
                v = z['b'] / skins[name].rows + 0.10 * np.cos(z['ang']) + 0.05 * z['noise']
                e = v - np.floor(v)
                c = G.glow_on(c, z['belly'] * (L.step(0.16, 0.02, e) + L.step(0.94, 1.0, e)) * seams, (44, 140, 180), 0.5)
            return c, h * (1 - 0.6 * k)
        return paint

    recipes = {
        'ecaille_tete': tete_, 'ecaille_machoire': machoire_, 'ecaille_corps': skin('corps', 7, 1.0, 0.45), 'ecaille_cou': skin('cou', 9, 1.0, 0.75), 'ecaille_queue': skin('queue', 11, 0.9),
        'ecaille_bout': skin('bout', 13, 0.8), 'ecaille_bras': skin('bras', 15, 1.0), 'ecaille_paume': skin('paume', 16, 0.8), 'ecaille_cuisse': skin('cuisse', 17, 0.8), 'ecaille_jarret': skin('jarret', 19, 0.5),
        'lueur_gorge': lambda t: (G.heat(np.clip(0.52 + 0.45 * L.fbm(t.P, 30, 3, 4), 0, 1), ICE), 0.0),
    }
    leather = dict(low=(24, 27, 37), high=(98, 106, 122), vein=(40, 28, 44))
    swatches = {
        'corne': T.Swatch(None, 0.42, 0.20, 0.9, unit=True, variants=4),
        'dent': T.Swatch(D.tooth_tile(), 0.05, 0.04, 1.0, unit=True),
        'phalange': T.Swatch(D.bone_tile((34, 38, 48), (98, 107, 122), (182, 190, 198), seed=3), 0.90, 0.12, 0.8, unit=True),
        'hampe': T.Swatch(lambda u, v: L.mix(L.mix((40, 34, 30), (104, 90, 76), np.clip(0.5 + 0.8 * L.gnoise(np.stack([np.cos(u * math.tau) * 5, np.sin(u * math.tau) * 5, v * 3], 1).astype(F), 5), 0, 1)), (150, 132, 100), L.step(0.55, 0.60, v) * L.step(0.72, 0.68, v) * (0.6 + 0.4 * np.sin(v * 420))), 0.30, 0.05, 0.9, unit=True),
        'lueur_oeil': T.Swatch(D.eye_tile((132, 220, 244), (18, 118, 182), (3, 16, 40), 0.075), 0.05, 0.05, 1.4, unit=True, shade=1.0),
        'lueur_cristal': T.Swatch(E.gem_tile(ICE), 0.12, 0.12, 0.8, unit=True, shade=1.0),
        'barbe': T.Swatch(D.horn_tile((70, 78, 90), (150, 164, 176), (226, 236, 242), 4, 4, 0.15), 0.12, 0.04, 0.8, unit=True),
        'metal_fer': T.Swatch(iron, 0.10, 0.10, 0.9, unit=True),
        'corde': T.Swatch(lambda u, v: L.mix((58, 48, 36), (150, 132, 98), np.clip(0.5 + 0.5 * np.sin(np.asarray(v) * 520 + np.asarray(u) * math.tau), 0, 1)), 0.24, 0.02, 0.8, unit=True),
        'voile_bras': T.Swatch(D.sail_tile(seed=1, across=12, scars=5, **leather), 0.80, 0.62, 0.62, unit=True),
        'voile_1': T.Swatch(D.sail_tile(seed=2, scars=3, **leather), 0.95, 0.62, 0.55, unit=True),
        'voile_2': T.Swatch(D.sail_tile(seed=3, scars=4, **leather), 0.95, 0.62, 0.55, unit=True),
        'voile_3': T.Swatch(D.sail_tile(seed=4, scars=3, **leather), 0.88, 0.50, 0.55, unit=True),
    }
    tiles = [D.horn_tile((58, 52, 48), (176, 164, 144), (40, 34, 34), 24, 1), D.horn_tile((52, 48, 46), (160, 152, 138), (54, 46, 44), 11, 2), D.horn_tile((44, 41, 42), (128, 122, 116), (32, 28, 30), 6, 3, 0.35), stump_tile]

    def corne(t):                                                                    # le dessin dépend du numéro
        return t.by_variant(lambda q, k: (tiles[k](q.V, q.S) * F(0.95), np.zeros(len(q), F)))
    swatches['corne'].recipe = corne

    def density(ob, p):
        f = {'tete': 2.5, 'machoire': 2.0, 'tronc': 0.92, 'cou': 1.35, 'queue': 1.05, 'bout': 1.05, 'bras_aile': 1.0, 'paume': 1.0, 'cuisse': 1.0, 'jarret': 1.25}.get(ob.name, 0.6)
        if ob.name == 'tete':
            return np.where(p[:, 2] < 0.02, f, f * 0.55)
        return np.full(len(p), f)

    print('peinture', flush=True)
    T.finish(pieces, os.path.join(DEST, 'dragon.png'), os.path.join(DEST, 'dragon.glb'), recipes, swatches, density=density, grow=1 / S, **QUALITY)


if __name__ == '__main__':
    forme.clear()
    main()
