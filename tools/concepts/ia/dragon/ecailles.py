"""Atelier des dragons d'Opus : vouivre en volumes, écailles en tuiles, cornes, dents, ailes.

Les dragons sont modelés au quart de leur taille (S) et agrandis à la fin : les finesses réglées pour
les trolls (relief, arêtes, pas de peinture) restent justes. Les cotes s'écrivent en mètres du jeu,
dans le repère de chaque pièce : x vers la droite, y en haut, f devant (f = -z).
Les articulations sont celles de SHAPE dans src/view/dragon_view.gd."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for folder in ('', 'troll', 'sorcier', 'chevalier', 'golem'):
    path = os.path.normpath(os.path.join(os.path.dirname(HERE), folder))
    if path not in sys.path:
        sys.path.insert(1, path)

import bpy
import opus_anatomie as A
import opus_lib as L
import opus_peinture as T
from coulee import hashed

F = np.float32
S = 0.25
NECK, NECK_R = 1.0, (0.455, 0.424)                       # tronçon de cou : longueur, rayon au début et à la fin
TAIL, TAIL_R = 1.1, (0.420, 0.353)
ELBOW, WRIST = (1.6, 0.25, -0.35), (3.3, 0.10, 0.5)      # aile droite, depuis l'épaule
FINGERS = ((4.4, 0.0, -0.3), (3.6, -0.10, -2.6), (1.6, -0.15, -3.6), (0.0, -0.20, -3.3))      # bouts des doigts, depuis le poignet
FLANK = ((0.05, -0.25, -0.5), (0.15, -0.45, -2.7))       # attache de la membrane sur le corps
KNEE = (0, -1.0, 0.45)
JAW = (0, -0.14, 0.18)                                   # charnière de la mâchoire, dans la tête


def rig(points):
    """Mètres du jeu (x, y, devant) -> repère du modèle réduit."""
    P = np.asarray(points, float)
    return P * np.array([S, S, -S])


def block(x, y, f, step):
    """Volume d'une pièce ; x, y, f : (de, à) ; step : finesse. Rend (volume, repère en mètres du jeu)."""
    fld = L.Field(L.ticks(x[0] * S, x[1] * S, step * S), L.ticks(y[0] * S, y[1] * S, step * S), L.ticks(-f[1] * S, -f[0] * S, step * S))
    return fld, A.Local(fld, (0, 0, 0), scale=S)


def mirrored(ob, name, shared=False):
    """L'autre côté : même maille retournée en x. shared : matière à échantillon, sinon la peinture
    de l'original resservira."""
    me = ob.data
    nl, np_ = len(me.loops), len(me.polygons)
    start, total = np.empty(np_, np.int32), np.empty(np_, np.int32)
    me.polygons.foreach_get('loop_start', start)
    me.polygons.foreach_get('loop_total', total)
    order = T.mirror_order(start, total)
    new = bpy.data.meshes.new(name)
    v = np.empty(len(me.vertices) * 3, F)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3) * np.array([-1, 1, 1], F)
    vi = np.empty(nl, np.int32)
    me.loops.foreach_get('vertex_index', vi)
    new.vertices.add(len(v))
    new.vertices.foreach_set('co', v.ravel())
    new.loops.add(nl)
    new.loops.foreach_set('vertex_index', vi[order])
    new.polygons.add(np_)
    new.polygons.foreach_set('loop_start', start)
    for layer in me.uv_layers:
        uv = np.empty(nl * 2, F)
        layer.uv.foreach_get('vector', uv)
        new.uv_layers.new(name=layer.name).uv.foreach_set('vector', uv.reshape(-1, 2)[order].ravel())
    new.update(calc_edges=True)
    if 'wn' in me.attributes:
        n = np.empty(nl * 3, F)
        me.attributes['wn'].data.foreach_get('vector', n)
        n = n.reshape(-1, 3)[order] * np.array([-1, 1, 1], F)
        new.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', n.ravel())
    for m in me.materials:
        new.materials.append(m)
    slots = np.empty(np_, np.int32)
    me.polygons.foreach_get('material_index', slots)
    new.polygons.foreach_set('material_index', slots)
    out = bpy.data.objects.new(name, new)
    bpy.context.collection.objects.link(out)
    if not shared:
        out['twin'], out['mirror'] = ob.name, 1
        L.FIELDS[out.name] = L.FIELDS.get(ob.name)
    return out


# --- Écailles ---------------------------------------------------------------------------------------------------

def shingles(a, b, seed=0, reach=1.42, belly=0.40, wide=0.57):
    """Tuiles posées en quinconce. a : en travers (une écaille par unité) ; b : le long, un rang par
    unité, vers la pointe. Rend (tirage, de la racine 0 à la pointe 1, travers -1 à 1, distance au
    bord en écailles, levée 0 à 1, jour : moins de 1 dans l'ombre de l'écaille du dessus)."""
    def look(r):
        off = 0.5 * np.mod(r, 2)
        c = np.round(a - off)
        h1, h2 = hashed(r, c, seed), hashed(c, r, seed + 3)
        x = a - off - c + 0.12 * (h1 - 0.5)
        q = (b - r + 0.18 * (h2 - 0.5)) / reach
        u = np.clip((q - belly) / (1 - belly), 0, 1)
        return h1, q, x, wide * np.sqrt(np.clip(1 - u ** 2.3, 0, 1))
    r = np.floor(b)
    t1, q1, x1, w1 = look(r - 1)
    t2, q2, x2, w2 = look(r)
    top = (q1 < 1) & (np.abs(x1) < w1)
    out = np.maximum(np.abs(x1) - w1, 0) + np.maximum(q1 - 1, 0) * reach
    tone, q, x, w = np.where(top, t1, t2), np.where(top, q1, q2), np.where(top, x1, x2), np.where(top, w1, w2)
    d = np.minimum(np.maximum(w - np.abs(x), 0), np.maximum(1 - q, 0) * reach * 0.8)
    lift = np.clip(q, 0, 1) * (1 - 0.55 * np.clip(np.abs(x) / wide, 0, 1) ** 2)
    light = np.where(top, 1.0, L.step(-0.02, 0.20, out))
    return tone, np.clip(q, 0, 1), np.clip(x / np.maximum(w, 0.05), -1, 1), d.astype(F), lift.astype(F), light.astype(F)


