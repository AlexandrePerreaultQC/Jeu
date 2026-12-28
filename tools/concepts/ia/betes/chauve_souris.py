"""PNJ 32, la chauve-souris géante : trois propositions d'Opus.
32.1 la grande rousse, 32.2 le vampire des cryptes, 32.3 la veilleuse des abîmes.

/tmp/bv/bin/python chauve_souris.py <copie du jeu> <dossier de sortie> 32.1 [brouillon]
"""
import math
import random
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import grottes
from grottes import MIRROR, deux_faces
import opus_anatomie as A
import opus_atours as K
import opus_matieres as M
import parures as R
import pelage
import tetes

WING = grottes.mesures('WING')
ELBOW = np.array([.205, .012, .080])                                                        # repère de l'aile droite
FINGERS = [                                                                                  # du cinquième (ligne de pli) au deuxième
    [WING['wrist'], WING['wrist'] * .66 + WING['fold'] * .34, WING['wrist'] * .33 + WING['fold'] * .67, WING['fold']],
    [WING['wrist'], np.array([.555, .062, -.080]), np.array([.700, .030, .095]), np.array([.800, -.040, .245])],
    [WING['wrist'], np.array([.620, .064, -.180]), np.array([.845, .030, -.105]), np.array([.985, -.035, .050])],
    [WING['wrist'], np.array([.560, .058, -.232]), np.array([.720, .040, -.215]), np.array([.850, .022, -.120])],
]
ANKLE = np.array([-.026, -.100, .345])                                                       # où la voilure s'attache à la patte


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    f = vol((-.22, .22), (-.24, .40), (-.62, .46), .0034)
    b = p.get('bulk', 1.0)
    f.loft([(0, .062, -.245), (0, .045, -.16), (0, .020, -.03), (0, .000, .10), (0, -.018, .20), (0, -.030, .275)], np.array([.070, .108, .124, .104, .074, .036]) * b, np.array([.066, .100, .112, .096, .068, .034]) * b, np.array([.070, .112, .122, .102, .070, .034]) * b, .02, 34)
    f.ell((.038, -.035, -.10), (.062 * b, .076, .095), .03, both=True)                       # muscles du vol
    f.ell((.078, .056, -.025), (.050, .046, .078), .03, both=True)                           # épaules
    for k in range(p.get('ribs', 0)):                                                         # côtes de la bête affamée
        z = -.02 + k * .038
        f.stroke([(.060, .070, z - .01), (.112 * b, .010, z), (.070, -.085, z + .014)], .015, .0042, 0, .6, 16, both=True)
    f.path([(.042, -.045, .215), (.076, -.082, .275), (.074, -.120, .335)], [.036, .020, .0115], .014, 24, both=True)
    f.ell((.074, -.128, .348), (.0165, .0095, .022), .008, (.5, 0, 0), both=True)
    for j in range(5):
        x = .074 + (j - 2) * .0075
        f.path([(x, -.130, .355), (x + (j - 2) * .003, -.146, .374)], [.0052, .0040], .004, 8, both=True)
    f.path([(0, -.030, .27), (0, -.045, .33), (0, -.070, .40)], [.018, .010, .005], .014, 20)
    return f


HINGE = (-.036, .006)


def tete(f, p):
    """Tête de carnassier volant. snout : longueur du museau ; nose : truffe, feuille ou lance."""
    s, q, w = p.get('head', 1.0), p.get('snout', .105), p.get('muzzle', 1.0)
    hd = At.Tete(f, p.get('at', (0, .108, -.262)), p.get('pitch', -.10), s)
    hd.ell((0, .004, -.008), (.0660, .0590, .0720), .02)
    hd.ell((0, .028, .026), (.0430, .0270, .0440), .018)
    hd.ell((.0430, -.0200, .008), (.0360, .0380, .0460), .022, both=True)
    end = .048 + q
    hd.loft([(0, -.004, .044), (0, -.012, .048 + q * .45), (0, -.0155, .048 + q * .78), (0, -.0160, end)], np.array([.0440, .0330, .0270, .0225]) * w, np.array([.0350, .0275, .0230, .0190]) * w, np.array([.0280, .0225, .0185, .0140]) * w, .014, 30)
    hd.path([(0, .022, .050), (0, .010, .048 + q * .45), (0, -.001, .048 + q * .85)], [.0130, .0100, .0085], .012)
    hd.ell((.0360, .0310, .0480), (.0200, .0085, .0220), .012, (.12, .28, -.22), both=True)
    low = tetes.charniere(HINGE, p.get('jaw', .42))
    hd.path([(0, -.030, end * .985), (0, -.034, .048 + q * .42), (0, -.036, .030)], [.0120 * w, .0165 * w, .0175 * w], .004, 18, 'cut', ((0, 1, 0), .60))
    hd.loft([low(0, -.050, .022), low(0, -.050, .048 + q * .30), low(0, -.0455, .048 + q * .66), low(0, -.0430, .048 + q * .92)], np.array([.0340, .0265, .0200, .0130]) * w, [.0130, .0100, .0085, .0075], [.0210, .0160, .0120, .0085], .008, 22)
    hd.ell(low(0, -.040, .040), (.036, .016, .030), .012)                                     # la peau au coin de la gueule
    for k in range(p.get('snarl', 3)):                                                         # nez plissé
        z = .048 + q * (.78 - .20 * k)
        hd.stroke([(.004, .014 - k * .003, z), (.016 * w, .007, z - .004), (.025 * w, -.008, z - .014)], .0060, .0026, .0012, .6, 14, both=True)
    nose = p.get('nose', 'truffe')
    if nose == 'truffe':
        hd.ell((0, -.0070, end + .006), (.0170, .0125, .0120), .006)
        hd.ell((.0095, -.0075, end + .0155), (.0048, .0044, .0080), .0015, (0, -.55, 0), 'cut', both=True)
        hd.stroke([(0, .002, end + .018), (0, -.016, end + .014)], .0026, .0024, 0, .3)
    else:
        hd.ell((0, -.0060, end + .003), (.0215, .0165, .0100), .008)
        ring = [(math.cos(a) * .0200, -.0060 + math.sin(a) * .0165, end + .0085) for a in np.linspace(-.35, math.pi + .35, 13)]
        hd.path([(x, -y - .012, z) for x, y, z in ring], .0040, .003, 26)                      # le fer à cheval
        hd.ell((.0070, -.0070, end + .0125), (.0036, .0044, .0070), .0015, (0, -.4, 0), 'cut', both=True)
    ears = []
    for side in (1, -1):
        foot, P, out, wide = oreille(side, p)
        hd.loft(P, [wide * .62, wide, wide * .74, .0065], [.0125, .0105, .0085, .0050], [.0145, .0115, .0085, .0050], .012, 24, up=out)
        hd.loft([foot * .82 + P[3] * .18 + out * .0135, P[1] + out * .0130, P[2] + out * .0110, foot * .16 + P[3] * .84 + out * .0080], [wide * .40, wide * .80, wide * .52, .0040], [.020, .016, .012, .005], [.0085, .0085, .0065, .0030], .003, 24, 'cut', up=out)
        side_ = np.cross(L.unit(P[3] - foot), out)
        for j in range(p.get('folds', 5)):                                                     # plis en travers du pavillon
            c = foot * (.72 - .11 * j) + P[3] * (.28 + .11 * j)
            m = wide * (.80 - .10 * j)
            hd.stroke([c - side_ * m + out * .006, c - out * .0015, c + side_ * m + out * .006], .0060, .0024, 0, .4, 12)
        hd.loft([foot * .94 + P[3] * .06 + out * .008, foot * .80 + P[3] * .20 + out * .015, foot * .62 + P[3] * .38 + out * .014], [.0115, .0095, .0030], [.0070, .0060, .0030], None, .006, 16, up=out)     # tragus
        for cut in p.get('nicks', ()):
            if cut[0] == side:
                hd.ell(foot * (1 - cut[1]) + P[3] * cut[1] + side_ * (wide * cut[2]), (.010, .010, .03), .002, None, 'cut')
        ears.append((foot, P[3], out, wide * .80))
    A.eye_hole(hd, *p['eye_at'], p['eye_r'], 1.12, p.get('open', .66), p.get('slant', .22), .0044)
    return hd, low, ears, end


