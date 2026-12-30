"""Le château du milieu de l'île, pour le jeu : la citadelle des corbeaux (109.1) et son trône (110.1), en morceaux que
src/view/castle_works.gd assemble sur le plan de la simulation (town_catalog.gd CITADEL, throne_hall.gd).
python forteresse.py <dossier> [chateau_mur chateau_porte …] [brouillon]
Dehors est vers +z ; chaque morceau a son origine au milieu de sa boîte, au sol (ceux de la salle : au milieu de la salle)."""
import os
import sys

from e109_chateau import *  # noqa: F401,F403
import de_loin
import e110_trone
from ouvrages import Ouvrage, ecrire
from plan_de_maison import nappe

de_loin.ACTIF = True

TRAVEE = 24.0                                                                                                      # un mur du jeu (48 m) en compte deux
DEMI = 2.0                                                                                                         # demi-épaisseur de l'enceinte
PORTE = dict(demi=2.95, large=6.4, haut=8.0, arc=4.7)                                                              # le passage entre les deux tours
SALLE = dict(dehors=22.0, dedans=18.0, haut=11.0, large=7.0, porte=7.0, arc=4.6)                                    # throne_hall.gd
BANDE = 0.95                                                                                                       # l'épaisseur des arcs ; derrière, le plafond est droit : les battants s'y rangent
SOUS_ARC = 0.05                                                                                                    # le plafond passe d'autant au-dessus des battants
SOL = 12.0                                                                                                         # la salle est pavée de neuf carrés
VANTAIL = 0.50                                                                                                     # épaisseur d'un battant
BANNIERES = 9.0                                                                                                    # leur place le long d'un mur de la salle


def pierres(e):
    """La pierre de la planche ; ses socles débordent moins : le joueur s'arrête à la boîte de la simulation."""
    e.finesse = 230
    return Corbeaux(e.rng, 0.22, (0.03, 0.14))


def etendard(b, m, s, y, large, haut, rng, avance):
    banniere(b, m, s, y, large, haut, rng, 1, 'corbeau', SANG, Corbeaux.AG, (0.70, 0.72, 0.80), 'queue', avance, frise_=('runes', (0.86,)), pommes=('forge', FER_CLAIR), taille=0.74)


def parapet(b, noir, m, x0, x1, z, haut, sens, saillie=0.62):
    """Le haut d'un mur : ses corbeaux de pierre, sa tablette, les crocs."""
    rng = noir.rng
    modillons(b, m, haut - 2.5, 0.95, 0.64, rng, 1.0, 0.30, tint=noir.TR)
    g = m.decale(saillie)
    moulure(b, g, haut - 1.7, 0.28, 0.13, rng, 'tore', tint=noir.TR)
    noir.pierre(b, g, haut - 1.45, haut)
    creneaux(b, x0, x1, z + sens * saillie, haut, sens, rng, 'taille', noir.PI, 'croc', 2.0, 1.05, 0.55, 0.58, noir.CR, noir.PIQ)


def nervures(b, noir, m, places, haut, saillie=0.62, large=1.1):
    for s in places:
        pilastre(b, m, s, large, 0.0, haut, saillie, noir.rng, 'taille', noir.PI * 1.10, fin=1.2, chute=saillie * 0.3)


# --- L'enceinte ------------------------------------------------------------------------------------------------------------

