"""Les repaires des boss (132) et les grottes (131) pour le jeu : leurs morceaux, un par un, aux tailles que connaissent les règles.
python repaires_du_jeu.py <dossier> [nom …], puis ../village/alleger_objet.py et graver_lieu.gd. Où chacun se pose, et ses blocs pleins :
src/world/lair_themes.gd. Un morceau de plus : une ligne dans MORCEAUX (le chiffre final est la famille)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, d) for d in ('', '../meubles', '../batiments', '../nature', '../village')]

import numpy as np                                                     # noqa: E402

import anciens                                                         # noqa: E402
import colosse                                                         # noqa: E402
import cristaux                                                        # noqa: E402
import e131_caverne as grotte                                          # noqa: E402
import mine                                                            # noqa: E402
import necropole                                                       # noqa: E402
import temple                                                          # noqa: E402
from atelier import Objet                                              # noqa: E402
from chantier import Bag                                               # noqa: E402
import lieux                                                           # noqa: E402

TETE = 2.0                                                             # sous cette hauteur, rien ne sort de la boîte


def rotonde(rng):
    """Le fond de la rotonde : quatre piliers, leurs trois arches, deux gonfanons ; le milieu de l'arène à l'origine, l'entrée vers +z."""
    n, b = necropole, Bag()
    y = 4.55 - 0.02 + 0.72
    demi = n.RAYON * np.sin(np.radians(15))
    rond = lambda a, r: (np.sin(np.radians(a)) * r, 0.0, np.cos(np.radians(a)) * r)
    entier = n.pilier(rng, lierre=3.2)
    for a in (135, 165, 195, 225):
        b.merge(entier, rond(a, n.RAYON), a + 180)
    r = n.RAYON * np.cos(np.radians(15))
    for a, trous in ((180, ((), ())), (210, ((), ())), (150, ((5, 6, 7, 8, 9), (7, 8, 9)))):
        b.merge(n.arche(rng, demi, y, trous), rond(a, r), a + 180)
    for a in (150, 210):
        b.merge(Bag().merge(n.gonfanon(rng, 1.15, 3.0, n.ETOFFE), (2.0 if a > 180 else -2.0, y + 1.75, 0.05)), rond(a, r), a + 180)
    return b


def cage(rng):
    """L'échine et les côtes du colosse, sans la côte tombée ni les pierres à leurs pieds : écartées jusqu'aux parois, la salle reste libre."""
    e = Objet('cage', 1323)
    colosse.cages(e, rng)
    b = Bag()
    for nom in ('echine', 'cage_g', 'cage_d'):
        b.merge(e.objects[nom])
    for mat in b.mats:                                                 # rien ne pend à hauteur d'homme entre les côtes
        b.mats[mat] = [q for q in b.mats[mat] if q[0][:, 1].max() > 1.4 and (mat == 'os' or q[0][:, 1].min() > 1.9)]
    return Bag().merge(b, scale=(1.62, 1.12, 1.0))


def seul(faire, *a, **k):
    """Un dessin qui se pose dans un sac qu'on lui donne."""
    def f(rng):
        b = Bag()
        faire(b, rng, *a, **k)
        return b
    return f


def etroit(faire, part, *a):
    """Un étai, resserré : les bosses de la paroi du jeu ne le cachent pas."""
    return lambda rng: Bag().merge(seul(faire, *a)(rng), scale=(part, part, 1.0))


def fourneau(rng):
    """Deux hauts fourneaux dos à dos : il n'est bâti que sur trois côtés, et celui-ci se voit de partout."""
    f = mine.haut_fourneau(rng)
    for mat in f.mats:                                                 # sans ce qui traîne devant
        f.mats[mat] = [q for q in f.mats[mat] if q[0][:, 2].mean() < 1.9]
    return Bag().merge(f, (0, 0, 1.0)).merge(f, (0, 0, -1.0), yaw=180)


