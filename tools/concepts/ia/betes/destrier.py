"""Destrier en armure (PNJ 38), trois propositions : 38.1 le destrier de braise, 38.2 le destrier du
nord gelé, 38.3 le destrier de parade. Le corps et les crins viennent de monture.py, l'armure de
barde.py, le harnais de harnais.py.
Usage : python destrier.py <dépôt> <dossier> <38.1|38.2|38.3> [brouillon]"""
import math
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, vol
import barde as B
import chevaux as X
import coursier as Z
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R
import poney as Y

rgb = lambda *c: np.array(c, F)


def arcons(b, q, seat, name, recipe, tris=520, front=-.200, back=.226, low=1.36, weight=None):
    """Pommeau et troussequin bardés de métal : ils tiennent le cavalier au choc de la lance."""
    def region(P):
        _, y, z = B.ref(q, P)
        return np.maximum(np.minimum(z - F(front), F(back) - z), F(low) - y) * F(q.Z)
    lo, hi = (np.array([a[i] for a in seat.ax]) for i in (0, -1))
    return B.plaque(b, 'corps', name, seat, (lo + .02, hi - .02), region, recipe, None, tris, (.002, .010), .0056, rim=(.0030, .006, .0045), r=.0025, weight=weight)


# --- 38.1 : le destrier de braise -------------------------------------------------------------------------

CHARBON = dict(base=(36, 33, 33), top=(27, 25, 26), under=(49, 45, 44), leg=(20, 18, 19), skull=(32, 29, 30), cheek=(46, 42, 41), muzzle=(25, 22, 23), ring=(13, 11, 11), mane=(16, 14, 15),
               blanc=(110, 104, 96), sheen=.46, gloss=(26, 22, 20), tips=.12)
SUIE = At.Palette(((9, 8, 9), (24, 22, 23)), ((12, 11, 12), (38, 34, 33)), ((15, 13, 13), (60, 51, 47)), ((20, 16, 14), (84, 62, 48)))
FLAMMES = At.Palette(((12, 9, 9), (112, 40, 10)), ((17, 10, 8), (146, 74, 24)))


def braises(t):
    """Lit de braises : charbons noirs, feu orange entre eux."""
    e1, e2, _ = L.cells(t.P + .010 * L.gnoise(t.P * F(40), 9)[:, None], 40, 3)
    a = L.fbm(t.P, 12, 3, 5)
    hot = np.clip(L.step(.34, .03, e2 - e1) * .85 + .55 * a + .22, 0, 1)
    c = L.mix(rgb(34, 8, 4), rgb(134, 42, 9), hot)
    return L.mix(c, rgb(156, 100, 42), L.step(.66, 1.0, hot)), .0025 * (1 - hot)


def fer_noir(lames=None, seed=4, step=.058, hot=.60):
    """Fer noirci par la forge : bord roulé, rivets, tranches encore rouges là où le feu passe."""
    def paint(t, d):
        c, h = M.iron(t, rgb(20, 19, 20), rgb(56, 53, 52), rgb(58, 30, 19), .18, seed, 1.1)
        c = L.mix(c, rgb(92, 87, 82), B.bourrelet(d, .006, .0036) * .55)
        if lames is not None:
            k, up, u, near, high = lames(t.P)
            v = up * high
            c = c * (1 - .50 * L.step(.78, 1.0, up))[:, None]
            c = L.mix(c, rgb(104, 98, 92), L.step(.0065, .0025, v) * .75)
            on, dome = B.rivets(u + .5 * step * (k % 2), v - .021, step, .0062)
            c = L.mix(c, rgb(78, 73, 69) * (.50 + .80 * dome)[:, None], on)
            h = h + .0024 * dome * on
            c = L.mix(c, rgb(122, 42, 12), L.step(.016, .002, near) * hot)
        return c, h
    return paint


def fers(b, q, p, mat, r=.0085, grow=1.0):
    """Fers à cheval, un par sabot (les deux pattes d'une paire partagent la pièce)."""
    t = q.t * p.get('leg', 1.0)
    k, w = p.get('hoof', 1.0) * t, b.down / .86
    for n, dz in (('avant', -.024), ('arriere', .010)):
        bag, o = L.Kitbag(), b.joint(n + '_pied')
        a = np.radians(np.linspace(-148, 148, 17))
        c = o[2] + dz * w - .004 * k
        P = np.stack([o[0] + .0680 * k * grow * np.sin(a), np.full(17, r * .95), c - np.where(np.cos(a) > 0, .0870, .0560) * k * grow * np.cos(a)], 1)
        L.tube(bag, mat, P, [r * .8] + [r] * 15 + [r * .8], 6, up=(0, 1, 0))
        b.bag(n + '_pied', bag, angle=60)


