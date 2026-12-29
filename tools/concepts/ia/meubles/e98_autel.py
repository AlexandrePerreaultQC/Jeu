"""98. L'autel des églises et leurs bancs (home_catalog.gd : autel de 2,0 x 0,95 x 0,8 m ; bancs de 1,8 x 0,45 x 0,5 m).
C'est là que brûle la flamme pâle, celle qui ramène les joueurs : elle remplace la croix. Aucun signe d'une vraie religion.
Ce qui dépasse la boîte (stèle, triptyque, arche d'os, dossier des bancs) n'est que du décor.
Un banc se voit de face, l'autre de dos ; le bout de chœur est à part (« salle »).
python e98_autel.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403
from e104_taverne import os_courbe  # noqa: E402

LA, HA, PA = 1.00, 0.95, 0.40                                                                                              # autel : demi-longueur, hauteur, demi-profondeur
LB, HB, PB = 0.90, 0.45, 0.25                                                                                              # banc
OU_A, OU_B1, OU_B2 = np.array((-2.35, 0, 0.98)), np.array((1.25, 0, 1.05)), np.array((3.75, 0, 1.25))
CADRE = dict(x0=-9.0, x1=8.6, z1=5.6, haut=3.4)
NACRE, PALE = (0.92, 0.96, 1.0), 'dcecff'


def monter(e, autel, banc):
    a, b = Bag(), Bag()
    autel(a)
    banc(b)
    e.partie('autel').merge(a, OU_A)
    e.partie('banc').merge(b, OU_B1, -10)
    e.partie('banc').merge(b, OU_B2, 196)
    e.arret['places'] = {'autel': [float(k) for k in OU_A], 'banc': [float(k) for k in OU_B1]}


def flamme_pale(b, at, k=0.34, force=2.4, portee=7.0):
    """La flamme des âmes : le feu bleu du jeu, son cœur blanc, sa clarté froide."""
    x, y, z = at
    b.flames.append([x, y, z, k, 1])
    tournage(b, 'lueur', [(0.0, 0.0), (0.085 * k, 0.05 * k), (0.105 * k, 0.17 * k), (0.060 * k, 0.40 * k), (0.0, 0.62 * k)], at, UP, 10, NACRE)
    b.halos.append([x, y + 0.42 * k, z, 'cfe4ff', 1.5 * k ** 0.5])
    b.lights.append([x, y + 0.7 * k, z + 0.10, PALE, portee, force])
    b.pools.append([x, y, z, PALE, 1.1, 0.28])
    return b


def jeton(b, at, n=UP, r=0.034, mat='acier', tint=(0.78, 0.80, 0.84)):
    """Un jeton d'âme : une pièce percée d'une lueur."""
    tournage(b, mat, [(r * 0.40, 0.004), (r * 0.42, 0.008), (r * 0.92, 0.008), (r, 0.004), (r * 0.98, 0.0), (r * 0.4, 0.0)], at, n, 20, tint)
    tournage(b, 'lueur', [(r * 0.40, 0.005), (0.0, 0.007)], at, n, 12, (0.80, 0.94, 1.0))
    return b


def cierges(b, at, rng, n, r=0.11, mat=None, haut=(0.07, 0.26), lumiere=1):
    """Une grappe de cierges, leur cire coulée au pied ; mat : (matière, teinte) de l'assiette qui les porte."""
    at = np.asarray(at, float)
    if mat:
        tournage(b, mat[0], [(0.0, 0.0), (r * 1.05, 0.0), (r * 1.22, 0.014), (r * 1.18, 0.018), (r, 0.008), (0.0, 0.007)], at, UP, 18, mat[1])
    pos = []
    for k in range(n):
        for _ in range(40):
            a, q = rng.uniform(0, 6.28), r * math.sqrt(rng.random()) * 0.80
            p = np.array((math.sin(a) * q, 0, math.cos(a) * q))
            if all(np.linalg.norm(p - o) > 0.052 for o in pos):
                break
        pos.append(p)
        h, c = rng.uniform(*haut), rng.uniform(0.016, 0.024)
        tournage(b, 'lisse', [(c * 1.9, 0.0), (c * 1.3, 0.010), (c, 0.022), (c * 1.02, h * 0.93), (c * 0.82, h), (0.0, h * 0.985)], at + p + UP * 0.006, UP, 10, tints(rng, (0.95, 0.92, 0.84), 0.03))
        tournage(b, 'lueur', [(0.0, 0.0), (0.0078, 0.010), (0.0058, 0.027), (0.0, 0.046)], at + p + UP * (h + 0.008), UP, 6, (1.0, 0.84, 0.46))
        b.halos.append([*(at + p + UP * (h + 0.03)), 'ffb860', 0.26])
    if lumiere:
        b.lights.append([*(at + UP * (haut[1] + 0.10) + Z * 0.06), 'ffb060', 3.0, 0.8])
    return b


