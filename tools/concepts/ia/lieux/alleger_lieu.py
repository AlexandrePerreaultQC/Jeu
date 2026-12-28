"""Prépare un lieu (village, montagne) pour le jeu : ses pièces recoupées par cases, leurs formes lointaines et ses
matières rangées en couches.

  python3 alleger_lieu.py <famille de SETS> <lieu.glb> <lieu.json> <sortie> [z du centre du lieu]

Écrit <sortie>.json (cases, matières, lumières) et <sortie>.bin (nombres), que tools/blender/graver_lieu.gd range
dans assets/decor/lieux. Une case réunit tout ce qui s'y trouve : un ou deux appels de dessin au lieu de cent, et ses
formes lointaines ne dépendent que de sa propre distance. Une forme lointaine se sert des mêmes sommets : la forme
est simplifiée sans ses coutures, puis chaque coin reprend, parmi les sommets au même endroit, celui dont la face
regardait du même côté. À sa distance, l'écart permis tient dans un point de l'écran.
"""
import json
import struct
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import meshoptimizer as mo

sys.path.insert(0, __file__.rsplit('/', 2)[0])
import alleger                                                      # noqa: E402,F401 (décrit simplify_with_attributes)
from matieres import PAINTS, TILE                                   # noqa: E402

KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
THIN = ('toile', 'cuir', 'poisson', 'herbe')                         # vus des deux côtés
NET = ('filet',)                                                    # et à travers
SORTS = ('plein', 'mince', 'filet')
# Les matières de chaque famille de lieux, dans l'ordre des couches de son image : une famille, une image.
SETS = {'cote': ('bois', 'goudron', 'rouge', 'ocre', 'blanc', 'bleu', 'roc', 'ardoise', 'gazon', 'herbe', 'toile', 'corde', 'filet', 'os',
                 'fer', 'poisson', 'vitre', 'lueur', 'verre', 'terre')}
FIRES = ('lights', 'halos', 'pools', 'flames', 'smokes', 'mirrors')  # du plan, gardés tels quels
CELL = 12.0                                                         # côté d'une case (m)
NEAR = 0.0035                                                       # écart permis de tout près (m) : arêtes et courbes à peine changées
FAR = ((13.0, 0.016), (30.0, 0.042), (70.0, 0.10))                    # (distance où la forme prend la place, écart permis), mètres
TINT, FACING = 0.35, 0.35                                           # poids de l'ombre peinte et des normales, de près
CREASE = 0.35                                                       # une face lointaine s'écarte au plus d'autant (cosinus) de son sommet


def read_glb(path, names):
    """Toutes les faces du modèle : places, normales, points d'image en mètres, teintes, matières."""
    data = open(path, 'rb').read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc, body = json.loads(data[20:20 + length]), data[28 + length:]

    def read(k):
        a = doc['accessors'][k]
        view = doc['bufferViews'][a['bufferView']]
        wide, kind = WIDTHS[a['type']], KINDS[a['componentType']]
        out = np.frombuffer(body, kind, a['count'] * wide, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
        return out / float(np.iinfo(kind).max) if a.get('normalized') else out
    at, normal, uv, tint, layer, index, total = [], [], [], [], [], [], 0
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        for p in doc['meshes'][node['mesh']]['primitives']:
            name, got = doc['materials'][p['material']]['name'], p['attributes']
            v = read(got['POSITION'])
            at.append(v)
            normal.append(read(got['NORMAL']))
            uv.append(read(got['TEXCOORD_0']) * np.array(TILE[name]))
            tint.append(read(got['COLOR_0'])[:, :3] if 'COLOR_0' in got else np.ones((len(v), 3)))
            layer.append(np.full(len(v), names.index(name)))
            index.append(read(p['indices']).ravel().astype(np.int64) + total)
            total += len(v)
    join = lambda parts, kind: np.concatenate(parts).astype(kind)
    return join(at, np.float32), join(normal, np.float32), join(uv, np.float32), join(tint, np.float32), join(layer, np.int32), join(index, np.int64).reshape(-1, 3)


def groups(count, tris):
    """Numéro du morceau de chaque sommet."""
    a = np.concatenate([tris[:, 0], tris[:, 1]])
    b = np.concatenate([tris[:, 1], tris[:, 2]])
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (count, count)), False)[1]


