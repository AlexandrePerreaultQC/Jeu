"""PNJ 13, seigneur du château : trois propositions d'Opus.
13.1 Le seigneur de la citadelle noire ; 13.2 Le roi au masque d'or ; 13.3 Le seigneur aux freux."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import coiffes as Q
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V
from garde_chateau import plumes, grenat

BLACK = dict(dark=(15, 15, 18), light=(92, 90, 94))


def acier(rust=0.1, polish=1.0, seed=5, **more):
    base = dict(BLACK)
    base.update(more)
    return lambda t: E.acier(t, rust=rust, polish=polish, seed=seed, **base)


def grande_epee(garde, pommeau, half=0.092, lame='metal_lame', grip='cuir_poignee', **more):
    """Grande épée du seigneur, debout : lame de 0,16 à 1,55 m, longue fusée."""
    w = Perso('arme')
    w.put('arme', R.lame_epee('lame', lame, half, y0=0.160, y1=1.550, tip=0.20, thick=0.014, tris=900, **more))
    b = L.Kitbag()
    R.poignee(b, grip, -0.310, 0.105, 0.0175, 15, 8, 0.0016)
    garde(b)
    pommeau(b)
    w.bag('arme', b, 42)
    return w


# --- 13.1 : le seigneur de la citadelle noire ----------------------------------------------------------

def tour(bag, at, r, low, high, roof, way=(0, 1, 0), stone='metal_pierre', slate='metal_ardoise', trim='metal_cuivre', lit='lueur_fenetre', out=None, windows=2, sides=9, merlons=0, frame=None):
    """Tour ronde : fût, encorbellement, toit pointu (ou créneaux), fenêtres allumées du côté out.
    at : pied de l'axe ; low, high : bas et haut du fût ; roof : hauteur du toit."""
    sub, done = X.pose(bag, at, (0, 0, -1), way) if way != (0, 1, 0) else (bag, None)
    c = np.zeros(3) if done else np.asarray(at, float)
    R.tourne(sub, stone, [(r * 1.22, high), (r * 1.22, high - r * 0.42), (r, high - r * 0.95), (r * 1.02, low + r * 0.4), (r * 1.14, low)], sides, c, 1, 1, 0.0)
    if roof:
        R.tourne(sub, slate, [(0.0, high + roof), (r * 0.34, high + roof * 0.66), (r * 0.80, high + roof * 0.26), (r * 1.46, high - r * 0.10), (r * 1.18, high - r * 0.14)], sides, c, 1, 1, 0.0)
        K.dome(sub, trim, c + (0, high + roof - r * 0.10, 0), (0, 1, 0), r * 0.17, 2.4, 5, 1)
    for k in range(merlons):
        a = (k + 0.5) / merlons * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        merlon(sub, stone, c + w * r * 1.12 + (0, high, 0), w, r * 0.46, r * 0.62, r * 0.30)
    dirs = [np.asarray(out, float)] if out is not None else [np.array([0, 0, -1.0])]
    for d in dirs:
        d = L.unit(d * (1, 0, 1))
        for k in range(windows):
            y = high - r * 1.45 - k * r * 1.75
            if y - r * 0.4 > low:
                fenetre(sub, c + d * r * 1.0 + (0, y, 0), d, r * 0.50, r * 1.12, lit, frame)
    if done:
        done()


def merlon(bag, mat, at, out, wide, high, thick):
    """Créneau : petit bloc debout sur at."""
    n = L.unit(np.asarray(out, float))
    s = L.unit(np.cross((0, 1.0, 0), n))
    u = np.cross(n, s)
    at = np.asarray(at, float)
    G = np.array([[at + s * x * wide / 2 + u * high * y + n * thick / 2 for x in (-1, 1)] for y in (1.0, -0.10)])
    H.coque(bag, mat, G, thick, n)


def fenetre(bag, at, out, wide, high, lit='lueur_fenetre', frame='metal_cuivre'):
    """Fenêtre allumée en plein cintre, posée sur un mur, et son encadrement."""
    n = L.unit(np.asarray(out, float))
    s = L.unit(np.cross((0, 1.0, 0), n))
    u = np.cross(n, s)
    at = np.asarray(at, float) + n * 0.0008
    w = wide / 2
    top = [(w * math.sin(a), high / 2 - w + w * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 5)]
    G = np.array([[at + s * x + u * y for x, y in top], [at + s * x - u * high / 2 for x, _ in top]])
    if np.cross(G[1, 0] - G[0, 0], G[0, -1] - G[0, 0]) @ n < 0:
        G = G[:, ::-1]
    bag.grid(lit, G, np.array([0.0, high]), np.linspace(0, wide, 5))   # une simple vitre : le mur est derrière
    ring = [at + s * x + u * y for x, y in top] + [at + s * w - u * high / 2, at - s * w - u * high / 2]
    if frame:
        K.closed_tube(bag, frame, np.array(ring), max(wide * 0.10, 0.0009), 4, n)


def pierre(t, dark=(22, 22, 26), light=(98, 97, 102), row=0.0125, seed=3, **more):
    """Fer forgé en appareil de pierre : assises et joints gravés, arêtes usées."""
    c, h = E.acier(t, dark, light, rust=0.10, seed=seed, polish=0.8, soot=0.35, **more)
    v = t.P[:, 1] / row
    k = np.floor(v)
    a = np.arctan2(t.P[:, 0], -t.P[:, 2]) * np.maximum(np.hypot(t.P[:, 0], t.P[:, 2]), 0.02) / (row * 1.9) + 0.5 * (k % 2)
    joint = np.maximum(np.exp(-(((v - k - 0.5) * 0 + np.minimum(v - k, 1 - v + k)) * row / 0.0007) ** 2), np.exp(-((np.minimum(a - np.floor(a), 1 - a + np.floor(a)) * row * 1.9 / 0.0007) ** 2)))
    joint = joint * t.fine(0.004) * (np.abs(t.N[:, 1]) < 0.75)
    tone = 0.90 + 0.22 * ((np.sin(k * 12.9 + np.floor(a) * 78.2) * 43758.5) % 1)
    return c * (tone * (1 - 0.62 * joint))[:, None], h - 0.0009 * joint


def ardoise(t, low=(24, 27, 36), high=(74, 80, 96), row=0.0095, seed=5):
    """Toit d'ardoises : rangs d'écailles, bord clair, reflet bleu."""
    y = t.S / row
    k = np.floor(y)
    x = t.V / (row * 0.9) + 0.5 * (k % 2)
    fx = np.abs(x - np.floor(x) - 0.5) * 2
    f = y - k
    edge = np.exp(-(((f - 0.90 + 0.34 * fx ** 2) * row / 0.0009) ** 2)) * t.fine(0.003)
    gap = np.exp(-(((1 - fx) * row * 0.45 / 0.0005) ** 2)) * t.fine(0.003)
    n = L.pmap(lambda p: L.fbm(p, 60, 3, seed), t.P)
    tone = 0.80 + 0.40 * ((np.sin(k * 12.9 + np.floor(x) * 78.2) * 43758.5) % 1)
    c = L.mix(low, high, np.clip(0.35 + 0.35 * n + 0.45 * L.step(0.1, 0.9, t.N[:, 1]), 0, 1)) * tone[:, None]
    c = L.mix(c, np.asarray(high, F) * 1.35, edge * 0.7)
    return c * (1 - 0.6 * gap)[:, None], 0.0005 * f - 0.0006 * gap


def fenetres(t, seed=3):
    """Lumière de chandelle derrière un vitrail au plomb."""
    n = L.pmap(lambda p: L.fbm(p, 90, 2, seed), t.P)
    c = L.mix((206, 92, 22), (255, 190, 88), np.clip(0.55 + 0.6 * n, 0, 1))
    return c, np.zeros(len(t), F)


def cape_citadelle(t):
    """Cape noire doublée de cramoisi : la citadelle brodée au fil d'or, galon, ourlet."""
    c, h = E.drap(t, (19, 17, 20), (52, 46, 50), 11, dirt=0.35, worn=0.25, mud=(0.62, 0.34), dirt_color=(66, 56, 48))
    face = ((t.G > 0.9995) & (t.G < 1.9)).astype(F)
    gold = np.array([188, 138, 62], F)
    x, s = np.abs(t.V), t.S - 0.44
    satin = (0.84 + 0.22 * np.sin((t.S - t.V) * 1500) * t.fine(0.004))[:, None]

    def bloc(x0, x1, y0, y1):
        return L.step(0.0014, -0.0014, np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - s, s - y1)))

    def toit(cx, w, y0, y1):   # pointe en haut
        k = np.clip((s - y0) / (y1 - y0), 0, 1)
        return L.step(0.0014, -0.0014, np.maximum(np.abs(x - cx) - w * k, np.maximum(y0 - s, s - y1)))
    m = np.zeros(len(t), F)
    for part in (bloc(-1, 0.034, -0.120, 0.150), toit(0.0, 0.046, -0.215, -0.120), bloc(0.064, 0.096, -0.040, 0.150), toit(0.080, 0.026, -0.115, -0.040), bloc(0.034, 0.064, 0.045, 0.150),
                 bloc(0.126, 0.150, 0.030, 0.150), toit(0.138, 0.021, -0.035, 0.030), bloc(0.096, 0.126, 0.085, 0.150), bloc(-1, 0.172, 0.150, 0.166)):
        m = np.maximum(m, part)
    for q in (0.041, 0.056, 0.103, 0.118):
        m = np.maximum(m, bloc(q - 0.0045, q + 0.0045, 0.034 if q < 0.09 else 0.074, 0.046 if q < 0.09 else 0.086))
    dark = np.maximum(L.step(0.0012, -0.0012, np.maximum(np.hypot(x, np.minimum(s - 0.110, 0)) - 0.015, s - 0.150)), L.step(0.0012, -0.0012, np.maximum(np.abs(x - 0.0) - 0.006, np.abs(s + 0.052) - 0.018)))
    dark = np.maximum(dark, L.step(0.0012, -0.0012, np.maximum(np.abs(x - 0.080) - 0.0045, np.abs(s - 0.004) - 0.014)))
    m = np.clip(m - dark, 0, 1)
    ray = np.abs(((np.arctan2(t.V, -(s + 0.02)) / 0.17) % 1) - 0.5)
    r = np.hypot(t.V, s + 0.02)
    glow = L.step(0.10, 0.02, ray * (r / 0.30)) * L.step(0.205, 0.215, r) * L.step(0.292, 0.284, r) * (s < 0.02)
    c = L.mix(c, gold * satin, np.clip(m + glow * 0.8, 0, 1) * face * 0.95)
    c = L.mix(c, np.array([226, 128, 40], F) * satin, dark * face * 0.9)
    d = t.G - 1
    band = L.step(0.0215, 0.0205, d) * L.step(0.0075, 0.0085, d) * face
    los = np.abs((((t.S + t.V) / 0.020) % 1) - 0.5) + np.abs((((t.S - t.V) / 0.020) % 1) - 0.5)
    c = L.mix(c, L.mix(gold * 0.55, gold, L.step(0.40, 0.55, los)) * satin, band * 0.95)
    red, _ = E.drap(t, (50, 12, 15), (108, 32, 32), 12, dirt=0.25, worn=0.2)
    return L.mix(c, red, L.step(1.9, 2.1, t.G)), h + 0.0006 * (m * face + band)


