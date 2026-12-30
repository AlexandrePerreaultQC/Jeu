"""Allège un modèle .glb pour le jeu : moins de triangles, même silhouette, même image.

D'abord, seen() enlève ce qu'aucune caméra ne peut voir (sous une cape, au dos d'une barbe) : de 18
à 31 % des triangles, sans rien perdre. Puis meshoptimizer (pip install meshoptimizer) retire ceux
qui se voient le moins ; les coutures de l'image et les normales sculptées comptent dans son calcul.
Les visages (boîtes) et les matières désignées gardent plus de détail : sans cela, les yeux se
ferment et les dents tombent. Sert à integrer_boss.py ; utilisable pour tout autre modèle.
"""
import ctypes
import json
import math
import struct

import meshoptimizer as mo
import numpy as np
from meshoptimizer._loader import lib

NORMAL_WEIGHT, UV_WEIGHT = 0.35, 0.6  # importance des normales et de l'image dans l'erreur
MOST, MOST_KEPT = 0.030, 0.012         # une forme ne bouge pas de plus que ça (m), moins si elle est gardée
# Valeurs arrondies, invisibles à l'œil : le zip du jeu les tasse bien mieux.
NORMAL_STEP, UV_STEP, PLACE_STEPS = 1 / 32, 1 / 2048, 4096  # normales, image, places (parts de la pièce)
VIEWS, LOWEST = 160, -0.8                # regards essayés autour d'une pièce, et le plus bas (hauteur de sa direction)
GRAZING = 0.08                           # un regard plus rasant ne compte pas
WIDE, CLOSE = 0.04, 8                    # un côté plus long que ça (m) : essayé sur une grille de tant de pas, car un coin peut dépasser
KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
# Le module oublie de décrire cette fonction : sans cela, les nombres passent mal et tout plante.
_floats, _size = ctypes.POINTER(ctypes.c_float), ctypes.c_size_t
lib.meshopt_simplifyWithAttributes.restype = _size
lib.meshopt_simplifyWithAttributes.argtypes = [
    ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), _size, _floats, _size, _size, _floats, _size,
    _floats, _size, ctypes.POINTER(ctypes.c_ubyte), _size, ctypes.c_float, ctypes.c_uint, _floats]


def load(path):
    """{pièce: [surface]} ; une surface : dict(material, at, normal, uv, index)."""
    with open(path, 'rb') as f:
        data = f.read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc, body = json.loads(data[20:20 + length]), data[28 + length:]

    def read(k):
        a = doc['accessors'][k]
        view = doc['bufferViews'][a['bufferView']]
        wide = WIDTHS[a['type']]
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        out = np.frombuffer(body, KINDS[a['componentType']], a['count'] * wide, start)
        return out.reshape(-1, wide) if wide > 1 else out
    pieces = {}
    for node in doc['nodes']:
        if 'mesh' in node:
            pieces[node['name']] = [dict(
                material=doc['materials'][p['material']]['name'],
                at=read(p['attributes']['POSITION']), normal=read(p['attributes']['NORMAL']),
                uv=read(p['attributes']['TEXCOORD_0']), index=read(p['indices']).astype(np.uint32))
                for p in doc['meshes'][node['mesh']]['primitives']]
    return pieces


def save(path, pieces):
    """Écrit un .glb que Godot et graver.gd lisent : une matière par surface, sans image. « color », s'il y est : quatre parts par sommet."""
    names = sorted({s['material'] for surfaces in pieces.values() for s in surfaces})
    doc = dict(asset=dict(version='2.0', generator='alleger.py'), scene=0,
               scenes=[dict(nodes=list(range(len(pieces))))], nodes=[], meshes=[], accessors=[], bufferViews=[],
               materials=[dict(name=n) for n in names])
    blob = bytearray()

    def add(array, kind, target):
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=array.nbytes, target=target))
        entry = dict(bufferView=len(doc['bufferViews']) - 1, count=len(array), type=kind,
                     componentType=5125 if array.dtype == np.uint32 else 5126)
        if kind == 'VEC3':
            entry.update(min=array.min(0).tolist(), max=array.max(0).tolist())
        doc['accessors'].append(entry)
        blob.extend(array.tobytes())
        return len(doc['accessors']) - 1
    for name, surfaces in pieces.items():
        doc['nodes'].append(dict(name=name, mesh=len(doc['meshes'])))
        doc['meshes'].append(dict(name=name, primitives=[dict(
            material=names.index(s['material']), indices=add(s['index'].astype(np.uint32), 'SCALAR', 34963),
            attributes=dict(POSITION=add(s['at'].astype(np.float32), 'VEC3', 34962),
                            NORMAL=add(s['normal'].astype(np.float32), 'VEC3', 34962),
                            TEXCOORD_0=add(s['uv'].astype(np.float32), 'VEC2', 34962),
                            **({'COLOR_0': add(s['color'].astype(np.float32), 'VEC4', 34962)} if 'color' in s else {})))
            for s in surfaces]))
    doc['buffers'] = [dict(byteLength=len(blob))]
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text)
        f.write(struct.pack('<I4s', len(blob), b'BIN\0') + bytes(blob))


