"""Les ouvrages des villes, pour le jeu : églises (107), beffrois (141), remparts et portes (108), dans leurs styles choisis.
python ouvrages.py <dossier> [eglise_1 beffroi_2 remparts_2 …] [brouillon]
Les dessins sont ceux des planches ; les remparts y suivent le plan du jeu (src/world/deck_plan.gd : créneaux, escaliers, tours) et sortent
en morceaux que src/view/town_works.gd assemble : le pan de mur, le même coupé pour sa tour, l'escalier, la tour, le pilier, l'arche, le
battant, la courtine."""
import math
import os
import sys
import time
from types import SimpleNamespace

import de_loin
import e107_eglise
import e108_rempart
import e141_beffroi
from plan_de_maison import Bag, Batiment, np

de_loin.ACTIF = True

# Les murs d'une ville : vingt pans autour d'un rayon (deck_plan.gd WALL, island_generator.gd TIERS), selon le style.
RAYON = {1: 52.0, 2: 58.0}
PAN = {k: 2 * r * math.tan(math.pi / 20) + 0.6 for k, r in RAYON.items()}
COURTINE = 1.945                                                                                                   # la courtine la plus courante (3,89 m) en compte deux


def rempart(k):
    """Où e108_rempart.py dresse ses morceaux, assez loin les uns des autres pour les reprendre un à un."""
    demi = PAN[k] / 2
    return SimpleNamespace(
        murs=((-demi, demi), (-50 - demi, -50 - 2.75), (-50 + 2.75, -50 + demi)), tour=100.0, porte=200.0, marches=50.0, jeu=True, avance=0.0, seuil=0.55,
        pas=lambda x0, x1: (x1 - x0) / max(1, int((x1 - x0) / 1.5)), courtines=((0.0, COURTINE),))


# Morceau -> (partie du dessin, d'où à où (x), son origine) : le milieu du pan, de la tour, du pilier, du passage, du battant.
MORCEAUX = {
    'rempart': (('mur',), (-20, 20), (0, 0, 0)),
    'rempart_tour': (('mur',), (-80, -30), (-50, 0, 0)),
    'escalier': (('mur',), (40, 70), (54.0, 0, 0)),
    'tour': (('tour', 'toit', 'vitres'), (80, 120), (100, 0, 0)),
    'pilier': (('porte', 'toit', 'vitres'), (185, 199), (195.2, 0, 0)),
    'arche': (('arche',), (180, 220), (200, 0, 0)),
    'battant': (('battant',), (180, 220), (196.17, 0, -2.9)),
    'courtine': (('courtine',), (-5, 5), (0, 0, 0)),
}
ENTIERS = {'eglise_1': (e107_eglise.bois_debout, 1071), 'eglise_2': (e107_eglise.bourg, 1072),
           'beffroi_1': (e141_beffroi.horloge_noire, 1411), 'beffroi_2': (e141_beffroi.guildes, 1412)}
REMPARTS = {1: e108_rempart.brumes, 2: e108_rempart.bourg}


class Ouvrage(Batiment):
    """Un ouvrage plein : comme une maison (ses formes lointaines, sa clarté), sans dedans."""
    jeu = True

    def __init__(self, nom, graine, famille):
        super().__init__(nom, graine, SimpleNamespace(salles=lambda: []), famille)

    def indoors(self, v, n, k):
        return k


def prendre(sacs, x0, x1, origine):
    """Ce qui, de ces sacs, se dresse entre x0 et x1, ramené à son origine."""
    out = Bag()
    for sac in sacs:
        ici = Bag()
        for mat, parts in sac.mats.items():
            pris = [q for q in parts if x0 < float(q[0][:, 0].mean()) < x1]
            if pris:
                ici.mats[mat] = pris
        for nom in ('lights', 'halos', 'pools', 'flames', 'smokes'):
            setattr(ici, nom, [q for q in getattr(sac, nom) if x0 < q[0] < x1])
        out.merge(ici, -np.asarray(origine, float))
    return out


def ecrire(e, dossier, brouillon):
    t0 = time.time()
    lo, hi = e.boite()
    e.finir(dossier, brouillon)
    print('=== %s %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (e.name, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), flush=True)


def batir(nom, dossier, brouillon=False, seuls=None):
    if nom in ENTIERS:
        fait, graine = ENTIERS[nom]
        e = Ouvrage('maisons-' + nom, graine, int(nom[-1]))
        fait(e)
        return ecrire(e, dossier, brouillon)
    k = int(nom[-1])
    tout = Ouvrage('remparts', 1080 + k, k)
    REMPARTS[k](tout, rempart(k))
    for morceau, (parties, (x0, x1), origine) in MORCEAUX.items():
        e = Ouvrage('maisons-%s_%d' % (morceau, k), 1080 + k, k)
        e.objects['corps'] = prendre([tout.objects[q] for q in parties if q in tout.objects], x0, x1, origine)
        ecrire(e, dossier, brouillon)


if __name__ == '__main__':
    for q in [q for q in sys.argv[2:] if q != 'brouillon'] or [*ENTIERS, 'remparts_1', 'remparts_2']:
        batir(q, os.path.abspath(sys.argv[1]), 'brouillon' in sys.argv)