def un():
    fresh()
    regime(0.66)
    p = Perso('corps')
    body = C.tronc(carrure=1.10, poitrine=1.10, taille=1.06, plat=True)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.480, (0.198, 0.158), (0.278, 0.244), 9, 0.014, 4, slit=0.24), None, 0.010, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.004, 6, 3), mesh=False)
    B.haut_bas(p, coat, 'cotte', 'drap_cotte', (700, 1500))
    # Cuirasse noire ; la façade de la citadelle y est rapportée en fer clair

    def work(q, n):
        x, y = np.abs(q[:, 0]), q[:, 1]
        plate = 0.0040 * np.exp(-(((x - 0.150 - 0.12 * np.clip(y - 1.12, 0, 1)) / 0.006) ** 2)) * (q[:, 2] < 0.02)
        spine = 0.0040 * np.exp(-((q[:, 0] / 0.012) ** 2)) * (q[:, 2] > 0.05)
        return plate + spine
    steel, sf, inside = R.plastron(body, 0.0028, 0.010, 0.012, 0.985, 0.110, 0.112, 0.020, keel=0.002, rim=0.0, relief=work, name='cuirasse', mat='metal_noir', tris=2000)
    p.put('torse', steel)
    bag = L.Kitbag()
    R.ourler(bag, 'metal_cuivre', sf, inside, 0.990, r=0.0054)

    def face(x, y, out=0.0):
        return np.asarray(sf.front(x, y), float) + (0, 0, -out)

    def mur(x0, x1, y0, y1, out, mat='metal_pierre', cols=4, rows=4, thick=0.012):
        H.coque(bag, mat, np.array([[face(x, y, out) for x in np.linspace(x0, x1, cols)] for y in np.linspace(y1, y0, rows)]), thick, (0, 0, -1))

    def crenes(x0, x1, y, out, count, high=0.014):
        w = (x1 - x0) / (count * 2 - 1)
        for k in range(count):
            mur(x0 + 2 * k * w, x0 + (2 * k + 1) * w, y, y + high, out, cols=2, rows=2)
    mur(-0.158, 0.158, 0.996, 1.112, 0.004, cols=9)                          # enceinte basse
    crenes(-0.158, 0.158, 1.112, 0.004, 9, 0.013)
    mur(-0.052, 0.052, 0.996, 1.176, 0.012, cols=5)                          # châtelet
    crenes(-0.054, 0.054, 1.176, 0.014, 4, 0.016)
    mur(-0.034, 0.034, 1.150, 1.270, 0.007, cols=4)                          # donjon
    crenes(-0.036, 0.036, 1.270, 0.009, 3, 0.015)
    for s in (-1, 1):
        for x, r, y1, roof in ((0.082, 0.0215, 1.232, 0.075), (0.137, 0.0170, 1.170, 0.058)):
            c = face(s * x, 1.10, 0.004)
            base_ = np.array([[face(s * x + r * k * math.sin(a), y, 0.004 + r * k * math.cos(a) * 0.85) for a in np.linspace(-1.45, 1.45, 6)] for k, y in ((1.22, y1), (1.22, y1 - r * 0.5), (1.0, y1 - r * 1.1), (1.0, 1.10), (1.10, 0.996))])
            H.coque(bag, 'metal_pierre', base_, 0.004, None)
            top = face(s * x, y1 + roof, 0.005)
            cone = np.array([[top + (0, 0, 0) for a in range(6)], *[[face(s * x + r * k * math.sin(a), y1 + roof * q, 0.004 + r * k * math.cos(a) * 0.85) for a in np.linspace(-1.45, 1.45, 6)] for k, q in ((0.45, 0.60), (0.95, 0.22), (1.52, -0.05))]])
            cone[0] += np.array([[1e-4 * j, 0, 0] for j in range(6)])
            H.coque(bag, 'metal_ardoise', cone, 0.004, None)
            K.dome(bag, 'metal_cuivre', top + (0, 0.002, -0.002), (0, 1, -0.2), 0.0042, 2.4, 5, 1)
            for q in (0, 1):
                y = y1 - r * 1.9 - 0.046 * q
                f = face(s * x, y, 0.004 + r * 0.87)
                fenetre(bag, f, (0, 0.05, -1), 0.0115, 0.027)
    for x, y in ((0.0, 1.232), (-0.024, 1.158), (0.024, 1.158)):
        fenetre(bag, face(x, y, 0.0075 if y > 1.2 else 0.0125), (0, 0.05, -1), 0.0120, 0.028)
    for x in (-0.112, 0.112):
        fenetre(bag, face(x, 1.062, 0.0045), (0, 0.05, -1), 0.0100, 0.024)
    door = [(0.0290 * math.sin(a), 1.076 + 0.031 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]
    H.coque(bag, 'lueur_fenetre', np.array([[face(x, y, 0.0135) for x, y in door], [face(x, 1.000, 0.0135) for x, _ in door]]), 0.002, (0, 0, -1))
    K.closed_tube(bag, 'metal_cuivre', [face(x, y, 0.0145) for x, y in door] + [face(0.029, 0.998, 0.0145), face(-0.029, 0.998, 0.0145)], 0.0042, 6, (0, 0, -1))
    for x in (-0.018, -0.006, 0.006, 0.018):   # herse
        L.tube(bag, 'metal_noir', [face(x, 1.076 + math.sqrt(max(0.031 ** 2 - x * x, 0)) - 0.001, 0.0155), face(x, 1.030, 0.0155), face(x, 1.014, 0.0155)], [0.0026, 0.0026, 0.0006], 4)
    for y in (1.080, 1.052, 1.028):
        L.tube(bag, 'metal_noir', [face(x, y, 0.0160) for x in (-0.029, 0.0, 0.029)], 0.0021, 4)
    # Cape noire : agrafes en tours, chaîne, broderie d'or au dos
    cloak, cn = H.cape(bag, 'drap_cape', 1.440, 0.300, 1.62, None, 0.262, 0.120, (0.170, 0.300), 11, 25, 9, 0.034, 0.008, 0.050, 4, (0.0, 0.030), 0.0, 0.0)
    fur = L.Field(L.ticks(-0.290, 0.290, 0.0042 * STEP), L.ticks(1.300, 1.560, 0.0042 * STEP), L.ticks(-0.200, 0.260, 0.0042 * STEP))
    half = [(0.0, 1.492, 0.128), (0.085, 1.490, 0.098), (0.158, 1.470, 0.030), (0.176, 1.432, -0.060), (0.150, 1.372, -0.128)]
    loop = L.spline(half, 20)
    loop = np.asarray(sf.settle(loop, 0.022), float)
    loop = np.concatenate([(loop * (-1, 1, 1))[:0:-1], loop])
    loop = K.smooth_line(loop, 2, False)
    fur.path(loop, np.interp(np.abs(np.linspace(-1, 1, len(loop))), [0, 0.7, 1.0], [0.040, 0.036, 0.024]), 0.004, len(loop) * 2)
    out = lambda q: np.stack([q[:, 0], (q[:, 1] - 1.56) * 0.9, (q[:, 2] - 0.0) * 1.0], 1)
    hair = fur.copy()
    hair.push(lambda q, n: 0.0100 * L.gnoise(W.combed(q.astype(F), W.lay(out)(q, n), 30, 0.16, 3), 3), None, None, 0.05)
    p.put('torse', fur.object('col_fourrure', 'fourrure_col', 1300, detail=hair))
    top = H.union(sf, fur)
    for r, long, seed in ((0.026, 0.062, 2), (0.000, 0.048, 5)):
        way = L.unit(np.stack([loop[:, 0], (loop[:, 1] - 1.54) * 1.2, loop[:, 2] - 0.0], 1))
        P = np.asarray(top.settle(loop + way * (0.012 + r), -0.004), float)
        X.frange(bag, 'fourrure_touffe', top, P, long, 0.0135, way + (0, -0.35, 0), lift=0.006, puff=0.014, jag=0.55, lead=0.50, gravity=0.45, sway=0.40, rows=2, seed=seed, ends=False)
    clasp = []
    for s in (-1, 1):
        q = top.front(s * 0.142, 1.392) + (0, 0, -0.006)
        n = L.unit(np.array([s * 0.25, 0.10, -1.0]))
        K.dome(bag, 'metal_noir', q, n, 0.032, 0.34, 16, 2)
        t1 = L.unit(np.cross((0, 1.0, 0), n))
        K.closed_tube(bag, 'metal_cuivre', [q + n * 0.003 + 0.0325 * (t1 * math.cos(a) + np.cross(n, t1) * math.sin(a)) for a in np.arange(16) / 16 * math.tau], 0.0042, 6, n)
        sub, done = X.pose(bag, q + n * 0.011, n)
        tour(sub, (0, -0.020, 0.0), 0.0100, 0.0, 0.034, 0.020, sides=8, windows=1)
        done()
        clasp.append(q + n * 0.012)
    P = L.spline([clasp[0] + (0.026, -0.008, 0), top.front(-0.05, 1.352) + (0, 0, -0.022), top.front(0.05, 1.352) + (0, 0, -0.022), clasp[1] + (-0.026, -0.008, 0)], 13)
    K.chain(bag, 'metal_cuivre', P, 0.034, 0.0040, None, 8, 4)
    p.bag('torse', bag, 42)
    # Ceinture, jupe d'ardoises, trousseau
    low = L.Kitbag()
    belt = B.ceinture(p, coat, 0.945, 0.060, boucle=(0.080, 0.074), bag=low, lift=0.005, thick=0.010, metal='metal_cuivre', clous=0.075)
    for s in (-1, 1):
        H.ecailles(low, 'ardoise', coat, (0.735, 0.785, 0.835, 0.885, 0.925), 8, 0.078, 0.054, (0, 0.004), 0.010, 0.014, 0.004, s * 1.12 - 0.86, s * 1.12 + 0.86, 0.35, 3 + s)
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(-0.62)
    X.anneau(low, 'metal_cuivre', belt[0][k] + belt[1][k] * 0.020 - (0, 0.050, 0), 0.026, 0.0036, belt[1][k] * (1, 0, 1), 14, 5)
    for j, (dx, long) in enumerate(((-0.012, 0.150), (0.004, 0.175), (0.018, 0.135))):
        R.clef(low, 'metal_vieil', belt[0][k] + belt[1][k] * (0.022 + 0.006 * j) + (dx, -0.070, 0), (dx * 3, -1, 0), L.unit(np.cross(belt[1][k], (0, 1, 0))), long, 0.0044)
    H.pan(low, 'drap_pan', coat, 0.0, 0.925, 0.520, 0.150, 0.014, 0.030, 9, 5, 0.006, 0.006, 1.10, 0.0, 4, point=0.045)
    p.bag('bassin', low, 42)
    # Bras : épaulières en bastions crénelés, canons, gantelets
    arm = B.manche(p, gros=1.08, ampleur=0.006, amp=0.004, mat='maille_manche', room=0.05, tris=700)
    fore = B.avant_manche(p, gros=1.08, ampleur=0.003, amp=0.003, mat='maille_manche', tris=600)
    b = L.Kitbag()
    cap, capn = R.spaliere(b, 'metal_noir', arm, (0.128, 0.108, 0.128), (0.002, -0.006, 0), (0.86, 0.52, 0.0), 2, rim_mat='metal_cuivre', high=0.050)
    sub, done = X.pose(b, (0.020, 0.052, 0.0), (0, 0, -1), L.unit(np.array([0.34, 1.0, 0.0])))
    ring_ = lambda r, y, n=20: [(r * math.sin(a), y, -r * math.cos(a)) for a in np.arange(n) / n * math.tau]
    R.tourne(sub, 'metal_pierre', [(0.074, 0.036), (0.092, 0.036), (0.092, 0.020), (0.081, 0.004), (0.084, -0.030)], 20, (0, 0, 0), 1, 1, 0.0)
    H.coque(sub, 'metal_noir', np.array([[(r * math.sin(a), 0.030, -r * math.cos(a)) for a in np.linspace(0, math.tau, 13)] for r in (0.004, 0.081)]), 0.002, (0, 1, 0))
    K.closed_tube(sub, 'metal_cuivre', ring_(0.0835, 0.002), 0.0034, 5)
    for k in range(10):
        a = (k + 0.5) / 10 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        merlon(sub, 'metal_pierre', w * 0.0845 + (0, 0.036, 0), w, 0.030, 0.026, 0.0150)
    for a in (0.28, 0.95, 1.62, 2.29, 2.96):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        fenetre(sub, w * 0.0835 + (0, -0.0145, 0), w, 0.0115, 0.026)
    done()
    p.bag('bras_d', b, 42)
    b = L.Kitbag()
    R.coudiere(b, 'metal_noir', 0.080, rim_mat='metal_cuivre', stud='metal_cuivre')
    G = R.canon(b, 'metal_noir', fore, (-0.050, -0.092, -0.150, -0.190), 0.006, 'metal_cuivre', flare=0.014)
    for k in range(9):   # créneaux au bord du canon
        a = (k + 0.5) / 9 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        merlon(b, 'metal_noir', H._around(fore, -0.052, a, (0, -0.012), 0.0150), w, 0.018, 0.014, 0.004)
    p.bag('avant_bras_d', b, 42)
    fist, marks = B.main(p, gros=1.08, gant=True, tris=1200)
    R.gantelet(p, 'd', fist, marks, 'metal_noir', 'metal_cuivre', gros=1.07)
    thigh, boot, foot = B.jambes(p, 1.06, 'maille_jambe', haut=-0.045, revers=0.0, sangles=0, ampleur=0.005, amp=0.004)
    b = L.Kitbag()
    R.cuissot(b, 'metal_noir', thigh, (-0.200, -0.250, -0.300, -0.340), 0.006, 'metal_cuivre')
    p.bag('cuisse_d', b, 42)
    b = L.Kitbag()
    R.genouillere(b, 'metal_noir', 0.094, rim_mat='metal_cuivre', stud='metal_cuivre')
    R.greve(b, 'metal_noir', boot, lift=0.005, rim_mat='metal_cuivre', keel=0.010)
    p.bag('tibia_d', b, 42)
    b = L.Kitbag()
    R.soleret(b, 'metal_noir', foot, 5)
    p.bag('pied_d', b, 42)
    # Tête : vieux seigneur sévère, barbe grise taillée, couronne en citadelle
    v = V.Visage(largeur=1.0, longueur=1.02, machoire=1.10, menton=1.10, pommettes=1.12, joues=-0.25, nez=1.14, nez_large=1.0, bosse=0.55, arcade=1.30, front=0.1, rides=0.62, froncement=0.75, ouvert=0.36, levres=0.80, bouche=0.98, sourire=-0.35, oreilles=1.0, poches=0.55, tombe=0.2)
    p.put('tete', v.skin(tris=4200))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.moustache(v, thick=0.0105, wide=0.0095, droop=0.022, reach=0.038, tris=460, seed=4)[0])
    p.put('tete', Q.barbe(v, full=0.0085, chin=0.030, low=-0.132, tris=1300, seed=6)[0])
    p.put('tete', Q.cheveux(v, 'chevelure', 'poil_tete', 0.014, 1500, 3, way=lambda x, y, f: (x * 3.5, 0.15 - 1.1 * L.step(0.045, -0.02, y), x * 0 - 1.0), high=0.01)[0])
    b = L.Kitbag()
    crown(b)
    p.bag('tete', b, 42)
    p.cache('peau_tete', lambda q: (q[:, 1] > 1.712) & (np.hypot(q[:, 0] / 0.104, (q[:, 2] - 0.014) / 0.126) < 1.0))
    p.cache('cotte_haut', lambda q: inside(q) > 0.018).cache('avant_d', lambda q: (q[:, 1] < -0.070) & (q[:, 1] > -0.176)).cache('botte_d', lambda q: (q[:, 1] < -0.075) & (q[:, 1] > -0.275))
    p.cache('jambe_haut_d', lambda q: (q[:, 1] < -0.225) & (q[:, 1] > -0.320))
    # --- Peinture
    copper = lambda t: E.laiton(t, (54, 38, 22), (158, 116, 64), seed=4, verdigris=0.10)

    def porte(v_, s_):   # la herse brodée du pan
        s_ = s_ - 0.215
        k = np.abs(v_)
        bars = L.step(0.0030, 0.0018, np.abs(((v_ / 0.0200) % 1) - 0.5) * 0.0200) * (k < 0.041) * (s_ > -0.050) * (s_ < 0.052)
        cross = np.max([L.step(0.0030, 0.0018, np.abs(s_ - q)) for q in (-0.028, 0.0, 0.028)], 0) * (k < 0.041)
        frame = L.step(0.0034, 0.0022, np.abs(np.where(s_ > -0.030, k - 0.044, np.hypot(k, (s_ + 0.030)) - 0.044))) * (s_ < 0.054)
        return np.maximum(np.maximum(bars * (np.hypot(k, np.minimum(s_ + 0.030, 0)) < 0.044), cross), frame)
    p.paint(drap_cotte=lambda t: E.drap(t, (24, 20, 23), (62, 52, 55), 3, dirt=0.35, mud=(0.64, 0.48)), drap_cape=cape_citadelle, drap_pan=E.pan_brode((44, 11, 14), (98, 29, 29), (184, 134, 62), porte, seed=5, wide=0.012, lining=(30, 20, 20), dirt=0.3),
            maille_manche=lambda t: E.maille(t, (22, 22, 25), (112, 110, 112), seed=2, rust=0.1, radius=0.066), maille_jambe=lambda t: E.maille(t, (22, 22, 25), (112, 110, 112), seed=2, rust=0.15, radius=0.090),
            metal_noir=acier(0.10, 1.0, 5), metal_pierre=pierre, metal_ardoise=ardoise, metal_cuivre=copper, metal_vieil=acier(0.35, 0.8, 7, light=(120, 114, 106)), lueur_fenetre=fenetres,
            cuir_ceinture=E.cuir((30, 22, 20), (78, 56, 44), width=0.060), cuir_botte=B.cuir_botte((28, 24, 23), (70, 56, 48), amount=0.4), cuir_gant=E.cuir((28, 23, 22), (72, 56, 46), seed=6),
            fourrure_col=lambda t: X.fourrure(t, (18, 17, 19), (48, 45, 48), (96, 92, 94), along=out, seed=3),
            poil_barbe=E.poil((58, 56, 56), (116, 113, 111), (182, 178, 174), seed=2), poil_tete=E.poil((50, 48, 50), (106, 103, 103), (174, 170, 168), (0, -0.4, 1), seed=3))
    p.tile(fourrure_touffe=T.Swatch(E.fourrure_tile((18, 17, 19), (50, 47, 50), (100, 96, 98), 5, 24), 0.055, 0.17, 1.4, unit=True),
           ardoise=T.Swatch(E.lamelle_tile((30, 33, 42), (78, 84, 100), (136, 142, 158), 3, holes=False, rust=(70, 62, 56), amount=0.15), 0.080, 0.056, 1.3, unit=True))
    p.finesse('maille', 1.3)
    p.finesse('torse_drap_cape', 0.9)
    B.peindre_tete(p, v, 'pale', (112, 126, 140), 0.5, seed=9, stubble=0.6, stubble_color=(120, 116, 116), brow=(92, 88, 88), brow_thick=1.7, dirt=0.10, ruddy=0.7, scars=[([(-0.052, 0.036, 0.085), (-0.046, 0.004, 0.088), (-0.048, -0.030, 0.084)], 0.0022)])
    return p, armes_citadelle(copper)


