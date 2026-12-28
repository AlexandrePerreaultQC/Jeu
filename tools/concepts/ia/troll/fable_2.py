"""Troll n° 2 de Fable : le Brise-Chaînes des mines de cristal.

Un troll des cavernes que des mineurs avaient mis aux fers : peau d'ardoise bleutée à grandes
plaques, oreilles de chauve-souris, yeux pâles, gerbes de cristaux qui crèvent la peau dans une
gangue de roche et la veinent de lueurs, collier et fers brisés, tablier marqué d'une main de
craie, jupe d'ardoises, pic de mineur dans le dos, lanterne à cristal, trousseau des geôliers.
Arme : une géode fendue, pleine de cristaux, griffée de fer au bout d'un étai de mine.

Usage : /tmp/bv/bin/python fable_2.py <copie du jeu> <dossier de sortie> [full|corps|arme]
(écrit monstres.glb/png et armes.glb/png, à photographier avec render.sh)."""
import math
import os
import random
import sys
import time

GAME, DEST = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else 'full'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), os.path.dirname(HERE), HERE]
import forme
import kit
import painter
import fable_commun as commun
import numpy as np
from mathutils import Vector as V
from fable_commun import Relief, lighten, GRIP

anat = gear = commun   # anatomie et équipement vivent dans le même module

UP = V((0, 1, 0))
ROCK = {'kind': 'stone_relief', 'low': (38, 38, 48), 'high': (98, 98, 112), 'cells': 34}
GLOW = {'kind': 'crystal', 'low': (6, 60, 90), 'high': (120, 236, 240)}
IRON = {'kind': 'metal', 'low': (44, 44, 50), 'high': (110, 110, 120), 'rust': ((104, 60, 36), 0.32)}
STEEL = {'kind': 'gradient', 'low': (34, 34, 40), 'high': (108, 110, 122)}
# gerbes de cristaux du corps : (point, taille, nombre, penche)
CLUSTERS = [((-0.06, 1.66, 0.24), 0.26, 11, (-0.15, 0.2, 0.8)), ((-0.40, 1.58, 0.05), 0.19, 8, (-0.6, 0.5, 0.2)), ((0.43, 1.57, 0.08), 0.13, 6, (0.6, 0.45, 0.3)),
            ((-0.31, 1.24, 0.36), 0.15, 7, (-0.4, 0.1, 0.6)), ((0.27, 1.08, 0.39), 0.11, 5, (0.3, 0.0, 0.5))]
ARM_CLUSTERS = [((0.0, 0.17, 0.08), 0.10, 5, (0, 0.5, 0.6)), ((0.0, -0.40, 0.15), 0.07, 4, (0, -0.1, 0.8))]


def rocky(spots):
    def mask(g, n):
        a = np.zeros(len(g), np.float32)
        for c, r in spots:
            a = np.maximum(a, np.clip(1.2 - np.linalg.norm(g - np.asarray(tuple(c), np.float32), axis=1) / r, 0, 1))
        return np.clip(a * 3, 0, 1)
    return mask


