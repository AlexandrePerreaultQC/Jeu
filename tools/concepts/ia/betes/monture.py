"""Ce que partagent les montures (PNJ 35 à 38) : le corps, la tête, les jambes, la robe et les crins
d'un vrai cheval. Le harnais et la selle sont dans harnais.py ; chaque monture a son script
(poney.py, chevaux.py, coursier.py, destrier.py).

Tout est décrit sur le cheval du jeu (« horse » : 1,46 m au dos), puis mis aux cotes de chaque bête."""
import math

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import opus_atours as K
import opus_matieres as M
import parures as R
import pelage
import tetes
import visages

EYE, EYE_R, GAZE = (.0640, .0410, .2060), .0245, (.91, .07, .40)
DROP = -.86                                                              # la tête pend sous l'horizontale (rad)
MUZZLE = .600                                                            # de la nuque au bout du nez


class Cotes:
    """Du cheval de référence à la bête : x, y, z en mètres sur la référence."""

    def __init__(self, b):
        self.b, self.X, self.Y, self.Z, self.lo = b, b.wide / .60, b.deep / .66, b.long / 1.65, b.leg
        self.t = b.thick / .165
        o, r = b.s['neck']
        self.poll = b.neck + np.array([0, r, -o], float)
        self.head = (b.s['head'][2] + b.s['snout'][2]) / .62

    def __call__(self, x, y, z):
        return np.array([x * self.X, self.lo + (y - .80) * self.Y, z * self.Z])

    def pts(self, rows):
        return np.array([self(*q) for q in rows])

    def r(self, *r):
        return np.array(r, float) * [self.X, self.Y, self.Z]


# --- Sculpture --------------------------------------------------------------------------------

BARREL = [  # place, milieu, demi-largeur, dessus, dessous
    (-.800, 1.130, .100, .090, .110), (-.740, 1.135, .172, .190, .200), (-.600, 1.150, .228, .300, .300), (-.380, 1.145, .256, .326, .335), (-.080, 1.135, .280, .296, .328),
    (.200, 1.145, .280, .286, .305), (.440, 1.165, .262, .300, .262), (.640, 1.170, .248, .286, .248), (.790, 1.150, .205, .232, .215), (.885, 1.120, .115, .142, .150)]
NECK = [  # hauteur et avancée (parts de l'encolure), recul (m), demi-largeur, dessus (crinière), dessous (gorge)
    (-.24, 0, .220, .150, .225, .200), (.10, .06, .050, .146, .222, .190), (.34, .26, .010, .118, .196, .165), (.60, .54, .0, .092, .166, .140), (.82, .80, .006, .080, .130, .125), (.945, .96, .020, .064, .085, .112)]
NUQUE = [(.82, .80, .006, .078, .108, .128), (.945, .96, .020, .062, .044, .112)]              # les deux dernières, plus fines sous les têtes de visages.py


def encolure(b, q, p, less=0.0, rows=None):
    """Lignes de l'encolure : points, demi-largeurs, dessus, dessous (mètres de la bête)."""
    out, rise = b.s['neck'][0], b.s['neck'][1]
    n, arch, s = p.get('neck', 1.0), p.get('arch', 1.0), q.head * p.get('head', 1.0)
    P, W, U, D = [], [], [], []
    table = NECK[:-2] + NUQUE if p.get('visage') else NECK
    for u, v, w, wide, up, down in table[slice(*rows) if rows else slice(None)]:
        k = np.interp(u, [.1, .8], [0, 1])                                       # du corps à la tête : l'échelle passe de l'un à l'autre
        X, Y = q.X * (1 - k) + s * k, q.Y * (1 - k) + s * k
        full = 1 + (n - 1) * np.interp(u, [-.2, .3, .9], [.3, 1, .4])
        crest = 1 + (arch - 1) * np.interp(u, [0, .45, .85], [.4, 1, .5])
        thin = less[len(P)] if np.ndim(less) else less
        P.append(b.neck + np.array([0, u * rise, -v * out + w * q.Z]))
        W.append(wide * X * full - thin), U.append(up * Y * full * crest - thin), D.append(down * Y * full - thin)
    return np.array(P), np.array(W), np.array(U), np.array(D)


UP_NECK = (0, .55, .83)
PLONGEE, BOULE, CREUX = .15, .020, .015                                  # au delà de la coupe, la peau plonge sous l'autre pièce ; la boule dépasse un peu l'encolure ; le creux de la gorge reste au tronc
SOUCHE = (.065, 1.6)                                                     # le bas de l'encolure ne tourne presque pas (NECK.from, beast_flex.gd) : sa peau descend loin sous le tronc avant de finir (marge, longueur)
RETRAIT = (.020, .12)                                                    # le tronc, lui, s'enfonce toujours plus sous l'encolure qui plie : à partir de cette hauteur, de cette pente


def coupe(b, q, p):
    """Où l'encolure se coupe, à la hauteur du pivot : centre, axe, dessus, demi-largeur, hauteurs."""
    P, *R = encolure(b, q, p)
    C_, (W, U, D) = L.spline(P, 96), [L.spread(v, 96) for v in R]
    k = int(np.argmin(np.linalg.norm(C_ - b.neck, axis=1)))
    ax = L.unit(C_[k + 1] - C_[k - 1])
    up = np.array(UP_NECK, float)
    return C_[k], ax, L.unit(up - ax * (up @ ax)), W[k], U[k], D[k]


def rotule(b, q, p, trunk, head):
    """Le corps et l'encolure, sculptés d'un bloc, sont coupés au pivot : au repos la peau est la même des
    deux côtés, sans marche. Sous la peau, chaque pièce finit en boule autour du pivot : la tête se baisse
    ou se tourne sans que rien ne dépasse."""
    o, ax, up, w, u, d = coupe(b, q, p)
    full, neck = trunk.copy(), trunk.copy()
    neck.d[:] = 1.0
    neck.loft(*encolure(b, q, p), .0001, 48, up=UP_NECK)

    def cut(field, h, own, front):
        """La pièce garde la peau h de son côté, et sa boule de l'autre côté ; own : distance à l'encolure."""
        X, Y, Z = np.meshgrid(*field.ax, indexing='ij', sparse=True)
        c = (Y - o[1]) * ax[1] + (Z - o[2]) * ax[2]
        a = (Y - o[1]) * up[1] + (Z - o[2]) * up[2]
        room, long = (BOULE, 1.05) if front else SOUCHE
        side, top, deep = w + room, np.where(a > 0, u, d) + room, w * long
        r = np.sqrt((X / side) ** 2 + (a / top) ** 2 + (c / deep) ** 2)
        ball = r * (r - 1) / (np.sqrt((X / side ** 2) ** 2 + (a / top ** 2) ** 2 + (c / deep ** 2) ** 2) + 1e-6)
        head_side = np.minimum(c, (CREUX - own) * 2)                              # > 0 : la peau appartient à la tête
        out = head_side if front else -head_side
        dive = PLONGEE * out + (RETRAIT[1] * np.maximum(c - RETRAIT[0], 0) if front else 0)
        return np.where(out > 0, np.maximum(h + dive, np.where((c > 0) == front, ball, -1)), h).astype(F)

    X, Y, Z = np.meshgrid(*head.ax, indexing='ij')
    lo, hi = (np.array([v[i] for v in full.ax]) for i in (0, -1))
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)
    inside = np.all((P > lo + .01) & (P < hi - .01), 1) & ((P - o) @ ax < .26)
    h, own = np.full(len(P), 1.0, F), np.full(len(P), 1.0, F)
    h[inside], own[inside] = full.value(P[inside]), neck.value(P[inside])
    trunk.d[:] = cut(trunk, full.d, neck.d, True)
    head.d[:] = np.minimum(head.d, cut(head, h.reshape(head.d.shape), own.reshape(head.d.shape), False))


