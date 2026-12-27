"""Outils communs des trois trolls de sonnet : peau sculptée, yeux, oreilles, mains, pieds,
nappes (mousse, écailles), semis de petites pièces, dépliage qui donne plus de pixels au visage
et export. Les cotes sont celles du jeu (y en haut, -z devant, mètres).

Lancement d'un troll : python sonnet_<k>.py <copie du jeu> <dossier de sortie> [--brouillon]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = '--brouillon' in sys.argv
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), '/home/user/Jeu/tools/concepts/ia']

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import forme  # noqa: E402
import kit  # noqa: E402
import painter  # noqa: E402

V = Vector
UP = V((0.0, 1.0, 0.0))
SIDES = (-1.0, 1.0)


# --- Petites aides ------------------------------------------------------------

def mirror(p, s):
    """Point symétrique selon le côté s (±1) : seul x change de signe."""
    return V((p[0] * s, p[1], p[2]))


def tube_obj(mat, points, radii, sides=10, flat=1.0, g0=0.0, g1=1.0):
    """Un tube en objet Blender (pour le fondre dans une peau)."""
    b = kit.Batch()
    kit.tube(b, mat, points, radii, sides, flat, g0, g1)
    return b.objects('t')[0]


def curve_tube(mat, controls, radii, sides=10, flat=1.0, n=24):
    """Tube le long d'une courbe lisse passant par les points de contrôle."""
    return tube_obj(mat, kit.curve(controls, n), radii, sides, flat)


def balls(spec, detail=3):
    """[(centre, rayons), ...] -> boules (spec peut aussi donner une rotation)."""
    out = []
    for item in spec:
        c, r = item[0], item[1]
        turn = item[2] if len(item) > 2 else (0, 0, 0)
        out.append(forme.ball(tuple(c), r, turn, detail))
    return out


def chain(points, steps=5, detail=2):
    """Suite de boules serrées : (x, y, z, rx, ry, rz)."""
    return forme.chain(points, steps, detail)


def skin(name, obs, voxel=0.007, cut=(), smooth=2):
    """Fond des volumes en une peau ; cut : volumes à creuser."""
    return kit.remesh(obs, name, voxel, smooth, cut)


def cutter(obs, voxel=0.006):
    """Un volume à creuser : ses boules sont fondues pour faire un seul solide propre."""
    return kit.remesh(obs, 'creux', voxel, 1)


# --- Sculpture et réduction ---------------------------------------------------

def grooves(ob, lines, width, depth, rim=0.0):
    """Creuse plusieurs sillons, chacun calé sur la peau (chaque ligne : points de contrôle)."""
    surf = kit.Surface(ob)
    for line in lines:
        pts = surf.line(line, 20)
        kit.groove(ob, pts, width, depth, rim)


def warts(ob, spots, height=1.0):
    """Verrues et nœuds : des bosses dans la peau (jamais de points posés par-dessus)."""
    surf = kit.Surface(ob)
    kit.bumps(ob, [(surf.near(p)[0], r, r * 0.55 * height) for p, r in spots])
    return [(surf.near(p)[0], r) for p, r in spots]


def soften_region(ob, mask_fn, iterations=3, factor=0.5):
    """Lisse seulement les sommets choisis par mask_fn(coords) (après un boolean, par exemple)."""
    g = kit.coords(ob)
    group = ob.vertex_groups.new(name='doux')
    idx = np.nonzero(mask_fn(g))[0]
    group.add([int(i) for i in idx], 1.0, 'REPLACE')
    forme.apply(ob, 'SMOOTH', factor=factor, iterations=iterations, vertex_group='doux')
    ob.vertex_groups.remove(ob.vertex_groups['doux'])


def _tri_centres(ob):
    g = kit.coords(ob)
    ob.data.calc_loop_triangles()
    tri = np.empty(len(ob.data.loop_triangles) * 3, np.int32)
    ob.data.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    return g, tri, g[tri].mean(axis=1)


def decimate_region(ob, mask_fn, target):
    """Réduit à environ « target » triangles les seules faces dont le centre vérifie mask_fn."""
    g, tri, centres = _tri_centres(ob)
    total = len(tri)
    inside = int(mask_fn(centres).sum())
    if inside <= target:
        return
    group = ob.vertex_groups.new(name='zone')
    group.add([int(i) for i in np.nonzero(mask_fn(g))[0]], 1.0, 'REPLACE')
    forme.only(ob)
    m = ob.modifiers.new('d', 'DECIMATE')
    m.ratio = max(0.01, (total - inside + target) / total)
    m.vertex_group = 'zone'
    m.vertex_group_factor = 1.0
    bpy.ops.object.modifier_apply(modifier='d')
    ob.vertex_groups.remove(ob.vertex_groups['zone'])


# --- Nappes et semis sur une surface -----------------------------------------

def _selected_tris(ob, weight_fn, threshold=0.02):
    g, n = kit.coords(ob), kit.normals(ob)
    w = weight_fn(g, n)
    ob.data.calc_loop_triangles()
    tri = np.empty(len(ob.data.loop_triangles) * 3, np.int32)
    ob.data.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    sel = np.all(w[tri] > threshold, axis=1)
    return g, n, w, tri[sel]


