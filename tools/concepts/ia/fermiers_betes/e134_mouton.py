"""134, le mouton : trois propositions pour remplacer la maille faite par le jeu (src/view/sheep_mesh.gd).
134.1 la brebis des landes, 134.2 la laine d'or, 134.3 le bélier des grèves.
Les huit pièces, les articulations et la taille sont celles du jeu (animal_view.gd, « sheep »).

python e134_mouton.py <dossier> [1|2|3] [brouillon]
"""
import math
import random

import numpy as np

import commun as C
from commun import At, F, K, L, M, R, T, band, near, pelage, vol, wander
import sabots
import tetes

EYE, EYE_R, GAZE = (.0525, .0165, .0550), .0170, (.90, .05, .43)
BARE = (.020, .034)          # longueur du poil (m) : en dessous du premier, poil ras ; au-dessus du second, laine


# --- Sculpture ---------------------------------------------------------------------------------------------------------

def tronc(p):
    """Le corps sous la laine : un tonneau, la croupe carrée, la queue."""
    f = vol((-.42, .42), (.26, 1.08), (-.72, .80), .0060)
    b = p.get('bulk', 1.0)
    zs = [(-.500, .660), (-.400, .665), (-.200, .655), (0, .650), (.200, .655), (.360, .665), (.490, .670)]
    f.loft([(0, y, z) for z, y in zs], np.array([.120, .195, .238, .250, .244, .222, .120]) * b,
           np.array([.150, .195, .208, .205, .208, .205, .135]), np.array([.150, .195, .200, .210, .205, .180, .115]) * b, .02, 44)
    f.ell((.110, .650, -.350), (.105, .170, .120), .06, both=True)                            # épaules
    f.ell((.115, .670, .345), (.105, .165, .130), .06, both=True)                             # croupe
    f.ell((0, .600, -.480), (.110, .150, .090), .06)                                          # poitrail
    f.path(p.get('tail', TAIL), p.get('tail_r', [.040, .042, .036, .018]), .03, 24)
    return f


TAIL = [(0, .800, .460), (0, .770, .555), (0, .660, .590), (0, .540, .575)]


def oreille(side, p):
    """(pied, ligne du pied à la pointe, sens de l'ouverture), repère de la tête."""
    droop = p.get('droop', .3)
    foot = np.array([.054 * side, .026, -.020])
    tip = foot + np.array([.128 * side, .018 - .075 * droop, -.012 + .030 * droop]) * p.get('ear', 1.0)
    P = [foot, foot * .66 + tip * .34 + [0, .010, .004], foot * .30 + tip * .70 + [0, .007, .004], tip]
    return foot, P, L.unit([.16 * side, -.30 - .3 * droop, 1.0])


def tete(p):
    """Cou et tête au chanfrein bombé ; rend le volume, son repère et la ligne des lèvres."""
    s = p.get('head', 1.0)
    f = vol((-.26, .26), (.62, 1.14), (-.95, -.30), .0040)
    hd = At.Tete(f, p.get('at', (0, .936, -.630)), p.get('pitch', -.34), s)
    n = p.get('neck', 1.0)
    f.loft([hd.at(0, -.012, -.030), (0, .905, -.570), (0, .830, -.490), (0, .740, -.390)], np.array([.066, .088, .125, .130]) * n,
           np.array([.066, .080, .108, .110]) * n, np.array([.078, .108, .150, .130]) * n, .03, 34, up=(0, .7, -.7))
    hd.ell((0, .006, -.010), (.0590, .0600, .078), .02)
    hd.ell((0, .030, .045), (.0490, .0330, .062), .02)
    hd.ell((.0350, -.0340, .022), (.0285, .0540, .064), .02, both=True)                       # joues
    w = p.get('snout', 1.0)
    hd.loft([(0, .000, .060), (0, -.010, .120), (0, -.025, .180), (0, -.034, .230)], np.array([.0500, .0420, .0370, .0345]) * w, [.0420, .0380, .0335, .0270], [.0460, .0390, .0345, .0300], .016, 30)
    r = p.get('roman', 1.0)
    hd.path([(0, .032, .060), (0, .026 * r, .115), (0, .010 * r, .170), (0, -.012, .220)], [.0200, .0210, .0200, .0165], .014)
    hd.ell((.0430, .0370, .0500), (.0210, .0120 * p.get('brow', 1.0), .0290), .012, (.10, .20, -.20), both=True)   # arcades
    hd.loft([(0, -.0600, .040), (0, -.0650, .110), (0, -.0660, .175), (0, -.0640, .222)], [.0350, .0290, .0250, .0215], [.018, .016, .014, .012], [.0260, .0205, .0175, .0145], .010, 20)
    hd.ell((0, -.0330, .2380), (.0325, .0290, .0170), .008)                                   # mufle
    hd.ell((.0190, -.0215, .2420), (.0125, .0105, .0125), .006, both=True)                    # ailes du nez
    hd.stroke([(.0062, -.0380, .2560), (.0108, -.0300, .2580), (.0185, -.0215, .2560), (.0262, -.0185, .2480), (.0300, -.0205, .2400)], .0052, .0075, .0016, .5, 18, both=True)
    hd.stroke([(0, -.0350, .2570), (0, -.0470, .2570), (0, -.0580, .2520)], .0028, .0036, 0, .2, 10)
    lips = [f.line(hd.pts([(k * x, y, q) for x, y, q in ((0, -.0575, .2540), (.0165, -.0580, .2460), (.0290, -.0600, .2140), (.0335, -.0585, .1700), (.0370, -.0510, .1280), (.0400, -.0450, .1080))]), 28) for k in (-1, 1)]
    for q in lips:
        f.stroke(q, .0050, .0062, .0018, .6)
    hd.stroke([(.0470, -.0020, .0870), (.0405, -.0110, .1100), (.0360, -.0160, .1280)], .0050, .0030, .0010, .7, 12, both=True)
    hd.stroke([(.0400, .0180, .0920), (.0360, .0050, .1500), (.0330, -.0080, .2000)], .0100, .0022, 0, .6, 14, both=True)
    for side in (1, -1):
        foot, P, out = oreille(side, p)
        e = p.get('ear_wide', 1.0)
        hd.loft(P, np.array([.0170, .0300, .0250, .0060]) * e, [.0110, .0098, .0086, .0062], [.0125, .0108, .0092, .0062], .010, 24, up=out)
        hd.loft([foot * .88 + P[3] * .12 + out * .0110, P[1] + out * .0112, P[2] + out * .0095, foot * .14 + P[3] * .86 + out * .0060], np.array([.0085, .0210, .0165, .0040]) * e, [.016, .013, .010, .005], [.0070, .0078, .0058, .0020], .003, 24, 'cut', up=out)
        if p.get('notch', 0) == side:                                                         # marque du berger : une encoche
            hd.ell(foot * .34 + P[3] * .66 + np.array([0, .027, 0]), (.0085, .0170, .03), .002, (0, 0, .35 * side), 'cut')
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.16, p.get('open', .96), p.get('slant', .10), .0046, .012, brow=1.0)
    return f, hd, lips


