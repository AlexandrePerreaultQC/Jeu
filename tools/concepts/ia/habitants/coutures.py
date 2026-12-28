"""Manches cousues. L'emmanchure est tracée sur l'étoffe du buste ; la manche part du même anneau,
s'ouvre en éventail autour de l'aisselle et descend le long du bras. Rien ne la ferme en haut : le jeu
laisse son début au buste et tourne le reste avec le bras (src/view/soft_joints.gd), si bien que
l'épaule ne se décolle jamais. L'aisselle de chaque modèle (Emmanchure.pit) l'y accompagne."""
import math

import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

import anatomie as A
import etoffe as E
import forme
import maille
import opus_lib as L

F = np.float32
TO_GAME = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])        # de Blender au repère du jeu
UNDER = (0.018, 0.008)                    # rangs de manche glissés sous l'étoffe du buste (m)
SUNK = (0.0070, 0.0042, 0.0018)           # de combien ils sont dessous, puis la couture (m)
PIT = 0.011                               # l'éventail tourne un peu sous le bas de la couture : le creux de l'aisselle est rond (m)
CREUX = 0.004                             # le dedans du bras en reste au moins à cette distance (m)
HEAD = (0.20, 1.0)                        # entre ces parts de l'éventail, la manche passe de l'épaule du vêtement à la rondeur du bras
SERRE = 0.11                              # sur cette longueur sous l'aisselle, la manche est serrée entre le bras et le corps (m)
TENU = 0.80                               # jusqu'à cette part de l'éventail, le dessus de l'épaule est épinglé
PLONGE = (0.009, 0.55)                    # passé la couture, l'étoffe du buste plonge à son tour sous la manche : longueur (m), pente
RABAT = (0.0045, 0.0055)                  # sous la couture finie, chaque étoffe continue un peu sous l'autre : vers l'intérieur, le long du bras (m)
ECART = 0.010                             # la tête de manche ne s'écarte pas plus d'un arrondi régulier : l'étoffe du buste peut finir court ou en plis (m)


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
        # l'aisselle, au creux de la couture (repère de l'épaule) : le jeu fait tourner l'éventail autour
        low = ring[int(np.argmin(ring @ up))] - A.SHOULDER
        self.pit = np.array([low[0], low[1], 0.0]) - up * PIT
        self.cloths = []                                           # les objets du buste coupés à cette couture
        self.line = None                                           # la couture finie (join) : avancée, rayon et sens par angle

    def polar(self, v):
        """Autour de l'emmanchure droite : (avancée vers le bras, angle, rayon) de chaque point."""
        w = np.asarray(v, float) - self.c
        p, q = w @ self.front, w @ self.up
        return w @ self.a, np.arctan2(q, p) % math.tau, np.hypot(p, q)

    def ray(self, t):
        return np.cos(t)[:, None] * self.front + np.sin(t)[:, None] * self.up

    def kept(self, v, depth=0.0, room=0.035):
        """Positif pour ce qui reste au buste : tout, sauf le bout de l'épaule passé la couture, des
        deux côtés. depth : de combien passé, un nombre ou une fonction de l'angle."""
        out = np.full(len(v), 1e3)
        for s in (1.0, -1.0):
            past, t, r = self.polar(np.asarray(v, float) * np.array([s, 1, 1]))
            far = np.interp(t, self.t, self.far, period=math.tau)
            out = np.minimum(out, np.maximum((depth(t) if callable(depth) else depth) - past, r - far - room))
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


def armhole(cloth, x, y=1.350, lean=0.0, m=60):
    """Trace l'emmanchure d'un vêtement de buste, la même des deux côtés, à la distance x du milieu du
    corps : la section de l'étoffe par un plan un peu penché."""
    n, k = cloth.P.shape[:2]
    V = cloth.P.reshape(-1, 3).astype(float)
    tree = BVHTree.FromPolygons(V.tolist(), E.grid_faces(n, k, cloth.closed).tolist())
    t = np.arange(m) / m * math.tau
    a, up, front = L.unit(np.array([1.0, lean, 0.0])), L.unit(np.array([-lean, 1.0, 0.0])), np.array([0.0, 0.0, -1.0])
    way = np.cos(t)[:, None] * front + np.sin(t)[:, None] * up
    flip = np.array([-1.0, 1, 1])
    both = lambda c, w=way: np.stack([_section(tree, c, w), _section(tree, c * flip, w * flip)])
    c = np.array([x, y, 0.0])
    for _ in range(2):                                             # recentre la coupe
        r = both(c)
        r = _round(np.nanmean(r, 0))
        c = c + (way * r[:, None]).mean(0)
    rings, seam, down = [], None, L.step(0.3, -0.2, np.sin(t))
    for d in (0.0, *UNDER):
        o = c - a * d
        r = _round(np.nanmean(both(o), 0))
        seam = r if seam is None else seam
        r = np.minimum(r, seam + 0.001 + (1 - down) * 0.050)         # sous l'aisselle, le flanc du buste n'est plus l'emmanchure
        rings.append(o + way * r[:, None])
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
    for name in ('ys', 'row', 'axis', 'angles', 'source', 'dV'):
        if hasattr(cloth, name):
            setattr(out, name, getattr(cloth, name))
    out.hole = hole
    hole.tree = BVHTree.FromPolygons(out.P.reshape(-1, 3).astype(float).tolist(), E.grid_faces(n, k, cloth.closed).tolist())
    return out


