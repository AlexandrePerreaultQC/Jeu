"""PNJ 28, le cerf : trois propositions d'Opus.
28.1 le roi des hautes futaies, 28.2 le renne de la harde blanche, 28.3 le porteur de lucioles.

/tmp/bv/bin/python cerf.py <copie du jeu> <dossier de sortie> 28.1 [brouillon]
"""
import math
import random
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

EYE, EYE_R, GAZE = (.0510, .0120, .0500), .0165, (.88, .08, .46)


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    f = vol((-.30, .30), (.56, 1.40), (-.72, .74), .0056)
    b, c = p.get('bulk', 1.0), p.get('chest', 1.0)
    zs = [(-.53, .985), (-.43, .985), (-.25, .985), (0, 1.000), (.25, 1.010), (.42, 1.000), (.54, .990)]
    f.loft([(0, y, z) for z, y in zs], np.array([.080, .130, .148, .158, .145, .130, .070]) * b, [.110, .180, .195, .190, .195, .185, .105], np.array([.150, .235, .250, .225, .185, .165, .100]) * c, .02, 42)
    f.ell((0, 1.130, -.370), (.058, .085, .150), .05)                                        # garrot
    f.ell((.092, .985, -.405), (.055, .165, .110), .05, (.18, 0, .08), both=True)            # épaules
    f.ell((.084, .985, .405), (.070, .165, .150), .05, (-.18, 0, .05), both=True)            # croupe et cuisses
    f.ell((0, .905, -.510), (.082, .140, .085), .04)                                         # poitrail
    f.stroke([(.150, 1.08, -.27), (.165, .96, -.24), (.140, .82, -.26)], .030, .007, 0, .7, 16, both=True)
    f.stroke([(.130, 1.05, .22), (.140, .94, .19), (.110, .84, .22)], .028, .007, 0, .6, 16, both=True)
    f.path([(0, 1.125, .525), (0, 1.090, .590), (0, 1.010, .618)], [.036, .038, .014], .02)  # queue courte
    return f


def oreille(side, p):
    foot = np.array([.047 * side, .044, -.032])
    droop = p.get('droop', 0.0)
    tip = np.array([(.160 + .01 * droop) * side, .120 - .10 * droop, -.075])
    P = [foot, foot * .64 + tip * .36 + [.004 * side, .012, .006], foot * .30 + tip * .70 + [0, .010, .004], tip]
    # pied, pavillon, bout
    return foot, P, L.unit([.42 * side, -.10, 1.0])


def tete(p):
    s = p.get('head', 1.0)
    f = vol((-.24, .24), (.94, 1.78), (-1.08, -.32), .0044)
    hd = At.Tete(f, p.get('at', (0, 1.565, -.735)), p.get('pitch', -.24), s)
    n = p.get('neck', 1.0)
    a = hd.at(0, -.012, -.040)
    m, c, d = np.array([0, 1.375, -.640]), np.array([0, 1.165, -.525]), np.array([0, 1.070, -.420])
    f.loft([a, m, c, d], np.array([.050, .064, .092, .096]) * n, np.array([.056, .070, .095, .095]) * n, np.array([.070, .098, .140, .130]) * n, .03, 34, up=(0, .55, .85))
    hd.ell((0, .010, -.008), (.0560, .0560, .076), .02)
    hd.ell((0, .028, .042), (.0440, .0300, .060), .02)
    hd.ell((.0360, -.0280, .018), (.0260, .0440, .058), .02, both=True)                      # joues
    w = p.get('snout', 1.0)
    hd.loft([(0, -.004, .058), (0, -.016, .120), (0, -.026, .180), (0, -.0300, .224)], np.array([.0450, .0355, .0300 * w, .0285 * w]), np.array([.0400, .0315, .0272 * w, .0250 * w]), np.array([.0440, .0350, .0295 * w, .0250 * w]), .016, 30)
    hd.path([(0, .032, .070), (0, .013, .125), (0, -.004, .190)], [.0140, .0115, .0100], .012)
    hd.ell((.0420, .0310, .0500), (.0180, .0100, .0260), .012, (.10, .20, -.20), both=True)
    hd.loft([(0, -.0560, .040), (0, -.0560, .110), (0, -.0540, .175), (0, -.0520, .208)], [.0330, .0250, .0200, .0150], [.018, .015, .012, .009], [.026, .020, .015, .011], .010, 20)
    hd.ell((0, -.0200, .2385), (.0280 * w, .0225 * w, .0160), .008)                          # mufle
    hd.ell((.0170, -.0170, .2515), (.0062, .0085, .0110), .002, (0, -.55, .25), 'cut', both=True)
    hd.stroke([(0, -.0230, .2600), (0, -.0400, .2520)], .0024, .0026, 0, .2, 8)
    lips = [f.line(hd.pts([(k * x, y, q) for x, y, q in ((0, -.0420, .2500), (.0150, -.0435, .2380), (.0245, -.0455, .2000), (.0290, -.0465, .1550), (.0330, -.0440, .1150))]), 24) for k in (-1, 1)]
    for q in lips:
        f.stroke(q, .0042, .0036, .0012, .6)
    hd.stroke([(.0470, .0020, .0780), (.0395, -.0060, .1000), (.0340, -.0120, .1180)], .0050, .0034, .0010, .7, 12, both=True)   # larmier
    for side in (1, -1):
        foot, P, out = oreille(side, p)
        hd.loft(P, [.0190, .0400, .0310, .0070], [.0110, .0105, .0090, .0045], [.0130, .0110, .0090, .0045], .010, 22, up=out)
        hd.loft([foot * .90 + P[3] * .10 + out * .0125, P[1] + out * .0125, P[2] + out * .0100, foot * .08 + P[3] * .92 + out * .004], [.0100, .0305, .0230, .0040], [.018, .015, .012, .004], [.0080, .0085, .0065, .002], .003, 22, 'cut', up=out)
        if p.get('notch', 0) == side:
            hd.ell(foot * .52 + P[3] * .48 + np.array([-.012 * side, .038, .004]), (.010, .013, .05), .002, (0, 0, .5 * side), 'cut')
    hd.path([(.0270, .0480, -.0150), (.0340, .0760, -.0260)], [.0200, .0175], .012, both=True)                                      # pivots des bois
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.12, p.get('open', .74), p.get('slant', .12), .0050, .012, brow=1.0)
    return f, hd, lips


