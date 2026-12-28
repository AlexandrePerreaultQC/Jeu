"""Peinture des trolls d'Opus : dépliage, occlusion, puis chaque point de l'image est peint d'après
le volume d'où vient la maille.

Le jeu n'a pas de carte de relief : la texture en donne l'illusion. Le relief perdu par
l'allègement (plis, muscles, écorce) et le relief fin des recettes (pores, coutures) sont éclairés
par le ciel et creusés dans les fentes.

Deux sortes de matières : les uniques (peau, crâne, pierre), peintes en place, et les échantillons
(Swatch : cordes, écorces, mèches...), peints une seule fois à haute définition et réutilisés par
toutes les pièces de cette matière.
"""
import gc
import math
import os
import resource
import time

import bpy
import numpy as np
from PIL import Image

import forme
import kit
import opus_lib as L

F = np.float32
TINTED = ('tunique', 'galon', 'braies', 'chaperon', 'peau', 'cheveux', 'robe', 'tapis', 'crins')
VARIANT = 100.0  # décalage de S qui choisit la variante d'un échantillon
AVANT = {}       # {objet: fonction(objet, triangles, P, N, G, S) -> G, S}, pour une maille allégée (pnj/atelier.py)


class Texels:
    """Les points de texture d'une matière : position P, normale N, normale de la face F, grad G,
    coordonnées S (le long) et V (en travers), courbures C1 (fine) et C2 (large), occlusion O, pas
    R (mètres entre deux points), U (1 : tourné vers le ciel, -1 : vers le sol), K (numéro de
    variante d'un échantillon). Une recette rend (couleurs 0-255, relief en mètres)."""

    def __init__(self, **arrays):
        self.__dict__.update(arrays)

    def __len__(self):
        return len(self.P)

    def part(self, m):
        """Une partie des points seulement."""
        n = len(self.P)
        return Texels(**{k: v[m] if k != 'along' and np.ndim(v) and len(v) == n else v for k, v in self.__dict__.items()})

    def by_variant(self, paint):
        """Peint chaque variante d'un échantillon à sa façon : paint(points, numéro)."""
        c, h = np.zeros((len(self), 3), F), np.zeros(len(self), F)
        for k in np.unique(self.K):
            m = np.nonzero(self.K == k)[0]
            c[m], h[m] = paint(self.part(m), int(k))
        return c, h

    def moved(self, ds):
        """Les mêmes points, décalés de ds le long de S (échantillons qui se répètent)."""
        other = Texels(**self.__dict__)
        other.S = self.S + F(ds)
        other.P = self.P + (self.along * F(ds)).astype(F)
        return other

    def fine(self, size):
        """Part (0 à 1) d'un détail de la taille donnée que l'image peut montrer sans grésiller."""
        return L.step(1.7, 3.4, size / np.maximum(self.R, 1e-5))