def patte(b, front, p):
    """Haut, bas et pied fourchu, symétriques en travers (repère de la bête, côté +x)."""
    n = 'avant' if front else 'arriere'
    hip, sole = b.joint(n), b.joint(n + '_pied')
    x, z, fwd, w, g = hip[0], sole[2], (0, 0, -1), p.get('bone', 1.0), p.get('thigh', 1.0)
    if front:
        up = vol((x - .12, x + .12), (.14, .64), (-.52, -.22), .0044)
        up.ell((x, .470, -.345), (.062 * g, .105, .080 * g), .03)
        up.loft([(x, .480, -.345), (x, .390, -.356), (x, .300, -.372), (x, .232, -.386), (x, .214, -.387)], np.array([.054, .047, .034, .0250 * w, .0190 * w]) * [g, g, g, 1, 1],
                np.array([.060, .050, .037, .0262 * w, .0200 * w]) * [g, g, g, 1, 1], np.array([.070, .056, .037, .0245 * w, .0190 * w]) * [g, g, g, 1, 1], .02, 32, up=fwd)
        low = vol((x - .07, x + .07), (-.01, .30), (-.46, -.28), .0032)
        low.loft([(x, .262, -.387), (x, .224, -.388), (x, .175, -.378), (x, .110, -.364), (x, .064, -.354), (x, .040, -.349)], np.array([.0230, .0280, .0200, .0172, .0215, .0200]) * w,
                 np.array([.0245, .0300, .0212, .0178, .0215, .0200]) * w, np.array([.0235, .0275, .0215, .0190, .0245, .0215]) * w, .012, 36, up=fwd)
        low.path([(x, .195, -.360), (x, .120, -.344), (x, .070, -.332)], np.array([.0095, .0085, .0110]) * w, .010)
    else:
        up = vol((x - .13, x + .13), (.14, .66), (.20, .56), .0046)
        up.ell((x, .475, .345), (.066 * g, .118, .108 * g), .03, (-.16, 0, 0))
        up.loft([(x, .470, .340), (x, .385, .345), (x, .315, .385), (x, .266, .425), (x, .240, .439), (x, .222, .441)], np.array([.056, .050, .037, .0262 * w, .0232 * w, .0180 * w]) * [g, g, g, 1, 1, 1],
                np.array([.090, .070, .044, .0280 * w, .0240 * w, .0185 * w]) * [g, g, g, 1, 1, 1], np.array([.095, .074, .048, .0290 * w, .0250 * w, .0190 * w]) * [g, g, g, 1, 1, 1], .02, 32, up=fwd)
        up.path([(x, .350, .420), (x, .290, .460), (x, .240, .474)], np.array([.0160, .0120, .0135]) * w, .018)          # corde du jarret
        low = vol((x - .07, x + .07), (-.01, .32), (.26, .52), .0034)
        low.loft([(x, .268, .446), (x, .232, .442), (x, .185, .421), (x, .115, .388), (x, .064, .361), (x, .040, .350)], np.array([.0225, .0265, .0200, .0175, .0215, .0200]) * w,
                 np.array([.0235, .0275, .0215, .0182, .0215, .0200]) * w, np.array([.0260, .0330, .0240, .0200, .0245, .0215]) * w, .012, 36, up=fwd)
        low.ell((x, .245, .474), (.0150 * w, .025, .0150 * w), .012)
        low.path([(x, .205, .452), (x, .130, .410), (x, .076, .384)], np.array([.0105, .0090, .0115]) * w, .010)
    h = p.get('hoof', 1.0)
    foot = sabots.onglons(x, z, .0250 * h, .066 * h, .040, .10, .0210 * w, .044, .056, .0026, -.010 if front else .012)
    return up, low, foot


# --- Laine et poil ras --------------------------------------------------------------------------------------------------

def sens(b, hd, p):
    """Lignes de la laine : elle tombe du dos vers le ventre ; k : longueur de la toison (m)."""
    g, at, x = pelage.Reperes(), hd.pts, b.x
    k, face, top = p.get('fleece', .085), p.get('face', .0085), p.get('topknot', .045)
    legs, thigh = p.get('leg_hair', .010), p.get('breeches', .055)
    sweep = p.get('sweep', .35)                                                               # part du sens vers l'arrière
    g.ligne(at([(0, -.018, .240), (0, .006, .180), (0, .030, .110)]), [face * .7, face, face * 1.15], .050)
    g.ligne(at([(0, .058, .046), (0, .066, .012), (0, .062, -.030)]), [top * .55, top, top], .040)
    g.ligne(at([(.026, -.036, .230), (.038, -.030, .150), (.052, -.020, .085)]), [face * .7, face, face * 1.1], .045)
    g.ligne(at([(.050, .010, .030), (.060, -.010, -.004)]), [face * 1.5, face * 2.0], .032)
    g.ligne(at([(.034, .046, .078), (.050, .046, .056), (.062, .034, .030)]), [face, face, face * 1.3], .022)              # le sourcil reste ras : l'œil se voit
    g.ligne(at([(.056, -.040, .015), (.064, -.060, -.030)]), [face * 1.8, p.get('cheek', .040)], .040, lean=(.2, -.3, 0))
    g.ligne(at([(0, -.074, .210), (0, -.080, .120), (0, -.090, .040)]), [face * .9, face * 1.2, p.get('beard', face * 2.0)], .040)
    foot, P, _ = oreille(1, p)
    g.ligne(at([foot, P[1], P[2], P[3]]), [.012, .010, .009, .010], .034)
    for y, out, ln in ((.965, .050, 1.0), (.900, .115, 1.05), (.820, .120, 1.05)):             # le cou : la laine retombe
        g.ligne([(out * .5, y + .02, -.560), (out * 1.15, y - .055, -.535), (out * 1.15, y - .150, -.520)], [k * .8 * ln, k * .95 * ln, k * ln], .075)
    g.ligne([(0, .960, -.560), (0, .930, -.480), (0, .900, -.390)], [k * .75, k * .85, k * .85], .070)
    a = hd.at(0, -.095, -.015)
    g.ligne([a, (0, .770, -.600), (0, .650, -.585), (0, .520, -.520)], [k * .75, k * 1.05, k * 1.10, k], .085)
    for z in (-.42, -.21, 0, .21, .40):                                                        # du dos au ventre
        back = np.array([0, 0, .055 * sweep / .35])
        line = np.array([(.030, .872, z), (.150, .835, z), (.252, .720, z), (.268, .610, z), (.215, .490, z), (.110, .438, z)]) + back * np.arange(6)[:, None] * .8
        g.ligne(line, np.array([.72, .85, 1.0, 1.08, 1.12, 1.0]) * k, .110)
    if p.get('parting'):                                                                       # la raie : la laine tombe des deux côtés
        for z in (-.46, -.32, -.10, .10, .30, .44):
            g.ligne([(.004, .880, z), (.060, .872, z + .004), (.150, .838, z + .010)], np.array([.80, .85, .95]) * k, .080)
    else:
        g.ligne([(0, .875, -.36), (0, .872, 0), (0, .872, .30), (0, .845, .470)], np.array([.75, .72, .72, .75]) * k, .055)
    g.ligne([(0, .438, -.30), (0, .432, 0), (0, .455, .28)], np.array([.85, .85, .7]) * k, .080, lean=(0, -.8, 0))
    g.ligne([(.10, .800, .470), (.15, .690, .500), (.14, .560, .480), (.12, .470, .440)], np.array([.8, .95, 1.0, .95]) * k, .085, lean=(0, 0, .25))
    line = np.asarray(p.get('tail', TAIL), float)
    g.ligne(line + [0, 0, .03], np.array([.55, .75, .85, .8]) * p.get('tail_hair', k), .055)
    g.ligne([(x, .56, -.345), (x, .44, -.350), (x, .34, -.365)], [k * .8, thigh, thigh * .55], .060, lean=(0, 0, .20))
    g.ligne([(x, .27, -.378), (x, .20, -.385), (x, .11, -.364), (x, .04, -.350)], [legs * 1.25, legs, legs, legs * 1.15], .050)
    g.ligne([(x, .58, .350), (x, .46, .365), (x, .36, .385)], [k * .8, thigh * 1.05, thigh * .60], .066, lean=(0, 0, .25))
    g.ligne([(x, .29, .430), (x, .22, .440), (x, .11, .388), (x, .04, .350)], [legs * 1.3, legs, legs, legs * 1.15], .050)
    return g


