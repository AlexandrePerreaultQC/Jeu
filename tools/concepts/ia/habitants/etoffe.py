"""Vêtements : de vraies étoffes simulées sur le corps par Blender, puis allégées pour le jeu.

Une étoffe est une grille (rangées de haut en bas, colonnes en travers) dont on connaît la forme
au repos (la coupe du tissu) et la forme tombée (la simulation). Elle répond aux mêmes questions
qu'un volume sculpté (opus_lib.Field) : hauteur, normale, courbure ; la peinture y relit donc les
plis que la maille allégée n'a plus. S et V sont les mètres de tissu, le long et en travers :
trames, coutures, tartans et broderies suivent les plis."""
import hashlib
import math
import os

import bmesh
import bpy
import numpy as np
from scipy.spatial import cKDTree

import forme
import kit
import opus_lib as L

F = np.float32
CACHE = os.environ.get('CACHE_ETOFFES', '/tmp/cache_etoffes')
STEP = 0.0085            # pas de la grille simulée (m)

# Étoffes : masse, raideurs. Lin : petits plis nerveux ; laine : grands plis ronds ; cuir : se casse peu.
FABRICS = {
    'lin': dict(mass=0.18, tension=15, shear=4, bending=0.08, air=1.0),
    'laine': dict(mass=0.32, tension=18, shear=6, bending=0.45, air=1.0),
    'drap': dict(mass=0.45, tension=25, shear=10, bending=1.6, air=1.0),
    'velours': dict(mass=0.42, tension=15, shear=4, bending=0.55, air=1.0),
    'soie': dict(mass=0.15, tension=8, shear=1.5, bending=0.03, air=1.0),
    'cuir': dict(mass=0.55, tension=60, shear=30, bending=9.0, air=1.0),
    'toile': dict(mass=0.30, tension=30, shear=14, bending=2.6, air=1.0),
}


def _object(name, v, faces):
    me = bpy.data.meshes.new(name)
    v = np.asarray(v, F).reshape(-1, 3)
    faces = np.asarray(faces, np.int32)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, faces.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid_faces(n, m, closed):
    i, k = np.meshgrid(np.arange(n - 1), np.arange(m if closed else m - 1), indexing='ij')
    i, k = i.ravel(), k.ravel()
    l = (k + 1) % m
    return np.stack([i * m + k, i * m + l, (i + 1) * m + l, (i + 1) * m + k], 1)


def collider(thing, tris=5200):
    """(sommets, faces) d'un volume, d'une étoffe ou déjà un couple."""
    if isinstance(thing, tuple):
        return thing
    if isinstance(thing, Etoffe):
        n, m = thing.P.shape[:2]
        return thing.P.reshape(-1, 3), grid_faces(n, m, thing.closed)
    v, q = thing.mesh()
    v, q = L.largest(v, q)
    ob = L.raw_object('mannequin', v, q, 'x')
    ratio = tris / (2.0 * len(q))
    if ratio < 1:
        forme.only(ob)
        mod = ob.modifiers.new('m', 'DECIMATE')
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier='m')
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    v = L.points(ob).copy()
    f = np.empty(len(ob.data.polygons) * 3, np.int32)
    ob.data.polygons.foreach_get('vertices', f)
    bpy.data.objects.remove(ob)
    return v, f.reshape(-1, 3)


