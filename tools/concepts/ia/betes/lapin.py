"""PNJ 26, le lapin : trois propositions d'Opus.
26.1 le garenne du verger, 26.2 le lièvre de lune, 26.3 le skvader.

/tmp/bv/bin/python lapin.py <copie du jeu> <dossier de sortie> 26.1 [brouillon]
"""
import math
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, band, near, vol, wander
import opus_atours as K
import opus_matieres as M
import parures as R
import pelage
import tetes

EYE, EYE_R, GAZE = (.0315, .0130, .0230), .0118, (.94, .10, .34)


# --- Sculpture --------------------------------------------------------------------------

def tronc(p):
    """Dos rond, croupe haute, poitrine basse."""
    f = vol((-.16, .16), (.04, .40), (-.25, .30), .0026)
    b = p.get('bulk', 1.0)
    zs = [(-.170, .206), (-.125, .204), (-.060, .207), (.010, .211), (.075, .208), (.130, .194), (.172, .180)]
    f.loft([(0, y, z) for z, y in zs], np.array([.038, .060, .071, .081, .087, .076, .038]) * b, [.044, .066, .071, .083, .101, .094, .050], [.050, .084, .090, .094, .098, .085, .045], .012, 40)
    f.ell((.046, .203, -.112), (.027, .060, .042), .024, (.15, 0, .10), both=True)
    f.ell((.054, .190, .105), (.034, .070, .078), .026, (-.10, 0, .05), both=True)
    f.ell((0, .182, -.160), (.044, .056, .034), .024)
    if not p.get('no_tail'):
        f.ell((0, .240, .204), (.030, .037, .028), .008, (-.35, 0, 0))
    return f


def oreille(side, p):
    """(pied, ligne du pied à la pointe, sens de l'ouverture), repère de la tête."""
    long, lean = p.get('ear', 1.0), p.get('lean', (0.0, 0.0))[0 if side > 0 else 1]
    foot = np.array([.0170 * side, .040, -.024])
    tip = foot + np.array([(.026 + .060 * lean) * side, .172 * long * (1 - .35 * lean ** 2), -.034 - .080 * lean])
    P = [foot, foot * .64 + tip * .36 + [.005 * side, 0, .007], foot * .30 + tip * .70 + [.005 * side, 0, .004], tip]
    return foot, P, L.unit([.45 * side, .10 * lean, 1.0])


def tete(p):
    s = p.get('head', 1.0)
    f = vol((-.12, .12), (.19, .64), (-.36, -.07), .0022)
    hd = At.Tete(f, p.get('at', (0, .336, -.212)), p.get('pitch', -.08), s)
    a = hd.at(0, -.004, -.022)
    c, d = np.array([0, .288, -.158]), np.array([0, .255, -.115])
    f.loft([a, a * .5 + c * .5 + [0, .002, 0], c, d], [.040, .052, .060, .052], [.036, .046, .052, .046], [.044, .062, .074, .058], .012, 26)
    hd.ell((0, .010, -.008), (.0390, .0410, .050), .010)
    hd.ell((0, .022, .022), (.0270, .0250, .034), .014)
    hd.loft([(0, .000, .020), (0, -.007, .050), (0, -.011, .076)], [.032, .0265, .0190], [.032, .0250, .0180], [.028, .0240, .0185], .010, 22)
    hd.ell((.0215, -.0180, .018), (.0200, .0250, .034), .012, both=True)                       # joues
    hd.ell((.0100, -.0135, .0760), (.0118, .0125, .0140), .005, both=True)                     # babines rondes
    hd.ell((0, -.0290, .0600), (.0125, .0090, .0170), .006)                                    # menton
    hd.ell((0, .0015, .0835), (.0085, .0060, .0070), .005)                                     # nez
    for k in (1, -1):
        hd.stroke([(.0072 * k, .0030, .0880), (.0030 * k, -.0025, .0925), (0, -.0060, .0925)], .0018, .0020, 0, .3, 10)
        hd.stroke([(0, -.0150, .0915), (.0090 * k, -.0215, .0830), (.0165 * k, -.0225, .0700)], .0016, .0018, 0, .5, 12)
    hd.stroke([(0, -.0050, .0930), (0, -.0160, .0920)], .0016, .0024, 0, .1, 8)
    for side in (1, -1):
        foot, P, out = oreille(side, p)
        w = p.get('ear_wide', 1.0)
        hd.loft(P, np.array([.0100, .0200, .0185, .0040]) * w, [.0068, .0064, .0052, .002], [.0080, .0062, .0048, .002], .007, 24, up=out)
        hd.loft([foot * .92 + P[3] * .08 + out * .0072, P[1] + out * .0076, P[2] + out * .0062, foot * .07 + P[3] * .93 + out * .003], np.array([.0052, .0150, .0130, .0026]) * w, [.012, .010, .008, .003], [.0052, .0058, .0046, .001], .002, 24, 'cut', up=out)
        if p.get('notch', 0) == side:
            hd.ell(foot * .30 + P[3] * .70 + np.array([.020 * side * w, 0, 0]), (.0085, .005, .02), .0015, (0, 0, .5 * side), 'cut')
    tetes.orbite(hd, EYE, EYE_R, GAZE, 1.10, p.get('open', .86), p.get('slant', .10), .0032, .008, brow=1.0)
    return f, hd


