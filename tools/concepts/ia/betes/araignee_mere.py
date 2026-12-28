"""PNJ 34, l'araignée mère : trois propositions d'Opus, bâties comme l'araignée des cavernes.
34.1 la mère aux œufs, 34.2 la veuve voilée, 34.3 la mère aux champignons.

/tmp/bv/bin/python araignee_mere.py <copie du jeu> <dossier de sortie> 34.1 [brouillon]
"""
import math
import sys

import numpy as np

import atelier as At
from araignee import ANKLE, KNEE, anneaux, araignee, coque, membre, meridien, nue, oeil_gemme, oeil_noir
from atelier import F, L, T, band, vol, wander
import opus_atours as K
import opus_matieres as M
import parures as R

TAU = math.tau


def quadrillage(field, p, a0, a1, z0, z1, n, m, out=.004):
    """Points posés sur le ventre : angles a0 à a1 (0 à droite, 90° en haut), z0 à z1."""
    G = np.array([[coque(p, a, z, .02) for a in np.linspace(a0, a1, m)] for z in np.linspace(z0, z1, n)])
    return field.settle(G.reshape(-1, 3), out).reshape(n, m, 3)


# --- 34.1 : la mère aux œufs ------------------------------------------------------------------------

OEUFS = dict(skin=(122, 104, 92), deep=(74, 52, 52), pale=(158, 142, 122), vein=(92, 50, 60), leg=(82, 62, 53), band=(33, 24, 24), glow=(150, 88, 44), jaw=(54, 30, 28), under=(104, 84, 74))
MERES = At.Palette.of((44, 34, 30), (72, 56, 48), (112, 94, 80), (150, 134, 114), root=.6)

NID = [(a * math.pi / 180, z, r) for a, z, r in (                                                      # œufs : angle, place, rayon
    (112, .40, .066), (142, .50, .078), (170, .42, .062), (128, .64, .072), (158, .66, .080), (188, .56, .070), (98, .56, .058), (112, .78, .060), (146, .80, .066), (178, .76, .064), (205, .70, .056), (196, .40, .048),
    (70, .36, .056), (40, .47, .076), (66, .54, .062), (10, .40, .062), (48, .68, .080), (20, .60, .074), (-6, .54, .058), (74, .72, .066), (32, .82, .066), (2, .74, .064), (-22, .66, .050), (88, .90, .056), (56, .92, .058), (124, .92, .058), (16, .91, .054), (162, .92, .054), (200, .88, .050), (-18, .87, .048), (96, .37, .044))]


NID_BOUT = [(a * math.pi / 180, t, r) for a, t, r in (                                                 # au bout : place en part du chemin
    (45, .80, .060), (20, .87, .054), (70, .87, .052), (-5, .80, .058), (-28, .85, .048), (110, .87, .054), (135, .80, .060), (160, .87, .054), (185, .80, .058), (208, .85, .048), (90, .945, .038), (30, .95, .034), (150, .95, .034), (-60, .86, .040), (240, .86, .040))]


def robe_mere(p):
    C = p['colors']

    def coat(q):
        P = wander(q.P, 11, .018, 3)
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        leg, belly = membre(q.P), L.step(.13, .17, q.P[:, 2]) * (1 - membre(q.P))
        n = L.fbm(q.P, 20, 3, 5)
        c = L.mix(C['deep'], C['skin'], np.clip(.55 + .7 * n, 0, 1))
        c = L.mix(c, C['pale'], L.step(.045, .020, x) * L.step(.48, .52, y) * .8)
        a = np.arctan2(P[:, 2] + .075, x)
        c = L.mix(c, C['band'], L.step(.80, .97, np.cos(a * 8 + .5)) * L.step(.04, .07, x) * L.step(.45, .49, y) * .6)
        c = L.mix(c, C['jaw'], L.step(-.40, -.44, z) * L.step(.45, .42, y))
        lx = q.P[:, 0] + .012 * n
        e = L.mix(np.full((len(P), 3), C['leg'], F), C['band'], anneaux(lx, ((.16, .030), (.34, .034), (.53, .026), (.70, .036), (.90, .036), (1.08, .034), (1.24, .026), (1.40, .026)), .016) * .85)
        return L.mix(L.mix(c, C['skin'], belly), e, leg) * (1 + .22 * (q.q - .5) + .16 * (q.s1 - .5))[:, None]
    return coat