def tronc(b, q, p):
    f = vol((-.42 * q.X, .42 * q.X), (q.lo - .22, b.hi + .34), (min(-1.02 * q.Z, b.neck[2] - .38), 1.06 * q.Z), .0074)
    k, c, w = p.get('bulk', 1.0), p.get('chest', 1.0), p.get('withers', 1.0)
    rows = np.array(BARREL)
    f.loft(q.pts([(0, y, z) for z, y, *_ in rows]), rows[:, 2] * q.X * k, rows[:, 3] * q.Y, rows[:, 4] * q.Y * c, .03, 56)
    f.loft(*encolure(b, q, p), .09, 48, up=UP_NECK)                                              # encolure, coupée ensuite (rotule)
    m = lambda at, r, k_=.05, rot=None, both=True: f.ell(q(*at), q.r(*r), k_, rot, both=both)
    m((0, 1.418, -.460), (.056, .108 * w, .230), .07, None, False)                              # garrot
    m((.150, 1.190, -.560), (.090 * k, .260, .140), .06, (.30, 0, .10))                          # épaule
    m((.160, 1.090, -.705), (.066 * k, .090, .070), .045)                                        # pointe de l'épaule
    m((.158, .990, -.620), (.078 * k, .140, .120), .06)                                          # bras
    m((.092, 1.060, -.735), (.082 * k * c, .130, .072), .045)                                    # pectoraux
    m((.062, .975, -.700), (.062 * c, .095, .070), .035)
    m((.146, 1.225, .550), (.112 * k, .200, .215), .06, (-.12, 0, 0))                            # croupe
    m((.150, 1.075, .670), (.108 * k, .235, .170), .06, (-.10, 0, 0))                            # cuisse
    m((.090, 1.120, .780), (.080 * k, .175, .076), .05)                                          # fesse
    m((0, 1.360, .850), (.046, .056, .085), .05, None, False)                                    # attache de la queue
    line = lambda pts, wide, deep, both=True: f.stroke(q.pts(pts), wide, deep, 0, .6, 18, both=both)
    line([(.245, 1.40, -.40), (.280, 1.22, -.375), (.280, 1.02, -.43), (.24, .90, -.50)], .052, .015)           # derrière l'épaule
    line([(.255, 1.40, .27), (.272, 1.20, .33), (.250, .98, .40)], .058, .015)                                   # flanc
    line([(.150, 1.30, -.74), (.205, 1.20, -.690), (.232, 1.36, -.58)], .036, .010)                              # épaule et encolure
    line([(.250, 1.26, .62), (.245, 1.08, .77), (.190, .98, .83)], .032, .010)                                   # raie de misère
    line([(0, 1.16, -.86), (0, 1.02, -.83), (0, .90, -.76)], .034, .018, False)                                  # sillon du poitrail
    line([(0, 1.47, .40), (0, 1.47, .62), (0, 1.42, .80)], .050, .008 * p.get('double', 1.0), False)             # croupe double
    for j in range(5):                                                                             # côtes, à peine
        z = -.26 + .10 * j
        line([(.285, 1.30, z), (.300, 1.12, z + .02), (.27, .94, z + .035)], .030, .0028 * p.get('ribs', 1.0))
    return f


def oreille(side, p):
    """Cornet : pied, deux points du dos, pointe ; et le sens de l'ouverture."""
    if p.get('visage'):
        return visages.oreille(side, visages.visage(p['visage']), p)
    foot = np.array([.0460 * side, .0760, .0040])
    s, back, open_ = p.get('ear', 1.0), p.get('ear_back', 0.0), p.get('ear_open', 0.0)
    ax = L.unit(np.array([(.16 + .30 * open_) * side, .74 - .25 * back, -.67 - .45 * back]))
    out = L.unit([.50 * side, .35, .80 - 1.2 * back])
    out = L.unit(out - ax * (out @ ax))
    side_ = np.array([side, 0, 0.0])
    P = [foot, foot + ax * .050 * s + side_ * .010 * s, foot + ax * .105 * s + side_ * .011 * s, foot + ax * .158 * s - side_ * .004 * s]
    return foot, P, out


def tete(b, q, p):
    """Encolure et tête : front large, œil sur le côté, chanfrein, naseaux ouverts, ganache ronde."""
    if p.get('visage'):
        return *visages.tete(b, q, p, encolure(b, q, p), UP_NECK, DROP), tetes.charniere((-.070, .20), 0.0)
    s = q.head * p.get('head', 1.0)
    o = b.neck
    f = vol((-.30 * q.X, .30 * q.X), (o[1] - .46 * q.Y, q.poll[1] + .36), (q.poll[2] - .62 * s, o[2] + .42 * q.Z), .0062)
    hd = At.Tete(f, q.poll + np.array([0, -.010, .015]), DROP + p.get('pitch', 0.0), s)
    hd.v, hd.oeil, hd.oeil_r, hd.regard = None, EYE, EYE_R, GAZE
    P, *R = encolure(b, q, p)
    f.loft(L.spline(P, 48)[18:], *(L.spread(v, 48)[18:] for v in R), .04, 30, up=UP_NECK)
    hd.loft([(0, .006, -.030), (0, .000, .070), (0, -.010, .180), (0, -.004, .300), (0, .000, .410), (0, -.004, .500), (0, -.012, .560), (0, -.018, .594)],
            [.052, .0800, .0880, .0650, .0500, .0490, .0510, .0360], [.060, .0860, .0930, .0720, .0570, .0480, .0420, .0230], [.080, .1150, .1280, .0980, .0720, .0620, .0520, .0300], .018, 52)
    hd.ell((.0520, -.0700, .1500), (.0340, .0800, .0880), .025, both=True)                                       # ganaches
    hd.ell((0, .0620, .1250), (.0640, .0290, .0900), .025)                                                       # front
    hd.ell((.0530, .0640, .2000), (.0250, .0120, .0460), .022, (.10, .22, -.40), both=True)                      # arcade
    hd.path([(.0790, .0040, .2500), (.0700, -.0040, .3200), (.0570, -.0090, .3900)], [.0120, .0095, .0060], .012, both=True)      # crête de la joue
    hd.path([(0, .0580, .2600), (0, .0490, .3700), (0, .0370, .4800)], [.0250, .0200, .0150], .016)              # os du nez
    hd.stroke([(.0600, .0400, .2700), (.0520, .0290, .3700), (.0470, .0180, .4600)], .0200, .0055, 0, .6, 16, both=True)
    hd.ell((.0400, .0080, .5500), (.0215, .0270, .0360), .012, (0, .25, 0), both=True)                           # ailes du nez
    hd.path([(.0480, .0250, .5360), (.0605, .0070, .5500), (.0560, -.0130, .5640), (.0430, -.0090, .5770)], [.0066, .0086, .0076, .0058], .006, both=True)
    hd.ell((.0510, .0040, .5620), (.0165, .0190, .0200), .003, (0, .5, .25), 'cut', both=True)                   # naseau
    hd.ell((0, -.0300, .5830), (.0400, .0250, .0240), .014)                                                      # lèvre du haut
    jaw = p.get('jaw', 0.0)
    low = tetes.charniere((-.070, .20), jaw)
    hd.path([low(0, -.0600, .400), low(0, -.0590, .500), low(0, -.0560, .555)], [.0310, .0290, .0250], .012, flat=((0, 1, 0), .72))
    hd.ell(low(0, -.0640, .5420), (.0310, .0210, .0300), .012)                                                   # menton
    if jaw:
        hd.loft([(0, -.050, .660), (0, -.049, .540), (0, -.050, .470)], [.040, .034, .012], [.010 + .10 * jaw, .010 + .05 * jaw, .003], [.010 + .16 * jaw, .010 + .06 * jaw, .003], .004, 16, 'cut')
    lips = [f.line(hd.pts([(k * x, y, z) for x, y, z in ((0, -.0470, .5960), (.0270, -.0490, .5820), (.0420, -.0510, .5500), (.0470, -.0530, .5050), (.0480, -.0510, .4640))]), 26) for k in (-1, 1)]
    for line in lips:
        f.stroke(line, .0062 * s, .0052 * s, .0016, .5)
    for side in (1, -1):                                                                                         # le pied de l'oreille ; le cornet est un maillage à part
        foot, P, _ = oreille(side, p)
        hd.path([foot * 1.0, foot * .75 + P[1] * .25], [.0230, .0190], .014)
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.14, p.get('open', .82), p.get('slant', -.04), .0052, .020, brow=p.get('brow', .45))
    return f, hd, lips, low


