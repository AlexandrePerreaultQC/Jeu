"""La barque choisie (129.2) dans le jeu : allégée avec l'outil des lieux (../lieux/alleger_lieu.py), dans les matières du décor de village.

  python barque_du_jeu.py <dossier des modèles> <dossier des images> <sortie>

<dossier des modèles> contient 129-2.glb (e129_barque.py). Écrit <sortie>/<nom>.json et .bin, que tools/blender/graver_lieu.gd
--objets=<sortie> range dans assets/decor/objets et que src/view/boat_view.gd pose. Une voile d'une autre couleur : une ligne dans VOILES, une dans
SAILS de boat_view.gd. Outils : pip install meshoptimizer embreex."""
import json
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../lieux'), os.path.join(HERE, '../nature')]

import numpy as np                                                     # noqa: E402
from PIL import Image                                                  # noqa: E402

import alleger_lieu as L                                               # noqa: E402
L.FAR = getattr(L, 'FAR', L.S.far)                                     # alleger_objet.py l'attend encore d'alleger_lieu.py
import alleger_objet as A                                              # noqa: E402
from coques import BARQUE, BLASON                                              # noqa: E402

MODELE = '129-2.glb'
COQUE, ECUS, CALE = 'barque_coque', 'barque_blason', 'barque_cale'
VOILES = {'barque_voile_rouge': None, 'barque_voile_bleue': (0.10, 0.27, 0.43), 'barque_voile_verte': (0.13, 0.31, 0.17)}     # la teinte qui remplace l'écarlate de ses lés
ECARLATE = 0.6                                                         # la part de rouge d'une teinte, à partir de laquelle elle est de cet écarlate
# Écart permis de tout près, puis les formes lointaines : (à partir de, écart permis), en mètres. La voile reste à moins de deux centimètres de sa forme :
# son médaillon et le blason, posés dessus, ne la percent pas.
FORMES = {COQUE: (0.003, ((18.0, 0.013), (38.0, 0.045), (80.0, 0.13))), **{v: (0.003, ((18.0, 0.007), (40.0, 0.015))) for v in VOILES}}
NAPPE = 0.30                                                          # à quelle hauteur la cale est fermée à la mer : plus haut que l'eau par tous les temps, plus bas que le bord (m)
RELEVE = (0.9, 0.08)                                                   # de combien, et sous quelle clarté, les teintes sombres sont relevées (LIFT d'alleger_objet.py)
# Ce que la lumière du jeu, froide, ôte à chaque matière, rendu d'avance.
CHAUD = {'chene': (1.25, 1.06, 0.86), 'rouge': (1.45, 1.20, 1.10), 'frise2': (1.25, 0.82, 0.75), 'dorure': (1.15, 1.0, 0.90)}
REGLAGES = dict(paints=A.FAMILLE, cell=np.inf, kept={}, loose=A.LOOSE, voxel=0.10, grain=0.08, lowest=-np.inf, core=None, top=0, loss=((0.0, 0.5),), firm={},
                split=np.inf, small=0, rock=(), loose_rock=1)          # ceux des lieux (SITES d'alleger_lieu.py)


def teintes(lire, clarte, voile=None, chaud=CHAUD, releve=RELEVE):
    """La lecture du modèle, ses teintes prêtes pour la lumière du jeu et les lés écarlates de la voile de cette couleur, à leur ombre près."""
    chaud = np.array([chaud.get(m, (1.0, 1.0, 1.0)) for m in A.FAMILLE])

    def autre(*what):
        at, normal, uv, tint, layer, tris = lire(*what)
        les = (layer == A.FAMILLE.index('laine')) & (tint[:, 0] > ECARLATE * tint.sum(1))
        if voile:
            ombre = tint[les].mean(1, keepdims=True)
            tint[les] = ombre / ombre.mean() * np.array(voile, np.float32)
        most, dark = releve
        part = most * np.exp(-(tint.mean(1) * clarte[layer] / dark) ** 1.5)
        tint = np.clip(tint * chaud[layer], 0, 1)
        return at, normal, uv, np.maximum(tint * (1 + part[:, None] * np.array(A.WARM, np.float32)), 0.012).astype(np.float32), layer, tris
    return autre