def simulate(P0, rest=None, pins=None, goal=None, colliders=(), closed=True, frames=45, fabric='laine', gravity=1.0,
             gap=0.003, quality=5, selfcol=False, friction=12.0, noise=0.0015, seed=1, move=0.45, **more):
    """Fait tomber la grille P0 (n, m, 3). rest : forme de coupe (longueurs au repos) ; pins (n, m) :
    1 là où l'étoffe est tenue ; goal : où ses points tenus vont pendant la première part (move)
    de la simulation ; colliders : volumes, étoffes ou (sommets, faces). Le résultat est gardé."""
    P0 = np.asarray(P0, F)
    n, m = P0.shape[:2]
    spec = dict(FABRICS[fabric])
    spec.update(more)
    solids = [collider(c) for c in colliders]
    key = hashlib.sha1()
    for a in [P0, rest, pins, goal] + [x for s in solids for x in s]:
        key.update(b'-' if a is None else np.ascontiguousarray(np.round(np.asarray(a, F), 4)).tobytes())
    key.update(repr((sorted(spec.items()), closed, frames, gravity, gap, quality, selfcol, friction, noise, seed, move, 3)).encode())
    path = os.path.join(CACHE, key.hexdigest() + '.npy')
    if os.path.exists(path):
        return np.load(path)
    scene = bpy.context.scene
    keep = scene.gravity[2]
    scene.gravity = (0, 0, -9.81 * gravity)
    g = np.random.default_rng(seed)
    start = P0 + (g.normal(0, noise, P0.shape).astype(F) * (1 - (np.asarray(pins, F)[..., None] if pins is not None else 0)) if noise else 0)
    ob = _object('etoffe', start, grid_faces(n, m, closed))
    made = [ob]
    to_b = lambda p: np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1).reshape(-1)
    if rest is not None or goal is not None:
        ob.shape_key_add(name='Basis')
        if rest is not None:
            sk = ob.shape_key_add(name='coupe')
            sk.data.foreach_set('co', to_b(np.asarray(rest, F)))
            sk.value = 0.0
        if goal is not None:
            sk = ob.shape_key_add(name='but')
            sk.data.foreach_set('co', to_b(np.asarray(goal, F)))
            sk.value = 0.0
            sk.keyframe_insert('value', frame=2)
            sk.value = 1.0
            sk.keyframe_insert('value', frame=2 + int(frames * move))
    if pins is not None:
        grp = ob.vertex_groups.new(name='tenu')
        w = np.round(np.asarray(pins, float).ravel(), 2)
        for value in np.unique(w[w > 0]):
            grp.add(np.nonzero(w == value)[0].tolist(), float(value), 'REPLACE')
    for k, (v, f) in enumerate(solids):
        c = _object('obstacle_%d' % k, v, f)
        made.append(c)
        c.modifiers.new('c', 'COLLISION')
        c.collision.thickness_outer = 0.002
        c.collision.thickness_inner = 0.02
        c.collision.cloth_friction = friction
        c.collision.damping = 0.6
    mod = ob.modifiers.new('drap', 'CLOTH')
    s = mod.settings
    s.quality = quality
    s.mass = spec['mass']
    s.tension_stiffness = s.compression_stiffness = spec['tension']
    s.shear_stiffness = spec['shear']
    s.bending_stiffness = spec['bending']
    s.tension_damping = s.compression_damping = 6
    s.bending_damping = 0.6
    s.air_damping = spec['air']
    s.time_scale = 1.0
    if 'shrink' in spec:
        s.shrink_min = spec['shrink']
    if 'pressure' in spec:
        s.use_pressure = True
        s.uniform_pressure_force = spec['pressure']
    if pins is not None:
        s.vertex_group_mass = 'tenu'
        s.pin_stiffness = 1.0
    if rest is not None:
        s.rest_shape_key = ob.data.shape_keys.key_blocks['coupe']
    cs = mod.collision_settings
    cs.use_collision = bool(solids)
    cs.distance_min = gap
    cs.collision_quality = 3
    cs.use_self_collision = selfcol
    if selfcol:
        cs.self_distance_min = 0.003
        cs.self_friction = 4
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    scene.frame_start, scene.frame_end = 1, frames
    for fr in range(1, frames + 1):
        scene.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, F)
    me.vertices.foreach_get('co', co)
    ev.to_mesh_clear()
    co = co.reshape(n, m, 3)
    out = np.stack([co[..., 0], co[..., 2], -co[..., 1]], -1)
    for o in made:
        bpy.data.objects.remove(o)
    scene.frame_set(1)
    scene.gravity[2] = keep
    if not np.isfinite(out).all():
        raise ValueError('simulation instable')
    os.makedirs(CACHE, exist_ok=True)
    tmp = path + '.%d.tmp.npy' % os.getpid()
    np.save(tmp, out)
    os.replace(tmp, path)
    return out


