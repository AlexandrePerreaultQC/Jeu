"""Bardes : l'armure des destriers (PNJ 38). Chanfron sur la tête, crinet sur l'encolure, plaques du
poitrail et de la croupe, jambières, arçons, housses de drap et rangées de lamelles.

Chaque pièce est une grille de rayons lancés vers le corps : les bords sont nets, les lames se
recouvrent et rien ne s'enfonce dans la peau. Les repères (Corps, Cou, devant, coquille, visage)
donnent les rayons ; feuille() en fait une plaque ou un tissu."""
import math

import numpy as np
from scipy.spatial import cKDTree

import atelier as At
from atelier import F, L
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R


def ref(q, P):
    """Points de la bête -> cotes du cheval de référence (voir monture.Cotes)."""
    return P[..., 0] / q.X, (P[..., 1] - q.lo) / q.Y + .80, P[..., 2] / q.Z


# --- Le volume où l'armure se pose -------------------------------------------------------------------------

BALANT = {'avant': (-.64, -.32, 0, .30, .55, .81), 'arriere': (-1.02, -.70, -.35, 0, .30, .62)}      # pas, course et attaque, mesurés dans le jeu (rad, depuis le repos)


def balayer(b, trunk, dressed, balant=BALANT, k=.030):
    """Le tronc, plus tout ce que balaient les épaules et les cuisses en courant : ce qu'on pose dessus
    n'est jamais traversé par une jambe."""
    out = trunk.copy()
    X, Y, Z = np.meshgrid(*out.ax, indexing='ij')
    P = np.stack([np.abs(X).ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
    d = np.full(len(P), 1.0, F)
    for n, angles in balant.items():
        f, hip = dressed[n][0], b.joint(n).astype(F)
        lo, hi = (np.array([a[i] for a in f.ax], F) for i in (0, -1))
        for a in angles:
            S = (P - hip) @ L.turn(a).astype(F) + hip
            ok = np.all((S > lo + F(.006)) & (S < hi - F(.006)), 1)
            d[ok] = np.minimum(d[ok], f.value(S[ok]))
    d = d.reshape(out.d.shape)
    h = np.maximum(F(k) - np.abs(out.d - d), 0) / F(k)
    out.d = (np.minimum(out.d, d) - h * h * F(k * .25)).astype(F)
    return out


def gonfler(field, how):
    """Copie du volume, gonflée de how(points) mètres : ce qu'on pose ensuite passe sur l'armure."""
    out = field.copy()
    X, Y, Z = np.meshgrid(*out.ax, indexing='ij')
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
    near = np.abs(out.d.ravel()) < .09
    h = np.zeros(len(P), F)
    h[near] = how(P[near])
    out.d = (out.d - h.reshape(out.d.shape)).astype(F)
    return out


def par_dessus(field, sheets, more=.006, reach=.075):
    """Le volume, épaissi là où des tissus (Feuilles) le couvrent : les plaques passent par-dessus."""
    P = []
    for f in sheets:
        n, m = f.P.shape[:2]
        for i in np.linspace(0, n - 1, n * 2 - 1):
            for j in np.linspace(0, m - 1, m * 2 - 1):
                P.append(f.at(i, j)[0])
    P = np.array(P)
    high = np.maximum(field.value(P.astype(F)).astype(float), 0)
    P, high = P[high < .09], high[high < .09]
    tree = cKDTree(P)

    def how(Q):
        d, i = tree.query(Q, k=6, distance_upper_bound=reach)
        w = np.where(np.isfinite(d), 1 / (d + .004) ** 2, 0)
        h = (w * np.append(high, 0)[np.minimum(i, len(high))]).sum(1) / np.maximum(w.sum(1), 1e-9)
        return ((h + more) * L.step(reach, reach * .5, np.minimum(d[:, 0], reach))).astype(F)
    return gonfler(field, how)


# --- Rayons ------------------------------------------------------------------------------------------------------

class Corps:
    """Repère du corps, pour les plaques et les draps : s descend de l'échine le long du flanc (m), u court
    du milieu du poitrail (-bout) au dessous de la queue (+bout)."""

    def __init__(self, q, yc=1.15, r=.30, half=.50, turn=.34, zc=-.03):
        self.q, self.yc, self.r, self.half, self.turn, self.zc = q, float(q(0, yc, 0)[1]), r * q.Y, half * q.Z, turn, zc * q.Z
        self.quart = self.r * math.pi / 2
        self.bout = self.half + turn * math.pi / 2

    def bas(self, y):
        """s d'un point du flanc à la hauteur y (cheval de référence)."""
        return self.quart + self.yc - (self.q.lo + (np.asarray(y, float) - .80) * self.q.Y)

    def __call__(self, s, u, side=-1, out=.95):
        """Rayons vers la peau : départs et directions."""
        s, u = np.broadcast_arrays(np.asarray(s, float), np.asarray(u, float))
        g = np.maximum(np.abs(u) - self.half, 0) / self.turn
        h = np.stack([side * np.cos(g), g * 0, np.sign(u) * np.sin(g)], -1)
        a = np.minimum(s / self.r, math.pi / 2)[..., None]
        d = h * np.sin(a) + np.array([0, 1.0, 0]) * np.cos(a)
        A = np.stack([u * 0, self.yc - np.maximum(s - self.quart, 0), np.clip(u, -self.half, self.half) + self.zc], -1)
        return A + d * out, -d


class Cou:
    """Repère de l'encolure : s, rang le long de sa ligne (0 au tronc, 1 à la nuque), et l'angle autour,
    de 0 sur la crinière à pi sous la gorge (+ à droite)."""

    def __init__(self, b):
        P, W, U, D = b.encolure
        self.C = L.spline(P, 40)
        self.S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.C, axis=0), axis=1))])
        self.long = float(self.S[-1])
        ax = L.unit(np.gradient(self.C, axis=0))
        up = np.array(C.UP_NECK, float)
        self.up = L.unit(up - ax * (ax @ up)[:, None])

    def __call__(self, s, a, out=.30):
        s, a = np.broadcast_arrays(np.asarray(s, float), np.asarray(a, float))
        pick = lambda r: np.stack([np.interp(s, self.S / self.long, r[:, k]) for k in range(3)], -1)
        d = L.unit(np.stack([np.sin(a), a * 0, a * 0], -1) + pick(self.up) * np.cos(a)[..., None])
        return pick(self.C) + d * out, -d


    def place(self, P):
        """(s, angle sans signe) de points quelconques."""
        _, at = L.seg_dist(np.asarray(P, F), self.C.astype(F))
        s = at / self.long
        pick = lambda r: np.stack([np.interp(s, self.S / self.long, r[:, k]) for k in range(3)], -1)
        v = P - pick(self.C)
        return s, np.arctan2(np.abs(v[:, 0]), (v * pick(self.up)).sum(1))