def triangles(surfaces):
    return sum(len(s['index']) for s in surfaces) // 3


def _all(surfaces):
    """Toutes les surfaces en une : sommets, normales, points d'image, triangles, surface de chaque sommet."""
    base = np.cumsum([0] + [len(s['at']) for s in surfaces])
    at, normal, uv = (np.concatenate([s[k] for s in surfaces]).astype(np.float32) for k in ('at', 'normal', 'uv'))
    tris = np.concatenate([s['index'] + b for s, b in zip(surfaces, base)]).astype(np.uint32).reshape(-1, 3)
    return at, normal, uv, tris, np.repeat(np.arange(len(surfaces)), np.diff(base))


def seen(surfaces):
    """La pièce sans les triangles qu'on ne voit d'aucun côté. Juste pour une pièce rigide : ce
    qu'elle cache elle-même reste caché dans toutes les poses."""
    import bpy  # noqa: F401  (mathutils en vient)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    at, _, _, tris, owner = _all(surfaces)
    corner = at.astype(float)[tris]
    face = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    tree = BVHTree.FromPolygons(at.tolist(), tris.tolist(), all_triangles=True)
    k = np.arange(VIEWS) + 0.5
    high, turn = 1 - 2 * k / VIEWS, math.pi * (1 + 5 ** 0.5) * k
    wide = np.sqrt(1 - high ** 2)
    ways = np.stack([wide * np.cos(turn), high, wide * np.sin(turn)], 1)[high > LOWEST]
    looks, facing = [Vector(w) for w in ways], face @ ways.T
    spots = np.array([[1 / 3, 1 / 3, 1 / 3], [0.9, 0.05, 0.05], [0.05, 0.9, 0.05], [0.05, 0.05, 0.9],
                      [0.48, 0.48, 0.04], [0.04, 0.48, 0.48], [0.48, 0.04, 0.48]])
    grid = np.array([(i, j, CLOSE - i - j) for i in range(CLOSE + 1) for j in range(CLOSE + 1 - i)]) / CLOSE * 0.94 + 0.02
    wide_ones = np.linalg.norm(corner - np.roll(corner, 1, 1), axis=2).max(1) > WIDE

    def open_to(point, look):
        """Rien entre ce point et qui le regarde de là (les dos des faces ne cachent rien : le jeu ne les dessine pas)."""
        point = Vector(point)
        for _ in range(12):
            hit, normal, _, _ = tree.ray_cast(point, look)
            if hit is None:
                return True
            if normal.dot(look) > 0:
                return False
            point = hit + look * 1e-4
        return False
    visible = np.zeros(len(tris), bool)
    for t in range(len(tris)):
        points = (grid if wide_ones[t] else spots) @ corner[t] + face[t] * 2e-4
        for j in np.argsort(-facing[t]):
            if facing[t, j] < GRAZING:
                break
            if any(open_to(p, looks[j]) for p in points):
                visible[t] = True
                break
    out, start = [], 0
    for s in surfaces:
        mine = visible[start:start + len(s['index']) // 3]
        start += len(mine)
        if mine.any():
            out.append(dict(s, index=s['index'].reshape(-1, 3)[mine].ravel()))
    return out


def _rounded(at, normal, uv):
    """Places, normales et points d'image arrondis ; les sommets devenus pareils n'en font qu'un."""
    low, size = at.min(0), np.maximum(np.ptp(at, 0), 1e-6)
    at = np.round((at - low) / size * PLACE_STEPS) / PLACE_STEPS * size + low
    normal = np.round(normal / NORMAL_STEP) * NORMAL_STEP
    normal = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)
    uv = np.round(uv / UV_STEP) * UV_STEP
    return at.astype(np.float32), normal.astype(np.float32), uv.astype(np.float32)


