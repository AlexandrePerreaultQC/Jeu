"""PNJ 27, le renard : trois propositions d'Opus.
27.1 le roux des genêts, 27.2 le renard d'aurore, 27.3 le chapardeur.

/tmp/bv/bin/python renard.py <copie du jeu> <dossier de sortie> 27.1 [brouillon]
"""
import math
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import opus_anatomie as A
import opus_atours as K
import opus_matieres as M
import parures as R
import pattes
import pelage
import tetes

EYE, EYE_R = (.0345, .0110, .0640), .0128
TAIL = [(0, .482, .285), (0, .474, .37), (0, .420, .47), (0, .335, .575), (0, .275, .69), (0, .280, .80), (0, .300, .85)]


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    f = vol((-.18, .18), (.17, p.get('high', .64)), (-.44, .92), .0037)
    b = p.get('bulk', 1.0)
    zs = [(-.330, .432), (-.265, .438), (-.145, .430), (0, .432), (.120, .442), (.230, .447), (.305, .446)]
    f.loft([(0, y, z) for z, y in zs], np.array([.050, .072, .083, .078, .067, .067, .046]) * b, [.062, .086, .084, .078, .071, .072, .058], [.080, .112, .116, .100, .078, .070, .052], .014, 40)
    f.ell((.056, .455, -.243), (.032, .090, .060), .032, (.20, 0, .10), both=True)
    f.ell((.050, .452, .228), (.037, .064, .084), .034, (-.25, 0, .06), both=True)
    f.ell((0, .415, -.312), (.055, .082, .058), .032)
    f.stroke([(.082, .47, .07), (.072, .41, .11), (.045, .385, .14)], .020, .0045, 0, .7, 14, both=True)
    k = p.get('tail', 1.0)
    f.loft(p.get('tail_line', TAIL), np.array([.026, .029, .050, .068, .068, .044, .008]) * k, np.array([.024, .028, .050, .068, .068, .044, .008]) * k, None, .032, 40, up=(0, .3, 1))
    return f


def tete(p):
    s = p.get('head', .92)
    f = vol((-.16, .16), (.38, .80), (-.72, -.18), .0029)
    hd = At.Tete(f, p.get('at', (0, .605, -.440)), p.get('pitch', -.14), s)
    a = hd.at(0, .004, -.022)
    c, d = np.array([0, .492, -.268]), np.array([0, .455, -.20])
    f.loft([a, a * .55 + c * .45 + [0, .004, 0], c, d], [.054, .062, .076, .066], [.052, .056, .066, .058], [.058, .072, .092, .074], .014, 30)
    hd.ell((0, .002, -.006), (.062, .054, .070), .018)
    hd.ell((0, .024, .034), (.040, .024, .046), .018)
    hd.ell((.046, -.026, .002), (.038, .042, .052), .024, both=True)                       # joues larges
    hd.ell((.040, -.010, .040), (.022, .024, .036), .016, both=True)
    hd.loft([(0, -.008, .050), (0, -.019, .100), (0, -.0245, .145), (0, -.0255, .178)], [.040, .0275, .0205, .0165], [.033, .0240, .0185, .0145], [.028, .0215, .0170, .0130], .014, 30)
    hd.path([(0, .012, .058), (0, .002, .110), (0, -.010, .164)], [.013, .0100, .0085], .012)
    hd.ell((.030, .028, .056), (.019, .0075, .022), .012, (.12, .28, -.22), both=True)
    hd.ell((.019, -.032, .125), (.0095, .0125, .036), .008, (0, .10, 0), both=True)
    hd.loft([(0, -.052, .030), (0, -.051, .090), (0, -.0465, .135), (0, -.0440, .158)], [.031, .0215, .0155, .0110], [.014, .011, .0085, .007], [.021, .0155, .0115, .008], .008, 20)
    hd.loft([(0, -.040, .046), (0, -.0390, .095), (0, -.0365, .138), (0, -.0350, .170)], [.032, .0230, .0180, .0120], .011, .011, .006)
    hd.ell((0, -.0150, .1835), (.0135, .0112, .0108), .006)
    hd.ell((.0078, -.0160, .1915), (.0038, .0034, .0065), .0015, (0, -.5, 0), 'cut', both=True)
    hd.stroke([(0, -.008, .194), (0, -.024, .192), (0, -.034, .186)], .0022, .0020, 0, .3)
    half = [(0, -.0345, .182), (.011, -.0355, .173), (.0195, -.0385, .138), (.0250, -.0415, .104), (.0305, -.0405, .078)]
    lips = [f.line(hd.pts([(k * x, y, q) for x, y, q in half]), 26) for k in (-1, 1)]
    for q in lips:
        f.stroke(q, .0034, .0030, .0010, .6)
    for side, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):
        foot, P, out = ear(side, lean)
        hd.loft(P, [.031, .035, .025, .005], [.014, .012, .008, .003], [.016, .013, .009, .003], .012, 20, up=out)
        hd.loft([q + out * .0130 for q in (foot + (P[3] - foot) * .10, P[1], P[2], foot * .08 + P[3] * .92)], [.019, .0265, .0170, .003], [.020, .016, .012, .004], [.0110, .0100, .0065, .002], .003, 20, 'cut', up=out)
        if p.get('notch', 0) == side:
            hd.ell(foot * .35 + P[3] * .65 + np.array([.026 * side, 0, 0]), (.012, .007, .03), .002, (0, 0, .5 * side), 'cut')
    A.eye_hole(hd, *EYE, EYE_R, 1.10, p.get('open', .58), p.get('slant', .34), .0046)
    return f, hd, lips


