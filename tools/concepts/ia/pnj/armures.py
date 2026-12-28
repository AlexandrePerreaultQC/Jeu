"""Pièces d'armure : ce qui est tourné (casques, bassinets), moulé sur le corps (plastrons,
canons, grèves), articulé (solerets, gantelets) et la maille. Une pièce est peinte d'après son
bord (Texels.G) : arête usée et gorge."""
import math

import numpy as np

import habits as H
import membres as C
import opus_atours as K
import opus_lib as L
from atelier import F, STEP


def tourne(bag, mat, prof, n=36, center=(0, 0, 0), sx=1.0, sz=1.0, inner=0.004, warp=None, start=0.0):
    """Pièce tournée autour d'un axe vertical : prof, liste de (rayon, hauteur) du haut vers le bas,
    dehors ; inner : épaisseur (0 : pas de dedans). warp(a, r, y) -> (écart, montée). Rend la nappe
    du dehors et ses normales."""
    c = np.asarray(center, float)
    R = np.array([q[0] for q in prof], float)
    Y = np.array([q[1] for q in prof], float)
    a = start + np.arange(n) / n * math.tau

    def shell(r_, y_, off):
        out = np.zeros((len(r_), n, 3))
        for i in range(len(r_)):
            for j, b in enumerate(a):
                dr, dy = warp(b, r_[i], y_[i]) if warp else (0.0, 0.0)
                r = max(r_[i] + dr * min(1.0, r_[i] / 0.03) - off, 0.0004)
                out[i, j] = c + (r * sx * math.sin(b), y_[i] + dy, -r * sz * math.cos(b))
        return out
    P = shell(R, Y, 0.0)
    S = np.concatenate([[0], np.cumsum(np.hypot(np.diff(R), np.diff(Y)))])
    top = 1e9 if R[0] < 0.004 else 0.0
    D = 1 + np.minimum(S + top, S[-1] - S)
    rows, s_, d_ = P, S, D
    if inner:
        # le dedans suit le dehors, un peu plus petit et plus bas
        t = np.gradient(np.stack([R, Y], 1), axis=0)
        nr, ny = -t[:, 1], t[:, 0]
        k = np.hypot(nr, ny) + 1e-9
        nr, ny = nr / k, ny / k
        I = shell(np.maximum(R - inner * np.abs(nr), 0.0004), Y - inner * ny * np.sign(nr + 1e-9), 0.0)[::-1]
        rows = np.concatenate([P, I])
        s_ = np.concatenate([S, S[-1] + inner + (S[-1] - S[::-1])])
        d_ = np.concatenate([D, np.full(len(S), 3.0)])
    ring = math.tau * float(np.mean(R)) * (sx + sz) / 2
    bag.grid(mat, rows, s_, np.linspace(0, ring, n + 1), closed=True, grads=np.repeat(d_, n))
    N = L.unit(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)))
    return P, N


def rayon(field, origin, way, lift=0.0, far=0.25):
    """Point de la surface vu de dehors dans la direction way depuis un axe intérieur."""
    o, w = np.asarray(origin, float), L.unit(way)
    p = field.cast(o + w * far, -w)
    if p is None:
        p = o + w * 0.03
    return np.asarray(p, float) + w * lift


def ecrevisse(bag, mat, field, axis, spread_, half, n, lift=0.004, lap=0.35, cols=9, thick=0.0035, rim=0.0024, rim_mat=None, up=(0, 1, 0), bulge=0.003, taper=None, step=0.0, keel=0.0):
    """Lames articulées le long d'un axe intérieur (soleret, dos de la main) : axis, points de
    l'axe ; spread_ : demi-angle couvert autour de up ; half : non utilisé si le volume répond.
    Chaque lame recouvre la suivante. taper(u) : demi-angle relatif le long de l'axe."""
    A_ = L.spline(axis, 40)
    s = L.arc_length(A_)
    long = s[-1] / (n * (1 - lap) + lap)
    out = []
    up = np.asarray(up, float)
    for k in range(n):
        s0 = k * long * (1 - lap)
        rows = []
        for q, extra in ((0.0, -0.0008), (0.55, bulge), (1.0, bulge * 0.7)):
            d = min(s0 + long * q, s[-1])
            c = np.array([np.interp(d, s, A_[:, i]) for i in range(3)])
            t = L.unit(np.array([np.interp(min(d + 0.01, s[-1]), s, A_[:, i]) - np.interp(max(d - 0.01, 0), s, A_[:, i]) for i in range(3)]))
            u = L.unit(up - t * (up @ t))
            b = np.cross(t, u)
            half_ = spread_ * (taper(d / s[-1]) if taper else 1.0)
            rows.append([rayon(field, c, u * math.cos(v * half_) + b * math.sin(v * half_), lift + extra + step * (n - k) + keel * math.exp(-(v / 0.12) ** 2)) for v in np.linspace(-1, 1, cols)])
        G = np.array(rows)
        N = H.coque(bag, mat, G, thick, _away(G, A_))
        if rim:
            L.tube(bag, rim_mat or mat, G[-1], rim, 5, up=N[-1])
        out.append((G, N))
    return out