def braisier(b, q, dressed, hd, p, cut):
    """Plaques de fer noir disjointes sur un feu qui couve : foyer grillagé au poitrail, corne au front,
    fers rougis, crinière et queue dont les pointes brûlent, housse roussie."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large = B.balayer(b, trunk, dressed)
    H.matieres(b, ((22, 19, 19), (54, 47, 44)), rust=.2, thread=(86, 40, 24))
    b.swatches['metal_forge'] = T.Swatch(lambda t: M.iron(t, rgb(22, 21, 22), rgb(62, 58, 56), rgb(58, 30, 19), .16, 7, .7), .18, .12, 1.2, wrap=True, lie='across')
    b.swatches['lueur_foyer'] = T.Swatch(braises, .16, .60, 1.0, wrap=True, lie='across')
    b.swatches['lueur_fer'] = T.Swatch(lambda u, v: L.mix(rgb(96, 26, 6), rgb(152, 84, 30), .5 + .5 * L.gnoise(np.stack([v * 9, u * 3, u * 0], 1).astype(F), 3)), .10, .03, 1.0, unit=True, shade=1.0)
    b.swatches['lueur_meche'] = At.Meches(FLAMMES, long=.34, wide=.060, res=1.4, seed=17, strands=15)
    lit = lambda t, d: braises(t)
    # encolure : lames disjointes de part et d'autre de la crinière
    cou = B.Cou(b)
    side = lambda s: np.interp(s, [.28, .60, .95], [1.62, 1.80, 1.98]).astype(F)
    zone = cou.region(.29, .955, side, .19)
    place = lambda P: (lambda s, a: (s, a * F(.17)))(*cou(P))
    lames = B.Lames(place, np.linspace(.285, .960, 8), cou.long, .016, .0095)
    B.plaque(b, 'tete', 'lueur_lit', head, cou.box(.2, 1.0), lambda P: zone(P) + F(.010), lit, None, 520, (.0, .0045), .0100)
    f_cou, _ = B.plaque(b, 'tete', 'metal_encolure', head, cou.box(.2, 1.0), zone, fer_noir(lames, 5), lames, 1900, (.008, .017), .0056)
    # poitrail
    low, high = [(0, .925), (.55, .945), (1.05, 1.03), (1.65, 1.13)], [(0, 1.185), (.55, 1.235), (1.05, 1.335), (1.65, 1.385)]
    zone_p, angle = B.poitrine(q, low, high, 1.70)
    lo_, hi_ = np.array(low), np.array(high)

    def rang(P):
        a, y = angle(P)
        bas, haut = np.interp(a, lo_[:, 0], lo_[:, 1]).astype(F), np.interp(a, hi_[:, 0], hi_[:, 1]).astype(F)
        return (y - bas) / (haut - bas), a * F(.30)
    lames = B.Lames(rang, np.linspace(-.01, 1.01, 5), .25 * q.Y, .017, .0100)
    box = ((-.42 * q.X, q(0, .86, 0)[1], -1.03 * q.Z), (.42 * q.X, q(0, 1.44, 0)[1], -.24 * q.Z))
    B.plaque(b, 'corps', 'lueur_lit', large, box, lambda P: zone_p(P) + F(.012), lit, None, 620, (.0, .0050), .0110)
    f_poi, _ = B.plaque(b, 'corps', 'metal_poitrail', large, box, zone_p, fer_noir(lames, 6), lames, 1700, (.009, .019), .0064)
    # croupe : lames en éventail depuis la selle
    shape = B.contour(q, [(.36, 1.74), (.35, 1.36), (.40, 1.17), (.56, 1.05), (.76, 1.03), (.93, 1.12), (.99, 1.30), (.99, 1.74)])

    def zone_c(P):
        x, y, z = B.ref(q, P)
        tail = np.sqrt((x * F(q.X)) ** 2 + ((y - F(1.31)) * F(q.Y)) ** 2 + ((z - F(.93)) * F(q.Z)) ** 2)
        return np.maximum(shape(P), F(.115) - tail)

    def eventail(P):
        x, y, z = B.ref(q, P)
        dz, dy = z - F(.06), y - F(1.66)
        return -np.hypot(dz, dy), np.arctan2(-dy, dz) * F(.62)
    lames = B.Lames(eventail, -np.array([.98, .82, .685, .56, .44, .28]), q.Z, .018, .0100)
    box = ((-.42 * q.X, q(0, .98, 0)[1], .30 * q.Z), (.42 * q.X, H.dos(trunk, .5 * q.Z) + .07, 1.02 * q.Z))
    B.plaque(b, 'corps', 'lueur_lit', large, box, lambda P: zone_c(P) + F(.012), lit, None, 620, (.0, .0050), .0110)
    f_cro, _ = B.plaque(b, 'corps', 'metal_croupe', large, box, zone_c, fer_noir(lames, 8), lames, 1900, (.009, .019), .0064)
    # housse roussie
    rag = lambda z_, k: .030 * np.sin(z_ * 31 + k) + .022 * np.sin(z_ * 71 + 2 * k) + .016 * np.sin(z_ * 139 + k)

    def bord(XX, YY, ZZ):
        zz, y = ZZ / q.Z, (YY - q.lo) / q.Y + .80
        return H.boite(zz - .035, y - 1.55 - rag(ZZ, np.where(XX > 0, 1.7, .4)), .345, .62, .03) * q.Z

    def drap(t, inside):
        """Laine cramoisie, brûlée au bord : noir, puis brun, puis un fil de braise."""
        d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
        a = L.fbm(t.P, 9, 4, 6)
        c = L.mix(rgb(52, 13, 14), rgb(82, 24, 22), L.step(-.5, .6, a))
        y = (t.P[:, 1] - q.lo) / q.Y + .80
        for h_, w in ((1.120, .0060), (1.145, .0025)):
            c = L.mix(c, rgb(104, 74, 40), L.step(w + .0012, w - .0012, np.abs(y - h_)) * .85)
        zig = np.abs(((t.P[:, 2] / .062) % 1) - .5) * 2
        c = L.mix(c, rgb(104, 74, 40), L.step(.0075, .0050, np.abs(y - 1.055 - .046 * zig)) * .85)
        low_ = L.step(1.16, .98, y)
        burn = L.step(.062, .010, d + .030 * a) * low_
        c = L.mix(c, rgb(17, 13, 13), burn * .95)
        c = L.mix(c, rgb(146, 56, 16), L.step(.0065, .0015, d + .004 * a) * low_ * .9)
        return H.laine(t, c, .0044, .16)
    H.tapis(b, q, large, 'housse_roussie', drap, z=(-.36, .42), low=.92, tris=1200, t1=.013, inside=bord)
    seat, _ = H.selle(b, q, trunk, 'cuir_siege', H.cuir((20, 17, 18), (52, 45, 43)), tris=1200, pommel=1.55, cantle=1.75)
    arcons(b, q, seat, 'metal_arcon', fer_noir(None, 9), 620)
    H.quartiers(b, q, large, 'cuir_quartier', H.cuir((20, 17, 18), (52, 45, 43), 9), tris=420, low=1.06, z=-.05, half=.125, t=(.013, .027))
    bag, glow = L.Kitbag(), L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_forge', trunk, size=1.05)
    # foyer du poitrail
    c = B.recouvrir(large, f_poi).cast(q(0, 1.055, -1.35), (0, 0, 1))
    n = L.unit(np.array([0, .10, -1.0]))
    c = c + n * .006
    R.tourne(bag, 'metal_forge', c, n, [(-.030, .104), (.016, .104), (.024, .096), (.022, .084), (.004, .078)], 24)
    R.tourne(glow, 'lueur_foyer', c - n * .012, n, [(0, .084), (.012, .062), (.022, .030), (.024, 0)], 16)
    u, v = np.array([1.0, 0, 0]), L.unit(np.cross(n, (1, 0, 0)))
    v = v if v[1] > 0 else -v
    for k in np.arange(-2, 3):
        x = k * .031
        y = math.sqrt(.084 ** 2 - x * x)
        L.tube(bag, 'metal_forge', [c + u * x - v * y + n * .012, c + u * x + n * .026, c + u * x + v * y + n * .012], [.0062, .0070, .0062], 5, n=5)
    for y in (-.036, .036):
        x = math.sqrt(.084 ** 2 - y * y)
        L.tube(bag, 'metal_forge', [c - u * x + v * y + n * .016, c + v * y + n * .032, c + u * x + v * y + n * .016], [.0055, .0062, .0055], 5, n=5)
    for k in range(10):
        a = k * math.tau / 10
        K.dome(bag, 'metal_forge', c + (u * math.cos(a) + v * math.sin(a)) * .098 + n * .021, n, .0066, .6, 6)
    rnd = np.random.default_rng(3)
    for _ in range(7):
        a, r_ = rnd.uniform(0, math.tau), rnd.uniform(0, .050)
        K.ball(glow, 'lueur_foyer', c + (u * math.cos(a) + v * math.sin(a)) * r_ + n * .008, rnd.uniform(.012, .019), n, 4, 6, .8)
    b.lamp('corps', c + n * .26, (1.0, .50, .18), 1.35, 3.4)
    b.lamp('corps', q(-.55, 1.35, .62), (1.0, .46, .15), .70, 2.4)
    # pointes : échine de la croupe, troussequin
    for z_, ln in ((.50, .085), (.62, .100), (.74, .092), (.855, .070)):
        at = f_cro.cast((0, 2.4, z_ * q.Z), (0, -1, 0))
        if at is not None:
            K.spike(bag, 'metal_forge', at, (0, 1, .62), .0135, ln, 6)
    top = seat.cast((0, 2.6, .238 * q.Z), (0, -1, 0))
    for x in (-.075, 0, .075):
        at = seat.cast((x, 2.6, .240 * q.Z), (0, -1, 0))
        K.spike(bag, 'metal_forge', at + (0, .006, 0), (x * 3, 1, .35), .0110, .080 if x else .100, 6)
    b.bag('corps', bag, angle=45)
    b.bag('corps', glow, angle=60)
    # tête : chanfrein cornu
    def crete_(A):
        """Arête du nez et écailles de forge en travers."""
        z_ = A[:, 2]
        ridge = .0075 * np.exp(-(A[:, 0] / .0085) ** 2) * L.step(.10, .16, z_)
        teeth = .0050 * (1 - ((z_ - .22) / .058) % 1) ** 1.4 * L.step(.215, .225, z_)
        return ridge + teeth
    def tole(t, d):
        c_, h_ = fer_noir(None, 11)(t, d)
        A = hd.inv(t.P)
        k = ((A[:, 2] - .22) / .058) % 1
        on = L.step(.215, .225, A[:, 2])
        c_ = c_ * (1 - .45 * on * L.step(.80, 1.0, k))[:, None]
        c_ = L.mix(c_, rgb(100, 94, 88), on * L.step(.10, .02, k) * .6)
        return c_, h_
    f_ch, _ = B.chanfron(b, hd, head, 'metal_chanfron', tole, 1500, relief=crete_, p=p)
    bag, glow = L.Kitbag(), L.Kitbag()
    skin = B.recouvrir(head, f_ch)
    H.bride(b, q, hd, skin, bag, 'cuir_bride', 'metal_forge', wide=.021, brow=False, ring=.028)
    H.renes(b, q, hd, bag, 'cuir_bride', At.reunir(B.recouvrir(head, f_cou), trunk, .03), wide=.020)
    foot = f_ch.cast(hd.at(0, .30, .135), hd.way(0, -1, 0))
    pts = L.spline([foot - hd.way(0, 1, 0) * .010, foot + hd.way(0, .80, .55) * .110, foot + hd.way(0, 1.35, .72) * .185, foot + hd.way(0, 1.60, .62) * .245], 13)
    L.tube(bag, 'metal_forge', pts, np.interp(np.linspace(0, 1, 13), [0, .12, .6, 1], [.0260, .0205, .0130, .0016]), 7, ridge=.10)
    for k in (1, -1):
        for y_, z_, ln, way in ((.080, .030, .070, (.50, .85, .10)), (.098, .085, .058, (.42, .85, .30))):
            at = f_ch.cast(hd.at(.045 * k, y_ + .2, z_), hd.way(0, -1, 0))
            if at is not None:
                K.spike(bag, 'metal_forge', at, hd.way(way[0] * k, way[1], way[2]), .0105, ln, 6)
        K.ball(glow, 'lueur_foyer', hd.at(.0465 * k, .003, .556), .0115 * hd.s, hd.way(k, 0, .3), 4, 7, .8)
    for i in range(7):                                                                             # une pointe par lame, de chaque côté des crins
        s_ = .33 + .0964 * i
        for k in (1, -1):
            at, way = cou.at(s_, .36, k)
            at = f_cou.cast(at, -way, .5)
            if at is not None:
                K.spike(bag, 'metal_forge', at, L.unit(way + np.array([k * .5, .1, .3])), .0100, .052, 5, False)
    b.bag('tete', bag, angle=45)
    b.bag('tete', glow, angle=60)
    b.lamp('tete', hd.at(0, .16, .36), (1.0, .46, .15), .55, 1.7)
    # crins de feu
    both = At.reunir(head, trunk, .03)
    bag, glow = L.Kitbag(), L.Kitbag()
    line = C.crete(b, q, hd, both, 30, .05, .97)
    C.brosse(b, bag, 'criniere', line, (.10, .165, .185, .110), .044, 3, 2, .10, .62, kinds=((0, 1), (1, 2)))
    C.brosse(b, glow, 'lueur_meche', line[1:-1:2], (.13, .215, .235, .145), .036, 5, 2, .13, .80, kinds=((0, 1), (0, 1)))
    b.bag('tete', bag, angle=60)
    b.bag('tete', glow, angle=60)
    bag, glow = L.Kitbag(), L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .90, .048, 40, puff=1.15, wave=1.8)
    C.queue(b, q, glow, 'lueur_meche', trunk, .98, .036, 13, seed=5, puff=1.18, wave=2.2, kinds=(0, 1), stump=False)
    b.bag('corps', bag, angle=60)
    b.bag('corps', glow, angle=60)
    # jambes
    B.jambiere(b, dressed, 'avant_bas', 'metal_jambe', fer_noir(None, 12), .185, b.joint('avant_bas')[1] + .050, 1.35, 260, boss=.012)
    B.jambiere(b, dressed, 'arriere_bas', 'metal_canon', fer_noir(None, 13), .185, b.joint('arriere_bas')[1] - .045, 1.30, 200)
    C.fanons(b, q, dressed, 'criniere', .115, .165, 15)
    fers(b, q, p, 'lueur_fer')


# --- 38.2 : le destrier du nord gelé ------------------------------------------------------------------------

NEIGE = dict(base=(112, 108, 100), top=(100, 97, 91), under=(122, 118, 110), leg=(104, 100, 94), skull=(108, 104, 97), cheek=(120, 116, 108), muzzle=(84, 76, 74), ring=(56, 50, 48), mane=(120, 117, 110),
             blanc=(130, 128, 122), pommes=.38, pomme=(124, 121, 114), maille=(84, 84, 86), sheen=.12, tips=.14)
BLANCHE = At.Palette.of((90, 87, 81), (110, 107, 100), (126, 123, 116), (136, 134, 128), root=.66)
BRONZE_BAS, BRONZE = rgb(58, 40, 24), rgb(120, 88, 50)


def bronze(lames=None, seed=5, frost=.55, hd=None):
    """Bronze battu, patine verte dans les creux, givre sur ce qui regarde le ciel."""
    def paint(t, d):
        c, h = M.iron(t, BRONZE_BAS, BRONZE, rgb(50, 74, 64), .30, seed, .8)
        c = L.mix(c, np.minimum(BRONZE * 1.35, 200), B.bourrelet(d, .006, .0036) * .55)
        if hd is not None:                                                                         # chanfrein : entrelacs le long du nez
            A = hd.inv(t.P)
            v = A[:, 0] / .046 + .5
            on, rise = H.tresse(A[:, 2] / .088, (v - .5) / .92 + .5, 1.0, .125, 3, .33)
            zone = L.step(.185, .200, A[:, 2]) * L.step(.452, .438, A[:, 2]) * L.step(.52, .47, np.abs(v - .5))
            c = L.mix(c, BRONZE_BAS * .50, zone * (1 - on) * .80)
            c = L.mix(c, BRONZE * (1.0 + .45 * rise)[:, None], zone * on * .85)
            h = h + .0020 * rise * zone * on
            for e in (.0245, .0285):
                line = L.step(.0016, .0008, np.abs(np.abs(A[:, 0]) - e)) * L.step(.18, .19, A[:, 2]) * L.step(.462, .452, A[:, 2])
                c = L.mix(c, BRONZE_BAS * .45, line * .8)
        return B.givre(t, c, h, frost, seed=seed)
    return paint


def glacons(bag, mat, field, line, seed=3, long=(.030, .085), r=.0068, lift=.004, keep=.8):
    """Glaçons pendus à un bord."""
    rnd = np.random.default_rng(seed)
    N = field.normal(line, .03).astype(float)
    for p_, m in zip(line, N):
        if rnd.random() > keep:
            continue
        ln = rnd.uniform(*long)
        R.cristal(bag, mat, p_ + m * lift, L.unit(np.array([0, -1.0, 0]) + m * .06 + rnd.normal(0, .03, 3)), r * rnd.uniform(.7, 1.2) * (ln / .06) ** .4, ln, int(rnd.integers(1 << 20)), 5, .70, .45)


def pierre(bag, at, normal, r=.020, mat='lueur_lune', ring='metal_bronze'):
    """Pierre de lune sertie de bronze."""
    at, n = np.asarray(at, float), L.unit(normal)
    R.tourne(bag, ring, at, n, [(-.004, r * 1.42), (.004, r * 1.42), (.0085, r * 1.22), (.0070, r * .98)], 14)
    K.dome(bag, mat, at + n * .004, n, r, .62, 10, 3)


def nord(b, q, dressed, hd, p, cut):
    """Armure de lamelles de bronze lacées de cuir rouge, jupe de mailles d'où pendent des glaçons, col de
    loup, chanfrein à sourcils gravé d'entrelacs, pierres de lune, longue crinière blanche nattée."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large = B.balayer(b, trunk, dressed)
    H.matieres(b, ((54, 26, 20), (98, 48, 36)), thread=(126, 106, 74))
    b.swatches['metal_bronze'] = T.Swatch(lambda t: M.iron(t, BRONZE_BAS, BRONZE, rgb(50, 74, 64), .22, 5, .6), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['lueur_lune'] = T.Swatch(lambda t: (L.mix(rgb(56, 92, 128), rgb(132, 150, 164), L.step(.045, .0, t.S)), np.zeros(len(t), F)), .06, .16, 1.0, shade=1.0)
    b.swatches['lueur_glace'] = R.glace((16, 44, 66), (44, 84, 108), (112, 138, 152), 5)
    b.swatches['loup'] = At.Meches(At.Palette(((34, 32, 32), (84, 80, 76)), ((44, 42, 41), (112, 108, 101)), ((60, 57, 54), (134, 131, 124))), long=.12, wide=.045, res=1.4, seed=14, strands=8)
    b.swatches['natte'] = T.Swatch(C.natte_tile(((76, 73, 67), (102, 99, 92), (122, 119, 112), (134, 132, 126)), 9), .22, .06, 1.35, unit=True)
    # lamelles : du poitrail à la croupe, puis la jupe de mailles
    rows = np.array([.0, .115, .185, .255, .325, .395, .465, .535, .605, .675]) * 1.0
    skirt = .815

    def rangees(P):
        s = B.descente(q, P)
        z_ = P[:, 2]
        return -s, np.where(s < rows[4], z_, B.autour(q, P))
    lames = B.Lames(rangees, np.concatenate([[-skirt - .02], -rows[::-1]]), 1.0, .011)
    neck = np.array([(0, 1.175), (.55, 1.225), (1.05, 1.33), (1.75, 1.60)])

    def zone(P):
        x, y, z = B.ref(q, P)
        a = np.arctan2(np.abs(x) * F(1.10), -(z + F(.42)))
        d = B.descente(q, P) - F(skirt) + F(.012) * np.sin(B.autour(q, P) * F(41))
        d = np.maximum(d, np.where(a < 1.75, (y - np.interp(a, neck[:, 0], neck[:, 1]).astype(F)) * F(q.Y), F(-1)))
        d = np.maximum(d, -H.boite(z - .015, y - 1.80, .295, .60, .05) * F(q.Z))                     # place de la selle et de sa peau
        d = np.maximum(d, np.maximum(F(-1.02) - z, z - F(.97)) * F(q.Z))
        tail = np.sqrt((x * F(q.X)) ** 2 + ((y - F(1.31)) * F(q.Y)) ** 2 + ((z - F(.93)) * F(q.Z)) ** 2)
        return np.maximum(d, F(.105) - tail).astype(F)

    def armure(t, d):
        """Lamelles, puis mailles sous la dernière rangée."""
        k, up, u, near, high = lames(t.P)
        c, h = B.lamelles(t, lames, (rgb(56, 39, 24), rgb(114, 84, 48)), (96, 34, 26), .038, 2)
        s = B.descente(q, t.P)
        m = s > rows[-1]
        if m.any():
            tm = t.part(m)
            cm, hm = B.mailles(tm, u[m], s[m], (24, 25, 28), (92, 94, 97), .0150)
            c[m], h[m] = cm, hm
            c = c * (1 - .45 * L.step(rows[-1] + .022, rows[-1], s) * m)[:, None]
        c = L.mix(c, BRONZE * .9, L.step(.0085, .0065, d) * L.step(-.0005, .0005, d) * (~m))
        return B.givre(t, c, h, .62)
    box = ((-.44 * q.X, q(0, .80, 0)[1], -1.10 * q.Z), (.44 * q.X, H.dos(trunk, -.36 * q.Z) + .09, 1.03 * q.Z))
    f_arm, _ = B.plaque(b, 'corps', 'metal_lamelles', large, box, zone, armure, lames, 3400, (.003, .013), .0076, drop=q(0, .98, 0)[1], r=.0035, keep=lambda P: P[:, 1] < q(0, .93, 0)[1])
    over = B.recouvrir(large, f_arm)
    # encolure : quatre bandes de lamelles sous la crinière
    cou = B.Cou(b)
    lames_c = B.Lames(lambda P: (lambda s, a: (s, a * F(.17)))(*cou(P)), np.linspace(.335, .925, 8), cou.long, .011)
    f_cou, _ = B.plaque(b, 'tete', 'metal_gorgerin', head, cou.box(.25, 1.0), cou.region(.34, .92, lambda s: np.interp(s, [.34, .6, .92], [1.70, 1.92, 2.05]).astype(F), .16),
                        lambda t, d: B.givre(t, *B.lamelles(t, lames_c, (rgb(56, 39, 24), rgb(114, 84, 48)), (96, 34, 26), .036, 6), .45), lames_c, 1300, (.003, .012), .0062)
    # peau de loup sous la selle
    wavy = lambda XX, YY, ZZ: H.boite(ZZ / q.Z - .02, (YY - q.lo) / q.Y + .80 - 1.70 - .026 * np.sin(ZZ * 19 + np.sign(XX)) - .016 * np.sin(ZZ * 43), .315, .56, .09) * q.Z

    def peau(t, inside):
        hair = L.gnoise((t.P * np.array([60, 14, 150], F)).astype(F), 5) + .6 * L.gnoise((t.P * np.array([130, 30, 330], F)).astype(F), 6)
        c = L.mix(rgb(56, 53, 51), rgb(104, 100, 94), L.step(-.6, .6, hair + .5 * L.fbm(t.P, 5, 2, 3)))
        return c, .0008 * hair
    H.tapis(b, q, over, 'loup_selle', peau, z=(-.31, .35), low=1.12, tris=900, t1=.026, inside=wavy)
    fur = L.Kitbag()
    zs = np.linspace(-.27, .31, 21)
    line = over.settle(np.array([q(s_ * .27, 1.180 + .026 * math.sin(z_ * 19 * q.Z + s_), z_) for s_ in (-1, 1) for z_ in zs]), .016)
    C.pendre(fur, 'loup', over, line, .085, .044, L.unit(over.normal(line, .02) * .5 + np.array([0, -.8, 0])), .014, 3, .3, .5, 8, True, .30, .9, (0, 1, 2))
    # col de loup à la base de l'encolure
    o, ax, up, w, *_ = C.coupe(b, q, p)
    for r_, (back, ln, seed) in enumerate(((.030, .150, 3), (.075, .165, 4), (.120, .170, 5))):
        P, out = R.tour([over], o - ax * back, ax, up, 40 - 4 * r_, .004, .7, 4)
        N = L.unit(out * .9 - ax * .25)
        C.pendre(fur, 'loup', over, P, ln, .052, N, .016 - .003 * r_, 3, .3, .9, seed, r_ == 2, .30, .55, (0, 1, 1, 2), fall=L.unit(-ax * .85 + np.array([0, -.55, 0])))
    b.bag('corps', fur, angle=60, fix=False)
    # selle
    seat, _ = H.selle(b, q, trunk, 'cuir_siege', H.cuir((50, 25, 20), (96, 48, 36)), tris=1200, pommel=1.45, cantle=1.55, lift=.018)
    arcons(b, q, seat, 'metal_arcon', bronze(None, 9, .5), 560)
    bag, ice = L.Kitbag(), L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_bronze', trunk, size=1.05)
    c = over.cast(q(0, 1.085, -1.35), (0, 0, 1))
    n = L.unit(np.array([0, .12, -1.0]))
    R.tourne(bag, 'metal_bronze', c + n * .012, n, [(-.030, .066), (.006, .066), (.010, .060), (.006, .052), (.008, .036), (.014, .030)], 22)
    for k in range(8):
        a = k * math.tau / 8
        K.dome(bag, 'metal_bronze', c + n * .019 + np.array([math.cos(a), math.sin(a), 0]) * .044, n, .0060, .7, 6, 1)
    pierre(bag, c + n * .022, n, .026)
    b.lamp('corps', c + n * .30, (.50, .76, 1.0), 1.10, 3.0)
    # glace : glaçons de la jupe, cristaux sur la croupe et l'épaule
    hem = []
    for a in np.linspace(0, math.tau, 64, endpoint=False):
        d = np.array([math.sin(a), 0, math.cos(a)])
        base = np.array([0, q(0, 1.621 - skirt / q.Y + .016, 0)[1], np.clip(d[2] * 1.4, -.52, .52) * q.Z])
        h = f_arm.cast(base + d * 1.0, -d, 1.4)
        if h is not None and abs(d[0]) + abs(d[2]) > 0:
            hem.append(h)
    glacons(ice, 'lueur_glace', large, np.array(hem) - (0, .010, 0), 3, keep=.62)
    for k, (at, way, size) in enumerate((((-.10, 1.60, .74), (-.35, 1, .30), .110), ((.12, 1.60, .66), (.40, 1, .25), .090), ((-.24, 1.42, -.42), (-.75, .85, -.10), .100), ((.24, 1.42, -.42), (.75, .85, -.10), .100))):
        R.grappe(ice, 'lueur_glace', over, over.settle(q(*at), .0)[0], way, size, 6, 3 + k, .6, .15)
    b.lamp('corps', q(-.60, 1.40, .55), (.50, .76, 1.0), .55, 2.2)
    b.bag('corps', bag, angle=45)
    b.bag('corps', ice, angle=30)
    # tête : chanfrein à sourcils
    brow = L.spline([(.006, .110, .205), (.034, .108, .172), (.066, .090, .160), (.090, .056, .188), (.094, .030, .232)], 22)

    def sourcils(A):
        P = np.stack([np.abs(A[:, 0]), A[:, 1], A[:, 2]], 1).astype(F)
        d, at = L.seg_dist(P, brow)
        arc = .0100 * np.sqrt(np.clip(1 - (d / .0135) ** 2, 0, 1)) * (.86 + .14 * np.sin(at * 420))
        nose = .0060 * np.exp(-(A[:, 0] / .030) ** 4) * L.step(.17, .20, A[:, 2])
        return arc + nose
    f_ch, _ = B.chanfron(b, hd, head, 'metal_chanfron', bronze(None, 11, .34, hd), 1600, relief=sourcils, p=p, nose=.495,
                         low=[(-.03, .004), (.02, -.030), (.10, -.070), (.17, -.082), (.23, -.060), (.28, -.022), (.34, -.004), (.42, .002), (.50, .012)])
    bag, ice = L.Kitbag(), L.Kitbag()
    skin = B.recouvrir(head, f_ch)
    H.bride(b, q, hd, skin, bag, 'cuir_bride', 'metal_bronze', wide=.021, brow=False, ring=.028)
    H.renes(b, q, hd, bag, 'cuir_bride', At.reunir(B.recouvrir(head, f_cou), over, .03), wide=.019)
    pt = f_ch.cast(hd.at(0, .30, .118), hd.way(0, -1, 0))
    pierre(bag, pt, hd.way(0, 1, .28), .021)
    for k in (1, -1):
        pt = f_ch.settle(hd.at(.098 * k, .022, .246), .001)[0]
        pierre(bag, pt, f_ch.normal(pt, .02)[0], .0095)
        pt = f_ch.cast(hd.at(.040 * k, .30, .040), hd.way(0, -1, 0))
        R.grappe(ice, 'lueur_glace', f_ch, pt, hd.way(.28 * k, 1, -.30), .085, 5, 11 + k, .5, .16)
    b.lamp('tete', hd.at(0, .24, .26), (.50, .76, 1.0), .55, 1.7)
    # glace de la barbe
    chin = np.array([hd.at(x, -.098, z_) for x, z_ in ((-.020, .470), (.018, .490), (-.004, .515), (.010, .450), (-.012, .540))])
    for k, at in enumerate(chin):
        R.cristal(ice, 'lueur_glace', head.settle(at, -.004)[0], (0, -1, 0), .0062, (.055, .042, .070, .036, .046)[k], 40 + k, 5, .7, .45)
    b.bag('tete', bag, angle=45)
    b.bag('tete', ice, angle=30)
    # crinière blanche et nattes à anneaux
    both = At.reunir(B.recouvrir(head, f_cou), over, .03)
    bag = L.Kitbag()
    line = C.crete(b, q, hd, At.reunir(head, trunk, .03), 26, .02, .93)
    C.criniere(b, bag, 'criniere', both, line, (.25, .37, .43, .33), .050, 3, both=.16, guide=C.derriere(hd), steps=5, curl=.16, wave=.30)
    C.toupet(b, hd, bag, 'criniere', skin, .13, 10)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    for k, i in enumerate((4, 10, 16, 21)):
        a = line[i] + np.array([-.016, .004, 0])
        ln = (.36, .47, .52, .44)[k]
        mid = [both.settle(a + np.array([-.055, -ln * u_, .010 * u_]), .034)[0] for u_ in (.30, .65, 1.0)]
        C.natte(bag, 'natte', [a, *mid], .0165, 9, ('metal_bronze', 1.25), .085, .026, 3 + k, tip_mat='criniere')
        for u_ in (.42,):
            c = mid[0] * .6 + mid[1] * .4
            d = L.unit(mid[1] - mid[0])
            L.tube(bag, 'metal_bronze', [c - d * .014, c - d * .006, c + d * .006, c + d * .014], [.0185, .0215, .0215, .0185], 9, up=both.normal(c, .02)[0])
    b.bag('tete', bag, angle=55)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .98, .050, 46, puff=1.20, tie=.18, wave=1.4)
    root = q(0, 1.375, .905) + np.array([0, -.10 - .98 * .18, .10 * 1.20])
    L.tube(bag, 'metal_bronze', [root + (0, h, 0) for h in (.030, .018, -.010, -.022)], np.array([.036, .042, .042, .036]), 12)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .15, .19, 18, .021)


