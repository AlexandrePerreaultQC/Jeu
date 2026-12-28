"""Troll n° 2 d'Opus : le Naufrageur.

Troll des grottes marines. Il attire les navires sur les récifs avec une lanterne pendue à l'étrave
volée qu'il porte sur le dos, coque comprise. Peau d'ardoise mouillée, ventre pâle de phoque, gueule
de loup de mer, nageoires, balanes, étoiles de mer ; voile rayée en pagne, boucliers peints, et pour
massue une figure de proue arrachée.

python opus_2.py <copie du jeu> <dossier de sortie> [brouillon] [corps|arme]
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
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT and not FACE else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=24)
if L.LIGHT:
    QUALITY = dict(size=1024, samples=24)
rnd = random.Random(22)
SLATE = dict(low=(32, 40, 44), high=(76, 88, 90), warm=(82, 76, 66), cool=(38, 60, 64))
PALE = (112, 105, 88)
SKIN = 'metal_derme'  # « metal » : la peau brille un peu, comme mouillée
HELD_UP = np.array([0.0, math.sin(0.5), math.cos(0.5)])
FLESH = {name: (0.88, 1.02, 1.05) for name in (SKIN, SKIN + '_bras', SKIN + '_jambe', SKIN + '_barbillon')}


def sea_tiles():
    """Échantillons communs au corps et à la massue."""
    return {
        'corde': T.Swatch(lambda t: M.cord(t, (54, 44, 30), (136, 116, 82), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.5, wrap=True, lie='across'),
        'frange_varech': T.Swatch(M.strand_tile((24, 22, 14), (66, 56, 28), (104, 90, 46), 8, 26, wave=0.05, gap=0.60, speck=0.3), 0.20, 0.26, 1.1, unit=True),
        'varech': T.Swatch(M.kelp_tile((38, 34, 18), (84, 72, 34), (146, 112, 52), 4), 0.24, 0.048, 1.25, unit=True),
        'laitue': T.Swatch(M.kelp_tile((26, 38, 22), (58, 78, 42), (118, 130, 70), 7), 0.16, 0.048, 1.1, unit=True),
        'balane': T.Swatch(M.barnacle_tile((158, 150, 130), (98, 90, 78), (38, 34, 34)), 0.05, 0.13, 1.3, unit=True),
        'etoile': T.Swatch(M.cap_tile((206, 116, 46), (168, 66, 30), (232, 184, 120), (150, 60, 30), 4, spots=0.75), 0.07, 0.14, 1.3, unit=True),
        'moule': T.Swatch(M.flat_tile((58, 62, 84), (26, 28, 42), 5, stripes=6), 0.05, 0.05, 1.0, unit=True),
        'liege': T.Swatch(M.cork_tile((84, 58, 36), (150, 112, 72), 3), 0.055, 0.10, 1.1, unit=True),
    }


def braid(s, v, period, amp, wide, strands=3):
    """Tresse gravée : hauteur (0 à 1) des rubans qui se croisent, le long de s, autour de v = 0."""
    best = np.zeros(len(s), F)
    for i in range(strands):
        phase = s * math.tau / period + math.tau * i / strands
        d = np.abs(v - amp * np.sin(phase)) / wide
        up = np.sqrt(np.clip(1 - d * d, 0, 1)) * (0.80 + 0.20 * np.sin(2 * phase))
        best = np.maximum(best, up * (d < 1))
    return best


# =============================================================================
# Corps
# =============================================================================

def body():
    f = L.Field(L.ticks(-0.70, 0.70, 0.0056 * STEP, (-0.30, 0.30, 0.0027 * STEP)),
                L.ticks(0.52, 1.80, 0.0056 * STEP, (1.20, 1.74, 0.0027 * STEP)),
                L.ticks(-0.72, 0.46, 0.0056 * STEP, (-0.68, -0.06, 0.0027 * STEP)))
    f.ell((0, 0.74, 0.0), (0.280, 0.165, 0.220), 0.05)
    f.ell((0, 0.905, -0.015), (0.292, 0.200, 0.228), 0.06)
    f.ell((0, 1.165, 0.015), (0.390, 0.285, 0.272), 0.06)
    f.ell((0.300, 1.130, 0.065), (0.128, 0.235, 0.165), 0.05, both=True)     # dorsaux en V
    f.ell((0.405, 1.375, 0.010), (0.190, 0.150, 0.185), 0.05, both=True)
    f.ell((0, 1.430, 0.080), (0.345, 0.165, 0.220), 0.06)
    f.ell((0, 1.400, -0.100), (0.200, 0.150, 0.170), 0.06)
    f.ell((0.172, 1.238, -0.190), (0.176, 0.104, 0.098), 0.028, (0.10, 0.28, -0.10), both=True)  # pectoraux
    for k in range(3):                                                        # abdominaux
        y, z = 1.062 - 0.088 * k, -0.225 + 0.006 * k
        f.ell((0.064, y, z), (0.060, 0.046, 0.040), 0.018, (0, 0.12, 0), both=True)
    f.path([(0.175, 1.080, -0.205), (0.190, 0.960, -0.195), (0.150, 0.840, -0.200)], [0.050, 0.056, 0.040], 0.030, 14, both=True)
    f.path([(0.050, 1.345, -0.262), (0.20, 1.385, -0.215), (0.37, 1.440, -0.100)], [0.021, 0.026, 0.024], 0.040, 16, both=True)
    f.ell((0, 0.858, -0.232), (0.013, 0.020, 0.024), 0.022, None, 'cut')
    f.stroke(f.line([(0, 1.175, -0.29), (0, 1.03, -0.27), (0, 0.88, -0.25)], 20), 0.014, 0.0060, 0.002, taper=0.4)
    f.stroke(f.line([(0, 1.330, -0.28), (0, 1.25, -0.29), (0, 1.18, -0.28)], 16), 0.018, 0.0070, 0.002, taper=0.4)
    for s in (-1, 1):
        f.stroke(f.line([(s * 0.03, 1.150, -0.29), (s * 0.15, 1.125, -0.28), (s * 0.29, 1.165, -0.20)], 18), 0.022, 0.0070, 0.003, wobble=0.004)
        for k in range(4):                                                    # côtes
            f.stroke(f.line([(s * 0.245, 1.105 - 0.052 * k, -0.20), (s * 0.315, 1.080 - 0.052 * k, -0.115), (s * 0.365, 1.090 - 0.050 * k, 0.0)], 14), 0.016, 0.0036, 0.0016, wobble=0.003, seed=k)
    return f


def head(f):
    """Tête large et plate, mâchoire du bas en avant, crocs de loup de mer."""
    h = A.Local(f, (0, 1.505, -0.235), pitch=0.03)
    h.ell((0, 0.030, -0.02), (0.194, 0.122, 0.198), 0.04)
    h.ell((0, 0.030, 0.105), (0.166, 0.080, 0.092), 0.04)
    h.path([(-0.180, -0.060, -0.02), (-0.176, -0.140, 0.09), (-0.106, -0.190, 0.222), (0, -0.200, 0.274), (0.106, -0.190, 0.222), (0.176, -0.140, 0.09), (0.180, -0.060, -0.02)], [0.055, 0.066, 0.058, 0.056, 0.058, 0.066, 0.055], 0.04, 30)
    h.ell((0, -0.170, 0.080), (0.158, 0.090, 0.165), 0.05)
    h.ell((0, -0.060, 0.160), (0.130, 0.060, 0.098), 0.035)
    h.ell((0.154, -0.034, 0.108), (0.054, 0.034, 0.060), 0.026, (0, -0.5, 0.28), both=True)      # pommettes
    h.ell((0.196, 0.062, 0.060), (0.034, 0.040, 0.060), 0.030, None, 'cut', both=True)            # tempes creuses
    h.path([(-0.194, 0.020, 0.070), (-0.128, 0.074, 0.170), (-0.050, 0.040, 0.216), (0, 0.026, 0.214), (0.050, 0.040, 0.216), (0.128, 0.074, 0.170), (0.194, 0.020, 0.070)], [0.026, 0.045, 0.038, 0.028, 0.038, 0.045, 0.026], 0.018, 40)
    h.ell((0.100, -0.006, 0.206), (0.052, 0.029, 0.042), 0.018, None, 'cut', both=True)
    A.eye_hole(h, 0.098, 0.000, 0.145, 0.0310, wide=1.04, tall=0.46, slant=0.32, droop=0.08)
    # nez cassé, écrasé, narines fendues
    h.path([(0, 0.030, 0.205), (0.010, 0.002, 0.250), (-0.003, -0.028, 0.280)], [0.025, 0.034, 0.038], 0.018, 18)
    h.ell((-0.002, -0.036, 0.274), (0.060, 0.039, 0.044), 0.016)
    h.ell((0.055, -0.042, 0.256), (0.038, 0.030, 0.042), 0.010, (0, 0.2, 0.2), both=True)
    h.path([(0.024, -0.070, 0.302), (0.046, -0.056, 0.300), (0.068, -0.030, 0.284), (0.078, -0.014, 0.262)], [0.0095, 0.0135, 0.0095, 0.004], 0.006, 14, 'cut', both=True)
    # gueule : large, entrouverte, coins tombants
    h.path([(-0.182, -0.130, 0.066), (-0.124, -0.104, 0.188), (-0.055, -0.096, 0.258), (0, -0.095, 0.272), (0.055, -0.096, 0.258), (0.124, -0.104, 0.188), (0.182, -0.130, 0.066)], [0.007, 0.021, 0.026, 0.027, 0.026, 0.021, 0.007], 0.007, 40, 'cut')
    h.ell((0, -0.106, 0.158), (0.128, 0.036, 0.107), 0.01, None, 'cut')
    h.path([(-0.178, -0.108, 0.080), (-0.120, -0.078, 0.202), (-0.052, -0.067, 0.260), (0, -0.064, 0.272), (0.052, -0.067, 0.260), (0.120, -0.078, 0.202), (0.178, -0.108, 0.080)], [0.010, 0.014, 0.016, 0.016, 0.016, 0.014, 0.010], 0.010, 40)
    h.path([(-0.184, -0.146, 0.082), (-0.124, -0.134, 0.212), (-0.050, -0.131, 0.286), (0.02, -0.130, 0.298), (0.062, -0.131, 0.280), (0.124, -0.134, 0.212), (0.184, -0.146, 0.082)], [0.012, 0.021, 0.025, 0.026, 0.025, 0.021, 0.012], 0.010, 40)
    h.ell((0.028, -0.218, 0.268), (0.036, 0.034, 0.034), 0.014, None, both=True)                   # menton fendu
    # ouïes : volet osseux derrière la mâchoire, puis les fentes
    h.path([(0.184, 0.010, -0.050), (0.204, -0.050, -0.070), (0.202, -0.115, -0.060), (0.176, -0.168, -0.030)], [0.010, 0.017, 0.018, 0.010], 0.014, 16, both=True)
    # plis : museau, sous les yeux, front, joues, commissures, lèvres
    for k in range(4):
        h.stroke([(0.046, 0.014 - 0.012 * k, 0.228), (0.002, 0.002 - 0.012 * k, 0.268), (-0.046, 0.014 - 0.012 * k, 0.228)], 0.0062, 0.0044, 0.0018, wobble=0.002, seed=k)
    for k in range(3):
        h.stroke([(0.060, -0.014 - 0.013 * k, 0.225), (0.096, -0.032 - 0.013 * k, 0.207), (0.150, -0.022 - 0.014 * k, 0.150)], 0.0072, 0.0050, 0.0020, both=True)
    for k, (y, w) in enumerate(((0.098, 0.140), (0.120, 0.122), (0.139, 0.092))):
        h.stroke([(x * w, y - 0.020 * x * x - 0.010 * math.exp(-(x * 3) ** 2), 0.15) for x in np.linspace(-1, 1, 9)], 0.0110, 0.0056, 0.0030, wobble=0.004, seed=k)
    h.stroke([(0.013, 0.022, 0.240), (0.018, 0.056, 0.236), (0.010, 0.088, 0.205)], 0.0080, 0.0080, 0.002, both=True)
    h.stroke([(0.086, -0.052, 0.252), (0.134, -0.076, 0.204), (0.178, -0.118, 0.120), (0.186, -0.160, 0.066)], 0.0115, 0.0086, 0.0030, both=True)
    h.stroke([(0.112, -0.052, 0.225), (0.156, -0.080, 0.166), (0.190, -0.118, 0.085)], 0.0085, 0.0056, 0.0022, both=True)
    h.stroke([(0.148, -0.060, 0.170), (0.180, -0.085, 0.105), (0.198, -0.112, 0.040)], 0.0080, 0.0050, 0.0022, both=True)
    for k in range(4):
        h.stroke([(0.146 + 0.008 * k, -0.156 - 0.013 * k, 0.160 - 0.02 * k), (0.182, -0.170 - 0.017 * k, 0.076 - 0.02 * k), (0.188, -0.150 - 0.014 * k, -0.01 - 0.02 * k)], 0.0078, 0.0048, 0.0020, both=True)
    for x in (-0.090, -0.062, -0.034, -0.008, 0.018, 0.046, 0.074, 0.100):
        z = 0.302 - 5.4 * x * x
        h.stroke([(x, -0.112, z + 0.012), (x * 1.03, -0.136, z + 0.016), (x * 1.06, -0.160, z)], 0.0054, 0.0024, 0.0012)
    h.stroke([(0, -0.186, 0.302), (0, -0.218, 0.307), (0, -0.248, 0.280)], 0.0100, 0.0080, 0.0016)
    h.stroke([(-0.084, -0.164, 0.268), (0, -0.174, 0.302), (0.084, -0.164, 0.268)], 0.0110, 0.0066, 0.0022)
    # pores en ligne des poissons, au-dessus de l'arcade et le long de la mâchoire ; bosses
    pits = [(x, 0.112 - 0.9 * x * x, 0.170 - 1.2 * x * x, 0.0058, -0.0042) for x in (0.030, 0.058, 0.086, 0.113, 0.138)]
    pits += [(0.060 + 0.030 * k, -0.196 + 0.006 * k, 0.262 - 0.042 * k, 0.0064, -0.0046) for k in range(5)]
    h.lumps(pits, both=True)
    h.lumps([(-0.130, -0.156, 0.18, 0.012, 0.008), (-0.118, -0.178, 0.185, 0.009, 0.006), (0.112, -0.052, 0.20, 0.010, 0.007), (0.034, 0.090, 0.18, 0.011, 0.007), (-0.074, 0.114, 0.15, 0.009, 0.006), (0.012, -0.018, 0.31, 0.009, 0.006), (-0.030, -0.028, 0.31, 0.007, 0.005), (0.150, -0.156, 0.14, 0.010, 0.007), (0.076, -0.182, 0.24, 0.009, 0.006)])
    return h


def wet(t, seed=0, blotch=0.5, pale=None):
    """Peau d'ardoise mouillée, robe de phoque léopard ; pale(t, bruit) : part claire (ventre)."""
    c, h = A.hide(t, **SLATE, blotch=blotch, seed=seed, scale=1.0, fold=0.80, dirt=(0.58, 0.58, 0.62))
    P = t.P
    n = L.pmap(lambda p: L.fbm(p, 9, 3, seed + 61), P)
    w = np.zeros(len(t), F) if pale is None else pale(t, n)
    lum = (c.mean(1, keepdims=True) / 63.0).clip(0.6, 1.5)
    c = L.mix(c, L.mix(PALE, (122, 122, 110), L.step(-0.3, 0.4, n)) * (0.55 + 0.45 * lum), w)
    c = M.leopard(t, c, n, pale=w, seed=seed + 70)
    drip = L.pmap(lambda p: L.gnoise(p, seed + 65), P * np.array([46, 3.2, 46], F)) + 0.5 * n
    c = L.mix(c, c * (0.70, 0.76, 0.80), L.step(-0.42, -0.75, drip) * 0.55)
    return c, h


