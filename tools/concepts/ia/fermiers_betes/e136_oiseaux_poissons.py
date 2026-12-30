"""136, les oiseaux et les poissons de la vie ambiante : trois propositions de chaque pour remplacer les mailles faites par le
code (src/view/wildlife_view.gd). Par famille : une mouette, une corneille, un moineau, un pigeon et un poisson.
Comme dans le jeu, un oiseau est bâti à la taille 1 (son échelle, « taille » de sa fiche, est celle de wildlife_catalog.gd) :
pieds à l'origine, tête vers -z, épaules en (±0,12, 0,45, 0). Pièces : corps, pliees (ailes repliées), aile_d, aile_g, pattes.
Poisson : corps, et queue qui bat autour de son pédoncule.

python e136_oiseaux_poissons.py <dossier> [1-mouette|1-corneille|1-moineau|1-pigeon|1-poisson|2-…] [brouillon]
"""
import math

import numpy as np

import commun as C
from commun import At, F, K, L, M, T, vol
import oiseau as O
from oiseau import Cartes, Livree, bande, barres, simple, suite

KINDS = ('mouette', 'corneille', 'moineau', 'pigeon', 'poisson')
SHOULDER = (.12, .45, 0.0)                                          # comme wildlife_view.gd
SIZE = {'mouette': .56, 'corneille': .46, 'moineau': .24, 'pigeon': .36, 'poisson': .46}
SPAN = {'mouette': 1.35, 'corneille': 1.05, 'moineau': .50, 'pigeon': .80}


# --- Formes, espèce par espèce --------------------------------------------------------------------------------------------------
# body : (z, y, demi-largeur, dessus, dessous) ; head : (y, z, rayons) ; beak : place, sens, longueur, largeur, hauteur.

SHAPES = {
    'mouette': dict(
        body=[(-.27, .420, .050, .050, .055), (-.20, .412, .092, .080, .098), (-.08, .405, .124, .098, .135), (.06, .410, .116, .094, .130), (.18, .428, .082, .074, .095), (.30, .450, .042, .040, .048)],
        neck=[((0, .440, -.185), .086), ((0, .520, -.270), .072), ((0, .580, -.330), .062)], head=(.597, -.345, (.0560, .0560, .0760)), crown=(0, .622, -.330, .044),
        beak=dict(at=(0, .588, -.408), way=(0, -.07, -1), long=.122, wide=.036, deep=.043, hook=.15), eye=(.0490, .6130, -.3820, .0125),
        tail=dict(n=12, long=.245, wide=.066, fan=.26, rise=.04, roof=.25, cover=9), rump=(.452, .285),
        fold=dict(P=[(.058, .452, -.185), (.122, .444, -.050), (.128, .440, .030), (.100, .432, .150)], high=[.030, .084, .086, .050], secondaries=(6, .270, .070), tertials=(4, .270, .088), primaries=(6, .47, .056), back=(.018, .478, .640), slope=.02, tilt=.35),
        wing=dict(lead=[(0, -.05), (.25, -.12), (.47, -.20), (.72, -.13), (1, .06)], wrist=.47, hand=.80, chord=.285, hand_long=(.27, .40), primaries=10, secondaries=12, fan=1.27, covers=15, point=.60, pwide=.062, swide=.078),
        leg=dict(hip=(.050, .335, .030), ankle=(.060, .165, .040), sole=(.062, 0, .004), r=.0108, toe=.082, webbed=True, back=.26, thigh=300)),
    'corneille': dict(
        body=[(-.27, .425, .056, .055, .058), (-.20, .412, .096, .086, .100), (-.08, .400, .124, .102, .132), (.06, .405, .116, .098, .124), (.18, .425, .084, .078, .092), (.30, .450, .046, .042, .050)],
        neck=[((0, .450, -.185), .092), ((0, .528, -.260), .080), ((0, .580, -.310), .070)], head=(.600, -.330, (.0600, .0610, .0780)), crown=(0, .628, -.312, .048),
        beak=dict(at=(0, .590, -.392), way=(0, -.10, -1), long=.150, wide=.044, deep=.056, hook=.13), eye=(.0525, .6140, -.3650, .0122),
        tail=dict(n=12, long=.300, wide=.080, fan=.22, rise=.02, roof=.30, fork=-.16, cover=8), rump=(.450, .285),
        fold=dict(P=[(.060, .458, -.182), (.124, .446, -.050), (.130, .440, .030), (.104, .430, .150)], high=[.030, .088, .092, .056], secondaries=(6, .290, .078), tertials=(4, .280, .098), primaries=(6, .41, .066), back=(.030, .468, .585), slope=.05, tilt=.35),
        wing=dict(lead=[(0, -.05), (.25, -.11), (.45, -.17), (.72, -.13), (1, .02)], wrist=.45, hand=.76, chord=.345, hand_long=(.33, .44), primaries=9, secondaries=11, fan=1.20, covers=14, point=.30, pwide=.074, swide=.090, open=.86),
        leg=dict(hip=(.052, .330, .020), ankle=(.062, .175, .046), sole=(.064, 0, .000), r=.0118, toe=.088, back=.62, thigh=340, nail=2.8)),
    'moineau': dict(
        body=[(-.24, .360, .060, .055, .060), (-.17, .350, .108, .092, .108), (-.05, .345, .132, .110, .138), (.08, .355, .116, .100, .124), (.19, .378, .078, .074, .084), (.28, .400, .040, .040, .044)],
        neck=[((0, .400, -.140), .104), ((0, .470, -.190), .094), ((0, .510, -.220), .086)], head=(.522, -.232, (.0800, .0780, .0900)), crown=(0, .548, -.215, .062),
        beak=dict(at=(0, .508, -.306), way=(0, -.12, -1), long=.092, wide=.056, deep=.062, hook=.06), eye=(.0700, .5400, -.2800, .0160),
        tail=dict(n=10, long=.300, wide=.056, fan=.13, rise=.02, roof=.30, fork=.05, cover=6), rump=(.400, .262),
        fold=dict(P=[(.066, .408, -.160), (.128, .398, -.036), (.132, .394, .030), (.104, .388, .130)], high=[.030, .082, .086, .052], secondaries=(5, .250, .070), tertials=(3, .250, .085), primaries=(5, .28, .050), back=(.040, .412, .430), slope=.06, tilt=.35),
        wing=dict(lead=[(0, -.05), (.25, -.11), (.45, -.15), (.72, -.10), (1, .06)], wrist=.44, hand=.74, chord=.330, hand_long=(.31, .40), primaries=9, secondaries=7, fan=1.12, covers=11, point=.40, pwide=.082, swide=.115),
        leg=dict(hip=(.050, .270, .010), ankle=(.056, .135, .030), sole=(.058, 0, -.010), r=.0092, toe=.082, back=.66, thigh=260, nail=2.8)),
    'pigeon': dict(
        body=[(-.26, .405, .066, .060, .064), (-.19, .385, .118, .098, .116), (-.07, .372, .144, .112, .142), (.06, .378, .126, .102, .126), (.18, .402, .084, .076, .090), (.30, .430, .044, .040, .046)],
        neck=[((0, .425, -.180), .104), ((0, .515, -.245), .076), ((0, .570, -.280), .056)], head=(.592, -.298, (.0460, .0480, .0580)), crown=(0, .604, -.286, .036),
        beak=dict(at=(0, .582, -.346), way=(0, -.14, -1), long=.066, wide=.020, deep=.022, hook=.16), eye=(.0410, .6010, -.3190, .0118),
        tail=dict(n=12, long=.290, wide=.070, fan=.14, rise=-.02, roof=.30, cover=8), rump=(.430, .285),
        fold=dict(P=[(.070, .440, -.184), (.140, .422, -.050), (.146, .416, .030), (.112, .410, .150)], high=[.030, .090, .094, .056], secondaries=(6, .270, .074), tertials=(4, .260, .096), primaries=(6, .36, .058), back=(.040, .438, .520), slope=.05, tilt=.35),
        wing=dict(lead=[(0, -.05), (.25, -.12), (.44, -.17), (.70, -.11), (1, .08)], wrist=.44, hand=.76, chord=.300, hand_long=(.28, .43), primaries=10, secondaries=11, fan=1.20, covers=14, point=.55, pwide=.068, swide=.084),
        leg=dict(hip=(.056, .300, .020), ankle=(.060, .125, .036), sole=(.062, 0, .000), r=.0115, toe=.070, back=.56, thigh=280)),
}