def crown(b, y0=1.700):
    """Couronne murale : l'enceinte noire autour du front, huit tours aux toits d'ardoise, fenêtres
    allumées ; la plus haute devant."""
    cz, rx, rz = 0.012, 0.1085, 0.1290
    ring = lambda a, k=1.0, y=0.0: np.array([rx * k * math.sin(a), y0 + y, cz - rz * k * math.cos(a)])
    n = 32
    A_ = np.arange(n) / n * math.tau
    rows = np.array([[ring(a, k, y) for a in A_] for k, y in ((0.945, 0.034), (1.045, 0.034), (1.045, 0.024), (1.0, 0.015), (1.0, -0.012), (1.035, -0.018), (1.035, -0.028), (0.955, -0.028))])
    S = np.array([0, 0.011, 0.021, 0.033, 0.060, 0.068, 0.078, 0.087])
    b.grid('metal_pierre', rows, S, np.linspace(0, 0.75, n + 1), closed=True, grads=np.repeat(1 + np.array([0.02, 0.0, 0.01, 0.02, 0.02, 0.01, 0.0, 0.02]), n))
    K.closed_tube(b, 'metal_cuivre', [ring(a, 1.040, -0.023) for a in A_], 0.0042, 5)
    for k in range(24):
        a = (k + 0.5) / 24 * math.tau
        w = L.unit(np.array([math.sin(a) / rx, 0, -math.cos(a) / rz]))
        merlon(b, 'metal_pierre', ring(a, 0.995, 0.034), w, 0.0155, 0.0145, 0.0095)
    spec = [(0.0, 0.0205, 0.088, 0.066, 2), (0.70, 0.0165, 0.064, 0.052, 1), (-0.70, 0.0165, 0.064, 0.052, 1), (1.45, 0.0180, 0.074, 0.058, 2), (-1.45, 0.0180, 0.074, 0.058, 2), (2.30, 0.0155, 0.056, 0.048, 1), (-2.30, 0.0155, 0.056, 0.048, 1), (math.pi, 0.0195, 0.082, 0.064, 2)]
    for a, r, high, roof, windows in spec:
        w = L.unit(np.array([math.sin(a), 0, -math.cos(a)]))
        c = ring(a, 1.0) * (1, 0, 1) + (0, y0, 0)
        tour(b, c, r, -0.034, high, roof, out=w, windows=windows + 1, sides=9)
    for k in range(8):   # fenêtres basses entre les tours
        a = (k + 0.5) / 8 * math.tau
        w = L.unit(np.array([math.sin(a) / rx, 0, -math.cos(a) / rz]))
        for d in (-0.13, 0.13):
            fenetre(b, ring(a + d, 1.004, 0.001), w, 0.0088, 0.0180, frame=None)


def armes_citadelle(copper):
    def garde(b):
        # une muraille en travers de la lame, une tour couchée à chaque bout
        def bloc(x0, x1, y0, y1, z, mat):
            G = np.array([[(x, y, -z) for x in np.linspace(x0, x1, 3)] for y in (y1, y0)])
            H.coque(b, mat, G, 2 * z, (0, 0, -1))
        bloc(-0.135, 0.135, 0.112, 0.148, 0.0165, 'metal_pierre')
        bloc(-0.050, 0.050, 0.106, 0.172, 0.0215, 'metal_pierre')
        for k in range(8):
            x = -0.122 + 0.244 * k / 7
            if abs(x) > 0.055:
                bloc(x - 0.0085, x + 0.0085, 0.148, 0.163, 0.0165, 'metal_pierre')
        for x in (-0.040, -0.0135, 0.0135, 0.040):
            for z in (-1, 1):
                merlon(b, 'metal_pierre', (x, 0.172, z * 0.0165), (0, 0, z), 0.0150, 0.0150, 0.0095)
        for z in (-1, 1):
            fenetre(b, (0, 0.136, z * 0.0218), (0, 0, z), 0.020, 0.040)
            for x in (-0.030, 0.030):
                fenetre(b, (x, 0.140, z * 0.0218), (0, 0, z), 0.0095, 0.022)
        for s in (-1, 1):
            tmp = L.Kitbag()
            tour(tmp, (0, 0, 0), 0.0200, 0.0, 0.040, 0.058, windows=0, sides=9)
            H.fusionne(b, tmp, (s * 0.130, 0.130, 0), np.array(((0, s, 0), (-s, 0, 0), (0, 0, 1.0))).T if False else L.turn(0, 0, -s * math.pi / 2))
        for y, h in ((0.330, 0.050), (0.440, 0.044), (0.540, 0.038)):   # meurtrières ardentes percées dans la lame
            for z in (-1, 1):
                fenetre(b, (0, y, z * 0.0125), (0, 0, z), 0.0130, h)

    def pommeau(b):
        tmp = L.Kitbag()
        R.tourne(tmp, 'metal_pierre', [(0.0, 0.052), (0.030, 0.052), (0.031, 0.036), (0.024, 0.022), (0.021, 0.004), (0.026, -0.002), (0.0, -0.002)], 10, (0, 0, 0), 1, 1, 0.0)
        for k in range(6):
            a = (k + 0.5) / 6 * math.tau
            w_ = np.array([math.sin(a), 0, -math.cos(a)])
            merlon(tmp, 'metal_pierre', w_ * 0.0265 + (0, 0.052, 0), w_, 0.0150, 0.0130, 0.0085)
            fenetre(tmp, w_ * 0.0222 + (0, 0.016, 0), w_, 0.0075, 0.0165)
        H.fusionne(b, tmp, (0, -0.306, 0), L.turn(math.pi, 0, 0))
        K.dome(b, 'metal_cuivre', (0, -0.362, 0), (0, -1, 0), 0.013, 0.9, 8, 2)
    w = grande_epee(garde, pommeau, fuller=0.42, marks=(0.285, 0.300, 0.345), edge=lambda y: float(np.interp(y, [0.16, 0.285, 0.300, 0.345, 1.55], [0.58, 0.58, 1.10, 0.98, 0.86])))
    w.paint(cuir_poignee=E.cuir((30, 14, 15), (82, 36, 34), seed=3), metal_lame=lambda t: E.fil(t, (18, 18, 21), (128, 126, 130), long=1.39, seed=5, rust=0.0, notch=0.35),
            metal_pierre=pierre, metal_ardoise=ardoise, metal_cuivre=copper, lueur_fenetre=fenetres)
    return w


