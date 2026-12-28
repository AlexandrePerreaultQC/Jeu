"""Destrier en armure (PNJ 38), trois propositions : 38.1 le destrier de braise, 38.2 le destrier du
nord gelé, 38.3 le destrier de parade. Le corps et les crins viennent de monture.py, l'armure de
barde.py, le harnais de harnais.py.
Usage : python destrier.py <dépôt> <dossier> <38.1|38.2|38.3> [brouillon]"""
import math
import sys

import numpy as np

import atelier as At
from atelier import F, L, T
import barde as B
import coursier as Z
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R
import poney as Y

rgb = lambda *c: np.array(c, F)
deg = np.radians


# --- 38.1 : le destrier de braise -------------------------------------------------------------------------

CHARBON = dict(base=(34, 31, 31), top=(25, 23, 24), under=(46, 42, 41), leg=(19, 17, 18), skull=(30, 27, 28), cheek=(43, 39, 38), muzzle=(24, 21, 22), ring=(13, 11, 11), mane=(16, 14, 15),
               blanc=(110, 104, 96), sheen=.46, gloss=(24, 20, 18), tips=.12)
SUIE = At.Palette(((9, 8, 9), (24, 22, 23)), ((12, 11, 12), (38, 34, 33)), ((15, 13, 13), (60, 51, 47)), ((20, 16, 14), (84, 62, 48)))
FLAMMES = At.Palette(((12, 9, 9), (112, 40, 10)), ((17, 10, 8), (146, 74, 24)))


def braises(t):
    """Lit de braises : charbons noirs, feu orange entre eux."""
    e1, e2, _ = L.cells(t.P + .010 * L.gnoise(t.P * F(40), 9)[:, None], 34, 3)
    a = L.fbm(t.P, 12, 3, 5)
    hot = np.clip(L.step(.42, .03, e2 - e1) * .85 + .55 * a + .30, 0, 1)
    c = L.mix(rgb(40, 9, 4), rgb(138, 44, 9), hot)
    return L.mix(c, rgb(156, 98, 38), L.step(.62, 1.0, hot)), .0025 * (1 - hot)