def robe(hd, C_):
    """Couleurs : la longueur du poil dit seule où est la laine et où est la peau rase."""
    def coat(q):
        P = wander(q.P, 11, .022, 3)
        H = hd.inv(P)
        y, z = P[:, 1], P[:, 2]
        wool = L.step(*BARE, q.h)
        head = L.step(-.075, -.035, H[:, 2]) * L.step(-.140, -.105, H[:, 1])
        c = np.full((len(P), 3), C_['wool'], F)
        c = L.mix(c, C_['back'], L.step(.70, .90, y + .06 * L.fbm(P, 6, 2, 8)))
        c = L.mix(c, C_['belly'], L.step(.50, .32, y + .06 * L.fbm(P, 7, 2, 9)) * .85)
        c = L.mix(c, C_['patch'], L.step(.10, .34, L.fbm(P, 4.5, 3, C_.get('seed', 5))) * C_.get('patches', .5))
        tips = L.step(.45, 1.0, q.s1) * (1 - .5 * head)
        c = L.mix(c, C_['tips'], tips * C_.get('bleach', .5))
        skin = np.full((len(P), 3), C_['leg'], F)
        skin = L.mix(skin, C_['shin'], L.step(.16, .05, y))
        face = np.full((len(P), 3), C_['skull'], F)
        face = L.mix(face, C_['bridge'], near(H, (0, .020, .130), (.030, .036, .115), .55) * C_.get('blaze', .8))
        face = L.mix(face, C_['cheek'], near(H, (.045, -.030, .060), (.030, .040, .070), .7, True) * .8)
        face = L.mix(face, C_['muzzle'], L.step(.186, .226, H[:, 2]))
        face = L.mix(face, C_['chin'], L.step(-.046, -.060, H[:, 1]) * L.step(.04, .10, H[:, 2]))
        d = np.linalg.norm((np.stack([np.abs(H[:, 0]), H[:, 1], H[:, 2]], 1) - np.array(EYE, F)) / np.array([.034, .026, .034], F), axis=1)
        face = L.mix(face, C_['ring'], L.step(1.0, .66, d) * .85)
        ear = L.step(.066, .082, np.abs(H[:, 0])) * L.step(-.05, -.02, H[:, 1])
        face = L.mix(face, C_['ear'], ear)
        skin = L.mix(skin, face, np.maximum(head, ear * L.step(.75, .85, y)))
        c = L.mix(skin, c, wool)
        if 'mark' in C_:                                                                       # la marque du troupeau, à l'ocre
            (mx, my, mz), (rx, ry, rz), tone = C_['mark']
            m = near(P, (mx, my, mz), (rx, ry, rz), .35) * wool * (.55 + .45 * L.step(.2, .7, q.r1))
            c = L.mix(c, tone, m * .85)
        return c * (1 + .14 * (q.q - .5))[:, None]
    return coat


def naseaux(p):
    """Le nez du mouton : pas de truffe ronde, deux naseaux en virgule et le sillon de la lèvre, sur un petit cuir."""
    comma = np.array([(.0062, -.0385, .2560), (.0108, -.0300, .2580), (.0185, -.0215, .2560), (.0262, -.0185, .2480), (.0300, -.0205, .2400)], F)
    groove = np.array([(0, -.0350, .2570), (0, -.0470, .2570), (0, -.0580, .2520)], F)
    pad, dark = np.array(p.get('nose', (60, 48, 46)), F), np.array(p.get('rim', (26, 21, 20)), F)

    def more(t, c, h, H):
        i = np.nonzero(H[:, 2] > .205)[0]
        if len(i):
            q = np.stack([np.abs(H[i, 0]), H[i, 1], H[i, 2]], 1).astype(F)
            d, _ = L.seg_dist(q, comma)
            g, _ = L.seg_dist(q, groove)
            e1, e2, _ = L.cells(t.P[i], 460, 3)
            grain = L.step(.05, .30, e2 - e1)
            skin = L.mix(pad * .75, pad * 1.25, grain * .6 + .4 * L.step(-.4, .8, t.N[i] @ np.array([0, 1, 0], F)))
            m = np.maximum(L.step(.0125, .0060, d + .002 * L.fbm(t.P[i], 120, 2, 4)), L.step(.0085, .0035, g)) * L.step(.232, .244, H[i, 2])
            c[i] = L.mix(c[i], skin, m)
            c[i] = L.mix(c[i], dark * .8, L.step(.0044, .0018, d))
            c[i] = L.mix(c[i], dark, L.step(.0026, .0008, g) * .8)
        extra = p.get('skin')
        return extra(t, c, h, H) if extra else (c, h)
    return more


TRIS = {'corps': 6400, 'tete': 7200, 'avant': 760, 'avant_bas': 620, 'avant_pied': 860, 'arriere': 860, 'arriere_bas': 620, 'arriere_pied': 860}
IRIS = dict(pupil=(.66, .19), wide=1.20, white=(38, 28, 24), spark=(.55, .22, .17))


def mouton(folder, name, p):
    b = C.quadrupede(folder, name, 'sheep')
    fields = {'corps': tronc(p)}
    fields['tete'], hd, lips = tete(p)
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'] = patte(b, front, p)
    At.attacher(b, fields, .045, .06)
    if 'before' in p:
        p['before'](b, fields, hd, p)
    guide, coat = sens(b, hd, p), robe(hd, p['colors'])
    b.swatches['poil'] = At.Meches(p['palette'], seed=5, strands=p.get('strands', 9))
    ears = []
    for k in (1, -1):
        foot, P, out = oreille(k, p)
        ears.append((foot, P[3], out, .0235 * p.get('ear_wide', 1.0)))
    skin = {'tete': tetes.peau(fields['tete'], hd, eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, lips=lips, ears=ears,
                               tears=[[(k * .0480, .0030, .0800), (k * .0420, -.0050, .0980)] for k in (1, -1)] if p.get('tears', True) else (), rim=p.get('rim', (26, 21, 20)), bare=p.get('nose', (60, 48, 46)),
                               ear_in=p.get('ear_in', (120, 92, 82)), ear_hair=p.get('ear_hair', (128, 116, 100)), grain=520, lid=1.36, more=naseaux(p))}
    horn = p.get('hoof_paint', ((30, 26, 24), (74, 64, 54)))
    for n, slope, z0 in (('avant', .25, -.342), ('arriere', .25, .342)):
        skin[n + '_pied'] = sabots.corne_sabot(.030, *horn, slope=slope, z0=z0)
    dense = {'tete': lambda q: 1.0 + .75 * L.step(-.05, .02, hd.inv(q)[:, 2]), 'corps': .92}
    thin = {'tete': lambda q: 1 - .50 * L.step(.10, .16, hd.inv(q)[:, 2])}
    if 'curls' in p:
        dressed = C.friser(b, fields, guide, coat, TRIS, p['curls'], BARE, smooth=('avant_bas', 'arriere_bas', 'avant_pied', 'arriere_pied'), skin=skin, dense=dense, thin=thin, dome=p.get('dome', .55), turns=p.get('turns', 1.5), swirl=p.get('swirl', .40), fine=p.get('fine', 1.0))
    else:
        dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .13), skin=skin, dense=dense, thin=thin, strand=p.get('strand', .0016),
                              big=dict(wide=p.get('lock', .34), space=.28, messy=.24, **p.get('big', {})), small=dict(wide=.13, space=.13, bend=.9))
    At.yeux(b, hd, EYE, EYE_R, GAZE, At.iris(*p.get('eye', ((150, 104, 40), (84, 52, 22))), **{**IRIS, 'dim': p.get('eye_dim', .9)}), mat='oeil')
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    cut.mask = p.get('mask')
    p['mane'](b, cut, hd, p, dressed, guide, coat)
    p['after'](b, dressed, hd, p, cut)
    b.finish(1024 if C.DRAFT else 2048)
    poses = {}
    C.fiche(b, p['titre'], p['texte'], poses, element=CHOIX['element'], tete=[float(v) for v in hd.at(0, 0, .09)] + [.21])
    return b


# --- Parures communes ------------------------------------------------------------------------------------------------------