def choeur(e, fam):
    """Le mur du fond et le sol d'une église : planches debout et poteaux gravés ; pierre blanche et vitraux ; chaux et lambris (celui des maisons)."""
    if fam == 3:
        return piece_(e, 3, poteaux=(-8.2, -5.6, -3.95, -0.75, 0.9, 2.5, 5.0, 7.4), lampes=(-0.75, 5.0), **CADRE)
    s, rng = e.partie('salle'), np.random.default_rng(60 + fam)
    e.finesse, e.pose = 280, False
    x0, x1, z1, haut = CADRE['x0'], CADRE['x1'], CADRE['z1'], CADRE['haut']
    m = Mur((x0, 0, 0), (x1, 0, 0), haut)
    if fam == 1:
        sol, joint = np.array((0.47, 0.48, 0.54)), (0.16, 0.16, 0.19)
        quad(s, 'crepi', (x0, 0.004, z1), (x1, 0.004, z1), (x1, 0.004, 0), (x0, 0.004, 0), joint)
        dallage(s, x0, x1, z1, 0.0, 0.010, rng, 'taille', sol, (0.95, 0.80))
        quad(s, 'chene', (x0, 0, -0.02), (x1, 0, -0.02), (x1, haut, -0.02), (x0, haut, -0.02), (0.16, 0.15, 0.15))
        moellons(s, m, 0.0, 0.50, rng, (0.50, 0.25), (0.50, 0.53, 0.59), 'roc', (0.03, 0.09), 0.03, joint=(0.20, 0.21, 0.24))
        n = int(m.long / 0.27)
        for i in range(n):
            planche(s, 'chene', m.at((i + 0.5) * m.long / n, 0.50, 0.030), m.at((i + 0.5) * m.long / n, haut, 0.030), m.long / n - 0.008, 0.045, m.n, tints(rng, (0.46, 0.44, 0.44), 0.07), 0.008, rng)
        poutre(s, 'chene', m.at(0, 0.56, 0.07), m.at(m.long, 0.56, 0.07), 0.14, 0.14, UP, tints(rng, (0.40, 0.38, 0.38), 0.04), 0.014, rng)
        for x in (-7.6, -4.35, -0.35, 2.5, 5.4, 8.0):
            q = m.at(x - x0, 0.56, 0.09)
            tournage(s, 'chene', [(0.19, 0.0), (0.19, 0.10), (0.145, 0.16), (0.135, 1.4), (0.125, 2.35), (0.17, 2.42), (0.17, 2.52), (0.14, 2.60)], q, UP, 14, tints(rng, (0.40, 0.38, 0.38), 0.04), rng)
            frise_ronde_(s, q + UP * 0.30, 0.1425, 0.16, 1, 'tresse', (0.70, 0.72, 0.78))
            frise_ronde_(s, q + UP * 2.10, 0.1300, 0.16, 1, 'entailles', (0.70, 0.72, 0.78))
        poutre(s, 'chene', m.at(0, haut - 0.14, 0.10), m.at(m.long, haut - 0.14, 0.10), 0.28, 0.24, m.n, tints(rng, (0.40, 0.38, 0.38), 0.04), 0.016, rng)
        frise_large(s, 1, 'corbeaux', m.at(0, haut - 0.14, 0.2215), m.at(m.long, haut - 0.14, 0.2215), m.n, 0.22, (0.66, 0.68, 0.74), 1.8)
        return m
    pierre_, joint = np.array((0.73, 0.70, 0.67)), (0.50, 0.47, 0.44)
    quad(s, 'crepi', (x0, 0.004, z1), (x1, 0.004, z1), (x1, 0.004, 0), (x0, 0.004, 0), (0.34, 0.32, 0.31))
    R, C, k = [], [], 0.55
    for j in range(int(z1 / k)):
        for i in range(int((x1 - x0) / k)):
            R.append((i * k, (i + 1) * k, j * k, (j + 1) * k))
            C.append(tints(rng, (0.82, 0.79, 0.74) if (i + j) % 2 else (0.52, 0.42, 0.40), 0.05))
    paves(s, au_sol(x0, z1, 0.010), R, rng.uniform(0, 0.004, len(R)), 0.007, 'taille', np.array(C), rng, 0.006)
    appareiller(s, m, 0, haut, rng, 0.36, (0.55, 0.95), 'taille', pierre_, (0.0, 0.012), 0.012, 0.010, spread=0.05, fond=joint)
    for x in (-7.2, -4.45, -0.25, 2.5, 5.2, 8.0):
        pilastre(s, m, x - x0, 0.40, 0.0, haut, 0.20, rng, 'taille', pierre_ * 1.04, 0.36)
    for x in (-5.8, 1.12, 3.85, 6.6):
        baie_ardente(s, m, x - x0, 1.25, 0.72, 1.75, rng, 'taille', pierre_ * 1.05, 0.0, None, 0.14, 0.09, 0.20, True, ((0.96, 0.78, 0.44), (0.96, 0.92, 0.80), (0.62, 0.76, 0.96)), 1.0, False)
    moulure(s, m, haut - 0.30, 0.26, 0.20, rng, 'corniche', 'taille', pierre_ * 1.05)
    return m


def frise_ronde_(b, at, r, haut, fam, nom, tint):
    """Une bague gravée autour d'un poteau rond."""
    o = Bag()
    frise_ronde(o, fam, nom, lambda y: r, 0.0, haut, tint, 24)
    return b.merge(o, at)