def mur(e):
    """Une demi-longueur d'enceinte : quatre travées, une fenêtre de braise ou une bannière dans chacune."""
    b, noir, rng = e.partie('corps'), pierres(e), e.rng
    x = TRAVEE / 2
    m, q = Mur((-x, 0, DEMI), (x, 0, DEMI), 11), Mur((x, 0, -DEMI), (-x, 0, -DEMI), 11)
    noir.roche(b, m.decale(0.16), 2.3)
    noir.pierre(b, m, 1.8, 9.4)
    noir.roche(b, q.decale(0.08), 1.2)
    noir.pierre(b, q, 0.9, 10.4)
    parapet(b, noir, m, -x, x, DEMI, 11.0, 1)
    moulure(b, q, 10.35, 0.34, 0.26, rng, 'corniche', tint=noir.TR, pas=1.3)
    noir.pierre(b, q.decale(0.10), 10.6, 11.0)
    creneaux(b, -x, x, -DEMI - 0.10, 11.0, -1, rng, 'taille', noir.PI, 'carre', 2.0, 0.60, 0.45, 0.58, noir.TR)
    dallage(b, -x, x, DEMI + 0.62, -DEMI - 0.10, 11.0, rng, 'taille', noir.PI * 0.95, (1.1, 0.95))
    nervures(b, noir, m, (0.6, 6, 12, 18), 7.4, 0.70)
    nervures(b, noir, q, (6, 12, 18, 23.4), 8.6, 0.42)
    for k, s in enumerate((3, 9, 15, 21)):
        if k % 2 == 0:
            baie_ardente(b, m, s, 4.6, 0.80, 2.5, rng, 'taille', noir.TR, 0.02, None, 0.24, 0.16)
        else:
            etendard(b, m, s, 8.1, 1.9, 5.4, rng, 0.30)
    etendard(b, q, 15, 8.4, 1.9, 5.4, rng, 0.24)


def tour_d_angle(e):
    """Dehors : le coin entre +x et +z. Les murs partent vers -x et vers -z."""
    b, noir = e.partie('corps'), pierres(e)
    noir.tour(b, (0, 0), RC, HC, TC, [(45, 5.6, 1.05, 3.2), (15, 13.0, 1.05, 3.2), (75, 13.0, 1.05, 3.2), (225, 5.6, 1.05, 3.2), (225, 13.0, 1.05, 3.2)], 18, 8, 4, champ=SANG, long=3.4)


# --- Les portes ------------------------------------------------------------------------------------------------------------

def _arcade(b, noir, z, sens, demi, haut, large, passe, fleche, bande=BANDE, double=True):
    """Un bout de passage : le mur percé d'une ogive entre -demi et demi, son arc, et le peu de voûte derrière lui."""
    rng, arc = noir.rng, Ogive(fleche)
    f = Mur((-demi * sens, 0, z), (demi * sens, 0, z), haut + 1)
    f.percer(demi - large / 2, demi + large / 2, 0, passe)
    noir.pierre(b, f, 0, haut)
    tympan(b, f, demi - large / 2, large, 0.0, arc_plein(large, passe, arc), passe, 'taille', noir.PI, 0.0, rng, 24)
    voussoirs(b, f, demi, 0, large, passe, arc, 0.52, 0.26, rng, 'taille', noir.TR, 26)
    if double:
        voussoirs(b, f, demi, 0, large + 1.04, passe + 0.58, Ogive(fleche + 0.6), 0.40, 0.13, rng, 'taille', noir.PI * 1.2, 28)
    passage(b, max(z, z - sens * bande), min(z, z - sens * bande), large, passe, arc, rng, 'taille', noir.PI, 2, noir.TR)
    dos = Mur((demi * sens, 0, z - sens * bande), (-demi * sens, 0, z - sens * bande), haut)                            # l'envers de l'arc, vu du passage
    tympan(b, dos, demi - large / 2, large, 0.0, arc_plein(large, passe, arc), passe + SOUS_ARC, 'taille', noir.PI * 0.8, 0.0, rng, 24)
    return f


def _couloir(b, noir, z0, z1, large, haut):
    """Entre deux arcs : deux murs droits et un plafond de poutres, assez haut pour les battants ouverts."""
    rng = noir.rng
    for sg in (-1, 1):
        x = sg * large / 2
        noir.pierre(b, Mur((x, 0, z0), (x, 0, z1), haut) if sg < 0 else Mur((x, 0, z1), (x, 0, z0), haut), 0, haut)
    bois = np.asarray(FUME) * 1.3
    P = np.array((((-large / 2, haut, z0), (-large / 2, haut, z1)), ((large / 2, haut, z0), (large / 2, haut, z1))), float)
    nappe(b, 'chene', P, P[..., (0, 2)] / 1.2, np.broadcast_to(bois, P.shape), unit(np.array((0.0, -1.0, 0.5))))
    n = max(2, int(abs(z0 - z1) / 0.8))
    for z in np.linspace(z0 - 0.3, z1 + 0.3, n):
        poutre(b, 'chene', (-large / 2, haut - 0.005, z), (large / 2, haut - 0.005, z), 0.24, 0.05, UP, tints(rng, bois, 0.05), 0.02, rng)