class Hide:
    """Peau d'une pièce en forme de boudin. line : axe (x, y, f) dans le sens où pointent les
    écailles ; radius : rayon de la peau le long de l'axe ; count : écailles sur le tour ;
    back, belly : demi-angles du rang de grandes plaques du dos et de celles du ventre (0 : aucune) ;
    rows : rangs d'écailles par plaque de ventre ; up : côté du dos ; fit : (abscisse, abscisse, rangs),
    un nombre entier de rangs entre deux pivots, pour que les tronçons se suivent sans couture."""

    def __init__(self, line, radius, count, back=0.0, belly=0.0, rows=2.0, aspect=0.95, up=(0, 1, 0), phase=0.0, fit=None):
        P = L.spline(rig(line), 64)
        r = L.spread(radius, 64) * S
        self.P, self.s, self.r = P, L.arc_length(P), r
        self.T, self.N, self.D = L.frames(P, L.unit(np.asarray(up, float) * np.array([1, 1, -1])))
        pace = math.tau * r / count * aspect
        self.b = phase + np.concatenate([[0], np.cumsum(np.diff(self.s) * 2 / (pace[1:] + pace[:-1]))])
        if fit:
            a, b = np.interp(np.array(fit[:2]) * S, self.s, self.b)
            self.b = (self.b - a) * fit[2] / (b - a)
        self.count, self.back, self.belly, self.rows, self.fit = count, back, belly, rows, fit

    def read(self, P, N=None):
        """(angle depuis le dos, rang, taille d'une écaille en mètres du modèle, pôle : 1 là où la peau
        ferme le bout du boudin et où les écailles se tasseraient). N : normales, pour les pôles."""
        d, s = L.pmap(lambda p: L.seg_dist(p, self.P), P)
        at = lambda V: np.stack([np.interp(s, self.s, V[:, k]) for k in range(3)], 1)
        o = P - at(self.P)
        ang = np.arctan2((o * at(self.D)).sum(1), (o * at(self.N)).sum(1))
        b = np.interp(s, self.s, self.b)
        r = np.interp(s, self.s, self.r)
        far = d / r
        if not self.fit:                                                 # aux deux bouts, les rangs suivent la calotte
            q = s / self.s[-1]
            b = b + (L.step(0.80, 1.0, q) - L.step(0.20, 0.0, q)) * np.clip(1 - far, -0.2, 1) * self.count / math.tau * 0.9
        pole = np.zeros(len(P), F) if N is None else L.step(0.55, 0.30, far) * L.step(0.55, 0.85, np.abs((N * at(self.T)).sum(1)))
        return ang.astype(F), b.astype(F), (r * math.tau / self.count).astype(F), pole.astype(F)


SLATE = dict(dark=(20, 23, 30), mid=(58, 66, 78), light=(142, 152, 160), back=(34, 38, 48), belly=(120, 126, 128), belly_dark=(54, 56, 62), skin=(26, 27, 34))


