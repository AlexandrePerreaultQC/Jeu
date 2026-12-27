"""PNJ 33, l'araignée des cavernes : trois propositions d'Opus, et ce que l'araignée mère
(araignee_mere.py) partage avec elle.
33.1 la loup des roches, 33.2 la tisseuse de verre, 33.3 la collectionneuse.

/tmp/bv/bin/python araignee.py <copie du jeu> <dossier de sortie> 33.1 [brouillon]
"""
import math
import random
import sys

import numpy as np

import atelier as At
from atelier import F, L, T, along, band, near, vol, wander
import grottes
from grottes import MIRROR, deux_faces
import opus_anatomie as A
import opus_atours as K
import opus_matieres as M
import parures as R
import pelage

SIZE = grottes.mesures('SPIDER')
HIPS, (THIGH, SHIN, TOE) = SIZE['hips'], SIZE['bones']
KNEE, ANKLE, TIP = THIGH, THIGH + SHIN, THIGH + SHIN + TOE                                   # la patte au repos, tendue le long de x


# --- Sculpture --------------------------------------------------------------------------

def carapace(p):
    """Tête et thorax : carapace bombée, sillons en rayons, hanches, chélicères, palpes."""
    f = vol((-.30, .30), (.10, .80), (-.80, .24), .0052)
    w, h = p.get('wide', 1.0), p.get('high', 1.0)
    f.loft([(0, .445, -.400), (0, .455, -.32), (0, .450, -.20), (0, .440, -.07), (0, .432, .05), (0, .440, .150)], np.array([.080, .118, .160, .176, .120, .038]) * w, np.array([.072, .092, .092, .080, .058, .032]) * h, [.058, .082, .088, .084, .060, .028], .02, 44)
    f.ell((0, .505, -.300), (.088 * w, .050 * h, .105), .03)                                  # la tête, plus haute
    top = .500 + .045 * h
    f.stroke([(0, top + .02, -.115), (0, top, -.040)], .020, .012, .002, .4, 14)              # sillon du milieu
    for a in (-1.15, -.45, .30, 1.05):                                                         # sillons vers chaque hanche
        d = np.array([math.cos(a), 0, math.sin(a)])
        line = [np.array([0, .54, -.075]) + d * r * np.array([w, 1, 1]) + np.array([0, -.50 * r * r * 6, 0]) for r in (.035, .085, .135, .170)]
        f.stroke(line, .015, .0065, .0015, .5, 18, both=True)
    f.stroke([(.030, .548, -.350), (.062, .540, -.270), (.050, .520, -.190), (.012, .515, -.150)], .013, .0060, .0015, .5, 20, both=True)
    for H in HIPS:                                                                              # hanches
        root = H * np.array([.42, 1, .82]) + np.array([0, -.004, -.018])
        f.path([root, root * .4 + H * .6 + np.array([0, .004, 0]), H * np.array([.985, 1, 1])], [.050, .054, .046], .014, 20, both=True)
    f.ell((0, .372, -.13), (.085, .030, .150), .02)                                            # sternum
    c = p.get('fangs', 1.0)
    for k in (1, -1):                                                                           # chélicères
        f.loft([(.044 * k, .440, -.365), (.053 * k, .400, -.430), (.056 * k, .335, -.470), (.050 * k, .262 - .02 * (c - 1), -.482)], np.array([.042, .051, .048, .032]) * c, np.array([.044, .050, .046, .030]) * c, None, .010, 26, up=(0, .4, -1))
    f.stroke([(0, .47, -.415), (0, .36, -.52), (0, .27, -.515)], .0065, .020, 0, .4, 20)
    q = p.get('palps', 1.0)
    f.path([(.100, .405, -.335), (.150, .455, -.430), (.172, .462, -.500), (.176, .395, -.570), (.166, .320, -.615), (.158, .268, -.632)], np.array([.030, .031, .029, .026, .027, .014]) * q, .012, 44, both=True)
    for x, y, z, r in p['eyes']:                                                                # paupières et globes
        f.ell((x, y, z), (r * 1.34,) * 3, .010, both=True)
    for x, y, z, r in p['eyes']:
        g = regard(x, y, z)
        f.ell(np.array([x, y, z]) + g * r * .95, (r * 1.02,) * 3, .002, None, 'cut', both=True)
        f.ell((x, y, z), (r * 1.01,) * 3, .001, None, 'cut', both=True)
    if p.get('brow'):                                                                           # arcade qui coupe le haut des grands yeux
        for x, y, z, r in p['eyes'][:p.get('browed', 1)]:
            g = regard(x, y, z)
            s_ = L.unit(np.cross([0, 1, 0], g)) * (1 if np.cross([0, 1, 0], g)[0] > 0 else -1)
            u = np.cross(g, s_) if np.cross(g, s_)[1] > 0 else np.cross(s_, g)
            c = np.array([x, y, z])
            f.path([c - s_ * r * 1.25 + u * r * .30 + g * r * .62, c - s_ * r * .45 + u * r * (1.02 - p['brow']) + g * r * .96, c + s_ * r * .55 + u * r * 1.05 + g * r * .80, c + s_ * r * 1.45 + u * r * 1.05 + g * r * .10], [r * .22, r * .34, r * .34, r * .18], .006, 26, both=True)
    f.path([(0, .440, .10), (0, .446, .17)], [.034, .028], .02)                                # taille
    return f


def regard(x, y, z):
    """Sens d'un œil : vers l'extérieur de la tête."""
    return L.unit(np.array([x * 1.6, (y - .470) * 1.1, (z + .250) * 1.0]))


def abdomen(p):
    """Le ventre : profil par tranches (z, y, demi-largeur, haut, bas), filières au bout."""
    cut = np.array(p['belly'], float)
    big = cut[:, 2:].max() + .10
    f = vol((-big, big), (cut[:, 1].min() - big, cut[:, 1].max() + big), (-.03, cut[-1, 0] + .16), .0068)
    f.loft(np.stack([cut[:, 0] * 0, cut[:, 1], cut[:, 0]], 1), cut[:, 2], cut[:, 3], cut[:, 4], .02, 60)
    z, y = cut[-1, 0], cut[-1, 1]
    for x, up, r, ln in ((.022, .010, .018, .075), (.034, -.020, .016, .060), (.014, -.028, .012, .045)):
        f.path([(x, y + up, z - .035), (x * 1.5, y + up * 1.4 - .008, z + ln)], [r, r * .45], .008, 12, both=True)
    return f


