"""Ce que toutes les têtes partagent : charnière de la mâchoire, dents, langue, et la peinture des
parties nues (truffe, paupières, lèvres, dedans des oreilles et de la gueule)."""
import math

import numpy as np

import atelier as At
from atelier import F, L, vol
import opus_anatomie as A
import opus_matieres as M


def charniere(hinge, jaw):
    """La mâchoire du bas tourne de jaw radians autour de hinge (y, f) : fn(x, y, f) -> point."""
    c, s = math.cos(jaw), math.sin(jaw)

    def low(x, y, q):
        dy, dq = y - hinge[0], q - hinge[1]
        return (x, hinge[0] + dy * c - dq * s, hinge[1] + dy * s + dq * c)
    low.hinge, low.jaw = hinge, jaw
    return low


def orbite(hd, eye, r, gaze, wide=1.10, tall=0.80, slant=0.0, lid=0.0035, k=0.010, brow=0.0):
    """Paupières d'un œil placé sur le côté de la tête (herbivores) : comme eye_hole, mais la fente
    s'ouvre dans le sens du regard. eye, gaze : côté droit, repère de la tête ; brow : arcade."""
    c = np.asarray(eye, float)
    g = L.unit(np.array([gaze[0], gaze[1], -gaze[2]], float))
    e1 = np.array([0, 0, -1.0]) - g * (-g[2])
    e1 = L.unit(e1)
    e2 = np.cross(g, e1)
    if e2[1] < 0:
        e2 = -e2
    e1, e2 = e1 * math.cos(slant) + e2 * math.sin(slant), e2 * math.cos(slant) - e1 * math.sin(slant)
    if np.cross(e1, e2) @ g < 0:
        e1 = -e1
    turn_ = A.euler(np.stack([e1, e2, g], 1))
    loc = lambda q: (q[0], q[1], -q[2])                                                        # repère du monde -> (x, y, f)
    o = np.array([c[0], c[1], -c[2]])
    hd.ell(c, (r + lid,) * 3, k, None, both=True)
    if brow:
        hd.ell(loc(o + e2 * r * 1.15 + g * r * 0.55 * brow), (r * 1.25, r * 0.42 * min(brow, 1), r * 0.55), k, turn_, both=True)
        hd.ell(loc(o + g * r * 0.95), (r * wide, r * tall, r * 0.85), 0.002, turn_, 'cut', both=True)
    else:
        hd.ell(loc(o + g * r * 0.95), (r * wide, r * tall, r * 0.85), 0.002, turn_, 'cut', both=True)
    hd.ell(c, (r + 0.0008,) * 3, 0.0015, None, 'cut', both=True)
    R_ = r + lid * 0.42
    for sign, fat in ((1, (0.30, 0.62, 0.74, 0.62, 0.30)), (-1, (0.25, 0.48, 0.54, 0.48, 0.25))):
        line = []
        for j in range(9):
            a = math.pi * j / 8
            x, y = math.cos(a) * r * wide, sign * math.sin(a) * r * tall * 1.12
            line.append(loc(o + e1 * x + e2 * y + g * math.sqrt(max(R_ * R_ - x * x - y * y, 1e-6))))
        hd.path(line, [q * lid for q in fat], lid * 0.8, 18, both=True)


def dents(b, hd, low, upper, lower, teeth=((150, 132, 98), (214, 204, 178)), weight=1.4):
    """Dents des deux mâchoires. Chaque ligne : (x, y, f, longueur, rayon, courbure, penché vers
    l'avant), du côté droit ; le côté gauche est le miroir."""
    bag = L.Kitbag()
    o = np.array(low(0, 0, 0))
    ahead, rise = np.array(low(0, 0, 1)) - o, np.array(low(0, 1, 0)) - o
    for k in (1, -1):
        for x, y, q, long, r, bow, lean in upper:
            At.griffe(bag, 'dent', hd.at(x * k, y, q), hd.way(.05 * k, -1, lean), hd.way(0, .1, 1), long * hd.s, r * hd.s, bow, .8, 7 if long > r * 4 else 5, 6 if long > r * 4 else 3, .08)
        for x, y, q, long, r, bow, lean in lower:
            At.griffe(bag, 'dent', hd.at(*low(x * k, y, q)), hd.way(*(rise + lean * ahead + np.array([.08 * k, 0, 0]))), hd.way(*ahead), long * hd.s, r * hd.s, bow, .8, 7 if long > r * 4 else 5, 6 if long > r * 4 else 3, .08)
    b.bag('tete', bag, {'dent': lambda t: M.ivory(t, *teeth, 4)}, weight=weight)


def langue(b, hd, points, side, high, tris=420, colors=((118, 44, 46), (176, 88, 84)), pas=.0026, name='langue'):
    """Langue le long de points (repère de la tête), sillon au milieu."""
    P = hd.pts(points)
    lo, hi = P.min(0) - max(side) * hd.s * 1.4, P.max(0) + max(side) * hd.s * 1.4
    f = vol((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]), pas)
    f.loft(P, np.asarray(side) * hd.s, np.asarray(high) * hd.s, None, .004 * hd.s, 24)
    f.stroke(P + hd.R[:, 1] * max(high) * 1.1 * hd.s, max(side) * .25 * hd.s, max(high) * .35 * hd.s, 0, .5, 16)

    def paint(t):
        a = L.fbm(t.P, 120 / hd.s, 3, 4)
        e, _, _ = L.cells(t.P, 330 / hd.s, 6)
        c = L.mix(*colors, .45 + .7 * a) * (1.1 - .35 * L.step(.2, .6, e))[:, None]
        return c, .0003 * (1 - e)
    return b.put('tete', f.object(name, name, tris), paint, 1.1)


