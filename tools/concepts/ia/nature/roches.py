"""Des rochers sculptés comme de vrais : un volume de petits cubes que l'on casse, couche, fend, use, puis moussé et lichené,
et dont la peau est peinte sur une seule image par rocher (nom_a.png, nom_n.png), avec son relief.

1. sculpter : des blocs coupés par les trois familles de cassures de la roche (lit, et deux joints), des feuillets, des fentes,
   des arêtes usées, puis la mousse qui épaissit là où l'eau reste ;
2. la peau : cubes en marche -> triangles, allégés, dépliés (xatlas) ;
3. peindre : chaque point de l'image retrouve sa place sur le volume et y lit creux, arêtes, mousse et couches.

Mètres, y en haut, le sol à y = 0. Python : numpy, scipy, numba, scikit-image, fast-simplification, xatlas."""
import math
import os
import time

import numpy as np
from numba import njit, prange
from PIL import Image
from scipy import ndimage


# --- Bruits ---------------------------------------------------------------------------------------------------------------

@njit(fastmath=True, inline='always', cache=True)
def _hache(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 15)) * 2246822519) & 0xFFFFFFFF
    return h ^ (h >> 16)


@njit(fastmath=True, inline='always', cache=True)
def _pente(h, x, y, z):
    h = h & 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if (h == 12 or h == 14) else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)


@njit(fastmath=True, cache=True)
def bruit(x, y, z, s):
    """Bruit doux, à peu près entre -1 et 1."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    x, y, z = x - i, y - j, z - k
    i, j, k = int(i), int(j), int(k)
    u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10)
    a = _pente(_hache(i, j, k, s), x, y, z) * (1 - u) + _pente(_hache(i + 1, j, k, s), x - 1, y, z) * u
    b = _pente(_hache(i, j + 1, k, s), x, y - 1, z) * (1 - u) + _pente(_hache(i + 1, j + 1, k, s), x - 1, y - 1, z) * u
    c = _pente(_hache(i, j, k + 1, s), x, y, z - 1) * (1 - u) + _pente(_hache(i + 1, j, k + 1, s), x - 1, y, z - 1) * u
    d = _pente(_hache(i, j + 1, k + 1, s), x, y - 1, z - 1) * (1 - u) + _pente(_hache(i + 1, j + 1, k + 1, s), x - 1, y - 1, z - 1) * u
    return (a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w


@njit(fastmath=True, cache=True)
def fbm(x, y, z, s, n, g=0.5):
    t, a, m = 0.0, 1.0, 0.0
    for o in range(n):
        t += a * bruit(x, y, z, s + o * 31)
        m += a
        a *= g
        x, y, z = x * 2.03 + 7.1, y * 2.03 + 3.7, z * 2.03 + 1.3
    return t / m * 1.45


@njit(fastmath=True, cache=True)
def cellules(x, y, z, s):
    """Les deux germes les plus proches : distances, et le numéro (0 à 1) du premier."""
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z))
    f1, f2, who = 9.0, 9.0, 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = _hache(i + a, j + b, k + c, s)
                px, py, pz = i + a + (h & 1023) / 1023.0, j + b + ((h >> 10) & 1023) / 1023.0, k + c + ((h >> 20) & 1023) / 1023.0
                d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
                if d < f1:
                    f2, f1, who = f1, d, (_hache(i + a, j + b, k + c, s + 91) & 4095) / 4095.0
                elif d < f2:
                    f2 = d
    return math.sqrt(f1), math.sqrt(f2), who


@njit(fastmath=True, inline='always', cache=True)
def marche(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


# --- Le volume ------------------------------------------------------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def reperes(lit, cap=0.0):
    """Les trois familles de cassures : le lit (direction des couches), et deux joints qui lui sont presque d'équerre."""
    s = unit(lit)
    a = unit(np.cross(s, (math.sin(math.radians(cap)), 0.0, math.cos(math.radians(cap)))))
    return np.stack([a, s, np.cross(a, s)])


def bloc(rng, centre, taille, axes, libre=0.10, coins=5, coupe=(0.80, 0.98)):
    """Un bloc : six cassures le long des trois familles, un peu de travers, et quelques coins abattus. taille : le long de axes."""
    c, t = np.asarray(centre, float), np.asarray(taille, float) / 2
    N, H = [], []
    for k in range(3):
        for sign in (1, -1):
            n = unit(axes[k] * sign + rng.normal(0, libre, 3))
            N.append(n)
            H.append(n @ c + t[k] * rng.uniform(0.94, 1.03))
    for _ in range(coins):
        w = unit(rng.normal(size=3) + 1e-3)
        w = unit(np.sign(w) * np.maximum(np.abs(w), 0.38))
        n = unit(w @ axes + rng.normal(0, 0.10, 3))
        reach = float(np.abs(n @ axes.T) @ t)
        N.append(n)
        H.append(n @ c + reach * rng.uniform(*coupe) * 0.86)
    return np.array(N), np.array(H)


