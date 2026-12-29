"""Prépare un lieu (village, montagne) pour le jeu : ses pièces recoupées par cases, leurs formes lointaines et ses
matières rangées en couches.

  python3 alleger_lieu.py <famille de SETS> <lieu.glb> <lieu.json> <sortie> [z du centre du lieu]

Écrit <sortie>.json (cases, matières, lumières) et <sortie>.bin (nombres), que tools/blender/graver_lieu.gd range
dans assets/decor/lieux. Une case réunit tout ce qui s'y trouve : un ou deux appels de dessin au lieu de cent, et ses
formes lointaines ne dépendent que de sa propre distance. Une forme lointaine se sert des mêmes sommets : la forme
est simplifiée sans ses coutures, puis chaque coin reprend, parmi les sommets au même endroit, celui dont la face
regardait du même côté. À sa distance, l'écart permis tient dans un point de l'écran.

Avant tout, seen() ôte les faces qu'aucune caméra ne peut voir : joues de planches serrées, dos de pierres prises
dans un mur, pieds enterrés. Une forme lointaine perd en plus celles qu'on ne voit pas de si loin (visible_from),
et n'écrase pas une planche dans son épaisseur (slack) ; le dedans d'une maison reste entier, on le voit par sa porte
(rooms). L'ombre peinte des joints, trop fine de loin, s'y fond dans le ton moyen de la pièce (away). weigh() arrête
tout si une forme perd sa surface ou sa clarté, pierced() si l'on voit au travers d'une maison.
Outils : pip install meshoptimizer embreex.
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
from scipy.spatial import cKDTree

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
KEPT = {'herbe': (1.0, 0.5, 0.0), 'toile': (1.0, 1.0, 1.0)}          # jamais simplifiés ni fondus (touffes, rayures peintes) : la part gardée de loin
LOOSE = ('corde', 'filet', 'poisson', 'fer', 'verre')                # minces de partout : de loin, ils peuvent s'effacer
FIT = 0.35                                                          # de loin, un coin prend la teinte la plus proche des deux autres, à cet écart de normale près
TINT, FACING = 0.35, 0.35                                           # poids de l'ombre peinte et des normales, de près
VOXEL = 0.10                                                        # cubes où l'on cherche la place d'une caméra (m) : elle est à plus que ça de toute face
REACHES = (0.2, 0.45, 0.9, 1.6)                                      # un regard cherche cette place à ces distances (m)
LOOKS, LOWEST = 160, 0.03                                            # regards essayés depuis une face, et le plus rasant (cosinus)
GRAIN, MOST = 0.08, 60                                              # un point essayé tous les tant de mètres d'une face, au plus tant
WIDE = 0.02                                                         # une face plus grande (m²) reste toujours : une fente suffit pour la voir
FROM = 0.5                                                          # une forme garde ce qui se voit d'au moins cette part de sa distance
GLANCES = 48                                                        # regards essayés pour savoir de combien loin une face se voit
PLATE, SLICE = 0.10, (0.33, 0.16)                                    # une pièce plus large (m) ne s'écarte pas de plus que ces parts de son épaisseur et de sa largeur
AROUND, SPECK = 0.5, 0.04                                            # ton de loin : moyenne de la pièce à la ronde (m), un point tous les tant de m²
TURNED = 0.5                                                        # un coin lointain dont la normale s'écarte de plus (cosinus) de celle de sa face est refait
GAIN = 0.85                                                         # une forme lointaine a au plus cette part des faces de la précédente
GRADES = 63.75                                                      # crans d'un ton, un sur quatre des 255 du fichier : il en pèse moins
LOSS, ENOUGH = 0.12, 60.0                                            # perte permise à une forme (surface, clarté) d'une matière d'au moins tant de m²
HOLES, BEHIND = 0.02, 1.0                                             # part des regards qui peuvent ressortir d'une maison, et de combien (m)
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
    """Ce que _seen et _visible_from regardent ; en cinquième, s'il y est, les faces qui arrêtent un regard (alleger_objet.py)."""
    global _shared
    _shared = what