def peau(f, hd, nose=None, eyes=(), eye_r=.015, tears=(), lips=None, ears=(), rim=(24, 20, 20), bare=(40, 36, 38), ear_in=(104, 80, 70), ear_hair=(142, 126, 106),
         grain=420, low=None, mouth=None, gum=((84, 30, 32), (138, 62, 58)), lid=1.40, more=None):
    """Peinture des parties nues d'une tête, par-dessus le pelage.
    nose : (centre, rayons) ; eyes : centres (droite, gauche) ; tears : lignes sombres au coin de
    l'œil ; lips : lignes (points du monde) ; ears : [(pied, pointe, sens de l'ouverture, demi-largeur)] ;
    mouth : (f max, x max) d'une gueule ouverte, avec low (charniere). Repère de la tête partout."""
    bare, rim, ear_in = np.array(bare, F), np.array(rim, F), np.array(ear_in, F)
    s = hd.s
    spots = [hd.at(*e) for e in eyes]
    tears = [f.line(hd.pts(line), 10) for line in tears]

    def paint(t, c, h):
        P, H = t.P, hd.inv(t.P)
        if nose is not None:                                                                    # truffe : grain fin, dessus poli
            d = np.linalg.norm((H - np.array(nose[0], F)) / np.array(nose[1], F), axis=1)
            i = np.nonzero(d < 1.3)[0]
            if len(i):
                m = L.step(1.10, .98, d[i])
                e1, e2, _ = L.cells(P[i], grain, 3)
                g = L.step(.05, .30, e2 - e1)
                up = t.N[i] @ hd.R[:, 1].astype(F)
                col = L.mix(bare * .6, bare * 1.35, g * .7 + .3 * L.step(.2, .9, up))
                col = L.mix(col, bare * 2.6, L.step(.55, .95, up) * .35)
                c[i] = L.mix(c[i], col, m)
                h[i] = h[i] * (1 - m) + m * (g - .5) * F(.21 / grain)
        for e in spots:
            d = np.linalg.norm(P - e.astype(F), axis=1) / F(eye_r * s)
            c = L.mix(c, rim, L.step(lid, lid - .20, d + .10 * L.fbm(P, 90 / s, 2, 5)))
        for line in tears:
            d2, _ = L.seg_dist(P, line)
            c = L.mix(c, rim * 1.5, L.step(eye_r * .35 * s, eye_r * .10 * s, d2) * .75)
        if lips is not None:
            d2 = np.min([L.seg_dist(P, q)[0] for q in lips], axis=0)
            w = eye_r * .23 * s
            c = L.mix(c, rim * 1.1, L.step(w, w * .35, d2 + w * .35 * L.fbm(P, 60 / s, 2, 4)) * .92)
        for foot, tip, out, r in ears:                                                          # dedans de l'oreille
            foot, tip, out = np.array(foot, float), np.array(tip, float), L.unit(out)
            d, _ = L.seg_dist(H, np.array([foot + (tip - foot) * .12, tip]) + out * r * .25)
            face = t.N @ (hd.R @ (out * [1, 1, -1])).astype(F)
            m = L.step(r, r * .58, d) * L.step(.10, .55, face)
            ax = L.unit(tip - foot)
            w = np.cross(ax, out)
            fur = L.fbm(np.stack([H @ w.astype(F) * 420 * .024 / r, H @ ax.astype(F) * 40 * .024 / r, H[:, 0] * 0], 1).astype(F), 1.0, 2, 7)
            deep = L.step(.75, .05, (H - foot.astype(F)) @ ax.astype(F) / F(np.linalg.norm(tip - foot)))
            c = L.mix(c, L.mix(L.mix(ear_in, ear_in * .55, deep * .8), ear_hair, L.step(.0, .6, fur) * .40), m)
        if mouth and low is not None and low.jaw:                                               # dedans de la gueule
            (qmax, xmax), (hy, hq) = mouth, low.hinge
            c_, s_ = math.cos(low.jaw), math.sin(low.jaw)
            y, q = H[:, 1] - F(hy), H[:, 2] - F(hq)
            ly = y * F(c_) + q * F(s_)
            i = np.nonzero((q > -.13 * qmax) & (H[:, 2] < qmax) & (np.abs(H[:, 0]) < xmax) & (y < .08 * qmax) & (ly > -.08 * qmax))[0]
            if len(i):
                k = qmax / .200
                m = At.dedans(f, P[i], t.N[i], .010 * k * s, .095 * k * s, 12)
                up = t.N[i] @ hd.R[:, 1].astype(F)
                m = m * np.where(up < 0, L.step(-.016 * k, -.004 * k, y[i]), L.step(-.016 * k, -.008 * k, ly[i]))
                m = np.maximum(m, L.step(.075 * k, .060 * k, H[i, 2]) * L.step(.75 * xmax, .55 * xmax, np.abs(H[i, 0])) * L.step(.012 * k, .004 * k, y[i]) * L.step(-.014 * k, -.004 * k, ly[i]))
                wet = L.fbm(P[i], 60 / (k * s), 3, 9)
                ribs = L.step(.55, .95, np.sin(H[i, 2] * 620 / k + 1.5 * wet)) * (up < 0)
                c[i] = L.mix(c[i], L.mix(*gum, .5 + .8 * wet) * (1 - .30 * ribs)[:, None], m)
                c[i] = L.mix(c[i], rim * 1.1, np.clip(m * (1 - m) * 4, 0, 1) * .85)
        if more is not None:
            c, h = more(t, c, h, H)
        return c, h
    return paint