def assise(s):
    """Une forme de base, avec les écarts d'une proposition : chaque clé remplace, les dictionnaires se complètent."""
    def join(a, b):
        out = dict(a)
        for k, v in b.items():
            out[k] = join(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
        return out
    return join(SHAPES[s['espece']], s.get('forme', {}))


def sens(g, s):
    """Le sens des plumes : du bec vers la queue ; leur longueur grandit vers l'arrière."""
    r = C.pelage.Reperes()
    k = s.get('plume', 1.0)
    hy, hz, _ = g['head']
    bx, by, bz = g['beak']['at']
    body = np.array(g['body'], float)
    small = s.get('duvet', .020) * k
    r.ligne([(0, by + .020, bz + .01), (0, hy + .055, hz), (0, (hy + body[1][1]) / 2 + .080, -.215), (0, body[1][1] + .095, -.120)], [small * .7, small, small * 1.6, small * 2.0], .055)
    r.ligne([(.030, by, bz + .01), (.052, hy, hz + .010), (.070, (hy + body[1][1]) / 2, -.225), (.095, body[1][1] + .040, -.130)], [small * .65, small, small * 1.5, small * 2.0], .055)
    r.ligne([(0, by - .030, bz + .02), (0, hy - .070, hz + .010), (0, body[0][1] - .020, -.290), (0, body[1][1] - .080, -.200)], [small * .7, small, small * 1.7, small * 2.1], .055)
    top = [(z, y + u) for z, y, w, u, d in body[1:]]
    low = [(z, y - d) for z, y, w, u, d in body[1:]]
    side = [(z, y, w) for z, y, w, u, d in body[1:]]
    n = len(top)
    r.ligne([(0, y, z) for z, y in top], np.linspace(.046, .066, n) * k, .10)
    r.ligne([(0, y, z) for z, y in low], np.linspace(.044, .070, n) * k, .10)
    r.ligne([(w, y, z) for z, y, w in side], np.linspace(.044, .066, n) * k, .10)
    return r


def corps(g, s):
    f = vol((-.19, .19), (.14, .72), (-.46, .36), .0046)
    B = np.array(g['body'], float)
    f.loft([(0, y, z) for z, y, *_ in B], B[:, 2], B[:, 3], B[:, 4], .02, 44)
    neck = g['neck']
    f.path([q for q, _ in neck], [r for _, r in neck], .05, 24)
    hy, hz, r = g['head']
    f.ell((0, hy, hz), r, .035)
    x, y, z, r = g['crown']
    f.ell((x, y, z), (r, r * .75, r * 1.25), .03)
    ex, ey, ez, er = g['eye']
    f.ell((ex * .90, ey, ez), (er * 1.3, er * 1.5, er * 1.7), .012, both=True)                 # la joue se creuse autour de l'œil
    f.ell((ex + er * .15, ey, ez), (er * .96,) * 3, .003, None, 'cut', both=True)
    bk = g['beak']
    at, d = np.array(bk['at'], float), L.unit(bk['way'])
    f.path([at - d * .055, at + d * .004], [bk['deep'] * .66, bk['deep'] * .50], .022, 12)
    if 'sculpt' in s:
        s['sculpt'](f, g)
    return f


RANKS = {'p': 0, 's': 1, 't': 2, 'c0': 0, 'c1': 1, 'u': 0}          # la variante de chaque rang de grandes plumes


def oiseau(folder, name, s, element):
    kind = s['espece']
    g = assise(s)
    S = np.array(SHOULDER)
    b = C.Modele(folder, name, {'corps': (0, 0, 0), 'pliees': (0, 0, 0), 'aile_d': S, 'aile_g': S * [-1, 1, 1], 'pattes': (0, 0, 0)}, .22)
    guide, trunk = sens(g, s), corps(g, s)
    body, wing = s['corps'], s['aile']
    size, tail = .050 * s.get('plume', 1.0), {'tones': s.get('queue', lambda i, q: 0), **g['tail']}
    for key, cards, long, wide in (('remige', s['remiges'], .40, .075), ('couverture', s['couvertures'], .15, .10), ('dessous', s['dessous'], .17, .12), ('rectrice', s['rectrices'], tail['long'], tail['wide'])):
        b.swatches[key] = cards.carte(long, wide, res=s.get('fin', 1.0) * (.75 if key == 'rectrice' and long > .35 else 1.0), barb=.0030)
    b.swatches['plume'] = body.carte(.075, .055, res=1.0, barb=.0024)
    hz = g['head'][1]
    head = lambda q: L.step(hz + .10, hz + .03, q[:, 2])
    look = dict(deep=s.get('creux', .66), tones=.10, down=.030)
    big = O.emplumer(b, 'corps', 'corps', trunk, guide, body, s.get('tris', 1500), skin=s.get('peau'), dense=lambda q: 1.0 + .5 * head(q), thin=lambda q: 1 - .45 * head(q), barb=.0022,
                     plum=dict(soft=.036, lift=.075, **s.get('plum', {})), **look)
    e = {'lift': .10, 'nuque': 0, 'gorge': 0, 'ventre': 0, 'croupe': 0, 'point': .15, 'long': 1.15, **s.get('ebouriffe', {})}                 # plumes qui dépassent
    O.bordures(b, 'gorge', 'corps', big, guide, body, .036, lambda q, n: L.step(-.13, -.20, q[:, 2]) * L.step(.47, .42, q[:, 1]) * e['gorge'], long=e['long'], lift=e['lift'], wide=.74, point=e['point'], seed=6)
    O.bordures(b, 'ventre', 'corps', big, guide, body, .046, lambda q, n: L.step(-.35, -.75, n[:, 1]) * L.step(.08, .13, q[:, 2]) * e['ventre'], long=1.1, lift=e['lift'], wide=.80, seed=7)
    if e['nuque']:
        O.bordures(b, 'nuque', 'corps', big, guide, body, .026, lambda q, n: C.near(q, (0, g['head'][0] + .005, hz + .075), (.062, .060, .060), .5) * e['nuque'], long=1.7, lift=e['lift'] * 1.7, wide=.50, point=.8, seed=8)
    O.bordures(b, 'croupe', 'corps', big, guide, body, .042, lambda q, n: L.step(.20, .25, q[:, 2]) * e['croupe'], long=1.25, lift=.05, wide=.80, seed=9)
    bk = {**g['beak'], **s['bec']}
    O.bec(b, 'corps', bk.pop('at'), bk.pop('way'), (0, 1, 0), bk.pop('long'), bk.pop('wide'), bk.pop('deep'), tris=s.get('bec_tris', 260), **bk)
    ex, ey, ez, er = g['eye']
    eye = s.get('regard', (1.0, .06, -.42))
    O.oeil(b, 'corps', [((k * ex, ey, ez), (k * eye[0], eye[1], eye[2])) for k in (1, -1)], er, O.iris(*s['oeil']), lid=s.get('paupiere', (52, 44, 40)))
    O.queue(b, 'corps', g['rump'], tail)
    tone = s.get('rangs', lambda kind, i, q: RANKS[kind])
    fold = {'tones': tone, 'look': dict(deep=s.get('creux_aile', .56)), **g['fold']}
    shut = Livree(lambda q: wing.fond(C.Plume(**{**q.__dict__, 'N': np.broadcast_to(np.array([0, 1, 0], F), q.N.shape)})), wing.motif, wing.palette)   # fermée, l'aile ne montre que son dessus
    for k in (1, -1):
        O.aile_pliee(b, 'pliees', k, fold['P'], fold, shut, size, big[1])
    w = {'tones': tone, 'look': dict(deep=s.get('creux_aile', .56)), **g['wing']}
    w['long'] = ((SPAN[kind] / 2 / SIZE[kind] - SHOULDER[0]) - w['hand_long'][1] * math.sin(w['fan'])) / w['hand']
    for k, piece in ((1, 'aile_d'), (-1, 'aile_g')):
        O.aile(b, piece, k, (k * SHOULDER[0], SHOULDER[1], 0), w, wing, size)
    leg = {**g['leg'], **s['patte']}
    for k, side in ((1, 'd'), (-1, 'g')):
        m = np.array([k, 1, 1])
        O.patte(b, 'pattes', np.array(leg['hip']) * m, np.array(leg['ankle']) * m, np.array(leg['sole']) * m, leg, side, (guide_cuisse(leg, k), s.get('cuisse', body), leg.get('girth', .042)))
    if leg.get('webbed'):
        b.swatches['palme'] = T.Swatch(M.fin_tile(*leg['web'], 3, 3), .08, .06, .9, unit=True)
    if 'after' in s:
        s['after'](b, big, g, s, leg)
    b.finish(512 if C.DRAFT else 1024)
    size = SIZE[kind]
    C.fiche(b, s['titre'], s['texte'], poses(b, g), element=element, taille=size, tete=[0, g['head'][0] * size, g['head'][1] * size, .10 * size / .56])
    return b


def guide_cuisse(leg, k):
    r = C.pelage.Reperes()
    hip, ankle = (np.array(leg[n], float) * [k, 1, 1] for n in ('hip', 'ankle'))
    w = leg.get('girth', .042)
    for dx, dz in ((w, 0), (-w, 0), (0, w), (0, -w)):
        r.ligne([hip + [dx, .03, dz], hip * .5 + ankle * .5 + [dx * .7, 0, dz * .7], ankle + [dx * .25, .02, dz * .25]], [.042, .036, .024], .05)
    return r


def poses(b, g):
    """Posé (repos), et en vol : ailes hautes, à plat, basses, plané ; les pattes repliées sous la queue."""
    I = np.eye(3)
    S = np.array(SHOULDER)
    out = {'repos': {'corps': (I, (0, 0, 0)), 'pliees': (I, (0, 0, 0)), 'pattes': (I, (0, 0, 0))}}
    hip = np.array([0, g['leg']['hip'][1], g['leg']['hip'][2]])
    R_ = C.tourner((1, 0, 0), -1.45)                                                             # vers l'arrière, sous la queue
    legs = (R_, hip + np.array([0, .015, .03]) - R_ @ hip)
    for name, a, sweep in (('haut', .85, .05), ('plane', .16, 0.0), ('plat', -.02, .02), ('bas', -.55, .06)):
        out[name] = {'corps': (I, (0, 0, 0)), 'pattes': legs}
        for k, piece in ((1, 'aile_d'), (-1, 'aile_g')):
            out[name][piece] = (C.tourner((0, 0, 1), k * a) @ C.tourner((0, 1, 0), -k * sweep), S * [k, 1, 1])
    return out


# --- Livrées ----------------------------------------------------------------------------------------------------------------------

def bruit(P, freq=9, seed=3):
    return np.clip(.5 + .9 * L.fbm(P, freq, 3, seed), 0, 1)


def calotte(P, g, grow=1.0):
    """1 sur la tête (le crâne et les joues), 0 sur le cou."""
    hy, hz, r = g['head']
    d = np.linalg.norm((P - np.array([0, hy, hz], F)) / (np.array(r, F) * F(1.30 * grow)), axis=1)
    return np.maximum(L.step(1.08, .92, d), L.step(hz - .01, hz - .03, P[:, 2]))


def haut(P, g):
    """Hauteur sur le corps : 0 à mi-flanc, 1 sur l'échine, -1 sous le ventre."""
    z, y, _, up, down = np.array(g['body'], F).T
    v = P[:, 1] - np.interp(P[:, 2], z, y).astype(F)
    return np.where(v > 0, v / np.interp(P[:, 2], z, up).astype(F), v / np.interp(P[:, 2], z, down).astype(F))


def dos(P, g, low=.35, soft=.15, start=-.215, end=.24):
    """1 sur le dessus du dos, entre le cou et le croupion."""
    return L.step(low, low + .25, haut(P, g) + soft * L.fbm(P, 20, 2, 4)) * L.step(start, start + .04, P[:, 2]) * L.step(end, end - .04, P[:, 2])


def lustre(P, a, b, seed=5, freq=16):
    """Reflet de plume noire : deux teintes qui se partagent la courbe du corps."""
    return L.mix(a, b, L.step(-.25, .35, L.fbm(P, freq, 2, seed) + .5 * np.sin(P[:, 1] * 40 + P[:, 2] * 22)))


def uni(palette, motif, fond=None):
    """Livrée d'une aile : les fonds de palette, mêlés ; claire dessous si fond le dit."""
    return Livree(fond or (lambda q: L.mix(palette[0], palette[-1], bruit(q.P, 12))), motif, palette)


def deux_faces(top, under, motif):
    """Aile sombre dessus, claire dessous."""
    return Livree(lambda q: L.mix(L.mix(top[0], top[-1], bruit(q.P, 12)), under, L.step(.05, -.35, q.N[:, 1])), motif, [*top, under])


# 136.1 : Fer des brumes

def goeland(g):
    white, dirty, slate, black = (150, 146, 137), (116, 111, 102), (50, 50, 54), (30, 30, 33)

    def fond(q):
        c = L.mix(dirty, white, L.step(.10, .7, bruit(q.P)))
        c = L.mix(c, slate, dos(q.P, g))
        streak = L.step(.12, .50, L.fbm(q.P * np.array([1.6, .7, .7], F), 38, 2, 7)) * L.step(-.17, -.23, q.P[:, 2])
        return L.mix(c, (106, 100, 92), streak * .45)
    edge = ((168, 164, 154), .80, .9)
    return dict(
        corps=Livree(fond, simple(.86, 1.08, rim=((186, 182, 172), .84, .25)), [white, dirty, slate, (132, 127, 118)]),
        aile=deux_faces([slate, black], (142, 138, 130), simple(.80, 1.14, rim=((92, 92, 96), .82, .40))),
        remiges=Cartes(((32, 32, 35), suite(simple(.85, 1.05), bande((172, 168, 158), .86, .95, .02), bande((26, 26, 28), .97, 1.1, .02))), ((58, 58, 62), suite(simple(.82, 1.08), bande((170, 166, 156), .86, 1.1, .03))),
                       ((48, 48, 52), simple(.8, 1.12, rim=edge))),
        couvertures=Cartes(((52, 52, 56), simple(.78, 1.14, rim=((94, 94, 98), .80, .5))), ((60, 60, 64), simple(.78, 1.14, rim=((102, 102, 106), .80, .5)))),
        dessous=Cartes(((150, 146, 138), simple(.80, 1.05)),), rectrices=Cartes(((172, 168, 158), suite(simple(.84, 1.05), bande((60, 58, 58), .80, .92, .03, .5))),),
        bec=dict(colors=((186, 142, 48), (150, 104, 36)), spot=((150, 34, 22), .70, .10), hook=.18), oeil=((178, 150, 78), (128, 100, 44), .40), paupiere=(104, 54, 34),
        patte=dict(colors=((138, 100, 90), (94, 64, 58)), web=((104, 70, 64), (134, 96, 86), (112, 76, 68), (96, 62, 56)), claw=(60, 52, 48)), ebouriffe=dict(lift=.13))


def mantelee(g):
    ash, dust, black, blue = (108, 101, 92), (82, 76, 69), (28, 26, 27), (40, 40, 48)

    def fond(q):
        P = q.P
        c = L.mix(dust, ash, bruit(P, 8))
        bib = L.step(.070, .040, np.abs(P[:, 0]) + .03 * L.fbm(P, 24, 2, 6)) * L.step(-.185, -.215, P[:, 2]) * L.step(.52, .48, P[:, 1])
        dark = np.maximum(np.maximum(calotte(P, g, 1.12), bib), L.step(.24, .275, P[:, 2]))
        return L.mix(c, lustre(P, black, blue), dark)
    gloss = simple(.70, 1.20, rim=((62, 62, 72), .78, .5))
    return dict(
        corps=Livree(fond, simple(.80, 1.10, rim=((134, 127, 116), .80, .18)), [ash, dust, black, blue]), cuisse=Livree(lambda q: lustre(q.P, black, blue), gloss, [black, blue]),
        aile=uni([black, blue], gloss), remiges=Cartes(((27, 25, 27), gloss), ((32, 31, 35), gloss), ((36, 35, 41), gloss)), couvertures=Cartes(((31, 30, 34), gloss), ((36, 36, 43), gloss)),
        dessous=Cartes(((46, 45, 50), simple(.8, 1.1)),), rectrices=Cartes(((28, 28, 33), gloss),),
        bec=dict(colors=((58, 55, 56), (32, 30, 32)), tip=((92, 88, 84), .72), hook=.16), oeil=((84, 58, 38), (46, 32, 24), .56), paupiere=(34, 31, 33), patte=dict(colors=((62, 58, 58), (32, 30, 31)), claw=(50, 46, 46)),
        ebouriffe=dict(lift=.20, nuque=1), creux_aile=.50)


def suie(g):
    brown, soot, grey, black, rust = (84, 62, 45), (56, 49, 45), (112, 104, 94), (30, 27, 26), (106, 66, 40)

    def fond(q):
        P, x, y, z = q.P, np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
        hy, hz, _ = g['head']
        c = L.mix(grey, (94, 86, 77), bruit(P, 9))
        c = L.mix(c, brown, dos(P, g, .10, .20, -.19, .40))
        top = L.step(hy + .010, hy + .030, y) * L.step(-.10, -.14, z)
        c = L.mix(c, soot, top)
        c = L.mix(c, rust, L.step(.030, .055, x) * L.step(hy - .030, hy, y) * L.step(hz + .02, hz + .05, z) * L.step(-.08, -.12, z))
        bib = L.step(.052, .034, x + .02 * L.fbm(P, 30, 2, 6)) * L.step(hy - .030, hy - .050, y) * L.step(-.15, -.18, z) * L.step(.33, .37, y)
        mask = C.near(P, (.050, hy + .004, hz - .062), (.040, .018, .030), .5, True)
        return L.mix(c, black, np.maximum(bib, mask))
    dark = simple(.80, 1.10, rim=((128, 92, 60), .62, .75), line=((26, 22, 20), .40, .85))
    back = lambda q, h: np.where((dos(q.P, g, .10, .20, -.19, .40) > .5)[:, None], dark(q, h), simple(.82, 1.08)(q, h))
    return dict(
        corps=Livree(fond, back, [grey, brown, soot, black, rust]), aile=uni([(74, 55, 41), (98, 68, 44)], dark),
        remiges=Cartes(((52, 43, 37), simple(.82, 1.08, rim=((112, 88, 64), .74, .7))), ((56, 45, 38), simple(.82, 1.08, rim=((124, 86, 54), .66, .8))), ((50, 41, 35), simple(.84, 1.06, rim=((138, 98, 62), .62, .85)))),
        couvertures=Cartes(((54, 43, 36), suite(simple(.84, 1.08, rim=((122, 82, 50), .64, .8)))), ((58, 45, 37), suite(simple(.84, 1.06), bande((150, 140, 122), .74, 1.1, .05)))),
        dessous=Cartes(((112, 105, 96), simple(.82, 1.06)),), rectrices=Cartes(((54, 45, 39), simple(.82, 1.08, rim=((104, 84, 64), .72, .7))),),
        bec=dict(colors=((58, 53, 50), (40, 36, 35)), hook=.06), oeil=((60, 42, 30), (36, 26, 21), .60), paupiere=(38, 33, 31), patte=dict(colors=((118, 88, 74), (74, 54, 46)), claw=(52, 45, 41)),
        ebouriffe=dict(lift=.20, nuque=1), plume=1.12)


def biset(g):
    slate, pale, dark, green, wine = (74, 76, 82), (92, 93, 97), (52, 54, 60), (30, 52, 45), (60, 38, 56)

    def fond(q):
        P, y, z = q.P, q.P[:, 1], q.P[:, 2]
        c = L.mix(slate, (70, 72, 78), bruit(P, 8))
        c = L.mix(c, pale, L.step(.12, .18, z) * L.step(.40, .44, y))
        neck = L.step(-.10, -.16, z) * L.step(.385, .43, y) * (1 - calotte(P, g, 1.05))
        c = L.mix(c, L.mix(green, wine, L.step(-.15, .25, np.sin(y * 62 + 5 * L.fbm(P, 12, 2, 3)))), neck)
        return L.mix(c, dark, calotte(P, g))
    plain = simple(.82, 1.12, rim=((116, 118, 124), .82, .3))
    bar = lambda a, b_: suite(plain, bande((30, 30, 34), a, b_, .03, .95))

    def wing(q):
        return L.mix((84, 86, 91), (72, 74, 79), bruit(q.P, 11))
    return dict(
        corps=Livree(fond, simple(.78, 1.14, rim=((120, 122, 126), .82, .22)), [slate, pale, dark, green, wine]), aile=Livree(wing, plain, [(84, 86, 91), (72, 74, 79)]),
        remiges=Cartes(((58, 59, 65), simple(.8, 1.1, rim=((88, 90, 96), .8, .5))), ((78, 80, 85), bar(.62, .80)), ((80, 82, 87), bar(.58, .80))), couvertures=Cartes(((82, 84, 89), bar(.62, .92)), ((84, 86, 91), plain)),
        dessous=Cartes(((132, 131, 128), simple(.84, 1.05)),), rectrices=Cartes(((78, 80, 86), suite(plain, bande((32, 32, 36), .74, .92, .03, .95))),),
        bec=dict(colors=((62, 58, 58), (48, 45, 46)), cire=((150, 144, 132), .30), hook=.20), oeil=((176, 84, 30), (128, 48, 18), .42), paupiere=(112, 100, 92),
        patte=dict(colors=((108, 52, 46), (70, 34, 31)), claw=(50, 44, 42)), creux_aile=.68)


# 136.2 : Guilde des hauts bourgs

def rieuse(g):
    white, pearl, hood = (144, 141, 134), (92, 97, 104), (50, 34, 27)

    def fond(q):
        P = q.P
        c = L.mix((140, 137, 130), white, bruit(P))
        c = L.mix(c, pearl, dos(P, g, .20))
        y, z = P[:, 1], P[:, 2]
        hy, hz, _ = g['head']
        return L.mix(c, L.mix(hood, (38, 27, 23), bruit(P, 14)), L.step(hz + .055, hz + .035, z - .35 * (y - hy) + .010 * L.fbm(P, 26, 2, 3)))
    soft = simple(.90, 1.06, rim=((139, 143, 148), .84, .35))
    return dict(
        corps=Livree(fond, simple(.90, 1.06), [white, pearl, hood]), aile=deux_faces([pearl, (100, 105, 111)], (148, 146, 141), soft),
        remiges=Cartes(((144, 144, 143), suite(simple(.90, 1.04), bande((30, 29, 32), .80, 1.1, .02))), ((98, 103, 109), suite(soft, bande((151, 149, 144), .84, 1.1, .03))), ((94, 99, 106), soft)),
        couvertures=Cartes(((96, 101, 108), soft), ((100, 105, 111), soft)), dessous=Cartes(((146, 144, 139), simple(.88, 1.04)),), rectrices=Cartes(((158, 155, 149), simple(.90, 1.05)),),
        bec=dict(colors=((108, 32, 26), (80, 24, 22)), tip=((56, 18, 18), .78)), oeil=((70, 44, 32), (44, 28, 22), .60), paupiere=(156, 153, 144),
        patte=dict(colors=((108, 34, 27), (72, 23, 21)), web=((82, 26, 22), (110, 38, 30), (88, 28, 24), (74, 22, 20)), claw=(42, 34, 32)), ebouriffe=dict(lift=.05, long=1.0), creux=.78)


def pie(g):
    black, violet, white, teal, blue = (25, 24, 28), (36, 32, 46), (146, 143, 136), (22, 46, 50), (28, 38, 60)

    def fond(q):
        P, x, y, z = q.P, np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
        c = lustre(P, black, violet)
        low = L.step(.405, .375, y + .012 * L.fbm(P, 18, 2, 4)) * L.step(-.170, -.130, z) * L.step(.21, .18, z)
        side = L.step(.085, .105, x) * L.step(-.14, -.10, z) * L.step(.10, .06, z)
        return L.mix(c, white, np.maximum(low, side))
    gloss = simple(.66, 1.24, rim=((50, 62, 82), .76, .45))

    def epaulette(q):                                                                          # la tache blanche des épaules, ouverte ou pliée
        P = q.P
        return L.mix(lustre(P, black, blue, freq=10), white, L.step(.458, .474, P[:, 1] + .008 * L.fbm(P, 30, 2, 3)) * C.band(P[:, 2], -.13, .055, .02) * L.step(.26, .22, np.abs(P[:, 0])))
    sheen = lambda a, b_: (lambda q, h: L.mix(np.asarray(a, F) * (.70 + .5 * L.step(.1, .9, q.s))[:, None], np.asarray(b_, F) * (.70 + .5 * L.step(.1, .9, q.s))[:, None], L.step(-.3, .5, q.x)))
    return dict(
        corps=Livree(fond, simple(.80, 1.12), [black, violet, white]), cuisse=Livree(lambda q: lustre(q.P, black, violet), gloss, [black, violet]), aile=Livree(epaulette, gloss, [black, blue, white]),
        remiges=Cartes(((34, 34, 40), suite(simple(.8, 1.1), bande((153, 150, 143), .22, .84, .04, 1.0, 1))), (blue, sheen(blue, teal)), ((32, 34, 46), gloss)), couvertures=Cartes((blue, sheen((26, 32, 50), blue)), ((153, 150, 143), simple(.86, 1.05))),
        dessous=Cartes(((44, 44, 50), simple(.8, 1.1)),), rectrices=Cartes((teal, suite(sheen(teal, (26, 56, 46)), bande((42, 33, 56), .74, .92, .06, .8))), (blue, suite(sheen(blue, teal), bande((44, 34, 58), .74, .92, .06, .8)))), queue=lambda i, q: i % 2,
        bec=dict(colors=((44, 41, 43), (28, 26, 29)), hook=.12), oeil=((58, 40, 30), (32, 23, 20), .58), paupiere=(30, 28, 31), patte=dict(colors=((52, 49, 51), (28, 27, 29)), claw=(44, 41, 41)), ebouriffe=dict(lift=.08), creux_aile=.52,
        forme=dict(body=[(-.27, .425, .052, .051, .054), (-.20, .412, .090, .080, .096), (-.08, .400, .116, .095, .126), (.06, .405, .108, .091, .118), (.18, .425, .078, .072, .086), (.30, .450, .044, .040, .048)],
                   beak=dict(long=.116, wide=.038, deep=.045), tail=dict(long=.500, wide=.082, fan=.16, fork=-.85, rise=.08, roof=.45, cover=8), wing=dict(chord=.315, hand_long=(.28, .37), primaries=9, secondaries=10),
                   fold=dict(primaries=(5, .30, .062), back=(.045, .455, .470), secondaries=(6, .270, .076))))


def chardonneret(g):
    tan, white, red, black, gold, buff = (112, 82, 54), (144, 139, 128), (108, 30, 25), (28, 26, 27), (156, 118, 32), (134, 107, 76)

    def fond(q):
        P, x, y, z = q.P, np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
        hy, hz, _ = g['head']
        c = np.full((len(P), 3), white, F)
        c = L.mix(c, buff, L.step(.045, .075, x) * L.step(-.05, -.12, z) * L.step(.29, .33, y) * L.step(.47, .43, y))
        c = L.mix(c, tan, dos(P, g, .05, .20, -.20, .235))
        c = L.mix(c, white, calotte(P, g, 1.02))
        nape = L.step(hy + .030, hy + .048, y + .20 * (z - hz)) + L.step(.034, .052, x) * L.step(hz + .040, hz + .056, z) * L.step(hz + .110, hz + .092, z) * L.step(hy - .055, hy - .030, y)
        c = L.mix(c, black, np.clip(nape, 0, 1) * L.step(-.10, -.135, z))
        face = L.step(hz - .030, hz - .046, z - .10 * np.abs(y - hy) + .006 * L.fbm(P, 40, 2, 5)) * L.step(hy + .064, hy + .050, y) * L.step(hy - .082, hy - .062, y + .010 * L.fbm(P, 30, 2, 7))
        c = L.mix(c, red, face)
        return L.mix(c, black, C.near(P, (.034, hy - .008, hz - .080), (.030, .012, .016), .5, True) * .9)
    ink = simple(.80, 1.12, rim=((58, 54, 54), .80, .4))
    flash = suite(ink, bande(gold, .16, .52, .03), bande((151, 146, 134), .90, 1.1, .03))
    return dict(
        corps=Livree(fond, simple(.86, 1.08), [white, buff, tan, red, black]), aile=uni([black, (42, 38, 37)], ink), remiges=Cartes(((30, 28, 29), flash), ((30, 28, 29), flash), ((34, 31, 31), suite(ink, bande((151, 146, 134), .86, 1.1, .03)))),
        couvertures=Cartes((gold, simple(.80, 1.08)), ((32, 30, 30), ink)), dessous=Cartes(((153, 146, 131), simple(.86, 1.05)),), rectrices=Cartes(((30, 28, 29), suite(ink, bande((151, 146, 134), .70, .84, .03, .9, 1))),),
        bec=dict(colors=((171, 149, 128), (164, 134, 112)), tip=((70, 58, 54), .84), hook=.03), oeil=((58, 40, 30), (34, 24, 20), .60), paupiere=(48, 24, 22), patte=dict(colors=((166, 130, 112), (112, 82, 70)), claw=(84, 70, 60)), ebouriffe=dict(lift=.07, long=1.0), creux=.78,
        forme=dict(beak=dict(long=.112, wide=.046, deep=.050), tail=dict(fork=.35)))


def messager(b, big, g, s, leg):
    """Bague et porte-message de laiton à la patte droite, noués d'un fil rouge."""
    b.swatches['metal_laiton'] = T.Swatch(C.metal(*C.LAITON), .10, .08, 1.0, wrap=True, lie='across')
    b.swatches['fil'] = T.Swatch(M.flat_tile((96, 20, 18), (142, 36, 28), 3), .04, .02, .8, unit=True)
    ankle, sole = np.array(leg['ankle'], float), np.array(leg['sole'], float)
    bag, r = L.Kitbag(), leg['r']
    ax = L.unit(ankle - sole)
    for q in (.40, .62):
        c = sole * (1 - q) + ankle * q
        u = L.unit(np.cross(ax, [0, 0, 1.0]))
        w = np.cross(ax, u)
        a = np.arange(12) / 12 * math.tau
        K.closed_tube(bag, 'fil' if q > .5 else 'metal_laiton', c + r * 1.32 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w), r * (.22 if q > .5 else .34), 5, ax)
    c = sole * .46 + ankle * .54 + np.array([r * 2.3, 0, -r * .2])
    L.tube(bag, 'metal_laiton', [c - ax * r * 2.9, c - ax * r * 2.7, c + ax * r * 2.4, c + ax * r * 2.6], [r * .9, r * 1.05, r * 1.05, r * .5], 10)
    L.tube(bag, 'metal_laiton', [c + ax * r * 2.3, c + ax * r * 3.1, c + ax * r * 3.3], [r * 1.25, r * 1.2, r * .4], 10)
    b.bag('pattes', bag, angle=45)


