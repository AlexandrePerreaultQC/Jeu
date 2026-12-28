"""Manches cousues. L'emmanchure est tracée sur l'étoffe du buste ; la manche part du même anneau,
s'ouvre en éventail autour de l'aisselle et descend le long du bras. Rien ne la ferme en haut : le jeu
laisse son début au buste et tourne le reste avec le bras (src/view/soft_joints.gd), si bien que
l'épaule ne se décolle jamais. L'aisselle est la même que là-bas (HUMAN.armpit)."""
import math

import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

import anatomie as A
import etoffe as E
import maille
import opus_lib as L

F = np.float32
ARMPIT = np.array([-0.090, -0.122])       # repère de l'épaule droite
UNDER = (0.020, 0.009)                    # rangs de manche glissés sous l'étoffe du buste (m)
SUNK = 0.0022                             # la manche sort de sous l'étoffe du buste (m)


class Emmanchure:
    """La couture d'une manche : ring (m points, repère du modèle, côté droit ; du devant vers le
    dessus de l'épaule), under (mêmes points, plus près du cou), c et a (centre, sens vers le bras)."""

    def __init__(self, c, a, up, ring, under):
        self.c, self.a, self.up, self.ring, self.under = c, a, up, ring, under
        self.front = np.array([0.0, 0.0, -1.0])
        w = ring - c
        p, q = w @ self.front, w @ up
        t = np.arctan2(q, p) % math.tau
        k = np.argsort(t)
        self.t, self.far = t[k], np.hypot(p, q)[k]

    def kept(self, v, depth=0.0, room=0.012):
        """Positif pour ce qui reste au buste : tout, sauf le bout de l'épaule passé la couture, des
        deux côtés."""
        out = np.full(len(v), 1e3)
        for s in (1.0, -1.0):
            w = np.asarray(v, float) * np.array([s, 1, 1]) - self.c
            p, q = w @ self.front, w @ self.up
            r = np.interp(np.arctan2(q, p) % math.tau, self.t, self.far, period=math.tau)
            out = np.minimum(out, np.maximum(depth - w @ self.a, np.hypot(p, q) - r - room))
        return out

    def near(self, v):
        """Distance à la couture la plus proche."""
        q = np.concatenate([self.ring, self.ring * np.array([-1, 1, 1])])
        return cKDTree(q).query(np.asarray(v, float))[0]


def _section(tree, c, way):
    hits = np.full(len(way), np.nan)
    for k, w in enumerate(way):
        got = tree.ray_cast(c.tolist(), w.tolist(), 0.20)
        if got[0] is not None:
            hits[k] = got[3]
    return hits


def _round(r, times=3):
    ok = np.isfinite(r)
    k = np.arange(len(r))
    r = np.interp(k, k[ok], r[ok], period=len(r))
    r = np.minimum(r, np.median(r) * 1.45)
    for _ in range(times):
        r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return r


def armhole(cloth, want=0.082, y=1.342, lean=0.14, m=60, x=None):
    """Trace l'emmanchure d'un vêtement de buste, la même des deux côtés. want : rayon moyen (m) ; x :
    distance au milieu du corps, sinon la coupe s'approche du cou jusqu'à ce rayon."""
    n, k = cloth.P.shape[:2]
    V = cloth.P.reshape(-1, 3).astype(float)
    tree = BVHTree.FromPolygons(V.tolist(), E.grid_faces(n, k, cloth.closed).tolist())
    t = np.arange(m) / m * math.tau
    a, up, front = L.unit(np.array([1.0, lean, 0.0])), L.unit(np.array([-lean, 1.0, 0.0])), np.array([0.0, 0.0, -1.0])
    way = np.cos(t)[:, None] * front + np.sin(t)[:, None] * up
    flip = np.array([-1.0, 1, 1])
    both = lambda c, w=way: np.stack([_section(tree, c, w), _section(tree, c * flip, w * flip)])
    if x is None:
        for x in np.arange(0.300, 0.150, -0.004):
            r = both(np.array([x, y, 0.0]), way[::3])
            if np.isfinite(r).mean() > 0.9 and np.nanmedian(r) >= want:
                break
    c = np.array([x, y, 0.0])
    for _ in range(2):                                             # recentre la coupe
        r = both(c)
        r = _round(np.nanmean(r, 0))
        c = c + (way * r[:, None]).mean(0)
    rings = []
    for d in (0.0, *UNDER):
        o = c - a * d
        rings.append(o + way * _round(np.nanmean(both(o), 0))[:, None])
    return Emmanchure(c, a, up, rings[0], rings[1:])


