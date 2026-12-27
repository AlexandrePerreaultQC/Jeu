"""Peinture des textures d'un modèle : une image par famille, peinte pixel par pixel à partir de
la position 3D (donc sans coutures), puis creux assombris (occlusion de Cycles), arêtes éclaircies
et motifs peints (peintures de guerre, cicatrices, fissures, mousse...).

finish(pieces, png, glb, recipes, marks) fait tout : dépliage, peinture, export.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

import forme  # du jeu (tools/blender dans sys.path)
import kit

PALETTE = 0.08  # part haute de l'image : couleurs des petites pièces (clous, points, lamelles...)
# débuts de noms de matières que le jeu reteinte (graver.gd) : l'image doit alors être grise
TINTED = ('tunique', 'galon', 'braies', 'chaperon', 'peau', 'cheveux', 'robe', 'tapis', 'crins')


# --- Bruits -----------------------------------------------------------------

def _hash(ix, iy, iz, seed):
    n = ix * 374761393 + iy * 668265263 + iz * 1274126177 + seed * 1013904223
    n = (n ^ (n >> 13)) * 1103515245
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF).astype(np.float32) / 0xFFFFFF


def vnoise(p, seed=0):
    """Bruit de valeurs 3D, 0 à 1."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    x, y, z = i[:, 0], i[:, 1], i[:, 2]
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash(x + dx, y + dy, z + dz, seed)
    return out


def fbm(p, scale, octaves=4, seed=0):
    """Somme d'octaves ; scale : taches par mètre. Centré sur 0,5."""
    out, amp, total = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * vnoise(p * (scale * 2 ** o), seed + o * 17)
        total += amp
        amp *= 0.55
    return out / total