def patte(p):
    """Une patte tendue vers la droite : cuisse, genou et jambe, pied. Elle sert pour les huit."""
    k = p.get('leg', 1.0)
    a = vol((-.08, .67), (-.12, .13), (-.09, .09), .0044)
    a.path([(0, 0, 0), (.050, -.003, 0), (.085, 0, 0), (.20, .012, 0), (.36, .013, 0), (.50, .004, 0), (.555, 0, 0), (THIGH, 0, 0)], np.array([.044, .047, .041, .060, .056, .040, .037, .043]) * k, .010, 60)
    c = vol((.49, 1.21), (-.10, .10), (-.09, .09), .0044)
    c.path([(THIGH, 0, 0), (.625, .010, 0), (.700, .006, 0), (.735, 0, 0), (.83, -.002, 0), (.98, .003, 0), (1.09, 0, 0), (ANKLE, 0, 0)], np.array([.041, .047, .041, .0315, .0395, .0350, .0270, .0300]) * k, .010, 60)
    d = vol((1.07, 1.52), (-.08, .08), (-.08, .08), .0036)
    d.path([(ANKLE, 0, 0), (1.17, .002, 0), (1.27, .006, 0), (1.325, .002, 0), (1.345, .002, 0), (1.42, -.002, 0), (TIP - .004, 0, 0)], np.array([.0295, .0255, .0225, .0190, .0205, .0170, .0085]) * k, .008, 44)
    return a, c, d


def griffes_pied(b, p):
    bag = L.Kitbag()
    for s in (1, -1):
        At.griffe(bag, 'crochet', (TIP - .016, -.002, .006 * s), (1, -.10, .26 * s), (0, 1, 0), .040, .0060, 1.0, .7, 5, 5, .08)
    b.bag('patte_pied', bag, {'crochet': At.corne(p.get('claw', (74, 62, 52)), (18, 15, 14), 3)}, angle=50)


# --- Poil -----------------------------------------------------------------------------------

def sens(p):
    k, m = p.get('hair', 1.0), p.get('leg_hair', 1.0)
    g = pelage.Reperes()
    g.ligne([(0, .49, -.42), (0, .555, -.32), (0, .545, -.18), (0, .525, -.03), (0, .480, .10)], [.018, .026 * k, .030 * k, .034 * k, .034 * k], .07)
    g.ligne([(.090, .47, -.39), (.135, .47, -.26), (.175, .45, -.10), (.120, .45, .06)], [.020 * k, .030 * k, .034 * k, .034 * k], .06, lean=(.2, -.2, 0))
    g.ligne([(.050, .455, -.42), (.056, .39, -.48), (.052, .30, -.515)], [.022 * k, .034 * k, .026 * k], .05)
    g.ligne([(0, .36, -.33), (0, .345, -.13), (0, .38, .05)], [.024 * k, .026 * k, .026 * k], .07)
    g.ligne([(.110, .42, -.35), (.160, .47, -.46), (.176, .42, -.56), (.160, .28, -.63)], [.024 * k, .026 * k, .026 * k, .020 * k], .05)
    cut = np.array(p['belly'], float)
    n = p.get('belly_hair', 1.0)
    for a, lean in ((90, 0), (35, -.15), (-20, -.25), (-90, 0)):                                   # quatre lignes sur le ventre, d'avant en arrière
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        line = [(r[2] * c, r[1] + (r[3] if s > 0 else r[4]) * s, r[0]) for r in cut]
        g.ligne(line, [.030 * n, .046 * n, .056 * n, .058 * n, .050 * n, .036 * n], .14, lean=(0, lean, 0))
    for y in (.045, -.045):
        g.ligne([(0, y, 0), (.20, y * 1.2, 0), (.50, y, 0), (.80, y * .8, 0), (1.12, y * .7, 0)], [.030 * m, .038 * m, .034 * m, .032 * m, .026 * m], .09, both=False)
        g.ligne([(1.14, y * .6, 0), (1.28, y * .5, 0), (1.43, y * .3, 0)], [.022 * m, .018 * m, .014 * m], .05, both=False)
    return g


def membre(P):
    """1 sur les pattes (rangées à plat sous la bête), 0 sur le corps."""
    return L.step(.17, .14, P[:, 1])


def anneaux(x, marks, soft=.012):
    """1 aux abords des longueurs données (centre, demi-largeur)."""
    m = np.zeros(len(x), F)
    for c, w in marks:
        m = np.maximum(m, L.step(w + soft, w - soft, np.abs(x - c)))
    return m


JOINTS = ((.085, .020), (KNEE + .01, .045), (.735, .018), (ANKLE, .030), (1.335, .014))


# --- Yeux, crocs ------------------------------------------------------------------------------

def oeil_noir(shine=(90, 120, 96), deep=(8, 10, 11), dim=1.0):
    """Œil d'araignée : perle noire, un croissant de reflet au fond et un éclat."""
    def paint(t):
        a, v = t.S * 1.75, t.V * math.tau
        x, y = a * np.cos(v), a * np.sin(v)
        c = np.full((len(t), 3), deep, F)
        ring = L.step(.95, .55, a) * L.step(.10, -.55, y + .25 * L.fbm(np.stack([x * 2, y * 2, x * 0], 1).astype(F), 1.2, 2, 3))
        c = L.mix(c, shine, ring * .85)
        c = L.mix(c, np.minimum(np.asarray(shine, F) * 1.6, 255), L.step(.30, .05, np.hypot(x, y + .42)) * .8)
        c = L.mix(c, (250, 250, 242), L.step(.17, .10, np.hypot(x - .16, y - .42)))
        c = L.mix(c, (200, 206, 204), L.step(.09, .04, np.hypot(x - .42, y - .22)))
        return np.clip(c, 0, 255) * F(dim), np.zeros(len(t), F)
    return paint


def oeil_mort(t):
    """Œil crevé : voile laiteux, veinules, un reste de pupille."""
    a, v = t.S * 1.75, t.V * math.tau
    x, y = a * np.cos(v), a * np.sin(v)
    n = L.fbm(np.stack([x * 3, y * 3, x * 0], 1).astype(F), 1.3, 3, 6)
    c = L.mix((104, 108, 102), (158, 160, 150), np.clip(.5 + .6 * n, 0, 1))
    c = L.mix(c, (72, 78, 78), L.step(.42, .22, np.hypot(x, y)) * .7)
    c = L.mix(c, (120, 60, 50), L.step(.80, .98, L.ridges(np.stack([x * 2, y * 2, x * 0], 1).astype(F), 1.4, 2, 9)) * .5)
    c = L.mix(c, (226, 226, 218), L.step(.15, .08, np.hypot(x - .2, y - .42)))
    return c * F(.92), np.zeros(len(t), F)


def yeux(b, p):
    bag, big = L.Kitbag(), L.Kitbag()
    for x, y, z, r in p['eyes']:
        for k in (1, -1):
            g = regard(x, y, z) * [k, 1, 1]
            main = r >= p.get('main_eye', .030)
            dead = main and p.get('blind') == k and r == max(q[3] for q in p['eyes'])
            At.oeil(big if main else bag, 'perle_morte' if dead else p.get('eye_mat', 'perle_grande') if main else p.get('small_mat', 'perle'), (x * k, y, z), g, r - .0004, rings=8 if main else 5, sides=18 if main else 10, cover=1.6)
    b.bag('corps', big, {p.get('eye_mat', 'perle_grande'): p.get('eye', oeil_noir()), 'perle_morte': oeil_mort}, weight=2.4)
    b.bag('corps', bag, {p.get('small_mat', 'perle'): p.get('small_eye', oeil_noir((60, 70, 66)))}, weight=2.0)


