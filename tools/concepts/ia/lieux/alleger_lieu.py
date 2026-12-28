"""Prépare un lieu (village, montagne) pour le jeu : ses pièces recoupées par cases, leurs formes lointaines et ses
matières rangées en couches.

  python3 alleger_lieu.py <famille de SETS> <lieu.glb> <lieu.json> <sortie> [z du centre du lieu]

Écrit <sortie>.json (cases, matières, lumières) et <sortie>.bin (nombres), que tools/blender/graver_lieu.gd range
dans assets/decor/lieux. Une case réunit tout ce qui s'y trouve : un ou deux appels de dessin au lieu de cent, et ses
formes lointaines ne dépendent que de sa propre distance. Une forme lointaine se sert des mêmes sommets : la forme
est simplifiée sans ses coutures, puis chaque coin reprend, parmi les sommets au même endroit, celui dont la face
regardait du même côté. À sa distance, l'écart permis tient dans un point de l'écran.

Avant tout, seen() ôte les faces qu'aucune caméra ne peut voir : joues de planches serrées, dos de pierres prises
dans un mur, pieds enterrés. Outils : pip install meshoptimizer embreex.
"""
import json
import multiprocessing
import struct
import sys

import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy import ndimage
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
ROUND, WIDER = 0.45, 2.0                                             # chanfrein : tourné d'au plus autant (cosinus) de sa voisine, tant de fois plus grande
NEAR = 0.0035                                                       # écart permis de tout près (m) : arêtes et courbes à peine changées
FAR = ((13.0, 0.016), (30.0, 0.042), (70.0, 0.10))                    # (distance où la forme prend la place, écart permis), mètres
KEPT = {'herbe': (1.0, 0.5, 0.0), 'toile': (1.0, 1.0, 1.0)}          # jamais simplifiés (touffes, rayures peintes) : la part gardée de loin
FIT = 0.35                                                          # de loin, un coin prend la teinte la plus proche des deux autres, à cet écart de normale près
TINT, FACING = 0.35, 0.35                                           # poids de l'ombre peinte et des normales, de près
VOXEL = 0.10                                                        # cubes où l'on cherche la place d'une caméra (m) : elle est à plus que ça de toute face
REACHES = (0.2, 0.45, 0.9, 1.6)                                      # un regard cherche cette place à ces distances (m)
LOOKS, LOWEST = 160, 0.03                                            # regards essayés depuis une face, et le plus rasant (cosinus)
GRAIN, MOST = 0.08, 60                                              # un point essayé tous les tant de mètres d'une face, au plus tant
WIDE = 0.02                                                         # une face plus grande (m²) reste toujours : une fente suffit pour la voir
CORES = 4
CORE = (-46, -52, 46, 68)                                            # où le relief est celui du plan : CORE de coast_catalog.gd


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


def righted(at, normal, tris):
    """Une face regarde du côté de ses normales : les outils en tournent parfois à l'envers (l'autre bord d'une coque),
    et le jeu ne montre que l'avant."""
    v = at[tris]
    turned = np.einsum('tkc,tc->t', normal[tris], np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])) < 0
    tris[turned] = tris[turned][:, ::-1]
    return tris


