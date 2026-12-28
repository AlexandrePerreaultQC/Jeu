"""Coursier (PNJ 37), trois propositions : 37.1 le coursier du jarl, 37.2 le coursier d'orage, 37.3 le
coureur des cimes. Le corps et les crins viennent de monture.py, le harnais de harnais.py.
Usage : python coursier.py <dépôt> <dossier> <37.1|37.2|37.3> [brouillon]"""
import math
import random
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import chevaux as X
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R
import poney as Y


# --- 37.1 : le coursier du jarl ---------------------------------------------------------------------

ISABELLE = dict(base=(100, 76, 45), top=(78, 58, 36), under=(122, 99, 65), leg=(110, 87, 56), skull=(94, 71, 43), cheek=(112, 88, 57), muzzle=(86, 68, 58), ring=(62, 45, 32), mane=(120, 107, 82),
                blanc=(128, 124, 114), liste=.8, balzanes={'arriere': .20}, sheen=.34, gloss=(20, 17, 11), tips=.10)
CREME = At.Palette.of((98, 87, 67), (122, 111, 89), (138, 128, 107), (148, 140, 121), root=.60)
OR, OR_BAS, ARDOISE, NUIT = np.array((138, 103, 48), F), np.array((84, 58, 24), F), np.array((44, 56, 70), F), np.array((27, 34, 44), F)


def dorure(seed=5):
    """Or martelé."""
    return lambda t: M.iron(t, OR_BAS, OR, (70, 48, 24), .12, seed, .6)


def cuir_orne(width, period=.075, count=2, seed=4, ground=((26, 31, 40), (50, 60, 73))):
    """Cuir ardoise repoussé : entrelacs doré entre deux filets d'or."""
    def paint(t):
        c, h = M.leather(t, ground[0], ground[1], width=width, stitch=0, seed=seed, edge=(70, 80, 92))
        v = t.V / width + .5
        on, rise = H.tresse(t.S / period, (v - .5) / .74 + .5, 1.0, .13, count, .30)
        zone = L.step(.12, .16, v) * L.step(.88, .84, v)
        gold = L.mix(OR_BAS, OR * 1.06, rise)
        c = L.mix(c, gold, on * zone * .95)
        line = L.step(.030, .018, np.abs(v - .075)) + L.step(.030, .018, np.abs(v - .925))
        c = L.mix(c, OR * .9, np.clip(line, 0, 1) * .9)
        return c, h + .0016 * rise * zone * on + .0006 * np.clip(line, 0, 1)
    return paint


def embleme(c, x, y, size, color=OR, ring=True):
    """Le sapin du jarl dans un anneau d'entrelacs ; x, y en mètres depuis le milieu."""
    u, v = x / size, y / size
    r, a = np.hypot(u, v), np.arctan2(v, u)
    c = L.mix(c, color, H.sapin(u / .92, v / .92 + .56))
    if ring:
        on, rise = H.tresse(a / math.tau * 9, (r - .82) / .22 + .5, 1.0, .13, 2, .30)
        on = on * L.step(.70, .72, r) * L.step(.94, .92, r)
        c = L.mix(c, color * (.70 + .38 * rise)[:, None], on)
        for q in (.70, .94):
            c = L.mix(c, color * .92, L.step(.016, .010, np.abs(r - q)))
    return c


def fibule(bag, at, normal, r=.050, gem=True):
    """Broche ronde de jarl : disque d'or à étages, grenats au tour, pendants."""
    at, n = np.asarray(at, float), L.unit(normal)
    R.tourne(bag, 'metal_or', at, n, [(-.004, r), (.004, r), (.007, r * .93), (.004, r * .84), (.005, r * .58), (.011, r * .50), (.012, r * .36), (.018, r * .24), (.020, 0)], 20)
    u = L.unit(np.cross((0, 1, 0), n))
    v = np.cross(n, u)
    if gem:
        for k in range(8):
            a = k * math.tau / 8
            K.dome(bag, 'metal_grenat', at + (u * math.cos(a) + v * math.sin(a)) * r * .70 + n * .004, n, r * .105, .7, 6, 1)
        K.dome(bag, 'metal_grenat', at + n * .017, n, r * .20, .7, 8)


def fanion(bag, foot, high, long=.40, wide=.24, seed=2):
    """Hampe et fanion à deux pointes qui flotte vers l'arrière."""
    foot = np.asarray(foot, float)
    top = foot + np.array([.03, high, .10])
    L.tube(bag, 'bois_tourne', [foot, foot * .5 + top * .5, top], [.0115, .0105, .0090], 7, n=7)
    K.spike(bag, 'metal_or', top, top - foot, .013, .085, 6)
    d = L.unit(top - foot)
    n, m = 11, 6
    t, s = np.linspace(0, 1, n), np.linspace(0, 1, m)
    P = np.zeros((n, m, 3))
    for i in range(n):
        for j in range(m):
            split = 1 - .30 * (1 - abs(s[j] * 2 - 1)) * L.step(.55, 1.0, np.array([t[i]]))[0]                # queue fendue
            x = t[i] * split * long
            wave = math.sin(t[i] * 7.5 + s[j] * .9 + seed) * .030 * t[i] ** .7
            P[i, j] = top - d * (.030 + s[j] * wide * (1 - .10 * t[i])) + np.array([wave, -.10 * x - .05 * t[i] ** 2 * long, x])
    S, V = t * long, s * wide
    bag.grid('fanion', P, S, V)
    bag.grid('fanion', P[:, ::-1] + np.array([.0016, 0, 0]), S, V[::-1])
    for q in (0.0, .5, 1.0):
        L.tube(bag, 'corde', [top - d * (.030 + q * wide) + np.array([.010 * math.cos(a), 0, .010 * math.sin(a)]) for a in np.linspace(0, math.tau, 7)], [.0030] * 7, 3)


