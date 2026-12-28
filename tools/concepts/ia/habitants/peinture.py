"""Peinture des habitants : la même méthode que celle du troll (troll/opus_peinture.py, dont on
reprend le dépliage et le relief), réglée pour des pièces humaines : membres en miroir qui
partagent leur image, ombres prises dans la pose de repos, étoffes et sculptures mêlées."""
import gc
import math
import os
import time

import bpy
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

import forme
import maille
import kit
import opus_lib as L
import opus_peinture as T

F = np.float32
COOL = (1.05, 1.0, 0.94)     # creux un peu froids
FLESH = (0.80, 1.05, 1.10)   # creux de la peau : le rouge y reste
_clock = [time.time()]


def tick(stage):
    now = time.time()
    print('   [%s : %.0f s]' % (stage, now - _clock[0]), flush=True)
    _clock[0] = now


def mirror(obs, suffix='_g'):
    """Copies en miroir (x -> -x) qui réutiliseront la peinture de l'original."""
    out = []
    for ob in obs:
        new = L.twin(ob, ob.name + suffix)
        v = L.points(new).copy()
        v[:, 0] *= -1
        L.set_points(new, v)
        if 'wn' in new.data.attributes:
            n = np.empty(len(new.data.loops) * 3, F)
            new.data.attributes['wn'].data.foreach_get('vector', n)
            n = n.reshape(-1, 3)
            n[:, 0] *= -1
            new.data.attributes['wn'].data.foreach_set('vector', n.ravel())
        new['miroir'] = 1          # l'endroit est rétabli à la fin, une fois la peinture reprise
        out.append(new)
    return out


def shift(obs, by):
    """Déplace des objets (et le volume que la peinture relit) dans le repère d'une autre pièce."""
    by = np.asarray(by, float)
    for ob in obs:
        L.set_points(ob, L.points(ob) + by.astype(F))
        R, at, k = L.PLACES.get(ob.name, (np.eye(3), np.zeros(3), 1.0))
        L.PLACES[ob.name] = (R, np.asarray(at, float) + by, k)
    return obs


def _labels(ob):
    """Îlot de chaque face : coins qui partagent un sommet et un même point du dépliage."""
    me = ob.data
    nl = len(me.loops)
    uv, vi = np.empty(nl * 2, F), np.empty(nl, np.int32)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    me.loops.foreach_get('vertex_index', vi)
    uv = uv.reshape(-1, 2)
    start, total = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get('loop_start', start)
    me.polygons.foreach_get('loop_total', total)
    face = np.repeat(np.arange(len(start)), total)
    key = np.stack([vi.astype(np.int64), np.round(uv[:, 0] * 20000).astype(np.int64), np.round(uv[:, 1] * 20000).astype(np.int64)], 1)
    _, node = np.unique(key, axis=0, return_inverse=True)
    node = node.ravel()
    lab = np.arange(len(start))
    while True:
        low = np.full(node.max() + 1, 1 << 40)
        np.minimum.at(low, node, lab[face])
        new = lab.copy()
        np.minimum.at(new, face, low[node])
        if np.array_equal(new, lab):
            return lab, uv, face
        lab = new


def _folded(ob, real, size=2200):
    """Faces cachées par une autre du même îlot, une fois les îlots écartés les uns des autres."""
    lab, uv, face = _labels(ob)
    names, isl = np.unique(lab, return_inverse=True)
    li = isl[face]
    lo, hi = np.full((len(names), 2), 1e9), np.full((len(names), 2), -1e9)
    np.minimum.at(lo, li, uv)
    np.maximum.at(hi, li, uv)
    box = hi - lo
    k = 0.93 / math.sqrt(max((box[:, 0] * box[:, 1]).sum() * 1.9, 1e-9))
    for _ in range(8):                                      # rangement en étagères
        w, h = box[:, 0] * k + 0.002, box[:, 1] * k + 0.002
        at, x, y, tall = np.zeros((len(names), 2)), 0.0, 0.0, 0.0
        for i in np.argsort(-h):
            if x + w[i] > 1:
                x, y, tall = 0.0, y + tall, 0.0
            at[i] = x, y
            x, tall = x + w[i], max(tall, h[i])
        if y + tall <= 1:
            break
        k *= 0.88
    me = ob.data
    me.uv_layers['UVMap'].uv.foreach_set('vector', ((uv - lo[li]) * k + at[li] + 0.001).astype(F).ravel())
    under = T._hidden(ob, real, np.ones(len(me.polygons), bool), size)
    me.uv_layers['UVMap'].uv.foreach_set('vector', uv.ravel())
    return under