def shell(base, weight_fn, thickness, mat, name, noise_scale=16, noise_amp=0.55, seed=4,
          voxel=0.009, smooth=1, tris=None, lift=0.001, sink=0.012):
    """Nappe épaisse (mousse, lichen, plaques) qui pousse sur la peau là où weight_fn(P, N) > 0.
    Elle est fermée (dessus, bord, dessous enfoncé dans la peau) : on peut la refondre."""
    g, n, w, tri = _selected_tris(base, weight_fn)
    if not len(tri):
        return None
    used = np.unique(tri)
    remap = -np.ones(len(g), np.int64)
    remap[used] = np.arange(len(used))
    f = remap[tri]
    noise = painter.fbm(g[used], noise_scale, 3, seed)
    h = thickness * np.clip(w[used], 0, 1) * np.clip(1.0 + noise_amp * (noise - 0.5) * 4.0, 0.15, 2.2)
    top = g[used] + n[used] * (lift + h)[:, None]
    bottom = g[used] - n[used] * sink
    count = len(used)
    verts = [tuple(p) for p in top] + [tuple(p) for p in bottom]
    faces = [tuple(int(i) for i in t) for t in f]
    faces += [tuple(int(i) + count for i in t[::-1]) for t in f]
    edges = {}
    for t in f:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            key = (min(a, b), max(a, b))
            edges.setdefault(key, []).append((int(a), int(b)))
    for key, uses in edges.items():
        if len(uses) == 1:
            a, b = uses[0]
            faces.append((b, a, a + count, b + count))
    ob = kit.build(name, verts, faces, mat)
    if voxel:
        ob = kit.remesh([ob], name, voxel, smooth)
        kit.material(mat)
        forme.paint(ob, kit.material(mat))
    if tris:
        kit.decimate(ob, tris)
    return ob


def scatter(base, weight_fn, count, seed=1, min_dist=0.0):
    """Points (position, normale) au hasard sur la peau, plus nombreux là où weight_fn est fort."""
    g, n, w, tri = _selected_tris(base, weight_fn)
    if not len(tri):
        return []
    p0, p1, p2 = g[tri[:, 0]], g[tri[:, 1]], g[tri[:, 2]]
    area = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1) / 2
    weight = area * w[tri].mean(axis=1)
    weight = weight / weight.sum()
    rnd = np.random.default_rng(seed)
    out, kept = [], []
    tries = 0
    while len(out) < count and tries < count * 40:
        tries += 1
        k = rnd.choice(len(tri), p=weight)
        a, b = rnd.random(), rnd.random()
        if a + b > 1:
            a, b = 1 - a, 1 - b
        p = p0[k] * (1 - a - b) + p1[k] * a + p2[k] * b
        if min_dist and any((p - q).dot(p - q) < min_dist * min_dist for q in kept):
            continue
        nn = n[tri[k, 0]] * (1 - a - b) + n[tri[k, 1]] * a + n[tri[k, 2]] * b
        nn = nn / (np.linalg.norm(nn) + 1e-9)
        kept.append(p)
        out.append((V(tuple(float(x) for x in p)), V(tuple(float(x) for x in nn))))
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# --- Visage -------------------------------------------------------------------

def lid_tubes(mat, eye, s, r_eye, open_up=0.62, open_down=0.55, up_radius=0.012, down_radius=0.009,
              tilt=0.008):
    """Paupières haute et basse autour d'un œil (centre eye, côté s), à fondre dans la peau.
    open_up / open_down : ouverture (sinus de l'angle) ; tilt : coin externe plus haut."""
    e = V(eye)
    reach = r_eye * 1.12
    inner = e + V((-s * reach * 0.96, -0.004, -r_eye * 0.62))
    outer = e + V((s * reach * 1.08, tilt, -r_eye * 0.40))
    top = e + V((s * 0.004, r_eye * open_up + up_radius * 0.55, -r_eye * 0.92))
    low = e + V((-s * 0.002, -r_eye * open_down - down_radius * 0.45, -r_eye * 0.90))
    upper = curve_tube(mat, [inner + V((s * 0.006, 0, 0.004)), e.lerp(top, 1.0) + V((-s * r_eye * 0.6, -0.004, 0.006)),
                             top, e + V((s * r_eye * 0.72, r_eye * open_up, -r_eye * 0.72)), outer],
                       [up_radius * 0.6, up_radius, up_radius * 1.05, up_radius, up_radius * 0.55], 8, 1.0, 20)
    lower = curve_tube(mat, [inner + V((s * 0.006, -0.003, 0.004)), e + V((-s * r_eye * 0.55, -r_eye * open_down, -r_eye * 0.8)),
                             low, e + V((s * r_eye * 0.66, -r_eye * open_down * 0.85, -r_eye * 0.68)), outer + V((0, -0.004, 0.002))],
                       [down_radius * 0.6, down_radius, down_radius, down_radius * 0.9, down_radius * 0.5], 8, 1.0, 20)
    return [upper, lower]


def eyeball(batch, center, r, s, iris='lueur_oeil', white='oeil', pupil='noir', iris_size=0.58,
            look=(0.0, -0.05), slit=0.30):
    """Œil : globe sombre, iris qui brille (lueur), pupille en fente, reflet."""
    c = V(center)
    kit.ball(batch, white, c, r, 12, 8)
    d = V((look[0] * s, look[1], -1.0)).normalized()
    kit.ball(batch, iris, c + d * r * 0.86, (r * iris_size, r * iris_size, r * 0.26), 12, 6,
             axes=_axes_toward(d))
    kit.ball(batch, pupil, c + d * r * 1.09, (r * iris_size * slit, r * iris_size * 0.82, r * 0.07), 6, 4,
             axes=_axes_toward(d))
    kit.ball(batch, 'reflet', c + d * r * 1.14 + V((s * r * 0.16, r * 0.24, 0)), r * 0.07, 5, 3)


def _axes_toward(d):
    right = V((0, 1, 0)).cross(d).normalized()
    up = d.cross(right).normalized()
    return (right, up, d)


