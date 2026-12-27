"""Modelage détaillé, en complément de tools/blender/forme.py du jeu.

Toutes les coordonnées sont celles du jeu (y en haut, -z devant, mètres). Les petites pièces
s'accumulent par matière dans un Batch, puis deviennent un objet Blender par matière. L'attribut
de sommet « grad » (0 à 1) dit à la peinture où l'on est le long d'une forme (pied d'une mèche,
pointe d'une corne...). Le nom d'une matière décide de sa peinture (painter.py) et, pour le jeu,
de sa zone : « metal… » brille, « lueur… » éclaire ; ne pas commencer un nom par tunique, galon,
braies, chaperon, peau, cheveux, robe, tapis ou crins (le jeu teinte ces zones).
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import forme  # du jeu : mettre <jeu>/tools/blender dans sys.path avant d'importer kit

UP = Vector((0, 1, 0))


def game(p):
    """Du repère de Blender (z en haut) à celui du jeu."""
    return Vector((p[0], p[2], -p[1]))


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def build(name, verts, faces, mat, grads=None, recalc=True):
    """Objet Blender à partir de sommets en repère du jeu."""
    data = bpy.data.meshes.new(name)
    data.from_pydata([forme.vec(v) for v in verts], [], faces)
    data.validate()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(data)
        bm.free()
    data.materials.append(material(mat))
    if grads is not None:
        attr = data.attributes.new('grad', 'FLOAT', 'POINT')
        attr.data.foreach_set('value', np.asarray(grads, dtype=np.float32))
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return ob


class Batch:
    """Accumule des formes par matière ; objects() en fait un objet par matière."""

    def __init__(self):
        self.parts = {}

    def add(self, mat, verts, faces, grads=None):
        vs, fs, gs = self.parts.setdefault(mat, ([], [], []))
        base = len(vs)
        vs.extend(Vector(v) for v in verts)
        fs.extend(tuple(base + i for i in f) for f in faces)
        gs.extend(grads if grads is not None else [0.0] * len(verts))

    def objects(self, prefix):
        out = [build('%s_%s' % (prefix, mat), vs, fs, mat, gs) for mat, (vs, fs, gs) in self.parts.items()]
        self.parts = {}
        return out


# --- Courbes et tubes -------------------------------------------------------

def curve(points, n=16):
    """Courbe lisse (Catmull-Rom) passant par les points, rééchantillonnée en n points."""
    pts = [Vector(p) for p in points]
    if len(pts) < 3:
        return [pts[0].lerp(pts[-1], i / (n - 1)) for i in range(n)]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    segs = len(pts) - 1
    out = []
    for i in range(n):
        s = i / (n - 1) * segs
        k = min(int(s), segs - 1)
        t = s - k
        p0, p1, p2, p3 = ext[k:k + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    return out


def frames(points):
    """(tangente, normale, binormale) le long d'un chemin, sans vrille."""
    pts = [Vector(p) for p in points]
    tans = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    n = UP if abs(tans[0].dot(UP)) < 0.9 else Vector((1, 0, 0))
    out = []
    for t in tans:
        n = (n - t * n.dot(t))
        if n.length < 1e-6:
            n = t.orthogonal()
        n.normalize()
        out.append((t, n, t.cross(n)))
    return out


def _radii(radii, n):
    if isinstance(radii, (int, float)):
        return [radii] * n
    if len(radii) == n:
        return list(radii)
    out = []
    for i in range(n):
        s = i / max(n - 1, 1) * (len(radii) - 1)
        k = min(int(s), len(radii) - 2)
        out.append(radii[k] + (radii[k + 1] - radii[k]) * (s - k))
    return out