def peau_tendue(p):
    """Le ventre : peau nue et tendue, veines, vergetures, lueur des œufs qui traverse."""
    C = p['colors']
    def skin(t, c, h):
        P = t.P
        eggs, size = [c_ for c_, _, _ in p['_nid']], [r for _, _, r in p['_nid']]
        n = L.fbm(P, 9, 4, 4)
        d = np.full((len(P), 3), C['skin'], F)
        d = L.mix(d, C['pale'], np.clip(.45 + .9 * n, 0, 1) * .8)
        d = L.mix(d, C['under'], L.step(.50, .36, P[:, 1]) * .8)
        vein = L.ridges(P + .035 * L.fbm(P, 7, 2, 9)[:, None], 6.5, 3, 6)
        d = L.mix(d, C['vein'], L.step(.84, .985, vein) * .75)
        fine = L.ridges(P * np.array([1, 1, .28], F), 46, 2, 7)                                          # vergetures dans la longueur
        d = L.mix(d, C['pale'], L.step(.74, .96, fine) * .35)
        near_ = np.min(np.stack([np.linalg.norm(P - e.astype(F), axis=1) / r for e, r in zip(eggs, size)]), 0)
        d = L.mix(d, C['glow'], L.step(1.95, 1.02, near_) * .85)
        d = L.mix(d, np.asarray(C['deep'], F) * .7, L.step(1.12, 1.02, near_) * .7)
        relief = .0016 * L.step(.84, .985, vein) - .0010 * L.step(.70, .95, fine) + .0014 * L.fbm(P, 26, 3, 8)
        hair = L.step(.30, .12, near_ * 0 + L.step(.16, .22, P[:, 2]))                                    # poils seulement près de la taille
        m = 1 - hair
        return L.mix(c, d, m), h * (1 - m) + relief * m
    return skin


def ventre_nid(fields, p):
    """Alvéoles bombées sous chaque œuf, plis de peau tendue. Garde (centre, sens, rayon) des œufs."""
    v = fields['ventre']
    spots = v.settle(np.array([coque(p, a, z, .02) for a, z, _ in NID] + [meridien(p, a, 1, t, t, .02)[0] for a, t, _ in NID_BOUT]), 0)
    ways, sizes = v.normal(spots, .04), [q[2] for q in NID + NID_BOUT]
    p['_nid'] = [(s_ + n * r * .34, L.unit(n), r) for s_, n, r in zip(spots.astype(float), ways.astype(float), sizes)]
    for s_, n, r in zip(spots, ways, sizes):
        v.ell(s_ - n * r * .42, (r * 1.14,) * 3, .035)
    for k in range(7):
        z = .24 + .11 * k
        v.stroke([coque(p, a, z + .012 * math.sin(3 * a), .01) for a in np.linspace(-.9, math.pi + .9, 13)], .020, .0050, .0015, .3, 40)


def oeuf(u, v):
    """Œuf vu de dehors (S : du sommet au pied) : la petite roulée en boule, en ombre."""
    a = u * TAU
    x, y = v * 2 * np.cos(a), v * 2 * np.sin(a)
    q = np.stack([x * 2, y * 2, x * 0], 1).astype(F)
    n = L.fbm(q, 1.3, 3, 4)
    c = L.mix((138, 88, 40), (74, 34, 14), np.clip(np.hypot(x, y) * .80 + .30 * n, 0, 1))
    c = L.mix(c, (172, 134, 78), L.step(.55, .0, np.hypot(x + .34, y - .40)) * .75)
    body = np.maximum(L.step(.31, .24, np.hypot(x * 1.1, y + .16)), L.step(.18, .13, np.hypot(x, y - .22)))
    legs, r, t = np.zeros(len(u), F), np.hypot(x, y - .06), np.arctan2(y - .06, np.abs(x))
    for k, b in enumerate((1.10, .48, -.20, -.80)):                                             # huit pattes repliées, en miroir
        path = b + (.95 * (r - .16) if k < 2 else -.80 * (r - .16))
        legs = np.maximum(legs, L.step(.062, .030, np.abs(t - path) * r) * L.step(.76, .66, r))
    c = L.mix(c, (24, 8, 6), np.maximum(body * .94, legs * .88))
    vein = L.ridges(q + .2 * n[:, None], 1.6, 2, 7)
    return L.mix(c, (108, 40, 24), L.step(.86, .98, vein) * .4)


def petite(bag, at, normal, way, size, seed=1):
    """Une petite : deux boules et huit pattes pliées (size : longueur du corps)."""
    rnd = np.random.default_rng(seed)
    n = L.unit(normal)
    d = np.asarray(way, float)
    d = L.unit(d - n * (d @ n))
    s = np.cross(n, d)
    c = np.asarray(at, float) + n * size * .30
    K.ball(bag, 'petite', c - d * size * .34 + n * size * .06, size * .30, -d, 5, 8, 1.18)
    K.ball(bag, 'petite', c + d * size * .16, size * .17, d, 4, 7, 1.15)
    for m in (1, -1):
        K.ball(bag, 'lueur_petits_yeux', c + d * size * .335 + s * size * .062 * m + n * size * .055, size * .044, d, 3, 5)
        for k, a in enumerate((.95, .35, -.30, -.90)):
            w = L.unit(s * m * math.cos(a) + d * math.sin(a))
            r = size * rnd.uniform(.85, 1.15)
            hip = c + d * size * (.20 - .055 * k) + s * m * size * .10
            L.tube(bag, 'petite', [hip, hip + w * r * .42 + n * size * .34, hip + w * r * .86 - n * size * .30], [size * .040, size * .034, size * .010], 3, unit=True, caps=False)