class Space:
    """Où une caméra peut se trouver : les cubes de VOXEL m loin de toute face, au-dessus du sol et reliés au ciel."""

    def __init__(self, at, tris, soil):
        v = at[tris]
        self.low = np.floor(v.min((0, 1)) / VOXEL) * VOXEL - 1.0
        self.low[1] = max(self.low[1], -1.0)                              # sous la mer : personne
        size = np.ceil((v.max((0, 1)) + 1.0 - self.low) / VOXEL / 2).astype(int) * 2
        self.open = np.ones(size, bool)
        longest = np.max([np.linalg.norm(v[:, k] - v[:, (k + 1) % 3], axis=1) for k in range(3)], 0)
        steps = np.ceil(longest / (VOXEL * 0.7)).astype(int)
        around = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)])
        for m in np.unique(steps):                                      # chaque face, parsemée de points
            w = np.array([(i, k, m - i - k) for i in range(m + 1) for k in range(m + 1 - i)], np.float32) / max(m, 1)
            cells = np.unique(self._cell(np.einsum('gk,tkc->tgc', w, v[steps == m]).reshape(-1, 3)), axis=0)
            for a in around:
                c = cells + a
                c = c[((c >= 0) & (c < size)).all(1)]
                self.open[c[:, 0], c[:, 1], c[:, 2]] = False
        x, z = (self.low[k] + (np.arange(size[k]) + 0.5) * VOXEL for k in (0, 2))
        ground = soil(np.repeat(x, len(z)), np.tile(z, len(x))).reshape(len(x), 1, len(z))
        self.open &= self.low[1] + (np.arange(size[1])[None, :, None] + 0.5) * VOXEL > ground
        o = self.open
        half = o[::2, ::2, ::2] & o[1::2, ::2, ::2] & o[::2, 1::2, ::2] & o[1::2, 1::2, ::2] & o[::2, ::2, 1::2] & o[1::2, ::2, 1::2] & o[::2, 1::2, 1::2] & o[1::2, 1::2, 1::2]
        part = ndimage.label(half)[0]
        reached = part == part[0, -1, 0]                                  # le coin du ciel
        self.open &= np.repeat(np.repeat(np.repeat(ndimage.binary_dilation(reached), 2, 0), 2, 1), 2, 2)

    def _cell(self, p):
        return np.floor((p - self.low) / VOXEL).astype(np.int32)

    def __call__(self, p):
        """Une caméra tient-elle en ces points ? Hors de la boîte du lieu, oui."""
        c = self._cell(p)
        inside = ((c >= 0) & (c < self.open.shape)).all(1)
        out = np.ones(len(p), bool)
        out[inside] = self.open[c[inside, 0], c[inside, 1], c[inside, 2]]
        return out


def seen(at, tris, both, soil):
    """Les faces qu'une caméra peut voir : un regard parti de l'un de leurs points arrive, avant toute autre face, là
    où tient une caméra. both : faces vues des deux côtés, toujours gardées. Environ une minute par lieu."""
    space = Space(at, tris, soil)
    both = both | (np.linalg.norm(np.cross(at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]), axis=1) / 2 > WIDE)
    parts = [np.arange(k, len(tris), CORES) for k in range(CORES)]
    with multiprocessing.get_context('fork').Pool(CORES, _share, (at, tris, both, space)) as pool:
        found = pool.map(_seen, parts)
    out = np.zeros(len(tris), bool)
    for mine, one in zip(parts, found):
        out[mine] = one
    return out


def _share(*what):
    global _shared
    _shared = what


def _seen(mine):
    at, tris, both, space = _shared
    whole = at[tris].astype(np.float32)
    v, out = whole[mine].astype(np.float64), both[mine].copy()
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-12)
    w = np.cross(n, u)
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, whole)
    longest = np.max([np.linalg.norm(v[:, k] - v[:, (k + 1) % 3], axis=1) for k in range(3)], 0)
    steps = np.clip(np.ceil(longest / GRAIN), 2, 16).astype(int)      # points rangés en triangle, un peu en deçà des bords
    k = np.arange(LOOKS)
    up = LOWEST + (1 - LOWEST) * (1 - (k + 0.5) / LOOKS)               # de tout droit à rasant
    turn = k * np.pi * (3 - np.sqrt(5))
    looks = np.stack([np.cos(turn) * np.sqrt(1 - up ** 2), np.sin(turn) * np.sqrt(1 - up ** 2), up], 1)
    rng = np.random.default_rng(7)
    for m in np.unique(steps):
        grid = (np.array([(i, j, m - i - j) for i in range(m + 1) for j in range(m + 1 - i)], float) + 0.12) / (m + 0.36)
        if len(grid) > MOST:
            grid = grid[rng.permutation(len(grid))[:MOST]]
        for g in grid:
            for look in looks:
                todo = np.flatnonzero((steps == m) & ~out)
                if len(todo) == 0:
                    break
                p = (v[todo] * g[:, None]).sum(1) + n[todo] * 0.002
                way = u[todo] * look[0] + w[todo] * look[1] + n[todo] * look[2]
                free = scene.run(p.astype(np.float32), way.astype(np.float32), query='DISTANCE')
                for reach in REACHES:
                    far = free > reach
                    todo, p, way, free = todo[far], p[far], way[far], free[far]
                    good = space(p + way * reach)
                    out[todo[good]] = True
                    todo, p, way, free = todo[~good], p[~good], way[~good], free[~good]
    return out