def gouttiere(b, q, p, field):
    """Gouttière de la jugulaire, de la gorge à l'épaule."""
    P, W, _, D = encolure(b, q, p)
    side = lambda i, share, drop: P[i] + np.array([W[i] * share, 0, 0]) - np.array(UP_NECK) * D[i] * drop
    field.stroke([side(1, .95, .45), side(2, .95, .50), side(3, .95, .50), side(4, .92, .45)], .034, .010, 0, .6, 24, both=True)


def jambe(b, q, front, p):
    """Avant-bras musclé, genou plat ou jarret pointu, canon sec, tendon, boulet, paturon, sabot."""
    n = 'avant' if front else 'arriere'
    hip, knee, sole = (b.joint(n + e) for e in ('', '_bas', '_pied'))
    x, t, fwd = hip[0], q.t * p.get('leg', 1.0), (0, 0, -1)
    w = hip[1] / .86                                                             # recul des os, à la taille de la jambe
    U = lambda s, dz=0.0, dx=0.0: hip + (knee - hip) * s + np.array([dx, 0, dz]) * w
    D = lambda s, dz=0.0, dx=0.0: knee + (sole - knee) * s + np.array([dx, 0, dz]) * w
    m = p.get('muscle', 1.0)
    lo, hi = min(hip[2], knee[2], sole[2]), max(hip[2], knee[2], sole[2])
    up = vol((x - .16 * t, x + .16 * t), (knee[1] - .10, hip[1] + .30 * q.Y), (lo - .20 * t, hi + .24 * t), .0056)
    low = vol((x - .10 * t, x + .10 * t), (-.02, knee[1] + .12), (lo - .12 * t, hi + .16 * t), .0042)
    g = lambda *v: np.array(v, float) * t
    if front:
        # le genou est une rotule : les deux os finissent en boule autour du pivot, il reste rond une fois plié
        up.loft([U(-.36), U(-.12), U(.12, .004), U(.38, .007), U(.66, .009), U(.88, .006), U(1.0, .003)], g(.060, .074 * m, .072 * m, .062 * m, .0470, .0425, .0440), g(.080, .108 * m, .100 * m, .080 * m, .0530, .0465, .0455), g(.090, .118 * m, .108 * m, .080 * m, .0530, .0450, .0440), .03, 46, up=fwd)
        up.ell(U(1.0, .003), g(.0440, .0450, .0450), .006)
        up.ell(U(.02, .070), g(.040, .080, .055), .04)                                                             # coude
        for sx in (1, -1):
            up.stroke([U(.16, .010, sx * .072), U(.45, .018, sx * .058), U(.80, .022, sx * .042)], .020 * t, .007 * t, 0, .6, 18)
        low.loft([D(0, .003), D(.09, .007), D(.24, .012), D(.44, .015), D(.57, .017), D(.655, .020), D(.745, .008), D(.83, -.010)], g(.0470, .0425, .0320, .0290, .0325, .0385, .0320, .0400),
                 g(.0480, .0440, .0325, .0290, .0320, .0360, .0330, .0390), g(.0470, .0430, .0330, .0310, .0360, .0440, .0350, .0380), .012, 50, up=fwd)
        low.ell(D(0, .003), g(.0470, .0480, .0480), .006)
        low.ell(D(.05, .042), g(.0150, .0300, .0170), .030)                                                         # os pisiforme, derrière le genou
        back, bone = .018, ((.07, .040), (.16, .049), (.36, .051), (.58, .058))
    else:
        up.loft([U(-.40), U(-.16), U(.10), U(.34, .006), U(.60, .010), U(.84, .004), U(1.0, -.010), U(1.08, -.014)], g(.070, .088 * m, .088 * m, .074 * m, .052, .0390, .0415, .0360), g(.130, .165 * m, .160 * m, .115 * m, .070, .0480, .0450, .0400), g(.165, .232 * m, .196 * m, .134 * m, .078, .0510, .0540, .0460), .03, 46, up=fwd)
        up.path([U(.42, .092), U(.66, .080), U(.90, .056)], g(.0240, .0170, .0190), .026)                              # corde du jarret
        for sx in (1, -1):
            up.stroke([U(.12, -.020, sx * .086), U(.42, -.006, sx * .066), U(.74, .004, sx * .044)], .022 * t, .007 * t, 0, .5, 18)
        low.loft([D(-.10, -.012), D(0, -.010), D(.10, -.006), D(.24, .004), D(.46, .018), D(.59, .028), D(.672, .034), D(.755, .024), D(.83, .012)], g(.0370, .0435, .0400, .0325, .0305, .0340, .0400, .0330, .0400),
                 g(.0430, .0480, .0430, .0340, .0300, .0330, .0370, .0330, .0390), g(.0500, .0540, .0470, .0360, .0330, .0375, .0450, .0350, .0380), .012, 50, up=fwd)
        low.ell(D(-.035, .046), g(.0230, .0420, .0240), .018)                                                        # pointe du jarret
        back, bone = .0, ((.12, .034), (.36, .048), (.60, .068))
    low.path([D(s, dz) for s, dz in bone], g(*((.0110, .0140, .0115, .0150) if front else (.0140, .0115, .0150))), .012)       # tendon
    for sx in (1, -1):
        low.stroke([D(bone[-3][0] + .02, bone[-3][1] - .014, sx * .036), D(bone[-2][0], bone[-2][1] - .014, sx * .031), D(bone[-1][0], bone[-1][1] - .014, sx * .034)], .012 * t, .0045 * t, 0, .5, 16)
    k = p.get('hoof', 1.0) * t
    high = .086 * k
    dz = (-.024 if front else .010) * w
    foot = vol((x - .14 * k, x + .14 * k), (-.02, high + .060), (sole[2] - .19 * k, sole[2] + .17 * k), .0040)
    ring = lambda y, side, fr, bk, dz_: ((x, y, sole[2] + dz + dz_ * k), side * k, fr * k, bk * k)
    rows = [ring(-.010, .0680, .0880, .0540, -.004), ring(.004, .0675, .0870, .0540, -.004), ring(high * .5, .0585, .0660, .0500, .006), ring(high * .90, .0490, .0480, .0460, .014), ring(high * 1.06, .0450, .0430, .0420, .018), ring(high * 1.30, .0370, .0360, .0360, .026)]
    foot.loft([r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows], [r[3] for r in rows], .004, 34, up=fwd)
    foot.shape(lambda X, Y, Z: -Y, (x - .3, -.05, sole[2] - .4), (x + .3, .014, sole[2] + .4), .0015, 'keep')
    return up, low, foot