def nourrice(b, dressed, p, cut):
    v, f = dressed['ventre'][0], dressed['corps'][0]
    b.swatches['lueur_oeuf'] = T.Swatch(oeuf, .14, .30, 1.5, unit=True, shade=1.0)
    b.swatches['petite'] = T.Swatch(M.flat_tile((26, 18, 17), (86, 60, 44), 5, 16.0), .05, .05, 1.0, unit=True)
    b.swatches['lueur_petits_yeux'] = T.Swatch(M.flat_tile((160, 70, 20), (196, 120, 40), 3), .02, .02, 1.0, unit=True, shade=1.0)
    b.swatches['fil_soie'] = T.Swatch(M.flat_tile((104, 98, 88), (156, 150, 138), 6, 20.0), .20, .02, 1.0, unit=True)
    eggs = L.Kitbag()
    centres = p['_nid']
    for c, n, r in centres:
        K.ball(eggs, 'lueur_oeuf', c, r, n, 5, 10, 1.10)
    b.bag('ventre', eggs, angle=80)
    silk, rnd = L.Kitbag(), np.random.default_rng(5)
    for i, (c, n, r) in enumerate(centres):                                                             # fils tendus d'un œuf à l'autre, par-dessus
        near_ = sorted(range(len(centres)), key=lambda j: np.linalg.norm(centres[j][0] - c))[1:4]
        for j in near_:
            if j > i or rnd.random() < .25:
                e, m, q = centres[j]
                w = L.unit(np.cross(n, e - c)) * rnd.uniform(-.5, .5)
                a_, b_ = c + n * r * 1.10 + w * r, e + m * q * 1.10 + w * q
                mid = v.settle((a_ + b_)[None] / 2, .004)[0]
                L.tube(silk, 'fil_soie', [c - n * r * .1 + w * r * 1.1, a_, mid, b_, e - m * q * .1 + w * q * 1.1], [.0030] * 5, 3, n=11, unit=True, caps=False)
    for k in range(16):                                                                                  # fils qui pendent sous elle, perles de lueur
        a = rnd.uniform(-2.5, -.6)
        o = v.settle(coque(p, a, rnd.uniform(.30, .90), .0)[None], .0)[0]
        ln = rnd.uniform(.05, .15)
        L.tube(silk, 'fil_soie', [o, o + (rnd.normal(0, .01), -ln * .5, .008), o + (rnd.normal(0, .012), -ln, .012)], [.0034, .0026, .0014], 3, n=5, unit=True)
        if k % 3 == 0:
            K.ball(silk, 'lueur_oeuf', o + (0, -ln - .012, .012), .017, (-1, .2, 0), 5, 8, 1.2)
    b.bag('ventre', silk, angle=60)
    kids = L.Kitbag()
    for k, (x, z, way, s_) in enumerate(((-.075, .02, (.3, 0, -1), .090), (.085, -.06, (-.4, 0, -1), .080), (-.020, -.175, (.2, 0, -1), .064), (.050, -.265, (-.2, 0, -1), .054))):
        q = f.cast((x, 1.2, z), (0, -1, 0))
        petite(kids, q, f.normal(q, .02)[0], way, s_, k)
    b.bag('corps', kids, angle=50)
    kids = L.Kitbag()
    for k, (a, z, way, s_) in enumerate(((92, .30, (0, 0, -1), .100), (118, .285, (.6, 0, -1), .084), (150, .32, (1, .5, -.6), .090), (62, .275, (-.5, 0, -1), .080), (172, .30, (0, .8, -1), .074), (28, .30, (-.4, 1, -.3), .092), (84, .455, (.3, 0, -1), .086), (92, .655, (-.5, 0, 1), .090), (104, 1.0, (0, .3, -1), .080), (64, .985, (.4, .4, -1), .072))):
        c = coque(p, math.radians(a), z, .30)
        q = v.cast(c, coque(p, math.radians(a), z, 0) - c)
        if q is not None:
            petite(kids, q, v.normal(q, .02)[0], way, s_, k + 9)
    b.bag('ventre', kids, angle=50)
    b.lamp('ventre', (-.56, .82, .56), (1.0, .66, .26), 1.0, 1.9)
    b.lamp('ventre', (.56, .82, .56), (1.0, .66, .26), 1.0, 1.9)
    b.lamp('ventre', (0, 1.16, .60), (1.0, .70, .30), .8, 1.8)
    b.lamp('ventre', (0, .98, .04), (1.0, .66, .28), .7, 1.7)


# --- 34.2 : la veuve voilée -----------------------------------------------------------------------------

VEUVE = dict(black=(15, 13, 17), sheen=(44, 38, 50), red=(120, 20, 22), dull=(62, 18, 22))


