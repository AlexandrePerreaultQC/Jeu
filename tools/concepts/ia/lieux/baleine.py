"""Os d'une baleine géante, sculptés en volume puis allégés : crâne, mâchoires, vertèbres, côtes, main.

    python baleine.py <dossier>        # sculpte et range les mailles (os_*.npz), une vingtaine de secondes
Le crâne regarde vers +z, posé sur son palais (y = 0) ; la nuque est à z = 0, le bout du museau à z = 21.
Le reste du fichier habille ces mailles (image de l'os, mousse, taches) et compose tête, côtes et nageoire.
"""
import os
import sys

import numpy as np

from chantier import UP, Bag, lengths, mix, round_section, spline, step, sweep, tints, tube, turn, unit

HERE = os.path.dirname(os.path.abspath(__file__))
IVORY = np.array((0.93, 0.90, 0.83))
STAIN = np.array((0.70, 0.62, 0.49))                 # os taché par la terre et les embruns
MOSS = np.array((0.46, 0.56, 0.28))


def _tools():
    """L'atelier de sculpture des trolls (volumes de distances signées)."""
    ia = os.path.dirname(HERE)
    sys.path[:0] = [os.path.join(ia, '..', '..', 'blender'), ia, os.path.join(ia, 'troll')]
    keep, sys.argv = sys.argv, [sys.argv[0], '', '']
    import bpy  # noqa: F401  (avant mathutils)
    import opus_lib as L
    sys.argv = keep
    return L


def _lighten(L, field, tris, big=True):
    """Maille du volume, allégée à « tris » triangles, avec les normales lues dans le volume."""
    import bpy
    v, q = field.mesh()
    if big:
        v, q = L.largest(v, q)
    ob = L.raw_object('os', v, q, 'os')
    ratio = tris / (2.0 * len(q))
    if ratio < 1:
        L.forme.only(ob)
        m = ob.modifiers.new('m', 'DECIMATE')
        m.ratio = ratio
        bpy.ops.object.modifier_apply(modifier='m')
    p = L.points(ob)
    ob.data.calc_loop_triangles()
    f = np.empty(len(ob.data.loop_triangles) * 3, np.int32)
    ob.data.loop_triangles.foreach_get('vertices', f)
    f = f.reshape(-1, 3)
    n = field.normal(p.astype(np.float32), 0.05)
    face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if np.sum(np.einsum('ij,ij->i', face, n[f].mean(1)) < 0) > len(f) / 2:
        f = f[:, ::-1]
    print('  %d sommets, %d triangles' % (len(p), len(f)))
    return p, f, n


def _rough(field, L, amp, size, seed, lo=None, hi=None):
    """Surface usée : bosses, piqûres et longues fentes."""
    def fn(p, *_):
        a = L.gnoise((p / size).astype(np.float32), seed)
        b = L.gnoise((p / (size * 0.32)).astype(np.float32), seed + 3)
        return amp * (a + 0.45 * b)
    d = field.d
    x, y, z = np.meshgrid(*field.ax, indexing='ij')
    near = np.abs(d) < 0.45
    p = np.stack([x[near], y[near], z[near]], 1)
    d[near] += L.pmap(fn, p.astype(np.float32)).astype(np.float32)