def croupion(f, g):
    """Le croupion se relève et porte l'éventail."""
    f.path([(0, .415, .170), (0, .440, .235), (0, .490, .268)], [.074, .060, .034], .045, 18)


def paon(g):
    white, cream = (142, 139, 131), (120, 114, 103)
    fond = lambda q: L.mix(cream, white, L.step(.1, .7, bruit(q.P, 8)))
    snow = simple(.80, 1.10, rim=((156, 153, 146), .82, .4))
    return dict(
        corps=Livree(fond, snow, [white, cream]), aile=uni([white, (149, 145, 136)], snow), remiges=Cartes((white, snow), (white, snow), (white, snow)), couvertures=Cartes((white, snow), (white, snow)), dessous=Cartes(((148, 144, 135), snow),),
        rectrices=Cartes((white, snow), ((153, 149, 140), snow)), queue=lambda i, q: i % 2, bec=dict(colors=((176, 132, 112), (150, 104, 88)), cire=((158, 149, 139), .30)), oeil=((92, 48, 30), (54, 28, 20), .52), paupiere=(150, 98, 88),
        patte=dict(colors=((122, 62, 54), (82, 40, 36)), claw=(124, 108, 96), girth=.050), creux=.62, creux_aile=.58, sculpt=croupion, after=messager, plume=1.08,
        forme=dict(neck=[((0, .430, -.170), .112), ((0, .530, -.225), .078), ((0, .590, -.225), .056)], head=(.612, -.238, (.0450, .0470, .0570)), crown=(0, .624, -.226, .036), eye=(.0400, .6200, -.2590, .0116), beak=dict(at=(0, .602, -.286), way=(0, -.30, -1)),
                   tail=dict(n=26, long=.330, wide=.088, fan=1.28, rise=1.02, roof=.0, cover=0, bow=-.05, segs=4, root=.045), rump=(.440, .255), fold=dict(primaries=(5, .30, .058), back=(.075, .395, .470), slope=.12)))


