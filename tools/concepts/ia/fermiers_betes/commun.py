"""Commun aux animaux de ferme et de la vie ambiante : 134 le mouton, 135 les poules et les chiens, 136 les oiseaux et
les poissons. La commande des scripts, une bête à pièces libres, le plumage et les écailles, la laine bouclée, les poses.
Tout s'appuie sur l'atelier des bêtes (../betes), lu sans jamais y toucher.

Chaque script : python eNNN_nom.py <dossier> [choix] [brouillon]
Il rend, par animal, <dossier>/<nom>.glb (des pièces, chacune autour de son articulation), <nom>.png (sa peinture) et
<nom>.json (son titre, la place de ses pièces au repos et dans ses poses).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '../../../..'))
WORDS = ('brouillon', 'leger')
ORDER = [a for a in sys.argv[1:] if a not in WORDS]                 # <dossier> [choix]
# L'atelier des bêtes attend « <copie du jeu> <sortie> <modèle> [brouillon] » : on le lui dit ainsi avant de l'importer.
sys.argv = [sys.argv[0], GAME, ORDER[0] if ORDER else '/tmp/w', '-'] + [a for a in sys.argv[1:] if a in WORDS]
sys.path[:0] = [HERE, os.path.join(HERE, '../betes')]

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import atelier as At  # noqa: E402
from atelier import DRAFT, F, L, T, band, near, vol, wander  # noqa: E402,F401
import opus_atours as K  # noqa: E402,F401
import opus_matieres as M  # noqa: E402,F401
import parures as R  # noqa: E402,F401
import pelage  # noqa: E402

SHAPES = At.shapes()
At.shapes = lambda: SHAPES                                          # les formes du jeu, plus celles de nos bêtes à nous
EYE3 = np.eye(3)


def commande(build, choices):
    """Lance build(dossier, choix) pour le ou les choix demandés."""
    folder = os.path.abspath(ORDER[0])
    os.makedirs(folder, exist_ok=True)
    for key in ORDER[1:] or choices:
        build(folder, key)


# --- Une bête à pièces libres -----------------------------------------------------------------------------------------

class Modele(At.Bete):
    """Un animal dont on dit soi-même les pièces : bones = {pièce: articulation au repos, repère de la bête}. Il se
    sculpte et se peint comme les bêtes ; chaque pièce est rangée autour de son articulation."""

    def __init__(self, folder, name, bones, deep=0.2):
        At.forme.clear()
        L.FIELDS.clear()
        L.PLACES.clear()
        self.kind, self.folder, self.family, self.view = name, folder, name, None
        self.deep = deep
        self.bones = {n: (EYE3, np.asarray(at, float)) for n, at in bones.items()}
        self.pieces = {n: [] for n in bones}
        self.recipes, self.swatches, self.shadows, self.lamps, self.weights = {}, {}, {}, [], {}
        self.start = At.time.time()


def quadrupede(folder, name, kind):
    """Une bête aux huit pièces et aux os du jeu (animal_view.gd), rangée sous ce nom."""
    return At.Bete(kind, folder, name)


def fiche(b, title, text, poses=None, **more):
    """Écrit la fiche du modèle : titre, texte, et par pièce sa place au repos (rest) puis dans chaque pose ; une place
    est [m00, m01, m02, m10, … m22, x, y, z], lignes de la rotation puis origine."""
    seen = {p for p, obs in b.pieces.items() if obs}
    rest = {p: (np.asarray(b.bones[p][0], float), np.asarray(b.bones[p][1], float)) for p in b.pieces if p in seen}
    pack = lambda place: [round(float(v), 5) for v in np.concatenate([np.asarray(place[0], float).ravel(), np.asarray(place[1], float)])]
    card = {'titre': title, 'texte': text, 'repos': {p: pack(v) for p, v in rest.items()}, 'poses': {}, **more}
    if isinstance(b, At.Bete) and not isinstance(b, Modele):                                  # les pattes gauches : les mêmes pièces, de l'autre côté
        for p in [p for p in card['repos'] if p.startswith(('avant', 'arriere'))]:
            card['repos'][p + ':g'] = [-v if k == 9 else v for k, v in enumerate(card['repos'][p])]
    for name, pose in (poses or {}).items():
        card['poses'][name] = {p: pack(v) for p, v in pose.items() if p in seen or p.split(':')[0] in seen}
    card['repos'] = card['poses'].pop('repos', card['repos'])                                 # un repos dit par le modèle (ailes ouvertes tues)
    path = os.path.join(b.folder, b.family + '.json')
    json.dump(card, open(path, 'w'), ensure_ascii=False, indent=1)
    return path


def tourner(axis, angle):
    """Rotation d'un angle (rad) autour d'un axe."""
    a = L.unit(np.asarray(axis, float))
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return EYE3 + math.sin(angle) * k + (1 - math.cos(angle)) * (k @ k)


# --- Plumes et écailles -----------------------------------------------------------------------------------------------

@njit(fastmath=True, inline='always')
def _edge(s, point):
    """Demi-largeur d'une plume (0 à 1) : s 0 à la racine, 1 au bout ; point : 0 bout rond, 1 bout pointu."""
    if s >= 1.0:
        return 0.0
    a = min(max((s + 0.18) / 0.52, 0.0), 1.0)
    b = max((s - 0.42) / 0.58, 0.0)
    return (0.50 + 0.50 * a * a * (3 - 2 * a)) * (math.sqrt(max(1 - b * b, 0.0)) * (1 - point) + (1 - b ** 1.5) * point)


