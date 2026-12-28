"""PNJ 15, chef de bandits : trois propositions d'Opus.
15.1 Dame Ronce ; 15.2 Le baron Suaire ; 15.3 Maître Nœud, le bourreau.
Chacun commande le bandit du même numéro (14.1 la forêt, 14.2 le cimetière, 14.3 le gibet)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import couture as J
import coiffes as Q
import gravures as Z
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V
from bandit import ROUGE, acier, baies, capuche, fer_hache, hache, sous, toile_de_sac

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
    p.paint(lueur_coeur=lambda t: (L.mix((206, 70, 12), (142, 24, 4), np.clip(t.S * 1.1, 0, 1)), np.zeros(len(t), F)))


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
    arm = B.manche(p, gros=1.0, femme=True, ampleur=0.011, amp=0.007, mat='laine_manteau', room=0.05, tris=700)
    # Corselet de cuir repoussé
    hide, jf, inside = R.plastron(coat, 0.0028, 0.003, 0.008, 0.955, 0.102, 0.110, 0.034, keel=0.002, rim=0.0, relief=lambda q, n: 0.0012 * L.fbm(q, 12, 3, 5), name='corselet', mat='cuir_corselet', tris=1900, bombe=0.0)
    p.put('torse', hide)
    top = H.union(coat, jf)
    bag, leaf = L.Kitbag(), L.Kitbag()
    R.ourler(bag, 'cuir_lisere', jf, inside, None, r=0.0056)
    # Cape rouge en lambeaux, et le col de la même étoffe
    H.cape(bag, 'drap_rouge', 1.436, 0.690, 1.42, None, 0.236, 0.100, (0.150, 0.252), 11, 25, 8, 0.036, 0.0065, 0.110, 7, (0.0, 0.026), over=top, high=1.345)
    J.pelerine(p, p.tout, 'mantelet', 'drap_rouge', (800, 330), lambda a: 1.322 - 0.030 * (1 - np.cos(a)) / 2, 1.474, (0.055, 0.125), 0.010, 0.010, 9, 0.0, J.lambeaux(0.030, 0.070, 4), H.union(p.tout, jf), cape=0.010)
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
    b, leaf = L.Kitbag(), L.Kitbag()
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
    B.jambes(p, 0.97, 'drap_braies', haut=-0.040, revers=0.048, sangles=1, metal='metal_laiton', ampleur=0.011, tris=(700, 760, 750))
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
        P = [np.array([0, y, 0.024]) + w * (1.0, 1, 1.10) * r for y, r in ((1.705, 0.066), (1.640, 0.084), (1.575, 0.088), (1.520, 0.092 + 0.016 * (abs(a) > 1.9)), (1.500 - 0.060 * (abs(a) > 1.9), 0.096 + 0.030 * (abs(a) > 1.9)))]
        paths.append((pousse(top, P, 0.030), [0.030, 0.036, 0.036, 0.032, 0.012]))
    p.put('tete', Q.masse(paths, 'criniere', 'poil_tete', 1000, 0.0038, lock=30, seed=4)[0])
    mane_, up, lines, wide = L.Kitbag(), [], [], []
    for j in range(34):   # d'une tempe à l'autre en passant par le dos : une grande mèche, une fine
        big = j % 2 == 0
        a = 1.10 + (j + 0.5) / 34 * (math.tau - 2.20)
        g = 1.10 + (j // 6 + 0.5) / 6 * (math.tau - 2.20)      # les pointes se rassemblent par paquets
        w, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        long, ph, turns = rnd.uniform(0.30, 0.36) + (-0.05 if j % 6 == 2 else 0.0 if big else 0.03), rnd.uniform(0, 6), rnd.uniform(8.0, 10.5)
        P = []
        for t in np.linspace(0, 1, 11):
            b = a + 0.62 * (g - a) * max(t - 0.45, 0) / 0.55
            d = np.array([math.sin(b), 0, -math.cos(b)])
            r = np.interp(t, [0, 0.16, 0.45, 0.75, 1], [0.072, 0.118, 0.130, 0.146, 0.164]) - 0.010 * (not big) + 0.010 * math.sin(turns * t + ph + 1.5) * t
            P.append(np.array([0, 1.726 - 0.012 * (j % 4 == 2) - long * t, 0.022]) + d * (1.0, 1, 1.12) * r + s * 0.022 * math.sin(turns * t + ph) * min(t * 2.5, 1))
        lines.append(K.smooth_line(pousse(top, pousse(hf, P, 0.003), 0.024 if big else 0.018), 1))
        up.append(L.unit(w + np.array([0, 0.25, 0])))
        wide.append(rnd.uniform(0.058, 0.074) if big else rnd.uniform(0.022, 0.032))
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
            poil_tete=E.lisse(E.poil((66, 18, 8), (92, 29, 12), (116, 42, 18), lambda q: np.stack([q[:, 0] * 8, np.minimum(-0.15, (q[:, 1] - 1.74) * 8), (q[:, 2] - 0.0) * 5], 1), seed=2)))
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
            c = L.mix(c, (24, 23, 27), pit * 0.56)
            c = L.mix(c, L.mix((66, 65, 67), (134, 131, 126), np.clip(0.15 + 0.80 * os_ + 0.5 * bloom, 0, 1)), L.step(0.02, 0.35, os_) * 0.66)
        return c, h
    return paint


def plaque(rows, size, low=(70, 50, 26), high=(178, 136, 72), seed=3, flip=1.0, bold=True, frame=0.0045):
    """Plaque de laiton gravée, sur une habits.coque (S vers le bas, V vers la droite, en mètres)."""
    read = Z.lire(Z.lignes(rows, (int(size[0] * 4000), int(size[1] * 4000)), bold=bold, margin=0.12), size[0], size[1], (0.0, size[1] / 2))

    def paint(t):
        c, h = E.laiton(t, low, high, seed=seed, verdigris=0.25, polish=0.45)
        ink = read(t.V * flip, t.S)
        d = np.minimum(np.minimum(t.S, size[1] - t.S), size[0] / 2 - np.abs(t.V))
        edge = L.step(0.0014, 0.0008, np.abs(d - frame)) * (t.G < 1.9)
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


def franges(bag, mat, row, normals, long=0.045, dents=9, seed=1, keep=0.62):
    """Frange cousue au bas d'un pan (row, normals : son dernier rang), des deux côtés. Tuile de brins."""
    rnd = np.random.default_rng(seed)
    n = dents * 2 + 1
    P = K.resample(np.asarray(row, float), n)
    N = L.unit(K.resample(np.asarray(normals, float), n))
    fall = long * np.where(np.arange(n) % 2 == 1, rnd.uniform(0.85, 1.15, n), keep)
    low = P - np.array([0, 1.0, 0]) * fall[:, None] + N * 0.004
    G = np.stack([P + (0, 0.004, 0), low])
    S, V_ = np.stack([np.zeros(n), fall / long]), np.linspace(0, 1, n)
    if np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]) @ N[0] < 0:
        G, S, V_, N = G[:, ::-1], S[:, ::-1], V_[::-1], N[::-1]
    bag.nappe(mat, G, S, V_)
    bag.nappe(mat, (G - N * 0.0012)[:, ::-1], S[:, ::-1], V_[::-1])


def cire(bag, mat, center, radii, at, seed=1, count=4, long=0.055, r=0.0062):
    """Cire qui coule d'une bougie sur une calotte (ellipsoïde center, radii) : flaque et coulures."""
    rnd = random.Random(seed)
    c, k = np.asarray(center, float), np.asarray(radii, float)
    on = lambda q, out=0.0: c + (q - c) / np.linalg.norm((q - c) / k) + L.unit((q - c) / k / k) * out
    a = on(np.asarray(at, float))
    n = L.unit((a - c) / k / k)
    K.dome(bag, mat, a - n * 0.002, n, 0.0240, 0.34, 10, 2)
    down = L.unit(np.array([0, -1.0, 0]) + n * n[1])
    side = np.cross(n, down)
    for j in range(count):
        b = (j - (count - 1) / 2) * 0.62 + rnd.uniform(-0.2, 0.2)
        w = down * math.cos(b) + side * math.sin(b)
        ln = long * rnd.uniform(0.55, 1.25)
        P = [on(a + w * (0.006 + ln * t) + down * ln * 0.35 * t * t, 0.0004) for t in (0.0, 0.30, 0.62, 0.88, 1.0)]
        L.tube(bag, mat, P, [r * 1.35, r * 0.95, r * 0.80, r * 1.10, r * 0.40], 6, n=8, flat=0.62, up=n)