# 136.3 : Os, corne et mer

def sterne(g):
    white, grey, cap = (140, 139, 135), (100, 106, 113), (27, 27, 30)

    def fond(q):
        P, y, z = q.P, q.P[:, 1], q.P[:, 2]
        hy, hz, _ = g['head']
        c = L.mix((143, 143, 141), white, bruit(P))
        c = L.mix(c, grey, dos(P, g))
        return L.mix(c, cap, L.step(hy - .008, hy + .002, y + .12 * (z - hz) + .004 * L.fbm(P, 40, 2, 3)) * L.step(hz + .135, hz + .110, z))
    soft = simple(.90, 1.06, rim=((148, 153, 157), .84, .4))
    return dict(
        corps=Livree(fond, simple(.90, 1.06), [white, grey, cap]), aile=deux_faces([grey, (106, 112, 118)], (153, 152, 148), soft), remiges=Cartes(((96, 102, 109), suite(simple(.90, 1.04), bande((62, 64, 70), .86, 1.1, .04, .8))), ((106, 112, 118), suite(soft, bande((156, 155, 151), .84, 1.1, .03))), (grey, soft)),
        couvertures=Cartes((grey, soft), ((108, 114, 120), soft)), dessous=Cartes(((154, 154, 149), simple(.90, 1.04)),), rectrices=Cartes((white, simple(.92, 1.05)),), bec=dict(colors=((122, 42, 28), (96, 32, 24)), tip=((36, 29, 29), .70), hook=.05), oeil=((52, 38, 32), (32, 24, 22), .60),
        paupiere=(30, 30, 33), patte=dict(colors=((116, 42, 29), (78, 28, 22)), web=((84, 30, 22), (112, 44, 30), (90, 33, 24), (76, 26, 20)), claw=(40, 34, 33), thigh=240), ebouriffe=dict(lift=.05, long=1.0), creux=.80,
        forme=dict(body=[(-.28, .420, .044, .044, .048), (-.20, .414, .080, .070, .084), (-.08, .410, .104, .084, .110), (.06, .416, .096, .080, .104), (.18, .432, .068, .062, .076), (.30, .450, .038, .036, .042)],
                   neck=[((0, .440, -.185), .076), ((0, .512, -.275), .062), ((0, .560, -.335), .054)], head=(.575, -.350, (.0500, .0490, .0720)), crown=(0, .594, -.336, .038), eye=(.0435, .5860, -.3860, .0105),
                   beak=dict(at=(0, .566, -.410), way=(0, -.06, -1), long=.140, wide=.024, deep=.027), tail=dict(n=12, long=.300, wide=.050, fan=.20, fork=1.35, cover=8, point=.9, roof=.15),
                   fold=dict(high=[.044, .076, .044], secondaries=(6, .250, .062), primaries=(6, .52, .048), back=(.016, .474, .680), point=.9), wing=dict(chord=.225, hand_long=(.24, .50), pwide=.052, swide=.068, point=.92, fan=1.30, covers=15),
                   leg=dict(hip=(.046, .345, .030), ankle=(.054, .172, .038), sole=(.056, 0, .004), r=.0092, toe=.066), rump=(.450, .285)))


