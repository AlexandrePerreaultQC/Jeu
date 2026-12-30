"""Les poules des cours (135). À leur vraie taille, comme les boîtes de src/view/village_life.gd : pieds à l'origine, tête
vers -z, dos vers 0,34 m, crête vers 0,52 m. Pièces, chacune autour de son articulation : corps, tete (elle picore),
aile_d et aile_g (elles battent), patte_d et patte_g (elles marchent).
"""
import math

import numpy as np

import commun as C
import oiseau as O
from commun import At, F, K, L, M, R, T, vol
from oiseau import Cartes, Livree, bande, barres, simple, suite

COU = (0.0, 0.278, -0.074)
AILE = (0.082, 0.300, -0.060)
HANCHE = (0.045, 0.185, 0.020)

FORME = dict(                                                         # (z, y, demi-largeur, dessus, dessous)
    body=[(-.150, .262, .036, .044, .050), (-.115, .250, .074, .070, .082), (-.050, .245, .098, .084, .100), (.020, .252, .102, .086, .100), (.085, .268, .088, .080, .088), (.145, .296, .058, .062, .060), (.185, .325, .034, .042, .042)],
    neck=[((0, .272, -.070), .060), ((0, .318, -.108), .052), ((0, .372, -.140), .038), ((0, .412, -.158), .028)], head=(.430, -.168, (.0250, .0260, .0340)),
    beak=dict(at=(0, .427, -.198), way=(0, -.20, -1), long=.034, wide=.0165, deep=.0185, hook=.20), eye=(.0232, .4385, -.1800, .0062),
    wing=dict(P=[(.052, .286, -.112), (.088, .284, -.040), (.096, .284, .030), (.080, .292, .100)], high=[.030, .078, .080, .052], secondaries=(5, .185, .046), tertials=(4, .175, .058), primaries=(4, .16, .044), back=(.052, .285, .185), slope=.10, thick=.026, unit=.62, loose=.170, tris=360),
    tail=dict(n=12, long=.150, wide=.046, fan=.42, rise=.86, roof=.95, root=.022, cover=8, cover_long=.62, bow=.10, segs=5, unit=.7), rump=(.332, .152),
    leg=dict(hip=(.045, .185, .020), ankle=(.047, .118, .036), sole=(.047, 0, .010), r=.0082, toe=.050, back=.44, spread=.66, thigh=300, tris=420, nail=2.4, girth=.036))


# --- Livrées -------------------------------------------------------------------------------------------------------------------

def bruit(P, freq=16, seed=3):
    return np.clip(.5 + .9 * L.fbm(P, freq, 3, seed), 0, 1)


def camail(P):
    """1 sur les plumes du cou, 0 ailleurs."""
    return L.step(.300, .335, P[:, 1] - .35 * (P[:, 2] + .10)) * L.step(-.055, -.085, P[:, 2])


def cendres():
    coal, ash, dust, ember, rust = (34, 31, 30), (62, 57, 52), (92, 84, 74), (104, 50, 24), (74, 36, 21)

    def fond(q):
        P = q.P
        c = L.mix(coal, ash, L.step(.35, .85, bruit(P, 14)))
        c = L.mix(c, dust, L.step(.24, .19, P[:, 1]) * L.step(-.03, .05, P[:, 2]) * .75)
        breast = L.step(.30, .24, P[:, 1]) * L.step(-.08, -.125, P[:, 2])
        c = L.mix(c, rust, breast * L.step(.3, .7, bruit(P, 24, 5)) * .7)
        return L.mix(c, L.mix(rust, ember, bruit(P, 20, 8)), camail(P))
    body = simple(.74, 1.12, rim=((104, 96, 84), .78, .42), line=((20, 18, 18), .20, .5))
    hackle = simple(.80, 1.16, rim=((136, 78, 36), .70, .55), line=((22, 18, 17), .46, .92))
    motif = lambda q, g: np.where((camail(q.P) > .4)[:, None], hackle(q, g), body(q, g)) if np.any(q.P) else body(q, g)
    wing = simple(.76, 1.12, rim=((98, 90, 79), .80, .45))
    return dict(corps=Livree(fond, motif, [coal, ash, dust, rust]), cou=Livree(lambda q: L.mix(rust, ember, q.r), hackle, [rust, ember, (52, 38, 30)]), aile=Livree(lambda q: L.mix(coal, ash, bruit(q.P, 18)), wing, [coal, ash]),
                remiges=Cartes(((38, 35, 34), suite(wing, bande((92, 84, 73), .0, .22, .06, .4))), ((48, 44, 41), wing), ((58, 53, 48), wing)), rectrices=Cartes(((30, 28, 29), simple(.80, 1.14, rim=((70, 65, 60), .84, .5))), ((46, 40, 37), simple(.80, 1.14, rim=((96, 62, 38), .80, .6)))))