def skull(L):
    """Un cachalot géant : museau plat creusé en auge, haute crête de la nuque en forme de vague, évent au pied du bassin,
    orbites tournées vers l'avant et voûte du palais sous laquelle on marche."""
    h = 0.085
    f = L.Field(np.arange(-6.6, 6.6 + h, h), np.arange(-1.6, 9.0 + h, h), np.arange(-2.4, 22.6 + h, h))
    x, up = (1, 0, 0), (0, 1, 0)
    f.ell((0, 3.0, 2.2), (4.1, 3.0, 3.0), 0.1)                                                 # boîte crânienne
    f.ell((0, 5.6, 0.9), (4.3, 3.0, 1.9), 0.9)                                                 # masse de la crête
    f.path([(0, 2.35, 5.5), (0, 2.05, 9.5), (0, 1.55, 15.0), (0, 1.10, 20.4)], (3.7, 3.0, 2.25, 1.45), 0.9, 28, flat=(up, 0.56))       # museau
    f.path([(4.5, 3.9, 3.4), (3.9, 3.9, 6.2), (2.9, 3.15, 9.5), (2.1, 2.45, 14.5), (1.25, 1.75, 20.0)], (0.62, 0.62, 0.50, 0.42, 0.40), 0.55, 30, both=True)      # bords relevés de l'auge
    f.path([(3.45, 0.60, 7.8), (2.95, 0.35, 12.5), (2.15, 0.15, 17.0), (1.05, 0.0, 20.8)], (0.85, 0.80, 0.72, 0.62), 0.45, 26, both=True)     # bord des dents
    f.path([(-4.2, 3.2, 0.8), (-3.9, 5.9, -0.3), (-2.3, 7.7, -0.9), (0, 8.25, -1.1), (2.3, 7.7, -0.9), (3.9, 5.9, -0.3), (4.2, 3.2, 0.8)], (0.7, 0.62, 0.55, 0.60, 0.55, 0.62, 0.7), 0.6, 44)    # la vague de la nuque
    f.path([(2.9, 1.5, -0.4), (4.9, 1.35, 1.6), (5.5, 1.5, 4.2), (5.2, 1.45, 6.6), (3.6, 1.1, 8.8)], (0.95, 0.78, 0.66, 0.70, 0.75), 0.5, 28, both=True)      # arcade
    f.path([(3.6, 5.2, 2.2), (4.9, 4.9, 4.2), (5.35, 4.1, 6.0), (4.6, 3.35, 7.9), (3.3, 2.7, 9.4)], (0.62, 0.66, 0.66, 0.55, 0.45), 0.5, 28, both=True)     # sourcil
    f.path([(3.1, 2.0, 0.1), (4.2, 0.4, 0.6), (4.3, -0.55, 1.1)], (0.95, 0.80, 0.62), 0.5, 16, both=True)                        # joint de la mâchoire
    # Ce qui se creuse : le bassin, l'évent, les orbites, les fosses, la voûte du palais, le passage de la nuque.
    f.ell((0, 8.3, 6.3), (3.55, 4.9, 6.2), 0.5, op='cut')
    f.ell((0, 5.4, 14.5), (1.55, 3.2, 7.5), 0.6, op='cut')
    f.ell((4.75, 2.80, 6.3), (1.30, 1.10, 1.75), 0.22, (0, 40, 0), 'cut', both=True)
    f.ell((4.9, 3.1, 2.0), (1.35, 1.50, 1.45), 0.35, op='cut', both=True)
    f.ell((0.25, 2.4, 8.3), (0.85, 3.2, 1.05), 0.25, op='cut')
    f.ell((0, -1.15, 8.7), (2.60, 2.35, 10.4), 0.5, op='cut')
    f.ell((0, -0.2, 0.5), (2.1, 3.0, 4.0), 0.4, op='cut')
    for z in np.arange(3.0, 17.0, 1.35):                                                       # nervures du palais
        w = np.interp(z, (3, 9, 17), (1.9, 2.3, 1.3))
        top = np.interp(z, (3, 8.7, 17), (1.75, 1.25, 0.40))
        if abs(z - 8.3) > 1.0:
            f.path([(-w, 0.15, z), (0, top, z + 0.3), (w, 0.15, z)], (0.16, 0.13, 0.16), 0.3, 14)
    for k in range(9):                                                                          # alvéoles
        f.ell(row(k) + (0, -0.10, 0), (0.46, 0.44, 0.50), 0.3, both=True)
    for px, py, pz, r in ((2.6, 7.0, 0.3, 0.26), (-1.8, 7.3, 0.2, 0.34), (3.4, 6.0, 1.2, 0.22), (-3.3, 5.4, 1.6, 0.26), (1.1, 2.75, 12.8, 0.20), (-1.2, 2.45, 15.4, 0.17), (3.3, 2.5, 10.4, 0.18), (-3.05, 2.3, 11.6, 0.22)):
        f.ell((px, py, pz), (r, r * 1.3, r), 0.1, op='cut')
    for s in (-1, 1):                                                                            # longues fentes du museau et des sutures
        f.path([(s * 3.55, 1.75, 9.6), (s * 2.95, 1.35, 13.2), (s * 2.2, 0.95, 17.2)], (0.10, 0.13, 0.06), 0.15, 24, 'cut')
        f.path([(s * 0.5, 7.9, -0.2), (s * 0.9, 6.0, 0.35), (s * 1.9, 4.4, 1.6)], (0.05, 0.10, 0.05), 0.12, 20, 'cut')
    _rough(f, L, 0.055, 1.2, 5)
    _rough(f, L, 0.024, 0.38, 9)
    return _lighten(L, f, 17000)