@njit(parallel=True, fastmath=True, cache=True)
def _masse(org, pas, nx, ny, nz, plans, haut, debut, arrondi, soude, lit, tab, c0, dc, gauche, terrasse, feuille, graine):
    D = np.empty((nx, ny, nz), np.float32)
    E = np.empty((nx, ny, nz), np.float32)
    B = len(debut) - 1
    m = len(tab)
    for i in prange(nx):
        x = org[0] + i * pas
        for j in range(ny):
            y = org[1] + j * pas
            for k in range(nz):
                z = org[2] + k * pas
                a = gauche
                qx = x + a * (bruit(x * 0.8, y * 0.8, z * 0.8, graine) + 0.33 * bruit(x * 2.6, y * 2.6, z * 2.6, graine + 1))
                qy = y + a * (bruit(x * 0.8 + 9, y * 0.8, z * 0.8, graine + 2) + 0.33 * bruit(x * 2.6, y * 2.6 + 5, z * 2.6, graine + 3))
                qz = z + a * (bruit(x * 0.8, y * 0.8 + 9, z * 0.8, graine + 4) + 0.33 * bruit(x * 2.6, y * 2.6, z * 2.6 + 5, graine + 5))
                pli = terrasse * math.floor(2.99 * marche(-0.55, 0.55, fbm(qx * 1.5, qy * 1.5, qz * 1.5, graine + 6, 3))) / 2.0
                best, edge, second = 1e9, 0.0, 1e9
                for b in range(B):
                    top = -1e9
                    for q in range(debut[b], debut[b + 1]):
                        s = plans[q, 0] * qx + plans[q, 1] * qy + plans[q, 2] * qz - haut[q]
                        if abs(plans[q, 0] * lit[0] + plans[q, 1] * lit[1] + plans[q, 2] * lit[2]) > 0.85:
                            s += pli
                        if s > top:
                            top = s
                    r = arrondi[b]
                    if top > best + 0.5 or top > 0.5:
                        if top < second:
                            second = top
                        if top < best:
                            best = top
                        continue
                    w, gx, gy, gz = 0.0, 0.0, 0.0, 0.0
                    for q in range(debut[b], debut[b + 1]):
                        s = plans[q, 0] * qx + plans[q, 1] * qy + plans[q, 2] * qz - haut[q]
                        if abs(plans[q, 0] * lit[0] + plans[q, 1] * lit[1] + plans[q, 2] * lit[2]) > 0.85:
                            s += pli
                        e = math.exp((s - top) / r)
                        w += e
                        gx += e * plans[q, 0]
                        gy += e * plans[q, 1]
                        gz += e * plans[q, 2]
                    top += r * math.log(w)
                    al = (gx * lit[0] + gy * lit[1] + gz * lit[2]) / w
                    if top < best:
                        second = best
                        best = top
                        edge = 1 - min(1.0, al * al * 1.15)
                    elif top < second:
                        second = top
                if second - best < soude:                                                                     # deux blocs qui se touchent : la jointure se comble un peu
                    h = (soude - (second - best)) / soude
                    best -= h * h * soude * 0.25
                if abs(best) < 0.30 and edge > 0.02:                                                             # les feuillets avancent et reculent, chacun à sa façon
                    c = qx * lit[0] + qy * lit[1] + qz * lit[2] + 0.012 * bruit(x * 3.1, y * 3.1, z * 3.1, graine + 8)
                    n = int((c - c0) / dc)
                    n = 0 if n < 0 else (m - 1 if n > m - 1 else n)
                    ampl, joint, qui = tab[n, 0], tab[n, 1], tab[n, 2]
                    o = qui * 37.7
                    rag = bruit(qx * 2.3 + o, qy * 2.3, qz * 2.3 + o, graine + 9) + 0.5 * bruit(qx * 7 + o, qy * 7, qz * 7 + o, graine + 10)
                    best += edge * feuille * (ampl + 0.75 * rag + 0.80 * joint)
                D[i, j, k] = best
                E[i, j, k] = edge
    return D, E


@njit(parallel=True, fastmath=True, cache=True)
def _fentes(D, org, pas, F, graine):
    """F : nx, ny, nz, distance, demi-largeur, profondeur, ondulation, part ouverte (0 à 1)."""
    nx, ny, nz = D.shape
    for i in prange(nx):
        x = org[0] + i * pas
        for j in range(ny):
            y = org[1] + j * pas
            for k in range(nz):
                d = D[i, j, k]
                if d > 0.06 or d < -0.9:
                    continue
                z = org[2] + k * pas
                for q in range(len(F)):
                    s = F[q, 0] * x + F[q, 1] * y + F[q, 2] * z - F[q, 3]
                    if abs(s) > F[q, 4] + F[q, 6] * 2.2:
                        continue
                    s += F[q, 6] * (bruit(x * 1.7, y * 1.7, z * 1.7, graine + q * 7) + 0.45 * bruit(x * 6, y * 6, z * 6, graine + q * 7 + 1) + 0.18 * bruit(x * 19, y * 19, z * 19, graine + q * 7 + 2))
                    ouvre = marche(-0.45, 0.35, fbm(x * 0.9, y * 0.9, z * 0.9, graine + q * 7 + 3, 2) + 2 * F[q, 7] - 1)
                    large = F[q, 4] * ouvre * max(0.0, 1 + d / F[q, 5])
                    cut = large - abs(s)
                    if cut > -0.02 and large > 0.001:
                        d = max(d, cut)
                D[i, j, k] = d
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _user(D, C, org, pas, coin, gros, fin, graine):
    """C : plus que la normale là où la pierre sort (arêtes). coin : ce que les arêtes perdent ; gros, fin : bosses de la peau."""
    nx, ny, nz = D.shape
    for i in prange(nx):
        x = org[0] + i * pas
        for j in range(ny):
            y = org[1] + j * pas
            for k in range(nz):
                d = D[i, j, k]
                if abs(d) > 0.14:
                    continue
                z = org[2] + k * pas
                c = C[i, j, k]
                if c > 0:
                    f1, f2, who = cellules(x * 5.5, y * 5.5, z * 5.5, graine + 40)
                    d += min(c * coin * (0.35 + 1.3 * who * marche(0.0, 0.25, f2 - f1)), 0.045)
                d += gros * fbm(x * 2.8, y * 2.8, z * 2.8, graine + 41, 3)
                d += fin * (fbm(x * 9, y * 9, z * 9, graine + 45, 3) + 0.6 * abs(bruit(x * 21, y * 21, z * 21, graine + 49)))
                D[i, j, k] = d
    return D


@njit(parallel=True, fastmath=True, cache=True)
def _mousser(D, L, UY, K, org, pas, P, graine):
    """La mousse : là où c'est plat, creux, à l'abri. L : la pierre adoucie ; UY : sa pente (1 : à plat) ; K : creux (> 0). Rend la part de mousse."""
    nx, ny, nz = D.shape
    M = np.zeros((nx, ny, nz), np.float32)
    plat, creux, tache, seuil, epais, bas = P[0], P[1], P[2], P[3], P[4], P[5]
    for i in prange(nx):
        x = org[0] + i * pas
        for j in range(ny):
            y = org[1] + j * pas
            for k in range(nz):
                d = D[i, j, k]
                if d > 0.12 or d < -0.12:
                    continue
                z = org[2] + k * pas
                n = fbm(x * 0.95, y * 0.95, z * 0.95, graine + 60, 2) + 0.55 * fbm(x * 3.4, y * 3.4, z * 3.4, graine + 63, 3)
                m = plat * UY[i, j, k] + creux * K[i, j, k] + tache * n - seuil + bas * marche(0.55, 0.0, y)
                m = marche(0.0, 0.42, m)
                M[i, j, k] = m
                if m > 0:
                    t = epais * (0.75 + 0.55 * bruit(x * 4.5, y * 4.5, z * 4.5, graine + 66) + 0.22 * bruit(x * 13, y * 13, z * 13, graine + 67))
                    s = d * (1 - 0.8 * m) + L[i, j, k] * 0.8 * m                                                         # elle comble les petits creux
                    D[i, j, k] = min(d, s) - m * max(t, 0.0)
    return M