@njit(parallel=True, fastmath=True, cache=True)
def _lay(P, Q, near_, O, D, B, N, ln, wd, bend, rank, point):
    """La plume du dessus en chaque point, parmi ses voisines : s le long, w en travers (-1 à 1), x en travers (m), numéro."""
    n = len(P)
    so, wo, xo, io = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32), np.full(n, -1, np.int32)
    for q in prange(n):
        best = -9.0
        for e in range(near_.shape[1]):
            t = near_[q, e]
            if t >= len(O):
                continue
            if Q[q, 0] * N[t, 0] + Q[q, 1] * N[t, 1] + Q[q, 2] * N[t, 2] < 0.10:
                continue
            x, y, z = P[q, 0] - O[t, 0], P[q, 1] - O[t, 1], P[q, 2] - O[t, 2]
            s = (x * D[t, 0] + y * D[t, 1] + z * D[t, 2]) / ln[t]
            if s < -0.18 or s > 1.0:
                continue
            c = x * B[t, 0] + y * B[t, 1] + z * B[t, 2] - bend[t] * wd[t] * s * s
            half = wd[t] * _edge(s, point[t])
            if abs(c) >= half:
                continue
            level = s + rank[t]
            if level > best:
                best = level
                so[q], wo[q], xo[q], io[q] = s, c / half, c, t
    return so, wo, xo, io


class Plumage(pelage.Couche):
    """Des plumes (ou des écailles) couchées comme des tuiles : long, wide, space, lift en parts de la longueur donnée par
    guide ; point : 0 bout rond, 1 pointu (nombre ou fn(points)). seeds : (points, normales) déjà rangés, sinon semés."""

    def __init__(self, field, guide, long=1.25, wide=0.85, space=0.52, lift=0.10, messy=0.07, bend=0.05, point=0.0, order=0.06, seed=1, where=None, low=0.0016, seeds=None, spread=0.10, soft=0.0):
        self.guide, self.seed, self.rag, self.lift, self.soft = guide, seed, 0.0, lift, soft
        rnd = np.random.default_rng(seed + 100)
        if seeds is None:
            O, N = pelage.semer(field, lambda p: np.maximum(guide(p)[1] * space, low), seed, where)
        else:
            O, N = (np.asarray(a, F) for a in seeds)
        n = len(O)
        D, h = guide(O, N)
        turn = rnd.normal(0, messy, n)
        side = np.cross(N, D)
        D = L.unit(D * np.cos(turn)[:, None] + side * np.sin(turn)[:, None]).astype(F)
        self.O, self.N, self.D, self.B = (np.ascontiguousarray(np.asarray(a).astype(F)) for a in (O, N, D, np.cross(N, D)))
        self.h = np.maximum(h, low / space).astype(F)
        self.ln = (self.h * long * rnd.uniform(1 - spread, 1 + spread, n)).astype(F)
        self.wd = (self.h * wide / 2 * rnd.uniform(1 - spread, 1 + spread, n)).astype(F)
        self.bend = rnd.normal(0, bend, n).astype(F)
        self.rank = rnd.uniform(0, order, n).astype(F)
        self.point = np.broadcast_to(np.asarray(point(self.O) if callable(point) else point, F), (n,)).copy()
        self.tone, self.tone2 = rnd.random(n).astype(F), rnd.random(n).astype(F)
        self.tree = cKDTree(self.O + self.D * (self.ln * 0.45)[:, None])

    def at(self, P, Q):
        P, Q = np.ascontiguousarray(np.asarray(P, F)), np.ascontiguousarray(np.asarray(Q, F))
        near_ = self.tree.query(P, k=min(14, len(self.O)), workers=-1)[1].astype(np.int32).reshape(len(P), -1)
        return _lay(P, Q, near_, self.O, self.D, self.B, self.N, self.ln, self.wd, self.bend, self.rank, self.point)

    def height(self, s, w, ident):
        """Relief (m) : la plume monte vers son bout, bombée en travers."""
        h = self.h[np.maximum(ident, 0)]
        h = h * self.lift * (L.step(self.soft * 0.5, self.soft * 1.6, h) if self.soft else 1.0)     # soft (m) : plus petites, elles se couchent
        return np.where(ident >= 0, h * (0.15 + 0.85 * np.clip(s, 0, 1) ** 1.3) * (1 - 0.40 * w * w), 0).astype(F)


class Plume:
    """Ce qu'un dessin de plume reçoit en chaque point : P le milieu de la plume (toute la plume lit la même place), N,
    s le long (0 pied, 1 bout), x en travers (-1 à 1), rim du tuyau (0) au bord (1), r et q hasards de la plume."""

    def __init__(self, **k):
        self.__dict__.update(k)


def rim_of(s, x, point=0.0):
    """Du tuyau (0) au bord (1), bout compris. x : en travers, en parts de la demi-largeur la plus grande."""
    b = np.maximum((s - 0.42) / 0.58, 0)
    a = np.clip((s + 0.18) / 0.52, 0, 1)
    side = np.abs(x) / (0.50 + 0.50 * a * a * (3 - 2 * a))
    return np.hypot(b, side)


def barbes(along, across, width, seed):
    """Barbes obliques d'une plume : bruit étiré, -0,5 à 0,5. along, across (m) ; width : largeur d'une barbe (m)."""
    u = (along - np.abs(across) * 0.85) / width
    p = np.stack([u, np.sign(across) * 3 + seed * 0.37, np.abs(across) / width * 0.10], 1).astype(F)
    return L.gnoise(p, 11) * F(0.9)