def patte(b, front, p):
    """Pattes de devant fines ; derrière, une grosse cuisse et un long pied plat."""
    n = 'avant' if front else 'arriere'
    hip, knee, sole = (b.joint(n + q) for q in ('', '_bas', '_pied'))
    x, fwd, w = hip[0], (0, 0, -1), p.get('paw', 1.0)
    if front:
        up = vol((x - .055, x + .055), (.035, .27), (-.21, -.04), .0022)
        up.ell((x, .176, -.114), (.025, .048, .034), .014, (-.10, 0, 0))
        up.loft([(x, .190, -.112), (x, .150, -.120), (x, .110, -.131), (x, .077, -.138), (x, .066, -.139)], [.022, .021, .0148, .0125, .0105], [.028, .026, .0165, .0135, .0110], [.032, .030, .0190, .0140, .0110], .010, 24, up=fwd)
        low = vol((x - .04, x + .04), (-.01, .12), (-.19, -.08), .0020)
        low.loft([(x, .088, -.137), (x, .077, -.138), (x, .045, -.131), (x, .022, -.126), (x, .012, -.124)], [.0112, .0130, .0112, .0118, .0112], [.0112, .0135, .0115, .0120, .0112], [.0112, .0140, .0120, .0120, .0112], .008, 22, up=fwd)
        foot = vol((x - .045, x + .045), (-.02, .05), (-.19, -.09), .0018)
        foot.loft([(x, .020, -.124), (x, .015, -.134), (x, .011, -.150)], [.0112, .0142 * w, .0135 * w], [.0100, .0125, .0095], [.012, .012, .010], .005, 12, up=(0, 1, 0))
        toes = [(dx * w, -.156 + dz, .0056 * w) for dx, dz in ((-.0115, .006), (-.0040, 0), (.0040, 0), (.0115, .006))]
    else:
        up = vol((x - .070, x + .070), (.035, .29), (.00, .23), .0024)
        up.ell((x, .164, .104), (.035, .078, .078), .02, (-.25, 0, 0))
        up.loft([(x, .175, .098), (x, .125, .118), (x, .097, .146), (x, .080, .157), (x, .070, .158)], [.034, .028, .0185, .0148, .012], [.050, .038, .021, .0150, .012], [.055, .040, .022, .0160, .013], .012, 26, up=fwd)
        low = vol((x - .045, x + .045), (-.01, .13), (.07, .22), .0020)
        low.loft([(x, .092, .158), (x, .080, .157), (x, .048, .144), (x, .024, .133), (x, .013, .128)], [.0130, .0152, .0132, .0140, .0128], [.0130, .0155, .0140, .0140, .0128], [.0130, .0165, .0150, .0150, .0130], .008, 24, up=fwd)
        foot = vol((x - .060, x + .060), (-.02, .06), (-.03, .19), .0019)
        foot.loft([(x, .0175, .156), (x, .0180, .124), (x, .0145, .070), (x, .0110, .030)], [.0120, .0160 * w, .0190 * w, .0165 * w], [.0110, .0150, .0130, .0085], [.0130, .0150, .0130, .0100], .006, 22, up=(0, 1, 0))
        toes = [(dx * w, .020 + dz, .0066 * w) for dx, dz in ((-.0150, .008), (-.0052, 0), (.0052, 0), (.0150, .008))]
    claws = []
    for dx, z, r in toes:
        out = L.unit([dx * 6, 0, -1])
        c = np.array([x + dx, .0095, z])
        foot.path([c - out * .020 + [0, .004, 0], c, c + out * .006 + [0, -.0015, 0]], [r * .85, r * 1.05, r * .75], .003, 10)
        claws.append((c + out * r * 1.25 + [0, -.0005, 0], out))
    foot.shape(lambda X, Y, Z: -Y, (x - .1, -.03, -.3), (x + .1, .02, .3), .002, 'keep')
    return up, low, foot, claws


# --- Pelage ----------------------------------------------------------------------------------