def patte(b, front, p):
    """Longues pattes sèches : muscles en haut, tendons derrière, boulet, sabot fendu."""
    n = 'avant' if front else 'arriere'
    hip, knee, sole = (b.joint(n + q) for q in ('', '_bas', '_pied'))
    x, z, fwd, w = hip[0], sole[2], (0, 0, -1), p.get('leg', 1.0)
    if front:
        up = vol((x - .12, x + .12), (.33, 1.12), (-.62, -.26), .0044)
        up.ell((x, .905, -.405), (.050, .150, .092), .03)
        up.loft([(x, .90, -.405), (x, .76, -.425), (x, .62, -.455), (x, .48, -.485), (x, .403, -.498), (x, .365, -.497)], [.050, .046, .033, .0250, .0290, .0230], [.064, .058, .040, .0275, .0300, .0240], [.078, .070, .044, .0270, .0270, .0230], .02, 34, up=fwd)
        up.ell((x, .700, -.372), (.022, .046, .030), .03)
        for sx in (1, -1):
            up.stroke([(x + sx * .040, .78, -.42), (x + sx * .032, .64, -.45), (x + sx * .024, .50, -.48)], .014, .005, 0, .6, 16)
        low = vol((x - .07, x + .07), (-.01, .50), (-.59, -.36), .0034)
        low.loft([(x, .440, -.498), (x, .403, -.498), (x, .350, -.488), (x, .22, -.461), (x, .125, -.440), (x, .080, -.430), (x, .045, -.424)], np.array([.0250, .0295, .0215, .0185, .0215, .0230, .0205]) * w, np.array([.0260, .0320, .0225, .0190, .0215, .0225, .0205]) * w, np.array([.0250, .0290, .0230, .0205, .0265, .0250, .0210]) * w, .012, 40, up=fwd)
        low.path([(x, .375, -.468), (x, .24, -.441), (x, .130, -.418)], np.array([.0110, .0095, .0125]) * w, .010)       # tendon
    else:
        up = vol((x - .13, x + .13), (.34, 1.16), (.20, .70), .0046)
        up.ell((x, .905, .400), (.056, .165, .135), .03, (-.18, 0, 0))
        up.loft([(x, .90, .39), (x, .76, .400), (x, .64, .455), (x, .52, .540), (x, .44, .588), (x, .395, .592)], [.052, .048, .034, .0250, .0270, .0225], [.100, .080, .048, .0290, .0270, .0230], [.108, .088, .056, .0320, .0300, .0240], .02, 34, up=fwd)
        up.ell((x, .800, .300), (.034, .070, .040), .04)
        up.path([(x, .66, .525), (x, .55, .590), (x, .452, .632)], np.array([.0180, .0130, .0150]) * w, .022)           # corde du jarret
        up.path([(x, .64, .500), (x, .55, .566), (x, .47, .606)], np.array([.0200, .0175, .0180]) * w, .014)
        for sx in (1, -1):
            up.stroke([(x + sx * .044, .74, .43), (x + sx * .032, .64, .49), (x + sx * .026, .55, .550)], .014, .005, 0, .5, 16)
        low = vol((x - .07, x + .07), (-.01, .54), (.34, .70), .0036)
        low.loft([(x, .470, .600), (x, .420, .596), (x, .350, .566), (x, .22, .508), (x, .125, .464), (x, .080, .440), (x, .045, .425)], np.array([.0245, .0290, .0220, .0190, .0215, .0230, .0205]) * w, np.array([.0250, .0300, .0230, .0195, .0215, .0225, .0205]) * w, np.array([.0280, .0360, .0265, .0215, .0265, .0250, .0210]) * w, .012, 40, up=fwd)
        low.ell((x, .455, .630), (.0165 * w, .028, .0165 * w), .014)
        low.path([(x, .395, .612), (x, .24, .538), (x, .130, .486)], np.array([.0120, .0100, .0130]) * w, .010)
    lean = -.012 if front else .014
    h = p.get('hoof', 1.0)
    foot = sabots.onglons(x, z, .0265 * h, .078 * h, .046, .10 * p.get('splay', 1.0), .0225 * w, .052, .064, .0030, lean)
    return up, low, foot


# --- Pelage ---------------------------------------------------------------------------------

def sens(b, hd, p):
    k, r = p.get('hair', 1.0), p.get('mane', 1.0)
    g, at, x = pelage.Reperes(), hd.pts, b.x
    g.ligne(at([(0, -.010, .235), (0, .006, .160), (0, .042, .080), (0, .066, .000), (0, .050, -.070)]), [.006, .008, .013, .022, .040 * r], .05)
    g.ligne(at([(.026, -.036, .235), (.036, -.034, .150), (.058, -.026, .060)]), [.006, .009, .015], .04)
    g.ligne(at([(.058, -.040, .030), (.060, -.065, -.030), (.058, -.095, -.080)]), [.018, .030 * r, .045 * r], .05, lean=(.2, -.2, 0))
    g.ligne(at([(0, -.066, .210), (0, -.078, .120), (0, -.090, .030)]), [.007, .012, .030 * r], .04)
    foot, P, _ = oreille(1, p)
    g.ligne(at([foot, P[1], P[2], P[3]]), [.014, .015, .014, .016], .035)
    a = hd.at(0, .030, -.085)
    g.ligne([a, (0, 1.450, -.605), (0, 1.300, -.505), (0, 1.225, -.400)], [.045 * r, .065 * r, .070 * r, .060 * r], .08)
    a = hd.at(.050, -.030, -.070)
    g.ligne([a, (.075, 1.380, -.655), (.100, 1.190, -.560), (.130, 1.060, -.450)], [.045 * r, .070 * r, .080 * r, .060 * r], .09, lean=(0, -.25, 0))
    a = hd.at(0, -.085, -.030)
    g.ligne([a, (0, 1.330, -.745), (0, 1.130, -.660), (0, .930, -.590), (0, .800, -.510)], [.055 * r, .090 * r, .110 * r, .085 * r, .060 * k], .09)
    g.ligne([(0, 1.225, -.400), (0, 1.200, -.15), (0, 1.195, .15), (0, 1.195, .40), (0, 1.110, .54)], [.055 * k, .040 * k, .038 * k, .038 * k, .034 * k], .11)
    g.ligne([(.140, 1.060, -.450), (.165, 1.02, -.20), (.165, 1.02, .10), (.150, 1.02, .35), (.090, 1.01, .52)], [.046 * k, .040 * k, .038 * k, .036 * k, .034 * k], .12, lean=(0, -.30, 0))
    g.ligne([(.120, .82, -.36), (.130, .80, -.05), (.105, .85, .20)], [.042 * k, .046 * k, .038 * k], .10, lean=(0, -.45, 0))
    g.ligne([(0, .745, -.38), (0, .765, 0), (0, .83, .28)], [.050 * k, .050 * k, .034 * k], .10, lean=(0, -.30, 0))
    g.ligne([(0, 1.13, .540), (0, 1.10, .625), (0, 1.00, .635)], [.034, .052, .055], .05)
    g.ligne([(x, 1.00, -.400), (x, .82, -.415), (x, .66, -.450), (x, .52, -.480), (x, .41, -.500)], [.036 * k, .030 * k, .020, .012, .010], .08, lean=(0, 0, .25))
    g.ligne([(x, .40, -.500), (x, .22, -.462), (x, .09, -.432), (x, .03, -.420)], [.010, .009, .011, .010], .06)
    g.ligne([(x, 1.02, .38), (x, .82, .385), (x, .66, .450), (x, .54, .530), (x, .44, .590)], [.036 * k, .031 * k, .022, .013, .011], .09, lean=(0, 0, .25))
    g.ligne([(x, .43, .600), (x, .22, .510), (x, .09, .445), (x, .03, .420)], [.011, .009, .011, .010], .06)
    return g


