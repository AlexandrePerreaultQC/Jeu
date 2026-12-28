"""Sorcier des pierres n° 2 d'Opus : l'Astronome.

Il lit les étoiles entre les pierres levées, et elles lui obéissent. Sa tête est au centre d'une
sphère armillaire de laiton posée sur ses épaules, où tournent des planètes de pierre polie ; au bout
de l'axe luit l'étoile fixe. Sa houppelande de velours nuit porte la carte du ciel. Astrolabe,
grimoire, sablier et étuis à la ceinture ; dans chaque main, une étoile prise entre deux anneaux.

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

import commun as C
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
rnd = random.Random(222)
FLESH = {name: (0.82, 1.03, 1.08) for name in ('derme_tete', 'derme_main')}
NIGHT, DUSK = (14, 17, 28), (44, 53, 78)
IVORY = ((128, 126, 128), (206, 202, 194))

GOWN = ((0.03, 0.330, 0.318, 0.318), (0.50, 0.262, 0.236, 0.236), (0.95, 0.192, 0.150, 0.155), (1.04, 0.196, 0.152, 0.158), (1.22, 0.232, 0.168, 0.165), (1.40, 0.262, 0.146, 0.158), (1.48, 0.196, 0.112, 0.128), (1.57, 0.086, 0.086, 0.090))
COAT = ((0.03, 0.520, 0.470, 0.560), (0.45, 0.400, 0.352, 0.400), (0.95, 0.284, 0.226, 0.240), (1.22, 0.306, 0.216, 0.228), (1.40, 0.312, 0.182, 0.210), (1.50, 0.212, 0.144, 0.170), (1.58, 0.118, 0.116, 0.130))
OPENING = ((0.03, 0.50, 0.95, 1.30, 1.58), (0.190, 0.140, 0.098, 0.092, 0.058))
HEAD_AT = (0.0, 1.655, -0.050)
SPHERE = np.array([0.0, 1.715, 0.062])
CAGE = 0.300  # rayon de la sphère armillaire
MAP = (0.80, 0.285)  # carte du ciel dans le dos : hauteur du centre, rayon
SKY = [  # constellations inventées, dans un disque de rayon 1
    [(-0.62, 0.16), (-0.44, 0.02), (-0.20, 0.00), (-0.02, 0.14), (-0.20, 0.00), (-0.22, 0.34), (-0.44, 0.02)],            # la barque
    [(0.10, 0.62), (0.26, 0.48), (0.46, 0.44), (0.60, 0.26), (0.46, 0.44), (0.40, 0.66)],                                  # la faux
    [(0.18, 0.04), (0.38, -0.06), (0.60, -0.02), (0.72, -0.20), (0.38, -0.06), (0.30, -0.28), (0.44, -0.42)],              # le cerf
    [(-0.60, -0.30), (-0.42, -0.24), (-0.30, -0.42), (-0.46, -0.52), (-0.60, -0.30)],                                       # la pierre levée
    [(-0.10, -0.24), (0.06, -0.38), (0.00, -0.60), (0.18, -0.70)], [(-0.40, 0.56), (-0.22, 0.68), (-0.02, 0.60)],
]


def hem_line(a):
    return 0.036 + 0.010 * np.sin(a * 4 + 1) + 0.006 * np.sin(a * 11)


# =============================================================================
# Corps
# =============================================================================

def build_body():
    print('étoffes', flush=True)
    ax = (L.ticks(-0.62, 0.62, 0.0056 * STEP), L.ticks(0.02, 1.62, 0.0056 * STEP), L.ticks(-0.56, 0.62, 0.0056 * STEP))
    gown_ = C.Sheath(0.02, 1.62, lambda Y, Q: C.oval(Y, Q, GOWN) + C.drape(Y, Q, 0.98, 0.03, 23, 0.022, 13, gather=0.005) + 0.5 * C.drape(Y, Q, 1.02, 1.40, 19, 0.009, 15, wave=0.0) * (Y > 1.0))
    coat_ = C.Sheath(0.02, 1.62, lambda Y, Q: C.oval(Y, Q, COAT) + C.drape(Y, Q, 1.44, 0.03, 17, 0.060, 21, start=0.50, sharp=1.7))
    gown = L.Field(*ax)
    gown.shape(lambda X, Y, Z: np.maximum(gown_.dist(X, Y, Z), np.maximum(F(0.045) - Y, Y - F(1.585))), (-0.6, 0.0, -0.6), (0.6, 1.7, 0.6), 0.004)
    coat = L.Field(*ax)
    C.shell(coat, coat_, 0.0160, (-0.7, 0.0, -0.7), (0.7, 1.7, 0.7), 0.004, C.open_front(OPENING, hem_line, 1.585))
    # camail : plastron de cuir bleu gravé, bas festonné
    yoke_ = C.Sheath(1.16, 1.62, lambda Y, Q: C.oval(Y, Q, COAT) + 0.024 + 0.30 * C.drape(Y, Q, 1.44, 0.03, 17, 0.060, 21, start=0.50, sharp=1.7), pas=0.002)
    scallop = lambda a: 1.318 - 0.052 * np.abs(np.cos(a * 5.5)) ** 0.7 - 0.075 * np.clip(np.cos(a), 0, 1) ** 3 - 0.060 * np.clip(-np.cos(a), 0, 1) ** 3
    yoke = L.Field(L.ticks(-0.37, 0.37, 0.0040 * STEP), L.ticks(1.14, 1.61, 0.0040 * STEP), L.ticks(-0.28, 0.32, 0.0040 * STEP))
    C.shell(yoke, yoke_, 0.0110, (-0.5, 1.1, -0.5), (0.5, 1.7, 0.5), 0.003, lambda X, Y, Z: np.maximum(np.asarray(scallop(np.arctan2(X, -Z)), F) - Y, Y - F(1.560)))
    # écharpe rouge sombre, roulée deux fois autour du cou
    scarf = L.Field(L.ticks(-0.21, 0.21, 0.0040 * STEP), L.ticks(1.45, 1.66, 0.0040 * STEP), L.ticks(-0.23, 0.22, 0.0040 * STEP))
    q = np.linspace(0, math.tau, 41)
    for k, (y, rx, rz, r, tilt) in enumerate(((1.530, 0.142, 0.138, 0.034, 0.012), (1.572, 0.112, 0.114, 0.030, -0.004))):
        loop = np.stack([rx * np.sin(q), y - tilt * np.cos(q) + 0.007 * np.sin(q * 3 + k * 2), -0.004 - rz * np.cos(q)], 1)
        scarf.path(loop, r * (1 + 0.12 * np.sin(q * 2 + 1.7 * k)), 0.006, 60, flat=((0, 1, 0), 0.95))
    for k in range(9):
        w = q[::2] + 0.7 * k
        ring_ = np.stack([(0.150 - 0.004 * k) * np.sin(w), 1.505 + 0.0125 * k + 0.012 * np.sin(w * 1.0 + k), -0.004 - (0.150 - 0.004 * k) * np.cos(w)], 1)[:13]
        scarf.stroke(scarf.settle(ring_), 0.011, 0.0055, 0.002, taper=0.5, wobble=0.003, seed=k)
    both = C.Union(gown, coat, yoke)
    robe = gown.object('laine_robe', 'laine_ivoire', 5200, lambda p: np.where(p[:, 1] > 1.36, 0.6, 1.0))
    L.cull(robe, lambda p: (np.abs(p[:, 0]) > np.interp(p[:, 1], *OPENING) + 0.060) | (p[:, 2] > 0.0) | (p[:, 1] > 1.42))
    over = coat.object('velours_manteau', 'velours_manteau', 9800, lambda p: np.where(p[:, 1] < 0.12, 0.7, 1.0))

    def hidden(p):
        a, r, R = coat_.polar(p)
        near = np.where(p[:, 2] < 0, np.abs(p[:, 0]) - np.interp(p[:, 1], *OPENING), 9)
        return ((r < R - 0.0100) & (near > 0.055) & (p[:, 1] > 0.15)) | (p[:, 1] > scallop(a) + 0.045)
    L.cull(over, hidden)
    plate = yoke.object('cuir_camail', 'cuir_camail', 2600)
    L.cull(plate, lambda p: (yoke_.polar(p)[1] < yoke_.polar(p)[2] - 0.0070) & (p[:, 1] > scallop(yoke_.polar(p)[0]) + 0.020))
    neck = scarf.object('laine_echarpe', 'laine_echarpe', 1300)
    L.cull(neck, lambda p: np.hypot(p[:, 0], p[:, 2] + 0.004) < 0.088)

    # --- Tête, calotte ----------------------------------------------------------------------------
    print('tête', flush=True)
    fine = 0.0021 * STEP
    hx = (L.ticks(-0.150, 0.150, fine), L.ticks(1.42, 1.90, fine), L.ticks(-0.262, 0.120, fine))
    hf = L.Field(*hx)
    hd = C.old_head(hf, HEAD_AT, pitch=-0.05, nose=0.90, hook=0.85, brow=1.05, frown=1.25, age=0.90, slant=0.12, lids=0.43)
    hf.push(lambda p, n: 0.0010 * L.fbm(p, 60, 3, 4))
    skull = hf.object('tete', 'derme_tete', 4200, lambda p: np.where((p[:, 2] < -0.085) & (p[:, 1] > 1.52), 0.25, 1.0))

    def brim(p):
        """Hauteur du bord de la calotte : haut sur le front, oreilles couvertes, bas sur la nuque."""
        q = np.arctan2(p[:, 0], -(p[:, 2] + 0.045))
        w = 0.5 - 0.5 * np.cos(q)
        return np.interp(w, (0, 0.10, 0.30, 0.50, 0.70, 1.0), (1.738, 1.726, 1.672, 1.570, 1.545, 1.535))
    L.cull(skull, lambda p: (p[:, 1] < 1.47) | (p[:, 1] > brim(p) + 0.030))
    hat = hf.copy()
    seams = 8
    hat.push(lambda p, n: 0.0125 - 0.0055 * L.step(0.30, 0.0, np.abs(((np.arctan2(p[:, 0], -(p[:, 2] + 0.045)) / math.tau * seams + 0.5) % 1) - 0.5) * 5) * L.step(1.70, 1.74, p[:, 1]) + 0.0016 * L.fbm(p, 26, 3, 7))
    hat.shape(lambda X, Y, Z: brim(np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)).reshape(np.broadcast(X, Y, Z).shape).astype(F) - Y, (-0.2, 1.40, -0.30), (0.2, 1.95, 0.16), 0.003, 'keep')
    cap = hat.object('velours_bonnet', 'velours_bonnet', 1500)
    L.cull(cap, lambda p: hf.value(p) < 0.004)

    eyes, metal, glow, small, hair, dark = (L.Kitbag() for _ in range(6))
    C.eyes(eyes, hd, ('oeil_gris', 'oeil_gris'))
    print('sphère', flush=True)
    rings, spindle = armillary(metal, glow, small, yoke_, hat)
    solid = C.Union(gown, coat, yoke, hf)
    beard(hair, metal, small, hd, solid, hf)

    # --- Lunette : cercle de laiton et verre qui luit, courroie ----------------------------------------
    lens = hd.at(0.081, 0.000, 0.262)
    way = hd.R @ np.array([0.16, 0.02, -1.0])
    C.band_ring(metal, 'metal_laiton', lens, way, 0.0215, 0.020, 0.0052, 20)
    C.band_ring(metal, 'metal_laiton', lens + way * 0.010, way, 0.0238, 0.0046, 0.0046, 20)
    K.disc(glow, 'lueur_verre', lens + way * 0.004, way, (0, 1, 0), 0.0200, 0.22, 14, 0.004, rings=(0.0, 0.55, 1.0))
    band = hf.settle([hd.at(*p) for p in ((0.128, 0.010, 0.215), (0.172, 0.022, 0.130), (0.196, 0.030, 0.020), (0.190, 0.034, -0.090))])
    K.strap(dark, 'cuir_courroie', hf, band, 0.0125, 0.0030, lift=0.0015, n=12, smooth=1)
    band = hf.settle([hd.at(*p) for p in ((0.036, 0.014, 0.262), (0.000, 0.024, 0.250), (-0.060, 0.062, 0.244), (-0.130, 0.072, 0.188), (-0.186, 0.066, 0.060))])
    K.strap(dark, 'cuir_courroie', hf, band, 0.0110, 0.0028, lift=0.0045, n=14, smooth=1)
    second = lens + hd.R @ np.array([0.030, 0.036, 0.006])  # deuxième verre, relevé
    C.band_ring(metal, 'metal_laiton', second, hd.R @ np.array([0.35, 0.75, -0.55]), 0.0165, 0.0065, 0.0040, 16)
    L.tube(metal, 'metal_laiton', [lens + hd.R @ np.array([0.020, 0.012, 0]), lens + hd.R @ np.array([0.024, 0.020, 0.004]), second + hd.R @ np.array([-0.008, -0.014, 0.004])], 0.0026, 5)

    # --- Bandeau de la calotte : phases de la lune, étoile au front ----------------------------------------
    q = np.arange(44) / 44 * math.tau - math.pi
    edge = np.stack([0.13 * np.sin(q), np.zeros(44), -0.045 - 0.15 * np.cos(q)], 1)
    edge[:, 1] = brim(edge) + 0.014
    ring = K.smooth_line(hat.settle(edge), 3, True)
    K.strap(metal, 'ruban_or', hat, ring, 0.030, 0.0050, lift=0.001, n=40, closed=True, smooth=2, hollow=0.02)
    c = hat.front(0, 1.757)
    out = L.unit(hat.normal(c, 0.02)[0].astype(float))
    K.dome(metal, 'metal_laiton', c + out * 0.006, out, 0.0225, 0.35, 14, 2)
    star(glow, 'lueur_etoile', c + out * 0.0135, out, 0.0165)

    # --- Étoiles brodées qui luisent : nœuds de la carte du dos, et semis -----------------------------------------
    for line in SKY:
        for x, y in line:
            p = on_map(coat_, x, y, 0.0010)
            out = L.unit(coat.normal(p, 0.012)[0].astype(float))
            star(glow, 'lueur_etoile', p, out, 0.0165 if (x, y) in (line[0], line[-1]) else 0.0115, thick=0.26)
    # --- Perles d'or au bord des festons -------------------------------------------------------------------------------
    for k in range(-5, 6):
        a = k * math.pi / 5.5
        p = yoke_.point(float(scallop(np.array(a))) - 0.012, a, -0.006)
        K.ball(metal, 'metal_laiton', p, 0.0115, rows=4, sides=7)
    girdle(metal, small, dark, glow, gown)
    corps = [robe, over, plate, neck, skull, cap] + eyes.objects('oeil', 85) + hair.objects('poil', 70) + metal.objects('laiton', 50) + rings.objects('anneaux', 40) + small.objects('atours', 50) + dark.objects('cuirs', 50) + glow.objects('lueurs', 40)
    return corps, dict(coat=coat_, gown=gown_, yoke=yoke_, scallop=scallop, hd=hd, head=hf, hat=hat, lens=lens)


def on_map(sheath, x, y, off=0.0):
    """Point de la carte du ciel (disque de rayon 1) sur le dos du manteau, plis compris."""
    h = MAP[0] + y * MAP[1]
    return sheath.point(h, sheath.angle_behind(h, x * MAP[1]), off)


def armillary(metal, glow, small, yoke, hat):
    """Sphère armillaire : horizon posé sur les épaules, méridien gradué, zodiaque d'émail, cage
    ouverte devant le visage, axe et étoile fixe ; planètes de pierre polie."""
    rings = L.Kitbag()
    up, back = np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
    angles = np.arange(44) / 44 * math.tau
    level = lambda a: 1.470 - 0.020 * math.cos(a)
    inner = np.array([yoke.point(level(a), a, 0.004) for a in angles])
    outer = np.array([yoke.point(level(a), a, 0.060) - up * (0.008 + 0.010 * math.sin(a) ** 2) for a in angles])
    C.rim_ring(rings, 'metal_horizon', inner, outer, 0.0110)
    mid = lambda t: np.concatenate([inner, inner[:1]]) * (1 - t) + np.concatenate([outer, outer[:1]]) * t
    for t, r in ((0.02, 0.0070), (1.0, 0.0078)):
        K.closed_tube(rings, 'metal_laiton', mid(t)[:-1], r, 4, np.broadcast_to(up, (44, 3)))
    for k in range(8):  # vis de l'horizon
        a = math.tau * (k + 0.5) / 8
        p = yoke.point(level(a), a, 0.034) - up * 0.002
        K.dome(metal, 'metal_laiton', p, (0, 1, 0), 0.0115, 0.55, 8, 2)
    # méridien, à plat face au devant ; cage du dos
    C.band_ring(rings, 'metal_gradue', SPHERE, back, CAGE, 0.034, 0.0095, 52, start=up, flat=True)
    C.band_ring(rings, 'metal_laiton', SPHERE, (1, 0, 0), CAGE - 0.004, 0.0170, 0.0075, 24, start=up, arc=math.pi)
    C.band_ring(rings, 'metal_laiton', SPHERE, (0, -1, 0), CAGE - 0.004, 0.0130, 0.0070, 24, start=(1, 0, 0), arc=math.pi)
    high = SPHERE + up * CAGE * 0.60
    C.band_ring(rings, 'metal_laiton', high, (0, -1, 0), CAGE * 0.80 - 0.004, 0.0100, 0.0060, 20, start=(1, 0, 0), arc=math.pi)
    # zodiaque : haut devant, comme une couronne penchée
    n2 = L.unit(np.array([0.24, 0.86, 0.50]))
    r2 = CAGE - 0.030
    zodiac = C.band_ring(rings, 'email_zodiaque', SPHERE, n2, r2, 0.044, 0.0080, 48)
    for h in (-0.0235, 0.0235):
        C.band_ring(rings, 'metal_laiton', SPHERE + n2 * h, n2, r2 + 0.001, 0.0060, 0.0120, 48)
    for q, r, mat in ((6, 0.0270, 'lueur_soleil'), (14, 0.0170, 'astre_rouge'), (22, 0.0225, 'astre_bleu'), (31, 0.0150, 'astre_pale'), (40, 0.0200, 'astre_vert')):
        out = L.unit(zodiac[q] - SPHERE)
        p = zodiac[q] + out * r * 0.35
        K.ball(glow if mat.startswith('lueur') else small, mat, p, r, n2, 7, 11)
        C.band_ring(rings, 'metal_laiton', p, L.unit(out + n2 * 0.4), r * 1.04, r * 0.26, r * 0.18, 14)
    # axe du monde, penché : il sort de la calotte, traverse le sommet du méridien et porte l'étoile fixe
    foot = hat.top(0.0, -0.012)
    top = np.array([0, SPHERE[1] + CAGE, SPHERE[2]])
    way = L.unit(top - foot)
    reach = float(np.linalg.norm(top - foot))
    print('  dessus de la calotte %.3f, étoile %.3f' % (foot[1], (top + way * 0.170)[1]), flush=True)
    prof = ((-0.010, 0.041), (0.000, 0.038), (0.008, 0.024), (0.016, 0.013), (0.030, 0.010), (0.044, 0.0155), (0.054, 0.0155), (0.066, 0.0090), (reach - 0.060, 0.0075), (reach - 0.044, 0.0130), (reach - 0.036, 0.0130), (reach - 0.026, 0.0080),
            (reach - 0.020, 0.0190), (reach + 0.018, 0.0200), (reach + 0.026, 0.0100), (reach + 0.036, 0.0165), (reach + 0.046, 0.0165), (reach + 0.056, 0.0085), (reach + 0.090, 0.0055), (reach + 0.118, 0.0048), (reach + 0.125, 0.0085), (reach + 0.133, 0.0050))
    L.tube(metal, 'metal_laiton', [foot + way * h for h, _ in prof], [r for _, r in prof], 9)
    pole = foot + way * (reach + 0.172)
    side = np.array([1.0, 0, 0])
    C.band_ring(rings, 'metal_laiton', pole, np.cross(side, way), 0.0415, 0.0090, 0.0050, 26, start=way)
    C.band_ring(rings, 'metal_laiton', pole, side, 0.0370, 0.0070, 0.0040, 24, start=way)
    star(glow, 'lueur_etoile', pole, (0, 0, -1), 0.0340, thick=0.34)
    star(glow, 'lueur_etoile', pole, (1, 0, 0), 0.0290, thick=0.30)
    for s in (-1, 1):  # pivots du méridien
        K.ball(metal, 'metal_laiton', SPHERE + np.array([s * CAGE, 0, 0]), 0.0150, rows=5, sides=8)
    return rings, pole


def star(bag, mat, at, normal, r, thick=0.42, points=8):
    """Petite étoile à quatre grandes pointes, en relief."""
    n = L.unit(normal)
    v = np.array([0, 1.0, 0])
    v = L.unit(v - n * (v @ n)) if abs(n[1]) < 0.95 else L.unit(np.cross(n, [1.0, 0, 0]))
    s = np.cross(v, n)
    at = np.asarray(at, float)
    ring = [at + (s * math.sin(q) + v * math.cos(q)) * r * (1.0 if k % 2 == 0 else 0.30) for k, q in enumerate(np.arange(points) / points * math.tau)]
    V = [at + n * r * thick] + ring + [at - n * r * thick * 0.6]
    faces, uv = [], []
    for k in range(points):
        l = 1 + (k + 1) % points
        faces += [(0, l, 1 + k), (points + 1, 1 + k, l)]
        uv += [(0.0, 0.5), (1.0, 0.8), (1.0, 0.2), (0.0, 0.5), (1.0, 0.2), (1.0, 0.8)]
    bag.add(mat, V, faces, uv)


def beard(bag, metal, small, hd, solid, head):
    """Longue barbe d'argent serrée par quatre bagues, une planète de pierre au bout ; moustache qui
    s'y fond, sourcils."""
    g = random.Random(8)
    jaw = [(-0.146, -0.130, 0.060), (-0.124, -0.182, 0.105), (-0.092, -0.222, 0.155), (-0.052, -0.254, 0.196), (0, -0.270, 0.214), (0.052, -0.254, 0.196), (0.092, -0.222, 0.155), (0.124, -0.182, 0.105), (0.146, -0.130, 0.060)]
    knots = []
    for k, (y, r) in enumerate(((1.375, 0.0310), (1.225, 0.0270), (1.085, 0.0210))):
        p = np.array([0, y, -0.45])
        while float(solid.value(p)[0]) > 0.034 and p[2] < 0:
            p[2] += 0.004
        if k:  # elle pend : jamais plus de 1,5 cm de recul d'une bague à l'autre
            p[2] = min(p[2], knots[-1][0][2] + 0.015)
        knots.append((p, r))
    last = len(knots) - 1
    first = knots[0][0]
    for layer, (count, dy, back, wide) in enumerate(((11, -0.016, 0.034, 0.036), (11, 0.0, 0.010, 0.031), (9, 0.020, -0.004, 0.024))):
        line = K.resample(hd.pts([(x, y + dy, f - back) for x, y, f in jaw]), 60)
        roots = [line[int(q)] for q in np.linspace(9 + 2 * layer, 50 - 2 * layer, count)]
        tips = [first + np.array([0.021 * math.sin(b), g.uniform(-0.012, 0.004), -0.021 * math.cos(b) * 0.6]) for b in np.linspace(-1.9, 1.9, count)]
        C.mane(bag, 'barbe', solid, roots, tips, wide, seed=31 + layer, bow=0.030 + 0.010 * layer, wave=0.011, lift=0.002)
    line = K.resample(hd.pts([(x, y + 0.012, f + 0.004) for x, y, f in jaw]), 60)
    for k, i in enumerate((8, 14, 21, 38, 45, 51)):  # mèches libres, plus courtes, qui rebiquent
        a, s = line[i], -1 if i < 30 else 1
        b = np.array([s * (0.048 + 0.012 * math.sin(k * 2.1)), 1.432 - 0.022 * (k % 3), first[2] + 0.004])
        C.lock(bag, 'barbe', [a, a * 0.62 + b * 0.38 + np.array([0, 0, -0.026]), a * 0.22 + b * 0.78 + np.array([-s * 0.010, 0, -0.016]), b, b + np.array([s * 0.020, -0.012, -0.008])], 0.024, up=np.broadcast_to(np.array([0, 0, -1.0]), (9, 3)), solid=solid, lift=0.006)
    for k, (p, r) in enumerate(knots):
        q = knots[k + 1][0] if k < last else p + np.array([0.006, -0.120, 0.004])
        way = L.unit(p - q)
        C.band_ring(metal, 'metal_bague', p, way, r, 0.0300, 0.0060, 18)
        for h in (-0.0150, 0.0150):
            C.band_ring(metal, 'metal_laiton', p + way * h, way, r + 0.0010, 0.0050, 0.0070, 18)
        count = 9 if k < last else 7
        for i in range(count):
            b = math.tau * (i + 0.5 * (k % 2)) / count
            o = np.array([math.cos(b), 0, 0.70 * math.sin(b)])
            e = knots[k + 1][1] if k < last else 0.004
            swell = 0.020 + 0.006 * math.sin(i * 2.4 + k)
            top_, low_ = p + o * r * 0.62, q + o * e * 0.62
            C.lock(bag, 'barbe', [top_ + way * 0.008, top_ * 0.74 + low_ * 0.26 + o * swell, top_ * 0.36 + low_ * 0.64 + o * swell * 0.80 + np.array([0.005 * math.sin(i * 1.7), 0, 0]), low_ - way * 0.004], 0.036 if k < last else 0.026, up=np.broadcast_to(o + 1e-6, (8, 3)), n=8, twist=0.5 * math.sin(i * 3.1), prof=(0.80, 1.0, 1.0, 0.95, 0.65) if k < last else C.LOCK)
    end = knots[last][0] + np.array([0.006, -0.128, 0.004])
    K.ball(small, 'astre_bleu', end - np.array([0, 0.012, 0]), 0.0155, rows=6, sides=10)
    C.band_ring(metal, 'metal_laiton', end - np.array([0, 0.012, 0]), (0.2, 1, 0.1), 0.0160, 0.0050, 0.0040, 14)
    C.brows(bag, 'barbe_courte', hd, head, long_=1.25, seed=6)
    both = C.Union(head, solid)
    for s in (-1, 1):  # moustache lourde, tombante
        for k in range(5):
            a = hd.at(s * (0.006 + 0.014 * k), -0.146 - 0.002 * k, 0.258 - 0.006 * k)
            m = hd.at(s * (0.080 + 0.012 * k), -0.205 + 0.006 * k, 0.232 - 0.010 * k)
            b = hd.at(s * (0.104 + 0.018 * k), -0.440 + 0.040 * k, 0.215 - 0.016 * k)
            C.lock(bag, 'barbe', [a, a * 0.5 + m * 0.5 + np.array([0, 0.010, -0.008]), m, m * 0.4 + b * 0.6 + np.array([s * 0.006, 0, -0.010]), b], 0.022 - 0.001 * k, up=np.broadcast_to(np.array([0, 0, -1.0]), (9, 3)), solid=both, lift=0.004)
        for k in range(4):  # cheveux aux tempes, sous la calotte
            a = hd.at(s * (0.186 + 0.004 * k), 0.010 - 0.040 * k, 0.040 - 0.045 * k)
            b = a + np.array([s * 0.010, -0.170 + 0.012 * k, -0.026 + 0.022 * k])
            C.lock(bag, 'barbe', [a, a * 0.55 + b * 0.45 + np.array([s * 0.012, 0, -0.008]), b], 0.027, up=np.broadcast_to(np.array([s * 0.8, 0, -0.6]), (8, 3)), n=8, solid=both, lift=0.002)