def _flou(v, metres, pas):
    """Un flou large : fait sur un volume réduit, puis remis à sa taille."""
    r = metres / pas
    z = 1
    while r / z > 4 and min(v.shape) / z > 24:
        z *= 2
    if z == 1:
        return ndimage.gaussian_filter(v, r, mode='nearest', truncate=2.6)
    s = [n // z * z for n in v.shape]
    w = np.pad(v, [(0, (-n) % z) for n in v.shape], mode='edge')
    s = w.shape
    w = w.reshape(s[0] // z, z, s[1] // z, z, s[2] // z, z).mean((1, 3, 5))
    w = ndimage.gaussian_filter(w, r / z, mode='nearest', truncate=2.6)
    return Reduit(w, z, v.shape)


class Reduit:
    """Un volume réduit z fois, lu comme s'il avait sa taille."""

    def __init__(self, v, z, shape):
        self.v, self.z, self.shape = v.astype(np.float32), z, shape

    def plein(self):
        g = [(np.arange(n) + 0.5) / self.z - 0.5 for n in self.shape]
        out = self.v
        for axis in range(3):
            i = np.clip(np.floor(g[axis]).astype(int), 0, out.shape[axis] - 1)
            j = np.clip(i + 1, 0, out.shape[axis] - 1)
            t = np.clip(g[axis] - i, 0, 1).astype(np.float32)
            t = t.reshape([-1 if a == axis else 1 for a in range(3)])
            out = np.take(out, i, axis) * (1 - t) + np.take(out, j, axis) * t
        return out


def _plein(v):
    return v.plein() if isinstance(v, Reduit) else v


def couches(rng, epaisseurs, c0=-4.0, c1=4.0, dc=0.001, force=(0.0, 1.0)):
    """La table des feuillets : pour chaque millimètre le long du lit, ce que recule le feuillet, son joint, son numéro."""
    n = int((c1 - c0) / dc)
    tab = np.zeros((n, 3), np.float32)
    c, qui = 0, 0
    while c < n:
        e = max(4, int(np.clip(rng.lognormal(math.log(epaisseurs[0]), epaisseurs[1]), epaisseurs[2], epaisseurs[3]) / dc))
        a = rng.normal(*force)
        i = np.arange(min(e, n - c))
        bord = np.minimum(i, e - 1 - i) * dc
        tab[c:c + len(i), 0] = a
        tab[c:c + len(i), 1] = np.clip(1 - bord / 0.007, 0, 1) * rng.uniform(0.2, 1.6)
        tab[c:c + len(i), 2] = qui
        c += e
        qui += 1
    return tab, c0, dc


def ajuster(fiche, taille, tours=2):
    """Remet les blocs et les fentes à la taille voulue (large, haut, profond), centrés, le pied au sol."""
    blocs, fentes, but = [list(b) for b in fiche['blocs']], [np.array(q, float) for q in fiche.get('fentes', ())], np.asarray(taille, float)
    lit = unit(fiche['lit'])
    tab, c0, dc = couches(np.random.default_rng(1), fiche['feuillets'])
    for _ in range(tours):
        plans, haut = np.concatenate([b[0] for b in blocs]), np.concatenate([b[1] for b in blocs])
        org, pas = np.array((-3.4, -0.4, -3.0)), 0.05
        D, _e = _masse(org, pas, 136, 80, 120, plans, haut, np.cumsum([0] + [len(b[1]) for b in blocs]), np.array([b[2] for b in blocs], float), fiche.get('soude', 0.05), lit, tab, c0, dc, fiche.get('gauche', 0.05), 0.0, 0.0, 1)
        i, j, k = np.nonzero(D[:, 8:] < 0)
        lo, hi = org + np.array((i.min(), 8 + j.min(), k.min())) * pas, org + np.array((i.max(), 8 + j.max(), k.max())) * pas
        s = but / np.maximum(hi - lo + pas, 0.1)
        s[1] = but[1] / (hi[1] + pas / 2)
        t = np.array((-s[0] * (lo[0] + hi[0]) / 2, 0.0, -s[2] * (lo[2] + hi[2]) / 2))

        def bouge(n, h):
            m = n / s
            l = np.linalg.norm(m, axis=-1)
            return m / l[..., None], (h + m @ t) / l
        blocs = [[*bouge(b[0], b[1]), b[2]] for b in blocs]
        for q in fentes:
            q[:3], q[3] = bouge(q[:3][None], np.array([q[3]]))[0][0], bouge(q[:3][None], np.array([q[3]]))[1][0]
    m = but / 2 + 0.16
    return {**fiche, 'blocs': [tuple(b) for b in blocs], 'fentes': [tuple(q) for q in fentes], 'boite': ((-m[0], -0.34, -m[2]), (m[0], but[1] + 0.16, m[2]))}


def sculpter(fiche, pas=0.012, graine=1, bavard=True):
    """fiche : blocs [(plans, hauteurs, arrondi)], lit, feuillets, fentes, usure, mousse. Rend le volume et ce qu'il faut pour le peindre."""
    t0 = time.time()
    rng = np.random.default_rng(graine)
    lo, hi = np.asarray(fiche['boite'][0], float), np.asarray(fiche['boite'][1], float)
    dims = [int(n) for n in np.ceil((hi - lo) / pas)]
    plans = np.concatenate([b[0] for b in fiche['blocs']])
    haut = np.concatenate([b[1] for b in fiche['blocs']])
    debut = np.cumsum([0] + [len(b[1]) for b in fiche['blocs']])
    arrondi = np.array([b[2] for b in fiche['blocs']], float)
    lit = unit(fiche['lit'])
    tab, c0, dc = couches(rng, fiche['feuillets'])
    D, E = _masse(lo, pas, *dims, plans, haut, debut, arrondi, fiche.get('soude', 0.05), lit, tab, c0, dc, fiche.get('gauche', 0.05), fiche.get('terrasse', 0.04), fiche.get('feuille', 0.012), graine)
    if len(fiche.get('fentes', ())):
        D = _fentes(D, lo, pas, np.asarray(fiche['fentes'], float), graine + 100)
    D = np.minimum(D, 0.25)                                                                                      # loin de la peau, le volume est plat : les flous n'y lisent rien
    D = np.maximum(D, -0.25)
    C = ndimage.gaussian_filter(D, 0.035 / pas, mode='nearest', truncate=2.6) - D
    u = fiche['usure']
    D = _user(D, C, lo, pas, u[0], u[1], u[2], graine)
    D = ndimage.gaussian_filter(D, u[3] / pas, mode='nearest', truncate=2.6)
    pierre = D.copy()
    y = lo[1] + np.arange(dims[1]) * pas
    plein = np.clip(0.5 - D / (2 * pas), 0, 1)
    plein = np.maximum(plein, np.clip(0.5 - y / pas, 0, 1)[None, :, None].astype(np.float32))                    # le sol compte
    L = ndimage.gaussian_filter(D, 0.045 / pas, mode='nearest', truncate=2.6)
    G = _plein(_flou(D, 0.07, pas))
    gx, gy, gz = np.gradient(G, pas)
    UY = gy / np.maximum(np.sqrt(gx * gx + gy * gy + gz * gz), 1e-3)
    del gx, gy, gz, G
    K = (_plein(_flou(plein, 0.13, pas)) - 0.5) * 2
    m = fiche['mousse']
    M = _mousser(D, L, UY.astype(np.float32), K.astype(np.float32), lo, pas, np.array([m['plat'], m['creux'], m['tache'], m['seuil'], m['epais'], m.get('bas', 0.0)]), graine)
    del UY, K
    lab, n = ndimage.label(D[::2, ::2, ::2] < 0)                                                                  # les miettes qui flottent disparaissent
    if n > 1:
        size = ndimage.sum_labels(np.ones_like(lab), lab, np.arange(1, n + 1))
        petit = np.concatenate([[False], size < fiche.get('miettes', 0.004) / (8 * pas ** 3)])
        if petit.any():
            loin = ndimage.binary_dilation(petit[lab], iterations=2)
            D = np.where(np.repeat(np.repeat(np.repeat(loin, 2, 0), 2, 1), 2, 2)[:dims[0], :dims[1], :dims[2]], np.maximum(D, 0.02), D).astype(np.float32)
    plein = np.clip(0.5 - D / (2 * pas), 0, 1)
    plein = np.maximum(plein, np.clip(0.5 - y / pas, 0, 1)[None, :, None].astype(np.float32))
    ombres = [_flou(plein, r, pas) for r in (0.025, 0.08, 0.26)]
    vif = _flou(np.clip(0.5 - pierre / (2 * pas), 0, 1), 0.022, pas)                                                    # ce que la pierre nue a d'arêtes et de creux
    if bavard:
        print('  volume %s en %.1f s' % (dims, time.time() - t0), flush=True)
    return dict(org=lo, pas=pas, D=D.astype(np.float32), M=M, ombres=ombres, vif=vif, lit=lit, tab=tab, c0=c0, dc=dc, graine=graine)


# --- La peau --------------------------------------------------------------------------------------------------------------

def peau(vol, triangles, dessous=-0.10, bavard=True):
    """Des cubes aux triangles, allégés, sans ce qui est enterré."""
    import fast_simplification
    from skimage import measure
    t0 = time.time()
    v, f, *_ = measure.marching_cubes(vol['D'], 0.0, spacing=(vol['pas'],) * 3, allow_degenerate=False)
    v = v + vol['org']
    f = f[:, ::-1] if _volume(v, f) < 0 else f
    keep = (v[f][:, :, 1] > dessous - 0.03).any(1)
    f = f[keep]
    g = np.unique(f)
    back = np.full(len(v), -1)
    back[g] = np.arange(len(g))
    v, f = v[g], back[f]
    gros = len(f)
    v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=max(0.0, 1 - triangles / gros), agg=4)
    v = np.asarray(v, float)
    v[:, 1] = np.maximum(v[:, 1], dessous)
    if bavard:
        print('  peau %d -> %d triangles en %.1f s' % (gros, len(f), time.time() - t0), flush=True)
    return v, np.asarray(f, int)


def _volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.sum(a * np.cross(b, c)) / 6)


