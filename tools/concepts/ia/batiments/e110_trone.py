"""110. Le trône du seigneur, au fond de la salle (throne_hall.gd) : une boîte de 2,6 x 3,0 x 1,2 m, l'assise à 0,42 m, large de 1 m, entre deux
accoudoirs massifs de 0,92 m ; le dossier fait 0,6 m d'épaisseur et s'appuie au mur (z = 0). Le seigneur s'y assoit tel quel (view/enthroned.gd).
Ce qui dépasse la boîte (ailes, os, rayons) est au-dessus de deux mètres. Le bout de salle derrière est à part : « salle ».
python e110_trone.py <dossier> [choix] [brouillon]"""
import sys

from citadelle import *  # noqa: F401,F403
from e92_lanternes import brasero_1, brasero_2, brasero_3

A, ASSISE, BRAS, DOS, PROF = 0.5, 0.42, 0.92, 0.60, 1.20                                                            # demi-assise, hauteurs, dossier, profondeur (throne_hall.gd)
T = 1.30                                                                                                            # demi-largeur


def fond_de_la_salle(e, pierre_, joint, clair, banniere_=None):
    """Un bout de la salle du trône : son mur, son dallage, deux bannières, deux braseros."""
    s, rng = e.partie('salle'), e.rng
    e.finesse = 330                                                                                                    # l'ombre des creux : trois centimètres, pas huit
    m = Mur((-5.2, 0, 0.0), (5.2, 0, 0.0), 6.2)
    appareiller(s, m, 0, 6.2, rng, 0.42, (0.6, 1.2), 'taille', pierre_, (0.0, 0.020), 0.018, 0.012, spread=0.10, fond=joint)
    quad(s, 'crepi', (-5.2, 0.004, 6.5), (5.2, 0.004, 6.5), (5.2, 0.004, 0.0), (-5.2, 0.004, 0.0), joint)
    dallage(s, -5.2, 5.2, 6.5, 0.0, 0.010, rng, 'taille', np.asarray(pierre_) * 1.05, (0.95, 0.95))
    for x in (-3.55, 3.55):
        pilastre(s, m, 5.2 + x, 0.62, 0.0, 6.2, 0.34, rng, 'taille', np.asarray(clair) * 0.92, 0.52)
    for x in (-2.45, 2.45):
        if banniere_:
            banniere_(s, m, 5.2 + x)
    return s, m


def capiton(b, at, ex, ey, ez, large, haut, rng, mat='brocart', tint=GARANCE, pas=0.17, bombe=0.045, clou=('laiton', OR), bord=0.035, bosse=0.05):
    """Un dossier capitonné : des losanges d'étoffe tendus entre des clous. at : son milieu ; ex, ey : ses axes ; ez : vers où il se bombe."""
    nu, nv = max(9, int(large / 0.020)), max(9, int(haut / 0.020))
    u, v = np.meshgrid(np.linspace(-large / 2, large / 2, nu), np.linspace(-haut / 2, haut / 2, nv), indexing='ij')
    p, q = u / pas, v / (pas * 1.25)
    a, c = np.abs(((p + q) * 0.5 + 0.5) % 1.0 - 0.5), np.abs(((p - q) * 0.5 + 0.5) % 1.0 - 0.5)                      # distance aux deux familles de plis
    h = bombe * (np.minimum(a, c) * 2) ** 0.42 * (0.55 + 0.45 * np.maximum(a, c) * 2)
    rive_ = np.minimum(large / 2 - np.abs(u), haut / 2 - np.abs(v))
    h = h * np.clip(rive_ / 0.05, 0, 1) ** 0.5 + bosse * (1 - (2 * u / large) ** 4) * (1 - (2 * v / haut) ** 4)
    at, ex, ey, ez = (np.asarray(k, float) for k in (at, ex, ey, ez))
    P = at + u[..., None] * ex + v[..., None] * ey + h[..., None] * ez
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N = np.where((N @ ez)[..., None] < 0, -N, N)
    C = np.broadcast_to(teinte(tint), P.shape) * (0.62 + 0.55 * np.clip(h / (bombe + bosse), 0, 1))[..., None]
    grid(b, mat, P, np.stack([u, -v], -1) / np.asarray(TILE[mat]), np.clip(C, 0, 1), N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), ez) < 0)
    k = int(large / pas) + 2
    for i in range(-k, k + 1):
        for j in range(-k * 2, k * 2 + 1):
            if (i + j) % 2 == 0:
                x, y = i * pas, j * pas * 1.25
                if abs(x) < large / 2 - 0.03 and abs(y) < haut / 2 - 0.03:
                    z = bosse * (1 - (2 * x / large) ** 4) * (1 - (2 * y / haut) ** 4)
                    rivet(b, at + ex * x + ey * y + ez * z, ez, 0.013, clou[0], clou[1], 0.7, 7)
    return b


