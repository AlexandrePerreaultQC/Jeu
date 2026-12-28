"""PNJ 31, l'ours : trois propositions d'Opus.
31.1 le vieux balafré, 31.2 le pilleur de ruches, 31.3 l'ours des pierres levées.

/tmp/bv/bin/python ours.py <copie du jeu> <dossier de sortie> 31.1 [brouillon]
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
import pelage
import tetes

EYE, EYE_R = (.0690, .0300, .1540), .0200
HINGE = (-.085, .030)


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    """Tonneau massif, bosse de l'épaule, croupe ronde plus basse, bout de queue."""
    f = vol((-.62, .62), (.26, 1.72), (-1.04, 1.24), .0098)
    b = p.get('bulk', 1.0)
    zs = [(-.72, .97), (-.58, .98), (-.35, .98), (0, .95), (.35, .955), (.62, .965), (.86, .98)]
    f.loft([(0, y, z) for z, y in zs], np.array([.24, .35, .41, .42, .41, .37, .22]) * b,
           [.26, .39, .39, .35, .33, .31, .20], [.36, .46, .48, .47, .45, .39, .20], .03, 44)
    f.ell((0, .985, .80), (.29, .29, .26), .10)                                             # croupe ronde
    f.ell((0, 1.335, -.43), (.18, .15 * p.get('hump', 1.0), .36), .14)                      # bosse
    f.ell((.25, .95, -.56), (.15, .34, .22), .10, (.15, 0, .10), both=True)                 # épaule
    f.ell((.235, .92, .54), (.17, .32, .27), .10, (-.15, 0, .06), both=True)                # croupe
    f.ell((0, .84, -.70), (.22, .27, .16), .08)                                             # poitrail
    f.ell((0, .60, .05), (.32, .14, .46), .10)                                              # ventre
    f.ell((0, 1.14, .90), (.055, .080, .06), .04)
    f.stroke([(.30, 1.22, -.28), (.40, .98, -.24), (.38, .70, -.26)], .07, .020, 0, .7, 20, both=True)   # derrière l'épaule
    f.stroke([(.30, 1.16, .34), (.38, .95, .28), (.34, .70, .30)], .06, .014, 0, .6, 20, both=True)      # devant la cuisse
    return f


def tete(p):
    s = p.get('head', 1.06)
    f = vol((-.42, .42), (.70, 1.74), (-1.58, -.44), .0072)
    hd = At.Tete(f, p.get('at', (0, 1.30, -1.05)), p.get('pitch', -.16), s)
    a = hd.at(0, .02, -.03)
    c, d = np.array([0, 1.10, -.68]), np.array([0, 1.02, -.52])
    f.loft([a, a * .5 + c * .5 + [0, .015, 0], c, d], [.165, .225, .285, .27], [.150, .200, .250, .22], [.180, .275, .400, .36], .05, 30)
    hd.ell((0, 0, 0), (.160, .140, .165), .04)
    hd.ell((0, .070, .060), (.112, .062, .095), .05)                                        # front bombé
    hd.ell((.108, -.055, -.010), (.076, .098, .115), .05, both=True)                       # mâchoires
    hd.ell((.080, -.020, .110), (.055, .050, .070), .04, both=True)                        # pommettes
    hd.loft([(0, -.030, .120), (0, -.044, .200), (0, -.050, .275), (0, -.050, .325)], [.100, .077, .066, .053], [.078, .057, .050, .043], [.066, .055, .048, .036], .03, 26)
    hd.path([(0, .040, .140), (0, .014, .215), (0, .000, .300)], [.034, .028, .026], .03)
    hd.ell((.064, .064, .128), (.040, .017, .040), .03, (.10, .30, -.22), both=True)        # arcades
    hd.ell((.050, -.078, .235), (.026, .030, .075), .022, (0, .12, 0), both=True)          # babines
    jaw = p.get('jaw', 0.0)
    low = tetes.charniere(HINGE, jaw)
    if jaw:
        hd.ell(low(0, -.092, .080), (.072, .040, .060), .02)
        hd.path([(0, -.075, .318), (0, -.082, .20), (0, -.086, .10)], [.030, .040, .044], .008, 16, 'cut', ((0, 1, 0), .60))
        for k in range(4 if jaw > .3 else 0):                                               # nez plissé
            q = .275 - .034 * k
            hd.stroke([(.004, .012 + .009 * k, q + .010), (.034 + .004 * k, -.002 + .008 * k, q), (.056 + .006 * k, -.034 + .005 * k, q - .022)], .010, .0060 - .0008 * k, 0, .5, 14, both=True)
    hd.loft([low(0, -.120, .060), low(0, -.118, .160), low(0, -.106, .240), low(0, -.100, .288)], [.078, .058, .044, .031], [.036, .026, .020, .017], [.052, .040, .030, .021], .015, 20)
    hd.ell((0, -.020, .340), (.038, .030, .026), .014)                                       # truffe
    hd.ell((.0200, -.024, .360), (.0100, .0085, .016), .004, (0, -.5, 0), 'cut', both=True)
    hd.stroke([(.026, -.030, .358), (.036, -.034, .342)], .005, .006, both=True)
    hd.stroke([(0, -.010, .366), (0, -.040, .362), (0, -.066, .348)], .005, .005, 0, .3)
    for side, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):
        oreille(hd, side, lean, p.get('torn', 0) == side)
    if jaw:
        lips = None
    else:
        hd.loft([(0, -.092, .080), (0, -.092, .170), (0, -.084, .250), (0, -.080, .310)], [.080, .062, .052, .036], .028, .028, .014)
        half = [(0, -.078, .336), (.030, -.080, .322), (.056, -.092, .250), (.070, -.100, .180), (.080, -.100, .132)]
        lips = [f.line(hd.pts([(k * x, y, q) for x, y, q in half]), 26) for k in (-1, 1)]
        for q in lips:
            f.stroke(q, .0085, .0075, .002, .6)
    A.eye_hole(hd, *EYE, EYE_R, 1.14, p.get('open', .66), p.get('slant', .20), .0075)
    return f, hd, lips, low


