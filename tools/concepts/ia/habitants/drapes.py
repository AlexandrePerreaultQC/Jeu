"""Étoffes ouvertes : écharpe en bandoulière, châle croisé, tablier, tabard, cape. Toutes tombent sur
ce qui est déjà porté (Habitant.envelope) et gardent les coordonnées de tissu pour la peinture."""
import math

import numpy as np
from scipy.spatial import cKDTree

import etoffe as E
import maille
import opus_atours as K
import opus_lib as L

F = np.float32


def rays(env, C, D, far=0.46, near=0.03, n=90):
    """Distance au volume le long de rayons venus du dehors : C + D * r. Rend r (nan : rien)."""
    rr = np.linspace(far, near, n)
    q = C[..., None, :] + D[..., None, :] * rr[:, None]
    inside = np.ones(q.shape[:-1], bool)
    for k in range(3):
        inside &= (q[..., k] > env.ax[k][0] + 1e-4) & (q[..., k] < env.ax[k][-1] - 1e-4)
    v = np.where(inside, env.value(q.reshape(-1, 3).astype(F)).reshape(q.shape[:-1]), 1.0)
    hit = (v < 0).argmax(-1)
    ok = (v < 0).any(-1)
    i = np.maximum(hit, 1)
    a, b = np.take_along_axis(v, (i - 1)[..., None], -1)[..., 0], np.take_along_axis(v, i[..., None], -1)[..., 0]
    k = np.clip(a / np.maximum(a - b, 1e-6), 0, 1)
    r = rr[i - 1] + (rr[i] - rr[i - 1]) * k
    return np.where(ok, r, np.nan)


def sling(h, env, low, top, width, rest=None, slack=1.05, rows=30, cols=150, lift=0.010, fabric='laine', frames=45, seed=1, pins=((0.0, 0.25), (math.pi, 0.20)), colliders=(), shift=0.0, soften=1, **more):
    """Écharpe large en bandoulière : anneau d'étoffe de l'épaule (top) à la hanche opposée (low).
    width : largeur au départ ; rest : vraie largeur du tissu (le surplus fait des plis).
    Rangées en travers, colonnes le long du tour (0 : sur l'épaule, puis devant, hanche, dos)."""
    low, top = np.asarray(low, float), np.asarray(top, float)
    c, u = (low + top) / 2, L.unit(top - low)
    w = np.array([0, 0, -1.0])
    n = np.cross(u, w)
    a = np.arange(cols) / cols * math.tau
    D = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    off = np.linspace(-0.5, 0.5, rows) * width + shift
    C = c + off[:, None, None] * n + 0 * D[None]
    r = rays(env, C, np.broadcast_to(D, C.shape))
    bad = np.isnan(r)
    r = np.where(bad, np.nanmedian(r), r)
    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.8) ** 2)
    k /= k.sum()
    r = np.apply_along_axis(lambda x: np.convolve(np.pad(x, 4, 'wrap'), k, 'valid'), 1, r)
    P = C + D * (r + lift)[..., None]
    ring = np.linalg.norm(np.diff(np.concatenate([P, P[:, :1]], 1), axis=1), axis=2).sum(1).mean() * slack
    rest = rest or width
    R = np.stack([np.sin(a)[None] * ring / math.tau + 0 * off[:, None], -(np.linspace(0, 1, rows) * rest)[:, None] + 0 * a[None], -np.cos(a)[None] * ring / math.tau + 0 * off[:, None]], -1)
    W = np.zeros((rows, cols))
    mid = np.abs(np.linspace(-1, 1, rows)) < 0.35
    for at, half in pins:
        near_ = np.abs((a - at + math.pi) % math.tau - math.pi) < half * 0.35
        W[np.ix_(mid, near_)] = 1.0
    Q = E.simulate(P, R, W, None, [*colliders], True, frames, fabric, seed=seed, **more)
    S, V, wide = E.lengths(R)
    cloth = E.Etoffe(E.relax(Q, soften), S, V, wide, True, False)
    # l'endroit est dehors
    out = (cloth.N * (cloth.P - c)).sum(2).mean()
    if out < 0:
        cloth = E.Etoffe(cloth.P, S, V, wide, True, True)
    cloth.angles = a
    return cloth