def oreilles(b, hd, p, coat):
    """Les deux cornets : dos couvert de poil, dedans sombre bordé de poils pâles."""
    e = p.get('ear', 1.0)
    bag = L.Kitbag()
    t = np.linspace(0, 1, 9)
    wide = np.interp(t, [0, .15, .35, .55, .75, .90, 1], [.0195, .0270, .0360, .0350, .0245, .0120, .0012]) * e ** .5
    deep = np.interp(t, [0, .15, .35, .55, .75, .90, 1], [.0190, .0235, .0250, .0210, .0140, .0070, .0010]) * e ** .5
    open_ = np.radians(np.interp(t, [0, .12, .30, .60, 1], [172, 150, 122, 104, 90]))
    if hd.v:
        c, wide_ = visages.CORNET, hd.v['oreille']['large'] * e ** .5
        wide, deep, open_ = (np.interp(t, c['t'], c[k]) * n for k, n in (('large', wide_), ('creux', wide_), ('ouvert', math.pi / 180)))
    for side in (1, -1):
        foot, P, out = oreille(side, p)
        C_ = L.spline(P, 9)
        ax = L.unit(np.gradient(C_, axis=0))
        o = L.unit(out - ax * (ax @ out)[:, None])
        w = np.cross(ax, o) * side
        rows = []
        for i in range(9):
            f = np.linspace(-open_[i], open_[i], 9)
            ring = lambda k, g: C_[i] + (w[i] * np.sin(g)[:, None] * wide[i] - o[i] * np.cos(g)[:, None] * deep[i]) * k
            inner = np.linspace(open_[i], -open_[i], 7)
            rows.append(np.vstack([ring(1.0, f), ring(.80, inner) + o[i] * .0015]))
        G = np.array([[hd.at(*q) for q in r] for r in rows])
        V = np.concatenate([np.linspace(0, .5, 9), np.linspace(.5 + 1 / 32, 1 - 1 / 32, 7), [1.0]])
        bag.grid('oreille_poil', G, t, V, closed=True, caps=True)
    dark, pale = np.array(p.get('ear_in', (78, 60, 54)), F), np.array(p.get('ear_hair', (132, 118, 100)), F)

    def paint(t):
        n = len(t)
        half = np.full(n, .5, F)
        c = coat(pelage.Poil(P=t.P, N=t.N, s=half, s1=half, s2=half, r=half, r1=half, q=half, h=np.full(n, .012, F), here=t.P, U=t.U)).astype(F)
        if hd.v:
            return visages.dedans_oreille(t, c, dark, pale)
        streak = L.gnoise(np.stack([t.V * 70, t.S * 7, t.P[:, 0] * 9], 1).astype(F), 3)
        v = (t.V - .5) * 2                                                       # dedans : 0 à 1 d'un bord à l'autre
        inside = (t.V > .505) & (t.V < .995)
        edge = np.abs(v * 2 - 1)
        ci = L.mix(dark * .45, dark, L.step(.05, .75, t.S + .25 * edge))
        ci = L.mix(ci, pale, np.clip(L.step(.35, .95, edge + .35 * streak) * L.step(1.0, .55, t.S) * .85, 0, 1))
        c = c * (1 + .20 * streak)[:, None]
        rim = L.step(.045, .012, np.minimum(np.abs(t.V - .5), np.minimum(t.V, 1 - t.V)))
        c = L.mix(c, c * .55, rim * p.get('ear_rim', .7))
        return np.where(inside[:, None], ci, c), .0003 * streak
    b.bag('tete', bag, {'oreille_poil': paint}, angle=80, weight=1.5)


def cils(b, hd, p, long=.017, count=8):
    """Cils : ils adoucissent le regard."""
    if hd.v:                                                                     # de près, des piquants : la paupière sombre suffit
        return
    b.swatches['cil'] = T.Swatch(lambda u, v: np.broadcast_to(np.array(p.get('lash', (24, 19, 18)), F), (len(u), 3)) * (1 + .3 * v)[:, None], .02, .01, .8, unit=True)
    bag = L.Kitbag()
    g = L.unit(np.array([GAZE[0], GAZE[1], GAZE[2]], float))
    e1 = L.unit(np.array([0, 0, 1.0]) - g * g[2])
    e2 = np.cross(g, e1)
    e2 = e2 if e2[1] > 0 else -e2
    for side in (1, -1):
        m = np.array([side, 1, 1.0])
        for j in range(count):
            a = math.radians(28 + 124 * j / (count - 1))
            root = np.array(EYE) + e1 * math.cos(a) * EYE_R * 1.02 + e2 * math.sin(a) * EYE_R * .86 + g * EYE_R * .66
            d = L.unit(g * .9 + e2 * .28 * math.sin(a) + e1 * .5 * math.cos(a) - np.array([0, .10, 0]))
            t_ = L.unit(np.cross(d, e2))
            P = [hd.at(*((root + d * long * k - np.array([0, .16 * long * k * k, 0])) * m)) for k in (0, .55, 1.0)]
            W = hd.way(*(t_ * m))
            G = np.array([[P[0] - W * .0024, P[0] + W * .0024], [P[1] - W * .0017, P[1] + W * .0017], [P[2] - W * .0002, P[2] + W * .0002]]) * 1.0
            up = hd.way(0, 1, 0) * .0006
            G = np.concatenate([G + up, (G - up)[:, ::-1]], 1)
            bag.grid('cil', G, np.array([0, .55, 1.0]), np.array([0, 1, 1, 0, 0]), closed=True)
    b.bag('tete', bag, angle=50)


# --- Robe -----------------------------------------------------------------------------------------

def sens(b, q, hd, p):
    """Sens et longueur du poil : ras sur la tête et les jambes, tourné vers l'arrière sur le corps."""
    k, r = p.get('hair', 1.0), p.get('head_hair', 1.0)
    g, at = pelage.Reperes(), hd.pts
    body = lambda rows, longs, reach, lean=(0, 0, 0): g.ligne(q.pts(rows), np.asarray(longs) * k, reach, lean=lean)
    if hd.v:
        visages.poil(g, hd, r)
    else:
        g.ligne(at([(0, .020, .580), (0, .062, .420), (0, .100, .220), (0, .100, .080), (0, .080, -.040)]), np.array([.010, .014, .018, .022, .030]) * r, .06)
        g.ligne(at([(.045, -.030, .560), (.052, -.030, .420), (.080, -.040, .260), (.080, -.080, .120), (.070, -.100, .010)]), np.array([.010, .015, .020, .024, .032]) * r, .06)
        g.ligne(at([(0, -.085, .520), (0, -.110, .360), (0, -.150, .180), (0, -.140, .040)]), np.array([.012, .018, .026, .034]) * r, .05)
        foot, P, _ = oreille(1, p)
        g.ligne(at([foot, P[1], P[2], P[3]]), np.array([.016, .016, .014, .014]) * r, .035)
    o, out, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    for dy, dz, x in ((.10, .10, .050), (0, .02, .105), (-.12, -.06, .085)):
        g.ligne([o + np.array([x * .8, rise * .90 + dy * .6, -out * .92 + dz]), o + np.array([x, rise * .55 + dy, -out * .52 + dz]), o + np.array([x * 1.4, rise * .12 + dy * 1.2, -out * .08 + dz]), o + np.array([x * 1.8, -.10 + dy, .16 + dz])], np.array([.028, .034, .038, .040]) * k, .13, lean=(0, -.25, 0))
    body([(0, 1.50, -.50), (0, 1.46, -.10), (0, 1.46, .30), (0, 1.46, .60), (0, 1.38, .84)], [.036, .034, .034, .034, .034], .16)
    body([(.25, 1.18, -.70), (.28, 1.16, -.35), (.29, 1.15, .05), (.28, 1.16, .40), (.24, 1.12, .72)], [.036, .036, .036, .034, .034], .17, (0, -.35, 0))
    body([(.20, .92, -.60), (.22, .86, -.20), (.21, .88, .15), (.18, .96, .42)], [.036, .038, .038, .034], .13, (0, -.30, 0))
    body([(0, 1.10, -.92), (0, .95, -.88), (0, .82, -.65), (0, .80, -.10), (0, .88, .35)], [.034, .036, .038, .040, .034], .13, (0, -.25, 0))
    body([(.12, 1.30, .84), (.12, 1.10, .92), (.12, .92, .86)], [.034, .034, .032], .10)
    for n in ('avant', 'arriere'):
        hip, knee, sole = (b.joint(n + e) for e in ('', '_bas', '_pied'))
        g.ligne([hip + [0, .12, 0], hip * .6 + knee * .4, knee], np.array([.034, .028, .018]) * k, .12, lean=(0, 0, .22))
        g.ligne([knee, knee * .5 + sole * .5, sole + [0, .10, 0], sole + [0, .02, 0]], np.array([.018, .015, .018, .016]) * k, .08, lean=(0, 0, .10))
    return g