def doree():
    gold, honey, deep, black = (142, 88, 32), (164, 112, 50), (112, 62, 24), (26, 24, 25)

    def fond(q):
        P = q.P
        return L.mix(L.mix(gold, honey, bruit(P, 12)), deep, np.maximum(camail(P) * .55, L.step(.31, .35, P[:, 1]) * L.step(-.02, .05, P[:, 2]) * .5))
    lace = lambda a=.68, k=1.0: simple(.84, 1.10, rim=(black, a, k))                              # chaque plume cernée de noir
    neck = simple(.86, 1.12, rim=((178, 124, 54), .74, .6), line=(black, .42, .95))
    motif = lambda q, g: np.where((camail(q.P) > .4)[:, None], neck(q, g), lace()(q, g)) if np.any(q.P) else lace()(q, g)
    return dict(corps=Livree(fond, motif, [gold, honey, deep]), cou=Livree(lambda q: L.mix(gold, honey, q.r), neck, [gold, honey]), aile=Livree(lambda q: L.mix(gold, honey, bruit(q.P, 14)), lace(.66), [gold, honey]),
                remiges=Cartes(((132, 80, 30), lace(.80)), ((146, 92, 36), lace(.74)), ((156, 104, 46), lace(.70))), rectrices=Cartes(((36, 32, 30), simple(.82, 1.16, rim=((52, 60, 54), .74, .6))), ((128, 76, 28), lace(.62))))


def greves():
    pale, slate, sea, foam = (140, 136, 126), (54, 60, 66), (28, 54, 54), (150, 147, 138)

    def fond(q):
        P = q.P
        return L.mix(L.mix((122, 119, 111), pale, bruit(P, 14)), foam, camail(P) * .7)
    bars = suite(simple(.86, 1.08), barres(slate, 2.6, .50, .92, .15, .16))
    fine = suite(simple(.88, 1.10), barres(slate, 4.0, .46, .92, .1, .22))
    motif = lambda q, g: np.where((camail(q.P) > .4)[:, None], fine(q, g), bars(q, g)) if np.any(q.P) else bars(q, g)
    big = suite(simple(.88, 1.08), barres(slate, 5.0, .46, .92, .1, .20))
    green = simple(.70, 1.22, rim=((52, 84, 80), .76, .5))
    return dict(corps=Livree(fond, motif, [pale, foam]), cou=Livree(lambda q: L.mix(pale, foam, q.r), fine, [pale, foam]), aile=Livree(lambda q: L.mix((122, 119, 111), pale, bruit(q.P, 14)), bars, [pale, (122, 119, 111)]),
                remiges=Cartes((pale, big), ((132, 128, 118), big), (foam, big)), rectrices=Cartes((sea, green), ((34, 44, 52), suite(green, bande(foam, .88, 1.1, .03, .8)))))


# --- Chair : crête, barbillons, joue --------------------------------------------------------------------------------------------------