def voronoi(p, scale, seed=0):
    """(distance au plus proche, au deuxième, numéro au hasard de la cellule), en cellules."""
    q = p * scale
    i = np.floor(q).astype(np.int64)
    f = (q - i).astype(np.float32)
    d1 = np.full(len(p), 9.0, np.float32)
    d2 = np.full(len(p), 9.0, np.float32)
    ident = np.zeros(len(p), np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                x, y, z = i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz
                px = dx + _hash(x, y, z, seed + 1) - f[:, 0]
                py = dy + _hash(x, y, z, seed + 2) - f[:, 1]
                pz = dz + _hash(x, y, z, seed + 3) - f[:, 2]
                d = np.sqrt(px * px + py * py + pz * pz)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                ident = np.where(closer, _hash(x, y, z, seed + 4), ident)
                d1 = np.minimum(d1, d)
    return d1, d2, ident


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    a = np.asarray(a, np.float32)
    b = np.asarray(b, np.float32)
    return a + (b - a) * np.asarray(t, np.float32)[:, None]


# --- Recettes de matières ---------------------------------------------------
# Chaque recette : (réglages, P positions, N normales, G grad) -> couleurs sRGB (n, 3).
# Réglages : low, high (couleurs), scale (taches par mètre), seed, et ceux dits plus bas.

def _base(r, P, scale):
    s = r.get('seed', 0)
    return mix(r['low'], r['high'], smooth(0.32, 0.68, fbm(P, r.get('scale', scale), 4, s)))


def skin(r, P, N, G):
    """Peau : marbrures, taches, pores, ventre clair (belly : (y bas, y haut, couleur))."""
    s = r.get('seed', 0)
    c = _base(r, P, 6)
    c = mix(c, c * 0.76, smooth(0.54, 0.70, fbm(P, 19, 3, s + 1)) * 0.8)
    d1, _, ident = voronoi(P, r.get('spots', 26), s + 2)
    c = mix(c, c * 0.62, smooth(0.34, 0.16, d1) * (ident > 0.86))
    if 'belly' in r:
        y0, y1, color = r['belly']
        w = smooth(y1, y0, P[:, 1]) * smooth(-0.1, 0.7, -N[:, 2])
        c = mix(c, color, w * 0.85)
    d1, _, _ = voronoi(P, 75, s + 3)
    c = c * (1.0 - 0.13 * smooth(0.34, 0.10, d1))[:, None]
    return c * (1.0 + (vnoise(P * 170, s + 4) - 0.5) * 0.14)[:, None]


def leather(r, P, N, G):
    """Cuir : grain, plis fins, taches d'usure."""
    s = r.get('seed', 0)
    c = _base(r, P, 9)
    d1, d2, _ = voronoi(P, 55, s + 5)
    c = c * (1.0 - 0.20 * smooth(0.12, 0.0, d2 - d1))[:, None]
    c = mix(c, c * 1.22, smooth(0.60, 0.78, fbm(P, 14, 3, s + 6)))
    return c * (1.0 + (vnoise(P * 220, s + 7) - 0.5) * 0.16)[:, None]


def cloth(r, P, N, G):
    """Tissu : trame, plis larges, salissures. weave : fils par mètre."""
    s = r.get('seed', 0)
    c = _base(r, P, 7)
    k = 2 * math.pi * r.get('weave', 95)
    w = np.sin((P[:, 0] + P[:, 2]) * k) * np.sin(P[:, 1] * k)
    c = c * (1.0 + 0.11 * w)[:, None]
    c = mix(c, c * 0.7, smooth(0.58, 0.75, fbm(P, 12, 3, s + 8)) * 0.6)
    return c * (1.0 + (vnoise(P * 260, s + 9) - 0.5) * 0.12)[:, None]


def stone(r, P, N, G):
    """Roche : blocs, joints sombres, grain moucheté."""
    s = r.get('seed', 0)
    c = _base(r, P, 5)
    d1, d2, ident = voronoi(P + (fbm(P, 9, 2, s)[:, None] - 0.5) * 0.08, r.get('cells', 9), s + 10)
    c = c * (0.82 + 0.34 * ident)[:, None]
    c = c * (1.0 - 0.38 * smooth(0.09, 0.0, d2 - d1))[:, None]
    n = vnoise(P * 120, s + 11)
    c = c * (1.0 + (n - 0.5) * 0.30)[:, None]
    return mix(c, c * 1.45, (vnoise(P * 190, s + 12) > 0.80) * 0.5)


def wood(r, P, N, G):
    """Bois : fibres le long de l'axe (axis : 0, 1 ou 2), nœuds."""
    s = r.get('seed', 0)
    axis = r.get('axis', 1)
    stretch = np.full(3, 46.0, np.float32)
    stretch[axis] = 4.5
    warp = (fbm(P, 6, 3, s) - 0.5) * 1.2
    f = vnoise(P * stretch + warp[:, None], s + 13)
    c = mix(r['low'], r['high'], smooth(0.25, 0.75, f))
    d1, _, ident = voronoi(P, 11, s + 14)
    c = mix(c, c * 0.45, smooth(0.28, 0.10, d1) * (ident > 0.8))
    return c * (1.0 + (vnoise(P * stretch * 3, s + 15) - 0.5) * 0.28)[:, None]


def bone(r, P, N, G):
    """Os, corne, ivoire : foncé au pied (grad 0), clair à la pointe, stries et piqûres."""
    s = r.get('seed', 0)
    c = mix(r['low'], r['high'], smooth(0.0, 0.85, G + (fbm(P, 13, 3, s) - 0.5) * 0.7))
    d1, _, ident = voronoi(P, 60, s + 16)
    c = c * (1.0 - 0.30 * smooth(0.25, 0.08, d1) * (ident > 0.6))[:, None]
    bands = r.get('bands', 0.0)
    if bands:
        c = c * (1.0 - bands * smooth(0.55, 1.0, np.sin(G * r.get('count', 40) + fbm(P, 30, 2, s) * 4)))[:, None]
    return c * (1.0 + (vnoise(P * 150, s + 17) - 0.5) * 0.12)[:, None]


def metal(r, P, N, G):
    """Métal : teinte irrégulière, rayures, rouille (rust : (couleur, quantité 0..1))."""
    s = r.get('seed', 0)
    c = _base(r, P, 8)
    q = np.stack([P[:, 0] * 30 + P[:, 1] * 160, P[:, 1] * 30 - P[:, 0] * 160, P[:, 2] * 45], 1)
    c = mix(c, c * 1.5, smooth(0.78, 0.9, vnoise(q, s + 18)) * 0.7)
    if 'rust' in r:
        color, amount = r['rust']
        f = fbm(P, 15, 4, s + 19)
        c = mix(c, color, smooth(0.72 - amount * 0.3, 0.82 - amount * 0.3, f))
    return c * (1.0 + (vnoise(P * 240, s + 20) - 0.5) * 0.16)[:, None]


def fur(r, P, N, G):
    """Poil, barbe, mousse pendante : mèches serrées, pointes claires (tip : couleur)."""
    s = r.get('seed', 0)
    c = _base(r, P, 8)
    f = vnoise(P * np.array([95.0, 22.0, 95.0], np.float32), s + 21)
    c = c * (0.72 + 0.56 * f)[:, None]
    if 'tip' in r:
        c = mix(c, r['tip'], smooth(0.55, 1.0, G))
    return c * (0.82 + 0.3 * smooth(0.0, 0.7, G))[:, None]


def moss(r, P, N, G):
    """Mousse, lichen : grain en petites touffes, sombre au fond."""
    s = r.get('seed', 0)
    c = _base(r, P, 11)
    d1, _, ident = voronoi(P, 62, s + 22)
    c = c * (1.25 - 0.7 * d1 + 0.3 * (ident - 0.5))[:, None]
    if 'tip' in r:
        c = mix(c, r['tip'], smooth(0.5, 1.0, G) * 0.8)
    return c


def gradient(r, P, N, G):
    """Dégradé de low (grad 0) à high (grad 1), avec un peu de grain : griffes, feuilles, chapeaux."""
    s = r.get('seed', 0)
    c = mix(r['low'], r['high'], smooth(0.0, 1.0, G + (fbm(P, r.get('scale', 14), 3, s) - 0.5) * 0.45))
    return c * (1.0 + (vnoise(P * 140, s + 23) - 0.5) * r.get('grain', 0.16))[:, None]


def crystal(r, P, N, G):
    """Cristal : sombre au pied, vif à la pointe, éclats blancs."""
    s = r.get('seed', 0)
    c = mix(r['low'], r['high'], smooth(0.0, 1.0, G))
    d1, d2, ident = voronoi(P, 28, s + 24)
    c = c * (0.78 + 0.45 * ident)[:, None]
    return mix(c, (255, 255, 255), smooth(0.05, 0.0, d2 - d1) * 0.45)


def glow(r, P, N, G):
    return _base(r, P, 24)


def flat(r, P, N, G):
    return _base(r, P, 30)


KINDS = {f.__name__: f for f in (skin, leather, cloth, stone, wood, bone, metal, fur, moss, gradient, crystal, glow, flat)}
NO_AO = ('glow',)


# --- Motifs peints (en 3D, ils épousent la forme) ---------------------------

def _line_weight(P, m, s):
    d, along = kit.seg_dist(P, m['line'])
    w = m['width']
    if m.get('ragged', 0.35):
        w = w * (1.0 + (fbm(P, 38, 3, s) - 0.5) * 2.0 * m.get('ragged', 0.35))
    length = sum((Vector(b) - Vector(a)).length for a, b in zip(m['line'], m['line'][1:]))
    taper = m.get('taper', 0.0)
    if taper:
        u = along / max(length, 1e-6)
        w = w * (1.0 - taper * np.abs(u * 2 - 1) ** 2)
    return d, along, w


def apply_mark(m, c, P, N, G):
    """Peint un motif m sur les couleurs c (voir BRIEF.md pour les réglages)."""
    s = m.get('seed', 5)
    kind = m['type']
    op = m.get('opacity', 0.92)
    if kind == 'stripe':
        d, _, w = _line_weight(P, m, s)
        a = smooth(w * 1.12, w * 0.72, d) * op * (0.72 + 0.56 * fbm(P, 55, 2, s + 1))
        return mix(c, np.asarray(m['color'], np.float32) * (1.0 + (vnoise(P * 150, s) - 0.5) * 0.18)[:, None], np.clip(a, 0, 1))
    if kind == 'scar':
        d, along, w = _line_weight(P, m, s)
        edge = np.exp(-(((d - w) / (w * 0.6 + 1e-6)) ** 2))
        c = mix(c, c * 0.58, edge * 0.75 * (d < w * 3))
        a = smooth(w, w * 0.35, d) * op
        c = mix(c, m.get('color', (172, 122, 108)), a)
        if m.get('stitches', 0.0):
            tick = smooth(0.80, 0.95, np.sin(along * 2 * math.pi / m['stitches'])) * (d < w * 2.6)
            c = mix(c, m.get('thread', (38, 24, 18)), tick)
        return c
    if kind == 'crack':
        q = P + (np.stack([vnoise(P * 34, s), vnoise(P * 34, s + 1), vnoise(P * 34, s + 2)], 1) - 0.5) * m.get('jitter', 0.03)
        d, _, w = _line_weight(q, dict(m, ragged=0.0), s)
        c = mix(c, c * 1.3, smooth(w * 3.2, w * 1.2, d) * smooth(w * 0.8, w * 1.4, d) * 0.35)
        return mix(c, m.get('color', (20, 16, 14)), smooth(w, w * 0.25, d) * op)
    if kind == 'patch':
        d = np.linalg.norm((P - np.asarray(m['center'], np.float32)) / np.asarray(m.get('squash', (1, 1, 1)), np.float32), axis=1)
        r = m['radius'] * (1.0 + (fbm(P, m.get('noise', 22), 3, s) - 0.5) * 2 * m.get('ragged', 0.45))
        a = smooth(r, r * (1 - m.get('soft', 0.25)), d) * op
        col = mix(m['color'], m.get('color2', m['color']), smooth(0.35, 0.65, fbm(P, 40, 2, s + 1)))
        col = col * (1.0 + (vnoise(P * 130, s + 2) - 0.5) * 0.2)[:, None]
        return mix(c, col, a)
    if kind == 'growth':
        # mousse, lichen, givre, neige, cendre : sur les dessus, par plaques
        f = fbm(P, m.get('scale', 8), 4, s)
        a = smooth(1.0 - m.get('amount', 0.45) - 0.06, 1.0 - m.get('amount', 0.45) + 0.06, f + (N[:, 1] - m.get('up', 0.35)) * 0.35)
        if 'center' in m:
            d = np.linalg.norm(P - np.asarray(m['center'], np.float32), axis=1)
            a = a * smooth(m['radius'], m['radius'] * 0.6, d)
        if 'below' in m:
            a = a * smooth(m['below'] + 0.06, m['below'] - 0.06, P[:, 1])
        if 'above' in m:
            a = a * smooth(m['above'] - 0.06, m['above'] + 0.06, P[:, 1])
        d1, _, ident = voronoi(P, m.get('grain', 70), s + 3)
        col = mix(m['color'], m.get('color2', m['color']), ident) * (1.2 - 0.55 * d1)[:, None]
        return mix(c, col, a * op)
    if kind == 'speckle':
        d1, _, ident = voronoi(P, m.get('scale', 30), s)
        a = smooth(m.get('size', 0.3), m.get('size', 0.3) * 0.5, d1) * (ident > 1.0 - m.get('amount', 0.3)) * op
        if 'center' in m:
            d = np.linalg.norm(P - np.asarray(m['center'], np.float32), axis=1)
            a = a * smooth(m['radius'], m['radius'] * 0.6, d)
        return mix(c, m['color'], a)
    raise ValueError('motif inconnu : %s' % kind)


# --- Dépliage, rastérisation, export ----------------------------------------

def _unwrap(big):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in big:
        ob.select_set(True)
        if not ob.data.uv_layers:
            ob.data.uv_layers.new(name='UVMap')
        ob.data.uv_layers[0].name = 'UVMap'
    bpy.context.view_layer.objects.active = big[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0015)
    bpy.ops.object.mode_set(mode='OBJECT')
    squash = 1.0 - PALETTE - 0.004
    for ob in big:
        data = ob.data.uv_layers['UVMap'].uv
        a = np.empty(len(data) * 2, np.float32)
        data.foreach_get('vector', a)
        a[1::2] *= squash
        data.foreach_set('vector', a)


def _palette_uv(ob, cell, count):
    """Toutes les faces d'une petite pièce sur la case de sa matière ; u suit grad."""
    me = ob.data
    layer = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    grad = np.zeros(len(me.vertices), np.float32)
    if 'grad' in me.attributes:
        me.attributes['grad'].data.foreach_get('value', grad)
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', loops)
    uv = np.empty((len(loops), 2), np.float32)
    uv[:, 0] = (cell + 0.04 + 0.92 * grad[loops]) / count
    uv[:, 1] = 1.0 - PALETTE / 2
    layer.uv.foreach_set('vector', uv.ravel())


def _curvature(me, co):
    n = len(co)
    normals = np.empty(n * 3, np.float32)
    me.vertex_normals.foreach_get('vector', normals)
    normals = normals.reshape(n, 3)
    edges = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', edges)
    a, b = edges[0::2], edges[1::2]
    d = co[b] - co[a]
    length = np.linalg.norm(d, axis=1) + 1e-9
    total = np.zeros(n, np.float32)
    count = np.zeros(n, np.float32)
    np.add.at(total, a, -(d * normals[a]).sum(1) / length)
    np.add.at(total, b, (d * normals[b]).sum(1) / length)
    np.add.at(count, a, 1)
    np.add.at(count, b, 1)
    curv = total / np.maximum(count, 1)
    for _ in range(2):
        acc = np.zeros(n, np.float32)
        np.add.at(acc, a, curv[b])
        np.add.at(acc, b, curv[a])
        curv = (curv + acc / np.maximum(count, 1)) / 2
    return curv


def _raster(obs, names, size):
    """Tampons par pixel : position, normale, grad, courbure, matière."""
    buf = {'pos': np.zeros((size, size, 3), np.float32), 'nor': np.zeros((size, size, 3), np.float32),
           'grad': np.zeros((size, size), np.float32), 'curv': np.zeros((size, size), np.float32),
           'mat': np.full((size, size), -1, np.int16), 'best': np.full((size, size), -1.2, np.float32)}
    for ob in obs:
        me = ob.data
        me.calc_loop_triangles()
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(n, 3)
        curv = _curvature(me, co)
        grad = np.zeros(n, np.float32)
        if 'grad' in me.attributes:
            me.attributes['grad'].data.foreach_get('value', grad)
        corner = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get('vector', corner)
        corner = corner.reshape(-1, 3)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
        uv = uv.reshape(-1, 2)
        t = len(me.loop_triangles)
        tl = np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('loops', tl)
        tv = np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', tv)
        tm = np.empty(t, np.int32)
        me.loop_triangles.foreach_get('material_index', tm)
        tl, tv = tl.reshape(t, 3), tv.reshape(t, 3)
        mats = np.array([names.index(s.material.name) for s in ob.material_slots], np.int16)
        px = uv[tl][:, :, 0] * size
        py = (1.0 - uv[tl][:, :, 1]) * size
        for k in range(t):
            x, y = px[k], py[k]
            if y.mean() < PALETTE * size:
                continue  # case de palette
            x0, x1 = max(int(x.min() - 1.5), 0), min(int(x.max() + 2.5), size)
            y0, y1 = max(int(y.min() - 1.5), 0), min(int(y.max() + 2.5), size)
            area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if x1 <= x0 or y1 <= y0 or abs(area) < 1e-6:
                continue
            gx = np.arange(x0, x1, dtype=np.float32) + 0.5
            gy = (np.arange(y0, y1, dtype=np.float32) + 0.5)[:, None]
            w1 = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / area
            w2 = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / area
            w0 = 1.0 - w1 - w2
            # distance signée (en pixels) à l'arête la plus proche, positive à l'intérieur
            e = [math.hypot(x[2] - x[1], y[2] - y[1]), math.hypot(x[2] - x[0], y[2] - y[0]), math.hypot(x[1] - x[0], y[1] - y[0])]
            d = np.minimum(np.minimum(w0 * abs(area) / max(e[0], 1e-6), w1 * abs(area) / max(e[1], 1e-6)), w2 * abs(area) / max(e[2], 1e-6))
            best = buf['best'][y0:y1, x0:x1]
            m = d > best
            m &= (d > -1.2)
            if not m.any():
                continue
            iy, ix = np.nonzero(m)
            W = np.clip(np.stack([w0[iy, ix], w1[iy, ix], w2[iy, ix]], 1), 0, 1)
            W /= W.sum(1, keepdims=True)
            yy, xx = iy + y0, ix + x0
            buf['best'][yy, xx] = np.minimum(d[iy, ix], 0.01)
            buf['pos'][yy, xx] = W @ co[tv[k]]
            buf['nor'][yy, xx] = W @ corner[tl[k]]
            buf['grad'][yy, xx] = W @ grad[tv[k]]
            buf['curv'][yy, xx] = W @ curv[tv[k]]
            buf['mat'][yy, xx] = mats[tm[k]]
    # du repère de Blender à celui du jeu
    for key in ('pos', 'nor'):
        a = buf[key]
        buf[key] = np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
    return buf


def _bake_ao(obs, size, samples, distance):
    """Occlusion de Cycles, pièces écartées pour que l'une n'assombrisse pas l'autre."""
    image = bpy.data.images.new('ao', size, size)
    image.generated_color = (1, 1, 1, 1)
    nodes = []
    for m in {s.material for ob in obs for s in ob.material_slots}:
        m.use_nodes = True
        node = m.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        m.node_tree.nodes.active = node
        nodes.append((m, node))
    for i, ob in enumerate(obs):
        ob.location = (i * 30.0, 0, 0)
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new('monde')
    scene.world.light_settings.distance = distance
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type='AO', margin=2, use_clear=False)
    a = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(a)
    for ob in obs:
        ob.location = (0, 0, 0)
    for m, node in nodes:
        m.node_tree.nodes.remove(node)
    bpy.data.images.remove(image)
    return a.reshape(size, size, 4)[::-1, :, 0].copy()