LEAVES = {'feuille': (.040, [(0, .0120), (.16, .0205), (.34, .0215), (.50, .0140), (.62, .0125), (.80, .0070), (1, .0008)]),      # trèfle, puis fer de lance
          'lance': (.056, [(0, .0100), (.14, .0165), (.28, .0130), (.42, .0175), (.60, .0165), (.80, .0090), (1, .0008)])}


def feuille_nez(b, hd, end, p):
    """La feuille dressée sur le nez, qui dirige les cris : mince, à bord ourlé et à nervure."""
    long, shape = LEAVES[p['nose']]
    dark, mid, rim = (np.asarray(c, F) for c in p['leaf'])

    def paint(v, u):                                                                          # v en travers, u du pied à la pointe
        x = np.abs(v - .5) * 2
        n = L.fbm(np.stack([u * 3, v * 5, u * 0], 1).astype(F), 1.6, 3, 5)
        c = L.mix(dark, mid, np.clip(.45 + .5 * n + .25 * u, 0, 1))
        c = L.mix(c, dark * .6, np.exp(-((x - .16) / .06) ** 2) * .7)
        c = L.mix(c, rim, np.maximum(L.step(.09, .03, x) * .55, L.step(.78, .92, x)))
        return c * (1 - .45 * L.step(.16, .0, u))[:, None]
    mat = p.get('leaf_mat', 'feuille_nez')
    b.swatches[mat] = T.Swatch(paint, .05, .05, 1.3, unit=True, shade=1.0)
    t = np.array([q for q, _ in shape])
    rows = []
    for q, w in shape:
        y, z = -.002 + long * q, end + .0125 - .010 * q - .012 * q * q
        ring = [(-1, 0, .0010), (-.80, .0016, .0020), (-.40, -.0004, .0012), (0, .0014, .0026), (.40, -.0004, .0012), (.80, .0016, .0020), (1, 0, .0010)]
        front = [hd.at(x * w, y, z + e + d * min(w / .008, 1)) for x, e, d in ring]
        rows.append(front + [hd.at(x * w, y, z + e - .0020 * min(w / .008, 1)) for x, e, d in ring[-2:0:-1]])
    vs = [(x + 1) / 2 for x in (-1, -.8, -.4, 0, .4, .8, 1, .8, .4, 0, -.4, -.8, -1)]
    bag = L.Kitbag()
    bag.grid(mat, np.array(rows), t, np.array(vs), closed=True)
    b.bag('corps', bag, angle=60, weight=1.8)


def oreille(side, p):
    long, wide, spread, back = p.get('ear', (.125, .034, .42, .10))
    foot = np.array([.0420 * side, .0360, -.0160])
    tip = foot + L.unit([spread * side, 1.0, -back]) * long
    mid = np.array([.010 * side, .004, .010])
    return foot, [foot, foot * .64 + tip * .36 + mid, foot * .30 + tip * .70 + mid * .8, tip], L.unit([.50 * side, .05, 1.0]), wide


def bras(side, p):
    """Bras et avant-bras, pattes d'aile ; repère de la bête."""
    m = MIRROR if side < 0 else np.ones(3)
    o = WING['shoulder']
    pts = [np.array([-.030, -.004, -.006]), ELBOW * .5 + [0, .008, 0], ELBOW, ELBOW * .45 + WING['wrist'] * .55 + [0, .006, 0], WING['wrist']]
    P = [(o + q) * m for q in pts]
    lo, hi = np.min(P, 0) - .05, np.max(P, 0) + .05
    f = vol((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]), .0030)
    f.path(P[:3], [.046, .032, .0215], .012, 26)
    f.path(P[2:], [.0215, .0215, .0125], .012, 26)
    f.ell(P[2], (.0225,) * 3, .010)
    f.ell(P[4], (.0165, .0140, .0165), .008)
    return f


# --- Voilure --------------------------------------------------------------------------------

def bord(t, torn, seed, deep=.16):
    """Échancrure du bord de fuite en t (0 à 1 entre deux doigts) : arc régulier, puis déchirures."""
    arc = deep * np.sin(np.pi * t) ** .8
    rnd = np.random.default_rng(seed)
    tear = np.zeros(len(t))
    for _ in range(int(torn * 4 + .5)):
        c, w, d = rnd.uniform(.15, .85), rnd.uniform(.05, .11), rnd.uniform(.10, .34) * torn
        tear = np.maximum(tear, d * np.clip(1 - np.abs(t - c) / w, 0, 1))
    return arc + tear