def scaly(t, hide, pal=SLATE, seed=0, worn=0.6, relief=0.13, soft=None, folds=1.0):
    """Peau d'écailles : grandes plaques au dos, tuiles sur les flancs, plaques larges au ventre.
    soft (0 à 1) : endroits où l'écaille s'efface (plis, paupières) ; folds : peau nue au creux des
    plis. Rend (couleurs, relief, zones)."""
    P = t.P
    ang, b, size, pole = hide.read(P, t.N)
    turn = np.abs(ang)
    n = L.pmap(lambda p: L.fbm(p, 7, 4, seed + 1), P)
    g = L.pmap(lambda p: L.fbm(p, 60, 2, seed + 2), P)
    wob = 0.06 * n
    is_back = turn < hide.back
    is_belly = turn > math.pi - hide.belly
    a = ang / math.tau * hide.count
    tone, q, x, d, lift, light = shingles(a + wob, b, seed)
    grain = size / np.maximum(t.R, 1e-5)
    if hide.back:                                                        # grandes plaques du dos, sur un seul rang
        o = shingles(np.where(is_back, 0.5 * ang / hide.back * 0.92, 0), b * 0.5, seed + 5, wide=0.52)
        tone, q, x, d, lift, light = (np.where(is_back, new, old) for new, old in zip(o, (tone, q, x, d, lift, light)))
        grain = np.where(is_back, grain * 2.4, grain)
    k = L.step(1.8, 4.5, grain) * (1 - pole)                             # on ne peint que ce que l'image peut montrer
    if soft is not None:
        k = k * (1 - np.clip(soft, 0, 1))
    c = L.mix(pal['dark'], pal['mid'], np.clip(0.46 + 0.62 * n + k * (0.70 * (tone - 0.5) + 0.32 * (q - 0.5)) + 0.18 * g, 0, 1))
    c = L.mix(c, pal['back'], L.step(1.25, 0.45, turn + 0.4 * n) * 0.72) * (1 - 0.12 * pole)[:, None]
    c = c * (1 - 0.62 * k * L.step(0.12, 0.0, d) * L.step(0.10, 0.4, q))[:, None]                   # joint
    c = c * (1 - 0.55 * k * (1 - light))[:, None]
    c = c * (1 - 0.34 * k * L.step(0.32, 0.0, q))[:, None]
    if (pole > 0.02).any():                                              # au bout du boudin : petites écailles en tous sens
        d1, d2, ident = L.pmap(lambda p: L.cells(p, 1.0, seed + 12), (P / np.maximum(size, 1e-5)[:, None] * 0.85).astype(F))
        small = L.mix(pal['dark'], pal['mid'], np.clip(0.40 + 0.5 * n + 0.6 * (ident - 0.5) + 0.18 * g, 0, 1)) * (1 - 0.60 * L.step(0.16, 0.02, d2 - d1))[:, None]
        small = L.mix(small, pal['light'], L.step(0.40, 0.10, d1) * 0.20 * worn)
        c = L.mix(c, small, pole * L.step(1.8, 4.5, grain))
    rim = k * L.step(0.10, 0.17, d) * L.step(0.34, 0.20, d) * L.step(0.45, 0.9, q)                   # bord usé
    c = L.mix(c, pal['light'], np.clip(rim * worn * (0.35 + 0.65 * tone), 0, 1))
    keel = k * L.step(0.14, 0.02, np.abs(x)) * L.step(0.10, 0.45, q)
    c = L.mix(c, pal['light'], keel * 0.26 * worn)
    h = size * relief * k * (lift + 0.35 * keel)
    if hide.belly:                                                       # plaques du ventre : larges, lisses, l'une sur l'autre
        v = b / hide.rows + 0.10 * np.cos(ang) + 0.05 * n
        i = np.floor(v)
        e = v - i
        side = np.clip((math.pi - turn) / hide.belly, 0, 1)
        tone = hashed(i, 1.7, seed)
        w = L.mix(pal['belly_dark'], pal['belly'], np.clip(0.55 + 0.5 * n + 0.35 * (tone - 0.5) + 0.25 * g - 0.55 * side ** 3, 0, 1))
        streak = L.pmap(lambda p: L.gnoise(p, seed + 9), np.stack([ang * 16, e * 1.2, i], 1).astype(F))
        w = w * (1 + 0.14 * streak)[:, None]
        w = w * (1 - 0.72 * L.step(0.16, 0.0, e))[:, None]
        w = L.mix(w, np.asarray(pal['belly'], F) * 1.25, L.step(0.72, 0.90, e) * L.step(1.0, 0.95, e) * 0.55)
        c = np.where(is_belly[:, None], w, c)
        c = np.where(is_belly[:, None], c * (1 - 0.55 * L.step(0.90, 1.0, side))[:, None], c)
        h = np.where(is_belly, size * 0.55 * L.step(0.0, 0.95, e) * L.step(1.0, 0.86, side), h)
    c = L.mix(c, pal['skin'], np.clip(L.step(-6, -60, t.C1) * 0.55 + L.step(0.62, 0.26, t.O) * 0.45, 0, 0.88) * folds)
    c = L.mix(c, pal['light'], L.step(22, 110, t.C1) * 0.34)
    c = L.mix(c, np.asarray((150, 172, 196), F), np.clip(t.U, 0, 1) ** 3 * k * L.step(0.25, 0.55, lift) * 0.16)     # ciel sur les écailles
    return c, h.astype(F), dict(ang=ang, turn=turn, b=b, noise=n, grain=g, back=is_back, belly=is_belly, tone=tone, q=q, d=d, lift=lift, k=k, size=size, pole=pole)


# --- Cornes, griffes, dents : tuiles et pièces -----------------------------------------------------------------------

def horn_tile(foot, mid, tip, rings=16, seed=0, groove=0.45, streaks=1.0):
    """Corne : u autour, v du pied à la pointe ; anneaux serrés au pied, stries en long, pointe lisse."""
    def paint(u, v):
        q = np.asarray(u) * math.tau
        v = np.asarray(v)
        n = L.gnoise(np.stack([np.cos(q) * 1.6, np.sin(q) * 1.6, v * 7], 1).astype(F), seed)
        s = L.gnoise(np.stack([np.cos(q) * 7, np.sin(q) * 7, v * 2.2], 1).astype(F), seed + 1)
        g = L.gnoise(np.stack([np.cos(q) * 15, np.sin(q) * 15, v * 40], 1).astype(F), seed + 2)
        c = L.mix(foot, mid, L.step(0.0, 0.42, v + 0.12 * n))
        c = L.mix(c, tip, L.step(0.45, 0.98, v + 0.14 * n))
        c = c * (1 + streaks * (0.20 * s + 0.08 * g))[:, None]
        r = v ** 0.85 * rings + 0.55 * n
        e = r - np.floor(r)
        fade = L.step(0.92, 0.45, v)
        c = c * (1 - groove * L.step(0.26, 0.0, e) * fade)[:, None]
        c = L.mix(c, np.clip(c * 1.5 + 12, 0, 255), L.step(0.50, 0.86, e) * L.step(1.0, 0.92, e) * fade * 0.42)
        c = c * (0.62 + 0.38 * L.step(0.0, 0.10, v))[:, None]
        return np.clip(c, 0, 255), None
    return lambda u, v: paint(u, v)[0]


def horn(bag, points, radii, kind=0, sides=7, n=10, flat=1.0, up=None, mat='corne', twist=0.0):
    """Corne, épine ou griffe le long de points (x, y, f) ; kind : numéro du dessin de la tuile."""
    P = L.spline(rig(points), n)
    r = L.spread(radii, n) * S
    if up is not None:
        up = np.broadcast_to(L.unit(np.asarray(up, float) * np.array([1, 1, -1])), P.shape)
    L.tube(bag, mat, P, np.maximum(r, 0.0006), sides, flat=flat, up=up, unit=True, u0=T.VARIANT * kind, twist=twist)
    return P