def crave(g):
    black, green, violet = (25, 24, 27), (26, 38, 38), (35, 30, 42)
    gloss = simple(.64, 1.26, rim=((50, 60, 64), .76, .45))
    fond = lambda q: L.mix(lustre(q.P, black, violet), green, L.step(.1, .5, L.fbm(q.P, 7, 2, 9)) * .6)
    return dict(
        corps=Livree(fond, gloss, [black, green, violet]), aile=Livree(lambda q: lustre(q.P, black, green, freq=10), gloss, [black, green]), remiges=Cartes(((26, 26, 30), gloss), ((27, 32, 35), gloss), ((30, 34, 39), gloss)), couvertures=Cartes(((28, 36, 38), gloss), ((32, 36, 43), gloss)),
        dessous=Cartes(((40, 40, 45), simple(.8, 1.1)),), rectrices=Cartes(((27, 32, 38), gloss),), bec=dict(colors=((124, 40, 27), (98, 31, 23)), hook=.27, nostril=.16, taper=.62), oeil=((72, 44, 32), (40, 26, 22), .56), paupiere=(84, 32, 25),
        patte=dict(colors=((118, 42, 29), (78, 28, 23)), claw=(44, 38, 37)), ebouriffe=dict(lift=.10, nuque=0), creux=.60, creux_aile=.50,
        forme=dict(beak=dict(way=(0, .02, -1), long=.176, wide=.028, deep=.033), head=(.600, -.325, (.0550, .0560, .0720)), eye=(.0480, .6120, -.3560, .0118), wing=dict(chord=.36, open=.80, pwide=.080)))


