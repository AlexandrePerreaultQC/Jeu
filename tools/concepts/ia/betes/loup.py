"""PNJ 30, le loup : trois propositions d'Opus.
30.1 le gris des hautes futaies, 30.2 le fils de l'Enchaîné, 30.3 le loup de givre.

/tmp/bv/bin/python loup.py <copie du jeu> <dossier de sortie> 30.1 [brouillon]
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


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    """Tronc, garrot, queue. Le ventre remonte vers l'arrière, le poitrail descend au coude."""
    f = vol((-.25, .25), (.22, 1.0), (-.66, .94), .005)
    b = p.get('bulk', 1.0)
    zs = [(-.50, .675), (-.40, .69), (-.22, .675), (0, .685), (.18, .705), (.34, .715), (.46, .715)]
    f.loft([(0, y, z) for z, y in zs], np.array([.078, .118, .138, .126, .104, .104, .070]) * b,
           [.10, .185, .175, .150, .130, .135, .100], [.13, .195, .205, .165, .115, .100, .075], .02, 40)
    f.ell((.092, .715, -.355), (.048, .140, .090), .05, (.22, 0, .10), both=True)       # épaule
    f.ell((.078, .735, .335), (.056, .105, .120), .05, (-.25, 0, .06), both=True)       # croupe
    f.ell((0, .66, -.47), (.088, .130, .090), .05)                                       # poitrail
    f.ell((0, .845, -.33), (.045, .050, .12), .04)                                       # garrot
    f.path([(0, .835, -.20), (0, .825, 0), (0, .828, .2), (0, .84, .34)], [.030, .024, .024, .030], .035)
    for k in range(5):                                                                    # côtes sous le poil
        z = -.20 + k * .052
        f.stroke([(.10, .80, z - .02), (.155, .70, z), (.13, .56, z + .02)], .020, .0030, 0, .6, 14, both=True)
    f.stroke([(.13, .74, .10), (.115, .64, .16), (.07, .60, .20)], .030, .007, 0, .7, 14, both=True)  # creux du flanc
    line = p.get('tail', TAIL)
    f.loft(line, [.046, .042, .056, .064, .050, .012], [.040, .040, .056, .064, .050, .012], None, .05, 36, up=(0, .3, 1))
    return f


TAIL = [(0, .790, .42), (0, .785, .52), (0, .71, .625), (0, .56, .70), (0, .41, .725), (0, .30, .715)]


def tete(p):
    """Cou et tête ; rend le volume, le repère de la tête et la ligne des lèvres."""
    s = p.get('head', 1.26)
    f = vol((-.24, .24), (.60, 1.24), (-1.02, -.28), .0040)
    hd = At.Tete(f, p.get('at', (0, .985, -.625)), p.get('pitch', -.12), s)
    nk = p.get('neck', 1.08)
    back = hd.at(0, .010, -.020)
    base, deep = np.array([0, .795, -.375]), np.array([0, .74, -.30])
    f.loft([back, back * .55 + base * .45 + [0, .006, 0], base, deep], np.array([.078, .098, .116, .10]) * nk,
           np.array([.072, .085, .100, .09]), np.array([.085, .118, .140, .11]) * nk, .02, 30)
    hd.ell((0, .004, -.012), (.068, .060, .082), .02)
    hd.ell((0, .024, .036), (.047, .030, .054), .02)
    hd.ell((.048, -.010, .040), (.029, .032, .052), .018, both=True)                       # pommettes
    hd.ell((.045, -.045, .008), (.034, .042, .052), .02, both=True)                        # mâchoires
    hd.ell((.058, -.032, -.035), (.036, .056, .050), .03, both=True)                       # joues fournies
    hd.loft([(0, -.006, .056), (0, -.013, .110), (0, -.017, .160), (0, -.018, .192)], [.047, .039, .0335, .0285],
            [.037, .0325, .028, .0225], [.034, .031, .027, .020], .014)                    # museau
    hd.path([(0, .019, .062), (0, .012, .115), (0, .004, .176)], [.017, .0145, .013], .012)
    hd.ell((.033, .034, .060), (.022, .009, .026), .014, (.10, .25, -.16), both=True)      # arcades
    hd.stroke([(0, .062, .010), (0, .048, .045), (0, .030, .075)], .010, .0032, 0, .6)
    hd.ell((.031, -.035, .128), (.014, .018, .050), .010, (0, .10, 0), both=True)          # babines
    hd.ell((.022, -.031, .174), (.013, .015, .024), .009, both=True)
    jaw = p.get('jaw', 0.0)
    low = jaw_turn(jaw)
    if jaw:
        gueule(hd, low, jaw)
    hd.loft([low(0, -.060, .035), low(0, -.061, .095), low(0, -.056, .145), low(0, -.0525, .174)], [.038, .0290, .0230, .0165], [.018, .014, .011, .010], [.030, .0225, .0165, .0120], .008, 20)
    hd.ell((0, -.0035, .198), (.0185, .0150, .0140), .008)                                   # truffe
    hd.ell((.0110, -.0050, .2085), (.0052, .0046, .0085), .002, (0, -.5, 0), 'cut', both=True)
    hd.stroke([(.0135, -.0075, .207), (.0185, -.0095, .198)], .0028, .0030, both=True)
    hd.stroke([(0, .004, .212), (0, -.014, .210), (0, -.030, .203)], .0026, .0026, 0, .3)
    for side, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):
        oreille(hd, side, lean, p.get('notch', 0) == side)
    if jaw:
        lips = None
    else:
        hd.loft([(0, -.046, .050), (0, -.045, .100), (0, -.042, .150), (0, -.040, .186)], [.040, .032, .0265, .019], .014, .014, .008)  # lèvres jointes
        half = [(0, -.0385, .200), (.016, -.0400, .190), (.0285, -.0450, .150), (.0355, -.0490, .112), (.0400, -.0500, .086)]
        lips = np.concatenate([f.line(hd.pts([(s_ * x, y, q) for x, y, q in half]), 26) for s_ in (-1, 1)])
        for k in (0, 26):
            f.stroke(lips[k:k + 26], .0042, .0036, .0012, .6)
    A.eye_hole(hd, *EYE, EYE_R, 1.10, p.get('open', .62), p.get('slant', .24), .0056)
    return f, hd, lips, low


