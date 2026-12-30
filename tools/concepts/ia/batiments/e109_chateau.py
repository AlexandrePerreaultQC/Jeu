"""109. Le château au milieu de l'île, dans l'esprit de la citadelle noire (42.2). Les tailles sont celles du jeu (town_catalog.gd CITADEL,
throne_hall.gd) : portes, murs de 11 m, tours d'angle, salle du trône et ses tourelles, donjon et sa haute tour. Pour les photos, l'enceinte
est rapprochée et raccourcie : la porte est à z = 20, la salle du trône commence à z = 0, le donjon est derrière.
Des parties séparées : sol, porte, mur, tour, salle, donjon.
python e109_chateau.py <dossier> [choix] [brouillon]"""
import sys

from citadelle import *  # noqa: F401,F403
from e92_lanternes import brasero_1, brasero_2, brasero_3
from e103_manoir import ancre_marine

SANG = (0.74, 0.11, 0.12)
G = 4.4                                                                                                            # demi-longueur du mur de la porte, entre ses deux tours


def morceaux(e):
    e.pose, e.finesse, e.ground = False, 230, lambda x, z: np.full(np.shape(x), -4.6)                               # il apporte son plateau
    return [e.partie(n) for n in ('sol', 'porte', 'mur', 'tour', 'salle', 'donjon')]


def mat_et_fanion(b, at, haut, long, large, fam, embleme, rng, champ, dessin, fer=('forge', FER), cap=14):
    """Une hampe et son grand fanion, au sommet d'un toit."""
    at = np.asarray(at, float)
    tube(b, fer[0], [at - UP * 0.4, at + UP * haut], (0.075, 0.035), 7, tint=fer[1])
    o = Bag()
    fanion(o, (0.05, haut - 0.08, 0), X, long, large, fam, embleme, rng, tint=champ, bord=dessin)
    b.merge(o, at, cap)
    boule(b, fer[0], at + UP * haut, 0.10, fer[1], 9, 5)


def lucarne_ardente(b, c, cap, r, y, k, rng, cv, bois, mat='ardoise'):
    """Une petite lucarne éclairée, plantée dans un toit rond (r : son nez, y : le bas de sa baie)."""
    o = Bag()
    block(o, bois[0], (0, 0.75 * k, -0.9 * k), (1.10 * k, 1.60 * k, 1.8 * k), tints(rng, bois[1], 0.05), None, 0.02, 0.004, rng, 0.2)
    m = Mur((-0.55 * k, 0, 0.0), (0.55 * k, 0, 0.0), 1.6 * k)
    baie_ardente(o, m, 0.55 * k, 0.10 * k, 0.62 * k, 1.25 * k, rng, 'taille', (0.60, 0.61, 0.66), 0.01, None, 0.12 * k, 0.07, 0.16 * k, False, meneau=False)
    p, _ = pignonnet(rng, 0.74 * k, 0.34 * k, 1.75, {**cv, 'rang': 0.26 * k, 'large': 0.22 * k, 'epais': 0.02}, bois, None, None, 0.4, 0.0, 0.12 * k, None, 1.7 * k)
    o.merge(p, (0, 1.40 * k, 0.0))
    b.merge(o, np.array((c[0], y, c[1])) + turn(cap) @ np.array((0, 0, r)), cap)


# --- 1. La citadelle des corbeaux -----------------------------------------------------------------------------------------------------

class Corbeaux:
    """La pierre noire de 109.1 : ses teintes, ses appareils, ses tours. Sert à la planche et au château du jeu (forteresse.py)."""
    PI, BAS, TR, AR = np.array((0.46, 0.47, 0.54)), np.array((0.40, 0.41, 0.47)), np.array((0.64, 0.66, 0.73)), np.array((0.44, 0.50, 0.67))
    CR = np.array((0.56, 0.58, 0.66))
    PIQ, AG, F = (0.52, 0.53, 0.58), (0.90, 0.92, 0.98), np.array((0.34, 0.34, 0.38))
    CV = dict(mat='ardoise', tint=AR, forme='pointu', mousse=0.0, spread=0.10)
    JO = PI * 0.42

    def __init__(self, rng, pied=0.62, assise=(0.06, 0.30)):
        """pied : de combien le socle de roche d'une tour déborde ; assise : la saillie de ses moellons."""
        self.rng, self.pied, self.assise = rng, pied, assise

    def pierre(self, o, m, y0, y1, **q):
        return appareiller(o, m, y0, y1, self.rng, 0.58, (0.8, 1.7), 'taille', self.PI, (0.0, 0.045), 0.024, 0.016, spread=0.12, fond=self.JO, **q)

    def roche(self, o, m, y1, **q):
        return moellons(o, m, 0, y1, self.rng, (1.45, 0.92), self.BAS, profond=self.assise, bevel=0.08, mousse=0.15, spread=0.13, joint=(0.20, 0.20, 0.23), **q)

    def tour(self, o, c, r, top, rh, baies=(), n=14, nerv=8, lucarnes=4, y0=0.0, pied=True, champ=None, long=2.4):
        rng, PI, TR, PIQ = self.rng, self.PI, self.TR, self.PIQ
        if pied:
            self.roche(o, MurRond(c, r + self.pied, 3.2, fruit=self.pied * 0.26), 3.2)
        f = MurRond(c, r, top)
        h = top - y0
        self.pierre(o, f, max(y0, 2.0) if pied else y0, top - 1.6)
        moulure(o, f, y0 + h * 0.52, 0.42, 0.20, rng, 'bandeau', tint=TR, pas=1.3)
        for i in range(nerv):
            pl = f.plat(360 * (i + 0.5) / nerv, 1.0)
            pilastre(o, pl, 0.5, 0.15 * r + 0.10, y0 + (1.6 if pied else 0), y0 + h * 0.52, 0.10 * r + 0.12, rng, 'taille', PI * 1.10, fin=1.0)
            pilastre(o, pl, 0.5, 0.10 * r + 0.08, y0 + h * 0.52 + 0.4, top - 2.9, 0.20, rng, 'taille', PI * 1.10)
        modillons(o, f, top - 2.95, 1.05, 0.70, rng, 2 * math.pi * r / (n * 2), 0.30, tint=TR, bord=0.0)
        g = MurRond(c, r + 0.68, 2.0, base=top - 1.92)
        moulure(o, g, 0.0, 0.30, 0.12, rng, 'tore', tint=TR, pas=1.2)
        self.pierre(o, g, 0.28, 1.94)
        anneau_plein(o, c, r - 0.5, r + 0.68, top + 0.01, 'taille', PI * 0.9)
        couronne(o, c, r + 0.68, top, n, rng, 'taille', PI, 'croc', 1.05, 0.52, 0.56, self.CR, PIQ)
        toit_rond(o, c, [(r + 0.05, top + 0.02), (r * 0.88, top + rh * 0.09), (r * 0.52, top + rh * 0.42), (r * 0.21, top + rh * 0.76), (0.03, top + rh)], rng, 'ardoise', self.AR, 0.42, 0.34, 0.03, forme='pointu', spread=0.12, mousse=0.06)
        for i in range(lucarnes):
            lucarne_ardente(o, c, 45 + 360 * i / lucarnes, r * 0.78, top + rh * 0.13, 0.22 * r + 0.25, rng, self.CV, ('chene', self.F))
        tournage(o, 'forge', [(0.30, -0.9), (0.20, -0.2), (0.24, -0.1), (0.10, 0.1), (0.0, 0.9)], (c[0], top + rh, c[1]), UP, 8, PIQ)
        for cap, y, bw, bh in baies:
            baie_ardente(o, f.plat(cap, 3.0), 1.5, y, bw, bh, rng, 'taille', TR, 0.02, None, 0.24, 0.16)
        if champ:
            mat_et_fanion(o, (c[0], top + rh + 0.5, c[1]), long * 1.25, long, long * 0.46, 1, 'corbeau', rng, champ, self.AG)

    def couronnement(self, p, z):
        """Au-dessus de la porte : une couronne de fer entre deux corbeaux qui s'envolent."""
        rng, PI, TR = self.rng, self.PI, self.TR
        block(p, 'taille', (0, 15.0, z), (3.0, 0.8, 2.2), TR, None, 0.06, 0.008, rng, 0.2)
        couronne_royale(p, (0, 15.4, z), 1.25, 2.3, rng, 'forge', (0.62, 0.64, 0.70), 6)
        for sg in (-1, 1):
            block(p, 'taille', (sg * 2.75, 15.3, z + 0.3), (1.35, 1.3, 1.35), TR, None, 0.06, 0.008, rng, 0.2)
            sculpture(p, 'envol', 'taille', (sg * 2.75, 15.95, z + 0.3), unit((sg * 0.45, 0, 1)), UP, tint=PI * 1.05, triangles=6000, taille=22.0)

    def corbeau(self, p, at, sg):
        """Un corbeau de pierre sur son socle, la tête un peu tournée vers le chemin."""
        rng, PI, TR, AG = self.rng, self.PI, self.TR, self.AG
        q = np.asarray(at, float)
        for y, l, h in ((0.35, 2.7, 0.7), (1.75, 1.9, 2.1), (2.95, 2.3, 0.35)):
            block(p, 'taille', q + UP * y, (l, h, l), tints(rng, TR if y != 1.75 else PI * 1.1, 0.04), None, 0.07, 0.008, rng, 0.2)
        signe(p, 1, 'betes', q + UP * 1.75 + Z * 0.96, Z, 1.35, UP, AG)
        sculpture(p, 'corbeau', 'taille', q + UP * 3.12, unit((-sg * 0.35, 0, 1)), UP, 3.0, PI * 1.05, 3000)

    def donjon(self, d):
        """Le corps de logis, ses échauguettes, la haute tour et ses clochetons ; il se dresse en ZD."""
        rng, PI, TR, AR, JO, PIQ = self.rng, self.PI, self.TR, self.AR, self.JO, self.PIQ
        c = Corps(WD, DD, HD, 1.75, (0, ZD))
        for i, m in enumerate(c.murs):
            appareiller(d, m, 0, 99 if m.pignon else HD, rng, 0.62, (0.9, 1.9), 'taille', PI, (0.0, 0.045), 0.024, 0.016, spread=0.12, fond=JO)
            if not m.pignon:
                modillons(d, m, HD - 1.55, 0.85, 0.58, rng, 0.92, 0.28, tint=TR)
                moulure(d, m, HD - 0.70, 0.62, 0.72, rng, 'corniche', tint=TR, pas=1.3)
                moulure(d, m, 17.2, 0.40, 0.24, rng, 'bandeau', tint=TR, pas=1.3)
                for x in (0.9, 5.55, WD - 5.55, WD - 0.9):
                    pilastre(d, m, x, 1.0, 0.0, 22.6, 0.55, rng, 'taille', PI * 1.1, 1.15)
                for x in (3.2, 7.1, WD - 7.1, WD - 3.2):
                    baie_ardente(d, m, x, 11.8, 1.35, 4.0, rng, 'taille', TR, 0.02, None, 0.30, 0.22, 0.30)
                    baie_ardente(d, m, x, 18.3, 1.35, 4.4, rng, 'taille', TR, 0.02, None, 0.30, 0.22, 0.30)
        y = couvrir(d, c, rng, 0.75, 0.35, 'ardoise', AR, 0.42, 0.34, 0.03, 'pointu', 0.0, 0.12, chevrons=3.0, coule=0.0, leve=0.20, bois=('chene', (0.27, 0.29, 0.35)))
        crete(d, -WD / 2, WD / 2, y + 0.05, ZD, rng, 1.0, 0.8, None, PIQ)
        for sx in (-1, 1):
            for sz in (-1, 1):
                c2, h = (sx * WD / 2, ZD + sz * DD / 2), 15.4 if sx * sz > 0 else 12.6
                culot(d, c2, 1.80, 12.6, 15.2, rng, 'taille', TR, 6, 0.10, 22)
                ec = MurRond(c2, 1.72, h, base=15.1)
                self.pierre(d, ec, 0, h)
                for a in (0, 90 * sx):
                    baie_ardente(d, ec.plat(a, 1.6, 0.0, h * 0.45), 0.8, 0.0, 0.62, 2.0, rng, 'taille', TR, 0.02, None, 0.17, 0.12, meneau=False)
                modillons(d, ec, h - 1.0, 0.55, 0.36, rng, 0.75, 0.22, tint=TR, bord=0.0)
                moulure(d, ec, h - 0.45, 0.45, 0.44, rng, 'corniche', tint=TR, pas=0.9)
                toit_rond(d, c2, [(2.30, 15.1 + h - 0.02), (1.95, 15.1 + h + 0.75), (1.05, 15.1 + h + 3.4), (0.40, 15.1 + h + 6.2), (0.03, 15.1 + h + 8.0)], rng, 'ardoise', AR, 0.36, 0.30, 0.026, forme='pointu', spread=0.12)
                tournage(d, 'forge', [(0.16, -0.6), (0.10, 0.0), (0.0, 1.5)], (c2[0], 15.1 + h + 8.0, c2[1]), UP, 7, PIQ)
        self.tour(d, (0, ZD), RD, TD, FD, [(a, y_, 1.15, 3.6) for a in (0, 90, -90, 180) for y_ in (30.0,)] + [(0, 12.4, 1.15, 3.8), (0, 19.2, 1.15, 3.8)], 12, 8, 4)
        for i in range(4):                                                                                             # quatre clochetons serrés contre la flèche
            q = turn(45 + 90 * i) @ np.array((0, 0, RD + 0.75))
            c2 = (q[0], ZD + q[2])
            culot(d, c2, 0.98, TD - 6.4, TD - 4.6, rng, 'taille', TR, 5, 0.08, 18)
            ec = MurRond(c2, 0.94, 7.2, base=TD - 4.65)
            self.pierre(d, ec, 0, 7.2)
            moulure(d, ec, 6.85, 0.36, 0.28, rng, 'corniche', tint=TR, pas=0.8)
            baie_ardente(d, ec.plat(45 + 90 * i, 1.2, 0.0, 4.2), 0.6, 0.0, 0.42, 1.7, rng, 'taille', TR, 0.02, None, 0.13, 0.09, meneau=False)
            toit_rond(d, c2, [(1.32, TD + 2.5), (1.10, TD + 3.0), (0.55, TD + 5.0), (0.03, TD + 8.4)], rng, 'ardoise', AR, 0.32, 0.26, 0.022, forme='pointu', spread=0.12)
            tournage(d, 'forge', [(0.10, -0.4), (0.07, 0.0), (0.0, 1.1)], (c2[0], TD + 8.4, c2[1]), UP, 6, PIQ)
        girouette(d, (0, TD + FD + 0.2, ZD), rng, 'corbeau', 3.6, 35, 2.4)