def bruant(g):
    white, sand, rust, black, grey = (140, 134, 122), (136, 112, 82), (116, 84, 55), (30, 28, 29), (100, 87, 73)

    def fond(q):
        P, x, y, z = q.P, np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
        hy, hz, _ = g['head']
        c = np.full((len(P), 3), white, F)
        c = L.mix(c, sand, C.near(P, (.075, .400, -.175), (.050, .040, .050), .6, True) * .9)
        c = L.mix(c, grey, dos(P, g, .10, .20, -.19, .40))
        c = L.mix(c, rust, L.step(hy + .030, hy + .052, y) * L.step(-.10, -.14, z))
        return L.mix(c, rust, C.near(P, (.066, hy - .018, hz + .022), (.030, .022, .030), .6, True) * .85)
    back = simple(.86, 1.08, rim=((150, 132, 104), .58, .85), line=((38, 33, 31), .45, .85))
    motif = lambda q, h: np.where((dos(q.P, g, .10, .20, -.19, .40) > .5)[:, None], back(q, h), simple(.88, 1.06)(q, h))
    snow, ink = simple(.88, 1.05), simple(.82, 1.10, rim=((144, 134, 117), .80, .6))
    return dict(
        corps=Livree(fond, motif, [white, sand, rust, grey]), aile=uni([white, (122, 116, 105)], snow), remiges=Cartes(((32, 30, 31), suite(ink, bande((156, 150, 138), 0, .30, .04))), (white, suite(snow, bande((40, 36, 35), .80, .94, .03, .8, 1))), ((40, 36, 35), simple(.84, 1.06, rim=((178, 150, 112), .58, .9)))),
        couvertures=Cartes((white, snow), (white, snow)), dessous=Cartes(((151, 146, 136), snow),), rectrices=Cartes(((36, 33, 33), ink), (white, suite(snow, bande((40, 36, 35), .82, 1.1, .04, .8)))), queue=lambda i, q: 1 if abs(q) > .6 else 0,
        bec=dict(colors=((184, 146, 76), (150, 112, 56)), tip=((62, 52, 46), .78), hook=.05), oeil=((56, 40, 31), (33, 25, 21), .60), paupiere=(70, 58, 50), patte=dict(colors=((58, 52, 50), (30, 28, 28)), claw=(42, 38, 37)), ebouriffe=dict(lift=.12, long=1.2), creux=.78, plume=1.06,
        forme=dict(beak=dict(long=.080, wide=.046, deep=.050), tail=dict(fork=.35)))


