"""141. Le beffroi (« belfry ») : une salle de 6.4 x 4.4 m, murs de 5 m, et devant elle une tour de 5.2 m de côté, haute de 14 m, sa flèche jusqu'à 22 m.
Une horloge éclairée sur chacune des quatre faces, à 11.4 m. Porte 1.9 x 2.9, deux bannières. Dessiné le long de x (la façade vers +x), puis tourné vers +z.
Les cadrans n'ont ni chiffres ni lettres : douze marques inventées.
python e141_beffroi.py <dossier> [choix] [brouillon]"""
import sys

from sacre import *  # noqa: F401,F403
from e107_eglise import tourner, vers_x

XT, R = 2.2, 2.6                                                                                                  # l'axe de la tour, son demi-côté
W, D, H = 4.7, 6.4, 5.0                                                                                           # la salle, de x = -4.8 à -0.1
XS = -4.8 + W / 2


def sol(b, rng, n=90, tint=(0.86, 0.94, 0.82)):
    c = Corps(9.8, 6.4, 1.0, 0)
    return herbes_au_pied(b, c, rng, n, (0, 6, 4, 3), (0.22, 0.44), tint, [(5.2, 0, 1.8)])


def eclaire(b, m, s, y, couleur, force=1.2, halo=2.2):
    """La lueur d'un cadran."""
    p = m.at(s, y, 0.6)
    b.halos.append([*p, couleur, halo])
    if force:
        b.lights.append([*m.at(s, y, 1.1), couleur, 7.0, force, 0.15])


# --- 1. Le beffroi de l'horloge noire ---------------------------------------------------------------------------------------------

