"""Butin des trois boss dont l'objet datait d'avant leur nouveau modèle : la Lame-sangsue (22.3, le
Sorcier-corbeau), l'Écu maudit (23.1, le Gisant) et la Lame de givre (25.1, le Vieux Roi des glaces).
Chacun reprend les matières et la lumière de son boss.

Mêmes conventions que armes.py : une arme se modèle debout, la poignée à l'origine, et elle est rangée
couchée. Le plat d'une lame est dans le plan (x, y) ; rangée, son tranchant, s'il est seul, regarde +x, le
côté qui mène les coups (weapon_basis, dans combat_anim.gd). Le bouclier est debout, face à -z.

python reliques.py <copie du jeu> <dossier de sortie> [brouillon] [sangsue] [ecu] [givre]
"""
import math
import os
import random
import sys

import armes as W  # d'abord : il pose les chemins et charge bpy
import numpy as np
from mathutils import Vector, geometry

import armurerie as R
import commun as C
import coulee as G
import ecailles as D
import meteore as E
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP, QUALITY = W.STEP, W.QUALITY
RAVEN = W.script(os.path.join(W.ROOT, 'sorcier', 'opus_3.py'))
TOMB = W.script(os.path.join(W.ROOT, 'chevalier', 'opus_1.py'))
KING = W.script(os.path.join(W.ROOT, 'dragon', 'opus_1.py'))
WISP = ((14, 92, 46), (56, 214, 104), (206, 255, 190))      # feu follet : bord, corps, cœur
HALF_TURN = np.diag([-1.0, 1.0, -1.0])                      # un demi-tour autour du manche


def plane(line, z=0.0):
    """Une ligne du plan (x, y), en trois dimensions."""
    line = np.asarray(line, float)
    return np.column_stack([line, np.full(len(line), z)])


def ribbon(bag, mat, P, half, up):
    """Un trait de lumière posé sur une surface : un ruban de deux triangles par pas, tourné vers up.
    Son sac se vide avec fix=False : rien ne dit de quel côté est le dehors d'un ruban ouvert."""
    P, up = np.asarray(P, float), np.asarray(up, float)
    n = len(P)
    side = L.unit(np.cross(up, np.gradient(P, axis=0))) * L.spread(half, n)[:, None]
    s = L.arc_length(P)
    bag.grid(mat, np.stack([P + side, P - side], 1), s / s[-1], np.array([0.0, 1.0]), grads=np.repeat(s / s[-1], 2))


# --- Lame-sangsue ---------------------------------------------------------------------------------------

# Dos et tranchant du bec, du crâne à la pointe. Le tranchant a la dent des faucons, juste avant le crochet.
BACK = L.spline(np.array(((0.044, 0.222), (0.066, 0.290), (0.077, 0.365), (0.078, 0.465), (0.070, 0.585), (0.050, 0.700), (0.014, 0.808), (-0.040, 0.896), (-0.104, 0.946), (-0.168, 0.940), (-0.214, 0.900), (-0.234, 0.838)), float), 90)
EDGE = np.concatenate([L.spline(np.array(part, float), 60) for part in (
    ((-0.028, 0.222), (-0.043, 0.295), (-0.050, 0.390), (-0.051, 0.500), (-0.048, 0.615), (-0.055, 0.712), (-0.080, 0.782), (-0.126, 0.822)),
    ((-0.126, 0.822), (-0.124, 0.858), (-0.146, 0.884), (-0.190, 0.882), (-0.234, 0.838)))])
THICK = ((0.0, 0.0265), (0.25, 0.0205), (0.60, 0.0150), (0.88, 0.0095), (1.0, 0.0030))   # demi-épaisseur au dos, le long du bec
BEVEL = ((0.0, 0.03), (0.10, 0.20), (0.28, 0.58), (0.50, 0.86), (0.72, 1.0), (0.90, 0.88), (1.0, 0.34))   # et du tranchant au dos


def on_beak(q, t):
    """Point du bec : q du crâne (0) à la pointe (1), t du tranchant (0) au dos (1)."""
    q, t = np.atleast_1d(q).astype(float), np.atleast_1d(t).astype(float)

    def at(line):
        s = L.arc_length(line)
        return np.stack([np.interp(q * s[-1], s, line[:, k]) for k in (0, 1)], 1)
    return at(EDGE) * (1 - t)[:, None] + at(BACK) * t[:, None]


def across_beak(P):
    """Où tombe chaque point : (part du tranchant au dos, part du crâne à la pointe, distance au tranchant)."""
    flat = np.stack([P[:, 0], P[:, 1], P[:, 0] * 0], 1).astype(F)
    db, along = L.seg_dist(flat, plane(BACK))
    de, _ = L.seg_dist(flat, plane(EDGE))
    return de / (de + db + 1e-6), along / L.arc_length(BACK)[-1], de