def tube(batch, mat, points, radii, sides=8, flat=1.0, g0=0.0, g1=1.0, twist=0.0, ridges=0.0):
    """Tube le long des points ; radii : nombre, ou liste (répartie). flat : aplati ;
    ridges : annelures (cornes, défenses)."""
    pts = [Vector(p) for p in points]
    rs = _radii(radii, len(pts))
    verts, grads, faces = [], [], []
    for i, (p, (t, n, b), r) in enumerate(zip(pts, frames(pts), rs)):
        f = i / max(len(pts) - 1, 1)
        rr = r * (1.0 + ridges * math.sin(i * 2.4))
        for k in range(sides):
            a = math.tau * k / sides + twist * f
            verts.append(p + n * math.cos(a) * rr + b * math.sin(a) * rr * flat)
            grads.append(g0 + (g1 - g0) * f)
    for i in range(len(pts) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((i * sides + k, i * sides + l, (i + 1) * sides + l, (i + 1) * sides + k))
    for end, p, g in ((0, pts[0], g0), (len(pts) - 1, pts[-1], g1)):
        c = len(verts)
        verts.append(p)
        grads.append(g)
        for k in range(sides):
            faces.append((end * sides + k, end * sides + (k + 1) % sides, c))
    batch.add(mat, verts, faces, grads)


def spike(batch, mat, foot, tip, r, sides=6, g0=0.0, g1=1.0):
    """Cône du pied à la pointe (dents, griffes, épines)."""
    a, b = Vector(foot), Vector(tip)
    d = (b - a).normalized()
    side = d.orthogonal().normalized()
    up = d.cross(side)
    verts = [a + (side * math.cos(math.tau * k / sides) + up * math.sin(math.tau * k / sides)) * r for k in range(sides)]
    verts += [b, a]
    faces = [(k, (k + 1) % sides, sides) for k in range(sides)] + [(k, (k + 1) % sides, sides + 1) for k in range(sides)]
    batch.add(mat, verts, faces, [g0] * sides + [g1, g0])


def horn(batch, mat, points, r0, r1=0.004, sides=10, n=14, ridges=0.04, g0=0.0, g1=1.0):
    """Corne ou défense courbe, annelée, du pied épais à la pointe."""
    path = curve(points, n)
    radii = [r0 + (r1 - r0) * (i / (n - 1)) ** 0.9 for i in range(n)]
    tube(batch, mat, path, radii, sides, 1.0, g0, g1, 0.0, ridges)


def lathe(batch, mat, center, axis, profile, sides=12):
    """Solide de révolution. profile : (rayon, hauteur le long de l'axe, grad)."""
    c, ax = Vector(center), Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    w = ax.cross(u)
    verts, grads, faces = [], [], []
    for r, h, g in profile:
        for k in range(sides):
            a = math.tau * k / sides
            verts.append(c + ax * h + (u * math.cos(a) + w * math.sin(a)) * max(r, 0.0004))
            grads.append(g)
    for i in range(len(profile) - 1):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((i * sides + k, i * sides + l, (i + 1) * sides + l, (i + 1) * sides + k))
    faces.append(tuple(range(sides)))
    faces.append(tuple((len(profile) - 1) * sides + k for k in range(sides)))
    batch.add(mat, verts, faces, grads)


def ball(batch, mat, center, radii, sides=10, rings=6, axes=None, grad=None):
    """Ellipsoïde ; axes : trois vecteurs (droite, haut, avant) pour le tourner."""
    c = Vector(center)
    ax = [Vector(a).normalized() for a in axes] if axes else [Vector((1, 0, 0)), UP, Vector((0, 0, 1))]
    if isinstance(radii, (int, float)):
        radii = (radii, radii, radii)
    verts, grads, faces = [], [], []
    for j in range(rings + 1):
        v = math.pi * j / rings
        for k in range(sides):
            a = math.tau * k / sides
            p = ax[0] * math.cos(a) * math.sin(v) * radii[0] + ax[1] * -math.cos(v) * radii[1] + ax[2] * math.sin(a) * math.sin(v) * radii[2]
            verts.append(c + p)
            grads.append(j / rings if grad is None else grad)
    for j in range(rings):
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((j * sides + k, j * sides + l, (j + 1) * sides + l, (j + 1) * sides + k))
    faces += [tuple(range(sides)), tuple(rings * sides + k for k in range(sides))]
    batch.add(mat, verts, faces, grads)


def rivet(batch, mat, at, normal, r):
    """Clou à tête ronde posé sur une surface."""
    lathe(batch, mat, at, normal, [(r, -r * 0.4, 0.2), (r * 0.9, r * 0.25, 0.6), (r * 0.5, r * 0.6, 0.9), (0.0, r * 0.7, 1.0)], 8)


def torus(batch, mat, center, normal, major, minor, seg=14, sides=6, stretch=1.0, along=None, arc=1.0, grad=0.5):
    """Anneau ; normal : son axe ; stretch et along : maillon allongé dans cette direction."""
    c, ax = Vector(center), Vector(normal).normalized()
    u = Vector(along).normalized() if along else ax.orthogonal().normalized()
    u = (u - ax * u.dot(ax)).normalized()
    w = ax.cross(u)
    closed = arc >= 1.0
    steps = seg if closed else seg + 1
    verts, faces = [], []
    for i in range(steps):
        a = math.tau * arc * i / seg
        ring = u * math.cos(a) * major * stretch + w * math.sin(a) * major
        out = (u * math.cos(a) / stretch + w * math.sin(a)).normalized()
        for k in range(sides):
            b = math.tau * k / sides
            verts.append(c + ring + out * math.cos(b) * minor + ax * math.sin(b) * minor)
    for i in range(seg):
        j = (i + 1) % steps
        for k in range(sides):
            l = (k + 1) % sides
            faces.append((i * sides + k, i * sides + l, j * sides + l, j * sides + k))
    if not closed:
        faces += [tuple(range(sides)), tuple(seg * sides + k for k in range(sides))]
    batch.add(mat, verts, faces, [grad] * len(verts))


def chain(batch, mat, path, link=0.03, wire=0.007):
    """Chaîne : maillons alternés le long du chemin."""
    pts = curve(path, 200)
    length = sum((b - a).length for a, b in zip(pts, pts[1:]))
    count = max(1, int(length / (link * 1.45)))
    acc, i, placed = 0.0, 0, 0
    for a, b in zip(pts, pts[1:]):
        acc += (b - a).length
        while placed < count and acc >= (placed + 0.5) * length / count:
            t = (b - a).normalized()
            side = t.orthogonal().normalized()
            normal = side if placed % 2 == 0 else t.cross(side)
            torus(batch, mat, b, normal, link * 0.62, wire, 12, 5, 1.45, t)
            placed += 1
        i += 1


def crystal(batch, mat, base, direction, length, radius, sides=6, turn=0.0, g0=0.0):
    """Prisme à pointe, facettes franches."""
    b, d = Vector(base), Vector(direction).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    verts, grads = [], []
    for r, h, g in ((radius * 0.82, -radius * 0.6, g0), (radius, length * 0.66, g0 + (1 - g0) * 0.65)):
        for k in range(sides):
            a = math.tau * k / sides + turn
            verts.append(b + d * h + (u * math.cos(a) + w * math.sin(a)) * r)
            grads.append(g)
    verts.append(b + d * length)
    grads.append(1.0)
    faces = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
    faces += [(sides + k, sides + (k + 1) % sides, 2 * sides) for k in range(sides)]
    faces.append(tuple(range(sides)))
    batch.add(mat, verts, faces, grads)


def crystal_cluster(batch, mat, base, normal, size, count=7, spread=0.8, seed=1):
    rnd = random.Random(seed)
    n = Vector(normal).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    for i in range(count):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(0.0, 1.0) ** 0.7
        off = (u * math.cos(a) + w * math.sin(a)) * r * size * 0.45
        lean = (n + off.normalized() * spread * r * rnd.uniform(0.5, 1.2)).normalized() if r > 0.01 else n
        length = size * (1.25 if i == 0 else rnd.uniform(0.45, 0.95))
        crystal(batch, mat, Vector(base) + off - n * size * 0.08, lean, length, length * rnd.uniform(0.11, 0.16), 6, rnd.uniform(0, 1))


def leaf(batch, mat, base, direction, normal, length, width, fold=0.3, g0=0.15, g1=1.0, thick=0.004):
    """Feuille pointue, pliée sur sa nervure (volume fermé, visible des deux côtés)."""
    b, d = Vector(base), Vector(direction).normalized()
    n = Vector(normal)
    n = (n - d * n.dot(d))
    n = n.normalized() if n.length > 1e-6 else d.orthogonal().normalized()
    s = d.cross(n)
    mid = b + d * length * 0.45 + n * width * fold
    left = b + d * length * 0.42 - s * width * 0.5
    right = b + d * length * 0.42 + s * width * 0.5
    tip = b + d * length
    under = mid - n * thick * 2
    gm = (g0 + g1) / 2
    batch.add(mat, [b, left, right, mid, tip, under],
              [(0, 1, 3), (0, 3, 2), (1, 4, 3), (3, 4, 2), (0, 5, 1), (0, 2, 5), (1, 5, 4), (5, 2, 4)],
              [g0, gm, gm, g0 + 0.1, g1, g0])


def tuft(batch, mat, root, direction, length, radius, droop=0.3, sides=4, segs=4, flat=0.6, g0=0.0, g1=1.0, curl=None):
    """Mèche (poil, mousse pendante, racine) effilée, qui retombe ; curl : vecteur de boucle."""
    r0, d = Vector(root), Vector(direction).normalized()
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = r0 + d * length * t - UP * droop * length * t * t
        if curl is not None:
            p += Vector(curl) * length * math.sin(t * math.pi) * 0.5
        pts.append(p)
    radii = [radius * (1 - 0.92 * (i / segs)) for i in range(segs + 1)]
    tube(batch, mat, pts, radii, sides, flat, g0, g1)


def tufts(batch, mat, roots, length, radius, droop=0.3, seed=1, jitter=0.35, sides=4, flat=0.55, spread=0.4):
    """Une mèche par (point, direction) de roots, longueurs et directions variées."""
    rnd = random.Random(seed)
    for p, d in roots:
        dd = (Vector(d).normalized() + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * spread).normalized()
        g0 = rnd.uniform(0.0, 0.25)
        tuft(batch, mat, p, dd, length * rnd.uniform(1 - jitter, 1 + jitter), radius * rnd.uniform(0.7, 1.3), droop, sides, 4, flat, g0, min(1.0, g0 + rnd.uniform(0.55, 0.85)))


def mushroom(batch, base, up, height, radius, cap='chapeau', stem='pied', gill='lamelle', spot='pois', seed=1):
    """Champignon : pied courbe, chapeau bombé, lamelles dessous, pois dessus."""
    rnd = random.Random(seed)
    b, u = Vector(base), Vector(up).normalized()
    side = u.orthogonal().normalized()
    lean = side * height * rnd.uniform(-0.18, 0.18)
    top = b + u * height + lean
    tube(batch, stem, curve([b - u * 0.02, b + u * height * 0.5 + lean * 0.3, top], 8), [radius * 0.34, radius * 0.22, radius * 0.24], 8)
    axis = (u + lean * 0.8 / max(height, 1e-3) * 0.4).normalized()
    lathe(batch, cap, top - axis * radius * 0.05, axis,
          [(radius * 0.95, -radius * 0.02, 1.0), (radius, radius * 0.08, 0.9), (radius * 0.86, radius * 0.34, 0.55), (radius * 0.55, radius * 0.54, 0.25), (radius * 0.22, radius * 0.62, 0.08), (0.0, radius * 0.63, 0.0)], 16)
    lathe(batch, gill, top - axis * radius * 0.05, axis, [(radius * 0.93, -radius * 0.01, 1.0), (radius * 0.3, radius * 0.1, 0.0)], 16)
    w = axis.orthogonal().normalized()
    z = axis.cross(w)
    for k in range(18):
        a = math.tau * k / 18
        d = w * math.cos(a) + z * math.sin(a)
        tube(batch, gill, [top - axis * radius * 0.02 + d * radius * 0.28 + axis * radius * 0.02, top - axis * radius * 0.04 + d * radius * 0.9], radius * 0.022, 4)
    for k in range(int(6 + radius * 40)):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(0.15, 0.85)
        d = w * math.cos(a) + z * math.sin(a)
        h = 0.63 - 0.55 * r * r
        p = top - axis * radius * 0.05 + d * radius * r + axis * radius * h
        ball(batch, spot, p, (radius * rnd.uniform(0.05, 0.11),) * 3, 6, 4)


def skull(batch, center, size, facing=(0, 0, -1), up=(0, 1, 0), bone='os_crane', hole='noir_orbite', tooth='dent', horns=0.0, horn_mat='os_corne', jaw=True):
    """Crâne complet (boîte, orbites, nez, pommettes, mâchoire, dents) ; size : demi-largeur."""
    c = Vector(center)
    f = Vector(facing).normalized()
    u = (Vector(up) - f * Vector(up).dot(f)).normalized()
    r = f.cross(u)
    s = size
    axes = (r, u, f)
    ball(batch, bone, c, (s, s * 0.86, s * 0.95), 16, 10, axes, 0.7)
    ball(batch, bone, c + f * s * 0.45 - u * s * 0.45, (s * 0.68, s * 0.42, s * 0.55), 12, 8, axes, 0.6)
    ball(batch, bone, c + f * s * 0.80 + u * s * 0.22, (s * 0.80, s * 0.14, s * 0.25), 10, 6, axes, 0.8)
    for k in (-1, 1):
        ball(batch, hole, c + f * s * 0.88 - u * s * 0.06 + r * k * s * 0.38, (s * 0.25, s * 0.22, s * 0.12), 10, 6, axes)
        torus(batch, bone, c + f * s * 0.93 - u * s * 0.06 + r * k * s * 0.38, f, s * 0.26, s * 0.05, 12, 5)
        ball(batch, bone, c + f * s * 0.62 - u * s * 0.34 + r * k * s * 0.62, (s * 0.2, s * 0.16, s * 0.3), 8, 6, axes, 0.6)
    spike(batch, hole, c + f * s * 0.98 - u * s * 0.45, c + f * s * 1.0 - u * s * 0.2, s * 0.13, 3)
    for k in range(7):
        x = (k - 3) * s * 0.15
        spike(batch, tooth, c + f * s * 0.93 - u * s * 0.68 + r * x, c + f * s * 0.95 - u * s * 0.93 + r * x, s * 0.065, 4)
    if jaw:
        path = curve([c + r * s * 0.66 - u * s * 0.55, c + r * s * 0.45 + f * s * 0.6 - u * s * 1.02, c + f * s * 0.86 - u * s * 1.12, c - r * s * 0.45 + f * s * 0.6 - u * s * 1.02, c - r * s * 0.66 - u * s * 0.55], 17)
        tube(batch, bone, path, s * 0.13, 6, 1.4, 0.4, 0.4)
        for k in range(6):
            x = (k - 2.5) * s * 0.17
            spike(batch, tooth, c + f * s * 0.86 - u * s * 1.05 + r * x, c + f * s * 0.9 - u * s * 0.83 + r * x, s * 0.055, 4)
    if horns > 0:
        for k in (-1, 1):
            horn(batch, horn_mat, [c + r * k * s * 0.7 + u * s * 0.5, c + r * k * (s * 0.7 + horns * 0.55) + u * (s * 0.6 + horns * 0.25), c + r * k * (s * 0.6 + horns * 0.7) + u * (s * 0.6 + horns * 0.85) + f * horns * 0.25], s * 0.24)


# --- Surfaces : poser des pièces sur le corps --------------------------------

class Surface:
    """La surface d'un objet : point le plus proche et tir de rayon, en repère du jeu."""

    def __init__(self, ob):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        self.tree = BVHTree.FromBMesh(bm)
        bm.free()

    def near(self, p):
        co, no, _, _ = self.tree.find_nearest(forme.vec(p))
        return game(co), game(no).normalized()

    def line(self, points, n=24):
        """Ligne passant près des points, collée à la surface : pour les motifs peints."""
        return [self.near(p)[0] for p in curve(points, n)]

    def cast(self, origin, toward):
        o = forme.vec(origin)
        co, no, _, _ = self.tree.ray_cast(o, (forme.vec(toward) - o).normalized())
        if co is None:
            return None
        return game(co), game(no).normalized()

    def around(self, y, angle, center=(0, 0), reach=2.0):
        """Point de la surface à la hauteur y, vu depuis l'angle (0 = devant, -z)."""
        a = Vector((center[0] + math.sin(angle) * reach, y, center[1] - math.cos(angle) * reach))
        hit = self.cast(a, (center[0], y, center[1]))
        return hit[0] if hit else Vector((center[0], y, center[1]))

    def ring(self, y, n=24, center=(0, 0), tilt=0.0, start=0.0, end=math.tau):
        """Points tout autour du corps à la hauteur y (tilt : plus bas devant)."""
        out = []
        for i in range(n + 1):
            a = start + (end - start) * i / n
            out.append(self.around(y - tilt * math.cos(a), a, center))
        return out

    def front(self, x, y):
        hit = self.cast((x, y, -3.0), (x, y, 0.0))
        return hit[0] if hit else Vector((x, y, -0.3))

    def back(self, x, y):
        hit = self.cast((x, y, 3.0), (x, y, 0.0))
        return hit[0] if hit else Vector((x, y, 0.3))

    def top(self, x, z):
        hit = self.cast((x, 4.0, z), (x, 0.0, z))
        return hit[0] if hit else Vector((x, 1.5, z))


def ribbon(batch, mat, surf, control, width, thick, lift=0.002, samples=48, grad=0.5):
    """Sangle, ceinture ou bande qui épouse la surface. Rend, pour chaque pas,
    (centre, normale, tangente, côté) sur le dessus de la bande (pour clous et coutures)."""
    path = curve(control, samples)
    hits = [surf.near(p) for p in path]
    centres = [h[0] for h in hits]
    norms = [h[1] for h in hits]
    n = len(path)
    for _ in range(4):
        norms = [(norms[max(i - 1, 0)] + norms[i] * 2 + norms[min(i + 1, n - 1)]).normalized() for i in range(n)]
        centres = [centres[0]] + [(centres[i - 1] + centres[i] * 2 + centres[i + 1]) / 4 for i in range(1, n - 1)] + [centres[-1]]
    verts, faces, info = [], [], []
    for i in range(n):
        c, nn = centres[i], norms[i]
        t = (centres[min(i + 1, n - 1)] - centres[max(i - 1, 0)]).normalized()
        side = nn.cross(t).normalized()
        for sx, up in ((-1.0, 0), (1.0, 0), (0.86, 1), (-0.86, 1)):
            q, qn = surf.near(c + side * sx * width / 2)
            qn = (qn + nn).normalized()
            verts.append(q + qn * (lift + up * thick))
        q, _ = surf.near(c)
        info.append((q + nn * (lift + thick), nn, t, side))
    for i in range(n - 1):
        for k in range(4):
            l = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + l, (i + 1) * 4 + l, (i + 1) * 4 + k))
    faces += [(0, 1, 2, 3), tuple((n - 1) * 4 + k for k in range(4))]
    batch.add(mat, verts, faces, [grad] * len(verts))
    return info