def normales(v, f):
    n = np.zeros_like(v)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    face = np.cross(b - a, c - a)
    for k in range(3):                                                                                                     # chaque face pèse selon son angle au sommet
        p, q, r = v[f[:, k]], v[f[:, (k + 1) % 3]], v[f[:, (k + 2) % 3]]
        ang = np.arccos(np.clip(np.sum(unit(q - p) * unit(r - p), 1), -1, 1))
        np.add.at(n, f[:, k], unit(face) * ang[:, None])
    return unit(n)


def deplier(v, f, cote, marge=6, bavard=True):
    """Coordonnées d'image sans recouvrement. Rend sommets, faces, uv (les sommets sont doublés le long des coutures), normales."""
    import xatlas
    t0 = time.time()
    n = normales(v, f)
    atlas = xatlas.Atlas()
    atlas.add_mesh(v.astype(np.float32), f.astype(np.uint32), n.astype(np.float32))
    co = xatlas.ChartOptions()
    co.max_iterations = 2
    co.normal_deviation_weight = 1.2
    co.max_cost = 3.0
    po = xatlas.PackOptions()
    po.resolution = cote
    po.padding = marge
    po.bilinear = True
    po.rotate_charts = True
    atlas.generate(co, po)
    vm, idx, uv = atlas[0]
    uv = np.asarray(uv, float)
    if bavard:
        print('  %d morceaux, image remplie à %.0f %%, %.1f s' % (atlas.chart_count, 100 * atlas.utilization, time.time() - t0), flush=True)
    return v[vm], np.asarray(idx, int), uv, n[vm]


