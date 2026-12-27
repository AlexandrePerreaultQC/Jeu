"""PNJ 29, le sanglier : trois propositions d'Opus.
29.1 le vieux solitaire, 29.2 le sanglier aux soies d'or, 29.3 l'échappé des gobelins.

/tmp/bv/bin/python sanglier.py <copie du jeu> <dossier de sortie> 29.1 [brouillon]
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
import sabots
import tetes

EYE, EYE_R = (.0730, .0430, .1300), .0135


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    """Coin : tout le poids devant, garrot haut, arrière étroit."""
    f = vol((-.34, .34), (.18, 1.12), (-.68, .74), .0062)
    b = p.get('bulk', 1.0)
    zs = [(-.46, .640), (-.32, .645), (-.10, .630), (.12, .615), (.30, .610), (.46, .620)]
    f.loft([(0, y, z) for z, y in zs], np.array([.165, .205, .215, .200, .175, .115]) * b, [.23, .265, .245, .215, .190, .130], [.23, .275, .275, .240, .190, .130], .02, 40)
    f.ell((0, .845, -.30), (.070, .100, .200), .08)                                          # garrot
    f.ell((.140, .640, -.34), (.085, .200, .140), .06, (.12, 0, .10), both=True)             # épaule
    f.ell((.112, .570, .330), (.085, .175, .150), .06, (-.18, 0, .06), both=True)            # jambon
    f.ell((0, .50, -.42), (.135, .150, .110), .05)                                           # poitrail
    f.ell((0, .650, .44), (.125, .150, .110), .06)                                           # croupe
    f.stroke([(.17, .80, -.20), (.215, .62, -.17), (.19, .44, -.19)], .035, .009, 0, .7, 18, both=True)
    f.stroke([(.15, .70, .20), (.17, .56, .16), (.14, .43, .18)], .030, .008, 0, .6, 18, both=True)
    f.path([(0, .735, .54), (0, .70, .60), (0, .59, .632), (0, .49, .630)], [.020, .0135, .0095, .0085], .018)   # queue
    return f


def tete(p):
    s = p.get('head', 1.0)
    f = vol((-.25, .25), (.36, 1.12), (-1.16, -.30), .0048)
    hd = At.Tete(f, p.get('at', (0, .800, -.630)), p.get('pitch', -.30), s)
    a = hd.at(0, .000, -.020)
    c, d = np.array([0, .705, -.455]), np.array([0, .660, -.34])
    f.loft([a, (a + c) / 2, c, d], [.110, .150, .185, .17], [.120, .165, .205, .19], [.125, .175, .215, .19], .04, 30)
    hd.ell((0, .015, .005), (.103, .118, .120), .03)
    hd.ell((0, .065, .055), (.066, .046, .080), .04)                                        # front droit
    hd.ell((.066, -.050, .030), (.052, .088, .110), .035, both=True)                       # joues
    hd.loft([(0, .010, .070), (0, -.012, .160), (0, -.032, .250), (0, -.044, .320), (0, -.050, .385)], [.092, .076, .063, .056, .054], [.092, .072, .057, .049, .045], [.098, .078, .058, .046, .043], .02, 30)
    hd.path([(0, .066, .105), (0, .036, .195), (0, .004, .290), (0, -.010, .360)], [.027, .021, .019, .016], .02)
    hd.ell((.058, .062, .118), (.032, .015, .036), .022, (.18, .22, -.20), both=True)       # arcades
    hd.ell((.050, -.060, .275), (.020, .027, .046), .016, (0, .10, 0), both=True)          # lèvre soulevée par la défense
    hd.loft([(0, -.095, .060), (0, -.100, .150), (0, -.096, .240), (0, -.090, .310), (0, -.087, .345)], [.066, .052, .043, .034, .022], [.030, .026, .022, .018, .014], [.050, .038, .029, .022, .014], .012, 22)
    hd.loft([(0, -.072, .080), (0, -.078, .180), (0, -.078, .270), (0, -.076, .330)], [.066, .052, .042, .034], .030, .026, .012)   # bouche fermée
    hd.loft([(0, -.050, .372), (0, -.0505, .390), (0, -.051, .420)], [.054, .0620, .0600], [.044, .0520, .0500], [.044, .0510, .0480], .007, 10)   # boutoir
    n, o = hd.way(0, .06, 1), hd.at(0, -.0505, .404)
    lo, hi = hd.at(0, -.05, .43) - .14, hd.at(0, -.05, .43) + .14
    f.shape(lambda X, Y, Z: (X - o[0]) * n[0] + (Y - o[1]) * n[1] + (Z - o[2]) * n[2], lo, hi, .005, 'keep')   # coupé net
    hd.ell((0, -.0495, .4085), (.044, .036, .0075), .004, None, 'cut')
    hd.ell((.0215, -.0520, .4020), (.0110, .0150, .024), .003, (0, 0, .25), 'cut', both=True)
    for k in range(5):                                                                      # groin plissé
        q = .358 - .021 * k
        hd.stroke([(0, .004 + .005 * k, q), (.026, -.006 + .004 * k, q - .001), (.052 + .001 * k, -.040, q - .006)], .0065, .0034 - .0004 * k, 0, .4, 14, both=True)
    lips = []
    for k in (-1, 1):
        q = f.line(hd.pts([(k * x, y, q) for x, y, q in ((.012, -.082, .372), (.042, -.080, .345), (.055, -.084, .285), (.060, -.087, .225), (.068, -.088, .165), (.074, -.080, .125))]), 28)
        f.stroke(q, .0062, .0060, .0016, .5)
        lips.append(q)
    torn = p.get('torn', 0)
    for side in (1, -1):
        foot = np.array([.066 * side, .092, -.018])
        tip = np.array([.120 * side, .222, -.030])
        out = L.unit([.55 * side, -.05, 1.0])
        P = [foot, foot * .66 + tip * .34, foot * .32 + tip * .68, tip]
        hd.loft(P, [.032, .044, .033, .006], [.016, .013, .009, .004], [.018, .015, .010, .004], .016, 20, up=out)
        Q = [q + out * .012 for q in (foot * .86 + tip * .14, P[1], P[2], foot * .08 + tip * .92)]
        hd.loft(Q, [.019, .032, .022, .004], [.020, .016, .012, .005], [.009, .008, .005, .002], .003, 20, 'cut', up=out)
        if torn == side:
            hd.ell(foot * .30 + tip * .70 + np.array([.034 * side, 0, 0]), (.026, .014, .05), .003, (0, 0, .5 * side), 'cut')
            hd.ell(foot * .55 + tip * .45 + np.array([.044 * side, 0, 0]), (.016, .008, .05), .003, (0, 0, .2 * side), 'cut')
    A.eye_hole(hd, *EYE, EYE_R, 1.12, p.get('open', .64), p.get('slant', .30), .0055)
    return f, hd, lips


def patte(b, front, p):
    n = 'avant' if front else 'arriere'
    hip, sole = b.joint(n), b.joint(n + '_pied')
    x, z, fwd = hip[0], sole[2], (0, 0, -1)
    if front:
        up = vol((x - .11, x + .11), (.12, .62), (-.56, -.22), .0042)
        up.ell((x, .460, -.365), (.056, .125, .095), .03)
        up.loft([(x, .46, -.365), (x, .38, -.378), (x, .29, -.400), (x, .22, -.416), (x, .192, -.418), (x, .165, -.417)], [.054, .055, .042, .032, .033, .027], [.065, .066, .049, .036, .036, .029], [.075, .080, .056, .036, .034, .027], .02, 30, up=fwd)
        up.ell((x, .345, -.318), (.026, .042, .032), .03)
        low = vol((x - .08, x + .08), (-.01, .27), (-.51, -.31), .0036)
        low.loft([(x, .220, -.416), (x, .192, -.418), (x, .145, -.408), (x, .090, -.392), (x, .055, -.384), (x, .036, -.381)], [.029, .034, .027, .024, .0275, .025], [.030, .037, .029, .026, .0285, .026], [.029, .034, .030, .027, .0290, .026], .012, 28, up=fwd)
    else:
        up = vol((x - .12, x + .12), (.12, .66), (.16, .58), .0042)
        up.ell((x, .470, .365), (.060, .145, .125), .03, (-.18, 0, 0))
        up.loft([(x, .45, .36), (x, .36, .365), (x, .29, .405), (x, .23, .450), (x, .20, .465), (x, .175, .460)], [.056, .050, .038, .029, .029, .025], [.095, .076, .046, .032, .032, .026], [.095, .080, .052, .032, .031, .026], .02, 32, up=fwd)
        up.ell((x, .372, .288), (.036, .054, .034), .035)
        up.path([(x, .32, .455), (x, .26, .478), (x, .215, .490)], [.014, .011, .012], .014)
        low = vol((x - .08, x + .08), (-.01, .28), (.29, .57), .0036)
        low.loft([(x, .225, .468), (x, .20, .465), (x, .150, .442), (x, .095, .410), (x, .055, .391), (x, .036, .383)], [.026, .030, .025, .023, .0265, .024], [.027, .031, .027, .025, .0275, .025], [.027, .033, .029, .026, .0280, .025], .012, 28, up=fwd)
        low.ell((x, .212, .488), (.018, .024, .016), .014)
    lean = -.006 if front else .012
    foot = sabots.onglons(x, z, .031, .074, .044, .10, .0280, .046, .056, .0028, lean)
    return up, low, foot


# --- Soies ---------------------------------------------------------------------------------

def sens(b, hd, p):
    k, r = p.get('hair', 1.0), p.get('crest', 1.0)
    g, at, x = pelage.Reperes(), hd.pts, b.x
    g.ligne(at([(0, -.004, .375), (0, .014, .290), (0, .050, .190), (0, .105, .080), (0, .135, -.010)]), [.006, .010, .016, .030, .070 * r], .07)
    g.ligne(at([(.054, -.045, .360), (.066, -.045, .260), (.090, -.040, .150)]), [.006, .010, .020], .05)
    g.ligne(at([(.105, -.040, .110), (.125, -.090, .030), (.130, -.130, -.050)]), [.030, .055, .062], .06, lean=(.25, -.35, 0))
    g.ligne(at([(0, -.120, .330), (0, -.140, .200), (0, -.165, .080), (0, -.180, -.02)]), [.008, .020, .045, .060], .05)
    g.ligne(at([(.075, .110, -.018), (.120, .220, -.030)]), [.022, .024], .04)
    a = hd.at(0, .110, -.060)
    g.ligne([a, (0, .985, -.42), (0, .955, -.26), (0, .885, -.02), (0, .830, .20), (0, .790, .42), (0, .720, .55)], [.095 * r, .130 * r, .125 * r, .090 * r, .062 * k, .050 * k, .042 * k], .10)
    a = hd.at(.110, -.030, -.070)
    g.ligne([a, (.20, .72, -.40), (.225, .66, -.16), (.205, .63, .10), (.18, .62, .30), (.12, .64, .48)], [.056 * k, .056 * k, .050 * k, .046 * k, .042 * k, .042 * k], .11, lean=(0, -.30, 0))
    a = hd.at(0, -.170, -.070)
    g.ligne([a, (0, .52, -.55), (0, .42, -.45), (0, .36, -.30)], [.060 * k, .062 * k, .056 * k, .055 * k], .09)
    g.ligne([(0, .355, -.25), (0, .36, 0), (0, .40, .22), (0, .44, .40)], [.055 * k, .058 * k, .050 * k, .036 * k], .10, lean=(0, -.30, 0))
    g.ligne([(.17, .44, -.28), (.17, .43, -.02), (.14, .46, .20)], [.050 * k, .055 * k, .048 * k], .09, lean=(0, -.45, 0))
    g.ligne([(0, .72, .57), (0, .60, .635), (0, .49, .632), (0, .40, .625)], [.030, .050, .085, .085], .05)
    g.ligne([(x, .56, -.355), (x, .40, -.375), (x, .28, -.40), (x, .20, -.418)], [.046 * k, .036 * k, .022, .015], .06, lean=(0, 0, .30))
    g.ligne([(x, .19, -.418), (x, .10, -.392), (x, .04, -.38)], [.015, .013, .012], .05)
    g.ligne([(x, .60, .34), (x, .42, .36), (x, .29, .41), (x, .21, .465)], [.046 * k, .038 * k, .024, .016], .07, lean=(0, 0, .30))
    g.ligne([(x, .20, .465), (x, .10, .412), (x, .04, .38)], [.015, .013, .012], .05)
    return g


# --- Peinture ------------------------------------------------------------------------------

SUIE = dict(flank=(60, 51, 43), saddle=(42, 36, 32), crest=(24, 21, 21), belly=(48, 40, 34), leg=(27, 23, 22), throat=(54, 46, 39), skull=(58, 50, 43), bridge=(44, 38, 34),
            cheek=(92, 80, 66), snout=(62, 52, 46), brow=(40, 34, 31), ear=(34, 29, 27), tip=(126, 110, 88), tips=.42, disc=(86, 64, 58))
SOOTS = At.Palette.of((20, 18, 19), (32, 27, 26), (46, 39, 34), (62, 53, 44), (82, 70, 57), (108, 94, 76), root=.62)


def robe(hd, C):
    def coat(q):
        P = wander(q.P, 11, .028, 3)
        H = hd.inv(P)
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        head = L.step(-.120, -.060, H[:, 2]) * L.step(-.30, -.20, H[:, 1])
        c = np.full((len(P), 3), C['flank'], F)
        c = L.mix(c, C['saddle'], L.step(.70, .86, y + .08 * L.fbm(P, 5, 2, 8)) * (1 - head))
        c = L.mix(c, C['crest'], L.step(.075, .030, x) * L.step(.76, .84, y) * L.step(.40, .10, z))
        c = L.mix(c, C['belly'], L.step(.52, .40, y) * (1 - head))
        c = L.mix(c, C['throat'], L.step(-.2, -.8, q.N[:, 1]) * L.step(-.40, -.50, z) * (1 - head))
        c = L.mix(c, C['leg'], L.step(.42, .27, y) * L.step(.06, .10, x))
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['crest'], L.step(.040, .015, np.abs(H[:, 0])) * L.step(.06, -.02, H[:, 2]) * L.step(.09, .12, H[:, 1]) * head)
        c = L.mix(c, C['bridge'], L.step(.050, .020, np.abs(H[:, 0])) * L.step(.10, .20, H[:, 2]) * L.step(-.03, .0, H[:, 1]) * head * .8)
        c = L.mix(c, C['cheek'], near(H, (.105, -.080, .040), (.055, .070, .100), .7, True) * .85)
        c = L.mix(c, C['cheek'], near(H, (.048, -.060, .260), (.030, .030, .080), .7, True) * .7)
        c = L.mix(c, C['snout'], L.step(.300, .355, H[:, 2]))
        c = L.mix(c, C['brow'], near(H, (.075, .060, .120), (.045, .030, .050), .6, True) * .8)
        c = L.mix(c, C['ear'], L.step(.105, .135, H[:, 1]) * L.step(.055, .075, np.abs(H[:, 0])))
        c = L.mix(c, C['crest'], L.step(.56, .48, y) * L.step(.56, .60, z))
        tips = L.step(.60, .95, q.s1) * L.step(.50, .68, q.r1) * (1 - head * .6) * L.step(.30, .50, y)          # soies fourchues, bout clair
        c = L.mix(c, C['tip'], tips * C.get('tips', .4))
        return c * (1 + .16 * (q.q - .5))[:, None]
    return coat


def boutoir(hd, C, extra=None):
    """Disque du groin : cuir humide, plis, petits poils."""
    def paint(t, c, h, H):
        m = L.step(.388, .396, H[:, 2]) * L.step(.0, .3, (t.N @ hd.R[:, 2].astype(F)) * -1 + .3)
        n = L.fbm(t.P, 90, 3, 3)
        e, e2, _ = L.cells(t.P, 330, 5)
        col = L.mix(np.array(C['disc'], F) * .62, np.array(C['disc'], F) * 1.22, np.clip(.5 + .7 * n + .3 * L.step(.05, .25, e2 - e), 0, 1))
        hole = near(H, (.0215, -.0520, .398), (.0135, .0175, .020), .5, True)
        col = L.mix(col, (20, 14, 14), hole)
        c = L.mix(c, col, m)
        h = h * (1 - m) + m * .0005 * (L.step(.05, .25, e2 - e) - .5)
        if extra is not None:
            c, h = extra(t, c, h, H)
        return c, h.astype(F)
    return paint


def boue(c, h, P, N, low, seed=7, color=((52, 42, 32), (88, 73, 55)), top=.52, amount=1.0):
    """Boue séchée : croûte craquelée en bas, éclaboussures plus haut."""
    n = L.fbm(P, 9, 4, seed)
    m = L.step(-.02, .10, n * .55 + (top - P[:, 1]) * 1.1) * amount
    spot = L.cells(P + .01 * n[:, None], 42, seed + 2)
    m = np.maximum(m, L.step(.24, .16, spot[0]) * L.step(.66, .80, spot[2]) * L.step(top + .34, top, P[:, 1]) * amount)
    e1, e2, k = L.cells(P + .012 * L.fbm(P, 34, 3, seed + 4)[:, None], 62, seed + 3)
    dry = L.step(-.05, .30, L.fbm(P, 13, 2, seed + 8))
    crack = L.step(.09, .02, e2 - e1) * dry
    lump = L.fbm(P, 60, 3, seed + 5)
    col = L.mix(*color, np.clip(.5 + .8 * lump + .22 * (k - .5) * dry, 0, 1)) * (1 - .34 * crack)[:, None]
    return L.mix(c, col, m * .90), (h * (1 - .7 * m) + .0016 * m + .0006 * m * lump - .0009 * m * crack).astype(F)


# --- Assemblage ----------------------------------------------------------------------------

TRIS = {'corps': 5600, 'tete': 6600, 'avant': 900, 'avant_bas': 440, 'avant_pied': 1100, 'arriere': 1000, 'arriere_bas': 440, 'arriere_pied': 1100}
TUSK = [(.044, -.088, .280), (.078, -.076, .294), (.100, -.038, .296), (.098, .008, .276)]              # défense du bas (droite)
GRIND = [(.050, -.072, .244), (.074, -.066, .252), (.088, -.044, .252), (.088, -.020, .244)]            # celle du haut


def defenses(b, hd, p, ring=None):
    """Quatre défenses courbes, usées ; ring(bag, k, ligne, rayons) : cerclage."""
    bag = L.Kitbag()
    for k in (1, -1):
        long = p.get('tusk', 1.0) * (p.get('chip', 1.0) if k < 0 else 1.0)
        for line, r in ((TUSK, .0125), (GRIND, .0100)):
            P = L.spline(np.array([[k * x, y, q] for x, y, q in line]), 22)
            P = P[0] + (P - P[0]) * p.get('tusk', 1.0)
            n = max(8, int(len(P) * (long / p.get('tusk', 1.0) if line is TUSK else 1.0)))
            Q = hd.pts(P[:n])
            t = np.linspace(0, 1, len(P))[:n]
            rad = r * hd.s * np.sqrt(np.clip(1 - t ** 2.2, .02, 1))
            if n < len(P):                                                                      # cassée : bout en biseau
                rad = rad * np.concatenate([np.ones(n - 3), [.92, .62, .22]])
            L.tube(bag, 'ivoire', Q, rad, 9, flat=.80, up=hd.way(0, .2, 1))
            if ring and line is TUSK:
                ring(bag, k, Q, rad)
    b.bag('tete', bag, {'ivoire': lambda t: M.ivory(t, (138, 116, 78), (206, 192, 162), 4)}, weight=1.6)


def sanglier(folder, p):
    b = At.Bete('boar', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips = tete(p)
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'] = patte(b, front, p)
    At.attacher(b, fields, .06, .09, (.005, .034), (.026, .070))
    if 'before' in p:
        p['before'](b, fields, hd, p)
    C = p['colors']
    guide, coat = sens(b, hd, p), p.get('coat', robe)(hd, C)
    b.swatches['poil'] = At.Meches(p['palette'], seed=5, strands=7)
    ears = []
    for k in (1, -1):
        ears.append(((.066 * k, .092, -.018), (.120 * k, .222, -.030), (.55 * k, -.05, 1.0), .036))
    head = tetes.peau(fields['tete'], hd, eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=ears, ear_in=p.get('ear_in', (66, 50, 45)), ear_hair=(104, 88, 70),
                      tears=[[(k * .064, .036, .146), (k * .056, .026, .166), (k * .052, .014, .186)] for k in (1, -1)], more=boutoir(hd, C, p.get('face')))
    horn = lambda n: sabots.corne_sabot(.047, slope=-.10 if n == 'avant' else -.14, z0=b.joint(n + '_pied')[2])
    mud = p.get('mud')
    skins = {'tete': head, 'avant_pied': horn('avant'), 'arriere_pied': horn('arriere')}
    if mud:
        for n in TRIS:
            old = skins.get(n)
            top = mud if n != 'tete' else mud - .02
            skins[n] = lambda t, c, h, old=old, top=top: (lambda r: boue(r[0], r[1], t.P, t.N, 0, top=top))(old(t, c, h) if old else (c, h))
    if 'paint' in p:
        for n, fn in p['paint'](b, hd).items():
            old = skins.get(n)
            skins[n] = lambda t, c, h, old=old, fn=fn: fn(t, *(old(t, c, h) if old else (c, h)))
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .10), skin=skins, strand=.0019, big=dict(wide=.20, messy=.24), small=dict(wide=.085, space=.10),
                          dense={'tete': lambda q: 1.15 + .85 * L.step(-.02, .06, hd.inv(q)[:, 2])},
                          thin={'tete': lambda q: 1 - .45 * L.step(.085, .11, hd.inv(q)[:, 1]) - .50 * L.step(.08, .14, hd.inv(q)[:, 2])})
    At.yeux(b, hd, EYE, EYE_R, (.72, .05, .68), p.get('iris') or At.iris(*p.get('eye', ((120, 62, 24), (54, 24, 12))), pupil=(.34, .30), wide=1.10, white=(46, 34, 30), dim=p.get('eye_dim', .85)))
    defenses(b, hd, p, p.get('ring'))
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, p)
    if 'after' in p:
        p['after'](b, dressed, hd, p, cut)
    return b


def meches(cut, hd, p):
    H = lambda q: hd.inv(q)
    r = p.get('stand', .55)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0], .03)
    crest = p.get('crest_mat', {})
    cut('tete', .0125, lambda q, n: L.step(.030, .012, np.abs(q[:, 0])) * L.step(.10, .04, H(q)[:, 2]) * L.step(.06, .10, H(q)[:, 1]), long=1.05, wide=.11, lift=r, thick=.34, segs=3, jitter=.22, **crest)
    cut('corps', .0130, lambda q, n: L.step(.034, .016, np.abs(q[:, 0])) * band(q[:, 2], -.50, .22, .04) * L.step(.3, .6, n[:, 1]), long=1.05, wide=.10, lift=r, thick=.34, segs=3, jitter=.24, **crest)
    cut('tete', .019, lambda q, n: near(H(q), (.120, -.110, .000), (.055, .080, .110), .5, True), long=1.05, wide=.17, lift=.20, segs=2)
    cut('tete', .019, At.couture(cut.dressed['corps'][1], -.010, .040), long=1.15, wide=.18, lift=.12, segs=2, field=both)
    cut('corps', .021, lambda q, n: L.step(.10, .30, n[:, 1]) * L.step(.030, .050, np.abs(q[:, 0])) * band(q[:, 2], -.50, .50, .04), long=1.1, wide=.16, lift=.14, segs=2)
    cut('corps', .024, lambda q, n: L.step(.4, .75, np.abs(n[:, 0])) * band(q[:, 1], .42, .78, .05) * band(q[:, 2], -.42, .44, .05), long=1.05, wide=.17, lift=.11, segs=2)
    cut('corps', .023, lambda q, n: L.step(-.45, -.80, n[:, 1]) * band(q[:, 2], -.40, .30, .05), long=1.05, wide=.18, lift=.12, segs=2, sag=.35)
    cut('corps', .008, lambda q, n: L.step(.56, .52, q[:, 1]) * L.step(.60, .615, q[:, 2]), long=1.1, wide=.10, lift=.18, segs=2, closed=True)
    cut('avant', .017, lambda q, n: L.step(.3, .7, n[:, 2]) * band(q[:, 1], .26, .50), long=1.2, wide=.20, lift=.10, segs=2)
    cut('arriere', .017, lambda q, n: L.step(.3, .7, n[:, 2]) * band(q[:, 1], .27, .54), long=1.2, wide=.20, lift=.10, segs=2)
    cut('tete', .010, lambda q, n: L.step(.10, .13, H(q)[:, 1]) * L.step(.06, .08, np.abs(H(q)[:, 0])) * L.step(.2, -.3, n[:, 2] * -1), long=1.1, wide=.20, lift=.30, segs=2, closed=True)   # oreilles velues


# --- 29.1 : le vieux solitaire ------------------------------------------------------------------

def solitaire(b, dressed, hd, p, cut):
    """Une flèche rompue, des feuilles mortes et des brindilles prises dans les soies."""
    R.trousse(b)
    trunk = dressed['corps'][0]
    bag = L.Kitbag()
    q = trunk.cast((.8, .74, -.12), (-1, 0, 0))
    R.fleche(bag, q, (.72, .62, .40), .34, .0062, False, seed=3)
    q = trunk.cast((-.8, .66, .10), (1, 0, 0))
    R.fleche(bag, q, (-.85, .45, .35), .11, .0062, True, seed=5)
    rnd = np.random.default_rng(4)
    b.swatches['feuille'] = T.Swatch(M.leaf_tile((88, 50, 22), (156, 96, 40), (70, 42, 22), 3), .06, .05, 1.2, unit=True)
    for k in range(22):
        z = rnd.uniform(-.46, .36)
        q = trunk.top(rnd.uniform(-.13, .13), z)
        n = trunk.normal(q, .02)[0]
        way = L.unit(rnd.uniform(-1, 1, 3) - n * .0)
        way = L.unit(way - n * (way @ n) + n * rnd.uniform(.05, .35))
        K.leaf(bag, 'feuille', q + n * rnd.uniform(.012, .030), way, L.unit(n - way * (n @ way)), rnd.uniform(.045, .070), rnd.uniform(.026, .038), rnd.uniform(.1, .5))
    b.bag('corps', bag, angle=35)


def vieilles_plaies(b, hd):
    lines = {}

    def body(t, c, h):
        if not lines:
            f = L.FIELDS['corps']
            for j, pts in enumerate(([(.6, .74, -.42), (.6, .66, -.33), (.6, .55, -.29)], [(.6, .70, -.45), (.6, .61, -.37), (.6, .50, -.34)], [(.6, .68, .22), (.6, .60, .30), (.6, .55, .36)])):
                lines[j] = L.spline(np.array([f.cast(q, (-1, 0, 0)) for q in pts]), 16)
        for line in lines.values():
            A.scar(t, c, h, line, .0085, (142, 108, 96))
        return c, h
    return {'corps': body}


# --- 29.2 : le sanglier aux soies d'or --------------------------------------------------------------

BRONZE = dict(flank=(62, 43, 28), saddle=(46, 32, 23), crest=(120, 78, 26), belly=(46, 33, 25), leg=(27, 21, 19), throat=(66, 47, 31), skull=(62, 44, 30), bridge=(44, 32, 25),
              cheek=(130, 92, 42), snout=(50, 38, 32), brow=(40, 29, 23), ear=(38, 28, 23), tip=(176, 126, 52), tips=.62, disc=(70, 50, 46))
BRONZES = At.Palette.of((28, 21, 18), (44, 31, 23), (62, 44, 29), (86, 60, 34), (118, 82, 40), (156, 112, 54), (186, 140, 72), root=.62)
GOLDS = At.Palette.of((70, 36, 5), (98, 56, 8), (126, 78, 16), (156, 108, 36), root=.36)


def cercle_or(bag, k, Q, rad):
    """Trois anneaux d'or sur chaque grande défense."""
    n = len(Q)
    for a, w, thick in ((.16, .016, 1.24), (.42, .010, 1.22), (.62, .008, 1.22)):
        i = int(a * n)
        d = L.unit(Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)])
        L.tube(bag, 'metal_or', [Q[i] - d * w * .5, Q[i] - d * w * .35, Q[i] + d * w * .35, Q[i] + d * w * .5], np.array([1.02, thick, thick, 1.02]) * rad[i], 10, flat=.84, up=np.array([0, .2, -1]))