def _shade(color, ao, N, curv, strength):
    out = color * (1.0 + 0.10 * np.clip(N[:, 1], -1, 1) - 0.035)[:, None]
    k = np.clip(curv * 3.2, -1, 1)
    out = out * (1.0 + np.where(k > 0, k * 0.22, k * 0.26))[:, None]
    f = 1.0 - strength * (1.0 - np.clip(ao, 0, 1) ** 1.3)
    # les creux tirent vers le froid sombre plutôt que vers le gris
    return out * np.stack([f ** 1.08, f, f ** 0.94], 1)


def _fill(img, filled):
    """Remplit les vides entre les îlots avec leurs voisins, à des échelles de plus en plus
    larges : sans cela, le fond noir bave sur le modèle vu de loin."""
    colors, weights = [img * filled[..., None]], [filled.astype(np.float32)]
    while weights[-1].shape[0] > 1:
        h = weights[-1].shape[0] // 2
        colors.append(colors[-1].reshape(h, 2, h, 2, 3).sum((1, 3)))
        weights.append(weights[-1].reshape(h, 2, h, 2).sum((1, 3)))
    out = colors[-1] / np.maximum(weights[-1], 1e-6)[..., None]
    for c, w in zip(colors[-2::-1], weights[-2::-1]):
        out = np.repeat(np.repeat(out, 2, 0), 2, 1)
        known = w > 0
        out[known] = c[known] / w[known][:, None]
    return out


