"""Ce que partagent les montures (PNJ 35 à 38) : le corps, la tête et les jambes d'un vrai cheval, les
crins, le harnais et la selle. Chaque monture a son script : montures_35.py à montures_38.py.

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

EYE, EYE_R, GAZE = (.0790, .0560, .2080), .0215, (.90, .04, .43)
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
    (-.870, 1.125, .110, .105, .125), (-.800, 1.130, .185, .200, .215), (-.640, 1.145, .232, .300, .300), (-.380, 1.140, .258, .322, .330), (-.080, 1.135, .280, .305, .325),
    (.200, 1.145, .280, .302, .305), (.440, 1.165, .262, .298, .260), (.640, 1.170, .252, .285, .245), (.800, 1.150, .205, .235, .225), (.905, 1.110, .110, .140, .170)]


def tronc(b, q, p):
    f = vol((-.42 * q.X, .42 * q.X), (q.lo - .22, b.hi + .24), (-1.02 * q.Z, 1.06 * q.Z), .0074)
    k, c, w = p.get('bulk', 1.0), p.get('chest', 1.0), p.get('withers', 1.0)
    rows = np.array(BARREL)
    f.loft(q.pts([(0, y, z) for z, y, *_ in rows]), rows[:, 2] * q.X * k, rows[:, 3] * q.Y, rows[:, 4] * q.Y * c, .03, 56)
    m = lambda at, r, k_=.05, rot=None, both=True: f.ell(q(*at), q.r(*r), k_, rot, both=both)
    m((0, 1.400, -.500), (.060, .100 * w, .230), .07, None, False)                              # garrot
    m((.150, 1.180, -.560), (.092 * k, .270, .150), .06, (.30, 0, .10))                          # épaule
    m((.158, .985, -.640), (.080 * k, .150, .130), .06)                                          # bras
    m((.120, 1.010, -.800), (.090 * k, .150, .085), .045)                                        # pectoraux
    m((.070, .930, -.800), (.072, .120, .075), .035)
    m((.150, 1.215, .560), (.115 * k, .200, .215), .06, (-.12, 0, 0))                            # croupe
    m((.150, 1.060, .690), (.110 * k, .250, .180), .06, (-.10, 0, 0))                            # cuisse
    m((.092, 1.080, .850), (.082 * k, .200, .080), .045)                                         # fesse
    m((0, 1.360, .860), (.050, .060, .090), .05, None, False)                                    # attache de la queue
    line = lambda pts, wide, deep, both=True: f.stroke(q.pts(pts), wide, deep, 0, .6, 18, both=both)
    line([(.255, 1.38, -.42), (.285, 1.20, -.39), (.280, 1.00, -.45), (.24, .88, -.52)], .050, .014)            # derrière l'épaule
    line([(.255, 1.42, .28), (.270, 1.20, .33), (.250, .98, .40)], .055, .013)                                   # flanc
    line([(.200, 1.05, -.86), (.190, 1.16, -.80), (.215, 1.32, -.66)], .035, .010)                               # épaule et encolure
    line([(.250, 1.26, .62), (.245, 1.08, .78), (.190, .96, .86)], .032, .009)                                   # raie de misère
    line([(0, 1.00, -.92), (0, .90, -.88), (0, .82, -.78)], .036, .016, False)                                   # sillon du poitrail
    line([(0, 1.47, .40), (0, 1.47, .62), (0, 1.42, .80)], .050, .010 * p.get('double', 1.0), False)             # croupe double
    for j in range(5):                                                                             # côtes, à peine
        z = -.26 + .10 * j
        line([(.285, 1.30, z), (.300, 1.12, z + .02), (.27, .94, z + .035)], .030, .0028 * p.get('ribs', 1.0))
    return f


def oreille(side, p):
    foot = np.array([.0400 * side, .0720, .0060])
    s, back = p.get('ear', 1.0), p.get('ear_back', 0.0)
    tip = foot + np.array([.020 * side, .110, -.100 - .10 * back]) * s
    P = [foot, foot * .62 + tip * .38 + [.012 * side, .010, .006], foot * .26 + tip * .74 + [.010 * side, .006, .010], tip]
    return foot, P, L.unit([.55 * side, .35, .80 - 1.2 * back])


def tete(b, q, p):
    """Encolure et tête : front large, œil sur le côté, chanfrein, naseaux ouverts, ganache ronde."""
    s = q.head * p.get('head', 1.0)
    n, o = p.get('neck', 1.0), b.neck
    out, rise = b.s['neck'][0], b.s['neck'][1]
    f = vol((-.30 * q.X, .30 * q.X), (o[1] - .46 * q.Y, q.poll[1] + .36), (q.poll[2] - .62 * s, o[2] + .42 * q.Z), .0062)
    hd = At.Tete(f, q.poll + np.array([0, -.010, .015]), DROP + p.get('pitch', 0.0), s)
    at = lambda u, v, w=0.0: o + np.array([0, u * rise, -v * out + w])
    arch = p.get('arch', 1.0)
    f.loft([at(-.24, 0, .220 * q.Z), at(.16, .10, .030), at(.52, .44), at(.82, .80, .006), at(.945, .96, .020)],
           np.array([.150, .150, .100, .080, .062]) * [q.X, q.X, q.X * n, s * n, s], np.array([.225, .215, .165 * arch, .130 * arch, .080]) * [q.Y, q.Y, q.Y * n, s * n, s],
           np.array([.230, .230, .185, .135, .115]) * [q.Y, q.Y, q.Y * n, s * n, s], .04, 48, up=(0, .55, .83))
    hd.loft([(0, .006, -.030), (0, .000, .070), (0, -.010, .180), (0, -.004, .300), (0, .000, .410), (0, -.004, .500), (0, -.012, .560), (0, -.018, .594)],
            [.050, .0720, .0760, .0580, .0465, .0460, .0470, .0330], [.060, .0860, .0950, .0720, .0570, .0480, .0420, .0230], [.080, .1150, .1280, .0980, .0720, .0620, .0520, .0300], .018, 52)
    hd.ell((.0480, -.0700, .1500), (.0330, .0800, .0880), .025, both=True)                                       # ganaches
    hd.ell((0, .0640, .1250), (.0560, .0300, .0850), .025)                                                       # front
    hd.ell((.0660, .0780, .1950), (.0230, .0140, .0400), .014, (.10, .22, -.35), both=True)                      # arcade
    hd.path([(.0740, .0080, .2500), (.0660, -.0020, .3200), (.0540, -.0080, .3900)], [.0120, .0095, .0060], .012, both=True)      # crête de la joue
    hd.path([(0, .0600, .2600), (0, .0500, .3700), (0, .0380, .4800)], [.0230, .0180, .0140], .016)              # os du nez
    hd.stroke([(.0560, .0420, .2700), (.0480, .0300, .3700), (.0440, .0180, .4600)], .0200, .0050, 0, .6, 16, both=True)
    hd.ell((.0380, .0080, .5520), (.0190, .0250, .0330), .012, (0, .25, 0), both=True)                           # ailes du nez
    hd.path([(.0455, .0220, .5380), (.0560, .0060, .5540), (.0510, -.0110, .5640), (.0400, -.0080, .5760)], [.0062, .0078, .0070, .0055], .006, both=True)
    hd.ell((.0480, .0040, .5640), (.0145, .0165, .0170), .003, (0, .5, .25), 'cut', both=True)                   # naseau
    hd.ell((0, -.0300, .5830), (.0360, .0240, .0230), .014)                                                      # lèvre du haut
    jaw = p.get('jaw', 0.0)
    low = tetes.charniere((-.070, .20), jaw)
    hd.path([low(0, -.0600, .400), low(0, -.0590, .500), low(0, -.0560, .555)], [.0290, .0270, .0230], .012, flat=((0, 1, 0), .72))
    hd.ell(low(0, -.0640, .5420), (.0290, .0200, .0290), .012)                                                   # menton
    if jaw:
        hd.loft([(0, -.050, .660), (0, -.049, .540), (0, -.050, .470)], [.040, .034, .012], [.010 + .10 * jaw, .010 + .05 * jaw, .003], [.010 + .16 * jaw, .010 + .06 * jaw, .003], .004, 16, 'cut')
    lips = [f.line(hd.pts([(k * x, y, z) for x, y, z in ((0, -.0470, .5960), (.0250, -.0490, .5820), (.0390, -.0510, .5500), (.0440, -.0530, .5050), (.0450, -.0510, .4640))]), 26) for k in (-1, 1)]
    for line in lips:
        f.stroke(line, .0062 * s, .0052 * s, .0016, .5)
    for side in (1, -1):
        foot, P, o_ = oreille(side, p)
        hd.loft(P, [.0190, .0270, .0215, .0040], [.0150, .0130, .0100, .0040], [.0180, .0140, .0100, .0040], .012, 24, up=o_)
        hd.loft([foot * .86 + P[3] * .14 + o_ * .016, P[1] + o_ * .0150, P[2] + o_ * .0120, foot * .06 + P[3] * .94 + o_ * .006], [.0100, .0195, .0150, .0030], [.020, .018, .014, .005], [.0100, .0110, .0085, .003], .004, 24, 'cut', up=o_)
    f.stroke([at(-.02, .22, .10) + (.150 * q.X, -.10, 0), at(.40, .46, .05) + (.105 * q.X, -.12, 0), at(.74, .80, .06) + (.080 * q.X, -.08, 0)], .034, .009, 0, .6, 24, both=True)    # gouttière de la jugulaire
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.16, p.get('open', .80), p.get('slant', .10), .0065, .014, brow=1.0)
    return f, hd, lips, low


def jambe(b, q, front, p):
    """Avant-bras musclé, genou plat ou jarret pointu, canon sec, tendon, boulet, paturon, sabot."""
    n = 'avant' if front else 'arriere'
    hip, knee, sole = (b.joint(n + e) for e in ('', '_bas', '_pied'))
    x, t, fwd = hip[0], q.t * p.get('leg', 1.0), (0, 0, -1)
    U = lambda s, dz=0.0, dx=0.0: hip + (knee - hip) * s + np.array([dx, 0, dz]) * t
    D = lambda s, dz=0.0, dx=0.0: knee + (sole - knee) * s + np.array([dx, 0, dz]) * t
    m = p.get('muscle', 1.0)
    lo, hi = min(hip[2], knee[2], sole[2]), max(hip[2], knee[2], sole[2])
    up = vol((x - .16 * t, x + .16 * t), (knee[1] - .10, hip[1] + .30 * q.Y), (lo - .20 * t, hi + .24 * t), .0056)
    low = vol((x - .10 * t, x + .10 * t), (-.02, knee[1] + .12), (lo - .12 * t, hi + .14 * t), .0042)
    g = lambda *v: np.array(v, float) * t
    if front:
        up.loft([U(-.36), U(-.12), U(.12), U(.38), U(.66, .004), U(.88), U(1.0), U(1.09)], g(.060, .074 * m, .072 * m, .062 * m, .046, .0400, .0465, .0380), g(.080, .108 * m, .100 * m, .080 * m, .052, .0430, .0500, .0420), g(.090, .118 * m, .108 * m, .080 * m, .052, .0420, .0420, .0360), .03, 46, up=fwd)
        up.ell(U(.02, .070), g(.040, .080, .055), .04)                                                             # coude
        for sx in (1, -1):
            up.stroke([U(.16, .010, sx * .072), U(.45, .012, sx * .058), U(.80, .010, sx * .042)], .020 * t, .007 * t, 0, .6, 18)
        low.loft([D(-.10), D(0), D(.10), D(.24), D(.50), D(.62), D(.70), D(.80), D(.885)], g(.0400, .0470, .0400, .0300, .0285, .0325, .0375, .0320, .0375), g(.0460, .0520, .0420, .0310, .0285, .0320, .0360, .0320, .0420), g(.0380, .0430, .0400, .0310, .0300, .0360, .0430, .0340, .0360), .012, 50, up=fwd)
    else:
        up.loft([U(-.40), U(-.16), U(.10), U(.34, .006), U(.60, .012), U(.84, .010), U(1.0, .006), U(1.08, .002)], g(.070, .088 * m, .088 * m, .074 * m, .052, .0380, .0410, .0360), g(.130, .165 * m, .160 * m, .115 * m, .070, .0480, .0450, .0400), g(.140, .180 * m, .165 * m, .120 * m, .074, .0500, .0560, .0460), .03, 46, up=fwd)
        up.path([U(.42, .090), U(.66, .082), U(.90, .070)], g(.0240, .0170, .0190), .026)                              # corde du jarret
        for sx in (1, -1):
            up.stroke([U(.12, -.020, sx * .086), U(.42, -.006, sx * .066), U(.74, .004, sx * .044)], .022 * t, .007 * t, 0, .5, 18)
        low.loft([D(-.10, .004), D(0, .004), D(.10), D(.24), D(.50), D(.62), D(.70), D(.80), D(.885)], g(.0370, .0430, .0390, .0315, .0300, .0335, .0385, .0325, .0375), g(.0430, .0470, .0420, .0330, .0300, .0330, .0370, .0325, .0420), g(.0500, .0560, .0470, .0350, .0320, .0370, .0440, .0345, .0360), .012, 50, up=fwd)
        low.ell(D(-.035, .058), g(.0230, .0420, .0240), .018)                                                        # pointe du jarret
    low.path([D(.12, .034), D(.36, .033), D(.62, .038)], g(.0140, .0115, .0150), .010)                                 # tendon
    for sx in (1, -1):
        low.stroke([D(.14, .022, sx * .036), D(.36, .020, sx * .030), D(.60, .022, sx * .034)], .012 * t, .0042 * t, 0, .5, 16)
    k = p.get('hoof', 1.0) * t
    high = .088 * k
    foot = vol((x - .14 * k, x + .14 * k), (-.02, high + .055), (sole[2] - .17 * k, sole[2] + .14 * k), .0040)
    ring = lambda y, side, fr, bk, dz: ((x, y, sole[2] + dz * k), side * k, fr * k, bk * k)
    rows = [ring(-.010, .0690, .0860, .0560, -.012), ring(.004, .0690, .0850, .0560, -.012), ring(high * .5, .0590, .0700, .0510, -.008), ring(high * .92, .0485, .0545, .0460, -.004), ring(high * 1.10, .0440, .0470, .0420, .000), ring(high * 1.32, .0380, .0390, .0370, .003)]
    foot.loft([r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows], [r[3] for r in rows], .004, 30, up=fwd)
    foot.shape(lambda X, Y, Z: -Y, (x - .3, -.05, sole[2] - .4), (x + .3, .014, sole[2] + .4), .0015, 'keep')
    return up, low, foot


# --- Robe -----------------------------------------------------------------------------------------

def sens(b, q, hd, p):
    """Sens et longueur du poil : ras sur la tête et les jambes, tourné vers l'arrière sur le corps."""
    k, r = p.get('hair', 1.0), p.get('head_hair', 1.0)
    g, at = pelage.Reperes(), hd.pts
    body = lambda rows, longs, reach, lean=(0, 0, 0): g.ligne(q.pts(rows), np.asarray(longs) * k, reach, lean=lean)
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
        head = L.step(-.05, .02, H[:, 2]) * L.step(-.24, -.18, H[:, 1]) * L.step(-.55 * q.Z, -.75 * q.Z, P[:, 2])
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
        c = L.mix(c, C['muzzle'], L.step(.455, .555, H[:, 2] - .25 * np.maximum(H[:, 1], 0)) * L.step(-.14, -.11, H[:, 1]))
        d = np.linalg.norm((np.stack([np.abs(H[:, 0]), H[:, 1], H[:, 2]], 1) - np.array(EYE, F)) / np.array([.055, .043, .056], F), axis=1)
        c = L.mix(c, C['ring'], L.step(1.0, .55, d) * head * .8)
        if C.get('liste'):                                                                           # liste : large au front, étroite au nez
            w = np.interp(H[:, 2], [.05, .12, .20, .34, .48, .56], np.array([.0, .034, .026, .016, .018, .024]) * C['liste']).astype(F)
            c = L.mix(c, C['blanc'], L.step(w + .006, w - .006, np.abs(H[:, 0]) + .010 * L.fbm(t.P, 30, 2, 4)) * L.step(.02, .05, H[:, 1]) * head)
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
        sheen = L.step(.15, .75, t.N[:, 1]) * C.get('sheen', .10)
        return c * (1 + C.get('tips', .16) * (tips - .4 * L.step(.5, .2, t.s1)) + .10 * (t.q - .5) + sheen)[:, None]
    return coat