def _flat(ob, real, chosen):
    """Dernier recours : chaque face choisie devient un îlot à elle seule, donc sans chevauchement."""
    me = ob.data
    n = len(me.loops)
    uv = np.empty(n * 2, F)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    uv = uv.reshape(-1, 2)
    co = real.reshape(-1, 3).astype(float)
    for j, k in enumerate(np.nonzero(chosen)[0]):
        p = me.polygons[k]
        l = list(p.loop_indices)
        q = co[[me.loops[i].vertex_index for i in l]]
        x = L.unit(q[1] - q[0])
        z = L.unit(np.cross(q[1] - q[0], q[-1] - q[0]))
        y = np.cross(z, x)
        uv[l] = np.stack([(q - q[0]) @ x + 10.0 + 3.0 * j, (q - q[0]) @ y], 1)
    me.uv_layers['UVMap'].uv.foreach_set('vector', uv.ravel())
    me.attributes.new('seul', 'BOOLEAN', 'FACE').data.foreach_set('value', np.asarray(chosen, bool))


def _project(obs, regions, limit):
    """Aplatit les sculptures comme opus_peinture, sans jamais laisser deux faces l'une sur l'autre."""
    T._project(obs, regions, limit)
    for ob in obs:
        real = np.empty(len(ob.data.vertices) * 3, F)
        ob.data.vertices.foreach_get('co', real)
        under = _folded(ob, real)
        if under.any():
            _flat(ob, real, under)
            if under.sum() > 24:
                print('   %s : %d faces dépliées à part' % (ob.name, under.sum()))


def _unwrap(obs, density, regions, limit, quick, margin=0.0011):
    """Dépliage complet ; quick : rangement rapide, moins serré (brouillons)."""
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
    T._islands(obs, density)
    forme.only(*obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.select_all(action='SELECT')
    if quick:
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='SCALED', margin=margin * 2, shape_method='AABB')
    else:
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')


def _ao(obs, spots, size, samples, distance):
    """Occlusion : chaque objet à sa place de repos (spots), les groupes écartés entre eux."""
    image = bpy.data.images.new('ao', size, size)
    image.generated_color = (1, 1, 1, 1)
    nodes = []
    for m in {s.material for ob in obs for s in ob.material_slots}:
        m.use_nodes = True
        node = m.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        m.node_tree.nodes.active = node
        nodes.append((m, node))
    for ob in obs:
        x, y, z = spots.get(ob.name, (0, 0, 0))
        ob.location = (x, -z, y)
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new('monde')
    scene.world.light_settings.distance = distance
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    forme.only(*[ob for ob in obs if not ob.get('shared')])
    bpy.ops.object.bake(type='AO', margin=3, use_clear=False)
    a = np.empty(size * size * 4, F)
    image.pixels.foreach_get(a)
    for ob in obs:
        ob.location = (0, 0, 0)
    for m, node in nodes:
        m.node_tree.nodes.remove(node)
    bpy.data.images.remove(image)
    return a.reshape(size, size, 4)[::-1, :, 0].copy()


def _median(q, n, v, among, reach, many):
    """Pour chaque mesure (point q, normale n, valeur v), la médiane des mesures among (points,
    normales, valeurs) les plus proches qui regardent du même côté."""
    tree = cKDTree(among[0])
    out = np.empty(len(q))
    for a in range(0, len(q), 120000):
        c = slice(a, a + 120000)
        d, i = tree.query(q[c], k=many, distance_upper_bound=reach, workers=4)
        ok = np.isfinite(d)
        i = np.where(ok, i, 0)
        ok &= (among[1][i] * n[c][:, None]).sum(-1) > 0.55
        near = np.where(ok, among[2][i], np.nan)
        near[:, 0] = v[c]
        out[c] = np.nanmedian(near, axis=1)
    return out