def _seen(mine):
    at, tris, both, space, *stops = _shared
    whole = at[tris].astype(np.float32)
    v, out = whole[mine].astype(np.float64), both[mine].copy()
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-12)
    w = np.cross(n, u)
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, whole[stops[0]] if stops else whole)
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
        self.h, self.low = h, np.minimum(np.minimum(h[:-1, :-1], h[1:, :-1]), np.minimum(h[:-1, 1:], h[1:, 1:]))
        self.x0, self.z0 = g['x0'] - cx, g['z0'] - back
        assert cz == back

    def __call__(self, x, z):
        i, k = np.floor((z - self.z0) / 4).astype(int), np.floor((x - self.x0) / 4).astype(int)
        inside = (x > CORE[0]) & (x < CORE[2]) & (z > CORE[1]) & (z < CORE[3])
        return np.where(inside, self.low[np.clip(i, 0, self.low.shape[0] - 1), np.clip(k, 0, self.low.shape[1] - 1)], -1e9)


    def mesh(self):
        """Le terrain en triangles, un peu plus bas que le vrai : il cache ce qui est derrière une butte."""
        x, z = np.meshgrid(self.x0 + 4.0 * np.arange(self.h.shape[1]), self.z0 + 4.0 * np.arange(self.h.shape[0]))
        p = np.stack([x, self.h - 0.3, z], -1)
        a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]
        return np.concatenate([np.stack(t, 2).reshape(-1, 3, 3) for t in ((a, d, b), (b, d, c))]).astype(np.float32)


def normals_of(v):
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    size = np.linalg.norm(n, axis=1)
    return n / np.maximum(size, 1e-12)[:, None], size / 2


def visible_from(at, tris, both, spot, soil):
    """De combien loin chaque face se voit (m, au plus FROM fois la dernière distance de FAR). both : des deux côtés."""
    parts = [np.arange(k, len(tris), CORES) for k in range(CORES)]
    with multiprocessing.get_context('fork').Pool(CORES, _share, (at, tris, both, soil.mesh())) as pool:
        found = pool.map(_visible_from, parts)
    out = np.zeros(len(tris))
    for mine, one in zip(parts, found):
        out[mine] = one
    # Une face se voit d'aussi loin que sa voisine de même pente : les regards en manquent.
    n, _ = normals_of(at[tris])
    t = spot[tris]
    edges = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    face = np.tile(np.arange(len(tris)), 3)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    twin = np.flatnonzero((edges[order[1:]] == edges[order[:-1]]).all(1))
    a, b = face[order[twin]], face[order[twin + 1]]
    alike = np.sum(n[a] * n[b], 1) > 0.5
    a, b, was = a[alike], b[alike], out.copy()
    np.maximum.at(out, a, was[b])
    np.maximum.at(out, b, was[a])
    return out


def _visible_from(mine):
    at, tris, both, ground, *stops = _shared
    whole, limit = at[tris].astype(np.float32), FROM * FAR[-1][0]
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, np.concatenate([whole[stops[0]] if stops else whole, ground]))
    v, both = whole[mine].astype(np.float64), both[mine]
    n, _ = normals_of(v)
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)))
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-12)
    w = np.cross(n, u)
    k = np.arange(GLANCES)
    up = LOWEST + (1 - LOWEST) * (1 - (k + 0.5) / GLANCES)
    turn = k * np.pi * (3 - np.sqrt(5))
    looks = np.stack([np.cos(turn) * np.sqrt(1 - up ** 2), np.sin(turn) * np.sqrt(1 - up ** 2), up], 1)
    out = np.zeros(len(v))
    for g in np.array(((1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4))) / np.array((3, 6, 6, 6))[:, None]:
        for side in (1, -1):
            for look in looks:
                todo = np.flatnonzero((out < limit) & (both | (side > 0)))
                way = u[todo] * look[0] + w[todo] * look[1] + n[todo] * look[2] * side
                p = (v[todo] * g[:, None]).sum(1) + n[todo] * side * 0.003
                out[todo] = np.maximum(out[todo], np.minimum(scene.run(p.astype(np.float32), way.astype(np.float32), query='DISTANCE'), limit))
    return out


