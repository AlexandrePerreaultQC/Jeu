"""Bardes : l'armure des destriers (PNJ 38). Chanfron sur la tête, crinet sur l'encolure, plaques du
poitrail, des flancs et de la croupe, housse de drap. Chaque pièce est une grille de rayons lancés vers
le corps : les bords sont nets, les lames se recouvrent et rien ne s'enfonce dans la peau."""
import math

import bmesh
import numpy as np

import atelier as At
from atelier import F, L, T, vol
import harnais as H
import monture as C
import opus_matieres as M


def pile(X, Y, Z):
    return np.stack([X, Y, Z], -1).reshape(-1, 3).astype(F)


def ref(q, P):
    """Points de la bête -> cotes du cheval de référence (voir monture.Cotes)."""
    return P[:, 0] / F(q.X), (P[:, 1] - F(q.lo)) / F(q.Y) + F(.80), P[:, 2] / F(q.Z)


# --- Lames ---------------------------------------------------------------------------------------------

class Lames:
    """Une plaque découpée en lames. place(P) -> (niveau, abscisse le long de la lame en mètres) ;
    edges : les bords, croissants. Le bas de chaque lame est libre et s'écarte (flare, m) ; le haut
    passe sous la suivante. scale : mètres par unité de niveau ; gap : jour entre deux lames (m)."""

    def __init__(self, place, edges, scale=1.0, flare=.012, gap=0.0, power=1.5):
        self.place, self.edges, self.scale = place, np.asarray(edges, F), scale
        self.flare, self.gap, self.power = flare, gap, power

    def __call__(self, P):
        """Numéro de la lame, hauteur dans la lame (0 au bord libre, 1 en haut), abscisse (m), distance
        à la coupe la plus proche (m), hauteur de la lame (m)."""
        lv, u = self.place(P)
        e = self.edges
        k = np.clip(np.searchsorted(e, lv) - 1, 0, len(e) - 2)
        high = e[k + 1] - e[k]
        t = np.clip((lv - e[k]) / high, 0, 1)
        near = np.full(len(lv), 1.0, F)
        for x in e[1:-1]:
            near = np.minimum(near, np.abs(lv - x) * F(self.scale))
        return k, t.astype(F), np.asarray(u, F), near, high * F(self.scale)


def ecorcher(ob, field, skin, keep=None):
    """Enlève l'envers d'une plaque, collé à la peau : personne ne le voit. keep(P) : là où l'envers
    se voit (bas d'un drap qui pend)."""
    me = ob.data
    n = len(me.polygons)
    c, m = np.empty(n * 3, F), np.empty(n * 3, F)
    me.polygons.foreach_get('center', c)
    me.polygons.foreach_get('normal', m)
    c, m = (np.stack([a[0::3], a[2::3], -a[1::3]], 1) for a in (c, m))
    away = (m * skin(c)).sum(1) < -.45
    if keep is not None:
        away &= ~keep(c)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(away)[0]], context='FACES')
    bm.to_mesh(me)
    bm.free()
    if 'wn' in me.attributes:
        me.attributes.remove(me.attributes['wn'])
    L.own_normals(ob, field)
    return ob


def plaque(b, piece, name, field, box, region, recipe, lames=None, tris=1500, t=(.004, .014), pas=.0064, drop=None, relief=None,
           rim=None, r=.003, keep=None, weight=None):
    """Plaque posée sur un volume. box : (coin bas, coin haut) ; region(P) : distance signée au bord
    (m, négative dedans) ; recipe(texels, distance au bord en mètres) ; relief(P) : bosses ajoutées (m) ; rim : (hauteur,
    distance au bord, largeur) du bourrelet qui borde chaque lame. Rend le volume et inside."""
    def border(P):
        d = region(P)
        if lames is not None and lames.gap:
            d = np.maximum(d, F(lames.gap / 2) - lames(P)[3])
        return d.astype(F)

    def fold(X, Y, Z):
        P = pile(X, Y, Z)
        out = np.zeros(len(P), F)
        if lames is not None:
            out += F(lames.flare) * (1 - lames(P)[1]) ** F(lames.power)
        if relief is not None:
            out += relief(P)
        if rim is not None:
            out += F(rim[0]) * np.exp(-((-border(P) - F(rim[1])) / F(rim[2])) ** 2)
        return out.reshape(np.shape(X)).astype(F)

    def inside(X, Y, Z):
        return border(pile(X, Y, Z)).reshape(np.shape(X))
    f = H.drap(field, box[0], box[1], pas, inside, *t, drop=drop, fold=fold, r=r)
    ob = f.object(name, name, tris, keep_largest=not (lames is not None and lames.gap))

    def skin(P):
        P = P.copy()
        if drop is not None:
            P[:, 1] = np.maximum(P[:, 1], F(drop))
        return field.normal(P, .008)
    ecorcher(ob, f, skin, keep)
    b.put(piece, ob, lambda tx: recipe(tx, -border(tx.P.astype(F))), weight)
    return f, border