# --- 13.2 : le roi au masque d'or -----------------------------------------------------------------------

CRIMSON = ((56, 10, 14), (122, 28, 30))
GOLD = ((58, 39, 20), (164, 118, 58))


def dore(t, seed=4, wear=0.25):
    """Dorure sur fer : reflets d'or, usée jusqu'au métal sur les arêtes."""
    c, h = E.laiton(t, *GOLD, seed=seed, verdigris=0.0, polish=0.9)
    n = L.pmap(lambda p: L.fbm(p, 26, 3, seed + 3), t.P)
    w = L.step(0.30, 0.52, n + 0.0012 * np.clip(t.C1, 0, 300)) * wear
    return L.mix(c, (92, 84, 80), w), h


def brocart(t, seed=3, hem=None, mud=None, size=0.105, radius=0.20):
    """Brocart cramoisi à fleurons d'or, galon au bas. radius : rayon du corps habillé (0,066 pour un bras)."""
    c, h = E.drap(t, *CRIMSON, seed=seed, dirt=0.20, worn=0.2, mud=mud)
    f, gold = E.damas(t, None, (160, 114, 54), seed, size, radius=radius)
    fade = L.step(-0.05, 0.35, L.pmap(lambda p: L.fbm(p, 12, 3, seed + 2), t.P) + 0.25)
    c = L.mix(c, gold, f * (0.55 + 0.35 * fade))
    if hem is not None:
        on, g = E.galon(t, t.P[:, 1] - hem, 0.034, (74, 48, 20), (176, 128, 62), along=np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.25)
        c = L.mix(c, g, on)
        h = h + 0.0008 * on
    return c, h + 0.0004 * f


def hermine(t, along, seed=2, spots=True):
    """Hermine : poil blanc cassé, serré, moucheté de bouts de queues noirs."""
    c, h = X.fourrure(t, (112, 104, 96), (172, 164, 152), (206, 200, 190), along=along, seed=seed)
    if spots:
        near, _, key = L.pmap(lambda p: L.cells(p, np.array([19, 13, 19], F), 8), t.P)
        c = L.mix(c, (22, 18, 18), L.step(0.24, 0.17, near + 0.05 * L.pmap(lambda p: L.fbm(p, 90, 2, 4), t.P)))
    return c, h


def lueur_or(t):
    """Lumière d'or en fusion, vue par les fentes."""
    n = L.pmap(lambda p: L.fbm(p, 70, 3, 5), t.P)
    return L.mix((186, 50, 8), (246, 134, 40), np.clip(0.55 + 0.8 * n, 0, 1)), np.zeros(len(t), F)


def cape_soleil(t):
    """Cape de velours cramoisi : grand soleil d'or brodé, bord d'hermine mouchetée."""
    c, h = E.drap(t, (44, 8, 12), (104, 24, 27), 11, dirt=0.25, worn=0.2, mud=(0.55, 0.30), dirt_color=(66, 50, 42))
    face = ((t.G > 0.9995) & (t.G < 1.9)).astype(F)
    x, s = t.V, t.S - 0.50
    r, a = np.hypot(x, s), np.arctan2(x, -s)
    satin = (0.84 + 0.22 * np.sin((t.S - t.V) * 1500) * t.fine(0.004))[:, None]
    k = a / math.tau * 16
    u = np.abs((k % 1) - 0.5) * 2
    even = (np.floor(k) % 2) < 0.5
    sway = np.where(even, 0.0, 0.22 * np.sin((r - 0.07) * 70))
    u = np.abs(((k + sway) % 1) - 0.5) * 2
    long = np.where(even, 0.200, 0.160)
    wide = np.clip((long - r) / (long - 0.070), 0, 1) * 0.80
    rays = L.step(0.04, -0.04, u - wide) * (r > 0.072) * (r < long)
    disc = L.step(0.0012, -0.0012, r - 0.060) - L.step(0.0012, -0.0012, np.abs(r - 0.048) - 0.0022)
    eyes = np.minimum(np.hypot((np.abs(x) - 0.019) / 1.6, s + 0.008), 9) - 0.0052
    mouth = np.maximum(np.abs(s - 0.024 + 0.004 * np.cos(x * 90)) - 0.0018, np.abs(x) - 0.018)
    nose = np.maximum(np.abs(x) - 0.0016 - 0.05 * np.clip(s + 0.012, 0, 0.022), np.abs(s - 0.0) - 0.013)
    m = np.clip(np.maximum(rays, disc - L.step(0.001, -0.001, np.minimum(np.minimum(eyes, mouth), nose))), 0, 1)
    c = L.mix(c, np.array([168, 120, 56], F) * satin, m * face * 0.95)
    d = t.G - 1
    trim = L.step(0.066, 0.058, d + 0.004 * L.pmap(lambda p: L.fbm(p, 60, 2, 3), t.P)) * face
    white, _ = hermine(t, (0, -1, 0))
    c = L.mix(c, white, trim)
    band = L.step(0.0055, 0.0045, np.abs(d - 0.072)) * face
    c = L.mix(c, np.array([168, 120, 56], F) * satin, band)
    line, _ = E.drap(t, (74, 54, 28), (142, 108, 58), 12, dirt=0.25, worn=0.2)
    return L.mix(c, line, L.step(1.9, 2.1, t.G)), h + 0.0006 * m * face + 0.0012 * trim