def grille_cimetiere(bag, mat, hood, y0=1.748, count=13, high=0.105, lift=0.007, tilt=0.030):
    """Couronne taillée dans la grille d'un cimetière : deux lisses et des barreaux à fer de lance."""
    center = np.array([0, 0, 0.018])
    level = lambda a: y0 + tilt * math.cos(a)
    base = K.smooth_line(np.array([H._around(hood, level(a), a, (0, 0.018), lift) for a in np.arange(30) / 30 * math.tau]), 3, True)
    for up in (0.004, 0.044):
        R.cercle(bag, mat, base + np.array([0, up, 0]), 0.0125, 0.0050, (0, 1.0, 0))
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
        foot = q - (0, 0.016, 0) + w * 0.0055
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
    arm = B.manche(p, gros=1.02, ampleur=0.012, amp=0.008, mat='velours_noir', room=0.05, tris=650)
    # Cuirasse de plomb : une cage thoracique repoussée au marteau
    front = lambda q: L.step(0.03, -0.03, q[:, 2])

    def ribs(q, n):
        os_, pit = cage(np.abs(q[:, 0]), q[:, 1])
        return (0.0064 * os_ - 0.0022 * pit) * front(q)
    shell, jf, inside = R.plastron(gown, 0.0026, 0.004, 0.009, 0.962, 0.100, 0.110, 0.016, keel=0.0, rim=0.0, relief=ribs, name='cuirasse', mat='metal_cage', tris=3000, bombe=0.006)
    p.put('torse', shell)
    p.cache('soutane_haut', lambda q: inside(q) > 0.018)      # sous l'acier, l'étoffe ne suit pas les bras
    top = H.union(gown, jf)
    bag, fine = L.Kitbag(), L.Kitbag()
    R.ourler(bag, 'metal_plomb', jf, inside, None, r=0.0058)
    # Linceul : longue cape en lambeaux, pèlerine
    H.cape(bag, 'toile_suaire', 1.436, 0.285, 1.30, None, 0.246, 0.118, (0.152, 0.292), 13, 27, 8, 0.036, 0.0065, 0.170, 5, (0.0, 0.026), over=top, high=1.330)
    J.pelerine(p, p.tout, 'pelerine', 'toile_suaire', (900, 300), lambda a: 1.306 - 0.045 * (1 - np.cos(a)) / 2, 1.476, (0.045, 0.105), 0.012, 0.006, 7, 0.045, J.lambeaux(0.040, 0.075, 6), H.union(p.tout, jf), encolure=0.150, cape=0.007)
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
        franges(low, 'frange_or', G[-1], N[-1], 0.048, 8, sd)
    k = int(np.argmin(np.abs(np.arctan2(sash[0][:, 0], -sash[0][:, 2]) + 0.32)))
    K.ball(low, 'drap_rouge', sash[0][k] + sash[1][k] * 0.012, 0.030, rows=6, sides=10, squash=0.8)
    for a, sd in ((0.62, 1), (1.24, 2), (1.92, 3), (-1.02, 4), (-1.60, 5), (-2.22, 6)):   # dalles gravées d'une croix
        if LEGER and sd in (3, 6):      # sous le suaire : elles ne se voient que lorsqu'un coin le perce
            continue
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
    R.coudiere(b, 'metal_plomb', 0.085, 0.0036, 'metal_plomb')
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
    p.put('tete', Q.barbe(v, full=0.0070, chin=0.018, low=-0.132, tris=700, seed=4, frise=True)[0])
    p.put('tete', Q.moustache(v, thick=0.0115, wide=0.0105, droop=0.026, reach=0.040, tris=300, seed=4)[0])
    tufts, up, lines, wide = L.Kitbag(), [], [], []
    for k in range(11):   # longues mèches grises, sous le menton puis sur la poitrine
        u = (k - 5) / 5
        long = 0.185 * (1 - 0.45 * abs(u)) * rnd.uniform(0.85, 1.12)
        root = np.array(v.at(u * 0.034, -0.088 - 0.012 * (1 - abs(u)), 0.082 - 0.030 * abs(u)))
        lines.append(np.array([root + np.array([u * 0.010 * math.sin(3 * t) + 0.007 * math.sin(6 * t + k * 1.9) * t, -long * t, -0.030 * math.sin(math.pi * min(t * 1.1, 1)) * (1 - 0.3 * abs(u)) - 0.008 * (k % 2)]) for t in np.linspace(0, 1, 7)]))
        up.append(np.array([u * 0.6, 0.0, -1.0]))
        wide.append(rnd.uniform(0.022, 0.030))
    W.locks(tufts, 'poil_long', lines, wide, up, 0.42, 6, 8, 0.05)
    p.bag('tete', tufts, 70, False)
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
            metal_ci_git=plaque([('CI-GÎT', 1.25), ('LE BARON SUAIRE', 0.80), ('MORT PLUSIEURS FOIS', 0.55)], (0.178, 0.092)), metal_grille=acier(0.55, 0.65, 8, dark=(16, 16, 18), light=(70, 70, 76)), metal_verre=lambda t: (L.mix((18, 32, 32), (92, 124, 116), L.step(0.1, 0.9, np.abs(t.N[:, 2] * 0.7 + t.N[:, 0] * 0.7)) ** 2), np.zeros(len(t), F)),
            lueur_sable=lambda t: (L.mix((26, 122, 40), (130, 232, 92), np.clip(0.5 + 0.8 * L.gnoise(t.P * 420, 3), 0, 1)), np.zeros(len(t), F)), bois_sablier=lambda t: M.timber(t, (34, 20, 15), (88, 54, 36), 3, axis=1), cire=lambda t: (L.mix((150, 128, 96), (212, 192, 158), np.clip(0.55 + 0.45 * t.N[:, 1] + 0.3 * L.fbm(t.P, 40, 2, 3), 0, 1)), np.zeros(len(t), F)), meche=E.uni((20, 16, 14)),
            os_masque=os_vieux, poil_barbe=E.poil((58, 54, 50), (122, 116, 108), (176, 170, 160), seed=2, frise=True), cuir_gant=E.cuir((22, 18, 18), (62, 50, 46), seed=6), cuir_botte=B.cuir_botte((26, 20, 18), (68, 52, 42)), cuir_sangle=E.cuir((26, 20, 18), (66, 48, 38), width=0.022), cuir_semelle=E.cuir((22, 18, 16), (52, 40, 32)))
    p.tile(poil_long=W.strands((56, 52, 48), (124, 118, 110), (178, 172, 162), 4, 30, wide=0.06, long=0.16), lueur_flamme=T.Swatch(E.flamme_tile((255, 176, 70), (240, 104, 20), (190, 44, 8)), 0.034, 0.030, 1.0, unit=True), frange_or=T.Swatch(M.strand_tile((70, 46, 20), (150, 108, 48), (204, 162, 92), 4, 22, wave=0.02, gap=0.5), 0.06, 0.12, 1.4, unit=True))
    p.finesse('torse_metal_ci_git', 2.8)
    p.finesse('masque', 1.8)

    def fond_noir(t, q, c, h):   # ce qu'on voit au fond des trous du masque
        hole = L.step(0.017, 0.013, np.abs(q[:, 0])) * L.step(-0.050, -0.044, q[:, 1]) * L.step(-0.004, -0.010, q[:, 1]) * L.step(0.05, 0.07, q[:, 2])
        return L.mix(c, (16, 11, 10), hole * 0.96), h
    B.peindre_tete(p, v, 'pale', (150, 170, 176), 0.9, seed=5, extra=fond_noir, stubble=0.5, stubble_color=(110, 106, 100), brow=(120, 112, 102), brow_thick=0.6, dirt=0.45, ruddy=0.35, eye_shadow=0.95, lips=0.3)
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
        ink = read(1.120 - t.S, np.where(t.V < 2.04 * half, x, -x))   # se lit la lame pointée vers la gauche
        return L.mix(c, (16, 14, 16), ink * 0.88), h - 0.0007 * ink
    w.paint(metal_lame=lame, cuir_prise=E.cuir((24, 19, 18), (66, 52, 46), seed=3), metal_grille=acier(0.45, 0.8, 8, dark=(18, 18, 20), light=(84, 84, 90)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.2),
            os_pommeau=lambda t: M.ossuary(t, (92, 80, 60), (190, 176, 146), 4, crack=0.6))
    w.finesse('lame', 1.7)
    return w


def ecu_cercueil():
    """Bouclier : un couvercle de cercueil, sa croix de fer et une plaque qui attend un nom."""
    w = Perso('bouclier')
    b = L.Kitbag()
    high = 0.375 - 0.825 * 2 / 12   # l'épaule du cercueil tombe sur un rang de la nappe
    shape = lambda y: float(np.interp(y, [-0.450, high, 0.375], [0.150, 0.290, 0.168]))
    bulge, keel = 0.040, 0.010
    z = lambda x: -bulge * (1 - (x / 0.335) ** 2) - keel * max(0, 1 - abs(x) / 0.06)
    R.ecu(b, 'bois_cercueil', shape, (0.375, -0.450), bulge, 0.018, 13, 9, 0.0, None, keel=keel)
    corners = [(0.168, 0.375), (0.290, high), (0.150, -0.450), (-0.150, -0.450), (-0.290, high), (-0.168, 0.375)]
    edge = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):   # cornières de fer
        P = [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for t in np.linspace(0, 1, 6)]
        L.tube(b, 'metal_grille', [(x, y, z(x) + 0.006) for x, y in P], 0.0100, 5, n=6)
        K.ball(b, 'metal_grille', (x0, y0, z(x0) + 0.006), 0.0135, rows=5, sides=8)
        edge += P[:-1]
    edge.append(edge[0])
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
            K.dome(b, 'metal_grille', (x + dx, y + dy, z(x + dx) - 0.003), (0, 0, -1.0), 0.0190, 0.42, 12, 2)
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


# --- 15.3 : maître Nœud, le bourreau qui a changé de camp -------------------------------------