def corbeaux(e):
    s, p, w, t, k, d = morceaux(e)
    rng = e.rng
    noir = Corbeaux(rng)
    PI, TR, AR, CR, PIQ, AG, F, JO = noir.PI, noir.TR, noir.AR, noir.CR, noir.PIQ, noir.AG, noir.F, noir.JO
    pierre, roche, tour = noir.pierre, noir.roche, noir.tour

    plateau(s, rng)

    def garde_corps(o, m, sg):
        appareiller(o, m, 4.6, 5.5, rng, 0.45, (0.7, 1.3), 'taille', PI, (0.0, 0.03), 0.02, 0.014, spread=0.10, fond=JO)
        q = Mur(m.b - m.n * 0.45, m.a - m.n * 0.45, 5.5)
        appareiller(o, q, 4.6, 5.5, rng, 0.45, (0.7, 1.3), 'taille', PI, (0.0, 0.03), 0.02, 0.014, spread=0.10, fond=JO)
        poutre(o, 'taille', m.at(0, 5.54, -0.22), m.at(m.long, 5.54, -0.22), 0.66, 0.16, UP, TR, 0.04, rng)
        for x in np.linspace(0.4, m.long - 0.4, 5):
            c = m.at(x, 5.6, -0.22)
            block(o, 'taille', c - UP * 0.4, (0.95, 1.5, 0.95), tints(rng, PI * 1.1, 0.05), None, 0.05, 0.006, rng, 0.2)
            pointe(o, 'taille', c + UP * 0.34, 0.90, 0.90, 0.85, 0, tints(rng, TR, 0.05), PIQ)
    chaussee(s, rng, 'taille', PI, TR, garde_corps)

    # --- la porte : une ogive entre deux tours, la herse à demi levée, une couronne de fer entre deux corbeaux
    for sg in (-1, 1):
        c = (sg * XP, Z0)
        tour(p, c, RP, HP, TP, [(sg * a, y, 0.85, 2.5) for a in (45,) for y in (5.0, 11.2)] + [(-sg * 45, 11.2, 0.85, 2.5)], 11, 8, 4, champ=SANG)
        banniere(p, MurRond(c, RP, HP).plat(0, 3.0), 1.5, 14.0, 1.9, 6.8, rng, 1, 'corbeau', SANG, AG, (0.70, 0.72, 0.80), 'queue', 0.78, frise_=('runes', (0.87,)), pommes=('forge', FER_CLAIR), taille=0.74)
    arc = Ogive(4.7)
    for z, sens in ((Z0 + 2.4, 1), (Z0 - 2.4, -1)):
        f = Mur((-G * sens, 0, z), (G * sens, 0, z), 14.0)
        f.percer(G - 3.2, G + 3.2, 0, 8.0)
        pierre(p, f, 0, 12.8)
        tympan(p, f, G - 3.2, 6.4, 0.0, arc_plein(6.4, 8.0, arc), 8.0, 'taille', PI, 0.0, rng, 24)
        voussoirs(p, f, G, 0, 6.4, 8.0, arc, 0.52, 0.34, rng, 'taille', TR, 26)
        if sens > 0:
            voussoirs(p, f, G, 0, 7.44, 8.58, Ogive(5.3), 0.40, 0.16, rng, 'taille', PI * 1.2, 28)
            for x in (-1.75, 0, 1.75):
                baie_ardente(p, f, G + x, 9.35, 0.85, 1.95, rng, 'taille', TR, 0.02, None, 0.20, 0.14)
        modillons(p, f, 12.0, 0.85, 0.62, rng, 0.82, 0.28, tint=TR)
        g = f.decale(0.60)
        pierre(p, g, 12.8, 14.6)
        moulure(p, g, 12.62, 0.30, 0.14, rng, 'tore', tint=TR)
        moulure(p, g, 14.45, 0.26, 0.18, rng, 'bandeau', tint=TR)
    dallage(p, -G, G, Z0 + 3.0, Z0 - 3.0, 14.68, rng, 'taille', PI * 0.95, (1.0, 0.9))
    passage(p, Z0 + 2.4, Z0 - 2.4, 6.4, 8.0, arc, rng, 'taille', PI, 3, TR)
    herse(p, Z0 + 1.5, 6.4, 8.0, arc, rng, 1.35)
    m = Mur((-3.2, 0, Z0 + 0.6), (3.2, 0, Z0 + 0.6), 8.0)
    for sg in (-1, 1):
        poser_vantail(p, m, 0.10 if sg < 0 else 6.30, 0.04, 0.0, vantail(rng, 3.1, 4.4, np.asarray(FUME) * 1.4, 'chene', 'planches', None, (FER_CLAIR, 'crosses'), 0.22), -88, droite=sg > 0)
    noir.couronnement(p, Z0 + 1.7)
    for sg in (-1, 1):
        noir.corbeau(p, (sg * 6.6, 0, Z0 + 8.4), sg)                                                           # deux corbeaux de pierre sur le chemin
        o = Bag()
        brasero_1(o, rng)
        p.merge(o, (sg * 5.2, 0, Z0 + 5.4), scale=1.9)
        lueur_de(p, (sg * 5.2, 3.5, Z0 + 6.2), 'ff9a48', 15, 2.4)

    # --- l'enceinte
    for x0, x1 in ((-XC + 5.2, -XP - 3.0), (XP + 3.0, XC - 5.2)):
        m, q = Mur((x0, 0, Z0 + 2), (x1, 0, Z0 + 2), 11), Mur((x1, 0, Z0 - 2), (x0, 0, Z0 - 2), 11)
        roche(w, m.decale(0.50), 2.9)
        pierre(w, m, 1.8, 9.4)
        appareiller(w, q, 0, 11, rng, 0.75, (1.0, 2.2), 'taille', PI, (0.0, 0.04), 0.024, 0.016, spread=0.12, fond=JO)
        modillons(w, m, 8.35, 1.0, 0.70, rng, 1.0, 0.30, tint=TR)
        g = m.decale(0.68)
        moulure(w, g, 9.25, 0.30, 0.14, rng, 'tore', tint=TR)
        pierre(w, g, 9.5, 11.0)
        dallage(w, x0, x1, Z0 + 2.7, Z0 - 2, 11.0, rng, 'taille', PI * 0.95, (1.1, 0.95))
        creneaux(w, x0, x1, Z0 + 2.68, 11.0, 1, rng, 'taille', PI, 'croc', 2.0, 1.05, 0.55, 0.58, CR, PIQ)
        creneaux(w, x0, x1, Z0 - 2.0, 11.0, -1, rng, 'taille', PI, 'carre', 2.0, 0.60, 0.45, 0.58, TR)
        L = m.long
        for i in range(4):
            pilastre(w, m, L * (0.06 + 0.88 * i / 3), 1.15, 1.9, 7.4, 0.85, rng, 'taille', PI * 1.10, fin=1.3, chute=0.25)
        for i in range(3):
            c = L * (0.06 + 0.88 * (i + 0.5) / 3)
            if i % 2 == 0:
                baie_ardente(w, m, c, 4.6, 0.70, 2.3, rng, 'taille', TR, 0.02, None, 0.24, 0.16)
            else:
                banniere(w, m, c, 8.1, 1.9, 5.4, rng, 1, 'corbeau', SANG, AG, (0.70, 0.72, 0.80), 'queue', 0.40, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR), taille=0.74)
    for sg in (-1, 1):
        tour(t, (sg * XC, Z0), RC, HC, TC, [(a, y, 1.05, 3.2) for a in (0, sg * 45, -sg * 45) for y in ((6.0, 13.0) if a == 0 else (13.0,))], 18, 8, 4, champ=SANG, long=3.4)

    # --- la salle du trône
    m = Mur((-XS, 0, 0), (XS, 0, 0), 11)
    porte(k, m, XS, 7.0, 7.0, rng, ('chene', np.asarray(FUME) * 1.45), ('chene', F), 0.2, Ogive(4.6), 0, 'planches', (FER_CLAIR, 'crosses'), 0.7, 0.0, ('taille', PI * 0.7), encadre=False, deux=True, seuil=('taille', TR))
    roche(k, m.decale(0.42), 2.4, trous=[(XS - 4.6, XS + 4.6, 0, 4)])
    pierre(k, m, 0, 9.6)
    tympan(k, m, XS - 3.5, 7.0, 0.0, arc_plein(7.0, 7.0, Ogive(4.6)), 7.0, 'taille', PI, 0.0, rng, 24)
    voussoirs(k, m, XS, 0, 7.0, 7.0, Ogive(4.6), 0.55, 0.42, rng, 'taille', TR, 26)
    voussoirs(k, m, XS, 0, 8.1, 7.62, Ogive(5.2), 0.42, 0.22, rng, 'taille', PI * 1.2, 28)
    for q, n_ in ((Mur((XS, 0, 0), (XS, 0, -44), 11), 9), (Mur((-XS, 0, -44), (-XS, 0, 0), 11), 9)):
        appareiller(k, q, 0, 11, rng, 0.85, (1.1, 2.4), 'taille', PI, (0.0, 0.05), 0.024, 0.016, spread=0.12, fond=JO)
        for i in range(1, n_ - 1):
            pilastre(k, q, q.long * i / (n_ - 1), 1.1, 0, 8.6, 0.8, rng, 'taille', PI * 1.1, 1.4, fin=1.2)
    modillons(k, m, 8.6, 0.95, 0.62, rng, 1.05, 0.30, tint=TR)
    g = m.decale(0.60)
    pierre(k, g, 9.5, 11.0)
    moulure(k, g, 9.35, 0.28, 0.12, rng, 'tore', tint=TR)
    for x0, x1, z, sens in ((-18.4, 18.4, 0.6, 1),):
        creneaux(k, x0, x1, z, 11.0, sens, rng, 'taille', PI, 'croc', 2.0, 1.05, 0.55, 0.58, CR, PIQ)
    dallage(k, -XS, XS, 0.6, -4.0, 11.0, rng, 'taille', PI * 0.95, (1.3, 1.2))
    for sg in (-1, 1):
        for x in (6.4, 11.6, 16.6):
            pilastre(k, m, XS + sg * x, 1.2, 1.4, 7.6, 0.80, rng, 'taille', PI * 1.1, fin=1.1)
        for x in (9.0, 14.1):
            banniere(k, m, XS + sg * x, 8.4, 2.0, 5.7, rng, 1, 'corbeau', SANG, AG, (0.70, 0.72, 0.80), 'queue', 0.42, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR), taille=0.74)
        q = np.array((sg * 5.5, 4.4, 0.8))
        tube(k, 'forge', [q - Z * 0.8, q - Z * 0.3 + UP * 0.5, q + UP * 0.2], 0.05, 6, 9, tint=FER)
        k.merge(lanterne(1, 2.6, rng), q + UP * 0.18)
        for z in (0, -44):
            tour(k, (sg * XS, z), RS, HS, TS, [(a, y, 0.95, 2.8) for a in (0, 45, -45) for y in ((4.0, 13.0) if a == 0 else (13.0,))] if z == 0 else [(0, 14.0, 0.9, 2.6)], 12, 8, 4, pied=z == 0, champ=SANG, long=2.8)
        o = Bag()
        brasero_1(o, rng)
        k.merge(o, (sg * 6.4, 0, 3.0), scale=1.7)
    marches(k, 0.55, 3, 9.5, rng, 'taille', TR, 0.16, 0.55)
    salle_a_ciel_ouvert(k, rng, 'taille', PI, JO)

    noir.donjon(d)
    for q in ((0, 14.0, ZD + 9), (0, 33.0, ZD + 9)):
        lueur_de(d, q, 'ff8038', 22, 2.0)


