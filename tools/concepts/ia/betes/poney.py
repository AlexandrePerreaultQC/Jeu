"""Poney (PNJ 35), trois propositions : 35.1 le colporteur, 35.2 le poney de la mine, 35.3 le poney
de la Saint-Jean. Le corps et les crins viennent de monture.py, le harnais de harnais.py.
Usage : python poney.py <dépôt> <dossier> <35.1|35.2|35.3> [brouillon]"""
import math
import random
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, wander
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R
import visages


# --- Objets du bât ------------------------------------------------------------------------------

def osier(low=(74, 52, 30), high=(142, 108, 66), seed=3, cell=.030, rod=.0125):
    """Vannerie : brins couchés qui passent devant puis derrière les montants. S : le tour, V : la hauteur."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        a, b = t.S / cell, t.V / rod
        over = (np.floor(a) + np.floor(b)) % 2
        x = 2 * (b % 1) - 1
        bend = np.abs(2 * (a % 1) - 1)
        lit = np.sqrt(np.clip(1 - x * x, 0, 1)) * np.where(over > 0, 1 - .30 * bend ** 3, .62 + .30 * bend ** 2)
        tone = L.gnoise(np.stack([np.floor(b) * 7.3, np.floor(a / 6) * 3.1, b * 0], 1).astype(F), seed)
        fib = L.gnoise(np.stack([t.S * 60, t.V * 700, t.S * 0], 1).astype(F), seed + 1)
        stake = L.step(.30, .16, bend * 0 + np.abs((a % 1) - .5)) * (over < 1)
        k = np.clip(.10 + .70 * lit + .16 * tone + .10 * fib, 0, 1)
        c = L.mix(L.mix(low, high, k), high * .82, stake * .45)
        return c * (.50 + .62 * lit)[:, None], .0032 * lit + .0010 * stake
    return paint


def panier(b, bag, centre, half, high, seed=1, side=-1, mat='osier'):
    """Panier de bât : fond plus étroit, ventre rond, bord tressé. half : (demi-largeur x, demi-longueur z).
    Rend fn(x, z) -> point du dessus, et la hauteur du bord."""
    n = 26
    a = np.linspace(0, math.tau, n + 1)
    e = .62                                                                       # carré arrondi
    ring = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e], 1)
    o = np.asarray(centre, float)
    prof = [(0, .02), (0, .80), (.12, .90), (.45, 1.0), (.80, .98), (1.0, 1.03), (.96, .93), (.72, .88), (.66, .02)]  # le dernier : le fond, sous les denrées
    rows, S = [], None
    for y, r in prof:
        rows.append(np.stack([o[0] + ring[:, 0] * half[0] * r, np.full(n + 1, o[1] + (y - .5) * high), o[2] + ring[:, 1] * half[1] * r], 1))
    G = np.stack(rows, 1)
    S = L.arc_length(G[:, 3])
    V = np.array([.02, .06, .08, .5 * high, .85 * high, high, high * .96, high * .72, high * .72 - half[0]])
    bag.grid(mat, G, S, V)
    top = o[1] + high / 2
    rim = np.stack([o[0] + ring[:-1, 0] * half[0], np.full(n, top + .004), o[2] + ring[:-1, 1] * half[1]], 1)
    K.closed_tube(bag, 'corde_osier', rim, .0125, 6, up=(0, 1, 0))
    K.closed_tube(bag, 'corde_osier', np.stack([o[0] + ring[:-1, 0] * half[0] * .86, np.full(n, o[1] - high * .47), o[2] + ring[:-1, 1] * half[1] * .86], 1), .010, 5, up=(0, 1, 0))
    return lambda x, z, y=0.0: np.array([o[0] + x * half[0], top + y, o[2] + z * half[1]])


def rouleau(bag, mat, a, b_, r, sides=11, turns=3):
    """Étoffe roulée : cylindre dont les bouts montrent la spirale (S de 0 à 1 : bout, corps, bout)."""
    a, b_ = np.asarray(a, float), np.asarray(b_, float)
    d = L.unit(b_ - a)
    u = L.unit(np.cross(d, [.31, .9, .23]))
    w = np.cross(d, u)
    ang = np.arange(sides) / sides * math.tau
    ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w
    prof = [(a + d * .012, .02, .0), (a + d * .004, .55, .05), (a, .94, .10), (a + d * .008, 1.0, .12), (a * .5 + b_ * .5, 1.03, .5), (b_ - d * .008, 1.0, .88), (b_, .94, .90), (b_ - d * .004, .55, .95), (b_ - d * .012, .02, 1.0)]
    bag.grid(mat, np.array([p + ring * r * k for p, k, _ in prof]), np.array([s for *_, s in prof]), np.linspace(0, 1, sides + 1), closed=True)


def etoffe(ground, stripes=(), seed=1):
    """Tuile d'une étoffe roulée : spirale aux bouts, rayures sur le corps ; stripes : [(de, à, couleur)]."""
    ground = np.asarray(ground, F)

    def paint(u, v):
        c = np.broadcast_to(ground, (len(u), 3)).copy()
        for a, b_, color in stripes:
            c = L.mix(c, np.asarray(color, F), ((v > a) & (v < b_)).astype(F))
        end = np.minimum(v, 1 - v)
        coil = np.sin((end / .11 * 4 + u) * math.tau)
        c = np.where((end < .11)[:, None], c * (.62 + .38 * L.step(-.4, .5, coil))[:, None], c)
        weave = np.sin(u * 190) * np.sin(v * 260)
        fold = L.fbm(np.stack([u * 2, v * 9, u * 0], 1).astype(F), 1.0, 3, seed)
        return c * (1 + .07 * weave + .22 * fold)[:, None]
    return paint


def chaudron(bag, mat, at, r, handle='metal_fer', lean=(0, 0, 0)):
    up = L.unit(np.array([0, 1, 0]) + np.asarray(lean, float))
    R.tourne(bag, mat, at, up, [(0, 0), (.06 * r, .55 * r), (.30 * r, .90 * r), (.70 * r, 1.0 * r), (1.10 * r, .92 * r), (1.22 * r, .98 * r), (1.28 * r, 1.08 * r), (1.30 * r, .98 * r), (1.0 * r, .84 * r), (.4 * r, .80 * r), (.3 * r, 0)], 14)
    top = np.asarray(at, float) + up * 1.24 * r
    a = np.linspace(0, math.pi, 9)
    K_ = np.array([top + np.array([0, math.sin(x) * r * 1.15, math.cos(x) * r * 1.02]) for x in a])
    L.tube(bag, handle, K_, [.0052] * 9, 5)
    return top + np.array([0, r * 1.15, 0])


def poele(bag, mat, at, normal, r, way, long, handle='metal_fer'):
    """Poêle pendue par son manche : normal, le fond ; way : vers le bout du manche."""
    n, d = L.unit(normal), L.unit(way)
    R.tourne(bag, mat, at, n, [(.004, 0), (.004, .72 * r), (-.012, .92 * r), (-.030, 1.0 * r), (-.032, .95 * r), (-.016, .84 * r), (-.003, .62 * r), (-.002, 0)], 14)
    p = np.asarray(at, float) - n * .024 + d * r * .95
    L.tube(bag, handle, [p, p + d * long * .5 - n * .010, p + d * long], [.010, .0075, .0110], 5, flat=.5, up=n)