def recouvrir(field, *plates):
    """Copie du volume, plaques comprises : crins, rênes et courroies s'y posent sans les traverser."""
    out = field.copy()
    for f in plates:
        lo, hi = (np.array([a[i] for a in f.ax]) for i in (0, -1))
        w = out.window(lo + .012, hi - .012)
        if w is None:
            continue
        sl, X, Y, Z = w
        P = np.stack([np.broadcast_to(a, np.broadcast_shapes(X.shape, Y.shape, Z.shape)) for a in (X, Y, Z)], -1).reshape(-1, 3).astype(F)
        ok = np.all((P > lo) & (P < hi), 1)
        v = np.full(len(P), 1.0, F)
        v[ok] = f.value(P[ok])
        out.d[sl] = np.minimum(out.d[sl], v.reshape(out.d[sl].shape))
    return out


def balayer(b, trunk, dressed, angles=(-.56, -.30, 0, .30, .56), k=.030):
    """Le tronc, plus tout ce que balaient les épaules et les cuisses en courant : ce qu'on pose dessus
    n'est jamais traversé par une jambe."""
    out = trunk.copy()
    X, Y, Z = np.meshgrid(*out.ax, indexing='ij')
    P = np.stack([np.abs(X).ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
    d = np.full(len(P), 1.0, F)
    for n in ('avant', 'arriere'):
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


# --- Où vont les pièces ---------------------------------------------------------------------------------

def contour(q, pts, n=48):
    """Zone du flanc dessinée de profil : points (z, y) du cheval de référence."""
    shape = H.lisse(pts, n)

    def region(P):
        _, y, z = ref(q, P)
        return H.polygone(z, y, shape) * F(q.Z)
    return region


def jambiere(b, dressed, piece, name, recipe, y0, y1, half=1.30, tris=240, t=(.002, .011), boss=.0, weight=None):
    """Plaque du devant d'une jambe, de y0 à y1 (m) ; half : demi-tour couvert (rad) ; boss : bombé du
    genou. Les deux jambes partagent la pièce."""
    f, o, s = dressed[piece][0], b.joint(piece), b.joint(piece[:-3] + 'pied')
    zs = np.linspace(y0, y1, 9)
    mid = []
    for y in zs:                                                                                   # milieu de la jambe à chaque hauteur
        a, c = f.cast((o[0], y, o[2] - .4), (0, 0, 1), .8), f.cast((o[0], y, o[2] + .4), (0, 0, -1), .8)
        mid.append((a[2] + c[2]) / 2 if a is not None and c is not None else o[2])

    def region(P):
        a = np.arctan2(np.abs(P[:, 0] - F(o[0])), -(P[:, 2] - np.interp(P[:, 1], zs, mid).astype(F)))
        return np.maximum(np.maximum(F(y0) - P[:, 1], P[:, 1] - F(y1)) + F(.022) * (a / F(half)) ** 2, (a - F(half)) * F(.040)).astype(F)

    def relief(P):
        return (F(boss) * np.exp(-((P[:, 1] - F(o[1])) / F(.034)) ** 2)).astype(F)
    box = ((o[0] - .10, y0 - .02, min(mid) - .13), (o[0] + .10, y1 + .02, max(mid) + .11))
    return plaque(b, piece, name, f, box, region, recipe, None, tris, t, .0044, relief=relief, rim=(.0022, .005, .0038), r=.002, weight=weight)


def poitrine(q, low, high, end=1.85, zc=-.42):
    """Zone du poitrail, déroulée autour de la poitrine. low, high : hauteurs (y de référence) selon
    l'angle, de 0 (devant) à pi / 2 (sur le côté) : listes de (angle, y)."""
    low, high = np.array(low, float), np.array(high, float)

    def angle(P):
        x, y, z = ref(q, P)
        return np.arctan2(np.abs(x) * F(1.10), -(z - F(zc))), y

    def region(P):
        a, y = angle(P)
        d = np.maximum(np.interp(a, low[:, 0], low[:, 1]).astype(F) - y, y - np.interp(a, high[:, 0], high[:, 1]).astype(F)) * F(q.Y)
        return np.maximum(d, (a - F(end)) * F(.30))
    return region, angle


def autour(q, P, half=.50, r=.34, zc=-.03):
    """Abscisse autour du corps (m) : 0 au milieu du flanc, le long de z sur les côtés, en arc devant et
    derrière."""
    x, _, z = ref(q, P)
    z = z - F(zc)
    over = np.maximum(np.abs(z) - F(half), 0)
    return (np.sign(z) * (np.minimum(np.abs(z), F(half)) * F(q.Z) + F(r) * np.arctan2(over, np.abs(x) + F(1e-4)))).astype(F)


def descente(q, P, yc=1.15, r=.30, front=-.42, rear=.55):
    """Longueur (m) depuis l'échine, en descendant sur le corps : les rangées d'écailles la suivent."""
    x, y, z = ref(q, P)
    far = np.hypot(x, np.maximum(np.maximum(F(front) - z, z - F(rear)), 0))
    return (np.where(y > yc, F(r) * np.arctan2(far, np.maximum(y - F(yc), F(1e-4))), F(r * math.pi / 2) + F(yc) - y) * F(q.Y)).astype(F)


class Cou:
    """Repère de l'encolure : s, rang le long de sa ligne (0 au tronc, 1 à la nuque), et l'angle autour,
    de 0 sur la crinière à pi sous la gorge."""

    def __init__(self, b):
        P, W, U, D = b.encolure
        self.C = L.spline(P, 40).astype(F)
        self.W, self.U, self.D = (L.spread(v, 40) for v in (W, U, D))
        self.S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.C, axis=0), axis=1))])
        self.long = float(self.S[-1])
        ax = L.unit(np.gradient(self.C, axis=0))
        up = np.array(C.UP_NECK, float)
        self.up = L.unit(up - ax * (ax @ up)[:, None])

    def __call__(self, P):
        _, at = L.seg_dist(P, self.C)
        s = at / self.long
        i = np.linspace(0, 1, 40)
        o = np.stack([np.interp(s, self.S / self.long, self.C[:, k]) for k in range(3)], 1)
        u = np.stack([np.interp(s, self.S / self.long, self.up[:, k]) for k in range(3)], 1)
        v = P - o
        a = (v * u).sum(1)
        w, top, low = (np.interp(s, self.S / self.long, r) for r in (self.W, self.U, self.D))
        return s.astype(F), np.arctan2(np.abs(v[:, 0]) / w, a / np.where(a > 0, top, low)).astype(F)

    def at(self, s, a, side=1, out=.35):
        """Point au large de la peau, au rang s et à l'angle a (à poser ensuite) ; et sa direction."""
        i = np.interp(s, self.S / self.long, np.arange(40))
        pick = lambda r: np.array([np.interp(i, np.arange(40), r[:, k]) for k in range(3)])
        way = np.array([side * math.sin(a), 0, 0]) + pick(self.up) * math.cos(a)
        return pick(self.C) + way * out, L.unit(way)

    def rayons(self, s, a, out=.42):
        """Rayons vers l'encolure : s de 0 (tronc) à 1 (nuque), a l'angle depuis la crinière (+ à droite)."""
        s, a = np.broadcast_arrays(np.asarray(s, float), np.asarray(a, float))
        pick = lambda r: np.stack([np.interp(s, self.S / self.long, r[:, k]) for k in range(3)], -1)
        d = L.unit(np.stack([np.sin(a), a * 0, a * 0], -1) + pick(self.up) * np.cos(a)[..., None])
        return pick(self.C) + d * out, -d

    def region(self, s0, s1, a1, a0=-1.0):
        """Zone du crinet : a1, a0 : angles (nombre ou fn(s))."""
        def fn(P):
            s, a = self(P)
            hi = a1(s) if callable(a1) else F(a1)
            lo = a0(s) if callable(a0) else F(a0)
            d = np.maximum(F(s0) - s, s - F(s1)) * F(self.long)
            return np.maximum(d, np.maximum(a - hi, lo - a) * F(.17)).astype(F)
        return fn

    def box(self, s0=0.0, s1=1.0, more=.06):
        pick = self.C[int(s0 * 39):int(math.ceil(s1 * 39)) + 1]
        r = float(max(self.U.max(), self.D.max())) + more
        w = float(self.W.max()) + more
        return (pick.min(0) - (0, r, r) - (w, 0, 0)).tolist(), (pick.max(0) + (0, r, r) + (w, 0, 0)).tolist()


