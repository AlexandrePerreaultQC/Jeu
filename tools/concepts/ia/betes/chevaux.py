"""Cheval (PNJ 36), trois propositions : 36.1 le trait des labours, 36.2 le cheval du raid, 36.3 le
cheval des naufrages ; puis trois têtes d'après la photo d'un vrai cheval, 36.4 à 36.6. Le corps et les crins viennent de monture.py, le harnais de harnais.py.
Usage : python chevaux.py <dépôt> <dossier> <36.1 à 36.6> [brouillon]"""
import math
import random
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import harnais as H
import monture as C
import opus_atours as K
import opus_matieres as M
import parures as R
import poney as Y
import visages


# --- Objets partagés ------------------------------------------------------------------------------

def peint(color, low=(66, 47, 31), high=(120, 88, 58), seed=3, axis=1, worn=.0):
    """Bois peint qui s'écaille."""
    color = np.asarray(color, F)

    def paint(t):
        c, h = M.timber(t, low, high, seed, axis=axis)
        flake = L.fbm(t.P, 24, 4, seed + 2) + .25 * L.fbm(t.P, 90, 2, seed + 3) - worn
        on = L.step(-.34, -.24, flake)
        tone = .84 + .22 * L.fbm(t.P, 11, 3, seed + 5)
        return L.mix(c, color * tone[:, None], on), h * (1 - .6 * on) + .0004 * on
    return paint


def clochette(bag, mat, at, size=1.0, sides=12):
    """Petite cloche de laiton pendue en at."""
    at = np.asarray(at, float)
    H.anneau(bag, mat, at, (1, 0, 0), .010 * size, .0030 * size, 8, 4)
    prof = [(0, .003), (.006, .014), (.020, .022), (.044, .027), (.060, .036), (.064, .036), (.060, .030), (.030, .018), (.026, 0)]
    R.tourne(bag, mat, at + (0, -.009 * size, 0), (0, -1, 0), [(h * size, r * size) for h, r in prof], sides)
    K.ball(bag, 'metal_fer', at + (0, -.072 * size, 0), .0095 * size, rows=4, sides=7)


def medaille(bag, mat, at, normal, r, sides=16):
    """Médaille de laiton bombée, à rebord, avec un bouton au milieu."""
    R.tourne(bag, mat, at, normal, [(-.003, r * .98), (.003, r), (.0055, r * .92), (.0030, r * .80), (.0035, r * .52), (.0085, r * .36), (.0100, r * .16), (.0100, 0)], sides)


def feuille(bag, mat, rows, S, V, thick=.004, up=None):
    """Plaque mince à deux faces : rows (n, m, 3) ; l'épaisseur va vers la normale."""
    P = np.asarray(rows, float)
    n = L.unit(np.cross(P[1, 0] - P[0, 0], P[0, -1] - P[0, 0])) if up is None else L.unit(up)
    G = np.concatenate([P + n * thick / 2, (P - n * thick / 2)[:, ::-1]], 1)
    bag.grid(mat, G, S, np.concatenate([V, np.asarray(V)[::-1], V[:1]]), closed=True, caps=True)


def gerbe(b, bag, at, axis, up, long=.62, r=.070, seed=2, mat='paille', ear='epi', tie='corde'):
    """Gerbe de blé couchée : tiges serrées par un lien, épis d'un côté, chaume coupé de l'autre."""
    rnd = np.random.default_rng(seed)
    at, d = np.asarray(at, float), L.unit(axis)
    v = np.asarray(up, float)
    v = L.unit(v - d * (v @ d))
    u = np.cross(d, v)
    t = np.array([-.50, -.34, -.16, -.04, .04, .16, .34, .46])
    rr = r * np.array([1.05, .98, .84, .66, .66, .86, 1.16, 1.26])
    droop = lambda x: at + d * long * x - np.array([0, 1.0, 0]) * .16 * long * np.clip(np.abs(x) - .1, 0, 1) ** 1.6 * 2.2
    L.tube(bag, mat, [droop(x) for x in t], rr, 14, up=v)
    L.tube(bag, tie, [droop(-.045), droop(-.02), droop(.02), droop(.045)], np.array([.66, .75, .75, .66]) * r, 12, up=v, ref=K.CORD)
    for k in range(46):                                                                         # épis
        a, q = rnd.uniform(0, math.tau), rnd.uniform(.05, 1) ** .5
        out = u * math.cos(a) + v * math.sin(a)
        p = droop(.42) + out * r * 1.16 * q + d * rnd.uniform(-.03, .05)
        way = L.unit(d + out * .55 * q + np.array([0, -.25, 0]) * rnd.uniform(.2, 1.2))
        ln = rnd.uniform(.075, .105)
        line = p + way * ln * np.linspace(-.35, 1, 5)[:, None] - np.array([0, .30 * ln, 0]) * (np.linspace(0, 1, 5)[:, None] ** 2)
        C.meche(bag, ear, line, np.array([.004, .017, .020, .015, .002]), out, .34, rnd, True, span=.98, kind=int(rnd.integers(2)))
    for k in range(16):                                                                         # chaume et brins échappés
        a = rnd.uniform(0, math.tau)
        out = u * math.cos(a) + v * math.sin(a)
        p = droop(-.44) + out * r * rnd.uniform(.4, 1.0)
        L.tube(bag, mat, [p, p - d * rnd.uniform(.05, .11) + out * rnd.uniform(-.01, .03)], [.0035, .0028], 4)


def faucille(bag, at, way, normal, r=.105, mat='metal_fer', wood='bois_tourne'):
    """Faucille : manche tourné et lame en croissant."""
    d, n = L.unit(way), np.asarray(normal, float)
    n = L.unit(n - d * (n @ d))
    w = np.cross(n, d)
    at = np.asarray(at, float)
    L.tube(bag, wood, [at, at + d * .030, at + d * .070, at + d * .110, at + d * .125], [.011, .0150, .0130, .0145, .010], 8)
    c = at + d * (.125 + r * .30) + w * r * .95
    a = np.linspace(-1.9, 2.05, 15)
    rows, wide = [], np.interp(np.linspace(0, 1, 15), [0, .12, .5, 1], [.010, .020, .026, .002])
    for x, h in zip(a, wide):
        out = d * math.sin(x) - w * math.cos(x)
        rows.append([c + out * r + n * .0016, c + out * (r - h) , c + out * r - n * .0016, c + out * (r + .003)])
    bag.grid(mat, np.array(rows), np.linspace(0, .40, 15), np.array([0, .03, .06, .064, .070]), closed=True, caps=True)


def effile(palette, seed=5):
    """Mèches courtes de laine (franges, glands)."""
    return At.Meches(palette, long=.07, wide=.030, res=1.3, seed=seed, strands=6)


def franges(bag, mat, field, line, long=.05, wide=.020, seed=1, lift=.012, kinds=(0, 1)):
    """Frange de laine sous un bord de tissu ; line : points du bord."""
    N = field.normal(line, .02).astype(float)
    C.pendre(bag, mat, field, line + N * lift, long, wide, L.unit(N * .4 + np.array([0, -.8, 0])), lift * .6, 2, .10, .4, seed, False, .30, .9, kinds)


# --- 36.1 : le trait des labours -------------------------------------------------------------------

ROUAN = dict(base=(74, 73, 79), top=(64, 62, 68), under=(88, 86, 89), leg=(27, 25, 28), skull=(34, 31, 35), cheek=(42, 39, 43), muzzle=(30, 27, 29), ring=(20, 18, 20), mane=(26, 23, 26),
             blanc=(126, 122, 113), liste=2.0, balzanes={'avant': .235, 'arriere': .30}, sheen=.24, tips=.10)
GRISES = At.Palette.of((25, 23, 25), (37, 34, 37), (54, 50, 54), (80, 75, 76), root=.62)
FANONS = At.Palette.of((98, 92, 82), (122, 116, 104), (136, 130, 118), (146, 140, 128), root=.60)


def rouan(t, c, H_, x, y, z):
    """Rouan bleu : poils blancs mêlés au noir partout, sauf la tête et le bas des jambes."""
    head = L.step(-.05, .02, H_[:, 2]) * L.step(-.24, -.18, H_[:, 1]) * L.step(-.55, -.75, z)
    on = (1 - head) * L.step(.60, .86, y)
    hair = L.gnoise((t.P * np.array([190, 70, 70], F)).astype(F), 5) + .5 * L.gnoise((t.P * np.array([90, 34, 34], F)).astype(F), 6)
    big = L.fbm(t.P, 6, 3, 14)
    c = L.mix(c, np.array((122, 119, 120), F), L.step(.05, .55, hair + .5 * big) * .44 * on)
    return L.mix(c, np.array((40, 37, 42), F), L.step(.10, .55, -hair + .6 * L.fbm(t.P, 11, 3, 24)) * .34 * on)