def _away(G, axis):
    c = np.asarray(axis, float)
    N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    if (N * (G - c.mean(0))).sum() < 0:
        N = -N
    return N


# --- Moulé sur le tronc ----------------------------------------------------------------

def plastron(tronc, step=0.0027, offset=0.006, thick=0.006, waist=0.985, neck=0.100, arm=0.108, low_neck=0.0, keel=0.006, rim=0.0032, relief=None, name='plastron', mat='metal_plaque', tris=3600, lo=None, hi=None, extra=None, weight=None, bombe=0.010):
    """Cuirasse (plastron et dossière d'un tenant) : encolure, emmanchures et taille à bord roulé,
    arête au milieu du devant. extra(points) : autre borne, en mètres (> 0 : dedans). Rend
    (objet, volume, distance au bord)."""
    lo = lo or (-0.270, waist - 0.050, -0.270)
    hi = hi or (0.270, 1.560, 0.250)
    base = H.reprise(tronc, lo, hi, step, offset)
    if bombe:   # une plaque passe au-dessus du creux de la poitrine
        base.ell((0, 1.170, -0.052), (0.186, 0.180, 0.112 + bombe), 0.05)
        base.ell((0, 1.240, 0.050), (0.190, 0.180, 0.110), 0.05)

    def inside(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        d = y - waist
        hole = np.maximum(np.hypot(y - 1.372, z * 0.92) - arm, 0.176 - np.abs(x))      # emmanchures
        hole = np.minimum(hole, 0.226 - np.abs(x) + np.maximum(1.385 - y, 0) * 1.2)
        d = np.minimum(d, hole)
        hole = np.sqrt((x / neck) ** 2 + ((y - 1.475) / (0.105 + np.where(z < 0, low_neck, 0.015))) ** 2 + ((z + 0.015) / 0.160) ** 2)
        d = np.minimum(d, (hole - 1) * 0.120)                                                # encolure en ovale
        return np.minimum(d, extra(p)) if extra else d

    def work(p, n):
        d = inside(p)
        h = rim * L.step(0.011, 0.007, d) * L.step(-0.001, 0.002, d) + 0.0016 * L.step(0.016, 0.019, d)
        h = h + keel * np.exp(-(p[:, 0] / 0.030) ** 2) * L.step(0.02, -0.03, p[:, 2]) * L.step(waist + 0.01, waist + 0.12, p[:, 1])
        return h + (relief(p, n) if relief else 0)
    return H.couche(base, lambda p: inside(p) / 0.0035, thick, name, mat, tris, work, weight=weight) + (inside,)


def col_maille(p, field, name='maille_col', mat='maille_corps', low=1.335, wide=0.150, thick=0.0065, tris=1500, piece='torse', point=0.03):
    """Collet de mailles moulé sur le vêtement : monte sur le cou, descend en pointe devant."""
    def where(q):
        r = np.hypot(q[:, 0], (q[:, 2] - 0.012) * 1.10)
        y = q[:, 1] - low + point * np.clip(1 - np.abs(q[:, 0]) / 0.10, 0, 1) * (q[:, 2] < 0)
        return (np.minimum(y, wide - r + np.maximum(q[:, 1] - 1.42, 0)) / 0.004).astype(F)
    lo, hi = (-0.24, low - point - 0.02, -0.22), (0.24, 1.56, 0.22)
    ob, f = H.couche(field, where, thick, name, mat, tris, lambda q, n: 0.0016 * L.fbm(q, 16, 2, 7), lo=lo, hi=hi)
    L.cull(ob, lambda q: q[:, 1] < low - point - 0.015)
    p.put(piece, ob)
    return ob, f


def bassinet_mail(bag, mat, y0=1.560, y1=1.395, r0=(0.108, 0.118), r1=(0.190, 0.150), center=(0.0, 0.010), rows=7, n=40, wave=0.004, dip=0.02, thick=0.004, seed=3):
    """Camail : jupe de mailles du bord du casque aux épaules, un peu ondulée ; dip : pointe devant."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 3)

    def shell(off):
        G = np.zeros((rows, n, 3))
        for i, t in enumerate(np.linspace(0, 1, rows)):
            for j in range(n):
                a = j / n * math.tau
                k = 0.18 * t + 0.82 * t ** 1.8
                w = wave * t * (math.sin(7 * a + ph[0]) + 0.6 * math.sin(11 * a + ph[1]))
                rx, rz = r0[0] + (r1[0] - r0[0]) * k + w - off, r0[1] + (r1[1] - r0[1]) * k + w - off
                y = y0 + (y1 - y0) * t - dip * t * max(math.cos(a), 0) ** 2 * 0.8 - dip * 0.4 * t * max(-math.cos(a), 0)
                G[i, j] = (center[0] + rx * math.sin(a), y, center[1] - rz * math.cos(a))
        return G
    P, I = shell(0.0), shell(thick)
    rows_ = np.concatenate([P, I[::-1]])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    s_ = np.concatenate([S, S[-1] + thick + S[-1] - S[::-1]])
    ring = float(np.linalg.norm(P[-2] - np.roll(P[-2], 1, 0), axis=1).sum())
    bag.grid(mat, rows_, s_, np.linspace(0, ring, n + 1), closed=True, grads=np.repeat(np.concatenate([1 + (S[-1] - S), np.full(rows, 3.0)]), n))
    return P


# --- Bras et mains ------------------------------------------------------------------------

def coudiere(bag, mat, r=0.066, rim=0.0034, rim_mat=None, wing=0.012, out=(0.62, 0.0, 0.78), stud=None, at=(0, 0, 0.004)):
    """Cubitière : calotte au coude avec une aile dehors et deux lames."""
    G, N = H.epauliere(bag, mat, at, (r, r * 1.02, r), out, (1.02, 1.30), 6, 11, 0.004, rim, rim_mat, point=0.16, ridge=0.05)
    for sign in (-1, 1):
        g = []
        for q, e in ((0.0, 0.0), (1.0, 0.0)):
            a = sign * (0.86 + 0.42 * q)
            row = []
            ax = L.unit(out)
            side = np.cross(ax, [0, 1, 0])
            for b in np.linspace(-1.12, 1.12, 9):
                d = ax * math.cos(a) * math.cos(b) + np.array([0, 1, 0]) * math.sin(a) + side * math.sin(b) * math.cos(a)
                row.append(np.asarray(at) + d * r * (0.985 - 0.02 * q))
            g.append(row)
        g = np.array(g if sign > 0 else g)
        H.coque(bag, mat, g, 0.003, L.unit(g - np.asarray(at)))
    if stud:
        K.dome(bag, stud, G[3, 5] + N[3, 5] * 0.0, N[3, 5], 0.010, 0.6, 8, 2)
    return G, N


def genouillere(bag, mat, r=0.076, rim=0.0036, rim_mat=None, at=(0, 0.004, -0.004), out=(0.10, 0.0, -1.0), stud=None, wing=True):
    """Genouillère : calotte devant le genou, aile vers le dehors, lames dessus et dessous."""
    G, N = H.epauliere(bag, mat, at, (r, r * 1.05, r), out, (0.95, 1.30), 6, 11, 0.004, rim, rim_mat, point=0.10, ridge=0.07)
    ax = L.unit(out)
    side = np.cross(ax, [0, 1, 0])
    for sign in (-1, 1):
        for k in range(2):
            g = []
            for q in (0.0, 1.0):
                a = sign * (0.78 + 0.26 * k + 0.32 * q)
                g.append([np.asarray(at) + (ax * math.cos(a) * math.cos(b) + np.array([0, 1, 0]) * math.sin(a) + side * math.sin(b) * math.cos(a)) * r * (0.99 - 0.012 * k) for b in np.linspace(-1.12, 1.12, 9)])
            g = np.array(g)
            N2 = H.coque(bag, mat, g, 0.003, L.unit(g - np.asarray(at)))
            L.tube(bag, rim_mat or mat, g[1], 0.0022, 4, up=N2[1])
    if stud:
        K.dome(bag, stud, G[3, 5], N[3, 5], 0.011, 0.6, 8, 2)
    return G, N


def canon(bag, mat, field, ys=(-0.050, -0.090, -0.150, -0.188), lift=0.006, rim_mat=None, rim=0.0034, center=(0, -0.012), n=18, flare=0.0, strap=None, buckle=None, bands=()):
    """Canon d'avant-bras (ou grève) : plaque fermée, sangles et boucles derrière."""
    top = len(ys) - 1
    G = H.fut(bag, mat, field, ys, n, lambda k, a: lift + flare * (1 - k / top) ** 2 + 0.002 * math.sin(math.pi * k / top), center, 0.004, rim, rim_mat)
    for y in bands:
        P = np.array([H._around(field, y, b, center, lift + 0.003) for b in np.arange(n) / n * math.tau])
        K.closed_tube(bag, rim_mat or mat, P, rim * 0.8, 5, L.unit(P - P.mean(0)))
    return G


def gantelet(p, side, field, marks, mat='metal_gant', rim_mat=None, gros=1.0, spikes=None, doigts=True):
    """Lames sur le dos d'un poing ganté et sur les doigts, jointures en pointe."""
    bag = L.Kitbag()
    e = 0.0030
    xs = (-0.092, -0.074, -0.056, -0.038, -0.018)
    for k in range(3):   # dos de la main
        rows = []
        for q in (0.0, 0.6, 1.0):
            x = xs[k] + (xs[k + 1] - xs[k]) * q * 1.35
            row = []
            for z in np.linspace(-0.047, 0.047, 7) * gros:
                hit = field.cast((x, 0.12, z), (0, -1, 0))
                y = hit[1] if hit is not None else 0.0
                edge = (abs(z) / (0.047 * gros)) ** 4
                row.append((x, y + e + 0.0010 * (3 - k) + 0.0015 * math.sin(math.pi * q) - 0.007 * edge, z))
            rows.append(row)
        G = np.array(rows)
        N = H.coque(bag, mat, G, 0.003, L.unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))))
        L.tube(bag, rim_mat or mat, G[-1], 0.0019, 4, up=N[-1])
    r = marks['r']
    for k, joint in enumerate(marks['jointures']):   # jointures
        K.dome(bag, spikes or mat, np.asarray(joint) + (0.002, r * 0.62, 0), (0.25, 1, 0), r * 1.06, 0.85 if not spikes else 1.1, 8, 2)
    if doigts:
        for phal in marks['phalanges']:
            for a, b in ((0, 1), (1, 2)):
                p0, p1 = np.asarray(phal[a], float), np.asarray(phal[b], float)
                m = (p0 + p1) / 2
                out_ = L.unit(np.array([m[0], m[1], 0]))
                t = L.unit(p1 - p0)
                g = []
                for q in (-0.46, 0.0, 0.46):
                    c = m + t * np.linalg.norm(p1 - p0) * q
                    g.append([c + (out_ * math.cos(v) + np.array([0, 0, 1.0]) * math.sin(v)) * r * (1.24 + 0.05 * math.cos(q * 3)) for v in np.linspace(-1.05, 1.05, 5)])
                g = np.array(g)
                H.coque(bag, mat, g, 0.0022, L.unit(g - (m - out_ * 0.004)))
    p.bag('poing_' + side, bag, 40)