def deux():
    fresh()
    regime(0.70)
    p = Perso('corps')
    body = C.tronc(carrure=1.05, poitrine=1.05, taille=1.10, ventre=0.22)
    _, gown = H.couche(B.jupe(body.copy(), 0.95, 0.430, (0.200, 0.162), (0.292, 0.258), 11, 0.017, 6, slit=0.26), None, 0.011, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.004, 6, 3), mesh=False)
    B.haut_bas(p, gown, 'robe_c', 'brocart_corps', (700, 1700))
    # Cuirasse dorée : un soleil repoussé, son cœur de verre ardent
    cy = 1.168

    def rayons(q, n):
        x, y = q[:, 0], q[:, 1] - cy
        r, a = np.hypot(x, y), np.arctan2(x, y)
        k = a / math.tau * 16
        even = (np.floor(k) % 2) < 0.5
        u = np.abs((k % 1) - 0.5) * 2
        long = np.where(even, 0.158, 0.112)
        w = np.clip((long - r) / (long - 0.040), 0, 1) * 0.92
        ray = L.step(0.10, -0.10, u - w) * L.step(0.040, 0.046, r) * L.step(long, long - 0.004, r) * (1 - 0.45 * u)
        ring = np.exp(-(((r - 0.041) / 0.0055) ** 2))
        return (0.0068 * ray + 0.0070 * ring) * (q[:, 2] < -0.02)
    plate, gf, inside = R.plastron(gown, 0.0027, 0.004, 0.010, 0.985, 0.108, 0.112, 0.030, keel=0.0, rim=0.0, relief=rayons, name='cuirasse', mat='metal_or', tris=2900)
    p.put('torse', plate)
    bag = L.Kitbag()
    R.ourler(bag, 'metal_or', gf, inside, 0.990, neck=False, r=0.0054)
    c = gf.front(0.0, cy)
    K.dome(bag, 'lueur_or', c + (0, 0, 0.002), (0, 0, -1), 0.030, 0.52, 14, 3, 0.1, 1.05)
    # Cape de velours, mantelet d'hermine, collier de soleils
    H.cape(bag, 'velours_cape', 1.440, 0.280, 1.66, None, 0.262, 0.125, (0.168, 0.305), 12, 25, 8, 0.030, 0.008, 0.0, 6, (0.0, 0.030), 0.0, 0.0)

    def shoulders(q):   # ouvert devant sur le soleil
        r = np.sqrt((q[:, 0] / 0.276) ** 2 + ((q[:, 2] - 0.012) / 0.205) ** 2)
        open_ = np.where(q[:, 2] < 0, np.abs(q[:, 0]) - 0.052 - 0.42 * np.clip(1.430 - q[:, 1], 0, 1), 1.0)
        return (np.minimum((1 - r) * 0.12, open_) / 0.010).astype(F)
    fall = lambda q: np.stack([q[:, 0], (q[:, 1] - 1.60) * 0.9, q[:, 2] - 0.012], 1)
    base = H.union(gown, gf)
    _, ef = H.couche(base, shoulders, 0.020, 'x', 'x', 1, lo=(-0.33, 1.18, -0.30), hi=(0.33, 1.56, 0.32), mesh=False)
    hem = lambda a: 1.262 - 0.045 * math.cos(a) ** 2 * (1 if math.cos(a) < 0 else 1.6)
    G, N = H.mantelet(bag, 'fourrure_hermine', base, hem, 0.62, 0.40, lambda a: 1.492 + 0.022 * (1 - math.cos(a)) / 2, 8, 31, 0.015, 0.016, 0.0095, folds=9, fold=0.012, flare=0.006, seed=3)
    L.tube(bag, 'fourrure_hermine', K.smooth_line(G[1] + N[1] * 0.004 + (0, 0.004, 0), 1, False), np.interp(np.abs(np.linspace(-1, 1, G.shape[1])), [0, 0.8, 1], [0.027, 0.024, 0.015]), 7)   # col roulé
    top = H.union(base, ef)
    way = L.unit(np.stack([G[-1, :, 0], G[-1, :, 0] * 0 - 0.10, G[-1, :, 2] - 0.012], 1))
    for r, long, seed in ((0.0, 0.040, 2), (0.014, 0.036, 5)):
        X.frange(bag, 'fourrure_blanche', top, G[-1] + (0, r, 0) + N[-1] * 0.004, long, 0.0120, way + (0, -0.6, 0), lift=0.005, puff=0.010, jag=0.40, lead=0.55, gravity=0.55, sway=0.25, rows=2, seed=seed)
    P = []
    for a in np.linspace(-1.42, 1.42, 9):   # collier : neuf soleils et leurs chaînons
        x = 0.196 * math.sin(a) * 1.0
        y = 1.448 - 0.150 * math.cos(a / 1.42 * math.pi / 2) ** 1.4
        q = top.front(x, y)
        if q is not None:
            P.append(np.asarray(q, float) + (0, 0, -0.016))
    line = L.spline(P, 33)
    L.tube(bag, 'metal_or', line, 0.0068, 5, flat=0.45, up=[L.unit(q * (1, 0.2, 1) - (0, 0.2 * q[1], 0.012)) for q in line])
    for i, q in enumerate(P):
        m = L.unit(top.normal(np.array([q]), 0.05)[0].astype(float) * (1, 0.8, 1))
        big = 0.030 if i == len(P) // 2 else 0.0215
        t1 = L.unit(np.cross((0, 1.0, 0), m))
        t2 = np.cross(m, t1)
        X.medaille(bag, 'metal_grand_soleil' if big > 0.025 else 'metal_soleil', q + m * 0.004 + (t2 if t2[1] > 0 else -t2) * big * 1.14, m, big, sides=16 if big > 0.025 else 12)
        for k in range(8):   # rayons autour du médaillon
            a = (k + 0.5) / 8 * math.tau
            w = t1 * math.cos(a) + t2 * math.sin(a)
            K.spike(bag, 'metal_or', q + m * 0.005 + w * big * 0.90, w, big * 0.20, big * 0.50, 4, False)
    p.bag('torse', bag, 42)
    # Ceinture d'or, pan brodé, tassettes en rayons
    low = L.Kitbag()
    belt = B.ceinture(p, gown, 0.950, 0.054, boucle=None, bag=low, lift=0.005, thick=0.009, metal='metal_or')
    for at, n, t_, s_ in K.along(belt, 0.082):
        K.dome(low, 'metal_or', at, n, 0.0170, 0.35, 8, 2)
        K.dome(low, 'lueur_grenat', at + n * 0.0045, n, 0.0085, 0.7, 7, 1)
    c = gown.front(0.0, 0.950) + (0, 0, -0.016)
    X.medaille(low, 'metal_grand_soleil', c, (0, 0, -1), 0.036, sides=18)
    for s in (-1, 1):
        for a, long in ((0.55, 0.235), (0.98, 0.250), (1.42, 0.235)):
            g, n = H.pan(low, 'metal_or', gown, s * a, 0.915, 0.915 - long, 0.082, 0.012, 0.022, 6, 3, 0.005, 0.0, 1.05, 0.0, 2, point=0.055)
    H.pan(low, 'brocart_pan', gown, 0.0, 0.925, 0.470, 0.130, 0.016, 0.030, 9, 5, 0.006, 0.006, 1.12, 0.0, 4, point=0.040)
    p.bag('bassin', low, 42)
    # Bras : manches de brocart, épaulières à rayons, canons et gantelets dorés
    arm = B.manche(p, gros=1.04, ampleur=0.013, amp=0.007, mat='brocart_manche', room=0.05, tris=800)
    fore = B.avant_manche(p, gros=1.02, ampleur=0.004, amp=0.003, mat='brocart_manche', tris=500)
    b = L.Kitbag()
    cap, capn = R.spaliere(b, 'metal_or', arm, (0.126, 0.104, 0.124), (0.002, 0.0, 0), (0.86, 0.52, 0.0), 2, rim_mat='metal_or', rivet=None, high=0.050)
    n_ = L.unit(np.array([0.80, 0.60, 0.0]))
    u_, w_ = L.unit(np.cross(n_, (0, 0, 1.0))), np.array([0, 0, 1.0])
    heart, n_ = cap[3, 6] + capn[3, 6] * 0.006, L.unit(capn[3, 6])
    u_ = L.unit(np.cross(n_, w_))
    X.medaille(b, 'metal_grand_soleil', heart, n_, 0.036, u_, 16)
    for k in range(12):   # rayons dressés autour du soleil d'épaule
        a = (k + 0.5) / 12 * math.tau
        w = u_ * math.cos(a) + w_ * math.sin(a)
        long = 0.078 if k % 2 else 0.056
        q0 = heart + w * 0.030 + n_ * 0.002
        L.tube(b, 'metal_or', [q0, q0 + w * long * 0.5 + n_ * 0.002, q0 + w * long + n_ * 0.006], [0.0100, 0.0076, 0.0008], 4, flat=0.50, up=np.cross(w, n_))
    p.bag('bras_d', b, 42)
    b = L.Kitbag()
    R.coudiere(b, 'metal_or', 0.077, rim_mat='metal_or', stud='lueur_grenat')
    R.canon(b, 'metal_or', fore, (-0.050, -0.092, -0.150, -0.190), 0.006, 'metal_or', flare=0.012, bands=(-0.120,))
    p.bag('avant_bras_d', b, 42)
    fist, marks = B.main(p, gros=1.04, gant=True, tris=1200)
    R.gantelet(p, 'd', fist, marks, 'metal_or', 'metal_or', gros=1.03)
    thigh, boot, foot = B.jambes(p, 1.02, 'drap_chausses', haut=-0.045, revers=0.0, sangles=0, ampleur=0.006, amp=0.004)
    b = L.Kitbag()
    R.genouillere(b, 'metal_or', 0.090, rim_mat='metal_or', stud='lueur_grenat')
    R.greve(b, 'metal_or', boot, lift=0.005, rim_mat='metal_or', keel=0.010)
    p.bag('tibia_d', b, 42)
    b = L.Kitbag()
    R.soleret(b, 'metal_or', foot, 5)
    p.bag('pied_d', b, 42)
    # Tête : la moitié brûlée du visage dépasse d'un masque d'or fendu
    v = V.Visage(largeur=1.0, longueur=1.02, machoire=1.04, menton=1.04, pommettes=1.08, joues=-0.10, nez=1.02, nez_large=0.96, bosse=0.20, arcade=1.05, rides=0.45, froncement=0.35, ouvert=0.44, levres=0.95, sourire=-0.15, oreilles=0.9, poches=0.4)
    p.put('tete', v.skin(tris=4300))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    loc = Q.local(v)
    poly = np.array([(-0.080, 0.066), (0.080, 0.066), (0.086, -0.020), (0.066, -0.088), (0.034, -0.120), (0.004, -0.126), (0.013, -0.106), (-0.004, -0.092), (0.006, -0.070), (-0.013, -0.058), (-0.005, -0.040), (-0.020, -0.030), (-0.011, -0.014), (-0.015, 0.006), (-0.034, 0.018), (-0.044, 0.013), (-0.054, 0.027), (-0.080, 0.021)], F)

    def flat(x, y):   # distance signée au contour du masque (> 0 dedans)
        d = np.full(len(x), 9.0, F)
        ins = np.zeros(len(x), bool)
        q = np.stack([x, y], 1)
        for a, b_ in zip(poly, np.roll(poly, -1, 0)):
            e = b_ - a
            w = q - a
            k = np.clip((w @ e) / (e @ e), 0, 1)
            d = np.minimum(d, np.linalg.norm(w - k[:, None] * e, axis=1))
            cross = ((a[1] <= y) & (b_[1] > y)) | ((b_[1] <= y) & (a[1] > y))
            with np.errstate(divide='ignore', invalid='ignore'):
                xi = a[0] + (y - a[1]) / np.where(b_[1] == a[1], 1e-9, b_[1] - a[1]) * e[0]
            ins ^= cross & (x < xi)
        return np.where(ins, d, -d)

    def mask_on(q):
        x, y, f = loc(q)
        return (np.minimum(flat(x, y), (f - 0.004) * 0.6) / 0.0022).astype(F)

    def chase(q, n):   # ciselure : sourcils et larmes en rayons
        x, y, f = loc(q)
        r, a = np.hypot(x - 0.032, y - 0.001), np.arctan2(x - 0.032, y - 0.001)
        ray = np.exp(-((np.abs(((a / math.tau * 18) % 1) - 0.5) * r * 0.36 / 0.0011) ** 2)) * L.step(0.022, 0.025, r) * L.step(0.043, 0.037, r)
        lid = np.exp(-(((r - 0.0195) / 0.0022) ** 2))
        return -0.0009 * ray + 0.0012 * lid
    mask, mf = H.couche(v.f, mask_on, 0.0072, 'masque', 'metal_masque', 2600, chase, lo=np.minimum(v.at(-0.10, -0.14, 0.14), v.at(0.10, 0.08, -0.02)), hi=np.maximum(v.at(-0.10, -0.14, 0.14), v.at(0.10, 0.08, -0.02)), band=0.02)
    p.put('tete', mask)
    b = L.Kitbag()
    x0, ey, ez, er = v.eye
    on = lambda pts, out: np.asarray(mf.settle(np.array([v.at(x, y, 0.120 - 0.35 * abs(x)) for x, y in pts]), out), float)
    almond = [(x0 + 0.0165 * math.cos(a), ey - 0.0005 + 0.0062 * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.72) + 0.0015 * math.cos(a)) for a in np.arange(12) / 12 * math.tau]
    ring = on(almond, 0.0006)
    mid = ring.mean(0) + (0, 0, -0.0012)
    G = np.array([ring, ring * 0.55 + mid * 0.45, ring * 0.02 + mid * 0.98])
    b.grid('lueur_or', np.concatenate([G, G[:, :0]], 1), np.array([0, 0.006, 0.012]), np.linspace(0, 0.05, 13), closed=True)
    K.closed_tube(b, 'metal_or', ring, 0.0016, 4, (0, 0, -1))
    cracks = [[(-0.012, -0.002), (0.004, 0.012), (0.000, 0.026), (0.012, 0.044), (0.008, 0.060)], [(0.000, 0.026), (-0.016, 0.036), (-0.022, 0.052)], [(-0.004, -0.040), (0.016, -0.034), (0.028, -0.044), (0.048, -0.038), (0.066, -0.050)],
              [(0.028, -0.044), (0.034, -0.062), (0.048, -0.076)], [(0.004, -0.070), (0.020, -0.078), (0.026, -0.094)], [(0.049, -0.004), (0.062, 0.006), (0.070, 0.024)], [(-0.034, 0.018), (-0.038, 0.032), (-0.052, 0.044)]]
    for line in cracks:
        P = on(L.spline([(x, y, 0) for x, y in line], len(line) * 2)[:, :2] if False else line, 0.0004)
        L.tube(b, 'lueur_or', P, np.linspace(0.0021, 0.0006, len(P)), 4, n=len(P) * 2, flat=0.45)
    couronne_soleil(b)
    p.bag('tete', b, 42)
    p.put('tete', Q.cheveux(v, 'chevelure', 'poil_tete', 0.015, 1500, 3, way=lambda x, y, f: (x * 3.0, -0.2 - 0.9 * L.step(0.045, -0.02, y), x * 0 - 0.9), high=0.01, swell=lambda x, y, f: 0.010 * L.step(0.02, -0.06, y) * L.step(0.02, -0.03, f))[0])
    hair = L.Kitbag()
    rnd = random.Random(3)
    for s in (-1, 1):   # longues mèches grises sur l'hermine
        for k in range(5):
            f0 = 0.012 - 0.022 * k
            line = [v.at(s * (0.074 - 0.004 * k), 0.034, f0 - 0.006), v.at(s * (0.086 - 0.002 * k), -0.022, f0 - 0.004), v.at(s * (0.088 + 0.002 * k), -0.080, f0 - 0.004), v.at(s * (0.096 + 0.006 * k), -0.130, f0 - 0.002 + 0.006 * (k < 2))]
            line.append(np.asarray(top.settle([line[-1] + (s * 0.016, -0.070, -0.010 * (k < 2))], 0.026)[0], float))
            line.append(np.asarray(top.settle([line[-1] + (s * 0.012, -0.050 - 0.010 * rnd.random(), -0.016 * (k < 2))], 0.022)[0], float))
            W.locks(hair, 'poil_meche', [line], 0.030 - 0.002 * k, (s, 0, -0.3), n=11)
    p.bag('tete', hair, 70, False)
    p.cache('peau_tete', lambda q: (q[:, 1] > 1.712) & (np.hypot(q[:, 0] / 0.104, (q[:, 2] - 0.014) / 0.126) < 1.0))
    p.cache('peau_tete', lambda q: (mf.value(q) < -0.0034) & (flat(*loc(q)[:2]) > 0.006) & (loc(q)[2] > 0.02))
    p.cache('robe_c_haut', lambda q: inside(q) > 0.018)
    p.cache('avant_d', lambda q: (q[:, 1] < -0.070) & (q[:, 1] > -0.176)).cache('botte_d', lambda q: (q[:, 1] < -0.075) & (q[:, 1] > -0.275))
    # --- Peinture
    gold = lambda t: dore(t)

    def soleil(v_, s_):
        s_ = s_ - 0.210
        r, a = np.hypot(v_, s_), np.arctan2(v_, -s_)
        k = a / math.tau * 12
        u = np.abs((k % 1) - 0.5) * 2
        long = np.where((np.floor(k) % 2) < 0.5, 0.050, 0.038)
        rays = L.step(0.06, -0.06, u - np.clip((long - r) / (long - 0.018), 0, 1) * 0.8) * (r > 0.019) * (r < long)
        return np.maximum(rays, L.step(0.001, -0.001, r - 0.0155))

    def burnt(t, q, c, h):
        """Chair brûlée du côté découvert : plaques sombres, cicatrices lisses, braises au bord."""
        x, y = q[:, 0], q[:, 1]
        d = -flat(x.astype(F), y.astype(F))
        front = L.step(-0.01, 0.03, q[:, 2])
        n = L.pmap(lambda p_: L.fbm(p_, 40, 4, 3), t.P)
        m = L.pmap(lambda p_: L.fbm(p_, 110, 3, 6), t.P)
        zone = L.step(0.050, 0.006, d + 0.022 * n) * (d > -0.02) * front
        web = np.exp(-((n / 0.085) ** 2)) * zone
        c = L.mix(c, L.mix((74, 26, 22), (150, 74, 58), np.clip(0.5 + 0.8 * m, 0, 1)), zone * 0.80)
        c = L.mix(c, (196, 128, 104), web * 0.45)
        char = L.step(0.014, 0.003, d + 0.008 * n) * front * (d > -0.02)
        c = L.mix(c, (24, 14, 13), char * 0.85)
        ember = np.exp(-((m / 0.06) ** 2)) * char
        return L.mix(c, (232, 104, 30), ember * 0.85), h + 0.0006 * n * zone
    p.paint(brocart_corps=lambda t: brocart(t, 3, 0.462, mud=(0.52, 0.42)), brocart_manche=lambda t: brocart(t, 5, size=0.080, radius=0.066), brocart_pan=E.pan_brode((66, 44, 16), (150, 108, 48), (232, 184, 96), soleil, seed=5, wide=0.012, lining=(60, 14, 16), dirt=0.2),
            velours_cape=cape_soleil, fourrure_hermine=lambda t: hermine(t, fall), metal_or=gold, metal_masque=lambda t: dore(t, 9, 0.12), metal_soleil=X.harnais('soleil', (88, 60, 28), (178, 130, 66), r=0.0215), metal_grand_soleil=X.harnais('soleil', (88, 60, 28), (178, 130, 66), r=0.033, seed=2),
            lueur_or=lueur_or, lueur_grenat=grenat, cuir_ceinture=E.cuir((56, 14, 16), (118, 38, 34), width=0.054), cuir_gant=E.cuir((60, 16, 16), (122, 42, 36), seed=6), cuir_botte=B.cuir_botte((52, 14, 15), (112, 38, 32), amount=0.3), drap_chausses=lambda t: E.drap(t, *CRIMSON, seed=7, dirt=0.3),
            poil_tete=E.poil((66, 62, 58), (126, 120, 112), (192, 186, 176), (0, -0.8, 0.6), seed=3))
    p.tile(fourrure_blanche=T.Swatch(E.fourrure_tile((112, 104, 96), (174, 166, 154), (210, 204, 194), 5, 24), 0.055, 0.12, 1.4, unit=True), poil_meche=W.strands((64, 60, 56), (128, 122, 114), (196, 190, 180), 4, 16, wide=0.05, long=0.24))
    p.finesse('masque', 2.0)
    B.peindre_tete(p, v, 'claire', (150, 112, 52), 0.6, seed=9, stubble=0.35, stubble_color=(120, 112, 104), brow=(96, 84, 74), brow_thick=1.1, dirt=0.05, ruddy=1.0, extra=burnt)
    return p, armes_soleil(gold)