def crocs(b, p):
    bag = L.Kitbag()
    c = p.get('fangs', 1.0)
    for k in (1, -1):
        At.griffe(bag, 'croc', (.048 * k, .262 - .02 * (c - 1), -.490), (-.16 * k, -.86, -.50), (0, .4, -1), .128 * c, .0205 * c, -1.15, .8, 8, 8, .06)
    b.bag('corps', bag, {'croc': p.get('fang_paint', At.corne((96, 44, 30), (14, 11, 12), 5, tip=(18, 14, 14)))}, weight=1.6)


# --- Assemblage -----------------------------------------------------------------------------------

TRIS = {'corps': 5600, 'ventre': 3400, 'patte': 430, 'patte_bas': 410, 'patte_pied': 210}                # les trois pièces de patte servent huit fois
DENSE = {'corps': 1.25, 'ventre': .85, 'patte': 1.0, 'patte_bas': 1.0, 'patte_pied': 1.1}


def araignee(number, folder, p):
    b = grottes.Grotte('spider' if number < 34 else 'brood_spider', folder)
    fields = {'corps': carapace(p), 'ventre': abdomen(p)}
    fields['patte'], fields['patte_bas'], fields['patte_pied'] = patte(p)
    if 'shape' in p:
        p['shape'](fields, p)
    if p['after'] is verre:
        p['_coeur'], p['_coeur_tete'] = coeur(p)
    guide, coat = sens(p), p['coat'](p)
    b.swatches['poil'] = At.Meches(p['palette'], long=.12, wide=.036, seed=5, strands=7)
    b.swatches['soie'] = At.Meches(p.get('bristles', p['palette']), long=.12, wide=.020, seed=8, strands=3)
    dressed = p.get('cover', poilue)(b, fields, guide, coat, p)
    yeux(b, p)
    crocs(b, p)
    griffes_pied(b, p)
    cut = At.Coiffeur(b, dressed, guide, p['palette'], coat, more=p.get('locks', 1.0))
    if p.get('fur', 1.0):
        fourrure(cut, p)
    p['after'](b, dressed, p, cut)
    b.frame(p.get('look', (0, .46, -.33)), p.get('near', .285))
    return b


def poilue(b, fields, guide, coat, p):
    """Robe de poils."""
    return At.habiller(b, fields, guide, coat, {**TRIS, **p.get('tris', {})}, puff=p.get('puff', .10), skin=p.get('skins', {}), strand=.0016, big=dict(wide=.24), small=dict(wide=.095),
                       dense={**DENSE, **p.get('dense', {})}, thin={'corps': lambda P: 1 - .55 * L.step(-.24, -.34, P[:, 2])})


def nue(mat, hide):
    """Robe sans poil : chaque pièce peinte par hide(p) -> fn(t, pièce) -> (couleurs, relief)."""
    def cover(b, fields, guide, coat, p):
        out, skin = {}, hide(p)
        for n, f in fields.items():
            ob = f.object(n, '%s_%s' % (mat, n), {**TRIS, **p.get('tris', {})}[n], weight=(lambda P: 1 - .55 * L.step(-.24, -.34, P[:, 2])) if n == 'corps' else None)
            b.put(n, ob, lambda t, n=n: skin(t, n), {**DENSE, **p.get('dense', {})}[n])
            out[n] = (f, f, None)
        return out
    return cover


def fourrure(cut, p):
    """Poils couchés du corps, puis longues soies dressées des pattes et du ventre."""
    out = lambda q, n: L.step(-.2, .2, n[:, 1])
    cut('corps', .0230, lambda q, n: out(q, n) * L.step(-.30, -.22, q[:, 2]), long=1.05, wide=.22, lift=.18, segs=2)
    if p.get('jaw_hair', True):
        cut('corps', .0230, lambda q, n: L.step(-.42, -.46, q[:, 2]) * L.step(-.2, -.5, n[:, 2]) * L.step(.45, .42, q[:, 1]), long=1.0, wide=.22, lift=.16, segs=2)
    bald = p.get('bare_belly')                                                                     # ventre nu : poils seulement à la taille
    cut('ventre', .0420, lambda q, n: L.step(-.75, -.35, n[:, 1]) * (L.step(.24, .20, q[:, 2]) if bald else 1), long=1.05, wide=.22, lift=.20, segs=2)
    cut('ventre', .0620, lambda q, n: L.step(-.4, .1, n[:, 1]) * (L.step(.26, .22, q[:, 2]) if bald else 1), long=1.7, wide=.075, lift=.55, segs=2, mat='soie', palette=p.get('bristles', p['palette']), closed=True)
    cut('corps', .0420, lambda q, n: out(q, n) * L.step(-.36, -.30, q[:, 2]), long=1.7, wide=.080, lift=.60, segs=2, mat='soie', palette=p.get('bristles', p['palette']), closed=True)
    for n, gap in (('patte', .0500), ('patte_bas', .0480), ('patte_pied', .0400)):
        cut(n, gap, lambda q, m: np.ones(len(q), F), long=1.35, wide=.15, lift=.30, segs=1, closed=True)
        cut(n, gap * 1.5, lambda q, m: L.step(-.9, -.5, m[:, 1]), long=1.9, wide=.075, lift=.75, segs=2, mat='soie', palette=p.get('bristles', p['palette']), closed=True)


# --- 33.1 : la loup des roches ---------------------------------------------------------------------------

ROCHE = dict(base=(78, 63, 49), dark=(40, 31, 26), pale=(132, 116, 92), leg=(86, 70, 54), band=(42, 33, 28), under=(94, 82, 66), jaw=(82, 60, 44))
ROCHES = At.Palette.of((30, 24, 21), (50, 39, 31), (74, 58, 44), (98, 80, 60), (124, 106, 82), (146, 130, 106), root=.55)
SOIES = At.Palette.of((28, 22, 20), (58, 46, 38), (120, 104, 84), root=.8)


