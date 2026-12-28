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
from mathutils.bvhtree import BVHTree
from scipy import ndimage, sparse
from scipy.sparse import linalg as splinalg
from scipy.spatial import cKDTree

import forme
import kit
import maille
import opus_lib as L

F = np.float32
CACHE = os.environ.get('CACHE_ETOFFES', '/tmp/cache_etoffes')
STEP = 0.0085            # pas de la grille simulée (m)
ARMPIT_Y = 1.272         # hauteur de l'aisselle (m)
FITTED = (0.088, 0.125)  # autour du centre d'une emmanchure, l'étoffe suit le corps, puis se libère (m)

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


def _spread(w, rows, cols, closed):
    """Étend un masque (n, m) à ses voisins, en douceur."""
    w = ndimage.maximum_filter(w.astype(np.float64), (2 * rows + 1, 2 * cols + 1), mode=('nearest', 'wrap' if closed else 'nearest'))
    return ndimage.gaussian_filter(w, (rows * 0.6, cols * 0.6), mode=('nearest', 'wrap' if closed else 'nearest'))


def let_down(P, closed=True, rows=9, least=0.35):
    """Un ourlet qui s'est retroussé (ses derniers rangs remontent ou se tassent) retombe : ils prolongent
    alors l'étoffe qui les porte. least : descente d'un rang, en part de sa longueur, sous laquelle il est retroussé."""
    P = np.asarray(P, np.float64)
    n = len(P)
    if n < rows * 3:
        return P
    e = P[1:] - P[:-1]
    size = np.linalg.norm(e, axis=2)
    step = float(np.median(size[-rows * 2:-rows]))
    bad = ((-e[..., 1] / step)[-rows:] < least).any(0)
    if not bad.any():
        return P
    k = _spread(np.repeat(bad[None], 3, 0), 0, 4, closed)[1]                       # (m), de 0 à 1
    base = n - 1 - rows
    way = P[base] - P[base - rows]                                              # comment l'étoffe descend, juste au-dessus
    way = ndimage.gaussian_filter1d(way, 2.0, axis=0, mode='wrap' if closed else 'nearest')
    way[:, 1] = np.minimum(way[:, 1], -1.2 * np.hypot(way[:, 0], way[:, 2]))
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    fall = P[base] + way * (np.arange(1, rows + 1)[:, None, None] * step)
    ease = np.clip(np.arange(1, rows + 1) / 3.0, 0, 1)[:, None, None]
    out = P.copy()
    out[base + 1:] += (fall - P[base + 1:]) * k[None, :, None] * ease
    return out


def unfold(P, closed=True, least=0.15, rounds=90):
    """Rouvre un pli rabattu sur lui-même : ses deux épaisseurs, trop proches, se mêlent une fois la maille allégée.
    least : écart entre deux colonnes, en part de l'écart ordinaire, sous lequel l'étoffe revient sur ses pas."""
    P = np.asarray(P, np.float64).copy()
    for _ in range(rounds):
        a = np.arctan2(P[..., 0], -P[..., 2])
        d = (np.roll(a, -1, 1) - a + np.pi) % (2 * np.pi) - np.pi
        if not closed:
            d[:, -1] = d[:, -2]
        bad = d / np.median(d, axis=1, keepdims=True) < least
        if not bad.any():
            break
        q = np.pad(P, ((0, 0), (1, 1), (0, 0)), 'wrap' if closed else 'edge')
        P += ((q[:, :-2] + q[:, 2:]) / 2 - P) * 0.6 * np.minimum(_spread(bad | np.roll(bad, 1, 1), 2, 2, closed), 1)[..., None]
    return P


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