def hide_veuve(p):
    C = p['colors']

    def hide(t, n):
        P = t.P
        s_ = L.fbm(P, 10, 3, 4)
        c = L.mix(C['black'], C['sheen'], np.clip(.25 + .6 * s_, 0, 1) * .7)
        h = .0006 * L.fbm(P, 30, 3, 6)
        x = P[:, 0]
        if n.startswith('patte'):
            m = anneaux(x, ((KNEE + .005, .020), (.730, .012), (ANKLE, .014), (.085, .012)), .010)
            c = L.mix(c, C['red'], m * .85)
            c = L.mix(c, C['sheen'], L.step(.60, .95, L.ridges(P * np.array([.4, 2, 2], F), 30, 2, 5)) * .5)
        elif n == 'ventre':                                                                                 # filigrane rouge sombre, en dentelle
            a = np.arctan2(P[:, 1] - p['belly'][3][1], P[:, 0])
            z = P[:, 2]
            wave = np.abs(np.sin(a * 7 + 1.2 * np.sin(z * 26))) + np.abs(np.sin(z * 30 + .8 * np.sin(a * 7)))
            c = L.mix(c, C['dull'], L.step(.24, .10, wave) * .85)
            c = L.mix(c, C['dull'], L.step(.05, .02, np.abs(np.sin(a * 7 + 1.2 * np.sin(z * 26)))) * .5)
        else:
            c = L.mix(c, C['dull'], L.step(.74, .96, L.ridges(P, 13, 2, 9)) * .55)
            c = L.mix(c, C['red'], L.step(-.40, -.445, P[:, 2]) * L.step(.44, .41, P[:, 1]) * L.step(.60, .92, L.ridges(P * np.array([2, .5, 1], F), 22, 2, 3)) * .6)
        return c, h
    return hide


def sablier(bag, mat, field, p, a0, z0, wide, long, out=.0035):
    """Marque en sablier posée sur le ventre : a0, angle du milieu ; z0, place ; tailles en m."""
    t = np.linspace(-1, 1, 11)
    radius = p['belly'][3][2]
    w = np.interp(np.abs(t), [0, .12, .60, .85, 1.0], [.16, .22, .92, 1.0, .74]) * wide / 2
    rows = np.array([[coque(p, a0 + q * k / radius, z0 + long / 2 * s_ * (1 - .10 * q * q), .02) for q in (-1, -.5, 0, .5, 1)] for s_, k in zip(t, w)])
    P = field.settle(rows.reshape(-1, 3), out).reshape(rows.shape)
    bag.nappe(mat, P if np.cross(P[5, 2] - P[4, 2], P[5, 3] - P[5, 2]) @ field.normal(P[5, 2], .01)[0] > 0 else P[:, ::-1], np.repeat(((t + 1) / 2)[:, None], 5, 1), np.linspace(0, 1, 5))


def veuve(b, dressed, p, cut):
    v, f = dressed['ventre'][0], dressed['corps'][0]

    def mark(u, q):
        n = L.fbm(np.stack([u * 5, q * 8, u * 0], 1).astype(F), 1.2, 3, 4)
        c = L.mix((176, 26, 18), (120, 8, 12), np.clip(np.abs(u - .5) * 1.7 + .3 * n, 0, 1))
        c = L.mix(c, (206, 92, 48), L.step(.30, .0, np.abs(u - .5) + np.abs(q - .5) * .9 + .1 * n) * .8)
        return L.mix(c, (52, 4, 10), L.step(.40, .50, np.abs(u - .5)) * .8)
    b.swatches['lueur_sablier'] = T.Swatch(mark, .30, .24, 1.2, unit=True, shade=1.0)
    marks = L.Kitbag()
    sablier(marks, 'lueur_sablier', v, p, math.pi / 2, .60, .230, .340)
    for a in (0.10, math.pi - .10):
        sablier(marks, 'lueur_sablier', v, p, a, .60, .200, .300)
    sablier(marks, 'lueur_sablier', v, p, -math.pi / 2, .56, .180, .280)
    b.bag('ventre', marks, angle=70)
    # la couronne d'une reine morte, posée sur la tête
    b.swatches['metal_couronne'] = T.Swatch(lambda t: M.iron(t, (58, 58, 66), (118, 118, 126), (40, 38, 46), .45, 5, .5), .60, .06, 1.3)
    b.swatches['lueur_rubis'] = T.Swatch(M.flat_tile((110, 8, 14), (186, 40, 30), 3), .02, .02, 1.0, unit=True, shade=1.0)
    crown = L.Kitbag()
    o, ax = np.array([0, .560, -.175]), L.unit([0, 1, -.14])
    e1, e2 = np.array([1.0, 0, 0]), np.cross(ax, [1.0, 0, 0])
    n = 28
    ring = np.array([o + .106 * math.cos(q) * e1 + .100 * math.sin(q) * e2 for q in np.arange(n) / n * TAU])
    R.cercle(crown, 'metal_couronne', ring, np.array([L.unit(q - o) for q in ring]), ax, .036, .0075, .25, 4)
    for k in range(14):                                                                                    # fleurons : grands et petits
        q = k / 14 * TAU + math.pi / 2
        d = math.cos(q) * e1 * 1.06 + math.sin(q) * e2
        big = k % 2 == 0
        foot = o + d * .104 + ax * .014
        high = .118 if big else .064
        side = np.cross(ax, L.unit(d))
        w = .0165 if big else .0115
        t = np.array([0, .18, .40, .62, .82, 1.0])
        wide = np.array([1.0, .55, .95, .50, .30, .05]) * w
        line = np.array([foot + ax * high * s_ + L.unit(d) * (.018 * s_ * s_) for s_ in t])
        crown.grid('metal_couronne', np.stack([line - side * wide[:, None], line + L.unit(d) * .0052, line + side * wide[:, None], line - L.unit(d) * .0040], 1), t * high, np.array([0, .014, .028, .042, .056]), closed=True, caps=False)
        if big:
            K.dome(crown, 'lueur_rubis', o + d * .110, d, .0088 + .0045 * (k == 0), .8, 7, 2)
            K.ball(crown, 'metal_couronne', line[-1] + ax * .004, .0062, ax, 4, 6)
    b.bag('corps', crown, angle=40)
    voile(b, p, v, o, ax)
    thorn = L.Kitbag()                                                                                        # épines : tête, genoux
    for k in (1, -1):
        for x, z, s_ in ((.110, -.05, .052), (.120, -.13, .048), (.085, .045, .044)):
            q = f.cast((x * k, 1.0, z), (0, -1, 0))
            At.griffe(thorn, 'epine', q - (0, .006, 0), (.55 * k, 1, .35), (0, 0, 1), s_, .0095, .4, 1.0, 6, 5, .05)
    b.bag('corps', thorn, {'epine': At.corne((70, 60, 72), (14, 12, 16), 4, tip=(120, 24, 26))}, angle=50)
    for n, spots in (('patte', ((.300, .054),)), ('patte_bas', ((KNEE + .040, .076), (.840, .040)))):
        g, field = L.Kitbag(), dressed[n][0]
        for x, s_ in spots:
            q = field.cast((x, .2, 0), (0, -1, 0))
            At.griffe(g, 'epine_patte', q - (0, .006, 0), (.45, 1, 0), (-1, 0, 0), s_, .0105, .5, 1.0, 6, 5, .05)
        b.bag(n, g, {'epine_patte': At.corne((70, 60, 72), (14, 12, 16), 4, tip=(120, 24, 26))}, angle=50)
    b.lamp('ventre', (0, 1.14, .62), (1.0, .16, .12), 1.5, 2.0)
    b.lamp('ventre', (-.55, .60, .58), (1.0, .14, .12), 1.4, 2.0)
    b.lamp('ventre', (.55, .60, .58), (1.0, .14, .12), 1.4, 2.0)
    b.lamp('corps', (0, .70, -.52), (1.0, .20, .16), .35, .9)


