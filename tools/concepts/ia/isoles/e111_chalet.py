"""111. Le chalet abandonné (« cabin ») : 5.8 x 5.4 m, murs de 2.5 m, pente 0.8, porte de 1.4 x 2.1 m à x = 0.57, une fenêtre devant à x = -1.42 et une au
milieu du pignon de droite (1.0 x 0.7 m, à 1.1 m du sol) ; ni fenêtre derrière ni à gauche. Personne n'y vit plus : aucune lumière dedans.
La partie « neige » ne se montre qu'en altitude. python e111_chalet.py <dossier> [choix] [brouillon]"""
import sys

from abandon import *  # noqa: F401,F403
from e87_bois import billot
from e89_scierie import ancre
from e96_atre import bois_empile
from e104_taverne import banc

W, D, H, P = 5.8, 5.4, 2.5, 0.8
A, Z0 = W / 2, D / 2
PORTE, L_PORTE, H_PORTE = 0.57, 1.4, 2.1
FENETRE = -1.42

SILHOUETTES.update(cerf=[(-0.50, 0.02), (-0.47, 0.06), (-0.36, 0.16), (-0.33, 0.28), (-0.38, 0.40), (-0.40, 0.47), (-0.44, 0.50), (-0.37, 0.53), (-0.22, 0.545), (0.0, 0.53), (0.12, 0.56), (0.20, 0.64), (0.235, 0.74),
                         (0.20, 0.82), (0.10, 0.90), (0.04, 1.02), (0.10, 0.97), (0.15, 0.915), (0.16, 1.05), (0.20, 0.93), (0.245, 0.86), (0.26, 0.97), (0.30, 0.87), (0.275, 0.775), (0.31, 0.745), (0.41, 0.665),
                         (0.405, 0.635), (0.33, 0.645), (0.285, 0.60), (0.27, 0.50), (0.26, 0.42), (0.36, 0.36), (0.45, 0.28), (0.47, 0.22), (0.44, 0.215), (0.41, 0.265), (0.31, 0.32), (0.20, 0.345), (0.06, 0.345),
                         (-0.10, 0.33), (-0.18, 0.30), (-0.22, 0.20), (-0.30, 0.10), (-0.42, 0.015)])


def adoucir(pts, fois=2):
    """Arrondit un contour fermé (coupe ses coins)."""
    p = np.asarray(pts, float)
    for _ in range(fois):
        q = np.roll(p, -1, 0)
        p = np.stack([p * 0.75 + q * 0.25, p * 0.25 + q * 0.75], 1).reshape(-1, 2)
    return [tuple(x) for x in p]


SILHOUETTES.update(cachalot=adoucir([(-0.50, 0.10), (-0.46, 0.17), (-0.36, 0.20), (-0.16, 0.215), (0.04, 0.20), (0.20, 0.155), (0.30, 0.165), (0.38, 0.215), (0.40, 0.29), (0.35, 0.40), (0.42, 0.385), (0.465, 0.315), (0.52, 0.36), (0.61, 0.36),
                                     (0.545, 0.29), (0.49, 0.22), (0.44, 0.12), (0.32, 0.045), (0.14, 0.0), (-0.03, -0.02), (-0.06, -0.10), (-0.13, -0.11), (-0.12, -0.03), (-0.27, -0.03), (-0.40, -0.015), (-0.49, 0.01)]))


def plat(m, tourne=0.0):
    """Pour poser contre ce mur un objet debout qui regarde +z ; tourne : ses degrés, dans le plan du mur."""
    return np.stack([m.d, UP, m.n], 1) @ turn(0, 0, tourne)


def empreinte(marge=0.0):
    return lambda x, z: (np.abs(x) < A - 0.2 + marge) & (np.abs(z) < Z0 - 0.2 + marge)


def enneiger(e, dessus, xm, ze, rng, epais=0.23):
    """La partie « neige » : le toit, le sol, un sentier tassé jusqu'à la porte."""
    n = e.partie('neige')
    neige_sur(n, dessus, -xm + 0.03, xm - 0.03, -ze + 0.03, ze - 0.03, rng, epais)
    neige_au_sol(n, rng, 9.5, 0.12, [(-A - 0.3, 1.2, 1.1, 0.34), (A + 0.4, -2.0, 1.3, 0.30), (-1.8, Z0 + 0.4, 0.9, 0.20), (0, -Z0 - 0.4, 1.6, 0.26)], [(0.55 + 0.25 * math.sin(k * 0.9), Z0 + 0.4 + 0.55 * k, 0.42) for k in range(11)], empreinte())
    return n


# --- 1. Le chalet du trappeur ----------------------------------------------------------------------------------------------------