def trimmed(cloth, keep):
    """La même étoffe raccourcie : keep (m,) part gardée de chaque colonne, depuis le haut."""
    n, m = cloth.P.shape[:2]
    out = E.Etoffe.__new__(E.Etoffe)
    P, S = cloth.P.copy(), cloth.S.copy()
    t = np.linspace(0, 1, n)
    for k in range(m):
        q = t * float(keep[k])
        for c in range(3):
            P[:, k, c] = np.interp(q, t, cloth.P[:, k, c])
        S[:, k] = np.interp(q, t, cloth.S[:, k])
    out.__init__(P, S, cloth.V, cloth.wide, cloth.closed, cloth.flip)
    for name in ('ys', 'row', 'axis', 'angles'):
        if hasattr(cloth, name):
            setattr(out, name, getattr(cloth, name))
    return out


def fringe(h, piece, mat, cloth, length=0.045, gap=2, r=0.0016, edge='low', cols=None, seed=1, name='franges', clump=1.0):
    """Franges tordues au bord d'un châle."""
    rnd = np.random.default_rng(seed)
    n, m = cloth.P.shape[:2]
    i = n - 1 if edge == 'low' else 0
    j = n - 4 if edge == 'low' else 3
    bag = L.Kitbag()
    c0, c1 = cols or (0, m - 1)
    for k in range(c0, c1 + 1, gap):
        p = cloth.P[i, k]
        way = L.unit(cloth.P[i, k] - cloth.P[j, k]) * 0.35 + np.array([0, -0.85, 0]) + cloth.N[i, k] * rnd.normal(0.10, 0.10) + cloth.Tv[i, k] / (np.linalg.norm(cloth.Tv[i, k]) + 1e-9) * rnd.normal(0, 0.12)
        way = L.unit(way)
        ln = length * rnd.uniform(0.75, 1.15)
        K.rope(bag, mat, [p - way * 0.004, p + way * ln * 0.5 + cloth.N[i, k] * 0.002, p + way * ln], [r, r * 1.05 * clump, r * 0.7], 4, 3)
    return h.add(piece, bag, name, 80)