def body():
    t0 = time.time()
    forme.clear()
    rnd = random.Random(22)
    rock = {'corps': [], 'bras': []}

    def grow(surf, h):
        """Gangue : la roche crève la peau là où sortent les cristaux."""
        b = kit.Batch()
        for i, (at, size, count, lean) in enumerate(CLUSTERS):
            rock['corps'] += gear.mound(b, surf, at, size * 0.62, size * 0.22, 40 + i, lumps=7)
        return b.objects('gangue'), []

    def grow_arm(surf):
        b = kit.Batch()
        for i, (at, size, count, lean) in enumerate(ARM_CLUSTERS):
            rock['bras'] += gear.mound(b, surf, at, size * 0.66, size * 0.22, 60 + i, lumps=5)
        return b.objects('gangue'), []

    p = {'hide': 0.0042, 'hide_scale': 15, 'age': 0.95, 'forearm': 1.08, 'grow': grow, 'grow_arm': grow_arm, 'eye_slant': 0.30,
         'nose': [((0, 0.026, -0.210), (0.036, 0.046, 0.040)), ((0, -0.012, -0.240), (0.052, 0.042, 0.046)), ((0, -0.040, -0.252), (0.060, 0.036, 0.042)),
                  ((0.052, -0.044, -0.232), (0.040, 0.032, 0.038)), ((-0.052, -0.044, -0.232), (0.040, 0.032, 0.038))],
         'nostrils': [((0.030, -0.046, -0.285), (0.017, 0.013, 0.020), (0.0, 0.35, 0)), ((-0.030, -0.046, -0.285), (0.017, 0.013, 0.020), (0.0, -0.35, 0))],
         'ear': {'points': [(0.150, 0.02, 0.02), (0.26, 0.07, 0.05), (0.36, 0.14, 0.085), (0.44, 0.20, 0.11)], 'widths': [0.10, 0.20, 0.19, 0.10, 0.01], 'cup': 0.5},
         'tusk': [(0.100, -0.140, -0.200), (0.132, -0.088, -0.246), (0.160, -0.025, -0.254), (0.172, 0.045, -0.232)], 'tusk_r': 0.036}
    h, trunk, sc = anat.build_trunk(p)
    arm, sca = anat.build_arm(p)
    leg, scl = anat.build_leg(p)
    commun.hide_cells(trunk, 30, 0.009, 17, rocky(rock['corps']), 0.02)
    commun.hide_cells(arm, 30, 0.008, 18, rocky(rock['bras']), 0.02)
    scars = []
    for k in range(3):   # trois cicatrices de fouet en travers du pectoral gauche
        line = sc.front([(-0.36 + 0.02 * k, 1.37 - 0.065 * k), (-0.24, 1.335 - 0.07 * k), (-0.11, 1.27 - 0.065 * k)], 14)
        sc.crease(line, 0.006, 0.0035, 0.0022, 0.9, 0.3, k)
        scars.append(line)
    print('formes', round(time.time() - t0, 1)); t0 = time.time()

    reliefs = {'corps': Relief(trunk), 'bras': Relief(arm), 'jambe': Relief(leg)}
    head = h.p((0, 0, -0.08))
    lighten(trunk, 16600, [(head, 0.25, 0.8)], 0.6)
    lighten(arm, 5400, [(GRIP, 0.14, 0.6)], 0.6)
    lighten(leg, 4200, [((0, -0.65, -0.2), 0.16, 0.5)], 0.6)
    forme.paint(trunk, kit.material('derme'))
    forme.paint(arm, kit.material('derme_bras'))
    forme.paint(leg, kit.material('derme_jambe'))
    surf, surf_arm, surf_leg = kit.Surface(trunk), kit.Surface(arm), kit.Surface(leg)

    big, tiny = kit.Batch(), kit.Batch()
    anat.head_extras(h, p, big, tiny)
    C0 = (0, 0.02)
    veins = []
    for i, (at, size, count, lean) in enumerate(CLUSTERS):
        q, d = gear.crystals(big, 'lueur_cristal', surf, at, size, count, 70 + i, lean)
        veins.append((q, size * 1.9))

    # --- ceinture large, plaques de fer rivetées, boucle en anneau ---
    belt = surf.ring(0.80, 40, C0, 0.055)
    info = kit.ribbon(big, 'cuir', surf, belt, 0.115, 0.016, 0.004, 80)
    for k in range(11):
        q, n, t, s = info[int((k + 0.85) / 11 * (len(info) - 1)) % len(info)]
        gear.block(big, 'metal_fer', q, n, t, 0.085, 0.085, 0.010)
        for sx in (-1, 1):
            gear.stud(tiny, 'metal_fer', q + t * sx * 0.026 + n * 0.009, n, 0.009)
    bq, bn, bt, bs = info[2]
    kit.torus(big, 'metal_fer', bq + bn * 0.014, bn, 0.062, 0.014, 14, 6, 1.1, bs)

    def waist(a0, a1, n, drop=0.0, lift=0.012):
        out = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / (n - 1)
            q = surf.around(0.80 - 0.055 * math.cos(a) - drop, a, C0)
            out.append(q + V((q.x, 0, q.z - 0.02)).normalized() * lift)
        return out

    # --- jupe : cuir sombre dessous, deux rangs d'ardoises, tablier marqué d'une main de craie ---
    gear.panel(big, 'cuir_jupe', waist(0.45, math.tau - 0.45, 30, 0.01, 0.008), 0.30, 0.012, 0.10, 0.25, 31, 5, C0, clear=gear.clearance(surf, C0, 0.012), teeth=7)
    clear = gear.clearance(surf, C0, 0.024)
    count, rows = 11, []
    for k in range(count):   # un rang d'ardoises en écailles, qui passe par-dessus fesses et cuisses
        a = 0.64 + (math.tau - 1.28) * k / (count - 1)
        q = surf.around(0.80 - 0.055 * math.cos(a) - 0.04, a, C0)
        r = V((math.sin(a), 0, -math.cos(a)))
        rad = math.hypot(q.x - C0[0], q.z - C0[1]) + 0.026
        hgt = rnd.uniform(0.24, 0.30)
        rad2 = rad
        for j in range(1, 6):
            need = clear(V((C0[0] + r.x * rad, q.y - hgt * j / 5, C0[1] + r.z * rad)), 0.0)
            rad2 = max(rad2, rad + (need - rad) * 5 / j)
        rows.append([q.y, r, rad, rad2, hgt])
    for k in range(count):
        y, r, rad, rad2, hgt = rows[k]
        near = [rows[j][3] for j in (k - 1, k + 1) if 0 <= j < count]
        rad2 = max(rad2, sum(near) / len(near) - 0.01)
        lift = 0.014 * (k % 2)
        top = V((C0[0] + r.x * (rad + lift), y, C0[1] + r.z * (rad + lift)))
        bot = V((C0[0] + r.x * (rad2 + lift), y - hgt, C0[1] + r.z * (rad2 + lift)))
        gear.slab(big, 'ardoise', top, bot - top, r, rnd.uniform(0.215, 0.24), (bot - top).length, 0.018, 100 + k)
    flap = gear.panel(big, 'cuir_pan', waist(-0.36, 0.36, 9, 0.0, 0.034), 0.47, 0.014, 0.02, 0.05, 5, 8, C0, push=0.02, whole=True, narrow=0.3, point=0.2)
    G = lambda u, v: gear.grid_point(flap, 9, u, v)
    hand = [[G(0.5 + du * 0.55, 0.47), G(0.5 + du * 1.25, 0.22 + abs(du) * 0.55)] for du in (-0.17, -0.085, 0.0, 0.085, 0.17)] + [[G(0.40, 0.56), G(0.24, 0.47)]]
    palm = G(0.5, 0.55)
    dots = [G(u, 0.80) for u in (0.36, 0.5, 0.64)]

    # --- collier de fer et sa chaîne brisée, qui repose sur la poitrine ---
    collar = [(0, 1.365, -0.31), (0.20, 1.44, -0.22), (0.30, 1.56, -0.03), (0.21, 1.645, 0.05), (0, 1.675, 0.03), (-0.21, 1.645, 0.05), (-0.30, 1.56, -0.03), (-0.20, 1.44, -0.22), (0, 1.365, -0.31)]
    cinfo = kit.ribbon(big, 'metal_fer', surf, collar, 0.065, 0.018, 0.004, 64)
    gear.studs(tiny, 'metal_fer', cinfo, 12, 0.010, 0.02)
    cq, cn = cinfo[0][0], cinfo[0][1]
    kit.torus(tiny, 'metal_chaine', cq - UP * 0.03 + cn * 0.012, V((1, 0, 0)), 0.026, 0.008, 8, 4)
    pts, nrm = [], []
    for i in range(6):
        q, n = surf.near(V((0.012 * i, cq.y - 0.075 - 0.047 * i, cq.z - 0.02)))
        pts.append(q + n * 0.014)
        nrm.append(n)
    gear.chain_links(tiny, 'metal_chaine', pts, 0.066, 0.0095, nrm)
    # --- défense gauche cerclée de fer, anneaux à l'oreille droite ---
    kit.lathe(tiny, 'metal_chaine', h.p((-0.146, -0.057, -0.250)), h.d((-0.028, 0.063, -0.008)), [(0.022, -0.017, 0.3), (0.031, -0.013, 0.5), (0.030, 0.013, 0.6), (0.021, 0.017, 0.4)], 8)
    for x, y, z, r in ((0.31, 0.005, 0.07, 0.026), (0.365, 0.045, 0.088, 0.02)):
        q, n = surf.near(h.p((x, y, z)))
        kit.torus(tiny, 'metal_chaine', q - UP * r * 0.72, h.d((0.8, 0.45, 0.25)), r, 0.006, 10, 4)

    # --- sangle du pic : de l'épaule droite à la hanche gauche ; le pic pend dans le dos ---
    strap_pts = [(0.30, 1.56, 0.02), (0.26, 1.50, -0.16), (0.12, 1.34, -0.30), (-0.08, 1.14, -0.36), (-0.28, 0.96, -0.36), (-0.40, 0.86, -0.12), (-0.38, 0.90, 0.18),
                 (-0.22, 1.08, 0.36), (0.0, 1.30, 0.42), (0.20, 1.50, 0.30), (0.30, 1.58, 0.10), (0.30, 1.56, 0.02)]
    sinfo = kit.ribbon(big, 'cuir', surf, strap_pts, 0.075, 0.012, 0.004, 96)
    gear.studs(tiny, 'metal_fer', sinfo, 16, 0.010, 0.01)
    hq, hn = surf.near((0.10, 1.40, 0.47))
    top = hq + hn * 0.05
    low = surf.near((0.08, 0.80, 0.5))
    foot = low[0] + low[1] * 0.045
    gear.pick(big, tiny, [top, (top + foot) / 2 + V((0, 0, 0.012)), foot], (1, 0, 0.05), hn)
    lq = top + (foot - top).normalized() * 0.105
    kit.torus(big, 'cuir', lq, foot - top, 0.040, 0.012, 10, 5, 1.0)   # passant de cuir

    # --- lanterne à cristal sur la hanche gauche ; trousseau de clés des geôliers sur la droite ---
    sq = surf.around(0.74, -0.98, C0)
    sn = V((sq.x, 0, sq.z)).normalized()
    ltop = sq + sn * 0.135 - UP * 0.02
    gear.lantern(big, tiny, ltop, 0.125, 'metal_chaine', 'lueur_cristal')
    kit.tube(tiny, 'metal_chaine', [sq + sn * 0.03 + UP * 0.03, ltop + UP * 0.0], 0.007, 4)
    kq = surf.around(0.755, -0.60, C0)
    kn = V((kq.x, 0, kq.z)).normalized()
    ks = kn.cross(UP)
    rc = kq + kn * 0.115 - UP * 0.04
    kit.torus(tiny, 'metal_chaine', rc, kn, 0.046, 0.007, 10, 4)
    kit.tube(tiny, 'metal_chaine', [kq + kn * 0.03 + UP * 0.03, rc + UP * 0.046], 0.006, 4)
    for dx, ln in ((-0.034, 0.14), (0.0, 0.17), (0.036, 0.13)):
        gear.key(tiny, 'metal_chaine', rc - UP * 0.044 + ks * dx + kn * 0.004 * abs(dx) * 30, ln, ks, kn)

    # --- bras : cristaux, fer de forçat au poignet et sa chaîne brisée ---
    abig, atiny = kit.Batch(), kit.Batch()
    aveins = []
    for i, (at, size, count, lean) in enumerate(ARM_CLUSTERS):
        q, d = gear.crystals(abig, 'lueur_cristal', surf_arm, at, size, count, 90 + i, lean)
        aveins.append((q, size * 2.0))
    gear.shackle(abig, atiny, surf_arm, -0.545, -0.618, 'metal_fer', 3, (0, 0.01), 8)
    anat.thumbnail(atiny)

    # --- jambes : fer à la cheville, chaîne qui traîne derrière ---
    lbig, ltiny = kit.Batch(), kit.Batch()
    gear.shackle(lbig, ltiny, surf_leg, -0.455, -0.535, 'metal_fer', 3, (0, 0.01), 8, sway=(0, 0, 0.03))
    anat.nails(ltiny)

    small = tiny.objects('petit') + atiny.objects('bpetit') + ltiny.objects('jpetit')
    pieces = {'troll_corps': [trunk] + big.objects('c') + [o for o in small if o.name.startswith('petit')],
              'troll_bras': [arm] + abig.objects('b') + [o for o in small if o.name.startswith('bpetit')],
              'troll_jambe': [leg] + lbig.objects('j') + [o for o in small if o.name.startswith('jpetit')]}
    print('equipement', round(time.time() - t0, 1), {k: kit.triangles(v) for k, v in pieces.items()}); t0 = time.time()

    skin = {'kind': 'troll_skin', 'low': (78, 86, 108), 'high': (142, 148, 168), 'back': (50, 54, 78), 'crease': (26, 24, 40), 'spot': (48, 46, 70), 'cell_dark': 0.16, 'cells': 70, 'relief_gain': 1.35}
    recipes = {
        'derme': dict(skin, relief=reliefs['corps'], belly=(0.72, 1.20, (186, 178, 186))),
        'derme_bras': dict(skin, relief=reliefs['bras'], seed=40), 'derme_jambe': dict(skin, relief=reliefs['jambe'], seed=80),
        'ivoire': {'kind': 'bone', 'low': (104, 96, 84), 'high': (226, 222, 206), 'bands': 0.12},
        'dent': {'kind': 'gradient', 'low': (124, 112, 92), 'high': (222, 216, 196)},
        'corne': {'kind': 'gradient', 'low': (40, 40, 52), 'high': (150, 150, 160)},
        'lueur_oeil': {'kind': 'eye_ball', 'iris': (200, 250, 255), 'iris2': (60, 170, 230), 'ring': (8, 36, 66), 'white': (56, 64, 84), 'p': 0.075},
        'lueur_cristal': GLOW,
        'cuir': {'kind': 'leather', 'low': (38, 28, 24), 'high': (92, 68, 52)},
        'cuir_pan': {'kind': 'leather', 'low': (44, 34, 32), 'high': (98, 78, 66), 'seed': 5},
        'cuir_jupe': {'kind': 'leather', 'low': (26, 22, 22), 'high': (64, 52, 46), 'seed': 9},
        'ardoise': {'kind': 'stone', 'low': (18, 20, 28), 'high': (56, 60, 74), 'cells': 26},
        'metal_fer': IRON, 'metal_chaine': STEEL,
        'bois_manche': {'kind': 'wood', 'low': (62, 46, 30), 'high': (128, 100, 66), 'axis': 1},
    }
    chalk = (212, 208, 198)
    rock_c, rock_b = dict(ROCK, relief=reliefs['corps']), dict(ROCK, relief=reliefs['bras'])
    marks = [
        {'type': 'veins', 'on': ['derme'], 'spots': veins, 'color': (120, 220, 232), 'scale': 20, 'seed': 3},
        {'type': 'veins', 'on': ['derme_bras'], 'spots': aveins, 'color': (120, 220, 232), 'scale': 20, 'seed': 4},
        {'type': 'cover', 'on': ['derme'], 'spots': rock['corps'], 'recipe': rock_c, 'ragged': 0.4, 'fringe': 0.2, 'edge': 0.3, 'soft': 0.25, 'seed': 3},
        {'type': 'cover', 'on': ['derme_bras'], 'spots': rock['bras'], 'recipe': rock_b, 'ragged': 0.4, 'fringe': 0.2, 'edge': 0.3, 'soft': 0.25, 'seed': 4},
        {'type': 'band', 'on': ['derme_jambe'], 'y': -0.52, 'soft': 0.12, 'color': (104, 102, 112), 'color2': (146, 144, 150), 'opacity': 0.7},
        {'type': 'band', 'on': ['derme_bras'], 'y': -0.64, 'soft': 0.08, 'color': (104, 102, 112), 'color2': (146, 144, 150), 'opacity': 0.5},
        {'type': 'stitching', 'on': ['cuir'], 'lines': gear.seams(sinfo, 0.075)},
        {'type': 'patch', 'on': ['cuir_pan'], 'center': tuple(palm), 'radius': 0.046, 'color': chalk, 'ragged': 0.25},
    ] + [{'type': 'stripe', 'on': ['cuir_pan'], 'line': f, 'width': 0.012, 'color': chalk, 'taper': 0.3} for f in hand] \
      + [{'type': 'patch', 'on': ['cuir_pan'], 'center': tuple(q), 'radius': 0.014, 'color': chalk, 'ragged': 0.3} for q in dots] \
      + [{'type': 'stripe', 'on': ['derme'], 'line': line, 'width': 0.0042, 'color': (158, 150, 170), 'taper': 0.9} for line in scars]
    commun.DENSE[:] = [('corps', tuple(head), 0.27, 1.6)]
    commun.SOFT[:] = ['corps', 'bras', 'jambe']
    counts = painter.finish(pieces, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, marks, small=small)
    print('profondeur du corps x %.3f' % commun.fit_depth('troll_corps', os.path.join(DEST, 'monstres.glb'), list(pieces)))
    print('finish', round(time.time() - t0, 1))
    return sum(counts.values())