def keel(y):
    """Recul de l'étrave (z) à la hauteur y."""
    return np.interp(y, [0.80, 0.95, 1.15, 1.35, 1.55, 1.72], [0.350, 0.430, 0.480, 0.475, 0.420, 0.330])


REACH = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
ACROSS = np.array([0.014, 0.135, 0.255, 0.350, 0.415])   # demi-largeur de la coque
DEPTH = np.array([0.0, 0.048, 0.118, 0.215, 0.330])      # ce qu'elle avance vers les flancs


def gather(bag, more):
    """Verse un sac de pièces dans un autre."""
    for mat, (vs, fs, us, gs) in more.parts.items():
        v, f, u, g = bag.parts.setdefault(mat, ([], [], [], []))
        off = sum(len(x) for x in v)
        v.extend(vs)
        f.extend(tuple(off + i for i in face) for face in fs)
        u.extend(us)
        g.extend(gs)


def build_body():
    print('volume du corps', flush=True)
    skin = body()
    hd = head(skin)
    skin.push(lambda p, n: 0.0026 * L.fbm(p, 19, 3, 3))
    for s in (-1, 1):  # ouïes : quatre fentes derrière le volet
        for k in range(4):
            skin.stroke(skin.line([(s * (0.232 + 0.012 * k), 1.500 - 0.010 * k, -0.150 + 0.026 * k), (s * (0.262 + 0.016 * k), 1.440 - 0.014 * k, -0.165 + 0.026 * k), (s * (0.250 + 0.020 * k), 1.375 - 0.016 * k, -0.190 + 0.026 * k)], 14), 0.0100, 0.0095, 0.0045, taper=0.5)

    def torso_weight(p):
        face = (p[:, 1] > 1.25) & (p[:, 2] < -0.18) & (np.abs(p[:, 0]) < 0.24)
        return np.where(face, 0.34, np.where((p[:, 1] > 1.40) & (p[:, 2] < -0.05), 0.65, 1.0))

    torso = skin.object('peau_corps', SKIN, 10400, torso_weight)
    L.cull(torso, lambda p: ((p[:, 1] < 0.74) & (np.abs(p[:, 0]) < 0.9)) | ((p[:, 2] > 0.21) & (p[:, 1] > 0.90) & (p[:, 1] < 1.42) & (np.abs(p[:, 0]) < 0.26)))
    if FACE:
        L.cull(torso, lambda p: p[:, 1] < 1.22)

    # --- Yeux, crocs, barbillons, nageoires ------------------------------------
    bag, teeth, web = L.Kitbag(), L.Kitbag(), L.Kitbag()
    for s in (-1, 1):
        A.eyeball(bag, 'lueur_oeil', hd.at(s * 0.098, 0.000, 0.145), hd.R @ np.array([s * 0.10 + 0.05, -0.08, -1.0]), 0.0312, rings=6, sides=14)
    eyes = bag.objects('oeil', 85)
    r3 = random.Random(5)
    for x, r, up in ((-0.150, 0.0100, 0.030), (-0.126, 0.0120, 0.050), (-0.102, 0.0110, 0.034), (-0.072, 0.0195, 0.098), (-0.040, 0.0115, 0.030), (-0.014, 0.0125, 0.042), (0.016, 0.0120, 0.028), (0.040, 0.0110, 0.038), (0.068, 0.0185, 0.080), (0.098, 0.0110, 0.032), (0.122, 0.0125, 0.048), (0.148, 0.0100, 0.028)):
        f0 = 0.284 - 7.2 * x * x
        big = up > 0.07
        A.tooth(teeth, 'ivoire', hd.at(x, -0.140, f0 - 0.012), hd.at(x * (1.16 if big else 1.02) + r3.uniform(-0.005, 0.005), -0.134 + up, f0 + (0.026 if big else 0.010 - up * 0.10)), r, flat=0.82, bend=(0.10 if big else 0.05) * (1 if x > 0 else -1), blunt=0.16, sides=7 if big else 5, n=6 if big else 4)
    for x, r, dn in ((-0.112, 0.0105, 0.032), (-0.086, 0.0115, 0.024), (-0.050, 0.0110, 0.034), (-0.022, 0.0125, 0.026), (0.006, 0.0110, 0.036), (0.034, 0.0120, 0.024), (0.092, 0.0110, 0.030), (0.116, 0.0100, 0.024)):
        f0 = 0.262 - 6.6 * x * x
        A.tooth(teeth, 'ivoire', hd.at(x, -0.068, f0 - 0.010), hd.at(x, -0.074 - dn, f0 + 0.002), r, flat=0.80, blunt=0.18, sides=5, n=4)
    teeth = teeth.objects('dents', 75)
    for s in (-1, 1):  # barbillons aux coins de la gueule et au menton
        for pts, r in (([(s * 0.172, -0.150, 0.110), (s * 0.198, -0.190, 0.150), (s * 0.200, -0.270, 0.168), (s * 0.226, -0.345, 0.150), (s * 0.212, -0.410, 0.176)], 0.0150),
                       ([(s * 0.060, -0.238, 0.258), (s * 0.070, -0.285, 0.288), (s * 0.056, -0.345, 0.284), (s * 0.080, -0.405, 0.270)], 0.0110)):
            L.tube(bag, SKIN + '_barbillon', [hd.at(*p) for p in pts], [r * 1.25, r * 0.80, r * 0.55, r * 0.14], 7, n=13, unit=True)
        base = [(0.186, 0.082, 0.000), (0.194, 0.046, 0.010), (0.196, 0.004, 0.012), (0.194, -0.038, 0.008), (0.184, -0.076, -0.002)]  # oreilles-nageoires
        tips = [(0.262, 0.196, -0.085), (0.345, 0.128, -0.085), (0.380, 0.024, -0.080), (0.345, -0.078, -0.070), (0.258, -0.142, -0.050)]
        gather(bag, K.fin(web, 'nageoire', 'epine', [hd.at(s * x, y, f) for x, y, f in base], [hd.at(s * x, y, f) for x, y, f in tips], hd.R @ np.array([s * 0.35, 0.1, -1.0]), 0.25, 0.006, 0.12, 0.0085, rows=5, bow=0.08, torn=0.7, seed=3 + s))
    crest_f = np.linspace(0.075, -0.185, 7)  # crête, du front à la nuque
    foot = [skin.cast(hd.at(0, 0.40, f), (0, -1, 0)) - np.array([0, 0.010, 0]) for f in crest_f]
    high = np.array([0.050, 0.088, 0.112, 0.120, 0.108, 0.086, 0.056])
    tips = [p + hd.R @ np.array([0.0, 1.0, 0.0]) * q + hd.R @ np.array([0, 0, 1.0]) * q * 0.55 for p, q in zip(foot, high)]
    gather(bag, K.fin(web, 'nageoire', 'epine', foot, tips, (1, 0, 0), 0.26, 0.006, 0.14, 0.0085, rows=4, torn=0.6, seed=9))
    # hameçons rouillés restés dans la lèvre et la nageoire
    end = K.hook(bag, 'metal_fer', hd.at(0.108, -0.128, 0.250), hd.R @ np.array([0.30, -0.85, -0.42]), hd.R @ np.array([-0.9, -0.2, 0.3]), 0.046, 0.0030)
    L.tube(bag, 'corde', [end, end + (0.004, -0.030, -0.004), end + (0.016, -0.062, 0.006), end + (0.012, -0.096, 0.0)], 0.0022, 3, n=6, ref=K.CORD)
    K.hook(bag, 'metal_fer', hd.at(-0.330, 0.002, -0.080), hd.R @ np.array([-0.15, -1.0, -0.12]), hd.R @ np.array([0.8, 0.0, 0.3]), 0.044, 0.0030)
    parts = [torso] + eyes + teeth + bag.objects('chair', 60) + web.objects('voilure', 80, fix=False)

    # --- Balanes en sourcils, algues de la barbe --------------------------------------
    print('coquillages et algues', flush=True)
    shell, hang = L.Kitbag(), L.Kitbag()
    colonies = [K.crust(shell, 'balane', skin, c, w, n, r, seed) for c, w, n, r, seed in (
        (hd.at(0.150, 0.094, 0.150), 0.036, 7, 0.0150, 1), (hd.at(0.090, 0.092, 0.185), 0.026, 4, 0.0125, 8), (hd.at(-0.154, 0.092, 0.145), 0.040, 9, 0.0160, 3), (hd.at(-0.050, 0.140, 0.060), 0.044, 7, 0.0150, 2), (hd.at(-0.176, -0.120, 0.090), 0.024, 4, 0.0115, 12))]
    if not FACE:
        colonies += [K.crust(shell, 'balane', skin, c, w, n, r, seed) for c, w, n, r, seed in (((0.300, 1.040, -0.13), 0.062, 10, 0.0190, 5), ((-0.215, 0.965, -0.21), 0.040, 6, 0.0160, 7))]
        K.starfish(shell, 'etoile', skin, (-0.215, 1.262, -0.27), 0.072, 1, turn_=0.5)
        K.starfish(shell, 'etoile', skin, (0.150, 0.935, -0.24), 0.040, 2, turn_=1.1)
    jaw = [(-0.178, -0.182, 0.060), (-0.140, -0.208, 0.125), (-0.100, -0.234, 0.190), (-0.055, -0.250, 0.235), (0, -0.256, 0.252), (0.055, -0.250, 0.235), (0.100, -0.234, 0.190), (0.140, -0.208, 0.125), (0.178, -0.182, 0.060)]
    for k, (dy, back_, ln, gap) in enumerate(((-0.014, 0.056, 0.120, 0.022), (0.0, 0.016, 0.090, 0.018))):
        line = skin.settle([hd.at(x, y + dy, f - back_) for x, y, f in jaw])
        K.fringe(hang, 'frange_varech', skin, line, [ln * 0.6, ln, ln * 1.1, ln * 1.3, ln * 1.1, ln, ln * 0.6], gap, rows=3, puff=0.014, jag=0.45, lead=0.22, sway=0.20, seed=20 + k, sink=0.004, back=k == 0)
    line = K.resample(skin.settle([hd.at(x, y - 0.006, f - 0.030) for x, y, f in jaw]), 17)
    ln = np.interp(np.linspace(0, 1, 17), [0, 0.25, 0.5, 0.75, 1], [0.13, 0.19, 0.23, 0.19, 0.13])
    K.kelp(hang, 'varech', skin, line, ln, 0.034, seed=41, steps=6, lead=0.25, lift=0.020, curl=0.40)
    line = K.resample(skin.settle([hd.at(x, y + 0.008, f - 0.002) for x, y, f in jaw]), 12)
    K.kelp(hang, 'laitue', skin, line, ln[::-1][:12] * 0.55, 0.026, seed=42, steps=5, lead=0.30, lift=0.026, curl=0.45)
    if not FACE:
        parts += build_gear(skin, hd, shell, hang, colonies)
    parts += shell.objects('mer', 45) + hang.objects('pend', 80, fix=False)
    recipes, swatches = body_paint(skin, hd, colonies)
    pieces = {'troll_corps': parts}
    if not FACE:
        pieces['troll_bras'] = build_arm()
        pieces['troll_jambe'] = build_leg()

    mouth_at = hd.at(0, -0.108, 0.150)

    def regions(ob, p):
        if ob.name != 'peau_corps':
            return None
        face = (p[:, 1] > 1.25) & (p[:, 2] < -0.18) & (np.abs(p[:, 0]) < 0.24)
        throat = (((p - mouth_at) / np.array([0.152, 0.046, 0.114])) ** 2).sum(1) < 1
        return np.where(throat, 5, np.where(face, 4, np.where((p[:, 1] > 1.40) & (p[:, 2] < 0.02), 3, np.where(p[:, 2] < 0.05, np.where(p[:, 1] > 1.14, 2, 1), 0))))

    def density(ob, p):
        n = len(p)
        if ob.name == 'peau_corps':
            return np.array([0.55, 1.15, 1.35, 1.7, 2.35, 0.8])[regions(ob, p)]
        if ob.name.startswith('oeil'):
            return np.full(n, 3.4)
        if ob.name.startswith('dents'):
            return np.full(n, 2.0)
        return np.full(n, 1.0)

    print('peinture', flush=True)
    return T.finish(pieces, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


def build_gear(skin, hd, shell, hang, colonies):
    """Coque et lanterne, harnais, ceinture, voile, prises du jour."""
    # --- Coque sur le dos --------------------------------------------------------
    hull, light = L.Kitbag(), L.Kitbag()
    r4 = random.Random(9)
    planks = []
    count = 7
    for k in range(count):
        q = k / (count - 1)
        y0 = 0.800 + 0.094 * k
        for s in (-1, 1):
            reach = np.interp(q, [0, 0.35, 0.8, 1], [0.60, 0.84, 0.99, 1.0]) - (r4.uniform(0.0, 0.10) if k < count - 1 else 0.02 * (s > 0))
            u = np.linspace(0, reach, 9)
            x = np.interp(u, REACH, ACROSS)
            rise = 0.150 - 0.030 * q
            y = y0 + rise * (1 - u / 1.0) ** 1.7
            z = keel(y + 0.03) - np.interp(u, REACH, DEPTH)
            P = K.smooth_line(np.stack([s * x, y, z], 1), 2)
            Q = P + np.array([0, 0.05, 0])
            away = np.clip(0.036 - skin.value(Q), 0, 0.09)[:, None] * L.unit(np.array([1, 0, 1]) * skin.normal(Q, 0.03))
            P = P + K.smooth_line(away, 2)
            T_ = L.unit(np.gradient(P, axis=0))
            out = L.unit(np.cross(T_, [0, 1.0, 0]) * s)
            out = out * np.where((out * np.array([s * 0.3, 0, 1.0])).sum(1) < 0, -1, 1)[:, None]
            out = L.unit(out + np.array([0, -0.12, 0]))
            top_ = k == count - 1
            K.strake(hull, 'platbord' if top_ else 'bordage', P, out, 0.112, 0.020 if top_ else 0.015, 0.022 if top_ else 0.017, shift=0.0 if top_ else T.VARIANT * ((k * 2 + (s > 0) * 1 + k // 2) % 4), jag=0.75, seed=k * 2 + (s > 0))
            planks.append((k, s, P, out))
    post = np.array([(0, 0.775, 0.335), (0, 0.95, 0.446), (0, 1.15, 0.505), (0, 1.35, 0.502), (-0.004, 1.55, 0.452), (-0.015, 1.73, 0.345), (-0.035, 1.87, 0.200), (-0.060, 1.975, 0.030), (-0.085, 2.026, -0.140), (-0.105, 2.026, -0.300), (-0.115, 1.975, -0.425), (-0.118, 1.898, -0.452), (-0.118, 1.846, -0.405), (-0.118, 1.856, -0.338), (-0.118, 1.908, -0.320), (-0.118, 1.938, -0.362), (-0.118, 1.912, -0.394)])
    side = np.broadcast_to(np.array([1.0, 0, 0]), (48, 3))
    L.tube(hull, 'etrave', post, [0.050, 0.056, 0.058, 0.056, 0.052, 0.047, 0.042, 0.039, 0.037, 0.034, 0.031, 0.028, 0.026, 0.023, 0.019, 0.015, 0.010], 8, n=48, up=side, flat=1.32)
    hook = np.array([-0.116, 1.945, -0.462])
    K.closed_tube(hull, 'metal_fer', [hook + np.array([0.0, math.sin(a) * 0.022, math.cos(a) * 0.028 + 0.014]) for a in np.arange(9) / 9 * math.tau], 0.0056, 5, (1, 0, 0))
    K.link(hull, 'metal_fer', hook + (0, -0.026, -0.006), (0, 1, 0), (0, 0, 1), 0.030, 0.020, 0.0046, 4, 8)
    K.lantern(hull, 'metal_lanterne', 'lueur_lampe', hook + np.array([0, -0.046, -0.007]), 0.056, 0.104)
    for y in (0.985, 1.270):  # ferrures de l'étrave
        c = np.array([0, y, keel(y) + 0.020])
        K.closed_tube(hull, 'metal_fer', [c + np.array([math.cos(a) * 0.069, 0.0, math.sin(a) * 0.089]) for a in np.arange(12) / 12 * math.tau], 0.012, 4, (0, 1, 0))

    # le volume de la coque : algues, balanes et cordes s'y posent
    top = skin.copy()
    top.shape(lambda X, Y, Z: np.maximum(np.maximum((Z - (keel(Y) + 0.022 - np.interp(np.abs(X), ACROSS, DEPTH))) * 0.72, np.abs(X) - 0.415), 0.80 - Y), (-0.50, 0.78, 0.0), (0.50, 1.50, 0.46), 0.004)
    for c, w, n, r, seed in (((0.200, 0.930, 0.40), 0.070, 12, 0.0210, 61), ((-0.075, 1.400, 0.46), 0.050, 8, 0.0180, 62), ((-0.300, 1.020, 0.30), 0.060, 9, 0.0190, 63)):
        K.crust(shell, 'balane', top, c, w, n, r, seed)
    K.starfish(shell, 'etoile', top, (0.110, 1.370, 0.46), 0.070, 6, turn_=0.2)
    for k in range(8):  # moules en grappe au pied de l'étrave
        p = top.settle(np.array([-0.105 - 0.030 * (k % 4) + rnd.uniform(-0.01, 0.01), 0.960 + 0.030 * (k // 4), 0.42]))[0]
        K.mussel(shell, 'moule', p, top.normal(p, 0.02)[0] + np.array([rnd.uniform(-0.4, 0.4), 0, rnd.uniform(-0.4, 0.4)]), (rnd.uniform(-1, 1), rnd.uniform(-1, 0.4), 0.0), rnd.uniform(0.034, 0.048), k)
    spots = [top.settle(p)[0] for p in ((0.05, 1.330, 0.47), (0.09, 1.335, 0.46), (-0.06, 1.250, 0.48), (0.345, 1.180, 0.24), (0.355, 1.160, 0.22), (-0.350, 1.340, 0.23), (-0.330, 1.330, 0.25), (0.13, 0.980, 0.42), (0.16, 0.960, 0.41), (-0.215, 1.060, 0.37), (-0.235, 1.050, 0.36), (0.29, 1.420, 0.30), (0.27, 1.425, 0.31))]
    K.kelp(hang, 'varech', top, spots, 0.200, 0.040, seed=51, steps=5, lead=0.15, lift=0.008, back=False)

    # --- Boucliers sur les flancs --------------------------------------------------
    for s, mat, y in ((-1, 'bouclier_a', 1.165), (1, 'bouclier_b', 1.130)):
        c = top.settle(np.array([s * 0.255, y, 0.36]))[0]
        n = L.unit(np.array([s * 0.55, 0.10, 0.83]))
        c = c + n * 0.022
        K.disc(hull, mat, c, n, (0.10 * s, 1, 0), 0.185)
        K.dome(hull, 'metal_fer', c + n * 0.026, n, 0.046, 0.62, 10, 3, 0.2, 1.22)

    # --- Harnais de cordage, anneau -------------------------------------------------
    gear = L.Kitbag()
    centre = skin.front(0.0, 1.092)
    cn = L.unit(skin.normal(centre, 0.05)[0].astype(float) * np.array([0, 0.5, 1]))
    ring_at = centre + cn * 0.022
    tu = L.unit(np.cross(cn, [1, 0, 0]))
    K.closed_tube(gear, 'metal_fer', [ring_at + (np.array([1.0, 0, 0]) * math.cos(a) + tu * math.sin(a)) * 0.052 for a in np.arange(22) / 22 * math.tau], 0.0105, 6, cn)
    for s in (-1, 1):
        for route in ([(0.040, 1.128, -0.30), (0.130, 1.240, -0.30), (0.225, 1.400, -0.15), (0.265, 1.505, 0.06), (0.255, 1.470, 0.235), (0.250, 1.400, 0.330)],
                      [(0.044, 1.072, -0.30), (0.165, 1.030, -0.25), (0.285, 0.990, -0.14), (0.345, 0.970, 0.02), (0.345, 0.970, 0.18), (0.300, 0.990, 0.270)]):
            pts = skin.line([(s * x, y, z) for x, y, z in route], 20)
            pts = K.smooth_line(pts + skin.normal(pts, 0.03) * 0.0140, 2)
            pts[0] = ring_at + (pts[1] - ring_at) * 0.50
            K.rope(gear, 'corde', pts, 0.0172, sides=5, up=skin.normal(pts, 0.03))
            d = L.unit(pts[2] - pts[0])
            q = L.unit(np.cross(d, cn))
            o = np.cross(q, d)
            coil = [pts[1] + d * (0.010 * (k / 7 - 0.8)) * 2.4 + (q * math.cos(k * 1.7) + o * math.sin(k * 1.7)) * 0.0240 for k in range(15)]
            K.rope(gear, 'corde', coil, 0.0068, sides=4)

    # --- Ceinture, poulie, flotteur de verre, poissons, voile -------------------------
    waist = 0.815
    for k, (dy, r) in enumerate(((0.034, 0.0185), (0.0, 0.0195), (-0.035, 0.0185))):
        pts = K.ring(skin, waist + dy, 26, tilt=0.022, sway=lambda a, k=k: 0.005 * math.sin(2 * a + k * 2))
        n = skin.normal(pts, 0.03)
        K.closed_tube(gear, 'corde', pts + n * r * 0.80, r, 5, n, ref=K.CORD)
    knot = skin.around(waist, 0.16) + np.array([0.0, 0, -0.040])
    K.rope(gear, 'corde', [knot + (math.cos(a) * 0.034, math.sin(a) * 0.026, -0.012 * math.cos(2 * a)) for a in np.linspace(0, math.tau * 1.25, 15)], 0.0165, sides=6)
    # pan de devant, par-dessus les autres : une arête de poisson y est peinte
    cloth = L.Kitbag()
    front = K.panel(cloth, 'voile', skin, -0.10, waist - 0.02, 0.300, 0.262, flare=0.185, thick=0.007, rows=7, cols=8, jag=0.24, fold=0.022, lift=0.050, seed=35, taper=0.84, variants=4, drape=0.80).mean(1)
    pan_z = lambda y: float(np.interp(y, front[::-1, 1], front[::-1, 2]))
    for dx, ln in ((-0.014, 0.23), (0.026, 0.19)):
        P = [knot + (dx, -0.012, -0.012), knot + (dx * 1.6, -ln * 0.5, 0), knot + (dx * 2.1, -ln, 0)]
        for q in P[1:]:
            q[2] = min(knot[2] - 0.016, pan_z(q[1]) - 0.026)
        K.rope(gear, 'corde', P, 0.0150, n=6, sides=6)
        K.closed_tube(gear, 'corde', [P[2] + (math.cos(a) * 0.018, 0.018, math.sin(a) * 0.018) for a in np.arange(7) / 7 * math.tau], 0.0080, 4, (0, 1, 0), ref=K.CORD)
    skirt = skin.copy()
    skirt.shape(lambda X, Y, Z: np.sqrt((X / 1.05) ** 2 + (Z / 0.92) ** 2) - 0.318 - 0.10 * np.clip(0.80 - Y, 0, 0.4), (-0.6, 0.53, -0.6), (0.6, 0.80, 0.6), 0.02)
    # le pan de devant compte dans ce volume : les algues pendent devant lui sans le percer
    skirt.shape(lambda X, Y, Z: np.maximum(np.maximum(np.interp(Y, front[::-1, 1], front[::-1, 2]) - Z, np.abs(X - front[0, 0]) - 0.15), Z + 0.12), (-0.25, 0.53, -0.70), (0.25, 0.80, -0.10), 0.02)
    for k in range(9):
        a = math.tau * k / 9 + 0.33
        under = k in (0, 8)                                                    # voisins du pan de devant : plaqués, il les couvre
        K.panel(cloth, 'voile', skin, a, waist - 0.02, 0.470 + 0.045 * ((k * 4) % 3), 0.330, flare=0.070 if under else 0.13, thick=0.007, rows=6, cols=7, jag=0.30,
                fold=0.012 if under else 0.026, lift=0.012 if under else 0.018 + 0.012 * (k % 2), seed=11 + k, taper=0.92, variants=3, drape=0.35)
    ring = K.ring(skirt, waist - 0.056, 40, tilt=0.022)
    pick = [i for i in range(40) if rnd.random() < 0.62]
    K.kelp(hang, 'varech', skirt, ring[pick], 0.215, 0.036, seed=31, steps=5, lead=0.20, lift=0.036, back=False)
    pick = [i for i in range(40) if rnd.random() < 0.30]
    K.kelp(hang, 'laitue', skirt, ring[pick], 0.130, 0.030, seed=32, steps=4, lead=0.20, lift=0.044, back=False)

    c = skin.around(waist - 0.045, -0.98)  # flotteur de verre pendu dans son filet
    n = L.unit(skin.normal(c, 0.03)[0].astype(float) * np.array([1, 0, 1]))
    at = c + n * 0.105 + np.array([0, -0.115, 0])
    K.ball(gear, 'metal_verre', at, 0.066, (0.10, 1, 0.05), rows=8, sides=12)
    K.rope(gear, 'corde', [c + n * 0.030 + (0, 0.05, 0), c + n * 0.072 + (0, 0.010, 0), at + (0, 0.066, 0)], 0.0100, n=7, sides=5)
    K.closed_tube(gear, 'corde', [at + (math.cos(a) * 0.019, 0.064, math.sin(a) * 0.019) for a in np.arange(8) / 8 * math.tau], 0.0085, 4, (0, 1, 0), ref=K.CORD)
    fishes = L.Kitbag()
    side_at = skin.around(waist - 0.03, 1.02)  # trois harengs séchés
    n = L.unit(skin.normal(side_at, 0.03)[0].astype(float) * np.array([1, 0, 1]))
    q = np.cross(n, [0, 1.0, 0])
    for k in range(3):
        top_ = side_at + n * (0.060 + 0.010 * (k % 2)) + q * (k - 1) * 0.050 + np.array([0, -0.030 - 0.014 * (k == 1), 0])
        lean = q * 0.10 * (k - 1) + n * 0.10
        P = [top_ + (np.array([0, -1.0, 0]) + lean) * d * 1.15 for d in (0.0, 0.020, 0.060, 0.110, 0.150, 0.172)]
        L.tube(fishes, 'hareng', P, [0.007, 0.018, 0.0270, 0.021, 0.0085, 0.0050], 8, up=np.broadcast_to(q, (6, 3)), flat=0.45, unit=True)
        for j in (-1, 1):
            K.leaf(fishes, 'hareng', P[-1] + (0, 0.004, 0), np.array([0, -1.0, 0]) + q * j * 0.65, n, 0.052, 0.025, 0.05, rnd, 0.02)
    K.rope(gear, 'corde', [side_at + n * 0.030 - q * 0.09 + (0, 0.02, 0), side_at + n * 0.064 + (0, -0.026, 0), side_at + n * 0.030 + q * 0.09 + (0, 0.02, 0)], 0.0072, n=7, sides=4)

    # --- Bord du filet, du cou aux épaules --------------------------------------------
    for s in (-1, 1):
        edge = skin.line([(s * 0.205, 1.352, -0.215), (s * 0.275, 1.318, -0.200), (s * 0.350, 1.290, -0.165), (s * 0.420, 1.275, -0.110)], 12)
        nor = skin.normal(edge, 0.02).astype(float)
        edge = edge + nor * 0.008
        K.rope(gear, 'corde', edge, 0.0095, sides=5, up=nor)
        d = L.unit(np.gradient(edge, axis=0))
        K.floats(gear, 'liege', [(edge[i] + nor[i] * 0.010, d[i]) for i in (3, 7)], 0.0185, 0.026)
        K.kelp(hang, 'varech', skin, edge[1::2] - nor[1::2] * 0.006, 0.130, 0.032, seed=70 + s, steps=4, lead=0.2, lift=0.012, back=False)
    return hull.objects('coque', 40) + gear.objects('equip', 55) + cloth.objects('toile', 60, fix=False) + fishes.objects('poisson', 60) + light.objects('lum', 60)


def build_arm():
    print('bras', flush=True)
    af = L.Field(L.ticks(-0.23, 0.23, 0.0042 * STEP), L.ticks(-0.90, 0.20, 0.0042 * STEP), L.ticks(-0.30, 0.23, 0.0042 * STEP))
    A.wrist_and_arm(af, up=0.150, elbow=0.092, fore=0.132, wrist=0.080)
    grip = A.fist(af, 0.0345)
    for s in (-1, 1):
        af.stroke(af.line([(s * 0.11, -0.10, -0.08), (s * 0.125, -0.20, -0.02), (s * 0.09, -0.31, 0.03)], 14), 0.020, 0.0070, 0.002)
        af.stroke(af.line([(s * 0.07, -0.36, -0.08), (s * 0.12, -0.46, -0.04), (s * 0.10, -0.56, -0.02)], 14), 0.018, 0.0070, 0.002)
        af.stroke(af.line([(s * 0.03, -0.35, -0.13), (s * 0.05, -0.46, -0.13), (s * 0.03, -0.57, -0.09)], 14), 0.014, 0.0045, 0.002)
    af.push(lambda p, n: 0.0024 * L.fbm(p, 20, 3, 4))
    arm = af.object('peau_bras', SKIN + '_bras', 3000, lambda p: np.where(p[:, 1] < -0.63, 0.55, 1.0))
    bag, web, hang, nails, shell = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    ys = np.linspace(-0.300, -0.590, 6)
    foot = [af.around(y, math.pi, (0, 0.004)) - np.array([0, 0, 0.012]) for y in ys]
    tips = [p + np.array([0, -0.45, 0.90]) * q for p, q in zip(foot, (0.055, 0.110, 0.135, 0.125, 0.095, 0.055))]
    gather(bag, K.fin(web, 'nageoire', 'epine', foot, tips, (1, 0, 0), 0.24, 0.006, 0.14, 0.0085, rows=4, torn=0.6, seed=5))
    ring = K.ring(af, -0.625, 24, center=(0, 0.002))  # fer au poignet, bout de chaîne
    K.strap(bag, 'metal_bracelet', af, ring, 0.058, 0.013, n=20, closed=True, smooth=3, hollow=0.0)
    for s in (0, math.pi):
        p = af.around(-0.625, s, (0, 0.002))
        n = af.normal(p, 0.02)[0].astype(float)
        K.link(bag, 'metal_fer', p + n * 0.024, n + (0, -0.7, 0), (1, 0, 0), 0.050, 0.034, 0.0065, 4, 9)
        for k in range(3 if s == 0 else 1):
            K.link(bag, 'metal_fer', p + n * (0.040 + 0.003 * k) + np.array([0, -0.030 - 0.034 * k, 0]), (0, 1, 0), (1, 0, 0) if k % 2 else (0, 0, 1), 0.046, 0.030, 0.0060, 4, 9)
    K.coil(bag, 'corde', af, -0.262, -0.262 + 0.022 * 3.2, 3.2, 0.0118, n=44, center=(0, 0.012), sides=5, ref=K.CORD)
    # ralingue du filet, bouchons de liège, varech pris dans les mailles
    rim = K.ring(af, -0.020, 30, sway=lambda a: 0.012 * math.cos(2 * a))
    nor = af.normal(rim, 0.02).astype(float)
    K.closed_tube(bag, 'corde', rim + nor * 0.007, 0.0100, 5, nor, ref=K.CORD)
    d = L.unit(np.roll(rim, -1, 0) - np.roll(rim, 1, 0))
    K.floats(bag, 'liege', [(rim[i] + nor[i] * 0.016, d[i]) for i in range(2, 30, 5)], 0.0195, 0.027)
    K.fringe(hang, 'frange_varech', af, rim + nor * 0.002, 0.090, 0.030, rows=2, puff=0.012, jag=0.45, sway=0.22, seed=9, closed=True, lift=0.004)
    K.kelp(hang, 'varech', af, rim[[0, 1, 3, 4, 6, 8, 9, 11, 13, 14, 16, 18, 19, 21, 23, 24, 26, 28]], 0.165, 0.034, seed=10, steps=5, lead=0.2, lift=0.014, back=False)
    K.kelp(hang, 'laitue', af, rim[[2, 5, 10, 15, 17, 22, 25]], 0.105, 0.030, seed=12, steps=4, lead=0.2, lift=0.022, back=False)
    colony = [K.crust(shell, 'balane', af, (0.06, -0.340, 0.12), 0.050, 8, 0.0180, 21), K.crust(shell, 'balane', af, (-0.06, -0.335, 0.12), 0.046, 7, 0.0170, 22)]
    for tip, out, dd in grip['tips']:
        A.nail(nails, 'corne', tip + out * 0.011 - grip['w'] * 0.010, grip['w'] + out * 0.16, out, 0.040, 0.058, 0.50, 0.30, 0.16, 0.22, rows=4)
    A.nail(nails, 'corne', grip['thumb'] + grip['w'] * 0.014 - grip['d'] * 0.018, grip['d'], grip['w'], 0.046, 0.066, 0.48, 0.30, 0.16, 0.22, rows=4)
    return [arm] + bag.objects('equip_bras', 55) + web.objects('voilure_bras', 80, fix=False) + shell.objects('mer_bras', 45) + nails.objects('ongles_bras', 70) + hang.objects('pend_bras', 80, fix=False)


def build_leg():
    print('jambes', flush=True)
    lf = L.Field(L.ticks(-0.21, 0.21, 0.0042 * STEP), L.ticks(-0.72, 0.18, 0.0042 * STEP), L.ticks(-0.40, 0.20, 0.0042 * STEP))
    toes = A.foot(lf, toes=4, width=0.142, length=0.325, thigh=0.138, knee=0.102, calf=0.110, ankle=0.074)
    for (a, ra), (b, rb) in zip(toes, toes[1:]):  # palmure entre les orteils
        m = (a + b) / 2
        lf.path([(m[0] * 0.80, -0.662, -0.170), (m[0], -0.676, (a[2] + b[2]) / 2 + 0.045)], [0.024, 0.018], 0.016, 8, flat=((0, 1, 0), 0.38))
    lf.push(lambda p, n: 0.0024 * L.fbm(p, 20, 3, 5))
    leg = lf.object('peau_jambe', SKIN + '_jambe', 2100, lambda p: np.where((p[:, 1] < -0.58), 0.6, 1.0))
    L.cull(leg, lambda p: p[:, 1] > -0.015)
    bag, web, hang, nails, shell = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    ys = np.linspace(-0.330, -0.560, 5)
    foot = [lf.around(y, math.pi, (0, 0.02)) - np.array([0, 0, 0.012]) for y in ys]
    tips = [p + np.array([0, -0.40, 0.92]) * q for p, q in zip(foot, (0.040, 0.080, 0.095, 0.080, 0.045))]
    gather(bag, K.fin(web, 'nageoire', 'epine', foot, tips, (1, 0, 0), 0.24, 0.006, 0.14, 0.0075, rows=4, torn=0.6, seed=6))
    for at_, r in toes:
        A.nail(nails, 'corne', at_ + (0, r * 0.55, 0.012), (0, -0.30, -1), (0, 1, -0.2), r * 1.45, 0.060, 0.42, 0.30, 0.18, 0.22, rows=4)
    K.coil(bag, 'corde', lf, -0.470, -0.555, 3.2, 0.0120, center=(0, 0.02), sides=5, n=42, ref=K.CORD)
    K.crust(shell, 'balane', lf, (0, -0.300, -0.16), 0.056, 11, 0.0180, 31)
    ring = K.ring(lf, -0.452, 22, center=(0, 0.02))
    K.kelp(hang, 'varech', lf, ring[::2], 0.120, 0.032, seed=8, steps=4, lead=0.2, lift=0.012, back=False)
    K.kelp(hang, 'laitue', lf, ring[1::4], 0.080, 0.028, seed=9, steps=4, lead=0.2, lift=0.016, back=False)
    return [leg] + bag.objects('equip_jambe', 55) + web.objects('voilure_jambe', 80, fix=False) + shell.objects('mer_jambe', 45) + nails.objects('ongles_jambe', 70) + hang.objects('pend_jambe', 80, fix=False)


def body_paint(skin, hd, colonies):
    """Recettes et échantillons du corps."""
    around = np.concatenate([p for p, _ in colonies]).astype(F)
    lips = [hd.pts([(-0.184, -0.146, 0.082), (-0.124, -0.134, 0.212), (-0.050, -0.131, 0.286), (0.02, -0.130, 0.298), (0.062, -0.131, 0.280), (0.124, -0.134, 0.212), (0.184, -0.146, 0.082)]),
            hd.pts([(-0.178, -0.108, 0.080), (-0.120, -0.078, 0.202), (-0.052, -0.067, 0.260), (0, -0.064, 0.272), (0.052, -0.067, 0.260), (0.120, -0.078, 0.202), (0.178, -0.108, 0.080)])]
    gill = [skin.line([(s * (0.232 + 0.012 * k), 1.500 - 0.010 * k, -0.150 + 0.026 * k), (s * (0.262 + 0.016 * k), 1.440 - 0.014 * k, -0.165 + 0.026 * k), (s * (0.250 + 0.020 * k), 1.375 - 0.016 * k, -0.190 + 0.026 * k)], 10) for s in (-1, 1) for k in range(4)]

    def belly(t, n):
        front = -t.N[:, 2] + 0.55 * n
        w = L.step(0.30, 0.95, front) * L.step(0.84, 0.96, t.P[:, 1]) * L.step(0.32, 0.16, np.abs(t.P[:, 0]) + 0.10 * n) * 0.80
        q = (t.P - hd.at(0, -0.215, 0.130).astype(F)) / np.array([0.22, 0.095, 0.24], F)  # gorge et menton pâles
        return np.maximum(w, L.step(1.25, 0.60, np.sqrt((q * q).sum(1)) + 0.45 * n) * 0.78)

    def derme(t):
        c, h = wet(t, 0, 0.5, belly)
        rosy, wine = (126, 78, 74), (54, 34, 46)
        c = A.tone(c, t, hd.at(0, -0.036, 0.285), (0.085, 0.050, 0.06), rosy, 0.44)
        for s in (-1, 1):
            c = A.tone(c, t, hd.at(s * 0.098, 0.0, 0.175), (0.056, 0.036, 0.05), wine, 0.72)
            c = A.tone(c, t, hd.at(s * 0.152, -0.036, 0.15), (0.060, 0.040, 0.06), (112, 84, 82), 0.40)
        lip = np.minimum(L.seg_dist(t.P, lips[0])[0], L.seg_dist(t.P, lips[1])[0])
        c = L.mix(c, (96, 54, 56), L.step(0.032, 0.012, lip) * 0.66)
        mouth = np.linalg.norm((t.P - hd.at(0, -0.108, 0.160).astype(F)) / np.array([0.150, 0.046, 0.114], F), axis=1)
        c = L.mix(c, (48, 12, 18), L.step(1.02, 0.80, mouth))
        d = np.full(len(t), 9.0, F)
        for line in gill:
            d = np.minimum(d, L.seg_dist(t.P, line)[0])
        c = L.mix(c, (92, 26, 28), L.step(0.0080, 0.0030, d) * 0.85)
        c, h = A.scar(t, c, h, skin.line([(0.06, 1.300, -0.29), (0.14, 1.215, -0.29), (0.245, 1.180, -0.25)], 20), 0.0060, color=(150, 128, 122))
        c, h = A.scar(t, c, h, skin.line([hd.at(0.050, 0.120, 0.16), hd.at(0.086, 0.050, 0.20), hd.at(0.122, -0.060, 0.18)], 20), 0.0046, color=(148, 122, 118))
        # croûte calcaire et jeunes balanes autour des vraies
        near = np.full(len(t), 9.0, F)
        for p in around:
            near = np.minimum(near, ((t.P - p) ** 2).sum(1))
        near = np.sqrt(near)
        c = L.mix(c, (128, 122, 106), L.step(0.030, 0.010, near + 0.007 * L.pmap(lambda p: L.gnoise(p * 60, 3), t.P)) * 0.50)
        d1, _, k1 = L.pmap(lambda p: L.cells(p, 90, 81), t.P)
        small = L.step(0.040, 0.016, near) * (k1 > 0.45)
        c = L.mix(c, (146, 138, 120), small * L.step(0.44, 0.34, d1) * 0.9)
        c = L.mix(c, (52, 46, 44), small * L.step(0.19, 0.12, d1) * 0.9)
        h = h + 0.0016 * small * L.step(0.44, 0.30, d1) - 0.0016 * small * L.step(0.22, 0.12, d1)
        # filet jeté sur les épaules : mailles en éventail depuis la nuque
        q = t.P - np.array([0.0, 1.62, 0.06], F)
        r = np.sqrt((q * q).sum(1))
        a = np.arctan2(q[:, 0], -q[:, 2]) * (22 / math.tau)
        rim = 1.318 + 0.10 * L.step(0.30, 0.18, np.abs(t.P[:, 0]))
        over = L.step(rim - 0.004, rim + 0.004, t.P[:, 1]) * L.step(0.185, 0.205, np.abs(t.P[:, 0])) * (t.P[:, 2] > -0.24)
        cell = 1 / np.hypot(22 / (math.tau * np.maximum(np.hypot(q[:, 0], q[:, 2]), 0.05)), 1 / 0.062)
        return M.net(t, c, h, a + r / 0.062, a - r / 0.062, where=over, cell=cell.astype(F), seed=5)

    def derme_bras(t):
        c, h = wet(t, 3, 0.5, lambda t, n: L.step(0.30, 0.95, -t.N[:, 2] + 0.55 * n) * L.step(-0.02, -0.10, t.P[:, 1]) * L.step(-0.62, -0.50, t.P[:, 1]) * 0.55)
        c, h = A.veins(t, c, h, 9, 1.1, L.step(-0.30, -0.45, t.P[:, 1]) * 0.7)
        c = L.mix(c, (106, 78, 76), L.step(-0.70, -0.80, t.P[:, 1]) * 0.34)
        ang = np.arctan2(t.P[:, 0], -t.P[:, 2]) * (12 / math.tau)
        down = np.hypot(0.20 - t.P[:, 1], np.hypot(t.P[:, 0], t.P[:, 2]) * 0.55) / 0.062
        rim = -0.020 + 0.012 * np.cos(2 * ang / 12 * math.tau)
        cell = 1 / np.hypot(12 / (math.tau * np.maximum(np.hypot(t.P[:, 0], t.P[:, 2]), 0.03)), 1 / 0.062)
        return M.net(t, c, h, ang + down, ang - down, where=L.step(rim - 0.003, rim + 0.003, t.P[:, 1]), cell=cell.astype(F), seed=6)

    def derme_jambe(t):
        c, h = wet(t, 5, 0.5)
        sand = L.step(-0.60, -0.70, t.P[:, 1] + 0.07 * L.pmap(lambda p: L.fbm(p, 14, 3, 5), t.P))
        return L.mix(c, (112, 98, 74), sand * 0.45), h

    def oeil(t):
        a, th = t.S, t.V * math.tau
        x, y = a * np.cos(th), a * np.sin(th)
        q = np.stack([x * 9, y * 9, x * 0], 1).astype(F)
        c = L.mix((132, 140, 120), (58, 50, 48), L.step(0.30, 0.72, a + 0.06 * L.gnoise(q, 3)))
        fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
        ir = L.mix((214, 226, 132), (84, 146, 92), L.step(0.08, 0.34, a + 0.05 * fib)) * (0.88 + 0.34 * fib)[:, None]
        c = L.mix(c, ir, L.step(0.385, 0.355, a))
        c = L.mix(c, (12, 30, 28), L.step(0.055, 0.0, np.abs(a - 0.378)) * 0.9)
        c = L.mix(c, (4, 8, 8), L.step(0.150, 0.120, np.hypot(x, y * 1.9)))  # pupille couchée, comme un phoque
        c = c * (1 - 0.62 * L.step(0.06, 0.44, y))[:, None]
        return L.mix(c, (255, 255, 245), L.step(0.055, 0.035, np.sqrt((x - 0.12) ** 2 + (y - 0.13) ** 2))), np.zeros(len(t), F)

    def etrave(t):
        c, h = M.timber(t, (58, 50, 42), (122, 108, 90), 8, axis=0, rings=60)
        v = (t.V / (math.tau * 0.0365) % 0.5) * 2 - 0.5  # une tresse sur chaque flanc
        b = braid(t.S, v, 0.30, 0.17, 0.085)
        edge = np.abs(np.abs(v) - 0.33)
        c = L.mix(c, (40, 30, 26), L.step(0.24, 0.05, b) * L.step(0.33, 0.30, np.abs(v)) * 0.78)
        c = L.mix(c, (134, 44, 32), L.step(0.30, 0.55, b) * L.step(-0.38, -0.08, L.pmap(lambda p: L.fbm(p, 24, 3, 4), t.P)) * 0.72)
        c = c * (1 - 0.45 * np.exp(-((edge / 0.022) ** 2)))[:, None]
        return c, h + 0.0040 * b - 0.0026 * np.exp(-((edge / 0.022) ** 2))

    def platbord(t):
        c, h = M.hull(t, (72, 60, 46), (146, 124, 92), 21, 0.112, 0.112, nail=0.140)
        v = (t.V - 0.060) / 0.112
        b = braid(t.S, v, 0.160, 0.20, 0.10, 2)
        band = L.step(0.36, 0.33, np.abs(v))
        c = L.mix(c, (44, 58, 62), band * L.step(0.25, 0.05, b) * 0.85)
        c = L.mix(c, (178, 128, 52), L.step(0.25, 0.50, b) * L.step(-0.25, 0.05, L.pmap(lambda p: L.fbm(p, 24, 3, 14), t.P)) * 0.75)
        line = np.exp(-(((np.abs(v) - 0.355) / 0.030) ** 2))
        c = L.mix(c, (128, 42, 32), line * 0.75)
        return c, h + 0.0036 * b + 0.0012 * line

    def serpent_shield(x, y, d, a):
        """Un serpent de mer enroulé : une seule bande en spirale, tête au bord."""
        turn_ = (a / math.tau + 0.12) % 1.0
        c = L.mix((30, 36, 40), (44, 30, 26), L.step(0.2, 0.9, d))
        best = np.full(len(x), 9.0)
        along_ = np.zeros(len(x))
        for k in range(3):  # rayon de la bande au tour k
            r = 0.16 + 0.235 * (turn_ + k)
            q = np.abs(d - r)
            m = (q < best) & (k + turn_ < 2.78)
            best, along_ = np.where(m, q, best), np.where(m, k + turn_, along_)
        wide = 0.074 * np.clip(along_ / 0.5, 0.15, 1) * (1 + 0.55 * np.exp(-(((along_ - 2.66) / 0.09) ** 2)))
        c = L.mix(c, (176, 126, 48), L.step(wide + 0.014, wide - 0.014, best))
        rings = np.sin(along_ * math.tau * 9)
        c = L.mix(c, (118, 36, 28), L.step(wide * 0.66, wide * 0.46, best) * (rings > 0.2) * (along_ < 2.5) * 0.9)
        return L.mix(c, (24, 22, 22), L.step(0.030, 0.018, np.hypot(best, (along_ - 2.66) * 2.2)))

    def wave_shield(x, y, d, a):
        """Trois rangs de vagues claires sur fond bleu nuit, bandeau ocre."""
        c = np.broadcast_to(np.array((36, 52, 62), F), (len(x), 3))
        for k in range(4):
            yy = y + 0.66 - 0.42 * k
            u = x * 2.4 + 0.5 * (k % 2)
            crest = 0.085 * np.abs(np.sin(math.pi * u)) ** 0.6
            c = L.mix(c, (182, 170, 138), L.step(0.045, 0.022, np.abs(yy - crest)))
            c = L.mix(c, (178, 126, 46), L.step(0.034, 0.018, np.hypot(((u % 1) - 0.5) * 0.42, yy + 0.02)))
        return c

    def barbel(u, v):
        """Barbillon : dos sombre, dessous pâle, anneaux et bouts roses."""
        n = L.fbm(np.stack([u * 5, v * 9, u * 0], 1).astype(F), 1.0, 3, 6)
        c = L.mix((34, 42, 46), (92, 96, 90), L.step(-0.2, 0.5, np.cos(u * math.tau) * 0.6 + n))
        c = L.mix(c, (140, 74, 62), L.step(0.55, 0.98, v + 0.12 * n))
        c = c * (0.90 + 0.14 * np.sin(v * 120 + 3 * n))[:, None]
        d, _, k = L.cells(np.stack([u * 6, v * 16, u * 0], 1).astype(F), 1.0, 3)
        return L.mix(c, (26, 30, 34), L.step(0.36, 0.24, d) * (k > 0.45) * 0.7)

    def herring(u, v):
        n = L.gnoise(np.stack([u * 9, v * 9, u * 0], 1), 4)
        back = L.step(0.10, 0.55, np.abs(u - 0.5) * 2 + 0.15 * n)
        c = L.mix((56, 70, 80), (158, 150, 130), back)
        scale = np.sin(v * 95) * np.sin(u * 60 + (np.floor(v * 30) % 2) * 1.57)
        c = c * (0.92 + 0.12 * scale + 0.10 * n)[:, None]
        eye = np.hypot((v - 0.075) * 1.6, (np.abs(u - 0.5) - 0.20) * 1.0)
        c = L.mix(c, (190, 180, 150), L.step(0.040, 0.034, eye))
        c = L.mix(c, (20, 18, 18), L.step(0.022, 0.017, eye))
        return L.mix(c, (96, 70, 48), L.step(0.80, 1.0, v) * 0.6)

    woods = (dict(low=(84, 78, 68), high=(150, 141, 124)), dict(low=(48, 38, 30), high=(98, 78, 58)), dict(low=(78, 72, 60), high=(136, 126, 106), paint=(112, 42, 34)), dict(low=(64, 60, 52), high=(120, 114, 100), ports=(0.20, 0.42)))
    recipes = {
        SKIN: derme, SKIN + '_bras': derme_bras, SKIN + '_jambe': derme_jambe, 'lueur_oeil': oeil,
        'ivoire': lambda t: M.ivory(t, (128, 100, 56), (208, 192, 146), 3),
        'metal_fer': lambda t: M.iron(t, (54, 50, 48), (98, 92, 86), (112, 58, 32), 0.75, 5),
        'metal_bracelet': lambda t: M.iron(t, (52, 48, 46), (96, 90, 84), (112, 58, 32), 0.85, 6),
        'metal_lanterne': lambda t: M.iron(t, (44, 38, 32), (92, 78, 62), (96, 58, 36), 0.4, 7),
    }
    swatches = {
        **sea_tiles(),
        'lueur_lampe': T.Swatch(M.lamp_tile((70, 24, 6), (158, 84, 22), (222, 176, 92)), 0.104, 0.336, 1.4, unit=True, shade=1.0),
        'metal_verre': T.Swatch(M.glass_tile((14, 44, 38), (70, 132, 108), (132, 112, 78), 3), 0.20, 0.40, 1.0, unit=True),
        SKIN + '_barbillon': T.Swatch(barbel, 0.28, 0.080, 1.2, unit=True),
        'nageoire': T.Swatch(M.fin_tile((34, 42, 46), (84, 66, 62), (158, 70, 46), (186, 146, 100), 3), 0.16, 0.24, 1.6, unit=True),
        'epine': T.Swatch(M.flat_tile((46, 52, 56), (160, 144, 112), 4), 0.06, 0.04, 0.9, unit=True),
        'bordage': T.Swatch(lambda t: t.by_variant(lambda q, k: M.hull(q, seed=k * 3, wide=0.112, show=0.094, **woods[k])), 0.62, 0.112, 1.15, variants=4, lie='across'),
        'platbord': T.Swatch(platbord, 0.62, 0.112, 1.35, lie='across'),
        'etrave': T.Swatch(etrave, 0.60, math.tau * 0.0365, 1.4, wrap=True, over=0.09, lie='across'),
        'bouclier_a': T.Swatch(lambda t: M.shield(t, serpent_shield, 0.185, 3), 0.370, 0.370, 1.15, v0=-0.185),
        'bouclier_b': T.Swatch(lambda t: M.shield(t, wave_shield, 0.185, 7), 0.370, 0.370, 1.15, v0=-0.185),
        'voile': T.Swatch(lambda t: t.by_variant(lambda q, k: M.sail(q, (98, 31, 26), (160, 143, 112), seed=3 + 5 * k, band=0.104 if k == 3 else 0.082, down=0.58 if k == 3 else 0.40, mark=(0.315, 0.0, 0.250) if k == 3 else None)), 0.52, 0.340, 1.0, v0=-0.170, variants=4),
        'hareng': T.Swatch(herring, 0.18, 0.09, 1.2, unit=True),
        'corne': T.Swatch(lambda t: M.horn(t, (46, 44, 44), (108, 100, 88), 6, (32, 32, 36)), 0.068, 0.080, 1.3, v0=-0.040),
    }
    return recipes, swatches


# =============================================================================
# Massue : figure de proue arrachée
# =============================================================================

def build_prow():
    print('figure de proue', flush=True)
    f = L.Field(L.ticks(-0.30, 0.30, 0.0060 * STEP, (-0.20, 0.20, 0.0034 * STEP)),
                L.ticks(-0.32, 1.60, 0.0062 * STEP, (0.62, 1.54, 0.0036 * STEP)),
                L.ticks(-0.46, 0.30, 0.0060 * STEP, (-0.36, 0.22, 0.0036 * STEP)))
    h = A.Local(f, (0, 1.225, -0.020), pitch=0.61)  # la bête regarde devant quand le troll la tient
    deep = ((0, 0, 1), 1.16)
    f.path([(0, -0.215, 0), (0, 0.16, 0), (0, 0.42, 0.004), (0, 0.66, 0.012), (0, 0.88, 0.020), (0, 1.06, 0.018), (0, 1.20, 0.0)], [0.046, 0.047, 0.056, 0.070, 0.086, 0.100, 0.106], 0.02, 44, flat=deep)
    h.ell((0, 0.000, 0.000), (0.112, 0.104, 0.130), 0.03)
    wide = lambda q: ((1, 0, 0), q)
    h.path([(0, 0.004, 0.05), (0, 0.006, 0.15), (0, 0.022, 0.245), (0, 0.050, 0.296)], [0.088, 0.070, 0.054, 0.040], 0.025, 24, flat=wide(1.08))
    h.path([(0, 0.058, 0.302), (0, 0.108, 0.322), (0, 0.140, 0.296), (0, 0.130, 0.260), (0, 0.104, 0.266)], [0.036, 0.030, 0.023, 0.017, 0.011], 0.008, 28, flat=wide(1.55))
    h.path([(0, -0.066, 0.00), (0, -0.124, 0.090), (0, -0.164, 0.180), (0, -0.178, 0.245)], [0.074, 0.052, 0.040, 0.032], 0.022, 24, flat=wide(1.18))
    h.path([(0, -0.180, 0.250), (0, -0.194, 0.286), (0, -0.224, 0.288), (0, -0.230, 0.262)], [0.028, 0.022, 0.016, 0.010], 0.008, 20, flat=wide(1.6))
    h.path([(0, -0.064, 0.02), (0, -0.078, 0.12), (0, -0.084, 0.24), (0, -0.072, 0.36)], [0.022, 0.036, 0.042, 0.050], 0.006, 24, 'cut', flat=wide(2.6))
    h.path([(0, -0.106, 0.05), (0, -0.120, 0.15), (0, -0.114, 0.24), (0, -0.080, 0.312), (0, -0.046, 0.336)], [0.026, 0.025, 0.021, 0.015, 0.006], 0.004, 28, flat=wide(1.7))
    h.path([(0.092, -0.034, 0.01), (0.082, -0.042, 0.10), (0.068, -0.034, 0.19), (0.054, -0.008, 0.262), (0.032, 0.020, 0.310)], [0.009, 0.014, 0.014, 0.012, 0.008], 0.005, 28, both=True)   # babines
    h.path([(0.090, -0.074, 0.00), (0.070, -0.108, 0.09), (0.053, -0.140, 0.18), (0.040, -0.152, 0.250)], [0.009, 0.013, 0.012, 0.010], 0.005, 24, both=True)
    h.ell((0.046, 0.066, 0.262), (0.022, 0.020, 0.026), 0.008, None, both=True)                    # narines
    h.ell((0.058, 0.072, 0.274), (0.011, 0.010, 0.014), 0.004, None, 'cut', both=True)
    # yeux : amande cerclée d'un bourrelet
    eye, out = np.array([0.088, 0.034, 0.084]), L.unit(np.array([0.84, 0.18, 0.52]))
    across = L.unit(np.cross([0, 1.0, 0], out))
    over = np.cross(out, across)
    h.ell(tuple(eye), (0.040, 0.032, 0.040), 0.010, None, 'cut', both=True)
    for r, w in ((1.0, 0.0085), (1.42, 0.0062)):
        h.path([tuple(eye + out * 0.012 / r + across * math.cos(a) * 0.043 * r + over * math.sin(a) * 0.027 * r) for a in np.linspace(0, math.tau, 19)], w, 0.005, 40, both=True)
    # arcades qui finissent en volutes, comme des cornes de bélier
    brow = [(0.016, 0.054, 0.190), (0.056, 0.066, 0.152), (0.102, 0.080, 0.092), (0.136, 0.102, 0.004), (0.160, 0.140, -0.050), (0.190, 0.176, -0.056), (0.214, 0.166, -0.020), (0.206, 0.132, -0.002), (0.182, 0.128, -0.018)]
    h.path(brow, [0.012, 0.023, 0.029, 0.027, 0.024, 0.021, 0.017, 0.012, 0.008], 0.010, 44, both=True)
    locks = []
    for s in (-1, 1):  # crinière : mèches couchées sur le cou, bouts retroussés
        for k in range(5):
            y = 1.300 - 0.045 * k
            locks.append([(s * (0.028 + 0.012 * k), y, 0.088 + 0.006 * k), (s * (0.070 + 0.008 * k), y - 0.130, 0.106 - 0.012 * k), (s * (0.110 - 0.002 * k), y - 0.250, 0.078 - 0.022 * k), (s * (0.148 - 0.008 * k), y - 0.330, 0.046 - 0.024 * k),
                          (s * (0.186 - 0.010 * k), y - 0.330, 0.024 - 0.022 * k), (s * (0.196 - 0.010 * k), y - 0.290, 0.022 - 0.020 * k), (s * (0.176 - 0.010 * k), y - 0.272, 0.032 - 0.020 * k), (s * (0.160 - 0.010 * k), y - 0.290, 0.038 - 0.020 * k)])
    for k in range(6):  # crête : flammes de bois
        y = 1.330 - 0.112 * k
        z = 0.110 - 0.004 * k * k * 0.6
        locks.append([(0, y + 0.050, z - 0.030), (0, y + 0.010, z + 0.030), (0, y - 0.050, z + 0.074), (0, y - 0.058, z + 0.110), (0, y - 0.024, z + 0.118), (0, y - 0.014, z + 0.094)])
    for q in locks:
        big = len(q) == 8
        f.path(q, [0.018, 0.026, 0.027, 0.022, 0.017, 0.013, 0.010, 0.006] if big else [0.018, 0.026, 0.022, 0.016, 0.012, 0.007], 0.007, 40)
    # gravures : sillons des mèches, rides du museau, spirale des joues (peintes, pas maillées)
    plain = f.copy()
    for q in locks:
        pts = L.spline(q, 26)[2:20 if len(q) == 8 else 17]
        w = L.unit(np.cross(np.gradient(pts, axis=0), pts - np.array([0, 0, 0.0]) * 1.0 - np.stack([pts[:, 0] * 0, pts[:, 1], pts[:, 2] * 0], 1)))
        for side in (-0.012, 0.0, 0.012):
            out_ = L.unit(np.stack([pts[:, 0], pts[:, 1] * 0, pts[:, 2] + 0.02], 1)) if len(q) == 8 else np.array([1.0 if side >= 0 else -1.0, 0, 0.25])
            f.stroke(f.settle(pts + w * side * (1 if len(q) == 8 else 0) + out_ * 0.030 + (0 if len(q) == 8 else np.array([0, 0.9 * side, 0]))), 0.0070, 0.0070, 0.0016, 0.5)
    for k in range(6):
        h.stroke([(-0.062, 0.022 + 0.004 * k, 0.106 + 0.026 * k), (0, 0.086 - 0.002 * k, 0.140 + 0.024 * k), (0.062, 0.022 + 0.004 * k, 0.106 + 0.026 * k)], 0.0072, 0.0075, 0.0022, 0.35, 22)
    turn_ = np.linspace(0, math.tau * 1.9, 34)
    for s in (-1, 1):
        q = [h.at(s * 0.12, -0.030 + math.sin(a) * (0.010 + 0.0036 * a), 0.012 + math.cos(a) * (0.010 + 0.0036 * a)) for a in turn_]
        f.stroke(f.settle(q), 0.0068, 0.0068, 0.0016, 0.15)
    f.push(lambda p, n: 0.0016 * L.fbm(p, np.array([40, 9, 40], F), 3, 3) - 0.0045 * L.step(0.93, 0.99, L.ridges(p + 0.02 * L.gnoise(p * 6, 4)[:, None], np.array([15, 2.6, 15], F), 1, 8)))
    wood = plain.object('proue', 'bois_proue', 4300, lambda p: np.where(p[:, 1] > 1.10, 0.55, np.where(p[:, 1] > 0.62, 0.75, 1.0)), detail=f)

    bag, bits, veg = L.Kitbag(), L.Kitbag(), L.Kitbag()
    for s in (-1, 1):
        e = eye * np.array([s, 1, 1])
        o = out * np.array([s, 1, 1])
        A.eyeball(bits, 'metal_nacre', h.at(*(e - o * 0.009)), h.R @ np.array([o[0], o[1] - 0.16, -o[2] - 0.10]), 0.0270, rings=5, sides=12)
    teeth = []
    for s in (-1, 1):
        for x, y, z, ln in ((0.070, -0.040, 0.105, 0.030), (0.066, -0.038, 0.145, 0.036), (0.058, -0.030, 0.186, 0.032), (0.048, -0.018, 0.226, 0.060)):
            teeth.append(((s * x, y, z), (s * x * 0.98, y - ln, z + 0.012), 0.0115 if ln < 0.05 else 0.0150))
        for x, y, z, ln in ((0.060, -0.112, 0.112, 0.026), (0.053, -0.126, 0.152, 0.030), (0.046, -0.138, 0.196, 0.050)):
            teeth.append(((s * x, y - 0.004, z), (s * x * 1.02, y + ln, z + 0.010), 0.0110 if ln < 0.04 else 0.0140))
    for a, b, r in teeth:
        A.tooth(bits, 'ivoire', h.at(*a), h.at(*b), r, flat=0.85, blunt=0.14, sides=5, n=4 if r > 0.013 else 3, bend=0.06)
    for y, wd in ((0.350, 0.046), (0.560, 0.050)):  # cercles de fer rivetés
        ring = K.smooth_line(K.ring(f, y, 22), 3, True)
        info = K.strap(bag, 'metal_cercle', f, ring, wd, 0.0085, n=14, closed=True, smooth=4, hollow=0.05)
        for p, n, t, b in K.along(info, 0.115, 0.3):
            K.dome(bits, 'metal_clou', p, n, 0.0095, sides=6, rings=1)
    ring = K.smooth_line(K.ring(f, -0.205, 18), 2, True)
    K.strap(bag, 'metal_cercle', f, ring, 0.046, 0.0080, n=12, closed=True, smooth=3, hollow=0.05)
    for a, y, ln in ((math.pi, 0.0, 0.0), (-0.55, 0.700, 0.085), (0.55, 0.740, 0.080), (0.0, 0.820, 0.090), (-0.62, 0.900, 0.075), (0.62, 0.930, 0.080), (0.02, 1.000, 0.070)):
        if ln:  # clous de charpentier forgés, à quatre pans, sur la gorge
            w = np.array([math.sin(a), 0.15, -math.cos(a)])
            c = f.cast((w[0] * 0.40, y, w[2] * 0.40), (-w[0], 0, -w[2]))
            K.spike(bits, 'metal_clou', c, w, 0.0165, ln, sides=4, collar=False)
            n = f.normal(c, 0.02)[0].astype(float)
            K.dome(bits, 'metal_clou', c + n * 0.001, n, 0.027, 0.22, 6, 1, 0.3, 1.12)
    grip_y = np.linspace(-0.180, 0.300, 22)
    around = [max(float(np.linalg.norm(f.around(y, a)[[0, 2]])) for a in np.arange(8) / 8 * math.tau) for y in grip_y]
    L.tube(bag, 'poignee', np.stack([grip_y * 0, grip_y, grip_y * 0], 1), np.array(around) + 0.0050 + 0.0018 * (np.arange(22) % 2), 9, caps=False)
    K.coil(bag, 'corde', f, 0.625, 0.625 + 0.021 * 2.3, 2.3, 0.0105, n=26, sides=5, ref=K.CORD, lift=0.004)
    K.DOWN = -HELD_UP  # tenue presque couchée : les algues pendent vers le sol
    ring = K.ring(f, 0.640, 24)
    K.kelp(veg, 'varech', f, ring[[2, 5, 8, 11, 14, 17, 20, 22]] + np.array([0, 0.0, 0]), 0.190, 0.036, seed=3, steps=5, lead=0.3, lift=0.016)
    q = f.settle([h.at(s * x, y, z) for s in (-1, 1) for x, y, z in ((0.050, -0.190, 0.200), (0.062, -0.160, 0.110), (0.080, -0.120, 0.030))])
    K.kelp(veg, 'varech', f, q, 0.150, 0.030, seed=6, steps=5, lead=0.2, lift=0.010)
    K.DOWN = np.array([0.0, -1.0, 0.0])
    for c, w, n, r, seed in (((0.09, 0.800, -0.05), 0.050, 8, 0.0165, 4), ((-0.09, 1.000, -0.06), 0.046, 7, 0.0150, 5), (tuple(h.at(-0.060, 0.085, 0.060)), 0.030, 4, 0.0120, 6)):
        K.crust(veg, 'balane', f, c, w, n, r, seed)
    K.starfish(veg, 'etoile', f, (0.10, 0.930, 0.0), 0.050, 3, turn_=0.8)
    prow = [wood] + bag.objects('fer', 50) + bits.objects('pointes', 40) + veg.objects('mer_proue', 80, fix=False)

    lines_ = [L.spline(q, 24).astype(F) for q in locks]
    brows = [np.array([h.at(s * x, y, z) for x, y, z in L.spline(brow, 24)], F) for s in (-1, 1)]
    red = [h.pts([(s * x, y, z) for x, y, z in L.spline(q, 14)]).astype(F) for s in (-1, 1) for q in ([(0.092, -0.034, 0.01), (0.082, -0.042, 0.10), (0.068, -0.034, 0.19), (0.054, -0.008, 0.262), (0.032, 0.020, 0.310)], [(0.090, -0.074, 0.00), (0.070, -0.108, 0.09), (0.053, -0.140, 0.18), (0.040, -0.152, 0.250)])]
    red += [h.pts(L.spline(q, 14)).astype(F) for q in ([(0, 0.058, 0.302), (0, 0.108, 0.322), (0, 0.140, 0.296), (0, 0.130, 0.260)], [(0, -0.180, 0.250), (0, -0.194, 0.286), (0, -0.224, 0.288), (0, -0.230, 0.262)])]

    def near(t, many, r):
        d = np.full(len(t), 9.0, F)
        for line in many:
            lo, hi = line.min(0) - r * 2, line.max(0) + r * 2
            m = np.nonzero(np.all((t.P >= lo) & (t.P <= hi), 1))[0]
            if len(m):
                d[m] = np.minimum(d[m], L.seg_dist(t.P[m], line)[0])
        return d

    def bois_proue(t):
        """Bois sculpté battu par les vagues : veines, fentes, restes de peinture au creux."""
        P = t.P
        c, h_ = M.timber(t, (58, 45, 32), (124, 100, 72), 5, axis=1, rings=58, crack=0.9)
        c = L.mix(c, (106, 98, 86), L.step(-0.05, 0.4, L.pmap(lambda p: L.fbm(p, 6, 3, 8), P)) * 0.55)
        flake = 0.62 * L.pmap(lambda p: L.fbm(p, np.array([34, 7, 34], F), 4, 11), P) + 0.30 * L.pmap(lambda p: L.fbm(p, 5, 2, 10), P) - 0.46 * L.step(28, 120, t.C2)
        keep = L.step(-0.20, -0.14, flake)
        tint = 0.86 + 0.22 * L.pmap(lambda p: L.fbm(p, 30, 2, 12), P)
        q = (P - h.o.astype(F)) @ h.R.astype(F)  # repère de la tête : x, haut, arrière
        neck = L.step(1.16, 1.06, P[:, 1]) * L.step(0.585, 0.60, P[:, 1])
        # cou : écailles gravées en rangs
        ang = np.arctan2(P[:, 0], -P[:, 2])
        row = np.floor(P[:, 1] / 0.040)
        u = (ang * 14 / math.tau + 0.5 * (row % 2)) % 1 - 0.5
        v = P[:, 1] / 0.040 - row
        lobe = np.sqrt((u * 1.9) ** 2 + (1 - v) ** 2)
        rim = np.exp(-(((lobe - 0.93) / 0.075) ** 2))
        inside = L.step(0.95, 0.85, lobe)
        c = L.mix(c, np.array((36, 54, 60), F) * tint[:, None], keep * neck * inside * 0.90)
        c = L.mix(c, np.array((168, 156, 124), F) * tint[:, None], keep * neck * rim * 0.55)
        h_ = h_ + (0.0024 * inside * (0.4 + 0.6 * lobe) - 0.0020 * L.step(0.95, 1.03, lobe)) * neck
        face = L.step(1.10, 1.18, P[:, 1])
        c = L.mix(c, np.array((38, 56, 62), F) * tint[:, None], keep * face * 0.88)
        mane = np.minimum(near(t, lines_, 0.03), near(t, brows, 0.03))
        w = L.step(0.032, 0.026, mane)
        c = L.mix(c, np.array((150, 98, 34), F) * tint[:, None], L.step(-0.27, -0.20, flake) * w * 0.94)
        lip = near(t, red, 0.024)
        c = L.mix(c, np.array((126, 38, 28), F) * tint[:, None], L.step(-0.27, -0.20, flake) * L.step(0.024, 0.018, lip) * 0.94)
        mouth = L.step(0.085, 0.070, np.abs(q[:, 0])) * L.step(-0.030, -0.045, q[:, 1]) * L.step(-0.165, -0.150, q[:, 1]) * (q[:, 2] < 0.02) * L.step(0.55, 0.30, t.O)
        c = L.mix(c, (74, 18, 16), mouth * 0.8)
        c = L.mix(c, np.minimum(c * 1.16 + 6, 255), L.step(20, 110, t.C2) * 0.40)          # arêtes usées
        c = L.mix(c, (164, 164, 152), L.step(0.14, 0.42, L.pmap(lambda p: L.fbm(p, 11, 3, 13), P)) * 0.26)   # sel
        tongue = near(t, [h.pts(L.spline([(0, -0.106, 0.05), (0, -0.120, 0.15), (0, -0.114, 0.24), (0, -0.080, 0.312), (0, -0.046, 0.336)], 16)).astype(F)], 0.036)
        c = L.mix(c, np.array((138, 44, 34), F) * tint[:, None], L.step(0.036, 0.030, tongue) * L.step(-0.30, -0.22, flake) * (q[:, 1] > -0.150) * 0.92)
        broken = L.step(-0.215, -0.235, P[:, 1])
        return L.mix(c, (150, 122, 84), broken * 0.6), h_

    def nacre(t):
        a = t.S
        n = L.pmap(lambda p: L.fbm(p, 60, 3, 4), t.P)
        c = L.mix((150, 136, 100), (98, 118, 106), L.step(-0.3, 0.3, n + 0.3 * np.sin(a * 22)))
        c = L.mix(c, (54, 44, 32), L.step(0.36, 0.72, a) * 0.9)
        c = L.mix(c, (30, 24, 20), L.step(0.05, 0.02, np.abs(a - 0.275)) * 0.7)
        c = L.mix(c, (22, 18, 17), L.step(0.185, 0.160, a))
        up_ = (t.N @ HELD_UP.astype(F))
        c = c * (1 - 0.50 * L.step(0.10, 0.75, up_))[:, None]
        return L.mix(c, (112, 102, 90), L.step(0.045, 0.02, np.abs(a - 0.075)) * 0.5), np.zeros(len(t), F)

    def poignee(t):
        """Filin serré tour contre tour autour de la poignée."""
        ph = (t.S / 0.0205 + t.V / 0.33) % 1
        c, h_ = M.leather(t, (52, 42, 28), (128, 108, 74), seed=12)
        up = np.sqrt(np.clip(1 - ((ph - 0.5) / 0.47) ** 2, 0, 1))
        lay = np.sin(t.V * 300 + ph * 5.0)
        c = c * (0.34 + 0.66 * up + 0.10 * lay * up)[:, None]
        return c, h_ + 0.0042 * up + 0.0005 * lay

    recipes = {
        'bois_proue': bois_proue, 'metal_nacre': nacre,
        'ivoire': lambda t: M.ivory(t, (128, 100, 56), (208, 192, 146), 3),
        'metal_cercle': lambda t: M.iron(t, (54, 50, 48), (98, 92, 86), (112, 58, 32), 0.75, 7),
        'metal_clou': lambda t: M.iron(t, (58, 54, 52), (108, 102, 96), (112, 58, 32), 0.5, 8, dents=0.5),
    }
    swatches = {**sea_tiles(), 'poignee': T.Swatch(poignee, 0.50, 0.36, 1.2)}
    density = lambda ob, p: np.where(p[:, 1] > 1.10, 1.45, 1.0) if ob.name == 'proue' else np.full(len(p), 1.6 if 'nacre' in ob.name else 1.0)
    zones = lambda ob, p: np.where(p[:, 1] > 1.10, 1, 0) if ob.name == 'proue' else None
    return T.finish({'massue_troll': prow}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, swatches, density=density, regions=zones, up=HELD_UP, lay=((1, 0, 0), (0, 0, 1), (0, -1, 0)), **QUALITY)


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        build_body()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_prow()