# --- Crins -------------------------------------------------------------------------------------------

def crete(b, q, hd, field, n=30, t0=0.0, t1=1.0):
    """n points sur le haut de l'encolure, de la nuque au garrot, posés sur la peau."""
    o, out, rise = b.neck, b.s['neck'][0], b.s['neck'][1]
    top = L.spline([hd.at(0, .10, -.02), o + [0, rise * .70 + .20, -out * .62 + .16], o + [0, rise * .30 + .26, -out * .20 + .20], o + [0, .16, .30 * q.Z]], 60)
    top = top[np.linspace(t0, t1, n).__mul__(59).astype(int)]
    out_ = []
    for p in top:
        h = field.cast(p + [0, .22, .16], (0, -.8, -.6))
        out_.append(p if h is None else h)
    return np.array(out_)


def criniere(b, bag, mat, field, line, long, wide=.030, rows=2, side=-1, seed=1, steps=6, lift=.012, sway=.22, closed=True, both=.0):
    """Mèches de crinière plantées le long de line, qui retombent d'un côté (side) en suivant l'encolure.
    long : longueur le long de la ligne (nombre ou liste) ; both : part des mèches qui tombent de l'autre côté."""
    rnd = np.random.default_rng(seed)
    n = len(line)
    ln = L.spread(np.atleast_1d(np.asarray(long, float)) if np.ndim(long) else [long, long], n)
    for r in range(rows):
        q = line + np.stack([side * (.004 + .012 * r) * np.ones(n), -.003 * r * np.ones(n), rnd.uniform(-.012, .012, n)], 1)
        way = np.where(rnd.random(n) < both, -side, side)
        nor = L.unit(np.stack([way * rnd.uniform(.8, 1.1, n), rnd.uniform(.35, .65, n) + .15 * (rows - r), rnd.uniform(-.15, .15, n)], 1))
        K.hang(bag, mat, field, q, ln * (1 - .10 * r), wide, lift + .008 * (rows - r), steps, sway, .85, seed + r, closed, .28, .85, normals=nor)