def tour_de_cou(b, dressed, y=.868, z=-.545, lift=.004, n=44, tilt=(0, .70, -.71)):
    """Le tour du cou, sur la laine : points et sens vers le dehors ; le premier est sous la gorge."""
    P, out = R.tour([dressed['tete'][1]], (0, y, z), tilt, (0, -.71, -.70), n, lift, reach=.40, smooth=5)
    return P, out, L.unit(np.asarray(tilt, float))


def hors_du_collier(P, wide=.030, drop=.10):
    """Pas de mèche plantée sous un collier, ni devant ce qui y pend."""
    from scipy.spatial import cKDTree
    front = [P[0] + np.array([x, -y, 0]) for x in (-.022, 0, .022) for y in np.linspace(.02, drop, 5)]
    ring, bell = cKDTree(P), cKDTree(front)
    return lambda q: (L.step(wide * .55, wide, ring.query(q)[0]) * L.step(.030, .042, bell.query(q)[0])).astype(F)


# --- 134.1 : la brebis des landes ---------------------------------------------------------------------------------------------

LANDE = dict(wool=(78, 71, 62), back=(94, 87, 77), belly=(66, 59, 51), patch=(56, 49, 43), patches=.60, tips=(116, 107, 92), bleach=.40, leg=(36, 31, 28), shin=(46, 37, 30), skull=(33, 28, 27), bridge=(48, 40, 36), blaze=.6,
             cheek=(42, 36, 33), muzzle=(62, 54, 49), chin=(66, 58, 52), ring=(56, 47, 42), ear=(40, 33, 31), mark=((.14, .88, .30), (.16, .13, .15), (104, 44, 26)))
LANDES = At.Palette.of((40, 34, 30), (56, 49, 42), (72, 65, 56), (88, 81, 71), (106, 98, 86), (126, 118, 104), (106, 50, 32), root=.60)


def longues_meches(b, cut, hd, p, dressed, guide, coat):
    """De longues mèches qui ondulent et pendent, en rangs, des deux côtés de la raie."""
    both_ = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    wool = lambda q: L.step(.030, .050, guide(q)[1])
    side = lambda q, n: L.step(.25, .55, np.abs(n[:, 0]) + .5 * np.abs(n[:, 2]))
    how = dict(wide=.185, segs=5, wave=.27, turns=1.45, thick=.44, blunt=.24, spread=.22, jitter=.12)
    lock = lambda *a, **k: C.onduler(cut, *a, **{**how, **k})
    lock('corps', .043, lambda q, n: L.step(.62, .80, q[:, 1]) * L.step(.20, .45, n[:, 1]) * wool(q), long=1.30, lift=.07, sag=.05)
    lock('corps', .041, lambda q, n: side(q, n) * band(q[:, 1], .55, .82, .03) * wool(q), long=1.45, lift=.06, sag=.25)
    lock('corps', .036, lambda q, n: side(q, n) * band(q[:, 1], .41, .57, .02) * wool(q), long=1.75, lift=.05, sag=.85, closed=True)
    lock('corps', .046, lambda q, n: L.step(-.50, -.8, n[:, 1]) * wool(q), long=1.15, lift=.18, sag=1.0, closed=True, segs=4)
    lock('corps', .036, lambda q, n: L.step(-.2, -.6, n[:, 2]) * L.step(-.40, -.48, q[:, 2]) * band(q[:, 1], .46, .84, .03), long=1.55, lift=.07, sag=.7, closed=True)
    lock('corps', .024, lambda q, n: L.step(.50, .53, q[:, 2]), long=1.30, lift=.10, sag=.8, closed=True, segs=5)
    lock('tete', .033, lambda q, n: wool(q) * L.step(-.03, -.07, hd.inv(q)[:, 2]), long=1.35, lift=.07, sag=.35, field=both_, segs=5)
    lock('tete', .0125, lambda q, n: near(hd.inv(q), (0, .062, .012), (.050, .030, .055), .5), long=1.45, wide=.18, lift=.20, sag=.45, segs=5, closed=True)
    lock('tete', .017, lambda q, n: near(hd.inv(q), (.060, -.055, -.030), (.030, .055, .045), .5, True), long=1.30, wide=.19, lift=.16, sag=.8, segs=4, closed=True)
    for n in ('avant', 'arriere'):
        lock(n, .027, lambda q, m: L.step(.31, .35, q[:, 1]) * L.step(.62, .57, q[:, 1]), long=1.9, wide=.27, lift=.10, sag=.5, segs=5, thick=.55, clear=.004)
        lock(n + '_bas', .011, lambda q, m: L.step(.036, .044, q[:, 1]) * L.step(.080, .064, q[:, 1]) * L.step(-.2, .3, m[:, 2]), long=3.4, wide=.22, lift=.12, sag=.7, segs=3, closed=True)


