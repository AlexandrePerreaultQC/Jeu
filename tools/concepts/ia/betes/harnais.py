"""Harnais des montures : draps et plaques posés sur le corps, selles, étriers, sangles, brides, rênes,
et les motifs qui les décorent. Toutes les mesures passent par q (monture.Cotes) : mètres du cheval de
référence. Les pièces suivent le volume du corps : rien ne flotte et rien ne s'enfonce."""
import math

import numpy as np

import atelier as At
from atelier import F, L, T, vol
import opus_atours as K
import opus_matieres as M
import parures as R
import visages


# --- Formes planes (distances signées, négatives dedans) --------------------------------------

def boite(a, b, ha, hb, r=.03):
    x, y = np.abs(a) - (ha - r), np.abs(b) - (hb - r)
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r


def polygone(a, b, pts):
    """Distance signée à un polygone fermé ; pts : [(a, b)...]."""
    a, b = np.broadcast_arrays(np.asarray(a, F), np.asarray(b, F))
    pts = np.asarray(pts, F)
    best, inside = np.full(a.shape, 1e9, F), np.zeros(a.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, np.roll(pts, -1, 0)):
        ex, ey, wx, wy = x1 - x0, y1 - y0, a - x0, b - y0
        t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
        best = np.minimum(best, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        cross = (y0 > b) != (y1 > b)
        inside ^= cross & (a < (x1 - x0) * (b - y0) / (y1 - y0 + 1e-12) + x0)
    return np.sqrt(best) * np.where(inside, F(-1), F(1))


def lisse(pts, n=48, close=True):
    """Contour adouci d'un polygone (pour des plaques aux bords courbes)."""
    p = np.array([(x, y, 0) for x, y in pts], float)
    return L.spline(np.vstack([p, p[:1]]) if close else p, n)[:-1, :2]


# --- Draps et plaques ---------------------------------------------------------------------------

def drap(field, lo, hi, pas, inside, t0=.002, t1=.016, drop=None, fold=None, r=.004):
    """Feuille épaisse posée sur un volume : de t0 à t1 au-dessus de la peau, là où inside(X, Y, Z) < 0.
    drop : hauteur sous laquelle le tissu quitte le corps et tombe droit (nombre ou fn(Z)) ;
    fold(X, Y, Z) : plis et reliefs (m vers le dehors)."""
    f = vol((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]), pas)
    X, Y, Z = (a.astype(F) for a in np.meshgrid(*f.ax, indexing='ij'))
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    if drop is not None:
        P[:, 1] = np.maximum(P[:, 1], (drop(Z) if callable(drop) else np.full(X.shape, drop, F)).ravel())
    d = field.value(P).reshape(X.shape)
    if fold is not None:
        d = d - fold(X, Y, Z)
    sheet = np.maximum(d - F(t1), F(t0) - d) + F(r)
    edge = inside(X, Y, Z) + F(r)
    f.d = (np.minimum(np.maximum(sheet, edge), 0) + np.hypot(np.maximum(sheet, 0), np.maximum(edge, 0)) - F(r)).astype(F)
    return f


def dos(field, z, x=0.0):
    """Hauteur du dos en z."""
    p = field.cast((x, 2.6, z), (0, -1, 0))
    return float(p[1])


def flanc(field, y, z, side=-1):
    """Point du flanc à la hauteur y."""
    return field.cast((side * 1.2, y, z), (-side, 0, 0))


def laniere(bag, mat, P, up, wide, thick=.006, n=0, ends=None):
    """Lanière qui passe dans le vide (rêne, étrivière, courroie). S le long (m), V en travers (m)."""
    P = L.spline(P, n) if n else np.asarray(P, float)
    T_, N, B = L.frames(P, up)
    w = np.full(len(P), wide / 2) if ends is None else wide / 2 * np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(ends)), ends)
    w = w[:, None]
    rows = np.stack([P - B * w, P - B * w * .8 + N * thick / 2, P + B * w * .8 + N * thick / 2, P + B * w, P + B * w * .8 - N * thick / 2, P - B * w * .8 - N * thick / 2], 1)
    V = np.array([-wide / 2, -wide * .4, wide * .4, wide / 2, wide * .4, -wide * .4, -wide / 2])
    bag.grid(mat, rows, L.arc_length(P), V, closed=True, caps=True)
    return P