def girdle(metal, small, dark, glow, gown):
    """Large ceinture d'étoffe, astrolabe, grimoire enchaîné, sablier, étuis à cartes."""
    ring = K.smooth_line(K.ring(gown, 1.000, 48), 4, True)
    K.strap(small, 'etoffe_ceinture', gown, ring, 0.100, 0.0100, lift=0.004, n=36, closed=True, smooth=5, hollow=0.02)
    for y in (0.952, 1.048):
        r2 = K.smooth_line(K.ring(gown, y, 40), 4, True)
        nor = gown.normal(r2, 0.02).astype(float)
        K.closed_tube(metal, 'metal_laiton', r2 + nor * 0.013, 0.0048, 4, nor)
    p = gown.front(0, 1.0)
    at = p + np.array([0, -0.006, -0.026])
    K.disc(metal, 'metal_astrolabe', at, (0, 0.10, -1), (0, 1, 0), 0.074, 0.05, 28, 0.009, rings=(0.0, 0.5, 1.0))
    C.band_ring(metal, 'metal_laiton', at + np.array([0, 0, 0.002]), (0, 0.10, -1), 0.074, 0.0100, 0.0125, 30)
    K.closed_tube(metal, 'metal_laiton', [at + np.array([0.014 * math.cos(q), 0.088 + 0.014 * math.sin(q), 0]) for q in np.arange(10) / 10 * math.tau], 0.0036, 5, (0, 0, -1))
    # pans de la ceinture
    for s, ln in ((-1, 0.40), (1, 0.33)):
        rows = np.linspace(0, 1, 9)
        P = np.zeros((9, 4, 3))
        for i, t in enumerate(rows):
            y = 0.945 - ln * t
            z = float(gown.front(s * 0.050, y)[2]) - 0.014 - 0.010 * math.sin(t * 5 + s)
            for j, x in enumerate(np.linspace(-1, 1, 4)):
                P[i, j] = (s * (0.030 + 0.012 * t) + x * (0.018 + 0.010 * t), y, z - 0.004 * (1 - x * x) - 0.004 * math.sin(x * 2 + t * 6))
        small.nappe('etoffe_ceinture', P, np.repeat((rows * ln)[:, None], 4, 1), np.linspace(-0.045, 0.045, 4))
        small.nappe('etoffe_ceinture', (P + np.array([0, 0, 0.004]))[:, ::-1], np.repeat((rows * ln)[:, None], 4, 1), np.linspace(0.045, -0.045, 4))
        for x in (-1, -0.33, 0.33, 1):
            e = P[-1].mean(0) + np.array([x * 0.026, 0, -0.002])
            L.tube(metal, 'metal_laiton', [e, e + np.array([0, -0.016, 0]), e + np.array([0, -0.030, 0])], [0.0030, 0.0046, 0.0008], 5)
    # grimoire à la hanche gauche
    a = -0.86
    q = gown.around(0.84, a)
    out, side = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
    axes = np.stack([side, np.array([0.10 * out[0], 1.0, 0.10 * out[2]]), out])
    axes = np.stack([L.unit(v) for v in axes])
    c = q + out * 0.052
    C.block(small, [('pages', 'cuir_livre'), 'pages', 'cuir_livre'], c, axes, (0.056, 0.078, 0.017))
    for z in (-0.020, 0.020):
        C.block(small, ['cuir_tranche', 'cuir_tranche', 'cuir_livre'], c + out * z, axes, (0.061, 0.084, 0.0032))
    for x in (-1, 1):
        for y in (-1, 1):
            K.dome(metal, 'metal_laiton', c + axes[0] * x * 0.052 + axes[1] * y * 0.074 + out * 0.024, out, 0.0095, 0.5, 6, 1)
    K.dome(metal, 'metal_laiton', c + out * 0.024, out, 0.0170, 0.6, 9, 2)
    K.chain(metal, 'metal_laiton', [gown.around(0.955, a - 0.18) + out * 0.014, c + axes[1] * 0.084 - axes[0] * 0.040 + out * 0.012], 0.030, 0.0034, seg=8, sides=4)
    K.chain(metal, 'metal_laiton', [gown.around(0.955, a + 0.18) + out * 0.014, c + axes[1] * 0.084 + axes[0] * 0.040 + out * 0.012], 0.030, 0.0034, seg=8, sides=4)
    # sablier et étuis à la hanche droite
    a = 0.70
    out = np.array([math.sin(a), 0, -math.cos(a)])
    c = gown.around(0.845, a) + out * 0.040
    prof = ((0.046, 0.005), (0.040, 0.021), (0.022, 0.025), (0.008, 0.012), (0.0, 0.0045), (-0.008, 0.012), (-0.022, 0.025), (-0.040, 0.021), (-0.046, 0.005))
    L.tube(glow, 'lueur_sable', [c + np.array([0, h, 0]) for h, _ in prof], [r for _, r in prof], 9, unit=True)
    for s in (-1, 1):
        L.tube(metal, 'metal_laiton', [c + np.array([0, s * h, 0]) for h in (0.043, 0.046, 0.053, 0.056)], [0.026, 0.031, 0.031, 0.024], 10)
    for q in np.arange(4) / 4 * math.tau + 0.4:
        d = np.array([math.cos(q), 0, math.sin(q)]) * 0.0275
        L.tube(metal, 'metal_laiton', [c + d + np.array([0, -0.046, 0]), c + d + np.array([0, 0.046, 0])], 0.0028, 4)
    K.chain(metal, 'metal_laiton', [gown.around(0.955, a) + out * 0.014, c + np.array([0, 0.056, 0])], 0.030, 0.0032, seg=8, sides=4)
    for a, tall in ((1.12, 0.215), (1.38, 0.180)):
        out = np.array([math.sin(a), 0, -math.cos(a)])
        top = gown.around(0.955, a) + out * 0.034
        low = gown.around(0.955 - tall, a) + out * 0.036
        d = L.unit(low - top)
        L.tube(dark, 'cuir_etui', [top - d * 0.020, top, low, low + d * 0.012], [0.0185, 0.0215, 0.0200, 0.0150], 9)
        for t in (0.02, 0.50, 0.97):
            C.band_ring(metal, 'metal_laiton', top + (low - top) * t, d, 0.0225, 0.0110, 0.0030, 12)


