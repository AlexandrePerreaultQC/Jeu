"""Coupe et réparation des mailles des habitants."""
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree

import opus_lib as L

F = np.float32


def clip(ob, value, snap=0.12):
    """Coupe net une maille là où value(points) passe sous zéro : l'arête suit la ligne au lieu de
    laisser des dents. snap : un sommet presque sur la ligne y est posé (part de l'arête)."""
    d = np.asarray(value(L.points(ob)), float)
    if not (d < 0).any():
        return ob
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    side = {v: float(d[v.index]) for v in bm.verts}
    for e in list(bm.edges):                                       # sommets déjà sur la ligne
        a, b = e.verts
        if side[a] * side[b] < 0:
            t = side[a] / (side[a] - side[b])
            if t < snap:
                side[a] = 0.0
            elif t > 1 - snap:
                side[b] = 0.0
    for e in list(bm.edges):
        a, b = e.verts
        if side[a] * side[b] < 0:
            _, v = bmesh.utils.edge_split(e, a, side[a] / (side[a] - side[b]))
            side[v] = 0.0
    on = [v for v in bm.verts if side[v] == 0.0]
    bmesh.ops.connect_verts(bm, verts=on, check_degenerate=False)
    gone = [f for f in bm.faces if min(side[v] for v in f.verts) < 0]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    many = [f for f in bm.faces if len(f.verts) > 3]
    if many:
        bmesh.ops.triangulate(bm, faces=many)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def triangles(ob):
    """(sommets, triangles) d'une maille, dans le repère du jeu."""
    me = ob.data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    return L.points(ob).astype(float), t.reshape(-1, 3)


def follow(ob, was):
    """Les normales d'une maille dont on a déplacé des sommets (was : leur place d'avant) tournent avec
    sa surface : sinon la lumière dessine encore l'ancienne forme."""
    if 'wn' not in ob.data.attributes:
        return
    now, tri = triangles(ob)
    ways = []
    for v in (np.asarray(was, float), now):
        n = np.zeros((len(v), 3))
        side = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        for k in range(3):
            np.add.at(n, tri[:, k], side)
        ways.append(L.unit(n))
    turn = ways[1] - ways[0]
    if not np.any(np.abs(turn) > 1e-5):
        return
    layer = ob.data.attributes['wn'].data
    n, own = np.empty(len(ob.data.loops) * 3, F), np.empty(len(ob.data.loops), np.int32)
    layer.foreach_get('vector', n)
    ob.data.loops.foreach_get('vertex_index', own)
    layer.foreach_set('vector', L.unit(n.reshape(-1, 3) + turn[own]).astype(F).ravel())


# Où l'on compare deux mailles : à leurs sommets, au milieu des arêtes et des faces.
SPOTS = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0.5, 0.5, 0], [0, 0.5, 0.5], [0.5, 0, 0.5], [1 / 3, 1 / 3, 1 / 3]])


def _spots(V, T):
    """Ces points pour chaque triangle, et le sens de sa face."""
    at = np.einsum('sk,tkd->tsd', SPOTS, V[T]).reshape(-1, 3)
    way = L.unit(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) + 1e-15)
    return at, np.repeat(way, len(SPOTS), 0)


def _above(points, ways, tree, far, border):
    """Pour chaque point : de combien il est au-dessus de la maille la plus proche (nan s'il n'est pas en
    face d'elle, s'il lui tourne le dos ou à plus de far), le sens de celle-ci et son triangle."""
    up, way, tri = np.full(len(points), np.nan), np.zeros((len(points), 3)), np.zeros(len(points), int)
    for i, p in enumerate(points.tolist()):
        at, n, k, _ = tree.find_nearest(p, far)
        if at is None:
            continue
        o = np.array(p) - np.array(at)
        n = np.array(n)
        s = float(o @ n)
        if n @ ways[i] > 0.3 and np.linalg.norm(o - s * n) < border:      # passé le bord, il n'est plus dessous
            up[i], way[i], tri[i] = s, n, k
    return up, way, tri