def relax(P, times=1, closed=True, keep=0.5, edges=True):
    """Adoucit une grille (plis trop nerveux pour la maille du jeu)."""
    P = np.asarray(P, np.float64).copy()
    for _ in range(times):
        q = np.pad(P, ((1, 1), (0, 0), (0, 0)), 'edge')
        up = (q[:-2] + q[2:]) / 2
        if closed:
            side = (np.roll(P, 1, 1) + np.roll(P, -1, 1)) / 2
        else:
            r = np.pad(P, ((0, 0), (1, 1), (0, 0)), 'edge')
            side = (r[:, :-2] + r[:, 2:]) / 2
        new = P * keep + (up + side) / 2 * (1 - keep)
        if edges:
            new[0], new[-1] = P[0], P[-1]
            if not closed:
                new[:, 0], new[:, -1] = P[:, 0], P[:, -1]
        P = new
    return P


def lengths(rest, closed=True):
    """Coordonnées de tissu : S (n, m) le long des colonnes, V (m,) en travers, d'après la coupe."""
    rest = np.asarray(rest, float)
    S = np.concatenate([np.zeros((1, rest.shape[1])), np.cumsum(np.linalg.norm(np.diff(rest, axis=0), axis=2), 0)])
    ring = np.concatenate([rest, rest[:, :1]], 1) if closed else rest
    w = np.linalg.norm(np.diff(ring, axis=1), axis=2)
    V = np.concatenate([[0], np.cumsum(w.max(0) * 0.5 + w.mean(0) * 0.5)])
    return S, (V[:-1] if closed else V), float(V[-1])