def tooth(bag, foot, tip, r, bend=0.10, sides=5, mat='dent'):
    """Croc recourbé vers la gorge."""
    a, b = np.asarray(foot, float), np.asarray(tip, float)
    ln = np.linalg.norm(b - a)
    mid = (a + b) / 2 + np.array([0, 0, bend * ln])
    L.tube(bag, mat, L.spline(rig([a, mid, b]), 4), np.array([1.0, 0.86, 0.52, 0.04]) * r * S, sides, flat=0.72, up=np.broadcast_to([0, 0, -1.0], (4, 3)), unit=True)


def tooth_tile(root=(112, 84, 56), body=(214, 204, 178), tip=(240, 236, 222), seed=0):
    def paint(u, v):
        q = np.asarray(u) * math.tau
        n = L.gnoise(np.stack([np.cos(q) * 2.5, np.sin(q) * 2.5, np.asarray(v) * 3], 1).astype(F), seed)
        c = L.mix(root, body, L.step(0.02, 0.36, v + 0.10 * n))
        return L.mix(c, tip, L.step(0.5, 1.0, v)) * (1 + 0.10 * n)[:, None]
    return paint


def eye_tile(iris, deep, rim, slit=0.055, seed=0):
    """Œil fendu ; v : du regard (0) vers l'arrière, u : autour (0,25 et 0,75 : haut et bas)."""
    def paint(u, v):
        q = np.asarray(u) * math.tau
        v = np.asarray(v)
        x, y = v * np.cos(q), v * np.sin(q)
        n = L.gnoise(np.stack([np.cos(q) * 7, np.sin(q) * 7, v * 4], 1).astype(F), seed)
        c = L.mix(iris, deep, L.step(0.04, 0.30, v + 0.05 * n))
        c = L.mix(c, rim, L.step(0.28, 0.44, v))
        wide = slit * np.sqrt(np.clip(1 - (y / 0.32) ** 2, 0, 1))
        return L.mix(c, (6, 5, 8), L.step(wide + 0.018, wide, np.abs(x)) * (np.abs(y) < 0.32))
    return paint


def eyeball(bag, centre, gaze, r, mat='lueur_oeil', rings=7, sides=14):
    """Œil : u = 0,25 vers le haut."""
    g = L.unit(np.asarray(gaze, float) * np.array([1, 1, -1]))
    up = L.unit(np.array([0, 1.0, 0]) - g * g[1])
    side = np.cross(up, g)
    c = rig([centre])[0]
    a = np.linspace(0, 1, rings) * 1.9
    t = np.arange(sides) / sides * math.tau
    ring = np.cos(t)[:, None] * side + np.sin(t)[:, None] * up
    P = [c + r * S * (math.cos(b) * g + math.sin(b) * ring) for b in a]
    P[0] = np.repeat((c + r * S * g)[None], sides, 0) + 1e-5 * ring
    bag.grid(mat, np.array(P)[::-1], (a / 1.9 * 0.62)[::-1], np.linspace(0, 1, sides + 1), closed=True)


def eye_socket(f, centre, gaze, r, slant=0.25, tall=0.60, wide=1.12, lid=0.018, hood=0.0):
    """Paupières de reptile : bourrelet fondu dans la face, fendu en amande. slant > 0 : air méchant ;
    hood : paupière du haut plus basse. Une seule des deux ; gaze : direction du regard."""
    g = L.unit(np.asarray(gaze, float) * np.array([1, 1, -1]))
    e = A.Local(f, rig([centre])[0], scale=S)
    e.R = L.aim(g)
    e.angles = A.euler(e.R)
    sign = 1 if gaze[0] > 0 else -1
    turn = -sign * slant
    e.ell((0, 0, 0), (r + lid, r + lid * 0.9, r + lid * 0.7), 0.050)
    e.ell((0, -r * hood, r * 0.95), (r * wide, r * tall, r * 0.90), 0.006, (0, 0, turn), 'cut')
    e.ell((0, 0, 0), (r + 0.003,) * 3, 0.004, None, 'cut')
    for s, bulk in ((1, 0.80), (-1, 0.58)):
        line = []
        for k in range(9):
            a = math.pi * k / 8
            px, py = math.cos(a) * r * wide, s * math.sin(a) * r * tall * 1.15
            qx, qy = px * math.cos(turn) - py * math.sin(turn), px * math.sin(turn) + py * math.cos(turn) - r * hood
            line.append((qx, qy, math.sqrt(max((r + lid * 0.45) ** 2 - qx * qx - qy * qy, 1e-5))))
        e.path(line, np.array([0.40, 0.85, 1.0, 0.85, 0.40]) * lid * bulk, 0.012, 18)
    return e


# --- Voiles des ailes ------------------------------------------------------------------------------------------------

def sheet(bag, mat, pts, uv, nor, slack, quads, thick=0.014):
    """Peau mince : deux faces, écartées de thick (m) là où slack vaut 1, jointes là où il vaut 0."""
    pts, uv, nor, slack = np.array(pts), np.array(uv), np.array(nor), np.array(slack)[:, None]
    a, b = pts[quads[0][0]], pts[quads[0][1]]
    up = np.cross(b - a, pts[quads[0][2]] - a) @ nor[quads[0][0]] > 0
    for sign in (1, -1):
        faces = [tuple(int(i) for i in (q if up == (sign > 0) else q[::-1])) for q in quads]
        bag.add(mat, pts + nor * slack * sign * thick * S, faces, np.concatenate([uv[list(q)] for q in faces]))