def ear(mat, root, tip, width, normal=(0, 0, -1), sag=0.0, cup=0.028, thickness=0.011, notches=(),
        name='oreille', tris=1400, rim=0.010, segments=20, across=14):
    """Une oreille en conque : base large dans le crâne, pointe, bord roulé, creux devant.
    normal : où regarde le creux ; notches : (abscisse 0..1, profondeur) d'entailles au bord."""
    root, tip = V(root), V(tip)
    axis = tip - root
    length = axis.length
    a = axis.normalized()
    nn = V(normal)
    nn = (nn - a * nn.dot(a)).normalized()
    side = a.cross(nn).normalized()
    if side.y < 0:
        side = -side

    def half_width(u):
        base = math.sin(math.pi * min(u * 0.92 + 0.1, 1.0)) ** 0.75
        return width * base * (1.0 - u * u * 0.25) * (1.0 - smoothstep(0.86, 1.0, u) * 0.82)

    def point(u, v, depth):
        droop = -UP * sag * length * u * u
        w = half_width(u)
        for at, deep in notches:
            if v > 0.55:
                w *= 1.0 - deep * math.exp(-((u - at) / 0.05) ** 2) * (v - 0.55) / 0.45
        bowl = cup * (1 - v * v) * math.sin(math.pi * min(u * 1.05, 1.0)) ** 0.6
        return root + axis * u + side * v * w + nn * (-bowl + depth) + droop

    verts, faces = [], []
    n_u, n_v = segments + 1, across + 1
    for layer, depth in enumerate((thickness * 0.5, -thickness * 0.5)):
        for i in range(n_u):
            u = i / segments
            taper = 1.0 - 0.5 * u
            for j in range(n_v):
                v = j / across * 2 - 1
                verts.append(point(u, v, depth * taper))
    stride = n_u * n_v
    for layer in (0, 1):
        for i in range(segments):
            for j in range(across):
                base = layer * stride + i * n_v + j
                q = (base, base + 1, base + n_v + 1, base + n_v)
                faces.append(q if layer == 0 else q[::-1])
    for i in range(segments):
        for j in (0, across):
            a0 = i * n_v + j
            faces.append((a0, a0 + n_v, a0 + n_v + stride, a0 + stride) if j == 0 else (a0, a0 + stride, a0 + n_v + stride, a0 + n_v))
    for j in range(across):
        for i in (0, segments):
            a0 = i * n_v + j
            faces.append((a0, a0 + stride, a0 + stride + 1, a0 + 1) if i == 0 else (a0, a0 + 1, a0 + stride + 1, a0 + stride))
    shell_ob = kit.build(name, verts, faces, mat)
    # bord roulé : un bourrelet tout autour du pavillon
    rim_pts = [point(i / 30, 1.0, 0.0) for i in range(31)] + [point(i / 30, -1.0, 0.0) for i in range(30, -1, -1)]
    rim_ob = tube_obj(mat, rim_pts, [rim * (1.1 - 0.5 * min(i, 61 - i) / 30) for i in range(62)], 8)
    # pli intérieur (anthélix) et lobe à la base
    inner = tube_obj(mat, [point(u, -0.05 + 0.3 * math.sin(u * 3.0), thickness * 0.5) for u in
                           (0.12, 0.28, 0.45, 0.60, 0.72)], [rim * 0.9, rim * 0.95, rim * 0.8, rim * 0.6, rim * 0.3], 8)
    lobe = forme.ball(tuple(point(0.06, -0.1, -thickness * 0.3)), (width * 0.45, width * 0.55, width * 0.35))
    ob = kit.remesh([shell_ob, rim_ob, inner, lobe], name, 0.0045, 2)
    forme.paint(ob, kit.material(mat))
    kit.decimate(ob, tris)
    return ob


def teeth_row(batch, mat, xs, base_fn, up, lengths, radius, lean=0.0, seed=2, sides=6):
    """Rangée de dents irrégulières le long de la mâchoire : base_fn(x) donne la base."""
    rnd = random.Random(seed)
    for k, x in enumerate(xs):
        b = V(base_fn(x))
        h = lengths[k % len(lengths)] * rnd.uniform(0.82, 1.18)
        tip = b + V((rnd.uniform(-0.003, 0.003) + x * lean, up * h, rnd.uniform(-0.004, 0.0)))
        kit.spike(batch, mat, b - V((0, up * 0.006, 0)), tip, radius * rnd.uniform(0.85, 1.2), sides, 0.15, 1.0)


def tusk(batch, mat, controls, r0, r1=0.004, sides=10, n=16, ridges=0.015):
    kit.horn(batch, mat, controls, r0, r1, sides, n, ridges, 0.1, 1.0)


# --- Mains et pieds ------------------------------------------------------------

GRIP_AT = V((0.0, -0.72, 0.0))
GRIP_AXIS = V((0.0, math.sin(0.5), -math.cos(0.5)))  # poignée de la massue au repos (boss_view)
GRIP_UP = V((0.0, math.cos(0.5), math.sin(0.5)))


def grip(t, angle, radius):
    """Point autour de la poignée : t le long d'elle, angle (90° = dessus, 0° = +x)."""
    a = math.radians(angle)
    return GRIP_AT + GRIP_AXIS * t + V((1.0, 0.0, 0.0)) * math.cos(a) * radius + GRIP_UP * math.sin(a) * radius