def plumer(t, lay, dessin, barb=0.0013, deep=0.50, tip=1.12, tones=0.13, shaft=0.35, seed=0, relief=1.0, lift=None, down=0.0, vane=1.0):
    """Peint un plumage : dessin(Plume) -> couleurs. deep et tip : lumière au pied, sous la plume d'avant, et au bout."""
    s, w, x, i = lay.at(t.P, t.N)
    j, on = np.maximum(i, 0), i >= 0
    ln, wd = lay.ln[j], np.maximum(lay.wd[j], 1e-5)
    rim = np.where(on, rim_of(s, x / wd), 0.4)
    at = np.where(on[:, None], lay.O[j] + lay.D[j] * (ln * 0.45)[:, None], t.P)
    c = dessin(Plume(P=at, N=t.N, s=np.where(on, np.clip(s, 0, 1), 0.5).astype(F), x=np.where(on, x / wd, 0).astype(F), rim=rim.astype(F), r=lay.tone[j], q=lay.tone2[j], h=ln, here=t.P, D=lay.D[j])).astype(F)
    see = t.fine(np.full(len(t), barb * 2.0, F))
    b = barbes(s * ln, x, np.maximum(barb, t.R * 1.6), lay.tone[j] * 97 + seed) * see * vane
    see2 = t.fine(wd * 1.2)
    if down:                                                                                  # les plus petites plumes se fondent en duvet
        see2 = see2 * L.step(down * 0.5, down * 1.6, ln)
    light = 1 + (deep + (tip - deep) * L.step(0.10, 0.92, s) - 1) * see2
    light *= 1 - 0.16 * w * w * see2
    light *= 1 + tones * (lay.tone[j] - 0.5) * 2 * see2
    light *= 1 + 0.30 * b
    line = L.step(0.10, 0.03, np.abs(x) / wd) * L.step(0.10, 0.30, s) * L.step(1.0, 0.75, s) * see2
    c = c * np.where(on, light, 0.9)[:, None]
    c = c * (1 + shaft * line)[:, None]
    h = lay.height(s, w, i) * (0.35 if lift is None else lift) + 0.00022 * b * np.minimum(barb / 0.0013, 2.0) + 0.00018 * line
    return c, (h * relief).astype(F)


def carte(dessin, grounds, long, wide, res=1.3, barb=0.0016, seed=3, quill=0.5, shade=1.0, deep=0.70):
    """Échantillon d'une vraie plume (une nappe au bout levé) : dessin(Plume, fond) -> couleurs, une variante par fond.
    La tuile va du pied à la pointe ; sa découpe est dans la maille."""
    grounds = np.asarray(grounds, F)

    def paint(t):
        s, x, k = t.S, t.V * 2 - 1, t.K.astype(int)
        n = len(t)
        r = np.full(n, 0.5, F)
        c = dessin(Plume(P=np.zeros((n, 3), F), N=np.zeros((n, 3), F), s=s, x=x, rim=np.clip(rim_of(s, x), 0, 1.2).astype(F), r=r, q=r, h=np.full(n, long, F), here=t.P, D=np.zeros((n, 3), F), k=k), grounds[k]).astype(F)
        b = barbes(s * long, x * wide / 2, barb, k * 7.0 + seed)
        split = L.step(0.62, 0.78, L.gnoise(np.stack([(s * long - np.abs(x) * wide * 0.42) / 0.011, np.sign(x) * 2 + k * 3.0, x * 0], 1).astype(F), seed)) * L.step(0.35, 0.9, np.abs(x))
        light = (deep + (1.12 - deep) * L.step(0.0, 0.75, s)) * (1 + 0.34 * b) * (1 - 0.28 * split)
        c = c * light[:, None]
        tube = L.step(0.085, 0.035, np.abs(x)) * L.step(1.0, 0.8, s)
        return np.clip(L.mix(c, c * 0.45 + np.array((104, 92, 74), F) * 0.55, tube * quill), 0, 255), (0.00030 * b).astype(F)
    return _Carte(paint, long, wide, res=res, unit=True, variants=len(grounds), shade=shade)


class _Carte(T.Swatch):
    """Échantillon à la tuile dont la recette reçoit les points entiers (il lui faut le numéro de variante)."""

    def recipe(self, t):
        c, h = self.paint(t)
        return c * F(self.shade), h


