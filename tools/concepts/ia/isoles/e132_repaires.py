"""132. Les repaires des boss : la ronde de pierres du sorcier, le champ du chevalier maudit, la caverne du troll. python e132_repaires.py <dossier> [choix] [brouillon]

Chaque choix montre un repaire entier, puis ses morceaux un à un (menhir, mur en ruine, tombe, tertre, relique, ossements, feu, arbre mort, rocher), aux mesures de place_catalog.gd PROPS.
Les morceaux sont en rang devant l'arène, à RANG mètres : une photo de l'un tait l'autre."""
import sys

import anciens
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401

RANG = 60.0


def morceaux(e, pieces, jeu=0.45):
    """Les pièces côte à côte, de gauche à droite ; rend leur nom et leur place."""
    total = sum(w for _, w in pieces.values()) + jeu * (len(pieces) - 1)
    x, ou = -total / 2, {}
    for nom, (faire, w) in pieces.items():
        e.partie('p_' + nom).merge(faire(np.random.default_rng(len(ou) + 7)), (x + w / 2, 0, RANG))
        ou[nom] = x + w / 2
        x += w + jeu
    e.arret['morceaux'] = ou
    return ou


def repaire(module):
    def faire(e):
        e.separees, e.finesse, e.pose = True, 170, False
        module.arene(e)
        morceaux(e, module.PIECES)
    return faire


# --- La planche --------------------------------------------------------------------------------------------------------------------------

def regard(oeil, cible, lentille, large, **k):
    """Une vue donnée par la place de l'œil et ce qu'il regarde."""
    o, c = np.asarray(oeil, float), np.asarray(cible, float)
    d = o - c
    r = float(np.linalg.norm(d))
    return {'look': [float(q) for q in c], 'half': r * math.tan(math.radians(lentille / 2)), 'lentille': lentille, 'cap': math.degrees(math.atan2(d[0], d[2])), 'plongee': math.degrees(math.asin(d[1] / r)), 'large': large, **k}


def sans_morceaux(module):
    return ['p_' + q for q in module.PIECES]


A = {'scene': 2, 'soir': 1, 'creux': [-7.0, 7.0, -7.0, 7.0], 'loin': 1.6}
CHOIX = {
    'numero': 132, 'element': 'Les repaires des boss', 'boite': None,
    'choix': {
        1: {'titre': "L'arène des anciens", 'texte': "pierres levées aux visages vivants ; la dalle fendue éclaire le sorcier", 'fait': repaire(anciens),
            'vues': {'rangs': [(700, [regard((-1.1, 3.5, 21.5), (0.1, 2.75, -4.0), 26, 1.0, **A, sans=sans_morceaux(anciens), betes=[['sorcerer', 0.0, -1.2, 0, 0]], gens=[['militia', -2.3, 8.8, 170, 1, '', 0]])])]}},
    },
}
VUES = {'jeu': {'image': '/tmp/w/repaires/sorcerer_raven_joueur.png'}, 'groupe_haut': 0, 'rangs': [(700, [])], 'groupe': [('r0_0', 1.0)]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