def courroie(bag, mat, field, points, wide, thick=.005, lift=.003, n=24, closed=False, smooth=4, seed=1):
    """Lanière fine posée sur la peau : comme opus_atours.strap, en trois faces. Rend (points du
    dessus, normales, tangentes, travers)."""
    P = K.resample(np.asarray(points, float) if closed else L.spline(points, n * 3), n, closed)
    P = K.smooth_line(field.settle(P, lift), smooth, closed)
    N = L.unit(K.smooth_line(field.normal(P, .020).astype(float), 3, closed))
    P = P + N * np.maximum(lift - field.value(P), 0)[:, None]
    T_ = L.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else L.unit(np.gradient(P, axis=0))
    B = L.unit(np.cross(N, T_))
    rows = []
    for c, h in ((-1, -.004), (-.86, thick), (.86, thick), (1, -.004)):
        r = P + B * (c * wide / 2) + N * h
        if h > 0:
            r = r + N * np.clip(lift + h * .9 - field.value(r), -.004, .03)[:, None]
        rows.append(r)
    G, S = np.stack(rows, 1), L.arc_length(P)
    if closed:
        G, S = np.concatenate([G, G[:1]]), np.append(S, S[-1] + np.linalg.norm(P[0] - P[-1]))
    bag.grid(mat, G, S, np.array([-wide / 2 - thick, -wide / 2, wide / 2, wide / 2 + thick]))
    return P + N * thick, N, T_, B


def anneau(bag, mat, at, normal, r, thick=.0045, n=14, sides=5, tall=1.0, up=(0, 1, 0)):
    """Anneau de métal (mors, passant)."""
    w = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - w * (v @ w))
    u = np.cross(v, w)
    P = np.array([np.asarray(at, float) + (u * math.cos(a) + v * math.sin(a) * tall) * r for a in np.arange(n) / n * math.tau])
    K.closed_tube(bag, mat, P, thick, sides, up=w)
    return P


# --- Motifs (u : le long, v : en travers de 0 à 1) ------------------------------------------------

def tresse(u, v, period=1.0, wide=.115, count=3, high=.33):
    """Entrelacs à trois brins. Rend (brin de 0 à 1, relief de 0 à 1)."""
    on, relief = np.zeros(len(u), F), np.zeros(len(u), F)
    for k in range(count):
        a = math.tau * (u / period + k / count)
        c = .5 + high * np.sin(a)
        slope = np.sqrt(1 + (high * math.tau / period * .30 * np.cos(a)) ** 2)
        d = np.abs(v - c) / (wide * slope)
        over = .5 + .5 * np.cos(a * 2 + .6)
        rise = np.sqrt(np.clip(1 - d * d, 0, 1)) * (.55 + .45 * over)
        relief = np.maximum(relief, rise)
        on = np.maximum(on, L.step(1.02, .86, d))
    return on, relief


def dents(u, v, period=1.0):
    """Dents de scie : 1 dans le triangle."""
    t = np.abs((u / period) % 1 - .5) * 2
    return L.step(-.04, .04, 1 - t - v)


def losange(u, v, period=1.0, fat=.5):
    t = np.abs((u / period) % 1 - .5) * 2
    d = t + np.abs(v - .5) * 2
    return L.step(fat + .05, fat - .05, d)


def sapin(x, y, floors=3):
    """Sapin stylisé, debout, dans le carré [-.5, .5] x [0, 1]. Rend 0 à 1."""
    out = np.zeros(np.broadcast(x, y).shape, F)
    for k in range(floors):
        b = .16 + .24 * k
        top, wide = b + .40, .40 - .085 * k
        t = (top - y) / (top - b)
        out = np.maximum(out, L.step(.012, -.012, np.abs(x) - wide * np.clip(t, 0, 1)) * L.step(b - .012, b + .006, y) * L.step(top + .004, top - .012, y))
    return np.maximum(out, L.step(.055, .040, np.abs(x)) * L.step(-.01, .01, y) * L.step(.24, .20, y))


# --- Recettes ------------------------------------------------------------------------------------