# =============================================================================
# Bras et jambes
# =============================================================================

SLEEVE = ((-0.720, 0.176, 0.118, 0.300), (-0.48, 0.140, 0.104, 0.205), (-0.27, 0.108, 0.098, 0.126), (-0.08, 0.110, 0.106, 0.110), (0.045, 0.092, 0.092, 0.092), (0.105, 0.030, 0.030, 0.030))


def build_arm():
    print('bras', flush=True)
    ax = (L.ticks(-0.23, 0.23, 0.0038 * STEP), L.ticks(-0.80, 0.15, 0.0038 * STEP), L.ticks(-0.19, 0.37, 0.0038 * STEP))
    low = lambda a: -0.505 - 0.070 * (0.5 - 0.5 * np.cos(a)) - 0.150 * (0.5 - 0.5 * np.cos(a)) ** 2.6
    sl = C.Sheath(-0.82, 0.13, lambda Y, Q: C.oval(Y, Q, SLEEVE) + C.drape(Y, Q, -0.04, -0.76, 9, 0.028, 14, start=0.4, sharp=1.6), pas=0.002)
    f = L.Field(*ax)

    def cut(X, Y, Z):
        return np.maximum(low(np.arctan2(X, -Z)).astype(F) - Y, Y - F(0.050))
    C.shell(f, sl, 0.0105, (-0.25, -0.82, -0.2), (0.25, 0.14, 0.38), 0.003, cut)
    f.ell((0, 0.006, 0), (0.108, 0.104, 0.106), 0.02)
    sleeve = f.object('velours_manche', 'velours_manche', 3000)
    L.cull(sleeve, lambda p: (sl.polar(p)[1] < sl.polar(p)[2] - 0.0070) & (p[:, 1] > low(sl.polar(p)[0]) + 0.125) & (p[:, 1] < 0.03))
    inner = L.Field(L.ticks(-0.09, 0.09, 0.003 * STEP), L.ticks(-0.62, -0.30, 0.003 * STEP), L.ticks(-0.09, 0.09, 0.003 * STEP))
    inner.path([(0, -0.26, 0.012), (0, -0.44, 0.006), (0, -0.560, 0.0), (0, -0.585, 0.0)], [0.062, 0.057, 0.046, 0.050], 0.015, 16)
    for k in range(7):
        inner.stroke([(0.075 * math.sin(q), -0.36 - 0.027 * k + 0.008 * math.sin(q * 2 + k), 0.004 - 0.075 * math.cos(q)) for q in np.linspace(0, math.tau, 14)], 0.012, 0.0055, 0.002, taper=0.1, n=26, seed=k)
    inner.shape(lambda X, Y, Z: -(Y + F(0.586)), (-0.1, -0.66, -0.1), (0.1, -0.55, 0.1), 0.003, 'keep')
    cuff = inner.object('laine_poignet', 'laine_poignet', 760)
    L.cull(cuff, lambda p: p[:, 1] > -0.40)
    hf = L.Field(L.ticks(-0.115, 0.115, 0.0021 * STEP), L.ticks(-0.915, -0.54, 0.0021 * STEP), L.ticks(-0.150, 0.095, 0.0021 * STEP))
    tips, c = C.orb_hand(hf, thin=0.95, orb=0.068, reach=1.0)
    hf.push(lambda p, n: 0.0008 * L.fbm(p, 70, 3, 5))
    hand = hf.object('main', 'derme_main', 2300, lambda p: np.where(p[:, 1] < -0.62, 0.45, 1.0))
    L.cull(hand, lambda p: p[:, 1] > -0.563)
    metal, glow, nails, gems = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    K.ball(glow, 'lueur_astre', c, 0.0345, rows=7, sides=12)
    for k in range(10):  # rayons de l'étoile
        n = L.unit(np.array([math.sin(k * 2.4) * math.sqrt(1 - ((k + 0.5) / 5 - 1) ** 2), (k + 0.5) / 5 - 1, math.cos(k * 2.4) * math.sqrt(1 - ((k + 0.5) / 5 - 1) ** 2)]))
        L.tube(glow, 'lueur_astre', [c + n * 0.030, c + n * 0.052], [0.0095, 0.0004], 4, unit=True)
    C.band_ring(metal, 'metal_laiton', c, (0.25, 0.10, 1), 0.0635, 0.0095, 0.0042, 30)
    C.band_ring(metal, 'metal_laiton', c, (0.30, 0.92, -0.25), 0.0590, 0.0085, 0.0040, 28)
    ax_ = L.unit(np.array([0.30, 0.92, -0.25]))
    for s in (-1, 1):
        L.tube(metal, 'metal_laiton', [c + ax_ * s * 0.030, c + ax_ * s * 0.0650], [0.0024, 0.0030], 5)
    # bague au majeur, bracelet
    ring = K.ring(hf, -0.592, 16)
    K.strap(metal, 'metal_laiton', hf, ring, 0.020, 0.0040, n=14, closed=True, smooth=2, hollow=0.02)
    for at, e, out, w in tips:
        A.nail(nails, 'corne', at - e * 0.010 + out * w * 0.45, e, out, w * 2.0, 0.019, 0.36, 0.20, 0.18, 0.6, rows=4)
    # épaulette : soleil de laiton, rayons droits et rayons flammés
    count = 16
    for k in range(count):
        a = math.tau * k / count
        o, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        wavy = k % 2
        ln, wide, rows = (0.118, 0.0250, 8) if wavy else (0.158, 0.0270, 5)
        t = np.linspace(0, 1, rows)
        P = np.array([f.around(0.078 - ln * q, a) for q in t])
        nor = f.normal(P, 0.02).astype(float)
        P = P + nor * ((0.0045 if wavy else 0.0085) + 0.010 * t[:, None] ** 2) + s * (0.0075 * wavy * np.sin(t * 7.5) * t)[:, None]
        w = wide / 2 * np.interp(t, (0, 0.18, 0.55, 1), (0.80, 1.0, 0.72, 0.03))
        grid = np.stack([P - s * w[:, None], P + nor * 0.0062, P + s * w[:, None], P - nor * 0.003], 1)
        metal.grid('metal_rayon', grid, t, np.array([0, 0.5, 1.0, 0.5, 0.0]), closed=True)
    C.band_ring(metal, 'metal_bague', f.top(0, 0) - np.array([0, 0.026, 0]), (0, 1, 0), 0.0560, 0.0170, 0.0060, 22)
    top = f.top(0, 0)
    K.dome(metal, 'metal_laiton', top - np.array([0, 0.012, 0]), (0, 1, 0), 0.044, 0.62, 14, 3)
    star(glow, 'lueur_etoile', top + np.array([0, 0.012, 0]), (0, 1, 0), 0.026, points=8)
    bras = [sleeve, cuff, hand] + metal.objects('laiton_bras', 45) + glow.objects('lueurs_bras', 60) + nails.objects('ongles', 70)
    return bras, dict(low=low, sheath=sl, orb=c)


