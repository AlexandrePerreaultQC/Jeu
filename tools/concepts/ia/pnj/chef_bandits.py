"""PNJ 15, chef de bandits : trois propositions d'Opus.
15.1 Dame Ronce ; 15.2 Le baron Suaire ; 15.3 Le bourreau défroqué.
Chacun commande le bandit du même numéro (14.1 la forêt, 14.2 le cimetière, 14.3 le gibet)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import coiffes as Q
import gravures as Z
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V
from bandit import ROUGE, acier, baies, capuche, sous, toile_de_sac

EGLANTINE = ((5, 1.0, 0.26), (5, 0.62, 0.70))          # fleur ouverte : le cœur se voit
GRANDE_ROSE = ((3, 0.24, 1.0), (4, 0.44, 0.92), (5, 0.64, 0.70), (6, 0.84, 0.44), (7, 1.0, 0.16))


def pousse(field, P, lift, times=3):
    """Sort une ligne d'un volume : chaque point trop profond remonte le long de la normale."""
    P = np.asarray(P, float).copy()
    lo, hi = [a[0] + 0.004 for a in field.ax], [a[-1] - 0.004 for a in field.ax]
    for _ in range(times):
        ok = np.all((P > lo) & (P < hi), 1)
        if ok.any():
            q = P[ok].astype(F)
            P[ok] += field.normal(q, 0.012).astype(float) * np.maximum(lift - field.value(q).astype(float), 0)[:, None]
    return P


def epee(garde, pommeau, lame='metal_lame', grip='cuir_prise', half=0.052, **more):
    """Épée du chef, debout : lame de 0,105 à 1,15 m."""
    w = Perso('arme')
    w.put('arme', R.lame_epee('lame', lame, half, tris=900, **more))
    b, fine = L.Kitbag(), L.Kitbag()
    R.poignee(b, grip, -0.200, 0.088, 0.0155, 12, 8, 0.0016)
    garde(b, fine)
    pommeau(b, fine)
    w.bag('arme', b, 42)
    if fine.parts:
        w.bag('arme', fine, 40, False)
    return w


# --- 15.1 : Dame Ronce ------------------------------------------------------------------------

def fleurs(p):
    """Matières des églantines : pétales rouge sombre éclairés par un cœur de braise."""
    p.tile(petale=T.Swatch(X.petale_tile((232, 92, 26), (116, 13, 17), (52, 7, 13), 3), 0.036, 0.040, 1.8, unit=True))
    p.paint(lueur_coeur=lambda t: (L.mix((244, 118, 30), (190, 40, 6), np.clip(t.S * 1.1, 0, 1)), np.zeros(len(t), F)))


def mure(t):
    """Mûre : petits grains serrés, presque noirs, un point de lumière sur chacun."""
    f1, f2, _ = L.pmap(lambda q: L.cells(q, 150, 3), t.P)
    v = np.clip(1.15 - 1.5 * f1, 0, 1)
    c = L.mix((14, 6, 14), (62, 22, 48), v)
    return L.mix(c, (150, 104, 132), L.step(0.80, 0.98, v) * L.step(-0.2, 0.5, t.N[:, 1])), 0.0012 * v


def dentelle_ronce(x, y):
    """Ronces repoussées dans le cuir, vues de face (x >= 0, y : hauteurs du modèle) : (tige, feuilles, roses)."""
    q = np.stack([x, y, x * 0], 1).astype(F)
    line = lambda pts, n=60: np.column_stack([L.spline(np.asarray(pts, float), n), np.zeros(n)])
    stems = [line([(0.012, 0.968), (0.030, 1.012), (0.016, 1.062), (0.044, 1.112), (0.092, 1.142), (0.126, 1.196), (0.112, 1.246), (0.078, 1.240), (0.078, 1.210), (0.096, 1.206)]),
             line([(0.024, 1.030), (0.058, 1.020), (0.098, 1.044), (0.128, 1.030), (0.128, 1.000), (0.106, 0.996)], 40), line([(0.044, 1.112), (0.018, 1.150), (0.020, 1.196), (0.042, 1.206), (0.046, 1.182)], 40)]
    stem = np.max([E.trait(q, s, 0.0046, 0.0010) for s in stems], 0)
    leaf = np.zeros(len(x), F)
    for cx, cy, a in ((0.040, 0.992, 0.7), (0.004, 1.040, 2.6), (0.052, 1.082, 1.9), (0.068, 1.150, 0.2), (0.072, 1.108, 2.6), (0.140, 1.170, 0.1), (0.098, 1.176, 2.0), (0.140, 1.228, 1.2), (0.076, 1.050, 0.6), (0.082, 1.012, 2.4), (0.002, 1.172, 2.9), (0.036, 1.160, 0.6), (0.112, 1.062, 0.3)):
        u, w = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
        half = 0.0068 * np.sqrt(np.clip(1 - (u / 0.0135) ** 2, 0, 1)) * (1 - 0.35 * u / 0.0135)
        leaf = np.maximum(leaf, L.step(0.0008, -0.0008, np.abs(w) - half) * (np.abs(u) < 0.0135) * (0.72 + 0.28 * L.step(0.0004, 0.0014, np.abs(w))))
    bloom = np.zeros(len(x), F)
    for cx, cy, r in ((0.096, 1.206, 0.0165), (0.106, 0.996, 0.0135), (0.046, 1.182, 0.0125)):
        d, b = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        bloom = np.maximum(bloom, L.step(0.0010, -0.0010, d - r * (0.84 + 0.16 * np.abs(np.cos(2.5 * b)))) * (0.70 + 0.30 * np.sin(d / r * 9 + b * 2)))
    return stem, leaf, bloom


def cuir_repousse(low, high, dessin, teinte=((62, 70, 40), (128, 26, 22), (146, 102, 60)), seed=4):
    """Cuir repoussé et teint : dessin(points) -> (tige, feuilles, roses), chacune de 0 à 1."""
    plain = E.cuir(low, high, seed=seed)

    def paint(t):
        c, h = plain(t)
        stem, leaf, bloom = dessin(t.P)
        on = np.maximum(np.maximum(stem, L.step(0, 0.4, leaf)), L.step(0, 0.4, bloom))
        c = L.mix(c, np.asarray(teinte[0], F) * (0.55 + 0.75 * leaf)[:, None], L.step(0, 0.4, leaf) * 0.85)
        c = L.mix(c, np.asarray(teinte[2], F) * (0.85 + 0.3 * stem)[:, None], stem * 0.80)
        c = L.mix(c, np.asarray(teinte[1], F) * (0.40 + 0.80 * bloom)[:, None], L.step(0, 0.4, bloom) * 0.92)
        return c * (1 - 0.10 * (1 - on))[:, None], h + 0.0016 * on
    return paint