def jaw(L):
    """Une branche de la mâchoire du bas (celle de +x), dents non comprises."""
    h = 0.075
    f = L.Field(np.arange(-0.4, 6.4 + h, h), np.arange(-3.6, 2.4 + h, h), np.arange(-0.6, 23.0 + h, h))
    up = ((1, 0, 0), 0.52)
    f.path([(4.35, -1.1, 0.9), (4.95, -1.35, 4.0), (4.75, -1.75, 8.5), (3.65, -2.05, 14.0), (2.05, -2.15, 19.0), (0.75, -1.95, 22.2)], (0.95, 1.15, 0.95, 0.85, 0.76, 0.40), 0.3, 34, flat=up)
    f.path([(4.45, -0.9, 0.7), (4.75, 0.4, 1.7), (4.8, 1.0, 2.6)], (0.75, 0.55, 0.30), 0.4, 14, flat=up)
    f.ell((4.35, -0.95, 0.5), (0.80, 0.72, 0.75), 0.4)
    f.path([(4.55, -1.0, 6.5), (3.75, -1.35, 12.0), (2.1, -1.45, 18.5), (0.98, -1.45, 21.7)], (0.42, 0.42, 0.40, 0.27), 0.4, 24)
    f.path([(5.30, -1.5, 6.0), (4.25, -2.0, 13.0), (2.4, -2.2, 19.5)], (0.13, 0.12, 0.09), 0.2, 20, 'cut')
    _rough(f, L, 0.045, 0.9, 15)
    return _lighten(L, f, 2600)


def vertebra(L):
    """Vertèbre du dos : corps, arc, longue lame dorsale, ailes. z : l'axe du dos ; hauteur du corps à y = 0."""
    h = 0.05
    f = L.Field(np.arange(-2.6, 2.6 + h, h), np.arange(-1.2, 3.7 + h, h), np.arange(-1.1, 1.1 + h, h))

    def body(x, y, z):
        r = 0.80 - 0.16 * np.cos(np.clip(z / 0.78, -1, 1) * np.pi / 2)
        return np.maximum(np.sqrt(x * x + (y * 1.05) ** 2) - r, np.abs(z) - 0.78)
    f.shape(body, (-1.1, -1.1, -1.0), (1.1, 1.1, 1.0), 0.12)
    f.path([(0.42, 0.5, 0), (0.45, 1.05, -0.05), (0, 1.45, -0.1)], (0.24, 0.20, 0.24), 0.2, 12, both=True)
    f.path([(0, 1.35, -0.1), (0, 2.3, -0.28), (0, 3.25, -0.50)], (0.52, 0.46, 0.50), 0.2, 14, flat=((1, 0, 0), 0.30))
    f.path([(0.6, 0.25, 0), (1.45, 0.38, -0.08), (2.25, 0.30, -0.18)], (0.44, 0.34, 0.36), 0.25, 14, flat=((0, 1, 0), 0.42), both=True)
    f.path([(0.35, 1.25, 0.2), (0.45, 1.5, 0.75)], (0.18, 0.13), 0.15, 8, both=True)
    f.ell((0, 0.98, 0), (0.27, 0.24, 1.2), 0.1, op='cut')
    _rough(f, L, 0.024, 0.42, 25)
    return _lighten(L, f, 760)


def shoulder(L):
    """Omoplate en éventail, à plat dans le plan xy."""
    h = 0.06
    f = L.Field(np.arange(-2.9, 2.9 + h, h), np.arange(-0.7, 4.6 + h, h), np.arange(-0.7, 0.7 + h, h))

    def fan(x, y, z):
        a, r = np.arctan2(x, y + 0.4), np.hypot(x, y + 0.4)
        return np.maximum(np.maximum(np.abs(a) - 0.66, 0) * r - 0.05, np.maximum(r - 4.3 - 0.12 * np.cos(a * 5), np.abs(z - 0.10 * np.cos(a * 2)) - 0.10 - 0.05 * np.maximum(1.4 - r, 0)))
    f.shape(fan, (-2.8, -0.6, -0.6), (2.8, 4.5, 0.6), 0.1)
    f.path([(-0.5, 0.6, 0.0), (0.5, 0.1, 0.0)], (0.42, 0.42), 0.25, 8)
    f.path([(0.25, 0.6, 0.18), (0.95, 3.6, 0.20)], (0.20, 0.10), 0.2, 12)
    _rough(f, L, 0.022, 0.5, 31)
    return _lighten(L, f, 900)