# --- 2. La forteresse de la couronne ------------------------------------------------------------------------------------------------------

FEUX = dict(bord=((0.78, 0.09, 0.06), (0.62, 0.06, 0.05)), fond=((0.98, 0.42, 0.08), (0.94, 0.33, 0.07)), motif=((1.0, 0.72, 0.20),), halo=((1.0, 0.56, 0.13),), coeur=((1.0, 0.95, 0.78),))
POURPRE, JAUNE = np.array((0.50, 0.15, 0.16)), np.array((0.74, 0.56, 0.28))


def tuiles_en_zigzag(n, pas, fond):
    """Des tuiles vernissées : des bandes brisées, pourpre et or, sur un fond sombre."""
    def dessin(a, s, c):
        q = np.asarray(c, float) / np.maximum(np.asarray(fond, float), 1e-6)
        v = ((s + abs((a / (2 * math.pi) * n) % 1.0 - 0.5) * 1.3 * pas) / pas) % 1.0
        return np.clip((JAUNE if v < 0.17 else POURPRE if v < 0.52 else np.asarray(fond)) * (0.4 + 0.6 * q), 0, 1)
    return dessin


def couronnee(e):
    s, p, w, t, k, d = morceaux(e)
    rng = e.rng
    PI, BAS, TR = np.array((0.49, 0.47, 0.53)), np.array((0.42, 0.40, 0.46)), np.array((0.77, 0.73, 0.67))
    NU, F, JO = np.array((0.38, 0.37, 0.46)), np.array((0.40, 0.30, 0.25)), np.array((0.27, 0.25, 0.28))
    CV = dict(mat='tuile', tint=NU, forme='ecaille', mousse=0.0, spread=0.10)
    CHAMP = (0.66, 0.10, 0.12)
    pierre = lambda o, m, y0, y1, **q: appareiller(o, m, y0, y1, rng, 0.60, (0.9, 1.7), 'taille', PI, (0.0, 0.030), 0.026, 0.014, spread=0.08, fond=JO, **q)
    rond = lambda large: large * 0.62

    def pinacle_d_or(o, at, haut, r):
        pinacle(o, at, haut, r, rng, 'taille', TR, 'or')

    def tour(o, c, r, top, rh, baies=(), n=12, lucarnes=4, pied=True, y0=0.0, long=2.4, dore=True, zig=7):
        if pied:
            q = MurRond(c, r + 0.72, 2.7, fruit=0.24)
            appareiller(o, q, 0, 2.7, rng, 0.66, (1.0, 1.9), 'taille', BAS, (0.02, 0.09), 0.045, 0.02, spread=0.09, fond=JO)
            moulure(o, MurRond(c, r + 0.02, 4), 2.60, 0.36, 0.20, rng, 'tore', tint=TR, pas=1.2)
        f = MurRond(c, r, top)
        h = top - y0
        pierre(o, f, 2.4 if pied else y0, top - 1.7)
        ym = y0 + h * 0.52
        for y in (ym, ym + 1.05):
            moulure(o, f, y, 0.34, 0.20, rng, 'bandeau', tint=TR, pas=1.3)
        a = np.linspace(0, 2 * np.pi, 49)                                                                          # entre les deux bandeaux, une frise dorée
        P = np.stack([np.stack([c[0] + np.sin(a) * (r + 0.05), np.full(49, y), c[1] + np.cos(a) * (r + 0.05)], 1) for y in (ym + 0.33, ym + 1.06)], 1)
        grid(o, 'taille', P, P[..., :2] / np.asarray(TILE['taille']), np.broadcast_to(teinte(CHAMP) * 0.75, P.shape), np.repeat(np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None], 2, 1), False)
        frise_de_tour(o, 2, 'arcs', c, r + 0.055, ym + 0.38, ym + 1.02, DORE)
        modillons(o, f, top - 2.95, 1.10, 0.74, rng, 2 * math.pi * r / (n * 2), 0.34, tint=TR, bord=0.0)
        g = MurRond(c, r + 0.72, 2.0, base=top - 1.88)
        moulure(o, g, 0.0, 0.30, 0.12, rng, 'tore', tint=TR, pas=1.2)
        pierre(o, g, 0.28, 1.70)
        moulure(o, g, 1.66, 0.26, 0.10, rng, 'bandeau', tint=TR, pas=1.2)
        anneau_plein(o, c, r - 0.5, r + 0.72, top + 0.01, 'taille', PI * 0.9)
        couronne(o, c, r + 0.72, top, n, rng, 'taille', PI, 'carre', 1.05, 0.52, 0.58, TR)
        for i in range(0, n, 2):
            q = turn(360.0 * i / n) @ np.array((0, 0, r + 0.46))
            tournage(o, 'laiton', np.array([(0.10, 0.0), (0.13, 0.05), (0.07, 0.10), (0.17, 0.27), (0.17, 0.36), (0.06, 0.52), (0.0, 0.74)]), (c[0] + q[0], top + 1.40, c[1] + q[2]), UP, 9, OR)
        toit_rond(o, c, [(r + 0.02, top + 0.02), (r * 0.84, top + rh * 0.10), (r * 0.50, top + rh * 0.42), (r * 0.21, top + rh * 0.75), (0.04, top + rh)], rng, 'tuile', NU, 0.40, 0.34, 0.032, forme='ecaille', spread=0.09,
                  dessin=tuiles_en_zigzag(zig, rh * 0.36, NU))
        for i in range(lucarnes):
            lucarne_ardente(o, c, 45 + 360 * i / lucarnes, r * 0.76, top + rh * 0.13, 0.20 * r + 0.25, rng, CV, ('chene', F), 'tuile')
        yb = top + rh * 0.845
        couronne_royale(o, (c[0], yb, c[1]), 0.125 * r + 0.16, 0.30 * r * 0.55 + 0.35, rng, 'laiton', OR, 5, (0.86, 0.10, 0.12), 0.05)
        tournage(o, 'laiton', np.array([(0.16, -0.5), (0.13, -0.05), (0.24, 0.05), (0.10, 0.16), (0.27, 0.42), (0.27, 0.56), (0.08, 0.78), (0.0, 1.0)]) * (0.8 + 0.05 * r), (c[0], top + rh, c[1]), UP, 10, OR)
        for cap, y, bw, bh in baies:
            baie_ardente(o, f.plat(cap, 3.0), 1.5, y, bw, bh, rng, 'taille', TR, 0.02, bw * 0.62, 0.26, 0.16)
        if long:
            mat_et_fanion(o, (c[0], top + rh + 0.9, c[1]), long * 1.2, long, long * 0.46, 2, 'soleil', rng, CHAMP, DORE, ('laiton', VIEIL_OR))

    plateau(s, rng)

    def garde_corps(o, m, sg):
        pts = [m.at(x, 4.6, -0.30) for x in (0.6, m.long - 0.6)]
        balustrade(o, pts, 1.15, rng, 'taille', TR, 'balustre', 0.55, 0.13, False)
        for x in np.linspace(0.5, m.long - 0.5, 5):
            c = m.at(x, 4.6, -0.30)
            block(o, 'taille', c + UP * 0.70, (0.80, 1.44, 0.80), tints(rng, PI * 1.12, 0.05), None, 0.05, 0.006, rng, 0.2)
            block(o, 'taille', c + UP * 1.48, (1.0, 0.16, 1.0), TR, None, 0.04)
            tournage(o, 'laiton', np.array([(0.18, 0.0), (0.12, 0.08), (0.27, 0.36), (0.27, 0.52), (0.08, 0.78), (0.0, 0.95)]), c + UP * 1.55, UP, 10, OR)
    chaussee(s, rng, 'taille', PI, TR, garde_corps)

    # --- la porte : trois rangs de claveaux, l'écu, la couronne d'or, et deux gardes de pierre de chaque côté du chemin
    for sg in (-1, 1):
        c = (sg * XP, Z0)
        tour(p, c, RP, HP, TP, [(sg * 45, 4.9, 0.95, 2.4), (sg * 45, 11.6, 0.95, 2.4), (0, 11.9, 0.95, 2.2)], 10, 3)
        banniere(p, MurRond(c, RP, HP).plat(0, 3.0), 1.5, 8.9, 1.9, 5.6, rng, 2, 'soleil', CHAMP, DORE, DORE, 'pointe', 0.36, frise_=('merlons', (0.90,)), taille=0.80)
    arc = Ogive(3.9)
    for z, sens in ((Z0 + 2.4, 1), (Z0 - 2.4, -1)):
        f = Mur((-G * sens, 0, z), (G * sens, 0, z), 14.0)
        f.percer(G - 3.2, G + 3.2, 0, 8.0)
        pierre(p, f, 0, 12.8)
        tympan(p, f, G - 3.2, 6.4, 0.0, arc_plein(6.4, 8.0, arc), 8.0, 'taille', PI, 0.0, rng, 24)
        voussoirs(p, f, G, 0, 6.4, 8.0, arc, 0.46, 0.40, rng, 'taille', TR, 26)
        if sens > 0:
            voussoirs(p, f, G, 0, 7.32, 8.52, Ogive(4.36), 0.36, 0.24, rng, 'taille', np.array((0.66, 0.24, 0.24)), 26)
            voussoirs(p, f, G, 0, 8.04, 8.92, Ogive(4.72), 0.24, 0.32, rng, 'taille', TR, 28)
            ecu(p, f.at(G, 10.75, 0.10), Z, 1.75, 2.15, 2, 'soleil', CHAMP, DORE)
            for x in (-2.35, 2.35):
                baie_ardente(p, f, G + x, 9.75, 0.95, 1.95, rng, 'taille', TR, 0.02, 0.58, 0.22, 0.14)
        modillons(p, f, 11.95, 0.90, 0.66, rng, 0.80, 0.30, tint=TR)
        g = f.decale(0.62)
        pierre(p, g, 12.8, 14.5)
        moulure(p, g, 12.62, 0.30, 0.14, rng, 'tore', tint=TR)
        moulure(p, g, 14.35, 0.36, 0.22, rng, 'corniche', tint=TR)
    dallage(p, -G, G, Z0 + 3.0, Z0 - 3.0, 14.68, rng, 'taille', PI * 1.05, (1.0, 0.9))
    passage(p, Z0 + 2.4, Z0 - 2.4, 6.4, 8.0, arc, rng, 'taille', PI, 3, TR)
    herse(p, Z0 + 1.5, 6.4, 8.0, arc, rng, 1.35, (0.62, 0.52, 0.34))
    m = Mur((-3.2, 0, Z0 + 0.6), (3.2, 0, Z0 + 0.6), 8.0)
    for sg in (-1, 1):
        poser_vantail(p, m, 0.10 if sg < 0 else 6.30, 0.04, 0.0, vantail(rng, 3.1, 4.4, np.array((0.56, 0.20, 0.17)), 'chene', 'planches', None, (VIEIL_OR, 'crosses'), 0.22), -88, droite=sg > 0)
        balustrade(p, [(sg * 1.75, 14.72, Z0 + 2.72), (sg * 4.0, 14.72, Z0 + 2.72)], 1.0, rng, 'taille', TR, 'balustre', 0.42, 0.11, False)
    for y, l, h in ((14.95, 3.6, 0.55), (15.45, 3.1, 0.5)):
        block(p, 'taille', (0, y, Z0 + 1.6), (l, h, min(l, 2.7)), TR, None, 0.06, 0.008, rng, 0.2)
    boule(p, 'laine', (0, 15.95, Z0 + 1.6), 1.36, (0.60, 0.07, 0.10), 26, 9, 0.62)
    couronne_royale(p, (0, 15.95, Z0 + 1.6), 1.42, 2.3, rng, 'laiton', OR, 8)
    for sg in (-1, 1):                                                                                             # les deux gardes couronnés
        q = np.array((sg * 6.5, 0, Z0 + 7.1))
        for y, l, h, c in ((0.30, 3.5, 0.6, TR), (1.35, 2.7, 1.5, PI * 1.15), (2.22, 3.1, 0.30, TR)):
            block(p, 'taille', q + UP * y, (l, h, l), tints(rng, c, 0.04), None, 0.07, 0.008, rng, 0.2)
        frise_large(p, 2, 'rosettes', q + (-1.25, 1.35, 1.36), q + (1.25, 1.35, 1.36), Z, 0.62, DORE)
        sculpture(p, 'garde', 'taille', q + UP * 2.64, Z, UP, tint=(0.58, 0.57, 0.58), triangles=9000, taille=47.0)
        o = Bag()
        brasero_2(o, rng)
        p.merge(o, (sg * 4.35, 0, Z0 + 5.0), scale=1.75)
        lueur_de(p, (sg * 4.4, 3.4, Z0 + 5.6), 'ff9a48', 15, 2.4)

    # --- l'enceinte : contreforts à pinacles, tentures, fenêtres hautes
    for x0, x1 in ((-XC + 5.2, -XP - 3.0), (XP + 3.0, XC - 5.2)):
        m, q = Mur((x0, 0, Z0 + 2), (x1, 0, Z0 + 2), 11), Mur((x1, 0, Z0 - 2), (x0, 0, Z0 - 2), 11)
        appareiller(w, m.decale(0.45), 0, 2.1, rng, 0.70, (1.1, 2.0), 'taille', BAS, (0.02, 0.09), 0.045, 0.02, spread=0.09, fond=JO)
        moulure(w, m.decale(0.02), 2.05, 0.34, 0.46, rng, 'corniche', tint=TR)
        pierre(w, m, 2.0, 9.4)
        appareiller(w, q, 0, 11, rng, 0.75, (1.0, 2.2), 'taille', PI, (0.0, 0.04), 0.024, 0.016, spread=0.10, fond=JO)
        modillons(w, m, 8.30, 1.05, 0.72, rng, 0.95, 0.32, tint=TR)
        g = m.decale(0.70)
        moulure(w, g, 9.25, 0.30, 0.14, rng, 'tore', tint=TR)
        pierre(w, g, 9.5, 10.8)
        moulure(w, g, 10.76, 0.26, 0.12, rng, 'bandeau', tint=TR)
        dallage(w, x0, x1, Z0 + 2.7, Z0 - 2, 11.0, rng, 'taille', PI * 1.05, (1.1, 0.95))
        creneaux(w, x0, x1, Z0 + 2.70, 11.0, 1, rng, 'taille', PI, 'carre', 2.0, 1.0, 0.55, 0.60, TR)
        creneaux(w, x0, x1, Z0 - 2.0, 11.0, -1, rng, 'taille', PI, 'carre', 2.0, 0.60, 0.45, 0.58, TR)
        L = m.long
        for i in range(4):
            x = L * (0.07 + 0.86 * i / 3)
            pilastre(w, m, x, 1.15, 2.0, 6.0, 1.25, rng, 'taille', PI * 1.10, fin=1.0)
            pilastre(w, m, x, 0.95, 6.2, 10.9, 0.98, rng, 'taille', PI * 1.10)
            pinacle_d_or(w, m.at(x, 10.95, 0.52), 2.6, 0.42)
        for i in range(3):
            c = L * (0.07 + 0.86 * (i + 0.5) / 3)
            if i % 2 == 0:
                for x in (-0.62, 0.62):
                    baie_ardente(w, m, c + x, 4.3, 0.66, 2.5, rng, 'taille', TR, 0.02, 0.40, 0.20, 0.14)
            else:
                banniere(w, m, c, 8.0, 2.0, 5.3, rng, 2, 'soleil', CHAMP, DORE, DORE, 'pointe', 0.40, frise_=('merlons', (0.90,)), taille=0.80)
    for sg in (-1, 1):
        tour(t, (sg * XC, Z0), RC, HC, TC, [(a, y, 1.15, 3.1) for a in (0, sg * 45, -sg * 45) for y in ((5.6, 14.0) if a == 0 else (14.0,))], 18, 5, long=3.4, zig=9)

    # --- la salle du trône : une façade à fronton, sa rose, ses contreforts
    m = Mur((-XS, 0, 0), (XS, 0, 0), 11)
    porte(k, m, XS, 7.0, 7.0, rng, ('chene', (0.56, 0.20, 0.17)), ('chene', F), 0.2, Ogive(3.9), 0, 'planches', (VIEIL_OR, 'crosses'), 0.7, 0.0, ('taille', PI * 0.7), encadre=False, deux=True, seuil=('taille', TR))
    pierre(k, m, 0, 9.6)
    tympan(k, m, XS - 3.5, 7.0, 0.0, arc_plein(7.0, 7.0, Ogive(3.9)), 7.0, 'taille', PI, 0.0, rng, 24)
    H, HF = 6.6, 10.4                                                                                              # le fronton : sa demi-largeur, la hauteur de ses épaules
    f = Mur((-H, 0, 1.0), (H, 0, 1.0), HF, 1.05)
    f.percer(H - 3.5, H + 3.5, 0, 7.0)
    pierre(k, f, 0, 99)
    tympan(k, f, H - 3.5, 7.0, 0.0, arc_plein(7.0, 7.0, Ogive(3.9)), 7.0, 'taille', PI, 0.0, rng, 24)
    for x in (-H, H):
        q = Mur((x, 0, 1.0), (x, 0, 0), HF) if x > 0 else Mur((x, 0, 0), (x, 0, 1.0), HF)
        appareiller(k, q, 0, HF, rng, 0.60, (0.9, 1.0), 'taille', PI, (0.0, 0.03), 0.026, 0.014, spread=0.08, fond=JO)
    dos = Mur((H, 0, 0), (-H, 0, 0), HF, 1.05)
    crepir(k, dos, PI * 0.8, 'taille', HF, None, rng)
    voussoirs(k, f, H, 0, 7.0, 7.0, Ogive(3.9), 0.50, 0.42, rng, 'taille', TR, 26)
    voussoirs(k, f, H, 0, 8.0, 7.56, Ogive(4.4), 0.38, 0.26, rng, 'taille', np.array((0.66, 0.24, 0.24)), 26)
    voussoirs(k, f, H, 0, 8.76, 7.98, Ogive(4.8), 0.26, 0.34, rng, 'taille', TR, 28)
    rosace(k, k, f, H, 11.0, 1.80, rng, FEUX, 8, 0.03, ('taille', TR), 0.20, 1.0)
    lueur_de(k, (0, 11.0, 3.4), 'ff8038', 13, 1.6)
    top = HF + 1.05 * H
    for sg in (-1, 1):
        a, z = np.array((sg * (H + 0.35), HF - 0.35, 0.55)), np.array((0, top + 0.05, 0.55))
        poutre(k, 'taille', a, z, 1.30, 0.42, UP, TR, 0.05, rng)
        for i in range(1, 7):                                                                                      # les crochets du rampant
            boule(k, 'taille', a + (z - a) * i / 7 + UP * 0.34 + Z * 0.3, 0.20, TR, 8, 5)
        pilastre(k, f, H + sg * (H - 0.55), 1.1, 0, HF - 0.2, 0.55, rng, 'taille', TR * 0.96, fin=0.3)
        pinacle_d_or(k, (sg * (H - 0.45), HF - 0.1, 1.15), 3.6, 0.55)
    couronne_royale(k, (0, top + 0.1, 0.55), 0.62, 1.1, rng, 'laiton', OR, 5, (0.86, 0.10, 0.12), 0.06)
    for q in (Mur((XS, 0, 0), (XS, 0, -44), 11), Mur((-XS, 0, -44), (-XS, 0, 0), 11)):
        appareiller(k, q, 0, 11, rng, 0.85, (1.1, 2.4), 'taille', PI, (0.0, 0.04), 0.024, 0.016, spread=0.10, fond=JO)
        moulure(k, q, 10.7, 0.34, 0.24, rng, 'corniche', tint=TR, pas=1.6)
        for i in range(1, 8):
            pilastre(k, q, q.long * i / 8, 1.1, 0, 8.6, 0.9, rng, 'taille', PI * 1.1, 1.4, fin=1.2)
    modillons(k, m, 8.6, 0.95, 0.62, rng, 1.05, 0.30, tint=TR)
    g = m.decale(0.60)
    pierre(k, g, 9.5, 10.8)
    moulure(k, g, 9.35, 0.28, 0.12, rng, 'tore', tint=TR)
    moulure(k, g, 10.76, 0.26, 0.12, rng, 'bandeau', tint=TR)
    dallage(k, -XS, XS, 0.6, -4.0, 11.0, rng, 'taille', PI * 1.05, (1.3, 1.2))
    for x0, x1 in ((-18.4, -H - 0.2), (H + 0.2, 18.4)):
        creneaux(k, x0, x1, 0.6, 11.0, 1, rng, 'taille', PI, 'carre', 2.0, 1.0, 0.55, 0.60, TR)
    for sg in (-1, 1):
        for x in (8.2, 12.6, 17.0):
            pilastre(k, m, XS + sg * x, 1.15, 0, 5.8, 1.15, rng, 'taille', PI * 1.1, fin=1.0)
            pilastre(k, m, XS + sg * x, 0.95, 6.0, 10.9, 0.90, rng, 'taille', PI * 1.1)
            pinacle_d_or(k, (sg * x, 10.95, 0.46), 2.6, 0.42)
        for x in (10.4, 14.8):
            banniere(k, m, XS + sg * x, 8.2, 2.0, 5.4, rng, 2, 'soleil', CHAMP, DORE, DORE, 'pointe', 0.40, frise_=('merlons', (0.90,)), taille=0.80)
        for z in (0, -44):
            tour(k, (sg * XS, z), RS, HS, TS, [(a, y, 1.05, 2.7) for a in (0, 45, -45) for y in ((4.2, 13.2) if a == 0 else (13.2,))] if z == 0 else [(0, 13.6, 1.0, 2.6)], 12, 4, z == 0, long=2.8)
        o = Bag()
        brasero_2(o, rng)
        k.merge(o, (sg * 5.6, 0, 3.4), scale=1.7)
    marches(k, 1.45, 4, 9.5, rng, 'taille', TR, 0.16, 0.5)
    salle_a_ciel_ouvert(k, rng, 'taille', PI, JO)

    # --- le donjon : un chœur de cathédrale, ses arcs-boutants, sa flèche à huit pans dans une couronne géante
    c = Corps(WD, DD, HD, 1.75, (0, ZD))
    for i, m in enumerate(c.murs):
        appareiller(d, m, 0, 99 if m.pignon else HD, rng, 0.62, (0.9, 1.9), 'taille', PI, (0.0, 0.035), 0.026, 0.014, spread=0.08, fond=JO)
        if not m.pignon:
            modillons(d, m, HD - 1.55, 0.85, 0.58, rng, 0.92, 0.28, tint=TR)
            moulure(d, m, HD - 0.70, 0.62, 0.72, rng, 'corniche', tint=TR, pas=1.3)
            moulure(d, m, 10.8, 0.40, 0.24, rng, 'bandeau', tint=TR, pas=1.3)
            for x in (0.8, 5.6, WD - 5.6, WD - 0.8):
                pilastre(d, m, x, 1.05, 0.0, 17.5, 1.0, rng, 'taille', PI * 1.12, 1.15, fin=1.4)
                pilastre(d, m, x, 0.90, 17.6, 24.0, 0.55, rng, 'taille', PI * 1.12, 1.15)
            for x in (3.2, WD - 3.2):                                                                              # trois lancettes hautes sous une petite rose
                for q, bh in ((-1.15, 8.0), (0, 9.4), (1.15, 8.0)):
                    baie_ardente(d, m, x + q, 12.2, 0.86, bh, rng, 'taille', TR, 0.02, 0.62, 0.17, 0.20, 0.30, meneau=False)
            q = c.D / 2 + 0.55
            z = ZD + (q if i == 0 else -q)
            for x0, x1 in ((-WD / 2 + 0.2, -4.3), (4.3, WD / 2 - 0.2)):
                balustrade(d, [(x0, HD + 0.02, z), (x1, HD + 0.02, z)], 1.2, rng, 'taille', TR, 'balustre', 0.50, 0.13, False)
    y = couvrir(d, c, rng, 0.15, 0.35, 'tuile', NU, 0.42, 0.34, 0.03, 'ecaille', 0.0, 0.10, chevrons=3.0, coule=0.0, leve=0.20, bois=('chene', (0.30, 0.27, 0.30)),
                dessin=lambda x, h, q: tuiles_en_zigzag(9, 2.6, NU)(x * 2 * math.pi / 21, h, q))
    crete(d, -WD / 2, WD / 2, y + 0.05, ZD, rng, 1.0, 0.8, None, VIEIL_OR, 'lance', 'laiton')
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = np.array((sx * (WD / 2 + 0.2), 0, ZD + sz * (DD / 2 + 0.2)))
            pile_(d, (q[0], q[2]), 1.9, 1.9, 0.0, 27.0, rng, 'taille', PI * 1.10, 0.62, (0.9, 1.4))
            block(d, 'taille', q + UP * 27.15, (2.3, 0.34, 2.3), TR, None, 0.05)
            pinacle_d_or(d, q + UP * 27.3, 7.0, 0.92)
        for z in (ZD + 2.4, ZD - 2.4):                                                                             # les arcs-boutants
            x = sx * 16.6
            pile_(d, (x, z), 2.2, 1.5, 0.0, 15.5, rng, 'taille', PI * 1.10, 0.62, (0.9, 1.5))
            block(d, 'taille', (x, 15.65, z), (2.6, 0.34, 1.9), TR, None, 0.05)
            pinacle_d_or(d, (x, 15.8, z), 5.4, 0.78)
            q = np.linspace(0, 1, 9)
            pts = np.stack([sx * (15.5 - 5.0 * q), 12.6 + 7.6 * np.sin(q * np.pi / 2), np.full(9, z)], 1)
            poutre(d, 'taille', pts, None, 0.85, 0.75, UP, TR * 0.94, 0.05, rng)
            poutre(d, 'taille', (sx * 15.6, 15.6, z), (sx * 10.3, 21.4, z), 0.70, 0.42, UP, TR, 0.05, rng)
            for u in (0.25, 0.5, 0.75):
                a_ = np.array((sx * (15.5 - 5.0 * u), 12.6 + 7.6 * math.sin(u * math.pi / 2) + 0.3, z))
                z_ = np.array((a_[0], 15.6 + (15.6 - abs(a_[0])) / 5.3 * 5.8, z))
                if z_[1] - a_[1] > 0.4:
                    tube(d, 'taille', [a_, z_], 0.17, 8, tint=TR)
    A8 = 4.05
    L8 = 2 * A8 * math.tan(math.pi / 8)
    for i in range(8):
        a = 45.0 * i
        m = mur_vers((0, ZD), a, A8, L8, TD)
        pierre(d, m, 0 if i in (0, 4) else 14.0, TD - 1.6)
        q = turn(a + 22.5) @ np.array((0, 0, A8 / math.cos(math.pi / 8)))
        for y0_, y1_ in ((22.0, 27.4), (27.9, TD - 1.2)):
            tube(d, 'taille', [(q[0], y0_, ZD + q[2]), (q[0], y1_, ZD + q[2])], 0.34, 9, tint=TR)
        for yb in (21.9, 27.65, TD - 1.35):
            block(d, 'taille', (q[0], yb, ZD + q[2]), (0.95, 0.42, 0.95), TR, turn(a + 22.5), 0.05)
        moulure(d, m, 27.45, 0.40, 0.24, rng, 'bandeau', tint=TR, pas=1.2)
        baie_ardente(d, m, L8 / 2, 28.7, 1.30, 5.2, rng, 'taille', TR, 0.02, Ogive(1.3), 0.30, 0.22, 0.30)
        modillons(d, m, TD - 1.65, 0.85, 0.66, rng, 0.82, 0.28, tint=TR, bord=0.25)
        g = mur_vers((0, ZD), a, A8 + 0.62, 2 * (A8 + 0.62) * math.tan(math.pi / 8), TD)
        moulure(d, g, TD - 0.82, 0.80, 0.16, rng, 'corniche', tint=TR, pas=1.2)
        q = turn(a + 22.5) @ np.array((0, 0, (A8 + 0.45) / math.cos(math.pi / 8)))
        pinacle_d_or(d, (q[0], TD, ZD + q[2]), 4.6, 0.50)
    rosace(d, d, mur_vers((0, ZD), 0, A8, L8, TD), L8 / 2, 24.6, 1.22, rng, FEUX, 8, 0.03, ('taille', TR), 0.20, 1.0)
    baie_ardente(d, mur_vers((0, ZD), 0, A8, L8, TD), L8 / 2, 12.2, 1.5, 9.0, rng, 'taille', TR, 0.02, Ogive(1.5), 0.32, 0.24, 0.36)
    anneau_plein(d, (0, ZD), 2.0, A8 + 0.6, TD + 0.01, 'taille', PI)
    fleche(d, (0, ZD), 3.15, TD + 0.05, TD + FD + 1.0, rng, 8, 0.0, (0.10, 0.16), 'tuile', NU * 1.25, 0.46, 0.36, 0.03, 'ecaille', 0.0, 0.10, ('laiton', VIEIL_OR, 0.10))
    couronne_royale(d, (0, TD + 1.2, ZD), 3.45, 5.2, rng, 'laiton', OR, 8, (0.90, 0.12, 0.15), 0.18, 0.16)
    soleil(d, (0, TD + FD + 2.4, ZD), Z, 0.95, 'laiton', OR, 12, 0.10)
    for q in ((0, 14.0, ZD + 9), (0, 33.0, ZD + 9)):
        lueur_de(d, q, 'ff8038', 22, 2.0)