def voilure(b, p):
    """Les membranes des deux ailes : entre le corps, le bras et le cinquième doigt (pièce aile),
    puis entre les doigts (pièce main). Elles se rejoignent sur la ligne de pli."""
    torn, o = p.get('torn', .25), WING['shoulder']
    mat = p.get('web', 'membrane')
    for end, side in (('d', 1), ('g', -1)):
        m = np.ones(3) if side > 0 else MIRROR
        # aile : du bras au bord de fuite
        n, k = 11, 22 if p.get('fine') else 18
        t = np.linspace(0, 1, k)
        front = L.spline(np.array([[-.012, -.012, .030], ELBOW * .55 + [0, 0, .010], ELBOW, ELBOW * .5 + WING['wrist'] * .5, WING['wrist']]), 48)
        s = L.arc_length(front) / L.arc_length(front)[-1]
        top = np.stack([np.interp(t, s, front[:, a]) for a in range(3)], 1)
        rear = ANKLE * (1 - t)[:, None] + WING['fold'] * t[:, None]
        cut = bord(t, torn, 3 + side, .20)
        v = np.linspace(0, 1, n)
        P = np.array([top + (rear - top) * (q * (1 - cut * q ** 2.5))[:, None] + np.array([0, .040, 0]) * (np.sin(np.pi * t) ** .8 * math.sin(math.pi * q ** .8))[:, None] for q in v])
        bag = L.Kitbag()
        deux_faces(bag, mat + '_aile', (o + P) * m, np.repeat(v[:, None], k, 1), t)
        # devant du bras : du cou au poignet
        neck = np.array([-.030, .010, -.150])
        edge = np.array([neck, neck * .5 + WING['wrist'] * .5 + [0, .004, .030], WING['wrist']])
        lead = L.spline(edge, 9)
        back = np.stack([np.interp(np.linspace(0, 1, 9), s, front[:, a]) for a in range(3)], 1)
        Q = np.array([back + (lead - back) * q + np.array([0, .010, 0]) * math.sin(math.pi * q) for q in np.linspace(0, 1, 4)])
        deux_faces(bag, mat + '_aile', (o + Q) * m, np.repeat(np.linspace(.05, .35, 4)[:, None], 9, 1), np.linspace(0, 1, 9))
        b.bag('aile_' + end, bag, angle=60, fix=False)
        # main : trois panneaux entre les doigts
        rows, per = 12, 9 if p.get('fine') else 7
        lines = [L.spline(np.array(f), 40) for f in FINGERS]
        v = np.linspace(0, 1, rows) ** .85
        cols, across = [], []
        for j in range(3):
            A_, B_ = (np.stack([np.interp(v, np.linspace(0, 1, 40), q[:, a]) for a in range(3)], 1) for q in (lines[j], lines[j + 1]))
            f = np.linspace(0, 1, per)[(1 if j else 0):]
            cut = bord(f, torn, 11 + j * 3 + side, (.20, .22, .10)[j])
            for q, c in zip(f, cut):
                line = A_ * (1 - q) + B_ * q
                line = WING['wrist'] + (line - WING['wrist']) * (1 - c * v ** 3)[:, None]
                cols.append(line + np.array([0, 1, 0]) * (.045 * math.sin(math.pi * q) * np.sin(np.pi * v ** .8) * (1.0 if j < 2 else .3))[:, None])
                across.append((j + q) / 3)
        bag = L.Kitbag()
        deux_faces(bag, mat + '_main', (o + np.stack(cols, 1)) * m, np.repeat(v[:, None], len(cols), 1), np.array(across))
        b.bag('main_' + end, bag, angle=60, fix=False)
        # doigts, pouce et griffe
        bag, hand = L.Kitbag(), L.Kitbag()
        for j, line in enumerate(FINGERS):
            q = (o + L.spline(np.array(line), 16)) * m
            r = np.interp(np.linspace(0, 1, 16), [0, .06, .31, .36, .41, .64, .69, .74, 1], np.array([.0125, .0100, .0072, .0098, .0070, .0055, .0076, .0050, .0022]) * p.get('bone', 1.0))
            L.tube(bag if j == 0 else hand, 'doigt', q, r, 6, unit=True)
        w = (o + WING['wrist']) * m
        thumb = [w, w + np.array([.012 * side, .016, -.040]), w + np.array([.016 * side, .012, -.072])]
        L.tube(bag, 'doigt', L.spline(np.array(thumb), 7), np.array([.0130, .0110, .0090, .0098, .0085, .0070, .0060]) * p.get('bone', 1.0), 6, unit=True)
        At.griffe(bag, 'griffe', thumb[-1], (.10 * side, .15, -1), (0, 1, 0), .046, .0080, 1.0, .7, 6, 6, .08)
        b.bag('aile_' + end, bag, angle=50)
        b.bag('main_' + end, hand, angle=50)
    bag = L.Kitbag()                                                                              # entre les pattes, autour de la queue
    t = np.linspace(-1, 1, 11)
    cols = []
    for a in t:
        up = np.array([.045 * a, -.052, .235])
        end = np.array([.074 * a, -.122 + .052 * (1 - abs(a)) ** 1.2, .345 + .055 * (1 - abs(a)) - .030 * math.sin(math.pi * min(abs(a), 1))])
        cols.append(np.array([up * (1 - q) + end * q for q in np.linspace(0, 1, 6)]))
    deux_faces(bag, mat + '_aile', np.stack(cols, 1), np.repeat(np.linspace(0, 1, 6)[:, None], 11, 1), np.linspace(.2, .8, 11))
    b.bag('corps', bag, angle=60, fix=False)