# --- 35.1 : le poney du colporteur ----------------------------------------------------------------

ALEZAN = dict(base=(86, 58, 38), top=(68, 45, 31), under=(116, 88, 60), leg=(126, 100, 70), skull=(80, 53, 35), cheek=(96, 68, 46), muzzle=(112, 90, 74), ring=(60, 42, 31), mane=(108, 86, 60),
              blanc=(142, 134, 120), liste=1.15, tips=.20, sheen=.10)
LAVES = At.Palette.of((96, 76, 52), (122, 101, 73), (144, 123, 93), (164, 145, 115), root=.58)

COURTEPOINTE = ((92, 44, 36), (62, 74, 57), (46, 58, 70), (112, 86, 46), (106, 97, 78), (72, 52, 41))


def patchwork(t, inside):
    """Courtepointe : carrés dépareillés, piqués à gros points."""
    size = .082
    side = np.sign(t.P[:, 0])
    a, b_ = t.P[:, 2] / size, (t.P[:, 1] * 1.05 + np.abs(t.P[:, 0]) * -.5) / size
    i, j = np.floor(a), np.floor(b_)
    k = (np.sin(i * 12.9898 + j * 78.233 + side * 4.1) * 43758.5453) % 1
    pal = np.array(COURTEPOINTE, F)
    c = pal[(k * len(pal)).astype(int) % len(pal)]
    x, y = a % 1, b_ % 1
    kind = (np.floor(k * 97) % 4).astype(int)
    small = np.where(kind == 0, np.sin(x * 40) * np.sin(y * 40) > .35, np.where(kind == 1, np.sin(x * 38) > .5, np.where(kind == 2, np.sin((x + y) * 30) > .6, False)))
    c = np.where(small[:, None], c * 1.22 + 9, c)
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    seam = L.step(.055, .0, edge)
    run = np.where(np.minimum(x, 1 - x) < np.minimum(y, 1 - y), y, x)
    thread = L.step(.035, .020, np.abs(edge - .085)) * (np.sin(run * 44) > -.1)
    c = L.mix(c * (1 - .45 * seam)[:, None], (124, 114, 94), thread * .8)
    d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
    c = L.mix(c, (72, 40, 32), L.step(.020, .016, d))
    c, h = H.laine(t, c)
    return c, h - .0040 * seam + .0030 * np.sqrt(np.clip(edge, 0, .3))