# --- 3. Le château du Léviathan -----------------------------------------------------------------------------------------------------------

def leviathan(e):
    s, p, w, t, k, d = morceaux(e)
    rng = e.rng
    PI, BAS, TR = np.array((0.43, 0.48, 0.53)), np.array((0.35, 0.42, 0.43)), np.array((0.62, 0.68, 0.71))
    OS, BZ, JO = np.asarray(IVOIRE) * (0.78, 0.76, 0.72), np.asarray(BRONZE), np.array((0.20, 0.23, 0.25))
    VERT, BOIS = (0.47, 0.55, 0.55), np.array((0.46, 0.46, 0.48))
    CHAMP, CRAIE = (0.70, 0.11, 0.12), (0.93, 0.92, 0.88)
    pierre = lambda o, m, y0, y1, ton=None, **q: appareiller(o, m, y0, y1, rng, 0.56, (0.7, 1.6), 'taille', PI if ton is None else ton, (0.0, 0.06), 0.034, 0.016, spread=0.13, fond=JO, **q)
    roche = lambda o, m, y1, **q: moellons(o, m, 0, y1, rng, (1.35, 0.90), BAS, profond=(0.06, 0.34), bevel=0.09, mousse=0.45, spread=0.14, joint=(0.17, 0.20, 0.20), **q)

    def cote(o, pts, r, bague=True):
        """Une côte de baleine, sertie de bronze à son pied."""
        q = Ch.spline(np.asarray(pts, float), 16)
        tube(o, 'os', q, np.interp(np.linspace(0, 1, 16), (0, 0.25, 0.8, 1), (r, r * 0.92, r * 0.62, r * 0.30)), 9, 18, 0.74, UP, tints(rng, OS * 1.12, 0.04, 0.01), rng, bump=0.03, seed=int(rng.integers(99)))
        if bague:
            for i in (1, 5):
                u = unit(q[i + 1] - q[i])
                tournage(o, 'laiton', [(r * 1.02, -0.16), (r * 1.16, -0.12), (r * 1.16, 0.12), (r * 1.02, 0.16)], q[i], u, 12, BZ)

    def tour(o, c, r, top, baies=(), n=9, pied=4.2, y0=0.0, fruit=0.022, lanterne_=(0.60, 2.9), portee=18):
        if pied:
            roche(o, MurRond(c, r + 0.70, pied, fruit=0.17), pied)
        f = MurRond(c, r, top, fruit=fruit)
        bas = pied - 0.6 if pied else y0
        bandes = [bas, bas + (top - bas) * 0.40, bas + (top - bas) * 0.40 + 1.12, top - 1.7]
        pierre(o, f, bandes[0], bandes[1])
        pierre(o, f, bandes[1], bandes[2], np.array((0.80, 0.80, 0.77)))                                           # une bande blanche, comme sur les phares
        pierre(o, f, bandes[2], bandes[3])
        rt = r - fruit * top
        g0 = MurRond(c, rt, top)
        modillons(o, g0, top - 2.75, 1.05, 0.80, rng, 2 * math.pi * rt / (n * 3), 0.30, tint=TR, bord=0.0)
        g = MurRond(c, rt + 0.80, 1.7, base=top - 1.75)
        moulure(o, g, 0.0, 0.30, 0.12, rng, 'tore', tint=TR, pas=1.2)
        pierre(o, g, 0.28, 1.70)
        h = MurRond(c, rt + 0.80, 2.0, base=top)
        houle(o, h, 0.0, n, rng, 'taille', PI * 1.02, TR * 1.08, 0.62, 1.05, 0.42, 0.20)
        anneau_plein(o, c, rt - 1.2, rt + 0.6, top + 0.02, 'taille', PI * 0.9)
        rl, hl = lanterne_[0] * r, lanterne_[1]
        haut = phare_ardent(o, c, top, rl, hl, rng, VERT, ('laiton', BZ), 1.0, 2.0, portee, max(6, int(rl * 3)))
        for cap, y, q in baies:
            hublot_ardent(o, f.plat(cap, 3.0, 0.0, y), 1.5, 0.0, q, rng, ('laiton', BZ), 0.03, pierre=('taille', TR))
        return haut

    plateau(s, rng, roche=(0.52, 0.58, 0.60), dalle=(0.60, 0.65, 0.68))

    def garde_corps(o, m, sg):
        pts = [m.at(x, 4.6, -0.36) for x in np.linspace(0.5, m.long - 0.5, 6)]
        for i, c in enumerate(pts):                                                                                # des bittes de pierre, une grosse chaîne
            tournage(o, 'taille', [(0.44, 0.0), (0.44, 0.16), (0.34, 0.24), (0.31, 0.90), (0.42, 1.04), (0.44, 1.20), (0.34, 1.34), (0.0, 1.42)], c, UP, 14, tints(rng, TR, 0.05))
            anneau(o, 'laiton', c + UP * 0.80, UP, 0.34, 0.05, BZ, 16, 6)
            if i:
                chaine(o, pts[i - 1] + UP * 0.86, c + UP * 0.86, 0.34, 0.40, 0.050, 'forge', (0.36, 0.38, 0.41), 5)
    chaussee(s, rng, 'taille', PI, TR, garde_corps)

    # --- la porte : le crâne du Léviathan entre deux phares, ses mâchoires plantées de chaque côté du chemin
    for sg in (-1, 1):
        c = (sg * XP, Z0)
        tour(p, c, RP, HP, [(sg * 48, 6.4, 0.60), (sg * 48, 12.6, 0.60)], 8, 3.2, lanterne_=(0.62, 2.5))
        banniere(p, MurRond(c, RP - 0.2, HP).plat(sg * 6, 3.0), 1.5, 14.6, 1.8, 6.2, rng, 3, 'baleine', CHAMP, CRAIE, CRAIE, 'pointe', 0.86, frise_=('vagues', (0.88,)), pommes=('os', OS), taille=0.80)
    for z, sens in ((Z0 + 2.4, 1), (Z0 - 2.4, -1)):
        f = Mur((-G * sens, 0, z), (G * sens, 0, z), 14.0)
        f.percer(G - 3.2, G + 3.2, 0, 8.0)
        pierre(p, f, 0, 12.8)
        tympan(p, f, G - 3.2, 6.4, 0.0, arc_plein(6.4, 8.0, 3.2), 8.0, 'taille', PI, 0.0, rng, 24)
        voussoirs(p, f, G, 0, 6.4, 8.0, 3.2, 0.62, 0.34, rng, 'taille', TR * 1.06, 19)
    for x0 in (-G,):
        dallage(p, x0, G, Z0 + 2.5, Z0 - 2.5, 12.82, rng, 'taille', PI * 0.95, (1.0, 0.9))
    passage(p, Z0 + 2.4, Z0 - 2.4, 6.4, 8.0, 3.2, rng, 'taille', PI, 3, TR)
    herse(p, Z0 + 1.5, 6.4, 8.0, 3.2, rng, 1.35, (0.48, 0.44, 0.36))
    m = Mur((-3.2, 0, Z0 + 0.6), (3.2, 0, Z0 + 0.6), 8.0)
    for sg in (-1, 1):
        poser_vantail(p, m, 0.10 if sg < 0 else 6.30, 0.04, 0.0, vantail(rng, 3.1, 4.6, BOIS * 1.2, 'chene', 'planches', None, (BZ, 'crosses'), 0.22), -88, droite=sg > 0)
    K = 96.0
    nez, haut_ = unit((0, -0.20, 1.0)), unit((0, 1.0, 0.20))
    o0 = np.array((0, 13.4, Z0 + 1.6))
    sculpture(p, 'leviathan', 'os', o0, nez, haut_, tint=OS, triangles=16000, taille=K)
    lat = np.cross(nez, haut_)
    for sg in (-1, 1):
        oeil = o0 + (nez * -0.0066 + haut_ * 0.0122 + lat * sg * 0.0178) * K                                        # une braise au fond de l'orbite
        boule(p, 'vitrail', oeil, 0.55, (1.0, 0.44, 0.08), 14, 8)
        lueur_de(p, oeil + lat * sg * 1.4 + nez * 0.8, 'ff7a30', 9, 1.8, 1.7)
        # les mâchoires : du sol jusque sous la pommette
        pts = [(sg * 4.35, 0.0, Z0 + 5.6), (sg * 4.95, 2.6, Z0 + 6.0), (sg * 5.10, 5.6, Z0 + 5.6), (sg * 4.70, 8.6, Z0 + 4.4), (sg * 3.85, 11.2, Z0 + 3.0)]
        q = Ch.spline(np.array(pts), 22)
        tube(p, 'os', q, np.interp(np.linspace(0, 1, 22), (0, 0.15, 0.7, 1), (0.74, 0.66, 0.50, 0.34)), 11, 30, 0.80, UP, tints(rng, OS, 0.03), rng, bump=0.03, seed=5 + sg)
        for i in range(4, 17, 2):                                                                                  # leurs crocs, tournés vers le chemin
            u = unit(np.array((-sg * 0.85, 0.32, 0.36)))
            tube(p, 'os', [q[i] + u * 0.40, q[i] + u * (0.95 + 0.25 * (i % 4 == 0)), q[i] + u * (1.30 + 0.45 * (i % 4 == 0)) + UP * 0.22], (0.20, 0.14, 0.01), 7, tint=OS * 1.05)
        for i in (1, 3):
            u = unit(q[i + 1] - q[i])
            tournage(p, 'laiton', [(0.70, -0.20), (0.82, -0.15), (0.82, 0.15), (0.70, 0.20)], q[i], u, 16, BZ)
        block(p, 'taille', (sg * 4.35, 0.25, Z0 + 5.6), (2.1, 0.9, 2.1), tints(rng, TR, 0.05), None, 0.10, 0.02, rng, 0.3)
        # deux ancres géantes sur leur socle, au bout du pont
        c = np.array((sg * 6.9, 0, Z0 + 9.2))
        for y, l, h in ((0.35, 3.0, 0.7), (0.95, 2.3, 0.5)):
            block(p, 'taille', c + UP * y, (l, h, l), tints(rng, TR if y < 0.5 else PI * 1.1, 0.05), None, 0.08, 0.01, rng, 0.2)
        o = Bag()
        ancre_marine(o, (0, 0, 0), rng, 1.7, -8, 20 * sg, (0.52, 0.56, 0.60))
        p.merge(o, c + UP * 1.15, scale=3.0)
        o = Bag()
        brasero_3(o, rng)
        p.merge(o, (sg * 6.6, 0, Z0 + 5.6), scale=1.9)
        lueur_de(p, (sg * 6.4, 3.5, Z0 + 6.4), 'ff9a48', 15, 2.4)

    # --- l'enceinte : des côtes de baleine pour contreforts, un parapet qui roule
    for x0, x1 in ((-XC + 5.2, -XP - 3.0), (XP + 3.0, XC - 5.2)):
        m, q = Mur((x0, 0, Z0 + 2), (x1, 0, Z0 + 2), 11), Mur((x1, 0, Z0 - 2), (x0, 0, Z0 - 2), 11)
        roche(w, m.decale(0.50), 3.6)
        pierre(w, m, 2.6, 9.4)
        appareiller(w, q, 0, 11, rng, 0.75, (1.0, 2.2), 'taille', PI, (0.0, 0.04), 0.024, 0.016, spread=0.12, fond=JO)
        modillons(w, m, 8.35, 1.0, 0.74, rng, 1.0, 0.30, tint=TR)
        g = m.decale(0.72)
        moulure(w, g, 9.25, 0.30, 0.14, rng, 'tore', tint=TR)
        pierre(w, g, 9.5, 11.0)
        dallage(w, x0, x1, Z0 + 2.7, Z0 - 2, 11.0, rng, 'taille', PI * 0.95, (1.1, 0.95))
        L = m.long
        houle(w, Mur(g.a + UP * 11.0, g.b + UP * 11.0, 2), 0.0, 6, rng, 'taille', PI * 1.02, TR * 1.08, 0.62, 1.05, 0.42, 0.20)
        houle(w, Mur(q.a + UP * 11.0, q.b + UP * 11.0, 2), 0.0, 6, rng, 'taille', PI, TR, 0.42, 0.55, 0.36, 0.16)
        for i in range(4):
            x = L * (0.07 + 0.86 * i / 3)
            cote(w, [m.at(x, 0.0, 2.0), m.at(x, 3.0, 2.35), m.at(x, 6.4, 2.10), m.at(x, 9.4, 1.55), m.at(x, 12.2, 1.20), m.at(x, 13.6, 1.45)], 0.42)
        for i in range(3):
            c = L * (0.07 + 0.86 * (i + 0.5) / 3)
            if i % 2 == 0:
                hublot_ardent(w, m, c, 6.2, 0.74, rng, ('laiton', BZ), 0.03, pierre=('taille', TR))
            else:
                banniere(w, m, c, 8.2, 2.0, 5.2, rng, 3, 'baleine', CHAMP, CRAIE, CRAIE, 'pointe', 0.44, frise_=('vagues', (0.88,)), pommes=('os', OS), taille=0.80)
    for sg in (-1, 1):
        tour(t, (sg * XC, Z0), RC, HC, [(a, y, 0.80) for a in (0, sg * 45, -sg * 45) for y in ((7.0, 15.6) if a == 0 else (15.6,))], 13, 5.2, lanterne_=(0.58, 3.6), portee=26)
        if sg > 0:                                                                                                 # l'échine de la bête, enroulée autour de la tour
            chapelet_d_os(t, (XC, Z0), lambda y: RC - 0.022 * y, 4.6, 16.6, -200, 190, rng, 2.7, OS * 1.12)
        for a in (sg * 22, sg * 68, -sg * 22):                                                                     # la mer a laissé ses coquillages au pied des tours
            for j in range(5):
                f = MurRond((sg * XC, Z0), RC + 0.9, 5, fruit=0.17)
                q = f.plat(a + rng.uniform(-9, 9), 2.0, 0.0, 1.0)
                coquille(t, q.at(1.0, 0.5 + 0.55 * j, 0.10), q.n + UP * 0.2, 0.30 + 0.10 * rng.random(), None, (0.72, 0.72, 0.68))

    # --- la salle du trône : une arche de deux os géants, une cloche de feu
    m = Mur((-XS, 0, 0), (XS, 0, 0), 11)
    porte(k, m, XS, 7.0, 7.0, rng, ('chene', BOIS * 1.15), ('chene', BOIS), 0.2, 3.5, 0, 'planches', (BZ, 'crosses'), 0.7, 0.0, ('taille', PI * 0.7), encadre=False, deux=True, seuil=('taille', TR))
    roche(k, m.decale(0.42), 3.0, trous=[(XS - 4.6, XS + 4.6, 0, 4)])
    pierre(k, m, 0, 9.6)
    tympan(k, m, XS - 3.5, 7.0, 0.0, arc_plein(7.0, 7.0, 3.5), 7.0, 'taille', PI, 0.0, rng, 24)
    voussoirs(k, m, XS, 0, 7.0, 7.0, 3.5, 0.66, 0.42, rng, 'taille', TR * 1.06, 19)
    for sg in (-1, 1):
        q = Ch.spline(np.array([(sg * 5.4, 0.0, 2.6), (sg * 6.3, 3.4, 3.1), (sg * 6.0, 7.4, 2.9), (sg * 4.2, 11.2, 2.4), (sg * 1.5, 14.0, 1.9), (-sg * 0.7, 15.3, 1.7 + 0.3 * sg)]), 26)
        tube(k, 'os', q, np.interp(np.linspace(0, 1, 26), (0, 0.2, 0.8, 1), (0.78, 0.70, 0.44, 0.24)), 11, 34, 0.80, UP, tints(rng, OS, 0.03), rng, bump=0.03, seed=9 + sg)
        for i in (1, 4, 9):
            tournage(k, 'laiton', np.array([(0.96, -0.20), (1.12, -0.15), (1.12, 0.15), (0.96, 0.20)]) * (0.74 - 0.012 * i, 1), q[i], unit(q[i + 1] - q[i]), 16, BZ)
        block(k, 'taille', (sg * 5.4, 0.3, 2.6), (2.2, 1.0, 2.2), tints(rng, TR, 0.05), None, 0.10, 0.02, rng, 0.3)
    ligature(k, (0, 14.75, 1.8), X, 0.42, 1.3, 0.09, 0.9)
    chaine(k, (0, 14.4, 1.8), (0, 12.6, 1.8), 0.0, 0.42, 0.055, 'forge', (0.36, 0.38, 0.41), 5)
    k.merge(lanterne(3, 5.2, rng), (0, 12.6, 1.8))
    lueur_de(k, (0, 11.2, 3.2), 'ff9a48', 16, 2.2)
    for q in (Mur((XS, 0, 0), (XS, 0, -44), 11), Mur((-XS, 0, -44), (-XS, 0, 0), 11)):
        appareiller(k, q, 0, 11, rng, 0.85, (1.1, 2.4), 'taille', PI, (0.0, 0.05), 0.024, 0.016, spread=0.12, fond=JO)
        for i in range(1, 8):
            x = q.long * i / 8
            cote(k, [q.at(x, 0.0, 1.8), q.at(x, 3.0, 2.1), q.at(x, 6.4, 1.8), q.at(x, 9.4, 1.0), q.at(x, 11.6, 0.6)], 0.40, False)
        houle(k, Mur(q.a + UP * 11.0, q.b + UP * 11.0, 2), 0.0, 16, rng, 'taille', PI, TR, 0.55, 0.85, 0.40, 0.18)
    modillons(k, m, 8.6, 0.95, 0.62, rng, 1.05, 0.30, tint=TR)
    g = m.decale(0.60)
    pierre(k, g, 9.5, 11.0)
    moulure(k, g, 9.35, 0.28, 0.12, rng, 'tore', tint=TR)
    dallage(k, -XS, XS, 0.6, -4.0, 11.0, rng, 'taille', PI * 0.95, (1.3, 1.2))
    houle(k, Mur((-18.6, 11.0, 0.6), (18.6, 11.0, 0.6), 2), 0.0, 14, rng, 'taille', PI * 1.02, TR * 1.08, 0.62, 1.05, 0.42, 0.20)
    for sg in (-1, 1):
        for x in (8.0, 12.6, 17.0):
            cote(k, [(sg * x, 0.0, 1.8), (sg * x, 3.0, 2.15), (sg * x, 6.4, 1.90), (sg * x, 9.4, 1.40), (sg * x, 12.2, 1.05), (sg * x, 13.6, 1.30)], 0.42)
        for x in (10.3, 14.8):
            banniere(k, m, XS + sg * x, 8.3, 2.0, 5.3, rng, 3, 'baleine', CHAMP, CRAIE, CRAIE, 'pointe', 0.44, frise_=('vagues', (0.88,)), pommes=('os', OS), taille=0.80)
        for z in (0, -44):
            tour(k, (sg * XS, z), RS, HS, [(a, y, 0.66) for a in (0, 45, -45) for y in ((6.2, 14.4) if a == 0 else (14.4,))] if z == 0 else [(0, 14.4, 0.66)], 9, 4.2 if z == 0 else 0.0, lanterne_=(0.60, 2.8), portee=18)
        o = Bag()
        brasero_3(o, rng)
        k.merge(o, (sg * 8.0, 0, 4.6), scale=1.8)
    marches(k, 0.55, 3, 9.5, rng, 'taille', TR, 0.16, 0.55)
    salle_a_ciel_ouvert(k, rng, 'taille', PI, JO)

    # --- le donjon : une coque noire pour toit, un grand phare, l'échine de la bête enroulée autour
    c = Corps(WD, DD, HD, 0.0, (0, ZD))
    for i, m in enumerate(c.murs):
        m.pignon = 0.0
        appareiller(d, m, 0, HD, rng, 0.62, (0.9, 1.9), 'taille', PI, (0.0, 0.06), 0.030, 0.016, spread=0.13, fond=JO)
        modillons(d, m, HD - 1.55, 0.90, 0.80, rng, 0.98, 0.28, tint=TR)
        moulure(d, m, HD - 0.72, 0.62, 0.92, rng, 'corniche', tint=TR, pas=1.3)
        if i % 2 == 0:
            for x in (1.1, 5.4, WD - 5.4, WD - 1.1):
                cote(d, [m.at(x, 8.0, 1.0), m.at(x, 12.0, 1.35), m.at(x, 17.0, 1.25), m.at(x, 21.5, 1.0), m.at(x, 25.4, 1.35)], 0.44, False)
            for x in (3.25, WD - 3.25):
                for y in (13.6, 17.4, 21.2):
                    hublot_ardent(d, m, x, y, 1.02 if y != 17.4 else 1.20, rng, ('laiton', BZ), 0.03, pierre=('taille', TR))

    def coque(q, f):                                                                                               # la coque, 3,6 fois plus petite : ses planches gardent leur taille de navire
        q, f = np.broadcast_arrays(np.asarray(q, float), np.asarray(f, float))
        x = (2 * q - 1) * 12.4
        lar = 5.3 * np.sin(np.clip(q, 0.0, 1) * np.pi) ** 0.46
        a = f * np.pi / 2
        c_ = np.abs(2 * q - 1)
        y0, y1 = 25.2 - 1.3 * c_ ** 2.4, 30.6 - 4.4 * c_ ** 5
        return np.stack([x, y0 + (y1 - y0) * np.sin(a) ** 0.80, lar * np.cos(a) ** 0.76], -1) / 3.6
    n = 13
    o = Bag()
    bordage_retourne(o, coque, n, [OS * 0.92, np.array((0.50, 0.15, 0.15))] + [np.array((0.44, 0.47, 0.51))] * (n - 2), rng)
    q = np.linspace(0, 1, 34)
    for sg in (-1, 1):
        poutre(o, 'bois', coque(q, np.zeros(34)) * (1, 1, sg), None, 0.15, 0.17, UP, BOIS * 1.15, 0.02, rng)
    poutre(o, 'chene', coque(q, np.ones(34)) + UP * 0.05, None, 0.16, 0.24, UP, BOIS, 0.03, rng)
    for sg in (-1, 1):                                                                                             # l'étrave et l'étambot, qui dépassent
        v = np.array([(sg * 10.4, 29.4, 0), (sg * 11.8, 27.8, 0), (sg * 12.5, 26.0, 0), (sg * 13.0, 23.2, 0), (sg * 14.2, 21.4, 0)]) / 3.6
        poutre(o, 'chene', Ch.spline(v, 14), None, 0.22, 0.24, Z, BOIS, 0.03, rng)
    d.merge(o, (0, 0, ZD), scale=3.6)
    for sg in (-1, 1):                                                                                             # une figure de proue à chaque bout
        sculpture(d, 'leviathan', 'os', (sg * 13.6, 22.3, ZD), unit((sg, -0.25, 0)), UP, tint=OS, triangles=3000, taille=26.0)
    f = MurRond((0, ZD), RD, TD, fruit=0.012)
    pierre(d, f, 0.0, TD - 1.7)
    rayon = lambda y: RD - 0.012 * y
    for cap in (0, 90, -90, 180):
        for y, r_ in ((13.8, 0.95), (19.6, 0.95), (34.0, 0.80)):
            if y > 30 or cap in (0, 180):
                hublot_ardent(d, f.plat(cap, 3.0, 0.0, y), 1.5, 0.0, r_, rng, ('laiton', BZ), 0.03, pierre=('taille', TR))
    chapelet_d_os(d, (0, ZD), rayon, 28.4, 34.4, -150, 190, rng, 1.7, OS * 1.12)
    rt = rayon(TD)
    modillons(d, MurRond((0, ZD), rt, TD), TD - 2.75, 1.05, 1.25, rng, 0.95, 0.32, tint=TR, bord=0.0)
    g = MurRond((0, ZD), rt + 1.25, 1.7, base=TD - 1.75)
    moulure(d, g, 0.0, 0.30, 0.12, rng, 'tore', tint=TR, pas=1.2)
    pierre(d, g, 0.28, 1.70)
    houle(d, MurRond((0, ZD), rt + 1.25, 2.0, base=TD), 0.0, 10, rng, 'taille', PI * 1.02, TR * 1.08, 0.62, 1.05, 0.42, 0.20)
    anneau_plein(d, (0, ZD), 1.5, rt + 1.1, TD + 0.02, 'taille', PI * 0.9)
    h = phare_ardent(d, (0, ZD), TD, 3.0, 4.6, rng, VERT, ('laiton', BZ), 1.3, 3.2, 46, 10)
    d.merge(nef(rng, 3.4, ('laiton', [BZ] * 5), ('laiton', BZ * 1.05), ('laiton', BZ)), (0, h - 1.4, ZD), 24)
    for sx in (-1, 1):                                                                                             # deux fanaux sur les angles, des chaînes jusqu'au phare
        for sz in (-1, 1):
            c2 = (sx * WD / 2, ZD + sz * DD / 2)
            culot(d, c2, 1.55, 18.6, 20.8, rng, 'taille', TR, 6, 0.10, 20)
            ec = MurRond(c2, 1.48, 4.6, base=20.7)
            pierre(d, ec, 0, 4.6)
            moulure(d, ec, 4.2, 0.45, 0.40, rng, 'corniche', tint=TR, pas=0.9)
            phare_ardent(d, c2, 25.3, 1.35, 2.0, rng, VERT, ('laiton', BZ), 0.7, 1.4, 12, 6)
        chaine(d, (sx * (rt + 1.2), TD - 1.2, ZD + 1.6), (sx * 11.6, 28.6, ZD + 1.2), 0.9, 0.62, 0.075, 'forge', (0.34, 0.36, 0.39), 5)
    for q in ((0, 14.0, ZD + 9), (0, 31.0, ZD + 9)):
        lueur_de(d, q, 'ff8038', 22, 1.8)