def lande(b, dressed, hd, p, cut):
    """Cloche de fer forgé à la corde, bardanes, brins de bruyère, deux petites cornes."""
    rnd = random.Random(4)
    b.swatches['corde'] = R.corde((60, 46, 30), (130, 106, 72), 3)
    b.swatches['metal_cloche'] = T.Swatch(C.metal(*C.FER, 6), .20, .30, 1.4, wrap=True, lie='across')
    b.swatches['metal_battant'] = T.Swatch(C.metal((34, 31, 30), (70, 64, 58), amount=.4), .10, .05, 1.0, wrap=True, lie='across')
    b.swatches['bois'] = T.Swatch(lambda t: M.timber(t, (66, 46, 30), (118, 88, 58), 3, axis=0), .12, .07, 1.3, wrap=True, lie='across')
    P, out, ax = p['_collar']
    bag = L.Kitbag()
    for turn, (dy, r) in enumerate(((-.008, .0068), (.007, .0062))):
        line = P + out * .0045 + ax * dy + ax * (.003 * np.sin(np.arange(len(P)) * .9 + turn * 2))[:, None]
        K.closed_tube(bag, 'corde', line, r, 6, ax, ref=K.CORD)
    low = P[0] + out[0] * .008
    knot = low + np.array([0, -.004, -.004])
    for a in (0, 1.1, 2.2):                                                                    # le nœud
        u, w = L.unit(np.cross(out[0], ax)), ax
        ring = [knot + (u * math.cos(t) + (w * math.cos(a) + out[0] * math.sin(a)) * math.sin(t)) * .0125 for t in np.arange(10) / 10 * math.tau]
        K.closed_tube(bag, 'corde', ring, .0058, 5, out[0], ref=K.CORD)
    for dx, ln in ((-.014, .050), (.016, .038)):
        K.rope(bag, 'corde', [knot, knot + np.array([dx, -.020, -.006]), knot + np.array([dx * 1.5, -ln, -.002])], [.0052, .0050, .0036], sides=5)
    top = knot + np.array([0, -.030, -.002])
    K.rope(bag, 'corde', [knot + np.array([.004, 0, 0]), top + np.array([0, .006, 0])], .0040, sides=5)
    # la cloche : une tôle pliée et rivetée, plus large en bas, un peu cabossée
    d, u, w = np.array([0, -1.0, -.04]), np.array([1.0, 0, 0]), np.array([0, -.04, 1.0])
    prof = [(-.004, .010, .008), (0, .024, .015), (.012, .028, .018), (.050, .034, .023), (.076, .038, .027), (.078, .034, .023), (.040, .028, .018)]
    rows, a = [], np.arange(16) / 16 * math.tau
    for h, rx, rz in prof:
        sq = (np.abs(np.cos(a)) ** 4 + np.abs(np.sin(a)) ** 4) ** -.25
        dent = 1 + .035 * np.sin(a * 3 + h * 60)
        rows.append(top + d * h + ((np.cos(a) * sq * rx * dent)[:, None] * u + (np.sin(a) * sq * rz * dent)[:, None] * w))
    bag.grid('metal_cloche', np.array(rows), np.array([0, .008, .02, .058, .084, .09, .13]), np.linspace(0, .22, 17), closed=True)
    K.closed_tube(bag, 'metal_cloche', [top + np.array([math.cos(t) * .009, .006 + math.sin(t) * .011, 0]) for t in np.arange(10) / 10 * math.tau], .0026, 5, w)
    for s in (1, -1):                                                                          # la tôle rabattue, ses rivets
        for h in (.018, .040, .062):
            K.dome(bag, 'metal_battant', top + d * h + u * s * (.029 + h * .10), u * s, .0036, .5, 6)
    L.tube(bag, 'metal_battant', [top + d * .030, top + d * .080], [.0030, .0030], 5)
    K.ball(bag, 'metal_battant', top + d * .086, .0095, d, 5, 8)
    b.bag('tete', bag, angle=45)
    # deux petites cornes en croissant
    bag = L.Kitbag()
    b.swatches['corne_tete'] = T.Swatch(corne_annelee((44, 37, 31), (116, 100, 78), (78, 68, 56)), .14, .10, 1.5, unit=True)
    whole = [(.024, .046, -.010), (.044, .078, -.034), (.078, .086, -.070), (.112, .066, -.090), (.130, .030, -.084), (.132, -.004, -.060)]
    for k in (1, -1):
        line = np.array(L.spline([(x * k, y, z) for x, y, z in whole], 26))[:26 if k > 0 else 15]
        m = len(line)
        t = np.arange(m) / 25
        r = np.interp(t, [0, .10, .55, 1], [.0165, .0160, .0110, .0022]) * (1 - .10 * (np.abs(((t ** .72 * 9) % 1) - .5) * 2) ** 3 * (1 - t))
        L.tube(bag, 'corne_tete', hd.pts(line), r, 10, flat=1.22, up=(0, 1, 0), unit=True)
    b.bag('tete', bag, angle=60)
    # bardanes et brins de bruyère pris dans la laine
    b.swatches['bardane'] = T.Swatch(M.speckle_tile((74, 58, 36), (38, 28, 20), 3), .03, .03, 1.0, unit=True)
    b.swatches['bruyere'] = T.Swatch(M.leaf_tile((70, 34, 52), (128, 74, 98), (92, 60, 60), 4), .02, .01, 1.0, unit=True)
    b.swatches['tige'] = T.Swatch(M.flat_tile((58, 44, 28), (92, 76, 46), 5), .05, .01, 1.0, unit=True)
    bag, trunk = L.Kitbag(), dressed['corps'][0]
    for x, y, z in ((.27, .70, -.22), (.27, .55, .06), (-.27, .66, .10), (-.26, .52, -.26), (.20, .84, .34), (-.24, .60, .36)):
        q = trunk.cast((x * 2, y, z), (-math.copysign(1, x), 0, 0))
        if q is None:
            continue
        n = trunk.normal(q, .02)[0]
        c = q + n * .012
        K.ball(bag, 'bardane', c, .0085, n, 5, 8)
        for _ in range(22):
            v = L.unit(np.array([rnd.gauss(0, 1) for _ in range(3)]))
            L.tube(bag, 'bardane', [c + v * .006, c + v * .0150], [.0011, .0004], 3, unit=True)
    for x, z, a in ((.12, -.12, .5), (-.14, .18, 2.4)):
        q = trunk.top(x, z)
        n = trunk.normal(q, .02)[0]
        way = L.unit(np.array([math.cos(a), 0, math.sin(a)]))
        way = L.unit(way - n * (way @ n) + n * .12)
        foot = q + n * .010 - way * .03
        L.tube(bag, 'tige', [foot, foot + way * .05 + n * .012, foot + way * .105 + n * .008], [.0020, .0017, .0010], 5, unit=True)
        for j in range(26):
            t = .25 + .75 * j / 26
            v = L.unit(np.array([rnd.gauss(0, 1) for _ in range(3)]))
            v = L.unit(v - way * (v @ way) + way * .5)
            at = foot + way * .105 * t + n * (.012 * math.sin(t * 2.6))
            K.leaf(bag, 'bruyere', at, v, L.unit(np.cross(v, way)), .0115, .0062, .1, rnd, .1)
    b.bag('corps', bag, angle=50)


def corne_annelee(dark, light, ring, rings=9, seed=3):
    """Tuile d'une corne : S du pied à la pointe, anneaux de croissance serrés au pied, pointe usée et claire."""
    dark, light, ring = (np.asarray(k, F) for k in (dark, light, ring))

    def tile(u, v):
        g = v ** .72 * rings
        w = np.abs((g + .10 * L.gnoise(np.stack([u * 5, v * 9, u * 0], 1).astype(F), seed)) % 1 - .5) * 2
        s = L.fbm(np.stack([np.cos(u * math.tau) * 6, np.sin(u * math.tau) * 6, v * 2.0], 1).astype(F), 1.6, 3, seed)
        c = L.mix(dark, light, np.clip(.25 + .60 * v + .55 * s, 0, 1))
        c = L.mix(c, ring, .5 * L.step(.2, .9, w) * (1 - v))
        c = c * (1 - .52 * L.step(.70, 1.0, w) * (1.05 - v))[:, None]
        return L.mix(c, light * 1.08, L.step(.86, 1.0, v) * .7)
    return tile


# --- 134.2 : la laine d'or ------------------------------------------------------------------------------------------------------

OR = dict(wool=(158, 128, 82), back=(172, 144, 98), belly=(126, 98, 62), patch=(142, 108, 64), patches=.45, tips=(192, 166, 120), bleach=.35, leg=(152, 128, 100), shin=(140, 114, 88), skull=(168, 146, 118), bridge=(176, 156, 130), blaze=.6,
          cheek=(178, 158, 132), muzzle=(166, 132, 112), chin=(178, 158, 134), ring=(126, 98, 78), ear=(164, 136, 110))
ORS = At.Palette.of((98, 74, 44), (124, 96, 58), (146, 116, 74), (164, 136, 92), (182, 156, 110), (198, 176, 134), root=.66)


def boucles(b, cut, hd, p, dressed, guide, coat):
    """De petites mèches en crochet, posées sur les boucles : la silhouette frise."""
    wool = lambda q: L.step(.030, .045, guide(q)[1])
    how = dict(wide=.26, lift=.28, segs=4, thick=.42, spread=.35, jitter=1.3, closed=True)
    both_ = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    for bow in (1.7, -1.7):
        cut('corps', .050, lambda q, n: wool(q), long=.52, bow=bow, **how)
        cut('tete', .044, lambda q, n: wool(q) * L.step(-.03, -.07, hd.inv(q)[:, 2]), long=.52, bow=bow, field=both_, **how)
        cut('tete', .019, lambda q, n: near(hd.inv(q), (0, .064, .006), (.052, .032, .056), .45), long=.60, bow=bow, **{**how, 'lift': .5})
        for n in ('avant', 'arriere'):
            cut(n, .034, lambda q, m: L.step(.31, .35, q[:, 1]) * L.step(.50, .44, q[:, 1]) * wool(q), long=.60, bow=bow, **how)