def lengths(rest, closed=True, rows=None):
    """Coordonnées de tissu : S (n, m) le long des colonnes, V (m,) en travers, d'après la coupe (rows :
    les rangs qui mesurent sa largeur)."""
    rest = np.asarray(rest, float)
    S = np.concatenate([np.zeros((1, rest.shape[1])), np.cumsum(np.linalg.norm(np.diff(rest, axis=0), axis=2), 0)])
    ring = np.concatenate([rest, rest[:, :1]], 1) if closed else rest
    w = np.linalg.norm(np.diff(ring if rows is None else ring[rows], axis=1), axis=2)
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
        d = Q[:, None] - self.P.reshape(-1, 3)[i]
        Tu, Tv = self.Tu.reshape(-1, 3)[i], self.Tv.reshape(-1, 3)[i]
        a, b, c = (Tu * Tu).sum(2) + 1e-12, (Tu * Tv).sum(2), (Tv * Tv).sum(2) + 1e-12
        x, y = (d * Tu).sum(2), (d * Tv).sum(2)
        det = a * c - b * b + 1e-14
        u, v = np.clip((x * c - y * b) / det, -1, 1), np.clip((y * a - x * b) / det, -1, 1)
        out = []
        for grid, turn in ((self.S, None), (self.weave_v(), self.wide if self.closed else None)):
            q = grid.reshape(-1)[i]
            if turn is not None:
                q = q[:, :1] + (q - q[:, :1] + turn / 2) % turn - turn / 2
            du, dv = self._slopes(grid, turn)
            out.append(((q + u * du.reshape(-1)[i] + v * dv.reshape(-1)[i]) * w).sum(1))
        return tuple(out)

    dV = None                                                  # ce qu'even_flanks ajoute à V, sommet par sommet

    def weave_v(self):
        """V de chaque sommet (n, m)."""
        return np.broadcast_to(self.V, self.S.shape) if self.dV is None else self.V[None] + self.dV

    def _slopes(self, grid, turn=None):
        """De combien une valeur change d'un rang, et d'une colonne, au suivant (turn : elle reprend à
        zéro après un tour)."""
        fold = (lambda q: q) if turn is None else lambda q: (q + turn / 2) % turn - turn / 2
        if self.closed:
            across = fold(np.roll(grid, -1, 1) - np.roll(grid, 1, 1)) / 2
        else:
            across = np.gradient(grid, axis=1)
        return np.gradient(grid, axis=0), across

    def even_flanks(self, hole, low=1.22, high=1.47, collar=0.055, excess=0.040, center=0.30):
        """Redresse le tissage sous les bras d'un vêtement de buste, avant d'y tracer un motif. Les colonnes
        qui y descendent viennent du dessus de l'épaule, un chemin plus long que devant (de plus de
        excess), et s'y serrent : un motif y plongerait en rayures. Sous low, S suit donc la hauteur, de sa
        valeur sur la dernière colonne de devant à celle de la première de derrière, et V l'angle autour du
        corps. Au-dessus de high, près du col et au milieu du devant et du dos (à moins de center, en
        angle), rien ne change ; entre les deux, le tissage est remis droit (_rigid) jusqu'à l'emmanchure
        (hole)."""
        P, S, V = self.P.astype(float), np.array(self.S, float), np.asarray(self.V, float)
        n, m = S.shape
        y, a = P[..., 1], np.arctan2(P[..., 0], -P[..., 2])
        y0 = max(1.15, float(y[-1].mean()) + 0.10)
        row = np.argmin(np.abs(y - y0) + (np.arange(n)[:, None] < n // 6), 0)
        at, all_ = a[row, np.arange(m)], np.arange(m)
        far = S[row, all_] + y[row, all_] - y0
        front = np.abs(np.abs(at) - 0.6) < 0.3
        if not self.closed or not front.any():
            return
        usual = float(np.median(far[front | (np.abs(np.abs(at) - 2.55) < 0.3)]))
        dS = np.zeros((n, m))
        for s in (1, -1):
            k = np.nonzero((at * s > 0.75) & (at * s < 2.45) & (far > usual + excess))[0]
            if not len(k):
                continue
            c0, c1 = max(int(k.min()) - 2, 0), min(int(k.max()) + 2, m - 1)
            ends = []
            for c in (c0, c1):                                               # S d'après la hauteur, prolongé tout droit sous l'ourlet
                o = np.argsort(y[:, c])
                ends.append(lambda q, yy=y[o, c], ss=S[o, c]: np.interp(q, yy, ss) + np.maximum(yy[0] - q, 0))
            t = ((np.arange(c0 + 1, c1) - c0) / (c1 - c0))[None]
            q = y[:, c0 + 1:c1]
            dS[:, c0 + 1:c1] = ends[0](q) * (1 - t) + ends[1](q) * t - S[:, c0 + 1:c1]
        ring = int(np.argmin(np.abs(y.mean(1) - 1.20)))
        zero = float(V[int(np.argmin(np.abs(a[ring])))])
        way = np.sign((V[int(np.argmin(np.abs(a[ring] - 0.6)))] - zero + self.wide / 2) % self.wide - self.wide / 2)
        side = L.step(0.75, 1.20, np.abs(a)) * L.step(math.pi - 0.45, math.pi - 0.90, np.abs(a)) * L.step(0.96, 1.08, y)
        dV = side * ((zero + a * way * self.wide / math.tau - V[None] + self.wide / 2) % self.wide - self.wide / 2)
        fade = L.step(high, low, y)
        fixed = (y < low) | (y > high) | (S < collar) | (np.abs(a) < center) | (np.abs(a) > math.pi - center)
        U = np.stack([S + dS * fade, V[None] + dV * fade], -1).reshape(-1, 2)
        self._rigid(U, fixed.ravel(), hole.kept(P.reshape(-1, 3)) < -0.004)
        self.S = U[:, 0].reshape(n, m).astype(np.asarray(self.S).dtype)
        self.dV = (U[:, 1].reshape(n, m) - V[None]).astype(F)

    def _rigid(self, U, fixed, gone, times=16):
        """Étale le tissage U (S et V de chaque point) sans l'étirer, entre les points fixed qui ne
        bougent pas. À chaque tour, chaque triangle dit comment il voudrait être tissé (à sa taille,
        simplement tourné), puis on cherche le tissage qui les contente tous au mieux. Ce qui est coupé
        (gone) ne compte pas."""
        n, m = self.P.shape[:2]
        quads = grid_faces(n, m, self.closed)
        tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        P = self.P.reshape(-1, 3).astype(float)[tri]
        e, f = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
        a = np.linalg.norm(e, axis=1) + 1e-9
        b = (f * e).sum(1) / a
        c = np.linalg.norm(f - (b / a)[:, None] * e, axis=1) + 1e-9
        grad = np.zeros((len(tri), 2, 3))                                    # pente d'une valeur posée sur les trois coins, à plat
        grad[:, 0, 0], grad[:, 0, 1] = -1 / a, 1 / a
        grad[:, 1, 0], grad[:, 1, 1], grad[:, 1, 2] = (b / a - 1) / c, -b / (a * c), 1 / c
        turn = np.zeros((len(tri), 3, 2))                                    # la couture de l'étoffe : V y repart d'un tour
        turn[:, :, 1] = -np.round((U[tri, 1] - U[tri[:, :1], 1]) / self.wide) * self.wide
        weight = np.maximum(a * c / 2 * np.where(gone[tri].all(1), 1e-5, 1.0), 1e-12)
        k = np.einsum('t,tki,tkj->tij', weight, grad, grad).ravel()
        size = n * m
        lap = sparse.coo_matrix((k, (np.repeat(tri, 3, 1).ravel(), np.tile(tri, (1, 3)).ravel())), (size, size)).tocsr()
        free, held = np.nonzero(~fixed)[0], np.nonzero(fixed)[0]
        if not len(free):
            return
        solve, known = splinalg.factorized(lap[free][:, free].tocsc()), lap[free][:, held]
        wrap = np.einsum('tki,tij->tkj', grad, turn)
        goal = np.zeros_like(wrap)                                           # d'abord la nappe la plus lisse, puis chaque triangle à sa taille
        for _ in range(times + 1):
            right = np.zeros((size, 2))
            np.add.at(right, tri, np.einsum('t,tki,tkj->tij', weight, grad, goal - wrap))
            right = right[free] - known @ U[held]
            U[free] = np.stack([solve(right[:, 0]), solve(right[:, 1])], 1)
            A, _s, B = np.linalg.svd(np.einsum('tki,tij->tkj', grad, U[tri]) + wrap)
            goal = A @ B

    def spot(self, y, angle=0.0, center=(0.0, 0.0)):
        """(S, V) du point de l'étoffe à la hauteur y, vu sous cet angle (0 : devant, + : côté +x)."""
        P = self.P.reshape(-1, 3)
        a = np.arctan2(P[:, 0] - center[0], -(P[:, 2] - center[1]))
        d = np.abs((a - angle + math.pi) % math.tau - math.pi) * 0.15 + np.abs(P[:, 1] - y)
        i = int(np.argmin(d))
        m = self.P.shape[1]
        return float(self.S.reshape(-1)[i]), float(self.V[i % m]) + (0.0 if self.dV is None else float(self.dV.reshape(-1)[i]))

    def hem_at(self, t, up=0.0, row=-1):
        """S du bord (l'ourlet, ou une autre rangée) en face de chaque point peint, remonté de up :
        un galon le suit même quand l'étoffe tombe de travers."""
        return np.interp(t.V, self.V, self.S[row], period=self.wide if self.closed else None).astype(F) - F(up)

    def frayed(self, amount=0.03, seed=1, freq=9.0, zig=0.5):
        """Le même vêtement au bas déchiré : chaque colonne s'arrête plus ou moins haut (m)."""
        rnd = np.random.default_rng(seed)
        n, m = self.P.shape[:2]
        a = np.arange(m) / m * math.tau
        w = 0.5 + 0.5 * np.array([L.gnoise(np.array([[math.cos(x) * freq / 6, math.sin(x) * freq / 6, seed * 3.1]], F), seed)[0] for x in a]) * 1.6
        w = np.clip(w * (1 - zig) + zig * rnd.random(m), 0, 1) * amount
        up = np.cumsum(np.linalg.norm(np.diff(self.P[::-1], axis=0), axis=2), 0)[::-1]      # longueur qui reste
        up = np.concatenate([up, np.zeros((1, m))])
        out = Etoffe.__new__(Etoffe)
        P, S = self.P.copy(), self.S.copy()
        reach = amount * 2.2
        for k in range(m):
            t = up[:, k]                                       # distance au bord, décroissante
            new = np.where(t < reach, w[k] + t * (reach - w[k]) / reach, t)
            for c in range(3):
                P[:, k, c] = np.interp(new, t[::-1], self.P[::-1, k, c])
            S[:, k] = np.interp(new, t[::-1], self.S[::-1, k])
        out.__init__(P, S, self.V, self.wide, self.closed, self.flip)
        for name in ('ys', 'row', 'axis', 'angles', 'seam', 'hole'):
            if hasattr(self, name):
                setattr(out, name, getattr(self, name))
        return out

    # pièces du jeu

    def _part(self, rows, cols):
        n, m = self.P.shape[:2]
        r0, r1 = (0, n - 1) if rows is None else (max(rows[0], 0), min(rows[1], n - 1))
        c0, c1 = (0, m - 1) if cols is None else cols
        return r0, r1, c0, c1, self.closed and cols is None

    def object(self, name, mat, tris, rows=None, cols=None, bottom=None, back=0.0, lining=None, weight=None, edge=0.12):
        """Maille allégée d'une partie de l'étoffe. rows, cols : tranches (début, fin compris) ;
        bottom : (centre, part, bombé) d'une calotte qui referme le bas du tube vers une articulation ;
        back : épaisseur d'une nappe vue des deux côtés, dont l'envers prend la matière lining ;
        edge : finesse gardée aux bords (petit = plus fin). Rend une liste d'objets."""
        r0, r1, c0, c1, closed = self._part(rows, cols)
        P = self.P[r0:r1 + 1, c0:c1 + 1].copy()
        S = self.S[r0:r1 + 1, c0:c1 + 1]
        cap = []
        if bottom is not None:
            c, part, high = np.asarray(bottom[0], float), bottom[1], bottom[2]
            _calm_joint(P, c)                     # près de l'articulation, les plis se calment
            axis = L.unit(P[-1].mean(0) - P[0].mean(0))
            rad = P[-1] - c
            along = (rad @ axis)[:, None] * axis
            flat = rad - along
            size = np.linalg.norm(flat, axis=1, keepdims=True)
            for t in np.linspace(0, part * math.pi / 2, 7)[1:]:
                cap.append((c + along * math.cos(t) + flat * math.cos(t) + axis * size * high * math.sin(t), S[-1] + size[:, 0] * t))
        G = np.array(list(P) + [q for q, _ in cap])
        SS = np.array(list(S) + [q for _, q in cap])
        rows_, cols_ = G.shape[:2]
        faces = grid_faces(rows_, cols_, closed)
        if self.flip:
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
            w = np.ones((rows_, cols_)) if weight is None else np.clip(weight(me_v), 0.02, 1.0).reshape(rows_, cols_)
            for r in (0, rows_ - 1 - len(cap)):
                w[r] = np.minimum(w[r], edge)
            if not closed:
                w[:, 0], w[:, -1] = np.minimum(w[:, 0], edge), np.minimum(w[:, -1], edge)
            w = np.round(w.ravel(), 2)
            grp = ob.vertex_groups.new(name='poids')
            for value in np.unique(w):
                grp.add(np.nonzero(w == value)[0].tolist(), float(value), 'REPLACE')
            mod.vertex_group, mod.vertex_group_factor = 'poids', 0.003
            bpy.ops.object.modifier_apply(modifier='m')
            ob.vertex_groups.clear()
        V = np.append(self.V, self.wide)[c0:c1 + 1] if not closed else self.V
        dV = np.zeros_like(P[..., 0]) if self.dV is None else self.dV[r0:r1 + 1, c0:c1 + 1]
        _param(ob, G, SS, V + np.concatenate([dV, *[dV[-1:]] * len(cap)]), self.wide if closed else None, ref_tree)
        L.own_normals(ob, _Grid(G, self.flip, closed))
        L.FIELDS[ob.name] = self
        out = [ob]
        if back:
            out.append(_lining(ob, lining or mat, back, self))
        return out

    def part(self, c0, c1):
        """Les colonnes c0 à c1 (comprises), avec leurs plis et leurs coordonnées : les pans d'un châle
        croisé se peignent à part, pour que l'un ne lise pas l'autre."""
        cols = slice(c0, c1 + 1)
        out = Etoffe(self.P[:, cols], self.S[:, cols], self.V[cols], float(self.V[c1] - self.V[c0]), False, self.flip)
        for name in ('N', 'C1', 'C2'):
            setattr(out, name, getattr(self, name)[:, cols])
        for name in ('ys', 'row'):
            if hasattr(self, name):
                setattr(out, name, getattr(self, name))
        out.angles = self.angles[cols] if hasattr(self, 'angles') else None
        out.whole = self
        return out

    def turned(self):
        """La même étoffe, rangées et colonnes échangées : hem() borde alors ses côtés."""
        out = Etoffe.__new__(Etoffe)
        out.P, out.N, out.S = self.P.transpose(1, 0, 2), self.N.transpose(1, 0, 2), np.repeat(np.asarray(self.V)[:, None], len(self.P), 1)
        out.V, out.wide, out.closed, out.flip = self.S[:, 0], float(self.S[-1, 0]), False, not self.flip
        out.source = self
        return out

    def plug(self, name, mat, drop=0.045, center=None, row=2, step=2, off=0.003, below=False):
        """Fond sombre d'une encolure ou d'une manche : on ne voit jamais au travers du vêtement. Son
        bord se cache dans l'épaisseur de l'ourlet (off), qui doit descendre plus bas que lui.
        below : vu d'en bas (l'intérieur d'une jupe)."""
        P = (self.P[row] - self.N[row] * off)[::step]
        c = P.mean(0) - np.array([0, drop, 0]) if center is None else np.asarray(center, float)
        mid = P * 0.45 + c * 0.55 - np.array([0, drop * 0.35, 0])
        n = len(P)
        G = np.stack([P, mid, np.tile(c, (n, 1))])
        if (np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[1] < 0) != below:      # il se voit d'en haut
            G = G[:, ::-1]
        bag = L.Kitbag()
        bag.grid(mat, G, np.array([0, 0.03, 0.06]), np.linspace(0, 0.3, n + 1), closed=True)
        return bag.objects(name, 60, fix=False)

    def hem(self, name, mat, edge='low', width=0.016, back=0.030, out=None, thick=0.0045, step=2, rows=None, cols=None):
        """Ourlet : une bande cousue sur le bord, qui tourne vers l'intérieur. edge : low ou high
        (col, taille). La peinture assombrit ce qui est tourné vers le corps."""
        r0, r1, c0, c1, closed = self._part(rows, cols)
        out = 0.0012 + 0.16 * max(width - 0.014, 0) if out is None else out     # un revers large s'écarte
        sign = 1 if edge == 'low' else -1
        end = r1 if edge == 'low' else r0
        rise = np.linalg.norm(np.diff(self.P[r0:r1 + 1], axis=0), axis=2).mean()
        k = max(int(round(width / rise)), 1)
        deep = max(int(round(back / rise)), 1)
        i0 = int(np.clip(end - sign * k, r0, r1))
        i1 = int(np.clip(end - sign * deep, r0, r1))
        mid = int(round((i0 + end) / 2))
        take = np.arange(c0, c1 + 1, step)
        if not closed and take[-1] != c1:
            take = np.append(take, c1)
        G, S = [], []
        way = L.unit(self.P[end] - self.P[int(np.clip(end - sign * 3, r0, r1))])
        a, b = max(min(end, i1) - 2, 0), min(max(end, i1) + 3, len(self.P))
        own = BVHTree.FromPolygons(self.P[a:b].reshape(-1, 3).tolist(), grid_faces(b - a, self.P.shape[1], self.closed).tolist())
        deep_ = {r: maille.room(self.P[r], self.N[r], thick, own)[:, None] for r in (end, i1)}
        for r, off, more in ((i0, 0.0, 0), (i0, out, 0), (mid, out + 0.0004, 0), (end, out, 0), (end, -0.5, 0.0016), (end, -1.0, 0), (i1, -1.0, 0)):
            off = off * deep_[r] if off < 0 else off
            G.append((self.P[r] + self.N[r] * off + way * more)[take])
            S.append(self.S[r][take])
        G, S = np.array(G), np.array(S)
        length = np.concatenate([np.zeros((1, G.shape[1])), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)])
        S = S[:1] + sign * length
        if edge != 'low':
            G, S = G[::-1], S[::-1]
        faces = grid_faces(*G.shape[:2], closed)
        if self.flip:
            faces = faces[:, ::-1]
        ob = _object(name, G.reshape(-1, 3), faces)
        ob.data.materials.append(kit.material(mat))
        full = np.append(self.V, self.wide) if not closed else self.V
        _param(ob, G, S, full[take], self.wide if closed else None, cKDTree(G.reshape(-1, 3)))
        L.own_normals(ob, _Grid(G, self.flip, closed))
        L.FIELDS[ob.name] = getattr(self, 'source', self)
        # au-delà de cette coordonnée, l'étoffe est tournée vers le corps
        lim = float(np.median(S[4 if edge == 'low' else 2]))
        ob['dedans'] = [lim, float(sign)]
        return [ob]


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


def _calm_joint(P, pivot, reach=0.036, most=0.88):
    """Arrondit les derniers rangs d'un tube et les centre sur l'articulation."""
    axis = L.unit(P[0].mean(0) - P[-1].mean(0))
    end = P[-1].mean(0)
    off = pivot - end
    off = off - (off @ axis) * axis
    for i in range(len(P) - 1, -1, -1):
        c = P[i].mean(0)
        d = abs(float((c - end) @ axis))
        if d > reach:
            break
        w = (1 - (d / reach) ** 2) ** 2
        q = P[i] - c
        al = q @ axis
        fl = q - al[:, None] * axis
        r = np.linalg.norm(fl, axis=1)
        P[i] = c + off * w + fl * (1 + most * w * (r.mean() / np.maximum(r, 1e-6) - 1))[:, None] + (al * (1 - most * w))[:, None] * axis


def _param(ob, G, SS, V, wide, tree):
    """Range S et V de chaque coin dans le dépliage « param » (couture du tube refermée). V : une valeur
    par colonne, ou par sommet de G."""
    v = L.points(ob).astype(float)
    n, m = G.shape[:2]
    # dans un pli, deux couches se touchent : on ne lit que celle qui regarde du même côté
    du, dv = np.gradient(G, axis=0), (np.roll(G, -1, 1) - np.roll(G, 1, 1)) if wide is not None else np.gradient(G, axis=1)
    up = L.unit(np.cross(dv, du)).reshape(-1, 3)
    way = np.empty(len(v) * 3, F)
    ob.data.vertex_normals.foreach_get('vector', way)
    way = way.reshape(-1, 3)
    way = np.stack([way[:, 0], way[:, 2], -way[:, 1]], 1)
    d, i = tree.query(v, k=12)
    same = (up[i] * way[:, None]).sum(2)
    if np.median(same[:, 0]) < 0:
        same = -same
    d = np.where(same > 0.15, d, d + 1.0)
    order = np.argsort(d, 1)
    d, i = np.take_along_axis(d, order, 1), np.take_along_axis(i, order, 1)
    row, col = i // m, i % m
    far = np.maximum(np.abs(row - row[:, :1]), np.abs((col - col[:, :1] + m // 2) % m - m // 2) if wide is not None else np.abs(col - col[:, :1]))
    w = np.where(far <= 2, 1 / (np.minimum(d, d % 1.0) ** 2 + 1e-9), 0.0)
    w[:, 4:] = 0
    w /= w.sum(1, keepdims=True)
    s = (SS.reshape(-1)[i] * w).sum(1)
    t = np.broadcast_to(V, (n, m)).reshape(-1)[i]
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
    me.calc_loop_triangles()
    own = BVHTree.FromPolygons(v.tolist(), [tuple(t.vertices) for t in me.loop_triangles])
    low = v - nor * maille.room(v, nor, thick, own)[:, None]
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

def _soft(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def neckline(front=-0.030, back=0.012, side=0.0, sharp=2.0, point=0.0):
    """Encolure : écart de hauteur (m) devant, derrière et sur les épaules ; sharp : plus grand,
    plus étroite ; point : fente devant (m)."""
    def drop(a):
        c = np.cos(a)
        d = side + (front - side) * np.clip(c, 0, 1) ** sharp + (back - side) * np.clip(-c, 0, 1) ** sharp
        return d - point * np.exp(-((np.minimum(a, math.tau - a) / 0.16) ** 2))
    return drop


def angles(ys, m, span=None):
    """Angle de chaque point (rangée, colonne) d'un vêtement autour du buste."""
    if span is None:
        return np.tile(np.arange(m) / m * math.tau, (len(ys), 1))
    ends = np.array([span(y) if callable(span) else span for y in ys], float)
    return ends[:, :1] + (ends[:, 1:] - ends[:, :1]) * np.linspace(0, 1, m)


def around_torso(table, ys, m=136, lift=0.008, ease=0.10, stretch=1.03, flare=None, belt=None, tight=None, neck=None, neck_to=1.33, span=None):
    """Tube autour du buste (table de anatomie.torso_table). ys : hauteurs des rangées, de haut en
    bas ; ease : tissu en trop, en part du tour ; flare(y) : évasement (m) sous la taille ;
    belt : (y, demi-hauteur) serré à la taille ; tight(y) : aisance selon la hauteur ;
    neck : encolure (neckline), qui s'efface à la hauteur neck_to ; span : (début, fin) en radians
    pour une nappe ouverte (gilet, tablier, cape), ou une fonction de la hauteur (châle croisé) ;
    lift : écart au corps (m), ou une fonction de la colonne (0 à 1). Rend (départ, coupe, épingles)."""
    tys, ang, tab = table
    ys = np.asarray(ys, float)
    A = angles(ys, m, span)
    lift = lift(np.linspace(0, 1, m)) if callable(lift) else lift
    if neck is not None:                          # une encolure profonde s'efface plus bas : sinon ses rangées se croisent et le bord se replie
        neck_to = min(neck_to, ys[0] + 1.65 * float(np.min(neck(np.linspace(0, math.tau, 181)))))
    P, R, W = [], [], []
    # la coupe s'allonge un peu : l'étoffe blouse au-dessus de la ceinture
    drop = np.concatenate([[0], np.cumsum(-np.diff(ys) * stretch)])
    for i, y in enumerate(ys):
        a = A[i]
        fi = np.interp(np.abs((a + math.pi) % math.tau - math.pi), ang, np.arange(len(ang)))
        f0 = np.minimum(fi.astype(int), len(ang) - 2)
        fw = fi - f0
        way = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1)
        dip = neck(a) if neck is not None else 0 * a
        yy = y + dip * _soft(neck_to, ys[0], y)
        yi = np.interp(yy, tys, np.arange(len(tys)))
        y0 = np.minimum(yi.astype(int), len(tys) - 2)
        yw = yi - y0
        r = (tab[y0, f0] * (1 - fw) + tab[y0, f0 + 1] * fw) * (1 - yw) + (tab[y0 + 1, f0] * (1 - fw) + tab[y0 + 1, f0 + 1] * fw) * yw + lift
        e = ease if tight is None else tight(y)
        fl = flare(y) if flare else 0.0
        cinch = 0.0
        if belt is not None:
            cinch = float(np.clip(1 - (abs(y - belt[0]) - belt[1]) / 0.05, 0, 1))
        wide = r * (1 + e * (1 - cinch) * 0.6) + fl
        P.append(way * wide[:, None] + np.stack([0 * a, yy, 0 * a], 1))
        cut = r * (1 + e) + fl * 1.10
        R.append(way * cut[:, None] + np.stack([0 * a, ys[0] - drop[i] + (yy - y), 0 * a], 1))
        W.append(np.full(m, 1.0 if belt is not None and abs(y - belt[0]) <= belt[1] else 0.0))
    return np.array(P), np.array(R), np.array(W)


def _tube(C, T, N, r, stretch, ease, m):
    """Anneaux de centre C, le long de T, à partir de N (devant), et leur coupe : un tube droit dont
    chaque colonne garde sa vraie longueur (une tête de manche est plus longue dehors)."""
    a = np.arange(m) / m * math.tau
    # angle 0 : devant (-z) ; croît vers +x quand le membre descend, comme le buste
    ring = np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * np.cross(T, N)[:, None]
    P = C[:, None] + ring * r[:, None, None]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=2)
    seg = np.maximum(seg, 0.35 * seg.mean(1, keepdims=True))
    k = np.asarray(stretch, float)
    k = np.interp(np.linspace(0, 1, len(seg)), np.linspace(0, 1, len(k)), k)[:, None] if k.ndim else k
    down = np.concatenate([np.zeros((1, m)), np.cumsum(seg * k, 0)])
    flat = np.cos(a)[:, None] * np.array([0, 0, -1.0]) + np.sin(a)[:, None] * np.array([1.0, 0, 0])
    R = flat[None] * (r * (1 + ease))[:, None, None] - down[..., None] * np.array([0, 1.0, 0])
    return P, R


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
    return _tube(C, T, N, r, stretch, ease, m)


def _under_arms(table, ys, step):
    """Des rangs plus serrés sous les bras, où l'étoffe revient presque à plat du bras au corps."""
    tys, _, tab = table
    side = tab[:, tab.shape[1] // 2]
    y = np.arange(ys[0], ys[-1], -0.0005)
    far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(np.interp(y, tys, side))))])
    out = [ys[0]]
    for a, b in zip(ys[:-1], ys[1:]):
        long_ = np.interp(-b, -y, far) - np.interp(-a, -y, far)
        k = int(np.clip(round(long_ / (1.6 * step)), 1, 5)) if 1.24 < b < 1.33 else 1
        out += list(np.linspace(a, b, k + 1)[1:])
    return np.array(out)


