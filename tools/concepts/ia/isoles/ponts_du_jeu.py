"""Les ponts (119) pour le jeu : ceux des planches, sans les berges ni les plantes, qui dépendent du terrain.
python ponts_du_jeu.py <dossier> [pont<longueur>_<famille> …], puis ../village/alleger_objet.py et graver_lieu.gd.
Leur bosse, leurs garde-corps et leurs blocs pleins sont ceux de src/world/bridge_catalog.gd."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, d) for d in ('', '../meubles', '../batiments', '../nature', '../village')]

import e119_ponts                                                      # noqa: E402
from atelier import Objet                                              # noqa: E402
from chantier import Bag                                               # noqa: E402
from lieux import accorder                                             # noqa: E402

PONTS = ('pont18_1', 'pont13_2', 'pont18_2', 'pont24_2', 'pont18_3')
SANS = ('berges', 'plantes')


def batir(nom, dossier):
    t0 = time.time()
    longueur, k = map(int, nom[4:].split('_'))
    e = Objet('ponts-' + nom, 1190 + k)
    e119_ponts.CHOIX['choix'][k]['fait'](e, longueur / 2)
    corps = Bag()
    for partie, sac in e.objects.items():
        if partie not in SANS:
            accorder(sac)
            corps.merge(sac)
    e.objects = {'corps': corps}
    e.finir(dossier, False)
    lo, hi = e.boite()
    print('=== %s %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | %d triangles' % (e.name, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], corps.triangles()), flush=True)


if __name__ == '__main__':
    for nom in sys.argv[2:] or PONTS:
        batir(nom, os.path.abspath(sys.argv[1]))