def pierres(e):
    """L'autel des pierres levées : une dalle comme les pierres de la lande, la stèle au serpent, le corbeau, un trépied de fer."""
    rng = e.rng
    choeur(e, 1)
    R, G = np.array((0.56, 0.58, 0.64)), (0.88, 0.90, 0.98)
    CH = np.asarray(FUME) * 1.15

    def autel(b):
        block(b, 'roc', (0, 0.055, 0), (1.86, 0.11, 0.74), R * 0.85, None, 0.022, 0.008, rng, 0.5)
        block(b, 'roc', (0, 0.44, -0.02), (1.36, 0.70, 0.50), R * 1.30, None, 0.016, 0.006, rng, 0.5)
        for sx in (-1, 1):
            block(b, 'roc', (sx * 0.745, 0.44, 0.0), (0.30, 0.70, 0.62), tints(rng, R, 0.04), None, 0.026, 0.007, rng, 0.5)
            frise(b, 1, 'tresse', (sx * 0.745, 0.13, 0.3135), (sx * 0.745, 0.75, 0.3135), Z, 0.17, G)
            signe(b, 1, 'betes', (sx * 0.8985, 0.44, 0.0), X * sx, 0.46, UP, G)
        signe(b, 1, 'corbeau', (0, 0.44, 0.2345), Z, 0.60, UP, G)
        for sx in (-1, 1):
            frise(b, 1, 'spirales', (sx * 0.475, 0.13, 0.2345), (sx * 0.475, 0.75, 0.2345), Z, 0.15, G)
        block(b, 'roc', (0, HA - 0.085, 0), (2 * LA, 0.17, 2 * PA), R * 1.10, None, 0.030, 0.012, rng, 0.6)                 # la dalle
        frise_large(b, 1, 'runes', (-0.93, HA - 0.085, PA + 0.0035), (0.93, HA - 0.085, PA + 0.0035), Z, 0.115, G, 1.25)
        # la stèle : une pierre levée où se love un serpent de runes
        P = [(-0.40, 0.0), (0.40, 0.0), (0.42, 0.22), (0.38, 0.46), (0.24, 0.64), (0.04, 0.715), (-0.17, 0.68), (-0.34, 0.53), (-0.41, 0.28)]
        silhouette(b, 'roc', P, (0, HA - 0.01, -0.285), X, UP, 1.0, 0.13, R * 1.02)
        signe(b, 1, 'serpent', (0.0, HA + 0.335, -0.2185), Z, 0.60, UP, G)
        # le trépied de fer et la flamme
        c = np.array((0.0, HA, 0.06))
        tournage(b, 'forge', [(0.0, 0.090), (0.075, 0.095), (0.135, 0.135), (0.155, 0.180), (0.165, 0.182), (0.160, 0.170), (0.140, 0.124), (0.080, 0.078), (0.0, 0.072)][::-1], c, UP, 20, FER_CLAIR)
        for k in range(3):
            a = 2 * math.pi * k / 3
            d = np.array((math.sin(a), 0, math.cos(a)))
            tube(b, 'forge', Ch.spline(np.array([c + d * 0.19, c + d * 0.155 + UP * 0.05, c + d * 0.115 + UP * 0.105, c + d * 0.168 + UP * 0.185, c + d * 0.205 + UP * 0.235, c + d * 0.180 + UP * 0.262]), 16), (0.013, 0.012, 0.009, 0.005), 7, tint=FER)
        charbon(b, c + UP * 0.105, 0.115, rng, 16, (0.30, 0.32, 0.36), (0.022, 0.040), 'roc', 0.03)
        flamme_pale(b, c + UP * 0.135, 0.44, 2.6)
        for sx in (-1, 1):
            cierges(b, (sx * 0.76, HA, -0.06), rng, 6, 0.135, None, (0.06, 0.27))
        for x, z in ((-0.30, 0.27), (-0.215, 0.305), (0.27, 0.285)):
            jeton(b, (x, HA + 0.001, z))
        corne(b, (0.42, HA + 0.036, 0.20), unit((1, 0.05, 0.25)), 0.28, 0.032, UP, cercle=('laiton', ARGENT))
        bol(b, (-0.47, HA, 0.18), 0.082, 0.060, 'acier', (0.66, 0.68, 0.72), soupe=(0.42, 0.52, 0.62))
        for x, y, z in ((-1.12, 0, 0.30), (1.14, 0, 0.22)):                                                                # d'autres cierges, au sol
            cierges(b, (x, y, z), rng, 5, 0.12, None, (0.05, 0.22), 0)

    def banc(b):
        buche(b, (-LB, 0.275, 0.0), (LB, 0.275, 0.0), 0.155, rng, 1, tint=(0.62, 0.58, 0.56), cotes=13)                     # un tronc fendu
        planche(b, 'chene', (-LB - 0.01, HB, 0.0), (LB + 0.01, HB, 0.0), 0.40, 0.085, UP, tints(rng, CH * 1.18, 0.03), 0.020, rng)
        frise(b, 1, 'entailles', (-LB + 0.10, HB - 0.040, 0.2025), (LB - 0.10, HB - 0.040, 0.2025), Z, 0.055, GRAVE[1])
        frise(b, 1, 'entailles', (LB - 0.10, HB - 0.040, -0.2025), (-LB + 0.10, HB - 0.040, -0.2025), -Z, 0.055, GRAVE[1])
        for sx in (-1, 1):
            Q = [(-0.25, 0.0), (0.25, 0.0), (0.235, 0.12), (0.17, 0.24), (0.215, 0.40), (0.225, 0.62), (0.13, 0.74), (0.0, 0.785), (-0.13, 0.74), (-0.225, 0.62), (-0.215, 0.40), (-0.17, 0.24), (-0.235, 0.12)]
            silhouette(b, 'chene', Q, (sx * (LB - 0.085), 0, 0), -Z * sx, UP, 1.0, 0.085, CH)
            signe(b, 1, 'betes', (sx * (LB - 0.0405), 0.545, 0), X * sx, 0.34, UP, G)
            frise(b, 1, 'runes', (sx * (LB - 0.0405), 0.10, 0.17 * sx), (sx * (LB - 0.0405), 0.10, -0.17 * sx), X * sx, 0.075, GRAVE[1])
        peau(b, [np.array((0.16, HB + 0.012, z)) for z in (-0.17, 0.0, 0.17)], [UP] * 3, 0.62, (0.90, 0.88, 0.88), (0.54, 0.52, 0.55), rng, 13, 20, pattes=0.09, tombe=1.35, queue=False)
    monter(e, autel, banc)