def oreille(hd, side, lean, torn=False):
    """Petite oreille ronde, creuse devant."""
    c = np.array([(.126 + .010 * lean) * side, .128 - .030 * lean, -.050 - .040 * lean])
    out = L.unit([.35 * side, .10, 1.0]) if lean < .5 else L.unit([.8 * side, .35, .55])
    up = L.unit([.45 * side, 1, -.10 - .8 * lean])
    foot = c - up * .040
    hd.loft([foot, c, c + up * .035, c + up * .056], [.050, .060, .046, .016], [.026, .024, .016, .008], [.028, .026, .018, .008], .022, 20, up=out)
    hd.ell(c + out * .026 + up * .004, (.037, .042, .024), .006, (0, .3 * side, -.42 * side), 'cut')
    if torn:
        hd.ell(c + up * .050 + np.array([.022 * side, 0, 0]), (.026, .022, .05), .004, (0, 0, .5 * side), 'cut')


def patte(b, front, p):
    """Pattes de plantigrade : épaisses, larges pieds à cinq doigts. Symétriques en travers."""
    n = 'avant' if front else 'arriere'
    hip, sole = b.joint(n), b.joint(n + '_pied')
    x, z, fwd = hip[0], sole[2], (0, 0, -1)
    if front:
        up = vol((x - .20, x + .20), (.18, .98), (-.90, -.34), .0076)
        up.ell((x, .70, -.585), (.130, .245, .180), .05, (-.06, 0, 0))
        up.loft([(x, .72, -.57), (x, .60, -.59), (x, .45, -.62), (x, .33, -.65), (x, .292, -.655), (x, .255, -.655)],
                [.125, .130, .112, .096, .094, .080], [.140, .148, .126, .102, .100, .085], [.165, .175, .140, .108, .098, .082], .04, 34, up=fwd)
        up.ell((x, .55, -.470), (.066, .100, .080), .06)                                     # coude
        for sx in (1, -1):
            up.stroke([(x + sx * .115, .64, -.56), (x + sx * .100, .48, -.60), (x + sx * .080, .34, -.64)], .030, .009, 0, .6, 16)
        low = vol((x - .16, x + .16), (-.03, .44), (-.84, -.46), .0068)
        low.loft([(x, .345, -.652), (x, .292, -.655), (x, .20, -.636), (x, .10, -.612), (x, .05, -.602)], [.083, .097, .094, .092, .086], [.088, .104, .098, .094, .088], [.086, .100, .098, .096, .090], .03, 28, up=fwd)
    else:
        up = vol((x - .21, x + .21), (.19, .98), (.30, .92), .0076)
        up.ell((x, .72, .580), (.145, .260, .225), .05, (-.18, 0, 0))
        up.loft([(x, .66, .58), (x, .52, .60), (x, .42, .66), (x, .345, .712), (x, .305, .726), (x, .27, .718)],
                [.145, .132, .106, .090, .086, .076], [.205, .165, .118, .098, .092, .080], [.200, .160, .112, .094, .090, .080], .04, 34, up=fwd)
        up.ell((x, .55, .430), (.090, .120, .085), .06)                                      # genou
        for sx in (1, -1):
            up.stroke([(x + sx * .120, .62, .64), (x + sx * .100, .46, .68), (x + sx * .076, .35, .74)], .030, .010, 0, .5, 16)
        low = vol((x - .16, x + .16), (-.03, .46), (.46, .92), .0068)
        low.loft([(x, .350, .728), (x, .305, .726), (x, .21, .688), (x, .11, .638), (x, .05, .606)], [.076, .088, .084, .086, .084], [.080, .092, .088, .088, .086], [.082, .094, .090, .092, .090], .03, 28, up=fwd)
        low.ell((x, .240, .765), (.050, .080, .050), .05)                                    # talon
    k = p.get('paw', 1.0)
    foot = vol((x - .19, x + .19), (-.05, .24), (z - .34, z + .20), .0056)
    back = .020 if front else .060
    foot.loft([(x, .100, z - .004), (x, .082, z - .010), (x, .064, z - .050)], [.078, .096, .112 * k], [.082, .100, .118], [.084, .100, .105], .03, 14, up=fwd)
    foot.ell((x, .052, z - .070 + back * .4), (.112 * k, .052, .135 * k + back * .5), .03)
    claws = []
    for dx, dz, r in ((0, -.200, .036), (.052, -.190, .035), (.098, -.155, .031)):
        for sx in ((1, -1) if dx else (1,)):
            c = np.array([x + sx * dx * k, .046 * k, z + dz * k])
            out = L.unit([sx * dx * 2.4, 0, -1])
            foot.path([c - out * .090 + [0, .030, 0], c + [0, .016, 0], c + out * .026 + [0, -.006, 0]], [r * .90 * k, r * 1.06 * k, r * .80 * k], .012, 14)
            claws.append((c + out * .044 * k + [0, .004, 0], out))
    foot.shape(lambda X, Y, Z: -Y, (x - .4, -.10, z - .6), (x + .4, .06, z + .6), .004, 'keep')
    return up, low, foot, claws