def robe_roche(p):
    C = p['colors']

    def coat(q):
        P = wander(q.P, 13, .018, 3)
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        leg, belly = membre(q.P), L.step(.13, .17, q.P[:, 2]) * (1 - membre(q.P))
        n = L.fbm(q.P, 24, 3, 5)
        c = np.full((len(P), 3), C['base'], F)
        # carapace : bande claire au milieu, flancs sombres, bord clair, rayons
        mid = L.step(.042, .024, x + .10 * np.maximum(-z - .30, 0) - .06 * L.step(-.32, -.38, z))
        c = L.mix(c, C['dark'], L.step(.030, .055, x) * L.step(.150, .120, x) * .85)
        c = L.mix(c, C['pale'], np.maximum(mid, L.step(.135, .155, x) * .75) * L.step(.42, .46, y))
        a = np.arctan2(P[:, 2] + .075, x)
        c = L.mix(c, C['dark'], L.step(.80, .97, np.cos(a * 8 + .5)) * L.step(.04, .07, x) * L.step(.45, .49, y) * .7)
        c = L.mix(c, C['under'], L.step(.41, .37, y))
        c = L.mix(c, C['jaw'], L.step(-.40, -.44, z) * L.step(.45, .42, y))
        # ventre : coeur sombre bordé de clair, chevrons, flancs mouchetés
        d = np.full((len(P), 3), C['base'], F)
        d = L.mix(d, C['dark'], L.step(.05, .35, L.fbm(q.P, 17, 3, 9)) * .6)
        d = L.mix(d, C['pale'], L.step(.25, .5, L.fbm(q.P, 30, 2, 12)) * .5)
        up = L.step(p['belly'][2][1] + .02, p['belly'][2][1] + .10, y)
        w = np.interp(z, [.15, .24, .34, .46, .54], [.030, .055, .060, .034, .0]).astype(F)
        d = L.mix(d, C['pale'], L.step(w + .030, w + .014, x) * up * L.step(.56, .50, z))
        d = L.mix(d, C['dark'], L.step(w + .006, w - .008, x) * up * L.step(.55, .50, z))
        k = ((z - .50 + .55 * x) / .095) % 1                                                       # chevrons
        chev = band(k, .10, .42, .06) * L.step(.150, .110, x + .10 * (z - .5)) * L.step(.50, .54, z) * up
        d = L.mix(d, C['pale'], chev * .95)
        d = L.mix(d, C['dark'], band(k, .46, .70, .06) * L.step(.150, .110, x + .10 * (z - .5)) * L.step(.50, .54, z) * up * .9)
        d = L.mix(d, C['under'], L.step(p['belly'][2][1] - .10, p['belly'][2][1] - .20, y))
        c = L.mix(c, d, belly)
        e = np.full((len(P), 3), C['leg'], F)
        lx = q.P[:, 0] + .012 * n
        e = L.mix(e, C['band'], anneaux(lx, ((.20, .040), (.37, .036), (.52, .024), (.70, .040), (.88, .042), (1.05, .040), (1.22, .030), (1.40, .030)), .014) * .88)
        c = L.mix(c, e, leg)
        li = L.fbm(q.P + np.array([3.1, 0, 0], F), 15, 3, 21)                                          # lichens gris-vert et jaunes sur le dos
        sky = L.step(.52, .60, y) * (1 - leg)
        c = L.mix(c, (112, 124, 98), L.step(.20, .34, li + .22 * n) * sky * .75)
        c = L.mix(c, (142, 122, 56), L.step(.30, .42, L.fbm(q.P, 21, 3, 31) + .15 * n) * sky * .65)
        c = L.mix(c, (150, 104, 92), L.step(1.0, .6, along(q.P, SCAR, .0125)[0]) * (1 - leg) * (1 - belly) * .95)
        tips = L.step(.60, .95, q.s1) * L.step(.45, .70, q.r1)
        return c * (1 + .34 * (tips - .4 * L.step(.5, .2, q.s1)) + .18 * (q.q - .5))[:, None]
    return coat


SCAR = np.array([(.098, .600, -.285), (.066, .555, -.372), (.034, .500, -.432), (.030, .445, -.440), (.044, .405, -.470)])


def balafre(fields, p):
    f = fields['corps']
    f.stroke(SCAR, .010, .0045, .0020, .35, 30)
    f.stroke(SCAR[:3] + np.array([.030, .012, .010]), .0065, .0028, .0012, .4, 20)
    v = fields['ventre']
    v.stroke([(-.10, .765, .34), (-.19, .70, .42), (-.25, .60, .47), (-.27, .50, .48)], .016, .0060, .0030, .4, 26)


def roche(b, dressed, p, cut):
    """Barbe aux palpes, deux vieilles flèches dans le ventre : elle a déjà vu des chasseurs."""
    cut('corps', .0170, lambda q, n: L.step(-.52, -.56, q[:, 2]) * L.step(.10, .13, np.abs(q[:, 0])), long=1.5, wide=.12, lift=.5, segs=2, closed=True)
    R.trousse(b, ((74, 70, 64), (128, 122, 110)), (120, 40, 30))
    belly = dressed['ventre'][0]
    bag = L.Kitbag()
    for at, way, seen, broken in (((-.40, .85, .56), (.62, -.62, .02), .34, False), ((-.30, 1.0, .40), (.42, -.90, .10), .13, True), ((.36, .90, .66), (-.62, -.74, -.10), .27, False)):
        q = belly.cast(at, way)
        R.fleche(bag, q, -L.unit(way) + np.array([0, .10, .18]), seen, .0075, broken, seed=int(seen * 100))
    b.bag('ventre', bag, angle=40)


# --- 33.2 : la tisseuse de verre --------------------------------------------------------------------

def coque(p, a, z, out=0.0):
    """Point de la coque du ventre : a, angle (0 à droite, 90° en haut) ; z, le long ; out, dehors."""
    cut = np.array(p['belly'], float)
    y, w, up, low = (np.interp(z, cut[:, 0], cut[:, k]) for k in (1, 2, 3, 4))
    c, s_ = math.cos(a), math.sin(a)
    return np.array([(w + out) * c, y + ((up if s_ > 0 else low) + out) * s_, z])


def meridien(p, a, n, t0=0.0, t1=1.0, out=.004):
    """n points le long de la coque, d'avant en arrière à l'angle a, régulièrement espacés."""
    line = np.array([coque(p, a, z, out) for z in np.linspace(p['belly'][0][0] + .002, p['belly'][-1][0], 120)])
    t = L.arc_length(line) / L.arc_length(line)[-1]
    return np.stack([np.interp(np.linspace(t0, t1, n), t, line[:, j]) for j in range(3)], 1)


def fenetres(fields, p):
    """Fenêtres en amande taillées dans la coque du ventre et de la tête."""
    v, f = fields['ventre'], fields['corps']
    whole = v.copy()
    for row, (t0, t1, shift, r) in enumerate(((.075, .390, 0, .0410), (.365, .690, .5, .0440), (.665, .930, 0, .0270))):
        for k in range(10):
            pts = whole.settle(meridien(p, math.tau * (k + shift) / 10 + math.pi / 2, 9, t0, t1), .004)
            v.path(pts, np.interp(np.linspace(0, 1, 9), [0, .2, .58, .8, 1], [.006, (.42 if row == 0 else .72) * r, r, .72 * r, .006]), .004, 30, 'cut')
    for a in (-1.02, -.80 + .72, .68, 1.42):                                                     # quatre pétales de chaque côté du thorax
        d = np.array([math.cos(a), 0, math.sin(a)])
        line = [np.array([0, .54, -.075]) + d * r * np.array([.94, 1, 1]) for r in (.052, .085, .118, .142)]
        f.path(f.settle(np.array(line)), [.005, .0165, .0185, .005], .003, 18, 'cut', both=True)
    v.push(lambda q, n: .0010 * L.fbm(q, 14, 2, 5))