def membrane(deep, mid, light, vein, seed=1, fan=False, ruddy=.5, edge=None, marks=None):
    """Tuile de membrane. fan : la main (s : du poignet au bord, v : d'un doigt à l'autre) ; sinon
    l'aile (s : du bras au bord, v : du corps au cinquième doigt). marks(c, x, y) : dessin en plus."""
    deep, mid, light, vein = (np.asarray(k, F) for k in (deep, mid, light, vein))

    def paint(u, v):
        if fan:                                                                                  # coordonnées à peu près en mètres
            a = (u - .5) * 1.5
            r = v * .60
            x, y = r * np.sin(a), r * np.cos(a)
        else:
            x, y = u * .55, v * .34
        q = np.stack([x, y, x * 0], 1).astype(F)
        n = L.fbm(q, 7, 4, seed)
        fine = L.fbm(q, 60, 3, seed + 1)
        warp = q + .020 * np.stack([L.fbm(q, 9, 2, seed + 5), L.fbm(q, 9, 2, seed + 6), x * 0], 1).astype(F)
        big = L.ridges(warp * np.array([1, .45, 1], F), 9, 2, seed + 2)                          # grosses veines, dans le sens de l'aile
        small = L.ridges(warp, 32, 2, seed + 3)
        far = v if fan else v
        panel = np.abs((u * 3) % 1 - .5) * 2 if fan else np.abs(u - .5) * 2                       # près d'un doigt : 1
        body = np.clip(.30 + .55 * far * (1 - .55 * panel) + .55 * n, 0, 1)
        c = L.mix(deep, mid, body)
        c = L.mix(c, light, L.step(.55, 1.05, body + ruddy * .5 * far * (1 - panel)) * .8)
        c = c * (1 + .22 * fine)[:, None]
        cord = np.sin((x if fan else y) * 900 + 4 * n)                                            # fibres élastiques
        c = c * (1 + .05 * cord)[:, None]
        c = L.mix(c, vein, L.step(.86, .99, small) * .35)
        c = L.mix(c, vein, L.step(.90, .985, big) * .80)
        if fan:
            c = L.mix(c, deep * .8, L.step(.80, 1.0, panel) * .6)
        c = L.mix(c, deep * .55 if edge is None else np.asarray(edge, F), L.step(.93, 1.0, v + .02 * fine) * .8)
        if marks:
            c = marks(c, u, v, q)
        return c
    return paint


# --- Pelage ----------------------------------------------------------------------------------------

def sens(hd, p, end):
    k, r = p.get('hair', 1.0), p.get('ruff', 1.0)
    g, at = pelage.Reperes(), hd.pts
    o, e, w = WING['shoulder'], WING['shoulder'] + ELBOW, WING['shoulder'] + WING['wrist']
    g.ligne(at([(0, .010, end - .010), (0, .024, .070), (0, .052, .020), (0, .062, -.030), (0, .048, -.070)]), [.005, .007, .013, .022 * k, .034 * r], .034)
    g.ligne(at([(.022, -.014, end - .015), (.036, -.012, .060), (.060, -.012, .010), (.068, -.020, -.040)]), [.005, .008, .020 * k, .034 * r], .030)
    g.ligne(at([(0, -.068, .050), (0, -.078, .000), (0, -.080, -.050)]), [.010, .024 * r, .036 * r], .030)
    foot, P, _, wide = oreille(1, p)
    g.ligne(at([foot, P[1], P[3]]), [.012, .008, .006], wide)
    g.ligne([(0, .150, -.200), (0, .150, -.08), (0, .110, .06), (0, .068, .18), (0, .020, .28)], [.046 * r, .040 * k, .034 * k, .030 * k, .026 * k], .06)
    g.ligne([(.110, .060, -.200), (.128, .030, -.05), (.108, .010, .10), (.074, -.010, .22)], [.044 * r, .036 * k, .032 * k, .026 * k], .05, lean=(.1, -.25, 0))
    g.ligne([(0, -.070, -.235), (0, -.100, -.12), (0, -.105, .02), (0, -.095, .16), (0, -.075, .28)], [.044 * r, .044 * k, .036 * k, .030 * k, .022 * k], .06, lean=(0, -.12, 0))
    g.ligne([(.055, -.060, .24), (.076, -.090, .29), (.074, -.125, .345)], [.020 * k, .010, .005], .03)
    g.ligne([o + [-.02, .02, 0], o * .4 + e * .6 + [0, .015, 0], e], [.034 * k, .020 * k, .010], .04)
    g.ligne([e, e * .5 + w * .5, w], [.008, .006, .005], .03)
    return g


def robe(hd, C, end):
    o = WING['shoulder']

    def coat(q):
        P = wander(q.P, 22, .010, 3)
        H = hd.inv(P)
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        head = L.step(-.070, -.045, H[:, 2]) * L.step(-.105, -.075, H[:, 1])
        c = np.full((len(P), 3), C['back'], F)
        c = L.mix(c, C['belly'], L.step(.030, -.030, y + .02 * L.fbm(P, 12, 2, 8)))
        c = L.mix(c, C['mantle'], L.step(.02, -.05, z + .04 * L.fbm(P, 9, 2, 4)) * L.step(-.075, -.030, y))
        c = L.mix(c, C['throat'], L.step(-.10, -.17, z) * L.step(-.02, -.06, y))
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['face'], L.step(.028, .058, H[:, 2]) * head)
        c = L.mix(c, C['cheek'], near(H, (.056, -.018, .012), (.030, .040, .040), .6, True) * .8 * head)
        c = L.mix(c, C['ear'], L.step(.048, .068, H[:, 1]) * L.step(.018, .034, np.abs(H[:, 0])) * L.step(.05, .02, H[:, 2]))
        c = L.mix(c, C['arm'], L.step(o[0] + .07, o[0] + .16, x))
        c = L.mix(c, C['foot'], L.step(-.085, -.105, y) * L.step(.26, .29, z))
        tips = L.step(.60, .95, q.s1) * L.step(.45, .70, q.r1) * (1 - head)
        c = c * (1 + C.get('tips', .35) * (tips - .4 * L.step(.5, .2, q.s1)))[:, None]
        return c * (1 + .16 * (q.q - .5))[:, None]
    return coat


# --- Assemblage ---------------------------------------------------------------------------------------