def leech():
    """Un crâne de corbeau pour garde, bec ouvert : le long bec crochu est la lame. La vie bue remonte
    par ses veines jusqu'à la fiole que serre une patte d'oiseau. Dessinée le bec vers -x, puis tournée."""
    print('sangsue', flush=True)
    g = random.Random(12)
    s_ = 0.0028 * STEP
    f = L.Field(L.ticks(-0.245, 0.110, s_), L.ticks(0.055, 0.960, s_), L.ticks(-0.068, 0.068, 0.0022 * STEP))
    flat = np.stack([a.ravel() for a in np.meshgrid(f.ax[0], f.ax[1], indexing='ij')] + [np.zeros(len(f.ax[0]) * len(f.ax[1]))], 1).astype(F)
    shape = (len(f.ax[0]), len(f.ax[1]), 1)
    away = W.outline_distance(flat[:, 0], flat[:, 1], np.concatenate([BACK, EDGE[::-1]])).astype(F)
    t, q, _ = across_beak(flat)
    half = (np.interp(q, *zip(*THICK)) * np.interp(t, *zip(*BEVEL))).astype(F)
    zz = np.abs(f.ax[2])[None, None, :]
    f.d = np.maximum(away.reshape(shape), (zz - half.reshape(shape)) * F(0.8))
    for q0 in (0.235, 0.41, 0.445, 0.63):                                                          # brèches du tranchant
        x, y = on_beak(q0, 0.0)[0]
        f.ell((x - 0.003, y, 0), (0.0075, g.uniform(0.005, 0.010), 0.02), 0.002, None, 'cut')
    big = 1.17                                                                                     # le crâne, agrandi depuis la nuque
    at = lambda x, y, z=0.0: (x * big, 0.088 + (y - 0.088) * big, z * big)
    fat = lambda *r: tuple(v * big for v in r)
    many = lambda *P: [at(*p) for p in P]
    f.ell(at(0.030, 0.148), fat(0.050, 0.064, 0.0455), 0.014)                                      # la boîte du crâne
    f.ell(at(0.014, 0.206), fat(0.040, 0.052, 0.0345), 0.016)
    f.path([(0.018, 0.122, 0), (0.002, 0.088, 0), (0, 0.062, 0)], [0.034, 0.025, 0.0205], 0.012, 10)   # la nuque
    f.ell(at(-0.036, 0.214), fat(0.017, 0.056, 0.0170), 0.006, None, 'cut')                        # la gorge, entre les deux becs
    for s in (-1, 1):
        f.path(many((0.040, 0.246, s * 0.017), (0.050, 0.206, s * 0.033), (0.045, 0.164, s * 0.041), (0.024, 0.128, s * 0.040)), fat(0.0060, 0.0100, 0.0095, 0.0060), 0.016, 18)      # arcade
        f.path(many((-0.014, 0.252, s * 0.019), (-0.025, 0.206, s * 0.037), (-0.025, 0.160, s * 0.045), (-0.008, 0.118, s * 0.042)), fat(0.0055, 0.0048, 0.0050, 0.0068), 0.005, 18)    # barre jugale
        f.ell(at(0.0110, 0.187, s * 0.047), fat(0.0225, 0.0250, 0.0270), 0.004, None, 'cut')         # orbite
        f.ell(at(0.0030, 0.143, s * 0.054), fat(0.0140, 0.0170, 0.0145), 0.005, None, 'cut')
        f.path(many((0.041, 0.262, s * 0.0250), (0.041, 0.296, s * 0.0235), (0.033, 0.334, s * 0.0205)), fat(0.0050, 0.0066, 0.0025), 0.003, 14, 'cut')                              # narine
        f.path(many((-0.022, 0.116, s * 0.037), (-0.052, 0.164, s * 0.034), (-0.082, 0.232, s * 0.022), (-0.105, 0.306, s * 0.007)), fat(0.0092, 0.0080, 0.0085, 0.0092), 0.005, 22, flat=((0, 0, 1), 0.78))
    f.path(many((-0.102, 0.292), (-0.121, 0.362), (-0.129, 0.425), (-0.118, 0.478)), fat(0.0125, 0.0118, 0.0086, 0.0022), 0.008, 20, flat=((0, 0, 1), 0.80))      # le bec du bas
    for k in range(3):                                                                             # sutures du crâne
        f.stroke(f.settle(many(*((0.076, 0.128 + 0.020 * k + 0.006 * math.sin(v * 160 + k), v) for v in np.linspace(-0.036, 0.036, 13)))), 0.0030, 0.0026, 0.0008, seed=k)
    crack = f.settle(many((0.080, 0.112, 0.010), (0.081, 0.134, 0.020), (0.074, 0.156, 0.015), (0.072, 0.178, 0.024), (0.060, 0.200, 0.019)))
    f.stroke(crack, 0.0062, 0.0110, 0.0010, taper=0.5, wobble=0.003, seed=4)
    # les veines : une grande, et ses affluents qui descendent du tranchant vers le crâne
    veins = []
    for s in (-1, 1):
        g = random.Random(40)                                                                       # les mêmes des deux côtés
        run = np.linspace(0.075, 0.955, 26)
        main = np.interp(run, (0.07, 0.5, 0.8, 0.96), (0.66, 0.60, 0.50, 0.40)) + 0.030 * np.sin(run * 25 + 1) + 0.014 * np.sin(run * 61)
        main_t = lambda q: float(np.interp(q, run, main))
        course = [(run, main, (0.0036, 0.0032, 0.0024, 0.0008))]
        for k in range(9):
            q0 = 0.125 + 0.089 * k + g.uniform(-0.016, 0.016)
            reach, end = g.uniform(0.060, 0.120), g.uniform(0.13, 0.27)
            u = np.linspace(1, 0, 8)                                                                # du tranchant à la grande veine
            sway = g.uniform(0.007, 0.016) * g.choice((-1, 1)) * np.sin(u * math.tau * 0.9)
            way = q0 + reach * u ** 0.75 + sway, main_t(q0) + (end - main_t(q0)) * u ** 1.25
            course.append(way + ((0.0006, 0.0015, 0.0022),))
            if k % 3 != 2:                                                                          # une fourche, vers le crâne ou vers la pointe
                u = np.linspace(1, 0, 6)
                i, to = 4, g.choice((-1.0, 0.7))
                far = way[0][i] + to * g.uniform(0.030, 0.045), g.uniform(0.14, 0.24)
                course.append((way[0][i] + (far[0] - way[0][i]) * u ** 0.8, way[1][i] + (far[1] - way[1][i]) * u ** 1.3, (0.0005, 0.0011, 0.0014)))
        for q_, t_, r in course:
            P = np.column_stack([on_beak(q_, t_), s * np.interp(q_, *zip(*THICK)) * np.interp(t_, *zip(*BEVEL))])
            if q_ is run:                                                                           # la grande veine naît dans l'orbite
                P = L.spline(np.concatenate([many((0.0115, 0.213, s * 0.040), (0.0135, 0.236, s * 0.030)), P]), 34)
                r = (0.0016,) + r
            P = f.settle(P)
            veins.append((P, L.spread(r, len(P))))
    f.push(lambda p, n: 0.0009 * L.fbm(p, 40, 3, 5) + 0.0004 * L.fbm(p, 120, 2, 6))
    skull = f.object('sangsue_crane', 'os_bec', 2900, lambda p: np.where(p[:, 1] < 0.29, 0.42, np.where(p[:, 1] > 0.80, 0.7, 1.0)))

    glow, light, bone, metal, feather, cords, claw, grip_ = (L.Kitbag() for _ in range(8))
    for P, r in veins:
        P = f.settle(P, 0.0011)
        ribbon(light, 'lueur_veine', P, r * 1.15, f.normal(P, 0.012))
    for s in (-1, 1):
        R.orb(glow, 'lueur_oeil', at(0.0110, 0.1875, s * 0.0250), 0.0140 * big, up=(-0.10, 0.16, s), rows=6, sides=12)
    for pts, radii in (([(-0.016, 0.160, 0), (-0.036, 0.196, 0), (-0.060, 0.250, 0.005), (-0.062, 0.318, -0.005), (-0.082, 0.400, 0.002)], (0.0020, 0.0080, 0.0125, 0.0080, 0.0005)),
                       ([(-0.020, 0.160, 0), (-0.044, 0.196, 0), (-0.073, 0.240, -0.005), (-0.084, 0.290, 0.004), (-0.103, 0.350, -0.002)], (0.0020, 0.0070, 0.0090, 0.0052, 0.0005)),
                       ([(-0.018, 0.172, 0), (-0.036, 0.214, 0), (-0.052, 0.262, -0.004), (-0.052, 0.306, 0.002), (-0.060, 0.352, 0)], (0.0020, 0.0070, 0.0085, 0.0046, 0.0005))):   # un feu follet dans la gorge
        L.tube(glow, 'lueur_flamme', many(*pts), fat(*radii), 6, n=9, unit=True, flat=0.7, up=(0, 0, 1.0))
    for q in (0.20, 0.50, 0.80):                                                                   # agrafes de bronze sur la fêlure
        i = int(q * (len(crack) - 1))
        d = L.unit(crack[min(i + 1, len(crack) - 1)] - crack[max(i - 1, 0)])
        n = f.normal(crack[i], 0.02)[0].astype(float)
        e = L.unit(np.cross(d, n))
        a, b = f.settle([crack[i] - e * 0.0130, crack[i] + e * 0.0130])
        L.tube(metal, 'metal_bronze', [a - n * 0.003, a + n * 0.0044, b + n * 0.0044, b - n * 0.003], 0.0026, 4)
    # plumes : la nuque et la gorge font la garde
    def quill(foot, deg, ln, wide, z=0.0, lean=0.0, droop=0.30, up=(0, 0.0, 1.0)):
        a = math.radians(deg)
        t = np.linspace(0, 1, 6)[:, None]
        d = L.unit((math.cos(a), math.sin(a), lean))
        P = np.array([foot[0], foot[1], z]) + d * ln * t + np.array([0, -droop * ln, 0]) * t ** 2.2
        RAVEN.plume(feather, 'plume', P, np.broadcast_to(np.asarray(up, float), (6, 3)), wide, closed=True, bend=0.05 * math.sin(deg))
    for k, (deg, ln) in enumerate(((50, 0.150), (32, 0.215), (14, 0.250), (-4, 0.225), (-23, 0.180), (-44, 0.125))):
        quill((0.030, 0.108 - 0.004 * k), deg, ln, 0.046, z=0.007 * (-1) ** k, lean=0.10 * (-1) ** k)
    for k, (deg, ln) in enumerate(((170, 0.130), (188, 0.170), (206, 0.155), (226, 0.112))):
        quill((-0.018, 0.100 - 0.004 * k), deg, ln, 0.040, z=0.007 * (-1) ** k, lean=0.10 * (-1) ** k)
    for s in (-1, 1):
        for k, (x, ln) in enumerate(((-0.52, 0.074), (0.0, 0.086), (0.56, 0.076))):
            P = np.array([x * 0.020, 0.104, s * 0.017]) + L.unit((x * 0.9, -0.36, s)) * ln * np.linspace(0, 1, 5)[:, None] + np.array([0, -0.022, 0]) * np.linspace(0, 1, 5)[:, None] ** 2
            RAVEN.plume(feather, 'plume', P, np.broadcast_to(L.unit((x * 0.3, 1.0, s * 0.36)), (5, 3)), 0.036, closed=True)
    around = [(math.cos(a), math.sin(a)) for a in np.arange(10) / 10 * math.tau]
    for y, r in ((0.071, 0.0232), (0.082, 0.0250), (0.0935, 0.0275)):                                # ligature du cou
        K.closed_tube(cords, 'corde', [(c * r + 0.002, y, s * r) for c, s in around], 0.0062, 4, (0, 1, 0), ref=K.CORD)
    # poignée : cuir entre deux vertèbres, puis la patte et sa fiole
    haft = [(0, -0.175, 0), (0, -0.06, 0), (0, 0.070, 0)]
    for y, r in ((0.056, 0.0215), (-0.150, 0.0205)):
        L.tube(bone, 'os_vertebre', [(0, y + d, 0) for d in (-0.014, -0.010, -0.003, 0.003, 0.010, 0.014)], [r * k for k in (0.78, 1.10, 0.86, 0.86, 1.10, 0.78)], 9, unit=True)
        for s in (-1, 1):
            L.tube(bone, 'os_vertebre', [(s * r * 0.7, y, 0), (s * r * 1.35, y - 0.003, 0), (s * r * 1.72, y - 0.011, 0)], [0.0072, 0.0056, 0.0026], 5, unit=True)
    W.grip(grip_, haft, ((-0.134, 0.040),), 0.0186, 'cuir_tresse')
    L.tube(claw, 'serre', [(0, -0.160, 0), (0, -0.180, 0), (0, -0.196, 0)], [0.0120, 0.0125, 0.0155], 8, unit=True)
    centre = np.array([0, -0.2345, 0])
    for k in range(4):
        o = np.array([math.cos(k * math.pi / 2 + 0.5), 0, math.sin(k * math.pi / 2 + 0.5)])
        pts = [np.array([0, -0.190, 0]) + o * 0.006, centre + o * 0.0265 + (0, 0.0225, 0), centre + o * 0.0355 + (0, 0.001, 0), centre + o * 0.0270 + (0, -0.0220, 0)]
        L.tube(claw, 'serre', pts, [0.0082, 0.0078, 0.0070, 0.0062], 6, n=7, ridge=0.10, unit=True)
        L.tube(claw, 'griffe', [pts[-1], centre + o * 0.0165 + (0, -0.0350, 0), centre + o * 0.0010 + (0, -0.0415, 0)], [0.0060, 0.0040, 0.0006], 5, n=4, unit=True)
    R.orb(glow, 'lueur_fiole', centre, 0.0285, rows=6, sides=10)

    glowing = [P[len(P) // 4:] if len(P) < 9 else P for P, _ in veins]                              # la lueur se perd près du tranchant

    def beak(t):
        c, h = M.ossuary(t, (134, 116, 88), (224, 212, 184), 4, crack=0.9)
        P = t.P @ HALF_TURN.astype(F)                                                              # retour au dessin
        x, y, z = P[:, 0] / big, 0.088 + (P[:, 1] - 0.088) / big, P[:, 2] / big                     # repère du crâne
        part, along, edge = across_beak(P)
        n = L.pmap(lambda p: L.fbm(p, 24, 4, 8), P)
        lines = np.stack([part * 26, along * 5, np.sign(z) * 3], 1).astype(F)
        fibre = L.gnoise(lines, 9) + 0.6 * L.gnoise(lines * np.array([2.7, 2.0, 1], F), 10)
        # la gaine de corne noire coiffe les deux becs, son bord est déchiqueté ; le tranchant affûté reste clair
        lower = (x < -0.050 - 0.16 * np.clip(y - 0.22, 0, 1)) & (y < 0.52)
        rag = 0.030 * n + 0.012 * fibre + 0.010 * L.pmap(lambda p: L.gnoise(p * 90, 21), P)
        front = y + rag - np.where(lower, 0.285, 0.262 + 0.9 * np.abs(part - 0.55) ** 2 * 0.12)
        horny = L.step(-0.0016, 0.0016, front)
        black = L.mix((20, 18, 21), (104, 92, 84), np.clip(0.30 + 0.46 * fibre + 0.55 * n, 0, 1))
        black = L.mix(black, (96, 66, 40), L.step(0.050, 0.004, front) * 0.55)
        ring = np.sin(along * 120 + 2.5 * n) * L.step(0.55, 0.0, along)
        black = black * (1 + 0.12 * ring)[:, None]
        c = L.mix(c, black, horny * 0.95)
        c = c * (1 - 0.45 * L.step(-0.010, -0.001, front) * (1 - horny))[:, None]                    # ombre au pied de la gaine
        honed = L.step(0.0165, 0.0135, edge + 0.0022 * n) * ~lower * horny
        scratch = L.gnoise(np.stack([part * 9, along * 420, np.sign(z)], 1).astype(F), 12)
        c = L.mix(c, L.mix((150, 144, 128), (236, 230, 210), np.clip(0.55 + 0.35 * scratch + 0.6 * n, 0, 1)), honed * 0.95)
        c = L.mix(c, (18, 16, 18), L.step(0.0045, 0.0, np.abs(edge - 0.0175)) * horny * 0.5)
        c = L.mix(c, (232, 222, 196), L.step(60, 260, t.C1) * horny * 0.35)
        # peinture de guerre du sorcier : trois traits partent de l'orbite, un losange au front
        u, v = y, x
        ink = C.line_mask(u, v, [[(0.166 - 0.012 * k, 0.034 + 0.002 * k), (0.146 - 0.010 * k, 0.056 + 0.004 * k), (0.136 - 0.008 * k, 0.078)] for k in range(3)], 0.0060) * (np.abs(z) > 0.004)
        ink = np.maximum(ink, L.step(0.0040, 0.0020, np.abs(np.abs(z) * 1.35 + np.abs(y - 0.222) * 0.8 - 0.0125)) * (x > 0.036))
        dry = L.step(-0.35, 0.10, L.pmap(lambda p: L.fbm(p, 70, 3, 10), P))
        c = L.mix(c, (132, 36, 24), ink * dry * 0.92)
        # suie et lueur de l'orbite, vert au bord des veines
        d = np.linalg.norm(np.stack([(x - 0.011) / 0.0215, (y - 0.187) / 0.0240, (np.abs(z) - 0.047) / 0.030], 1), axis=1)
        c = c * (1 - 0.66 * L.step(1.55, 0.95, d))[:, None]
        c = L.mix(c, (58, 170, 86), L.step(1.25, 0.72, d) * 0.45)
        near = R.near_lines(P, glowing, 0.02)
        c = c * (1 - 0.55 * L.step(0.0095, 0.0050, near))[:, None]
        c = L.mix(c, WISP[1], L.step(0.0120, 0.0030, near) * 0.42)
        throat = L.step(0.030, 0.010, np.hypot(np.abs(z), (x + 0.036) * 0.8)) * L.step(0.16, 0.20, y) * L.step(0.34, 0.27, y)
        c = L.mix(c, WISP[1], throat * L.step(0.9, 0.5, t.O) * 0.5)
        return c, h * (1 - 0.6 * horny) + horny * (0.0016 + 0.0004 * fibre)
    everything = [skull] + feather.objects('sangsue_plume', 70) + bone.objects('sangsue_os', 60) + metal.objects('sangsue_bronze', 50) + cords.objects('sangsue_corde', 60) + grip_.objects('sangsue_cuir', 60) + claw.objects('sangsue_patte', 60) + glow.objects('sangsue_lueur', 60) + light.objects('sangsue_veine', 60, fix=False)
    for ob in everything:
        L.place(ob, (0, 0, 0), matrix=HALF_TURN)
    return everything, {'os_bec': beak}


# --- Écu maudit -----------------------------------------------------------------------------------------

EYE, HUB, LIGHTS, BAND = np.array([0.0, 0.045]), 0.080, 12, 0.040      # la fenêtre : centre, moyeu, nombre de jours ; largeur du bord
SHOULDER = (0.388, 0.474)
HALF = np.concatenate([L.spline(np.array(((0.0, 0.522), (0.060, 0.478), (0.150, 0.446), (0.250, 0.442), (0.330, 0.454), SHOULDER)), 26),
                       L.spline(np.array((SHOULDER, (0.396, 0.300), (0.388, 0.120), (0.360, -0.060), (0.306, -0.220), (0.224, -0.360), (0.120, -0.470), (0.0, -0.545))), 44)[1:]])
SHIELD = np.concatenate([HALF, (HALF * (-1, 1))[::-1][1:-1]])           # le contour, depuis la pointe du haut
UPRIGHT = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])            # modelé debout, couché ici ; la rotation finale le redresse
STAINED = (0.545, 1.100, 0.800)                                         # l'image du vitrail : son haut, sa hauteur, sa largeur


