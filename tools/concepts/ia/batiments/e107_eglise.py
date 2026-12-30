"""107. L'église (« church ») : 8 x 12 m, nef de 6 m, clocher de 4 m de côté au-dessus de la porte, 13 m, flèche jusqu'à 19 m ; porte 2.2 x 3.2.
On n'y entre pas. Dessinée le long de x, la façade vers +x, puis tournée d'un quart de tour : elle regarde +z, comme dans le jeu.
Aucun signe d'une vraie religion : l'emblème est la lumière blanche des âmes, celle du rituel qui ramène un joueur sur le parvis.
python e107_eglise.py <dossier> [choix] [brouillon]"""
import sys

from sacre import *  # noqa: F401,F403
from e90_puits import bordage_retourne
from e103_manoir import ancre_marine

L, D, H = 12.0, 8.0, 6.0
XT = 4.24                                                                                                          # l'axe du clocher


def tourner(e, **sacs):
    """Pose les sacs dessinés vers +x : la façade regarde +z."""
    for nom, o in sacs.items():
        e.partie(nom).merge(o, (0, 0, 0), -90)


def vers_x(b, o, at, cap=0.0):
    """Un morceau dessiné vers +z, posé tourné vers +x (cap : de combien il tourne encore)."""
    return b.merge(o, at, 90 + cap)


def pied(b, rng, n=110, tint=(0.86, 0.94, 0.82), sauf=()):
    c = Corps(L + 0.2, D + 0.2, 1.0, 0)
    return herbes_au_pied(b, c, rng, n, (0, 6, 4, 3), (0.24, 0.52), tint, [(L / 2 + 0.6, 0, 1.7), *sauf])


# --- 1. L'église de bois debout ---------------------------------------------------------------------------------------------------