def spots(at):
    """Numéro de l'endroit de chaque sommet (au dixième de millimètre)."""
    return np.unique(np.round(at * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def near(at, normal, tint, index):
    """La maille de près : ce qui ne se voit pas en moins (faces plates coupées pour rien, arrondis trop fins)."""
    extra = np.concatenate([normal, tint], 1).astype(np.float32)
    out = np.zeros(len(index), np.uint32)
    count = mo.simplify_with_attributes(out, index.astype(np.uint32), at, extra, np.array([FACING * NEAR * 4] * 3 + [TINT * NEAR * 4] * 3, np.float32),
                                        target_index_count=3, target_error=NEAR, options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE)
    return out[:count].astype(np.int64)


def distant(at, normal, layer, spot, index, most):
    """Une forme lointaine de « index » (écart d'au plus « most ») : mêmes sommets, sans se soucier des coutures."""
    first = np.unique(spot, return_index=True)[1]                    # un sommet par endroit
    welded = first[spot[index]].astype(np.uint32)
    t = welded.reshape(-1, 3)
    whole = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    welded, kind = t[whole].ravel(), layer[index.reshape(-1, 3)[whole][:, 0]]
    out = np.zeros(len(welded), np.uint32)
    count = mo.simplify(out, np.ascontiguousarray(welded), at, target_index_count=3, target_error=most,
                        options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
    t = out[:count].reshape(-1, 3).astype(np.int64)
    if len(t) == 0:
        return np.zeros(0, np.int64)
    a, b, c = (at[t[:, k]] for k in range(3))
    face = np.cross(b - a, c - a)
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    used = np.unique(index)                                          # les sommets de la forme de près, rangés par endroit
    order = used[np.argsort(spot[used], kind='stable')]
    begin = np.searchsorted(spot[order], np.arange(spot.max() + 2))
    out = np.zeros_like(t)
    for i, tri in enumerate(t):
        choices = [order[begin[spot[v]]:begin[spot[v] + 1]] for v in tri]
        fit = [normal[c] @ face[i] for c in choices]
        # Les trois coins de la même matière : celle du coin qui va le mieux.
        best = max(range(3), key=lambda k: fit[k].max())
        mine = layer[choices[best][int(fit[best].argmax())]]
        for k in range(3):
            score = fit[k] - 4.0 * (layer[choices[k]] != mine)
            out[i, k] = choices[k][int(score.argmax())]
    same = (layer[out[:, 0]] == layer[out[:, 1]]) & (layer[out[:, 1]] == layer[out[:, 2]])
    return out[same].ravel()


def faced(index):
    """Godot voit l'avant d'une face dans l'autre sens que le format .glb."""
    return np.ascontiguousarray(index.reshape(-1, 3)[:, (0, 2, 1)]).ravel().astype(np.int32)


def build(family, glb, plan, out, back=0.0):
    names, cell = SETS[family], CELL
    at, normal, uv, tint, layer, tris = read_glb(glb, names)
    at[:, 2] -= back
    spot = spots(at)
    # Un morceau se tient d'un seul tenant et ne change pas de sorte : il va dans la case de son milieu.
    sort_of = np.array([2 if n in NET else 1 if n in THIN else 0 for n in names])[layer]
    keys = np.unique(spot.astype(np.int64) * 4 + sort_of, return_inverse=True)[1].ravel()
    piece = groups(keys.max() + 1, keys[tris])[keys]
    low, high = np.full((piece.max() + 1, 3), 1e9), np.full((piece.max() + 1, 3), -1e9)
    np.minimum.at(low, piece, at)
    np.maximum.at(high, piece, at)
    centre = (low + high) / 2
    # Le point d'image de chaque plaque est ramené près de zéro, de tuiles entières : il s'arrondit mieux.
    patch = groups(len(at), tris)
    corner = np.full((patch.max() + 1, 2), 1e9, np.float64)
    np.minimum.at(corner, patch, uv.astype(np.float64))
    tile = np.array([TILE[n] for n in names])[layer]
    uv = (uv - np.floor(corner[patch] / tile) * tile).astype(np.float32)
    spots_ = np.floor(centre[:, [0, 2]] / cell).astype(int)
    key = np.stack([sort_of[tris[:, 0]], spots_[piece[tris[:, 0]], 0], spots_[piece[tris[:, 0]], 1]], 1)
    cells, mine = np.unique(key, axis=0, return_inverse=True)
    mine = mine.ravel()
    blob, pieces, tally = bytearray(), [], np.zeros(2 + len(FAR), int)

    def store(array):
        blob.extend(array.tobytes())
        return [len(blob) - array.nbytes, array.nbytes]
    for k, (sort, cx, cz) in enumerate(cells):
        index = tris[mine == k].ravel()
        tally[0] += len(index) // 3
        used, local = np.unique(index, return_inverse=True)
        a, n, u, c, l = at[used], normal[used], uv[used], tint[used], layer[used]
        s = spots(a)
        close = near(np.ascontiguousarray(a), n, c, local.ravel())
        shapes = [close]
        for _, most in FAR:
            shape = distant(np.ascontiguousarray(a), n, l, s, close, most)
            if len(shape) < len(shapes[-1]) * 0.8 or len(shapes) > 1:
                shapes.append(shape)
        shapes = shapes[:1] + (shapes[1:] if len(shapes) == 1 + len(FAR) else [shapes[-1]] * len(FAR))
        for q, shape in enumerate(shapes):
            tally[1 + q] += len(shape) // 3
        # Sommets rangés dans l'ordre où la forme de près s'en sert.
        ordered = np.zeros(len(close), np.uint32)
        mo.optimize_vertex_cache(ordered, close.astype(np.uint32), vertex_count=len(a))
        kept, place = np.unique(ordered, return_index=True)
        order = kept[np.argsort(place)]
        turn = np.zeros(len(a), np.int32)
        turn[order] = np.arange(len(order))
        color = np.concatenate([np.clip(c[order], 0, 1), l[order][:, None] / 255.0], 1).astype(np.float32)
        pieces.append(dict(
            name='%s_%d_%d' % (SORTS[sort], cx, cz), sort=SORTS[sort], count=len(order),
            at=store(a[order].astype(np.float32)), normal=store(n[order].astype(np.float32)), uv=store(u[order].astype(np.float32)),
            color=store(color), index=store(faced(turn[ordered])),
            far=[[seen, *store(faced(turn[shape]))] for (seen, _), shape in zip(FAR, shapes[1:]) if len(shape)],
            gone=[seen for (seen, _), shape in zip(FAR, shapes[1:]) if len(shape) == 0][:1]))
    paints = []
    for n in names:
        p = PAINTS[n]
        paints.append(dict(name=n, tile=list(TILE[n]), rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0),
                           glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0), rim=p.get('rim', 0.0), through=p.get('through', 0.0), cut=p.get('cut', 0.0)))
    fires = {k: [[*p[:2], round(p[2] - back, 3), *p[3:]] for p in json.load(open(plan))[k]] for k in FIRES}
    json.dump(dict(family=family, pieces=pieces, paints=paints, fires=fires), open(out + '.json', 'w'))
    open(out + '.bin', 'wb').write(blob)
    print('%s : %d cases, triangles %d, de près %d, puis %s ; %.1f Mo bruts' % (out.split('/')[-1], len(pieces), tally[0], tally[1], ' '.join(map(str, tally[2:])), len(blob) / 1e6))


if __name__ == '__main__':
    build(*sys.argv[1:5], float(sys.argv[5]) if len(sys.argv) > 5 else 0.0)