def chanfron(b, hd, head, name, recipe, tris=1700, t=(.004, .013), nose=.505, low=None, holes=.040, ears=.050, back=-.030, tip=.9, relief=None,
             rim=(.0035, .007, .0050), eye=.012, pas=.0036, p={}, weight=1.5):
    """Plaque de tête, de la nuque au bout du nez, trouée pour les yeux et les oreilles. low : bord bas,
    liste de (avancée, hauteur) dans le repère de la tête ; relief(A) : bosses, dans ce repère."""
    low = np.array(low or [(-.03, .000), (.02, -.036), (.10, -.058), (.20, -.050), (.27, -.022), (.33, -.004), (.42, .000), (.50, .010)], float)
    at, gaze = np.array(C.EYE, F), L.unit(np.array(C.GAZE, float)).astype(F)
    foot, E, _ = C.oreille(1, p)

    def oeil(A):
        d = np.stack([np.abs(A[:, 0]), A[:, 1], A[:, 2]], 1) - at
        s = d @ gaze
        return np.linalg.norm((d - s[:, None] * gaze) / np.array([1, .90, 1.12], F), axis=1) + np.where(s < 0, F(1), F(0))

    def region(P):
        A = hd.inv(P)
        ax, y, z = np.abs(A[:, 0]), A[:, 1], A[:, 2]
        d = np.maximum(np.maximum(F(back) - z, z - (F(nose) - F(tip) * ax)), np.interp(z, low[:, 0], low[:, 1]).astype(F) - y)
        d = np.maximum(d, F(holes) - oeil(A))
        d2, _ = L.seg_dist(np.stack([ax, y, z], 1).astype(F), np.array([foot, E[1], E[3]]))
        return np.maximum(d, F(ears) - d2) * F(hd.s)

    def bumps(P):
        A = hd.inv(P)
        out = F(eye) * np.exp(-((oeil(A) - F(holes) - F(.008)) / F(.0080)) ** 2)
        return ((out + (relief(A) if relief else 0)) * F(hd.s)).astype(F)
    c = hd.pts([(x, y, z) for x in (-.13, .13) for y in (float(low[:, 1].min()) - .05, .17) for z in (back - .04, nose + .04)])
    return plaque(b, 'tete', name, head, (c.min(0), c.max(0)), region, recipe, None, tris, t, pas, relief=bumps, rim=rim, r=.0025, weight=weight)