def soies_or(b, dressed, hd, p, cut):
    """Torque d'or torsadé au cou, runes au front, soies qui luisent."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    b.swatches['metal_or'] = T.Swatch(lambda t: M.iron(t, (112, 82, 30), (196, 158, 84), (74, 48, 20), .30, 5, .5), .20, .05, 1.2, wrap=True, lie='across')
    b.swatches['lueur_rune'] = R.braise((150, 74, 8), (255, 214, 120))
    bag = L.Kitbag()
    axis = L.unit([0, .30, -.95])
    P, out = R.tour([trunk, head], (0, .70, -.50), axis, (0, -1, 0), 72, .004, smooth=14)
    turns = 26
    for j in range(2):                                                                           # deux brins torsadés, ouverts sous la gorge
        i = np.linspace(4, 68, 170)
        c = np.stack([np.interp(i, np.arange(72), P[:, q]) for q in range(3)], 1)
        o = np.stack([np.interp(i, np.arange(72), out[:, q]) for q in range(3)], 1)
        a = i / 72 * math.tau * turns / 2 + j * math.pi
        L.tube(bag, 'metal_or', c + (o * np.cos(a)[:, None] + axis * np.sin(a)[:, None]) * .0100 + o * .010, np.full(len(i), .0098), 6)
    for i, s in ((4, -1), (68, 1)):                                                              # têtes du torque
        q = P[i] + out[i] * .012
        t = L.unit(P[i] - P[i + (1 if i < 30 else -1)])
        L.tube(bag, 'metal_or', [q - t * .012, q, q + t * .022, q + t * .040, q + t * .050], [.014, .021, .024, .014, .004], 10)
    b.bag('corps', bag, angle=40)
    bag = L.Kitbag()
    for k, (y, q, g, size) in enumerate(((.098, .070, 0, .040), (.074, .120, 6, .036), (.050, .168, 9, .032))):   # runes au front
        s = head.settle(hd.at(0, y + .03, q))[0]
        R.rune(bag, 'lueur_rune', s, head.normal(s, .01)[0], hd.way(0, .3, -1), size, g, .0024, lift=.0025)
    b.bag('tete', bag, angle=60)
    b.lamp('corps', (0, 1.10, -.26), (1.0, .72, .28), 1.5, 1.7)
    b.lamp('tete', hd.at(0, .24, .06), (1.0, .72, .28), .5, 1.0)


# --- 29.3 : l'échappé des gobelins ---------------------------------------------------------------

GRISON = dict(flank=(70, 66, 60), saddle=(52, 49, 46), crest=(28, 27, 28), belly=(56, 52, 47), leg=(31, 29, 29), throat=(64, 60, 54), skull=(68, 63, 57), bridge=(52, 48, 45),
              cheek=(104, 98, 86), snout=(70, 62, 57), brow=(46, 43, 40), ear=(40, 37, 36), tip=(140, 132, 116), tips=.45, disc=(92, 72, 66))
GRISONS = At.Palette.of((24, 24, 25), (38, 36, 35), (54, 51, 47), (72, 68, 62), (94, 88, 79), (122, 115, 102), root=.62)


def peinture_guerre(b, hd):
    """Craie et ocre à la main : bandes sur le flanc, mains, masque sur le groin."""
    red, chalk = np.array((124, 34, 22), F), np.array((164, 156, 138), F)

    def smear(t, c, m, color):
        worn = L.step(-.35, .25, L.fbm(t.P, 34, 3, 12) + .25)
        return L.mix(c, color, np.clip(m, 0, 1) * worn * .86)

    def body(t, c, h):
        y, z = t.P[:, 1], t.P[:, 2]
        side = L.step(.35, .7, np.abs(t.N[:, 0]))
        w = .012 * L.fbm(t.P, 12, 2, 9)
        for k in range(3):                                                                       # trois traits de doigts
            c = smear(t, c, L.step(.016, .010, np.abs(z - .02 - .050 * k + .30 * (y - .62) + w)) * band(y, .50 - .02 * k, .76, .02) * side, red)
        for sx, sy, sz in ((1, .66, .24), (-1, .64, .20)):                                        # main de craie
            u, v = (z - sz), (y - sy)
            on = (np.sign(t.P[:, 0]) == sx) * side
            m = L.step(.034, .028, np.hypot(u * 1.05, v))
            for f in range(4):
                a = -.55 + .33 * f
                q = u * math.sin(a) + v * math.cos(a)
                p_ = u * math.cos(a) - v * math.sin(a)
                m = np.maximum(m, L.step(.0095, .0065, np.abs(p_ - .0)) * band(q, .02, .082 - .006 * abs(f - 1.4), .004))
            q, p_ = u * math.sin(1.35) + v * math.cos(1.35), u * math.cos(1.35) - v * math.sin(1.35)
            m = np.maximum(m, L.step(.0100, .0070, np.abs(p_)) * band(q, .02, .062, .004))
            c = smear(t, c, m * on, chalk)
        return c, h

    def face(t, c, h):
        H = hd.inv(t.P)
        w = .010 * L.fbm(t.P, 20, 2, 5)
        c = smear(t, c, band(H[:, 2] + w, .235, .285, .006) * L.step(-.075, -.055, H[:, 1]), chalk)
        c = smear(t, c, band(H[:, 2] + w, .180, .205, .005) * L.step(-.060, -.040, H[:, 1]), red)
        c = smear(t, c, L.step(.036, .026, np.linalg.norm(H * [1, 1, 1] - np.stack([np.sign(H[:, 0]) * EYE[0], np.full(len(H), EYE[1]), np.full(len(H), EYE[2])], 1), axis=1)) * 1.0, red)
        return c, h

    def shank(t, c, h):
        w = .008 * L.fbm(t.P, 20, 2, 5)
        return smear(t, c, band(t.P[:, 1] + w, .105, .130, .004), chalk), h
    return {'corps': body, 'tete': face, 'avant_bas': shank}


def capuchon_fer(bag, k, Q, rad):
    """Bout de fer forgé sur la défense."""
    n = len(Q)
    i = np.arange(int(n * .50), n)
    d = L.unit(Q[-1] - Q[-3])
    P = np.vstack([Q[i[0]], Q[i], Q[-1] + d * .030])
    r = np.concatenate([[rad[i[0]] * 1.45], np.maximum(rad[i] * 1.32, .0052), [.0008]])
    L.tube(bag, 'metal_fer', P, r, 8, flat=.86, up=np.array([0, .2, -1]))


def gobelin(b, dressed, hd, p, cut):
    """Frontal et épaulières de tôle rouillée, selle crevée, perche à fanion et lanterne verte,
    corde rompue : le cavalier est resté en route."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    both = [trunk]
    b.swatches['metal_fer'] = R.fer((44, 40, 38), (98, 90, 82), (96, 52, 30), .62, 6, .40, .30)
    b.swatches['metal_clou'] = R.fer((60, 56, 52), (128, 118, 106), (96, 52, 30), .4, 9, .06, .04)
    b.swatches['cuir'] = T.Swatch(lambda t: M.leather(t, (46, 30, 22), (98, 66, 42), width=.060, seed=7), .60, .10, 1.1, wrap=True, lie='across', v0=-.004)
    b.swatches['cuir_selle'] = T.Swatch(lambda t: M.leather(t, (40, 26, 20), (88, 58, 38), seed=4), .50, .90, .8, wrap=True, lie='across')
    b.swatches['corde'] = R.corde()
    bag = L.Kitbag()
    # frontal
    P, N = R.tendre([head], hd.at(0, .115, .120), hd.way(0, .82, .57), hd.way(0, .57, -.82), lambda t: .098 + .050 * t - .03 * (t - .5) ** 2, .200, 6, 7, .004, 5, .4)
    out = R.coque(bag, 'metal_fer', P, N, .0055, .004, .003, 2)
    R.rivets(bag, 'metal_clou', out, N, .0058, 2)
    K.spike(bag, 'metal_clou', out[3, 3], N[3, 3], .0150, .105, 7)
    b.bag('tete', bag, angle=35)
    # épaulières : trois tôles qui se recouvrent
    for k in (1, -1):
        for j in range(3):
            c = np.array([k * .24, .800 - .092 * j, -.350 + .010 * j])
            P, N = R.tendre(both, c, (k, .30 - .16 * j, -.10), (0, 1, 0), lambda t, j=j: .250 - .030 * j - .020 * t, .120, 5, 8, .018 + .007 * (2 - j), 5, .5)
            out = R.coque(bag, 'metal_fer', P, N, .0055, .003, .004, 10 + j + (5 if k < 0 else 0))
            for i in (0, 2, 5, 7):
                K.dome(bag, 'metal_clou', out[3, i], N[3, i], .0068, .6, 7)
            if j < 2:
                for i in (2, 5):
                    K.spike(bag, 'metal_clou', out[2, i], N[2, i], .0125, .060 - .012 * j, 6)
    # sangles
    for z, dz in ((-.115, .0), (.105, .0)):
        P, o = R.tour([trunk], (0, .640, z), (0, 0, 1), (0, 1, 0), 40, 0, .6, 8)
        info = K.strap(bag, 'cuir', trunk, P, .040, .007, .013, 44, True, 4)
        for q, n, t_, w in K.along(info, .055):
            K.dome(bag, 'metal_clou', q, n, .0048, .55, 6)
    # selle : cuir tendu sur le dos, dosseret de bois, bourrelet
    P, N = R.tendre([trunk], (0, .90, .000), (0, 1, 0), (0, 0, -1), lambda t: .330 - .06 * abs(t - .5), .270, 8, 11, .016, 5, .8)
    R.coque(bag, 'cuir_selle', P, N, .012, .010, .006, 5)
    top = trunk.top(0, .10)
    b.swatches['bois_selle'] = T.Swatch(lambda t: M.timber(t, (58, 42, 28), (112, 84, 56), 6, axis=0), .40, .20, 1.1, wrap=True, lie='across')
    arc = [top + np.array([x, .030 + .125 * math.sqrt(max(1 - (x / .150) ** 2, 0)) - .10 * (abs(x) / .150) ** 3, .020 + .02 * abs(x)]) for x in np.linspace(-.150, .150, 11)]
    L.tube(bag, 'bois_selle', arc, [.016] * 11, 7)
    for x in (-.075, 0, .075):
        q = top + np.array([x, .030 + .125 * math.sqrt(1 - (x / .150) ** 2), .020])
        L.tube(bag, 'bois_selle', [top + np.array([x, .004, .012]), q], [.012, .011], 6)
        K.rope(bag, 'corde', [q + np.array([-.016, -.012, -.004]), q + np.array([0, .004, -.018]), q + np.array([.016, .012, 0]), q + np.array([0, .004, .018]), q + np.array([-.016, -.012, 0])], .0048, 12, 5)
    # perche, fanion déchiré, lanterne
    foot = top + np.array([.105, -.03, .035])
    tip = foot + np.array([.066, .520, .120])
    L.tube(bag, 'bois_selle', L.spline([foot, foot * .5 + tip * .5 + np.array([.012, 0, -.01]), tip], 9), np.linspace(.0145, .0095, 9), 7)
    arm = [foot * .30 + tip * .70, foot * .26 + tip * .74 + np.array([.02, .030, .07]), foot * .24 + tip * .76 + np.array([.03, .036, .150])]
    L.tube(bag, 'bois_selle', L.spline(arm, 7), np.linspace(.0085, .0065, 7), 6)
    K.rope(bag, 'corde', [arm[2] + np.array([0, .008, -.006]), arm[2] + np.array([0, -.026, 0])], .0036, 4, 5)
    b.swatches['lueur_lanterne'] = T.Swatch(M.lamp_tile((14, 34, 8), (54, 96, 20), (150, 190, 78)), .104, .336, 1.4, unit=True, shade=1.0)
    fire = K.lantern(bag, 'metal_fer', 'lueur_lanterne', arm[2] + np.array([0, -.024, 0]), .046, .105)
    b.swatches['toile'] = T.Swatch(lambda t: M.sail(t, (110, 34, 24), (128, 104, 72), .055, 4, .4), .34, .24, 1.1, wrap=False, lie='across')
    n, m = 8, 5
    hang = tip - np.array([0, .012, 0])
    grid = np.zeros((n, m, 3))
    for i in range(n):
        for j in range(m):
            u, v = i / (n - 1), j / (m - 1)
            grid[i, j] = hang + np.array([.012 + .030 * math.sin(u * 5 + v), -v * .165 * (1 - .22 * u) - .035 * u * u - (.03 if i == n - 1 and j % 2 else 0), .012 + u * .235 + .010 * math.sin(v * 4)])
    nor = L.unit(np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1)))
    R.coque(bag, 'toile', grid, nor, .0022, 0, .010, 9)
    K.rope(bag, 'corde', L.spline([tip + np.array([.010, -.012, 0]), tip + np.array([0, -.020, -.011]), tip + np.array([-.011, -.026, 0]), tip + np.array([0, -.032, .011])], 9), .0034, 0, 5)
    # corde rompue au cou
    P, o = R.tour([trunk, head], (0, .70, -.49), L.unit([0, .25, -.97]), (0, -1, 0), 48, .014, .6, 10)
    K.closed_tube(bag, 'corde', L.spline(P[::3], 60), .0125, 7, ref=K.CORD)
    q = P[2] + o[2] * .012
    end = [q, q + np.array([.03, -.055, -.03]), q + np.array([.035, -.150, -.025]), q + np.array([.02, -.235, -.005])]
    L.tube(bag, 'corde', L.spline(end, 16), [.0115] * 14 + [.013, .012], 7, ref=K.CORD)
    for a in range(5):
        w = np.array([math.cos(a * 1.3) * .5, -1, math.sin(a * 1.3) * .5])
        L.tube(bag, 'corde', [end[-1] + np.array([0, .01, 0]), end[-1] + L.unit(w) * .035, end[-1] + L.unit(w * [1.5, 1, 1.5]) * .060], [.0050, .0040, .0010], 4, ref=K.CORD)
    b.bag('corps', bag, angle=35)
    b.lamp('corps', fire, (.62, 1.0, .30), 1.5, 1.9)


MODELS = {
    '29.3': dict(colors=GRISON, palette=GRISONS, torn=-1, stand=.45, tusk=1.15, locks=.72, mud=.24, paint=peinture_guerre, ring=capuchon_fer, after=gobelin, slant=.42, open=.56,
                 eye=((190, 110, 26), (96, 34, 12))),
    '29.1': dict(colors=SUIE, palette=SOOTS, torn=1, mud=.40, chip=.62, tusk=1.12, after=solitaire, paint=vieilles_plaies),
    '29.2': dict(colors=BRONZE, palette=BRONZES, crest=1.18, stand=.75, ring=cercle_or, tusk=1.25, after=soies_or, crest_mat=dict(mat='lueur_soie', palette=GOLDS, coat=lambda q: L.mix((70, 36, 5), (156, 108, 36), q.r)),
                 before=lambda b, f, hd, p: b.swatches.update(lueur_soie=At.Meches(GOLDS, seed=8, strands=4, shade=1.0)), eye=((255, 190, 80), (176, 88, 14)), eye_dim=.9),
}

if __name__ == '__main__':
    sanglier(sys.argv[2], MODELS[sys.argv[3]]).finish()
