"""Prépare les objets choisis (charrettes, tonneaux, étals, foin…) pour le jeu : leurs faces cachées ôtées, leurs formes
lointaines et leurs matières rangées en couches, avec les outils des villages côtiers (../lieux/alleger_lieu.py).

  python alleger_objet.py <dossier des modèles> <dossier des images> <sortie> [nom nom …]      (sans nom : tous ceux d'OBJETS)

<dossier des modèles> contient NN/NN-k.glb ou NNp/NN-k.glb (atelier.py) ; les images sont celles de matieres_village.py. Écrit <sortie>/<nom>.json et .bin, que
tools/blender/graver_lieu.gd --objets=<sortie> range dans assets/decor/objets. Pour ajouter un objet au jeu : une ligne
dans OBJETS ici, une dans src/view/prop_looks.gd ; une matière nouvelle s'ajoute À LA FIN de FAMILLE, les objets déjà
gravés gardent leurs numéros de couche. Outils : pip install meshoptimizer embreex.
"""
import json
import multiprocessing
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../lieux')]

import numpy as np                                                     # noqa: E402
from PIL import Image                                                  # noqa: E402

import alleger_lieu as L                                               # noqa: E402
import meshoptimizer as mo                                             # noqa: E402
import matieres_village                                                # noqa: E402,F401 (ajoute ses matières à celles des lieux)
from matieres import PAINTS, TILE                                      # noqa: E402

# Nom dans le jeu -> (modèle choisi, partie du modèle ou None, sa place dans le modèle). Le chiffre final dit la famille :
# 1 fer des brumes, 2 guilde des hauts bourgs, 3 os, corne et mer (src/world/island_styles.gd dit laquelle va où).
SCIERIE = {'rondins': (-1.90, 0, -0.75), 'planches': (1.05, 0, -0.95), 'chevalet': (0.95, 0, 1.75)}       # e89_scierie.py : PLACES
OBJETS = {**{'%s_%d' % (nom, k): ('%d-%d' % (n, k), None, (0, 0, 0)) for n, nom in ((82, 'charrette'), (83, 'tonneaux'), (84, 'caisses'), (85, 'etal')) for k in (1, 2, 3)},
          **{'%s_%d' % (nom, k): ('%d-%d' % (n, k), None, (0, 0, 0)) for n, nom in ((86, 'foin'), (87, 'bois'), (88, 'ratelier')) for k in (1, 3)},
          'ratelier_2': ('88-2', None, (0, 0, 0)),
          **{'%s_%d' % (nom, k): ('89-%d' % k, nom, SCIERIE[nom]) for nom in SCIERIE for k in (1, 3)}}
# Les matières, dans l'ordre des couches de l'image (64 au plus, site_common.gdshaderinc).
FAMILLE = ('acier', 'basane', 'bois', 'bout', 'brocart', 'chaume', 'chene', 'corde', 'croute', 'ecorce', 'fer', 'fetus', 'filet', 'forge', 'fourrure',
           'frise1', 'frise2', 'frise3', 'glacis', 'grains', 'herbe', 'laine', 'laiton', 'lisse', 'lueur', 'os', 'osier', 'paille', 'poils', 'poisson',
           'roc', 'signe1', 'signe2', 'signe3', 'toile', 'verre')
THIN = ('toile', 'laine', 'brocart', 'basane', 'poisson', 'herbe', 'fetus', 'poils')      # vues des deux côtés, ou découpées
NET = ('filet', 'signe1', 'signe2', 'signe3')                          # et à travers : filets, emblèmes peints
AIRY = NET + ('herbe', 'fetus', 'poils')                               # n'arrêtent pas le regard : le foin sous son filet, la planche sous son emblème se voient
# Jamais simplifiés ni fondus : la part gardée à chaque forme lointaine. Une touffe et un emblème s'effacent de loin.
KEPT = {'herbe': (1.0, 0.5, 0.0), 'fetus': (1.0, 0.5, 0.0), 'poils': (1.0, 0.4, 0.0), 'signe1': (1.0, 0.0, 0.0), 'signe2': (1.0, 0.0, 0.0), 'signe3': (1.0, 0.0, 0.0)}
LOOSE = ('corde', 'filet', 'poisson', 'fer', 'verre', 'acier', 'lueur', 'forge', 'laiton', 'grains', 'croute')     # minces de partout : de loin, ils peuvent s'effacer
NEAR = 0.0045                                                          # écart permis de tout près (m)
# La lumière du jeu est plus dure et plus froide que celle des planches : un chêne noirci y devient un trou noir. Ce qui
# renvoie moins de LIFT[famille][1] de la lumière est relevé, jusqu'à 1 + LIFT[famille][0] fois pour le plus sombre, d'une
# clarté un peu chaude (WARM) ; le reste garde sa couleur. La première famille, la plus noire, l'est davantage.
LIFT = {1: (2.6, 0.08), 2: (0.9, 0.08), 3: (1.2, 0.08)}
WARM = (1.10, 1.0, 0.88)
L.THIN, L.NET, L.KEPT, L.LOOSE, L.NEAR = THIN, NET, KEPT, LOOSE, NEAR
L.CORES = 1                                                            # un objet par cœur
FAR = L.FAR