def trappeur(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F, LO, PI = np.asarray(FUME) * 1.15, np.array((0.78, 0.83, 0.91)), np.array((0.80, 0.82, 0.82))
    av, dr, ar, ga = c.murs
    sp, sf = av.s(PORTE, 0), av.s(FENETRE, 0)
    porte_de_guingois(b, av, sp, L_PORTE, H_PORTE, rng, ('chene', F * 1.45), ('chene', F * 1.10), 0.22, 50, -3.2, 'planches', (ROUILLE, 'crosses'), 0.24, 0.11, ('chene', F * 0.6), 0.16)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        fenetre(b, m, s, 1.10, 1.0, 0.70, rng, ('chene', F), mur_=('chene', F * 0.6), linteau=0.08, plomb='carreaux', meneaux=(1, 0), vb=v, sors=0.12, plomb_pas=0.17, n=0.04, verre=SOMBRE)
    # --- les murs : rondins gris sur de grosses pierres
    for i, m in enumerate(c.murs):
        moellons(b, m.decale(0.12), 0, 0.38, rng, (0.66, 0.38), PI, profond=(0.05, 0.17), mousse=0.55)
        rondins(b, m, 0.34, H - 0.02 if i % 2 == 0 else H - 0.30, 0.150, rng, LO, depasse=0.38, decale=0.0 if i % 2 == 0 else 0.150, bout=(0.80, 0.72, 0.64), mousse=(0.30, 0.38, 0.22), jeu=0.09)
        if m.pignon:
            trous = [(0.98, 1.24, H + 0.16, 9.0), (3.72, 3.95, H + 0.62, 9.0)] if m is dr else [(3.4, 3.68, H + 0.1, 9.0)]
            for s0, s1, y0, _ in trous:                                                              # des planches manquent au pignon
                y1 = min(float(m.top(s0)), float(m.top(s1))) - 0.05
                mur_ouvert(b, m, s0 - 0.03, s1 + 0.03, y0 - 0.05, y1, 0.10)
            Ch.boarding(b, lambda s, y, n=0.0, m=m: m.at(s, y, n + 0.13), m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, trous, 'chene', F * 1.18, 0.25, 0.05, 0.010, rng, lambda s: H - 0.16, 0.12, False, spread=0.17)
            piece(b, m, (0.05, H + 0.08), (m.long - 0.05, H + 0.08), 0.20, 0.16, F * 1.05, rng, 0.25)
            frise(b, 1, 'entailles', m.at(0.4, H + 0.08, 0.252), m.at(m.long - 0.4, H + 0.08, 0.252), m.n, 0.14, GRAVE[1])
    frise(b, 1, 'runes', av.at(sp - 0.80, H_PORTE + 0.12, 0.132), av.at(sp + 0.80, H_PORTE + 0.12, 0.132), av.n, 0.17, GRAVE[1])
    # --- le toit d'herbe redevenu un pré, un bouleau dessus
    o = Bag()
    y, sur = toit_d_herbe(o, c, rng, 0.55, 0.50, 0.29, (0.70, 0.74, 0.58), 0.20, ('chene', F), 1500, ((6, 9, (0.24, 0.52), (0.82, 0.88, 0.70)), (0, 3.0, (0.24, 0.44), (0.72, 0.82, 0.62)), (4, 1.4, (0.22, 0.42), (0.92, 0.92, 0.90)),
                                                                                                     (1, 1.6, (0.20, 0.34), (0.86, 0.82, 0.92))))
    semis = e.partie('semis')                                                                       # les herbes du toit à part : la neige les couche
    for mat, parts in o.mats.items():
        (semis if mat == 'fleurs' else t).mats.setdefault(mat, []).extend(parts)
    jeune_arbre(t, (-1.55, float(sur(-1.55, 0.75)) - 0.06, 0.75), 1.75, rng, penche=(-0.10, 0.06))
    rameaux_ = [(-3.3, 1.2), (-3.3, 2.4), (-0.6, 3.2), (1.9, 3.2), (3.35, 1.9), (3.35, 0.7), (2.9, 3.2), (-2.3, 3.2), (3.35, -1.2), (-2.0, -3.2), (0.4, -3.2), (2.2, -3.2)]
    for x, z in rameaux_:                                                                          # de la mousse qui pend aux bords du toit
        o = np.array((x, float(sur(np.clip(x, -3.2, 3.2), np.clip(z, -3.0, 3.0))) - 0.20, z))
        d = unit((np.sign(x) * (abs(x) > 3.2), 0.15, np.sign(z) * (abs(z) > 3.0)))
        for k in range(2):
            rameaux(t, 'lierre', [o + np.cross(UP, d) * rng.uniform(-0.3, 0.3)], [-UP + d * 0.1], [d], [rng.uniform(0.40, 0.75)], [int(rng.integers(2))], [(0.74, 0.80, 0.66)], [d + UP * 0.4], 2, 1.0, rng=rng)
    bouts = rives(t, c, rng, y + 0.16, 0.50, 0.57, 0.32, 0.07, 'chene', F * 1.10, (1, 'tresse', GRAVE[1]), 0.66, cotes=(1,))
    for p, u, o, sz in bouts:
        haut_ = np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)
        if sz > 0:
            sculpture(t, 'loup', 'chene', p - u * 0.12, unit(u + UP * 0.12), unit(haut_), 0.66, F * 1.20, 2400, sz * o[0] < 0)
        else:                                                                                       # l'autre tête est tombée : un bout éclaté
            for k in range(6):
                w = o * rng.uniform(-0.025, 0.025) + unit(haut_) * rng.uniform(-0.13, 0.13)
                tube(t, 'chene', [p - u * 0.10 + w, p + u * rng.uniform(0.03, 0.17) + w * 1.1], (0.032, 0.004), 5, tint=np.asarray(MIEL) * 0.92)
    rives(t, c, rng, y + 0.16, 0.50, 0.57, 0.30, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.34, cotes=(-1,))
    # --- la cheminée de galets, à moitié écroulée contre le pignon de gauche
    zc = -1.05
    cheminee(b, (-A - 0.36, -0.05, zc), 1.70, 0.86, 1.62, rng, 'moellon', PI, None, 0, mousse=0.42)
    cheminee(b, (-A - 0.33, 1.60, zc), 3.72, 0.74, 0.98, rng, 'moellon', PI, None, 0, mousse=0.30)
    for sg in (-1, 1):                                                                              # les épaules
        for k in range(3):
            block(b, 'roc', (-A - 0.36, 1.72 + 0.15 * k, zc + sg * (0.70 - 0.11 * k)), (0.84, 0.17, 0.32), tints(rng, PI, 0.08), turn(rng.uniform(-4, 4), sg * -7), 0.04, 0.02, rng)
    for k, (dx, dz, h) in enumerate(((-0.24, -0.34, 0.62), (0.02, -0.38, 0.74), (0.26, -0.30, 0.50), (-0.27, -0.06, 0.34), (0.27, 0.0, 0.26), (-0.22, 0.28, 0.12), (0.08, 0.36, 0.06), (0.28, 0.30, 0.10))):
        yy = 3.70
        while yy < 3.70 + h:
            q = rng.uniform(0.14, 0.20)
            block(b, 'roc', (-A - 0.33 + dx, yy + q / 2, zc + dz), (rng.uniform(0.24, 0.32), q, rng.uniform(0.24, 0.32)), tints(rng, PI, 0.10), turn(rng.uniform(0, 90)), 0.045, 0.02, rng)
            yy += q * 0.94
    quad(b, 'roc', (-A - 0.62, 3.74, zc + 0.40), (-A - 0.05, 3.74, zc + 0.40), (-A - 0.05, 3.74, zc - 0.40), (-A - 0.62, 3.74, zc - 0.40), 0.10)
    for x, z, q in ((-4.10, -0.05, 0.30), (-4.35, -0.85, 0.24), (-4.02, -1.95, 0.27), (-4.62, -1.55, 0.18), (-3.75, 0.38, 0.20), (-4.55, 0.25, 0.16), (-4.95, -0.6, 0.14)):
        block(b, 'roc', (x, q * 0.36, z), (q * 1.25, q, q), tints(rng, PI, 0.09), turn(rng.uniform(0, 180), rng.uniform(-14, 14), rng.uniform(-14, 14)), 0.05, 0.02, rng)
    for x, z, q in ((-2.7, -2.0, 0.22), (-2.2, -2.45, 0.18)):
        block(t, 'roc', (x, float(sur(x, z)) + q * 0.30, z), (q * 1.2, q, q), tints(rng, PI, 0.09), turn(rng.uniform(0, 180), 14, 10), 0.04, 0.02, rng)
    # --- la fenêtre condamnée, le volet qui pend, celui qui est tombé
    planches_clouees(b, av, sf, 1.08, 1.0, 0.74, rng, 3, F * 1.35, n=0.19)
    vol = dict(tint=F * 1.02, sorte='planches', ferrure=(ROUILLE, 'lance'), epais=0.04)
    volet_pendu(b, dr, dr.long / 2 + 0.62, 1.08, 0.56, 0.74, rng, droite=True, angle=170, roulis=16, n=0.20, **vol)
    b.merge(vantail(rng, 0.56, 0.74, F * 0.98, 'chene', 'planches', None, (ROUILLE, 'lance'), 0.04), (A + 0.52, 0.03, 0.72), matrix=turn(100, -66, 0))
    # --- sur le pignon : le massacre ; contre le mur : une peau, le bois
    k = dr.at(dr.long / 2, H + 0.86, 0.20)
    o = Bag()
    block(o, 'chene', (0, -0.16, -0.01), (0.34, 0.62, 0.05), F * 1.4, None, 0.03, 0.004, rng, 0.2)
    bois_de_cerf(o, (0, 0, 0), 0.92)
    b.merge(o, k, matrix=plat(dr))
    b.merge(peau_tendue(rng, 1.25, 1.62), (A + 0.62, 0.02, -1.72), matrix=turn(90 - 7, -13, 0))
    o = Bag()
    bois_empile(o, -0.80, 0.80, 0.0, 0.46, 5, rng, 0.05, 0.062)
    b.merge(o, (A + 0.17, 0.0, 1.62), 90)
    for x, z, w in ((A + 0.95, 1.20, 40), (A + 0.88, 2.15, 115), (A + 1.22, 1.75, 72)):
        d = np.array((math.sin(math.radians(w)), 0, math.cos(math.radians(w)))) * 0.23
        buche(b, (x, 0.062, z) - d, (x, 0.062, z) + d, 0.062, rng, 1, tint=tints(rng, (0.62, 0.57, 0.53), 0.10))
    # --- à droite de la porte : raquettes, piège ; à gauche de la fenêtre : un piège à sa chaîne
    for sg, w in ((1, 17), (-1, -19)):
        b.merge(raquette(rng), av.at(av.s(2.12, 0) + sg * 0.05, 1.30, 0.17 + 0.03 * (sg > 0)), matrix=plat(av, w))
    q = av.at(av.s(2.12, 0), 1.93, 0.12)
    tube(b, 'forge', [q, q + av.n * 0.13 + UP * 0.02], (0.013, 0.010), 6, tint=ROUILLE)
    q = av.at(av.s(-2.42, 0), 1.86, 0.12)
    tube(b, 'forge', [q, q + av.n * 0.11 + UP * 0.02], (0.013, 0.010), 6, tint=ROUILLE)
    chaine(b, [q + av.n * 0.09, q + av.n * 0.10 - UP * 0.22 + av.d * 0.02, q + av.n * 0.07 - UP * 0.42], rng)
    b.merge(piege(rng, 1.25), q + av.n * 0.045 - UP * 0.78, matrix=np.stack([av.d, av.n, UP], 1))
    griffes(b, av, av.s(1.50, 0), 0.92, 0.46, rng, 4, nu=0.115)
    # --- devant : billot et hache, dalles mangées d'herbe, polypores, fougères
    billot(b, (2.75, 0, 4.55), 0.25, 0.44, rng, mousse=0.6)
    hache(b, (3.20, 0.98, 4.40), (2.79, 0.45, 4.55), (-0.2, -1, 0.1), rng, 0.19, F * 1.4, 0.019, 0.03, None, 'forge', np.array((0.58, 0.48, 0.43)))
    for x, z, w in ((2.20, 4.35, 20), (2.45, 4.98, 100), (3.32, 4.95, 60)):
        d = np.array((math.sin(math.radians(w)), 0, math.cos(math.radians(w)))) * 0.20
        buche(b, (x, 0.055, z) - d, (x, 0.055, z) + d, 0.075, rng, 1, tint=tints(rng, (0.62, 0.57, 0.53), 0.10), fendue=True, tourne=rng.uniform(0, 360))
    champignons(b, av.at(W + 0.10, 0.80, 0.12), (0.5, 0, 1), rng, 0.13, 4)
    champignons(b, av.at(0.42, 0.62, 0.12), (0, 0, 1), rng, 0.11, 3)
    champignons(b, dr.at(0.52, 1.52, 0.12), (1, 0, 0), rng, 0.10, 3)
    dalles(b, [(0.62, Z0 + 0.62, 1.25, 0.70), (0.30, Z0 + 1.48, 0.95, 0.62), (0.75, Z0 + 2.28, 0.80, 0.55)], rng, PI)
    herbes_au_pied(b, c, rng, 210, (0, 6, 0, 2, 6), (0.30, 0.74), (0.72, 0.84, 0.66), [(PORTE, Z0 + 0.4, 0.72), (A + 0.6, -1.72, 0.5)], 0.42)
    plantes(b, rng, [(x, 0, z) for x, z in rng.uniform((-2.6, 3.2), (2.4, 5.4), (46, 2)) if abs(x - 0.6) > 0.55], 6, (0.22, 0.44), (0.76, 0.86, 0.68), 2, 0.85)
    dedans(b, c, rng, murs=(0.30, 0.28, 0.27), plancher=('chene', F * 0.9), haut=H - 0.1, lueur=None)
    # --- la neige des hauteurs
    n = enneiger(e, sur, A + 0.50, Z0 + 0.55, rng)
    bonnet(n, (2.75, 0.47, 4.55), (0.52, 0.17, 0.50), rng)
    bonnet(n, (A + 0.40, 0.62, 1.62), (0.50, 0.18, 1.55), rng)
    bonnet(n, (-A - 0.33, 4.34, zc - 0.26), (0.66, 0.18, 0.40), rng)
    bonnet(n, (-A - 0.36, 2.10, zc + 0.64), (0.80, 0.14, 0.34), rng)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        bonnet(n, m.at(s, 1.07, 0.17), np.abs(m.d) * 1.15 + np.abs(m.n) * 0.17 + UP * 0.12, rng)
    bonnet(n, av.at(sp, H_PORTE + 0.27, 0.16), (1.95, 0.10, 0.20), rng)