def coussin(b, at, large, prof, haut, tint, mat='brocart', passe=('laiton', OR), rng=None):
    """Un coussin carré, ventru, son passepoil."""
    u, w = np.meshgrid(np.linspace(-1, 1, 17), np.linspace(-1, 1, 17), indexing='ij')
    g = (1 - np.abs(u) ** 5) ** 0.5 * (1 - np.abs(w) ** 5) ** 0.5
    x, z = u * large / 2 * (1 - 0.05 * (1 - np.abs(w)) * np.abs(u)), w * prof / 2 * (1 - 0.05 * (1 - np.abs(u)) * np.abs(w))
    for sg in (1, -1):
        P = np.stack([at[0] + x, at[1] + haut / 2 + sg * g * haut / 2, at[2] + z], -1)
        N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        N = np.where((N[..., 1:2] * sg) < 0, -N, N)
        grid(b, mat, P, np.stack([x, z], -1) / np.asarray(TILE[mat]), np.clip(np.broadcast_to(teinte(tint), P.shape) * (0.70 + 0.35 * g[..., None]), 0, 1), N, sg < 0)
    if passe:
        e = np.concatenate([[(i, 0) for i in range(16)], [(16, i) for i in range(16)], [(16 - i, 16) for i in range(16)], [(0, 16 - i) for i in range(17)]]).astype(int)
        cord(b, np.stack([at[0] + x[e[:, 0], e[:, 1]], np.full(len(e), at[1] + haut / 2), at[2] + z[e[:, 0], e[:, 1]]], 1) * 1.0, 0.011, 6, 0.9) if passe == 'corde' else \
            tube(b, passe[0], np.stack([at[0] + x[e[:, 0], e[:, 1]], np.full(len(e), at[1] + haut / 2), at[2] + z[e[:, 0], e[:, 1]]], 1), 0.011, 6, tint=passe[1])
    return b


def plume_de_fer(b, a, z, large, n, mat, tint, rng, creux=0.35, courbe=0.0, pointu=0.75):
    """Une plume forgée, de a (son pied) à z (sa pointe) : deux barbes en V de part et d'autre d'une arête, des entailles. n : sa face."""
    a, z, n = np.asarray(a, float), np.asarray(z, float), unit(n)
    d = unit(z - a)
    s = unit(np.cross(n, d))
    n = np.cross(d, s)
    t = np.linspace(0, 1, 9)
    w = large / 2 * np.interp(t, (0, 0.12, 0.45, pointu, 0.93, 1.0), (0.34, 0.72, 1.0, 0.92, 0.46, 0.02))
    axe_ = a + (z - a) * t[:, None] + s * (courbe * np.sin(np.pi * t * 0.5) ** 2)[:, None] * np.linalg.norm(z - a)
    c = np.asarray(tints(rng, tint, 0.10, 0.01), float)
    for face_ in (1, -1):
        for sg in (1, -1):
            bout = axe_ + s * (sg * w)[:, None] - n * (creux * w)[:, None] - d * (0.22 * w)[:, None]
            P = np.stack([axe_ + n * 0.004 * face_, (axe_ + bout) / 2 + n * 0.004 * face_ + n * (0.06 * w)[:, None], bout], 1)
            nn = unit(n * face_ + s * sg * creux * face_)
            C = np.broadcast_to(c, P.shape) * np.array((1.18, 0.92, 0.70 + 0.35 * (face_ > 0)))[None, :, None]
            uv = np.stack([np.repeat(t[:, None], 3, 1) * np.linalg.norm(z - a), np.stack([0 * w, w / 2, w], 1) * sg], -1) / np.asarray(TILE[mat])
            grid(b, mat, P, uv, np.clip(C, 0, 1), np.broadcast_to(nn, P.shape), np.dot(np.cross(P[4, 1] - P[4, 0], P[5, 0] - P[4, 0]), nn) < 0)
    tube(b, mat, axe_[:-1] + n * 0.004, np.interp(t[:-1], (0, 1), (0.10, 0.03)) * large, 5, tint=np.clip(c * 1.25, 0, 1))
    return b


# --- 1. Le trône aux ailes de fer --------------------------------------------------------------------------------------------------------