def sag(x):
    """Le bouclier est bombé : son bord recule vers le porteur."""
    return -0.012 + 0.055 * (np.asarray(x) / 0.40) ** 2


def around(a, r):
    """Point de la fenêtre à l'angle a (0 en haut, vers +x) et à la distance r de son centre."""
    a, r = np.broadcast_arrays(np.asarray(a, float), np.asarray(r, float))
    return EYE + np.stack([np.sin(a) * r, np.cos(a) * r], -1)


def inset(depth):
    """Le contour, rentré de depth mètres."""
    t = L.unit(np.roll(SHIELD, -1, 0) - np.roll(SHIELD, 1, 0))
    return SHIELD - np.stack([-t[:, 1], t[:, 0]], 1) * depth


def polar(line):
    """Une ligne qui tourne une fois autour du centre, en (angles croissants, distances)."""
    d = np.asarray(line, float) - EYE
    a = np.mod(np.arctan2(d[:, 0], d[:, 1]), math.tau)
    order = np.argsort(a)
    return a[order], np.hypot(d[:, 0], d[:, 1])[order]


def tracery(steps=8):
    """Le réseau de pierre : (nervures droites, demi-arcs du pied à la clé, arcs en polaire, contour des jours)."""
    step, turn = math.tau / LIGHTS, np.linspace(0, 1.22, steps)
    reach = lambda a: np.interp(np.mod(a, math.tau), *polar(inset(BAND)), period=math.tau)
    low = [float(reach(np.linspace(k - 0.5, k + 0.5, 9) * step).min()) for k in range(LIGHTS)]
    ribs, arches, lights = [], [], []
    for k in range(LIGHTS):
        a0, a1, mid = (k - 0.5) * step, (k + 0.5) * step, k * step
        s0, s1 = 0.66 * min(low[k - 1], low[k]), 0.66 * min(low[k], low[(k + 1) % LIGHTS])
        top = 0.93 * min(float(reach(mid)), 1.12 * low[k])
        over, up = (1 - np.cos(turn)) / (1 - math.cos(1.22)), np.sin(turn) / math.sin(1.22)
        left, right = around(a0 + (mid - a0) * over, s0 + (top - s0) * up), around(a1 + (mid - a1) * over, s1 + (top - s1) * up)
        ribs.append(around(a0, np.linspace(HUB, float(reach(a0)) + 0.012, 3)))
        arches += [left, right]
        lights.append(np.concatenate([around(np.linspace(a1, a0, 3), HUB), left, right[::-1][1:]]))
    return ribs, arches, polar(np.concatenate([a[:-1] if i % 2 else a for i, a in enumerate(arches)])), lights


def broken_panes():
    """Contours des deux verres brisés, l'un presque vide, l'autre percé d'un coup ; il en reste des éclats."""
    lights, holes = tracery()[3], []
    for k, seed, whole, off in ((4, 3, 1.0, 0.012), (9, 8, 0.66, 0.030)):
        cut = random.Random(seed)
        pts = K.resample(plane(lights[k]), 15, True)[:, :2]
        c = pts.mean(0)
        c = c + L.unit(c - EYE) * off                                                              # le coup a porté vers la flamme
        holes.append(np.array([c + (p - c) * whole * (cut.uniform(0.78, 0.98) if i % 2 else cut.uniform(0.26, 0.60)) for i, p in enumerate(pts)]))
    return holes


def snapped(at, way, freq, deep, seed):
    """Volume à retirer pour une cassure : tout ce qui dépasse le plan passant par at, vers way, en facettes."""
    at, way = np.array(at, F), L.unit(way).astype(F)

    def fn(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        k = L.pmap(lambda q: L.cells(q, freq, seed)[2], p)
        n = L.pmap(lambda q: L.fbm(q, 45, 2, seed + 1), p)
        return ((at - p) @ way + deep * (k - 0.5) * 2 + 0.005 * n).reshape(X.shape).astype(F)
    return fn


def stained_glass(bag, holes):
    """La nappe de verre, des deux côtés ; holes : contours des trous."""
    ring = K.resample(plane(inset(0.020)), 46, True)[:, :2]
    grid = [(x, y) for x in np.arange(-0.30, 0.31, 0.10) for y in (-0.36, -0.20, -0.04, 0.12, 0.28)]
    inside = lambda p, poly, d: float(W.outline_distance(np.array([p[0]]), np.array([p[1]]), np.asarray(poly))[0]) < d
    grid = [p for p in grid if inside(p, ring, -0.05) and not any(inside(p, h, 0.03) for h in holes)]
    loops = [ring] + [np.asarray(h) for h in holes]
    pts, edges = [], []
    for way in loops:
        edges += [(len(pts) + i, len(pts) + (i + 1) % len(way)) for i in range(len(way))]
        pts += [tuple(p) for p in way]
    v, _, tris, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts + grid], edges, [], 0, 1e-6)
    v = np.array([tuple(p) for p in v])
    keep = []
    for t in tris:
        c = v[list(t)].mean(0)
        if inside(c, ring, 0) and not any(inside(c, h, 0) for h in holes):
            a, b, c = v[list(t)]
            keep.append(tuple(t) if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0 else tuple(t)[::-1])
    for face, dz in ((1, 0.0030), (-1, -0.0030)):
        faces = [t if face > 0 else t[::-1] for t in keep]
        bag.add('lueur_vitrail', np.column_stack([v, sag(v[:, 0]) + dz]), faces, [(STAINED[0] - v[i][1], v[i][0]) for t in faces for i in t])


