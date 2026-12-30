"""132. Les repaires des boss : la ronde de pierres du sorcier, le champ du chevalier maudit, la caverne du troll. python e132_repaires.py <dossier> [choix] [brouillon]

Chaque choix montre un repaire entier, puis ses morceaux un à un (menhir, mur en ruine, tombe, tertre, relique, ossements, feu, arbre mort, rocher), aux mesures de place_catalog.gd PROPS.
Les morceaux sont en rang devant l'arène, à RANG mètres : une photo de l'un tait l'autre."""
import sys

import anciens
import colosse
import necropole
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


PRE = {'scene': 2, 'creux': [-7.0, 7.0, -7.0, 7.0]}
SOIR = {**PRE, 'soir': 1, 'loin': 1.6}
ANTRE = {'scene': 4, 'nuit': 1, 'clarte': 4.0}
HAUTS = (700, 500, 450)                                                                       # les trois rangs de la planche


def rang_des_morceaux(module, parties, homme=0.30):
    """Les morceaux seuls, de jour, côte à côte sur le pré ; homme : où se tient le personnage qui donne l'échelle, entre deux morceaux."""
    pieces = list(module.PIECES.values())
    long = sum(w for _, w in pieces) + 0.45 * (len(pieces) - 1) + 1.3
    demi = max(3.62, long / 2 * HAUTS[1] / 2240)
    return {**PRE, 'creux': [-long / 2, long / 2, -2.0, 6.0], 'cap': 6, 'plongee': 8, 'look': [0.0, demi - 0.62, 0.0], 'half': demi, 'lentille': 13, 'large': 1.0, 'glisse': [0, 0, -RANG], 'sans': list(parties),
            'gens': [['militia', long * (homme - 0.5), 1.6, 12, 1, '', 0]]}


def vues(module, parties, entiere, *details):
    """Le repaire entier, ses morceaux, puis des détails."""
    seul = {'sans': sans_morceaux(module)}
    return {'rangs': [(HAUTS[0], [{**entiere, **seul}]), (HAUTS[1], [rang_des_morceaux(module, parties)]), (HAUTS[2], [{**d, 'sans': [*seul['sans'], *d.get('sans', [])]} for d in details])]}


CHOIX = {
    'numero': 132, 'element': 'Les repaires des boss', 'boite': None,
    'choix': {
        1: {'titre': "L'arène des anciens", 'texte': "pierres levées aux visages vivants ; la dalle fendue éclaire le sorcier", 'fait': repaire(anciens),
            'vues': vues(anciens, ('dalle', 'sol', 'pierres_du_fond', 'pierres_des_cotes', 'feux', 'autour', 'arbres'),
                         regard((-1.1, 3.5, 21.5), (0.1, 2.75, -4.0), 26, 1.0, **SOIR, betes=[['sorcerer', 0.0, -1.2, 0, 0]], gens=[['militia', -2.2, 7.2, 170, 1, '', 0]]),
                         regard((-5.6, 1.7, -3.4), (-1.2, 4.3, -12.6), 40, 0.32, **SOIR),
                         regard((9.0, 19.0, 21.0), (0.0, 0.4, -0.6), 36, 0.36, **SOIR, betes=[['sorcerer', 0.0, -1.2, 20, 0]]),
                         regard((3.6, 2.4, 7.2), (-0.4, 0.5, 0.2), 34, 0.32, **SOIR))},
        2: {'titre': 'La nécropole des chevaliers', 'texte': "une rotonde écroulée, ses gardiens de pierre, et la tombe ouverte du chevalier maudit", 'fait': repaire(necropole),
            'vues': vues(necropole, ('sol', 'tombeau', 'fond', 'gauche', 'droite', 'feux', 'autour', 'arbres'),
                         regard((-1.6, 3.3, 22.5), (0.1, 3.75, -4.0), 27, 1.0, **SOIR, betes=[['cursed_knight', 0.0, -2.9, 0, 0]], gens=[['militia', -2.4, 6.7, 168, 1, '', 0]]),
                         regard((-4.4, 1.7, -5.6), (-6.6, 4.4, -11.4), 46, 0.32, **SOIR),
                         regard((9.0, 21.0, 22.0), (0.0, 0.8, -0.6), 38, 0.36, **SOIR, betes=[['cursed_knight', 0.0, -2.9, 20, 0]]),
                         regard((2.9, 2.6, 4.6), (-0.1, 0.3, 0.2), 38, 0.32, **SOIR))},
        3: {'titre': 'La carcasse du colosse', 'texte': "la cage d'un géant mort tient la voûte ; son crâne garde le feu, ses poings barrent l'entrée", 'fait': repaire(colosse),
            'vues': vues(colosse, ('galerie', 'voute', 'fond', 'mur_g', 'mur_d', 'sol', 'echine', 'cage_g', 'cage_d', 'tresor', 'butin_g', 'butin_d', 'restes', 'crane', 'poings', 'feux', 'stalactites'),
                         regard((-0.9, 3.2, 20.6), (0.1, 4.6, -5.0), 31, 1.0, **ANTRE, betes=[['troll_epaves', 3.5, -2.6, -8, 0]], gens=[['militia', -0.7, 5.8, 172, 1, '', 0]]),
                         regard((-3.4, 2.0, -4.4), (0.4, 3.6, -12.6), 52, 0.32, **ANTRE),
                         {**regard((10.0, 26.0, 25.0), (0.0, 1.6, -1.6), 38, 0.36, **ANTRE, betes=[['troll_epaves', 3.2, -2.6, 20, 0]]), 'clarte': 4.2, 'brume': 0, 'sans': ['voute', 'galerie', 'stalactites', 'mur_d']},
                         regard((1.2, 1.9, 8.4), (-7.0, 2.2, 0.0), 50, 0.32, **ANTRE))},
    },
}
VUES = {'jeu': {'image': '/tmp/w/repaires/sorcerer_raven_joueur.png'}, 'groupe_haut': 0, 'rangs': [(h, []) for h in HAUTS], 'groupe': [('r0_0', 1.0)]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