def corbeaux(e):
    b, rng = e.partie('trone'), e.rng
    F, CH = np.array((0.36, 0.36, 0.40)), np.asarray(FUME) * 1.05
    AC, CU = (0.56, 0.57, 0.62), np.array((0.50, 0.115, 0.11))
    s, m = fond_de_la_salle(e, np.array((0.46, 0.47, 0.54)), np.array((0.19, 0.20, 0.23)), np.array((0.56, 0.58, 0.66)),
                            lambda o, m, x: banniere(o, m, x, 5.7, 1.15, 3.7, rng, 1, 'corbeau', (0.74, 0.11, 0.12), (0.90, 0.92, 0.98), (0.70, 0.72, 0.80), 'queue', 0.10, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR), taille=0.74))
    for sg in (-1, 1):
        o = Bag()
        brasero_1(o, rng)
        s.merge(o, (sg * 2.35, 0, 1.35), scale=1.05)
        lueur_de(s, (sg * 2.2, 2.0, 1.9), 'ff9a48', 7, 2.0)
    # l'assise et les accoudoirs : du chêne noir ferré
    block(b, 'chene', (0, 0.17, (DOS + PROF) / 2 - 0.01), (1.0, 0.34, PROF - DOS), tints(rng, CH, 0.05), None, 0.02, 0.003, rng, 0.3)
    poutre(b, 'forge', (-A, 0.36, PROF - 0.03), (A, 0.36, PROF - 0.03), 0.10, 0.10, UP, AC, 0.012, rng)
    frise(b, 1, 'runes', (-A + 0.02, 0.18, PROF - 0.005), (A - 0.02, 0.18, PROF - 0.005), Z, 0.20, GRAVE[1], retrait=0.004)
    for sg in (-1, 1):
        x = sg * (A + T) / 2
        l = T - A
        for y, h in ((0.07, 0.14), (0.83, 0.10)):
            block(b, 'chene', (x, y, 0.90), (l, h, 0.62), tints(rng, CH * 1.05, 0.05), None, 0.016, 0.003, rng, 0.3)
        block(b, 'chene', (x, 0.46, 0.885), (l - 0.05, 0.66, 0.57), tints(rng, CH * 0.85, 0.05), None, 0.01, 0.002, rng, 0.3)
        for i in (-1, 1):
            block(b, 'chene', (x + i * (l / 2 - 0.05), 0.46, PROF - 0.04), (0.11, 0.66, 0.09), tints(rng, CH, 0.05), None, 0.014, 0.002, rng, 0.3)
        signe(b, 1, 'betes', (x, 0.47, PROF - 0.028), Z, 0.46, UP, (0.80, 0.82, 0.90))
        frise(b, 1, 'corbeaux', (x + sg * (l / 2 - 0.02), 0.47, DOS + 0.04) if sg < 0 else (x + l / 2 - 0.02, 0.47, PROF - 0.06), (x + sg * (l / 2 - 0.02), 0.47, PROF - 0.06) if sg < 0 else (x + l / 2 - 0.02, 0.47, DOS + 0.04), X * sg, 0.30, GRAVE[1], retrait=0.006)
        planche(b, 'basane', (x, 0.895, DOS), (x, 0.895, PROF + 0.02), l + 0.02, 0.05, UP, CU, 0.012, rng)                 # le dessus : du cuir cloué, comme la planche d'aujourd'hui
        rivets(b, [(x + i * (l / 2 - 0.03), 0.921, z) for i in (-1, 1) for z in np.linspace(DOS + 0.05, PROF - 0.04, 8)], UP, 0.011)
        for y in (0.14, 0.78):
            bande(b, 'forge', [(x - l / 2, y, PROF + 0.005), (x + l / 2, y, PROF + 0.005)], Z, 0.05, 0.010, AC, 0.003)
            rivets(b, [(x + k * l / 5, y, PROF + 0.016) for k in range(-2, 3)], Z, 0.012)
        sculpture(b, 'corbeau', 'forge', (sg * 1.05, 0.915, 1.06), unit((-sg * 0.30, 0, 1)), UP, 0.50, (0.42, 0.43, 0.48), 4000)
    # le dossier : un panneau de cuir entre deux montants, sous une arche de fer
    block(b, 'chene', (0, 1.25, 0.26), (1.44, 2.50, 0.52), tints(rng, CH * 0.80, 0.04), None, 0.03, 0.004, rng, 0.3)
    for sg in (-1, 1):
        block(b, 'chene', (sg * 1.02, 0.82, 0.26), (0.56, 1.64, 0.50), tints(rng, CH * 0.90, 0.04), None, 0.03, 0.004, rng, 0.3)
        frise_large(b, 1, 'tresse', (sg * 1.02, 0.98, 0.512), (sg * 1.02, 1.62, 0.512), Z, 0.34, (0.62, 0.64, 0.72), 2.0)
        tournage(b, 'forge', [(0.10, 0.0), (0.12, 0.05), (0.07, 0.10), (0.085, 0.60), (0.075, 1.02), (0.12, 1.08), (0.12, 1.14), (0.05, 1.20)], (sg * 0.68, 0.92, 0.54), UP, 12, AC)
        cloue = [(sg * 0.54, y, 0.545) for y in np.linspace(0.52, 2.10, 15)]
        rivets(b, cloue, Z, 0.013)
    capiton(b, (0, 1.30, 0.53), X, UP, Z, 1.06, 1.62, rng, 'basane', CU, 0.15, 0.030, ('forge', AC), bosse=0.03)
    arc = np.radians(np.linspace(180, 0, 19))
    poutre(b, 'forge', np.stack([np.cos(arc) * 0.66, 2.10 + np.sin(arc) * 0.46, np.full(19, 0.52)], 1), None, 0.13, 0.13, UP, AC, 0.016, rng)
    P = np.stack([np.stack([np.cos(arc) * 0.62 * q, 2.10 + np.sin(arc) * 0.42 * q, np.full(19, 0.535)], 1) for q in (0.0, 1.0)], 1)
    grid(b, 'chene', P, P[..., :2], np.broadcast_to(CH * 0.7, P.shape), np.broadcast_to(Z, P.shape), True)
    signe(b, 1, 'corbeau', (0, 2.27, 0.545), Z, 0.36, UP, (0.86, 0.88, 0.96))
    # les ailes : trois rangs de plumes forgées, dressées de chaque côté
    for sg in (-1, 1):
        V = lambda x, y, z: np.array((sg * x, y, z))
        os_ = Ch.spline(np.array([V(0.60, 1.52, 0.38), V(0.96, 1.92, 0.44), V(1.26, 2.46, 0.44), V(1.30, 2.96, 0.38)]), 20)
        tube(b, 'forge', os_, np.interp(np.linspace(0, 1, 20), (0, 0.6, 1), (0.10, 0.080, 0.045)), 9, tint=(0.40, 0.41, 0.46))
        gris = lambda k: np.clip(np.array((0.62, 0.64, 0.72)) * k, 0, 1)
        for i in range(15):                                                                                            # les grandes plumes, en éventail depuis le poignet
            u = i / 14
            a = math.radians(101 - 121 * u ** 0.92)
            pied = os_[int(np.interp(u, (0, 1), (19, 3)))]
            l = np.interp(u, (0, 0.2, 0.5, 0.8, 1.0), (0.62, 0.92, 0.98, 0.78, 0.56))
            z = pied + np.array((sg * math.cos(a), math.sin(a), -0.05)) * l
            plume_de_fer(b, pied + Z * (0.007 * i - 0.06), z + Z * (0.007 * i - 0.06), 0.128, Z, 'acier', gris(0.58), rng, courbe=-0.07 * sg)
        for i in range(13):                                                                                            # les moyennes
            u = i / 12
            a = math.radians(96 - 122 * u ** 0.92)
            pied = os_[int(np.interp(u, (0, 1), (19, 2)))]
            z = pied + np.array((sg * math.cos(a), math.sin(a), 0.0)) * np.interp(u, (0, 0.5, 1), (0.34, 0.60, 0.40))
            plume_de_fer(b, pied + Z * (0.055 + 0.004 * i), z + Z * (0.055 + 0.004 * i), 0.118, Z, 'acier', gris(0.78), rng, courbe=-0.05 * sg)
        for i in range(12):                                                                                            # les petites, sur l'os
            u = i / 11
            a = math.radians(88 - 122 * u)
            pied = os_[int(np.interp(u, (0, 1), (18, 1)))]
            z = pied + np.array((sg * math.cos(a), math.sin(a), 0.0)) * np.interp(u, (0, 0.5, 1), (0.18, 0.31, 0.24))
            plume_de_fer(b, pied + Z * (0.108 + 0.003 * i), z + Z * (0.108 + 0.003 * i), 0.108, Z, 'acier', gris(1.02), rng)
    # en haut, un corbeau couronné ; sur le siège, une fourrure
    sculpture(b, 'corbeau', 'forge', (0.0, 2.605, 0.47), unit((0.62, 0, 1)), UP, 0.98, (0.50, 0.51, 0.58), 8000)
    peau(b, [(0.0, 1.05, 0.585), (0.0, 0.62, 0.62), (0.0, 0.425, 0.74), (0.0, 0.41, 1.02), (0.0, 0.36, 1.24), (0.0, 0.10, 1.29)], [(0, 0.1, 1), (0, 0.7, 0.8), (0, 1, 0.1), (0, 1, 0.15), (0, 0.5, 1), (0, 0, 1)], 0.38, (0.80, 0.79, 0.82), (0.44, 0.44, 0.48), rng, pattes=0.06, tombe=0.15, queue=False)