def cuir(low=(44, 29, 21), high=(84, 56, 38), seed=7, worn=.5):
    """Cuir d'une pièce sculptée (selle, quartiers, coiffe) : grain fin, patine, arêtes polies."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        a = L.fbm(t.P, 7, 4, seed)
        c = L.mix(low, high, L.step(-.6, .7, a + .35 * L.fbm(t.P, 34, 3, seed + 1)))
        d1, d2, k = L.cells(t.P, 150, seed + 2)
        pore = L.step(.14, .0, d2 - d1) * t.fine(.0030)
        c = c * (1 - .16 * pore + .06 * (k - .5))[:, None]
        rub = L.step(20, 150, t.C1) * worn + L.step(.45, .95, t.N[:, 1]) * .22 * worn * 2 * L.step(-.2, .5, a)
        c = L.mix(c, np.minimum(high * 1.35 + 10, 255), np.clip(rub, 0, 1) * .55)
        c = L.mix(c, low * .5, L.step(-15, -150, t.C1) * .7)
        crease = L.step(.86, .97, L.ridges(t.P, 17, 2, seed + 3)) * L.step(.0, .5, L.fbm(t.P, 5, 2, seed + 5))
        return c * (1 - .22 * crease)[:, None], -.0003 * pore - .0007 * crease + .0003 * a
    return paint


def cuir_bande(b, name, low=(44, 28, 20), high=(92, 60, 39), width=.026, seed=7, stitch=.012, long=.44, thread=(116, 90, 60)):
    """Échantillon de lanière cousue ; V au milieu."""
    b.swatches[name] = T.Swatch(lambda t: M.leather(t, low, high, width=width, stitch=stitch, seed=seed, thread=thread, edge=[v * 1.15 for v in high]), long, width + .012, 1.3, wrap=True, lie='across', v0=-width / 2 - .006, over=.08)


def bois(low=(74, 50, 32), high=(130, 94, 60), seed=3, axis=0):
    return lambda t: M.timber(t, low, high, seed, axis=axis, rings=90)


def laine(t, c, size=.0042, deep=.16, seed=1):
    """Trame d'un tissu épais par-dessus des couleurs."""
    on = t.fine(size * 1.4)
    u, v = (t.P[:, 2] + t.P[:, 0] * .3) / size, t.P[:, 1] / size + t.P[:, 0] * .8 / size
    w = np.sin(u * math.pi) * np.sin(v * math.pi)
    m = L.fbm(t.P, 16, 3, seed)
    return c * (1 + deep * w * on + .12 * m)[:, None], .0004 * w * on + .0012 * m


def bordure(t, inside, bands, ground, motif=None):
    """Tissu bordé de galons : bands = [(de, à, couleur)] mesurés depuis le bord (m) ; motif : (de, à,
    fonction (u, v) -> 0 à 1, couleur, période)."""
    d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
    c = np.broadcast_to(np.asarray(ground, F), (len(t), 3)).copy() if np.ndim(ground) == 1 else ground
    wob = .0012 * L.fbm(t.P, 60, 2, 3)
    for a, b, color in bands:
        c = L.mix(c, np.asarray(color, F), L.step(a - .001, a + .001, d + wob) * L.step(b + .001, b - .001, d + wob))
    if motif:
        a, b, fn, color, period = motif
        e = .012
        g = [inside(t.P[:, 0], t.P[:, 1] + dy, t.P[:, 2] + dz) for dy, dz in ((e, 0), (-e, 0), (0, e), (0, -e))]
        flat = np.abs(g[0] - g[1]) > np.abs(g[2] - g[3])                             # bord horizontal : le motif court selon z
        u = np.where(flat, t.P[:, 2], t.P[:, 1])
        v = np.clip((d - a) / (b - a), 0, 1)
        on = (d > a) & (d < b)
        m = np.asarray(fn(u / period, v), F) * on
        c = L.mix(c, np.asarray(color, F), m)
    return c, d