def chauve_souris(folder, p):
    b = grottes.Grotte('bat', folder)
    f = tronc(p)
    hd, low, ears, end = tete(f, p)
    fields = {'corps': f, 'aile_d': bras(1, p), 'aile_g': bras(-1, p)}
    for n in ('aile_d', 'aile_g'):
        At.raccord(f, fields[n], .05, (.004, .026), (.020, .055))
    C = p['colors']
    guide, coat = sens(hd, p, end), robe(hd, C, end)
    b.swatches['poil'] = At.Meches(p['palette'], long=.12, wide=.040, seed=5, strands=8)
    q = p.get('snout', .105)
    nose = ((0, -.007, end + .008), (.0190, .0150, .0150)) if p.get('nose', 'truffe') == 'truffe' else ((0, .012, end + .002), (.027, .046, .020))
    skin = tetes.peau(f, hd, nose=nose, eyes=[(p['eye_at'][0] * k, *p['eye_at'][1:]) for k in (1, -1)], eye_r=p['eye_r'], ears=ears, grain=520, low=low, mouth=(end * 1.04, .046), lid=p.get('lid', 1.32),
                      rim=p.get('rim', (24, 18, 18)), bare=p.get('nose_skin', (52, 40, 40)), ear_in=p.get('ear_in', (112, 74, 62)), ear_hair=p.get('ear_hair', (150, 116, 92)), gum=p.get('gum', ((74, 18, 20), (140, 46, 44))), more=p.get('skin'))
    bone = np.asarray(p['finger'][0], F)

    def forearm(t, c, h):                                                                            # l'avant-bras est nu
        x = np.abs(t.P[:, 0]) - WING['shoulder'][0]
        m = L.step(.13, .20, x + .02 * L.fbm(t.P, 30, 2, 4))
        n = L.fbm(t.P, 60, 3, 6)
        return L.mix(c, bone * (1 + .35 * n)[:, None], m), h * (1 - .8 * m)
    extra = p.get('hide')

    def body(t, c, h):
        c, h = skin(t, c, h)
        return extra(t, c, h, hd) if extra else (c, h)
    dressed = At.habiller(b, fields, guide, coat, {'corps': 7600, 'aile_d': 560, 'aile_g': 560}, puff=p.get('puff', .12), skin={'corps': body, 'aile_d': forearm, 'aile_g': forearm}, strand=.0011, big=dict(wide=.26), small=dict(wide=.105),
                          dense={'corps': lambda P: 1.0 + 1.1 * L.step(-.06, .0, hd.inv(P)[:, 2]) * L.step(-.10, -.06, hd.inv(P)[:, 1])},
                          thin={'corps': lambda P: 1 - .62 * L.step(-.05, .02, hd.inv(P)[:, 2]) * L.step(-.10, -.06, hd.inv(P)[:, 1])})
    if p.get('nose', 'truffe') in LEAVES:
        feuille_nez(b, hd, end, p)
    At.yeux(b, hd, p['eye_at'], p['eye_r'], p.get('gaze', (.52, .06, .86)), At.iris(*p['eye'], pupil=p.get('pupil', (.40, .40)), wide=1.05, white=(26, 20, 18), spark=(.42, .22, .15), dim=p.get('eye_dim', .8)), mat=p.get('eye_mat', 'oeil'))
    e, w = end, p.get('muzzle', 1.0)
    fang = p.get('fang', .026)
    tetes.dents(b, hd, low, [(.0150 * w, -.0300, e - .008, fang, .0052, .35, .10), (.0060, -.0300, e - .001, fang * .34, .0028, .2, .2)] + [(.0175 * w + .0012 * j, -.0310, e - .026 - .013 * j, fang * (.36 - .03 * j), .0042, .1, 0) for j in range(3)],
                [(.0110 * w, -.0390, e - .013, fang * .72, .0044, .30, .10), (.0040, -.0380, e - .008, fang * .26, .0024, .1, .1)] + [(.0140 * w + .0018 * j, -.0400, e - .030 - .012 * j, fang * .30, .0038, .1, 0) for j in range(3)], p.get('teeth', ((150, 128, 88), (214, 202, 172))))
    tetes.langue(b, hd, [low(0, -.046, .024), low(0, -.0420, .048 + q * .4), low(0, -.0400, .048 + q * .75), low(0, -.0410, .048 + q * .90)], [.0170 * w, .0150 * w, .0120 * w, .0060], [.0060, .0055, .0045, .0024], pas=.0022, tris=300)
    grain = M.flat_tile(p['finger'][0], p['finger'][1], 6, 14.0)
    b.swatches['doigt'] = T.Swatch(grain, .40, .05, 1.0, unit=True)
    web = p.get('web', 'membrane')
    b.swatches[web + '_aile'] = T.Swatch(membrane(*p['skin_web'], seed=4, marks=p.get('marks_aile'), **p.get('web_more', {})), .40, .56, 1.3, unit=True, shade=1.0)
    b.swatches[web + '_main'] = T.Swatch(membrane(*p['skin_web'], seed=9, fan=True, marks=p.get('marks_main'), **p.get('web_more', {})), .60, .74, 1.3, unit=True, shade=1.0)
    voilure(b, p)
    bag = L.Kitbag()                                                                                  # griffes des pieds
    for k in (1, -1):
        for j in range(5):
            x = .074 + (j - 2) * .0105
            At.griffe(bag, 'griffe', (x * k, -.146, .374), (.0, -.75, .65), (0, .65, .75), .030, .0044, 1.0, .7, 5, 5, .08)
    b.recipes['griffe'] = At.corne(p.get('claw', (92, 84, 74)), (22, 18, 17), 3)
    b.bag('corps', bag, angle=50)
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, dressed, p)
    p['after'](b, dressed, hd, p, cut, end)
    b.frame(hd.at(0, .030, .010), .205)
    return b


def meches(cut, hd, dressed, p):
    H = hd.inv
    r = p.get('ruff', 1.0)
    cut('corps', .0150, lambda q, n: L.step(-.045, -.070, H(q)[:, 2]) * L.step(-.04, -.12, q[:, 2]), long=1.10, wide=.24, lift=.24, segs=3 if r > 1 else 2, closed=True)    # collerette
    cut('corps', .0170, lambda q, n: L.step(-.2, -.6, n[:, 1]) * band(q[:, 2], -.18, .20, .03), long=1.05, wide=.24, lift=.20, segs=2, sag=.25)                             # poitrine et ventre
    cut('corps', .0180, lambda q, n: L.step(.2, .6, n[:, 1]) * band(q[:, 2], -.12, .26, .03), long=1.05, wide=.24, lift=.16, segs=2)                                      # dos
    cut('corps', .0170, lambda q, n: L.step(.5, .8, np.abs(n[:, 0])) * band(q[:, 2], -.10, .22, .03) * band(q[:, 1], -.09, .06, .02), long=1.0, wide=.25, lift=.12, segs=2)
    for n in ('aile_d', 'aile_g'):
        cut('corps', .0130, At.couture(dressed[n][1], -.010, .030), long=1.0, wide=.26, lift=.12, segs=2, field=At.reunir(dressed['corps'][0], dressed[n][0], .02))
        cut(n, .0160, lambda q, m: L.step(.26, .20, np.abs(q[:, 0])) * L.step(-.3, .1, np.abs(m[:, 1])), long=1.0, wide=.26, lift=.12, segs=2)