CHOIX = {'numero': 109, 'element': "Le château", 'boite': (74.0, 52.0, 78.0), 'choix': {
    1: {'titre': "La citadelle des corbeaux", 'texte': "pierre noire, créneaux en crocs, corbeaux de pierre, bannières de sang, couronne de fer", 'fait': corbeaux},
    2: {'titre': "La forteresse de la couronne", 'texte': "pierre sombre et chaînages clairs, tuiles vernissées, pinacles d'or, gardes de pierre, flèche dans une couronne géante", 'fait': couronnee},
    3: {'titre': "Le château du Léviathan", 'texte': "phares de pierre noire, crâne géant sur la porte, côtes de baleine, dômes de bronze, l'échine de la bête enroulée autour d'une tour", 'fait': leviathan}}}

GENS = [['soldier', -4.6, Z0 + 7.6, 14, 10, ''], ['soldier', 4.6, Z0 + 7.6, -10, 11, ''], ['militia', 1.7, Z0 + 12.5, 192, 9, '']]
ICI = [['soldier', -4.4, 3.4, 10, 10, ''], ['soldier', 4.4, 3.4, -12, 11, ''], ['merchant', 1.0, 8.0, 185, 8, '']]
VUE = {'scene': 2, 'loin': 4.0, 'glisse': [0, 4.6, 0], 'lentille': 30}


def vue(look, half, large, cap, plongee, gens=(), **k):
    return {**VUE, 'look': [look[0], look[1] + 4.6, look[2]], 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, 'gens': [[g[0], g[1], g[2], g[3], g[4], g[5], 4.6] for g in gens], **k}


DEVANT = ['porte', 'mur', 'tour']
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'chateau', 'cap': 24, 'plongee': 13, 'loin': 4.0, 'scene': 2}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (1190, [vue((2, 17.6, -6), 36.2, 1.88, 25, 12, GENS)]),
    (900, [vue((0, 9.4, Z0 + 2), 11.0, 0.86, 7, -3, GENS), vue((0, 20.0, -14), 25.0, 1.02, -14, 3, ICI, sans=DEVANT), vue((XC, 25.5, Z0), 9.6, 0.62, 24, 5)]),
    (760, [vue((0, 17.0, -8), 27.0, 1.62, -27, 6, GENS, nuit=1, clarte=2.2), vue((17.5, 7.0, Z0 + 2), 6.6, 1.32, 18, 3)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