def ear(side, lean):
    foot = np.array([.041 * side, .030, -.020])
    tip = np.array([(.074 + .014 * lean) * side, .152 - .070 * lean, -.026 - .080 * lean])
    out = L.unit([.45 * side, .0, 1.0]) if lean < .5 else L.unit([.9 * side, .55, .35])
    return foot, [foot, foot * .62 + tip * .38, foot * .28 + tip * .72, tip], out


# --- Pelage ----------------------------------------------------------------------------------

def sens(b, hd, p):
    k, r = p.get('hair', 1.0), p.get('ruff', 1.0)
    g, at, x = pelage.Reperes(), hd.pts, b.x
    g.ligne(at([(0, -.006, .182), (0, .010, .120), (0, .036, .060), (0, .054, .0), (0, .040, -.070)]), [.005, .006, .010, .014, .024 * r], .032)
    g.ligne(at([(.017, -.024, .175), (.028, -.024, .115), (.044, -.020, .055)]), [.005, .007, .012], .026)
    g.ligne(at([(.058, -.030, .030), (.080, -.056, -.022), (.088, -.086, -.062)]), [.017, .036 * r, .044 * r], .032, lean=(.35, -.12, 0))
    g.ligne(at([(0, -.058, .150), (0, -.070, .080), (0, -.088, .005)]), [.006, .010, .026 * r], .030)
    g.ligne(at([(.043, .055, -.020), (.070, .140, -.024)]), [.010, .008], .024)
    a, c = hd.at(0, .036, -.066), np.array([0, .528, -.235])
    g.ligne([a, (a + c) / 2 + [0, .004, 0], c], [.032 * r, .040 * r, .040 * k], .05)
    a, c = hd.at(.074, -.034, -.055), np.array([.092, .470, -.235])
    g.ligne([a, (a + c) / 2 + [.010, 0, 0], c], [.036 * r, .040 * r, .034 * k], .05, lean=(.05, -.25, 0))
    a = hd.at(0, -.105, -.018)
    g.ligne([a, (0, .45, -.375), (0, .36, -.33), (0, .30, -.27)], [.030 * r, .042 * r, .038 * k, .030 * k], .05)
    g.ligne([(0, .528, -.235), (0, .512, -.07), (0, .512, .10), (0, .520, .22), (0, .500, .30)], [.040 * k, .034 * k, .031 * k, .031 * k, .034 * k], .06)
    g.ligne([(.090, .47, -.235), (.094, .44, -.07), (.078, .44, .10), (.078, .45, .23), (.055, .45, .31)], [.034 * k, .031 * k, .029 * k, .029 * k, .032 * k], .06, lean=(0, -.30, 0))
    g.ligne([(.070, .33, -.21), (.078, .32, -.07), (.060, .355, .10), (.060, .37, .20)], [.030 * k, .032 * k, .029 * k, .024 * k], .055, lean=(0, -.45, 0))
    g.ligne([(0, .305, -.24), (0, .31, -.08), (0, .355, .11), (0, .375, .21)], [.032 * k, .035 * k, .030 * k, .022 * k], .055, lean=(0, -.30, 0))
    line = p.get('tail_line', TAIL)
    g.ligne([line[0], line[1], line[2], line[3], line[4], line[5], np.array(line[6]) + [0, 0, .03]], np.array([.030, .042, .064, .078, .080, .078, .070]) * p.get('brush', 1.0), .06)
    g.ligne([(x, .42, -.25), (x, .31, -.262), (x, .235, -.278), (x, .175, -.291)], [.028 * k, .021 * k, .013, .009], .045, lean=(0, 0, .30))
    g.ligne([(x, .165, -.292), (x, .080, -.274), (x, .035, -.268), (x, .020, -.318)], [.009, .0085, .0085, .007], .035)
    g.ligne([(x, .44, .235), (x, .34, .245), (x, .25, .275), (x, .182, .330)], [.029 * k, .025 * k, .016, .010], .045, lean=(0, 0, .35))
    g.ligne([(x, .165, .330), (x, .085, .294), (x, .035, .262), (x, .020, .212)], [.010, .009, .0085, .007], .035)
    return g