def soleil_levant(e):
    """L'autel du soleil : arcature de pierre blanche, nappe, devant d'autel rouge, triptyque doré, lampe à la flamme pâle."""
    rng = e.rng
    choeur(e, 2)
    K, BO, S, R = np.array((0.78, 0.75, 0.71)), np.asarray(MIEL) * (0.90, 0.84, 0.78), np.array((0.62, 0.47, 0.37)), np.array((0.60, 0.10, 0.11))

    def autel(b):
        block(b, 'taille', (0, 0.05, 0), (1.96, 0.10, 0.78), K, None, 0.014, 0.002, rng, 0.2)
        block(b, 'taille', (0, 0.125, 0), (1.86, 0.05, 0.70), K * 1.04, None, 0.020, 0.002, rng, 0.2)
        block(b, 'taille', (0, 0.47, -0.02), (1.76, 0.68, 0.52), K * 0.92, None, 0.006)
        zf, n, p = 0.2405, 5, 1.72 / 5
        for k in range(n):                                                                                                 # l'arcature : cinq niches peintes, un signe d'or dans chacune
            x = -0.86 + p * (k + 0.5)
            q = np.linspace(-1, 1, 15)
            ogive = [(x + (p / 2 - 0.034) * t, 0.565 + 0.135 * (1 - abs(t) ** 1.7)) for t in q]
            fond = [(x - p / 2 + 0.034, 0.17), (x + p / 2 - 0.034, 0.17)] + ogive[::-1]
            silhouette(b, 'crepi', fond, (0, 0, zf + 0.001), X, UP, 1.0, 0.006, (0.24, 0.36, 0.56) if k % 2 else (0.56, 0.12, 0.12))
            poutre(b, 'taille', np.array([(a, y + 0.012, zf + 0.030) for a, y in ogive]), None, 0.050, 0.050, Z, K * 1.05, 0.010)
            signe(b, 2, ('tour', 'cles', 'soleil', 'balance', 'tour')[k], (x, 0.40, zf + 0.0065), Z, 0.25, UP, DORE)
        for k in range(n + 1):
            colonne(b, (-0.86 + p * k, 0.15, zf + 0.045), 0.43, 0.024, rng, 'taille', K * 1.08, 12, 0.0, 'simple', 0.04, None)
        block(b, 'taille', (0, 0.785, 0.0), (1.84, 0.07, 0.68), K * 1.04, None, 0.014, 0.002, rng, 0.2)
        block(b, 'taille', (0, HA - 0.065, 0), (2 * LA, 0.13, 2 * PA), K * 1.08, None, 0.020, 0.002, rng, 0.2)
        # la nappe blanche, le chemin rouge et or
        def drap(x0, x1, y, tombe, mat, tint, d, ondes=0.0, frange=None):
            u = np.linspace(x0, x1, 25)
            z_ = np.array([-PA - 0.004, -0.2, 0.0, 0.2, PA - 0.01, PA + d * 0.7, PA + d, PA + d, PA + d, PA + d])
            y_ = np.array([y, y, y, y, y, y - 0.006, y - 0.022, y - tombe * 0.45, y - tombe * 0.75, y - tombe])
            P = np.stack([np.stack([np.full(10, x), y_ - 0.0, z_ + np.where(np.arange(10) > 5, ondes * (0.5 + 0.5 * math.sin(x * 24)) * np.linspace(0, 1, 10), 0)], 1) for x in u])
            toile(b, P, mat, tint)
            tube(b, 'dorure', P[:, -1] + (0, 0, 0.002), 0.007, 6, tint=OR)
            if frange:
                for x in np.linspace(x0 + 0.01, x1 - 0.01, int((x1 - x0) / 0.032)):
                    tournage(b, 'laine', [(0.004, 0.0), (0.008, -0.010), (0.009, -0.045), (0.0, -0.046)][::-1], (x, y - tombe, PA + d + ondes * (0.5 + 0.5 * math.sin(x * 24))), UP, 6, frange)
            return P
        drap(-LA + 0.07, LA - 0.07, HA + 0.004, 0.115, 'toile', (0.80, 0.80, 0.80), 0.012, 0.010)
        drap(-0.27, 0.27, HA + 0.008, 0.62, 'brocart', R, 0.030, 0.0, (0.86, 0.66, 0.30))
        signe(b, 2, 'soleil', (0.0, 0.620, PA + 0.0325), Z, 0.44, UP, DORE)
        frise(b, 2, 'losanges', (-0.255, 0.385, PA + 0.0325), (0.255, 0.385, PA + 0.0325), Z, 0.060, DORE)
        # le triptyque : le soleil au milieu, la tour et les clés sur les volets
        def volet(at, large, haut, cap, motif, taille, champ):
            o = Bag()
            t = np.linspace(-1, 1, 17)
            h = lambda k: haut - 0.20 * large / 0.62 * 1.5 * abs(k) ** 1.6 * 0.8
            c = [(-large / 2, 0.0), (large / 2, 0.0)] + [(large / 2 * k, h(k)) for k in t[::-1]]
            silhouette(o, 'chene', c, (0, 0, 0), X, UP, 1.0, 0.040, BO * 0.9)
            silhouette(o, 'lisse', [(x * 0.90, y * 0.94 + 0.025) for x, y in c], (0, 0, 0.018), X, UP, 1.0, 0.010, champ)
            q = np.array([(x * 0.955, y * 0.975 + 0.010, 0.022) for x, y in c + c[:1]])
            poutre(o, 'dorure', q, None, 0.030, 0.026, Z, OR, 0.008)
            if motif == 'soleil':
                soleil(o, (0, haut * 0.53, 0.040), Z, taille / 2, 'dorure', OR, 16, 0.05)
                for k in range(9):
                    a = math.pi * (0.10 + 0.80 * k / 8)
                    boule(o, 'dorure', (-math.cos(a) * large * 0.37, haut * 0.53 + math.sin(a) * large * 0.42, 0.026), 0.010, OR, 7, 4, 0.5, Z)
            else:
                signe(o, 2, motif, (0, haut * 0.48, 0.0245), Z, taille, UP, DORE)
            for x, y in ((0.0, haut), (-large / 2, h(1)), (large / 2, h(1))):
                tournage(o, 'dorure', [(0.017, -0.01), (0.020, 0.0), (0.010, 0.016), (0.017, 0.034), (0.008, 0.060), (0.0, 0.074)], (x, y, 0.0), UP, 9, OR)
            b.merge(o, at, cap)
        block(b, 'chene', (0, HA + 0.040, -0.265), (0.74, 0.064, 0.15), BO, None, 0.010, 0.001, rng, 0.2)
        frise(b, 2, 'quatrefeuilles', (-0.35, HA + 0.040, -0.1885), (0.35, HA + 0.040, -0.1885), Z, 0.050, DORE)
        volet((0, HA + 0.072, -0.275), 0.62, 0.80, 0, 'soleil', 0.44, (0.22, 0.34, 0.58))
        for sx in (-1, 1):
            volet((sx * (0.315 + 0.142), HA + 0.012, -0.275 + 0.075), 0.30, 0.64, -sx * 28, 'tour' if sx < 0 else 'cles', 0.24, (0.56, 0.11, 0.11))
        # la lampe : une coupe de laiton sur son pied, la flamme pâle
        c = np.array((0.0, HA + 0.010, 0.05))
        tournage(b, 'dorure', [(0.0, 0.0), (0.085, 0.0), (0.090, 0.010), (0.040, 0.026), (0.018, 0.045), (0.024, 0.070), (0.016, 0.095), (0.040, 0.112), (0.110, 0.135), (0.128, 0.165), (0.118, 0.165), (0.098, 0.142), (0.0, 0.128)], c, UP, 22, OR)
        for k in range(8):
            a = 2 * math.pi * k / 8
            block(b, 'dorure', c + (math.sin(a) * 0.123, 0.177, math.cos(a) * 0.123), (0.036, 0.026, 0.012), OR, turn(math.degrees(a)), 0.002)
        flamme_pale(b, c + UP * 0.140, 0.38, 2.4)
        for sx in (-1, 1):                                                                                                 # les grands chandeliers
            for x, h in ((0.60, 0.30), (0.83, 0.42)):
                q = np.array((sx * x, HA + 0.008, 0.02 - 0.05 * (x > 0.7)))
                tournage(b, 'dorure', [(0.0, 0.0), (0.066, 0.0), (0.070, 0.010), (0.028, 0.030), (0.013, 0.050), (0.024, h * 0.30), (0.012, h * 0.40), (0.014, h * 0.78), (0.026, h * 0.84), (0.012, h * 0.90), (0.046, h * 0.98), (0.048, h), (0.0, h * 0.985)], q, UP, 16, OR)
                bougie(b, q + UP * h, 0.18, 0.019, pied=False, lumiere=x > 0.7)
        livre_ouvert(b, (0.40, HA + 0.012, 0.19), -14, R * 0.8)
        for x, z in ((-0.45, 0.24), (-0.375, 0.275), (-0.46, 0.315)):
            jeton(b, (x, HA + 0.012, z), mat='dorure', tint=OR)

    def banc(b):
        for sx in (-1, 1):
            Q = [(-0.27, 0.0), (0.26, 0.0), (0.26, 0.07), (0.225, 0.10), (0.225, 0.50), (0.255, 0.60), (0.20, 0.68), (0.06, 0.70), (-0.06, 0.84), (-0.10, 1.00), (-0.18, 1.07), (-0.27, 1.00)]
            silhouette(b, 'chene', [(-x * sx, y) for x, y in Q], (sx * (LB - 0.030), 0, 0), -Z * sx, UP, 1.0, 0.060, BO)
            M_ = Mur((sx * LB, 0, 0.225 if sx > 0 else -0.27), (sx * LB, 0, -0.27 if sx > 0 else 0.225), 0.7)
            panneau(b, M_, 0.035, 0.455, 0.10, 0.62, 0.0, rng, BO * 1.04, 0.050, 0.020, champ=S)
            signe(b, 2, 'soleil', (sx * (LB + 0.0175), 0.36, -0.022), X * sx, 0.24, UP, DORE)
            tournage(b, 'chene', [(0.030, -0.02), (0.034, 0.0), (0.018, 0.02), (0.040, 0.050), (0.042, 0.080), (0.018, 0.120), (0.0, 0.140)], (sx * (LB - 0.030), 1.05, -0.180), UP, 12, BO * 1.1, rng)
        block(b, 'chene', (0, HB - 0.115, 0.005), (2 * LB - 0.12, 0.030, 0.40), BO, None, 0.006)
        block(b, 'chene', (0, HB - 0.18, 0.195), (2 * LB - 0.12, 0.12, 0.028), BO * 0.95, None, 0.006)
        frise(b, 2, 'arcs', (-LB + 0.07, HB - 0.178, 0.2105), (LB - 0.07, HB - 0.178, 0.2105), Z, 0.085, DORE)
        coussin(b, (-0.425, HB - 0.100, 0.015), 0.82, 0.40, 0.100, R, 'laine', ('laiton', OR))
        coussin(b, (0.425, HB - 0.100, 0.015), 0.82, 0.40, 0.100, R, 'laine', ('laiton', OR))
        for sg, z in ((1, -0.188), (-1, -0.212)):                                                                          # le dossier, des deux côtés
            m_ = Mur((-LB + 0.06, 0, z), (LB - 0.06, 0, z), 1.0) if sg > 0 else Mur((LB - 0.06, 0, z), (-LB + 0.06, 0, z), 1.0)
            for k in range(3):
                panneau(b, m_, m_.long * k / 3 + 0.004, m_.long * (k + 1) / 3 - 0.004, 0.42 if sg > 0 else 0.10, 0.90, 0.0, rng, BO, 0.055, 0.022, champ=S)
        block(b, 'chene', (0, 0.925, -0.200), (2 * LB - 0.10, 0.050, 0.085), BO * 1.06, None, 0.014, 0.001, rng, 0.2)
    monter(e, autel, banc)