EYE, EYE_R = (.0365, .0165, .0715), .0148
HINGE = (-.046, .022)                                                                        # charnière (y, f)


def jaw_turn(jaw):
    """La mâchoire du bas tourne autour de sa charnière : fn(x, y, f) -> point."""
    c, si = math.cos(jaw), math.sin(jaw)

    def low(x, y, q):
        dy, dq = y - HINGE[0], q - HINGE[1]
        return (x, HINGE[0] + dy * c - dq * si, HINGE[1] + dy * si + dq * c)
    return low


def gueule(hd, low, jaw):
    """Gueule ouverte : la peau tendue au coin."""
    hd.ell(low(0, -.050, .050), (.040, .022, .034), .012)
    hd.path([(0, -.036, .186), (0, -.040, .12), (0, -.044, .06)], [.017, .021, .022], .004, 16, 'cut', ((0, 1, 0), .60))
    for k in range(4 if jaw > .35 else 0):                                                    # nez plissé de colère
        q = .164 - .021 * k
        hd.stroke([(.003, .010 + .004 * k, q + .006), (.018 + .002 * k, .002 + .004 * k, q), (.030 + .003 * k, -.016 + .002 * k, q - .012)], .0055, .0032 - .0004 * k, 0, .5, 14, both=True)


def oreille(hd, side, lean, notch=False):
    """Oreille en cornet. lean : 0 dressée, 1 couchée en arrière."""
    foot = np.array([.043 * side, .034, -.022])
    tip = np.array([(.074 + .012 * lean) * side, .122 - .062 * lean, -.030 - .075 * lean])
    out = np.array([.42 * side, .0, 1.0]) if lean < .5 else np.array([.9 * side, .55, .35])
    P = [foot, foot * .62 + tip * .38, foot * .28 + tip * .72, tip]
    hd.loft(P, [.033, .034, .024, .006], [.015, .013, .008, .003], [.017, .015, .010, .004], .012, 20, up=out)
    Q = [q + L.unit(out) * .0135 for q in (foot + (tip - foot) * .12, P[1], P[2], foot * .10 + tip * .90)]
    hd.loft(Q, [.019, .024, .015, .003], [.020, .016, .012, .004], [.0115, .010, .006, .002], .003, 20, 'cut', up=out)
    if notch:
        at = foot * .40 + tip * .60 + np.array([.030 * side, 0, 0])
        hd.ell(at, (.014, .008, .03), .002, (0, 0, .5 * side), 'cut')


def patte(b, front, p):
    """Haut, bas et pied d'une patte (repère de la bête, côté +x), symétriques en travers. Le haut
    est rond autour de la hanche : il tourne dans le tronc sans se déboîter."""
    n = 'avant' if front else 'arriere'
    hip, sole = b.joint(n), b.joint(n + '_pied')
    x, fwd = hip[0], (0, 0, -1)
    if front:
        up = vol((x - .11, x + .11), (.17, .74), (-.54, -.22), .004)
        up.ell((x, .565, -.365), (.050, .120, .082), .03, (-.10, 0, 0))
        up.loft([(x, .60, -.352), (x, .54, -.368), (x, .43, -.392), (x, .325, -.418), (x, .259, -.432), (x, .235, -.434)],
                [.044, .048, .037, .0265, .0275, .023], [.052, .058, .043, .030, .031, .026], [.060, .076, .052, .031, .030, .024], .02, 30, up=fwd)
        up.ell((x, .495, -.312), (.024, .042, .032), .03)                                      # coude
        for sx in (1, -1):
            up.stroke([(x + sx * .040, .50, -.36), (x + sx * .032, .40, -.385), (x + sx * .022, .30, -.42)], .012, .0035, 0, .6, 16)
        low = vol((x - .08, x + .08), (-.02, .34), (-.52, -.31), .0035)
        low.loft([(x, .285, -.428), (x, .259, -.432), (x, .21, -.424), (x, .12, -.404), (x, .052, -.390), (x, .032, -.386)], [.024, .0285, .0250, .0220, .0230, .0215], [.025, .031, .027, .0235, .0240, .0225], [.025, .029, .028, .0245, .0235, .0220], .015, 30, up=fwd)
        low.ell((x, .205, -.394), (.012, .017, .012), .012)
    else:
        up = vol((x - .12, x + .12), (.18, .76), (.16, .60), .004)
        up.ell((x, .575, .365), (.056, .140, .122), .03, (-.20, 0, 0))                           # cuisse
        up.loft([(x, .56, .36), (x, .47, .345), (x, .385, .395), (x, .31, .462), (x, .27, .495), (x, .25, .492)],
                [.052, .047, .034, .023, .023, .020], [.085, .068, .040, .025, .025, .021], [.095, .078, .048, .028, .027, .022], .025, 34, up=fwd)
        up.ell((x, .505, .280), (.036, .070, .044), .035)                                       # grasset
        up.path([(x, .42, .448), (x, .35, .492), (x, .292, .520)], [.015, .011, .013], .016)     # tendon
        up.path([(x, .41, .430), (x, .35, .474), (x, .296, .502)], [.015, .0135, .0145], .012)  # et la peau tendue devant lui
        up.ell((x, .290, .519), (.016, .025, .016), .014)
        for sx in (1, -1):
            up.stroke([(x + sx * .040, .44, .400), (x + sx * .028, .38, .440), (x + sx * .022, .335, .470)], .012, .004, 0, .5, 16)
        low = vol((x - .08, x + .08), (-.02, .36), (.30, .58), .0035)
        low.loft([(x, .30, .505), (x, .27, .495), (x, .21, .474), (x, .12, .434), (x, .052, .398), (x, .032, .388)], [.020, .0245, .0215, .0200, .0215, .0205], [.022, .026, .0235, .0225, .0230, .0215], [.022, .028, .025, .0235, .0225, .0210], .015, 30, up=fwd)
        low.ell((x, .280, .520), (.016, .025, .017), .016)
    z, k = sole[2], (1.0 if front else .92) * p.get('paw', .94)
    foot = vol((x - .09, x + .09), (-.03, .12), (z - .15, z + .08), .0028)
    lean = -.008 if front else .012                                            # cheville basse : la patte s'incline sans découvrir de moignon
    foot.loft([(x, .050, z + lean), (x, .042, z + lean * .5 - .006), (x, .034, z - .026)], [.0190, .0270, .036 * k], [.0200, .0290, .037], [.0200, .0270, .036], .012, 12, up=fwd)
    foot.ell((x, .028, z - .020), (.036 * k, .028, .052 * k), .015)
    claws = []
    for dx, dz, r in ((.0165, -.086, .0185), (.0405, -.064, .0170)):
        for sx in (1, -1):
            c = np.array([x + sx * dx * k, .026 * k, z + dz * k])
            out = L.unit([sx * dx * 4.0, 0, -1])
            foot.path([c - out * .045 + [0, .018, 0], c + [0, .010, 0], c + out * .016 + [0, -.003, 0]], [r * .85 * k, r * 1.06 * k, r * .80 * k], .006, 14)
            claws.append((c + out * .026 * k + [0, -.002, 0], out))
    foot.ell((x, .010, z - .012), (.022, .016, .022), .008)
    foot.shape(lambda X, Y, Z: -Y, (x - .2, -.05, z - .3), (x + .2, .03, z + .3), .003, 'keep')
    return up, low, foot, claws