def voile(b, p, belly, crown, ax):
    """Voile de toile : fils tendus de la couronne à la traîne, festons entre eux, rosée aux nœuds."""
    b.swatches['fil_voile'] = T.Swatch(M.flat_tile((112, 108, 118), (164, 160, 168), 6, 20.0), .20, .02, 1.0, unit=True)
    b.swatches['lueur_rosee'] = T.Swatch(M.flat_tile((108, 92, 116), (168, 150, 172), 3), .02, .02, 1.0, unit=True, shade=1.0)
    bag, rnd = L.Kitbag(), np.random.default_rng(12)
    fan = []
    for i, a in enumerate(np.radians(np.linspace(-24, 204, 19))):                                               # éventail : d'un flanc à l'autre par le dessus
        high = max(math.sin(a), 0)
        start = crown + np.array([.094 * math.cos(a), .020, .080 + .020 * high])
        skin = meridien(p, a, 10, .16, .60 + .16 * high, .020)
        P = [start, (start + skin[0]) / 2 + np.array([0, .012 * high, 0])] + list(skin)
        d = L.unit(P[-1] - P[-2])
        for k in range(6 + (i % 2)):                                                                           # puis il quitte le corps et tombe
            d = L.unit(d + np.array([.02 * math.cos(a), -.42, .05]))
            P.append(P[-1] + d * .072)
        P = np.array(P)
        inside = belly.value(P) < .014
        P[inside] = belly.settle(P, .014)[inside]
        fan.append(P)
        L.tube(bag, 'fil_voile', P, np.linspace(.0044, .0026, len(P)), 3, n=len(P) * 2 - 1, unit=True)
    for j in range(3, min(len(P) for P in fan)):                                                               # festons : chaque fil retombe un peu
        for i in range(len(fan) - 1):
            if rnd.random() < .05 and j > 6:                                                                   # la toile est vieille
                continue
            a, c = fan[i][j], fan[i + 1][j]
            free = j > 11
            m = (a + c) / 2 + (np.array([0, -.022, .004]) if free else (fan[i][j + 1 if j + 1 < len(fan[i]) else j] - a) * .22)
            if belly.value(m[None])[0] < .012:
                m = belly.settle(m[None], .012)[0]
            L.tube(bag, 'fil_voile', [a, m, c], [.0025, .0022, .0025], 3, n=5, unit=True, caps=False)
            if (i + j) % 3 == 0:
                K.ball(bag, 'lueur_rosee', m + np.array([0, -.004, 0]), .0058, (0, 1, 0), 4, 5, 1.2)
    b.bag('ventre', bag, angle=70)


# --- 34.3 : la mère aux champignons ------------------------------------------------------------------------

SOUCHE = dict(bark=(70, 54, 42), deep=(30, 23, 20), pale=(110, 92, 72), moss=(62, 72, 34), tip=(110, 116, 54), jaw=(58, 40, 32), under=(66, 54, 42))
MOUSSES = At.Palette.of((30, 36, 18), (46, 54, 26), (66, 76, 34), (92, 100, 46), (122, 126, 62), root=.55)