def housse(b, q, trunk, name, recipe, hem, neck, tris=2600, t=(.002, .011), z=(-1.05, .97), drop=1.08, flare=.032, waves=.010, pas=.0074, relief=None, weight=None):
    """Grande housse de drap, du poitrail à la queue, qui tombe droit sous le ventre. hem(x, z) : hauteur
    du bas ; neck : listes (angle, y) du bord haut autour de l'encolure (voir poitrine)."""
    neck = np.array(neck, float)

    def region(P):
        x, y, zz = ref(q, P)
        a = np.arctan2(np.abs(x) * F(1.10), -(zz + F(.42)))
        d = (hem(x, zz) - y) * F(q.Y)
        d = np.maximum(d, np.where(a < 1.75, (y - np.interp(a, neck[:, 0], neck[:, 1]).astype(F)) * F(q.Y), F(-1)))
        d = np.maximum(d, np.maximum(F(z[0]) - zz, zz - F(z[1])) * F(q.Z))
        tail = np.sqrt((x * F(q.X)) ** 2 + ((y - F(1.33)) * F(q.Y)) ** 2 + ((zz - F(.90)) * F(q.Z)) ** 2)
        return np.maximum(d, F(.100) - tail).astype(F)

    def out(P):
        x, y, zz = ref(q, P)
        down = np.clip((F(drop) - y) / F(.30), 0, 1.4)
        arc = zz * F(q.Z) * 29 + np.abs(x) * 24
        wave = np.sin(arc) + .5 * np.sin(arc * 1.9 + 1.3)
        g = F(flare) * down + F(waves) * down * wave
        return (g + (relief(P) if relief else 0)).astype(F)
    box = ((-.47 * q.X, q(0, .56, 0)[1], z[0] * q.Z - .08), (.47 * q.X, H.dos(trunk, -.30 * q.Z) + .09, z[1] * q.Z + .08))
    y0 = float(q(0, drop, 0)[1])
    return plaque(b, 'corps', name, trunk, box, region, recipe, None, tris, t, pas, drop=y0, relief=out, r=.004, keep=lambda P: P[:, 1] < y0 - .10, weight=weight)


