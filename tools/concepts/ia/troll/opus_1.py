"""Troll n° 1 d'Opus : l'Ancien de la mousse.

Il a dormi si longtemps que la forêt lui a poussé dessus : manteau de mousse à étages, lichens qui
pendent, amanites, polypores, fougères, un bois mort, un nid et un escargot. Bandoulière à pierre
gravée qui luit, crâne à la ceinture, pagne d'écorce et de poil, gourdin taillé dans une souche.

python opus_1.py <copie du jeu> <dossier de sortie> [brouillon] [corps|arme]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
ONLY = [a for a in sys.argv[3:] if a in ('corps', 'arme')]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), os.path.dirname(HERE), HERE]
import numpy as np

import forme
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=32)
if L.LIGHT:
    QUALITY = dict(size=1024, samples=32)
rnd = random.Random(21)
MOSS = ((24, 34, 16), (66, 84, 34), (130, 138, 66))
SKIN = dict(low=(62, 62, 46), high=(130, 124, 92), warm=(136, 100, 72), cool=(66, 82, 60))
RUNE = (40, 150, 138)
HELD_UP = np.array([0.0, math.sin(0.5), math.cos(0.5)])  # le ciel, vu du gourdin modelé debout puis tenu
FLESH = {name: (0.84, 1.03, 1.08) for name in ('derme', 'derme_bras', 'derme_jambe', 'derme_queue')}


def cap_tiles():
    """Tuiles communes au corps et au gourdin : végétation."""
    return {
        'frange_mousse': T.Swatch(M.strand_tile((20, 28, 12), (64, 84, 32), (136, 144, 70), 3, 26, gap=0.85, speck=0.2, grow=0.85, short=5.5), 0.15, 0.26, 1.5, unit=True),
        'frange_lichen': T.Swatch(M.strand_tile((44, 50, 36), (104, 114, 84), (150, 158, 120), 5, 30, gap=0.60, short=1.3), 0.20, 0.22, 1.5, unit=True),
        'chapeau': T.Swatch(M.cap_tile((178, 58, 26), (118, 26, 16), (226, 208, 170), (206, 184, 142), 3), 0.14, 0.24, 2.2, unit=True),
        'chapeau_brun': T.Swatch(M.cap_tile((112, 66, 34), (176, 122, 66), (0, 0, 0), (206, 180, 138), 9, spots=0), 0.08, 0.12, 0.9, unit=True),
        'polypore': T.Swatch(M.cap_tile((74, 46, 30), (188, 130, 74), (240, 224, 190), (214, 194, 156), 6, spots=0, bands=0.30), 0.14, 0.20, 1.0, unit=True),
        'pied': T.Swatch(M.flat_tile((150, 128, 94), (218, 204, 172), 2, stripes=0), 0.06, 0.06, 0.8, unit=True),
        'corde': T.Swatch(lambda t: M.cord(t, (78, 60, 36), (164, 138, 94), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.5, wrap=True, lie='across'),
    }


# =============================================================================
# Corps
# =============================================================================

def body():
    f = L.Field(L.ticks(-0.70, 0.70, 0.0056 * STEP, (-0.28, 0.28, 0.0026 * STEP)),
                L.ticks(0.52, 1.92, 0.0056 * STEP, (1.24, 1.86, 0.0026 * STEP)),
                L.ticks(-0.74, 0.60, 0.0056 * STEP, (-0.70, -0.04, 0.0026 * STEP)))
    f.ell((0, 0.74, 0.0), (0.33, 0.17, 0.27), 0.06)
    f.ell((0, 0.955, -0.075), (0.385, 0.27, 0.305), 0.06)
    f.ell((0, 0.875, -0.165), (0.315, 0.175, 0.245), 0.05)      # ventre qui tombe sur la ceinture
    f.ell((0, 1.17, 0.04), (0.405, 0.30, 0.29), 0.06)
    f.ell((0.170, 1.200, -0.190), (0.180, 0.110, 0.110), 0.035, (0.20, 0.25, -0.18), both=True)
    f.ell((0, 1.42, 0.13), (0.365, 0.21, 0.25), 0.06)
    f.ell((0, 1.51, 0.13), (0.23, 0.16, 0.20), 0.06)            # bosse
    f.ell((0.40, 1.375, 0.02), (0.185, 0.155, 0.185), 0.05, both=True)
    f.ell((0.33, 1.09, 0.09), (0.125, 0.235, 0.175), 0.05, both=True)
    f.ell((0.295, 0.875, 0.03), (0.130, 0.088, 0.20), 0.045, both=True)
    f.path([(0.055, 1.335, -0.275), (0.20, 1.375, -0.225), (0.36, 1.435, -0.105)], [0.022, 0.026, 0.024], 0.045, 16, both=True)
    f.ell((0, 0.965, -0.392), (0.020, 0.026, 0.030), 0.030, None, 'cut')  # nombril
    f.lumps([((0.185, 1.150, -0.300), 0.026, 0.010), ((-0.185, 1.150, -0.300), 0.026, 0.010)])
    # plis de graisse
    f.stroke(f.line([(-0.30, 1.085, -0.17), (-0.17, 1.060, -0.30), (0, 1.075, -0.35), (0.17, 1.060, -0.30), (0.30, 1.085, -0.17)], 26), 0.034, 0.0110, 0.005, wobble=0.006)
    f.stroke(f.line([(-0.33, 0.985, -0.10), (-0.24, 0.965, -0.27), (-0.12, 0.975, -0.37)], 20), 0.024, 0.0065, 0.003, wobble=0.005, seed=4)
    f.stroke(f.line([(0.33, 0.975, -0.10), (0.25, 0.950, -0.26), (0.13, 0.955, -0.36)], 20), 0.024, 0.0065, 0.003, wobble=0.005, seed=6)
    f.stroke(f.line([(-0.16, 0.912, -0.38), (0, 0.895, -0.42), (0.17, 0.912, -0.38)], 20), 0.022, 0.0060, 0.003, wobble=0.005, seed=7)
    for s in (-1, 1):
        for k in range(3):
            f.stroke(f.line([(s * (0.30 + 0.018 * k), 1.27 - 0.03 * k, -0.17), (s * (0.335 + 0.012 * k), 1.20 - 0.035 * k, -0.10), (s * (0.36 + 0.01 * k), 1.12 - 0.03 * k, -0.02)], 14), 0.011, 0.0034, 0.002, wobble=0.004, seed=8 + k)
    return f


def head(f):
    h = A.Local(f, (0, 1.560, -0.225), pitch=0.05)
    h.ell((0, 0.052, -0.02), (0.176, 0.158, 0.200), 0.04)
    h.ell((0, 0.075, 0.092), (0.146, 0.080, 0.085), 0.04)
    h.ell((0, -0.185, 0.045), (0.146, 0.100, 0.150), 0.05)
    h.path([(-0.168, -0.085, -0.02), (-0.156, -0.186, 0.078), (-0.082, -0.238, 0.195), (0, -0.244, 0.226), (0.082, -0.238, 0.195), (0.156, -0.186, 0.078), (0.168, -0.085, -0.02)], [0.05, 0.058, 0.052, 0.050, 0.052, 0.058, 0.05], 0.04, 30)
    h.ell((0, -0.122, 0.148), (0.112, 0.066, 0.085), 0.04)
    h.ell((0.130, -0.050, 0.132), (0.055, 0.036, 0.052), 0.030, (0, -0.5, 0.28), both=True)
    h.ell((0.152, -0.140, 0.045), (0.048, 0.085, 0.075), 0.04, both=True)
    # arcade : basse au milieu, lourde
    h.path([(-0.172, 0.012, 0.100), (-0.108, 0.058, 0.180), (-0.042, 0.038, 0.214), (0, 0.022, 0.210), (0.042, 0.038, 0.214), (0.108, 0.060, 0.180), (0.172, 0.014, 0.100)], [0.022, 0.035, 0.034, 0.028, 0.034, 0.037, 0.023], 0.020, 40)
    h.ell((0.084, -0.008, 0.222), (0.052, 0.031, 0.040), 0.020, None, 'cut', both=True)
    A.eye_hole(h, 0.081, -0.001, 0.160, 0.0325, wide=1.02, tall=0.50, slant=0.20, droop=0.06)
    # nez long, bossu, qui pend sur la lèvre
    h.path([(0, 0.022, 0.198), (0.006, -0.008, 0.252), (0.009, -0.050, 0.300), (0.002, -0.092, 0.338)], [0.024, 0.033, 0.036, 0.046], 0.022, 24)
    h.ell((0.004, -0.018, 0.262), (0.030, 0.026, 0.022), 0.02)
    h.ell((-0.002, -0.108, 0.342), (0.054, 0.048, 0.051), 0.018)
    h.ell((0.046, -0.106, 0.290), (0.030, 0.027, 0.037), 0.012, (0, 0.2, -0.3), both=True)
    h.path([(0.027, -0.150, 0.326), (0.027, -0.118, 0.310), (0.022, -0.095, 0.29)], [0.0135, 0.016, 0.010], 0.007, 10, 'cut', both=True)
    # bouche entrouverte, lèvre du bas qui pend
    h.path([(-0.132, -0.176, 0.112), (-0.085, -0.169, 0.205), (0, -0.166, 0.250), (0.085, -0.169, 0.205), (0.132, -0.176, 0.112)], [0.008, 0.017, 0.020, 0.017, 0.008], 0.008, 30, 'cut')
    h.ell((0, -0.172, 0.160), (0.100, 0.024, 0.085), 0.01, None, 'cut')
    h.path([(-0.128, -0.160, 0.126), (-0.080, -0.146, 0.214), (0, -0.140, 0.256), (0.080, -0.146, 0.214), (0.128, -0.160, 0.126)], [0.009, 0.013, 0.015, 0.013, 0.009], 0.012, 30)
    h.path([(-0.130, -0.192, 0.126), (-0.086, -0.200, 0.226), (-0.02, -0.204, 0.272), (0.05, -0.200, 0.256), (0.090, -0.197, 0.224), (0.130, -0.190, 0.126)], [0.010, 0.019, 0.023, 0.022, 0.018, 0.010], 0.012, 30)
    h.ell((0, -0.250, 0.246), (0.052, 0.034, 0.036), 0.02)
    h.path([(0.060, -0.092, 0.262), (0.112, -0.120, 0.214), (0.150, -0.170, 0.138), (0.154, -0.215, 0.105)], [0.013, 0.019, 0.015, 0.010], 0.020, 20, both=True)
    # grandes oreilles tombantes, bord roulé, une déchirée
    h.path([(0.172, 0.000, -0.015), (0.265, 0.030, -0.035), (0.350, -0.005, -0.060), (0.452, -0.095, -0.085)], [0.042, 0.066, 0.052, 0.008], 0.02, 24, flat=((-0.25, 0.15, 1.0), 0.28), both=True)
    h.path([(0.200, 0.002, 0.012), (0.270, 0.022, -0.012), (0.345, -0.012, -0.038), (0.412, -0.066, -0.060)], [0.018, 0.041, 0.031, 0.005], 0.009, 20, 'cut', flat=((-0.25, 0.15, 1.0), 0.42), both=True)
    h.path([(0.205, -0.020, 0.012), (0.255, -0.012, 0.004), (0.300, -0.022, -0.016)], [0.010, 0.012, 0.004], 0.012, 12, both=True)
    h.ell((-0.345, -0.075, -0.06), (0.020, 0.030, 0.05), 0.006, (0, 0, 0.5), 'cut')
    h.ell((0.292, 0.092, -0.04), (0.014, 0.026, 0.05), 0.006, (0, 0, -0.3), 'cut')
    # rides
    for k, (y, w) in enumerate(((0.094, 0.128), (0.117, 0.122), (0.140, 0.106), (0.162, 0.080))):
        h.stroke([(x * w, y + 0.010 * math.sin(x * 2.2 + k) - 0.012 * x * x, 0.19) for x in np.linspace(-1, 1, 7)], 0.0105, 0.0044, 0.0028, wobble=0.004, seed=k)
    h.stroke([(0.013, 0.014, 0.24), (0.018, 0.046, 0.24), (0.011, 0.078, 0.22)], 0.0075, 0.0066, 0.002, both=True)
    for k in range(4):
        h.stroke([(0.124, -0.002 - 0.010 * k, 0.150), (0.150, 0.006 - 0.020 * k, 0.115), (0.174, 0.010 - 0.032 * k, 0.07)], 0.0060, 0.0032, 0.0014, both=True)
    for k in range(3):
        h.stroke([(0.040, -0.034 - 0.011 * k, 0.205), (0.080, -0.050 - 0.012 * k, 0.200), (0.122, -0.040 - 0.013 * k, 0.165)], 0.0065, 0.0038, 0.0018, both=True)
    for k in range(3):
        h.stroke([(0.032, 0.004 - 0.013 * k, 0.235), (0.003, -0.001 - 0.013 * k, 0.27), (-0.028, 0.004 - 0.013 * k, 0.235)], 0.0052, 0.0030, 0.0012)
    h.stroke([(0.066, -0.088, 0.262), (0.118, -0.126, 0.215), (0.156, -0.188, 0.125)], 0.0095, 0.0068, 0.002, both=True)
    h.stroke([(0.160, -0.10, 0.10), (0.176, -0.150, 0.06), (0.166, -0.205, 0.03)], 0.0075, 0.0044, 0.002, both=True)
    h.stroke([(-0.05, -0.222, 0.262), (0, -0.226, 0.275), (0.05, -0.222, 0.262)], 0.0110, 0.0042, 0.002)
    for x in (-0.056, -0.034, -0.012, 0.012, 0.034, 0.056):  # fronces des lèvres
        h.stroke([(x, -0.186, 0.285), (x * 1.05, -0.206, 0.292), (x * 1.08, -0.222, 0.275)], 0.0046, 0.0015, 0.0008)
        h.stroke([(x, -0.128, 0.262), (x * 1.05, -0.142, 0.272)], 0.0040, 0.0014, 0.0006, n=8)
    h.lumps([(0.030, -0.080, 0.375, 0.014, 0.011), (0.040, -0.092, 0.37, 0.009, 0.007), (-0.112, -0.052, 0.18, 0.016, 0.012), (-0.096, -0.066, 0.19, 0.009, 0.007), (0.062, 0.088, 0.19, 0.012, 0.009),
             (-0.045, -0.240, 0.27, 0.013, 0.010), (0.128, -0.108, 0.16, 0.011, 0.008), (-0.02, 0.128, 0.17, 0.010, 0.007), (-0.150, 0.085, 0.10, 0.012, 0.009), (-0.034, -0.030, 0.27, 0.008, 0.006), (0.155, -0.045, 0.12, 0.009, 0.006)])
    return h


def fur(t):
    """Poil long : mèches qui descendent, pointes rousses."""
    q = np.stack([t.V * 230 + 1.6 * L.gnoise(np.stack([t.V * 34, t.S * 13, t.V * 0], 1).astype(F), 3), t.S * 16, t.P[:, 0] * 2], 1).astype(F)
    n = L.pmap(lambda p: L.fbm(p, 1.0, 2, 4), q)
    a = L.pmap(lambda p: L.fbm(p, 9, 3, 5), t.P)
    c = L.mix((34, 24, 17), (104, 76, 50), np.clip(0.42 + 0.9 * n + 0.5 * a, 0, 1))
    return c * (0.60 + 0.55 * L.step(0.0, 0.30, t.S))[:, None], 0.0032 * n


def strips(t):
    c, h = M.bark(t, (78, 62, 46), (140, 120, 92), seed=6 + int(round(t.P[0, 0])), across=56, along_=7, lichen=(158, 166, 128))
    return c * (0.62 + 0.38 * L.step(0.0, 0.10, t.S))[:, None], h


def build_body():
    print('volume du corps', flush=True)
    skin = body()
    hd = head(skin)
    skin.push(lambda p, n: 0.0030 * L.fbm(p, 19, 3, 3))
    warts = []
    for _ in range(46):  # verrues en grappes : épaules, flancs, ventre
        c = skin.around(rnd.uniform(0.92, 1.36), rnd.choice((-1, 1)) * rnd.uniform(0.35, 1.5))
        if c is not None:
            for _ in range(rnd.randint(1, 3)):
                q = c + np.array([rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0])
                warts.append((skin.settle(q)[0], rnd.uniform(0.009, 0.018), rnd.uniform(0.004, 0.008)))
    skin.lumps(warts)

    # --- Manteau de mousse ---------------------------------------------------
    top_of_head = hd.o.astype(F)

    def mantle(p):
        """Étendue de la mousse : > 0 dedans (en largeurs de bord)."""
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        edge = np.interp(y, [0.90, 1.05, 1.22, 1.34, 1.44, 1.52, 1.62, 1.90], [0.30, 0.19, 0.09, 0.00, -0.105, -0.115, -0.085, -0.10]).astype(F)
        edge = edge - 0.05 * L.step(0.10, 0.30, np.abs(x)) * L.step(1.30, 1.42, y)
        s = (z - edge) / 0.045 + 1.5 * L.fbm(p, 8, 3, 11) + 0.6 * L.fbm(p, 26, 2, 12)
        q = (p - top_of_head) / np.array([0.23, 0.27, 0.30], F)  # le visage et les oreilles restent nus
        face = np.maximum(1.15 - np.sqrt((q * q).sum(1)), 0) * L.step(0.09, -0.01, z - top_of_head[2])
        ears = L.step(0.16, 0.21, np.abs(x)) * L.step(1.50, 1.53, y) * L.step(-0.06, -0.10, z)
        return s - 14 * face - 6 * ears - L.step(0.93, 0.86, y) * 8

    def moss_depth(p, n):
        s = mantle(p)
        d1, d2, k = L.cells(p + 0.01 * L.fbm(p, 20, 2, 3)[:, None], np.array([11, 9, 11], F), 21)
        cushion = np.clip(1 - 1.15 * d1, 0, 1) ** 0.7
        e1, _, _ = L.cells(p, np.array([27, 22, 27], F), 22)
        thick = 0.013 + 0.032 * cushion * (0.55 + 0.45 * k) + 0.008 * np.clip(1 - e1, 0, 1) + 0.006 * L.fbm(p, 14, 2, 23)
        return np.where(s > 0, thick * L.step(0.0, 1.3, s), 0.0) - 0.024 * L.step(0.25, -0.4, s)

    print('mousse', flush=True)
    moss = skin.copy()
    moss.push(moss_depth, (-0.70, 0.84, -0.40), (0.70, 1.92, 0.60), band=0.060)
    both = skin.copy()
    both.d = np.minimum(skin.d, moss.d)

    def torso_weight(p):
        face = (p[:, 1] > 1.29) & (p[:, 2] < -0.16) & (np.abs(p[:, 0]) < 0.22)
        return np.where(face, 0.42, np.where((p[:, 1] > 1.46) & (p[:, 2] < -0.05), 0.62, 1.0))

    torso = skin.object('peau_corps', 'derme', 9450, torso_weight)
    L.cull(torso, lambda p: (moss.value(p) < -0.012) | ((p[:, 1] < 0.72) & (np.abs(p[:, 0]) < 0.9)))
    coat = moss.object('mousse_corps', 'mousse', 3850)
    L.cull(coat, lambda p: (skin.value(p) < 0.0005) | (mantle(p) < -0.25))

    # --- Yeux et dents --------------------------------------------------------
    bag, teeth = L.Kitbag(), L.Kitbag()
    for s in (-1, 1):
        A.eyeball(bag, 'lueur_oeil', hd.at(s * 0.081, -0.001, 0.160), hd.R @ np.array([s * 0.06 + 0.05, -0.10, -1.0]), 0.0326, rings=6, sides=14)
    eyes = bag.objects('oeil', 85)
    for x, r, up in ((-0.070, 0.0120, 0.030), (-0.045, 0.0140, 0.037), (-0.016, 0.0150, 0.034), (0.014, 0.0130, 0.026), (0.040, 0.0150, 0.036), (0.066, 0.0115, 0.028)):
        f0 = 0.248 - 5.6 * x * x
        A.tooth(teeth, 'ivoire', hd.at(x, -0.200, f0 - 0.012), hd.at(x * 1.04 + rnd.uniform(-0.004, 0.004), -0.200 + up, f0 + 0.004), r, flat=0.72, blunt=0.62, sides=7, n=5)
    for x, r, dn in ((-0.052, 0.0110, 0.022), (-0.026, 0.0125, 0.020), (0.004, 0.0120, 0.024), (0.034, 0.0115, 0.019), (0.058, 0.0100, 0.022)):
        f0 = 0.236 - 5.6 * x * x
        A.tooth(teeth, 'ivoire', hd.at(x, -0.142, f0 - 0.010), hd.at(x, -0.146 - dn, f0), r, flat=0.72, blunt=0.6, sides=6, n=4)
    for s, ln in ((-1, 1.0), (1, 0.60)):  # défenses aux coins de la bouche, l'une cassée
        L.tube(teeth, 'ivoire', [hd.at(s * 0.098, -0.205, 0.172), hd.at(s * 0.122, -0.168, 0.218), hd.at(s * 0.142, -0.168 + 0.055 * ln, 0.226), hd.at(s * 0.146, -0.168 + 0.108 * ln, 0.206)], [0.021, 0.021, 0.0155, 0.0025 if ln == 1 else 0.0115], 9, n=9, ridge=0.02)
    teeth = teeth.objects('dents', 75)

    # --- Bandoulière et pierre ------------------------------------------------
    bag, studs = L.Kitbag(), L.Kitbag()
    sash_w = 0.074
    line = [skin.cast((-0.27, 1.95, 0.05), (0, -1, 0)), skin.front(-0.255, 1.40), skin.front(-0.150, 1.235), skin.front(-0.015, 1.085), skin.front(0.140, 0.975), skin.front(0.285, 0.920), skin.around(0.905, 1.75), skin.around(0.935, 2.35), skin.around(1.02, 2.95)]
    sash = K.strap(bag, 'cuir_sangle', skin, line, sash_w, 0.012, n=50, smooth=7)
    seat = skin.front(-0.070, 1.140)
    for p, n, t, b in K.along(sash, 0.086):
        if both.value(p)[0] > -0.004 and np.linalg.norm(p - seat) > 0.125:
            K.dome(studs, 'metal_clou', p, n, 0.0100, sides=8 if p[1] > 1.2 else 6, rings=2 if p[1] > 1.2 else 1)
    seat_n = L.unit(skin.normal(seat, 0.05)[0].astype(float) * np.array([0.6, 0.55, 1]))
    stone_f = L.Field(L.ticks(-0.12, 0.12, 0.0022 * STEP), L.ticks(-0.12, 0.12, 0.0022 * STEP), L.ticks(-0.06, 0.05, 0.0022 * STEP))
    stone_f.ell((0, 0, 0), (0.090, 0.098, 0.032), 0.01)
    stone_f.box((0, 0, 0.02), (0.075, 0.08, 0.02), 0.012, 0.012)
    stone_f.shape(lambda X, Y, Z: -(Z + 0.0235 + 0.03 * X * X + 0 * Y), (-0.12, -0.12, -0.06), (0.12, 0.12, 0.0), 0.006, 'keep')
    for k in range(9):  # éclats sur le pourtour
        a = math.tau * k / 9 + rnd.uniform(-0.2, 0.2)
        stone_f.ell((0.108 * math.cos(a), 0.116 * math.sin(a), -0.024), (0.026, 0.026, 0.022), 0.006, (0, 0, a), 'cut')
    spiral = []
    for k in range(64):  # spirale à deux tours et demi
        q = k / 63
        a = -0.5 + q * math.tau * 2.35
        r = 0.007 + 0.050 * q
        spiral.append((r * math.cos(a), r * math.sin(a), -0.0235 - 0.03 * (r * math.cos(a)) ** 2))
    stone_f.stroke(spiral, 0.0072, 0.0060, 0.0012, taper=0.2)
    rays = [[(0.066 * math.cos(a), 0.070 * math.sin(a), -0.0235), (0.079 * math.cos(a), 0.084 * math.sin(a), -0.0215)] for a in np.arange(10) / 10 * math.tau + 0.2]
    for seg in rays:
        stone_f.stroke(seg, 0.0055, 0.0042, 0.0008, taper=0.2)
    stone_f.push(lambda p, n: 0.0016 * L.fbm(p, 34, 3, 5))
    stone = stone_f.object('pierre_rune', 'roche_rune', 640)
    R = L.aim(seat_n)
    at = seat + seat_n * 0.030
    L.place(stone, at, matrix=R)
    glow = L.Kitbag()
    sp = (np.array(spiral) + np.array([0, 0, 0.0018])) @ R.T + at
    L.tube(glow, 'lueur_rune', sp[::2], 0.0040, 4, n=44, up=np.broadcast_to(seat_n, (44, 3)), caps=True)
    for seg in rays:
        L.tube(glow, 'lueur_rune', (np.array(seg) + np.array([0, 0, 0.0014])) @ R.T + at, 0.0030, 4, up=seat_n)
    glow = glow.objects('lueur', 60)
    for a in (0.80, 2.35, 3.95, 5.45):  # quatre griffes de fer rivées à la sangle
        d = np.array([math.cos(a), math.sin(a), 0])
        P = np.array([d * 0.132 + (0, 0, 0.026), d * 0.114 + (0, 0, 0.004), d * 0.098 + (0, 0, -0.024), d * 0.072 + (0, 0, -0.029)]) @ R.T + at
        L.tube(bag, 'metal_fer', P, [0.012, 0.012, 0.0105, 0.004], 5, n=5, flat=0.55, up=np.broadcast_to(seat_n, (5, 3)))
    hoop = [np.array([0.101 * math.cos(a), 0.109 * math.sin(a), 0.006]) @ R.T + at for a in np.arange(26) / 26 * math.tau]
    K.closed_tube(bag, 'metal_fer', hoop, 0.0085, 5, seat_n)

    # --- Ceinture, crâne, bourses ----------------------------------------------
    waist, belt_w = 0.832, 0.070
    K.strap(bag, 'cuir_ceinture', skin, K.ring(skin, waist, 40, tilt=0.030), belt_w, 0.014, n=40, closed=True, smooth=4)
    for dy, r in ((0.052, 0.0125), (-0.046, 0.0115)):  # deux cordes, dessus et dessous
        pts = K.ring(skin, waist + dy, 32, tilt=0.030, sway=lambda a, dy=dy: 0.006 * math.sin(3 * a + dy * 40))
        n = skin.normal(pts, 0.02)
        K.closed_tube(bag, 'corde', pts + n * r * 0.75, r, 4, n, ref=K.CORD)
    front = skin.around(waist - 0.030, 0.42)
    fn = L.unit(skin.normal(front, 0.03)[0].astype(float))
    K.buckle(bag, 'metal_fer', front + fn * 0.017, fn, np.cross([0, 1, 0], fn), 0.082, 0.094, 0.0088)
    teeth_ = lambda p: np.where((p[:, 1] < -0.056) & (p[:, 1] > -0.102) & (p[:, 2] < -0.050), 0.40, 1.0)
    bone = K.human_skull(0.0018 * STEP).object('crane', 'os_crane', 1060, teeth_, 0.01, tidy=False)
    sp0 = skin.around(waist - 0.055, -0.10)
    L.place(bone, sp0 + np.array([-0.004, -0.030, -0.075]), matrix=L.aim(L.unit(np.array([-0.10, 0.02, -1.0])), (0.10, 1, 0)), scale=1.10)
    K.rope(bag, 'corde', [skin.around(waist + 0.03, -0.24) + (0, 0, -0.016), sp0 + (-0.066, 0.030, -0.085), sp0 + (-0.072, -0.020, -0.090)], 0.0062, n=8, sides=5)
    K.rope(bag, 'corde', [skin.around(waist + 0.03, 0.05) + (0, 0, -0.016), sp0 + (0.060, 0.036, -0.082), sp0 + (0.068, -0.014, -0.090)], 0.0062, n=8, sides=5)
    pouches = []
    for k, (a, y, size) in enumerate(((-1.02, waist - 0.070, 1.20), (1.12, waist - 0.065, 1.02))):
        ob = K.pouch('bourse_%d' % k, 'cuir_bourse', 460, 3 + 6 * k, 0.0024 * STEP)
        p = skin.around(y, a)
        n = L.unit(skin.normal(p, 0.03)[0].astype(float) * np.array([1, 0, 1]))
        pouches.append(L.place(ob, p + n * 0.044 * size, matrix=L.aim(n, (0.06, 1, 0)), scale=size))

    # --- Pagne : poil, écorces, tablier ----------------------------------------
    hair = L.Kitbag()
    for k in range(9):
        a = math.tau * (k + 0.5) / 9
        K.panel(bag, 'fourrure', skin, a, waist - 0.02, 0.50 + 0.03 * (k % 3), 0.33, flare=0.045, thick=0.012, rows=4, cols=4, jag=0.20, fold=0.012, lift=0.010, seed=40 + k, taper=0.84)
    skirt = skin.copy()  # les franges de poil pendent par-dessus la jupe
    skirt.shape(lambda X, Y, Z: np.sqrt((X / 1.02) ** 2 + (Z / 0.90) ** 2) - 0.375 - 0.06 * np.clip(0.80 - Y, 0, 0.4), (-0.6, 0.53, -0.6), (0.6, 0.80, 0.6), 0.02)
    for y, ln, seed in ((0.665, 0.150, 3), (0.585, 0.165, 5)):
        K.fringe(hair, 'frange_poil', skirt, K.ring(skirt, y, 40), ln, 0.031, rows=2, puff=0.016, jag=0.55, seed=seed, closed=True, gravity=0.7, back=y < 0.6)
    for k in range(13):
        a = math.tau * k / 13 + 0.12
        if abs(math.remainder(a, math.tau)) < 0.20:
            continue
        K.panel(bag, 'ecorce_pagne', skin, a, waist - 0.03, 0.545 + 0.045 * ((k * 5) % 3), 0.125 + 0.02 * (k % 2), flare=0.10, thick=0.012, rows=5, cols=4, jag=0.24, fold=0.006, lift=0.034, seed=70 + k, taper=0.78, curl=0.012, variants=3)
    apron = K.panel(bag, 'cuir_tablier', skin, 0.02, waist - 0.03, 0.40, 0.235, flare=0.055, thick=0.012, rows=7, cols=5, jag=0.10, fold=0.012, lift=0.036, seed=5, taper=0.86)
    for i in (2, 4, 6):
        for j in (0, 4):
            K.dome(studs, 'metal_clou', apron[i, j] * np.array([0.93, 1, 1.0]) + np.array([0, 0, -0.001]), (0, 0.05, -1), 0.0095, sides=7, rings=1)

    # --- Bois mort, queue --------------------------------------------------------
    spot = lambda x, z: both.top(x, z)
    root = spot(0.150, 0.215) - np.array([0, 0.05, 0])
    trunk = np.array([root, root + (0.040, 0.12, 0.040), root + (0.105, 0.24, 0.045), root + (0.115, 0.35, 0.015), root + (0.160, 0.43, 0.010)])
    twigs = L.spline(trunk, 13)
    L.tube(bag, 'bois_mort', twigs, [0.034, 0.028, 0.022, 0.014, 0.005], 8, ridge=0.05)
    for i, way, ln, r in ((4, (0.9, 0.45, 0.25), 0.19, 0.014), (6, (-0.65, 0.8, 0.35), 0.15, 0.012), (9, (0.9, 0.5, -0.35), 0.13, 0.010), (2, (0.3, 0.25, 0.9), 0.11, 0.011)):
        b, w = twigs[i], L.unit(way)
        L.tube(bag, 'bois_mort', [b, b + w * ln * 0.5 + (0.0, 0.012, 0.01), b + w * ln + (0, 0.03, 0)], [r, r * 0.7, 0.003], 5, n=6, ridge=0.05)
        L.tube(bag, 'bois_mort', [b + w * ln * 0.55 + (0, 0.012, 0.01), b + w * ln * 0.75 + np.cross(w, [0.2, 0.4, 0.8]) * 0.06 + (0, 0.03, 0)], [r * 0.6, 0.002], 4, n=3)
    tail = [skin.back(0.0, 0.80) + (0, 0, -0.02), (0.02, 0.70, 0.385), (0.055, 0.56, 0.415), (0.060, 0.42, 0.405), (0.020, 0.29, 0.430), (0.045, 0.20, 0.470)]
    L.tube(bag, 'derme_queue', tail, [0.036, 0.028, 0.022, 0.018, 0.015, 0.012], 8, n=16)

    # --- Végétation ---------------------------------------------------------------
    print('végétation', flush=True)
    veg, hang = L.Kitbag(), L.Kitbag()
    v = L.points(coat)
    s_edge = mantle(v)
    border = v[(s_edge > -0.1) & (s_edge < 1.1) & (v[:, 1] < 1.52) & (v[:, 1] > 0.92)]
    K.tufts(hang, 'frange_mousse', both, K.pick(border, 74, 0.040, 4), 0.080, 0.095, 5, seed=5, rows=2, puff=0.014, jag=0.55)
    K.tufts(hang, 'frange_lichen', both, K.pick(border, 22, 0.085, 5), 0.055, 0.150, 5, seed=6, rows=3, puff=0.012, lift=0.012, jag=0.45)
    angles = np.linspace(0.9, math.tau - 0.9, 72)
    for k, y in enumerate((1.47, 1.385, 1.30, 1.215, 1.13, 1.045, 0.965)):  # étages du manteau, dans le dos
        ring = [(a, both.around(y + 0.022 * math.sin(a * 5 + k * 2.1), a)) for a in angles]
        ring = np.array([p for a, p in ring if p is not None and mantle(p[None].astype(F))[0] > 0.35 and (y < 1.42 or p[2] > 0)])
        if len(ring) > 6:
            K.fringe(hang, 'frange_mousse', both, K.smooth_line(ring, 2), 0.110, 0.0255, rows=2, puff=0.017, jag=0.50, seed=20 + k)
    flank = v[(v[:, 1] < 1.44) & (v[:, 1] > 1.02) & (v[:, 2] > 0.10) & (s_edge > 1.0)]
    K.tufts(hang, 'frange_lichen', both, K.pick(flank, 20, 0.125, 7), 0.065, 0.190, 5, seed=7, rows=3, puff=0.014, lift=0.020, jag=0.45)
    # barbe de lichen, à étages, sous la mâchoire
    for k, (dy, back_, ln, gap) in enumerate(((-0.026, 0.045, 0.120, 0.024), (-0.008, 0.018, 0.140, 0.016), (0.014, 0.0, 0.100, 0.015))):
        jaw = [(-0.158, -0.200, 0.075), (-0.128, -0.232, 0.130), (-0.095, -0.258, 0.178), (-0.055, -0.272, 0.218), (0, -0.278, 0.240), (0.055, -0.272, 0.218), (0.095, -0.258, 0.178), (0.128, -0.232, 0.130), (0.158, -0.200, 0.075)]
        jaw = skin.settle([hd.at(x * (1 - 0.10 * (2 - k)), y + dy, f - back_) for x, y, f in jaw])
        K.fringe(hang, 'frange_lichen', skin, jaw, [ln * 0.55, ln * 0.85, ln * 1.15, ln * 1.30, ln * 1.15, ln * 0.85, ln * 0.55], gap, rows=3, puff=0.013, jag=0.42, lead=0.25, seed=30 + k, sink=0.004, back=k == 0)
    for s in (-1, 1):  # sourcils broussailleux et touffes d'oreilles
        for k, (dy, ln) in enumerate(((0.0, 0.058), (0.012, 0.046))):
            crest = [(0.036, 0.052, 0.236), (0.062, 0.068, 0.226), (0.090, 0.080, 0.210), (0.118, 0.080, 0.186), (0.146, 0.064, 0.152), (0.166, 0.040, 0.118)]
            crest = skin.settle([hd.at(s * x, y + dy, f) for x, y, f in crest])
            way = hd.R @ np.array([s * 0.75, 0.10 + 0.25 * k, -0.85])
            K.fringe(hang, 'frange_lichen', skin, crest, [ln * 0.7, ln, ln * 1.25, ln * 1.35, ln], 0.0092, rows=3, puff=0.007, jag=0.42, way=way, gravity=0.34, seed=50 + k + 3 * (s > 0), sink=0.004, back=k == 1)
        inner = [hd.at(s * x, y, f) for x, y, f in ((0.205, -0.020, 0.018), (0.222, -0.002, 0.012), (0.244, 0.010, 0.002), (0.270, 0.016, -0.006))]
        K.fringe(hang, 'frange_lichen', skin, inner, 0.060, 0.014, rows=3, puff=0.006, jag=0.55, way=(s * 0.55, -0.10, -0.80), gravity=0.40, seed=60 + s, back=True)
    caps = ((-0.300, 0.045, 0.105, 0.088, (-0.28, 1, -0.12)), (-0.385, 0.010, 0.066, 0.058, (-0.55, 1, -0.10)), (-0.225, -0.030, 0.058, 0.044, (-0.10, 1, -0.45)), (-0.335, 0.125, 0.080, 0.056, (-0.40, 1, 0.35)), (-0.415, 0.075, 0.046, 0.036, (-0.7, 1, 0.2)), (-0.255, 0.105, 0.040, 0.026, (-0.1, 1, 0.1)))
    for k, (x, z, high, r, up) in enumerate(caps):  # amanites, sur l'épaule gauche
        p = spot(x, z)
        on_top = K.cap(veg, 'chapeau', 'pied', p - np.array([0, 0.012, 0]), up, high, r, seed=10 + k, sides=14 if r > 0.05 else 10, skirt=r > 0.05)
        if k == 0:
            q, n = on_top((0.35, 0, -1), 0.55)
            K.snail(veg, 'coquille', 'limace', q - n * 0.004, n, (0.9, 0.4, 0.2), 0.024)
    for k, (x, z, high, r, up) in enumerate(((0.060, 0.265, 0.060, 0.030, (0.1, 1, 0.5)), (0.095, 0.285, 0.048, 0.024, (0.4, 1, 0.6)), (0.035, 0.300, 0.050, 0.026, (-0.2, 1, 0.8)), (0.075, 0.315, 0.036, 0.018, (0.2, 1, 1.0)))):
        K.cap(veg, 'chapeau_brun', 'pied', spot(x, z) - np.array([0, 0.010, 0]), up, high, r, seed=25 + k, sides=9, small=True)
    for k, (a, y, r) in enumerate(((2.30, 1.36, 0.075), (2.42, 1.27, 0.092), (2.22, 1.19, 0.070), (-2.62, 1.16, 0.060), (-2.50, 1.08, 0.075))):
        p = both.around(y, a)
        K.shelf(veg, 'polypore', p, both.normal(p, 0.03)[0].astype(float), r, seed=30 + k)
    for k in range(9):  # petits bonnets qui luisent la nuit
        p = both.around(rnd.uniform(1.04, 1.42), rnd.uniform(1.9, 4.4))
        if p is not None:
            n = both.normal(p, 0.02)[0].astype(float)
            K.cap(veg, 'lueur_bonnet', 'pied', p - n * 0.004, n + np.array([0, 0.9, 0]), rnd.uniform(0.030, 0.048), rnd.uniform(0.013, 0.021), seed=60 + k, sides=7, dome_=0.95, small=True)
    for k, (x, z, way, ln, wd) in enumerate(((0.060, 0.215, (0.55, 0.85, 0.10), 0.34, 0.110), (-0.060, 0.215, (-0.40, 0.95, 0.18), 0.36, 0.110), (0.115, 0.160, (0.95, 0.65, -0.10), 0.32, 0.095), (-0.150, 0.180, (-0.95, 0.60, 0.10), 0.32, 0.095), (0.0, 0.265, (0.10, 0.75, 0.75), 0.34, 0.100), (-0.215, 0.225, (-0.65, 0.45, 0.75), 0.30, 0.090))):
        K.fern(veg, 'fougere', 'nervure', spot(x, z) - np.array([0, 0.015, 0]), way, ln, wd, 10, 0.55, 80 + k)
    p = spot(0.315, 0.065)
    K.nest(veg, 'brindille', 'oeuf', p + (0, 0.016, 0), both.normal(p, 0.05)[0] + np.array([0.1, 1.2, -0.45]), 0.080, 3)
    tuft = np.array(tail[-1], float)
    for k in range(9):
        a = math.tau * k / 9
        w = L.unit(np.array([math.cos(a) * 0.45, -1.0, math.sin(a) * 0.45 + 0.25]))
        K.lame(veg, 'frange_poil', np.array([tuft + (0, 0.03, -0.01), tuft + w * 0.05, tuft + w * 0.10, tuft + w * 0.15 + (0, -0.01, 0)]), np.array([0.018, 0.032, 0.024, 0.002]), (math.cos(a), 0, math.sin(a)), 0.3, rnd, True)
    corps = [torso, coat, stone, bone] + pouches + eyes + teeth + glow + bag.objects('equip', 50) + studs.objects('clous', 89) + veg.objects('vegetal', 60) + hang.objects('pend', 80, fix=False) + hair.objects('poil', 80, fix=False)

    # --- Bras -------------------------------------------------------------------
    print('bras', flush=True)
    af = L.Field(L.ticks(-0.23, 0.23, 0.0042 * STEP), L.ticks(-0.90, 0.20, 0.0042 * STEP), L.ticks(-0.30, 0.23, 0.0042 * STEP))
    A.wrist_and_arm(af)
    grip = A.fist(af, 0.0345)
    for k in range(4):
        af.stroke(af.line([(-0.05, -0.300 - 0.020 * k, 0.14), (0, -0.306 - 0.020 * k, 0.17), (0.05, -0.300 - 0.020 * k, 0.14)], 10), 0.008, 0.0034, 0.002, seed=k)
    af.lumps([(af.settle(c)[0], r, h) for c, r, h in (((0.13, -0.26, -0.05), 0.016, 0.009), ((-0.13, -0.24, -0.04), 0.014, 0.008), ((0.11, -0.52, -0.07), 0.013, 0.007), ((-0.11, -0.50, 0.05), 0.015, 0.008), ((0.12, -0.30, 0.05), 0.012, 0.007), ((-0.12, -0.34, 0.06), 0.012, 0.006))])
    af.push(lambda p, n: 0.0026 * L.fbm(p, 20, 3, 4))

    def sleeve(p):
        return (p[:, 1] - np.interp(p[:, 2], [-0.2, 0.0, 0.2], [0.01, -0.045, -0.11])) / 0.035 + 1.4 * L.fbm(p, 11, 3, 31) + 0.6 * L.fbm(p, 28, 2, 32)

    def arm_moss(p, n):
        s = sleeve(p)
        d1, _, k = L.cells(p, 13, 33)
        return np.where(s > 0, (0.010 + 0.026 * np.clip(1 - 1.15 * d1, 0, 1) ** 0.7 * (0.5 + 0.5 * k)) * L.step(0, 1.2, s), 0) - 0.020 * L.step(0.25, -0.4, s)

    am = af.copy()
    am.push(arm_moss, band=0.06)
    arm = af.object('peau_bras', 'derme_bras', 2800, lambda p: np.where(p[:, 1] < -0.63, 0.55, 1.0))
    arm_coat = am.object('mousse_bras', 'mousse', 620)
    L.cull(arm_coat, lambda p: (af.value(p) < 0.0005) | (sleeve(p) < -0.25))
    L.cull(arm, lambda p: am.value(p) < -0.012)
    bag, hang, nails = L.Kitbag(), L.Kitbag(), L.Kitbag()
    K.strap(bag, 'cuir_bracelet', af, K.ring(af, -0.545, 26, center=(0, 0.004)), 0.115, 0.010, n=18, closed=True, smooth=3)
    for y in (-0.492, -0.598):
        pts = K.ring(af, y, 20, center=(0, 0.004))
        K.closed_tube(bag, 'corde', pts + af.normal(pts, 0.02) * 0.012, 0.0100, 5, af.normal(pts, 0.02), ref=K.CORD)
    for s in (0, math.pi):  # lacets croisés, devant et derrière
        for k in range(4):
            y = -0.515 - 0.021 * k
            tilt = 0.34 if k % 2 else -0.34
            P = [af.around(y, s - tilt, (0, 0.004)), af.around(y - 0.012, s, (0, 0.004)), af.around(y - 0.021, s + tilt, (0, 0.004))]
            K.rope(bag, 'corde', [p + af.normal(p, 0.02)[0] * 0.0125 for p in P], 0.0048, n=4, sides=4)
    for tip, out, d in grip['tips']:  # ongles au bout des doigts
        A.nail(nails, 'corne', tip + out * 0.011 - grip['w'] * 0.010, grip['w'] + out * 0.16, out, 0.043, 0.046, 0.46, 0.35, 0.14, 0.60, chip=1.0, rows=4)
    A.nail(nails, 'corne', grip['thumb'] + grip['w'] * 0.014 - grip['d'] * 0.018, grip['d'], grip['w'], 0.050, 0.054, 0.44, 0.30, 0.14, 0.60, rows=4)
    v = L.points(arm_coat)
    s = sleeve(v)
    whole = af.copy()
    whole.d = np.minimum(af.d, am.d)  # peau et mousse : les touffes suivent la plus haute des deux
    rim = v[(s > -0.2) & (s < 1.0) & (v[:, 1] < 0.06)]
    K.tufts(hang, 'frange_mousse', whole, K.pick(rim, 24, 0.040, 3), 0.075, 0.095, 5, seed=3, rows=2, puff=0.013, lift=0.008, jag=0.55)
    K.tufts(hang, 'frange_lichen', whole, K.pick(rim, 14, 0.060, 4), 0.050, 0.150, 5, seed=4, rows=3, puff=0.012, lift=0.012, jag=0.45)
    for k, y in enumerate((0.075, 0.025, -0.030)):
        K.fringe(hang, 'frange_mousse', whole, K.ring(whole, y, 30, center=(0, 0.0)), 0.080, 0.026, rows=2, puff=0.015, lift=0.008, jag=0.5, seed=9 + k, closed=True)
    ring = K.ring(af, -0.604, 24, center=(0, 0.004))
    K.fringe(hang, 'frange_mousse', af, ring + af.normal(ring, 0.02) * 0.014, 0.040, 0.020, rows=2, puff=0.008, jag=0.45, seed=5, closed=True)
    bras = [arm, arm_coat] + bag.objects('equip_bras', 50) + nails.objects('ongles_bras', 70) + hang.objects('pend_bras', 80, fix=False)

    # --- Jambes -----------------------------------------------------------------
    print('jambes', flush=True)
    lf = L.Field(L.ticks(-0.21, 0.21, 0.0042 * STEP), L.ticks(-0.72, 0.18, 0.0042 * STEP), L.ticks(-0.36, 0.20, 0.0042 * STEP))
    toes = A.foot(lf)
    for k in range(3):
        lf.stroke(lf.line([(-0.06, -0.285 - 0.026 * k, -0.13), (0, -0.278 - 0.026 * k, -0.16), (0.06, -0.285 - 0.026 * k, -0.13)], 10), 0.008, 0.0034, 0.002, seed=k)
        lf.stroke(lf.line([(-0.07, -0.590 - 0.016 * k, -0.045), (0, -0.585 - 0.016 * k, -0.075), (0.07, -0.590 - 0.016 * k, -0.045)], 10), 0.007, 0.0026, 0.0015, seed=k + 4)
    lf.push(lambda p, n: 0.0026 * L.fbm(p, 20, 3, 5))
    leg = lf.object('peau_jambe', 'derme_jambe', 2100, lambda p: np.where((p[:, 1] < -0.58), 0.6, 1.0))
    L.cull(leg, lambda p: p[:, 1] > 0.05)
    bag, hang, nails = L.Kitbag(), L.Kitbag(), L.Kitbag()
    for at_, r in toes:
        A.nail(nails, 'corne', at_ + (0, r * 0.62, 0.012), (0, -0.30, -1), (0, 1, -0.2), r * 1.75, 0.050, 0.34, 0.30, 0.18, 0.60, chip=1.0, rows=4)
    K.coil(bag, 'racine', lf, -0.420, -0.575, 2.6, 0.0125, center=(0, 0.02), sides=5, n=34)
    K.coil(bag, 'racine', lf, -0.555, -0.440, 1.4, 0.0090, center=(0, 0.02), sides=5, n=18, seed=5)
    knee = [lf.around(-0.245 - 0.014 * abs(k), k * 0.26, (0, -0.02)) for k in range(-4, 5)]
    K.fringe(hang, 'frange_mousse', lf, knee, [0.05, 0.075, 0.085, 0.075, 0.05], 0.020, rows=2, puff=0.010, jag=0.5, seed=6)
    ring = K.ring(lf, -0.415, 24, center=(0, 0.02))
    K.fringe(hang, 'frange_mousse', lf, ring, 0.055, 0.024, rows=2, puff=0.010, jag=0.45, seed=8, closed=True)
    jambe = [leg] + bag.objects('equip_jambe', 50) + nails.objects('ongles_jambe', 70) + hang.objects('pend_jambe', 80, fix=False)

    # --- Matières ---------------------------------------------------------------
    fine = []  # rides fines, seulement peintes
    for s in (-1, 1):
        for k in range(5):
            fine.append((skin.line([hd.at(s * (0.045 + 0.004 * k), -0.040 - 0.008 * k, 0.21), hd.at(s * 0.085, -0.054 - 0.009 * k, 0.21), hd.at(s * (0.128 - 0.002 * k), -0.044 - 0.010 * k, 0.16)], 14), 0.0024, 0.0009))
            fine.append((skin.line([hd.at(s * (0.128 + 0.004 * k), -0.080 - 0.020 * k, 0.16), hd.at(s * (0.150 + 0.003 * k), -0.110 - 0.022 * k, 0.11), hd.at(s * (0.170 + 0.001 * k), -0.130 - 0.026 * k, 0.05)], 14), 0.0026, 0.0009))
        for k in range(7):
            fine.append((skin.line([hd.at(s * (0.018 + 0.018 * k), 0.052 + 0.004 * k, 0.23), hd.at(s * (0.020 + 0.0195 * k), 0.082 + 0.004 * k, 0.20)], 8), 0.0022, 0.0008))
    wart_at = np.array([c for c, _, _ in warts], F)
    lips = [hd.pts([(-0.130, -0.192, 0.126), (-0.086, -0.200, 0.226), (-0.02, -0.204, 0.272), (0.05, -0.200, 0.256), (0.090, -0.197, 0.224), (0.130, -0.190, 0.126)]),
            hd.pts([(-0.128, -0.160, 0.126), (-0.080, -0.146, 0.214), (0, -0.140, 0.256), (0.080, -0.146, 0.214), (0.128, -0.160, 0.126)])]

    def face_paint(t, c):
        rosy, wine = (168, 96, 74), (104, 58, 56)
        c = A.tone(c, t, hd.at(0, -0.100, 0.345), (0.080, 0.080, 0.085), rosy, 0.58)
        c = A.tone(c, t, hd.at(0, -0.03, 0.27), (0.045, 0.06, 0.05), rosy, 0.26)
        for s in (-1, 1):
            c = A.tone(c, t, hd.at(s * 0.130, -0.055, 0.17), (0.060, 0.045, 0.06), rosy, 0.40)
            c = A.tone(c, t, hd.at(s * 0.330, 0.0, -0.05), (0.16, 0.11, 0.10), (150, 88, 68), 0.52)
            c = A.tone(c, t, hd.at(s * 0.081, -0.004, 0.190), (0.052, 0.034, 0.05), wine, 0.62)
            c = A.tone(c, t, hd.at(s * 0.081, -0.048, 0.205), (0.050, 0.022, 0.04), (104, 74, 78), 0.50)
        lip = np.minimum(L.seg_dist(t.P, lips[0])[0], L.seg_dist(t.P, lips[1])[0])
        c = L.mix(c, (126, 70, 62), L.step(0.030, 0.014, lip) * 0.68)
        mouth = np.linalg.norm((t.P - hd.at(0, -0.172, 0.165).astype(F)) / np.array([0.125, 0.034, 0.092], F), axis=1)
        return L.mix(c, (58, 18, 18), L.step(1.02, 0.80, mouth))

    def derme(t):
        c, h = A.hide(t, **SKIN, blotch=0.55, belly=(0.82, 1.24, (160, 138, 102), 0.58))
        c = face_paint(t, c)
        chest = L.step(1.0, 1.25, t.P[:, 1]) * L.step(0.10, 0.22, np.abs(t.P[:, 0]))
        c, h = A.veins(t, c, h, 5, 1.0, chest * 0.6)
        c, h = A.lines(t, c, h, fine)
        c, h = A.scar(t, c, h, skin.line([(0.30, 1.10, -0.25), (0.22, 1.00, -0.36), (0.17, 0.92, -0.40)], 20), 0.0060, stitches=0.030)
        c, h = A.scar(t, c, h, skin.line([hd.at(-0.060, 0.110, 0.19), hd.at(-0.092, 0.050, 0.21), hd.at(-0.118, -0.050, 0.18)], 20), 0.0045)
        near = np.full(len(t), 9.0, F)
        for w in wart_at:
            near = np.minimum(near, ((t.P - w) ** 2).sum(1))
        c = L.mix(c, (126, 90, 66), L.step(0.017, 0.006, np.sqrt(near)) * 0.50)
        c, h = M.mossy(t, c, h, (74, 94, 36), L.step(-0.10, 0.06, t.P[:, 2]) * 0.55 - 0.18, 71, up=0.30)
        # l'ombre des coussins de mousse sur la peau, au bord du manteau
        c = L.mix(c, np.asarray((52, 52, 28), F), L.step(-1.6, 0.0, mantle(t.P)) * 0.45)
        return c, h

    def derme_membre(t):
        c, h = A.hide(t, **SKIN, blotch=0.60, seed=3)
        c, h = A.veins(t, c, h, 9, 1.1, L.step(-0.30, -0.45, t.P[:, 1]) * 0.7)
        c = L.mix(c, (150, 100, 80), L.step(-0.70, -0.80, t.P[:, 1]) * 0.34)
        return M.mossy(t, c, h, (74, 94, 36), -0.02, 75, up=0.25)

    def derme_bras(t):
        c, h = derme_membre(t)
        # brassard peint à l'ocre, à demi effacé : deux filets, une vague et des points
        turn_ = np.arctan2(t.P[:, 0], -t.P[:, 2] + 0.02)
        y = t.P[:, 1] + 0.006 * L.gnoise(t.P * 14, 5)
        wave = np.abs(y + 0.262 - 0.020 * np.sin(7 * turn_))
        dots = np.hypot(((turn_ * 7 / math.tau + 0.25) % 1 - 0.5) * 0.105, y + 0.262 + 0.006)
        ink = np.maximum(L.step(0.0062, 0.0036, np.minimum(np.abs(y + 0.218), np.abs(y + 0.306))), np.maximum(L.step(0.0070, 0.0042, wave), L.step(0.0090, 0.0060, dots)))
        worn = L.step(-0.30, 0.15, L.pmap(lambda p: L.fbm(p, 42, 3, 3), t.P)) * L.step(-0.40, 0.05, L.pmap(lambda p: L.fbm(p, 9, 2, 7), t.P))
        c = L.mix(c, (176, 138, 78), ink * worn * 0.86)
        return M.lichens(t, c, h, (136, 146, 104), 0.16, 17, 41)

    def derme_jambe(t):
        c, h = derme_membre(t)
        mud = L.step(-0.52, -0.69, t.P[:, 1] + 0.10 * L.pmap(lambda p: L.fbm(p, 12, 3, 5), t.P))
        return L.mix(c, (74, 58, 42), mud * 0.70), h

    def roche(t):
        c, h = M.rock(t, (62, 70, 76), (118, 128, 132), 4, 0.7, cell=16)
        d = L.seg_dist(t.P, sp)[0]
        for seg in rays:
            d = np.minimum(d, L.seg_dist(t.P, np.array(seg) @ R.T + at)[0])
        return L.mix(c, np.asarray(RUNE, F) * 1.25, L.step(0.013, 0.002, d) * 0.55), h

    def oeil(t):
        a, th = t.S, t.V * math.tau
        x, y = a * np.cos(th), a * np.sin(th)
        q = np.stack([x * 9, y * 9, x * 0], 1).astype(F)
        c = L.mix((186, 156, 88), (104, 50, 28), L.step(0.28, 0.72, a + 0.06 * L.gnoise(q, 3)))
        red = L.step(0.86, 0.97, L.ridges(np.stack([x * 6, y * 6, x * 0], 1), 1.0, 2, 4)) * L.step(0.34, 0.60, a)
        c = L.mix(c, (140, 36, 18), red * 0.7)
        fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
        ir = L.mix((236, 176, 40), (196, 82, 10), L.step(0.06, 0.34, a + 0.05 * fib)) * (0.90 + 0.34 * fib)[:, None]
        ir = L.mix(ir, (246, 214, 110), L.step(0.13, 0.08, np.abs(a - 0.15)) * L.step(0.1, 0.5, fib) * 0.6)
        c = L.mix(c, ir, L.step(0.375, 0.345, a))
        c = L.mix(c, (40, 16, 6), L.step(0.055, 0.0, np.abs(a - 0.370)) * 0.9)
        pup = np.sqrt((x / 0.200) ** 2 + (y / 0.078) ** 2)
        c = L.mix(c, (6, 4, 2), L.step(1.12, 0.88, pup))
        c = c * (1 - 0.60 * L.step(0.08, 0.46, y))[:, None]
        return L.mix(c, (255, 250, 232), L.step(0.055, 0.035, np.sqrt((x - 0.12) ** 2 + (y - 0.13) ** 2))), np.zeros(len(t), F)

    emblem = np.array(apron[4, 1:4]).mean(0)

    def tablier(t):
        c, h = M.leather(t, (76, 48, 30), (126, 84, 52), width=0.235, seed=8)
        x, y = (t.P[:, 0] - emblem[0]) / 0.062, (t.P[:, 1] - emblem[1]) / 0.066
        r = np.sqrt(x * x + y * y)
        turns = np.abs(((r * 2.6 - np.arctan2(y, x) / math.tau) % 1) - 0.5)  # spirale peinte, comme sur la pierre
        ink = L.step(0.20, 0.30, turns) * L.step(1.06, 0.98, r) * (t.P[:, 2] < 0)
        worn = L.step(-0.35, 0.10, L.pmap(lambda p: L.fbm(p, 55, 3, 3), t.P))
        return L.mix(c, (184, 160, 110), ink * worn * 0.75), h

    recipes = {
        'derme': derme, 'derme_bras': derme_bras, 'derme_jambe': derme_jambe, 'roche_rune': roche, 'lueur_oeil': oeil, 'cuir_tablier': tablier,
        'mousse': lambda t: M.carpet(t, *MOSS, seed=2),
        'ivoire': lambda t: M.ivory(t, (156, 120, 70), (222, 204, 160), 3, rings=0.014),
        'lueur_rune': lambda t: (L.mix((34, 132, 120), (70, 190, 172), L.step(-0.3, 0.4, L.fbm(t.P, 40, 2, 3))), np.zeros(len(t), F)),
        'cuir_sangle': lambda t: M.leather(t, (58, 37, 24), (108, 72, 45), sash_w, seed=2),
        'cuir_ceinture': lambda t: M.leather(t, (46, 30, 21), (90, 60, 39), belt_w, stitch=0.022, seed=4),
        'cuir_bourse': lambda t: M.leather(t, (90, 58, 34), (144, 100, 62), seed=6),
        'cuir_bracelet': lambda t: M.leather(t, (62, 40, 26), (114, 78, 50), 0.115, seed=7),
        'metal_clou': lambda t: M.iron(t, (80, 72, 60), (146, 132, 108), (92, 58, 36), 0.35, 3, 0.4),
        'metal_fer': lambda t: M.iron(t, (70, 66, 62), (120, 114, 106), seed=5),
        'os_crane': lambda t: M.ossuary(t, (160, 142, 104), (214, 200, 166), 3, moss=(84, 104, 44)),
        'derme_queue': lambda t: A.hide(t, **SKIN, seed=6),
        'bois_mort': lambda t: M.bark(t, (96, 88, 76), (164, 156, 138), (50, 42, 34), 12, across=85, along_=6, lichen=(168, 178, 134), moss=(80, 104, 40)),
    }
    swatches = {
        **cap_tiles(),
        'frange_poil': T.Swatch(M.strand_tile((30, 21, 15), (84, 58, 38), (146, 110, 74), 7, 34, gap=0.70), 0.16, 0.24, 1.0, unit=True),
        'fourrure': T.Swatch(fur, 0.36, 0.34, 0.7, v0=-0.17),
        'ecorce_pagne': T.Swatch(strips, 0.30, 0.15, 1.0, v0=-0.075, variants=3),
        'racine': T.Swatch(lambda t: M.bark(t, (74, 56, 40), (128, 102, 74), seed=15, across=120, along_=14, moss=(78, 100, 38)), 0.30, 0.082, 1.0, wrap=True, lie='across'),
        'corne': T.Swatch(lambda t: M.horn(t, (128, 106, 74), (188, 166, 124), 6), 0.052, 0.080, 1.4, v0=-0.040),
        'lueur_bonnet': T.Swatch(M.cap_tile((70, 170, 152), (24, 110, 98), (255, 255, 255), (52, 130, 116), 8, spots=0), 0.07, 0.09, 0.8, unit=True),
        'nervure': T.Swatch(M.flat_tile((90, 70, 34), (126, 132, 58), 3), 0.05, 0.05, 0.7, unit=True),
        'fougere': T.Swatch(M.leaf_tile((40, 66, 24), (108, 134, 50), (150, 164, 88), 4), 0.10, 0.05, 1.3, unit=True),
        'coquille': T.Swatch(M.flat_tile((206, 164, 104), (104, 60, 38), 5, stripes=5), 0.08, 0.06, 1.0, unit=True),
        'limace': T.Swatch(M.flat_tile((96, 80, 62), (150, 128, 100), 6), 0.05, 0.05, 0.7, unit=True),
        'brindille': T.Swatch(M.strand_tile((44, 32, 22), (108, 84, 58), (160, 134, 98), 11, 24, wave=0.06), 0.12, 0.20, 1.0, unit=True),
        'oeuf': T.Swatch(M.speckle_tile((132, 164, 160), (86, 72, 58), 5), 0.05, 0.05, 1.0, unit=True),
    }

    mouth_at = hd.at(0, -0.172, 0.150)

    def regions(ob, p):
        if ob.name == 'peau_corps':
            face = (p[:, 1] > 1.27) & (p[:, 2] < -0.16) & (np.abs(p[:, 0]) < 0.24)
            throat = (((p - mouth_at) / np.array([0.120, 0.036, 0.100])) ** 2).sum(1) < 1
            return np.where(throat, 5, np.where(face, 4, np.where((p[:, 1] > 1.44) & (p[:, 2] < 0.0), 3, np.where(p[:, 2] < 0.02, np.where(p[:, 1] > 1.16, 2, np.where(p[:, 1] > 0.86, 1, 0)), 0))))
        if ob.name == 'mousse_corps':
            return np.where(p[:, 1] > 1.40, 1, 0)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'peau_corps':  # bouche, visage, oreilles et nuque, poitrine, ventre, reste
            return np.array([0.62, 1.12, 1.35, 1.9, 2.4, 0.8])[regions(ob, p)]
        if ob.name.startswith('oeil'):
            return np.full(n, 3.4)
        if ob.name.startswith(('dents', 'lueur')):
            return np.full(n, 2.0)
        if ob.name.startswith(('crane', 'pierre')):
            return np.full(n, 1.7)
        if ob.name == 'mousse_bras':
            return np.full(n, 1.2)
        if ob.name.startswith('mousse'):
            return np.where((p[:, 1] > 1.40) & (p[:, 2] < 0.12), 1.35, 0.80)
        if 'cuir_sangle' in ob.name:
            return np.full(n, 1.3)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    return T.finish({'troll_corps': corps, 'troll_bras': bras, 'troll_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


# =============================================================================
# Gourdin : souche arrachée, racines coupées, pierres prises dans le bois, fer
# =============================================================================

def build_club():
    print('gourdin', flush=True)
    f = L.Field(L.ticks(-0.34, 0.34, 0.0036 * STEP), L.ticks(-0.40, 1.62, 0.0046 * STEP), L.ticks(-0.34, 0.34, 0.0036 * STEP))
    f.path([(0, -0.27, 0), (0, -0.10, 0), (0, 0.16, 0), (0.014, 0.42, 0.006), (0.004, 0.66, -0.012), (-0.004, 0.86, 0)], [0.056, 0.048, 0.050, 0.058, 0.074, 0.104], 0.02, 40)
    f.ell((0.002, -0.285, 0), (0.078, 0.058, 0.074), 0.03)
    f.ell((0, 1.12, 0), (0.168, 0.265, 0.160), 0.06)
    f.ell((0.02, 1.30, 0.01), (0.158, 0.135, 0.150), 0.05)
    r2 = random.Random(8)
    for k in range(13):  # loupes du bois
        a, y = r2.uniform(0, math.tau), r2.uniform(0.86, 1.36)
        s = 0.150 - 0.9 * (y - 1.12) ** 2
        f.ell((math.cos(a) * s, y, math.sin(a) * s), (r2.uniform(0.045, 0.080), r2.uniform(0.045, 0.075), r2.uniform(0.045, 0.080)), 0.035)
    stubs = []
    for k, (a, y, up, ln, r) in enumerate(((0.3, 1.30, 0.55, 0.150, 0.046), (1.5, 1.22, 0.15, 0.140, 0.040), (2.7, 1.33, 0.60, 0.150, 0.050), (3.9, 1.18, 0.05, 0.140, 0.042), (5.1, 1.31, 0.50, 0.145, 0.044), (0.9, 1.41, 1.60, 0.078, 0.044), (3.4, 1.43, 1.90, 0.125, 0.046), (5.6, 1.00, -0.10, 0.125, 0.032), (2.1, 0.98, -0.15, 0.125, 0.030))):
        w = L.unit(np.array([math.cos(a), up, math.sin(a)]))  # racines coupées court
        b = np.array([math.cos(a) * 0.075, y, math.sin(a) * 0.075])
        tip = b + w * ln + np.array([0, 0.012, 0])
        f.path([b, b + w * ln * 0.5 + np.array([0, -0.006, 0]), tip], [r * 1.35, r * 1.05, r * 0.96], 0.030, 12)
        f.shape(lambda X, Y, Z, w=w, tip=tip: (X - F(tip[0])) * F(w[0]) + (Y - F(tip[1])) * F(w[1]) + (Z - F(tip[2])) * F(w[2]), tip - 0.075, tip + 0.075, 0.004, 'keep')
        stubs.append((tip, w, r))
    grain = lambda p, n: 0.0085 * (L.ridges(p + 0.03 * L.gnoise(p * 7, 3)[:, None], np.array([17, 3.2, 17], F), 2, 5) - 0.62) + 0.004 * L.fbm(p, 16, 3, 6)
    f.push(lambda p, n: grain(p, n) * L.step(0.55, 0.85, p[:, 1]) + 0.35 * grain(p, n) * L.step(0.85, 0.55, p[:, 1]))
    stones = []
    for k, (a, y, r) in enumerate(((0.95, 1.12, 0.062), (2.5, 1.10, 0.050), (4.45, 1.05, 0.066), (5.75, 1.20, 0.046))):  # pierres prises dans le bois
        c = f.cast((math.cos(a) * 0.33, y, math.sin(a) * 0.33), (-math.cos(a), 0, -math.sin(a)))
        if c is None:
            continue
        w = np.array([math.cos(a), 0, math.sin(a)])
        c = c - w * r * 0.25
        f.ell(c, (r * 1.02, r * 0.92, r * 1.02), 0.012, None, 'cut')
        s = L.Field(L.ticks(-0.09, 0.09, 0.003 * STEP), L.ticks(-0.09, 0.09, 0.003 * STEP), L.ticks(-0.09, 0.09, 0.003 * STEP))
        s.ell((0, 0, 0), (r, r * 0.9, r), 0.01)
        for j in range(6):
            n = L.unit(np.array([r2.gauss(0, 1), r2.gauss(0, 1), r2.gauss(0, 1)]))
            s.shape(lambda X, Y, Z, n=n, d=r * r2.uniform(0.70, 0.88): X * F(n[0]) + Y * F(n[1]) + Z * F(n[2]) - F(d), (-0.09,) * 3, (0.09,) * 3, 0.006, 'keep')
        s.push(lambda p, n: 0.0014 * L.fbm(p, 40, 3, 7))
        ob = s.object('caillou_%d' % k, 'roche_gourdin', 110)
        stones.append(L.place(ob, c, (0, a, 0.3 * k)))
        # lèvre de bois qui serre la pierre
        u = np.array([-math.sin(a), 0, math.cos(a)])
        ringp = [f.settle(c + w * r * 0.35 + (u * math.cos(b) + np.array([0, 1.0, 0]) * math.sin(b)) * r * 1.12)[0] for b in np.arange(13) / 12 * math.tau]
        f.path(ringp, 0.011, 0.012, 30)
    wood = f.object('bois_gourdin', 'souche', 1880, lambda p: np.where(p[:, 1] > 0.75, 0.8, 1.0))
    bag, studs, hang, veg = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    for y, wd in ((0.755, 0.052), (0.925, 0.058)):  # deux cercles de fer rivetés
        ring = K.smooth_line(K.ring(f, y, 22), 3, True)
        info = K.strap(bag, 'metal_cercle', f, ring, wd, 0.0085, n=18, closed=True, smooth=4, hollow=0.05)
        for p, n, t, b in K.along(info, 0.120, 0.3):
            K.dome(studs, 'metal_pointe', p, n, 0.0100, sides=6, rings=1)
    for k, (a, y, ln) in enumerate(((0.35, 0.84, 0.085), (1.55, 0.85, 0.075), (2.65, 0.84, 0.090), (3.75, 0.85, 0.080), (4.85, 0.84, 0.085), (5.9, 0.85, 0.075), (0.62, 1.22, 0.110), (1.95, 1.28, 0.105), (3.15, 1.25, 0.115), (4.40, 1.29, 0.110))):
        w = np.array([math.cos(a), 0.10, math.sin(a)])  # clous de charpentier forgés, à quatre pans
        c = f.cast((math.cos(a) * 0.33, y, math.sin(a) * 0.33), (-math.cos(a), 0, -math.sin(a)))
        if c is None:
            continue
        K.spike(studs, 'metal_pointe', c, w + 0.35 * f.normal(c, 0.03)[0], 0.0165, ln, sides=4, collar=False)
        n = f.normal(c, 0.02)[0].astype(float)
        K.dome(studs, 'metal_pointe', c + n * 0.001, n, 0.026, 0.22, 6, 1, 0.3, 1.12)
    grip_y = np.linspace(-0.240, 0.335, 24)
    line = np.array([(np.interp(y, [0.16, 0.42], [0, 0.012]), y, np.interp(y, [0.16, 0.42], [0, 0.005])) for y in grip_y])
    around = [max(float(np.linalg.norm((f.around(y, a, tuple(c[[0, 2]])) - c)[[0, 2]])) for a in np.arange(8) / 8 * math.tau) for y, c in zip(grip_y, line)]
    L.tube(bag, 'cuir_laniere', line, np.array(around) + 0.0045 + 0.0016 * (np.arange(24) % 2), 9, caps=False)
    for y, turns in ((0.355, 2.2), (0.600, 3.2)):
        K.coil(bag, 'corde', f, y, y + 0.022 * turns, turns, 0.0100, n=int(turns * 11), sides=4, ref=K.CORD)
    # mousse sur un côté de la tête, avec sa frange, un polypore et des champignons
    def patch(p):
        return (p[:, 0] * 0.55 + p[:, 2] * 0.75 + (p[:, 1] - 1.16) * 0.30 - 0.078) / 0.030 + 1.6 * L.fbm(p, 9, 3, 15) - 8 * L.step(0.98, 0.94, p[:, 1])
    m, soft = f.copy(), f.copy()
    m.push(lambda p, n: np.where(patch(p) > 0, (0.010 + 0.018 * np.clip(1 - 1.1 * L.cells(p, 15, 4)[0], 0, 1) ** 0.7) * L.step(0, 1.2, patch(p)), 0) - 0.020 * L.step(0.25, -0.4, patch(p)), band=0.05)
    soft.push(lambda p, n: 0.019 * L.step(0, 1.6, patch(p)) + 0.005 * L.fbm(p, 12, 2, 9) - 0.022 * L.step(0.25, -0.4, patch(p)), band=0.05)
    moss = soft.object('mousse_gourdin', 'mousse', 900, detail=m)  # maille ronde, coussins peints
    gross = f.copy()
    gross.d = np.minimum(f.d, soft.d)  # bois et mousse : les touffes suivent le plus haut des deux
    L.cull(moss, lambda p: (f.value(p) < 0.0005) | (patch(p) < -0.25))
    v = L.points(moss)
    s = patch(v)
    K.DOWN = -HELD_UP  # tenu presque couché : la mousse pend vers le sol
    K.tufts(hang, 'frange_mousse', gross, K.pick(v[(s > -0.2) & (s < 1.0)], 34, 0.034, 3), 0.066, 0.080, 5, seed=3, rows=2, puff=0.013, lift=0.007, jag=0.55)
    K.tufts(hang, 'frange_mousse', gross, K.pick(v[s >= 1.0], 40, 0.038, 6), 0.070, 0.070, 5, seed=7, rows=2, puff=0.015, lift=0.007, jag=0.50)
    for k, (a, y, r, hi) in enumerate(((1.05, 1.32, 0.030, 0.050), (0.80, 1.36, 0.024, 0.040), (1.30, 1.36, 0.020, 0.034), (1.02, 1.40, 0.018, 0.034))):
        c = soft.cast((math.cos(a) * 0.33, y, math.sin(a) * 0.33), (-math.cos(a), 0, -math.sin(a)))
        if c is not None:
            n = soft.normal(c, 0.02)[0].astype(float)
            K.cap(veg, 'chapeau', 'pied', c - n * 0.006, n, hi, r, seed=k + 3, sides=9, small=k > 0)
    wreath = [wood, moss] + stones + bag.objects('fer', 50) + studs.objects('pointes', 40) + veg.objects('champignons', 60) + hang.objects('pend_gourdin', 80, fix=False)

    def souche(t):
        """Bois de racine : fibres en long, fentes, coupes à cernes pâles."""
        c, h = M.timber(t, (72, 52, 36), (142, 110, 76), 5, axis=1, rings=60, crack=1.0)
        c = L.mix(c, (116, 104, 88), L.step(0.05, 0.4, L.pmap(lambda p: L.fbm(p, 6, 3, 8), t.P)) * 0.5)
        q = t.P + 0.010 * np.stack([L.pmap(lambda p, k=k: L.gnoise(p * 11, 40 + k), t.P) for k in range(3)], 1)
        plate = L.pmap(lambda p: L.fbm(p, np.array([46, 11, 46], F), 3, 45), q)   # écorce : plaques longues, fentes noires
        crack = L.step(0.64, 0.88, L.pmap(lambda p: L.ridges(p, np.array([27, 4.6, 27], F), 2, 44), q))
        c = L.mix(c * (0.94 + 0.42 * plate)[:, None], (32, 23, 16), crack * 0.82)
        h = h - 0.0032 * crack + 0.0011 * plate
        for tip, w, r in stubs:
            q = t.P - tip.astype(F)
            along = q @ w.astype(F)
            rad = np.linalg.norm(q - along[:, None] * w.astype(F), axis=1)
            on = (np.abs(along) < 0.010) * (rad < r * 1.35) * L.step(0.55, 0.8, (t.N * w.astype(F)).sum(1))
            wave = rad + 0.0022 * L.gnoise(t.P * 60, 6)
            ringed = 0.5 + 0.5 * np.sin(wave * 1150)
            cut = L.mix((150, 114, 74), (196, 164, 118), ringed) * (1 - 0.35 * L.step(r * 0.72, r * 0.98, rad))[:, None]
            split = L.step(0.90, 0.98, L.ridges(np.stack([np.arctan2(q @ np.cross(w, [0, 1, 0.1]), q[:, 1]) * 2.2, rad * 8, rad * 0], 1).astype(F), 1.0, 1, 3))
            c = L.mix(c, cut * (1 - 0.5 * split)[:, None], on * 0.92)
            h = h - 0.001 * split * on
        c, h = M.lichens(t, c, h, (158, 166, 128), 0.22, 24, 19)
        return M.mossy(t, c, h, (76, 98, 38), 0.05, 23, up=0.45)

    def laniere(t):
        """Lanière de cuir enroulée en biais, chaque tour recouvre un peu le précédent."""
        c, h = M.leather(t, (60, 40, 27), (112, 78, 50), seed=12)
        ph = (t.S / 0.031 + t.V / 0.34) % 1
        lap = L.step(0.0, 0.10, ph) * (1 - 0.35 * L.step(0.55, 1.0, ph))
        c = c * (0.42 + 0.58 * lap)[:, None]
        return L.mix(c, (150, 112, 76), np.exp(-(((ph - 0.13) / 0.035) ** 2)) * 0.45), h + 0.0030 * lap

    recipes = {
        'souche': souche, 'mousse': lambda t: M.carpet(t, *MOSS, seed=5, up=HELD_UP, drawn=0.50),
        'roche_gourdin': lambda t: M.rock(t, (74, 76, 74), (132, 130, 122), 6, 0.8, cell=9, deep=0.6),
        'metal_cercle': lambda t: M.iron(t, (68, 64, 60), (114, 108, 100), seed=7, amount=0.6),
        'metal_pointe': lambda t: M.iron(t, (76, 72, 68), (134, 128, 120), seed=8, amount=0.45, dents=0.5),
    }
    swatches = {**cap_tiles(), 'cuir_laniere': T.Swatch(laniere, 0.60, 0.36, 1.2)}
    K.DOWN = np.array([0.0, -1.0, 0.0])
    density = lambda ob, p: np.full(len(p), 1.5 if ob.name.startswith('caillou') else 1.0)
    return T.finish({'massue_troll': wreath}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, swatches, density=density, up=HELD_UP, lay=((1, 0, 0), (0, 0, 1), (0, -1, 0)), **QUALITY)


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        build_body()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_club()