class Etoffe:
    """Une étoffe tombée : P (n, m, 3), S (n, m), V (m,), wide (tour complet si fermée)."""

    ax = [np.array([0.0, 0.004])] * 3   # pas de mesure de la courbure (opus_peinture.finish)

    def __init__(self, P, S, V, wide, closed=True, flip=False):
        self.P = np.asarray(P, np.float64)
        self.S = np.asarray(S, float)
        self.V, self.wide, self.closed = np.asarray(V, float), wide, closed
        n, m = self.P.shape[:2]
        dv = self._across(1, True)
        du = np.gradient(self.P, axis=0)
        self.N = L.unit(np.cross(dv, du)) * (-1 if flip else 1)
        self.flip = flip
        self.Tu, self.Tv = du, dv
        self.C1, self.C2 = self._bend(1), self._bend(3)
        self.tree = cKDTree(self.P.reshape(-1, 3))
        self.pitch = float(np.median(np.linalg.norm(du, axis=2)))

    def _across(self, j, slope=False):
        P = self.P
        if self.closed:
            a, b = np.roll(P, j, 1), np.roll(P, -j, 1)
        else:
            q = np.pad(P, ((0, 0), (j, j), (0, 0)), 'edge')
            a, b = q[:, :-2 * j], q[:, 2 * j:]
        return (b - a) / 2 if slope else (a, b)

    def _bend(self, j):
        q = np.pad(self.P, ((j, j), (0, 0), (0, 0)), 'edge')
        out = 0.0
        for a, b in ((q[:-2 * j], q[2 * j:]), self._across(j)):
            d2 = ((a - b) ** 2).sum(2) / 4 + 1e-8
            out = out - 2 * (((a + b) / 2 - self.P) * self.N).sum(2) / np.maximum(d2, 9e-6)
        return np.clip(out, -900, 900)

    # mêmes questions qu'un volume

    def _near(self, Q, k=6):
        d, i = self.tree.query(np.asarray(Q, np.float64).reshape(-1, 3), k=k, workers=4)
        w = np.exp(-(d / (0.62 * self.pitch)) ** 2) + 1e-9 / (d + 1e-6)
        return i, w / w.sum(1, keepdims=True)

    def _mean(self, Q, values):
        i, w = self._near(Q)
        flat = values.reshape(-1, *values.shape[2:])
        return np.einsum('nk,nk...->n...', w, flat[i])

    def value(self, Q):
        Q = np.asarray(Q, np.float64).reshape(-1, 3)
        i, w = self._near(Q)
        P, N = self.P.reshape(-1, 3)[i], self.N.reshape(-1, 3)[i]
        return (((Q[:, None] - P) * N).sum(2) * w).sum(1).astype(F)

    def normal(self, Q, e=0.0):
        return L.unit(self._mean(Q, self.N)).astype(F)

    def curvature(self, Q, e=0.006):
        return (self._mean(Q, self.C1 if e < 0.012 else self.C2) * (1.6 if e < 0.012 else 1.3)).astype(F)

    def coords(self, Q):
        """(S, V) de points proches de l'étoffe."""
        Q = np.asarray(Q, np.float64).reshape(-1, 3)
        i, w = self._near(Q, 4)
        n, m = self.P.shape[:2]
        row, col = i // m, i % m
        dS = np.gradient(self.S, axis=0).reshape(-1)[i]
        step_v = (self.wide / m) if self.closed else np.gradient(self.V)[col]
        d = Q[:, None] - self.P.reshape(-1, 3)[i]
        Tu, Tv = self.Tu.reshape(-1, 3)[i], self.Tv.reshape(-1, 3)[i]
        a, b, c = (Tu * Tu).sum(2) + 1e-12, (Tu * Tv).sum(2), (Tv * Tv).sum(2) + 1e-12
        x, y = (d * Tu).sum(2), (d * Tv).sum(2)
        det = a * c - b * b + 1e-14
        u, v = (x * c - y * b) / det, (y * a - x * b) / det
        s = self.S.reshape(-1)[i] + np.clip(u, -1, 1) * dS
        t = self.V[col] + np.clip(v, -1, 1) * step_v
        if self.closed:
            t = t[:, :1] + (t - t[:, :1] + self.wide / 2) % self.wide - self.wide / 2
        return (s * w).sum(1), (t * w).sum(1)

    # pièces du jeu

    def object(self, name, mat, tris, rows=None, cols=None, top=None, bottom=None, hem=0.0, back=0.0, lining=None, weight=None, extra=None):
        """Maille allégée d'une partie de l'étoffe. rows, cols : tranches (début, fin compris) ;
        top, bottom : (centre, part) d'une calotte qui referme le tube vers une articulation ;
        hem : retour d'ourlet vers l'intérieur (m) ; back : épaisseur d'une nappe vue des deux
        côtés, dont l'envers prend la matière lining. Rend une liste d'objets."""
        n, m = self.P.shape[:2]
        r0, r1 = (0, n - 1) if rows is None else (max(rows[0], 0), min(rows[1], n - 1))
        c0, c1 = (0, m - 1) if cols is None else cols
        closed = self.closed and cols is None
        P = self.P[r0:r1 + 1, c0:c1 + 1]
        S = self.S[r0:r1 + 1, c0:c1 + 1]
        add_top, add_low = [], []
        for spec, ring, sr, out, sign in ((top, P[0], S[0], add_top, -1), (bottom, P[-1], S[-1], add_low, 1)):
            if spec is None:
                continue
            c, part = np.asarray(spec[0], float), spec[1]
            axis = L.unit(P[0].mean(0) - P[-1].mean(0)) * -sign
            rad = ring - c
            along = (rad @ axis)[:, None] * axis
            flat = rad - along
            size = np.linalg.norm(flat, axis=1, keepdims=True)
            for t in np.linspace(0, part * math.pi / 2, 7)[1:]:
                out.append((c + along * math.cos(t) + flat * math.cos(t) + axis * size * math.sin(t), sr + sign * size[:, 0] * t))
        body = [q for q, _ in add_top[::-1]] + list(P) + [q for q, _ in add_low]
        coords = [q for _, q in add_top[::-1]] + list(S) + [q for _, q in add_low]
        if hem and bottom is None:                          # ourlet replié : le bas a une épaisseur
            nor = self.N[r1, c0:c1 + 1]
            up = L.unit(P[-4] - P[-1])
            body += [P[-1] - nor * 0.004, P[-1] - nor * 0.0055 + up * hem]
            coords += [S[-1] + 0.004, S[-1] + 0.004 + hem]
        G, SS = np.array(body), np.array(coords)
        rows_, cols_ = G.shape[:2]
        faces = grid_faces(rows_, cols_, closed)
        if not self.flip:
            faces = faces[:, ::-1]
        me_v = G.reshape(-1, 3)
        ob = _object(name, me_v, faces)
        ob.data.materials.append(kit.material(mat))
        ref_tree = cKDTree(me_v)
        ratio = tris / (2.0 * len(faces))
        if ratio < 1:
            forme.only(ob)
            mod = ob.modifiers.new('m', 'DECIMATE')
            mod.ratio = ratio
            if weight is not None:
                grp = ob.vertex_groups.new(name='poids')
                w = np.round(np.clip(weight(me_v), 0.02, 1.0), 2)
                for value in np.unique(w):
                    grp.add(np.nonzero(w == value)[0].tolist(), float(value), 'REPLACE')
                mod.vertex_group, mod.vertex_group_factor = 'poids', 0.003
            bpy.ops.object.modifier_apply(modifier='m')
            ob.vertex_groups.clear()
        # coordonnées de tissu : sur la grille allongée des calottes et de l'ourlet
        V = np.append(self.V, self.wide)[c0:c1 + 1] if not closed else self.V
        _param(ob, G, SS, V, self.wide if closed else None, ref_tree)
        L.own_normals(ob, _Grid(G, self.flip, closed))
        L.FIELDS[ob.name] = self
        out = [ob]
        if back:
            out.append(_lining(ob, lining or mat, back, self))
        return out


