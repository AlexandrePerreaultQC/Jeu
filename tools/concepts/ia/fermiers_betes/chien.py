"""Un chien de cour aux huit pièces d'animal_view.gd, dans l'encombrement de la boîte du jeu (village_life.gd) : la forme,
le sens du poil, la peau nue. Les robes et les parures sont dans e135_poules_chiens.py.

Un réglage p (dictionnaire) dit tout du chien : oreilles, museau, gueule, longueurs du poil, queue, couleurs.
"""
import math

import numpy as np

import commun as C
from commun import At, F, L, T, band, near, pelage, vol, wander
import copie
import pattes
import tetes

C.SHAPES['dog'] = copie.DOG                                         # la taille de la boîte du jeu, en forme d'animal_view.gd

EYE, EYE_R, GAZE = (.0372, .0150, .0668), .0150, (.52, .03, .85)
HINGE = (-.046, .020)                                               # charnière de la mâchoire (y, f)
BARE = (.018, .030)
TRIS = {'corps': 5600, 'tete': 7000, 'avant': 760, 'avant_bas': 560, 'avant_pied': 860, 'arriere': 900, 'arriere_bas': 560, 'arriere_pied': 860}
SMOOTH = ('avant_pied', 'arriere_pied')
TAIL = [(0, .545, .335), (0, .570, .440), (0, .640, .530), (0, .735, .580)]


def body(x, y, z):
    """Un point du corps du loup, ramené au chien."""
    return (x * .94, y * .74, z * .743)


# --- Sculpture -----------------------------------------------------------------------------------------------------------

def tronc(p):
    f = vol((-.24, .24), (.20, .90), (-.56, .74), .0046)
    b, d = p.get('bulk', 1.0), p.get('depth', 1.0)
    zs = [(-.370, .490), (-.300, .492), (-.165, .480), (0, .490), (.135, .505), (.250, .512), (.340, .508)]
    f.loft([(0, y, z) for z, y in zs], np.array([.062, .096, .110, .101, .085, .085, .056]) * b, np.array([.080, .128, .122, .106, .094, .098, .072]) * b,
           np.array([.100, .150, .158, .130, .092, .080, .056]) * b * d, .02, 40)
    f.ell((.078, .525, -.268), (.044, .108, .074), .04, (.22, 0, .10), both=True)              # épaule
    f.ell((.070, .530, .250), (.050, .084, .096), .04, (-.25, 0, .06), both=True)              # croupe
    f.ell((0, .465, -.350), (.070, .098, .068), .04)                                           # poitrail
    f.ell((0, .612, -.245), (.036, .036, .090), .03)                                           # garrot
    f.path([(0, .606, -.15), (0, .598, 0), (0, .600, .15), (0, .606, .25)], [.024, .019, .019, .023], .028)
    if p.get('ribs', 0):
        for k in range(5):                                                                     # un chien maigre
            z = -.150 + k * .038
            f.stroke([(.075, .580, z - .014), (.112, .510, z), (.098, .405, z + .014)], .015, .0030 * p['ribs'], 0, .6, 14, both=True)
        f.stroke([(.095, .540, .080), (.085, .470, .120), (.050, .440, .150)], .024, .006 * p['ribs'], 0, .7, 14, both=True)
    f.loft(p.get('tail', TAIL), p.get('tail_r', [.033, .026, .021, .010]), p.get('tail_r', [.033, .026, .021, .010]), None, .035, 32, up=(0, .5, -.9))
    return f


def machoire(jaw):
    """La mâchoire du bas tourne autour de sa charnière : fn(x, y, f) -> point."""
    c, s = math.cos(jaw), math.sin(jaw)

    def low(x, y, q):
        dy, dq = y - HINGE[0], q - HINGE[1]
        return (x, HINGE[0] + dy * c - dq * s, HINGE[1] + dy * s + dq * c)
    return low