def devant(q, y, a, zc=-.42, out=1.0):
    """Rayons autour de la poitrine : hauteur y (référence), angle a (0 devant, + à droite)."""
    y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
    d = np.stack([np.sin(a), a * 0, -np.cos(a)], -1)
    o = np.stack([a * 0, q.lo + (y - .80) * q.Y, a * 0 + zc * q.Z], -1)
    return o + d * out, -d


def coquille(q, psi, phi, centre=(0, 1.10, .52), out=.95):
    """Rayons en éventail autour des hanches : psi, de l'avant (-) à l'arrière (+) depuis le haut ; phi,
    d'une hanche à l'autre. Les lames convergent vers les deux hanches, comme une queue d'écrevisse."""
    psi, phi = np.broadcast_arrays(np.asarray(psi, float), np.asarray(phi, float))
    d = np.stack([np.sin(phi), np.cos(phi) * np.cos(psi), np.cos(phi) * np.sin(psi)], -1)
    return q(*centre) + d * out, -d


def visage(hd, z, a, y0=-.010, out=.24):
    """Rayons autour de la tête : z de la nuque au nez, a l'angle (0 sur le chanfrein)."""
    z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
    A = np.stack([out * np.sin(a), y0 + out * np.cos(a), z], -1)
    O, Q = (hd.pts(G.reshape(-1, 3)).reshape(A.shape) for G in (A, np.stack([a * 0, a * 0 + y0, z], -1)))
    return O, L.unit(Q - O)