def colporteur(b, q, dressed, hd, p, cut):
    """Deux paniers pleins, chaudron, poêle, couverture roulée, courtepointe, clochette, lanterne au bout
    d'une houlette."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((50, 32, 22), (104, 68, 44)))
    b.swatches['osier'] = T.Swatch(osier(), .36, .30, 1.35, wrap=True, lie='across')
    b.swatches['corde_osier'] = R.corde((70, 50, 30), (146, 112, 70), 5)
    b.swatches['etoffe_rouge'] = T.Swatch(etoffe((108, 44, 36), ((.20, .24, (150, 128, 90)), (.76, .80, (150, 128, 90))), 2), .16, .12, 1.2, unit=True)
    b.swatches['etoffe_bleue'] = T.Swatch(etoffe((50, 68, 84), ((.30, .33, (150, 140, 118)), (.36, .39, (150, 140, 118))), 3), .16, .12, 1.2, unit=True)
    b.swatches['etoffe_verte'] = T.Swatch(etoffe((80, 92, 66), (), 4), .14, .10, 1.2, unit=True)
    b.swatches['couverture'] = T.Swatch(etoffe((98, 88, 71), ((.14, .19, (88, 42, 34)), (.22, .245, (54, 66, 78)), (.81, .86, (88, 42, 34)), (.755, .78, (54, 66, 78))), 6), .50, .30, 1.2, unit=True)
    b.swatches['pain'] = T.Swatch(M.speckle_tile((150, 100, 50), (176, 140, 92), 3), .08, .08, 1.0, unit=True)
    b.swatches['pomme'] = T.Swatch(M.speckle_tile((132, 38, 28), (150, 108, 48), 5), .05, .05, 1.0, unit=True)
    b.swatches['verre'] = T.Swatch(M.flat_tile((34, 52, 40), (88, 116, 90), 5, 6.0), .10, .05, 1.0, unit=True)
    b.swatches['lueur_lanterne'] = T.Swatch(M.lamp_tile((60, 26, 8), (186, 108, 34), (240, 196, 110)), .06, .16, 1.2, unit=True, shade=1.0)
    H.tapis(b, q, trunk, 'courtepointe', patchwork, z=(-.32, .74), low=1.06, tris=1500, t1=.020, r=.06)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir((52, 34, 24), (100, 68, 45)), tris=1300, z=-.02)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir((52, 34, 24), (100, 68, 45), 9), tris=420, low=1.05, z=-.05, half=.135, t=(.020, .034))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_fer', trunk, size=.90)
    H.poitrail(b, q, bag, 'cuir_sangle', trunk, wide=.045)
    H.croupiere(b, q, bag, 'cuir_bride', trunk, low=1.10)
    # paniers
    rnd = random.Random(4)
    for side in (-1, 1):
        y, z, hx, hz, high = 1.225, .47, .100, .150, .235
        at = H.flanc(trunk, q(0, y, 0)[1], z * q.Z, side)
        c = np.array([at[0] + side * (hx + .012), q(0, y, 0)[1], z * q.Z])
        top = panier(b, bag, c, (hx, hz), high, side + 3, side)
        inner = top(0, 0, -.03)
        for zz in (.36, .60):                                                                      # sangles du bât, par-dessus le dos
            pts = [np.array([(abs(c[0]) + hx * .3) * s_, 0, zz * q.Z]) + (0, h, 0) for s_, h in ((-1, c[1] + high * .46), (-.72, c[1] + high * .62))]
            back = [q(-.17, 1.47, zz), q(0, 1.50, zz), q(.17, 1.47, zz)]
            if side < 0:
                H.courroie(bag, 'cuir_bride', trunk, [q(-.25, 1.36, zz), *back, q(.25, 1.36, zz)], .026, .006, .024, 16)
            d_ = np.array([side * .012, 0, 0])
            P = np.array([[c[0] - side * hx * .55, q(0, 1.40, 0)[1], zz * q.Z], [c[0] + side * hx * .60, c[1] + high * .53, zz * q.Z], [c[0] + side * (hx + .012), c[1] + high * .30, zz * q.Z], [c[0] + side * (hx + .010), c[1] - high * .10, zz * q.Z], [c[0] + side * hx * .92, c[1] - high * .46, zz * q.Z]])
            H.laniere(bag, 'cuir_bride', P + d_ * 0, (side, .4, 0), .024, .006, 12)
        if side < 0:                                                                               # le panier qu'on voit le plus
            rouleau(bag, 'etoffe_rouge', top(-.25, -.80, .030), top(.10, .10, .110), .046)
            rouleau(bag, 'etoffe_bleue', top(.35, -.70, .020), top(.50, .18, .085), .040)
            rouleau(bag, 'etoffe_verte', top(-.55, -.45, .055), top(-.40, .62, .080), .038)
            for x, zz, lean in ((.25, .50, .10), (-.15, .74, -.05), (.55, .78, .12)):
                R.tourne(bag, 'verre', top(x, zz, -.03), (lean, 1, lean * .5), [(0, .0), (0, .024), (.075, .026), (.095, .012), (.128, .0105), (.130, .013), (.140, .013), (.142, 0)], 8)
                R.tourne(bag, 'bois_tourne', top(x, zz, -.03) + L.unit([lean, 1, lean * .5]) * .138, (lean, 1, lean * .5), [(0, .009), (.016, .010), (.018, 0)], 6)
        else:
            for x, zz, r in ((-.2, -.5, .056), (.35, -.1, .052), (-.3, .15, .050)):
                K.ball(bag, 'pain', top(x, zz, .012), r, (.2, 1, .1), 6, 10, .62)
            for k in range(9):
                K.ball(bag, 'pomme', top(rnd.uniform(-.6, .6), rnd.uniform(.38, .85), rnd.uniform(-.01, .03)), .024, (rnd.uniform(-.4, .4), 1, rnd.uniform(-.4, .4)), 5, 8, .92)
    # couverture roulée derrière la selle
    y0 = H.dos(trunk, .325 * q.Z) + .068
    rouleau(bag, 'couverture', (-.235, y0 - .020, .335 * q.Z), (.235, y0 - .020, .335 * q.Z), .062, 12)
    for x in (-.13, .13):
        P = np.array([[x, y0 - .020 + math.cos(a) * .066, .335 * q.Z + math.sin(a) * .066] for a in np.linspace(0, math.tau, 14, endpoint=False)])
        R.cercle(bag, 'cuir_bride', P, np.array([[0, math.cos(a), math.sin(a)] for a in np.linspace(0, math.tau, 14, endpoint=False)]), (1, 0, 0), .020, .005)
    # chaudron et poêle, pendus au bord du panier
    c = np.array([H.flanc(trunk, q(0, 1.225, 0)[1], .47 * q.Z, -1)[0] - .112, 0, 0])
    chaudron(bag, 'metal_cuivre', (c[0] - .165, q(0, .985, 0)[1], .60 * q.Z), .070)
    L.tube(bag, 'corde', L.spline([(c[0] - .165, q(0, .985, 0)[1] + .165, .60 * q.Z), (c[0] - .135, q(0, 1.32, 0)[1], .60 * q.Z), (c[0] - .06, q(0, 1.40, 0)[1], .60 * q.Z)], 6), [.0058] * 6, 5, ref=K.CORD)
    poele(bag, 'metal_fer', (c[0] - .135, q(0, 1.015, 0)[1], .36 * q.Z), (-1, .10, 0), .088, (0, 1, .06), .165)
    # la houlette et sa lanterne
    foot = np.array([c[0] + .02, q(0, 1.10, 0)[1], .685 * q.Z])
    staff = L.spline([foot, foot + (-.015, .40, .010), foot + (-.035, .72, -.010), foot + (-.075, .86, -.060), foot + (-.115, .845, -.120), foot + (-.120, .775, -.135)], 16)
    L.tube(bag, 'bois_tourne', staff, np.interp(np.linspace(0, 1, 16), [0, .6, 1], [.0125, .0110, .0075]), 7)
    ring = staff[-1] + np.array([0, -.004, 0])
    flame = K.lantern(bag, 'metal_fer', 'lueur_lanterne', ring, .040, .090)
    b.lamp('corps', flame + np.array([-.10, -.04, -.12]), (1.0, .66, .30), 1.25, 3.0)
    b.bag('corps', bag, angle=40)
    # tête
    bag = L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_laiton')
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    P, out = R.tour([both], b.neck + np.array([0, .10 * q.Y, -.02]), (0, .72, -.69), (0, -.7, -.7), 40, .006)
    H.courroie(bag, 'cuir_sangle', both, P, .040, .007, .010, 40, True)
    bell = P[0] + out[0] * .016 + np.array([0, -.012, 0])
    H.anneau(bag, 'metal_laiton', bell, (1, 0, 0), .011, .0032, 8, 4)
    R.tourne(bag, 'metal_laiton', bell + (0, -.010, 0), (0, -1, 0), [(0, .003), (.006, .014), (.020, .022), (.044, .027), (.060, .036), (.064, .036), (.060, .030), (.030, .018), (.026, 0)], 12)
    K.ball(bag, 'metal_fer', bell + (0, -.074, 0), .0095, rows=4, sides=7)
    b.bag('tete', bag, angle=45)
    crins(b, q, dressed, hd, both, p, (.17, .25, .29, .22), .24, forelock=.20, puff=1.10)
    C.fanons(b, q, dressed, 'criniere', .125, .165)
    rustique(cut, b, q, hd)


def crins(b, q, dressed, hd, both, p, long, others=.0, forelock=.16, puff=1.0, tail=.86, rows=3, wide=.044, side=-1):
    """Crinière, toupet et queue d'un poney."""
    bag = L.Kitbag()
    C.criniere(b, bag, 'criniere', both, C.crete(b, q, hd, both, 26), long, wide, rows, both=others, side=side, guide=C.derriere(hd))
    C.toupet(b, hd, bag, 'criniere', dressed['tete'][0], forelock, 18, wide=.019)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', dressed['corps'][0], tail * b.leg / .80, puff=puff)
    b.bag('corps', bag, angle=60)


def rustique(cut, b, q, hd, long=1.0):
    """Poil d'hiver : barbe sous la ganache, poitrail et ventre touffus."""
    under = visages.lignes(hd.v) if hd.v else lambda f: np.full((len(f), 2), -.18)

    def jaw(P, n):
        """Le dessous des mâchoires, pas les joues : couchées dessus, ses mèches feraient des entailles."""
        H = hd.inv(P)
        low = under(np.clip(H[:, 2], -.05, .50))[:, 1]
        return L.step(.034, .018, H[:, 1] - low) * L.step(-.25, -.60, n[:, 1]) * L.step(.42, .32, H[:, 2]) * L.step(.03, .07, H[:, 2])
    cut('tete', .0125, jaw, long=1.30 * long, wide=.24, lift=.20, segs=2, sag=.35)
    cut('corps', .034, lambda P, n: L.step(-.15, -.55, n[:, 1]) * L.step(b.zb * .9, b.zb * .6, P[:, 2]), long=1.15 * long, wide=.24, lift=.16, segs=2, sag=.35)


# --- 35.2 : le poney de la mine ---------------------------------------------------------------------

SUIE = dict(base=(44, 36, 33), top=(32, 28, 27), under=(70, 56, 46), leg=(27, 24, 23), skull=(42, 35, 32), cheek=(58, 48, 41), muzzle=(118, 100, 82), ring=(104, 86, 68), mane=(24, 21, 20),
            blanc=(120, 112, 102), tips=.18, sheen=.14)
NOIRS = At.Palette.of((22, 19, 19), (34, 29, 28), (50, 43, 39), (74, 64, 56), root=.6)