# --- 38.3 : le destrier de parade ------------------------------------------------------------------------------

BAI = dict(base=(84, 47, 27), top=(62, 35, 22), under=(108, 66, 41), leg=(26, 21, 19), skull=(74, 41, 25), cheek=(96, 56, 34), muzzle=(38, 29, 27), ring=(32, 23, 19), mane=(22, 18, 17),
           blanc=(126, 120, 110), balzanes={'arriere': .19, 'avant': .16}, sheen=.40, gloss=(24, 18, 13), tips=.10)
NOIRE = At.Palette.of((22, 19, 18), (32, 27, 25), (46, 39, 35), (66, 54, 46), root=.60)
PIN, IVOIRE = rgb(26, 50, 39), rgb(118, 111, 93)
OR, OR_BAS = Z.OR, Z.OR_BAS


def acier(lames=None, seed=3, flutes=None, gold=.0115, crest=None):
    """Acier poli à cannelures, bordé d'or ; flutes(P) : 0 à 1 sur les arêtes ; crest(P) : or au milieu."""
    def paint(t, d):
        a = L.fbm(t.P, 8, 3, seed)
        c = L.mix(rgb(66, 70, 77), rgb(100, 105, 112), L.step(-.5, .6, a + .5 * t.N[:, 1]))
        c = c * (1 + .05 * L.gnoise((t.P * np.array([70, 460, 70], F)).astype(F), seed + 1))[:, None]
        h = np.zeros(len(t), F)
        if flutes is not None:
            w = flutes(t.P)
            c = c * (.74 + .44 * w)[:, None]
            h = h + .0026 * w
        e = d
        if lames is not None:
            k, up, u, near, high = lames(t.P)
            c = c * (1 - .50 * L.step(.80, 1.0, up))[:, None]
            e = np.minimum(d, up * high)
        band_ = L.step(gold + .0010, gold - .0010, e)
        if crest is not None:
            band_ = np.maximum(band_, crest(t.P))
        rope = .5 + .5 * np.sin((t.P[:, 0] + t.P[:, 1] * 1.3 + t.P[:, 2]) * 520)
        c = L.mix(c, L.mix(OR_BAS * 1.15, OR * 1.12, .35 + .65 * rope), band_)
        c = c * (1 - .55 * L.step(.0022, .0008, np.abs(e - gold - .0012)))[:, None]
        return c, h + .0010 * band_
    return paint