def _reduce(index, at, extra, lock, goal, most, errors):
    """L'index ramené vers « goal » triangles sans que la forme bouge de plus de « most » (m) ni
    toucher aux sommets de « lock » ; « errors » reçoit de combien elle a bougé."""
    if len(index) // 3 <= goal:
        return index
    out, error = np.zeros(len(index), np.uint32), np.zeros(1, np.float32)
    count = mo.simplify_with_attributes(
        out, index, at, extra, np.array([NORMAL_WEIGHT] * 3 + [UV_WEIGHT] * 2, np.float32), vertex_lock=lock,
        target_index_count=max(int(goal), 1) * 3, target_error=most,
        options=mo.SIMPLIFY_SPARSE | mo.SIMPLIFY_ERROR_ABSOLUTE, result_error=error)
    errors.append(float(error[0]))
    return out[:count]


def lighten(surfaces, goal, keep=(), errors=None):
    """Les surfaces d'une pièce, ramenées à « goal » triangles en tout. keep : [(boîte ou début du
    nom d'une matière, part gardée[, écart permis en mètres])] ; boîte : ((x, y, z) bas, (x, y, z)
    haut), mètres. Les choses fines (brindilles, ficelles) demandent un petit écart permis : sinon
    elles disparaissent. errors : liste qui reçoit les écarts de forme (m)."""
    errors = [] if errors is None else errors
    at, normal, uv, tris, owner = _all(surfaces)
    extra = np.concatenate([normal, uv], 1)
    part, shares = np.full(len(tris), -1), []
    for what, share, *near in keep:
        if isinstance(what, str):
            mine = np.isin(owner[tris[:, 0]], [k for k, s in enumerate(surfaces) if s['material'].startswith(what)])
        else:
            low, high = np.array(what[0], np.float32), np.array(what[1], np.float32)
            mine = ((at[tris] >= low) & (at[tris] <= high)).all((1, 2))
        part[mine & (part < 0)] = len(shares)
        shares.append((share, near[0] if near else MOST_KEPT))
    # Les sommets partagés par deux parts ne bougent dans aucune : rien ne s'ouvre entre elles.
    _, spot = np.unique(np.round(at * 1e5).astype(np.int64), axis=0, return_inverse=True)
    spot = spot.ravel()
    users = np.full((spot.max() + 1, len(shares) + 1), False)
    for k in range(3):
        users[spot[tris[:, k]], part + 1] = True
    lock = (users.sum(1) > 1)[spot].astype(np.uint8)
    kept, left = [], goal
    for k, (share, near) in enumerate(shares):
        mine = tris[part == k].ravel()
        if len(mine):
            out = _reduce(mine, at, extra, lock, len(mine) // 3 * share, near, errors)
            kept.append(out)
            left -= len(out) // 3
    kept.append(_reduce(tris[part < 0].ravel(), at, extra, lock, max(left, goal * 0.2), MOST, errors))
    final = np.concatenate(kept).reshape(-1, 3)
    at, normal, uv = _rounded(at, normal, uv)
    whole = np.concatenate([at, normal, uv, owner[:, None]], 1).astype(np.float32)
    _, first, group = np.unique(whole, axis=0, return_index=True, return_inverse=True)
    final = first[group.ravel()][final].astype(np.uint32)
    final = final[(final[:, 0] != final[:, 1]) & (final[:, 1] != final[:, 2]) & (final[:, 0] != final[:, 2])]
    out = []
    for k, s in enumerate(surfaces):
        mine = final[owner[final[:, 0]] == k].ravel()
        if len(mine) == 0:
            continue
        ordered = np.zeros(len(mine), np.uint32)
        mo.optimize_vertex_cache(ordered, mine, vertex_count=len(at)) # l'ordre se tasse mieux dans le zip
        used, place = np.unique(ordered, return_index=True)
        order = used[np.argsort(place)]
        remap = np.zeros(len(at), np.uint32)
        remap[order] = np.arange(len(order))
        out.append(dict(material=s['material'], at=at[order], normal=normal[order], uv=uv[order], index=remap[ordered]))
    return out