def stitches(batch, mat, info, width, spacing=0.03, r=0.003):
    """Points de couture le long des deux bords d'une bande."""
    acc = 0.0
    for (a, na, ta, sa), (b, nb, tb, sb) in zip(info, info[1:]):
        acc += (b - a).length
        if acc < spacing:
            continue
        acc = 0.0
        for s in (-1, 1):
            p = b + sb * s * width * 0.34 + nb * r * 0.4
            tube(batch, mat, [p - tb * spacing * 0.28, p + tb * spacing * 0.28], r, 4)


def studs(batch, mat, info, spacing=0.06, r=0.011):
    """Clous régulièrement espacés au milieu d'une bande."""
    acc = spacing * 0.5
    for (a, na, ta, sa), (b, nb, tb, sb) in zip(info, info[1:]):
        acc += (b - a).length
        if acc >= spacing:
            acc = 0.0
            rivet(batch, mat, b, nb, r)


# --- Sculpture d'une peau fondue ---------------------------------------------

def coords(ob):
    n = len(ob.data.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    ob.data.vertices.foreach_get('co', co)
    co = co.reshape(n, 3)
    return np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)


def set_coords(ob, g):
    b = np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1).astype(np.float32)
    ob.data.vertices.foreach_set('co', b.ravel())
    ob.data.update()