ROUX = dict(flank=(96, 62, 40), saddle=(78, 50, 34), spine=(48, 34, 26), belly=(58, 46, 37), neck=(62, 45, 34), mane=(46, 35, 29), throat=(54, 41, 33), haunch=(94, 64, 44), rump=(146, 122, 90),
            leg=(74, 55, 41), foot=(62, 48, 38), skull=(80, 56, 40), bridge=(56, 40, 31), cheek=(104, 80, 58), muzzle=(44, 35, 31), chin=(140, 128, 110), ring=(128, 106, 80), ear=(74, 54, 41), tail=(90, 64, 44), tips=.30)
ROUXES = At.Palette.of((28, 22, 20), (44, 33, 27), (60, 44, 34), (80, 54, 38), (100, 68, 45), (126, 98, 70), (148, 132, 108), root=.62)


def robe(hd, C):
    def coat(q):
        P = wander(q.P, 9, .030, 3)
        H = hd.inv(wander(q.P, 30, .008, 5))
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        ax = np.abs(H[:, 0])
        head = L.step(-.085, -.050, H[:, 2]) * L.step(-.120, -.085, H[:, 1])
        c = np.full((len(P), 3), C['flank'], F)
        c = L.mix(c, C['saddle'], L.step(1.04, 1.16, y + .05 * L.fbm(P, 6, 2, 8)))
        c = L.mix(c, C['spine'], L.step(.045, .015, x) * L.step(1.14, 1.18, y) * L.step(-.45, -.30, z) * .85)
        c = L.mix(c, C['haunch'], near(P, (.13, 1.00, .40), (.09, .22, .18), .6, True) * .7)
        c = L.mix(c, C['belly'], L.step(.840, .780, y) * L.step(-.45, -.36, z) * L.step(.42, .30, z) * L.step(.68, .74, y))
        neck = L.step(-.40, -.52, z + .35 * np.minimum(y - 1.05, 0)) * L.step(.76, .84, y) * np.maximum(L.step(.17, .13, x) * L.step(1.0, 1.10, y), L.step(.118, .090, x))
        c = L.mix(c, C['neck'], neck)
        c = L.mix(c, C['mane'], neck * L.step(-.52, -.62, z - .45 * (y - 1.10)) * .9)
        c = L.mix(c, C['throat'], L.step(-.2, -.8, q.N[:, 1]) * neck)
        c = L.mix(c, C['rump'], L.step(.455, .505, z) * L.step(.88, .96, y) * L.step(.120, .080, x))
        leg = L.step(.62, .48, y)
        c = L.mix(c, C['leg'], leg)
        c = L.mix(c, C['foot'], L.step(.16, .08, y))
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['bridge'], near(H, (0, .012, .130), (.028, .032, .110), .6) * .85)
        c = L.mix(c, C['cheek'], L.step(-.004, -.034, H[:, 1]) * head * L.step(.20, .16, H[:, 2]))
        d = np.linalg.norm((np.stack([ax, H[:, 1], H[:, 2]], 1) - np.array(EYE, F)) / np.array([.040, .029, .037], F), axis=1)
        c = L.mix(c, C['ring'], L.step(1.0, .70, d) * head * .75)
        c = L.mix(c, C['muzzle'], L.step(.186, .214, H[:, 2]) * L.step(-.060, -.042, H[:, 1]))
        c = L.mix(c, C['chin'], L.step(-.044, -.054, H[:, 1]) * L.step(.10, .15, H[:, 2]))
        c = L.mix(c, C['chin'], near(H, (.020, -.030, .216), (.018, .013, .016), .9, True) * .45)
        c = L.mix(c, C['ear'], L.step(.056, .072, ax) * L.step(.030, .050, H[:, 1]) * L.step(.01, -.01, H[:, 2]))
        c = L.mix(c, C['tail'], L.step(.545, .575, z) * L.step(.86, .94, y))
        tips = L.step(.62, .95, q.s1) * L.step(.50, .68, q.r1) * (1 - head) * (1 - leg)
        c = c * (1 + C.get('tips', .3) * (tips - .4 * L.step(.5, .2, q.s1)))[:, None]
        return c * (1 + .15 * (q.q - .5))[:, None]
    return coat


# --- Bois --------------------------------------------------------------------------------------

def bois(f, hd, beam, radii, tines, k=.010):
    """Une paire de bois : merrain et andouillers (repère de la tête, côté droit), le pied perlé."""
    s = hd.s
    f.path(hd.pts(beam), np.asarray(radii) * s, k, 60, both=True)
    for line, r in tines:
        P = hd.pts(line)
        f.path(P, np.linspace(r, r * .22, len(P)) * s, k, 24, both=True)
    c = hd.at(*beam[0])
    for j in range(11):                                                                          # la meule
        a = j / 11 * math.tau
        q = hd.at(beam[0][0] + math.cos(a) * radii[0] * 1.15, beam[0][1] + .004, beam[0][2] + math.sin(a) * radii[0] * 1.15)
        f.ell(q, (.0085 * s,) * 3, .006, both=True)