def guilde(b, dressed, hd, p, cut):
    """Collier tissé rouge et or, cloche de laiton ouvragée, médaille d'émail, brin de fleurs à l'oreille."""
    rnd = random.Random(6)
    P, out, ax = p['_collar']
    red, dark, gold = np.array((104, 24, 20), F), np.array((52, 12, 12), F), np.array((156, 112, 44), F)

    def weave(t):                                                                              # galon : bords d'or, losanges
        v, s = t.V / .034, t.S / .034
        stitch = .5 + .5 * np.sin(t.S * 2100) * np.sin(t.V * 2100)
        c = np.tile(red, (len(t), 1)) * (.86 + .24 * stitch)[:, None]
        d = np.abs((s % 1) - .5) + np.abs(v) * 1.15
        c = L.mix(c, gold * (.80 + .35 * stitch)[:, None], L.step(.44, .41, d) * L.step(.25, .28, d))
        c = L.mix(c, gold * .95, L.step(.13, .10, d))
        c = L.mix(c, gold * (.75 + .45 * stitch)[:, None], L.step(.385, .40, np.abs(v)) * L.step(.485, .47, np.abs(v)))
        c = L.mix(c, dark, L.step(.485, .50, np.abs(v)))
        return c, (.0004 * stitch).astype(F)
    b.swatches['tissage'] = T.Swatch(C.bande(weave, .046), .034 * 20, .046, 1.8, wrap=True, lie='across')
    b.swatches['metal_laiton'] = T.Swatch(C.metal(*C.LAITON), .20, .30, 1.4, wrap=True, lie='across')

    def bell(u, v):                                                                            # laiton tourné : filets et frise de feuilles
        q = np.stack([np.cos(u * math.tau) * 3, np.sin(u * math.tau) * 3, v * 5], 1).astype(F)
        a = L.fbm(q, 1.4, 3, 5)
        c = L.mix((88, 58, 22), (190, 142, 66), np.clip(.52 + .45 * a, 0, 1))
        for h in (.16, .52, .60):
            c = c * (1 - .55 * np.exp(-((v - h) / .010) ** 2))[:, None]
        leaf = np.abs(((u * 9) % 1) - .5) * 2
        c = L.mix(c, (74, 48, 20), L.step(.10, .0, np.abs(leaf - .75 * np.sin(np.clip((v - .24) / .24, 0, 1) * math.pi))) * band(v, .24, .48, .01) * .8)
        return L.mix(c, (62, 70, 50), L.step(.25, .6, L.fbm(q, 2.2, 3, 9)) * .35)
    b.swatches['metal_cloche'] = T.Swatch(bell, .12, .20, 1.6, unit=True)

    def enamel(u, v):                                                                          # médaille : une gerbe d'or sur émail bleu
        a = u * math.tau
        x, y = v * np.sin(a), v * np.cos(a)
        c = L.mix((22, 40, 74), (40, 66, 106), np.clip(.5 + .5 * L.fbm(np.stack([x * 4, y * 4, x * 0], 1).astype(F), 1.2, 3, 4), 0, 1))
        ear = np.minimum.reduce([np.abs(x - k * (.10 + .30 * np.clip(y + .3, 0, 1) ** 1.3)) for k in (-1, -.5, 0, .5, 1)])
        c = L.mix(c, (188, 142, 60), L.step(.055, .035, ear) * band(y, -.55, .55, .02))
        c = L.mix(c, (188, 142, 60), L.step(.075, .055, np.abs(y + .18)) * L.step(.24, .20, np.abs(x)))
        return L.mix(c, (150, 106, 42), L.step(.80, .84, v))
    b.swatches['metal_email'] = T.Swatch(enamel, .05, .05, 2.0, unit=True)
    bag = L.Kitbag()
    R.cercle(bag, 'tissage', P, out, ax, .036, .0050, .35)
    low = P[0] + out[0] * .006
    hang = low + np.array([0, -.012, -.004])
    u = np.array([1.0, 0, 0])
    K.closed_tube(bag, 'metal_laiton', [low + (u * math.cos(a) * .020 + ax * math.sin(a) * .024) + out[0] * .002 for a in np.arange(16) / 16 * math.tau], .0030, 6, out[0])      # boucle
    K.closed_tube(bag, 'metal_laiton', [hang + np.array([0, math.cos(a) * .010, math.sin(a) * .010]) for a in np.arange(10) / 10 * math.tau], .0022, 5, u)
    top = hang + np.array([0, -.020, -.002])
    prof = [(0, .004), (.002, .014), (.010, .020), (.026, .0235), (.046, .0275), (.058, .0345), (.0625, .0375), (.0610, .0335), (.040, .024), (.010, .016)]
    d = np.array([0, -1.0, -.03])
    c, w = u, np.cross(d, u)
    a = np.arange(20) / 20 * math.tau
    grid = np.array([top + d * h + r * (np.cos(a)[:, None] * c + np.sin(a)[:, None] * w) for h, r in prof])
    bag.grid('metal_cloche', grid, np.array([0, .04, .16, .38, .62, .84, .92, .96, .98, 1.0]), np.linspace(0, 1, 21), closed=True)
    K.closed_tube(bag, 'metal_laiton', [top + np.array([math.cos(t) * .0075, .006 + math.sin(t) * .009, 0]) for t in np.arange(10) / 10 * math.tau], .0022, 5, w)
    L.tube(bag, 'metal_laiton', [top + d * .02, top + d * .064], [.0024, .0024], 5)
    K.ball(bag, 'metal_laiton', top + d * .067, .0085, d, 5, 8)
    for i, k in ((7, 1), (-7, -1)):                                                             # deux médailles de part et d'autre
        q, n = P[i] + out[i] * .008, out[i]
        up = L.unit(ax - n * (ax @ n))
        s = np.cross(up, n)
        t = np.arange(16) / 16 * math.tau
        ring = lambda r, h: q + n * h + r * (np.cos(t)[:, None] * up + np.sin(t)[:, None] * s)
        bag.grid('metal_email', np.array([ring(.0002, .0058), ring(.008, .0055), ring(.0118, .0045), ring(.0132, .0058), ring(.0150, .0040), ring(.0150, -.002)]), np.array([0, .55, .80, .86, .98, 1.0]), np.linspace(0, 1, 17), closed=True)
    b.bag('tete', bag, angle=45)
    # une couronne d'aubépine : feuilles, fleurs et baies
    b.swatches['petale'] = T.Swatch(M.leaf_tile((150, 126, 116), (196, 184, 168), (176, 146, 134), 3), .03, .03, 1.0, unit=True)
    b.swatches['coeur'] = T.Swatch(M.flat_tile((112, 78, 20), (170, 128, 44), 4), .01, .01, 1.0, unit=True)
    b.swatches['feuille'] = T.Swatch(M.leaf_tile((38, 56, 26), (82, 104, 46), (106, 122, 72), 6, teeth=5), .04, .02, 1.4, unit=True)
    b.swatches['baie'] = T.Swatch(M.flat_tile((96, 18, 16), (150, 40, 30), 7), .01, .01, 1.0, unit=True)
    bag, head = L.Kitbag(), dressed['tete'][0]
    ring, ups = [], []
    for a_ in np.arange(28) / 28 * math.tau:                                                    # posée sur la laine, devant les oreilles et derrière la nuque
        out_ = L.unit(np.array([math.cos(a_), .62 + .10 * math.sin(a_), math.sin(a_) * .95]))
        q = head.cast(hd.at(*(np.array([0, .034, -.004]) + out_ * .24)), -hd.way(*out_))
        if q is None:
            continue
        ring.append(q)
        ups.append(L.unit(head.normal(q, .02)[0] * .6 + hd.way(*out_) * .4))
    ring, ups, m = np.array(ring), np.array(ups), len(ring)
    ring = (np.roll(ring, 1, 0) + ring * 2 + np.roll(ring, -1, 0)) / 4
    for i in range(m):
        t = L.unit(ring[(i + 1) % m] - ring[i - 1])
        s_ = np.cross(t, ups[i])
        for k in (1, -1):
            v = L.unit(t * .85 + s_ * k * .75 + ups[i] * rnd.uniform(.05, .45))
            K.leaf(bag, 'feuille', ring[i] + ups[i] * .003, v, L.unit(ups[i] - v * (ups[i] @ v)), rnd.uniform(.026, .034), rnd.uniform(.013, .017), .25, rnd, .15)
        if i % 3 == 0:
            fleur(bag, ring[i] + ups[i] * .009, L.unit(ups[i] + s_ * rnd.uniform(-.4, .4)), rnd.uniform(.0155, .0205), rnd)
        elif i % 3 == 1:
            for k in (1, -1):
                K.ball(bag, 'baie', ring[i] + ups[i] * .008 + s_ * k * .006, .0042, ups[i], 4, 6)
    b.bag('tete', bag, angle=50)