def jarl(b, q, dressed, hd, p, cut):
    """Crinière nattée en losanges à anneaux d'or, cuir ardoise repoussé d'or, broche à grenats, drap au
    sapin, selle à pommeau d'or, fanion."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((26, 31, 40), (52, 62, 75)), thread=(120, 92, 46))
    b.swatches['cuir_bride'] = T.Swatch(cuir_orne(.022, .030, 2), .36, .034, 1.6, wrap=True, lie='across', v0=-.017, over=.08)
    b.swatches['cuir_poitrail'] = T.Swatch(cuir_orne(.058, .080, 3), .40, .070, 1.4, wrap=True, lie='across', v0=-.035, over=.08)
    b.swatches['metal_or'] = T.Swatch(dorure(), .16, .10, 1.3, wrap=True, lie='across')
    b.swatches['metal_grenat'] = T.Swatch(M.flat_tile((58, 10, 14), (112, 26, 26), 3), .02, .02, 1.0, unit=True)
    b.swatches['natte'] = T.Swatch(C.natte_tile(((84, 73, 54), (112, 101, 80), (134, 124, 103), (146, 138, 119)), 9), .22, .06, 1.35, unit=True)
    b.swatches['natte_longue'] = T.Swatch(C.natte_tile(((84, 73, 54), (112, 101, 80), (134, 124, 103), (146, 138, 119)), 26), .62, .07, 1.35, unit=True)

    def fanion_(t):
        c = np.broadcast_to(ARDOISE, (len(t), 3)).copy()
        c = embleme(c, t.S - .150, .120 - t.V, .098)
        e = np.minimum(t.V, .24 - t.V)
        c = L.mix(c, OR * .92, L.step(.010, .012, e) * L.step(.022, .020, e))
        w = np.sin(t.S / .0032 * math.pi) * np.sin(t.V / .0032 * math.pi)
        return c * (1 + .10 * w + .10 * L.fbm(t.P, 12, 3, 3))[:, None], .0003 * w
    b.swatches['fanion'] = T.Swatch(fanion_, .40, .24, 1.2)
    shape = [(-.34, 1.62), (.44, 1.62), (.66, 1.40), (.74, .92), (.42, 1.03), (.10, .98), (-.34, .98)]

    def edge(XX, YY, ZZ):
        return H.polygone(ZZ / q.Z, (YY - q.lo) / q.Y + .80, H.lisse(shape, 44)) * q.Z

    def drap(t, inside):
        """Drap ardoise à galon d'entrelacs d'or, le sapin du jarl sur la hanche."""
        motif = lambda u, v: H.tresse(u, (v - .5) / .92 + .5, 1.0, .14, 2, .30)[0]
        c, d = H.bordure(t, inside, [(.0, .007, OR * .8), (.012, .016, OR * .9), (.052, .056, OR * .9)], ARDOISE, (.016, .052, motif, OR, .060))
        c = L.mix(c, NUIT, L.step(.058, .062, d) * L.step(.10, .5, L.fbm(t.P, 6, 3, 4)) * .5)
        c = embleme(c, (t.P[:, 2] / q.Z - .465) * q.Z, t.P[:, 1] - q(0, 1.225, 0)[1], .112)
        return H.laine(t, c, .0036, .12)
    H.tapis(b, q, trunk, 'drap_jarl', drap, z=(-.36, .76), low=.90, tris=1500, t1=.017, inside=edge)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir((24, 28, 36), (50, 58, 70), worn=.35), tris=1500, pommel=1.35, cantle=1.15)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir((24, 28, 36), (50, 58, 70), 9, worn=.35), tris=460, low=1.05, z=-.05, half=.130, t=(.017, .031))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.056)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_or', trunk)
    info = H.poitrail(b, q, bag, 'cuir_poitrail', trunk, wide=.058, thick=.008)
    pt, n = info[0][21] * .5 + info[0][22] * .5, L.unit(info[1][21] + info[1][22])
    fibule(bag, pt + n * .006, n, .056)
    for k in (5, 10, 15, 28, 33, 38):                                                              # bractées d'or pendues au poitrail
        at, m = info[0][k], info[1][k]
        fibule(bag, at + m * .002, m, .023, False)
        drop = at + m * .006 - np.array([0, .056, 0])
        L.tube(bag, 'metal_or', [at + m * .004 - (0, .020, 0), drop + (0, .018, 0)], [.0022, .0022], 4)
        R.tourne(bag, 'metal_or', drop - m * .001, m, [(-.0015, .019), (.0015, .019), (.0030, .0165), (.0018, .013), (.0035, .006), (.0040, 0)], 12)
    H.croupiere(b, q, bag, 'cuir_bride', trunk, wide=.030)
    for side in (1, -1):                                                                          # courroies de croupe à bosses d'or
        pts = [q(.04 * side, 1.50, .42), q(.15 * side, 1.44, .56), q(.23 * side, 1.28, .74), q(.22 * side, 1.12, .84)]
        strap = H.courroie(bag, 'cuir_bride', trunk, pts, .026, .006, .006, 18)
        for i in (3, 7, 11, 15):
            K.dome(bag, 'metal_or', strap[0][i], strap[1][i], .0115, .7, 8)
    y = H.dos(trunk, -.228 * q.Z)
    top = np.array([0, y + .066 * 1.35 * 2 + .004, -.240 * q.Z])
    R.tourne(bag, 'metal_or', top - (0, .020, 0), (0, 1, -.25), [(0, .034), (.008, .037), (.016, .030), (.024, .020), (.030, .024), (.038, .018), (.042, 0)], 14)
    fanion(bag, (.175, H.dos(trunk, .30 * q.Z) - .02, .330 * q.Z), .80)
    b.bag('corps', bag, angle=42)
    # tête : bride repoussée, plaque de front, anneaux d'or
    bag = L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_or', wide=.022, face=True, stud=('metal_or', .055, .0058))
    H.renes(b, q, hd, bag, 'cuir_bride', both, wide=.017)
    c = head.settle(hd.at(0, .10, .110), .006)[0]
    fibule(bag, c, head.normal(c, .02)[0], .027)
    for k in (1, -1):
        c = head.settle(hd.at(.086 * k, .046, .012), .008)[0]
        fibule(bag, c, head.normal(c, .02)[0], .020, False)
    # crinière : natte de crête, nattes croisées en losanges, anneaux aux croisements
    line = C.crete(b, q, hd, both, 40, .03, .97)
    top = line[::2] + (0, .008, 0)
    top[0] -= (0, .024, 0)                                                                        # elle sort du toupet, entre les oreilles
    C.natte(bag, 'natte_longue', top, .0215, 26, None, up=(1, 0, 0), end=.72, start=(.12, .45, .80))
    pick = line[np.linspace(2, 37, 8).astype(int)]
    drop = lambda a, k, out: both.settle(a + np.array([-.050 - .010 * k, -.095 * k, .012 * k]), out)[0]
    r1 = [drop((pick[i] + pick[i + 1]) / 2, 1.0, .020) for i in range(7)]
    r2 = [drop(pick[i], 1.9, .018) for i in range(1, 7)]
    knots = []
    for i, node in enumerate(r1):
        for a in (pick[i], pick[i + 1]):
            start = a + np.array([-.012, .002, 0])
            mid = both.settle((start + node) / 2 + (-.010, 0, 0), .020)[0]
            C.natte(bag, 'natte', [start, mid, node], .0125, 6, None, end=.85)
        knots.append(node)
    for i, node in enumerate(r2):
        for a in (r1[i], r1[i + 1]):
            mid = both.settle((a + node) / 2, .020)[0]
            C.natte(bag, 'natte', [a, mid, node], .0115, 5, None, end=.85)
        knots.append(node)
    hair = L.Kitbag()
    rnd = np.random.default_rng(4)
    for i, node in enumerate(knots):
        m = both.normal(node, .02)[0].astype(float)
        ring = [node + np.array([m[2] * .0, .013, 0]) , node, node - np.array([0, .013, 0])]
        L.tube(bag, 'metal_or', ring, [.0175, .0195, .0175], 9, up=m)
        if i >= len(r1):                                                                           # bouts libres
            root = np.repeat((node - np.array([0, .010, 0]))[None], 5, 0) + rnd.normal(0, .006, (5, 3))
            C.pendre(hair, 'criniere', both, root, .13, .026, np.repeat(m[None], 5, 0) + rnd.normal(0, .3, (5, 3)), .008, 4, .25, .35, 40 + i, True, .28, .9, (0, 1, 2, 3))
    for a, node in ((pick[0], r1[0]), (pick[-1], r1[-1])):
        end = both.settle(a + np.array([-.055, -.175, .01]), .018)[0]
        C.natte(bag, 'natte', [a + (-.012, .002, 0), both.settle((a + end) / 2, .020)[0], end], .0120, 9, ('metal_or', 1.1), .06, .022, 3, tip_mat='criniere')
    b.bag('tete', bag, angle=48)
    C.toupet(b, hd, hair, 'criniere', head, .15, 14)
    b.bag('tete', hair, angle=60)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .94, .044, 50, puff=1.05, tie=.20)
    root = q(0, 1.375, .905) + np.array([0, -.10 - .94 * .20, .10 * 1.05])
    for dy, k in ((.0, 1.0), (.050, .92)):
        L.tube(bag, 'metal_or', [root + (0, dy + .014, 0), root + (0, dy + .006, 0), root + (0, dy - .006, 0), root + (0, dy - .014, 0)], np.array([.030, .035, .035, .030]) * k, 11)
    b.bag('corps', bag, angle=60)
    for n in ('avant_bas', 'arriere_bas'):                                                         # bracelets d'or au-dessus des boulets
        bag, f = L.Kitbag(), dressed[n][0]
        o = b.joint(n[:-3] + 'pied')
        for h in (.212, .238):
            c = np.array([o[0], h, f.cast((o[0], h, o[2] - .3), (0, 0, 1), .6)[2] * .5 + f.cast((o[0], h, o[2] + .3), (0, 0, -1), .6)[2] * .5])
            P, _ = R.tour([f], c, (0, 1, 0), (0, 0, -1), 14, .001, .2, 2)
            H.courroie(bag, 'metal_or', f, P, .016, .0050, .0015, 14, True, 1)
        b.bag(n, bag, angle=50)
    C.fanons(b, q, dressed, 'criniere', .075, .140, 14, .018)


# --- 37.2 : le coursier d'orage -----------------------------------------------------------------------

ORAGE = dict(base=(39, 45, 57), top=(27, 32, 43), under=(58, 64, 76), leg=(17, 19, 26), skull=(32, 37, 48), cheek=(46, 52, 64), muzzle=(21, 23, 30), ring=(12, 14, 20), mane=(22, 26, 36),
             blanc=(110, 112, 114), sheen=.40, gloss=(22, 27, 37), tips=.12)
NUEES = At.Palette(((14, 17, 24), (28, 33, 45)), ((17, 21, 30), (44, 53, 70)), ((20, 25, 36), (74, 88, 112)), ((24, 32, 46), (112, 132, 156)))
VEINES = []                                                                                        # points des éclairs, pour teinter la robe autour


def nuees(t, c, H_, x, y, z):
    """Ciel d'orage dans la robe ; le poil bleuit près des éclairs."""
    w = t.P + .06 * np.stack([L.fbm(t.P, 4, 2, k) for k in (3, 4, 5)], 1)
    a = L.fbm(w * np.array([1, 1.5, 1], F), 5.5, 4, 17)
    c = L.mix(c, np.array((68, 77, 94), F), L.step(.05, .55, a) * .60 * L.step(.45, .80, y))
    c = L.mix(c, np.array((19, 22, 31), F), L.step(-.02, -.45, a) * .60)
    if VEINES:
        from scipy.spatial import cKDTree
        d, _ = cKDTree(np.array(VEINES)).query(t.here, workers=-1)
        c = L.mix(c, np.array((66, 104, 160), F), (np.clip(1 - d / .030, 0, 1) ** 2 * .62).astype(F))
    return c