ROUX = dict(flank=(112, 64, 34), saddle=(98, 53, 28), spine=(80, 42, 24), belly=(138, 122, 102), sock=(26, 22, 22), haunch=(118, 74, 42), throat=(156, 147, 132), neck=(114, 67, 36),
            skull=(112, 61, 32), bridge=(116, 66, 34), cheek=(160, 150, 134), tear=(84, 44, 24), ear=(24, 20, 20), tail=(118, 64, 30), tail_dark=(44, 30, 24), tail_tip=(168, 160, 146), tips=.35)
RUSTS = At.Palette.of((24, 20, 20), (56, 33, 22), (84, 47, 26), (108, 62, 33), (132, 84, 48), (146, 128, 106), (168, 159, 145), root=.66)


def robe(hd, C):
    def coat(q):
        P = wander(q.P, 20, .012, 3)
        H = hd.inv(P)
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        ax = np.abs(H[:, 0])
        head = L.step(-.070, -.034, H[:, 2]) * L.step(-.170, -.125, H[:, 1])
        c = np.full((len(P), 3), C['flank'], F)
        c = L.mix(c, C['saddle'], L.step(.44, .50, y) * L.step(-.36, -.30, z) * (1 - head))
        c = L.mix(c, C['spine'], L.step(.030, .012, x) * L.step(.49, .505, y) * (1 - head) * .8)
        c = L.mix(c, C['neck'], near(P, (.08, .52, -.33), (.06, .08, .06), .6, True) * .7 * (1 - head))
        c = L.mix(c, C['haunch'], near(P, (.07, .43, .25), (.05, .11, .11), .6, True) * .7)
        c = L.mix(c, C['belly'], L.step(.375, .335, y + .02 * L.fbm(P, 14, 2, 8)) * L.step(-.32, -.24, z) * L.step(.30, .22, z))
        front = L.step(-.30, -.36, z) * L.step(.55, .50, y) * L.step(.070, .045, x)                                  # plastron
        c = L.mix(c, C['throat'], np.maximum(front, L.step(-.15, -.7, q.N[:, 1]) * L.step(-.28, -.34, z)) * (1 - head))
        sock = L.step(.030, .050, x) * np.where(z < 0, L.step(.285, .215, y + .30 * (z + .27)), L.step(.215, .150, y - .10 * (z - .29)))
        c = L.mix(c, C['sock'], sock)
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['bridge'], near(H, (0, .010, .115), (.026, .026, .080), .55) * .9)
        c = L.mix(c, C['cheek'], L.step(-.012, -.026, H[:, 1] + .16 * (ax - .030) + .10 * L.step(.10, .02, H[:, 2]) * -.10) * L.step(-.05, -.02, H[:, 2]) * L.step(-.170, -.125, H[:, 1]))
        c = L.mix(c, C['tear'], near(H, (.0215, -.008, .100), (.010, .012, .034), .7, True) * .75)
        up = L.step(.050, .066, H[:, 1]) * L.step(.024, .036, ax) * L.step(.02, .0, H[:, 2])
        c = L.mix(c, C['ear'], up)
        # queue
        tail = L.step(.31, .37, z)
        c = L.mix(c, C['tail'], tail * .85)
        c = L.mix(c, C['tail_dark'], tail * L.step(.25, .75, q.s1) * L.step(.35, .7, q.r1) * .75)
        c = L.mix(c, C['tail_tip'], L.step(.700, .755, z + .02 * L.fbm(P, 25, 2, 6)))
        tips = L.step(.60, .95, q.s1) * L.step(.52, .72, q.r1) * L.step(.42, .48, y) * (1 - head) * (1 - tail)
        c = c * (1 - C.get('tips', .3) * tips)[:, None]
        return c * (1 + .13 * (q.q - .5))[:, None]
    return coat


# --- Assemblage ------------------------------------------------------------------------------

TRIS = {'corps': 4200, 'tete': 6000, 'avant': 560, 'avant_bas': 360, 'avant_pied': 760, 'arriere': 640, 'arriere_bas': 360, 'arriere_pied': 760}


