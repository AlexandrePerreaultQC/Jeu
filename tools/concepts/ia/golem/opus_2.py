"""Golem de magma n° 2 d'Opus : l'Idole d'obsidienne.

La lave a refroidi d'un coup : elle est devenue verre. Un colosse couvert de plaques taillées, le
visage poli d'une idole qui pleure du feu, une chevelure et une cape de lames noires et, derrière une
cage de crocs, le cœur du volcan qui bat encore.

python opus_2.py <copie du jeu> <dossier de sortie> [brouillon]
"""
import math
import os
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), HERE]
import random

import numpy as np

import coulee as G
import armurerie as R
import commun as C
import forme
import opus_lib as L
import opus_peinture as T
import verre as V

F = np.float32
STEP = 1.45 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)

HEAD_AT, HEAD = np.array([0.0, 1.745, -0.125]), 0.90
HEART = np.array([0.0, 1.330, -0.030])
CORE = 0.006                                      # recul de la lave sous le corps nu
# Chevelure de lames : rang (hauteur et recul du pied, inclinaison en arrière), lames (angle depuis le haut, longueur, demi-largeur)
CROWN = (
    dict(at=(0.158, 0.168, -0.262), lean=0.62, blades=((0.0, 0.290, 0.040), (0.27, 0.235, 0.034), (0.54, 0.280, 0.037), (0.82, 0.215, 0.032), (1.12, 0.250, 0.034), (1.44, 0.200, 0.030))),
    dict(at=(0.158, 0.190, -0.110), lean=0.46, blades=((0.0, 0.520, 0.052), (0.27, 0.400, 0.043), (0.56, 0.465, 0.047), (0.86, 0.350, 0.040), (1.18, 0.400, 0.042), (1.52, 0.290, 0.036), (1.90, 0.260, 0.032))),
    dict(at=(0.150, 0.170, -0.010), lean=0.95, blades=((0.18, 0.400, 0.046), (0.52, 0.440, 0.046), (0.88, 0.360, 0.040), (1.24, 0.340, 0.040), (1.62, 0.300, 0.036), (2.00, 0.270, 0.034))),
    dict(at=(0.105, 0.110, 0.060), lean=1.70, blades=((0.0, 0.360, 0.046), (0.42, 0.330, 0.044), (0.90, 0.300, 0.040), (1.40, 0.280, 0.038), (1.90, 0.260, 0.036), (2.50, 0.250, 0.036))),
)
# Cape : rangs de lames qui pendent (hauteur, demi-largeur du rang, recul, longueur, nombre)
CAPE = ((1.500, 0.300, 0.205, 0.300, 6), (1.330, 0.300, 0.240, 0.320, 7), (1.150, 0.262, 0.235, 0.330, 6), (0.980, 0.225, 0.215, 0.340, 5))


def body_shape():
    f = L.Field(L.ticks(-0.680, 0.680, 0.0076 * STEP), L.ticks(0.580, 1.720, 0.0076 * STEP), L.ticks(-0.370, 0.320, 0.0076 * STEP))
    f.ell((0, 1.360, 0.010), (0.350, 0.235, 0.232), 0.02)
    f.ell((0, 1.485, 0.030), (0.410, 0.130, 0.185), 0.04)
    f.ell((0.445, 1.460, 0.010), (0.170, 0.150, 0.165), 0.02, (0, 0, -0.25), both=True)
    f.path([(0, 1.240, 0.0), (0, 1.040, 0.0), (0, 0.900, 0.0)], [0.272, 0.212, 0.216], 0.03, 20, flat=((0, 0, 1), 0.84))
    f.ell((0, 0.795, 0.0), (0.292, 0.140, 0.200), 0.03)
    f.path([(0, 1.500, -0.010), (0, 1.620, -0.060)], [0.130, 0.105], 0.03, 10)
    return f