def eclair(bag, field, start, way, long, r=.0042, seed=1, depth=2, step=.024, wild=.62, mat='lueur_foudre', inside=None):
    """Un éclair qui court sur la peau et se ramifie."""
    rnd = np.random.default_rng(seed)
    p, d = field.settle(start, .0008)[0], L.unit(way)
    pts, nor = [p], [field.normal(p, .015)[0].astype(float)]
    n = max(2, int(long / step))
    for k in range(n):
        m = nor[-1]
        turn = L.unit(d + np.cross(m, d) * rnd.normal(0, wild) + rnd.normal(0, .12, 3))
        q = field.settle(pts[-1] + turn * step * rnd.uniform(.7, 1.3), .0008)[0]
        if inside is not None and not inside(q):
            break
        pts.append(q)
        nor.append(field.normal(q, .015)[0].astype(float))
        d = L.unit(d * .88 + turn * .12)
        if depth and k > 0 and rnd.random() < (.34 if depth > 1 else .26):
            s_ = rnd.choice((-1, 1))
            w = L.unit(turn * .75 + np.cross(m, turn) * s_ * rnd.uniform(.6, 1.0))
            eclair(bag, field, q, w, long * (1 - k / n) * rnd.uniform(.35, .65), r * .68, int(rnd.integers(1 << 30)), depth - 1, step * .9, wild, mat, inside)
    if len(pts) < 3:
        return
    P, N = np.array(pts), np.array(nor)
    VEINES.extend(P)
    T_, _, B = L.frames(P, N)
    w = (r * np.interp(np.linspace(0, 1, len(P)), [0, .15, .7, 1], [.75, 1, .72, .12]))[:, None]
    bag.grid(mat, np.stack([P - B * w - N * .0010, P + N * w * .55, P + B * w - N * .0010], 1), np.linspace(0, 1, len(P)), np.array([0, .5, 1.0]))