def clartes(images):
    """Ce que chaque matière renvoie de lumière, en moyenne ; 1 pour celles dont l'image n'est pas là (la barque ne les porte pas)."""
    def une(path):
        a = np.asarray(Image.open(path).convert('RGB').resize((64, 64)), np.float32) / 255
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean()
    paths = ['%s/%s_a.png' % (images, m) for m in A.FAMILLE]
    return np.array([une(p) if os.path.exists(p) else 1.0 for p in paths])


def ranger(sortie, nom, pieces, blob, dit):
    json.dump(dict(family='village', pieces=pieces, paints=A.paints(), fires={}), open('%s/%s.json' % (sortie, nom), 'w'))
    open('%s/%s.bin' % (sortie, nom), 'wb').write(blob)
    print('%-20s %s' % (nom, dit), flush=True)


def ecus(path, nom=ECUS, parties=None):
    """Les places du blason (parties « blason_… », toutes ou celles-ci) en une seule pièce, telles quelles : l'image entière sur chacune, de 0 à 1."""
    parties = parties or [q for q in noms(path) if q.startswith(BLASON)]
    at, normal, uv, _, _, tris = (np.concatenate(q) for q in zip(*suite([L.read_glb(path, (BLASON,), q) for q in parties])))
    return brute(nom, at, normal, uv, tris)


def alleger(sortie, nom, path, lire, partie, pres, loin):
    """Une partie du modèle, allégée : pres, loin : une ligne de FORMES ; lire : sa lecture (teintes). Rangée sous ce nom."""
    L.S, L.read_glb = SimpleNamespace(**REGLAGES, near=((np.inf, pres),), far=loin), lire
    blob = bytearray()
    pieces, perdu, dit = L.lighten(A.FAMILLE, path, dict(homes=[]), L.Nowhere(), 0.0, blob, partie)
    ranger(sortie, nom, pieces, blob, dit + (' ; perd trop de loin' if perdu else ''))


def cale():
    """La nappe invisible qui ferme la coque au-dessus de l'eau (shaders/dry_hold.gdshader)."""
    zz = np.linspace(BARQUE.bow + 0.03, BARQUE.stern - 0.03, 24)
    x = np.maximum(BARQUE.large(zz, NAPPE) - 0.004, 0)
    at = np.stack([np.stack([s * x, 0 * x + NAPPE, zz], 1) for s in (-1, 1)], 1).reshape(-1, 3).astype(np.float32)
    k = np.arange(len(zz) - 1)[:, None] * 2
    return brute(CALE, at, np.tile(np.array((0, 1, 0), np.float32), (len(at), 1)), at[:, (0, 2)], np.concatenate([k + (0, 2, 1), k + (1, 2, 3)]))


def brute(nom, at, normal, uv, tris):
    """Une pièce telle quelle, d'une seule forme, dont le jeu fait lui-même la matière."""
    blob = bytearray()

    def store(a):
        blob.extend(np.ascontiguousarray(a).tobytes())
        return [len(blob) - a.nbytes, a.nbytes]
    piece = dict(name=nom, sort='mince', count=len(at), at=store(at), normal=store(normal), uv=store(uv), color=store(np.ones((len(at), 4), np.float32)),
                 away=store(np.zeros((len(at), 2), np.float32)), index=store(L.faced(L.righted(at, normal, tris))), far=[], gone=[])
    return [piece], blob, '%d triangles' % len(tris)


def suite(parts):
    """Les faces de chaque partie numérotées à la suite."""
    base = 0
    for *q, tris in parts:
        yield (*q, tris + base)
        base += len(q[0])


def noms(path):
    data = open(path, 'rb').read()
    return [n['name'] for n in json.loads(data[20:20 + int.from_bytes(data[12:16], 'little')])['nodes']]


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    path, lire, clarte = os.path.join(modeles, MODELE), L.read_glb, clartes(images)
    ranger(sortie, ECUS, *ecus(path))
    ranger(sortie, CALE, *cale())
    for nom, (pres, loin) in FORMES.items():
        alleger(sortie, nom, path, teintes(lire, clarte, VOILES.get(nom)), COQUE if nom == COQUE else 'barque_voile', pres, loin)