class _Grid:
    """Normales d'une grille complétée (calottes, ourlet)."""

    def __init__(self, G, flip, closed):
        du = np.gradient(G, axis=0)
        dv = (np.roll(G, -1, 1) - np.roll(G, 1, 1)) if closed else np.gradient(G, axis=1)
        self.N = (L.unit(np.cross(dv, du)) * (-1 if flip else 1)).reshape(-1, 3)
        self.tree = cKDTree(G.reshape(-1, 3))

    def normal(self, Q, e=0.0):
        d, i = self.tree.query(np.asarray(Q, float), k=5)
        w = 1 / (d + 0.002)
        return L.unit(np.einsum('nk,nkd->nd', w, self.N[i])).astype(F)


def _param(ob, G, SS, V, wide, tree):
    """Range S et V de chaque coin dans le dépliage « param » (couture du tube refermée)."""
    v = L.points(ob).astype(float)
    n, m = G.shape[:2]
    d, i = tree.query(v, k=4)
    row, col = i // m, i % m
    w = 1 / (d ** 2 + 1e-9)
    w /= w.sum(1, keepdims=True)
    s = (SS.reshape(-1)[i] * w).sum(1)
    t = V[col]
    if wide is not None:
        t = t[:, :1] + (t - t[:, :1] + wide / 2) % wide - wide / 2
    t = (t * w).sum(1)
    me = ob.data
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', vi)
    uv = np.stack([s[vi], t[vi]], 1)
    if wide is not None:
        start = np.empty(len(me.polygons), np.int32)
        total = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('loop_start', start)
        me.polygons.foreach_get('loop_total', total)
        owner = np.repeat(np.arange(len(start)), total)
        ref = uv[start, 1][owner]
        # chaque face reste d'un seul côté de la couture
        uv[:, 1] = ref + (uv[:, 1] - ref + wide / 2) % wide - wide / 2
        low = np.full(len(start), 1e9)
        np.minimum.at(low, owner, uv[:, 1])
        uv[:, 1] -= np.floor((low + 1e-6) / wide)[owner] * wide
    layer = me.uv_layers.new(name='param')
    layer.uv.foreach_set('vector', uv.astype(F).ravel())