# --- 2. Le rendez-vous de chasse -------------------------------------------------------------------------------------------------------

def cor_de_chasse(rng, r=0.21, tint=(0.78, 0.68, 0.50)):
    """Un cor enroulé sur lui-même, son pavillon vers +x et le bas, à plat contre z = 0."""
    o = Bag()
    a = np.linspace(math.radians(120), math.radians(120 + 360 * 1.55), 52)
    q = r * (1 - 0.05 * np.linspace(0, 1, 52))
    pts = np.stack([np.cos(a) * q, np.sin(a) * q, 0.026 + 0.030 * np.linspace(0, 1, 52)], 1)
    d = unit(pts[-1] - pts[-3])
    fin = np.array([pts[-1] + d * s for s in (0.05, 0.11, 0.17, 0.215, 0.24)])
    rayon = np.concatenate([np.interp(np.linspace(0, 1, 52), (0, 0.1, 0.7, 1), (0.007, 0.009, 0.013, 0.020)), (0.026, 0.038, 0.062, 0.100, 0.130)])
    tube(o, 'laiton', np.vstack([pts, fin]), rayon, 12, tint=tint, caps=False)
    tube(o, 'laiton', np.vstack([fin[::-1][:4], fin[1] - d * 0.02]), (0.127, 0.097, 0.058, 0.034, 0.010), 12, tint=np.asarray(tint) * 0.42)
    anneau(o, 'laiton', fin[-1], d, 0.130, 0.006, tint, 18, 5)
    cord(o, [(-r * 0.86, 0.10, 0.03), (-r * 0.4, 0.30, 0.02), (0, 0.40, 0.012), (r * 0.4, 0.30, 0.02), (r * 0.86, 0.10, 0.03)], 0.007, 5, (0.52, 0.16, 0.13))
    return o


def cible(b, at, yaw, rng, r=0.52):
    """Une cible de paille pour l'arc, qui pourrit sur son trépied ; deux flèches y sont restées."""
    o = Bag()
    BR = np.array((0.50, 0.46, 0.44))
    for x, z in ((-0.42, 0.10), (0.42, 0.10), (0.0, -0.74)):
        poutre(o, 'chene', (x, 0, z), (x * 0.18, 1.62, -0.06), 0.065, 0.065, Z, tints(rng, BR, 0.06), 0.010, rng)
    poutre(o, 'chene', (-0.40, 0.52, 0.10), (0.40, 0.56, 0.10), 0.060, 0.055, Z, tints(rng, BR, 0.06), 0.010, rng)
    c = np.array((0, 1.06, 0.20))
    tournage(o, 'paille', [(0, -0.09), (r * 0.94, -0.09), (r, -0.05), (r, 0.03), (r * 0.94, 0.06), (0, 0.075)], c, Z, 30, (0.80, 0.76, 0.66), rng)
    for q, ton in ((0.86, (0.86, 0.83, 0.74)), (0.62, (0.50, 0.17, 0.14)), (0.38, (0.86, 0.83, 0.74)), (0.16, (0.50, 0.17, 0.14))):
        a = np.linspace(0, 2 * np.pi, 31)
        w = r * q * (1 + 0.02 * np.sin(5 * a))
        V_ = np.vstack([c + (0, 0, 0.080 + 0.004 * (1 - q)), c + np.stack([np.cos(a) * w, np.sin(a) * w, np.full(31, 0.078 + 0.004 * (1 - q))], 1)])
        o.add('toile', V_, [(0, i, i + 1) for i in range(1, 31)], V_[:, :2], ton, np.broadcast_to(Z, V_.shape))
    bouchon(o, [c + (math.cos(q) * r * 0.99, math.sin(q) * r * 0.99, rng.uniform(-0.06, 0.04)) for q in rng.uniform(0, 6.28, 34)], np.array([(math.cos(q), math.sin(q), 0.2) for q in rng.uniform(0, 6.28, 34)]), rng, 0.12, (0.80, 0.74, 0.62))
    for x, y in ((0.07, 0.05), (-0.20, 0.17)):
        p = c + (x, y, 0.07)
        d = unit((rng.uniform(-0.1, 0.1), 0.12, 1))
        tube(o, 'chene', [p, p + d * 0.62], 0.0055, 5, tint=MIEL)
        for k in range(3):
            u = unit(np.cross(d, turn(0, 0, 120 * k) @ X))
            q = np.array((p + d * 0.46, p + d * 0.49 + u * 0.030, p + d * 0.60 + u * 0.030, p + d * 0.61))
            o.add('toile', q, ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)), q[:, :2], (0.60, 0.20, 0.16))
    return b.merge(o, at, yaw, roll=5)


