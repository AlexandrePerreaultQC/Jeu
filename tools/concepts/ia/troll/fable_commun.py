"""Socle commun des trois trolls de Fable (fable_1, fable_2, fable_3).

Trois parties :
  1. outils de forme et de peinture : repères, fusion par étapes, sculpteur de plis, relief gardé
     pour la peinture (les rides restent dans l'image après l'allègement), dépliage des peaux en
     grandes plaques, recettes et motifs de peinture en plus de ceux du peintre ;
  2. anatomie du troll, réglée par un dictionnaire « p » : torse, tête (arcades, paupières, narines,
     lèvres, oreilles), bras au poing fermé sur le manche, jambe à trois orteils ;
  3. équipement et pousses qui épousent le corps : mousse, champignons, mèches, cordes, pans de
     jupe, chaînes, fers, ardoises, lanternes, cristaux, filet, balanes, étoile de mer, crête.

Cotes du jeu : y en haut, -z devant, mètres. Rien ici ne modifie kit.py ni painter.py : le module
ajoute des recettes (painter.KINDS), enveloppe painter.apply_mark pour ses motifs, et enveloppe
painter._unwrap pour redéplier les peaux et donner plus de points d'image à la tête."""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import forme
import kit
import painter

V = Vector
SHOULDER = V((0.52, 1.35, 0.0))   # pivot du bras droit (boss_view.gd, SHAPES.troll)
HIP = V((0.22, 0.70, 0.0))        # pivot de la jambe droite
GRIP = V((0.0, -0.72, 0.0))       # prise de la massue, dans le repère du bras
WRIST = 0.5                       # inclinaison de l'arme au repos (boss_gestures.gd, REST.wrist)
EYE = V((0.078, 0.026, -0.168))   # œil droit, dans le repère de la tête
LAY = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # armes.py : debout (+y) -> couchée (-z)


# --- Repères et formes ----------------------------------------------------------

class Frame:
    """Repère local (tête) : origine, bascule autour de x (négatif : penché vers l'avant), échelle."""

    def __init__(self, origin, pitch=0.0, scale=1.0):
        self.origin = V(origin)
        self.scale = scale
        self.matrix = Matrix.Rotation(pitch, 3, 'X') * scale
        self.blender = Matrix.Translation(forme.vec(self.origin)) @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Scale(scale, 4)

    def p(self, v):
        return self.origin + self.matrix @ V(v)

    def d(self, v):
        return (self.matrix @ V(v)).normalized()

    def ball(self, at, r, turn=(0, 0, 0), detail=3):
        ob = forme.ball(at, r, turn, detail)
        ob.data.transform(self.blender)
        return ob

    def pts(self, points):
        return [self.p(q) for q in points]

    def tube(self, points, radii, sides=10, flat=1.0, n=None):
        pts = kit.curve(self.pts(points), n) if n else self.pts(points)
        rs = [r * self.scale for r in radii] if isinstance(radii, (list, tuple)) else radii * self.scale
        return tube_ob(pts, rs, sides, flat)


def tube_ob(points, radii, sides=10, flat=1.0, n=None):
    """Tube fermé (objet) pour le fondre dans une peau."""
    batch = kit.Batch()
    pts = kit.curve(points, n) if n else [V(q) for q in points]
    kit.tube(batch, 'argile', pts, radii, sides, flat)
    return batch.objects('t')[0]


def shell(points, widths, wdir, thick=0.014, cup=0.3, n=16, m=9):
    """Coque mince (oreille, nageoire, lame de champignon) : le long des points, large de widths
    (réparties), creuse du côté de sa normale. Rend un objet fermé."""
    path = kit.curve(points, n)
    ws = kit._radii(list(widths), n)
    verts, faces = [], []
    ring = 2 * m - 2
    for i, c in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        w = V(wdir) - t * V(wdir).dot(t)
        w.normalize()
        nrm = t.cross(w)
        half = max(ws[i], 0.002) / 2
        row = []
        for j in range(m):
            u = -1 + 2 * j / (m - 1)
            row.append(c + w * u * half - nrm * cup * half * (1 - u * u) + nrm * 0.5 * thick * math.sqrt(max(1 - u * u, 0.0)))
        for j in range(m - 2, 0, -1):
            u = -1 + 2 * j / (m - 1)
            row.append(c + w * u * half - nrm * cup * half * (1 - u * u) - nrm * 0.5 * thick * math.sqrt(max(1 - u * u, 0.0)) - nrm * thick * 0.5)
        verts += row
    for i in range(n - 1):
        for k in range(ring):
            l = (k + 1) % ring
            faces.append((i * ring + k, i * ring + l, (i + 1) * ring + l, (i + 1) * ring + k))
    faces += [tuple(range(ring)), tuple((n - 1) * ring + k for k in range(ring))]
    return kit.build('coque', verts, faces, 'argile')


def limb(rings, count=30, seg=28):
    """Membre lisse : sections elliptiques [y, rx, rz, x, z] interpolées le long de y."""
    pts = kit.curve([V((r[0], r[1], r[2])) for r in rings], count)
    off = kit.curve([V((r[3], r[4], 0.0)) for r in rings], count)
    rows = sorted(([a.x, max(a.y, 0.004), max(a.z, 0.004), b.x, b.y] for a, b in zip(pts, off)), key=lambda r: r[0])
    return forme.loft(rows, seg)


def fuse(obs, name, voxel, smooth=2, cut=(), solver='MANIFOLD'):
    """Comme kit.remesh, mais les creux sont réunis en un seul volume propre et retirés d'un coup."""
    ob = forme.join(list(obs), name)
    forme.apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    if cut:
        cutter = forme.join(list(cut), 'creux')
        forme.apply(cutter, 'REMESH', mode='VOXEL', voxel_size=min(voxel, 0.004) * 0.75)
        forme.only(ob)
        m = ob.modifiers.new('m', 'BOOLEAN')
        m.operation, m.object, m.solver = 'DIFFERENCE', cutter, solver
        bpy.ops.object.modifier_apply(modifier='m')
        bpy.data.objects.remove(cutter)
        forme.apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    if smooth:
        forme.apply(ob, 'SMOOTH', factor=0.5, iterations=smooth)
    return ob


# --- Sculpture --------------------------------------------------------------------

class Sculptor:
    """Sillons, bourrelets et bosses sur une peau fondue, à partir de lignes collées à la surface."""

    def __init__(self, ob):
        self.ob = ob
        self.surf = kit.Surface(ob)

    def near(self, points, n=24):
        return self.surf.line(points, n)

    def front(self, xy, n=24):
        return [self.surf.front(q.x, q.y) for q in kit.curve([V((x, y, 0)) for x, y in xy], n)]

    def back(self, xy, n=24):
        return [self.surf.back(q.x, q.y) for q in kit.curve([V((x, y, 0)) for x, y in xy], n)]

    def ring(self, y, start, end, n=24, tilt=0.0, center=(0, 0)):
        return self.surf.ring(y, n, center, tilt, start, end)

    def crease(self, line, width, depth, rim=0.0, taper=0.85, wobble=0.25, seed=0):
        """Pli : sillon qui s'efface aux deux bouts, de largeur irrégulière, bourrelets sur les bords (rim)."""
        g, n = kit.coords(self.ob), kit.normals(self.ob)
        d, along = kit.seg_dist(g, line)
        length = sum((V(b) - V(a)).length for a, b in zip(line, line[1:]))
        u = np.clip(along / max(length, 1e-6), 0, 1)
        fade = 1.0 - taper * np.abs(u * 2 - 1) ** 2.5
        wide = width * (1.0 + (painter.fbm(g, 40, 2, seed + 3) - 0.5) * 2 * wobble) * (0.55 + 0.45 * fade)
        w = np.clip(1 - (d / wide) ** 2, 0, 1) ** 2
        g -= n * (depth * fade * w)[:, None]
        if rim:
            r = np.exp(-(((d - wide * 1.15) / (wide * 0.5)) ** 2))
            g += n * (rim * fade * r * (d < 3.5 * wide))[:, None]
        kit.set_coords(self.ob, g)

    def ridge(self, line, width, height, taper=0.7):
        """Veine, tendon, bourrelet : relief le long de la ligne."""
        self.crease(line, width, -height, 0.0, taper, 0.2)

    def bumps(self, spots):
        kit.bumps(self.ob, spots)

    def mirror(self, line):
        return [V((-q.x, q.y, q.z)) for q in line]


def hide_cells(ob, scale, depth, seed=3, mask=None, warp=0.05):
    """Cuir épais : la peau se creuse le long de cellules irrégulières (comme un éléphant)."""
    g, n = kit.coords(ob), kit.normals(ob)
    q = g + (np.stack([painter.fbm(g, 7, 2, seed), painter.fbm(g, 7, 2, seed + 5), painter.fbm(g, 7, 2, seed + 9)], 1) - 0.5) * warp
    d1, d2, _ = painter.voronoi(q, scale, seed)
    push = -depth * painter.smooth(0.16, 0.0, d2 - d1)
    if mask is not None:
        push = push * mask(g, n)
    g += n * push[:, None]
    kit.set_coords(ob, g)


def wrinkle_band(ob, center, radius, axis, count, depth, seed=1, squash=(1, 1, 1)):
    """Rides serrées en travers d'un axe (coude, genou, cheville) : ondes un peu tordues."""
    g, n = kit.coords(ob), kit.normals(ob)
    c = np.asarray(tuple(center), np.float32)
    d = np.linalg.norm((g - c) / np.asarray(squash, np.float32), axis=1)
    w = np.clip(1 - (d / radius) ** 2, 0, 1) ** 1.5
    a = np.asarray(tuple(V(axis).normalized()), np.float32)
    t = (g - c) @ a + (painter.fbm(g, 9, 3, seed) - 0.5) * radius * 0.55
    wave = np.sin(t / radius * math.pi * count)
    wave = np.sign(wave) * np.abs(wave) ** 0.6
    g += n * (depth * w * (wave - 0.3))[:, None]
    kit.set_coords(ob, g)


def lumps(ob, scale, amp, seed=2, mask=None):
    """Bosses molles : bruit le long des normales, avec un masque."""
    g, n = kit.coords(ob), kit.normals(ob)
    push = (painter.fbm(g, scale, 3, seed) - 0.5) * 2 * amp
    if mask is not None:
        push = push * mask(g, n)
    g += n * push[:, None]
    kit.set_coords(ob, g)


def scatter_warts(ob, surf, centers, count, spread, size, seed=1, height=0.55):
    """Verrues : petites bosses rondes semées autour de centres, de tailles variées."""
    rnd = random.Random(seed)
    spots = []
    for _ in range(count):
        c = V(rnd.choice(centers))
        p = c + V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * spread
        q, _ = surf.near(p)
        r = size * rnd.uniform(0.55, 1.5)
        spots.append((q, r, r * height))
    kit.bumps(ob, spots)
    return spots


# --- Relief : la sculpture fine, gardée pour la peinture -------------------------------