class Swatch:
    """Échantillon : un rectangle de matière peint une fois et réutilisé partout.

    paint : une recette (Texels), ou si unit une tuile (u en travers, v du pied à la pointe, 0 à 1)
    -> couleurs. long, wide : taille en mètres ; res : finesse relative ; v0 : travers du bord ;
    wrap : S se répète tous les long mètres ; variants : plusieurs dessins (S + VARIANT par
    dessin) ; lie : 'down' (S descend : pans, mèches) ou 'across' (S horizontal : cordes)."""

    def __init__(self, paint, long, wide, res=1.0, unit=False, v0=0.0, wrap=False, over=0.05, variants=1, lie='down', shade=0.90):
        self.paint, self.long, self.wide, self.res, self.unit, self.v0 = paint, long, wide, res, unit, v0
        self.wrap, self.over, self.variants, self.lie, self.shade = wrap, over if wrap else 0.0, variants, lie, shade
        self.sheets = []

    def sheet(self, mat, k, x0):
        """Le rectangle, posé dans l'espace face à -z ; coordonnées S et V de la recette."""
        ln, wd = self.long + self.over, self.wide
        st = [(0, 0), (0, wd), (ln, wd), (ln, 0)]
        P = [(x0 + v, -s, 0.0) if self.lie == 'down' else (x0 + s, v, 0.0) for s, v in st]
        ob = L.raw_object('nuancier_%s_%d' % (mat, k), P, np.array([[0, 1, 2, 3]]), mat)
        me = ob.data
        uv = [(s / ln, v / wd) if self.unit else (s, v + self.v0) for s, v in st]
        me.uv_layers.new(name='param').uv.foreach_set('vector', np.array(uv, F).ravel())
        me.uv_layers.new(name='UVMap').uv.foreach_set('vector', np.array(st, F).ravel())
        ob['variante'] = k
        self.sheets.append(ob)
        return ob

    def recipe(self, t):
        if self.unit:
            c, h = self.paint(t.V, t.S), np.zeros(len(t), F)
        else:
            t.along = np.array([0, -1, 0] if self.lie == 'down' else [1, 0, 0], F)
            c, h = self.paint(t)
            if self.wrap:
                c2, h2 = self.paint(t.moved(-self.long))
                w = L.step(0.75 * self.long, self.long, t.S)
                c, h = c + (c2 - c) * w[:, None], h + (h2 - h) * w
        return c * F(self.shade), h

    def apply(self, ob):
        """Donne à une pièce le dépliage de l'échantillon."""
        me = ob.data
        n = len(me.loops)
        par = np.empty(n * 2, F)
        me.uv_layers['param'].uv.foreach_get('vector', par)
        par = par.reshape(n, 2)
        s, v = par[:, 0].astype(float), par[:, 1].astype(float)
        kind = np.zeros(n, int)
        if self.variants > 1:
            kind = np.clip(np.floor(s / VARIANT + 0.02).astype(int), 0, self.variants - 1)
            s = s - kind * VARIANT
        if self.wrap:
            start = np.empty(len(me.polygons), np.int32)
            total = np.empty(len(me.polygons), np.int32)
            me.polygons.foreach_get('loop_start', start)
            me.polygons.foreach_get('loop_total', total)
            owner = np.repeat(np.arange(len(start)), total)
            low = np.full(len(start), 1e9)
            np.minimum.at(low, owner, s)
            s = s - np.floor(low / self.long)[owner] * self.long
        a = np.clip(s if self.unit else s / (self.long + self.over), 0, 1)
        b = np.clip(v if self.unit else (v - self.v0) / self.wide, 0, 1)
        a, b = 0.012 + 0.976 * a, 0.012 + 0.976 * b
        out = np.empty((n, 2))
        for k, sheet in enumerate(self.sheets):
            c = np.empty(8, F)
            sheet.data.uv_layers['UVMap'].uv.foreach_get('vector', c)
            c = c.reshape(4, 2).astype(float)
            m = kind == k
            out[m] = c[0] + a[m, None] * (c[3] - c[0]) + b[m, None] * (c[1] - c[0])
        layer = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
        layer.uv.foreach_set('vector', out.astype(F).ravel())
        me.uv_layers.active = layer


def mirror_order(start, total):
    """Ordre des coins d'une maille retournée en miroir : premier coin gardé, les autres à rebours."""
    out = np.arange(int(total.sum()))
    owner = np.repeat(np.arange(len(start)), total)
    k = out - start[owner]
    return start[owner] + np.where(k == 0, 0, total[owner] - k)


# --- Dépliage -----------------------------------------------------------------

def _relaxed(ob, times=14):
    """Sommets lissés : le dépliage ignore le petit relief, d'où des îlots plus grands."""
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, F)
    me.vertices.foreach_get('co', co)
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    v = co.reshape(n, 3).astype(float)
    deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]
    for _ in range(times):
        s = np.stack([np.bincount(e[:, 0], v[e[:, 1], k], n) + np.bincount(e[:, 1], v[e[:, 0], k], n) for k in range(3)], 1)
        v = 0.5 * v + 0.5 * s / deg
    return co, v.astype(F).ravel()


def _centres(me):
    c = np.empty(len(me.polygons) * 3, F)
    me.polygons.foreach_get('center', c)
    c = c.reshape(-1, 3)
    return np.stack([c[:, 0], c[:, 2], -c[:, 1]], 1)


def _areas(ob, real):
    """Surface vraie et surface dépliée de chaque face."""
    me = ob.data
    me.calc_loop_triangles()
    t = len(me.loop_triangles)
    tl, tv, tp = (np.empty(k, np.int32) for k in (t * 3, t * 3, t))
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('vertices', tv)
    me.loop_triangles.foreach_get('polygon_index', tp)
    uv = np.empty(len(me.loops) * 2, F)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    uv, co = uv.reshape(-1, 2)[tl.reshape(t, 3)], real.reshape(-1, 3)[tv.reshape(t, 3)]
    a3 = np.linalg.norm(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]), axis=1) / 2
    d, e = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    a2 = np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]) / 2
    n = len(me.polygons)
    return np.bincount(tp, a3, n), np.bincount(tp, a2, n)


