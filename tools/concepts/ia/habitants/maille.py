"""Coupe et réparation des mailles des habitants."""
import bmesh
import numpy as np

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