def rooms(v, homes, back):
    """Les faces qui regardent le milieu d'une maison où l'on entre : son dedans se voit par la porte, d'aussi loin qu'elle."""
    n, _ = normals_of(v.astype(np.float64))
    mid, out = v.mean(1), np.zeros(len(v), bool)
    for h in homes:
        a, (wide, high, deep) = np.radians(h['yaw']), h['size']
        x, z = mid[:, 0] - h['x'], mid[:, 2] - h['z'] + back
        u, w = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
        inside = (np.abs(u) < wide / 2) & (np.abs(w) < deep / 2)
        axis = np.clip(w, 1.5 - deep / 2, deep / 2 - 1.5)
        nu, nw = n[:, 0] * np.cos(a) - n[:, 2] * np.sin(a), n[:, 0] * np.sin(a) + n[:, 2] * np.cos(a)
        out |= inside & (nu * -u + n[:, 1] * (h['y'] + high / 2 - mid[:, 1]) + nw * (axis - w) > 0)
    return out


def first(at, tris, both, start, way):
    """À quelle distance chaque regard s'arrête : les faces vues de dos ne comptent pas, le jeu ne les montre pas."""
    v = at[tris].astype(np.float32)
    n, _ = normals_of(v.astype(np.float64))
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, v + (n * 0.0005).astype(np.float32)[:, None])       # deux faces dos à dos : chacune de son côté
    out, gone, live = np.full(len(start), np.inf), np.zeros(len(start)), np.arange(len(start))
    for _ in range(40):
        hit = scene.run((start[live] + way[live] * gone[live, None]).astype(np.float32), way[live].astype(np.float32), output=1)
        met = hit['primID'] >= 0
        live, face, far = live[met], hit['primID'][met], hit['tfar'][met]
        shown = both[face] | (np.sum(n[face] * way[live], 1) < 0)
        out[live[shown]] = gone[live[shown]] + far[shown]
        live, far = live[~shown], far[~shown]
        if len(live) == 0:
            break
        gone[live] += far + 0.002
    return out


def pierced(at, both, homes, back, close, shapes):
    """De devant chaque maison, une forme lointaine arrête-t-elle les regards entrés par la porte, comme la forme de près ?"""
    start, way, who, stop = [], [], [], []
    for k, h in enumerate(homes):
        a, (wide, _, deep) = np.radians(h['yaw']), h['size']
        u, y, turn = (q.ravel() for q in np.meshgrid(np.linspace(-0.48, 0.48, 33) * wide, np.linspace(0.3, 2.0, 9), np.radians((-20, -10, 0, 10, 20))))
        w, dw = np.full(len(u), deep / 2 + 0.6), -np.cos(turn)
        x, z = u * np.cos(a) + w * np.sin(a), -u * np.sin(a) + w * np.cos(a)
        start.append(np.stack([h['x'] + x, h['y'] + y, h['z'] - back + z], 1))
        way.append(np.stack([np.sin(turn) * np.cos(a) + dw * np.sin(a), 0 * turn, -np.sin(turn) * np.sin(a) + dw * np.cos(a)], 1))
        who.append(np.full(len(u), k))
        side = np.where(turn > 0, wide / 2 - u, wide / 2 + u) / np.maximum(np.abs(np.sin(turn)), 1e-6)
        stop.append(np.stack([np.full(len(u), 1.0), np.minimum(side, deep + 1.5)], 1))        # entre la façade et les murs du fond
    start, way, who, stop = map(np.concatenate, (start, way, who, stop))
    near_, bad = first(at, close, both[close[:, 0]], start, way), []
    entered = (near_ > stop[:, 0]) & (near_ < stop[:, 1])
    for (begin, _), far in zip(FAR, shapes):
        lost = entered & (first(at, far, both[far[:, 0]], start, way) > stop[:, 1] + BEHIND)
        share = np.bincount(who, lost, len(homes)) / np.maximum(np.bincount(who, entered, len(homes)), 1)
        worst = int(share.argmax())
        line = '  à %d m, on voit au travers de %s (%.0f, %.0f) : %.1f %% des regards au pire%s' % (begin, homes[worst]['kind'], homes[worst]['x'], homes[worst]['z'], 100 * share[worst], ' <<<' if share[worst] > HOLES else '')
        print(line)
        if share[worst] > HOLES:
            bad.append(line)
    return bad