def sens(b, hd, p):
    k, r = p.get('hair', 1.0), p.get('ruff', 1.0)
    g, at, x = pelage.Reperes(), hd.pts, b.x
    g.ligne(at([(0, .006, .088), (0, .022, .060), (0, .043, .020), (0, .052, -.020), (0, .036, -.060)]), [.003, .005, .009, .013, .020 * r], .024)
    g.ligne(at([(.012, -.010, .088), (.024, -.010, .055), (.038, -.014, .015)]), [.003, .006, .013], .022)
    g.ligne(at([(.036, -.022, .010), (.044, -.040, -.022), (.044, -.050, -.045)]), [.015, .024 * r, .028 * r], .024, lean=(.25, -.15, 0))
    g.ligne(at([(0, -.034, .070), (0, -.044, .030), (0, -.050, -.015)]), [.005, .012, .024 * r], .022)
    foot, P, _ = oreille(1, p)
    g.ligne(at([foot + [.006, 0, 0], P[1] + [.006, 0, 0], P[2] + [.004, 0, 0], P[3]]), [.007, .0055, .0050, .006], .020)
    a = hd.at(0, .030, -.052)
    g.ligne([a, (0, .318, -.150), (0, .288, -.080), (0, .300, .010), (0, .314, .080), (0, .285, .150), (0, .22, .185)], [.024 * r, .028 * r, .027 * k, .027 * k, .028 * k, .030 * k, .028 * k], .05)
    a = hd.at(.040, -.030, -.040)
    g.ligne([a, (.066, .250, -.150), (.074, .215, -.060), (.086, .210, .040), (.090, .205, .110), (.070, .195, .165)], [.028 * r, .028 * k, .026 * k, .026 * k, .027 * k, .028 * k], .05, lean=(0, -.30, 0))
    a = hd.at(0, -.052, -.030)
    g.ligne([a, (0, .235, -.205), (0, .165, -.190), (0, .120, -.140)], [.026 * r, .031 * r, .030 * k, .024 * k], .04)
    g.ligne([(0, .115, -.10), (0, .115, .0), (0, .115, .10)], [.024 * k, .026 * k, .026 * k], .05, lean=(0, -.30, 0))
    g.ligne([(.06, .14, -.05), (.07, .135, .04)], [.024 * k, .026 * k], .05, lean=(0, -.45, 0))
    g.ligne([(0, .205, .205), (0, .240, .232), (0, .285, .215)], [.024, .032, .032], .030)
    g.ligne([(x, .20, -.112), (x, .140, -.120), (x, .100, -.132), (x, .080, -.138)], [.020 * k, .016 * k, .011, .008], .035, lean=(0, 0, .30))
    g.ligne([(x, .076, -.138), (x, .030, -.128), (x, .014, -.150)], [.008, .008, .007], .022)
    g.ligne([(x, .21, .100), (x, .145, .108), (x, .105, .140), (x, .083, .157)], [.026 * k, .023 * k, .015, .010], .040, lean=(0, 0, .35))
    g.ligne([(x, .078, .157), (x, .030, .138), (x, .018, .100), (x, .014, .030)], [.010, .010, .010, .008], .026)
    return g


GARENNE = dict(flank=(98, 80, 60), saddle=(76, 61, 47), belly=(158, 150, 136), nape=(122, 82, 50), haunch=(96, 80, 62), throat=(126, 108, 86), leg=(120, 98, 72), foot=(142, 124, 100),
               skull=(88, 71, 54), bridge=(82, 64, 48), cheek=(122, 104, 82), ring=(156, 144, 124), chin=(162, 154, 140), ear=(92, 74, 56), ear_tip=(44, 36, 31), tail=(62, 51, 42), tail_under=(172, 168, 158), tips=.42)
GARENNES = At.Palette.of((36, 30, 27), (56, 45, 36), (78, 62, 47), (100, 80, 59), (124, 102, 78), (148, 132, 110), (170, 165, 153), root=.62)


def robe(hd, C):
    def coat(q):
        P = wander(q.P, 30, .008, 3)
        H = hd.inv(P)
        y, z = P[:, 1], P[:, 2]
        ax = np.abs(H[:, 0])
        head = L.step(-.055, -.030, H[:, 2]) * L.step(-.085, -.055, H[:, 1])
        c = np.full((len(P), 3), C['flank'], F)
        c = L.mix(c, C['saddle'], L.step(.235, .285, y + .02 * L.fbm(P, 18, 2, 8)))
        c = L.mix(c, C['haunch'], near(P, (.08, .19, .11), (.04, .08, .08), .6, True) * .7)
        c = L.mix(c, C['nape'], near(P, (0, .315, -.150), (.050, .045, .060), .7) * .9)
        c = L.mix(c, C['throat'], L.step(-.17, -.20, z) * L.step(.27, .24, y))
        c = L.mix(c, C['belly'], L.step(.145, .118, y) * L.step(.02, .06, .095 - np.abs(P[:, 0]) + 0))
        leg = L.step(.10, .07, y)
        c = L.mix(c, C['leg'], leg)
        c = L.mix(c, C['foot'], L.step(.045, .020, y))
        c = L.mix(c, C['skull'], head)
        c = L.mix(c, C['bridge'], near(H, (0, .020, .045), (.016, .020, .045), .6) * .8)
        c = L.mix(c, C['cheek'], L.step(.000, -.016, H[:, 1]) * head)
        c = L.mix(c, C['chin'], np.maximum(L.step(-.020, -.030, H[:, 1]), near(H, (.010, -.014, .084), (.011, .009, .012), .6, True) * .8) * head * L.step(-.01, .02, H[:, 2]))
        d = np.linalg.norm((np.stack([ax, H[:, 1], H[:, 2]], 1) - np.array(EYE, F)) / np.array([.030, .0205, .0235], F), axis=1)
        c = L.mix(c, C['ring'], L.step(1.0, .75, d) * head * .85)
        up = L.step(.046, .060, H[:, 1])
        tall = .042 + .172 * C.get('ear_long', 1.0)
        c = L.mix(c, C['ear'], up)
        c = L.mix(c, C['ear_tip'], up * np.maximum(L.step(tall - .034, tall - .014, H[:, 1]), 0))
        tail = L.step(.188, .200, z + .3 * np.maximum(y - .25, 0))
        c = L.mix(c, C['tail'], tail)
        c = L.mix(c, C['tail_under'], np.maximum(tail * L.step(.206, .214, z), L.step(.180, .192, z) * L.step(.225, .205, y)))
        tips = L.step(.60, .95, q.s1) * L.step(.45, .66, q.r1) * (1 - leg) * (1 - tail) * (1 - up)
        c = c * (1 - C.get('tips', .4) * tips)[:, None]                                         # poils à bout noir
        return c * (1 + .16 * (q.q - .5))[:, None]
    return coat