def viser(field, O, D, reach=1.4, step=.004):
    """Distance, le long de chaque rayon (grille n x m), jusqu'à la surface. Un rayon perdu prend la
    distance de ses voisins."""
    shape, o, d = O.shape[:-1], O.reshape(-1, 3), D.reshape(-1, 3)
    t = np.arange(0, reach, step)
    lo, hi = (np.array([a[i] for a in field.ax]) for i in (0, -1))
    far = np.empty(len(o))
    for k in range(0, len(o), 256):
        P = o[k:k + 256, None] + d[k:k + 256, None] * t[:, None]
        ok = np.all((P > lo + .004) & (P < hi - .004), -1)
        v = np.full(ok.shape, 1.0)
        v[ok] = field.value(P[ok])
        hit, r = v < 0, np.arange(len(P))
        i = hit.argmax(1)
        a, b = v[r, np.maximum(i - 1, 0)], v[r, i]
        far[k:k + 256] = np.where(hit.any(1), t[np.maximum(i - 1, 0)] + np.clip(a / (a - b + 1e-9), 0, 1) * step, np.nan)
    far = far.reshape(shape)
    for _ in range(max(shape)):
        lost = np.isnan(far)
        if not lost.any():
            break
        g = np.pad(far, 1, mode='edge')
        near = np.stack([g[:-2, 1:-1], g[2:, 1:-1], g[1:-1, :-2], g[1:-1, 2:]])
        count = (~np.isnan(near)).sum(0)
        far = np.where(lost & (count > 0), np.nansum(near, 0) / np.maximum(count, 1), far)
    return far


# --- Plaques et tissus --------------------------------------------------------------------------------------------

class Feuille:
    """Une plaque posée : points du dessus P et normales N (n, m, 3), abscisses s et v (m)."""

    def __init__(self, P, N, s, v):
        self.P, self.N, self.s, self.v = P, N, s, v

    def at(self, i, j):
        """Point et normale aux rangs i, j (nombres à virgule)."""
        n, m = self.P.shape[:2]
        i0, j0 = min(int(i), n - 2), min(int(j), m - 2)
        a, b = i - i0, j - j0
        mixed = lambda G: (G[i0, j0] * (1 - a) + G[i0 + 1, j0] * a) * (1 - b) + (G[i0, j0 + 1] * (1 - a) + G[i0 + 1, j0 + 1] * a) * b
        return mixed(self.P), L.unit(mixed(self.N))

    def contour(self):
        """Le tour de la plaque, fermé."""
        P = self.P
        return np.concatenate([P[0], P[1:, -1], P[-1, -2::-1], P[-2::-1, 0]]).astype(F)

    def bord(self, cols, down=.0):
        """Points et normales aux colonnes données (rangs), à down mètres du bord libre."""
        out = []
        for j in cols:
            k = min(int(round(j)), self.s.shape[1] - 1)
            out.append(self.at(float(np.interp(down, self.s[:, k], np.arange(len(self.s)))), j))
        return out


def au_bord(t, plate=None):
    """Distance de la peinture au bord d'une plaque (m). plate : sa Feuille, quand une échancrure est trop
    serrée pour la grille (le filet y ferait des franges)."""
    return L.seg_dist(t.P, plate.contour())[0] if plate else np.minimum(np.maximum(t.S, 0), t.G)