LISTES = {  # taches blanches du chanfrein : f, demi-largeur
    'bande': ([.05, .12, .20, .34, .48, .56], [0, .034, .026, .016, .018, .024]),
    'etoile': ([.105, .125, .150, .172, .200, .245, .300], [0, .012, .026, .016, .007, .0035, 0]),
    'large': ([.04, .10, .20, .34, .46, .60], [0, .030, .036, .030, .036, .046])}


def robe(b, q, hd, p):
    """Robe d'un cheval. C : base, dessus, dessous, bas des jambes, bout du nez, tour des yeux ;
    pommes : pommelures ; liste : bande blanche du chanfrein ; balzanes : {jambe: hauteur}."""
    C = {k: np.asarray(v, F) if isinstance(v, tuple) else v for k, v in p['colors'].items()}
    o, out, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    crest = np.array([o + [0, rise * .98 + .06, -out * .96 + .06], o + [0, rise * .55 + .17 * q.Y, -out * .45 + .12], o + [0, .22 * q.Y, .14]])

    def coat(t):
        P = wander(t.P, 7, .030, 3)
        H = hd.inv(wander(t.P, 26, .008, 5))
        x, y, z = np.abs(P[:, 0]) / q.X, (P[:, 1] - q.lo) / q.Y + .80, P[:, 2] / q.Z
        head = visages.masque(H) if hd.v else L.step(-.05, .02, H[:, 2]) * L.step(-.24, -.18, H[:, 1]) * L.step(-.55 * q.Z, -.75 * q.Z, P[:, 2])
        n = L.fbm(t.P, 5, 3, 8)
        c = np.full((len(P), 3), C['base'], F)
        c = L.mix(c, C['top'], L.step(1.18, 1.44, y + .12 * n) * (1 - head) * .85)
        c = L.mix(c, C['under'], L.step(1.02, .84, y + .05 * n) * L.step(.62, .74, y) * L.step(-.78, -.55, z) * L.step(.62, .42, z) * .85)
        if C.get('pommes'):                                                                          # pommelé : ronds clairs, mailles sombres
            e1, e2, k = L.cells(t.P + .02 * L.fbm(t.P, 9, 2, 6)[:, None], 10.5, 11)
            rump = np.maximum(near(t.P, q(.15, 1.20, .55), q.r(.30, .34, .42), .6, True), .75 * near(t.P, q(.15, 1.10, -.20), q.r(.30, .36, .60), .7, True))
            ring = L.step(.42, .16, e1) * L.step(.05, .22, e2 - e1)
            c = L.mix(c, C['pomme'], ring * rump * float(C['pommes']) * (1 - head))
            c = L.mix(c, C['maille'], (1 - ring) * L.step(.16, .04, e2 - e1) * rump * .55 * float(C['pommes']) * (1 - head))
        leg = L.step(.62, .40, y * .8 / b.leg if b.leg < .8 else y) * L.step(b.leg * 1.02, b.leg * .80, P[:, 1])
        c = L.mix(c, C['leg'], leg * C.get('legs', 1.0))
        c = L.mix(c, C['skull'], head * .9)
        c = L.mix(c, C['cheek'], head * L.step(-.02, -.07, H[:, 1]) * L.step(.42, .28, H[:, 2]) * .7)
        c = L.mix(c, C['muzzle'], visages.bout_du_nez(H) if hd.v else L.step(.455, .555, H[:, 2] - .25 * np.maximum(H[:, 1], 0)) * L.step(-.14, -.11, H[:, 1]))
        d = np.linalg.norm((np.stack([np.abs(H[:, 0]), H[:, 1], H[:, 2]], 1) - np.array(hd.oeil, F)) / np.array([.055, .043, .056], F), axis=1)
        c = L.mix(c, C['ring'], L.step(1.0, .55, d) * head * .8)
        if C.get('liste'):                                                                           # liste : large au front, étroite au nez
            w = np.interp(H[:, 2], *LISTES[C.get('forme', 'bande')]).astype(F) * F(C['liste'])
            c = L.mix(c, C['blanc'], L.step(w + .006, w - .006, np.abs(H[:, 0]) + (.005 if hd.v else .010) * L.fbm(t.P, 30, 2, 4)) * L.step(.02, .05, H[:, 1]) * head)
        for name, tall in C.get('balzanes', {}).items():
            on = L.step(0, .02, P[:, 2]) if name.startswith('arriere') else L.step(0, -.02, P[:, 2])
            c = L.mix(c, C['blanc'], L.step(tall + .012, tall - .012, P[:, 1] + .020 * n) * on)
        if C.get('raie'):                                                                            # raie de mulet
            c = L.mix(c, C['raie_c'], L.step(.040, .020, x) * L.step(1.40, 1.45, y) * L.step(-.72, -.60, z) * float(C['raie']))
        d2, _ = L.seg_dist(t.P, L.spline(crest, 20))
        c = L.mix(c, C['mane'], L.step(.075, .035, d2) * .9)                                          # sous la crinière
        if 'marks' in p:
            c = p['marks'](t, c, H, x, y, z)
        tips = L.step(.60, .95, t.s1) * L.step(.45, .70, t.r1)
        gloss = L.step(.25, .80, t.N[:, 1]) * L.step(1.0, .86, t.N[:, 1]) + .45 * L.step(.80, 1.0, t.N[:, 1])
        gloss *= (.75 + .5 * L.fbm(np.stack([P[:, 0] * 3, P[:, 1] * 9, P[:, 2] * 3], 1).astype(F), 1.0, 2, 13)) * (1 - leg)
        c = c * (1 + C.get('tips', .08) * (tips - .4 * L.step(.5, .2, t.s1)) + .06 * (t.q - .5))[:, None]
        return c * (1 + C.get('sheen', .18) * gloss)[:, None] + np.array(C.get('gloss', (13, 14, 15)), F) * gloss[:, None]
    return coat


# --- Crins -------------------------------------------------------------------------------------------

def crete(b, q, hd, field, n=30, t0=0.0, t1=1.0):
    """n points sur le haut de l'encolure, de la nuque au garrot, posés sur la peau."""
    P, _, U, _ = b.encolure
    way = L.unit(np.array(UP_NECK, float))
    top = L.spline(np.vstack([[hd.at(0, .10, -.02)], (P + way * U[:, None])[4:1:-1], [b.neck + [0, .16, .30 * q.Z]]]), 60)
    top = top[(np.linspace(t0, t1, n) * 59).astype(int)]
    out = []
    for k, p in enumerate(top):
        d = way if k < n * .8 else L.unit(way + [0, .6, 0])
        h = field.cast(p + d * .12, -d, .5)
        out.append(p if h is None else h)
    return K.smooth_line(np.array(out), 2)