def _lining(ob, mat, thick, cloth):
    """L'envers d'une nappe : la même maille, retournée et décalée, avec sa tranche."""
    me = ob.data
    v = L.points(ob).astype(float)
    nor = cloth.normal(v).astype(float)
    bm = bmesh.new()
    bm.from_mesh(me)
    layer = bm.loops.layers.uv['param']
    bm.verts.ensure_lookup_table()
    verts = [None] * (2 * len(v))
    low = v - nor * thick
    faces, uvs = [], []
    for f in bm.faces:
        idx = [l.vert.index for l in f.loops][::-1]
        faces.append(tuple(idx))
        uvs += [tuple(l[layer].uv) for l in list(f.loops)[::-1]]
    rim, rim_uv = [], []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            f = e.link_faces[0]
            for l in f.loops:
                if l.edge == e:
                    a, b = l.vert.index, l.link_loop_next.vert.index
                    ua, ub = tuple(l[layer].uv), tuple(l.link_loop_next[layer].uv)
                    rim.append((b, a, a + len(v), b + len(v)))
                    rim_uv += [ub, ua, (ua[0] + 0.004, ua[1] + 0.004), (ub[0] + 0.004, ub[1] + 0.004)]
    bm.free()
    bag = L.Kitbag()
    n = len(v)
    allv = np.concatenate([v, low])
    faces = [tuple(i + n for i in f) for f in faces] + rim
    bag.add(mat, allv, faces, uvs + rim_uv)
    new = bag.objects(ob.name + '_envers', 60, fix=False)[0]
    used = bmesh.new()
    used.from_mesh(new.data)
    bmesh.ops.delete(used, geom=[q for q in used.verts if not q.link_faces], context='VERTS')
    used.to_mesh(new.data)
    used.free()
    L.FIELDS[new.name] = _Reverse(cloth, thick)
    return new


class _Reverse:
    """L'envers d'une étoffe, lu par la peinture."""

    ax = Etoffe.ax

    def __init__(self, cloth, thick):
        self.cloth, self.thick = cloth, thick

    def value(self, Q):
        return np.zeros(len(Q), F)

    def normal(self, Q, e=0.0):
        return -self.cloth.normal(Q)

    def curvature(self, Q, e=0.006):
        return -self.cloth.curvature(Q, e)


# --- Coupes ---------------------------------------------------------------------

def around_torso(table, ys, m=136, lift=0.008, ease=0.10, stretch=1.03, flare=None, belt=None, tight=None):
    """Tube autour du buste (table de anatomie.torso_table). ys : hauteurs des rangées, de haut en
    bas ; ease : tissu en trop, en part du tour ; flare(y) : évasement (m) sous la taille ;
    belt : (y, demi-hauteur) serré à la taille ; tight(y) : aisance selon la hauteur.
    Rend (départ, coupe, épingles)."""
    tys, ang, tab = table
    a = np.arange(m) / m * math.tau
    fold = np.where(a <= math.pi, a, math.tau - a)
    P, R, W = [], [], []
    ys = np.asarray(ys, float)
    # la coupe s'allonge un peu : l'étoffe blouse au-dessus de la ceinture
    drop = np.concatenate([[0], np.cumsum(-np.diff(ys) * stretch)])
    for i, y in enumerate(ys):
        row = np.array([np.interp(y, tys, tab[:, j]) for j in range(tab.shape[1])])
        r = np.interp(fold, ang, row) + lift
        e = ease if tight is None else tight(y)
        fl = flare(y) if flare else 0.0
        way = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1)
        cinch = 0.0
        if belt is not None:
            cinch = float(np.clip(1 - (abs(y - belt[0]) - belt[1]) / 0.05, 0, 1))
        wide = r * (1 + e * (1 - cinch) * 0.6) + fl
        P.append(way * wide[:, None] + np.array([0, y, 0]))
        cut = r * (1 + e) + fl * 1.10
        R.append(way * cut[:, None] + np.array([0, ys[0] - drop[i], 0]))
        W.append(np.full(m, 1.0 if belt is not None and abs(y - belt[0]) <= belt[1] else 0.0))
    return np.array(P), np.array(R), np.array(W)