def porte_du_chateau(e):
    b, noir, rng = e.partie('corps'), pierres(e), e.rng
    z, w, h = PORTE['demi'], PORTE['large'], PORTE['haut']
    for sg in (-1, 1):
        baies = [(sg * 45, 5.0, 0.85, 2.5), (sg * 45, 11.2, 0.85, 2.5), (-sg * 40, 11.2, 0.85, 2.5), (180 - sg * 20, 5.0, 0.85, 2.5), (180 - sg * 20, 11.2, 0.85, 2.5)]
        noir.tour(b, (sg * XP, 0), RP, HP, TP, baies, 11, 8, 4, champ=SANG)
        etendard(b, MurRond((sg * XP, 0), RP, HP).plat(0, 3.0), 1.5, 14.0, 1.9, 6.8, rng, 0.62)
    demi = 5.0
    for sens in (1, -1):
        f = _arcade(b, noir, sens * z, sens, demi, 12.8, w, h, PORTE['arc'], double=sens > 0)
        for x in (-1.75, 0, 1.75):
            baie_ardente(b, f, demi + x, 9.35, 0.85, 1.95, rng, 'taille', noir.TR, 0.02, None, 0.20, 0.14)
        modillons(b, f, 12.0, 0.85, 0.62, rng, 0.82, 0.28, tint=noir.TR)
        g = f.decale(0.60)
        noir.pierre(b, g, 12.8, 14.6)
        moulure(b, g, 12.62, 0.30, 0.14, rng, 'tore', tint=noir.TR)
        moulure(b, g, 14.45, 0.26, 0.18, rng, 'bandeau', tint=noir.TR)
    dallage(b, -demi, demi, z + 0.6, -z - 0.6, 14.68, rng, 'taille', noir.PI * 0.95, (1.0, 0.9))
    _couloir(b, noir, z - BANDE, -z + BANDE, w, h + SOUS_ARC)
    herse(b, z - BANDE / 2, w, h, Ogive(PORTE['arc']), rng, 1.35)
    noir.couronnement(b, z - 0.7)


def _battant(e, large, haut, gauche):
    """Un battant de chêne ferré, gonds en x = 0, contre lui les deux faces de même : l'une se voit fermé, l'autre ouvert. Il s'épaissit vers
    +z seulement : ouvert, il longe le mur du passage sans y entrer."""
    b, rng = e.partie('corps'), e.rng
    e.finesse = 260
    sg = 1 if gauche else -1
    bois, fer = np.asarray(FUME) * 1.45, ('forge', FER_CLAIR)
    w, h = large - 0.03, haut - 0.05
    n = int(round(w / 0.36))
    for i in range(n):
        block(b, 'chene', (sg * (0.015 + w * (i + 0.5) / n), 0.03 + h / 2, VANTAIL / 2), (w / n - 0.012, h, VANTAIL - 0.16), tints(rng, bois, 0.10, 0.02), None, 0.016, 0.003, rng, 0.3)
    for y in np.linspace(0.9, h - 0.9, 4):
        for z in (0.045, VANTAIL - 0.045):
            block(b, fer[0], (sg * (0.015 + w / 2), y, z), (w, 0.30, 0.07), tints(rng, fer[1], 0.04), None, 0.012, 0.003, rng, 0.2)
            for i in range(n):
                rivet(b, (sg * (0.015 + w * (i + 0.5) / n), y, z + (0.035 if z > 0.2 else -0.035)), Z if z > 0.2 else -Z, 0.055, fer[0], np.asarray(FER_CLAIR) * 1.25, 0.6, 7)
    for x in (0.10, w - 0.07):                                                                                        # les chants, bardés de fer
        block(b, fer[0], (sg * (0.015 + x), 0.03 + h / 2, VANTAIL / 2), (0.14, h, VANTAIL - 0.10), tints(rng, np.asarray(FER) * 1.1, 0.04), None, 0.014, 0.003, rng, 0.2)
    for z in (0.02, VANTAIL - 0.02):                                                                                  # l'anneau
        s = 1 if z > 0.2 else -1
        at = np.array((sg * (w - 0.45), h * 0.40, z))
        rivet(b, at, Z * s, 0.11, fer[0], fer[1], 0.6, 9)
        anneau(b, fer[0], at - UP * 0.20 + Z * s * 0.0, Z, 0.20, 0.028, fer[1], 20, 6)