# --- Jambes ----------------------------------------------------------------------------------

def soleret(bag, mat, foot, n=6, rim_mat=None, long=1.0):
    """Lames sur le dessus du pied, du cou-de-pied aux orteils (repère du genou). La première part devant
    la jambe : plus haut, elle suivrait le pied à travers la grève à chaque pas."""
    axis = [(0.0, -0.388, -0.058 * long), (0.002, -0.389, -0.102 * long), (0.003, -0.392, -0.150 * long), (0.002, -0.394, -0.196 * long)]
    ecrevisse(bag, mat, foot, axis, 1.32, 0.05, n, 0.0035, 0.34, 9, 0.003, 0.0020, rim_mat, step=0.0005, keel=0.0015)
    P = [rayon(foot, (0.003, -0.392, -0.180 * long), (math.sin(a), 0.10, -math.cos(a)), 0.004) for a in np.linspace(-1.2, 1.2, 9)]
    top = [rayon(foot, (0.003, -0.392, -0.180 * long), (math.sin(a) * 0.8, 0.9, -math.cos(a)), 0.004) for a in np.linspace(-1.2, 1.2, 9)]
    G = np.array([top, P])
    H.coque(bag, mat, G, 0.003, L.unit(G - np.array([0.003, -0.400, -0.170 * long])))