def peint_bois(line, dark, mid, tip, moss=None):
    """Bois : brun et perlé au pied, sillons en long, pointes polies. line : merrain (monde)."""
    dark, mid, tip = (np.asarray(k, F) for k in (dark, mid, tip))

    def paint(t):
        P = t.P * np.array([1, 1, 1], F)
        Q = np.abs(P * np.array([1, 0, 0], F)) + P * np.array([0, 1, 1], F)
        d, s = L.seg_dist(Q, line)
        up = s / float(L.arc_length(line)[-1])
        far = np.clip(d / .20, 0, 1)
        g = L.fbm(Q * np.array([150, 22, 150], F), 1.0, 3, 3)
        n = L.fbm(Q, 14, 3, 5)
        e, _, kk = L.cells(Q, 130, 6)
        pearl = L.step(.42, .20, e) * L.step(.62, .20, up + .5 * far)
        k = np.clip(.10 + .55 * up + .75 * far + .25 * n, 0, 1)
        c = L.mix(dark, mid, L.step(0, .55, k))
        c = L.mix(c, tip, L.step(.52, .95, k + .10 * g))
        c = c * (1 + .24 * np.minimum(g, .3) + .18 * pearl)[:, None]
        c = L.mix(c, dark * .55, L.step(-10, -120, t.C1) * .5)
        h = .0012 * pearl + .0008 * g * L.step(1.0, .6, k)
        if moss is not None:
            c, h = M.lichens(t, c, h, moss[0], .34, 34, 9, second=moss[1])
        return c, h.astype(F)
    return paint


ROI = [(.0340, .0800, -.0270), (.0600, .1500, -.0560), (.1200, .2600, -.1080), (.1900, .3700, -.1350), (.2320, .4850, -.1180), (.2360, .5900, -.0700), (.2160, .6750, -.0200)]
ROI_R = [.0215, .0190, .0180, .0170, .0165, .0120, .0040]
ROI_T = [([(.044, .100, -.034), (.060, .118, .030), (.068, .158, .092), (.066, .214, .128)], .0135),          # andouiller d'œil
         ([(.058, .142, -.052), (.090, .160, .010), (.108, .204, .060)], .0110),
         ([(.142, .296, -.118), (.182, .318, -.060), (.196, .372, -.008), (.188, .432, .018)], .0120),
         ([(.216, .440, -.130), (.262, .508, -.168), (.282, .590, -.172)], .0115),
         ([(.232, .520, -.106), (.282, .598, -.098), (.300, .682, -.070)], .0110),
         ([(.236, .575, -.078), (.200, .650, -.110), (.176, .722, -.108)], .0100)]


# --- Assemblage ----------------------------------------------------------------------------------

TRIS = {'corps': 5200, 'tete': 6400, 'avant': 820, 'avant_bas': 620, 'avant_pied': 900, 'arriere': 960, 'arriere_bas': 640, 'arriere_pied': 900}


def cerf(folder, p):
    b = At.Bete('deer', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips = tete(p)
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'] = patte(b, front, p)
    At.attacher(b, fields, .055, .075, (.004, .030), (.022, .060))
    C = p['colors']
    guide, coat = sens(b, hd, p), p.get('coat', robe)(hd, C)
    b.swatches['poil'] = At.Meches(p['palette'], seed=5, strands=8)
    ears = []
    for k in (1, -1):
        foot, P, out = oreille(k, p)
        ears.append((foot, P[3], out, .034))
    skin = tetes.peau(fields['tete'], hd, nose=((0, -.0205, .2470), (.0270, .0185, .0170)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=ears, grain=420, lid=1.30,
                      tears=[[(k * .0470, .0010, .0790), (k * .0395, -.0070, .1010), (k * .0345, -.0125, .1170)] for k in (1, -1)],
                      rim=p.get('rim', (24, 19, 18)), bare=p.get('nose', (36, 32, 33)), ear_in=p.get('ear_in', (112, 90, 78)), ear_hair=p.get('ear_hair', (162, 148, 126)), more=p.get('skin'))
    horn = lambda n: sabots.corne_sabot(.049, slope=-.08 if n == 'avant' else -.10, z0=b.joint(n + '_pied')[2], dark=(24, 21, 21), light=(62, 54, 48))
    if 'before' in p:
        p['before'](b, fields, hd, p)
    skins = {'tete': skin, 'avant_pied': horn('avant'), 'arriere_pied': horn('arriere')}
    if 'paint' in p:
        for n, fn in p['paint'](b, hd).items():
            old = skins.get(n)
            skins[n] = lambda t, c, h, old=old, fn=fn: fn(t, *(old(t, c, h) if old else (c, h)))
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .10), skin=skins, strand=.0017, big=dict(wide=.24), small=dict(wide=.100, space=.11),
                          dense={'tete': lambda q: 1.00 + 1.00 * L.step(-.06, .02, hd.inv(q)[:, 2])},
                          thin={'tete': lambda q: 1 - .50 * L.step(.055, .075, np.abs(hd.inv(q)[:, 0])) * L.step(.02, .04, hd.inv(q)[:, 1]) - .45 * L.step(.04, .12, hd.inv(q)[:, 2])})
    At.yeux(b, hd, EYE, EYE_R, GAZE, At.iris(*p.get('eye', ((72, 42, 22), (34, 20, 13))), pupil=(.62, .34), wide=1.25, white=(28, 21, 19), spark=(.55, .22, .16), dim=p.get('eye_dim', .85)), mat=p.get('eye_mat', 'oeil'))
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, p)
    p['after'](b, dressed, hd, p, cut)
    return b