def jewel(bag, gold, at, r, high, sides=16):
    """Le moyeu : un cabochon de verre et sa bague dorée. Il dépasse du bouclier ; quand le joueur y met son
    blason, le jeu retire les pièces détachées qui dépassent."""
    a = np.arange(sides) / sides * math.tau
    verts, faces = [(at[0], at[1], at[2] - high)], []
    for q in (0.38, 0.72, 1.0):
        verts += [(at[0] + math.sin(b) * r * q, at[1] + math.cos(b) * r * q, at[2] - high * math.sqrt(1 - q * q * 0.94)) for b in a]
    for k in range(sides):
        n = (k + 1) % sides
        faces.append((0, 1 + k, 1 + n))
        faces += [(1 + i * sides + k, 1 + (i + 1) * sides + k, 1 + (i + 1) * sides + n, 1 + i * sides + n) for i in (0, 1)]
    bag.add('lueur_vitrail', verts, faces, [(STAINED[0] - verts[i][1], verts[i][0]) for t in faces for i in t])
    prof = np.array([(r + 0.0200, 0.020), (r + 0.0190, 0.004), (r + 0.0110, -0.0160), (r + 0.0020, -0.0150), (r - 0.0060, 0.000)])
    rows = np.array([[(at[0] + math.sin(b) * q, at[1] + math.cos(b) * q, at[2] + z) for b in a] for q, z in prof])
    gold.grid('metal_dore', rows, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]), np.linspace(0, math.tau * r, sides + 1), closed=True)


def cursed_shield():
    """La fenêtre du tombeau pour bouclier : pierre ajourée, vitrail violet où brûlent douze cierges. Le Gisant
    ne l'a jamais lâché : sa main de pierre tient encore le bord."""
    print('écu', flush=True)
    s_ = 0.0040 * STEP
    f = L.Field(L.ticks(-0.445, 0.445, s_), L.ticks(-0.590, 0.665, s_), L.ticks(-0.062, 0.144, s_))
    flat = np.stack([a.ravel() for a in np.meshgrid(f.ax[0], f.ax[1], indexing='ij')] + [np.zeros(len(f.ax[0]) * len(f.ax[1]))], 1).astype(F)
    away = W.outline_distance(flat[:, 0], flat[:, 1], SHIELD).astype(F)
    zr = np.abs(f.ax[2][None, :] - sag(f.ax[0]).astype(F)[:, None])[:, None, :]
    band = (np.abs(away + BAND / 2) - BAND / 2).reshape(len(f.ax[0]), len(f.ax[1]), 1)
    f.d = np.maximum((band + np.maximum(zr - F(0.0125), 0) * F(0.55)) * F(0.88), zr - F(0.0225)).astype(F)
    rounds = {d: K.resample(plane(inset(d)), 220, True) for d in (0.0065, 0.0330)}
    for d, r, front, back in ((0.0065, 0.0080, 0.0210, 0.0190), (0.0330, 0.0062, 0.0205, 0.0)):       # deux boudins devant, un derrière
        P = np.concatenate([rounds[d], rounds[d][:1]])
        for z in ([-front] + ([back] if back else [])):
            f.path(np.column_stack([P[:, :2], sag(P[:, 0]) + z]), r, 0.004, 320)
    flowers = K.resample(plane(inset(0.0200)), 34, True)                                          # fleurettes dans la gorge
    for p in flowers:
        p = np.array([p[0], p[1], sag(p[0]) - 0.0225])
        f.ell(p, (0.0088, 0.0088, 0.0062), 0.002)
    # l'accolade du haut : crochets et fleuron
    crest = plane(HALF[:26])
    for s in (-1, 1):
        for q in (0.24, 0.45, 0.66, 0.85):
            i = int(q * 25)
            o = L.unit(np.array([-(crest[i + 1] - crest[i - 1])[1], (crest[i + 1] - crest[i - 1])[0], 0]))
            t = np.array([-o[1], o[0], 0])
            p = crest[i] + (0, 0, float(sag(crest[i][0])))
            f.path([v * np.array([s, 1, 1]) for v in (p - o * 0.004, p + o * 0.018 + t * 0.006, p + o * 0.029 + t * 0.020, p + o * 0.023 + t * 0.032, p + o * 0.014 + t * 0.026)], [0.0120, 0.0095, 0.0100, 0.0088, 0.0050], 0.005, 16, flat=((0, 0, 1), 0.80))
    top = np.array([0, 0.522, float(sag(0))])
    f.path([top - (0, 0.020, 0), top + (0, 0.032, 0)], [0.0170, 0.0090], 0.006, 6)
    f.ell(top + (0, 0.037, 0), (0.0165, 0.0062, 0.0165), 0.003)
    f.path([top + (0, 0.038, 0), top + (0, 0.092, 0)], [0.0088, 0.0030], 0.005, 6)
    for a in range(4):
        o = np.array([math.sin(a * math.pi / 2), 0, -math.cos(a * math.pi / 2)])
        f.path([top + (0, 0.044, 0), top + (0, 0.062, 0) + o * 0.018, top + (0, 0.060, 0) + o * 0.032, top + (0, 0.048, 0) + o * 0.033], [0.0072, 0.0082, 0.0068, 0.0036], 0.004, 10)
    # pinacles aux deux coins
    for s in (-1, 1):
        x, z = s * 0.394, float(sag(0.394))
        f.path([(s * 0.366, 0.392, z), (s * 0.384, 0.418, z), (x, 0.440, z)], [0.010, 0.017, 0.024], 0.010, 10)
        f.box((x, 0.500, z), (0.0195, 0.058, 0.0195), 0.003, 0.004)
        for y in (0.446, 0.558):
            f.box((x, y, z), (0.0250, 0.0068, 0.0250), 0.003, 0.002)
        for way in ((0, 0, -1), (0, 0, 1), (s, 0, 0)):
            p = np.array([x, 0.500, z]) + np.array(way) * 0.0215
            f.path([p - (0, 0.030, 0), p + (0, 0.020, 0), p + (0, 0.036, 0)], [0.0082, 0.0082, 0.0020], 0.002, 10, 'cut')
        f.shape(lambda X, Y, Z: (np.maximum(np.abs(X - F(x)), np.abs(Z - F(z))) - np.clip((F(0.655) - Y) * F(0.235), -1, 0.0215)) * F(0.95) + np.maximum(F(0.562) - Y, 0), (x - 0.05, 0.545, z - 0.05), (x + 0.05, 0.664, z + 0.05), 0.003)
        f.ell((x, 0.652, z), (0.0085, 0.0105, 0.0085), 0.003)
    f.path([(0, -0.520, sag(0)), (0, -0.556, sag(0)), (0, -0.574, sag(0))], [0.020, 0.0150, 0.0050], 0.008, 10)      # cul-de-lampe
    # la main du Gisant : doigts devant, paume et poignet derrière
    for k in range(4):
        y = 0.268 - 0.0285 * k
        reach = (0.342, 0.330, 0.334, 0.348)[k]
        way = np.array([(0.348, y, 0.0800), (0.386, y, 0.0805), (0.4085, y, 0.0600), (0.4095, y, 0.0270), (0.3935, y - 0.001, 0.0010), (0.366, y - 0.003, -0.0100), (reach, y - 0.006, -0.0115)])
        f.path(way, [0.0132, 0.0134, 0.0128, 0.0126, 0.0124, 0.0112, 0.0082], 0.0022, 34)
        for i, r in ((2, 0.0142), (4, 0.0136)):                                                      # articulations du gantelet
            f.ell(way[i] + (0.0010, 0, 0), (r, 0.0132, r), 0.002)
        for i in (1.55, 2.55, 3.55, 4.55, 5.45):
            p, q = way[int(i)] * (1 - i % 1) + way[int(i) + 1] * (i % 1), L.unit(way[int(i) + 1] - way[int(i)])
            o = p - (0.375, y, 0.035)
            o = L.unit(o - q * (o @ q))
            f.stroke(f.settle([p + 0.0125 * (o * math.cos(b) + np.array([0, math.sin(b), 0])) for b in np.linspace(-1.5, 1.5, 9)]), 0.0038, 0.0022, 0.0008, taper=0.2)
    f.ell((0.338, 0.226, 0.0960), (0.046, 0.062, 0.0225), 0.008)
    f.path([(0.326, 0.196, 0.0990), (0.300, 0.140, 0.1010), (0.280, 0.085, 0.1000)], [0.0300, 0.0290, 0.0350], 0.012, 14)
    f.path([(0.318, 0.246, 0.0980), (0.292, 0.276, 0.0880), (0.292, 0.302, 0.0720)], [0.0150, 0.0125, 0.0085], 0.004, 12)
    # ce que le temps a cassé : un pinacle, un éclat du bord, le poignet
    f.shape(snapped((-0.394, 0.549, float(sag(0.394))), (0.42, 0.90, -0.10), 34, 0.010, 3), (-0.44, 0.49, 0.0), (-0.34, 0.664, 0.10), 0.002, 'cut')
    f.shape(snapped((-0.318, -0.206, 0.0), (-0.82, -0.56, -0.06), 30, 0.012, 6), (-0.44, -0.33, -0.06), (-0.22, -0.06, 0.12), 0.002, 'cut')
    f.shape(snapped((0.290, 0.128, 0.100), (-0.36, -0.93, 0.10), 34, 0.014, 8), (0.20, 0.02, 0.068), (0.40, 0.17, 0.145), 0.002, 'cut')
    f.push(lambda p, n: 0.0011 * L.fbm(p, 32, 3, 3) - 0.0026 * L.step(0.26, 0.08, L.cells(p, 34, 6)[0]) * (L.cells(p, 34, 6)[2] > 0.72))
    cracks = []
    for start, way, ln, seed in (((-0.345, -0.050, 0.0), (0.12, 1.0, 0), 0.44, 5), ((-0.262, -0.262, -0.02), (0.66, -0.75, 0), 0.26, 9), ((0.372, 0.330, 0.0), (0.05, 1.0, 0), 0.13, 12),
                                 ((0.350, 0.150, 0.0), (-0.10, -1.0, 0), 0.40, 15), ((0.010, 0.530, -0.03), (1.0, -0.40, 0), 0.24, 18), ((0.350, 0.222, 0.125), (-0.5, -1.0, 0), 0.12, 21), ((-0.060, 0.470, -0.03), (-1.0, -0.10, 0), 0.22, 24)):
        cracks += R.fracture(f, start, way, ln, seed, 0.020, 0.6, 0.14)
    for line in cracks:
        f.stroke(line, 0.0062, 0.0046, 0.0006, taper=0.55)
    stone = f.object('ecu_pierre', 'roche_gisant', 3000, lambda p: np.where((p[:, 0] > 0.31) & (np.abs(p[:, 1] - 0.22) < 0.07), 0.70, np.where(p[:, 1] > 0.53, 0.8, 1.0)))

    glass, glow, gold, studs, pad, back, web = (L.Kitbag() for _ in range(7))
    deep = lambda line: np.column_stack([line, sag(line[:, 0])])
    ribs, arches, _, _ = tracery(5)
    for line, wide in [(line, 0.0088) for line in ribs] + [(line, 0.0078) for line in arches]:      # nervures à arête vive, devant et derrière
        L.tube(web, 'roche_reseau', deep(line), 0.0195, 6, up=(0, 0, -1.0), flat=wide / 0.0195)
    for line in arches:                                                                            # redents : une pointe par demi-arc
        axis, way = L.unit(line[4] - EYE), L.unit(line[3] - line[1])[::-1] * (-1, 1)
        way = way * np.sign(way @ (axis * ((line[2] - EYE) @ axis) - (line[2] - EYE)))               # vers le milieu du jour
        L.tube(web, 'roche_reseau', deep(np.array([line[2], line[2] + way * 0.030])), [0.0150, 0.0010], 4, up=(0, 0, -1.0), flat=0.75, caps=False)
    stained_glass(glass, broken_panes())
    jewel(glass, gold, (EYE[0], EYE[1], -0.0445), 0.0660, 0.0270)
    R.veins(glow, 'lueur_felure', f, cracks, 0.0026)
    # derrière : un coussin de cuir clouté et deux énarmes
    u, v = np.meshgrid(np.linspace(-1, 1, 6), np.linspace(-1, 1, 7), indexing='ij')
    X = u * 0.112 * np.sqrt(1 - 0.18 * v * v)
    Y = 0.036 + v * 0.156 * np.sqrt(1 - 0.18 * u * u)
    puff = np.clip((1 - u ** 4) * (1 - v ** 4), 0, 1) ** 0.6
    pad.nappe('cuir_coussin', np.stack([X, Y, sag(X) + 0.0165 + 0.0230 * puff], -1), X + 0.12, Y[3] - 0.036)
    for s in (-1, 1):
        L.tube(back, 'cuir_enarme', [(s * 0.074, -0.082, 0.024), (s * 0.077, -0.050, 0.052), (s * 0.078, 0.036, 0.066), (s * 0.077, 0.122, 0.052), (s * 0.074, 0.154, 0.024)], 0.0095, 5, n=8, flat=2.0, up=(1.0, 0, 0))
        for y in (-0.076, 0.148):
            K.dome(studs, 'metal_dore', (s * 0.074, y, 0.0330), (0, 0, 1.0), 0.0095, 0.6, 6, 1)
    everything = [stone] + web.objects('ecu_reseau', 40) + glass.objects('ecu_vitrail', 60, fix=False) + glow.objects('ecu_felure', 60) + gold.objects('ecu_bague', 40, fix=False) + studs.objects('ecu_clou', 40) + pad.objects('ecu_coussin', 60, fix=False) + back.objects('ecu_enarme', 60)
    for ob in everything:
        L.place(ob, (0, 0, 0), matrix=UPRIGHT)
    lines = [line @ UPRIGHT.T for line in cracks]
    ring_, blooms = plane(np.concatenate([SHIELD, SHIELD[:1]]))[::2], np.column_stack([flowers[:, :2], sag(flowers[:, 0]) - 0.0225])

    def tomb(t):
        c, h = TOMB.stone(t, 4, soot=0.45, moss=0.03, tone=1.14)
        P = t.P @ UPRIGHT.astype(F)                                                                # retour debout
        y, z = P[:, 1], P[:, 2] - sag(P[:, 0]).astype(F)
        edge = L.pmap(lambda p: L.seg_dist(np.stack([p[:, 0], p[:, 1], p[:, 2] * 0], 1), ring_)[0], P)
        # le bord garde sa peinture : azur dans la gorge, or sur les boudins et les fleurettes
        front = L.step(-0.004, -0.010, z) * (y < 0.545)
        bloom = np.full(len(P), 9.0, F)
        for p in blooms:
            m = np.nonzero(np.all(np.abs(P - p.astype(F)) < 0.02, 1))[0]
            if len(m):
                bloom[m] = np.minimum(bloom[m], np.linalg.norm(P[m] - p.astype(F), axis=1))
        gorge = L.step(0.0125, 0.0145, edge) * L.step(0.0290, 0.0265, edge) * front
        c = L.mix(c, (38, 58, 118), gorge * TOMB.flakes(t, 41, 0.72) * 0.86)
        gilt = np.maximum(L.step(0.0100, 0.0085, bloom) * TOMB.flakes(t, 45, 0.9), L.step(0.0070, 0.0050, np.abs(edge - 0.0330)) * TOMB.flakes(t, 46, 0.40) * L.step(-0.010, -0.018, z)) * front
        c = L.mix(c, (206, 158, 66), gilt * 0.88)
        spill = L.step(0.0150, 0.0040, np.abs(z)) * L.step(0.034, 0.040, edge) * (y < 0.52)           # la lumière du vitrail
        c = L.mix(c, (132, 74, 204), spill * 0.6)
        return TOMB.lit(t, c, h, lines, 0.016)

    def ribbed(t):
        """Nervures : la même pierre, violette du côté du verre."""
        c, h = TOMB.stone(t, 6, soot=0.35, moss=0.0, lichen=0.4, tone=1.18)
        P = t.P @ UPRIGHT.astype(F)
        return L.mix(c, (132, 74, 204), L.step(0.0130, 0.0040, np.abs(P[:, 2] - sag(P[:, 0]).astype(F))) * 0.66), h
    return everything, {'roche_gisant': tomb, 'roche_reseau': ribbed}