def build_torso(bag):
    f = body_shape()
    skin = V.Mosaic(5, gap=0.015, lift=0.036, sink=0.030, tilt=0.19, facets=5)
    split = np.array([(0.008, 1.590, -0.250), (-0.006, 1.450, -0.262), (0.0, 1.330, -0.262), (0.010, 1.180, -0.245), (-0.004, 1.020, -0.210)])
    for p in f.settle(L.spline(split, 11)):                                           # le cœur : pas de plaque ici
        skin.add(p, (0, 0, -1), False)
    heart = lambda p: abs(p[0]) < 0.115 and 1.03 < p[1] < 1.58 and p[2] < -0.05
    for x, y, z in ((0.205, 1.400, -0.22), (0.170, 1.215, -0.24), (0.110, 1.075, -0.21), (0.175, 1.545, -0.18), (0.330, 1.330, -0.14)):   # plaques de poitrine, en regard
        for s in (-1, 1):
            p = f.settle(np.array([[s * x, y + 0.012 * s, z]]))[0]
            skin.add(p, f.normal(p[None], 0.03)[0])
    skin.sow(f, 60, (-0.64, 0.68, -0.34), (0.64, 1.62, 0.32), 0.172, heart)
    skin.sow(f, 60, (-0.64, 0.66, -0.34), (0.64, 1.66, 0.32), 0.118, heart)
    skin.build(bag, 'metal_plaques', 0.150)
    f.d += F(CORE)
    f.path(split, [0.010, 0.074, 0.104, 0.066, 0.008], 0.010, 40, 'cut')
    f.ell(HEART, (0.120, 0.185, 0.130), 0.02)
    f.push(lambda p, n: 0.004 * L.fbm(p, 14, 3, 5) + 0.012 * L.fbm(p, 9, 3, 6) * (np.abs(p[:, 0]) < 0.13) * (p[:, 2] < -0.05))
    return skin, f