def bois_debout(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    F = np.asarray(FUME)
    MUR, POT = F * (1.06, 1.04, 1.04), F * (1.42, 1.34, 1.26)
    cv = dict(mat='chene', tint=F * (1.10, 1.14, 1.20), rang=0.24, large=0.16, epais=0.020, forme='pointu', mousse=0.24, spread=0.12)
    r = 1.82
    bas, haut_, tour = Corps(L, D, 2.8, 0.0), Corps(9.9, 5.9, 6.3, 1.35), Corps(2 * r, 2 * r, 10.5, 0.0, (XT, 0))
    planches_ = lambda m, y0, y1, n=0.0, lat=True, larg=0.24, ton=MUR: Ch.boarding(b, m.at, m.n, lambda s: float(m.top(s)) - 0.02 if m.pignon and y1 is None else y1, m.long, m.trous, 'chene', ton, larg, 0.05, 0.008, rng, lambda s: y0, 0.0, lat, n, spread=0.13)

    # --- la galerie basse : solin de pierre, planches debout entre des mâts ronds, une rangée d'arcs
    for i, m in enumerate(bas.murs):
        moellons(b, m.decale(0.10), 0, 0.40, rng, (0.58, 0.32), (0.62, 0.64, 0.68), profond=(0.03, 0.12), mousse=0.45)
        planches_(m, 0.36, 2.74)
        for y, q, ep in ((0.46, 0.26, 0.20), (2.66, 0.22, 0.17), (1.46, 0.13, 0.11)):
            poutre(b, 'chene', m.at(0, y, 0.05), m.at(m.long, y, 0.05), q, ep, m.n, tints(rng, POT, 0.05), 0.02, rng)
        frise(b, 1, 'tresse', m.at(0.2, 0.46, 0.156), m.at(m.long - 0.2, 0.46, 0.156), m.n, 0.19, GRAVE[1])
        n = 6 if m.long > 10 else 4
        S = np.linspace(0.0, m.long, n + 1)
        for s in S[1:]:                                                                                            # les mâts
            if i == 1 and abs(s - m.long / 2) < 2.0:
                continue
            tournage(b, 'chene', [(0.21, 0.30), (0.22, 0.44), (0.17, 0.52), (0.155, 1.4), (0.15, 2.42), (0.19, 2.48), (0.19, 2.58), (0.15, 2.62), (0.15, 2.76)], m.at(s, 0, 0.05), UP, 12, tints(rng, POT, 0.06), rng)
        for a, z in zip(S[:-1], S[1:]):                                                                            # les arcs, entre deux mâts
            if i == 1 and abs((a + z) / 2 - m.long / 2) < 1.6:
                continue
            k = int(round((z - a - 0.36) / 0.40))
            w = (z - a - 0.36) / k
            quad(b, 'lisse', m.at(a + 0.16, 1.52, 0.028), m.at(z - 0.16, 1.52, 0.028), m.at(z - 0.16, 2.48, 0.028), m.at(a + 0.16, 2.48, 0.028), (0.045, 0.045, 0.055))
            for j in range(k + 1):
                tournage(b, 'chene', [(0.040, 1.52), (0.044, 1.58), (0.026, 1.62), (0.026, 2.08), (0.044, 2.12), (0.044, 2.17)], m.at(a + 0.18 + j * w, 0, 0.055), UP, 8, POT)
            for j in range(k):
                u = np.linspace(0, np.pi, 9)
                c = a + 0.18 + (j + 0.5) * w
                poutre(b, 'chene', m.at(c - np.cos(u) * w * 0.5, 2.17 + np.sin(u) * w * 0.52, np.full(9, 0.055)), None, 0.055, 0.05, m.n, POT, 0.008, rng)
    jupe(t, (0, 0), (L / 2 + 0.42, D / 2 + 0.42), 2.58, (4.93, 2.93), 4.42, rng, cv, ('chene', POT, 0.06), ('chene', F), (0, 2, 3))
    for sg in (-1, 1):                                                                                             # devant, la jupe s'ouvre pour le porche
        a, z = (sg * (D / 2 + 0.42), sg * 1.62)
        E_, F_ = [np.array((L / 2 + 0.42, 2.58, q)) for q in (a, z)], [np.array((4.93, 4.42, q)) for q in (sg * 2.93, sg * 1.62)]
        if sg < 0:
            E_, F_ = E_[::-1], F_[::-1]
        pan_de_toit(t, F_, E_, rng, cv, ('chene', F))

    # --- la nef haute, ses œils ronds, son grand toit raide
    for i, m in enumerate(haut_.murs):
        planches_(m, 3.9 if not m.pignon else 3.9, None if m.pignon else 6.3)
        for s in (0.0, m.long):
            tournage(b, 'chene', [(0.15, 3.9), (0.14, 6.35)], m.at(s, 0, 0.02), UP, 10, tints(rng, POT, 0.05), rng)
        poutre(b, 'chene', m.at(0, 6.18, 0.05), m.at(m.long, 6.18, 0.05), 0.22, 0.14, m.n, tints(rng, POT, 0.05), 0.02, rng)
        if not m.pignon:
            for s in (1.0, 2.7, 4.4, 6.1) if i == 0 else (9.9 - 1.0, 9.9 - 2.7, 9.9 - 4.4, 9.9 - 6.1):
                hublot(b, v, m, s, 5.38, 0.27, rng, ('chene', POT), 0.04, 3)
        else:
            hublot(b, v, m, m.long / 2, 7.6, 0.36, rng, ('chene', POT), 0.04, 3)
            frise(b, 1, 'spirales', m.at(0.3, 6.18, 0.125), m.at(m.long - 0.3, 6.18, 0.125), m.n, 0.17, GRAVE[1])
    y = couvrir(t, haut_, rng, 0.52, 0.42, cv['mat'], cv['tint'], 0.26, 0.17, 0.021, 'pointu', 0.22, 0.12, bois=('chene', F), chevrons=0.70, coule=0.0)
    for p, u, o, sz in rives(t, haut_, rng, y, 0.42, 0.52, 0.30, 0.055, 'chene', POT, (1, 'tresse', GRAVE[1]), 0.62, 0.0, cotes=(-1,)):
        sculpture(t, 'dragon', 'chene', p - u * 0.14, unit(u + UP * 0.10), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 1.05, F * 1.18, 2600, sz > 0)
    rives(t, haut_, rng, y, 0.42, 0.52, 0.30, 0.055, 'chene', POT, (1, 'tresse', GRAVE[1]), 0.0, 0.0, cotes=(1,))
    crete(t, -haut_.W / 2 - 0.2, XT - r - 0.1, y + 0.02, 0.0, rng, 0.34, 0.36, sorte='lance')

    # --- le clocher : un étage de planches, une jupe, la chambre des âmes, la flèche
    m = tour.droite
    porte(b, m, r, 1.9, 2.95, rng, ('chene', F * (1.75, 1.40, 1.16)), ('chene', POT), 0.20, 0.95, 0, 'planches', (FER, 'crosses'), 0.24, 0.05, ('chene', F * 0.7), seuil=None)
    abat_sons(b, m, r, 7.75, 1.0, 1.55, 0.5, rng, ('chene', F * 1.05), 0.0, 0.26, ('chene', F * 0.8), 5)
    for m in tour.murs:
        moellons(b, m.decale(0.08), 0, 0.36, rng, (0.58, 0.32), (0.62, 0.64, 0.68), profond=(0.03, 0.12), mousse=0.45)
        planches_(m, 0.32, 10.45, 0.02, True, 0.23, MUR * 1.06)
        tournage(b, 'chene', [(0.20, 0.28), (0.21, 0.42), (0.16, 0.52), (0.15, 5.0), (0.14, 10.5)], m.at(0, 0, 0.04), UP, 12, tints(rng, POT, 0.05), rng)
        for q in (7.10, 10.06):
            poutre(b, 'chene', m.at(0, q, 0.07), m.at(m.long, q, 0.07), 0.26, 0.15, m.n, tints(rng, POT, 0.05), 0.02, rng)
            frise(b, 1, 'spirales' if q < 8 else 'anneaux', m.at(0.18, q, 0.150), m.at(m.long - 0.18, q, 0.150), m.n, 0.19, GRAVE[1])
    m = tour.droite
    for sg in (-1, 1):                                                                                             # deux corbeaux de part et d'autre des ouïes
        poutre(b, 'chene', m.at(r + sg * 0.66, 7.6, 0.08), m.at(r + sg * 0.66, 9.35, 0.08), 0.20, 0.12, m.n, POT, 0.02, rng)
        frise(b, 1, 'runes', m.at(r + sg * 0.66, 7.66, 0.145), m.at(r + sg * 0.66, 9.30, 0.145), m.n, 0.14, GRAVE[1])
    signe(b, 1, 'serpent', m.at(r, 6.35, 0.075), m.n, 0.95, UP, GRAVE[1] if isinstance(GRAVE[1], tuple) else GRAVE[1])
    jupe(t, (XT, 0), (r + 0.46, r + 0.46), 10.20, (1.46, 1.46), 11.45, rng, cv, ('chene', POT, 0.055), ('chene', F))
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        d = unit((sx, 0, sz))
        sculpture(t, 'dragon', 'chene', np.array((XT, 10.24, 0)) + d * (r + 0.42) * math.sqrt(2), unit(d + UP * 0.34), UP, 0.86, F * 1.20, 2400, sx * sz < 0)
    q = 1.36
    cage = Corps(2 * q, 2 * q, 13.25, 0.0, (XT, 0))
    for m in cage.murs:
        planches_(m, 11.1, 11.95, 0.0, False, 0.20)
        poutre(b, 'chene', m.at(-0.08, 11.98, 0.0), m.at(m.long + 0.08, 11.98, 0.0), 0.24, 0.12, UP, POT, 0.02, rng)
        poutre(b, 'chene', m.at(-0.08, 13.16, 0.0), m.at(m.long + 0.08, 13.16, 0.0), 0.22, 0.20, UP, POT, 0.02, rng)
        poutre(b, 'chene', m.at(0, 11.9, 0.0), m.at(0, 13.2, 0.0), 0.22, 0.22, m.n, POT, 0.02, rng)
        for j in (1, 2):
            tournage(b, 'chene', [(0.075, 12.02), (0.08, 12.12), (0.055, 12.18), (0.05, 12.72), (0.08, 12.78), (0.08, 12.86)], m.at(m.long * j / 3, 0, 0), UP, 10, POT)
        for j in range(3):
            u = np.linspace(0, np.pi, 11)
            w = m.long / 3 - 0.05
            poutre(b, 'chene', m.at(m.long * (j + 0.5) / 3 - np.cos(u) * w / 2, 12.80 + np.sin(u) * 0.30, np.zeros(11)), None, 0.09, 0.10, m.n, POT, 0.01, rng)
    quad(b, 'chene', (XT - q, 11.9, q), (XT + q, 11.9, q), (XT + q, 11.9, -q), (XT - q, 11.9, -q), F * 0.8)
    lanterne_des_ames(b, (XT, 11.92, 0), rng, 1.35)
    fleche(t, (XT, 0), 1.98, 13.05, 19.1, rng, 4, 0.0, (0.17, 0.44), 'chene', cv['tint'], 0.25, 0.16, 0.020, 'pointu', 0.16, 0.12, ('chene', POT, 0.055), ('chene', F), 1.30)
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        d = unit((sx, 0, sz))
        sculpture(t, 'dragon', 'chene', np.array((XT, 13.08, 0)) + d * 1.94 * math.sqrt(2), unit(d + UP * 0.40), UP, 0.70, F * 1.20, 2000, sx * sz < 0)
    girouette(t, (XT, 19.0, 0), rng, 'corbeau', 1.35, 35, 1.0)

    # --- le portail : deux larges planches sculptées, un porche à pignon sur ses poteaux
    m = tour.droite
    for sg in (-1, 1):
        planche(b, 'chene', m.at(r + sg * 1.38, 0.34, 0.10), m.at(r + sg * 1.38, 3.35, 0.10), 0.52, 0.09, m.n, F * 1.05, 0.02, rng)
        frise(b, 1, 'tresse', m.at(r + sg * 1.38, 0.42, 0.150), m.at(r + sg * 1.38, 3.28, 0.150), m.n, 0.46, GRAVE[1], renverse=sg > 0)
    o, yr = pignonnet(rng, 1.72, 2.05, 1.28, cv, ('chene', POT), (1, 'tresse', GRAVE[1]), 'dragon', 0.92, 0.52, 0.30, ('chene', MUR), 0.35)
    vers_x(b, o, (XT + r + 0.02, 3.32, 0))
    xp = XT + r + 1.62
    for z in (-1.40, 1.40):
        block(b, 'roc', (xp, 0.12, z), (0.62, 0.34, 0.62), (0.62, 0.64, 0.68), turn(8 * z), 0.06, 0.03, rng, 0.3)
        tournage(b, 'chene', [(0.20, 0.26), (0.21, 0.42), (0.17, 0.50), (0.155, 1.05), (0.19, 1.12), (0.19, 1.24), (0.155, 1.30), (0.145, 2.86), (0.20, 2.94), (0.22, 3.10), (0.22, 3.18)], (xp, 0, z), UP, 14, POT, rng)
        frise_ronde_ = Bag()
        frise_ronde(frise_ronde_, 1, 'spirales', lambda y_: 0.152, 1.50, 1.80, GRAVE[1], 20)
        frise_ronde(frise_ronde_, 1, 'tresse', lambda y_: 0.150, 2.30, 2.60, GRAVE[1], 20)
        b.merge(frise_ronde_, (xp, 0, z))
        poutre(b, 'chene', (XT + r, 3.24, z), (xp + 0.42, 3.24, z), 0.22, 0.22, UP, POT, 0.02, rng, bouts=1)
        for sg in (-1, 1):
            u = np.linspace(0, 1, 7)
            poutre(b, 'chene', np.stack([np.full(7, xp), 2.45 + 0.70 * u ** 0.8, z + sg * (0.10 + 0.56 * u ** 1.6)], 1), None, 0.12, 0.09, X, POT, 0.012, rng)
    poutre(b, 'chene', (xp, 3.24, -1.78), (xp, 3.24, 1.78), 0.24, 0.24, UP, POT, 0.02, rng, bouts=1)
    frise(b, 1, 'runes', np.array((xp + 0.125, 3.24, 1.62)), np.array((xp + 0.125, 3.24, -1.62)), X, 0.18, GRAVE[1])
    b.merge(lanterne(1, 1.35, rng), (xp - 0.35, 4.05, 0))
    cord(b, [(xp - 0.35, 4.02, 0), (xp - 0.35, 5.2, 0)], 0.012, 5, 0.7)
    for i, (x, z, a, q) in enumerate(((XT + r + 0.55, 0.0, 2.7, 0.95), (XT + r + 1.55, 0.0, 2.9, 0.9), (XT + r + 2.5, 0.15, 2.2, 0.8), (XT + r + 3.35, -0.12, 1.8, 0.8))):
        block(b, 'roc', (x, (-0.07 - 0.01 * i) if e.jeu else 0.10 - 0.03 * i, z), (q, 0.24, a), tints(rng, (0.66, 0.68, 0.72), 0.06), turn(rng.uniform(-3, 3)), 0.05, 0.03, rng, 0.35)
    pied(b, rng, 130, sauf=[(xp + 0.8, 0, 1.5)])
    tourner(e, murs=b, vitres=v, toit=t)


# --- 2. L'église du bourg -------------------------------------------------------------------------------------------------------------

VERRES_2 = dict(bord=ROUGES, fond=BLEUS, motif=ORS, halo=GLACES, coeur=((1.0, 0.97, 0.88),))


def bourg(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    CA, FO = np.array((0.83, 0.84, 0.85)), np.array((0.74, 0.74, 0.74))
    TU = dict(mat='tuile', tint=TERRE_CUITE, rang=0.25, large=0.20, epais=0.018, forme='ecaille', mousse=0.0, spread=0.12)
    r = 1.95
    c, tour = Corps(L, D, H, 1.05), Corps(2 * r, 2 * r, 13.1, 0.0, (XT, 0))
    assises = lambda m, y0, y1, **k: appareiller(b, m, y0, y1, rng, 0.33, (0.46, 0.92), 'taille', CA, (0.004, 0.018), 0.014, 0.010, 0.06, **k)

    # --- la nef : grandes verrières entre les contreforts
    A = Ogive(1.22)
    for m, S in ((c.avant, [c.avant.s(x, 0) for x in (-3.0, 0.5)]), (c.arriere, [c.arriere.s(x, 0) for x in (-3.0, 0.5)])):
        for s in S:
            vitrail(b, v, m, s, 1.85, 1.45, 3.45, A, rng, VERRES_2, motif='flamme', pas=0.104, appui=0.06)
            voussoirs(b, m, s, 1.85, 1.45, 3.45, A, 0.20, 0.045, rng, 'taille', CA * 1.03, 12)
    m = c.gauche
    vitrail(b, v, m, m.long / 2, 1.85, 2.10, 4.15, Ogive(1.75), rng, VERRES_2, motif='flamme', pas=0.117, appui=0.06)
    voussoirs(b, m, m.long / 2, 1.85, 2.10, 4.15, Ogive(1.75), 0.24, 0.05, rng, 'taille', CA * 1.03, 14)
    m = c.droite
    for s in (0.98, m.long - 0.98):
        vitrail(b, v, m, s, 1.85, 0.62, 2.55, Ogive(0.62), rng, VERRES_2, motif='losanges', meneau=False, pas=0.13, appui=0.05)
        voussoirs(b, m, s, 1.85, 0.62, 2.55, Ogive(0.62), 0.16, 0.04, rng, 'taille', CA * 1.03, 8)
    for i, m in enumerate(c.murs):
        assises(m, 0.0, 99.0 if m.pignon else H)
        appareiller(b, m.decale(0.09), 0.0, 0.62, rng, 0.31, (0.6, 1.1), 'taille', FO, (0.0, 0.012), 0.02, mousse=0.18)
        moulure(b, m, 0.62, 0.13, 0.10, rng, 'larmier', tint=CA)
        moulure(b, m, 1.52, 0.13, 0.09, rng, 'larmier', tint=CA)
        if not m.pignon:
            modillons(b, m, 5.42, 0.22, 0.20, rng, 0.52, 0.15, tint=CA)
            moulure(b, m, 5.64, 0.28, 0.26, rng, 'corniche', tint=CA * 1.02)
        etages = [(0.0, 2.35, 0.86), (2.35, 4.55, 0.52)]
        for s in ((0.34, 4.70, 8.25, 11.66) if i == 0 else (0.34, 3.75, 7.30, 11.66)) if not m.pignon else (0.34, m.long - 0.34):
            contrefort(b, m, s, 0.60, etages, rng, tint=CA, mousse=0.12)
            if not m.pignon:
                pile_(b, tuple(m.at(s, 0, 0.25)[[0, 2]]), 0.40, 0.40, 4.75, 6.35, rng, tint=CA)
                pinacle(b, m.at(s, 6.35, 0.25), 1.65, 0.19, rng, tint=CA * 1.03, boule_='or')
    rosace(b, v, c.gauche, D / 2, 7.55, 0.62, rng, VERRES_2, 6, 0.012, ('taille', CA))
    y = couvrir(t, c, rng, 0.36, -0.16, 'tuile', TERRE_CUITE, 0.25, 0.20, 0.018, 'ecaille', 0.0, 0.12, coule=0.0, chevrons=0.8)
    faitieres(t, c, rng, y + 0.05, -0.16, 0.15, 0.40, coule=0.0)
    for m, sg in ((c.droite, 1), (c.gauche, -1)):                                                                  # les pignons dépassent le toit, coiffés de dalles
        k = math.hypot(1, c.pente)
        for sz in (-1, 1):
            n = 9
            for i in range(n):
                f0, f1 = i / n * (0.52 if sg > 0 else 1.0), (i + 1) / n * (0.52 if sg > 0 else 1.0)                      # devant, elles butent contre le clocher
                p, q = (np.array((sg * (L / 2 - 0.06), H + 0.16 + (c.faite - H) * f, sz * (D / 2 + 0.12) * (1 - f))) for f in (f0, f1))
                poutre(b, 'taille', p, q - (q - p) * 0.012, 0.46, 0.20, UP, tints(rng, CA * 1.03, 0.04, 0.008), 0.03, rng)
    pinacle(b, (-L / 2 + 0.06, c.faite + 0.16, 0), 1.3, 0.17, rng, tint=CA, boule_='or')

    # --- le clocher carré
    m = tour.droite
    vb = 9.35
    for m in tour.murs:
        for s in (r - 0.62, r + 0.62):
            m.percer(s - 0.40, s + 0.40, vb, vb + 2.75)
    for i, m in enumerate(tour.murs):
        assises(m, 0.0 if i == 1 else 5.4, 12.75)
        chaine_d_angle(b, m.a, m.n, -m.d, 0.0 if i in (1, 2) else 6.2, 12.75, rng, 0.33, (0.30, 0.56), tint=CA * 1.02, sors=0.035)
        for q, h_, p_ in ((5.98, 0.16, 0.13), (8.78, 0.18, 0.15)):
            moulure(b, m, q, h_, p_, rng, 'larmier', tint=CA)
        for s in (r - 0.62, r + 0.62):
            w, h, arc_ = 0.80, 2.75, Ogive(0.74)
            abat_sons(b, m, s, vb, w, h, arc_, rng, ('chene', VIEUX), 0.0, 0.40, ('taille', CA), 0, False)
            grille = arc_plein(w, h, arc_)
            ss = np.linspace(0, w, 11)
            P = np.stack([m.at(s - w / 2 + ss, np.full(11, vb), np.full(11, -0.38)), m.at(s - w / 2 + ss, vb + grille(ss), np.full(11, -0.38))], 1)                      # la lumière blanche, derrière les lames
            grid(v, 'vitrail', P, np.stack([np.stack([ss, 0 * ss], 1), np.stack([ss, -grille(ss)], 1)], 1), np.broadcast_to((0.66, 0.76, 0.86), P.shape), np.broadcast_to(m.n, P.shape), True)
            for j in range(9):
                yy = vb + 0.16 + j * 0.285
                x = 0.0
                while x < w / 2 and float(grille(x)) < yy - vb + 0.06:
                    x += 0.02
                if w - 2 * x > 0.12:
                    planche(b, 'chene', m.at(s - w / 2 + x, yy, -0.16), m.at(s + w / 2 - x, yy, -0.16), 0.20, 0.03, unit(m.n + UP * 0.9), tints(rng, VIEUX, 0.06), 0.006, rng)
            voussoirs(b, m, s, vb, w, h, arc_, 0.18, 0.05, rng, 'taille', CA * 1.03, 10)
        colonne(b, m.at(r, vb, 0.03), 2.05, 0.085, rng, tint=CA * 1.04, chapiteau='feuilles')
        modillons(b, m, 12.42, 0.26, 0.24, rng, 0.46, 0.15, tint=CA)
        moulure(b, m, 12.68, 0.32, 0.30, rng, 'corniche', tint=CA * 1.02)
        for j in range(4):                                                                                         # le parapet : des trèfles entre les pinacles
            s = m.long * (j + 0.5) / 4
            block(b, 'taille', m.at(s, 13.10, 0.10), np.abs(m.d) * (m.long / 4 - 0.02) + np.abs(m.n) * 0.24 + UP * 0.22, tints(rng, CA, 0.04), None, 0.02, 0.003, rng, 0.2)
            anneau(b, 'taille', m.at(s, 13.46, 0.10), m.n, 0.20, 0.05, CA, 18, 6)
            for a in range(3):                                                                                     # trois lobes : rien qui ressemble à une croix
                u = a * 2 * np.pi / 3 + np.pi / 2
                anneau(b, 'taille', m.at(s + 0.082 * math.cos(u), 13.46 + 0.082 * math.sin(u), 0.10), m.n, 0.080, 0.018, CA, 10, 5)
            for sg in (-1, 1):
                block(b, 'taille', m.at(s + sg * m.long / 8, 13.46, 0.10), np.abs(m.d) * 0.10 + np.abs(m.n) * 0.18 + UP * 0.52, tints(rng, CA, 0.04), None, 0.015, 0.003, rng, 0.2)
        poutre(b, 'taille', m.at(0, 13.78, 0.10), m.at(m.long, 13.78, 0.10), 0.32, 0.14, UP, CA * 1.03, 0.025, rng)
        pile_(b, tuple(m.at(0, 0, 0.0)[[0, 2]] + unit(m.n - m.d)[[0, 2]] * 0.10), 0.46, 0.46, 12.95, 14.25, rng, tint=CA)
        pinacle(b, m.at(0, 14.25, 0.0) + unit(m.n - m.d) * 0.10, 1.95, 0.22, rng, tint=CA * 1.03, boule_='or')
    quad(b, 'taille', (XT - r, 13.0, r), (XT + r, 13.0, r), (XT + r, 13.0, -r), (XT - r, 13.0, -r), CA * 0.8)
    # la flèche à huit pans, ses quatre lucarnes, le soleil doré
    ys = 20.0
    fleche(t, (XT, 0), 1.66, 13.05, ys, rng, 8, 0.0, (0.10, 0.20), 'tuile', TERRE_CUITE, 0.25, 0.19, 0.018, 'ecaille', arete=('laiton', VIEIL_OR, 0.034))
    for i in range(4):
        o, _ = pignonnet(rng, 0.36, 0.62, 1.7, {**TU, 'rang': 0.16, 'large': 0.13, 'epais': 0.014}, ('blanc', (0.95, 0.95, 0.92)), None, None, 0.4, 0.0, 0.10, None, 0.25)
        f = Mur((-0.33, -0.72, 0.50), (0.33, -0.72, 0.50), 0.72, 1.7)
        appareiller(o, f, 0, 9, rng, 0.18, (0.2, 0.36), 'taille', CA, (0.0, 0.006), 0.008)
        voussoirs(o, f, 0.33, 0.06, 0.32, 0.86, Ogive(0.30), 0.07, 0.03, rng, 'taille', CA * 1.03, 6)
        quad(o, 'lisse', f.at(0.17, 0.06, 0.014), f.at(0.49, 0.06, 0.014), f.at(0.49, 0.62, 0.014), f.at(0.17, 0.62, 0.014), (0.07, 0.07, 0.09))
        quad(o, 'lisse', f.at(0.17, 0.62, 0.014), f.at(0.49, 0.62, 0.014), f.at(0.35, 0.90, 0.014), f.at(0.31, 0.90, 0.014), (0.07, 0.07, 0.09))
        for sg in (-1, 1):
            quad(o, 'taille', *((sg * 0.33, -0.72, 0.50), (sg * 0.33, -0.72, -0.2), (sg * 0.33, 0.02, -0.2), (sg * 0.33, 0.02, 0.50))[::sg], CA * 0.9)
        t.merge(o, np.array((XT, 14.72, 0)) + turn(90 * i) @ np.array((0, 0, 1.02)), 90 * i)
    tournage(t, 'laiton', [(0.10, -0.30), (0.12, -0.05), (0.05, 0.02), (0.04, 0.30), (0.13, 0.38), (0.15, 0.48), (0.12, 0.58), (0.04, 0.64), (0.03, 0.95)], (XT, ys, 0), UP, 14, OR)
    soleil(t, (XT, ys + 1.30, 0), X, 0.40)

    # --- le portail : un avant-corps à gâble, trois voussures en retrait
    xp = XT + r
    f = Mur((xp + 0.62, 0, 2.02), (xp + 0.62, 0, -2.02), 3.35, 1.28)
    s = 2.02
    orders = ((2.94, 3.72, 1.86, 0.62), (2.48, 3.46, 1.62, 0.40), (2.02, 3.20, 1.38, 0.18))
    w0, h0, a0, _ = orders[0]
    f.percer(s - w0 / 2, s + w0 / 2, 0, h0)
    appareiller(b, f, 0, 9, rng, 0.31, (0.40, 0.80), 'taille', CA, (0.004, 0.016), 0.014)
    tympan(b, f, s - w0 / 2, w0, 0, arc_plein(w0, h0, Ogive(a0)), h0, 'taille', CA, 0.0, rng)
    embrasure(b, f, s - w0 / 2, s + w0 / 2, 0, h0, 0.62, 'taille', CA * 0.9, arc_plein(w0, h0, Ogive(a0)), seuil=False)
    for i, (w, h, a_, q) in enumerate(orders):
        voussoirs(b, f, s, 0, w, h, Ogive(a_), 0.23, 0.05, rng, 'taille', (CA * 1.04, FO, CA * 1.04)[i], (16, 14, 12)[i], nu=q - 0.62)
        if i:
            for sg in (-1, 1):
                colonne(b, f.at(s + sg * (w / 2 + 0.14), 0, q - 0.62 + 0.14), h - a_ + 0.02, 0.085, rng, tint=(FO, CA)[i % 2] * 1.05, socle=0.30, chapiteau='feuilles')
    porte(b, f, s, 2.02, 3.20, rng, ('chene', (0.72, 0.30, 0.24)), ('chene', VIEUX), 0.1, Ogive(1.38), 0, 'planches', (FER, 'crosses'), 0.14, 0.0, ('taille', CA * 0.85), percer=False, encadre=False, deux=True, seuil=None, n=-0.44)
    for i, (z, sg) in enumerate(((2.02, 1), (-2.02, -1))):
        q = Mur((xp - 0.02, 0, z), (xp + 0.62, 0, z), 3.4) if sg > 0 else Mur((xp + 0.62, 0, z), (xp - 0.02, 0, z), 3.4)
        appareiller(b, q, 0, 3.4, rng, 0.31, (0.34, 0.7), 'taille', CA)
        pile_(b, (xp + 0.40, z + sg * 0.10), 0.50, 0.50, 0.0, 3.95, rng, tint=CA)
        pinacle(b, (xp + 0.40, 3.95, z + sg * 0.10), 1.75, 0.23, rng, tint=CA * 1.03, boule_='or')
        u0, u1 = np.array((xp + 0.34, 3.42, z + sg * 0.06)), np.array((xp + 0.34, 3.42 + 1.28 * 2.08, 0))
        for j in range(6):
            p, q = u0 + (u1 - u0) * j / 6, u0 + (u1 - u0) * (j + 0.985) / 6
            poutre(b, 'taille', p, q, 0.74, 0.17, UP, tints(rng, CA * 1.03, 0.04), 0.03, rng)
            if j:                                                                                                  # les crochets de feuilles du gâble
                d = unit(np.cross(X, u1 - u0)) * (-sg)
                q = p + X * 0.22 + (d if d[1] > 0 else -d) * 0.10
                boule(b, 'taille', q + UP * 0.06, 0.085, CA * 1.04, 8, 5, 0.8)
                boule(b, 'taille', q + UP * 0.14 + unit(u1 - u0) * 0.05, 0.060, CA * 1.04, 8, 5, 0.8)
    signe(b, 2, 'soleil', f.at(s, 4.62, 0.030), f.n, 0.80, UP, DORE)
    pinacle(b, (xp + 0.42, 3.42 + 1.28 * 2.08, 0), 1.25, 0.16, rng, tint=CA, boule_='or')
    marches(b2 := Bag(), 0.0, 3, 3.4, rng, 'taille', FO, 0.02 if e.jeu else 0.11, 0.36)
    vers_x(b, b2, (xp + 0.60, 0, 0))
    rosace(b, v, tour.droite, r, 7.42, 0.84, rng, VERRES_2, 8, 0.015, ('taille', CA * 1.02))
    for sg in (-1, 1):                                                                                             # deux lanternes du bourg de part et d'autre du portail
        q = np.array((xp + 0.72, 2.55, sg * 2.12))
        tube(b, 'forge', [q - X * 0.1, q + X * 0.28 + UP * 0.18, q + X * 0.46 + UP * 0.10], 0.018, 6, 9, tint=FER)
        b.merge(lanterne(2, 1.0, rng), q + X * 0.46 + UP * 0.08)
    dalles(b, [(x, z, 0.0 + w, d) for x, z, w, d in ((xp + 2.35, 0.0, 1.0, 2.6), (xp + 3.3, 0.2, 0.9, 2.2), (xp + 4.2, -0.1, 0.9, 1.8))], rng, (0.86, 0.83, 0.76), 'taille')
    pied(b, rng, 90, sauf=[(xp + 1.4, 0, 2.2)])
    tourner(e, murs=b, vitres=v, toit=t)


# --- 3. Le phare des âmes -------------------------------------------------------------------------------------------------------------

VERRES_3 = dict(bord=((0.72, 0.86, 0.86), (0.60, 0.78, 0.78)), fond=MERS, motif=((0.24, 0.48, 0.62), (0.18, 0.38, 0.54)), halo=((0.52, 0.76, 0.70), (0.66, 0.84, 0.74)), coeur=((1.0, 0.92, 0.72),))


def phare(e):
    b, v, t, rng = Bag(), Bag(), Bag(), e.rng
    BL, TQ, DE = np.array((0.95, 0.95, 0.93)), np.array((0.56, 0.66, 0.68)), np.asarray(DERIVE)
    XF = 4.75                                                                                                      # la façade, en retrait du phare
    c = Corps(L / 2 + XF, D, 3.5, 0.0, ((XF - L / 2) / 2, 0))
    r, fr, yg = 2.06, 0.026, 13.0

    # --- les murs bas, blanchis, et leurs roses de verre de mer
    def coque(q, f):
        """La coque retournée : q de la proue (derrière) à la façade, f du plat-bord (en bas) à la quille (en haut)."""
        q, f = np.broadcast_arrays(np.asarray(q, float), np.asarray(f, float))
        x = -7.35 + (XF + 7.35 + 0.16) * q
        lar = 4.50 * np.minimum(1.0, np.sin(np.clip(q / 0.62, 0, 1) * np.pi / 2) ** 0.72) * (1 - 0.05 * np.clip((q - 0.62) / 0.38, 0, 1) ** 2)
        a = f * np.pi / 2
        y0 = 3.30 + 0.75 * np.clip(1 - q / 0.55, 0, 1) ** 2
        y1 = 8.85 + 0.55 * np.clip(1 - q / 0.40, 0, 1) ** 2
        x = x - 0.75 * np.clip(1 - q / 0.25, 0, 1) ** 1.5 * (1 - f) * 0.0
        return np.stack([x, y0 + (y1 - y0) * np.sin(a) ** 0.94, lar * np.cos(a) ** 0.80], -1)
    profil = coque(np.full(60, 0.985), np.linspace(0, 1, 60))
    haut_a = lambda z: np.interp(np.abs(z), profil[::-1, 2], profil[::-1, 1]) - 0.10
    for i, m in enumerate(c.murs):
        moellons(b, m, 0, 3.55, rng, (0.52, 0.32), BL, profond=(0.02, 0.07), chaux=0.86, joint=(0.90, 0.90, 0.88))
        if i == 1:                                                                                                 # au-dessus, le tableau de poupe : des planches peintes, sous la coque
            k, y0, y1 = 19, 3.46, 8.80
            for j in range(k):
                q0, q1 = y0 + (y1 - y0) * j / k, y0 + (y1 - y0) * (j + 1) / k
                z = float(np.interp((q0 + q1) / 2, profil[:, 1], profil[:, 2])) - 0.06
                if z < 0.3:
                    break
                ton = BL * 0.95 if j in (0, 7, 8) else TQ * (1.0 if j < 7 else 0.86)
                for z0, z1 in ((-z, -1.2 + rng.uniform(-0.3, 0.3)), (1.2 + rng.uniform(-0.3, 0.3), z)) if z > 1.8 else ((-z, z),):
                    planche(t, 'bois', m.at(D / 2 + z0, (q0 + q1) / 2, 0.03), m.at(D / 2 + z1, (q0 + q1) / 2, 0.03), (q1 - q0) * 1.12, 0.045, unit(m.n - UP * 0.10), tints(rng, ton, 0.07), 0.008, rng)
            for sg in (-1, 1):
                P = profil[:58] * (0, 1, sg) + (XF + 0.16, 0.02, 0)
                poutre(t, 'bois', P[::3], None, 0.20, 0.17, UP, BL * 0.92, 0.02, rng)
        moellons(b, m.decale(0.10), 0, 0.46, rng, (0.62, 0.36), (0.68, 0.72, 0.74), profond=(0.03, 0.14), mousse=0.45)
        if i in (0, 2):
            for x in (-3.0, 0.5):
                rosace(b, v, m, m.s(x, 0), 1.98, 0.66, rng, VERRES_3, 8, 0.05, ('taille', BL), 0.08)
        poutre(b, 'bois', m.at(-0.12, 3.48, 0.04), m.at(m.long + 0.12, 3.48, 0.04), 0.26, 0.22, UP, DE, 0.03, rng)
    m = c.gauche
    rosace(b, v, m, D / 2, 2.05, 0.72, rng, VERRES_3, 8, 0.05, ('taille', BL), 0.08)
    for sg in (-1, 1):
        hublot(b, v, c.droite, D / 2 + sg * 3.06, 4.62, 0.40, rng, ('laiton', BRONZE), 0.10, 3)
        hublot(b, v, c.droite, D / 2 + sg * 3.06, 2.05, 0.30, rng, ('laiton', BRONZE), 0.07, 3)

    # --- la coque : clins peints aux plats-bords, goudronnés vers la quille
    n = 17
    tons = [BL * 0.96] + [TQ * 1.02] * 4 + [BL * 0.92] + [np.array((0.44, 0.46, 0.48)) * k for k in np.linspace(1.12, 0.92, n - 6)]
    bordage_retourne(t, coque, n, tons, rng)
    for sg in (-1, 1):
        q = np.linspace(0.0, 1.0, 26)
        for f, w, h, ton in ((0.0, 0.16, 0.20, DE * 0.92), (0.33, 0.10, 0.10, BL * 0.9)):
            P = coque(q, np.full(26, f)) * (1, 1, sg)
            P[:, 2] += sg * 0.04
            poutre(t, 'bois', P, None, w, h, UP, ton, 0.02, rng)
    q = np.linspace(0, 1, 26)
    K = coque(q, np.ones(26)) + UP * 0.10
    poutre(t, 'chene', K, None, 0.24, 0.32, UP, VIEUX, 0.03, rng)
    etrave = np.array([(-7.35, 9.35, 0), (-7.72, 8.6, 0), (-7.80, 7.2, 0), (-7.72, 5.6, 0), (-7.60, 4.2, 0), (-7.72, 3.55, 0)])
    poutre(t, 'chene', Ch.spline(etrave, 22), None, 0.34, 0.26, Z, VIEUX, 0.03, rng)
    P_ = Ch.spline(etrave, 22)
    for sg in (-1, 1):                                                                                             # la joue de la coque contre l'étrave
        G = np.stack([np.stack([coque(0.012, f) * (1, 1, sg) for f in np.linspace(0, 1, 12)]), np.stack([np.array((-7.62, coque(0.0, f)[1], 0)) for f in np.linspace(0, 1, 12)])], 1)
        grid(t, 'bois', G, np.stack([G[..., 1], G[..., 0]], -1), np.broadcast_to((0.46, 0.48, 0.50), G.shape), np.broadcast_to(unit((-0.7, 0, sg * 0.7)), G.shape), sg > 0)
    del P_
    for x in (-5.2, -2.2, 0.6):                                                                                    # les câbles qui tiennent la coque
        f = np.linspace(-1, 1, 31)
        q = (x + 7.35) / 13.55
        P = np.stack([coque(q, 1 - abs(k)) * (1, 1, np.sign(k) if k else 1) for k in f])
        P = P + np.stack([0 * f, 0.10 * (1 - np.abs(f)) + 0.04, np.sign(f) * 0.07 * np.abs(f) ** 0.4], 1)
        cord(t, P, 0.026, 6, 0.85)
        for k in (0, -1):
            tournage(t, 'roc', [(0.0, -0.30), (0.13, -0.27), (0.19, -0.10), (0.17, 0.10), (0.07, 0.20), (0.0, 0.21)], P[k] - UP * 0.62, UP, 9, (0.72, 0.75, 0.78), rng)
            cord(t, [P[k], P[k] - UP * 0.45], 0.022, 5, 0.85)

    # --- le phare
    T = MurRond((4.10, 0), r, yg, fruit=fr)
    bandes = ((0.0, 5.0, BL), (5.0, 6.5, TQ), (6.5, 9.0, BL), (9.0, 10.5, TQ), (10.5, yg, BL))
    for y0, y1, ton in bandes:
        crepir(b, T, ton, 'crepi', y0, y1, rng, 0.022, 0.30, 0.45 if y0 == 0 else 0.12)
    moellons(b, MurRond((4.10, 0), r + 0.10, 0.5, fruit=0.1), 0, 0.5, rng, (0.62, 0.36), (0.68, 0.72, 0.74), profond=(0.03, 0.14), mousse=0.45)
    for a, y in ((62, 7.7), (-62, 9.75), (118, 11.0), (180, 11.6), (0 + 90, 10.95)):
        q = T.plat(a, 1.2, 0.03, y)
        hublot(b, v, q, 0.6, 0.0, 0.30, rng, ('laiton', BRONZE), 0.02, 3)
    rg = r - fr * yg
    culot(b, (4.10, 0), 2.36, yg - 0.95, yg, rng, 'taille', BL, 4, rg, 40)
    a = np.linspace(0, 2 * np.pi, 33)
    pts = np.stack([4.10 + np.sin(a) * 2.24, np.full(33, yg), np.cos(a) * 2.24], 1)
    b.add('taille', np.vstack([[(4.10, yg + 0.005, 0)], pts + UP * 0.005 + (pts - (4.10, yg, 0)) * 0.05]), [(0, i, i + 1) for i in range(1, 33)], np.vstack([[(0, 0)], pts[:, (0, 2)]]), BL * 0.85, np.broadcast_to(UP, (34, 3)))
    balustrade(b, pts[::2], 0.92, rng, 'forge', (0.40, 0.46, 0.48), 'fer', 0.16)
    # la lanterne : un soubassement, des montants de bronze, un treillis en losange, la grande flamme blanche
    rl = 1.16
    crepir(b, MurRond((4.10, 0), rl, 0.62, base=yg), TQ * 1.05, 'crepi', 0, 0.62, rng, 0.0, 0.3, 0.1)
    R = lambda a_, q, y: np.array((4.10 + math.sin(a_) * q, y, math.cos(a_) * q))
    for q, h_, w in ((rl, yg + 0.66, 0.13), (rl, yg + 2.28, 0.14)):
        prisme(b, 'laiton', np.stack([R(x, q, h_) for x in np.linspace(0, 2 * np.pi, 41)]), pan(w, w, 0.02), UP, BRONZE)
    k = 10
    for i in range(k):
        a0, a1 = i * 2 * np.pi / k, (i + 1) * 2 * np.pi / k
        tube(b, 'laiton', [R(a0, rl, yg + 0.62), R(a0, rl, yg + 2.32)], 0.035, 7, tint=BRONZE)
        for s0, s1 in (((0, 0.70), (1, 2.24)), ((1, 0.70), (0, 2.24)), ((0, 1.47), (0.5, 2.24)), ((0.5, 2.24), (1, 1.47)), ((0, 1.47), (0.5, 0.70)), ((0.5, 0.70), (1, 1.47))):
            tube(b, 'laiton', [R(a0 + (a1 - a0) * s0[0], rl * 0.985, yg + s0[1]), R(a0 + (a1 - a0) * s1[0], rl * 0.985, yg + s1[1])], 0.013, 5, tint=BRONZE)
    lentille = [(0.26, 0.74), (0.44, 0.84), (0.56, 1.06), (0.61, 1.38), (0.56, 1.70), (0.44, 1.92), (0.26, 2.02)]                       # la lentille : des anneaux de verre blanc
    tournage(b, 'lueur', lentille, (4.10, yg, 0), UP, 18, (0.60, 0.70, 0.78))
    for q, h_ in lentille:
        anneau(b, 'laiton', (4.10, yg + h_, 0), UP, q + 0.012, 0.016, BRONZE, 24, 5)
    tournage(b, 'laiton', [(0.40, 0.55), (0.30, 0.66), (0.28, 0.75)], (4.10, yg, 0), UP, 14, BRONZE)
    b.lights.append([4.10, yg + 1.4, 0.0, 'dcecff', 20.0, 3.4, 0.4])
    b.halos.append([4.10, yg + 1.4, 0.0, 'cfe4ff', 6.0])
    tq = np.array((0.52, 0.64, 0.66))
    toit_rond(t, (4.10, 0), [(1.62, yg + 2.26), (1.42, yg + 2.62), (1.02, yg + 3.30), (0.50, yg + 3.82), (0.20, yg + 4.25), (0.07, yg + 4.75)], rng, 'tuile', tq, 0.17, 0.17, 0.014, forme='ecaille', mur=1.10, dessous=('bois', DE))
    boule(t, 'laiton', (4.10, yg + 4.86, 0), 0.17, BRONZE, 14, 8)
    girouette(t, (4.10, yg + 4.95, 0), rng, 'poisson', 1.55, 32, 0.9)

    # --- la cloche, sur sa mâchoire de baleine
    d = np.array((math.sin(math.radians(90 + 52)), 0, math.cos(math.radians(90 + 52))))
    d = np.array((0.55, 0, 0.835))
    p0 = np.array((4.10, 0, 0)) + d * (r - fr * 7.6)
    u = np.linspace(0, 1, 13)
    P = p0 + d * (1.30 * np.sin(u * np.pi / 2))[:, None] + UP * (6.9 + 1.75 * u ** 0.8 - 0.35 * u ** 5)[:, None]
    tube(b, 'os', P, np.interp(u, (0, 0.2, 0.8, 1), (0.16, 0.13, 0.10, 0.06)), 10, 0, 0.75, np.cross(UP, d), IVOIRE, rng)
    o = Bag()
    cloche(o, 0.0, 0.62, 0.40, 'laiton', (0.60, 0.74, 0.76), (3, 'cordage', (0.62, 0.72, 0.72)), ('bois', DE, 0.50), ('forge', FER))
    q = P[-2] - UP * 0.42
    b.merge(o, q, 60)
    cord(b, [P[-2] - UP * 0.02, q + UP * 0.06], 0.022, 6, 0.9)
    cord(b, [q - UP * 0.80, q - UP * 1.6 - d * 0.10, np.array((q[0] - d[0] * 0.55, 2.0, q[2] - d[2] * 0.55))], 0.012, 5, 0.9)

    # --- le porche : une barque dressée contre la tour, la proue en l'air
    xf = 4.10 + r
    porte(b, Mur((xf + 0.02, 0, 1.6), (xf + 0.02, 0, -1.6), 4.0), 1.6, 1.75, 2.95, rng, ('bois', (0.42, 0.62, 0.64)), ('bois', BL * 0.95), 0.13, 0.875, 0, 'planches', (FER, 'crosses'), 0.05, 0.07, ('crepi', BL * 0.7), seuil=None)
    poupe = Bag()

    def barque(q, f):
        q, f = np.broadcast_arrays(np.asarray(q, float), np.asarray(f, float))
        l = 1.78 * np.clip(np.sin(np.clip(q / 0.70, 0, 1) * np.pi / 2), 0, 1) ** 0.62
        a = f * np.pi / 2
        return np.stack([5.75 * (1 - q), -1.15 * np.sin(a) ** 1.3 - 0.0 * q, l * np.cos(a) ** 0.55], -1)
    n = 9
    bordage(poupe, 'bois', barque, n, [BL * 0.96, BL * 0.96, TQ, TQ, TQ, TQ * 0.9, TQ * 0.9, TQ * 0.9, TQ * 0.9], rng, 26, 0.026, 1.7, DE * 0.80, 0.08, (0.0, 0.60))
    for sg in (-1, 1):
        q = np.linspace(0, 1, 26)
        P = barque(q, np.zeros(26)) * (1, 1, sg)
        poutre(poupe, 'bois', P + (0, 0.04, sg * 0.03), None, 0.15, 0.13, UP, DE * 0.95, 0.02, rng)
        for k in (0.30, 0.47, 0.64, 0.81, 0.96):                                                                   # les membrures, vues du dedans
            P = np.stack([barque(k, f) * (1, 1, sg) * (1, 0.96, 0.965) for f in np.linspace(0.02, 0.60, 9)])
            poutre(poupe, 'bois', P, None, 0.08, 0.06, UP, DE * 0.86, 0.012, rng)
    tube(poupe, 'bois', Ch.spline(np.array([(5.0, -1.0, 0), (5.6, -0.65, 0), (5.88, -0.10, 0), (6.05, 0.45, 0), (6.42, 0.62, 0), (6.60, 0.36, 0), (6.44, 0.18, 0)]), 22), np.linspace(0.13, 0.05, 22), 9, tint=DE * 1.02, rng=rng)
    # x de la barque monte (y), son ouverture regarde dehors (x)
    M = np.array(((0, 1.0, 0), (1.0, 0, 0), (0, 0, -1.0)))
    b.merge(poupe, (xf + 1.18, 0.0, 0), matrix=M)
    b.merge(lanterne(3, 1.45, rng), (xf + 0.78, 3.62, 0))
    cord(b, [(xf + 0.78, 3.60, 0), (xf + 0.62, 4.9, 0)], 0.013, 5, 0.9)
    ancre_marine(b, (XF + 0.52, 0.0, 3.05), rng, 1.9, -12, 72)
    for i, (x, z, w, d_) in enumerate(((xf + 1.75, 0.0, 0.95, 2.5), (xf + 2.65, 0.15, 0.85, 2.1), (xf + 3.5, -0.1, 0.8, 1.8))):
        block(b, 'roc', (x, 0.07 - 0.02 * i, z), (w, 0.20, d_), tints(rng, (0.80, 0.82, 0.84), 0.05), turn(rng.uniform(-3, 3)), 0.05, 0.03, rng, 0.35)
    for i in range(9):
        sg = 1 if i % 2 else -1
        q = np.array((xf + 1.5 + i * 0.28, 0.03, sg * (1.32 - 0.05 * i)))
        coquille(b, q, UP, 0.085, None, tints(rng, (0.92, 0.84, 0.76), 0.06))
    m = c.avant
    for i, (s, yy, ton) in enumerate(((1.35, 2.55, (0.70, 0.22, 0.17)), (1.75, 2.35, BL), (6.7, 2.55, TQ))):
        q = m.at(s, yy, 0.22)
        tournage(b, 'blanc', [(0.0, -0.22), (0.07, -0.20), (0.13, -0.05), (0.13, 0.08), (0.05, 0.22), (0.0, 0.23)], q, UP, 12, ton, rng)
        cord(b, [q + UP * 0.22, m.at(s, 3.42, 0.10)], 0.010, 5, 0.9)
    pied(b, rng, 120, (0.96, 0.98, 0.86), [(xf + 1.2, 0, 2.2)])
    tourner(e, murs=b, vitres=v, toit=t)


CHOIX = {'numero': 107, 'element': "L'église", 'boite': (D + 2.0, 21.0, L + 3.0), 'choix': {
    1: {'titre': "L'église de bois debout", 'texte': "planches goudronnées, toits en écailles étagés, dragons aux angles, lumière des âmes au clocher", 'fait': bois_debout},
    2: {'titre': "L'église du bourg", 'texte': "pierre claire, vitraux de feu, contreforts et pinacles, flèche de tuiles au soleil doré", 'fait': bourg},
    3: {'titre': "Le phare des âmes", 'texte': "nef sous une coque retournée, clocher en phare, roses de verre de mer, porche en barque dressée", 'fait': phare}}}


def rang(scene=2, haut=9.3, demi=10.6, porche=3.0, haute=13.0, cote=((-4.6, 3.2, -1.2), 3.3, -38), plongee=3, **k):
    vue = {'scene': scene, 'look': [0.0, haut, 0.0], 'lentille': 30, **k}
    gens = [['farmer', 0.95, 9.9, 150, 4, ''], ['villager', -0.9, 10.7, 60, 2, '']]
    return [(1100, [{**vue, 'cap': 30, 'plongee': plongee, 'half': demi, 'large': 0.88, 'gens': gens}, {**vue, 'cap': -140, 'plongee': 9, 'half': demi, 'large': 0.74},
                    {**vue, 'nuit': 1, 'cap': 24, 'plongee': 2, 'half': demi, 'large': 0.74, 'gens': gens}]),
            (700, [{**vue, 'look': [0.0, 2.6, 6.8], 'half': porche, 'cap': 16, 'plongee': 2, 'large': 0.92, 'gens': gens[:1]}, {**vue, 'look': list(cote[0]), 'half': cote[1], 'cap': cote[2], 'plongee': 3, 'large': 1.0},
                   {**vue, 'look': [0.0, haute, XT], 'half': 3.2, 'cap': 30, 'plongee': -6, 'large': 0.90}])]


VUES = {'groupe_haut': 620, 'jeu': {'decor': 'eglise', 'cap': 30, 'plongee': 6}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][2]['vues'] = {'rangs': rang(haut=9.9, demi=11.3, haute=11.6, porche=3.3)}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, haut=9.6, demi=10.9, haute=14.6, porche=3.2)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