def stained(t):
    """Le vitrail : un cierge allumé par jour, sa flamme vers le bord, dans un halo de rubis, sur fond violet et
    indigo ; écoinçons de cobalt ; au moyeu, une croix d'ambre. Une lueur ajoute sa couleur au jour : les verres
    sont peints sombres, pour ne pas virer au rose."""
    x, y = t.V, STAINED[0] - t.S
    d = np.stack([x - F(EYE[0]), y - F(EYE[1])], 1)
    r, a = np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 0], d[:, 1])
    arcs = tracery()[2]
    top = np.interp(np.mod(a, math.tau), *arcs, period=math.tau).astype(F)
    step = math.tau / LIGHTS
    k = np.round(a / step)
    tall = np.interp(np.mod(k * step, math.tau), *arcs, period=math.tau).astype(F) - F(HUB)          # hauteur du jour
    side, up = r * np.sin(a - k * step), r * np.cos(a - k * step) - F(HUB)                            # repère du cierge, le pied au moyeu
    P = np.stack([x, y, x * 0], 1).astype(F)
    violet, indigo, cobalt, plum, rose, ruby, amber = (66, 16, 124), (20, 40, 118), (10, 17, 70), (30, 8, 66), (86, 14, 84), (126, 16, 34), (214, 106, 18)
    far = np.full(len(t), 9.0, F)                                                                    # distance au plomb le plus proche

    def pane(c, where, colour, edge):
        np.minimum(far, np.where(where, np.abs(edge), 9.0), out=far)
        return L.mix(c, colour, where.astype(F))
    d1, d2, ident = L.cells(P, 15, 5)
    c = np.tile(np.array(cobalt, F), (len(t), 1))                                                    # écoinçons
    c = L.mix(L.mix(c, indigo, L.step(0.60, 0.65, ident) * 0.9), plum, L.step(0.25, 0.20, ident) * 0.9)
    np.minimum(far, (d2 - d1) * 0.028, out=far)
    light = (r < top) & (r > HUB)
    far = np.where(light, 9.0, far).astype(F)
    foot, wick = 0.27 * tall, 0.50 * tall                                                            # le cierge, puis sa flamme
    v = (up - wick) / (0.36 * tall)                                                                   # 0 au pied de la flamme, 1 à la pointe
    lean = 0.0035 * np.sin(np.clip(v, 0, 1) * 4 + k * 2.1)
    body = 0.0195 * np.sqrt(np.clip(v * 3.6, 0, 1)) * np.clip(1.0 - np.clip((v - 0.24) / 0.76, 0, 1) ** 1.25, 0, 1)
    tear = np.where((v > 0) & (v < 1), np.abs(side - lean) - body, 0.02)
    halo = np.hypot(side, (up - wick - 0.11 * tall) * 0.86)
    odd = np.mod(k, 2) > 0.5
    rays = np.abs(np.mod(np.arctan2(side, up - wick - 0.11 * tall) / (math.tau / 9) + 0.5, 1) - 0.5) * halo * 0.70
    c = pane(c, light, plum, np.where(halo > 0.057, rays, 9.0))
    c = L.mix(c, np.where(odd[:, None], np.array(indigo, F), np.array(violet, F)), light * 1.0)
    c = pane(c, light & (halo < 0.057), rose, halo - 0.057)
    c = pane(c, light & (halo < 0.036), ruby, halo - 0.036)
    c = L.mix(c, (206, 74, 22), light * L.step(0.036, 0.016, halo) * 0.55)
    wax = light & (np.abs(side) < 0.0118) & (up > foot) & (up < wick)
    c = pane(c, wax, (134, 112, 78), np.minimum(0.0118 - np.abs(side), np.minimum(up - foot, wick - up)))
    c = L.mix(c, (196, 150, 84), wax * L.step(0.040, 0.004, wick - up) * 0.7)
    c = L.mix(c, (84, 66, 52), wax * L.step(0.004, 0.009, side) * 0.55)
    cup = light & (np.abs(side) < 0.0060 + 0.60 * np.clip(up - foot + 0.020, 0, 0.020)) & (up <= foot) & (up > foot - 0.030)
    c = pane(c, cup, (168, 104, 24), np.where(up > foot - 0.020, foot - up, 9.0))
    c = pane(c, light & (tear < 0), amber, tear)
    c = L.mix(c, (255, 222, 132), light * L.step(-0.0015, -0.0090, tear) * L.step(0.85, 0.15, v) * 0.95)
    c = L.mix(c, (60, 20, 18), light * L.step(0.0022, 0.0010, np.abs(side)) * L.step(-0.02, 0.0, v) * L.step(0.16, 0.12, v))   # la mèche
    hub = r < HUB
    far = np.where(hub, 9.0, far).astype(F)
    c = pane(c, hub, plum, np.where(r > 0.050, np.abs(np.mod(a * 16 / math.tau, 1) - 0.5) * r * 0.39, 9.0))
    c = pane(c, r < 0.050, ruby, r - 0.050)
    cross = R.cross_pattee(d[:, 0], d[:, 1], 0.043)
    c = pane(c, cross < 0, amber, cross)
    c = L.mix(c, (255, 214, 130), L.step(-0.002, -0.010, cross) * 0.55)
    # chaque verre : plus clair au milieu, bulles, stries ; plombs noirs et suie
    n = L.fbm(P, 16, 3, 3)
    c = c * (0.62 + 0.60 * L.step(0.001, 0.013, far) + 0.34 * n)[:, None]
    seeds, _, w = L.cells(P, 130, 9)
    c = c * (1 + 0.45 * L.step(0.22, 0.05, seeds) * (w > 0.72))[:, None]
    c = L.mix(c, (5, 3, 8), L.step(0.0034, 0.0020, far) * 0.96)
    c = c * (1 - 0.34 * L.step(0.05, 0.50, L.fbm(P, 8, 3, 8)))[:, None]
    # fêlures du verre, en étoile autour des trous
    g, near = random.Random(5), np.full(len(t), 9.0, F)
    for hole in broken_panes():
        c0 = hole.mean(0)
        for p in hole[1::4]:
            way, line = L.unit(p - c0), [p]
            for _ in range(g.randint(2, 4)):
                way = L.unit(way + np.array([-way[1], way[0]]) * g.uniform(-0.7, 0.7))
                line.append(line[-1] + way * g.uniform(0.020, 0.050))
            near = np.minimum(near, L.seg_dist(P, plane(line))[0])
    near[hub] = 9.0
    c = L.mix(c * (1 - 0.6 * L.step(0.0034, 0.0014, near))[:, None], (190, 140, 236), L.step(0.0013, 0.0006, near) * 0.9)
    return c, np.zeros(len(t), F)