def matieres(b, leather=((44, 28, 20), (92, 60, 39)), iron=((52, 50, 49), (120, 114, 106)), rust=.3, thread=(116, 90, 60)):
    """Échantillons communs : cuirs, fer, laiton, cuivre, corde, bois."""
    low, high = leather
    cuir_bande(b, 'cuir_bride', low, high, .021, stitch=0, thread=thread)
    cuir_bande(b, 'cuir_sangle', low, [v * 1.08 for v in high], .050, stitch=.015, thread=thread)
    b.swatches['metal_fer'] = R.fer(*iron, (98, 58, 34), rust, 6, .12, .05)
    b.swatches['metal_laiton'] = T.Swatch(lambda t: M.iron(t, (80, 57, 26), (142, 108, 56), (56, 42, 24), .30, 5, .5), .12, .05, 1.2, wrap=True, lie='across')
    b.swatches['metal_cuivre'] = T.Swatch(lambda t: M.iron(t, (84, 44, 27), (146, 82, 52), (58, 42, 34), .35, 8, .8), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['corde'] = R.corde((66, 52, 36), (138, 116, 82))
    b.swatches['bois_tourne'] = T.Swatch(lambda t: M.timber(t, (66, 45, 29), (118, 84, 53), 3, axis=0), .30, .10, 1.2, wrap=True, lie='across')


# --- Selle ----------------------------------------------------------------------------------------

def tapis(b, q, trunk, name, recipe, z=(-.30, .36), low=1.02, tris=900, t1=.018, r=.05, weight=None, fold=None, pas=.0066, front=0.0, inside=None):
    """Tapis de selle ; recipe(t, inside). Rend (volume, contour)."""
    zc, hz = (z[0] + z[1]) / 2, (z[1] - z[0]) / 2

    def edge(X, Y, Z):
        zz, y = Z / q.Z, (Y - q.lo) / q.Y + .80
        return boite(zz - zc - front * (1.45 - y), y - low - .60, hz, .60, r) * q.Z
    edge = inside or edge
    top = dos(trunk, -.30 * q.Z) + .06
    f = drap(trunk, (-.38 * q.X, q(0, low, 0)[1] - .03, z[0] * q.Z - .10), (.38 * q.X, top + .04, z[1] * q.Z + .06), pas, edge, .001, t1, fold=fold)
    ob = f.object(name, name, tris)
    b.put('corps', ob, lambda t: recipe(t, edge), weight)
    return f, edge


def selle(b, q, trunk, mat, recipe, tris=1500, pommel=1.0, cantle=1.0, wide=1.0, z=0.0, lift=.0, weight=None):
    """Siège creux entre un pommeau et un troussequin. Rend le volume et la hauteur du siège."""
    pas = .0052
    f = vol((-.26 * q.X, .26 * q.X), (q(0, 1.20, 0)[1], dos(trunk, -.24 * q.Z) + .26), (-.34 * q.Z, .38 * q.Z), pas)
    top = lambda zz: dos(trunk, zz * q.Z) + lift
    zs = np.array([-.250, -.215, -.150, -.060, .040, .130, .200, .245, .268]) + z
    hs = np.array([.050, .075, .072, .060, .054, .066, .090, .100, .070])
    ws = np.array([.032, .062, .084, .104, .138, .160, .166, .146, .100]) * wide
    f.loft([(0, top(a) + h - .040, a * q.Z) for a, h in zip(zs, hs)], ws * q.X, [.040] * 9, [.110] * 9, .010, 40)
    f.ell((0, top(-.225 + z) + .066 * pommel, (-.228 + z) * q.Z), (.060 * q.X * wide, .066 * pommel, .024), .022, (.18, 0, 0))
    f.ell((0, top(.235 + z) + .070 * cantle, (.246 + z) * q.Z), (.160 * q.X * wide, .078 * cantle, .025), .020, (-.30, 0, 0))
    f.ell((0, top(.02 + z) + .166, (.010 + z) * q.Z), (.30 * q.X, .112, .205 * q.Z), .022, None, 'cut')
    g = f.object(mat, mat, tris)
    b.put('corps', g, recipe, weight)
    return f, top(.02 + z) + .054


def quartiers(b, q, trunk, mat, recipe, tris=520, z=-.035, half=.150, low=.99, t=(.016, .031), r=.07, lean=.10, weight=None):
    """Quartiers : les deux pans de cuir sous les jambes du cavalier."""
    def edge(X, Y, Z):
        zz, y = Z / q.Z, (Y - q.lo) / q.Y + .80
        return boite(zz - z + lean * (1.40 - y), y - (low + 1.46) / 2, half * (.86 + .22 * (y - low) / .45), (1.46 - low) / 2, r) * q.Z
    f = drap(trunk, (-.38 * q.X, q(0, low, 0)[1] - .03, (z - half) * q.Z - .10), (.38 * q.X, dos(trunk, 0) + .07, (z + half) * q.Z + .06), .0056, edge, *t)
    ob = f.object(mat + '_quartier', mat, tris)
    b.put('corps', ob, recipe, weight)
    return f, edge


def sangle(b, q, bag, mat, trunk, z=-.10, wide=.075, thick=.007, lift=.006, n=48, y=1.14):
    """Sangle : fait le tour du ventre derrière les coudes."""
    P, out = R.tour([trunk], q(0, y, z), (0, 0, 1), (0, -1, 0), n, lift, .6, 4)
    courroie(bag, mat, trunk, P, wide, thick, lift, 40, True)
    return P, out


def etriers(b, q, bag, strap, iron, trunk, wide=.028, size=1.0, tread=None):
    """Étrivières et étriers, là où le jeu pose les pieds du cavalier (x = largeur / 2 + 5,7 cm)."""
    x, y, z = b.wide / 2 + .057, b.leg + .05, -.055
    for side in (1, -1):
        top = flanc(trunk, q(0, 1.30, 0)[1], z, side) + np.array([side * .026, 0, 0])
        mid = flanc(trunk, q(0, 1.14, 0)[1], z, side) + np.array([side * .030, 0, 0])
        ring = np.array([side * x, y + .150 * size, z])
        laniere(bag, strap, [top, mid, (mid + ring) / 2 + (side * .006, 0, 0), ring + (0, .004, 0)], (side, 0, 0), wide, .006, 9)
        s = size
        loop = [(0, .150), (.030, .138), (.056, .095), (.062, .045), (.058, .008), (.030, -.004), (0, -.006), (-.030, -.004), (-.058, .008), (-.062, .045), (-.056, .095), (-.030, .138)]
        P = np.array([[side * x + u * s, y + v * s, z] for u, v in loop])
        K.closed_tube(bag, iron, L.spline(np.vstack([P, P[:1]]), 21)[:-1], .0062 * s, 5, up=(0, 0, 1))
        K_ = np.array([[side * x + u * s, y - .004 * s, z] for u in (-.054, -.018, .018, .054)])
        laniere(bag, tread or iron, K_, (0, 1, 0), .046 * s, .009 * s)
        anneau(bag, iron, ring + (0, .008, 0), (0, 0, 1), .017, .0042, 10, 5)


# --- Bride ------------------------------------------------------------------------------------------

def bride(b, q, hd, field, bag, mat, iron, wide=.021, thick=.005, nose=True, brow=True, throat=True, ring=.026, stud=None, face=None):
    """Bride posée sur la tête : montants, frontal, muserolle, sous-gorge et anneaux du mors. Rend les
    anneaux (droite, gauche) et les lignes de cuir, pour des ornements."""
    s, w = hd.s, wide * hd.s
    at, lines, rings = hd.pts, {}, []
    put = lambda key, pts, w_=w, n=16, closed=False: lines.__setitem__(key, courroie(bag, mat, field, at(pts), w_, thick, .003, n, closed))
    on = visages.bride(hd.v) if hd.v else None
    for k in (1, -1):
        put(('montant', k), [(x * k, y, z) for x, y, z in on['montant']], n=26) if on else put(('montant', k), [(.030 * k, .100, -.045), (.074 * k, .064, -.020), (.092 * k, .012, .050), (.094 * k, -.030, .190), (.070 * k, -.050, .330), (.055 * k, -.050, .450)], n=22)
        bit = hd.at(on['mors'][0] * k, *on['mors'][1:]) if on else hd.at(.0600 * k, -.052, .474)
        out = hd.way(k, .1, .1)
        rings.append(anneau(bag, iron, bit, out, ring * s, .0050 * s, 14, 5, up=hd.way(0, 1, 0)))
        K.dome(bag, iron, bit + hd.way(-k, 0, 0) * .003 * s if on else hd.at(.0560 * k, -.050, .468), out, .011 * s, .5, 8)
        if throat:
            put(('gorge', k), [(x * k, y, z) for x, y, z in on['gorge']], w * .8, 16) if on else put(('gorge', k), [(.076 * k, .052, -.012), (.094 * k, -.030, .034), (.088 * k, -.105, .068), (.050 * k, -.150, .090), (0, -.164, .096)], w * .8, 14)
    if brow:
        put('frontal', on['frontal'], n=20) if on else put('frontal', [(.088, .040, .020), (.066, .086, .056), (0, .104, .068), (-.066, .086, .056), (-.088, .040, .020)], n=20)
    if nose:
        (_, my, mf), mw, mh = on['muserolle'] if on else ((0, -.010, .372), .067, .075)
        put('muserolle', [(mw * math.sin(a), my + mh * math.cos(a), mf) for a in np.linspace(0, math.tau, 24, endpoint=False)], w * 1.15, 26, True)
    if face:
        put('chanfrein', on['chanfrein'], n=14) if on else put('chanfrein', [(0, .102, .070), (0, .084, .220), (0, .060, .370)], n=14)
    if stud:
        for key, info in lines.items():
            for p, n, *_ in K.along(info, stud[1] * s):
                K.dome(bag, stud[0], p, n, stud[2] * s, .55, 6)
    return rings, lines


def renes(b, q, hd, bag, mat, field, wide=.018, thick=.005, end=None, slack=.05, passant=.016):
    """Rênes : du mors au garrot, le long de l'encolure ; elles bougent avec la tête. Les deux se rejoignent
    sur la crête, dans un passant (sa demi-longueur). field : tête et tronc réunis."""
    o, out, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    end = np.asarray(end if end is not None else o + np.array([0, .24 * q.Y, .14 * q.Z]), float)
    keeper = []
    for k in (1, -1):
        bit = hd.at((hd.v['mors'][0] + .008) * k, hd.v['mors'][1], hd.v['mors'][2] - .018) if hd.v else hd.at(.066 * k, -.052, .452)
        side = field.settle([o + np.array([.13 * q.X * k, rise * .30, -out * .42]), o + np.array([.125 * q.X * k, .16 * q.Y, .0])], .010)
        sag = bit * .45 + side[0] * .55 + np.array([.012 * k, -slack, 0])
        P = L.spline([bit, sag, side[0], side[1], end], 22)
        for _ in range(5):                                                                        # au-dessus de l'encolure, même épaisse
            P[2:] = P[2:] + field.normal(P[2:], .02) * np.maximum(.011 - field.value(P[2:]), 0)[:, None]
        P[2:-1] = K.smooth_line(P, 1)[2:-1]
        laniere(bag, mat, P, (k, .2, 0), wide, thick)
        keeper.append(P[-1] + L.unit(P[-2] - P[-1]) * passant)
    laniere(bag, mat, [keeper[0], P[-1], keeper[1]], (0, 1, 0), wide * 1.35, thick + .007)


def poitrail(b, q, bag, mat, trunk, wide=.050, thick=.007, y=1.10, back=-.26, stud=None, seed=3):
    """Collier de poitrail : du devant de la selle au milieu de la poitrine."""
    P = [q(-.27, 1.28, back), q(-.25, 1.21, -.48), q(-.20, y + .03, -.72), q(-.09, y - .015, -.84), q(0, y - .03, -.86), q(.09, y - .015, -.84), q(.20, y + .03, -.72), q(.25, 1.21, -.48), q(.27, 1.28, back)]
    info = courroie(bag, mat, trunk, P, wide, thick, .007, 44)
    if stud:
        for p, n, *_ in K.along(info, stud[1]):
            K.dome(bag, stud[0], p, n, stud[2], .55, 8)
    return info


def croupiere(b, q, bag, mat, trunk, wide=.034, thick=.006, front=.27, low=None, seed=4):
    """Courroie du troussequin à la queue ; low : avaloire qui passe derrière les fesses, à cette hauteur."""
    out = [courroie(bag, mat, trunk, [q(0, 1.50, front), q(0, 1.50, .50), q(0, 1.48, .70), q(0, 1.42, .84)], wide, thick, .006, 16)]
    if low:
        P = [q(-.27, 1.20, front), q(-.28, low + .05, .48), q(-.24, low + .01, .72), q(-.13, low, .88), q(0, low, .92), q(.13, low, .88), q(.24, low + .01, .72), q(.28, low + .05, .48), q(.27, 1.20, front)]
        out.append(courroie(bag, mat, trunk, P, wide * 1.1, thick, .006, 44))
        for k in (1, -1):
            out.append(courroie(bag, mat, trunk, [q(.02 * k, 1.50, .52), q(.17 * k, 1.42, .54), q(.27 * k, 1.24, .56), q(.29 * k, low + .04, .57)], wide * .8, thick, .007, 14))
    return out