def _hidden(ob, real, chosen, size=1100):
    """Faces dépliées au même endroit qu'une autre et situées derrière elle (le fond d'une orbite
    sous une arcade) : la peinture de l'une salirait l'autre, il faut les déplier à part."""
    me = ob.data
    me.calc_loop_triangles()
    t = len(me.loop_triangles)
    tl, tv, tp = (np.empty(k, np.int32) for k in (t * 3, t * 3, t))
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('vertices', tv)
    me.loop_triangles.foreach_get('polygon_index', tp)
    uv = np.empty(len(me.loops) * 2, F)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    keep = np.nonzero(chosen[tp])[0]
    uv = uv.reshape(-1, 2)[tl.reshape(t, 3)[keep]] * size
    co = real.reshape(-1, 3)[tv.reshape(t, 3)[keep]]
    way = L.unit(np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0]))
    owner = np.full((size, size), -1, np.int32)
    where = np.zeros((size, size, 3), F)
    back = np.zeros(len(keep), bool)
    for k in range(len(keep)):
        x, y = uv[k, :, 0].tolist(), uv[k, :, 1].tolist()
        area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(area) < 0.2:
            continue
        x0, x1 = max(int(min(x)), 0), min(int(max(x)) + 1, size)
        y0, y1 = max(int(min(y)), 0), min(int(max(y)) + 1, size)
        if x1 <= x0 or y1 <= y0:
            continue
        gx = np.arange(x0, x1, dtype=F) + 0.5
        gy = (np.arange(y0, y1, dtype=F) + 0.5)[:, None]
        w1 = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / area
        w2 = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / area
        inside = (w1 > 0) & (w2 > 0) & (w1 + w2 < 1)
        if not inside.any():
            continue
        spot = co[k, 0] + w1[..., None] * (co[k, 1] - co[k, 0]) + w2[..., None] * (co[k, 2] - co[k, 0])
        o, q = owner[y0:y1, x0:x1], where[y0:y1, x0:x1]
        gap = spot - q
        clash = inside & (o >= 0) & ((gap * gap).sum(-1) > 0.006 ** 2)
        front = inside.copy()
        if clash.any():
            depth = (gap * L.unit(way[k] + way[np.maximum(o, 0)])).sum(-1)
            back[k] |= bool((clash & (depth < 0)).any())
            back[np.unique(o[clash & (depth >= 0)])] = True
            front &= ~(clash & (depth < 0))
        o[front] = k
        q[front] = spot[front]
    out = np.zeros(len(me.polygons), bool)
    out[tp[keep[back]]] = True
    return out