def chair(red, dark, grain=520, seed=4):
    red, dark = np.asarray(red, F), np.asarray(dark, F)

    def paint(t):
        d, _, k = L.cells(t.P, grain, seed)
        n = L.fbm(t.P, 90, 3, seed)
        c = L.mix(dark, red, np.clip(.62 + .5 * n - .35 * L.step(.15, .5, d), 0, 1))
        return c * (.92 + .14 * k)[:, None], (.00028 * L.step(.5, .1, d)).astype(F)
    return paint


def crete(b, p, g):
    """Crête et barbillons d'un seul tenant de chair ; dents : (place 0 à 1, hauteur, penchant)."""
    hy, hz, r = g['head']
    f = vol((-.034, .034), (.360, .535), (-.232, -.085), .0013)
    y0 = hy + r[1] * .86
    base = [(0, hy + r[1] * .52, hz - r[2] * .92), (0, y0 + .002, hz - r[2] * .42), (0, y0 + .003, hz + r[2] * .30), (0, y0 - .004, hz + r[2] * .98)]
    line = L.spline(base, 21)
    c = p['crete']
    f.path(base, [.0058, .0072, .0070, .0044], .004, 24, flat=((1, 0, 0), .60))
    for at, high, lean in c['dents']:
        o = line[int(round(at * 20))]
        d = L.unit([0, 1.0, lean])
        e = o + d * high
        f.path([o, o * .45 + e * .55, e], [.0088, .0066, .0022], .0045, 14, flat=((1, 0, 0), .46))
    if c.get('coupe'):                                                                             # une dent mordue
        f.ell(line[int(c['coupe'][0] * 20)] + np.array([0, c['coupe'][1], 0]), (.02, .0085, .0070), .001, None, 'cut')
    lx, ly, lz = c.get('lobe', (.0036, .0100, .0085))
    f.ell((r[0] * .92, hy - .007, hz + .012), (lx, ly, lz), .004, both=True)
    wx, wy, wz = c.get('barbillon', (.0050, .0190, .0105))
    f.path([(0, hy - r[1] * .55, hz - r[2] * .82), (0, hy - r[1] * .95, hz - r[2] * .70)], [.0085, .0070], .004, 8)
    f.path([(.0060, hy - r[1] * .75, hz - r[2] * .80), (.0080, hy - r[1] * .90 - wy * .8, hz - r[2] * .84), (.0085, hy - r[1] * .95 - wy * 1.7, hz - r[2] * .76)], [wz * .55, wz * .95, wz * .62], .004, 16, flat=((1, 0, 0), .50), both=True)
    f.push(lambda P, n: .0007 * L.fbm(P, 120, 2, 7))
    ob = f.object('crete', 'crete', c.get('tris', 720), keep_largest=False)
    b.put('tete', ob, chair(*c['colors']), 1.3)


# --- Atours ----------------------------------------------------------------------------------------------------------------------------

def anneau(b, big, neck, g, p):
    """Un anneau de fer rouillé à la patte, et trois plumes de guingois."""
    b.swatches['metal_fer'] = T.Swatch(C.metal((40, 36, 34), (96, 86, 76), (112, 58, 30), .62, 5), .07, .06, 1.1, wrap=True, lie='across')
    bag = L.Kitbag()
    leg = g['leg']
    ankle, sole = np.array(leg['ankle'], float), np.array(leg['sole'], float)
    ax = L.unit(ankle - sole)
    u = L.unit(np.cross(ax, [0, 0, 1.0]))
    w = np.cross(ax, u)
    a = np.arange(14) / 14 * math.tau
    c = sole * .52 + ankle * .48
    K.closed_tube(bag, 'metal_fer', c + leg['r'] * 1.45 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), .0030, 6, ax)
    e = c + u * leg['r'] * 2.2 - ax * .004
    K.closed_tube(bag, 'metal_fer', e + .0062 * (np.cos(a)[:, None] * u - np.sin(a)[:, None] * ax), .0018, 5, w)
    b.bag('patte_d', bag, angle=50)