def feuille(bag, mat, field, rays, lift=.006, thick=.004, flare=0.0, tuck=0.0, relief=None, soft=3, reach=1.4, close=(True, False, True, True), swap=False, coords=None, hang=0, away=0.0,
            lining=None, grads=None):
    """Plaque ou tissu posé sur un volume. rays : grille de rayons (n lignes, m colonnes) ; la première
    ligne est le bord libre, écarté de flare (m) ; la dernière glisse de tuck sous la voisine.
    relief(P, s, v) : bosses (m). close : bords fermés jusqu'à la peau (libre, caché, début, fin).
    hang : nombre de lignes qui pendent dans le vide sous le corps, écartées de away (m) au plus bas ;
    lining : matière de l'envers de ces lignes.
    Peinture : S = mètres depuis le bord libre, V = mètres depuis le milieu (ou coords = (S, V)), G =
    mètres jusqu'au plus proche des autres bords fermés ; swap échange S et V (bandes répétées). Rend la
    Feuille."""
    O, D = np.asarray(rays[0], float), L.unit(np.asarray(rays[1], float))
    far = viser(field, O, D, reach)
    for _ in range(soft):                                                                          # la plaque ne suit pas chaque poil
        g = np.pad(far, 1, mode='edge')
        far = np.minimum((g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) * .15 + far * .4, far)
    if hang:                                                                                       # le tissu tombe droit depuis la dernière ligne posée
        fall = np.linspace(1, 0, hang + 1)[:-1, None]
        far[:hang] = far[hang] - away * fall
    P = O + D * far[..., None]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = L.unit(np.where(((N * D).sum(-1) > 0)[..., None], -N, N))
    s = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)])
    v = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
    half = v[:, -1:] / 2
    v = v - half
    t = s / np.maximum(s[-1:], 1e-6)
    up = lift + thick + flare * (1 - t) ** 1.6 - tuck * t ** 2.5
    if relief is not None:
        up = up + relief(P, s, v)
    top = P + N * up[..., None]
    S0, V0 = (s, v) if coords is None else (np.broadcast_to(np.asarray(c, float), s.shape) for c in coords)
    if grads is None:                                                                              # vraie distance aux bords : le filet reste droit même si le bord zigzague
        edges = [e for e, on in ((P[-1], close[1]), (P[:, 0], close[2]), (P[:, -1], close[3])) if on]
        E0 = np.min([L.seg_dist(P.reshape(-1, 3).astype(F), e)[0] for e in edges], 0).reshape(s.shape) if edges else s * 0 + 1
    else:
        E0 = np.broadcast_to(np.asarray(grads, float), s.shape)
    down = np.where(np.arange(len(s))[:, None] < hang, thick * 1.2, up + .002)                     # l'ourlet d'un tissu qui pend ne descend pas jusqu'à la peau
    grid = [top, N, down[..., None], S0[..., None], V0[..., None], E0[..., None]]
    for axis, first, on in ((0, True, close[0]), (0, False, close[1]), (1, True, close[2]), (1, False, close[3])):
        if on:                                                                                     # une ligne de plus, qui descend à la peau
            G, NN, U, S, V, E = (np.take(A, [0 if first else -1], axis) for A in grid)
            more = [G - NN * U, NN, U * 0, S - (.004 if axis == 0 and coords is None else 0), V, E]
            grid = [np.concatenate([a, A] if first else [A, a], axis) for a, A in zip(more, grid)]
    G, _, _, S, V, E = grid
    S, V, E = S[..., 0], V[..., 0], E[..., 0]
    a, c = (V, S) if swap else (S, V)
    flip = (np.cross(np.diff(top, axis=1)[1:], np.diff(top, axis=0)[:, 1:]) * N[1:, 1:]).sum() < 0    # l'endroit regarde dehors

    def mailler(where, G, a, c, E, flip):
        n, m = G.shape[:2]
        faces, uvs = [], []
        for i in range(n - 1):
            for j in range(m - 1):
                k = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                k = k[::-1] if flip else k
                faces.append(tuple(x * m + y for x, y in k))
                uvs += [(a[x, y], c[x, y]) for x, y in k]
        bag.add(where, G.reshape(-1, 3), faces, uvs, np.maximum(E, 0).reshape(-1))
    mailler(mat, G, a, c, E, flip)
    if lining:
        k = hang + 1
        a, c = (V0, S0) if swap else (S0, V0)
        mailler(lining, (top - N * (thick * 1.2 + .001))[:k], a[:k], c[:k], E0[:k], not flip)
    return Feuille(top, N, s, v)


# --- Pièces d'armure --------------------------------------------------------------------------------------------------

def _entre(rows, lo, hi):
    return lo + (hi - lo) * np.linspace(0, 1, rows)[:, None]


def crinet(bag, mat, field, cou, edges, low, slit=None, rows=4, cols=13, over=.013, gap=0.0, hook=0.0, **how):
    """Lames d'encolure, du tronc à la nuque. edges : rangs des coupes ; low(s) : angle du bas ; slit :
    demi-angle laissé aux crins (deux demi-lames) ; over : recouvrement, ou gap : jour entre les lames (m) ;
    hook : pointe au bas du bord libre (rad). Rend [(rang de la lame, côté, Feuille)...]."""
    out = []
    for k in range(len(edges) - 1):
        s = _entre(rows, edges[k] + gap / 2 / cou.long, edges[k + 1] + (over if not gap else -gap / 2) / cou.long)
        reach = low(s) + hook * np.linspace(1, 0, rows)[:, None] ** 1.5
        t = np.linspace(0, 1, cols)
        for side in ((1, -1) if slit is not None else (0,)):
            a = side * (slit + (reach - slit) * t) if side else reach * (t * 2 - 1)
            out.append((k, side, feuille(bag, mat, field, cou(s, a), reach=.34, close=(True, gap > 0 or k == len(edges) - 2, True, True), **how)))
    return out


