"""Prépare les plantes, les rochers et les pierres choisis (120 à 128) pour le jeu.

  python alleger_nature.py <dossier des modèles> <dossier des images> <sortie> [nom nom …]      (sans nom : tous ceux de MODELES)

<dossier des modèles> contient NN/NN-k.glb (ou NNp, NNrf) ; les images sont celles de matieres_nature.py. Chaque modèle donne
trois formes (src/view/nature_view.gd passe de l'une à l'autre selon la distance) :
  de près       : le bois et la pierre avec leur image et leur relief, les feuilles en cartes ;
  à mi-distance : une seule maille, le bois d'une teinte unie, moins de cartes mais plus grandes ;
  de loin       : de même, en bien moins de faces ;
et, pour ceux de HORIZON, une silhouette peinte, posée face à la caméra. Un rocher garde de loin son image, projetée de ses six
côtés (cube). Les cartes gardées sont agrandies jusqu'à cacher autant que la forme de près, vue des quatre côtés, et reprennent
sa clarté (peser) : un joueur caché ne se voit pas mieux de loin (tests/nature_test.gd le vérifie).
Écrit <sortie>/<nom>.json et .bin, et les images de la famille ; tools/blender/graver_nature.gd range le tout dans
assets/decor/nature. Pour ajouter une plante : une ligne dans MODELES ici, une dans src/view/nature_looks.gd.
Outils : pip install meshoptimizer numba.
"""
import json
import math
import multiprocessing
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '../lieux'), os.path.join(HERE, '../village')]

import meshoptimizer as mo                                              # noqa: E402
import numpy as np                                                     # noqa: E402
from numba import njit                                                  # noqa: E402
from PIL import Image                                                  # noqa: E402
from scipy.sparse import coo_matrix                                     # noqa: E402
from scipy.sparse.csgraph import connected_components                   # noqa: E402

import alleger as _alleger                                             # noqa: E402,F401 (décrit simplify_with_attributes)
import matieres_village                                                # noqa: E402,F401 (ajoute ses matières à celles des lieux)
import matieres_nature                                                 # noqa: E402,F401
from matieres import PAINTS                                            # noqa: E402