def un():
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(15)
    body = C.tronc(carrure=0.99, poitrine=1.05, taille=0.88, hanches=1.05, femme=True)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.430, (0.172, 0.146), (0.286, 0.262), 10, 0.017, 6, slit=0.40, back=0.12, jag=0.030), None, 0.011, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.005, 7, 4), mesh=False)
    B.haut_bas(p, coat, 'manteau', 'encolure', (900, 1900), weight=sous(0.430, 0.262), mat_bas='laine_manteau')
    # Corselet de cuir repoussé
    hide, jf, inside = R.plastron(coat, 0.0028, 0.003, 0.008, 0.955, 0.102, 0.110, 0.034, keel=0.002, rim=0.0, relief=lambda q, n: 0.0012 * L.fbm(q, 12, 3, 5), name='corselet', mat='cuir_corselet', tris=1900, bombe=0.0)
    p.put('torse', hide)
    top = H.union(coat, jf)
    bag, leaf = L.Kitbag(), L.Kitbag()
    R.ourler(bag, 'cuir_lisere', jf, inside, None, r=0.0056)
    # Cape rouge en lambeaux, et le col de la même étoffe
    H.cape(bag, 'drap_rouge', 1.436, 0.690, 1.42, None, 0.236, 0.100, (0.150, 0.252), 11, 25, 8, 0.036, 0.0065, 0.110, 7, (0.0, 0.026))
    H.mantelet(bag, 'drap_rouge', top, lambda a: 1.330 - 0.030 * (1 - math.cos(a)) / 2, 0.62, 0.80, 1.474, 6, 27, 0.012, 0.007, folds=9, fold=0.009, flare=0.012, jag=lambda u: 0.16 * abs(math.sin(u * 31)) * (0.4 + 0.6 * abs(math.sin(u * 12.3))), seed=4)
    edge = lambda a: 1.440 + 0.036 * (1 - math.cos(a)) / 2   # bord de la chemise : creux devant, haut derrière
    K.closed_tube(bag, 'corde_col', [H._around(coat, edge(a), a, (0, 0.012), 0.001) for a in np.arange(26) / 26 * math.tau], 0.0038, 5)
    ring = np.array([H._around(coat, 1.480 - 0.012 * math.cos(a), a, (0, 0.012), 0.004) for a in np.linspace(0, math.tau, 25)])
    X.ronce(bag, ring, 0.0042, 71, None, n=26, bout=1.0, gap=0.020, long=0.012, sides=4, dehors=lambda q: (q - np.array([0, 1.480, 0.012])) * (1, 0.2, 1))
    # Auréole de ronces derrière la tête : huit cannes, une fleur de braise au bout de chacune
    for s in (-1, 1):
        for k, (a, long, r) in enumerate(((0.21, 0.480, 0.047), (0.57, 0.450, 0.044), (0.95, 0.395, 0.040), (1.34, 0.315, 0.035))):
            a, long = a + rnd.uniform(-0.03, 0.03), long * rnd.uniform(0.96, 1.05)
            root = np.array([s * (0.026 + 0.044 * k), 1.402 - 0.016 * k, 0.168 - 0.010 * k])
            d = np.array([s * math.sin(a), math.cos(a), 0.0])
            side = np.array([s * math.cos(a), -math.sin(a), 0.0])
            line = [root - np.array([s * 0.010, 0.110, 0.0]), root, root + d * long * 0.34 - side * 0.018 + (0, 0, 0.034), root + d * long * 0.70 - side * 0.010 + (0, 0, 0.044), root + d * long + side * 0.012 + (0, 0, 0.022)]
            P = X.ronce(bag, line, 0.0125, 21 + k * 2 + (s > 0), leaf, n=16, bout=0.55, gap=0.027, long=0.025, foliage=0.105, size=0.054)
            X.rose(leaf, 'petale', P[-1], (0.35 * d[0], 0.22 * d[1], -1.0), r, 3 + k, EGLANTINE, None)
            K.dome(bag, 'lueur_coeur', P[-1] + np.array([0.35 * d[0], 0.22 * d[1], -1.0]) * r * 0.10, (0.35 * d[0], 0.22 * d[1], -1.0), r * 0.34, 0.9, 8, 2)
            if k in (1, 3):   # un bouton en chemin
                q = P[int(len(P) * 0.62)]
                X.rose(leaf, 'petale', q + side * 0.012 + (0, 0.004, -0.012), side + (0, 0.5, -0.7), 0.017, 9 + k, ((3, 0.7, 1.0), (4, 1.0, 0.86)))
    # Bandoulière : sangle, ronce et trois fleurs
    loop = H.baudrier(top, (0.115, 1.41), (-0.170, 0.985))
    info = K.strap(bag, 'cuir_sangle', top, loop, 0.030, 0.006, lift=0.002, n=48, closed=True, smooth=4)
    count = len(info[0])
    twist = np.arange(count) / count * math.tau * 7
    line = info[0] + info[1] * (0.0065 + 0.0035 * np.cos(twist))[:, None] + info[3] * (0.0105 * np.sin(twist))[:, None]
    X.ronce(bag, np.concatenate([line, line[:1]]), 0.0072, 5, leaf, n=46, sides=4, bout=0.95, gap=0.028, long=0.016, foliage=0.105, size=0.040, dehors=lambda q: top.normal(np.asarray([q], F), 0.02)[0])
    front = [k for k in range(count) if info[1][k][2] < -0.35]
    for y, r in ((1.318, 0.042), (1.195, 0.036), (1.085, 0.031)):
        k = min(front, key=lambda j: abs(info[0][j][1] - y))
        n = L.unit(info[1][k] + np.array([0, 0.18, 0]))
        at = info[0][k] + info[1][k] * 0.015
        X.rose(leaf, 'petale', at, n, r, 11 + k, EGLANTINE)
        K.dome(bag, 'lueur_coeur', at + n * r * 0.10, n, r * 0.34, 0.9, 8, 2)
    p.bag('torse', bag, 46)
    p.bag('torse', leaf, 40, False)
    # Hanches : ceinturon à rose de laiton, ronces qui traînent, mûres, serpe
    low, leaf = L.Kitbag(), L.Kitbag()
    belt = B.ceinture(p, coat, 0.940, 0.058, boucle=None, bag=low, lift=0.005, metal='metal_laiton', clous=0.075)
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(0.0)
    K.dome(low, 'metal_laiton', belt[0][k] + belt[1][k] * 0.002, belt[1][k], 0.034, 0.30, 16, 2)
    X.rose(leaf, 'metal_petale', belt[0][k] + belt[1][k] * 0.010, belt[1][k], 0.036, 4, ((3, 0.36, 0.9), (4, 0.68, 0.55), (5, 1.0, 0.20)))
    for a, y1, drift, seed in ((-0.82, 0.585, -0.20, 31), (-1.16, 0.680, 0.10, 32), (0.98, 0.610, 0.22, 33)):
        line = [np.asarray(coat.around(y, a + drift * t), float) + np.array([math.sin(a), 0, -math.cos(a)]) * (0.020 + 0.014 * math.sin(7 * t + seed)) for t, y in zip(np.linspace(0, 1, 5), np.linspace(0.955, y1, 5))]
        P = X.ronce(low, line, 0.0072, seed, leaf, bout=0.35, gap=0.026, long=0.016, foliage=0.070, size=0.042, dehors=lambda q: q * (1, 0, 1))
        n = L.unit(P[-1] * (1, 0, 1)) + np.array([0, -0.4, 0])
        X.rose(leaf, 'petale', P[-1], n, 0.024, seed, EGLANTINE)
        K.dome(low, 'lueur_coeur', P[-1] + L.unit(n) * 0.0024, n, 0.0082, 0.9, 7, 1)
    k = pick(1.42)
    q = belt[0][k] + belt[1][k] * 0.030 - (0, 0.030, 0)
    baies(low, q, (0.15, -1.0, 0.05), 7, 0.0125, 4, 'mure', 'ronce_tige')
    k = pick(2.35)   # la serpe, passée dans le dos
    q, n, t_ = belt[0][k] + belt[1][k] * 0.016, belt[1][k], belt[2][k]
    L.tube(low, 'cuir_prise', [q + (0, 0.055, 0), q, q - (0, 0.075, 0)], [0.0110, 0.0125, 0.0115], 7, n=7)
    H.coque(low, 'metal_serpe', np.array([[q + np.array([0, -0.075, 0]) + t_ * x0 + np.array([0, y0, 0]), q + np.array([0, -0.075, 0]) + t_ * x1 + np.array([0, y1, 0])] for x0, y0, x1, y1 in ((-0.008, 0.0, 0.008, 0.0), (-0.012, -0.040, 0.010, -0.038), (-0.004, -0.090, 0.020, -0.078), (0.030, -0.128, 0.044, -0.106), (0.075, -0.134, 0.076, -0.114), (0.112, -0.112, 0.110, -0.106))]), 0.0036, np.tile(n, (6, 2, 1)))
    p.bag('bassin', low, 46)
    p.bag('bassin', leaf, 40, False)
    # Bras : feuilles de cuir à l'épaule, deux cannes en griffe, crispins ceints d'une ronce
    arm = B.manche(p, gros=1.0, femme=True, ampleur=0.011, amp=0.007, mat='laine_manteau', room=0.05, tris=700)
    b, leaf = L.Kitbag(), L.Kitbag()
    H.volant(b, 'drap_rouge', arm, 0.088, -0.060, 0.007, 0.012, 7, 0.006, 2.2, 5, 15, 0.005, 0.014, 5)
    for y, count, long in ((-0.075, 7, 0.100), (-0.030, 7, 0.100), (0.015, 6, 0.098), (0.052, 5, 0.092)):
        for j in range(count):
            a = math.pi / 2 + (j - (count - 1) / 2) / count * 4.3
            w = np.array([math.sin(a), 0, -math.cos(a)])
            q = arm.cast(w * 0.4 + (0, y + 0.10 * (y > 0.04), 0), -np.array([w[0], 0.30 * (y > 0.04), w[2]]))
            if q is None:
                continue
            q = np.asarray(q, float)
            n = L.unit(arm.normal(q[None].astype(F), 0.02)[0].astype(float) + w * 0.25)
            d = L.unit(np.array([w[0] * 1.2, -0.95, w[2] * 1.2]))
            K.leaf(leaf, 'cuir_feuille', q + n * 0.012, L.unit(d - n * (d @ n) + n * 0.24), n, long * rnd.uniform(0.94, 1.06), 0.062, 0.20, rnd, 0.10)
    for z, tip, seed in ((-0.030, (0.150, 0.165, -0.085), 41), (0.040, (0.185, 0.120, 0.070), 43)):
        root = np.asarray(arm.cast(np.array([0.05, 0.4, z]), np.array([0, -1.0, 0])), float)
        X.ronce(b, [root - (0.030, 0.012, 0), root + (0.024, 0.030, z * 0.3), np.array(tip) * (0.72, 0.90, 0.9), tip], 0.0092, seed, leaf, bout=0.30, gap=0.021, long=0.022, foliage=0.10, size=0.040)
    p.bag('bras_d', b, 46)
    p.bag('bras_d', leaf, 40, False)
    fore = B.avant_manche(p, gros=1.0, femme=True, ampleur=0.007, amp=0.004, mat='laine_manteau', tris=420)
    b, leaf = L.Kitbag(), L.Kitbag()
    R.canon(b, 'cuir_crispin', fore, (-0.046, -0.090, -0.145, -0.190), 0.006, 'cuir_lisere', 0.0034, flare=0.016)
    turns = np.linspace(0, 2.1 * math.tau, 26)
    helix = np.array([H._around(fore, -0.066 - 0.110 * k / 25, a + 0.6, (0, -0.012), 0.020 + 0.012 * (1 - k / 25) ** 2) for k, a in enumerate(turns)])
    X.ronce(b, helix, 0.0068, 51, leaf, n=34, bout=0.7, gap=0.024, long=0.017, foliage=0.150, size=0.034, dehors=lambda q: q * (1, 0, 1) + (0, 0, 0.012))
    p.bag('avant_bras_d', b, 46)
    p.bag('avant_bras_d', leaf, 40, False)
    B.main(p, gros=1.0, femme=True, gant=True, tris=1000)
    B.jambes(p, 0.97, 'drap_braies', haut=-0.040, revers=0.048, sangles=2, metal='metal_laiton', ampleur=0.011, tris=(700, 760, 750))
    # Tête : tignasse rousse, loup peint au jus de mûre, couronne d'églantier
    v = V.Visage(femme=True, largeur=0.96, longueur=0.99, machoire=0.86, menton=0.86, pommettes=1.20, joues=0.06, nez=0.86, nez_large=0.90, bosse=0.14, arcade=0.56, oeil=1.10, pente=0.13, ouvert=0.46, rides=0.18, froncement=0.25, levres=1.14, bouche=0.98, sourire=0.22, oreilles=0.78, poches=0.14)
    p.put('tete', v.skin(tris=4000))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0018)
    p.bag('tete', eyes, 80)
    line = ([-0.110, -0.060, -0.030, -0.008, 0.008, 0.020, 0.030, 0.040, 0.062, 0.085, 0.110], [-0.092, -0.092, -0.090, -0.082, -0.060, -0.030, 0.010, 0.034, 0.054, 0.060, 0.060])
    hair, hf = Q.cheveux(v, 'chevelure', 'poil_tete', 0.016, 1500, 5, line=line, way=lambda x, y, f: (x * 7, -0.30 - 0.9 * L.step(0.05, -0.02, y), x * 0 - 0.8),
                         swell=lambda x, y, f: 0.010 * L.step(0.00, 0.05, y) + 0.010 * L.step(0.02, -0.04, f))
    p.put('tete', hair)
    paths = []   # la masse, puis de grandes mèches ondulées par-dessus
    for a in (1.45, 2.00, 2.57, math.pi, -2.57, -2.00, -1.45):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        P = [np.array([0, y, 0.024]) + w * (1.0, 1, 1.10) * r for y, r in ((1.705, 0.066), (1.630, 0.086), (1.550, 0.092), (1.480, 0.112), (1.425, 0.132))]
        paths.append((pousse(top, P, 0.030), [0.030, 0.036, 0.036, 0.032, 0.012]))
    p.put('tete', Q.masse(paths, 'criniere', 'poil_tete', 1000, 0.0038, lock=30, seed=4)[0])
    mane_, up, lines, wide = L.Kitbag(), [], [], []
    for j in range(19):
        a = 1.12 + (j + 0.5) / 19 * (math.tau - 2.24)   # d'une tempe à l'autre en passant par le dos
        w, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        long, ph, turns = rnd.uniform(0.30, 0.37) - 0.05 * (j % 3 == 1), rnd.uniform(0, 6), rnd.uniform(8.5, 11.0)
        P = [np.array([0, 1.726 - 0.012 * (j % 2) - long * t, 0.022]) + w * (1.0, 1, 1.12) * (np.interp(t, [0, 0.16, 0.45, 0.75, 1], [0.072, 0.118, 0.132, 0.156, 0.196]) - 0.012 * (j % 2) + 0.010 * math.sin(turns * t + ph + 1.5) * t) + s * 0.024 * math.sin(turns * t + ph) * min(t * 2.5, 1) for t in np.linspace(0, 1, 11)]
        lines.append(K.smooth_line(pousse(top, pousse(hf, P, 0.003), 0.030), 1))
        up.append(L.unit(w + np.array([0, 0.25, 0])))
        wide.append(rnd.uniform(0.058, 0.078))
    top_, tops = [], []
    for j in range(14):   # le dessus de la tête, de la raie au cercle de ronces
        s, k = (-1, 1)[j % 2], j // 2
        a = 0.30 + 0.42 * k
        w = np.array([s * math.sin(a), 0, -math.cos(a)])
        P = [hf.top(s * 0.004 + w[0] * r, -0.048 + 0.020 * k + w[2] * r * 1.1) for r in (0.002, 0.030, 0.058, 0.084)]
        if all(q is not None for q in P):
            top_.append(np.array(P, float) + np.array([[0, 0.000, 0], [0, 0.003, 0], [0, 0.002, 0], [0, -0.004, 0]]))
            tops.append(L.unit(np.array([w[0] * 0.5, 1.0, w[2] * 0.5])))
    W.locks(mane_, 'poil_meche', top_, 0.050, tops, 0.22, 5, 6, 0.30)
    for s in (-1, 1):   # les grandes mèches de devant
        for k, (x, ln) in enumerate(((0.062, 0.35), (0.053, 0.27))):
            P = [v.at(s * x, 0.078, 0.052), v.at(s * (x + 0.024), 0.030, 0.056), v.at(s * (x + 0.028), -0.040, 0.050), v.at(s * (x + 0.018), -0.105, 0.054), np.array([s * (0.122 - 0.018 * k), 1.700 - ln, -0.120]), np.array([s * (0.108 - 0.020 * k), 1.650 - ln, -0.155])]
            P = pousse(top, pousse(hf, L.spline(np.array(P, float), 12), 0.004), 0.020)
            P[:, 0] += s * 0.010 * np.sin(np.linspace(0, 7.5, 12) + k)
            lines.append(K.smooth_line(P, 1))
            up.append(np.array([s * 0.8, 0.1, -0.6]))
            wide.append(0.046 - 0.012 * k)
    W.locks(mane_, 'poil_meche', lines, wide, up, 0.30, 6, 10, 0.05)
    p.bag('tete', mane_, 70, False)
    b, leaf = L.Kitbag(), L.Kitbag()
    turn_ = np.linspace(0, math.tau, 49)
    out = np.stack([np.sin(turn_), turn_ * 0, -np.cos(turn_)], 1)
    rim = np.array([H._around(hf, 1.700 + 0.012 * (1 - math.cos(a)), a, (0, 0.012), 0.013) for a in turn_])
    rim = K.smooth_line(rim[:-1], 2, True)
    rim = np.concatenate([rim, rim[:1]])
    for ph, seed in ((0.0, 61), (math.pi, 62)):
        tw = 5 * turn_ + ph
        P = rim + out * (0.0090 * np.cos(tw))[:, None] + np.array([0, 1.0, 0]) * (0.0100 * np.sin(tw))[:, None]
        X.ronce(b, P, 0.0080, seed, leaf, n=50, bout=0.95, gap=0.026, long=0.022, foliage=0.120, size=0.036, dehors=lambda q: (q - np.array([0, 1.690, 0.012])) * (1, 0.6, 1))
    for a, r in ((0.10, 0.042), (0.78, 0.034), (-0.62, 0.036), (-1.30, 0.030), (1.48, 0.030)):
        k = int(np.argmin(np.abs(np.angle(np.exp(1j * (turn_ - a))))))
        n = L.unit(out[k] + np.array([0, 0.35, 0]))
        at = rim[k] + n * 0.013
        X.rose(leaf, 'petale', at, n, r, int(70 + a * 10), EGLANTINE)
        K.dome(b, 'lueur_coeur', at + n * r * 0.10, n, r * 0.34, 0.9, 8, 2)
    p.bag('tete', b, 46)
    p.bag('tete', leaf, 40, False)
    p.cache('peau_tete', lambda q: (q[:, 1] > 1.735) | ((q[:, 2] > 0.060) & (q[:, 1] > 1.56)))
    # --- Peinture

    def loup(t, q, c, h):
        """Loup peint au jus de mûre, qui a coulé."""
        x, y = q[:, 0], q[:, 1]
        front = L.step(-0.01, 0.02, q[:, 2])
        n = L.pmap(lambda p_: L.fbm(p_, 38, 3, 3), t.P)
        m = L.pmap(lambda p_: L.fbm(p_, 120, 3, 5), t.P)
        a = np.abs(x)
        middle = 0.003 + 0.34 * np.maximum(a - 0.026, 0) - 0.10 * np.maximum(0.012 - a, 0)
        band = L.step(0.0022, -0.0022, np.abs(y - middle) - 0.0165 - 0.0050 * n)
        for u, end, w in ((-0.043, -0.052, 0.0030), (-0.027, -0.036, 0.0024), (0.024, -0.044, 0.0026), (0.041, -0.060, 0.0030)):
            run = L.step(w + 0.0008, w - 0.0008, np.abs(x - u - 0.0016 * np.sin(y * 210))) * L.step(end - 0.002, end + 0.002, y) * (y < 0.0)
            band = np.maximum(band, run)
        band = band * front * np.clip(0.88 + 0.9 * m, 0.45, 1)
        return L.mix(c, L.mix((34, 10, 28), (74, 24, 54), np.clip(0.5 + 1.2 * n, 0, 1)), band * 0.88), h
    green = lambda t: E.drap(t, (30, 32, 23), (78, 80, 56), 3, dirt=0.45, worn=0.5, mud=(0.66, 0.46))

    def encolure(t):
        """Le haut du manteau, la chemise de lin dans l'échancrure, puis la peau du cou."""
        a = np.arctan2(t.P[:, 0], -(t.P[:, 2] - 0.012))
        line_ = 1.440 + 0.036 * (1 - np.cos(a)) / 2
        tucks = 0.5 + 0.5 * np.cos(a * 34)
        linen = lambda q: E.drap(q, (92, 78, 64), (164, 146, 124), 9, dirt=0.35, worn=0.4)
        c, h = E.melange(t, (None, green), (lambda q: L.step(0.158, 0.150, np.abs(q.P[:, 0])) * L.step(1.290, 1.300, q.P[:, 1]), linen))
        chemise = L.step(0.158, 0.150, np.abs(t.P[:, 0])) * L.step(1.290, 1.300, t.P[:, 1])
        c = c * (1 - 0.30 * chemise * (1 - tucks))[:, None]
        skin, hs = V.main_nue('claire', 4, 0.15)(t)
        on = L.step(-0.0012, 0.0012, t.P[:, 1] - line_)
        return L.mix(c, skin, on), h * (1 - on) + hs * on
    X.ronces(p)
    fleurs(p)
    p.paint(laine_manteau=green, encolure=encolure, corde_col=E.uni((120, 98, 70)), drap_rouge=ROUGE, drap_braies=lambda t: E.drap(t, (38, 32, 28), (84, 72, 60), 7, dirt=0.5, mud=(-0.32, -0.46)),
            cuir_corselet=cuir_repousse((44, 26, 20), (104, 62, 42), lambda q: [np.where(q[:, 2] < 0.02, k, 0) for k in dentelle_ronce(np.abs(q[:, 0]), q[:, 1])]), cuir_lisere=E.cuir((36, 24, 19), (84, 56, 40), seed=5), cuir_sangle=E.cuir((34, 23, 18), (80, 54, 39), width=0.030),
            cuir_ceinture=E.cuir((38, 25, 19), (90, 58, 40), width=0.058), cuir_crispin=E.cuir((40, 26, 20), (98, 62, 43), seed=7), cuir_gant=E.cuir((36, 24, 19), (86, 57, 41), seed=6), cuir_botte=B.cuir_botte((40, 27, 21), (92, 62, 44)), cuir_prise=E.cuir((34, 24, 19), (82, 58, 42), seed=3),
            cuir_semelle=E.cuir((26, 20, 17), (58, 42, 32)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (172, 130, 68), seed=4, verdigris=0.2), metal_serpe=acier(0.25, 0.9, 4, light=(132, 132, 138)), mure=mure,
            poil_tete=E.poil((62, 17, 8), (128, 42, 17), (184, 80, 36), (0, -0.8, 0.6), seed=2))
    p.tile(poil_meche=W.strands((62, 17, 8), (128, 42, 17), (184, 80, 36), 4, 40, wide=0.13, long=0.24), cuir_feuille=T.Swatch(M.leaf_tile((40, 14, 12), (104, 34, 26), (150, 74, 50), 5), 0.090, 0.055, 1.5, unit=True),
           metal_petale=T.Swatch(X.petale_tile((40, 26, 14), (158, 114, 56), (214, 174, 104), 3), 0.036, 0.040, 1.4, unit=True))
    B.peindre_tete(p, v, 'claire', (86, 138, 66), 0.40, seed=6, brow=(112, 50, 26), brow_thick=0.85, dirt=0.18, freckles=1.0, ruddy=1.05, lips=1.35, extra=loup,
                   scars=[([(0.030, -0.024, 0.10), (0.044, -0.044, 0.09), (0.054, -0.070, 0.07)], 0.0020), ([(0.022, -0.030, 0.10), (0.034, -0.052, 0.09), (0.042, -0.076, 0.07)], 0.0018)])
    return p, epee_ronce(), ecu_ronce()