def encre_cagoule(d, x, y, r):
    """Portrait d'affiche : la cagoule pointue, ses deux trous, la barbe en fourche."""
    d.polygon([(x + a * r, y + b * r) for a, b in ((-0.72, 0.34), (-0.70, -0.40), (-0.42, -0.92), (0.06, -1.26), (0.62, -1.30), (0.44, -0.96), (0.70, -0.40), (0.72, 0.34))], fill=255)
    for s in (-1, 1):
        d.ellipse((x + (s * 0.33 - 0.19) * r, y - 0.26 * r, x + (s * 0.33 + 0.19) * r, y + 0.04 * r), fill=0)
        d.ellipse((x + s * 0.33 * r - 6, y - 0.11 * r - 6, x + s * 0.33 * r + 6, y - 0.11 * r + 6), fill=255)
    for k in range(40):
        u = -0.70 + 1.40 * k / 39
        d.line((x + u * r, y + 0.36 * r, x + (u * 0.80 + 0.10 * math.sin(k * 2.3)) * r, y + (1.22 - 0.50 * abs(abs(u) - 0.32)) * r), fill=255, width=5)
    d.line((x - 0.24 * r, y + 0.52 * r, x + 0.24 * r, y + 0.50 * r), fill=0, width=9)


def encre_ronce(d, x, y, r):
    """Dame Ronce : longs cheveux, loup peint, couronne de fleurs."""
    for s in (-1, 1):
        d.polygon([(x + s * a * r, y + b * r) for a, b in ((0, -1.0), (0.58, -0.84), (0.84, -0.20), (0.92, 0.60), (0.80, 1.22), (0.56, 1.0), (0.54, 0.30), (0.46, -0.40), (0, -0.70))], fill=255)
    d.ellipse((x - 0.46 * r, y - 0.70 * r, x + 0.46 * r, y + 0.78 * r), outline=255, width=5)
    d.rectangle((x - 0.42 * r, y - 0.24 * r, x + 0.42 * r, y + 0.04 * r), fill=255)
    for s in (-1, 1):
        d.ellipse((x + s * 0.20 * r - 9, y - 0.10 * r - 6, x + s * 0.20 * r + 9, y - 0.10 * r + 6), fill=0)
        d.line((x + s * 0.30 * r, y, x + s * 0.30 * r, y + 0.26 * r), fill=255, width=5)
    d.line((x, y, x - 0.05 * r, y + 0.24 * r, x + 0.05 * r, y + 0.27 * r), fill=255, width=4)
    d.line((x - 0.17 * r, y + 0.46 * r, x + 0.17 * r, y + 0.46 * r), fill=255, width=8)
    for k in range(5):
        a = -0.95 + 0.475 * k
        q = (x + 0.68 * r * math.sin(a), y - 0.12 * r - 0.74 * r * math.cos(a))
        d.ellipse((q[0] - 0.17 * r, q[1] - 0.17 * r, q[0] + 0.17 * r, q[1] + 0.17 * r), fill=255, outline=0, width=4)
        d.ellipse((q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5), fill=0)


def encre_crane(d, x, y, r):
    """Le baron Suaire : un crâne sous une couronne de grille."""
    d.ellipse((x - 0.68 * r, y - 0.80 * r, x + 0.68 * r, y + 0.52 * r), outline=255, width=6)
    d.rectangle((x - 0.36 * r, y + 0.40 * r, x + 0.36 * r, y + 0.94 * r), outline=255, width=6)
    for s in (-1, 1):
        d.ellipse((x + (s * 0.29 - 0.20) * r, y - 0.28 * r, x + (s * 0.29 + 0.20) * r, y + 0.10 * r), fill=255)
    d.polygon([(x, y + 0.10 * r), (x - 0.10 * r, y + 0.32 * r), (x + 0.10 * r, y + 0.32 * r)], fill=255)
    for k in range(-2, 3):
        d.line((x + k * 0.13 * r, y + 0.52 * r, x + k * 0.13 * r, y + 0.86 * r), fill=255, width=4)
    d.line((x - 0.34 * r, y + 0.69 * r, x + 0.34 * r, y + 0.69 * r), fill=255, width=4)
    d.line((x - 0.62 * r, y - 0.72 * r, x + 0.62 * r, y - 0.72 * r), fill=255, width=9)
    for k in range(-3, 4):
        d.line((x + k * 0.19 * r, y - 0.72 * r, x + k * 0.21 * r, y - (1.18 + 0.10 * (k % 2)) * r), fill=255, width=6)


def encre_seigneur(d, x, y, r):
    """Le seigneur du château, couronné et mal rasé."""
    def couronne(d, x, y, r):
        d.polygon([(x - 0.70 * r, y - 0.62 * r)] + [(x + (-0.76 + 0.19 * k) * r, y - (1.30 if k % 2 == 0 else 0.92) * r) for k in range(9)] + [(x + 0.70 * r, y - 0.62 * r)], fill=255)
    Z.visage_encre(d, x, int(y + 0.10 * r), r * 0.94, True, False, couronne, 9)


def papier(portrait, prix, size, seed=1, titre='RECHERCHÉ'):
    """Avis de recherche sur du vieux papier, pour une habits.coque (S vers le bas, V vers la droite)."""
    read = Z.lire(Z.affiche(portrait, prix, seed, titre), size[0] * 0.95, size[1] * 0.95, (0.0, size[1] / 2), 0.5)

    def paint(t):
        w = L.pmap(lambda q: L.fbm(q, 24, 3, seed), t.P)
        g = L.pmap(lambda q: L.fbm(q, 170, 2, seed + 3), t.P) * t.fine(0.006)
        c = L.mix((104, 78, 52), (172, 142, 102), np.clip(0.66 + 0.9 * w + 0.5 * g, 0, 1))
        d = np.minimum(np.minimum(t.S, size[1] - t.S), size[0] / 2 - np.abs(t.V))
        c = L.mix(c, (66, 45, 29), L.step(0.011, 0.0, d + 0.010 * w) * 0.75)
        fold = np.minimum(np.abs(t.S - size[1] * 0.5), np.abs(t.V + size[0] * 0.04))
        c = L.mix(c, (88, 64, 42), L.step(0.0016, 0.0004, fold) * 0.6)
        return L.mix(c, (24, 16, 13), read(t.V, t.S) * (t.G < 1.9) * 0.95), 0.0004 * g
    return paint


def placard(bag, mat, at, size, lift=0.004, curl=0.012, tilt=0.0, clou='metal_fers', n=6, m=5):
    """Feuille clouée sur une surface : at(u, v) rend le point et la normale à u mètres vers la droite
    (vue de face) et v mètres sous le haut de la feuille. Le bas rebique."""
    c, s = math.cos(tilt), math.sin(tilt)
    G, N = np.zeros((n, m, 3)), np.zeros((n, m, 3))
    for i, v in enumerate(np.linspace(0, 1, n)):
        for j, u in enumerate(np.linspace(-1, 1, m)):
            x, y = u * size[0] / 2, v * size[1]
            q, w = at(x * c + y * s, y * c - x * s)
            G[i, j] = np.asarray(q, float) + np.asarray(w, float) * (lift + curl * v ** 3 * abs(u) ** 2 * (1.0 if u > 0 else 0.55))
            N[i, j] = w
    H.coque(bag, mat, G, 0.0036, N)
    if clou:
        q, w = at(size[1] * 0.07 * s, size[1] * 0.07 * c)
        K.dome(bag, clou, np.asarray(q, float) + np.asarray(w, float) * (lift + 0.002), w, 0.0068, 0.6, 7, 1)
    return G


def devant(field, x, y):
    """Surface de placard sur le devant d'un volume, le haut de la feuille au point (x, y)."""
    def at(u, v):
        q = np.asarray(field.front(x - u, y - v), float)
        return q, L.unit(field.normal(q[None].astype(F), 0.02)[0].astype(float) + (0, 0, -0.6))
    return at


def sur_pan(G, N, i, j, wide, high):
    """Surface de placard sur une nappe (habits.pan) : haut de la feuille au rang i, colonne j."""
    def tie(M_, a, b):
        a, b = min(max(a, 0), len(M_) - 1.001), min(max(b, 0), M_.shape[1] - 1.001)
        k, l = int(a), int(b)
        a, b = a - k, b - l
        return (M_[k, l] * (1 - b) + M_[k, l + 1] * b) * (1 - a) + (M_[k + 1, l] * (1 - b) + M_[k + 1, l + 1] * b) * a
    return lambda u, v: (tie(G, i + v / high * (len(G) - 1), j - u / wide * (G.shape[1] - 1)), L.unit(tie(N, i + v / high * (len(G) - 1), j - u / wide * (G.shape[1] - 1))))


def noeud_pendu(bag, mat, haut, bas, r=0.0092, loop=(0.030, 0.056), turns=6, side=(1.0, 0, 0)):
    """Nœud de potence prêt à servir : la corde descend de haut, s'enroule à partir de bas, puis la
    boucle. Rend le bas de la boucle."""
    a, b = np.asarray(haut, float), np.asarray(bas, float)
    d = L.unit(b - a)
    u = L.unit(np.asarray(side, float) - d * (np.asarray(side, float) @ d))
    w = np.cross(d, u)
    high = turns * r * 1.72
    ang = np.linspace(0, turns * math.tau, turns * 9)
    K.rope(bag, mat, b + d * np.linspace(0, high, len(ang))[:, None] + (u * np.cos(ang)[:, None] + w * np.sin(ang)[:, None]) * r * 1.55, r * 0.88, len(ang), sides=5)
    K.rope(bag, mat, [a, (a + b) / 2, b, b + d * high], r, 8, sides=5)
    e = b + d * (high - 0.004)
    t = np.linspace(0, math.tau, 22)
    K.rope(bag, mat, e + (u * (loop[0] * np.sin(t) * np.sin(t / 2) ** 0.7)[:, None]) + d * (loop[1] * (1 - np.cos(t)) / 2)[:, None] + w * (0.004 * np.cos(t / 2))[:, None], r * 0.95, 26, sides=5)
    return e + d * loop[1]