VERRE = dict(thick=(7, 18, 28), mid=(18, 50, 66), thin=(72, 142, 146), light=(150, 200, 180))


def hide_verre(p):
    C = p['colors']

    def hide(t, n):
        P = t.P
        x = P[:, 0]
        s_ = L.fbm(P, 9, 3, 4)
        swirl = L.ridges(P * np.array([1, 1.6, .8], F) + .05 * s_[:, None], 7, 3, 8)
        c = L.mix(C['thick'], C['mid'], np.clip(.32 + .55 * s_, 0, 1) * .7)
        c = L.mix(c, C['thin'], L.step(.72, .98, swirl) * .35)
        h = .0008 * L.fbm(P, 22, 3, 6)
        if n.startswith('patte'):
            glow = anneaux(x, ((KNEE + .01, .040), (ANKLE, .030), (.085, .026)), .085)
            c = L.mix(c, C['thin'], glow * .70)
            vein = L.step(.55, .98, L.ridges(P * np.array([.35, 2.4, 2.4], F), 26, 2, 9))                  # filets de lumière dans la longueur
            c = L.mix(c, C['thin'], vein * .40)
            for g in (.215, .320, .425, .860, .960, 1.245):                                           # anneaux gravés
                c = L.mix(c, C['thick'], L.step(.0085, .0040, np.abs(x - g)) * .85)
                c = L.mix(c, C['light'], L.step(.0050, .0020, np.abs(x - g - .0115)) * .55)
                h = h - .0012 * L.step(.0085, .0040, np.abs(x - g))
        else:                                                                                       # plus la coque est mince, plus la lumière passe
            d = np.minimum(p['_coeur'].value(P), p['_coeur_tete'].value(P))
            c = L.mix(c, C['thin'], np.exp(-np.maximum(d, 0) / .010) * .95)
            c = L.mix(c, C['light'], np.exp(-np.maximum(d, 0) / .0045) * .8)
            far = L.step(.012, .024, d)
            net = L.step(.88, .985, L.ridges(P + .010 * L.fbm(P, 20, 2, 14)[:, None], 15, 2, 12))          # craquelures éclairées par dessous
            c = L.mix(c, C['thin'], net * far * .55)
            c = L.mix(c, C['thick'], L.step(.55, .85, L.ridges(P, 30, 2, 17)) * far * .35)
            h = h - .0008 * net * far
            palp = np.minimum.reduce([np.abs(P[:, 2] - g) for g in (-.385, -.455, -.525, -.585)])                # anneaux des palpes
            on = L.step(.105, .125, np.abs(x)) * L.step(-.34, -.36, P[:, 2])
            c = L.mix(c, C['light'], L.step(.0050, .0022, palp) * on * .65)
        up = np.clip(t.N[:, 1], 0, 1)
        return c * (1 + .16 * up)[:, None], h
    return hide


def coeur(p):
    """Le dedans qui luit, un peu sous la coque."""
    cut = np.array(p['belly'], float)
    big = cut[:, 2:].max() + .06
    v = vol((-big, big), (cut[:, 1].min() - big, cut[:, 1].max() + big), (-.03, cut[-1, 0] + .06), .0075)
    v.loft(np.stack([cut[:, 0] * 0, cut[:, 1], cut[:, 0]], 1), *(np.maximum(cut[:, k] - .021, .008) for k in (2, 3, 4)), .02, 50)
    f = vol((-.22, .22), (.34, .60), (-.32, .16), .0060)
    f.loft([(0, .455, -.27), (0, .450, -.20), (0, .440, -.07), (0, .434, .05), (0, .440, .10)], [.055, .126, .146, .098, .03], [.045, .078, .070, .050, .02], None, .02, 30)
    return v, f


def verre(b, dressed, p, cut):
    v, f = p['_coeur'], p['_coeur_tete']

    def glow(t):                                                                                   # lumière qui tourne, organes en ombre
        P = t.P
        n = L.fbm(P, 6, 3, 3)
        a = np.arctan2(P[:, 1] - .56, P[:, 0])
        turn = L.ridges(np.stack([np.cos(a), np.sin(a), P[:, 2] * 7], 1).astype(F) + .25 * n[:, None], 1.7, 2, 6)
        c = L.mix((8, 62, 84), (36, 118, 120), np.clip(.5 + .7 * n, 0, 1))
        deep = np.exp(-((P[:, 2] - .42) / .20) ** 2)                                                    # doré au milieu, bleu aux bouts
        c = L.mix(c, (150, 160, 84), deep * np.clip(.45 + .6 * n, 0, 1) * .75)
        c = L.mix(c, (172, 186, 140), L.step(.62, .96, turn) * .8)
        d, _, k = L.cells(P, 17.0, 5)                                                                # grains sombres
        c = L.mix(c, (8, 40, 60), L.step(.40 * k, .40 * k - .12, d) * (k > .55) * .75)
        return c, np.zeros(len(t), F)
    b.put('ventre', v.object('coeur', 'lueur_coeur', 900), glow, .75)
    b.put('corps', f.object('coeur_tete', 'lueur_coeur_tete', 420), glow, .75)
    b.swatches['lueur_cristal'] = R.glace((8, 44, 60), (26, 92, 104), (104, 156, 150))
    b.swatches['lueur_goutte'] = T.Swatch(M.flat_tile((40, 120, 130), (130, 176, 164), 4), .02, .02, 1.0, unit=True, shade=1.0)
    b.swatches['fil_verre'] = T.Swatch(M.flat_tile((70, 104, 110), (132, 156, 156), 6, 20.0), .20, .02, 1.0, unit=True)
    bag, belly = L.Kitbag(), dressed['ventre'][0]
    rnd = np.random.default_rng(6)
    for k, z in enumerate((.275, .355, .445, .545, .645, .740, .820)):                                # crête de cristaux
        for side in ((0,) if k % 2 else (-1, 1)):
            q = belly.cast((side * .055, 1.2, z), (0, -1, 0))
            n = belly.normal(q, .01)[0]
            size = (.075, .115, .105, .150, .120, .110, .070)[k]
            R.cristal(bag, 'lueur_cristal', q - n * .012, n + np.array([side * .25, .15, .55 + .4 * k / 7]), .0135 + size * .055, size * rnd.uniform(.9, 1.15), seed=k * 3 + side)
    for x, z, ln in ((-.030, .97, .30), (.024, .98, .22), (.0, .99, .38)):                             # fils et gouttes
        a = np.array([x, p['belly'][-1][1] - .012, z - .01])
        line = [a, a + (x * .6, -.02, .045), a + (x * 1.2, -.40 * ln, .075), a + (x * 1.4, -ln, .070)]
        L.tube(bag, 'fil_verre', line, [.0030, .0026, .0022, .0018], 4, n=9, unit=True)
        P = L.spline(line, 21)
        for j in (7, 11, 15, 18, 20):
            K.ball(bag, 'lueur_goutte', P[j] - (0, .004, 0), .0062 + .0030 * (j == 20) + .0012 * (j % 3), (0, 1, 0), 5, 6, 1.25)
    b.bag('ventre', bag, angle=30)
    head = L.Kitbag()
    for k in (1, -1):                                                                              # petits cristaux derrière la tête
        for x, z, s_ in ((.052, -.215, .060), (.092, -.170, .046), (.030, -.250, .042)):
            q = dressed['corps'][0].cast((x * k, 1.0, z), (0, -1, 0))
            R.cristal(head, 'lueur_cristal', q - (0, .008, 0), (.35 * k, 1, .55), .0095, s_, seed=int(x * 1000) + k)
    b.bag('corps', head, angle=30)
    joints = {'patte': ((.108, .0470), (.505, .0330)), 'patte_bas': ((.700, .0335), (1.085, .0225)), 'patte_pied': ((1.200, .0200), (1.330, .0165))}
    for n, rings in joints.items():
        g, field = L.Kitbag(), dressed[n][0]
        for x, r in rings:
            pts = []
            for a in np.arange(10) / 10 * math.tau:
                d = np.array([0, math.cos(a), math.sin(a)])
                q = field.cast(np.array([x, 0, 0]) + d * .12, -d)
                pts.append((np.array([x, 0, 0]) + d * r if q is None else q) + d * .0012)
            K.closed_tube(g, 'lueur_goutte', np.array(pts), .0050, 4, (1, 0, 0))
        if n == 'patte_bas':                                                                         # une épine de cristal au genou
            R.cristal(g, 'lueur_cristal', (KNEE + .030, .030, 0), (.35, 1, 0), .0125, .088, seed=4)
        b.bag(n, g, angle=40)
    b.lamp('ventre', (0, .95, .50), (.50, .95, .95), 1.5, 2.6)
    b.lamp('ventre', (0, .34, .50), (.42, .90, .95), 1.0, 1.8)
    b.lamp('corps', (0, .62, -.46), (.55, .95, .92), .5, 1.0)


