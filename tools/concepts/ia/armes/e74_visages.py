"""74. Visages, coiffures et barbes du joueur : huit têtes par famille (toutes les coiffures et les barbes de cosmetics.gd),
montées sur les corps de l'élément 73.
python e74_visages.py <dossier> <choix>[:tête,…] [brouillon] ; une tête : 74-<choix>_<nom>.glb"""
import os
import pickle
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import tetes as TT  # noqa: E402
import voyageur as VO  # noqa: E402

# nom : (homme ou femme, coiffure, barbe, couleur des cheveux et peau de la photo)
TETES = {
    'h_courts': ('h', 'courts', 'courte', 'chatain', 'halee'), 'h_longs': ('h', 'longs', 'pleine', 'roux', 'claire'), 'h_crete': ('h', 'crete', 'longue', 'noir', 'brune'), 'h_rase': ('h', 'rase', 'moustache', 'blond', 'halee'),
    'f_tresses': ('f', 'tresses', None, 'blond', 'claire'), 'f_longs': ('f', 'longs', None, 'noir', 'doree'), 'f_queue': ('f', 'queue', None, 'roux', 'porcelaine'), 'f_courts': ('f', 'courts', None, 'cendre', 'ebene'),
}


def tete(k, nom, out, draft):
    sexe, coiffure, poil, _, _ = TETES[nom]
    h = TT.nouvelle(k, sexe, '74-%d_%s' % (k, nom), draft)
    col = '/tmp/w/73/73-%d%s.pkl' % (k, sexe)                              # l'encolure de son corps (élément 73)
    TT.tete(h, k, coiffure, poil, meches=nom in ('h_courts', 'f_courts'), encolure=pickle.load(open(col, 'rb')) if os.path.exists(col) else None)
    return VO.finir(h, out, nom, TT.ZONES_TETE, tete=True, size=1024)


CORPS = '/tmp/w/73/73-{k}'


def buste(nom, half=0.255, cap=-24, **more):
    sexe, _, _, cheveux, peau = TETES[nom]
    return {'personne': CORPS + sexe, 'tete': '/tmp/w/74/74-{k}_' + nom, 'teinte': {'cheveux': cheveux, 'peau': peau, 'tenue': 'grenat'}, 'fond': 'ardoise', 'main': 'fists', 'cap': cap, 'look': [0, 1.60, 0], 'half': half, 'plongee': 0.04, **more}


VUES = {
    'groupe': [('r0_1', 0.34), ('r1_0', 0.33), ('r0_2', 0.33)], 'groupe_haut': 260,
    'rangs': [(560, [buste('h_courts'), buste('h_longs'), buste('h_crete'), buste('h_rase')]),
              (560, [buste('f_tresses'), buste('f_longs'), buste('f_queue'), buste('f_courts')]),
              (300, [buste(n, cap=c) for n, c in (('h_longs', 150), ('h_crete', 100), ('h_courts', 180), ('f_tresses', 180), ('f_longs', 150), ('f_queue', 105))])],
    'jeu': {'main': 'fists', 'armure': 0, 'qui': 3, 'fond': 'ardoise', 'cap': -24, 'look': [0, 1.62, 0], 'half': 0.24},
}
CHOIX = {'numero': 74, 'element': 'Visages, coiffures et barbes du joueur', 'choix': {
    1: {'titre': 'Les visages des brumes', 'texte': "traits rudes et cicatrices, nattes aux tempes, crête nattée, barbe fourchue, bagues d'argent"},
    2: {'titre': 'Les visages des bourgs', 'texte': 'traits soignés, coupe au bol, cheveux lisses au galon, couronne de tresses, moustache cirée'},
    3: {'titre': 'Les visages des grèves', 'texte': "taches de rousseur, boucles au vent, chignon à l'épingle d'os, cordelettes, verre de mer et coquillages"}}}


if __name__ == '__main__':
    k, _, noms = sys.argv[2].partition(':')
    for nom in (noms.split(',') if noms else TETES):
        tete(int(k), nom, os.path.join(sys.argv[1], '74-%s_%s' % (k, nom)), 'brouillon' in sys.argv)