def noeud(b, big, neck, g, p):
    """Un ruban rouge noué au cou, et son grelot de laiton."""
    wide = .013
    b.swatches['ruban'] = T.Swatch(C.bande(lambda t: ((L.mix((84, 18, 18), (122, 32, 28), .5 + .5 * np.sin(t.V * 2400)) * (1 - .45 * L.step(wide * .34, wide * .42, np.abs(t.V)) + .55 * L.step(wide * .34, wide * .40, np.abs(t.V)) * L.step(wide * .48, wide * .42, np.abs(t.V)))[:, None]), np.zeros(len(t), F)), wide), .10, wide, 1.6, wrap=True, lie='across')
    b.swatches['metal_laiton'] = T.Swatch(C.metal(*C.LAITON), .10, .08, 1.2, wrap=True, lie='across')
    tilt = (0, .74, -.60)
    P, out = R.tour([neck[1]], (0, .372, -.140), tilt, (0, -.60, -.74), 32, .0012, reach=.12, smooth=2)
    bag = L.Kitbag()
    R.cercle(bag, 'ruban', P, out, L.unit(tilt), wide, .0022, .3)
    f = P[0] + out[0] * .003
    way = L.unit(out[0])
    side = np.array([1.0, 0, 0])
    down = L.unit(np.cross(side, way))
    down = down if down[1] < 0 else -down
    for k in (1, -1):                                                                             # deux coques, deux pans
        loop = [f, f + side * k * .016 - down * .008 + way * .008, f + side * k * .027 + down * .001 + way * .007, f + side * k * .015 + down * .008 + way * .004, f + way * .002]
        C.ruban(bag, 'ruban', L.spline(loop, 14), way + down * .25, wide * .80, .0012)
        C.ruban(bag, 'ruban', L.spline([f + way * .002, f + side * k * .009 + down * .016 + way * .007, f + side * k * .015 + down * .036 + way * .006], 8), way, wide * .78, .0012, ends=(.6, 1, 1.05))
    K.ball(bag, 'ruban', f + way * .004, .0058, way, 5, 8)
    C.clochette(bag, 'metal_laiton', f + way * .009 + down * .012, down * .95 + way * .18, .017, .0155, 12, clapper='metal_laiton')
    b.bag('tete', bag, angle=45)


def huppe(b, neck, g, p, livree, guide):
    """Une huppe ronde de longues plumes qui retombent."""
    hy, hz, r = g['head']
    top = np.array([0, hy + r[1] * .95, hz + .014])
    f = vol((-.045, .045), (hy - .005, hy + .075), (hz - .040, hz + .062), .0022)
    f.ell(top + (0, .012, 0), (.026, .024, .031), .004)
    f.ell(top + (0, .000, .016), (.022, .020, .022), .008)
    way = C.pelage.Reperes()
    for a in np.linspace(-math.pi, math.pi, 13)[:-1]:
        d = np.array([math.sin(a), 0, math.cos(a)])
        way.ligne([top + (0, .036, 0) + d * .003, top + (0, .024, 0) + d * .024, top + (0, -.004, 0) + d * .034], [.022, .028, .030], .03, both=False)
    dressed = O.emplumer(b, 'huppe', 'tete', f, way, livree, 420, seed=21, plum=dict(long=1.5, wide=.55, space=.40, lift=.12, point=.4), deep=.55)
    O.bordures(b, 'huppe_a', 'tete', dressed, way, livree, .0105, lambda q, n: L.step(-.1, .2, n[:, 1]), long=1.35, wide=.42, lift=.16, segs=3, point=.5, seed=22, mat='plume_cou')
    O.bordures(b, 'huppe_b', 'tete', dressed, way, livree, .0095, lambda q, n: L.step(.35, .0, n[:, 1]) * L.step(-.9, -.4, n[:, 1]), long=1.45, wide=.42, lift=.10, segs=3, point=.5, seed=23, mat='plume_cou')