def veil(bag, mat, foot, way, ln, wide, face=(1, 0, 0), curl=(0, -0.3, 0), wave=0.06, phase=0.0, rows=7, cols=2, cup=0.22, kind=0, shape=((0, 0.36), (0.22, 0.86), (0.42, 1.0), (0.75, 0.62), (1, 0.03))):
    """Nageoire en ruban : du pied, dans la direction way, courbée par curl et ondulant de wave ;
    face : côté vers lequel le plat regarde ; shape : largeur le long du ruban."""
    p, d = np.asarray(foot, float), L.unit(np.asarray(way, float))
    n0 = L.unit(np.asarray(face, float) - d * (np.asarray(face, float) @ d))
    t = np.linspace(0, 1, rows + 1)
    line = p + d * ln * t[:, None] + np.asarray(curl, float) * ln * t[:, None] ** 2 + n0 * (wave * ln * np.sin(t * 5.2 + phase) * t)[:, None]
    way_ = L.unit(np.gradient(line, axis=0))
    side = L.unit(np.cross(way_, n0))
    n = L.unit(np.cross(side, way_))
    w = np.interp(t, *zip(*shape)) * wide
    u = np.linspace(0, 1, cols + 1)
    P = line[:, None] + side[:, None] * (w[:, None] * (u - 0.5))[..., None] + n[:, None] * (w[:, None] * cup * np.sin(math.pi * u))[..., None]
    N = np.repeat(n[:, None], cols + 1, 1) * np.array([1, 1, -1])
    idx = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    quads = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(rows) for j in range(cols)]
    V, U = np.meshgrid(t, u, indexing='ij')
    slack = np.sin(math.pi * U) * (1 - V) ** 0.5
    sheet(bag, mat, rig(P.reshape(-1, 3)), np.stack([V + T.VARIANT * kind, U], -1).reshape(-1, 2), N.reshape(-1, 3), slack.ravel(), quads, 0.010)


def notches(cols, cuts):
    """Accrocs du bord libre, pour tear : cuts = {colonne: profondeur}."""
    return lambda u: sum(d * np.clip(1 - np.abs(u - c / cols) * cols * 1.6, 0, 1) for c, d in cuts.items())


def sail(bag, mat, lead, trail, rows=12, cols=8, first=0.03, sag=0.20, scallop=0.16, tear=None, bound=None, ripple=0.035, folds=3.0, thick=0.014, slits=(), bulge=0.0, seed=0, axis=(0, 1, 0), kind=0):
    """Peau tendue entre deux os, lead (u = 0) et trail (u = 1), lignes de points (x, y, f) du poignet
    vers les bouts (v). Le bord libre est au bout des os (scallop : son feston ; tear(u) : ses
    accrocs) ou, si bound est donné, le long de trail passé v = bound. slits : fentes (colonne, rang de
    départ, rang d'arrivée, largeur en u) ; celle qui finit au dernier rang est une déchirure ouverte.
    axis : direction du creux et des plis ; kind : numéro du dessin de la tuile."""
    A_, B_ = L.spline(rig(lead), 60), L.spline(rig(trail), 60)
    at = lambda M, v: np.stack([np.interp(v, np.linspace(0, 1, 60), M[:, k]) for k in range(3)], -1)
    U, V = np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1))
    if bound is None:
        end = 1 - scallop * np.sin(math.pi * U) ** 0.8 - (tear(U) if tear else 0)
        V = first + (end - first) * V ** 0.92
        free = np.linspace(0, 1, rows + 1)[:, None] ** 6 * np.ones_like(U)
    else:
        V = first + (1 - first) * V
        w = np.clip((V - bound) / (1 - bound), 0, 1)
        end = 1 - (scallop * np.sin(math.pi * w) ** 0.8 + (tear(w) if tear else 0)) * (V > bound)
        free = U ** 6 * (V > bound)
        U = U * end
    P = at(A_, V) * (1 - U)[..., None] + at(B_, V) * U[..., None]
    arch = np.sin(math.pi * U)
    fall = S * (-sag * arch * V + ripple * np.sin(U * folds * math.tau) * V * arch ** 0.5 + bulge * arch * np.sin(math.pi * V))
    P = P + fall[..., None] * np.asarray(axis, float) * np.array([1, 1, -1])
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    N = L.unit(np.cross(dv, du))
    if N[..., 1].mean() < 0:
        N = -N
    idx = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    left, right = idx.copy(), idx.copy()                                 # bords gauche et droit de chaque colonne
    pts, uv, nor, slack = list(P.reshape(-1, 3)), list(np.stack([V + T.VARIANT * kind, U], -1).reshape(-1, 2)), list(N.reshape(-1, 3)), list((1 - free).ravel())
    g = np.random.default_rng(seed)
    for col, r0, r1, wide in slits:
        for i in range(r0 + 1, r1 + (r1 >= rows)):
            q = (i - r0) / (r1 - r0)
            w = wide * (q ** 0.8 if r1 >= rows else math.sin(math.pi * q) ** 0.75)
            here, across = P[i, col].copy(), du[i, col] * cols
            for table, way in ((left, -1), (right, 1)):
                off = way * w * g.uniform(0.75, 1.25)
                k = idx[i, col] if way < 0 else len(pts)
                if way > 0:
                    pts.append(None), uv.append(None), nor.append(N[i, col]), slack.append(0.0)
                pts[k] = here + across * off + N[i, col] * S * g.uniform(-0.03, 0.03)
                uv[k] = np.array([V[i, col] + T.VARIANT * kind, U[i, col] + off])
                slack[k] = 0.1
                table[i, col] = k
    quads = [(right[i, j], left[i, j + 1], left[i + 1, j + 1], right[i + 1, j]) for i in range(rows) for j in range(cols)]
    sheet(bag, mat, pts, uv, nor, slack, quads, thick)