# --- Sens du poil ------------------------------------------------------------------------

def sens(b, hd, p):
    k, r = p.get('hair', 1.0), p.get('ruff', 1.0)
    g, at, x = pelage.Reperes(), hd.pts, b.x
    g.ligne(at([(0, .010, .330), (0, .032, .220), (0, .095, .120), (0, .140, .010), (0, .110, -.140)]), [.013, .016, .026, .042, .070], .10)
    g.ligne(at([(.058, -.050, .310), (.085, -.050, .200), (.140, -.045, .060)]), [.013, .018, .040], .08)
    g.ligne(at([(.160, -.060, .050), (.185, -.100, -.060), (.200, -.150, -.150)]), [.044, .080 * r, .100 * r], .09, lean=(.30, -.15, 0))
    g.ligne(at([(0, -.130, .270), (0, -.155, .140), (0, -.180, .0)]), [.013, .026, .065], .08)
    g.ligne(at([(.110, .110, -.030), (.150, .190, -.050)]), [.030, .026], .06)
    a, c = hd.at(0, .100, -.150), np.array([0, 1.52, -.50])
    g.ligne([a, (a + c) / 2 + [0, .02, 0], c], [.090 * k * r, .115 * k * r, .120 * k], .16)
    a, c = hd.at(.170, -.060, -.120), np.array([.36, 1.05, -.52])
    g.ligne([a, (a + c) / 2 + [.02, 0, 0], c], [.095 * k * r, .110 * k * r, .095 * k], .16, lean=(.05, -.30, 0))
    a = hd.at(0, -.200, -.060)
    g.ligne([a, (0, .88, -.92), (0, .64, -.76), (0, .48, -.56)], [.085 * k, .110 * k, .115 * k, .105 * k], .16)
    g.ligne([(0, 1.53, -.46), (0, 1.37, -.10), (0, 1.31, .25), (0, 1.29, .60), (0, 1.25, .80)], [.120 * k, .090 * k, .080 * k, .085 * k, .085 * k], .20)
    g.ligne([(0, 1.24, .84), (0, 1.08, 1.02), (0, .84, 1.06), (0, .64, .92)], [.085 * k, .095 * k, .095 * k, .085 * k], .18, lean=(0, -.3, 0))
    g.ligne([(.27, 1.14, .74), (.31, .96, .90), (.28, .72, .86)], [.080 * k, .085 * k, .080 * k], .16, lean=(0, -.45, 0))
    g.ligne([(.40, 1.05, -.50), (.44, 1.0, -.10), (.43, 1.0, .30), (.38, .98, .66)], [.090 * k, .080 * k, .075 * k, .080 * k], .20, lean=(0, -.42, 0))
    g.ligne([(.36, .66, -.46), (.36, .60, -.10), (.34, .62, .30), (.30, .68, .60)], [.095 * k, .110 * k, .105 * k, .085 * k], .18, lean=(0, -.55, 0))
    g.ligne([(0, .50, -.50), (0, .47, -.10), (0, .49, .30), (0, .56, .60)], [.105 * k, .120 * k, .110 * k, .085 * k], .18, lean=(0, -.35, 0))
    g.ligne([(x, .82, -.58), (x, .55, -.60), (x, .36, -.645), (x, .27, -.65)], [.088 * k, .074 * k, .058 * k, .050 * k], .15, lean=(0, 0, .30))
    g.ligne([(x, .26, -.65), (x, .13, -.615), (x, .07, -.62), (x, .05, -.77)], [.050 * k, .044 * k, .040, .022], .12)
    g.ligne([(x, .84, .55), (x, .58, .59), (x, .42, .66), (x, .31, .72)], [.088 * k, .080 * k, .064 * k, .050 * k], .16, lean=(0, 0, .30))
    g.ligne([(x, .29, .72), (x, .14, .65), (x, .07, .60), (x, .05, .43)], [.050 * k, .044 * k, .040, .022], .12)
    return g


