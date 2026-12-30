"""Les maisons du jeu, complètes, dehors et dedans : un modèle par forme (plans.gd) et par style choisi (.1 brumes, .2 guilde, .3 mer).
python maisons.py <plans.json> <dossier> [forme_k …] [brouillon]
Les dessins viennent des planches 101 à 106, 111 et 112 ; ici, chaque pièce se place d'après le plan, pour que ce qu'on voit soit ce qui arrête les coups."""
import json
import sys

import abandonnes
import bourgs
import chaumieres
import de_loin
import fermes
import manoirs
import tavernes
from plan_de_maison import *  # noqa: F401,F403

de_loin.ACTIF = True


FORMES = {
    **{forme: {1: chaumieres.chaumiere_des_brumes, 3: chaumieres.chaumiere_du_rivage} for forme in ('hut', 'hut_long', 'hut_ell')},
    **{forme: {1: bourgs.aux_corbeaux, 2: bourgs.des_guildes, 3: bourgs.du_canal} for forme in ('house', 'house_long', 'house_ell', 'house_two', 'house_ell_two')},
    **{forme: {1: manoirs.aux_loups, 2: manoirs.au_soleil, 3: manoirs.de_l_armateur} for forme in ('manor', 'manor_ell', 'estate')},
    'farm_house': {2: bourgs.des_guildes, 3: bourgs.du_canal},
    'farm_barn': {2: fermes.des_moissons, 3: fermes.des_embruns},
    'stable': {1: fermes.aux_tetes_de_bois, 2: fermes.du_relais, 3: fermes.des_dunes},
    'cabin': abandonnes.CHALET,
    'sawmill': abandonnes.SCIERIE,
    'tavern': {1: tavernes.des_brumes, 2: tavernes.du_luth, 3: tavernes.de_la_baleine},
}


def batir(forme, k, plan, dossier, brouillon=False):
    t0 = time.time()
    nom = 'maisons-%s_%d' % (forme, k)
    e = Batiment(nom, sum(map(ord, nom)), Maison(nom, plan), k)
    FORMES[forme][k](e, e.maison)
    lo, hi = e.boite()
    e.finir(dossier, brouillon)
    print('=== %s %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (nom, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), flush=True)


if __name__ == '__main__':
    PLANS = json.load(open(sys.argv[1]))
    voulus = [q for q in sys.argv[3:] if q != 'brouillon'] or ['%s_%d' % (f, k) for f in FORMES for k in FORMES[f]]
    for q in voulus:
        forme, k = q.rsplit('_', 1)
        batir(forme, int(k), PLANS[q], os.path.abspath(sys.argv[2]), 'brouillon' in sys.argv)