def finish(pieces, png, glb, recipes, marks=(), small=(), size=2048, ao=0.72, ao_distance=0.22, samples=32, angle=55, tinted=False):
    """pieces : {nom de pièce du jeu: [objets]}. recipes : {nom de matière: {'kind': ..., ...}}.
    marks : motifs peints (chacun avec 'on' : matières visées). small : objets (ou noms) des
    petites pièces, colorées par la palette. Écrit png et glb ; rend les triangles par pièce."""
    small_names = {o if isinstance(o, str) else o.name for o in small}
    everything = [ob for obs in pieces.values() for ob in obs]
    for ob in everything:
        if not ob.material_slots:
            raise ValueError('objet sans matière : %s' % ob.name)
    names = sorted({s.material.name for ob in everything for s in ob.material_slots})
    bad = [n for n in names if n.startswith(TINTED)]
    if bad and not tinted:
        raise ValueError('matières que le jeu reteinterait (renommer, ex. cuir_peau) : %s' % ', '.join(bad))
    missing = [n for n in names if n not in recipes]
    if missing:
        raise ValueError('matières sans recette : %s' % ', '.join(missing))
    big = [ob for ob in everything if ob.name not in small_names]
    little = [ob for ob in everything if ob.name in small_names]
    _unwrap(big)
    for ob in little:
        _palette_uv(ob, names.index(ob.material_slots[0].material.name), len(names))
    joined = []
    for piece, obs in pieces.items():
        ob = forme.join(list(obs), piece)
        ob.name = ob.data.name = piece
        if 'UVMap' in ob.data.uv_layers:
            ob.data.uv_layers.active = ob.data.uv_layers['UVMap']
        forme.soft(ob, angle)
        joined.append(ob)
    occlusion = _bake_ao(joined, size, samples, ao_distance)
    buf = _raster(joined, names, size)
    img = np.zeros((size, size, 3), np.float32)
    filled = buf['mat'] >= 0
    for index, name in enumerate(names):
        where = buf['mat'] == index
        if not where.any():
            continue
        r = recipes[name]
        ys, xs = np.nonzero(where)
        for start in range(0, len(ys), 250000):
            y, x = ys[start:start + 250000], xs[start:start + 250000]
            P, N, G, K = buf['pos'][y, x], buf['nor'][y, x], buf['grad'][y, x], buf['curv'][y, x]
            N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
            c = KINDS[r['kind']](r, P, N, G)
            for m in marks:
                if name in m['on']:
                    c = apply_mark(m, c, P, N, G)
            if r['kind'] not in NO_AO:
                c = _shade(c, occlusion[y, x], N, K, r.get('ao', ao))
            img[y, x] = c
    img = _fill(img, filled).astype(np.float32)
    # palette des petites pièces
    rows = int(PALETTE * size)
    cell = size / len(names)
    for index, name in enumerate(names):
        r = recipes[name]
        x0, x1 = int(index * cell), int((index + 1) * cell)
        w, h = x1 - x0, rows
        xx, yy = np.meshgrid(np.arange(w), np.arange(h))
        g = np.clip((xx.ravel() / max(w - 1, 1) - 0.04) / 0.92, 0, 1).astype(np.float32)
        P = np.stack([xx.ravel() * 0.0016, yy.ravel() * 0.0016, np.full(w * h, index * 0.37)], 1).astype(np.float32)
        N = np.tile(np.array([0.0, 0.3, -0.95], np.float32), (w * h, 1))
        c = KINDS[r['kind']](r, P, N, g)
        if r['kind'] not in NO_AO:
            c = c * (0.86 + 0.2 * g)[:, None]
        img[0:h, x0:x1] = c.reshape(h, w, 3)
    os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(png)
    forme.export(joined, glb)
    counts = {ob.name: kit.triangles([ob]) for ob in joined}
    print('TRIANGLES', counts, 'total', sum(counts.values()))
    return counts