# --- 32.1 : la grande rousse ------------------------------------------------------------------------------

ROUSSE = dict(back=(62, 38, 26), belly=(78, 50, 32), mantle=(122, 68, 30), throat=(138, 84, 42), skull=(104, 58, 28), face=(58, 36, 26), cheek=(128, 78, 38), ear=(40, 27, 23), arm=(58, 38, 28), foot=(40, 30, 27), tips=.38)
ROUSSES = At.Palette.of((34, 23, 19), (54, 33, 23), (78, 45, 26), (104, 59, 28), (128, 76, 36), (148, 98, 54), root=.60)


def rousse(b, dressed, hd, p, cut, end):
    """Longues moustaches, voilure usée par les ronces : reprises de toile d'araignée séchée."""
    b.swatches['moustache'] = T.Swatch(M.flat_tile((40, 32, 28), (120, 108, 92), 3), .06, .01, 1.0, unit=True)
    bag = L.Kitbag()
    rnd = np.random.default_rng(3)
    for k in (1, -1):
        for j in range(5):
            q = hd.at(.020 * k, -.012 + .004 * (j % 3), end - .012 - .007 * j)
            d = hd.way(k * 1.0, .10 - .10 * j + rnd.uniform(-.1, .1), .35 - .15 * j)
            L.tube(bag, 'moustache', np.array([q, q + d * .035, q + d * .070 + [0, -.008, 0]]), [.0011, .0008, .0002], 3, unit=True, caps=False)
    b.bag('corps', bag, angle=50, whole=True)


# --- 32.2 : le vampire des cryptes ------------------------------------------------------------------------

BLEME = dict(back=(98, 92, 94), belly=(110, 98, 96), mantle=(116, 114, 116), throat=(122, 118, 116), skull=(100, 90, 90), face=(108, 90, 88), cheek=(116, 100, 96), ear=(92, 76, 76), arm=(92, 78, 76), foot=(70, 58, 58), tips=.30)
BLEMES = At.Palette.of((48, 44, 48), (74, 70, 74), (96, 92, 95), (112, 110, 112), (126, 124, 124), root=.62)


def peau_bleme(t, c, h, hd):
    """Peau nue et fripée du ventre et du dos : plis, veines, taches de vieillesse."""
    P = t.P
    bare = L.step(-.135, -.095, P[:, 2]) * L.step(.29, .27, P[:, 2])
    q = P * np.array([1, 1, 2.6], F)
    w = L.ridges(P * np.array([.8, .8, 2.4], F) + .012 * np.stack([L.fbm(P, 20, 2, k) for k in (3, 4, 5)], 1), 26, 3, 6)
    v = L.ridges(P + .010 * np.stack([L.fbm(P, 24, 2, k) for k in (8, 9, 10)], 1), 22, 2, 12)
    n = L.fbm(q, 14, 4, 2)
    s = L.mix(np.array((92, 74, 74), F), np.array((134, 112, 106), F), np.clip(.5 + .8 * n, 0, 1))
    s = L.mix(s, (64, 48, 56), L.step(.70, .95, w) * .55)
    s = L.mix(s, (86, 60, 84), L.step(.86, .98, v) * .60)
    s = s * (1 - .30 * L.step(.0, .5, t.C2) + .12 * L.step(0, -.5, t.C2))[:, None] if hasattr(t, 'C2') else s
    m = bare * .82
    return L.mix(c, s, m), h * (1 - m) + m * (-.0011 * L.step(.60, .95, w)).astype(F)


def crypte(b, dressed, hd, p, cut, end):
    """Lambeaux de linceul noués aux pattes, collier de tombe à la pierre rouge, anneaux aux oreilles."""
    f = dressed['corps'][0]
    b.swatches['linceul'] = T.Swatch(linceul, .30, .10, 1.2, unit=True)
    b.swatches['metal_or'] = T.Swatch(M.flat_tile((92, 66, 26), (168, 128, 58), 5), .06, .03, 1.0, unit=True)
    b.swatches['lueur_rubis'] = T.Swatch(M.speckle_tile((190, 24, 22), (240, 96, 70), 3), .03, .03, 1.0, unit=True, shade=1.0)
    bag = L.Kitbag()
    P, out = R.tour([f], (0, .062, -.176), (0, .42, 1.0), (0, -1, .2), 40, .004)[:2]
    low = P[:, 1].argmin()
    P = np.roll(P, -low, 0)
    out = np.roll(out, -low, 0)
    K.closed_tube(bag, 'metal_or', P + out * .004, .0062, 6)
    for j in range(-12, 13, 2):                                                                      # plaques serties, la plus grosse au milieu
        k = 1 - abs(j) / 26
        o_ = L.unit(out[j])
        q = P[j] + o_ * .010 + np.array([0, -.010, 0]) * k
        K.disc(bag, 'metal_or', q, o_, (0, 1, 0), .0155 * k, .20, 9, .006)
        K.dome(bag, 'lueur_rubis' if j % 4 == 0 else 'metal_or', q + o_ * .004, o_, (.0098 if j % 4 == 0 else .0060) * k, .75, 8, 2)
    drop = P[0] + L.unit(out[0]) * .012 + np.array([0, -.026, 0])
    R.tourne(bag, 'metal_or', drop, (0, -1, 0), [(0, .003), (.004, .009), (.010, .0165), (.017, .0165), (.023, .010)], 8)
    K.ball(bag, 'lueur_rubis', drop + np.array([0, -.030, 0]), .0125, rows=6, sides=8, squash=1.35)
    for side, spots in ((-1, (.34, .48, .60)), (1, (.44,))):                                             # anneaux au bord des oreilles
        foot, E, o_, wide = oreille(side, p)
        s_ = np.cross(L.unit(E[3] - foot), o_) * -side
        for j, t in enumerate(spots):
            c = hd.at(*(foot * (1 - t) + E[3] * t + s_ * wide * (.92 - .35 * t) + o_ * .006))
            a = np.linspace(0, math.tau, 13)[:-1]
            r = .0125 - .002 * j
            e1, e2 = hd.way(*s_), hd.way(*L.unit(E[3] - foot))
            K.closed_tube(bag, 'metal_or', c + (np.cos(a)[:, None] * hd.way(*o_) + np.sin(a)[:, None] * e1) * r, .0021, 5)
    b.bag('corps', bag, angle=45)
    b.lamp('corps', P[0] + np.array([0, -.13, -.13]), (1.0, .16, .12), .95, 1.7)
    bag = L.Kitbag()
    rnd = np.random.default_rng(5)
    for k, n in ((1, 3), (-1, 4)):                                                                       # linceul noué à la cheville
        c = np.array([.075 * k, -.108, .318])
        K.closed_tube(bag, 'linceul', c + np.array([[math.cos(a) * .019, math.sin(a) * .010, math.sin(a) * .014] for a in np.linspace(0, math.tau, 11)[:-1]]), .0062, 5)
        for j in range(n):
            ln = rnd.uniform(.16, .30)
            way = np.array([k * rnd.uniform(-.25, .5), -.75, rnd.uniform(.35, .8)])
            lambeau(bag, 'linceul', c + [0, -.008, .006], way, ln, .030 + .012 * rnd.uniform(), 30 + j + (5 if k > 0 else 0))
    b.bag('corps', bag, angle=60, fix=False)