def build_head():
    fine = 0.0044 * STEP
    f = L.Field(L.ticks(-0.220, 0.220, fine), L.ticks(1.350, 2.060, fine), L.ticks(-0.450, 0.130, fine))
    h = C.old_head(f, HEAD_AT, scale=HEAD, age=0, gaunt=1.10, frown=0.7, brow=1.20, hook=0.20, nose=0.60, slant=0.20, lids=0.44, droop=0.0, ears=False, neck=False, tip=0.55)
    # traits taillés : nez droit, crête du front, arcades en lame, pommettes, lame au menton
    h.path([(0, 0.040, 0.250), (0, -0.030, 0.274), (0, -0.108, 0.300)], [0.010, 0.0150, 0.0175], 0.010, 24, flat=((0, 0, 1), 0.9))
    h.box((0, -0.060, 0.352), (0.060, 0.120, 0.030), 0.006, 0.006, (0.26, 0, 0), 'cut')
    h.box((0, -0.150, 0.316), (0.05, 0.012, 0.05), 0.004, 0.004, None, 'cut')
    h.path([(0, 0.040, 0.252), (0, 0.120, 0.242), (0, 0.210, 0.184)], [0.008, 0.011, 0.008], 0.014, 30)
    h.path([(0.012, 0.028, 0.258), (0.064, 0.060, 0.252), (0.128, 0.094, 0.196), (0.186, 0.140, 0.100)], [0.010, 0.0165, 0.0145, 0.003], 0.006, 34, both=True)
    h.path([(0.050, -0.086, 0.194), (0.108, -0.058, 0.190), (0.168, -0.010, 0.106)], [0.004, 0.0165, 0.008], 0.020, 28, both=True)
    h.path([(0, -0.246, 0.206), (0, -0.330, 0.222), (0, -0.420, 0.216)], [0.040, 0.030, 0.003], 0.012, 20, flat=((0, 0, 1), 0.55))
    h.path([(0.152, -0.070, 0.030), (0.144, -0.180, 0.070), (0.096, -0.262, 0.150)], [0.030, 0.026, 0.016], 0.012, 24, both=True)
    h.ell((0, -0.184, 0.192), (0.062, 0.044, 0.030), 0.022)                               # bouche : lèvres pleines et closes
    h.path([(-0.066, -0.186, 0.196), (-0.022, -0.170, 0.229), (0, -0.174, 0.232), (0.022, -0.170, 0.229), (0.066, -0.186, 0.196)], [0.006, 0.0135, 0.0125, 0.0135, 0.006], 0.008, 30)
    h.path([(-0.056, -0.198, 0.198), (0, -0.206, 0.227), (0.056, -0.198, 0.198)], [0.006, 0.0155, 0.006], 0.008, 24)

    chips = V.Flakes(41)                                                               # grands éclats symétriques : front, tempes, joues, mâchoire
    for x, y, z, r, deep in ((0.082, 0.150, 0.18, 0.150, 0.0110), (0.060, 0.232, 0.12, 0.130, 0.0100), (0.150, 0.110, 0.06, 0.120, 0.0110), (0.120, -0.105, 0.16, 0.085, 0.0080), (0.136, -0.200, 0.10, 0.095, 0.0090), (0.066, -0.250, 0.20, 0.080, 0.0060), (0.176, 0.010, 0.02, 0.120, 0.0090)):
        for s in (-1, 1):
            p = f.settle(h.at(s * x, y, z)[None])[0]
            chips.bite(f, p, f.normal(p[None], 0.02)[0].astype(float), r, deep, 0.0016)
    marks = [f.line(h.pts([(-0.064, 0.094 + 0.030 * k, 0.232), (0, 0.068 + 0.030 * k, 0.262), (0.064, 0.094 + 0.030 * k, 0.232)]), 20) for k in range(3)]   # chevrons du front, stries des joues
    marks += [f.line(h.pts([(s * (0.112 + 0.004 * k), -0.108 - 0.026 * k, 0.186), (s * 0.140, -0.126 - 0.026 * k, 0.140), (s * 0.160, -0.128 - 0.026 * k, 0.080)]), 16) for k in range(3) for s in (-1, 1)]
    for q in marks:
        f.stroke(q, 0.0062, 0.0055, 0.0, 0.7)
    mouth = f.line(h.pts([(-0.076, -0.197, 0.20), (-0.050, -0.188, 0.224), (-0.020, -0.186, 0.240), (0, -0.190, 0.243), (0.020, -0.186, 0.240), (0.050, -0.188, 0.224), (0.076, -0.197, 0.20)]), 40)
    f.stroke(mouth, 0.0058, 0.0090, 0.0, 0.7)
    tears = [f.line(h.pts([(s * 0.082, -0.036, 0.215), (s * 0.090, -0.090, 0.205), (s * 0.088, -0.165, 0.190), (s * (0.080 if s > 0 else 0.092), -0.235 - 0.02 * s, 0.170)]), 22) for s in (-1, 1)]
    cracks = R.fracture(f, h.at(-0.030, 0.110, 0.24), (-0.55, 0.9, 0.2), 0.15, 5, 0.018, 0.70, 0.45) + R.fracture(f, h.at(-0.096, 0.040, 0.21), (-0.9, -0.5, 0.0), 0.12, 14, 0.016, 0.70, 0.3)
    for q in tears:
        f.stroke(q, 0.0075, 0.0060, 0.0, 0.9)
    for q in cracks:
        f.stroke(q, 0.0048, 0.0050, 0.0, 0.6)
    return f, h, tears, cracks, marks, chips, mouth