# --- 2. Le trône du soleil ------------------------------------------------------------------------------------------------------------------

def solaire(e):
    b, rng = e.partie('trone'), e.rng
    MA, POU = np.array((0.80, 0.77, 0.73)), np.array((0.62, 0.085, 0.10))
    NO = np.array((0.36, 0.30, 0.31))
    s, m = fond_de_la_salle(e, np.array((0.49, 0.47, 0.53)), np.array((0.20, 0.19, 0.22)), np.array((0.62, 0.59, 0.57)),
                            lambda o, m, x: banniere(o, m, x, 5.7, 1.15, 3.7, rng, 2, 'tour', (0.66, 0.10, 0.12), DORE, DORE, 'pointe', 0.10, frise_=('merlons', (0.90,)), taille=0.80))
    for sg in (-1, 1):
        o = Bag()
        brasero_2(o, rng)
        s.merge(o, (sg * 2.35, 0, 1.35), scale=1.15)
        lueur_de(s, (sg * 2.2, 2.0, 1.9), 'ff9a48', 7, 2.0)
    block(b, 'taille', (0, 0.15, (DOS + PROF) / 2 - 0.01), (1.0, 0.30, PROF - DOS), tints(rng, NO * 1.2, 0.03), None, 0.02, 0.002, rng, 0.2)
    frise(b, 2, 'rosettes', (-A + 0.02, 0.16, PROF - 0.005), (A - 0.02, 0.16, PROF - 0.005), Z, 0.16, DORE, retrait=0.004)
    poutre(b, 'dorure', (-A, 0.32, PROF - 0.03), (A, 0.32, PROF - 0.03), 0.09, 0.05, UP, OR, 0.012, rng)
    coussin(b, (0, 0.30, (DOS + PROF) / 2 + 0.02), 0.96, 0.62, 0.15, POU, 'laine')
    for sg in (-1, 1):                                                                                                 # les glands du coussin
        q = np.array((sg * 0.46, 0.36, PROF + 0.03))
        boule(b, 'dorure', q, 0.022, OR, 8, 5)
        tournage(b, 'laine', [(0.010, 0.0), (0.028, 0.03), (0.034, 0.13), (0.0, 0.135)], q - UP * 0.15, UP, 9, (0.88, 0.66, 0.26))
    for sg in (-1, 1):                                                                                                 # les accoudoirs : deux petites forteresses
        x, l = sg * (A + T) / 2, T - A
        block(b, 'taille', (x, 0.07, 0.90), (l, 0.14, 0.62), tints(rng, MA, 0.03), None, 0.02, 0.002, rng, 0.2)
        block(b, 'taille', (x, 0.47, 0.88), (l - 0.06, 0.68, 0.56), tints(rng, NO, 0.03), None, 0.012, 0.002, rng, 0.2)
        block(b, 'taille', (x, 0.85, 0.90), (l, 0.10, 0.62), tints(rng, MA, 0.03), None, 0.02, 0.002, rng, 0.2)
        coussin(b, (x - sg * 0.10, 0.885, 0.90), l - 0.26, 0.56, 0.06, POU, 'laine')
        ecu(b, (x, 0.47, PROF - 0.035), Z, 0.40, 0.48, 2, 'tour' if sg < 0 else 'cles', (0.60, 0.10, 0.11), DORE)
        for z in (PROF - 0.042,):
            for q in (sg * (A + 0.075), sg * (T - 0.075)):
                tournage(b, 'dorure', [(0.075, 0.14), (0.075, 0.19), (0.045, 0.23), (0.050, 0.70), (0.080, 0.76), (0.080, 0.80)], (q, 0, z), UP, 12, OR)
        c = (sg * (T - 0.11), 0.90, PROF - 0.10)                                                                       # une tourelle d'or au coin
        tournage(b, 'dorure', [(0.105, 0.0), (0.085, 0.03), (0.080, 0.20), (0.110, 0.24), (0.110, 0.29), (0.085, 0.29)], c, UP, 16, OR)
        for i in range(6):
            a = i * math.pi / 3
            block(b, 'dorure', np.array(c) + (math.sin(a) * 0.095, 0.315, math.cos(a) * 0.095), (0.055, 0.06, 0.03), OR, turn(60 * i), 0.006)
        tournage(b, 'glacis', [(0.082, 0.28), (0.0, 0.46)], c, UP, 12, POU * 0.9)
        boule(b, 'dorure', np.array(c) + UP * 0.47, 0.020, OR, 8, 5)
    # le dossier : du marbre sombre et de l'or, un grand soleil derrière la tête
    block(b, 'taille', (0, 1.16, 0.25), (1.66, 2.32, 0.50), tints(rng, NO, 0.03), None, 0.03, 0.002, rng, 0.2)
    block(b, 'taille', (0, 2.335, 0.255), (1.78, 0.07, 0.57), tints(rng, MA, 0.03), None, 0.015, 0.002, rng, 0.2)
    frise_large(b, 2, 'tours', (-0.80, 2.16, 0.506), (0.80, 2.16, 0.506), Z, 0.20, DORE, 1.6)
    for sg in (-1, 1):
        block(b, 'taille', (sg * 1.06, 0.80, 0.25), (0.48, 1.60, 0.50), tints(rng, NO * 1.05, 0.03), None, 0.03, 0.002, rng, 0.2)
        block(b, 'taille', (sg * 1.06, 1.63, 0.26), (0.56, 0.08, 0.56), tints(rng, MA, 0.03), None, 0.015, 0.002, rng, 0.2)
        frise_large(b, 2, 'losanges', (sg * 1.06, 0.98, 0.506), (sg * 1.06, 1.56, 0.506), Z, 0.32, DORE, 2.0)
        colonne(b, (sg * 0.70, 0.90, 0.50), 1.28, 0.062, rng, 'dorure', OR, 14, 0.05, 'feuilles')
        # sur l'épaule, une tour d'or couronnée
        c = np.array((sg * 1.06, 1.67, 0.26))
        tournage(b, 'dorure', [(0.20, 0.0), (0.17, 0.04), (0.155, 0.42), (0.20, 0.48), (0.20, 0.56), (0.16, 0.56)], c, UP, 18, OR)
        for i in range(8):
            a = i * math.pi / 4
            block(b, 'dorure', c + (math.sin(a) * 0.175, 0.60, math.cos(a) * 0.175), (0.075, 0.09, 0.045), OR, turn(45 * i), 0.008)
        toit_rond(b, (c[0], c[2]), [(0.165, 2.22), (0.13, 2.30), (0.06, 2.55), (0.012, 2.76)], rng, 'tuile', POU * 0.95, 0.055, 0.045, 0.006, spread=0.06)
        tournage(b, 'dorure', [(0.018, 0.0), (0.03, 0.03), (0.012, 0.06), (0.032, 0.10), (0.0, 0.18)], (c[0], 2.74, c[2]), UP, 9, OR)
        for a in (0, 1):
            q = turn(-sg * 18 + a * 0) @ np.array((0, 0, 0.158))
            baie = Mur((c[0] - 0.05, 0, c[2] + 0.162), (c[0] + 0.05, 0, c[2] + 0.162), 3)
            if a == 0:
                P = np.array([(c[0] - 0.035, 1.84, c[2] + 0.170), (c[0] + 0.035, 1.84, c[2] + 0.170), (c[0] + 0.035, 1.98, c[2] + 0.170), (c[0], 2.05, c[2] + 0.170), (c[0] - 0.035, 1.98, c[2] + 0.170)])
                poutre(b, 'dorure', np.concatenate([P, P[:1]]) + (0, 0, 0.004), None, 0.016, 0.016, Z, OR, 0.003, rng)
                b.add('vitrail', P, [(0, 1, 2), (0, 2, 4), (4, 2, 3)], P[:, :2], np.array([(1.0, 0.76, 0.36)] * 2 + [(1.0, 0.47, 0.16)] * 3), np.broadcast_to(Z, P.shape))
    capiton(b, (0, 1.24, 0.505), X, UP, Z, 1.20, 1.52, rng, 'laine', POU, 0.16, 0.040, ('dorure', OR), bosse=0.05)
    for (x0, y0), (x1, y1) in (((-0.62, 0.48), (-0.62, 2.02)), ((0.62, 0.48), (0.62, 2.02)), ((-0.62, 2.02), (0.62, 2.02))):
        poutre(b, 'dorure', (x0, y0, 0.52), (x1, y1, 0.52), 0.05, 0.05, Z, OR, 0.012, rng)
    c = np.array((0, 2.46, 0.46))
    a = np.linspace(0, 2 * np.pi, 41)
    for i in range(32):                                                                                                # le soleil : rayons droits et rayons ondés, tour à tour
        t = 2 * math.pi * i / 32
        if math.cos(t) < -0.12:
            continue
        d, k = np.array((math.sin(t), math.cos(t), 0)), i % 4
        l = {0: 0.96, 1: 0.70, 2: 0.84, 3: 0.70}[k]
        v = np.linspace(0, 1, 9)
        w = np.cross(Z, d)
        onde = (0.030 * np.sin(v * 9.4) * v if k == 2 else 0 * v)
        axe_ = c + d * (0.36 + (l - 0.36) * v)[:, None] + w * onde[:, None]
        lw = np.interp(v, (0, 0.2, 0.75, 1), (0.055, 0.050, 0.026, 0.002)) * (1.0 if k % 2 == 0 else 0.72)
        for sg in (1, -1):
            P = np.stack([axe_ + w * lw[:, None], axe_ + Z * sg * 0.026 * np.minimum(1, lw / 0.03)[:, None], axe_ - w * lw[:, None]], 1)
            N = np.stack([np.broadcast_to(unit(Z * sg + w * 0.9), (9, 3)), np.broadcast_to(Z * sg, (9, 3)), np.broadcast_to(unit(Z * sg - w * 0.9), (9, 3))], 1)
            grid(b, 'dorure', P, np.stack([np.repeat(v[:, None], 3, 1), np.broadcast_to((0, 0.05, 0.1), (9, 3))], -1), np.broadcast_to(teinte(OR if k % 2 == 0 else VIEIL_OR), P.shape), N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), Z * sg) < 0)
    tournage(b, 'dorure', [(0.0, 0.085), (0.11, 0.074), (0.115, 0.060), (0.145, 0.060), (0.15, 0.078), (0.19, 0.072), (0.195, 0.056), (0.255, 0.048), (0.26, 0.062), (0.29, 0.052), (0.30, 0.02), (0.30, 0.0)][::-1], c + Z * 0.07, Z, 36, OR)
    for i in range(18):                                                                                                # des godrons autour d'un cabochon rouge
        t = 2 * math.pi * i / 18
        d = np.array((math.sin(t), math.cos(t), 0))
        q = c + Z * 0.128
        tube(b, 'dorure', [q + d * 0.085, q + d * 0.13 + Z * 0.006, q + d * 0.19 + Z * 0.002, q + d * 0.245 - Z * 0.014], (0.010, 0.019, 0.026, 0.016), 7, 8, 0.75, Z, OR)
    tournage(b, 'dorure', [(0.088, 0.0), (0.088, 0.02), (0.070, 0.028)], c + Z * 0.135, Z, 24, OR)
    boule(b, 'vitrail', c + Z * 0.150, 0.070, (0.86, 0.10, 0.11), 20, 8, 0.45, Z)
    tournage(b, 'dorure', [(0.33, 0.0), (0.37, 0.0), (0.385, 0.03), (0.36, 0.05), (0.33, 0.03), (0.33, 0.0)], c + Z * 0.07, Z, 40, OR)
    for i in range(20):
        t = 2 * math.pi * i / 20
        rivet(b, c + np.array((math.sin(t) * 0.358, math.cos(t) * 0.358, 0.118)), Z, 0.016, 'vitrail', (0.92, 0.12, 0.13), 0.7, 8)
    couronne_royale(b, (0, 2.86, 0.44), 0.21, 0.40, rng, 'dorure', OR, 5, (0.90, 0.12, 0.15), 0.018, 0.16)
    boule(b, 'laine', (0, 2.93, 0.44), 0.20, POU, 18, 7, 0.75)
    # un tapis pourpre qui descend du siège
    q = np.array([(PROF + 0.03, 0.02), (PROF + 0.6, 0.02), (3.4, 0.02), (6.4, 0.02)])
    for i in range(3):
        quad(b, 'laine', (-0.62, 0.022, q[i + 1][0]), (0.62, 0.022, q[i + 1][0]), (0.62, 0.022, q[i][0]), (-0.62, 0.022, q[i][0]), POU * 0.92)
    for sg in (-1, 1):
        quad(b, 'laine', (sg * 0.56 - 0.045, 0.026, 6.4), (sg * 0.56 + 0.045, 0.026, 6.4), (sg * 0.56 + 0.045, 0.026, PROF + 0.03), (sg * 0.56 - 0.045, 0.026, PROF + 0.03), (0.88, 0.66, 0.26))


