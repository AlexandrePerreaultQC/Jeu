"""117. Le camp de bandits (« bandit_camp », trois par île) : 14 x 13 m à ciel ouvert, l'entrée large de 4.4 m vers +z. Pleins dans le jeu : une palissade de 2.2 m
qui laisse trois brèches, trois tentes, un mât de 6 m à gauche de l'entrée, le feu, le coffre, deux caisses, un tonneau. Rien d'autre ne barre le passage :
le reste est plus bas que 20 cm, plus haut que 2.2 m ou contre ces blocs. python e117_bandits.py <dossier> [choix] [brouillon]"""
import sys

from camp import *  # noqa: F401,F403
from e92_lanternes import reverbere_2
from e103_manoir import ancre_marine
from e113_tour import panier_a_feu
from sacre import BLEUS as BLEUS_, MERS as VERTS_, ORS as ORS_, ROUGES as ROUGES_

DEVANT_G, DEVANT_D = Mur((-7.0, 0, 6.325), (-2.22, 0, 6.325), 2.2), Mur((2.22, 0, 6.325), (7.0, 0, 6.325), 2.2)            # vus de dehors, de gauche à droite
DROITE, DROITE_AVANT = Mur((6.825, 0, 2.4), (6.825, 0, -6.5), 2.2), Mur((6.825, 0, 6.15), (6.825, 0, 4.6), 1.6)
FOND, GAUCHE, GAUCHE_FOND = Mur((6.65, 0, -6.325), (-4.0, 0, -6.325), 2.2), Mur((-6.825, 0, -2.2), (-6.825, 0, 6.15), 2.2), Mur((-6.825, 0, -6.5), (-6.825, 0, -5.0), 1.3)
ENCEINTE = (DEVANT_G, DEVANT_D, DROITE, DROITE_AVANT, FOND, GAUCHE, GAUCHE_FOND)
MAT, BORNE = np.array((-2.35, 0, 6.35)), np.array((2.42, 0, 6.33))                          # les deux montants de l'entrée ; le mât, lui, est dans le jeu
TENTES = (((-5.15, 0, 0.20), 0, 1.22, 1.56), ((5.20, 0, -1.80), 0, 1.17, 1.56), ((-2.00, 0, -4.80), 90, 1.07, 1.56))       # place, cap, demi-largeur, demi-longueur
FEU_, COFFRE, CAISSE_G, CAISSE_D, TONNEAU = (np.array(q, float) for q in ((2.5, 0, 0.9), (2.4, 0, -5.95), (-6.42, 0, 3.4), (5.6, 0, 3.6), (4.3, 0, -5.95)))
REGARD = unit((0.44, 0, 0.90))


def parties(e):
    return [e.partie(k) for k in ('sol', 'enceinte', 'entree', 'tentes', 'feu', 'camp', 'plantes')]


def dedans_de(m):
    """L'autre face du même mur."""
    return Mur(m.b, m.a, m.haut)


def herbes(p, rng, cases=(4, 0, 3), haut=(0.24, 0.50), tint=(0.86, 0.94, 0.78), pas=0.75):
    """Des touffes au pied de l'enceinte, dehors."""
    for m in ENCEINTE:
        for s in np.arange(0.3, m.long, pas):
            if rng.random() < 0.72:
                q = m.at(s + rng.normal(0, 0.2), 0, rng.uniform(0.28, 0.50))
                touffes(p, rng, ((q[0], q[2], int(rng.integers(2, 5))),), cases, haut, tint)


# --- 1. Le repaire aux crânes ----------------------------------------------------------------------------------------------------

def cranes(e):
    rng = e.rng
    s, m, g, t, f, c, p = parties(e)
    CH, SANG, CENDRE = np.asarray(FUME) * 1.30, np.array((0.60, 0.30, 0.27)), np.array((0.40, 0.40, 0.44))
    ECO, NOIRCI, OS_ = np.array((0.95, 0.91, 0.89)), np.array((0.38, 0.35, 0.34)), np.asarray(IVOIRE) * (0.90, 0.89, 0.86)
    terre_battue(s, 0.0, 0.0, 6.9, 6.6, rng, (0.76, 0.72, 0.68), 0.018)
    terre_battue(s, 0.1, 7.6, 1.9, 2.0, rng, (0.80, 0.77, 0.73), 0.016)
    # --- la palissade : des pieux durcis au feu, d'autres en travers, des crânes sur les pointes, des ronces au pied
    for mur in ENCEINTE:
        a, z = mur.at(0.10, 0), mur.at(mur.long - 0.10, 0)
        pieux = palissade(m, a, z, mur.haut - 0.05, rng, ECO, NOIRCI, (0.080, 0.112), 0.32, (0.26, 0.74), -mur.n, un_sur=5, pointe=0.40)
        for q in np.arange(0.70, mur.long - 0.4, 1.30):
            h = mur.haut * 0.62
            pieu(m, mur.at(q, h, -0.16), 1.15, 0.050, rng, ECO, NOIRCI, (mur.n[0] * 0.50 + mur.d[0] * rng.normal(0, 0.12), mur.n[2] * 0.50 + mur.d[2] * rng.normal(0, 0.12)), 0.26)
        for i, (q, r) in enumerate(pieux[3::9]):
            sculpture(m, 'crane', 'os', mur.at(0.10 + q, mur.haut + 0.10, -0.10), unit(mur.n + UP * -0.12 + mur.d * rng.normal(0, 0.35)), UP, 0.36, tints(rng, OS_, 0.05), 1500, creux=0.45)
        ronces(p, mur, 0.3, mur.long - 0.3, rng, int(mur.long * 1.3), 0.95 if mur.haut > 1.5 else 0.7)
    # --- l'entrée : le mât, la borne, deux poutres liées, le grand crâne
    tube(g, 'ecorce', [MAT - UP * 0.1, MAT + UP * 3.0, MAT + UP * 6.05], (0.150, 0.122, 0.085), 11, tint=ECO * 1.05, rng=rng, bump=0.03)
    tube(g, 'ecorce', [BORNE - UP * 0.1, BORNE + UP * 2.2, BORNE + UP * 4.25], (0.165, 0.150, 0.125), 11, tint=ECO, rng=rng, bump=0.03)
    for dz, y in ((0.20, 3.62), (-0.20, 3.60)):
        tube(g, 'ecorce', [(-3.05, y - 0.05, 6.34 + dz), (0, y + 0.10, 6.34 + dz), (3.35, y, 6.34 + dz)], (0.105, 0.092, 0.098), 10, tint=tints(rng, ECO, 0.06), rng=rng, bump=0.04)
    for q in (MAT, BORNE):
        ligature(g, q + UP * 3.62, unit((0.35, 1, 0)), 0.235, 0.30, 0.017, 0.86)
        ligature(g, q + UP * 3.62, unit((-0.35, 1, 0)), 0.240, 0.26, 0.017, 0.82)
    crane_cornu(g, (0.02, 4.10, 6.52), unit((0, -0.86, 0.50)), unit((0, 0.50, 0.86)), 1.36, rng, OS_, grand=1.12)
    for sx in (-1, 1):                                                                      # les liens qui le tiennent, la loque derrière
        cord(g, [(sx * 0.30, 3.72, 6.56), (sx * 0.42, 3.66, 6.36), (sx * 0.34, 3.58, 6.12)], 0.016, 6, 0.86)
    for x0, x1, bas, ton in ((-1.98, -1.18, 2.62, CENDRE), (-1.30, -0.55, 2.86, SANG), (0.55, 1.32, 2.90, SANG), (1.20, 1.98, 2.55, CENDRE)):
        U, V_ = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 11), indexing='ij')
        fin = 1 - 0.22 * np.abs(np.sin(U * 5.2 + x0 * 7)) - 0.10 * np.sin(U * 17 + x1)
        toile(g, np.stack([x0 + (x1 - x0) * U, 3.60 + (bas - 3.60) * V_ * fin, 6.10 + 0.05 * np.sin(U * 9 + V_ * 3) * V_ - 0.02], -1), 'laine', ton)
    for x, l in ((-1.62, 0.95), (-0.92, 0.70), (1.05, 0.72), (1.72, 0.92)):
        pendeloque(g, (x, 3.52, 6.56), l, rng)
    bras = np.array((4.10, 4.12, 6.50))                                                     # la potence et sa cage, par-dessus la palissade
    tube(g, 'ecorce', [BORNE + UP * 4.05 - X * 0.45, bras + X * 0.12], (0.075, 0.055), 9, tint=ECO, rng=rng, bump=0.04)
    tube(g, 'ecorce', [BORNE + UP * 3.10 + X * 0.05, BORNE + UP * 4.02 + X * 0.95], (0.050, 0.044), 8, tint=ECO, rng=rng)
    ligature(g, BORNE + UP * 4.06, unit((0.4, 1, 0)), 0.19, 0.20, 0.015, 0.86)
    chaine(g, bras - UP * 0.04, bras - UP * 0.26, 0.0, 0.052, 0.0072)
    cage(g, bras - UP * 0.22, 0.37, 1.16, rng)
    sculpture(g, 'corbeau', 'laine', BORNE + UP * 4.24, unit((0.3, 0, 1)), UP, 0.0, (0.30, 0.32, 0.38), 1800, taille=3.4, creux=0.55)
    bois_de_cerf(g, MAT + UP * 5.72 + Z * 0.10, 0.92, 24)
    sens = -unit((0.90, 0, -0.44))
    etendard(g, MAT + UP * 5.45 + sens * 0.10, sens, 1.25, 2.35, rng, (0.36, 0.35, 0.38), (4, 'crane', (0.95, 0.90, 0.80), 0.86, 0.36), 'laine', 'dents', bord=(0.013, 'corde', 0.80), bois=('ecorce', ECO), vent=0.22)
    # --- les trois tentes ; celle du chef au fond, sous ses cornes
    cuirs = (((0.78, 0.69, 0.65), (0.60, 0.56, 0.57), (0.92, 0.81, 0.71), (0.68, 0.55, 0.49)), ((0.68, 0.64, 0.65), (0.86, 0.71, 0.61), (0.57, 0.53, 0.54), (0.78, 0.70, 0.64)), ((0.70, 0.41, 0.36), (0.58, 0.54, 0.55), (0.78, 0.49, 0.43), (0.80, 0.69, 0.62)))
    for (at, cap, w, l), tons, motif in zip(TENTES, cuirs, ((4, 'griffes', SANG * 1.15, 0.36), (4, 'griffes', (0.88, 0.84, 0.76), 0.36), (4, 'crane', (0.92, 0.88, 0.78), 0.46))):
        q = tente_de_peaux(rng, w, 1.95, l, tons, ECO, (4, 3), None, (0.76, 0.64, 0.57), (0.72, 0.70, 0.71), (0.42, 0.41, 0.44), motif, lampe_=1, ouvert=1.6, points=0.17)
        t.merge(q, at, cap)
    crane_cornu(t, (-0.42, 2.18, -4.80), unit((0.72, -0.62, 0)), unit((0.62, 0.72, 0)), 0.56, rng, OS_, sorte='taureau', grand=1.35, triangles=2600)
    # --- le feu : la marmite noire sur ses trois perches, les rondins autour
    foyer(f, FEU_, rng, 'roc', (0.56, 0.57, 0.62), 0.50, 10, haut=(0.20, 0.28), flamme=0.74)
    haut = FEU_ + UP * 1.78
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.35
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(f, 'ecorce', [FEU_ + d * 0.70 - UP * 0.05, haut - d * 0.13 + UP * 0.26], (0.040, 0.030), 7, tint=tints(rng, ECO, 0.06), rng=rng, bump=0.05)
    ligature(f, haut, UP, 0.078, 0.14, 0.013, 0.86)
    h = chaudron(f, FEU_ + UP * 0.66, 0.255, 0.30, 'forge', (0.40, 0.40, 0.43), rng, (0.50, 0.42, 0.24))
    chaine(f, haut, h, 0.0, 0.052, 0.0072)
    for (x0, z0), (x1, z1), ton in (((1.05, 1.75), (1.15, 0.20), None), ((3.05, -0.55), (1.75, -0.62), (0.52, 0.49, 0.50)), ((3.95, 0.35), (3.90, 1.75), (0.70, 0.60, 0.54)), ((3.15, 2.42), (1.80, 2.48), None)):
        A, B = np.array((x0, 0.06, z0)), np.array((x1, 0.06, z1))
        grume(c, A, B, 0.135, rng, 'ecorce', ECO, mousse=0.1, courbe=0.0)
        if ton is not None:
            d, w = unit(B - A), np.cross(UP, unit(B - A))
            q = (A + B) / 2 + UP * 0.142
            peau(c, [q + w * 0.25 - UP * 0.04, q + w * 0.10 + UP * 0.015, q - w * 0.10 + UP * 0.015, q - w * 0.25 - UP * 0.04], [UP] * 4, 0.42, ton, np.asarray(ton) * 0.6, rng, 11, 14, pattes=0.05, tombe=0.10, queue=False)
    # --- le butin, les armes pendues, une peau qui sèche
    coffre(c, COFFRE, 1, rng, 0, 1.2, 0.65, 0.80)
    c.merge(tonneau(0.36, 0.95, 18, 'chene', CH, 'fer', rng), TONNEAU)
    couteau(c, TONNEAU + (0.10, 1.13, 0.05), unit((0.12, -1, 0.05)), 0.30)
    chope(c, TONNEAU + (-0.14, 0.95, 0.10), 0.060, 0.15, 'chene', MIEL, ('forge', FER_CLAIR), 140, True, rng)
    for at, w, h, fait in ((CAISSE_G, 0.80, 0.80, 0), (CAISSE_D, 0.86, 0.66, 1)):
        o = caisse(w, h, 0.86, rng, 'chene', CH, 4, 0.004, couvercle=fait == 0)
        ferrures(o, w, h, 0.86, (-w * 0.30, w * 0.30), dessus=fait == 0)
        if fait:                                                                            # une caisse d'armes volées
            block(o, 'paille', (0, h - 0.10, 0), (w - 0.10, 0.10, 0.74), (0.92, 0.84, 0.66), None, 0.02)
            for x, z, dx, dz in ((-0.22, 0.12, -0.18, 0.10), (-0.05, -0.18, 0.06, -0.12), (0.16, 0.10, 0.22, 0.05), (0.28, -0.14, 0.12, -0.20)):
                epee(o, (x + dx, h + 0.46, z + dz), unit((-dx, -1, -dz)), Z, 0.92, rng, ('forge', FER_CLAIR), (0.44, 0.34, 0.30))
        else:
            ballot_de_peaux(o, (-0.26, h + 0.13, 0.14), (0.26, h + 0.13, 0.18), 0.130, rng, (0.70, 0.66, 0.64))
            ballot_de_peaux(o, (-0.24, h + 0.12, -0.17), (0.26, h + 0.12, -0.14), 0.120, rng, (0.56, 0.44, 0.38))
        c.merge(o, at, 90 if fait == 0 else -8)
    d_ = dedans_de(FOND)
    with sur(c, d_.at(d_.s(0.95, -6.3), 0.62, 0.24), plat(d_, 3)) as o:
        o.merge(peau_tendue(rng, 1.15, 1.45, ('ecorce', ECO), (0.92, 0.80, 0.68), (0.42, 0.36, 0.33)), (0, -0.58, 0))
    for x, h in ((3.45, 1.70), (5.75, 1.70), (-3.85, 1.70)):
        with sur(c, d_.at(d_.s(x, -6.3), h, 0.20), plat(d_)) as o:
            torche_1(o, rng)
    g_ = dedans_de(GAUCHE)
    for z, sorte, tons in ((5.35, 'quartiers', ((0.36, 0.35, 0.38), SANG)), (4.45, 'parti', (SANG, (0.86, 0.82, 0.74)))):
        q = g_.s(-6.65, z)
        bouclier(c, g_.at(q, 1.36, 0.20), g_.n, 0.40, rng, sorte, tons, rng.uniform(0, 360), ('forge', FER_CLAIR), (0.30, 0.27, 0.27))
    r_ = dedans_de(DROITE)
    for z in (1.55, 0.95):
        q = r_.s(6.65, z)
        hache(c, r_.at(q, 0.62, 0.17), r_.at(q + 0.05, 1.62, 0.18), r_.d, rng, 0.26, CH, normale=r_.n)
    for x, z, n in ((0.6, 3.2, 2), (4.6, 2.3, 2), (-0.9, 0.6, 1), (3.2, -1.7, 2)):          # des os rongés
        for _ in range(n):
            a, q = rng.uniform(0, 6.28), np.array((x + rng.normal(0, 0.22), 0.040, z + rng.normal(0, 0.22)))
            v = np.array((math.sin(a), 0, math.cos(a))) * rng.uniform(0.09, 0.15)
            os_long(c, q - v, q + v, 0.018)
    herbes(p, rng)


