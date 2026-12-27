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

import forme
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


def finish(pieces, path, recipes, swatches=None, size=2048, samples=16, ao=0.66, ao_distance=0.13, density=None, regions=None,
           relief=0.85, shadows=None, rest=None, limit=62, angle=55):
    """pieces : {pièce: [objets]} ; path : sans extension (écrit .png et .glb) ; rest : {pièce:
    (groupe, décalage)} place de repos, pour les ombres ; le reste comme opus_peinture.finish."""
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
    sheets, x0 = [], 60.0
    for mat in sorted(used):
        s = swatches[mat]
        recipes[mat] = s.recipe
        for k in range(s.variants):
            sheets.append(s.sheet(mat, k, x0))
            sheets[-1]['res'] = float(s.res)
            x0 += 1.7 + max(s.long + s.over, s.wide)
    solo = [ob for ob in everything if not ob['shared']] + sheets
    fields = {ob.name: L.FIELDS.get(ob.name) for ob in everything}
    T.unwrap(solo, lambda ob, p: np.full(len(p), ob['res'], F) if 'res' in ob else density(ob, p), regions, limit)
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
        kind[m] = ob.get('variante', 0)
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
    U = np.where(np.isin(mat, [k for k, name in enumerate(names) if name in swatches]), 0.0, N[:, 1]).astype(F)
    index = np.full((size, size), -1, np.int32)
    index[iy, ix] = np.arange(n, dtype=np.int32)
    right = np.where(ix + 1 < size, index[iy, np.minimum(ix + 1, size - 1)], -1)
    gap = np.where(right >= 0, np.linalg.norm(P[np.maximum(right, 0)] - P, axis=1), 0)
    med = float(np.median(gap[(right >= 0) & (gap > 0)]))
    near = T._neighbours(index, P, max(med * 8, 0.006))
    pitch = T._pitch(P, near)
    # occlusion cuite à demi-taille : lue en douceur, puis lissée sans passer d'un îlot à l'autre
    fy, fx = np.clip((iy + 0.5) / 2 - 0.5, 0, small - 1.001), np.clip((ix + 0.5) / 2 - 0.5, 0, small - 1.001)
    y0, x0_ = fy.astype(int), fx.astype(int)
    ay, ax_ = (fy - y0).astype(F), (fx - x0_).astype(F)
    O = (occ[y0, x0_] * (1 - ay) * (1 - ax_) + occ[y0, x0_ + 1] * (1 - ay) * ax_ + occ[y0 + 1, x0_] * ay * (1 - ax_) + occ[y0 + 1, x0_ + 1] * ay * ax_)
    O = T._blur(O, near, 2)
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
    tick('recettes')
    true = Nf - T._slope(Hv + H, P, near)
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
    dark = np.maximum(f * shade, 0.13)
    dark = np.where(eyes, 0.42 + 0.58 * f, dark)
    color = np.where(glow[:, None], color, color * dark[:, None] ** bend)
    img = np.zeros((size, size, 3), F)
    img[iy, ix] = color
    img = T._fill(img, tid >= 0).astype(F)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').save(path + '.png')
    joined = []
    for piece, obs in pieces.items():
        for ob in obs:
            me = ob.data
            if 'wn' not in me.attributes:
                nor = np.empty(len(me.loops) * 3, F)
                me.corner_normals.foreach_get('vector', nor)
                nor = nor.reshape(-1, 3)
                nor = np.stack([nor[:, 0], nor[:, 2], -nor[:, 1]], 1)
                me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', nor.ravel())
            for layer in [l.name for l in me.uv_layers if l.name != 'UVMap']:
                me.uv_layers.remove(me.uv_layers[layer])
            if ob.get('miroir'):
                me.flip_normals()
            if me.validate(clean_customdata=False):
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
    forme.export(joined, path + '.glb')
    counts = {ob.name: kit.triangles([ob]) for ob in joined}
    print('PLACE', ', '.join('%s %.1f%%' % (k, 100 * v) for k, v in sorted(share.items(), key=lambda q: -q[1])[:18]))
    print('TRIANGLES', counts, 'total', sum(counts.values()), '| remplissage %.2f' % (n / (size * size)), '| pas %.2f mm (visage %.2f)' % (med * 1000, float(np.percentile(pitch, 10)) * 1000), flush=True)
    tick('sortie')
    return counts
