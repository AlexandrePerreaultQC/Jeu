"""Les lieux à ciel ouvert (113 à 118) pour le jeu : les modèles des planches, sans le coffre, que le jeu dessine lui-même, et posés à la
hauteur du sol des règles. python lieux.py <dossier> [sorte_k …] [brouillon], puis ../village/alleger_objet.py et graver_lieu.gd.
Les blocs pleins sont ceux de home_catalog.gd : en changer un oblige à refaire ses modèles."""
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, d) for d in ('', '../meubles', '../batiments', '../nature', '../village')]

import numpy as np                                                     # noqa: E402

import ruine                                                           # noqa: E402
import e99_camp                                                        # noqa: E402
from atelier import Objet                                              # noqa: E402
from chantier import Bag, turn                                         # noqa: E402
from de_loin import _GAMMA, clarte                                     # noqa: E402

# Sorte du jeu -> (script, le milieu du coffre du jeu : x, z).
LIEUX = {
    'ruin_tower': ('e113_tour', (-2.35, -3.25)),
    'ruin_chapel': ('e114_chapelle', (2.45, -5.3)),
    'wreck': ('e115_epave', None),
    'outpost': ('e116_campement', (1.0, -3.4)),
    'bandit_camp': ('e117_bandits', (2.4, -5.95)),
    'hunter_camp': ('e118_bivouac', (1.4, -2.6)),
}
RAS = 0.045                                                            # une dalle sous le coffre reste
COFFRE = (0.66, 0.46, 1.10)                                            # ce qu'on ôte autour de son milieu : demi-largeur, demi-profondeur, haut (avec ce qui était posé dessus)
SANS = ('mat',)                                                        # le mât abattu est un objet à part (PlaceCatalog.PROPS)
SOL, TERRE = 0.06, 0.098                                               # le sol des règles est à 0,10 m : de combien on hausse le lieu, l'épaisseur de sa terre battue
# Les matières qui n'ont pas de couche dans l'image du jeu, et celle qui les remplace, à clarté égale.
PROCHES = {'ecorce3': 'ecorce', 'baies': 'fleurs', 'broussaille': 'feuillu', 'aiguille': 'feuillu', 'moisson': 'herbe', 'neige': 'terre'}


# Le décor posé à côté (PlaceCatalog.PROPS), dans sa boîte : l'éboulis d'une ruine, le mât abattu de l'épave.
GRAVATS = {1: ((0.63, 0.63, 0.67), 'roc', (0.42, 0.41, 0.40), 84, (0.16, 0.38)), 2: ((0.88, 0.82, 0.72), 'taille', (0.60, 0.56, 0.50), 76, (0.16, 0.36)),
           3: ((0.86, 0.87, 0.86), 'moellon', (0.56, 0.54, 0.50), 86, (0.14, 0.32))}


def gravats(e, k):
    tint, mat, terre, n, taille = GRAVATS[k]
    ruine.monceau(e.partie('corps'), -1.1, 1.1, -0.8, 0.8, 0.9, e.rng, np.array(tint), mat, terre, n, taille)


FUT, LARGE, SOUS = 0.28, 0.72, 0.25                                    # rayon du mât, demi-largeur de l'ensemble, profondeur dans le sable


def mat(e, k):
    planche = importlib.import_module('e115_epave')
    planche.CHOIX['choix'][k]['fait'](e)
    at, yaw = planche.ABATTU
    droit = turn(yaw).T
    corps = Bag().merge(e.objects['mat'], -droit @ at, matrix=droit)
    loin = max(np.abs(q[0][:, 0]).max() for parts in corps.mats.values() for q in parts)
    for parts in corps.mats.values():                                  # la voile et le bras tombés dessus se resserrent dans la boîte des règles
        for q in parts:
            x = np.abs(q[0][:, 0])
            q[0][:, 0] = np.where(x > FUT, np.sign(q[0][:, 0]) * (FUT + (x - FUT) * (LARGE - FUT) / (loin - FUT)), q[0][:, 0]) if loin > LARGE else q[0][:, 0]
            q[0][:, 1] = np.maximum(q[0][:, 1], -SOUS)
    e.objects = {'corps': corps}


DECOR = {'gravats': gravats, 'mat': mat}


def degager(bag, milieu):
    """Ôte ce qui se tient à la place du coffre."""
    for mat, parts in bag.mats.items():
        def dedans(v):
            lo, hi = v.min(0), v.max(0)
            return hi[1] > RAS and abs(lo[0] - milieu[0]) < COFFRE[0] and abs(hi[0] - milieu[0]) < COFFRE[0] and abs(lo[2] - milieu[1]) < COFFRE[1] and abs(hi[2] - milieu[1]) < COFFRE[1] and hi[1] < COFFRE[2]
        parts[:] = [q for q in parts if not dedans(q[0])]
        for v in (q[0] for q in parts):                                # une dalle qui passe dessous se met au ras du sol : le coffre s'y enfoncerait
            lo, hi = v.min(0), v.max(0)
            if hi[1] < 2 * RAS and (np.abs((lo + hi)[[0, 2]] / 2 - milieu) < COFFRE[:2] + (hi - lo)[[0, 2]] / 2).all():
                v[:, 1] = np.minimum(v[:, 1], RAS - 0.005)


def accorder(bag):
    """Remplace les matières sans couche (PROCHES)."""
    out = {}
    for mat, parts in bag.mats.items():
        if mat in PROCHES:
            k = (clarte(mat) / clarte(PROCHES[mat])) ** (1 / _GAMMA)
            for q in parts:
                q[3][:] = np.clip(q[3] * k, 0, 1)
        if parts:
            out.setdefault(PROCHES.get(mat, mat), []).extend(parts)
    bag.mats = out


def batir(sorte, k, dossier, brouillon=False):
    e = Objet('lieux-%s_%d' % (sorte, k), 0)
    if sorte in DECOR:
        e.pose = False
        DECOR[sorte](e, k)
        accorder(e.objects['corps'])
        e.finir(dossier, brouillon)
        return print('===', e.name, *e.boite(), flush=True)
    t0 = time.time()
    script, milieu = LIEUX[sorte]
    planche = importlib.import_module(script)
    if hasattr(planche, 'terre_battue'):
        planche.terre_battue = lambda b, cx, cz, rx, rz, rng, tint, haut=TERRE, mat='terre': e99_camp.terre_battue(b, cx, cz, rx, rz, rng, tint, TERRE - SOL, mat)
    e = Objet('lieux-%s_%d' % (sorte, k), planche.CHOIX['numero'] * 10 + k)
    e.pose = False
    planche.CHOIX['choix'][k]['fait'](e)
    corps = Bag()
    for nom, sac in e.objects.items():
        if nom not in SANS:
            if milieu:
                degager(sac, milieu)
            accorder(sac)
            corps.merge(sac, (0, SOL, 0))
    e.objects = {'corps': corps}
    lo, hi = e.boite()
    e.finir(dossier, brouillon)
    print('=== %s %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | %d triangles' % (e.name, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], corps.triangles()), flush=True)


if __name__ == '__main__':
    for q in [q for q in sys.argv[2:] if q != 'brouillon'] or ['%s_%d' % (s, k) for s in (*LIEUX, *DECOR) for k in (1, 2, 3)]:
        sorte, k = q.rsplit('_', 1)
        batir(sorte, int(k), os.path.abspath(sys.argv[1]), 'brouillon' in sys.argv)