class Relief:
    """Mémoire de la peau sculptée avant son allègement : creux (fins et larges) et normales.
    La peinture les relit par le point le plus proche : les rides restent dans l'image même si
    les triangles ne les portent plus."""

    def __init__(self, ob, fine=4, broad=28):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        self.tree = BVHTree.FromBMesh(bm)
        me = bpy.data.meshes.new('relief')
        bm.to_mesh(me)
        bm.free()
        n = len(me.vertices)
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get('co', co)
        self.co = co.reshape(n, 3)
        no = np.empty(n * 3, np.float32)
        me.vertex_normals.foreach_get('vector', no)
        self.no = no.reshape(n, 3)
        tris = np.empty(len(me.polygons) * 3, np.int32)
        me.polygons.foreach_get('vertices', tris)
        self.tris = tris.reshape(-1, 3)
        tmp = bpy.data.objects.new('relief', me)
        bpy.context.collection.objects.link(tmp)
        self.fine = self._cavity(tmp, fine)
        self.broad = self._cavity(tmp, broad - fine)
        bpy.data.objects.remove(tmp)
        bpy.data.meshes.remove(me)

    def _cavity(self, tmp, iterations):
        forme.apply(tmp, 'SMOOTH', factor=0.5, iterations=iterations)
        n = len(self.co)
        co = np.empty(n * 3, np.float32)
        tmp.data.vertices.foreach_get('co', co)
        return ((co.reshape(n, 3) - self.co) * self.no).sum(1)

    def sample(self, P):
        """P : points (n, 3) du jeu -> (creux fin, creux large, normale sculptée), creux en mètres."""
        key = (len(P), float(P[0, 0]), float(P[-1, 2]), float(P[len(P) // 2, 1]))
        if getattr(self, '_key', None) == key:
            return self._last
        find = self.tree.find_nearest
        hits = [find((x, -z, y)) for x, y, z in P.tolist()]
        idx = np.fromiter((h[2] if h[2] is not None else 0 for h in hits), np.int64, len(hits))
        at = np.array([tuple(h[0]) if h[0] is not None else (0.0, 0.0, 0.0) for h in hits], np.float32)
        tri = self.tris[idx]
        a, b, c = self.co[tri[:, 0]], self.co[tri[:, 1]], self.co[tri[:, 2]]
        v0, v1, v2 = b - a, c - a, at - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01 + 1e-20
        w1 = np.clip((d11 * d20 - d01 * d21) / den, 0, 1)
        w2 = np.clip((d00 * d21 - d01 * d20) / den, 0, 1)
        w0 = np.clip(1 - w1 - w2, 0, 1)
        W = np.stack([w0, w1, w2], 1)
        W /= W.sum(1, keepdims=True) + 1e-9
        fine = (self.fine[tri] * W).sum(1)
        broad = (self.broad[tri] * W).sum(1)
        nb = (self.no[tri] * W[:, :, None]).sum(1)
        nb /= np.linalg.norm(nb, axis=1, keepdims=True) + 1e-9
        self._key, self._last = key, (fine, broad, np.stack([nb[:, 0], nb[:, 2], -nb[:, 1]], 1))
        return self._last


LIGHT = np.array([0.22, 0.86, -0.46], np.float32) / np.linalg.norm([0.22, 0.86, -0.46])


def relief_shade(r, c, P, N):
    """Creux sombres et teintés, crêtes claires, et un peu de lumière du dessus sur le modelé."""
    rel = r.get('relief')
    if rel is None:
        return c
    fine, broad, nh = rel.sample(P)
    k = r.get('relief_gain', 1.0)
    cf = np.clip(fine / 0.0022, -1.2, 1.6)
    cb = np.clip(broad / 0.010, -1.0, 1.4)
    deep = np.clip(np.maximum(cf, 0) * 0.34 * k + np.maximum(cb, 0) * 0.20 * k, 0, 0.8)
    c = painter.mix(c, np.asarray(r.get('crease', (40, 30, 26)), np.float32), deep)
    c = c * (1.0 + (np.maximum(-cf, 0) * 0.17 + np.maximum(-cb, 0) * 0.07) * k)[:, None]
    lit = (nh * LIGHT).sum(1) - (N * LIGHT).sum(1)
    return c * (1.0 + np.clip(lit, -0.7, 0.7) * 0.42 * k)[:, None]


def troll_skin(r, P, N, G):
    """Peau de troll : marbrures, grandes zones (dos sombre, ventre clair), taches, veinules,
    pores, puis le relief sculpté."""
    s = r.get('seed', 0)
    f = painter.fbm(P, r.get('scale', 5.0), 4, s)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.30, 0.70, f))
    if 'back' in r:   # le dos et le dessus tirent vers une autre teinte
        w = painter.smooth(-0.15, 0.75, N[:, 2] * 0.8 + N[:, 1] * 0.5 + (painter.fbm(P, 3, 3, s + 31) - 0.5) * 0.9)
        c = painter.mix(c, np.asarray(r['back'], np.float32) * (0.82 + 0.36 * f)[:, None], w * r.get('back_amount', 0.75))
    if 'belly' in r:
        y0, y1, color = r['belly']
        w = painter.smooth(y1, y0, P[:, 1] + (painter.fbm(P, 6, 2, s + 33) - 0.5) * 0.12) * painter.smooth(-0.05, 0.75, -N[:, 2])
        c = painter.mix(c, color, w * 0.8)
    # marbrures moyennes
    c = painter.mix(c, c * 0.74, painter.smooth(0.52, 0.72, painter.fbm(P, 17, 3, s + 1)) * 0.75)
    c = painter.mix(c, c * 1.16, painter.smooth(0.58, 0.80, painter.fbm(P, 23, 3, s + 2)) * 0.6)
    # taches de vieillesse, en semis
    d1, _, ident = painter.voronoi(P, r.get('spots', 24), s + 3)
    spot = painter.smooth(0.36, 0.14, d1) * (ident > 1.0 - r.get('spot_amount', 0.16))
    c = painter.mix(c, np.asarray(r.get('spot', (52, 44, 34)), np.float32), spot * 0.55)
    # veinules et craquelures fines : bords de cellules
    q = P + (np.stack([painter.vnoise(P * 21, s + 4), painter.vnoise(P * 21, s + 5), painter.vnoise(P * 21, s + 6)], 1) - 0.5) * 0.03
    d1, d2, ident = painter.voronoi(q, r.get('cells', 46), s + 7)
    edge = painter.smooth(0.10, 0.0, d2 - d1)
    c = c * (1.0 - r.get('cell_dark', 0.22) * edge)[:, None]
    c = c * (0.93 + 0.14 * ident)[:, None]
    # pores et grain
    d1, _, _ = painter.voronoi(P, 110, s + 8)
    c = c * (1.0 - 0.10 * painter.smooth(0.30, 0.08, d1))[:, None]
    c = c * (1.0 + (painter.vnoise(P * 190, s + 9) - 0.5) * 0.13)[:, None]
    return relief_shade(r, c, P, N)


def leather_relief(r, P, N, G):
    return relief_shade(r, painter.leather(r, P, N, G), P, N)


def stone_relief(r, P, N, G):
    return relief_shade(r, painter.stone(r, P, N, G), P, N)


def wood_relief(r, P, N, G):
    return relief_shade(r, painter.wood(r, P, N, G), P, N)


def bone_relief(r, P, N, G):
    return relief_shade(r, painter.bone(r, P, N, G), P, N)


def eye_ball(r, P, N, G):
    """Œil (palette, le long de grad) : pupille, iris qui luit, cerne, blanc sale."""
    pupil = np.asarray(r.get('pupil', (10, 8, 6)), np.float32)
    c = painter.mix(r['iris'], r.get('iris2', r['iris']), painter.smooth(r.get('p', 0.10), r.get('i', 0.27), G))
    c = painter.mix(np.tile(pupil, (len(G), 1)), c, painter.smooth(r.get('p', 0.10) - 0.012, r.get('p', 0.10) + 0.012, G))
    c = painter.mix(c, r.get('ring', (30, 18, 8)), painter.smooth(r.get('i', 0.27) - 0.035, r.get('i', 0.27), G))
    return painter.mix(c, r.get('white', (86, 70, 50)), painter.smooth(r.get('i', 0.27), r.get('i', 0.27) + 0.02, G))


for _f in (troll_skin, leather_relief, stone_relief, wood_relief, bone_relief, eye_ball):
    painter.KINDS[_f.__name__] = _f
painter.NO_AO = tuple(painter.NO_AO) + ('eye_ball',)


# --- Allègement et dépliage ------------------------------------------------------------

def lighten(ob, tris, keep=(), factor=1.0):
    """Allège à tris triangles en gardant plus de matière dans les sphères keep : (centre, rayon, part)."""
    ob.data.calc_loop_triangles()
    ratio = min(1.0, tris / max(len(ob.data.loop_triangles), 1))
    forme.only(ob)
    m = ob.modifiers.new('m', 'DECIMATE')
    m.ratio = ratio
    if keep:
        g = kit.coords(ob)
        w = np.ones(len(g), np.float32)
        for c, r, part in keep:
            d = np.linalg.norm(g - np.asarray(tuple(c), np.float32), axis=1)
            w = np.minimum(w, 1.0 - part * np.clip(1.25 - d / r, 0, 1) ** 0.5)
        vg = ob.vertex_groups.new(name='garde')
        for level in range(21):
            sel = np.nonzero(np.round(w * 20) == level)[0]
            if len(sel):
                vg.add(sel.tolist(), level / 20, 'REPLACE')
        m.vertex_group = 'garde'
        m.vertex_group_factor = factor
    bpy.ops.object.modifier_apply(modifier='m')
    if keep:
        ob.vertex_groups.clear()
    return ob


DENSE = []  # (nom d'objet, centre, rayon, facteur) : zones qui reçoivent plus de points d'image (tête)
SOFT = []   # noms d'objets (peaux sculptées) à redéplier en grandes plaques
SOFT_ROUNDS, SOFT_MIN = 10, 36
_unwrap_tool = painter._unwrap


def _patches(ob):
    """Coutures d'une peau : les faces sont groupées selon leur normale lissée (six directions), les
    zones DENSE à part, les miettes avalées par leurs voisines. Une peau bosselée dépliée par angle
    de faces part en centaines de miettes ; ainsi elle donne quelques dizaines de grandes plaques."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    nf = len(bm.faces)
    N = np.array([tuple(f.normal) for f in bm.faces], np.float32)
    A = np.array([f.calc_area() for f in bm.faces], np.float32)
    C = np.array([tuple(kit.game(f.calc_center_median())) for f in bm.faces], np.float32)
    pairs = np.array([(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges if len(e.link_faces) == 2], np.int64)
    S = N * A[:, None]
    for _ in range(SOFT_ROUNDS):
        T = S.copy()
        np.add.at(T, pairs[:, 0], S[pairs[:, 1]])
        np.add.at(T, pairs[:, 1], S[pairs[:, 0]])
        S = T / (np.linalg.norm(T, axis=1, keepdims=True) + 1e-12) * A[:, None]
    axes = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], np.float32)
    group = np.argmax(S @ axes.T, axis=1)
    for name, centre, radius, _ in DENSE:
        if name in ob.name:
            group = np.where(np.linalg.norm(C - np.asarray(centre, np.float32), axis=1) < radius, group + 6, group)
    nb = [[] for _ in range(nf)]
    for i, j in pairs.tolist():
        nb[i].append(j)
        nb[j].append(i)
    for _ in range(4):
        seen = np.zeros(nf, bool)
        for start in range(nf):
            if seen[start]:
                continue
            comp, stack, around = [start], [start], {}
            seen[start] = True
            while stack:
                f = stack.pop()
                for g in nb[f]:
                    if group[g] == group[start]:
                        if not seen[g]:
                            seen[g] = True
                            comp.append(g)
                            stack.append(g)
                    else:
                        around[int(group[g])] = around.get(int(group[g]), 0) + 1
            if len(comp) < SOFT_MIN and around:
                group[comp] = max(around, key=around.get)
    for e in bm.edges:
        e.seam = bool(len(e.link_faces) == 2 and group[e.link_faces[0].index] != group[e.link_faces[1].index])
    bm.to_mesh(ob.data)
    bm.free()


def _islands(bm, uv):
    """Îlots d'un maillage : faces voisines qui partagent leurs coordonnées d'image."""
    key = lambda l: (round(l[uv].uv.x, 5), round(l[uv].uv.y, 5))
    seen, out = set(), []
    for face in bm.faces:
        if face.index in seen:
            continue
        island, stack = [], [face]
        seen.add(face.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for loop in f.loops:
                other = loop.link_loop_radial_next
                g = other.face
                if g.index in seen or g is f:
                    continue
                if key(loop) == key(other.link_loop_next) and key(loop.link_loop_next) == key(other):
                    seen.add(g.index)
                    stack.append(g)
        out.append(island)
    return out


def _unwrap_dense(big):
    """Le dépliage du peintre ; puis les peaux (SOFT) redépliées en grandes plaques, tous les îlots
    remis à la même finesse, ceux des zones DENSE agrandis, et le tout rangé de nouveau."""
    _unwrap_tool(big)
    if not DENSE and not SOFT:
        return
    squash = 1.0 - painter.PALETTE - 0.004
    for ob in big:   # défaire l'écrasement de la palette avant de ranger, le refaire après
        data = ob.data.uv_layers['UVMap'].uv
        a = np.empty(len(data) * 2, np.float32)
        data.foreach_get('vector', a)
        a[1::2] /= squash
        data.foreach_set('vector', a)
    for ob in big:
        if ob.name not in SOFT:
            continue
        try:
            _patches(ob)
            bpy.ops.object.select_all(action='DESELECT')
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.001)
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception as error:   # on garde alors le dépliage du peintre pour cette pièce
            print('depliage en plaques impossible pour', ob.name, error)
            if bpy.context.object and bpy.context.object.mode != 'OBJECT':
                bpy.ops.object.mode_set(mode='OBJECT')
    count = 0
    for ob in big:
        me = ob.data
        bm = bmesh.new()
        bm.from_mesh(me)
        uv = bm.loops.layers.uv['UVMap']
        bm.faces.ensure_lookup_table()
        for island in _islands(bm, uv):
            count += 1
            a3 = auv = 0.0
            centre = V((0, 0, 0))
            for f in island:
                a3 += f.calc_area()
                centre += f.calc_center_median()
                q = [l[uv].uv for l in f.loops]
                for i in range(1, len(q) - 1):
                    auv += abs((q[i] - q[0]).cross(q[i + 1] - q[0])) * 0.5
            cg = kit.game(centre / len(island))
            gain = 1.0
            for name, c, r, k in DENSE:
                if name in ob.name and (cg - V(c)).length < r:
                    gain = max(gain, k)
            scale = math.sqrt(a3 / max(auv, 1e-12)) * gain
            done = set()
            for f in island:
                for loop in f.loops:
                    loop[uv].uv = loop[uv].uv * scale
        bm.to_mesh(me)
        bm.free()
    print('ilots', count)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in big:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = big[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin=0.0015)
    bpy.ops.object.mode_set(mode='OBJECT')
    for ob in big:
        data = ob.data.uv_layers['UVMap'].uv
        a = np.empty(len(data) * 2, np.float32)
        data.foreach_get('vector', a)
        a[1::2] *= squash
        data.foreach_set('vector', a)


painter._unwrap = _unwrap_dense


# --- Torse ---------------------------------------------------------------------------

def trunk_masses(p):
    out = []
    A = lambda at, r, turn=(0, 0, 0): out.append(forme.ball(at, r, turn))
    b = p.get('belly', 1.0)
    A((0, 0.72, 0.03), (0.36, 0.20, 0.29))            # bassin
    A((0, 0.93, -0.09 * b), (0.39 * (0.9 + 0.1 * b), 0.28, 0.33 * b))  # ventre
    A((0, 0.84, -0.19 * b), (0.32, 0.20, 0.23 * b))   # bas du ventre, qui déborde
    A((0, 1.20, 0.05), (0.44, 0.30, 0.32))            # cage
    A((0, 1.36, 0.16), (0.42, 0.26, 0.25))            # haut du dos
    A((0, 1.50, 0.15), (0.30, 0.17, 0.24))            # bosse
    for s in (-1, 1):
        A((s * 0.39, 1.40, 0.05), (0.20, 0.17, 0.21))  # épaule
        A((s * 0.24, 1.50, 0.08), (0.20, 0.12, 0.20), (0, 0, s * -0.35))  # trapèze
        A((s * 0.32, 0.90, 0.06), (0.15, 0.17, 0.22))  # flanc
        A((s * 0.33, 1.18, 0.14), (0.16, 0.22, 0.20))  # grand dorsal
        A((s * 0.20, 0.66, 0.13), (0.19, 0.17, 0.18))  # fesse
    A((0, 1.47, -0.09), (0.20, 0.15, 0.19))           # cou
    return out


def trunk_features(p):
    out = []
    A = lambda at, r, turn=(0, 0, 0): out.append(forme.ball(at, r, turn))
    for s in (-1, 1):
        A((s * 0.20, 1.27, -0.205), (0.205, 0.14, 0.105), (0.2, 0, s * -0.15))   # pectoral tombant
        A((s * 0.20, 1.31, 0.345), (0.12, 0.14, 0.05), (0, s * -0.3, s * 0.2))  # omoplate
    return out


# --- Tête ----------------------------------------------------------------------------

def head_masses(h, p):
    out = []
    A = lambda at, r, turn=(0, 0, 0): out.append(h.ball(at, r, turn))
    A((0, 0.035, 0.045), (0.158, 0.135, 0.185))       # crâne bas, plus étroit que la mâchoire
    A((0, 0.045, -0.085), (0.135, 0.085, 0.10))       # front fuyant
    A((0, -0.04, 0.10), (0.16, 0.15, 0.14))           # nuque
    A((0, -0.05, -0.13), (0.135, 0.085, 0.11))        # museau
    A((0, -0.130, -0.10), (0.18, 0.075, 0.165))       # mâchoire large, en avant
    for s in (-1, 1):
        A((s * 0.15, -0.09, 0.0), (0.06, 0.09, 0.08))      # angle de la mâchoire
        A((s * 0.12, -0.01, -0.09), (0.07, 0.06, 0.08))    # joue
        A((s * 0.118, -0.088, -0.135), (0.055, 0.06, 0.06))  # bajoue
    return out


def ears(h, p):
    """Oreilles : coques creuses, pointues ; réglées par p['ear'] (points, largeurs, sens de la largeur)."""
    spec = p.get('ear', {})
    pts = spec.get('points', [(0.150, 0.005, 0.02), (0.235, 0.035, 0.05), (0.325, 0.085, 0.09), (0.395, 0.13, 0.12)])
    widths = spec.get('widths', [0.075, 0.125, 0.10, 0.045, 0.006])
    out = []
    for s in (-1, 1):
        path = h.pts([(s * x, y, z) for x, y, z in pts])
        wdir = h.d(spec.get('wdir', (0.0, 1.0, 0.25)))
        if s > 0:
            wdir = -wdir   # le creux reste tourné vers l'avant des deux côtés
        out.append(shell(path, [w * h.scale for w in widths], wdir, spec.get('thick', 0.017) * h.scale, spec.get('cup', 0.42), 18, 9))
    return out


def head_features(h, p):
    out = []
    A = lambda at, r, turn=(0, 0, 0): out.append(h.ball(at, r, turn))
    A((0, 0.050, -0.196), (0.042, 0.034, 0.038))      # glabelle
    for s in (-1, 1):
        out.append(h.tube(p.get('brow', [(0.150, 0.045, -0.105), (0.118, 0.080, -0.150), (0.066, 0.076, -0.192), (0.018, 0.044, -0.208)]) if s > 0 else
                          [(-x, y, z) for x, y, z in p.get('brow', [(0.150, 0.045, -0.105), (0.118, 0.080, -0.150), (0.066, 0.076, -0.192), (0.018, 0.044, -0.208)])],
                          [0.020, 0.034, 0.038, 0.030], 10, 1.0, 13))  # arcade, froncée
        A((s * 0.128, -0.014, -0.120), (0.055, 0.040, 0.058))  # pommette
        A((s * 0.062, -0.086, -0.205), (0.062, 0.030, 0.05))   # babine
        A((s * EYE.x, EYE.y, EYE.z), (0.040, 0.036, 0.036))     # paupières fermées
        A((s * 0.082, -0.012, -0.172), (0.042, 0.020, 0.026), (0, 0, s * 0.2))  # poche sous l'œil
        A((s * 0.098, -0.118, -0.205), (0.036, 0.036, 0.036))  # bourrelet de la défense
    for at, r in p.get('nose', [((0, 0.028, -0.212), (0.034, 0.05, 0.04)), ((0, -0.012, -0.250), (0.046, 0.05, 0.05)), ((0, -0.042, -0.275), (0.055, 0.046, 0.05)),
                                ((0.047, -0.052, -0.236), (0.036, 0.030, 0.038)), ((-0.047, -0.052, -0.236), (0.036, 0.030, 0.038))]):
        A(at, r)
    A((0, -0.175, -0.215), (0.09, 0.05, 0.058))       # menton
    # lèvres : deux bourrelets en arc, celle du bas en avant
    out.append(h.tube([(-0.125, -0.108, -0.150), (-0.08, -0.126, -0.235), (0, -0.130, -0.275), (0.08, -0.126, -0.235), (0.125, -0.108, -0.150)], [0.016, 0.027, 0.031, 0.027, 0.016], 10, 1.0, 17))
    out.append(h.tube([(-0.112, -0.096, -0.150), (-0.07, -0.086, -0.215), (0, -0.082, -0.240), (0.07, -0.086, -0.215), (0.112, -0.096, -0.150)], [0.014, 0.02, 0.022, 0.02, 0.014], 10, 1.0, 17))
    return out


def head_cuts(h, p):
    out = []
    C = lambda at, r, turn=(0, 0, 0): out.append(h.ball(at, r, turn))
    slant = p.get('eye_slant', 0.22)
    for s in (-1, 1):
        C((s * EYE.x, EYE.y - 0.002, EYE.z - 0.028), (0.033, 0.015, 0.026), (0, s * 0.25, s * slant))  # fente de l'œil
    for at, r, turn in p.get('nostrils', [((0.030, -0.066, -0.268), (0.015, 0.011, 0.022), (-0.5, 0.3, 0)), ((-0.030, -0.066, -0.268), (0.015, 0.011, 0.022), (-0.5, -0.3, 0))]):
        C(at, r, turn)
    C((0, -0.106, -0.225), (0.10, 0.012, 0.075))      # bouche
    for s in (-1, 1):
        C((s * 0.095, -0.110, -0.172), (0.04, 0.012, 0.04), (0, 0, s * 0.35))
    return out


def head_extras(h, p, batch, tiny, eye='lueur_oeil', ivory='ivoire', tooth='dent'):
    """Yeux, défenses, dents : pièces à part, plantées dans la peau."""
    for s in (-1, 1):
        c = h.p((s * EYE.x, EYE.y, EYE.z))
        gaze = h.d((s * 0.10, -0.16, -1.0))
        side = gaze.cross(V((0, 1, 0))).normalized()
        kit.ball(tiny, eye, c, 0.0295 * h.scale, 16, 12, (side, -gaze, side.cross(gaze)))
        tusk = p.get('tusk', [(0.098, -0.140, -0.200), (0.116, -0.090, -0.240), (0.128, -0.035, -0.252), (0.124, 0.010, -0.240)])
        kit.horn(batch, ivory, h.pts([(s * x, y, z) for x, y, z in tusk]), p.get('tusk_r', 0.033) * h.scale, 0.006, 10, 12, 0.05)
    teeth = p.get('teeth', [(-0.066, 0.036, 0.004), (-0.038, 0.027, -0.003), (-0.013, 0.040, 0.002), (0.014, 0.026, 0.005), (0.040, 0.038, -0.004), (0.067, 0.030, 0.003)])
    z0 = p.get('teeth_z', -0.266)
    for x, tall, lean in teeth:   # dents du bas : chicots inégaux, devant la lèvre du haut
        zz = z0 + abs(x) * 0.42
        kit.tube(tiny, tooth, h.pts([(x, -0.128, zz + 0.006), (x + lean * 0.5, -0.128 + tall * 0.6, zz - 0.002), (x + lean, -0.128 + tall, zz - 0.004)]),
                 [0.0135 * h.scale, 0.0125 * h.scale, 0.0065 * h.scale], 6, 0.8, 0.0, 1.0)


def build_head(p, voxel=0.004):
    h = Frame(p.get('head', (0, 1.565, -0.25)), p.get('pitch', -0.18), p.get('head_scale', 1.12))
    head1 = fuse(head_masses(h, p), 'h1', 0.008, 6)
    extra = p['head_forms'](h) if 'head_forms' in p else []
    head2 = fuse([head1] + head_features(h, p) + ears(h, p) + extra, 'h2', voxel, 4)
    return h, head2, head_cuts(h, p)


def sculpt_face(sc, h, p):
    F = lambda pts, n=16: sc.near(h.pts(pts), n)
    k = p.get('age', 1.0)
    for i, (y, z, w) in enumerate(((0.106, -0.168, 0.085), (0.127, -0.150, 0.08), (0.147, -0.125, 0.065))):   # front
        j = (0.004, -0.003, 0.002)[i]
        sc.crease(F([(-w, y - 0.014, z + 0.03), (-w * 0.5, y + j, z), (0, y - j, z - 0.004), (w * 0.5, y + j * 0.5, z), (w, y - 0.012, z + 0.03)], 24), 0.007, 0.0035 * k, 0.0012, 0.9, 0.4, i)
    for s in (-1, 1):
        sc.crease(F([(s * 0.011, 0.050, -0.225), (s * 0.016, 0.075, -0.215), (s * 0.013, 0.096, -0.198)], 10), 0.006, 0.0035 * k, 0.001)   # froncement
        for a in (-0.6, -0.05, 0.5):   # pattes d'oie
            sc.crease(F([(s * 0.118, 0.026, -0.135), (s * (0.118 + 0.036 * math.cos(a)), 0.026 + 0.036 * math.sin(a), -0.110)], 8), 0.0045, 0.003 * k, 0.0008, 0.6)
        sc.crease(F([(s * 0.045, 0.004, -0.195), (s * 0.08, -0.022, -0.19), (s * 0.118, -0.008, -0.155)], 12), 0.007, 0.004 * k, 0.0012)   # poche
        sc.crease(F([(s * 0.062, -0.094, -0.20), (s * 0.085, -0.03, -0.185), (s * 0.11, -0.01, -0.165)], 12), 0.006, 0.003 * k, 0.001)   # sous la poche
        sc.crease(F([(s * 0.058, -0.035, -0.225), (s * 0.092, -0.07, -0.205), (s * 0.118, -0.115, -0.17), (s * 0.115, -0.15, -0.15)], 16), 0.010, 0.007 * k, 0.002)   # du nez à la bouche
    sc.crease(F([(-0.028, 0.030, -0.225), (0, 0.034, -0.255), (0.028, 0.030, -0.225)], 10), 0.006, 0.003 * k, 0.001)   # arête du nez
    for i, x in enumerate((-0.07, -0.04, -0.012, 0.018, 0.048, 0.075)):   # gerçures de la lèvre
        sc.crease(F([(x, -0.112, -0.285 + abs(x) * 0.5), (x * 1.03, -0.14, -0.29 + abs(x) * 0.5)], 6), 0.004, 0.0028, 0.0, 0.5, 0.3, i)
    sc.crease(F([(-0.07, -0.152, -0.235), (0, -0.160, -0.27), (0.07, -0.152, -0.235)], 12), 0.012, 0.005, 0.0015)   # menton


def sculpt_trunk(ob, h, p):
    sc = Sculptor(ob)
    k = p.get('fold', 1.0)
    for s in (-1, 1):
        sc.crease(sc.front([(s * 0.015, 1.175), (s * 0.11, 1.135), (s * 0.23, 1.135), (s * 0.33, 1.185), (s * 0.385, 1.25)]), 0.024, 0.016 * k, 0.004)   # sous le pectoral
    sc.crease(sc.front([(0, 1.30), (0, 1.23), (0, 1.17)], 12), 0.022, 0.010 * k)   # sternum
    sc.crease(sc.front([(-0.34, 1.11), (-0.17, 1.085), (0, 1.08), (0.17, 1.085), (0.34, 1.11)]), 0.03, 0.010 * k, 0.003)   # bourrelet du ventre
    nav = sc.surf.front(0, 0.90)
    sc.bumps([(nav, 0.055, 0.008), (nav, 0.024, -0.03)])   # nombril
    sc.crease(sc.front([(-0.05, 0.925), (0, 0.935), (0.05, 0.925)], 8), 0.01, 0.006, 0.002)
    spine = sc.back([(0, 1.56), (0, 1.40), (0, 1.20), (0, 1.0), (0, 0.82)], 40)
    sc.crease(spine, 0.035, 0.012 * k)
    sc.bumps([(q, 0.026, 0.011) for q in spine[2::3]])   # vertèbres
    for s in (-1, 1):
        sc.crease(sc.back([(s * 0.07, 1.44), (s * 0.11, 1.30), (s * 0.21, 1.21), (s * 0.33, 1.24)]), 0.026, 0.010 * k, 0.003)   # omoplate
        sc.crease(sc.back([(s * 0.04, 1.06), (s * 0.2, 1.035), (s * 0.36, 1.09)]), 0.03, 0.012 * k, 0.004)   # bourrelets du dos
        sc.crease(sc.back([(s * 0.04, 0.93), (s * 0.2, 0.905), (s * 0.36, 0.96)]), 0.03, 0.012 * k, 0.004)
        sc.crease(sc.ring(1.0, s * 0.9, s * 2.0, 16), 0.028, 0.010 * k, 0.003)   # flanc
        for j in range(3):   # côtes
            y = 1.14 - j * 0.055
            sc.crease(sc.ring(y, s * 1.05, s * 1.75, 12, tilt=-0.03), 0.014, 0.004 * k)
    for y, z in ((1.615, 0.03), (1.585, 0.10)):   # bourrelets de la nuque
        sc.crease(sc.near([(-0.2, y - 0.04, z - 0.04), (-0.1, y, z), (0, y + 0.01, z + 0.01), (0.1, y, z), (0.2, y - 0.04, z - 0.04)]), 0.016, 0.008 * k, 0.003)
    sculpt_face(sc, h, p)
    back = lambda g, n: np.clip(0.25 + n[:, 2] * 0.9 + n[:, 1] * 0.5, 0.0, 1.0) * (g[:, 1] > 0.6)
    hide_cells(ob, p.get('hide_scale', 20), p.get('hide', 0.0035), 3, back)
    lumps(ob, 8, 0.004, 5)
    lumps(ob, 26, 0.0016, 6)
    return sc


def build_trunk(p, head_only=False):
    """Rend (repère de la tête, peau sculptée haute résolution, sculpteur)."""
    h, head, cuts = build_head(p)
    voxel = p.get('voxel', 0.0045)
    if head_only:
        ob = fuse([head], 's2', 0.004, 1, cut=cuts)
        sc = Sculptor(ob)
        sculpt_face(sc, h, p)
        return h, ob, sc
    stage1 = fuse(trunk_masses(p), 's1', 0.010, 10)
    base = fuse([stage1, head] + trunk_features(p), 'base', voxel, 2)
    forms, more = p['grow'](kit.Surface(base), h) if 'grow' in p else ([], [])
    ob = fuse([base] + forms, 'corps', voxel, 1, cut=cuts + more)
    sc = sculpt_trunk(ob, h, p)
    return h, ob, sc


# --- Bras ----------------------------------------------------------------------------

def build_arm(p):
    d = V((0, math.sin(WRIST), -math.cos(WRIST)))   # axe du manche au repos
    u = V((0, math.cos(WRIST), math.sin(WRIST)))    # dessus du poing
    f = p.get('forearm', 1.0)
    #               y      rx     rz     x  z
    masses = [limb([[0.17, 0.02, 0.02, 0, 0.0], [0.10, 0.15, 0.16, 0, 0.0], [0.0, 0.185, 0.195, 0, 0.0], [-0.10, 0.155, 0.165, 0, 0.02],
                    [-0.22, 0.132, 0.148, 0, 0.045], [-0.33, 0.112, 0.118, 0, 0.062], [-0.385, 0.108, 0.112, 0, 0.062],
                    [-0.46, 0.142 * f, 0.148 * f, 0, 0.038], [-0.55, 0.132 * f, 0.132 * f, 0, 0.018], [-0.62, 0.100, 0.095, 0, 0.004], [-0.66, 0.092, 0.088, 0, 0.0],
                    [-0.70, 0.02, 0.02, 0, 0.0]], 40)]
    stage1 = fuse(masses, 'b1', 0.008, 4)
    feats = [forme.ball((0, -0.20, -0.055), (0.10, 0.12, 0.085)), forme.ball((0, -0.19, 0.125), (0.105, 0.13, 0.075)),
             forme.ball((0, -0.40, 0.145), (0.05, 0.05, 0.045))]
    c = GRIP
    feats.append(forme.ball(tuple(c + u * 0.05), (0.105, 0.07, 0.12), (WRIST, 0, 0)))
    batch = kit.Batch()
    for i, t in enumerate((-0.081, -0.027, 0.027, 0.081)):
        size = (0.92, 1.0, 1.0, 0.94)[i]
        kit.torus(batch, 'argile', c + d * t, d, 0.074 * size, 0.036 * size, 16, 8)
        for s in (-1, 1):
            kit.ball(batch, 'argile', c + d * t + V((s * 0.082 * size, 0, 0)) + u * 0.03, (0.036, 0.038, 0.03), 8, 6)
    kit.tube(batch, 'argile', [c - d * 0.112, c + d * 0.112], 0.05, 10)
    kit.tube(batch, 'argile', kit.curve([c + u * 0.085 - d * 0.02, c + u * 0.10 + d * 0.075, c + u * 0.072 + d * 0.15], 8), [0.042, 0.04, 0.03], 8)
    feats += batch.objects('poing')
    base = fuse([stage1] + feats, 'b2', p.get('voxel', 0.0045), 2)
    forms, more = p['grow_arm'](kit.Surface(base)) if 'grow_arm' in p else ([], [])
    ob = fuse([base] + forms, 'bras', p.get('voxel', 0.0045), 1, cut=more)
    return ob, sculpt_arm(ob, p)


def sculpt_arm(ob, p):
    sc = Sculptor(ob)
    k = p.get('fold', 1.0)
    sc.crease(sc.ring(-0.125, -2.0, 2.0, 30, center=(0, 0.02)), 0.03, 0.010 * k, 0.003)   # sous l'épaule
    for s in (-1, 1):
        sc.crease(sc.near([(s * 0.14, -0.13, 0.04), (s * 0.135, -0.22, 0.05), (s * 0.115, -0.33, 0.06)]), 0.02, 0.008 * k)   # biceps / triceps
        sc.crease(sc.near([(s * 0.10, -0.43, -0.06), (s * 0.11, -0.52, -0.06), (s * 0.085, -0.61, -0.05)]), 0.016, 0.005 * k)   # masses de l'avant-bras
        sc.ridge(sc.near([(s * 0.035, -0.41, -0.11), (s * 0.015, -0.47, -0.125), (s * 0.04, -0.54, -0.11), (s * 0.025, -0.62, -0.085)], 30), 0.006, 0.0028)   # veines
        sc.ridge(sc.near([(s * 0.05, -0.14, -0.13), (s * 0.03, -0.22, -0.135), (s * 0.055, -0.30, -0.105)], 20), 0.006, 0.0025)
    sc.crease(sc.ring(-0.378, -1.3, 1.3, 20, center=(0, 0.06)), 0.02, 0.011 * k, 0.003)   # pli du coude
    wrinkle_band(ob, (0, -0.39, 0.17), 0.085, (0, 1, 0), 5, 0.0035 * k)   # rides du coude
    for y in (-0.628, -0.652):   # poignet
        sc.crease(sc.ring(y, 0, math.tau, 28), 0.008, 0.004, 0.002)
    hide_cells(ob, p.get('hide_scale', 20), p.get('hide', 0.0035) * 0.8, 7, lambda g, n: np.clip(0.3 + n[:, 2] * 0.8, 0, 1) * (g[:, 1] > -0.66))
    lumps(ob, 9, 0.003, 8)
    lumps(ob, 26, 0.0014, 9)
    return sc


# --- Jambe ---------------------------------------------------------------------------

def build_leg(p):
    masses = [limb([[0.19, 0.02, 0.02, 0, 0.0], [0.12, 0.15, 0.16, 0, 0.0], [0.0, 0.195, 0.21, 0, 0.0], [-0.14, 0.18, 0.195, 0, -0.01],
                    [-0.27, 0.15, 0.16, 0, -0.03], [-0.34, 0.138, 0.145, 0, -0.035], [-0.44, 0.148, 0.16, 0, 0.02],
                    [-0.54, 0.132, 0.14, 0, 0.022], [-0.61, 0.122, 0.13, 0, 0.012], [-0.66, 0.125, 0.14, 0, 0.0], [-0.70, 0.11, 0.12, 0, 0.0]], 40)]
    masses += [forme.ball((0, -0.652, 0.07), (0.115, 0.05, 0.11)), forme.ball((0, -0.625, -0.08), (0.135, 0.075, 0.15)),
               forme.ball((0, -0.655, -0.16), (0.165, 0.045, 0.10))]
    stage1 = fuse(masses, 'j1', 0.008, 5)
    feats = [forme.ball((0, -0.335, -0.155), (0.07, 0.065, 0.04))]
    for x, z, r in ((-0.11, -0.25, 0.9), (0.0, -0.275, 1.0), (0.11, -0.25, 0.9)):
        feats.append(forme.ball((x, -0.66, z), (0.056 * r, 0.04, 0.07)))
    for s in (-1, 1):
        feats.append(forme.ball((s * 0.11, -0.60, 0.03), (0.035, 0.035, 0.035)))
    base = fuse([stage1] + feats, 'j2', p.get('voxel', 0.0045), 2)
    forms, more = p['grow_leg'](kit.Surface(base)) if 'grow_leg' in p else ([], [])
    flat = forme.box((0, -0.80, 0), (0.6, 0.10, 0.6), 0)   # semelle : tout ce qui passe sous le sol est coupé
    ob = fuse([base] + forms, 'jambe', p.get('voxel', 0.0045), 1, cut=[flat] + more)
    return ob, sculpt_leg(ob, p)


def sculpt_leg(ob, p):
    sc = Sculptor(ob)
    k = p.get('fold', 1.0)
    wrinkle_band(ob, (0, -0.335, -0.16), 0.12, (0, 1, 0), 5, 0.0035 * k, 3, (1.3, 1, 1))   # genou
    sc.crease(sc.ring(-0.34, 1.9, math.tau - 1.9, 16, center=(0, -0.03)), 0.022, 0.010 * k, 0.003)   # creux du genou
    for y, d in ((-0.555, 0.007), (-0.585, 0.009), (-0.612, 0.009)):   # plis de la cheville
        sc.crease(sc.ring(y, 0, math.tau, 32, tilt=0.012, center=(0, 0.01)), 0.012, d * k, 0.004)
    for x in (-0.055, 0.055):   # entre les orteils
        sc.crease(sc.near([(x, -0.61, -0.18), (x, -0.625, -0.25), (x, -0.66, -0.32)], 14), 0.012, 0.012)
    for x in (-0.11, 0.0, 0.11):   # plis des orteils
        sc.crease(sc.near([(x - 0.04, -0.625, -0.225), (x, -0.618, -0.23), (x + 0.04, -0.625, -0.225)], 8), 0.007, 0.004, 0.0015)
    sc.crease(sc.near([(0, -0.40, 0.17), (0, -0.48, 0.165), (0, -0.56, 0.13)], 12), 0.02, 0.006 * k)   # mollet
    hide_cells(ob, p.get('hide_scale', 20), p.get('hide', 0.0035), 11, lambda g, n: np.clip(0.35 + n[:, 2] * 0.7, 0, 1))
    lumps(ob, 9, 0.003, 12)
    lumps(ob, 26, 0.0014, 13)
    return sc


def nails(batch, mat='corne'):
    """Ongles des orteils : épais, courbes, plantés dans le bout de l'orteil."""
    for x, z, r in ((-0.11, -0.25, 0.9), (0.0, -0.275, 1.0), (0.11, -0.25, 0.9)):
        pts = kit.curve([(x, -0.652, z - 0.02), (x * 1.03, -0.650, z - 0.075), (x * 1.06, -0.672, z - 0.115), (x * 1.07, -0.692, z - 0.128)], 7)
        kit.tube(batch, mat, pts, [0.034 * r, 0.033 * r, 0.027 * r, 0.014 * r, 0.004], 7, 0.72, 0.0, 1.0)


def thumbnail(batch, mat='corne'):
    d = V((0, math.sin(WRIST), -math.cos(WRIST)))
    u = V((0, math.cos(WRIST), math.sin(WRIST)))
    c = GRIP + u * 0.098 + d * 0.135
    kit.ball(batch, mat, c, (0.026, 0.012, 0.03), 8, 6, (V((1, 0, 0)), (u * 0.9 + d * 0.45).normalized(), d), 0.6)


# --- Motifs de peinture en plus ---------------------------------------------------------

def _cover(m, c, P, N, G):
    """Couvre la peau d'une autre matière (mousse, croûte, boue) par taches aux bords déchirés.
    spots : [(centre, rayon)] ; recipe : recette de la matière ; up : pousse plutôt sur les dessus."""
    s = m.get('seed', 5)
    a = np.zeros(len(P), np.float32)
    rag = (painter.fbm(P, m.get('noise', 16), 4, s) - 0.5) * 2 * m.get('ragged', 0.5)
    if 'fringe' in m:   # bord effrangé : petites touffes qui débordent
        rag = rag + (painter.fbm(P, 75, 2, s + 7) - 0.5) * 2 * m['fringe']
    for center, radius in m['spots']:
        d = np.linalg.norm((P - np.asarray(tuple(center), np.float32)) / np.asarray(m.get('squash', (1, 1, 1)), np.float32), axis=1)
        r = radius * (1.0 + rag)
        a = np.maximum(a, painter.smooth(r, r * (1 - m.get('soft', 0.3)), d))
    if 'up' in m:
        a = a * painter.smooth(m['up'] - 0.35, m['up'] + 0.2, N[:, 1] + rag * 0.4)
    if 'below' in m:
        a = a * painter.smooth(m['below'] + 0.05, m['below'] - 0.05, P[:, 1] + rag * 0.05)
    for center, radius in m.get('avoid', ()):
        a = a * painter.smooth(radius * 0.7, radius, np.linalg.norm(P - np.asarray(tuple(center), np.float32), axis=1))
    r = m['recipe']
    col = painter.KINDS[r['kind']](r, P, N, np.clip(G + m.get('grad', 0.0) + (painter.fbm(P, 30, 2, s + 2) - 0.5) * 0.6, 0, 1))
    a = np.clip(a * m.get('opacity', 1.0), 0, 1)
    # liseré sombre au bord : la matière a de l'épaisseur
    edge = a * (1 - a) * 4
    out = painter.mix(c, col, a)
    return out * (1.0 - m.get('edge', 0.25) * edge)[:, None]


def _tint(m, c, P, N, G):
    """Teinte douce (rougeurs, salissures) : multiplie la couleur autour de centres."""
    a = np.zeros(len(P), np.float32)
    rag = (painter.fbm(P, m.get('noise', 12), 3, m.get('seed', 5)) - 0.5) * 2 * m.get('ragged', 0.35)
    for center, radius in m['spots']:
        d = np.linalg.norm(P - np.asarray(tuple(center), np.float32), axis=1)
        a = np.maximum(a, painter.smooth(radius * (1 + rag), radius * 0.25, d))
    a = a * m.get('opacity', 0.6)
    return painter.mix(c, c * (np.asarray(m['color'], np.float32) / 128.0), a)


def _band(m, c, P, N, G):
    """Dégradé selon la hauteur (boue aux pieds, mains sales) : sous « y », vers color."""
    rag = (painter.fbm(P, m.get('noise', 14), 4, m.get('seed', 5)) - 0.5) * m.get('ragged', 0.12)
    a = painter.smooth(m['y'] + m.get('soft', 0.08), m['y'] - m.get('soft', 0.08), P[:, 1] + rag) * m.get('opacity', 0.8)
    col = painter.mix(m['color'], m.get('color2', m['color']), painter.smooth(0.3, 0.7, painter.fbm(P, 22, 3, m.get('seed', 5) + 1)))
    d1, d2, _ = painter.voronoi(P, m.get('cracks', 40), m.get('seed', 5) + 2)
    col = col * (1.0 - 0.35 * painter.smooth(0.08, 0.0, d2 - d1))[:, None]
    return painter.mix(c, col, a)


def _rosettes(m, c, P, N, G):
    """Lichen en croûte : rosettes rondes, pâles, à bord festonné et cœur plus sombre, par colonies."""
    s = m.get('seed', 7)
    q = P + (np.stack([painter.vnoise(P * 30, s), painter.vnoise(P * 30, s + 1), painter.vnoise(P * 30, s + 2)], 1) - 0.5) * 0.02
    d1, d2, ident = painter.voronoi(q, m.get('scale', 26), s + 3)
    colony = painter.smooth(1.0 - m.get('amount', 0.3) - 0.08, 1.0 - m.get('amount', 0.3) + 0.08, painter.fbm(P, m.get('patch', 4), 3, s + 4) + (N[:, 1] - 0.2) * m.get('up', 0.2))
    size = 0.20 + 0.22 * ident
    disc = painter.smooth(size, size - 0.05, d1 + (painter.vnoise(P * 160, s + 5) - 0.5) * 0.08) * (ident > 0.25)
    a = disc * colony
    if 'spots' in m:
        w = np.zeros(len(P), np.float32)
        for center, radius in m['spots']:
            w = np.maximum(w, painter.smooth(radius, radius * 0.6, np.linalg.norm(P - np.asarray(tuple(center), np.float32), axis=1)))
        a = a * w
    if 'avoid' in m:
        for center, radius in m['avoid']:
            a = a * painter.smooth(radius * 0.7, radius, np.linalg.norm(P - np.asarray(tuple(center), np.float32), axis=1))
    ring = 0.5 + 0.5 * np.sin(d1 / np.maximum(size, 1e-3) * 9.0)
    col = painter.mix(m['color'], m.get('color2', m['color']), ring * 0.6 + 0.4 * ident)
    col = painter.mix(col, np.asarray(m.get('heart', (96, 104, 70)), np.float32), painter.smooth(size * 0.35, 0.0, d1) * 0.7)
    out = painter.mix(c, col, a * m.get('opacity', 0.85))
    return out * (1.0 - 0.3 * a * (1 - a) * 4)[:, None]


MARKS = {'cover': _cover, 'tint': _tint, 'band': _band, 'rosettes': _rosettes}
_apply_tool = painter.apply_mark


def _apply_more(m, c, P, N, G):
    f = MARKS.get(m['type'])
    return f(m, c, P, N, G) if f else _apply_tool(m, c, P, N, G)


painter.apply_mark = _apply_more


# --- Recettes en plus ---------------------------------------------------------------------

def bracket_cap(r, P, N, G):
    """Champignon en console, chapeau zoné : bandes le long de grad, marge claire."""
    s = r.get('seed', 0)
    g = np.clip(G + (painter.fbm(P, 30, 2, s) - 0.5) * 0.10, 0, 1)
    band = 0.5 + 0.5 * np.sin(g * r.get('count', 26.0))
    c = painter.mix(r['low'], r['high'], band)
    c = painter.mix(c, r.get('mid', r['low']), painter.smooth(0.25, 0.6, g) * (1 - band) * 0.6)
    c = painter.mix(c, r.get('edge', (232, 220, 180)), painter.smooth(0.86, 0.97, g))
    return c * (1.0 + (painter.vnoise(P * 200, s + 1) - 0.5) * 0.12)[:, None]


def cap_skin(r, P, N, G):
    """Chapeau de champignon : sombre au sommet, vif au bord, verrues claires (grad décalé par pièce)."""
    s = r.get('seed', 0)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.0, 0.9, G))
    d1, _, ident = painter.voronoi(P, r.get('warts', 52), s + 2)
    c = painter.mix(c, r.get('wart', (238, 226, 196)), painter.smooth(0.30, 0.18, d1) * (ident > 0.42) * painter.smooth(0.98, 0.8, G))
    c = painter.mix(c, r.get('edge', r['high']), painter.smooth(0.9, 1.0, G) * 0.6)
    return c * (1.0 + (painter.vnoise(P * 150, s + 1) - 0.5) * 0.10)[:, None]