# --- La salle du trône -----------------------------------------------------------------------------------------------------

def _dedans(b, noir, x0, x1, places):
    """La face de dedans d'un mur de la salle, vers -z : ses pierres, ses nervures, sa corniche."""
    d, h, rng = SALLE['dedans'], SALLE['haut'], noir.rng
    q = Mur((x1, 0, d), (x0, 0, d), h)
    noir.pierre(b, q, 0.0, 10.3)
    moulure(b, q, 0.0, 0.42, 0.12, rng, 'bandeau', tint=noir.BAS * 1.1, pas=1.3)
    nervures(b, noir, q, [x1 - x for x in places if x0 < x < x1], 8.8, 0.32, 0.9)
    moulure(b, q, 10.25, 0.34, 0.26, rng, 'corniche', tint=noir.TR, pas=1.3)
    noir.pierre(b, q.decale(0.10), 10.5, h)
    return q


def _dessus(b, noir, coin=True):
    """Le chemin en haut du mur ; il s'arrête à son premier coin : le mur voisin le reprend."""
    o, d, h = SALLE['dehors'], SALLE['dedans'], SALLE['haut']
    dallage(b, -d, o, o + 0.6, d - 0.10, h, noir.rng, 'taille', noir.PI * 0.95, (1.3, 1.15))
    creneaux(b, -d, d, d - 0.10, h, -1, noir.rng, 'taille', noir.PI, 'carre', 2.0, 0.60, 0.45, 0.58, noir.TR)


def mur_de_la_salle(e):
    b, noir, rng = e.partie('corps'), pierres(e), e.rng
    o, d, h = SALLE['dehors'], SALLE['dedans'], SALLE['haut']
    m = Mur((-o, 0, o), (o, 0, o), h)
    noir.roche(b, m.decale(0.14), 2.2)
    noir.pierre(b, m, 1.8, 9.5)
    parapet(b, noir, m, -18.4, 18.4, o, h, 1, 0.60)
    nervures(b, noir, m, [o + x for x in (-15, -9, -3, 3, 9, 15)], 7.6, 0.66)
    for x in (-12, 12):
        etendard(b, m, o + x, 8.4, 2.0, 5.7, rng, 0.34)
    q = _dedans(b, noir, -d, d, (-13.5, -4.5, 4.5, 13.5))
    for x in (-BANNIERES, BANNIERES):
        etendard(b, q, d - x, 8.8, 2.0, 5.4, rng, 0.20)
    _dessus(b, noir)