def settle(under, over, gap=0.0012, far=0.016, keep=None, times=4, border=0.0006):
    """Une étoffe portée dessous (under) ne ressort nulle part de ce qui la couvre (over : des objets, ou
    leurs triangles) : là où un triangle de l'une passe au travers d'un triangle de l'autre, elle
    s'enfonce. keep(points) > 0 : laissé tel quel. Rend le nombre de passages réparés."""
    parts = [p for p in (ob if isinstance(ob, tuple) else triangles(ob) for ob in over) if len(p[1])]
    if not parts or not len(under.data.polygons):
        return 0
    first = np.cumsum([0] + [len(v) for v, _ in parts])
    Vo = np.concatenate([v for v, _ in parts])
    To = np.concatenate([t + a for (_, t), a in zip(parts, first)])
    V, T = triangles(under)
    lo, hi = V.min(0) - far, V.max(0) + far
    To = To[((Vo[To] > lo) & (Vo[To] < hi)).all(2).any(1)]
    if not len(To):
        return 0
    cover = BVHTree.FromPolygons(Vo.tolist(), To.tolist())
    So, No = _spots(Vo, To)
    held = np.asarray(keep(V)) > 0 if keep is not None else np.zeros(len(V), bool)
    mended = 0
    for _ in range(times):
        push = np.zeros((len(V), 3))
        deep = np.zeros(len(V))

        def ask(who, how, way):                                    # le plus grand déplacement demandé l'emporte
            for k in range(3):
                more = np.nonzero(how > deep[who[:, k]])[0]
                order = more[np.argsort(how[more])]
                deep[who[order, k]] = how[order]
                push[who[order, k]] = way[order] * how[order, None]
        up, way, _ = _above(*_spots(V, T), cover, far, border)     # ses points, face à ce qui la couvre
        bad = np.nonzero(up > -gap * 0.5)[0]
        if len(bad):
            t, s = np.divmod(bad, len(SPOTS))
            who = np.where(SPOTS[s] > 0, T[t], T[t][np.arange(len(t)), SPOTS[s].argmax(1)][:, None])
            ask(who, up[bad] + gap, -way[bad])
        mine = BVHTree.FromPolygons(V.tolist(), T.tolist())        # les points de ce qui la couvre, face à elle
        up, way, tri = _above(So, No, mine, far, border)
        low = np.nonzero(up < gap * 0.5)[0]
        if len(low):
            ask(T[tri[low]], gap - up[low], -way[low])
        push[held] = 0
        if not push.any():
            break
        mended += len(bad) + len(low)
        V = V + push
    if mended:
        L.set_points(under, V.astype(F))
    return mended


def hemmed(obs, hems, linings=()):
    """Ces mailles restent sous leurs ourlets, même allégées ; leur envers (dans obs ou linings) les suit,
    pour ne ressortir nulle part. Rend les ourlets."""
    linings = [ob for ob in (*obs, *linings) if ob.name.endswith('_envers')]
    for ob in obs:
        if ob in linings:
            continue
        was = L.points(ob).astype(float)
        if not settle(ob, hems, 0.0004, 0.006):
            continue
        moved, tree = L.points(ob) - was, cKDTree(was)
        for low in linings:
            v = L.points(low).astype(float)
            d, i = tree.query(v, distance_upper_bound=0.007)
            near = np.isfinite(d)
            v[near] += moved[i[near]]
            L.set_points(low, v)
    return hems


def room(points, ways, most, tree, share=0.42):
    """Épaisseur possible sous chaque point : most, ou moins dans un pli si étroit que l'envers d'un
    côté ressortirait de l'autre. ways : sens du dehors ; tree : la maille elle-même."""
    out = np.full(len(points), float(most))
    for i, (p, n) in enumerate(zip(np.asarray(points, float), np.asarray(ways, float))):
        got = tree.ray_cast((p - n * 4e-4).tolist(), (-n).tolist(), most / share)
        if got[0] is not None:
            out[i] = min(out[i], got[3] * share)
    return out