def fist(finger=0.036, hold=0.072, thick=1.0, wrist_at=(0.0, -0.575, 0.015)):
    """Poing fermé sur la poignée, doigts croisés de chaque côté, pouce dessus : les mêmes à
    gauche et à droite. Rend (boules, ongles [(base, pointe, rayon)], jointures)."""
    wrist = V(wrist_at)
    out, nails, knuckles = [], [], []
    top = grip(-0.02, 90, hold * 0.95)
    out += balls([(wrist, (0.092 * thick, 0.075, 0.095 * thick))])
    out += chain([(*wrist, 0.088 * thick, 0.068, 0.090 * thick), (*top, 0.110 * thick, 0.066, 0.110 * thick)], 5)
    out += balls([(grip(0.005, 90, hold * 0.7), (0.098 * thick, 0.050, 0.100 * thick))])
    for side, offsets in ((1, (-0.055, 0.040)), (-1, (-0.008, 0.088))):
        for i, t in enumerate(offsets):
            angles = (80, 40, -5, -55, -100, -130) if side > 0 else (100, 140, 185, 235, 280, 310)
            pts = [grip(t + 0.004 * k, angle, hold) for k, angle in enumerate(angles)]
            radii = [finger * 1.12, finger * 1.02, finger * 1.14, finger * 0.95, finger * 0.90, finger * 0.72]
            for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
                out += chain([(*a, ra, ra, ra), (*b, rb, rb, rb)], 4)
            knuckles.append(grip(t + 0.006, angles[2], hold + finger * 0.55))
            tip, before = pts[-1], pts[-2]
            nails.append((tip + (tip - before).normalized() * finger * 0.2, tip + (tip - before).normalized() * finger * 1.25, finger * 0.45))
    thumb = [grip(-0.045, 112, hold + 0.014), grip(0.020, 100, hold + 0.010), grip(0.072, 86, hold - 0.002),
             grip(0.112, 66, hold - 0.012)]
    radii = [finger * 1.25, finger * 1.15, finger * 1.0, finger * 0.80]
    for a, b, ra, rb in zip(thumb, thumb[1:], radii, radii[1:]):
        out += chain([(*a, ra, ra, ra), (*b, rb, rb, rb)], 4)
    nails.append((thumb[-1], thumb[-1] + (thumb[-1] - thumb[-2]).normalized() * finger * 1.3, finger * 0.5))
    return out, nails, knuckles


def foot(toes=3, length=1.0, width=1.0, floor=-0.700):
    """Grand pied nu : talon, plante, orteils. Rend (boules, ongles)."""
    out = balls([
        ((0.0, floor + 0.062, 0.045), (0.098 * width, 0.062, 0.100)),
        ((0.0, floor + 0.058, -0.055), (0.118 * width, 0.058, 0.130 * length)),
        ((0.0, floor + 0.050, -0.135), (0.138 * width, 0.050, 0.085)),
    ])
    nails = []
    spread = [-0.090, 0.0, 0.090] if toes == 3 else [-0.108, -0.036, 0.036, 0.108]
    fat = 0.050 if toes == 3 else 0.040
    for i, x in enumerate(spread):
        x *= width
        mid = (x * 1.14, floor + fat * 1.05, -0.215 * length)
        end = (x * 1.22, floor + fat * 0.80, -0.275 * length - (0.012 if i == 1 else 0.0))
        out += chain([(x, floor + fat, -0.145, fat, fat * 0.95, fat), (*mid, fat * 1.08, fat, fat * 1.05),
                      (*end, fat * 0.85, fat * 0.78, fat * 0.85)], 4)
        nails.append((V((end[0], end[1] + fat * 0.25, end[2] - fat * 0.45)), V((end[0] * 1.06, end[1] - fat * 0.12, end[2] - fat * 1.6)), fat * 0.62))
    return out, nails


def stitches(batch, mat, info, width, spacing=0.05, r=0.0038):
    """Points de couture le long des deux bords d'une bande (trois pans : peu de triangles)."""
    acc = 0.0
    for (a, na, ta, sa), (b, nb, tb, sb) in zip(info, info[1:]):
        acc += (b - a).length
        if acc < spacing:
            continue
        acc = 0.0
        for s in (-1, 1):
            p = b + sb * s * width * 0.34 + nb * r * 0.4
            kit.tube(batch, mat, [p - tb * spacing * 0.22, p + tb * spacing * 0.22], r, 3)


def shrink(objects, prefix, tris):
    """Réduit l'objet dont le nom commence par prefix (à environ tris triangles)."""
    for ob in objects:
        if ob.name.startswith(prefix):
            kit.decimate(ob, tris)


def claw(batch, mat, base, tip, r, hook=0.006, sides=8):
    """Ongle ou griffe : large à la base, un peu courbé."""
    b, t = V(base), V(tip)
    mid = b.lerp(t, 0.55) + V((0, hook, 0))
    kit.horn(batch, mat, [b, mid, t], r, r * 0.16, sides, 6, 0.0, 0.05, 1.0)


# --- Brins --------------------------------------------------------------------

def strands(batch, mat, roots, length, radius, droop=0.5, spread=0.25, seed=1, sides=3, segs=4,
            flat=0.7, g_base=0.0):
    """Mèches pendantes (lichen, poils, algues) : une par (position, direction)."""
    rnd = random.Random(seed)
    for p, d in roots:
        dd = V(d).normalized() + V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * spread
        g0 = rnd.uniform(0.0, 0.3) + g_base
        kit.tuft(batch, mat, p, dd, length * rnd.uniform(0.65, 1.35), radius * rnd.uniform(0.7, 1.3), droop,
                 sides, segs, flat, g0, min(1.0, g0 + rnd.uniform(0.5, 0.8)),
                 curl=V((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.25, 0.25))))


def hanging(batch, mat, root, length, radius, away=(0, 0, 0), wave=0.02, seed=1, sides=3, segs=7):
    """Une longue mèche qui tombe en ondulant (barbe de lichen)."""
    rnd = random.Random(seed)
    r0 = V(root)
    out = V(away)
    pts = []
    phase = rnd.uniform(0, math.tau)
    for i in range(segs + 1):
        t = i / segs
        p = r0 + out * math.sin(t * math.pi * 0.55) - UP * length * t
        p += V((math.sin(phase + t * 7.0), 0.0, math.cos(phase * 1.7 + t * 6.0))) * wave * t
        pts.append(p)
    radii = [radius * (1.0 - 0.85 * (i / segs)) for i in range(segs + 1)]
    kit.tube(batch, mat, pts, radii, sides, 0.75, rnd.uniform(0.0, 0.2), rnd.uniform(0.7, 1.0))