# --- 2. Le camp des pillards ------------------------------------------------------------------------------------------------------

BRUT, TEAL, ROUGE_, CREME_, VERT = np.array((0.95, 0.95, 0.97)), np.array((0.50, 0.70, 0.72)), np.array((0.74, 0.40, 0.34)), np.array((0.98, 0.94, 0.84)), np.array((0.52, 0.66, 0.54))
BORDEAUX, NUIT_, PAILLE_ = np.array((0.68, 0.24, 0.21)), np.array((0.34, 0.45, 0.56)), np.array((0.95, 0.77, 0.48))


def bric_a_brac(b, m, rng, haut=2.2):
    """Le fond de la barricade : des planches debout de toutes les maisons, deux perches et des poteaux derrière."""
    tons = (('chene', BRUT), ('chene', np.asarray(FUME) * 1.35), ('chene', np.asarray(MIEL) * 0.92), ('blanc', TEAL * 0.94), ('chene', BRUT * 0.88), ('blanc', ROUGE_ * 0.92), ('chene', np.asarray(VIEUX)), ('blanc', CREME_ * 0.90), ('blanc', VERT))
    q = 0.0
    while q < m.long - 0.05:
        w = min(rng.uniform(0.15, 0.27), m.long - q)
        mat, ton = tons[int(rng.integers(len(tons)))]
        n = rng.uniform(-0.012, 0.012)
        planche(b, mat, m.at(q + w / 2, -0.05, n), m.at(q + w / 2 + rng.normal(0, 0.010), haut + rng.uniform(-0.12, 0.15), n), w - 0.006, 0.042, m.n, tints(rng, ton, 0.09), 0.008, rng)
        q += w
    for t in (0.24, 0.80):
        poutre(b, 'chene', m.at(-0.02, haut * t, -0.075), m.at(m.long + 0.02, haut * t, -0.075), 0.12, 0.07, m.n, tints(rng, np.asarray(FUME) * 1.25, 0.06), 0.010, rng)
    for q in np.linspace(0.12, m.long - 0.12, max(2, int(round(m.long / 1.7)) + 1)):
        tube(b, 'ecorce', [m.at(q, -0.08, -0.15), m.at(q, haut + rng.uniform(0.02, 0.16), -0.15)], (0.068, 0.058), 8, tint=tints(rng, ECORCE, 0.08), rng=rng, bump=0.05)