# --- Peinture ------------------------------------------------------------------------------

BRUN = dict(flank=(64, 49, 38), saddle=(49, 38, 30), hump=(58, 45, 35), belly=(39, 30, 25), leg=(33, 26, 23), throat=(50, 38, 30), skull=(70, 54, 41), muzzle=(100, 82, 63),
            cheek=(74, 57, 43), brow=(54, 41, 32), ear=(42, 32, 26), silver=(140, 124, 102), tips=.42)
BROWNS = At.Palette.of((30, 24, 21), (42, 33, 27), (54, 42, 33), (67, 52, 40), (82, 65, 50), (102, 84, 66), (126, 108, 86), root=.62)


def robe(hd, C):
    def coat(q):
        P = wander(q.P, 7, .045, 3)
        H = hd.inv(P)
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        head = L.step(-.190, -.090, H[:, 2]) * L.step(-.40, -.26, H[:, 1])
        c = np.full((len(P), 3), C['flank'], F)
        c = L.mix(c, C['saddle'], L.step(1.02, 1.26, y + .10 * L.fbm(P, 3, 2, 8)) * (1 - head))
        c = L.mix(c, C['hump'], near(P, (0, 1.40, -.50), (.42, .34, .46), .7) * (1 - head))
        c = L.mix(c, C['belly'], L.step(.78, .56, y) * (1 - head))
        c = L.mix(c, C['leg'], L.step(.66, .42, y) * L.step(.10, .17, x))
        c = L.mix(c, C['throat'], L.step(0, -.7, q.N[:, 1]) * L.step(-.70, -.86, z) * (1 - head) * .7)
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['cheek'], near(H, (.150, -.050, .020), (.090, .110, .120), .6, True) * head)
        c = L.mix(c, C['muzzle'], L.step(.130, .220, H[:, 2] - .35 * (H[:, 1] + .03)) * head)
        c = L.mix(c, C['brow'], near(H, (.075, .070, .120), (.060, .034, .050), .6, True) * .8)
        c = L.mix(c, C['ear'], L.step(.110, .150, H[:, 1]) * L.step(.080, .105, np.abs(H[:, 0])) * L.step(.03, .0, H[:, 2]))
        top = L.step(.95, 1.25, y) * (1 - .55 * head)                                       # jarres argentées du dos
        tips = L.step(.55, .95, q.s1) * L.step(.42, .62, q.r1) * np.maximum(top, near(P, (.38, .95, -.55), (.20, .34, .30), .6, True))
        c = L.mix(c, C['silver'], tips * C.get('tips', .5))
        return c * (1 + .14 * (q.q - .5))[:, None]
    return coat


# --- Assemblage ----------------------------------------------------------------------------

TRIS = {'corps': 6600, 'tete': 6600, 'avant': 1000, 'avant_bas': 560, 'avant_pied': 1300, 'arriere': 1100, 'arriere_bas': 560, 'arriere_pied': 1300}