# --- Assemblage ------------------------------------------------------------------------------

TRIS = {'corps': 3200, 'tete': 5200, 'avant': 420, 'avant_bas': 260, 'avant_pied': 420, 'arriere': 560, 'arriere_bas': 280, 'arriere_pied': 560}


def lapin(folder, p):
    b = At.Bete('rabbit', folder)
    fields = {'corps': tronc(p)}
    fields['tete'], hd = tete(p)
    claws = {}
    for front in (True, False):
        n = 'avant' if front else 'arriere'
        fields[n], fields[n + '_bas'], fields[n + '_pied'], claws[n] = patte(b, front, p)
    At.attacher(b, fields, .022, .028, (.002, .014), (.010, .028))
    guide, coat = sens(b, hd, p), p.get('coat', robe)(hd, p['colors'])
    b.swatches['poil'] = At.Meches(p['palette'], seed=5, strands=6)
    ears = []
    for k in (1, -1):
        foot, P, out = oreille(k, p)
        ears.append((foot, P[3], out, .0165 * p.get('ear_wide', 1.0)))
    skin = tetes.peau(fields['tete'], hd, nose=((0, .0015, .0885), (.0062, .0044, .0060)), eyes=[(EYE[0] * k, EYE[1], EYE[2]) for k in (1, -1)], eye_r=EYE_R, ears=ears, grain=900, lid=1.22,
                      rim=p.get('rim', (30, 23, 20)), bare=p.get('nose', (88, 62, 56)), ear_in=p.get('ear_in', (138, 98, 88)), ear_hair=p.get('ear_hair', (156, 138, 118)), more=p.get('skin'))
    if 'before' in p:
        p['before'](b, fields, hd, p)
    dressed = At.habiller(b, fields, guide, coat, TRIS, puff=p.get('puff', .12), skin={'tete': skin}, strand=.0010, big=dict(wide=.30), small=dict(wide=.12, space=.12),
                          dense={'tete': lambda q: 1.10 + .60 * L.step(-.03, .02, hd.inv(q)[:, 2])},
                          thin={'tete': lambda q: 1 - .55 * L.step(.045, .060, hd.inv(q)[:, 1]) - .45 * L.step(.03, .06, hd.inv(q)[:, 2])})
    At.yeux(b, hd, EYE, EYE_R, GAZE, p.get('iris') or At.iris(*p.get('eye', ((92, 52, 24), (44, 24, 14))), pupil=(.52, .56), wide=1.28, white=(30, 22, 20), spark=(.55, .22, .20), dim=p.get('eye_dim', .8)), mat=p.get('eye_mat', 'oeil'))
    for n, spots in claws.items():
        bag = L.Kitbag()
        for foot, way in spots:
            At.griffe(bag, 'corne', foot, way + np.array([0, -.15, 0]), (0, 1, 0), .0085, .0018, .6, sides=5, n=3)
        b.bag(n + '_pied', bag, {'corne': At.corne((96, 84, 72), (46, 38, 34))}, weight=.8)
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    cut.mask = p.get('mask')
    meches(cut, hd, p)
    if 'after' in p:
        p['after'](b, dressed, hd, p, cut)
    return b