def livre_ouvert(b, at, cap, couverture):
    """Un gros livre ouvert, ses pages qui se bombent, son signet."""
    o = Bag()
    u = np.linspace(0, 1, 9)
    for sx in (-1, 1):
        x = sx * (0.004 + 0.150 * u)
        y = 0.014 + 0.030 * np.sin(np.clip(u * 1.15, 0, 1) * math.pi * 0.62) * (1 - 0.45 * u)
        P = np.stack([np.stack([x, y, np.full(9, z)], 1) for z in (-0.115, 0.115)], 1)
        N = np.broadcast_to(UP, P.shape)
        grid(o, 'lisse', P, P[..., [0, 2]] / 0.4, np.broadcast_to(np.array((0.90, 0.86, 0.76)), P.shape), N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), UP) < 0)
        for z in np.linspace(-0.085, 0.085, 9):
            l = 0.040 + 0.085 * (0.7 + 0.3 * math.sin(z * 173))
            q0 = np.interp((0.030, 0.030 + l), np.abs(x), y) + 0.0012
            quad(o, 'goudron', (sx * 0.030, q0[0], z + 0.0022), (sx * (0.030 + l), q0[1], z + 0.0022), (sx * (0.030 + l), q0[1], z - 0.0022), (sx * 0.030, q0[0], z - 0.0022), (0.34, 0.28, 0.26), two=True)
        block(o, 'lisse', (sx * 0.078, 0.010, 0), (0.150, 0.016, 0.228), (0.80, 0.76, 0.66), None, 0.002)
        block(o, 'basane', (sx * 0.082, 0.003, 0), (0.166, 0.006, 0.250), couverture, None, 0.002)
    tube(o, 'laine', [(0.0, 0.020, -0.10), (0.006, 0.030, 0.0), (0.0, 0.022, 0.125), (0.012, 0.004, 0.175)], 0.005, 5, tint=(0.62, 0.10, 0.11))
    return b.merge(o, at, cap)