def oeil_gemme(ring=(60, 146, 146), deep=(3, 14, 24), heart=(150, 160, 92)):
    """Œil de verre : lentille sombre, couronne qui luit au bord, étincelle au fond."""
    def paint(t):
        a, v = t.S * 1.75, t.V * math.tau
        x, y = a * np.cos(v), a * np.sin(v)
        ray = .5 + .5 * np.sin(v * 9 + 3 * L.gnoise(np.stack([a * 3, np.cos(v), np.sin(v)], 1).astype(F), 4))
        c = np.full((len(t), 3), deep, F)
        c = L.mix(c, ring, L.step(.48, .92, a) * L.step(1.22, 1.02, a) * (.62 + .38 * ray))
        c = L.mix(c, heart, L.step(.34, .0, np.hypot(x + .10, y + .30)) * .75)
        c = L.mix(c, (232, 244, 236), L.step(.15, .09, np.hypot(x - .26, y - .40)))
        return np.clip(c, 0, 255), np.zeros(len(t), F)
    return paint


# --- 33.3 : la collectionneuse -------------------------------------------------------------------------

AVARE = dict(base=(40, 31, 28), dark=(20, 16, 16), rust=(98, 60, 38), knee=(122, 84, 54), under=(52, 38, 32), jaw=(56, 36, 29), gold=(128, 106, 74))
AVARES = At.Palette.of((22, 17, 16), (42, 31, 27), (64, 44, 34), (92, 60, 40), (120, 84, 56), root=.55)


def robe_avare(p):
    C = p['colors']

    def coat(q):
        P = wander(q.P, 13, .018, 3)
        y, z = P[:, 1], P[:, 2]
        leg, belly = membre(q.P), L.step(.13, .17, q.P[:, 2]) * (1 - membre(q.P))
        n = L.fbm(q.P, 24, 3, 5)
        c = np.full((len(P), 3), C['base'], F)
        a = np.arctan2(P[:, 2] + .075, np.abs(P[:, 0]))
        r = np.hypot(P[:, 0], P[:, 2] + .075)
        c = L.mix(c, C['gold'], L.step(.60, .95, np.cos(a * 8 + .5)) * L.step(.045, .08, r) * L.step(.46, .50, y) * .55)
        c = L.mix(c, C['dark'], L.step(.42, .38, y) * .8)
        c = L.mix(c, C['jaw'], L.step(-.40, -.44, z) * L.step(.46, .43, y))
        d = L.mix(C['dark'], C['base'], np.clip(.5 + .6 * n, 0, 1))
        c = L.mix(c, d, belly)
        lx = q.P[:, 0] + .012 * n
        e = L.mix(np.full((len(P), 3), C['dark'], F), C['base'], np.clip(.45 + .5 * n, 0, 1))
        e = L.mix(e, C['knee'], anneaux(lx, ((KNEE + .035, .050), (.80, .018), (1.03, .020), (ANKLE + .035, .018)), .018) * .9)
        c = L.mix(c, e, leg)
        tips = L.step(.55, .95, q.s1) * L.step(.40, .70, q.r1)
        return L.mix(c, C['rust'], tips * (.55 * belly + .30 * leg + .18)) * (1 + .20 * (q.q - .5))[:, None]
    return coat


def motif(x, y, d, a):
    """Bouclier de corsaire : quartiers rouges et crème qui tournent, anneau noir."""
    k = np.floor((a + d * 1.1) / math.tau * 8) % 2
    c = np.where(k[:, None] > .5, np.array([112, 34, 28], F), np.array([164, 146, 112], F))
    ring = L.step(.05, .03, np.abs(d - .62))
    return L.mix(c, (34, 28, 28), np.maximum(ring, L.step(.30, .27, d)))