def fer_noir(seed=4, step=.058, hot=0.0, rivet=.021, plate=None):
    """Fer noirci par la forge : bord roulé, rivets, tranches encore rouges là où le feu passe."""
    def paint(t):
        d = B.au_bord(t, plate)
        c, h = M.iron(t, rgb(14, 14, 15), rgb(37, 35, 36), rgb(52, 28, 19), .15, seed, 1.0)
        lip = B.bourrelet(d)
        c = L.mix(c, rgb(74, 70, 66), lip * .60)
        c = c * (1 - .55 * L.step(.0024, .0008, np.abs(d - .0116)))[:, None]
        on, dome = B.rivets(t.V, t.S - rivet, step, .0062)
        on = on * L.step(.012, .016, t.G) if rivet else on * 0
        c = L.mix(c, rgb(60, 56, 53) * (.45 + .85 * dome)[:, None], on)
        if hot:
            c = L.mix(c, rgb(116, 38, 10), L.step(.0085, .0, d) * hot)
        return c, h + .0018 * lip + .0024 * dome * on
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
    """Lames de fer noir disjointes sur un feu qui couve : foyer grillagé au poitrail, corne au front,
    fers rougis, crinière et queue dont les pointes brûlent, housse roussie."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large, corps, cou = B.balayer(b, trunk, dressed), B.Corps(q), B.Cou(b)
    H.matieres(b, ((22, 19, 19), (54, 47, 44)), rust=.2, thread=(86, 40, 24))
    b.swatches['metal_forge'] = T.Swatch(lambda t: M.iron(t, rgb(15, 15, 16), rgb(44, 42, 42), rgb(52, 28, 19), .14, 7, .7), .18, .12, 1.2, wrap=True, lie='across')
    b.swatches['lueur_foyer'] = T.Swatch(braises, .16, .60, 1.0, wrap=True, lie='across')
    b.swatches['lueur_fer'] = T.Swatch(lambda u, v: L.mix(rgb(96, 26, 6), rgb(152, 84, 30), .5 + .5 * L.gnoise(np.stack([v * 9, u * 3, u * 0], 1).astype(F), 3)), .10, .03, 1.0, unit=True, shade=1.0)
    b.swatches['lueur_meche'] = At.Meches(FLAMMES, long=.34, wide=.060, res=1.4, seed=17, strands=15)
    paint = {'metal_encolure': fer_noir(5, hot=.8), 'metal_poitrail': fer_noir(6, hot=.8), 'metal_croupe': fer_noir(8, hot=.8), 'metal_nez': fer_noir(12, .040, hot=.8, rivet=.016),
             'metal_arcon': fer_noir(9, .050), 'lueur_lit': braises}
    bare = (False,) * 4
    # encolure : lames disjointes de part et d'autre de la crinière
    plates, glow, hard = L.Kitbag(), L.Kitbag(), L.Kitbag()
    low = lambda s: np.interp(s, [.28, .60, .95], [1.46, 1.64, 1.82])
    lames = B.crinet(plates, 'metal_encolure', head, cou, np.linspace(.285, .955, 8), low, .21, 4, 9, gap=.0155, hook=.24, lift=.008, thick=.005, flare=.012)
    for side in (1, -1):
        s = np.linspace(.300, .945, 12)[:, None]
        B.feuille(glow, 'lueur_lit', head, cou(s, side * (.25 + (low(s) - .33) * np.linspace(0, 1, 7))), .006, .002, close=bare, reach=.34)
    for k, side, f in lames:                                                                       # une pointe par lame, de chaque côté des crins
        at, n = f.at(.9, .9)
        K.spike(hard, 'metal_forge', at, L.unit(n + np.array([0, .15, .25])), .0095, .050, 5, False)
    # chanfrein cornu, nez en écailles
    top = [r for r in B.FRONT if r[0] <= .275]
    face = B.chanfron(b, plates, 'metal_chanfron', hd, head, 13, [(.292, 62), *top], relief=lambda P, s, v: .0065 * np.exp(-(v / .011) ** 2), lift=.004)
    paint['metal_chanfron'] = fer_noir(11, .052, rivet=0, plate=face)
    z_, a_ = np.array(B.FRONT[::-1], float).T
    for k in range(4):
        z0, z1 = .290 + .056 * k, .290 + .056 * (k + 1) - .009
        z = np.linspace(z1, z0, 3)[:, None]
        cusp = .016 * (1 - np.abs(np.linspace(-1, 1, 11))) * np.linspace(1, 0, 3)[:, None]
        a = deg(np.interp(z, z_, a_)) * np.linspace(-1, 1, 11) * (1.0 if k < 3 else .92)
        B.feuille(plates, 'metal_nez', head, B.visage(hd, z + cusp, a), .005, .0045, .006, reach=.24, soft=2, close=(True, True, True, True), relief=lambda P, s, v: .0050 * np.exp(-(v / .010) ** 2))
    z = np.linspace(.285, .500, 7)[:, None]
    B.feuille(glow, 'lueur_lit', head, B.visage(hd, z, deg(np.interp(z, z_, a_) - 8) * np.linspace(-1, 1, 7)), .004, .002, close=bare, reach=.24)
    B.oeillere(hard, 'metal_forge', hd, head)
    b.bag('tete', plates, paint, 45, False)
    b.bag('tete', glow, paint, 60, False)
    skin = B.gonfler(head, B.sur_chanfron(hd, .012))
    collar = B.gonfler(head, lambda P: (lambda s, a: F(.020) * L.step(.26, .30, s) * L.step(1.0, .96, s) * L.step(.1, -.1, a - low(s)))(*cou.place(P)))
    glow = L.Kitbag()
    H.bride(b, q, hd, skin, hard, 'cuir_bride', 'metal_forge', wide=.021, brow=False, ring=.028)
    H.renes(b, q, hd, hard, 'cuir_bride', At.reunir(collar, trunk, .03), wide=.020)
    foot = skin.cast(hd.at(0, .30, .135), hd.way(0, -1, 0))
    pts = L.spline([foot - hd.way(0, 1, 0) * .010, foot + hd.way(0, .80, .55) * .110, foot + hd.way(0, 1.35, .72) * .185, foot + hd.way(0, 1.60, .62) * .245], 13)
    L.tube(hard, 'metal_forge', pts, np.interp(np.linspace(0, 1, 13), [0, .12, .6, 1], [.0260, .0205, .0130, .0016]), 7, ridge=.10)
    for k in (1, -1):
        for x, z, ln, way in ((.030, .060, .062, (.45, .85, .10)), (.045, .100, .050, (.55, .80, .30))):
            at = skin.cast(hd.at(x * k, .30, z), hd.way(0, -1, 0))
            K.spike(hard, 'metal_forge', at, hd.way(way[0] * k, way[1], way[2]), .0100, ln, 6)
        ember = L.spline(hd.pts((hd.trou[1:] + [-.018, -.004, -.007]) * [k, 1, 1]), 7)              # la braise, au fond des naseaux
        L.tube(glow, 'lueur_foyer', ember, np.array([.0040, .0085, .0105, .0112, .0108, .0090, .0040]) * hd.s, 7)
    b.bag('tete', hard, angle=45)
    b.bag('tete', glow, angle=60)
    b.lamp('tete', hd.at(0, .16, .36), (1.0, .46, .15), .55, 1.7)
    # poitrail
    plates, glow, hard = L.Kitbag(), L.Kitbag(), L.Kitbag()
    bas, haut = [(0, .915), (.55, .940), (1.05, 1.03), (1.65, 1.13)], [(0, 1.190), (.55, 1.240), (1.05, 1.345), (1.65, 1.395)]
    how = dict(lift=.008, thick=.005, flare=.013)
    f_poi = B.poitrail(plates, 'metal_poitrail', large, q, bas, haut, np.linspace(0, 1, 5), 1.46, 4, 21, gap=.0155, hook=.17, **how)
    a = np.linspace(-1.42, 1.42, 17)
    lo, hi = (np.interp(np.abs(a), *np.array(r).T) for r in (bas, haut))
    B.feuille(glow, 'lueur_lit', large, B.devant(q, lo + (hi - lo) * np.linspace(.03, .97, 7)[:, None], a), .006, .002, close=bare)
    # croupe en queue d'écrevisse
    gap = .034
    full, half = deg([-31, -14, 3, 20, 36]), deg([36, 57, 79, 101])
    f_cro = B.croupe(plates, 'metal_croupe', large, q, full, half, 1.33, .30, 4, 17, gap=gap, cusp=.060, **how)
    B.feuille(glow, 'lueur_lit', large, B.coquille(q, np.linspace(full[-1], full[0] + .03, 8)[:, None], np.linspace(-1.30, 1.30, 15)), .006, .002, close=bare)
    for side in (1, -1):
        B.feuille(glow, 'lueur_lit', large, B.coquille(q, np.linspace(half[-1] - .03, half[0], 7)[:, None], side * np.linspace(.34, 1.30, 7)), .006, .002, close=bare)
        hip = large.cast(q(1.2 * side, 1.10, .52), (-side, 0, 0))                                      # rondelle de la hanche, où les lames se rejoignent
        R.tourne(hard, 'metal_forge', hip, (side, 0, 0), [(-.02, .094), (.018, .094), (.025, .088), (.022, .074), (.006, .070)], 20)
        R.tourne(hard, 'metal_forge', hip, (side, 0, 0), [(-.01, .050), (.026, .050), (.034, .036), (.038, .014), (.074, .0015)], 12)
        R.tourne(glow, 'lueur_foyer', hip, (side, 0, 0), [(.004, .080), (.012, .062), (.013, .045)], 16)
        b.lamp('corps', hip + np.array([side * .22, .08, 0]), (1.0, .46, .15), .55, 2.0)
    for k, side, f in f_cro:                                                                          # échine de pointes
        if side == 0:
            at, n = f.at(.8, 8)
            K.spike(hard, 'metal_forge', at, L.unit(n + np.array([0, .1, .5])), .0135, (.075, .092, .098, .080)[k], 6)
    # housse roussie : un pan de chaque côté
    u = np.linspace(-.345, .425, 27)
    rnd = np.random.default_rng(5)

    def laine(t):
        """Laine cramoisie, brûlée au bord : noir, puis un fil de braise."""
        a = L.fbm(t.P, 9, 4, 6)
        c = L.mix(rgb(33, 11, 12), rgb(58, 20, 19), L.step(-.5, .6, a))
        y = (t.P[:, 1] - q.lo) / q.Y + .80
        for h_, w in ((1.150, .0055), (1.172, .0022)):
            c = L.mix(c, rgb(92, 66, 38), L.step(w + .0012, w - .0012, np.abs(y - h_)) * .85)
        zig = np.abs(((t.V / .064) % 1) - .5) * 2
        c = L.mix(c, rgb(92, 66, 38), L.step(.0072, .0050, np.abs(y - 1.082 - .046 * zig)) * .85)
        burn = L.step(.070, .012, t.S + .030 * a)
        c = L.mix(c, rgb(15, 12, 12), burn * .95)
        c = L.mix(c, rgb(140, 52, 14), L.step(.0060, .0015, t.S + .003 * a) * .9)
        return H.laine(t, c, .0044, .16)
    paint['housse_roussie'] = laine
    for side in (1, -1):
        rag = rnd.uniform(0, .050, 27) + .040 * (np.arange(27) % 2) + .022 * np.sin(u * 23 + side)
        B.housse(plates, 'housse_roussie', large, corps, u, .02, corps.bas(1.015) + rag, corps.bas(1.07), side, 6, 2, .012, (.006, 27.0), 'housse_roussie')
    seat, _ = H.selle(b, q, trunk, 'cuir_siege', H.cuir((18, 16, 17), (46, 40, 39)), tris=1100, pommel=1.55, cantle=1.75, lift=.006)
    _, back = B.arcons(plates, 'metal_arcon', q, seat, trunk, 1.55, 1.75, .006)
    H.quartiers(b, q, large, 'cuir_quartier', H.cuir((18, 16, 17), (46, 40, 39), 9), tris=420, low=1.06, z=-.05, half=.125, t=(.010, .024))
    H.sangle(b, q, hard, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, hard, 'cuir_bride', 'metal_forge', trunk, size=1.05)
    for j in (2.6, 6, 9.4):
        at, n = back.at(6.5, j)
        K.spike(hard, 'metal_forge', at, (n[0], 1.0, .55), .0110, .100 if j == 6 else .078, 6)
    # foyer du poitrail
    n = L.unit(np.array([0, .10, -1.0]))
    c = f_poi[1].at(2, 10)[0]
    near = np.concatenate([f.P.reshape(-1, 3) for f in f_poi])
    near = near[np.linalg.norm((near - c)[:, :2], axis=1) < .105]
    c = c + n * max(float(((near - c) @ n).max()) - .006, .004)                                     # tout le cercle passe devant les lames
    R.tourne(hard, 'metal_forge', c, n, [(-.075, .104), (.016, .104), (.024, .096), (.022, .084), (.004, .078)], 24)
    R.tourne(glow, 'lueur_foyer', c - n * .008, n, [(0, .084), (.012, .062), (.022, .030), (.024, 0)], 16)
    x_, v = np.array([1.0, 0, 0]), L.unit(np.cross(n, (1, 0, 0)))
    v = v if v[1] > 0 else -v
    for x in np.arange(-2, 3) * .031:
        y = math.sqrt(.084 ** 2 - x * x)
        L.tube(hard, 'metal_forge', [c + x_ * x - v * y + n * .012, c + x_ * x + n * .028, c + x_ * x + v * y + n * .012], [.0062, .0070, .0062], 5, n=5)
    for y in (-.036, .036):
        x = math.sqrt(.084 ** 2 - y * y)
        L.tube(hard, 'metal_forge', [c - x_ * x + v * y + n * .016, c + v * y + n * .034, c + x_ * x + v * y + n * .016], [.0055, .0062, .0055], 5, n=5)
    for a in np.arange(10) * math.tau / 10:
        K.dome(hard, 'metal_forge', c + (x_ * math.cos(a) + v * math.sin(a)) * .098 + n * .021, n, .0066, .6, 6)
    for _ in range(7):
        a, r_ = rnd.uniform(0, math.tau), rnd.uniform(0, .050)
        K.ball(glow, 'lueur_foyer', c + (x_ * math.cos(a) + v * math.sin(a)) * r_ + n * .011, rnd.uniform(.012, .019), n, 4, 6, .8)
    b.lamp('corps', c + n * .26, (1.0, .50, .18), 1.35, 3.4)
    b.bag('corps', plates, paint, 45, False)
    b.bag('corps', glow, paint, 60, False)
    b.bag('corps', hard, angle=45)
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
    B.jambiere(b, dressed, 'avant_bas', 'metal_jambe', fer_noir(12, .040, rivet=.017), .190, b.joint('avant_bas')[1] + .052, 1.30, 8, 9, .012)
    B.jambiere(b, dressed, 'arriere_bas', 'metal_canon', fer_noir(13, .040, rivet=.017), .190, b.joint('arriere_bas')[1] - .045, 1.25, 6, 7)
    C.fanons(b, q, dressed, 'criniere', .115, .165, 15)
    fers(b, q, p, 'lueur_fer')


# --- 38.2 : le destrier du nord gelé ------------------------------------------------------------------------

NEIGE = dict(base=(112, 108, 100), top=(100, 97, 91), under=(122, 118, 110), leg=(104, 100, 94), skull=(108, 104, 97), cheek=(120, 116, 108), muzzle=(84, 76, 74), ring=(56, 50, 48), mane=(120, 117, 110),
             blanc=(130, 128, 122), pommes=.38, pomme=(124, 121, 114), maille=(84, 84, 86), sheen=.12, tips=.14)
BLANCHE = At.Palette.of((90, 87, 81), (110, 107, 100), (126, 123, 116), (136, 134, 128), root=.66)
BRONZE_BAS, BRONZE, PATINE = rgb(42, 33, 25), rgb(92, 72, 49), rgb(46, 62, 56)
LACET = (72, 32, 27)


def bronze(seed=5, frost=.55, hd=None):
    """Bronze battu, patine verte dans les creux, givre sur ce qui regarde le ciel ; hd : entrelacs gravé
    le long du nez (chanfrein)."""
    def paint(t):
        d = np.minimum(np.maximum(t.S, 0), t.G)
        c, h = M.iron(t, BRONZE_BAS, BRONZE, PATINE, .28, seed, .8)
        lip = B.bourrelet(d)
        c = L.mix(c, BRONZE * 1.35, lip * .6)
        h = h + .0018 * lip
        if hd is not None:
            A = hd.inv(t.P)
            v = A[:, 0] / .046 + .5
            on, rise = H.tresse(A[:, 2] / .088, (v - .5) / .92 + .5, 1.0, .125, 3, .33)
            zone = L.step(.215, .230, A[:, 2]) * L.step(.470, .455, A[:, 2]) * L.step(.52, .47, np.abs(v - .5))
            c = L.mix(c, BRONZE_BAS * .45, zone * (1 - on) * .85)
            c = L.mix(c, BRONZE * (.95 + .55 * rise)[:, None], zone * on * .85)
            h = h + .0022 * rise * zone * on
            line = L.step(.0018, .0009, np.abs(np.abs(A[:, 0]) - .0262)) * L.step(.20, .21, A[:, 2]) * L.step(.480, .470, A[:, 2])
            c = L.mix(c, BRONZE_BAS * .4, line * .85)
        return B.givre(t, c, h, frost, seed=seed)
    return paint


def glacons(bag, mat, points, normals, seed=3, long=(.030, .085), r=.0068, keep=.8):
    """Glaçons pendus à un bord."""
    rnd = np.random.default_rng(seed)
    for p_, m in zip(points, normals):
        if rnd.random() < keep:
            ln = rnd.uniform(*long)
            R.cristal(bag, mat, p_ - m * .003, L.unit(np.array([0, -1.0, 0]) + m * .06 + rnd.normal(0, .03, 3)), r * rnd.uniform(.7, 1.2) * (ln / .06) ** .4, ln, int(rnd.integers(1 << 20)), 5, .70, .45)


def pierre(bag, at, normal, r=.020, mat='lueur_lune', ring='metal_bronze'):
    """Pierre de lune sertie de bronze."""
    at, n = np.asarray(at, float), L.unit(normal)
    R.tourne(bag, ring, at, n, [(-.004, r * 1.42), (.004, r * 1.42), (.0085, r * 1.22), (.0070, r * .98)], 14)
    K.dome(bag, mat, at + n * .004, n, r, .62, 10, 3)


def fourrure(t):
    """Peau de loup : poil couché, gris à dos sombre, bords pâles (S : distance au bord)."""
    hair = L.gnoise((t.P * np.array([60, 14, 150], F)).astype(F), 5) + .6 * L.gnoise((t.P * np.array([130, 30, 330], F)).astype(F), 6)
    c = L.mix(rgb(52, 50, 48), rgb(94, 90, 85), L.step(-.6, .6, hair + .5 * L.fbm(t.P, 5, 2, 3)))
    return L.mix(c, rgb(108, 104, 97), L.step(.080, .010, t.S + .02 * hair) * .55), .0008 * hair


def nord(b, q, dressed, hd, p, cut):
    """Armure de lamelles de bronze lacées de cuir rouge, jupe de mailles d'où pendent des glaçons, col de
    loup, chanfrein à sourcils gravé d'entrelacs, pierres de lune, longue crinière blanche nattée."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large, corps, cou = B.balayer(b, trunk, dressed), B.Corps(q), B.Cou(b)
    o, ax, up, *_ = C.coupe(b, q, p)
    H.matieres(b, ((40, 25, 21), (76, 46, 37)), thread=(112, 94, 68))
    b.swatches['metal_bronze'] = T.Swatch(lambda t: M.iron(t, BRONZE_BAS, BRONZE, PATINE, .22, 5, .6), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['lueur_lune'] = T.Swatch(lambda t: (L.mix(rgb(50, 84, 118), rgb(122, 142, 156), L.step(.045, .0, t.S)), np.zeros(len(t), F)), .06, .16, 1.0, shade=1.0)
    b.swatches['lueur_glace'] = R.glace((16, 44, 66), (44, 84, 108), (112, 138, 152), 5)
    b.swatches['loup'] = At.Meches(At.Palette(((40, 38, 37), (80, 77, 72)), ((50, 48, 46), (102, 98, 92)), ((62, 60, 57), (120, 116, 109))), long=.12, wide=.040, res=1.5, seed=14, strands=12)
    b.swatches['natte'] = T.Swatch(C.natte_tile(((76, 73, 67), (102, 99, 92), (122, 119, 112), (134, 132, 126)), 9), .22, .06, 1.35, unit=True)
    wide, tall = .0365, .064
    for name, frost in (('metal_lamelles', .30), ('metal_givrees', 1.0)):
        b.swatches[name] = T.Swatch(B.lamelles(BRONZE_BAS, BRONZE, LACET, wide, tall, 2, frost), wide * 8, .088, 2.1, wrap=True, lie='across', v0=-.004, over=.08)
    b.swatches['metal_mailles'] = T.Swatch(B.mailles((17, 18, 20), (74, 76, 80)), .0145 * 18, .160, 1.7, wrap=True, lie='across', v0=-.004, over=.08)
    paint = {'metal_arcon': bronze(9, .5), 'metal_chanfron': bronze(11, .30, hd), 'loup_selle': fourrure, 'loup_col': fourrure}
    b.shadows.update(loup_col=(.34, .35, .37), loup_selle=(.70, .72, .74))                        # l'ombre des mèches ne noircit pas la peau
    # lamelles : des rangées, du poitrail à la queue
    plates, soft, hard, ice = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    root = q(0, 1.375, .905)
    u = np.linspace(-corps.bout, corps.bout, 45)                                                              # l'armure se pose sur un corps lissé, sans creux
    s = np.linspace(tall * 12, 0, 15)[:, None]
    large = B.par_dessus(large, [B.feuille(L.Kitbag(), 'gabarit', large, corps(s, u, side), .0, .0, soft=14) for side in (1, -1)], .001)
    span = np.linspace(-corps.bout, corps.bout, 121)

    def bouts(s, side):
        """Une rangée part de sous le col de loup et s'arrête de chaque côté de la queue."""
        O, D = corps(np.full((1, 121), s), span, side)
        P = (O + D * B.viser(large, O, D)[..., None])[0]
        front = (P - o) @ ax < -.105
        rear = (np.abs(P[:, 0]) > .050) | (P[:, 1] > root[1] + .035) | (P[:, 2] < 0)
        return span[front.argmax()], span[len(span) - 1 - rear[::-1].argmax()]
    free = tall * np.arange(1, 12)
    for k, s1 in enumerate(free):
        for side in (1, -1):
            u0, u1 = bouts(s1 - tall / 2, side)
            for u0, u1 in [(u0, u1)] if s1 > .29 else [(u0, -.27), (.33, u1)]:
                m = max(3, int(round((u1 - u0) / .054)))
                u = np.linspace(u0, u1, m + 1)
                s = np.array([s1, s1 - tall - .014])[:, None]
                B.feuille(plates, 'metal_givrees' if s1 < .34 else 'metal_lamelles', large, corps(s, u, side), .003, .004, .010, swap=True, coords=(s1 - s, u + .5 * wide * (k % 2)), soft=1)
    # jupe de mailles et ses glaçons
    s1 = free[-1]
    u = np.linspace(-corps.bout, corps.bout - .040, 39)
    hem = s1 + .105 + .010 * np.sin(u * 21)
    for side in (1, -1):
        f = B.housse(soft, 'metal_mailles', large, corps, u, s1 - .030, hem, s1 - .005, side, 2, 2, .014, (.006, 25.0), 'metal_mailles', (False, False, False, True), swap=True, lift=.001, thick=.004)
        pts = [f.at(0, j) for j in np.linspace(.5, 37.5, 30)]
        glacons(ice, 'lueur_glace', [p_ for p_, _ in pts], [m for _, m in pts], 3 + side, keep=.62)
    over = B.gonfler(large, lambda P: F(.016) * L.step(.86, .90, B.ref(q, P)[1].astype(F)) * L.step(-1.2, -1.0, P[:, 2]))
    # peau de loup sous la selle
    u = np.linspace(-.300, .370, 21)
    fur = L.Kitbag()
    for side in (1, -1):
        hem = corps.bas(1.145) + .030 * np.sin(u * 19 + side) + .016 * np.sin(u * 43)
        f = B.housse(soft, 'loup_selle', over, corps, u, .0, hem, hem - .04, side, 6, 0, lift=.004, thick=.008)
        for P, N in (([f.P[0], f.N[0]]), ([f.P[:, 0], f.N[:, 0]]), ([f.P[:, -1], f.N[:, -1]])):
            n = max(4, int(L.arc_length(P)[-1] / .024))
            i = np.linspace(0, len(P) - 1, n)
            P, N = (np.stack([np.interp(i, np.arange(len(A)), A[:, k]) for k in range(3)], 1) for A in (P, N))
            C.pendre(fur, 'loup', over, P - N * .004, .070, .032, L.unit(N * .5 + np.array([0, -.8, 0])), .010, 3, .3, .5, 8 + side, True, .30, .9, (0, 1, 2))
    # col de loup à la base de l'encolure, fermé par une pierre de lune
    back = [.004, .022, .052, .090, .128, .160]
    ruff = B.colle(over, o, ax, back, [.0, .026, .044, .046, .032, .004])
    c = ruff.cast(o - ax * .095 - up * .8, up)
    n = L.unit(ruff.normal(c, .03)[0].astype(float) * .35 + np.array([0, .02, -.80]))
    c = c + n * .026
    B.col(fur, 'loup_col', 'loup', ruff, o, ax, up, back, (c + (0, .035, 0), .110))
    b.bag('corps', fur, paint, 60, False)
    # selle
    seat, _ = H.selle(b, q, trunk, 'cuir_siege', H.cuir((38, 24, 20), (74, 45, 36)), tris=1100, pommel=1.45, cantle=1.55, lift=.022)
    B.arcons(plates, 'metal_arcon', q, seat, trunk, 1.45, 1.55, .022)
    H.etriers(b, q, hard, 'cuir_bride', 'metal_bronze', over, size=1.05)
    R.tourne(hard, 'metal_bronze', c, n, [(-.050, .070), (.006, .070), (.010, .063), (.006, .054), (.008, .036), (.014, .030)], 22)
    for a in np.arange(8) * math.tau / 8:
        K.dome(hard, 'metal_bronze', c + n * .007 + np.array([math.cos(a), math.sin(a), 0]) * .046, n, .0062, .7, 6, 1)
    pierre(hard, c + n * .010, n, .027)
    b.lamp('corps', c + n * .30, (.50, .76, 1.0), 1.10, 3.0)
    for k, (x, z, size) in enumerate(((.035, .430, .080), (-.045, .520, .105), (.040, .610, .125), (-.035, .700, .105), (.020, .775, .075))):  # échine de glace derrière la selle
        R.grappe(ice, 'lueur_glace', large, large.cast(q(x, 1.95, z), (0, -1, 0)), (x * 7, 1, .30), size, 5, 3 + k, .6, .15)
    b.lamp('corps', q(0, 1.72, .60), (.50, .76, 1.0), .60, 2.2)
    b.bag('corps', plates, paint, 45, False)
    b.bag('corps', soft, paint, 70, False)
    b.bag('corps', hard, angle=45)
    b.bag('corps', ice, angle=30)
    # tête : chanfrein à sourcils, encolure de lamelles
    plates, hard, ice = L.Kitbag(), L.Kitbag(), L.Kitbag()
    low = lambda s: np.interp(s, [.34, .60, .92], [1.62, 1.86, 2.02])
    B.crinet(plates, 'metal_lamelles', head, cou, np.linspace(.335, .930, 8), low, .16, 2, 11, over=.014, lift=.003, thick=.004, flare=.009, swap=True)
    B.chanfron(b, plates, 'metal_chanfron', hd, head, 13, relief=lambda P, s, v: .0045 * np.exp(-(v / .030) ** 4))
    B.oeillere(hard, 'metal_bronze', hd, head)
    skin = B.gonfler(head, B.sur_chanfron(hd, .010))
    collar = B.gonfler(head, lambda P: (lambda s, a: F(.014) * L.step(.30, .34, s) * L.step(.97, .93, s) * L.step(.1, -.1, a - low(s)))(*cou.place(P)))
    H.bride(b, q, hd, skin, hard, 'cuir_bride', 'metal_bronze', wide=.021, brow=False, ring=.028)
    H.renes(b, q, hd, hard, 'cuir_bride', At.reunir(collar, ruff, .03), wide=.019)
    for k in (1, -1):                                                                              # sourcils de bronze, finis en têtes de bête
        P = skin.settle(hd.pts([(.006 * k, .106, .226), (.026 * k, .110, .176), (.056 * k, .098, .150), (.084 * k, .066, .160), (.098 * k, .034, .196)]), .004)
        P = L.spline(P, 13)
        L.tube(hard, 'metal_bronze', P, np.interp(np.linspace(0, 1, 13), [0, .2, .8, 1], [.0060, .0092, .0098, .0080]), 6)
        tip, d = P[-1], L.unit(P[-1] - P[-3])
        L.tube(hard, 'metal_bronze', [tip - d * .004, tip + d * .010, tip + d * .024, tip + d * .036], [.0095, .0135, .0092, .0050], 7)
        for x in (1, -1):
            K.spike(hard, 'metal_bronze', tip + d * .004 + np.cross(d, hd.way(k, .3, 0)) * .008 * x, L.unit(-d + hd.way(k, .3, 0) * .6), .0036, .016, 4, False)
        pierre(hard, skin.settle(hd.at(.105 * k, .004, .160), .002)[0], hd.way(k, .15, 0), .0110)
        at = skin.cast(hd.at(.030 * k, .30, .060), hd.way(0, -1, 0))
        R.grappe(ice, 'lueur_glace', skin, at, hd.way(.35 * k, 1, -.20), .080, 5, 11 + k, .5, .16)
    pierre(hard, skin.cast(hd.at(0, .30, .150), hd.way(0, -1, 0)), hd.way(0, 1, .28), .021)
    b.lamp('tete', hd.at(0, .24, .26), (.50, .76, 1.0), .55, 1.7)
    for k, (x, z) in enumerate(((-.020, .470), (.018, .490), (-.004, .515), (.010, .450), (-.012, .540))):    # barbe de glace
        R.cristal(ice, 'lueur_glace', head.settle(hd.at(x, -.098, z), -.004)[0], (0, -1, 0), .0062, (.055, .042, .070, .036, .046)[k], 40 + k, 5, .7, .45)
    b.bag('tete', plates, paint, 45, False)
    b.bag('tete', hard, angle=45)
    b.bag('tete', ice, angle=30)
    # crinière blanche et nattes à anneaux
    both = At.reunir(collar, ruff, .03)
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

BAI = dict(base=(78, 45, 27), top=(57, 34, 22), under=(100, 63, 41), leg=(26, 21, 19), skull=(69, 40, 25), cheek=(90, 54, 34), muzzle=(38, 29, 27), ring=(32, 23, 19), mane=(22, 18, 17),
           blanc=(126, 120, 110), balzanes={'arriere': .19, 'avant': .16}, sheen=.40, gloss=(24, 18, 13), tips=.10)
NOIRE = At.Palette.of((22, 19, 18), (32, 27, 25), (46, 39, 35), (66, 54, 46), root=.60)
PIN, IVOIRE = rgb(24, 40, 32), rgb(112, 106, 90)
OR, OR_BAS = Z.OR * F(.92), Z.OR_BAS * F(.92)


def acier(seed=3, flutes=0.0, gold=.0110, spine=False, plate=None):
    """Acier poli bordé d'or. flutes : largeur des cannelures (m) ; spine : filet d'or sur l'arête."""
    def paint(t):
        d = B.au_bord(t, plate)
        a = L.fbm(t.P, 8, 3, seed)
        c = L.mix(rgb(44, 48, 54), rgb(76, 81, 88), L.step(-.5, .6, a + .5 * t.N[:, 1]))
        c = c * (1 + .06 * L.gnoise((t.P * np.array([70, 460, 70], F)).astype(F), seed + 1))[:, None]
        h = np.zeros(len(t), F)
        if flutes:
            w = np.abs(np.cos(t.V / F(flutes) * F(math.pi))) ** F(1.5)
            c, h = c * (.80 + .32 * w)[:, None], h + .0018 * w
        band = L.step(gold + .0008, gold - .0008, d)
        if spine:
            band = np.maximum(band, L.step(.0065, .0050, np.abs(t.V)))
        rope = .5 + .5 * np.sin((t.P[:, 0] + t.P[:, 1] * 1.3 + t.P[:, 2]) * 500)
        c = L.mix(c, L.mix(OR_BAS * 1.15, OR * 1.12, .35 + .65 * rope), band)
        c = c * (1 - .60 * L.step(.0022, .0008, np.abs(d - gold - .0014)))[:, None]
        return c, h * (1 - band) + (.0012 + .0008 * rope) * band
    return paint


def autruche(bag, mat, foot, way, back, long, wide, curl=2.2, seed=1, n=11):
    """Plume d'autruche : large et souple, elle monte puis retombe en crosse. Tuile penne."""
    rnd = np.random.default_rng(seed)
    d, w = L.unit(way), np.asarray(back, float)
    w = L.unit(w - d * (w @ d))
    s = np.cross(d, w)
    t = np.linspace(0, 1, n)
    a = curl * t ** 1.9
    step = d * np.cos(a)[:, None] + w * np.sin(a)[:, None]
    P = np.asarray(foot, float) + np.concatenate([[np.zeros(3)], np.cumsum((step[1:] + step[:-1]) / 2, 0)]) * long / (n - 1)
    out = w * np.cos(a)[:, None] - d * np.sin(a)[:, None]                                              # dessous de la crosse
    half = wide / 2 * np.interp(t, [0, .06, .22, .60, .88, 1], [.05, .30, .78, 1.0, .95, .45])
    jag = 1 + .16 * np.where(np.arange(n) % 2, 1, -1)[:, None] * np.array([1, 0, -1]) * (t > .1)[:, None] + rnd.uniform(-.05, .05, (n, 3))
    rows = [P - s * (half * jag[:, 0])[:, None] + out * (half * .55)[:, None], P - s * (half * .5)[:, None] + out * (half * .06)[:, None], P - out * .003, P + s * (half * .5)[:, None] + out * (half * .06)[:, None],
            P + s * (half * jag[:, 2])[:, None] + out * (half * .55)[:, None], P + out * (half * .10)[:, None]]
    bag.grid(mat, np.stack(rows, 1), t, np.array([0, .25, .5, .75, 1.0, .5, 0]), closed=True)


def panache(bag, at, up, back, colors=('plume_ivoire', 'plume_verte'), size=.30, seed=2):
    """Cimier : plumes d'autruche en gerbe, qui retombent vers l'arrière."""
    u, w = L.unit(up), L.unit(back)
    s = np.cross(u, w)
    for k, (x, lean, ln, curl) in enumerate(((0, .10, 1.0, 2.4), (-.26, .20, .90, 2.3), (.26, .20, .90, 2.3), (-.50, .50, .78, 2.0), (.50, .50, .78, 2.0), (0, .62, .80, 1.9))):
        autruche(bag, colors[k % 2], at, L.unit(u + s * x + w * lean), w + s * x * 1.4, size * ln, .086, curl, seed + k)


def grelot(bag, at, r=.0125, mat='metal_or'):
    at = np.asarray(at, float)
    H.anneau(bag, mat, at + (0, r * 1.25, 0), (1, 0, 0), r * .42, r * .16, 6, 3)
    K.ball(bag, mat, at, r, (0, 1, 0), 4, 7)


def gland(bag, at, long=.062, r=.013, mat='gland', knob='metal_or'):
    """Gland de soie : une boule d'or et sa jupe de fils."""
    at = np.asarray(at, float)
    K.ball(bag, knob, at, r * .85, (0, 1, 0), 4, 6)
    prof = [(r * .5, r * .55), (r * 1.4, r * 1.0), (long, r * 1.35), (long * .96, r * .4)]
    a = np.arange(7) / 7 * math.tau
    ring = np.stack([np.cos(a), a * 0, np.sin(a)], 1)
    bag.grid(mat, np.array([at + np.array([0, -h, 0]) + ring * k for h, k in prof]), np.linspace(0, 1, len(prof)), np.linspace(0, 1, 8), closed=True, caps=False)


def parade(b, q, dressed, hd, p, cut):
    """Le cheval du tournoi : caparaçon matelassé vert sapin à languettes, acier poli cannelé bordé d'or,
    cimier de plumes, sapin d'or, glands et grelots."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    large, corps, cou = B.balayer(b, trunk, dressed), B.Corps(q), B.Cou(b)
    H.matieres(b, ((26, 36, 31), (46, 62, 53)), thread=(118, 93, 50))
    b.swatches['metal_or'] = T.Swatch(Z.dorure(), .16, .10, 1.2, wrap=True, lie='across')
    b.swatches['cuir_bride'] = T.Swatch(Z.cuir_orne(.024, .034, 2, 4, ((18, 29, 24), (33, 51, 42))), .36, .036, 1.4, wrap=True, lie='across', v0=-.018, over=.08)
    b.swatches['plume_ivoire'] = T.Swatch(R.penne((100, 95, 84), (136, 131, 119), quill=(98, 88, 70), seed=2), .30, .085, 1.1, unit=True)
    b.swatches['plume_verte'] = T.Swatch(R.penne((18, 38, 30), (42, 72, 58), quill=(58, 66, 52), seed=3), .30, .085, 1.1, unit=True)
    b.swatches['gland'] = T.Swatch(lambda u, v: L.mix(IVOIRE * .55, IVOIRE * 1.10, .5 + .5 * np.sin(u * 60 + 1.5 * np.sin(v * 5))), .07, .08, 1.1, unit=True)
    # caparaçon : un pan de chaque côté, languettes au bas
    count = 9
    u0, u1 = -corps.bout - .010, corps.bout - .062                                                 # les deux pans se croisent au milieu du poitrail
    u = np.linspace(u0, u1, count * 4 + 1)
    tongue = (u1 - u0) / count
    z = np.clip(u, -corps.half, corps.half) / q.Z + np.sign(u) * np.maximum(np.abs(u) - corps.half, 0) * .5
    lisiere = lambda v: corps.bas(np.interp(v, [u0, -.62, -.36, -.12, .20, .48, .75, u1], [.945, .900, .800, .755, .755, .800, .885, .915]))
    dent = np.array([0, .74, 1.0, .74])[np.arange(len(u)) % 4]
    hem = lisiere(u) + .072 * dent
    top = np.interp(u, [u0, -.80, -.64, -.50, u1], [.420, .345, .20, .0, .0])
    es, eu = float(corps.bas(1.080)), .505

    def caparacon(t):
        """Soie matelassée en losanges, un petit sapin d'or dans chacun ; écu sur la hanche ; damier et
        galon d'or le long des languettes."""
        u, d = t.V, np.maximum(t.S, 0)
        x = ((u - F(u0)) / F(tongue)) % 1
        s = lisiere(u).astype(F) + F(.072) * np.interp(x * 4, np.arange(5), [0, .74, 1.0, .74, 0]).astype(F) - d
        g = F(tongue / 2)
        a, c_ = u / g + s / g, u / g - s / g
        fa, fc = a % 1, c_ % 1
        seam = np.minimum(np.minimum(fa, 1 - fa), np.minimum(fc, 1 - fc)) * g * .707
        puff = L.step(.0, .024, seam)
        c = L.mix(PIN * .80, PIN * 1.28, L.step(-.4, .6, L.fbm(t.P, 6, 3, 4) + .5 * puff)) * (.60 + .46 * puff)[:, None]
        ca, cc = np.floor(a) + .5, np.floor(c_) + .5
        du, ds = u - (ca + cc) / 2 * g, s - (ca - cc) / 2 * g
        ex, ey = u - F(eu), F(es) - s
        r = np.hypot(ex, ey)
        plain = L.step(.128, .134, r) * L.step(.070, .078, d)
        c = L.mix(c, OR * .92, H.sapin(du / .052, .5 - ds / .052) * plain)
        c = L.mix(c, IVOIRE, L.step(.126, .122, r))
        near = r < .121
        c[near] = Z.embleme(c[near], ex[near], ey[near], .112, PIN * 1.10)
        c = L.mix(c, OR, L.step(.0060, .0042, np.abs(r - .1235)))
        cell = F(tongue / 10)
        chk = (np.floor(u / cell) + np.floor((d - .012) / cell)) % 2
        c = L.mix(c, np.where((chk > 0)[:, None], IVOIRE, PIN * .95), L.step(.0110, .0125, d) * L.step(.0590, .0575, d))
        for a0, a1 in ((-.01, .0115), (.0580, .0660)):
            c = L.mix(c, OR * (.85 + .25 * np.sin(u * 700))[:, None], L.step(a0 - .001, a0 + .001, d) * L.step(a1 + .001, a1 - .001, d))
        w = np.sin(u / .0030 * math.pi) * np.sin(s / .0030 * math.pi) * t.fine(.0042)
        return c * (1 + .06 * w + .08 * L.fbm(t.P, 10, 3, 9))[:, None], .0036 * puff * plain + .0003 * w
    paint = {'soie_caparacon': caparacon, 'soie_doublure': lambda t: (IVOIRE * .55 * (1 + .12 * L.fbm(t.P, 14, 3, 2))[:, None], np.zeros(len(t), F)),
             'metal_poitrail': acier(3, .044), 'metal_croupe': acier(5, .044), 'metal_encolure': acier(7, .040, .0090, True), 'metal_arcon': acier(6)}
    b.shadows.update({n: (.58, .57, .55) for n in ('metal_poitrail', 'metal_croupe', 'metal_encolure')})  # l'acier renvoie la lumière jusque sous la lame voisine
    cloth, plates, hard, pans = L.Kitbag(), L.Kitbag(), L.Kitbag(), []
    for side in (1, -1):
        f = B.housse(cloth, 'soie_caparacon', large, corps, u, top, hem, corps.bas(1.02), side, 13, 4, .030, (.010, 27.4), 'soie_doublure', (False, False, False, True), lift=.007)
        pans.append(f)
        for j in range(count):
            at, n = f.at(0, 4 * j + 2)
            gland(hard, at - (0, .008, 0) - n * .004, .058, .0120)
    over = B.par_dessus(large, pans)
    # poitrail cannelé, grelots
    bas, haut = [(0, .965), (.55, .995), (1.05, 1.10), (1.60, 1.21)], [(0, 1.215), (.55, 1.265), (1.05, 1.365), (1.60, 1.410)]
    how = dict(lift=.004, thick=.005, flare=.011)
    f_poi = B.poitrail(plates, 'metal_poitrail', over, q, bas, haut, [0, .26, .52, 1], 1.52, 4, 25, over=.014, **how)
    for j in np.linspace(1.2, 22.8, 13):
        at, n = f_poi[0].at(0, j)
        grelot(hard, at - (0, .017, 0) + n * .002, .0135)
    # croupière : lames sur le haut de la croupe
    f_cro = B.croupe(plates, 'metal_croupe', over, q, deg([-33, -14, 5, 24, 42]), (), 1.02, 0, 4, 19, over=.045, cusp=.035, **how)
    for k, side, f in f_cro:
        for j in (.55, 17.45):
            at, n = f.at(.9, j)
            K.dome(hard, 'metal_or', at, n, .0085, .6, 7)
    # selle de velours, arçons d'acier
    seat, _ = H.selle(b, q, trunk, 'velours_siege', H.cuir((17, 26, 22), (34, 49, 42), worn=.25), tris=1100, pommel=1.50, cantle=1.65, lift=.016)
    B.arcons(plates, 'metal_arcon', q, seat, trunk, 1.50, 1.65, .016)
    H.quartiers(b, q, over, 'cuir_quartier', H.cuir((17, 26, 22), (34, 49, 42), 9, worn=.25), tris=420, low=1.06, z=-.05, half=.125, t=(.001, .014))
    H.etriers(b, q, hard, 'cuir_bride', 'metal_or', over, size=1.05)
    H.courroie(hard, 'cuir_bride', over, [(0, H.dos(over, z_ * q.Z), z_ * q.Z) for z_ in (-.52, -.43, -.34, -.25)], .024, .005, .003, 14)  # galon sur la fente des deux pans
    n = L.unit(np.array([0, .10, -1.0]))                                                            # écusson d'or au milieu du poitrail
    c = f_poi[2].at(1.2, 12)[0] + n * .002
    R.tourne(hard, 'metal_or', c, n, [(-.012, .064), (.006, .064), (.010, .058), (.006, .050), (.010, .030), (.013, 0)], 22)
    v = L.unit(np.cross(n, (1, 0, 0)))
    v = v if v[1] > 0 else -v
    for y_, w_ in ((-.026, .034), (-.008, .027), (.010, .019)):                                       # sapin en relief, trois étages
        T3 = [c + n * .012 + v * y_ + np.array([s_ * w_, 0, 0]) for s_ in (-1, 1)] + [c + n * .012 + v * (y_ + .026)]
        m = sum(T3) / 3 + n * .009
        hard.add('metal_or', np.array(T3 + [m]), [(0, 1, 3), (1, 2, 3), (2, 0, 3)] if np.cross(T3[1] - T3[0], m - T3[0]) @ n > 0 else [(1, 0, 3), (2, 1, 3), (0, 2, 3)], [(.02, .02)] * 9)
    b.bag('corps', cloth, paint, 75, False)
    b.bag('corps', plates, paint, 45, False)
    b.bag('corps', hard, angle=45)
    # encolure : lames d'acier à arête, fermées sur la crête
    plates, hard = L.Kitbag(), L.Kitbag()
    low = lambda s: np.interp(s, [.28, .60, .95], [1.42, 1.62, 1.84])
    B.crinet(plates, 'metal_encolure', head, cou, np.linspace(.285, .965, 9), low, None, 4, 19, over=.014, lift=.005, thick=.005, flare=.011, relief=lambda P, s, v: .012 * np.exp(-(v / .014) ** 2))
    # tête : chanfrein, rosace, cimier
    face = B.chanfron(b, plates, 'metal_chanfron', hd, head, 13, relief=lambda P, s, v: .0070 * np.exp(-(v / .011) ** 2))
    paint['metal_chanfron'] = acier(8, 0, .0085, True, face)
    B.oeillere(hard, 'metal_or', hd, head)
    b.bag('tete', plates, paint, 45, False)
    skin = B.gonfler(head, B.sur_chanfron(hd, .013))
    ridge = lambda P: .021 + .011 * np.exp(-(P[:, 0] / .022) ** 2)                                # l'arête des lames, sur la crête
    collar = B.gonfler(head, lambda P: (lambda s, a: F(ridge(P)) * L.step(.26, .30, s) * L.step(1.0, .96, s) * L.step(.1, -.1, a - low(s)))(*cou.place(P)))
    H.bride(b, q, hd, skin, hard, 'cuir_bride', 'metal_or', wide=.024, brow=False, ring=.028, stud=('metal_or', .060, .0056))
    H.renes(b, q, hd, hard, 'cuir_bride', At.reunir(collar, over, .03), wide=.024)
    nn = hd.way(0, 1, .30)
    R.tourne(hard, 'metal_or', skin.cast(hd.at(0, .30, .150), hd.way(0, -1, 0)), nn, [(-.004, .032), (.004, .032), (.008, .028), (.005, .023), (.012, .014), (.016, .006), (.016, 0)], 16)
    foot, u_ = skin.cast(hd.at(0, .30, .050), hd.way(0, -1, 0)), hd.way(0, 1, -.30)
    R.tourne(hard, 'metal_or', foot - u_ * .006, u_, [(0, .024), (.008, .024), (.014, .016), (.040, .013), (.052, .019), (.060, .019), (.058, .012)], 14)
    b.bag('tete', hard, angle=45)
    bag = L.Kitbag()
    panache(bag, foot + u_ * .046, L.unit(u_ * .8 + np.array([0, .6, 0])), (0, .05, 1.0))
    b.bag('tete', bag, angle=75)
    # queue nouée
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .90, .048, 44, puff=1.12, tie=.22)
    b.bag('corps', bag, angle=60)
    bag = L.Kitbag()
    root = q(0, 1.375, .905) + np.array([0, -.10 - .90 * .22, .10 * 1.12])
    L.tube(bag, 'metal_or', [root + (0, h, 0) for h in (.030, .018, -.010, -.022)], np.array([.034, .040, .040, .034]), 12)
    b.swatches['soie_ruban'] = T.Swatch(Y.soie((28, 47, 38), (118, 93, 50)), .22, .030, 1.2, wrap=True, lie='across', v0=-.015, over=.08)
    Y.noeud(bag, 'soie_ruban', root + (0, .004, .090), (0, 0, 1), (0, 1, 0), .078, .26, 4)
    b.bag('corps', bag, angle=50)
    B.jambiere(b, dressed, 'avant_bas', 'metal_jambe', acier(12, 0, .0075), .190, b.joint('avant_bas')[1] + .052, 1.30, 8, 9, .012)
    C.fanons(b, q, dressed, 'criniere', .09, .150, 15, .018)