def torso_garment(build_table, body, top, hem, belt=None, m=136, lift=0.008, ease=0.10, stretch=1.03, flare=None, fabric='laine',
                  frames=45, hold=0.012, tight=None, seed=1, extra=(), step=STEP, neck=None, neck_to=1.33, soften=2, arms=None, span=None, pins=None, unfolded=False, **more):
    """Tunique, robe ou gilet fermé : tube du col (top) à l'ourlet (hem), serré à belt. unfolded : ses
    plis ne se rabattent pas sur eux-mêmes. Rend l'Etoffe ; .row(y) donne la rangée la plus proche d'une
    hauteur au départ."""
    # rangées serrées sur les épaules, où l'étoffe est presque couchée
    fine = np.arange(top, max(hem, 1.36), -step * 0.55) if top > 1.40 else np.array([top])
    rest_ = np.arange(fine[-1] - step, hem - 1e-6, -step)
    ys = np.concatenate([fine, rest_]) if len(rest_) else fine
    if arms is not None:
        ys = _under_arms(build_table, ys, step)
    closed = span is None
    P0, R, W = around_torso(build_table, ys, m, lift, ease, stretch, flare, belt, tight, neck, neck_to, span)
    W[ys > top - hold] = 1.0
    a = angles(ys, m, span)
    if arms is not None:                      # l'épaule est ajustée : l'étoffe y suit le corps, autour des emmanchures
        fit = around_torso(build_table, ys, m, lift, 0.0, stretch, None, None, None, neck, neck_to, span)[0]
        d = np.linalg.norm(fit * [1, 1, 1] - np.stack([np.where(fit[..., 0] > 0, 1, -1) * arms[0], np.full(fit.shape[:2], arms[1]), 0 * fit[..., 0]], -1), axis=2)
        near = L.step(FITTED[1], FITTED[0], d)
        P0 = P0 + (fit - P0) * near[..., None]
        W = np.maximum(W, np.where(near > 0.6, 1.0, 0.0))
    if pins is not None:                      # épingles en plus : pins(y, angle) de 0 à 1
        W = np.maximum(W, np.clip(pins(ys[:, None], a) * np.ones_like(W), 0, 1))
    P = let_down(simulate(P0, R, W, None, [body, *extra], closed, frames, fabric, seed=seed, **more), closed)
    if unfolded:
        P = unfold(P, closed)
    under = ys < ARMPIT_Y                     # les épaules, élargies par les bras, ne mesurent pas le tour
    S, V, wide = lengths(R, closed, under if under.sum() > 4 else None)
    out = Etoffe(relax(P, soften, closed) if soften else P, S, V, wide, closed)
    out.angles = a[0]
    out.ys = ys
    out.row = lambda y: int(np.argmin(np.abs(ys - y)))
    return out