def horloge_noire(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    PI, CL = np.array((0.50, 0.52, 0.58)), np.array((0.70, 0.72, 0.77))
    AR = dict(mat='ardoise', tint=(0.46, 0.49, 0.56), rang=0.26, large=0.21, epais=0.016, forme='droit', mousse=0.10, spread=0.09)
    F = np.asarray(FUME) * 1.15
    tour = Corps(2 * R, 2 * R, 13.4, 0.0, (XT, 0))
    salle = Corps(W, D, H, 1.12, (XS, 0))
    # --- la salle
    for m, S in ((salle.avant, (1.25, 3.05)), (salle.arriere, (W - 1.25, W - 3.05))):
        for s in S:
            fenetre(b, m, s, 1.75, 0.95, 1.85, rng, ('chene', F), 0.24, 0.07, 0.02, (1, 1), plomb='losanges', arc=0.42, mur_=('taille', PI * 0.8), appui=False, vb=v)
            voussoirs(b, m, s, 1.75, 0.95, 1.85, 0.42, 0.20, 0.05, rng, 'taille', CL, 7, cle=CL * 1.05)
    m = salle.gauche
    fenetre(b, m, D / 2, 1.75, 1.35, 2.35, rng, ('chene', F), 0.24, 0.07, 0.02, (2, 2), plomb='losanges', arc=0.62, mur_=('taille', PI * 0.8), appui=False, vb=v)
    voussoirs(b, m, D / 2, 1.75, 1.35, 2.35, 0.62, 0.22, 0.05, rng, 'taille', CL, 9, cle=CL * 1.05)
    for i, m in enumerate(salle.murs):
        if i == 1:
            continue
        appareiller(b, m, 0, 99 if m.pignon else H, rng, 0.36, (0.48, 1.0), 'taille', PI, (0.004, 0.03), 0.018, 0.012, 0.11, mousse=0.12)
        moellons(b, m.decale(0.12), 0, 0.70, rng, (0.66, 0.38), (0.56, 0.58, 0.63), profond=(0.03, 0.14), mousse=0.35)
        chaine_d_angle(b, m.a, m.n, -m.d, 0.0, H, rng, 0.36, (0.34, 0.62), tint=CL, sors=0.05)
        if m.pignon:
            hublot(b, v, m, D / 2, 6.45, 0.42, rng, ('taille', CL), 0.05, 3)
        else:
            modillons(b, m, H - 0.42, 0.24, 0.22, rng, 0.55, 0.17, tint=CL)
    y = couvrir(t, salle, rng, 0.42, 0.34, 'ardoise', AR['tint'], 0.26, 0.21, 0.016, 'droit', 0.12, 0.09, cotes=(1, -1), coule=0.0)
    faitieres(t, salle, rng, y + 0.04, 0.34, 0.14, 0.42, 'ardoise', np.array((0.40, 0.43, 0.50)), 0.0)
    crete(t, salle.centre[0] - W / 2 - 0.2, -0.5, y + 0.12, 0.0, rng, 0.36, 0.34)
    for p, u, o, sz in rives(t, salle, rng, y, 0.34, 0.42, 0.28, 0.05, 'chene', F, (1, 'tresse', GRAVE[1]), 0.55, 0.0, cotes=(-1,)):
        sculpture(t, 'corbeau', 'chene', p - u * 0.12, unit(u + UP * 0.05), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 0.62, F * 1.2, 1500, sz > 0)
    cheminee(b, (XS - 1.2, 0, -1.65), 9.0, 0.95, 0.80, rng, 'moellon', (0.56, 0.58, 0.63), mousse=0.2)

    # --- la tour
    m = tour.droite
    porte(b, m, R, 1.9, 2.9, rng, ('chene', F * 1.35), ('chene', F), 0.1, 0.95, 0, 'planches', (FER_CLAIR, 'crosses'), 0.26, 0.0, ('taille', PI * 0.75), encadre=False, deux=True, seuil=('roc', (0.62, 0.64, 0.68)))
    for m in tour.murs:                                                                                            # les ouïes des cloches, par deux
        for s in (R - 0.60, R + 0.60):
            m.percer(s - 0.40, s + 0.40, 7.85, 9.65)
    gable = 1.66
    for i, m in enumerate(tour.murs):
        appareiller(b, m, 0.0 if i != 3 else 5.0, 13.4, rng, 0.38, (0.5, 1.05), 'taille', PI, (0.004, 0.034), 0.02, 0.012, 0.11, mousse=0.06)
        if i != 3:
            moellons(b, m.decale(0.16), 0, 1.05, rng, (0.74, 0.42), (0.56, 0.58, 0.63), profond=(0.04, 0.18), mousse=0.35, trous=[(R - 1.25, R + 1.25, 0, 4)] if i == 1 else [])
        for s in (0.44, m.long - 0.44):
            if i != 3:
                contrefort(b, m, s, 0.74, [(0.0, 3.6, 0.55), (3.6, 6.9, 0.32)], rng, tint=CL * 0.92, rang=0.38, mousse=0.10)
        moulure(b, m, 7.08, 0.30, 0.24, rng, 'corniche', tint=CL)
        moulure(b, m, 9.90, 0.22, 0.18, rng, 'larmier', tint=CL)
        planche(b, 'taille', m.at(0.5, 6.86, 0.02), m.at(m.long - 0.5, 6.86, 0.02), 0.34, 0.05, m.n, PI * 0.72, 0.01)
        frise(b, 1, 'runes', m.at(0.55, 6.86, 0.048), m.at(m.long - 0.55, 6.86, 0.048), m.n, 0.28, (0.86, 0.90, 0.98))
        for s in (R - 0.60, R + 0.60):
            abat_sons(b, m, s, 7.85, 0.80, 1.80, Ogive(0.70), rng, ('chene', F * 1.2), 0.0, 0.36, ('taille', PI), 5, False)
            voussoirs(b, m, s, 7.85, 0.80, 1.80, Ogive(0.70), 0.18, 0.05, rng, 'taille', CL, 8)
        # le mur de l'horloge, qui monte en pignon devant la flèche
        f = Mur(m.at(R - gable, 0, 0.16), m.at(R + gable, 0, 0.16), 13.25, 1.95)
        appareiller(b, f, 10.10, 99, rng, 0.34, (0.42, 0.86), 'taille', PI * 1.10, (0.004, 0.02), 0.016, 0.010, 0.09)
        for sg in (-1, 1):
            q = Mur(m.at(R - gable, 0, 0.0), m.at(R - gable, 0, 0.16), 13.3) if sg < 0 else Mur(m.at(R + gable, 0, 0.16), m.at(R + gable, 0, 0.0), 13.3)
            appareiller(b, q, 10.10, 13.3, rng, 0.34, (0.2, 0.4), 'taille', PI)
            u0, u1 = f.at(gable + sg * (gable + 0.10), 13.10, -0.04), f.at(gable, 13.25 + 1.95 * gable + 0.02, -0.04)
            for j in range(6):
                p, z = u0 + (u1 - u0) * j / 6, u0 + (u1 - u0) * (j + 0.985) / 6
                poutre(b, 'taille', p, z, 0.44, 0.19, UP, tints(rng, CL, 0.05), 0.03, rng)
            pinacle(b, f.at(gable + sg * gable, 13.25, -0.02), 1.35, 0.17, rng, tint=CL)
        o, _ = pignonnet(rng, gable - 0.02, 0.0, 1.95, AR, ('chene', F), None, None, 0.4, 0.0, 0.08, None, 1.9)
        t.merge(o, m.at(R, 13.22, -0.02), (0, 90, 180, -90)[i])
        voussoirs(b, f, gable, 11.55 - 1.42, 2.84, 2.84, 1.42, 0.24, 0.07, rng, 'taille', CL * 1.04, 22)
        cadran(v, f, gable, 11.55, 1.24, rng, 1, (10, 9), 0.05)
        eclaire(v, f, gable, 11.55, 'b8d0f0', 1.6 if i == 1 else 0)
        signe(b, 1, 'corbeau', f.at(gable, 13.95, 0.03), f.n, 1.02, UP, (0.88, 0.92, 1.0))
        q = f.at(gable, 13.25 + 1.95 * gable + 0.12, -0.02)
        block(b, 'taille', q + UP * 0.10, (0.36, 0.26, 0.36), CL, None, 0.03, 0.004, rng, 0.2)
        sculpture(b, 'corbeau', 'forge', q + UP * 0.30, unit(m.n * (1 if i % 2 else 0.4) + m.d * (0.35 if i % 2 else -0.9)), UP, 0.66, (0.40, 0.41, 0.46), 1500)
        # l'échauguette de l'angle
        c = m.at(0, 0, 0.0) + unit(m.n - m.d) * 0.16
        cx = (c[0], c[2])
        culot(b, cx, 0.86, 9.05, 10.45, rng, 'taille', CL * 0.96, 5, 0.14, 24)
        ech = MurRond(cx, 0.82, 3.75, base=10.42)
        appareiller(b, ech, 0, 3.75, rng, 0.34, (0.36, 0.62), 'taille', PI * 1.05, (0.004, 0.016), 0.014, 0.010, 0.10)
        moulure(b, ech, 3.45, 0.30, 0.20, rng, 'corniche', tint=CL, pas=0.6)
        for a in (-45, 45):
            cap = (0, 90, 180, 270)[i] - 45 + a
            pl = ech.plat(cap, 0.5, 0.012, 1.35)
            quad(v, 'vitre', pl.at(0.17, 0.0), pl.at(0.33, 0.0), pl.at(0.33, 1.05), pl.at(0.17, 1.05), 1.0, ((0.3, 0.9), (0.7, 0.9), (0.7, 0.1), (0.3, 0.1)))
            cadre_de_pierre(b, pl, 0.25, 0.0, 0.16, 1.05, rng, 0.10, 0.03, 'taille', CL, linteau=0.04, appui=0.03)
        toit_rond(t, cx, [(1.10, 14.10), (0.95, 14.42), (0.52, 15.9), (0.20, 17.2), (0.015, 18.2)], rng, 'ardoise', AR['tint'], 0.24, 0.19, 0.015, forme='droit', mur=0.80, dessous=('chene', F))
        epi(t, (cx[0], 18.10, cx[1]), 0.95, rng, 'fer', 1.1)
    fleche(t, (XT, 0), 2.62, 13.42, 23.6, rng, 4, 0.0, (0.13, 0.30), 'ardoise', AR['tint'], 0.27, 0.22, 0.016, 'droit', 0.06, 0.09, ('forge', (0.46, 0.48, 0.53), 0.045), ('chene', F), 2.4)
    for i in range(4):                                                                                             # quatre petites lucarnes haut dans la flèche
        o, _ = pignonnet(rng, 0.30, 0.42, 1.9, {**AR, 'rang': 0.16, 'large': 0.14, 'epais': 0.012}, ('chene', F * 1.2), None, None, 0.4, 0.0, 0.08, ('chene', F), 0.35)
        block(o, 'chene', (0, -0.36, 0.06), (0.52, 0.80, 0.50), F, None, 0.02, 0.003, rng)
        for k in range(4):
            planche(o, 'chene', (-0.19, -0.60 + k * 0.15, 0.33), (0.19, -0.60 + k * 0.15, 0.33), 0.12, 0.02, unit(Z + UP), F * 1.4, 0.003, rng)
        t.merge(o, np.array((XT, 18.35, 0)) + turn(90 * i) @ np.array((0, 0, 0.98)), 90 * i)
    girouette(t, (XT, 23.45, 0), rng, 'corbeau', 1.75, 35, 1.0)
    m = tour.droite
    voussoirs(b, m, R, 0, 1.9, 2.9, 0.95, 0.36, 0.13, rng, 'taille', CL, 13, cle=CL * 1.08)
    voussoirs(b, m, R, 0, 2.62, 3.26, 1.31, 0.20, 0.22, rng, 'taille', PI * 1.15, 17, nu=0.02)
    medaillon(b, m, R, 5.10, 0.60, rng, 1, 'betes', (0.20, 0.22, 0.28), (0.86, 0.90, 0.98), ('taille', CL), 0.03)
    for sg in (-1, 1):
        banniere(b, m, R + sg * 1.29, 6.50, 0.84, 2.7, rng, 1, 'corbeau', (0.26, 0.36, 0.56), (0.86, 0.90, 0.98), (0.66, 0.70, 0.80), 'queue', 0.24, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR))
        q = m.at(R + sg * 1.62, 2.85, 0.02)
        tube(b, 'forge', [q, q + X * 0.35 + UP * 0.22, q + X * 0.62 + UP * 0.12], 0.024, 6, 9, tint=FER)
        b.merge(lanterne(1, 1.25, rng), q + X * 0.62 + UP * 0.10)
    vers_x(b, marches(Bag(), 0.0, 2, 2.9, rng, 'taille', PI * 1.1, 0.03 if e.jeu else 0.12, 0.40), (XT + R + 0.18, 0, 0))
    sol(b, rng)
    tourner(e, murs=b, vitres=v, toit=t)