def _calm(occ, rep, P, N, skin, reach=0.0055):
    """Sur la peau, chaque mesure prend la médiane de ses voisines dans l'espace : un éclat de la
    maille, à moitié enfoncé entre ses voisins, se croit à l'ombre et ferait une tache. Un second
    passage, deux fois plus large, éclaircit les petits points sombres au bord des paupières et des
    lèvres. Ailleurs, seules les mesures isolées sont reprises. Les vrais creux sont peints d'après
    leur courbure."""
    out = occ.copy()
    for on, drop in ((skin, 0.0), (~skin, 0.30)):
        yy, xx = np.nonzero((rep >= 0) & on[np.maximum(rep, 0)])
        if len(yy) < 60:
            continue
        r = rep[yy, xx]
        q, n, v = P[r], N[r], occ[yy, xx]
        mid = _median(q, n, v, (q, n, v), reach, 14 if drop else 28)
        if drop:
            mid = np.where(v < mid - drop, mid, v)
        else:
            mid = np.maximum(mid, _median(q, n, mid, (q[::4], n[::4], mid[::4]), reach * 1.8, 26))
        out[yy, xx] = mid
    return out


COVERED = 0.08                                                 # occlusion d'un point couvert de tout près


def _read_ao(occ, index, P, N, iy, ix, step, alone, skin=None):
    """L'occlusion, cuite à demi-taille, relue sans passer d'un îlot à l'autre : un point ne prend
    que des mesures voisines aussi dans l'espace ; un îlot trop petit, ou une face dépliée à part
    (alone), prend celles d'à côté. skin : points de peau, dont l'ombre est lissée."""
    small = len(occ)
    four = np.stack([index[0::2, 0::2], index[0::2, 1::2], index[1::2, 0::2], index[1::2, 1::2]], -1)
    rep = four.max(-1)
    q = P[np.maximum(four, 0)]
    whole = (four >= 0).all(-1) & (np.linalg.norm(q - q.mean(2, keepdims=True), axis=-1).max(-1) < step * 6)
    rep = np.where(whole & ~alone[np.maximum(rep, 0)], rep, -1)
    if skin is not None:
        # tout noir : caché sous un ourlet ou une courroie, il n'apprend rien aux points voisins, qu'on voit
        rep = np.where((occ < COVERED) & ~skin[np.maximum(rep, 0)], -1, rep)
        occ = _calm(occ, rep, P, N, skin, max(0.0055, step * 5.0))
    fy, fx = np.clip((iy + 0.5) / 2 - 0.5, 0, small - 1.001), np.clip((ix + 0.5) / 2 - 0.5, 0, small - 1.001)
    y0, x0 = fy.astype(int), fx.astype(int)
    ay, ax = fy - y0, fx - x0
    total, out = np.zeros(len(P)), np.zeros(len(P))
    for dy, dx, w in ((0, 0, (1 - ay) * (1 - ax)), (0, 1, (1 - ay) * ax), (1, 0, ay * (1 - ax)), (1, 1, ay * ax)):
        r = rep[y0 + dy, x0 + dx]
        ok = r >= 0
        near = ok & (((P[np.maximum(r, 0)] - P) ** 2).sum(1) < (step * 7) ** 2) & ((N[np.maximum(r, 0)] * N).sum(1) > 0.2)
        w = (w + 0.02) * near
        total += w
        out += w * occ[y0 + dy, x0 + dx]
    lost = np.nonzero((total < 0.02) | alone)[0]
    out = out / np.maximum(total, 1e-6)
    if len(lost):
        yy, xx = np.nonzero(rep >= 0)
        r = rep[yy, xx]
        tree = cKDTree(P[r] + N[r] * 0.005)
        d, i = tree.query(P[lost] + N[lost] * 0.005, k=4, workers=4)
        w = 1 / (d + 0.0004)
        out[lost] = (occ[yy, xx][i] * w).sum(1) / w.sum(1)
    return out.astype(F)