# --- L'habillage -------------------------------------------------------------------------------------------

def noise(p, size, seed=0):
    """Bruit doux et bon marché (somme d'ondes), entre -1 et 1 environ."""
    rng = np.random.default_rng(seed)
    out = 0
    for k in range(7):
        w = unit(rng.normal(size=3)) * 2 * np.pi / (size * rng.uniform(0.5, 1.6))
        out = out + np.sin(p @ w + rng.uniform(0, 6.3) + 1.3 * np.sin(p @ w[[1, 2, 0]] * 0.7))
    return out / 3.2


def dress(v, f, n, grain=2, moss=0.5, stain=0.5, seed=1, size=1.0, up=UP):
    """Sac d'une maille d'os : l'image suit la longueur (grain : 0 x, 1 y, 2 z), mousse dessus, taches ailleurs."""
    bag = Bag()
    g = f.ravel()
    p, m = v[g], n[g]
    a, b = [k for k in range(3) if k != grain]
    mid = (v[:, a].min() + v[:, a].max()) / 2, (v[:, b].min() + v[:, b].max()) / 2
    reach = max(np.ptp(v[:, a]), np.ptp(v[:, b])) / 2 * 0.72
    angle = np.arctan2(p[:, b] - mid[1], p[:, a] - mid[0]).reshape(-1, 3)
    angle = angle - 2 * np.pi * np.round((angle - angle[:, :1]) / (2 * np.pi))                 # pas de couture dans un triangle
    turns = max(1, round(2 * np.pi * reach / (0.8 * size)))
    uv = np.stack([p[:, grain] / (1.6 * size), angle.ravel() / (2 * np.pi) * turns], 1)
    face = np.cross(p[1::3] - p[0::3], p[2::3] - p[0::3])
    flat = np.repeat(np.abs(unit(face)[:, grain]) > 0.80, 3)                                     # faces en bout : image à plat
    uv[flat] = np.stack([p[flat, a] / (1.6 * size), p[flat, b] / (0.8 * size)], 1)
    high = m @ np.asarray(up, float)
    c = IVORY * (1 + 0.10 * noise(p, 2.6 * size, seed)[:, None])
    c = mix(c, STAIN, (stain * step(-0.6, 1.6, noise(p, 1.9 * size, seed + 1) + 0.6 * np.clip(-high, 0, 1)))[:, None])
    c = mix(c, MOSS, (moss * step(0.35, 0.95, high) * step(-0.35, 0.65, noise(p, 1.5 * size, seed + 2)))[:, None])
    return bag.add('os', p, np.arange(len(p)).reshape(-1, 3), uv, np.clip(c, 0, 1), m)


def tooth(bag, root, way, lean, long=1.15, r=0.20, rng=None):
    """Dent courbe et cannelée, tachée à la racine. way : où elle pousse ; lean : où sa pointe se courbe."""
    root, way, lean = np.asarray(root, float), unit(way), np.asarray(lean, float)
    t = np.array((-0.16, 0.0, 0.16, 0.38, 0.62, 0.82, 0.95, 1.0))
    p = root + (way * t[:, None] + lean * (0.30 * np.maximum(t, 0) ** 2)[:, None]) * long
    k = np.array((0.92, 1.02, 1.0, 0.88, 0.66, 0.40, 0.17, 0.03)) * r
    a = -np.linspace(0, 2 * np.pi, 9, endpoint=False)
    sect = np.stack([np.cos(a) * (1 + 0.07 * np.cos(4.5 * a)), np.sin(a) * 0.86], 1)
    c = mix((0.56, 0.44, 0.30), (1.0, 0.97, 0.88), step(-0.05, 0.42, t)[:, None]) * rng.uniform(0.9, 1.03)
    return sweep(bag, 'os', p, sect, None, c, rng, scale=np.stack([k, k], 1), caps=False)