# --- Plaques en grille -------------------------------------------------------------------------------------
# Une plaque nette se décrit par une grille de rayons lancés vers le corps : chaque ligne et chaque
# colonne tombe exactement où on la veut, les bords sont droits et le métal reste lisse.

def viser(field, O, D, reach=1.4, step=.004):
    """Points de la surface vus de O dans la direction D (grilles (..., 3)). Un rayon perdu prend la
    distance de ses voisins. Rend (points, distances)."""
    O, D = np.broadcast_arrays(np.asarray(O, float), L.unit(np.asarray(D, float)))
    shape, o, d = O.shape[:-1], O.reshape(-1, 3), D.reshape(-1, 3)
    t = np.arange(0, reach, step)
    lo, hi = (np.array([a[i] for a in field.ax]) for i in (0, -1))
    far = np.empty(len(o))
    for k in range(0, len(o), 256):
        P = o[k:k + 256, None] + d[k:k + 256, None] * t[:, None]
        ok = np.all((P > lo + .004) & (P < hi - .004), -1)
        v = np.full(ok.shape, 1.0)
        v[ok] = field.value(P[ok])
        hit = v < 0
        i = hit.argmax(1)
        r = np.arange(len(i))
        a, b_ = v[r, np.maximum(i - 1, 0)], v[r, i]
        far[k:k + 256] = np.where(hit.any(1), t[np.maximum(i - 1, 0)] + np.clip(a / (a - b_ + 1e-9), 0, 1) * step, np.nan)
    far = far.reshape(shape)
    if np.isnan(far).any():
        mean = np.nanmedian(far)
        for _ in range(40):
            g = np.pad(far, 1, mode='edge') if far.ndim == 2 else far
            if far.ndim != 2 or not np.isnan(far).any():
                break
            near_ = np.stack([g[:-2, 1:-1], g[2:, 1:-1], g[1:-1, :-2], g[1:-1, 2:]])
            with np.errstate(all='ignore'):
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    m = np.nanmean(near_, 0)
            far = np.where(np.isnan(far), m, far)
        far = np.where(np.isnan(far), mean, far)
    return O + D * far[..., None], far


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