def fleur(bag, at, up, size, rnd, petals=5):
    n = L.unit(up)
    u = L.unit(np.cross(n, [.3, .2, .9]))
    w = np.cross(n, u)
    turn = rnd.uniform(0, 6)
    for j in range(petals):
        a = turn + j * math.tau / petals
        d = u * math.cos(a) + w * math.sin(a)
        R.grande_plume(bag, 'petale', np.asarray(at) + d * size * .08, L.unit(d + n * .35), L.unit(n - d * .35), size * .62, size * .60, -.18, 0, -.18, 5, .95, .02)
    K.ball(bag, 'coeur', np.asarray(at) + n * size * .10, size * .16, n, rows=4, sides=7)


# --- 134.3 : le bélier des grèves ----------------------------------------------------------------------------------------------------

GREVE = dict(wool=(60, 45, 37), back=(72, 54, 43), belly=(48, 37, 32), patch=(44, 34, 30), patches=.5, tips=(134, 102, 68), bleach=.80, leg=(34, 28, 26), shin=(128, 116, 98), skull=(34, 28, 26), bridge=(152, 140, 120), blaze=.95,
             cheek=(38, 31, 29), muzzle=(146, 134, 116), chin=(140, 128, 110), ring=(44, 35, 32), ear=(38, 30, 28))
GREVES = At.Palette.of((32, 26, 24), (48, 37, 32), (66, 50, 40), (88, 66, 48), (112, 84, 58), (138, 108, 74), root=.58)


def meches_salees(b, cut, hd, p, dressed, guide, coat):
    """Mèches en pointe, blanchies au bout par le sel et le soleil."""
    both_ = At.reunir(dressed['tete'][0], dressed['corps'][0], .020)
    wool = lambda q: L.step(.030, .045, guide(q)[1])
    how = dict(wide=.205, segs=4, wave=.24, turns=1.2, thick=.44, blunt=.16, spread=.30, jitter=.22, hook=.5)
    lock = lambda *a, **k: C.onduler(cut, *a, **{**how, **k})
    lock('corps', .034, lambda q, n: L.step(-.35, 0, n[:, 1]) * wool(q), long=1.30, lift=.14, sag=.12)
    lock('corps', .032, lambda q, n: L.step(-.2, -.6, n[:, 1]) * wool(q), long=1.30, lift=.18, sag=.8, closed=True)
    lock('corps', .027, lambda q, n: L.step(-.2, -.6, n[:, 2]) * L.step(-.40, -.48, q[:, 2]) * band(q[:, 1], .46, .84, .03), long=1.60, lift=.15, sag=.6, closed=True, segs=5)
    lock('corps', .018, lambda q, n: L.step(.50, .53, q[:, 2]), long=1.15, lift=.14, sag=.5, closed=True)
    lock('tete', .026, lambda q, n: wool(q) * L.step(-.03, -.07, hd.inv(q)[:, 2]), long=1.35, lift=.14, sag=.25, field=both_)
    lock('tete', .012, lambda q, n: near(hd.inv(q), (0, .062, .026), (.042, .028, .042), .5), long=1.15, wide=.22, lift=.22, sag=.25, closed=True)
    lock('tete', .014, lambda q, n: near(hd.inv(q), (0, -.098, .030), (.030, .030, .065), .5), long=1.35, wide=.20, lift=.18, sag=.8, segs=5, closed=True)
    for n in ('avant', 'arriere'):
        lock(n, .021, lambda q, m: L.step(.32, .36, q[:, 1]) * L.step(.52, .44, q[:, 1]), long=1.25, lift=.10, sag=.3)
        lock(n + '_bas', .011, lambda q, m: L.step(.036, .044, q[:, 1]) * L.step(.080, .064, q[:, 1]) * L.step(-.2, .3, m[:, 2]), long=2.6, lift=.12, sag=.7, segs=3, closed=True)


HORN = [(.024, .052, -.006), (.030, .098, -.020), (.046, .146, -.050), (.074, .182, -.096), (.112, .196, -.140), (.142, .186, -.166)]
CURL = [(.044, .040, -.012), (.078, .056, -.036), (.116, .044, -.066), (.140, .004, -.078), (.140, -.046, -.058), (.116, -.082, -.016), (.092, -.090, .026), (.082, -.074, .056)]


def greve(b, dressed, hd, p, cut):
    """Quatre cornes, collier de cordage aux flotteurs de liège et coquilles, algues prises dans la laine, bernacles."""
    rnd = random.Random(9)
    P, out, ax = p['_collar']
    trunk = dressed['corps'][0]
    b.swatches['corne_tete'] = T.Swatch(corne_annelee((58, 48, 38), (150, 132, 102), (104, 88, 66), 15), .30, .12, 1.6, unit=True)
    b.swatches['bernacle'] = T.Swatch(M.barnacle_tile((140, 128, 104), (92, 80, 64), (50, 42, 36), 3), .02, .03, 1.2, unit=True)
    bag, tips = L.Kitbag(), []
    for k in (1, -1):
        for line, r0, n, sides in ((HORN, .0185, 34, 12), (CURL, .0200, 40, 12)):
            Q = hd.pts(L.spline([(x * k, y, z) for x, y, z in line], n))
            t = np.linspace(0, 1, n)
            r = np.interp(t, [0, .10, .55, 1], [r0, r0 * .96, r0 * .68, .0030])
            grow = .10 * (np.abs(((t ** .72 * 15) % 1) - .5) * 2) ** 3 * (1 - t)                # les anneaux font vraiment saillie
            L.tube(bag, 'corne_tete', Q, r * (1.03 - grow), sides, flat=1.18, up=(0, 1, .3), unit=True)
            tips.append((Q, r))
    for h, i, a in ((0, 7, .3), (0, 9, 1.2), (3, 12, 2.6), (1, 6, .8), (1, 8, -.4), (2, 5, 1.9), (3, 15, .6)):
        Q, r = tips[h]
        tan = L.unit(Q[i + 1] - Q[i - 1])
        u = L.unit(np.cross(tan, [.3, .9, .2]))
        n = u * math.cos(a) + np.cross(tan, u) * math.sin(a)
        K.barnacle(bag, 'bernacle', Q[i] + n * r[i] * .92, n, .0055 + .0025 * rnd.random(), rnd.randrange(99))
    b.bag('tete', bag, angle=60)
    # collier : cordage de filet, flotteurs de liège, coquilles et une dent
    b.swatches['corde'] = R.corde((70, 62, 48), (150, 138, 108), 5)
    b.swatches['liege'] = T.Swatch(M.cork_tile((98, 66, 40), (160, 118, 76), 3), .05, .06, 1.2, unit=True)
    b.swatches['coquille'] = T.Swatch(coquille((172, 154, 126), (112, 70, 52)), .05, .05, 1.8, unit=True)
    b.swatches['dent'] = T.Swatch(lambda t: M.ivory(t, (128, 110, 80), (186, 172, 142), 4), .08, .05, 1.0, wrap=True, lie='across')
    bag = L.Kitbag()
    K.closed_tube(bag, 'corde', P + out * .006, .0066, 6, ax, ref=K.CORD)
    n = len(P)
    for i in (-9, -5, 5, 9):
        q, o = P[i] + out[i] * .012, out[i]
        t = L.unit(P[(i + 1) % n] - P[i - 1])
        L.tube(bag, 'liege', [q - t * .017, q - t * .015, q, q + t * .015, q + t * .017], [.006, .0125, .0140, .0125, .006], 10, up=o, unit=True)
    drop = np.array([0, -1.0, 0])
    for i, size, kind in ((-3, .030, 0), (0, .044, 0), (3, .030, 0), (-7, .034, 1), (7, .034, 1)):
        q = P[i] + out[i] * .010
        e = q + drop * .014 + out[i] * .006
        K.rope(bag, 'corde', [q, e], .0022, sides=4)
        if kind == 0:
            petoncle(bag, 'coquille', e, L.unit(drop + out[i] * .25), out[i], size)
        else:
            At.griffe(bag, 'dent', e, drop, out[i], size, .0062, .5, .8, 7, 6)
    b.bag('tete', bag, angle=50)
    # varech pris aux cornes et dans la toison
    b.swatches['algue'] = T.Swatch(M.kelp_tile((58, 52, 20), (118, 102, 40), (156, 132, 60), 4), .30, .05, 1.2, unit=True)
    bag, skull = L.Kitbag(), dressed['tete'][0]
    for h, i, ln, w in ((0, 14, .20, .028), (0, 18, .15, .022), (3, 9, .15, .022), (3, 14, .17, .026), (1, 16, .15, .024), (2, 15, .20, .028), (2, 11, .14, .020)):
        Q, r = tips[h]
        tan = L.unit(Q[i + 1] - Q[i - 1])
        out_ = L.unit(np.cross(tan, np.cross([0, 1, 0], tan)) + np.array([0, .2, .5]))
        K.closed_tube(bag, 'algue', [Q[i] + (out_ * math.cos(a) + np.cross(tan, out_) * math.sin(a)) * r[i] * 1.12 for a in np.arange(9) / 9 * math.tau], .0034, 4, tan)
        K.kelp(bag, 'algue', skull, [Q[i] + out_ * r[i] * .9], [ln], [w], seed=h * 7 + i, steps=8, lead=.45, gravity=.45, curl=.45, lift=.012, normals=[out_])
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    roots, longs, wides = [], [], []
    for x, z, ln, w in ((.09, -.30, .36, .042), (.13, -.21, .28, .034), (-.10, -.26, .38, .042), (-.13, -.14, .26, .032), (.10, .02, .32, .038), (-.11, .10, .32, .038)):
        roots.append(trunk.top(x, z))
        longs.append(ln)
        wides.append(w)
    K.kelp(bag, 'algue', trunk, roots, longs, wides, seed=5, steps=9, lift=.030)
    b.bag('corps', bag, angle=60)