def poitrail(bag, mat, field, q, low, high, edges, end=1.60, rows=4, cols=21, over=.012, gap=0.0, hook=0.0, **how):
    """Lames du poitrail, de bas en haut. low, high : hauteurs (y de référence) selon l'angle, listes de
    (angle, y) ; edges : coupes, de 0 (bas) à 1 (haut). Rend les Feuilles."""
    low, high = np.array(low, float), np.array(high, float)
    out = []
    for k in range(len(edges) - 1):
        t = np.linspace(0, 1, rows)[:, None]
        a = (end + hook * (1 - t) ** 1.5) * np.linspace(-1, 1, cols)
        lo, hi = np.interp(np.abs(a), low[:, 0], low[:, 1]), np.interp(np.abs(a), high[:, 0], high[:, 1])
        tall = (hi - lo) * q.Y
        e0, e1 = edges[k] + gap / 2 / tall, edges[k + 1] + ((over if k < len(edges) - 2 else 0) if not gap else -gap / 2) / tall
        out.append(feuille(bag, mat, field, devant(q, lo + (hi - lo) * (e0 + (e1 - e0) * t), a), close=(True, k == len(edges) - 2 or gap > 0, True, True), **how))
    return out


def croupe(bag, mat, field, q, edges, halves=(), end=1.36, slit=.27, rows=4, cols=17, over=.050, gap=0.0, cusp=0.0, **how):
    """Lames de la croupe, en éventail d'une hanche à l'autre. edges : angles des coupes, de l'avant à la
    queue ; halves : angles des demi-lames qui descendent de chaque côté de la queue ; over, gap : en
    radians ; cusp : pointe du bord libre sur l'échine (rad). Rend [(rang, côté, Feuille)...]."""
    out = []
    t = np.linspace(0, 1, rows)[:, None]
    for k in range(len(edges) - 1):
        phi = end * np.linspace(-1, 1, cols)
        free = edges[k + 1] - gap / 2 + cusp * np.exp(-(phi / .16) ** 2)
        out.append((k, 0, feuille(bag, mat, field, coquille(q, free + (edges[k] + (gap / 2 if gap else -over) - free) * t, phi), close=(True, gap > 0, True, True), **how)))
    for k in range(len(halves) - 1):
        for side in (1, -1):
            phi = side * (slit + (end - slit) * np.linspace(0, 1, cols // 2 + 2))
            free = halves[k + 1] - gap / 2
            out.append((len(edges) - 1 + k, side, feuille(bag, mat, field, coquille(q, free + (halves[k] + (gap / 2 if gap else -over) - free) * t, phi), close=(True, gap > 0, True, True), **how)))
    return out


FRONT = [  # chanfron : avancée depuis la nuque (m), demi-angle (degrés). Le creux laisse voir l'œil.
    (.512, 6), (.500, 24), (.478, 38), (.440, 50), (.390, 60), (.340, 67), (.300, 69), (.275, 64), (.255, 53), (.238, 42), (.222, 33), (.206, 29), (.190, 32), (.175, 41), (.160, 53),
    (.140, 62), (.112, 63), (.085, 57), (.060, 43), (.038, 24), (.016, 15), (-.010, 14), (-.036, 16)]


def chanfron(b, bag, mat, hd, field, cols=13, shape=FRONT, **how):
    """Plaque de tête, du nez à la nuque, échancrée autour des yeux. Rend la Feuille."""
    z, a = np.array(shape, float).T
    x = np.linspace(-1, 1, cols)
    return feuille(bag, mat, field, visage(hd, z[:, None], np.radians(a)[:, None] * x), close=(True, True, True, True), reach=.24, **{**dict(lift=.0035, thick=.0045, soft=2), **how})


def sur_chanfron(hd, high=.011, shape=FRONT):
    """Pour gonfler() : l'épaisseur du chanfron sur la tête, où passent la bride et les bijoux."""
    z, a = np.array(shape[::-1], float).T

    def how(P):
        A = hd.inv(P)
        turn = np.arctan2(np.abs(A[:, 0]), A[:, 1] + F(.010))
        return (F(high * hd.s) * L.step(.16, .02, turn - np.radians(np.interp(A[:, 2], z, a)).astype(F)) * L.step(-.055, -.036, A[:, 2]) * L.step(.530, .508, A[:, 2])).astype(F)
    return how


def oeillere(bag, mat, hd, field, r=(.0520, .0465, .0405, .0330, .0315), high=(.0015, .0100, .0140, .0120, .002), start=-62, end=236, n=17):
    """Bourrelet de métal autour des yeux, ouvert vers le bas. S : en travers (m), V : le long (m)."""
    a = np.radians(np.linspace(start, end, n))
    for k in (1, -1):
        E, g = hd.at(hd.oeil[0] * k, *hd.oeil[1:]), hd.way(hd.regard[0] * k, *hd.regard[1:])
        e1 = hd.way(0, 0, 1)
        e1 = L.unit(e1 - g * (e1 @ g))
        e2 = np.cross(g, e1)
        e2 = e2 if e2 @ hd.way(0, 1, 0) > 0 else -e2
        ring = e1 * np.cos(a)[:, None] * 1.10 + e2 * np.sin(a)[:, None] * .92
        rows = np.stack([E + ring * r_ * hd.s for r_ in r], 0)
        far = viser(field, rows + g * .10, np.broadcast_to(-g, rows.shape), .16)
        P = rows + g * (.10 - far + np.array(high)[:, None] * hd.s)[..., None]
        S = np.array([0, *np.cumsum(np.hypot(np.diff(r), np.diff(high)))])
        V = a * r[1]
        bag.grid(mat, P if k > 0 else P[:, ::-1], S, V if k > 0 else V[::-1], grads=np.full(P.shape[0] * n, .05))


def jambiere(b, dressed, piece, mat, recipe, y0, y1, half=1.30, rows=8, cols=9, boss=0.0, **how):
    """Plaque du devant d'une jambe, de y0 à y1 (m) ; half : demi-tour couvert (rad) ; boss : bombé du
    genou. Les deux jambes partagent la pièce."""
    f, o = dressed[piece][0], b.joint(piece)
    y = np.linspace(y0, y1, rows)
    mid = []
    for h in y:
        a, c = f.cast((o[0], h, o[2] - .4), (0, 0, 1), .8), f.cast((o[0], h, o[2] + .4), (0, 0, -1), .8)
        mid.append((a[2] + c[2]) / 2 if a is not None and c is not None else o[2])
    a = half * np.linspace(-1, 1, cols)
    d = np.stack([np.sin(a), a * 0, -np.cos(a)], -1)[None]
    O = np.stack([np.full(rows, o[0]), y, np.array(mid)], -1)[:, None] + d * .16
    wing = .030 * (a / half) ** 2                                                                   # le haut et le bas s'arrondissent
    O[..., 1] += np.linspace(1, -1, rows)[:, None] * wing
    bag = L.Kitbag()
    out = feuille(bag, mat, f, (O, np.broadcast_to(-d, O.shape)), close=(True, True, True, True), reach=.16, relief=lambda P, s, v: boss * np.exp(-((P[..., 1] - o[1]) / .034) ** 2 - (v / .040) ** 2),
                  **{**dict(lift=.002, thick=.004, soft=2), **how})
    b.bag(piece, bag, {mat: recipe}, angle=55, fix=False)
    return out


def arcons(bag, mat, q, seat, trunk, pommel=1.5, cantle=1.6, lift=0.0, cols=13, rows=8, **how):
    """Le devant du pommeau et le dos du troussequin, bardés (voir harnais.selle). Rend les deux Feuilles."""
    out = []
    for z, y0, high, wide, way in ((-.228, .066 * pommel, .066 * pommel, .060, 1), (.246, .070 * cantle, .078 * cantle, .160, -1)):
        yc = H.dos(trunk, (z + (.003 if way > 0 else -.011)) * q.Z) + lift + y0
        t = np.linspace(0, 1, rows)[:, None]
        h = -.45 + t * 1.42                                                                         # du bas au sommet
        w = wide * q.X * np.sqrt(np.clip(1 - np.maximum(h, 0) ** 2 * .94, 0, 1)) * .97
        x = np.linspace(-1, 1, cols)
        O = np.stack([w * x, yc + h * high * np.sqrt(np.clip(1 - .55 * x ** 2 * (h > .2), .2, 1)), np.full((rows, cols), z * q.Z - way * .40)], -1)
        out.append(feuille(bag, mat, seat, (O, np.broadcast_to(np.array([0, 0, 1.0 * way]), O.shape)), close=(True, True, True, True), reach=.62, **{**dict(lift=.007, thick=.004, soft=6), **how}))
    return out


def colle(field, o, ax, back, high):
    """Volume épaissi d'un bourrelet autour de l'encolure : back, reculs depuis o le long de -ax ; high,
    épaisseurs. Sert de support au col de fourrure et à ce qui passe dessus."""
    return gonfler(field, lambda P: np.interp((np.asarray(o) - P) @ ax, back, high, 0, 0).astype(F))


def col(bag, mat, meche, field, o, ax, up, back, spare=None, n=46, rows=((.02, .070, .35, 2.2), (.13, .095, .25, 1.9), (.28, .110, .0, 1.6), (.46, .115, -.30, 1.5), (.70, .120, -.60, 1.4), (.93, .125, -.85, 1.4)), wide=.022, seed=3,
        kinds=((1, 2), (0, 1, 2), (0, 1, 2), (0, 1, 1, 2), (0, 1), (0, 1))):
    """Col de fourrure posé sur le bourrelet de colle() : la peau, puis des rangs de mèches (part de la
    largeur, longueur, penchant vers l'avant, serré). spare = (centre, rayon) reste dégagé pour un fermoir."""
    turn = lambda k, h: R.tour([field], o - ax * k, ax, up, n, h, .7, 3)
    G = np.stack([turn(k, .002)[0] for k in back])
    s = np.concatenate([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1), 0)])
    edge = np.minimum(s, s[-1:] - s)
    v = L.arc_length(np.vstack([G[2], G[2, :1]]))
    out = turn(back[2], 0)[1]
    if (np.cross(G[1:, 1:] - G[1:, :-1], G[1:, 1:] - G[:-1, 1:]) * out[None, 1:]).sum() < 0:         # l'endroit regarde dehors
        G, edge = G[::-1], edge[::-1]
    bag.grid(mat, G, np.concatenate([edge, edge[:, :1]], 1), v, closed=True, grads=np.full(G.shape[0] * n, .05))
    for r_, (t, ln, lean, tight) in enumerate(rows):
        P, d = R.tour([field], o - ax * (back[0] + (back[-1] - back[0]) * t), ax, up, int(n * tight), -.004, .7, 3)
        keep = np.ones(len(P), bool) if spare is None else np.linalg.norm(P - spare[0], axis=1) > spare[1]
        C.pendre(bag, meche, field, P[keep], ln, wide, L.unit(d * .9 + ax * lean)[keep], .012, 3, .3, .9, seed + r_, r_ == len(rows) - 1, .17, .45, kinds[r_], fall=L.unit(ax * (lean * .9) + np.array([0, -.55, 0])))