def linceul(u, v):
    """Vieille toile : trame lâche, taches de terre, bord effiloché plus sombre."""
    q = np.stack([u * 3, v * 9, u * 0], 1).astype(F)
    a = L.fbm(q, 1.2, 4, 3)
    w = .5 + .25 * np.sin(u * math.tau * 26) + .25 * np.sin(v * math.tau * 72)
    c = L.mix((104, 96, 82), (150, 142, 124), np.clip(.45 + .5 * a + .3 * (w - .5), 0, 1))
    c = L.mix(c, (72, 58, 44), L.step(.10, .55, a + .55 * v) * .65)
    return L.mix(c, (58, 48, 40), np.maximum(L.step(.12, .02, np.minimum(u, 1 - u)), L.step(.90, 1.0, v)) * .7)


def lambeau(bag, mat, foot, way, long, wide, seed=1, n=9):
    """Bande de toile déchirée qui flotte derrière : ondule, se tord, finit en pointes."""
    rnd = np.random.default_rng(seed)
    way = L.unit(way)
    side = L.unit(np.cross(way, [0, 1, .2]))
    t = np.linspace(0, 1, n)
    up = np.cross(side, way)
    a, f_ = rnd.uniform(0, 6), rnd.uniform(5.5, 8.5)
    line = np.asarray(foot, float) + way * (long * t)[:, None] + up * (.10 * long * np.sin(a + t * f_) * t)[:, None] + side * (.07 * long * np.sin(a * 2 + t * 4) * t)[:, None]
    w = wide * np.interp(t, [0, .15, .7, 1], [.45, 1, .85, .45]) * (1 + rnd.uniform(-.22, .22, n))
    cols = np.linspace(-1, 1, 5)
    P = []
    for i in range(n):
        tw = .8 * math.sin(a + t[i] * 5)
        s_ = side * math.cos(tw) + up * math.sin(tw)
        P.append([line[i] + s_ * w[i] * .5 * c + up * .006 * math.sin(c * 4 + t[i] * 9) for c in cols])
    P = np.array(P)
    jag = rnd.uniform(-.030, .020, 5)
    P[-1] += way * jag[:, None]
    deux_faces(bag, mat, P, np.repeat(t[:, None], 5, 1), np.linspace(0, 1, 5), .003)


# --- 32.3 : la veilleuse des abîmes -----------------------------------------------------------------------------

NUIT = dict(back=(30, 27, 44), belly=(46, 41, 62), mantle=(40, 35, 58), throat=(66, 58, 84), skull=(36, 31, 52), face=(26, 23, 36), cheek=(56, 48, 74), ear=(30, 25, 42), arm=(30, 26, 42), foot=(24, 21, 32), tips=.55)
NUITS = At.Palette.of((18, 16, 28), (28, 25, 42), (40, 35, 58), (56, 49, 78), (80, 70, 104), root=.60)
ROSE, VIOLET = np.array((214, 70, 176), F), np.array((112, 58, 190), F)


def etoiles(count, seed, fan):
    """Constellation : points lumineux reliés par de fines veines, plus denses vers le bord."""
    rnd = np.random.default_rng(seed)
    if fan:
        r, a = rnd.uniform(.22, .90, count) ** .8 * .60, (rnd.uniform(.04, .96, count) - .5) * 1.5
        pts = np.stack([r * np.sin(a), r * np.cos(a), a * 0], 1).astype(F)
    else:
        pts = np.stack([rnd.uniform(.06, .52, count), rnd.uniform(.05, .31, count), np.zeros(count)], 1).astype(F)
    size = rnd.uniform(.0022, .0062, count)
    links = []
    for i in range(count):
        d = np.linalg.norm(pts - pts[i], axis=1)
        for j in np.argsort(d)[1:3]:
            if d[j] < .16:
                links.append((i, j))

    def marks(c, u, v, q):
        dots, thread = np.zeros(len(q), F), np.zeros(len(q), F)
        for p_, s in zip(pts, size):
            d = np.linalg.norm(q - p_, axis=1)
            dots = np.maximum(dots, L.step(s * 1.15, s * .6, d))
            dots = np.maximum(dots, .42 * np.exp(-(d / (s * 2.6)) ** 2))
        for i, j in links:
            d, _ = L.seg_dist(q, pts[[i, j]])
            thread = np.maximum(thread, L.step(.0017, .0006, d))
        tint = L.mix(VIOLET, ROSE, L.step(.25, .85, v + .2 * L.fbm(q, 6, 2, seed)))
        c = L.mix(c, tint * .62, L.step(.70, 1.0, v) * .38 * (.6 + .8 * L.fbm(q, 14, 3, seed + 2)))              # le bord s'allume
        c = L.mix(c, tint * .72, thread * .85)
        return L.mix(c, np.minimum(tint * 1.05 + 26, 236), dots)
    return marks