def labours(b, q, dressed, hd, p, cut):
    """Collier d'épaule à attelles peintes et arc de cloches, traits, avaloire, médailles, couverture à
    carreaux, gerbe de blé et faucille, deux lanternes pour labourer avant l'aube."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    leather = ((44, 28, 20), (92, 59, 39))
    H.matieres(b, leather)
    H.cuir_bande(b, 'cuir_trait', leather[0], leather[1], .046, stitch=.013)
    b.swatches['attelle'] = T.Swatch(peint((104, 38, 27), axis=1), .40, .11, 1.25, wrap=True, lie='across')
    b.swatches['cuir_collier'] = T.Swatch(lambda t: M.leather(t, leather[0], leather[1], width=.150, stitch=.016, seed=4, thread=(120, 96, 64)), .44, .24, 1.25, wrap=True, lie='across', v0=-.12, over=.09)
    b.swatches['paille'] = T.Swatch(brins((96, 72, 34), (156, 124, 68)), .30, .22, 1.2, wrap=True, lie='across')
    b.swatches['epi'] = T.Swatch(epi, .11, .036, 1.3, unit=True, variants=2)
    b.swatches['jute'] = T.Swatch(Y.etoffe((104, 84, 56), (), 6), .30, .20, 1.2, unit=True)
    b.swatches['frange'] = effile(At.Palette.of((70, 34, 27), (96, 82, 60), root=.7))
    b.swatches['fanon'] = At.Meches(FANONS, long=.24, wide=.040, res=1.35, seed=9, strands=11)
    b.swatches['ruban_rouge'] = T.Swatch(Y.soie((110, 34, 28), (150, 132, 96)), .22, .036, 1.2, wrap=True, lie='across', v0=-.018, over=.08)
    b.swatches['lueur_lanterne'] = T.Swatch(M.lamp_tile((60, 26, 8), (186, 108, 34), (240, 196, 110)), .06, .16, 1.2, unit=True, shade=1.0)

    def carreaux(t, inside):
        """Laine à carreaux : brun de mouton noir, crème et rouge de garance."""
        a, y = t.P[:, 2] / .132, (t.P[:, 1] + .03) / .132
        soft = lambda v, m, w: L.step(w + .012, w - .012, np.abs(v % 1 - m))
        c = np.broadcast_to(np.array((104, 90, 68), F), (len(t), 3))
        for v in (a, y):
            c = L.mix(c, np.array((92, 36, 28), F), soft(v, .5, .20) * .55)
            c = L.mix(c, np.array((44, 36, 33), F), soft(v, .5, .035) * .60)
            c = L.mix(c, np.array((52, 60, 60), F), soft(v, .06, .05) * .60)
        d = -inside(t.P[:, 0], t.P[:, 1], t.P[:, 2])
        c = L.mix(c, np.array((46, 32, 27), F), L.step(.020, .017, d))
        return H.laine(t, c, .0046, .20)
    H.tapis(b, q, trunk, 'carreaux', carreaux, z=(-.30, .66), low=1.04, tris=1500, t1=.022, r=.06)
    H.selle(b, q, trunk, 'cuir_siege', H.cuir(leather[0], (88, 58, 39)), tris=1300, z=-.01)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir(leather[0], (88, 58, 39), 9), tris=440, low=1.06, z=-.04, half=.135, t=(.022, .036))
    bag = L.Kitbag()
    for side in (-1, 1):
        zs = np.linspace(-.27, .63, 34)
        franges(bag, 'frange', trunk, trunk.settle(np.array([q(.29 * side, 1.050, z) for z in zs]), .010), .050, .026, 3 + side)
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.070)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_fer', trunk)
    H.croupiere(b, q, bag, 'cuir_trait', trunk, wide=.040, low=1.08)
    # collier rembourré, attelles peintes, arc de cloches
    axis, mid = (0, .52, -.85), q(0, 1.225, -.60)
    ax = L.unit(axis)
    P, out = R.tour([both], mid, axis, (0, 1, .5), 44, .008)
    R.echarpe(bag, 'cuir_collier', P, out, axis, .130, .052, 1.0, 3, 8)
    tips = []
    for side in (-1, 1):
        way = 1 if P[10][0] * side > 0 else -1
        idx = [(way * k) % 44 for k in range(3, 21)]
        line = P[idx] + out[idx] * .052 - ax * .006
        top = line[0]
        rise = np.array([top + (side * .012, .085, .012), top + (side * .040, .165, .020), top + (side * .090, .225, .018)])
        line = L.spline(np.vstack([rise[::-1], line]), 34)
        L.tube(bag, 'attelle', line, np.interp(np.linspace(0, 1, 34), [0, .10, .30, .8, 1], [.011, .015, .021, .019, .013]), 8, flat=1.35, up=ax)
        K.ball(bag, 'metal_laiton', line[0] + (side * .012, .012, 0), .0215, (0, 1, 0), 6, 10)
        for s_ in (.16, .40, .62, .86):                                                             # frettes de laiton
            k = int(s_ * 33)
            L.tube(bag, 'metal_laiton', line[k - 1:k + 2], np.array([.0235, .0255, .0235]) * (1 if s_ > .2 else .85), 8, flat=1.30, up=ax)
        tips.append(line[4])
        eye = line[15]
        H.anneau(bag, 'metal_laiton', eye + out[idx[8]] * .030, ax, .017, .0042, 12, 5)
        # lanterne d'avant l'aube
        k = 11
        arm = [line[k], line[k] + (side * .050, .022, -.012), line[k] + (side * .092, .010, -.018), line[k] + (side * .098, -.012, -.018)]
        L.tube(bag, 'metal_fer', L.spline(arm, 8), [.0062] * 8, 5)
        flame = K.lantern(bag, 'metal_fer', 'lueur_lanterne', arm[-1] + np.array([0, -.004, 0]), .040, .092)
        if side < 0:
            b.lamp('corps', flame + np.array([-.10, .02, -.10]), (1.0, .66, .30), 1.35, 3.0)
        # trait : du collier à l'avaloire
        T_ = [q(.262 * side, 1.115, -.53), q(.292 * side, 1.085, -.30), q(.306 * side, 1.055, -.02), q(.306 * side, 1.055, .30), q(.292 * side, 1.075, .56), q(.225 * side, 1.09, .78)]
        info = H.courroie(bag, 'cuir_trait', trunk, T_, .044, .011, .024, 30)
        for i in (1, 28):
            K.dome(bag, 'metal_laiton', info[0][i], info[1][i], .015, .55, 9)
        hip = trunk.settle(q(.29 * side, 1.12, .57), .034)[0]
        medaille(bag, 'metal_laiton', hip, trunk.normal(hip, .03)[0], .036)
        chain_ = trunk.settle(L.spline([q(.27 * side, 1.09, .69), q(.24 * side, 1.20, .76), q(.17 * side, 1.33, .74), q(.10 * side, 1.42, .66)], 12), .022)
        K.chain(bag, 'metal_fer', chain_, .042, .0056, trunk.normal(chain_, .03), 8, 4)
    bow = L.spline([tips[0], tips[0] + (.030, .075, 0), (tips[0] + tips[1]) / 2 + (0, .115, .005), tips[1] + (-.030, .075, 0), tips[1]], 17)
    L.tube(bag, 'metal_laiton', bow, [.0065] * 17, 6)
    for k, s_ in ((4, .80), (8, 1.0), (12, .80)):
        clochette(bag, 'metal_laiton', bow[k] - (0, .012, 0), s_)
    # martingale à médailles
    M_ = [q(0, 1.02, -.90), q(0, .97, -.88), q(0, .90, -.82), q(0, .84, -.72)]
    info = H.courroie(bag, 'cuir_trait', trunk, M_, .044, .008, .010, 16)
    for k in (3, 8, 13):
        medaille(bag, 'metal_laiton', info[0][k], info[1][k], .031)
    # derrière la selle : sac de grain roulé, gerbe, faucille
    y0 = H.dos(trunk, .40 * q.Z)
    Y.rouleau(bag, 'jute', (-.27, y0 + .075, .365 * q.Z), (.27, y0 + .075, .365 * q.Z), .062)
    gerbe(b, bag, (0, y0 + .150, .475 * q.Z), (-1, .05, .12), (0, 1, 0), .74, .066)
    for x in (-.14, .14):
        H.courroie(bag, 'cuir_bride', trunk, [(x, y0 - .02, .30 * q.Z), (x, y0 + .10, .33 * q.Z), (x, y0 + .20, .43 * q.Z), (x, y0 + .16, .54 * q.Z), (x, y0 - .03, .58 * q.Z)], .024, .006, 0, 4) if 0 else None
        H.laniere(bag, 'cuir_bride', L.spline([(x, y0 + .005, .285 * q.Z), (x, y0 + .115, .305 * q.Z), (x, y0 + .205, .42 * q.Z), (x, y0 + .210, .50 * q.Z), (x, y0 + .120, .565 * q.Z), (x, y0 + .004, .585 * q.Z)], 14), (0, 0, 1), .024, .006) if 0 else None
    faucille(bag, H.flanc(trunk, q(0, 1.27, 0)[1], .52 * q.Z, 1) + (.040, 0, 0), (0, -1, .25), (1, .1, 0))
    b.bag('corps', bag, angle=40)
    # tête
    bag = L.Kitbag()
    rings, lines = H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_laiton', wide=.025, face=True, stud=('metal_laiton', .046, .0062))
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    for k in (1, -1):
        c = head.settle(hd.at(.085 * k, .046, .012), .012)[0]
        medaille(bag, 'metal_laiton', c, head.normal(c, .02)[0], .024, 12)
    c = head.settle(hd.at(0, .10, .115), .008)[0]
    medaille(bag, 'metal_laiton', c, head.normal(c, .02)[0], .021)
    b.bag('tete', bag, angle=45)
    bag = L.Kitbag()
    C.criniere(b, bag, 'criniere', both, C.crete(b, q, hd, both, 28), (.24, .36, .42, .32), .050, 3, both=.30, guide=C.derriere(hd))
    C.toupet(b, hd, bag, 'criniere', head, .23, 20, wide=.021)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    tie = C.queue(b, q, bag, 'criniere', trunk, .84, .050, 50, puff=1.20, tie=.18)
    Y.noeud(bag, 'ruban_rouge', q(0, 1.385, .905) + (0, .035, .060), (0, .70, .70), (0, .70, -.70), .085, .20, 3)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'fanon', .205, .290, 26, .026, front=.66, rows=3)


def brins(low, high, seed=4):
    """Tiges de paille serrées, le long du tube."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        k = np.floor(t.V / .0052 + .35 * np.sin(t.S * 14))
        f = (t.V / .0052 + .35 * np.sin(t.S * 14)) % 1
        tone = L.gnoise(np.stack([k * 1.7, t.S * 5, k * 0], 1).astype(F), seed)
        c = L.mix(low, high, .5 + .5 * tone)
        light = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))
        return c * (.52 + .60 * light)[:, None], .0012 * light
    return paint