def lame_gravee(t, half=0.050):
    """Lame dont la gorge porte une ronce gravée à l'acide."""
    c, h = E.fil(t, (34, 35, 40), (140, 143, 150), seed=4, long=1.04, rust=0.05)
    x, s, f = np.mod(t.V, 2.04 * half) - 1.02 * half, t.S, 30.0
    on = L.step(0.0024, 0.0012, np.abs(x - 0.0075 * np.sin(s * f)))
    k = np.floor(s * f / math.pi)
    side = np.where(k % 2 == 0, 1.0, -1.0)
    s0 = (k + 0.5) * math.pi / f
    u, w = (x - side * 0.0150) * side * 0.75 + (s - s0 - 0.008) * 0.66, -(x - side * 0.0150) * side * 0.66 + (s - s0 - 0.008) * 0.75
    on = np.maximum(on, L.step(1.15, 0.90, np.sqrt((u / 0.0125) ** 2 + (w / 0.0058) ** 2)) * L.step(0.0005, 0.0013, np.abs(w)))
    on = on * L.step(0.03, 0.07, s) * L.step(0.86, 0.78, s)
    return L.mix(c, (22, 18, 20), on * 0.80), h - 0.0007 * on


def epee_ronce():
    """Garde en cannes de ronce, ronce vivante qui grimpe sur la lame, bouton de rose au pommeau."""
    def garde(b, fine):
        for s in (-1, 1):
            X.ronce(b, [(-s * 0.030, 0.082, 0.004 * s), (0, 0.096, 0), (s * 0.050, 0.098, 0.008), (s * 0.105, 0.116, 0.0), (s * 0.146, 0.172, -0.010)], 0.0150, 5 + s, None, n=18, bout=0.45, gap=0.018, long=0.024, sides=7, tige='metal_ronce', epines='metal_epine')
        a = np.linspace(0, 1.75 * math.tau, 30)
        y = np.linspace(0.108, 0.560, 30)
        X.ronce(b, np.stack([0.061 * np.sin(a), y, 0.0190 * np.cos(a)], 1), 0.0070, 9, fine, n=40, bout=0.35, gap=0.026, long=0.016, foliage=0.085, size=0.038)
        for at, n, r in (((0.0, 0.100, -0.020), (0, 0.15, -1.0), 0.027), ((0.0, 0.100, 0.020), (0, 0.15, 1.0), 0.027)):
            X.rose(fine, 'petale', at, n, r, 5, EGLANTINE)
            K.dome(b, 'lueur_coeur', np.array(at) + np.array(n) * r * 0.10, n, r * 0.34, 0.9, 8, 2)

    def pommeau(b, fine):
        K.ball(b, 'metal_ronce', (0, -0.208, 0), 0.0165, rows=5, sides=8)
        X.rose(fine, 'petale', (0, -0.214, 0), (0, -1.0, 0), 0.034, 7, ((3, 0.55, 1.0), (4, 0.80, 0.90), (5, 1.0, 0.72)))
        K.dome(b, 'lueur_coeur', (0, -0.226, 0), (0, -1.0, 0), 0.0125, 1.2, 8, 2)
        for k in range(5):
            a = k / 5 * math.tau
            K.leaf(fine, 'ronce_feuille', (0.010 * math.sin(a), -0.204, 0.010 * math.cos(a)), (math.sin(a), -0.75, math.cos(a)), (math.sin(a), 0.9, math.cos(a)), 0.032, 0.013, 0.2, random.Random(k), 0.2)
    w = epee(garde, pommeau, half=0.050, edge=lambda y: (1.0 - 0.16 * (y - 0.105)) + 0.52 * max(0.0, 1 - abs(y - 0.212) / 0.036) * (y < 0.2125) + 0.30 * max(0.0, 1 - abs(y - 0.300) / 0.028) * (y < 0.3005), marks=(0.176, 0.194, 0.2122, 0.2132, 0.272, 0.3002, 0.3012))
    X.ronces(w)
    fleurs(w)
    w.paint(metal_lame=lame_gravee, cuir_prise=E.cuir((40, 26, 20), (96, 62, 43), seed=3), metal_ronce=acier(0.25, 0.8, 6, light=(98, 98, 104)), metal_epine=acier(0.10, 1.0, 7, light=(150, 150, 156)))
    return w