def feuille(bag, mat, field, O, D, lift=.006, thick=.004, flare=0.0, tuck=0.0, relief=None, soft=3, reach=1.4, close=(True, False, True, True), swap=False, coords=None, hang=None, away=0.0, lining=None):
    """Plaque de métal posée sur un volume. O, D : grille de rayons (n lignes, m colonnes, 3) ; la
    première ligne est le bord libre, écarté de flare (m) ; la dernière glisse de tuck sous la voisine.
    relief(P, s, v) : bosses (m). close : bords fermés jusqu'à la peau (libre, caché, début, fin).
    Peinture : S = mètres depuis le bord libre, V = mètres depuis le milieu, G = mètres jusqu'au bout le
    plus proche ; swap échange S et V (bandes répétées) ; coords : (S, V) voulus.
    hang : lignes (nombre) qui pendent dans le vide sous le corps, écartées de away (m) au plus bas ;
    lining : matière de l'envers de ces lignes. Rend la Feuille."""
    O, D = np.broadcast_arrays(np.asarray(O, float), L.unit(np.asarray(D, float)))
    skin, far = viser(field, O, D, reach)
    for _ in range(soft):                                                                          # la plaque ne suit pas chaque poil
        g = np.pad(far, 1, mode='edge')
        far = np.minimum((g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4 * .6 + far * .4, far)
    if hang:                                                                                       # le tissu tombe droit depuis la dernière ligne posée
        fall = np.linspace(1, 0, hang + 1)[:-1, None]
        far[:hang] = np.minimum(far[hang][None] - away * fall, far[:hang])
    P = O + D * far[..., None]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = L.unit(np.where(((N * D).sum(-1) > 0)[..., None], -N, N))
    s = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)])
    v = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1)], 1)
    half = v[:, -1:] / 2
    t = s / np.maximum(s[-1:], 1e-6)
    up = lift + thick + flare * (1 - t) ** 1.6 - tuck * t ** 2.5
    v = v - half
    if relief is not None:
        up = up + relief(P, s, v)
    top = P + N * up[..., None]
    S0, V0 = (s, v) if coords is None else (np.broadcast_to(c, s.shape) for c in coords)
    grid = [top, N, up[..., None], S0[..., None], V0[..., None], (half - np.abs(v))[..., None]]
    if hang:
        grid[2] = np.full_like(grid[2], thick)                                                     # l'ourlet ne descend pas jusqu'à la peau
    for axis, first, on in ((0, True, close[0]), (0, False, close[1]), (1, True, close[2]), (1, False, close[3])):
        if on:                                                                                     # une ligne de plus, qui descend à la peau
            G, NN, U, S, V, E = (np.take(A, [0 if first else -1], axis) for A in grid)
            more = [G - NN * (U + .002), NN, U * 0, S - (.004 if axis == 0 and coords is None else 0), V, E]
            grid = [np.concatenate([m, A] if first else [A, m], axis) for m, A in zip(more, grid)]
    G, NN, _, S, V, E = grid
    S, V, E = S[..., 0], V[..., 0], E[..., 0]
    n, m = G.shape[:2]
    faces, uvs = [], []
    a, c = (V, S) if swap else (S, V)
    flip = (np.cross(G[1, 1] - G[1, 0], G[1, 1] - G[0, 1]) @ NN[1, 1]) < 0
    for i in range(n - 1):
        for j in range(m - 1):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            q = q[::-1] if flip else q
            faces.append(tuple(x * m + y for x, y in q))
            uvs += [(a[x, y], c[x, y]) for x, y in q]
    bag.add(mat, G.reshape(-1, 3), faces, uvs, np.maximum(E, 0).reshape(-1))
    if lining:
        k = hang + 1
        back, m = (top - N * (thick + .001))[:k], top.shape[1]
        tri = lambda i, j: (i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)
        quads = [tri(i, j) if flip else tri(i, j)[::-1] for i in range(k - 1) for j in range(m - 1)]
        bag.add(lining, back.reshape(-1, 3), quads, [(S0.reshape(-1)[c], V0.reshape(-1)[c]) for f in quads for c in f])
    return Feuille(top, N, s, v)


class Corps:
    """Repère du corps, pour les plaques et les draps : s descend de l'échine le long du flanc (m), u court
    du poitrail (-bout) à la queue (+bout)."""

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


def devant(q, y, a, zc=-.42, out=1.0):
    """Rayons autour de la poitrine : hauteur y (référence), angle a (0 devant, + à droite)."""
    y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
    d = L.unit(np.stack([np.sin(a), a * 0, -np.cos(a)], -1))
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
    B_ = np.stack([a * 0, a * 0 + y0, z], -1)
    O, Q = hd.pts(A.reshape(-1, 3)).reshape(A.shape), hd.pts(B_.reshape(-1, 3)).reshape(A.shape)
    return O, L.unit(Q - O)


def gonfler(field, how):
    """Copie du volume, gonflée de how(points) mètres : ce qu'on pose ensuite passe sur l'armure."""
    out = field.copy()
    X, Y, Z = np.meshgrid(*out.ax, indexing='ij')
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
    near_ = np.abs(out.d.ravel()) < .09
    h = np.zeros(len(P), F)
    h[near_] = how(P[near_])
    out.d = (out.d - h.reshape(out.d.shape)).astype(F)
    return out


def fuir(f, cols, row=0.0, down=.010):
    """Points d'une plaque, aux colonnes données (rangs), à down mètres du bord libre (rivets…)."""
    out = []
    for j in cols:
        k = min(int(j), f.s.shape[1] - 1)
        i = float(np.interp(down, f.s[:, k], np.arange(f.s.shape[0]))) + row
        out.append(f.at(i, j))
    return out


# --- Peintures ----------------------------------------------------------------------------------------------