def rimed(t, c, amount=0.5, seed=3, tone=1.0):
    """Givre posé sur le dessus et dans les creux d'une matière."""
    n = L.pmap(lambda p: L.fbm(p, 42, 4, seed), t.P)
    grain = L.pmap(lambda p: L.gnoise(p * 420, seed + 1), t.P)
    return L.mix(c, np.array(FROST, F) * tone, np.clip(L.step(0.42 - 0.5 * amount, 0.62 - 0.4 * amount, n + 0.22 * t.U + 0.10 * grain), 0, 1) * 0.86)


def harpoon_iron(t):
    c, h = M.iron(t, (40, 43, 49), (112, 117, 123), rust=(98, 56, 34), amount=0.40, seed=9)
    y = t.P[:, 1]
    honed = np.interp(y, [p[0] for p in POINT], [p[1] for p in POINT]) - np.abs(t.P[:, 0]) + 0.0009 * L.pmap(lambda p: L.gnoise(p * 60, 4), t.P)
    c = L.mix(c, (158, 166, 174), L.step(0.0058, 0.0040, honed) * (y > 1.232) * 0.9)                 # le fil, passé à la pierre
    return rimed(t, c, 0.34, tone=0.74), h                                                         # le jeu éclaircit les métaux


def lashed(t):
    """Manche ligaturé : une corde fine enroulée serré, raidie par le gel."""
    w = np.mod(t.S / 0.0105 + t.V / (math.tau * 0.0196), 1)
    ridge = np.sqrt(np.clip(1 - (2 * w - 1) ** 2, 0, 1))
    twist = np.sqrt(np.clip(1 - (2 * np.mod(t.V / 0.0088 + 0.9 * w, 1) - 1) ** 2, 0, 1))
    n = L.pmap(lambda p: L.fbm(p, 30, 3, 4), t.P)
    c = L.mix((38, 33, 31), (160, 144, 116), np.clip(0.08 + 0.62 * ridge * (0.50 + 0.50 * twist) + 0.35 * n, 0, 1))
    return rimed(t, c, 0.20, 8), 0.0022 * ridge + 0.0006 * twist


def gilded(t):
    """Dorure usée ; la bague est gravée de godrons."""
    q = np.abs(np.mod(t.V / (math.tau * 0.0660) * 40, 1) - 0.5) * 2
    return C.brass(t, (78, 50, 20), (196, 148, 68), 7, green=0.18, engrave=L.step(0.30, 0.06, q) * 0.75)


def quilt(t):
    """Coussin de cuir : losanges piqués, un clou doré à chaque croisée, bord cousu."""
    c, h = M.leather(t, (40, 24, 30), (98, 62, 66), seed=14)
    u, v = (t.S + t.V) / 0.052, (t.S - t.V) / 0.052
    line = np.minimum(np.abs(np.mod(u, 1) - 0.5), np.abs(np.mod(v, 1) - 0.5)) * 0.052 * 0.707
    c = c * (1 - 0.55 * L.step(0.0036, 0.0008, line))[:, None]
    knot = np.hypot(np.mod(u, 1) - 0.5, np.mod(v, 1) - 0.5) * 0.052 * 0.707
    c = L.mix(c, (28, 16, 14), L.step(0.0078, 0.0058, knot) * 0.7)
    c = L.mix(c, L.mix((132, 92, 36), (240, 204, 122), L.step(0.005, 0.0, knot)), L.step(0.0058, 0.0046, knot))
    return c, h - 0.0030 * L.step(0.0100, 0.0010, line) + 0.0016 * L.step(0.0062, 0.0030, knot)


# --- Lame de givre --------------------------------------------------------------------------------------

COLD = ((5, 15, 27), (12, 44, 70), (40, 102, 130), (170, 210, 224))     # la glace, peinte sombre : la lueur s'ajoute au jour
FROST = KING.FROST
# Cristaux de la lame : pied (x, y, z), angle avec la hampe (degrés, vers +x), longueur, demi-largeur, demi-épaisseur.
ICE_BLADE = (((0.000, 0.082, 0.000), 0.0, 1.090, 0.0560, 0.0235),
             ((-0.018, 0.100, 0.004), -28, 0.200, 0.0260, 0.0150), ((-0.020, 0.170, -0.003), -15, 0.440, 0.0410, 0.0190),
             ((-0.024, 0.470, 0.005), -18, 0.230, 0.0235, 0.0140), ((-0.022, 0.520, -0.002), -9, 0.455, 0.0340, 0.0170), ((-0.028, 0.850, 0.003), -12, 0.195, 0.0190, 0.0120),
             ((0.018, 0.105, -0.003), 20, 0.330, 0.0350, 0.0175), ((0.024, 0.330, 0.005), 27, 0.155, 0.0195, 0.0130),
             ((0.020, 0.330, -0.002), 11, 0.480, 0.0400, 0.0185), ((0.028, 0.700, 0.004), 16, 0.175, 0.0190, 0.0125), ((0.024, 0.670, -0.003), 7, 0.385, 0.0275, 0.0150),
             ((0.016, 0.150, -0.014), 3, 0.420, 0.0170, 0.0112), ((-0.015, 0.430, -0.013), -2, 0.340, 0.0145, 0.0104),
             ((-0.015, 0.170, 0.014), -3, 0.390, 0.0170, 0.0112), ((0.014, 0.520, 0.013), 2, 0.330, 0.0145, 0.0104))
# La hampe prise dans la glace : (hauteur, demi-largeur) ; plus large, c'est une ligature, et la douille tout en haut.
HARPOON = ((0.10, 0.0125), (0.245, 0.0122), (0.252, 0.0172), (0.318, 0.0172), (0.325, 0.0120), (0.565, 0.0116), (0.572, 0.0164), (0.630, 0.0164), (0.637, 0.0114), (0.875, 0.0110), (0.882, 0.0190), (0.990, 0.0178), (1.170, 0.0135))
LASHING = 0.0150
POINT = ((1.196, 0.0140, 0.0118), (1.240, 0.0450, 0.0112), (1.284, 0.0335, 0.0096), (1.396, 0.0012, 0.0010))      # le fer : hauteur, demi-largeur, demi-épaisseur


def prism(bag, mat, foot, deg, ln, half, thick, g, number):
    """Cristal aplati à six pans, un tranchant de chaque côté, la pointe décentrée. S : mètres depuis le pied ;
    V : numéro du pan et place en travers. Rend ses arêtes, pour les peindre."""
    a, turn = math.radians(deg), g.uniform(-0.16, 0.16) * (number > 0)
    d = np.array([math.sin(a), math.cos(a), 0.0])
    side, out = np.array([math.cos(a), -math.sin(a), 0.0]), np.array([0, 0, 1.0])
    side, out = side * math.cos(turn) + out * math.sin(turn), out * math.cos(turn) - side * math.sin(turn)
    shape = np.array([(1.0, 0.0), (g.uniform(0.34, 0.56), 1.0), (-g.uniform(0.34, 0.56), 1.0), (-1.0, 0.0), (-g.uniform(0.34, 0.56), -1.0), (g.uniform(0.34, 0.56), -1.0)])
    neck = 1 - (2.0 if number else 2.6) * half / ln
    rows = []
    for s, q, jag in ((0.0, 0.80, 0.0), (0.14, 1.0, 0.0), (neck, 0.93, 0.55)):
        rows.append(np.asarray(foot) + (shape[:, :1] * half * side + shape[:, 1:] * thick * out) * q + d * (ln * s + half * jag * np.array([g.uniform(-1, 1) for _ in range(6)]))[:, None])
    tip = np.asarray(foot) + d * ln + side * half * g.uniform(-0.25, 0.25) * (number > 0)
    verts = np.concatenate(rows + [tip[None]])
    faces, uvs = [], []
    along = lambda i: float((verts[i] - np.asarray(foot)) @ d)
    for k in range(6):
        n = (k + 1) % 6
        for i in (0, 1):
            faces.append((i * 6 + k, i * 6 + n, i * 6 + 6 + n, i * 6 + 6 + k))
            uvs += [(along(j), number * 6 + k + f) for j, f in zip(faces[-1], (0.001, 0.999, 0.999, 0.001))]
        faces.append((12 + k, 12 + n, 18))
        uvs += [(along(j), number * 6 + k + f) for j, f in zip(faces[-1], (0.001, 0.999, 0.5))]
    bag.add(mat, verts, faces, uvs, np.array([along(i) / ln for i in range(19)]))
    return [np.array([rows[0][k], rows[1][k], rows[2][k], tip]) for k in range(6)] + [np.concatenate([rows[2], rows[2][:1]])]