def coquille(light, dark, ribs=9):
    """Tuile d'un peigne : côtes rayonnantes, stries de croissance (S du crochet au bord, V en travers)."""
    light, dark = np.asarray(light, F), np.asarray(dark, F)

    def tile(u, v):
        rib = .5 + .5 * np.cos(u * math.tau * ribs)
        ring = np.abs(((v ** 1.2 * 6 + .2 * L.gnoise(np.stack([u * 4, v * 6, u * 0], 1).astype(F), 3)) % 1) - .5) * 2
        c = L.mix(dark, light, np.clip(.30 + .50 * rib + .25 * ring, 0, 1))
        c = L.mix(c, dark, L.step(.55, .75, ring) * .35)
        return c * (.62 + .45 * v)[:, None]
    return tile


def petoncle(bag, mat, hinge, way, out, size, ribs=9):
    """Une valve de peigne, ronde et côtelée, tenue par son crochet."""
    d = L.unit(way)
    n = np.asarray(out, float)
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    m = ribs * 4 + 1
    a = np.linspace(-1.22, 1.22, m)
    t = np.linspace(0, 1, 6)
    rows = []
    for q in t:
        r = size * q * (.93 + .07 * np.cos(a * ribs * math.tau / 2.44))
        bulge = size * .24 * math.sin(math.pi * min(q * .62 + .12, 1)) * np.cos(a * .55) + size * .022 * q * np.cos(a * ribs * math.tau / 2.44)
        rows.append(np.asarray(hinge, float) + d * (r * np.cos(a) * .98)[:, None] + s * (r * np.sin(a) * .94)[:, None] + n * bulge[:, None])
    front = np.array(rows)
    back = front - n * (size * .035)
    grid = np.concatenate([front, back[:, ::-1]], 1)
    V = np.concatenate([np.linspace(0, 1, m), np.linspace(1, 0, m), [0]])
    bag.grid(mat, grid, t, V, closed=True)
    for k in (1, -1):                                                                          # les oreillettes
        e = np.asarray(hinge, float) + n * size * .05
        bag.grid(mat, np.array([[e - d * size * .06, e - d * size * .06 + s * k * size * .30], [e + d * size * .16, e + d * size * .12 + s * k * size * .27]]), np.array([.05, .3]), np.array([.4, .6]))


MODELS = {
    1: dict(titre='La brebis des landes', texte="Fer des brumes : longue laine grise en mèches, face noire, cloche de tôle à la corde, marque d'ocre et bardanes", colors=LANDE, palette=LANDES, fleece=.105, topknot=.050, breeches=.070, droop=.55, notch=-1,
            puff=.10, lock=.21, neck=.96, bulk=.97, locks=1.0, parting=True, sweep=.12, collar=.006, clear=.016, tail_r=[.036, .036, .030, .014], hoof_paint=((26, 23, 22), (62, 54, 46)), nose=(46, 40, 38), rim=(20, 17, 16), ear_in=(62, 50, 46), ear_hair=(76, 66, 58),
            eye=((156, 108, 40), (92, 56, 22)), mane=longues_meches, after=lande),
    2: dict(titre="La laine d'or", texte='Guilde des hauts bourgs : toison dorée en boucles serrées, collier tissé rouge, cloche de laiton gravée, aubépine', colors=OR, palette=ORS, fleece=.062, topknot=.052, breeches=.050, droop=.42, curls=.34, dome=.62,
            bulk=1.12, neck=1.06, thigh=1.12, tail=[(0, .800, .455), (0, .785, .530), (0, .725, .565), (0, .665, .555)], tail_r=[.044, .048, .046, .030], hoof_paint=((58, 44, 34), (118, 96, 72)), nose=(138, 98, 84),
            rim=(78, 54, 44), ear_in=(172, 116, 100), ear_hair=(178, 154, 130), eye=((198, 142, 66), (128, 84, 38)), eye_dim=1.0, brow=.35, open=1.12, slant=-.10, tears=False, fine=.45, mane=boucles, after=guilde, swirl=.30, collar=.007),
    3: dict(titre='Le bélier des grèves', texte='Os, corne et mer : quatre cornes annelées, laine brune blanchie par le sel, collier de liège et de coquilles, varech', colors=GREVE, palette=GREVES, fleece=.068, topknot=.034, beard=.045, breeches=.046, droop=.10, ear=.86,
            puff=.13, lock=.30, collar=.006, clear=.020, neck=1.04, bulk=.93, roman=1.25, tail=[(0, .800, .455), (0, .775, .535), (0, .690, .560), (0, .600, .548)], tail_r=[.030, .030, .024, .012], hoof_paint=((24, 22, 22), (70, 60, 50)), nose=(56, 46, 44),
            rim=(20, 17, 16), ear_in=(90, 68, 60), ear_hair=(120, 104, 84), eye=((176, 132, 52), (110, 72, 28)), mane=meches_salees, after=greve),
}


def before(b, fields, hd, p):
    """Le tour du cou se mesure avant la laine ; aucune mèche ne pousse sous le collier."""
    P, out, ax = tour_de_cou(b, {'tete': (None, fields['tete']), 'corps': (None, fields['corps'])}, lift=p.get('collar', .022))
    p['_collar'] = (P, out, ax)
    p['mask'] = hors_du_collier(P, p.get('clear', .030))


CHOIX = {'numero': 134, 'element': 'Le mouton', 'choix': {k: {'titre': m['titre'], 'texte': m['texte']} for k, m in MODELS.items()}}

if __name__ == '__main__':
    C.commande(lambda folder, key: mouton(folder, '134-%s' % key, dict(MODELS[int(key)], before=before)), ('1', '2', '3'))