# --- Sens du poil ------------------------------------------------------------------------

def sens(hd, p):
    """Lignes du poil ; hair : longueur générale, ruff : collerette."""
    k, r = p.get('hair', 1.0), p.get('ruff', 1.0)
    g, at, s = pelage.Reperes(), hd.pts, hd.s
    x = BETE.x
    g.ligne(at([(0, .008, .200), (0, .022, .130), (0, .048, .065), (0, .066, .0), (0, .046, -.075)]), [.007, .009, .013, .018, .032 * r], .045)
    g.ligne(at([(.026, -.020, .190), (.040, -.020, .120), (.054, -.018, .060)]), [.007, .009, .015], .035)
    g.ligne(at([(.062, -.028, .038), (.082, -.052, -.020), (.092, -.088, -.070)]), [.020, .040 * r, .058 * r], .040, lean=(.30, -.10, 0))
    g.ligne(at([(0, -.070, .165), (0, -.084, .090), (0, -.105, .010)]), [.008, .013, .034 * r], .040)
    g.ligne(at([(.045, .055, -.022), (.070, .115, -.028)]), [.013, .010], .030)
    a, b = hd.at(0, .040, -.070), np.array([0, .905, -.34])
    g.ligne([a, (a + b) / 2 + [0, .005, 0], b], [.050 * k * r, .072 * k * r, .074 * k], .07)
    a, b = hd.at(.080, -.040, -.060), np.array([.15, .76, -.34])
    g.ligne([a, (a + b) / 2 + [.015, 0, 0], b], [.055 * k * r, .068 * k * r, .058 * k], .07, lean=(.05, -.25, 0))
    a = hd.at(0, -.125, -.020)
    g.ligne([a, (0, .72, -.565), (0, .60, -.49), (0, .50, -.40)], [.045 * k * r, .066 * k * r, .058 * k, .050 * k], .07)
    g.ligne([(0, .90, -.34), (0, .86, -.10), (0, .85, .15), (0, .86, .34), (0, .83, .46)], [.072 * k, .057 * k, .050 * k, .052 * k, .055 * k], .09)
    g.ligne([(.15, .76, -.34), (.16, .72, -.10), (.13, .72, .15), (.13, .74, .34), (.09, .73, .46)], [.056 * k, .048 * k, .044 * k, .044 * k, .050 * k], .09, lean=(0, -.32, 0))
    g.ligne([(.12, .54, -.30), (.13, .52, -.10), (.10, .59, .15), (.10, .62, .30)], [.046 * k, .050 * k, .048 * k, .040 * k], .08, lean=(0, -.45, 0))
    g.ligne([(0, .46, -.34), (0, .47, -.12), (0, .58, .16), (0, .60, .32)], [.050 * k, .055 * k, .050 * k, .035 * k], .08, lean=(0, -.30, 0))
    g.ligne([(0, .80, .48), (0, .74, .60), (0, .58, .71), (0, .38, .76)] if 'tail' not in p else p['tail'], [.050 * k, .075 * k, .095 * k, .10 * k], .08)
    g.ligne([(x, .66, -.37), (x, .50, -.385), (x, .38, -.41), (x, .28, -.43)], [.044 * k, .034 * k, .022 * k, .016], .06, lean=(0, 0, .30))
    g.ligne([(x, .26, -.43), (x, .12, -.40), (x, .05, -.40), (x, .03, -.47)], [.015, .013, .014, .011], .05)
    g.ligne([(x, .70, .34), (x, .54, .36), (x, .40, .41), (x, .29, .49)], [.044 * k, .040 * k, .028 * k, .017], .06, lean=(0, 0, .35))
    g.ligne([(x, .26, .49), (x, .13, .44), (x, .05, .38), (x, .03, .31)], [.016, .013, .014, .011], .05)
    return g