def greve(bag, mat, shin, ys=(-0.052, -0.100, -0.180, -0.262, -0.300), lift=0.007, rim_mat=None, n=18, keel=0.006, rim=0.0034):
    """Grève : tibia de métal à arête, un peu plus large au mollet."""
    top = len(ys) - 1
    G = H.fut(bag, mat, shin, ys, n, lambda k, a: lift + keel * math.exp(-((min(a, math.tau - a)) / 0.28) ** 2) + 0.0015 * math.sin(math.pi * k / top), (0, 0.010), 0.004, rim, rim_mat)
    return G


def cuissot(bag, mat, thigh, ys=(-0.150, -0.215, -0.290, -0.345), lift=0.007, rim_mat=None, n=18, keel=0.005, rim=0.0034):
    top = len(ys) - 1
    return H.fut(bag, mat, thigh, ys, n, lambda k, a: lift + keel * math.exp(-((min(a, math.tau - a)) / 0.30) ** 2) + 0.0015 * math.sin(math.pi * k / top), (0, 0.0), 0.004, rim, rim_mat)


# --- Épaules, mailles et objets de fer ----------------------------------------------------------

def spaliere(bag, mat, arm, radii=(0.118, 0.108, 0.120), center=(0.004, 0.004, 0.0), out=(0.86, 0.52, 0.0), lames=2, rim=0.0042, rim_mat=None, rivet=None, point=0.0, ridge=0.0, swell=None, high=0.052, lift=0.012, thick=0.005, spread_=(1.12, 1.35)):
    """Épaulière : calotte et lames qui descendent sur le bras (repère de l'épaule, côté droit)."""
    G, N = H.epauliere(bag, mat, center, radii, out, spread_, 7, 13, thick, rim, rim_mat, point=point, ridge=ridge, swell=swell)
    for k in range(lames):
        top = -0.012 - (high - 0.012) * k
        angles = np.linspace(math.pi / 2 - 1.62, math.pi / 2 + 1.62, 13)
        g = H.grille(arm, [top, top - high * 0.55, top - high], angles, lift + 0.006 * (lames - k), (0, 0), lambda i, a: (0.0, 0.004, 0.003)[i])
        e = np.clip((np.abs(angles - math.pi / 2) / 1.62 - 0.45) / 0.55, 0, 1) ** 1.6      # vers l'aisselle : en pointe
        mid = g[0] * 0.72 + g[2] * 0.28
        g = g + (mid[None] - g) * (e * 0.86)[None, :, None] + np.array([0, 0.012, 0]) * e[None, :, None]
        n = H.coque(bag, mat, g, 0.004, L.unit(g * np.array([1, 0.0, 1])))
        L.tube(bag, rim_mat or mat, g[-1], rim * 0.8, 5, up=n[-1])
        if rivet:
            for j in (2, 6, 10):
                K.dome(bag, rivet, g[0, j] * 0.6 + g[1, j] * 0.4, n[0, j], 0.0055, 0.6, 6, 1)
    if rivet:
        for i, j in ((1, 2), (1, 6), (1, 10)):
            K.dome(bag, rivet, G[i, j], N[i, j], 0.0070, 0.6, 6, 1)
    return G, N