def epaule_corde(bag, mat, centre, radii, axis=(0.80, 0.60, 0.0), r=0.0118, turns=7, open_=1.30):
    """Épaulière de chanvre : une corde lovée en spirale sur l'épaule (calotte d'ellipsoïde)."""
    c, k = np.asarray(centre, float), np.asarray(radii, float)
    d = L.unit(np.asarray(axis, float))
    u = L.unit(np.cross(d, (0, 0, 1.0)))
    w = np.cross(d, u)
    n = turns * 26
    t = np.linspace(0.02, 1, n)
    phi, ang = open_ * t, turns * math.tau * np.sqrt(t) * 0.5 + turns * math.tau * t * 0.5
    way = d * np.cos(phi)[:, None] + (u * np.cos(ang)[:, None] + w * np.sin(ang)[:, None]) * np.sin(phi)[:, None]
    P = c + way / np.linalg.norm(way / k, axis=1)[:, None]
    K.rope(bag, mat, P, r, n, sides=5)
    return P[-1], L.unit(P[-1] - P[-3])


def tenailles(bag, mat, at, normal, size=0.21, up=(0, 1.0, 0)):
    """Tenailles de forge pendues la gueule en bas : deux branches croisées, un rivet."""
    q, done = X.pose(bag, at, normal, up)
    for s in (-1, 1):
        P = [(s * 0.022, 0.0, 0), (s * 0.026, -0.30, 0), (s * 0.010, -0.60, 0.004 * s), (-s * 0.012, -0.70, 0.006 * s), (-s * 0.105 * 1.6, -0.80, 0.004 * s), (-s * 0.150, -0.90, 0), (-s * 0.020, -1.0, 0)]
        L.tube(q, mat, [(x * (size if abs(x) > 0.05 else 1.0), y * size, z) for x, y, z in P], [0.0050, 0.0056, 0.0066, 0.0082, 0.0076, 0.0070, 0.0056], 5, n=13)
        K.ball(q, mat, (s * 0.022, 0.004, 0), 0.0078, rows=4, sides=6)
    K.dome(q, mat, (0, -0.655 * size, -0.010), (0, 0, -1.0), 0.0105, 0.6, 8, 1)
    done()


def roue(bag, mat, at, normal, r=0.040, spokes=6):
    """Boucle de ceinturon en roue de supplice : jante, rayons, moyeu."""
    M_ = X.repere(normal)
    c = np.asarray(at, float)
    X.anneau(bag, mat, c, r, 0.0062, normal, 20, 6)
    for k in range(spokes):
        a = (k + 0.5) / spokes * math.tau
        L.tube(bag, mat, [c, c + M_ @ np.array([math.sin(a), math.cos(a), 0]) * r * 1.18], [0.0052, 0.0044], 5, n=2)
    K.dome(bag, mat, c + M_ @ np.array([0, 0, -0.002]), normal, 0.0145, 0.6, 10, 2)


def potence(p, bag, foot=(0.125, 0.880, 0.244), high=2.075, end=(-0.365, 0.020)):
    """Potence portée dans le dos : poteau, traverse qui passe au-dessus de la tête, lien de bois,
    et une lanterne au bout de la corde. Rend le volume du poteau."""
    x0, y0, z0 = foot
    post = L.Field(L.ticks(-0.048, 0.048, 0.0048 * STEP), L.ticks(y0 - 0.03, high + 0.06, 0.0080 * STEP), L.ticks(-0.048, 0.048, 0.0048 * STEP))
    post.box((0, (y0 + high + 0.030) / 2, 0), (0.0275, (high + 0.030 - y0) / 2, 0.0275), 0.005)
    post.push(lambda q, n: 0.0030 * L.fbm(q * F([1, 0.22, 1]), 42, 3, 5) + 0.0016 * L.fbm(q * F([1, 0.10, 1]), 110, 2, 6))
    for k, (x, z, y1, y2) in enumerate(((-0.0275, 0.006, 1.02, 1.42), (0.008, 0.0275, 0.95, 1.22), (0.004, 0.0275, 1.62, 1.98), (0.0275, -0.006, 1.40, 1.86))):   # gerces
        post.stroke([(x, y1, z), (x * 1.0, (y1 + y2) / 2, z + 0.003 * (abs(x) > 0.02)), (x, y2, z)], 0.0060, 0.0085, 0.0, 0.2, 24, 0.002, k)
    ob = post.object('poteau', 'bois_poteau', 620, tidy=False)
    L.place(ob, (x0, 0, z0))
    p.put('torse', ob)
    d = L.unit(np.array([end[0] - x0, 0, end[1] - z0]))
    long = float(np.hypot(end[0] - x0, end[1] - z0))
    turn_ = np.stack([d, (0, 1.0, 0), np.cross(d, (0, 1.0, 0))], 1)
    beam = L.Field(L.ticks(-0.105, long + 0.085, 0.0080 * STEP), L.ticks(-0.045, 0.045, 0.0046 * STEP), L.ticks(-0.045, 0.045, 0.0046 * STEP))
    beam.box(((long - 0.020) / 2, 0, 0), (long / 2 + 0.062, 0.0240, 0.0240), 0.005)
    beam.push(lambda q, n: 0.0028 * L.fbm(q * F([0.22, 1, 1]), 46, 3, 8) + 0.0014 * L.fbm(q * F([0.10, 1, 1]), 120, 2, 9))
    for k, (y, z, a, b) in enumerate(((0.004, 0.0240, 0.06, 0.34), (-0.0240, 0.004, 0.20, 0.50), (0.006, -0.0240, 0.18, 0.46))):
        beam.stroke([(a, y, z), ((a + b) / 2, y + 0.002, z), (b, y, z)], 0.0056, 0.0080, 0.0, 0.2, 20, 0.002, k + 5)
    ob = beam.object('traverse', 'bois_traverse', 420, tidy=False)
    at = np.array([x0, high, z0])
    L.place(ob, at, matrix=turn_)
    p.put('torse', ob)
    put = lambda *q: at + turn_ @ np.asarray(q, float)
    L.tube(bag, 'bois_lien', [put(0.010, -0.285, 0), put(0.130, -0.150, 0), put(0.262, -0.008, 0)], [0.0230, 0.0235, 0.0230], 4, n=5, up=turn_[:, 2])
    for q, n in ((put(0, 0, 0.030), turn_[:, 2]), (put(0, 0, -0.030), -turn_[:, 2]), (put(0.216, -0.050, 0.019), turn_[:, 2]), (put(0.026, -0.262, 0.019), turn_[:, 2]), (put(0.216, -0.050, -0.019), -turn_[:, 2]), (put(0.026, -0.262, -0.019), -turn_[:, 2])):
        K.dome(bag, 'metal_fers', q, n, 0.0110, 0.6, 7, 1)
    square = lambda x, h: [put(x, a, b) for a, b in ((h, -h), (h, 0), (h, h), (0, h), (-h, h), (-h, 0), (-h, -h), (0, -h))]
    R.cercle(bag, 'metal_fers', square(long + 0.026, 0.0250), 0.022, 0.0042, d)
    ang = np.linspace(0, 3 * math.tau, 34)   # trois tours de corde autour de la traverse, puis le nœud et la lanterne
    round_ = 0.0335 / np.maximum(np.abs(np.cos(ang)), np.abs(np.sin(ang))) ** 0.45
    K.rope(bag, 'corde_gibet', np.array([put(long - 0.022 + 0.044 * k / 33, round_[k] * math.cos(a), round_[k] * math.sin(a)) for k, a in enumerate(ang)]), 0.0092, 40, sides=5)
    e = put(long, 0, 0)
    low = noeud_pendu(bag, 'corde_gibet', e - (0, 0.026, 0), e - (0, 0.052, 0), side=d)
    K.lantern(bag, 'metal_lanterne', 'lueur_lampe', low - (0, 0.004, 0), 0.052, 0.112)
    return post