# --- Peinture ----------------------------------------------------------------------------

def visage(f, hd, lips, p, low):
    """Parties nues de la tête : truffe, paupières, lèvres, oreilles, gueule."""
    bare = np.array(p.get('nose', (40, 36, 38)), F)
    rim = np.array(p.get('rim', (24, 20, 20)), F)
    s = hd.s
    eyes = [hd.at(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)]
    tear = [f.line(hd.pts([(k * .030, .012, .086), (k * .024, .004, .098), (k * .023, -.004, .110)]), 10) for k in (1, -1)]
    jaw = p.get('jaw', 0.0)
    c_, si = math.cos(jaw), math.sin(jaw)
    scars = [f.line(hd.pts(line), 18) for line in p.get('scars', ())]

    def paint(t, c, h):
        P, H = t.P, hd.inv(t.P)
        d = np.linalg.norm((H - np.array([0, -.0035, .198], F)) / np.array([.0205, .0172, .0180], F), axis=1)
        i = np.nonzero(d < 1.3)[0]
        if len(i):                                                                              # truffe : grain fin, dessus poli
            m = L.step(1.10, .98, d[i])
            e1, e2, _ = L.cells(P[i], 420, 3)
            g = L.step(.05, .30, e2 - e1)
            col = L.mix(bare * .6, bare * 1.35, g * .7 + .3 * L.step(.2, .9, t.N[i, 1]))
            col = L.mix(col, bare * 2.6, L.step(.55, .95, t.N[i, 1]) * .35)
            c[i] = L.mix(c[i], col, m)
            h[i] = h[i] * (1 - m) + m * (g - .5) * .0005
        for e, line in zip(eyes, tear):
            d = np.linalg.norm(P - e.astype(F), axis=1) / (EYE_R * s)
            c = L.mix(c, rim, L.step(1.40, 1.20, d + .10 * L.fbm(P, 90, 2, 5)))
            d2, _ = L.seg_dist(P, line)
            c = L.mix(c, rim * 1.5, L.step(.0052 * s, .0014 * s, d2) * .75)
        if lips is not None:
            d2 = np.minimum(L.seg_dist(P, lips[:26])[0], L.seg_dist(P, lips[26:])[0])
            c = L.mix(c, rim * 1.1, L.step(.0034 * s, .0012 * s, d2 + .0012 * L.fbm(P, 60, 2, 4)) * .92)
        for j, line in enumerate(scars):
            A.scar(t, c, h, line, .0052 - .0008 * j, (150, 112, 100))
        for k, lean in zip((1, -1), p.get('ears', (0.0, 0.0))):                                 # dedans de l'oreille
            foot = np.array([.043 * k, .034, -.022])
            tip = np.array([(.074 + .012 * lean) * k, .122 - .062 * lean, -.030 - .075 * lean])
            out = L.unit([.42 * k, 0, 1.0] if lean < .5 else [.9 * k, .55, .35])
            d, _ = L.seg_dist(H, np.array([foot + (tip - foot) * .12, tip]) + out * .006)
            face = (t.N @ (hd.R @ (out * [1, 1, -1])).astype(F))
            m = L.step(.024, .014, d) * L.step(.10, .55, face)
            fur = L.fbm(np.stack([H[:, 0] * 420, H[:, 1] * 40, H[:, 2] * 40], 1), 1.0, 2, 7)
            deep = L.step(.120, .050, H[:, 1])
            c = L.mix(c, L.mix(L.mix(p.get('ear_in', (104, 80, 70)), np.array(p.get('ear_in', (104, 80, 70)), F) * .55, deep * .8), p.get('ear_hair', (142, 126, 106)), L.step(.0, .6, fur) * .40), m)
        if jaw:                                                                                 # dedans de la gueule
            i = np.nonzero((H[:, 2] > -.005) & (H[:, 2] < .200) & (np.abs(H[:, 0]) < .040) & (H[:, 1] < -.030) & (H[:, 1] > -.20))[0]
            m = At.dedans(f, P[i], t.N[i], .010, .095 * s, 12)
            y, q = H[i, 1] - F(HINGE[0]), H[i, 2] - F(HINGE[1])
            ly = y * F(c_) + q * F(si)                                                          # hauteur, dans le repère de la mâchoire du bas
            m = m * np.where(t.N[i] @ hd.R[:, 1].astype(F) < 0, L.step(-.062, -.050, H[i, 1]), L.step(-.016, -.008, ly))
            m = np.maximum(m, L.step(.075, .060, H[i, 2]) * L.step(.030, .022, np.abs(H[i, 0])) * L.step(-.034, -.042, H[i, 1]) * L.step(-.014, -.004, ly))
            wet = L.fbm(P[i], 60, 3, 9)
            ribs = L.step(.55, .95, np.sin(H[i, 2] * 620 + 1.5 * wet)) * (t.N[i, 1] < 0)          # palais plissé
            c[i] = L.mix(c[i], L.mix((84, 30, 32), (138, 62, 58), .5 + .8 * wet) * (1 - .30 * ribs)[:, None], m)
            c[i] = L.mix(c[i], rim * 1.1, np.clip(m * (1 - m) * 4, 0, 1) * .85)
        return c, h
    return paint