def robe_souche(p):
    C = p['colors']

    def coat(q):
        n = L.fbm(q.P, 13, 3, 5)
        c = L.mix(np.asarray(C['moss'], F) * .55, C['moss'], np.clip(.5 + .8 * n, 0, 1))
        c = L.mix(c, C['tip'], L.step(.55, .95, q.s1) * L.step(.35, .75, q.r1) * .8)
        return L.mix(c, C['pale'], L.step(.30, .55, L.fbm(q.P, 27, 3, 9)) * .4) * (1 + .22 * (q.q - .5))[:, None]
    return coat


def ecorce(p):
    """Écorce nue là où la mousse n'a pas pris : dessous, flancs des pattes, visage."""
    C = p['colors']

    def skin(t, c, h):
        P, N = t.P, t.N
        leg = membre(P)
        q = P * np.where(leg[:, None] > .5, np.array([.30, 1.5, 1.5], F), np.array([1.2, 1.2, .55], F))
        n = L.fbm(P, 11, 3, 4)
        g = L.ridges(q + .012 * n[:, None], 24, 3, 6)
        d = L.mix(C['bark'], C['pale'], np.clip(.35 + .8 * n, 0, 1) * .8)
        d = L.mix(d, C['deep'], L.step(.52, .90, g) * .85)
        d = L.mix(d, (112, 120, 96), L.step(.26, .40, L.fbm(P, 19, 3, 14)) * .55)
        d = L.mix(d, C['jaw'], L.step(-.40, -.44, P[:, 2]) * L.step(.45, .42, P[:, 1]) * .7)
        up = N[:, 1] + .55 * L.fbm(P, 15, 3, 12)
        moss = L.step(.18, .52, up) * (1 - .9 * L.step(-.29, -.35, P[:, 2]) * (1 - leg))
        return L.mix(d, c, moss), h * moss + (1 - moss) * (.0010 * n - .0030 * L.step(.50, .92, g))
    return skin


def souche(fields, p):
    """Loupes, racines et nœuds : le bois a pris la forme de la bête."""
    rnd = np.random.default_rng(4)
    for n in ('patte', 'patte_bas'):
        f = fields[n]
        for k in range(5):
            a = k * 1.7
            x0 = .06 if n == 'patte' else KNEE + .02
            ln = .46 if n == 'patte' else .42
            t = np.linspace(0, 1, 7)
            r = np.interp(t, [0, .5, 1], [.040, .042, .030]) * p.get('leg', 1.0)
            line = np.stack([x0 + ln * t, r * np.cos(a + 2.2 * t), r * np.sin(a + 2.2 * t)], 1)
            f.path(line, [.010, .015, .014, .008], .010, 24)
        for x in ((.17, .43) if n == 'patte' else (.80, .99)):
            f.ell((x, .035 * (1 if x < .3 else -1), .012), (.026, .022, .024), .014)
    v = fields['ventre']
    for k in range(16):
        a, z = rnd.uniform(-.4, math.pi + .4), rnd.uniform(.26, .88)
        v.ell(coque(p, a, z, -.012), (rnd.uniform(.05, .09), rnd.uniform(.04, .07), rnd.uniform(.05, .09)), .04)