def suie(t, c, H_, x, y, z):
    """Poussière de charbon : traînées ternes sur le dos, les jambes et le poitrail."""
    n = L.fbm(t.P, 7, 4, 21) + .4 * L.fbm(t.P, 30, 2, 22)
    dust = L.step(.10, .62, n + .5 * L.step(1.2, 1.45, y) + .45 * L.step(.34, .10, t.P[:, 1]))
    return L.mix(c, np.array((92, 88, 84), F) * (.8 + .4 * t.q)[:, None], dust * .42)


def capuche(b, hd, head, mat, recipe, front=.300, back=-.035, low=-.052, t=(.003, .018), tris=1500, holes=.037, ears=.054, pas=.0036, fold=None, p={}):
    """Coiffe qui épouse le crâne, trouée pour les yeux et les oreilles (cuir ou fer). Rend le volume
    et la distance à son bord."""
    box = hd.pts([(x, y, z) for x in (-.13, .13) for y in (low - .03, .16) for z in (back - .03, front + .05)])
    eye, gaze = np.array(hd.oeil, F), L.unit(np.array(hd.regard, float)).astype(F)
    foot, P, _ = C.oreille(1, p)

    def oeil(A):                                                                                   # distance à l'axe du regard
        d = np.stack([np.abs(A[:, 0]), A[:, 1], A[:, 2]], 1) - eye
        s = d @ gaze
        return np.linalg.norm((d - s[:, None] * gaze) / np.array([1, .92, 1.10], F), axis=1) + np.where(s < 0, F(1), F(0))

    def inside(X, Y, Z):
        A = hd.inv(np.stack([X, Y, Z], -1).reshape(-1, 3).astype(F))
        ax, y, z = np.abs(A[:, 0]), A[:, 1], A[:, 2]
        edge = np.interp(z, hd.oeil[2] + np.array([-.075, -.046, -.018]), [low, low + .008, hd.oeil[1] - .002]).astype(F)   # derrière l'œil, elle descend sur la joue ; devant, une visière
        d = np.maximum(np.maximum(z - (front + .25 * np.maximum(y, 0) - .5 * ax), back - z), edge - y)
        d = np.maximum(d, holes - oeil(A))
        d2, _ = L.seg_dist(np.stack([ax, y, z], 1).astype(F), np.array([foot, P[1], P[3]]))
        return (np.maximum(d, ears - d2) * hd.s).reshape(np.shape(X)).astype(F)

    def rim(X, Y, Z):                                                                              # bourrelet autour des yeux
        A = hd.inv(np.stack([X, Y, Z], -1).reshape(-1, 3).astype(F))
        out = .014 * np.exp(-((oeil(A) - holes - .008) / .0075) ** 2)
        return (out * hd.s).reshape(np.shape(X)).astype(F) + (fold(A).reshape(np.shape(X)).astype(F) if fold else 0)
    f = H.drap(head, box.min(0), box.max(0), pas, inside, *t, fold=rim, r=.003)
    ob = f.object(mat, mat, tris)
    b.put('tete', ob, lambda tx: recipe(tx, inside))
    return f, inside


def cuir_cousu(low, high, seed=7, thread=(128, 100, 66), band_=.012):
    """Cuir d'une coiffe : piqûre le long du bord."""
    plain = H.cuir(low, high, seed)

    def paint(t, inside):
        c, h = plain(t)
        d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
        line = np.exp(-(((d - band_) / .0018) ** 2))
        run = (t.P[:, 0] + t.P[:, 1] * 1.3 + t.P[:, 2]) * 520
        c = L.mix(c, np.asarray(thread, F), line * (np.sin(run) > -.2) * .85)
        c = L.mix(c, np.asarray(high, F) * 1.2, L.step(.005, .001, d) * .5)
        return c, h - .0010 * np.exp(-(((d - band_) / .004) ** 2))
    return paint


def caillou(bag, mat, at, r, seed=1):
    """Bloc de charbon à facettes."""
    g = np.random.default_rng(seed)
    n = L.unit(g.normal(0, 1, 3))
    u = L.unit(np.cross(n, g.normal(0, 1, 3)))
    w = np.cross(n, u)
    rows = []
    for h, k in ((-.9, .05), (-.55, .75), (.05, 1.0), (.62, .66), (.9, .05)):
        a = np.arange(6) / 6 * math.tau + h
        rows.append(np.asarray(at) + n * h * r * .8 + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * r * k * g.uniform(.78, 1.15, 6)[:, None])
    bag.grid(mat, np.array(rows), np.linspace(0, 1, 5), np.linspace(0, 1, 7), closed=True)


def seau(b, bag, c, r, high, seed=1, wood='bois_seau', load=()):
    """Demi-tonneau cerclé de fer, plein ; load : [(matière, nombre, taille)] ou fonction."""
    o = np.asarray(c, float)
    R.tourne(bag, wood, o - (0, high / 2, 0), (0, 1, 0), [(0, 0), (0, r * .84), (high * .5, r * 1.0), (high, r * .96), (high * 1.0, r * .88), (high * .80, r * .86), (high * .78, 0)], 16)
    for y, k in ((.16, .925), (.82, 1.005)):
        a = np.arange(16) / 16 * math.tau
        P = o + np.stack([np.cos(a) * r * k, np.full(16, (y - .5) * high), np.sin(a) * r * k], 1)
        R.cercle(bag, 'metal_fer', P, np.stack([np.cos(a), a * 0, np.sin(a)], 1), (0, 1, 0), .026, .005)
    return o + np.array([0, high / 2, 0])