def cordelette(b, big, neck, g, p):
    """Une cordelette de chanvre, trois coquilles et un os percé."""
    import e134_mouton as S
    b.swatches['coquille'] = T.Swatch(S.coquille((156, 134, 116), (120, 68, 52), 9), .04, .04, 1.6, unit=True)
    b.swatches['corde'] = T.Swatch(M.fibre_tile((92, 72, 46), (142, 116, 78)) if hasattr(M, 'fibre_tile') else (lambda t: (L.mix((88, 68, 44), (138, 112, 74), np.clip(.5 + .5 * np.sin(t.S * 1500 + t.V * 900), 0, 1)), np.zeros(len(t), F))), .06, .02, 1.4, wrap=True)
    b.recipes['osselet'] = lambda t: M.ivory(t, (112, 94, 68), (150, 136, 110), 3) if hasattr(M, 'ivory') else (np.tile(np.array((146, 132, 106), F), (len(t), 1)), np.zeros(len(t), F))
    tilt = (0, .74, -.60)
    P, out = R.tour([neck[1]], (0, .368, -.138), tilt, (0, -.60, -.74), 30, .0024, reach=.12, smooth=2)
    bag = L.Kitbag()
    K.closed_tube(bag, 'corde', P, .0030, 6, L.unit(tilt))
    way = L.unit(out[0])
    for k, i, size in ((0, 0, .026), (1, 3, .020), (-1, -3, .020)):
        d = L.unit(np.array([0, -1.0, -.18]) + out[i] * .12)
        S.petoncle(bag, 'coquille', P[i] + out[i] * .003 + d * .003, d, L.unit(out[i] + np.array([0, .10, 0])), size, ribs=6)
    b.bag('tete', bag, angle=45)


def chausses(b, g, p, look):
    """Des plumes le long des tarses, jusque sur les doigts."""
    leg = g['leg']
    for k, side in ((1, 'd'), (-1, 'g')):
        m = np.array([k, 1, 1])
        ankle, sole = np.array(leg['ankle'], float) * m, np.array(leg['sole'], float) * m
        bag = L.Kitbag()
        for row, (turn, n) in enumerate(((.35, 6), (1.0, 6), (1.65, 5))):                          # trois rangs, vers le dehors
            out = np.array([k * math.sin(turn), 0, math.cos(turn) * -1.0 + .55])
            for i in range(n):
                q = i / (n - 1)
                foot = ankle * (1 - q) + sole * q + np.array([0, .016 * (1 - q) + .010, 0]) + L.unit(out) * leg['r'] * .8
                d = L.unit(np.array([k * (.55 + .25 * row), -1.0 + .75 * q, .28 - .5 * q + .2 * row]))
                C.penne(bag, 'plume', foot, d, L.unit(out + np.array([0, .4, 0])), .034 + .016 * q, .017, tone=(i + row) % len(p['livree']['corps'].palette), bow=.16, fold=.12, n=4, point=.15, bare=.04)
        b.bag('patte_' + side, bag, angle=70)


# --- Les trois poules ---------------------------------------------------------------------------------------------------------------------