def build_leg():
    print('jambes', flush=True)
    f = L.Field(L.ticks(-0.12, 0.12, 0.0036 * STEP), L.ticks(-0.72, 0.06, 0.0036 * STEP), L.ticks(-0.35, 0.13, 0.0036 * STEP))
    C.boot(f, toe=0.270, width=0.054)
    f.path([(0, -0.664, -0.22), (0, -0.668, -0.290), (0, -0.668, -0.318)], [0.030, 0.015, 0.006], 0.014, 14, flat=((0, 1, 0), 0.8))
    for k in range(4):
        f.stroke(f.line([(-0.045, -0.565 - 0.020 * k, -0.045), (0, -0.560 - 0.022 * k, -0.075), (0.045, -0.565 - 0.020 * k, -0.045)], 10), 0.008, 0.0034, 0.002, seed=k)
    leg = f.object('velours_botte', 'velours_botte', 1200)
    L.cull(leg, lambda p: p[:, 1] > 0.0)
    metal = L.Kitbag()
    for y in (-0.330, -0.585):
        ring = K.ring(f, y, 16)
        K.strap(metal, 'metal_laiton', f, ring, 0.018, 0.0040, n=14, closed=True, smooth=2, hollow=0.02)
    K.dome(metal, 'metal_laiton', f.top(0, -0.120), (0, 1, -0.25), 0.0170, 0.45, 10, 2)
    return [leg] + metal.objects('laiton_jambe', 45)