def normals(ob):
    n = len(ob.data.vertices)
    a = np.empty(n * 3, dtype=np.float32)
    ob.data.vertex_normals.foreach_get('vector', a)
    a = a.reshape(n, 3)
    return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)


def seg_dist(p, line):
    """Distance de chaque point (N, 3) à la ligne brisée, et abscisse le long de la ligne."""
    line = np.asarray([tuple(v) for v in line], dtype=np.float32)
    best = np.full(len(p), 1e9, dtype=np.float32)
    along = np.zeros(len(p), dtype=np.float32)
    lo, hi = line.min(0) - 0.25, line.max(0) + 0.25
    idx = np.nonzero(np.all((p >= lo) & (p <= hi), 1))[0]
    if len(idx) == 0:
        return best, along
    q = p[idx]
    b = np.full(len(q), 1e9, dtype=np.float32)
    al = np.zeros(len(q), dtype=np.float32)
    acc = 0.0
    for a0, a1 in zip(line, line[1:]):
        ab = a1 - a0
        l2 = float(ab @ ab) or 1e-9
        t = np.clip((q - a0) @ ab / l2, 0.0, 1.0)
        d = np.linalg.norm(q - (a0 + t[:, None] * ab), axis=1)
        m = d < b
        b[m] = d[m]
        al[m] = acc + t[m] * math.sqrt(l2)
        acc += math.sqrt(l2)
    best[idx] = b
    along[idx] = al
    return best, along