POULES = {
    1: dict(titre='La poule des cendres', texte='poule charbon au camail de braise, un peu déplumée, anneau de fer à la patte', livree=cendres(),
            crete=dict(dents=[(.10, .016, -.25), (.28, .030, -.05), (.47, .026, .10), (.66, .034, .20), (.86, .020, .45)], coupe=(.47, .026), colors=((92, 30, 25), (58, 20, 19)), barbillon=(.005, .0200, .0100)),
            bec=((74, 66, 58), (44, 39, 37)), oeil=((166, 88, 26), (118, 50, 16), .42), joue=(88, 32, 27), patte=dict(colors=((86, 80, 74), (50, 46, 44)), claw=(58, 52, 48)),
            queue=lambda i, q: i % 3 == 1, sans=(3, 9), epis=1.0, atours=anneau),
    2: dict(titre="La poule dentelée d'or", texte='poule huppée aux plumes dorées cernées de noir, ruban rouge et grelot de laiton', livree=doree(),
            crete=dict(dents=[(.06, .010, -.2), (.22, .014, .0)], colors=((108, 28, 24), (70, 18, 19)), lobe=(.0044, .0125, .0100), barbillon=(.005, .0150, .0092)),
            bec=((118, 112, 104), (72, 70, 70)), oeil=((158, 74, 24), (106, 42, 16), .44), joue=(104, 34, 28), patte=dict(colors=((86, 94, 104), (50, 56, 66)), claw=(92, 88, 84)),
            queue=lambda i, q: 1 if abs(q) < .75 else 0, huppe=True, atours=noeud, forme=dict(tail=dict(n=14, long=.165, fan=.50, rise=.80))),
    3: dict(titre='La poule des grèves', texte="poule barrée blanc et ardoise, queue vert de mer, pattes emplumées, cordelette à coquillages", livree=greves(),
            crete=dict(dents=[(.06, .011, -.2), (.18, .015, 0), (.32, .014, 0), (.46, .016, .1), (.60, .014, .1), (.74, .015, .3), (.90, .012, .8)], colors=((122, 44, 34), (82, 28, 25)), barbillon=(.005, .0165, .0100)),
            bec=((150, 118, 62), (112, 80, 42)), oeil=((158, 84, 28), (110, 50, 18), .44), joue=(116, 44, 35), patte=dict(colors=((138, 112, 74), (92, 70, 46)), claw=(118, 104, 86)),
            queue=lambda i, q: 1 if abs(q) > .8 else 0, chausses=True, atours=cordelette, forme=dict(tail=dict(long=.158, bow=.16))),
}