def ours(folder, p):
    b = At.Bete('bear', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips, low = tete(p)
    claws = {}
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'], claws[n] = patte(b, front, p)
    At.attacher(b, fields, .09, .12, (.008, .055), (.040, .11))
    if 'before' in p:
        p['before'](b, fields, hd, low, p)
    guide, coat = sens(b, hd, p), p.get('coat', robe)(hd, p['colors'])
    b.swatches['poil'] = At.Meches(p['palette'], seed=5)
    ears = []
    for k, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):
        c = np.array([(.126 + .010 * lean) * k, .128 - .030 * lean, -.050 - .040 * lean])
        out = L.unit([.35 * k, .10, 1.0]) if lean < .5 else L.unit([.8 * k, .35, .55])
        up = L.unit([.45 * k, 1, -.10 - .8 * lean])
        ears.append((c - up * .040, c + up * .040, out, .040))
    skin = tetes.peau(fields['tete'], hd, nose=((0, -.020, .340), (.042, .034, .032)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R,
                      tears=[[(k * .060, .022, .176), (k * .052, .010, .196), (k * .050, -.002, .214)] for k in (1, -1)], lips=lips, ears=ears, grain=230,
                      ear_in=p.get('ear_in', (74, 54, 42)), ear_hair=p.get('ear_hair', (118, 92, 66)), rim=p.get('rim', (24, 20, 19)), bare=p.get('nose', (38, 34, 35)),
                      low=low, mouth=(.330, .078), more=balafres(hd) if p.get('blind') else p.get('skin'))
    face = lambda q: hd.inv(q)
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .11), skin={'tete': skin}, strand=.0022,
                          dense={'tete': lambda q: 1.15 + .85 * L.step(-.02, .08, face(q)[:, 2])},
                          thin={'tete': lambda q: 1 - .45 * L.step(.100, .130, face(q)[:, 1]) - .50 * L.step(.10, .18, face(q)[:, 2])})
    At.yeux(b, hd, EYE, EYE_R, (.52, .05, .84), blind=p.get('blind'), recipe=p.get('iris') or At.iris(*p.get('eye', ((112, 66, 26), (52, 28, 12))), pupil=(.34, .34), wide=1.05, white=(48, 38, 34), dim=p.get('eye_dim', .8)))
    for n, spots in claws.items():
        bag = L.Kitbag()
        for foot, way in spots:
            At.griffe(bag, 'corne', foot, way + np.array([0, .10, 0]), (0, 1, 0), (.098 if n == 'avant' else .066) * p.get('claws', 1.0), .0135, .95, .6, 7, 6, .06)
        b.bag(n + '_pied', bag, {'corne': At.corne(p.get('claw', (150, 132, 102)), (52, 43, 36), tip=(176, 160, 128))}, weight=1.0)
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, p)
    if 'after' in p:
        p['after'](b, dressed, hd, low, p, cut)
    return b


def meches(cut, hd, p):
    H = lambda q: hd.inv(q)
    stand = p.get('stand', 0.0)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0], .04)
    cut('tete', .031, lambda q, n: L.step(-.09, -.15, H(q)[:, 2]) * L.step(.92, 1.02, q[:, 1]) * L.step(-.62, -.70, q[:, 2]), long=1.25, wide=.24, lift=.16 + stand * .5, segs=3)
    cut('tete', .025, At.couture(cut.dressed['corps'][1], -.016, .060), long=1.20, wide=.25, lift=.10, segs=3, field=both)
    cut('tete', .024, lambda q, n: near(H(q), (.180, -.120, -.050), (.090, .120, .130), .5, True), long=1.05, wide=.24, lift=.18, segs=3)
    cut('corps', .034, lambda q, n: L.step(.35, .75, n[:, 1]) * L.step(.24, .10, np.abs(q[:, 0])) * band(q[:, 2], -.66, .90, .06), long=1.05 + stand, wide=.24, lift=.14 + stand, segs=2)
    cut('corps', .037, lambda q, n: L.step(-.2, -.6, n[:, 2]) * band(q[:, 1], .54, 1.0, .06) * L.step(-.5, -.66, q[:, 2]), long=1.10, wide=.25, lift=.12, segs=2)
    cut('corps', .038, lambda q, n: L.step(-.45, -.80, n[:, 1]) * band(q[:, 2], -.55, .60, .06), long=1.0, wide=.24, lift=.12, segs=2, sag=.35)
    cut('corps', .044, lambda q, n: band(q[:, 1], .62, 1.15, .08) * L.step(.5, .8, np.abs(n[:, 0])) * band(q[:, 2], -.60, .75, .08), long=1.0, wide=.25, lift=.09, segs=2)
    cut('avant', .032, lambda q, n: L.step(.30, .75, n[:, 2]) * band(q[:, 1], .34, .66, .04), long=1.3, wide=.26, lift=.12, segs=2)
    cut('avant', .040, lambda q, n: L.step(.3, .7, np.abs(n[:, 0])) * band(q[:, 1], .34, .80, .04), long=1.0, wide=.27, lift=.08, segs=2)
    cut('arriere', .034, lambda q, n: L.step(.30, .75, n[:, 2]) * band(q[:, 1], .38, .74, .04), long=1.2, wide=.26, lift=.11, segs=2)
    cut('arriere', .042, lambda q, n: L.step(.3, .7, np.abs(n[:, 0])) * band(q[:, 1], .36, .84, .04), long=1.0, wide=.27, lift=.08, segs=2)
    for n in ('avant_bas', 'arriere_bas'):
        cut(n, .030, lambda q, m: band(q[:, 1], .10, .26, .03), long=1.15, wide=.30, lift=.10, segs=2, sag=.3)


# --- 31.1 : le vieux balafré ------------------------------------------------------------------

UPPER = [(.0310, -.076, .300, .062, .0125, .45, .08), (.0440, -.090, .245, .013, .0085, .1, 0), (.0500, -.093, .218, .015, .0100, .1, 0), (.0545, -.096, .188, .017, .0110, .1, 0), (.0585, -.098, .158, .016, .0110, .1, 0)] + \
        [(.0050 + .0090 * i, -.074, .318 - .004 * i, .017, .0052, .2, .10) for i in range(3)]