def ecu_ronce(r=0.312):
    """Bouclier tressé de ronces vivantes autour d'une grande rose dont le cœur couve."""
    w = Perso('bouclier')
    b, fine = L.Kitbag(), L.Kitbag()
    dome_ = 0.17
    z = lambda q: -r * dome_ * (1 - (q / r) ** 2)
    R.rond(b, 'osier', r, dome_, 0.014, 0.0, None, None, 6, 26)
    a = np.linspace(0, math.tau, 73)
    for ph, seed in ((0.0, 3), (math.tau / 3, 4), (2 * math.tau / 3, 5)):
        tw = 9 * a + ph
        P = np.stack([(r + 0.004 + 0.0125 * np.cos(tw)) * np.sin(a), (r + 0.004 + 0.0125 * np.cos(tw)) * np.cos(a), 0.0125 * np.sin(tw)], 1)
        X.ronce(b, P, 0.0105, seed, fine, n=54, sides=4, bout=0.97, gap=0.056, long=0.028, foliage=0.42, size=0.050, dehors=lambda q: q * (1, 1, 0.3) + (0, 0, -0.10))
    for k in range(6):   # cannes en tourbillon, du cœur au bord
        s0 = k / 6 * math.tau
        P = [((0.080 + (r - 0.085) * t) * math.sin(s0 + 1.15 * t), (0.080 + (r - 0.085) * t) * math.cos(s0 + 1.15 * t), z(0.080 + (r - 0.085) * t) - 0.012 - 0.006 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 7)]
        X.ronce(b, P, 0.0100, 11 + k, fine, n=13, bout=0.6, gap=0.030, long=0.022, foliage=0.095, size=0.054, dehors=lambda q: np.array([q[0], q[1], -0.5]))
    c = np.array([0, 0, z(0) - 0.006])
    X.rose(fine, 'petale_grand', c, (0, 0, -1.0), 0.138, 8, GRANDE_ROSE, fin=True)
    K.dome(b, 'lueur_coeur', c + (0, 0, -0.020), (0, 0, -1.0), 0.034, 0.9, 12, 3)
    w.bag('bouclier', b, 46)
    w.bag('bouclier', fine, 40, False)
    X.ronces(w)
    fleurs(w)

    def osier(t):
        """Tresse d'écorce : brins qui passent dessus, puis dessous, des montants rayonnants."""
        x, y = t.P[:, 0], t.P[:, 1]
        d, a_ = np.hypot(x, y), np.arctan2(x, y)
        row, col = d / 0.0165, a_ / math.tau * 27
        k = np.floor(row)
        over = np.sin((col + (k % 2)) * math.pi)
        ring_ = np.sqrt(np.clip(1 - (2 * (row % 1) - 1) ** 2, 0, 1)) * (0.55 + 0.45 * over)
        post = np.sqrt(np.clip(1 - ((((col + 0.5) % 1) - 0.5) / 0.20) ** 2, 0, 1)) * (0.55 - 0.45 * over)
        high = np.maximum(ring_, post)
        n = L.pmap(lambda q: L.gnoise(q, 3), np.stack([a_ * 40, row * 9, x * 0], 1).astype(F))
        c = L.mix((22, 15, 11), (104, 72, 46), np.clip(high * (0.85 + 0.25 * n), 0, 1))
        return L.mix(c, (60, 66, 40), L.step(0.10, 0.45, L.pmap(lambda q: L.fbm(q, 9, 3, 5), t.P)) * 0.35), 0.0040 * high
    w.paint(osier=osier, cuir_enarme=E.cuir((36, 24, 19), (86, 58, 41)))
    w.tile(petale_grand=T.Swatch(X.petale_tile((214, 62, 18), (112, 12, 16), (50, 6, 12), 5), 0.110, 0.120, 1.6, unit=True))
    return w