def groove(ob, line, width, depth, rim=0.0):
    """Creuse un sillon le long de la ligne (rim : bourrelet sur les bords)."""
    g, n = coords(ob), normals(ob)
    d, _ = seg_dist(g, line)
    w = np.clip(1 - (d / width) ** 2, 0, 1) ** 2
    g -= n * (depth * w)[:, None]
    if rim:
        r = np.exp(-(((d - width) / (width * 0.45)) ** 2))
        g += n * (rim * r * (d < 3 * width))[:, None]
    set_coords(ob, g)


def bump(ob, center, radius, height):
    """Bosse ronde (verrue, os saillant) ; height négatif : creux."""
    g, n = coords(ob), normals(ob)
    d = np.linalg.norm(g - np.asarray(center, dtype=np.float32), axis=1)
    w = np.clip(1 - (d / radius) ** 2, 0, 1) ** 2
    g += n * (height * w)[:, None]
    set_coords(ob, g)


def bumps(ob, spots):
    """Plusieurs bosses à la fois : (centre, rayon, hauteur)."""
    g, n = coords(ob), normals(ob)
    push = np.zeros(len(g), dtype=np.float32)
    for c, r, h in spots:
        d = np.linalg.norm(g - np.asarray(tuple(c), dtype=np.float32), axis=1)
        push += h * np.clip(1 - (d / r) ** 2, 0, 1) ** 2
    g += n * push[:, None]
    set_coords(ob, g)