LOWER = [(.0250, -.086, .268, .054, .0110, .40, .12), (.0380, -.090, .212, .013, .0090, .1, 0), (.0430, -.091, .184, .015, .0100, .1, 0), (.0475, -.092, .156, .015, .0105, .1, 0)] + \
        [(.0045 + .0075 * i, -.084, .284 - .003 * i, .015, .0046, .2, .12) for i in range(3)]


def balafres(hd):
    """Quatre griffures sur l'œil et le museau, une longue entaille à l'épaule. Peau pâle, poil parti."""
    lines = {}

    def head(t, c, h, H):
        if not lines:
            f = L.FIELDS.get('tete')
            for j in range(3):
                pts = [(-.020 - .026 * j, .110 - .012 * j, .080 - .020 * j), (-.046 - .022 * j, .052 - .006 * j, .142 - .010 * j), (-.066 - .016 * j, -.004, .172 - .014 * j), (-.080 - .010 * j, -.056, .176 - .020 * j)]
                P = hd.pts(pts)
                lines[j] = L.spline(P if f is None else np.array([f.settle(q)[0] for q in P]), 18)
        for j, line in lines.items():
            A.scar(t, c, h, line, .0125 - .0016 * j, (166, 122, 108))
        return c, h
    return head


def vieux(b, dressed, hd, low, p, cut):
    """Crocs, trois flèches restées dans le dos et l'épaule, une lance rompue."""
    tetes.dents(b, hd, low, UPPER, LOWER, ((140, 118, 80), (206, 192, 160)))
    tetes.langue(b, hd, [low(0, -.092, .070), low(0, -.084, .130), low(0, -.080, .190), low(0, -.086, .240), low(0, -.096, .262)], [.030, .033, .031, .026, .014], [.011, .013, .011, .009, .005], pas=.0046)
    R.trousse(b)
    trunk = dressed['corps'][0]
    bag = L.Kitbag()
    for k, (x, y, z, way, seen, broken) in enumerate(((1, 1.14, -.18, (.75, .75, .30), .44, False), (1, 1.02, .06, (.90, .52, .42), .40, False), (1, 1.20, -.40, (.70, .85, .05), .17, True),
                                                      (-1, 1.12, .16, (-.82, .62, .35), .42, False), (-1, 1.00, -.30, (-.95, .30, .28), .15, True))):
        q = trunk.cast((x * 1.2, y, z), (-x, 0, 0))
        R.fleche(bag, q, way, seen, .0078, broken, seed=k + 2)
    b.bag('corps', bag, angle=35)


# --- 31.2 : le pilleur de ruches ----------------------------------------------------------------

BLOND = dict(flank=(112, 82, 48), saddle=(92, 65, 38), hump=(104, 76, 45), belly=(82, 58, 36), leg=(64, 46, 31), throat=(116, 90, 58), skull=(118, 90, 56), muzzle=(138, 114, 80),
             cheek=(126, 98, 62), brow=(92, 67, 42), ear=(78, 56, 36), silver=(158, 136, 98), tips=.35)
BLONDS = At.Palette.of((56, 40, 27), (74, 53, 34), (92, 67, 41), (110, 82, 50), (126, 98, 62), (142, 116, 78), (156, 132, 94), root=.64)


def barbouille(t, c, h, H):
    """Miel étalé sur les lèvres et le menton."""
    n = L.fbm(t.P, 22, 3, 31)
    m = L.step(.0, .35, n + .30 - np.abs(H[:, 1] + .094) * 9) * L.step(.12, .22, H[:, 2]) * L.step(.40, .34, H[:, 2])
    c = L.mix(c, L.mix((84, 46, 14), (146, 92, 36), np.clip(.5 + n, 0, 1)), m * .75)
    return c, h * (1 - .8 * m)