def avare(b, dressed, p, cut):
    """Son trésor sur le dos : casque, bouclier, épée, crâne, pièces, prises dans la soie, et la
    lanterne d'un disparu, pendue au bout d'une lance courbée comme un leurre."""
    belly = dressed['ventre'][0]
    top = lambda x, z: belly.cast((x, 1.3, z), (0, -1, 0))
    b.swatches.update({
        'metal_lame': T.Swatch(lambda t: M.iron(t, (70, 74, 78), (134, 138, 140), (104, 62, 40), .35, 8), .60, .05, 1.2),
        'metal_or': T.Swatch(M.flat_tile((104, 74, 26), (176, 134, 58), 4, 12.0), .10, .06, 1.2, unit=True),
        'cuir_poignee': T.Swatch(lambda t: M.leather(t, (44, 28, 22), (84, 54, 38), 0, seed=5), .12, .08, 1.2),
        'metal_piece': T.Swatch(R.monnaie(), .05, .05, 1.6, unit=True),
        'os_long': T.Swatch(M.flat_tile((112, 96, 68), (164, 150, 118), 9, 16.0), .20, .05, 1.0, unit=True),
        'bois_lance': T.Swatch(lambda t: M.timber(t, (60, 42, 28), (112, 84, 56), 5, axis=0), .40, .05, 1.2, wrap=True, lie='across'),
        'metal_lanterne': T.Swatch(M.flat_tile((34, 31, 30), (78, 70, 62), 3, 14.0), .10, .10, 1.0, unit=True),
        'lueur_lanterne': T.Swatch(M.lamp_tile((70, 24, 8), (196, 96, 26), (255, 204, 120), 6, 3), .10, .20, 1.4, unit=True, shade=1.0),
        'corde_fil': R.corde((58, 44, 30), (128, 104, 72), 4)})
    # objets sculptés
    h = top(-.075, .36)
    helm = R.casque('casque', 'metal_casque')
    R.poser(helm, h + np.array([-.012, .030, -.004]), (-.42, 1, -.30), (-.42, -.10, -1), 1.04)
    b.put('ventre', helm, lambda t: M.iron(t, (56, 54, 54), (122, 118, 110), (118, 66, 36), .60, 7), 1.2)
    s_ = top(.120, .300)
    skull = K.human_skull(.0026).object('crane', 'os_crane', 620)
    R.poser(skull, s_ + np.array([.020, .066, 0]), (.28, 1, -.20), (.35, 0, -1), 1.02)
    b.put('ventre', skull, lambda t: M.ossuary(t, (112, 94, 64), (168, 152, 116), 4), 1.3)
    boots = vol((-.10, .10), (-.16, .12), (-.18, .10), .0036)
    for k in (1, -1):
        boots.path([(.036 * k, .11, .02), (.038 * k, .02, .022), (.040 * k, -.06, .024), (.044 * k, -.092, -.010), (.050 * k, -.100, -.080)], [.033, .032, .029, .030, .024], .006, 26)
        boots.path([(.050 * k, -.124, -.092), (.044 * k, -.124, .038)], [.018, .019], .003, 12, flat=((0, 1, 0), .45))
        for y in (.055, .015, -.030):
            boots.stroke([(.036 * k + .034 * math.cos(a), y - .012 * math.sin(a), .022 + .034 * math.sin(a)) for a in np.linspace(0, math.tau, 14)], .0055, .0030, .0010, 0, 24)
    boot = boots.object('bottes', 'cuir_bottes', 620, keep_largest=False)
    q = belly.cast((.60, .74, .60), (-1, -.12, 0))
    n = belly.normal(q, .01)[0]
    R.poser(boot, q + n * .072 + np.array([0, -.010, .02]), (-.10, .42, -1), (.75, .55, .20), 1.0)
    b.put('ventre', boot, lambda t: M.leather(t, (40, 27, 21), (92, 62, 42), 0, seed=8), 1.0)
    # le paquet de soie d'où sortent les bottes, et l'amas
    tas = vol((-.42, .42), (.28, 1.02), (.10, 1.10), .0072)
    cutb = np.array(p['belly'], float)
    tas.loft(np.stack([cutb[:, 0] * 0, cutb[:, 1], cutb[:, 0]], 1), cutb[:, 2] + .004, cutb[:, 3] + .004, cutb[:, 4] + .004, .02, 50)
    silk = vol((-.05, .50), (.44, 1.0), (.18, .74), .0052)
    silk.path([q + n * .058 + np.array([0, .012, -.03]), q + n * .060 + np.array([-.01, .050, -.15]), q + n * .040 + np.array([-.02, .070, -.27]), q + n * .010 + np.array([-.02, .085, -.36])], [.074, .092, .078, .034], .02, 30)
    for k in range(9):
        c = q + n * .055 + np.array([-.008, .020 + .008 * k, -.02 - .038 * k])
        silk.stroke([c + np.array([.10 * math.cos(a), .10 * math.sin(a), .020 * math.sin(a * 2 + k)]) for a in np.linspace(-.6, 2.6, 9)], .012, .0045 * (1 if k % 2 else -1), 0, .3, 16)
    silk.push(lambda P, N: .0030 * L.fbm(P, 30, 3, 4))

    def soie(t):
        n1 = L.fbm(np.stack([t.P[:, 0] * 30, t.P[:, 1] * 30, t.P[:, 2] * 220], 1).astype(F), 1.0, 3, 5)
        n2 = L.fbm(t.P, 12, 3, 6)
        c = L.mix((96, 92, 84), (156, 152, 140), np.clip(.5 + .8 * n1, 0, 1))
        return L.mix(c, (84, 74, 58), L.step(.05, .4, n2) * .55), .0010 * n1
    b.put('ventre', silk.object('cocon', 'soie_cocon', 900), soie, .8)
    b.swatches['soie_ruban'] = T.Swatch(soie, .50, .05, 1.2, wrap=True)
    for c, r in ((h + np.array([-.012, .05, 0]), (.112, .10, .125)), (s_ + np.array([.020, .045, 0]), (.070, .066, .078))):
        tas.ell(c, r, .03)
    bands = L.Kitbag()
    for k, (pts, w) in enumerate([                                                                   # rubans de soie qui tiennent le tout
            ([(-.36, .58, .30), (-.24, .82, .33), (0, .90, .36), (.24, .84, .36), (.36, .60, .36)], .030), ([(-.36, .54, .46), (-.24, .82, .44), (0, .92, .40), (.24, .84, .28), (.34, .62, .22)], .022),
            ([(-.36, .60, .58), (-.22, .82, .56), (.02, .86, .52), (.26, .80, .48), (.38, .58, .46)], .034), ([(-.33, .62, .24), (-.18, .84, .30), (.02, .88, .46), (.18, .80, .62), (.28, .62, .72)], .020),
            ([(-.36, .56, .68), (-.20, .78, .66), (.02, .84, .66), (.22, .80, .62), (.36, .62, .60)], .026)]):
        K.strap(bands, 'soie_ruban', tas, pts, w, .0045, .003, n=40, smooth=3, seed=k, fray=.35)
    b.bag('ventre', bands, angle=50)
    # armes, pièces, os
    bag = L.Kitbag()
    e = top(.045, .56)
    R.epee(bag, e, (-.10, 1.0, .42), (1, .1, .5), .44, .064)
    q = belly.cast((-.60, 1.02, .50), (.40, -.36, .02))
    n = belly.normal(q, .02)[0]
    face = L.unit(n + np.array([-.12, .10, -.42]))
    b.swatches['bouclier'] = T.Swatch(lambda t: M.shield(t, motif, .185, 3), .37, .37, 1.5, v0=-.185)
    K.disc(bag, 'bouclier', q + n * .050, face, (0, 1, .1), .185, .13, 22)
    K.dome(bag, 'metal_lanterne', q + n * .050 + face * .022, face, .050, .75, 12, 3)
    rnd = np.random.default_rng(3)
    spots = [(-.20 + rnd.normal(0, .045), .74, .30 + rnd.normal(0, .07)) for _ in range(9)] + [(.03 + rnd.normal(0, .06), .82, .46 + rnd.normal(0, .05)) for _ in range(6)]
    R.pieces(bag, 'metal_piece', tas, spots, .0185, 5)
    for a, way, ln in (((-.10, .84, .50), (-.55, .55, .55), .20), ((.13, .83, .44), (.5, .45, .75), .17)):    # fémurs
        o, d = np.array(a), L.unit(way)
        L.tube(bag, 'os_long', [o - d * .05, o + d * ln * .4, o + d * ln * .85, o + d * ln], [.0110, .0095, .0125, .0170], 7, unit=True)
        for g in (1, -1):
            K.ball(bag, 'os_long', o + d * ln + np.cross(d, [0, 1, 0]) * .012 * g, .0155, d, 4, 7)
    # des bagues volées, enfilées sur les palpes
    b.swatches['lueur_rubis'] = T.Swatch(M.flat_tile((104, 14, 16), (170, 44, 34), 3), .02, .02, 1.0, unit=True, shade=1.0)
    rings, field = L.Kitbag(), dressed['corps'][0]
    palp = L.spline([(.100, .405, -.335), (.150, .455, -.430), (.172, .462, -.500), (.176, .395, -.570), (.166, .320, -.615), (.158, .268, -.632)], 41)
    for k, at, gem in ((-1, 17, True), (-1, 25, False), (-1, 32, True), (1, 21, False), (1, 30, True)):
        c, d = palp[at] * [k, 1, 1], L.unit((palp[at + 1] - palp[at - 1]) * [k, 1, 1])
        P, out = R.tour([field], c, d, (0, .3, -1), 16, .0030, .09)
        K.closed_tube(rings, 'metal_or', P, .0058, 5, d)
        if gem:
            K.dome(rings, 'metal_or', P[0], out[0], .0135, .45, 8, 2)
            K.dome(rings, 'lueur_rubis', P[0] + out[0] * .0040, out[0], .0092, .85, 8, 2)
    b.bag('corps', rings, angle=45)
    # la lance courbée et sa lanterne
    foot = top(-.03, .235)
    pole = L.spline([foot + (0, -.05, .03), foot + (0, .10, -.02), foot + (-.01, .275, -.16), foot + (-.02, .345, -.36), foot + (-.02, .315, -.53)], 13)
    L.tube(bag, 'bois_lance', pole, np.linspace(.0125, .0075, 13), 7)
    for k in (4, 5, 11):
        K.rope(bag, 'corde_fil', [pole[k] - (pole[k + 1] - pole[k]) * .25, pole[k] + (pole[k + 1] - pole[k]) * .25], .0135, sides=7)
    ring = pole[-1] + np.array([0, -.046, .010])
    K.rope(bag, 'corde_fil', [pole[-1] + (0, .008, .012), ring + (0, .010, 0)], .0036, 5)
    flame = K.lantern(bag, 'metal_lanterne', 'lueur_lanterne', ring, .044, .088)
    b.bag('ventre', bag, angle=45)
    fil = L.Kitbag()                                                                                   # fils de soie qui pendent
    b.swatches['fil_soie'] = T.Swatch(M.flat_tile((108, 104, 94), (158, 154, 142), 6, 20.0), .20, .02, 1.0, unit=True)
    for k in range(11):
        a = rnd.uniform(-2.6, -.5) if k % 2 else rnd.uniform(-.4, .3)
        o = coque(p, a if k % 2 else math.pi - a, rnd.uniform(.30, .74), .002)
        L.tube(fil, 'fil_soie', [o, o + (rnd.normal(0, .02), -.06, .02), o + (rnd.normal(0, .02), -rnd.uniform(.10, .19), .03)], [.0024, .0020, .0012], 3, n=5, unit=True)
    b.bag('ventre', fil, angle=60)
    b.lamp('ventre', flame, (1.0, .60, .24), 1.7, 2.8)