class Prises:
    """Ce qu'ils ont volé, cloué sur la barricade ; chaque méthode pose une prise, son milieu à l'abscisse s."""

    def __init__(self, b, v, rng):
        self.b, self.v, self.rng = b, v, rng

    def porte(self, m, s, w=0.95, h=2.02, tint=TEAL, sorte='planches', arc=0.0, genre='crosses', penche=0.0, mat='blanc', y=0.02):
        with sur(self.b, m.at(s, y, 0.045), plat(m, penche)) as o:
            o.merge(vantail(self.rng, w, h, tint, mat, sorte, arc_plein(w, h, arc) if arc else None, (FER, genre)), (-w / 2, 0, 0))

    def volets(self, m, s, w=0.92, h=1.30, tint=VERT, y=0.72, penche=0.0):
        with sur(self.b, m.at(s, y, 0.045), plat(m, penche)) as o:
            for x in (-w / 2, 0.012):
                o.merge(vantail(self.rng, w / 2 - 0.012, h, tint, 'blanc', 'lames', None, (FER, 'droit'), 0.034), (x, 0, 0))
        for q, y_ in ((-0.02, 0.20), (0.02, 0.48)):
            planche(self.b, 'chene', m.at(s - w * 0.56, y_ + q, 0.052), m.at(s + w * 0.56, y_ - q, 0.052), 0.20, 0.036, m.n, tints(self.rng, BRUT, 0.08), 0.008, self.rng)

    def ridelle(self, m, s, y, w=1.55, h=0.56, fond=TEAL, cadre=CREME_, or_=PAILLE_, penche=0.0, frise_='pampre', n=0.060):
        """Le côté d'un chariot peint."""
        with sur(self.b, m.at(s, y, n), plat(m, penche)) as o:
            k = max(2, int(round(w / 0.62)))
            for i in range(k):
                x0, x1 = -w / 2 + w * i / k + 0.03, -w / 2 + w * (i + 1) / k - 0.03
                quad(o, 'blanc', (x0, 0.04, 0.0), (x1, 0.04, 0.0), (x1, h - 0.04, 0.0), (x0, h - 0.04, 0.0), tints(self.rng, fond, 0.05))
                for y_ in (0.105, h - 0.105):
                    tube(o, 'dorure', [(x0 + 0.05, y_, 0.005), (x1 - 0.05, y_, 0.005)], 0.007, 5, tint=or_)
            for i in range(k + 1):
                x = -w / 2 + w * i / k
                poutre(o, 'blanc', (x, -0.05, 0.014), (x, h + 0.05, 0.014), 0.075, 0.045, Z, tints(self.rng, cadre, 0.03), 0.010, self.rng, 0.7)
            for y_ in (0.02, h - 0.02):
                poutre(o, 'blanc', (-w / 2 - 0.05, y_, 0.020), (w / 2 + 0.05, y_, 0.020), 0.085, 0.050, Z, tints(self.rng, cadre, 0.03), 0.012, self.rng, 0.7)
            if frise_:
                planche(o, 'blanc', (-w / 2, h / 2, 0.016), (w / 2, h / 2, 0.016), 0.145, 0.014, Z, tints(self.rng, cadre, 0.03), 0.004, self.rng)
                frise(o, 2, frise_, (-w / 2 + 0.03, h / 2, 0.0245), (w / 2 - 0.03, h / 2, 0.0245), Z, 0.115, or_)

    def vitrail(self, m, s, w=0.80, h=1.35, y=0.66, tons=(ORS_, ROUGES_, BLEUS_), arc=0.40):
        """Une fenêtre de guilde, son cadre avec : un soleil de verre."""
        top = arc_plein(w, h, arc)
        fond_ = np.array([(0, 0)] + [(w, 0)] + [(q, float(top(q))) for q in np.linspace(w, 0, 13)])
        silhouette(self.b, 'blanc', fond_ - (w / 2, 0), m.at(s, y, 0.030), m.d, UP, 1.0, 0.012, (0.10, 0.10, 0.12))

        def couleur(x, y_):
            r, a = math.hypot(x, y_ - h * 0.60), math.atan2(y_ - h * 0.60, x)
            t = tons[0] if r < 0.15 else tons[1] if r < 0.23 else tons[0] if math.cos(a * 8) > 0.15 and r < 0.44 else tons[2]
            return np.asarray(t[int(self.rng.integers(len(t)))])
        verriere(self.b, self.v, m, s, y, w, h, arc, 0.052, self.rng, couleur, (0.115, 0.155))
        cadre_arc(self.b, m, s, y, w, h, arc, 0.105, 0.075, 0.045, self.rng, 'chene', np.asarray(MIEL) * 1.02)
        planche(self.b, 'chene', m.at(s - w * 0.72, y - 0.06, 0.075), m.at(s + w * 0.72, y - 0.06, 0.075), 0.13, 0.060, m.n, tints(self.rng, MIEL, 0.04), 0.010, self.rng)
        planche(self.b, 'chene', m.at(s - w * 0.62, 0.34, 0.052), m.at(s + w * 0.62, 0.30, 0.052), 0.26, 0.036, m.n, tints(self.rng, BRUT, 0.08), 0.008, self.rng)

    def table(self, m, s, y=1.22, r=0.60, tint=MIEL, lames=3):
        """Un dessus de table rond : il sert de cible."""
        at = m.at(s, y, 0.050)
        with sur(self.b, at, plat(m, float(self.rng.uniform(-20, 20)))) as o:
            for k in range(6):
                x0, x1 = -r + 2 * r * k / 6 + 0.004, -r + 2 * r * (k + 1) / 6 - 0.004
                x = np.linspace(x0, x1, 5)
                h = np.sqrt(np.maximum(r * r - x * x, 0.0004))
                P = np.stack([np.stack([x, -h, 0 * x + 0.045], 1), np.stack([x, h, 0 * x + 0.045], 1)], 1)
                nappe(o, 'chene', P, np.stack([P[..., 1], P[..., 0]], -1) / 0.6, tints(self.rng, tint, 0.09), np.broadcast_to(Z, P.shape))
            a = np.linspace(0, 2 * np.pi, 33)
            e = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
            bande(o, 'forge', e * r + Z * 0.022, e, 0.052, 0.010, FER, caps=False)
            for r0, r1, ton in ((0.50, 0.43, ROUGE_), (0.31, 0.24, ROUGE_), (0.10, 0.0, ROUGE_)):
                P = np.stack([e * r0 + Z * 0.0475, e * r1 + Z * 0.0475], 1)
                nappe(o, 'blanc', P, P[..., :2] / 0.6, np.asarray(ton) * 1.05, np.broadcast_to(Z, P.shape))
        for _ in range(lames):
            u, t = self.rng.uniform(0, 6.28), self.rng.uniform(0.03, 0.40)
            p = m.at(s + math.cos(u) * t, y + math.sin(u) * t, 0.100)
            couteau(self.b, p + m.n * 0.13 + UP * 0.03, unit(-m.n - UP * 0.18 + m.d * self.rng.normal(0, 0.15)), 0.27, UP)

    def tapis(self, m, s, w=1.25, bas=0.62, champ=BORDEAUX * 1.15, bordure=NUIT_, medaillon=(2, 'soleil'), or_=(0.98, 0.80, 0.46), haut=2.30, dedans=1.55, **k):
        """Un tapis jeté par-dessus la barricade."""
        L1, L2 = haut - bas, haut - dedans
        L_ = L1 + 0.30 + L2
        f = self.rng.uniform(0, 6.28)

        def S(u, v):                                                                        # v : du bas de la face de dehors, par-dessus, jusqu'au bas de l'autre
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            l_ = v * L_
            t = np.clip((l_ - L1) / 0.30, 0, 1) * np.pi
            y = np.where(l_ < L1, bas + l_, np.where(l_ > L1 + 0.30, haut - (l_ - L1 - 0.30), haut + 0.055 * np.sin(t)))
            n_ = np.where(l_ < L1, 0.105, np.where(l_ > L1 + 0.30, -0.205, -0.05 + 0.155 * np.cos(t)))
            n_ = n_ + 0.020 * np.sin(u * 9 + f) * np.clip(abs(haut - y) / 0.8, 0, 1) * np.where(l_ < L1 + 0.15, 1, -1)
            return np.stack([m.at(p, q, r) for p, q, r in zip((s + (u - 0.5) * w).ravel(), y.ravel(), n_.ravel())]).reshape(u.shape + (3,))
        U, V_ = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, 41), indexing='ij')
        toile(self.b, S(U, V_), 'laine', champ)
        av = L1 / L_
        T = lambda u, v: S(v, np.asarray(u, float) * av)                                    # la face de dehors seule, u de bas en haut
        dehors = m.n
        for u0, u1, v0, v1, q in ((0, 1, 0, 0.13, (21, 2)), (0, 1, 0.87, 1, (21, 2)), (0, 0.10, 0.13, 0.87, (2, 13)), (0.90, 1.0, 0.13, 0.87, (2, 13))):
            toile(self.b, sur_forme(T, dehors, u0, u1, v0, v1, q, 0.005), 'laine', bordure, dessous=False)
        for v0, v1 in ((0.030, 0.100), (0.900, 0.970)):
            frise_sur(self.b, 2, 'rosettes', sur_forme(T, dehors, 0.01, 0.99, v0, v1, (21, 3), 0.009), or_)
        for u0, u1 in ((0.022, 0.078), (0.922, 0.978)):
            frise_sur(self.b, 2, 'rosettes', np.swapaxes(sur_forme(T, dehors, u1, u0, 0.13, 0.87, (3, 13), 0.009), 0, 1), or_)
        k_ = w * 0.60
        q = sur_forme(T, dehors, 0.5 + k_ / 2 / L1, 0.5 - k_ / 2 / L1, 0.5 - k_ / 2 / w, 0.5 + k_ / 2 / w, (13, 13), 0.009)
        signe_sur(self.b, *medaillon, np.swapaxes(q, 0, 1), or_)
        p = S(np.linspace(0, 1, 13), np.zeros(13))
        cartes(self.b, 'fetus', p, -UP, m.d, 0.09, (0, 1), (0.93, 0.88, 0.76), self.rng, m.n, 0.10, 1.9)

    def lit(self, m, s, w=1.30, h=1.30, tint=(0.62, 0.44, 0.34), y=0.10):
        """Une tête de lit sculptée."""
        with sur(self.b, m.at(s, y, 0.050), plat(m, 1.5)) as o:
            o.merge(vantail(self.rng, w, h, tint, 'chene', 'panneaux', arc_plein(w, h, 0.0), None, 0.050), (-w / 2, 0, 0))
            u = np.linspace(0, 1, 15)
            silhouette(o, 'chene', [(-w / 2, h)] + [(w / 2, h)] + [(w * (0.5 - q), h + 0.10 + 0.20 * math.sin(math.pi * q) ** 1.5) for q in u], (0, 0, 0.012), X, UP, 1.0, 0.050, np.asarray(tint) * 1.05)
            signe(o, 2, 'soleil', (0, h + 0.135, 0.039), Z, 0.22, UP, DORE)
            frise(o, 2, 'pampre', (-w / 2 + 0.05, h - 0.05, 0.047), (w / 2 - 0.05, h - 0.05, 0.047), Z, 0.085, DORE)
            for x in (-w / 2 - 0.03, w / 2 + 0.03):
                tournage(o, 'chene', [(0.045, 0.0), (0.045, 0.30), (0.030, 0.36), (0.048, 0.50), (0.036, 0.80), (0.050, 1.02), (0.036, 1.10), (0.048, 1.22), (0.048, h + 0.10), (0.026, h + 0.14)], (x, -0.08, 0.020), UP, 10, np.asarray(tint) * 1.08, self.rng)
                boule(o, 'dorure', (x, h + 0.115, 0.020), 0.058, DORE, 12, 7)

    def roue(self, m, s, y=None, r=0.56, tint=CREME_ * 0.92, n=0.17, fer=OR):
        self.b.merge(roue(r, 0.06, 10, 0.07, (0.070, 0.20), 'chene', tints(self.rng, tint, 0.03), fer, 'laiton' if fer is OR else 'forge', 2, self.rng), m.at(s, y if y is not None else r, n), matrix=plat(m, float(self.rng.uniform(0, 60))))

    def ecu(self, m, s, y, motif=(2, 'tour'), champ=GARANCE, k=1.0, n=0.060):
        ecu(self.b, m.at(s, y, n), m.n, 0.52 * k, 0.68 * k, *motif, champ)

    def cadre(self, m, s, y=1.42, w=0.86, h=0.66, n=0.055):
        """Un tableau au cadre doré : la mer, une tour, des collines."""
        with sur(self.b, m.at(s, y, n), plat(m, -4)) as o:
            fond_ = lambda pts, z, ton: silhouette(o, 'toile', [(x * w, y_ * h) for x, y_ in pts], (0, 0, z), X, UP, 1.0, 0.004, ton)
            fond_([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)], 0.004, (0.92, 0.84, 0.66))
            fond_([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.02), (0.22, 0.20), (0.02, 0.06), (-0.22, 0.16), (-0.5, -0.02)], 0.008, (0.50, 0.62, 0.66))
            fond_([(-0.30, -0.02), (-0.16, -0.02), (-0.17, 0.30), (-0.13, 0.30), (-0.13, 0.36), (-0.33, 0.36), (-0.33, 0.30), (-0.29, 0.30)], 0.012, (0.42, 0.40, 0.44))
            fond_([(-0.5, -0.5), (0.5, -0.5), (0.5, -0.22), (0.10, -0.10), (-0.24, -0.02), (-0.5, -0.14)], 0.016, (0.44, 0.52, 0.36))
            for a, z in (((-0.5, 0.5), (0.5, 0.5)), ((0.5, 0.5), (0.5, -0.5)), ((0.5, -0.5), (-0.5, -0.5)), ((-0.5, -0.5), (-0.5, 0.5))):
                p, q = np.array((a[0] * w, a[1] * h, 0.022)), np.array((z[0] * w, z[1] * h, 0.022))
                e = unit(q - p) * 0.045
                poutre(o, 'dorure', p - e, q + e, 0.092, 0.040, Z, DORE, 0.012, self.rng, 0.4)

    def lances(self, m, s, rng, n=3):
        for i in range(n):
            q = s + (i - (n - 1) / 2) * 0.22
            lance(self.b, m.at(q, 0.9, -0.10), m.at(q + rng.normal(0, 0.10), 3.05 + rng.uniform(-0.15, 0.15), 0.12), rng, 0.30, 0.055, m.n, np.asarray(FUME) * 1.3)