def galet(b, bag, at, normal, up, r=.027, glyph=0, seed=1):
    """Galet de rivière gravé d'une rune qui luit, tenu par deux brins de cuir."""
    n = L.unit(normal)
    at = np.asarray(at, float)
    K.ball(bag, 'ardoise', at + n * r * .30, r, n, 6, 11, .52)
    R.rune(bag, 'lueur_foudre', at + n * r * (.30 + .50), n, up, r * 1.05, glyph, .0021, 1.1)
    u = L.unit(np.cross(n, up))
    v = np.cross(u, n)
    for a in (.8, -.8):
        d = u * math.cos(a) + v * math.sin(a)
        L.tube(bag, 'cuir_bride', [at + d * r * 1.04, at + d * r * .80 + n * r * .66, at + d * r * .62 + n * r * .80], [.0030, .0030, .0026], 4)


def orage(b, q, dressed, hd, p, cut):
    """Éclairs qui courent sous le poil, crins soulevés par le vent et clairs au bout, galets à runes,
    drap de laine d'orage, cuivre."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((30, 30, 34), (64, 63, 68)), rust=.2, thread=(98, 104, 112))
    b.swatches['metal_cuivre'] = T.Swatch(lambda t: M.iron(t, (58, 40, 32), (108, 74, 54), (52, 66, 60), .45, 8, .7), .16, .10, 1.2, wrap=True, lie='across')
    foudre = lambda u, v: L.mix(np.array((34, 74, 150), F), np.array((128, 150, 174), F), (1 - np.abs(u * 2 - 1)) ** 1.5)
    b.swatches['lueur_foudre'] = T.Swatch(foudre, .05, .02, 1.0, unit=True, shade=1.0)
    b.swatches['lueur_meche'] = At.Meches(At.Palette(((10, 14, 24), (54, 88, 138)), ((12, 18, 30), (96, 124, 156))), long=.34, wide=.060, res=1.4, seed=17, strands=15)
    b.swatches['ardoise'] = T.Swatch(M.speckle_tile((58, 62, 68), (86, 92, 98), 3), .06, .06, 1.1, unit=True)
    rag = lambda Z, k: .022 * np.sin(Z * 37 + k) + .016 * np.sin(Z * 83 + 2 * k) + .012 * np.sin(Z * 151 + k)

    def edge(XX, YY, ZZ):
        zz, y = ZZ / q.Z, (YY - q.lo) / q.Y + .80
        side = np.where(XX > 0, 1.7, .4)
        return H.boite(zz - .04, y - 1.61 - rag(ZZ, side), .37, .60, .04) * q.Z

    def drap(t, inside):
        """Laine d'orage : nuages foulés, zigzags d'argent, bas brûlé."""
        a = L.fbm(t.P * np.array([1, 1.7, 1], F), 7, 4, 6)
        c = L.mix(np.array((38, 43, 53), F), np.array((72, 79, 92), F), L.step(-.4, .5, a))
        y = (t.P[:, 1] - q.lo) / q.Y + .80
        for k, h in enumerate((1.115, 1.155)):
            zig = np.abs(((t.P[:, 2] / .075) % 1) - .5) * 2
            c = L.mix(c, np.array((112, 118, 124), F), L.step(.0085, .0060, np.abs(y - h - .042 * zig)))
        d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
        c = L.mix(c, np.array((16, 15, 17), F), L.step(.030, .004, d + .012 * a))
        return H.laine(t, c, .0044, .16)
    H.tapis(b, q, trunk, 'laine_orage', drap, z=(-.36, .46), low=.94, tris=1300, t1=.016, inside=edge)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir((28, 28, 32), (62, 61, 66)), tris=1400, pommel=1.10)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir((28, 28, 32), (62, 61, 66), 9), tris=440, low=1.06, z=-.05, half=.125, t=(.016, .030))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.056)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_cuivre', trunk)
    info = H.poitrail(b, q, bag, 'cuir_sangle', trunk, wide=.040)
    for k, (pt, n, tt, _) in enumerate(K.along(info, .098)):
        galet(b, bag, pt, n, (0, 1, 0), .0265 + .006 * (k % 3 == 1), k, k)
    H.croupiere(b, q, bag, 'cuir_bride', trunk)
    b.bag('corps', bag, angle=45)
    # éclairs : garrot, épaule, flanc, croupe
    veins = L.Kitbag()
    clear = lambda P: not (abs(P[2] / q.Z - .04) < .40 and (P[1] - q.lo) / q.Y + .80 > .99)
    for s_ in (-1, 1):
        for i, (at, way, ln, r) in enumerate((((.10, 1.46, -.47), (.8, -1, -.25), .62, .0052), ((.16, 1.36, -.60), (.5, -.9, -.6), .42, .0042), ((.12, 1.47, .47), (.7, -.9, .35), .74, .0054), ((.08, 1.46, .62), (.6, -.6, .7), .46, .0042), ((.27, 1.02, -.30), (0, -.25, 1), .66, .0040), ((.24, .98, .44), (0, .35, .8), .40, .0036))):
            eclair(veins, trunk, q(at[0] * s_, at[1], at[2]), (way[0] * s_, way[1], way[2]), ln, r, 11 + i * 5 + (s_ > 0) * 100, 2, inside=clear)
    b.bag('corps', veins, angle=60, fix=False)
    b.lamp('corps', q(-.62, 1.30, -.30), (.42, .66, 1.0), 1.15, 3.0)
    for n, seeds in (('avant', (5, 9)), ('arriere', (7, 3))):                                       # jambes, des deux côtés
        veins, f = L.Kitbag(), dressed[n][0]
        hip, knee = b.joint(n), b.joint(n + '_bas')
        for s_, sd in zip((-1, 1), seeds):
            at = hip * .78 + knee * .22
            eclair(veins, f, f.cast(at + (s_ * .20, 0, 0), (-s_, 0, 0), .4), knee - hip, .30 if n == 'avant' else .34, .0040, sd, 1, inside=lambda P: P[1] > knee[1] + .02)
        b.bag(n, veins, angle=60, fix=False)
        veins, f = L.Kitbag(), dressed[n + '_bas'][0]
        sole = b.joint(n + '_pied')
        for s_, sd in zip((-1, 1), seeds):
            at = knee * .92 + sole * .08
            eclair(veins, f, f.cast(at + (s_ * .12, 0, 0), (-s_, 0, 0), .24), sole - knee, .24, .0032, sd + 20, 1, .020, inside=lambda P: P[1] > .16)
        b.bag(n + '_bas', veins, angle=60, fix=False)
    # tête et encolure
    veins = L.Kitbag()
    o, out_, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    for s_ in (-1, 1):
        eclair(veins, both, o + np.array([.17 * s_, .10, -.06]), (0, rise, -out_), .66, .0048, 31 + s_, 2)
        eclair(veins, both, o + np.array([.15 * s_, -.02, -.14]), (0, rise * .9, -out_), .40, .0038, 51 + s_, 1)
        eclair(veins, head, hd.at(.085 * s_, .010, .150), hd.way(0, -.25, 1), .26 * hd.s, .0032, 71 + s_, 1, .018)
        eclair(veins, head, hd.at(.050 * s_, .090, .100), hd.way(0, -.10, 1), .22 * hd.s, .0030, 81 + s_, 1, .018)
    b.bag('tete', veins, angle=60, fix=False)
    b.lamp('tete', hd.at(-.40, .10, .22), (.42, .66, 1.0), .75, 2.0)
    bag = L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_cuivre', wide=.021)
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    c = head.settle(hd.at(0, .10, .112), .004)[0]
    galet(b, bag, c, head.normal(c, .02)[0], hd.way(0, .5, -1), .028, 6, 3)
    b.bag('tete', bag, angle=45)
    # crins soulevés par le vent
    bag, glow = L.Kitbag(), L.Kitbag()
    line = C.crete(b, q, hd, both, 28)
    wind = (-.10, -.10, 1.0)
    C.criniere(b, bag, 'criniere', both, line, (.23, .31, .35, .25), .046, 3, both=.42, guide=C.derriere(hd), steps=7, curl=.62, wave=.50, sway=.24, fall=wind, kinds=((0, 1), (1, 2), (2, 3, 1)))
    C.criniere(b, glow, 'lueur_meche', both, line[2:-2:2], (.25, .35, .37, .27), .030, 1, both=.45, guide=C.derriere(hd), steps=7, curl=.70, wave=.50, sway=.24, lift=.022, fall=wind, kinds=((0, 1),), seed=23)
    C.toupet(b, hd, bag, 'criniere', head, .16, 14)
    b.bag('tete', bag, angle=60)
    b.bag('tete', glow, angle=60)
    bag, glow = L.Kitbag(), L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .92, .046, 46, puff=1.10, wave=2.4, stream=.42)
    C.queue(b, q, glow, 'lueur_meche', trunk, .98, .034, 14, seed=5, puff=1.16, wave=2.8, kinds=(0, 1), stream=.46, stump=False)
    b.bag('corps', bag, angle=60)
    b.bag('corps', glow, angle=60)
    C.fanons(b, q, dressed, 'criniere', .10, .150, 16)


# --- 37.3 : le coureur des cimes ----------------------------------------------------------------------

LOUVET = dict(base=(112, 92, 65), top=(92, 74, 53), under=(132, 114, 87), leg=(46, 37, 31), skull=(98, 80, 58), cheek=(118, 100, 75), muzzle=(108, 95, 80), ring=(52, 41, 33), mane=(36, 29, 25),
              blanc=(126, 122, 112), raie=1.0, raie_c=(34, 27, 23), sheen=.14, tips=.16)
DEUX_TONS = At.Palette.of((30, 24, 21), (44, 36, 30), (126, 114, 92), (142, 131, 110), root=.62)


def primitif(t, c, H_, x, y, z):
    """Zébrures des jambes, croix de l'épaule, masque sombre du nez."""
    P = wander(t.P, 18, .012, 6)
    leg = L.step(1.02, .84, y) * L.step(.22, .40, t.P[:, 1])
    bars = L.step(.25, .75, np.sin(P[:, 1] * 118 + 2.2 * L.gnoise(P * F(9), 4)) + .5 * L.gnoise(P * F(26), 8))
    c = L.mix(c, np.array((38, 30, 25), F), bars * leg * .62)
    cross = L.step(.050, .022, np.abs(z + .47 - .10 * (1.45 - y))) * L.step(1.12, 1.26, y)
    c = L.mix(c, np.array((40, 32, 27), F), cross * .70)
    nose = L.step(.30, .46, H_[:, 2]) * L.step(-.13, -.10, H_[:, 1]) * L.step(.56, .50, H_[:, 2])
    c = L.mix(c, np.array((52, 42, 35), F), nose * .55)
    return c