def porte_de_la_salle(e):
    b, noir, rng = e.partie('corps'), pierres(e), e.rng
    o, d, h, w, p = (SALLE[k] for k in ('dehors', 'dedans', 'haut', 'large', 'porte'))
    demi, passe = o, p
    f = _arcade(b, noir, o, 1, demi, 9.6, w, passe, SALLE['arc'])
    for sg in (-1, 1):
        x0, x1 = sorted((sg * (w / 2 + 1.0), sg * o))
        noir.roche(b, Mur((x0, 0, o + 0.14), (x1, 0, o + 0.14), h), 2.0)
        for x in (6.4, 11.6, 16.6):
            pilastre(b, f, o + sg * x, 1.2, 0.0, 7.6, 0.66, rng, 'taille', noir.PI * 1.1, fin=1.1)
        for x in (9.0, 14.1):
            etendard(b, f, o + sg * x, 8.4, 2.0, 5.7, rng, 0.34)
        q = np.array((sg * 5.2, 4.4, o + 0.8))
        tube(b, 'forge', [q - Z * 0.8, q - Z * 0.3 + UP * 0.5, q + UP * 0.2], 0.05, 6, 9, tint=FER)
        b.merge(lanterne(1, 2.6, rng), q + UP * 0.18)
    parapet(b, noir, Mur((-o, 0, o), (o, 0, o), h), -18.4, 18.4, o, h, 1, 0.60)
    _couloir(b, noir, o - BANDE, d, w, passe + SOUS_ARC)
    for x0, x1 in ((-d, -w / 2), (w / 2, d)):
        _dedans(b, noir, x0, x1, (-13.5, -6.2, 6.2, 13.5))
    q = Mur((w / 2, 0, d), (-w / 2, 0, d), h)                                                                          # au-dessus de la porte, dedans
    noir.pierre(b, q, passe + 0.6, 10.3)
    block(b, 'taille', (0, passe + 0.33, d - 0.02), (w + 1.2, 0.60, 0.40), tints(rng, noir.TR, 0.04), None, 0.05, 0.008, rng, 0.2)
    for sg in (-1, 1):
        pilastre(b, Mur((d, 0, d), (-d, 0, d), h), d + sg * (w / 2 + 0.36), 0.62, 0.0, passe + 0.03, 0.18, rng, 'taille', noir.TR * 0.95)
    moulure(b, q, 10.25, 0.34, 0.26, rng, 'corniche', tint=noir.TR, pas=1.3)
    noir.pierre(b, q.decale(0.10), 10.5, h)
    _dessus(b, noir)


def tour_de_la_salle(e):
    """Dehors : vers +z (l'assemblage la tourne vers son coin)."""
    b, noir = e.partie('corps'), pierres(e)
    noir.tour(b, (0, 0), RS, HS, TS, [(a, y, 0.95, 2.8) for a in (0, 50, -50) for y in ((4.0, 13.0) if a == 0 else (13.0,))] + [(180, 14.0, 0.9, 2.6)], 12, 8, 4, champ=SANG, long=2.8)


def sol_de_la_salle(e):
    b, rng = e.partie('corps'), e.rng
    e.finesse = 230
    dallage(b, -SOL / 2, SOL / 2, SOL / 2, -SOL / 2, 0.012, rng, 'taille', Corbeaux.PI * 0.95, (1.5, 1.2))


# --- Le reste --------------------------------------------------------------------------------------------------------------

def donjon(e):
    b, noir = e.partie('corps'), pierres(e)
    sac = Bag()
    noir.donjon(sac)
    b.merge(sac, (0, 0, -ZD))


def corbeau(e):
    pierres(e).corbeau(e.partie('corps'), (0, 0, 0), 1)


def trone(e):
    e110_trone.corbeaux(e)
    del e.objects['salle']


MORCEAUX = {'chateau_mur': (mur, 1), 'chateau_tour': (tour_d_angle, 2), 'chateau_porte': (porte_du_chateau, 3),
            'chateau_battant_g': (lambda e: _battant(e, PORTE['large'] / 2, PORTE['haut'], True), 4), 'chateau_battant_d': (lambda e: _battant(e, PORTE['large'] / 2, PORTE['haut'], False), 5),
            'salle_mur': (mur_de_la_salle, 6), 'salle_porte': (porte_de_la_salle, 7), 'salle_tour': (tour_de_la_salle, 8), 'salle_sol': (sol_de_la_salle, 9),
            'salle_battant_g': (lambda e: _battant(e, SALLE['large'] / 2, SALLE['porte'], True), 10), 'salle_battant_d': (lambda e: _battant(e, SALLE['large'] / 2, SALLE['porte'], False), 11),
            'donjon': (donjon, 12), 'corbeau_1': (corbeau, 13), 'trone': (trone, 14)}


if __name__ == '__main__':
    for nom in [q for q in sys.argv[2:] if q != 'brouillon'] or MORCEAUX:
        fait, graine = MORCEAUX[nom]
        e = Ouvrage('maisons-' + nom, 1090 + graine, 1)
        fait(e)
        ecrire(e, os.path.abspath(sys.argv[1]), 'brouillon' in sys.argv)