def _check(recipes, names):
    """Essaie chaque recette sur quelques points : une faute se voit tout de suite, pas à la fin."""
    g = np.random.default_rng(1)
    n = 12
    v = lambda *k: g.uniform(-0.05, 0.05, k).astype(F)
    for name in names:
        t = T.Texels(P=v(n, 3), N=L.unit(v(n, 3)).astype(F), F=L.unit(v(n, 3)).astype(F), G=v(n), S=v(n), V=v(n), C1=v(n), C2=v(n), O=np.ones(n, F), R=np.full(n, 0.001, F), U=v(n), K=np.zeros(n, np.int8))
        c, h = recipes[name](t)
        if np.shape(c) != (n, 3) or np.shape(h) != (n,):
            raise ValueError('recette %s : formes %s et %s' % (name, np.shape(c), np.shape(h)))


def _inward(v, near, times=2):
    """Au bord d'un îlot il manque des voisins pour mesurer une pente : on prend celle d'à côté."""
    ids = np.arange(len(v))
    whole = np.ones(len(v), bool)
    for q in near:
        whole &= q != ids
    out = v.copy()
    for _ in range(times):
        b = np.nonzero(~whole)[0]
        total, count = np.zeros((len(b), 3), F), np.zeros(len(b), F)
        for q in near:
            ok = whole[q[b]]
            total += out[q[b]] * ok[:, None]
            count += ok
        got = count > 0
        out[b[got]] = total[got] / count[got][:, None]
        whole[b[got]] = True
    out[~whole] = 0
    return out


def _seamless(v, index, P, N, iy, ix, step, band=3, reach=3.0):
    """Raccorde une mesure d'un îlot à l'autre : au bord, chaque point prend la moyenne de ses
    voisins dans l'espace, de quelque îlot qu'ils viennent."""
    here = index >= 0
    deep = here.copy()
    edge = np.zeros(len(P), F)
    for k in range(band):                                         # part de moyenne : forte au bord, nulle ensuite
        pad = np.pad(deep, 1)
        deep = deep & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
        edge = np.maximum(edge, np.where(deep[iy, ix], 0, 1 - k / band))
    b = np.nonzero(edge > 0)[0]
    if len(b) < 8:
        return v
    d, i = cKDTree(P[b]).query(P[b], k=9, distance_upper_bound=step * reach, workers=4)
    ok = np.isfinite(d)
    i = b[np.where(ok, i, 0)]
    w = ok * np.clip((N[i] * N[b][:, None]).sum(-1), 0, 1) ** 2 * np.exp(-(np.where(ok, d, 0) / (step * 1.4)) ** 2)
    out = v.copy()
    out[b] = v[b] + ((w * v[i]).sum(1) / np.maximum(w.sum(1), 1e-6) - v[b]) * edge[b]
    return out