def oreille(hd, side, kind, p):
    """Rend (points, demi-largeurs, dehors, creux) d'une oreille : « pend », « plie » (dressée, bout cassé), « rat » (déchirée)."""
    k = side
    ln, wd, away = p.get('ear', 1.0), p.get('ear_wide', 1.0), p.get('ear_out', 0.0)
    if kind == 'pend':
        foot = np.array([.046 * k, .040, -.016])
        P = [foot, np.array([(.070 + away * .6) * k, .040, -.010]), np.array([(.086 + away) * k, .012 - .010 * ln, -.002]), np.array([(.089 + away) * k, -.028 * ln, .006]), np.array([(.082 + away) * k, -.064 * ln, .014]), np.array([(.072 + away) * k, -.088 * ln, .018])]
        return P, np.array([.020, .028, .036, .037, .029, .010]) * wd, np.array([.90 * k, .42, .12])
    foot = np.array([.043 * k, .038, -.022])
    if kind == 'plie':
        P = [foot, np.array([.058 * k, .072, -.026]), np.array([.072 * k, .098, -.020]), np.array([.088 * k, .098, .004]), np.array([.096 * k, .074, .024]), np.array([.098 * k, .050, .034])]
        return P, np.array([.030, .032, .028, .026, .019, .005]) * wd, np.array([.45 * k, .15, 1.0])
    P = [foot, np.array([.056 * k, .064, -.026]), np.array([.066 * k, .084, -.030]), np.array([.070 * k, .094, -.030])]
    return P, np.array([.030, .031, .026, .014]) * wd, np.array([.45 * k, .0, 1.0])