def coiffe(v, name='maille_coiffe', mat='maille_tete', thick=0.0070, wide=0.0560, tall=0.0800, middle=-0.0200, tris=2200, low=None):
    """Coiffe de mailles (ou bonnet) qui laisse le visage à l'air, moulée sur la tête."""
    o, s = np.asarray(v.hd.o, F), F(v.t['echelle'])

    def where(p):
        x, y, f = (p[:, 0] - o[0]) / s, (p[:, 1] - o[1]) / s, -(p[:, 2] - o[2]) / s
        r = np.sqrt((x / wide) ** 2 + ((y - middle) / tall) ** 2) - 1
        d = np.where(f > 0.0, r * 0.062, 0.03)
        return (np.maximum(d, (0.012 - f)) / 0.0035).astype(F)

    def drape(p, n):
        return 0.0022 * L.fbm(p, 20, 2, 5) + 0.0050 * L.step(0.012, 0.0, where(p) * 0.0035 - 0.002)
    ob, f = H.couche(v.f, where, thick, name, mat, tris, drape)
    if low:
        L.cull(ob, lambda q: q[:, 1] < low)
    return ob, f


def clef(bag, mat, top, way=(0, -1, 0), side=(1, 0, 0), size=0.16, r=0.0058, teeth=3):
    """Grosse clef qui pend : anneau, tige et panneton."""
    t, d = np.asarray(top, float), L.unit(way)
    s = np.asarray(side, float)
    s = L.unit(s - d * (s @ d))
    n = np.cross(d, s)
    ring = size * 0.16
    c = t + d * ring
    K.closed_tube(bag, mat, [c + (d * math.cos(a) * 1.05 + s * math.sin(a) * 0.95) * ring for a in np.arange(14) / 14 * math.tau], r * 0.85, 5, n)
    a, b = c + d * ring, t + d * size
    L.tube(bag, mat, [a - d * 0.004, a + d * 0.012, a + d * 0.016, b - d * 0.004, b], [r * 1.5, r * 1.6, r, r, r * 0.8], 7)
    for k in range(teeth):
        q = b - d * (0.010 + k * size * 0.075)
        w = size * (0.17 if k != 1 else 0.13)
        P = np.array([[q + s * r * 0.4 + d * size * 0.030, q + s * w + d * size * 0.030], [q + s * r * 0.4 - d * size * 0.030, q + s * w - d * size * 0.030]])
        H.coque(bag, mat, P + n * r * 0.55, r * 1.1, n)
    return b