def epi(u, v):
    """Épi : grains en chevrons, barbes claires (S du pied à la pointe)."""
    m = np.abs(u * 2 - 1)
    g = (v * 7 + m * .6) % 1
    light = np.sqrt(np.clip(1 - (2 * g - 1) ** 2, 0, 1))
    c = L.mix((104, 76, 34), (170, 134, 72), .2 + .8 * light * (1 - .4 * m))
    return L.mix(c, (150, 124, 78), L.step(.80, .98, v))


# --- 36.2 : le cheval du raid -----------------------------------------------------------------------

POMMELE = dict(base=(88, 89, 93), top=(78, 79, 84), under=(112, 111, 109), leg=(44, 43, 47), skull=(116, 114, 111), cheek=(104, 102, 101), muzzle=(52, 48, 49), ring=(48, 45, 48), mane=(44, 42, 46),
               blanc=(126, 122, 114), pommes=1.0, pomme=(128, 126, 122), maille=(52, 53, 59), sheen=.20, tips=.10)
CENDRES = At.Palette.of((40, 38, 41), (66, 63, 66), (98, 95, 93), (124, 120, 114), root=.6)
GUEDE = np.array((38, 62, 92), F)                                                                # le bleu de la guède
TRAITS = {  # runes : le cheval, le voyage, la victoire, la joie, la grêle (segments dans un carré de 1)
    'ehwaz': [(.12, 0, .12, 1), (.88, 0, .88, 1), (.12, 1, .5, .62), (.88, 1, .5, .62)],
    'raido': [(.2, 0, .2, 1), (.2, 1, .75, .76), (.75, .76, .2, .50), (.2, .50, .85, 0)],
    'tiwaz': [(.5, 0, .5, 1), (.5, 1, .08, .66), (.5, 1, .92, .66)],
    'wunjo': [(.25, 0, .25, 1), (.25, 1, .80, .75), (.80, .75, .25, .46)],
}


def trait_(u, v, seg, wide):
    """Coup de pinceau : distance à un segment, un peu tremblée."""
    x0, y0, x1, y1 = seg
    ex, ey = x1 - x0, y1 - y0
    k = np.clip(((u - x0) * ex + (v - y0) * ey) / (ex * ex + ey * ey), 0, 1)
    return np.hypot(u - x0 - ex * k, v - y0 - ey * k) - wide * (1 - .25 * k)


def main_(u, v):
    """Main ouverte (mètres, paume au centre, doigts vers le haut) : distance signée."""
    d = np.hypot(u / 1.0, v / 1.12) - .040
    for a, ln, r, at in ((-.34, .070, .0086, -.028), (-.10, .083, .0092, -.010), (.10, .080, .0090, .009), (.32, .062, .0080, .027)):
        x0, y0 = at, .034
        d = np.minimum(d, trait_(u, v, (x0, y0, x0 + math.sin(a) * ln * .8, y0 + math.cos(a) * ln), r))
    return np.minimum(d, trait_(u, v, (-.030, -.010, -.078, .030), .0105))


def guerre(b, q, eye):
    """Peinture de guerre à la guède : une main sur l'épaule et sur la croupe, des runes le long du
    cou, un cercle autour de l'œil."""
    o, out, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    runes = [(TRAITS[n], o + np.array([0, u * rise - .055, -u * out - .040])) for n, u in (('tiwaz', .24), ('ehwaz', .50), ('raido', .76))]

    def marks(t, c, H_, x, y, z):
        P = wander(t.P, 40, .0025, 9)
        brush = L.fbm((t.P * np.array([60, 60, 60], F)).astype(F), 1.0, 3, 4)
        on = np.zeros(len(P), F)
        left = P[:, 0] < 0
        v0, u0 = (y - 1.330) * q.Y, (z + .600) * q.Z                                              # une main sur chaque épaule
        u, v = u0 * math.cos(.35) + v0 * math.sin(.35), -u0 * math.sin(.35) + v0 * math.cos(.35)
        on = np.maximum(on, L.step(.0035, -.0035, main_(u / 1.28, v / 1.28) + .0022 * brush) * L.step(-.40, -.48, z))
        for strokes, at in runes:
            d = P - at.astype(F)
            u, v = d[:, 2] / .086 * np.where(left, 1, -1) + .5, d[:, 1] / .122 + .5                  # debout, lues du même côté
            for seg in strokes:
                on = np.maximum(on, L.step(.022, -.022, trait_(u, v, seg, .075) + .03 * brush))
        e = np.linalg.norm((np.stack([np.abs(H_[:, 0]), H_[:, 1], H_[:, 2]], 1) - np.array(eye, F)) / np.array([.07, .058, .070], F), axis=1)
        on = np.maximum(on, L.step(.10, .04, np.abs(e - .92) + .05 * brush) * L.step(-.20, -.14, H_[:, 1]))
        for k in range(3):                                                                        # trois traits en travers du chanfrein
            on = np.maximum(on, L.step(.0085, .0050, np.abs(H_[:, 2] - .335 - .034 * k - .25 * np.abs(H_[:, 0])) + .002 * brush) * L.step(.000, .012, H_[:, 1]))
        dry = L.step(-.55, .15, brush + .45 * L.gnoise(t.P * F(260), 12))
        return L.mix(c, GUEDE * (.85 + .35 * t.q)[:, None], on * (.62 + .36 * dry))
    return marks


def arcon(bag, mat, trunk, q, z, wide, high, foot, lift=.012, n=27, lean=0.0, mid=1.16):
    """Arçon : arche de bois posée en travers du dos. high(s) : hauteur du bois, s de -1 à 1 ; foot :
    demi-angle ; lean : penche vers l'avant (-) ou l'arrière. V : 0 à 1 devant, 1 à 1,35 dessus, puis
    derrière. Rend la ligne du dessus."""
    c = q(0, mid, z)
    a = np.linspace(-foot, foot, n)
    d = np.stack([np.sin(a), np.cos(a), a * 0], 1)
    foot_ = np.array([trunk.cast(c + e * .75, -e, 1.2) for e in d])
    P = K.smooth_line(foot_, 3) + d * lift
    s_ = a / foot
    top = P + d * np.array([high(k) for k in s_])[:, None] + np.array([0, 0, 1.0]) * lean * np.array([high(k) for k in s_])[:, None]
    f = np.array([0, 0, wide / 2])
    rows = np.stack([P - f, (P * .5 + top * .5) - f * 1.12, top - f * .82, top + d * wide * .10, top + f * .82, (P * .5 + top * .5) + f * 1.12, P + f], 1)
    bag.grid(mat, rows, L.arc_length(P), np.array([0, .5, .97, 1.17, 1.38, 1.85, 2.35, 2.50]), closed=True, caps=True)
    return top