def meches(cut, hd, p):
    H = lambda q: hd.inv(q)
    both = At.reunir(cut.dressed['tete'][0], cut.dressed['corps'][0], .010)
    cut('tete', .0085, At.couture(cut.dressed['corps'][1], -.006, .018), long=1.15, wide=.34, lift=.10, segs=2, field=both)
    cut('tete', .0078, lambda q, n: near(H(q), (.038, -.034, -.016), (.022, .030, .032), .5, True), long=1.05, wide=.32, lift=.18, segs=2)
    cut('tete', .0070, lambda q, n: near(H(q), (0, .050, -.020), (.030, .020, .030), .6), long=1.0, wide=.30, lift=.22, segs=2)
    cut('corps', .0115, lambda q, n: L.step(.35, .75, n[:, 1]) * band(q[:, 2], -.14, .17, .02), long=1.0, wide=.30, lift=.10, segs=2)
    cut('corps', .0105, lambda q, n: L.step(-.2, -.6, n[:, 2]) * band(q[:, 1], .12, .27, .02), long=1.10, wide=.32, lift=.13, segs=2)
    cut('corps', .0125, lambda q, n: L.step(.4, .7, np.abs(n[:, 0])) * band(q[:, 1], .12, .27, .02) * band(q[:, 2], -.15, .17, .02), long=1.0, wide=.32, lift=.07, segs=2)
    cut('corps', .0120, lambda q, n: L.step(-.5, -.8, n[:, 1]) * band(q[:, 2], -.14, .14, .02), long=1.0, wide=.32, lift=.10, segs=2, sag=.25)
    if not p.get('no_tail'):
        cut('corps', .0078, lambda q, n: L.step(.190, .200, q[:, 2]) * L.step(.200, .212, q[:, 1]), long=.72, wide=.36, lift=.24, segs=2, closed=True)
    cut('arriere', .0115, lambda q, n: L.step(.0, .5, np.maximum(np.abs(n[:, 0]), n[:, 2])) * band(q[:, 1], .11, .22, .02), long=1.0, wide=.32, lift=.09, segs=2)
    cut('avant', .0100, lambda q, n: L.step(.2, .6, np.maximum(np.abs(n[:, 0]), n[:, 2])) * band(q[:, 1], .10, .19, .02), long=1.0, wide=.32, lift=.09, segs=2)


# --- 26.1 : le garenne du verger ------------------------------------------------------------------

def fleur(bag, at, up, size, rnd, petal='petale', heart='coeur', petals=5):
    """Fleur de pommier : cinq pétales en coupe et un cœur jaune."""
    n = L.unit(up)
    u = L.unit(np.cross(n, [.3, .2, .9]))
    w = np.cross(n, u)
    turn_ = rnd.uniform(0, 6)
    for j in range(petals):
        a = turn_ + j * math.tau / petals
        d = u * math.cos(a) + w * math.sin(a)
        R.grande_plume(bag, petal, np.asarray(at) + d * size * .05, L.unit(d + n * .28), L.unit(n - d * .28), size * .52, size * .46, -.14, 0, -.18, 5, .92, .02)
    K.ball(bag, heart, np.asarray(at) + n * size * .06, size * .10, n, rows=3, sides=6)


def verger(b, dressed, hd, p, cut):
    """Un brin de trèfle dans la gueule, une fleur derrière l'oreille, des pétales tombés."""
    import random
    rnd = random.Random(5)
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    b.swatches['petale'] = T.Swatch(M.leaf_tile((150, 104, 108), (182, 168, 160), (170, 138, 136), 3), .03, .03, 1.0, unit=True)
    b.swatches['coeur'] = T.Swatch(M.flat_tile((120, 84, 20), (178, 138, 44), 4), .01, .01, 1.0, unit=True)
    
    def clover(u, v):
        c = M.leaf_tile((34, 58, 24), (70, 98, 40), (84, 112, 56), 6)(u, v)
        return L.mix(c, (142, 158, 108), L.step(.075, .035, np.abs(v - .52 - .55 * np.abs(u - .5))) * .8)       # le chevron pâle du trèfle
    b.swatches['trefle'] = T.Swatch(clover, .02, .02, 1.6, unit=True)
    b.swatches['tige'] = T.Swatch(M.flat_tile((52, 74, 28), (92, 116, 48), 5), .04, .01, 1.0, unit=True)
    bag = L.Kitbag()
    # trèfle : deux tiges, trois folioles en cœur, un pompon
    for k, (way, ln, bloom) in enumerate((((-1.0, -.55, .30), .072, False), ((-1.0, -.05, .55), .060, False), ((-.85, -.95, .05), .062, True))):
        foot = hd.at(-.008, -.0195, .0790)
        d = hd.way(*way)
        end = foot + d * ln + np.array([0, -.012, 0])
        L.tube(bag, 'tige', L.spline([foot, foot + d * ln * .5 + np.array([0, .003, 0]), end], 6), [.0012] * 5 + [.0009], 5, unit=True)
        if bloom:
            for j in range(26):
                q = L.unit(np.random.default_rng(j).normal(0, 1, 3) + np.array([0, -.4, 0]))
                K.leaf(bag, 'petale', end + q * .0035, q, L.unit(np.cross(q, [.3, .8, .2])), .0090, .0046, .1, rnd, 0)
            continue
        n = L.unit(hd.way(-.4, .9, .3))
        u = L.unit(d - n * (d @ n))
        w = np.cross(n, u)
        for a in (-1.9, 0, 1.9):
            e = u * math.cos(a) + w * math.sin(a)
            R.grande_plume(bag, 'trefle', end, e, n, .0185, .0190, .10, 0, .20, 5, 1.05, .02)        # foliole ronde
    foot, P, out = oreille(-1, p)
    q = head.settle(hd.at(*(foot + np.array([-.012, .004, .010]))))[0]
    fleur(bag, q + hd.way(-.5, .3, .6) * .006, hd.way(-.75, .25, .75), .034, rnd)
    b.bag('tete', bag, angle=50)
    bag = L.Kitbag()
    for k in range(11):
        q = trunk.top(rnd.uniform(-.055, .055), rnd.uniform(-.14, .15))
        n = trunk.normal(q, .01)[0]
        w = L.unit(np.array([rnd.uniform(-1, 1), .2, rnd.uniform(-1, 1)]))
        w = L.unit(w - n * (w @ n) + n * rnd.uniform(.05, .3))
        K.leaf(bag, 'petale', q + n * rnd.uniform(.009, .014), w, L.unit(n - w * (n @ w)), rnd.uniform(.012, .017), rnd.uniform(.011, .015), .12, rnd, -.1)
    b.bag('corps', bag, angle=50)