def os_grave(low=(92, 82, 64), high=(134, 124, 102), seed=3):
    """Plaque d'os gravée de cercles pointés et de chevrons noircis (V en travers, S le long)."""
    def paint(t):
        c, h = M.ossuary(t, low, high, seed, stain=(84, 68, 44), crack=.6)
        u, v = (t.S / .034) % 1 - .5, (t.V / .034 + .5) % 1 - .5
        r = np.hypot(u, v)
        ink = L.step(.060, .035, np.abs(r - .30)) + L.step(.10, .06, r) + L.step(.05, .03, np.abs(r - .43)) * .6
        ink = np.clip(ink, 0, 1)
        return L.mix(c, np.array((38, 28, 22), F), ink * .82), h - .0007 * ink
    return paint


def plaque(bag, mat, at, normal, up, wide, high, thick=.007, bend=.10):
    """Plaque aux coins ronds, un peu bombée ; S de haut en bas, V en travers, depuis le milieu."""
    n, v = L.unit(normal), np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    u = np.cross(v, n)
    at = np.asarray(at, float)
    rows, S = [], []
    for y in np.array([-.5, -.42, 0, .42, .5]):
        w = wide / 2 * (1.0 if abs(y) < .45 else .72)
        row = []
        for x, h in ((-1, -.4), (-.94, .6), (0, 1.0), (.94, .6), (1, -.4)):
            row.append(at + v * -y * high + u * x * w + n * (thick * h - bend * wide * (x * x) * .5))
        rows.append(row), S.append(y * high)
    bag.grid(mat, np.array(rows), np.array(S), np.array([-1, -.94, 0, .94, 1]) * wide / 2)