def row(k, n=9):
    """Place des dents du haut (côté +x) : la même courbe que les alvéoles du crâne."""
    t = k / (n - 1)
    return np.array((np.interp(t, (0, 0.4, 0.75, 1), (3.40, 2.95, 2.15, 1.10)), np.interp(t, (0, 1), (0.0, -0.55)), np.interp(t, (0, 0.4, 0.75, 1), (8.4, 12.5, 17.0, 20.7))))


JAW = np.array([(4.60, -0.75, 5.4), (4.42, -1.0, 8.5), (3.60, -1.25, 13.0), (2.45, -1.35, 17.6), (1.15, -1.35, 21.2)])   # bord des dents du bas
HINGE = np.array((4.3, -0.55, 1.1))


def head(folder, rng, gape=9.0, splay=13.0, roll=8.0, moss=0.55, gone=(3,), lost=(5,)):
    """Crâne et mâchoires, repère du crâne. gape : la gueule s'ouvre ; splay : les deux branches s'écartent. Rend (crâne, mâchoires)."""
    top = Bag().merge(dress(*load(folder, 'crane'), 2, moss, 0.55, 3, 1.7))
    for s in (1, -1):
        for k in range(9):
            if s > 0 and k in gone:
                continue
            p = row(k) * (s, 1, 1)
            tooth(top, p, (0.16 * s, -1, 0.10), (-0.5 * s, 0, -0.9), np.interp(k, (0, 4, 8), (1.15, 1.75, 1.40)) * rng.uniform(0.9, 1.08), 0.30, rng)
    low = Bag()
    v, f, n = load(folder, 'machoire')
    side = dress(v, f, n, 2, moss * 0.7, 0.75, 8, 1.4)
    for s in (1, -1):
        half = Bag().merge(side)
        for k in range(8):
            if s < 0 and k in lost:
                continue
            q = np.array([np.interp(k / 7, np.linspace(0, 1, 5), JAW[:, i]) for i in range(3)])
            tooth(half, q, (-0.10, 1, 0.12), (0.2, 0, -1.0), np.interp(k, (0, 4, 7), (1.15, 1.75, 1.30)) * rng.uniform(0.9, 1.08), 0.30, rng)
        turned = Bag().merge(half, -HINGE)
        turned = Bag().merge(turned, HINGE, yaw=splay, pitch=gape, roll=-roll)
        low.merge(turned if s > 0 else turned.mirrored())
    return top, low


def vertebra_bag(folder, moss=0.7, seed=4):
    return dress(*load(folder, 'vertebre'), 1, moss, 0.5, seed, 0.8)


def rib(bag, points, r=(0.34, 0.50, 0.46, 0.38, 0.30), flat=0.60, sides=10, n=22, moss=0.6, rng=None, seed=0):
    """Côte : arc de section ovale, large dans le sens du dos ; mousse sur le dessus, taches vers le sol."""
    p = spline(points, n)
    k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) * (1 + 0.05 * noise(p, 1.3, seed))
    d = unit(np.gradient(p, axis=0))
    out = unit(np.cross(d, (0, 0, 1.0)))
    ring = round_section(sides, 1.0)
    c = IVORY * (1 + 0.09 * noise(p, 2.0, seed + 1))[:, None]
    c = mix(c, STAIN, (0.75 * step(1.6, -0.2, p[:, 1] - p[:, 1].min()))[:, None])
    q = p[:, None] + ring[None, :, 0, None] * (k[:, None] * flat)[..., None] * out[:, None] + ring[None, :, 1, None] * k[:, None, None] * np.array((0, 0, 1.0))
    q = q + 0.03 * noise(q, 0.7, seed + 5)[..., None] * unit(q - p[:, None])
    nn = unit(np.cross(np.roll(q, -1, 1) - np.roll(q, 1, 1), np.gradient(q, axis=0)))
    if np.sum(nn * (q - p[:, None])) < 0:
        nn = -nn
    col = np.broadcast_to(c[:, None], q.shape)
    col = mix(col, MOSS, (moss * step(0.25, 0.9, nn[..., 1]) * step(-0.4, 0.6, noise(q, 1.1, seed + 2)))[..., None])
    u = np.repeat((lengths(p) / 2.2 + seed * 0.37)[:, None], sides + 1, 1)
    w = np.repeat(np.linspace(0, 2, sides + 1)[None], n, 0)
    q, nn, col = (np.concatenate([x, x[:, :1]], 1) for x in (q, nn, np.asarray(col)))
    i, j = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij')
    o = (i * (sides + 1) + j).ravel()
    f = np.concatenate([np.stack([o, o + 1, o + sides + 1], 1), np.stack([o + 1, o + sides + 2, o + sides + 1], 1)])
    V = q.reshape(-1, 3)
    if np.sum(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]) * nn.reshape(-1, 3)[f[:, 0]]) < 0:
        f = f[:, ::-1]
    return bag.add('os', V, f, np.stack([u, w], -1).reshape(-1, 2), np.clip(col.reshape(-1, 3), 0, 1), nn.reshape(-1, 3))


