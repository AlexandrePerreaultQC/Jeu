"""103. Le manoir (« manor ») : 12 x 9.6 m, étage à 3 m, murs de 6.5 m et de 0.45 d'épaisseur, pente 0.95, porte 2.0 x 2.8 au milieu ;
fenêtres à x = -3.6 et 3.6 devant, -3.6 et 0 derrière, z = 0 à droite, aux deux niveaux ; le foyer contre le mur de gauche.
python e103_manoir.py <dossier> [choix] [brouillon]"""
import sys

from noble import *  # noqa: F401,F403
from e92_lanternes import lanterne_du_bourg, potence_dragon  # noqa: F401

W, D, H, P = 12.0, 9.6, 6.5, 0.95
A = W / 2
FOYER = (-5.45, 0.0)


def baies(c):
    """Les fenêtres du jeu : (mur, abscisse, bas, hauteur, étage, face)."""
    out = []
    for y, h, k in ((1.10, 1.30, 0), (3.90, 1.04, 1)):
        out += [(c.avant, c.avant.s(x, 0), y, h, k, 'avant') for x in (-3.6, 3.6)]
        out += [(c.arriere, c.arriere.s(x, 0), y, h, k, 'arriere') for x in (-3.6, 0)]
        out.append((c.droite, c.droite.s(0, 0), y, h, k, 'droite'))
    return out


def sous_toit(saillie):
    """Le dessus d'une corniche qui dépasse de « saillie », sans percer le toit."""
    return H - P * saillie + 0.02


def grossir(w, h, arc, d):
    """La même baie, élargie de d tout autour : pour un second rang de voussoirs."""
    c, r = _brise(w, arc) if isinstance(arc, Ogive) else (0, 0)
    f = math.sqrt((r + d) ** 2 - c * c)
    return w + 2 * d, h - float(arc) + f, Ogive(f)


from batir import _brise  # noqa: E402


# --- 1. Le manoir des corbeaux --------------------------------------------------------------------------------------------------