def conform(cloth, hole, reach=0.030):
    """L'étoffe du buste passe exactement par la couture, des deux côtés."""
    n, k = cloth.P.shape[:2]
    V = cloth.P.reshape(-1, 3).astype(float)
    tree = BVHTree.FromPolygons(V.tolist(), E.grid_faces(n, k, cloth.closed).tolist())
    Q, D = [], []
    for s in (1.0, -1.0):
        for ring in (hole.ring, *hole.under):
            q = ring * np.array([s, 1, 1])
            Q.append(q)
            D.append([p - np.array(tree.find_nearest(p.tolist())[0]) for p in q])
    Q, D = np.concatenate(Q), np.concatenate(D)
    d, i = cKDTree(Q).query(V, k=8)
    w = np.exp(-(d / 0.010) ** 2) + 1e-6
    off = (w[..., None] * D[i]).sum(1) / w.sum(1, keepdims=True) * np.exp(-(d[:, 0] / reach) ** 2)[:, None]
    out = E.Etoffe((V + off).reshape(n, k, 3), cloth.S, cloth.V, cloth.wide, cloth.closed, cloth.flip)
    for name in ('ys', 'row', 'axis', 'angles', 'source'):
        if hasattr(cloth, name):
            setattr(out, name, getattr(cloth, name))
    out.hole = hole
    return out