def gills(r, P, N, G):
    """Dessous d'un chapeau : lamelles rayonnantes autour des axes donnés (caps : [(centre, axe)])."""
    best = np.full(len(P), 1e9, np.float32)
    ang = np.zeros(len(P), np.float32)
    for center, axis in r['caps']:
        ax = np.asarray(tuple(V(axis).normalized()), np.float32)
        q = P - np.asarray(tuple(center), np.float32)
        d = np.linalg.norm(q, axis=1)
        u = np.asarray(tuple(V(axis).orthogonal().normalized()), np.float32)
        w = np.cross(ax, u)
        a = np.arctan2(q @ w, q @ u)
        m = d < best
        best[m] = d[m]
        ang[m] = a[m]
    stripe = 0.5 + 0.5 * np.sin(ang * r.get('count', 44))
    c = painter.mix(r['low'], r['high'], painter.smooth(0.2, 0.8, stripe))
    return c * (0.9 + 0.2 * painter.smooth(0.0, 1.0, G))[:, None]


def rope_twist(r, P, N, G):
    """Corde ou tresse : torons en biais le long de grad (grad = abscisse en mètres / 1 m)."""
    s = r.get('seed', 0)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.3, 0.7, painter.fbm(P, 30, 3, s)))
    q = P * r.get('twist', 150.0)
    strand = 0.5 + 0.5 * np.sin(q[:, 0] * 0.8 + q[:, 1] + q[:, 2] * 0.6)
    c = c * (0.70 + 0.42 * strand)[:, None]
    return c * (1.0 + (painter.vnoise(P * 260, s + 1) - 0.5) * 0.2)[:, None]