def corbeaux(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F = np.asarray(FUME)
    PI, CLE = np.array((0.60, 0.605, 0.63)), np.array((0.78, 0.78, 0.80))
    ARD = np.array((0.66, 0.66, 0.68))
    vol = dict(tint=F * 0.95, sorte='planches', ferrure=(FER, 'lance'), ouvert=170)
    # --- le porche en avant, son arc brisé à deux rangs
    XP, ZP, HP, PP = 2.15, 0.34, 3.30, 1.10
    av = Mur((-XP, 0, D / 2 + ZP), (XP, 0, D / 2 + ZP), HP, PP)
    og = Ogive(1.32)
    porte(b, av, XP, 2.0, 2.8, rng, ('chene', F * 1.02), arc=og, ouverte=66, deux=True, encadre=False, ferrure=(FER, 'crosses'), profond=0.52, mur_=('taille', PI * 0.85), seuil=None)
    c.avant.percer(A - 1.0, A + 1.0, 0, 2.8)
    voussoirs(b, av, XP, 0, 2.0, 2.8, og, 0.27, 0.05, rng, 'taille', CLE, 14, 0.02)
    w2, h2, o2 = grossir(2.0, 2.8, og, 0.27)
    voussoirs(b, av, XP, 0, w2, h2, o2, 0.22, 0.13, rng, 'taille', CLE * 0.86, 16, 0.024)
    appareiller(b, av, 0, 9, rng, 0.30, (0.40, 0.80), 'taille', PI * 1.05, (0.004, 0.02), 0.016, 0.010, 0.07, 0.012, mousse=0.06)
    for sg in (-1, 1):                                                                                               # les joues du porche et ses rampants
        q = Mur((sg * XP, 0, D / 2), (sg * XP, 0, D / 2 + ZP), HP) if sg < 0 else Mur((sg * XP, 0, D / 2 + ZP), (sg * XP, 0, D / 2), HP)
        appareiller(b, q, 0, HP, rng, 0.30, (0.3, 0.6), 'taille', PI * 0.95, (0.0, 0.01), 0.014, 0.010, 0.07)
        a, z = np.array((sg * (XP + 0.14), HP - 0.06, D / 2 + ZP / 2 + 0.05)), np.array((0, HP + PP * XP + 0.10, D / 2 + ZP / 2 + 0.05))
        poutre(b, 'taille', a, z, ZP + 0.22, 0.17, unit((sg * PP, 1, 0)), CLE * 0.95, 0.03, rng, bouts=1)
        for k in range(1, 6):                                                                                        # les crochets, le long des rampants
            p_ = a + (z - a) * (k / 6)
            o = unit((sg * PP, 1, 0))
            tube(b, 'taille', Ch.spline(np.array([p_ + o * 0.05, p_ + o * 0.17, p_ + o * 0.22 + (sg * 0.09, -0.02, 0)]), 6), (0.055, 0.045, 0.040, 0.05, 0.045, 0.02), 6, tint=CLE * 0.95)
        block(b, 'taille', (sg * (XP + 0.02), HP - 0.10, D / 2 + ZP / 2 + 0.05), (0.40, 0.24, ZP + 0.26), CLE * 0.95, None, 0.03, 0.004, rng, 0.2)
    sculpture(b, 'corbeau', 'taille', (0.10, HP + PP * XP + 0.22, D / 2 + ZP / 2 + 0.04), (-1, 0.10, 0.45), UP, 0.92, CLE * 0.62, 1400)
    signe(b, 1, 'corbeau', av.at(XP, 4.10, 0.030), av.n, 0.95, UP, (0.88, 0.89, 0.92), 0.006)
    a_ = np.linspace(0, 2 * np.pi, 29)
    tube(b, 'taille', av.at(XP + np.cos(a_) * 0.56, 4.10 + np.sin(a_) * 0.56, np.full(29, 0.03)), 0.045, 7, tint=CLE * 0.9, caps=False)
    for sg in (-1, 1):
        potence_dragon(b_ := Bag(), rng)
        b.merge(b_, av.at(XP + sg * 1.80, 2.62, 0.03), scale=0.90)
    # --- les fenêtres
    for m, s, y, h, k, ou in baies(c):
        if k == 0:
            fenetre(b, m, s, y, 1.0, h, rng, ('chene', F), 0.26, plomb='carreaux', meneaux=(1, 1), volets=vol if ou != 'arriere' else None, encadre=False, sors=0.085, mur_=('taille', PI * 0.85), vb=v, plomb_pas=0.17)
            cadre_de_pierre(b, m, s, y, 1.0, h, rng, 0.16, 0.06, 'taille', CLE)
        else:
            ob = Ogive(0.66)
            fenetre(b, m, s, y, 1.0, h, rng, ('chene', F), 0.26, plomb='carreaux', meneaux=(1, 0), encadre=False, arc=ob, mur_=('taille', PI * 0.85), vb=v, plomb_pas=0.17)
            voussoirs(b, m, s, y, 1.0, h, ob, 0.17, 0.06, rng, 'taille', CLE, 8, 0.016)
            x, q = trace_arc(1.0, h, ob, np.linspace(-1, 1, 21), 0.25)
            tube(b, 'taille', m.at(s + x, y + q, np.full(21, 0.07)), 0.055, 6, tint=CLE * 0.92)
            for sg in (-1, 1):
                boule(b, 'taille', m.at(s + sg * 0.76, y + h - 0.68, 0.09), 0.085, CLE * 0.95, 9, 6)
            poutre(b, 'taille', m.at(s - 0.78, y - 0.07, 0.06), m.at(s + 0.78, y - 0.07, 0.06), 0.24, 0.13, UP, CLE, 0.02, rng)
    # --- les murs
    for m in c.murs:
        appareiller(b, m, 0.0, 12 if m.pignon else H, rng, 0.31, (0.44, 0.92), 'taille', PI, (0.004, 0.032), 0.018, 0.012, 0.085, 0.014, jeu=0.005, inegal=0.14, mousse=0.05)
        s = m.decale(0.12)
        s.trous = [q for q in s.trous if q[2] < 0.5]
        coupe = [(0, m.long)] if m is not c.avant else [(0, A - XP), (A + XP, W)]
        for q0, q1 in coupe:
            appareiller(b, s, 0, 0.66, rng, 0.33, (0.60, 1.10), 'taille', PI * 0.86, (0.0, 0.035), 0.026, 0.012, 0.09, mousse=0.35, s0=q0, s1=q1)
            moulure(b, m, 0.66, 0.12, 0.17, rng, 'larmier', 'taille', PI * 1.05, q0, q1, coins=(q0 == 0, q1 == m.long))
            moulure(b, m, 3.18, 0.20, 0.12, rng, 'bandeau', 'taille', CLE * 0.95, q0, q1, coins=(q0 == 0, q1 == m.long))
    for i, (m1, m2) in enumerate(zip(c.murs, c.murs[1:] + c.murs[:1])):
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.0, H - 0.3 if i else 2.4, rng, 0.36, (0.32, 0.62), 'taille', CLE, 0.10, 0.032)
    XL = 1.72                                                                                                         # demi-largeur du grand fronton
    for m in (c.avant, c.arriere):
        for q0, q1 in ([(0, A - XL), (A + XL, W)] if m is c.avant else [(0, W)]):
            moulure(b, m, sous_toit(0.28) - 0.28, 0.28, 0.28, rng, 'corniche', 'taille', CLE * 0.88, q0, q1, coins=(False, False))
            modillons(b, m, sous_toit(0.28) - 0.50, 0.22, 0.20, rng, 0.52, 0.17, 'taille', CLE * 0.82, s0=q0, s1=q1)
    # --- les pignons montent au-dessus du toit : rampants de pierre et corbeaux
    for m, sx in ((c.droite, 1), (c.gauche, -1)):
        k = math.hypot(1, P)
        for sg in (-1, 1):
            a, z = m.at(D / 2 + sg * (D / 2 + 0.16), H - 0.02, -0.10), m.at(D / 2, c.faite + 0.26, -0.10)
            poutre(t, 'taille', a, z, 0.52, 0.22, unit(UP + m.d * sg * P), CLE * 0.80, 0.035, rng, bouts=1)
            block(t, 'taille', m.at(D / 2 + sg * (D / 2 + 0.06), H - 0.12, -0.08), np.abs(m.d) * 0.46 + np.abs(m.n) * 0.58 + UP * 0.34, CLE * 0.86, None, 0.04, 0.004, rng, 0.2)
            sculpture(t, 'loup', 'taille', m.at(D / 2 + sg * (D / 2 + 0.20), H - 0.16, 0.02), m.d * sg + UP * 0.10, UP, 0.66, CLE * 0.86, 900)
        epi(t, m.at(D / 2, c.faite + 0.30, -0.10), 0.9, rng, 'fer', 1.1)
    signe(b, 1, 'triquetra', c.droite.at(D / 2, 8.35, 0.045), c.droite.n, 1.05, UP, (0.82, 0.84, 0.88), 0.006)
    a_ = np.linspace(0, 2 * np.pi, 29)
    tube(b, 'taille', c.droite.at(D / 2 + np.cos(a_) * 0.66, 8.35 + np.sin(a_) * 0.66, np.full(29, 0.04)), 0.060, 7, tint=CLE * 0.92, caps=False)
    for s_ in (D / 2 - 2.55, D / 2 + 2.55):
        banniere(b, c.droite, s_, 5.85, 1.05, 2.30, rng, 1, 'corbeau', (0.34, 0.36, 0.43), (0.95, 0.96, 0.98), (0.80, 0.82, 0.86), 'queue', 0.30, 'laine', pommes=('forge', FER_CLAIR), frise_=('runes', (0.06, 0.80)))
    # --- le toit d'ardoise, son grand fronton de pierre
    y = couvrir(t, c, rng, 0.42, -0.20, 'ardoise', ARD, 0.22, 0.23, 0.014, 'droit', 0.07, 0.07, 0.012, bois=('chene', F), coule=0.0)
    faitieres(t, c, rng, y, -0.20, 0.12, 0.46, 'ardoise', ARD * 0.85, 0.0, mortier=(0.45, 0.47, 0.52))
    crete(t, -A + 0.5, A - 0.5, y + 0.05, 0, rng, 0.36, 0.40)

    def fronton(L, f):
        appareiller(L, f, 0, 9, rng, 0.29, (0.36, 0.70), 'taille', PI * 1.04, (0.012, 0.03), 0.016, 0.010, 0.07)
        x, q = trace_arc(0.95, 1.55, Ogive(0.68), np.linspace(-1, 1, 21), 0.24)
        tube(L, 'taille', f.at(f.long / 2 + x, 0.62 + q, np.full(21, 0.09)), 0.05, 6, tint=CLE * 0.92)
        voussoirs(L, f, f.long / 2, 0.62, 0.95, 1.55, Ogive(0.68), 0.16, 0.08, rng, 'taille', CLE, 8, 0.016)
    lucarne(t, v, c, 0, rng, 2 * XL, 1.55, 1, -0.05, 1.22, ('crepi', PI * 0.8), ('taille', CLE * 0.94), dict(mat='ardoise', tint=ARD, rang=0.19, large=0.19, epais=0.013, forme='ecaille', mousse=0.06), (0.95, 1.55), 'carreaux',
            (0.10, 0.20), 0.07, Ogive(0.68), rive=('taille', CLE * 0.86), fronton=fronton, entrait=False)
    ytop = c.faite + 0.09 - P * (D / 2 + 0.05) + 1.55 + 1.22 * XL
    epi(t, (0, ytop + 0.05, D / 2 + 0.14), 0.95, rng, 'fer', 1.0)
    # --- la tourelle d'angle
    o = (A - 0.05, D / 2 - 0.05)
    R = 1.22
    culot(b, o, R + 0.10, 1.95, 3.12, rng, 'taille', CLE * 0.92, 5, 0.10, 30, -95, 185)
    bas, haut = MurRond(o, R, 3.3, -93, 183, base=3.12), MurRond(o, R, 1.55, base=6.42)
    for cap in (45, -28, 118):
        s = bas.cap(cap)
        q = bas.plat(cap, 1.0, 0.0, 0.0)
        bas.percer(s - 0.27, s + 0.27, 0.95, 2.25)
        fenetre(b, q, 0.5, 0.95, 0.54, 1.30, rng, ('chene', F), 0.16, plomb='carreaux', meneaux=(0, 1), encadre=False, arc=Ogive(0.40), mur_=('taille', PI * 0.85), vb=v, percer=False, n=0.02, plomb_pas=0.14)
        voussoirs(b, q, 0.5, 0.95, 0.54, 1.30, Ogive(0.40), 0.13, 0.05, rng, 'taille', CLE, 6, 0.012, nu=0.01)
        block(b, 'taille', q.at(0.5, 0.89, 0.04), np.array((0.9, 0.11, 0.24)), CLE, turn(cap), 0.02, 0.003, rng, 0.2)
    appareiller(b, bas, 0, 3.3, rng, 0.29, (0.34, 0.62), 'taille', PI * 1.05, (0.004, 0.022), 0.016, 0.010, 0.07)
    appareiller(b, haut, 0, 1.55, rng, 0.29, (0.34, 0.62), 'taille', PI * 1.05, (0.004, 0.022), 0.016, 0.010, 0.07)
    moulure(b, bas, 0.0, 0.18, 0.13, rng, 'tore', 'taille', CLE * 0.95)
    moulure(b, bas, 2.95, 0.16, 0.10, rng, 'bandeau', 'taille', CLE * 0.95)
    modillons(b, haut, 1.03, 0.24, 0.20, rng, 0.42, 0.15, 'taille', CLE * 0.9, bord=0.21)
    moulure(b, haut, 1.27, 0.26, 0.26, rng, 'corniche', 'taille', CLE * 0.92)
    toit_rond(t, o, [(R + 0.42, 7.84), (R - 0.02, 8.50), (0.62, 10.3), (0.004, 12.55)], rng, 'ardoise', ARD, 0.20, 0.20, 0.013, forme='ecaille', mousse=0.05, mur=R)
    tournage(t, 'forge', [(0.13, 12.32), (0.10, 12.45), (0.05, 12.58), (0.0, 12.6)], (o[0], 0, o[1]), UP, 10, FER)
    girouette(t, (o[0], 12.5, o[1]), rng, 'corbeau', 1.15, 30, 1.1)
    # --- cheminées, perron, herbes
    cheminee(t, (FOYER[0], H + 0.6, FOYER[1]), 12.35, 0.98, 1.35, rng, 'taille', PI * 1.02, mousse=0.08)
    cheminee(t, (2.4, 8.2, -2.0), 11.75, 0.95, 0.86, rng, 'taille', PI * 1.02, mousse=0.08)
    marches(b, D / 2 + ZP, 2, 2.9, rng, 'taille', PI * 1.10, 0.085, 0.42)
    herbes_au_pied(b, c, rng, 110, (0, 0, 6, 1), (0.22, 0.5), (0.76, 0.86, 0.78), [(0, D / 2 + 0.5, 2.6)])
    grimpante(b, c.avant, 0.85, 0.05, 5.2, rng, 1.25, 0.05, 'lierre', (0, 1, 2), (0.72, 0.82, 0.70), 80, (0.18, 0.30))
    dedans(b, c, rng, 0.45, murs=(0.42, 0.43, 0.46), plancher=('chene', F), haut=2.95, ou=(-3.2, 1.0, 0.4), force=2.2)