# --- 26.2 : le lièvre de lune -----------------------------------------------------------------------

NEIGE = dict(flank=(116, 121, 131), saddle=(96, 98, 106), belly=(112, 118, 130), nape=(92, 90, 94), haunch=(120, 125, 134), throat=(118, 123, 133), leg=(108, 111, 118), foot=(122, 126, 132),
             skull=(104, 104, 110), bridge=(82, 78, 80), cheek=(122, 126, 134), ring=(64, 66, 76), chin=(130, 134, 140), ear=(98, 99, 107), ear_tip=(18, 18, 24), tail=(126, 131, 140), tail_under=(130, 135, 144), tips=.16, ear_long=1.10)
NEIGES = At.Palette.of((20, 24, 38), (32, 40, 64), (52, 62, 90), (92, 95, 105), (112, 117, 128), (130, 135, 144), root=.70)


def lune(bag, mat, field, at, normal, up, r, phase, lift=.0022):
    """Une phase de la lune en relief, qui épouse le corps : phase 1 pleine, .5 demie, .15 croissant ;
    négative : l'autre côté est éclairé."""
    n = L.unit(normal)
    v = np.asarray(up, float)
    v = L.unit(v - n * (v @ n))
    u = np.cross(v, n) * (1 if phase >= 0 else -1)
    y = np.sin(np.linspace(-math.pi / 2, math.pi / 2, 9))
    w = np.sqrt(np.clip(1 - y * y, 0, 1))
    k = 1 - 2 * abs(phase)
    side = lambda a: np.asarray(at, float) + (u * a[:, None] + v * y[:, None]) * r
    rows = []
    for a, h in ((k * w, 0), ((k + 1) / 2 * w, .16), (w, 0), ((k + 1) / 2 * w, -.10)):
        q = field.settle(side(a))
        rows.append(q + n * (lift + h * r))
    bag.grid(mat, np.stack(rows, 1), np.linspace(0, 1, 9), np.array([0, .5, 1.0, .5, 0]), closed=True)


PHASES = ((-.074, .240, .0100, .20), (-.036, .251, .0115, .50), (.010, .258, .0145, 1.0), (.057, .261, .0115, -.50), (.099, .254, .0100, -.20))   # z, y, rayon, phase


def autour_des_lunes(q):
    """Pas de mèches par-dessus les lunes des flancs."""
    m = np.ones(len(q), F)
    for z, y, r, _ in PHASES:
        m = np.minimum(m, L.step(r * 1.25, r * 1.8, np.hypot(q[:, 2] - z, q[:, 1] - y)))
    return m


def robe_lune(hd, C):
    """Lièvre blanc qui porte la nuit sur son dos et au front."""
    plain = robe(hd, C)

    def coat(q):
        c = plain(q)
        P = wander(q.P, 22, .014, 9)
        H = hd.inv(P)
        head = L.step(-.05, -.02, H[:, 2]) * L.step(-.06, -.03, H[:, 1])
        night = L.step(.212, .240, P[:, 1]) * band(P[:, 2], -.150, .175, .012) * (1 - head)
        night = np.maximum(night, near(H, (0, .050, .030), (.024, .022, .044), .5) * L.step(.060, .050, H[:, 1]))
        return L.mix(c, np.array((30, 38, 62), F) * (1 + .5 * (q.q - .5))[:, None], night * .96)
    return coat