def trois():
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(41)
    body = C.tronc(carrure=1.15, poitrine=1.12, taille=1.14, hanches=1.03, ventre=0.55, voute=0.28)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.530, (0.222, 0.200), (0.292, 0.268), 10, 0.016, 5, slit=0.0, back=0.10, jag=0.034), None, 0.012, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.006, 7, 8), mesh=False)
    B.haut_bas(p, coat, 'casaque', 'casaque', (1500, 1500), weight=sous(0.530, 0.270))

    # Tablier de cuir : la bavette
    def bavette(q):
        x, y = np.abs(q[:, 0]), q[:, 1]
        half = np.interp(y, [0.90, 1.08, 1.22, 1.345], [0.206, 0.196, 0.146, 0.112])
        edge = np.minimum(half - x, 1.345 - 0.020 * np.clip(1 - (x / 0.112) ** 2, 0, 1) - y)
        return (np.where(q[:, 2] < 0.02, edge, -0.02) / 0.0055).astype(F)
    bib, bf = H.couche(coat, bavette, 0.0085, 'bavette', 'cuir_tablier', 1150, lambda q, n: (0.0042 * L.fbm(q, 8, 3, 6)).astype(F), lo=(-0.27, 0.90, -0.34), hi=(0.27, 1.40, 0.05), cadre=True)
    p.put('torse', bib)
    top = H.union(coat, bf)
    bag = L.Kitbag()
    for s in (-1, 1):   # bretelles du tablier, cachées sous la pèlerine
        P = [np.asarray(top.front(s * x, y), float) for x, y in ((0.098, 1.318), (0.096, 1.370), (0.090, 1.420), (0.084, 1.455))]
        K.strap(bag, 'cuir_sangle', top, np.array(P), 0.026, 0.006, lift=0.002, n=14, smooth=2)
        K.dome(bag, 'metal_fers', P[0] + (0, 0, -0.011), (0, 0.1, -1.0), 0.0100, 0.6, 9, 1)
    # Corde de potence en bandoulière, trois tours
    info = K.strap(L.Kitbag(), 'x', top, H.baudrier(top, (0.132, 1.425), (-0.212, 0.990)), 0.030, 0.004, lift=0.002, n=56, closed=True, smooth=5)
    for j in (-1, 0, 1):
        line = info[0] + info[3] * 0.0235 * j + info[1] * (0.006 + 0.003 * (j == 0))
        K.rope(bag, 'corde_gibet', np.concatenate([line, line[:1]]), 0.0122, 62, sides=5)
    # Pèlerine de la cagoule
    H.mantelet(bag, 'drap_rouge', top, lambda a: 1.335 - 0.040 * (1 - math.cos(a)) / 2, 0.42, 0.62, 1.474, 7, 29, 0.013, 0.0075, folds=10, fold=0.010, flare=0.012, jag=lambda u: 0.20 * abs(math.sin(u * 27)) * (0.4 + 0.6 * abs(math.sin(u * 12.7))), seed=9)
    potence(p, bag)
    rig = top.copy()   # deux sangles tiennent le poteau contre le dos
    rig.box((0.125, 1.22, 0.244), (0.0275, 0.34, 0.0275), 0.004, 0.010)
    for y, tilt in ((1.175, 0.020), (1.020, 0.0)):
        ring_ = K.ring(rig, y, 52, tilt=tilt)
        info = K.strap(bag, 'cuir_sangle', rig, ring_, 0.036, 0.007, lift=0.003, n=52, closed=True, smooth=3)
        k = int(np.argmin(np.abs(np.arctan2(info[0][:, 0], -info[0][:, 2]) - 0.62)))
        K.buckle(bag, 'metal_fers', info[0][k] + info[1][k] * 0.004, info[1][k], info[2][k], 0.042, 0.050, 0.0052)
    # Écriteau cloué au poteau
    M_ = L.turn(0, 0, 0.09)
    c = np.array([0.060, 1.335, 0.288])
    G = np.array([[c + M_ @ np.array([x, y + 0.004 * math.sin(x * 60 + y * 90), 0]) for x in np.linspace(-0.135, 0.135, 6)] for y in (0.066, 0.0, -0.066)])
    H.coque(bag, 'bois_ecriteau', G, 0.0130, np.tile([0, 0, 1.0], (3, 6, 1)))
    for y in (0.034, -0.034):
        K.dome(bag, 'metal_fers', c + M_ @ np.array([0.062, y, 0.001]), (0, 0, 1.0), 0.0095, 0.6, 8, 1)
    # Son propre avis de recherche, cloué au tablier
    placard(bag, 'papier_noeud', devant(top, 0.098, 1.160), (0.106, 0.141), tilt=0.10)
    p.bag('torse', bag, 46)
    # Hanches : le bas du tablier, ceinturon à la roue, clefs, tenailles, un nœud d'avance
    low = L.Kitbag()
    wrap = H.union(coat, bf)
    G, N = H.pan(low, 'cuir_tablier', wrap, 0.0, 0.965, 0.455, 0.350, 0.012, 0.055, 11, 9, 0.0075, 0.012, 1.04, 0.030, 5)
    size = (0.350 * 1.02, 0.965 - 0.455)
    placard(low, 'papier_ronce', sur_pan(G, N + 0.0, 3.2, 6.1, *size), (0.104, 0.138), 0.0060, tilt=-0.09)
    placard(low, 'papier_suaire', sur_pan(G, N + 0.0, 4.9, 1.9, *size), (0.104, 0.138), 0.0060, tilt=0.13)
    belt = B.ceinture(p, wrap, 0.945, 0.064, boucle=None, bag=low, lift=0.012, metal='metal_fers', clous=0.075)
    pick = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a))))))
    k = pick(0.0)
    K.dome(low, 'metal_fers', belt[0][k] + belt[1][k] * 0.001, belt[1][k], 0.046, 0.16, 18, 2)
    roue(low, 'metal_roue', belt[0][k] + belt[1][k] * 0.013, belt[1][k])
    k = pick(0.98)   # le trousseau de la prison
    n, t_ = belt[1][k], belt[2][k]
    q = belt[0][k] + n * 0.022 - (0, 0.052, 0)
    X.anneau(low, 'metal_fers', q, 0.045, 0.0056, n, 18, 5)
    R.bande(low, 'cuir_sangle', np.array([belt[0][k] + n * 0.004 + (0, 0.034, 0), belt[0][k] + n * 0.012, q + (0, 0.036, 0) + n * 0.004, q + (0, 0.044, 0) - n * 0.010]), np.array([n, n, n, n]), 0.026, 0.0050)
    for j, (b_, sz) in enumerate(((-0.62, 0.150), (-0.20, 0.178), (0.24, 0.162), (0.66, 0.140))):
        d = -np.array([0, 1.0, 0]) * math.cos(b_) + t_ * math.sin(b_)
        R.clef(low, 'metal_fers' if j != 1 else 'metal_laiton', q + d * 0.036 + n * (0.004 + 0.006 * (j % 2)), d * 0.8 + np.array([0, -0.5, 0]) + n * 0.10, t_ * (1 if j % 2 else -1), sz, 0.0056)
    k = pick(-0.98)
    n = belt[1][k]
    R.bande(low, 'cuir_sangle', np.array([belt[0][k] + n * 0.003 + (0, 0.030, 0), belt[0][k] + n * 0.014, belt[0][k] + n * 0.016 - (0, 0.050, 0)]), np.array([n, n, n]), 0.030, 0.0050)
    tenailles(low, 'metal_fers', belt[0][k] + n * 0.026 - (0, 0.010, 0), n + (0, 0.05, 0), 0.235)
    k = pick(2.45)
    n = belt[1][k]
    q = belt[0][k] + n * 0.020
    noeud_pendu(low, 'corde_gibet', q + (0, 0.020, 0), q - (0, 0.055, 0) + n * 0.012, 0.0095, (0.046, 0.130), 6, belt[2][k])
    p.bag('bassin', low, 46)
    # Bras : manches retroussées, corde lovée sur l'épaule
    arm = B.manche(p, gros=1.14, ampleur=0.012, amp=0.008, mat='drap_manche', room=0.05, tris=760)
    b = L.Kitbag()
    H.epauliere(b, 'cuir_epaule', (0.004, 0.004, 0.0), (0.127, 0.117, 0.131), (0.80, 0.60, 0.0), (1.22, 1.22), 6, 13, 0.005, 0.0)   # le fond de cuir où la corde est cousue
    e, d = epaule_corde(b, 'corde_gibet', (0.004, 0.004, 0.0), (0.134, 0.124, 0.138))
    K.rope(b, 'corde_gibet', [e - d * 0.010, e + d * 0.020 + (0.004, -0.014, 0), e + d * 0.026 + (0.006, -0.060, 0.004)], 0.0112, 8, sides=5)
    for k in range(6):
        t_ = L.unit(np.array([rnd.uniform(-0.4, 0.5), -1.0, rnd.uniform(-0.5, 0.5)]))
        o = e + d * 0.026 + (0.006, -0.056, 0.004)
        L.tube(b, 'corde_gibet', [o, o + t_ * 0.024, o + t_ * rnd.uniform(0.038, 0.056)], [0.0044, 0.0034, 0.0006], 4, n=3)
    for y, r, sd in ((-0.196, 0.0150, 0), (-0.220, 0.0165, 2)):
        a = np.arange(16) / 16 * math.tau
        K.closed_tube(b, 'drap_manche', [np.asarray(H._around(arm, y + 0.004 * math.sin(2 * q + sd), q, (0, 0), 0.006), float) for q in a], r, 7, (0, 1.0, 0))
    p.bag('bras_d', b, 48)
    fore = B.avant_bras_nu(p, gros=1.14, tris=620, mat='chair_avant')
    b = L.Kitbag()
    R.canon(b, 'cuir_bracelet', fore, (-0.116, -0.138, -0.166, -0.188), 0.006, 'cuir_lisere', 0.0034, flare=0.004, strap='cuir_sangle', buckle='metal_fers')
    p.bag('avant_bras_d', b, 48)
    B.main(p, gros=1.10, gant=True, tris=1000)
    thigh, boot, foot = B.jambes(p, 1.08, 'drap_braies', haut=-0.055, revers=0.034, sangles=3, metal='metal_fers', ampleur=0.012, tris=(620, 720, 700))
    # Tête : cagoule de cuir coupée au couteau sous le nez, barbe noire en fourche, un œil mort
    v = V.Visage(largeur=1.08, longueur=1.02, machoire=1.22, menton=1.10, pommettes=1.05, joues=0.10, arcade=1.30, nez=1.0, nez_large=1.20, bosse=0.45, casse=0.40, rides=0.9, froncement=1.0, oeil=1.06, ouvert=0.48, tombe=0.10, levres=1.0, sourire=-0.35, oreilles=0.25, cou=1.28, poches=0.7)
    p.put('tete', v.skin(tris=3400))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    loc = Q.local(v)
    hood = H.reprise(v.f, (-0.150, 1.400, -0.200), (0.150, 1.905, 0.300), 0.0030, 0.0035)
    hood.path([(0, 1.690, 0.026), (0.0, 1.752, 0.050), (-0.006, 1.796, 0.100), (-0.018, 1.800, 0.164), (-0.030, 1.748, 0.216), (-0.038, 1.668, 0.240)], [0.098, 0.088, 0.062, 0.043, 0.028, 0.012], 0.030, 34)

    def trou(x, y):   # distance au bord des trous des yeux
        a = np.abs(x) - 0.0330
        return (np.hypot(a / 0.0232, (y - 0.0010 - 0.20 * a) / 0.0148) - 1) * 0.0155

    def cuir(q):
        x, y, f = loc(q)
        a, front = np.abs(x), L.step(-0.012, 0.022, f)
        edge = y + 0.0455 + 0.70 * np.maximum(a - 0.022, 0) + 0.30 * (1 - front) + 0.0014 * np.sin(x * 190 + 1)
        return (np.minimum(np.minimum(edge, np.where(f > 0.03, trou(x, y), 1.0)), q[:, 1] - 1.425) / 0.0042).astype(F)

    def coutures(q, n):
        x, y, f = loc(q)
        seam = np.exp(-(x / 0.0034) ** 2) - 0.7 * np.exp(-((np.abs(x) - 0.0075) / 0.0024) ** 2)
        turn_ = np.arctan2(q[:, 0] + 0.02, q[:, 2] - 0.02)
        limp = L.step(1.745, 1.815, q[:, 1]) + L.step(0.110, 0.165, q[:, 2])
        neck = L.step(1.560, 1.500, q[:, 1])
        return (0.0022 * seam * L.step(-0.03, 0.02, y) + 0.0050 * np.sin(turn_ * 6 + q[:, 1] * 40) * np.clip(limp, 0, 1) + 0.0042 * np.sin(q[:, 1] * 260 + 1.5 * np.sin(turn_ * 3)) * neck + 0.0026 * L.fbm(q - F([0, 1.65, 0]), 16, 3, 4)).astype(F)
    mask, cf = H.couche(hood, cuir, 0.0074, 'cagoule', 'cuir_cagoule', 2500, coutures, band=0.03)
    p.put('tete', mask)
    p.cache('peau_tete', lambda q: cuir(q.astype(F)) > 2.2)
    b = L.Kitbag()
    s_ = v.t['echelle']

    def face(x, y):   # le point de la cagoule vu de face, et sa normale
        q = np.asarray(cf.front(*[float(k) for k in v.at(x, y, 0.10)[:2]]), float)
        return q, cf.normal(q[None].astype(F), 0.004)[0].astype(float)

    def couture(a, b_, r=0.0016):
        (q, n), (u, m) = face(*a), face(*b_)
        L.tube(b, 'fil_clair', [q - n * 0.001, (q + u) / 2 + (n + m) * 0.0014, u - m * 0.001], [r * 0.7, r, r * 0.7], 4, n=3)
    for s in (-1, 1):
        for k in range(10):
            a = k / 10 * math.tau + 0.2
            e = np.array([[math.cos(a) * 0.0232 * g, 0.0010 + math.sin(a) * 0.0148 * g + 0.20 * math.cos(a) * 0.0232 * g] for g in (1.20, 1.62)])
            couture((s * (0.0330 + e[0, 0]), e[0, 1]), (s * (0.0330 + e[1, 0]), e[1, 1]))
    for y in (0.034, 0.050, 0.066, 0.082):
        couture((-0.0085, y - 0.0050), (0.0085, y + 0.0050))
        couture((0.0085, y - 0.0050), (-0.0085, y + 0.0050))
    # Barbe : la masse sur la mâchoire, puis deux fourches liées de corde
    p.put('tete', Q.barbe(v, full=0.0150, chin=0.0240, low=-0.136, tris=1150, seed=5, lock=34, groove=0.6)[0])
    p.put('tete', Q.moustache(v, thick=0.0140, wide=0.0125, droop=0.032, reach=0.046, tris=320, seed=4)[0])
    paths, lines, up, wide = [], [], [], []
    for s in (-1, 1):
        P = np.array([v.at(s * 0.020, -0.080, 0.062), v.at(s * 0.030, -0.120, 0.074), (s * 0.044, 1.470, -0.160), (s * 0.052, 1.410, -0.180), (s * 0.050, 1.350, -0.186)], float)
        P = pousse(top, P, 0.026)
        thick = np.array([0.034, 0.037, 0.032, 0.021, 0.008])
        paths.append((P, thick * 0.86))
        for j in range(9):   # les mèches font le tour de la fourche, serrées sous le lien
            a = (j - 4) / 4 * 1.75
            out = np.array([math.sin(a), 0.0, -math.cos(a)])
            tail = np.array([0.012 * math.sin(a) + rnd.uniform(-0.006, 0.006), -0.052 * rnd.uniform(0.25, 1.0), -0.004])
            lines.append(np.array([P[i] + out * thick[i] * (0.45, 0.98, 1.02, 0.72, 0.72)[i] + ((0, 0.010, 0) if i == 0 else tail if i == 4 else (0, 0, 0)) + np.array([0.005 * math.sin(i * 2.1 + j * 1.7), 0, 0]) for i in range(5)]))   # la racine est cachée dans la barbe
            up.append(out)
            wide.append(rnd.uniform(0.024, 0.031))
        q = P[3]
        a = np.arange(15) / 14 * 2 * math.tau
        K.rope(b, 'corde_gibet', np.stack([q[0] + 0.0250 * np.sin(a), q[1] + 0.006 - 0.012 * a / a[-1], q[2] - 0.0250 * np.cos(a)], 1), 0.0054, 26, sides=5)
    p.put('tete', Q.masse(paths, 'fourches', 'poil_barbe', 420, 0.0036, lock=36, seed=6)[0])
    tufts = L.Kitbag()
    W.locks(tufts, 'poil_meche', lines, wide, up, 0.46, 5, 8, 0.05)
    p.bag('tete', tufts, 70, False)
    p.bag('tete', b, 46)
    # --- Peinture
    BRULURES = ((0.055, 1.262, 0.030, 0.2), (-0.118, 1.105, 0.034, -0.3), (0.118, 0.842, 0.036, 0.35), (-0.020, 0.800, 0.040, -0.1), (0.060, 0.545, 0.034, 0.5), (-0.105, 0.500, 0.030, -0.6))

    def tablier(t):
        """Cuir épais où il essaie ses fers : des V brûlés, de vieilles taches, une pièce recousue."""
        c, h = E.cuir((42, 27, 19), (108, 72, 47), seed=4)(t)
        q = np.stack([t.P[:, 0], t.P[:, 1], t.P[:, 0] * 0], 1).astype(F)
        n = L.pmap(lambda k: L.fbm(k, 13, 4, 7), t.P)
        old = L.step(0.10, 0.42, n + 0.35 * L.step(0.95, 0.50, t.P[:, 1]))
        c = L.mix(c, (25, 15, 12), old * 0.62)
        front = L.step(0.0, -0.03, t.P[:, 2])
        for x, y, k, a in BRULURES:
            u, w = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            at = lambda i, j: (x + (u * i + w * j)[0] * k, y + (u * i + w * j)[1] * k, 0)
            shape = lambda wide, soft: np.maximum(E.trait(q, [at(-0.55, 0.8), at(0, -0.8)], wide, soft), E.trait(q, [at(0.55, 0.8), at(0, -0.8)], wide, soft)) * front
            mark, halo = shape(0.0070, 0.0014), shape(0.0170, 0.0060)
            c = L.mix(c, (52, 30, 20), halo * 0.55)
            c = L.mix(c, (10, 7, 7), mark * 0.92)
            h = h - 0.0012 * mark
        return c, h

    def mi_parti(t):
        """Casaque de bourreau : une moitié rouge, une moitié noire, la couture au milieu."""
        red, hr = ROUGE(t)
        dark, hd = E.drap(t, (15, 13, 14), (47, 42, 42), 5, dirt=0.5, worn=0.5, mud=(0.68, 0.50))
        x = t.P[:, 0] + 0.0014 * np.sin(t.P[:, 1] * 160)
        on = L.step(-0.0012, 0.0012, x)
        seam = L.step(0.0030, 0.0008, np.abs(x))
        return L.mix(L.mix(dark, red, on), (12, 9, 10), seam * 0.8), hd * (1 - on) + hr * on - 0.0010 * seam

    def batons(t, c):   # un bâton par client, barrés par cinq
        q = np.stack([t.P[:, 2] + 0.012, t.P[:, 1], t.P[:, 0] * 0], 1).astype(F)
        on = np.zeros(len(t), F)
        for row in range(3):
            y = -0.030 - 0.028 * row
            for k in range(4):
                on = np.maximum(on, E.trait(q, [(-0.020 + 0.0105 * k, y, 0), (-0.019 + 0.0105 * k, y - 0.0205, 0)], 0.0034, 0.0012))
            if row < 2:
                on = np.maximum(on, E.trait(q, [(-0.027, y - 0.016, 0), (0.019, y - 0.004, 0)], 0.0034, 0.0012))
        return L.mix(c, (32, 38, 52), on * (t.P[:, 0] > 0.0) * 0.80)

    ecrit = Z.lire(Z.lignes([('À QUI', 1.0), ('LE TOUR ?', 1.0)], (1024, 512), margin=0.10), 0.262, 0.128, (0.0, 0.066))

    def ecriteau(t):
        c, h = M.timber(t, (62, 47, 35), (124, 98, 72), 6, axis=0, rings=60.0, crack=0.8)
        ink = ecrit(t.V, t.S) * (t.G < 1.9)
        n = L.pmap(lambda k: L.fbm(k, 60, 3, 4), t.P)
        return L.mix(c, (118, 20, 18), ink * np.clip(0.94 + 0.8 * n, 0, 1)), h
    iron = acier(0.50, 0.70, 7, dark=(22, 22, 25), light=(98, 98, 104))
    p.paint(casaque=mi_parti, cuir_tablier=tablier, drap_rouge=ROUGE, corde_gibet=lambda t: M.cord(t, (92, 68, 46), (174, 140, 100), 0.0118), cuir_sangle=E.cuir((30, 21, 17), (76, 53, 39), width=0.036), cuir_ceinture=E.cuir((24, 18, 16), (66, 48, 38), width=0.064),
            metal_fers=iron, metal_roue=acier(0.25, 0.9, 4, light=(140, 140, 146)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.3), metal_lanterne=acier(0.45, 0.7, 8, dark=(16, 16, 18), light=(74, 74, 80)),
            bois_poteau=lambda t: M.timber(t, (52, 41, 33), (108, 88, 68), 5, axis=1, rings=80.0, crack=0.9), bois_traverse=lambda t: M.timber(t, (52, 41, 33), (108, 88, 68), 7, axis=0, rings=80.0, crack=0.9), bois_lien=lambda t: M.bark(t, (46, 35, 27), (100, 78, 58), (24, 18, 14), 7, 60.0, 5.0, 0.4), bois_ecriteau=ecriteau,
            papier_noeud=papier(encre_cagoule, '1000 ÉCUS', (0.106, 0.141), 3), papier_ronce=papier(encre_ronce, '900 ÉCUS', (0.104, 0.138), 5), papier_suaire=papier(encre_crane, '800 ÉCUS', (0.104, 0.138), 8),
            drap_manche=lambda t: E.drap(t, (15, 13, 14), (47, 42, 42), 6, dirt=0.5, worn=0.5), drap_braies=lambda t: E.drap(t, (22, 20, 22), (62, 57, 58), 7, dirt=0.5, mud=(-0.30, -0.46)), chair_avant=V.main_nue('halee', 6, hairy=0.8, dirt=0.6, dirt_color=(56, 42, 32), tattoo=batons),
            cuir_bracelet=E.cuir((24, 18, 16), (70, 51, 40), seed=7), cuir_epaule=E.cuir((22, 17, 15), (58, 43, 34), seed=9), cuir_lisere=E.cuir((20, 16, 14), (58, 43, 35), seed=5), cuir_gant=E.cuir((17, 15, 15), (56, 48, 45), seed=6), cuir_botte=B.cuir_botte((22, 18, 17), (64, 50, 41)), cuir_semelle=E.cuir((22, 18, 16), (52, 40, 32)),
            cuir_cagoule=E.cuir((13, 12, 13), (56, 50, 49), seed=8), fil_clair=E.uni((158, 138, 108)), poil_barbe=E.lisse(E.poil((12, 11, 12), (40, 37, 37), (92, 88, 86), seed=2)))
    p.tile(poil_meche=W.strands((12, 11, 12), (40, 37, 37), (98, 94, 92), 4, 30, wide=0.07, long=0.16), lueur_lampe=T.Swatch(M.lamp_tile((70, 30, 10), (206, 104, 28), (255, 196, 104), 6), 0.10, 0.20, 1.1, unit=True, shade=1.0))
    for k in ('torse_papier_noeud', 'bassin_papier_ronce', 'bassin_papier_suaire'):
        p.finesse(k, 2.2)

    def oeil_mort(t, q, c, h):   # suie autour des yeux, cicatrice qui traverse le mauvais œil
        soot = np.exp(-((np.abs(q[:, 0]) - 0.033) / 0.030) ** 2 - ((q[:, 1] - 0.002) / 0.026) ** 2) * L.step(-0.01, 0.02, q[:, 2])
        return L.mix(c, (24, 17, 16), soot * 0.62), h
    B.peindre_tete(p, v, 'halee', (164, 176, 176), 0.75, seed=8, stubble=1.0, stubble_color=(40, 36, 36), brow=(24, 21, 21), brow_thick=1.4, dirt=0.55, ruddy=0.95, extra=oeil_mort, scars=[([(-0.024, 0.030, 0.09), (-0.032, 0.004, 0.09), (-0.040, -0.026, 0.08)], 0.0030)])
    return p, epee_justice(), ecu_billot()