def meche(bag, mat, P, W, up, keel=.28, rnd=None, closed=False, span=.55, kind=0):
    """Une mèche de crins : deux pans autour d'une arête (et le dessous si closed) ; kind : teinte de
    l'échantillon (At.Meches)."""
    T_, N, B = L.frames(P, up)
    f = L.arc_length(P)
    f = f / max(f[-1], 1e-6)
    a = rnd.uniform(0.0, 1.0 - span)
    b_ = a + span
    if rnd.random() < .5:
        a, b_ = b_, a
    W = np.asarray(W)[:, None]
    rows = [P - B * W / 2, P + N * W * keel, P + B * W / 2] + ([P - N * W * keel * .5] if closed else [])
    V = [a, (a + b_) / 2, b_] + ([(a + b_) / 2, a] if closed else [])
    bag.grid(mat, np.stack(rows, 1), f * .98 + T.VARIANT * kind, np.array(V), closed=closed)


PROFIL = np.array([.46, 1.0, .96, .80, .52, .05])


def pendre(bag, mat, field, roots, lengths, widths, normals, out=.010, steps=5, sway=.2, lead=.8, seed=1, closed=False, keel=.26, gravity=.85, kinds=(0,), curl=0.0, guide=None, fall=(0, -1, 0)):
    """Mèches de crins qui pendent en suivant le corps sans le traverser. kinds : teintes tirées au
    sort ; curl : ondulation ; guide(points) -> points : garde les mèches à leur place ; fall : sens où
    elles tombent (ou où le vent les couche)."""
    g = np.random.default_rng(seed)
    p, nor = np.asarray(roots, float).reshape(-1, 3), np.asarray(normals, float)
    n = len(p)
    if n == 0:
        return
    ln = np.broadcast_to(np.asarray(lengths, float), (n,)) * g.uniform(.82, 1.16, n)
    wd = np.broadcast_to(np.asarray(widths, float), (n,)) * g.uniform(.75, 1.25, n)
    down = L.unit(np.asarray(fall, float))
    bend = np.array([0, 0, 1.0]) if abs(down[1]) > .6 else L.unit(np.array([0, 1.0, 0]) - down * down[1])      # sens de l'ondulation
    way = L.unit(nor * lead + down * (1 - lead * .5) + g.normal(0, .16, (n, 3)))
    side = g.normal(0, 1, (n, 3)) * np.array([1, .2, 1])
    phase = g.uniform(0, math.tau, n)
    pts, ups = [p - nor * .010], [nor]
    gap = out * g.uniform(.5, 1.7, n)
    for k in range(steps):
        way = L.unit(way * .6 + down * gravity + side * sway * math.sin((k + 1) * 1.7) * .5)
        q = pts[-1] + way * (ln / steps)[:, None] + bend * (np.sin(phase + k * (1.5 if abs(down[1]) > .6 else .85)) * curl * ln / steps)[:, None]
        v, m = field.value(q).astype(float), field.normal(q, .012).astype(float)
        q = q + m * np.clip(gap - v, 0, .06)[:, None]
        q = guide(q) if guide else q
        pts.append(q)
        ups.append(L.unit(ups[-1] * .5 + np.where(np.abs(v)[:, None] < .09, m, ups[-1])))
    pts, ups = np.stack(pts, 1), np.stack(ups, 1)
    prof = np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(PROFIL)), PROFIL)
    for i in range(n):
        meche(bag, mat, pts[i], wd[i] * prof, ups[i], keel, g, closed, kind=int(kinds[g.integers(len(kinds))]))


def derriere(hd, y=(-.30, .085), room=(.045, .030)):
    """Garde les mèches derrière la joue : aucune ne tombe sur l'œil (voir pendre)."""
    def guide(P):
        H = hd.inv(P)
        far = np.interp(H[:, 1], y, room)
        H[:, 2] = np.where(np.abs(H[:, 0]) > .02, np.minimum(H[:, 2], far), H[:, 2])
        return hd.pts(H)
    return guide


def criniere(b, bag, mat, field, line, long, wide=.044, rows=3, side=-1, seed=1, steps=5, lift=.010, sway=.24, both=.0, wave=.22, kinds=((0, 1), (1, 2), (2, 3, 1)), curl=.10, many=1.7, guide=None, fall=(0, -1, 0)):
    """Crinière qui retombe d'un côté (side) en suivant l'encolure : une couche de mèches larges et
    fermées, puis des couches fines et plus claires. long : longueur le long de la ligne (nombre ou
    liste) ; both : part des mèches qui tombent de l'autre côté ; wave : elles se groupent en vagues."""
    rnd = np.random.default_rng(seed)
    n0 = len(line)
    for r in range(rows):
        n = n0 if r == 0 else int(n0 * many)
        at = np.linspace(0, n0 - 1, n) + (rnd.uniform(-.4, .4, n) if r else 0)
        q = np.stack([np.interp(at, np.arange(n0), line[:, k]) for k in range(3)], 1)
        q = q + np.stack([side * (.002 + .006 * r) * np.ones(n), -.002 * r * np.ones(n), np.zeros(n)], 1)
        way = np.where(rnd.random(n) < both, -side, side)
        flat = np.interp(at / max(n0 - 1, 1), [0, .14], [.15, 1.0])                               # couchées derrière les oreilles
        nor = L.unit(np.stack([way * rnd.uniform(.8, 1.1, n), (rnd.uniform(.35, .65, n) + .10 * (rows - r)) * flat, rnd.uniform(-.15, .15, n)], 1))
        ln = np.interp(at, np.linspace(0, n0 - 1, len(np.atleast_1d(long))), np.atleast_1d(np.asarray(long, float))) if np.ndim(long) else np.full(n, float(long))
        clump = 1 + wave * np.sin(at * 1.05 + r * 2.1 + seed) + .5 * wave * np.sin(at * 2.3 + seed * 1.7)
        pendre(bag, mat, field, q, ln * clump * (1 - .10 * r) * (rnd.uniform(.72, 1.06, n) if r else 1), wide * (1.15 if r == 0 else .56), nor, lift + .006 * r, steps, sway, .85, seed + r, r == 0, .26, .85, kinds[min(r, len(kinds) - 1)], curl, guide, fall)


def arete(bag, mat, line, r=.013, kinds=1):
    """Racines de la crinière : un bourrelet de crins couché sur la crête, qui cache le départ des mèches."""
    n = len(line)
    L.tube(bag, mat, line - np.array(UP_NECK) * r * .35, r * np.interp(np.linspace(0, 1, n), [0, .16, .5, .94, 1], [.12, .85, 1.0, .85, .30]), 6, flat=.62, up=UP_NECK, unit=True)