def queue(b, q, bag, mat, field, long=.86, wide=.042, count=26, seed=1, puff=1.0, closed=True):
    """La queue : tronçon et crins qui tombent sous le jarret, en gerbe."""
    rnd = np.random.default_rng(seed)
    root = q(0, 1.375, .925)
    dock = [root + (0, -.02, -.05), root + (0, .015, .030), root + (0, -.045, .090), root + (0, -.140, .115)]
    L.tube(bag, mat, dock, np.array([.034, .034, .030, .022]) * puff, 8, n=7, unit=True)
    P = L.spline(dock, 20)
    for k in range(count):
        a, u = rnd.uniform(0, math.tau), rnd.uniform(.25, 1.0) ** .8
        c = P[int(u * 19)] + np.array([math.cos(a) * .024, 0, math.sin(a) * .020]) * puff
        ln = long * rnd.uniform(.72, 1.05) * (1 - .10 * (1 - u))
        fan = np.array([math.cos(a) * .075, 0, .055 + .055 * math.sin(a)]) * puff
        t = np.linspace(0, 1, 7)
        bend = np.array([math.sin(t_ * 2.6 + k) * .012 for t_ in t])
        line = c + np.stack([fan[0] * np.sin(t * 2.2) + bend, -ln * t - .02 * t * (1 - t), fan[2] * np.sin(t * 2.4) + .05 * t * (1 - t)], 1)
        K.lame(bag, mat, line, wide * rnd.uniform(.8, 1.2) * np.array([.62, .95, 1.0, .92, .74, .46, .05]) * puff, L.unit(np.array([math.cos(a), .1, math.sin(a) + .3])), .28, _Rnd(k + seed * 50), closed)