def robe(hd, C):
    """Robe d'un loup, zone par zone. C : couleurs (voir GRIS)."""
    def coat(q):
        P = wander(q.P, 14, .022, 3)
        H = hd.inv(P)
        y, z, x = P[:, 1], P[:, 2], np.abs(P[:, 0])
        ax = np.abs(H[:, 0])
        head = L.step(-.075, -.035, H[:, 2]) * L.step(-.24, -.17, H[:, 1])                          # 1 sur la tête
        body = L.step(-.52, -.40, z) * (1 - head)
        c = np.full((len(P), 3), C['flank'], F)
        sad = L.step(.68, .79, y + .06 * L.fbm(P, 7, 2, 8)) * L.step(-.60, -.48, z) * (1 - head)   # manteau
        c = L.mix(c, C['saddle'], sad)
        c = L.mix(c, C['spine'], L.step(.82, .87, y) * L.step(-.52, -.40, z) * (1 - head) * .85)
        c = L.mix(c, C['belly'], L.step(.60, .50, y) * body)
        leg = L.step(.56, .42, y) * L.step(.04, .075, x)
        c = L.mix(c, C['leg'], leg)
        c = L.mix(c, C['paw'], L.step(.14, .03, y) * L.step(.04, .075, x) * .8)
        c = L.mix(c, C['stripe'], L.step(.030, .012, np.abs(x - .106)) * band(y, .10, .36, .05) * L.step(-.1, -.7, q.N[:, 2]) * L.step(0, -.2, z) * .65)
        c = L.mix(c, C['throat'], L.step(-.10, -.70, q.N[:, 1]) * L.step(-.36, -.46, z) * .85)
        c = L.mix(c, C['neck'], near(P, (.13, .84, -.52), (.09, .13, .08), .6, True) * .7 * (1 - head))
        # tête
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['bridge'], near(H, (0, .026, .125), (.030, .030, .085), .55) * .9)
        c = L.mix(c, C['cheek'], L.step(-.004, -.030, H[:, 1] + .10 * (ax - .05)) * L.step(-.06, -.03, H[:, 2]) * L.step(-.24, -.17, H[:, 1]))
        c = L.mix(c, C['cheek'], near(H, (.062, -.030, .035), (.030, .034, .050), .5, True))
        c = L.mix(c, C['chin'], L.step(-.040, -.055, H[:, 1]) * head)
        c = L.mix(c, C['brow'], near(H, (.034, .042, .064), (.018, .010, .022), .6, True) * .9)
        c = L.mix(c, C['temple'], near(H, (.070, .008, .008), (.022, .030, .036), .7, True) * .8)
        up = L.step(.058, .078, H[:, 1]) * L.step(.030, .042, ax) * L.step(.02, .0, H[:, 2])
        c = L.mix(c, C['ear'], up)
        c = L.mix(c, C['ear_tip'], up * L.step(.094, .112, H[:, 1]))
        # queue
        tail = L.step(.52, .62, z)
        c = L.mix(c, C['tail'], tail * .8)
        c = L.mix(c, C['tail_tip'], L.step(.46, .36, y) * L.step(.56, .64, z))
        c = L.mix(c, C['tail_tip'], near(P, (0, .74, .68), (.05, .06, .06), .6) * .7)
        tips = L.step(.50, .95, q.s1) * L.step(.40, .60, q.r1) * np.maximum(sad, tail * .6)          # jarres à pointe noire
        c = c * (1 - C.get('tips', .5) * tips)[:, None]
        return c * (1 + .12 * (q.q - .5))[:, None]
    return coat


GRIS = dict(flank=(106, 98, 88), saddle=(70, 67, 66), spine=(42, 41, 41), belly=(142, 132, 116), leg=(118, 101, 80), paw=(142, 129, 108), stripe=(66, 57, 50),
            throat=(152, 143, 126), neck=(122, 114, 102), skull=(86, 80, 74), bridge=(104, 85, 65), cheek=(158, 150, 135), chin=(140, 133, 122), brow=(124, 114, 98),
            temple=(60, 54, 50), ear=(84, 69, 55), ear_tip=(38, 34, 32), tail=(82, 77, 72), tail_tip=(34, 31, 31), tips=.5)
GREYS = At.Palette.of((42, 40, 40), (64, 61, 60), (84, 79, 74), (104, 96, 86), (124, 114, 99), (146, 136, 119), (168, 160, 145), (112, 92, 70), root=.70)


# --- Assemblage ----------------------------------------------------------------------------

TRIS = {'corps': 6400, 'tete': 6800, 'avant': 1000, 'avant_bas': 620, 'avant_pied': 900, 'arriere': 1200, 'arriere_bas': 620, 'arriere_pied': 900}


def loup(folder, p):
    global BETE
    b = BETE = At.Bete('wolf', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips, low = tete(p)
    claws = {}
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'], claws[n] = patte(b, front, p)
    for limb in ('avant', 'arriere'):
        for side in (1, -1):
            At.raccord(fields['corps'], autre_cote(fields[limb], side))
    At.raccord(fields['corps'], fields['tete'], .06)
    if 'before' in p:
        p['before'](b, fields, hd, low, p)
    guide, coat = sens(hd, p), p.get('coat', robe)(hd, p['colors'])
    b.swatches['poil'] = At.Meches(p['palette'], seed=5)
    face = lambda q: hd.inv(q)[:, 2]
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .11), skin={'tete': visage(fields['tete'], hd, lips, p, low)},
                          dense={'tete': lambda q: 1.25 + .75 * L.step(-.02, .04, face(q))},
                          thin={'tete': lambda q: 1 - .55 * L.step(.045, .065, hd.inv(q)[:, 1]) - .50 * L.step(.05, .09, face(q))})
    bag = L.Kitbag()
    for k in (1, -1):
        At.oeil(bag, 'lueur_oeil', hd.at(EYE[0] * k, EYE[1], EYE[2]), hd.way(.51 * k, .05, .86), (EYE_R - .0002) * hd.s)
    b.bag('tete', bag, {'lueur_oeil': At.iris(*p.get('eye', ((206, 146, 44), (120, 62, 14))), pupil=p.get('pupil', (.27, .27)), wide=1.12, white=(40, 32, 30), dim=p.get('eye_dim', .72))}, weight=2.6)
    for n, spots in claws.items():
        bag = L.Kitbag()
        for foot, way in spots:
            At.griffe(bag, 'corne', foot, way + np.array([0, -.10, 0]), (0, 1, 0), .026, .0060, .7)
        b.bag(n + '_pied', bag, {'corne': At.corne(p.get('claw', (96, 86, 76)), (34, 30, 30))}, weight=.9)
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    meches(cut, hd, p)
    if 'after' in p:
        p['after'](b, dressed, hd, low, p, cut)
    return b