def moss_carpet(r, P, N, G):
    """Tapis de mousse : coussinets serrés, brins, plaques jaunies ; garde le relief sculpté."""
    s = r.get('seed', 0)
    f = painter.fbm(P, r.get('scale', 9), 4, s)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.25, 0.75, f))
    d1, d2, ident = painter.voronoi(P, r.get('tufts', 90), s + 22)
    c = c * (1.20 - 0.66 * d1 + 0.24 * (ident - 0.5))[:, None]
    c = c * (0.86 + 0.28 * painter.vnoise(P * 330, s + 5))[:, None]
    c = painter.mix(c, r.get('dry', (116, 106, 44)), painter.smooth(0.60, 0.80, painter.fbm(P, 6, 3, s + 9)) * r.get('dry_amount', 0.35))
    if 'tip' in r:
        c = painter.mix(c, r['tip'], painter.smooth(0.5, 1.0, G) * 0.6)
    return relief_shade(r, c, P, N)


def strands(r, P, N, G):
    """Mèches pendantes (mousse, lichen, algues) : fibres en long, racine sombre, pointe claire."""
    s = r.get('seed', 0)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.0, 0.8, G + (painter.fbm(P, 20, 3, s) - 0.5) * 0.5))
    f = painter.vnoise(P * np.array([240.0, 30.0, 240.0], np.float32), s + 21)
    c = c * (0.70 + 0.6 * f)[:, None]
    if 'tip' in r:
        c = painter.mix(c, r['tip'], painter.smooth(0.6, 1.0, G) * 0.7)
    return c