MODELS = {
    '38.1': dict(visage='selle', colors=CHARBON, mane=SUIE, after=braisier, bulk=1.02, neck=1.10, arch=1.20, chest=1.06, muscle=1.08, eye=((168, 92, 30), (112, 32, 8)), eye_mat='lueur_oeil', eye_dim=.80, ear_in=(30, 24, 24), ear_hair=(60, 52, 50),
                 rim=(8, 7, 7), nose=(28, 24, 25), hoof_dark=(18, 16, 17), hoof_light=(54, 48, 46), tris=dict(corps=3600, tete=5000)),
    '38.2': dict(colors=NEIGE, mane=BLANCHE, after=nord, bulk=1.02, neck=1.10, arch=1.18, chest=1.06, muscle=1.02, hair=1.25, puff=.022, eye=((104, 124, 138), (44, 62, 78)), ear=.98, ear_in=(92, 74, 70), ear_hair=(128, 124, 116),
                 rim=(30, 26, 26), nose=(64, 54, 54), nose_pink=(122, 92, 86), hoof_dark=(48, 44, 42), hoof_light=(108, 100, 90), tris=dict(corps=2400, tete=5200)),
    '38.3': dict(visage='selle', colors=BAI, mane=NOIRE, after=parade, bulk=1.0, neck=1.08, arch=1.24, chest=1.04, muscle=1.06, eye=((84, 48, 24), (36, 21, 13)), tris=dict(corps=3600, tete=5000)),
}

if __name__ == '__main__':
    C.cheval('warhorse', sys.argv[2], MODELS[sys.argv[3]]).finish()