class Plat:
    """Le sol d'un objet : plat, à y = 0."""

    def __call__(self, x, z):
        return np.zeros(np.shape(x))

    def mesh(self):
        return np.array([[[-60, -0.3, -60], [-60, -0.3, 60], [60, -0.3, -60]], [[60, -0.3, -60], [-60, -0.3, 60], [60, -0.3, 60]]], np.float32)


def lire(path, partie):
    """Le modèle entier, ou l'une de ses parties."""
    if partie is None:
        return L.read_glb(path, FAMILLE)
    data = open(path, 'rb').read()
    length = int.from_bytes(data[12:16], 'little')
    doc = json.loads(data[20:20 + length])
    doc['nodes'] = [n for n in doc['nodes'] if n.get('name') == partie]
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    body = data[20 + length:]
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'wb') as f:
        f.write(data[:12] + len(text).to_bytes(4, 'little') + data[16:20] + text + body)
    out = L.read_glb(tmp, FAMILLE)
    os.remove(tmp)
    return out


def clartes(images):
    """Ce que chaque matière renvoie de lumière, en moyenne."""
    def une(nom):
        a = np.asarray(Image.open('%s/%s_a.png' % (images, nom)).convert('RGB').resize((64, 64)), np.float32) / 255
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean()
    return np.array([une(m) for m in FAMILLE])


def relever(tint, clarte, famille):
    """Les teintes, les plus sombres relevées : clarte est celle de la matière sous chaque sommet."""
    most, dark = LIFT[famille]
    part = most * np.exp(-(tint.mean(1) * clarte / dark) ** 1.5)
    return tint * (1 + part[:, None] * np.array(WARM, np.float32))