def tresor(b, at, rx, rz, haut, rng, n=70):
    """Un tas de pièces d'or, des coupes et un chandelier plantés dedans."""
    at = np.asarray(at, float)
    a, q = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.linspace(0, 1, 7), indexing='ij')
    H = haut * (1 - q ** 1.7) * (1 + 0.10 * np.sin(3 * a + 1))
    P = np.stack([np.sin(a) * rx * q, H, np.cos(a) * rz * q], -1) + at
    nappe(b, 'laiton', P, P[..., (0, 2)] / 0.10, np.asarray(OR) * 0.86, unit(np.stack([np.sin(a) * haut * q / rx * 1.7, 0.6 + 0 * a, np.cos(a) * haut * q / rz * 1.7], -1)))
    for _ in range(n):
        u, r = rng.uniform(0, 6.28), rng.uniform(0, 1) ** 0.6
        p = at + (math.sin(u) * rx * r, haut * (1 - r ** 1.7) + 0.008, math.cos(u) * rz * r)
        tournage(b, 'laiton', [(0.026, -0.003), (0.026, 0.003), (0.0, 0.0035)], p, unit(np.array((rng.normal(0, 0.45), 1, rng.normal(0, 0.45)))), 8, tints(rng, OR, 0.08))


def pillards(e):
    rng = e.rng
    s, m, g, t, f, c, p = parties(e)
    v = e.partie('vitres')
    terre_battue(s, 0.0, 0.0, 6.9, 6.6, rng, (0.92, 0.85, 0.76), 0.018)
    terre_battue(s, 0.1, 7.6, 1.9, 2.0, rng, (0.92, 0.85, 0.76), 0.016)
    for mur in ENCEINTE:
        bric_a_brac(m, mur, rng, mur.haut)
    P = Prises(m, v, rng)
    # --- la barricade, de gauche à droite de l'entrée, puis les côtés
    P.porte(DEVANT_G, 0.62, 1.00, 2.10, TEAL, 'planches', 0.42, 'crosses', 1.2)
    P.vitrail(DEVANT_G, 1.76)
    P.ridelle(DEVANT_G, 3.04, 1.34, 1.42, 0.56, ROUGE_, CREME_, PAILLE_, -2.0)
    P.ridelle(DEVANT_G, 3.06, 0.66, 1.46, 0.54, TEAL, CREME_, PAILLE_, 1.0)
    P.roue(DEVANT_G, 3.10, None, 0.58)
    P.ecu(DEVANT_G, 4.30, 1.52, (2, 'cles'), GARANCE)
    P.table(DEVANT_G, 4.24, 0.62, 0.44, BRUT, 0)
    P.volets(DEVANT_D, 0.62, 0.94, 1.36, VERT, 0.76, -1.5)
    P.tapis(DEVANT_D, 1.86, 1.28)
    P.porte(DEVANT_D, 3.08, 0.92, 2.06, CREME_, 'panneaux', 0.0, 'droit', -1.5)
    P.table(DEVANT_D, 4.12, 1.24, 0.56)
    P.lit(DROITE, 0.86)
    P.porte(DROITE, 2.10, 0.92, 2.04, VERT, 'z', 0.0, 'lance', 1.0)
    P.ridelle(DROITE, 3.50, 1.30, 1.58, 0.56, TEAL, CREME_, PAILLE_, 1.6, 'rosettes')
    P.ridelle(DROITE, 3.46, 0.60, 1.50, 0.54, CREME_ * 0.96, ROUGE_, ROUGE_, -0.8, 'losanges')
    P.roue(DROITE, 4.30, None, 0.60, ROUGE_)
    P.tapis(DROITE, 5.30, 1.22, 0.70, NUIT_, BORDEAUX, (2, 'balance'))
    P.vitrail(DROITE, 6.52, tons=(ROUGES_, ORS_, VERTS_))
    P.volets(DROITE, 7.66, 0.90, 1.30, TEAL, 0.78, 1.5)
    P.ecu(DROITE, 8.44, 1.46, (2, 'soleil'), INDIGO)
    P.ridelle(DROITE_AVANT, 0.78, 0.86, 1.34, 0.54, ROUGE_, CREME_, PAILLE_, 1.0, 'losanges')
    P.table(DROITE_AVANT, 0.70, 0.44, 0.38, BRUT, 0)
    P.volets(GAUCHE_FOND, 0.75, 0.9, 0.80, TEAL, 0.36)
    for mur, places in ((FOND, ((0.7, 'v'), (1.9, 'p'), (3.3, 'r'), (4.7, 't'), (5.9, 'v'), (7.2, 'r'), (8.5, 'p'), (9.7, 'e'))), (GAUCHE, ((0.8, 'r'), (2.1, 'p'), (3.2, 'v'), (4.5, 't'), (5.8, 'r'), (7.1, 'p'), (7.9, 'e')))):
        for i, (q, quoi) in enumerate(places):
            ton = (TEAL, ROUGE_, CREME_, VERT)[int(rng.integers(4))]
            if quoi == 'v':
                P.volets(mur, q, 0.92, 1.30, ton, 0.76, rng.normal(0, 1.5))
            elif quoi == 'p':
                P.porte(mur, q, 0.94, 2.04, ton, ('planches', 'panneaux', 'z')[i % 3], 0.40 if i % 3 == 0 else 0.0, 'droit', rng.normal(0, 1.2))
            elif quoi == 'r':
                P.ridelle(mur, q, 1.26, 1.40, 0.56, ton, CREME_ if ton is not CREME_ else ROUGE_, PAILLE_ if ton is not CREME_ else ROUGE_, rng.normal(0, 1.5))
                P.ridelle(mur, q + 0.05, 0.56, 1.40, 0.54, VERT if ton is not VERT else ROUGE_, CREME_, PAILLE_, rng.normal(0, 1.5), 'losanges')
            elif quoi == 't':
                P.table(mur, q, 1.20, 0.58)
            else:
                P.ecu(mur, q, 1.45, (2, 'tour'), GARANCE)
    d_, g_, r_ = dedans_de(FOND), dedans_de(GAUCHE), dedans_de(DROITE)
    P2 = Prises(c, v, rng)
    P2.tapis(d_, d_.s(0.65, -6.3), 1.35, 0.55, NUIT_, BORDEAUX, (2, 'balance'), (0.98, 0.80, 0.46), 2.32, 1.7)
    P2.cadre(d_, d_.s(2.45, -6.3), 1.46, 0.90, 0.70, 0.20)
    P2.ecu(d_, d_.s(4.30, -6.3), 1.62, (2, 'cles'), GARANCE, 0.9, 0.20)
    for q in (-1, 1):
        x = d_.s(4.30, -6.3)
        epee(c, d_.at(x + q * 0.50, 2.06, 0.19), unit(d_.d * -q * 0.95 - UP * 0.9), d_.n, 1.05, rng, ('laiton', OR), (0.44, 0.20, 0.17))
    P2.porte(d_, d_.s(5.85, -6.3), 0.92, 2.02, ROUGE_, 'planches', 0.40, 'crosses')
    P2.porte(g_, g_.s(-6.65, 5.35), 0.92, 2.02, TEAL, 'panneaux', 0.0, 'droit', 0.8)
    P2.cadre(g_, g_.s(-6.65, 2.45), 1.52, 0.70, 0.86, 0.20)
    P2.lances(DEVANT_D, 2.55, rng, 2)
    P2.lances(DROITE, 7.1, rng, 3)
    # --- l'entrée : un mât de fête et un réverbère, une poutre de taverne, les enseignes du bourg
    mat_spirale(g, MAT - UP * 0.05, 0.150, 6.0, (BORDEAUX * 1.12, CREME_), 0.72)
    tournage(g, 'chene', [(0.24, -0.02), (0.24, 0.10), (0.19, 0.16), (0.18, 0.50), (0.15, 0.55)], MAT, UP, 14, np.asarray(FUME) * 1.35, rng)
    boule(g, 'dorure', MAT + UP * 6.02, 0.155, DORE, 14, 8)
    girouette(g, MAT + UP * 6.10, rng, 'coq', 1.05, 28, 0.62)
    b_ = BORNE + X * 0.10
    q_ = Bag()
    reverbere_2(q_, rng)
    g.merge(q_, b_, 0, scale=1.46)
    y = 3.08
    poutre(g, 'chene', (-2.72, y, 6.36), (2.62, y, 6.36), 0.17, 0.24, UP, np.asarray(FUME) * 1.45, 0.022, rng, 0.8)
    for sz, n_ in ((0.087, Z), (-0.087, -Z)):
        a, z = np.array((-2.10, y, 6.36 + sz)), np.array((2.10, y, 6.36 + sz))
        frise(g, 2, 'pampre', a if sz > 0 else z, z if sz > 0 else a, n_, 0.175, DORE)
    ligature(g, MAT + UP * y, unit((0.3, 1, 0)), 0.19, 0.24, 0.016, 0.90)
    ligature(g, b_ + UP * y, unit((0.3, 1, 0)), 0.10, 0.24, 0.014, 0.90)
    for x, motif, champ, forme in ((-1.62, (2, 'cles'), GARANCE, 'ecu'), (-0.62, (3, 'poissons'), (0.34, 0.52, 0.56), 'rond'), (0.36, (1, 'betes'), (0.32, 0.44, 0.34), 'planche'), (1.28, (2, 'balance'), INDIGO, 'rond')):
        enseigne_pendue(g, (x, y - 0.11, 6.36), X, rng, motif, champ, DORE, forme, 0.56, 0.54 if forme != 'ecu' else 0.60, 0.10 + 0.05 * rng.random())
    sens = -unit((0.90, 0, -0.44))
    S, N = etendard(g, MAT + UP * 5.62 + sens * 0.16, sens, 1.35, 2.20, rng, BORDEAUX, None, 'laine', 'aronde', bord=(0.012, 'corde', 0.90), vent=0.20)
    for u0, u1, v0, v1, mt, ton in ((0.02, 0.44, 0.02, 0.30, 'laine', TEAL * 1.02), (0.56, 0.98, 0.50, 0.80, 'brocart', PAILLE_), (0.04, 0.38, 0.62, 0.86, 'laine', CREME_), (0.60, 0.97, 0.04, 0.26, 'laine', NUIT_)):
        for d in (0.006, -0.006):
            q = np.stack(np.meshgrid(np.linspace(u0, u1, 9), np.linspace(v0, v1, 7), indexing='ij'), -1)
            toile(g, S(q[..., 0], q[..., 1]) + N * d, mt, ton)
    for k, sg in ((0.013, 1), (-0.013, -1)):
        u, w = np.meshgrid(np.linspace(0.10, 0.90, 11)[::sg], np.linspace(0.17, 0.17 + 0.80 * 1.35 / 2.20, 11), indexing='ij')
        signe_sur(g, 4, 'masque', S(u, w) + N * k, (0.13, 0.11, 0.12))
    fete = (BORDEAUX * 1.1, CREME_, TEAL * 1.05, PAILLE_)
    coin = FOND.at(1.6, 2.75, -0.12)
    tube(g, 'ecorce', [FOND.at(1.6, 0, -0.14), coin + UP * 0.15], (0.055, 0.045), 8, tint=ECORCE, rng=rng)
    guirlande(g, MAT + UP * 4.95 + X * 0.1, b_ + UP * 3.72, rng, fete, 0.42, 0.25)
    guirlande(g, MAT + UP * 5.30 - Z * 0.1, coin, rng, fete, 0.95, 0.27)
    # --- les tentes : chacune une autre fête, une autre ville
    tentes_ = (
        dict(mat='laine', tint=1.0, bandes=((TEAL * 1.05, CREME_), 12), pieces=(((0.10, 0.34, 0.50, 0.90, 'brocart', BORDEAUX * 1.25, None), (0.62, 0.86, 0.10, 0.44, 'laine', PAILLE_, None)), ((0.56, 0.90, 0.46, 0.88, 'brocart', BORDEAUX * 1.25, None), (0.12, 0.30, 0.14, 0.50, 'laine', PAILLE_, None))),
             feston_=((BORDEAUX * 1.1, CREME_), 12), rideau_=('laine', TEAL * 1.05, None), mats_=('chene', np.asarray(MIEL))),
        dict(mat='laine', tint=PAILLE_ * 1.02, pieces=(((0.08, 0.36, 0.12, 0.52, 'laine', 1.0, ((CREME_, BORDEAUX * 1.1), 6)), (0.58, 0.92, 0.48, 0.90, 'laine', BORDEAUX * 1.1, None)), ((0.10, 0.40, 0.46, 0.90, 'laine', BORDEAUX * 1.1, None), (0.60, 0.86, 0.12, 0.50, 'laine', 1.0, ((CREME_, BORDEAUX * 1.1), 6)))),
             feston_=((NUIT_ * 1.1, CREME_), 11), rideau_=('laine', 1.0, ((CREME_, BORDEAUX * 1.1), 6)), mats_=('chene', np.asarray(FUME) * 1.4)),
        dict(mat='laine', tint=NUIT_ * 1.15, feston_=((DORE, BORDEAUX * 1.1), 11), rideau_=('laine', BORDEAUX * 1.15, None), mats_=('chene', np.asarray(FUME) * 1.4), ouvert=1.0))
    for k, ((at, cap, w, l), quoi) in enumerate(zip(TENTES, tentes_)):
        o = tente_d_etoffes(rng, w, 1.95, l, **quoi)
        if k == 2:                                                                          # le chef dort sous un tapis de palais
            for sx in (-1, 1):
                A, B, C, D = (np.array(q, float) for q in ((0.030 * sx, 1.965, -l * 0.80 * -sx), (0.030 * sx, 1.965, l * 0.80 * -sx), (sx * w * 0.86, 0.32, l * 0.80 * -sx), (sx * w * 0.86, 0.32, -l * 0.80 * -sx)))
                A, B, C, D = B, A, D, C
                N_ = unit(np.array((sx * 1.95, w, 0)))
                T = lambda u, v, A=A, B=B, C=C, D=D, N_=N_: ((A + (B - A) * np.asarray(u, float)[..., None]) * (1 - np.asarray(v, float))[..., None] + (D + (C - D) * np.asarray(u, float)[..., None]) * np.asarray(v, float)[..., None]) + N_ * (0.030 - 0.045 * np.sin(np.pi * np.asarray(v, float)) * np.sin(np.pi * np.clip(np.asarray(u, float) * 0.8 + 0.1, 0, 1)) ** 0.7)[..., None]
                T2 = lambda u, v, T=T: T(*np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)))
                tapis_orne(o, T2, N_, BORDEAUX * 1.30, PAILLE_, NUIT_, rng, 2 * l * 0.80, 1.86, (2, 'soleil'), (2, 'rosettes'), 0.20, ('laine', 'laine'))
        t.merge(o, at, cap)
    # --- le feu et les tapis de palais
    tapis_au_sol(s, (0.55, 0, 0.30), 2.7, 1.75, rng, BORDEAUX, NUIT_, DORE, 78)
    tapis_au_sol(s, (2.15, 0, -1.10), 2.3, 1.45, rng, TEAL * 1.02, BORDEAUX, DORE, -8, y=0.046)
    tapis_au_sol(s, (3.05, 0, 2.75), 2.2, 1.40, rng, PAILLE_, NUIT_, BORDEAUX * 1.1, 12, y=0.043)
    for x, z, k, ton, mt in ((0.95, -0.30, 0.52, BORDEAUX * 1.1, 'laine'), (0.60, 0.75, 0.46, PAILLE_, 'laine'), (2.05, -1.02, 0.50, NUIT_ * 1.2, 'laine'), (2.90, -0.82, 0.44, CREME_, 'laine'), (3.20, 2.55, 0.50, TEAL, 'laine'), (2.42, 2.75, 0.42, BORDEAUX * 1.1, 'laine')):
        coussin(c, (x, 0.055, z), k, k * 0.86, 0.13, ton, mt)
    foyer(f, FEU_, rng, 'taille', (0.88, 0.86, 0.83), 0.50, 9, haut=(0.20, 0.24), flamme=0.74)
    haut = FEU_ + UP * 1.75
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.35
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(f, 'forge', [FEU_ + d * 0.70, haut - d * 0.02], (0.018, 0.015), 7, tint=FER)
    anneau(f, 'forge', haut, UP, 0.045, 0.012, FER_CLAIR, 14, 6)
    h = chaudron(f, FEU_ + UP * 0.64, 0.270, 0.32, 'laiton', (0.86, 0.72, 0.62), rng, (0.66, 0.36, 0.22))
    chaine(f, haut, h, 0.0, 0.050, 0.0070)
    # --- le butin
    coffre(c, COFFRE, 2, rng, 0, 1.2, 0.65, 0.80)
    couronne_royale(c, COFFRE + (0.10, 0.655, 0.02), 0.115, 0.13, rng)
    livres(c, COFFRE + (-0.36, 0.655, -0.02), X, Z, 3, rng)
    o = caisse(0.82, 0.62, 0.86, rng, 'chene', np.asarray(MIEL), 3, 0.004, couvercle=False)
    ferrures(o, 0.82, 0.62, 0.86, (-0.26, 0.26), dessus=False)
    tresor(o, (0, 0.54, 0), 0.38, 0.40, 0.20, rng)
    for x, z, k in ((-0.20, 0.10, 1.5), (0.22, -0.06, 1.7), (0.02, 0.24, 1.3)):
        gobelet(o, (x, 0.66, z), 0.036 * k, 0.095 * k)
    chandelier(o, (0.04, 0.70, -0.14), 3, 0.36, 0.14, 'laiton', OR, rng=rng, lumiere=0.0)
    c.merge(o, CAISSE_G, 90)
    o = caisse(0.86, 0.66, 0.86, rng, 'chene', np.asarray(FUME) * 1.35, 4, 0.004, couvercle=True)
    ferrures(o, 0.86, 0.66, 0.86, (-0.26, 0.26), dessus=True)
    rouleau_d_etoffe(o, (-0.44, 0.76, 0.20), (0.40, 0.76, 0.26), 0.095, BORDEAUX * 1.15, rng)
    rouleau_d_etoffe(o, (-0.38, 0.75, 0.00), (0.46, 0.75, -0.02), 0.090, TEAL, rng)
    rouleau_d_etoffe(o, (-0.42, 0.74, -0.22), (0.42, 0.74, -0.24), 0.085, PAILLE_, rng)
    rouleau_d_etoffe(o, (-0.36, 0.91, 0.12), (0.42, 0.91, 0.08), 0.085, NUIT_ * 1.2, rng)
    c.merge(o, CAISSE_D, -6)
    c.merge(tonneau(0.36, 0.95, 18, 'chene', np.asarray(MIEL), 'laiton', rng), TONNEAU)
    robinet(c, TONNEAU + (0, 0.30, 0.355), Z)
    for x, z, k in ((-0.12, 0.10, 20), (0.13, 0.04, 200)):
        chope(c, TONNEAU + (x, 0.95, z), 0.058, 0.145, 'chene', MIEL, ('laiton', OR), k, True, rng)
    herbes(p, rng)