# --- La peinture ----------------------------------------------------------------------------------------------------------

@njit(fastmath=True, cache=True)
def _tramer(uv, f, cote):
    """Pour chaque point de l'image, son triangle et sa place dedans ; un peu au-delà des bords."""
    who = np.full((cote, cote), -1, np.int32)
    A = np.zeros((cote, cote), np.float32)
    B = np.zeros((cote, cote), np.float32)
    far = np.full((cote, cote), 9.0, np.float32)
    for t in range(len(f)):
        x0, y0 = uv[f[t, 0], 0] * cote - 0.5, uv[f[t, 0], 1] * cote - 0.5
        x1, y1 = uv[f[t, 1], 0] * cote - 0.5, uv[f[t, 1], 1] * cote - 0.5
        x2, y2 = uv[f[t, 2], 0] * cote - 0.5, uv[f[t, 2], 1] * cote - 0.5
        det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(det) < 1e-9:
            continue
        i0, i1 = max(0, int(math.floor(min(x0, x1, x2))) - 2), min(cote - 1, int(math.ceil(max(x0, x1, x2))) + 2)
        j0, j1 = max(0, int(math.floor(min(y0, y1, y2))) - 2), min(cote - 1, int(math.ceil(max(y0, y1, y2))) + 2)
        l0 = math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2) / abs(det)
        l1 = math.sqrt((x0 - x2) ** 2 + (y0 - y2) ** 2) / abs(det)
        l2 = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2) / abs(det)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                a = ((y1 - y2) * (i - x2) + (x2 - x1) * (j - y2)) / det
                b = ((y2 - y0) * (i - x2) + (x0 - x2) * (j - y2)) / det
                c = 1 - a - b
                out = max(max(-a / l0, -b / l1), -c / l2)                                                            # points au-delà du bord
                if out < 1.6 and out < far[j, i] and (out <= 0 or far[j, i] > 0):
                    far[j, i] = max(out, 0.0)
                    who[j, i] = t
                    A[j, i], B[j, i] = a, b
    return who, A, B


@njit(fastmath=True, inline='always', cache=True)
def _lire(V, x, y, z, z0):
    """Lecture douce d'un volume, réduit z0 fois, à une place en cubes."""
    x, y, z = (x + 0.5) / z0 - 0.5, (y + 0.5) / z0 - 0.5, (z + 0.5) / z0 - 0.5
    nx, ny, nz = V.shape
    x = min(max(x, 0.0), nx - 1.001)
    y = min(max(y, 0.0), ny - 1.001)
    z = min(max(z, 0.0), nz - 1.001)
    i, j, k = int(x), int(y), int(z)
    x, y, z = x - i, y - j, z - k
    return ((V[i, j, k] * (1 - x) + V[i + 1, j, k] * x) * (1 - y) + (V[i, j + 1, k] * (1 - x) + V[i + 1, j + 1, k] * x) * y) * (1 - z) + \
           ((V[i, j, k + 1] * (1 - x) + V[i + 1, j, k + 1] * x) * (1 - y) + (V[i, j + 1, k + 1] * (1 - x) + V[i + 1, j + 1, k + 1] * x) * y) * z


@njit(fastmath=True, cache=True)
def _haut(x, y, z, c, edge, mm, s, lame_):
    """Le petit relief que les cubes ne voient pas (m) : grain, feuillets et piqûres de la pierre ; coussins et brins de la mousse."""
    h = 0.0
    if mm < 0.999:
        g = 0.0011 * bruit(x * 95, y * 95, z * 95, s + 1) + 0.0007 * bruit(x * 210, y * 210, z * 210, s + 2)
        g += 0.0050 * bruit(x * 17, y * 17, z * 17, s + 3) + 0.0026 * bruit(x * 41, y * 41, z * 41, s + 4)
        w = c + 0.004 * bruit(x * 9, y * 9, z * 9, s + 5)
        lame = bruit(w * 62, x * 1.6 + 5, z * 1.6, s + 6) + 0.6 * bruit(w * 150, x * 3, z * 3, s + 7)
        g += edge * lame_ * 0.0045 * lame
        pit = bruit(x * 30, y * 30, z * 30, s + 8)
        g -= 0.0060 * max(0.0, pit - 0.42)
        h += g * (1 - mm)
    if mm > 0.001:
        q = 0.35 * bruit(x * 40, y * 40, z * 40, s + 9)
        f1, f2, who = cellules(x * 34 + q, y * 34 + q, z * 34, s + 10)
        dome = 0.010 * (1 - min(f1, 1.0) ** 2) * (0.6 + 0.6 * who)
        brin = 0.0034 * bruit(x * 240, y * 170, z * 240, s + 11) + 0.0030 * bruit(x * 120, y * 90, z * 120, s + 12)
        h += mm * (dome + brin + 0.004)
    return h