class Soil:
    """Le plus bas du sol autour d'un point, d'après la grille du plan ; là où l'île garde son relief : très bas."""

    def __init__(self, plan, back):
        g, (cx, cz) = plan['grid'], plan['centre']
        h = np.array(g['h']).reshape(g['deep'], g['wide'])
        self.low = np.minimum(np.minimum(h[:-1, :-1], h[1:, :-1]), np.minimum(h[:-1, 1:], h[1:, 1:]))
        self.x0, self.z0 = g['x0'] - cx, g['z0'] - back
        assert cz == back

    def __call__(self, x, z):
        i, k = np.floor((z - self.z0) / 4).astype(int), np.floor((x - self.x0) / 4).astype(int)
        inside = (x > CORE[0]) & (x < CORE[2]) & (z > CORE[1]) & (z < CORE[3])
        return np.where(inside, self.low[np.clip(i, 0, self.low.shape[0] - 1), np.clip(k, 0, self.low.shape[1] - 1)], -1e9)


def groups(count, tris):
    """Numéro du morceau de chaque sommet."""
    a = np.concatenate([tris[:, 0], tris[:, 1]])
    b = np.concatenate([tris[:, 1], tris[:, 2]])
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (count, count)), False)[1]


def spots(at):
    """Numéro de l'endroit de chaque sommet (au dixième de millimètre)."""
    return np.unique(np.round(at * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].ravel()


def soften(at, normal, layer, spot, tris):
    """Le chanfrein d'une planche ou d'une pierre prend ses coins à la face voisine, bien plus grande : l'arête
    s'arrondit à l'œil, et il faut deux fois moins de sommets. Les facettes d'un rocher, toutes pareilles, restent."""
    area = np.linalg.norm(np.cross(at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]), axis=1)
    wide = np.zeros(len(at))
    for k in range(3):
        np.add.at(wide, tris[:, k], area)
    used = np.unique(tris)
    used = used[np.lexsort((-wide[used], layer[used], spot[used]))]      # par endroit et matière, la plus grande d'abord
    first = np.flatnonzero(np.r_[True, (spot[used][1:] != spot[used][:-1]) | (layer[used][1:] != layer[used][:-1])])
    to = np.arange(len(at))
    for a, b in zip(first, np.r_[first[1:], len(used)]):
        if b - a > 1:
            mine = used[a:b]
            fit = (normal[mine] @ normal[mine].T > ROUND) & (wide[mine][None] > WIDER * wide[mine][:, None])
            found = fit.any(1)
            to[mine[found]] = to[mine[fit[found].argmax(1)]]            # la plus grande est déjà rangée
    return to[tris]


def near(at, normal, tint, index):
    """La maille de près : ce qui ne se voit pas en moins (faces plates coupées pour rien, arrondis trop fins)."""
    extra = np.concatenate([normal, tint], 1).astype(np.float32)
    out = np.zeros(len(index), np.uint32)
    count = mo.simplify_with_attributes(out, index.astype(np.uint32), at, extra, np.array([FACING * NEAR * 4] * 3 + [TINT * NEAR * 4] * 3, np.float32),
                                        target_index_count=3, target_error=NEAR, options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE)
    return out[:count].astype(np.int64)