def build_blades(bag):
    """Chevelure, épaules, cape, hanches et crocs de la poitrine."""
    g = random.Random(5)
    m_ = 'metal_lame'
    for row in CROWN:
        rx, ry, z = row['at']
        for a, ln, w in row['blades']:
            for s in ((1,) if a == 0 else (-1, 1)):
                out = np.array([s * math.sin(a), math.cos(a), 0.0])
                p = np.array([out[0] * rx, HEAD_AT[1] + 0.055 + out[1] * ry, z + 0.05 * a])
                d = L.unit(out + (0, 0.10, row['lean']))
                ln_ = ln * g.uniform(0.94, 1.06)
                V.shard(bag, m_, [p - d * 0.055, p + d * ln_ * 0.45, p + d * ln_ + (0, 0.012, 0.018)], w, w * 0.30, (s * 0.20 * math.sin(a), 0.35, -1), g, 11)
    for s in (-1, 1):
        m = np.array([s, 1, 1])
        for base, mid, tip, w in (                                                     # épaules
            ((0.420, 1.500, 0.020), (0.548, 1.730, 0.040), (0.610, 2.010, 0.080), 0.066),
            ((0.480, 1.500, 0.000), (0.655, 1.670, 0.010), (0.800, 1.860, 0.030), 0.060),
            ((0.400, 1.500, -0.070), (0.500, 1.670, -0.115), (0.565, 1.850, -0.140), 0.050),
            ((0.410, 1.490, 0.110), (0.520, 1.680, 0.170), (0.600, 1.890, 0.240), 0.054),
            ((0.320, 1.540, 0.080), (0.362, 1.700, 0.125), (0.390, 1.870, 0.180), 0.044),
            ((0.500, 1.470, 0.090), (0.660, 1.590, 0.130), (0.775, 1.720, 0.175), 0.046),
        ):
            V.shard(bag, m_, [np.array(q) * m for q in (base, mid, tip)], w, w * 0.34, (0.25 * s, 0.1, -1.0), g, 11)
        for base, mid, tip, w in (                                                     # hanches
            ((0.270, 0.860, -0.090), (0.385, 0.700, -0.110), (0.428, 0.510, -0.105), 0.062),
            ((0.290, 0.860, 0.030), (0.398, 0.690, 0.030), (0.440, 0.470, 0.030), 0.064),
            ((0.260, 0.860, 0.130), (0.370, 0.700, 0.155), (0.415, 0.530, 0.160), 0.056),
        ):
            V.shard(bag, m_, [np.array(q) * m for q in (base, mid, tip)], w, w * 0.32, (s, 0.25, 0), g, 10)
        V.shard(bag, m_, [(s * 0.090, 0.850, -0.170), (s * 0.112, 0.700, -0.232), (s * 0.118, 0.560, -0.246)], 0.052, 0.018, (0.25 * s, 0.1, -1), g, 9)
        for k, (y, drop) in enumerate(((1.512, 0.050), (1.424, 0.060), (1.330, 0.054), (1.238, 0.040), (1.152, 0.022))):   # crocs, en quinconce
            y = y - 0.024 * (s > 0)
            wide = (0.150, 0.180, 0.190, 0.172, 0.138)[k]
            V.shard(bag, m_, [(s * wide, y + 0.014, -0.205), (s * wide * 0.62, y + 0.006, -0.284), (-s * 0.024, y - drop, -0.280)], 0.034, 0.015, (0, 0.55, -1), g, 9)
    V.shard(bag, m_, [(0, 0.860, -0.170), (0, 0.660, -0.246), (0, 0.420, -0.250)], 0.070, 0.022, (0, 0.15, -1), g, 11)
    for i, (y, wide, z, ln, count) in enumerate(CAPE):
        for k in range(count):
            x = (k - (count - 1) / 2) / ((count - 1) / 2) * wide
            z_ = z - 0.55 * x * x
            fan = x * 0.32 + g.uniform(-0.015, 0.015)
            l_ = ln * g.uniform(0.90, 1.10) * (1.12 - 0.5 * abs(x))
            V.shard(bag, m_, [(x, y + 0.02, z_ - 0.030), (x + fan * 0.4, y - l_ * 0.45, z_ + 0.052), (x + fan, y - l_, z_ + 0.060 + 0.012 * i)], 0.058, 0.0165, (0.8 * x, 0.12, 1), g, 9)