def epee_justice():
    """Épée de justice : large, le bout carré puisqu'elle ne sert qu'à trancher, et un mot gravé."""
    half = 0.056

    def garde(b, fine):
        L.tube(b, 'metal_garde', [(-0.138, 0.098, 0), (0.0, 0.098, 0), (0.138, 0.098, 0)], [0.0135, 0.0165, 0.0135], 4, n=7)
        for s in (-1, 1):
            K.ball(b, 'metal_garde', (s * 0.148, 0.098, 0), 0.0185, (1, 0, 0), 6, 9)
            K.dome(b, 'metal_laiton', (0, 0.098, s * 0.0135), (0, 0, s), 0.0165, 0.5, 10, 2)
        ang = np.linspace(0, 4 * math.tau, 40)   # un tour de corde de rechange sur la garde
        K.rope(b, 'corde_gibet', np.stack([0.050 + 0.046 * ang / ang[-1], 0.098 + 0.0205 * np.cos(ang), 0.0205 * np.sin(ang)], 1), 0.0060, 44, sides=5)
        for k, (dx, long) in enumerate(((0.0, 0.075), (0.012, 0.055))):
            q = np.array([0.086 + dx, 0.080, 0.012 * (-1) ** k])
            K.rope(b, 'corde_gibet', [q, q + (0.006, -long * 0.5, 0.004), q + (0.002, -long, 0.0)], 0.0056, 7, sides=5)

    def pommeau(b, fine):
        R.tourne(b, 'metal_garde', [(0.0, -0.196), (0.0125, -0.198), (0.0200, -0.212), (0.0265, -0.236), (0.0225, -0.258), (0.0110, -0.268), (0.0, -0.270)], 8, (0, 0, 0), 1, 0.86, 0.0)
        for s, long in ((-1, 0.150), (1, 0.115)):   # chiffon rouge noué sous la main
            P = np.array([[(s * 0.010 + u * 0.011 + 0.014 * math.sin(4 * t + s), -0.200 - long * t, 0.020 * s + 0.010 * math.sin(5 * t)) for u in (-1, 0, 1)] for t in np.linspace(0, 1, 5)])
            H.coque(b, 'drap_rouge', P, 0.0042, np.tile([0, 0, float(s)], (5, 3, 1)))
        K.closed_tube(b, 'drap_rouge', [(0.0195 * math.sin(a), -0.199, 0.0175 * math.cos(a)) for a in np.arange(12) / 12 * math.tau], 0.0070, 6, (0, 1.0, 0))
    w = epee(garde, pommeau, half=half, tip=0.011, edge=lambda y: 0.94 + 0.06 * (y - 0.105) / 1.045, marks=(1.138, 1.142, 1.1455, 1.148, 1.1496))
    size, wide = (2048, 128), 0.600
    read = Z.lire(Z.lignes([('SANS  RANCUNE', 1.0)], size, gap=0.92, margin=0.02), wide, 0.0300, (0.560, 0.0))
    sign = Z.Image.new('L', (256, 128), 0)
    d = Z.ImageDraw.Draw(sign)
    d.line((14, 116, 100, 116), fill=255, width=9)      # la potence
    d.line((30, 116, 30, 14, 92, 14, 92, 50), fill=255, width=9)
    d.line((30, 44, 58, 16), fill=255, width=7)
    d.ellipse((78, 50, 106, 86), outline=255, width=7)
    d.ellipse((150, 20, 242, 112), outline=255, width=9)   # la roue
    for k in range(4):
        a = k / 4 * math.pi + 0.3
        d.line((196 - 44 * math.cos(a), 66 - 44 * math.sin(a), 196 + 44 * math.cos(a), 66 + 44 * math.sin(a)), fill=255, width=6)
    marks = Z.lire(sign, 0.064, 0.032, (0.165, 0.0))

    def lame(t):
        c, h = E.fil(t, (34, 35, 40), (140, 143, 150), seed=9, long=1.04, rust=0.16, notch=0.9)
        x = np.mod(t.V, 2.04 * half) - 1.02 * half
        x = np.where(t.V < 2.04 * half, x, -x)
        ink = np.maximum(read(1.120 - t.S, x), marks(1.120 - t.S, x))
        hole = np.zeros(len(t), F)
        for a, b_ in ((1.008, -0.019), (1.008, 0.019), (0.982, 0.0)):   # les trois trous d'une épée de justice
            hole = np.maximum(hole, L.step(0.0072, 0.0058, np.hypot(t.S - a, x - b_)))
        return L.mix(L.mix(c, (16, 13, 15), ink * 0.90), (7, 6, 8), hole), h - 0.0007 * ink - 0.002 * hole
    w.paint(metal_lame=lame, cuir_prise=E.cuir((74, 18, 16), (138, 42, 34), seed=3), metal_garde=acier(0.35, 0.8, 8, dark=(22, 22, 25), light=(104, 104, 110)), metal_laiton=lambda t: E.laiton(t, (66, 46, 24), (182, 138, 72), seed=4, verdigris=0.2),
            corde_gibet=lambda t: M.cord(t, (92, 68, 46), (174, 140, 100), 0.0060), drap_rouge=ROUGE)
    w.finesse('lame', 1.7)
    return w