def meches(cut, hd, p):
    H = lambda q: hd.inv(q)
    r = p.get('mane', 1.0)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0], .030)
    cut('tete', .0200, At.couture(cut.dressed['corps'][1], -.012, .050), long=1.15, wide=.24, lift=.14, segs=2, field=both)
    cut('tete', .0215, lambda q, n: L.step(-.050, -.085, H(q)[:, 2]) * L.step(1.12, 1.18, q[:, 1]) * L.step(.5, .1, n[:, 2]), long=1.15, wide=.21, lift=.17, segs=3 if r > 1 else 2)
    cut('tete', .0220, lambda q, n: L.step(-.060, -.090, H(q)[:, 2]) * L.step(1.12, 1.18, q[:, 1]) * L.step(.1, .5, n[:, 2]), long=1.05, wide=.21, lift=.14, segs=2)
    cut('corps', .0260, lambda q, n: L.step(-.2, -.6, n[:, 2]) * band(q[:, 1], .78, 1.16, .04) * L.step(-.40, -.50, q[:, 2]), long=1.15, wide=.21, lift=.15, segs=3 if r > 1 else 2)
    cut('corps', .0280, lambda q, n: L.step(.35, .75, n[:, 1]) * L.step(.09, .05, np.abs(q[:, 0])) * band(q[:, 2], -.46, .50, .04), long=1.05, wide=.21, lift=.12, segs=2)
    cut('corps', .0330, lambda q, n: L.step(.4, .75, np.abs(n[:, 0])) * band(q[:, 1], .84, 1.14, .05) * band(q[:, 2], -.42, .46, .05), long=1.05, wide=.23, lift=.07, segs=2)
    cut('corps', .0290, lambda q, n: L.step(-.5, -.8, n[:, 1]) * band(q[:, 2], -.40, .30, .05), long=1.0, wide=.23, lift=.11, segs=2, sag=.35)
    cut('corps', .0125, lambda q, n: L.step(.545, .570, q[:, 2]), long=1.0, wide=.22, lift=.22, segs=2, closed=True)
    cut('avant', .0230, lambda q, n: L.step(.2, .6, np.maximum(np.abs(n[:, 0]), n[:, 2])) * band(q[:, 1], .66, .96, .04), long=1.0, wide=.24, lift=.07, segs=2)
    cut('arriere', .0240, lambda q, n: L.step(.2, .6, np.maximum(np.abs(n[:, 0]), n[:, 2])) * band(q[:, 1], .66, 1.00, .04), long=1.0, wide=.24, lift=.07, segs=2)


def porter(b, hd, beam, radii, tines, paint, tris=3400, box=((-.42, .42), (1.55, 2.42), (-.95, -.38)), pas=.0044, weight=1.0, more=None, k=.010):
    """Sculpte et pose les bois. more(volume) : ajouts."""
    f = vol(*box, pas)
    bois(f, hd, beam, radii, tines, k)
    if more:
        more(f)
    ob = f.object('bois', 'bois_cerf', tris, keep_largest=False)
    b.put('tete', ob, paint, weight)
    return f


# --- 28.1 : le roi des hautes futaies ---------------------------------------------------------------