def brosse(b, bag, mat, line, high, wide=.030, seed=1, rows=3, lean=.35, back=.25, closed=True, kinds=((1, 2), (0, 1), (1, 2))):
    """Crinière en brosse : mèches courtes dressées, plus hautes au milieu de l'encolure."""
    rnd = np.random.default_rng(seed)
    n = len(line)
    T_ = L.unit(np.gradient(line, axis=0))                                       # de la nuque au garrot
    ln = L.spread(np.atleast_1d(np.asarray(high, float)) if np.ndim(high) else [high, high], n)
    for r in range(rows):
        x = (r - (rows - 1) / 2) / max((rows - 1) / 2, 1)
        for i in range(n):
            up = L.unit(np.cross(T_[i], [1.0, 0, 0]))
            up = up if up[1] > 0 else -up
            d = L.unit(up + np.array([x * lean, 0, 0]) + T_[i] * (back + rnd.uniform(-.15, .15)))
            p = line[i] + np.array([x * .016, 0, 0]) - up * .012 + T_[i] * rnd.uniform(-.008, .008)
            h = ln[i] * rnd.uniform(.82, 1.12) * (1 - .22 * abs(x))
            t = np.linspace(0, 1, 5)[:, None]
            P = p + d * h * t + (T_[i] * .30 + np.array([x * .10, -.05, 0])) * h * t ** 2.2
            meche(bag, mat, P, wide * rnd.uniform(.8, 1.2) * np.array([.9, 1.0, .86, .55, .06]), np.array([1.0 if x >= 0 else -1.0, .05, 0]), .28, rnd, closed, kind=int(rnd.choice(kinds[r % len(kinds)])))


def natte(bag, mat, P, r, links=8, band=None, tuft=.0, wide=.03, seed=1, flat=.80, up=None, end=.55, tip_mat=None, start=(.9, 1, 1)):
    """Natte : maillons renflés (tuile natte_tile, S du haut en bas), lien au bout et pinceau de crins.
    band : (matière, épaisseur) ; start : grosseur des trois premiers rangs. Rend le bout."""
    n = links * 2 + 1
    Q = L.spline(P, n)
    k = np.linspace(1, end, n) * np.where(np.arange(n) % 2, 1.06, .80)
    k[:3] *= start
    k[-1] = end * .55
    L.tube(bag, mat, Q, r * k, 6, flat=flat, up=up, unit=True)
    tip, d = Q[-1], L.unit(Q[-1] - Q[-3])
    if band:
        L.tube(bag, band[0], [tip - d * r * .9, tip - d * r * .5, tip + d * r * .1, tip + d * r * .5], np.array([.60, .86, .86, .60]) * r * end * band[1] * 1.5, 7, unit=True)
    if tuft:
        rnd = np.random.default_rng(seed)
        for j in range(3):
            a = math.tau * j / 3 + rnd.uniform(-.3, .3)
            side = np.array([math.cos(a), 0, math.sin(a)]) * .22
            t = np.linspace(0, 1, 4)[:, None]
            meche(bag, tip_mat or mat, tip + (d + side) * tuft * t - side * tuft * t * t * .5, wide * np.array([.6, 1.0, .8, .06]), L.unit(side + (0, .05, 0)), .3, rnd, True, kind=1)
    return tip


def natte_tile(palette, links=8, seed=3):
    """Tuile d'une natte : deux colonnes de crins en épi, creux entre les maillons."""
    tones = np.asarray(palette, F)

    def paint(u, v):
        a = np.abs((u * 2) % 1 - .5) * 2                                          # 0 au milieu d'une face, 1 sur l'arête
        ph = v * links + a * .55
        k = ph % 1
        strand = L.gnoise(np.stack([k * 9 + a * 3, np.floor(ph) * 7 + u * 3, k * 0], 1).astype(F), seed)
        light = np.sqrt(np.clip(1 - (2 * k - 1) ** 2, 0, 1))
        tone = np.clip(.18 + .62 * light + .30 * strand, 0, .999) * (len(tones) - 1)
        i = tone.astype(int)
        c = tones[i] + (tones[np.minimum(i + 1, len(tones) - 1)] - tones[i]) * (tone - i)[:, None]
        return c * (.55 + .55 * light)[:, None]
    return paint


def queue(b, q, bag, mat, field, long=.86, wide=.046, count=46, seed=1, puff=1.0, tie=None, wave=1.0, kinds=(0, 1, 1, 2, 2, 3), stream=0.0, stump=True):
    """La queue : tronçon et crins qui tombent sous le jarret, en gerbe. tie : part de la longueur où
    un lien la resserre ; stream : le vent la couche vers l'arrière (m). Rend le point du lien."""
    rnd = np.random.default_rng(seed)
    root = q(0, 1.375, .905)
    dock = [root + (0, -.02, -.05), root + (0, .012, .024), root + (0, -.045, .080), root + (0, -.140, .105)]
    if stump:
        L.tube(bag, mat, dock, np.array([.034, .036, .032, .024]) * puff, 8, n=7, unit=True)
    P = L.spline(dock, 20)
    core = count // 3                                                                       # le cœur, fermé ; le dehors, fin et clair
    for k in range(count):
        inner = k < core
        a, u = rnd.uniform(0, math.tau), rnd.uniform(.12, 1.0) ** .8
        c = P[int(u * 19)] + np.array([math.cos(a) * .026, 0, math.sin(a) * .022]) * puff * (.6 if inner else 1.1)
        ln = long * rnd.uniform(.70, 1.04) * (1 - .12 * (1 - u))
        fan = np.array([math.cos(a) * .080, 0, .050 + .060 * math.sin(a)]) * puff * (.55 if inner else 1.05)
        t = np.linspace(0, 1, 7)
        bend = np.sin(t * 2.6 + k) * .014 * wave
        spread_ = np.sin(t * 2.3) if tie is None else np.interp(t, [0, tie * .5, tie, tie + .25, 1], [.2, .5, .12, .9, .8])
        line = c + np.stack([fan[0] * spread_ + bend, -ln * t - .02 * t * (1 - t), fan[2] * spread_ + .05 * t * (1 - t)], 1)
        line = line + np.stack([t * 0, .30 * stream * t ** 1.5, stream * t ** 1.3], 1)
        line[0] = P[int(u * 19)] * .7 + c * .3                                              # chaque mèche sort du tronçon
        w = wide * rnd.uniform(.8, 1.2) * np.array([.40, .95, 1.0, .94, .78, .50, .05]) * puff * (1.35 if inner else .72)
        meche(bag, mat, line, w, L.unit(np.array([math.cos(a), .1, math.sin(a) + .3])), .28, rnd, True if inner else k % 3 == 0, kind=int(kinds[rnd.integers(2 if inner else len(kinds))]))
    return root + np.array([0, -.10 - long * (tie or .5), .10 * puff])


def fanons(b, q, dressed, mat, long=.12, high=.16, count=20, wide=.020, seed=5, front=.35, sway=.12, kinds=(0, 1, 2, 2, 3), rows=2):
    """Fanons : longs poils du boulet qui couvrent le sabot. front : longueur devant (part de long)."""
    for k, n in enumerate(('avant_bas', 'arriere_bas')):
        f = At.reunir(dressed[n][0], dressed[n[:-3] + 'pied'][0], .006)
        o = b.joint(n[:-3] + 'pied')
        bag = L.Kitbag()
        P, N, G = [], [], []
        rnd = np.random.default_rng(seed + 31)
        for r in range(rows):
            for j in range(count):
                a = math.tau * (j + .5 * r) / count
                d = np.array([math.sin(a), 0, -math.cos(a)])                              # a = 0 : devant
                y = (high - .030 * r) * q.t + .016 * math.cos(a) + rnd.uniform(-.016, .010) * (r < rows - 1) - .5 * max(high - .16, 0) * max(math.cos(a), 0)
                c = o + np.array([0, y, (.010 if k else .0) + .012])
                h = f.cast(c + d * .16, -d)
                if h is None:
                    continue
                P.append(h), N.append(L.unit(d + (0, .25, 0)))
                G.append(min(long * q.t * (front + (1 - front) * (.5 - .5 * math.cos(a))) * (1 - .12 * r), h[1] - .012))
        pendre(bag, mat, f, np.array(P), np.array(G) / 1.10, wide * q.t, np.array(N), .005, 4, sway, .55, seed + k, False, .30, .9, kinds)
        b.bag(n, bag, angle=60, fix=False)