def mine(b, q, dressed, hd, p, cut):
    """Coiffe de cuir à lampe, collier de fer et traits de chaîne, seaux de charbon et cristaux, pic et
    pelle en croix, canari en cage."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((38, 27, 21), (80, 55, 38)), ((46, 45, 46), (112, 108, 102)), .5)
    b.swatches['charbon'] = T.Swatch(M.flat_tile((14, 14, 17), (62, 64, 72), 7, 5.0), .05, .05, 1.0, unit=True)
    b.swatches['bois_seau'] = T.Swatch(douves(), .26, .60, 1.2, unit=True)
    b.swatches['lueur_flamme'] = T.Swatch(M.flat_tile((196, 120, 40), (240, 204, 120), 4), .03, .03, 1.0, unit=True, shade=1.0)
    b.swatches['lueur_cristal'] = R.glace((24, 28, 74), (54, 70, 132), (110, 128, 176))
    b.swatches['canari'] = T.Swatch(R.penne((150, 112, 22), (178, 146, 44), quill=(140, 104, 24), seed=4), .05, .04, 1.2, unit=True)
    b.swatches['bec'] = T.Swatch(M.flat_tile((120, 84, 56), (150, 112, 78), 3), .01, .01, 1.0, unit=True)
    b.swatches['oeil_noir'] = T.Swatch(M.flat_tile((10, 9, 9), (22, 20, 20), 3), .01, .01, 1.0, unit=True)
    leather = ((40, 28, 22), (82, 56, 39))
    capuche(b, hd, dressed['tete'][1], 'cuir_coiffe', cuir_cousu(*leather), p=p)

    def cloth(t, inside):
        c, d = H.bordure(t, inside, [(.0, .018, (58, 40, 30)), (.026, .032, (112, 92, 62))], (70, 66, 60))
        spots = L.step(.15, .55, L.fbm(t.P, 9, 4, 5))
        return H.laine(t, L.mix(c, (40, 38, 37), spots * .6))
    H.tapis(b, q, trunk, 'feutre', cloth, z=(-.32, .70), low=1.08, tris=1300, t1=.022, r=.06)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir(*leather), tris=1300, z=-.02)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir(*leather, 9), tris=420, low=1.05, z=-.05, half=.135, t=(.022, .036))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.065)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_fer', trunk, size=.90)
    H.croupiere(b, q, bag, 'cuir_bride', trunk, low=1.06)
    rnd = np.random.default_rng(3)
    for side in (-1, 1):                                                                           # seaux et traits de chaîne
        r, high, z = .098, .200, .46
        y = q(0, 1.215, 0)[1]
        x = H.flanc(trunk, y, z * q.Z, side)[0] + side * (r + .016)
        top = seau(b, bag, (x, y, z * q.Z), r, high)
        for k in range(15):
            a, d = rnd.uniform(0, math.tau), rnd.uniform(0, .72) ** .6 * r
            caillou(bag, 'charbon', top + (math.cos(a) * d, rnd.uniform(-.020, .022) + .020 * (1 - d / r), math.sin(a) * d), rnd.uniform(.020, .034), k + 40 * (side + 2))
        for k in range(4):
            a = rnd.uniform(0, math.tau)
            R.cristal(bag, 'lueur_cristal', top + (math.cos(a) * r * .4, -.004, math.sin(a) * r * .4), (math.cos(a) * .7, 1, math.sin(a) * .7), rnd.uniform(.010, .015), rnd.uniform(.055, .085), k + 7)
        H.laniere(bag, 'cuir_bride', [(x - side * r * 1.5, q(0, 1.44, 0)[1], z * q.Z), (x - side * r * .3, y + high * .64, z * q.Z), (x + side * r * .80, y + high * .52, z * q.Z), (x + side * (r + .006), y + high * .15, z * q.Z), (x + side * (r + .004), y - high * .40, z * q.Z)], (side, .4, 0), .030, .007, 11)
        P = np.array([q(.262 * side, 1.16, -.52), q(.285 * side, 1.12, -.30), q(.300 * side, 1.07, -.02), q(.300 * side, 1.04, .30), q(.285 * side, 1.05, .56), q(.225 * side, 1.07, .78)])
        P = trunk.settle(P, .026)
        K.chain(bag, 'metal_fer', P, .044, .0062, trunk.normal(P, .03), 8, 4)
    H.courroie(bag, 'cuir_bride', trunk, [q(-.24, 1.38, .46), q(0, 1.50, .46), q(.24, 1.38, .46)], .030, .007, .026, 14)
    # collier de trait en fer et cuir
    axis, mid = (0, .52, -.85), q(0, 1.225, -.60)
    P, out = R.tour([both], mid, axis, (0, 1, .5), 44, .008)
    R.echarpe(bag, 'cuir_rembourre', P, out, axis, .100, .040, 1.0, 3, 7)
    R.cercle(bag, 'metal_fer', P + out * .036, out, axis, .030, .010, seed=4, nicks=.001)
    b.swatches['cuir_rembourre'] = T.Swatch(lambda t: M.leather(t, leather[0], leather[1], width=.13, stitch=.016, seed=4, thread=(110, 86, 56)), .44, .20, 1.2, wrap=True, lie='across', v0=-.10, over=.09)
    for k in (11, 33):
        K.dome(bag, 'metal_fer', P[k] + out[k] * .046, out[k], .018, .6, 9)
    # pic et pelle croisés derrière la selle
    y0 = H.dos(trunk, .345 * q.Z) + .050
    for s_, head_ in ((1, 'pic'), (-1, 'pelle')):
        a, e = np.array([-.30 * s_, y0 - .055, .350 * q.Z + .012 * s_]), np.array([.33 * s_, y0 + .165, .350 * q.Z + .012 * s_])
        d = L.unit(e - a)
        L.tube(bag, 'bois_tourne', [a, a * .5 + e * .5, e], [.0125, .0110, .0125], 7, n=9)
        n = np.array([0, 0, 1.0])
        w = L.unit(np.cross(d, n))
        if head_ == 'pic':
            arc = [e - d * .020 + w * t_ * .165 - d * .055 * t_ * t_ for t_ in np.linspace(-1, 1, 9)]
            L.tube(bag, 'metal_fer', arc, [.003, .009, .012, .015, .019, .015, .012, .010, .005], 5, flat=.72, up=n)
            L.tube(bag, 'metal_fer', [e - d * .045, e + d * .012], [.020, .020], 7)
        else:
            rows = []
            for t_, wide in ((0, .020), (.018, .060), (.070, .068), (.140, .064), (.190, .038), (.212, .004)):
                c_ = e + d * (t_ - .010)
                rows.append([c_ - w * wide + n * .010 * wide / .07, c_ - w * wide * .5 - n * .004, c_ - n * .008, c_ + w * wide * .5 - n * .004, c_ + w * wide + n * .010 * wide / .07, c_ + n * .001])
            bag.grid('metal_fer', np.array(rows), np.linspace(0, .11, 6), np.linspace(0, .05, 7), closed=True)
            L.tube(bag, 'metal_fer', [e - d * .055, e + d * .015], [.0165, .020], 7)
    H.courroie(bag, 'cuir_bride', trunk, [q(-.20, 1.46, .345), q(0, 1.52, .345), q(.20, 1.46, .345)], .034, .008, .034, 12)
    cage(bag, np.array([H.flanc(trunk, q(0, 1.215, 0)[1], .46 * q.Z, -1)[0] - .165, q(0, 1.10, 0)[1], .735 * q.Z]), q)
    b.bag('corps', bag, angle=40)
    bag = L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_fer', brow=False)
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    lampe(b, hd, bag, head)
    b.bag('tete', bag, angle=45)
    bag = L.Kitbag()
    line = C.crete(b, q, hd, both, 24, .10, .92)
    C.brosse(b, bag, 'criniere', line, (.055, .085, .090, .060), .030)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .62 * b.leg / .80, tie=.20)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .10, .150, 16)
    rustique(cut, b, q, hd)


def douves():
    """Tuile d'un seau : douves de bois (u autour, v en hauteur)."""
    def paint(u, v):
        n = 13
        k = np.floor(u * n)
        x = (u * n) % 1
        tone = L.gnoise(np.stack([k * 5.7, k * 0, k * 0], 1).astype(F), 3)
        fib = L.fbm(np.stack([u * 160, v * 5 + k, u * 0], 1).astype(F), 1.0, 3, 5)
        c = L.mix((58, 41, 28), (110, 80, 52), np.clip(.5 + .3 * tone + .45 * fib, 0, 1))
        return c * (1 - .6 * L.step(.07, .0, np.minimum(x, 1 - x)))[:, None]
    return paint