def broken_horn(bag, mat, points, radii, sides=9, seed=1):
    """Corne cassée net, la moelle à nu ; la tuile porte la moelle après 0,72."""
    g = random.Random(seed)
    P, a = L.spline(np.array(points, float), 7), np.arange(sides) / sides * math.tau
    r = L.spread(radii, 7)
    d, n, b = L.frames(P, (0, 0, 1.0))
    jag = r[-1] * (0.75 * np.cos(a + 0.7) + np.array([g.uniform(-0.45, 0.45) for _ in a]))
    ring = lambda k, q, off: P[k] + r[k] * q * (np.cos(a)[:, None] * n[k] + np.sin(a)[:, None] * b[k]) + d[k] * np.broadcast_to(off, a.shape)[:, None]
    rows = [ring(k, 1.0, 0.0) for k in range(6)] + [ring(6, 1.0, jag), ring(6, 0.70, jag * 0.7 - 0.1 * r[-1]), ring(6, 0.36, jag * 0.3 - 0.5 * r[-1]), ring(6, 0.03, -0.7 * r[-1])]
    bag.grid(mat, np.array(rows), np.concatenate([np.linspace(0, 0.62, 6), (0.71, 0.80, 0.90, 0.99)]), np.linspace(0, 1, sides + 1), closed=True)


def frost_blade():
    """Un des harpons brisés dans le dos du Vieux Roi : la glace a poussé autour du fer pendant mille hivers.
    On voit encore la hampe et ses ligatures au travers. Deux cornes font la garde, un croc le pommeau."""
    print('givre', flush=True)
    g = random.Random(31)
    ice, gems, iron, head, horn, cords, haft, tooth = (L.Kitbag() for _ in range(8))
    edges = []
    for number, (foot, deg, ln, half, thick) in enumerate(ICE_BLADE):
        edges += prism(ice, 'lueur_glace', foot, deg, ln, half, thick, g, number)
    # le fer : une pointe à deux barbes, sortie de la glace
    L.tube(iron, 'metal_harpon', [(0, 1.020, 0), (0, 1.130, 0), (0, 1.226, 0)], [0.0145, 0.0130, 0.0122], 6)
    P = np.array([[(x, y, 0), (0, y, z), (-x, y, 0), (0, y, -z)] for y, x, z in POINT])
    head.grid('metal_harpon', P, P[:, 0, 1], np.linspace(0, 0.10, 5), closed=True)
    for s, ln in ((-1, 1.0), (1, 0.70)):
        way = np.array([(0.012, 1.226, 0), (0.054, 1.208, 0), (0.080, 1.160, 0), (0.090, 1.096, 0)]) * (s, 1, 1)
        n = max(int(9 * ln), 3)
        L.tube(iron, 'metal_harpon', L.spline(way, 9)[:n], np.linspace(0.0160, 0.0018, 9)[:n], 5, up=(s, 0.2, 0.0), flat=0.60)
    # la douille, les cornes, les cristaux repoussés
    L.tube(iron, 'metal_harpon', [(0, 0.024, 0), (0, 0.030, 0), (0, 0.040, 0), (0, 0.092, 0), (0, 0.100, 0), (0, 0.108, 0)], [0.0250, 0.0305, 0.0275, 0.0300, 0.0335, 0.0300], 10)
    for q in (0.6, 2.6, 4.6):
        K.dome(iron, 'metal_harpon', (math.cos(q) * 0.0285, 0.066, math.sin(q) * 0.0285), (math.cos(q), 0, math.sin(q)), 0.0070, 0.6, 5, 1)
    L.tube(horn, 'corne', [(0.010, 0.062, 0), (0.070, 0.040, 0), (0.132, 0.052, 0), (0.180, 0.104, 0), (0.202, 0.182, 0)], [0.0245, 0.0235, 0.0190, 0.0118, 0.0010], 8, n=11, unit=True, up=(0, 0, 1.0))
    broken_horn(horn, 'corne_brisee', [(-0.010, 0.062, 0), (-0.064, 0.042, 0), (-0.112, 0.046, 0)], [0.0245, 0.0238, 0.0208], seed=4)
    for way, ln in (((-0.92, 0.42, 0.10), 0.118), ((-0.55, 0.84, -0.20), 0.082), ((-0.98, -0.10, -0.30), 0.074), ((-0.72, 0.36, 0.75), 0.062), ((-0.60, -0.62, 0.35), 0.046)):
        E.crystal(gems, 'lueur_cristal', np.array([-0.106, 0.046, 0]), way, ln, ln * 0.155, g)
    for x, z, way, ln in ((0.026, -0.020, (0.42, 0.90, -0.42), 0.105), (-0.030, -0.018, (-0.50, 0.86, -0.36), 0.090), (0.004, -0.028, (0.05, 0.86, -0.62), 0.078), (0.028, 0.020, (0.46, 0.86, 0.40), 0.092), (-0.026, 0.021, (-0.40, 0.90, 0.40), 0.106), (0.0, 0.028, (-0.08, 0.88, 0.60), 0.074)):
        E.crystal(gems, 'lueur_cristal', (x, 0.086, z), way, ln, ln * 0.170, g)
    # poignée : la hampe sous sa ligature ; pommeau : un croc du roi, l'anneau et un reste de ligne gelée
    # (son talon reste à 33 cm de la main au plus : au bout de ses coups, il bute sinon contre le ventre)
    W.grip(haft, [(0, -0.178, 0), (0, -0.07, 0), (0, 0.030, 0)], ((-0.166, 0.026),), 0.0196, 'corde_manche')
    for y in (0.013, -0.152):
        K.closed_tube(cords, 'corde', [(math.cos(q) * 0.0220, y, math.sin(q) * 0.0220) for q in np.arange(9) / 9 * math.tau], 0.0066, 4, (0, 1, 0), ref=K.CORD)
    L.tube(iron, 'metal_harpon', [(0, -0.159, 0), (0, -0.168, 0), (0, -0.192, 0), (0, -0.202, 0)], [0.0215, 0.0262, 0.0250, 0.0205], 9)
    L.tube(tooth, 'os_croc', [(0, -0.192, 0), (-0.005, -0.226, 0), (0.001, -0.262, 0), (0.019, -0.296, 0)], [0.0190, 0.0182, 0.0122, 0.0008], 8, n=8, unit=True)
    K.closed_tube(iron, 'metal_harpon', [(0.0275 + 0.0125 * math.cos(q) + 0.008, -0.182 + 0.0140 * math.sin(q), 0) for q in np.arange(8) / 8 * math.tau], 0.0034, 4, (0, 0, 1.0))
    L.tube(cords, 'corde', [(0.044, -0.192, 0), (0.055, -0.218, 0.004), (0.049, -0.252, -0.003), (0.058, -0.282, 0.002)], [0.0062, 0.0060, 0.0062, 0.0074], 5, n=8, ref=K.CORD)
    for x, y, ln in ((0.056, -0.218, 0.050), (0.050, -0.248, 0.040), (0.0585, -0.278, 0.052)):
        E.crystal(gems, 'lueur_cristal', (x, y, 0), (0.05, -1.0, 0.03), ln, 0.0058, g, 5)

    def frozen(t):
        """Glace : un ton par pan, arêtes blanches, voiles et bulles, et le harpon noir au travers, décalé d'un
        pan à l'autre comme dans l'eau."""
        P, N = t.P, t.N
        x, y = P[:, 0], P[:, 1]
        facet = np.floor(t.V)
        tone = np.mod(np.sin(facet * 12.9898 + 4.1) * 43758.5453, 1).astype(F)
        n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.35, 1], F), 17, 4, 5), P)
        d = R.near_lines(P, edges, 0.030)
        k = 0.13 + 0.27 * tone + 0.20 * n + 0.13 * L.step(0.55, 1.0, t.G) + 0.10 * L.step(0.42, 0.08, y)
        veil = L.pmap(lambda p: L.ridges(p + 0.05 * L.fbm(p, 6, 2, 9)[:, None], np.array([9, 5, 26], F), 1, 11), P)
        k = k + 0.26 * L.step(0.93, 0.985, veil) + 0.10 * L.step(0.70, 0.93, veil)
        d1, d2, plan = L.pmap(lambda p: L.cells(p * np.array([1, 0.30, 1], F) + 0.2 * facet.max(), 24, 17), P + (facet * F(0.37))[:, None])      # d'autres cristaux, dedans
        k = k + 0.20 * (plan - 0.5) + 0.16 * L.step(0.07, 0.01, d2 - d1)
        # le harpon pris dedans : hampe de bois, ligatures de corde, douille de fer
        flat = L.step(0.45, 0.75, np.abs(N[:, 2]))
        inside = np.interp(y, *zip(*HARPOON)).astype(F) * ((y > 0.09) & (y < 1.17))
        seen = np.abs(x - 0.055 * N[:, 0] + 0.0014 * n)
        dark = L.step(inside + 0.0022, inside - 0.0012, seen) * flat * (inside > 0)
        c = G.heat(np.clip(k, 0.03, 0.94), COLD)
        c = L.mix(c, c * 0.50, L.step(inside + 0.018, inside, seen) * flat * (inside > 0) * 0.85)
        grain = L.pmap(lambda p: L.gnoise(p * np.array([260, 9, 60], F), 15), P)
        turn = np.sqrt(np.clip(1 - (2 * np.mod(y / 0.0112 + 6.0 * x, 1) - 1) ** 2, 0, 1))
        wood = L.mix((22, 14, 12), (74, 48, 32), np.clip(0.45 + 0.8 * grain + 0.5 * n, 0, 1))
        wood = np.where(((inside > LASHING) & (y < 0.80))[:, None], L.mix((26, 20, 16), (112, 92, 62), turn), wood)
        wood = np.where((y > 0.878)[:, None], L.mix((14, 18, 24), (58, 64, 72), np.clip(0.5 + 0.9 * n + 0.3 * grain, 0, 1)), wood)
        wood = wood * (0.45 + 0.75 * np.sqrt(np.clip(1 - (seen / np.maximum(inside, 1e-4)) ** 2, 0, 1)))[:, None]      # la hampe est ronde
        c = L.mix(c, wood, dark * (0.90 - 0.42 * np.abs(N[:, 0])))
        # bulles, arêtes et givre
        b, _, w = L.pmap(lambda p: L.cells(p * np.array([1, 0.72, 1], F), 105, 7), P)
        c = L.mix(c, COLD[3], L.step(0.20, 0.10, b) * (w > 0.82) * 0.65)
        c = L.mix(c, COLD[2], L.step(0.30, 0.24, b) * L.step(0.16, 0.22, b) * (w > 0.82) * 0.6)
        rime = L.pmap(lambda p: L.fbm(p, 60, 3, 13), P)
        c = L.mix(c, (84, 134, 158), L.step(0.010, 0.0005, d + 0.005 * rime) * 0.42)
        c = L.mix(c, (168, 208, 222), L.step(0.0021, 0.0007, d + 0.0006 * rime) * 0.95)
        c = L.mix(c, (112, 152, 172), L.step(0.200, 0.100, y + 0.09 * rime + 0.05 * n) * 0.60)
        return c, 0.0006 * rime
    return (ice.objects('givre_lame', 8) + gems.objects('givre_cristal', 8) + iron.objects('givre_fer', 40) + head.objects('givre_pointe', 12) + horn.objects('givre_corne', 60) + cords.objects('givre_corde', 60)
            + haft.objects('givre_manche', 60) + tooth.objects('givre_croc', 60)), {'lueur_glace': frozen}