def build_body():
    print('torse', flush=True)
    bag, glow, plates = L.Kitbag(), L.Kitbag(), L.Kitbag()
    skin, lava = build_torso(plates)
    print('tête', flush=True)
    head, h, tears, cracks, marks, chips, mouth = build_head()
    build_blades(bag)
    for s in (-1, 1):
        R.orb(glow, 'lueur_oeil', h.at(s * 0.080, -0.002, 0.185), 0.0320 * HEAD, h.R @ np.array([s * 0.05, -0.08, -1.0]), 6, 12)
    print('allègement', flush=True)
    coeur = lava.object('coeur', 'lueur_coeur', 3400, lambda p: np.where((np.abs(p[:, 0]) < 0.13) & (p[:, 2] < -0.05) & (p[:, 1] > 1.0), 0.5, 1.3), keep_largest=False)
    visage = head.object('visage', 'metal_visage', 5200, lambda p: np.where(p[:, 2] < -0.20, 0.55, 1.5), keep_largest=False)
    R.crumbs(visage, 60)
    L.cull(visage, lambda p: (p[:, 1] < 1.58) & (p[:, 2] > -0.12))
    return [coeur, visage] + plates.objects('plaques', 4, fix=False) + bag.objects('lames', 4, fix=False) + glow.objects('lueurs', 70), dict(skin=skin, h=h, head=head, tears=tears, cracks=cracks, marks=marks, chips=chips, mouth=mouth)


def limb(name, f, skin, bag, joint, reach, lava_tris):
    """Plaques et lave d'un membre ; joint : hauteur de l'articulation, laissée nue."""
    skin.build(bag, 'metal_plaques_' + name, reach)
    f.d += F(CORE)
    f.push(lambda p, n: 0.004 * L.fbm(p, 14, 3, 5) + 0.008 * L.fbm(p, 16, 3, 6) * L.step(0.05, 0.02, np.abs(p[:, 1] - joint)))
    return f.object('coeur_' + name, 'lueur_coeur', lava_tris)


def bare_joint(skin, y, r, half, count=6):
    """Places vides autour d'une articulation : les plaques s'y arrêtent."""
    for a in np.arange(count) / count * math.tau:
        n = np.array([math.sin(a), 0, -math.cos(a)])
        for s in (-1, 1):
            skin.add(n * r + (0, y + s * half, 0), n, False)