def amber(r, P, N, G):
    """Ambre, braise, résine qui luit : veines sombres, cœurs clairs."""
    s = r.get('seed', 0)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.25, 0.8, painter.fbm(P, r.get('scale', 30), 3, s)))
    d1, d2, _ = painter.voronoi(P, r.get('cells', 38), s + 3)
    c = c * (1.0 - r.get('veins', 0.75) * painter.smooth(0.10, 0.0, d2 - d1))[:, None]
    return painter.mix(c, r.get('core', r['high']), painter.smooth(0.5, 0.0, d1) * 0.35)


for _f in (bracket_cap, cap_skin, gills, rope_twist, moss_carpet, strands, amber):
    painter.KINDS[_f.__name__] = _f


# --- Pousses ------------------------------------------------------------------------------

def mound(batch, surf, at, radius, height, seed=1, mat='argile', lumps=8):
    """Coussin bas et irrégulier qui épouse la surface (pour le fondre dans la peau) : plusieurs
    petites bosses, chacune posée selon sa normale. Rend ses (centre, rayon) pour la peinture."""
    rnd = random.Random(seed)
    q, n = surf.near(at)
    u = n.orthogonal().normalized()
    w = n.cross(u)
    centers = [(q, radius)]
    for i in range(lumps):
        a, r = rnd.uniform(0, math.tau), (0.0 if i == 0 else rnd.uniform(0.25, 0.85) ** 0.7) * radius
        c, cn = surf.near(q + (u * math.cos(a) + w * math.sin(a)) * r)
        k = (0.62 if i == 0 else rnd.uniform(0.30, 0.52)) * (1.0 - 0.35 * r / radius)
        cu = cn.orthogonal().normalized()
        hk = height * (1.0 if i == 0 else rnd.uniform(0.55, 0.95))
        kit.ball(batch, mat, c + cn * hk * 0.15, (radius * k * rnd.uniform(0.85, 1.15), hk, radius * k * rnd.uniform(0.85, 1.15)), 12, 8, (cu, cn, cn.cross(cu)))
    return centers


