"""Vêtements et armures. Trois façons de faire :
- couche() : une épaisseur qui pousse sur un volume (tunique, cotte, tabard, cuir), avec ses plis ;
- reprise() : une plaque sculptée à part, plus fine, moulée sur le corps (plastron, casque) ;
- coque() : une nappe paramétrée épaisse à bords roulés (lames, épaulières, capes, pans).
"""
import math
import random

import numpy as np

import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
from atelier import STEP
from poils import combed

F = np.float32


# --- Plis --------------------------------------------------------------------------

def envers(t):
    """1 sur l'envers d'une coque (doublure d'une cape), 0 sur l'endroit."""
    return L.step(1.9, 2.1, t.G)


def plis(p, way, freq=10.0, stretch=0.16, seed=0, sharp=1.5, warp=0.45):
    """Plis de tissu (0 à 1) couchés dans le sens way : crêtes rondes, creux larges."""
    d = np.broadcast_to(np.asarray(way, F), p.shape)
    d = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)
    n = L.gnoise(combed(p, d, freq, stretch, seed, warp), seed)
    return np.clip(1 - np.abs(n) * 1.7, 0, 1) ** sharp


def tombant(p, count, y0, y1, seed=0, center=(0.0, 0.0), sway=0.55, sharp=1.0):
    """Plis verticaux d'une jupe ou d'une cape : rien à y0, pleins à y1 (plus bas). -1 à 1."""
    a = np.arctan2(p[:, 0] - F(center[0]), -(p[:, 2] - F(center[1])))
    k = np.clip((y0 - p[:, 1]) / (y0 - y1), 0, 1)
    around = np.stack([np.cos(a), np.sin(a), p[:, 1] * 1.6], 1).astype(F)
    a = a + F(sway / count) * 6 * L.gnoise(around * F(1.3), seed)
    w = np.sin(a * count) * (0.72 + 0.28 * L.gnoise(around * 2.1, seed + 3)) + 0.30 * np.sin(a * count * 2.3 + 1.7 + seed)
    if sharp != 1.0:
        w = np.sign(w) * np.abs(w) ** sharp
    return w * k ** 0.7


# --- Couches -----------------------------------------------------------------------

def couche(base, where, thick, name, mat, tris, relief=None, weight=None, lo=None, hi=None, band=0.055, keep=True, hidden=None, mesh=True, cadre=False):
    """Une épaisseur posée sur base : where(points) > 1 au cœur, 0 au bord (en largeurs de bord) ;
    thick en mètres ou fonction ; relief(points, normales) s'y ajoute. cadre : ne mailler que la
    fenêtre lo..hi (tous les triangles vont à la partie visible). Rend (objet, volume)."""
    out = base.copy()

    def depth(p, n):
        s = where(p) if callable(where) else np.full(len(p), 2.0, F)
        w = thick(p) if callable(thick) else np.full(len(p), thick, F)
        if relief is not None:
            w = w + relief(p, n)
        return np.where(s > 0, w * L.step(0, 1, s), 0) - 0.012 * L.step(0.10, -0.60, s)
    out.push(depth, lo, hi, band)
    out.dessous = base      # la surface d'avant, pour suivre les bords (armures.lisiere)
    if not mesh:
        return None, out
    fine = weight
    if callable(where):   # la maille reste serrée le long du bord, sinon il devient dentelé
        def fine(p):
            w = np.ones(len(p), F) if weight is None else np.asarray(weight(p), F)
            return np.where(np.abs(where(p.astype(F))) < 2.2, np.minimum(w, 0.30), w)
    solid = out
    if cadre:
        solid = out.copy()
        for k in range(3):
            index = [slice(None)] * 3
            index[k] = (out.ax[k] < lo[k]) | (out.ax[k] > hi[k])
            solid.d[tuple(index)] = np.maximum(solid.d[tuple(index)], 0.02)
    ob = solid.object(name, mat, tris, fine, keep_largest=keep, detail=out)
    if callable(where):
        L.cull(ob, lambda p: (base.value(p) < -0.0060) | (where(p.astype(F)) < -0.75))
    if hidden is not None:
        L.cull(ob, hidden)
    return ob, out