# --- 2. Le beffroi des guildes ------------------------------------------------------------------------------------------------------

def guildes(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    PI, CL, BRUN, CR = np.array((0.84, 0.82, 0.78)), np.array((0.95, 0.94, 0.91)), np.array((0.62, 0.42, 0.33)), np.array((0.96, 0.93, 0.85))
    TU = dict(mat='tuile', tint=TERRE_CUITE, rang=0.25, large=0.20, epais=0.018, forme='ecaille', mousse=0.0, spread=0.12)
    salle = Corps(W, D, H, 1.12, (XS, 0))
    tour = Corps(2 * R, 2 * R, 9.75, 0.0, (XT, 0))
    G = R + 0.32
    haut_ = Corps(2 * G, 2 * G, 13.45, 0.0, (XT, 0))
    # --- la salle : pierre en bas, pans de bois en haut, les enseignes des guildes
    S1 = 1.35
    for i, m in enumerate(salle.murs):
        if i == 1:
            continue
        P_ = appuyer(m, 0.95) if False else list(np.linspace(0.10, m.long - 0.10, 6 if m.pignon else 5))
        W_ = [(P_[1], P_[2]), (P_[3], P_[4])] if m.pignon else [(P_[1], P_[2]), (P_[2], P_[3])]
        for a, z in W_:
            fenetre(b, m, (a + z) / 2, 2.35, z - a - 0.22, 1.45, rng, ('chene', BRUN), 0.12, 0.05, 0.03, (1, 1), plomb='losanges', mur_=('crepi', CR * 0.8), vb=v, volets=None,
                    fleurs=dict(tons=((0.85, 0.24, 0.20), (0.95, 0.90, 0.80)), bac=('chene', BRUN)))
        crepir(b, m, CR, 'crepi', S1, None if m.pignon else H, rng, 0.012, 0.34, 0.15)
        appareiller(b, m.decale(0.08), 0, S1, rng, 0.33, (0.46, 0.95), 'taille', PI, mousse=0.10)
        moulure(b, m, S1 - 0.02, 0.14, 0.14, rng, 'larmier', tint=CL)
        mo = [('x', 0.0, 0.32) if any(abs(a - P_[k]) < 1e-6 for a, _ in W_) else 'x' for k in range(len(P_) - 1)]
        colombage(b, m, S1 + 0.10, H, P_, mo, rng, BRUN, 0.17, arc=0.06, sabliere=(0.18, 0.22))
        if m.pignon:
            colombage_pignon(b, m, H, rng, BRUN, 0.16, entraits=(0.42,), montants=(0.3, 0.7))
            hublot(b, v, m, D / 2, 6.55, 0.0001, rng, ('chene', BRUN), 0.04, 3) if False else None
    m = salle.gauche
    for k, (s, nom, ch) in enumerate(((1.05, 'cles', (0.60, 0.13, 0.11)), (D / 2, 'balance', (0.18, 0.28, 0.42)), (D - 1.05, 'tour', (0.60, 0.13, 0.11)))):
        medaillon(b, m, s, 4.42 if k != 1 else 6.35, 0.36 if k != 1 else 0.58, rng, 2, nom, ch, (0.98, 0.80, 0.42), ('laiton', OR), 0.10)
    y = couvrir(t, salle, rng, 0.46, 0.38, 'tuile', TERRE_CUITE, 0.25, 0.20, 0.018, 'ecaille', 0.0, 0.12, bois=('chene', BRUN), coule=0.0)
    faitieres(t, salle, rng, y + 0.04, 0.38, 0.15, 0.40, coule=0.0)
    rives(t, salle, rng, y, 0.38, 0.46, 0.26, 0.05, 'chene', BRUN, (2, 'losanges', GRAVE[2]), 0.0, 0.0, cotes=(-1,))
    epi(t, (XS - W / 2 - 0.36, y + 0.10, 0), 1.0, rng, 'or', 0.95)

    # --- la tour de pierre claire
    m = tour.droite
    porte(b, m, R, 1.9, 2.9, rng, ('chene', (0.74, 0.30, 0.24)), ('chene', BRUN), 0.1, 0.95, 0, 'panneaux', (FER, 'droit'), 0.24, 0.0, ('taille', PI * 0.8), encadre=False, deux=True, seuil=('taille', PI))
    fenetre(b, m, R, 5.05, 1.15, 1.95, rng, ('blanc', (0.95, 0.95, 0.92)), 0.20, 0.06, 0.02, (1, 2), plomb='losanges', arc=0.50, mur_=('taille', PI * 0.8), appui=False, vb=v)
    for m in tour.murs:
        for s in ((R - 0.85, R + 0.85) if m is not tour.gauche else ()):
            m.percer(s - 0.34, s + 0.34, 7.95, 9.10)
    for i, m in enumerate(tour.murs):
        appareiller(b, m, 0.0 if i != 3 else 5.0, 9.75, rng, 0.34, (0.46, 0.95), 'taille', PI, (0.004, 0.018), 0.014)
        if i != 3:
            appareiller(b, m.decale(0.12), 0, 0.85, rng, 0.42, (0.7, 1.2), 'taille', PI * 0.86, (0.0, 0.01), 0.025, trous=[(R - 1.4, R + 1.4, 0, 4)] if i == 1 else [], mousse=0.12)
        moulure(b, m, 7.18, 0.24, 0.20, rng, 'corniche', tint=CL)
        chaine_d_angle(b, m.a, m.n, -m.d, 0.0 if i in (1, 2) else 5.2, 9.75, rng, 0.34, (0.36, 0.66), tint=CL, sors=0.05)
        for s in ((R - 0.85, R + 0.85) if i != 3 else ()):
            fenetre(b, m, s, 7.95, 0.68, 1.15, rng, ('blanc', (0.95, 0.95, 0.92)), 0.18, 0.05, 0.02, (1, 1), plomb='losanges', arc=0.34, mur_=('taille', PI * 0.8), appui=False, vb=v, percer=False)
            voussoirs(b, m, s, 7.95, 0.68, 1.15, 0.34, 0.15, 0.045, rng, 'taille', CL, 7, cle=(0.72, 0.34, 0.26))
        for s in np.linspace(0.30, m.long - 0.30, 6):                                                              # les consoles de bois sous l'étage de l'horloge
            console(b, m, s, 9.78, 0.36, 0.62, rng, BRUN, 'chene', 0.17)
    m = tour.droite
    voussoirs(b, m, R, 0, 1.9, 2.9, 0.95, 0.34, 0.12, rng, 'taille', CL, 13, cle=(0.98, 0.80, 0.42))
    voussoirs(b, m, R, 5.05, 1.15, 1.95, 0.50, 0.20, 0.05, rng, 'taille', CL, 9, cle=(0.72, 0.34, 0.26))
    # le balcon du crieur
    for s in np.linspace(R - 1.10, R + 1.10, 4):
        console(b, m, s, 4.28, 0.95, 0.75, rng, CL, 'taille', 0.20)
    block(b, 'taille', m.at(R, 4.38, 0.52), (1.08, 0.20, 2.72), CL, None, 0.03, 0.004, rng, 0.2)
    balustrade(b, [m.at(R - 1.24, 4.48, 0.05), m.at(R - 1.24, 4.48, 0.92), m.at(R + 1.24, 4.48, 0.92), m.at(R + 1.24, 4.48, 0.05)], 0.86, rng, 'taille', CL, 'balustre', 0.22)
    for sg in (-1, 1):
        banniere(b, m, R + sg * 1.92, 7.00, 0.84, 3.3, rng, 2, 'tour', np.asarray(GARANCE) * 1.15, DORE, DORE, 'queue', 0.24, frise_=('losanges', (0.84,)))
        q = m.at(R + sg * 1.55, 2.75, 0.02)
        tube(b, 'forge', [q, q + X * 0.35 + UP * 0.22, q + X * 0.62 + UP * 0.12], 0.022, 6, 9, tint=FER)
        b.merge(lanterne(2, 1.2, rng), q + X * 0.62 + UP * 0.10)

    # --- l'étage de l'horloge : pans de bois, quatre astrolabes
    for i, m in enumerate(haut_.murs):
        poutre(b, 'chene', m.at(-0.06, 9.92, 0.02), m.at(m.long + 0.06, 9.92, 0.02), 0.30, 0.28, UP, BRUN, 0.03, rng)
        frise(b, 2, 'pampre', m.at(0.2, 9.92, 0.172), m.at(m.long - 0.2, 9.92, 0.172), m.n, 0.20, GRAVE[2])
        crepir(b, m, CR, 'crepi', 9.9, 13.45, rng, 0.010, 0.34, 0.10)
        P_ = [0.13, 0.98, 2.0, m.long - 2.0, m.long - 0.98, m.long - 0.13]
        P_ = [0.13, 1.02, m.long - 1.02, m.long - 0.13]
        colombage(b, m, 10.06, 13.45, P_, ['x', '.', 'x'], rng, BRUN, 0.19, arc=0.0, sabliere=(0.14, 0.24), sors=0.05)
        for q in (0.0, m.long):
            poutre(b, 'chene', m.at(q, 10.05, 0.0), m.at(q, 13.4, 0.0), 0.30, 0.30, m.n, BRUN * 1.05, 0.03, rng)
        cadran(v, m, G, 11.72, 1.40, rng, 2, (10, 9), 0.10)
        eclaire(v, m, G, 11.72, 'ffd890', 1.4 if i == 1 else 0)
        soleil(b, m.at(G, 11.72, 0.19), m.n, 0.42)
        for a in range(4):                                                                                         # les quatre coins du cadre : lune, soleil, étoile, vent
            u = math.pi / 4 + a * math.pi / 2
            c = m.at(G + 1.55 * math.cos(u) * 1.12, 11.72 + 1.55 * math.sin(u) * 1.02, 0.06)
            boule(b, 'laiton', c, 0.085, OR, 10, 6, 0.6, m.n)
    y0 = 13.42
    jupe(t, (XT, 0), (G + 0.42, G + 0.42), y0, (2.02, 2.02), y0 + 0.82, rng, TU, ('laiton', VIEIL_OR, 0.035), ('chene', BRUN))

    # --- le carillon à jour, ses cloches, ses deux sonneurs
    q, yc = 1.92, y0 + 0.72
    cage = Corps(2 * q, 2 * q, 3.0, 0.0, (XT, 0), yc)
    quad(b, 'chene', (XT - q, yc + 0.02, q), (XT + q, yc + 0.02, q), (XT + q, yc + 0.02, -q), (XT - q, yc + 0.02, -q), BRUN * 0.8)
    for i, m in enumerate(cage.murs):
        poutre(b, 'chene', m.at(0, 0, 0), m.at(0, 3.0, 0), 0.26, 0.26, m.n, BRUN * 1.05, 0.03, rng)
        poutre(b, 'chene', m.at(-0.1, 2.90, 0), m.at(m.long + 0.1, 2.90, 0), 0.26, 0.24, UP, BRUN, 0.03, rng)
        for s in (m.long / 3, 2 * m.long / 3):
            colonne(b, m.at(s, 0, 0), 2.40, 0.085, rng, 'chene', BRUN * 1.08, 10)
        for j in range(3):
            u = np.linspace(0, np.pi, 11)
            w = m.long / 3 - 0.10
            poutre(b, 'chene', m.at(m.long * (j + 0.5) / 3 - np.cos(u) * w / 2, 2.38 + np.sin(u) * 0.36, np.zeros(11)), None, 0.10, 0.13, m.n, BRUN, 0.012, rng)
            o = Bag()
            cloche(o, 0.0, 0.36 - 0.05 * (j == 1), 0.235 - 0.03 * (j == 1), 'laiton', OR, None, ('chene', BRUN, 0.40))
            b.merge(o, m.at(m.long * (j + 0.5) / 3, 2.28, -0.05), (0, 90, 180, 270)[i])
            if j != 1:
                o = Bag()
                cloche(o, 0.0, 0.28, 0.18, 'laiton', OR, None, ('chene', BRUN, 0.34))
                b.merge(o, m.at(m.long * (j + 0.5) / 3, 1.62, -0.10), (0, 90, 180, 270)[i])
        balustrade(b, [m.at(0.12, 0, 0), m.at(m.long - 0.12, 0, 0)], 0.72, rng, 'chene', BRUN * 1.05, 'bois', 0.24, des=False)
    o = Bag()
    cloche(o, 0.0, 1.35, 0.86, 'laiton', OR, (2, 'rosettes', GRAVE[2]), ('chene', BRUN, 1.7), cotes=30)
    b.merge(o, (XT, yc + 2.75, 0), 90)
    m = cage.droite                                                                                                # devant, la cloche des heures entre ses deux sonneurs
    f = m.at(m.long / 2, 0, 0.72)
    block(b, 'chene', f + (-0.12, -0.02, 0), (1.05, 0.16, 3.3), BRUN, None, 0.02, 0.004, rng, 0.3)
    for sg in (-1, 1):
        o = jaquemart(rng, 1 if sg < 0 else -1, GARANCE if sg < 0 else (0.18, 0.28, 0.46), 1.12)
        b.merge(o, f + (0.05, 0.06, sg * 1.18), sg * 62)
    pot = np.array([f + (-0.55, 0.0, 0), f + (-0.45, 1.9, 0), f + (-0.10, 2.35, 0), f + (0.12, 2.22, 0)])
    tube(b, 'forge', Ch.spline(pot, 14), 0.045, 8, tint=FER)
    o = Bag()
    cloche(o, 0.0, 0.74, 0.46, 'laiton', OR, (2, 'losanges', GRAVE[2]), ('chene', BRUN, 0.55))
    b.merge(o, f + (0.12, 2.05, 0), 90)
    ys = yc + 3.0
    fleche(t, (XT, 0), 2.42, ys - 0.05, ys + 6.4, rng, 4, 0.0, (0.24, 0.52), 'tuile', TERRE_CUITE, 0.25, 0.20, 0.018, 'ecaille', arete=('laiton', VIEIL_OR, 0.040), dessous=('chene', BRUN), mur=1.8)
    for i in range(4):
        o, _ = pignonnet(rng, 0.42, 0.60, 1.5, {**TU, 'rang': 0.17, 'large': 0.14, 'epais': 0.014}, ('chene', BRUN), None, None, 0.4, 0.0, 0.10, ('chene', BRUN * 0.8), 0.6)
        t.merge(o, np.array((XT, ys + 0.62, 0)) + turn(90 * i) @ np.array((0, 0, 1.55)), 90 * i)
    tournage(t, 'laiton', [(0.10, -0.40), (0.13, -0.05), (0.05, 0.02), (0.05, 0.30), (0.17, 0.40), (0.19, 0.52), (0.15, 0.64), (0.05, 0.70), (0.03, 0.95)], (XT, ys + 6.35, 0), UP, 14, OR)
    girouette(t, (XT, ys + 7.1, 0), rng, 'fanion', 1.5, 35, 0.9)
    vers_x(b, marches(Bag(), 0.0, 2, 2.9, rng, 'taille', PI * 0.95, 0.03 if e.jeu else 0.12, 0.40), (XT + R + 0.14, 0, 0))
    sol(b, rng)
    tourner(e, murs=b, vitres=v, toit=t)


# --- 3. Le beffroi des marées ---------------------------------------------------------------------------------------------------------

def marees(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    BL, TQ, DE, GR = np.array((0.95, 0.95, 0.93)), np.array((0.54, 0.65, 0.67)), np.asarray(DERIVE), np.array((0.62, 0.68, 0.72))
    TU = dict(mat='tuile', tint=np.array((0.50, 0.63, 0.65)), rang=0.24, large=0.20, epais=0.018, forme='ecaille', mousse=0.0, spread=0.12)
    salle = Corps(W, D, H, 1.12, (XS, 0))
    pied_ = Corps(2 * R, 2 * R, 4.9, 0.0, (XT, 0))
    # --- la salle blanche
    for i, m in enumerate(salle.murs):
        if i == 1:
            continue
        moellons(b, m, 0, 99 if m.pignon else H, rng, (0.50, 0.30), BL, profond=(0.015, 0.05), chaux=0.90, joint=(0.92, 0.92, 0.90)) if not m.pignon else crepir(b, m, BL, 'crepi', 0, None, rng, 0.02, 0.3, 0.3)
        moellons(b, m.decale(0.12), 0, 0.60, rng, (0.66, 0.38), GR, profond=(0.03, 0.14), mousse=0.40)
        chaine_d_angle(b, m.a, m.n, -m.d, 0.0, H, rng, 0.34, (0.32, 0.58), 'taille', GR, 0.05)
        for s in ((1.25, 3.05) if not m.pignon else (1.45, D - 1.45)):
            s = W - s if i == 2 else s
            hublot(b, v, m, s, 2.55, 0.50, rng, ('blanc', TQ), 0.05, 3)
        if m.pignon:
            hublot(b, v, m, D / 2, 6.15, 0.40, rng, ('blanc', TQ), 0.04, 3)
    y = couvrir(t, salle, rng, 0.46, 0.36, 'tuile', TU['tint'], 0.24, 0.20, 0.018, 'ecaille', 0.0, 0.12, bois=('bois', DE), coule=0.0)
    faitieres(t, salle, rng, y + 0.04, 0.36, 0.15, 0.40, 'tuile', TU['tint'] * 0.86, 0.0)
    rives(t, salle, rng, y, 0.36, 0.46, 0.26, 0.05, 'blanc', BL, (3, 'vagues', (0.44, 0.60, 0.62)), 0.0, 0.0, cotes=(-1,))
    nm = nef(rng, 1.35)
    t.merge(nm, (XS - W / 2 - 0.30, y + 0.12, 0), 180) if False else None

    # --- la tour : un pied carré, une jupe de tuiles, huit pans blancs
    m = pied_.droite
    porte(b, m, R, 1.9, 2.9, rng, ('bois', (0.42, 0.60, 0.62)), ('bois', DE), 0.1, 0.95, 0, 'planches', (FER, 'crosses'), 0.24, 0.0, ('crepi', BL * 0.75), encadre=False, deux=True, seuil=('roc', GR))
    for i, m in enumerate(pied_.murs):
        if i == 3:
            continue
        moellons(b, m, 0, 4.9, rng, (0.52, 0.32), BL, profond=(0.02, 0.06), chaux=0.88, joint=(0.92, 0.92, 0.90))
        moellons(b, m.decale(0.14), 0, 0.85, rng, (0.72, 0.42), GR, profond=(0.03, 0.16), mousse=0.40, trous=[(R - 1.3, R + 1.3, 0, 4)] if i == 1 else [])
        chaine_d_angle(b, m.a, m.n, -m.d, 0.0, 4.9, rng, 0.34, (0.34, 0.62), 'taille', GR, 0.06)
        if i != 1:
            hublot(b, v, m, R, 2.7, 0.48, rng, ('blanc', TQ), 0.05, 3)
    jupe(t, (XT, 0), (R + 0.34, R + 0.34), 4.74, (2.30, 2.30), 5.52, rng, TU, ('blanc', BL, 0.05), ('bois', DE))
    AP, FA = 2.34, 2 * 2.34 * math.tan(math.pi / 8)
    pans = [mur_vers((XT, 0), 45 * i, AP, FA, 13.0) for i in range(8)]
    for i, m in enumerate(pans):
        for y0, y1, ton in ((5.0, 7.2, BL), (7.2, 8.6, TQ), (8.6, 13.0, BL)):
            crepir(b, m, ton, 'crepi', y0, y1, rng, 0.010, 0.34, 0.08)
        for yy in (7.2, 8.6):
            moulure(b, m, yy - 0.06, 0.12, 0.07, rng, 'tore', 'taille', GR * 1.15)
        k = int((13.0 - 5.0) / 0.36)
        for j in range(k):                                                                                         # les pierres des huit angles
            c, l = m.at(0, 5.0 + (j + 0.5) * 0.36, 0.0), (0.30, 0.18)[j % 2]
            block(b, 'taille', c + unit(m.n + pans[i - 1].n) * 0.0, (0.30, 0.345, 0.30), tints(rng, GR * 1.1, 0.06), turn(45 * i - 22.5), 0.02, 0.004, rng, 0.2)
            del l
        if i % 2:
            hublot(b, v, m, FA / 2, 9.9, 0.34, rng, ('blanc', TQ), 0.03, 3)
        elif i != 2:
            hublot(b, v, m, FA / 2, 6.35, 0.34, rng, ('blanc', TQ), 0.03, 3)
    # les quatre cadrans : des roues de gouvernail
    rc, yh = 1.18, 11.45
    for i in (0, 2, 4, 6):
        m = pans[i]
        s = FA / 2
        tournage(b, 'bois', [(rc * 1.22, 0.0), (rc * 1.24, 0.06), (rc * 1.24, 0.30), (rc * 1.16, 0.36), (0.0, 0.36)], m.at(s, yh, -0.06), m.n, 32, TQ * 0.86)
        cadran(v, m, s, yh, rc, rng, 3, (10, 9), 0.33)
        eclaire(v, m, s, yh, 'd8f4ee', 1.4 if i == 2 else 0)
        for j in range(8):                                                                                         # les poignées de la roue
            a = (j + 0.5) * math.pi / 4
            d = m.d * math.sin(a) + UP * math.cos(a)
            tournage(b, 'chene', [(0.045, 0.0), (0.040, 0.10), (0.026, 0.14), (0.038, 0.24), (0.046, 0.34), (0.036, 0.43), (0.0, 0.46)], m.at(s, yh, 0.28) + d * rc * 1.20, d, 9, MIEL, rng)
        # au-dessus du cadran, la lune grandit puis décroît
        for j in range(5):
            a = (j - 2) * 0.40
            p = m.at(s + math.sin(a) * rc * 0.52, yh + math.cos(a) * rc * 0.52, 0.375)
            tournage(b, 'laiton', [(0.0, 0.010), (0.070, 0.008), (0.078, 0.0)], p, m.n, 14, BRONZE)
            if j != 2:
                q = m.d * (0.030 if j < 2 else -0.030) * (1.7 if j in (1, 3) else 0.6)
                tournage(b, 'lisse', [(0.0, 0.014), (0.062, 0.012), (0.064, 0.0)], p + q, m.n, 14, (0.10, 0.20, 0.26))
    # l'échelle des marées, et la baleine qui monte et descend
    m = pans[2]
    s = FA / 2
    planche(b, 'blanc', m.at(s, 5.55, 0.06), m.at(s, 9.95, 0.06), 0.50, 0.07, m.n, BL, 0.012, rng)
    for j in range(17):
        yy = 5.75 + j * 0.25
        l = (0.38, 0.20, 0.28, 0.20)[j % 4]
        planche(b, 'blanc', m.at(s - 0.21, yy, 0.105), m.at(s - 0.21 + l, yy, 0.105), 0.085, 0.012, m.n, (0.22, 0.42, 0.46) if j % 4 else (0.66, 0.19, 0.15), 0.003, rng)
    silhouette(b, 'bois', 'baleine', m.at(s + 0.02, 7.50, 0.20), m.d, UP, 1.85, 0.12, (0.82, 0.50, 0.43))
    boule(b, 'blanc', m.at(s + 0.02 + 0.71, 7.50 + 0.30, 0.27), 0.036, (0.08, 0.10, 0.12), 8, 5)
    chaine(b, m.at(s, 7.85, 0.20), m.at(s, yh - rc * 1.18, 0.20), 0.0, 0.075, 0.010)
    chaine(b, m.at(s, 7.50, 0.20), m.at(s, 5.75, 0.20), 0.0, 0.075, 0.010)
    tournage(b, 'forge', [(0.0, -0.20), (0.08, -0.18), (0.10, 0.0), (0.05, 0.14), (0.0, 0.15)], m.at(s, 5.55, 0.20), UP, 10, FER)

    # --- la galerie, la grande cloche, le toit en bulbe
    yg = 13.0
    for q, h_, ton in ((AP + 0.16, 0.16, GR * 1.1), (AP + 0.32, 0.16, GR * 1.1), (AP + 0.52, 0.18, GR * 1.18)):
        for i in range(8):
            mm = mur_vers((XT, 0), 45 * i, q, 2 * q * math.tan(math.pi / 8), 0.2, base=yg)
            block(b, 'taille', mm.at(mm.long / 2, h_ / 2, -0.30), np.array((mm.long, h_, 0.60)), tints(rng, ton, 0.04), turn(45 * i), 0.02, 0.003, rng, 0.2)
        yg += h_
    q = AP + 0.36
    pts = [np.array((XT, yg, 0)) + turn(45 * i + 22.5) @ np.array((0, 0, q / math.cos(math.pi / 8))) for i in range(9)]
    b.add('bois', np.array([(XT, yg + 0.01, 0)] + [p + UP * 0.01 for p in pts]), [(0, i, i + 1) for i in range(1, 9)], np.array([(XT, 0)] + [(p[0], p[2]) for p in pts]) / np.asarray(TILE['bois']), DE, np.broadcast_to(UP, (10, 3)))
    for i in range(8):
        tournage(b, 'bois', [(0.075, 0.0), (0.080, 0.10), (0.050, 0.16), (0.050, 0.72), (0.080, 0.80), (0.085, 0.90), (0.0, 0.98)], pts[i], UP, 10, DE, rng)
        for h_ in (0.42, 0.78):
            a, z = pts[i] + UP * h_, pts[i + 1] + UP * h_
            u = np.linspace(0, 1, 9)
            cord(b, a + (z - a) * u[:, None] - UP * (0.09 * 4 * u * (1 - u))[:, None], 0.022, 6, 0.95)
    yb = yg + 2.55
    for i in range(8):                                                                                             # huit côtes de baleine portent le toit
        o = turn(45 * i + 22.5) @ np.array((0, 0, 1.0))
        u = np.linspace(0, 1, 13)
        P = np.array((XT, yg, 0)) + o * (1.62 + 0.42 * np.sin(np.pi * u ** 0.8) - 0.10 * u)[:, None] + UP * (u * 2.62)[:, None]
        tube(b, 'os', P, np.interp(u, (0, 0.12, 0.6, 1), (0.13, 0.115, 0.095, 0.085)), 9, 0, 0.75, np.cross(UP, o), tints(rng, IVOIRE, 0.03), rng)
    prisme(b, 'bois', np.stack([np.array((XT, yb + 0.02, 0)) + turn(a) @ np.array((0, 0, 1.62)) for a in np.linspace(0, 360, 33)]), pan(0.24, 0.22, 0.03), UP, DE)
    o = Bag()
    cloche(o, 0.0, 1.40, 0.88, 'laiton', (0.62, 0.76, 0.78), (3, 'baleines', (0.62, 0.72, 0.72)), ('bois', DE, 3.0), cotes=30)
    b.merge(o, (XT, yb - 0.12, 0), 0)
    toit_rond(t, (XT, 0), [(2.52, yb), (2.30, yb + 0.30), (2.05, yb + 0.72), (2.12, yb + 1.30), (2.22, yb + 1.90), (2.00, yb + 2.60), (1.40, yb + 3.25), (0.72, yb + 3.80), (0.40, yb + 4.40), (0.22, yb + 5.20), (0.08, yb + 6.10)], rng, 'tuile', TU['tint'], 0.19, 0.19, 0.016,
              forme='ecaille')
    a = np.linspace(0, 2 * np.pi, 41)
    G = np.stack([np.stack([XT + np.sin(a) * q_, np.full(41, yb + h_), np.cos(a) * q_], 1) for q_, h_ in ((2.50, 0.0), (1.55, 0.10))], 1)
    grid(t, 'bois', G, G[..., (0, 2)] / 0.6, np.broadcast_to(DE * 0.62, G.shape), np.broadcast_to(-UP, G.shape), False)
    grid(t, 'bois', G, G[..., (0, 2)] / 0.6, np.broadcast_to(DE * 0.62, G.shape), np.broadcast_to(-UP, G.shape), True)
    ytop = yb + 6.1
    tournage(t, 'laiton', [(0.07, -0.3), (0.12, 0.0), (0.05, 0.06), (0.17, 0.20), (0.17, 0.30), (0.05, 0.44), (0.035, 1.05), (0.0, 1.06)], (XT, ytop, 0), UP, 14, BRONZE)
    t.merge(nef(rng, 2.3, ('laiton', [np.asarray(BRONZE)] * 5), ('laiton', np.asarray(BRONZE) * 1.05), ('laiton', BRONZE)), (XT, ytop + 0.90, 0), 120)
    # les pavillons de signaux : du toit aux vergues de la galerie, puis au pignon de la salle
    for a, k in ((90 - 52, 1), (90 + 52, 1), (-90, 0)):
        o = turn(a) @ np.array((0, 0, 1.0))
        if k:
            p, z = np.array((XT, yg + 0.75, 0)) + o * 2.5, np.array((XT, yg + 1.0, 0)) + o * 4.6
            tube(b, 'bois', [p - o * 0.4, z], (0.055, 0.032), 8, tint=DE)
            pavois(b, np.array((XT, yb + 4.6, 0)) + o * 0.34, z, rng, 7, 0.55, 0.56)
            pavois(b, z, np.array((XT, 5.6, 0)) + o * 3.0, rng, 9, 0.35, 0.56)
        else:
            pavois(b, np.array((XT, yb + 4.6, 0)) + o * 0.34, np.array((XS - W / 2 - 0.3, y + 0.25, 0)), rng, 13, 1.1, 0.60)
    # la porte et ses accessoires
    m = pied_.droite
    voussoirs(b, m, R, 0, 1.9, 2.9, 0.95, 0.34, 0.12, rng, 'taille', GR * 1.12, 13, cle=BL)
    for sg in (-1, 1):
        q = m.at(R + sg * 1.62, 2.75, 0.02)
        tube(b, 'forge', [q, q + X * 0.35 + UP * 0.22, q + X * 0.62 + UP * 0.12], 0.022, 6, 9, tint=FER)
        b.merge(lanterne(3, 1.2, rng), q + X * 0.62 + UP * 0.08)
    signe(b, 3, 'baleine', m.at(R, 4.02, 0.07), m.n, 0.80, UP, (0.24, 0.44, 0.48))
    m = salle.avant
    for i, (s, yy, ton) in enumerate(((2.05, 1.70, (0.70, 0.22, 0.17)), (2.30, 1.45, BL))):
        q = m.at(s, yy, 0.20)
        tournage(b, 'blanc', [(0.0, -0.22), (0.07, -0.20), (0.13, -0.05), (0.13, 0.08), (0.05, 0.22), (0.0, 0.23)], q, UP, 12, ton, rng)
        cord(b, [q + UP * 0.22, m.at(s - 0.05, 2.9, 0.06)], 0.010, 5, 0.9)
    vers_x(b, marches(Bag(), 0.0, 2, 2.9, rng, 'taille', GR * 1.1, 0.03 if e.jeu else 0.12, 0.40), (XT + R + 0.16, 0, 0))
    sol(b, rng, 100, (0.96, 0.98, 0.86))
    tourner(e, murs=b, vitres=v, toit=t)


CHOIX = {'numero': 141, 'element': "Le beffroi", 'boite': (D + 2.0, 25.0, 11.6), 'choix': {
    1: {'titre': "Le beffroi de l'horloge noire", 'texte': "pierre sombre, cadran d'argent sous quatre pignons, échauguettes d'ardoise, corbeaux", 'fait': horloge_noire},
    2: {'titre': "Le beffroi des guildes", 'texte': "horloge d'émail et d'or, carillon à jour, deux sonneurs au marteau, tuiles rouges", 'fait': guildes},
    3: {'titre': "Le beffroi des marées", 'texte': "cadrans en roue de barre, échelle des marées à la baleine, bulbe turquoise, pavillons", 'fait': marees}}}


def rang(scene=2, haut=11.4, demi=12.6, cadran_=11.5, cime=(16.0, 3.7), porche=3.2, **k):
    vue = {'scene': scene, 'look': [0.0, haut, 0.0], 'lentille': 30, **k}
    gens = [['burgher', 1.1, 7.9, 150, 6, ''], ['merchant', -0.9, 8.6, 70, 8, '']]
    return [(1100, [{**vue, 'cap': 30, 'plongee': 2, 'half': demi, 'large': 0.84, 'gens': gens}, {**vue, 'cap': -138, 'plongee': 8, 'half': demi, 'large': 0.74},
                    {**vue, 'nuit': 1, 'cap': 24, 'plongee': 1, 'half': demi, 'large': 0.74, 'gens': gens}]),
            (700, [{**vue, 'look': [0.0, 2.8, 4.6], 'half': porche, 'cap': 16, 'plongee': 2, 'large': 0.92, 'gens': gens[:1]}, {**vue, 'look': [0.0, cadran_, XT + 1.4], 'half': 2.5, 'cap': 24, 'plongee': -8, 'large': 0.96},
                   {**vue, 'look': [0.0, cime[0], XT], 'half': cime[1], 'cap': 32, 'plongee': -4, 'large': 0.94}])]


VUES = {'groupe_haut': 620, 'jeu': {'decor': 'beffroi', 'cap': 30, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang(haut=12.2, demi=13.2)}
CHOIX['choix'][2]['vues'] = {'rangs': rang(haut=12.4, demi=13.4, cadran_=11.7, cime=(16.3, 3.6))}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, haut=12.4, demi=13.6, cadran_=9.9, cime=(18.2, 5.6))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