def longbone(bag, a, b, r=0.2, rng=None, sides=9, ends=1.30, flat=1.0):
    """Os long ou phalange : deux têtes renflées, un corps pincé."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.array((0.0, 0.03, 0.10, 0.22, 0.50, 0.78, 0.90, 0.97, 1.0))
    k = np.array((0.35, 0.86, 1.0, 0.74, 0.60, 0.74, 1.0, 0.86, 0.35)) * r * ends
    k[3:6] = k[3:6] / ends * (1 + 0.35 * (ends - 1))
    c = mix(tints(rng, IVORY, 0.05, 0.01), STAIN, np.array((0.5, 0.4, 0.25, 0.1, 0.0, 0.1, 0.25, 0.4, 0.5))[:, None])
    return sweep(bag, 'os', a + (b - a) * t[:, None], round_section(sides, flat), None, c, rng, scale=np.stack([k, k], 1), caps=False)


def flipper(folder, rng, ground, base, way, scale=1.0, fan=52.0):
    """Nageoire posée au sol, os par os : omoplate, bras, avant-bras, poignet, cinq doigts. Repère du lieu."""
    bag = Bag()
    base, way = np.asarray(base, float), unit((way[0], 0, way[1]))
    side = np.cross(UP, way)
    put = lambda f, s, high=0.0: (lambda q: np.array((q[0], float(ground(q[0], q[2])) + high, q[2])))(np.array((base[0], 0, base[1])) + way * f * scale + side * s * scale)
    longbone(bag, put(0, 0, 0.42), put(2.1, 0, 0.36), 0.42 * scale, rng, 11)
    for s in (-1, 1):
        longbone(bag, put(2.4, s * 0.38, 0.28), put(4.9, s * 0.72, 0.22), 0.27 * scale, rng, 9, flat=0.8)
    for k in range(6):
        p = put(5.3 + 0.36 * (k % 2), -0.95 + 0.38 * k, 0.12)
        tube(bag, 'os', [p - way * 0.22 * scale, p, p + way * 0.22 * scale], np.array((0.13, 0.23, 0.13)) * scale, 7, tint=tints(rng, IVORY * 0.96, 0.05, 0.01), rng=rng, flat=0.6)
    for k in range(5):
        a = np.radians(np.interp(k, (0, 4), (-fan / 2, fan / 2)))
        s = -0.95 + 0.47 * k
        at = np.array((5.95, s))
        for j in range((4, 6, 6, 5, 3)[k]):
            L = (1.05, 0.92, 0.80, 0.66, 0.52, 0.40)[j] * (0.85, 1.05, 1.0, 0.92, 0.8)[k]
            a2 = a * (1 + 0.10 * j) + rng.uniform(-0.05, 0.05)
            d = np.array((np.cos(a2), np.sin(a2)))
            r = 0.155 * (1 - 0.10 * j)
            longbone(bag, put(*at, r * 0.8), put(*(at + d * L), r * 0.7), r * scale, rng, 7, flat=0.8)
            at = at + d * (L + 0.09)
    return bag


PARTS = dict(crane=skull, machoire=jaw, vertebre=vertebra, omoplate=shoulder)


def load(folder, name):
    d = np.load(os.path.join(folder, 'os_%s.npz' % name))
    return d['v'].astype(float), d['f'], d['n'].astype(float)


if __name__ == '__main__':
    L = _tools()
    for name in sys.argv[2:] or PARTS:
        print(name, flush=True)
        v, f, n = PARTS[name](L)
        np.savez_compressed(os.path.join(sys.argv[1], 'os_%s.npz' % name), v=v, f=f, n=n)