def couronne_soleil(b, y0=1.700):
    """Diadème à rayons : quinze lames d'or qui s'ouvrent autour du front, grenats au bandeau."""
    cz, rx, rz = 0.012, 0.1075, 0.1280
    ring = lambda a, k=1.0, y=0.0: np.array([rx * k * math.sin(a), y0 + y, cz - rz * k * math.cos(a)])
    n = 30
    A_ = np.arange(n) / n * math.tau
    point = lambda a: 0.012 * max(0.0, math.cos(a)) ** 6
    rows = np.array([[ring(a, k, y + (point(a) if y > 0 else -0.4 * point(a))) for a in A_] for k, y in ((0.960, 0.017), (1.030, 0.017), (1.045, 0.012), (1.015, 0.0), (1.045, -0.012), (1.030, -0.017), (0.960, -0.017))])
    b.grid('metal_or', rows, np.array([0, 0.008, 0.014, 0.027, 0.040, 0.046, 0.054]), np.linspace(0, 0.75, n + 1), closed=True, grads=np.repeat(1 + np.array([0.02, 0.0, 0.004, 0.02, 0.004, 0.0, 0.02]), n))
    for k in range(17):
        a = (k - 8) * 0.262
        w = L.unit(np.array([math.sin(a) / rx, 0, -math.cos(a) / rz]))
        long = (0.150 if k % 2 == 0 else 0.100) * (1 - 0.22 * (abs(k - 8) / 8) ** 2) + (0.028 if k == 8 else 0)
        way = L.unit(w * 0.42 + np.array([0, 1.0, 0]))
        q0 = ring(a, 1.005, 0.012 + point(a))
        side = np.cross(way, w)
        if k % 2 == 0:
            line = [q0, q0 + way * long * 0.45, q0 + way * long]
            L.tube(b, 'metal_or', line, [0.0115, 0.0086, 0.0008], 6, n=5, flat=0.34, up=side)
        else:           # rayon en flamme
            line = [q0 + way * long * t_ + side * 0.0060 * math.sin(t_ * 8.5) for t_ in np.linspace(0, 1, 8)]
            L.tube(b, 'metal_or', line, np.interp(np.linspace(0, 1, 8), [0, 0.6, 1], [0.0092, 0.0066, 0.0007]), 5, flat=0.36, up=side)
        if k % 2 == 0:
            K.dome(b, 'lueur_grenat', ring(a, 1.020, 0.0), w, 0.0088 if k != 8 else 0.0125, 0.75, 8, 1)


def armes_soleil(gold):
    def garde(b):
        for z in (-1, 1):
            X.medaille(b, 'metal_grand_soleil', (0, 0.128, z * 0.018), (0, 0, z), 0.034, sides=18)
        K.dome(b, 'metal_or', (0, 0.128, 0), (0, 0, 1), 0.030, 0.55, 14, 2, 0.0, 1.0)
        K.dome(b, 'metal_or', (0, 0.128, 0), (0, 0, -1), 0.030, 0.55, 14, 2, 0.0, 1.0)
        for k in range(14):
            a = (k + 0.5) / 14 * math.tau
            d = np.array([math.sin(a), math.cos(a), 0])
            if d[1] < -0.86:
                continue
            flat_ = abs(d[0])
            long = 0.070 + 0.110 * flat_ ** 6 if k % 2 else 0.048 + 0.080 * flat_ ** 6
            side = np.array([d[1], -d[0], 0])
            line = [np.array([0, 0.128, 0]) + d * (0.026 + long * t_) + side * 0.0085 * math.sin(t_ * 7.5) * flat_ for t_ in np.linspace(0, 1, 7)]
            L.tube(b, 'metal_or', line, np.interp(np.linspace(0, 1, 7), [0, 0.6, 1], [0.0120, 0.0084, 0.0010]), 6, flat=0.60, up=side)
        for z in (-1, 1):   # filet d'or ardent au cœur de la lame
            P = np.array([[(-0.0075 * w_, y, z * h_), (0.0075 * w_, y, z * h_)] for y, h_, w_ in ((0.960, 0.0080, 0.10), (0.800, 0.0086, 0.7), (0.500, 0.0100, 1.0), (0.190, 0.0112, 1.0))])
            H.coque(b, 'lueur_or', P, 0.0012, (0, 0, z))

    def pommeau(b):
        K.ball(b, 'lueur_or', (0, -0.340, 0), 0.0240, rows=6, sides=10)
        for k in range(6):
            a = k / 6 * math.tau
            w_ = np.array([math.sin(a), 0, math.cos(a)])
            L.tube(b, 'metal_or', [np.array([0, y, 0]) + w_ * r for y, r in ((-0.306, 0.012), (-0.324, 0.027), (-0.350, 0.028), (-0.374, 0.012))], 0.0044, 5, n=7)
        K.dome(b, 'metal_or', (0, -0.372, 0), (0, -1, 0), 0.014, 0.9, 8, 2)
    ys = np.linspace(0.20, 1.52, 44)
    w = grande_epee(garde, pommeau, fuller=0.40, marks=ys, rows_=4, edge=lambda y: float(np.interp(y, [0.16, 0.24, 0.32, 1.55], [0.62, 0.70, 0.92, 0.74]) + 0.105 * math.sin((y - 0.24) / 0.165 * math.tau) * np.interp(y, [0.24, 0.34, 1.40], [0, 1, 0.7])))
    w.paint(cuir_poignee=E.cuir((52, 12, 14), (116, 34, 32), seed=3), metal_lame=lambda t: E.fil(t, (40, 34, 28), (178, 164, 140), long=1.39, seed=5, rust=0.0, notch=0.15), metal_or=gold, metal_grand_soleil=X.harnais('soleil', (88, 60, 28), (178, 130, 66), r=0.033, seed=2), lueur_or=lueur_or)
    return w


# --- 13.3 : le seigneur aux freux ----------------------------------------------------------------------

NIGHT = ((15, 15, 20), (44, 43, 54))


def damas_noir(t, seed=3, hem=None, size=0.115, radius=0.19):
    """Damas noir sur noir : fleurons satinés, bord d'argent terni."""
    c, h = E.drap(t, *NIGHT, seed=seed, dirt=0.22, worn=0.25, dirt_color=(60, 54, 50), mud=(0.50, 0.38) if hem else None)
    f, satin = E.damas(t, None, (74, 72, 92), seed, size, radius=radius)
    c = L.mix(c, satin, f * 0.46)
    if hem is not None:
        on, g = E.galon(t, t.P[:, 1] - hem, 0.026, (30, 28, 36), (136, 136, 148), along=np.arctan2(t.P[:, 0], -t.P[:, 2]) * 0.25)
        c = L.mix(c, g, on)
        h = h + 0.0008 * on
    return c, h + 0.0004 * f


def freux(bag, at, turned, scale=1.0, regard=0.5):
    """Freux posé, tourné vers -z : corps sculpté, ailes et queue en vraies plumes, œil grenat.
    Rend l'objet du corps ; bag reçoit plumes, bec, pattes."""
    f = L.Field(L.ticks(-0.075, 0.075, 0.0028 * STEP), L.ticks(-0.02, 0.27, 0.0028 * STEP), L.ticks(-0.150, 0.150, 0.0028 * STEP))
    f.path([(0, 0.205, -0.052), (0, 0.170, -0.040), (0, 0.120, -0.012), (0, 0.082, 0.030), (0, 0.062, 0.075)], [0.026, 0.034, 0.047, 0.043, 0.022], 0.014, 26)
    head = np.array([0.010 * regard, 0.218, -0.064])
    look = L.unit(np.array([0.62 * regard, -0.06, -1.0]))
    f.ell(head, (0.0265, 0.0255, 0.031), 0.012)
    f.path([head + look * 0.018, head + look * 0.036], [0.0150, 0.0105], 0.006, 8)
    f.push(lambda p, n: 0.0030 * L.gnoise(W.combed(p.astype(F), W.lay((0, -1.0, 0.75))(p, n), 90, 0.25, 4), 4) * (p[:, 1] < 0.20), None, None, 0.02)
    ob = f.object('freux', 'plumage', 760)
    tmp = L.Kitbag()
    beak = head + look * 0.026
    L.tube(tmp, 'metal_bec_freux', [beak + (0, 0.004, 0), beak + look * 0.026 + (0, 0.004, 0), beak + look * 0.050 + (0, -0.006, 0)], [0.0098, 0.0072, 0.0008], 7, n=6, flat=0.80)
    L.tube(tmp, 'metal_bec_freux', [beak - (0, 0.006, 0), beak + look * 0.024 - (0, 0.007, 0), beak + look * 0.040 - (0, 0.009, 0)], [0.0070, 0.0046, 0.0007], 6, n=5, flat=0.8)
    side = L.unit(np.cross((0, 1.0, 0), look))
    for s in (-1, 1):
        K.dome(tmp, 'lueur_grenat', head + look * 0.010 + side * s * 0.0245 + (0, 0.005, 0), side * s + look * 0.3, 0.0056, 0.8, 7, 1)
    feathers = L.Kitbag()
    rnd = random.Random(7)
    for s in (-1, 1):   # l'aile pliée : couvertures, puis longues rémiges
        for k in range(6):
            root = np.array([s * (0.041 - 0.002 * k), 0.150 - 0.014 * k, -0.020 + 0.016 * k])
            W.feather(feathers, 'plume_freux', root, (-s * 0.05, -0.62, 1.0), (s, 0.25, 0.05), 0.120 - 0.006 * k, 0.034, 0.02, 4, rnd, both=False)
        for k in range(4):
            W.feather(feathers, 'plume_freux', (s * 0.043, 0.166 - 0.012 * k, -0.030 + 0.012 * k), (0, -0.9, 0.7), (s, 0.35, -0.1), 0.066, 0.036, 0.05, 4, rnd, both=False)
    for k in range(5):
        W.feather(feathers, 'plume_freux', ((k - 2) * 0.006, 0.072, 0.066), ((k - 2) * 0.10, -0.55, 1.0), (0, 1, 0.4), 0.115 - 0.006 * abs(k - 2), 0.028, 0.02, 4, rnd, both=True)
    for k in range(9):   # barbe hérissée
        a = (k - 4) * 0.34
        W.feather(feathers, 'plume_freux', (0.026 * math.sin(a), 0.186 - 0.006 * (k % 2), -0.052 - 0.030 * math.cos(a)), (0.3 * math.sin(a), -1.0, -0.25), (math.sin(a), 0.2, -math.cos(a)), 0.040, 0.016, 0.0, 4, rnd, both=False)
    for s in (-1, 1):
        foot = np.array([s * 0.020, 0.0, -0.006])
        L.tube(tmp, 'metal_bec_freux', [foot + (0, 0.062, 0.010), foot + (0, 0.030, 0.004), foot + (0, 0.004, 0)], [0.0085, 0.0040, 0.0038], 5, n=5)
        for d in ((0, 0, -1), (0.55, 0, -0.85), (-0.55, 0, -0.85), (0, 0, 1)):
            d = np.array(d, float)
            L.tube(tmp, 'metal_bec_freux', [foot + (0, 0.004, 0), foot + d * 0.018 + (0, 0.005, 0), foot + d * 0.032 + (0, -0.006, 0)], [0.0036, 0.0030, 0.0006], 4, n=5)
    H.fusionne(bag, tmp, at, turned, scale)
    L.place(ob, at, matrix=np.asarray(turned, float), scale=scale)
    return ob, feathers, np.asarray(at, float), np.asarray(turned, float), scale