def plumes(name, mat, field, roots, guide, tones, long=1.0, wide=0.5, lift=0.10, segs=3, point=0.0, seed=1, spread=0.12, jitter=0.07, bow=0.0, thick=0.10, sink=0.10, follow=0.85, way=None, soft=0.55, clear=0.0008, normals=None, closed=False):
    """De vraies plumes plantées en roots, couchées dans le sens de guide, dont le bout se lève un peu (lift). tones :
    variante de l'échantillon pour chacune (tableau ou fn(points, normales)). Rend l'objet (repère de la bête)."""
    P = np.asarray(roots, F).reshape(-1, 3)
    n = len(P)
    rnd = np.random.default_rng(seed)
    N = field.normal(P, 0.006) if normals is None else np.asarray(normals, F)
    D, h = guide(P, N)
    if way is not None:
        D = L.unit(np.broadcast_to(np.asarray(way(P, N) if callable(way) else way, float), P.shape)).astype(F)
        D = L.unit(D - N * (D * N).sum(1, keepdims=True))
    tones = np.asarray(tones(P, N) if callable(tones) else tones)
    scale = rnd.uniform(1 - spread, 1 + spread, n)
    ln, wd = h * long * scale, h * wide * rnd.uniform(1 - spread, 1 + spread, n)
    side = np.cross(N, D)
    a = rnd.normal(0, jitter, n)
    d = L.unit(D * np.cos(a)[:, None] + side * np.sin(a)[:, None])
    curl = rnd.normal(0, 0.05, n) + bow
    pts, ups = [P + N * (clear - wd * sink)[:, None]], [N]
    u = 1 - (1 - np.linspace(0, 1, segs + 1)) ** 1.6                                           # les coupes se serrent vers le bout, pour qu'il soit rond
    for k in range(segs):
        t, step = u[k + 1], ln * (u[k + 1] - u[k])
        m = field.normal(pts[-1], 0.008)
        m = np.where((m * ups[-1]).sum(1, keepdims=True) > 0.2, m, ups[-1])
        ups.append(L.unit(ups[-1] * (1 - follow) + m * follow).astype(F))
        flat = L.unit(d - ups[-1] * (d * ups[-1]).sum(1, keepdims=True) * follow)
        s_ = np.cross(ups[-1], flat)
        d = L.unit(flat + ups[-1] * (lift * (0.4 + 1.2 * t)) + s_ * (curl * t)[:, None])
        q = pts[-1] + d * step[:, None]
        v = field.value(q)
        pts.append(q + ups[-1] * np.clip(clear + 0.03 * wd * (1 - t) - v, 0, 0.05)[:, None])
    C, U = np.stack(pts, 1), np.stack(ups, 1)
    prof = np.array([_edge.py_func(v * 0.999, point) for v in u])
    prof[-1] = max(prof[-1], 0.30 * (1 - point) + 0.02)                                       # un bout rond : la nappe s'y arrête en large
    T_ = L.unit(np.gradient(C, axis=1))
    B = L.unit(np.cross(T_, U))
    top = np.cross(B, T_)
    w = (wd[:, None] * prof[None])[..., None]
    cols = (0.0, 0.5, 1.0)
    V, Q = np.empty((n, (segs + 1) * 3, 3)), np.empty((n, (segs + 1) * 3, 3))
    for j, v in enumerate(cols):
        x = v * 2 - 1
        V[:, j::3] = C + B * w * (x / 2) + top * w * thick * (1 - abs(x) * 1.6)
        Q[:, j::3] = L.unit(L.unit(top + B * x * 0.45) * (1 - soft) + U * soft)
    tri, uv = [], []
    for k in range(segs):
        for a_, b_ in ((0, 1), (1, 2)):
            p, q, r, o = k * 3 + a_, k * 3 + b_, (k + 1) * 3 + a_, (k + 1) * 3 + b_
            wide_ = lambda i, col: 0.5 + (cols[col] - 0.5) * prof[i]                           # la découpe suit la tuile : le dessin du bord reste au bord
            uv += [(u[k], wide_(k, a_)), (u[k + 1], wide_(k + 1, a_)), (u[k + 1], wide_(k + 1, b_)), (u[k], wide_(k, a_)), (u[k + 1], wide_(k + 1, b_)), (u[k], wide_(k, b_))]
            tri += [(p, r, o), (p, o, q)]
    tri, uv = np.array(tri), np.array(uv, float)
    faces = (tri[None] + (np.arange(n) * V.shape[1])[:, None, None]).reshape(-1, 3)
    uvs = np.broadcast_to(uv, (n,) + uv.shape).copy()
    uvs[:, :, 0] += np.broadcast_to(tones, (n,))[:, None] * T.VARIANT
    X = V.reshape(-1, 3)
    a, b, c = (X[faces[:, k]] for k in range(3))
    out = (np.cross(b - a, c - a) * np.repeat(top[:, 0], len(tri), 0)).sum(1)
    uvs = uvs.reshape(-1, 3, 2)
    if np.median(out) < 0:
        faces, uvs = faces[:, ::-1], uvs[:, ::-1]
    X, Y = X, Q.reshape(-1, 3)
    if closed:                                                                                # aussi le dessous
        m = len(X)
        X, Y = np.concatenate([X, X - np.repeat(top.mean(1), V.shape[1], 0) * 0.0006]), np.concatenate([Y, -Y])
        faces, uvs = np.concatenate([faces, faces[:, ::-1] + m]), np.concatenate([uvs, uvs[:, ::-1]])
    return At.mesh(name, mat, X, faces, uvs.reshape(-1, 2), Y)


def epouser(field, gap=0.004, hold=None, reach=0.05):
    """De quoi coucher une grande plume sur un volume (penne, suivre=…) : elle en suit la surface à gap près, là où
    hold(points) vaut 1, et file droit ailleurs."""
    def ligne(foot, d, up, length, t):
        c, ups = [np.asarray(foot, float)], []
        for _ in range(6):                                                                    # le pied, d'où qu'il parte, vient sur la peau
            q = np.asarray(c[0], F)[None]
            c[0] = c[0] + np.asarray(field.normal(q, 0.010)[0], float) * np.clip(gap - float(field.value(q)[0]), -0.03, 0.03) * 0.9
        for i in range(len(t)):
            q = np.asarray(c[-1], F)[None]
            v, m = float(field.value(q)[0]), np.asarray(field.normal(q, 0.010)[0], float)
            w = (1.0 if hold is None else float(hold(q)[0])) * float(L.step(reach, reach * 0.5, np.array([v]))[0])
            u = L.unit(up * (1 - w) + m * w)
            if i:                                                                             # posée sur la peau
                c[-1] = c[-1] + m * (np.clip(gap - v, -0.03, 0.03) * w)
            ups.append(u)
            d = L.unit(d - u * (d @ u) * w)
            if i < len(t) - 1:
                c.append(c[-1] + d * length * (t[i + 1] - t[i]))
        return np.array(c), np.array(ups)
    return ligne