def lampe(b, hd, bag, head):
    """Lampe de mineur au front : réflecteur de laiton, flamme derrière sa grille, chapeau de fumée."""
    d = hd.way(0, .46, .89)
    up = hd.way(0, .89, -.46)
    at = head.settle(hd.at(0, .100, .125))[0] + d * .012
    K.dome(bag, 'cuir_bride', at - d * .008, hd.way(0, .9, .44), .034, .25, 10)
    R.tourne(bag, 'metal_laiton', at, d, [(-.004, .016), (.006, .022), (.012, .036), (.030, .049), (.034, .050), (.031, .044), (.016, .028), (.012, 0)], 14)
    K.ball(bag, 'lueur_flamme', at + d * .024, .0205, d, 6, 10, .80)
    ring = lambda r, h: at + d * h + (np.cos(np.arange(10) / 10 * math.tau)[:, None] * up + np.sin(np.arange(10) / 10 * math.tau)[:, None] * np.cross(up, d)) * r
    for k in (0, 1):
        w = up if k else np.cross(up, d)
        L.tube(bag, 'metal_laiton', L.spline([at + d * .034 - w * .046, at + d * .046, at + d * .034 + w * .046], 7), [.0024] * 7, 4)
    K.closed_tube(bag, 'metal_laiton', ring(.049, .034), .0036, 5, up=d)
    R.tourne(bag, 'metal_laiton', at + d * .012 + up * .040, up, [(0, .008), (.012, .009), (.014, .015), (.024, .009), (.028, .003)], 8)
    b.lamp('tete', at + d * .20, (1.0, .74, .42), 1.7, 4.2)


def cage(bag, c, q, r=.060, high=.115):
    """Le canari dans sa cage."""
    c = np.asarray(c, float)
    base = c - (0, high * .5, 0)
    R.tourne(bag, 'bois_tourne', base - (0, .012, 0), (0, 1, 0), [(0, 0), (0, r * 1.05), (.012, r * 1.08), (.018, r * .98), (.018, 0)], 12)
    for k in range(10):
        a = math.tau * k / 10
        d = np.array([math.cos(a), 0, math.sin(a)])
        L.tube(bag, 'metal_laiton', [base + d * r * .95, base + d * r * .98 + (0, high * .62, 0), base + d * r * .70 + (0, high * .92, 0), base + (0, high * 1.10, 0)], [.0019] * 7, 3, n=7, caps=False)
    a = np.arange(14) / 14 * math.tau
    for y, k in ((.34, .97), (.64, .98)):
        K.closed_tube(bag, 'metal_laiton', base + np.stack([np.cos(a) * r * k, np.full(14, y * high), np.sin(a) * r * k], 1), .0021, 3, up=(0, 1, 0))
    top = base + (0, high * 1.10, 0)
    H.anneau(bag, 'metal_laiton', top + (0, .012, 0), (0, 0, 1), .012, .0030, 9, 4)
    L.tube(bag, 'corde', L.spline([top + (0, .022, 0), top + (.030, .10, -.03), top + (.115, .165, -.08)], 6), [.0050] * 6, 5, ref=K.CORD)
    L.tube(bag, 'bois_tourne', [base + (-r * .9, high * .34, 0), base + (r * .9, high * .34, 0)], [.0035, .0035], 5)
    o = base + (0, high * .34 + .030, 0)                                                         # l'oiseau, tourné vers le dehors
    fwd = L.unit([-.75, 0, -.66])
    K.ball(bag, 'canari', o, .024, L.unit(fwd * .55 + (0, .84, 0)), 6, 9, 1.35)
    h = o + fwd * .016 + (0, .031, 0)
    K.ball(bag, 'canari', h, .0155, fwd, 5, 8)
    L.tube(bag, 'bec', [h + fwd * .013, h + fwd * .024 - (0, .002, 0)], [.0045, .0008], 5)
    side = np.cross(fwd, [0, 1, 0])
    for s_ in (1, -1):
        K.ball(bag, 'oeil_noir', h + side * .0125 * s_ + fwd * .006 + (0, .003, 0), .0030, side * s_, 3, 6)
        R.grande_plume(bag, 'canari', o + side * .020 * s_ + (0, .014, 0), L.unit(-fwd * .8 - (0, .6, 0)), side * s_, .048, .024, .1, 0, .15, 4, .8, .02)
    R.grande_plume(bag, 'canari', o - fwd * .012 - (0, .018, 0), L.unit(-fwd * .6 - (0, .8, 0)), -fwd, .046, .016, .1, 0, .12, 4, .9, .02)


# --- 35.3 : le poney de la Saint-Jean ------------------------------------------------------------------

PIE = dict(base=(124, 118, 107), top=(119, 113, 102), under=(126, 121, 110), leg=(126, 121, 110), skull=(73, 50, 37), cheek=(83, 59, 44), muzzle=(124, 98, 88), ring=(58, 40, 30), mane=(132, 124, 108),
           blanc=(130, 125, 115), liste=1.5, tips=.12, sheen=.08)
BLANCS = At.Palette.of((112, 104, 90), (136, 128, 112), (150, 142, 126), (162, 154, 138), root=.62)
TACHES = [((.20, 1.20, -.52), (.26, .30, .26)), ((.10, 1.40, .10), (.30, .22, .22)), ((.22, 1.18, .62), (.24, .34, .26)), ((.20, .88, .30), (.12, .12, .16))]


def pie(q):
    def marks(t, c, H_, x, y, z):
        """Grandes taches alezanes aux bords francs, plus une tête presque entière."""
        P = wander(t.P, 6, .055, 31)
        P = wander(P, 24, .012, 32)
        side = np.where(P[:, 0] > 0, 1.0, -1.0)
        m = np.zeros(len(P), F)
        for k, (at, r) in enumerate(TACHES):
            for s_ in (1, -1):
                shift = np.array([0, .10 * math.sin(k * 2.1 + s_), .16 * math.sin(k * 3.3 + 2 * s_)])
                m = np.maximum(m, near(P, q(*(np.array(at) * [s_, 1, 1] + shift)), q.r(*r), .12))
        neck = L.step(.50, .44, L.fbm(P, 3.2, 2, 5) + .5 + .4 * L.step(1.75, 1.50, y)) * L.step(-.62, -.80, z)
        m = np.maximum(m, neck)
        red = L.mix((74, 51, 37), (89, 63, 46), .5 + .5 * L.fbm(t.P, 6, 3, 6))
        return L.mix(c, red, m)
    return marks


ROSES = ('petale_blanc', 'petale_rouge', 'petale_bleu', 'petale_rose')


def fleur(bag, at, up, size, rnd, petal, heart='coeur', petals=7, cup=.25):
    """Fleur des champs, vue de dessus : pétales en coupe et un cœur bombé (feuillets simples : ranger
    le sac avec fix=False)."""
    n = L.unit(up)
    u = L.unit(np.cross(n, [.3, .2, .9]))
    w = np.cross(n, u)
    turn_ = rnd.uniform(0, 6)
    at = np.asarray(at, float)
    for j in range(petals):
        a = turn_ + j * math.tau / petals
        d = u * math.cos(a) + w * math.sin(a)
        e = np.cross(d, n) * size * (1.55 / petals)
        p0, p1, p2 = at + d * size * .06, at + d * size * .34 + n * size * (cup * .30 + .05 + .02 * (j % 2)), at + d * size * .54 + n * size * (cup * .5 + .02 * (j % 2))
        bag.grid(petal, np.array([[p0 - e * .35, p0 + e * .35], [p1 - e, p1 + e], [p2 - e * .55, p2 + e * .55]]), np.array([0, .6, 1.0]), np.array([0, 1.0]))
    a = -np.arange(6) / 6 * math.tau
    ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    bag.grid(heart, np.array([at + n * size * h + ring * size * r for h, r in ((.20, .01), (.16, .10), (.04, .16))]), np.array([0, .5, 1.0]), np.linspace(0, 1, 7), closed=True)


