"""La planche d'ensemble d'un groupe d'éléments du village : celle de ../armes/groupe.py, avec les photos d'ici (l'ombre au sol est déjà dans la photo).
HAUT=330 [COLONNES=1] python groupe.py <titre> <sortie.jpg> <script eNN_nom>:<dossier des modèles> …"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import planche  # noqa: E402

_spec = importlib.util.spec_from_file_location('groupe_armes', os.path.join(HERE, '../armes/groupe.py'))
G = importlib.util.module_from_spec(_spec)
sys.modules['planche'] = planche.A
_spec.loader.exec_module(G)
sys.path.insert(0, HERE)
G.laid = planche.laid
G.SEUIL = 215

if __name__ == '__main__':
    G.main(sys.argv)
