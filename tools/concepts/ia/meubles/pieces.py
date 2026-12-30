"""Le comptoir, l'estrade et l'écurie (97 et 100) pour le jeu : les pièces des planches, une à une, à leur place d'origine.
python pieces.py <dossier> [pièce_k …], puis ../village/alleger_objet.py et graver_lieu.gd. L'autel et les bancs (98) sont dans la
chapelle en ruine, le feu et la tente (99) dans les campements : ../isoles/lieux.py."""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, d) for d in ('', '../batiments', '../nature', '../village')]

import numpy as np                                                     # noqa: E402

from atelier import Objet                                              # noqa: E402
from chantier import Bag                                               # noqa: E402

# Pièce -> (script, partie de la planche, son origine, ce qu'on y garde : selon le milieu x, y de chaque morceau).
PIECES = {
    'comptoir': ('e97_taverne', 'comptoir', (-2.85, 0, 1.75), None),
    'estrade': ('e97_taverne', 'estrade', (2.75, 0, 0.02), None),
    'cloison': ('e100_ecurie', 'stalle', (1.30, 0, 0), lambda x, y: x > 0),
    'litiere': ('e100_ecurie', 'foin', (0, 0, 0), lambda x, y: x > -1.4),              # et son râtelier au mur
    'bottes': ('e100_ecurie', 'foin', (-2.58, 0, 0.12), lambda x, y: -3.5 < x < -1.4),
    'tas_de_foin': ('e100_ecurie', 'foin', (-4.42, 0, 0.62), lambda x, y: x < -3.5),
    'meule': ('e100_ecurie', 'meule', (40.0, 0, 0), None),
}


def batir(piece, k, dossier):
    script, partie, origine, garde = PIECES[piece]
    planche = importlib.import_module(script)
    e = Objet('pieces-%s_%d' % (piece, k), planche.CHOIX['numero'] * 10 + k)
    e.pose = False
    planche.CHOIX['choix'][k]['fait'](e)
    sac = e.objects[partie]
    if garde:
        for mat, parts in sac.mats.items():
            parts[:] = [q for q in parts if garde(*((q[0].min(0) + q[0].max(0)) / 2)[:2])]
        sac.mats = {mat: parts for mat, parts in sac.mats.items() if parts}
    e.objects = {'corps': Bag().merge(sac, -np.array(origine, float))}
    e.finir(dossier)
    print('===', e.name, *(np.round(q, 2) for q in e.boite()), flush=True)


if __name__ == '__main__':
    for q in sys.argv[2:] or ['%s_%d' % (piece, k) for piece in PIECES for k in (1, 2, 3)]:
        piece, k = q.rsplit('_', 1)
        batir(piece, int(k), os.path.abspath(sys.argv[1]))