def frond(batch, mat, base, direction, up, length, width, teeth=4, droop=0.3, g0=0.05, g1=1.0, fold=0.10):
    """Rameau dentelé à deux faces (sapin, fougère, algue) : une nervure et des dents des deux côtés.
    Peu de triangles (8 par dent) pour une silhouette riche."""
    THIN.add(mat)
    b = V(base)
    d = V(direction).normalized()
    u = V(up)
    u = u - d * u.dot(d)
    u = u.normalized() if u.length > 1e-6 else d.orthogonal().normalized()
    side = d.cross(u)
    mids = []
    for i in range(teeth + 1):
        t = i / teeth
        mids.append(b + d * length * t - UP * droop * length * t * t)
    verts, faces, grads = [], [], []

    def add(tri, g):
        base_i = len(verts)
        nn = (tri[1] - tri[0]).cross(tri[2] - tri[0])
        off = nn.normalized() * 0.0007 if nn.length > 1e-9 else V((0, 0, 0))
        verts.extend([p + off for p in tri])
        grads.extend(g)
        faces.append((base_i, base_i + 1, base_i + 2))
        tri = [p - off for p in tri]
        verts.extend(tri)
        grads.extend(g)
        faces.append((base_i + 5, base_i + 4, base_i + 3))

    for i in range(teeth):
        t0 = i / teeth
        w = width * math.sin(math.pi * min(t0 * 0.8 + 0.22, 1.0))
        for s in (-1, 1):
            tip = mids[i] + side * s * w * 0.46 + d * length * 0.34 - u * w * fold - UP * droop * length * 0.05
            add((mids[i], tip, mids[i + 1]), (g0 + (g1 - g0) * t0 * 0.6, g0 + (g1 - g0) * (0.5 + t0 * 0.5), g0 + (g1 - g0) * (t0 + 1 / teeth) * 0.6))
    end = mids[-1] + d * length * 0.16 - UP * droop * length * 0.08
    add((mids[-1] - side * width * 0.09, end, mids[-1] + side * width * 0.09), (g1 * 0.7, g1, g1 * 0.7))
    batch.add(mat, verts, faces, grads)


def locks(name, mat, strands, voxel=0.0055, tris=1500, grooves_per_lock=3, depth=0.22, sides=10):
    """Masse de mèches modelées (barbe, sourcils, favoris) : des mèches effilées fondues puis
    sillonnées de fibres. strands : [(points de contrôle, rayons), ...]."""
    obs = [tube_obj(mat, kit.curve(points, 18), radii, sides) for points, radii in strands]
    ob = kit.remesh(obs, name, voxel, 1)
    for index, (points, radii) in enumerate(strands):
        path = kit.curve(points, 18)
        rr = kit._radii(radii, len(path))
        frames = kit.frames(path)
        for j in range(grooves_per_lock):
            a0 = math.tau * j / grooves_per_lock + index * 0.7
            line = [p + (n * math.cos(a0 + i * 0.12) + b * math.sin(a0 + i * 0.12)) * r for i, (p, r, (t, n, b)) in enumerate(zip(path, rr, frames))]
            mean = sum(rr) / len(rr)
            kit.groove(ob, line, max(mean * 0.45, voxel), mean * depth)
    kit.decimate(ob, tris)
    forme.paint(ob, kit.material(mat))
    set_grad_along(ob, [kit.curve(points, 18) for points, _ in strands])
    return ob


def strand_marks(ob, strands, on, dark, light, lines=6, width=0.0028, seed=5):
    """Fibres peintes le long de chaque mèche (sombres et claires), calées sur sa surface."""
    surf = kit.Surface(ob)
    rnd = random.Random(seed)
    marks = []
    for points, radii in strands:
        path = kit.curve(points, 16)
        rr = kit._radii(radii, len(path))
        frames = kit.frames(path)
        for j in range(lines):
            a0 = math.tau * j / lines + rnd.uniform(-0.3, 0.3)
            twist = rnd.uniform(-0.09, 0.09)
            line = [p + (n * math.cos(a0 + i * twist) + b * math.sin(a0 + i * twist)) * r for i, (p, r, (t, n, b)) in enumerate(zip(path, rr, frames))]
            snapped = [surf.near(q)[0] for q in line[1:-1]]
            colour = dark if j % 3 != 2 else light
            marks.append({'type': 'stripe', 'on': on, 'line': snapped, 'width': width * rnd.uniform(0.7, 1.3),
                          'color': colour, 'opacity': 0.78, 'taper': 0.85, 'ragged': 0.2})
    return marks


def set_grad_along(ob, paths):
    """Attribut « grad » (0 au pied, 1 à la pointe) d'après la mèche la plus proche."""
    g = kit.coords(ob)
    best = np.full(len(g), 1e9, np.float32)
    grad = np.zeros(len(g), np.float32)
    for path in paths:
        d, along = kit.seg_dist(g, path)
        length = sum((b - a).length for a, b in zip(path, path[1:]))
        closer = d < best
        best[closer] = d[closer]
        grad[closer] = along[closer] / max(length, 1e-6)
    attr = ob.data.attributes.get('grad') or ob.data.attributes.new('grad', 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.clip(grad, 0, 1).astype(np.float32))


# --- Habits, cordes, membranes -------------------------------------------------

def rope_ring(batch, mat, surf, y, tilt, offset, radius, strand=0.012, twist=1.6, segments=30, sides=5, center=(0, 0)):
    """Corde à deux torons autour du corps à la hauteur y (tilt : plus bas devant)."""
    ring = []
    for i in range(segments + 1):
        a = math.tau * i / segments
        n = V((math.sin(a), 0, -math.cos(a)))
        ring.append((surf.around(y - tilt * math.cos(a), a, center) + n * offset, n))
    ring[-1] = ring[0]
    for phase in (0.0, math.pi):
        pts = [p + n * math.cos(phase + i * twist) * strand + UP * math.sin(phase + i * twist) * strand * 1.3 for i, (p, n) in enumerate(ring)]
        kit.tube(batch, mat, pts, radius, sides, 1.0, 0.0, 1.0)