def lame_epee(name, mat, half=0.052, y0=0.105, y1=1.150, tip=0.16, thick=0.011, fuller=0.55, tris=900, curve=None, edge=None, step=0.0030, notch=None, rows_=26, marks=()):
    """Lame droite (ou courbée) debout, tranchant en x : arête, gorge, pointe. curve(y) -> x ;
    edge(y) -> demi-largeur relative ; marks : hauteurs à relever en plus. Rend l'objet."""
    ys = np.unique(np.round(np.concatenate([np.linspace(y0, y1, rows_), np.asarray(marks, float)]), 4))
    bag = L.Kitbag()
    rows = []
    for y in ys:
        t = (y - y0) / (y1 - y0)
        end = (y1 - y) / tip
        w = half * (min(1.0, end) ** 0.75 if end < 1 else 1.0) * (edge(y) if edge else 1.0 - 0.12 * t)
        w = max(w, 0.0009)
        h = thick * (1 - 0.45 * t) * (0.55 + 0.45 * min(1.0, end * 1.4))
        cx = curve(y) if curve else 0.0
        g = fuller * w * 0.45
        ring = [(-w, 0), (-w * 0.78, 0.42 * h), (-g, h), (0, h * (0.62 if t < 0.72 else 0.90)), (g, h), (w * 0.78, 0.42 * h), (w, 0), (w * 0.78, -0.42 * h), (g, -h), (0, -h * (0.62 if t < 0.72 else 0.90)), (-g, -h), (-w * 0.78, -0.42 * h)]
        rows.append([(cx + a, y, b) for a, b in ring])
    P = np.array(rows)
    S = ys - y0
    m = P.shape[1]
    across = np.concatenate([[0], np.cumsum([0.24, 0.53, 0.25, 0.25, 0.53, 0.24, 0.24, 0.53, 0.25, 0.25, 0.53, 0.24])]) * half
    place = np.array([0.999, 0.78, 0.25, 0, 0.25, 0.78, 0.999, 0.78, 0.25, 0, 0.25, 0.78])
    bag.grid(mat, P, S, across, closed=True, caps=True, grads=np.tile(place, len(ys)))
    return bag.objects(name, 24)[0]


def poignee(bag, mat, y0=-0.200, y1=0.090, r=0.0150, turns=11, sides=8, wrap=0.0014):
    """Fusée ligaturée, un peu renflée au milieu."""
    n = turns * 2 + 1
    ys = np.linspace(y0, y1, n)
    rr = [r * (1 + 0.10 * math.sin(math.pi * (y - y0) / (y1 - y0))) + (wrap if k % 2 else -wrap * 0.4) for k, y in enumerate(ys)]
    L.tube(bag, mat, [(0, y, 0) for y in ys], rr, sides, flat=0.82, up=(1, 0, 0))


def cercle(bag, mat, loop, wide, thick=0.005, across=None, rivets=0, rivet_mat=None):
    """Cerclage de fer plat autour d'une poutre ou d'un baquet : loop, contour fermé (n, 3) posé sur
    la pièce ; across : sens de la largeur (par défaut, l'axe du contour)."""
    P = np.asarray(loop, float)
    c = P.mean(0)
    if across is None:
        across = np.cross(P - c, np.roll(P, -1, 0) - c).sum(0)
    w = L.unit(np.asarray(across, float))
    out = L.unit((P - c) - ((P - c) @ w)[:, None] * w)
    P, out = np.concatenate([P, P[:1]]), np.concatenate([out, out[:1]])
    G = np.stack([P - w * wide / 2, P, P + w * wide / 2])
    N = np.stack([out] * 3)
    H.coque(bag, mat, G + N * thick * 0.5, thick, N)
    for k in range(rivets):
        i = int((k + 0.5) / rivets * (len(P) - 1))
        K.dome(bag, rivet_mat or mat, P[i] + out[i] * thick, out[i], min(0.007, wide * 0.24), 0.55, 7, 1)


def bande(bag, mat, P, up, width, thick=0.004, lift=0.0):
    """Plate-bande de métal ou de cuir le long d'une ligne (P, normales up), sans volume dessous."""
    P, U = np.asarray(P, float), L.unit(np.broadcast_to(np.asarray(up, float), np.shape(P)))
    T = L.unit(np.gradient(P, axis=0))
    B_ = np.cross(U, T)
    G = np.stack([P + B_ * width * v + U * (lift + thick * (1.0 - 0.35 * (abs(v) > 0.4))) for v in (-0.5, -0.36, 0.0, 0.36, 0.5)], 1)
    return H.coque(bag, mat, G, thick, np.repeat(U[:, None], 5, 1))