# --- 15.2 : le baron Suaire -------------------------------------------------------------------

LEAD = dict(dark=(30, 31, 36), light=(112, 113, 120))


def cage(x, y):
    """Cage thoracique repoussée dans le plomb, vue de face (x >= 0) : (os, creux), de 0 à 1."""
    bone = L.step(0.0165, 0.0105, x) * L.step(1.120, 1.132, y) * L.step(1.372, 1.360, y)           # sternum
    notch = 0.35 * np.exp(-(((y - 1.332) / 0.0040) ** 2)) + 0.25 * np.exp(-((((y - 1.13) / 0.036) % 1 - 0.5) / 0.10) ** 2)
    bone = bone * (1 - notch * L.step(1.125, 1.135, y))
    for k in range(7):
        y0 = 1.342 - 0.0335 * k
        line = y0 + 0.018 * np.sin(np.clip(x / 0.085, 0, 1) * math.pi) * (0.4 + 0.12 * k) - 2.3 * np.maximum(x - 0.035, 0) ** 2 - 0.10 * x
        half = 0.0098 - 0.0004 * k
        start = 0.0 if k < 5 else 0.030 + 0.030 * (k - 5)
        bone = np.maximum(bone, np.sqrt(np.clip(1 - ((y - line) / half) ** 2, 0, 1)) * L.step(start - 0.002, start + 0.010, x) * L.step(0.205 - 0.010 * k, 0.180 - 0.012 * k, x))
    bone = np.maximum(bone, np.sqrt(np.clip(1 - ((y - 1.388 - 0.16 * x + 0.004 * np.sin(x * 45)) / 0.0095) ** 2, 0, 1)) * L.step(0.012, 0.024, x) * L.step(0.175, 0.160, x))   # clavicule
    spine = np.clip(1 - (x / 0.0165) ** 2, 0, 1) ** 0.5 * (0.45 + 0.55 * np.clip(np.sin((y - 0.995) / 0.0255 * math.tau), 0, 1) ** 0.6) * L.step(1.122, 1.112, y)
    bone = np.maximum(bone, spine)
    chest = L.step(1.098 - 0.30 * np.maximum(x - 0.02, 0), 1.112 - 0.30 * np.maximum(x - 0.02, 0), y) * L.step(1.405, 1.385, y) * L.step(0.205, 0.185, x)
    return bone.astype(F), (np.maximum(chest, L.step(0.034, 0.020, x) * L.step(1.12, 1.10, y)) * (1 - bone)).astype(F)


def plomb(seed=5, bones=None, **more):
    """Plomb de cercueil : mat, bosselé, os polis par les mains ; bones(points) -> (os, creux)."""
    base = dict(LEAD, rust=0.05, polish=0.62, dents=0.9, scratch=0.6)
    base.update(more)

    def paint(t):
        c, h = E.acier(t, seed=seed, **base)
        bloom = L.pmap(lambda q: L.fbm(q, 15, 4, seed + 3), t.P)
        c = L.mix(c, (128, 130, 130), L.step(0.10, 0.45, bloom) * 0.30)                       # blanc de plomb
        if bones is not None:
            os_, pit = bones(t.P)
            c = L.mix(c, (22, 21, 25), pit * 0.66)
            c = L.mix(c, L.mix((92, 90, 88), (158, 154, 146), np.clip(0.35 + 0.65 * os_ + 0.4 * bloom, 0, 1)), L.step(0.02, 0.30, os_) * 0.80)
        return c, h
    return paint


def plaque(rows, size, low=(70, 50, 26), high=(178, 136, 72), seed=3, flip=1.0, bold=True, frame=0.0045):
    """Plaque de laiton gravée, sur une habits.coque (S vers le bas, V vers la droite, en mètres)."""
    read = Z.lire(Z.lignes(rows, (int(size[0] * 4000), int(size[1] * 4000)), bold=bold, margin=0.12), size[0], size[1], (0.0, size[1] / 2))

    def paint(t):
        c, h = E.laiton(t, low, high, seed=seed, verdigris=0.25, polish=0.45)
        ink = read(t.V * flip, t.S)
        edge = L.step(frame + 0.0022, frame + 0.0014, np.abs(t.G - 1 - frame - 0.0010)) * L.step(frame, frame + 0.0006, t.G - 1) * (t.G < 1.9)
        on = np.maximum(ink, edge * 0.8)
        return L.mix(c, (30, 21, 13), on * 0.92), h - 0.0009 * on
    return paint


def panneau(bag, mat, centre, normal, size, thick=0.004, up=(0, 1, 0), nails=None, bow=0.0):
    """Petite plaque rectangulaire posée devant une surface, à lire de face."""
    M_ = X.repere(normal, up)
    c = np.asarray(centre, float)
    G = np.array([[c + M_ @ np.array([x, y, bow * (x / size[0] * 2) ** 2]) for x in np.linspace(size[0] / 2, -size[0] / 2, 5)] for y in (size[1] / 2, 0.0, -size[1] / 2)])
    H.coque(bag, mat, G, thick, np.tile(L.unit(np.asarray(normal, float)), (3, 5, 1)))
    if nails:
        for i in (0, 2):
            for j in (0, 4):
                q = G[i, j] * 0.90 + c * 0.10
                K.dome(bag, nails, q + L.unit(np.asarray(normal, float)) * 0.0005, normal, 0.0050, 0.6, 6, 1)
    return G


def cire(bag, mat, center, radii, at, seed=1, count=4, long=0.055, r=0.0062):
    """Cire qui coule d'une bougie sur une calotte (ellipsoïde center, radii) : flaque et coulures."""
    rnd = random.Random(seed)
    c, k = np.asarray(center, float), np.asarray(radii, float)
    on = lambda q, out=0.0: c + (q - c) / np.linalg.norm((q - c) / k) + L.unit((q - c) / k / k) * out
    a = on(np.asarray(at, float))
    n = L.unit((a - c) / k / k)
    K.dome(bag, mat, a - n * 0.002, n, 0.0205, 0.34, 9, 2)
    down = L.unit(np.array([0, -1.0, 0]) + n * n[1])
    side = np.cross(n, down)
    for j in range(count):
        b = (j - (count - 1) / 2) * 0.62 + rnd.uniform(-0.2, 0.2)
        w = down * math.cos(b) + side * math.sin(b)
        ln = long * rnd.uniform(0.55, 1.25)
        P = [on(a + w * (0.008 + ln * t) + down * ln * 0.35 * t * t, 0.0016) for t in (0.0, 0.35, 0.7, 1.0)]
        L.tube(bag, mat, P, [r * 1.05, r * 0.72, r * 0.62, r * 0.92], 5, n=7, flat=0.72)


def grille_cimetiere(bag, mat, hood, y0=1.722, count=13, high=0.105, lift=0.006, tilt=0.0, seed=4):
    """Couronne taillée dans la grille d'un cimetière : deux lisses et des barreaux à fer de lance."""
    rnd = random.Random(seed)
    center = np.array([0, 0, 0.018])
    ring = lambda y, out: np.array([H._around(hood, y - 0.010 * math.cos(a), a, (0, 0.018), out) for a in np.arange(30) / 30 * math.tau])
    base = K.smooth_line(ring(y0, lift), 3, True)
    rim = lambda up: np.array([[q[0], y0 + up + 0.010 * -math.cos(math.atan2(q[0], -(q[2] - 0.018))), q[2]] for q in base])
    for up in (0.004, 0.044):
        R.cercle(bag, mat, rim(up), 0.0125, 0.0050, (0, 1.0, 0))
    loop = np.concatenate([base, base[:1]])
    for k in range(count):
        a = (k + 0.5) / count * math.tau
        i = a / math.tau * 30
        q = loop[int(i)] * (1 - i % 1) + loop[int(i) + 1] * (i % 1)
        w = L.unit((q - center) * (1, 0, 1))
        front = (1 - math.cos(a)) / 2                     # 0 devant, 1 derrière
        top = high * (1.0 - 0.22 * front) * (1.0 if k % 2 else 0.80)
        lean = np.array([0.0, 0.0, 0.0])
        if k == 3:
            top *= 0.42                                    # barreau cassé
        if k == 10:
            lean = np.cross(w, (0, 1, 0)) * 0.030 + w * 0.012   # barreau tordu
        foot = q * (1, 0, 1) + (0, y0 - 0.016 - 0.010 * math.cos(a), 0) + w * 0.0055
        mid, tip = foot + (0, 0.066, 0) + w * 0.003, foot + np.array([0, 0.016 + top, 0]) + w * 0.014 + lean
        L.tube(bag, mat, [foot, mid, tip], [0.0060, 0.0056, 0.0050], 4, n=5)
        if k == 3:
            continue
        d = L.unit(tip - mid)
        s = L.unit(np.cross(d, w))
        L.tube(bag, mat, [tip - d * 0.004, tip + d * 0.009, tip + d * 0.022, tip + d * 0.052], [0.0050, 0.0135, 0.0105, 0.0006], 4, n=4, flat=0.42, up=w)
        if k % 2:
            for e in (-1, 1):                             # crosses de fleur de lis
                L.tube(bag, mat, [tip - d * 0.004, tip + s * e * 0.013 + d * 0.008, tip + s * e * 0.021 + d * 0.002, tip + s * e * 0.018 - d * 0.008], [0.0036, 0.0040, 0.0034, 0.0022], 4, n=6)