# =============================================================================
# Peinture
# =============================================================================

GOLD = dict(low=(122, 86, 38), high=(232, 194, 116))


def velvet(t, seed, low=NIGHT, high=DUSK, worn=(1.20, 8)):
    return C.cloth(t, low, high, seed, nap=0.7, fold=1.1, worn=worn, dust=None, patchy=0.24, velvet=0.10)


def night_stars(t, c, h, u, v, freq=11.0, seed=1, where=None, size=0.0125):
    """Étoiles brodées de fil d'argent, de toutes tailles."""
    x, y, k = C.scatter(u, v, freq, seed)
    r = size * (0.45 + 0.9 * ((k * 7.3) % 1) ** 2)
    on = C.star_shape(x, y, r) * (k > 0.30)
    if where is not None:
        on = on * where
    c = L.mix(c, (206, 212, 226), on * 0.92)
    dots = C.scatter(u, v, freq * 2.7, seed + 5)
    on2 = L.step(0.0024, 0.0012, np.hypot(dots[0], dots[1])) * (dots[2] > 0.45)
    if where is not None:
        on2 = on2 * where
    return L.mix(c, (150, 164, 196), on2 * 0.85), h + 0.0009 * on


def moon_band(t, c, h, s, x, half, seed=0, pitch=0.092):
    """Bande brodée : phases de la lune entre deux filets d'or, points d'étoile. s : le long ; x : en
    travers, de -half à half."""
    on = L.step(half, half * 0.96, np.abs(x))
    c = L.mix(c, (24, 32, 70), on * 0.75)
    line = L.step(0.0030, 0.0016, np.abs(np.abs(x) - half * 0.90)) + L.step(0.0019, 0.0009, np.abs(np.abs(x) - half * 0.74))
    k = np.floor(s / pitch)
    ds = (s / pitch - k - 0.5) * pitch
    goldy, silver = np.clip(line, 0, 1), np.zeros(len(s), F)
    r = half * 0.52
    for phase in range(8):
        m = np.nonzero((k % 8) == phase)[0]
        if len(m):
            lit, edge = C.moon_shape(ds[m], x[m], r, math.pi * (phase + 0.5) / 4)
            silver[m] = lit
            goldy[m] = np.maximum(goldy[m], edge)
    between = (s / pitch - np.floor(s / pitch + 0.5)) * pitch
    goldy = np.maximum(goldy, C.star_shape(between, x, half * 0.42))
    c, h = C.gold(t, c, h, goldy * on, seed, **GOLD)
    return L.mix(c, (214, 218, 224), silver * on * 0.92), h + 0.0009 * silver * on