@njit(parallel=True, fastmath=True, cache=True)
def _peindre(who, A, B, f, v, n, t, org, pas, D, M, O0, z0, O1, z1, O2, z2, VIF, zv, lit, tab, c0, dc, T, R, veines, graine):
    """T : les teintes (voir TEINTES) ; R : les réglages (voir REGLAGES)."""
    H, W = who.shape
    col = np.zeros((H, W, 3), np.float32)
    rel = np.zeros((H, W, 3), np.float32)
    rel[..., 2] = 1.0
    s = graine + 500
    m_ = len(tab)
    for j in prange(H):
        for i in range(W):
            q = who[j, i]
            if q < 0:
                continue
            a, b = A[j, i], B[j, i]
            c = 1 - a - b
            i0, i1, i2 = f[q, 0], f[q, 1], f[q, 2]
            px, py, pz = (a * v[i0, 0] + b * v[i1, 0] + c * v[i2, 0]), (a * v[i0, 1] + b * v[i1, 1] + c * v[i2, 1]), (a * v[i0, 2] + b * v[i1, 2] + c * v[i2, 2])
            nx, ny, nz = (a * n[i0, 0] + b * n[i1, 0] + c * n[i2, 0]), (a * n[i0, 1] + b * n[i1, 1] + c * n[i2, 1]), (a * n[i0, 2] + b * n[i1, 2] + c * n[i2, 2])
            l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            nx, ny, nz = nx / l, ny / l, nz / l
            gx, gy, gz = nx, ny, nz
            for _ in range(4):                                                                                             # retrouver la vraie peau sous le triangle
                X, Y, Z = (px - org[0]) / pas, (py - org[1]) / pas, (pz - org[2]) / pas
                d = _lire(D, X, Y, Z, 1)
                gx = (_lire(D, X + 1, Y, Z, 1) - _lire(D, X - 1, Y, Z, 1)) / (2 * pas)
                gy = (_lire(D, X, Y + 1, Z, 1) - _lire(D, X, Y - 1, Z, 1)) / (2 * pas)
                gz = (_lire(D, X, Y, Z + 1, 1) - _lire(D, X, Y, Z - 1, 1)) / (2 * pas)
                along = max(0.35, gx * nx + gy * ny + gz * nz)
                k = min(max(-d / along, -0.02), 0.02)
                px, py, pz = px + nx * k, py + ny * k, pz + nz * k
            l = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
            gx, gy, gz = gx / l, gy / l, gz / l
            X, Y, Z = (px - org[0]) / pas, (py - org[1]) / pas, (pz - org[2]) / pas
            mou = _lire(M, X, Y, Z, 1)
            o0 = _lire(O0, X + gx, Y + gy, Z + gz, z0)
            o1 = _lire(O1, X + 2 * gx, Y + 2 * gy, Z + 2 * gz, z1)
            o2 = _lire(O2, X + 6 * gx, Y + 6 * gy, Z + 6 * gz, z2)
            vif = _lire(VIF, X, Y, Z, zv)
            cc = px * lit[0] + py * lit[1] + pz * lit[2]
            al = gx * lit[0] + gy * lit[1] + gz * lit[2]
            edge = 1 - min(1.0, al * al * 1.2)
            # la mousse finit en bords rongés, avec de petits coussins à part
            mm = mou + 0.34 * bruit(px * 13, py * 13, pz * 13, s + 20) + 0.26 * bruit(px * 37, py * 37, pz * 37, s + 21) + 0.16 * bruit(px * 110, py * 110, pz * 110, s + 22)
            mm = marche(0.40, 0.58, mm) if mou > 0.02 else 0.0
            # le relief
            w_ = 0.0011
            h0 = _haut(px, py, pz, cc, edge, mm, s, R[20])
            hx = _haut(px + w_, py, pz, cc + w_ * lit[0], edge, mm, s, R[20]) - h0
            hy = _haut(px, py + w_, pz, cc + w_ * lit[1], edge, mm, s, R[20]) - h0
            hz = _haut(px, py, pz + w_, cc + w_ * lit[2], edge, mm, s, R[20]) - h0
            r = R[0] / w_
            along = (hx * gx + hy * gy + hz * gz)
            ux, uy, uz = gx - r * (hx - along * gx), gy - r * (hy - along * gy), gz - r * (hz - along * gz)
            l = math.sqrt(ux * ux + uy * uy + uz * uz) + 1e-9
            ux, uy, uz = ux / l, uy / l, uz / l
            tx, ty, tz, tw = (a * t[i0, 0] + b * t[i1, 0] + c * t[i2, 0]), (a * t[i0, 1] + b * t[i1, 1] + c * t[i2, 1]), (a * t[i0, 2] + b * t[i1, 2] + c * t[i2, 2]), t[i0, 3]
            l = tx * nx + ty * ny + tz * nz
            tx, ty, tz = tx - l * nx, ty - l * ny, tz - l * nz
            l = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-9
            tx, ty, tz = tx / l, ty / l, tz / l
            bx, by, bz = (ny * tz - nz * ty) * tw, (nz * tx - nx * tz) * tw, (nx * ty - ny * tx) * tw
            rx, ry, rz = ux * tx + uy * ty + uz * tz, ux * bx + uy * by + uz * bz, max(ux * nx + uy * ny + uz * nz, 0.12)
            l = math.sqrt(rx * rx + ry * ry + rz * rz)
            rel[j, i, 0], rel[j, i, 1], rel[j, i, 2] = rx / l, ry / l, rz / l
            # --- la couleur de la pierre
            k = int((cc + 0.012 * bruit(px * 3.1, py * 3.1, pz * 3.1, graine + 8) - c0) / dc)
            k = 0 if k < 0 else (m_ - 1 if k > m_ - 1 else k)
            tone = (tab[k, 2] * 0.61803) % 1.0 - 0.5
            ton = 0.5 + R[1] * tone * (0.35 + 0.65 * edge) + 0.34 * fbm(px * 1.15, py * 1.15, pz * 1.15, s + 25, 3) + 0.22 * fbm(px * 6.5, py * 6.5, pz * 6.5, s + 29, 4, 0.6)
            ton += R[20] * edge * 0.16 * bruit((cc + 0.004 * bruit(px * 9, py * 9, pz * 9, s + 5)) * 62, px * 1.6 + 5, pz * 1.6, s + 6)
            ton = min(max(ton, 0.0), 1.0)
            r0, g0, b0 = (T[0, 0] + (T[1, 0] - T[0, 0]) * ton), (T[0, 1] + (T[1, 1] - T[0, 1]) * ton), (T[0, 2] + (T[1, 2] - T[0, 2]) * ton)
            k = 1 + R[21] * (0.17 * bruit(px * 190, py * 190, pz * 190, s + 33) + 0.13 * bruit(px * 80, py * 80, pz * 80, s + 34))          # le grain
            f1, f2, idc = cellules(px * 230, py * 230, pz * 230, s + 35)
            k *= 1 + R[21] * (0.34 if idc > 0.90 else (-0.26 if idc < 0.10 else 0.0)) * marche(0.6, 0.2, f1)
            r0, g0, b0 = r0 * k, g0 * k, b0 * k
            k = R[2] * marche(0.06, 0.55, fbm(px * 1.5, py * 0.9, pz * 1.5, s + 36, 4) + 0.10 * edge)                                           # la rouille des coulures
            lum = (r0 + g0 + b0) / 1.2
            r0, g0, b0 = r0 + (T[2, 0] * lum - r0) * k, g0 + (T[2, 1] * lum - g0) * k, b0 + (T[2, 2] * lum - b0) * k
            for q in range(len(veines)):                                                                                       # les veines de quartz, minces, coupées net
                u = veines[q, 0] * px + veines[q, 1] * py + veines[q, 2] * pz - veines[q, 3] + 0.05 * bruit(px * 1.3, py * 1.3, pz * 1.3, s + 40 + q) + 0.008 * bruit(px * 11, py * 11, pz * 11, s + 50 + q)
                wide = veines[q, 4] * (0.55 + 0.9 * marche(-0.4, 0.5, bruit(px * 2.2, py * 2.2, pz * 2.2, s + 60 + q)))
                k = marche(wide, wide * 0.55, abs(u)) * 0.72 * marche(-0.35, 0.05, bruit(px * 1.1, py * 1.1, pz * 1.1, s + 70 + q))
                r0, g0, b0 = r0 + (T[3, 0] - r0) * k, g0 + (T[3, 1] - g0) * k, b0 + (T[3, 2] - b0) * k
            flanc = 1 - marche(0.25, 0.75, abs(gy))
            k = 1 - R[3] * flanc * marche(0.05, 0.55, fbm(px * 4.2, py * 0.75, pz * 4.2, s + 80, 4) + 0.22 * bruit(px * 17, py * 5, pz * 17, s + 82))                                              # les coulures d'eau
            r0, g0, b0 = r0 * k, g0 * k, b0 * k
            sort = min(max((0.5 - vif) * R[4], 0.0), 1.0)                                                                             # les arêtes, frottées
            k = 0.55 * sort * (0.6 + 0.5 * bruit(px * 24, py * 24, pz * 24, s + 83))
            r0, g0, b0 = r0 + (T[4, 0] - r0) * k, g0 + (T[4, 1] - g0) * k, b0 + (T[4, 2] - b0) * k
            rentre = min(max((vif - 0.53) * 5.0, 0.0), 1.0)                                                                             # les creux, pleins de terre
            k = 0.78 * rentre
            r0, g0, b0 = r0 + (T[5, 0] - r0) * k, g0 + (T[5, 1] - g0) * k, b0 + (T[5, 2] - b0) * k
            # --- les lichens : trois sortes, en rosettes rongées
            clair = marche(-0.55, 0.25, gy) * (1 - rentre)
            for sp in range(4):
                fr = R[5 + sp * 3]
                if fr <= 0:
                    continue
                wx, wy, wz = 0.35 * bruit(px * fr * 2.1, py * fr * 2.1, pz * fr * 2.1, s + 90 + sp), 0.35 * bruit(px * fr * 2.1 + 9, py * fr * 2.1, pz * fr * 2.1, s + 95 + sp), 0.35 * bruit(px * fr * 2.1, py * fr * 2.1 + 9, pz * fr * 2.1, s + 99 + sp)
                f1, f2, idc = cellules(px * fr + wx, py * fr + wy, pz * fr + wz, s + 104 + sp)
                where = marche(-0.15, 0.35, fbm(px * 0.9 + sp * 5, py * 0.9, pz * 0.9, s + 110 + sp, 2) + R[7 + sp * 3])
                if idc > R[6 + sp * 3] * where:
                    continue
                big = 0.20 + 0.45 * ((idc * 97.3) % 1.0)
                rong = f1 + 0.13 * bruit(px * fr * 9, py * fr * 9, pz * fr * 9, s + 114 + sp) + 0.10 * bruit(px * fr * 23, py * fr * 23, pz * fr * 23, s + 118 + sp)
                k = marche(big, big * 0.80, rong) * clair * (0.62 + 0.38 * marche(-0.45, 0.15, bruit(px * 160, py * 160, pz * 160, s + 122 + sp)))
                rim = marche(big * 0.45, big * 0.92, rong)
                tr, tg, tb = T[6 + 2 * sp, 0] + (T[7 + 2 * sp, 0] - T[6 + 2 * sp, 0]) * rim, T[6 + 2 * sp, 1] + (T[7 + 2 * sp, 1] - T[6 + 2 * sp, 1]) * rim, T[6 + 2 * sp, 2] + (T[7 + 2 * sp, 2] - T[6 + 2 * sp, 2]) * rim
                g = 1 + 0.16 * bruit(px * 130, py * 130, pz * 130, s + 126 + sp)
                k *= R[17]
                r0, g0, b0 = r0 + (tr * g - r0) * k, g0 + (tg * g - g0) * k, b0 + (tb * g - b0) * k
            # --- le pied : la terre éclaboussée, un voile vert
            k = marche(0.46, 0.02, py + 0.16 * fbm(px * 3.2, py * 3.2, pz * 3.2, s + 130, 3))
            r0, g0, b0 = r0 + (T[14, 0] * (0.6 + 0.8 * lum) - r0) * 0.62 * k, g0 + (T[14, 1] * (0.6 + 0.8 * lum) - g0) * 0.62 * k, b0 + (T[14, 2] * (0.6 + 0.8 * lum) - b0) * 0.62 * k
            k = R[18] * marche(0.0, 0.5, fbm(px * 1.9, py * 1.9, pz * 1.9, s + 134, 3) + 0.35 * (o2 - 0.5) + 0.25 * marche(1.3, 0.1, py))
            r0, g0, b0 = r0 + (T[15, 0] - r0) * k, g0 + (T[15, 1] - g0) * k, b0 + (T[15, 2] - b0) * k
            # --- la mousse
            if mm > 0.001:
                q_ = 0.35 * bruit(px * 40, py * 40, pz * 40, s + 9)
                f1, f2, idc = cellules(px * 34 + q_, py * 34 + q_, pz * 34, s + 10)
                dome = 1 - min(f1, 1.0) ** 2
                brin = bruit(px * 240, py * 170, pz * 240, s + 11) * 0.5 + bruit(px * 120, py * 90, pz * 120, s + 12) * 0.5
                lum = min(max(0.10 + 0.62 * dome * (0.7 + 0.5 * idc) + 0.42 * brin, 0.0), 1.0)
                age = marche(-0.35, 0.45, fbm(px * 1.7, py * 1.7, pz * 1.7, s + 140, 3))                                                      # des nappes jeunes, claires, et d'autres vieilles, brunes
                sec = 0.55 * marche(0.18, 0.60, fbm(px * 2.6 + 4, py * 2.6, pz * 2.6, s + 144, 3))
                mr = T[16, 0] + (T[17, 0] + (T[18, 0] - T[17, 0]) * age - T[16, 0]) * lum
                mg = T[16, 1] + (T[17, 1] + (T[18, 1] - T[17, 1]) * age - T[16, 1]) * lum
                mb = T[16, 2] + (T[17, 2] + (T[18, 2] - T[17, 2]) * age - T[16, 2]) * lum
                mr, mg, mb = mr + (T[19, 0] * (0.45 + 0.75 * lum) - mr) * sec, mg + (T[19, 1] * (0.45 + 0.75 * lum) - mg) * sec, mb + (T[19, 2] * (0.45 + 0.75 * lum) - mb) * sec
                r0, g0, b0 = r0 + (mr - r0) * mm, g0 + (mg - g0) * mm, b0 + (mb - b0) * mm
            # --- l'ombre des recoins
            sh = (1 - 0.85 * max(0.0, (o0 - 0.52) * 2)) * (1 - 0.80 * max(0.0, (o1 - 0.50) * 2)) * (1 - 0.60 * max(0.0, (o2 - 0.46) * 2))
            sh = max(sh, 0.10) ** R[19]
            col[j, i, 0], col[j, i, 1], col[j, i, 2] = r0 * sh, g0 * sh, b0 * sh
    return col, rel