def penne(bag, mat, foot, way, up, length, width, tone=0, bow=0.10, side=0.0, fold=0.10, n=5, point=0.0, bare=0.06, lean=0.0, thick=0.03, suivre=None):
    """Une grande plume (aile, queue) à deux faces, à la découpe de la tuile. way : le tuyau ; up : le dessus ; bow :
    courbure vers le dessous ; side : de côté ; lean : le tuyau décalé vers un bord ; suivre : voir epouser. Rend le milieu
    de la plume (n, 3)."""
    d = L.unit(way)
    u = np.asarray(up, float)
    u = L.unit(u - d * (u @ d))
    s = np.cross(d, u)
    t = 1 - (1 - np.linspace(0, 1, n)) ** 1.55                                                 # plus de coupes vers le bout, pour qu'il soit rond
    if suivre is not None:
        c, u = suivre(foot, d, u, length, t)
        c = c - u * (bow * length * t ** 2)[:, None]
    else:
        c = np.asarray(foot, float) + d * (length * t)[:, None] - u * (bow * length * t ** 2)[:, None] + s * (side * length * t ** 2)[:, None]
    prof = np.array([_edge.py_func(v * 0.999, point) for v in t]) * np.interp(t, [0, bare, bare + 0.12, 1], [0.12, 0.18, 1, 1])
    prof[-1] = max(prof[-1], 0.26 * (1 - point) + 0.03)
    w = width / 2 * prof
    T_ = L.unit(np.gradient(c, axis=0))
    B = L.unit(np.cross(T_, u))
    N = np.cross(B, T_)
    drop, q = N * (fold * w)[:, None], N * (thick * width)
    grid = np.stack([c - B * w[:, None] - drop, c + B * (lean * w)[:, None] + q, c + B * w[:, None] - drop, c + B * (lean * w)[:, None] - q * 0.4], 1)
    V = np.stack([0.5 - prof / 2, np.full(n, 0.5), 0.5 + prof / 2, np.full(n, 0.5), 0.5 - prof / 2], 1)
    faces, uvs = [], []
    for i in range(n - 1):
        for k in range(4):
            l_ = (k + 1) % 4
            faces.append((i * 4 + k, i * 4 + l_, (i + 1) * 4 + l_, (i + 1) * 4 + k))
            uvs += [(t[i] + tone * T.VARIANT, V[i, k]), (t[i] + tone * T.VARIANT, V[i, k + 1]), (t[i + 1] + tone * T.VARIANT, V[i + 1, k + 1]), (t[i + 1] + tone * T.VARIANT, V[i + 1, k])]
    bag.add(mat, grid.reshape(-1, 3), faces, uvs)
    return c


# --- Laine bouclée -----------------------------------------------------------------------------------------------------

@njit(parallel=True, fastmath=True, cache=True)
def _curl(P, Q, near_, O, U, V, N, r, rank):
    """La boucle du dessus en chaque point : distance au centre (0 à 1), angle, numéro."""
    n = len(P)
    do, ao, io = np.ones(n, np.float32), np.zeros(n, np.float32), np.full(n, -1, np.int32)
    for q in prange(n):
        best = -9.0
        for e in range(near_.shape[1]):
            t = near_[q, e]
            if t >= len(O) or Q[q, 0] * N[t, 0] + Q[q, 1] * N[t, 1] + Q[q, 2] * N[t, 2] < 0.0:
                continue
            x, y, z = P[q, 0] - O[t, 0], P[q, 1] - O[t, 1], P[q, 2] - O[t, 2]
            a, b = (x * U[t, 0] + y * U[t, 1] + z * U[t, 2]) / r[t], (x * V[t, 0] + y * V[t, 1] + z * V[t, 2]) / r[t]
            d = math.sqrt(a * a + b * b)
            if d >= 1.0:
                continue
            level = math.sqrt(1 - d * d) + rank[t]
            if level > best:
                best = level
                do[q], ao[q], io[q] = d, math.atan2(b, a), t
    return do, ao, io