def sablier(bag, at, high=0.150, r=0.040, seed=1):
    """Sablier à trois colonnes ; le sable luit. at : le centre."""
    c, h = np.asarray(at, float), high / 2
    for s in (-1, 1):
        R.tourne(bag, 'bois_sablier', [(0.0, s * h + 0.0055), (r * 0.80, s * h + 0.0055), (r * 1.10, s * h + 0.0030), (r * 1.10, s * h - 0.0040), (r * 0.86, s * h - 0.0060), (0.0, s * h - 0.0060)], 14, c, 1, 1, 0.0)
        g = h - 0.006
        if s > 0:   # en haut : sable en entonnoir, verre au-dessus
            R.tourne(bag, 'metal_verre', [(r * 0.70, g), (r * 0.80, g * 0.80), (r * 0.76, g * 0.56)], 12, c, 1, 1, 0.0)
            R.tourne(bag, 'lueur_sable', [(r * 0.76, g * 0.56), (r * 0.58, g * 0.34), (r * 0.24, g * 0.12), (r * 0.09, 0.0)], 12, c, 1, 1, 0.0)
        else:
            R.tourne(bag, 'metal_verre', [(r * 0.09, 0.0), (r * 0.24, -g * 0.12), (r * 0.58, -g * 0.34), (r * 0.76, -g * 0.52)], 12, c, 1, 1, 0.0)
            R.tourne(bag, 'lueur_sable', [(r * 0.76, -g * 0.52), (r * 0.80, -g * 0.80), (r * 0.70, -g)], 12, c, 1, 1, 0.0)
    for k in range(3):
        a = (k + 0.25) / 3 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)]) * r * 0.96
        L.tube(bag, 'metal_laiton', [c + w + (0, -h, 0), c + w * 0.97 + (0, -h * 0.4, 0), c + w * 0.90, c + w * 0.97 + (0, h * 0.4, 0), c + w + (0, h, 0)], [0.0050, 0.0036, 0.0052, 0.0036, 0.0050], 5, n=9)