def housse(bag, mat, field, corps, u, top, hem, drop, side, rows=7, hang=4, away=.030, wave=(.012, 27.0), lining=None, skirts=(True, False, True, True), **how):
    """Un pan de tissu, d'un côté du corps : u, abscisses des colonnes ; top, hem : s du haut et du bas à
    chaque colonne (m) ; drop : s où il quitte le corps et tombe droit. S : distance à l'ourlet, V : u."""
    u = np.asarray(u, float)
    top, hem = (np.broadcast_to(np.asarray(v, float), u.shape) for v in (top, hem))
    drop = np.minimum(np.broadcast_to(np.asarray(drop, float), u.shape), hem - .02)
    t = np.linspace(0, 1, rows)[:, None]
    laid = drop + (np.minimum(top, drop - .02) - drop) * t
    s = np.concatenate([hem + (drop - hem) * np.linspace(0, 1, hang + 1)[:-1, None], laid]) if hang else hem + (top - hem) * t
    deep = np.clip((s - drop) / np.maximum(hem - drop, 1e-3), 0, 1) if hang else s * 0
    ripple = lambda P, s_, v_: wave[0] * deep * (np.sin(u * wave[1] + side) + .5 * np.sin(u * wave[1] * 1.9 + 1.3))
    return feuille(bag, mat, field, corps(s, u, side), relief=ripple, coords=(hem - s, u + 0 * s), hang=hang, away=away, lining=lining, close=skirts, **{**dict(lift=.003, thick=.004, soft=14), **how})