def clair_de_lune(b, dressed, hd, p, cut):
    """Croissant au front, phases de la lune sur les flancs, dedans des oreilles qui luit."""
    trunk, head = dressed['corps'][0], dressed['tete'][0]
    b.swatches['lueur_lune'] = T.Swatch(M.speckle_tile((86, 88, 82), (58, 64, 68), 3), .03, .03, 1.2, unit=True, shade=1.0)

    def ear(u, v):
        x = np.abs(u - .5) * 2
        vein = L.ridges(np.stack([(u - .5) * (3.0 + 5 * v), v * 5, u * 0], 1).astype(F), 1.0, 2, 4)
        c = L.mix((40, 56, 84), (70, 100, 130), np.clip(1.1 - x * 1.1 + .25 * v, 0, 1))
        return L.mix(c, (24, 38, 66), np.maximum(L.step(.74, .95, vein) * .8, L.step(.08, .02, x) * .6))
    b.swatches['lueur_oreille'] = T.Swatch(ear, .17, .04, 1.4, unit=True, shade=1.0)
    bag = L.Kitbag()
    q = head.settle(hd.at(0, .046, .044))[0]
    n = head.normal(q, .008)[0]
    lune(bag, 'lueur_lune', head, q, n, hd.way(-.75, 1, -.6), .0120, .26, .0012)
    for side in (1, -1):
        foot, P, out = oreille(side, p)
        line = L.spline(np.array([foot * .86 + P[3] * .14, P[1], P[2], foot * .16 + P[3] * .84]) + out * .0030, 8)
        t = np.linspace(0, 1, 8)
        w = np.interp(t, [0, .25, .65, 1], [.0050, .0115, .0100, .0010]) * p.get('ear_wide', 1.0)
        s_ = np.cross(L.unit(P[3] - foot), out)
        grid = np.stack([line + s_ * (w * a)[:, None] + out * (.0036 * a * a) for a in (-1, -.5, 0, .5, 1)], 1)
        pts = np.stack([hd.pts(grid[:, j]) for j in range(5)] + [hd.pts(grid[:, 2] - out * .0024)], 1)
        bag.grid('lueur_oreille', pts, t, np.array([0, .25, .5, .75, 1.0, .5, 0]), closed=True)
    b.bag('tete', bag, angle=60)
    bag = L.Kitbag()
    for k in (1, -1):
        for z, y, r, ph in PHASES:
            q = trunk.cast((k * .3, y, z), (-k, 0, 0))
            if q is None:
                continue
            nn = trunk.normal(q, .012)[0]
            lune(bag, 'lueur_lune', trunk, q, nn, (0, 1, 0), r, ph * k, .0045)
    b.bag('corps', bag, angle=60)
    b.lamp('tete', hd.at(0, .17, .11), (.55, .76, 1.0), .34, 1.1)
    b.lamp('corps', (0, .47, 0), (.55, .76, 1.0), .34, 1.3)


# --- 26.3 : le skvader ------------------------------------------------------------------------------

LANDE = dict(flank=(92, 66, 44), saddle=(62, 45, 33), belly=(128, 116, 98), nape=(104, 66, 38), haunch=(84, 62, 44), throat=(112, 84, 58), leg=(104, 78, 52), foot=(118, 94, 68),
             skull=(82, 58, 39), bridge=(68, 48, 34), cheek=(118, 92, 66), ring=(150, 134, 110), chin=(150, 138, 118), ear=(80, 57, 39), ear_tip=(22, 19, 19), tail=(74, 54, 38), tail_under=(120, 108, 92), tips=.55, ear_long=1.06)
LANDES = At.Palette.of((28, 24, 23), (48, 36, 29), (68, 49, 35), (92, 66, 45), (116, 90, 64), (142, 124, 102), root=.62)