def benitier(b, at, large, rng, dehors=(1.0, 1.0, 0.98), dedans=(0.94, 0.98, 0.98), plis=9):
    """Un bénitier géant : une coquille à grands plis, ouverte vers le haut, sa charnière au fond."""
    n, k = 109, 15
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, n), np.linspace(0, 1, k), indexing='ij')
    avant = 0.30 + 0.70 * (0.5 + 0.5 * np.cos(u)) ** 0.8                                                                   # u = 0 : devant
    pli = np.cos(u * plis) * avant
    r = v ** 0.80 * (1 + 0.085 * pli * v ** 2)
    P0 = np.stack([np.sin(u) * r * large / 2, large * 0.36 * v ** 2.1 * (1 + 0.23 * pli * v ** 1.5) * (0.90 + 0.10 * np.cos(u)), np.cos(u) * r * large * 0.36], -1)
    N = unit(np.cross(np.gradient(P0, axis=1), np.gradient(P0, axis=0)))
    N = np.where(N[..., 1:2] < 0, -N, N)
    N[:, 0] = UP
    ep = 0.020 * large / 0.6
    for sg, tint in ((1, dedans), (-1, dehors)):
        P = P0 + (N * ep * 0.5 * sg)
        P[:, -1] = P0[:, -1]
        stries = 0.86 + 0.14 * np.sin(v * (46 if sg < 0 else 20))
        c = np.asarray(tint, float) * (stries * (0.90 + 0.10 * pli))[..., None]
        if sg > 0:
            c = c * mix(np.array((0.72, 0.90, 0.92)), np.ones(3), np.clip(v * 1.5, 0, 1)[..., None])
        flip = np.dot(np.cross(P[30, 8] - P[30, 7], P[31, 7] - P[30, 7]), N[30, 7] * sg) < 0
        n_ = N if sg > 0 else unit(-N * 0.55 + unit(P0 * (1, 0, 1) + 1e-6) * 0.75 + UP * 0.25)                              # le dehors pris un peu de face : il resterait noir
        grid(b, 'glacis', P + np.asarray(at, float), np.stack([u * 0.6, v * 0.8], -1), np.clip(c, 0, 1), n_, flip)
    tube(b, 'glacis', P0[:, -1] + np.asarray(at, float), 0.011 * large / 0.6, 6, tint=(0.95, 0.96, 0.94), caps=False)
    return P0 + np.asarray(at, float)


def corail(b, at, k, rng, tint=(0.74, 0.30, 0.26)):
    """Une branche de corail."""
    def pousse(p, d, l, r, n):
        q = p + d * l
        tube(b, 'os', Ch.spline(np.array([p, (p + q) / 2 + rng.normal(0, l * 0.10, 3), q]), 6), (r, r * 0.72), 6, tint=tints(rng, tint, 0.05))
        if n:
            for _ in range(2 if n > 1 else rng.integers(2, 4)):
                pousse(q, unit(d + rng.normal(0, 0.55, 3) * (1, 0.5, 0.6) + UP * 0.15), l * rng.uniform(0.62, 0.84), r * 0.72, n - 1)
    for _ in range(3):
        pousse(np.asarray(at, float), unit(np.array((rng.uniform(-0.7, 0.7), 1, rng.uniform(-0.3, 0.3)))), k * 0.34, k * 0.050, 3)
    return b