# --- Peintures (S : distance au bord libre, G : distance au bout) ----------------------------------------------------------

def rivets(u, v, step=.052, r=.0055):
    """Rangée de rivets le long de u ; v : distance à la rangée. Rend (masque, bombé)."""
    d = np.hypot(((u / F(step)) % 1 - .5) * F(step), v)
    return L.step(r * 1.15, r * .85, d), np.sqrt(np.clip(1 - (d / F(r)) ** 2, 0, 1))


def bourrelet(d, at=.0055, wide=.0035):
    """Bord roulé d'une plaque : 1 sur la crête du bourrelet."""
    return np.exp(-((d - F(at)) / F(wide)) ** 2)


def mailles(low, high, size=.0145, seed=1, rust=(66, 44, 32)):
    """Cotte de mailles (échantillon : S le long, V en descendant)."""
    low, high, rust = (np.asarray(c, F) for c in (low, high, rust))

    def paint(t):
        u, v = t.S, t.V
        row = np.floor(v / (size * .60))
        x, y = (u / size + .5 * (row % 2)) % 1 - .5, (v / (size * .60)) % 1 - .5
        ring = np.exp(-((np.hypot(x, y * .72) - .32) / .115) ** 2)
        tone = L.gnoise(np.stack([np.floor(u / size + .5 * (row % 2)) * 7.1, row * 3.3, u * 0], 1).astype(F), seed)
        c = L.mix(low, high, np.clip(ring * (.72 + .55 * (y + .1)) * (1 + .25 * tone), 0, 1.15))
        return L.mix(c, rust, L.step(.18, .6, L.fbm(t.P, 9, 3, seed + 4)) * .30), .0016 * ring
    return paint


