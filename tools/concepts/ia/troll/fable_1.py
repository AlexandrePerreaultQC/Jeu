"""Troll n° 1 de Fable : le Vieux de la Tourbière.

Un vieux troll des marais que la forêt a pris pour un rocher : tapis de mousse fondu dans la peau,
amanites sur l'épaule, polypores et mousse pendante dans le dos, nid et ses œufs, lichens en
rosettes, pagne d'écorce, de fourrure et de cuir marqué d'une spirale d'ocre, pépite d'ambre qui
luit dans son filet de corde. Arme : un jeune chêne arraché dont les racines serrent une pierre.

Usage : /tmp/bv/bin/python fable_1.py <copie du jeu> <dossier de sortie> [full|corps|arme]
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
MOSS = {'kind': 'moss_carpet', 'low': (24, 42, 14), 'high': (78, 104, 34), 'tip': (124, 144, 58)}


def body():
    t0 = time.time()
    forme.clear()
    rnd = random.Random(21)
    moss_spots = {'corps': [], 'bras': [], 'jambe': []}
    brow_spots = []

    def grow(surf, h):
        """Coussins de mousse sur la bosse, la nuque, les épaules et le haut du dos ; souche sur la bosse."""
        b = kit.Batch()
        top = h.p((0, 0.17, 0.02))
        spots = [((0.0, 1.70, 0.16), 0.15, 0.045), ((-0.19, 1.66, 0.12), 0.13, 0.04), ((0.21, 1.65, 0.14), 0.12, 0.04),
                 ((-0.41, 1.58, 0.05), 0.13, 0.04), ((0.42, 1.57, 0.06), 0.12, 0.04), ((-0.14, 1.52, 0.38), 0.14, 0.045),
                 ((0.16, 1.46, 0.40), 0.13, 0.04), ((0.0, 1.34, 0.44), 0.12, 0.04), ((-0.27, 1.37, 0.36), 0.11, 0.035),
                 ((0.30, 1.30, 0.34), 0.10, 0.03), ((-0.08, 1.17, 0.42), 0.09, 0.03), ((0.02, top.y, top.z), 0.085, 0.011)]
        for i, (at, r, hgt) in enumerate(spots):
            moss_spots['corps'] += gear.mound(b, surf, at, r, hgt, 30 + i)
        for s in (-1, 1):   # sourcils : la mousse a pris sur les arcades (peinte, sans bosse)
            for x, y, z, r in ((0.060, 0.094, -0.196, 0.030), (0.110, 0.100, -0.158, 0.034), (0.150, 0.074, -0.108, 0.032)):
                brow_spots.append((surf.near(h.p((s * x, y, z)))[0], r))
        return b.objects('mousse'), []

    def grow_arm(surf):
        b = kit.Batch()
        moss_spots['bras'] += gear.mound(b, surf, (0.0, 0.19, 0.03), 0.13, 0.035, 61)
        moss_spots['bras'] += gear.mound(b, surf, (0.0, 0.08, 0.17), 0.08, 0.025, 62, lumps=5)
        return b.objects('mousse'), []

    p = {'hide': 0.0014, 'age': 1.15, 'grow': grow, 'grow_arm': grow_arm,
         'nose': [((0, 0.030, -0.215), (0.036, 0.05, 0.042)), ((0, -0.002, -0.262), (0.045, 0.05, 0.05)), ((0, -0.042, -0.292), (0.052, 0.052, 0.052)),
                  ((0, -0.086, -0.300), (0.047, 0.05, 0.045)), ((0.046, -0.066, -0.258), (0.034, 0.03, 0.036)), ((-0.046, -0.066, -0.258), (0.034, 0.03, 0.036))],
         'nostrils': [((0.028, -0.110, -0.288), (0.014, 0.012, 0.018), (-0.9, 0.3, 0)), ((-0.028, -0.110, -0.288), (0.014, 0.012, 0.018), (-0.9, -0.3, 0))],
         'ear': {'points': [(0.150, 0.0, 0.02), (0.245, 0.015, 0.05), (0.335, -0.035, 0.085), (0.405, -0.125, 0.11)], 'widths': [0.07, 0.125, 0.105, 0.055, 0.008], 'wdir': (0.25, 1.0, 0.2)}}
    h, trunk, sc = anat.build_trunk(p)
    arm, sca = anat.build_arm(p)
    leg, scl = anat.build_leg(p)
    commun.scatter_warts(trunk, sc.surf, [h.p((0.02, -0.03, -0.30)), h.p((0.13, -0.03, -0.12)), h.p((-0.10, 0.10, -0.16))], 16, 0.02, 0.009, 4)
    commun.scatter_warts(trunk, sc.surf, [(0.36, 1.42, -0.12), (-0.3, 1.2, -0.3), (0.25, 0.98, -0.42)], 22, 0.06, 0.013, 5)
    # mousse : un grain de petites touffes sur les coussins
    def mossy(spots):
        def mask(g, n):
            a = np.zeros(len(g), np.float32)
            for c, r in spots:
                a = np.maximum(a, np.clip(1.15 - np.linalg.norm(g - np.asarray(tuple(c), np.float32), axis=1) / r, 0, 1))
            return np.clip(a * 3, 0, 1)
        return mask
    commun.lumps(trunk, 48, 0.006, 15, mossy(moss_spots['corps']))
    commun.lumps(arm, 48, 0.006, 16, mossy(moss_spots['bras']))
    print('formes', round(time.time() - t0, 1)); t0 = time.time()

    reliefs = {'corps': Relief(trunk), 'bras': Relief(arm), 'jambe': Relief(leg)}
    head = h.p((0, 0, -0.08))
    lighten(trunk, 13000, [(head, 0.25, 0.8)], 0.6)
    lighten(arm, 4500, [(GRIP, 0.14, 0.6)], 0.6)
    lighten(leg, 3400, [((0, -0.65, -0.2), 0.16, 0.5)], 0.6)
    forme.paint(trunk, kit.material('derme'))
    forme.paint(arm, kit.material('derme_bras'))
    forme.paint(leg, kit.material('derme_jambe'))
    surf, surf_arm, surf_leg = kit.Surface(trunk), kit.Surface(arm), kit.Surface(leg)
    print('peaux', round(time.time() - t0, 1)); t0 = time.time()

    big, tiny = kit.Batch(), kit.Batch()        # corps : pièces peintes, petites pièces
    anat.head_extras(h, p, big, tiny)
    C0 = (0, 0.02)

    # --- ceinture de cuir, sous le ventre devant ---
    belt = surf.ring(0.80, 40, C0, 0.055)
    info = kit.ribbon(big, 'cuir', surf, belt, 0.085, 0.014, 0.004, 80)
    gear.studs(tiny, 'metal_bronze', info, 14, 0.012, 0.02)
    bq, bn, bt, bs = info[3]
    kit.torus(big, 'metal_bronze', bq + bn * 0.012, bn, 0.052, 0.012, 14, 6, 1.15, bs)
    kit.tube(tiny, 'os_crane', [bq + bn * 0.022 - bt * 0.06, bq + bn * 0.028 + bt * 0.065], [0.011, 0.006], 6)

    # --- pagne : lanières d'écorce dessous, peau de bête sur les hanches et le dos, pan de cuir devant ---
    def waist(a0, a1, n, drop=0.0, lift=0.012):
        out = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / (n - 1)
            q = surf.around(0.80 - 0.055 * math.cos(a) - drop, a, C0)
            r = V((q.x, 0, q.z - 0.02)).normalized()
            out.append(q + r * lift)
        return out

    clear = gear.clearance(surf, C0, 0.016)
    for k in range(12):
        a0 = math.tau * k / 12 + 0.12
        gear.panel(big, 'ecorce', waist(a0, a0 + math.tau / 12 * 0.86, 4, 0.01, 0.008), rnd.uniform(0.27, 0.36), 0.013, 0.10, 0.30, 40 + k, 6, C0, clear=clear, teeth=1)
    clear2 = gear.clearance(surf, C0, 0.034)
    gear.panel(big, 'fourrure', waist(0.95, math.tau - 0.95, 46, 0.0, 0.026), 0.28, 0.022, 0.14, 0.55, 77, 6, C0, clear=clear2, locks=(3, 6))
    flap = gear.panel(big, 'cuir_pan', waist(-0.38, 0.38, 9, 0.0, 0.032), 0.45, 0.014, 0.02, 0.05, 5, 8, C0, push=0.02, whole=True, narrow=0.38, point=0.22)
    spiral = []
    for i in range(40):   # marque du clan : une spirale d'ocre rouge
        a = i / 39 * math.tau * 1.9
        r = 0.05 + 0.26 * i / 39
        spiral.append(gear.grid_point(flap, 9, 0.5 + math.cos(a) * r * 0.9, 0.46 + math.sin(a) * r * 0.62))
    dots = [gear.grid_point(flap, 9, u, v) for u, v in ((0.5, 0.90), (0.36, 0.84), (0.64, 0.84))]
    border = [[gear.grid_point(flap, 9, u, 0.05 + 0.72 * i / 11) for i in range(12)] for u in (0.09, 0.91)]

    # --- crâne pendu à la ceinture, sur la hanche gauche ; bourse sur la droite ---
    sq = surf.around(0.745, -0.98, C0)
    sn = V((sq.x, 0, sq.z)).normalized()
    skull_at = sq + sn * 0.10 - UP * 0.115
    kit.skull(big, skull_at, 0.064, (sn + V((0, -0.1, -0.35))).normalized(), UP, 'os_crane', 'noir_orbite', 'dent')
    kit.tube(tiny, 'corde', kit.curve([sq + sn * 0.02 + UP * 0.05, skull_at + UP * 0.075 + sn * 0.01, skull_at + UP * 0.05], 6), 0.006, 5)
    gear.pouch(big, tiny, surf, surf.around(0.745, 1.05, C0), 0.062)

    # --- bandoulière : de l'épaule gauche à la hanche droite, pierre qui luit sur la poitrine ---
    strap_pts = [(-0.30, 1.56, 0.02), (-0.26, 1.50, -0.16), (-0.12, 1.34, -0.30), (0.08, 1.14, -0.36), (0.28, 0.96, -0.36), (0.40, 0.86, -0.12), (0.38, 0.90, 0.18),
                 (0.22, 1.08, 0.36), (0.0, 1.30, 0.42), (-0.20, 1.50, 0.30), (-0.30, 1.58, 0.10), (-0.30, 1.56, 0.02)]
    sinfo = kit.ribbon(big, 'cuir', surf, strap_pts, 0.075, 0.012, 0.004, 96)
    cq, cn, ct, cs = sinfo[19]
    kit.torus(big, 'metal_bronze', cq + cn * 0.010, cn, 0.034, 0.010, 14, 6)
    stone = cq + cn * 0.055 - UP * 0.125
    tilt = (V((0.12, 1, 0.08)).normalized(), V((1, -0.12, 0)).normalized())
    kit.ball(big, 'lueur_ambre', stone, (0.056, 0.070, 0.050), 9, 7, (tilt[1], tilt[0], tilt[1].cross(tilt[0])))
    kit.ball(big, 'lueur_ambre', stone + V((0.022, -0.045, -0.012)), (0.034, 0.038, 0.032), 7, 5)
    for nrm, rr in ((tilt[0], 0.058), (tilt[1], 0.068), (tilt[1].cross(tilt[0]), 0.070)):   # filet de corde
        kit.torus(tiny, 'corde', stone, nrm, rr, 0.005, 12, 4)
    kit.tube(tiny, 'corde', [cq + cn * 0.02 - UP * 0.03, stone + UP * 0.07], 0.0055, 5)

    # --- mousse qui pend du dos et des épaules ---
    roots = [(-0.52, 1.50, 0.08), (-0.47, 1.47, 0.20), (-0.38, 1.40, 0.34), (-0.28, 1.30, 0.40), (-0.14, 1.26, 0.45), (0.0, 1.22, 0.46), (0.13, 1.28, 0.44),
             (0.26, 1.22, 0.40), (0.38, 1.36, 0.30), (0.47, 1.46, 0.18), (0.5, 1.5, 0.05), (-0.20, 1.44, 0.42), (0.06, 1.40, 0.46), (-0.05, 1.10, 0.44),
             (0.2, 1.38, 0.42), (-0.34, 1.48, 0.30), (0.33, 1.50, 0.28)]
    gear.hanging(big, 'mousse_pend', surf, roots, 0.23, 0.024, 3, 0.1, cluster=3, wave=0.5)

    # --- champignons : amanites sur l'épaule gauche, consoles sur le flanc droit du dos ---
    caps = []
    for i, (at, hgt, rad) in enumerate((((-0.42, 1.58, 0.02), 0.19, 0.10), ((-0.30, 1.66, 0.10), 0.12, 0.068), ((-0.50, 1.52, -0.03), 0.085, 0.05), ((-0.37, 1.60, 0.20), 0.055, 0.034))):
        q, n = surf.near(at)
        caps.append(gear.toadstool(big, tiny, q, (n + V((-0.25, 0.9, -0.05))).normalized(), hgt, rad, 3 + i, lean=0.22 + 0.05 * i))
    for i, (at, rad) in enumerate((((0.30, 1.04, 0.36), 0.105), ((0.36, 1.17, 0.33), 0.085), ((0.29, 1.29, 0.37), 0.07), ((0.40, 1.00, 0.28), 0.06))):
        gear.bracket(big, surf, at, rad, rad * 0.6, 11 + i, tilt=0.12)

    # --- nid dans la mousse de l'épaule droite ; anneaux à l'oreille gauche ---
    gear.nest(big, tiny, surf, (0.36, 1.60, 0.09), 0.088, 6)
    for x, y, z, r in ((-0.300, -0.078, 0.072, 0.024), (-0.255, -0.052, 0.058, 0.019)):
        q, n = surf.near(h.p((x, y, z)))
        kit.torus(tiny, 'metal_bronze', q - UP * r * 0.72, h.d((0.7, -0.45, 0.25)), r, 0.0055, 10, 4)

    # --- bras : mousse qui pend de l'épaule, corde au poignet, ongle du pouce ---
    abig, atiny = kit.Batch(), kit.Batch()
    gear.hanging(abig, 'mousse_pend', surf_arm, [(0.15 * math.cos(a), 0.06, 0.03 + 0.17 * math.sin(a)) for a in (0.3, 1.0, 1.6, 2.2, 2.9, 4.0, 5.3)], 0.17, 0.022, 5, 0.2, wave=0.5)
    for k in range(3):
        ring = surf_arm.ring(-0.60 - k * 0.022, 16, (0, 0.0), 0.004 * (k - 1))
        gear.rope(abig, 'corde', [q + V((q.x, 0, q.z)).normalized() * 0.008 for q in ring], 0.012)
    anat.thumbnail(atiny)

    # --- jambes : corde sous le genou, ongles ---
    lbig, ltiny = kit.Batch(), kit.Batch()
    for k in range(2):
        ring = surf_leg.ring(-0.405 - k * 0.024, 16, (0, 0.0), 0.0)
        gear.rope(lbig, 'corde', [q + V((q.x, 0, q.z)).normalized() * 0.008 for q in ring], 0.013)
    anat.nails(ltiny)

    small = tiny.objects('petit') + atiny.objects('bpetit') + ltiny.objects('jpetit')
    pieces = {'troll_corps': [trunk] + big.objects('c') + [o for o in small if o.name.startswith('petit')],
              'troll_bras': [arm] + abig.objects('b') + [o for o in small if o.name.startswith('bpetit')],
              'troll_jambe': [leg] + lbig.objects('j') + [o for o in small if o.name.startswith('jpetit')]}
    print('equipement', round(time.time() - t0, 1), {k: kit.triangles(v) for k, v in pieces.items()}); t0 = time.time()

    skin = {'kind': 'troll_skin', 'low': (88, 94, 66), 'high': (154, 152, 110), 'back': (66, 78, 56), 'crease': (36, 32, 22), 'spot': (72, 60, 38), 'cell_dark': 0.13, 'cells': 78, 'relief_gain': 1.35}
    recipes = {
        'derme': dict(skin, relief=reliefs['corps'], belly=(0.72, 1.20, (192, 182, 128))),
        'derme_bras': dict(skin, relief=reliefs['bras'], seed=40), 'derme_jambe': dict(skin, relief=reliefs['jambe'], seed=80),
        'ivoire': {'kind': 'bone', 'low': (120, 96, 56), 'high': (232, 220, 186), 'bands': 0.12},
        'dent': {'kind': 'gradient', 'low': (140, 112, 62), 'high': (226, 212, 172)},
        'corne': {'kind': 'gradient', 'low': (84, 72, 48), 'high': (204, 188, 142)},
        'lueur_oeil': {'kind': 'eye_ball', 'iris': (255, 200, 60), 'iris2': (240, 120, 20)},
        'lueur_ambre': {'kind': 'amber', 'low': (150, 44, 4), 'high': (236, 124, 18), 'core': (255, 196, 70)},
        'cuir': {'kind': 'leather', 'low': (60, 38, 22), 'high': (116, 78, 46)},
        'cuir_pan': {'kind': 'leather', 'low': (72, 50, 30), 'high': (134, 98, 60), 'seed': 5},
        'fourrure': {'kind': 'fur', 'low': (60, 44, 28), 'high': (126, 96, 62), 'tip': (170, 144, 104)},
        'ecorce': {'kind': 'wood', 'low': (54, 42, 30), 'high': (112, 92, 66), 'axis': 1},
        'corde': {'kind': 'rope_twist', 'low': (118, 96, 58), 'high': (184, 158, 106)},
        'metal_bronze': {'kind': 'metal', 'low': (104, 74, 34), 'high': (184, 140, 66), 'rust': ((70, 110, 84), 0.35)},
        'os_crane': {'kind': 'bone', 'low': (146, 130, 96), 'high': (226, 214, 178)},
        'noir_orbite': {'kind': 'flat', 'low': (14, 10, 8), 'high': (26, 20, 16)},
        'mousse_pend': {'kind': 'strands', 'low': (18, 32, 12), 'high': (64, 88, 30), 'tip': (112, 132, 56)},
        'brindille': {'kind': 'gradient', 'low': (58, 44, 30), 'high': (140, 112, 74)},
        'nid_fond': {'kind': 'fur', 'low': (70, 58, 36), 'high': (150, 128, 80)},
        'oeuf': {'kind': 'gradient', 'low': (128, 178, 176), 'high': (196, 226, 216)},
        'chapeau': {'kind': 'cap_skin', 'low': (132, 22, 14), 'high': (216, 62, 28), 'edge': (226, 104, 40)},
        'lamelle': {'kind': 'gills', 'low': (150, 124, 86), 'high': (232, 214, 174), 'caps': caps},
        'pied_champi': {'kind': 'gradient', 'low': (146, 126, 92), 'high': (236, 226, 198)},
        'polypore': {'kind': 'bracket_cap', 'low': (104, 58, 26), 'high': (204, 136, 58), 'mid': (150, 80, 34)},
        'polypore_dessous': {'kind': 'gradient', 'low': (170, 150, 108), 'high': (232, 220, 178)},
    }
    eyes = [(h.p((s * 0.078, 0.022, -0.19)), 0.042) for s in (-1, 1)]
    moss_c, moss_b = dict(MOSS, relief=reliefs['corps']), dict(MOSS, relief=reliefs['bras'])
    ochre = (150, 42, 24)
    marks = [
        {'type': 'growth', 'on': ['derme'], 'color': (44, 64, 24), 'color2': (84, 108, 40), 'amount': 0.40, 'up': 0.25, 'center': (0, 1.42, 0.30), 'radius': 0.62, 'scale': 7, 'opacity': 0.8},
        {'type': 'growth', 'on': ['derme_bras'], 'color': (44, 64, 24), 'color2': (84, 108, 40), 'amount': 0.30, 'up': 0.35, 'above': -0.2, 'scale': 7, 'opacity': 0.8},
        {'type': 'rosettes', 'on': ['derme'], 'color': (146, 158, 118), 'color2': (190, 194, 152), 'amount': 0.30, 'scale': 19, 'avoid': [(h.p((0, 0.0, -0.14)), 0.17)], 'seed': 7},
        {'type': 'rosettes', 'on': ['derme_bras'], 'color': (146, 158, 118), 'color2': (190, 194, 152), 'amount': 0.28, 'scale': 19, 'seed': 8},
        {'type': 'rosettes', 'on': ['derme_jambe'], 'color': (146, 158, 118), 'color2': (190, 194, 152), 'amount': 0.26, 'scale': 19, 'seed': 9},
        {'type': 'cover', 'on': ['derme'], 'spots': moss_spots['corps'], 'recipe': moss_c, 'ragged': 0.55, 'fringe': 0.22, 'edge': 0.12, 'soft': 0.35, 'seed': 3},
        {'type': 'cover', 'on': ['derme'], 'spots': brow_spots, 'recipe': moss_c, 'ragged': 0.35, 'fringe': 0.3, 'edge': 0.12, 'soft': 0.5, 'seed': 6, 'avoid': eyes},
        {'type': 'cover', 'on': ['derme_bras'], 'spots': moss_spots['bras'], 'recipe': moss_b, 'ragged': 0.55, 'fringe': 0.22, 'edge': 0.12, 'soft': 0.35, 'seed': 4},
        {'type': 'band', 'on': ['derme_jambe'], 'y': -0.50, 'soft': 0.12, 'color': (58, 44, 28), 'color2': (92, 74, 48), 'opacity': 0.8},
        {'type': 'band', 'on': ['derme_bras'], 'y': -0.62, 'soft': 0.08, 'color': (62, 48, 30), 'color2': (96, 78, 50), 'opacity': 0.55},
        {'type': 'tint', 'on': ['derme'], 'spots': [(h.p((0, -0.04, -0.30)), 0.09), (h.p((0.13, -0.02, -0.12)), 0.07), (h.p((-0.13, -0.02, -0.12)), 0.07), (h.p((0, -0.13, -0.27)), 0.10)], 'color': (160, 110, 100), 'opacity': 0.28},
        {'type': 'stitching', 'on': ['cuir'], 'lines': gear.seams(info, 0.085) + gear.seams(sinfo, 0.075)},
        {'type': 'stripe', 'on': ['cuir_pan'], 'line': spiral, 'width': 0.011, 'color': ochre, 'taper': 0.5},
    ] + [{'type': 'stripe', 'on': ['cuir_pan'], 'line': line, 'width': 0.007, 'color': ochre, 'taper': 0.3} for line in border] \
      + [{'type': 'patch', 'on': ['cuir_pan'], 'center': tuple(q), 'radius': 0.016, 'color': ochre, 'ragged': 0.3} for q in dots]
    commun.DENSE[:] = [('corps', tuple(head), 0.27, 1.6)]
    commun.SOFT[:] = ['corps', 'bras', 'jambe']
    counts = painter.finish(pieces, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, marks, small=small)
    print('profondeur du corps x %.3f' % commun.fit_depth('troll_corps', os.path.join(DEST, 'monstres.glb'), list(pieces)))
    print('finish', round(time.time() - t0, 1))
    return sum(counts.values())


def weapon():
    """Gourdin-souche : un jeune chêne arraché, dont les racines serrent encore une pierre ; clous de fer."""
    t0 = time.time()
    forme.clear()
    rnd = random.Random(8)
    wood = [commun.limb([[-0.28, 0.035, 0.035, 0, 0], [-0.24, 0.056, 0.056, 0, 0], [-0.19, 0.050, 0.050, 0, 0], [-0.08, 0.045, 0.046, 0.0, 0], [0.12, 0.045, 0.047, 0.004, 0.0],
                         [0.32, 0.05, 0.052, 0.012, 0.004], [0.56, 0.062, 0.064, 0.02, -0.004], [0.80, 0.085, 0.082, 0.012, -0.012], [1.00, 0.115, 0.11, 0.0, -0.006],
                         [1.16, 0.135, 0.13, -0.006, 0.0], [1.26, 0.10, 0.10, 0, 0], [1.30, 0.05, 0.05, 0, 0]], 40, 20)]
    b = kit.Batch()
    ends = []
    for k in range(6):   # moignons de racines, qui remontent serrer la pierre
        a = math.tau * k / 6 + rnd.uniform(-0.2, 0.2)
        ca, sa = math.cos(a), math.sin(a)
        r1, r2, top = rnd.uniform(0.18, 0.22), rnd.uniform(0.20, 0.25), rnd.uniform(1.30, 1.42)
        pts = kit.curve([(ca * 0.06, 0.98, sa * 0.06), (ca * r1, 1.10, sa * r1), (ca * r2, 1.24, sa * r2), (ca * (r2 - 0.045), top, sa * (r2 - 0.045))], 9)
        kit.tube(b, 'argile', pts, [0.07, 0.062, 0.05, 0.042, 0.034], 10)
        ends.append((pts[-1], (pts[-1] - pts[-2]).normalized()))
    for at, r in (((0.07, 0.72, 0.03), 0.06), ((-0.05, 0.93, -0.07), 0.07), ((0.03, -0.25, 0.0), 0.062)):   # loupes
        kit.ball(b, 'argile', at, r, 10, 8)
    club = commun.fuse(wood + b.objects('r'), 'bois', 0.006, 3)
    # écorce : sillons le long du fût, un peu vrillés
    g, n = kit.coords(club), kit.normals(club)
    a = g[:, 1] * 1.3
    q = np.stack([g[:, 0] * np.cos(a) - g[:, 2] * np.sin(a), g[:, 1], g[:, 0] * np.sin(a) + g[:, 2] * np.cos(a)], 1)
    f = painter.vnoise(q * np.array([34.0, 3.2, 34.0], np.float32), 4)
    g += n * ((np.abs(f - 0.5) * 2) ** 0.7 * 0.012 - 0.006)[:, None]
    kit.set_coords(club, g)
    commun.lumps(club, 10, 0.004, 3)
    stone = commun.fuse([forme.ball((0.0, 1.345, 0.0), (0.150, 0.125, 0.140)), forme.ball((0.05, 1.40, -0.04), (0.10, 0.09, 0.10)), forme.ball((-0.06, 1.31, 0.05), (0.11, 0.10, 0.10))], 'pierre', 0.008, 2)
    g, n = kit.coords(stone), kit.normals(stone)
    d1, d2, ident = painter.voronoi(g, 9, 2)
    g += n * ((ident - 0.5) * 0.02 - 0.012 * painter.smooth(0.10, 0.0, d2 - d1))[:, None]
    kit.set_coords(stone, g)
    for ob in (club, stone):
        ob.data.transform(commun.LAY)
    rw, rs = Relief(club), Relief(stone)
    lighten(club, 2900)
    lighten(stone, 420)
    forme.paint(club, kit.material('bois_souche'))
    forme.paint(stone, kit.material('pierre_prise'))
    surf = kit.Surface(club)
    big, tiny = kit.Batch(), kit.Batch()
    L = lambda v: V((v[0], v[2], -v[1]))   # debout -> couchée
    # clous de fer forgé plantés dans la souche
    for k in range(11):
        a = math.tau * k / 11 * 2.0 + 0.4
        y = 0.92 + 0.36 * ((k * 0.37) % 1.0)
        hit = surf.cast(L((math.cos(a) * 0.6, y, math.sin(a) * 0.6)), L((0, y + 0.03, 0)))
        if hit is None:
            continue
        q, nn = hit
        ln = rnd.uniform(0.085, 0.13)
        kit.lathe(tiny, 'metal_fer', q - nn * 0.02, nn, [(0.022, 0.0, 0.0), (0.026, 0.022, 0.2), (0.017, 0.03, 0.35), (0.012, ln * 0.6, 0.7), (0.0, ln, 1.0)], 4)
    # frettes de fer
    for y, r in ((0.86, 0.098), (0.60, 0.072)):
        kit.lathe(big, 'metal_fer', L((0.012, y, -0.008)), L((0.02, 1, 0)), [(r - 0.004, -0.026, 0.0), (r + 0.006, -0.022, 0.2), (r + 0.008, 0.022, 0.8), (r - 0.004, 0.026, 1.0)], 14)
        for k in range(5):
            a = math.tau * k / 5 + y
            gear.stud(tiny, 'metal_fer', L((0.012 + math.cos(a) * (r + 0.008), y, -0.008 + math.sin(a) * (r + 0.008))), L((math.cos(a), 0, math.sin(a))), 0.012)
    # poignée : lanière de cuir enroulée, cordon et dent au pommeau
    for k in range(9):
        y = -0.165 + k * 0.045
        kit.lathe(big, 'cuir', L((0, y, 0)), L((0.16 * (1 if k % 2 else -1), 1, 0.1)), [(0.047, -0.024, 0.0), (0.056, -0.012, 0.3), (0.056, 0.012, 0.7), (0.047, 0.024, 1.0)], 10)
    down = V((0, -math.cos(commun.WRIST), math.sin(commun.WRIST)))   # la vraie verticale, l'arme au repos
    tie = L((0.0, -0.255, 0.0))
    loop = [tie + V((0.052, 0, 0)), tie + V((0.04, 0, 0)) + down * 0.05, tie + V((0.03, 0, 0)) + down * 0.11, tie + V((0.03, 0, 0)) + down * 0.16]
    kit.tube(tiny, 'corde', kit.curve(loop, 8), 0.007, 5)
    kit.horn(tiny, 'ivoire', [loop[-1], loop[-1] + down * 0.045 + V((0.004, 0, 0)), loop[-1] + down * 0.09 - V((0.008, 0, 0))], 0.016, 0.003, 6, 6, 0.0)
    # deux petits champignons et de la mousse du côté ombragé
    caps = []
    for i, (y, hgt, rad) in enumerate(((0.70, 0.06, 0.036), (0.76, 0.042, 0.026))):
        hit = surf.cast(L((-0.5, y, 0.25)), L((0, y, 0)))
        if hit:
            caps.append(gear.toadstool(big, tiny, hit[0], (hit[1] + L((0, 1.2, 0))).normalized(), hgt, rad, 5 + i, ring=False))
    moss_at = [(surf.cast(L((-0.6, y, z)), L((0, y, 0)))[0], r) for y, z, r in ((0.66, 0.2, 0.09), (0.80, 0.3, 0.10), (1.0, 0.35, 0.11), (1.16, 0.4, 0.10), (0.45, 0.1, 0.06))]
    small = tiny.objects('petit')
    pieces = {'massue_troll': [club, stone] + big.objects('m') + small}
    recipes = {
        'bois_souche': {'kind': 'wood_relief', 'low': (58, 42, 28), 'high': (128, 98, 64), 'axis': 2, 'relief': rw, 'crease': (26, 18, 12)},
        'pierre_prise': {'kind': 'stone_relief', 'low': (58, 58, 54), 'high': (108, 106, 98), 'relief': rs, 'cells': 22},
        'metal_fer': {'kind': 'metal', 'low': (58, 56, 58), 'high': (120, 118, 120), 'rust': ((122, 62, 30), 0.55)},
        'cuir': {'kind': 'leather', 'low': (60, 38, 22), 'high': (116, 78, 46)},
        'corde': {'kind': 'rope_twist', 'low': (118, 96, 58), 'high': (184, 158, 106)},
        'ivoire': {'kind': 'bone', 'low': (120, 96, 56), 'high': (232, 220, 186)},
        'chapeau': {'kind': 'cap_skin', 'low': (132, 22, 14), 'high': (216, 62, 28), 'edge': (226, 104, 40), 'warts': 80},
        'lamelle': {'kind': 'gills', 'low': (150, 124, 86), 'high': (232, 214, 174), 'caps': caps or [((0, 0, 0), (0, 1, 0))]},
        'pied_champi': {'kind': 'gradient', 'low': (146, 126, 92), 'high': (236, 226, 198)},
    }
    marks = [{'type': 'cover', 'on': ['bois_souche'], 'spots': moss_at, 'recipe': MOSS, 'ragged': 0.6, 'soft': 0.4, 'seed': 9},
             {'type': 'growth', 'on': ['pierre_prise'], 'color': (150, 150, 96), 'color2': (196, 170, 70), 'amount': 0.30, 'up': 0.1, 'scale': 12, 'opacity': 0.8}]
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