# --- 2. L'hôtel des guildes ----------------------------------------------------------------------------------------------------------

def guildes(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    PI, CLE = np.array((0.77, 0.755, 0.72)), np.array((0.88, 0.865, 0.83))
    TU = np.array((0.58, 0.42, 0.36))
    orne = lambda leaf, w, h: signe(leaf, 2, 'tour', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.60, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    fl = dict(tons=((0.98, 0.46, 0.42), (1.0, 0.98, 0.94), (0.96, 0.78, 0.44)), bac=('chene', MIEL))
    arc_ = 0.98
    c.avant.percer(A - 0.575, A + 0.575, 3.44, 5.49)                                                                   # la fenêtre d'apparat, au balcon
    porte(b, c.avant, A, 2.0, 2.8, rng, ('blanc', ROUGE), arc=arc_, ouverte=66, deux=True, encadre=False, sorte='panneaux', ferrure=None, profond=0.40, mur_=('taille', PI * 0.95), seuil=None)
    voussoirs(b, c.avant, A, 0, 2.0, 2.8, arc_, 0.30, 0.08, rng, 'taille', CLE, 13, 0.022, cle=(0.98, 0.94, 0.84))
    # --- les fenêtres : pierre en bas, deux oriels à l'étage
    for m, s, y, h, k, ou in baies(c):
        if (k, ou) == (1, 'avant'):
            continue
        fenetre(b, m, s, y, 1.0, h, rng, ('chene', BRUN), 0.24, plomb='losanges', meneaux=(1, 1 if k == 0 else 0), volets=vol if ou != 'arriere' and k == 0 else None, fleurs=fl if (k, ou) == (1, 'droite') else None, encadre=False, sors=0.085,
                mur_=('taille', PI * 0.95), vb=v)
        cadre_de_pierre(b, m, s, y, 1.0, h, rng, 0.16, 0.06, 'taille', CLE)
        moulure(b, m, y + h + 0.24, 0.13, 0.17, rng, 'corniche', 'taille', CLE, s - 0.92, s + 0.92, coins=(True, True))
        for sg in (-1, 1):                                                                                           # un petit fronton
            if k == 0 and ou != 'arriere':
                poutre(b, 'taille', m.at(s + sg * 1.05, y + h + 0.41, 0.06), m.at(s, y + h + 0.80, 0.06), 0.20, 0.10, unit(UP + m.d * sg * 0.4), CLE, 0.02, rng, bouts=1)
    for x in (-3.6, 3.6):
        def orner(L, f, i):
            if i == 1:
                for q in (0.36, 1.34):
                    signe(L, 2, 'cles' if q < 1 else 'balance', f.at(q, 0.33, 0.012), f.n, 0.36, UP, DORE, 0.006)
                frise(L, 2, 'pampre', f.at(0.05, 0.085, 0.072), f.at(f.long - 0.05, 0.085, 0.072), f.n, 0.12, GRAVE[2])
                piece(L, f, (f.long / 2, 0.1), (f.long / 2, 0.60), 0.10, 0.12, BRUN, rng, 0.05)
            else:
                signe(L, 2, 'soleil', f.at(f.long / 2, 0.33, 0.012), f.n, 0.30, UP, DORE, 0.006)
        s = c.avant.s(x, 0)
        oriel(b, v, t, c.avant, s, 3.24, 5.32, rng, 1.70, 0.62, 0.42, (1.0, 1.04), 0.66, ('crepi', (0.90, 0.85, 0.76)), ('chene', BRUN), couverture=dict(tint=TU), pierre=CLE, avant=orner, toit=0.50)
    # --- les murs : bossages en bas, pierre fine à l'étage, pilastres aux angles
    for m in c.murs:
        appareiller(b, m, 0.62, 3.12, rng, 0.36, (0.62, 1.05), 'taille', PI, (0.018, 0.026), 0.036, 0.010, 0.045, 0.008)
        appareiller(b, m, 3.30, 12 if m.pignon else H, rng, 0.31, (0.50, 0.86), 'taille', PI * 1.05, (0.002, 0.008), 0.008, 0.007, 0.045, 0.010)
        s = m.decale(0.09)
        appareiller(b, s, 0, 0.62, rng, 0.31, (0.60, 1.05), 'taille', PI * 0.88, (0.0, 0.02), 0.022, 0.010, 0.05, mousse=0.08)
        for q0, q1 in ([(0, m.long)] if m is not c.avant else [(0, A - 1.30), (A + 1.30, W)]):
            moulure(b, m, 0.62, 0.12, 0.13, rng, 'larmier', 'taille', CLE, q0, q1, coins=(q0 == 0, q1 == m.long))
        moulure(b, m, 3.10, 0.22, 0.15, rng, 'bandeau', 'taille', CLE)
        frise(b, 2, 'arcs' if m.pignon else 'quatrefeuilles', m.at(0.6, 5.72, 0.012), m.at(m.long - 0.6, 5.72, 0.012), m.n, 0.20, GRAVE[2])
        if not m.pignon:
            moulure(b, m, sous_toit(0.32) - 0.30, 0.30, 0.32, rng, 'corniche', 'taille', CLE, coins=(False, False))
            modillons(b, m, sous_toit(0.32) - 0.40, 0.13, 0.20, rng, 0.42, 0.13, 'taille', CLE, bord=0.3)
        else:
            moulure(b, m, sous_toit(0.32) - 0.22, 0.22, 0.20, rng, 'corniche', 'taille', CLE)
        for q in (0.30, m.long - 0.30):                                                                               # pilastres des angles
            for y0, y1 in ((0.74, 3.10), (3.32, 5.90)):
                f = Mur(m.at(q - 0.26, 0, 0.055), m.at(q + 0.26, 0, 0.055), H)
                quad(b, 'taille', f.at(0, y0), f.at(0.52, y0), f.at(0.52, y1), f.at(0, y1), CLE * 0.97)
                for a_, z_, n_ in ((0, 0, -m.d), (0.52, 0.52, m.d)):
                    p0, p1 = f.at(a_, y0, 0), f.at(a_, y0, -0.07)
                    o_ = (p1, p0) if n_ @ m.d < 0 else (p0, p1)
                    quad(b, 'taille', o_[0], o_[1], o_[1] + UP * (y1 - y0), o_[0] + UP * (y1 - y0), CLE * 0.8)
                for yy, hh, sa in ((y0, 0.16, 0.12), (y1 - 0.20, 0.20, 0.12)):
                    block(b, 'taille', m.at(q, yy + hh / 2, 0.05), np.abs(m.d) * 0.62 + np.abs(m.n) * (0.10 + sa) + UP * hh, CLE, None, 0.02, 0.003, rng, 0.2)
    # --- le portique : deux paires de colonnes, un balcon de pierre, la fenêtre d'apparat
    zc = D / 2 + 0.80
    for sg in (-1, 1):
        for x in (1.42, 1.90):
            colonne(b, (sg * x, 0, zc), 3.05, 0.135, rng, 'taille', CLE, 14, 0.42, 'feuilles', bague=(0.18,))
        poutre(b, 'taille', (sg * 1.66, 3.06 + 0.04, D / 2), (sg * 1.66, 3.10, zc + 0.24), 0.86, 0.10, UP, CLE, 0.01, rng)
    block(b, 'taille', (0, 3.18, D / 2 + 0.52), (4.44, 0.26, 1.10), CLE, None, 0.02, 0.003, rng, 0.2)
    f = Mur((-2.22, 3.05, D / 2 + 1.07), (2.22, 3.05, D / 2 + 1.07), 0.3)
    frise(b, 2, 'rosettes', f.at(0.06, 0.135, 0.003), f.at(4.38, 0.135, 0.003), f.n, 0.19, GRAVE[2])
    block(b, 'taille', (0, 3.36, D / 2 + 0.56), (4.66, 0.11, 1.22), CLE * 1.02, None, 0.03, 0.003, rng, 0.2)
    balustrade(b, [(-2.14, 3.41, D / 2 + 0.05), (-2.14, 3.41, D / 2 + 1.02), (2.14, 3.41, D / 2 + 1.02), (2.14, 3.41, D / 2 + 0.05)], 0.78, rng, 'taille', CLE, 'balustre', 0.23, 0.062)
    for sg in (-1, 1):
        boule(b, 'laiton', (sg * 2.14, 4.36, D / 2 + 1.02), 0.115, OR, 14, 9)
        b.merge(lanterne_du_bourg(1.0, rng), (sg * 0.98, 2.98, zc))
        fanion_ = Bag()
        poutre(b, 'chene', (sg * 1.55, 4.15, D / 2 + 1.00), (sg * 2.05, 6.15, D / 2 + 1.55), 0.045, 0.045, UP, BRUN, 0.01, rng)
        boule(b, 'laiton', (sg * 2.06, 6.20, D / 2 + 1.56), 0.06, OR, 10, 6)
        fanion(fanion_, (0, 0, 0), (sg * 1.0, 0, 0.25), 1.15, 0.72, 2, 'tour', rng)
        b.merge(fanion_, (sg * 2.02, 6.02, D / 2 + 1.52))
    fenetre(b, c.avant, A, 3.44, 1.15, 2.05, rng, ('chene', BRUN), 0.18, plomb='losanges', meneaux=(1, 1), arc=0.55, encadre=False, appui=False, mur_=('taille', PI), vb=v, percer=False, n=0.02)
    voussoirs(b, c.avant, A, 3.44, 1.15, 2.05, 0.55, 0.20, 0.07, rng, 'taille', CLE, 9, 0.018, cle=(0.98, 0.94, 0.84))
    # --- le toit de tuiles à losanges, le grand fronton à redans et son soleil
    vernis, dore = np.array((0.36, 0.33, 0.33)), np.array((0.76, 0.69, 0.53))

    def losange(x, y, q):                                                                                             # des losanges vernissés, comptés en tuiles : filet doré, cœur noir
        i, j = x / 0.20, y / 0.215
        u, w = (i + j + 0.2) % 11, (i - j + 0.2) % 11
        if min(u, w) < 1.45:
            return dore * (q.mean() / TU.mean())
        return vernis * (q.mean() / TU.mean()) if 4.6 < u < 7.9 and 4.6 < w < 7.9 else q
    y = couvrir(t, c, rng, 0.46, -0.20, 'tuile', TU, 0.215, 0.20, 0.018, 'ecaille', 0.0, 0.085, 0.014, bois=('chene', BRUN), coule=0.0, dessin=losange)
    faitieres(t, c, rng, y, -0.20, 0.14, 0.36, 'tuile', TU * 1.02, 0.0)
    crete(t, -A + 0.5, A - 0.5, y + 0.10, 0, rng, 0.30, 0.40, tint=OR, mat='laiton')
    for m in (c.droite, c.gauche):                                                                                    # les pignons, plus hauts que le toit
        for sg in (-1, 1):
            poutre(t, 'taille', m.at(D / 2 + sg * (D / 2 + 0.16), H - 0.02, -0.10), m.at(D / 2, c.faite + 0.26, -0.10), 0.50, 0.20, unit(UP + m.d * sg * P), CLE, 0.035, rng, bouts=1)
            q = m.at(D / 2 + sg * (D / 2 + 0.06), 0, -0.08)
            block(t, 'taille', q + UP * (H - 0.10), np.abs(m.d) * 0.50 + np.abs(m.n) * 0.58 + UP * 0.40, CLE, None, 0.04, 0.004, rng, 0.2)
            pinacle(t, q + UP * (H + 0.08), 1.15, 0.17, rng, 'taille', CLE, 'or')
    XL, HL = 1.75, 1.35

    def fronton(L, f):
        appareiller(L, f, 0, 9, rng, 0.30, (0.42, 0.76), 'taille', PI * 1.05, (0.010, 0.016), 0.008, 0.007, 0.045)
        r_, yc = 0.66, 1.42
        a_ = np.linspace(0, 2 * np.pi, 33)
        P_ = np.vstack([f.at(f.long / 2, yc, 0.050)[None], f.at(f.long / 2 + np.cos(a_) * r_, yc + np.sin(a_) * r_, np.full(33, 0.050))])
        L.add('blanc', P_, [(0, i, i + 1) for i in range(1, 33)], np.vstack([(0, 0), np.stack([np.cos(a_), np.sin(a_)], 1)]), (0.26, 0.32, 0.42), np.broadcast_to(f.n, P_.shape))
        signe(L, 2, 'soleil', f.at(f.long / 2, yc, 0.056), f.n, 1.12, UP, (0.98, 0.80, 0.42), 0.006)
        tube(L, 'taille', f.at(f.long / 2 + np.cos(a_) * (r_ + 0.03), yc + np.sin(a_) * (r_ + 0.03), np.full(33, 0.05)), 0.075, 8, tint=CLE, caps=False)
        tube(L, 'laiton', f.at(f.long / 2 + np.cos(a_) * (r_ - 0.05), yc + np.sin(a_) * (r_ - 0.05), np.full(33, 0.06)), 0.020, 6, tint=OR, caps=False)
    lucarne(t, None, c, 0, rng, 2 * XL, HL, 1, -0.03, 1.05, ('crepi', PI), ('taille', CLE), dict(mat='tuile', tint=TU, rang=0.20, large=0.18, forme='ecaille'), (0.10, 0.10), None, (0.06, 0.10), 0.07, fronton=fronton, entrait=False)
    yb = c.faite + 0.09 - P * (D / 2 + 0.03)
    for i in range(5):                                                                                                # les redans du grand fronton
        x, h_ = XL + 0.02 - i * XL / 5, yb + HL + 1.05 * i * XL / 5
        for sg in (-1, 1):
            block(t, 'taille', (sg * (x - XL / 10), h_ + 0.16, D / 2 + 0.10), (XL / 5 + 0.04, 0.62, 0.34), PI * 1.05, None, 0.012, 0.003, rng, 0.2)
            block(t, 'taille', (sg * (x - XL / 10), h_ + 0.50, D / 2 + 0.10), (XL / 5 + 0.12, 0.09, 0.46), CLE, None, 0.02, 0.003, rng, 0.2)
            if i in (0, 2):
                pinacle(t, (sg * (x - XL / 10), h_ + 0.54, D / 2 + 0.10), 0.72, 0.095, rng, 'taille', CLE, 'or')
    epi(t, (0, yb + HL + 1.05 * XL + 0.42, D / 2 + 0.10), 1.05, rng, 'or', 1.25)
    for x in (-3.6, 3.6):
        lucarne(t, v, c, x, rng, 1.25, 0.86, 1, 1.35, 1.15, ('crepi', (0.93, 0.86, 0.75)), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.17, large=0.16, forme='ecaille'), (0.66, 0.72), 'losanges')
        epi(t, (x, c.faite + 0.09 - P * (D / 2 - 1.35) + 0.86 + 1.15 * 0.625 + 0.08, D / 2 - 1.35 + 0.22), 0.55, rng, 'or', 0.75)
    for sx in (-1, 1):
        epi(t, (sx * (A - 0.10), c.faite + 0.34, 0), 1.05, rng, 'or', 1.25)
    cheminee(t, (FOYER[0] + 0.35, H + 1.2, FOYER[1]), 12.7, 0.92, 1.50, rng, 'brique', chapeau='mitre', mitre=3)
    cheminee(t, (2.6, 8.4, -2.0), 12.1, 1.20, 0.70, rng, 'brique', chapeau='mitre', mitre=2)
    # --- bannières du pignon, perron, arbustes
    for s_ in (D / 2 - 2.55, D / 2 + 2.55):
        banniere(b, c.droite, s_, 5.60, 1.10, 2.35, rng, 2, 'tour', GARANCE, DORE, DORE, 'pointe', 0.30, frise_=('losanges', (0.06, 0.78)))
    medaillon(b, c.droite, D / 2, 8.35, 0.72, rng, 2, 'balance', (0.26, 0.32, 0.42), (0.98, 0.80, 0.42), ('taille', CLE), 0.02)
    marches(b, D / 2 + 1.02, 2, 3.4, rng, 'taille', PI, 0.085, 0.42)
    block(b, 'taille', (0, 0.075, D / 2 + 0.52), (4.3, 0.17, 1.06), PI, None, 0.02, 0.003, rng, 0.2)
    for sg in (-1, 1):
        topiaire(b, (sg * 2.75, 0, D / 2 + 0.75), rng, 1.18, 0.36, boules=2)
    herbes_au_pied(b, c, rng, 80, (4, 5, 7, 2, 6), (0.22, 0.44), (0.94, 1.0, 0.88), [(0, D / 2 + 0.5, 2.8)])
    dedans(b, c, rng, 0.45, haut=2.95, ou=(-3.2, 1.0, 0.4), force=2.2)


# --- 3. La maison de l'armateur --------------------------------------------------------------------------------------------------------

def armateur(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BL, SAR = np.array((0.95, 0.95, 0.92)), np.array((0.30, 0.44, 0.46))
    MUR = np.array((0.83, 0.845, 0.835))
    GR = np.array((0.66, 0.67, 0.69))
    TU = np.array((0.40, 0.55, 0.54))
    vol = dict(tint=SAR, mat='blanc', sorte='lames', ferrure=None, ouvert=172)
    porte(b, c.avant, A, 2.0, 2.8, rng, ('blanc', SAR), arc=0.60, ouverte=66, deux=True, encadre=False, sorte='planches', ferrure=((0.50, 0.58, 0.62), 'droit'), profond=0.38, mur_=('taille', GR), seuil=None)
    voussoirs(b, c.avant, A, 0, 2.0, 2.8, 0.60, 0.28, 0.07, rng, 'taille', GR, 11, 0.024, cle=SAR)
    for m, s, y, h, k, ou in baies(c):
        fenetre(b, m, s, y, 1.0, h, rng, ('blanc', BL), 0.24, meneaux=(1, 2 if k == 0 else 1), volets=vol if ou != 'arriere' else None, encadre=False, sors=0.08, mur_=('crepi', BL), vb=v)
        cadre_de_pierre(b, m, s, y, 1.0, h, rng, 0.15, 0.05, 'taille', GR)
    for m in c.murs:
        crepir(b, m, MUR, rng=rng, y0=0.7, bosse=0.012, sale=0.30)
        s = m.decale(0.08)
        s.trous = [q for q in s.trous if q[2] < 0.5]
        moellons(b, s, 0, 0.80, rng, (0.62, 0.34), GR * 0.92, profond=(0.02, 0.10), mousse=0.22)
        moulure(b, m, 3.16, 0.20, 0.12, rng, 'bandeau', 'blanc', SAR)
        frise(b, 3, 'cordage', m.at(0.05, 3.27, 0.124), m.at(m.long - 0.05, 3.27, 0.124), m.n, 0.12, (0.94, 0.94, 0.90))
        if not m.pignon:
            moulure(b, m, sous_toit(0.26) - 0.28, 0.28, 0.26, rng, 'corniche', 'blanc', BL, coins=(False, False))
    for m1, m2 in zip(c.murs, c.murs[1:] + c.murs[:1]):
        chaine_d_angle(b, m1.b, m1.n, m2.n, 0.0, H - 0.05, rng, 0.36, (0.32, 0.62), 'taille', GR, 0.07, 0.03)
    # --- le château de poupe, au-dessus de la porte
    z0, y0, y1 = D / 2, 3.10, 5.75
    V0 = np.array(((-2.45, z0), (-1.75, z0 + 1.10), (1.75, z0 + 1.10), (2.45, z0)))
    coin = lambda i, y, k=1.0: np.array((V0[i][0] * k, y, z0 + (V0[i][1] - z0) * k + 0.10 * (y - y0) * (V0[i][1] > z0)))
    faces = [Mur(coin(i, y0), coin(i + 1, y0), y1 - y0) for i in range(3)]
    for i, f in enumerate(faces):
        n = 4 if i == 1 else 1
        for j in range(n):
            s = f.long * (j + 0.5) / n
            wv = 0.60 if i == 1 else 0.72
            fenetre(b, f, s, 0.88, wv, 1.18, rng, ('blanc', BL), 0.10, 0.07, 0.03, (1, 2), 0.032, None, arc=0.22, mur_=('blanc', SAR), vb=v)
        crepir(b, f, SAR, 'blanc', rng=rng, bosse=0.0, pas=0.6, sale=0.1)
        for j in range(n + 1):                                                                                          # les pilastres tournés, entre les fenêtres
            s = f.long * j / n
            tournage(b, 'laiton', [(0.085, 0.74), (0.085, 0.80), (0.055, 0.84), (0.070, 1.05), (0.055, 1.55), (0.045, 1.95), (0.075, 2.02), (0.085, 2.08), (0.085, 2.14)], f.at(s, 0, 0.06), UP, 10, BRONZE)
        for y, h_, sa, ton in ((0.0, 0.17, 0.10, BL), (0.66, 0.12, 0.09, BL), (2.14, 0.14, 0.12, BL), (2.40, 0.22, 0.24, BL)):
            moulure(b, f, y, h_, sa, rng, 'corniche' if y > 2.3 else 'tore', 'blanc', ton)
        frise(b, 3, 'vagues', f.at(0.03, 0.42, 0.012), f.at(f.long - 0.03, 0.42, 0.012), f.n, 0.44, (0.96, 0.95, 0.88), mat=None)
        frise(b, 3, 'ecailles', f.at(0.03, 2.34, 0.012), f.at(f.long - 0.03, 2.34, 0.012), f.n, 0.14, (0.96, 0.95, 0.88))
    # la voûte bordée qui le porte, d'une virure à l'autre
    nv = 9
    ring = lambda q: np.array([coin(i, y0 - 1.28 * (1 - (1 - q) ** 2.2) * 1.0, (1 - q) ** 0.62 * 1.0 + 0.02) for i in range(4)])
    for i in range(nv):
        q0, q1 = i / nv, (i + 1) / nv
        r0, r1 = ring(q0), ring(min(q1, 0.985))
        ton = (SAR if i % 2 else BL) * 0.95
        for j in range(3):
            quad(b, 'blanc', r1[j], r1[j + 1], r0[j + 1], r0[j], np.asarray(tints(rng, ton, 0.05)) * 0.92)
        for j in range(3):
            tube(b, 'blanc', [r0[j], r0[j + 1]], 0.028, 5, tint=BL)
    medaillon(b, faces[1], faces[1].long / 2, 0.42, 0.40, rng, 3, 'baleine', (0.18, 0.36, 0.40), (0.95, 0.94, 0.88), ('laiton', BRONZE), 0.02)
    # son couronnement : un tableau cintré, la rose des vents, trois fanaux
    xs = np.linspace(-1.85, 1.85, 25)
    hy = y1 + 0.02 + 0.72 * np.cos(xs / 1.85 * np.pi / 2) ** 0.8 + 0.12
    zt = z0 + 1.10 + 0.10 * (y1 - y0) + 0.06
    P_ = np.stack([np.stack([xs, np.full(25, y1 - 0.02), np.full(25, zt)], 1), np.stack([xs, hy, np.full(25, zt + 0.05)], 1)], 1)
    uv = np.stack([np.stack([xs, 0 * xs], 1), np.stack([xs, -(hy - y1)], 1)], 1)
    grid(b, 'blanc', P_, uv, np.broadcast_to(SAR, P_.shape), np.broadcast_to(Z, P_.shape), True)
    grid(b, 'blanc', P_ - (0, 0, 0.09), uv, np.broadcast_to(SAR * 0.8, P_.shape), np.broadcast_to(-Z, P_.shape), False)
    poutre(b, 'blanc', np.stack([xs, hy + 0.03, np.full(25, zt)], 1), None, 0.17, 0.10, UP, BL, 0.015, rng)
    signe(b, 3, 'rose', (0, y1 + 0.42, zt + 0.045), Z, 0.72, UP, (0.95, 0.94, 0.88), 0.006)
    for x in (-1.15, 1.15):
        signe(b, 3, 'poissons', (x, y1 + 0.24, zt + 0.045), Z, 0.42, UP, (0.95, 0.94, 0.88), 0.006)
    q0, q1 = coin(1, y1), coin(2, y1)
    for a_, z_, f0, f1 in ((coin(0, y1) - (0.16, 0, 0), q0 + (-0.10, 0, 0.16), (-1.3, 6.45, z0 - 0.12), (-1.29, 6.45, z0 - 0.12)), (q0 + (-0.10, 0, 0.16), q1 + (0.10, 0, 0.16), (-1.3, 6.45, z0 - 0.12), (1.3, 6.45, z0 - 0.12)),
                           (q1 + (0.10, 0, 0.16), coin(3, y1) + (0.16, 0, 0), (1.29, 6.45, z0 - 0.12), (1.3, 6.45, z0 - 0.12))):
        bardeaux(t, (np.array(f0), np.array(f1)), (a_ + (0, 0.02, 0), z_ + (0, 0.02, 0)), 6, 'tuile', TU, rng, 0.17, 0.014, forme='ecaille')
    for x in (-1.72, 0.0, 1.72):
        y_ = float(np.interp(x, xs, hy)) + 0.06
        tournage(b, 'laiton', [(0.10, 0), (0.11, 0.03), (0.05, 0.08), (0.04, 0.16), (0.09, 0.20)], (x, y_, zt), UP, 10, BRONZE)
        tournage(v, 'verre', [(0.09, 0.20), (0.145, 0.32), (0.150, 0.40), (0.10, 0.52)], (x, y_, zt), UP, 12, (1.0, 0.86, 0.60))
        tournage(b, 'laiton', [(0.115, 0.52), (0.12, 0.55), (0.07, 0.62), (0.03, 0.68), (0.035, 0.73), (0, 0.76)], (x, y_, zt), UP, 10, BRONZE)
        for a_ in range(5):
            w_ = a_ * 2 * math.pi / 5
            o = np.array((math.sin(w_), 0, math.cos(w_)))
            tube(b, 'laiton', [np.array((x, y_ + q_, zt)) + o * r_ for q_, r_ in ((0.20, 0.095), (0.32, 0.152), (0.40, 0.157), (0.53, 0.112))], 0.009, 5, 8, tint=BRONZE)
        b.lights.append([x, y_ + 0.36, zt, 'ffc070', 4.6, 1.2])
        b.halos.append([x, y_ + 0.36, zt, 'ffc27a', 0.55])
    # --- le toit de tuiles sarcelle, ses pignons à planches blanches
    vague = lambda x, y, q: q * 0.60 if abs((y - 0.22 * math.sin(x * 1.9) - 0.55) % 1.55 - 0.2) < 0.11 else q
    y = couvrir(t, c, rng, 0.46, 0.46, 'tuile', TU, 0.215, 0.20, 0.018, 'ecaille', 0.05, 0.10, 0.016, bois=('blanc', BL * 0.8), coule=0.0, dessin=vague)
    faitieres(t, c, rng, y, 0.46, 0.14, 0.36, 'tuile', TU * 1.05, 0.0)
    rives(t, c, rng, y, 0.46, 0.46, 0.30, 0.055, 'blanc', BL, (3, 'vagues', (0.40, 0.60, 0.62)))
    for m, sx in ((c.droite, 1), (c.gauche, -1)):
        hublot(b, v, m, D / 2, 8.25, 0.55, rng, ('blanc', BL))
        sculpture(t, 'queue', 'blanc', (sx * (A + 0.50), y - 0.10, 0), Z, UP, 1.25, BL, 900)
        for s_ in (1.6, D - 1.6):
            ancre_de_mur(b, m, s_, 5.55, 0.66, 0.02)
    for x in (-3.9, 3.9):
        lucarne(t, v, c, x, rng, 1.30, 0.90, 1, 0.95, 1.05, ('blanc', BL * 0.97), ('blanc', BL), dict(mat='tuile', tint=TU, rang=0.17, large=0.16, forme='ecaille'), (0.70, 0.78), 'carreaux', arc=0.26)
    # --- la vigie vitrée sur le faîte, sa galerie
    yv = c.faite - 0.62
    block(t, 'blanc', (0, yv + 0.42, 0), (3.9, 0.16, 3.3), BL, None, 0.02, 0, rng, 0.2)
    for sg in (-1, 1):
        q = np.array(((-1.8, yv - 1.5 * P + 0.55, sg * 1.5), (1.8, yv - 1.5 * P + 0.55, sg * 1.5), (1.8, yv + 0.36, sg * 1.5), (-1.8, yv + 0.36, sg * 1.5)))
        quad(t, 'blanc', *(q if sg > 0 else q[[1, 0, 3, 2]]), BL * 0.80)
        for x in np.linspace(-1.6, 1.6, 5):
            poutre(t, 'blanc', (x, yv - 0.35, sg * 1.50), (x, yv + 0.34, sg * 1.62), 0.10, 0.10, X, BL, 0.012, rng)
    zb = 1.55
    balustrade(t, [(-1.86, yv + 0.50, zb), (1.86, yv + 0.50, zb), (1.86, yv + 0.50, -zb), (-1.86, yv + 0.50, -zb), (-1.86, yv + 0.50, zb)], 0.80, rng, 'blanc', BL, 'bois', 0.20)
    R8, y8 = 1.02, yv + 0.50
    for i in range(8):
        a0, a1 = (i - 0.5) * math.pi / 4, (i + 0.5) * math.pi / 4
        k8 = R8 / math.cos(math.pi / 8)
        f = Mur((math.sin(a0) * k8, y8, math.cos(a0) * k8), (math.sin(a1) * k8, y8, math.cos(a1) * k8), 2.15)
        fenetre(t, f, f.long / 2, 0.62, f.long - 0.20, 1.22, rng, ('blanc', BL), 0.05, 0.06, 0.02, (0, 2), 0.030, None, mur_=('blanc', SAR), vb=v, appui=False)
        crepir(t, f, SAR, 'blanc', rng=rng, bosse=0.0, pas=0.6, sale=0.05)
        poutre(t, 'blanc', f.at(0, 0, 0.0), f.at(0, 2.15, 0.0), 0.12, 0.12, unit((math.sin(a0), 0, math.cos(a0))), BL, 0.014, rng)
        for y_, h_, sa in ((0.0, 0.10, 0.06), (1.95, 0.20, 0.13)):
            moulure(t, f, y_, h_, sa, rng, 'corniche', 'blanc', BL)
    fleche(t, (0, 0), 1.24, y8 + 2.13, y8 + 3.75, rng, 8, 0.0, (0.42, 0.30), 'tuile', TU, 0.17, 0.16, 0.014, 'ecaille', arete=('laiton', BRONZE, 0.028), mur=1.0, dessous=('blanc', BL))
    epi(t, (0, y8 + 3.66, 0), 0.5, rng, 'os', 1.0)
    girouette(t, (0, y8 + 3.95, 0), rng, 'poisson', 1.35, 35, 1.0)
    t.lights.append([0, y8 + 1.2, 0, 'ffcf8a', 9.0, 2.0])
    cheminee(t, (FOYER[0] + 0.45, H + 1.2, FOYER[1]), 12.35, 0.90, 1.35, rng, 'chaux', BL * 0.98, 'plat')
    for z in (-0.38, 0.0, 0.38):
        tournage(t, 'tuile', [(0.13, 0), (0.13, 0.05), (0.11, 0.08), (0.10, 0.38), (0.125, 0.42), (0.125, 0.47), (0.09, 0.47), (0.09, 0.2)], (FOYER[0] + 0.45, 12.45, z), Y, 12, (0.30, 0.50, 0.50), rng)
    # --- les côtes de baleine qui portent la poupe, deux lanternes de verre, l'ancre, les barils
    for sg in (-1, 1):
        for x0, x1, r_ in ((2.42, 1.80, 0.125), (1.48, 1.16, 0.105)):
            u = np.linspace(0, 1, 13)
            pts = np.stack([sg * (x0 + (x1 - x0) * u ** 1.4), -0.10 + 3.22 * np.sin(u * np.pi / 2) ** 0.92, D / 2 + 0.20 + 0.86 * (1 - np.cos(u * np.pi / 2)) ** 1.1], 1)
            tube(b, 'os', pts, np.interp(u, (0, 0.10, 0.5, 0.9, 1), (1.35, 1.0, 0.95, 0.85, 1.05)) * r_, 10, 0, 0.72, X, tints(rng, IVOIRE, 0.03), rng)
            for q in (2, 9):
                ligature(b, pts[q], unit(pts[q + 1] - pts[q - 1]), r_ * 1.02, 0.15, 0.016)
        b.merge(lanterne(3, 1.20, rng), (sg * 1.36, 2.78, D / 2 + 1.18))
    ancre_marine(b, (4.55, 0.02, D / 2 + 0.62), rng, 1.75, -16, 24)
    b.merge(tonneau(0.30, 0.86, 18, 'chene', DERIVE, 'corde', rng), (-5.45, 0, D / 2 + 0.62))
    b.merge(tonneau(0.26, 0.70, 16, 'chene', DERIVE, 'corde', rng), (-4.85, 0, D / 2 + 0.75))
    Ch.coil(b, (5.35, 0.02, D / 2 + 1.05), 0.30, 5, 0.04)
    marches(b, D / 2, 2, 3.0, rng, 'taille', GR * 1.08, 0.085, 0.46)
    herbes_au_pied(b, c, rng, 80, (6, 7, 6), (0.24, 0.5), (0.94, 0.98, 0.86), [(0, D / 2 + 0.5, 2.2), (4.6, D / 2 + 0.6, 1.0), (-5.2, D / 2 + 0.6, 0.9)])
    dedans(b, c, rng, 0.45, murs=(0.58, 0.60, 0.60), plancher=('bois', DERIVE), haut=2.95, ou=(-3.2, 1.0, 0.4), force=2.2)


def ancre_marine(b, at, rng, h=1.7, penche=-14, yaw=0.0, tint=(0.50, 0.51, 0.54)):
    """Une vieille ancre de navire debout contre un mur : verge, jas de bois, organeau, bras et pattes."""
    o = Bag()
    poutre(o, 'forge', (0, 0.06, 0), (0, h, 0), 0.085, 0.075, Z, tint, 0.014, rng)
    a = np.linspace(-1.05, 1.05, 17)
    R = h * 0.40
    arc_ = np.stack([np.sin(a) * R, R * (1 - np.cos(a)) + 0.0, 0 * a], 1)
    tube(o, 'forge', arc_, np.interp(np.abs(a), (0, 1.05), (0.058, 0.032)), 8, tint=tint, flat=0.8, up=Z)
    for sg in (-1, 1):
        p, q = arc_[-1 if sg > 0 else 0], unit(arc_[-1 if sg > 0 else 0] - arc_[-3 if sg > 0 else 2])
        side = np.array((-q[1], q[0], 0)) * sg
        pal = np.array((p + q * 0.16, p - q * 0.10 + Z * 0.13, p - q * 0.20, p - q * 0.10 - Z * 0.13)) + side * 0.030
        o.add('forge', pal, ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)), pal[:, :2], tint)
    poutre(o, 'chene', (0, h * 0.90, -0.62), (0, h * 0.90, 0.62), 0.12, 0.13, UP, VIEUX, 0.02, rng, bouts=1, scale=None)
    for z in (-0.32, 0.32, -0.10, 0.10):
        bande(o, 'forge', [np.array((0.07, h * 0.90 + 0.07, z)), np.array((0.07, h * 0.90 - 0.07, z)), np.array((-0.07, h * 0.90 - 0.07, z)), np.array((-0.07, h * 0.90 + 0.07, z)), np.array((0.07, h * 0.90 + 0.07, z))],
              [X, X - Y, -X - Y, -X + Y, X + Y], 0.035, 0.008, FER)
    anneau(o, 'forge', (0, h + 0.10, 0), Z, 0.12, 0.020, tint, 18, 7)
    return b.merge(o, at, yaw=yaw, pitch=penche)


