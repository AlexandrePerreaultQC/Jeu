"""Bardes : l'armure des destriers (PNJ 38). Chanfron sur la tête, crinet sur l'encolure, plaques du
poitrail, des flancs et de la croupe, housse de drap. Les lames se recouvrent comme des écailles ;
chaque pièce suit le volume du corps, un peu au-dessus de la peau, et suit sa pièce du squelette."""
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
    (m, négative dedans) ; recipe(texels, inside) ; relief(P) : bosses ajoutées (m) ; rim : (hauteur,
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
    b.put(piece, ob, lambda tx: recipe(tx, border(tx.P.astype(F))), weight)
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


# --- Où vont les pièces ---------------------------------------------------------------------------------

def contour(q, pts, n=48):
    """Zone du flanc dessinée de profil : points (z, y) du cheval de référence."""
    shape = H.lisse(pts, n)

    def region(P):
        _, y, z = ref(q, P)
        return H.polygone(z, y, shape) * F(q.Z)
    return region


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