# --- 3. Le fort des naufrageurs ---------------------------------------------------------------------------------------------------

FLOTTE, BLANC_M, BLEU_M, ROUGE_M, GOUDRON = np.array((0.90, 0.93, 0.93)), np.array((0.97, 0.98, 0.95)), np.array((0.40, 0.58, 0.66)), np.array((0.70, 0.36, 0.31)), np.array((0.40, 0.42, 0.47))
SABLE_ = np.array((0.66, 0.60, 0.52))


def hublot_de_navire(b, v, m, s, y, r, rng, verre=(0.50, 0.78, 0.72), laiton=(0.80, 0.76, 0.62)):
    """Un hublot de laiton et ses boulons, le verre un peu bombé."""
    a = np.linspace(0, 2 * np.pi, 21)
    P = np.vstack([m.at(s, y, 0.075)[None], m.at(s + np.cos(a) * r, y + np.sin(a) * r, np.full(21, 0.050))])
    v.add('vitre', P, [(0, i, i + 1) for i in range(1, 21)], np.vstack([(0.5, 0.5), np.stack([0.5 + 0.42 * np.cos(a), 0.5 - 0.42 * np.sin(a)], 1)]), verre, np.broadcast_to(m.n, P.shape))
    tournage(b, 'laiton', [(r * 0.96, 0.030), (r * 0.98, 0.085), (r * 1.10, 0.095), (r * 1.30, 0.070), (r * 1.34, 0.030)][::-1], m.at(s, y, 0), m.n, 22, laiton)
    for k in range(8):
        q = 2 * math.pi * (k + 0.5) / 8
        rivet(b, m.at(s + math.cos(q) * r * 1.21, y + math.sin(q) * r * 1.21, 0.083), m.n, 0.016, 'laiton', np.asarray(laiton) * 1.15)