def tourterelle(g):
    pink, blue, buff, belly, dark = (134, 103, 93), (96, 100, 110), (108, 87, 70), (138, 130, 118), (46, 40, 38)

    def fond(q):
        P, x, y, z = q.P, np.abs(q.P[:, 0]), q.P[:, 1], q.P[:, 2]
        hy, hz, _ = g['head']
        c = L.mix(pink, (118, 88, 80), bruit(P, 8))
        c = L.mix(c, belly, L.step(.365, .310, y) * L.step(-.16, -.06, z))
        c = L.mix(c, buff, dos(P, g))
        c = L.mix(c, blue, np.maximum(calotte(P, g, 1.15) * L.step(hy - .045, hy - .015, y), L.step(.20, .25, z) * L.step(.40, .43, y)))
        return L.mix(c, (30, 28, 30), collier(P))

    def collier(P):                                                                            # le demi-collier : plumes noires à bout blanc
        hy, hz, _ = g['head']
        return C.near(P, (.070, hy - .088, hz + .070), (.040, .036, .042), .30, True)

    def plumes(q, h):
        return L.mix(soft(q, h), (150, 146, 138), collier(q.P) * L.step(.62, .74, q.s))
    scale = simple(.92, 1.04, rim=((172, 110, 62), .60, .95), line=((40, 34, 32), .62, .75))
    soft = simple(.86, 1.08)
    return dict(
        corps=Livree(fond, plumes, [pink, blue, buff, belly]), aile=Livree(lambda q: L.mix((78, 60, 50), (92, 70, 56), bruit(q.P, 12)), scale, [(78, 60, 50), (92, 70, 56)]),
        remiges=Cartes(((62, 58, 58), simple(.84, 1.08, rim=((128, 116, 104), .80, .6))), ((86, 82, 82), simple(.84, 1.08, rim=((138, 124, 110), .80, .6))), ((74, 58, 50), scale)), couvertures=Cartes(((112, 114, 122), soft), ((78, 60, 50), scale)),
        dessous=Cartes(((118, 122, 132), soft),), rectrices=Cartes(((78, 74, 76), suite(soft, bande((156, 153, 146), .84, 1.1, .03))), ((98, 90, 84), soft)), queue=lambda i, q: 0 if abs(q) > .2 else 1,
        bec=dict(colors=((70, 64, 66), (56, 50, 52)), cire=((112, 86, 88), .28)), oeil=((168, 96, 34), (128, 62, 22), .42), paupiere=(98, 46, 40), patte=dict(colors=((116, 54, 50), (78, 36, 34)), claw=(56, 48, 47)), ebouriffe=dict(lift=.05, long=1.0), creux=.78,
        forme=dict(body=[(-.26, .405, .060, .055, .058), (-.19, .388, .106, .090, .106), (-.07, .378, .128, .102, .128), (.06, .385, .112, .094, .114), (.18, .408, .076, .070, .082), (.30, .432, .042, .038, .044)],
                   tail=dict(long=.360, wide=.072, fork=-.35, fan=.15)))