def tete(p):
    """Cou et tête ; rend volume, repère, ligne des lèvres, mâchoire, langue."""
    s = p.get('head', 1.0)
    f = vol((-.22, .22), (.38, .94), (-.86, -.16), .0036)
    hd = At.Tete(f, p.get('at', (0, .700, -.488)), p.get('pitch', -.10), s)
    nk = p.get('neck', 1.0)
    back = hd.at(0, .004, -.022)
    base, deep = np.array([0, .575, -.300]), np.array([0, .535, -.230])
    f.loft([back, back * .55 + base * .45 + [0, .008, 0], base, deep], np.array([.060, .070, .088, .076]) * nk, np.array([.056, .064, .076, .068]) * nk, np.array([.066, .090, .108, .086]) * nk, .02, 30)
    ml, mw, md = p.get('long', 1.0), p.get('muzzle', 1.0), p.get('flews', 1.0)                 # longueur, largeur, babines
    g = lambda q: .050 + (q - .050) * ml
    hd.ell((0, .004, -.012), (.0660, .0580, .0800), .02)
    hd.ell((0, .028, .032), (.0480, .0310, .0520), .02)                                        # front : un vrai stop
    hd.ell((.0460, -.0100, .0380), (.0300, .0330, .0520), .018, both=True)                     # pommettes
    hd.ell((.0430, -.0440, .0060), (.0330, .0400, .0500), .02, both=True)
    hd.loft([(0, -.012, g(.054)), (0, -.0190, g(.100)), (0, -.0205, g(.145)), (0, -.0205, g(.178))], np.array([.0460, .0385, .0345, .0300]) * mw, [.0320, .0275, .0255, .0225], [.0340, .0320, .0300, .0230], .013)
    hd.path([(0, .010, g(.066)), (0, .0035, g(.115)), (0, .0010, g(.168))], [.0165, .0150, .0140], .012)
    hd.ell((.0330, .0350, .0560), (.0220, .0100, .0250), .012, (.10, .25, -.12), both=True)    # arcades
    hd.stroke([(0, .060, .010), (0, .046, .042), (0, .026, .070)], .010, .0034, 0, .6)
    hd.ell((.0300 * mw, -.0370 * md, g(.120)), (.0155, .0190 * md, .0480), .010, (0, .10, 0), both=True)    # babines
    hd.ell((.0215 * mw, -.0320, g(.164)), (.0140, .0155, .0230), .009, both=True)
    jaw = p.get('jaw', 0.0)
    low = machoire(jaw)
    if jaw:
        hd.ell(low(0, -.050, .050), (.038, .022, .034), .012)
        hd.path([(0, -.038, g(.180)), (0, -.041, .115), (0, -.044, .058)], [.0165, .0205, .0215], .004, 16, 'cut', ((0, 1, 0), .60))
    hd.loft([low(0, -.060, .032), low(0, -.062, g(.090)), low(0, -.057, g(.135)), low(0, -.0535, g(.160))], np.array([.0370, .0290, .0240, .0175]) * mw, [.018, .014, .011, .010], [.0290, .0220, .0165, .0120], .008, 20)
    z = g(.186)
    hd.ell((0, -.0040, z), (.0205, .0168, .0145), .008)                                        # truffe
    hd.ell((.0118, -.0055, z + .0105), (.0056, .0050, .0085), .002, (0, -.5, 0), 'cut', both=True)
    hd.stroke([(.0145, -.0085, z + .009), (.0198, -.0105, z)], .0030, .0032, both=True)
    hd.stroke([(0, .004, z + .014), (0, -.015, z + .012), (0, -.032, z + .005)], .0028, .0030, 0, .3)
    ears = []
    for side, kind in zip((1, -1), p.get('ears', ('pend', 'pend'))):
        P, W, out = oreille(hd, side, kind, p)
        n = len(P)
        thick = np.linspace(.0085, .0055, n)
        hd.loft(P, W, thick, thick, .012, 30, up=out)
        if kind != 'pend':
            o = L.unit(out)
            hd.loft([P[0] * .8 + P[1] * .2 + o * .011, P[1] + o * .011, P[2] + o * .010], [.018, .021, .015], [.014, .012, .008], [.0085, .0085, .0060], .003, 20, 'cut', up=out)
        if kind == 'rat':                                                                      # bouts arrachés
            tip, foot = P[-1], P[0]
            for dx, dy, r in ((.018, -.004, .011), (-.014, -.002, .009), (.002, .006, .007)):
                hd.ell(tip + np.array([dx * side, dy, 0]), (r, r * 1.2, .03), .002, (0, 0, .4 * side), 'cut')
        ears.append((P, W, out, kind))
    if jaw:
        lips = None
    else:
        hd.loft([(0, -.047, .050), (0, -.046, g(.095)), (0, -.0430, g(.140)), (0, -.041, g(.172))], np.array([.0390, .0325, .0280, .0205]) * mw, .014, .014, .008)
        half = [(0, -.0395, z + .003), (.0165 * mw, -.0415, z - .008), (.0295 * mw, -.0480 * md, g(.140)), (.0365 * mw, -.0530 * md, g(.104)), (.0400, -.0520, .078)]
        lips = [f.line(hd.pts([(k * x, y, q) for x, y, q in half]), 26) for k in (-1, 1)]
        for q in lips:
            f.stroke(q, .0044, .0044, .0012, .6)
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.10, p.get('open', .86), p.get('slant', .10), .0046, .010)
    return f, hd, lips, low, ears, g


# --- Sens du poil ----------------------------------------------------------------------------------------------------------