def renard(folder, p):
    b = At.Bete('fox', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips = tete(p)
    claws = {}
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'], claws[n] = pattes.canide(b, front, p.get('girth', .98), p.get('paw', .96), bone=.98)
    At.attacher(b, fields, .032, .042, (.003, .020), (.015, .040))
    guide, coat = sens(b, hd, p), p.get('coat', robe)(hd, p['colors'])
    b.swatches['poil'] = At.Meches(p['palette'], seed=5)
    ears = []
    for k, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):
        foot, P, out = ear(k, lean)
        ears.append((foot, P[3], out, .030))
    skin = tetes.peau(fields['tete'], hd, nose=((0, -.0150, .1835), (.0152, .0130, .0132)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=ears, grain=520,
                      tears=[[(k * .0290, .0070, .0775), (k * .0235, .0005, .0890), (k * .0220, -.0070, .1000)] for k in (1, -1)], rim=p.get('rim', (22, 17, 16)), bare=p.get('nose', (34, 30, 32)),
                      ear_in=p.get('ear_in', (112, 88, 78)), ear_hair=p.get('ear_hair', (142, 128, 110)), more=p.get('skin'))
    if 'before' in p:
        p['before'](b, fields, hd, p)
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .11), skin={'tete': skin, **({'corps': p['paint']} if 'paint' in p else {})}, strand=.0011,
                          dense={'tete': lambda q: 1.20 + .80 * L.step(-.02, .035, hd.inv(q)[:, 2])},
                          thin={'tete': lambda q: 1 - .55 * L.step(.045, .065, hd.inv(q)[:, 1]) - .50 * L.step(.05, .09, hd.inv(q)[:, 2])})
    At.yeux(b, hd, EYE, EYE_R, (.50, .04, .86), p.get('iris') or At.iris(*p.get('eye', ((200, 128, 34), (120, 58, 12))), pupil=(.13, .46), wide=1.10, white=(36, 26, 22), dim=p.get('eye_dim', .74)))
    pattes.griffes(b, claws, p.get('claw', (74, 64, 56)))
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, p)
    if 'after' in p:
        p['after'](b, dressed, hd, p, cut)
    return b


def meches(cut, hd, p):
    H = lambda q: hd.inv(q)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0], .015)
    cut('tete', .0115, lambda q, n: L.step(-.040, -.062, H(q)[:, 2]) * L.step(.42, .46, q[:, 1]) * L.step(-.27, -.30, q[:, 2]), long=1.30, wide=.25, lift=.15, segs=2)
    cut('tete', .0082, At.couture(cut.dressed['corps'][1], -.007, .024), long=1.25, wide=.27, lift=.10, segs=2, field=both)
    cut('tete', .0085, lambda q, n: near(H(q), (.076, -.056, -.018), (.036, .050, .046), .5, True), long=1.12, wide=.24, lift=.22, segs=2)
    cut('corps', .0140, lambda q, n: L.step(.35, .75, n[:, 1]) * L.step(.040, .026, np.abs(q[:, 0])) * band(q[:, 2], -.27, .29, .02), long=1.0, wide=.22, lift=.13, segs=2)
    cut('corps', .0120, lambda q, n: L.step(-.2, -.6, n[:, 2]) * band(q[:, 1], .30, .50, .02) * L.step(-.20, -.27, q[:, 2]), long=1.10, wide=.25, lift=.12, segs=2)
    cut('corps', .0150, lambda q, n: L.step(-.55, -.85, n[:, 1]) * band(q[:, 2], -.24, .20, .02), long=.95, wide=.24, lift=.10, segs=2, sag=.25)
    cut('corps', .0165, lambda q, n: L.step(.4, .7, np.abs(n[:, 0])) * band(q[:, 1], .36, .50, .02) * band(q[:, 2], -.26, .27, .02), long=1.0, wide=.25, lift=.07, segs=2)
    if not p.get('own_tail'):
        cut('corps', .0120, lambda q, n: L.step(.32, .36, q[:, 2]), long=.95, wide=.19, lift=.13, segs=3)
    cut('avant', .0110, lambda q, n: L.step(.35, .75, n[:, 2]) * band(q[:, 1], .23, .38, .02), long=1.2, wide=.28, lift=.10, segs=2)
    cut('arriere', .0115, lambda q, n: L.step(.35, .75, n[:, 2]) * band(q[:, 1], .24, .42, .02), long=1.1, wide=.27, lift=.09, segs=2)
    cut('tete', .0062, lambda q, n: near(H(q), (.030, .046, .002), (.013, .016, .012), .5, True), long=1.1, wide=.20, lift=.40, segs=2, way=(0, 1, .25),
        coat=lambda q: np.full((len(q.P), 3), p.get('ear_hair', (142, 128, 110)), F))                                       # poils blancs de l'oreille


# --- 27.1 : le roux des bruyères ------------------------------------------------------------------