def trois():
    fresh()
    regime(0.78)
    p = Perso('corps')
    body = C.tronc(carrure=0.98, poitrine=0.95, taille=0.90, hanches=0.96, voute=0.30)
    _, gown = H.couche(B.jupe(body.copy(), 0.95, 0.400, (0.180, 0.146), (0.272, 0.244), 11, 0.017, 8, slit=0.28), None, 0.010, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.004, 6, 3), mesh=False)
    B.haut_bas(p, gown, 'robe_n', 'damas_corps', (1200, 2300))
    bag, plum = L.Kitbag(), L.Kitbag()
    rnd = random.Random(11)
    # Grande cape de plumes : une nappe de drap, sept rangs de rémiges
    G, N = H.cape(bag, 'drap_nuit', 1.440, 0.330, 1.86, None, 0.250, 0.115, (0.160, 0.300), 12, 23, 7, 0.024, 0.008, 0.030, 5, (0.0, 0.030), 0.0, 0.0)
    for k, i in enumerate((9, 8, 6, 5, 3, 2)):
        for j in range(k % 2, G.shape[1], 2):
            q, m = G[i, j], N[i, j]
            low = G[min(i + 2, G.shape[0] - 1), j] - q
            way = L.unit(L.unit(low) + m * 0.10 + np.cross(m, L.unit(low)) * rnd.uniform(-0.10, 0.10))
            W.feather(plum, 'plume_longue', q + m * 0.004, way, m, (0.270 if k < 2 else 0.235) * rnd.uniform(0.9, 1.08), 0.074, 0.05, 5, rnd, both=k == 0)
    # Épaules : mantelet et haute collerette de plumes dressées
    def shoulders(q):
        r = np.sqrt((q[:, 0] / 0.262) ** 2 + ((q[:, 2] - 0.014) / 0.198) ** 2)
        open_ = np.where(q[:, 2] < 0, np.abs(q[:, 0]) - 0.040 - 0.30 * np.clip(1.430 - q[:, 1], 0, 1), 1.0)
        return (np.minimum((1 - r) * 0.10, open_) / 0.012).astype(F)
    cloak, mf = H.couche(gown, shoulders, 0.012, 'mantelet', 'drap_nuit', 800, lo=(-0.32, 1.22, -0.30), hi=(0.32, 1.56, 0.32))
    p.put('torse', cloak)
    top = H.union(gown, mf)
    for r, count, long, wide in ((0.245, 30, 0.130, 0.050), (0.200, 26, 0.125, 0.048), (0.158, 22, 0.110, 0.044)):
        for j in range(count):
            a = (j + 0.5 * (int(r * 1000) % 2) + rnd.uniform(-0.12, 0.12)) / count * math.tau
            q = mf.top(r * math.sin(a) * 1.02, 0.014 - r * math.cos(a) * 0.76)
            if q is None or q[1] < 1.18 or (q[2] < 0 and abs(q[0]) < 0.060 + 0.30 * max(0, 1.43 - q[1])):
                continue
            m = L.unit(mf.normal(np.array([q]), 0.03)[0].astype(float))
            out = np.array([math.sin(a) * 1.1, -0.45, -math.cos(a) * 0.9])
            way = L.unit(L.unit(out - m * (out @ m)) + m * 0.14 + np.array([rnd.uniform(-0.12, 0.12), 0, rnd.uniform(-0.12, 0.12)]))
            W.feather(plum, 'plume_courte', q + m * 0.004, way, m, long * rnd.uniform(0.9, 1.1), wide, 0.30, 5, rnd)
    for row, (count, long, lean, dy) in enumerate(((19, 0.205, 0.52, 0.000), (18, 0.155, 0.90, -0.006))):   # la collerette dressée derrière la tête
        for j in range(count):
            u = (j + 0.5) / count * 2 - 1
            a = math.pi + u * 2.15
            back = math.cos(u * 1.25)
            w = np.array([math.sin(a), 0, -math.cos(a)])
            base_ = np.array([0, 1.452 + dy - 0.055 * (1 - back) ** 1.3, 0.012]) + w * np.array([0.098 + 0.024 * (1 - back), 0, 0.094])
            way = L.unit(np.array([0, 1.0, 0]) + w * (lean + 0.25 * (1 - back)) + np.array([0, 0, -0.10]))
            W.feather(plum, 'plume_longue', base_, way, L.unit(np.cross(np.cross(way, w), way) * -1.0) if False else -w + np.array([0, lean, 0]), long * (0.70 + 0.42 * back) * rnd.uniform(0.94, 1.06), 0.056, -0.12, 6, rnd, both=True)
    # Griffes d'argent au devant, chaîne, grand grenat
    for k, y in enumerate((1.330, 1.235, 1.140, 1.050)):
        c = gown.front(0.0, y)
        n = L.unit(np.array([0, 0.05, -1.0]))
        r = 0.0130 if k else 0.0215
        K.dome(bag, 'metal_argent', c + n * 0.001, n, r * 1.62, 0.26, 12, 2)
        K.dome(bag, 'lueur_grenat', c + n * 0.006, n, r * 0.90, 0.75, 9, 2)
        for a in (0.9, -0.9, math.pi - 0.9, math.pi + 0.9) if k else np.arange(6) / 6 * math.tau + 0.52:   # griffes serrées sur la pierre
            d = np.array([math.sin(a), math.cos(a), 0])
            L.tube(bag, 'metal_argent', [c + d * r * 1.66 + n * 0.002, c + d * r * 1.24 + n * r * 0.92, c + d * r * 0.52 + n * r * 1.06], [r * 0.34, r * 0.29, r * 0.05], 5, n=6)
    # Le freux sur l'épaule gauche
    perch = top.top(-0.176, 0.012)
    body_, wing, at, turned, k_ = freux(bag, perch + (0, 0.004, 0), L.turn(0.0, -0.42, 0.0), 1.12, -0.7)
    H.fusionne(plum, wing, at, turned, k_)
    p.put('torse', body_)
    p.bag('torse', bag, 48)
    p.bag('torse', plum, 80, False)
    # Ceinture basse, trousseau de clés, pan de damas
    low = L.Kitbag()
    belt = B.ceinture(p, gown, 0.945, 0.036, boucle=None, bag=low, lift=0.004, thick=0.007, metal='metal_argent', clous=0.070)
    c = gown.front(0.0, 0.945) + (0, 0, -0.012)
    tete_corbeau(low, c, 0.034)
    for x, long in ((-0.022, 0.330), (0.022, 0.285)):
        H.pan(low, 'cuir_ceinture', gown, x * 5, 0.925, 0.925 - long, 0.030, 0.018, 0.026, 7, 3, 0.005, 0.004, 1.0, 0.0, 3, point=0.018)
    p.bag('bassin', low, 48)
    # Bras : manches étroites, larges manches pendantes, gants à griffes
    arm = B.manche(p, gros=0.96, ampleur=0.010, amp=0.006, mat='damas_manche', room=0.05, tris=700)
    fore = B.avant_manche(p, gros=0.96, ampleur=0.005, amp=0.005, mat='cuir_manche', tris=600)
    wings = L.Kitbag()
    for y, r, count, long, wide, up in ((-0.040, 0.088, 6, 0.130, 0.054, 0.0), (0.000, 0.092, 6, 0.125, 0.054, 0.30), (0.040, 0.076, 5, 0.105, 0.050, 0.70)):
        for j in range(count):
            a = math.pi / 2 + (j - (count - 1) / 2) / count * 3.05
            w = np.array([math.sin(a), 0, -math.cos(a)])
            n = L.unit(w + np.array([0, up, 0]))
            W.feather(wings, 'plume_courte', np.array([0, y, 0]) + w * r, np.array([0, -1.0, 0]) + w * (0.14 + up * 0.75), n, long, wide, 0.16, 5, rnd, both=True)
    p.bag('bras_d', wings, 80, False)
    b = L.Kitbag()
    rows = []
    a_ = np.arange(18) / 18 * math.tau
    for y, r, drop in ((-0.030, 0.056, 0.0), (-0.085, 0.064, 0.0), (-0.140, 0.076, 0.012), (-0.176, 0.088, 0.034)):   # manche évasée, plus longue dessous
        rows.append([(r * math.sin(q), y - drop * max(0, -math.cos(q)) * 2.2 + 0.004 * math.sin(3 * q), -0.012 - r * 0.92 * math.cos(q)) for q in a_])
    rows = np.array(rows)
    b.grid('damas_manche', np.concatenate([rows, (rows[::-1] - np.array([0, 0, -0.012])) * (0.95, 1, 0.95) + np.array([0, 0, -0.012])]), np.array([0, 0.055, 0.112, 0.150, 0.154, 0.192, 0.249, 0.304]), np.linspace(0, 0.44, 19), closed=True, grads=np.repeat(np.array([1.0, 1.05, 1.05, 1.0, 3, 3, 3, 3.0]), 18))
    K.closed_tube(b, 'metal_argent', rows[-1], 0.0040, 5, None)
    p.bag('avant_bras_d', b, 60, True)
    fist, marks = B.main(p, gros=0.98, gant=True)
    thigh, boot, foot = B.jambes(p, 0.94, 'drap_braies', haut=0.010, revers=0.0, sangles=0, ampleur=0.007, amp=0.005)
    b = L.Kitbag()
    for k in range(3):   # plumes d'argent couchées sur la botte
        a = (k - 1) * 0.42
        q = H._around(boot, -0.290, a, (0, 0.010), 0.008)
        w = np.array([math.sin(a), 0, -math.cos(a)])
        W.feather(b, 'metal_plume', q, np.array([0, 1.0, 0]), w, 0.220 - 0.05 * abs(k - 1), 0.046, -0.01, 5, rnd, both=True)
    for y in (-0.130, -0.225):
        K.strap(b, 'cuir_ceinture', boot, K.ring(boot, y, 22, (0, 0.01)), 0.016, 0.0050, lift=0.001, n=20, closed=True, smooth=2)
        K.buckle(b, 'metal_argent', H._around(boot, y, 1.2, (0, 0.010), 0.008), (math.sin(1.2), 0, -math.cos(1.2)), (math.cos(1.2), 0, math.sin(1.2)), 0.024, 0.024, 0.0028)
    p.bag('tibia_d', b, 48)
    # Tête : visage émacié, nez en bec, longs cheveux gris, couronne de serres
    v = V.Visage(largeur=0.93, longueur=1.07, machoire=0.92, menton=1.04, galoche=0.25, pommettes=1.24, joues=-0.65, nez=1.30, nez_large=0.86, crochu=0.95, bosse=0.85, arcade=1.15, front=0.10, rides=0.62, froncement=0.45, poches=0.85, ouvert=0.35, levres=0.62, bouche=1.02, sourire=0.12, oreilles=0.95, tombe=0.22, regard=(0.12, -0.02))
    p.put('tete', v.skin(tris=4700))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    line = ([-0.110, -0.060, -0.040, -0.026, -0.010, 0.012, 0.030, 0.045, 0.062, 0.085, 0.110], [-0.092, -0.090, -0.085, -0.075, -0.050, -0.010, 0.020, 0.040, 0.056, 0.060, 0.060])
    p.put('tete', Q.cheveux(v, 'chevelure', 'poil_tete', 0.012, 1700, 4, line=line, way=lambda x, y, f: (x * 3.0, -0.6 - 0.8 * L.step(0.045, -0.02, y), x * 0 - 0.6), high=0.004, swell=lambda x, y, f: 0.010 * L.step(0.02, -0.06, y) * L.step(0.03, -0.03, f))[0])
    hair = L.Kitbag()
    for s in (-1, 1):
        for k in range(8):
            f0 = 0.036 - 0.017 * k
            line = [v.at(s * (0.060 - 0.002 * k), 0.066, f0 - 0.004), v.at(s * (0.080 - 0.001 * k), 0.022, f0 - 0.002), v.at(s * (0.085 + 0.001 * k), -0.034, f0 - 0.004 + 0.004 * (k % 2)), v.at(s * (0.084 + 0.004 * k), -0.100, f0 + 0.010 * (k < 4))]
            line.append(np.asarray(top.settle([line[-1] + (s * (0.004 + 0.006 * (k % 2)), -0.075, -0.030 * (k < 4))], 0.014)[0], float))
            line.append(np.asarray(top.settle([line[-1] + (-s * 0.008 * (k % 3 - 1), -0.070 - 0.050 * rnd.random(), -0.016 * (k < 4))], 0.012)[0], float))
            W.locks(hair, 'poil_meche', [line], 0.024 if k % 2 else 0.019, (s, 0, -0.4), sides=5, n=12)
    p.bag('tete', hair, 70, False)
    b = L.Kitbag()
    couronne_serres(b)
    p.bag('tete', b, 48)
    p.cache('peau_tete', lambda q: (q[:, 1] > 1.735) & (np.hypot(q[:, 0] / 0.100, (q[:, 2] - 0.014) / 0.122) < 1.0))
    p.cache('robe_n_haut', lambda q: mf.value(q) < -0.011)
    # --- Peinture
    silver = lambda t: E.acier(t, (34, 34, 40), (140, 140, 150), rust=0.0, seed=4, polish=1.0)
    p.paint(damas_corps=lambda t: damas_noir(t, 3, 0.432), damas_manche=lambda t: damas_noir(t, 5, size=0.085, radius=0.066), drap_nuit=lambda t: E.drap(t, (13, 13, 17), (38, 36, 44), 6, dirt=0.2), drap_braies=lambda t: E.drap(t, (18, 17, 21), (48, 45, 52), 7, dirt=0.3),
            cuir_manche=E.cuir((22, 20, 23), (62, 54, 58), seed=3), cuir_gant=E.cuir((22, 19, 21), (64, 54, 54), seed=6), cuir_ceinture=E.cuir((26, 21, 22), (74, 58, 52), width=0.036), cuir_botte=B.cuir_botte((22, 19, 21), (62, 54, 54), amount=0.35),
            metal_argent=silver, metal_bec_freux=lambda t: E.acier(t, (16, 16, 20), (88, 88, 98), rust=0.0, seed=7, polish=1.0, rim=False), lueur_grenat=grenat, plumage=lambda t: X.fourrure(t, (8, 8, 12), (26, 27, 36), (70, 72, 94), along=(0, -1.0, 0.75), seed=3, freq=180.0),
            poil_tete=E.poil((52, 52, 56), (108, 108, 112), (178, 178, 182), (0, -1, 0.2), seed=3))
    tile = lambda seed, sheen: W.feather_tile((8, 8, 11), (27, 27, 35), (12, 12, 16), (76, 74, 80), seed, sheen)
    p.tile(plume_longue=T.Swatch(tile(3, (58, 64, 104)), 0.26, 0.075, 1.3, unit=True), plume_courte=T.Swatch(tile(7, (68, 58, 98)), 0.12, 0.052, 1.8, unit=True), plume_freux=T.Swatch(tile(9, (54, 66, 108)), 0.11, 0.034, 2.0, unit=True),
           metal_plume=T.Swatch(W.feather_tile((22, 22, 27), (74, 76, 86), (150, 152, 162), (176, 176, 184), 5), 0.12, 0.050, 2.0, unit=True),
           poil_meche=W.strands((52, 52, 56), (112, 112, 116), (184, 184, 188), 4, 16, wide=0.04, long=0.30))
    B.peindre_tete(p, v, 'pale', (140, 104, 60), 0.8, seed=6, stubble=0.45, stubble_color=(104, 102, 106), brow=(84, 82, 84), brow_thick=1.35, dirt=0.05, ruddy=0.55, eye_shadow=0.40, lips=0.6)
    return p, armes_freux(silver)


