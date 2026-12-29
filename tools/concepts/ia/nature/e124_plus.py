"""Les rochers 124 sous plus d'angles : dans leur décor, de chaque côté, de près, du dessus et la nuit.
python ../village/planche.py e124_plus <dossier des rochers> <dossier des planches> <choix>   (AUTRES : le dossier qui contient 120, 121, 122…)"""
import os

from e124_rochers import CHOIX as ROCHERS

AUTRES = os.environ.get('AUTRES', '/tmp/w')


def modele(n, k):
    return '%s/%d/%d-%d.json' % (AUTRES, n, n, k)


def rocher(k, x, z, cap, taille):
    return [modele(124, k), x, 0, z, cap, [], taille]


def vues(k, scene, large, voisins, gens):
    """large : la grande photo ; voisins : ce qui entoure le rocher ; gens : qui donne l'échelle."""
    ici = {'scene': scene, 'lentille': 26, 'look': [0.10, 1.10, 0]}
    tour = [{**ici, 'cap': cap, 'plongee': 7, 'half': 1.62, 'gens': [], 'large': 1.0} for cap in (0, 90, 172, 270)]
    return {'rangs': [
        (980, [{'scene': scene, 'lentille': 34, 'avec': voisins, 'gens': gens, 'large': 1.0, **large}]),
        (520, tour),
        (680, [{**ici, 'cap': -24, 'plongee': 12, 'look': [0.10, 1.05, 0.9], 'half': 0.44, 'large': 1.0},
               {**ici, 'cap': 35, 'plongee': 50, 'look': [0.05, 0.70, 0.1], 'half': 1.85, 'large': 1.0},
               {**ici, 'cap': 25, 'plongee': 6, 'half': 1.62, 'nuit': 1, 'clarte': 1.7, 'large': 1.0}])]}


CHOIX = {**ROCHERS, 'choix': {k: dict(v) for k, v in ROCHERS['choix'].items()}}
CHOIX['choix'][1].update(entete="Le rocher 124.1 : plus d'images", vues=vues(1, 2,
    {'cap': 19, 'plongee': 5, 'look': [0.2, 2.15, 0], 'half': 3.0},
    [rocher(1, 5.0, -2.6, 150, 0.62), rocher(1, -5.4, -4.6, 235, 1.22), rocher(1, 1.9, 3.1, 70, 0.34),
     [modele(121, 1), -2.2, 0, -7.0, 20], [modele(121, 2), 3.8, 0, -8.8, 130], [modele(120, 1), 9.0, 0, -9.5, 60], [modele(121, 2), -10.5, 0, -10.0, 220], [modele(121, 1), 1.2, 0, -13.5, 300]],
    [['villager', 2.55, 0.9, 10, 3, ''], ['bandit', -0.9, -2.0, 200, 5, '']]))
CHOIX['choix'][2].update(entete="Le rocher 124.2 : plus d'images", vues=vues(2, 2,
    {'cap': 19, 'plongee': 5, 'look': [0.2, 2.15, 0], 'half': 3.0},
    [rocher(2, 5.0, -2.6, 150, 0.62), rocher(2, -5.4, -4.6, 235, 1.22), rocher(2, 1.9, 3.1, 70, 0.34),
     [modele(120, 2), -2.6, 0, -7.6, 20], [modele(120, 1), 5.2, 0, -9.4, 130], [modele(120, 2), 11.0, 0, -11.5, 60], [modele(120, 1), -11.0, 0, -11.0, 220]],
    [['villager', 2.55, 0.9, 10, 3, ''], ['bandit', -0.9, -2.0, 200, 5, '']]))
CHOIX['choix'][3].update(entete="Le rocher 124.3 : plus d'images", vues=vues(3, 3,
    {'cap': 19, 'plongee': 5, 'look': [0.2, 2.15, 0], 'half': 3.0},
    [rocher(3, 5.0, -2.6, 150, 0.62), rocher(3, -5.4, -4.6, 235, 1.22), rocher(3, 1.9, 3.1, 70, 0.34),
     [modele(122, 1), -2.4, 0, -7.0, 20], [modele(122, 1), 4.6, 0, -8.4, 130], [modele(122, 1), 10.0, 0, -10.5, 60], [modele(122, 1), -10.0, 0, -9.0, 220]],
    [['villager', 2.55, 0.9, 10, 3, ''], ['bandit', -0.9, -2.0, 200, 5, '']]))
VUES = {'jeu': {'decor': 'arbre:rock', 'cap': 28, 'plongee': 8}, 'rangs': CHOIX['choix'][1]['vues']['rangs']}
