"""Troll n° 3 de Fable : l'Écumeur des Récifs.

Un troll de mer qui pille les épaves : peau sarcelle mouchetée, ventre clair, crête dorsale et
oreilles en nageoires corail, ouïes, barbillons, balanes, étoiles de mer, varech, filet de pêche
en bandoulière avec ses flotteurs de liège et de verre, ceinture de cordage, pagne de toile à
voile rayée et rapiécée, lanterne de bord au bout d'une gaffe. Arme : une ancre rouillée
ligaturée à un espar brisé.

Usage : /tmp/bv/bin/python fable_3.py <copie du jeu> <dossier de sortie> [full|corps|arme]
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
FIN = {'kind': 'fin_web', 'low': (30, 92, 100), 'high': (238, 122, 70), 'dot': (252, 206, 130), 'edge': (250, 170, 96)}
ROPE = {'kind': 'rope_twist', 'low': (112, 92, 56), 'high': (186, 160, 108)}
KELP = {'kind': 'strands', 'low': (20, 28, 10), 'high': (60, 72, 24), 'tip': (100, 102, 40)}
SHELL = {'kind': 'gradient', 'low': (84, 78, 70), 'high': (230, 220, 200)}
CRUST = {'type': 'rosettes', 'color': (176, 170, 150), 'color2': (224, 216, 196), 'heart': (150, 146, 128), 'scale': 44, 'amount': 0.9, 'up': 0.0, 'opacity': 0.9}


def body():
    t0 = time.time()
    forme.clear()
    rnd = random.Random(23)

    def grow_arm(surf):   # nageoire le long de l'avant-bras, dans le plan du milieu
        return [commun.shell([(0, -0.44, 0.13), (0, -0.47, 0.22), (0, -0.52, 0.30), (0, -0.58, 0.37)], [0.27, 0.20, 0.12, 0.02], (0, 1.0, 0.2), 0.024, 0.0, 14, 7)], []

    def grow_leg(surf):   # nageoire du mollet
        return [commun.shell([(0, -0.40, 0.13), (0, -0.43, 0.21), (0, -0.48, 0.29), (0, -0.54, 0.36)], [0.25, 0.18, 0.11, 0.02], (0, 1.0, 0.2), 0.024, 0.0, 14, 7)], []

    p = {'hide': 0.0012, 'age': 0.8, 'fold': 0.9, 'belly': 1.06, 'grow_arm': grow_arm, 'grow_leg': grow_leg, 'eye_slant': 0.18,
         'nose': [((0, 0.022, -0.212), (0.040, 0.040, 0.036)), ((0, -0.014, -0.238), (0.060, 0.036, 0.040)), ((0, -0.044, -0.246), (0.072, 0.030, 0.038))],
         'nostrils': [((0.030, -0.032, -0.280), (0.017, 0.008, 0.020), (0.3, 0.5, 0.5)), ((-0.030, -0.032, -0.280), (0.017, 0.008, 0.020), (0.3, -0.5, -0.5))],
         'ear': {'points': [(0.150, 0.0, 0.02), (0.24, 0.04, 0.07), (0.33, 0.085, 0.14), (0.41, 0.14, 0.23)], 'widths': [0.07, 0.19, 0.21, 0.13, 0.015], 'thick': 0.019, 'cup': 0.3},
         'tusk': [(0.098, -0.140, -0.200), (0.118, -0.100, -0.236), (0.130, -0.060, -0.246), (0.132, -0.020, -0.238)], 'tusk_r': 0.034}
    h, trunk, sc = anat.build_trunk(p)
    arm, sca = anat.build_arm(p)
    leg, scl = anat.build_leg(p)
    for s in (-1, 1):   # ouïes : trois fentes sur le côté du cou
        for k in range(3):
            line = sc.near([h.p((s * (0.150 + 0.012 * k), -0.10 + 0.01 * k, 0.07 + 0.045 * k)), h.p((s * (0.168 + 0.012 * k), -0.16, 0.085 + 0.045 * k)), h.p((s * (0.160 + 0.012 * k), -0.215, 0.07 + 0.045 * k))], 12)
            sc.crease(line, 0.008, 0.007, 0.003, 0.8, 0.2, k)
    print('formes', round(time.time() - t0, 1)); t0 = time.time()

    reliefs = {'corps': Relief(trunk), 'bras': Relief(arm), 'jambe': Relief(leg)}
    head = h.p((0, 0, -0.08))
    lighten(trunk, 14500, [(head, 0.25, 0.8)], 0.6)
    lighten(arm, 5000, [(GRIP, 0.14, 0.6)], 0.6)
    lighten(leg, 3900, [((0, -0.65, -0.2), 0.16, 0.5)], 0.6)
    forme.paint(trunk, kit.material('derme'))
    forme.paint(arm, kit.material('derme_bras'))
    forme.paint(leg, kit.material('derme_jambe'))
    surf, surf_arm, surf_leg = kit.Surface(trunk), kit.Surface(arm), kit.Surface(leg)

    big, tiny = kit.Batch(), kit.Batch()
    anat.head_extras(h, p, big, tiny)
    C0 = (0, 0.02)
    for s in (-1, 1):   # barbillons de silure aux coins de la bouche : longs, souples, bout renflé
        p0 = h.p((s * 0.116, -0.105, -0.19))
        path = kit.curve([p0, p0 + V((s * 0.05, -0.03, -0.03)), p0 + V((s * 0.09, -0.10, -0.03)), p0 + V((s * 0.08, -0.18, -0.01)), p0 + V((s * 0.10, -0.23, 0.0))], 10)
        kit.tube(tiny, 'barbillon', path, [0.011, 0.008, 0.006, 0.0045, 0.004], 5, 1.0, 0.0, 0.8)
        kit.ball(tiny, 'barbillon', path[-1], (0.009, 0.013, 0.009), 6, 4, None, 1.0)
        path = kit.curve(h.pts([(s * x, y, z) for x, y, z in p['ear']['points']]), 18)   # rayons des oreilles en nageoire
        ws = kit._radii([w * h.scale for w in p['ear']['widths']], 18)
        wd = h.d((0.0, 1.0, 0.25)) * (-1 if s > 0 else 1)
        for u in (-0.8, -0.42, 0.0, 0.42, 0.8):
            ray = []
            for i in (1, 5, 9, 13, 16 if abs(u) > 0.5 else 17):
                t = (path[min(i + 1, 17)] - path[max(i - 1, 0)]).normalized()
                wv = (wd - t * wd.dot(t)).normalized()
                ray.append(path[i] + wv * u * ws[i] * 0.5 - t.cross(wv) * p['ear']['cup'] * ws[i] * 0.5 * (1 - u * u))
            kit.tube(tiny, 'rayon', ray, [0.0085, 0.0075, 0.006, 0.0045, 0.003], 4, 1.0, 0.0, 1.0)

    # --- crête dorsale : du crâne au haut du dos ---
    gear.crest(tiny, big, surf, [h.p((0, 0.17, -0.05)), h.p((0, 0.14, 0.12)), (0, 1.69, 0.13), (0, 1.60, 0.33), (0, 1.45, 0.43)], [0.07, 0.13, 0.17, 0.17, 0.13, 0.06], (0, 0.3, 0.3), 10)

    # --- filet de pêche en bandoulière, de l'épaule gauche à la hanche droite ; flotteurs ---
    net_pts = [(-0.30, 1.56, 0.02), (-0.26, 1.50, -0.16), (-0.12, 1.34, -0.30), (0.08, 1.14, -0.36), (0.28, 0.96, -0.36), (0.40, 0.86, -0.12), (0.38, 0.88, 0.18),
               (0.22, 1.02, 0.36), (0.0, 1.20, 0.44), (-0.22, 1.42, 0.33), (-0.30, 1.58, 0.10), (-0.30, 1.56, 0.02)]
    edges = gear.net(tiny, 'filet', surf, net_pts, 0.30, 0.105, 0.008, 0.0042, 96, 4)
    for e in edges:
        kit.tube(tiny, 'corde', e, 0.0085, 5)
    low = edges[1]
    for i in range(2, len(low) - 1, 4):   # flotteurs de liège enfilés sur la ralingue
        d = (low[i + 1] - low[i - 1]).normalized()
        kit.lathe(tiny, 'liege', low[i] - d * 0.028, d, [(0.012, 0.0, 0.2), (0.024, 0.008, 0.5), (0.027, 0.028, 0.8), (0.024, 0.048, 0.5), (0.012, 0.056, 0.2)], 6)
    hq = min(low, key=lambda q: (q - V((0.20, 0.98, -0.42))).length)   # deux boules de verre pendues au bas du filet, devant
    for k, (dx, dy, r) in enumerate(((0.045, -0.13, 0.058), (0.02, -0.235, 0.046))):
        c = hq + V((hq.x, 0, hq.z)).normalized() * (0.05 + dx) + UP * dy
        kit.ball(big, 'metal_verre', c, r, 10, 7)
        for nrm in ((0.1, 1, 0.1), (1, 0.1, 0), (0, 0.1, 1)):
            kit.torus(tiny, 'corde', c, nrm, r * 1.04, 0.0045, 10, 3)
        kit.tube(tiny, 'corde', [hq if k == 0 else c + UP * 0.10, c + UP * r], 0.005, 4)

    # --- ceinture de cordage à deux tours, gros nœud ; pagne de toile à voile rayée, varech ---
    for k in range(2):
        ring = surf.ring(0.805 - k * 0.036, 36, C0, 0.055)
        gear.rope(big, 'corde_grosse', [q + V((q.x, 0, q.z - 0.02)).normalized() * 0.014 for q in ring], 0.021, 44)
    kq = surf.around(0.80 - 0.055 * math.cos(-0.5), -0.5, C0)
    kn = V((kq.x, 0, kq.z - 0.02)).normalized()
    gear.knot(big, 'corde_grosse', kq + kn * 0.03 - UP * 0.02, kn, 0.062)

    def waist(a0, a1, n, drop=0.0, lift=0.012):
        out = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / (n - 1)
            q = surf.around(0.80 - 0.055 * math.cos(a) - drop, a, C0)
            out.append(q + V((q.x, 0, q.z - 0.02)).normalized() * lift)
        return out

    clear = gear.clearance(surf, C0, 0.016)
    for k, (a0, a1, ln) in enumerate(((0.45, 2.35, 0.33), (2.15, 4.2, 0.37), (4.0, 5.85, 0.31))):
        gear.panel(big, 'toile', waist(a0, a1, 14, 0.02, 0.010 + 0.006 * (k % 2)), ln, 0.010, 0.12, 0.35, 50 + k, 6, C0, clear=clear, teeth=5)
    flap = gear.panel(big, 'toile', waist(-0.44, 0.44, 9, 0.02, 0.030), 0.43, 0.011, 0.02, 0.16, 7, 8, C0, push=0.02, whole=True, teeth=3)
    G = lambda u, v: gear.grid_point(flap, 9, u, v)
    patch = [G(0.56, 0.40), G(0.84, 0.42), G(0.82, 0.70), G(0.55, 0.66), G(0.56, 0.40)]
    kelp_at = [surf.around(0.78, a, C0) for a in (0.75, 1.3, 1.9, 2.5, 3.14, 3.8, 4.4, 5.0, 5.55)]
    gear.hanging(big, 'varech', surf, kelp_at, 0.30, 0.030, 31, 0.25, cluster=2, wave=0.6)
    hk = surf.around(0.77, 0.62, C0)   # gros hameçon pendu à la ceinture
    hn = V((hk.x, 0, hk.z)).normalized()
    hs = hn.cross(UP)
    hook = [hk + hn * 0.05, hk + hn * 0.06 - UP * 0.14, hk + hn * 0.06 - UP * 0.20 + hs * 0.03, hk + hn * 0.06 - UP * 0.21 + hs * 0.085, hk + hn * 0.06 - UP * 0.15 + hs * 0.10]
    kit.tube(tiny, 'metal_fer', kit.curve(hook, 12), [0.009, 0.010, 0.010, 0.008, 0.002], 5)
    kit.torus(tiny, 'metal_fer', hook[0] + UP * 0.016, hs, 0.018, 0.006, 8, 4)

    # --- varech drapé sur l'épaule droite ; étoile de mer sur le ventre ; balanes ---
    for k, pts in enumerate(([(0.27, 1.26, -0.31), (0.33, 1.44, -0.18), (0.38, 1.585, 0.02), (0.36, 1.52, 0.24), (0.31, 1.30, 0.39)],     # varech drapé sur l'épaule droite
                             [(0.40, 1.30, -0.24), (0.46, 1.50, -0.08), (0.47, 1.57, 0.10), (0.42, 1.42, 0.30), (0.40, 1.22, 0.36)],
                             [(0.20, 1.36, -0.30), (0.27, 1.52, -0.14), (0.28, 1.62, 0.06), (0.24, 1.58, 0.26), (0.20, 1.40, 0.41)])):
        gear.frond(big, 'varech', surf, pts, 0.07, 40 + k, 22)
        gear.hanging(big, 'varech', surf, [pts[0], pts[-1]], 0.20, 0.034, 45 + k, 0.2, cluster=2, wave=0.7)
    gear.starfish(big, surf, (-0.16, 1.02, 0.46), 0.085, 5, 'etoile', 1.0)
    gear.starfish(big, surf, (-0.21, 1.00, -0.45), 0.105, 2)
    crust = []
    for i, (at, r, n) in enumerate((((0.40, 1.56, 0.10), 0.10, 7), ((0.26, 1.00, 0.38), 0.10, 6), (tuple(h.p((-0.085, 0.155, -0.02))), 0.05, 4), ((0.27, 1.40, -0.26), 0.06, 4), ((-0.33, 0.98, 0.30), 0.08, 5))):
        crust += gear.barnacles(tiny, 'balane', surf, at, r, n, 80 + i, (0.012, 0.027) if r > 0.06 else (0.009, 0.016))

    # --- gaffe dans le dos, glissée sous le filet : la lanterne du bord se balance au-dessus de l'épaule ---
    q1, n1 = surf.near((-0.25, 1.20, 0.6))
    q2, n2 = surf.near((-0.35, 1.56, 0.5))
    pole = [V((-0.17, 0.70, 0.40)), q1 + n1 * 0.035, q2 + n2 * 0.035, V((-0.43, 1.84, 0.17)), V((-0.47, 1.94, 0.0))]
    kit.tube(big, 'bois_gaffe', kit.curve(pole, 14), [0.024, 0.022, 0.019, 0.015], 6, 1.0, 0.0, 1.0)
    tip = pole[-1]
    kit.torus(tiny, 'metal_fer', tip + V((0, -0.022, -0.012)), (1, 0, 0), 0.02, 0.006, 8, 4, 1.0, None, 0.7)
    kit.lathe(tiny, 'metal_fer', tip + V((0.004, -0.03, 0.03)), (-0.1, 0.5, -0.85), [(0.019, 0.0, 0.3), (0.017, 0.05, 0.5), (0.0, 0.095, 0.9)], 5)
    gear.lantern(big, tiny, tip + V((0, -0.035, -0.012)), 0.105, 'metal_laiton', 'lueur_lanterne', False)

    # --- bras : cordage au poignet, balanes sur l'épaule et le coude ---
    abig, atiny = kit.Batch(), kit.Batch()
    for k in range(2):
        ring = surf_arm.ring(-0.598 - k * 0.026, 16, (0, 0.0), 0.0)
        gear.rope(abig, 'corde', [q + V((q.x, 0, q.z)).normalized() * 0.008 for q in ring], 0.014)
    acrust = gear.barnacles(atiny, 'balane', surf_arm, (0.0, 0.17, 0.08), 0.09, 6, 91) + gear.barnacles(atiny, 'balane', surf_arm, (0.0, -0.34, -0.11), 0.07, 4, 92, (0.010, 0.02))
    gear.hanging(abig, 'varech', surf_arm, [(0.0, -0.62, 0.12), (0.09, -0.62, 0.06), (-0.09, -0.62, 0.06)], 0.16, 0.026, 44, 0.25, cluster=1, wave=0.6)
    anat.thumbnail(atiny)

    # --- jambes : cordage sous le genou, balanes sur le tibia ---
    lbig, ltiny = kit.Batch(), kit.Batch()
    ring = surf_leg.ring(-0.405, 16, (0, 0.0), 0.0)
    gear.rope(lbig, 'corde', [q + V((q.x, 0, q.z)).normalized() * 0.008 for q in ring], 0.014)
    lcrust = gear.barnacles(ltiny, 'balane', surf_leg, (0.0, -0.50, -0.14), 0.08, 5, 93)
    anat.nails(ltiny)

    small = tiny.objects('petit') + atiny.objects('bpetit') + ltiny.objects('jpetit')
    pieces = {'troll_corps': [trunk] + big.objects('c') + [o for o in small if o.name.startswith('petit')],
              'troll_bras': [arm] + abig.objects('b') + [o for o in small if o.name.startswith('bpetit')],
              'troll_jambe': [leg] + lbig.objects('j') + [o for o in small if o.name.startswith('jpetit')]}
    print('equipement', round(time.time() - t0, 1), {k: kit.triangles(v) for k, v in pieces.items()}); t0 = time.time()

    skin = {'kind': 'troll_skin', 'low': (30, 84, 78), 'high': (84, 140, 116), 'back': (18, 52, 62), 'crease': (10, 30, 36), 'spot': (12, 44, 52), 'cell_dark': 0.10, 'cells': 70,
            'relief_gain': 1.25, 'spot_amount': 0.22}
    cream = (240, 222, 168)
    recipes = {
        'derme': dict(skin, relief=reliefs['corps'], belly=(0.74, 1.36, cream)),
        'derme_bras': dict(skin, relief=reliefs['bras'], seed=40), 'derme_jambe': dict(skin, relief=reliefs['jambe'], seed=80),
        'ivoire': {'kind': 'bone', 'low': (118, 104, 70), 'high': (236, 228, 200), 'bands': 0.12},
        'dent': {'kind': 'gradient', 'low': (136, 120, 84), 'high': (232, 224, 196)},
        'corne': {'kind': 'gradient', 'low': (30, 60, 66), 'high': (196, 196, 160)},
        'lueur_oeil': {'kind': 'eye_ball', 'iris': (214, 255, 150), 'iris2': (40, 196, 120), 'ring': (6, 40, 34), 'white': (70, 84, 70)},
        'lueur_lanterne': {'kind': 'amber', 'low': (226, 112, 16), 'high': (255, 204, 90), 'core': (255, 236, 160), 'veins': 0.25},
        'barbillon': {'kind': 'gradient', 'low': (40, 104, 110), 'high': (244, 128, 80), 'scale': 2},
        'epine': {'kind': 'gradient', 'low': (34, 70, 78), 'high': (226, 204, 160)},
        'rayon': {'kind': 'gradient', 'low': (16, 54, 60), 'high': (110, 160, 140)},
        'voile': FIN,
        'filet': {'kind': 'gradient', 'low': (48, 40, 28), 'high': (96, 82, 56)},
        'corde': ROPE, 'corde_grosse': dict(ROPE, twist=95.0, seed=3),
        'liege': {'kind': 'gradient', 'low': (112, 72, 40), 'high': (196, 146, 92)},
        'metal_verre': {'kind': 'gradient', 'low': (18, 84, 70), 'high': (130, 214, 170)},
        'toile': {'kind': 'striped_cloth', 'low': (150, 140, 112), 'high': (214, 204, 172), 'stripe': (146, 54, 44), 'weave': 110},
        'varech': KELP,
        'etoile': {'kind': 'cap_skin', 'low': (156, 52, 22), 'high': (240, 116, 50), 'wart': (252, 206, 150), 'warts': 80, 'edge': (246, 150, 80)},
        'balane': SHELL,
        'bois_gaffe': {'kind': 'wood', 'low': (70, 54, 36), 'high': (142, 116, 80), 'axis': 1},
        'metal_laiton': {'kind': 'gradient', 'low': (96, 76, 34), 'high': (206, 170, 88)},
        'metal_fer': {'kind': 'gradient', 'low': (44, 40, 38), 'high': (120, 108, 100)},
    }
    fin_c = dict(FIN)
    ears = [(h.p((s * 0.34, 0.095, 0.16)), 0.16) for s in (-1, 1)]
    dots = {'type': 'rosettes', 'color': (112, 180, 150), 'color2': (160, 210, 180), 'heart': (136, 196, 166), 'scale': 40, 'amount': 0.36, 'up': 0.5, 'opacity': 0.55}
    marks = [
        dict(dots, on=['derme'], seed=7, avoid=[(h.p((0, -0.02, -0.16)), 0.15)]), dict(dots, on=['derme_bras'], seed=8), dict(dots, on=['derme_jambe'], seed=9),
        {'type': 'cover', 'on': ['derme'], 'spots': [(h.p((0, -0.215, -0.13)), 0.17)], 'recipe': {'kind': 'flat', 'low': (196, 186, 150), 'high': (228, 218, 182)}, 'ragged': 0.3, 'soft': 0.6, 'edge': 0.0, 'opacity': 0.85, 'seed': 2},
        {'type': 'cover', 'on': ['derme'], 'spots': ears, 'recipe': fin_c, 'grad': 0.7, 'ragged': 0.15, 'soft': 0.55, 'edge': 0.0, 'seed': 5},
        {'type': 'cover', 'on': ['derme_bras'], 'spots': [((0, -0.53, 0.31), 0.14)], 'recipe': fin_c, 'grad': 0.7, 'ragged': 0.15, 'soft': 0.6, 'edge': 0.0, 'seed': 6},
        {'type': 'cover', 'on': ['derme_jambe'], 'spots': [((0, -0.49, 0.30), 0.135)], 'recipe': fin_c, 'grad': 0.7, 'ragged': 0.15, 'soft': 0.6, 'edge': 0.0, 'seed': 7},
        dict(CRUST, on=['derme'], spots=[(q, 0.075) for q, r in crust], seed=11), dict(CRUST, on=['derme_bras'], spots=[(q, 0.07) for q, r in acrust], seed=12),
        dict(CRUST, on=['derme_jambe'], spots=[(q, 0.07) for q, r in lcrust], seed=13),
        {'type': 'band', 'on': ['derme_jambe'], 'y': -0.60, 'soft': 0.07, 'color': (134, 124, 90), 'color2': (176, 164, 122), 'opacity': 0.5},
        {'type': 'patch', 'on': ['toile'], 'center': tuple(G(0.70, 0.55)), 'radius': 0.075, 'color': (70, 96, 112), 'ragged': 0.12},
        {'type': 'stitching', 'on': ['toile'], 'lines': [patch], 'color': (236, 226, 196), 'step': 0.03},
    ] + [{'type': 'stripe', 'on': ['derme_bras'], 'line': [(0, y, 0.15), (0, y + (-0.58 - y) * 0.85, 0.15 + 0.22 * 0.85)], 'width': 0.006, 'color': (16, 56, 62), 'taper': 0.4} for y in (-0.34, -0.40, -0.46, -0.52)] \
      + [{'type': 'stripe', 'on': ['derme_jambe'], 'line': [(0, y, 0.15), (0, y + (-0.54 - y) * 0.85, 0.15 + 0.21 * 0.85)], 'width': 0.006, 'color': (16, 56, 62), 'taper': 0.4} for y in (-0.30, -0.36, -0.42, -0.48)]
    commun.DENSE[:] = [('corps', tuple(head), 0.27, 1.6)]
    commun.SOFT[:] = ['corps', 'bras', 'jambe']
    counts = painter.finish(pieces, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, marks, small=small)
    print('profondeur du corps x %.3f' % commun.fit_depth('troll_corps', os.path.join(DEST, 'monstres.glb'), list(pieces)))
    print('finish', round(time.time() - t0, 1))
    return sum(counts.values())


def weapon():
    """Ancre emmanchée : une ancre de fer rouillé ligaturée au bout d'un espar brisé."""
    t0 = time.time()
    forme.clear()
    rnd = random.Random(10)
    L = lambda v: V((v[0], v[2], -v[1]))   # debout -> couchée
    spar = commun.limb([[-0.28, 0.040, 0.040, 0, 0], [-0.24, 0.058, 0.058, 0, 0], [-0.19, 0.048, 0.048, 0, 0], [0.0, 0.046, 0.047, 0.0, 0], [0.30, 0.050, 0.052, 0.005, 0.0],
                        [0.55, 0.056, 0.058, 0.004, -0.003], [0.72, 0.058, 0.058, 0, 0], [0.80, 0.045, 0.05, 0.008, 0], [0.86, 0.02, 0.025, 0.012, 0]], 40, 20)
    club = commun.fuse([spar], 'bois', 0.006, 2)
    g, n = kit.coords(club), kit.normals(club)
    f = painter.vnoise(g * np.array([40.0, 2.6, 40.0], np.float32), 4)
    g += n * ((np.abs(f - 0.5) * 2) ** 0.7 * 0.008 - 0.004)[:, None]
    kit.set_coords(club, g)
    club.data.transform(commun.LAY)
    rw = Relief(club)
    lighten(club, 1500)
    forme.paint(club, kit.material('bois_espar'))
    big, tiny = kit.Batch(), kit.Batch()
    C, R = V((0.0, 1.44, 0.0)), 0.265
    kit.tube(big, 'metal_ancre', [L((0, 0.56, 0.0)), L((0, 1.0, 0.0)), L(C)], [0.036, 0.034, 0.038], 8)     # verge
    arc = [C + V((0, -R * (1 - math.cos(t)), R * math.sin(t))) for t in [(-1.8 + 3.6 * i / 14) for i in range(15)]]
    kit.tube(big, 'metal_ancre', [L(q) for q in arc], [0.020, 0.030, 0.040, 0.048, 0.040, 0.030, 0.020], 7)        # bras
    kit.lathe(big, 'metal_ancre', L(C - V((0, 0.02, 0))), L((0, 1, 0)), [(0.050, 0.0, 0.3), (0.040, 0.05, 0.6), (0.0, 0.09, 1.0)], 7)   # diamant
    for sgn, i in ((-1, 0), (1, 14)):   # pattes
        tan = (arc[i] - arc[i + (1 if i == 0 else -1)]).normalized()
        nrm = V((0, 0, sgn))
        gear.slab(big, 'metal_ancre', L(arc[i] - tan * 0.05), L(tan), L(nrm), 0.15, 0.17, 0.022, 3 + i)
    kit.tube(big, 'metal_ancre', [L((-0.25, 0.80, 0)), L((0.25, 0.80, 0))], [0.02, 0.026, 0.02], 6)             # jas
    for sx in (-1, 1):
        kit.ball(big, 'metal_ancre', L((sx * 0.25, 0.80, 0)), 0.038, 7, 5)
    for k in range(7):   # ligature de cordage
        kit.torus(big, 'corde', L((0.004, 0.565 + k * 0.024, 0.0)), L((0.05 * (1 if k % 2 else -1), 1, 0)), 0.060 - 0.0016 * k, 0.0125, 12, 4)
    crust = []
    for i, (q, d) in enumerate(((arc[2], (0, -0.3, -1)), (arc[4], (0.6, 0.5, -0.4)), (arc[10], (-0.5, 0.6, 0.4)), (arc[12], (0, -0.2, 1)), (V((0.0, 1.20, 0.0)), (1, 0, 0.2)), (V((0.0, 1.08, 0.0)), (-0.8, 0, -0.5)),
                                (arc[7], (0.7, 0.6, 0.1)), (arc[6], (-0.6, 0.6, -0.2)))):
        dn = V(d).normalized()
        r = rnd.uniform(0.016, 0.028)
        kit.lathe(tiny, 'balane', L(q + dn * 0.026), L(dn), [(r, 0.0, 0.0), (r * 0.74, r * 0.75, 0.55), (r * 0.46, r * 1.0, 1.0), (r * 0.30, r * 0.55, 0.36)], 5)
        crust.append((L(q), 0.09))
    down = V((0, -math.cos(commun.WRIST), math.sin(commun.WRIST)))   # la vraie verticale, l'arme au repos
    side = V((1, 0, 0))
    for i, k in enumerate((1, 3, 12)):   # varech accroché aux bras de l'ancre
        gear.strand(big, 'varech', L(arc[k]), down, side, rnd.uniform(0.20, 0.30), 0.034, 60 + i, 5, 0.6)
    for y, r in ((0.40, 0.060), (0.14, 0.055)):   # frettes de l'espar
        kit.lathe(big, 'metal_ancre', L((0.004, y, -0.002)), L((0.01, 1, 0)), [(r - 0.004, -0.024, 0.0), (r + 0.006, -0.02, 0.2), (r + 0.008, 0.02, 0.8), (r - 0.004, 0.024, 1.0)], 12)
    for k in range(7):   # poignée : cordage serré
        kit.torus(big, 'corde', L((0, -0.15 + k * 0.034, 0)), L((0.08 * (1 if k % 2 else -1), 1, 0)), 0.052, 0.013, 12, 4)
    kit.lathe(big, 'metal_ancre', L((0, -0.27, 0)), L((0, -1, 0)), [(0.060, -0.03, 0.0), (0.066, 0.0, 0.3), (0.05, 0.035, 0.7), (0.0, 0.045, 1.0)], 10)
    ring = L((0, -0.325, 0))
    kit.torus(tiny, 'metal_chaine', ring, (1, 0, 0), 0.026, 0.008, 8, 4)
    gear.hang_chain(tiny, 'metal_chaine', ring + down * 0.012, 3, 0.062, 0.009, down)
    small = tiny.objects('petit')
    pieces = {'massue_troll': [club] + big.objects('m') + small}
    recipes = {
        'bois_espar': {'kind': 'wood_relief', 'low': (70, 58, 44), 'high': (150, 130, 100), 'axis': 2, 'relief': rw, 'crease': (30, 24, 18)},
        'metal_ancre': {'kind': 'metal', 'low': (46, 40, 38), 'high': (104, 90, 80), 'rust': ((128, 70, 38), 0.6)},
        'metal_chaine': {'kind': 'gradient', 'low': (40, 36, 34), 'high': (116, 104, 96)},
        'corde': ROPE, 'balane': SHELL, 'varech': KELP,
    }
    marks = [dict(CRUST, on=['metal_ancre'], spots=crust, seed=14),
             {'type': 'growth', 'on': ['metal_ancre'], 'color': (40, 84, 60), 'color2': (84, 124, 70), 'amount': 0.34, 'up': 0.1, 'scale': 9, 'opacity': 0.75},
             {'type': 'growth', 'on': ['bois_espar'], 'color': (40, 84, 60), 'color2': (84, 124, 70), 'amount': 0.22, 'up': 0.1, 'scale': 9, 'opacity': 0.6}]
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