class _Rnd:
    """Hasard à l'ancienne (random.Random) pour K.lame."""

    def __new__(cls, seed):
        import random
        return random.Random(seed)


def toupet(b, hd, bag, mat, field, long=.15, count=7, seed=3, wide=.024):
    rnd = np.random.default_rng(seed)
    P = np.array([hd.at(rnd.uniform(-.020, .020), .092, .012 + .012 * (k % 3)) for k in range(count)])
    nor = np.array([hd.way(.18 * (k - count / 2) / count, .75, .8) for k in range(count)])
    K.hang(bag, mat, field, P, long, wide, .007, 5, .18, .75, seed, True, .28, .85, normals=nor)


# --- Assemblage --------------------------------------------------------------------------------------

TRIS = {'corps': 5200, 'tete': 6200, 'avant': 620, 'avant_bas': 560, 'avant_pied': 260, 'arriere': 680, 'arriere_bas': 580, 'arriere_pied': 260}


def cheval(kind, folder, p):
    b = At.Bete(kind, folder)
    q = Cotes(b)
    fields = {'corps': tronc(b, q, p)}
    fields['tete'], hd, lips, low = tete(b, q, p)
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'] = jambe(b, q, front, p)
    if 'shape' in p:
        p['shape'](b, q, fields, hd, p)
    At.attacher(b, fields, .060, .085, (.004, .032), (.022, .065))
    guide, coat = sens(b, q, hd, p), robe(b, q, hd, p)
    ears = []
    for k in (1, -1):
        foot, P, out = oreille(k, p)
        ears.append((foot, P[3], out, .024))
    import sabots
    skin = tetes.peau(fields['tete'], hd, nose=((0, -.012, .590), (.060, .045, .042)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=ears, grain=560, lid=1.30, low=low, mouth=(.60, .050) if low.jaw else None,
                      rim=p.get('rim', (22, 18, 18)), bare=p.get('nose', (44, 38, 38)), ear_in=p.get('ear_in', (96, 78, 68)), ear_hair=p.get('ear_hair', (140, 124, 104)), more=p.get('skin'))
    horn = lambda n: sabots.corne_sabot(.092 * p.get('hoof', 1.0) * q.t * p.get('leg', 1.0), slope=-.10, z0=b.joint(n + '_pied')[2], dark=p.get('hoof_dark', (32, 28, 27)), light=p.get('hoof_light', (92, 80, 68)))
    skins = {'tete': skin, 'avant_pied': horn('avant'), 'arriere_pied': horn('arriere')}
    b.swatches['criniere'] = p.get('crins') or At.Meches(p['mane'], long=.34, wide=.060, res=1.6, seed=7, strands=12)
    dressed = At.habiller(b, fields, guide, coat, {**TRIS, **p.get('tris', {})}, puff=p.get('puff', .05), skin={**skins, **p.get('skins', {})}, strand=.0017, big=dict(wide=.26), small=dict(wide=.105, space=.115),
                          dense={'tete': lambda P: .62 + 1.15 * L.step(-.06, .04, hd.inv(P)[:, 2]) * L.step(-.26, -.20, hd.inv(P)[:, 1]), 'corps': .60, **p.get('dense', {})},
                          thin={'tete': lambda P: 1 - .55 * L.step(.0, .06, hd.inv(P)[:, 2]) * L.step(-.26, -.20, hd.inv(P)[:, 1])})
    At.yeux(b, hd, EYE, EYE_R, GAZE, At.iris(*p.get('eye', ((78, 46, 24), (34, 20, 13))), pupil=(.66, .34), wide=1.30, white=(34, 26, 23), spark=(.55, .22, .16), dim=p.get('eye_dim', .85)), mat=p.get('eye_mat', 'oeil'))
    cut = At.Coiffeur(b, dressed, guide, p.get('palette') or p['mane'], coat, more=p.get('locks', 1.0))
    p['after'](b, q, dressed, hd, p, cut)
    b.view = None
    return b