def finish(pieces, path, recipes, swatches=None, size=2048, samples=16, ao=0.66, ao_distance=0.13, density=None, regions=None,
           relief=0.85, shadows=None, rest=None, limit=62, angle=55, quick=False, probe=None, tones=None, lift=None):
    """pieces : {pièce: [objets]} ; path : sans extension (écrit .png et .glb) ; rest : {pièce:
    (groupe, décalage)} place de repos, pour les ombres ; tones(couleurs, points, à qui, noms) :
    dernière retouche des teintes ; lift : {matière: lumière qu'elle reçoit au moins, un nombre ou une
    fonction des points}, pour ce qu'un mouvement découvre (la nuque et le col, quand la tête tourne) ;
    le reste comme opus_peinture.finish."""
    swatches, shadows, rest = swatches or {}, shadows or {}, rest or {}
    gc.collect()
    tick('formes')
    density = density or (lambda ob, p: np.ones(len(p), F))
    everything = [ob for obs in pieces.values() for ob in obs]
    recipes = dict(recipes)
    used = set()
    for ob in everything:
        names = [s.material.name for s in ob.material_slots]
        for name in names:
            if name.startswith(T.TINTED):
                raise ValueError('matière que le jeu reteinterait : %s' % name)
            if name not in recipes and name not in swatches:
                raise ValueError('matière sans recette : %s (%s)' % (name, ob.name))
        ob['shared'] = names[0] in swatches or 'twin' in ob
        used.update(n for n in names if n in swatches)
        if 'wn' not in ob.data.attributes:
            forme.soft(ob, angle)
        elif not names[0].startswith('meche_'):
            maille.facing(ob)
    sheets, x0 = [], 60.0
    for mat in sorted(used):
        s = swatches[mat]
        recipes[mat] = s.recipe
        for k in range(s.variants):
            sheets.append(s.sheet(mat, k, x0))
            sheets[-1]['res'] = float(s.res)
            x0 += 1.7 + max(s.long + s.over, s.wide)
    solo = [ob for ob in everything if not ob['shared']] + sheets
    _check(recipes, sorted({sl.material.name for ob in solo for sl in ob.material_slots}))
    fields = {ob.name: L.FIELDS.get(ob.name) for ob in everything}
    _unwrap(solo, lambda ob, p: np.full(len(p), ob['res'], F) if 'res' in ob else density(ob, p), regions, limit, quick)
    for ob in everything:
        if 'twin' in ob:
            source = bpy.data.objects[ob['twin']].data
            a = np.empty(len(source.loops) * 2, F)
            source.uv_layers['UVMap'].uv.foreach_get('vector', a)
            layer = ob.data.uv_layers.get('UVMap') or ob.data.uv_layers.new(name='UVMap')
            layer.uv.foreach_set('vector', a)
        elif ob['shared']:
            swatches[ob.material_slots[0].material.name].apply(ob)
    tick('dépliage')
    spots = {}
    for piece, obs in pieces.items():
        group, at = rest.get(piece, (9 + len(spots), (0, 0, 0)))
        for ob in obs:
            spots[ob.name] = (at[0] + group * 4.0, at[1], at[2])
    small = size // 2
    occ = _ao(everything + sheets, spots, small, samples, ao_distance)
    tick('ombres')
    tid, bary, data = T._raster(solo, size)
    iy, ix = np.nonzero(tid >= 0)
    tri, w = tid[iy, ix], bary[iy, ix]
    W = np.clip(np.stack([1 - w[:, 0] - w[:, 1], w[:, 0], w[:, 1]], 1), 0, 1)
    W /= W.sum(1, keepdims=True)
    n = len(tri)
    P, N, Nf = (np.zeros((n, 3), F) for _ in range(3))
    G, C1, C2, Hv = (np.zeros(n, F) for _ in range(4))
    S = np.zeros((n, 2), F)
    inner, alone = np.zeros(n, F), np.zeros(n, bool)
    Nb = np.zeros((n, 3), F)                                       # le vrai sens de la surface, entre les sommets
    mat, kind = np.full(n, -1, np.int32), np.zeros(n, np.int8)
    names = sorted({s.material.name for ob in solo for s in ob.material_slots})
    share, owner = {}, np.zeros(n, np.int32)
    for index, base, count, tl, tv in data:
        ob = solo[index]
        m = np.nonzero((tri >= base) & (tri < base + count))[0]
        share[ob.name] = len(m) / n
        if len(m) == 0:
            continue
        owner[m] = index
        P[m], N[m], Nf[m], G[m], S[m] = T._corner_data(ob, tl, tv, tri[m] - base, W[m])
        Nb[m] = N[m]
        kind[m] = ob.get('variante', 0)
        if 'dedans' in ob:                                        # l'intérieur d'un ourlet est dans l'ombre
            lim, sign = ob['dedans']
            inner[m] = L.step(0.0, 0.004, (S[m, 0] - F(lim)) * F(sign))
        if 'seul' in ob.data.attributes:
            own, of = np.empty(len(ob.data.polygons), bool), np.empty(count, np.int32)
            ob.data.attributes['seul'].data.foreach_get('value', own)
            ob.data.loop_triangles.foreach_get('polygon_index', of)
            alone[m] = own[of[tri[m] - base]]
        slots = np.empty(count, np.int32)
        ob.data.loop_triangles.foreach_get('material_index', slots)
        mat[m] = np.array([names.index(s.material.name) for s in ob.material_slots], np.int32)[slots[tri[m] - base]]
        field = fields.get(ob.name)
        if field is not None:
            R, at, k = L.PLACES.get(ob.name, (np.eye(3), np.zeros(3), 1.0))
            Q = ((P[m] - at.astype(F)) @ R.astype(F)) / F(k)
            e = max(1.5 * min(float(np.diff(a).min()) for a in field.ax), 0.0016)
            Hv[m] = np.clip(-field.value(Q) * F(k), -0.006, 0.006)
            C1[m] = field.curvature(Q, e) / F(k)
            C2[m] = field.curvature(Q, e * 3.5) / F(k)
            fine = (field.normal(Q, e) @ R.T.astype(F)).astype(F)
            Nb[m] = np.where(((fine * N[m]).sum(1) > 0.3)[:, None], fine, N[m])
    U = np.where(np.isin(mat, [k for k, name in enumerate(names) if name in swatches]), 0.0, N[:, 1]).astype(F)
    index = np.full((size, size), -1, np.int32)
    index[iy, ix] = np.arange(n, dtype=np.int32)
    right = np.where(ix + 1 < size, index[iy, np.minimum(ix + 1, size - 1)], -1)
    gap = np.where(right >= 0, np.linalg.norm(P[np.maximum(right, 0)] - P, axis=1), 0)
    med = float(np.median(gap[(right >= 0) & (gap > 0)]))
    near = T._neighbours(index, P, max(med * 8, 0.006))
    pitch = T._pitch(P, near)
    skin = np.array([name.startswith('derme') for name in names] + [False])[mat]
    # chaque pièce a son propre repère : on les écarte, sinon le poignet prend l'ombre du haut du bras
    apart = P + np.array([spots.get(ob.name, (0, 0, 0)) for ob in solo], F)[owner]
    O = _seamless(_read_ao(occ, index, apart, N, iy, ix, med, alone, skin), index, apart, N, iy, ix, med)
    for name, least in (lift or {}).items():
        on = mat == names.index(name)
        O[on] = np.maximum(O[on], least(P[on]) if callable(least) else least)
    tick('points')
    color, H, bend = np.zeros((n, 3), F), np.zeros(n, F), np.empty((n, 3), F)
    for k, name in enumerate(names):
        m = np.nonzero(mat == k)[0]
        if len(m) == 0:
            continue
        tx = T.Texels(P=P[m], N=N[m], F=Nf[m], G=G[m], S=S[m, 0], V=S[m, 1], C1=C1[m], C2=C2[m], O=O[m], R=pitch[m], U=U[m], K=kind[m])
        t0 = time.time()
        color[m], H[m] = recipes[name](tx)
        if time.time() - t0 > 6:
            print('     recette lente : %s %.0f s (%d points)' % (name, time.time() - t0, len(m)))
        bend[m] = shadows.get(name, FLESH if name.startswith('derme') else COOL)
    glow = np.isin(mat, [k for k, name in enumerate(names) if name.startswith('lueur')])
    eyes = np.isin(mat, [k for k, name in enumerate(names) if name.startswith('oeil')])
    inner = np.where(np.isin(mat, [k for k, name in enumerate(names) if name.startswith('fond')]), 0.9, inner)
    tick('recettes')
    true = Nb - _inward(T._slope(H, P, near), near)
    true /= np.linalg.norm(true, axis=1, keepdims=True) + 1e-9
    sky = lambda v: 0.62 + 0.30 * v[:, 1] - 0.10 * v[:, 2]
    lit = np.clip(sky(true) / np.maximum(sky(N), 0.18), 0.50, 1.55)
    lit = 1 + (lit - 1) * relief
    pit = np.clip((H - T._blur(H, near, 6)) / 0.0009, -1, 1)
    hollow = np.clip(C1 / 520.0, -1, 1)
    broad = np.clip(C2 / 100.0, -1, 1)
    shade = lit * (1 + np.where(pit < 0, 0.26, 0.15) * pit)
    shade *= 1 + np.where(hollow < 0, 0.25, 0.13) * hollow
    shade *= 1 + np.where(broad < 0, 0.20, 0.09) * broad
    shade *= 1 + 0.05 * U
    f = 1 - ao * (1 - np.clip(O, 0, 1) ** 1.15)
    dark = np.maximum(f * shade, 0.13 + 0.27 * inner) * (1 - 0.40 * inner)
    dark = np.where(eyes, 0.42 + 0.58 * f, dark)
    if probe is not None:                                         # pour chercher d'où vient une tache
        probe.update(P=P, N=N, Nb=Nb, owner=owner, noms=np.array([ob.name for ob in solo]), iy=iy, ix=ix, index=index, O=O, lit=lit, pit=pit, hollow=hollow, broad=broad, dark=dark, base=color.mean(1), H=H, Hv=Hv)
    color = np.where(glow[:, None], color, color * dark[:, None] ** bend)
    if tones:
        tones(color, P, owner, [ob.name for ob in solo])
    img = np.zeros((size, size, 3), F)
    img[iy, ix] = color
    img = T._fill(img, tid >= 0).astype(F)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(path + '.png')
    joined = []
    for piece, obs in pieces.items():
        for ob in obs:
            me = ob.data
            if ob.get('miroir'):                                  # l'endroit d'abord : les normales en découlent
                me.flip_normals()
                me.update()
            if 'wn' not in me.attributes:
                nor = np.empty(len(me.loops) * 3, F)
                me.corner_normals.foreach_get('vector', nor)
                nor = nor.reshape(-1, 3)
                nor = np.stack([nor[:, 0], nor[:, 2], -nor[:, 1]], 1)
                me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', nor.ravel())
            for layer in [l.name for l in me.uv_layers if l.name != 'UVMap']:
                me.uv_layers.remove(me.uv_layers[layer])
            if me.validate(clean_customdata=False):
                print('   maille réparée :', ob.name)
        ob = forme.join(list(obs), piece)
        other = bpy.data.objects.get(piece)                        # un vêtement peut porter le nom d'une pièce
        if other is not None and other != ob:
            other.name = piece + '_objet'
        ob.name = ob.data.name = piece
        assert ob.name == piece, 'pièce mal nommée : %s' % ob.name
        me = ob.data
        nor = np.empty(len(me.loops) * 3, F)
        me.attributes['wn'].data.foreach_get('vector', nor)
        nor = nor.reshape(-1, 3)
        nor = np.stack([nor[:, 0], -nor[:, 2], nor[:, 1]], 1)
        flat = np.empty(len(me.polygons) * 3, F)
        me.polygons.foreach_get('normal', flat)
        sizes = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_total', sizes)
        agree = float(np.mean((np.repeat(flat.reshape(-1, 3), sizes, 0) * nor).sum(1) > 0))
        if agree < 0.97:                                          # une pièce éclairée à l'envers
            print('NORMALES à l\'envers : %s (%.0f %% dans le bon sens)' % (piece, 100 * agree), flush=True)
        me.shade_smooth()
        me.normals_split_custom_set(nor.tolist())
        me.uv_layers.active = me.uv_layers['UVMap']
        for name in ('wn', 'grad', 'seul'):
            if name in me.attributes:
                me.attributes.remove(me.attributes[name])
        joined.append(ob)
    forme.export(joined, path + '.glb')
    counts = {ob.name: kit.triangles([ob]) for ob in joined}
    print('PLACE', ', '.join('%s %.1f%%' % (k, 100 * v) for k, v in sorted(share.items(), key=lambda q: -q[1])[:18]))
    print('TRIANGLES', counts, 'total', sum(counts.values()), '| remplissage %.2f' % (n / (size * size)), '| pas %.2f mm (visage %.2f)' % (med * 1000, float(np.percentile(pitch, 10)) * 1000), flush=True)
    tick('sortie')
    return counts