def ailes(b, dressed, hd, p, cut):
    """Ailes brunes à demi levées, épaulette blanche, queue de tétras en éventail."""
    trunk = dressed['corps'][0]
    b.swatches['remige'] = T.Swatch(R.penne((38, 28, 23), (82, 58, 40), bar=(28, 22, 20), bars=7, quill=(112, 92, 66), seed=3, tip=(104, 82, 60)), .16, .035, 1.4, unit=True)
    b.swatches['couverture'] = T.Swatch(R.penne((62, 43, 30), (104, 74, 48), bar=(38, 28, 23), bars=4, quill=(70, 52, 38), seed=6, tip=(134, 110, 80)), .07, .035, 1.3, unit=True)
    b.swatches['epaule'] = T.Swatch(R.penne((50, 35, 26), (84, 58, 38), quill=(66, 46, 32), seed=7, tip=(118, 90, 58)), .04, .02, 1.3, unit=True)
    b.swatches['blanche'] = T.Swatch(R.penne((124, 120, 112), (156, 152, 142), quill=(140, 136, 126), seed=8), .05, .03, 1.0, unit=True)
    b.swatches['bras'] = T.Swatch(M.flat_tile((62, 44, 31), (50, 36, 26), 8), .08, .04, 1.0, unit=True)

    def tetras(u, v):
        c = R.penne((14, 17, 20), (34, 42, 44), quill=(52, 50, 48), seed=9)(u, v)
        d, _, k = L.cells(np.stack([u * 2.2, v * 7, u * 0], 1).astype(F), 1.0, 5)
        c = L.mix(c, (148, 146, 138), L.step(.26, .16, d) * (k > .45) * band(v, .25, .82, .05))
        return L.mix(c, (26, 74, 70), L.step(.80, .92, v) * .55)                                  # bout vert bronze
    b.swatches['tetras'] = T.Swatch(tetras, .17, .05, 1.5, unit=True)
    rnd = np.random.default_rng(4)
    bag = L.Kitbag()
    for k in (1, -1):
        root = trunk.cast((k * .3, .258, -.090), (-k, 0, 0))
        out = np.array([k, 0, 0.0])
        wrist = root + np.array([k * .078, .084, -.006])                                          # le bras de l'aile
        elbow = root + np.array([k * .046, .022, .066])
        arm = L.spline([root - out * .014, root * .4 + elbow * .6 + np.array([0, .014, -.018]), wrist], 20)
        L.tube(bag, 'bras', arm, np.interp(np.linspace(0, 1, 20), [0, .7, 1], [.0135, .0085, .0015]), 7, flat=.65, up=out, unit=True)
        face = L.unit(np.array([k * .62, .42, -.66]))                                              # le dessus de l'aile
        for j in range(9):                                                                         # rémiges : de la main vers le coude
            t = j / 8
            foot = wrist * (1 - t) + elbow * t
            a = 1.22 - .97 * t
            way = L.unit(np.array([k * (.74 - .30 * t), math.sin(a) * .88, .22 + .80 * t]))
            R.grande_plume(bag, 'remige', foot - face * .0025 * j, way, face, .200 - .066 * t + rnd.uniform(-.006, .006), .036, .10, .10 * k, .16, 6, .85)
        for j in range(7):                                                                         # secondaires
            t = j / 6
            foot = elbow * (1 - t) + (root + np.array([0, -.004, .050])) * t
            R.grande_plume(bag, 'remige', foot - face * .004, L.unit(np.array([k * (.42 - .22 * t), .18 - .20 * t, 1.0])), face, .130 - .026 * t, .035, .12, .06 * k, .16, 5, .85)
        for row, (n, ln, mat, sink, ahead) in enumerate(((9, .082, 'couverture', .005, .0), (10, .058, 'couverture', .010, .006), (10, .040, 'epaule', .014, .011), (4, .036, 'blanche', .017, .013))):   # couvertures en tuiles
            for j in range(n):
                t = (j + .5 * (row % 2)) / n * (1 if row < 3 else .42)
                i = int((1 - t) * 19)
                along_ = L.unit(arm[min(i + 1, 19)] - arm[max(i - 1, 0)])
                lead = L.unit(np.cross(along_, face)) * k * -1                                     # le bord d'attaque
                lead = lead if lead[2] < 0 else -lead
                a = 1.08 - .90 * t
                way = L.unit(np.array([k * (.64 - .28 * t), math.sin(a) * .72, .34 + .70 * t]))
                R.grande_plume(bag, mat, arm[i] + face * sink + lead * ahead, way, face, ln * (1 - .15 * t), ln * .50, .22, 0, .18, 5, 1.0, .03)
    base = np.array([0, .246, .172])
    for j in range(13):                                                                            # l'éventail
        a = (j - 6) / 6 * 1.32
        way = L.unit(np.array([math.sin(a), math.cos(a) * .86, .52 + .10 * math.cos(a)]))
        R.grande_plume(bag, 'tetras', base + np.array([.010 * math.sin(a), 0, -.0012 * abs(j - 6)]), way, np.array([0, .35, -1.0]), .192 - .024 * abs(a) ** 2 / 1.7, .050, -.10, 0, .10, 6, .95, .06)
    for j in range(9):
        a = (j - 4) / 4 * 1.15
        way = L.unit(np.array([math.sin(a), math.cos(a) * .80, .62]))
        R.grande_plume(bag, 'couverture', base + np.array([.008 * math.sin(a), .006, -.014]), way, np.array([0, .4, -1.0]), .070, .028, -.10, 0, .14, 4, .9)
    b.bag('corps', bag, angle=60)


MODELS = {
    '26.1': dict(colors=GARENNE, palette=GARENNES, notch=1, lean=(0.0, .16), after=verger),
    '26.2': dict(colors=NEIGE, palette=NEIGES, coat=robe_lune, ear=1.10, paw=1.28, hair=1.12, ruff=1.15, mask=autour_des_lunes, eye=((74, 104, 142), (26, 34, 58)), eye_dim=.9, rim=(22, 22, 28), nose=(64, 58, 62), ear_in=(110, 116, 130),
                 ear_hair=(140, 144, 152), after=clair_de_lune),
    '26.3': dict(colors=LANDE, palette=LANDES, ear=1.06, lean=(.55, .35), no_tail=True, open=.78, slant=.22, eye=((168, 96, 30), (84, 40, 16)), after=ailes),
}

if __name__ == '__main__':
    lapin(sys.argv[2], MODELS[sys.argv[3]]).finish()