def fond(field, over, depth=0.006):
    """À donner à L.cull : la peau cachée sous une autre couche."""
    return lambda p: over.value(p) < -depth


def union(*fields):
    """Le plus haut de plusieurs volumes, sur la grille du premier : sangles et franges s'y posent."""
    out = fields[0].copy()
    for f in fields[1:]:
        if f.d.shape == out.d.shape and all(np.array_equal(a, b) for a, b in zip(f.ax, out.ax)):
            out.d = np.minimum(out.d, f.d)
            continue
        sl = tuple(slice(int(np.searchsorted(a, b[0])), int(np.searchsorted(a, b[-1], 'right'))) for a, b in zip(out.ax, f.ax))
        X, Y, Z = np.meshgrid(*[a[s] for a, s in zip(out.ax, sl)], indexing='ij')
        out.d[sl] = np.minimum(out.d[sl], f.value(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)).reshape(X.shape))
    return out


def reprise(field, lo, hi, step, offset=0.0, fine=None):
    """Le même volume relu sur une grille plus fine, gonflé de offset : base d'une plaque."""
    axes = [L.ticks(a, b, step * STEP) for a, b in zip(lo, hi)]
    out = L.Field(*axes)
    X, Y, Z = np.meshgrid(*out.ax, indexing='ij')
    p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    out.d = (field.value(p) - F(offset)).reshape(out.d.shape)
    return out


def clip_field(f, fn, k=0.004):
    """Garde ce qui est du côté fn(X, Y, Z) < 0."""
    f.shape(fn, [a[0] for a in f.ax], [a[-1] for a in f.ax], k, 'keep')
    return f


# --- Coques --------------------------------------------------------------------------

def coque(bag, mat, G, thick=0.005, normals=None, s0=0.0, v0=0.0, tiled=False):
    """Nappe épaisse et fermée : G (n, m, 3), l'extérieur du côté des normales. S le long des rangs
    (m), V en travers (m), centré ; tiled : de 0 à 1. Le « grad » de la peinture (Texels.G) vaut
    1 + distance au bord sur l'endroit, 3 sur l'envers. Rend les normales."""
    G = np.asarray(G, float)
    n, m = G.shape[:2]
    if normals is None:
        N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
        c = G.reshape(-1, 3).mean(0) * np.array([0, 1, 0])
        if (N * (G - c)).sum() < 0:
            N = -N
    else:
        N = L.unit(np.broadcast_to(normals, G.shape))
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))]) + s0
    V = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))])
    V = V - V[-1] / 2 + v0
    if tiled:
        S, V = (S - s0) / max(S[-1] - s0, 1e-6), (V - V[0]) / max(V[-1] - V[0], 1e-6)
    P = np.concatenate([G.reshape(-1, 3), (G - N * thick).reshape(-1, 3)])
    D = np.concatenate([1 + _to_edge(G).ravel(), np.full(n * m, 3.0)])
    out = np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]) @ N[0, 0] > 0
    faces, uvs = [], []

    def quad(ids, st):
        faces.append(tuple(ids if out else ids[::-1]))
        uvs.extend(st if out else st[::-1])
    k = n * m
    for i in range(n - 1):
        for j in range(m - 1):
            st = [(S[i], V[j]), (S[i + 1], V[j]), (S[i + 1], V[j + 1]), (S[i], V[j + 1])]
            ids = [i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1]
            quad(ids, st)
            # l'envers part du même coin : même diagonale des deux côtés, sinon il traverse l'endroit dans un pli
            quad([ids[q] + k for q in (0, 3, 2, 1)], [st[q] for q in (0, 3, 2, 1)])
    e = 0.02 if tiled else thick
    for i in range(n - 1):
        for j, side in ((0, -1), (m - 1, 1)):
            ids = [i * m + j, (i + 1) * m + j, (i + 1) * m + j + k, i * m + j + k]
            st = [(S[i], V[j]), (S[i + 1], V[j]), (S[i + 1], V[j] + side * e), (S[i], V[j] + side * e)]
            quad(ids[::-1] if side < 0 else ids, st[::-1] if side < 0 else st)
    for j in range(m - 1):
        for i, side in ((0, -1), (n - 1, 1)):
            ids = [i * m + j, i * m + j + 1, i * m + j + 1 + k, i * m + j + k]
            st = [(S[i], V[j]), (S[i], V[j + 1]), (S[i] + side * e, V[j + 1]), (S[i] + side * e, V[j])]
            quad(ids if side < 0 else ids[::-1], st if side < 0 else st[::-1])
    bag.add(mat, P, faces, uvs, D)
    return N