def toadstool(big, tiny, base, up, height, radius, seed=1, cap='chapeau', stem='pied_champi', gill='lamelle', lean=0.2, ring=True):
    """Champignon à chapeau : pied courbe avec anneau, chapeau bombé (peint), lamelles dessous.
    Rend (centre du chapeau, axe) pour la recette des lamelles."""
    rnd = random.Random(seed)
    b, u = V(base), V(up).normalized()
    side = u.orthogonal().normalized()
    side = (side * math.cos(seed * 2.4) + u.cross(side) * math.sin(seed * 2.4)).normalized()
    top = b + u * height + side * height * lean
    axis = (u + side * lean * 0.9).normalized()
    path = kit.curve([b - u * 0.03, b + u * height * 0.5 + side * height * lean * 0.25, top - axis * radius * 0.1], 7)
    kit.tube(tiny, stem, path, [radius * 0.36, radius * 0.24, radius * 0.22, radius * 0.26], 7, 1.0, 0.0, 1.0)
    if ring:
        kit.lathe(tiny, stem, top - axis * radius * 0.55, axis, [(radius * 0.24, 0.0, 0.5), (radius * 0.44, -radius * 0.10, 0.9), (radius * 0.40, -radius * 0.16, 1.0), (radius * 0.22, -radius * 0.04, 0.6)], 8)
    c = top - axis * radius * 0.08
    prof = [(radius * 1.0, 0.0, 1.0), (radius * 0.97, radius * 0.10, 0.9), (radius * 0.84, radius * 0.30, 0.62), (radius * 0.62, radius * 0.47, 0.38), (radius * 0.34, radius * 0.58, 0.16), (0.0, radius * 0.62, 0.0)]
    kit.lathe(big, cap, c, axis, prof, 14)
    kit.lathe(big, gill, c, axis, [(radius * 0.99, 0.004, 1.0), (radius * 0.6, radius * 0.11, 0.5), (radius * 0.2, radius * 0.05, 0.0)], 14)
    return c, axis


def bracket(batch, surf, at, radius, thick, seed=1, mat='polypore', under='polypore_dessous', tilt=0.0, facing=None):
    """Champignon en console : demi-disque qui sort de la surface, dessus bombé et zoné, marge ondulée."""
    rnd = random.Random(seed)
    q, n = surf.near(at)
    if facing is not None:
        n = (n + V(facing)).normalized()
    upv = V((0, 1, 0)) - n * n.y
    upv = upv.normalized() if upv.length > 1e-3 else V((0, 0, -1))
    upv = (upv * math.cos(tilt) + n * math.sin(tilt)).normalized()
    out = (n - upv * n.dot(upv)).normalized()
    side = upv.cross(out)
    na, nr = 13, 6
    top, bottom = [], []
    gt = []
    for i in range(na):
        a = -math.pi * 0.56 + math.pi * 1.12 * i / (na - 1)
        wave = 1.0 + 0.10 * math.sin(a * 5 + seed) + rnd.uniform(-0.04, 0.04)
        for j in range(nr):
            t = j / (nr - 1)
            r = radius * t * wave
            p = q - out * radius * 0.12 + (out * math.cos(a) + side * math.sin(a)) * r
            dome = thick * (1 - t) ** 0.7 * 0.75 + thick * 0.12 * math.sin(t * 9 + seed)
            top.append(p + upv * dome)
            bottom.append(p - upv * thick * (1 - t) * 0.55)
            gt.append(t)
    verts = top + bottom
    faces = []
    for i in range(na - 1):
        for j in range(nr - 1):
            k = i * nr + j
            faces.append((k, k + 1, k + nr + 1, k + nr))
    n0 = len(top)
    tb, fb = [], []
    for i in range(na - 1):
        for j in range(nr - 1):
            k = n0 + i * nr + j
            fb.append((k, k + nr, k + nr + 1, k + 1))
    for i in range(na - 1):   # marge
        faces.append((i * nr + nr - 1, n0 + i * nr + nr - 1, n0 + (i + 1) * nr + nr - 1, (i + 1) * nr + nr - 1))
    for j in range(nr - 1):   # flancs
        faces.append((j, n0 + j, n0 + j + 1, j + 1))
        k = (na - 1) * nr + j
        faces.append((k, k + 1, n0 + k + 1, n0 + k))
    batch.add(mat, verts, faces, gt + [min(1.0, g * 0.6 + 0.4) for g in gt])
    batch.add(under, [v - upv * 0.0005 for v in bottom], [(a - n0, b - n0, c - n0, d - n0) for a, b, c, d in fb], gt)
    return q


def strand(batch, mat, root, down, side, length, width, seed=1, segs=5, wave=0.3, twist=0.7, thick=0.22, g0=0.0, g1=1.0):
    """Mèche pendante : ruban plat qui ondule et vrille un peu, mince à la racine, large au tiers,
    bout arrondi (jamais une pointe droite : sinon on lit des glaçons)."""
    rnd = random.Random(seed)
    d, s = V(down).normalized(), V(side)
    s = s - d * s.dot(d)
    s = s.normalized() if s.length > 1e-4 else d.orthogonal().normalized()
    f = d.cross(s)
    ph, ph2, tw = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(-1, 1) * twist
    verts, grads, faces = [], [], []
    for i in range(segs + 1):
        t = i / segs
        c = V(root) + d * length * t + s * math.sin(t * 5.0 + ph) * wave * width * 1.5 * t + f * math.sin(t * 3.7 + ph2) * wave * width * t
        w = width * (0.30 + 1.25 * math.sin(min(t * 1.3, 1.0) * math.pi) ** 0.8 * (1 - 0.45 * t)) * rnd.uniform(0.8, 1.2)
        if i == segs:
            w = width * 0.16
        a = tw * t
        ws, wf = s * math.cos(a) + f * math.sin(a), f * math.cos(a) - s * math.sin(a)
        verts += [c + ws * w, c + wf * w * thick, c - ws * w, c - wf * w * thick]
        grads += [g0 + (g1 - g0) * t] * 4
    for i in range(segs):
        for k in range(4):
            l = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + l, (i + 1) * 4 + l, (i + 1) * 4 + k))
    faces += [(3, 2, 1, 0), tuple(segs * 4 + k for k in range(4))]
    batch.add(mat, verts, faces, grads)


def hanging(batch, mat, surf, roots, length, width, seed=1, out=0.12, cluster=2, segs=5, wave=0.3, sink=0.012):
    """Mèches qui pendent (mousse, lichen, algues) en grappes : chacune sort de la surface puis tombe,
    à plat contre le corps."""
    rnd = random.Random(seed)
    for at in roots:
        q, n = surf.near(at)
        side = n.cross(V((0, 1, 0)))
        side = side.normalized() if side.length > 1e-3 else V((1, 0, 0))
        for k in range(cluster):
            off = side * rnd.uniform(-1, 1) * width * (1.5 if k else 0.0)
            d = (V((0, -1, 0)) + n * out * rnd.uniform(0.4, 1.4) + side * rnd.uniform(-0.10, 0.10)).normalized()
            g0 = rnd.uniform(0.0, 0.2)
            ln = length * (rnd.uniform(0.8, 1.3) if k == 0 else rnd.uniform(0.4, 0.85))
            strand(batch, mat, q + off - n * sink, d, side, ln, width * rnd.uniform(0.8, 1.25), rnd.randrange(10 ** 6), segs, wave, 0.7, 0.22, g0, min(1.0, g0 + rnd.uniform(0.6, 0.85)))


# --- Sangles, ceintures, cordes -------------------------------------------------------------

def rope(batch, mat, points, radius, n=26, strands=2, sides=4, twist=9.0):
    """Corde à torons torsadés le long des points."""
    path = kit.curve(points, n)
    fr = kit.frames(path)
    length = sum((b - a).length for a, b in zip(path, path[1:]))
    turns = twist * length / (radius * 40)
    for k in range(strands):
        pts = []
        for i, (p, (t, nn, bb)) in enumerate(zip(path, fr)):
            a = math.tau * k / strands + turns * math.tau * i / (n - 1)
            pts.append(p + (nn * math.cos(a) + bb * math.sin(a)) * radius * 0.5)
        kit.tube(batch, mat, pts, radius * 0.62, sides, 1.0, 0.0, 1.0)


def clearance(surf, center=(0, 0.02), margin=0.014):
    """Rend f(point, rayon déjà atteint) -> rayon à garder pour rester hors du corps (jupes, pans)."""
    def f(q, reached):
        a = math.atan2(q.x - center[0], -(q.z - center[1]))
        hit = surf.around(q.y, a, center)
        body = math.hypot(hit.x - center[0], hit.z - center[1])
        return max(reached, body + margin if body > 1e-4 else 0.0)
    return f


