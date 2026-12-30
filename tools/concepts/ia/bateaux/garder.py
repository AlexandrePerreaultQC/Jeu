"""Archive les modèles de ce dossier avec ../garder.py, qui ne connaît pas encore cet atelier ; les pièces que le jeu pose lui-même sont mises à leur place.
python garder.py <dossier des modèles> <dossier de sortie> [NN ou NN-k, …]"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PLACES = {'navire_flamme': [0.0, 15.9, -4.4], 'blason_flamme': [0.0, 15.9, -4.4]}                                                  # où le jeu met ces pièces (view/voyage/ship_view.gd)

MAINS = {'poing': -1.0, 'poing_g': 1.0}                                                         # le jeu tient la main couchée ; rangée, elle pend le long du corps

spec = importlib.util.spec_from_file_location('garder_commun', os.path.join(HERE, '../garder.py'))
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.SHOPS = ('bateaux', *(s for s in G.SHOPS if s != 'bateaux'))
_droites = G.straighten


def straighten(about, data):
    for node in about['nodes']:
        if node.get('name') in PLACES:
            node['translation'] = PLACES[node['name']]
        if node.get('name') in MAINS and any(n.get('name') == 'tibia_d' for n in about['nodes']):
            node['rotation'] = [0.0, 0.0, MAINS[node['name']] * 0.5 ** 0.5, 0.5 ** 0.5]
    _droites(about, data)


G.straighten = straighten

if __name__ == '__main__':
    G.main(sys.argv)