def assise(p):
    def join(a, b):
        out = dict(a)
        for k, v in b.items():
            out[k] = join(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
        return out
    return join(FORME, p.get('forme', {}))


def sens(g):
    """Le sens des plumes : du bec vers la queue, plus longues sur le cou et les reins."""
    r = C.pelage.Reperes()
    hy, hz, _ = g['head']
    r.ligne([(0, hy - .004, hz - .034), (0, hy + .028, hz), (0, .385, -.118), (0, .335, -.050)], [.0060, .0085, .0230, .0320], .030)
    r.ligne([(.016, hy, hz - .030), (.027, hy, hz + .004), (.038, .372, -.134), (.066, .300, -.082)], [.0055, .0085, .0230, .0320], .030)
    r.ligne([(0, hy - .022, hz - .020), (0, .385, -.172), (0, .330, -.158), (0, .262, -.168)], [.0060, .0150, .0230, .0250], .030)
    B = np.array(g['body'], float)[1:]
    n = len(B)
    for ys, xs, ln in ((B[:, 1] + B[:, 3], 0, (.030, .038)), (B[:, 1] - B[:, 4], 0, (.025, .032)), (B[:, 1], 1, (.027, .034))):
        r.ligne([(w * xs, y, z) for y, w, z in zip(ys, B[:, 2], B[:, 0])], np.linspace(*ln, n), .055)
    return r


def volumes(g):
    """Le corps, puis le cou et la tête : deux pièces, dont l'encolure de l'une rentre dans l'autre."""
    f = vol((-.125, .125), (.120, .400), (-.222, .235), .0032)
    B = np.array(g['body'], float)
    f.loft([(0, y, z) for z, y, *_ in B], B[:, 2], B[:, 3], B[:, 4], .012, 40)
    for q, r in g['neck'][:2]:
        f.ell(q, (r * .92,) * 3, .030)
    f.path([(0, .310, .125), (0, .345, .165)], [.050, .030], .030, 10)                              # le croupion porte la queue
    h = vol((-.080, .080), (.200, .470), (-.215, .010), .0026)
    h.path([q for q, _ in g['neck']], [r for _, r in g['neck']], .010, 26)
    hy, hz, r = g['head']
    h.ell((0, hy, hz), r, .014)
    ex, ey, ez, er = g['eye']
    h.ell((ex * .90, ey, ez), (er * .9, er * 1.4, er * 1.6), .004, both=True)
    h.ell((ex + er * .15, ey, ez), (er * .98,) * 3, .0015, None, 'cut', both=True)
    bk = g['beak']
    at, d = np.array(bk['at'], float), L.unit(bk['way'])
    h.path([at - d * .022, at + d * .001], [bk['deep'] * .66, bk['deep'] * .52], .008, 10)
    return f, h


def poule(folder, name, k, element):
    p = POULES[k]
    g = assise(p)
    own = p['livree']
    b = C.Modele(folder, name, {'corps': (0, 0, 0), 'tete': COU, 'aile_d': AILE, 'aile_g': np.array(AILE) * [-1, 1, 1], 'patte_d': HANCHE, 'patte_g': np.array(HANCHE) * [-1, 1, 1]}, .10)
    guide, (trunk, top) = sens(g), volumes(g)
    b.swatches['remige'] = own['remiges'].carte(.12, .042, res=1.5, barb=.0013)
    b.swatches['rectrice'] = own['rectrices'].carte(.15, .046, res=1.5, barb=.0013)
    b.swatches['plume'] = own['corps'].carte(.040, .030, res=1.4, barb=.0011)
    b.swatches['plume_cou'] = own['cou'].carte(.040, .014, res=1.4, barb=.0010, quill=.25)
    look = dict(barb=.0011, deep=p.get('creux', .60), tones=.12, down=.010)
    big = O.emplumer(b, 'corps', 'corps', trunk, guide, own['corps'], 1500, plum=dict(soft=.012, lift=.085), **look)                       # entier sous le cou : il se découvre quand elle picore
    hy, hz, r = g['head']
    red = np.asarray(p['joue'], F)

    def face(t, c, h):                                                                              # la joue nue, rouge, autour de l'œil et du bec
        P = t.P
        ex, ey, ez, er = g['eye']
        m = np.maximum(C.near(P, (ex, ey - .003, ez - .001), (.016, .0125, .0170), .35, True), L.step(.016, .008, np.linalg.norm(P - np.array(g['beak']['at'], F), axis=1)))
        n = L.fbm(P, 150, 3, 4)
        d, _, _ = L.cells(P, 620, 2)
        skin = red * (.86 + .30 * n - .22 * L.step(.2, .5, d))[:, None]
        return L.mix(c, skin, m), h * (1 - m)
    neck = O.emplumer(b, 'cou', 'tete', top, guide, own['corps'], 900, seed=4, skin=face, dense=lambda q: 1.0 + .8 * L.step(.395, .415, q[:, 1]), thin=lambda q: 1 - .5 * L.step(.385, .410, q[:, 1]), plum=dict(soft=.012, lift=.080, point=.3), cache=lambda v: trunk.value(v) < -.012, **look)
    both = At.reunir(top, trunk, .016)
    for i, (y0, y1, gap, ln) in enumerate(((.352, .372, .0125, 1.20), (.318, .340, .0135, 1.30), (.286, .306, .0150, 1.25))):   # le camail tombe sur les épaules, en trois rangs
        O.bordures(b, 'camail%d' % i, 'tete', neck, guide, own['cou'], gap, lambda q, n, a=y0, c=y1: C.band(q[:, 1] - .30 * (q[:, 2] + .12), a, c, .006) * L.step(-.050, -.070, q[:, 2]), long=ln, wide=.46, lift=.045 + .05 * p.get('epis', 0), segs=3, point=.55, seed=6 + i, mat='plume_cou', field=both)
    if p.get('epis'):
        O.bordures(b, 'epis', 'corps', big, guide, own['corps'], .030, lambda q, n: L.step(-.2, -.6, n[:, 1]) * .8 + L.step(.09, .13, q[:, 2]) * .8, long=1.35, lift=.16, wide=.62, segs=3, point=.3, seed=17)
    O.bordures(b, 'reins', 'corps', big, guide, own['corps'], .0165, lambda q, n: L.step(.085, .110, q[:, 2]) * L.step(-.25, .10, n[:, 1]), long=1.45, lift=.05, wide=.52, segs=3, point=.45, seed=18)
    crete(b, p, g)
    bk = dict(g['beak'])
    O.bec(b, 'tete', bk.pop('at'), bk.pop('way'), (0, 1, 0), bk.pop('long'), bk.pop('wide'), bk.pop('deep'), colors=p['bec'], tris=240, name='bec', **bk)
    ex, ey, ez, er = g['eye']
    O.oeil(b, 'tete', [((s * ex, ey, ez), (s, .05, -.30)) for s in (1, -1)], er, O.iris(*p['oeil']), lid=tuple(int(v * .8) for v in p['joue']))
    tail = {**g['tail'], 'tones': p['queue']}
    if p.get('sans'):                                                                              # il manque des plumes à la queue
        tail['sans'] = p['sans']
    O.queue(b, 'corps', g['rump'], tail)
    tone = lambda kind, i, q: {'p': 0, 's': 1, 't': 2}[kind]
    for s, piece in ((1, 'aile_d'), (-1, 'aile_g')):
        O.aile_pliee(b, piece, s, g['wing']['P'], {'tones': tone, 'look': dict(deep=.60, barb=.0011), **g['wing']}, own['aile'], .030, big[1], prefix=piece)
    leg = {**g['leg'], **p['patte']}
    for s, side in ((1, 'd'), (-1, 'g')):
        m = np.array([s, 1, 1])
        way = C.pelage.Reperes()
        hip, ankle, w = np.array(leg['hip'], float) * m, np.array(leg['ankle'], float) * m, leg['girth']
        for dx, dz in ((w, 0), (-w, 0), (0, w), (0, -w)):
            way.ligne([hip + (dx, .03, dz), ankle + (dx * .3, .004, dz * .3)], [.024, .016], .04, both=False)
        O.patte(b, 'patte_' + side, hip, ankle, np.array(leg['sole'], float) * m, leg, side, (way, own['corps'], w))
    if p.get('huppe'):
        huppe(b, neck, g, p, own['corps'], guide)
    if p.get('chausses'):
        chausses(b, g, p, look)
    p['atours'](b, big, neck, g, p)
    b.finish(512 if C.DRAFT else 1024)
    C.fiche(b, p['titre'], p['texte'], poses(g), element=element, taille=1.0, tete=[0, hy, hz, .055])
    return b


def poses(g):
    """Au repos, en marche, bec au sol, ailes levées, et couvant (les pattes rentrées)."""
    I, cou, hip = np.eye(3), np.array(COU), np.array(HANCHE)
    wing = lambda s: np.array(AILE) * [s, 1, 1]
    flip = lambda s: np.array(HANCHE) * [s, 1, 1]

    def pose(lean=0.0, head=0.0, down=0.0, steps=(0.0, 0.0), wings=0.0, sit=False, push=0.0):
        B = C.tourner((1, 0, 0), lean)
        pivot = np.array([0, hip[1], hip[2]])
        at = lambda q: B @ (np.asarray(q, float) - pivot) + pivot + np.array([0, down, 0])
        out = {'corps': (B, at((0, 0, 0))), 'tete': (B @ C.tourner((1, 0, 0), head), at(cou) + np.array([0, 0, push]))}
        for s, side, step in ((1, 'd', steps[0]), (-1, 'g', steps[1])):
            out['aile_' + side] = (B @ C.tourner((0, 0, 1), s * wings) @ C.tourner((1, 0, 0), wings * .35), at(wing(s)))
            if not sit:
                out['patte_' + side] = (C.tourner((1, 0, 0), step), flip(s) + np.array([0, down, 0]))
        return out
    return {'repos': pose(), 'marche': pose(lean=.03, head=.10, steps=(.42, -.38), push=-.008), 'picore': pose(lean=-.55, head=-1.22, down=-.004), 'cherche': pose(lean=-.36, head=-.62), 'ailes': pose(lean=.22, head=-.10, wings=1.15), 'couve': pose(down=-.128, lean=.03, sit=True)}