def ecu_billot():
    """Bouclier taillé dans son billot : bois de bout, creux pour le cou, cerclage de fer, et l'avis
    de recherche du seigneur cloué d'un coup de hachette."""
    w = Perso('bouclier')
    edge = lambda a: 0.318 * (1 + 0.012 * np.sin(3 * a + 1) + 0.009 * np.sin(5 * a + 2) + 0.005 * np.sin(9 * a))
    f = L.Field(L.ticks(-0.350, 0.350, 0.0046 * STEP), L.ticks(-0.350, 0.350, 0.0046 * STEP), L.ticks(-0.072, 0.030, 0.0036 * STEP))
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.shape(lambda X_, Y, Z_: np.maximum(np.hypot(X_, Y) - edge(np.arctan2(X_, Y)).astype(F), np.abs(Z_ + F(0.022)) - F(0.0245)), lo, hi, 0.003)
    f.path([(0, 0.378, -0.10), (0, 0.378, 0.06)], [0.114, 0.114], 0.008, 4, 'cut')
    CRACKS = ((0.95, 0.10, 0.31, 0.0090), (2.30, 0.13, 0.31, 0.0075), (3.55, 0.08, 0.31, 0.0100), (5.10, 0.12, 0.31, 0.0070))
    face_ = -0.0465
    for k, (a, r0, r1, wide) in enumerate(CRACKS):   # fentes de séchage, plus larges au bord
        P = [((r0 + (r1 - r0) * t) * math.sin(a + 0.05 * math.sin(5 * t + k)), (r0 + (r1 - r0) * t) * math.cos(a + 0.05 * math.sin(5 * t + k)), face_) for t in np.linspace(0, 1, 6)]
        f.stroke(P, wide, 0.013, 0.0, 0.1, 26, 0.002, k)
    for k, (x, y, a, long) in enumerate(((-0.02, -0.12, 0.10, 0.21), (0.05, -0.16, -0.16, 0.18), (-0.05, -0.19, 0.22, 0.16), (0.12, -0.08, 0.05, 0.13), (-0.15, -0.05, -0.30, 0.13), (-0.16, 0.10, 0.45, 0.11), (0.17, 0.12, -0.35, 0.10))):   # coups de lame
        d = np.array([math.cos(a), math.sin(a)]) * long / 2
        f.stroke([(x - d[0], y - d[1], face_), (x, y, face_), (x + d[0], y + d[1], face_)], 0.0062, 0.0085, 0.0012, 0.75, 20, 0.0006, k + 20)
    f.push(lambda q, n: 0.0014 * L.fbm(q, 24, 3, 3) + 0.0040 * L.gnoise(q * F([60, 60, 9]), 4) * L.step(0.6, 0.2, np.abs(n[:, 2])))
    w.put('bouclier', f.object('billot', 'bois_billot', 1500, tidy=False))
    b = L.Kitbag()
    a = np.linspace(0.42, math.tau - 0.42, 44)   # cerclage ouvert au creux du cou
    r = edge(a)
    P = np.stack([r * np.sin(a), r * np.cos(a), a * 0 - 0.022], 1)
    U = np.stack([np.sin(a), np.cos(a), a * 0], 1)
    R.bande(b, 'metal_fers', P, U, 0.034, 0.0058)
    H.rivets(b, 'metal_fers', (P + U * 0.0055)[2::4], U[2::4], 0.0078)
    for (a, r0, r1, _), at in zip(CRACKS, (0.235, 0.245, 0.215, 0.250)):   # crampons en travers des fentes
        c, s = np.array([at * math.sin(a), at * math.cos(a), face_ - 0.0040]), np.array([math.cos(a), -math.sin(a), 0]) * 0.036
        L.tube(b, 'metal_fers', [c - s + (0, 0, 0.016), c - s, c, c + s, c + s + (0, 0, 0.016)], [0.0052, 0.0064, 0.0064, 0.0064, 0.0052], 4, n=9)
    size = (0.168, 0.224)
    placard(b, 'papier_seigneur', lambda u, v: (np.array([0.012 - u, 0.150 - v, face_ - 0.0005]), np.array([0, 0, -1.0])), size, 0.0035, 0.020, 0.07, None, 7, 6)
    h = L.Kitbag()   # la hachette, debout, tranchant vers le bois
    fer_hache(h, 'metal_hachette', [(-0.034, 0.262, 0.300), (-0.012, 0.258, 0.304), (0.020, 0.256, 0.306), (0.052, 0.242, 0.316), (0.084, 0.222, 0.332), (0.104, 0.214, 0.338)], (0.030, 0.030, 0.018, 0.010, 0.0012), 0.010, 9, way=1.0)
    L.tube(h, 'bois_manche', [(0, 0.322, 0), (0, 0.250, 0), (0.001, 0.130, -0.004), (0, 0.010, 0.006), (0, -0.030, 0.010)], [0.0115, 0.0125, 0.0115, 0.0135, 0.0150], 7, n=9)
    y_ = -L.unit(np.array([-0.62, -0.74, -0.24]))
    z_ = L.unit(np.array([0, 0, 1.0]) - y_ * y_[2])
    M_ = np.stack([np.cross(y_, z_), y_, z_], 1)
    H.fusionne(b, h, np.array([0.004, 0.074, face_ + 0.010]) - M_ @ np.array([0, 0.276, 0.112]), M_)
    for y in (0.12, -0.12):   # énarmes
        L.tube(b, 'cuir_enarme', [(-0.085, y, 0.000), (-0.060, y, 0.040), (0.0, y, 0.052), (0.060, y, 0.040), (0.085, y, 0.000)], [0.016] * 5, 6, n=9, flat=0.28, up=(0, 0, 1.0))
    w.bag('bouclier', b, 42)

    def bois(t):
        X_, Y = t.P[:, 0] + 0.030, t.P[:, 1] + 0.020   # le cœur de l'arbre n'est pas au milieu
        w1 = L.pmap(lambda q: L.fbm(q, 6.0, 3, 4), t.P)
        w2 = L.pmap(lambda q: L.fbm(q, 40.0, 3, 5), t.P)
        a = np.arctan2(X_, Y)
        r = np.hypot(X_, Y) * (1 + 0.05 * np.sin(2 * a + 0.7) + 0.03 * np.sin(5 * a)) + 0.016 * w1
        phase = (r + 0.0035 * np.sin(r * 47 + 1)) / 0.0125
        late = np.clip((phase % 1.0 - 0.45) / 0.55, 0, 1) ** 2.2
        rays = L.pmap(lambda q: L.gnoise(q, 6), np.stack([a * 34, r * 10, r * 0], 1).astype(F))
        c = L.mix((92, 62, 41), (164, 122, 82), np.clip(0.58 + 0.55 * w2 + 0.22 * rays, 0, 1))
        c = L.mix(c, (58, 36, 24), late * 0.62)
        c = L.mix(c, (74, 44, 28), L.step(0.115, 0.02, r) * 0.55)
        stain = L.step(0.02, 0.40, L.pmap(lambda q: L.fbm(q, 9, 4, 9), t.P) + 0.75 * np.exp(-((t.P[:, 0] / 0.13) ** 2 + ((t.P[:, 1] + 0.13) / 0.10) ** 2)))
        c = L.mix(c, (34, 18, 15), stain * 0.55)
        deep = L.step(-20, -150, t.C1) + L.step(0.72, 0.35, t.O)
        c = L.mix(c, (26, 16, 12), np.clip(deep, 0, 1) * 0.80)
        rim = np.maximum(L.step(0.55, 0.30, np.abs(t.N[:, 2])), L.step(-0.016, -0.010, np.hypot(t.P[:, 0], t.P[:, 1]) - edge(np.arctan2(t.P[:, 0], t.P[:, 1]))))   # l'écorce
        crust = L.pmap(lambda q: L.ridges(q * F([1, 1, 0.25]), 62, 3, 8), t.P)
        return L.mix(c, L.mix((30, 22, 17), (92, 70, 51), crust), rim), 0.0006 * w2 - 0.0008 * late + 0.0020 * crust * rim
    w.paint(bois_billot=bois, metal_fers=acier(0.50, 0.70, 7, dark=(22, 22, 25), light=(98, 98, 104)), metal_hachette=hache(rust=0.35, seed=5, bevel=0.020), bois_manche=lambda t: M.bark(t, (46, 32, 23), (108, 78, 52), (28, 20, 15), 7, 60.0, 5.0, 0.25),
            cuir_enarme=E.cuir((30, 22, 19), (74, 54, 42)), papier_seigneur=papier(encre_seigneur, '2 SOUS', size, 11))
    w.finesse('bouclier_papier_seigneur', 1.8)
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