def sens(b, hd, ears, g_, p):
    """Lignes du poil. Longueurs (m) : hair (corps), face, ruff (cou, poitrail), beard, brow, fringe (oreilles), feather
    (franges des pattes), plume (queue), sock (bas des pattes)."""
    g, at, x = pelage.Reperes(), hd.pts, b.x
    k, face, ruff = p.get('hair', .036), p.get('face', .0085), p.get('ruff', .050)
    beard, brow, fringe = p.get('beard', .016), p.get('brow', .010), p.get('fringe', .012)
    feather, plume, sock = p.get('feather', .024), p.get('plume', .050), p.get('sock', .012)
    top = p.get('crown', face * 1.6)
    g.ligne(at([(0, .008, g_(.178)), (0, .014, g_(.110)), (0, .044, .060), (0, .062, 0), (0, .046, -.070)]), [face * .8, face, max(face * 1.4, top * .6), top, (top + ruff) / 2], .042)
    g.ligne(at([(.026, -.022, g_(.176)), (.037, -.022, g_(.115)), (.052, -.016, .055)]), [face * .8, max(face, beard * .45), max(face * 1.5, top * .7)], .034)
    g.ligne(at([(.022, .040, .078), (.036, .048, .066), (.050, .040, .040)]), [brow, brow, brow * .8], .022, lean=(.25, -.1, .3))
    g.ligne(at([(.060, -.028, .034), (.076, -.048, -.018), (.084, -.080, -.062)]), [max(.016, top), ruff * .75, ruff], .040, lean=(.25, -.15, 0))
    g.ligne(at([(.020, -.052, g_(.150)), (.026, -.066, g_(.095)), (.030, -.082, .030)]), [beard, beard, max(beard, ruff * .6)], .034, lean=(.1, -.7, .2))
    for P, W, out, kind in ears:
        if P[0][0] < 0:
            continue
        n = len(P)
        ln = np.interp(np.linspace(0, 1, n), [0, .35, 1], [max(top * .7, .008), fringe * .8, fringe])
        g.ligne(at(P), ln, .040, lean=(0, -.35 if kind == 'pend' else 0, 0))
    a, c = hd.at(0, .040, -.070), np.array([0, .675, -.245])
    g.ligne([a, (a + c) / 2 + [0, .004, 0], c], [ruff * .85, ruff, (ruff + k) / 2], .055)
    a, c = hd.at(.068, -.034, -.058), np.array([.138, .570, -.255])
    g.ligne([a, (a + c) / 2 + [.010, 0, 0], c], [ruff * .9, ruff, (ruff + k) / 2], .055, lean=(.05, -.30, 0))
    a = hd.at(0, -.105, -.020)
    g.ligne([a, (0, .530, -.440), (0, .440, -.380), (0, .370, -.300)], [ruff * .8, ruff * 1.05, ruff, k], .055, lean=(0, -.3, 0))
    y0, y1 = p.get('belly', k), k
    lines = (([(0, .90, -.34), (0, .86, -.10), (0, .85, .15), (0, .86, .34), (0, .80, .46)], [1.1, 1, .95, 1, 1.05], 0), ([(.15, .76, -.34), (.16, .72, -.10), (.13, .72, .15), (.13, .74, .34), (.09, .73, .46)], [1.05, 1, .95, 1, 1.05], -.34),
             ([(.12, .54, -.30), (.13, .52, -.10), (.10, .59, .15), (.10, .62, .30)], [1, 1.05, 1, .9], -.5))
    for P, ln, drop in lines:
        g.ligne([body(*q) for q in P], np.array(ln) * k, .070, lean=(0, drop, 0))
    g.ligne([body(*q) for q in [(0, .46, -.34), (0, .47, -.12), (0, .58, .16), (0, .60, .32)]], np.array([1, 1.1, 1, .8]) * y0, .062, lean=(0, -.45, 0))
    t = np.asarray(p.get('tail', TAIL), float)
    g.ligne(t + [0, .010, 0], [k, max(k, plume * .45), plume * .5, plume * .5], .040)
    g.ligne(t + [0, -.030, .012], [k, plume * .8, plume, plume * .9], .036, lean=(0, -.55, .15))
    g.ligne([(x, .490, -.275), (x, .372, -.286), (x, .285, -.305), (x, .212, -.320)], [k, k * .85, (k * .6 + sock) / 2, sock * 1.2], .044, lean=(0, 0, .25))
    g.ligne([(x, .195, -.320), (x, .090, -.297), (x, .036, -.296), (x, .022, -.350)], [sock * 1.1, sock, sock, p.get('toe', sock * .8)], .040)
    g.ligne([(x, .470, -.225), (x, .340, -.250), (x, .240, -.280), (x, .120, -.275), (x, .050, -.262)], np.array([.8, 1, .95, .75, .5]) * feather, .024, lean=(0, -.5, .55))
    g.ligne([(x, .520, .252), (x, .400, .267), (x, .296, .305), (x, .215, .364)], [k, k, k * .65, sock * 1.2], .046, lean=(0, 0, .30))
    g.ligne([(x, .192, .364), (x, .096, .327), (x, .036, .282), (x, .022, .230)], [sock * 1.1, sock, sock, p.get('toe', sock * .8)], .040)
    g.ligne([(x, .490, .350), (x, .380, .350), (x, .290, .368), (x, .230, .398), (x, .130, .362), (x, .050, .310)], np.array([.9, 1, .9, .7, .6, .4]) * feather, .024, lean=(0, -.4, .55))
    return g