def bois_de_renne(bag, mat, foot, side, size=1.0, seed=1):
    """Petit bois de renne : merrain courbe et trois andouillers."""
    foot = np.asarray(foot, float)
    s_ = side
    P = L.spline([foot, foot + np.array([s_ * .030, .060, .012]) * size, foot + np.array([s_ * .070, .125, .000]) * size, foot + np.array([s_ * .085, .195, -.040]) * size, foot + np.array([s_ * .070, .245, -.085]) * size], 15)
    L.tube(bag, mat, P, np.interp(np.linspace(0, 1, 15), [0, .1, .6, 1], [.0185, .0150, .0110, .0035]) * size, 7)
    for i, way, ln in ((3, (s_ * .2, .35, -1), .085), (7, (s_ * .9, .55, .35), .075), (11, (s_ * .6, .9, .45), .060)):
        d = L.unit(way)
        a = P[i]
        L.tube(bag, mat, L.spline([a, a + d * ln * .5 * size + (0, .004, 0), a + (d * ln + np.array([0, ln * .30, 0])) * size], 7), np.array([.0098, .0090, .0080, .0068, .0055, .0040, .0018]) * size, 6)
    return P


def raquette(bag, at, way, normal, long=.62, wide=.24, wood='bois_tourne', web='babiche'):
    """Raquette à neige : cadre de frêne, traverses et laçage de babiche."""
    d, n = L.unit(way), np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    u = np.cross(d, n)
    at = np.asarray(at, float)
    half = lambda t: wide / 2 * np.interp(t, [0, .10, .30, .55, .80, 1.0], [.55, .92, 1.0, .82, .40, .055])
    ts = np.linspace(0, 1, 13)
    bow = lambda t: n * (.030 * max(0, .22 - t) / .22)
    left = [at + d * (t - .45) * long + u * half(t) + bow(t) for t in ts]
    right = [at + d * (t - .45) * long - u * half(t) + bow(t) for t in ts[::-1]]
    front = [at + d * (-.45 - .040) * long + u * wide * k + bow(0) for k in (-.12, .12)]
    frame = np.array(left + right + front)
    K.closed_tube(bag, wood, frame, .0082, 5, up=n)
    for t in (.27, .60):
        a, c = at + d * (t - .45) * long, half(t)
        L.tube(bag, wood, [a - u * c, a + u * c], [.0070, .0070], 5)
    pts = lambda t, k: at + d * (t - .45) * long + u * half(t) * k
    for k in np.linspace(.04, .84, 13):                                                            # laçage croisé
        for s_ in (1, -1):
            e = min(1.0, k + .16)
            L.tube(bag, web, [pts(k, s_), pts(e, -s_)], [.0023, .0023], 3, caps=False)