LOUP = [(.038, .492, -.392, .0350), (.026, .430, -.418, .0130), (.070, .438, -.402, .0145), (.070, .555, -.330, .0270)]         # les quatre yeux de droite
MODELS = {
    '33.1': dict(colors=ROCHE, palette=ROCHES, bristles=SOIES, coat=robe_roche, eyes=LOUP, main_eye=.026, eye=oeil_noir((70, 150, 120)), blind=1, shape=balafre, belly=[(.13, .455, .045, .045, .045), (.22, .500, .175, .160, .130), (.38, .535, .262, .225, .190), (.56, .530, .280, .230, .205), (.74, .495, .215, .180, .160), (.90, .455, .070, .065, .060)], after=roche),
    '33.2': dict(colors=VERRE, palette=ROCHES, coat=robe_roche, cover=nue('metal_verre', hide_verre), fur=0, wide=.94, high=1.0, leg=.72, palps=.80, fangs=.92, eyes=[(.036, .494, -.394, .0300), (.024, .440, -.416, .0120), (.066, .446, -.400, .0135), (.068, .552, -.330, .0230), (.092, .505, -.352, .0150)], main_eye=.022,
                 eye_mat='lueur_perle', eye=oeil_gemme(), small_mat='lueur_perline', small_eye=oeil_gemme((52, 132, 136)), brow=.42, browed=1, tris={'corps': 8600, 'ventre': 7600}, claw=(60, 120, 124), fang_paint=At.corne((38, 96, 104), (8, 22, 30), 5, tip=(120, 176, 170)),
                 belly=[(.13, .455, .045, .045, .045), (.21, .520, .145, .145, .120), (.36, .580, .222, .212, .185), (.54, .600, .238, .222, .200), (.72, .575, .188, .172, .160), (.87, .520, .092, .086, .082), (.97, .480, .026, .026, .026)], shape=fenetres, after=verre),
    '33.3': dict(colors=AVARE, palette=AVARES, bristles=At.Palette.of((56, 36, 28), (104, 66, 42), (140, 100, 64), root=.8), coat=robe_avare, wide=1.12, high=1.06, leg=1.16, palps=1.20, fangs=1.12, hair=1.15, leg_hair=1.25, belly_hair=1.1,
                 eyes=[(.034, .496, -.400, .0290), (.074, .474, -.392, .0170), (.050, .548, -.345, .0205), (.090, .520, -.346, .0145)], main_eye=.018, brow=.26, browed=1, eye=oeil_noir((190, 122, 44)), small_eye=oeil_noir((130, 80, 30)), fang_paint=At.corne((60, 30, 24), (10, 9, 10), 5, tip=(16, 13, 13)), claw=(50, 40, 34),
                 belly=[(.13, .455, .050, .050, .050), (.21, .510, .190, .165, .140), (.38, .555, .290, .235, .205), (.58, .560, .305, .240, .215), (.78, .515, .225, .180, .165), (.92, .460, .070, .065, .060)], after=avare),
}

if __name__ == '__main__':
    araignee(int(sys.argv[3].split('.')[0]), sys.argv[2], MODELS[sys.argv[3]]).finish()