# --- Peau nue ----------------------------------------------------------------------------------------------------------------

def peau(f, hd, lips, ears, low, g_, p):
    """Truffe, paupières, lèvres, dedans des oreilles, dedans de la gueule."""
    z = g_(.186)
    inner = [(P[0], P[2], out, W[1] * .74) for P, W, out, kind in ears if kind != 'pend']
    low.jaw, low.hinge = p.get('jaw', 0.0), HINGE
    return tetes.peau(f, hd, nose=((0, -.0040, z), (.0228, .0190, .0185)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=inner,
                      tears=[[(k * .0300, .0110, .0800), (k * .0240, .0030, .0920), (k * .0230, -.0050, .1040)] for k in (1, -1)], rim=p.get('rim', (24, 20, 20)), bare=p.get('nose', (40, 36, 38)),
                      ear_in=p.get('ear_in', (104, 80, 70)), ear_hair=p.get('ear_hair', (142, 126, 106)), low=low, mouth=(g_(.196), .040) if p.get('jaw') else None, lid=1.34, more=p.get('skin'))


def langue(b, hd, low, g_, long=1.0):
    """La langue qui pend d'un chien qui halète, et quelques dents."""
    tip = [low(0, -.0510, .040), low(0, -.0460, g_(.085)), low(0, -.0440, g_(.130)), low(0, -.0455, g_(.160))]
    end = np.array(tip[-1])
    line = tip + [tuple(end + np.array([.002, -.016, .014]) * long), tuple(end + np.array([.005, -.042, .016]) * long), tuple(end + np.array([.007, -.060, .012]) * long)]
    P = hd.pts(line)
    f = vol((P[:, 0].min() - .04, P[:, 0].max() + .04), (P[:, 1].min() - .02, P[:, 1].max() + .02), (P[:, 2].min() - .02, P[:, 2].max() + .02), .0018)
    f.loft(P, [.0155, .0170, .0175, .0170, .0165, .0160, .0070], [.0055, .0055, .0050, .0045, .0042, .0042, .0030], None, .003, 40, up=hd.R @ np.array([0, .8, -.6]))
    f.stroke(np.array([q + hd.R @ np.array([0, .0045, -.0040]) for q in P]), .0036, .0026, 0, .4, 30)

    def paint(t):
        a = L.fbm(t.P, 130, 3, 4)
        e, _, _ = L.cells(t.P, 520, 6)
        c = L.mix((120, 46, 46), (168, 82, 78), np.clip(.45 + .7 * a, 0, 1)) * (1.08 - .30 * L.step(.2, .6, e))[:, None]
        return c, (.0002 * (1 - e)).astype(F)
    b.put('tete', f.object('langue', 'langue', 520), paint, 1.3)
    bag = L.Kitbag()
    rise, jaw = np.array(low(0, 1, 0)) - np.array(low(0, 0, 0)), np.array(low(0, 0, 1)) - np.array(low(0, 0, 0))
    for k in (1, -1):
        At.griffe(bag, 'dent', hd.at(.0170 * k, -.034, g_(.168)), hd.way(.05 * k, -1, .10), hd.way(0, .1, 1), .017, .0046, .45, .85, 6, 5, .08)
        At.griffe(bag, 'dent', hd.at(*low(.0150 * k, -.048, g_(.148))), hd.way(*(rise + .10 * jaw)), hd.way(*jaw), .014, .0042, .35, .85, 6, 5, .08)
        for x, y, q in ((.0235, -.040, .142), (.0265, -.042, .122), (.0290, -.044, .100)):
            At.griffe(bag, 'dent', hd.at(x * k, y, g_(q)), hd.way(0, -1, .05), hd.way(0, 0, 1), .0085, .0052, .1, .55, 5, 3, .14)
    import opus_matieres as M
    b.bag('tete', bag, {'dent': lambda t: M.ivory(t, (140, 124, 92), (196, 186, 160), 4)}, weight=1.2)


# --- Assemblage ----------------------------------------------------------------------------------------------------------------

def chien(folder, name, p, element):
    b = C.quadrupede(folder, name, 'dog')
    fields, claws = {'corps': tronc(p)}, {}
    fields['tete'], hd, lips, low, ears, g_ = tete(p)
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'], claws[n] = pattes.canide(b, front, p.get('girth', 1.12), p.get('paw', 1.16), 1.0, p.get('bone', 1.22))
    At.attacher(b, fields, .040, .05)
    for n in ('avant', 'arriere'):                                                              # genou et jarret : pas d'anneau au repos
        At.raccord(fields[n + '_bas'], fields[n], .016, (.001, .008), (.007, .018))
    if 'before' in p:
        p['before'](b, fields, hd, p)
    guide, coat = sens(b, hd, ears, g_, p), p['coat'](hd, p)
    b.swatches['poil'] = At.Meches(p['palette'], seed=5, strands=p.get('strands', 9))
    skin = {'tete': peau(fields['tete'], hd, lips, ears, low, g_, p)}
    dense = {'tete': lambda q: 1.05 + .75 * L.step(-.03, .03, hd.inv(q)[:, 2])}
    thin = {'tete': lambda q: 1 - .50 * L.step(.05, .09, hd.inv(q)[:, 2])}
    if 'curls' in p:
        dressed = C.friser(b, fields, guide, coat, TRIS, p['curls'], BARE, smooth=SMOOTH, skin=skin, dense=dense, thin=thin, dome=p.get('dome', .5), turns=1.2, swirl=p.get('swirl', .30), lumps=.006, least=(.0055, .018))
    else:
        dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .11), skin=skin, dense=dense, thin=thin, strand=.0013,
                              big=dict(wide=p.get('lock', .27), space=.24, messy=p.get('messy', .20)), small=dict(wide=.11, space=.115, bend=.7), relief=p.get('fine', 1.0))
    At.yeux(b, hd, EYE, EYE_R, GAZE, At.iris(*p.get('eye', ((140, 92, 40), (70, 40, 18))), pupil=(.40, .40), wide=1.18, white=(58, 44, 38), spark=(.52, .20, .20), dim=.95), mat='oeil')
    if p.get('jaw'):
        langue(b, hd, low, g_, p.get('tongue', 1.0))
    pattes.griffes(b, claws, p.get('claw', (92, 82, 72)), (32, 28, 27))
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    cut.mask = p.get('mask')
    p['mane'](b, cut, hd, p, dressed)
    p['after'](b, dressed, hd, p, cut)
    b.finish(1024 if C.DRAFT else 2048)
    C.fiche(b, p['titre'], p['texte'], element=element, tete=[float(v) for v in hd.at(0, 0, .06)] + [.18])
    return b