def veilleuse(b, dressed, hd, p, cut, end):
    """Dedans des oreilles et pointe des doigts luisants, poussière d'étoiles dans la fourrure."""
    def ear(u, v):
        x = np.abs(u - .5) * 2
        q = np.stack([(u - .5) * (2.2 + 3 * v), v * 4.2 + .5 * x, u * 0], 1).astype(F)
        vein = L.ridges(q + .16 * L.fbm(q, 2, 2, 8)[:, None], 1.5, 2, 4)
        c = L.mix((72, 26, 82), (150, 48, 130), np.clip(1.0 - x * 1.1 + .3 * v, 0, 1))
        c = L.mix(c, (226, 112, 190), L.step(.80, .97, vein) * .8)
        return L.mix(c, (30, 18, 44), L.step(.72, 1.0, x) * .85)
    b.swatches['lueur_pavillon'] = T.Swatch(ear, .20, .07, 1.3, unit=True, shade=1.0)
    b.swatches['lueur_etoile'] = T.Swatch(M.flat_tile((150, 62, 150), (196, 110, 186), 3), .02, .02, 1.0, unit=True, shade=1.0)
    bag = L.Kitbag()
    for side in (1, -1):
        foot, P, out, wide = oreille(side, p)
        full = L.spline(np.array(P), 41)
        line = full[np.linspace(7, 34, 9).astype(int)] + out * .0082
        t = np.linspace(0, 1, 9)
        w = np.interp(t, [0, .14, .35, .7, 1], [.04, .34, .60, .48, .05]) * wide
        s_ = np.cross(L.unit(P[3] - foot), out)
        grid = np.stack([line + s_ * (w * a)[:, None] + out * (.0075 + .0025 * a * a) for a in (-1, -.5, 0, .5, 1)], 1)
        pts = np.stack([hd.pts(grid[:, j]) for j in range(5)] + [hd.pts(grid[:, 2] - out * .004)], 1)
        bag.grid('lueur_pavillon', pts, t, np.array([0, .25, .5, .75, 1.0, .5, 0]), closed=True)
    trunk = dressed['corps'][0]
    rnd = np.random.default_rng(8)
    for j in range(26):                                                                                        # étoiles dans le manteau
        z = rnd.uniform(-.17, .20)
        k = 1 if j % 2 else -1
        q = trunk.cast((k * rnd.uniform(.02, .11), .30, z), (0, -1, 0)) if j % 3 else trunk.cast((k * .3, rnd.uniform(-.03, .07), z), (-k, 0, 0))
        if q is not None:
            n = trunk.normal(q, .008)[0]
            R.etoile(bag, 'lueur_etoile', q, n, (0, .3, 1), rnd.uniform(.0050, .0105), .0075, rnd.uniform(0, 1.5))
    b.bag('corps', bag, angle=60)
    for side, end_ in ((1, 'd'), (-1, 'g')):
        bag, m = L.Kitbag(), (np.ones(3) if side > 0 else MIRROR)
        for line in FINGERS[1:]:
            K.ball(bag, 'lueur_etoile', (WING['shoulder'] + line[-1]) * m, .0072, rows=4, sides=6)
        b.bag('main_' + end_, bag, angle=60)
        b.lamp('main_' + end_, (WING['shoulder'] + np.array([.72, .05, .06])) * m, (.92, .36, .95), .85, 1.6)
        b.lamp('aile_' + end_, (WING['shoulder'] + np.array([.24, .10, .16])) * m, (.62, .34, 1.0), .55, 1.3)


MODELS = {
    '32.1': dict(colors=ROUSSE, palette=ROUSSES, ruff=1.15, head=1.06, snout=.098, eye_at=(.0385, .0140, .0520), eye_r=.0158, eye=((176, 104, 26), (92, 44, 12)), open=.72, slant=.14, ear=(.112, .034, .48, .12), folds=4, nicks=((-1, .62, .85),), torn=.35, jaw=.40,
                 finger=((44, 30, 25), (82, 58, 46)), skin_web=((26, 18, 17), (60, 37, 30), (108, 64, 44), (22, 13, 12)), after=rousse),
    '32.2': dict(colors=BLEME, palette=BLEMES, ruff=1.25, hair=.55, head=1.08, bulk=.90, ribs=5, snout=.052, muzzle=1.12, nose='feuille', leaf=((84, 50, 52), (142, 94, 88), (176, 130, 116)), eye_at=(.0375, .0100, .0545), eye_r=.0125, eye=((236, 60, 34), (150, 16, 12)), eye_mat='lueur_oeil', eye_dim=.62, pupil=(.16, .40), open=.62, slant=.42,
                 ear=(.165, .044, .62, .06), folds=7, nicks=((-1, .80, .7), (1, .42, .95), (1, .70, .8)), torn=1.0, jaw=.52, snarl=4, fang=.040, claw=(70, 60, 54), nose_skin=(96, 70, 70), ear_in=(128, 84, 80), ear_hair=(140, 112, 106), rim=(40, 16, 18), hide=peau_bleme, puff=.08, locks=.80,
                 finger=((74, 60, 58), (122, 104, 98)), skin_web=((52, 36, 40), (98, 74, 72), (150, 120, 106), (62, 26, 38)), web_more=dict(ruddy=.8), after=crypte),
    '32.3': dict(colors=NUIT, palette=NUITS, ruff=1.30, head=1.00, snout=.058, muzzle=.98, nose='lance', leaf=((40, 20, 58), (72, 36, 96), (168, 76, 170)), leaf_mat='lueur_feuille', eye_at=(.0375, .0120, .0535), eye_r=.0140, eye=((196, 128, 232), (104, 58, 176)), eye_mat='lueur_oeil', eye_dim=.42, pupil=(.42, .42), open=.86, slant=.10, ear=(.235, .054, .56, .10), folds=8, torn=.15, jaw=.30, snarl=1, fang=.020,
                 claw=(60, 50, 74), nose_skin=(58, 40, 66), ear_in=(74, 40, 80), ear_hair=(96, 70, 110), rim=(14, 11, 20), finger=((24, 20, 36), (56, 46, 78)), web='lueur_voile', skin_web=((8, 7, 16), (17, 12, 32), (34, 18, 54), (40, 18, 58)), web_more=dict(ruddy=.3, edge=(60, 22, 70)),
                 marks_aile=etoiles(26, 5, False), marks_main=etoiles(46, 8, True), after=veilleuse),
}

if __name__ == '__main__':
    chauve_souris(sys.argv[2], MODELS[sys.argv[3]]).finish()