def autre_cote(limb, side):
    """Le même membre, vu de l'autre côté du corps (il est symétrique en travers)."""
    if side > 0:
        return limb
    m = limb.copy()
    m.ax = [(-limb.ax[0][::-1]).copy(), limb.ax[1], limb.ax[2]]
    m.d = limb.d[::-1].copy()
    return m


def meches(cut, hd, p):
    """Vraies mèches : collerette, joues, échine, poitrail, ventre, coudes, cuisses, queue, oreilles."""
    f_ = lambda q: hd.inv(q)
    puff = p.get('stand', 0.0)                                                                    # poils hérissés
    cut('tete', .0165, lambda q, n: L.step(-.045, -.070, f_(q)[:, 2]) * L.step(-.40, -.44, q[:, 2]) * L.step(.70, .76, q[:, 1]), long=1.30, wide=.25, lift=.15 + puff * .5, segs=3)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0])
    cut('tete', .0115, At.couture(cut.dressed['corps'][1], -.010, .034), long=1.25, wide=.27, lift=.10, segs=3, field=both)      # gorge : cache la jointure du cou
    cut('tete', .0125, lambda q, n: near(f_(q), (.080, -.060, -.015), (.040, .062, .055), .5, True), long=1.10, wide=.24, lift=.20, segs=3)
    cut('corps', .019, lambda q, n: L.step(.35, .75, n[:, 1]) * L.step(.05, .035, np.abs(q[:, 0])) * band(q[:, 2], -.42, .44), long=1.0 + puff, wide=.22, lift=.14 + puff, segs=2 if not puff else 3)
    cut('corps', .020, lambda q, n: L.step(-.2, -.6, n[:, 2]) * band(q[:, 1], .52, .76) * L.step(-.3, -.4, q[:, 2]), long=1.10, wide=.25, lift=.12, segs=2)
    cut('corps', .021, lambda q, n: L.step(-.55, -.85, n[:, 1]) * band(q[:, 2], -.36, .30), long=.95, wide=.24, lift=.10, segs=2, sag=.25)
    cut('corps', .0165, lambda q, n: L.step(.52, .58, q[:, 2]), long=1.0, wide=.20, lift=.12, segs=3)
    cut('avant', .015, lambda q, n: L.step(.35, .75, n[:, 2]) * band(q[:, 1], .36, .60), long=1.2, wide=.28, lift=.10, segs=2)
    cut('arriere', .016, lambda q, n: L.step(.35, .75, n[:, 2]) * band(q[:, 1], .40, .66), long=1.1, wide=.27, lift=.09, segs=2)
    # épaules et croupe : quelques mèches passent sur la jointure
    cut('corps', .024, lambda q, n: near(q, (.13, .66, -.34), (.06, .09, .10), .6, True), long=1.0, wide=.25, lift=.07, segs=2)
    cut('corps', .024, lambda q, n: near(q, (.12, .70, .36), (.06, .08, .12), .6, True), long=1.0, wide=.25, lift=.07, segs=2)


BETE = None



# --- 30.2 : le fils de l'Enchaîné ------------------------------------------------------------

NOIR = dict(flank=(44, 40, 40), saddle=(27, 26, 28), spine=(17, 16, 19), belly=(64, 54, 48), leg=(40, 35, 34), paw=(30, 27, 28), stripe=(20, 18, 20),
            throat=(66, 57, 52), neck=(46, 42, 42), skull=(36, 33, 34), bridge=(30, 27, 28), cheek=(70, 62, 57), chin=(58, 52, 49), brow=(84, 66, 48),
            temple=(24, 22, 23), ear=(34, 30, 30), ear_tip=(18, 16, 18), tail=(30, 28, 30), tail_tip=(15, 14, 17), tips=.35)
BLACKS = At.Palette.of((22, 21, 24), (32, 30, 32), (43, 40, 40), (56, 50, 48), (70, 61, 55), (86, 72, 60), root=.62)