def sculpte(low=(54, 39, 29), high=(100, 75, 53), seed=3, period=.125, count=2, paint_=None):
    """Bois sculpté d'un entrelacs ; V : voir arcon."""
    def paint(t):
        c, h = M.timber(t, low, high, seed, axis=0)
        v = np.where(t.V < 1.17, t.V, 2.35 - t.V)
        flat = (v > .06) & (v < .94)
        on, rise = H.tresse(t.S / period, (v - .5) / .84 + .5, 1.0, .125, count, .30)
        zone = L.step(.08, .13, v) * L.step(.92, .87, v) * flat
        ground = np.asarray(paint_ if paint_ is not None else np.array(low) * .45, F)
        c = L.mix(c, ground * (1 + .30 * L.fbm(t.P, 40, 2, seed + 8))[:, None], zone * (1 - on) * .85)
        c = c * (1 + zone * on * (.10 + .42 * rise) - .25 * zone * (1 - on))[:, None]
        line = L.step(.022, .010, np.abs(v - .105)) + L.step(.022, .010, np.abs(v - .895))
        c = c * (1 - .45 * np.clip(line, 0, 1))[:, None]
        return c, h + .0030 * rise * zone - .0012 * np.clip(line, 0, 1)
    return paint


def pommeau(name, mat, tris=640, step=.0030):
    """Tête de cheval sculptée dans le bois : gros cou arqué, tête rentrée, crinière en crans ; pied à
    l'origine, face à -z, haute de 17 cm."""
    f = vol((-.06, .06), (-.04, .21), (-.13, .09), step)
    f.path([(0, -.02, .004), (0, .050, .026), (0, .108, .012), (0, .138, -.022)], [.040, .0390, .0350, .0290], .010, flat=((1, 0, 0), .70))
    f.path([(0, .140, -.026), (0, .108, -.062), (0, .074, -.088), (0, .060, -.096)], [.0290, .0250, .0185, .0170], .012, flat=((1, 0, 0), .78))
    f.ell((0, .104, -.034), (.0210, .0300, .0260), .008)                                          # ganache
    for s_ in (1, -1):
        f.path([(s_ * .012, .160, -.018), (s_ * .016, .186, -.004), (s_ * .012, .196, .010)], [.0100, .0085, .0035], .004)
        f.ell((s_ * .0190, .130, -.052), (.0070, .0070, .0100), .003)
        f.ell((s_ * .0235, .129, -.054), (.0040, .0042, .0060), .001, None, 'cut')
        f.ell((s_ * .0130, .066, -.099), (.0052, .0042, .0050), .002, None, 'cut')
    f.stroke([(.0150, .054, -.098), (.0185, .068, -.084), (.0200, .082, -.070)], .0032, .0032, 0, .5, 12, both=True)
    f.stroke([(.0235, .118, -.020), (.0245, .096, -.028), (.0190, .080, -.044)], .0050, .0035, 0, .5, 12, both=True)
    for k in range(8):                                                                            # crinière en crans
        a = k / 7
        f.ell((0, .170 - .165 * a, .002 + .062 * math.sin(.25 + a * 1.9)), (.0125, .0120, .0150), .0025)
    return f.object(name, mat, tris)


def hache(bag, at, way, flat, long=.66, size=1.0, mat='metal_fer', wood='bois_tourne'):
    """Hache barbue : at, le talon du fer ; way, du manche vers le fer ; flat, le plat de la lame."""
    d, n = L.unit(way), np.asarray(flat, float)
    n = L.unit(n - d * (n @ d))
    w = np.cross(d, n)
    at = np.asarray(at, float)
    L.tube(bag, wood, [at + d * .045, at - d * .02, at - d * long * .5 + w * .010, at - d * long * .92, at - d * long], [.0120, .0130, .0125, .0140, .0165], 7, n=11)
    rows = []
    for x, a, e, th in ((-.030, .024, -.024, .0140), (.018, .026, -.026, .0140), (.040, .022, -.034, .0085), (.080, .032, -.062, .0060), (.112, .046, -.096, .0040), (.132, .058, -.112, .0008)):
        p = at + w * x * size
        rows.append([p + d * a * size + n * th, p + d * e * size + n * th, p + d * e * size - n * th, p + d * a * size - n * th])
    bag.grid(mat, np.array(rows), np.linspace(0, .17, 6), np.array([0, .10, .12, .22, .24]), closed=True, caps=True)


def corne(bag, at, way, side, long=.40, r=.034, mat='corne', metal='metal_laiton'):
    """Corne à boire : pavillon en at, courbe vers side, viroles de laiton et bout tourné."""
    d, s_ = L.unit(way), np.asarray(side, float)
    s_ = L.unit(s_ - d * (s_ @ d))
    t = np.linspace(0, 1, 13)
    P = np.asarray(at, float) + d * (np.sin(t * 1.9) / 1.9 * long)[:, None] * 1.15 + s_ * ((1 - np.cos(t * 1.9)) / 1.9 * long)[:, None]
    rr = r * np.interp(t, [0, .25, .6, 1], [1.0, .86, .56, .20])
    L.tube(bag, mat, P, rr, 10, unit=True)
    for k, wide in ((0, 1.10), (5, 1.10), (10, 1.14)):
        q_ = L.unit(P[k + 1] - P[k])
        L.tube(bag, metal, [P[k] - q_ * .006, P[k] + q_ * .002, P[k] + q_ * .014], [rr[k] * wide * .98, rr[k] * wide * 1.02, rr[k] * wide * .97], 10)
    e = L.unit(P[-1] - P[-2])
    R.tourne(bag, metal, P[-1] - e * .004, e, [(0, rr[-1] * 1.25), (.010, rr[-1] * 1.35), (.016, rr[-1] * .7), (.026, rr[-1] * 1.2), (.036, rr[-1] * .5), (.040, 0)], 9)
    return P


def ecu(x, y, d, a):
    """Bouclier du raid : quatre quartiers ardoise et lin, chevron courbe, cercle de clous."""
    slate, linen, red = np.array((50, 66, 80), F), np.array((126, 118, 98), F), np.array((104, 38, 30), F)
    swirl = a + .9 * d
    k = np.floor((swirl / math.tau * 4) % 4)
    c = np.where((k % 2 == 0)[:, None], slate, linen)
    edge = np.abs(((swirl / math.tau * 4) % 1) - .5)
    c = L.mix(c, red, L.step(.448, .456, edge))
    c = L.mix(c, red, L.step(.045, .035, np.abs(d - .80)))
    return L.mix(c, np.array((34, 32, 33), F), L.step(.30, .29, d))


def tissage(t):
    """Galon tissé aux plaquettes : losanges bleus et crème entre deux lisières rouges."""
    v = np.clip(t.V / .058 + .5, 0, 1)
    c = np.broadcast_to(np.array((96, 36, 29), F), (len(t), 3)).copy()
    zone = L.step(.16, .19, v) * L.step(.84, .81, v)
    c = L.mix(c, np.array((120, 110, 88), F), zone)
    c = L.mix(c, np.array((40, 58, 78), F), zone * H.losange(t.S, (v - .5) / .66 + .5, .044, .78) * (1 - H.losange(t.S, (v - .5) / .66 + .5, .044, .36)))
    c = L.mix(c, np.array((44, 34, 30), F), L.step(.05, .03, np.minimum(v, 1 - v)))
    w = np.sin(t.S / .0036 * math.pi) * np.sin(t.V / .0036 * math.pi)
    return c * (1 + .16 * w)[:, None], .0005 * w