# --- 3. Le trône du Léviathan --------------------------------------------------------------------------------------------------------------

def leviathan(e):
    b, rng = e.partie('trone'), e.rng
    OS, BZ = np.asarray(IVOIRE) * (0.86, 0.84, 0.79), np.asarray(BRONZE)
    BOIS = np.array((0.50, 0.50, 0.51))
    s, m = fond_de_la_salle(e, np.array((0.43, 0.48, 0.53)), np.array((0.18, 0.21, 0.23)), np.array((0.60, 0.66, 0.69)),
                            lambda o, m, x: banniere(o, m, x, 5.7, 1.15, 3.7, rng, 3, 'baleine', (0.70, 0.11, 0.12), (0.93, 0.92, 0.88), (0.93, 0.92, 0.88), 'pointe', 0.10, frise_=('vagues', (0.88,)), pommes=('os', IVOIRE), taille=0.80))
    for sg in (-1, 1):
        o = Bag()
        brasero_3(o, rng)
        s.merge(o, (sg * 2.45, 0, 1.45), scale=1.05)
        lueur_de(s, (sg * 2.2, 2.0, 1.9), 'ff9a48', 7, 2.0)
    # l'assise : le bois noir d'un vieux bordage, cerclé de bronze
    for i in range(4):
        poutre(b, 'chene', (-A, 0.045 + 0.095 * i, PROF - 0.06), (A, 0.045 + 0.095 * i, PROF - 0.06), 0.12, 0.092, UP, tints(rng, BOIS, 0.09), 0.012, rng)
    for i in range(5):
        planche(b, 'chene', (-A, 0.385, DOS + 0.05 + 0.115 * i), (A, 0.385, DOS + 0.05 + 0.115 * i), 0.112, 0.05, UP, tints(rng, BOIS * 1.05, 0.09), 0.008, rng)
    for x in (-0.40, 0.40):
        bande(b, 'laiton', [(x, 0.02, PROF + 0.004), (x, 0.40, PROF + 0.004), (x, 0.416, PROF - 0.02), (x, 0.416, DOS + 0.02)], Z, 0.05, 0.008, BZ, 0.002)
        rivets(b, [(x, y, PROF + 0.012) for y in (0.08, 0.20, 0.32)], Z, 0.012, tint=BZ * 1.2, mat='laiton')
    for sg in (-1, 1):                                                                                                 # les accoudoirs : des vertèbres empilées sous deux mâchoires
        x, l = sg * (A + T) / 2, T - A
        block(b, 'taille', (x, 0.09, 0.90), (l, 0.18, 0.62), tints(rng, (0.50, 0.55, 0.58), 0.04), None, 0.03, 0.004, rng, 0.3)
        for dx, dz in ((-0.20, 0.15), (0.20, 0.15), (-0.20, -0.14), (0.20, -0.14)):                                    # quatre piles de deux vertèbres, l'épine dehors
            for j in range(2):
                dehors = unit(np.array((dx * 1.3, 0, 0.55 if dz > 0 else 0.12)) + rng.normal(0, 0.10, 3) * (1, 0, 1))
                sculpture(b, 'cervicale', 'os', (x + dx, 0.335 + 0.305 * j, 0.90 + dz), UP, dehors, tint=tints(rng, OS * 0.98, 0.05), triangles=1600, taille=6.7 - 0.5 * j)
        planche(b, 'chene', (x, 0.835, DOS), (x, 0.835, PROF + 0.02), l, 0.08, UP, tints(rng, BOIS, 0.05), 0.016, rng)
        for dx in (-0.30, 0.30):
            q = np.array([(x + dx, 0.90, DOS - 0.05), (x + dx, 0.905, 0.80), (x + dx * 1.02, 0.90, 1.02), (x + dx * 1.05, 0.86, 1.20), (x + dx * 1.0, 0.74, 1.31), (x + dx * 0.9, 0.60, 1.30)])
            tube(b, 'os', Ch.spline(q, 18), np.interp(np.linspace(0, 1, 18), (0, 0.6, 1), (0.066, 0.058, 0.022)), 9, 18, 0.8, UP, OS * 1.04, rng, bump=0.02, seed=3)
        for i in range(6):                                                                                             # leurs dents, du côté de dehors
            z = 0.66 + 0.095 * i
            tube(b, 'os', [(sg * (T - 0.09), 0.92, z), (sg * (T - 0.06), 0.99, z + 0.008), (sg * (T - 0.075), 1.045 + 0.02 * (i % 2), z + 0.022)], (0.026, 0.018, 0.002), 7, tint=OS * 1.10)
        boule(b, 'verre', (x, 0.905, 1.13), 0.085, (0.52, 0.78, 0.74), 18, 10)                                         # une boule de verre de mer dans sa bague
        anneau(b, 'laiton', (x, 0.900, 1.13), UP, 0.088, 0.014, BZ, 20, 6)
        lueur_de(b, (x, 1.05, 1.25), '9fd6cc', 1.4, 0.35, 0.22)
    # le dossier : un éventail de côtes autour d'une peau de phoque, le crâne par-dessus
    block(b, 'chene', (0, 1.05, 0.22), (2.30, 2.10, 0.44), tints(rng, BOIS * 0.62, 0.03), None, 0.03, 0.004, rng, 0.3)
    for i in range(11):
        x = (i - 5) * 0.21
        h = 2.36 - 0.055 * (i - 5) ** 2 * 0.55
        planche(b, 'chene', (x, 0.0, 0.46), (x, h, 0.46), 0.205, 0.05, Z, tints(rng, BOIS * (0.92 if i % 2 else 1.02), 0.09), 0.010, rng)
    for y in (0.98, 1.72):
        bande(b, 'laiton', [(-1.14, y, 0.490), (1.14, y, 0.490)], Z, 0.075, 0.012, BZ, 0.003)
        rivets(b, [((k - 5) * 0.21, y, 0.503) for k in range(11)], Z, 0.016, tint=BZ * 1.2, mat='laiton')
    for i in range(7):                                                                                                 # les côtes : elles montent des hanches et s'ouvrent
        for sg in (-1, 1):
            u = i / 6
            a = math.radians(6 + 62 * u)
            l = 2.44 - 0.95 * u
            q0 = np.array((sg * (0.52 + 0.085 * i), 0.78 + 0.02 * i, 0.53 + 0.01 * (i % 2)))
            d = np.array((sg * math.sin(a), math.cos(a), 0))
            w = np.array((sg * math.cos(a), -math.sin(a), 0))
            t = np.linspace(0, 1, 7)
            pts = q0 + d * (t * l * 0.92)[:, None] + w * (-0.20 * l * np.sin(np.pi * t * 0.9) * (0.25 + u) * 0.6 - 0.16 * t ** 2)[:, None] + Z * (0.16 * np.sin(np.pi * t) + 0.10 * t ** 2)[:, None]
            c_ = Ch.spline(pts, 18)
            tube(b, 'os', c_, np.interp(np.linspace(0, 1, 18), (0, 0.15, 0.8, 1), (0.036, 0.052, 0.034, 0.006)), 8, 18, 0.7, Z, tints(rng, OS, 0.05), rng, bump=0.02, seed=i)
            for j in (4, 6):                                                                                           # chacune est liée aux planches
                ligature(b, c_[j], c_[j + 1] - c_[j - 1], 0.046, 0.05, 0.010, (0.74, 0.72, 0.68))
    peau(b, [(0.0, 1.98, 0.52), (0.0, 1.40, 0.545), (0.0, 0.80, 0.57), (0.0, 0.47, 0.66), (0.0, 0.425, 0.86), (0.0, 0.41, 1.10), (0.0, 0.30, 1.26), (0.0, 0.08, 1.28)],
         [(0, 0, 1), (0, 0, 1), (0, 0.2, 1), (0, 0.8, 0.7), (0, 1, 0.1), (0, 1, 0.2), (0, 0.4, 1), (0, 0, 1)], 0.47, (0.76, 0.80, 0.82), (0.46, 0.51, 0.55), rng, 13, 30, pattes=0.05, tombe=0.10, frange=0.03, queue=False)
    K = 9.2
    nez, haut_ = unit((0, -0.30, 1.0)), unit((0, 1.0, 0.30))
    o0 = np.array((0, 2.40, 0.42))
    sculpture(b, 'leviathan', 'os', o0, nez, haut_, tint=OS * 0.93, triangles=12000, taille=K)
    lat = np.cross(nez, haut_)
    for sg in (-1, 1):
        oeil = o0 + (nez * -0.0066 + haut_ * 0.0122 + lat * sg * 0.0178) * K
        boule(b, 'verre', oeil, 0.046, (0.54, 0.82, 0.76), 12, 7)
        lueur_de(b, oeil + lat * sg * 0.16 + nez * 0.1, '9fd6cc', 1.4, 0.45, 0.24)
        # des chaînes et des flotteurs, de la corne au montant
        c = np.array((sg * 1.18, 2.12, 0.50))
        tournage(b, 'laiton', [(0.05, -0.04), (0.07, 0.0), (0.05, 0.05), (0.0, 0.10)], c - UP * 0.03, UP, 12, BZ)
        chaine(b, c + (0, -0.03, 0.06), c + (0, -0.30, 0.07), 0.0, 0.055, 0.0065, 'laiton', BZ)
        bouee(b, c + (0, -0.55, 0.07), 0.075, 0.17, corde=False)
    coquille(b, (0, 0.23, PROF + 0.02), Z, 0.12, UP, (0.88, 0.82, 0.74))