def champignons(b, dressed, p, cut):
    v, f = dressed['ventre'][0], dressed['corps'][0]
    glow = lambda c, r, s_, g, q: T.Swatch(M.cap_tile(c, r, s_, g, q, .35), .16, .30, 1.3, unit=True, shade=1.0)
    b.swatches.update({
        'lueur_chapeau': glow((8, 56, 52), (30, 98, 84), (92, 140, 116), (52, 116, 92), 3),
        'lueur_chapeau_vert': glow((26, 62, 26), (68, 102, 42), (122, 138, 84), (80, 116, 54), 5),
        'chapeau_roux': T.Swatch(M.cap_tile((92, 42, 26), (138, 84, 48), (170, 148, 112), (140, 116, 86), 7, .75), .16, .30, 1.3, unit=True),
        'pied': T.Swatch(M.flat_tile((92, 86, 68), (142, 134, 108), 4, 14.0), .14, .06, 1.0, unit=True),
        'lueur_pied': T.Swatch(M.flat_tile((10, 38, 34), (38, 92, 76), 4, 14.0), .14, .06, 1.0, unit=True, shade=1.0),
        'polypore': T.Swatch(M.cap_tile((70, 44, 30), (150, 120, 82), (170, 150, 116), (132, 110, 80), 11, .1, .24), .16, .30, 1.3, unit=True),
        'fougere': T.Swatch(M.leaf_tile((34, 48, 20), (82, 98, 40), (108, 112, 58), 4), .10, .05, 1.0, unit=True),
        'tige': T.Swatch(M.flat_tile((58, 44, 28), (92, 78, 44), 3), .20, .02, 1.0, unit=True),
        'lueur_spore': T.Swatch(M.flat_tile((60, 140, 112), (146, 186, 150), 3), .02, .02, 1.0, unit=True, shade=1.0),
        'lueur_mycelium': T.Swatch(M.flat_tile((14, 70, 60), (34, 96, 78), 6, 20.0), .20, .02, 1.0, unit=True, shade=1.0)})
    bag, rnd = L.Kitbag(), np.random.default_rng(9)

    def on(a, z):
        c = coque(p, a, z, .30)
        q = v.cast(c, coque(p, a, z, 0) - c)
        return q, v.normal(q, .02)[0]
    big = [(104, .40, .150, .100, 0), (72, .54, .185, .118, 0), (118, .62, .135, .086, 1), (92, .76, .120, .078, 0), (146, .46, .110, .070, 0), (40, .40, .115, .074, 1), (56, .74, .095, .066, 0), (128, .82, .085, .058, 1), (82, .30, .090, .056, 1), (164, .64, .085, .060, 0), (18, .58, .090, .062, 0)]
    for k, (a, z, high, r, kind) in enumerate(big):
        q, n = on(math.radians(a), z)
        up = L.unit(n + np.array([0, .9, 0]))
        K.cap(bag, ('lueur_chapeau', 'lueur_chapeau_vert')[kind], 'lueur_pied', q, up, high, r, seed=k, skirt=k < 3)
        for j in range(3 if k < 7 else 2):                                                                    # les petits, au pied
            t = rnd.uniform(0, TAU)
            s_ = L.unit(np.cross(n, [0.3, .1, .9])) * math.cos(t) + np.cross(n, L.unit(np.cross(n, [0.3, .1, .9]))) * math.sin(t)
            e = v.settle((q + s_ * r * rnd.uniform(.45, .85))[None], 0)[0]
            K.cap(bag, ('lueur_chapeau', 'lueur_chapeau_vert', 'chapeau_roux')[(k + j) % 3], ('lueur_pied', 'pied')[(k + j) % 3 == 2], e, up + s_ * .35, high * rnd.uniform(.32, .55), r * rnd.uniform(.26, .42), seed=k * 7 + j, sides=9, small=True)
    for k, (a, z, r) in enumerate(((172, .36, .085), (186, .48, .100), (178, .62, .080), (8, .34, .080), (-8, .46, .098), (4, .66, .076), (-4, .80, .060), (188, .78, .064))):       # consoles sur les flancs
        q, n = on(math.radians(a), z)
        K.shelf(bag, 'polypore', q - n * .010, L.unit(n * [1, .15, 1]), r, seed=k)
        if k % 2 == 0:
            q, n = on(math.radians(a + (8 if a < 90 else -8)), z + .05)
            K.shelf(bag, 'polypore', q - n * .008, L.unit(n * [1, .15, 1]), r * .62, seed=k + 20)
    for k, (a, z, ln) in enumerate(((60, .30, .30), (122, .32, .28), (36, .62, .32), (148, .68, .30), (88, .92, .32), (110, .90, .26), (66, .92, .26))):
        q, n = on(math.radians(a), z)
        K.fern(bag, 'fougere', 'tige', q - n * .010, L.unit(n + np.array([.2 * math.cos(math.radians(a)), .2, .25 * (1 if z > .5 else -1)])), ln, .080, pairs=8, droop=.75, seed=k)
    for k in range(26):                                                                                        # sporanges : têtes d'épingle qui luisent
        a, z = rnd.uniform(.1, math.pi - .1), rnd.uniform(.20, .95)
        q, n = on(a, z)
        e = q + n * rnd.uniform(.045, .085) + rnd.normal(0, .012, 3)
        L.tube(bag, 'tige', [q - n * .004, (q + e) / 2 + rnd.normal(0, .004, 3), e], [.0024, .0018, .0014], 3, unit=True, caps=False)
        K.ball(bag, 'lueur_spore', e, rnd.uniform(.0065, .0100), n, 4, 6)
    b.bag('ventre', bag, angle=50)
    head = L.Kitbag()
    for k, (x, z, high, r, kind) in enumerate(((-.085, -.045, .080, .048, 0), (-.040, .020, .060, .036, 1), (.095, -.075, .066, .040, 1), (.045, .035, .084, .044, 0), (-.112, -.140, .046, .028, 1), (.110, -.165, .050, .030, 0), (.012, -.205, .040, .022, 1), (-.030, -.240, .034, .018, 0))):
        q = f.cast((x, 1.0, z), (0, -1, 0))
        n = f.normal(q, .015)[0]
        K.cap(head, ('lueur_chapeau', 'lueur_chapeau_vert')[kind], 'lueur_pied', q, L.unit(n + np.array([0, .6, .15])), high, r, seed=k + 40, sides=10, small=True)
    b.bag('corps', head, angle=50)
    for n, line in (('patte', [(.13, .05, .02), (.24, .055, -.02), (.36, .05, .02), (.50, .04, -.01)]), ('patte_bas', [(.66, .05, .01), (.76, .035, -.02), (.90, .035, .02), (1.06, .03, -.01)])):
        g, field = L.Kitbag(), dressed[n][0]                                                                   # mycélium et petits chapeaux des pattes
        for m in (1, -1):
            base = L.spline(np.array(line) * [1, 1, m] + np.array([0, -.010 if m < 0 else 0, .018 * m]), 11)
            base[1:-1] += rnd.normal(0, .0065, (9, 3)) * [.6, .3, 1.2]
            P = field.settle(base, .0004)
            L.tube(g, 'lueur_mycelium', P, np.linspace(.0036, .0014, 11), 3, unit=True, caps=False)
            for j in (2, 5, 8):                                                                         # radicelles
                way = np.array([.030, -.012, (.026 if j == 5 else -.020) * m])
                q = field.settle(np.array([P[j] + way * t_ + rnd.normal(0, .003, 3) * (t_ > 0) for t_ in (0, .8, 1.6)]), .0004)
                L.tube(g, 'lueur_mycelium', q, [.0024, .0017, .0006], 3, unit=True, caps=False)
        x = .30 if n == 'patte' else .70
        for j, (dx, high, r) in enumerate(((0, .060, .034), (.035, .040, .022), (-.030, .034, .018))):
            q = field.cast((x + dx, .2, .012 * (j - 1)), (0, -1, 0))
            K.cap(g, ('lueur_chapeau', 'lueur_chapeau_vert')[j == 1], 'lueur_pied', q, (.15 * (j - 1), 1, .2 * (j - 1)), high, r, seed=j + 60, sides=8, small=True)
        b.bag(n, g, angle=50)
    b.lamp('ventre', (0, 1.22, .50), (.40, 1.0, .72), 2.0, 2.6)
    b.lamp('ventre', (-.50, .86, .56), (.36, .95, .76), 1.3, 2.0)
    b.lamp('ventre', (.50, .86, .56), (.36, .95, .76), 1.3, 2.0)
    b.lamp('corps', (0, .72, -.34), (.40, 1.0, .74), .8, 1.4)