def facing(ob, least=0.35, small=12e-6):
    """Une normale lissée ne tourne jamais le dos à sa face : sur une arête vive (bord d'étoffe),
    elle rejoint celle de la face, sinon le triangle paraît noir. Les éclats minuscules d'une
    surface lisse, eux, gardent la normale de leurs voisins : on ne les voit pas."""
    me = ob.data
    nl, nf = len(me.loops), len(me.polygons)
    n, f = np.empty(nl * 3, F), np.empty(nf * 3, F)
    size, area = np.empty(nf, np.int32), np.empty(nf, F)
    me.attributes['wn'].data.foreach_get('vector', n)
    me.polygons.foreach_get('normal', f)
    me.polygons.foreach_get('loop_total', size)
    me.polygons.foreach_get('area', area)
    n, f = n.reshape(-1, 3), f.reshape(-1, 3)
    face = np.repeat(np.arange(nf), size)
    mean = np.zeros((nf, 3))
    np.add.at(mean, face, n)
    together = np.linalg.norm(mean, axis=1) / size > 0.92           # ses coins regardent du même côté
    f = np.stack([f[:, 0], f[:, 2], -f[:, 1]], 1)[face]
    if ob.get('miroir'):                                           # ses faces sont encore à l'envers
        f = -f
    d = (n * f).sum(1)
    bad = (d < least) & ~(together & (area < small))[face]
    if bad.any():
        n[bad] = L.unit(f[bad] + (n[bad] - f[bad]) * L.step(0.0, least, d[bad])[:, None])
        me.attributes['wn'].data.foreach_set('vector', n.ravel())


def _fit(co, field, e):
    """Accord entre des faces (n, 3 sommets, 3, repère du jeu) et le vrai sens du volume, en leur centre."""
    way = np.cross(co[:, 1] - co[:, 0], co[:, 2] - co[:, 0])
    size = np.linalg.norm(way, axis=1)
    fit = (way * field.normal(co.mean(1).astype(F), e)).sum(1) / np.maximum(size, 1e-12)
    return np.where(size < 1e-9, -1.0, fit)


def flatten(ob, field, least=0.80, e=0.003, times=5):
    """L'allègement laisse des éclats dressés dans la surface, que le soleil du jeu dessine en petits
    triangles sombres. Pour chacun : tourner une arête, ou fondre la plus courte, si tout le
    voisinage y gagne."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    game = lambda v: np.array((v.co.x, v.co.z, -v.co.y))
    fixed = 0
    for _ in range(times):
        faces = list(bm.faces)
        co = np.array([[tuple(game(v)) for v in f.verts] for f in faces])
        fit = _fit(co, field, e)
        bad = np.nonzero(fit < least)[0]
        if len(bad) == 0:
            break
        done, start = set(), fixed
        for i in bad[np.argsort(fit[bad])]:
            f = faces[i]
            if not f.is_valid or any(v in done for v in f.verts):
                continue
            ways = []                                              # (note du pire triangle, geste, arête)
            for edge in f.edges:
                if len(edge.link_faces) != 2:
                    continue
                g = [q for q in edge.link_faces if q != f][0]
                a, b = edge.verts
                c, d = [v for v in f.verts if v not in (a, b)][0], [v for v in g.verts if v not in (a, b)][0]
                order = [l.vert for l in f.loops]
                if order[(order.index(a) + 1) % 3] != b:
                    a, b = b, a
                pa, pb, pc, pd = (game(v) for v in (a, b, c, d))
                if not any(d in (q.verts[0], q.verts[1]) for q in c.link_edges):
                    ways.append((_fit(np.array([[pa, pd, pc], [pd, pb, pc]]), field, e).min(), 'tourner', edge))
                around = [q for q in {*a.link_faces, *b.link_faces} if q not in (f, g)]
                if edge.calc_length() < 0.006 and around and not (a.is_boundary or b.is_boundary):
                    mid = (pa + pb) / 2
                    mid = mid - field.normal(mid[None].astype(F), e)[0] * float(field.value(mid[None].astype(F))[0])
                    tri = np.array([[mid if v in (a, b) else game(v) for v in (l.vert for l in q.loops)] for q in around])
                    ways.append((_fit(tri, field, e).min(), 'fondre', (edge, mid)))
            if not ways:
                continue
            note, act, what = max(ways, key=lambda w: w[0])
            if note < fit[i] + 0.10:
                continue
            done.update(f.verts)
            if act == 'tourner':
                bmesh.utils.edge_rotate(what, False)
            else:
                edge, mid = what
                bmesh.ops.pointmerge(bm, verts=list(edge.verts), merge_co=(mid[0], -mid[2], mid[1]))
            fixed += 1
        if fixed == start:
            break
    bmesh.ops.dissolve_degenerate(bm, dist=0.0002, edges=bm.edges)
    many = [f for f in bm.faces if len(f.verts) > 3]
    if many:
        bmesh.ops.triangulate(bm, faces=many)
    bm.to_mesh(me)
    bm.free()
    if 'wn' in me.attributes:
        me.attributes.remove(me.attributes['wn'])
        L.own_normals(ob, field)
    return fixed