CHOIX = {'numero': 103, 'element': "Le manoir", 'boite': (W + 1.2, 11.0, D + 1.2), 'choix': {
    1: {'titre': 'Le manoir des corbeaux', 'texte': "pierre sombre, porche en arc brisé, tourelle d'angle, fenêtres en ogive, loups de pierre, bannières noires", 'fait': corbeaux},
    2: {'titre': "L'hôtel des guildes", 'texte': "pierre claire, balcon sur colonnes, oriels à colombages, tuiles à losanges, fronton au soleil, or et bannières rouges", 'fait': guildes},
    3: {'titre': "La maison de l'armateur", 'texte': "murs blanchis, château de poupe au-dessus de la porte, vigie vitrée sur le toit, côtes de baleine, ancre", 'fait': armateur}}}


def rang(scene=2, qui=3, haut=5.6, demi=8.3, detail=((3.2, 6.6, 3.6), 3.7, 26), **k):
    vue = {'scene': scene, 'creux': [-W / 2, W / 2, -D / 2, D / 2], 'look': [0.1, haut, 0.3], 'lentille': 28, **k}
    return [(980, [{**vue, 'cap': 30, 'plongee': 6, 'half': demi, 'large': 1.22, 'gens': [['burgher', 4.2, 7.4, 20, qui, '']]}, {**vue, 'cap': -146, 'plongee': 10, 'half': demi, 'large': 1.0}]),
            (660, [{**vue, 'look': [0.2, 2.35, D / 2 + 0.3], 'half': 2.75, 'cap': 14, 'plongee': 2, 'large': 0.92}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 4, 'large': 1.0},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 6, 'half': demi - 0.2, 'large': 1.20}])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'maison:manor', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(haut=6.7, demi=9.1, detail=((0.0, 4.55, D / 2 + 0.5), 3.0, 20))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