LARGE = [(.13, .460, .050, .050, .050), (.21, .550, .210, .190, .160), (.38, .600, .335, .300, .250), (.60, .605, .378, .330, .275), (.82, .560, .310, .265, .225), (.98, .495, .110, .100, .095)]
GLOBE = [(.13, .470, .046, .046, .046), (.20, .580, .180, .170, .160), (.36, .650, .310, .285, .270), (.56, .665, .345, .310, .300), (.76, .620, .285, .255, .240), (.94, .530, .085, .080, .078)]
YEUX = [(.036, .494, -.396, .0300), (.024, .438, -.418, .0125), (.068, .446, -.402, .0150), (.070, .552, -.332, .0240), (.096, .505, -.352, .0150)]
MODELS = {
    '34.1': dict(colors=OEUFS, palette=MERES, bristles=At.Palette.of((60, 46, 40), (120, 104, 90), (156, 142, 124), root=.8), coat=robe_mere, skins={}, belly=LARGE, leg=1.04, palps=1.05, fangs=1.10, eyes=YEUX, main_eye=.022, brow=.40, eye=oeil_noir((170, 104, 36)), small_eye=oeil_noir((130, 80, 30)), shape=ventre_nid, tris={'ventre': 5200}, bare_belly=True, after=nourrice),
    '34.2': dict(colors=VEUVE, palette=MERES, coat=robe_mere, cover=nue('metal_laque', hide_veuve), fur=0, belly=GLOBE, wide=.96, leg=.74, palps=.82, fangs=1.05, eyes=YEUX, main_eye=.022, brow=.46, eye_mat='lueur_perle', eye=oeil_gemme((150, 26, 24), (14, 3, 6), (190, 70, 40)), small_mat='lueur_perline', small_eye=oeil_gemme((140, 22, 22), (14, 3, 6), (180, 60, 36)),
                 claw=(60, 50, 60), fang_paint=At.corne((120, 24, 26), (12, 10, 14), 5, tip=(150, 40, 36)), tris={'corps': 8200, 'ventre': 3600}, after=veuve),
    '34.3': dict(colors=SOUCHE, palette=MOUSSES, bristles=At.Palette.of((40, 44, 22), (84, 92, 44), (126, 128, 70), root=.8), coat=robe_souche, belly=LARGE, wide=1.06, high=1.05, leg=1.12, palps=1.12, fangs=1.10, hair=.85, leg_hair=.75, belly_hair=.70, eyes=YEUX, main_eye=.022, brow=.44, eye_mat='lueur_perle', eye=oeil_gemme((92, 150, 60), (8, 16, 8), (176, 176, 90)),
                 small_mat='lueur_perline', small_eye=oeil_gemme((84, 140, 58), (8, 16, 8), (160, 164, 84)), claw=(70, 60, 44), fang_paint=At.corne((104, 76, 50), (20, 16, 14), 5), shape=souche, jaw_hair=False, tris={'ventre': 4200}, after=champignons),
}
MODELS['34.1']['skins'] = {'ventre': peau_tendue(MODELS['34.1'])}
MODELS['34.3']['skins'] = {n: ecorce(MODELS['34.3']) for n in ('corps', 'ventre', 'patte', 'patte_bas', 'patte_pied')}

if __name__ == '__main__':
    araignee(34, sys.argv[2], MODELS[sys.argv[3]]).finish()