def fin(bag, mat, bones, spines, girth=0.040, bone='corne', kind=2, tone=0, rows=6, cols=3, scallop=0.24, axis=(1, 0, 0), sides=5, ripple=0.02, loose=0.0):
    """Nageoire tendue entre des rayons. bones : lignes (x, y, f) du pied à la pointe ; spines :
    dépassement de chaque rayon au-delà de la peau (m) ; tone : numéro du dessin de la peau, ou un par
    intervalle ; loose : creux de la peau."""
    for line, over in zip(bones, spines):
        line = np.asarray(line, float)
        d = L.unit(line[-1] - line[-2])
        horn(bag, [line[0] - L.unit(line[1] - line[0]) * 0.05, *line[1:-1], line[-1], line[-1] + d * over], np.array([1.0, *np.linspace(0.85, 0.5, len(line) - 2), 0.36, 0.05]) * girth, kind, sides, len(line) + 3, mat=bone)
    for k, (a, b) in enumerate(zip(bones, bones[1:])):
        sail(bag, mat, a, b, rows, cols, 0.0, loose, scallop, None, None, ripple, 1.0, axis=axis, kind=tone[k] if np.ndim(tone) else tone)


def sail_tile(low, high, vein, seed=0, across=9, net=1.0, glow=None, scars=0, edge=None):
    """Peau d'aile ; u d'un os à l'autre, v du poignet au bord. Tendue et claire au milieu, veines
    ramifiées, plis en éventail, bord effrangé et sombre. glow : lumière qui passe au travers."""
    def paint(u, v):
        u, v = np.asarray(u, F), np.asarray(v, F)
        p = np.stack([u * (0.25 + v) * 2.2, v * 2.6, u * 0 + seed * 1.3], 1).astype(F)
        n = L.fbm(p, 1.6, 4, seed)
        g = L.fbm(p, 26, 2, seed + 1)
        fan = L.gnoise(np.stack([u * across * 1.7, v * 0.8, u * 0], 1).astype(F), seed + 2)
        mid = np.sin(np.pi * u) ** 0.7 * L.step(0.0, 0.45, v)
        c = L.mix(low, high, np.clip(0.14 + 0.62 * mid + 0.44 * n + 0.16 * fan, 0, 1))
        if glow is not None:
            c = L.mix(c, glow, np.clip(mid * (0.30 + 0.45 * n), 0, 0.55))
        c = c * (1 + 0.10 * g + 0.12 * fan)[:, None]
        w = np.stack([n, g, n * 0], 1) * F(0.05)
        big = L.ridges(np.stack([u * 3.2 + 0.9 * v, v * 1.5 - 0.5 * np.abs(u - 0.5), u * 0], 1).astype(F) + w, 1.0, 1, seed + 3)      # grandes veines
        small = L.ridges(np.stack([u * (0.5 + v) * 9, v * 10, u * 0], 1).astype(F) + w * 3, 1.0, 1, seed + 4)
        c = L.mix(c, vein, L.step(0.86, 0.97, big) * 0.62)
        c = L.mix(c, vein, L.step(0.90, 0.985, small) * 0.30 * net)
        bone = np.minimum(u, 1 - u) * (0.2 + v)
        c = L.mix(c, np.asarray(low, F) * 0.62, L.step(0.11, 0.0, bone) * 0.8)
        hem = L.step(0.80, 1.0, v + 0.05 * fan)
        c = L.mix(c, np.asarray(low, F) * 0.55 if edge is None else edge, hem * 0.75)
        for k in range(scars):                                            # cicatrices : traits clairs, bords froncés
            a0, b0 = hashed(k, 1.3, seed) * 0.6 + 0.2, hashed(k, 2.9, seed) * 0.5 + 0.35
            way = (hashed(k, 4.1, seed) - 0.5) * 2.4
            x, y = (u - a0) * 3, (v - b0) * 4
            s, r = x * math.cos(way) + y * math.sin(way), -x * math.sin(way) + y * math.cos(way)
            here = L.step(0.55, 0.35, np.abs(s))
            c = L.mix(c, np.asarray(high, F) * 1.35 + 14, L.step(0.030, 0.008, np.abs(r + 0.03 * n)) * here * 0.8)
            c = c * (1 - 0.30 * L.step(0.10, 0.03, np.abs(r)) * here * L.step(0.3, 0.7, np.abs(np.sin(s * 40))))[:, None]
        return np.clip(c, 0, 255)
    return paint


def bone_tile(dark, mid, light, joints=(0.36, 0.70), seed=0):
    """Doigt d'aile : peau tendue sur l'os, tendons en long, rides et callosités aux articulations."""
    def paint(u, v):
        q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
        ring = np.stack([np.cos(q), np.sin(q)], 1)
        n = L.fbm(np.stack([ring[:, 0] * 0.8, ring[:, 1] * 0.8, v * 9], 1).astype(F), 1.0, 4, seed)
        cord = L.gnoise(np.stack([ring[:, 0] * 3.2, ring[:, 1] * 3.2, v * 1.6], 1).astype(F), seed + 1)
        g = L.fbm(np.stack([ring[:, 0] * 6, ring[:, 1] * 6, v * 60], 1).astype(F), 1.0, 2, seed + 2)
        near = np.max([L.step(0.075, 0.012, np.abs(v - j)) for j in joints], 0)
        fold = np.sin(v * 420 + 2.2 * n)
        c = L.mix(dark, mid, np.clip(0.46 + 0.55 * n + 0.42 * cord + 0.22 * g, 0, 1))
        c = L.mix(c, light, np.clip(L.step(0.25, 0.62, cord + 0.3 * n) * 0.40 + near * (0.34 + 0.4 * g), 0, 0.8))
        c = c * (1 - near * 0.40 * L.step(0.2, -0.8, fold))[:, None]
        return np.clip(c * (0.72 + 0.28 * L.step(0.0, 0.10, v))[:, None], 0, 255)
    return paint