VIDE = {'scene': 2, 'lentille': 32, 'creux': [-5.4, 5.4, -0.3, 6.6]}
LORD = ['lord', 0.0, 1.8, 0, 0, '', 0.012, {'wake': 0.0, 'weapon': 'lordblade'}]


def vue(look, half, large, cap, plongee, assis=False, **k):
    return {**VIDE, 'look': list(look), 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, 'gens': [LORD] if assis else [], **k}


CHOIX = {'numero': 110, 'element': "Le trône du seigneur", 'boite': (2.6, 3.0, 1.2), 'choix': {
    1: {'titre': "Le trône aux ailes de fer", 'texte': "chêne noir ferré, cuir sang de bœuf, deux ailes de plumes forgées, un corbeau au sommet, fourrure sur le siège", 'fait': corbeaux},
    2: {'titre': "Le trône du soleil", 'texte': "marbre sombre et or, velours capitonné, tours d'or aux épaules, un grand soleil sous la couronne, tapis pourpre", 'fait': solaire},
    3: {'titre': "Le trône du Léviathan", 'texte': "bordage de navire, éventail de côtes de baleine, crâne aux yeux de verre de mer, vertèbres et mâchoires aux accoudoirs", 'fait': leviathan}}}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'trone', 'cap': 24, 'plongee': 8}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (1000, [vue((0, 1.74, 0.5), 2.08, 1.18, 24, 8), vue((0, 1.74, 0.5), 2.08, 1.06, -8, 4, True)]),
    (760, [vue((0, 1.70, 0.5), 2.15, 1.36, 16, 5, True, nuit=1, clarte=1.6), vue((0.0, 2.35, 0.4), 0.95, 1.06, -20, 2), vue((0.92, 0.72, 1.0), 0.74, 0.56, 30, 14)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