def deux():
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(27)
    body = C.tronc(carrure=1.05, poitrine=1.02, taille=0.95, voute=0.22)
    _, gown = H.couche(B.jupe(body.copy(), 0.95, 0.405, (0.186, 0.152), (0.288, 0.264), 12, 0.018, 5, slit=0.30, back=0.10, jag=0.050), None, 0.012, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.006, 7, 3), mesh=False)
    B.haut_bas(p, gown, 'soutane', 'velours_noir', (420, 1900), weight=sous(0.405, 0.262))
    # Cuirasse de plomb : une cage thoracique repoussée au marteau
    front = lambda q: L.step(0.03, -0.03, q[:, 2])

    def ribs(q, n):
        os_, pit = cage(np.abs(q[:, 0]), q[:, 1])
        return (0.0064 * os_ - 0.0022 * pit) * front(q)
    shell, jf, inside = R.plastron(gown, 0.0026, 0.004, 0.009, 0.962, 0.100, 0.110, 0.016, keel=0.0, rim=0.0, relief=ribs, name='cuirasse', mat='metal_cage', tris=3000, bombe=0.006)
    p.put('torse', shell)
    top = H.union(gown, jf)
    bag, fine = L.Kitbag(), L.Kitbag()
    R.ourler(bag, 'metal_plomb', jf, inside, None, r=0.0058)
    # Linceul : longue cape en lambeaux, pèlerine
    H.cape(bag, 'toile_suaire', 1.436, 0.285, 1.30, None, 0.246, 0.118, (0.152, 0.292), 13, 27, 8, 0.036, 0.0065, 0.170, 5, (0.0, 0.026))
    H.mantelet(bag, 'toile_suaire', top, lambda a: 1.318 - 0.045 * (1 - math.cos(a)) / 2, 0.46, 0.66, 1.476, 7, 29, 0.013, 0.0075, folds=10, fold=0.011, flare=0.014, jag=lambda u: 0.22 * abs(math.sin(u * 29)) * (0.4 + 0.6 * abs(math.sin(u * 11.1))), seed=6)
    # Plaque de laiton pendue à deux chaînes
    c = np.asarray(top.front(0.0, 1.030), float) + (0, 0, -0.020)
    panneau(bag, 'metal_ci_git', c, (0, 0.06, -1.0), (0.178, 0.092), 0.0045, nails='metal_laiton', bow=0.012)
    for s in (-1, 1):
        q = np.asarray(top.front(s * 0.112, 1.180), float) + (0, 0, -0.012)
        K.dome(bag, 'metal_laiton', q + (0, 0.004, 0.004), (0, 0, -1.0), 0.0120, 0.6, 9, 1)
        K.chain(bag, 'metal_laiton', [c + (s * 0.080, 0.040, 0.004), (c + (s * 0.080, 0.04, 0) + q) / 2 + (0, 0, -0.006), q + (0, 0, -0.006)], 0.0250, 0.0034, None, 8, 4)
    p.bag('torse', bag, 44)
    # Hanches : écharpe rouge à franges d'or, dalles de plomb, sablier, trousseau
    low = L.Kitbag()
    sash = K.strap(low, 'drap_rouge', gown, K.ring(gown, 0.945, 44), 0.092, 0.012, lift=0.004, n=44, closed=True, smooth=4)
    for a, lo, w, sd in ((-0.20, 0.560, 0.105, 3), (-0.44, 0.640, 0.090, 8)):
        G, N = H.pan(low, 'drap_rouge', gown, a, 0.930, lo, w, 0.020, 0.022, 9, 5, 0.006, 0.010, 1.10, 0.0, sd)
        K.fringe(low, 'frange_or', gown, G[-1] + N[-1] * 0.001, 0.045, 0.012, 2, jag=0.75, sway=0.04, seed=sd, puff=0.004, normals=N[-1], way=(0, -1.0, 0))
    k = int(np.argmin(np.abs(np.arctan2(sash[0][:, 0], -sash[0][:, 2]) + 0.32)))
    K.ball(low, 'drap_rouge', sash[0][k] + sash[1][k] * 0.012, 0.030, rows=6, sides=10, squash=0.8)
    for a, sd in ((0.62, 1), (1.24, 2), (1.92, 3), (-1.02, 4), (-1.60, 5), (-2.22, 6)):   # dalles gravées d'une croix
        G, N = H.pan(low, 'metal_dalle', gown, a, 0.905, 0.640, 0.140, 0.016, 0.018, 7, 5, 0.0065, 0.0, 0.80, 0.0, sd, point=0.0)
        L.tube(low, 'metal_plomb', np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1]]) + 0.0, 0.0052, 5, n=20)
        for j in (1, 3):
            K.dome(low, 'metal_laiton', G[0, j] - (0, 0.014, 0) + N[0, j] * 0.001, N[0, j], 0.0066, 0.6, 7, 1)
    a = 0.94
    w = np.array([math.sin(a), 0, -math.cos(a)])
    hook = np.asarray(gown.around(0.930, a), float) + w * 0.026
    at = np.asarray(gown.around(0.745, a), float) * (1, 0, 1) + np.array([0, 0.745, 0]) + w * 0.074
    sablier(low, at)
    for e in (-1, 1):
        s_ = np.cross(w, (0, 1.0, 0)) * e
        K.chain(low, 'metal_laiton', [at + (0, 0.082, 0) + s_ * 0.030, (at + hook) / 2 + (0, 0.050, 0) + s_ * 0.022, hook + s_ * 0.006], 0.0230, 0.0032, None, 8, 4)
    p.bag('bassin', low, 44)
    # Bras : manches de velours, spalières de plomb où brûlent des cierges, canons aux os gravés
    arm = B.manche(p, gros=1.02, ampleur=0.012, amp=0.008, mat='velours_noir', room=0.05, tris=650)
    b, wax = L.Kitbag(), L.Kitbag()
    centre, radii = np.array([0.004, 0.006, 0.0]), np.array([0.124, 0.112, 0.128])
    R.spaliere(b, 'metal_plomb', arm, tuple(radii), tuple(centre), (0.80, 0.60, 0.0), 2, 0.0046, 'metal_plomb', 'metal_laiton')
    for d, high, r, sd in (((0.10, 1.0, -0.30), 0.085, 0.0150, 1), ((0.55, 0.92, 0.02), 0.058, 0.0165, 2), ((0.06, 1.0, 0.36), 0.066, 0.0140, 3), ((0.62, 0.80, -0.52), 0.034, 0.0150, 4)):
        d = np.asarray(d, float)
        foot = centre + d / np.linalg.norm(d / radii)
        cire(wax, 'cire', centre, radii + 0.001, foot, sd, 4, 0.062)
        X.bougie(wax, 'cire', 'meche', 'lueur_flamme', foot - (0, 0.004, 0), r, high, sd, (0, 1.0, 0), 1.45)
    p.bag('bras_d', b, 40)
    p.bag('bras_d', wax, 60)
    fore = B.avant_manche(p, gros=1.0, ampleur=0.008, amp=0.004, mat='velours_noir', tris=380)
    b = L.Kitbag()
    R.canon(b, 'metal_canon', fore, (-0.050, -0.095, -0.145, -0.190), 0.007, 'metal_plomb', 0.0036, flare=0.010)
    R.coudiere(b, 'metal_plomb', 0.068, 0.0036, 'metal_plomb')
    p.bag('avant_bras_d', b, 44)
    B.main(p, gros=1.04, gant=True, tris=1000)
    B.jambes(p, 1.0, 'velours_noir', haut=-0.060, revers=0.0, sangles=3, metal='metal_laiton', ampleur=0.010, tris=(560, 700, 750))
    # Tête : masque de crâne, barbe grise, capuche de linceul, grille de cimetière en couronne
    v = V.Visage(largeur=0.97, longueur=1.08, machoire=0.92, menton=1.02, pommettes=1.20, joues=-0.85, nez=0.72, nez_large=0.86, arcade=0.95, rides=1.0, ouvert=0.42, tombe=0.16, levres=0.62, sourire=0.50, oreilles=0.9, poches=0.8)
    p.put('tete', v.skin(tris=2400))
    eyes = L.Kitbag()
    v.eyes(eyes)
    p.bag('tete', eyes, 80)
    s_ = v.t['echelle']
    m = H.reprise(v.f, np.minimum(v.at(-0.085, -0.075, 0.150), v.at(0.085, 0.100, 0.0)), np.maximum(v.at(-0.085, -0.075, 0.150), v.at(0.085, 0.100, 0.0)), 0.0022, 0.0060)
    hm = V.A.Local(m, V.ORIGIN, 0.0, s_)
    hm.ell((0, -0.016, 0.0990), (0.0185, 0.0300, 0.0145), 0.012)                                                   # le nez disparaît sous l'os
    hm.path([(-0.060, 0.006, 0.066), (-0.048, 0.022, 0.092), (-0.022, 0.0235, 0.106), (0, 0.0175, 0.1085), (0.022, 0.0235, 0.106), (0.048, 0.022, 0.092), (0.060, 0.006, 0.066)], [0.007, 0.0085, 0.0090, 0.0080, 0.0090, 0.0085, 0.007], 0.010, 30)
    hm.path([(-0.070, -0.010, 0.040), (-0.058, -0.021, 0.074), (-0.036, -0.0285, 0.0955)], [0.0070, 0.0088, 0.0080], 0.008, 16, both=True)   # pommettes
    hm.ell((0, -0.0460, 0.0905), (0.0300, 0.0165, 0.0185), 0.014)
    hm.ell((0.0325, 0.0010, 0.1160), (0.0205, 0.0180, 0.0400), 0.004, (0.0, 0.10, -0.12), 'cut', both=True)       # orbites
    hm.ell((0.0060, -0.0265, 0.1200), (0.0062, 0.0128, 0.0200), 0.003, (0.0, 0.0, 0.26), 'cut', both=True)       # nez
    hm.ell((0.0530, -0.0470, 0.0830), (0.0150, 0.0150, 0.0220), 0.010, None, 'cut', both=True)                    # creux sous la pommette
    for k in range(5):
        x = 0.0042 + 0.0081 * k
        f_ = 0.1080 - 9.0 * x * x
        for e in (-1, 1):
            hm.ell((e * x, -0.0605 + 0.0010 * (k == 2), f_), (0.0039, 0.0088 + 0.0014 * (k == 2), 0.0040), 0.0010)
    for line, w in (([(0.012, 0.080, 0.09), (0.018, 0.062, 0.10), (0.010, 0.050, 0.11), (0.020, 0.036, 0.11)], 0.0030), ([(0.018, 0.062, 0.10), (0.032, 0.056, 0.10), (0.040, 0.044, 0.09)], 0.0022), ([(-0.046, -0.030, 0.09), (-0.040, -0.040, 0.09), (-0.046, -0.052, 0.08)], 0.0022)):
        hm.stroke(line, w, 0.0024, 0.0003, 0.7, 20, 0.0012, 3)
    o = np.asarray(V.ORIGIN, float)
    m.shape(lambda X_, Y, Z_: np.maximum(np.maximum((Z_ - F(o[2])) + F(0.030 * s_), F(o[1] - 0.0720 * s_) - Y + F(5.0) * (X_ ** 2)), Y - F(o[1] + 0.092 * s_)), [a[0] for a in m.ax], [a[-1] for a in m.ax], 0.003, 'keep')
    mask = m.object('masque', 'os_masque', 2300, lambda q: np.where(q[:, 1] < o[1] - 0.02, 0.5, 1.0))
    p.put('tete', mask)
    beard, bf = Q.masse([(np.array([v.at(0, -0.085, 0.080), v.at(0.004, -0.150, 0.092), v.at(0.022, -0.215, 0.100), v.at(0.030, -0.275, 0.094)]), [0.026, 0.026, 0.018, 0.004]), (np.array([v.at(0, -0.085, 0.080), v.at(-0.006, -0.145, 0.092), v.at(-0.024, -0.200, 0.102), v.at(-0.028, -0.245, 0.100)]), [0.026, 0.025, 0.016, 0.004]),
                        (np.array([v.at(-0.046, -0.070, 0.045), v.at(-0.030, -0.100, 0.070), v.at(0, -0.112, 0.082), v.at(0.030, -0.100, 0.070), v.at(0.046, -0.070, 0.045)]), [0.010, 0.017, 0.020, 0.017, 0.010])], 'barbe', 'poil_barbe', 900, 0.0030, lock=30, seed=3)
    p.put('tete', beard)
    hood, hf = capuche('capuche', 'toile_suaire', 1500, top=1.798, half=0.128, back=0.158, tip=((0, 1.720, 0.120), (0, 1.700, 0.180), (0, 1.640, 0.215)), tip_r=(0.068, 0.040, 0.012), rim=((1.36, -0.120), (1.47, -0.112), (1.56, -0.080), (1.65, -0.082), (1.72, -0.112), (1.82, -0.140)), amp=0.009, seed=3)
    p.put('tete', hood)
    b = L.Kitbag()
    grille_cimetiere(b, 'metal_grille', hf)
    p.bag('tete', b, 42)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.030) | (q[:, 1] > 1.735))
    # --- Peinture
    shroud = lambda t: toile_de_sac((78, 70, 60), (158, 146, 128), 5, thread=0.0042, mud=(0.70, 0.36))(t)

    def velours(t):
        c, h = E.drap(t, (16, 13, 19), (52, 44, 58), 3, weave=0.0018, dirt=0.35, worn=0.6, mud=(0.62, 0.42), dirt_color=(44, 34, 28))
        return c, h

    def dalle(t):   # croix pattée gravée dans chaque dalle (S vers le bas, V en travers)
        c, h = plomb(9)(t)
        v_, s0 = np.abs(t.V), np.abs(t.S - 0.105)
        on = np.maximum(L.step(0.0012, -0.0012, v_ - 0.0065 - 0.10 * np.abs(t.S - 0.105)) * (np.abs(t.S - 0.125) < 0.080), L.step(0.0012, -0.0012, s0 - 0.0065 - 0.10 * v_) * (v_ < 0.042)) * (t.G < 1.9)
        return L.mix(c, (24, 23, 27), on * 0.75), h - 0.0012 * on

    def os_grave(t):   # radius et cubitus en relief sur le canon
        a, y = np.arctan2(t.P[:, 0], -(t.P[:, 2] + 0.012)), t.P[:, 1]
        hit = np.zeros(len(t), F)
        for a0 in (1.05, 1.95):
            u = np.abs(np.angle(np.exp(1j * (a - a0)))) * 0.052
            half = 0.0062 + 0.0040 * np.exp(-(((y + 0.062) / 0.010) ** 2)) + 0.0036 * np.exp(-(((y + 0.180) / 0.009) ** 2))
            hit = np.maximum(hit, np.sqrt(np.clip(1 - (u / half) ** 2, 0, 1)) * L.step(-0.194, -0.188, y) * L.step(-0.048, -0.054, y))
        pit = L.step(1.05, 0.90, np.abs(np.angle(np.exp(1j * (a - 1.5)))))
        return plomb(8, lambda q: (hit.astype(F), (pit * (1 - hit) * 0.8).astype(F)))(t)

    def os_vieux(t):
        c, h = M.ossuary(t, (84, 72, 54), (186, 172, 142), 4, stain=(86, 64, 40), crack=0.8)
        deep = L.step(0.55, 0.20, t.O)
        return L.mix(c, (26, 20, 16), deep * 0.55), h
    brass = lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.3)
    p.paint(velours_noir=velours, toile_suaire=shroud, drap_rouge=ROUGE, metal_cage=plomb(5, lambda q: [k * front(q) for k in cage(np.abs(q[:, 0]), q[:, 1])]), metal_plomb=plomb(6), metal_dalle=dalle, metal_canon=os_grave, metal_laiton=brass,
            metal_ci_git=plaque([('CI-GÎT', 1.25), ('LE BARON SUAIRE', 0.80), ('MORT PLUSIEURS FOIS', 0.55)], (0.178, 0.092)), metal_grille=acier(0.55, 0.65, 8, dark=(16, 16, 18), light=(70, 70, 76)), metal_verre=lambda t: (L.mix((26, 44, 44), (150, 186, 178), L.step(0.1, 0.9, np.abs(t.N[:, 2] * 0.7 + t.N[:, 0] * 0.7)) ** 2), np.zeros(len(t), F)),
            lueur_sable=lambda t: (L.mix((26, 122, 40), (130, 232, 92), np.clip(0.5 + 0.8 * L.gnoise(t.P * 420, 3), 0, 1)), np.zeros(len(t), F)), bois_sablier=lambda t: M.timber(t, (34, 20, 15), (88, 54, 36), 3, axis=1), cire=lambda t: (L.mix((150, 128, 96), (212, 192, 158), np.clip(0.55 + 0.45 * t.N[:, 1] + 0.3 * L.fbm(t.P, 40, 2, 3), 0, 1)), np.zeros(len(t), F)), meche=E.uni((20, 16, 14)),
            os_masque=os_vieux, poil_barbe=E.poil((58, 54, 50), (122, 116, 108), (176, 170, 160), seed=2), cuir_gant=E.cuir((22, 18, 18), (62, 50, 46), seed=6), cuir_botte=B.cuir_botte((26, 20, 18), (68, 52, 42)), cuir_sangle=E.cuir((26, 20, 18), (66, 48, 38), width=0.022), cuir_semelle=E.cuir((22, 18, 16), (52, 40, 32)))
    p.tile(lueur_flamme=T.Swatch(E.flamme_tile((255, 176, 70), (240, 104, 20), (190, 44, 8)), 0.034, 0.030, 1.0, unit=True), frange_or=T.Swatch(M.strand_tile((70, 46, 20), (150, 108, 48), (204, 162, 92), 4, 22, wave=0.02, gap=0.5), 0.06, 0.12, 1.4, unit=True))
    p.finesse('torse_metal_ci_git', 2.8)
    p.finesse('masque', 1.8)
    B.peindre_tete(p, v, 'pale', (150, 170, 176), 0.9, seed=5, stubble=0.5, stubble_color=(110, 106, 100), brow=(120, 112, 102), brow_thick=0.6, dirt=0.35, ruddy=0.45, eye_shadow=0.95, lips=0.8)
    return p, epee_croix(), ecu_cercueil()