def roi(b, dressed, hd, p, cut):
    """Quatorze cors, crinière noire, barbes de lichen pendues aux bois, fougères arrachées au passage."""
    line = L.spline(hd.pts(ROI), 40).astype(F)
    f = porter(b, hd, ROI, ROI_R, ROI_T, peint_bois(line, (46, 33, 24), (104, 80, 54), (176, 158, 126), ((112, 124, 92), (140, 116, 52))))
    b.swatches['usnee'] = At.Meches(At.Palette.of((92, 104, 78), (120, 130, 100), root=.7), seed=9, strands=5)
    b.swatches['fougere'] = T.Swatch(M.leaf_tile((52, 36, 18), (100, 68, 32), (122, 90, 50), 4), .05, .03, 1.0, unit=True)
    b.swatches['tige'] = T.Swatch(M.flat_tile((62, 42, 22), (104, 76, 40), 5), .10, .02, 1.0, unit=True)
    rnd = np.random.default_rng(6)
    bag = L.Kitbag()
    for k, (i, n) in ((1, (12, 7)), (1, (24, 6)), (-1, (16, 8)), (-1, (29, 5))):                       # barbes d'usnée
        for j in range(n):
            c = line[min(i + j // 2, 39)] * np.array([k, 1, 1]) + rnd.uniform(-.006, .006, 3)
            ln = rnd.uniform(.060, .135)
            L.tube(bag, 'usnee_brin', L.spline([c, c + np.array([rnd.uniform(-.012, .012), -ln * .5, rnd.uniform(-.012, .012)]), c + np.array([rnd.uniform(-.02, .02), -ln, rnd.uniform(-.02, .02)])], 5), [.0042, .0060, .0052, .0034, .0006], 4, flat=.45, unit=True)
    b.swatches['usnee_brin'] = T.Swatch(M.flat_tile((84, 96, 70), (138, 146, 112), 7, 0), .12, .02, 1.0, unit=True)
    for tine, i, way, out, ln, sd in ((2, 5, (-.30, -.70, .45), -1, .150, 1), (0, 8, (-.05, -.60, .85), -1, .115, 2), (2, 4, (.35, -.75, .20), 1, .135, 4), (1, 7, (.45, -.55, .45), 1, .110, 5)):
        q = L.spline(hd.pts(ROI_T[tine][0]), 10)[i] * np.array([-1 if out < 0 else 1, 1, 1])        # fougères rousses arrachées au passage
        K.fern(bag, 'fougere', 'tige', q, L.unit(np.array(way)), ln, .048, 9, .30, sd, up=(out, .25, .30))
    b.bag('tete', bag, angle=50)


def cicatrices(b, hd):
    lines = []

    def body(t, c, h):
        if not lines:
            f = L.FIELDS['corps']
            for pts in ([(-.5, 1.10, -.24), (-.5, 1.03, -.17), (-.5, .95, -.13)], [(-.5, 1.08, -.19), (-.5, 1.01, -.12), (-.5, .94, -.08)], [(.5, 1.06, .16), (.5, .98, .24), (.5, .93, .27)]):
                lines.append(L.spline(np.array([f.cast(q, (1 if q[0] < 0 else -1, 0, 0)) for q in pts]), 16))
        for line in lines:
            A.scar(t, c, h, line, .0085, (130, 100, 86))
        return c, h
    return {'corps': body}


# --- 28.2 : le renne aux bois de glace -----------------------------------------------------------------

RENNE = dict(flank=(82, 71, 62), saddle=(62, 54, 49), spine=(48, 42, 39), belly=(112, 110, 106), neck=(118, 119, 119), mane=(128, 131, 134), throat=(112, 113, 114), haunch=(76, 66, 59), rump=(130, 131, 131),
             leg=(60, 52, 47), foot=(112, 111, 108), skull=(70, 60, 54), bridge=(52, 45, 42), cheek=(94, 86, 79), muzzle=(108, 104, 99), chin=(120, 119, 116), ring=(100, 93, 86), ear=(72, 63, 57), tail=(124, 125, 126), tips=.34)
RENNES = At.Palette.of((36, 32, 31), (54, 47, 44), (74, 65, 59), (94, 86, 80), (112, 110, 107), (126, 128, 130), root=.68)

RAMURE = [(.0320, .0780, -.0280), (.0640, .1450, -.0900), (.1250, .2450, -.1620), (.1950, .3500, -.1980), (.2500, .4500, -.1750), (.2700, .5350, -.1050), (.2550, .5950, -.0200), (.2150, .6250, .0650)]
RAMURE_R = [.0200, .0180, .0165, .0155, .0145, .0125, .0110, .0060]
POINTES = [([(.2600, .4850, -.1550), (.2960, .5600, -.2250), (.3150, .6350, -.2550)], .0105), ([(.2690, .5350, -.1000), (.3020, .6300, -.1400), (.3150, .7250, -.1450)], .0105),
           ([(.2580, .5780, -.0400), (.2830, .6800, -.0520), (.2880, .7750, -.0380)], .0102), ([(.2360, .6100, .0250), (.2480, .7000, .0420), (.2400, .7800, .0720)], .0098),
           ([(.2130, .6250, .0680), (.1950, .6800, .1280), (.1650, .7150, .1850)], .0092)]
SECONDE = [([(.0640, .1480, -.0880), (.1020, .1850, -.0250), (.1320, .2150, .0300)], .0125), ([(.1360, .2200, .0350), (.1780, .2350, .0850), (.2020, .2650, .1250)], .0082), ([(.1330, .2180, .0400), (.1480, .2450, .1000), (.1500, .2900, .1450)], .0082),
           ([(.1260, .2100, .0350), (.1150, .2150, .1000), (.1000, .2400, .1550)], .0082)]
ERGOT = [([(.1700, .3150, -.1920), (.1950, .3400, -.2550), (.2050, .3750, -.2950)], .0098)]


def renne(b, dressed, hd, p, cut):
    """Ramure en éventail, pelle au-dessus du nez ; la glace a pris entre les pointes, comme un vitrail."""
    line = L.spline(hd.pts(RAMURE), 40).astype(F)

    def palmes(f):
        for k in (1, -1):
            m = np.array([k, 1, 1])
            f.loft(hd.pts(np.array([(.2350, .4150, -.1900), (.2640, .5000, -.1450), (.2680, .5650, -.0650), (.2450, .6050, .0100), (.2200, .6220, .0600)]) * m), [.0120, .0090, .0085, .0080, .0060], [.0150, .0400, .0470, .0360, .0130], [.0150, .0250, .0280, .0240, .0110], .010, 28, up=hd.way(0, .6, -.8))
            f.loft(hd.pts(np.array([(.0820, .1660, -.0580), (.1100, .1930, -.0080), (.1340, .2180, .0380), (.1450, .2320, .0700)]) * m), [.0100, .0075, .0070, .0050], [.0140, .0230, .0400, .0240], [.0140, .0230, .0400, .0240], .010, 24, up=hd.way(1, 0, -.6 * k))
        f.loft(hd.pts([(-.0300, .0880, -.0120), (-.0240, .0980, .0450), (-.0150, .1020, .0950), (-.0100, .1000, .1300)]), [.0120, .0075, .0070, .0050], [.0150, .0220, .0480, .0300], [.0150, .0180, .0300, .0200], .008, 28, up=(0, 1, 0))   # la pelle, d'un seul côté
        for a, m_, c in (((-.013, .135, .085), (-.012, .165, .105), (-.008, .192, .135)), ((-.011, .125, .115), (-.008, .145, .150), (-.004, .158, .190)), ((-.010, .105, .125), (-.006, .112, .170), (-.001, .114, .215)), ((-.010, .085, .118), (-.006, .078, .160), (0, .066, .195))):
            f.path(hd.pts([a, m_, c]), [.0085, .0060, .0018], .008, 14)
        f.path(hd.pts([(.0300, .0920, -.0150), (.0330, .1050, .0400), (.0300, .1300, .0850)]), [.0110, .0085, .0025], .008, 16)      # l'autre côté : une simple pointe
    porter(b, hd, RAMURE, RAMURE_R, POINTES + SECONDE + ERGOT, peint_bois(line, (52, 42, 36), (94, 80, 66), (122, 117, 108)), tris=5200, box=((-.44, .44), (1.55, 2.56), (-1.10, -.34)), more=palmes)
    b.swatches['lueur_glace'] = R.glace((14, 30, 38), (36, 60, 72), (88, 112, 120))

    def vitrail(u, v):
        q = np.stack([u * 3.2, v * 4.5, u * 0], 1).astype(F)
        a = L.fbm(q, 1.6, 4, 3)
        crack = L.ridges(q + .3 * a[:, None], 1.4, 2, 6)
        c = L.mix((12, 34, 46), (36, 66, 80), np.clip(.35 + .6 * v + .5 * a, 0, 1))
        c = L.mix(c, (88, 112, 118), L.step(.80, .97, crack) * .8)
        return L.mix(c, (100, 122, 128), L.step(.88, 1.0, v) * .8)
    b.swatches['lueur_vitrail'] = T.Swatch(vitrail, .12, .10, 1.4, unit=True, shade=1.0)
    rnd = np.random.default_rng(12)
    bag, panes = L.Kitbag(), L.Kitbag()                                                              # vitres : deux faces, à ne pas réorienter
    for k in (1, -1):
        m = np.array([k, 1, 1])
        tines = [hd.pts(np.array(t[0]) * m) for t in POINTES][::k]
        K.fin(panes, 'lueur_vitrail', 'lueur_glace', [t[0] for t in tines], [t[0] * .10 + t[2] * .90 for t in tines], hd.way(k, .15, 0), scallop=.36, thick=.0060, spike=.02, r=.0030, rows=6, seed=3 + k)
        tines = [hd.pts(np.array(t[0]) * m) for t in (SECONDE[3], SECONDE[2], SECONDE[1])][::k]
        K.fin(panes, 'lueur_vitrail', 'lueur_glace', [t[0] for t in tines], [t[0] * .15 + t[2] * .85 for t in tines], hd.way(0, 1, -.5), scallop=.40, thick=.0050, spike=.02, r=.0026, rows=5, seed=7 + k)
        for i in range(3, 27, 2):                                                                  # stalactites sous le merrain
            c = line[i] * m + np.array([0, -.010, 0])
            R.cristal(bag, 'lueur_glace', c, (rnd.uniform(-.08, .08), -1, rnd.uniform(-.08, .08)), .0050, rnd.uniform(.025, .075), 30 + i, 5, .8, .35)
    b.bag('tete', bag, angle=40)
    b.bag('tete', panes, angle=40, fix=False)
    r = lambda q: hd.inv(q)
    cut('tete', .0240, lambda q, n: L.step(-.1, -.5, n[:, 2]) * L.step(-.045, -.075, r(q)[:, 1]) * L.step(1.14, 1.20, q[:, 1]) * L.step(.10, .05, np.abs(q[:, 0])), long=1.9, wide=.17, lift=.20, segs=4, sag=.75)     # la barbe
    b.lamp('tete', hd.at(0, .56, -.02), (.50, .80, 1.0), .75, 2.4)


# --- 28.3 : le porte-lanternes -----------------------------------------------------------------------------

DAIM = dict(ROUX, flank=(92, 56, 35), saddle=(74, 45, 30), spine=(34, 25, 21), belly=(112, 92, 70), neck=(72, 48, 34), mane=(60, 41, 30), throat=(100, 80, 60), haunch=(90, 56, 37), rump=(148, 132, 108), leg=(78, 54, 39),
            foot=(58, 43, 34), skull=(74, 49, 35), bridge=(50, 35, 28), cheek=(100, 74, 53), ring=(138, 118, 92), tail=(40, 30, 26), tips=.24)

RAMEAU = [(.0340, .0800, -.0270), (.0680, .1550, -.0480), (.1020, .2450, -.1050), (.1720, .3300, -.1180), (.2000, .4350, -.1600), (.2560, .5200, -.1220), (.2700, .6150, -.0850), (.2500, .6900, -.0550)]
RAMEAU_R = [.0225, .0195, .0180, .0155, .0135, .0110, .0080, .0030]
RAMILLES = [([(.0480, .1080, -.0360), (.0600, .1220, .0300), (.0860, .1700, .0700), (.0760, .2150, .1250)], .0120), ([(.0820, .1500, .0560), (.1180, .1620, .0900), (.1350, .1950, .1050)], .0062),
            ([(.0880, .2100, -.0800), (.1450, .2250, -.0350), (.1650, .2800, .0150), (.2050, .3050, .0350)], .0100), ([(.1580, .2600, .0000), (.1480, .3150, .0350), (.1600, .3650, .0500)], .0060),
            ([(.1650, .3220, -.1180), (.2250, .3300, -.1650), (.2700, .3750, -.1850)], .0092), ([(.1900, .3950, -.1450), (.1650, .4650, -.1000), (.1800, .5350, -.0550)], .0090),
            ([(.2250, .4750, -.1420), (.2150, .5500, -.1950), (.2300, .6250, -.2100)], .0080), ([(.2580, .5350, -.1150), (.3100, .5800, -.0900), (.3250, .6400, -.0550)], .0072),
            ([(.2700, .6100, -.0870), (.2300, .6600, -.1100), (.2150, .7250, -.1250)], .0060)]


def tachete(hd, C):
    """Robe de daim : taches claires en rangs, raie noire sur le dos."""
    plain = robe(hd, C)

    def coat(q):
        c = plain(q)
        P = q.P
        d, _, k = L.cells(P * np.array([1, 1.0, .85], F), 16.5, 4)
        size = .20 + .12 * (k % 1)
        where = L.step(.86, .94, P[:, 1]) * L.step(-.40, -.30, P[:, 2]) * L.step(.53, .46, P[:, 2])
        back = L.step(.034, .016, np.abs(P[:, 0])) * L.step(1.10, 1.14, P[:, 1])
        c = L.mix(c, (150, 130, 102), L.step(size + .05, size - .03, d) * where * (1 - back) * .92)
        return L.mix(c, C['spine'], back * .85)
    return coat


def ecorce(seed=3):
    """Écorce de bouleau et de pommier : fentes en long, plaques claires, mousse dessus."""
    def paint(t):
        Q = t.P
        w = L.fbm(Q, 22, 2, seed)
        r = L.ridges(Q * np.array([120, 26, 120], F) + 1.2 * w[:, None], 1.0, 2, seed + 1)
        a = L.fbm(Q, 16, 3, seed + 2)
        crack = L.step(.55, .88, r)
        c = L.mix((58, 45, 35), (112, 94, 74), L.step(-.4, .5, a - .4 * crack))
        c = L.mix(c, (26, 20, 16), crack * .85)
        h = (-.0016 * crack).astype(F)
        c, h = M.lichens(t, c, h, (120, 130, 104), .36, 40, seed + 5)
        c, h = M.mossy(t, c, h, (62, 82, 32), .62, seed + 7, (122, 140, 58), .35, .0024)
        return c, h
    return paint


def physalis(bag, at, size, seed=1, lean=(0, 0, 0)):
    """Lanterne de physalis : cinq côtes, pointe en bas ; la luciole luit dedans. Rend la pointe."""
    rnd = random.Random(seed)
    d = L.unit(np.array([rnd.uniform(-.16, .16), -1, rnd.uniform(-.16, .16)]) + np.asarray(lean, float))
    u = L.unit(np.cross(d, [.31, .2, .93]))
    w = np.cross(d, u)
    a = rnd.uniform(0, 6) + np.arange(10) / 10 * math.tau
    ribs = np.where(np.arange(10) % 2 == 0, 1.0, .80)
    ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
    at = np.asarray(at, float)
    G = [at + d * size * h + ring * (size * r * (ribs * k + 1 - k))[:, None] for h, r, k in ((0, .08, 0), (.10, .30, .6), (.36, .47, 1), (.66, .41, 1), (.92, .20, 1), (1.16, .012, 0))]
    bag.grid('lueur_physalis', np.array(G), np.array([0, .10, .34, .62, .84, 1.0]), np.linspace(0, 1, 11), closed=True)
    return at + d * size * 1.16


def lanternes(b, dressed, hd, p, cut):
    """Bois devenus branches de pommier, où pendent des physalis allumées ; lierre jusqu'à l'épaule."""
    porter(b, hd, RAMEAU, RAMEAU_R, RAMILLES, ecorce(), tris=4400, box=((-.42, .42), (1.55, 2.42), (-1.02, -.38)), pas=.0042, k=.008)

    def paper(u, v):
        """u : le tour, v : du pied à la pointe."""
        rib = np.abs((u * 5 + .0) % 1 - .5) * 2
        q = np.stack([u * 14, v * 6, u * 0], 1).astype(F)
        net_ = L.ridges(q, 1.0, 2, 4)
        heart = np.exp(-((v - .52) / .26) ** 2)
        c = L.mix((96, 22, 6), (190, 78, 16), np.clip(.25 + .9 * heart, 0, 1))
        c = L.mix(c, (236, 158, 62), L.step(.45, 1.0, heart) * L.step(.95, .35, rib) * .75)
        c = L.mix(c, (84, 16, 6), np.maximum(L.step(.80, .98, rib) * .75, L.step(.72, .95, net_) * .40))
        return L.mix(c, (52, 58, 20), L.step(.10, .02, v) * .8)
    b.swatches['lueur_physalis'] = T.Swatch(paper, .06, .08, 1.5, unit=True, shade=1.0)
    b.swatches['feuille'] = T.Swatch(M.leaf_tile((38, 54, 20), (92, 112, 40), (126, 138, 70), 4), .05, .03, 1.0, unit=True)
    b.swatches['feuille_or'] = T.Swatch(M.leaf_tile((104, 62, 16), (164, 112, 32), (180, 140, 64), 5), .05, .03, 1.0, unit=True)
    b.swatches['tige'] = T.Swatch(M.flat_tile((52, 60, 26), (88, 92, 42), 5), .10, .02, 1.0, unit=True)
    b.swatches['lueur_luciole'] = T.Swatch(M.flat_tile((150, 170, 50), (190, 200, 90), 5), .02, .02, 1.0, unit=True, shade=1.0)
    rnd = np.random.default_rng(8)
    rr = random.Random(4)
    bag = L.Kitbag()

    def bouquet(q, way, n, size):
        for j in range(n):
            d = L.unit(np.asarray(way, float) + rnd.normal(0, .75, 3))
            K.leaf(bag, 'feuille_or' if rnd.uniform() < .28 else 'feuille', q, d, L.unit(np.array([0, 1, 0]) + rnd.normal(0, .5, 3)), size * rnd.uniform(.75, 1.25), size * .62, .22, rr, .22)
    n = 0
    for k in (1, -1):
        m = np.array([k, 1, 1])
        for j, (pts, r) in enumerate(RAMILLES + [(RAMEAU[4:], .01)]):
            P = L.spline(hd.pts(np.array(pts) * m), 12)
            bouquet(P[-1], P[-1] - P[-3], 5, .050)
            bouquet(P[7], np.cross(P[8] - P[7], [0, 1, 0]) * (1 if j % 2 else -1), 3, .042)
            if j in (0, 2, 3, 4, 5, 7) and not (k > 0 and j == 3):                                      # les lanternes
                i = 9 if j != 0 else 8
                foot = P[i] + np.array([0, -.004, 0])
                drop = rnd.uniform(.022, .052)
                knee = foot + np.array([rnd.uniform(-.01, .01), -drop * .5, rnd.uniform(-.01, .01)])
                L.tube(bag, 'tige', np.array([foot, knee, foot + [0, -drop, 0]]), .0018, 3, unit=True, caps=False)
                physalis(bag, foot + [0, -drop, 0], rnd.uniform(.048, .062), 20 + n)
                n += 1
    neck = dressed['tete'][0]
    for k, path in ((-1, ((.075, 1.500, -.660), (.125, 1.420, -.660), (.150, 1.330, -.620), (.170, 1.240, -.560), (.190, 1.160, -.500))), (1, ((.070, 1.490, -.650), (.120, 1.390, -.620), (.150, 1.290, -.560), (.170, 1.200, -.480)))):
        P = [hd.at(.055 * k, .095, -.036)]                                                                    # le lierre descend du bois le long du cou
        for x, y, z in path:
            q = neck.cast((k * .4, y, z), (-k, 0, 0))
            if q is not None:
                P.append(q + np.array([k * .008, 0, 0]))
        P = L.spline(np.array(P), 22)
        L.tube(bag, 'tige', P, np.linspace(.0042, .0018, 22), 4, unit=True)
        for i in range(2, 22):
            for s_ in ((1, -1) if i % 2 else (1,)):
                d = L.unit(np.array([k * .55, -.35, s_ * .8]) + rnd.normal(0, .3, 3))
                K.leaf(bag, 'feuille_or' if rnd.uniform() < .15 else 'feuille', P[i], d, np.array([k, .35, 0]), rnd.uniform(.030, .044), .028, .18, rr, .20)
            if i in (7, 13, 19):
                physalis(bag, P[i] + np.array([k * .012, -.004, 0]), .040, 50 + i + k, lean=(k * .25, 0, 0))
    b.bag('tete', bag, angle=45)
    trunk = dressed['corps'][0]
    bag = L.Kitbag()
    for i in range(18):                                                                                    # lucioles posées sur le dos et les flancs
        k = -1 if i % 2 else 1
        q = trunk.cast((k * .5, rnd.uniform(.90, 1.17), rnd.uniform(-.36, .46)), (-k, 0, 0))
        if q is not None:
            n_ = trunk.normal(q, .01)[0]
            K.ball(bag, 'lueur_luciole', q + n_ * rnd.uniform(.014, .034), rnd.uniform(.0038, .0056), rows=3, sides=5)
    b.bag('corps', bag, angle=60)
    b.lamp('tete', hd.at(0, .30, .10), (1.0, .60, .26), 1.25, 3.0)
    b.lamp('tete', (-.32, 1.28, -.66), (1.0, .56, .22), .60, 1.6)
    b.lamp('tete', (.32, 1.28, -.66), (1.0, .56, .22), .60, 1.6)


MODELS = {
    '28.1': dict(colors=ROUX, palette=ROUXES, mane=1.12, neck=1.10, bulk=1.03, notch=-1, paint=cicatrices, after=roi),
    '28.2': dict(colors=RENNE, palette=RENNES, mane=1.55, hair=1.30, head=1.08, neck=1.14, bulk=1.05, snout=1.20, leg=1.10, hoof=1.25, splay=1.7, nose=(74, 68, 66), eye=((58, 48, 40), (24, 19, 17)), after=renne),
    '28.3': dict(colors=DAIM, palette=ROUXES, coat=tachete, mane=.90, neck=.98, notch=0, eye=((120, 66, 22), (52, 28, 14)), after=lanternes),
}

if __name__ == '__main__':
    cerf(sys.argv[2], MODELS[sys.argv[3]]).finish()