def shawl(h, env, top=1.500, low=1.02, neck=0.40, cross=0.62, fabric='laine', m=132, step=0.0095, side=0.42, back=1.0, front=0.92, over=0.012, seed=1, frames=42, ease=0.14, pinned=1.09, **more):
    """Châle croisé sur la poitrine. neck : demi-ouverture au cou (rad) ; cross : dépassement des pans
    au bas (rad) ; side, back, front : longueur gardée sur les bras, dans le dos, devant (part)."""
    def span(y):
        k = np.clip((top - y) / (top - pinned), 0, 1.25)
        e = -neck + (neck + cross) * k
        return -e, math.tau + e
    lift = lambda u: 0.009 + over * L.step(0.70, 0.84, u)
    pins = lambda y, a: ((np.abs(y - pinned) < 0.008) & ((a < 0.35) | (a > math.tau - 0.35))).astype(float)
    cloth = h.wear(top, low, None, over=env, flare=0.02, m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, span=span, pins=pins, seed=seed, ease=ease, **more)
    u = np.linspace(0, 1, m)
    P = cloth.P + cloth.N * (over * L.step(0.70, 0.84, u) - 0.003 * L.step(0.28, 0.16, u))[None, :, None]     # le pan du dessus, celui du dessous
    a = E.angles(cloth.ys, m, span)[len(cloth.ys) // 2]
    out = E.Etoffe(P, cloth.S, cloth.V, cloth.wide, False, cloth.flip)
    out.ys, out.row, out.angles = cloth.ys, cloth.row, a
    c = np.cos(a)
    keep = side + (np.where(c > 0, front, back) - side) * np.abs(c) ** 1.15
    out = trimmed(out, np.clip(keep, 0.1, 1.0))
    h.worn[-1] = out
    return out


def sheet(h, cloth, mat, piece, tris, name, hem=0.010, thick=0.0035, edges='low,high,sides', hem_mat=None, inside=0.012, lining=None, halves=False, deep=None):
    """Range une nappe ouverte, vue des deux côtés, avec ses ourlets. halves : en deux moitiés
    (les pans d'un châle croisé se recouvrent). deep : l'envers s'arrête à cette hauteur au-dessus du
    bord du bas, quand la nappe est posée sur un autre vêtement."""
    if lining is None:
        h.inside(mat, 0.80, 0.35)
    if halves:
        m = cloth.P.shape[1]
        obs = []
        for k, (a, b) in enumerate(((0, m // 2), (m // 2, m - 1))):
            half = cloth.part(a, b)
            obs += half.object('%s_%d' % (name, k), mat, tris // 2, back=thick, lining=lining or mat + '_envers')
            for e in ('low', 'high'):
                obs += half.hem('%s_%d_%s' % (name, k, e), hem_mat or mat, e, hem, inside)
            obs += half.turned().hem('%s_%d_cote' % (name, k), hem_mat or mat, 'high' if k == 0 else 'low', hem, inside)
        h.pieces[piece] += obs
        return obs
    obs = cloth.object(name, mat, tris, back=thick, lining=lining or mat + '_envers')
    if deep:
        rim = cKDTree(cloth.P[-1])
        maille.clip(obs[1], lambda v: deep - rim.query(v.astype(float))[0])
    if hem:
        for e in ('low', 'high'):
            if e in edges:
                obs += cloth.hem(name + '_' + e, hem_mat or mat, e, hem, inside)
        if 'sides' in edges:
            t = cloth.turned()
            for e in ('low', 'high'):
                obs += t.hem(name + '_cote_' + e, hem_mat or mat, e, hem, inside)
    h.pieces[piece] += obs
    return obs


def apron(h, env, top=0.965, low=0.42, half=0.80, fabric='lin', m=64, flare=0.075, seed=3, step=0.0095, frames=40, **more):
    """Tablier noué à la taille, posé sur la jupe."""
    return h.wear(top, low, None, over=env, flare=flare, m=m, step=step, frames=frames, lift=0.006, arms=None, fabric=fabric, span=(-half, half), seed=seed, ease=0.10, **more)


def cape(h, env, top=1.505, low=0.30, half=1.25, fabric='laine', m=96, flare=0.16, step=0.0125, frames=44, lift=0.010, seed=6, ease=0.16, **more):
    """Cape ouverte, posée sur les épaules et tombant dans le dos : elle laisse les bras libres.
    half : demi-ouverture devant, au cou (rad) ; elle s'écarte jusque derrière les bras plus bas."""
    def span(y):
        k = float(np.clip((top - y) / 0.17, 0, 1))
        a = half + (1.95 - half) * k ** 0.8 if half < 1.95 else half
        return a, math.tau - a
    return h.wear(top, low, None, over=env, flare=lambda y: flare * np.clip((1.30 - y) / (1.30 - low), 0, 1), m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, span=span, seed=seed, ease=ease, **more)


def mantle(h, env, top=1.510, low=1.215, fabric='laine', side=0.50, front=0.95, back=1.0, flare=0.045, m=132, step=0.009, frames=34, lift=0.010, seed=6, ease=0.08, neck=None, **more):
    """Collet court et fermé qui couvre les épaules (chaperon, pèlerine). side : part gardée sur les
    épaules, pour que les bras bougent dessous."""
    cloth = h.wear(top, low, None, over=env, flare=lambda y: flare * np.clip((1.42 - y) / (1.42 - low), 0, 1), m=m, step=step, frames=frames, lift=lift, arms=None, fabric=fabric, seed=seed, ease=ease, neck=neck, **more)
    a = np.arange(m) / m * math.tau
    c = np.cos(a)
    keep = side + (np.where(c > 0, front, back) - side) * np.abs(c) ** 1.3
    out = trimmed(cloth, keep)
    h.worn[-1] = out
    return out


def dags(cloth, count, depth=0.18, shape='pointe', start=0.0):
    """Bord découpé en dents. depth : part de la hauteur ; shape : pointe, feston ou creneau. Rend
    (étoffe, colonnes des pointes)."""
    n, m = cloth.P.shape[:2]
    t = (np.arange(m) / m * count + start) % 1
    u = np.abs(t - 0.5) * 2
    cut = {'pointe': u, 'feston': 1 - np.sqrt(np.clip(1 - u ** 2, 0, 1)), 'creneau': L.step(0.55, 0.70, u)}[shape]
    out = trimmed(cloth, 1 - depth * cut)
    tips = [int(round((k + 0.5 - start) / count * m)) % m for k in range(count)]
    return out, tips