def lamelles(low, high, lace=(74, 36, 30), wide=.036, tall=.066, seed=2, frost=0.0, ice=(112, 120, 126)):
    """Armure à lamelles (échantillon : S le long, V depuis le bas de la rangée) : petites plaques lacées
    qui se chevauchent, bas arrondi ; frost : givre au bas des plaques."""
    low, high, lace, ice = (np.asarray(c, F) for c in (low, high, lace, ice))

    def paint(t):
        i, x, v = np.floor(t.S / wide), (t.S / wide) % 1, t.V
        tone = L.gnoise(np.stack([i * 5.3 + .5, v * 0, v * 0], 1).astype(F), seed)
        a = L.fbm(t.P, 40, 3, seed + 2)
        c = L.mix(low, high, np.clip(.50 + .55 * tone + .28 * (x - .5) + .25 * a, 0, 1))
        corner = np.hypot(np.maximum(np.abs(x - .5) - .24, 0) * wide, np.maximum(.0125 - v, 0))
        dark = np.maximum(L.step(.09, .02, x), L.step(.0090, .0112, corner))
        rim = np.exp(-((corner - .0072) / .0016) ** 2) * (v < .014) * (1 - dark)
        c = L.mix(c, np.minimum(high * 1.45, 210), np.maximum(L.step(.90, .985, x) * .55, rim * .6) * (1 - dark))
        c = c * (1 - .80 * dark)[:, None]
        h = .0026 * x * (1 - dark) - .0010 * dark + .0008 * rim
        for vx, vy in ((.34, .024), (.70, .024)):                                                   # trous de laçage
            hole = L.step(.0030, .0018, np.hypot((x - vx) * wide, v - vy))
            c, h = c * (1 - .85 * hole)[:, None], h - .0008 * hole
        cord = L.step(.0050, .0036, np.abs(v - tall * .62)) * L.step(.18, .25, x) * L.step(.88, .81, x)
        c = L.mix(c, lace * (.8 + .3 * np.sin(t.S / .0028))[:, None], cord * .95)
        c = c * (1 - .55 * L.step(tall * .80, tall * .96, v))[:, None]                              # sous la rangée du dessus
        if frost:
            m = np.clip(L.step(.030, .004, v + .012 * a) + .5 * L.step(.2, .7, a), 0, 1) * frost * (.75 + .5 * L.gnoise(t.P * F(330), seed + 5))
            c = L.mix(c, ice, np.clip(m, 0, 1) * (1 - .7 * dark))
        return c, h + .0016 * cord
    return paint


def givre(t, c, h, amount=1.0, color=(108, 117, 124), seed=31):
    """Givre : blanc bleuté sur ce qui regarde le ciel et sur les arêtes, en cristaux fins."""
    n = L.fbm(t.P, 22, 4, seed)
    fine = L.gnoise(t.P * F(330), seed + 1)
    m = np.clip(L.step(.42, .98, t.N[:, 1] * .62 + .42 * n + .16 + .20 * L.step(20, 160, t.C1)) * amount * (.78 + .5 * fine), 0, 1)
    return L.mix(c, np.asarray(color, F) * (1 + .10 * fine)[:, None], m * .82), h + .0006 * m * (1 + fine)