def pilleur(b, dressed, hd, low, p, cut):
    """Ruche de paille éventrée sur la bosse, miel qui coule et qui luit, abeilles furieuses."""
    R.rucher(b)
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    bag = L.Kitbag()
    base, up = np.array([.045, 1.415, -.33]), L.unit([.34, 1, .20])
    u, v, w = R.ruche(bag, base, up, .215, .36, 12, (-2.9, -.75), 3, .62)
    slabs = []
    for k in range(5):                                                                              # rayons pendus au plafond de la ruche
        o = (k - 2) * .056
        far = math.sqrt(max(.175 ** 2 - o * o, .002))
        slabs.append((base + w * .17 + u * o * 1.0 - v * .012, far * .92, .150 - abs(k - 2) * .016, .026, u))
    ob, paint, _ = R.rayon('rayons', slabs, seed=4, tris=1500)
    b.put('corps', ob, paint, 1.5)
    foot = lambda a, r_=.20: base + (u * math.cos(a) + v * math.sin(a)) * r_
    for k, (a, ln, r) in enumerate(((-2.6, .52, .019), (-2.05, .66, .024), (-1.55, .44, .017), (-1.05, .30, .015), (1.2, .30, .015), (2.6, .40, .018), (.3, .34, .016))):
        R.coulee(bag, 'lueur_miel', trunk, foot(a), ln, r, 20 + k, .016)
    rnd = np.random.default_rng(5)
    for k in range(13):                                                                             # abeilles sur la paille, les rayons et le poil
        a, t = rnd.uniform(-3.1, 3.1), rnd.uniform(.1, .95)
        rad = .225 * math.sqrt(max(1 - max(t - .30, 0) ** 2 / .49, .02))
        out = u * math.cos(a) + v * math.sin(a)
        R.abeille(bag, base + w * t * .36 + out * (rad + .006), L.unit(out + w * max(t - .3, 0)), w + rnd.uniform(-.8, .8, 3), .036, k)
    for k in range(9):
        q = base + rnd.uniform(-1, 1, 3) * [.42, .14, .42] + [0, .20, 0]
        R.abeille(bag, q, (0, 1, 0), rnd.uniform(-1, 1, 3) * [1, .2, 1], .036, 40 + k)
    b.bag('corps', bag, angle=45)
    bag = L.Kitbag()                                                                                # museau barbouillé, langue sortie
    for k, (x, y, q, ln, r) in enumerate(((.018, -.100, .288, .050, .0100), (-.006, -.102, .292, .030, .0080), (.042, -.108, .240, .036, .0095), (-.030, -.106, .266, .060, .0105), (-.052, -.112, .196, .030, .0090))):
        R.coulee(bag, 'lueur_miel', head, hd.at(x, y, q), ln, r, 60 + k, -.001, 1.12, 9)
    for k, (x, y, q) in enumerate(((.012, .012, .330), (-.135, .165, -.050), (.110, .030, .100))):
        s = head.settle(hd.at(x, y, q))[0]
        R.abeille(bag, s, head.normal(s, .01)[0], hd.way(.4, .3, -.5), .034, 80 + k)
    b.bag('tete', bag, angle=45)
    b.lamp('corps', base + w * .17 - v * .12, (1.0, .62, .20), 1.7, 1.7)


# --- 31.3 : l'ours des pierres levées -------------------------------------------------------------

ARDOISE = dict(flank=(54, 51, 46), saddle=(44, 43, 39), hump=(50, 49, 43), belly=(35, 32, 30), leg=(31, 29, 28), throat=(43, 39, 36), skull=(60, 56, 50), muzzle=(84, 77, 67),
               cheek=(66, 61, 54), brow=(44, 41, 38), ear=(36, 34, 32), silver=(116, 118, 104), tips=.35)
SLATES = At.Palette.of((27, 26, 25), (37, 35, 33), (47, 45, 41), (58, 55, 49), (72, 68, 60), (90, 86, 75), (108, 106, 92), root=.62)
GREENS = At.Palette.of((38, 48, 24), (50, 61, 30), (64, 75, 37), (82, 90, 48), (106, 106, 64), root=.50)


def robe_mousse(hd, C):
    base = robe(hd, C)

    def coat(q):
        c = base(q)
        n = L.fbm(q.P, 5, 3, 21)
        m = L.step(.25, .80, q.N[:, 1] + .55 * n) * L.step(.95, 1.15, q.P[:, 1]) * L.step(-.95, -.80, q.P[:, 2])
        tone = L.mix((36, 44, 24), (72, 80, 42), np.clip(.5 + .9 * L.fbm(q.P, 40, 2, 23) + .5 * (q.s2 - .5), 0, 1))
        return L.mix(c, tone, m * .88)
    return coat


STONES = [  # (x, z, hauteur, largeur, épaisseur, rune)
    (.235, -.46, .40, .150, .085, 0), (-.235, -.44, .46, .160, .090, 3), (.315, -.10, .30, .135, .080, 1), (-.315, -.06, .27, .125, .080, 5),
    (.265, .27, .33, .140, .080, 6), (-.265, .31, .24, .150, .085, 2), (0, .53, .29, .140, .085, 8), (0, -.62, .22, .130, .080, 9)]