def epee_croix():
    """Garde en croix de cimetière, crâne au pommeau, une épitaphe gravée le long de la lame."""
    def garde(b, fine):
        L.tube(b, 'metal_grille', [(-0.108, 0.098, 0), (0.0, 0.098, 0), (0.108, 0.098, 0)], [0.0108, 0.0128, 0.0108], 4, n=5)
        for s in (-1, 1):
            for d in ((s * 0.0130, 0, 0), (s * 0.001, 0.0140, 0), (s * 0.001, -0.0140, 0)):
                K.ball(b, 'metal_grille', np.array([s * 0.118, 0.098, 0]) + d, 0.0125, rows=5, sides=8)
        a = np.arange(20) / 20 * math.tau
        K.closed_tube(b, 'metal_grille', [(0.0440 * math.sin(q), 0.098 + 0.0440 * math.cos(q), 0.0) for q in a], 0.0072, 5, (0, 0, 1))
        for s in (-1, 1):
            K.dome(b, 'metal_laiton', (0, 0.098, s * 0.0125), (0, 0, s), 0.0150, 0.5, 10, 2)

    def pommeau(b, fine):
        L.tube(b, 'metal_grille', [(0, -0.190, 0), (0, -0.206, 0)], [0.0170, 0.0190], 8, n=3)
    w = epee(garde, pommeau, half=0.050)
    w.put('arme', X.crane('pommeau', 'os_pommeau', 620, (0, -0.232, 0.004), X.repere((0, -0.55, -0.85), (0, -0.85, 0.55)), 0.44))
    read = Z.lire(Z.lignes([('REPOSE  EN  PAIX', 1.0)], (2048, 128), gap=0.92, margin=0.02), 0.620, 0.0270, (0.560, 0.0))

    def lame(t, half=0.050):
        c, h = E.fil(t, (32, 33, 38), (136, 139, 146), seed=6, long=1.04, rust=0.12)
        x = np.mod(t.V, 2.04 * half) - 1.02 * half
        ink = read(t.S, np.where(t.V < 2.04 * half, -x, x))
        return L.mix(c, (16, 14, 16), ink * 0.88), h - 0.0007 * ink
    w.paint(metal_lame=lame, cuir_prise=E.cuir((24, 19, 18), (66, 52, 46), seed=3), metal_grille=acier(0.45, 0.8, 8, dark=(18, 18, 20), light=(84, 84, 90)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.2),
            os_pommeau=lambda t: M.ossuary(t, (92, 80, 60), (190, 176, 146), 4, crack=0.6))
    w.finesse('lame', 1.7)
    return w


def ecu_cercueil():
    """Bouclier : un couvercle de cercueil, sa croix de fer et une plaque qui attend un nom."""
    w = Perso('bouclier')
    b = L.Kitbag()
    shape = lambda y: float(np.interp(y, [-0.450, 0.205, 0.375], [0.150, 0.290, 0.168]))
    bulge, keel = 0.040, 0.010
    z = lambda x: -bulge * (1 - (x / 0.335) ** 2) - keel * max(0, 1 - abs(x) / 0.06)
    R.ecu(b, 'bois_cercueil', shape, (0.375, -0.450), bulge, 0.018, 13, 9, 0.0, None, keel=keel)
    edge = [(shape(y) * s, y) for s, ys in ((1, np.linspace(0.375, -0.450, 9)), (-1, np.linspace(-0.450, 0.375, 9))) for y in ys]
    loop = np.array([(x, y, z(x) + 0.006) for x, y in edge])
    K.closed_tube(b, 'metal_grille', K.resample(loop, 44, True), 0.0100, 5)
    for k in range(30):   # clous de cercueil
        q = K.resample(np.array([(x * 0.925, y * 0.955 - 0.0015, 0) for x, y in edge], float), 30, True)[k]
        K.dome(b, 'metal_laiton', (q[0], q[1], z(q[0]) - 0.001), (q[0] * 0.8, 0, -1.0), 0.0078, 0.6, 7, 1)
    up = np.array([0, 0, -1.0])
    R.bande(b, 'metal_grille', np.array([(0, y, z(0) - 0.002) for y in np.linspace(0.325, -0.395, 9)]), up, 0.042, 0.0070)
    R.bande(b, 'metal_grille', np.array([(x, 0.150, z(x) - 0.004) for x in np.linspace(-0.205, 0.205, 9)]), up, 0.042, 0.0070)
    for x, y in ((0, 0.325), (0, -0.395), (0.205, 0.150), (-0.205, 0.150)):   # bouts trilobés
        for dx, dy in ((0.0, 0.020), (0.0, -0.020), (0.020, 0.0), (-0.020, 0.0)):
            if x * dx < 0 or (y - (0.150 if x else 0)) * dy < -1e-6 and not x:
                continue
            K.dome(b, 'metal_grille', (x + dx, y + dy, z(x + dx) - 0.003), (0, 0, -1.0), 0.0190, 0.36, 9, 1)
    a = np.arange(22) / 22 * math.tau
    K.closed_tube(b, 'metal_grille', [(0.098 * math.sin(q), 0.150 + 0.098 * math.cos(q), z(0.098 * math.sin(q)) - 0.004) for q in a], 0.0088, 5, (0, 0, -1.0))
    K.dome(b, 'metal_laiton', (0, 0.150, z(0) - 0.008), (0, 0, -1.0), 0.030, 0.55, 14, 2)
    panneau(b, 'metal_nom', (0, -0.105, z(0) - 0.0125), (0, 0, -1.0), (0.215, 0.112), 0.0050, nails='metal_laiton', bow=0.010)
    X.bougie(b, 'cire', 'meche', 'lueur_flamme', (-0.118, 0.385, z(0.118) + 0.010), 0.0155, 0.040, 3, (0, 1.0, 0), 1.35)
    w.bag('bouclier', b, 42)

    def bois(t):
        c, h = E.chene(t, (40, 25, 18), (112, 76, 50), pitch=0.115, seed=6, wet=0.45)
        n = L.pmap(lambda q: L.fbm(q, 10, 4, 5), t.P)
        earth = L.step(-0.20, -0.42, t.P[:, 1] + 0.10 * n)
        return L.mix(c, (62, 48, 36), earth * 0.75), h + 0.0008 * earth
    w.paint(bois_cercueil=bois, metal_grille=acier(0.50, 0.7, 8, dark=(18, 18, 20), light=(82, 82, 88)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.3), cuir_enarme=E.cuir((30, 22, 19), (74, 54, 42)),
            metal_nom=plaque([('ICI', 0.8), ('TON NOM', 1.25), ('. . . . . . . .', 0.45)], (0.215, 0.112), seed=5), cire=lambda t: (L.mix((150, 128, 96), (212, 192, 158), np.clip(0.55 + 0.45 * t.N[:, 1], 0, 1)), np.zeros(len(t), F)), meche=E.uni((20, 16, 14)))
    w.tile(lueur_flamme=T.Swatch(E.flamme_tile((255, 176, 70), (240, 104, 20), (190, 44, 8)), 0.034, 0.030, 1.0, unit=True))
    w.finesse('bouclier_metal_nom', 1.8)
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux}[CHOICE]())
