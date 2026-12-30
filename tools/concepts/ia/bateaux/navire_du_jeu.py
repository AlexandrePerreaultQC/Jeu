"""Le grand navire choisi (130.2) dans le jeu : allégé comme la barque (barque_du_jeu.py), dans les mêmes matières.

  python navire_du_jeu.py <dossier des modèles> <dossier des images> <sortie>

<dossier des modèles> contient 130-2.glb (e130_navire.py). Écrit <sortie>/<nom>.json et .bin, que tools/blender/graver_lieu.gd
--objets=<sortie> range dans assets/decor/objets et que src/view/voyage/ship_view.gd pose."""
import os
import sys

import barque_du_jeu as B

L = B.L
MODELE = '130-2.glb'
# Écart permis de tout près, puis les formes lointaines : (à partir de, écart permis), en mètres. Au large, en début de partie, il est à plus de cent mètres.
# La voile reste à moins de quelques centimètres de sa forme : le médaillon et le blason ne la percent pas, et ses lés gardent leurs bords droits.
COQUE = ((25.0, 0.030), (60.0, 0.09), (130.0, 0.22))
FORMES = {'navire_coque': (0.011, COQUE), 'navire_pont': (0.011, COQUE), 'navire_voile': (0.009, ((25.0, 0.003), (90.0, 0.012))), 'navire_flamme': (0.003, ((25.0, 0.010), (70.0, 0.03)))}
ECUS = {'navire_blason': ('blason_voile', 'blason_banc'), 'navire_flamme_blason': ('blason_flamme',)}      # la flamme bat au vent, son blason avec elle


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    path = os.path.join(modeles, MODELE)
    lire = L.read_glb
    for nom, parties in ECUS.items():
        B.ranger(sortie, nom, *B.ecus(path, nom, parties))
    lire = B.teintes(lire, B.clartes(images))
    for nom, (pres, loin) in FORMES.items():
        B.alleger(sortie, nom, path, lire, nom, pres, loin)