def pierres(b, dressed, hd, low, p, cut):
    """Un cercle de pierres levées sur le dos, runes qui luisent, herbe, mousse et champignons."""
    trunk = dressed['corps'][0]
    f = vol((-.52, .52), (1.02, 1.98), (-.82, .74), .0078)
    marks = []
    for k, (x, z, high, wide, thick, g) in enumerate(STONES):
        q = trunk.top(x, z)
        out = L.unit([x, 0, z * .5]) if abs(x) > .01 else np.array([0, 0, 1.0 if z > 0 else -1.0])
        up = L.unit(np.array([0, 1, 0]) + out * .16)
        at = R.menhir(f, q, up, out, high, wide, thick, 50 + k)
        marks.append((at, out, up, high, wide, g))
    glow = L.Kitbag()
    b.swatches['lueur_rune'] = R.braise((14, 92, 78), (150, 246, 214))
    for at, out, up, high, wide, g in marks:
        size = min(high * .46, wide * 1.15)
        c = f.settle(at(0, high * .56))[0]
        n = L.unit(out - up * (out @ up))
        s = np.cross(up, n)
        strokes = R.GLYPHS[g % len(R.GLYPHS)]
        mid = .5 * (min(min(q[0], q[2]) for q in strokes) + max(max(q[0], q[2]) for q in strokes))
        for x0, y0, x1, y1 in strokes:
            line = [f.settle(c + (s * -(x - mid) + up * (y - .5)) * size)[0] for x, y in ((x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1))]
            f.stroke(line, .0125, .0095, .001, .1)
            d = L.unit(np.array(line[2]) - line[0])
            L.tube(glow, 'lueur_rune', [line[0] - n * .0055 - d * .002, line[1] - n * .0055, line[2] - n * .0055 + d * .002], [.0058] * 3, 5, unit=True)

    def paint(t):
        c, h = M.rock(t, (74, 76, 78), (124, 126, 124), 5, .5, cell=6.0, warm=(118, 106, 90))
        c, h = M.lichens(t, c, h, (150, 150, 122), .34, 16, 3, (158, 116, 44))
        foot = np.min([t.P[:, 1] - trunk.top(x, z)[1] for x, z, *_ in STONES], axis=0)
        low_ = np.clip(1 - (t.P[:, 1] - 1.30) / .30, 0, 1)
        return M.mossy(t, c, h, (64, 78, 34), .42 + .25 * float(np.mean(low_)), 4)
    b.put('corps', f.object('pierres', 'pierre_levee', 2600, keep_largest=False), paint, 1.1)
    b.bag('corps', glow, angle=60)
    b.swatches['herbe'] = At.Meches(GREENS, seed=9, strands=4)
    spots = np.array([trunk.top(x, z) for x, z, *_ in STONES])
    near_stone = lambda q: np.min(np.linalg.norm(q[:, None, [0, 2]] - spots[None][:, :, [0, 2]], axis=2), axis=1)
    cut('corps', .030, lambda q, n: L.step(.45, .80, n[:, 1]) * band(q[:, 2], -.66, .62, .05) * np.clip(.35 + 1.0 * L.step(.17, .09, near_stone(q)), 0, 1), long=1.15, wide=.10, lift=1.1, thick=.10, segs=3, way=(0, .8, .6), soft=.75,
        mat='herbe', palette=GREENS, coat=lambda q: L.mix((48, 58, 28), (104, 104, 62), q.r))
    bag = L.Kitbag()
    b.swatches['champignon'] = T.Swatch(M.cap_tile((116, 62, 30), (164, 112, 62), (206, 188, 150), (150, 128, 98), 3), .10, .10, 1.2, unit=True)
    b.swatches['pied'] = T.Swatch(M.flat_tile((132, 118, 96), (176, 164, 138), 2), .06, .04, 1.0, unit=True)
    rnd = np.random.default_rng(3)
    for k in range(11):
        i = k % len(STONES)
        x, z = STONES[i][0] * .72 + rnd.uniform(-.05, .05), STONES[i][1] + rnd.uniform(-.07, .07)
        q = trunk.top(x, z)
        K.cap(bag, 'champignon', 'pied', q - np.array([0, .015, 0]), L.unit([rnd.uniform(-.3, .3), 1, rnd.uniform(-.3, .3)]), rnd.uniform(.05, .085), rnd.uniform(.018, .034), k, 9, small=True)
    b.bag('corps', bag, angle=50)
    b.lamp('corps', trunk.top(0, -.10) + np.array([0, .34, 0]), (.36, 1.0, .82), 1.8, 1.9)


MODELS = {
    '31.1': dict(colors=BRUN, palette=BROWNS, torn=1, hump=1.1, jaw=.42, after=vieux, blind=At.iris((150, 154, 152), (112, 116, 116), pupil=(.30, .30), wide=1.05, white=(48, 38, 34), core=(120, 124, 124))),
    '31.2': dict(colors=BLOND, palette=BLONDS, after=pilleur, skin=barbouille, locks=.80, bulk=1.06, pitch=-.10),
    '31.3': dict(colors=ARDOISE, palette=SLATES, coat=robe_mousse, after=pierres, locks=.72, hump=.7, at=(0, 1.26, -1.06), eye=((120, 226, 196), (26, 104, 88)), eye_dim=.9),
}

if __name__ == '__main__':
    ours(sys.argv[2], MODELS[sys.argv[3]]).finish()