class Laine:
    """Une toison en boucles serrées : chacune un petit dôme enroulé. size(points) : rayon d'une boucle (m)."""

    def __init__(self, field, size, space=1.05, lift=0.42, seed=1, where=None, stretch=0.0, turns=1.6):
        O, N = pelage.semer(field, lambda p: size(p) * space, seed, where)
        rnd = np.random.default_rng(seed + 50)
        n = len(O)
        a = rnd.uniform(0, math.tau, n)
        u = L.unit(np.cross(N, L.unit(np.stack([np.cos(a), np.sin(a), 0.3 + 0 * a], 1))))
        v = np.cross(N, u)
        self.O, self.N, self.u, self.v = (np.ascontiguousarray(k.astype(F)) for k in (O, N, u, v))
        self.r = (size(O) * rnd.uniform(0.86, 1.22, n)).astype(F)
        self.spin, self.phase = np.where(rnd.random(n) < 0.5, -1, 1).astype(F), rnd.uniform(0, math.tau, n).astype(F)
        self.rank = rnd.uniform(0, 0.34, n).astype(F)
        self.tone, self.lift, self.turns = rnd.random(n).astype(F), lift, turns
        self.tree = cKDTree(self.O)

    def at(self, P, Q):
        P, Q = np.ascontiguousarray(np.asarray(P, F)), np.ascontiguousarray(np.asarray(Q, F))
        near_ = self.tree.query(P, k=min(10, len(self.O)), workers=-1)[1].astype(np.int32).reshape(len(P), -1)
        return _curl(P, Q, near_, self.O, self.u, self.v, self.N, self.r, self.rank)

    def swirl(self, d, a, i, arms=2):
        """Le brin enroulé : 0 au creux entre deux tours, 1 sur le dos du brin."""
        j = np.maximum(i, 0)
        return 0.5 + 0.5 * np.cos(arms * (a * self.spin[j]) + self.phase[j] - math.tau * self.turns * np.sqrt(np.clip(d, 0, 1)) * arms * 0.72)

    def dome(self, d, i):
        return np.where(i >= 0, self.lift * self.r[np.maximum(i, 0)] * np.sqrt(np.clip(1 - d * d, 0, 1)), 0).astype(F)

    def relief(self, field, amount=1.0):
        """Gonfle le volume de ces boucles."""
        before = field.copy()
        i, j, k = np.nonzero(np.abs(before.d) < 0.035)
        p = np.stack([field.ax[0][i], field.ax[1][j], field.ax[2][k]], 1).astype(F)
        n = before.normal(p, 0.006)
        d, a, e = self.at(p - n * before.value(p)[:, None], n)
        field.d[i, j, k] -= self.dome(d, e) * F(amount)
        return field


def peindre_laine(t, wool, coat, strand=0.0016, deep=0.46, tip=1.12, curl=0.34, tones=0.16, seed=0):
    """Toison peinte : coat(Poil) -> couleurs ; les brins suivent l'enroulement de chaque boucle."""
    d, a, i = wool.at(t.P, t.N)
    j, on = np.maximum(i, 0), i >= 0
    r = wool.r[j]
    s = np.sqrt(np.clip(1 - d * d, 0, 1))
    at = np.where(on[:, None], wool.O[j] * F(0.7) + t.P * F(0.3), t.P)
    c = coat(pelage.Poil(P=at, N=t.N, s=s, s1=s, s2=s, r=wool.tone[j], r1=wool.tone[j], q=wool.tone[j], h=r, here=t.P, U=t.U)).astype(F)
    sw = wool.swirl(d, a, i)
    wide = np.maximum(strand, t.R * 1.8)
    turn = a * wool.spin[j] / math.tau - wool.turns * np.sqrt(np.clip(d, 0, 1)) * 0.72         # constant le long d'un brin
    fine = L.gnoise(np.stack([np.cos(turn * math.tau) * r / wide * 0.55, np.sin(turn * math.tau) * r / wide * 0.55, j * 0.713 + d * 1.5], 1).astype(F), seed + 5)
    see = t.fine(r * 0.55)
    light = deep + (tip - deep) * L.step(0.05, 0.80, s)
    light = light * (1 + curl * (sw - 0.55) * see) * (1 + 0.30 * fine * t.fine(np.full(len(t), wide * 2, F)))
    light = light * (1 + tones * (wool.tone[j] - 0.5) * 2) * (1 - 0.30 * L.step(0.16, 0.0, d) * see)
    c = c * np.where(on, light, deep)[:, None]
    h = 0.0016 * (sw - 0.5) * np.minimum(r / 0.018, 1.4) * see + 0.0004 * fine + 0.10 * wool.dome(d, i)
    return c, h.astype(F)


def friser(b, fields, guide, coat, tris, curls, bare, smooth=(), skin=None, dense=None, thin=None, dome=0.55, turns=1.5, swirl=0.40, fine=1.0, least=(0.0075, 0.030), lumps=0.012, more=1.35):
    """Comme At.habiller, mais le poil long est en boucles serrées (curls : rayon d'une boucle, en part de la longueur ;
    least : bornes, m) et le poil ras reste du poil. bare : longueurs (m) où l'on passe de l'un à l'autre ; smooth : pièces
    sans aucune boucle ; fine : relief du poil ras ; lumps : larges bosses de la toison (m)."""
    skin, dense, thin, out = skin or {}, dense or {}, thin or {}, {}
    size = lambda q: np.clip(guide(q)[1] * curls, *least)
    wooly = lambda q: L.step(*bare, guide(q)[1])
    for k, (n, f) in enumerate(fields.items()):
        one = pelage.Couche(f, guide, seed=20 + k, long=1.05, wide=0.27, space=0.24, lift=0.10, messy=0.20)
        two = pelage.Couche(f, guide, seed=40 + k, long=0.56, wide=0.105, space=0.115, lift=0.024, messy=0.18, bend=0.6)
        plain, wool = f.copy(), None
        if n not in smooth:
            f.push(lambda q, m, k=k: -lumps * wooly(q) * L.fbm(q, 13, 2, 6 + k))                # la toison n'est pas un ballon : de larges bosses
            wool = Laine(f, size, lift=dome, seed=60 + k, where=lambda q, m: wooly(q) > 0.5, turns=turns)
            wool.relief(f)
        ob = f.object(n, 'pelage_' + n, int(tris[n] * (more if wool else 1)), weight=thin.get(n), factor=0.004)

        def paint(t, one=one, two=two, wool=wool, nude=skin.get(n)):
            c, h = pelage.peindre(t, one, two, coat, strand=0.0014, relief=fine)
            if wool is not None:
                m = wooly(t.P)
                c2, h2 = peindre_laine(t, wool, coat, strand=0.0017, curl=swirl)
                c, h = L.mix(c, c2, m), h * (1 - m) + h2 * m
            return nude(t, c, h) if nude else (c, h)
        b.put(n, ob, paint, dense.get(n, 1.0))
        out[n] = (f, plain, one)
    return out