def guirlande(bag, flat, field, P, N, rnd, size=.040, gap=.026, leaves=2, kinds=ROSES, out=.012, jitter=.4):
    """Fleurs et feuilles serrées le long d'une ligne P (normales N)."""
    s = L.arc_length(P)
    for k, d in enumerate(np.arange(gap * .5, s[-1], gap)):
        p, n = (np.array([np.interp(d, s, A[:, j]) for j in range(3)]) for A in (P, N))
        n = L.unit(n + np.array([rnd.uniform(-jitter, jitter) for _ in range(3)]))
        t = L.unit(np.gradient(P, axis=0)[min(int(np.searchsorted(s, d)), len(P) - 1)])
        for j in range(leaves):
            w = L.unit(np.cross(n, t) * rnd.choice((-1, 1)) + t * rnd.uniform(-.8, .8) + n * .15)
            K.leaf(bag, 'feuille', p + n * out * .3, w, n, size * rnd.uniform(.9, 1.25), size * .42, .2, rnd, .2)
        kind = kinds[(k * 7 + k // 3) % len(kinds)]
        fleur(flat, p + n * out, n, size * rnd.uniform(.85, 1.2), rnd, kind, 'coeur' if kind != 'petale_bleu' else 'coeur_bleu', 7 if kind == 'petale_blanc' else 6 if kind == 'petale_bleu' else 5, .22 if kind == 'petale_blanc' else .5)


def ruban(bag, mat, at, way, up, long, wide=.022, seed=1, wave=.12):
    """Ruban qui flotte."""
    rnd = np.random.default_rng(seed)
    d = L.unit(way)
    n = np.asarray(up, float)
    n = L.unit(n - d * (n @ d))
    t = np.linspace(0, 1, 8)
    P = np.asarray(at, float) + d * (long * t)[:, None] + n * (np.sin(t * 7 + rnd.uniform(0, 6)) * wave * long * t)[:, None] + np.array([0, -.25 * long, 0]) * (t ** 2)[:, None]
    H.laniere(bag, mat, P, n, wide, .003)


def noeud(bag, mat, at, normal, up, size, long=.10, seed=1):
    """Nœud de ruban : deux boucles et deux pans."""
    n = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    u = np.cross(v, n)
    at = np.asarray(at, float)
    t = np.linspace(0, 1, 7)
    half = np.interp(t, [0, .25, .65, .90, 1], [.10, .30, .42, .34, .16]) * size
    for s_ in (1, -1):                                                                              # chaque boucle, bombée, montre sa face
        mid = at + (u * s_ * t[:, None] * 1.10 + v * (.14 * np.sin(math.pi * t))[:, None]) * size + n * .003
        rows = [mid + v * (half * w)[:, None] + n * (np.sin(math.pi * t ** .8) * size * h)[:, None] for w, h in ((-1, .20), (0, .34), (1, .20), (1, .10), (0, .02), (-1, .10))]
        bag.grid(mat, np.stack(rows, 1), t * size * 1.2, np.array([-1, 0, 1, 1, 0, -1, -1]) * .0135, closed=True)
        ruban(bag, mat, at + n * .004, L.unit(u * s_ * .45 - v), n, long, size * .40, seed + s_, .08)
    K.ball(bag, mat, at + n * size * .10, size * .17, n, 4, 7)


def lampion(bag, top, r=.030, mat='lueur_papier', seed=1):
    """Lanterne de papier : boule à côtes, pendue par un fil."""
    top = np.asarray(top, float)
    c = top - (0, .024 + r, 0)
    L.tube(bag, 'corde', [top, top - (0, .024, 0)], [.0032, .0032], 4, ref=K.CORD)
    K.ball(bag, mat, c, r, (0, 1, 0), 7, 12, 1.12)
    for s_ in (1, -1):
        R.tourne(bag, 'bois_tourne', c + (0, s_ * r * 1.02, 0), (0, s_, 0), [(0, r * .42), (.004, r * .42), (.005, 0)], 8)
    return c


def saint_jean(b, q, dressed, hd, p, cut):
    """Couronne et guirlandes de fleurs, tresses à rubans bleus et blancs, grelots, lin brodé, lampions."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((70, 40, 28), (128, 78, 50)), thread=(150, 132, 104))
    rnd = random.Random(8)
    leaf_ = lambda *c, seed=3: T.Swatch(M.leaf_tile(*c, seed), .03, .03, 1.0, unit=True)
    b.swatches['petale_blanc'] = leaf_((142, 138, 126), (166, 162, 150), (150, 146, 134))
    b.swatches['petale_rouge'] = leaf_((116, 26, 20), (172, 48, 34), (130, 32, 26))
    b.swatches['petale_bleu'] = leaf_((38, 60, 120), (74, 104, 168), (54, 80, 144))
    b.swatches['petale_rose'] = leaf_((142, 78, 92), (176, 126, 134), (156, 96, 108))
    b.swatches['feuille'] = leaf_((38, 60, 26), (86, 114, 48), (110, 132, 72), seed=5)
    b.swatches['coeur'] = T.Swatch(M.speckle_tile((172, 128, 34), (136, 92, 22), 4), .01, .01, 1.0, unit=True)
    b.swatches['coeur_bleu'] = T.Swatch(M.speckle_tile((40, 34, 70), (96, 84, 130), 4), .01, .01, 1.0, unit=True)
    b.swatches['ruban_bleu'] = T.Swatch(M.flat_tile((34, 68, 116), (62, 102, 156), 5, 3.0), .20, .024, 1.0, v0=0) if 0 else T.Swatch(soie((44, 80, 132), (150, 148, 140)), .22, .030, 1.2, wrap=True, lie='across', v0=-.015, over=.08)
    b.swatches['ruban_blanc'] = T.Swatch(soie((148, 144, 134), (62, 98, 150)), .22, .030, 1.2, wrap=True, lie='across', v0=-.015, over=.08)
    b.swatches['natte'] = T.Swatch(C.natte_tile(((84, 76, 64), (120, 112, 96), (148, 140, 124), (164, 156, 140)), 7), .20, .06, 1.3, unit=True)

    def papier(u, v):
        rib = np.abs(np.sin(v * math.pi * 7))
        c = L.mix((118, 46, 16), (150, 90, 44), np.sin(v * math.pi) ** 1.5)
        return c * (.70 + .30 * rib)[:, None]
    b.swatches['lueur_papier'] = T.Swatch(papier, .06, .10, 1.2, unit=True, shade=1.0)

    def lin(t, inside):
        """Lin brodé : galon de losanges, fleurs au point plat."""
        blue, red, cream = (46, 70, 108), (118, 40, 34), (122, 115, 100)
        motif = lambda u, v: H.losange(u, v, 1.0, .62) * (1 - H.losange(u, v, 1.0, .28))
        c, d = H.bordure(t, inside, [(.0, .014, blue), (.022, .027, red), (.066, .071, red), (.078, .084, blue)], cream, (.027, .066, motif, blue, .036))
        a, y = t.P[:, 2] / .115, (t.P[:, 1] + .02) / .115
        i, j = np.floor(a), np.floor(y)
        X, Y = (a % 1 - .5) * 2, (y % 1 - .5) * 2
        r, an = np.hypot(X, Y), np.arctan2(Y, X)
        star = L.step(.02, -.02, r - (.36 + .20 * np.cos(an * 6))) * (d > .10)
        c = L.mix(c, np.where(((i + j) % 2 == 0)[:, None], np.array(blue, F), np.array(red, F)), star)
        c = L.mix(c, (166, 128, 48), L.step(.16, .12, r) * (d > .10))
        return H.laine(t, c, .0034, .12)
    H.tapis(b, q, trunk, 'lin_brode', lin, z=(-.34, .50), low=1.02, tris=1100, t1=.018, r=.05)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir((60, 37, 28), (102, 67, 47)), tris=1300)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir((60, 37, 28), (102, 67, 47), 9), tris=420, low=1.05, z=-.05, half=.130, t=(.018, .031))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_laiton', trunk, size=.90)
    info = H.poitrail(b, q, bag, 'cuir_sangle', trunk, wide=.044)
    for pt, n, *_ in K.along(info, .052):                                                          # grelots
        c = pt + n * .015 - (0, .008, 0)
        K.ball(bag, 'metal_laiton', c, .0165, (0, 1, 0), 6, 9)
        K.dome(bag, 'metal_laiton', c + (0, .014, 0), (0, 1, 0), .006, 1.0, 6)
    H.croupiere(b, q, bag, 'cuir_bride', trunk)
    # guirlande de croupe et ses lampions
    lamps, flat = [], L.Kitbag()
    for side in (-1, 1):
        P = trunk.settle(L.spline([q(.02 * side, 1.50, .72), q(.16 * side, 1.38, .66), q(.27 * side, 1.20, .60), q(.29 * side, 1.12, .46), q(.29 * side, 1.20, .33)], 30), .012)
        guirlande(bag, flat, trunk, P, trunk.normal(P, .03).astype(float), rnd, .040, .034, 2)
        for k in (9, 17, 24):
            lamps.append(lampion(bag, P[k] + np.array([side * .034, -.010, 0]), .029))
    b.lamp('corps', lamps[1] + (-.12, 0, 0), (1.0, .62, .28), 1.1, 2.6)
    noeud(bag, 'ruban_bleu', q(0, 1.415, .905) + (0, .02, .055), (0, .75, .65), (0, .65, -.75), .070, .16, 3)
    b.bag('corps', bag, angle=45)
    b.bag('corps', flat, angle=40, fix=False)
    # tête : couronne entre les oreilles, collier de fleurs
    bag, flat = L.Kitbag(), L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_laiton', brow=False)
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    P = head.settle(hd.pts([(.094, .010, .030), (.084, .060, .062), (.050, .098, .078), (0, .110, .082), (-.050, .098, .078), (-.084, .060, .062), (-.094, .010, .030)]), .012)
    P = L.spline(P, 24)
    guirlande(bag, flat, head, P, head.normal(P, .02).astype(float), rnd, .036, .025, 2)
    P, out = R.tour([both], b.neck + np.array([0, .19 * q.Y, -.075]), (0, .74, -.67), (0, .67, .74), 44, .012)
    guirlande(bag, flat, both, np.vstack([P, P[:1]]), np.vstack([out, out[:1]]), rnd, .044, .036, 2)
    for k, side in ((14, 1), (30, -1)):
        lampion(bag, P[k] + out[k] * .020 - (0, .012, 0), .026)
    b.lamp('tete', P[30] + out[30] * .16, (1.0, .62, .28), .9, 2.2)
    b.bag('tete', flat, angle=40, fix=False)
    # tresses et rubans
    line = C.crete(b, q, hd, both, 12, .05, .80)
    for k, a in enumerate(line[1:-1]):
        s_ = -1
        ln = .155 * (1 + .18 * math.sin(k * 1.3))
        n = L.unit([s_ * .9, .35, 0])
        pts = [a - n * .012, a + n * .018 + (0, .004, 0)]
        for t_ in (.35, .7, 1.0):
            c = a + np.array([s_ * .03, -ln * t_, 0])
            h = both.settle(c, .020)[0]
            pts.append(h)
        tip = C.natte(bag, 'natte', pts, .0165, 7, ('ruban_bleu' if k % 2 else 'ruban_blanc', 1.0), .040, .020, k, tip_mat='criniere')
        ruban(bag, 'ruban_blanc' if k % 2 else 'ruban_bleu', tip, (s_ * .25, -1, .2), (s_, 0, 0), .095, .017, k + 5)
    C.toupet(b, hd, bag, 'criniere', head, .13, 12)
    b.bag('tete', bag, angle=55)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .86 * b.leg / .80, puff=1.1)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .115, .160)
    rustique(cut, b, q, hd, .8)


def soie(ground, line, seed=2):
    """Ruban de soie à liseré ; V au milieu."""
    ground, line = np.asarray(ground, F), np.asarray(line, F)

    def paint(t):
        v = np.abs(t.V)
        c = np.broadcast_to(ground, (len(t), 3)) * (1 + .22 * L.fbm(np.stack([t.S * 30, t.V * 90, t.S * 0], 1).astype(F), 1.0, 2, seed))[:, None]
        return L.mix(c, line, L.step(.0062, .0070, v) * L.step(.0092, .0084, v)), 0 * t.S
    return paint


MODELS = {
    '35.1': dict(visage='selle', colors=ALEZAN, mane=LAVES, after=colporteur, bulk=1.08, neck=1.14, arch=1.10, leg=1.08, hoof=1.06, head=1.03, hair=1.6, fur=C.SHAGGY, puff=.05, muscle=1.05, double=1.4, eye=((86, 52, 28), (38, 22, 14)), tris=dict(corps=4600, tete=5600)),
    '35.2': dict(visage='selle', colors=SUIE, mane=NOIRS, after=mine, bulk=1.10, neck=1.18, arch=1.14, leg=1.10, hoof=1.08, head=1.03, hair=1.4, fur=C.SHAGGY, puff=.05, muscle=1.08, marks=suie, tris=dict(corps=4400, tete=5400)),
    '35.3': dict(colors=PIE, mane=BLANCS, after=saint_jean, bulk=1.06, neck=1.12, arch=1.14, leg=1.06, hoof=1.05, head=1.02, ear=.90, hair=1.3, fur=C.SHAGGY, puff=.04, eye=((92, 118, 140), (44, 60, 80)), nose_pink=(150, 108, 100), tris=dict(corps=4400, tete=5400), blue=True),
}

if __name__ == '__main__':
    number = sys.argv[3]
    model = MODELS[number]
    if number == '35.3':
        q_ = C.Cotes(At.Bete('pony', sys.argv[2]))
        model = {**model, 'marks': pie(q_)}
    C.cheval('pony', sys.argv[2], model).finish()