def planche_de_nom(b, m, s, y, w, rng, motif, fond_, or_=(0.96, 0.84, 0.52), penche=0.0, n=0.070):
    """La planche de poupe d'un navire perdu : ses vagues dorées, son emblème au milieu."""
    with sur(b, m.at(s, y, n), plat(m, penche)) as o:
        planche(o, 'blanc', (-w / 2, 0, 0), (w / 2, 0, 0), 0.30, 0.036, Z, tints(rng, fond_, 0.04), 0.014, rng)
        for x0, x1 in ((-w / 2 + 0.05, -0.18), (0.18, w / 2 - 0.05)):
            frise(o, 3, 'vagues', (x0, 0, 0.0045), (x1, 0, 0.0045), Z, 0.17, or_)
        signe(o, 3, motif, (0, 0, 0.004), Z, 0.25, UP, or_)
        for x in (-w / 2 + 0.03, w / 2 - 0.03):
            for y_ in (-0.10, 0.10):
                rivet(o, (x, y_, 0.004), Z, 0.013, 'forge', ROUILLE)


def etoile(b, at, normale, r, tint=(0.94, 0.55, 0.36)):
    """Une étoile de mer."""
    m = face(normale, UP)
    a = np.linspace(0, 2 * np.pi, 11)[:-1]
    k = np.where(np.arange(10) % 2 == 0, 1.0, 0.40) * r
    P = np.vstack([[(0, 0, r * 0.26)], np.stack([np.sin(a) * k, np.cos(a) * k, 0 * a + 0.004], 1)]) @ m.T + np.asarray(at, float)
    b.add('lisse', P, [(0, 1 + (i + 1) % 10, 1 + i) for i in range(10)], np.zeros((11, 2)), tint, np.broadcast_to(unit(normale), P.shape))


def cabane_sous_la_coque(rng, w, h, l, tons, porte=ROUGE_M, bas=0.84):
    """Une barque retournée sur un muret de planches : l'étrave vers -z, son tableau scié vers +z, une petite porte dedans."""
    b, v = Bag(), Bag()
    D = h - bas

    def demi(t):
        t = np.asarray(t, float)
        return w * 1.08 * np.maximum(1 - (1 - np.minimum(t / 0.55, 1)) ** 2.2, 0.0004) ** 0.80 * (1 - 0.07 * np.clip((t - 0.6) / 0.4, 0, 1))

    def S(t, f):                                                                            # à l'endroit : le plat-bord à y = 0, la quille à y = -D, l'étrave vers -x
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        q = f ** 0.92
        return np.stack([2 * l * (t - 0.5) - 0.30 * (1 - f) ** 1.2 * np.clip(1 - t / 0.35, 0, 1) ** 2, -(D - 0.10 * np.clip(1 - t / 0.30, 0, 1) ** 2) * q + 0.02, demi(t) * np.maximum(1 - q, 0) ** 0.76 + 0.012], -1)
    o = Bag()
    bordage(o, 'blanc', S, len(tons), tons, rng, 20, 0.022, 1.5, FLOTTE * 0.62, 0.09)
    t = np.linspace(0, 1, 15)
    K = S(t, np.ones(15)) * (1, 1, 0) - UP * 0.030
    poutre(o, 'bois', K, None, 0.085, 0.13, UP, FLOTTE * 0.96, 0.012, rng, 0.8)
    E = S(np.zeros(8), np.linspace(1, 0, 8)) * (1, 1, 0) - X * 0.03
    poutre(o, 'bois', E, None, 0.10, 0.15, -X, FLOTTE * 0.96, 0.012, rng, 0.8)
    L_ = S(t, np.full(15, 0.0))
    for sg in (1, -1):
        poutre(o, 'bois', L_ * (1, 1, sg) + (0, 0.01, 0.02 * sg), None, 0.10, 0.075, UP, FLOTTE * 0.9, 0.010, rng, 0.8)
    r = np.array(((0, 0, 1), (0, -1, 0), (1, 0, 0)), float)                                 # retournée : l'avant (-x) vers -z, le bas vers le haut
    b.merge(o, (0, bas, 0), matrix=r)
    for sx in (-1, 1):                                                                      # le muret
        m = Mur((sx * (w - 0.13), 0, l * sx), (sx * (w - 0.13), 0, -l * sx), bas)
        flanc_de_navire(b, m, rng, lambda r_, g_: ('bois', FLOTTE * (0.92 if r_ % 2 else 1.0)), bas + 0.03, 0.22, 0.014, 0.040, 0.0, (1.2, 2.4), 0.0)
        for q in (0.10, 1.05, 2.05, 2 * l - 0.10):
            tube(b, 'ecorce', [m.at(q, -0.05, 0.045), m.at(q, bas + 0.06, 0.045)], 0.045, 7, tint=tints(rng, ECORCE, 0.06), rng=rng)
    m = Mur((w - 0.13, 0, -l + 0.04), (-w + 0.13, 0, -l + 0.04), bas)
    flanc_de_navire(b, m, rng, lambda r_, g_: ('bois', FLOTTE * 0.95), bas + 0.03, 0.22, 0.014, 0.040, 0.0, (1.2, 2.4), 0.0)
    haut_ = lambda x: bas + D * (1 - min(abs(x) / (w * 0.96), 1.0) ** (1 / 0.76)) ** (1 / 0.92)
    lp, hp = 0.33, 1.34
    xs = np.linspace(-w + 0.03, w - 0.03, 12)
    for x0, x1 in zip(xs[:-1], xs[1:]):                                                     # le tableau : des planches debout, la porte au milieu
        x = (x0 + x1) / 2
        y0 = hp if abs(x) < lp else -0.04
        y1 = haut_(x) - 0.03
        if y1 > y0 + 0.05:
            planche(b, 'bois', (x, y0, l - 0.05), (x, y1, l - 0.05), x1 - x0 - 0.006, 0.040, Z, tints(rng, FLOTTE, 0.09), 0.008, rng)
    q = Bag().merge(vantail(rng, 2 * lp, hp, porte, 'blanc', 'z', None, (FER, 'droit')), (-lp, 0.02, 0))
    b.merge(q, (0, 0, l - 0.045))
    for x in (-lp - 0.03, lp + 0.03):
        planche(b, 'bois', (x, 0, l + 0.012), (x, hp + 0.04, l + 0.012), 0.10, 0.045, Z, FLOTTE * 0.98, 0.008, rng)
    planche(b, 'bois', (-lp - 0.10, hp + 0.06, l + 0.016), (lp + 0.10, hp + 0.06, l + 0.016), 0.11, 0.050, Z, FLOTTE * 0.98, 0.008, rng)
    signe(b, 3, 'ancre', (0, hp + 0.30, l - 0.027), Z, 0.26, UP, (0.24, 0.34, 0.42))
    tube(b, 'forge', [(0.46, 1.42, l - 0.03), (0.46, 1.46, l + 0.12), (0.46, 1.40, l + 0.20)], 0.012, 6, tint=FER)
    b.merge(lampe(3, 1.15, rng), (0.46, 1.40, l + 0.20))
    return b