def alleger(nom, modeles, images, sortie):
    numero, partie, place = OBJETS[nom]
    n = numero.split('-')[0]
    path = next(p for p in ('%s/%sp/%s.glb' % (modeles, n, numero), '%s/%s/%s.glb' % (modeles, n, numero)) if os.path.exists(p))
    at, normal, uv, tint, layer, tris = lire(path, partie)
    at, tint = at - np.array(place, np.float32), np.maximum(relever(tint, clartes(images)[layer], int(nom[-1])), 0.012)            # un creux presque noir : L.dyed ne le garde que gris
    sol, tout = Plat(), len(tris)
    tris = L.righted(at, normal, tris)
    deux, plein = np.isin(layer, [FAMILLE.index(m) for m in THIN + NET]), ~np.isin(layer, [FAMILLE.index(m) for m in AIRY])
    L._share(at, tris, deux[tris[:, 0]] | (np.linalg.norm(np.cross(at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]), axis=1) / 2 > L.WIDE),
             L.Space(at, tris[plein[tris[:, 0]]], sol), plein[tris[:, 0]])
    tris = tris[L._seen(np.arange(len(tris)))]
    vues = len(tris)
    spot = L.spots(at)
    tris = L.soften(at, normal, layer, spot, tris)
    sorte = np.array([2 if m in NET else 1 if m in THIN else 0 for m in FAMILLE])[layer]
    keys = np.unique(spot.astype(np.int64) * 4 + sorte, return_inverse=True)[1].ravel()
    piece = L.groups(keys.max() + 1, keys[tris])[keys]
    # Le point d'image de chaque plaque est ramené près de zéro, de tuiles entières : il s'arrondit mieux.
    patch = L.groups(len(at), tris)
    corner = np.full((patch.max() + 1, 2), 1e9, np.float64)
    np.minimum.at(corner, patch, uv.astype(np.float64))
    tile = np.array([TILE[m] for m in FAMILLE])[layer]
    uv = (uv - np.floor(corner[patch] / tile) * tile).astype(np.float32)
    sortes = np.unique(sorte[tris[:, 0]])
    close = []
    for s in sortes:
        used, local = np.unique(tris[sorte[tris[:, 0]] == s].ravel(), return_inverse=True)
        close.append(used[L.near(np.ascontiguousarray(at[used]), normal[used], tint[used], local.ravel())].reshape(-1, 3))
    whole = np.concatenate(close)
    owner = np.repeat(np.arange(len(sortes)), [len(c) for c in close])
    tone, kept = np.clip(tint, 0, 1).mean(1), np.isin(FAMILLE, list(KEPT))
    L._share(at, whole, deux[whole[:, 0]], sol.mesh(), plein[whole[:, 0]])
    far_off = L._visible_from(np.arange(len(whole)))
    after = tone.copy()
    used, far_tone = L.away(at, layer, tone, whole[~kept[layer[whole[:, 0]]]], piece)
    after[used] = far_tone
    dye = np.clip(tint, 0, 1) * (after / np.maximum(tone, 1e-6))[:, None]
    loose = np.isin(FAMILLE, LOOSE)
    lot = patch[whole[:, 0]] % 10 / 10                                 # une touffe part ou reste entière
    wanted, shapes = [], []
    for step, (start, most) in enumerate(FAR):
        part = np.full(len(whole), -1.0)
        for m in KEPT:
            part[layer[whole[:, 0]] == FAMILLE.index(m)] = KEPT[m][step]
        plain = (part < 0) & (far_off >= L.FROM * start * 0.999)
        faces = whole[plain]
        room = np.where(loose[layer[faces[:, 0]]], most, np.minimum(L.slack(at, faces, piece), most))
        grade = np.clip(np.ceil(np.log2(most / np.maximum(room, 1e-6)) - 1e-6), 0, 5).astype(int)
        made = [[whole[(owner == k) & (lot < part)]] for k in range(len(sortes))]
        where = owner[plain] * 8 + grade
        order = np.argsort(where, kind='stable')
        for group in np.split(order, np.flatnonzero(np.diff(where[order])) + 1):
            if len(group):
                used, local = np.unique(faces[group].ravel(), return_inverse=True)
                shape = L.distant(np.ascontiguousarray(at[used]), normal[used], layer[used], dye[used], L.spots(at[used]), local.ravel(), most / 2 ** grade[group[0]])
                made[where[group[0]] // 8].append(used[shape].reshape(-1, 3))
        shapes.append([np.concatenate(m) for m in made])
        wanted.append(np.concatenate([faces, whole[lot < part]]))
    sizes = np.cumsum([len(p) for parts in shapes for p in parts])[:-1]
    v, way, fixed = L.turned(at, normal, np.concatenate([p for parts in shapes for p in parts]))
    fixed = np.split(fixed, sizes)
    shapes = [fixed[k * len(sortes):(k + 1) * len(sortes)] for k in range(len(FAR))]
    normal = np.concatenate([normal, way])
    at, uv, layer, tint, after = (np.concatenate([a, a[v]]) for a in (at, uv, layer, tint, after))
    blob, pieces, tally = bytearray(), [], np.zeros(1 + len(FAR), int)

    def store(array):
        blob.extend(array.tobytes())
        return [len(blob) - array.nbytes, array.nbytes]
    for k, s in enumerate(sortes):
        index, steps = close[k].ravel(), []
        for (start, _), parts in zip(FAR, shapes):                     # une forme trop peu gagnée attend la suivante
            if 0 < parts[k].size <= L.GAIN * (steps[-1][1] if steps else index).size:
                steps.append((start, parts[k].ravel()))
        tally += [len(index) // 3] + [parts[k].size // 3 for parts in shapes]
        used, local = np.unique(np.concatenate([index] + [shape for _, shape in steps]), return_inverse=True)
        local = np.split(local.ravel(), np.cumsum([len(index)] + [len(shape) for _, shape in steps])[:-1])
        ordered = np.zeros(len(index), np.uint32)
        mo.optimize_vertex_cache(ordered, local[0].astype(np.uint32), vertex_count=len(used))
        first, spot_ = np.unique(ordered, return_index=True)
        order = np.r_[first[np.argsort(spot_)], np.setdiff1d(np.arange(len(used)), first)]
        turn = np.zeros(len(used), np.int32)
        turn[order] = np.arange(len(order))
        order = used[order]
        gone = [start for (start, _), parts in zip(FAR, shapes) if parts[k].size == 0][:1]
        pieces.append(dict(
            name='%s_%s' % (nom, L.SORTS[s]), sort=L.SORTS[s], count=len(order), at=store(at[order].astype(np.float32)), normal=store(normal[order].astype(np.float32)),
            uv=store(uv[order].astype(np.float32)), color=store(L.dyed(np.clip(tint[order], 0, 1), layer[order])),
            away=store(np.stack([L.rounded(after[order]), 0 * after[order]], 1).astype(np.float32)), index=store(L.faced(turn[ordered])),
            far=[[start, *store(L.lined(L.faced(turn[shape])))] for (start, _), shape in zip(steps, local[1:])], gone=gone))
    json.dump(dict(family='village', pieces=pieces, paints=paints(), fires={}), open('%s/%s.json' % (sortie, nom), 'w'))
    open('%s/%s.bin' % (sortie, nom), 'wb').write(blob)
    return '%-14s %s : triangles %d, visibles %d, de près %d, puis %s ; %d sommets ; %s' % (
        nom, numero, tout, vues, tally[0], ' '.join(map(str, tally[1:])), sum(p['count'] for p in pieces),
        ', '.join('%s %d%s' % (p['sort'], p['index'][1] // 12, ' (fin %d m)' % p['gone'][0] if p['gone'] else '') for p in pieces))


def paints():
    out = []
    for m in FAMILLE:
        p = PAINTS[m]
        out.append(dict(name=m, tile=list(TILE[m]), rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0),
                        glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0), rim=p.get('rim', 0.0), through=p.get('through', 0.0), cut=p.get('cut', 0.0)))
    return out


if __name__ == '__main__':
    modeles, images, sortie = map(os.path.abspath, sys.argv[1:4])
    os.makedirs(sortie, exist_ok=True)
    noms = sys.argv[4:] or list(OBJETS)
    with multiprocessing.get_context('fork').Pool(min(4, len(noms))) as pool:
        for ligne in pool.starmap(alleger, [(nom, modeles, images, sortie) for nom in noms], 1):
            print(ligne, flush=True)