# --- Mèches ondulées ----------------------------------------------------------------------------------------------------

def vrilles(name, mat, field, roots, guide, tones, long=1.0, wide=0.16, lift=0.10, sag=0.3, segs=5, wave=0.35, turns=1.6, seed=1, thick=0.30, soft=0.70, spread=0.28, jitter=0.16, follow=0.85, sink=0.25, clear=0.0,
            hook=0.0, blunt=0.30, closed=False):
    """Longues mèches de laine : couchées dans le sens de guide, elles ondulent (wave : part de leur largeur, turns : tours)
    et finissent en crochet (hook, rad). tones : variante de l'échantillon par mèche, ou fn(points, normales, hasard)."""
    P = np.asarray(roots, F).reshape(-1, 3)
    n = len(P)
    rnd = np.random.default_rng(seed)
    N = field.normal(P, 0.010)
    D, h = guide(P, N)
    tones = np.asarray(tones(P, N, h, rnd) if callable(tones) else tones)
    ln, wd = h * long * rnd.uniform(1 - spread, 1 + spread, n), h * wide * rnd.uniform(0.75, 1.25, n)
    a = rnd.normal(0, jitter, n)
    D = L.unit(D * np.cos(a)[:, None] + np.cross(N, D) * np.sin(a)[:, None])
    curl, end = rnd.normal(0, 0.18, n), hook * np.where(rnd.random(n) < 0.5, -1, 1) * rnd.uniform(0.6, 1.4, n)
    pts, ups, d, rise = [P - N * (wd * sink)[:, None] - D * (ln * 0.05)[:, None]], [N], D, lift * rnd.uniform(0.6, 1.5, n)
    step = ln / segs
    for k in range(segs):
        t = (k + 1) / segs
        m = field.normal(pts[-1], 0.012) if follow > 0 else ups[-1]
        m = np.where((m * ups[-1]).sum(1, keepdims=True) > 0.2, m, ups[-1])
        ups.append(L.unit(ups[-1] * (1 - follow) + m * follow).astype(F))
        flat = L.unit(d - ups[-1] * (d * ups[-1]).sum(1, keepdims=True) * follow)
        s_ = np.cross(ups[-1], flat)
        d = L.unit(flat + ups[-1] * (rise * (0.5 + t))[:, None] + s_ * (curl * t + end * max(t - 0.5, 0) * 2)[:, None] + np.array([0, -sag * t, 0]))
        q = pts[-1] + d * step[:, None]
        pts.append(q + ups[-1] * np.clip(clear + 0.10 * wd * (1 - t) - field.value(q), 0, 0.05)[:, None])
    C, U = np.stack(pts, 1), np.stack(ups, 1)
    t = np.linspace(0, 1, segs + 1)
    T_ = L.unit(np.gradient(C, axis=1))
    B = L.unit(np.cross(T_, U))
    top = np.cross(B, T_)
    beat = rnd.uniform(0, math.tau, n)[:, None] + t[None] * turns * math.tau * rnd.uniform(0.8, 1.2, n)[:, None]
    ramp = np.interp(t, [0, 0.25, 1], [0.2, 1.0, 0.8])[None]
    C = C + B * (np.sin(beat) * wave * wd[:, None] * ramp)[..., None] + top * (np.cos(beat) * wave * 0.45 * wd[:, None] * ramp)[..., None]
    roll = 0.55 * np.sin(beat + 0.9) * min(wave * 2.5, 1.0)                                    # la mèche se tord : la lumière court dessus
    B, top = B * np.cos(roll)[..., None] + top * np.sin(roll)[..., None], top * np.cos(roll)[..., None] - B * np.sin(roll)[..., None]
    prof = np.interp(t, [0, 0.22, 0.65, 1.0], [0.60, 1.0, 0.86, blunt])
    w = (wd[:, None] * prof[None])[..., None]
    cols = (0.0, 0.5, 1.0)
    base = (segs + 1) * 3 + 1
    V, Q = np.empty((n, base, 3)), np.empty((n, base, 3))
    for j, v in enumerate(cols):
        x = v * 2 - 1
        V[:, j:-1:3] = C + B * w * (x / 2) + top * w * thick * (1 - abs(x))
        Q[:, j:-1:3] = L.unit(L.unit(top * (0.6 if x else 1.0) + B * x) * (1 - soft) + U * soft)
    V[:, -1] = C[:, -1] + (C[:, -1] - C[:, -2]) * 0.22
    Q[:, -1] = L.unit(top[:, -1] * (1 - soft) + U[:, -1] * soft)
    tri, uv, S = [], [], t * 0.96
    pans = ((0, 1), (1, 2), (2, 0)) if closed else ((0, 1), (1, 2))
    for k in range(segs):
        for a_, b_ in pans:
            p, q, r, o = k * 3 + a_, k * 3 + b_, (k + 1) * 3 + a_, (k + 1) * 3 + b_
            tri += [(p, r, o), (p, o, q)]
            uv += [(S[k], cols[a_]), (S[k + 1], cols[a_]), (S[k + 1], cols[b_]), (S[k], cols[a_]), (S[k + 1], cols[b_]), (S[k], cols[b_])]
    for a_, b_ in pans[:2]:
        tri.append((segs * 3 + a_, base - 1, segs * 3 + b_))
        uv += [(S[-1], cols[a_]), (1.0, 0.5), (S[-1], cols[b_])]
    tri, uv = np.array(tri), np.array(uv, float)
    faces = (tri[None] + (np.arange(n) * base)[:, None, None]).reshape(-1, 3)
    uvs = np.broadcast_to(uv, (n,) + uv.shape).copy()
    uvs[:, :, 0] += np.broadcast_to(tones, (n,))[:, None] * T.VARIANT
    uvs = uvs.reshape(-1, 3, 2)
    X = V.reshape(-1, 3)
    a, b, c = (X[faces[:, k]] for k in range(3))
    if np.median((np.cross(b - a, c - a) * np.repeat(top[:, 0], len(tri), 0)).sum(1)) < 0:
        faces, uvs = faces[:, ::-1], uvs[:, ::-1]
    return At.mesh(name, mat, X, faces, uvs.reshape(-1, 2), Q.reshape(-1, 3))