def cimes(b, q, dressed, hd, p, cut):
    """Aucun métal : selle de peau à bois de renne, plaques d'os gravées, plumes de lagopède, cordes de
    crin, raquettes et corde de montagne derrière la selle."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((58, 40, 28), (112, 80, 54)), thread=(130, 112, 82))
    b.swatches['corde_crin'] = R.corde((34, 28, 24), (112, 100, 80), 6)
    b.swatches['os'] = T.Swatch(lambda t: M.ossuary(t, (92, 82, 64), (136, 126, 104), 5, stain=(84, 68, 44)), .24, .10, 1.2, wrap=True, lie='across')
    b.swatches['os_plaque'] = T.Swatch(os_grave(), .12, .10, 1.6, v0=-.05, u0=-.06) if 0 else T.Swatch(os_grave(), .30, .10, 1.5, wrap=True, v0=-.05)
    b.swatches['plume'] = T.Swatch(R.penne((116, 112, 103), (142, 138, 129), quill=(110, 98, 78), seed=2, tip=(38, 32, 29)), .17, .045, 1.4, unit=True)
    b.swatches['babiche'] = T.Swatch(M.flat_tile((96, 80, 54), (128, 112, 82), 4), .05, .02, 1.0, unit=False) if 0 else R.corde((92, 76, 52), (132, 114, 82), 9)
    b.swatches['renne'] = At.Meches(At.Palette.of((70, 62, 54), (98, 89, 77), (124, 116, 102), root=.70), long=.08, wide=.034, res=1.3, seed=14, strands=6)

    def lainage(t, inside):
        """Laine de mouton gris, rose des neiges tricotée en brun et liserés de garance."""
        c, d = H.bordure(t, inside, [(.0, .008, (44, 36, 31))], (98, 92, 82))
        y = (t.P[:, 1] - q.lo) / q.Y + .80
        for a, e, col in ((1.030, 1.042, (88, 36, 28)), (1.058, 1.064, (46, 38, 33)), (1.196, 1.202, (46, 38, 33)), (1.216, 1.228, (88, 36, 28))):
            c = L.mix(c, np.array(col, F), L.step(a - .002, a + .002, y) * L.step(e + .002, e - .002, y))
        size = .118                                                                                # étoile à huit branches, en mailles carrées
        u, v = (t.P[:, 2] / size) % 1 - .5, np.clip((y - 1.130) / size, -.56, .56)
        cell = 1 / 17
        u, v = np.abs((np.floor(u / cell) + .5) * cell), np.abs((np.floor(v / cell) + .5) * cell)
        big, small = np.maximum(u, v), np.minimum(u, v)
        star = (big < .47) & (small < .235) & (small > .035) & (big - small < .27) & (big + small < .70)
        c = L.mix(c, np.array((46, 38, 33), F), (star | ((np.abs(u - .47) < .02) & (v < .10))) * .92)
        return H.laine(t, c, .0046, .22)

    def peau(t, inside):
        """Peau de renne : poil couché, gris brun à dos sombre et bords pâles."""
        d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
        hair = L.gnoise((t.P * np.array([60, 14, 150], F)).astype(F), 5) + .6 * L.gnoise((t.P * np.array([130, 30, 330], F)).astype(F), 6)
        c = L.mix(np.array((72, 63, 54), F), np.array((104, 94, 80), F), L.step(-.6, .6, hair))
        c = L.mix(c, np.array((126, 118, 104), F), L.step(.085, .020, d + .030 * L.fbm(t.P, 14, 3, 3)) * .75)
        return c, .0007 * hair
    H.tapis(b, q, trunk, 'lainage', lainage, z=(-.33, .40), low=1.00, tris=1200, t1=.017, r=.03)
    wavy = lambda XX, YY, ZZ: H.boite(ZZ / q.Z - .02, (YY - q.lo) / q.Y + .80 - 1.70 - .030 * np.sin(ZZ * 19 + np.sign(XX)) - .018 * np.sin(ZZ * 43), .285, .52, .09) * q.Z
    H.tapis(b, q, trunk, 'renne_selle', peau, z=(-.28, .33), low=1.13, tris=1100, t1=.034, inside=wavy)
    hold = L.Kitbag()                                                                              # le bord de la peau
    zs = np.linspace(-.24, .28, 21)
    line = trunk.settle(np.array([q(s_ * .27, 1.205 + .03 * math.sin(z * 19 * q.Z + s_), z) for s_ in (-1, 1) for z in zs]), .024)
    C.pendre(hold, 'renne', trunk, line, .060, .036, L.unit(trunk.normal(line, .02) * .5 + np.array([0, -.8, 0])), .018, 2, .3, .5, 8, True, .30, .9, (0, 1, 2))
    b.bag('corps', hold, angle=60)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir((54, 38, 27), (110, 80, 55)), tris=1200, pommel=.55, cantle=.60, z=.0, lift=.022)
    bag = L.Kitbag()
    for z in (-.120, -.085):
        P, out = R.tour([trunk], q(0, 1.14, z), (0, 0, 1), (0, -1, 0), 44, .034, .6, 4)
        K.closed_tube(bag, 'corde_crin', P, .0115, 6, ref=K.CORD)
    H.etriers(b, q, bag, 'cuir_bride', 'bois_tourne', trunk, size=1.05)
    y = H.dos(trunk, -.225 * q.Z)
    for s_ in (1, -1):
        bois_de_renne(bag, 'os', (s_ * .030, y + .060, -.228 * q.Z), s_, .92, 3)
    # poitrail : corde de crin, plaques d'os, plumes
    info = H.poitrail(b, q, bag, 'cuir_sangle', trunk, wide=.034)
    spots = list(K.along(info, .070))
    for k, (pt, n, tt, _) in enumerate(spots):
        plaque(bag, 'os_plaque', pt + n * .004 - np.array([0, .004, 0]), n, (0, 1, 0), .050, .078)
    for k in range(len(spots) - 1):                                                                # pointes de bois de renne entre les plaques
        pt, n = (spots[k][0] + spots[k + 1][0]) / 2, L.unit(spots[k][1] + spots[k + 1][1])
        foot = pt - np.array([0, .012, 0]) + n * .009
        tip = foot + np.array([0, -.074 - .012 * (k % 2), 0]) + n * .014
        L.tube(bag, 'os', [foot, foot * .5 + tip * .5 + n * .004, tip], [.0085, .0066, .0014], 6)
    H.croupiere(b, q, bag, 'cuir_bride', trunk)
    # derrière : peau roulée, raquettes en croix, corde lovée
    y0 = H.dos(trunk, .40 * q.Z)
    b.swatches['renne_roule'] = T.Swatch(lambda u, v: np.array((92, 82, 69), F) * (1 + .22 * L.gnoise(np.stack([u * 60, v * 9, u * 0], 1).astype(F), 3))[:, None], .40, .30, 1.1, unit=True)
    Y.rouleau(bag, 'renne_roule', (-.25, y0 + .070, .385 * q.Z), (.25, y0 + .070, .385 * q.Z), .064)
    fur, rnd = L.Kitbag(), np.random.default_rng(6)                                                # poil de la peau roulée
    a_, x_ = rnd.uniform(-.6, math.pi + .4, 110), rnd.uniform(-.245, .245, 110)
    N_ = np.stack([a_ * 0, np.sin(a_), np.cos(a_)], 1)
    P_ = np.stack([x_, y0 + .070 + .062 * np.sin(a_), .385 * q.Z + .062 * np.cos(a_)], 1)
    for i in range(110):
        d = L.unit(np.array([rnd.uniform(-.5, .5), N_[i][2], -N_[i][1]]) * -1 + N_[i] * .34)
        C.meche(fur, 'renne', P_[i] + d * .062 * np.linspace(0, 1, 3)[:, None], np.array([.016, .024, .003]), N_[i], .24, rnd, kind=int(rnd.integers(3)))
    b.bag('corps', fur, angle=60, fix=False)
    for x in (-.12, .12):
        ring = [(x, y0 + .070 + .071 * math.sin(a), .385 * q.Z + .071 * math.cos(a)) for a in np.linspace(0, math.tau, 13)]
        L.tube(bag, 'corde_crin', ring, [.0080] * 13, 5, ref=K.CORD)
    for s_ in (1, -1):
        c = H.flanc(trunk, q(0, 1.24, 0)[1], .52 * q.Z, s_) + np.array([s_ * .040, .050, .0])
        raquette(bag, c, (s_ * -.10, -1, -.10), (s_, .16, 0), .60, .235)
        H.laniere(bag, 'cuir_bride', [c + (-s_ * .010, .145, 0), q(.13 * s_, 1.49, .44), q(.03 * s_, 1.52, .42)], (s_ * .5, .8, 0), .020, .006, 7)
    c0 = H.flanc(trunk, q(0, 1.20, 0)[1], .33 * q.Z, 1) + np.array([.045, .02, 0])
    for k in range(4):                                                                             # corde lovée, à droite
        ring = np.array([c0 + np.array([.010 * k - .012, (.105 - .006 * k) * math.cos(a), (.060 - .003 * k) * math.sin(a) + .004 * k]) for a in np.arange(16) / 16 * math.tau])
        K.closed_tube(bag, 'babiche', ring, .0085, 5, ref=K.CORD)
    b.bag('corps', bag, angle=45)
    # tête : bride de cuir brut, branches d'os, plumes
    bag = L.Kitbag()
    rings, lines = H.bride(b, q, hd, head, bag, 'cuir_bride', 'os', wide=.020, ring=.021)
    H.renes(b, q, hd, bag, 'corde_crin', both, wide=.016, thick=.013)
    for k in (1, -1):
        a = hd.pts([(.066 * k, .020, .440), (.069 * k, -.030, .465), (.070 * k, -.085, .470), (.068 * k, -.125, .440)])
        L.tube(bag, 'os', L.spline(a, 9), np.array([.0060, .0085, .0100, .0105, .0105, .0098, .0085, .0060, .0025]), 7, flat=.75)
        c = head.settle(hd.at(.086 * k, .046, .012), .006)[0]
        n = head.normal(c, .02)[0].astype(float)
        plaque(bag, 'os_plaque', c, n, hd.way(0, 1, 0), .036, .036, .006)
        for j, a_ in enumerate((-.35, .0, .32)):
            R.grande_plume(bag, 'plume', c + n * .008, L.unit(hd.way(.35 * k, -.80, -.9) + hd.way(0, 1, 0) * a_), n, .150 - .014 * abs(j - 1), .036, bow=.14, side=.08 * (j - 1), n=5)
    c = head.settle(hd.at(0, .090, .170), -.003)[0]
    plaque(bag, 'os_plaque', c, head.normal(c, .02)[0], hd.way(0, .4, -1), .046, .074, .006)
    b.bag('tete', bag, angle=45)
    # crinière en brosse, crème dehors et noire au milieu
    bag = L.Kitbag()
    line = C.crete(b, q, hd, both, 34, .04, .95)
    C.brosse(b, bag, 'criniere', line, (.075, .115, .120, .070), .034, 3, 3, .30, .22, kinds=((2, 3), (0, 1), (2, 3)))
    C.toupet(b, hd, bag, 'criniere', head, .12, 14, kinds=(0, 1, 2, 3))
    for k, (i, ln) in enumerate(((7, .15), (13, .17), (20, .16))):                                  # plumes nouées dans la brosse
        a = line[i] + np.array([-.022, .004, 0])
        for j in range(2):
            R.grande_plume(bag, 'plume', a, (-.55, -.65 + .22 * j, .50 + .2 * j), (-1, .3, 0), ln - .02 * j, .036, bow=.18, side=.05, n=5)
    b.bag('tete', bag, angle=55)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .88, .046, 48, puff=1.10, kinds=(0, 1, 0, 2, 3, 2))
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .115, .165, 18, kinds=(0, 1, 0, 1, 2))
    cut('corps', .036, lambda P, n: L.step(-.15, -.55, n[:, 1]) * L.step(b.zb * .9, b.zb * .6, P[:, 2]), long=.9, wide=.24, lift=.14, segs=2, sag=.35)


MODELS = {
    '37.1': dict(visage='arabe', colors=ISABELLE, mane=CREME, after=jarl, bulk=.95, neck=.98, arch=1.14, leg=.98, hoof=1.0, head=.98, ear=1.02, muscle=1.08, eye=((104, 70, 34), (50, 30, 16)), nose_pink=(134, 98, 88), tris=dict(corps=4600, tete=5800)),
    '37.2': dict(colors=ORAGE, mane=NUEES, after=orage, bulk=.95, neck=.96, arch=1.10, leg=.98, hoof=1.0, head=.98, ear=1.04, ear_back=.25, muscle=1.12, ribs=1.6, marks=nuees, eye=((120, 156, 196), (36, 70, 132)), eye_mat='lueur_oeil', eye_dim=.72,
                 ear_in=(36, 40, 50), ear_hair=(66, 74, 88), rim=(8, 9, 13), nose=(24, 26, 33), hoof_dark=(20, 22, 28), hoof_light=(62, 68, 80), tris=dict(corps=4800, tete=5800)),
    '37.3': dict(visage='arabe', colors=LOUVET, mane=DEUX_TONS, after=cimes, bulk=1.0, neck=1.10, arch=1.14, leg=1.02, hoof=1.02, head=1.02, ear=.88, hair=1.35, fur=dict(sleek=(.026, .080), deep=.72, tones=.12, strands=.24, relief=.65), puff=.03, muscle=1.02, marks=primitif,
                 eye=((112, 74, 34), (50, 30, 16)), tris=dict(corps=4400, tete=5400)),
}

if __name__ == '__main__':
    C.cheval('courser', sys.argv[2], MODELS[sys.argv[3]]).finish()