def plumes_gueule(b, dressed, hd, p, cut):
    """Le reste du repas : trois plumes de tétras au coin de la gueule."""
    b.swatches['plume'] = T.Swatch(R.penne((34, 27, 24), (92, 72, 54), bar=(150, 134, 108), bars=5, tip=(158, 148, 130), seed=3), .10, .024, 1.3, unit=True)
    bag, f = L.Kitbag(), dressed['tete'][0]
    for x, y, q, way, ln, wd in ((-.017, -.0385, .140, (-1.0, -.30, .10), .115, .021), (-.018, -.0390, .128, (-1.0, -.62, -.25), .098, .019), (.017, -.0385, .136, (1.0, -.50, .15), .085, .018)):
        foot = hd.at(x * .55, y, q)
        R.grande_plume(bag, 'plume', foot, hd.way(*way), hd.way(0, .9, .45), ln, wd, .16, .10 * (1 if x < 0 else -1), .20, 6)
    b.bag('tete', bag, angle=60)


# --- 27.2 : le renard d'aurore ---------------------------------------------------------------------

NUIT = dict(flank=(44, 50, 68), saddle=(28, 32, 47), spine=(18, 21, 33), belly=(84, 92, 112), sock=(16, 18, 27), haunch=(48, 55, 74), throat=(112, 122, 142), neck=(42, 48, 66),
            skull=(38, 44, 60), bridge=(44, 50, 66), cheek=(116, 126, 146), tear=(24, 28, 40), ear=(16, 18, 28), tail=(26, 31, 48), tail_dark=(18, 22, 36), tail_tip=(26, 31, 48), tips=.30)
NUITS = At.Palette.of((16, 18, 28), (27, 31, 45), (42, 48, 66), (62, 70, 90), (92, 101, 122), (122, 132, 152), root=.64)
AURORE = At.Palette.of((16, 74, 48), (30, 122, 74), (64, 152, 98), (20, 104, 110), (30, 82, 132), (64, 54, 132), (104, 50, 124), (140, 74, 118), root=.42)
VOILE = [(0, .482, .285), (0, .488, .365), (0, .522, .455), (0, .592, .535), (0, .690, .580), (0, .785, .580), (0, .850, .545)]
CHARIOT = [(-.215, .468), (-.150, .487), (-.095, .474), (-.040, .462), (-.028, .418), (.045, .410), (.058, .470)]   # la Grande Ourse, sur le flanc (z, y)


def voile(P):
    """Couleur du feu de la queue : vert au pied, turquoise, bleu, violet, rose au bout."""
    _, s = At.along(P, VOILE, .1)
    s = np.clip(s + .16 * L.fbm(P, 9, 2, 14) + .55 * np.maximum(P[:, 1] - .80, 0), 0, 1)
    stops = np.array([0, .30, .48, .62, .76, .88, 1.0])
    tones = np.array([(16, 74, 48), (30, 122, 74), (24, 108, 100), (28, 86, 130), (62, 56, 134), (102, 50, 126), (140, 74, 118)], float)
    return np.stack([np.interp(s, stops, tones[:, i]) for i in range(3)], 1).astype(F)


def robe_nuit(hd, C):
    plain = robe(hd, C)

    def coat(q):
        c = plain(q)
        tail = L.step(.36, .50, q.P[:, 2])
        c = L.mix(c, voile(q.P) * .62, tail * L.step(-.2, .6, q.s1) * .95)                      # la lumière teinte le poil de dessous
        H = hd.inv(q.P)
        star = L.step(.030, .012, np.abs(H[:, 0]) + .55 * np.abs(H[:, 1] - .050) + .30 * np.abs(H[:, 2] - .034)) * L.step(.02, .035, H[:, 1])
        return L.mix(c, (138, 150, 170), star * .9)                                             # étoile du front
    return coat


def ciel(b):
    """Traits de la constellation et poussière d'étoiles, dans le poil."""
    lines = {}

    def body(t, c, h):
        if not lines:
            f = L.FIELDS['corps']
            for k in (1, -1):
                lines[k] = np.array([f.cast((k * .3, y, z), (-k, 0, 0)) for z, y in CHARIOT + CHARIOT[3:4]])
        for line in lines.values():
            d, s = L.seg_dist(t.P, L.spline(line, 60) if False else line)
            c = L.mix(c, (118, 140, 170), L.step(.0026, .0012, d) * L.step(.30, .42, np.abs((s / .012) % 1 - .5)) * .75)
        return c, h
    return body