# --- Peinture -------------------------------------------------------------------------------------------

def flame(u, v):
    """Feu follet : presque blanc au pied et au milieu, vert sombre à la pointe."""
    u, v = np.asarray(u, F), np.asarray(v, F)
    n = L.fbm(np.stack([u * 5, v * 6, u * 0], 1).astype(F), 1.0, 3, 5)
    c = L.mix(WISP[2], WISP[1], L.step(0.10, 0.55, v + 0.22 * n))
    return L.mix(c, WISP[0], L.step(0.55, 1.0, v + 0.15 * n) * 0.85)


def vein(u, v):
    """Veine de la lame : la lumière y avance par vagues."""
    v = np.asarray(v, F)
    n = L.gnoise(np.stack([v * 14, v * 0, v * 0], 1).astype(F), 7)
    return L.mix(WISP[1], WISP[2], np.clip(0.40 + 0.55 * np.sin(v * 24) * 0.6 + 0.4 * n, 0, 1))


def vial(u, v):
    """La fiole : une vie verte y tourne, avec des bulles et un reflet."""
    q = np.asarray(u, F) * math.tau
    v = np.asarray(v, F)
    p = np.stack([np.cos(q + 3 * v) * np.sin(v * math.pi) * 1.6, np.cos(v * math.pi) * 1.6, np.sin(q + 3 * v) * np.sin(v * math.pi) * 1.6], 1).astype(F)
    n = L.fbm(p, 1.1, 4, 3)
    c = L.mix(WISP[0], WISP[1], np.clip(0.55 + 1.1 * n, 0, 1))
    c = L.mix(c, WISP[2], L.step(0.22, 0.55, L.ridges(p, 1.2, 2, 5) - 0.35) * 0.75)
    d, _, w = L.cells(p, 5.0, 8)
    return L.mix(c, (232, 255, 226), L.step(0.26, 0.14, d) * (w > 0.6) * 0.8)


BUILDERS = {'sangsue': leech, 'ecu': cursed_shield, 'givre': frost_blade}


def main():
    wanted = [name for name in BUILDERS if name in sys.argv[3:]] or list(BUILDERS)
    pieces, recipes = {}, {}
    for name in wanted:
        pieces['relique_' + name], own = BUILDERS[name]()
        recipes.update(own)
    recipes['metal_bronze'] = lambda t: C.brass(t, (74, 46, 26), (186, 128, 74), 3, green=0.6, bright=(232, 184, 122))
    recipes['metal_dore'] = gilded
    recipes['metal_harpon'] = harpoon_iron
    solid = lambda paint: lambda t: (paint(t), np.zeros(len(t), F))
    swatches = {
        'corde': T.Swatch(lambda t: M.cord(t, (84, 66, 42), (172, 148, 106), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.4, wrap=True, lie='across'),
        'cuir_tresse': T.Swatch(wound, 0.24, math.tau * 0.0186, 1.2, wrap=True, lie='across'),
        'plume': T.Swatch(RAVEN.plume_tile((10, 11, 14), (44, 47, 56), (28, 74, 82), (54, 42, 78), (112, 104, 94), 5), 0.20, 0.052, 1.5, unit=True),
        'os_vertebre': T.Swatch(lambda t: M.ossuary(t, (134, 116, 88), (222, 208, 178), 6, crack=0.8), 0.05, 0.13, 0.9),
        'serre': T.Swatch(scaly_foot, 0.10, 0.045, 1.2, unit=True),
        'griffe': T.Swatch(solid(lambda t: L.mix((22, 20, 24), (92, 86, 86), np.clip(0.30 + 0.7 * t.S / 0.04, 0, 1))), 0.04, 0.03, 0.8),
        'cuir_coussin': T.Swatch(quilt, 0.240, 0.330, 1.1, v0=-0.165),
        'cuir_enarme': T.Swatch(lambda t: M.leather(t, (52, 32, 26), (118, 78, 54), seed=16), 0.30, 0.095, 1.0, wrap=True, lie='across'),
        'lueur_vitrail': T.Swatch(stained, STAINED[1], STAINED[2], 1.35, v0=-STAINED[2] / 2, shade=1.0),
        'lueur_felure': T.Swatch(solid(lambda t: L.mix(*TOMB.VIOLET, L.step(-0.45, 0.45, L.fbm(t.P, 60, 3, 3)))), 0.20, 0.02, 0.6, wrap=True, lie='across', shade=1.0),
        'corne': T.Swatch(D.horn_tile((46, 42, 42), (150, 142, 130), (30, 28, 32), 17, 1), 0.30, 0.13, 1.2, unit=True),
        'corne_brisee': T.Swatch(KING.stump_tile, 0.17, 0.14, 1.2, unit=True),
        'corde_manche': T.Swatch(lashed, 0.28, math.tau * 0.0196, 1.3),
        'os_croc': T.Swatch(D.tooth_tile(), 0.11, 0.10, 1.0, unit=True),
        'lueur_cristal': T.Swatch(E.gem_tile(COLD), 0.10, 0.09, 1.1, unit=True, shade=1.0),
        'lueur_veine': T.Swatch(vein, 0.40, 0.02, 0.7, unit=True, shade=1.0),
        'lueur_flamme': T.Swatch(flame, 0.20, 0.06, 0.9, unit=True, shade=1.0),
        'lueur_fiole': T.Swatch(vial, 0.09, 0.17, 1.0, unit=True, shade=1.0),
        'lueur_oeil': T.Swatch(lambda u, v: RAVEN.green_eye(T.Texels(P=np.asarray(u, F), S=np.asarray(v, F), V=np.asarray(u, F)))[0], 0.045, 0.09, 1.0, unit=True, shade=1.0),
    }
    print('peinture', flush=True)

    def density(ob, p):
        if ob.name.startswith('sangsue_crane'):
            return np.where(p[:, 1] < 0.28, 1.94, 1.55)
        if ob.name.startswith('givre_lame'):
            return np.full(len(p), 1.15)
        if ob.name.startswith('ecu_'):
            return np.where(p[:, 1] > 0, 1.0, 0.62)                                                # le dos se voit de plus loin
        return np.full(len(p), 0.9)
    T.finish(pieces, os.path.join(W.DEST, 'reliques.png'), os.path.join(W.DEST, 'reliques.glb'), recipes, swatches, density=density, up=(0, math.sin(0.5), math.cos(0.5)), lay=R.LAY, **QUALITY)


def wound(t):
    """Lanière de cuir noir enroulée en biais, ses bords usés, un fil vert dans le creux."""
    c, h = M.leather(t, (26, 21, 23), (84, 70, 64), seed=8)
    turn = np.mod(t.S / 0.0240 + t.V / (math.tau * 0.0186), 1)
    edge = np.minimum(turn, 1 - turn) * 0.024
    c = L.mix(c, (128, 108, 92), L.step(0.0050, 0.0030, edge) * L.step(0.0012, 0.0024, edge) * 0.55)
    c = L.mix(c, (30, 92, 56), L.step(0.0017, 0.0008, edge) * 0.85)
    return c, h + 0.0016 * L.step(0.0010, 0.0060, edge)


def scaly_foot(u, v):
    """Patte de corbeau : de larges écailles en travers, sombres, cernées de clair."""
    q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
    n = L.gnoise(np.stack([np.cos(q) * 3, np.sin(q) * 3, v * 9], 1).astype(F), 4)
    band = np.abs(np.mod(v * 13 + 0.25 * np.cos(q * 2), 1) - 0.5) * 2
    c = L.mix((30, 28, 32), (104, 96, 90), np.clip(0.62 - 0.55 * band + 0.35 * n, 0, 1))
    return c * (1 - 0.6 * L.step(0.78, 0.98, band))[:, None]


if __name__ == '__main__':
    main()