def build_arm():
    print('bras', flush=True)
    g = random.Random(11)
    s_ = 0.0054 * STEP
    f = L.Field(L.ticks(-0.240, 0.240, s_), L.ticks(-0.880, 0.200, s_), L.ticks(-0.240, 0.240, s_))
    f.ell((0, -0.010, 0), (0.150, 0.150, 0.155), 0.02)
    f.path([(0, -0.080, 0), (0, -0.250, 0), (0, -0.390, 0)], [0.118, 0.100, 0.080], 0.03, 20)
    f.path([(0, -0.390, 0.0), (0, -0.460, 0.0), (0, -0.560, -0.010), (0, -0.700, -0.010), (0, -0.770, -0.010)], [0.080, 0.110, 0.146, 0.112, 0.092], 0.03, 30)
    f.ell((0, -0.780, -0.008), (0.112, 0.062, 0.078), 0.02)
    skin = V.Mosaic(23, gap=0.013, lift=0.030, sink=0.026, tilt=0.20)
    bare_joint(skin, -0.392, 0.080, 0.022)
    skin.sow(f, 60, (-0.17, -0.84, -0.17), (0.17, 0.15, 0.17), 0.112, lambda p: abs(p[1] + 0.392) < 0.060)
    bag = L.Kitbag()
    core = limb('bras', f, skin, bag, -0.392, 0.105, 1300)
    m_ = 'metal_lame'
    V.shard(bag, m_, [(0, -0.450, 0.080), (0, -0.375, 0.200), (0, -0.290, 0.345)], 0.050, 0.017, (1, 0, 0), g, 10)       # lame du coude
    for s in (-1, 1):
        V.shard(bag, m_, [(s * 0.105, -0.490, 0.020), (s * 0.186, -0.650, 0.030), (s * 0.222, -0.830, 0.045)], 0.050, 0.017, (0.3, 0.1, 1.0), g, 10)
        V.shard(bag, m_, [(s * 0.060, 0.060, 0.0), (s * 0.110, 0.180, 0.020), (s * 0.140, 0.310, 0.050)], 0.046, 0.016, (0.3 * s, 0.1, -1.0), g, 9)
    claw = ((0, 0.86), (0.35, 1.0), (0.72, 0.66), (1.0, 0.0))
    for x, reach in ((-0.088, 0.0), (-0.030, 0.026), (0.030, 0.026), (0.088, 0.0)):                                # griffes
        V.shard(bag, m_, [(x, -0.785, -0.030), (x * 1.24, -0.892, -0.104), (x * 1.30, -0.996 - reach, -0.056)], 0.0310, 0.0190, (0.0, 0.4, -1), g, 9, claw)
    for x in (-0.050, 0.050):
        V.shard(bag, m_, [(x, -0.790, 0.040), (x * 1.3, -0.882, 0.108), (x * 1.3, -0.972, 0.072)], 0.0300, 0.0190, (0.0, 0.4, 1), g, 8, claw)
    return [core] + bag.objects('lames_bras', 4, fix=False), skin


def build_leg():
    print('jambe', flush=True)
    g = random.Random(17)
    s_ = 0.0054 * STEP
    f = L.Field(L.ticks(-0.200, 0.200, s_), L.ticks(-0.730, 0.160, s_), L.ticks(-0.240, 0.220, s_))
    f.ell((0, -0.010, 0), (0.138, 0.130, 0.142), 0.02)
    f.path([(0, -0.050, 0), (0, -0.180, 0), (0, -0.310, -0.004)], [0.124, 0.110, 0.080], 0.03, 20)
    f.path([(0, -0.310, -0.004), (0, -0.380, -0.012), (0, -0.460, -0.014), (0, -0.590, 0.0), (0, -0.650, -0.010)], [0.080, 0.102, 0.120, 0.088, 0.098], 0.03, 30)
    f.ell((0, -0.655, -0.030), (0.112, 0.060, 0.125), 0.02)
    skin = V.Mosaic(31, gap=0.013, lift=0.030, sink=0.026, tilt=0.20)
    bare_joint(skin, -0.306, 0.082, 0.018)
    skin.sow(f, 50, (-0.15, -0.66, -0.16), (0.15, 0.12, 0.16), 0.108, lambda p: abs(p[1] + 0.306) < 0.055 or p[1] < -0.645)
    bag = L.Kitbag()
    core = limb('jambe', f, skin, bag, -0.306, 0.100, 1100)
    m_ = 'metal_lame'
    V.shard(bag, m_, [(0, -0.470, -0.105), (0, -0.340, -0.165), (0, -0.180, -0.196)], 0.058, 0.020, (0, 0.2, -1), g, 10)          # genouillère
    toe = ((0, 0.86), (0.40, 1.0), (0.75, 0.70), (1.0, 0.0))
    for x, turn, ln in ((-0.066, -0.44, 0.215), (0.0, 0.0, 0.250), (0.066, 0.44, 0.215)):
        d = np.array([math.sin(turn), 0, -math.cos(turn)])
        p = np.array([x, -0.640, -0.050])
        V.shard(bag, m_, [p, p + d * ln * 0.55 + (0, -0.018, 0), p + d * ln + (0, -0.050, 0)], 0.050, 0.026, (0, 1, 0.1), g, 8, toe)
    V.shard(bag, m_, [(0, -0.640, 0.050), (0, -0.660, 0.125), (0, -0.692, 0.205)], 0.046, 0.024, (0, 1, -0.1), g, 7, toe)
    return [core] + bag.objects('lames_jambe', 4, fix=False), skin