def sleeve(hole, build, radii, to=-0.462, ease=0.14, stretch=1.14, fabric='laine', frames=45, seed=1, slide=0.5, extra=(), soften=1, step=E.STEP, hold=2, puff=0.0, **more):
    """Manche cousue à une emmanchure, dans le repère de l'épaule. radii : du haut du bras à to ;
    puff : ampleur en plus à la tête (m), froncée dans la couture."""
    b = A.shape(build)
    s0 = A.SHOULDER
    m = len(hole.ring)
    t = np.arange(m) / m * math.tau
    ring = hole.ring - s0
    normal = L.unit(ring - (hole.c - s0))
    # l'aisselle : au creux de la couture, là où le jeu fait tourner l'éventail
    low = ring[int(np.argmin(ring @ hole.up))]
    pit = np.array([low[0] + 0.004, low[1] - 0.004, 0.0])
    elbow = np.array([0.0, A.ELBOW[1], 0.004])
    top = np.array([-b['inset'], 0.0, 0.0])
    d = L.unit(elbow * [1, 1, 0] - top)
    foot = top + d * float((pit - top) @ d)                        # le bras, en face de l'aisselle
    wide = float(np.linalg.norm(foot - pit))
    turn = math.atan2(hole.a[1], hole.a[0]) - math.atan2(d[1], d[0])
    n_fan = max(int(round((wide + radii[0] + 0.01) * turn / step * 0.62)), 8)
    rel = ring - pit
    u0, o0, z0 = rel @ hole.up, rel @ hole.a, rel[:, 2]
    u1, z1 = wide + radii[0] * np.sin(t), -radii[0] * np.cos(t)
    rows = [r - s0 - L.unit(r - hole.c) * SUNK for r in hole.under] + [ring - normal * SUNK]
    ease_in = lambda k: k * k * (3 - 2 * k)
    for f in np.linspace(0, 1, n_fan + 1)[1:]:
        g = turn * f
        up = np.array([math.sin(g) * hole.a[0] + math.cos(g) * hole.up[0], math.sin(g) * hole.a[1] + math.cos(g) * hole.up[1], 0.0])
        out = np.array([up[1], -up[0], 0.0])
        k = ease_in(f)
        bump = 1 + (0.10 + puff / 0.08) * math.sin(math.pi * f) * np.clip(np.sin(t), 0, 1) ** 0.7
        u = np.maximum((u0 * (1 - k) + u1 * k) * bump, 0.002)
        z = (z0 * (1 - k) + z1 * k) * (1 + puff / 0.10 * math.sin(math.pi * f))
        rows.append(pit + up * u[:, None] + out * (o0 * (1 - k))[:, None] + np.array([0, 0, 1.0]) * z[:, None])
    head = len(rows)
    line = L.spline([foot, foot + d * 0.05, elbow, (0, -0.36, -0.008), (0, -0.462, -0.023)], 90)
    line = line[line[:, 1] >= to - 1e-6]
    s = L.arc_length(line)
    q = np.linspace(0, s[-1], max(int(round(s[-1] / step)), 6) + 1)[1:]
    C = np.stack([np.interp(q, s, line[:, j]) for j in range(3)], 1)
    T = L.unit(np.gradient(np.vstack([foot, C]), axis=0))[1:]
    r = np.interp(q / q[-1], np.linspace(0, 1, len(radii)), radii)
    N = np.tile([0.0, 0, -1.0], (len(C), 1))
    N = L.unit(N - (N * T).sum(1, keepdims=True) * T)
    rows += list(C[:, None] + (np.cos(t)[None, :, None] * N[:, None] + np.sin(t)[None, :, None] * np.cross(T, N)[:, None]) * r[:, None, None])
    P0 = np.array(rows)
    # la coupe : un tube droit dont chaque colonne garde sa vraie longueur
    seg = np.linalg.norm(np.diff(P0, axis=0), axis=2)
    seg = np.maximum(seg, 0.35 * seg.mean(1, keepdims=True))
    k = np.full(len(seg), stretch)
    k[:head - 1] = 1.02 + 0.6 * puff / 0.05
    k[:len(UNDER)] = 1.0
    down = np.concatenate([np.zeros((1, m)), np.cumsum(seg * k[:, None], 0)])
    around = np.linalg.norm(np.diff(np.concatenate([P0, P0[:, :1]], 1), axis=1), axis=2).sum(1) / math.tau
    flat = np.cos(t)[:, None] * np.array([0, 0, -1.0]) + np.sin(t)[:, None] * np.array([1.0, 0, 0])
    loose = np.where(np.arange(len(P0)) <= len(UNDER), 0.0, ease)
    R = flat[None] * (around * (1 + loose))[:, None, None] - down[..., None] * np.array([0, 1.0, 0])
    W = np.zeros(P0.shape[:2])
    W[:len(UNDER) + 1] = 1.0
    if hold:
        W[-hold:] = 1.0
    P = E.simulate(P0, R, W, None, list(extra), True, frames, fabric, gravity=slide, seed=seed, **more)
    S, V, tour = E.lengths(R)
    P = E.relax(P, soften) if soften else P
    out = E.Etoffe(P, S, V, tour)
    out.axis = P0.mean(1)
    out.axis[:len(UNDER) + 1] = out.axis[len(UNDER) + 1]
    out.row = lambda y: int(np.argmin(np.abs(out.axis[:, 1] - y)))
    out.sewn = len(UNDER)                                          # rang de la couture
    return out


def split(ob, y, names):
    """Coupe une maille à la hauteur y : (le haut, le bas), avec exactement la même arête."""
    low = ob.copy()
    low.data = ob.data.copy()
    ob.users_collection[0].objects.link(low)
    old = ob.name
    field, place = L.FIELDS.get(old), L.PLACES.get(old)
    for part, name, way in ((ob, names[0], 1.0), (low, names[1], -1.0)):
        maille.clip(part, lambda v: (v[:, 1] - y) * way)
        part.name = part.data.name = name
        L.FIELDS[part.name] = field
        if place is not None:
            L.PLACES[part.name] = place
    return ob, low