def flap(surf, batch_thread, mat, name, a0, a1, top_y, low_y, out, jag, seed, rows=6, cols=7, swell=0.05,
         thick=0.014, thread='corde', stitch_every=1):
    """Peau ou toile qui pend d'une ceinture entre deux angles (0 = devant) : bord bas déchiré,
    couture sur le tour. Rend (objet, grille de points)."""
    r = random.Random(seed)
    jags = [r.uniform(-jag, jag) for _ in range(cols + 1)]
    grid = []
    for i in range(rows + 1):
        t = i / rows
        row = []
        for j in range(cols + 1):
            u = j / cols
            a = a0 + (a1 - a0) * u
            anchor = surf.around(top_y, a)
            n = V((math.sin(a), 0, -math.cos(a)))
            y = top_y - t * (top_y - low_y + jags[j] * (t ** 2))
            bulge = math.sin(min(t * 1.1, 1.0) * math.pi * 0.5) * swell
            row.append(V((anchor.x, y, anchor.z)) + n * (out + bulge + math.sin(u * math.tau * 2.3 + seed) * 0.008 * t))
        grid.append(row)
    stride = cols + 1
    verts = [p for row in grid for p in row]
    norms = []
    for i in range(rows + 1):
        for j in range(cols + 1):
            a = a0 + (a1 - a0) * j / cols
            norms.append(V((math.sin(a), 0, -math.cos(a))))
    n0 = len(verts)
    verts = verts + [p - n * thick for p, n in zip(verts, norms)]
    faces = []
    for i in range(rows):
        for j in range(cols):
            q = (i * stride + j, i * stride + j + 1, (i + 1) * stride + j + 1, (i + 1) * stride + j)
            faces.append(q)
            faces.append(tuple(k + n0 for k in q[::-1]))
    border = [(0, j) for j in range(cols + 1)] + [(i, cols) for i in range(1, rows + 1)] + [(rows, j) for j in range(cols - 1, -1, -1)] + [(i, 0) for i in range(rows - 1, 0, -1)]
    for (i0, j0), (i1, j1) in zip(border, border[1:] + border[:1]):
        a, b = i0 * stride + j0, i1 * stride + j1
        faces.append((a, b, b + n0, a + n0))
    ob = kit.build(name, verts, faces, mat)
    if batch_thread is not None:
        edge = [grid[i][0] for i in range(1, rows)] + [grid[rows - 1][j] for j in range(cols + 1)] + [grid[i][cols] for i in range(rows - 1, 0, -1)]
        am = (a0 + a1) / 2
        nn = V((math.sin(am), 0, -math.cos(am)))
        for k in range(0, len(edge) - 1, stitch_every):
            p0, p1 = edge[k].lerp(edge[k + 1], 0.25), edge[k].lerp(edge[k + 1], 0.75)
            kit.tube(batch_thread, thread, [p0 + nn * 0.010, p1 + nn * 0.010], 0.0048, 3, 1.0, 0.6, 0.9)
    return ob, grid


def patch_on(batch_thread, mat, name, grid, rows, cols, normal, lift=0.010, thread='corde'):
    """Pièce cousue sur un pan : grid[i][j] pour i dans rows, j dans cols (3 x 3)."""
    n = V(normal).normalized()
    pts = [grid[i][j] + n * lift for i in rows for j in cols]
    verts = pts + [p - n * 0.012 for p in pts]
    faces = []
    for i in range(2):
        for j in range(2):
            q = (i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j)
            faces += [q, tuple(k + 9 for k in q[::-1])]
    border = ((0, 1), (1, 2), (2, 5), (5, 8), (8, 7), (7, 6), (6, 3), (3, 0))
    for a, b in border:
        faces.append((a, b, b + 9, a + 9))
    ob = kit.build(name, verts, faces, mat)
    for a, b in border:
        for f in (0.3, 0.7):
            p = verts[a].lerp(verts[b], f)
            d = (verts[b] - verts[a]).normalized()
            across = d.cross(n).normalized()
            kit.tube(batch_thread, thread, [p + across * 0.010 + n * 0.006, p - across * 0.010 + n * 0.006], 0.0038, 3, 1.0, 0.6, 0.9)
    return ob


def membrane(batch, mat, inner, outer, rows=5, cols=4, scallop=0.22, sag=0.0, g0=0.0, g1=1.0, thick=0.0028):
    """Membrane à deux faces entre deux rayons (inner : base, outer : pointes), bord festonné.
    inner, outer : (point A, point B)."""
    a0, b0 = V(inner[0]), V(inner[1])
    a1, b1 = V(outer[0]), V(outer[1])
    mid_base = a0.lerp(b0, 0.5)
    normal = (a1 - a0).cross(b0 - a0)
    normal = normal.normalized() if normal.length > 1e-9 else UP
    grid, grads = [], []
    for i in range(rows + 1):
        u = i / rows
        row, grow = [], []
        for j in range(cols + 1):
            v = j / cols
            far = a1.lerp(b1, v)
            far = far.lerp(mid_base, scallop * math.sin(math.pi * v))
            near = a0.lerp(b0, v)
            p = near.lerp(far, u) + normal * sag * math.sin(math.pi * v) * math.sin(math.pi * u)
            row.append(p)
            grow.append(g0 + (g1 - g0) * u)
        grid.append(row)
        grads.append(grow)
    stride = cols + 1
    THIN.add(mat)
    for sign in (1.0, -1.0):
        verts = [p + normal * thick * sign * (1.0 - 0.5 * (i / rows)) for i, row in enumerate(grid) for p in row]
        flat_g = [g for row in grads for g in row]
        faces = []
        for i in range(rows):
            for j in range(cols):
                q = (i * stride + j, i * stride + j + 1, (i + 1) * stride + j + 1, (i + 1) * stride + j)
                faces.append(q[::-1] if sign > 0 else q)
        batch.add(mat, verts, faces, flat_g)