def noise_skin(ob, scale, amp, seed=3, octaves=3):
    """Peau irrégulière : bruit le long des normales."""
    from painter import fbm
    g, n = coords(ob), normals(ob)
    g += n * ((fbm(g, scale, octaves, seed) - 0.5) * 2 * amp)[:, None]
    set_coords(ob, g)


def remesh(obs, name, voxel, smooth=2, cut=(), tris=None):
    """Fond des formes (objets Blender) en une peau ; cut : formes à creuser."""
    ob = forme.join(list(obs), name)
    forme.apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    for c in cut:
        forme.only(ob)
        m = ob.modifiers.new('m', 'BOOLEAN')
        m.operation, m.object, m.solver = 'DIFFERENCE', c, 'EXACT'
        bpy.ops.object.modifier_apply(modifier='m')
        bpy.data.objects.remove(c)
    if cut:
        forme.apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    if smooth:
        forme.apply(ob, 'SMOOTH', factor=0.5, iterations=smooth)
    if tris:
        decimate(ob, tris)
    return ob


def decimate(ob, tris):
    ob.data.calc_loop_triangles()
    forme.apply(ob, 'DECIMATE', ratio=min(1.0, tris / max(len(ob.data.loop_triangles), 1)))


def triangles(obs):
    total = 0
    for ob in obs:
        ob.data.calc_loop_triangles()
        total += len(ob.data.loop_triangles)
    return total