# rang des teintes : 0-1 pierre sombre et claire, 2 rouille, 3 quartz, 4 arêtes, 5 terre des creux, 6-13 lichens (cœur, bord) x 4, 14 pied, 15 voile vert, 16-18 mousse (fond, vieille, jeune), 19 mousse sèche
TEINTES = [(0.205, 0.216, 0.234), (0.500, 0.507, 0.515), (0.62, 0.47, 0.33), (0.74, 0.735, 0.72), (0.63, 0.635, 0.635), (0.125, 0.112, 0.095),
           (0.500, 0.530, 0.455), (0.635, 0.662, 0.585), (0.600, 0.602, 0.578), (0.690, 0.690, 0.662), (0.215, 0.220, 0.215), (0.150, 0.152, 0.150), (0.640, 0.470, 0.150), (0.720, 0.560, 0.230),
           (0.330, 0.275, 0.205), (0.300, 0.345, 0.215), (0.060, 0.075, 0.028), (0.285, 0.325, 0.105), (0.435, 0.495, 0.150), (0.480, 0.400, 0.200)]
# 0 force du relief, 1 contraste des feuillets, 2 rouille, 3 coulures, 4 arêtes claires ; 5-7, 8-10, 11-13, 14-16 lichens : taille (par mètre), part, étendue ; 17 leur force ; 18 voile vert ; 19 ombre ; 20 fil des feuillets ; 21 grain
REGLAGES = [1.0, 0.42, 0.34, 0.42, 3.4, 7.5, 0.42, 0.08, 19.0, 0.20, 0.00, 13.0, 0.22, 0.0, 34.0, 0.05, -0.15, 0.80, 0.24, 1.0, 1.0, 1.0]