def roche(rng):
    """Un gros rocher usé."""
    b = Bag()
    q, f = colosse.rocher(rng, (2.9, 4.2, 2.8), 24, 3, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
    colosse.poser_rocher(b, rng, q, f, (0, 0, 0), 'roc', colosse.GALET * 0.85, 0.25, 40.0)
    return b


def bosquet(rng):
    """Des aiguilles de cristal serrées, un abri."""
    b = Bag()
    cristaux.aiguilles(b, (0, 0, 0), 3.0, rng, 17, cristaux.CYAN, 0.50, 0.85, 0.55)
    cristaux.aiguilles(b, (0.55, 0, 0.45), 1.7, rng, 9, cristaux.VIOLET, 0.30, 0.40, 0.7)
    cristaux.aiguilles(b, (-0.60, 0, -0.40), 1.9, rng, 9, cristaux.CYAN, 0.30, 0.40, 0.7)
    return b


def gueule(rng):
    """Le crâne de la bête au-dessus du passage, des cristaux de chaque côté ; rien dans le passage."""
    b = Bag()
    cristaux.sculpture(b, 'leviathan', 'os', (0, 8.75, 0.6), cristaux.unit((0, -0.40, 1.0)), cristaux.unit((0, 1.0, 0.40)), 11.6, cristaux.OS_, 17000, creux=0.72, grain=2.0)
    for x, h, n, tons in ((-7.0, 3.3, 12, cristaux.CYAN), (7.3, 2.6, 11, cristaux.VIOLET)):
        cristaux.aiguilles(b, (x, 0.1, 1.0), h, rng, n, tons, 0.13 * h, 0.17 * h, 0.75, (0.2 * (1 if x > 0 else -1), 1, 0.5))
    return b


# Les matières des planches qui n'ont pas de couche dans le jeu.
lieux.PROCHES.update({'tapis': 'laine', 'schiste': 'ardoise', 'ecorce1': 'ecorce', 'mousse': 'gazon', 'cristal': 'lueur'})

# Nom dans le jeu -> (le dessin, sa boîte dans PlaceCatalog.PROPS ou None : il garde sa taille).
MENHIR, MUR, TOMBE, TERTRE, RELIQUE, OS, ARBRE, ROCHER = (2.4, 6.5, 1.6), (6.4, 3.0, 1.2), (1.4, 2.2, 0.6), (1.8, 0.35, 2.8), (0.6, 1.5, 0.6), (1.6, 0.5, 1.6), (1.0, 5.0, 1.0), (2.6, 3.0, 2.6)
MORCEAUX = {
    'menhir_1': (lambda r: anciens.pierre_au_visage(r, 'ancien', 6.3, 2.30, 1.45, 21, 1), MENHIR),
    'menhir_serpent_1': (lambda r: anciens.pierre_au_serpent(r, 1.50), MENHIR),
    'menhir_rompu_1': (lambda r: anciens.pierre_brisee(r, 2.9, 1.9, 1.25, 77), MENHIR),
    'arbre_mort_1': (anciens.arbre_aux_os, ARBRE),
    'dalle_1': (anciens.dalle_fendue, None),
    'vasque_1': (anciens.vasque, None),
    'porte_anciens_1': (anciens.porte_des_anciens, None),
    'porte_serpents_1': (anciens.porte_aux_serpents, None),
    'mur_rompu_2': (necropole.mur_gothique, MUR),
    'stele_2': (lambda r: necropole.stele(r, 0), TOMBE),
    'stele_haute_2': (lambda r: necropole.stele(r, 1), TOMBE),
    'gisant_2': (lambda r: necropole.gisant(r, False), TERTRE),
    'relique_2': (necropole.relique, RELIQUE),
    'os_2': (necropole.ossements, OS),
    'arbre_mort_2': (lambda r: necropole.if_aux_ecus(r, 1.0, False), ARBRE),
    'parvis_2': (necropole.parvis, None),
    'vasque_2': (necropole.couronne_de_feu, None),
    'gardien_2': (necropole.gardien, None),
    'rotonde_2': (rotonde, None),
    'os_3': (colosse.ossements, OS),
    'arbre_mort_3': (colosse.arbre_flotte, ARBRE),
    'poing_3': (colosse.poing, ROCHER),
    'roche_3': (roche, ROCHER),
    'vasque_3': (colosse.feu_de_carapace, None),
    'crane_3': (lambda r: colosse.crane_du_colosse(r, 52.0), None),
    'cage_3': (cage, None),
    # Les grottes : un abri pour la salle, un étai pour les galeries (4 m de demi-largeur), une entrée.
    'tremie_1': (mine.tremie, ROCHER),
    'fourneau_1': (fourneau, ROCHER),
    'cadre_1': (etroit(mine.cadre, 0.97), None),
    'portail_1': (seul(grotte.portail_de_mine), None),
    'sphere_2': (temple.sphere_armillaire, ROCHER),
    'souche_2': (temple.souche, ROCHER),
    'doubleau_2': (etroit(temple.doubleau, 0.86), None),
    'facade_2': (seul(temple.facade, z=0.6), None),
    'cristal_3': (bosquet, ROCHER),
    'cotes_3': (etroit(cristaux.cage_de_la_bete, 0.84, 0.8, -0.8), None),
    'gueule_3': (gueule, None),
}


def sommets(sac):
    return np.concatenate([q[0] for parts in sac.mats.values() for q in parts])


def ajuster(sac, boite):
    """Centré, et à la taille de sa boîte : ce qui passe sous la tête d'un homme n'en sort pas."""
    v = sommets(sac)
    bas = v[v[:, 1] < min(TETE, 0.6 * v[:, 1].max() + 0.1)]
    lo, hi = bas.min(0), bas.max(0)
    k = np.array(((boite[0] - 0.02) / (hi[0] - lo[0]), boite[1] / v[:, 1].max(), (boite[2] - 0.02) / (hi[2] - lo[2])))
    k = np.clip(k, 0.35, (1.15, 2.6, 1.15))
    c = (lo + hi) / 2 * (1, 0, 1)
    return Bag().merge(Bag().merge(sac, tuple(-c)), scale=k), k


def batir(nom, dossier):
    t0 = time.time()
    faire, boite = MORCEAUX[nom]
    e = Objet('repaires-' + nom, 1300 + sum(map(ord, nom)))
    e.pose = False
    sac, k = faire(np.random.default_rng(sum(map(ord, nom)))), None
    lieux.accorder(sac)
    if boite:
        sac, k = ajuster(sac, boite)
    e.objects = {'corps': sac}
    e.finir(dossier, False)
    lo, hi = e.boite()
    print('=== %s %.1f s | x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f | %d triangles | échelle %s' % (
        e.name, time.time() - t0, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], sac.triangles(), None if k is None else np.round(k, 2)), flush=True)


if __name__ == '__main__':
    for nom in sys.argv[2:] or MORCEAUX:
        batir(nom, os.path.abspath(sys.argv[1]))