def _project(obs, regions, limit):
    """Découpe et aplatit les sculptures ; regions(objet, centres) : numéros de zones à ne pas
    mélanger (le visage garde ainsi sa propre finesse). Les faces trop couchées, qui
    étireraient la peinture, sont dépliées à part."""
    def cut(ob, chosen, angle):
        ob.data.polygons.foreach_set('select', chosen)
        forme.only(ob)
        bpy.context.scene.tool_settings.use_uv_select_sync = True
        bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0)
        bpy.ops.object.mode_set(mode='OBJECT')

    for ob in obs:
        real, soft = _relaxed(ob, 12 if ob.name.startswith('mousse') else 4)
        zone = regions(ob, _centres(ob.data)) if regions else None
        ob.data.vertices.foreach_set('co', soft)
        ob.data.update()
        zone = np.zeros(len(ob.data.polygons), int) if zone is None else np.asarray(zone, int)
        for z in np.unique(zone):
            cut(ob, zone == z, limit)
            a3, a2 = _areas(ob, real)
            r = a3 / np.maximum(a2, 1e-12)
            m = zone == z
            usual = np.sort(r[m])[m.sum() // 2]
            steep = m & (r > 2.6 * usual)
            if steep.sum() > 12:
                cut(ob, steep, 40)
            for part in (m & ~steep, steep):
                for _ in range(3):
                    under = _hidden(ob, real, part)
                    if not under.any():
                        break
                    cut(ob, under, limit)
                    part = under
        ob.data.vertices.foreach_set('co', real)
        ob.data.update()


def _extent(group, points, count):
    """Diagonale de la boîte de chaque groupe de points."""
    lo, hi = np.full((count, points.shape[1]), 1e9), np.full((count, points.shape[1]), -1e9)
    np.minimum.at(lo, group, points)
    np.maximum.at(hi, group, points)
    return np.linalg.norm(hi - lo, axis=1)


def _islands(obs, density):
    """Met tous les îlots de dépliage à l'échelle réelle (mètres), fois density(objet, centres)."""
    for ob in obs:
        me = ob.data
        nl = len(me.loops)
        uv = np.empty(nl * 2, F)
        me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
        uv = uv.reshape(-1, 2)
        vi = np.empty(nl, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        tl = np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('loops', tl)
        tl = tl.reshape(t, 3)
        n = len(me.vertices)
        co = np.empty(n * 3, F)
        me.vertices.foreach_get('co', co)
        co = co.reshape(n, 3)
        # coins confondus (même sommet, même point du dépliage) : même îlot
        key = np.stack([vi.astype(np.int64), np.round(uv[:, 0] * 20000).astype(np.int64), np.round(uv[:, 1] * 20000).astype(np.int64)], 1)
        _, node = np.unique(key, axis=0, return_inverse=True)
        node = node.ravel()
        tn = node[tl]
        lab = np.arange(node.max() + 1, dtype=np.int32)
        while True:
            m = lab[tn].min(1)
            new = lab.copy()
            for k in range(3):
                np.minimum.at(new, tn[:, k], m)
            new = new[new]
            if np.array_equal(new, lab):
                break
            lab = new
        names, isl = np.unique(lab[tn[:, 0]], return_inverse=True)
        a, b, c = (co[vi[tl[:, k]]] for k in range(3))
        area3 = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        ua, ub, uc = (uv[tl[:, k]] for k in range(3))
        area2 = np.abs((ub[:, 0] - ua[:, 0]) * (uc[:, 1] - ua[:, 1]) - (uc[:, 0] - ua[:, 0]) * (ub[:, 1] - ua[:, 1])) / 2
        s3, s2 = np.bincount(isl, area3), np.bincount(isl, area2)
        mid = (a + b + c) / 3
        mid = np.stack([mid[:, 0], mid[:, 2], -mid[:, 1]], 1)
        w = density(ob, mid)
        loop_isl = np.zeros(nl, np.int32)
        for k in range(3):
            loop_isl[tl[:, k]] = isl
        # un éclat vu par la tranche n'a presque pas de surface à plat : on borne aussi sa longueur
        wide3 = _extent(loop_isl, co[vi], len(names))
        wide2 = _extent(loop_isl, uv, len(names))
        want = np.minimum(np.sqrt(s3 / np.maximum(s2, 1e-12)), 1.25 * wide3 / np.maximum(wide2, 1e-9))
        want = want * np.bincount(isl, area3 * w, len(names)) / np.maximum(s3, 1e-12)
        mean = np.stack([np.bincount(loop_isl, uv[:, k], len(names)) for k in range(2)], 1) / np.maximum(np.bincount(loop_isl, minlength=len(names)), 1)[:, None]
        # tous au centre : la mise en page les écarte ensuite
        uv = (uv - mean[loop_isl]) * want[loop_isl][:, None]
        me.uv_layers['UVMap'].uv.foreach_set('vector', uv.astype(F).ravel())
        ob['ilots'] = len(names)


def unwrap(obs, density, regions=None, limit=62, margin=0.0011):
    """Déplie : les pièces paramétrées suivent leurs coordonnées, les sculptures sont découpées
    par orientation ; puis tout est rangé, chaque îlot à sa vraie taille fois density."""
    free = [ob for ob in obs if 'param' not in ob.data.uv_layers]
    for ob in obs:
        me = ob.data
        if 'UVMap' not in me.uv_layers:
            me.uv_layers.new(name='UVMap')
            if 'param' in me.uv_layers:
                flat = np.empty(len(me.loops) * 2, F)
                me.uv_layers['param'].uv.foreach_get('vector', flat)
                me.uv_layers['UVMap'].uv.foreach_set('vector', flat)
        me.uv_layers.active = me.uv_layers['UVMap']
    _project(free, regions, limit)
    _islands(obs, density)
    forme.only(*obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')


# --- Points de l'image ---------------------------------------------------------

def _raster(objects, size):
    """Pour chaque point de l'image : numéro de triangle et coordonnées dans ce triangle."""
    best = np.full((size, size), -1.3, F)
    tid = np.full((size, size), -1, np.int32)
    bary = np.zeros((size, size, 2), F)
    data, base = [], 0
    for index, ob in enumerate(objects):
        me = ob.data
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        tl = np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('loops', tl)
        tv = np.empty(t * 3, np.int32)
        me.loop_triangles.foreach_get('vertices', tv)
        tl, tv = tl.reshape(t, 3), tv.reshape(t, 3)
        uv = np.empty(len(me.loops) * 2, F)
        me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
        uv = uv.reshape(-1, 2)[tl]
        data.append((index, base, t, tl, tv))
        X, Y = uv[:, :, 0] * size, (1 - uv[:, :, 1]) * size
        for k in range(t):
            x, y = X[k].tolist(), Y[k].tolist()
            area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if abs(area) < 1e-6:
                continue
            x0, x1 = max(int(min(x) - 1.5), 0), min(int(max(x) + 2.5), size)
            y0, y1 = max(int(min(y) - 1.5), 0), min(int(max(y) + 2.5), size)
            if x1 <= x0 or y1 <= y0:
                continue
            gx = np.arange(x0, x1, dtype=F) + 0.5
            gy = (np.arange(y0, y1, dtype=F) + 0.5)[:, None]
            w1 = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / area
            w2 = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / area
            w0 = 1 - w1 - w2
            e0 = abs(area) / max(math.hypot(x[2] - x[1], y[2] - y[1]), 1e-6)
            e1 = abs(area) / max(math.hypot(x[2] - x[0], y[2] - y[0]), 1e-6)
            e2 = abs(area) / max(math.hypot(x[1] - x[0], y[1] - y[0]), 1e-6)
            d = np.minimum(np.minimum(w0 * e0, w1 * e1), w2 * e2)
            b = best[y0:y1, x0:x1]
            m = d > b
            if not m.any():
                continue
            b[m] = np.minimum(d[m], 0.01)
            tid[y0:y1, x0:x1][m] = base + k
            bary[y0:y1, x0:x1][m] = np.stack([w1, w2], -1)[m]
        base += t
    return tid, bary, data


def _corner_data(ob, tl, tv, tri, W):
    """Attributs interpolés d'un objet aux points (triangle tri, poids W)."""
    me = ob.data
    n = len(me.vertices)
    co = L.points(ob)
    nor = np.empty(len(me.loops) * 3, F)
    if 'wn' in me.attributes:
        me.attributes['wn'].data.foreach_get('vector', nor)
        nor = nor.reshape(-1, 3)
    else:
        me.corner_normals.foreach_get('vector', nor)
        nor = nor.reshape(-1, 3)
        nor = np.stack([nor[:, 0], nor[:, 2], -nor[:, 1]], 1)
    grad = np.zeros(n, F)
    if 'grad' in me.attributes:
        me.attributes['grad'].data.foreach_get('value', grad)
    par = np.zeros((len(me.loops), 2), F)
    if 'param' in me.uv_layers:
        flat = np.empty(len(me.loops) * 2, F)
        me.uv_layers['param'].uv.foreach_get('vector', flat)
        par = flat.reshape(-1, 2)
    v, l = tv[tri], tl[tri]
    P = np.einsum('nk,nkd->nd', W, co[v])
    N = np.einsum('nk,nkd->nd', W, nor[l])
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    a, b, c = co[tv[:, 0]], co[tv[:, 1]], co[tv[:, 2]]
    face = np.cross(b - a, c - a)
    face /= np.linalg.norm(face, axis=1, keepdims=True) + 1e-12
    G = (W * grad[v]).sum(1)
    S = np.einsum('nk,nkd->nd', W, par[l])
    return P, N, face[tri].astype(F), G, S


def bake_ao(groups, size, samples, distance):
    """Occlusion de Cycles ; groups : listes d'objets, écartées les unes des autres. Les pièces
    d'échantillon font de l'ombre mais ne sont pas cuites."""
    image = bpy.data.images.new('ao', size, size)
    image.generated_color = (1, 1, 1, 1)
    nodes, obs = [], [ob for g in groups for ob in g]
    for m in {s.material for ob in obs for s in ob.material_slots}:
        m.use_nodes = True
        node = m.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        m.node_tree.nodes.active = node
        nodes.append((m, node))
    for i, g in enumerate(groups):
        for ob in g:
            ob.location = (i * 30.0, 0, 0)
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new('monde')
    scene.world.light_settings.distance = distance
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    forme.only(*[ob for ob in obs if not ob.get('shared')])
    bpy.ops.object.bake(type='AO', margin=2, use_clear=False)
    a = np.empty(size * size * 4, F)
    image.pixels.foreach_get(a)
    for ob in obs:
        ob.location = (0, 0, 0)
    for m, node in nodes:
        m.node_tree.nodes.remove(node)
    bpy.data.images.remove(image)
    return a.reshape(size, size, 4)[::-1, :, 0].copy()


def _neighbours(index, P, span):
    """Voisins de gauche, droite, haut, bas dans l'image (soi-même au bord d'un îlot)."""
    size = index.shape[0]
    pad = np.full((size + 2, size + 2), -1, np.int32)
    pad[1:-1, 1:-1] = index
    here = index >= 0
    me = index[here]
    out = []
    for dy, dx in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        n = pad[1 + dy:size + 1 + dy, 1 + dx:size + 1 + dx][here]
        n = np.where(n < 0, me, n)
        far = ((P[n] - P[me]) ** 2).sum(1) > span * span
        a = np.empty(len(P), np.int32)
        a[me] = np.where(far, me, n)
        out.append(a)
    return out


def _pitch(P, near):
    """Pas local : mètres entre deux points voisins de l'image."""
    l, r, u, d = near
    ids = np.arange(len(P))
    h = np.linalg.norm(P[r] - P[l], axis=1) / np.maximum((r != ids).astype(F) + (l != ids), 1)
    v = np.linalg.norm(P[d] - P[u], axis=1) / np.maximum((d != ids).astype(F) + (u != ids), 1)
    return np.maximum(np.maximum(h, v), 1e-5)


def _slope(H, P, near):
    """Pente du relief H dans le plan de chaque point (vecteur 3D)."""
    l, r, u, d = near
    pu, pv = P[r] - P[l], P[d] - P[u]
    hu, hv = H[r] - H[l], H[d] - H[u]
    E = (pu * pu).sum(1) + 1e-12
    Fm = (pu * pv).sum(1)
    Gm = (pv * pv).sum(1) + 1e-12
    det = E * Gm - Fm * Fm
    det = np.where(det < 1e-18, 1e30, det)
    a = (hu * Gm - hv * Fm) / det
    b = (hv * E - hu * Fm) / det
    g = a[:, None] * pu + b[:, None] * pv
    size = np.linalg.norm(g, axis=1, keepdims=True)
    return g * np.minimum(1.0, 1.4 / (size + 1e-9))


def _blur(H, near, times):
    l, r, u, d = near
    for _ in range(times):
        H = (H * 2 + H[l] + H[r] + H[u] + H[d]) / 6
    return H


def _fill(img, filled):
    """Étend les couleurs entre les îlots : pas de liseré quand l'image est réduite au loin."""
    colors, weights = [img * filled[..., None]], [filled.astype(F)]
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


NEUTRAL = (1.04, 1.0, 0.95)  # creux un peu froids


_clock = [time.time()]


def _memory(stage):
    """Temps passé et mémoire de pointe, pour ne pas étouffer la machine partagée."""
    now = time.time()
    print('   [%s : %.0f s, %.1f Go au plus]' % (stage, now - _clock[0], resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6), flush=True)
    _clock[0] = now


def finish(pieces, png, glb, recipes, swatches=None, size=2048, samples=24, ao=0.72, ao_distance=0.25,
           density=None, regions=None, relief=0.80, shadows=None, angle=55, limit=62, up=(0, 1, 0), lay=None, grow=1.0):
    """pieces : {nom du jeu: [objets]} ; recipes : {matière: recette} ; swatches : {matière: Swatch}.
    shadows : {matière: exposants (r, v, b) de l'ombre} ; moins de 1 : la couleur y reste (une peau
    garde du rouge au fond des plis). up : le haut quand la pièce est en main ; lay : rotation
    appliquée à la fin (armes modelées debout, rangées couchées) ; grow : agrandissement final
    (dragons modelés en réduction)."""
    swatches, shadows = swatches or {}, shadows or {}
    gc.collect()
    _memory('sculpture')
    density = density or (lambda ob, p: np.ones(len(p), F))
    groups = [list(obs) for obs in pieces.values()]
    everything = [ob for g in groups for ob in g]
    recipes = dict(recipes)
    used = set()
    for ob in everything:
        names = [s.material.name for s in ob.material_slots]
        if not names:
            raise ValueError('objet sans matière : %s' % ob.name)
        for name in names:
            if name.startswith(TINTED):
                raise ValueError('matière que le jeu reteinterait : %s' % name)
            if name not in recipes and name not in swatches:
                raise ValueError('matière sans recette : %s' % name)
        ob['shared'] = names[0] in swatches or 'twin' in ob
        used.update(n for n in names if n in swatches)
        if 'wn' not in ob.data.attributes:
            forme.soft(ob, angle)
    for piece, obs in pieces.items():
        print('  ', piece, ', '.join('%s %d' % (ob.name, kit.triangles([ob])) for ob in obs), flush=True)
    sheets, x0 = [], 3.0
    for mat in sorted(used):
        s = swatches[mat]
        recipes[mat] = s.recipe
        for k in range(s.variants):
            sheets.append(s.sheet(mat, k, x0))
            sheets[-1]['res'] = float(s.res)
            x0 += 1.7 + max(s.long + s.over, s.wide)
    solo = [ob for ob in everything if not ob['shared']] + sheets
    fields = {ob.name: L.FIELDS.get(ob.name) for ob in everything}
    unwrap(solo, lambda ob, p: np.full(len(p), ob['res'], F) if 'res' in ob else density(ob, p), regions, limit)
    for ob in everything:
        if 'twin' in ob:
            source = bpy.data.objects[ob['twin']].data
            a = np.empty(len(source.loops) * 2, F)
            source.uv_layers['UVMap'].uv.foreach_get('vector', a)
            if 'mirror' in ob:
                start, total = (np.empty(len(source.polygons), np.int32) for _ in range(2))
                source.polygons.foreach_get('loop_start', start)
                source.polygons.foreach_get('loop_total', total)
                a = a.reshape(-1, 2)[mirror_order(start, total)].ravel()
            layer = ob.data.uv_layers.get('UVMap') or ob.data.uv_layers.new(name='UVMap')
            layer.uv.foreach_set('vector', a)
        elif ob['shared']:
            swatches[ob.material_slots[0].material.name].apply(ob)
    _memory('dépliage')
    occlusion = bake_ao(groups + [sheets] if sheets else groups, size, samples, ao_distance)
    _memory('occlusion')
    tid, bary, data = _raster(solo, size)
    iy, ix = np.nonzero(tid >= 0)
    tri, w = tid[iy, ix], bary[iy, ix]
    W = np.clip(np.stack([1 - w[:, 0] - w[:, 1], w[:, 0], w[:, 1]], 1), 0, 1)
    W /= W.sum(1, keepdims=True)
    n = len(tri)
    P, N, Nf = (np.zeros((n, 3), F) for _ in range(3))
    G, C1, C2, Hv = (np.zeros(n, F) for _ in range(4))
    S = np.zeros((n, 2), F)
    mat, kind = np.full(n, -1, np.int32), np.zeros(n, np.int8)
    names = sorted({s.material.name for ob in solo for s in ob.material_slots})
    share = {}
    for index, base, count, tl, tv in data:
        ob = solo[index]
        m = np.nonzero((tri >= base) & (tri < base + count))[0]
        share[ob.name] = len(m) / n
        if len(m) == 0:
            continue
        P[m], N[m], Nf[m], G[m], S[m] = _corner_data(ob, tl, tv, tri[m] - base, W[m])
        if ob.name in AVANT:
            G[m], S[m] = AVANT[ob.name](ob, tri[m] - base, P[m], N[m], G[m], S[m])
        kind[m] = ob.get('variante', 0)
        slots = np.empty(count, np.int32)
        ob.data.loop_triangles.foreach_get('material_index', slots)
        mat[m] = np.array([names.index(s.material.name) for s in ob.material_slots], np.int32)[slots[tri[m] - base]]
        field = fields.get(ob.name)
        if field is not None:
            R, at, k = L.PLACES.get(ob.name, (np.eye(3), np.zeros(3), 1.0))
            Q = ((P[m] - at.astype(F)) @ R.astype(F)) / F(k)
            e = max(1.5 * min(float(np.diff(a).min()) for a in field.ax), 0.002)
            Hv[m] = np.clip(-field.value(Q) * F(k), -0.006, 0.006)
            C1[m] = field.curvature(Q, e) / F(k)
            C2[m] = field.curvature(Q, e * 3.5) / F(k)
    up = L.unit(up).astype(F)
    U = np.where(np.isin(mat, [k for k, name in enumerate(names) if name in swatches]), 0.0, N @ up).astype(F)
    index = np.full((size, size), -1, np.int32)
    index[iy, ix] = np.arange(n, dtype=np.int32)
    # au-delà de quelques pas, le voisin dans l'image est un autre îlot
    right = np.where(ix + 1 < size, index[iy, np.minimum(ix + 1, size - 1)], -1)
    gap = np.where(right >= 0, np.linalg.norm(P[np.maximum(right, 0)] - P, axis=1), 0)
    med = float(np.median(gap[(right >= 0) & (gap > 0)]))
    near = _neighbours(index, P, max(med * 8, 0.006))
    pitch = _pitch(P, near)
    O = occlusion[iy, ix]
    _memory('points')
    color = np.zeros((n, 3), F)
    H = np.zeros(n, F)
    bend = np.empty((n, 3), F)
    for k, name in enumerate(names):
        m = np.nonzero(mat == k)[0]
        if len(m) == 0:
            continue
        tx = Texels(P=P[m], N=N[m], F=Nf[m], G=G[m], S=S[m, 0], V=S[m, 1], C1=C1[m], C2=C2[m], O=O[m], R=pitch[m], U=U[m], K=kind[m])
        color[m], H[m] = recipes[name](tx)
        bend[m] = shadows.get(name, NEUTRAL)
    glow = np.isin(mat, [k for k, name in enumerate(names) if name.startswith('lueur')])
    _memory('recettes')
    # relief : la vraie normale (volume + relief peint) contre celle que le jeu éclaire
    true = Nf - _slope(Hv + H, P, near)
    true /= np.linalg.norm(true, axis=1, keepdims=True) + 1e-9
    sky = lambda v: 0.62 + 0.30 * (v @ up) - 0.10 * v[:, 2]
    lit = np.clip(sky(true) / np.maximum(sky(N), 0.18), 0.50, 1.60)
    lit = 1 + (lit - 1) * relief
    # creux fins du relief peint, creux et arêtes du volume
    pit = H - _blur(H, near, 6)
    pit = np.clip(pit / 0.0011, -1, 1)
    hollow = np.clip(C1 / 520.0, -1, 1)
    broad = np.clip(C2 / 100.0, -1, 1)
    shade = lit * (1 + np.where(pit < 0, 0.32, 0.18) * pit)
    shade *= 1 + np.where(hollow < 0, 0.27, 0.15) * hollow
    shade *= 1 + np.where(broad < 0, 0.20, 0.10) * broad
    shade *= 1 + 0.06 * U
    f = 1 - ao * (1 - np.clip(O, 0, 1) ** 1.2)
    dark = np.maximum(f * shade, 0.14)
    color = np.where(glow[:, None], color, color * dark[:, None] ** bend)
    img = np.zeros((size, size, 3), F)
    img[iy, ix] = color
    img = _fill(img, tid >= 0).astype(F)
    os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(png)
    for ob in everything:
        me = ob.data
        if 'wn' not in me.attributes:
            nor = np.empty(len(me.loops) * 3, F)
            me.corner_normals.foreach_get('vector', nor)
            nor = nor.reshape(-1, 3)
            nor = np.stack([nor[:, 0], nor[:, 2], -nor[:, 1]], 1)
            me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', nor.ravel())
        if lay is not None:
            turned = np.asarray(lay, F)
            L.set_points(ob, L.points(ob) @ turned.T)
            nor = np.empty(len(me.loops) * 3, F)
            me.attributes['wn'].data.foreach_get('vector', nor)
            me.attributes['wn'].data.foreach_set('vector', (nor.reshape(-1, 3) @ turned.T).ravel())
        if grow != 1.0:
            L.set_points(ob, L.points(ob) * grow)
        for layer in [l.name for l in me.uv_layers if l.name != 'UVMap']:
            me.uv_layers.remove(me.uv_layers[layer])
    print('ÎLOTS', ', '.join('%s %d' % (ob.name, ob['ilots']) for ob in solo if ob.get('ilots', 0) > 12))
    joined = []
    for piece, obs in pieces.items():
        for ob in obs:
            if ob.data.validate(clean_customdata=False):
                print('   maille réparée :', ob.name)
        ob = forme.join(list(obs), piece)
        ob.name = ob.data.name = piece
        me = ob.data
        nor = np.empty(len(me.loops) * 3, F)
        me.attributes['wn'].data.foreach_get('vector', nor)
        nor = nor.reshape(-1, 3)
        nor = np.stack([nor[:, 0], -nor[:, 2], nor[:, 1]], 1)
        me.shade_smooth()
        me.normals_split_custom_set(nor.tolist())
        me.uv_layers.active = me.uv_layers['UVMap']
        for name in ('wn', 'grad'):
            if name in me.attributes:
                me.attributes.remove(me.attributes[name])
        joined.append(ob)
    forme.export(joined, glb)
    counts = {ob.name: kit.triangles([ob]) for ob in joined}
    print('PLACE', ', '.join('%s %.1f%%' % (k, 100 * v) for k, v in sorted(share.items(), key=lambda q: -q[1])[:16]))
    print('TRIANGLES', counts, 'total', sum(counts.values()), '| remplissage %.2f' % (n / (size * size)), '| pas %.2f mm (visage %.2f)' % (med * 1000, float(np.percentile(pitch, 12)) * 1000), flush=True)
    return counts