def aurore(b, dressed, hd, p, cut):
    """Étoiles sur les flancs, longues mèches de lumière sur la queue, étincelles."""
    trunk = dressed['corps'][0]
    b.swatches['lueur_etoile'] = T.Swatch(M.flat_tile((96, 132, 150), (150, 176, 186), 3), .02, .02, 1.0, unit=True, shade=1.0)
    bag, rnd = L.Kitbag(), np.random.default_rng(8)
    for k in (1, -1):
        for j, (z, y) in enumerate(CHARIOT):
            q = trunk.cast((k * .3, y, z), (-k, 0, 0))
            R.etoile(bag, 'lueur_etoile', q, (k, .15, 0), (0, 1, 0), (.0115, .0095, .0105, .0085, .0095, .0125, .0115)[j], .0035)
        for j in range(16):                                                                      # poussière
            q = trunk.cast((k * .3, rnd.uniform(.40, .485), rnd.uniform(-.25, .27)), (-k, 0, 0))
            if q is None:
                continue
            R.etoile(bag, 'lueur_etoile', q, trunk.normal(q, .01)[0], (0, 1, .4), rnd.uniform(.0028, .0046), .0025, rnd.uniform(0, 1))
    b.bag('corps', bag, angle=60)
    lit = dict(mat='lueur_aurore', palette=AURORE, coat=lambda q: voile(q.P))
    on = lambda a, b_: lambda q, n: band(At.along(q, VOILE, .1)[1], a, b_, .02) * L.step(.34, .38, q[:, 2])
    cut('corps', .0125, on(.05, 1.0), long=1.0, wide=.20, lift=.13, segs=2)                       # dessous : poil de nuit
    cut('corps', .0165, on(.12, 1.1), long=1.20, wide=.25, lift=.20, segs=3, closed=True, **lit)
    cut('corps', .0250, on(.20, 1.1), long=1.95, wide=.150, lift=.30, segs=4, follow=.35, sag=-.45, bow=.16, thick=.30, jitter=.32, closed=True, **lit)      # langues de lumière qui montent
    bag = L.Kitbag()
    for j in range(16):
        s = rnd.uniform(.35, 1.0)
        c = L.spline(VOILE, 60)[int(s * 59)] + np.array([rnd.uniform(-.11, .11), rnd.uniform(.03, .20), rnd.uniform(-.03, .13)])
        R.etoile(bag, 'lueur_etoile', c, rnd.normal(0, 1, 3) + [0, 0, -1.2], (0, 1, 0), rnd.uniform(.004, .009), 0)
    b.bag('corps', bag, angle=60)
    b.lamp('corps', (0, .66, .74), (.35, 1.0, .70), 1.3, 1.6)
    b.lamp('corps', (0, 1.0, .48), (.62, .45, 1.0), .9, 1.4)


# --- 27.3 : le chapardeur --------------------------------------------------------------------------

CROISE = dict(flank=(98, 72, 48), saddle=(42, 36, 34), spine=(27, 24, 24), belly=(74, 66, 58), sock=(22, 20, 21), haunch=(92, 70, 50), throat=(126, 116, 101), neck=(100, 68, 42),
              skull=(104, 70, 42), bridge=(84, 60, 42), cheek=(136, 125, 108), tear=(26, 23, 23), ear=(22, 20, 21), tail=(74, 58, 45), tail_dark=(27, 24, 24), tail_tip=(148, 140, 126), tips=.45)
CROISES = At.Palette.of((22, 20, 21), (40, 34, 32), (62, 49, 40), (90, 66, 45), (116, 90, 64), (134, 122, 105), (150, 142, 128), root=.64)


def robe_croisee(hd, C):
    """Croix sombre sur le garrot, masque de voleur."""
    plain = robe(hd, C)

    def coat(q):
        c = plain(q)
        P, H = wander(q.P, 16, .010, 7), hd.inv(q.P)
        head = L.step(-.07, -.03, H[:, 2])
        cross = L.step(.034, .018, np.abs(P[:, 2] + .235 + .10 * (.52 - P[:, 1]))) * L.step(.34, .40, P[:, 1])
        c = L.mix(c, C['spine'], cross * .85 * (1 - head))
        ax = np.abs(H[:, 0])
        mask = L.step(.026, .016, np.abs(H[:, 1] - .012 - .30 * (ax - .030) + .16 * (H[:, 2] - .06))) * L.step(.004, .012, ax) * band(H[:, 2], .000, .100, .012)
        return L.mix(c, (24, 21, 21), mask * .92)
    return coat