def panache(bag, at, up, back, colors=('plume_ivoire', 'plume_verte'), size=.30, seed=2):
    """Cimier : plumes d'autruche en gerbe, qui retombent vers l'arrière."""
    at, u, w = np.asarray(at, float), L.unit(up), L.unit(back)
    s = np.cross(u, w)
    rnd = np.random.default_rng(seed)
    for k, (x, lean, ln) in enumerate(((0, .15, 1.0), (-.20, .32, .90), (.20, .32, .90), (-.36, .60, .74), (.36, .60, .74), (0, .72, .82), (0, -.16, .74))):
        way = L.unit(u + s * x + w * lean)
        R.grande_plume(bag, colors[k % len(colors)], at, way, L.unit(-w + u * .2 + s * x * .5), size * ln, .078, bow=-.42 if lean < 0 else .46, side=rnd.uniform(-.08, .08), fold=.38, n=8, blunt=.96, bare=.06)


def grelot(bag, at, r=.0125, mat='metal_or'):
    at = np.asarray(at, float)
    H.anneau(bag, mat, at + (0, r * 1.25, 0), (1, 0, 0), r * .42, r * .16, 7, 4)
    K.ball(bag, mat, at, r, (0, 1, 0), 5, 8)
    L.tube(bag, 'metal_fer', [at + (0, -r * .55, -r * .82), at + (0, -r * 1.02, 0), at + (0, -r * .55, r * .82)], [r * .12] * 3, 4)