def lisiere(field, inside, center, n=34, axis='y', lift=0.0, push=0.0, smooth=1, level=0.0030, step=0.0025, far=0.34):
    """Contour (fermé) où inside passe de < 0 à > 0 autour d'un trou : encolure (axis 'y') ou
    emmanchure (axis 'x' ; push : décalage de x vers le corps par mètre). On marche sous la plaque,
    du milieu du trou vers son bord, puis on remonte sur l'arête. Rend (points, normales)."""
    low = getattr(field, 'dessous', field)
    c = np.asarray(center, float)
    a = np.arange(n) / n * math.tau
    if axis == 'y':
        way = np.stack([np.sin(a), a * 0, -np.cos(a)], 1)
        P = np.array([rayon(low, c, w, 0.0) for w in way])
    else:
        way = np.stack([a * 0 - math.copysign(push, c[0]), np.sin(a), -np.cos(a)], 1)
        P = np.repeat(np.asarray(low.settle(c[None], 0.0), float), n, 0)
    done = np.zeros(n, bool)
    for _ in range(int(far / step)):
        N = low.normal(P.astype(F), 0.008).astype(float)
        t = L.unit(way - N * (way * N).sum(1, keepdims=True))
        q = np.asarray(low.settle(P + t * step, 0.0), float)
        P[~done] = q[~done]
        done |= np.asarray(inside(P.astype(F)), float) > level
        if done.all():
            break
    P = np.asarray(low.settle(K.smooth_line(P, smooth, True), 0.0), float)
    N = L.unit(K.smooth_line(low.normal(P.astype(F), 0.012).astype(float), 1, True))
    high = np.linspace(0, 0.040, 33)[:, None, None]      # hauteur de la plaque au-dessus de ce point
    v = np.asarray(field.value((P[None] + N[None] * high).reshape(-1, 3).astype(F)), float).reshape(33, len(P))
    top = np.array([high[np.nonzero(v[:, j] > 0)[0][0], 0, 0] if (v[:, j] > 0).any() else 0.0 for j in range(len(P))])
    top = (np.roll(top, 1) + top * 2 + np.roll(top, -1)) / 4
    return P + N * (top + lift)[:, None], N


def ourler(bag, mat, field, inside, waist=None, neck=True, arms=True, r=0.0050, lift=-0.0010, sides=5, neck_at=(0, 1.535, 0.005), arm_at=(0.285, 1.368, 0.0)):
    """Joncs de métal le long de l'encolure, des emmanchures et de la taille d'une cuirasse."""
    if neck:
        P, N = lisiere(field, inside, neck_at, 38, lift=lift)
        K.closed_tube(bag, mat, P, r, sides, N)
    if arms:
        for side in (-1, 1):
            P, N = lisiere(field, inside, (side * arm_at[0], arm_at[1], arm_at[2]), 30, 'x', lift, 0.55)
            K.closed_tube(bag, mat, P, r, sides, N)
    if waist:
        P = K.ring(field, waist, 40)
        P = field.settle(P, lift)
        K.closed_tube(bag, mat, P, r, sides, field.normal(P, 0.012).astype(float))


def ecu(bag, mat, shape, tops=(0.375, -0.450), bulge=0.055, thick=0.016, rows=15, cols=11, rim=0.0085, rim_mat=None, wide=0.335, keel=0.0):
    """Bouclier vu de face (vers -z), bombé : shape(y) -> demi-largeur. Peindre d'après t.P (x, y)."""
    ys = np.linspace(0, 1, rows)
    ys = tops[0] + (tops[1] - tops[0]) * ys
    v = np.linspace(-1, 1, cols)
    G = np.array([[(x * max(shape(y), 0.004), y, -bulge * (1 - (x * shape(y) / wide) ** 2) - keel * max(0, 1 - abs(x * shape(y)) / 0.06)) for x in v] for y in ys])
    N = L.unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
    N = np.where(N[..., 2:] > 0, -N, N)
    H.coque(bag, mat, G, thick, N)
    if rim:
        H.jonc(bag, rim_mat or mat, G, N, rim, 7, -thick * 0.45)
    # sangles et poignée du revers
    for x in (-0.09, 0.09):
        L.tube(bag, 'cuir_enarme', [(x, 0.10, 0.004 - bulge + thick), (x * 1.05, 0.03, 0.052), (x, -0.06, 0.004 - bulge + thick)], 0.010, 6, n=9, flat=0.5)
    return G, N


def heater(y, half=0.335, top=0.375, low=-0.450, square=0.05):
    """Demi-largeur d'un écu : droit en haut, pointe en bas."""
    k = np.clip((square - y) / (square - low), 0, 1)
    return half * (1 - k ** 2.1) ** 0.86 if k < 1 else 0.0