def main():
    corps, info = build_body()
    bras, arm = build_arm()
    jambe, leg = build_leg()

    def torse(t):
        c, h = V.tesserae(t, info['skin'], 3)
        x, y, z = t.P.T
        d = np.hypot(x / 0.110, (y - 1.320) / 0.285)
        return V.through(c, L.step(1.45, 0.92, d) * (z < -0.05) * 0.42), h

    def visage(t):
        c, h = V.obsidian(t, info['chips'], None, 8, sheen=0.55, thin=0.0, bright=0.62)
        c = c * F(0.80)
        q = info['h']
        k = np.max([L.step(0.050, 0.022, np.linalg.norm(t.P - q.at(s * 0.080, -0.002, 0.196).astype(F), axis=1)) for s in (-1, 1)], 0)
        c = V.through(c, k * 0.46)
        d = R.near_lines(t.P, info['marks'], 0.02)
        c = L.mix(c, (6, 5, 8), L.step(0.0062, 0.0040, d) * 0.85)
        c = V.through(c, L.step(0.0036, 0.0010, d) * 0.85)
        c = V.crack_paint(t, c, info['cracks'], 0.0030, 0.016, force=0.8)
        c = V.crack_paint(t, c, info['tears'], 0.0046, 0.022, force=0.9)
        c = V.crack_paint(t, c, [info['mouth']], 0.0026, 0.012, force=0.55)
        nape = L.step(1.52, 1.44, t.P[:, 1]) * 0.35 + L.step(-0.05, 0.04, t.P[:, 2]) * 0.45
        return V.through(c, nape), h

    def coeur(t):
        n = L.pmap(lambda p: L.fbm(p, 12, 4, 5), t.P)
        r = L.pmap(lambda p: L.ridges(p, 11, 3, 7), t.P)
        d1, d2, k = L.pmap(lambda p: L.cells(p, 13, 4), t.P + 0.03 * n[:, None])
        v = 0.60 + 0.50 * n - 0.42 * L.step(0.60, 0.92, r) + 0.24 * L.step(0.22, 0.02, d2 - d1)
        near = L.step(0.22, 0.06, np.linalg.norm(t.P - HEART.astype(F) - np.array([0, 0, -0.12], F), axis=1))
        return G.heat(np.clip(v + 0.20 * near, 0.10, 0.98), V.CRIMSON), 0.0

    recipes = {
        'metal_plaques': torse, 'metal_visage': visage, 'lueur_coeur': coeur,
        'metal_plaques_bras': lambda t: V.tesserae(t, arm, 7), 'metal_plaques_jambe': lambda t: V.tesserae(t, leg, 9),
    }
    swatches = {
        'lueur_oeil': T.Swatch(G.eye_tile((255, 220, 176), (255, 92, 60), (120, 8, 16)), 0.06, 0.06, 1.2, unit=True, shade=1.0),
        'metal_lame': T.Swatch(V.shard_paint(), 0.62, 2 * V.EDGE, 1.0, v0=-V.EDGE, variants=3, shade=1.0),
    }

    def density(ob, p):
        if ob.name == 'visage':
            return np.where(p[:, 2] < -0.18, 1.9, 0.8)
        return np.full(len(p), 1.0 if 'plaques' in ob.name else 0.45)

    def regions(ob, p):
        if ob.name == 'visage':
            return np.where(p[:, 2] < -0.06, 0, 1)
        return None

    print('peinture', flush=True)
    T.finish({'golem_corps': corps, 'golem_bras': bras, 'golem_jambe': jambe}, os.path.join(DEST, 'golem.png'), os.path.join(DEST, 'golem.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


if __name__ == '__main__':
    forme.clear()
    main()