def peindre(vol, v, f, uv, n, t, cote, teintes=None, reglages=None, veines=(), bavard=True):
    t0 = time.time()
    who, A, B = _tramer(uv, f, cote)
    T, R = np.array(TEINTES, np.float64), np.array(REGLAGES, np.float64)
    for k, c in (teintes or {}).items():
        T[k] = c
    for k, c in (reglages or {}).items():
        R[k] = c
    vol_ = lambda w: (w.v, w.z) if isinstance(w, Reduit) else (w.astype(np.float32), 1)
    (o0, z0), (o1, z1), (o2, z2), (vif, zv) = (vol_(w) for w in (*vol['ombres'], vol['vif']))
    ve = np.asarray(veines, float).reshape(-1, 5)
    col, rel = _peindre(who, A, B, f.astype(np.int64), v, n, t, vol['org'], vol['pas'], vol['D'], vol['M'], o0, z0, o1, z1, o2, z2, vif, zv, vol['lit'], vol['tab'], vol['c0'], vol['dc'], T, R, ve, vol['graine'])
    vide = who < 0
    if vide.any():                                                                                                                    # autour des morceaux, la couleur du bord le plus proche
        near = ndimage.distance_transform_edt(vide, return_distances=False, return_indices=True)
        col, rel = col[near[0], near[1]], rel[near[0], near[1]]
    if bavard:
        print('  image de %d en %.1f s, moyenne %.2f' % (cote, time.time() - t0, float(col[~vide].mean())), flush=True)
    return np.clip(col, 0, 1), rel * 0.5 + 0.5


def ecrire(dossier, nom, col, rel):
    os.makedirs(dossier, exist_ok=True)
    Image.fromarray((col * 255 + 0.5).astype(np.uint8)).save(os.path.join(dossier, nom + '_a.png'), compress_level=1)
    Image.fromarray((np.clip(rel, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(dossier, nom + '_n.png'), compress_level=1)


def rocher_sculpte(bag, nom, fiche, dossier, graine=1, pas=0.012, triangles=14000, cote=4096):
    """Tout d'une traite : sculpte, déplie, peint « nom » dans dossier et pose la pierre dans le sac. Rend le volume."""
    from chantier import tangents
    vol = sculpter(fiche, pas, graine)
    v, f = peau(vol, triangles)
    v, f, uv, n = deplier(v, f, cote)
    t = tangents(v, f, uv, n)
    col, rel = peindre(vol, v, f, uv, n, t, cote, fiche.get('teintes'), fiche.get('reglages'), fiche.get('veines', ()))
    ecrire(dossier, nom, col, rel)
    bag.add(nom, v, f, uv, (1.0, 1.0, 1.0), n)
    return vol