# --- Anatomie --------------------------------------------------------------------------------------------------------

def quills(bag, mat, rows, g, kind=0, sag=0.0, sides=3, n=6):
    """Barbe ou crinière de piquants souples : rows = [(pied, direction, longueur, rayon)]."""
    for foot, way, ln, r in rows:
        p, d = np.asarray(foot, float), L.unit(np.asarray(way, float))
        ts = np.linspace(0, 1, 4)
        bend = np.array([g.uniform(-0.06, 0.06), sag, g.uniform(-0.04, 0.04)])
        horn(bag, [p + d * ln * t + bend * ln * t * t for t in ts], [r, r * 0.86, r * 0.52, r * 0.06], kind, sides, n, mat=mat)


def trunk(step, ribs=0.6, bulk=1.0, lean=0.0):
    """Tronc : poitrail profond, épaules d'ailes, bassin, échine ; ribs : relief des côtes (0 à 1)."""
    f, h = block((-1.32, 1.32), (0.86, 3.50), (-3.10, 2.80), step)
    w = bulk
    h.ell((0, 2.24, 0.75), (0.84 * w, 0.84, 1.15), 0.10)
    h.ell((0, 1.84, 0.95), (0.50 * w, 0.56, 0.95), 0.18)
    h.ell((0, 2.16, -0.35), ((0.68 - 0.10 * lean) * w, 0.68 - 0.12 * lean, 1.15), 0.18)
    h.ell((0, 2.12, -1.25), (0.58 * w, 0.56, 0.95), 0.18)
    h.path([(0, 2.10, -1.8), (0, 2.03, -2.3), (0, 2.02, -2.60)], [0.50, 0.44, 0.42], 0.12, 14)
    h.path([(0, 2.56, 1.20), (0, 2.68, 1.75), (0, 2.72, 2.15)], [0.62, 0.52, 0.455], 0.15, 14)
    h.path([(0.28, 1.62, 1.40), (0.62, 2.06, 1.30), (0.84, 2.60, 1.08)], [0.24, 0.33, 0.33], 0.10, 18, both=True)      # pectoraux
    h.path([(0.82, 2.74, 1.02), (0.62, 2.88, 0.55), (0.46, 2.76, 0.0), (0.36, 2.52, -0.60)], [0.29, 0.22, 0.17, 0.10], 0.18, 22, both=True)      # épaule, fondue dans le dos
    h.path([(0.62, 2.40, 0.85), (0.60, 2.30, 0.20), (0.42, 2.20, -0.70)], [0.26, 0.18, 0.08], 0.10, 18, both=True)
    h.ell((0.74, 2.74, 1.02), (0.37, 0.37, 0.46), 0.12, both=True)                                                         # la rotule de l'aile s'y cache
    h.ell((0.50, 2.10, -1.15), (0.34, 0.50, 0.56), 0.08, (0.25, 0, 0), both=True)                                          # hanches
    h.path([(0.42, 2.40, -1.0), (0.34, 2.36, -1.7), (0.20, 2.18, -2.4)], [0.25, 0.22, 0.12], 0.09, 18, both=True)
    h.path([(0, 3.06, 1.70), (0, 3.10, 0.80), (0, 2.90, -0.20), (0, 2.70, -1.10), (0, 2.46, -2.0), (0, 2.38, -2.6)], [0.10, 0.14, 0.13, 0.12, 0.11, 0.09], 0.10, 40)
    if ribs:
        for k in range(8):
            q = 1.10 - 0.30 * k
            s = 1 - 0.030 * k * k * 0.5
            h.path([(0.28 * w, 2.92 - 0.05 * k, q + 0.10), (0.74 * w * s, 2.50 - 0.03 * k, q), (0.72 * w * s, 2.02, q - 0.12), (0.44 * w * s, 1.66 + 0.02 * k, q - 0.16)], np.array([0.030, 0.052, 0.050, 0.020]) * (0.6 + 0.7 * ribs), 0.05, 20, both=True)
    return f, h


def segment(step, length, radii, cords=0.08, nape=0.10, way=1, swell=1.0):
    """Tronçon de cou (way = 1, vers l'avant) ou de queue (way = -1), du pivot (f = 0) au suivant :
    bouts ronds centrés sur les pivots, pour que la jointure tienne quand il plie. swell : ventre des
    muscles entre deux pivots (0 : tout droit)."""
    r0, r1 = radii
    ends = sorted((-way * (r0 + 0.06), way * (length + r1 + 0.06)))
    length = length * way
    rm = (r0 + r1) / 2
    f, h = block((-r0 - 0.16, r0 + 0.16), (-r0 - 0.20, r0 + 0.26), ends, step)
    h.path([(0, 0, 0), (0, 0, length)], [r0, r1], 0.02, 4)
    if cords:
        h.path([(r0 * 0.62, r0 * 0.30, 0.0), (rm * (0.62 + 0.10 * swell), rm * (0.30 - 0.08 * swell), length / 2), (r1 * 0.62, r1 * 0.30, length)], [r0 * 0.50, rm * (0.50 + 0.03 * swell), r1 * 0.50], cords, 14, both=True)
        h.path([(0, -r0 * 0.40, 0), (0, -rm * (0.40 + 0.10 * swell), length / 2), (0, -r1 * 0.40, length)], [r0 * 0.68, rm * (0.68 + 0.03 * swell), r1 * 0.68], cords, 14)
    if nape:
        h.path([(0, r0 * 0.86, 0), (0, r0 * 0.90, length / 2), (0, r1 * 0.86, length)], [nape, nape * 1.1, nape], 0.08, 14)
    return f, h