def _to_edge(G):
    """Distance (m) de chaque point d'une nappe au bord le plus proche."""
    down = np.concatenate([np.zeros((1, G.shape[1])), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)])
    side = np.concatenate([np.zeros((G.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
    return np.minimum(np.minimum(down, down[-1:] - down), np.minimum(side, side[:, -1:] - side))


def fut(bag, mat, field, ys, n=18, lift=0.006, center=(0.0, 0.0), thick=0.004, rim=0.0038, rim_mat=None, angles=None):
    """Plaque fermée autour d'un membre (canon, grève, manchette) : ys de haut en bas ; lift :
    nombre, liste ou fonction(rang, angle). Rend la nappe."""
    a = np.arange(n) / n * math.tau if angles is None else np.asarray(angles)
    get = lift if callable(lift) else (lambda k, _a: lift if np.isscalar(lift) else lift[k])
    G = np.array([[_around(field, y(b) if callable(y) else y, b, center, get(k, b)) for b in a] for k, y in enumerate(ys)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    ring = float(np.linalg.norm(np.diff(np.concatenate([G[:, :1], G], 1), axis=1), axis=2).sum(1).mean())
    d = np.minimum(S, S[-1] - S)
    bag.grid(mat, G, S, np.linspace(0, ring, len(a) + 1), closed=True, grads=1.0 + np.repeat(d, len(a)))
    if rim:
        for row in (0, -1):
            c = G[row].mean(0)
            U = L.unit(G[row] - c)
            K.closed_tube(bag, rim_mat or mat, G[row], rim, 5, U)
    return G


def _around(field, y, a, center, lift):
    w = np.array([math.sin(a), 0, -math.cos(a)])
    p = field.around(y, a, center)
    if p is None:
        p = np.array([center[0], y, center[1]]) + w * 0.03
    return p + w * lift


def bord(G):
    """Le tour d'une nappe : points et indices, pour un ourlet ou un jonc."""
    n, m = G.shape[:2]
    loop = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
    return np.array([G[i, j] for i, j in loop]), loop


def jonc(bag, mat, G, N, r=0.004, sides=4, out=0.0, skip=()):
    """Bord roulé d'une plaque. skip : côtés sans jonc ('haut', 'bas', 'gauche', 'droite')."""
    n, m = G.shape[:2]
    runs = {'haut': [(0, j) for j in range(m)], 'bas': [(n - 1, j) for j in range(m)], 'gauche': [(i, 0) for i in range(n)], 'droite': [(i, m - 1) for i in range(n)]}
    if not skip:
        P, loop = bord(G)
        U = np.array([N[i, j] for i, j in loop])
        K.closed_tube(bag, mat, P + U * out, r, sides, U)
        return
    for side, run in runs.items():
        if side in skip:
            continue
        P = np.array([G[i, j] for i, j in run])
        U = np.array([N[i, j] for i, j in run])
        L.tube(bag, mat, P + U * out, r, sides, up=U)


def grille(field, ys, angles, lift=0.0, center=(0.0, 0.0), flare=None):
    """Points relevés autour d'un volume : rangs à hauteur ys(k, angle), colonnes aux angles
    (0 devant, + vers +x). flare(k, angle) : écart en plus."""
    rows = []
    for k, y in enumerate(ys):
        row = []
        for a in angles:
            h = y(a) if callable(y) else y
            p = field.around(h, a, center)
            w = np.array([math.sin(a), 0, -math.cos(a)])
            if p is None:
                p = np.array([center[0], h, center[1]]) + w * 0.10
            row.append(p + w * (lift + (flare(k, a) if flare else 0.0)))
        rows.append(row)
    return np.array(rows)


def lames(bag, mat, field, tops, high, angles, lift=0.008, step=0.0, thick=0.004, rim=0.0036, rim_mat=None, center=(0.0, 0.0), rows=3, bulge=0.004, sag=None, rivets=None, seed=1):
    """Lames articulées (braconnière, brassards, tassettes) : chaque lame recouvre la suivante.
    tops : hauteurs des bords du haut, du haut vers le bas ; sag(angle) : creux du bord."""
    out = []
    for k, top in enumerate(tops):
        extra = lift + step * k
        t = np.linspace(0, 1, rows)
        G = grille(field, [(lambda a, q=q: top - high * q + (sag(a) if sag else 0.0)) for q in t], angles, extra, center,
                   lambda i, a: bulge * math.sin(math.pi * t[i] * 0.9) - 0.0035 * (1 - t[i]) + 0.0035 * t[i])
        N = coque(bag, mat, G, thick)
        P = G[-1]
        L.tube(bag, rim_mat or mat, P, rim, 5, up=N[-1])
        out.append((G, N))
        if rivets:
            for j in range(1, len(angles) - 1, rivets[0]):
                p = G[0, j] * 0.72 + G[1, j] * 0.28
                K.dome(bag, rivets[1], p, N[0, j], rivets[2], 0.5, 6, 1)
    return out


def epauliere(bag, mat, center, radii, out=(1.0, 0.35, 0.0), spread_=(1.25, 1.15), rows=6, cols=11, thick=0.005, rim=0.0045, rim_mat=None, point=0.0, ridge=0.0, swell=None, tilt=0.0):
    """Calotte d'épaule : portion d'ellipsoïde autour de la direction out. point : pointe au
    centre ; swell(u, v) : relief en plus (m), u du bas (0) au haut (1), v d'arrière en avant.
    Rend (nappe, normales)."""
    c, r = np.asarray(center, float), np.asarray(radii, float)
    ax = L.unit(out)
    up = L.unit(np.array([0, 1.0, 0]) - ax * ax[1])
    side = np.cross(ax, up)
    G = np.zeros((rows, cols, 3))
    for i, u in enumerate(np.linspace(-1, 1, rows)):
        for j, v in enumerate(np.linspace(-1, 1, cols)):
            a, b = u * spread_[0], v * spread_[1]
            d = ax * math.cos(a) * math.cos(b) - up * math.sin(a) + side * math.sin(b) * math.cos(a)
            d = d + up * tilt * v
            h = 1 + point * math.exp(-(a * a + b * b) / 0.10) + ridge * math.exp(-((b / 0.16) ** 2))
            p = d * r * h
            if swell is not None:
                p = p + L.unit(d) * swell((1 - u) / 2, v)
            G[i, j] = c + p
    N = L.unit(np.stack([(G[i, j] - c) / (r * r) for i in range(rows) for j in range(cols)]).reshape(rows, cols, 3))
    coque(bag, mat, G, thick, N)
    if rim:
        jonc(bag, rim_mat or mat, G, N, rim)
    return G, N


# --- Capes et pans ------------------------------------------------------------------

def cape(bag, mat, neck, hem, a0=1.05, a1=None, wide=0.27, flare=0.13, depth=(0.150, 0.30), rows=14, cols=25, folds=7, fold=0.026, thick=0.007, jag=0.0, seed=1,
         center=(0.0, 0.02), drop=0.0, low_front=0.0, over=None, high=1.30):
    """Cape qui tombe des épaules (neck : hauteur du haut) jusqu'à hem. a0, a1 : angles couverts
    (de a0 devant à droite, en passant par le dos, jusqu'à l'autre côté). L'envers a t.G > 2.
    over, high : ce qu'elle recouvre, et sous quelle hauteur elle sort d'un col ou d'une pèlerine (voir poser).
    Rend (nappe, normales)."""
    a1 = math.tau - a0 if a1 is None else a1
    rnd = np.random.default_rng(seed)
    phase, tilt = rnd.uniform(0, 6, 4), rnd.uniform(-0.3, 0.3)
    A_ = np.linspace(a0, a1, cols)
    tears = rnd.uniform(0, 1, cols) * jag
    T_ = np.linspace(0, 1, rows)
    if over is not None:      # des rangs plus serrés là où elle épouse le dos
        q = min(0.23 / (neck - hem), 0.5)
        T_ = np.concatenate([np.linspace(0, q, 7), np.linspace(q, 1, max(round(rows * (1 - q)), 3))[1:]])
    G = np.zeros((len(T_), cols, 3))
    for i, t in enumerate(T_):
        for j, a in enumerate(A_):
            back = (1 - math.cos(a)) / 2   # 0 devant, 1 au dos
            top = neck + drop * (1 - back)
            low = hem + low_front * (1 - back) + tears[j] * (1 if j % 2 else 0.25)
            y = top + (low - top) * t
            r = 0.40 + 0.60 * min(t / 0.16, 1.0) ** 0.55                       # le col, puis les épaules
            rx = wide * r + flare * t
            rz = depth[0] * r + (depth[1] - depth[0]) * t ** 0.9
            k = min(max((t - 0.10) / 0.6, 0), 1)
            w = fold * k * (math.sin(a * folds + phase[0] + 0.8 * math.sin(t * 2.4 + phase[1])) + 0.45 * math.sin(a * folds * 2.1 + phase[2] + t * 1.3))
            x, z = math.sin(a) * (rx + w), -math.cos(a) * (rz + w)
            G[i, j] = (center[0] + x + tilt * 0.02 * t, y, center[1] + z)
    if over is not None:
        G = poser(G, over, high, center)
    N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    if (N * (G - np.array([0, 0, 0]) - G.mean((0, 1)) * np.array([0, 1, 0]))).sum() < 0:
        N = -N
    coque(bag, mat, G, thick, N)
    return G, N


def poser(G, over, high, center=(0.0, 0.02), clear=0.0050, play=0.0015, loose=0.022, soft=0.04):
    """Ajuste une nappe sur over (une cuirasse) ; sinon le dos perce l'étoffe, et l'étoffe perce la
    pèlerine. Sous high et sur 7 cm, là où finit la pèlerine, elle colle à over (à clear mètres, play de
    plus au plus). Plus bas elle s'en écarte d'au moins loose, et de moins en moins tenue. Plus haut,
    cachée sous un col, elle n'a qu'à rester dessous."""
    G = np.array(G, float)
    a, b = (w.ravel() for w in np.meshgrid(np.linspace(0, 1, 5), np.linspace(0, 1, 5), indexing='ij'))
    corners = {(0, 0): (1 - a) * (1 - b), (0, 1): (1 - a) * b, (1, 0): a * (1 - b), (1, 1): a * b}      # le poids de chaque coin d'une maille, en ses points
    n, m = G.shape[0] - 1, G.shape[1] - 1
    under = lambda y: np.clip(high - 0.07 - y, 0, None)
    for _ in range(60):
        P = sum(w[None, None, :, None] * G[i:n + i, j:m + j, None] for (i, j), w in corners.items())
        y = P[..., 1]
        need = clear + np.clip(under(y) * 0.25, 0, loose) - over.value(P.reshape(-1, 3)).reshape(y.shape)
        need = np.clip(need, 0, 0.03) * L.step(high + soft, high, y)
        push = np.zeros(G.shape[:2])
        for (i, j), w in corners.items():
            np.maximum(push[i:n + i, j:m + j], (need * np.minimum(w * 4, 1)).max(2), out=push[i:n + i, j:m + j])
        low = under(G[..., 1])
        slack = over.value(G.reshape(-1, 3)).reshape(low.shape) - clear - play - low * 0.7
        slack = np.where(push > 0, 0, np.clip(slack, 0, 0.03)) * L.step(0.12, 0.04, low)
        if need.max() < 0.0007 and slack.max() < 0.0010:
            break
        G += L.unit((G - (center[0], 0, center[1])) * (1, 0, 1)) * (push - slack)[..., None] * 0.6
    return G


def mantelet(bag, mat, field, hem, a0=0.35, a1=None, neck=1.475, rows=8, cols=27, lift=0.006, thick=0.010, roll=0.0, roll_mat=None, center=(0.0, 0.012), folds=0, fold=0.0, flare=0.0, jag=None, seed=1, smooth=2):
    """Pèlerine, col ou collet posé sur les épaules : la nappe suit le corps depuis neck (hauteur, ou
    fonction de l'angle) puis tombe droit du point le plus large jusqu'à hem (idem). a0, a1 : demi-angle
    ouvert devant, au cou et en bas. fold : creux des plis (m) ; flare : évasement en bas ; jag(u) :
    bord en dents (m) selon la part du tour ; roll : rayon du bord roulé. Rend (nappe, normales)."""
    a1 = a0 if a1 is None else a1
    of = lambda v, a: float(v(a)) if callable(v) else float(v)
    fine = np.linspace(0, math.tau, 73)
    lines = np.zeros((len(fine), 33, 3))
    for k, a in enumerate(fine):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        c = np.array([center[0], 0, center[1]])
        ys = np.linspace(of(neck, a), of(hem, a), 48)
        r = np.array([(_around(field, y, a, center, 0.0) - c) @ w for y in ys])
        r = np.maximum.accumulate(r) + lift
        P = c + w * r[:, None] + np.array([0, 1.0, 0]) * ys[:, None]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        t = np.linspace(0, s[-1], 33)
        lines[k] = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
    for _ in range(smooth):
        ring = lines[:-1]
        ring = (ring * 2 + np.roll(ring, 1, 0) + np.roll(ring, -1, 0)) / 4
        lines = np.concatenate([ring, ring[:1]])
    phase = np.random.default_rng(seed).uniform(0, 6, 3)
    G = np.zeros((rows, cols, 3))
    for i, t in enumerate(np.linspace(0, 1, rows)):
        open_ = a0 + (a1 - a0) * t
        for j, u in enumerate(np.linspace(0, 1, cols)):
            a = open_ + u * (math.tau - 2 * open_)
            down = t + (jag(u) * t if jag else 0.0)
            f = a / math.tau * 72
            k = min(int(f), 71)
            row = lines[k] * (1 - f + k) + lines[k + 1] * (f - k)
            q = np.array([np.interp(min(down, 1.0) * 32, np.arange(33), row[:, x]) for x in range(3)])
            if down > 1:
                q = q + (row[-1] - row[-4]) * (down - 1) * 32 / 3
            w = np.array([math.sin(a), 0, -math.cos(a)])
            wave = 0.5 + 0.5 * math.sin(a * folds + phase[0] + 0.7 * math.sin(a * 3 + phase[1])) if folds else 0.0
            G[i, j] = q + w * (fold * wave * min(t / 0.6, 1.0) + flare * t ** 2)
    N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    if (N * (G - np.array([center[0], 0, center[1]]) - np.array([0, 1.2, 0]))).sum() < 0:
        N = -N
    coque(bag, mat, G, thick, N)
    if roll:
        jonc(bag, roll_mat or mat, G, N, roll, 5, -thick * 0.45)
    return G, N


def volant(bag, mat, field, y0, y1, lift=0.012, flare=0.030, folds=7, fold=0.010, half=2.2, rows=6, cols=19, thick=0.006, jag=0.0, seed=1, center=(0.0, 0.0), out=math.pi / 2):
    """Pan de pèlerine cousu en haut de la manche : il suit le bras et prolonge à l'épaule ce que
    mantelet() pose sur le torse. out : direction du dehors ; half : demi-angle couvert."""
    phase = np.random.default_rng(seed).uniform(0, 6, 3)
    G = np.zeros((rows, cols, 3))
    c = np.array([center[0], 0, center[1]])
    for j, u in enumerate(np.linspace(-1, 1, cols)):
        a = out + u * half
        w = np.array([math.sin(a), 0, -math.cos(a)])
        far = 0.0
        end = y1 + jag * math.sin(5 * a + phase[0]) * math.sin(11 * a + phase[2])
        wave = 0.5 + 0.5 * math.sin(folds * a + phase[1])
        for i, t in enumerate(np.linspace(0, 1, rows)):
            y = y0 + (end - y0) * t
            far = max(far, float((np.asarray(_around(field, y, a, center, lift), float) - c) @ w))
            G[i, j] = c + (0, y, 0) + w * (far + flare * t ** 1.3 + fold * wave * t)
    N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    if (N * (G - c - np.array([0, y0 - 0.10, 0]))).sum() < 0:
        N = -N
    coque(bag, mat, G, thick, N)
    return G, N


def pan(bag, mat, field, angle, top, low, width, lift=0.010, flare=0.05, rows=9, cols=5, thick=0.006, wave=0.010, taper=1.0, jag=0.0, seed=1, center=(0.0, 0.0), point=0.0, split=None):
    """Pan d'étoffe ou de cuir qui pend, plus régulier que K.panel : suit les hanches puis tombe.
    point : bas en pointe (m). Rend (nappe, normales)."""
    rnd = random.Random(seed)
    base = field.around(top, angle, center)
    c = np.array([center[0], 0, center[1]])
    r0 = float(np.linalg.norm((base - c)[[0, 2]]))
    ph = rnd.uniform(0, 6)
    G = np.zeros((rows, cols, 3))
    prev = np.zeros(cols)
    cuts = [rnd.random() * jag for _ in range(cols)]
    for i, t in enumerate(np.linspace(0, 1, rows)):
        for j, v in enumerate(np.linspace(-1, 1, cols)):
            y = top + (low - point * (1 - abs(v)) + cuts[j] - top) * t
            half = width / 2 * (1 + (taper - 1) * t)
            a = angle + v * half / r0
            hit = field.around(y, a, center)
            r = float(np.linalg.norm((hit - c)[[0, 2]])) if hit is not None else 0.0
            want = max(r + lift, prev[j] + flare / (rows - 1), r0 + lift * 0.5 if i == 0 else 0)
            prev[j] = want
            rr = want + wave * t * math.sin(v * 3.1 + ph + t * 1.7)
            w = np.array([math.sin(a), 0, -math.cos(a)])
            G[i, j] = c + w * rr + np.array([0, y, 0])
    N = coque(bag, mat, G, thick)
    return G, N


# --- Mailles, écailles, lamelles posées une à une --------------------------------------

def ecailles(bag, mat, field, ys, count, length, width, center=(0.0, 0.0), lift=0.004, tilt=0.010, thick=0.003, a0=0.0, a1=math.tau, pointed=0.4, seed=1, skip=None, cols=3):
    """Rangs de lamelles ou d'écailles qui se recouvrent, du bas vers le haut. ys : hauteurs du
    haut des rangs ; count : nombre par tour. Tuile : S du haut au bas, V en travers."""
    rnd = random.Random(seed)
    for k, y in enumerate(ys):
        for j in range(count):
            a = a0 + (a1 - a0) * (j + 0.5 * (k % 2) + 0.25) / count
            if skip is not None and skip(y, a):
                continue
            p0, p1 = field.around(y, a, center), field.around(y - length, a, center)
            if p0 is None or p1 is None:
                continue
            w = np.array([math.sin(a), 0, -math.cos(a)])
            side = np.array([math.cos(a), 0, math.sin(a)])
            p0 = p0 + w * lift
            p1 = p1 + w * (lift + tilt)
            j_ = rnd.uniform(-0.04, 0.04)
            half = width / 2
            top = [p0 + side * half * x * 0.92 + w * thick * (1 - x * x) * 1.6 for x in np.linspace(-1, 1, cols)]
            mid = [p0 * 0.45 + p1 * 0.55 + side * half * x + w * thick * (1 - x * x) * 2.4 for x in np.linspace(-1, 1, cols)]
            low = [p1 + side * half * x * (1 - 0.55 * pointed) + np.array([0, 1, 0]) * length * (0.05 + pointed * 0.32 * x * x + j_) + w * thick * (1 - x * x) * 1.8 for x in np.linspace(-1, 1, cols)]
            P = np.array([top, mid, low])
            V = np.linspace(0, 1, cols)
            S = np.repeat(np.array([0, 0.55, 1.0])[:, None], cols, 1)
            if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ w < 0:
                P, V = P[:, ::-1], V[::-1]
            bag.nappe(mat, P, S, V)
            # la tranche du bas, pour l'épaisseur
            e = np.stack([P[2], P[2] - w * thick * 1.6], 0)
            bag.nappe(mat, e, np.stack([S[2], S[2]]) * 0.98, V)


def rivets(bag, mat, points, normals, r=0.006, sides=6, high=0.55):
    for p, n in zip(points, normals):
        K.dome(bag, mat, p, n, r, high, sides, 1)


def rang(field, line, gap, offset=0.0, start=0.5):
    """Points réguliers le long d'une ligne posée sur un volume, avec leurs normales."""
    P = np.asarray(line, float)
    s = L.arc_length(P)
    d = np.arange(start * gap, s[-1], gap)
    Q = np.stack([np.interp(d, s, P[:, k]) for k in range(3)], 1)
    Q = field.settle(Q, offset)
    return Q, field.normal(Q, 0.012).astype(float)


def fusionne(bag, other, at=(0, 0, 0), turned=None, scale=1.0):
    """Verse un sac dans un autre après l'avoir tourné (matrice) et déplacé : une lanterne modelée
    debout peut ainsi pendre d'une lance couchée."""
    M_ = np.eye(3) if turned is None else np.asarray(turned, float)
    for mat, (vs, fs, us, gs) in other.parts.items():
        mine = bag.parts.setdefault(mat, ([], [], [], []))
        base = sum(len(v) for v in mine[0])
        mine[0].extend((np.asarray(v, float) * scale @ M_.T + np.asarray(at, float)).astype(F) for v in vs)
        mine[1].extend(tuple(base + i for i in f) for f in fs)
        mine[2].extend(us)
        mine[3].extend(gs)
    other.parts = {}


def baudrier(field, high, low, n=44, lift=0.0, center_z=0.0):
    """Tour du corps en biais (bandoulière) : de l'épaule high (x, y) au flanc low (x, y)."""
    a_, b_ = np.array([high[0], high[1], center_z]), np.array([low[0], low[1], center_z])
    c, d = (a_ + b_) / 2, L.unit(a_ - b_)
    out = []
    for a in np.arange(n) / n * math.tau:
        w = d * math.cos(a) + np.array([0, 0, -1.0]) * math.sin(a)
        p = field.cast(c + w * 0.45, -w)
        out.append(c + w * 0.15 if p is None else np.asarray(p, float) + w * lift)
    return np.array(out)


def rouleau(bag, mat, bout, center, half, r, seed=1, sag=0.012, sides=12, turns=3.2):
    """Couverture roulée en travers du dos : corps et spirales aux bouts (matière bout)."""
    c = np.asarray(center, float)
    xs = np.linspace(-half, half, 9)
    P = np.array([c + (x, -sag * (x / half) ** 2, 0) for x in xs])
    L.tube(bag, mat, P, [r * (1 + 0.035 * math.sin(k * 2.1 + seed)) for k in range(9)], sides, up=(0, 0, 1))
    for s in (-1, 1):
        q = P[-1] if s > 0 else P[0]
        a = np.linspace(0.5, turns * math.tau, int(turns * 9))
        rr = r * 0.94 * a / a[-1]
        S_ = np.array([q + (s * (0.003 + 0.004 * (1 - k / len(a))), math.cos(b) * u, math.sin(b) * u) for k, (b, u) in enumerate(zip(a, rr))])
        L.tube(bag, bout, S_, r * 0.10, 4, up=(s, 0, 0))
    return P