def rivets(u, v, step=.052, r=.0055):
    """Rangée de rivets le long de u ; v : distance à la rangée. Rend (masque, bombé)."""
    d = np.hypot(((u / F(step)) % 1 - .5) * F(step), v)
    return L.step(r * 1.15, r * .85, d), np.sqrt(np.clip(1 - (d / F(r)) ** 2, 0, 1))


def bourrelet(d, at=.007, wide=.0045):
    """Bord roulé d'une plaque : 1 sur la crête du bourrelet."""
    return np.exp(-((d - F(at)) / F(wide)) ** 2)


def mailles(t, u, v, low, high, size=.0145, seed=1):
    """Cotte de mailles : anneaux en quinconce ; u, v en mètres."""
    row = np.floor(v / (size * .60))
    x, y = (u / size + .5 * (row % 2)) % 1 - .5, (v / (size * .60)) % 1 - .5
    d = np.hypot(x, y * .72)
    ring = np.exp(-((d - .32) / .115) ** 2)
    on = t.fine(size * .45)
    tone = L.gnoise(np.stack([np.floor(u / size + .5 * (row % 2)) * 7.1, row * 3.3, u * 0], 1).astype(F), seed)
    light = (ring * (.72 + .55 * (y + .1)) * (1 + .25 * tone))
    c = L.mix(np.asarray(low, F), np.asarray(high, F), np.clip(light * on + .42 * (1 - on), 0, 1.15))
    c = L.mix(c, np.array((70, 44, 28), F), L.step(.18, .6, L.fbm(t.P, 9, 3, seed + 4)) * .30)
    return c, .0016 * ring * on


def lamelles(t, lames, metals, lace=(84, 36, 28), wide=.036, seed=2):
    """Armure à lamelles : petites plaques lacées qui se chevauchent, une rangée par lame."""
    k, h_, u, near, high = lames(t.P)
    col = u / F(wide) + .5 * (k % 2)
    i, x = np.floor(col), col % 1
    tone = L.gnoise(np.stack([i * 5.3, k * 9.7, u * 0], 1).astype(F), seed)
    low, mid = (np.asarray(m, F) for m in metals)
    c = L.mix(low, mid, np.clip(.50 + .55 * tone + .28 * (x - .5), 0, 1))
    a = L.fbm(t.P, 40, 3, seed + 2)
    c = c * (1 + .14 * a)[:, None]
    # contour : bas arrondi, bord gauche recouvert par la voisine
    v = h_ * high
    corner = np.hypot(np.maximum(np.abs(x - .5) - .28, 0) * wide, np.maximum(.010 - v, 0))
    side = L.step(.10, .02, x)
    dark = np.maximum(side, L.step(.0065, .0095, corner))
    c = c * (1 - .72 * dark)[:, None]
    edge = L.step(.90, .985, x) * (1 - dark)
    c = L.mix(c, np.minimum(mid * 1.40 + 8, 210), edge * .55)
    h = .0024 * x * (1 - dark) - .0010 * dark
    # trous de laçage et lacets de cuir
    for vx, vy in ((.40, .020), (.66, .020)):
        hole = L.step(.0030, .0018, np.hypot((x - vx) * wide, v - vy))
        c = c * (1 - .8 * hole)[:, None]
        h = h - .0008 * hole
    lace_ = L.step(.0048, .0034, np.abs(v - high * .66)) * L.step(.20, .27, x) * L.step(.86, .79, x)
    twist = .8 + .3 * np.sin(u / .0030)
    c = L.mix(c, np.asarray(lace, F) * twist[:, None], lace_ * .95)
    return c, h + .0016 * lace_


def givre(t, c, h, amount=1.0, color=(112, 122, 130), seed=31):
    """Givre : blanc bleuté sur ce qui regarde le ciel et sur les arêtes, en cristaux fins."""
    n = L.fbm(t.P, 22, 4, seed)
    fine = L.gnoise(t.P * F(330), seed + 1)
    m = L.step(.42, .98, t.N[:, 1] * .62 + .42 * n + .16 + .20 * L.step(20, 160, t.C1)) * amount
    m = np.clip(m * (.78 + .5 * fine), 0, 1)
    return L.mix(c, np.asarray(color, F) * (1 + .10 * fine)[:, None], m * .82), h + .0006 * m * (1 + fine)