def arm(step):
    """Bras d'aile droit : épaule, humérus, coude, avant-bras jusqu'au poignet."""
    f, h = block((-0.44, 3.60), (-0.46, 0.62), (-0.86, 0.86), step)
    h.ell((0.02, 0, 0), (0.29, 0.28, 0.31), 0.05)
    h.path([(0, 0, 0), (0.8, 0.14, -0.14), ELBOW], [0.24, 0.17, 0.15], 0.05, 20)
    h.path([(0.20, 0.03, 0.09), (0.62, 0.12, 0.10), (1.30, 0.20, -0.18)], [0.17, 0.18, 0.08], 0.06, 18)                      # biceps
    h.path([(0.20, 0.05, -0.11), (0.70, 0.17, -0.30), (1.42, 0.27, -0.40)], [0.16, 0.15, 0.08], 0.06, 18)                     # triceps
    h.ell(ELBOW, (0.19, 0.17, 0.19), 0.05)
    h.path([ELBOW, (2.4, 0.20, 0.05), WRIST], [0.15, 0.125, 0.115], 0.05, 20)
    h.path([(1.62, 0.27, -0.24), (2.10, 0.28, 0.02), (2.85, 0.17, 0.32)], [0.13, 0.135, 0.06], 0.05, 18)
    h.path([(1.70, 0.17, -0.40), (2.20, 0.15, -0.16), (2.90, 0.10, 0.18)], [0.11, 0.115, 0.05], 0.05, 18)
    h.ell(WRIST, (0.17, 0.15, 0.17), 0.05)
    return f, h


def thigh(step):
    f, h = block((-0.52, 0.52), (-1.34, 0.56), (-0.66, 0.82), step)
    h.path([(0, 0.05, -0.05), (0, -0.40, 0.14), (0, -0.78, 0.34), KNEE], [0.44, 0.37, 0.27, 0.225], 0.05, 24)
    h.path([(0, 0.05, -0.24), (0, -0.42, -0.10), (0, -0.86, 0.22)], [0.26, 0.24, 0.12], 0.08, 18)
    h.path([(0, 0.0, 0.26), (0, -0.42, 0.42), (0, -0.90, 0.52)], [0.22, 0.20, 0.13], 0.08, 18)
    h.ell((0, -1.0, 0.52), (0.17, 0.17, 0.15), 0.05)
    return f, h


def shin(step, toes=((-0.17, -0.34), (0.0, 0.0), (0.17, 0.34))):
    """Jarret et serres : genou au pivot, talon levé, trois doigts devant, un derrière."""
    f, h = block((-0.52, 0.52), (-1.16, 0.32), (-0.86, 0.86), step)
    h.ell((0, 0, 0), (0.22, 0.22, 0.23), 0.04)
    h.path([(0, 0.0, 0.0), (0, -0.30, -0.12), (0, -0.60, -0.27), (0, -0.80, -0.30)], [0.200, 0.180, 0.125, 0.120], 0.05, 20)
    h.path([(0, -0.10, -0.16), (0, -0.40, -0.32), (0, -0.70, -0.38)], [0.13, 0.12, 0.05], 0.05, 16)
    h.path([(0, -0.80, -0.30), (0, -0.92, -0.16), (0, -1.00, 0.02)], [0.120, 0.112, 0.125], 0.05, 14)
    for x, a in toes:
        d = np.array([math.sin(a), 0, math.cos(a)])
        p = np.array([x * 0.55, -1.0, 0.02])
        h.path([p, p + d * 0.17 + (0, 0.035, 0), p + d * 0.32 + (0, -0.012, 0), p + d * 0.42 + (0, -0.02, 0)], [0.092, 0.088, 0.084, 0.070], 0.035, 18)
        h.ell(p + d * 0.17 + (0, 0.055, 0), (0.070, 0.060, 0.080), 0.03)
    h.path([(0, -0.96, -0.10), (0, -0.99, -0.28), (0, -1.03, -0.40)], [0.085, 0.075, 0.060], 0.04, 12)
    return f, h


def foot_claws(bag, toes=((-0.17, -0.34), (0.0, 0.0), (0.17, 0.34)), kind=2, ln=0.34):
    """Serres des trois doigts et de l'ergot."""
    for x, a in toes:
        d = np.array([math.sin(a), 0, math.cos(a)])
        p = np.array([x * 0.55, -1.0, 0.02]) + d * 0.40
        horn(bag, [p + (0, 0.0, 0), p + d * ln * 0.45 + (0, 0.035, 0), p + d * ln * 0.85 + (0, -0.045, 0), p + d * ln + (0, -0.110, 0)], [0.066, 0.058, 0.032, 0.004], kind, 6, 7, 0.75, (0, 1, 0))
    horn(bag, [(0, -1.02, -0.36), (0, -1.00, -0.52), (0, -1.08, -0.64)], [0.055, 0.040, 0.004], kind, 6, 6, 0.75, (0, 1, 0))


def crest(f, x, q):
    """Hauteur de la peau (m du jeu) au-dessus du point (x, devant q)."""
    p = f.top(x * S, -q * S)
    if p is None:
        raise ValueError('pas de peau en %.2f, %.2f' % (x, q))
    return float(p[1]) / S


def limb_objects(f, bag, name, mat, tris, weight=None, angle=60):
    """Volume et cornes d'une pièce, en objets."""
    out = [f.object(name, mat, tris, weight)]
    if bag is not None and bag.parts:
        out += bag.objects(name, angle)
    return out