def fin(batch, mat, spine_mat, bases, tips, spine_r=0.010, scallop=0.24, sag=0.004, rows=5, cols=3):
    """Nageoire : épines des bases vers les pointes, membrane festonnée entre voisines."""
    for base, tip in zip(bases, tips):
        b, t = V(base), V(tip)
        mid = b.lerp(t, 0.5) + V((0, 0.012, 0.004))
        kit.tube(batch, spine_mat, kit.curve([b, mid, t], 7), [spine_r, spine_r * 0.62, spine_r * 0.14], 5, 1.0, 0.0, 1.0)
    for k in range(len(bases) - 1):
        membrane(batch, mat, (bases[k], bases[k + 1]), (V(tips[k]).lerp(V(bases[k]), 0.06), V(tips[k + 1]).lerp(V(bases[k + 1]), 0.06)),
                 rows, cols, scallop, sag)


def kelp(batch, mat, points, width, ruffle=0.022, segments=9, seed=1, g0=0.0, g1=1.0):
    """Lanière d'algue ondulée, à deux faces, le long des points de contrôle."""
    THIN.add(mat)
    r = random.Random(seed)
    path = kit.curve(points, segments + 1)
    frames = kit.frames(path)
    phase = r.uniform(0, math.tau)
    rows = []
    for i, (p, (t, n, b)) in enumerate(zip(path, frames)):
        side = t.cross(UP)
        side = side.normalized() if side.length > 1e-4 else n
        out = side.cross(t).normalized()
        w = width * math.sin(math.pi * min(0.12 + 0.88 * i / segments, 1.0)) ** 0.6 * (1.0 if i < segments else 0.25)
        wave = ruffle * math.sin(phase + i * 1.9)
        rows.append((p - side * w + out * wave, p + out * ruffle * 0.15, p + side * w - out * wave * 0.8, out, g0 + (g1 - g0) * i / segments))
    for sign in (1.0, -1.0):
        verts, faces, grads = [], [], []
        for left, mid, right, out, g in rows:
            shift = out * 0.0022 * sign
            verts += [left + shift, mid + shift * 1.8, right + shift]
            grads += [g, min(1.0, g + 0.08), g]
        for i in range(len(rows) - 1):
            for j in range(2):
                q = (i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j)
                faces.append(q if sign > 0 else q[::-1])
        batch.add(mat, verts, faces, grads)


# --- Massue -------------------------------------------------------------------

LAY = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def lay(objects):
    """Couche vers -z des objets modelés debout (vers +y), comme armes.py."""
    for ob in objects:
        ob.data.transform(LAY)
        ob.data.update()


def laid(p):
    """Le point debout (a, b, c) une fois couché : (a, c, -b)."""
    return V((p[0], p[2], -p[1]))


# --- Export : le visage a plus de pixels ---------------------------------------

def _install_unwrap(boost):
    """Dépliage comme painter._unwrap, puis agrandit les îlots des zones choisies.
    boost : [(début du nom de l'objet, fonction(centres_jeu) -> booléens, facteur)]."""
    def unwrap(big):
        bpy.ops.object.select_all(action='DESELECT')
        for ob in big:
            ob.select_set(True)
            if not ob.data.uv_layers:
                ob.data.uv_layers.new(name='UVMap')
            ob.data.uv_layers[0].name = 'UVMap'
        bpy.context.view_layer.objects.active = big[0]
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0012)
        bpy.ops.object.mode_set(mode='OBJECT')
        changed = False
        for ob in big:
            factor = None
            for prefix, fn, k in boost:
                if not ob.name.startswith(prefix):
                    continue
                me = ob.data
                g = kit.coords(ob)
                loop_vert = np.empty(len(me.loops), np.int32)
                me.loops.foreach_get('vertex_index', loop_vert)
                start = np.empty(len(me.polygons), np.int32)
                total = np.empty(len(me.polygons), np.int32)
                me.polygons.foreach_get('loop_start', start)
                me.polygons.foreach_get('loop_total', total)
                centres = np.add.reduceat(g[loop_vert], start, axis=0) / total[:, None]
                chosen = fn(centres)
                if not chosen.any():
                    continue
                data = me.uv_layers['UVMap'].uv
                a = np.empty(len(data) * 2, np.float32)
                data.foreach_get('vector', a)
                a = a.reshape(-1, 2)
                mask = np.repeat(chosen, total)
                a[mask] *= k
                data.foreach_set('vector', a.ravel())
                changed = True
        if changed:
            _repack(big)
        # deux surfaces empilées dans un même îlot se disputeraient les mêmes pixels (tache
        # sombre sur l'arcade, par exemple) : ces faces-là sont reprojetées une à une
        for attempt in range(2):
            moved = 0
            for ob in big:
                bad, _ = overlap_report(ob, 2048)
                moved += _split_faces(ob, bad)
            if not moved:
                break
            print('UV : %d faces séparées' % moved)
            _repack(big)
        squash = 1.0 - painter.PALETTE - 0.004
        for ob in big:
            data = ob.data.uv_layers['UVMap'].uv
            a = np.empty(len(data) * 2, np.float32)
            data.foreach_get('vector', a)
            a[1::2] *= squash
            data.foreach_set('vector', a)
    painter._unwrap = unwrap