def panel(batch, mat, top, length, thick=0.012, flare=0.10, tatter=0.3, seed=1, rows=7, center=(0, 0.02), push=0.0, clear=None, teeth=None, whole=False, narrow=0.0, locks=None, point=0.0):
    """Pan de jupe : pend des points « top » (le long de la ceinture), s'évase, bas déchiré.
    clear : fonction de clearance() pour passer par-dessus le corps. Rend les points du bas."""
    rnd = random.Random(seed)
    n = len(top)
    cx, cz = center
    lens = []
    waves = teeth or rnd.choice((2, 3, 4))
    phase = rnd.uniform(0, 3)
    for i in range(n):
        f = i / (n - 1)
        notch = abs(math.sin(f * math.pi * waves + phase))
        lens.append(length * (1.0 - tatter * notch * rnd.uniform(0.5, 1.0)) * (0.92 + 0.08 * math.sin(f * math.pi)) * (1.0 - point * abs(f * 2 - 1) ** 1.5))
    if locks:   # bas en mèches pointues inégales (fourrure) : locks = (colonnes min, max) par mèche
        i = 0
        while i < n:
            w = rnd.randint(*locks)
            k = rnd.uniform(0.72, 1.0)
            for j in range(i, min(i + w, n)):
                u = abs((j - i) / max(w - 1, 1) * 2 - 1)
                lens[j] = length * k * (1.0 - tatter * u ** 0.8)
            i += w - 1 if w > 2 else w
    outer, inner, grads = [], [], []
    reached = [0.0] * n
    for j in range(rows):
        t = j / (rows - 1)
        for i, p in enumerate(top):
            p = V(p)
            radial = V((p.x - cx, 0, p.z - cz))
            r0 = radial.length
            radial.normalize()
            wave = math.sin(i * 1.7 + seed) * 0.012 * t
            y = p.y - lens[i] * t
            r = r0 + flare * lens[i] * t ** 1.3 + wave + push * math.sin(t * math.pi)
            if clear is not None:
                reached[i] = clear(V((cx + radial.x * r, y, cz + radial.z * r)), reached[i])
                r = max(r, reached[i])
            q = V((cx + radial.x * r, y, cz + radial.z * r))
            outer.append(q + radial * thick * 0.5)
            inner.append(q - radial * thick * 0.5)
            grads.append(t)
    if narrow:   # le pan se resserre vers le bas, autour de sa colonne du milieu
        for j in range(rows):
            t = j / (rows - 1)
            cm = (outer[j * n + (n - 1) // 2] + outer[j * n + n // 2]) / 2
            for i in range(n):
                k = j * n + i
                shift = (cm - outer[k]) * narrow * t
                shift.y = 0.0
                outer[k] = outer[k] + shift
                inner[k] = inner[k] + shift
    verts = outer + inner
    faces = []
    N = len(outer)
    for j in range(rows - 1):
        for i in range(n - 1):
            k = j * n + i
            faces.append((k, k + 1, k + n + 1, k + n))
            faces.append((N + k, N + k + n, N + k + n + 1, N + k + 1))
    for i in range(n - 1):
        faces.append((i, N + i, N + i + 1, i + 1))
        k = (rows - 1) * n + i
        faces.append((k, k + 1, N + k + 1, N + k))
    for j in range(rows - 1):
        k = j * n
        faces.append((k, k + n, N + k + n, N + k))
        k = j * n + n - 1
        faces.append((k, N + k, N + k + n, k + n))
    batch.add(mat, verts, faces, grads + grads)
    return outer if whole else outer[(rows - 1) * n:]


def _stitching(m, c, P, N, G):
    """Coutures peintes : points de fil le long de lignes (bords d'une sangle), avec leur trou sombre."""
    out = c
    for line in m['lines']:
        d, along = kit.seg_dist(P, line)
        w = m.get('width', 0.005)
        step = m.get('step', 0.034)
        dash = painter.smooth(-0.15, 0.25, np.sin(along * 2 * math.pi / step))
        out = painter.mix(out, out * 0.55, painter.smooth(w * 2.6, w * 1.2, d) * 0.7)
        out = painter.mix(out, np.asarray(m.get('color', (196, 172, 124)), np.float32) * (0.85 + 0.3 * painter.vnoise(P * 300, 3))[:, None], painter.smooth(w, w * 0.55, d) * dash)
    return out


def _veins(m, c, P, N, G):
    """Veines de minerai (ou de sève, de lave) qui rayonnent autour de centres : filets le long de
    cellules tordues, plus denses près du centre."""
    s = m.get('seed', 3)
    q = P + (np.stack([painter.vnoise(P * 14, s), painter.vnoise(P * 14, s + 1), painter.vnoise(P * 14, s + 2)], 1) - 0.5) * 0.05
    d1, d2, _ = painter.voronoi(q, m.get('scale', 22), s + 3)
    a = np.zeros(len(P), np.float32)
    for center, radius in m['spots']:
        a = np.maximum(a, painter.smooth(radius, radius * 0.2, np.linalg.norm(P - np.asarray(tuple(center), np.float32), axis=1)))
    line = painter.smooth(m.get('width', 0.07) * (0.35 + 0.65 * a), 0.0, d2 - d1)
    halo = painter.smooth(m.get('width', 0.07) * 3.5, 0.0, d2 - d1) * 0.25
    return painter.mix(c, m['color'], np.clip((line + halo) * a * m.get('opacity', 0.9), 0, 1))


MARKS['stitching'] = _stitching
MARKS['veins'] = _veins


def seams(info, width, part=0.34):
    """Les deux lignes de couture d'une bande faite par kit.ribbon."""
    return [[q + s * side * width * part for q, n, t, side in info] for s in (-1, 1)]


def stud(batch, mat, at, normal, r):
    """Clou à tête bombée, léger (6 pans)."""
    kit.lathe(batch, mat, at, normal, [(r, -r * 0.3, 0.2), (r * 0.85, r * 0.35, 0.7), (0.0, r * 0.6, 1.0)], 6)


def studs(batch, mat, info, count, r, start=0.0):
    """count clous régulièrement espacés le long d'une bande de kit.ribbon."""
    n = len(info)
    for k in range(count):
        q, nn, t, s = info[int((start + (k + 0.5) / count) * n) % n]
        stud(batch, mat, q, nn, r)


def grid_point(grid, n, u, v):
    """Point d'un pan (rendu par panel avec whole=True) : u en travers (0..1), v vers le bas (0..1)."""
    rows = len(grid) // n
    fi, fj = u * (n - 1), v * (rows - 1)
    i, j = min(int(fi), n - 2), min(int(fj), rows - 2)
    a, b = fi - i, fj - j
    p00, p10, p01, p11 = grid[j * n + i], grid[j * n + i + 1], grid[(j + 1) * n + i], grid[(j + 1) * n + i + 1]
    return (p00 * (1 - a) + p10 * a) * (1 - b) + (p01 * (1 - a) + p11 * a) * b


def pouch(batch, tiny, surf, at, size, mat='cuir_pan', cord='corde', knob='os_crane', seed=1):
    """Bourse de cuir pendue à la ceinture : sac ventru, rabat, bouton d'os."""
    q, n = surf.near(at)
    c = q + n * size * 0.75 - V((0, size * 1.1, 0))
    side = n.cross(V((0, 1, 0))).normalized()
    kit.ball(batch, mat, c, (size, size * 1.05, size * 0.72), 12, 8, (side, V((0, 1, 0)), n))
    kit.ball(batch, mat, c + V((0, size * 0.55, 0)) + n * size * 0.12, (size * 0.92, size * 0.5, size * 0.72), 12, 6, (side, V((0, 1, 0)), n))
    kit.ball(tiny, knob, c + n * size * 0.74 + V((0, size * 0.2, 0)), size * 0.16, 6, 4)
    kit.tube(tiny, cord, [q + n * 0.012 + V((0, 0.02, 0)), c + V((0, size * 1.0, 0)) + n * size * 0.1], 0.007, 5)
    return c


def nest(big, tiny, surf, at, radius, seed=1, twig='brindille', egg='oeuf', floor='nid_fond', eggs=3):
    """Nid : brindilles tressées en couronne, fond d'herbe sèche, œufs. Posé dans la mousse."""
    rnd = random.Random(seed)
    q, n = surf.near(at)
    axis = (V((0, 1, 0)) * 0.85 + n * 0.5).normalized()
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    c = q + axis * radius * 0.12
    for k in range(11):
        rr, hh = radius * rnd.uniform(0.8, 1.1), radius * rnd.uniform(-0.12, 0.42)
        a0, span, tilt = rnd.uniform(0, math.tau), rnd.uniform(1.6, 3.4), rnd.uniform(-0.25, 0.25)
        pts = []
        for i in range(8):
            a = a0 + span * i / 7
            pts.append(c + (u * math.cos(a) + w * math.sin(a)) * rr + axis * (hh + math.sin(a - a0) * tilt * radius * 0.5))
        kit.tube(tiny, twig, pts, [0.003, 0.0065, 0.0065, 0.003], 3, 1.0, rnd.uniform(0, 0.4), rnd.uniform(0.6, 1.0))
    kit.lathe(big, floor, c, axis, [(radius * 0.86, radius * 0.16, 1.0), (radius * 0.5, radius * 0.02, 0.5), (0.0, -radius * 0.02, 0.0)], 10)
    for k in range(eggs):
        a = math.tau * k / eggs + 0.5
        e = c + (u * math.cos(a) + w * math.sin(a)) * radius * 0.30 + axis * radius * 0.22
        ax = (axis + (u * math.cos(a * 2.3) + w * math.sin(a * 1.7)) * 0.6).normalized()
        eu = ax.orthogonal().normalized()
        kit.ball(tiny, egg, e, (radius * 0.27, radius * 0.36, radius * 0.27), 7, 5, (eu, ax, ax.cross(eu)))
    return c


# --- Fer, chaînes, pierre -----------------------------------------------------------------

def chain_links(batch, mat, points, link=0.06, wire=0.009, normals=None, seg=8, sides=4):
    """Chaîne légère : un maillon allongé par point, à plat puis de chant ; normals : normale de la
    surface à chaque point, pour qu'elle repose dessus."""
    pts = [V(p) for p in points]
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        base = V(normals[i]) if normals else t.orthogonal()
        base = (base - t * base.dot(t)).normalized()
        kit.torus(batch, mat, p, base if i % 2 == 0 else t.cross(base), link / 3.0, wire, seg, sides, 1.5, t)


def hang_chain(batch, mat, top, count, link=0.06, wire=0.009, down=(0, -1, 0), sway=(0, 0, 0)):
    """Bout de chaîne qui pend (count >= 2 maillons). Rend le point sous le dernier maillon."""
    d = V(down).normalized()
    pts = [V(top) + d * link * 0.72 * (i + 0.5) + V(sway) * (i / max(count - 1, 1)) ** 2 for i in range(count)]
    chain_links(batch, mat, pts, link, wire)
    return pts[-1] + d * link * 0.45


def cuff(batch, mat, surf, y0, y1, margin=0.006, thick=0.012, center=(0, 0), sides=16, grad=0.5):
    """Bracelet (fer, cuir) qui suit la section du membre entre y0 (haut) et y1 (bas).
    Rend les points du dehors, à mi-hauteur : (point, direction vers le dehors)."""
    top, bottom = surf.ring(y0, sides, center)[:-1], surf.ring(y1, sides, center)[:-1]
    base = V((center[0], 0, center[1]))
    verts, faces, mids = [], [], []
    for k in range(sides):
        qa, qb = top[k], bottom[k]
        a = math.tau * k / sides
        r = V((math.sin(a), 0, -math.cos(a)))
        rad = max(math.hypot(qa.x - center[0], qa.z - center[1]), math.hypot(qb.x - center[0], qb.z - center[1])) + margin
        bevel = abs(y0 - y1) * 0.12
        verts += [base + r * (rad - margin * 3) + V((0, y0, 0)), base + r * (rad + thick * 0.6) + V((0, y0, 0)), base + r * (rad + thick) + V((0, y0 - bevel, 0)),
                  base + r * (rad + thick) + V((0, y1 + bevel, 0)), base + r * (rad + thick * 0.6) + V((0, y1, 0)), base + r * (rad - margin * 3) + V((0, y1, 0))]
        mids.append((base + r * (rad + thick) + V((0, (y0 + y1) / 2, 0)), r))
    for k in range(sides):
        l = (k + 1) % sides
        for j in range(6):
            faces.append((k * 6 + j, l * 6 + j, l * 6 + (j + 1) % 6, k * 6 + (j + 1) % 6))
    batch.add(mat, verts, faces, [grad] * len(verts))
    return mids


def shackle(big, tiny, surf, y0, y1, metal='metal_fer', links=3, center=(0, 0), at=4, down=(0, -1, 0), link=0.055, sway=(0, 0, 0), chain='metal_chaine'):
    """Fer de forçat : bracelet, charnière, rivets, anneau et bout de chaîne brisée qui pend."""
    mids = cuff(big, metal, surf, y0, y1, 0.006, 0.013, center, 16)
    q, r = mids[at % 16]
    kit.torus(tiny, chain, q + r * 0.014, r.cross(V((0, 1, 0))), 0.02, 0.0065, 8, 4)
    end = hang_chain(tiny, chain, q + r * 0.016 - V((0, 0.012, 0)), links, link, 0.008, down, sway) if links >= 2 else q
    q2, r2 = mids[(at + 8) % 16]
    kit.tube(tiny, chain, [q2 + r2 * 0.004 + V((0, abs(y0 - y1) * 0.42, 0)), q2 + r2 * 0.004 - V((0, abs(y0 - y1) * 0.42, 0))], 0.012, 6)
    for k in (2, 6, 10, 14):
        qk, rk = mids[(at + k) % 16]
        stud(tiny, chain, qk, rk, 0.011)
    return end


def slab(batch, mat, top, down, normal, width, height, thick, seed=1, grad=0.5):
    """Plaque de pierre taillée à éclats (ardoise) : polygone irrégulier, épais, coins cassés."""
    rnd = random.Random(seed)
    d, n = V(down).normalized(), V(normal)
    n = (n - d * n.dot(d)).normalized()
    s = d.cross(n)
    w, hgt = width / 2, height
    outline = [(-w * rnd.uniform(0.84, 0.96), 0.0), (w * rnd.uniform(0.84, 0.96), 0.0), (w * rnd.uniform(0.96, 1.04), hgt * rnd.uniform(0.3, 0.5)),
               (w * rnd.uniform(0.78, 0.95), hgt * rnd.uniform(0.80, 0.9)), (w * rnd.uniform(-0.3, 0.3), hgt * rnd.uniform(0.98, 1.08)),
               (-w * rnd.uniform(0.78, 0.95), hgt * rnd.uniform(0.80, 0.9)), (-w * rnd.uniform(0.96, 1.04), hgt * rnd.uniform(0.3, 0.5))]
    m = len(outline)
    front = [V(top) + s * x + d * y + n * thick * 0.5 for x, y in outline]
    back = [V(top) + s * x * 1.04 + d * y * 1.02 - n * thick * 0.5 for x, y in outline]
    faces = [tuple(range(m)), tuple(range(2 * m - 1, m - 1, -1))] + [(k, m + k, m + (k + 1) % m, (k + 1) % m) for k in range(m)]
    batch.add(mat, front + back, faces, [grad] * (2 * m))
    return V(top) + d * hgt * 0.5 + n * thick * 0.5


def lantern(big, tiny, top, size, metal='metal_fer', light='lueur_lanterne', crystal=True, seed=1):
    """Lanterne de mine pendue à son anneau : chapeau, quatre montants, fond, et la lueur dedans."""
    t = V(top)
    U = V((0, 1, 0))
    kit.torus(tiny, metal, t - U * size * 0.16, (1, 0, 0), size * 0.17, size * 0.035, 8, 4)
    cap = t - U * size * 0.42
    kit.lathe(big, metal, cap, U, [(size * 0.10, size * 0.14, 0.8), (size * 0.16, size * 0.06, 0.6), (size * 0.44, -size * 0.10, 0.4), (size * 0.47, -size * 0.16, 0.3), (size * 0.36, -size * 0.17, 0.2)], 8)
    floor = cap - U * size * 1.02
    kit.lathe(big, metal, floor, U, [(size * 0.36, size * 0.05, 0.3), (size * 0.44, size * 0.03, 0.4), (size * 0.44, -size * 0.05, 0.5), (size * 0.2, -size * 0.10, 0.6)], 8)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        r = V((math.cos(a), 0, math.sin(a))) * size * 0.39
        kit.tube(tiny, metal, [cap + r - U * size * 0.14, floor + r + U * size * 0.04], size * 0.035, 4)
    mid = (cap + floor) / 2 - U * size * 0.02
    kit.torus(tiny, metal, mid, U, size * 0.40, size * 0.028, 8, 3)
    if crystal:
        kit.crystal(big, light, floor + U * size * 0.06, (0.08, 1, 0.05), size * 0.74, size * 0.19, 6, 0.3)
        kit.crystal(big, light, floor + U * size * 0.06 + V((size * 0.12, 0, size * 0.06)), (0.5, 1, 0.3), size * 0.45, size * 0.12, 5, 0.8)
        kit.crystal(big, light, floor + U * size * 0.06 - V((size * 0.12, 0, size * 0.04)), (-0.5, 1, -0.2), size * 0.38, size * 0.11, 5, 0.1)
    else:
        kit.ball(big, light, mid - U * size * 0.05, (size * 0.24, size * 0.36, size * 0.24), 8, 6)
    return floor


def crystals(batch, mat, surf, at, size, count=7, seed=1, lean=(0, 0, 0), spread=0.8):
    """Gerbe de cristaux plantée dans la surface, penchée vers « lean »."""
    q, n = surf.near(at)
    d = (n + V(lean)).normalized()
    kit.crystal_cluster(batch, mat, q - d * size * 0.04, d, size, count, spread, seed)
    return q, d


def pick(big, tiny, handle, head_dir, normal, wood='bois_manche', metal='metal_fer', radius=0.026, span=0.36):
    """Pic de mineur : manche le long des points « handle » (le fer au premier point), fer courbe à
    deux pointes dans le plan (head_dir, manche)."""
    pts = kit.curve(handle, 10)
    kit.tube(big, wood, pts, [radius * 1.25, radius, radius * 0.95, radius * 1.1], 7, 1.0, 0.0, 1.0)
    top = pts[0]
    ax = (pts[0] - pts[1]).normalized()
    hd = V(head_dir)
    hd = (hd - ax * hd.dot(ax)).normalized()
    arc = [top + hd * span * u * 0.5 - ax * span * 0.13 * u * u for u in (-1.0, -0.6, -0.25, 0.0, 0.25, 0.6, 1.0)]
    kit.tube(big, metal, kit.curve(arc, 11), [0.004, radius * 0.75, radius * 1.15, radius * 1.45, radius * 1.15, radius * 0.75, 0.004], 6, 0.62, 0.0, 1.0)
    kit.lathe(big, metal, top - ax * radius * 0.9, ax, [(radius * 1.5, 0.0, 0.4), (radius * 1.75, radius * 0.5, 0.5), (radius * 1.75, radius * 1.6, 0.5), (radius * 1.3, radius * 2.2, 0.6)], 8)
    return top


def block(batch, mat, center, normal, tangent, width, height, thick, bevel=0.22, grad=0.5):
    """Plaque forgée : pavé à bords rabattus posé sur une surface (tangent : sens de la largeur)."""
    n, t = V(normal).normalized(), V(tangent)
    t = (t - n * t.dot(n)).normalized()
    s = n.cross(t)
    c = V(center)
    verts = []
    for k, h in ((1.0, -thick * 0.4), (1.0, thick * 0.55), (1.0 - bevel, thick)):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(c + t * sx * width / 2 * k + s * sy * height / 2 * k + n * h)
    faces = [(i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k) for i in range(2) for k in range(4)] + [(8, 9, 10, 11), (3, 2, 1, 0)]
    batch.add(mat, verts, faces, [grad] * 12)


def key(batch, mat, top, length, side, facing):
    """Grosse clé de fer pendue par son anneau."""
    t, s, f = V(top), V(side).normalized(), V(facing).normalized()
    D = V((0, -1, 0))
    kit.torus(batch, mat, t + D * 0.02, f, 0.02, 0.0065, 8, 4)
    kit.tube(batch, mat, [t + D * 0.04, t + D * length], 0.0075, 5)
    block(batch, mat, t + D * (length - 0.02) + s * 0.02, f, s, 0.03, 0.035, 0.006)


# --- Mer : filet, balanes, étoile, crête, toile rayée -----------------------------------------

def net(batch, mat, surf, control, width, mesh=0.11, lift=0.008, radius=0.004, samples=96, across=4):
    """Filet de pêche drapé : deux familles de fils en biais (mailles en losange) entre les deux
    bords d'une bande qui épouse le corps. Rend les deux bords (listes de points)."""
    info = kit.ribbon(kit.Batch(), 'x', surf, control, 0.02, 0.002, 0.0, samples)
    n = len(info)
    length = sum((info[i + 1][0] - info[i][0]).length for i in range(n - 1))
    count = max(4, int(length / mesh))

    def at(s, t):   # s : 0..1 le long de la boucle ; t : -0.5..0.5 en travers
        f = (s % 1.0) * (n - 1)
        i = min(int(f), n - 2)
        q = info[i][0].lerp(info[i + 1][0], f - i)
        side = info[i][3].lerp(info[i + 1][3], f - i).normalized()
        hit, nn = surf.near(q + side * t * width)
        return hit + nn * lift

    slope = width / length
    for k in range(count):
        for sign in (1, -1):
            kit.tube(batch, mat, [at(k / count + sign * (j / across - 0.5) * slope, j / across - 0.5) for j in range(across + 1)], radius, 3)
    return [[at(i / (samples // 2 - 1), t) for i in range(samples // 2)] for t in (-0.5, 0.5)]


def barnacles(batch, mat, surf, center, radius, count, seed=1, size=(0.014, 0.03), sides=5):
    """Colonie de balanes : petits cônes à cratère plantés dans la surface. Rend [(point, rayon)]."""
    rnd = random.Random(seed)
    spots = []
    for _ in range(count):
        q, n = surf.near(V(center) + V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * radius * 0.5)
        r = rnd.uniform(*size)
        ax = (n + V((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)))).normalized()
        kit.lathe(batch, mat, q - ax * r * 0.25, ax, [(r, 0.0, 0.0), (r * 0.74, r * 0.75, 0.55), (r * 0.46, r * 1.0, 1.0), (r * 0.30, r * 0.55, 0.36)], sides)
        spots.append((q, r * 1.7))
    return spots


def starfish(batch, surf, at, size, seed=1, mat='etoile', turn=0.3):
    """Étoile de mer agrippée à la surface : cinq bras dodus qui en suivent le galbe."""
    q, n = surf.near(at)
    u = n.orthogonal().normalized()
    w = n.cross(u)
    for k in range(5):
        a = math.tau * k / 5 + turn
        d, s = u * math.cos(a) + w * math.sin(a), u * math.cos(a + 1.57) + w * math.sin(a + 1.57)
        pts = []
        for j in range(5):
            f = j / 4
            hit, hn = surf.near(q + d * size * f + s * math.sin(f * 2.2 + k + seed) * size * 0.10)
            pts.append(hit + hn * size * 0.035)
        kit.tube(batch, mat, pts, [size * 0.19, size * 0.16, size * 0.115, size * 0.075, size * 0.035], 6, 1.0, 0.15, 1.0)
    kit.ball(batch, mat, q + n * size * 0.05, (size * 0.23, size * 0.14, size * 0.23), 8, 4, (u, n, w), 0.0)
    return q


def crest(spines, web, surf, control, heights, lean=(0, 0, 0.5), count=9, thick=0.006, spine_mat='epine', web_mat='voile'):
    """Crête dorsale : épines plantées le long d'une ligne, voile tendu entre elles, bord festonné."""
    line = [surf.near(p) for p in kit.curve(control, count)]
    hs = kit._radii(list(heights), count)
    base, tips, dirs = [], [], []
    for (q, n), hgt in zip(line, hs):
        d = (n + V(lean)).normalized()
        base.append(q - d * 0.015)
        tips.append(q + d * hgt)
        dirs.append(d)
        kit.tube(spines, spine_mat, [q - d * 0.02, q + d * hgt * 0.5, q + d * hgt * 1.05], [0.014, 0.010, 0.003], 4, 1.0, 0.0, 1.0)
    for i in range(count - 1):
        a0, a1 = base[i], base[i + 1]
        t0, t1 = a0 + (tips[i] - a0) * 0.93, a1 + (tips[i + 1] - a1) * 0.93
        mid = (a0 + a1) / 2 + ((t0 - a0) + (t1 - a1)) / 2 * 0.72
        side = (a1 - a0).cross(dirs[i]).normalized() * thick * 0.5
        front = [a0 + side, a1 + side, t1 + side, mid + side, t0 + side]
        back = [p - side * 2 for p in front]
        web.add(web_mat, front + back, [(0, 1, 2, 3), (0, 3, 4), (8, 7, 6, 5), (9, 8, 5)] + [(k, 5 + k, 5 + (k + 1) % 5, (k + 1) % 5) for k in range(5)], [0.0, 0.0, 1.0, 0.7, 1.0] * 2)
    return base, tips


def striped_cloth(r, P, N, G):
    """Toile à voile rayée : trame, bandes en éventail autour du corps, bas trempé et sali (grad 1)."""
    s = r.get('seed', 0)
    c = painter.cloth(r, P, N, G)
    cx, cz = r.get('center', (0, 0.02))
    a = np.arctan2(P[:, 0] - cx, -(P[:, 2] - cz))
    band = painter.smooth(0.15, 0.3, np.sin(a * r.get('count', 11) + 0.6 + (painter.fbm(P, 9, 2, s + 4) - 0.5) * 0.5))
    c = painter.mix(c, np.asarray(r.get('stripe', (140, 52, 44)), np.float32) * (0.8 + 0.4 * painter.fbm(P, 30, 3, s + 5))[:, None], band * r.get('fade', 0.8))
    wet = painter.smooth(0.55, 1.0, G + (painter.fbm(P, 12, 3, s + 6) - 0.5) * 0.4)
    return painter.mix(c, c * np.asarray(r.get('wet', (0.55, 0.66, 0.6)), np.float32), wet * 0.8)


def fin_web(r, P, N, G):
    """Voile de nageoire : sombre au pied (grad 0), vive au bord (grad 1), rayons et mouchetures."""
    s = r.get('seed', 0)
    c = painter.mix(r['low'], r['high'], painter.smooth(0.05, 0.95, G + (painter.fbm(P, 16, 3, s) - 0.5) * 0.3))
    c = c * (0.82 + 0.36 * painter.vnoise(P * np.array([150.0, 16.0, 150.0], np.float32), s + 2))[:, None]
    d1, _, ident = painter.voronoi(P, 40, s + 3)
    c = painter.mix(c, r.get('dot', r['low']), painter.smooth(0.3, 0.16, d1) * (ident > 0.6) * 0.7)
    return painter.mix(c, r.get('edge', r['high']), painter.smooth(0.9, 1.0, G) * 0.6)


for _f in (striped_cloth, fin_web):
    painter.KINDS[_f.__name__] = _f


def knot(batch, mat, at, normal, size, seed=1):
    """Gros nœud de cordage : deux boucles croisées et deux bouts qui pendent, effilochés."""
    rnd = random.Random(seed)
    q, n = V(at), V(normal).normalized()
    s = n.cross(V((0, 1, 0))).normalized()
    U = V((0, 1, 0))
    for sx in (-1, 1):
        kit.torus(batch, mat, q + s * sx * size * 0.42 + n * size * 0.25, (n + s * sx * 0.6 + U * 0.3 * sx).normalized(), size * 0.5, size * 0.21, 10, 5)
    kit.ball(batch, mat, q + n * size * 0.35, (size * 0.42, size * 0.36, size * 0.36), 8, 5)
    for sx, ln in ((-1, 2.6), (1, 1.9)):
        p0 = q + s * sx * size * 0.2 + n * size * 0.3 - U * size * 0.2
        pts = [p0, p0 - U * size * ln * 0.5 + s * sx * size * 0.25 + n * size * 0.1, p0 - U * size * ln + s * sx * size * 0.15]
        kit.tube(batch, mat, kit.curve(pts, 6), [size * 0.2, size * 0.19, size * 0.26], 5, 1.0, 0.0, 1.0)


def frond(batch, mat, surf, control, width, seed=1, n=20, lift=0.004, thick=0.007):
    """Lame de varech posée sur le corps : ruban de largeur inégale, qui serpente et suit la surface."""
    rnd = random.Random(seed)
    path = kit.curve(control, n)
    ph = rnd.uniform(0, 6.3)
    verts, grads, faces = [], [], []
    for i, pt in enumerate(path):
        f = i / (n - 1)
        q, nn = surf.near(pt)
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = nn.cross(t).normalized()
        w = width * (0.35 + 0.9 * math.sin(f * math.pi) ** 0.6) * (0.8 + 0.4 * math.sin(i * 1.9 + ph))
        q = q + side * math.sin(i * 0.9 + ph) * width * 0.3
        for sx in (-1, 1):
            hit, hn = surf.near(q + side * sx * w / 2)
            verts.append(hit + hn * lift)
            grads.append(f)
        hit, hn = surf.near(q)
        verts.append(hit + hn * (lift + thick))
        grads.append(f)
    for i in range(n - 1):
        a, b = i * 3, (i + 1) * 3
        faces += [(a, a + 2, b + 2, b), (a + 2, a + 1, b + 1, b + 2), (a + 1, a, b, b + 1)]
    faces += [(0, 1, 2), ((n - 1) * 3, (n - 1) * 3 + 2, (n - 1) * 3 + 1)]
    batch.add(mat, verts, faces, grads)


BODY_DEPTH = 1.02   # profondeur maximale du corps : celle du troll actuel (0,89) plus 15 %


def fit_depth(piece, glb, exported, limit=BODY_DEPTH):
    """Ramène une pièce finie à la profondeur permise (z du jeu, autour de z = 0) puis réécrit
    le glb : le dos voûté et la tête portée en avant restent dans le gabarit du jeu. Se fait après
    la peinture : la texture tient aux UV et ne bouge pas. Rend le facteur appliqué."""
    ob = bpy.data.objects[piece]
    world = ob.matrix_world
    depth = [(world @ v.co).y for v in ob.data.vertices]   # la profondeur du jeu est l'axe y de Blender
    factor = min(1.0, limit / (max(depth) - min(depth)))
    if factor < 1.0:
        ob.data.transform(world.inverted() @ Matrix.Diagonal((1.0, factor, 1.0, 1.0)) @ world)
        ob.data.update()
        forme.export([bpy.data.objects[name] for name in exported], glb)
    return factor