def chasse(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BR, VERT, CR = np.array((0.52, 0.48, 0.46)), np.array((0.40, 0.56, 0.48)), np.array((0.88, 0.84, 0.74))
    PI, TU, BQ = np.array((0.78, 0.76, 0.71)), np.array((0.57, 0.39, 0.33)), np.array((0.60, 0.39, 0.31))
    av, dr, ar, ga = c.murs
    sp, sf = av.s(PORTE, 0), av.s(FENETRE, 0)

    def feuille(leaf, w, h):                                                                       # une feuille de chêne ajourée dans chaque battant
        a = np.linspace(0, 2 * np.pi, 34)[:-1]
        r = 0.62 + 0.24 * np.abs(np.cos(2.5 * a)) ** 0.7
        q = np.stack([np.sin(a) * r * 0.62, np.cos(a) * r], 1) * 0.105
        silhouette(leaf, 'chene', q, (w / 2, h * 0.62, 0.043), X, UP, 1.0, 0.004, 0.10)
    porte_de_guingois(b, av, sp, L_PORTE, H_PORTE, rng, ('blanc', VERT * 1.35), ('chene', BR), 0.17, 46, -3.0, 'planches', ((0.44, 0.40, 0.36), 'crosses'), 0.20, 0.06, ('crepi', CR * 0.7), 0.06, lambda l, w, h: feuille(l, w, h + 0.2))
    vol = dict(tint=VERT, mat='blanc', sorte='z', ferrure=(ROUILLE, 'droit'), epais=0.036)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        fenetre(b, m, s, 1.10, 1.0, 0.70, rng, ('chene', BR), 0.16, 0.11, 0.055, (1, 0), plomb='losanges', mur_=('crepi', CR * 0.7), linteau=0.05, vb=v, verre=SOMBRE)
    # --- pans de bois, enduit qui tombe, soubassement de pierre
    for m in c.murs:
        crepir(b, m, CR, rng=rng, y0=0.36, sale=0.70, bosse=0.020)
        appareiller(b, m.decale(0.07), 0, 0.40, rng, 0.20, (0.40, 0.78), 'taille', PI, (0.0, 0.03), 0.026, 0.012, 0.07, mousse=0.45)
        P_ = appuyer(m, 1.10)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.16)
        if m is av:
            i = next(i for i in range(len(P_) - 1) if P_[i] < sp < P_[i + 1])
            colombage(b, m, 0.40, H, P_[:i + 1], mo[:i], rng, BR, 0.17, arc=0.08, sabliere=(0.16, 0.20))
            colombage(b, m, 0.40, H, P_[i + 1:], mo[i + 1:], rng, BR, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        else:
            colombage(b, m, 0.40, H, P_, mo, rng, BR, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        if m.pignon:
            colombage_pignon(b, m, H, rng, BR, entraits=(0.52,), montants=(-0.72, 0.72), arc=0.07)
            frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(m.long - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
    enduit_tombe(b, dr, 1.10, 1.55, 0.42, 0.50, rng, BQ, bord=CR)
    enduit_tombe(b, dr, 4.45, 0.92, 0.46, 0.36, rng, BQ, bord=CR)
    enduit_tombe(b, dr, dr.long / 2 - 1.18, H + 0.40, 0.34, 0.24, rng, BQ, bord=CR)
    enduit_tombe(b, av, av.s(2.32, 0), 1.45, 0.34, 0.62, rng, BQ, bord=CR)
    enduit_tombe(b, ar, 1.6, 1.2, 0.55, 0.50, rng, BQ, bord=CR)
    enduit_tombe(b, ar, 4.6, 1.7, 0.42, 0.36, rng, BQ, bord=CR)
    enduit_tombe(b, ga, 1.5, 1.4, 0.45, 0.45, rng, BQ, bord=CR)
    # --- le toit : des tuiles manquent, les voliges paraissent
    trous = {1: [(-1.62, 1.95, 0.72, 0.50), (2.62, 0.95, 0.50, 0.42)], -1: [(-0.6, 2.35, 0.95, 0.55), (2.1, 0.80, 0.55, 0.42)]}
    for s in (1, -1):
        y = couvrir(t, c, rng, 0.45, 0.45, 'tuile', TU, 0.205, 0.185, 0.017, 'ecaille', 0.34, 0.15, 0.018, bois=('chene', BR), coule=0.19, dessin=troue(trous[s], 1.3 * s), cotes=(s,))
        voliges_a_nu(t, c, rng, s, trous[s], 0.45, 0.45, 0.19)
    faitieres(t, c, rng, y, 0.45, 0.13, 0.36, 'tuile', TU * 1.02, 0.19)
    rives(t, c, rng, y, 0.47, 0.45, 0.25, 0.05, 'chene', BR * 1.05, (2, 'losanges', GRAVE[2]))
    tuiles_tombees(b, [(-1.75, Z0 + 0.95), (2.45, Z0 + 0.80), (0.5, -Z0 - 0.9)], rng, TU)
    # --- le porche et son massacre de cerf ; un poteau cède
    xp, dm, av_ = PORTE, 1.16, 1.02
    cv = dict(mat='tuile', tint=TU, rang=0.19, large=0.17, epais=0.017, forme='ecaille', mousse=0.34, spread=0.15)
    _, yp = pignon_avant(t, c, xp, rng, dm, av_, 2.30, 1.08, cv, ('chene', BR * 1.08), ('chene', BR), 0.0, (2, 'losanges', GRAVE[2]), 0.21)
    zp = Z0 + av_ - 0.16
    for sg, pen in ((-1, 0.0), (1, 0.09)):
        x = xp + sg * (dm - 0.17)
        block(b, 'taille', (x + pen, 0.09, zp + 0.02), (0.34, 0.22, 0.34), PI, turn(8 * pen * 10), 0.03, 0.012, rng)
        poutre(b, 'chene', (x + pen, 0.18, zp + pen * 0.4), (x, 2.28, zp), 0.15, 0.15, Z, tints(rng, BR, 0.05), 0.016, rng)
        if sg < 0:
            piece(b, Mur((xp - dm, 0, zp), (xp + dm, 0, zp), 3), (dm + sg * (dm - 0.17), 1.66), (dm + sg * 0.42, 2.24), 0.11, 0.10, BR, rng, 0.05, arc=0.08)
        poutre(t, 'chene', (x, 2.30, Z0), (x, 2.30, zp + 0.10), 0.14, 0.14, UP, tints(rng, BR, 0.05), 0.014, rng)
    poutre(t, 'chene', (xp - dm + 0.06, 2.34, zp), (xp + dm - 0.06, 2.34, zp), 0.17, 0.16, UP, BR * 1.05, 0.016, rng)
    frise(t, 2, 'rosettes', (xp - dm + 0.24, 2.34, zp + 0.081), (xp + dm - 0.24, 2.34, zp + 0.081), Z, 0.115, GRAVE[2])
    q = np.array(((xp - dm + 0.24, 2.42, zp - 0.02), (xp + dm - 0.24, 2.42, zp - 0.02), (xp, yp - 0.12, zp - 0.02)))
    t.add('crepi', q, ((0, 1, 2),), q[:, :2] / TILE['crepi'][0], CR * 0.92, np.broadcast_to(Z, (3, 3)))
    bois_de_cerf(t, (xp, 2.66, zp + 0.05), 0.44)
    b.merge(cor_de_chasse(rng), av.at(av.s(-0.42, 0), 1.72, 0.05), matrix=plat(av, -12))
    # --- volets verts : un seul tient encore droit
    n_ = 0.088
    volet_pendu(b, av, sf - 0.61, 1.08, 0.52, 0.74, rng, angle=172, roulis=-14, n=n_, decor=feuille, **vol)
    poser_vantail(b, av, sf + 0.61, 1.08, n_, (lambda l: (feuille(l, 0.52, 0.74), l)[1])(vantail(rng, 0.52, 0.74, VERT, 'blanc', 'z', None, (ROUILLE, 'droit'), 0.036)), 24, True)
    volet_pendu(b, dr, dr.long / 2 + 0.61, 1.08, 0.52, 0.74, rng, droite=True, angle=170, roulis=11, bas=True, n=n_, decor=feuille, **vol)
    planches_clouees(b, dr, dr.long / 2, 1.06, 1.0, 0.76, rng, 2, np.array((0.80, 0.74, 0.66)), n=0.11, pente=15)
    # --- au pignon, l'enseigne au cerf d'or ; la girouette penchée ; la souche et son nid
    o = Bag()
    m0 = Mur((-1, 0, 0), (1, 0, 0), 2)
    a = np.linspace(0, 2 * np.pi, 33)
    Pm = np.vstack([m0.at(1.0, 0, 0.05)[None], m0.at(1.0 + np.cos(a) * 0.40, np.sin(a) * 0.40, np.full(33, 0.045))])
    o.add('blanc', Pm, [(0, i, i + 1) for i in range(1, 33)], np.vstack([(0, 0), np.stack([np.cos(a), np.sin(a)], 1) * 0.4]), VERT * 0.92, np.broadcast_to(Z, Pm.shape))
    for i in range(32):
        poutre(o, 'chene', Pm[i + 1], Pm[i + 2] if i < 32 else Pm[1], 0.085, 0.09, Z, BR * 1.12, 0.012, rng, caps=False)
    silhouette(o, 'laiton', 'cerf', (0.02, -0.27, 0.066), X, UP, 0.56, 0.014, (0.80, 0.72, 0.56))
    b.merge(o, dr.at(dr.long / 2, H + 0.72, 0.05), matrix=plat(dr, 4))
    g = Bag()
    girouette(g, (0, 0, 0), rng, 'cerf', 0.78, 28)
    t.merge(g, (-2.35, y - 0.06, 0), roll=9)
    s_ = Bag()
    ytop = cheminee(s_, (0, 0, 0), 2.05, 0.66, 0.60, rng, 'brique', BQ * 1.02, None, 0)
    for k, (dx, dz) in enumerate(((-0.24, 0.2), (0.0, 0.24), (0.24, -0.18), (-0.26, -0.12))):
        block(s_, 'tuile', (dx, ytop + 0.05 + 0.02 * k, dz), (0.21, 0.085, 0.11), tints(rng, BQ, 0.12), turn(rng.uniform(-20, 20) + 90 * (k % 2)), 0.006, 0.003, rng)
    nid(s_, (0.0, ytop + 0.04, 0.0), 0.36, rng, 95)
    t.merge(s_, (-1.30, H + 0.55, -0.95), roll=5.0, pitch=-2.0)
    # --- lierre et rosiers
    grimpante(b, av, 0.24, 0.0, 2.5, rng, 0.85, 0.06, pieds=54, long=(0.30, 0.48))
    grimpante(b, ga, ga.long - 0.7, 0.0, 3.2, rng, 1.6, 0.06, pieds=95, long=(0.32, 0.52), forme=lambda q: -0.35 * q)
    grimpante(b, dr, 0.30, 0.0, 2.4, rng, 0.75, 0.06, 'lierre', (2, 3), (0.86, 0.96, 0.72), 34, (0.26, 0.42), True, ((0.95, 0.60, 0.58), 26))
    grimpante(b, ar, ar.long - 0.6, 0.0, 2.4, rng, 1.3, 0.06, pieds=60, long=(0.30, 0.50), forme=lambda q: -0.5 * q)
    k = math.hypot(1, P)
    nn = np.array((0, 1, P)) / k
    for _ in range(64):                                                                            # le lierre gagne le toit
        q, x = rng.random() ** 1.5, -A - 0.35 + abs(rng.normal(0, 0.62))
        z = Z0 + 0.45 - q * 2.0
        p = np.array((x, c.faite + 0.10 * k - P * z - 0.19 * (1 - (x / 3.35) ** 2) * (1 - z / 3.15), z))
        rameaux(t, 'lierre', [p], [unit((rng.normal(0, 0.6), P, -1))], [nn + rng.normal(0, 0.18, 3)], [rng.uniform(0.30, 0.50)], [int(rng.integers(2, 4))], [tints(rng, (0.90, 0.98, 0.78), 0.10, 0.03)], [nn], 2, 1.0, rng=rng)
    # --- devant : le banc rompu, la tonne sans cercles, la cible
    poutre(b, 'chene', (-2.30, 0.44, Z0 + 0.42), (-0.92, 0.07, Z0 + 0.56), 0.30, 0.055, UP, tints(rng, BR * 1.3, 0.05), 0.012, rng)
    poutre(b, 'chene', (-2.12, 0.0, Z0 + 0.42), (-2.12, 0.40, Z0 + 0.42), 0.065, 0.26, X, tints(rng, BR * 1.2, 0.05), 0.010, rng)
    b.merge(tonneau(0.34, 0.92, 18, 'chene', BR * 1.35, 'fer', rng, False, cercle_tint=ROUILLE, contenu=('lisse', (0.10, 0.13, 0.12), 0.72)), (A + 0.52, 0, Z0 - 0.42), 0)
    cible(b, (-3.35, 0, 4.55), 32, rng)
    marches(b, Z0, 1, 1.9, rng, 'taille', PI, 0.09, 0.62, PORTE)
    dalles(b, [(0.50, Z0 + 1.35, 1.10, 0.62), (0.85, Z0 + 2.10, 0.85, 0.55), (0.35, Z0 + 2.78, 0.75, 0.50)], rng, PI * 0.95)
    herbes_au_pied(b, c, rng, 190, (0, 2, 6, 4, 5, 6), (0.28, 0.66), (0.82, 0.92, 0.74), [(PORTE, Z0 + 0.5, 0.85)], 0.42)
    plantes(b, rng, [(x, 0, z) for x, z in rng.uniform((-2.6, 3.4), (2.8, 5.6), (50, 2)) if abs(x - 0.6) > 0.55], 6, (0.22, 0.44), (0.82, 0.90, 0.72), 2, 0.85)
    dedans(b, c, rng, murs=(0.40, 0.36, 0.31), plancher=('chene', BR), haut=H - 0.1, lueur=None)
    dessus = lambda x, z: c.faite + 0.09 * k - P * (np.sqrt(z * z + 0.04) - 0.1) - 0.19 * (1 - np.clip(np.abs(x) / 3.35, 0, 1) ** 2) * np.clip(1 - np.abs(z) / 3.15, 0, 1)
    n = enneiger(e, dessus, A + 0.45, Z0 + 0.45, rng)
    for sg in (-1, 1):
        neige_sur(n, lambda x, z, sg=sg: yp + 0.13 - 1.08 * np.abs(x - xp), xp - dm if sg < 0 else xp, xp if sg < 0 else xp + dm, Z0 + 0.30, Z0 + av_ + 0.02, rng, 0.15, 0.20, 0.16)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        bonnet(n, m.at(s, 1.08, 0.10), np.abs(m.d) * 1.15 + np.abs(m.n) * 0.17 + UP * 0.12, rng)
    bonnet(n, (-1.42, 3.05 + 2.10, -0.95), (0.62, 0.16, 0.56), rng)
    bonnet(n, (-3.35, 1.60, 4.70), (0.80, 0.12, 0.20), rng)


# --- 3. La cabane du naufragé -------------------------------------------------------------------------------------------------------------

class Coque:
    """Une barque retournée qui sert de toit : l'étrave dépasse à gauche, le tableau ferme le pignon de droite. point(t, f) : t de l'étrave au tableau, f du plat-bord à la quille."""

    def __init__(self, xg=-A - 1.10, xd=A + 0.40, ze=Z0 + 0.44, ye=2.06, yk=H + P * Z0 + 0.18):
        self.xg, self.xd, self.ze, self.ye, self.yk = xg, xd, ze, ye, yk

    def quille(self, x):
        u = np.clip((x - self.xg) / 1.75, 0, 1)
        return self.yk - (self.yk - self.ye - 0.10) * (1 - u) ** 2.3 - 0.07 * np.clip((x - 0.5) / 3.0, 0, 1) ** 2

    def bord(self, x):
        u = np.clip((x - self.xg) / 2.4, 0, 1)
        return self.ye - 0.10 * (1 - u) ** 2

    def demi(self, x):
        u = np.clip((x - self.xg) / 1.20, 0, 1)
        return self.ze * np.maximum(u ** 0.52, 0.012) * (1 - 0.05 * np.clip((x - 1.0) / 2.4, 0, 1) ** 2)

    def pris(self, x, f):
        """Le point (x, f) d'un flanc, côté z > 0."""
        x, f = np.broadcast_arrays(np.asarray(x, float), np.asarray(f, float))
        z0, y0, y1 = self.demi(x), self.bord(x), self.quille(x)
        zc, yc = 0.77 * z0, y0 + 0.60 * (y1 - y0)
        return np.stack([x, (1 - f) ** 2 * y0 + 2 * f * (1 - f) * yc + f * f * y1, (1 - f) ** 2 * z0 + 2 * f * (1 - f) * zc], -1)

    def point(self, t, f):
        return self.pris(self.xg + (self.xd - self.xg) * np.asarray(t, float) ** 1.45, f)

    def dessus(self, x, z):
        """La hauteur de la coque en (x, z)."""
        f = np.linspace(0, 1, 60)
        x, z = np.broadcast_arrays(np.asarray(x, float), np.abs(np.asarray(z, float)))
        out = np.empty(x.shape)
        for i, (x_, z_) in enumerate(zip(x.ravel(), z.ravel())):
            q = self.pris(np.full(60, x_), f)
            out.ravel()[i] = np.interp(-z_, -q[:, 2], q[:, 1])
        return out

    def normale(self, x, f):
        e = 1e-3
        a, b_ = self.pris(x + e, f) - self.pris(x - e, f), self.pris(x, np.minimum(f + e, 1)) - self.pris(x, np.maximum(f - e, 0))
        n = unit(np.cross(a, b_))
        return n * np.where(n[..., 1:2] < 0, -1, 1)


def nappe(q, xs, fs, cote, leve, rng, plis=0.015):
    """Une toile ou un filet posé sur la coque : xs, fs : ses lignes ; cote : 1 devant, -1 derrière."""
    G, F_ = np.meshgrid(xs, fs, indexing='ij')
    N = q.normale(G, F_)
    ph = rng.uniform(0, 6.28, 4)
    P_ = q.pris(G, F_) + N * (leve + plis * (np.sin(5.1 * G + ph[0] + 3 * F_) * np.sin(7.3 * F_ + ph[1]) + 0.6 * np.sin(11 * G + ph[2]) * np.sin(4 * F_ + ph[3])))[..., None]
    return P_ * (1, 1, cote), N * (1, 1, cote)


def hublot_de_bord(b, at, r):
    """Un hublot de laiton vert-de-gris au verre noir, ses huit boulons, tourné vers +z."""
    at = np.asarray(at, float)
    tournage(b, 'laiton', [(r * 0.97, 0.0), (r * 1.33, 0.0), (r * 1.33, 0.016), (r * 1.18, 0.034), (r * 0.97, 0.024)], at, Z, 26, (0.66, 0.76, 0.74))
    tournage(b, 'lisse', [(0, 0.010), (r, 0.007)], at, Z, 24, SOMBRE)
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        rivet(b, at + (r * 1.24 * math.cos(a), r * 1.24 * math.sin(a), 0.026), Z, r * 0.075, 'laiton', (0.56, 0.66, 0.64), 0.5, 7)
    return b


def planches_repeintes(b, m, haut, rng, tons, bas=0.0, board=0.19, epais=0.045):
    """Un mur de planches de récupération : chacune garde la couleur du bateau d'où elle vient. tons : [(matière, teinte, part)]."""
    part = np.array([q[2] for q in tons], float)
    s = 0.0
    while s < m.long - 1e-3:
        w = min(board * rng.uniform(0.75, 1.35) * int(rng.integers(1, 3)), m.long - s)
        w = m.long - s if m.long - s - w < 0.09 else w
        mat, ton, _ = tons[rng.choice(len(tons), p=part / part.sum())]
        Ch.boarding(b, m.at, m.n, haut, s + w, m.trous, mat, ton, board, epais, 0.008, rng, lambda q: bas, 0.05, False, 0.012, s, 0.10)
        s += w


def naufrage(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    q = Coque()
    DE, BL, SA, RO, GR = np.array((0.95, 0.97, 0.97)), np.array((0.97, 0.98, 0.95)), np.array((0.47, 0.64, 0.66)), np.array((0.66, 0.38, 0.33)), np.array((0.78, 0.81, 0.83))
    av, dr, ar, ga = c.murs
    sp, sf = av.s(PORTE, 0), av.s(FENETRE, 0)

    def oeil(leaf, w, h):
        hublot_de_bord(leaf, (w / 2, h * 0.70, 0.050), 0.17)
    porte_de_guingois(b, av, sp, L_PORTE, H_PORTE, rng, ('blanc', SA * 1.35), ('bois', DE), 0.17, 44, -3.0, 'z', ((0.50, 0.42, 0.38), 'droit'), 0.20, 0.07, ('bois', DE * 0.6), 0.16, oeil)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        fenetre(b, m, s, 1.10, 1.0, 0.70, rng, ('blanc', BL), 0.17, 0.11, 0.07, (1, 1), mur_=('bois', DE * 0.6), linteau=0.03, vb=v, verre=SOMBRE)
    # --- les murs : planches d'épaves, chacune de sa couleur ; un tronçon de mât à chaque angle
    tons = [('bois', DE, 0.40), ('bois', DE * 0.82, 0.18), ('blanc', BL, 0.16), ('blanc', SA, 0.17), ('blanc', RO, 0.09)]
    sous = lambda x, z: min(float(q.dessus(np.clip(x, -A - 0.05, A), z)), float(q.dessus(np.clip(x + 0.12, -A, A), z))) - 0.09
    for m in c.murs:
        moellons(b, m.decale(0.07), 0, 0.26, rng, (0.50, 0.28), GR, profond=(0.03, 0.13), mousse=0.12)
        planches_repeintes(b, m, (lambda s, m=m: sous(m.at(s, 0)[0], m.at(s, 0)[2])) if m.pignon else (lambda s, m=m: min(H + 0.04, sous(m.at(s, 0)[0], abs(m.at(s, 0)[2]) + 0.05))), rng, tons, 0.20)
        for y in (0.42, H - 0.16):
            planche(b, 'bois', m.at(0.0, y, 0.055), m.at(m.long, y, 0.055), 0.13, 0.05, m.n, tints(rng, DE * 0.95, 0.05), 0.010, rng) if (m is not av or y > 2) else None
    for sg in (-1, 1):
        for sz in (-1, 1):
            o = np.array((sg * (A + 0.03), 0, sz * (Z0 + 0.03)))
            fin = min(H, float(q.dessus(A - 0.05, Z0 + 0.12)) - 0.10) if sg > 0 else float(q.bord(-A)) - 0.03
            tube(b, 'bois', [o, o + UP * fin / 2 + rng.normal(0, 0.01, 3), o + UP * fin], (0.150, 0.138, 0.128), 12, tint=tints(rng, DE * 0.96, 0.04), rng=rng)
            for y in (0.62, 1.95):
                ligature(b, o + UP * y, Y, 0.145, 0.16, 0.013)
    # --- la coque retournée
    ROUX, NOIR_ = np.array((0.60, 0.40, 0.35)), np.array((0.42, 0.45, 0.48))
    vir = 15
    teintes = [SA * 0.98, SA, BL * 0.94] + [ROUX * (0.92 + 0.05 * (k % 3)) for k in range(vir - 5)] + [NOIR_ * 1.2, NOIR_ * 1.1]
    bordage_de_toit(t, q.point, vir, teintes, rng)
    for sg in (1, -1):                                                                             # le plat-bord, sa lisse
        x = q.xg + (q.xd - q.xg) * np.linspace(0, 1, 26) ** 1.4
        L = q.pris(x, np.zeros(26)) * (1, 1, sg)
        tube(t, 'blanc', L + (0, 0.02, 0), 0.062, 8, flat=0.8, up=UP, tint=BL * 0.90, rng=rng)
    x = q.xg + (q.xd - q.xg) * np.linspace(0, 1, 30) ** 1.3
    K = np.stack([x, q.quille(x), 0 * x], 1)
    for i in range(29):                                                                            # la quille, l'étrave
        poutre(t, 'bois', K[i] + UP * 0.05, K[i + 1] + UP * 0.05, 0.13, 0.22, Z, DE * 0.92, 0.012, rng, caps=i in (0, 28))
    # le tableau arrière, au pignon : planches couchées, deux hublots, une baleine peinte
    ta = Mur((q.xd - 0.05, 0, q.ze), (q.xd - 0.05, 0, -q.ze), 5)
    bout = q.pris(np.full(80, q.xd), np.linspace(0, 1, 80))
    demi = lambda y: float(np.interp(y, bout[:, 1], bout[:, 2]))
    Ch.siding(t, ta.at, ta.n, lambda y: (q.ze - demi(y) + 0.01, q.ze + demi(y) - 0.01), float(bout[-1, 1]) - 0.03, (), 'blanc', SA * 1.02, 0.17, rng, 0.020, 2.10, 0.09)
    for sg in (1, -1):                                                                             # sa moulure blanche
        i = np.arange(0, 80, 6)
        for a_, z_ in zip(bout[i[:-1]], bout[i[1:]]):
            poutre(t, 'blanc', a_ * (1, 1, sg) + X * 0.0, z_ * (1, 1, sg) + X * 0.0, 0.13, 0.12, X, BL * 0.92, 0.012, rng, caps=False)
    poutre(t, 'blanc', ta.at(0.10, 2.13, 0.02), ta.at(2 * q.ze - 0.10, 2.13, 0.02), 0.17, 0.12, ta.n, BL * 0.92, 0.014, rng)
    frise(t, 3, 'vagues', ta.at(0.35, 2.13, 0.082), ta.at(2 * q.ze - 0.35, 2.13, 0.082), ta.n, 0.12, SA * 0.9)
    for sg in (-1, 1):
        o = Bag()
        hublot_de_bord(o, (0, 0, 0), 0.21)
        t.merge(o, ta.at(q.ze + sg * 1.18, 2.92, 0.045), matrix=plat(ta))
    silhouette(t, 'blanc', 'cachalot', ta.at(q.ze - 0.03, 3.36, 0.055), ta.d, UP, 1.30, 0.028, BL * 0.98)
    etoile(t, ta.at(q.ze + 0.02, 4.30, 0.05), 0.17, 10, ta.n, (0.72, 0.48, 0.38))
    # --- la voile qui bouche le trou, clouée et cordée ; le filet et ses flotteurs
    P_, _ = nappe(q, np.linspace(-2.25, 0.35, 22), np.linspace(0.30, 0.985, 16), 1, 0.075, rng, 0.020)
    toile(t, P_, 'toile', (0.90, 0.88, 0.82))
    for ligne in (P_[0], P_[-1], P_[:, 0], P_[:, -1]):
        cord(t, ligne, 0.016, 5, 0.92)
    for g0, g1, f0, f1, ton in ((-1.75, -1.10, 0.45, 0.66, (0.50, 0.60, 0.66)), (-0.62, -0.10, 0.62, 0.86, (0.72, 0.47, 0.41))):
        R, _ = nappe(q, np.linspace(g0, g1, 7), np.linspace(f0, f1, 6), 1, 0.110, rng, 0.012)
        toile(t, R, 'toile', ton)
        for ligne in (R[0], R[-1], R[:, 0], R[:, -1]):
            for i in range(len(ligne) - 1):                                                        # les gros points
                m_ = (ligne[i] + ligne[i + 1]) / 2
                tube(t, 'corde', [m_ - (0, 0.028, 0), m_ + (0, 0.028, 0)], 0.006, 4, tint=0.9)
    P_, N_ = nappe(q, np.linspace(1.05, 3.05, 18), np.linspace(-0.02, 0.80, 14), 1, 0.050, rng, 0.018)
    filet_jete(t, P_, (0.50, 0.58, 0.54), rng=rng)
    for i, j in ((3, 0), (9, 0), (15, 0), (6, 5), (13, 7)):
        o = P_[i, j] + (0, -0.10 if j == 0 else 0.03, 0.06)
        boule(t, 'verre', o, 0.105, ((0.42, 0.66, 0.60), (0.50, 0.68, 0.72), (0.62, 0.70, 0.46))[i % 3], 14, 10)
        for a in (0, 60, 120):
            anneau(t, 'corde', o, turn(a) @ X, 0.108, 0.006, 0.9, 16, 4)
    # --- deux amarres par-dessus la coque, lestées de pierres
    for x_ in (-2.62, 1.44):
        f_ = np.concatenate([np.linspace(-0.0, 1, 16)])
        d_, n_ = q.pris(np.full(16, x_), f_), q.normale(np.full(16, x_), f_)
        L = np.vstack([(d_ + n_ * 0.045), ((d_ + n_ * 0.045) * (1, 1, -1))[::-1]])
        cord(t, L, 0.022, 6, 0.90)
        for sg in (1, -1):
            o = L[0] if sg > 0 else L[-1]
            fin = o + (0.02, -0.72 if x_ < 0 or sg < 0 else -0.46, 0.06 * sg)
            cord(t, [o, o + (0, -0.20, 0.05 * sg), fin], 0.022, 6, 0.90)
            boulder(t, fin - UP * 0.13, (0.25, 0.31, 0.22), int(rng.integers(99)), 2, 'roc', tints(rng, GR, 0.10), rough=0.06)
            for w in (0, 90):
                anneau(t, 'corde', fin - UP * 0.13, turn(w) @ X, 0.150, 0.011, 0.9, 18, 5)
    # --- l'étrave et sa figure de proue recollée à l'endroit
    sculpture(t, 'hippocampe', 'blanc', (q.xg - 0.20, 2.22, 0), -X, unit((-0.10, 1, 0)), tint=BL * 0.97, triangles=7000, taille=9.6, grain=1.4, creux=0.68)
    # --- derrière : le mât de fortune, sa vigie, un pavillon en loques
    bas, tete = np.array((1.75, 0, -Z0 - 0.62)), np.array((2.42, 7.05, -Z0 - 0.88))
    dm_ = unit(tete - bas)
    tube(b, 'bois', [bas - UP * 0.1, (bas + tete) / 2 + (0.03, 0, 0), tete], (0.150, 0.125, 0.075), 12, tint=DE * 0.98, rng=rng)
    b.merge(tonneau(0.40, 0.72, 16, 'bois', DE * 0.95, 'corde', rng, False), bas + dm_ * 5.05, matrix=turn(0, -2, -5.5))
    for k in range(7):                                                                             # les taquets pour y monter
        o = bas + dm_ * (0.9 + 0.62 * k)
        s_ = 1 if k % 2 else -1
        poutre(b, 'bois', o, o + X * 0.32 * s_ + UP * 0.02, 0.06, 0.05, UP, tints(rng, DE, 0.06), 0.008, rng)
    vg = bas + dm_ * 6.15
    tube(b, 'bois', [vg - X * 0.95 - UP * 0.12, vg, vg + X * 0.55 + UP * 0.10], (0.035, 0.050, 0.030), 8, tint=DE * 0.92, rng=rng)
    for k in range(5):                                                                             # des lambeaux de voile
        o = vg - X * (0.85 - 0.30 * k) - UP * (0.10 - 0.05 * k)
        l = rng.uniform(0.45, 1.05)
        U_, V_ = np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 9), indexing='ij')
        w = 0.24 * (1 - 0.65 * V_ ** 1.6)
        R = o + np.stack([(U_ - 0.5) * w + 0.16 * V_ ** 1.5, -V_ * l, 0.08 * np.sin(5 * V_ + k) * V_ + 0.10 * V_], -1)
        toile(b, R, 'toile', tints(rng, (0.82, 0.80, 0.74), 0.05))
    fanion(b, tete + UP * 0.02 - dm_ * 0.10, (1, 0, 0.25), 1.05, 0.52, 3, None, rng, 'toile', (0.70, 0.42, 0.36))
    # --- autour : ancre, rames, casiers, bouées ; les jours comptés près de la porte
    ancre(b, (2.02, 0.02, Z0 + 0.56), 1.62, rng, (38, -12, 4), (0.58, 0.50, 0.46))
    for x_, w in ((2.62, 0.10), (2.82, 0.02)):
        aviron(b, (x_ + 0.05, 2.02, Z0 + 0.16), (x_ - w, 0.02, Z0 + 0.55), rng, 'bois', DE, (0.36, 0.14, 0.11) if w > 0.05 else (0.24, 0.35, 0.36))
    nasse(b, (-2.35, 0.0, Z0 + 0.62), 0.86, 0.27, rng, 14)
    nasse(b, (-2.42, 0.34, Z0 + 0.58), 0.80, 0.25, rng, -8)
    nasse(b, (-1.30, 0.0, Z0 + 0.74), 0.82, 0.26, rng, 48)
    for x_, y_, ton in ((-2.55, 2.00, RO), (-2.30, 1.90, BL), (-2.42, 1.62, SA)):
        o = av.at(av.s(x_, 0), y_, 0.13)
        bouee(b, o - UP * 0.36, 0.105, 0.32, (ton * 1.1, BL))
        cord(b, [o, o - UP * 0.02 - Z * 0.02, av.at(av.s(x_, 0), 2.22, 0.06)], 0.009, 5, 0.9)
    for k in range(3):                                                                             # la planche blanche où il a compté les jours
        y0, d = 1.02 + 0.25 * k, rng.uniform(-0.012, 0.012, 2)
        planche(b, 'blanc', av.at(av.s(-0.84, 0) + d[0], y0, 0.075), av.at(av.s(-0.24, 0) + d[1], y0 + 0.012, 0.075), 0.242, 0.030, av.n, tints(rng, BL, 0.05), 0.008, rng)
    for j in range(4):
        for i in range(2):
            s_, y0 = av.s(-0.77 + 0.27 * i, 0), 1.62 - 0.185 * j
            griffes(b, av, s_, y0, 0.125, rng, 4 if (i, j) != (1, 3) else 2, (0.12, 0.12, 0.13), 0.042, 0.05, 0.094)
            if (i, j) != (1, 3):
                o = av.at(np.array((s_ - 0.030, s_ + 0.160)), np.array((y0 - 0.095, y0 - 0.030)), np.full(2, 0.098))
                d = unit(np.cross(Z, o[1] - o[0])) * 0.006
                quad(b, 'chene', o[0] - d, o[0] + d, o[1] + d, o[1] - d, (0.12, 0.12, 0.13), two=True)
    banc(b, (-3.55, 0, 3.55), (-2.55, 0, 4.55), rng, DE, 0.42, 0.34)
    for x_, z_, l, w in ((3.9, 3.6, 1.7, 25), (4.1, 4.15, 1.2, 50)):                                # du bois flotté
        d = np.array((math.cos(math.radians(w)), 0, -math.sin(math.radians(w)))) * l / 2
        o = np.array((x_, 0.08, z_))
        tube(b, 'bois', [o - d, o - d * 0.3 + UP * 0.05, o + d * 0.4, o + d + UP * 0.16], (0.05, 0.105, 0.09, 0.03), 9, tint=tints(rng, DE * 1.08, 0.04), rng=rng, bump=0.10)
    for x_, z_ in ((0.55, 3.6), (0.95, 4.35), (0.15, 5.0)):
        boulder(b, (x_, 0.02, z_), (0.62, 0.12, 0.44), int(rng.integers(99)), 2, 'roc', tints(rng, GR, 0.08), rough=0.05)
    herbes_au_pied(b, c, rng, 120, (6, 7, 6, 6), (0.32, 0.70), (0.92, 0.94, 0.78), [(PORTE, Z0 + 0.5, 0.95)], 0.40)
    dedans(b, c, rng, murs=(0.34, 0.33, 0.30), plancher=('bois', DE * 0.8), haut=H - 0.1, lueur=None)
    n = enneiger(e, q.dessus, 3.25, Z0 + 0.40, rng, 0.20)
    for m, s in ((av, sf), (dr, dr.long / 2)):
        bonnet(n, m.at(s, 1.08, 0.12), np.abs(m.d) * 1.15 + np.abs(m.n) * 0.17 + UP * 0.12, rng)


def bordage_de_toit(b, S, virures, teintes, rng, haut=9.0):
    """Une coque la quille en l'air : bordage() la dessine à l'endroit, puis on la retourne."""
    o = Bag()
    bordage(o, 'blanc', lambda t, f: S(t, f) * (1, -1, 1) + (0, haut, 0), virures, teintes, rng, 26, 0.022, 1.5, (0.50, 0.48, 0.44))
    for mat, parts in o.mats.items():
        for v, f, uv, c, n in parts:
            b.add(mat, v * (1, -1, 1) + (0, haut, 0), f[:, ::-1], uv, c, n * (1, -1, 1))


CHOIX = {'numero': 111, 'element': "Le chalet abandonné", 'boite': (W + 0.9, 4.7, D + 0.9), 'choix': {
    1: {'titre': "Le chalet du trappeur", 'texte': "rondins gris, toit d'herbe où pousse un bouleau, cheminée écroulée, peaux, pièges et raquettes", 'fait': trappeur},
    2: {'titre': "Le rendez-vous de chasse", 'texte': "pans de bois, enduit qui tombe, tuiles envolées, porche au cerf, lierre et rosiers", 'fait': chasse},
    3: {'titre': "La cabane du naufragé", 'texte': "une barque retournée pour toit, murs en planches d'épaves, voile rapiécée, hippocampe de proue, les jours comptés sur une planche", 'fait': naufrage}}}


def rang(scene=2, haut=2.35, demi=4.55, detail=((A, 3.0, 0.0), 1.75, 62), porche=2.05, look=(0.55, 1.35, Z0 + 0.5), gens=(('fisher', 1.55, 5.2, -150, 2, ''),), **k):
    vue = {'scene': scene, 'creux': [-A, A, -Z0, Z0], 'look': [0.0, haut, 0.2], 'lentille': 28, 'sans': ['neige'], **k}
    gens = [list(q) for q in gens]
    return [(940, [{**vue, 'cap': 28, 'plongee': 7, 'half': demi, 'large': 1.28, 'gens': gens}, {**vue, 'cap': -146, 'plongee': 12, 'half': demi, 'large': 0.98}]),
            (640, [{**vue, 'look': list(look), 'half': porche, 'cap': 14, 'plongee': 3, 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 6, 'large': 0.95},
                   {**vue, 'sans': ['semis'], 'nuit': 1, 'clarte': 2.1, 'cap': 24, 'plongee': 8, 'half': demi, 'large': 1.2}])]


VUES = {'groupe_haut': 520, 'jeu': {'decor': 'maison:cabin', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, 2.75, 5.0, detail=((A, 3.2, 0.0), 2.0, 58))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