def _even(ring, hold):
    """Le même contour fermé, ses points à égale distance ; le point hold ne bouge pas : aucune colonne
    de l'étoffe n'est trop longue pour sa place, elle ne se chiffonne pas à l'aisselle."""
    p = np.roll(ring, -hold, 0)
    p = np.concatenate([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    q = np.linspace(0, s[-1], len(ring), endpoint=False)
    return np.roll(np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1), hold, 0)


def _over(tree, c, way):
    """Où l'étoffe du buste passe, vue du point c vers way, en moyenne des deux épaules (repère de l'épaule)."""
    flip = np.array([-1.0, 1, 1])
    c = c + A.SHOULDER
    r = np.stack([_section(tree, c, way), _section(tree, c * flip, way * flip)])
    ok = np.isfinite(r).any(0)
    r[:, ~ok] = 0.0
    return np.where(ok, np.nanmean(np.where(np.isfinite(r), r, np.nan), 0), np.nan)


def sleeve(hole, build, radii, to=-0.462, ease=0.14, stretch=1.14, fabric='laine', frames=45, seed=1, slide=0.5, extra=(), soften=1, step=E.STEP, hold=2, puff=0.0, **more):
    """Manche cousue à une emmanchure, dans le repère de l'épaule. radii : du haut du bras à to ;
    puff : ampleur en plus à la tête (m), froncée dans la couture."""
    b = A.shape(build)
    s0 = A.SHOULDER
    m = len(hole.ring)
    t = np.arange(m) / m * math.tau
    ring = hole.ring - s0
    normal = L.unit(ring - (hole.c - s0))
    pit = hole.pit
    elbow = np.array([0.0, A.ELBOW[1], 0.004])
    top = np.array([-b['inset'], 0.0, 0.0])
    d = L.unit(elbow * [1, 1, 0] - top)
    foot = top + d * float((pit - top) @ d)                        # le bras, en face de l'aisselle
    wide = float(np.linalg.norm(foot - pit))
    turn = math.atan2(hole.a[1], hole.a[0]) - math.atan2(d[1], d[0])
    n_fan = max(int(round((wide + radii[0] + 0.01) * turn / step * 0.62)), 8)
    rel = ring - pit
    u0, o0, z0 = rel @ hole.up, rel @ hole.a, rel[:, 2]
    back = np.array([0.0, 0.0, 1.0])
    # contre le corps, la manche est serrée : son dessous part du creux de l'aisselle
    low = np.clip(-np.sin(t), 0, 1)
    u1, z1 = wide + radii[0] * np.sin(t) + low * max(radii[0] - wide + PIT, 0), -radii[0] * np.cos(t)
    rows = [r - s0 - normal * deep for r, deep in zip((*hole.under, hole.ring), SUNK)]
    for f in np.linspace(0, 1, n_fan + 1)[1:]:
        g = turn * f
        up = np.array([math.sin(g) * hole.a[0] + math.cos(g) * hole.up[0], math.sin(g) * hole.a[1] + math.cos(g) * hole.up[1], 0.0])
        out = np.array([up[1], -up[0], 0.0])
        k = L.step(*HEAD, f)
        # la tête de manche suit d'abord l'épaule du vêtement, puis prend la rondeur du bras
        uc, zc = (u0.mean() * (1 - f) + wide * f), z0.mean() * (1 - f)
        far = _over(hole.tree, pit + up * uc + back * zc, np.sin(t)[:, None] * up - np.cos(t)[:, None] * back)
        ok = np.isfinite(far) & (far < 0.11)
        far = np.where(ok, far, 0.0)
        on = np.where(ok, L.step(-0.35, 0.25, np.sin(t)), 0.0)      # dessous, elle va droit de la couture au bras
        round_u, round_z = u0 * (1 - f) + u1 * f, z0 * (1 - f) + z1 * f
        u2 = round_u + np.clip(uc + far * np.sin(t) - round_u, -ECART, ECART) * on
        z2 = round_z + np.clip(zc - far * np.cos(t) - round_z, -ECART, ECART) * on
        bump = 1 + puff / 0.08 * math.sin(math.pi * f) * np.clip(np.sin(t), 0, 1) ** 0.7
        u = np.maximum((u2 * (1 - k) + u1 * k) * bump, 0.002)
        z = (z2 * (1 - k) + z1 * k) * (1 + puff / 0.10 * math.sin(math.pi * f))
        rows.append(pit + up * u[:, None] + out * (o0 * max(1 - f / 0.12, 0.0))[:, None] + back * z[:, None])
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
    tight = np.maximum(r - wide + PIT, 0) * L.step(SERRE, 0.0, q)
    side = np.sin(t)[None] * r[:, None] + low[None] * tight[:, None]
    rows += list(C[:, None] + (np.cos(t)[None] * r[:, None])[..., None] * N[:, None] + side[..., None] * np.cross(T, N)[:, None])
    P0 = np.array([_even(r, m // 4) for r in rows])
    # la coupe : un tube droit dont chaque colonne garde sa vraie longueur
    seg = np.linalg.norm(np.diff(P0, axis=0), axis=2)
    seg = np.maximum(seg, 0.10 * seg.mean(1, keepdims=True))
    first = len(UNDER) + TENU * n_fan                              # l'ampleur vient peu à peu : la manche sort lisse de la couture
    grow = L.step(first, head + 0.08 / step, np.arange(len(P0)))
    k = 1 + (stretch - 1) * grow[1:]
    k[len(UNDER):head - 1] += 0.6 * puff / 0.05
    down = np.concatenate([np.zeros((1, m)), np.cumsum(seg * k[:, None], 0)])
    around = np.linalg.norm(np.diff(np.concatenate([P0, P0[:, :1]], 1), axis=1), axis=2).sum(1) / math.tau
    flat = np.cos(t)[:, None] * np.array([0, 0, -1.0]) + np.sin(t)[:, None] * np.array([1.0, 0, 0])
    R = flat[None] * (around * (1 + ease * grow))[:, None, None] - down[..., None] * np.array([0, 1.0, 0])
    W = np.zeros(P0.shape[:2])
    W[:len(UNDER) + 1] = 1.0
    fan = np.arange(1, n_fan + 1) / n_fan                          # le dessus de l'épaule et le creux de l'aisselle restent en place
    W[len(UNDER) + 1:head] = (fan[:, None] <= TENU * L.step(-0.5, 0.3, np.sin(t))) | (np.sin(t) < -0.80)
    if hold:
        W[-hold:] = 1.0
    P = E.simulate(P0, R, W, None, list(extra), True, frames, fabric, gravity=slide, seed=seed, **more)
    P = E.relax(P, soften) if soften else P
    # le dedans du bras reste devant le creux de l'aisselle, autour duquel le jeu ouvre la manche
    x, y = P[len(UNDER) + 1:, :, 0] - pit[0], P[len(UNDER) + 1:, :, 1] - pit[1]
    least = np.where(y > 0, np.minimum((PIT - y) * 0.45, CREUX), CREUX - 0.25 * np.maximum(-0.02 - y, 0))
    P[len(UNDER) + 1:, :, 0] += np.where(y < PIT, np.maximum(least - x, 0), 0)
    P, R = E.seam_on((-1, 0, 0), P0[head:], P, R)
    S, V, tour = E.lengths(R)
    out = E.Etoffe(P, S, V, tour)
    out.axis = P0.mean(1)
    out.axis[:len(UNDER) + 1] = out.axis[len(UNDER) + 1]
    out.row = lambda y: int(np.argmin(np.abs(out.axis[:, 1] - y)))
    out.seam = ring                                                # la couture, où sa maille reste fine
    out.hole = hole
    return out


def _crossings(one, two):
    """Points où deux mailles (sommets, triangles) se croisent."""
    trees = [BVHTree.FromPolygons(v.tolist(), t.tolist()) for v, t in (one, two)]
    pairs = np.array(trees[0].overlap(trees[1]), int).reshape(-1, 2)
    out = [np.zeros((0, 3))]
    for (V, T), (W, U), i, j in ((one, two, pairs[:, 0], pairs[:, 1]), (two, one, pairs[:, 1], pairs[:, 0])):
        tri, on = V[T[i]], W[U[j]]
        n = np.cross(on[:, 1] - on[:, 0], on[:, 2] - on[:, 0])
        for k in range(3):                                         # chaque arête de l'un, au travers de la face de l'autre
            p, q = tri[:, k], tri[:, (k + 1) % 3]
            a, b = ((p - on[:, 0]) * n).sum(1), ((q - on[:, 0]) * n).sum(1)
            ok = a * b < 0
            x = p[ok] + (a[ok] / (a[ok] - b[ok]))[:, None] * (q[ok] - p[ok])
            w, m = on[ok], n[ok]
            inside = np.all([(np.cross(w[:, (e + 1) % 3] - w[:, e], x - w[:, e]) * m).sum(1) > 0 for e in range(3)], 0)
            out.append(x[inside])
    return np.concatenate(out)


def _curve(t, x, sigma, m=90, wild=0.004):
    """La courbe fermée et lisse qui passe par les mesures x aux angles t, sans les plus folles."""
    g = np.arange(m) / m * math.tau
    d = np.abs((t[None] - g[:, None] + math.pi) % math.tau - math.pi)
    usual = np.array([np.median(x[np.argsort(row)[:9]]) for row in d])
    ok = np.abs(x - np.interp(t, g, usual, period=math.tau)) < wild
    w = np.exp(-(d[:, ok] / sigma) ** 2 / 2) + 1e-9 / (d[:, ok] + 1e-3) ** 2
    y = (w * x[ok]).sum(1) / w.sum(1)
    return lambda q: np.interp(q, g, y, period=math.tau)


def join(sleeve_ob, cloth):
    """Finit la couture : là où la manche sort de l'étoffe du buste, les deux s'arrêtent sur la même ligne
    régulière et y prennent le même sens. D'une étoffe à l'autre la surface est continue ; un rabat de
    chacune passe sous l'autre. La seconde manche d'un habit mi-parti suit la ligne de la première."""
    hole, shift, flip = cloth.hole, A.SHOULDER, np.array([-1.0, 1, 1])
    if hole.line is None:
        V, T = maille.triangles(sleeve_ob)
        X = []
        for ob in hole.cloths:
            v, t = maille.triangles(ob)
            X += [_crossings((v, t), (V + shift, T)), _crossings((v * flip, t[:, ::-1]), (V + shift, T))]
        X = np.concatenate(X)
        past, t, r = hole.polar(X)
        ok = (np.abs(past) < 0.012) & (np.abs(r - np.interp(t, hole.t, hole.far, period=math.tau)) < 0.015)
        if ok.sum() < 40:
            return
        hole.line = [_curve(t[ok], past[ok], 0.20), _curve(t[ok], r[ok], 0.07)]
    deep, wide = hole.line[:2]

    along = cloth.S - cloth.S[len(UNDER)]                          # ce que chaque point a parcouru d'étoffe depuis la couture

    def beyond(v):                                                 # passé la ligne ; plus loin sur la manche, tout reste
        past, t, r = hole.polar(v + shift)
        return np.maximum(past - deep(t), cloth._mean(v, along) - 0.009)
    for ob in (sleeve_ob, *hole.cloths):                           # une étoffe sans sens propre prend celui de sa maille
        if 'wn' not in ob.data.attributes:
            forme.soft(ob, 55)
            n = np.empty(len(ob.data.loops) * 3, F)
            ob.data.corner_normals.foreach_get('vector', n)
            n = n.reshape(-1, 3) @ TO_GAME.T.astype(F)
            ob.data.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', n.ravel())
    todo = [(sleeve_ob, shift, (1.0,), 1.0)]
    maille.clip(sleeve_ob, beyond)
    if len(hole.line) == 2:
        for ob in hole.cloths:
            inner = ob.name.endswith('_envers')
            maille.clip(ob, lambda v: hole.kept(v, (lambda t: deep(t) - 0.008) if inner else deep, 0.035 if inner else 0.008))
            if not inner:
                todo.append((ob, np.zeros(3), (1.0, -1.0), -1.0))
    edges = [(ob, move, s, way, *_edge(ob, move * s, s, hole)) for ob, move, sides, way in todo for s in sides]
    if len(hole.line) == 2:                                        # le sens commun de la surface, à la couture
        t, n = np.concatenate([e[-2] for e in edges]), np.concatenate([e[-1] for e in edges])
        hole.line.append([_curve(t, n[:, k], 0.10, wild=1.0) for k in range(3)])
    for ob, move, s, way, *_ in edges:
        _finish_edge(ob, move * s, s, way, hole)


def _on_line(p, s, hole, reach=0.0035):
    """Ces points (repère du modèle) sont-ils sur la couture finie du côté s ? Leur angle."""
    past, t, r = hole.polar(p * np.array([s, 1, 1]))
    return (np.abs(past - hole.line[0](t)) < reach) & (np.abs(r - hole.line[1](t)) < 0.010), t


def _edge(ob, move, s, hole):
    """Les angles des sommets du bord coupé, et le sens de la surface à chacun (côté droit)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    layer = bm.loops.layers.float_vector['wn']
    verts = list({v for e in bm.edges if e.is_boundary for v in e.verts})
    p = np.array([v.co for v in verts]).reshape(-1, 3) @ TO_GAME.T + move
    on, t = _on_line(p, s, hole)
    n = np.array([np.mean([np.array(l[layer]) for l in v.link_loops], 0) for v in verts]).reshape(-1, 3) * np.array([s, 1, 1])
    bm.free()
    return t[on], L.unit(n[on] + 1e-9)


def _finish_edge(ob, move, s, way, hole):
    """Pose le bord coupé d'une étoffe sur la couture finie, sens compris, et lui ajoute son rabat ; ce
    qui le touche suit en douceur. way : 1 pour la manche, -1 pour le buste."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    layer, uv = bm.loops.layers.float_vector['wn'], bm.loops.layers.uv.get('param')
    side = np.array([s, 1, 1])
    deep, wide, normal = hole.line
    verts = list(bm.verts)
    p = np.array([v.co for v in verts]) @ TO_GAME.T + move
    rim = {v for e in bm.edges if e.is_boundary for v in e.verts}
    on, t = _on_line(p, s, hole)
    on &= np.array([v in rim for v in verts])
    if not on.any():
        bm.free()
        return
    past, _, r = hole.polar(p * side)
    off = _curve(t[on], (wide(t) - r)[on], 0.05, wild=0.02)
    u = past - deep(t)
    near = (np.abs(u) < 0.014) & (np.abs(r - wide(t)) < 0.016) & ~on
    q = p * side
    q[near] += hole.ray(t[near]) * (off(t[near]) * np.exp(-(u[near] / 0.0055) ** 2))[:, None]
    q[on] = hole.c + hole.a * deep(t[on])[:, None] + hole.ray(t[on]) * wide(t[on])[:, None]
    ways = L.unit(np.stack([f(t) for f in normal], 1)) * side
    at = {}
    for k, v in enumerate(verts):
        if on[k] or near[k]:
            v.co = ((q[k] * side - move) @ TO_GAME).tolist()
        if on[k]:
            at[v] = k
            for l in v.link_loops:
                l[layer] = ways[k].tolist()
    under = {}
    for v, k in at.items():
        d = q[k] - hole.ray(t[k:k + 1])[0] * RABAT[0] - hole.a * RABAT[1] * way
        under[v] = bm.verts.new(((d * side - move) @ TO_GAME).tolist())
    for e in [e for e in bm.edges if e.is_boundary and e.verts[0] in at and e.verts[1] in at]:
        l = e.link_loops[0]
        a, b = l.vert, l.link_loop_next.vert
        for corner in ((b, a, under[a]), (b, under[a], under[b])):
            f = bm.faces.new(corner)
            f.material_index, f.smooth = l.face.material_index, True
            for m in f.loops:
                base = m.vert if m.vert in at else (a if m.vert is under[a] else b)
                m[layer] = ways[at[base]].tolist()
                if uv:
                    m[uv].uv = (l if base is a else l.link_loop_next)[uv].uv
    bm.to_mesh(ob.data)
    bm.free()


def one_tone(seams, color, P, owner, names, band=(0.003, 0.018), fade=0.024, same=0.24):
    """De part et d'autre d'une couture finie, l'étoffe prend la même teinte : ni taches ni usure ne s'y
    arrêtent net. seams : [(emmanchure, noms des objets du buste, {nom d'une manche : son côté})] ;
    color est corrigée sur place. Deux étoffes de couleurs différentes (de plus de same) gardent la leur."""
    index = {name: k for k, name in enumerate(names)}
    for hole, cloths, sleeves in seams:
        parts = []                                                 # (points peints, avancée, angle, côté, manche ?)
        for name, move, sides, way in [(n, A.SHOULDER, (s,), 1.0) for n, s in sleeves.items()] + [(n, np.zeros(3), (1, -1), -1.0) for n in cloths]:
            m = np.nonzero(owner == index.get(name, -1))[0]
            for s in sides:
                past, t, r = hole.polar(P[m].astype(float) * np.array([s, 1, 1]) + move)
                u = (past - hole.line[0](t)) * way
                on = (u > -0.002) & (u < fade * 2.5) & (np.abs(r - hole.line[1](t)) < 0.020 + 0.7 * np.abs(u)) & (past * way > -0.02)
                if on.any():
                    parts.append((m[on], u[on], t[on], s, way > 0))
        tones = []
        for m, u, t, s, _ in parts:
            k = np.nonzero((u > band[0]) & (u < band[1]))[0]
            k = k[::max(len(k) // 4000, 1)]
            tones.append([_curve(t[k], np.log(np.maximum(color[m[k], c], 2.0)).astype(float), 0.30, m=48, wild=9.0) for c in range(3)] if len(k) > 60 else None)
        g = np.linspace(0, math.tau, 48, endpoint=False)
        value = [None if tone is None else np.stack([f(g) for f in tone]) for tone in tones]
        for s in ({1, -1} if len(sleeves) > 1 else {0}):           # une manche pour les deux bras : une seule teinte pour les deux côtés
            here = [k for k, p in enumerate(parts) if value[k] is not None and (s == 0 or p[3] == s)]
            arm, body = [k for k in here if parts[k][4]], [k for k in here if not parts[k][4]]
            if not arm or not body:
                continue
            one, two = np.mean([value[k] for k in arm], 0), np.mean([value[k] for k in body], 0)
            if np.abs((one - two).mean(1)).max() > same:
                continue
            for k in here:
                m, u, t = parts[k][:3]
                gain = np.stack([np.interp(t, g, row, period=math.tau) for row in np.clip((one + two) / 2 - value[k], -0.35, 0.35)], 1)
                color[m] *= np.exp(gain * np.exp(-(np.maximum(u, 0) / fade) ** 2)[:, None]).astype(color.dtype)


def sunk(ob, hole, depth=0.0):
    """Passé la couture (depth), l'étoffe du buste plonge en pente douce sous la manche, dont le haut fait
    de même dessous : les deux se croisent, sans jour ni marche, d'où qu'on regarde."""
    v = L.points(ob).astype(float)
    for s in (np.array([1.0, 1, 1]), np.array([-1.0, 1, 1])):
        w = v * s - hole.c
        past = w @ hole.a - depth
        w = w - (w @ hole.a)[:, None] * hole.a
        far = np.interp(np.arctan2(w @ hole.up, w @ hole.front) % math.tau, hole.t, hole.far, period=math.tau)
        r = np.linalg.norm(w, axis=1)
        on = (past > 0) & (past < 0.03) & (r < far + 0.035)
        v[on] -= (w[on] / np.maximum(r[on], 1e-6)[:, None] * (past[on] * PLONGE[1])[:, None]) * s
    L.set_points(ob, v)


def turned_in(ob, hole, depth=0.0, deep=0.010):
    """Le bord d'une étoffe coupée à l'emmanchure (passé depth) rentre vers l'intérieur, de deep : aucun
    jour entre elle et la manche, même de biais."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    edge = []
    for e in bm.edges:
        if e.is_boundary:
            v = np.array([e.verts[0].co, e.verts[1].co]) @ TO_GAME.T
            w = v * np.where(v[:, :1] > 0, [1.0, 1, 1], [-1.0, 1, 1]) - hole.c
            if np.abs(w @ hole.a - depth).max() < 0.012 and np.linalg.norm(w, axis=1).max() < hole.far.max() + 0.02:
                edge.append(e)
    if edge:
        made = bmesh.ops.extrude_edge_only(bm, edges=edge)['geom']
        for v in made:
            if isinstance(v, bmesh.types.BMVert):
                p = np.array(v.co) @ TO_GAME.T
                s = np.array([1.0 if p[0] > 0 else -1.0, 1, 1])
                w = p * s - hole.c
                w = w - (w @ hole.a) * hole.a
                p = p - (L.unit(w) * deep + hole.a * 0.0015) * s
                v.co = (p @ TO_GAME).tolist()
    bm.to_mesh(ob.data)
    bm.free()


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