def butin(b, dressed, hd, p, cut):
    """Écharpe de laine, sacoche qui déborde, trousseau, perles, bracelets sur la queue."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    blue, moss, rust, cream = (30, 58, 72), (72, 76, 42), (122, 62, 34), (148, 137, 112)                                  # tricotée avec des restes
    b.swatches['laine'] = R.tricot([(blue, .0408), (cream, .0068), (blue, .0136), (cream, .0136), (moss, .0340), (rust, .0136), (moss, .0068), (rust, .0272), (blue, .0204)], .3536, .100, .0068, 3, 1.3)
    b.swatches['cuir'] = T.Swatch(lambda t: M.leather(t, (48, 30, 20), (108, 72, 44), width=.024, stitch=.010, seed=7), .40, .040, 1.2, wrap=True, lie='across', v0=-.004)
    b.swatches['metal_or'] = T.Swatch(lambda t: M.iron(t, (120, 86, 30), (206, 164, 84), (80, 52, 22), .25, 5, .5), .12, .05, 1.2, wrap=True, lie='across')
    b.swatches['metal_argent'] = T.Swatch(lambda t: M.iron(t, (112, 112, 112), (186, 184, 176), (70, 66, 60), .30, 6, .5), .12, .04, 1.2, wrap=True, lie='across')
    b.swatches['metal_fer'] = R.fer((44, 42, 41), (104, 98, 92), (100, 58, 34), .45, 6, .12, .05)
    b.swatches['perle'] = T.Swatch(M.flat_tile((132, 126, 122), (176, 170, 164), 3), .02, .02, 1.0, unit=True)
    b.swatches['parchemin'] = T.Swatch(M.flat_tile((128, 108, 74), (166, 146, 106), 5), .06, .05, 1.0, unit=True)
    b.swatches['corde'] = R.corde()
    b.swatches['lueur_lanterne'] = T.Swatch(M.lamp_tile((56, 26, 6), (150, 88, 22), (196, 160, 90)), .052, .168, 1.4, unit=True, shade=1.0)
    bag = L.Kitbag()
    both = [trunk, head]
    # écharpe : deux tours et un pan qui flotte sur l'épaule
    for (c, axis, wide, thick, seed) in (((0, .490, -.296), (0, .42, -.91), .082, .025, 2), ((0, .506, -.318), (.08, .55, -.83), .066, .024, 5)):
        P, o = R.tour(both, c, L.unit(axis), (0, -1, 0), 44, .000, .4, 10)
        R.echarpe(bag, 'laine', P, o, axis, wide, thick, 1.6, seed)
    q = trunk.cast((-.3, .500, -.268), (1, 0, 0))
    R.pan(bag, 'laine', [trunk], q + np.array([-.018, .006, 0]), (-.1, -.75, .75), .205, .056, .0055, .010, 1.20, 1.0, 9, 7, 3, 'corde')
    R.pan(bag, 'laine', [trunk], q + np.array([-.016, -.006, -.020]), (0, -1, .10), .125, .052, .0055, .008, 1.15, 1.0, 7, 7, 6, 'corde')
    # sangle et sacoche
    P, o = R.tour([trunk], (0, .440, -.060), L.unit([0, .10, 1]), (0, 1, 0), 40, 0, .5, 8)
    info = K.strap(bag, 'cuir', trunk, P, .024, .0050, .007, 44, True, 4)
    side = trunk.cast((-.3, .455, -.030), (1, 0, 0))
    out = L.unit(trunk.normal(side, .03)[0] * [1, .35, .4])
    ob, at = R.sacoche(b, 'sacoche', 'cuir_sac', side + out * .022, out, (0, 1, 0), .118, .092, .044, 420, 4)
    b.put('corps', ob, lambda t: M.leather(t, (46, 28, 19), (106, 68, 42), seed=9), weight=1.3)
    K.buckle(bag, 'metal_or', at(0, -.018, .034), out, (0, 1, 0), .012, .016, .0018)
    R.tourne(bag, 'metal_or', at(-.026, .024, .004), at(-.034, 1.0, .10) - at(0, 0, 0), [(0, .010), (.012, .006), (.020, .0045), (.026, .010), (.034, .0165), (.048, .0185), (.060, .0195), (.0605, .0170), (.045, .0150), (.036, .002)], 12)   # coupe
    R.tourne(bag, 'metal_argent', at(.016, .022, -.004), at(.30, 1.0, .05) - at(0, 0, 0), [(0, .003), (.055, .0026), (.062, .0058), (.066, .0032), (.072, .0085), (.080, .0095), (.0805, .006), (.074, .002)], 9)                  # chandelier
    w = at(.060, .40, .10) - at(0, 0, 0)
    L.tube(bag, 'parchemin', [at(.036, .020, .004), at(.036, .020, .004) + L.unit([w[0], .10, w[2]]) * .070], [.0095, .0095], 9, unit=True)
    L.tube(bag, 'laine', [at(.036, .020, .004) + L.unit([w[0], .10, w[2]]) * x for x in (.046, .052)], [.0105, .0105], 9, ref=.01)
    line = [at(-.046, .026, .026), at(-.050, .004, .038), at(-.030, -.020, .046), at(-.004, -.006, .044), at(.010, .026, .030)]                                                                                          # collier de perles
    for c in L.spline(line, 19):
        K.ball(bag, 'perle', c, .0052, rows=3, sides=6)
    # bourse, de l'autre côté
    side = trunk.cast((.3, .440, -.058), (-1, 0, 0))
    n = trunk.normal(side, .02)[0]
    # bourse et lanterne
    ob = K.pouch('bourse', 'cuir_bourse', 260, 3, .0036)
    L.place(ob, side + n * .026 + np.array([0, -.018, .004]), (0, -math.pi / 2, 0), .62)
    b.put('corps', ob, lambda t: M.leather(t, (70, 30, 22), (128, 66, 42), seed=3), weight=1.3)
    top = trunk.cast((-.3, .480, .100), (1, 0, 0))
    hook = top + np.array([-.030, .010, 0])
    P, o = R.tour([trunk], (0, .450, .098), (0, 0, 1), (0, 1, 0), 36, 0, .5, 8)
    K.strap(bag, 'cuir', trunk, P, .018, .0045, .007, 40, True, 4)
    L.tube(bag, 'metal_fer', L.spline([top + np.array([0, .004, 0]), top + np.array([-.018, .012, 0]), hook, hook + np.array([-.004, -.012, 0])], 8), [.0024] * 8, 5)
    fire = K.lantern(bag, 'metal_fer', 'lueur_lanterne', hook + np.array([-.003, -.008, 0]), .0235, .052)
    # bracelets d'or volés, enfilés sur la queue
    line = L.spline(TAIL, 60)
    for i, r, mat in ((15, .0056, 'metal_or'), (19, .0044, 'metal_argent'), (25, .0060, 'metal_or'), (29, .0040, 'metal_or')):
        ax = L.unit(line[i + 1] - line[i - 1] + np.random.default_rng(i).uniform(-.004, .004, 3))
        P, o = R.tour([trunk], line[i], ax, (0, 1, 0), 26, .004 + r * .5, .2, 10)
        K.closed_tube(bag, mat, P, r, 7, np.array(o))
    b.bag('corps', bag, angle=40)
    b.lamp('corps', fire + np.array([-.045, 0, 0]), (1.0, .70, .34), 1.1, 1.5)
    # trousseau qui pend de la gueule, anneau à l'oreille
    bag = L.Kitbag()
    c, y, z = hd.at(-.0215, -.0505, .126), hd.way(0, 1, .1), hd.way(-.25, 0, 1)
    K.closed_tube(bag, 'metal_fer', [c + (y * math.cos(a) + z * math.sin(a)) * .0165 * hd.s for a in np.arange(14) / 14 * math.tau], .0020, 5, hd.way(1, 0, 0))
    for j, (lean, ln, mat) in enumerate(((.42, .056, 'metal_fer'), (.02, .070, 'metal_or'), (-.40, .060, 'metal_fer'))):
        foot = c + (-y * math.cos(lean) + z * math.sin(lean)) * .0125 * hd.s + hd.way(-1, 0, 0) * (.0022 * (j - 1))
        R.cle(bag, mat, foot, hd.way(-.10 + .05 * j, -1, .55 * lean), hd.way(-.25, 0, 1 if j != 1 else -1), ln, .0023)
    foot, E, o = ear(-1, p['ears'][1])
    e = hd.at(*(E[1] * .55 + E[2] * .45 + np.array([-.0235, 0, 0])))
    K.closed_tube(bag, 'metal_or', [e + (hd.way(-1, -.5, 0) * math.cos(a) + hd.way(-.3, .5, .9) * math.sin(a)) * .0125 for a in np.arange(12) / 12 * math.tau], .0021, 5, hd.way(0, .5, -.6))
    b.bag('tete', bag, angle=40)


MODELS = {
    '27.1': dict(colors=ROUX, palette=RUSTS, notch=1, after=plumes_gueule),
    '27.2': dict(colors=NUIT, palette=NUITS, coat=robe_nuit, tail_line=VOILE, tail=.82, brush=1.0, high=1.06, own_tail=True, rim=(14, 14, 20), nose=(22, 22, 30), ear_in=(70, 74, 92), ear_hair=(120, 130, 150),
                 eye=((96, 206, 166), (18, 96, 92)), eye_dim=.72, claw=(60, 64, 78), after=aurore,
                 before=lambda b, f, hd, p: (b.swatches.update(lueur_aurore=At.Meches(AURORE, seed=8, strands=5, shade=1.0)), p.update(paint=ciel(b)))),
    '27.3': dict(colors=CROISE, palette=CROISES, coat=robe_croisee, notch=1, ears=(.35, .05), locks=.80, head=.93, girth=1.0, eye=((214, 150, 50), (120, 66, 18)), after=butin),
}

if __name__ == '__main__':
    renard(sys.argv[2], MODELS[sys.argv[3]]).finish()