def gland(bag, at, long=.062, r=.013, mat='gland', knob='metal_or'):
    """Gland de soie : une boule d'or et sa jupe de fils."""
    at = np.asarray(at, float)
    K.ball(bag, knob, at, r * .85, (0, 1, 0), 4, 7)
    prof = [(r * .5, r * .55), (r * 1.2, r * .95), (long * .55, r * 1.10), (long, r * 1.35), (long * .96, r * .4)]
    d = np.array([0, -1.0, 0])
    a = np.arange(8) / 8 * math.tau
    ring = np.stack([np.cos(a), a * 0, np.sin(a)], 1)
    P = np.array([at + d * h + ring * k * (1 + .12 * (np.arange(8) % 2)[:, None]) for h, k in prof])
    bag.grid(mat, P, np.linspace(0, 1, len(prof)), np.linspace(0, 1, 9), closed=True, caps=True)


def parade(b, q, dressed, hd, p, cut):
    """Le cheval du tournoi : caparaçon matelassé vert sapin et ivoire, acier poli cannelé bordé d'or,
    cimier de plumes, sapin d'or, glands et grelots."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large = B.balayer(b, trunk, dressed)
    H.matieres(b, ((30, 44, 36), (54, 76, 62)), thread=(128, 100, 52))
    b.swatches['metal_or'] = T.Swatch(Z.dorure(), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['metal_poli'] = T.Swatch(lambda t: M.iron(t, rgb(66, 70, 77), rgb(104, 109, 116), rgb(60, 62, 66), .05, 4, .2), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['cuir_bride'] = T.Swatch(Z.cuir_orne(.024, .034, 2, 4, ((20, 38, 30), (38, 64, 50))), .36, .036, 1.4, wrap=True, lie='across', v0=-.018, over=.08)
    b.swatches['plume_ivoire'] = T.Swatch(R.penne((112, 106, 92), (138, 133, 121), quill=(110, 98, 78), seed=2), .30, .075, 1.1, unit=True)
    b.swatches['plume_verte'] = T.Swatch(R.penne((22, 50, 38), (48, 88, 68), quill=(70, 80, 60), seed=3), .30, .075, 1.1, unit=True)
    b.swatches['gland'] = T.Swatch(lambda u, v: L.mix(IVOIRE * .62, IVOIRE * 1.12, .5 + .5 * np.sin(u * 60 + 1.5 * np.sin(v * 5))), .07, .08, 1.1, unit=True)
    feston = .1165

    def bas(x, z):
        """Bas du caparaçon : plus haut devant et derrière, festonné."""
        P = np.stack([x * q.X, x * 0, z * q.Z], 1).astype(F)
        u = B.autour(q, P)
        h = np.interp(z, [-.95, -.62, -.36, -.10, .16, .40, .66, .95], [.915, .860, .760, .705, .705, .760, .850, .900]).astype(F)
        return h + F(.026) * (1 - np.abs(np.cos(u / F(feston) * F(math.pi)))) ** F(1.0)
    neck = [(0, 1.205), (.55, 1.255), (1.05, 1.365), (1.75, 1.62)]

    def caparacon(t, d):
        """Soie matelassée en losanges, un petit sapin d'or dans chacun ; damier et galon d'or au bas."""
        x, y, z = B.ref(q, t.P)
        u, s = B.autour(q, t.P), B.descente(q, t.P)
        u = np.where(s < .25, t.P[:, 2], u)
        g = .098
        a, c_ = (u + s) / g, (u - s) / g
        fa, fc = a % 1, c_ % 1
        seam = np.minimum(np.minimum(fa, 1 - fa), np.minimum(fc, 1 - fc)) * g * .707
        puff = L.step(.0, .022, seam)
        c = L.mix(PIN * .82, PIN * 1.30, L.step(-.4, .6, L.fbm(t.P, 6, 3, 4) + .5 * puff))
        c = c * (.62 + .44 * puff)[:, None]
        # sapin au cœur de chaque losange
        ca, cc = (np.floor(a) + .5) * g, (np.floor(c_) + .5) * g
        du, ds = u - (ca + cc) / 2, s - (ca - cc) / 2
        fir = H.sapin(du / .050, .5 - ds / .050) * t.fine(.010)
        # grand écu sur la hanche
        ex, ey = (z - F(.560)) * F(q.Z), (y - F(1.105)) * F(q.Y)
        r = np.hypot(ex, ey)
        out_ = L.step(.118, .124, r)
        c = L.mix(c, OR * .95, fir * out_ * L.step(.075, .085, d))
        c = L.mix(c, IVOIRE, L.step(.115, .111, r))
        inner = c.copy()
        inner = Z.embleme(inner, ex, ey, .104, PIN * 1.15)
        c = np.where((r < .112)[:, None], inner, c)
        c = L.mix(c, OR, L.step(.0055, .0040, np.abs(r - .114)))
        # bordure : or, damier, or
        cell = .0235
        dd = d - .010
        chk = ((np.floor(u / cell) + np.floor(dd / cell)) % 2)
        zone = L.step(.009, .011, d) * L.step(.058, .056, d)
        c = L.mix(c, np.where((chk > 0)[:, None], IVOIRE, PIN * .95), zone)
        for a0, a1 in ((-.01, .0095), (.0565, .0640)):
            c = L.mix(c, OR * (.85 + .25 * np.sin(u * 700))[:, None], L.step(a0 - .001, a0 + .001, d) * L.step(a1 + .001, a1 - .001, d))
        flat = L.step(.064, .070, d) * out_
        w = np.sin(u / .0030 * math.pi) * np.sin(s / .0030 * math.pi) * t.fine(.0042)
        shade = L.fbm(t.P, 10, 3, 9)
        return c * (1 + .06 * w + .08 * shade)[:, None], .0034 * puff * flat + .0003 * w
    f_cap, _ = B.housse(b, q, large, 'soie_caparacon', caparacon, bas, neck, 3000, drop=1.02, flare=.030, waves=.012)
    over = B.recouvrir(large, f_cap)
    # poitrail cannelé
    low, high = [(0, .955), (.55, .985), (1.05, 1.09), (1.60, 1.20)], [(0, 1.215), (.55, 1.265), (1.05, 1.355), (1.60, 1.400)]
    zone_p, angle = B.poitrine(q, low, high, 1.60)

    def rayons(P):
        a, y = angle(P)
        k = np.arctan2(a * F(.30), F(1.42) - y) * F(26 / math.pi)
        return (np.abs(np.cos(k * F(math.pi))) ** F(1.6)).astype(F)
    lo_, hi_ = np.array(low), np.array(high)

    def rang(P):
        a, y = angle(P)
        bas_, haut = np.interp(a, lo_[:, 0], lo_[:, 1]).astype(F), np.interp(a, hi_[:, 0], hi_[:, 1]).astype(F)
        return (y - bas_) / (haut - bas_), a * F(.30)
    lames = B.Lames(rang, np.array([-.01, .24, .48, 1.01]), .26 * q.Y, .012)
    box = ((-.44 * q.X, q(0, .90, 0)[1], -1.07 * q.Z), (.44 * q.X, q(0, 1.46, 0)[1], -.24 * q.Z))
    f_poi, _ = B.plaque(b, 'corps', 'metal_poitrail', over, box, zone_p, acier(lames, 3, rayons), lames, 1500, (.003, .013), .0064)
    # croupière : quatre lames sur le haut de la croupe
    shape = B.contour(q, [(.37, 1.76), (.37, 1.40), (.46, 1.31), (.66, 1.27), (.86, 1.29), (.985, 1.36), (1.0, 1.76)])

    def zone_c(P):
        x, y, z = B.ref(q, P)
        tail = np.sqrt((x * F(q.X)) ** 2 + ((y - F(1.31)) * F(q.Y)) ** 2 + ((z - F(.93)) * F(q.Z)) ** 2)
        return np.maximum(shape(P), F(.115) - tail)

    def eventail(P):
        x, y, z = B.ref(q, P)
        return -(z + F(.55) * np.abs(x) ** 2 * 3), x * F(q.X)
    lames_c = B.Lames(eventail, -np.array([1.25, .84, .69, .54, .35]), q.Z, .013)
    ribs = lambda P: (np.abs(np.cos(np.arctan2(P[:, 0], F(.16)) * F(8.0))) ** F(1.6)).astype(F)
    box = ((-.42 * q.X, q(0, 1.20, 0)[1], .30 * q.Z), (.42 * q.X, H.dos(trunk, .5 * q.Z) + .08, 1.03 * q.Z))
    f_cro, _ = B.plaque(b, 'corps', 'metal_croupe', over, box, zone_c, acier(lames_c, 5, ribs), lames_c, 1100, (.003, .013), .0064)
    # selle de velours, arçons d'acier
    seat, _ = H.selle(b, q, trunk, 'velours_siege', H.cuir((19, 38, 30), (40, 68, 53), worn=.25), tris=1200, pommel=1.50, cantle=1.65, lift=.020)
    arcons(b, q, seat, 'metal_arcon', acier(None, 6), 560)
    H.quartiers(b, q, over, 'cuir_quartier', H.cuir((19, 38, 30), (40, 68, 53), 9, worn=.25), tris=420, low=1.06, z=-.05, half=.125, t=(.003, .015))
    bag = L.Kitbag()
    H.etriers(b, q, bag, 'cuir_bride', 'metal_or', over, size=1.05)
    c = f_poi.cast(q(0, 1.125, -1.35), (0, 0, 1))                                                    # écusson d'or au milieu du poitrail
    n = L.unit(np.array([0, .10, -1.0]))
    R.tourne(bag, 'metal_or', c, n, [(-.012, .064), (.006, .064), (.010, .058), (.006, .050), (.010, .030), (.013, 0)], 22)
    v = L.unit(np.cross(n, (1, 0, 0)))
    v = v if v[1] > 0 else -v
    for k, (y_, w_) in enumerate(((-.026, .034), (-.008, .027), (.010, .019))):                         # sapin en relief, trois étages
        T3 = [c + n * .012 + v * y_ + np.array([s_ * w_, 0, 0]) for s_ in (-1, 1)] + [c + n * .012 + v * (y_ + .026)]
        m = sum(T3) / 3 + n * .009
        bag.add('metal_or', np.array(T3 + [m]), [(0, 1, 3), (1, 2, 3), (2, 0, 3)] if np.cross(T3[1] - T3[0], m - T3[0]) @ n > 0 else [(1, 0, 3), (2, 1, 3), (0, 2, 3)], [(.02, .02)] * 9)
    zs = np.linspace(-1.35, 1.35, 13)                                                                  # grelots sous le poitrail
    for a in zs:
        s_ = 1 if a >= 0 else -1
        y_ = float(np.interp(abs(a), lo_[:, 0], lo_[:, 1]))
        d = L.unit(np.array([math.sin(a) / 1.10 * q.X, 0, -math.cos(a) * q.Z]))
        at = f_poi.cast(np.array([0, q(0, y_ + .012, 0)[1], -.42 * q.Z]) + d * .95, -d, .9)
        if at is not None:
            grelot(bag, at + d * .010 + (0, -.030, 0), .0135)
    for u_ in np.arange(-15, 16):                                                                       # un gland à chaque pointe du feston
        for s_ in (-1, 1):
            arc = (u_ + .5) * feston
            half = .50 * q.Z
            if abs(arc) <= half:
                o_, d = np.array([0, 0, arc - .03 * q.Z]), np.array([s_, 0, 0.0])
            else:
                g = (abs(arc) - half) / .34
                if g > 1.42:
                    continue
                o_, d = np.array([0, 0, math.copysign(half, arc) - .03 * q.Z]), np.array([s_ * math.cos(g), 0, math.copysign(math.sin(g), arc)])
            for y_ in np.arange(.66, .98, .010):
                at = f_cap.cast(o_ + np.array([0, q(0, y_, 0)[1], 0]) + d * 1.1, -d, 1.1)
                if at is not None:
                    gland(bag, at - (0, .006, 0) + d * -.004, .055, .0115)
                    break
    b.bag('corps', bag, angle=45)
    # encolure : lames d'acier à arête, fermées sur la crête
    cou = B.Cou(b)
    side = lambda s: np.interp(s, [.28, .60, .95], [1.45, 1.66, 1.90]).astype(F)
    lames_e = B.Lames(lambda P: (lambda s, a: (s, a * F(.17)))(*cou(P)), np.linspace(.285, .965, 9), cou.long, .013)
    arete = lambda P: F(.012) * np.exp(-(P[:, 0] / F(.012)) ** 2)
    raies = lambda P: (np.abs(np.cos(cou(P)[1] * F(9.0))) ** F(1.6)).astype(F)
    f_cou, _ = B.plaque(b, 'tete', 'metal_encolure', head, cou.box(.2, 1.0), cou.region(.29, .96, side), acier(lames_e, 7, raies, .0095, lambda P: L.step(.0075, .0055, np.abs(P[:, 0])) * (P[:, 1] > b.neck[1])), lames_e, 1900, (.006, .015), .0058, relief=arete)
    # tête : chanfrein, rosace, cimier
    ridge = lambda A: .0080 * np.exp(-(A[:, 0] / .0100) ** 2) * L.step(.13, .18, A[:, 2]) + .0030 * np.abs(np.cos(np.clip(A[:, 0] / .024, -2.5, 2.5) * math.pi)) * L.step(.24, .28, A[:, 2])
    f_ch, _ = B.chanfron(b, hd, head, 'metal_chanfron', acier(None, 8, None, .0095, lambda P: (lambda A: L.step(.0075, .0055, np.abs(A[:, 0])) * L.step(.17, .18, A[:, 2]))(hd.inv(P))), 1500, relief=ridge, p=p)
    bag = L.Kitbag()
    skin = B.recouvrir(head, f_ch)
    H.bride(b, q, hd, skin, bag, 'cuir_bride', 'metal_or', wide=.024, brow=False, ring=.028, stud=('metal_or', .060, .0056))
    H.renes(b, q, hd, bag, 'cuir_bride', At.reunir(B.recouvrir(head, f_cou), over, .03), wide=.024)
    pt = f_ch.cast(hd.at(0, .30, .150), hd.way(0, -1, 0))
    nn = hd.way(0, 1, .30)
    R.tourne(bag, 'metal_or', pt, nn, [(-.004, .036), (.004, .036), (.008, .032), (.005, .026), (.012, .016), (.016, .007), (.016, 0)], 18)
    foot = f_ch.cast(hd.at(0, .30, .040), hd.way(0, -1, 0))
    u_ = hd.way(0, 1, -.38)
    R.tourne(bag, 'metal_or', foot - u_ * .006, u_, [(0, .026), (.008, .026), (.014, .017), (.040, .013), (.052, .019), (.060, .019), (.058, .012)], 14)
    b.bag('tete', bag, angle=45)
    bag = L.Kitbag()
    panache(bag, foot + u_ * .048, L.unit(u_ * .8 + np.array([0, .6, 0])), (0, .10, 1.0))
    b.bag('tete', bag, angle=70)
    # queue nouée
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .90, .048, 44, puff=1.12, tie=.22)
    b.bag('corps', bag, angle=60)
    bag = L.Kitbag()
    root = q(0, 1.375, .905) + np.array([0, -.10 - .90 * .22, .10 * 1.12])
    L.tube(bag, 'metal_or', [root + (0, h, 0) for h in (.030, .018, -.010, -.022)], np.array([.034, .040, .040, .034]), 12)
    b.swatches['soie_ruban'] = T.Swatch(Y.soie((26, 54, 42), (128, 100, 52)), .22, .030, 1.2, wrap=True, lie='across', v0=-.015, over=.08)
    Y.noeud(bag, 'soie_ruban', root + (0, .004, .040), (0, 0, 1), (0, 1, 0), .062, .24, 4)
    b.bag('corps', bag, angle=50)
    B.jambiere(b, dressed, 'avant_bas', 'metal_jambe', acier(None, 12, None, .008), .185, b.joint('avant_bas')[1] + .050, 1.35, 260, boss=.012)
    C.fanons(b, q, dressed, 'criniere', .09, .150, 15, .018)


MODELS = {
    '38.1': dict(colors=CHARBON, mane=SUIE, after=braisier, bulk=1.02, neck=1.10, arch=1.20, chest=1.06, muscle=1.08, eye=((168, 92, 30), (112, 32, 8)), eye_mat='lueur_oeil', eye_dim=.80, ear=.95, ear_in=(30, 24, 24), ear_hair=(60, 52, 50),
                 rim=(8, 7, 7), nose=(28, 24, 25), hoof_dark=(18, 16, 17), hoof_light=(54, 48, 46), tris=dict(corps=3600, tete=5000)),
    '38.2': dict(colors=NEIGE, mane=BLANCHE, after=nord, bulk=1.02, neck=1.10, arch=1.18, chest=1.06, muscle=1.02, hair=1.25, puff=.022, eye=((104, 124, 138), (44, 62, 78)), ear=.98, ear_in=(92, 74, 70), ear_hair=(128, 124, 116),
                 rim=(30, 26, 26), nose=(64, 54, 54), nose_pink=(122, 92, 86), hoof_dark=(48, 44, 42), hoof_light=(108, 100, 90), tris=dict(corps=3000, tete=5200)),
    '38.3': dict(colors=BAI, mane=NOIRE, after=parade, bulk=1.0, neck=1.08, arch=1.24, chest=1.04, muscle=1.06, eye=((84, 48, 24), (36, 21, 13)), ear=.96, tris=dict(corps=2400, tete=5000)),
}

if __name__ == '__main__':
    C.cheval('warhorse', sys.argv[2], MODELS[sys.argv[3]]).finish()