BIRDS = {
    '1-mouette': dict(espece='mouette', titre='Le goéland des brumes', texte='grand goéland au manteau noir, bec crochu taché de rouge', make=goeland),
    '1-corneille': dict(espece='corneille', titre='La corneille mantelée', texte='corneille ébouriffée, noire sous une cape de cendre', make=mantelee),
    '1-moineau': dict(espece='moineau', titre='Le moineau de suie', texte='moineau des cheminées, brun sali, bavette noire', make=suie),
    '1-pigeon': dict(espece='pigeon', titre='Le biset de la tour', texte="pigeon ardoise à deux barres noires, cou vert et lie-de-vin", make=biset),
    '2-mouette': dict(espece='mouette', titre='La mouette rieuse', texte='mouette perle au capuchon chocolat, bec et pattes rouges', make=rieuse,
                      forme=dict(head=(.590, -.335, (.0520, .0530, .0690)), crown=(0, .614, -.322, .042), eye=(.0455, .6040, -.3680, .0118), beak=dict(at=(0, .580, -.392), long=.100, wide=.026, deep=.029, hook=.09), leg=dict(r=.0098, toe=.074))),
    '2-corneille': dict(espece='corneille', titre='La pie des toits', texte='pie noire et blanche, ailes bleues et longue queue verte', make=pie),
    '2-moineau': dict(espece='moineau', titre='Le chardonneret', texte="petit oiseau au masque rouge, barre d'or sur l'aile", make=chardonneret),
    '2-pigeon': dict(espece='pigeon', titre='Le pigeon messager', texte='pigeon-paon blanc à la queue en éventail, porte-message de laiton', make=paon),
    '3-mouette': dict(espece='mouette', titre='La sterne des récifs', texte='sterne fine à calotte noire, bec corail, longue queue fourchue', make=sterne),
    '3-corneille': dict(espece='corneille', titre='Le crave des falaises', texte='oiseau noir à reflets, long bec rouge courbé et pattes rouges', make=crave),
    '3-moineau': dict(espece='moineau', titre='Le bruant des sables', texte='petit oiseau blanc et sable, ailes blanches à bout noir', make=bruant),
    '3-pigeon': dict(espece='pigeon', titre='La tourterelle des dunes', texte='tourterelle rose et bleue, dos écaillé de roux, collier rayé', make=tourterelle),
}
TITLES = {1: 'Les ailes de la brume', 2: 'Les ailes du bourg', 3: 'Les ailes du large'}
CHOIX = {'numero': 136, 'element': 'Les oiseaux et les poissons', 'choix': {k: {'titre': t, 'texte': ''} for k, t in TITLES.items()}}


def build(folder, key):
    if key.endswith('poisson'):
        import poisson
        return poisson.poisson(folder, '136-' + key, key, SIZE['poisson'], CHOIX['element'])
    s = dict(BIRDS[key])
    make = s.pop('make')
    looks = make(assise(s))
    own = s.pop('forme', {})
    s = {**looks, **s}
    for k, v in own.items():                                                                    # les écarts de la fiche passent par-dessus ceux de la livrée
        s.setdefault('forme', {})[k] = {**s['forme'].get(k, {}), **v} if isinstance(v, dict) else v
    return oiseau(folder, '136-' + key, s, CHOIX['element'])


if __name__ == '__main__':
    C.commande(build, ['%d-%s' % (k, kind) for k in (1, 2, 3) for kind in KINDS])