def around_limb(points, radii, m=56, step=STEP, ease=0.12, stretch=1.10):
    """Tube autour d'un membre : axe (points) et rayons du vêtement ; coupe plus longue et plus
    large que le membre, pour qu'elle se plisse. Rend (départ, coupe)."""
    axis = L.spline(points, 60)
    s = L.arc_length(axis)
    n = max(int(round(s[-1] / step)), 8) + 1
    t = np.linspace(0, s[-1], n)
    C = np.stack([np.interp(t, s, axis[:, k]) for k in range(3)], 1)
    r = np.interp(t / s[-1], np.linspace(0, 1, len(radii)), radii)
    T, N, B = L.frames(C, np.array([0.0, 0.0, -1.0]))
    a = np.arange(m) / m * math.tau
    # angle 0 : devant (-z) ; croît vers +x, comme le buste
    ring = np.cos(a)[None, :, None] * N[:, None] - np.sin(a)[None, :, None] * B[:, None]
    P = C[:, None] + ring * r[:, None, None]
    down = t * stretch
    straight = np.stack([0 * t, -down, 0 * t], 1)
    flat = np.cos(a)[:, None] * np.array([0, 0, -1.0]) + np.sin(a)[:, None] * np.array([1.0, 0, 0])
    R = straight[:, None] + flat[None] * (r * (1 + ease))[:, None, None]
    return P, R


def torso_garment(build_table, body, top, hem, belt=None, m=136, lift=0.008, ease=0.10, stretch=1.03, flare=None, fabric='laine',
                  frames=45, hold=0.012, tight=None, seed=1, extra=(), step=STEP, **more):
    """Tunique, robe ou gilet fermé : tube du col (top) à l'ourlet (hem), serré à belt.
    Rend l'Etoffe ; .row(y) donne la rangée la plus proche d'une hauteur au départ."""
    # rangées serrées sur les épaules, où l'étoffe est presque couchée
    fine = np.arange(top, max(hem, 1.36), -step * 0.55) if top > 1.40 else np.array([top])
    rest_ = np.arange(fine[-1] - step, hem - 1e-6, -step)
    ys = np.concatenate([fine, rest_]) if len(rest_) else fine
    P0, R, W = around_torso(build_table, ys, m, lift, ease, stretch, flare, belt, tight)
    W[ys > top - hold] = 1.0
    P = simulate(P0, R, W, None, [body, *extra], True, frames, fabric, seed=seed, **more)
    S, V, wide = lengths(R)
    out = Etoffe(P, S, V, wide)
    out.ys = ys
    out.row = lambda y: int(np.argmin(np.abs(ys - y)))
    return out


def limb_garment(points, radii, body, m=56, ease=0.12, stretch=1.10, hold=(2, 2), fabric='laine', frames=45, seed=1, slide=0.5, extra=(), **more):
    """Manche ou jambe de pantalon : tube tenu en haut et au poignet (ou à la cheville)."""
    P0, R = around_limb(points, radii, m, ease=ease, stretch=stretch)
    n = len(P0)
    W = np.zeros(P0.shape[:2])
    W[:hold[0]] = 1.0
    if hold[1]:
        W[-hold[1]:] = 1.0
    P = simulate(P0, R, W, None, [body, *extra], True, frames, fabric, gravity=slide, seed=seed, **more)
    S, V, wide = lengths(R)
    out = Etoffe(P, S, V, wide)
    out.axis = P0.mean(1)
    out.row = lambda y: int(np.argmin(np.abs(out.axis[:, 1] - y)))
    return out