def onduler(cut, source, space, where, **how):
    """Comme cut(source, space, where, …) d'un Coiffeur, avec des mèches ondulées (vrilles)."""
    f, plain, _ = cut.dressed[source]
    f = how.pop('field', f)
    cut.count += 1
    seed = how.pop('seed', cut.count)
    keep = where if cut.mask is None else lambda q, n: where(q, n) * cut.mask(q)
    roots, _ = pelage.semer(plain, lambda q: np.full(len(q), space / math.sqrt(cut.more)), seed, keep)
    if len(roots) == 0:
        return None

    def tones(P, N, h, rnd):
        m = len(P)
        one = np.full(m, 0.7, F)
        a, b, c = (rnd.random(m).astype(F) for _ in range(3))
        return cut.palette.pick(cut.coat(pelage.Poil(P=P, N=N, s=one, s1=one, s2=one, r=a, r1=b, q=c, h=h, here=P, U=N[:, 1])), rnd)
    ob = vrilles('vrilles_%s_%d' % (source, cut.count), how.pop('mat', cut.mat), f, roots, how.pop('guide', cut.guide), tones, seed=seed, **how)
    return cut.b.put(how.pop('piece', source), ob)


# --- Petites pièces ------------------------------------------------------------------------------------------------------

def tige(bag, mat, points, radii, sides=8, up=None, flat=1.0):
    """Un tube dont la tuile va de 0 au pied à 1 au bout."""
    L.tube(bag, mat, L.spline(points, max(len(points), 6)) if len(points) < 6 else points, radii, sides, up=up, flat=flat, unit=True)


def clochette(bag, mat, top, axis, high, wide, sides=14, lip=1.12, clapper=None, loop=None):
    """Une cloche tournée, creuse, avec son anse et son battant ; top : le haut, sous l'anse ; axis : vers le bas."""
    d = L.unit(axis)
    top = np.asarray(top, float)
    r = wide / 2
    prof = [(0.0, 0.06), (0.02, 0.42), (0.12, 0.62), (0.40, 0.74), (0.74, 0.86), (0.93, 1.0), (1.0, lip), (0.985, lip * 0.90), (0.72, 0.74), (0.20, 0.50)]
    R.tourne(bag, mat, top, d, [(h * high, q * r) for h, q in prof], sides)
    u = L.unit(np.cross(d, [0.3, 0.1, 0.95]))
    ring = [top - d * high * 0.11 + (u * math.cos(a) - d * math.sin(a)) * high * 0.17 for a in np.arange(10) / 10 * math.tau]
    K.closed_tube(bag, loop or mat, ring, high * 0.045, 5, np.cross(d, u))
    if clapper:
        L.tube(bag, clapper, [top + d * high * 0.3, top + d * high * 0.94], [high * 0.03] * 2, 5)
        K.ball(bag, clapper, top + d * high * 1.02, high * 0.11, d, 5, 8)


def ruban(bag, mat, line, ups, wide, thick=0.004, ends=None):
    """Une bande plate le long d'une ligne ; ups : son dessus en chaque point. S le long, V en travers (m)."""
    P = np.asarray(line, float)
    U = np.broadcast_to(np.asarray(ups, float), P.shape)
    T_ = L.unit(np.gradient(P, axis=0))
    B = L.unit(np.cross(U, T_))
    N = np.cross(T_, B)
    w = np.full(len(P), wide / 2) if ends is None else wide / 2 * np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(ends)), ends)
    grid = np.stack([P - B * w[:, None], P - B * w[:, None] + N * thick, P + B * w[:, None] + N * thick, P + B * w[:, None]], 1)
    bag.grid(mat, grid, L.arc_length(P), np.array([-wide / 2 - thick, -wide / 2, wide / 2, wide / 2 + thick, wide * 1.5]), closed=True, caps=True)


def bande(paint, wide):
    """La recette d'une bande dont V va d'un bord (0) à l'autre (wide) : elle reçoit V compté depuis le milieu."""
    def centred(t):
        u = T.Texels(**t.__dict__)
        u.V = t.V - F(wide / 2)
        return paint(u)
    return centred


def metal(low, high, rust=(110, 62, 34), amount=0.35, seed=3):
    return lambda t: M.iron(t, low, high, rust, amount, seed)


LAITON = ((92, 62, 24), (182, 134, 62), (70, 74, 52), 0.22)           # laiton : clair, foncé, vert-de-gris, part
FER = ((38, 34, 32), (82, 74, 67), (74, 42, 26), 0.50)               # fer rouillé