def etrave(e):
    """L'autel des gens de mer : une étrave sous un plateau de pont, le bénitier géant où dort la flamme, l'arche d'os et son navire votif."""
    rng = e.rng
    choeur(e, 3)
    BL, BOIS, OS_ = np.array((0.88, 0.90, 0.90)), np.array((0.80, 0.79, 0.76)), np.array((0.88, 0.91, 0.96))
    SAR = np.array((0.42, 0.57, 0.61))

    def autel(b):
        def S(t, f):                                                                                                       # un flanc, du tableau (t = 0, à droite) à l'étrave (t = 1, devant au milieu)
            t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
            a = f * math.pi / 2
            bas = 0.05 + 0.30 * (1 - t) ** 1.15                                                                             # la quille est au milieu, les flancs remontent
            y = bas + (0.835 - bas) * (1 - np.sin(a) ** 1.25)
            g = np.cos(a) ** 0.62
            x = 0.93 * (1 - t ** 1.7) * (0.16 + 0.84 * g)
            z = -0.31 + 0.655 * np.sin(np.clip(t, 0, 1) * math.pi / 2) ** 0.80 * (0.30 + 0.70 * g ** (0.45 + 0.9 * (1 - t)))
            return np.stack([x, y, z], -1)
        o = Bag()
        bordage(o, 'blanc', S, 7, [SAR, BL, BL, BL * 0.97, BL * 0.95, SAR * 1.06, SAR], rng, 24, 0.016, 0.9, dedans=(0.62, 0.60, 0.56), spread=0.05, cotes=(1,))
        b.merge(o)
        q = Bag()
        q.merge(o, matrix=np.diag((-1.0, 1.0, 1.0)))
        b.merge(q)
        et = np.array([S(np.array((1.0,)), np.array((f,)))[0] * (0, 1, 1) + (0, 0, 0.018) for f in np.linspace(1.0, 0.0, 9)])
        poutre(b, 'bois', Ch.spline(et, 20), None, 0.080, 0.075, X, tints(rng, BOIS, 0.03), 0.014, rng)
        block(b, 'bois', (0, 0.40, -0.31), (1.70, 0.76, 0.05), BOIS * 0.75, None, 0.006)
        t = np.linspace(0.0, 1.0, 26)
        for sg in (-1, 1):
            cord(b, (S(t, 0 * t + 0.155) + unit((0.4, 0, 1)) * 0.020) * (sg, 1, 1), 0.013, 6, 0.95)
        poutre(b, 'bois', (0, 0.045, 0.30), (0, 0.045, -0.36), 0.11, 0.09, UP, tints(rng, BOIS * 0.8, 0.03), 0.012, rng)         # la quille, et les deux bers qui tiennent la coque
        for sg in (-1, 1):
            silhouette(b, 'bois', [(-0.33, 0.0), (0.12, 0.0), (0.12, 0.05), (0.02, 0.30), (-0.10, 0.44), (-0.33, 0.46)], (sg * 0.62, 0, 0), -Z * -1, UP, 1.0, 0.09, BOIS * 0.72)
        # le plateau
        for k, z in enumerate((-0.30, -0.10, 0.10, 0.30)):
            planche(b, 'chene', (-LA + 0.02, HA, z), (LA - 0.02, HA, z), 0.192, 0.075, UP, tints(rng, BOIS * 1.02, 0.05), 0.006, rng)
        block(b, 'goudron', (0, HA - 0.050, 0), (2 * LA - 0.08, 0.060, 2 * PA - 0.04), (0.30, 0.30, 0.32), None, 0.002)
        c = np.array([(-LA + 0.005, -PA + 0.03), (-LA + 0.005, PA - 0.03), (-LA + 0.03, PA - 0.005), (LA - 0.03, PA - 0.005), (LA - 0.005, PA - 0.03), (LA - 0.005, -PA + 0.03)])
        cord(b, np.stack([c[:, 0], np.full(6, HA - 0.040), c[:, 1]], 1), 0.024, 8, 0.95)
        # le chemin de toile, le bénitier et sa flamme
        z_ = np.concatenate([np.linspace(-0.36, 0.385, 9), [0.425, 0.442, 0.446, 0.448, 0.450]])
        y_ = np.concatenate([np.full(9, HA + 0.005), [HA - 0.004, HA - 0.030, HA - 0.12, HA - 0.22, HA - 0.30]])
        P = np.stack([np.stack([np.full(14, x), y_, z_ + 0.012 * math.sin(x * 21) * np.linspace(0, 1, 14)], 1) for x in np.linspace(-0.36, 0.36, 19)])
        toile(b, P, 'toile', (0.74, 0.77, 0.78))
        frise_sur(b, 3, 'vagues', np.stack([P[:, 10] * 0.55 + P[:, 11] * 0.45, P[:, 12], P[:, 13]], 1) + Z * 0.007, (0.86, 0.98, 1.0))
        tube(b, 'corde', P[:, -1], 0.008, 6, tint=(0.36, 0.52, 0.60))
        benitier(b, (0, HA + 0.012, 0.03), 0.66, rng)
        flamme_pale(b, (0, HA + 0.055, 0.03), 0.50, 1.3)
        for k in range(9):                                                                                                 # des perles autour de la flamme
            a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
            boule(b, 'glacis', (math.sin(a) * 0.115, HA + 0.050, 0.03 + math.cos(a) * 0.085), rng.uniform(0.011, 0.016), (0.95, 0.96, 0.98), 9, 6)
        # l'arche d'os, le navire votif, les flotteurs
        for sg in (-1, 1):
            c = Ch.spline(np.array([(sg * 1.06, -0.02, -0.33), (sg * 1.13, 0.75, -0.34), (sg * 1.02, 1.40, -0.33), (sg * 0.66, 1.98, -0.32), (sg * 0.26, 2.28, -0.31), (-sg * 0.05, 2.38, -0.31 + 0.02 * sg)]), 30)
            os_courbe(b, c, np.interp(np.linspace(0, 1, 30), (0, 0.10, 0.5, 0.85, 1), (0.078, 0.060, 0.050, 0.034, 0.015)), rng, 0.70, 12, 30, tint=tints(rng, OS_, 0.03))
            ligature(b, c[12], c[13] - c[11], 0.056, 0.06, 0.010, (0.80, 0.78, 0.72))
            cord(b, [c[17] + (0, 0.03, 0.02), c[17] + (0, 0.0, 0.07), c[17] + (0, -0.08, 0.09)], 0.007, 6, 0.92)
            q = lampe(3, 1.15, rng)
            for l in q.lights:
                l[5] = l[5] * 0.45
            b.merge(q, c[17] + (0, -0.08, 0.09))
        ligature(b, (0, 2.36, -0.31), X, 0.042, 0.09, 0.010, (0.80, 0.78, 0.72))
        n_ = nef(rng, 0.62, mats=3)
        b.merge(n_, (-0.03, 1.60, -0.29), -14)
        for x in (-0.21, 0.19):
            cord(b, [(x, 1.755, -0.29 + 0.25 * x), (x * 0.25, 2.33, -0.30)], 0.006, 5, 0.92)
        # sur le plateau : bougies dans des coquilles, corail, étoiles, flotteur
        for x, z, h in ((-0.62, 0.20, 0.10), (0.60, 0.22, 0.12), (0.84, 0.02, 0.07), (-0.86, 0.04, 0.12)):
            coquille(b, (x, HA + 0.004, z), UP, 0.125, -Z, (0.92, 0.84, 0.76), True)
            bougie(b, (x, HA + 0.026, z - 0.004), h, 0.021, pied=False, lumiere=abs(x) > 0.7)
        corail(b, (-0.60, HA, -0.17), 0.36, rng, (0.68, 0.38, 0.33))
        corail(b, (0.68, HA, -0.20), 0.28, rng, (0.86, 0.84, 0.80))
        etoile(b, (0.42, HA + 0.004, 0.31), 0.062, 25)
        etoile(b, (-0.44, HA + 0.004, 0.31), 0.050, 70, tint=(0.80, 0.55, 0.36))
        for x, z in ((0.79, 0.26), (0.72, 0.31), (0.86, 0.30)):
            jeton(b, (x, HA + 0.001, z), mat='laiton', tint=np.asarray(BRONZE) * 1.3)

    def banc(b):
        def flanc(x, sg):
            Q = [(-0.23, 0.0), (0.21, 0.0), (0.235, 0.22), (0.235, 0.42), (0.20, 0.53), (0.13, 0.50), (0.05, 0.47), (-0.08, 0.53), (-0.17, 0.72), (-0.245, 0.90), (-0.30, 0.90), (-0.275, 0.55), (-0.245, 0.25)]
            silhouette(b, 'bois', [(-q * sg, y) for q, y in Q], (x, 0, 0), -Z * sg, UP, 1.0, 0.055, BOIS)
        for sg in (-1, 1):
            flanc(sg * (LB - 0.030), sg)
            signe(b, 3, 'ancre', (sg * (LB - 0.0015), 0.25, 0.0), X * sg, 0.27, UP, (0.22, 0.38, 0.48))
            cord(b, Ch.spline(np.array([(sg * (LB - 0.03), 0.880, -0.268), (sg * (LB - 0.03), 0.70, -0.150), (sg * (LB - 0.03), 0.565, -0.03), (sg * (LB - 0.03), 0.560, 0.14), (sg * (LB - 0.03), 0.520, 0.215)]), 14), 0.013, 7, 0.95)
        for k, z in enumerate((-0.135, 0.015, 0.165)):
            planche(b, 'bois', (-LB + 0.055, HB, z), (LB - 0.055, HB, z), 0.144, 0.040, UP, tints(rng, BOIS * 1.04, 0.05), 0.010, rng)
        for k in range(3):                                                                                                 # le dossier à clins, un peu couché
            y0, y1 = 0.485 + 0.140 * k, 0.485 + 0.140 * (k + 1) + 0.020
            zz = lambda y: -0.205 - 0.075 * (y - 0.45) / 0.45
            n_ = unit((0, 0.17, 1))
            a = np.array((0, (y0 + y1) / 2, zz((y0 + y1) / 2) + 0.012 * (k % 2 == 0)))
            planche(b, 'blanc', a + (-LB + 0.055, 0, 0.011), a + (LB - 0.055, 0, 0.011), 0.158, 0.022, n_, tints(rng, (SAR, BL, SAR)[k], 0.04), 0.006, rng)
        frise(b, 3, 'vagues', (-LB + 0.12, 0.705, zz(0.705) + 0.0265), (LB - 0.12, 0.705, zz(0.705) + 0.0265), unit((0, 0.17, 1)), 0.100, (0.86, 0.98, 1.0))
        cord(b, [(-LB + 0.04, 0.925, zz(0.925) + 0.006), (0, 0.930, zz(0.93) + 0.006), (LB - 0.04, 0.925, zz(0.925) + 0.006)], 0.020, 8, 0.95)
        coussin(b, (0.38, HB + 0.004, 0.01), 0.64, 0.42, 0.080, (0.36, 0.48, 0.57), 'laine', 'corde')
        poutre(b, 'bois', (-LB + 0.05, 0.16, 0.0), (LB - 0.05, 0.16, 0.0), 0.055, 0.075, UP, BOIS * 0.9, 0.010, rng)
    monter(e, autel, banc)