def distant(at, normal, layer, tint, spot, index, most):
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
        # Les trois coins de la même matière, celle du coin qui va le mieux, et de teintes voisines : une planche
        # sombre et une claire réunies feraient une traînée.
        best = max(range(3), key=lambda k: fit[k].max())
        mine = layer[choices[best][int(fit[best].argmax())]]
        score = [f - 4.0 * (layer[c] != mine) for f, c in zip(fit, choices)]
        good = [c[s > s.max() - FIT] for s, c in zip(score, choices)]
        if max(map(len, good)) > 1:
            a, b, c = (tint[g] for g in good)
            ab, bc, ca = (((p[:, None] - q[None]) ** 2).sum(2) for p, q in ((a, b), (b, c), (c, a)))
            far = ab[:, :, None] + bc[None] + ca.T[:, None]
            out[i] = [g[k] for g, k in zip(good, np.unravel_index(far.argmin(), far.shape))]
        else:
            out[i] = [g[0] for g in good]
    same = (layer[out[:, 0]] == layer[out[:, 1]]) & (layer[out[:, 1]] == layer[out[:, 2]])
    return out[same].ravel()


def dyed(tint, layer):
    """La couleur des sommets telle que la lit site_common.gdshaderinc : le rouge, puis la part des deux autres
    (moitié = autant). Une pièce n'a qu'une teinte, ombrée d'un coin à l'autre : ses parts se répètent."""
    red = np.maximum(np.round(np.clip(tint[:, 0], 0, 1) * 127), 1) / 127.5
    return np.stack([red, *(np.clip(tint[:, k] / red / 2, 0, 1) for k in (1, 2)), layer / 255.0], 1).astype(np.float32)


def faced(index):
    """Godot voit l'avant d'une face dans l'autre sens que le format .glb."""
    return np.ascontiguousarray(index.reshape(-1, 3)[:, (0, 2, 1)]).ravel().astype(np.int32)


def build(family, glb, plan, out, back=0.0):
    names, cell = SETS[family], CELL
    at, normal, uv, tint, layer, tris = read_glb(glb, names)
    at[:, 2] -= back
    plan = json.load(open(plan))
    all_ = len(tris)
    tris = righted(at, normal, tris)
    tris = tris[seen(at, tris, np.isin(layer[tris[:, 0]], [names.index(n) for n in THIN + NET if n in names]), Soil(plan, back))]
    spot = spots(at)
    tris = soften(at, normal, layer, spot, tris)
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
        whole = close.reshape(-1, 3)
        lot = patch[used][whole[:, 0]] % 10 / 10                          # une touffe part ou reste entière
        for step, (_, most) in enumerate(FAR):
            part = np.full(len(whole), -1.0)
            for name in KEPT:
                if name in names:
                    part[l[whole[:, 0]] == names.index(name)] = KEPT[name][step]
            shape = distant(np.ascontiguousarray(a), n, l, c, s, whole[part < 0].ravel(), most)
            shape = np.concatenate([shape, whole[lot < part].ravel()])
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
        pieces.append(dict(
            name='%s_%d_%d' % (SORTS[sort], cx, cz), sort=SORTS[sort], count=len(order),
            at=store(a[order].astype(np.float32)), normal=store(n[order].astype(np.float32)), uv=store(u[order].astype(np.float32)),
            color=store(dyed(c[order], l[order])), index=store(faced(turn[ordered])),
            far=[[seen, *store(faced(turn[shape]))] for (seen, _), shape in zip(FAR, shapes[1:]) if len(shape)],
            gone=[seen for (seen, _), shape in zip(FAR, shapes[1:]) if len(shape) == 0][:1]))
    paints = []
    for n in names:
        p = PAINTS[n]
        paints.append(dict(name=n, tile=list(TILE[n]), rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0),
                           glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0), rim=p.get('rim', 0.0), through=p.get('through', 0.0), cut=p.get('cut', 0.0)))
    fires = {k: [[*p[:2], round(p[2] - back, 3), *p[3:]] for p in plan[k]] for k in FIRES}
    json.dump(dict(family=family, pieces=pieces, paints=paints, fires=fires), open(out + '.json', 'w'))
    open(out + '.bin', 'wb').write(blob)
    print('%s : %d cases, triangles %d, visibles %d, de près %d, puis %s ; %d sommets, %.1f Mo bruts' % (out.split('/')[-1], len(pieces), all_, tally[0], tally[1], ' '.join(map(str, tally[2:])), sum(p['count'] for p in pieces), len(blob) / 1e6))


if __name__ == '__main__':
    build(*sys.argv[1:5], float(sys.argv[5]) if len(sys.argv) > 5 else 0.0)