def naufrageurs(e):
    rng = e.rng
    s, m, g, t, f, c, p = parties(e)
    v = e.partie('vitres')
    terre_battue(s, 0.0, 0.0, 6.9, 6.6, rng, SABLE_, 0.018, 'neige')
    terre_battue(s, 0.1, 7.6, 1.9, 2.0, rng, SABLE_, 0.016, 'neige')
    # --- les murs : des morceaux de six navires, leurs côtes dressées
    robes = {0: (GOUDRON, GOUDRON, ROUGE_M, ROUGE_M, BLANC_M, ROUGE_M * 0.96, ROUGE_M, BLANC_M, FLOTTE), 1: (GOUDRON, BLEU_M, BLEU_M, BLEU_M * 0.95, BLANC_M, BLEU_M, BLEU_M, FLOTTE, FLOTTE),
             2: (GOUDRON, GOUDRON, GOUDRON * 1.1, (0.88, 0.70, 0.40), GOUDRON * 1.1, GOUDRON * 1.1, FLOTTE * 0.9, FLOTTE * 0.9, FLOTTE), 3: (FLOTTE * 0.86, FLOTTE * 0.94, FLOTTE, FLOTTE * 0.9, FLOTTE, FLOTTE * 0.95, FLOTTE, FLOTTE, FLOTTE),
             4: (GOUDRON, (0.44, 0.60, 0.52), (0.44, 0.60, 0.52), BLANC_M, (0.44, 0.60, 0.52), (0.44, 0.60, 0.52), FLOTTE, FLOTTE, FLOTTE)}

    def robe(k):
        def choix(r, g_):
            ton = np.asarray(robes[k][min(r, 8)], float)
            use = g_.random() < 0.13                                                        # une planche remplacée, à nu
            return ('bois', FLOTTE * g_.uniform(0.86, 1.0)) if use or np.allclose(ton, FLOTTE, atol=0.15) and ton[0] > 0.7 and ton[2] > 0.7 else ('blanc', ton)
        return choix
    for mur, k in zip(ENCEINTE, (0, 1, 2, 3, 3, 4, 2)):
        flanc_de_navire(m, mur, rng, robe(k))
        cotes_de_navire(m, mur, rng, 'bois', FLOTTE * 0.94, 1.18, 0.90 if mur.haut > 1.5 else 0.5)
        lisse_ = np.array([mur.at(q, mur.haut * 0.985, -0.045) for q in np.linspace(-0.05, mur.long + 0.05, 5)])
        poutre(m, 'bois', lisse_, None, 0.16, 0.085, UP, tints(rng, FLOTTE * 0.97, 0.05), 0.014, rng, 0.8)
    for mur, q, y, r in ((DEVANT_G, 1.05, 1.42, 0.19), (DEVANT_G, 2.25, 1.42, 0.19), (DEVANT_G, 3.45, 1.42, 0.19), (DEVANT_D, 1.30, 1.40, 0.19), (DEVANT_D, 2.55, 1.40, 0.19), (DEVANT_D, 3.80, 1.40, 0.19), (DROITE, 1.2, 1.45, 0.17), (DROITE, 2.4, 1.45, 0.17), (DROITE, 7.6, 1.45, 0.17)):
        hublot_de_navire(m, v, mur, q, y, r, rng)
    planche_de_nom(m, DEVANT_G, 1.95, 1.90, 2.05, rng, 'baleine', BLEU_M * 0.62, penche=-2.0)
    planche_de_nom(m, DEVANT_D, 3.05, 1.88, 2.00, rng, 'rose', ROUGE_M * 0.85, penche=2.5)
    planche_de_nom(m, DROITE, 4.70, 1.42, 1.90, rng, 'poissons', GOUDRON * 0.9, penche=-3.0)
    planche_de_nom(m, FOND, 5.0, 1.55, 2.0, rng, 'ancre', BLEU_M * 0.62, penche=2.0)
    for mur, s0, s1, bas in ((DEVANT_D, 0.35, 2.10, 0.62), (DROITE, 5.6, 7.3, 0.55), (GAUCHE, 1.2, 3.4, 0.60), (FOND, 6.8, 9.0, 0.60)):             # des filets et leurs bouées
        U, V_ = np.meshgrid(np.linspace(0, 1, 19), np.linspace(0, 1, 13), indexing='ij')
        ph = rng.uniform(0, 6.28)
        y = 2.24 - 0.10 * np.sin(np.pi * U * 3) ** 2 - (2.24 - bas) * V_ * (0.72 + 0.28 * np.sin(np.pi * U + 0.4) ** 2)
        P = np.stack([mur.at(q, y_, n_) for q, y_, n_ in zip((s0 + (s1 - s0) * U).ravel(), y.ravel(), (0.095 + 0.030 * np.sin(U * 13 + V_ * 5 + ph) * V_).ravel())]).reshape(U.shape + (3,))
        filet_jete(c, P, (0.50, 0.68, 0.68), 0.92, (), rng)
        for i, q in enumerate(np.linspace(0.08, 0.92, 5)):
            at = P[int(q * 18), 12]
            if i % 2:
                bouee(c, at - UP * 0.08 + mur.n * 0.04, 0.070, 0.17, ((0.80, 0.42, 0.36), (0.96, 0.95, 0.91)))
            else:
                boule(c, 'verre', at + mur.n * 0.05, 0.078, (0.46, 0.80, 0.70), 12, 8)
    for coin, avant, nom, ton, mt, k in ((np.array((-6.93, 0, 6.52)), unit((-1, 0, 0.55)), 'b_cygne', BLANC_M, 'blanc', 7.0), (np.array((6.93, 0, 6.52)), unit((1, 0, 0.42)), 'b_dragon', (0.52, 0.66, 0.60), 'blanc', 7.2)):
        pts = [coin + UP * y + avant * (0.02 + 0.30 * max(0, (y - 1.6) / 1.4) ** 2) for y in (-0.05, 0.9, 1.7, 2.3, 2.8)]                                            # l'étrave et sa figure de proue
        poutre(m, 'bois', pts, None, 0.17, 0.24, np.cross(UP, avant), FLOTTE * 0.9, 0.020, rng, 0.8)
        poser_figure(m, nom, mt, pts[-1] + UP * k * 0.152 + avant * 0.10, unit(avant + UP * 0.06), UP, k, ton, 4600, creux=0.42)
        ligature(m, pts[-1] - UP * 0.02, unit(UP + avant * 0.3), 0.200, 0.20, 0.015, 0.90)
    # --- l'entrée : la mâchoire d'une baleine, la cloche d'un navire ; le mât, sa corbeille et le faux phare
    for sx, x0 in ((-1, -2.66), (1, 2.66)):
        os_courbe(g, [(x0, -0.10, 6.40), (x0 * 1.045, 1.30, 6.42), (x0 * 0.93, 2.90, 6.42), (x0 * 0.58, 4.12, 6.42), (x0 * 0.17, 4.74, 6.42), (-x0 * 0.03, 4.86, 6.42)], (0.21, 0.20, 0.175, 0.145, 0.105, 0.060), rng, 0.74, 11, 22, tint=np.asarray(IVOIRE) * (0.90, 0.90, 0.88))
        for y in (0.45, 1.75):
            ligature(g, (x0 * 1.02, y, 6.42), UP, 0.225, 0.16, 0.014, 0.92)
        etoile(g, (x0 * 1.03 - sx * 0.02, 1.10, 6.42 + 0.215), Z, 0.085)
    ligature(g, (0, 4.80, 6.42), X, 0.115, 0.26, 0.014, 0.92)
    k = Bag()
    cloche(k, 0.0, 0.50, 0.30, 'laiton', (0.82, 0.74, 0.56), None, ('chene', FUME, 0.50), ('forge', FER))
    g.merge(k, (0, 4.44, 6.42), 0)
    for sx in (-1, 1):
        cord(g, [(sx * 0.20, 4.44, 6.42), (sx * 0.17, 4.62, 6.42), (sx * 0.10, 4.72, 6.42)], 0.014, 6, 0.9)
        q = np.array((sx * 1.42, 4.02, 6.44))
        chaine(g, q, q - UP * 0.42, 0.0, 0.05, 0.007)
        g.merge(lampe(3, 1.7, rng), q - UP * 0.42)
    tube(g, 'bois', [MAT - UP * 0.1, MAT + UP * 3.0, MAT + UP * 5.62], (0.165, 0.140, 0.110), 12, tint=FLOTTE * 0.95, rng=rng, bump=0.02)
    for y in (0.9, 2.3, 3.3):
        q = float(np.interp(y, (-0.1, 3.0, 5.62), (0.165, 0.140, 0.110)))
        tournage(g, 'forge', [(q * 0.94, -0.035), (q * 1.05, -0.030), (q * 1.05, 0.030), (q * 0.94, 0.035)], MAT + UP * y, UP, 14, FER)
    nid = tonneau(0.60, 0.82, 16, 'bois', FLOTTE * 0.94, 'fer', rng, dessus=False, dessous=True, contenu=('bois', FLOTTE * 0.7, 0.10))
    g.merge(nid, MAT + UP * 3.86)
    for k_ in range(4):
        a = math.radians(45 + 90 * k_)
        d = np.array((math.sin(a), 0, math.cos(a)))
        poutre(g, 'bois', MAT + d * 0.12 + UP * 3.36, MAT + d * 0.52 + UP * 3.88, 0.07, 0.08, UP, FLOTTE * 0.92, 0.010, rng)
    panier_a_feu(g, MAT + UP * 5.40, rng, 0.42, 0.46, 0.22)
    feu(g, MAT + UP * 5.86, 1.02, 11.0, 3.4, 4.6, (0.9, 6.0))
    haubans(g, [DEVANT_G.at(q, 2.22, -0.04) for q in (0.55, 1.05, 1.55)], MAT + UP * 5.20, rng, 0.40)
    cord(g, [MAT + UP * 5.25, (MAT + UP * 5.25 + np.array((0.35, 4.95, 6.42))) / 2 - UP * 0.10, (0.30, 4.88, 6.42)], 0.013, 5, 0.86)
    sens = -unit((0.90, 0, -0.44))
    etendard(g, MAT + UP * 5.00 + sens * 0.14, sens, 1.35, 1.80, rng, (0.30, 0.37, 0.43), (4, 'arete', (0.94, 0.95, 0.92), 0.86, 0.42), 'toile', 'dents', bord=(0.012, 'corde', 0.86), vent=0.22, bois=('bois', FLOTTE))
    # --- les abris : deux voiles sur leurs rames, une barque retournée
    ecru_ = np.array((0.97, 0.93, 0.83))
    voiles_ = (dict(mat='toile', tint=1.0, bandes=((ecru_, ecru_, (0.80, 0.45, 0.38)), 15), pieces=(((0.60, 0.86, 0.46, 0.84, 'toile', (0.56, 0.66, 0.70), None),), ((0.10, 0.36, 0.50, 0.90, 'toile', (0.62, 0.60, 0.56), None), (0.62, 0.80, 0.16, 0.44, 'toile', (0.56, 0.66, 0.70), None))), rideau_=('toile', ecru_ * 0.96, None)),
               dict(mat='toile', tint=(0.60, 0.72, 0.76), pieces=(((0.10, 0.34, 0.44, 0.84, 'toile', ecru_, None),), ((0.58, 0.88, 0.50, 0.88, 'toile', ecru_, None), (0.10, 0.28, 0.14, 0.46, 'toile', (0.80, 0.45, 0.38), None))), rideau_=('toile', (0.58, 0.69, 0.73), None), motif=(3, 'baleine', (0.95, 0.96, 0.92), 0.46)))
    for (at, cap, w, l), quoi, pale in zip(TENTES[:2], voiles_, ((0.62, 0.30, 0.26), (0.30, 0.46, 0.54))):
        t.merge(tente_d_etoffes(rng, w, 1.95, l, mats_=('bois', FLOTTE), pomme=None, rames=np.array(pale), lampe_=3, tapis_=(0.50, 0.55, 0.56), **quoi), at, cap)
    at, cap, w, l = TENTES[2]
    t.merge(cabane_sous_la_coque(rng, w, 1.93, l, (BLEU_M, BLANC_M, BLEU_M * 0.95, BLEU_M, GOUDRON * 1.05, GOUDRON)), at, cap)
    # --- le feu de bois flotté, les poissons qui grillent
    foyer(f, FEU_, rng, 'galet', (0.72, 0.74, 0.78), 0.50, 13, (0.94, 0.94, 0.92), (0.30, 0.38), 0.72)
    for k_ in range(5):
        a = 2 * math.pi * k_ / 5 + 0.6
        d = np.array((math.sin(a), 0, math.cos(a)))
        A, B = FEU_ + d * 0.78 - UP * 0.03, FEU_ + d * 0.40 + UP * 0.62
        tube(f, 'bois', [A, B], (0.012, 0.008), 6, tint=FLOTTE * 0.9)
        poisson(f, A + (B - A) * 0.62 + d * 0.012, unit(B - A), np.cross(unit(B - A), np.cross(UP, d)), 0.34, (0.92, 0.74, 0.54), (1.0, 0.90, 0.70), rng)
    for (x0, z0), (x1, z1), r in (((1.02, 1.85), (1.18, -0.05), 0.095), ((3.25, -0.42), (1.75, -0.60), 0.085), ((3.98, 0.20), (3.86, 1.85), 0.090), ((3.25, 2.42), (1.70, 2.52), 0.090)):
        bois_flotte(c, (x0, r * 0.9, z0), (x1, r * 0.9, z1), r, rng)
    # --- les prises : coffre, casiers, harpons, ancre
    coffre(c, COFFRE, 3, rng, 0, 1.2, 0.65, 0.80)
    glene(c, COFFRE + (0.30, 0.655, 0.0), 0.17, 4, 0.013, 0.92, rng)
    c.merge(tonneau(0.36, 0.95, 18, 'bois', FLOTTE * 0.95, 'corde', rng, dessus=False, contenu=('lisse', (0.20, 0.32, 0.36), 0.90)), TONNEAU)
    for dx, dz, hx, hz in ((-0.18, -0.10, -0.30, -0.16), (0.10, -0.16, 0.06, -0.20), (0.20, 0.06, 0.34, -0.10), (-0.05, 0.14, -0.10, 0.02)):
        harpon(c, TONNEAU + (dx * 0.6, 0.20, dz * 0.6), TONNEAU + (hx, 1.95 + rng.uniform(0, 0.25), hz), rng, X)
    ancre_marine(c, (0.72, 0.02, -6.00), rng, 1.50, -8, 0.0, (0.72, 0.70, 0.70))
    o = caisse(0.82, 0.60, 0.86, rng, 'bois', FLOTTE * 0.96, 3, 0.004, couvercle=True)
    ferrures(o, 0.82, 0.60, 0.86, (-0.26, 0.26), dessus=True)
    nasse(o, (0.0, 0.64, 0.12), 0.74, 0.21, rng, 6)
    nasse(o, (0.05, 0.64, -0.24), 0.66, 0.18, rng, -8)
    c.merge(o, CAISSE_G, 90)
    o = caisse(0.86, 0.66, 0.86, rng, 'bois', FLOTTE * 0.92, 4, 0.004, couvercle=False)
    ferrures(o, 0.86, 0.66, 0.86, (-0.26, 0.26), dessus=False)
    block(o, 'neige', (0, 0.58, 0), (0.78, 0.08, 0.78), (0.92, 0.95, 0.97), None, 0.02)
    for i in range(9):
        a = rng.uniform(-0.5, 0.5)
        poisson(o, (rng.uniform(-0.22, 0.10), 0.655 + 0.018 * (i % 3), -0.30 + 0.075 * i), unit((math.cos(a), 0.05, math.sin(a) * 0.4)), unit((0.2, 0.35, 1)), 0.36, (0.74, 0.86, 0.94), (1.0, 1.0, 1.0), rng)
    c.merge(o, CAISSE_D, -8)
    g_ = dedans_de(GAUCHE)
    for z, long in ((5.55, 2.0), (5.20, 1.9), (4.85, 1.96)):
        q = g_.s(-6.65, z)
        aviron(c, g_.at(q, 0.05, 0.20), g_.at(q + 0.06, long + 0.25, 0.17), rng, 'bois', FLOTTE, (0.70, 0.36, 0.31) if z == 5.20 else (0.34, 0.50, 0.58))
    d_ = dedans_de(FOND)
    s0, s1 = d_.s(1.62, -6.3), d_.s(3.62, -6.3)                                             # une voile crevée, un nom de navire
    U, V_ = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 13), indexing='ij')
    y = 2.12 - 0.07 * np.sin(np.pi * U * 4) ** 2 - (1.12 + 0.20 * np.sin(U * 5 + 1) + 0.05 * np.sin(U * 31)) * V_
    P = np.stack([d_.at(q, y_, n_) for q, y_, n_ in zip((s0 + (s1 - s0) * U).ravel(), y.ravel(), (0.215 + 0.035 * np.sin(U * 21 + V_ * 2) * (0.3 + V_)).ravel())]).reshape(U.shape + (3,))
    toile(c, P, 'toile', 1.0, rayures=[tuple(((0.97, 0.93, 0.83), (0.97, 0.93, 0.83), (0.44, 0.60, 0.68))[i // 2 % 3]) for i in range(24)])
    planche_de_nom(c, d_, d_.s(0.62, -6.3), 1.88, 1.6, rng, 'baleine', ROUGE_M * 0.85, penche=2.0, n=0.215)
    planche_de_nom(c, d_, d_.s(4.62, -6.3), 1.92, 1.6, rng, 'ancre', BLEU_M * 0.62, penche=-2.0, n=0.215)
    q = d_.s(5.75, -6.3)
    bouclier(c, d_.at(q, 1.35, 0.20), d_.n, 0.40, rng, 'cible', (BLANC_M * 0.95, ROUGE_M), 15.0, ('laiton', BRONZE), (0.34, 0.32, 0.31))
    for x, y in ((6.15, 1.05), (-3.80, 1.75)):
        bouee(c, d_.at(d_.s(x, -6.3), y, 0.24), 0.12, 0.30, ((0.80, 0.42, 0.36), (0.96, 0.95, 0.91)))
    herbes(p, rng, (6,), (0.35, 0.65), (0.94, 0.98, 0.84), 0.95)


CHOIX = {'numero': 117, 'element': 'Le camp de bandits', 'boite': (14.0, 6.0, 13.0), 'choix': {
    1: {'titre': 'Le repaire aux crânes', 'texte': "pieux durcis au feu, ronces, crâne de bête géante sur l'entrée, cage pendue, tentes de cuir sombre, étendard au bélier", 'fait': cranes},
    2: {'titre': 'Le camp des pillards', 'texte': "tout est volé : portes, vitraux, côtés de chariots, enseignes, réverbère, tapis de palais, tentes de foire rapiécées", 'fait': pillards},
    3: {'titre': 'Le fort des naufrageurs', 'texte': "murs taillés dans des navires perdus, côtes dressées, mâchoire de baleine, cloche, faux phare en tête de mât, barque retournée", 'fait': naufrageurs}}}


def rangs(chef=('bandit_chief', 0), homme=('bandit', 0), **k):
    vue_ = {'scene': 2, 'creux': [-6.4, 6.4, -6.0, 6.0], 'lentille': 28, **k}
    qui = [[chef[0], 1.15, 3.35, 25, 0, '', 0.0, {'breed': chef[1]}], [homme[0], -1.35, 7.75, 20, 1, '', 0.0, {'breed': homme[1]}]]
    return [(940, [{**vue_, 'look': [-0.35, 2.0, 0.9], 'half': 7.0, 'cap': 27, 'plongee': 24, 'large': 1.48, 'gens': qui}, {**vue_, 'look': [0.35, 2.55, 6.3], 'half': 3.6, 'cap': -20, 'plongee': 5, 'large': 1.00, 'lentille': 34, 'gens': qui}]),
            (640, [{**vue_, 'look': [2.2, 0.95, -2.4], 'half': 2.75, 'cap': -35, 'plongee': 12, 'large': 1.40, 'lentille': 36}, {**vue_, 'look': [0.2, 1.8, -0.4], 'half': 6.9, 'cap': 212, 'plongee': 26, 'large': 1.18},
                   {**vue_, 'nuit': 1, 'look': [0.0, 1.9, 0.6], 'half': 6.5, 'cap': 24, 'plongee': 22, 'large': 1.42, 'clarte': 1.5, 'gens': qui}])]


CHOIX['choix'][2]['vues'] = {'rangs': rangs(('bandit_chief', 1), ('bandit', 1))}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(('wreck_master', 0), ('wrecker', 0), scene=3)}
VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:bandit_camp', 'cap': 28, 'plongee': 26}, 'groupe': [('r0_0', 1.0)], 'rangs': rangs()}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