CHOIX = {'numero': 98, 'element': "L'autel et les bancs d'église", 'boite': (2.0, 0.95, 0.8), 'choix': {
    1: {'titre': "L'autel des pierres levées", 'texte': "dalle de lande, corbeau gravé, stèle au serpent ; bancs de troncs fendus, peau de mouton", 'fait': pierres},
    2: {'titre': "L'autel du soleil", 'texte': "arcature de pierre blanche, nappe brodée, triptyque doré ; bancs à dossier et coussins", 'fait': soleil_levant},
    3: {'titre': "L'autel des gens de mer", 'texte': "une étrave sous un pont, la flamme dans un bénitier géant, arche d'os et navire votif", 'fait': etrave}}}
V = {'creux': [-9.2, 8.8, -0.3, 5.8]}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'autel', 'cap': 28, 'plongee': 18}, 'groupe': [('r0_0', 0.6), ('r1_0', 0.4)], 'rangs': [
    (900, [vue((-2.35, 1.10, 0.98), 1.42, 1.00, 24, 9, **V), vue((-2.35, 1.10, 0.98), 1.42, 1.00, -26, 8, nuit=1, clarte=1.8, **V)]),
    (760, [vue((2.50, 0.62, 1.15), 1.06, 1.62, 8, 16, **V), vue((-2.35, 1.22, 1.0), 0.66, 0.90, 10, 16, **V)]),
    (620, [vue((-2.35, 0.52, 1.35), 0.60, 1.00, -14, 8, **V), vue((1.60, 0.62, 1.2), 0.62, 0.95, 34, 12, **V)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