def seam_on(side, P0, *grids):
    """Fait commencer un tube d'étoffe (P0, sa forme de départ) à la colonne qui regarde side : là où elle
    se referme, un motif ne raccorde pas ; comme sur un vrai vêtement, cette couture se cache en dedans."""
    out = P0 - P0.mean(1, keepdims=True)
    k = int(np.argmax((L.unit(out + 1e-12) @ np.asarray(side, float)).mean(0)))
    return [np.roll(g, -k, 1) for g in grids]


def _fallen(P0, R, body, hold, fabric, frames, slide, seed, extra, soften, axis, **more):
    W = np.zeros(P0.shape[:2])
    W[:hold[0]] = 1.0
    if hold[1]:
        W[-hold[1]:] = 1.0
    P = simulate(P0, R, W, None, [body, *extra], True, frames, fabric, gravity=slide, seed=seed, **more)
    P, R = seam_on((-1, 0, 0), P0, P, R)
    S, V, wide = lengths(R)
    out = Etoffe(relax(P, soften) if soften else P, S, V, wide)
    out.axis = axis
    out.row = lambda y: int(np.argmin(np.abs(out.axis[:, 1] - y)))
    return out


def limb_garment(points, radii, body, m=56, ease=0.12, stretch=1.10, hold=(2, 2), fabric='laine', frames=45, seed=1, slide=0.5, extra=(), soften=1, **more):
    """Jambe de pantalon, ou tout tube tenu en haut et en bas, le long d'un axe."""
    P0, R = around_limb(points, radii, m, ease=ease, stretch=stretch)
    return _fallen(P0, R, body, hold, fabric, frames, slide, seed, extra, soften, P0.mean(1), **more)