def toupet(b, hd, bag, mat, field, long=.15, count=14, seed=3, wide=.017, kinds=(0, 1, 2, 3), broad=.018):
    """Toupet : mèches fines entre les oreilles, qui tombent sur le front."""
    rnd = np.random.default_rng(seed)
    P = np.array([hd.at(rnd.uniform(-broad, broad), .092, .006 + .012 * (k % 3)) for k in range(count)])
    if hd.v:                                                                     # couché sur le front, à partir de la nuque
        P = np.array([field.cast(hd.at(rnd.uniform(-broad, broad), .20, -.006 + .016 * (k % 3)), hd.way(0, -1, 0), .4) for k in range(count)])
        nor = np.array([hd.way(.5 * x, .42, .95) for x in rnd.uniform(-.10, .10, count)])
    nor = np.array([hd.way(.8 * P_, .70, .85) for P_ in rnd.uniform(-.10, .10, count)])
    ln = long * rnd.uniform(.70, 1.0, count)

    def guide(P):
        H = hd.inv(P)
        room = np.interp(H[:, 2], *(([.04, .12, .22, .34], [.034, .038, .030, .016]) if hd.v else ([.05, .16, .30], [.060, .037, .030])))      # entre les deux yeux
        H[:, 0] = np.clip(H[:, 0], -room, room)
        return hd.pts(H)
    pendre(bag, mat, field, P, ln, wide, nor, .003, 6, .16, .75, seed, False, .28, .85, kinds, guide=guide)


# --- Assemblage --------------------------------------------------------------------------------------

TRIS = {'corps': 5200, 'tete': 6200, 'avant': 620, 'avant_bas': 560, 'avant_pied': 260, 'arriere': 680, 'arriere_bas': 580, 'arriere_pied': 260}


def finesse(hd):
    """Plus de triangles sur la face."""
    def weight(P):
        H = hd.inv(P)
        face = L.step(.0, .06, H[:, 2]) * L.step(-.26, -.20, H[:, 1])
        return 1 - .55 * face
    return weight


def museau(hd, p):
    """Naseaux sombres, lèvres veloutées, un peu de rose là où la robe est blanche (nose_pink)."""
    dark, pink = np.array(p.get('nostril', (20, 15, 15)), F), p.get('nose_pink')
    extra = p.get('skin')

    def paint(t, c, h, H):
        A = np.stack([np.abs(H[:, 0]), H[:, 1], H[:, 2]], 1)
        if pink is not None:
            m = L.step(.555, .585, H[:, 2]) * L.step(.030, .010, A[:, 0]) * L.step(-.2, .3, L.fbm(t.P, 40, 2, 9) + .25)
            c = L.mix(c, np.array(pink, F), m * .85)
        d = np.linalg.norm((A - np.array([.0500, .0030, .5630], F)) / np.array([.0185, .0190, .0180], F), axis=1)
        c = L.mix(c, dark, (visages.naseaux(hd, A) if hd.v else L.step(1.05, .62, d)) * .96)
        pores = L.step(.30, .05, L.cells(t.P, 260, 5)[0]) * L.step(.50, .56, H[:, 2]) * t.fine(.003)
        c = c * (1 - .22 * pores)[:, None]
        if hd.v:
            c = c * (1 + (visages.modele(t) - 1) * visages.masque(H, .05))[:, None]
            c = L.mix(c, dark, visages.levres(hd, hd.levres, t.P) * .92)
        return extra(t, c, h, H) if extra else (c, h)
    return paint


SLEEK = dict(sleek=(.045, .120), deep=.80, tones=.07, strands=.15, relief=.40)                    # poil d'été : ras et satiné
SHAGGY = dict(sleek=(.014, .060), deep=.66, tones=.14, strands=.28, relief=.85)                   # poil d'hiver : en mèches


def cheval(kind, folder, p):
    b = At.Bete(kind, folder)
    q = Cotes(b)
    for n in TRIS:
        b.shadows['pelage_' + n] = p.get('shade', (.62, .66, .70))                    # l'ombre des crins ne noircit pas la robe
    b.encolure = encolure(b, q, p)
    fields = {'corps': tronc(b, q, p)}
    fields['tete'], hd, lips, low = tete(b, q, p)
    hd.levres = lips
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'] = jambe(b, q, front, p)
    if 'shape' in p:
        p['shape'](b, q, fields, hd, p)
    rotule(b, q, p, fields['corps'], fields['tete'])
    for n in ('corps', 'tete'):
        gouttiere(b, q, p, fields[n])
    At.attacher(b, fields, .060, None, (.004, .032), (.022, .065))
    guide, coat = sens(b, q, hd, p), robe(b, q, hd, p)
    import sabots
    skin = tetes.peau(fields['tete'], hd, eyes=[(hd.oeil[0] * k, *hd.oeil[1:]) for k in (1, -1)], eye_r=hd.oeil_r, lips=None if hd.v else lips, lid=1.24, low=low, mouth=(.60, .050) if low.jaw else None,
                      rim=p.get('rim', (22, 18, 18)), bare=p.get('nose', (44, 38, 38)), more=museau(hd, p))
    horn = lambda n: sabots.corne_sabot(.092 * p.get('hoof', 1.0) * q.t * p.get('leg', 1.0), slope=-.10, z0=b.joint(n + '_pied')[2], dark=p.get('hoof_dark', (32, 28, 27)), light=p.get('hoof_light', (92, 80, 68)))
    skins = {'tete': skin, 'avant_pied': horn('avant'), 'arriere_pied': horn('arriere')}
    coat_tones = p.get('palette') or At.Palette.of(*sorted({tuple(p['colors'][k]) for k in ('base', 'top', 'under', 'leg', 'cheek', 'mane') + (('blanc',) if p.get('pie') or 'balzanes' in p['colors'] else ())}, key=sum), root=.66)
    b.swatches['poil'] = At.Meches(coat_tones, seed=5, strands=7)
    b.swatches['criniere'] = p.get('crins') or At.Meches(p['mane'], long=.34, wide=.060, res=1.5, seed=7, strands=17)
    dressed = At.habiller(b, fields, guide, coat, {**TRIS, **p.get('tris', {})}, puff=p.get('puff', .012), skin={**skins, **p.get('skins', {})}, strand=.0017, big=dict(wide=.26), small=dict(wide=.105, space=.115), **{**SLEEK, **p.get('fur', {})},
                          dense={'tete': lambda P: .62 + 1.15 * L.step(-.06, .04, hd.inv(P)[:, 2]) * L.step(-.26, -.20, hd.inv(P)[:, 1]), 'corps': .60, **p.get('dense', {})},
                          thin={'tete': finesse(hd)})
    At.yeux(b, hd, hd.oeil, hd.oeil_r - (.0014 if hd.v else 0), hd.regard, At.iris(*p.get('eye', ((78, 46, 24), (34, 20, 13))), pupil=(.66, .34), wide=1.30, white=(34, 26, 23), spark=(.55, .22, .16), dim=p.get('eye_dim', .85)), mat=p.get('eye_mat', 'oeil'))
    oreilles(b, hd, p, coat)
    cils(b, hd, p)
    cut = At.Coiffeur(b, dressed, guide, coat_tones, coat, more=p.get('locks', 1.0))
    p['after'](b, q, dressed, hd, p, cut)
    if hd.v:
        b.frame(hd.at(0, -.015, .235), round(.41 * hd.s, 3))
    return b