def tete_corbeau(bag, c, r, mat='metal_argent'):
    """Tête de corbeau en argent, bec vers le bas, yeux de grenat."""
    f = np.array([0, 0, -1.0])
    c = np.asarray(c, float)
    K.ball(bag, mat, c + f * r * 0.40 + (0, r * 0.25, 0), r, rows=6, sides=10, squash=0.92)
    L.tube(bag, mat, [c + f * r * 0.95 + (0, r * 0.12, 0), c + f * r * 1.50 + (0, -r * 0.60, 0), c + f * r * 1.40 + (0, -r * 1.50, 0), c + f * r * 1.02 + (0, -r * 2.15, 0)], [r * 0.64, r * 0.47, r * 0.28, r * 0.04], 8, n=10)
    for s in (-1, 1):
        K.dome(bag, 'lueur_grenat', c + f * r * 1.18 + (s * r * 0.50, r * 0.46, 0), (s * 0.6, 0.1, -1), r * 0.24, 0.7, 8, 1)


def couronne_serres(b, y0=1.712):
    """Couronne d'argent noirci : huit serres dressées ; celles du front étreignent un grenat."""
    cz, rx, rz = 0.013, 0.1010, 0.1230
    ring = lambda a, k=1.0, y=0.0: np.array([rx * k * math.sin(a), y0 + y, cz - rz * k * math.cos(a)])
    n = 30
    A_ = np.arange(n) / n * math.tau
    rows = np.array([[ring(a, k, y + 0.004 * math.sin(6 * a)) for a in A_] for k, y in ((0.965, 0.012), (1.030, 0.012), (1.050, 0.004), (1.050, -0.006), (1.030, -0.012), (0.965, -0.012))])
    b.grid('metal_argent', rows, np.array([0, 0.008, 0.016, 0.026, 0.034, 0.041]), np.linspace(0, 0.72, n + 1), closed=True, grads=np.repeat(1 + np.array([0.02, 0.0, 0.006, 0.006, 0.0, 0.02]), n))
    for k in range(10):
        a = (k + 0.5) / 10 * math.tau if k not in (0, 9) else (0.20 if k == 0 else -0.20)
        big = 1.0 if k not in (0, 9) else 0.92
        w = L.unit(np.array([math.sin(a) / rx, 0, -math.cos(a) / rz]))
        q = ring(a, 1.02, 0.004)
        up = np.array([0, 1.0, 0])
        lean = -w * 0.030 if k not in (0, 9) else -w * 0.004 + np.array([-math.copysign(0.030, a), 0, 0])
        line = [q - up * 0.006, q + up * 0.040 * big + w * 0.020, q + up * 0.082 * big + w * 0.020 + lean * 0.35, q + up * 0.118 * big + lean]
        L.tube(b, 'metal_argent', line, [0.0105, 0.0092, 0.0066, 0.0007], 7, n=10, flat=0.72, up=np.cross(w, up))
        for y in (0.014, 0.046):   # phalanges
            c = q + up * y * big + w * (0.010 + 0.18 * y)
            K.dome(b, 'metal_argent', c + w * 0.004, w, 0.0100 - 0.05 * y, 0.7, 7, 1)
    c = ring(0.0, 1.06, 0.050)
    K.ball(b, 'lueur_grenat', c, 0.0215, (0, 1, 0), 7, 10, 1.15)


def armes_freux(silver):
    def garde(b):
        rnd = random.Random(4)
        tmp = L.Kitbag()
        for s in (-1, 1):   # deux ailes déployées : trois rangs de plumes d'argent
            for k in range(8):
                u = k / 7
                root = np.array([s * (0.020 + 0.072 * u), 0.128 + 0.010 * math.sin(u * 3), 0])
                ang = 0.30 + 1.12 * u
                way = np.array([s * math.sin(ang + 0.5), math.cos(ang + 0.5) * 0.9, 0])
                for z in (-1, 1):
                    W.feather(tmp, 'metal_plume', root + (0, 0, z * 0.007), way, (0, 0, z), 0.075 + 0.075 * u ** 0.8, 0.030, 0.04, 5, rnd)
            L.tube(b, 'metal_garde', [(s * 0.008, 0.120, 0), (s * 0.060, 0.140, 0), (s * 0.104, 0.146, 0), (s * 0.132, 0.120, 0)], [0.0150, 0.0125, 0.0095, 0.0030], 8, n=11)
        for z in (-1, 1):
            K.dome(b, 'metal_garde', (0, 0.128, z * 0.010), (0, 0, z), 0.022, 0.5, 12, 2)
            K.dome(b, 'lueur_grenat', (0, 0.128, z * 0.018), (0, 0, z), 0.0125, 0.8, 9, 2)
        H.fusionne(b, tmp)

    def pommeau(b):
        tmp = L.Kitbag()
        tete_corbeau(tmp, (0, 0, 0.0), 0.0215, 'metal_garde')
        H.fusionne(b, tmp, (0, -0.326, 0.004), L.turn(0.55, 0, 0))
    ys = (0.24, 0.27, 0.30, 0.33, 0.36, 0.40, 1.02, 1.05, 1.08, 1.11, 1.14)
    prof = lambda y: float(np.interp(y, [0.16, 0.24, 0.30, 0.36, 0.46, 1.00, 1.08, 1.14, 1.55], [0.62, 0.60, 1.05, 0.78, 0.74, 0.72, 0.98, 0.84, 0.66]))
    w = grande_epee(garde, pommeau, fuller=0.50, marks=ys, edge=prof)
    w.paint(cuir_poignee=E.cuir((20, 18, 21), (60, 52, 56), seed=3), metal_lame=lambda t: lame_corbeau(t), metal_garde=silver, lueur_grenat=grenat)
    w.tile(metal_plume=T.Swatch(W.feather_tile((22, 22, 27), (74, 76, 86), (150, 152, 162), (176, 176, 184), 5), 0.12, 0.050, 2.0, unit=True))
    return w


def lame_corbeau(t):
    """Acier sombre damassé, une plume gravée le long de la gorge."""
    c, h = E.fil(t, (20, 20, 25), (132, 134, 146), long=1.39, seed=5, rust=0.0, notch=0.25)
    x, y = np.abs(t.P[:, 0]), t.P[:, 1]
    k = (y - 0.34) / 0.62
    half = 0.026 * np.clip(np.sin(np.clip(k, 0, 1) * math.pi), 0, 1) ** 0.35
    barb = 0.5 + 0.5 * np.sin((y + x * 1.1) * 900)
    vane = (x < half) * barb * t.fine(0.004)
    rib = np.exp(-((x / 0.0013) ** 2)) * (k > -0.15) * (k < 1.0)
    edge = np.exp(-(((x - half) / 0.0009) ** 2)) * (k > 0) * (k < 1)
    g = np.clip(0.55 * vane + rib + edge, 0, 1)
    return c * (1 - 0.55 * g)[:, None], h - 0.0008 * g


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