def slack(at, tris, piece):
    """L'écart (m) qu'une forme lointaine peut prendre sur la pièce de chaque face sans l'écraser : une part de son
    épaisseur, là où elle montre ses deux côtés, et de sa largeur. Sans limite pour ce qui est mince de partout
    (cordes, baguettes) : cela peut disparaître de loin."""
    v = at[tris].astype(np.float64)
    n, area = normals_of(v)
    mid, mine = v.mean(1), piece[tris[:, 0]]
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene, v.astype(np.float32))
    hit = scene.run((mid - n * 0.0005).astype(np.float32), (-n).astype(np.float32), query='INTERSECT')
    back = (hit >= 0) & (mine[hit] == mine) & (np.sum(n[hit] * n, 1) < -0.3)
    deep = np.full(len(tris), np.inf)
    deep[back] = np.sum((mid[back] - v[hit[back], 0]) * n[hit[back]], 1) / np.sum(n[back] * n[hit[back]], 1)
    count = piece.max() + 1
    total = np.maximum(np.bincount(mine, area, count), 1e-9)
    # Ses trois côtés, mesurés selon ses propres axes.
    centre = np.stack([np.bincount(mine, area * mid[:, k], count) for k in range(3)], 1) / total[:, None]
    off = v - centre[mine][:, None]
    spread = sum(np.einsum('nc,nd,n->ncd', off[:, k], off[:, k], area) for k in range(3))
    cov = np.stack([np.bincount(mine, spread[:, a, b], count) for a in range(3) for b in range(3)], 1).reshape(-1, 3, 3)
    along = np.einsum('tkc,tcd->tkd', off, np.linalg.eigh(cov)[1][mine])
    low, high = np.full((count, 3), 1e9), np.full((count, 3), -1e9)
    for k in range(3):
        np.minimum.at(low, mine, along[:, k])
        np.maximum.at(high, mine, along[:, k])
    sides = np.sort(np.maximum(high - low, 0), 1)
    shown = np.bincount(mine, area * back, count) > 0.3 * total
    wide = np.minimum(sides[:, 1], total / np.where(shown, 2, 1) / np.maximum(sides[:, 2], 1e-6))   # courbée, sa largeur est sa surface sur sa longueur
    order = np.lexsort((deep, mine))                                    # l'épaisseur du milieu, pesée à la surface
    run = np.cumsum((area * back)[order])
    start = np.r_[0.0, run][np.searchsorted(mine[order], np.arange(count))]
    half = start + np.bincount(mine, area * back, count) / 2
    middle = deep[order][np.minimum(np.searchsorted(run, half), len(order) - 1)]
    return np.where(wide > PLATE, np.minimum(np.where(shown, SLICE[0] * middle, np.inf), SLICE[1] * wide), np.inf)[mine]