def dents(b, hd, low, tongue=True, long=1.0):
    """Crocs, incisives, molaires et langue d'une gueule ouverte."""
    bag = L.Kitbag()
    down = lambda q: hd.way(*q)
    jaw = np.array(low(0, 0, 1)) - np.array(low(0, 0, 0))                                      # avant de la mâchoire du bas
    rise = np.array(low(0, 1, 0)) - np.array(low(0, 0, 0))
    for k in (1, -1):
        At.griffe(bag, 'dent', hd.at(.0180 * k, -.031, .178), down((.05 * k, -1, .10)), hd.way(0, .1, 1), .039 * long, .0072, .45, .85, 7, 6, .06)
        At.griffe(bag, 'dent', hd.at(*(np.array(low(.0150 * k, -.046, .160)))), hd.way(*(rise + .10 * jaw + np.array([.10 * k, 0, 0]))), hd.way(*jaw), .030 * long, .0060, .35, .85, 7, 6, .06)
        for x, y, q, h in ((.0245, -.037, .152, .012), (.028, -.038, .132, .014), (.031, -.040, .110, .016), (.033, -.042, .088, .015)):
            At.griffe(bag, 'dent', hd.at(x * k, y, q), down((0, -1, .05)), hd.way(0, 0, 1), h * long, .0062, .1, .55, 5, 3, .12)
        for x, y, q, h in ((.0190, -.047, .140, .012), (.0220, -.048, .120, .013), (.0250, -.049, .098, .014), (.0275, -.050, .076, .014)):
            At.griffe(bag, 'dent', hd.at(*low(x * k, y, q)), hd.way(*rise), hd.way(*jaw), h * long, .0058, .1, .55, 5, 3, .12)
        for i in range(3):
            At.griffe(bag, 'dent', hd.at((.0030 + .0052 * i) * k, -.0345, .1925 - .0022 * i), down((0, -1, .12)), hd.way(0, 0, 1), .0095 * long, .0030, .2, .7, 5, 3, .3)
            At.griffe(bag, 'dent', hd.at(*low((.0024 + .0042 * i) * k, -.0445, .1705 - .0016 * i)), hd.way(*(rise + .15 * jaw)), hd.way(*jaw), .0085 * long, .0026, .2, .7, 5, 3, .3)
    b.bag('tete', bag, {'dent': lambda t: M.ivory(t, (150, 132, 98), (214, 204, 178), 4)}, weight=1.4)
    if tongue:
        f = vol((-.05, .05), (hd.at(*low(0, -.05, .20))[1] - .03, hd.at(0, -.03, .02)[1] + .02), (hd.at(0, 0, .20)[2], hd.at(0, 0, .0)[2]), .0026)
        P = hd.pts([low(0, -.050, .040), low(0, -.0425, .085), low(0, -.0400, .130), low(0, -.0440, .160), low(0, -.0500, .172)])
        f.loft(P, np.array([.018, .019, .018, .015, .008]) * hd.s, np.array([.006, .007, .006, .005, .003]) * hd.s, None, .004, 24)
        f.stroke(P + hd.R[:, 1] * .008 * hd.s, .004, .0022, 0, .5, 16)

        def paint(t):
            a = L.fbm(t.P, 120, 3, 4)
            e, _, _ = L.cells(t.P, 330, 6)
            c = L.mix((118, 44, 46), (176, 88, 84), .45 + .7 * a) * (1.1 - .35 * L.step(.2, .6, e))[:, None]
            return c, .0003 * (1 - e)
        b.put('tete', f.object('langue', 'langue', 420), paint, 1.1)


def enchaine(b, dressed, hd, low, p, cut):
    """Collier de fer à runes, chaîne rompue sur le poitrail, entraves aux pattes."""
    dents(b, hd, low, long=1.12)
    b.swatches['metal_fer'] = R.fer((34, 32, 33), (78, 74, 72), (98, 50, 28), .55, long=.34, wide=.14)
    b.swatches['metal_chaine'] = R.fer((38, 35, 35), (92, 86, 82), (104, 52, 28), .5, 7, long=.10, wide=.05)
    b.swatches['lueur_rune'] = R.braise()
    bag = L.Kitbag()
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    axis = L.unit([0, .68, -.73])
    mid = np.array([0, .785, -.455])
    P, out = R.tour([trunk, head], mid, axis, (0, -1, -.3), 56, -.014, smooth=10)
    R.cercle(bag, 'metal_fer', P, out, axis, .096, .017, seed=3, nicks=.0015)
    n = len(P)
    for k in range(0, n, 7):                                                                    # rivets entre les plaques
        d, q = out[k], P[k] + out[k] * .0165
        for e in (-.029, .029):
            K.dome(bag, 'metal_chaine', q + axis * e, d, .0085, .6, 7)
    g = 0
    for k in range(0, n, 7):                                                                    # deux runes par plaque
        for j in (2.35, 4.65):
            i = (k + j) % n
            a, w = int(i), i % 1
            q, d = P[a] * (1 - w) + P[(a + 1) % n] * w, L.unit(out[a] * (1 - w) + out[(a + 1) % n] * w)
            R.rune(bag, 'lueur_rune', q + d * .0166, d, axis, .056, g, .0036, 1.15)
            g += 1
    # anneau, puis la chaîne qui descend sur le poitrail jusqu'au maillon rompu
    low_ = P[0] + out[0] * .017
    K.link(bag, 'metal_chaine', low_ + out[0] * .012, axis, [1, 0, 0], .046, .040, .0072, 6, 12)
    way = [low_ + out[0] * .030]
    for x, y in ((.006, .640), (.020, .585), (.012, .530)):
        q = trunk.front(x, y)
        way.append(q + trunk.normal(q, .02)[0] * .014)
    way.append(way[-1] + np.array([.004, -.055, .012]))
    way.append(way[-1] + np.array([-.002, -.060, .008]))
    nor = [np.array([0, .1, -1.0])] * 6
    R.chaine(bag, 'metal_chaine', way, .050, .0074, nor)
    b.bag('corps', bag, angle=40)
    q = P[0] + out[0] * .10
    b.lamp('corps', q, (1.0, .45, .14), 1.1, 1.7)
    # entrave au bas de la patte avant
    bag = L.Kitbag()
    leg = dressed['avant_bas'][0]
    ax = L.unit(b.joint('avant_bas') - np.array([b.x, .04, -.392]))
    c = np.array([b.x, .150, -.411])
    P, out = R.tour([leg], c, ax, (0, 0, -1), 24, .0015, .09, 3)
    R.cercle(bag, 'metal_fer', P, out, ax, .042, .009, seed=5, nicks=.001)
    for k in (0, 12):
        K.dome(bag, 'metal_chaine', P[k] + out[k] * .008, out[k], .0068, .6, 7)
    a = P[12] + out[12] * .013
    K.link(bag, 'metal_chaine', a - ax * .010, ax, [1, 0, 0], .034, .026, .0052, 5, 10)
    K.link(bag, 'metal_chaine', a - ax * .036 + out[12] * .003, ax, [0, 0, 1], .036, .024, .0050, 5, 10)
    b.bag('avant_bas', bag, angle=40)


# --- 30.3 : le loup de givre -------------------------------------------------------------------