def main():
    corps, info = build_body()
    bras, sleeve = build_arm()
    jambe = build_leg()
    hd, coat, yoke = info['hd'], info['coat'], info['yoke']
    zero = lambda t: np.zeros(len(t), F)

    def manteau(t):
        c, h = velvet(t, 2)
        a, r, R = coat.polar(t.P)
        y = t.P[:, 1]
        ahead = t.P[:, 2] < 0.02
        front = np.where(ahead, coat.from_edge(t.P, OPENING), 9.0)
        outer = L.step(0.012, 0.004, R - r)
        s = coat.behind(t.P)
        mx, my = s / MAP[1], (y - MAP[0]) / MAP[1]
        d = np.hypot(mx, my)
        rise = y - hem_line(a)
        free = outer * L.step(1.16, 1.24, d) * L.step(0.078, 0.090, front) * L.step(0.150, 0.170, rise)
        c, h = night_stars(t, c, h, s, y, 8.0, 3, free * (0.25 + 0.75 * L.step(1.30, 0.40, y)), 0.0150)
        m = np.nonzero((front < 0.074) & (front > -0.02) & (outer > 0) & (y < 1.36))[0]
        if len(m):
            c[m], h[m] = moon_band(t.part(m), c[m], h[m], y[m], front[m] - 0.037, 0.033, 3)
        m = np.nonzero((rise < 0.142) & (rise > 0.012) & (outer > 0) & (front > 0.066))[0]
        if len(m):
            c[m], h[m] = moon_band(t.part(m), c[m], h[m], s[m], rise[m] - 0.075, 0.058, 4, 0.150)
        m = np.nonzero((d < 1.20) & (outer > 0) & (t.P[:, 2] > 0))[0]
        if len(m):
            c[m], h[m] = sky_map(t.part(m), c[m], h[m], mx[m], my[m], d[m])
        lining = 1 - outer
        c = L.mix(c, np.asarray((112, 88, 60), F) * (0.55 + 0.35 * t.O)[:, None], lining * 0.8)
        return c, h

    def sky_map(t, c, h, x, y, d):
        """Carte du ciel : cercles gradués, écliptique, constellations."""
        c = L.mix(c, (20, 30, 74), L.step(1.0, 0.96, d) * 0.72)
        a = np.arctan2(y, x)
        w = 0.0034 / MAP[1]
        ink = np.zeros(len(d), F)
        for r, k in ((1.12, 1.8), (1.00, 1.3), (0.66, 0.7), (0.33, 0.7)):
            ink = np.maximum(ink, L.step(w * k, w * k * 0.5, np.abs(d - r)))
        tick = np.abs(((a / math.tau * 72) % 1) - 0.5) * math.tau * d / 72
        ink = np.maximum(ink, L.step(w * 0.8, w * 0.4, math.tau * d / 144 - tick) * (d > 1.0) * (d < 1.055))
        big = np.abs(((a / math.tau * 12) % 1) - 0.5) * math.tau * d / 12
        ink = np.maximum(ink, L.step(w * 0.9, w * 0.45, math.tau * d / 24 - big) * ((d > 1.0) * (d < 1.10) + (d > 0.33) * (d < 0.985) * 0.55))
        ink = np.maximum(ink, 0.9 * L.step(w * 0.9, w * 0.45, np.abs(np.hypot(x - 0.16, y + 0.10) - 0.62)) * (d < 0.985))
        c, h = C.gold(t, c, h, ink, 5, **GOLD)
        lines = C.line_mask(x, y, SKY, w * 1.7)
        c = L.mix(c, (214, 226, 244), lines * 0.95)
        dx, dy, k = C.scatter(x, y, 8.0, 9)
        dots = L.step(0.020, 0.010, np.hypot(dx, dy) / (0.35 + k)) * (d < 0.97) * (k > 0.45)
        c = L.mix(c, (176, 190, 220), dots * 0.85)
        glow_ = np.full(len(x), 9.0)
        for line in SKY:
            for px, py in line:
                glow_ = np.minimum(glow_, np.hypot(x - px, y - py))
        return L.mix(c, (120, 150, 210), L.step(0.115, 0.02, glow_) * 0.45), h

    def ivoire(t):
        c, h = C.cloth(t, *IVORY, 12, hem=(0.03, 0.20), mud=(92, 86, 84), worn=(1.10, 6), fold=1.15, dust=None)
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        u, v = a * 0.26, t.P[:, 1]
        # brocart : losanges et étoiles ton sur ton
        p = (u / 0.050 + v / 0.072) % 1, (u / 0.050 - v / 0.072) % 1
        net = L.step(0.055, 0.025, np.minimum(np.abs(p[0] - 0.5), np.abs(p[1] - 0.5)))
        net = np.minimum(np.abs(p[0] - 0.5), np.abs(p[1] - 0.5))
        lattice = L.step(0.050, 0.020, net)
        cx, cy = (((p[0] - 0) % 1) - 0.0, ((p[1] - 0) % 1) - 0.0)
        c = L.mix(c, (112, 118, 146), lattice * 0.55)
        s = C.star_shape(((p[0] + p[1]) % 1 - 0.5) * 0.050, ((p[0] - p[1] + 1) % 1 - 0.5) * 0.072, 0.0150)
        c = L.mix(c, (150, 140, 128), s * 0.0)
        band = np.abs(np.abs(t.P[:, 0]) - 0.0) < 0.0
        c, h = C.gold(t, c, h, L.step(0.0034, 0.0018, np.abs(np.abs(v - 0.150) - 0.036)) + C.star_shape(((u / 0.055 + 0.5) % 1 - 0.5) * 0.055, v - 0.150, 0.024), 7, **GOLD)
        return c, h

    def camail(t):
        a, r, R = yoke.polar(t.P)
        c, h = M.leather(t, (20, 22, 30), (58, 62, 76), seed=5)
        rise = t.P[:, 1] - np.asarray(info['scallop'](a), F)
        k = np.floor(a / (math.pi / 5.5) + 0.5)          # feston : centré sur les pointes basses
        x = yoke.arc(t.P[:, 1], a) - yoke.arc(t.P[:, 1], np.clip(k * math.pi / 5.5, -math.pi, math.pi))
        ink = np.maximum(L.step(0.0062, 0.0034, np.abs(rise - 0.013)), L.step(0.0034, 0.0018, np.abs(rise - 0.027)))
        ink = np.maximum(ink, L.step(0.0052, 0.0030, np.abs(t.P[:, 1] - 1.425 - 0.004 * np.sin(a * 22))))
        y = rise - 0.082
        for j, (lines, wide) in enumerate(EMBLEMS):
            m = np.nonzero((np.mod(k + 5, len(EMBLEMS)) == j) & (np.abs(x) < 0.045) & (np.abs(y) < 0.045))[0]
            if len(m):
                ink[m] = np.maximum(ink[m], C.line_mask(x[m] / 0.036, y[m] / 0.036, lines, wide))
        ink = np.maximum(ink, L.step(0.0030, 0.0016, np.abs(np.hypot(x, y) - 0.043)))
        ink = np.maximum(ink, C.star_shape(np.abs(x) - 0.060, rise - 0.075, 0.017))
        c, h = C.gold(t, c, h, ink, 9, rise=0.0018, **GOLD)
        return c, h

    def echarpe(t):
        c, h = C.cloth(t, (62, 18, 22), (124, 44, 40), 27, nap=1.4, fold=1.4, worn=(1.25, 10), dust=None, patchy=0.35)
        q = np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.13
        rib = L.step(0.0022, 0.0010, np.abs(((t.P[:, 1] + 0.10 * q) / 0.0230 % 1) - 0.5) * 0.0230)
        return L.mix(c, (170, 120, 70), rib * 0.55), h

    def bonnet(t):
        """Calotte piquée de huit coutures d'or, un point brodé au milieu de chaque quartier."""
        c, h = velvet(t, 9)
        q = np.arctan2(t.P[:, 0], -(t.P[:, 2] + 0.045))
        w = np.hypot(t.P[:, 0], t.P[:, 2] + 0.045)
        seam = np.abs(((q / math.tau * 8 + 0.5) % 1) - 0.5) * math.tau / 8 * w
        above = L.step(1.69, 1.72, t.P[:, 1])
        c, h = night_stars(t, c, h, q * 0.12 + 2, t.P[:, 1], 24.0, 21, None, 0.0080)
        return C.gold(t, c, h, L.step(0.0036, 0.0020, seam) * above, 12, **GOLD)

    def manche(t):
        c, h = velvet(t, 15)
        a, r, R = sleeve['sheath'].polar(t.P)
        rise = t.P[:, 1] - np.asarray(sleeve['low'](a), F)
        outer = L.step(R - 0.007, R - 0.004, r)
        s = sleeve['sheath'].behind(t.P)
        c, h = night_stars(t, c, h, s, t.P[:, 1] + 4, 9.0, 17, outer * L.step(0.095, 0.110, rise), 0.0140)
        m = np.nonzero((rise < 0.086) & (rise > 0.004) & (outer > 0))[0]
        if len(m):
            c[m], h[m] = moon_band(t.part(m), c[m], h[m], s[m], rise[m] - 0.044, 0.037, 19, 0.092)
        lining = 1 - outer
        x, y, k = C.scatter(a * 0.15, t.P[:, 1], 24.0, 31)
        silk = L.mix((92, 74, 50), (190, 160, 108), np.clip(0.5 + 0.8 * L.pmap(lambda p: L.fbm(p, 16, 3, 5), t.P), 0, 1))
        silk = L.mix(silk, (238, 224, 184), C.star_shape(x, y, 0.010) * (k > 0.4) * 0.8)
        return L.mix(c, silk, lining * L.step(-0.02, -0.06, t.P[:, 1])), h

    def poignet(t):
        return C.cloth(t, *IVORY, 25, worn=(1.1, 6), fold=1.3, dust=None)

    def local(p):
        q = (p - hd.o.astype(F)) @ hd.R.astype(F) / F(hd.s)
        return q[:, 0], q[:, 1], -q[:, 2]

    fine = []
    for s in (-1, 1):
        for k in range(5):
            fine.append((info['head'].line([hd.at(s * (0.045 + 0.004 * k), -0.040 - 0.008 * k, 0.235), hd.at(s * 0.085, -0.054 - 0.009 * k, 0.225), hd.at(s * (0.125 - 0.002 * k), -0.044 - 0.010 * k, 0.175)], 12), 0.0012, 0.0005))
            fine.append((info['head'].line([hd.at(s * (0.112 + 0.004 * k), -0.080 - 0.020 * k, 0.185), hd.at(s * (0.132 + 0.003 * k), -0.110 - 0.022 * k, 0.14), hd.at(s * (0.150 + 0.001 * k), -0.130 - 0.026 * k, 0.08)], 12), 0.0012, 0.0005))

    def tete(t):
        c, h = A.hide(t, (146, 122, 112), (206, 184, 170), (206, 150, 132), (142, 138, 146), blotch=0.35, scale=2.4, pore=0.6, dirt=(0.66, 0.56, 0.58))
        s = hd.s
        rosy, wine = (196, 124, 108), (112, 82, 98)
        c = A.tone(c, t, hd.at(0, -0.108, 0.310), np.array((0.052, 0.054, 0.06)) * s, rosy, 0.50)
        for k in (-1, 1):
            c = A.tone(c, t, hd.at(k * 0.080, -0.006, 0.200), np.array((0.056, 0.042, 0.05)) * s, wine, 0.66)
            c = A.tone(c, t, hd.at(k * 0.112, -0.062, 0.185), np.array((0.050, 0.036, 0.05)) * s, rosy, 0.42)
            c = A.tone(c, t, hd.at(k * 0.200, -0.02, 0.0), np.array((0.05, 0.09, 0.06)) * s, rosy, 0.42)
        x, y, f = local(t.P)
        lip = np.linalg.norm(np.stack([x / 0.070, (y + 0.178) / 0.024, (f - 0.225) / 0.05], 1), axis=1)
        c = L.mix(c, (160, 98, 94), L.step(1.1, 0.7, lip) * 0.55)
        return A.lines(t, c, h, fine)

    def main_(t):
        c, h = A.hide(t, (140, 118, 108), (200, 178, 164), (198, 142, 124), (138, 134, 142), blotch=0.45, scale=2.4, pore=0.5, seed=3)
        c, h = A.veins(t, c, h, 6, 3.0, 0.7, height=0.0006)
        return L.mix(c, (182, 118, 104), L.step(-0.80, -0.90, t.P[:, 1]) * 0.45), h

    def botte(t):
        c, h = velvet(t, 33)
        return C.gold(t, c, h, L.step(0.0040, 0.0020, np.abs(np.abs(t.P[:, 0]) - 0.022 - 0.010 * np.sin(t.P[:, 2] * 40))) * (t.P[:, 1] < -0.60) * (t.P[:, 2] < -0.06), 13, **GOLD)

    recipes = {
        'laine_ivoire': ivoire, 'velours_manteau': manteau, 'cuir_camail': camail, 'laine_echarpe': echarpe, 'velours_bonnet': bonnet, 'velours_manche': manche, 'laine_poignet': poignet, 'velours_botte': botte,
        'derme_tete': tete, 'derme_main': main_, 'oeil_gris': grey_eye,
        'metal_laiton': lambda t: C.brass(t, seed=3),
        'cuir_courroie': lambda t: M.leather(t, (44, 30, 24), (92, 64, 46), 0.0125, stitch=0, seed=6),
        'cuir_etui': lambda t: M.leather(t, (66, 34, 26), (128, 70, 48), seed=8),
        'cuir_tranche': lambda t: M.leather(t, (48, 20, 22), (96, 44, 40), seed=9),
        'lueur_verre': lambda t: (L.mix((244, 252, 255), (70, 170, 214), L.step(0.0, 0.020, np.linalg.norm(t.P - info['lens'].astype(F), axis=1))), zero(t)),
        'lueur_astre': lambda t: (L.mix((255, 226, 160), (250, 160, 52), L.step(0.026, 0.050, np.linalg.norm(t.P - sleeve['orb'].astype(F), axis=1) + 0.006 * L.fbm(t.P, 60, 2, 3))), zero(t)),
        'metal_astrolabe_': None,
    }
    del recipes['metal_astrolabe_']
    swatches = {
        'barbe': T.Swatch(C.hair_tile((142, 144, 154), (192, 196, 204), (240, 242, 244), 5, 17), 0.30, 0.10, 1.35, unit=True),
        'barbe_courte': T.Swatch(M.strand_tile((112, 114, 124), (188, 190, 198), (244, 244, 244), 9, 22, gap=0.6), 0.05, 0.10, 1.2, unit=True),
        'metal_gradue': T.Swatch(graduated, 0.3372, 0.040, 1.5, v0=-0.020, wrap=True, lie='across'),
        'metal_horizon': T.Swatch(horizon, 0.40, 0.066, 1.4, v0=-0.033, wrap=True, lie='across'),
        'metal_bague': T.Swatch(ring_paint, 0.060, 0.034, 1.8, v0=-0.017, wrap=True, lie='across'),
        'email_zodiaque': T.Swatch(zodiac_paint, 12 * SIGN, 0.046, 1.25, v0=-0.023, wrap=False, lie='across'),
        'ruban_or': T.Swatch(lambda t: moon_band(t, *velvet(t, 41), t.S, t.V, 0.0165, 42, 0.046), 0.368, 0.050, 1.3, v0=-0.025, wrap=True, lie='across'),
        'etoffe_ceinture': T.Swatch(sash, 0.40, 0.130, 1.1, v0=-0.065, wrap=True, lie='across'),
        'metal_astrolabe': T.Swatch(astrolabe, 0.148, 0.148, 1.9, v0=-0.074),
        'metal_rayon': T.Swatch(ray_tile, 0.165, 0.060, 1.3, unit=True),
        'cuir_livre': T.Swatch(book_cover, 0.170, 0.150, 1.6, v0=-0.075),
        'pages': T.Swatch(pages, 0.170, 0.180, 0.8, v0=-0.090),
        'corne': T.Swatch(lambda t: M.horn(t, (150, 124, 104), (206, 184, 158), 6), 0.024, 0.030, 1.2, v0=-0.015),
        'lueur_etoile': T.Swatch(lambda u, v: L.mix((250, 236, 196), (244, 186, 92), L.step(0.10, 0.90, u)), 0.03, 0.03, 0.8, unit=True),
        'lueur_soleil': T.Swatch(lambda u, v: L.mix((255, 236, 180), (252, 172, 64), np.clip(0.5 + 0.7 * L.fbm(np.stack([u * 6, v * 5, u * 0], 1).astype(F), 1.0, 3, 5), 0, 1)), 0.06, 0.12, 0.8, unit=True),
        'lueur_sable': T.Swatch(sand_tile, 0.10, 0.12, 0.9, unit=True),
        'astre_rouge': T.Swatch(planet_tile((108, 40, 30), (206, 110, 72), 3), 0.05, 0.10, 0.9, unit=True),
        'astre_bleu': T.Swatch(planet_tile((40, 74, 120), (150, 196, 220), 4), 0.06, 0.12, 0.9, unit=True),
        'astre_pale': T.Swatch(planet_tile((134, 126, 112), (222, 214, 194), 5), 0.05, 0.10, 0.9, unit=True),
        'astre_vert': T.Swatch(planet_tile((48, 92, 74), (150, 190, 140), 6), 0.05, 0.10, 0.9, unit=True),
    }
    face_at = hd.at(0, -0.03, 0.2)

    def regions(ob, p):
        if ob.name == 'tete':
            return np.where((p[:, 2] < -0.095) & (p[:, 1] > 1.52), 1, 0)
        if ob.name == 'velours_manteau':
            return np.where(p[:, 2] > 0.04, 1, 0)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'tete':
            return np.where(np.linalg.norm(p - face_at, axis=1) < 0.13, 2.9, 0.8)
        if ob.name == 'velours_manteau':
            mapped = np.hypot(p[:, 0], p[:, 1] - MAP[0]) < MAP[1] * 1.2
            return np.where(mapped & (p[:, 2] > 0.05), 1.05, 0.74)
        for start, value in (('oeil', 4.0), ('main', 1.6), ('velours_bonnet', 1.35), ('laine_echarpe', 1.2), ('cuir_camail', 1.35), ('laine_robe', 0.95), ('velours_manche', 0.92), ('lueurs', 1.0), ('velours_botte', 0.7), ('laiton', 0.95), ('anneaux', 0.8)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'sorcier_corps': corps, 'sorcier_bras': bras, 'sorcier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, shadows=FLESH, **QUALITY)


def graduated(t):
    """Anneau gradué : traits fins, chiffres inventés, bords moulurés."""
    w = 0.015
    s = t.S
    x = t.V
    a = np.abs(((s / 0.00562) % 1) - 0.5) * 0.00562
    ink = L.step(0.0009, 0.0005, 0.00281 - a) * (x > w * 0.42) * (x < w * 0.86)
    b = np.abs(((s / 0.0281) % 1) - 0.5) * 0.0281
    ink = np.maximum(ink, L.step(0.0012, 0.0007, 0.01405 - b) * (x > -w * 0.05) * (x < w * 0.86))
    k = np.floor(s / 0.0281)
    ds, dx = (s / 0.0281 - k - 0.5) * 0.0281, x + w * 0.42
    for j, lines in enumerate(([[(-0.3, -0.4), (0.0, 0.4), (0.3, -0.4)]], [[(0, -0.45), (0, 0.45)], [(-0.3, 0.1), (0.3, 0.1)]], [C.circle(0.32, 14)], [[(-0.3, 0.4), (0.3, 0.4), (-0.3, -0.4), (0.3, -0.4)]], [C.circle(0.30, 12, (0, 0.1)), [(0, -0.2), (0, -0.5)]])):
        m = np.nonzero((k % 5) == j)[0]
        if len(m):
            ink[m] = np.maximum(ink[m], C.line_mask(ds[m] / 0.0130, dx[m] / 0.0110, lines, 0.150))
    c, h = C.brass(t, seed=5, engrave=ink * (np.abs(x) < w))
    edge = L.step(w * 0.86, w * 0.97, np.abs(x))
    return L.mix(c, (236, 200, 126), edge * 0.6), h


SIGN = math.tau * (CAGE - 0.030) / 12  # longueur d'un signe sur l'anneau
ZODIAC = [  # douze signes inventés
    [[(-0.4, 0.3), (0.0, -0.1), (0.4, 0.3)], [(0, -0.1), (0, -0.45)]], [C.circle(0.22, 14, (0, -0.15)), [(-0.35, 0.42), (-0.15, 0.08)], [(0.35, 0.42), (0.15, 0.08)]],
    [[(-0.25, -0.4), (-0.25, 0.4)], [(0.25, -0.4), (0.25, 0.4)], [(-0.4, 0.4), (0.4, 0.4)], [(-0.4, -0.4), (0.4, -0.4)]], [C.spiral(1.6, 0.42, 30)],
    [C.circle(0.40, 18), C.circle(0.07, 8)], [[(-0.42, -0.2), (-0.14, 0.2), (0.14, -0.2), (0.42, 0.2)], [(-0.42, -0.42), (0.42, -0.42)]],
    [[(0, 0.45), (0.38, -0.3), (-0.38, -0.3), (0, 0.45)]], [[(-0.4, 0), (0.4, 0)], [(0.1, 0.28), (0.4, 0), (0.1, -0.28)]], [C.circle(0.34, 14, (0, 0), 0.6, 5.6)],
    [[(0, -0.45), (0, 0.45)], [(-0.3, 0.2), (0, 0.45), (0.3, 0.2)], [(-0.3, -0.2), (0.3, -0.2)]], [[(-0.4, 0.2), (0.4, 0.2)], [(-0.4, -0.2), (0.4, -0.2)], [(-0.1, 0.45), (0.1, -0.45)]],
    [C.circle(0.25, 12, (-0.18, 0)), C.circle(0.25, 12, (0.18, 0))],
]


EMBLEMS = [  # astres brodés du camail, un par feston : (traits, épaisseur)
    ([C.circle(0.42, 20)] + [[(0.55 * math.cos(q), 0.55 * math.sin(q)), (0.92 * math.cos(q), 0.92 * math.sin(q))] for q in np.arange(12) / 12 * math.tau], 0.10),
    ([C.circle(0.80, 24, (0, 0), 0.9, 5.4), C.circle(0.62, 20, (0.26, 0), 1.2, 5.1)], 0.10),
    ([C.circle(0.40, 18), [(-0.95, -0.30), (-0.50, -0.02), (0.50, 0.26), (0.95, 0.30), (0.60, 0.02), (-0.40, -0.28), (-0.95, -0.30)]], 0.095),
    ([C.circle(0.22, 12, (0.45, 0.40)), [(0.25, 0.30), (-0.85, -0.50)], [(0.34, 0.20), (-0.55, -0.70)], [(0.20, 0.44), (-0.90, -0.15)]], 0.095),
    ([[(0, 0.90), (0.18, 0.18), (0.90, 0), (0.18, -0.18), (0, -0.90), (-0.18, -0.18), (-0.90, 0), (-0.18, 0.18), (0, 0.90)]], 0.11),
    ([C.spiral(2.2, 0.85, 40)], 0.10),
]


def horizon(t):
    """Horizon de la sphère : limbe gradué, vents et mois en petits signes, bords clairs."""
    half, x = 0.028, t.V
    a = np.abs(((t.S / 0.0100) % 1) - 0.5) * 0.0100
    ink = L.step(0.0012, 0.0007, 0.0050 - a) * (x > half * 0.50) * (x < half * 0.84)
    b = np.abs(((t.S / 0.0500) % 1) - 0.5) * 0.0500
    ink = np.maximum(ink, L.step(0.0016, 0.0009, 0.0250 - b) * (np.abs(x) < half * 0.84))
    ink = np.maximum(ink, L.step(0.0012, 0.0007, np.abs(x - half * 0.50)) + L.step(0.0012, 0.0007, np.abs(x + half * 0.60)))
    k = np.floor(t.S / 0.0500)
    ds, dx = (t.S / 0.0500 - k - 0.5) * 0.0500, x + half * 0.05
    for j in range(8):
        m = np.nonzero((k % 8) == j)[0]
        if len(m):
            ink[m] = np.maximum(ink[m], C.line_mask(ds[m] / 0.024, dx[m] / 0.024, ZODIAC[j], 0.10))
    c, h = C.brass(t, low=(84, 58, 28), high=(184, 142, 74), seed=11, green=0.45, engrave=np.clip(ink, 0, 1))
    return L.mix(c, (232, 196, 122), L.step(half * 0.88, half * 0.98, np.abs(x)) * 0.55), h


def ring_paint(t):
    """Bague de barbe : petites étoiles gravées entre deux filets."""
    x = t.V
    ds = ((t.S / 0.0150) % 1 - 0.5) * 0.0150
    ink = np.maximum(C.star_shape(ds, x, 0.0070), L.step(0.0011, 0.0006, np.abs(np.abs(x) - 0.0095)))
    return C.brass(t, seed=15, engrave=ink)


def zodiac_paint(t):
    """Anneau de l'écliptique : émail bleu nuit, signes et cloisons d'or."""
    n = L.pmap(lambda p: L.fbm(p, 22, 3, 3), t.P)
    c = L.mix((16, 30, 82), (40, 74, 148), L.step(-0.4, 0.4, n))
    x, half = t.V, 0.022
    k = np.floor(t.S / SIGN)
    ds = (t.S / SIGN - k - 0.5) * SIGN
    ink = L.step(0.0022, 0.0012, SIGN / 2 - np.abs(ds))
    ink = np.maximum(ink, L.step(half * 0.80, half * 0.88, np.abs(x)))
    for j, lines in enumerate(ZODIAC):
        m = np.nonzero((k % 12) == j)[0]
        if len(m):
            ink[m] = np.maximum(ink[m], C.line_mask(ds[m] / 0.034, x[m] / 0.034, lines, 0.095))
    for q in (-0.045, 0.045):
        ink = np.maximum(ink, C.star_shape(ds - q, x, 0.0115))
    glint = L.step(0.20, 0.45, L.pmap(lambda p: L.fbm(p, 60, 2, 6), t.P))
    c = L.mix(c, (110, 150, 214), glint * 0.35)
    return C.gold(t, c, np.zeros(len(t), F), ink, 3, rise=0.0010, stitch=0.002, low=(140, 100, 46), high=(244, 208, 128))


def sash(t):
    """Ceinture d'étoffe rayée bleu et or."""
    c, h = C.cloth(t, (92, 30, 36), (158, 62, 56), 44, nap=1.2, dust=None)
    v = np.abs(t.V)
    ink = L.step(0.0030, 0.0016, np.abs(v - 0.036)) + L.step(0.0020, 0.0010, np.abs(v - 0.029))
    x, y, k = C.scatter(t.S, t.V, 26.0, 3, 0.2)
    ink = np.maximum(ink, C.star_shape(x, y, 0.0105) * (v < 0.026))
    fold = np.sin(t.V * 190 + 1.4 * np.sin(t.S * 22))
    c = c * (0.90 + 0.12 * fold)[:, None]
    return C.gold(t, c, h, np.clip(ink, 0, 1), 5, **GOLD)


def astrolabe(t):
    """Face d'un astrolabe : limbe gradué, tympan, araignée ajourée, alidade."""
    x, y = t.V / 0.074, (0.074 - t.S) / 0.074
    d, a = np.hypot(x, y), np.arctan2(y, x)
    ink = np.zeros(len(t), F)
    for r in (0.96, 0.80, 0.52, 0.30):
        ink = np.maximum(ink, L.step(0.020, 0.011, np.abs(d - r)))
    tick = np.abs(((a / math.tau * 60) % 1) - 0.5) * math.tau * d / 60
    ink = np.maximum(ink, L.step(0.012, 0.007, math.tau * d / 120 - tick) * (d > 0.86) * (d < 0.96))
    big = np.abs(((a / math.tau * 12) % 1) - 0.5) * math.tau * d / 12
    ink = np.maximum(ink, L.step(0.016, 0.009, math.tau * d / 24 - big) * (d > 0.80) * (d < 0.96))
    for k in range(5):  # almicantarats
        ink = np.maximum(ink, 0.7 * L.step(0.013, 0.007, np.abs(np.hypot(x, y + 0.30 - 0.16 * k) - (0.70 - 0.13 * k))) * (d < 0.78))
    c, h = C.brass(t, seed=7, engrave=ink * 0.9)
    web = np.zeros(len(t), F)  # araignée : jours sombres entre des pointes
    e = np.hypot(x - 0.10, y - 0.14)
    web = np.maximum(web, L.step(0.055, 0.040, np.abs(e - 0.44)))
    web = np.maximum(web, L.step(0.050, 0.036, np.abs(np.hypot(x, y) - 0.72)))
    for k in range(9):
        q = math.tau * k / 9 + 0.3
        px, py = 0.10 + 0.44 * math.cos(q), 0.14 + 0.44 * math.sin(q)
        web = np.maximum(web, C.line_mask(x, y, [[(px, py), (px + 0.20 * math.cos(q + 0.9), py + 0.20 * math.sin(q + 0.9))]], 0.055))
    shadow = L.step(0.0, 0.5, np.roll(web, 0))
    c = L.mix(c * 0.66, L.mix((168, 122, 56), (250, 214, 136), np.clip(0.5 + 0.8 * L.fbm(t.P, 40, 3, 9), 0, 1)), web)
    ruler = L.step(0.066, 0.052, np.abs(x * math.sin(0.9) - y * math.cos(0.9))) * (d < 0.90)
    c = L.mix(c, (236, 196, 116), ruler * 0.92)
    c = L.mix(c, (60, 40, 20), L.step(0.022, 0.012, np.abs(np.abs(x * math.sin(0.9) - y * math.cos(0.9)) - 0.066)) * (d < 0.90) * 0.6)
    c = L.mix(c, (150, 60, 44), L.step(0.075, 0.060, d))
    return c, h + 0.0014 * web + 0.0022 * ruler


def ray_tile(u, v):
    """Rayon de soleil en laiton : arête claire, nervures, pointe bleuie."""
    x = np.abs(u * 2 - 1) if False else np.abs(np.minimum(u, 1 - u) * 2 - 0.5) * 2
    n = L.fbm(np.stack([u * 7, v * 9, u * 0], 1).astype(F), 1.0, 3, 3)
    c = L.mix((110, 76, 34), (222, 178, 98), np.clip(0.55 + 0.6 * n + 0.25 * (1 - x), 0, 1))
    c = L.mix(c, (52, 34, 18), L.step(0.10, 0.04, np.abs(x - 0.72)) * 0.7)
    c = L.mix(c, (255, 228, 160), L.step(0.16, 0.04, x) * 0.45)
    return c * (0.55 + 0.45 * L.step(0.0, 0.35, v))[:, None]


def book_cover(t):
    """Plat du grimoire : cuir rouge estampé, soleil d'or, filets."""
    c, h = M.leather(t, (70, 22, 24), (134, 52, 44), seed=12)
    x, y = t.V, t.S - 0.084
    ink = L.step(0.0024, 0.0013, np.abs(np.maximum(np.abs(x) - 0.048, np.abs(y) - 0.070)))
    ink = np.maximum(ink, C.star_shape(x, y, 0.040, 12, 0.8) * (np.hypot(x, y) > 0.019))
    ink = np.maximum(ink, L.step(0.0022, 0.0012, np.abs(np.hypot(x, y) - 0.042)))
    return C.gold(t, c, h, ink, 13, **GOLD)


def pages(t):
    """Tranche des pages."""
    n = L.gnoise(np.stack([t.V * 1400, t.S * 9, t.S * 0], 1).astype(F), 3) + 0.6 * L.gnoise(np.stack([t.V * 500, t.S * 30, t.S * 0], 1).astype(F), 4)
    return L.mix((138, 116, 82), (224, 208, 172), np.clip(0.6 + 0.4 * n, 0, 1)), 0.0004 * n


def sand_tile(u, v):
    """Sablier : sable d'or qui luit en bas, filet au milieu, verre pâle en haut."""
    a = L.step(0.60, 0.66, v)
    c = L.mix((40, 62, 74), (104, 140, 152), np.clip(0.5 + 0.5 * np.sin(u * math.tau * 2), 0, 1))
    c = L.mix(c, (255, 208, 112), np.maximum(a, L.step(0.30, 0.38, v) * L.step(0.52, 0.45, v) * 0.8))
    return L.mix(c, (255, 244, 206), L.step(0.80, 0.95, v) * 0.5)


def planet_tile(low, high, seed):
    def paint(u, v):
        a = u * math.tau
        q = np.stack([np.cos(a) * np.sin(v * math.pi), np.cos(v * math.pi), np.sin(a) * np.sin(v * math.pi)], 1).astype(F)
        n = L.fbm(q, np.array([1.4, 5.0, 1.4], F), 4, seed)
        return L.mix(low, high, L.step(-0.45, 0.45, n)) * (0.92 + 0.10 * L.fbm(q, 9, 2, seed + 1))[:, None]
    return paint


def grey_eye(t):
    """Œil gris-bleu, pupille en étoile qui luit à peine."""
    a, th = t.S, t.V * math.tau
    x, y = a * np.cos(th), a * np.sin(th)
    fib = L.gnoise(np.stack([np.cos(th) * 9, np.sin(th) * 9, a * 5], 1).astype(F), 5)
    c = L.mix((206, 200, 194), (120, 92, 88), L.step(0.30, 0.75, a))
    ir = L.mix((176, 206, 222), (52, 84, 122), L.step(0.06, 0.36, a + 0.07 * fib))
    c = L.mix(c, ir, L.step(0.40, 0.37, a))
    c = L.mix(c, (22, 30, 46), L.step(0.045, 0.0, np.abs(a - 0.395)) * 0.85)
    c = L.mix(c, (8, 10, 20), L.step(0.17, 0.14, a))
    c = c * (1 - 0.55 * L.step(0.05, 0.46, y))[:, None]
    return L.mix(c, (255, 250, 240), L.step(0.055, 0.035, np.hypot(x - 0.12, y - 0.13))), np.zeros(len(t), F)


if __name__ == '__main__':
    main()