def raid(b, q, dressed, hd, p, cut):
    """Selle de bois sculpté et toison, bouclier et hache, corne, galon à glands, tresses à perles de
    bronze, peinture de guerre."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    leather = ((36, 26, 21), (78, 53, 37))
    H.matieres(b, leather, rust=.4)
    b.swatches['bois_arcon'] = T.Swatch(sculpte(paint_=(30, 38, 46)), 1.05, 2.5, 1.0, lie='across') if 0 else T.Swatch(sculpte(paint_=(30, 38, 46)), 1.05, 2.5, .10, lie='across')
    b.swatches['bouclier'] = T.Swatch(lambda t: M.shield(t, ecu, .265, 3, rim=(66, 48, 34)), .53, .53, 1.15, v0=-.265)
    b.swatches['tissage'] = T.Swatch(tissage, .352, .066, 1.35, wrap=True, lie='across', v0=-.033, over=.08)
    b.swatches['gland'] = effile(At.Palette.of((92, 34, 28), (118, 108, 88), root=.62))
    b.swatches['corne'] = T.Swatch(lambda u, v: L.mix(np.array((126, 112, 88), F), np.array((40, 34, 31), F), L.step(.35, .95, v + .10 * np.sin(u * math.tau * 2))) * (.92 + .12 * np.sin(u * math.tau * 9))[:, None], .40, .16, 1.0, unit=True)
    b.swatches['natte'] = T.Swatch(C.natte_tile(((38, 36, 39), (62, 59, 62), (94, 90, 88), (118, 114, 108)), 9), .24, .06, 1.3, unit=True)
    b.swatches['toison_meche'] = At.Meches(At.Palette.of((92, 84, 72), (112, 104, 90), (122, 115, 102), root=.68), long=.07, wide=.034, res=1.3, seed=12, strands=5)

    def drap(t, inside):
        """Laine bleu nuit, galon rouge et crème, mouchetée de boue en bas."""
        c, d = H.bordure(t, inside, [(.0, .010, (92, 34, 28)), (.016, .020, (118, 108, 88)), (.050, .054, (118, 108, 88))], (40, 52, 66), (.020, .050, H.dents, (118, 108, 88), .034))
        mud = L.step(.10, .50, L.fbm(t.P, 13, 4, 3) + .9 * L.step(q(0, 1.18, 0)[1], q(0, 1.0, 0)[1], t.P[:, 1]) - .35)
        return H.laine(t, L.mix(c, (74, 62, 50), mud * .55), .0044, .18)

    def toison(t, inside):
        """Peau de mouton : laine frisée, creux un peu plus bruns."""
        P = t.P + .012 * np.stack([L.fbm(t.P, 24, 2, k) for k in (6, 7, 8)], 1)
        curl, fine = L.ridges(P, 33, 2, 11), L.ridges(P, 80, 1, 12)
        light = np.clip(.62 * L.step(.35, .95, curl) + .38 * L.step(.3, .95, fine), 0, 1)
        c = L.mix(np.array((80, 71, 59), F), np.array((117, 109, 94), F), light)
        c = L.mix(c, np.array((94, 80, 62), F), L.step(.0, .5, L.fbm(t.P, 8, 3, 7)) * .35)
        return c, .0032 * light
    H.tapis(b, q, trunk, 'laine_bleue', drap, z=(-.33, .50), low=1.00, tris=1200, t1=.018, r=.05)
    H.quartiers(b, q, trunk, 'cuir_quartier', H.cuir(*leather, 9), tris=420, low=1.02, z=-.03, half=.150, t=(.018, .031))
    bump = lambda X, Y, Z: (.011 * L.fbm(np.stack([X, Y, Z], -1).reshape(-1, 3).astype(F), 22, 2, 5)).reshape(X.shape)
    H.tapis(b, q, trunk, 'toison', toison, z=(-.185, .245), low=1.17, tris=1300, t1=.052, r=.075, fold=bump)
    bag = L.Kitbag()
    ar = lambda peak, side_: (lambda s: .052 + peak * max(0, 1 - abs(s) * 1.5) ** 1.4 + side_ * math.exp(-((abs(s) - .62) / .16) ** 2))
    top = arcon(bag, 'bois_arcon', trunk, q, -.225, .046, ar(.075, .016), 1.02, .018, 29, -.12)
    arcon(bag, 'bois_arcon', trunk, q, .285, .044, ar(.060, .012), 1.10, .018, 29, .16)
    b.bag('corps', bag, angle=42)
    head_ = R.poser(pommeau('pommeau', 'bois_pommeau'), top[14] + np.array([0, -.022, -.004]), (0, 1, -.10), (0, -.1, -1), 1.05)
    b.put('corps', head_, lambda t: M.timber(t, (50, 36, 27), (96, 71, 50), 7, axis=1))
    bag = L.Kitbag()
    H.sangle(b, q, bag, 'cuir_sangle', trunk, wide=.060)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_fer', trunk)
    H.croupiere(b, q, bag, 'cuir_bride', trunk)
    info = H.poitrail(b, q, bag, 'tissage', trunk, wide=.058)
    glands = L.Kitbag()
    for k, (pt, n, tt, _) in enumerate(K.along(info, .085)):                                       # glands de laine
        c = pt - np.array([0, .030, 0]) + n * .010
        K.dome(bag, 'metal_laiton', c, n, .0105, .7, 7)
        for j in range(4):
            a = j * math.tau / 4 + k
            s_ = tt * math.cos(a) + n * math.sin(a)
            C.meche(glands, 'gland', c + (np.array([0, -1.0, 0]) + s_ * .20) * .075 * np.linspace(0, 1, 4)[:, None], np.array([.010, .020, .024, .018]), L.unit(s_ + (0, .01, 0)), .3, np.random.default_rng(k * 7 + j), True, kind=k % 2)
    rnd = np.random.default_rng(5)                                                                 # bord de la toison
    edge = [q(s_ * .26, 1.170, z) for s_ in (-1, 1) for z in np.linspace(-.165, .225, 17)]
    line = trunk.settle(np.array(edge), .036)
    C.pendre(glands, 'toison_meche', trunk, line, .058, .036, L.unit(trunk.normal(line, .02) * .5 + np.array([0, -.8, 0])), .030, 2, .3, .5, 8, True, .34, .9, (0, 1, 2))
    # bouclier sur la croupe gauche
    c = H.flanc(trunk, q(0, 1.18, 0)[1], .575 * q.Z, -1)
    n = L.unit(trunk.normal(c, .10)[0] * np.array([1, .35, .6]) + np.array([-.2, .05, 0]))
    c = c + n * .040
    K.disc(bag, 'bouclier', c, n, (0, 1, .1), .265, .13, 24, .014)
    K.dome(bag, 'metal_fer', c + n * .028, n, .064, .75, 14, 4, .0, 1.32)
    K.dome(bag, 'metal_fer', c + n * (.028 + .064 * .74), n, .013, .7, 8)
    for a in np.arange(12) / 12 * math.tau:
        u = L.unit(np.cross((0, 1, 0), n))
        v = np.cross(n, u)
        K.dome(bag, 'metal_fer', c + (u * math.cos(a) + v * math.sin(a)) * .240 + n * .0055, n, .0080, .6, 6, 1)
    up = c + np.array([0, .245, 0]) - n * .010
    H.laniere(bag, 'cuir_bride', [up, up + (.05, .06, -.05), q(-.13, 1.455, .40), q(-.05, 1.485, .36)], (-.6, .8, 0), .026, .006, 10)
    # à droite : hache dans son passant, corne en bandoulière
    s0 = H.flanc(trunk, q(0, 1.24, 0)[1], .42 * q.Z, 1) + np.array([.034, 0, 0])
    hache(bag, s0 + (0, .10, .03), (.02, .80, -.35), (1, .1, 0), .64)
    H.laniere(bag, 'cuir_bride', [s0 + (-.02, .16, -.06), s0 + (.030, .03, -.02), s0 + (.030, -.05, .0), s0 + (-.02, .02, .06)], (1, 0, 0), .026, .006, 9)
    h0 = H.flanc(trunk, q(0, 1.20, 0)[1], .60 * q.Z, 1) + np.array([.050, .05, .02])
    P = corne(bag, h0, (.10, -.75, -.45), (0, .1, 1), .36, .036)
    H.laniere(bag, 'cuir_bride', [P[1], P[1] + (-.02, .10, -.05), q(.16, 1.44, .43), q(.06, 1.49, .37)], (.6, .8, 0), .018, .005, 10)
    b.bag('corps', bag, angle=42)
    b.bag('corps', glands, angle=55)
    # manteau roulé derrière la selle
    bag = L.Kitbag()
    b.swatches['manteau'] = T.Swatch(Y.etoffe((62, 66, 58), ((.10, .14, (104, 92, 68)), (.86, .90, (104, 92, 68))), 6), .40, .30, 1.2, unit=True)
    y0 = H.dos(trunk, .42 * q.Z)
    Y.rouleau(bag, 'manteau', (-.25, y0 + .070, .400 * q.Z), (.25, y0 + .070, .400 * q.Z), .066)
    for x in (-.13, .13):
        ring = [(x, y0 + .070 + .074 * math.sin(a), .400 * q.Z + .074 * math.cos(a)) for a in np.linspace(0, math.tau, 15)]
        H.laniere(bag, 'cuir_bride', np.array(ring), (1, 0, 0), .020, .006) if 0 else L.tube(bag, 'cuir_bride', ring[:-1] + [ring[0]], [.0075] * 15, 5, flat=.6)
    b.bag('corps', bag, angle=42)
    # tête : bride de bronze
    bag = L.Kitbag()
    H.bride(b, q, hd, head, bag, 'cuir_bride', 'metal_laiton', wide=.022, face=True, stud=('metal_laiton', .030, .0056))
    H.renes(b, q, hd, bag, 'cuir_bride', both)
    for at, r in ((hd.at(0, .085, .200), .021),):
        c = head.settle(at, .010)[0]
        medaille(bag, 'metal_laiton', c, head.normal(c, .02)[0], r, 12)
    b.bag('tete', bag, angle=45)
    # crins : longue crinière battue par le vent, quatre tresses de guerre
    bag = L.Kitbag()
    line = C.crete(b, q, hd, both, 30)
    C.criniere(b, bag, 'criniere', both, line, (.18, .27, .31, .26), .040, 3, side=1, both=.34, guide=C.derriere(hd), wave=.34, curl=.22)
    for k, i in enumerate((5, 11, 17, 23)):
        a = line[i]
        ln = (.21, .25, .26, .22)[k]
        pts = [a + (.010, -.004, 0), a + (-.026, .010, 0)] + [both.settle(a + np.array([-.045, -ln * t_, .012 * t_]), .030)[0] for t_ in (.35, .7, 1.0)]
        tip = C.natte(bag, 'natte', pts, .0165, 9, ('metal_laiton', 1.05), .050, .020, k, tip_mat='criniere')
        m = np.asarray(pts[3]) * .55 + np.asarray(pts[2]) * .45
        d = L.unit(np.asarray(pts[3]) - np.asarray(pts[2]))
        L.tube(bag, 'metal_laiton', [m - d * .012, m - d * .006, m + d * .006, m + d * .012], [.0150, .0185, .0185, .0150], 8)
    C.toupet(b, hd, bag, 'criniere', head, .17, 16)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .92, .046, 50, puff=1.12, tie=.22)
    root = q(0, 1.375, .905) + np.array([0, -.10 - .92 * .22, .10 * 1.12])
    L.tube(bag, 'metal_laiton', [root + (0, .026, -.004), root + (0, .013, 0), root - (0, .013, 0), root - (0, .026, -.004)], [.028, .034, .034, .028], 10)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .085, .150, 16)


# --- 36.3 : le cheval des naufrages -------------------------------------------------------------------

ABYSSE = dict(base=(30, 41, 38), top=(20, 29, 29), under=(50, 63, 54), leg=(19, 25, 26), skull=(27, 37, 35), cheek=(39, 50, 45), muzzle=(17, 22, 23), ring=(12, 16, 17), mane=(22, 29, 22),
              blanc=(110, 112, 100), sheen=.55, gloss=(30, 40, 40), tips=.10)
ALGUES = At.Palette.of((22, 26, 16), (36, 40, 22), (58, 56, 28), (84, 72, 34), root=.55)
SEL = np.array((112, 116, 108), F)


def noye(t, c, H_, x, y, z):
    """Robe trempée : coulures sombres, sel séché, verdure qui prend par le bas."""
    run = L.fbm((t.P * np.array([26, 3.2, 26], F)).astype(F), 1.0, 3, 5)
    c = c * (1 - .30 * L.step(.05, .45, run))[:, None]
    weed = L.step(.10, .45, L.fbm(t.P, 9, 4, 6) + .5 * L.step(1.05, .70, y) - .12)
    c = L.mix(c, np.array((58, 70, 40), F), weed * .45)
    salt = L.step(.30, .52, L.fbm(t.P, 15, 4, 8) + .25 * L.step(.8, 1.3, y)) * L.step(.40, .75, L.gnoise(t.P * F(230), 9) * .5 + .5)
    c = L.mix(c, SEL, salt * .30)
    if HALO:                                                                                      # le plancton éclaire le poil autour de lui
        from scipy.spatial import cKDTree
        d, _ = cKDTree(np.array(HALO)).query(t.here if hasattr(t, 'here') else t.P, workers=-1)
        c = L.mix(c, np.array((52, 128, 122), F), np.clip(1 - d / .017, 0, 1).astype(F) ** 2 * .55)
    return c


def epave(b, bag, trunk, q, side, count=5, seed=1):
    """Un flanc de coque posé sur le dos : bordages à clin qui se recouvrent, bouts éclatés."""
    rnd = np.random.default_rng(seed)
    c = q(0, 1.16, 0)
    ang = np.linspace(1.28, .17, count)                                                             # du flanc vers le dos
    for k, a in enumerate(ang):
        lo, hi = -.255 + rnd.uniform(-.035, .03) - .02 * (k == 2), .47 + rnd.uniform(-.09, .08) + .07 * (k == 1)
        zs = np.linspace(lo, hi, 9) * q.Z
        d = np.array([side * math.sin(a), math.cos(a), 0])
        P = np.array([trunk.cast(np.array([c[0], c[1], z]) + d * .8, -d, 1.4) for z in zs])
        P = K.smooth_line(P, 3)
        out = L.unit(K.smooth_line(trunk.normal(P, .05).astype(float), 2))
        if side > 0:
            P, out = P[::-1], out[::-1]
        K.strake(bag, 'bordage', P + out * (.012 + .0015 * k), out, .118, .014, .015, shift=.75 * ((k + (side > 0) * 2) % 4) * 0, jag=.34, seed=k + 10 * (side + 2) + seed)


def membrure(bag, mat, trunk, q, z, foot, high, wide=.040, lift=.024, seed=1, volute=0.0, n=25):
    """Couple de navire : une varangue courbe en travers des bordages ; volute : tige d'étrave enroulée
    au sommet (hauteur, m)."""
    c = q(0, 1.16, z)
    a = np.linspace(-foot, foot * .92, n)
    d = np.stack([np.sin(a), np.cos(a), a * 0], 1)
    P = K.smooth_line(np.array([trunk.cast(c + e * .75, -e, 1.2) for e in d]), 3)
    s_ = np.abs(np.linspace(-1, 1, n))
    top = P + d * (lift + high * (1 - .45 * s_ ** 2))[:, None]
    base = P + d * lift
    f = np.array([0, 0, wide / 2])
    rows = np.stack([base - f, top - f * .92, top + f * .92, base + f], 1)
    bag.grid(mat, rows, L.arc_length(P), np.array([0, high, high + wide, high * 2 + wide, high * 2 + wide * 2]), closed=True, caps=True)
    if volute:
        o = top[n // 2] - np.array([0, .030, 0])
        t = np.linspace(0, 1, 40)
        turn = np.interp(t, [0, .32, 1], [0, .35, math.tau * 1.55])
        rad = np.interp(t, [0, .32, 1], [volute * .9, volute * .46, volute * .06])
        way = np.stack([t * 0, np.cos(turn * .9 + .25), -np.sin(turn * .9 + .25)], 1)
        P_ = np.vstack([[o], o + np.cumsum(way * rad[:, None] * .118, 0)])
        rr = np.interp(np.linspace(0, 1, len(P_)), [0, .3, .8, 1], [.034, .028, .017, .015])
        L.tube(bag, mat, P_, rr, 8, flat=.80, up=(1, 0, 0))
        return top, P_
    return top, None


def flotteur(b, bag, at, r=.066, lamp=True):
    """Boule de verre de pêcheur dans son filet, qui garde une lueur du fond de la mer."""
    at = np.asarray(at, float)
    K.ball(bag, 'lueur_verre', at, r, (0, 1, 0), 9, 14)
    for k in range(6):                                                                              # cordelettes
        a = math.pi * k / 6
        ring = np.array([at + (np.array([math.cos(a) * math.sin(x), math.cos(x), math.sin(a) * math.sin(x)])) * (r + .003) for x in np.linspace(0, math.tau, 17)[:-1]])
        K.closed_tube(bag, 'corde', ring, .0034, 4, up=(-math.sin(a), 0, math.cos(a)))
    for h in (-.45, 0, .45):
        e = math.sqrt(1 - h * h)
        K.closed_tube(bag, 'corde', np.array([at + np.array([math.cos(x) * e, h, math.sin(x) * e]) * (r + .003) for x in np.linspace(0, math.tau, 17)[:-1]]), .0034, 4, up=(0, 1, 0))
    return at


HALO = []                                                                                          # points de plancton, pour teinter la robe autour


def plancton(bag, field, paths, seed=4, mat='lueur_plancton', gap=.014, r=(.0012, .0034), wide=.034):
    """Traînées de points de lumière qui suivent le corps, plus serrés au milieu."""
    rnd = np.random.default_rng(seed)
    a = -np.arange(5) / 5 * math.tau
    for pts in paths:
        line = L.spline(pts, 60)
        total = L.arc_length(line)[-1]
        n = int(total / gap)
        at = line[np.clip((rnd.uniform(0, 1, n) * 59).astype(int), 0, 59)] + rnd.normal(0, wide * .5, (n, 3))
        at = field.settle(at, .0006)
        nor = field.normal(at, .015).astype(float)
        size = rnd.uniform(r[0], r[1], n) * np.where(rnd.random(n) < .14, 1.8, 1.0)
        for p, m, k in zip(at, nor, size):
            u = L.unit(np.cross(m, [.31, .2, .93]))
            ring = (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(m, u)) * k
            bag.grid(mat, np.array([p + m * k * .55 + ring * .10, p - m * .001 + ring]), np.array([0, 1.0]), np.linspace(0, 1, 6), closed=True)
            if k > r[1] * .55:
                HALO.append(p)


def toile_pliee(t):
    """Siège : voile rayée repliée, usée et salée."""
    k = (t.P[:, 0] / .072 + .25 + .06 * L.fbm(t.P, 6, 2, 3)) % 1
    c = np.where((k < .5)[:, None], np.array((78, 32, 27), F), np.array((104, 96, 77), F))
    c = L.mix(c, np.array((92, 84, 70), F), L.step(.0, .5, L.fbm(t.P, 17, 4, 5)) * .5) * (1 + .16 * L.fbm(t.P, 12, 4, 6))[:, None]
    fold = L.ridges(t.P * np.array([1, 1, .35], F), 13, 2, 7)
    c, h = H.laine(t, c * (1 - .30 * L.step(.82, .97, fold))[:, None], .0038, .16)
    return c, h - .0020 * L.step(.80, .97, fold)


def naufrages(b, q, dressed, hd, p, cut):
    """Selle en bordages d'épave et étrave enroulée, filet et cordages, varech dans la crinière,
    balanes, étoiles de mer et moules, plancton qui luit, boule de verre."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = At.reunir(head, trunk, .03)
    H.matieres(b, ((34, 30, 25), (70, 60, 46)), rust=.8)
    b.swatches['varech'] = T.Swatch(M.kelp_tile((26, 30, 16), (62, 64, 30), (112, 94, 44), 4), .24, .048, 1.25, unit=True)
    b.swatches['laitue'] = T.Swatch(M.kelp_tile((18, 36, 24), (40, 72, 42), (82, 108, 58), 7), .16, .048, 1.15, unit=True)
    b.swatches['balane'] = T.Swatch(M.barnacle_tile((126, 120, 104), (82, 76, 66), (32, 29, 29)), .05, .13, 1.3, unit=True)
    b.swatches['etoile'] = T.Swatch(M.cap_tile((124, 70, 42), (100, 48, 32), (150, 116, 82), (92, 42, 28), 4, spots=.75), .07, .14, 1.3, unit=True)
    b.swatches['liege'] = T.Swatch(M.cork_tile((78, 58, 38), (122, 98, 66), 3), .06, .12, 1.1, unit=True)
    b.swatches['moule'] = T.Swatch(M.flat_tile((24, 28, 44), (62, 72, 92), 5, 5.0), .05, .05, 1.0, unit=True)
    b.swatches['bordage'] = T.Swatch(lambda t: M.hull(t, (56, 49, 41), (108, 97, 78), 5, .118, .100, nail=.095), .84, .118, 1.2, lie='across')
    b.swatches['bois_couple'] = T.Swatch(sculpte((48, 41, 34), (92, 82, 66), 9, .16, 2, (22, 28, 28)), .84, 2.5, .10, lie='across') if 0 else T.Swatch(lambda t: M.timber(t, (48, 41, 34), (94, 84, 68), 9, axis=0), .60, .20, 1.2, wrap=True, lie='across')
    b.swatches['voile'] = T.Swatch(lambda t: M.sail(t, (84, 32, 27), (118, 108, 86), seed=8, band=.080, down=.55), .60, .50, 1.1, v0=-.25)
    b.swatches['corde_bride'] = R.corde((42, 37, 29), (88, 78, 60), 4)
    b.swatches['corde'] = R.corde((42, 37, 29), (90, 80, 61))
    b.swatches['lueur_verre'] = T.Swatch(M.flat_tile((10, 62, 62), (40, 132, 122), 5, 3.0), .10, .14, 1.0, unit=True, shade=1.0)
    b.swatches['lueur_plancton'] = T.Swatch(M.flat_tile((60, 150, 142), (24, 104, 110), 4), .012, .012, 1.0, unit=True, shade=1.0)
    lead, line_ = np.array((112, 100, 74), F), None

    def filet(t, inside):
        """Voile rayée sous un filet de pêche."""
        a, y = t.P[:, 2] / .058, t.P[:, 1] / .058 + np.abs(t.P[:, 0]) * .35 / .058
        band = (t.P[:, 2] / .112) % 1
        c = np.where((band < .5)[:, None], np.array((80, 31, 26), F), np.array((112, 103, 83), F)) * (1 + .16 * L.fbm(t.P, 13, 3, 4))[:, None]
        c = L.mix(c, np.array((58, 62, 46), F), L.step(.02, .45, L.fbm(t.P, 8, 4, 9) + .6 * L.step(q(0, 1.2, 0)[1], q(0, 1.0, 0)[1], t.P[:, 1]) - .2) * .55)
        c, h = H.laine(t, c, .0040, .16)
        return M.net(t, c, h, a + y, a - y, cord_=(104, 92, 68), cell=.041, seed=5)
    H.tapis(b, q, trunk, 'voile_filet', filet, z=(-.30, .66), low=1.00, tris=1500, t1=.018, r=.05, fold=lambda X, Y, Z: (.007 * np.sin(Z * 46 + Y * 9) * np.clip((q(0, 1.32, 0)[1] - Y) / .3, 0, 1)).astype(F))
    bag = L.Kitbag()
    for side in (-1, 1):
        epave(b, bag, trunk, q, side, 5, 3)
    top, prow = membrure(bag, 'bois_couple', trunk, q, -.215, 1.30, .034, .046, .030, 1, .235)
    membrure(bag, 'bois_couple', trunk, q, .325, 1.22, .060, .044, .030, 2)
    b.bag('corps', bag, angle=42)
    # siège : voile pliée
    H.selle(b, q, trunk, 'toile_siege', toile_pliee, tris=1000, pommel=.4, cantle=.5, z=.01, lift=.012)
    bag = L.Kitbag()
    for z in (-.135, -.100, -.065):                                                                 # sangle de cordage
        P, out = R.tour([trunk], q(0, 1.14, z), (0, 0, 1), (0, -1, 0), 44, .036, .6, 4)
        K.closed_tube(bag, 'corde', P, .0125, 6, ref=K.CORD)
    H.etriers(b, q, bag, 'cuir_bride', 'metal_fer', trunk, tread='bois_tourne')
    P = trunk.settle(L.spline([q(-.27, 1.26, -.26), q(-.25, 1.20, -.48), q(-.20, 1.13, -.72), q(0, 1.07, -.86), q(.20, 1.13, -.72), q(.25, 1.20, -.48), q(.27, 1.26, -.26)], 44), .014)
    K.rope(bag, 'corde', P, .0150, 0, 7)
    N = trunk.normal(P, .03).astype(float)
    K.floats(bag, 'liege', [(P[i] + N[i] * .012, P[i + 1] - P[i - 1]) for i in (8, 12, 16, 27, 31, 35)], .024, .032)
    for i, r_ in ((22, .060), (20, .034), (24, .034)):
        K.starfish(bag, 'etoile', trunk, P[i] + N[i] * .02 - np.array([0, .02, 0]), r_, i) if i != 22 else None
    b.bag('corps', bag, angle=45)
    # croupe : écoute de cordage, moules, flotteur de verre pendu
    bag = L.Kitbag()
    P = trunk.settle(L.spline([q(-.10, 1.47, .34), q(-.22, 1.36, .50), q(-.27, 1.22, .66), q(-.20, 1.12, .84), q(0, 1.10, .92), q(.20, 1.12, .84), q(.27, 1.22, .66), q(.22, 1.36, .50), q(.10, 1.47, .34)], 48), .012)
    K.rope(bag, 'corde', P, .0125, 0, 6)
    g = q(-.27, 1.26, .575)
    hang_ = H.flanc(trunk, g[1], g[2], -1) + np.array([-.078, -.040, 0])
    orb = flotteur(b, bag, hang_, .072)
    H.laniere(bag, 'corde', [P[8] if 0 else H.flanc(trunk, q(0, 1.42, 0)[1], g[2] - .02, -1) + (-.012, .01, 0), hang_ + (.012, .110, 0), hang_ + (0, .078, 0)], (0, 0, 1), .014, .010)
    b.lamp('corps', orb + np.array([-.13, .02, 0]), (.25, .95, .88), 1.4, 3.0)
    b.lamp('tete', hd.at(-.42, .05, .16), (.22, .80, .86), .55, 1.8)
    rnd = np.random.default_rng(9)
    for k in range(9):
        a = trunk.settle(q(-.05 + .035 * (k % 3), 1.47, .395 + .030 * (k // 3)), 0)[0]
        K.mussel(bag, 'moule', a, trunk.normal(a, .02)[0] + rnd.normal(0, .3, 3), rnd.normal(0, 1, 3), rnd.uniform(.032, .046), k)
    for at, sp, n, r_ in ((q(.24, 1.30, -.52), .070, 16, .016), (q(-.23, 1.33, -.56), .085, 20, .017), (q(-.27, 1.02, .52), .075, 16, .016), (q(.26, 1.30, .62), .090, 20, .018), (q(-.13, 1.42, .66), .060, 12, .015)):
        K.crust(bag, 'balane', trunk, at, sp, n, r_, int(sp * 1000) + n)
    K.starfish(bag, 'etoile', trunk, q(-.24, 1.17, -.58), .064, 1, turn_=.5)
    K.starfish(bag, 'etoile', trunk, q(.27, 1.12, .66), .070, 2, turn_=.9)
    K.starfish(bag, 'etoile', trunk, q(-.20, 1.33, .72), .046, 3, turn_=.2)
    plancton(bag, trunk, [q.pts([(-.23, 1.05, -.72), (-.26, 1.14, -.52), (-.29, 1.00, -.30), (-.29, .93, .0), (-.28, .95, .30)]), q.pts([(.23, 1.05, -.72), (.26, 1.14, -.52), (.29, 1.00, -.30), (.29, .93, .0), (.28, .95, .30)]),
                          q.pts([(-.10, 1.45, .52), (-.24, 1.30, .74), (-.24, 1.08, .74), (-.24, .95, .62)]), q.pts([(.10, 1.45, .52), (.24, 1.30, .74), (.24, 1.08, .74), (.24, .95, .62)])], 4)
    b.bag('corps', bag, angle=48)
    # algues sur l'étrave, les bordages et le poitrail
    veg = L.Kitbag()
    roots = [prow[1], prow[3]] + [top[i] for i in (3, 5, 7, 18, 20)]
    K.kelp(veg, 'varech', trunk, roots, .24, .034, 5, 5, normals=[(rnd.uniform(-1, 1), .2, -.4) for _ in roots])
    line = np.array([H.flanc(trunk, q(0, 1.20, 0)[1], z * q.Z, s_) + (s_ * .040, 0, 0) for s_ in (-1, 1) for z in (-.20, -.08, .06, .20, .33, .45)])
    K.kelp(veg, 'varech', trunk, line, .26, .036, 6, 5, lift=.030)
    K.kelp(veg, 'laitue', trunk, line + (0, .05, .03), .17, .044, 7, 4, lift=.034)
    chest = trunk.settle(np.array([q(x, 1.10 + .10 * abs(x) / .2, -.84 + .30 * abs(x) / .2) for x in np.linspace(-.20, .20, 9)]), .020)
    K.kelp(veg, 'varech', trunk, chest, .25, .032, 8, 5, lift=.016)
    b.bag('corps', veg, angle=60)
    # tête : licol de cordage, coquillages, balanes sur le chanfrein
    bag = L.Kitbag()
    rings, lines = H.bride(b, q, hd, head, bag, 'corde_bride', 'metal_fer', wide=.024, thick=.010, throat=True)
    H.renes(b, q, hd, bag, 'corde_bride', both, wide=.019, thick=.012)
    K.crust(bag, 'balane', head, hd.at(-.062, .066, .115), .036, 9, .0115, 5)
    K.crust(bag, 'balane', head, hd.at(.070, -.030, .200), .034, 9, .0115, 6)
    K.crust(bag, 'balane', both, b.neck + np.array([-.16, .14, -.12]), .085, 18, .0165, 7)
    K.starfish(bag, 'etoile', head, hd.at(.018, .10, .110), .036, 8, turn_=.4)
    o, out_, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    for s_ in (-1, 1):
        neck = [o + np.array([.16 * s_, .02, .02]), o + np.array([.14 * s_, .30 * rise, -.34 * out_]), o + np.array([.10 * s_, .60 * rise, -.66 * out_]), hd.at(.085 * s_, -.030, .06), hd.at(.086 * s_, -.045, .20)]
        plancton(bag, both, [neck], 6 + s_, gap=.010, wide=.046)
        plancton(bag, head, [hd.pts([(.066 * s_, .052, .262), (.060 * s_, .020, .33), (.052 * s_, .012, .42)])], 8 + s_, gap=.010, r=(.0010, .0026), wide=.013)
    b.bag('tete', bag, angle=48)
    # crinière et queue de varech
    bag, veg = L.Kitbag(), L.Kitbag()
    line = C.crete(b, q, hd, both, 26)
    C.criniere(b, bag, 'criniere', both, line, (.20, .30, .36, .30), .036, 2, both=.42, guide=C.derriere(hd), sway=.34, curl=.30, wave=.34)
    side = np.where(np.arange(24) % 3 == 0, 1, -1)
    at = line[np.linspace(1, 24, 24).astype(int)] + np.stack([side * .006, np.zeros(24), np.zeros(24)], 1)
    ok = np.arange(24) > 2
    K.kelp(veg, 'varech', both, at[ok], np.interp(np.arange(24), [0, 12, 23], [.22, .40, .34])[ok], .040, 3, 6, normals=np.stack([side * .9, np.full(24, .5), np.full(24, .25)], 1)[ok], lift=.018)
    K.kelp(veg, 'laitue', both, at[ok][::2] + (0, .004, 0), .20, .050, 4, 4, normals=np.stack([-side * .3 + side * 1.0, np.full(24, .6), np.full(24, .2)], 1)[ok][::2], lift=.024)
    C.toupet(b, hd, bag, 'criniere', head, .19, 14)
    b.bag('tete', bag, angle=60)
    b.bag('tete', veg, angle=60)
    bag = L.Kitbag()
    C.queue(b, q, bag, 'criniere', trunk, .90, .042, 34, puff=1.05, wave=1.8)
    C.queue(b, q, bag, 'varech', trunk, .98, .050, 16, seed=9, puff=1.20, wave=2.4, kinds=(0, 0), stump=False)
    b.bag('corps', bag, angle=60)
    C.fanons(b, q, dressed, 'criniere', .15, .20, 16, .022, front=.5)


# --- 36.4 à 36.6 : trois têtes (visages.py), sur un cheval bai sans harnais --------------------------

BAI = dict(base=(92, 56, 34), top=(68, 42, 28), under=(108, 70, 45), leg=(26, 22, 22), skull=(88, 54, 34), cheek=(100, 63, 41), muzzle=(44, 37, 37), ring=(54, 36, 27), mane=(26, 22, 21), blanc=(126, 121, 112), tips=.06)
NOIRS = At.Palette.of((22, 18, 18), (34, 28, 26), (50, 40, 36), (74, 59, 49), root=.6)


def nu(long=(.15, .22, .25, .20), wide=.036, rows=3, both=0.0, wave=.16, curl=.08, forelock=(.15, 16, .015)):
    """Rien que les crins : crinière (longueurs de la nuque au garrot), toupet (longueur, mèches, largeur), queue."""
    def after(b, q, dressed, hd, p, cut):
        head, trunk = dressed['tete'][0], dressed['corps'][0]
        whole = At.reunir(head, trunk, .03)
        line = C.crete(b, q, hd, whole, 36, .05, 1.0)
        bag = L.Kitbag()
        C.arete(bag, 'criniere', line)
        C.criniere(b, bag, 'criniere', whole, line, list(long), wide, rows, both=both, guide=C.derriere(hd), wave=wave, curl=curl)
        C.toupet(b, hd, bag, 'criniere', head, forelock[0], forelock[1], wide=forelock[2])
        b.bag('tete', bag, angle=60)
        bag = L.Kitbag()
        C.queue(b, q, bag, 'criniere', trunk)
        b.bag('corps', bag, angle=60)
    return after


def bai(face, white, after):
    return dict(visage=face, colors={**BAI, **white}, mane=NOIRS, after=after, ear_in=(92, 68, 56), ear_hair=(150, 118, 88))


MODELS = {
    '36.4': bai('selle', dict(liste=.50), nu()),
    '36.5': bai('arabe', dict(liste=1.0, forme='etoile'), nu((.18, .27, .31, .24), .032, 3, 0.0, .24, .20, (.19, 18, .013))),
    '36.6': bai('trait', dict(liste=.85, forme='large'), nu((.19, .29, .33, .26), .046, 3, .42, .22, .12, (.21, 20, .019))),
    '36.1': dict(visage='trait', colors=ROUAN, mane=GRISES, after=labours, bulk=1.12, chest=1.10, withers=.85, neck=1.24, arch=1.28, leg=1.24, hoof=1.12, head=1.05, ear=.90, muscle=1.10, double=1.7, hair=1.1, marks=rouan,
                 eye=((74, 44, 24), (32, 19, 13)), nose_pink=(140, 100, 94), hoof_dark=(58, 50, 44), hoof_light=(116, 102, 84), tris=dict(corps=4600, tete=5600)),
    '36.2': dict(visage='selle', colors=POMMELE, mane=CENDRES, after=raid, bulk=1.02, neck=1.06, arch=1.12, leg=1.06, hoof=1.02, head=1.0, muscle=1.06, eye=((96, 66, 36), (46, 28, 17)), peinture=guerre, tris=dict(corps=4800, tete=6200)),
    '36.3': dict(colors=ABYSSE, mane=ALGUES, after=naufrages, bulk=.98, neck=1.02, arch=1.08, leg=1.02, hoof=1.04, head=1.0, ribs=2.6, muscle=1.04, marks=noye, fur=dict(sleek=(.045, .120), deep=.66, tones=.14, strands=.30, relief=.55),
                 eye=((72, 156, 140), (20, 72, 74)), eye_mat='lueur_oeil', eye_dim=.60, ear_in=(46, 60, 52), ear_hair=(70, 84, 70), hoof_dark=(24, 30, 30), hoof_light=(72, 82, 72), rim=(10, 14, 15), nose=(24, 30, 30), tris=dict(corps=4600, tete=6000)),
}

if __name__ == '__main__':
    model = MODELS[sys.argv[3]]
    if 'peinture' in model:                                                                       # peinture qui dépend des cotes de la bête
        b_ = At.Bete('horse', sys.argv[2])
        model = {**model, 'marks': model['peinture'](b_, C.Cotes(b_), visages.visage(model['visage'])['oeil'])}
    C.cheval('horse', sys.argv[2], model).finish()