NEIGE = dict(flank=(100, 112, 125), saddle=(62, 77, 97), spine=(42, 56, 78), belly=(128, 137, 145), leg=(96, 108, 121), paw=(112, 123, 133), stripe=(58, 73, 93),
             throat=(132, 141, 149), neck=(112, 123, 135), skull=(76, 90, 109), bridge=(54, 67, 87), cheek=(134, 143, 151), chin=(118, 128, 138), brow=(138, 148, 156),
             temple=(46, 59, 80), ear=(62, 76, 97), ear_tip=(34, 44, 64), tail=(90, 104, 121), tail_tip=(130, 141, 150), tips=.0)
SNOWS = At.Palette.of((44, 58, 80), (64, 79, 99), (84, 98, 115), (104, 117, 130), (122, 133, 143), (138, 147, 155), root=.72)


def robe_givre(hd, C):
    """La robe du loup, plus du givre au bout des poils du dos, du front et des pattes."""
    base = robe(hd, C)

    def coat(q):
        c = base(q)
        cold = L.step(.35, .95, q.s1) * L.step(.30, .60, q.r1) * L.step(.1, .7, q.N[:, 1])
        c = L.mix(c, (160, 175, 184), cold * .60)
        return L.mix(c, (142, 160, 172), L.step(.16, .05, q.P[:, 1] + .04 * L.fbm(q.P, 30, 2, 3)) * L.step(.3, .8, q.s1) * .35)
    return coat


def givre(b, dressed, hd, low, p, cut):
    """Glace qui a poussé dans le pelage : crête, épaules, jarrets, barbe de glaçons."""
    dents(b, hd, low, long=.95)
    b.swatches['lueur_glace'] = R.glace((14, 40, 56), (46, 86, 106), (140, 172, 182))
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    bag, rnd = L.Kitbag(), np.random.default_rng(8)
    for i, (z, x, size, many) in enumerate(((-.40, .02, .150, 6), (-.31, -.03, .185, 7), (-.21, .025, .120, 5), (-.08, -.01, .085, 4), (.05, .02, .105, 5), (.17, -.02, .070, 4), (.31, .01, .085, 4))):
        top = trunk.top(x, z)                                                                     # crête du dos, par grappes
        R.grappe(bag, 'lueur_glace', trunk, top, (x * 6, 1, .75 + rnd.uniform(-.1, .3)), size, many, 40 + i, .85, .135)
    for k in (1, -1):                                                                            # épaules
        for j, (y, z, size) in enumerate(((.81, -.35, .160), (.735, -.30, .110), (.765, -.42, .10))):
            q = trunk.cast((k * .6, y, z), (-k, 0, 0))
            R.grappe(bag, 'lueur_glace', trunk, q, (k * .60, .75, .75), size, 6, 60 + j + (7 if k > 0 else 0), .9, .135)
    for i, y in enumerate((.60, .50, .41)):                                                       # queue
        q = trunk.cast((0, y, 1.2), (0, 0, -1))
        R.grappe(bag, 'lueur_glace', trunk, q, (0, -.55, .8), .070, 4, 90 + i, .8, .14)
    b.bag('corps', bag, angle=20)
    bag = L.Kitbag()
    for i, (y, f) in enumerate(((.050, -.050), (.030, -.085), (-.010, -.120))):                    # nuque
        q = hd.at(0, y, f)
        top = head.top(0, q[2])
        R.grappe(bag, 'lueur_glace', head, top, (0, 1, .7), .085, 4, 110 + i, .8, .16)
    for i in range(9):                                                                           # glaçons de la barbe
        x = (i - 4) * .0058
        q = 0.165 - .075 * (abs(i - 4) / 4) - rnd.uniform(0, .02)
        p0 = hd.at(*low(x * (1 + (0.165 - q) * 3), -.064, q))
        R.cristal(bag, 'lueur_glace', p0, (0, -1, .1), .0045, rnd.uniform(.022, .052), 130 + i, 5, .8, .35)
    b.bag('tete', bag, angle=20)
    b.lamp('corps', trunk.top(0, -.30) + np.array([0, .16, .05]), (.45, .85, 1.0), 1.0, 2.0)
    b.lamp('tete', hd.at(0, -.20, .16), (.45, .85, 1.0), .30, 1.0)


MODELS = {
    '30.1': dict(colors=GRIS, palette=GREYS, notch=-1, scars=([(-.004, .024, .150), (-.020, .012, .134), (-.036, -.014, .112)], [(-.002, .030, .122), (-.024, .018, .104), (-.044, -.012, .084)], [(-.046, .046, .078), (-.052, .010, .066), (-.056, -.026, .052)])),
    '30.2': dict(colors=NOIR, palette=BLACKS, at=(0, .945, -.655), pitch=-.02, jaw=.44, ears=(1.0, 1.0), stand=.30, ruff=1.15, bulk=1.05, locks=1.0, slant=.32,
                 eye=((226, 104, 18), (128, 22, 4)), eye_dim=.9, open=.56, pupil=(.22, .30), nose=(26, 24, 27), ear_in=(58, 44, 42), ear_hair=(60, 54, 52), claw=(60, 54, 50), after=enchaine),
    '30.3': dict(colors=NEIGE, palette=SNOWS, coat=robe_givre, jaw=.26, ruff=1.25, hair=1.08, at=(0, .990, -.630), ears=(.25, .25), slant=.26,
                 eye=((104, 186, 214), (22, 84, 132)), eye_dim=.9, open=.62, pupil=(.22, .24), nose=(44, 52, 66), rim=(28, 34, 46), ear_in=(74, 84, 100), ear_hair=(140, 152, 162), claw=(120, 140, 156), after=givre),
}


if __name__ == '__main__':
    loup(sys.argv[2], MODELS[sys.argv[3]]).finish()