def flamme(bag, mat, base, high, wide, seed=1, lean=(0, 0, 0), sides=6):
    """Langue de feu qui ondule (tuile teintes.flamme_tile)."""
    rnd = np.random.default_rng(seed)
    ph, amp = rnd.uniform(0, 6), wide * 0.55
    t = np.linspace(0, 1, 8)
    b = np.asarray(base, float)
    P = np.array([b + np.array([math.sin(ph + q * 4.2) * amp * q, high * q, math.cos(ph * 1.7 + q * 3.6) * amp * q]) + np.asarray(lean) * q ** 2 for q in t])
    r = wide / 2 * np.interp(t, [0, 0.16, 0.38, 0.70, 1.0], [0.62, 1.0, 0.86, 0.42, 0.02])
    L.tube(bag, mat, P, r, sides, flat=0.72, unit=True)


def rond(bag, mat, r=0.33, dome_=0.17, thick=0.016, rim=0.011, rim_mat=None, boss=None, rows=8, cols=28):
    """Bouclier rond bombé (vers -z), à peindre d'après t.P (x, y) ; boss : matière de l'umbo."""
    t = np.linspace(0.02, 1, rows)
    a = np.arange(cols) / cols * math.tau
    z = lambda q: -r * dome_ * (1 - q ** 2)
    P = np.array([[(r * q * math.sin(b), r * q * math.cos(b), z(q)) for b in a] for q in t])
    I = P[::-1] + (0, 0, thick)
    S = np.concatenate([t * r, 2 * r - t[::-1] * r + thick])
    bag.grid(mat, np.concatenate([P, I]), S, np.linspace(0, math.tau * r, cols + 1), closed=True)
    if rim:
        K.closed_tube(bag, rim_mat or mat, [(r * math.sin(b), r * math.cos(b), thick * 0.5) for b in a], rim, 6, [(math.sin(b), math.cos(b), 0) for b in a])
    if boss:
        K.dome(bag, boss, (0, 0, z(0) + 0.004), (0, 0, -1), 0.082, 0.62, 16, 4)
        for b in np.arange(8) / 8 * math.tau:
            K.dome(bag, boss, (0.094 * math.sin(b), 0.094 * math.cos(b), z(0.28) - 0.001), (0, 0, -1), 0.0075, 0.7, 6, 1)
    for x in (-0.08, 0.08):
        L.tube(bag, 'cuir_enarme', [(x, 0.10, z(0.4) + thick), (x * 1.05, 0.03, 0.050), (x, -0.06, z(0.4) + thick)], 0.010, 6, n=9, flat=0.5)


def hampe(bag, mat, y0=-0.80, y1=1.62, r=0.0165, n=15, wobble=0.004, seed=1, sides=8, taper=0.88):
    """Hampe de bois à peine tordue (lance), debout."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 2)
    t = np.linspace(0, 1, n)
    P = [(wobble * math.sin(3 * q + ph[0]) * (1 if abs(y0 + (y1 - y0) * q) > 0.15 else 0.3), y0 + (y1 - y0) * q, wobble * math.sin(4 * q + ph[1]) * 0.6) for q in t]
    L.tube(bag, mat, P, [r * (1 + (taper - 1) * q) * (1 + 0.03 * math.sin(q * 40)) for q in t], sides)
    return np.array(P)


def fer_lance(name, mat, y0=1.60, y1=2.00, half=0.040, thick=0.011, neck=0.30, tris=0):
    """Fer de lance en feuille, à nervure, avec sa douille : rend (objets)."""
    bag = L.Kitbag()
    rows, S, place = [], [], []
    ys = np.linspace(y0, y1, 15)
    for y in ys:
        t = (y - y0) / (y1 - y0)
        w = half * (math.sin(math.pi * min(t * 0.86 + 0.14, 1.0)) ** 0.72 if t < 0.999 else 0.02)
        h = thick * (1 - 0.6 * t)
        rows.append([(-w, y, 0), (-w * 0.70, y, h * 0.35), (0, y, h), (w * 0.70, y, h * 0.35), (w, y, 0), (w * 0.70, y, -h * 0.35), (0, y, -h), (-w * 0.70, y, -h * 0.35)])
    across = np.arange(9) * half * 0.5
    bag.grid(mat, np.array(rows), ys - y0, across, closed=True, caps=True, grads=np.tile([0.999, 0.78, 0.0, 0.78, 0.999, 0.78, 0.0, 0.78], len(ys)))
    blade = bag.objects(name, 24)
    L.tube(bag, mat.replace('lame', 'douille') if 'lame' in mat else mat, [(0, y0 - 0.115, 0), (0, y0 - 0.105, 0), (0, y0 - 0.02, 0), (0, y0 + 0.030, 0)], [0.0215, 0.0215, 0.0185, 0.0125], 10)
    return blade + bag.objects(name + '_douille', 40)