# --- Les images -----------------------------------------------------------------------------------------------------------
# Ce qui est découpé (feuilles, herbes, fleurs) tient dans des planches de COTE points, par cases : image -> (colonnes, rangées,
# {case: (planche, x, y, largeur, hauteur)}), en quarts de planche. Une case nouvelle va dans une place libre ; les modèles
# déjà gravés gardent les leurs.
COTE = 1024
CASES = {
    'chenaie': (2, 2, {0: (0, 0, 0, 2, 2), 1: (0, 2, 0, 2, 2), 2: (0, 0, 2, 2, 2), 3: (0, 2, 2, 2, 2)}),
    'aiguille': (2, 2, {0: (1, 0, 0, 2, 2), 1: (1, 2, 0, 2, 2)}),
    'feuillu': (2, 2, {0: (1, 0, 2, 2, 2), 1: (1, 2, 2, 2, 2), 2: (2, 0, 0, 2, 2), 3: (2, 2, 0, 2, 2)}),
    'broussaille': (2, 2, {2: (2, 0, 2, 2, 2), 3: (2, 2, 2, 2, 2)}),
    'lierre': (2, 2, {0: (3, 0, 0, 2, 2), 1: (3, 2, 0, 2, 2), 2: (3, 0, 2, 2, 2), 3: (3, 2, 2, 2, 2)}),
    'palmes': (4, 1, {k: (4, k, 0, 1, 4) for k in range(4)}),
    'fleurs': (4, 2, {k: (5, k % 4, k // 4 * 2, 1, 2) for k in range(8)}),
    'moisson': (4, 2, {k: (6, k % 4, k // 4 * 2, 1, 2) for k in range(8)}),
    'herbe': (4, 1, {k: (7, k, 0, 1, 2) for k in range(4)}),
    'poils': (4, 1, {k: (7, k, 2, 1, 2) for k in range(4)}),
    'eventail': (1, 1, {0: (8, 0, 0, 2, 2)}),
    'baies': (2, 2, {0: (8, 2, 0, 1, 1), 1: (8, 3, 0, 1, 1)}),
    'signe1': (2, 2, {0: (8, 2, 1, 1, 1), 2: (8, 3, 1, 1, 1), 3: (8, 0, 2, 1, 1)}),
}
PLANCHES = 9
ROCHERS = ('roche124_4', 'roche124_5', 'roche124_6')                      # chacun son image, la planche qui suit
COTES = PLANCHES + len(ROCHERS)                                          # la dernière planche : les rochers de loin, un par colonne, six côtés chacun
UNI, LUEUR = 255, 254                                                    # « couches » des faces d'une teinte unie, et de celles qui luisent la nuit
# Ce qui est plein, une couche chacun, dans l'ordre des couches de l'image.
PLEINS = ('ecorce1', 'ecorce2', 'ecorce3', 'mousse', 'stipe', 'lisse', 'fourrure', 'gazon', 'basalte', 'tapis', 'os', 'glacis', 'croute', 'verre', 'roc',
          'schiste', 'cristal', 'bois')
MOUSSES = ('mousse', 'tapis')
SEUIL = 0.42                                                            # sous cette opacité, un point d'une carte ne se dessine pas

# La lumière du jeu est plus sombre et plus froide que celle des planches : un pied de blé ou un creux de feuillage y tombe au noir.
# matière -> (exposant, gain) de son ton : sous 1, l'exposant éclaircit d'abord ce qui est sombre.
CLAIRS = {None: (0.62, 1.0), 'moisson': (0.55, 1.0), 'mousse': (0.80, 1.2), 'tapis': (0.80, 1.2), 'gazon': (0.75, 1.3), 'ecorce1': (0.80, 1.1), 'ecorce2': (0.70, 1.15),
          'ecorce3': (0.85, 1.0), 'bois': (0.80, 1.1), 'lisse': (0.90, 1.0), 'verre': (1.0, 1.0), 'cristal': (0.75, 1.25), 'lierre': (0.72, 0.9), **{r: (1.0, 1.0) for r in ROCHERS}}

# --- Les modèles ----------------------------------------------------------------------------------------------------------
# bois, cartes : les faces pleines et la part des cartes que garde chaque forme (de près, à mi-distance, de loin) ;
# brins : la part des petites plantes au pied, qui s'effacent de loin ; carre : ne garder que ce qui prend racine à moins de tant
# de mètres du milieu, de chaque côté (une touffe dans un champ) ; sans : les matières de la planche qui ne vont pas dans le jeu ;
# clair : un autre éclaircissement que CLAIRS pour ses feuilles ; ecart : de combien (m) le bois peut s'écarter de sa forme, à mi-distance et de loin ; traits : les matières fines (gravures, cristaux) allégées à part, avec
# leurs faces de chaque forme ; gonfle : une pierre allégée reprend la taille qu'elle a perdue, au plus tant de fois.
ARBRE = dict(bois=(3200, 230, 64), cartes=(1.0, 0.45, 0.16), brins=(1.0, 0.5, 0.0))
SAPIN = dict(ARBRE, bois=(1000, 150, 40), cartes=(0.65, 0.33, 0.14))
PALMIER = dict(ARBRE, bois=(2000, 420, 150), cartes=(1.0, 1.0, 1.0), brins=(1.0, 0.25, 0.0), ecart=(0.10, 0.12))
BUISSON = dict(ARBRE, bois=(620, 170, 44), cartes=(1.0, 0.36, 0.08))
ROCHER = dict(ARBRE, bois=(4600, 900, 130), cartes=(0.8, 0.3, 0.0), brins=(0.8, 0.3, 0.0), gonfle=1.12)
HERBE = dict(ARBRE, bois=(0, 0, 0), cartes=(1.0, 0.45, 0.16), brins=(1.0, 0.6, 0.0))
PETITE = dict(bois=(170,), cartes=(1.0,), brins=(1.0,))                    # au ras du sol : la forme de près seulement
MODELES = {
    # Nom dans le jeu -> (modèle choisi, partie ou None, sa place dans le modèle, réglages). Le chiffre final dit la famille.
    'chene_1': ('120-1', None, (0, 0), ARBRE), 'chene_2': ('120-2', None, (0, 0), ARBRE),
    'sapin_1': ('121-1', None, (0, 0), SAPIN), 'sapin_2': ('121-2', None, (0, 0), SAPIN),
    'palmier_1': ('122-1', None, (0, 0), PALMIER), 'palmier_2': ('122-2', None, (0, 0), PALMIER), 'palmier_3': ('122-3', None, (0, 0), PALMIER),
    'buisson_1': ('123-1', None, (0, 0), BUISSON), 'buisson_2': ('123-2', None, (0, 0), BUISSON),
    'buisson_4': ('123-4', None, (0, 0), BUISSON), 'buisson_5': ('123-5', None, (0, 0), BUISSON), 'buisson_6': ('123-6', None, (0, 0), dict(BUISSON, cartes=(0.6, 0.20, 0.055))),
    'rocher_3': ('124-3', None, (0, 0), dict(ROCHER, bois=(6500, 1100, 150))), 'rocher_4': ('124-4', None, (0, 0), ROCHER),
    'rocher_5': ('124-5', None, (0, 0), ROCHER), 'rocher_6': ('124-6', None, (0, 0), ROCHER),
    'herbes_1': ('125-1', 'hautes', (0, 0), HERBE), 'herbes_3': ('125-3', 'hautes', (0, 0), HERBE),
    **{'%s_%d' % (nom, k): ('126-%d' % k, nom, (x, 0), dict(HERBE, carre=0.80, sans=('terre',)))
       for nom, x in (('ble', -9.6), ('seigle', -3.2), ('orge', 3.2), ('chanvre', 9.6)) for k in (2, 3)},
    **{'bord_%d' % k: ('126-%d' % k, 'ble', (-9.6, 2.32), dict(HERBE, carre=0.75, cartes=(1.0, 0.6, 0.35), sans=('terre', 'moisson'))) for k in (2, 3)},      # les fleurs au bord d'un champ
    'geant': ('127-1', 'geant', (0, 0), dict(ARBRE, bois=(6500, 1500, 420), cartes=(1.0, 0.9, 0.7))),
    'mort': ('127-1', 'mort', (16.75, 0), dict(ARBRE, bois=(4200, 700, 130))),
    'bouleau': ('127-1', 'bouleau', (26.05, 0), ARBRE), 'erable': ('127-1', 'erable', (36.0, 0), dict(ARBRE, clair=(0.85, 1.0))),
    'pommier': ('127-1', 'pommier', (46.0, 0), dict(ARBRE, bois=(2600, 420, 90))),
    'pierre_1': ('128-1', 'pierre', (0, 0), dict(ROCHER, bois=(3000, 500, 120), traits={'lisse': (3000, 900, 0), 'cristal': (800, 300, 0)})),
    'pierre_2': ('128-1', 'soeur', (4.0, 0), dict(ROCHER, bois=(3000, 500, 120), traits={'lisse': (3000, 200, 0), 'cristal': (800, 200, 0)})),
    'cristal': ('128-1', 'cristal', (9.0, 0), dict(ROCHER, bois=(4000, 700, 160), traits={'cristal': (1300, 500, 160)})),
    # Les petites choses du sol (src/world/ground_style.gd, DETAILS).
    **{nom: ('144-1', nom, (0, 0), PETITE) for nom in ('bruyere', 'fougerette', 'touffe', 'ardoises', 'pommes_de_pin')},
    'ardoise': ('144-1', 'ardoise', (0, 0), PETITE), 'champignons': ('144-1', 'champignons', (0, 0), dict(PETITE, bois=(420,))),
    **{nom: ('144-3', nom, (0, 0), PETITE) for nom in ('armerie', 'oyat', 'etoile_de_mer', 'bois_flotte')},
    **{nom: ('144-3', nom, (0, 0), dict(PETITE, clair=(0.25, 1.0))) for nom in ('galet', 'galets')},      # sur un sable presque blanc
    'crabe': ('144-3', 'crabe', (0, 0), dict(PETITE, bois=(420,))),
    'coquillages': ('144-3', 'coquillages', (0, 0), dict(PETITE, bois=(560,))),
}
CUBES = ('rocher_3', 'rocher_4', 'rocher_5', 'rocher_6')                    # leur colonne dans la planche COTES
HORIZON = ('chene_1', 'chene_2', 'sapin_1', 'sapin_2', 'palmier_1', 'palmier_2', 'palmier_3', 'bouleau', 'erable', 'pommier')      # une silhouette peinte au-delà
SILHOUETTE = 256                                                        # son côté (points)
BRINS = ('fleurs', 'herbe', 'poils')                                      # au pied d'un arbre, sur son tronc : ils s'effacent de loin ; seuls dans leur touffe, ils la font
PRES, SEXTANT = 48.0, 4                                                  # points par mètre et côtés d'où l'on pèse une forme
HOMME = (0.2, 1.8)                                                      # m : entre ces hauteurs, ce qui cache un homme debout
BASSE = 3.2                                                             # m : une plante plus basse (buisson, herbe, culture) sert de cachette

KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def lire(path, partie=None):
    """Les morceaux du modèle : (matière, places, normales, points d'image, teintes, faces)."""
    data = open(path, 'rb').read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc, body = json.loads(data[20:20 + length]), data[28 + length:]

    def read(k):
        a = doc['accessors'][k]
        view = doc['bufferViews'][a['bufferView']]
        wide, kind = WIDTHS[a['type']], KINDS[a['componentType']]
        out = np.frombuffer(body, kind, a['count'] * wide, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
        return (out / float(np.iinfo(kind).max) if a.get('normalized') else out).astype(np.float32 if kind != np.uint32 and wide > 1 else out.dtype)
    out = []
    for node in doc['nodes']:
        if 'mesh' not in node or partie not in (None, node.get('name')):
            continue
        for p in doc['meshes'][node['mesh']]['primitives']:
            got = p['attributes']
            out.append((doc['materials'][p['material']]['name'], read(got['POSITION']), read(got['NORMAL']), read(got['TEXCOORD_0']), read(got['COLOR_0'])[:, :3],
                        read(p['indices']).ravel().astype(np.int64).reshape(-1, 3)))
    return out


def lineaire(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def planches(images, sortie):
    """Les planches de cartes, assemblées des cases ; écrites en feuilles_<n>.png."""
    pages = [np.zeros((COTE, COTE, 4), np.uint8) for _ in range(PLANCHES)]
    q = COTE // 4
    for nom, (nx, ny, cases) in CASES.items():
        im = Image.open('%s/%s_a.png' % (images, nom)).convert('RGBA')
        w, h = im.width // nx, im.height // ny
        for k, (page, x, y, large, haut) in cases.items():
            one = im.crop((k % nx * w, k // nx * h, k % nx * w + w, k // nx * h + h))
            one = Image.merge('RGBA', [c.resize((large * q, haut * q), Image.LANCZOS) for c in one.split()])
            pages[page][y * q:(y + haut) * q, x * q:(x + large) * q] = np.asarray(one)
    for nom in ROCHERS:
        im = Image.open('%s/%s_a.png' % (images, nom)).convert('RGB').resize((COTE, COTE), Image.LANCZOS)
        pages.append(np.dstack([np.asarray(im), np.full((COTE, COTE), 255, np.uint8)]))
    if sortie:
        for k, page in enumerate(pages):
            Image.fromarray(page, 'RGBA').save('%s/feuilles_%d.png' % (sortie, k))
    return pages


# --- Peser et peindre une forme -------------------------------------------------------------------------------------------

@njit(cache=True)
def _peindre(P, UV, C, L, pages, W, H, bande, rgb, z):
    """Dessine les faces (x, y en points, z vers l'œil) : couleur linéaire, sans lumière. bande : la planche réduite n fois."""
    side = pages.shape[1]
    for t in range(len(P)):
        ax, ay, bx, by, cx, cy = P[t, 0, 0], P[t, 0, 1], P[t, 1, 0], P[t, 1, 1], P[t, 2, 0], P[t, 2, 1]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-9:
            continue
        x0, x1 = max(int(math.floor(min(ax, bx, cx))), 0), min(int(math.ceil(max(ax, bx, cx))), W - 1)
        y0, y1 = max(int(math.floor(min(ay, by, cy))), 0), min(int(math.ceil(max(ay, by, cy))), H - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                u = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area
                v = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area
                w = 1 - u - v
                if u < 0 or v < 0 or w < 0:
                    continue
                d = u * P[t, 0, 2] + v * P[t, 1, 2] + w * P[t, 2, 2]
                if d <= z[y, x]:
                    continue
                r = g = b = 1.0
                if L[t] < 254:
                    tu, tv = u * UV[t, 0, 0] + v * UV[t, 1, 0] + w * UV[t, 2, 0], u * UV[t, 0, 1] + v * UV[t, 1, 1] + w * UV[t, 2, 1]
                    i, k = int((tv - math.floor(tv)) * side) % side, int((tu - math.floor(tu)) * side) % side
                    if pages[L[t], i, k, 3] < 0.42:
                        continue
                    r, g, b = pages[L[t], i, k, 0], pages[L[t], i, k, 1], pages[L[t], i, k, 2]
                z[y, x] = d
                rgb[y, x, 0] = r * (u * C[t, 0, 0] + v * C[t, 1, 0] + w * C[t, 2, 0])
                rgb[y, x, 1] = g * (u * C[t, 0, 1] + v * C[t, 1, 1] + w * C[t, 2, 1])
                rgb[y, x, 2] = b * (u * C[t, 0, 2] + v * C[t, 1, 2] + w * C[t, 2, 2])


class Forme:
    """Une maille : places, normales, points d'image, teintes, planche ou couche de chaque sommet, faces."""

    def __init__(self, at=None, normal=None, uv=None, tint=None, layer=None, tris=None):
        vide = lambda k, t=np.float32: np.zeros((0, k), t)
        self.at, self.normal, self.uv, self.tint = (vide(3) if at is None else at, vide(3) if normal is None else normal, vide(2) if uv is None else uv, vide(3) if tint is None else tint)
        self.layer, self.tris = np.zeros(0, int) if layer is None else np.asarray(layer), vide(3, np.int64) if tris is None else tris

    def plus(self, autre):
        n = len(self.at)
        return Forme(*(np.concatenate([a, b]) for a, b in ((self.at, autre.at), (self.normal, autre.normal), (self.uv, autre.uv), (self.tint, autre.tint), (self.layer, autre.layer), (self.tris, autre.tris + n))))

    def serre(self):
        """Sans les sommets dont aucune face ne se sert."""
        used, turn = np.unique(self.tris, return_inverse=True)
        return Forme(self.at[used], self.normal[used], self.uv[used], self.tint[used], self.layer[used], turn.reshape(-1, 3))

    def vue(self, cap, pages, cadre, pas):
        """L'image de la forme vue de ce côté : (couleur, touché)."""
        c, s = math.cos(cap), math.sin(cap)
        x = self.at[:, 0] * c - self.at[:, 2] * s
        d = self.at[:, 0] * s + self.at[:, 2] * c
        W, H = int(math.ceil(2 * cadre[0] * pas)), int(math.ceil((cadre[2] - cadre[1]) * pas))
        p = np.stack([(x + cadre[0]) * pas, (cadre[2] - self.at[:, 1]) * pas, d], 1).astype(np.float64)
        rgb, z = np.zeros((H, W, 3)), np.full((H, W), -1e9)
        t = self.tris
        _peindre(p[t], self.uv[t].astype(np.float64), self.tint[t].astype(np.float64), self.layer[t[:, 0]].astype(np.int64), pages, W, H, 1, rgb, z)
        return rgb, z > -1e8


def peser(forme, pages, cadre, pas=PRES):
    """Ce que la forme cache (m², en moyenne de ses côtés), la couleur qu'on en voit, et ce qu'elle cache à hauteur d'homme."""
    cache, couleur, homme = 0.0, np.zeros(3), 0.0
    for k in range(SEXTANT):
        rgb, on = forme.vue(math.pi * k / SEXTANT, pages, cadre, pas)
        cache += on.sum() / pas ** 2 / SEXTANT
        couleur += rgb[on].sum(0) / pas ** 2 / SEXTANT
        y = [int(np.clip((cadre[2] - h) * pas, 0, len(on))) for h in HOMME]
        homme += on[y[1]:y[0]].sum() / pas ** 2 / SEXTANT
    return cache, couleur / max(cache, 1e-6), homme


# --- Alléger --------------------------------------------------------------------------------------------------------------

def morceaux(count, tris):
    a, b = np.concatenate([tris[:, 0], tris[:, 1]]), np.concatenate([tris[:, 1], tris[:, 2]])
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (count, count)), False)[1]


def endroits(at):
    return np.unique(np.round(at * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def aires(at, tris):
    return np.linalg.norm(np.cross(at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]), axis=1) / 2


def droites(f):
    """Une face regarde du côté de ses normales : les outils en tournent parfois à l'envers."""
    v = f.at[f.tris]
    envers = np.einsum('tkc,tc->t', f.normal[f.tris], np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])) < 0
    f.tris[envers] = f.tris[envers][:, ::-1]
    return f


def simplifier(f, but, ecart, poids=(0.4, 0.25, 4.0)):
    """La même maille en « but » faces au plus, sans s'écarter de plus de « ecart » (m) ; elle garde ses coutures d'image. poids : de la
    normale, de la teinte et du point d'image, qui ne doit pas s'étirer."""
    if len(f.tris) <= but:
        return f
    extra = np.concatenate([f.normal, f.tint, f.uv], 1).astype(np.float32)
    out = np.zeros(f.tris.size, np.uint32)
    n = mo.simplify_with_attributes(out, np.ascontiguousarray(f.tris.ravel().astype(np.uint32)), np.ascontiguousarray(f.at.astype(np.float32)), extra,
                                    np.array([poids[0] * ecart] * 3 + [poids[1] * ecart] * 3 + [poids[2] * ecart] * 2, np.float32), target_index_count=but * 3, target_error=ecart,
                                    options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
    return Forme(f.at, f.normal, f.uv, f.tint, f.layer, out[:n].astype(np.int64).reshape(-1, 3)).serre()


def separer(f, mat):
    """Les faces de cette matière, puis les autres."""
    on = f.layer[f.tris[:, 0]] == PLEINS.index(mat)
    return [Forme(f.at, f.normal, f.uv, f.tint, f.layer, f.tris[keep]).serre() for keep in (on, ~on)]


def lisser(at, tris):
    """Des normales arrondies."""
    v = at[tris]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    out = np.zeros_like(at, dtype=np.float64)
    for k in range(3):
        np.add.at(out, tris[:, k], n)
    return (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)).astype(np.float32)


def uni(f, clartes, but, ecart, couche=UNI):
    """Le bois et la pierre de loin : ni image ni couture, la teinte moyenne de la matière."""
    if len(f.tris) == 0 or but == 0:
        return Forme()
    spot = endroits(f.at)
    n = spot.max() + 1
    count = np.maximum(np.bincount(spot, minlength=n), 1)[:, None]
    tint = f.tint * clartes[f.layer]
    mean = lambda a: np.stack([np.bincount(spot, a[:, k], n) for k in range(a.shape[1])], 1) / count
    at, tint = mean(f.at).astype(np.float32), mean(tint).astype(np.float32)
    t = spot[f.tris]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    if len(t) > but:
        out = np.zeros(t.size, np.uint32)
        k = mo.simplify_with_attributes(out, np.ascontiguousarray(t.ravel().astype(np.uint32)), np.ascontiguousarray(at), np.ascontiguousarray(tint), np.array([0.5 * ecart] * 3, np.float32),
                                        target_index_count=but * 3, target_error=ecart, options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
        t = out[:k].astype(np.int64).reshape(-1, 3)
    return Forme(at, lisser(at, t), np.zeros((n, 2), np.float32), tint, np.full(n, couche), t).serre()


def plier(f, forme):
    """Les rameaux pliés, les palmes et les éventails en moins de faces : ceux qui sont une grille par ses rangées et ses colonnes, les autres (de loin)
    par la surface courbe qui les suit au plus près. Une carte plate reste comme elle est."""
    if len(f.tris) == 0:
        return f
    who = np.unique(morceaux(len(f.at), f.tris), return_inverse=True)[1].ravel()
    order = np.argsort(who, kind='stable')
    ends = np.searchsorted(who[order], np.arange(who.max() + 2))
    kept, plain = [], np.ones(who.max() + 1, bool)
    f = Forme(f.at.copy(), f.normal.copy(), f.uv.copy(), f.tint, f.layer, f.tris)
    for k in range(who.max() + 1):
        mine = order[ends[k]:ends[k + 1]]
        if len(mine) <= 4:
            continue
        q = np.round(f.uv[mine], 4)
        us, vs = np.unique(q[:, 0]), np.unique(q[:, 1])
        if len(us) * len(vs) == len(mine):
            grid = mine[np.lexsort((q[:, 0], q[:, 1]))].reshape(len(vs), len(us))
            grid = grid if len(vs) >= len(us) else grid.T                          # les rangées suivent la longueur
            rows = {0: max(2, (len(grid) + 1) // 2), 1: max(2, (len(grid) + 2) // 3), 2: 2 if len(grid) < 7 else 3}[forme]
            grid = grid[np.round(np.linspace(0, len(grid) - 1, rows)).astype(int)]
            grid = grid[:, [0, -1]] if forme else grid
        elif forme:
            (u0, v0), (u1, v1) = q.min(0), q.max(0)
            a, b = (q[:, 0] - u0) / max(u1 - u0, 1e-6), (q[:, 1] - v0) / max(v1 - v0, 1e-6)
            base = lambda a, b: np.stack([np.ones_like(a), a, b, a * b, a * a, b * b], 1)
            fit = np.linalg.lstsq(base(a, b), f.at[mine], rcond=None)[0]
            cols = 3 if forme == 1 else 2
            a, b = (g.ravel() for g in np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, 2)))
            grid = mine[:cols * 2]                                                    # ses premiers sommets servent aux coins
            f.at[grid], f.uv[grid] = base(a, b) @ fit, np.stack([u0 + a * (u1 - u0), v0 + b * (v1 - v0)], 1)
            f.normal[grid] = f.normal[mine].mean(0)
            grid = grid.reshape(2, cols)
        else:
            continue
        plain[k] = False
        a, b, c, d = grid[:-1, :-1].ravel(), grid[:-1, 1:].ravel(), grid[1:, 1:].ravel(), grid[1:, :-1].ravel()
        kept.append(np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]))
    return Forme(f.at, f.normal, f.uv, f.tint, f.layer, np.concatenate(kept + [f.tris[plain[who[f.tris[:, 0]]]]])).serre()


def choisir(f, part):
    """La part des cartes à garder : les plus grandes d'abord, et loin les unes des autres. Rend le rang de chaque morceau (-1 : ôté) et son milieu."""
    who = np.unique(morceaux(len(f.at), f.tris), return_inverse=True)[1].ravel()
    n = who.max() + 1
    count = np.bincount(who, minlength=n)[:, None]
    mid = np.stack([np.bincount(who, f.at[:, k], n) for k in range(3)], 1) / count
    size = np.sqrt(np.maximum(np.bincount(who[f.tris[:, 0]], aires(f.at, f.tris), n), 1e-9))
    want = max(1, int(round(n * part)))
    if want >= n:
        return who, mid, np.ones(n, bool)
    kept, away = np.zeros(n, bool), np.full(n, 1e9)
    k = int(size.argmax())
    for _ in range(want):
        kept[k] = True
        away = np.minimum(away, np.linalg.norm(mid - mid[k], axis=1))
        k = int(np.where(kept, -1, np.minimum(away, 2.0) * size).argmax())
    return who, mid, kept


def agrandir(f, who, mid, kept, fois, coeur):
    """Les cartes gardées, « fois » plus grandes ; leur milieu rentre d'autant vers le cœur, pour que la touffe garde son tour."""
    size = np.zeros(len(mid))
    np.maximum.at(size, who, np.linalg.norm(f.at - mid[who], axis=1))
    out = mid - coeur
    wide = np.linalg.norm(out, axis=1, keepdims=True)
    back = np.minimum((fois - 1) * size[:, None] * 0.62, wide * 0.45)
    to = mid - out / np.maximum(wide, 1e-6) * back
    at = to[who] + (f.at - mid[who]) * fois
    return Forme(at.astype(np.float32), f.normal, f.uv, f.tint, f.layer, f.tris[kept[who[f.tris[:, 0]]]]).serre()


CASE = (COTE // 4, COTE // 6)                                                # un côté d'un rocher dans la planche COTES (points)
AXES = ((0, 2, 1), (2, 0, 1), (0, 1, 2))                                   # (à droite, vers l'œil, en haut) de chaque paire de côtés


def cube(f, pages, colonne, page):
    """Peint la pierre vue de ses six côtés dans sa colonne de « page » ; rend le cadre de chaque côté."""
    low, high = f.at.min(0) - 0.02, f.at.max(0) + 0.02
    for side in range(6):
        r, d, u = AXES[side // 2]
        sign = 1 if side % 2 == 0 else -1
        W, H = CASE[0] * 2, CASE[1] * 2
        p = np.stack([(f.at[:, r] - low[r]) / (high[r] - low[r]) * W, (high[u] - f.at[:, u]) / (high[u] - low[u]) * H, f.at[:, d] * sign], 1).astype(np.float64)
        rgb, z = np.zeros((H, W, 3)), np.full((H, W), -1e9)
        _peindre(p[f.tris], f.uv[f.tris].astype(np.float64), f.tint[f.tris].astype(np.float64), f.layer[f.tris[:, 0]].astype(np.int64), pages, W, H, 1, rgb, z)
        on = z > -1e8
        for _ in range(40):                                                    # le bord déborde : pas de liseré vide
            n = sum(np.roll(on, s, a).astype(float) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
            more = sum(np.roll(np.where(on[..., None], rgb, 0), s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
            new = ~on & (n > 0)
            rgb[new] = (more / np.maximum(n, 1)[..., None])[new]
            on |= new
        x, y = colonne * CASE[0], side * CASE[1]
        page[y:y + CASE[1], x:x + CASE[0]] = rgb.reshape(CASE[1], 2, CASE[0], 2, 3).mean((1, 3))
    return low, high


def projeter(f, low, high, colonne):
    """Chaque face prend le côté qu'elle regarde ; ses sommets, leur point dans la planche COTES."""
    v = f.at[f.tris]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    pair = np.abs(n[:, [2, 0, 1]]).argmax(1)                                    # d'après AXES : vers z, vers x, vers y
    side = pair * 2 + (n[np.arange(len(n)), np.array([2, 0, 1])[pair]] < 0)
    key = (f.tris * 6 + side[:, None]).ravel()
    used, turn = np.unique(key, return_inverse=True)
    old, side = used // 6, used % 6
    r, u = np.array([a[0] for a in AXES])[side // 2], np.array([a[2] for a in AXES])[side // 2]
    at = f.at[old]
    k = np.arange(len(at))
    half = 0.5 / np.array(CASE)
    a = np.clip((at[k, r] - low[r]) / (high[r] - low[r]), half[0], 1 - half[0])
    b = np.clip((high[u] - at[k, u]) / (high[u] - low[u]), half[1], 1 - half[1])
    uv = np.stack([(colonne + a) * CASE[0] / COTE, (side + b) * CASE[1] / COTE], 1).astype(np.float32)
    return Forme(at, f.normal[old], uv, np.ones_like(at), np.full(len(at), COTES), turn.reshape(-1, 3))


def coeur_de(f):
    w = aires(f.at, f.tris)
    m = f.at[f.tris].mean(1)
    return (m * w[:, None]).sum(0) / max(w.sum(), 1e-9)


# --- Un modèle ------------------------------------------------------------------------------------------------------------

def eclaircir(mat, tint, feuilles=CLAIRS[None]):
    power, gain = CLAIRS.get(mat, feuilles)
    tone = np.maximum(tint.mean(1, keepdims=True), 1e-4)
    return np.clip(tint / tone * tone ** power * gain, 0, 1.5).astype(np.float32)


def ranger(nom, modeles):
    """Le modèle choisi, ramené à sa place : (pleins, cartes, brins)."""
    numero, partie, place, reglages = MODELES[nom]
    n = numero.split('-')[0]
    path = next(p for d in ('p', 'rf', '') for p in ['%s/%s%s/%s.glb' % (modeles, n, d, numero)] if os.path.exists(p))
    lots = [Forme(), Forme(), Forme()]
    noms = [m for m, *_ in lire(path, partie)]
    seules = not any(m in PLEINS + ROCHERS for m in noms if m not in reglages.get('sans', ()))
    for mat, at, normal, uv, tint, tris in lire(path, partie):
        if mat in reglages.get('sans', ()):
            continue
        tint = eclaircir(mat, tint, reglages.get('clair', CLAIRS[None]))
        at = at - np.array((place[0], 0, place[1]), np.float32)
        if mat in CASES:
            nx, ny, cases = CASES[mat]
            who = morceaux(len(at), tris)
            count = np.maximum(np.bincount(who), 1)
            case = (np.clip((np.bincount(who, uv[:, 0]) / count * nx).astype(int), 0, nx - 1) + nx * np.clip((np.bincount(who, uv[:, 1]) / count * ny).astype(int), 0, ny - 1))[who]
            page, x, y, large, haut = np.array([cases[k] for k in case]).T
            new = np.stack([(x + (uv[:, 0] * nx - case % nx) * large) / 4, (y + (uv[:, 1] * ny - case // nx) * haut) / 4], 1).astype(np.float32)
            f = Forme(at, normal, new, tint, page, tris)
            if 'carre' in reglages:
                low = np.full(who.max() + 1, 1e9)
                np.minimum.at(low, who, at[:, 1])
                foot = at[:, 1] < low[who] + 0.05
                c = np.maximum(np.bincount(who, foot, len(low)), 1)
                root = np.stack([np.bincount(who, at[:, k] * foot, len(low)) / c for k in (0, 2)], 1)
                f.tris = tris[(np.abs(root).max(1) < reglages['carre'])[who[tris[:, 0]]]]
                f = f.serre()
            lot = 2 if mat in BRINS and not seules else 1
        elif mat in ROCHERS:
            f, lot = droites(Forme(at, normal, uv, tint, np.full(len(at), len(PLEINS) + ROCHERS.index(mat)), tris)), 0
        else:
            f, lot = droites(Forme(at, normal, uv, tint, np.full(len(at), PLEINS.index(mat)), tris)), 0
        f.tris = f.tris[f.at[f.tris][:, :, 1].max(1) > -0.12]                      # ce qui est enterré
        lots[lot] = lots[lot].plus(f)
    return [lot.serre() if len(lot.tris) else lot for lot in lots]


def teindre(tint, layer):
    """La couleur des sommets telle que la lit nature_common.gdshaderinc : la racine du ton (moyenne des trois couleurs), les parts du rouge et du vert, la couche."""
    tone = np.clip(tint.mean(1), 0, 1)
    share = tint / np.maximum(tint.sum(1, keepdims=True), 1e-6)
    return np.stack([np.maximum(np.sqrt(tone), 1 / 255), share[:, 0], share[:, 1], layer / 255.0], 1).astype(np.float32)


def images_de(images, noms, cote):
    """Ces images en couleurs linéaires, au même côté."""
    return np.stack([np.dstack([lineaire(np.asarray(Image.open('%s/%s_a.png' % (images, m)).convert('RGB').resize((cote, cote), Image.BOX), np.float64) / 255), np.ones((cote, cote))]) for m in noms])


def silhouette(f, pages, cadre, path):
    """La forme entière vue de côté, peinte sans lumière : quatre fois plus grande, puis réduite."""
    pas = SILHOUETTE * 4 / max(2 * cadre[0], cadre[2] - cadre[1])
    rgb, on = f.vue(0.0, pages, cadre, pas)
    side = SILHOUETTE * 4
    big = np.zeros((side, side, 4))
    h, w = min(side, on.shape[0]), min(side, on.shape[1])
    y, x = side - h, (side - w) // 2                                             # le pied en bas, le tronc au milieu
    big[y:, x:x + w, :3], big[y:, x:x + w, 3] = (rgb * on[..., None])[:h, :w], on[:h, :w]
    small = big.reshape(SILHOUETTE, 4, SILHOUETTE, 4, 4).mean((1, 3))
    ink, full = small[..., :3] / np.maximum(small[..., 3:], 1e-6), small[..., 3] > 0.02
    for _ in range(SILHOUETTE // 2):                                            # la couleur déborde sous le vide : pas de liseré sombre
        n = sum(np.roll(full, s, a).astype(float) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        more = sum(np.roll(np.where(full[..., None], ink, 0), s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        new = ~full & (n > 0)
        ink[new] = (more / np.maximum(n, 1)[..., None])[new]
        full |= new
    Image.fromarray(np.dstack([srgb(ink) * 255, small[..., 3] * 255]).round().astype(np.uint8), 'RGBA').save(path)


PAGES, CLARTES = None, None                                               # partagées entre les cœurs


def alleger(nom, modeles, images, sortie):
    numero, partie, place, reglages = MODELES[nom]
    pages, clartes = PAGES, CLARTES
    plein, cartes, brins = ranger(nom, modeles)
    tout = len(plein.tris) + len(cartes.tris) + len(brins.tris)
    # La forme entière, telle que la planche la montre : la référence de peser().
    entiere = uni(plein, clartes, 10 ** 9, 0.0).plus(cartes).plus(brins) if len(plein.tris) else cartes.plus(brins)
    low, high = entiere.at.min(0), entiere.at.max(0)
    cadre = (float(np.hypot(np.abs([low[0], high[0]]).max(), np.abs([low[2], high[2]]).max())) + 0.1, float(max(low[1], -0.1)), float(high[1]) + 0.1)
    nue = uni(plein, clartes, 10 ** 9, 0.0).plus(cartes) if len(plein.tris) else entiere      # sans les brins : la référence de loin
    combien = len(reglages['cartes'])                                          # de formes
    vise = [peser(nue if reglages['brins'][k] == 0 else entiere, pages, cadre) for k in range(combien)]
    boite = None
    if nom in CUBES:
        used, turn = np.unique(plein.layer, return_inverse=True)
        column = np.zeros((COTE, COTE, 3))
        boite = cube(Forme(plein.at, plein.normal, plein.uv, plein.tint, turn.ravel(), plein.tris), images_de(images, [(PLEINS + ROCHERS)[k] for k in used], COTE), CUBES.index(nom), column)
        x = CUBES.index(nom) * CASE[0]
        Image.fromarray((srgb(column[:, x:x + CASE[0]]) * 255).round().astype(np.uint8), 'RGB').save('%s/cotes_%s.png' % (sortie, nom))
        pages = pages.copy()
        half = column.reshape(COTE // 2, 2, COTE // 2, 2, 3).mean((1, 3))
        pages[COTES, ..., :3], pages[COTES, ..., 3] = half, 1.0
    fins = {}
    for mat in reglages.get('traits', ()):
        fins[mat], plein = separer(plein, mat)
    formes, dit, coeur = [], [], coeur_de(cartes) if len(cartes.tris) else np.zeros(3)
    for k in range(combien):
        but, teinte, homme = vise[k]
        if k == 0:
            bois = simplifier(plein, reglages['bois'][0], 0.05)
        else:
            bois = uni(plein, clartes, reglages['bois'][k], reglages.get('ecart', (0.12, 0.40))[k - 1])
            if boite:
                bois = projeter(bois, *boite, CUBES.index(nom))
        for mat, trait in fins.items():
            faces = reglages['traits'][mat][k]
            bois = bois.plus(uni(trait, clartes, faces, (0.03, 0.15)[k - 1], LUEUR if mat == 'cristal' else UNI) if k else simplifier(trait, faces, 0.01))
        feuilles = plier(cartes, k)
        herbes = Forme()
        if reglages['brins'][k] > 0 and len(brins.tris):
            less = plier(brins, k)
            herbes = agrandir(less, *choisir(less, reglages['brins'][k]), 1 / math.sqrt(reglages['brins'][k]), np.zeros(3))
        fois = 1.0
        sol = uni(bois, clartes, 10 ** 9, 0.0) if k == 0 else bois               # le bois de près, pour la pesée
        if len(feuilles.tris):
            who, mid, kept = choisir(feuilles, reglages['cartes'][k])
            if reglages['cartes'][k] < 1.0 or k:                              # agrandies jusqu'à cacher autant que la forme entière
                a, b = 1.0, 3.2
                part = 1.0 if k else 0.97
                for _ in range(7):
                    fois = (a + b) / 2
                    c, _, h = peser(sol.plus(agrandir(feuilles, who, mid, kept, fois, coeur)).plus(herbes), pages, cadre)
                    if c < but * part or cadre[2] < BASSE and h < homme * part:
                        a = fois
                    else:
                        b = fois
            feuilles = agrandir(feuilles, who, mid, kept, fois, coeur)
        cache, vue, h = peser(sol.plus(feuilles).plus(herbes), pages, cadre)
        if k and 'gonfle' in reglages:
            g = min(max(math.sqrt(but / cache), 1.0), reglages['gonfle'])
            bois.at = bois.at * np.float32(g)
            cache, vue, h = peser(bois.plus(feuilles).plus(herbes), pages, cadre)
        elif k and len(bois.tris) and cadre[2] > BASSE and h < homme:          # un tronc qui a perdu ses bosses reprend leur épaisseur
            bois.at = bois.at + bois.normal * np.float32((1, 0, 1)) * np.float32(min((homme - h) / (HOMME[1] - HOMME[0]) / 2, 0.08))
            cache, vue, h = peser(bois.plus(feuilles).plus(herbes), pages, cadre)
        gain = np.clip(teinte / np.maximum(vue, 1e-4), 0.6, 1.7) if k else np.ones(3)
        minces = feuilles.plus(herbes)
        if k:
            minces.tint, bois.tint = np.clip(minces.tint * gain, 0, 1).astype(np.float32), np.clip(bois.tint * gain, 0, 1).astype(np.float32)
        formes.append((bois, minces))
        dit.append('%d+%d (x%.2f, cache %.0f %%, un homme %.0f %%)' % (len(bois.tris), len(minces.tris), fois, 100 * cache / but, 100 * h / max(homme, 1e-6)))
    if nom in HORIZON:
        silhouette(entiere, pages, cadre, '%s/silhouette_%s.png' % (sortie, nom))
    blob, pieces = bytearray(), []

    def store(array):
        blob.extend(array.tobytes())
        return [len(blob) - array.nbytes, array.nbytes]

    def piece(f, sorte, k):
        if len(f.tris) == 0:
            return
        index = np.zeros(f.tris.size, np.uint32)
        mo.optimize_vertex_cache(index, np.ascontiguousarray(f.tris.ravel().astype(np.uint32)), vertex_count=len(f.at))
        used, first = np.unique(index, return_index=True)
        order = used[np.argsort(first)]
        turn = np.zeros(len(f.at), np.int32)
        turn[order] = np.arange(len(order))
        t = turn[index].reshape(-1, 3)[:, (0, 2, 1)]                              # Godot voit l'avant d'une face dans l'autre sens que le .glb
        pieces.append(dict(name='%s_%s%d' % (nom, sorte, k), sort=sorte, form=k, count=len(order), at=store(f.at[order].astype(np.float32)), normal=store(f.normal[order].astype(np.float32)),
                           uv=store(f.uv[order].astype(np.float32)), color=store(teindre(np.clip(f.tint[order], 0, 1), f.layer[order])), index=store(np.ascontiguousarray(t).ravel().astype(np.int32)), far=[], gone=[]))
    for k, (bois, minces) in enumerate(formes):
        if k == 0:
            piece(bois.serre() if len(bois.tris) else bois, 'bois', 0)
            piece(minces.serre() if len(minces.tris) else minces, 'feuilles', 0)
        else:
            piece(bois.plus(minces).serre(), 'feuilles', k)
    json.dump(dict(family='nature', pieces=pieces, frame=[round(c, 3) for c in cadre], horizon=nom in HORIZON), open('%s/%s.json' % (sortie, nom), 'w'))
    open('%s/%s.bin' % (sortie, nom), 'wb').write(blob)
    return '%-11s %s : %d faces ; %s' % (nom, numero, tout, ' ; '.join(dit))


def matieres():
    """Les réglages de chaque couche : celles des pleins, puis celles des rochers (« macro » : leur planche)."""
    out = []
    for k, m in enumerate(PLEINS + ROCHERS):
        p = PAINTS[m] if m in PAINTS else dict(rough=0.92, spec=0.2, bump=1.0)
        out.append(dict(name=m, rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0), glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0),
                        rim=p.get('rim', 0.0), macro=PLANCHES + k - len(PLEINS) if m in ROCHERS else -1))
    return out


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    noms = sys.argv[4:] or list(MODELES)
    feuilles = planches(images, sortie)
    PAGES = np.stack([np.asarray(Image.fromarray(p, 'RGBA').resize((COTE // 2, COTE // 2), Image.BOX), np.float64) / 255 for p in feuilles] + [np.zeros((COTE // 2, COTE // 2, 4))])
    PAGES[..., :3] = lineaire(PAGES[..., :3])
    CLARTES = images_de(images, PLEINS + ROCHERS, 64)[..., :3].mean((1, 2)).astype(np.float32)
    json.dump(dict(pleins=list(PLEINS), planches=COTES + 1, matieres=matieres(), silhouettes=list(HORIZON)), open(sortie + '/famille.json', 'w'))
    with multiprocessing.get_context('fork').Pool(min(3, len(noms))) as pool:
        for ligne in pool.starmap(alleger, [(nom, modeles, images, sortie) for nom in noms], 1):
            print(ligne, flush=True)
    page = np.full((COTE, COTE, 3), 128, np.uint8)                               # les côtés des rochers, réunis
    for k, nom in enumerate(CUBES):
        if os.path.exists('%s/cotes_%s.png' % (sortie, nom)):
            page[:, k * CASE[0]:(k + 1) * CASE[0]] = np.asarray(Image.open('%s/cotes_%s.png' % (sortie, nom)))
    Image.fromarray(page, 'RGB').save('%s/feuilles_%d.png' % (sortie, COTES))