def weapon():
    """Masse-géode : un étai de mine cerclé de fer ; au bout, une géode fendue pleine de cristaux."""
    t0 = time.time()
    forme.clear()
    rnd = random.Random(9)
    L = lambda v: V((v[0], v[2], -v[1]))   # debout -> couchée
    shaft = commun.limb([[-0.28, 0.040, 0.040, 0, 0], [-0.24, 0.058, 0.058, 0, 0], [-0.19, 0.048, 0.048, 0, 0], [0.0, 0.046, 0.047, 0.0, 0], [0.30, 0.050, 0.052, 0.006, 0.0],
                         [0.60, 0.058, 0.060, 0.010, -0.004], [0.90, 0.066, 0.068, 0.004, -0.006], [1.10, 0.074, 0.074, 0, 0], [1.16, 0.05, 0.05, 0, 0]], 40, 20)
    club = commun.fuse([shaft], 'bois', 0.006, 2)
    g, n = kit.coords(club), kit.normals(club)
    a = g[:, 1] * 0.5
    q = np.stack([g[:, 0] * np.cos(a) - g[:, 2] * np.sin(a), g[:, 1], g[:, 0] * np.sin(a) + g[:, 2] * np.cos(a)], 1)
    f = painter.vnoise(q * np.array([40.0, 2.6, 40.0], np.float32), 4)
    g += n * ((np.abs(f - 0.5) * 2) ** 0.7 * 0.008 - 0.004)[:, None]
    kit.set_coords(club, g)
    C = V((0.0, 1.31, 0.0))
    mouth = V((0.0, 0.55, 0.83)).normalized()
    rock = commun.fuse([forme.ball(tuple(C), (0.185, 0.175, 0.18)), forme.ball((0.07, 1.37, -0.05), (0.12, 0.11, 0.12)), forme.ball((-0.08, 1.26, 0.06), (0.12, 0.11, 0.11)),
                        forme.ball((0.02, 1.23, -0.09), (0.11, 0.10, 0.11))], 'pierre', 0.007, 2, cut=[forme.ball(tuple(C + mouth * 0.115), (0.125, 0.125, 0.125))])
    g, n = kit.coords(rock), kit.normals(rock)
    d1, d2, ident = painter.voronoi(g, 10, 2)
    g += n * ((ident - 0.5) * 0.026 - 0.013 * painter.smooth(0.10, 0.0, d2 - d1))[:, None]
    kit.set_coords(rock, g)
    for ob in (club, rock):
        ob.data.transform(commun.LAY)
    rw, rs = Relief(club), Relief(rock)
    lighten(club, 1500)
    lighten(rock, 1500)
    forme.paint(club, kit.material('bois_etai'))
    forme.paint(rock, kit.material('pierre_geode'))
    surf, rsurf = kit.Surface(club), kit.Surface(rock)
    big, tiny = kit.Batch(), kit.Batch()
    # cristaux : la gerbe dans la géode, des éclats tout autour
    kit.crystal_cluster(big, 'lueur_cristal', L(C + mouth * 0.015), L(mouth), 0.20, 11, 0.9, 5)
    for k in range(8):
        a = math.tau * k / 8 + 0.4
        d = V((math.cos(a) * 0.95, rnd.uniform(-0.25, 0.5), math.sin(a) * 0.95)).normalized()
        if d.dot(mouth) > 0.45:
            continue
        hit = rsurf.cast(L(C + d * 0.6), L(C))
        if hit:
            ln = rnd.uniform(0.085, 0.125)
            kit.crystal(big, 'lueur_cristal', hit[0] - L(d) * 0.03, L(d), ln + 0.03, ln * 0.30, 6, rnd.uniform(0, 1))
    # griffes de fer qui tiennent la géode, collier, frettes
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        prong = kit.ribbon(big, 'metal_fer', rsurf, [L((math.cos(a) * 0.3, y, math.sin(a) * 0.3)) for y in (1.11, 1.18, 1.27, 1.36)], 0.052, 0.012, 0.003, 12)
        for i in (3, 10):
            gear.stud(tiny, 'metal_fer', prong[i][0], prong[i][1], 0.012)
    kit.lathe(big, 'metal_fer', L((0, 1.10, 0)), L((0, 1, 0)), [(0.070, -0.05, 0.0), (0.092, -0.04, 0.2), (0.104, 0.03, 0.8), (0.085, 0.05, 1.0)], 14)
    for y, r in ((0.80, 0.066), (0.52, 0.058)):
        kit.lathe(big, 'metal_fer', L((0.008, y, -0.004)), L((0.01, 1, 0)), [(r - 0.004, -0.026, 0.0), (r + 0.006, -0.022, 0.2), (r + 0.008, 0.022, 0.8), (r - 0.004, 0.026, 1.0)], 14)
        for k in range(5):
            a = math.tau * k / 5 + y
            gear.stud(tiny, 'metal_fer', L((0.008 + math.cos(a) * (r + 0.008), y, -0.004 + math.sin(a) * (r + 0.008))), L((math.cos(a), 0, math.sin(a))), 0.011)
    # poignée : lanière de cuir, pommeau de fer, anneau et chaîne brisée qui pend
    for k in range(9):
        y = -0.165 + k * 0.045
        kit.lathe(big, 'cuir', L((0, y, 0)), L((0.16 * (1 if k % 2 else -1), 1, 0.1)), [(0.047, -0.024, 0.0), (0.056, -0.012, 0.3), (0.056, 0.012, 0.7), (0.047, 0.024, 1.0)], 10)
    kit.lathe(big, 'metal_fer', L((0, -0.27, 0)), L((0, -1, 0)), [(0.060, -0.03, 0.0), (0.066, 0.0, 0.3), (0.05, 0.035, 0.7), (0.0, 0.045, 1.0)], 10)
    down = V((0, -math.cos(commun.WRIST), math.sin(commun.WRIST)))   # la vraie verticale, l'arme au repos
    ring = L((0, -0.325, 0))
    kit.torus(tiny, 'metal_chaine', ring, (1, 0, 0), 0.024, 0.0075, 8, 4)
    gear.hang_chain(tiny, 'metal_chaine', ring + down * 0.012, 3, 0.058, 0.0085, down)
    small = tiny.objects('petit')
    pieces = {'massue_troll': [club, rock] + big.objects('m') + small}
    recipes = {
        'bois_etai': {'kind': 'wood_relief', 'low': (52, 40, 30), 'high': (118, 94, 66), 'axis': 2, 'relief': rw, 'crease': (22, 16, 12)},
        'pierre_geode': dict(ROCK, relief=rs, cells=20),
        'metal_fer': IRON, 'metal_chaine': STEEL, 'lueur_cristal': GLOW,
        'cuir': {'kind': 'leather', 'low': (38, 28, 24), 'high': (92, 68, 52)},
    }
    cav = L(C + mouth * 0.115)
    marks = [{'type': 'veins', 'on': ['pierre_geode'], 'spots': [(L(C), 0.34)], 'color': (110, 214, 228), 'scale': 16, 'seed': 6, 'opacity': 0.8},
             {'type': 'cover', 'on': ['pierre_geode'], 'spots': [(cav, 0.128)], 'recipe': {'kind': 'crystal', 'low': (12, 74, 96), 'high': (84, 200, 210)}, 'ragged': 0.06, 'soft': 0.1, 'edge': 0.5, 'seed': 9}]
    commun.DENSE[:] = []
    commun.SOFT[:] = []   # l'arme garde le dépliage du peintre
    counts = painter.finish(pieces, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, marks, small=small)
    print('arme', round(time.time() - t0, 1))
    return sum(counts.values())


total = 0
if MODE in ('full', 'corps'):
    total += body()
if MODE in ('full', 'arme'):
    total += weapon()
print('TOTAL', total)