def _repack(big):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in big:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = big[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=0.0012, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')


def _split_faces(ob, triangles):
    """Donne à chaque face fautive son propre petit îlot (projection sur son plan)."""
    if not len(triangles):
        return 0
    me = ob.data
    me.calc_loop_triangles()
    polys = sorted({me.loop_triangles[int(k)].polygon_index for k in triangles})
    g = kit.coords(ob)
    data = me.uv_layers['UVMap'].uv
    a = np.empty(len(data) * 2, np.float32)
    data.foreach_get('vector', a)
    a = a.reshape(-1, 2)
    for number, index in enumerate(polys):
        poly = me.polygons[index]
        loops = range(poly.loop_start, poly.loop_start + poly.loop_total)
        pts = np.array([g[me.loops[i].vertex_index] for i in loops])
        uvs = a[poly.loop_start:poly.loop_start + poly.loop_total]
        normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        area3 = np.linalg.norm(normal) / 2
        if area3 < 1e-10:
            continue
        normal = normal / np.linalg.norm(normal)
        u = pts[1] - pts[0]
        u = u / (np.linalg.norm(u) + 1e-12)
        v = np.cross(normal, u)
        x, y = uvs[:, 0], uvs[:, 1]
        area2 = abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2
        scale = min(max(math.sqrt(area2 / area3), 0.05), 1.2) if area2 > 1e-9 else 0.25
        flat = np.stack([(pts - pts[0]) @ u, (pts - pts[0]) @ v], 1) * scale
        a[poly.loop_start:poly.loop_start + poly.loop_total] = flat + np.array([1.5 + 0.03 * number, 0.0])
    data.foreach_set('vector', a.ravel())
    return len(polys)


def finish(pieces, family, recipes, marks=(), small=(), boost=(), size=2048, ao=0.72, ao_distance=0.20, angle=72):
    """Peint et écrit <famille>.png et .glb dans DEST (brouillon : image plus petite)."""
    for name, obs in pieces.items():
        counts = sorted(((kit.triangles([ob]), ob.name) for ob in obs), reverse=True)
        print('PIECE', name, sum(c for c, _ in counts), ' | '.join('%s %d' % (n, c) for c, n in counts))
    original = painter._unwrap
    _install_unwrap(list(boost))
    if DRAFT:
        size, samples = 1024, 12
    else:
        samples = 40
    counts = painter.finish(pieces, os.path.join(DEST, family + '.png'), os.path.join(DEST, family + '.glb'),
                            recipes, marks, small=small, size=size, ao=ao, ao_distance=ao_distance,
                            samples=samples, angle=angle)
    painter._unwrap = original
    return counts


def overlap_report(ob, size=1024, far=0.02):
    """Diagnostic : faces dont les texels sont disputés par une autre partie du modèle."""
    me = ob.data
    me.calc_loop_triangles()
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers['UVMap'].uv.foreach_get('vector', uv)
    uv = uv.reshape(-1, 2) * size
    g = kit.coords(ob)
    nt = len(me.loop_triangles)
    tl = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tl)
    tv = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', tv)
    tl, tv = tl.reshape(-1, 3), tv.reshape(-1, 3)
    owner = np.full((size, size), -1, np.int32)
    clash = np.zeros(nt, np.int32)
    total = np.zeros(nt, np.int32)
    centres = g[tv].mean(axis=1)
    for k in range(nt):
        x, y = uv[tl[k], 0], uv[tl[k], 1]
        x0, x1 = max(int(x.min()), 0), min(int(x.max() + 1), size)
        y0, y1 = max(int(y.min()), 0), min(int(y.max() + 1), size)
        area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if x1 <= x0 or y1 <= y0 or abs(area) < 1e-6:
            continue
        gx = np.arange(x0, x1) + 0.5
        gy = (np.arange(y0, y1) + 0.5)[:, None]
        w1 = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / area
        w2 = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / area
        inside = (w1 >= 0.02) & (w2 >= 0.02) & (w1 + w2 <= 0.98)
        iy, ix = np.nonzero(inside)
        if not len(iy):
            continue
        yy, xx = iy + y0, ix + x0
        prev = owner[yy, xx]
        total[k] = len(yy)
        hit = prev >= 0
        if hit.any():
            d = np.linalg.norm(centres[prev[hit]] - centres[k], axis=1)
            clash[k] += int((d > far).sum())
            np.add.at(clash, prev[hit][d > far], 1)
        owner[yy, xx] = k
    bad = np.nonzero((clash > 2) & (clash > total * 0.2))[0]
    return bad, centres


# --- Surfaces minces ----------------------------------------------------------
# Les nageoires, lanières et rameaux ont deux faces dos à dos : recalculer leurs normales
# (kit.build) les retournerait toutes dans le même sens et l'une deviendrait invisible.

THIN = set()


class Batch(kit.Batch):
    def objects(self, prefix):
        out = [kit.build('%s_%s' % (prefix, mat), vs, fs, mat, gs, recalc=mat not in THIN)
               for mat, (vs, fs, gs) in self.parts.items()]
        self.parts = {}
        return out


def ring_point(surf, y, angle, off, center=(0.0, 0.0), reach=0.6):
    """Point de la peau à la hauteur y, dans la direction angle (0 = devant), à la distance off.
    Lancé depuis l'extérieur vers l'axe : ne saute pas sur une autre partie du membre."""
    d = V((math.sin(angle), 0.0, -math.cos(angle)))
    c = V((center[0], y, center[1]))
    hit = surf.cast(c + d * reach, c)
    if hit:
        return hit[0] + d * off
    p, n = surf.near(c + d * reach)
    return p + n * off


# --- Petites pièces économes ---------------------------------------------------

def chain_links(batch, mat, path, link=0.03, wire=0.007, seg=8, sides=4):
    """Comme kit.chain, avec des maillons moins facettés (budget de triangles)."""
    pts = kit.curve(path, 200)
    length = sum((b - a).length for a, b in zip(pts, pts[1:]))
    count = max(1, int(length / (link * 1.45)))
    acc, placed = 0.0, 0
    for a, b in zip(pts, pts[1:]):
        acc += (b - a).length
        while placed < count and acc >= (placed + 0.5) * length / count:
            t = (b - a).normalized()
            side = t.orthogonal().normalized()
            normal = side if placed % 2 == 0 else t.cross(side)
            kit.torus(batch, mat, b, normal, link * 0.62, wire, seg, sides, 1.45, t)
            placed += 1


def knot(batch, mat, at, r, grad=0.6):
    """Nœud d'une maille : un petit octaèdre (8 triangles)."""
    c = V(at)
    verts = [c + V(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    faces = [(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (4, 3, 0), (1, 3, 4), (5, 3, 1), (0, 3, 5)]
    batch.add(mat, verts, faces, [grad] * 6)