def away(at, layer, tone, tris, piece):
    """Les sommets de ces faces et leur ton de loin : celui de la pièce à la ronde. L'ombre des joints, trop fine pour
    s'y voir, s'y fond, et une face lointaine qui enjambe une arête garde un seul ton."""
    n, area = normals_of(at[tris].astype(np.float64))
    many = np.clip(np.ceil(area / SPECK), 1, 60).astype(int)
    area = area * (1 + np.clip(n[:, 1], 0, 1)) ** 2                        # le dessus compte plus : on le voit mieux que les côtés
    who = np.repeat(np.arange(len(tris)), many)
    rng = np.random.default_rng(3)
    a, b = np.sqrt(rng.random(len(who))), rng.random(len(who))
    a[many[who] == 1], b[many[who] == 1] = 2 / 3, 0.5                      # une petite face : son milieu
    w = np.stack([1 - a, a * (1 - b), a * b], 1).astype(np.float32)
    tree = cKDTree(np.einsum('nk,nkc->nc', w, at[tris][who]))
    shade, heavy = np.sum(w * tone[tris[who]], 1), (area / many)[who]
    kind = piece.astype(np.int64) * 64 + layer
    kinds, used = kind[tris[who, 0]], np.unique(tris)
    out = tone[used].copy()
    for part in np.array_split(np.arange(len(used)), max(1, len(used) // 8000)):
        found = tree.query_ball_point(at[used[part]], AROUND, workers=CORES, return_sorted=False)
        mine = np.repeat(np.arange(len(part)), np.fromiter(map(len, found), int, len(found)))
        k = np.concatenate(found).astype(int)
        fit = kinds[k] == kind[used[part[mine]]]
        mine, k = mine[fit], k[fit]
        total, mean = np.bincount(mine, heavy[k], len(part)), np.bincount(mine, heavy[k] * shade[k], len(part))
        good = total > 1e-9
        out[part[good]] = mean[good] / total[good]
    return used, out


def turned(at, normal, tris):
    """Une face lointaine enjambe des arêtes : ses coins peuvent venir d'un autre côté de la pièce, et la lumière du
    jeu s'y tromperait. Rend les sommets à ajouter (sommet d'origine, normale) et les faces refaites."""
    n, _ = normals_of(at[tris].astype(np.float64))
    who, side = tris.ravel(), np.repeat(n, 3, axis=0)
    wrong = np.sum(normal[who] * side, 1) < TURNED
    q = np.concatenate([who[wrong, None], np.round(side[wrong] * 3).astype(int)], 1)
    _, first, which = np.unique(q, axis=0, return_index=True, return_inverse=True)
    out = who.copy()
    out[wrong] = len(at) + which.ravel()
    return who[wrong][first], side[wrong][first].astype(np.float32), out.reshape(-1, 3)


def weigh(names, at, layer, tone, wanted, shapes):
    """Chaque forme lointaine à côté de ce qui se voyait de près, matière par matière : la surface tournée vers chacun
    des côtés d'où la matière se voit surtout, et la clarté."""
    bad = []
    for (start, _), near_, far in zip(FAR, wanted, shapes):
        for n, name in enumerate(names):
            got = []
            for t in (near_[layer[near_[:, 0]] == n], far[layer[far[:, 0]] == n]):
                side, area = normals_of(at[t].astype(np.float64))
                shown = np.array([(area * np.clip(side[:, k] * s, 0, 1)).sum() for k in range(3) for s in (1, -1)])
                got.append((shown, (area * tone[t].mean(1)).sum() / max(area.sum(), 1e-9)))
            (a, c), (b, d) = got
            main = a > 0.5 * a.max()
            if a.max() > ENOUGH:
                size = (b[main] / a[main]).min()
                lost = name not in KEPT and name not in LOOSE and (size < 1 - LOSS or abs(d / c - 1) > LOSS)
                line = '  à %d m, %s : %.0f m², surface %.0f %%, clarté %.0f %%%s' % (start, name, a.max(), 100 * size, 100 * d / c, ' <<<' if lost else '')
                print(line)
                if lost:
                    bad.append(line)
    return bad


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


def rounded(tone):
    return np.maximum(np.round(np.clip(tone, 0, 1) * GRADES), 1) / GRADES


def dyed(tint, layer):
    """La couleur des sommets telle que la lit site_common.gdshaderinc : le ton (moyenne des trois couleurs), puis les
    parts du rouge et du vert. Une pièce n'a qu'une teinte, ombrée d'un coin à l'autre : ses parts se répètent."""
    tone = rounded(tint.mean(1))
    share = tint / np.maximum(tint.sum(1, keepdims=True), 1e-6)
    out = np.stack([tone, share[:, 0], share[:, 1], layer / 255.0], 1).astype(np.float32)
    read = np.round(out[:, :3] * 255) / 255                               # ce que le shader en relit (tint_of)
    back = read[:, :1] * 3 * np.stack([read[:, 1], read[:, 2], np.maximum(1 - read[:, 1] - read[:, 2], 0)], 1)
    assert np.abs(back - np.clip(tint, 0, 1)).max() < 0.03
    return out


def faced(index):
    """Godot voit l'avant d'une face dans l'autre sens que le format .glb."""
    return np.ascontiguousarray(index.reshape(-1, 3)[:, (0, 2, 1)]).ravel().astype(np.int32)


def lined(index):
    """Les faces d'une forme lointaine rangées par premier sommet : des nombres voisins, un fichier plus léger."""
    t = index.reshape(-1, 3)
    t = np.take_along_axis(t, (np.argmin(t, 1)[:, None] + np.arange(3)) % 3, 1)
    return np.ascontiguousarray(t[np.lexsort((t[:, 2], t[:, 1], t[:, 0]))]).ravel()


def build(family, glb, plan, out, back=0.0):
    names, cell = SETS[family], CELL
    at, normal, uv, tint, layer, tris = read_glb(glb, names)
    at[:, 2] -= back
    plan = json.load(open(plan))
    soil = Soil(plan, back)
    all_ = len(tris)
    tris = righted(at, normal, tris)
    two_sided = np.isin(layer, [names.index(n) for n in THIN + NET if n in names])
    tris = tris[seen(at, tris, two_sided[tris[:, 0]], soil)]
    seen_ = len(tris)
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
    # Les formes de près de toutes les cases, puis ce qui se mesure sur le lieu entier.
    close = []
    for k in range(len(cells)):
        used, local = np.unique(tris[mine == k].ravel(), return_inverse=True)
        close.append(used[near(np.ascontiguousarray(at[used]), normal[used], tint[used], local.ravel())].reshape(-1, 3))
    whole = np.concatenate(close)
    owner = np.repeat(np.arange(len(cells)), [len(c) for c in close])
    tone, kept = np.clip(tint, 0, 1).mean(1), np.isin(names, list(KEPT))
    far_off = visible_from(at, whole, two_sided[whole[:, 0]], spot, soil)
    far_off[rooms(at[whole], plan['homes'], back)] = FAR[-1][0]
    shown = far_off >= FROM * FAR[0][0] * 0.999
    after = tone.copy()
    for faces in (whole[~shown], whole[shown]):                           # l'intérieur ne déteint pas sur la façade
        used, far_tone = away(at, layer, tone, faces[~kept[layer[faces[:, 0]]]], piece)
        after[used] = far_tone
    dye = np.clip(tint, 0, 1) * (after / np.maximum(tone, 1e-6))[:, None]
    loose = np.isin(names, LOOSE)
    lot = patch[whole[:, 0]] % 10 / 10                                    # une touffe part ou reste entière
    wanted, shapes = [], []
    for step, (start, most) in enumerate(FAR):
        part = np.full(len(whole), -1.0)
        for name in KEPT:
            if name in names:
                part[layer[whole[:, 0]] == names.index(name)] = KEPT[name][step]
        plain = (part < 0) & (far_off >= FROM * start * 0.999)
        faces = whole[plain]
        room = np.where(loose[layer[faces[:, 0]]], most, np.minimum(slack(at, faces, piece), most))
        grade = np.clip(np.ceil(np.log2(most / np.maximum(room, 1e-6)) - 1e-6), 0, 5).astype(int)
        made = [[whole[(owner == k) & (lot < part)]] for k in range(len(cells))]
        where = owner[plain] * 8 + grade
        order = np.argsort(where, kind='stable')
        for group in np.split(order, np.flatnonzero(np.diff(where[order])) + 1):
            if len(group):
                used, local = np.unique(faces[group].ravel(), return_inverse=True)
                shape = distant(np.ascontiguousarray(at[used]), normal[used], layer[used], dye[used], spots(at[used]), local.ravel(), most / 2 ** grade[group[0]])
                made[where[group[0]] // 8].append(used[shape].reshape(-1, 3))
        shapes.append([np.concatenate(m) for m in made])
        wanted.append(np.concatenate([faces, whole[lot < part]]))
    # Les coins refaits deviennent des sommets de plus, les mêmes pour toutes les formes.
    sizes = np.cumsum([len(part) for parts in shapes for part in parts])[:-1]
    v, way, fixed = turned(at, normal, np.concatenate([part for parts in shapes for part in parts]))
    fixed = np.split(fixed, sizes)
    shapes = [fixed[k * len(cells):(k + 1) * len(cells)] for k in range(len(FAR))]
    normal = np.concatenate([normal, way])
    at, uv, layer, tint, after = (np.concatenate([a, a[v]]) for a in (at, uv, layer, tint, after))
    two_sided = np.isin(layer, np.flatnonzero(np.isin(names, THIN + NET)))
    bad = weigh(names, at, layer, after, wanted, [np.concatenate(s) for s in shapes]) + pierced(at, two_sided, plan['homes'], back, whole, [np.concatenate(s) for s in shapes])
    blob, pieces, tally = bytearray(), [], np.zeros(1 + len(FAR), int)

    def store(array):
        blob.extend(array.tobytes())
        return [len(blob) - array.nbytes, array.nbytes]
    for k, (sort, cx, cz) in enumerate(cells):
        index, steps = close[k].ravel(), []
        for (start, _), parts in zip(FAR, shapes):                        # une forme trop peu gagnée attend la suivante
            if 0 < parts[k].size <= GAIN * (steps[-1][1] if steps else index).size:
                steps.append((start, parts[k].ravel()))
        tally += [len(index) // 3] + [parts[k].size // 3 for parts in shapes]
        # Sommets rangés dans l'ordre où la forme de près s'en sert, puis ceux que seules les autres gardent.
        used, local = np.unique(np.concatenate([index] + [shape for _, shape in steps]), return_inverse=True)
        local = np.split(local.ravel(), np.cumsum([len(index)] + [len(shape) for _, shape in steps])[:-1])
        ordered = np.zeros(len(index), np.uint32)
        mo.optimize_vertex_cache(ordered, local[0].astype(np.uint32), vertex_count=len(used))
        kept, place = np.unique(ordered, return_index=True)
        order = np.r_[kept[np.argsort(place)], np.setdiff1d(np.arange(len(used)), kept)]
        turn = np.zeros(len(used), np.int32)
        turn[order] = np.arange(len(order))
        order = used[order]
        pieces.append(dict(
            name='%s_%d_%d' % (SORTS[sort], cx, cz), sort=SORTS[sort], count=len(order),
            at=store(at[order].astype(np.float32)), normal=store(normal[order].astype(np.float32)), uv=store(uv[order].astype(np.float32)),
            color=store(dyed(np.clip(tint[order], 0, 1), layer[order])), away=store(np.stack([rounded(after[order]), 0 * after[order]], 1).astype(np.float32)),
            index=store(faced(turn[ordered])), far=[[start, *store(lined(faced(turn[shape])))] for (start, _), shape in zip(steps, local[1:])],
            gone=[start for (start, _), parts in zip(FAR, shapes) if parts[k].size == 0][:1]))
    paints = []
    for n in names:
        p = PAINTS[n]
        paints.append(dict(name=n, tile=list(TILE[n]), rough=p.get('rough', 0.9), metal=p.get('metal', 0.0), spec=p.get('spec', 0.35), bump=p.get('bump', 0.0),
                           glow=p.get('glow', [0.0, 0.0]), cold=p.get('cold', 0.0), rim=p.get('rim', 0.0), through=p.get('through', 0.0), cut=p.get('cut', 0.0)))
    fires = {k: [[*p[:2], round(p[2] - back, 3), *p[3:]] for p in plan[k]] for k in FIRES}
    json.dump(dict(family=family, pieces=pieces, paints=paints, fires=fires), open(out + '.json', 'w'))
    open(out + '.bin', 'wb').write(blob)
    print('%s : %d cases, triangles %d, visibles %d, de près %d, puis %s ; %d sommets, %.1f Mo bruts' % (out.split('/')[-1], len(pieces), all_, seen_, tally[0], ' '.join(map(str, tally[1:])), sum(p['count'] for p in pieces), len(blob) / 1e6))
    if bad:
        sys.exit('Une forme lointaine perd trop : lignes « <<< » ci-dessus (LOSS, HOLES).')


if __name__ == '__main__':
    build(*sys.argv[1:5], float(sys.argv[5]) if len(sys.argv) > 5 else 0.0)
