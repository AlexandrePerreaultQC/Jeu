"""PNJ 17, maître naufrageur : trois propositions d'Opus.
17.1 La Veuve des récifs ; 17.2 Le capitaine Baudroie ; 17.3 Le vieux baleinier.
Chacun commande le naufrageur du même numéro (16.1 à 16.3)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import coiffes as Q
import gravures as Z
import habits as H
import marine as S
import membres as C
import poils as W
import teintes as E
import visage as V
from bandit import acier, branche, sous
from chef_bandits import pousse
from naufrageur import VERT, aileron, cheveux_mouilles, harpon, ivoire, voile


def sabre(garde, pommeau, lame='metal_lame', grip='cuir_prise', half=0.056, poignee=(-0.145, 0.080), **more):
    """Sabre d'abordage debout : lame courbe de 0,10 à 0,82 m, la garde du côté du tranchant (+x)."""
    regime(1.0)
    w = Perso('arme')
    f = lambda y: max((y - 0.10) / 0.72, 0.0)
    options = dict(tip=0.150, thick=0.0098, fuller=0.55, tris=900, curve=lambda y: 0.075 * f(y) ** 2, edge=lambda y: float(np.interp(f(y), [0, 0.35, 0.80, 1.0], [0.72, 0.80, 1.06, 1.0])))
    options.update(more)
    w.put('arme', R.lame_epee('lame', lame, half, 0.100, 0.820, **options))
    b = L.Kitbag()
    R.poignee(b, grip, poignee[0], poignee[1], 0.0152, 11, 9, 0.0018)
    garde(b)
    pommeau(b)
    w.bag('arme', b, 42)
    return w


# --- 17.1 : la Veuve des récifs ---------------------------------------------------------------

def gorgone(bag, mat, root, haut, cote, size=0.36, seed=1, levels=6, r=0.0085, bow=0.10, sides=4):
    """Éventail de mer : un corail plat qui se ramifie en dentelle dans le plan (haut, cote)."""
    rnd = random.Random(seed)
    root, up = np.asarray(root, float), L.unit(np.asarray(haut, float))
    side = np.asarray(cote, float)
    side = L.unit(side - up * (side @ up))
    n = np.cross(side, up)
    at = lambda q: root + side * q[0] + up * q[1] + n * bow * (q[0] ** 2 + q[1] ** 2) / size
    stack = [(np.zeros(2), 0.0, size * 0.235, r, 0)]
    while stack:
        p, a, long, w, level = stack.pop()
        e = p + long * np.array([math.sin(a), math.cos(a)])
        m = (p + e) / 2 + rnd.uniform(-0.08, 0.08) * long * np.array([math.cos(a), -math.sin(a)])
        L.tube(bag, mat, [at(p), at(e)] if level > 3 else [at(p), at(m), at(e)], [w, w * 0.80] if level > 3 else [w, w * 0.88, w * 0.80], sides, n=2 if level > 3 else 3, caps=level >= levels - 1)
        if level < levels - 1:
            for s in (-1, 1):
                stack.append((e, a * 0.90 + s * rnd.uniform(0.24, 0.46) - 0.05 * a, long * rnd.uniform(0.70, 0.86), w * 0.76, level + 1))


def nappe_filet(profil, cols, rows, seed=1, wave=0.010):
    """Nœuds d'un voile de filet qui tombe derrière : profil, liste de (y, demi-largeur, z au milieu,
    z au bord), du haut vers le bas."""
    q = np.array(profil, float)
    k = np.linspace(0, 1, len(q))

    def at(u, v):
        s = 2 * v - 1
        y, w, zc, ze = (float(np.interp(u, k, q[:, j])) for j in range(4))
        x = s * w + wave * 0.6 * math.sin(8 * s + 5 * u + seed) * u
        return (x, y + 0.016 * math.cos(5 * s + seed) * u, zc - (zc - ze) * abs(s) ** 2.3 + wave * math.sin(10 * s + 3 * u + seed) * min(2 * u, 1))
    return S.losanges(at, rows, cols), at


def perles(bag, mat, points, r=0.0075, sides=5):
    """Rang de perles le long d'une ligne."""
    P = np.asarray(points, float)
    s = L.arc_length(P)
    count = max(int(s[-1] / (r * 2.05)), 2)
    t = np.linspace(0, s[-1], count)
    for q in np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1):
        K.ball(bag, mat, q, r, rows=4, sides=sides)


def nom_navire(text, size, fond, lettre=(196, 178, 134), seed=1):
    """Planche de poupe peinte au nom d'un navire (habits.coque : S vers le bas, V vers la droite)."""
    w, h = size
    pic = Z.lire(Z.lignes([(text, 1.0)], (1024, int(1024 * h / w)), margin=0.12), w, h, soft=1.0)

    def paint(t):
        c, hh = M.timber(t, (52, 42, 34), (112, 94, 74), seed, axis=0, rings=60.0, crack=0.9)
        n = L.pmap(lambda q: L.fbm(q, 34, 4, seed + 2), t.P)
        x, y = -t.V, t.S - h / 2
        keep = L.step(-0.30, -0.14, n)
        c = L.mix(c, np.asarray(fond, F) * np.clip(1 + 0.5 * n, 0.6, 1.4)[:, None], keep * 0.92)
        frame = np.exp(-((np.minimum(w / 2 - np.abs(x), h / 2 - np.abs(y)) - 0.0062) / 0.0016) ** 2)
        ink = np.maximum(pic(x, y), frame) * (t.G < 1.9) * L.step(-0.34, -0.22, n)
        return L.mix(c, lettre, ink * 0.92), hh + 0.0010 * ink
    return paint


def frange_haut(rim, out, mat='deuil_volant', high=0.024):
    """Petit volant froncé le long d'un bord ouvert (encolure d'un corset)."""
    b = L.Kitbag()
    n = len(rim)
    G = np.zeros((3, n, 3))
    for j in range(n):
        k = j
        w = 0.0050 * math.cos(math.pi * j)
        for i, (y, d) in enumerate(((high, 0.0070), (0.0, 0.0030), (-high * 0.70, 0.0075))):
            G[i, j] = rim[k] + out[k] * (d + (w if i != 1 else 0.0)) + (0, y, 0)
    H.coque(b, mat, G, 0.0045, np.stack([out] * 3))
    return b


def un():
    """La Veuve des récifs : la mer lui a pris son mari, elle lui prend ses navires. Voile de filet,
    flotteurs de verre qui luisent, éventails de corail derrière la nuque, corset en arête de poisson."""
    fresh()
    regime(0.64)
    p = Perso('corps')
    rnd = random.Random(171)
    body = C.tronc(carrure=0.97, poitrine=1.07, taille=0.83, hanches=1.05, femme=True)
    _, gown = H.couche(B.jupe(body.copy(), 0.95, 0.430, (0.172, 0.148), (0.284, 0.262), 13, 0.018, 3, slit=0.24, back=0.06, jag=0.050), None, 0.011, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0050, 8, 3), mesh=False)
    B.haut_bas(p, gown, 'deuil', 'deuil_corps', (900, 2000), weight=sous(0.430, 0.258), mat_bas='deuil_jupe')
    # Corset de cuir noir, l'arête d'un grand poisson en guise de baleines
    hide, jf, inside = R.plastron(gown, 0.0028, 0.003, 0.008, 0.962, 0.116, 0.118, 0.085, keel=0.0, rim=0.0, relief=lambda q, n: 0.0010 * L.fbm(q, 14, 3, 5), name='corset', mat='cuir_corset', tris=1700, bombe=0.0)
    p.put('torse', hide)
    top = H.union(gown, jf)
    bag, fine = L.Kitbag(), L.Kitbag()
    for angles in (np.linspace(-1.12, 1.12, 21), math.pi + np.linspace(-0.84, 0.84, 15)):   # encolure, puis haut du dos
        rim = []
        for a in angles:   # on monte jusqu'au bord de cuir
            ys = np.linspace(1.16, 1.47, 63)
            P = np.array([H._around(jf, y, a, (0, 0.0), 0.0) for y in ys], F)
            out = np.nonzero(inside(P) < 0.0015)[0]
            k = int(out[0]) if len(out) else len(ys) - 1
            rim.append(P[max(k - 1, 0)].astype(float))
        rim = K.smooth_line(np.array(rim), 2)
        n_ = L.unit(rim * (1, 0, 1))
        L.tube(bag, 'metal_argent', rim + n_ * 0.0030, 0.0046, 5, up=n_)
        H.fusionne(bag, frange_haut(rim, n_))
    spine = [np.asarray(top.front(0.0, y), float) + (0, 0, -0.0030) for y in np.linspace(1.272, 0.985, 27)]
    L.tube(bag, 'os_arete', spine, [0.0088 if k % 2 else 0.0052 for k in range(27)], 6, n=27)
    for k, y in enumerate(np.linspace(1.258, 1.004, 11)):
        wide = 0.150 - 0.040 * abs(k - 3.5) / 3.5 * (1.0 if k > 3 else 0.6)
        for s in (-1, 1):
            P = []
            for u in np.linspace(0, 1, 5):
                q = top.front(s * wide * u, y - 0.052 * u ** 1.4 + 0.010 * math.sin(math.pi * u))
                P.append(np.asarray(q, float) + (0, 0, -0.0018))
            L.tube(bag, 'os_arete', P, [0.0056, 0.0050, 0.0044, 0.0034, 0.0010], 4, n=7)
    c = spine[0]   # la tête du poisson, en agrafe
    skull = L.Kitbag()
    L.tube(skull, 'os_arete', [c + (0, 0.002, 0), c + (0, 0.022, -0.004), c + (0, 0.044, -0.004), c + (0, 0.062, 0.000)], [0.0130, 0.0190, 0.0150, 0.0030], 8, n=8, flat=0.55, up=(0, 0, 1.0))
    H.fusionne(bag, skull)
    for s in (-1, 1):
        K.dome(bag, 'noir_orbite', c + (s * 0.0085, 0.030, -0.0125), (s * 0.4, 0, -1.0), 0.0050, 0.4, 7, 1)
    # Colliers de perles, médaillon du capitaine perdu, flotteur au creux du cou
    for k, (drop, wide) in enumerate(((0.050, 0.086), (0.086, 0.100))):
        P = [np.asarray(gown.front(wide * math.sin(a), 1.455 - drop * math.cos(a * 0.94) ** 0.8), float) + (0, 0, -0.0050) for a in np.linspace(-1.45, 1.45, 17)]
        perles(bag, 'perle', P, 0.0066 if k else 0.0056)
    # Éventails de mer : une grande collerette derrière la tête
    for s in (-1, 1):
        for k, (a, size) in enumerate(((0.22, 0.42), (0.74, 0.38), (1.24, 0.28))):
            gorgone(bag, 'gorgone', (s * (0.030 + 0.040 * k), 1.410 - 0.010 * k, 0.142 - 0.012 * k), (s * math.sin(a), math.cos(a), 0.26), (s * math.cos(a), -math.sin(a), 0.0), size, 31 + k * 2 + (s > 0), 7 if k < 2 else 6, 0.0104 - 0.0012 * k, -0.10 * s, 3)
    # Voile de filet sur les épaules et dans le dos, ses flotteurs
    G, at = nappe_filet(((1.452, 0.150, 0.165, 0.080), (1.400, 0.232, 0.188, 0.066), (1.240, 0.262, 0.212, 0.092), (1.000, 0.285, 0.236, 0.118), (0.760, 0.318, 0.284, 0.150), (0.560, 0.350, 0.330, 0.180)), 14, 15, 2)
    S.filet(bag, 'corde_filet', G, 0.0021)
    for u, v, r in ((0.34, 0.24, 0.040), (0.50, 0.66, 0.046), (0.72, 0.36, 0.038), (0.80, 0.84, 0.034), (0.90, 0.56, 0.042), (0.66, 0.08, 0.030)):
        S.flotteur(bag, np.array(at(u, v)) + (0, 0, r * 0.75), r, wire=0.0028)
    c = np.asarray(top.front(0.0, 1.372), float) + (0, 0, -0.030)
    S.flotteur(bag, c, 0.0270, wire=0.0024, corde='metal_argent')
    p.bag('torse', bag, 46)
    # Hanches : chaîne, planches de poupe des navires qu'elle a perdus, traîne d'écume
    low = L.Kitbag()
    belt = K.strap(low, 'cuir_ceinture', gown, K.ring(gown, 0.945, 44), 0.046, 0.009, lift=0.004, n=44, closed=True, smooth=4)
    ring = K.ring(gown, 0.945, 44)
    n_ = L.unit(ring * (1, 0, 1))
    line = np.array([q + n * 0.018 - np.array([0, 0.020 * (1 + math.cos(2 * math.atan2(q[0], -q[2]))) / 2, 0]) for q, n in zip(ring, n_)])
    K.chain(low, 'metal_argent', np.concatenate([line, line[:1]]), 0.0360, 0.0046, None, 7, 4)
    boards = ((0.98, 0.790, 'bois_nom_a', 0.04), (0.98, 0.722, 'bois_nom_b', -0.05), (-0.98, 0.780, 'bois_nom_c', -0.04))
    for a, y, mat, lean in boards:
        w = np.array([math.sin(a), 0, -math.cos(a)])
        q = np.asarray(gown.around(y, a), float) + w * 0.030
        side = L.unit(np.cross((0, 1.0, 0), w)) * -1.0        # vers la droite quand on lit
        up = L.unit(np.array([0, 1.0, 0]) + side * lean)
        G = np.array([[q + side * x + up * -z_ + w * (0.004 - 0.6 * x * x) for x in np.linspace(-0.098, 0.098, 5)] for z_ in (-0.026, -0.009, 0.009, 0.026)])
        H.coque(low, mat, G, 0.0110, np.tile(w, (4, 5, 1)))
        for e in (-1, 1):
            hook = q + side * 0.076 * e + up * 0.018 + w * 0.008
            K.dome(low, 'metal_argent', hook, w, 0.0060, 0.7, 7, 1)
            if mat != 'bois_nom_b':
                top_ = np.asarray(gown.around(0.940, a + 0.30 * e * (1 if a > 0 else 1)), float) + w * 0.022
                K.chain(low, 'metal_argent', [hook, (hook + top_) / 2 + w * 0.006, top_], 0.0210, 0.0028, None, 7, 4)
            else:
                K.chain(low, 'metal_argent', [hook, hook + up * 0.030, hook + up * 0.050], 0.0190, 0.0026, None, 7, 4)
    rows, cols = 10, 25   # la traîne
    G = np.zeros((rows, cols, 3))
    ph = np.random.default_rng(4).uniform(0, 6, 4)
    for i, t in enumerate(np.linspace(0, 1, rows)):
        for j, a in enumerate(np.linspace(1.12, math.tau - 1.12, cols)):
            back = (1 - math.cos(a)) / 2
            y = 0.930 + (0.115 + 0.200 * (1 - back) + 0.045 * abs(math.sin(j * 1.9 + 0.6)) * (j % 2) - 0.930) * t
            q = np.asarray(gown.around(max(y, 0.50), a), float)
            r0 = float(np.hypot(q[0], q[2]))
            r = r0 + 0.013 + (0.060 + 0.150 * back ** 2) * t ** 1.7 + 0.026 * t * math.sin(a * 8 + ph[0] + math.sin(3 * t + ph[1])) + 0.010 * t * math.sin(a * 17 + ph[2])
            G[i, j] = (r * math.sin(a), y, -r * math.cos(a))
    N = L.unit(G * (1, 0, 1))
    H.coque(low, 'deuil_traine', G, 0.0075, N)
    p.bag('bassin', low, 46)
    # Bras : manches étroites, trois flotteurs à l'épaule dans leur filet, volants, bracelets de perles
    arm = B.manche(p, gros=0.96, femme=True, ampleur=0.007, amp=0.005, mat='deuil_manche', room=0.05, tris=560)
    b = L.Kitbag()
    H.volant(b, 'deuil_volant', arm, 0.082, -0.075, 0.008, 0.024, 9, 0.009, 2.3, 5, 19, 0.0055, 0.022, 5)
    S.flotteur(b, (0.030, 0.105, -0.010), 0.054, wire=0.0032)
    S.flotteur(b, (0.108, 0.020, -0.052), 0.038, wire=0.0028)
    S.flotteur(b, (0.112, 0.010, 0.046), 0.032, wire=0.0026)
    for q in ((0.108, 0.020, -0.052), (0.112, 0.010, 0.046)):
        K.rope(b, 'corde_filet', [np.array(q) + (0, 0.034, 0), np.array(q) * (0.8, 1, 0.7) + (0, 0.066, 0), (0.040, 0.100, q[2] * 0.4)], 0.0036, 6, sides=4)
    p.bag('bras_d', b, 46)
    fore = B.avant_manche(p, gros=0.96, femme=True, ampleur=0.004, amp=0.003, mat='deuil_manche', tris=380)
    b = L.Kitbag()
    H.fut(b, 'deuil_volant', fore, (-0.030, -0.075, -0.125), 20, 0.007, (0, -0.010), 0.0055, 0.0)
    for k in range(2):
        a = np.arange(23) / 22 * math.tau
        perles(b, 'perle', [np.asarray(H._around(fore, -0.158 - 0.013 * k, q, (0, -0.012), 0.0050), float) for q in a], 0.0072)
    p.bag('avant_bras_d', b, 46)
    B.main(p, gros=0.97, femme=True, gant=True, tris=1000)
    B.jambes(p, 0.95, 'deuil_braies', haut=-0.045, revers=0.0, sangles=3, metal='metal_argent', ampleur=0.007, tris=(520, 700, 740))
    # Tête : visage blême aux larmes d'encre, longs cheveux trempés, diadème de corail, voile
    v = V.Visage(femme=True, largeur=0.98, longueur=0.95, machoire=0.80, menton=0.80, pommettes=1.14, joues=0.12, nez=0.74, nez_large=0.84, bosse=0.0, arcade=0.38, oeil=1.24, pente=0.13, ouvert=0.50, tombe=0.03, rides=0.0, froncement=0.0, levres=1.32, bouche=0.92, sourire=-0.05, oreilles=0.6, poches=0.05, cou=0.88)
    p.put('tete', v.skin(tris=4200))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0020)
    p.bag('tete', eyes, 80)
    line = ([-0.110, -0.060, -0.030, -0.008, 0.008, 0.020, 0.030, 0.040, 0.062, 0.085, 0.110], [-0.092, -0.092, -0.090, -0.082, -0.060, -0.030, 0.010, 0.034, 0.054, 0.060, 0.060])
    hair, hf = Q.cheveux(v, 'chevelure', 'poil_tete', 0.014, 1000, 5, line=line, way=lambda x, y, f: (x * 7, -0.30 - 0.9 * L.step(0.05, -0.02, y), x * 0 - 0.8))
    p.put('tete', hair)
    strands = L.Kitbag()
    cheveux_mouilles(strands, 'poil_meche', hf, top, 9, 22, (0.34, 0.50), 1.712, 1.74, (0.026, 0.044), (0.090, 0.112, 0.124, 0.140), 0.014)
    lines, up, wide = [], [], []
    for s in (-1, 1):   # les longues mèches de devant, jusqu'à la taille
        for k, (x, end) in enumerate(((0.062, 1.060), (0.054, 1.150), (0.046, 1.245), (0.070, 1.180))):
            P = [v.at(s * (0.010 + 0.012 * k), 0.092, 0.040), v.at(s * x * 0.86, 0.066, 0.064), v.at(s * (x + 0.020), 0.010, 0.060), v.at(s * (x + 0.020), -0.060, 0.054), np.array([s * (0.100 - 0.010 * k), 1.450, -0.095]), np.array([s * (0.108 - 0.014 * k), 1.340, -0.150]), np.array([s * (0.104 - 0.018 * k + 0.012 * math.sin(k)), end, -0.170])]
            P = pousse(top, pousse(hf, L.spline(np.array(P, float), 15), 0.004), 0.016)
            lines.append(K.smooth_line(P, 1))
            up.append(np.array([s * 0.6, 0.1, -0.8]))
            wide.append(0.034 - 0.004 * k)
    W.locks(strands, 'poil_meche', lines, wide, up, 0.30, 5, 12, 0.04)
    p.bag('tete', strands, 70, False)
    b = L.Kitbag()
    band = np.array([H._around(hf, 1.704 + 0.016 * (1 - math.cos(a)), a, (0, 0.012), 0.004) for a in np.arange(30) / 30 * math.tau])
    R.cercle(b, 'cuir_corset', band, 0.022, 0.0050, (0, 1.0, 0))
    perles(b, 'perle', [band[k % 30] + (0, -0.012, 0) + L.unit((band[k % 30] - (0, 1.70, 0.012)) * (1, 0, 1)) * 0.0050 for k in range(-9, 10)], 0.0062)
    for k, a in enumerate(np.linspace(-1.62, 1.62, 13)):   # diadème de corail rouge
        i = int(round(a / math.tau * 30)) % 30
        w = np.array([math.sin(a), 0, -math.cos(a)])
        long = (0.118 - 0.034 * abs(a) ** 1.2) * (1.0 if k % 2 == 0 else 0.68)
        branche(b, 'corail', band[i] + (0, 0.004, 0), (w[0] * 0.62, 1.0, w[2] * 0.42), max(long, 0.040), 0.0105 if k % 2 == 0 else 0.0085, 40 + k, 4 if k % 2 == 0 else 2, 6, 0.10)
    neck = []
    for a in np.arange(28) / 28 * math.tau:   # ras-du-cou, une perle devant
        y = 1.474 + 0.014 * (1 - math.cos(a))
        q = [np.asarray(H._around(g_, y, a, (0, 0.022), 0.0045), float) for g_ in (v.f, gown)]
        neck.append(max(q, key=lambda e: math.hypot(e[0], e[2] - 0.022)))
    neck = K.smooth_line(np.array(neck), 2, True)
    R.cercle(b, 'cuir_corset', neck, 0.024, 0.0045, (0, 1.0, 0))
    K.ball(b, 'perle', neck[0] + (0, -0.018, -0.007), 0.0095, (0, 1.0, 0), 6, 8, 1.25)
    turns, V_ = np.linspace(-1.22, 1.22, 13), np.zeros((9, 13, 3))   # voilette de deuil, jusqu'au bout du nez
    for j, a in enumerate(turns):
        w, far = np.array([math.sin(a), 0, -math.cos(a)]), 0.0
        for i, t in enumerate(np.linspace(0, 1, 9)):
            shift = a + (turns[1] - turns[0]) * (0.25 if i % 2 else -0.25)
            w = np.array([math.sin(shift), 0, -math.cos(shift)])
            y = 1.708 - (0.112 - 0.030 * (a / 1.22) ** 2) * t
            q = np.asarray(H._around(v.f, y, shift, (0, 0.012), 0.0), float)
            far = max(far, math.hypot(q[0], q[2] - 0.012) + 0.0075)
            V_[i, j] = np.array([0, y, 0.012]) + w * far
    S.filet(b, 'noir_voilette', V_, 0.00085)
    G, at = nappe_filet(((1.742, 0.095, 0.120, 0.004), (1.680, 0.132, 0.156, -0.004), (1.580, 0.158, 0.182, 0.020), (1.480, 0.186, 0.200, 0.046), (1.400, 0.214, 0.214, 0.074)), 10, 8, 5, 0.006)
    S.filet(b, 'corde_filet', G, 0.0020)
    for u, v_, r in ((0.55, 0.02, 0.024), (0.55, 0.98, 0.024), (0.80, 0.50, 0.032)):
        S.flotteur(b, np.array(at(u, v_)) + (0.016 * (2 * v_ - 1), 0, r * 0.4), r, wire=0.0022)
    p.bag('tete', b, 46)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.055) | (q[:, 1] > 1.740))
    # --- Peinture
    BLACK = ((13, 12, 14), (47, 43, 46))

    def ecume(t, c, y0, y1, seed=3):
        """Le noir passe au vert profond, puis l'ourlet blanchit comme une vague qui se brise."""
        n = L.pmap(lambda q: L.fbm(q, 7, 4, seed), t.P)
        d = (t.P[:, 1] - y0) / (y1 - y0) + 0.22 * n          # 0 à l'ourlet, 1 en haut
        c = L.mix(c, L.mix((10, 30, 32), (34, 78, 76), np.clip(0.5 + 0.9 * n, 0, 1)), L.step(0.95, 0.30, d) * 0.82)
        d1, d2 = L.pmap(lambda q: np.stack(L.cells(q + 0.02 * np.stack([L.gnoise(q * 22, k) for k in range(3)], 1), 30, seed + 1)[:2], 1), t.P).T
        lace = L.step(0.150, 0.040, d2 - d1)                       # dentelle d'écume
        foam = L.step(0.34, 0.06, d)
        c = L.mix(c, (132, 142, 136), np.clip(lace * foam + L.step(0.055, 0.01, d) * 0.9, 0, 1) * 0.86)
        for k, level in enumerate((0.42, 0.62)):                  # deux laisses de mer plus haut
            c = L.mix(c, (96, 112, 108), np.exp(-(((d - level) / 0.018) ** 2)) * 0.50)
        return c

    def jupe(t):
        c, h = E.drap(t, *BLACK, 3, weave=0.0024, dirt=0.25, worn=0.45)
        return ecume(t, c, 0.440, 0.900), h

    def traine(t):
        c, h = E.drap(t, *BLACK, 5, weave=0.0024, dirt=0.25, worn=0.45)
        c = ecume(t, c, 0.130, 0.800, 6)
        return L.mix(c, c * 0.45, L.step(2.2, 2.6, t.G)), h

    def corps(t):   # gorge nue, bord de dentelle, puis le drap noir
        c, h = E.drap(t, *BLACK, 3, weave=0.0024, dirt=0.25, worn=0.4)
        x, y, z = t.P[:, 0], t.P[:, 1], t.P[:, 2]
        d = np.sqrt((x / 0.090) ** 2 + ((y - 1.470) / 0.112) ** 2) - 1.0 + 6.0 * np.clip(z + 0.015, 0, 1)
        skin, hs = V.main_nue('pale', 3, dirt=0.05)(t)
        skin = skin * (1 - 0.10 * L.step(0.5, 0.2, t.O))[:, None]
        on = L.step(0.03, -0.03, d)
        c, h = L.mix(c, skin, on), h * (1 - on) + hs * on
        a = np.arctan2(x, y - 1.470)
        edge = np.exp(-(((d - 0.035 - 0.030 * np.abs(np.sin(a * 16))) / 0.030) ** 2))
        return L.mix(c, (112, 118, 114), edge * 0.70 * (z < 0.0)), h

    def flotteur(t):
        n = L.pmap(lambda q: L.fbm(q, 46, 3, 3), t.P)
        up_ = 0.5 + 0.5 * t.N[:, 1]
        c = L.mix((8, 92, 66), (62, 204, 150), np.clip(0.18 + 0.75 * up_ ** 1.5 + 0.6 * n, 0, 1))
        shine = L.step(0.90, 0.975, t.N @ L.unit(np.array([0.45, 0.75, -0.5])).astype(F))
        return L.mix(c, (196, 244, 222), shine * 0.85), np.zeros(len(t), F)

    def corail(low, mid, high, seed):
        def paint(t):
            n = L.pmap(lambda q: L.fbm(q, 60, 3, seed), t.P)
            d1 = L.pmap(lambda q: L.cells(q, 210, seed + 1)[0], t.P)
            c = L.mix(low, mid, np.clip(0.55 + 0.9 * n, 0, 1))
            return L.mix(c, high, L.step(0.34, 0.16, d1) * 0.62), 0.0007 * L.step(0.40, 0.10, d1)
        return paint

    def larmes(t, q, c, h):
        """Paupières et lèvres noires ; l'encre a coulé sur les joues."""
        x, y = np.abs(q[:, 0]), q[:, 1]
        front_ = L.step(-0.01, 0.02, q[:, 2])
        n = L.pmap(lambda k: L.fbm(k, 55, 3, 6), t.P)
        lid = np.exp(-(((x - 0.0345) / 0.0205) ** 2 + ((y - 0.0045) / 0.0098) ** 2) ** 1.4)
        drip = np.zeros(len(t), F)
        for x0, end, w in ((0.0300, -0.078, 0.0016), (0.0385, -0.046, 0.0012)):
            line_ = x0 + 0.0022 * np.sin(y * 150 + x0 * 900) + 0.05 * np.clip(-y - 0.02, 0, 1)
            drip = np.maximum(drip, np.exp(-(((x - line_) / (w * (1 + 0.5 * np.exp(-(((y - end) / 0.006) ** 2))))) ** 2)) * L.step(end - 0.004, end + 0.004, y) * (y < 0.0))
        c = L.mix(c, (13, 14, 18), np.clip(lid * (1.0 + 0.7 * n) + drip * 0.92, 0, 1) * front_ * 0.93)
        lips_ = np.exp(-(((x / 0.0235) ** 2 + ((y + 0.0715) / 0.0080) ** 2) ** 1.6))
        return L.mix(c, (104, 14, 24), lips_ * front_ * 0.88), h

    def perle(t):
        up_ = 0.5 + 0.5 * t.N[:, 1]
        c = L.mix((92, 88, 90), (196, 190, 182), up_ ** 0.8)
        return L.mix(c, (232, 230, 226), L.step(0.88, 0.97, t.N @ L.unit(np.array([0.4, 0.8, -0.45])).astype(F))), np.zeros(len(t), F)
    silver = lambda t: E.acier(t, (34, 36, 40), (156, 160, 166), polish=0.95, rust=0.05, seed=4)
    p.paint(deuil_corps=corps, deuil_jupe=jupe, deuil_traine=traine, deuil_manche=lambda t: E.drap(t, *BLACK, 4, weave=0.0022, dirt=0.2, worn=0.4), deuil_volant=lambda t: (lambda c, h: (L.mix(c, (110, 120, 116), np.exp(-(((t.G - 1.005) / 0.0040) ** 2)) * 0.75), h))(*E.drap(t, *BLACK, 7, weave=0.0024, dirt=0.2, worn=0.5)), deuil_braies=lambda t: E.drap(t, *BLACK, 8),
            cuir_corset=E.cuir((14, 13, 15), (54, 48, 50), seed=5), cuir_ceinture=E.cuir((16, 14, 15), (56, 48, 48), width=0.046), cuir_gant=E.cuir((15, 14, 16), (52, 48, 50), seed=6), cuir_botte=B.cuir_botte((18, 16, 17), (58, 50, 48), (84, 82, 74), 0.6), cuir_sangle=E.cuir((18, 16, 16), (56, 48, 46), width=0.022), cuir_semelle=E.cuir((18, 15, 14), (46, 38, 34)),
            metal_argent=silver, os_arete=lambda t: M.ossuary(t, (112, 104, 86), (206, 198, 176), 4, crack=0.4), noir_orbite=E.uni((12, 11, 12)), noir_voilette=E.uni((10, 9, 11)), perle=perle, lueur_flotteur=flotteur, corde_filet=lambda t: M.cord(t, (58, 58, 48), (134, 128, 104), 0.0024),
            gorgone=corail((44, 9, 20), (112, 24, 38), (176, 88, 84), 4), corail=corail((96, 15, 14), (172, 38, 30), (222, 128, 106), 5),
            bois_nom_a=nom_navire("L'ESPÉRANCE", (0.196, 0.052), (30, 58, 84), seed=3), bois_nom_b=nom_navire('LE FIDÈLE', (0.196, 0.052), (92, 28, 22), seed=5), bois_nom_c=nom_navire('SAINTE-ANNE', (0.196, 0.052), (34, 66, 48), seed=7),
            poil_tete=E.lisse(E.poil((13, 13, 16), (40, 42, 48), (78, 84, 92), (0, -1, 0.3), seed=2)))
    p.tile(poil_meche=T.Swatch(M.strand_tile((12, 12, 15), (42, 46, 52), (150, 158, 158), 4, 30, wave=0.02, gap=0.5), 0.45, 0.09, 1.0, unit=True))
    for start in ('bassin_bois_nom', 'torse_bois_nom'):
        p.finesse(start, 2.4)
    B.peindre_tete(p, v, 'pale', (164, 196, 196), 0.75, seed=6, brow=(38, 34, 38), brow_thick=0.42, dirt=0.0, ruddy=0.45, extra=larmes, lips=0.6, eye_shadow=0.35, age=0.0)
    return p, sabre_corail(corail, flotteur), None


def sabre_corail(corail, flotteur):
    """Sabre pris par le corail : la garde a poussé autour de la main, un flotteur luit au pommeau."""
    def garde(b):
        L.tube(b, 'metal_argent', [(-0.066, 0.098, 0), (-0.030, 0.088, 0), (0.012, 0.086, 0), (0.048, 0.080, 0)], [0.0070, 0.0100, 0.0110, 0.0090], 8, n=9)
        K.ball(b, 'metal_argent', (-0.070, 0.099, 0), 0.0110, rows=5, sides=8)
        rnd = random.Random(6)
        for k, z in enumerate((-0.030, -0.012, 0.010, 0.030)):   # panier : quatre branches de corail
            P = [(0.040, 0.082, z * 0.4), (0.056, 0.045, z), (0.060 - 0.004 * abs(k - 1.5), -0.010, z * 1.15), (0.054, -0.070, z), (0.030, -0.116, z * 0.5), (0.008, -0.136, 0)]
            P = [np.array(q) + (rnd.uniform(-0.003, 0.003), 0, rnd.uniform(-0.003, 0.003)) for q in P]
            L.tube(b, 'corail', P, [0.0088, 0.0076, 0.0070, 0.0068, 0.0072, 0.0060], 6, n=14)
            for j, y in enumerate((0.030, -0.030, -0.084)):
                if (j + k) % 2 == 0:
                    q = np.array([np.interp(y, (-0.136, -0.070, 0.045, 0.082), (0.010, 0.054, 0.056, 0.040)), y, z])
                    branche(b, 'corail', q, (1.0, 0.35 - 0.3 * j, z * 14), 0.040, 0.0058, 10 * k + j, 2, 5, 0.10)
        for y0, y1 in ((0.030, 0.010), (-0.040, -0.060)):
            L.tube(b, 'corail', [(0.052, y0, -0.030), (0.064, (y0 + y1) / 2, 0.0), (0.052, y1, 0.030)], [0.0055, 0.0050, 0.0055], 5, n=6)
        for k, (x, y, z) in enumerate(((-0.020, 0.105, 0.010), (0.018, 0.108, -0.010), (0.004, 0.106, 0.012))):   # il grimpe sur la lame
            branche(b, 'corail', (x, y, z), (0.25 * (k - 1), 1.0, 0.10 * (1 if z > 0 else -1)), 0.085 - 0.014 * k, 0.0068, 70 + k, 4, 5, 0.10)

    def pommeau(b):
        S.flotteur(b, (0, -0.176, 0), 0.0270, wire=0.0026, corde='metal_argent')
        K.dome(b, 'metal_argent', (0, -0.146, 0), (0, -1.0, 0), 0.0160, 0.6, 10, 1)
    w = sabre(garde, pommeau)

    def lame(t):   # acier sombre, vagues à l'acide
        c, h = E.fil(t, (28, 34, 40), (146, 158, 164), seed=5, long=0.72, notch=0.7, rust=0.10, fuller=0.55)
        n = L.pmap(lambda q: L.fbm(q, 9, 3, 4), t.P)
        wave = np.sin((t.S * 1.0 + 0.016 * np.sin(t.P[:, 0] * 130)) * 210 + 7 * n)
        c = c * (1 - 0.22 * L.step(0.1, 0.6, wave) * (np.asarray(t.G) < 0.86))[:, None]
        return c, h
    w.paint(metal_lame=lame, metal_argent=lambda t: E.acier(t, (34, 36, 40), (156, 160, 166), polish=0.95, rust=0.05, seed=4), corail=corail((96, 15, 14), (172, 38, 30), (222, 128, 106), 5), lueur_flotteur=flotteur, cuir_prise=E.cuir((15, 14, 16), (54, 50, 52), seed=6))
    return w


# --- 17.2 : le capitaine Baudroie --------------------------------------------------------------

GUEULE_HAUT = lambda x: 1.698 - 5.8 * np.asarray(x) ** 2          # les deux lèvres, vues de face
GUEULE_BAS = lambda x: 1.532 + 2.0 * np.asarray(x) ** 2


def tete_baudroie():
    """Casque forgé en tête de baudroie : la gueule, plus large que le visage, sert de fenêtre ; bosses
    des yeux, mâchoire en avant, verrues et rivets. Rend le volume et le même sans ses ouvertures."""
    f = L.Field(L.ticks(-0.228, 0.228, 0.0031 * STEP), L.ticks(1.436, 1.880, 0.0031 * STEP), L.ticks(-0.285, 0.215, 0.0031 * STEP))
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.ell((0, 1.662, 0.010), (0.178, 0.168, 0.172), 0.03)
    f.ell((0, 1.542, -0.052), (0.180, 0.082, 0.158), 0.05)                                       # mâchoire du bas
    f.ell((0, 1.716, -0.082), (0.150, 0.080, 0.100), 0.04)
    f.ell((0.100, 1.800, -0.066), (0.046, 0.042, 0.048), 0.022, None, both=True)                 # bosses des yeux
    xs = np.linspace(-0.148, 0.148, 13)
    f.path([(x, GUEULE_HAUT(x) + 0.013, -0.182 + 4.6 * x * x) for x in xs], [0.0205] * 13, 0.014, 30)
    f.path([(x, GUEULE_BAS(x) - 0.016, -0.212 + 5.6 * x * x) for x in xs], [0.0225] * 13, 0.016, 30)
    f.shape(lambda X, Y, Z: F(1.456) - Y, lo, hi, 0.004, 'keep')
    plein = f.copy()
    f.shape(lambda X, Y, Z: np.maximum(np.maximum(np.maximum(GUEULE_BAS(X).astype(F) - Y, Y - GUEULE_HAUT(X).astype(F)), np.abs(X) - F(0.146)), Z + F(0.010)), lo, hi, 0.006, 'cut')
    f.ell((0, 1.632, 0.004), (0.152, 0.150, 0.146), 0.01, None, 'cut')
    f.shape(lambda X, Y, Z: np.maximum(np.hypot(X, Z - F(0.004)) - F(0.132), Y - F(1.600)), lo, hi, 0.006, 'cut')
    rnd = random.Random(9)
    spots = []
    for k in range(60):   # verrues du poisson, repoussées au marteau
        a, y = rnd.uniform(0, math.tau), rnd.uniform(1.50, 1.83)
        q = plein.around(y, a, (0, 0.01))
        if q is not None and not (abs(q[0]) < 0.150 and q[2] < -0.10 and 1.50 < y < 1.72):
            spots.append((q, rnd.uniform(0.010, 0.020), rnd.uniform(0.0030, 0.0065)))
    for k in range(24):   # rivets de la couture, d'une tempe à l'autre par l'arrière
        a = 1.05 + (k + 0.5) / 24 * (math.tau - 2.10)
        spots.append((plein.around(1.640, a, (0, 0.01)), 0.0066, 0.0042))
    f.lumps([q for q in spots if q[0] is not None])
    for k in range(3):   # ouïes
        P = [plein.around(y, 1.72 + 0.115 * k + 0.05 * math.sin((y - 1.50) * 26), (0, 0.01)) for y in (1.595, 1.560, 1.520, 1.490)]
        f.stroke(np.array(P, float), 0.0058, 0.0080, 0.0026, 0.5, 14, both=True)

    def plaques(p, n):   # la tôle du crâne recouvre celle des joues
        over = L.step(1.626, 1.630, p[:, 1]) * (p[:, 2] > -0.06)
        return 0.0030 * over + 0.0012 * L.fbm(p, 26, 3, 5)
    f.push(plaques, lo, hi, 0.03)
    return f, plein


def dents_baudroie(b, mat='dent_aiguille'):
    """Aiguilles de toutes tailles, plantées dans les deux lèvres ; courtes devant les yeux."""
    rnd = random.Random(4)
    for up, count in ((True, 17), (False, 18)):
        for k in range(count):
            x = ((k + 0.5) / count * 2 - 1) * 0.136 + rnd.uniform(-0.003, 0.003)
            e = abs(x) / 0.136
            if up:
                root = np.array([x, GUEULE_HAUT(x) + 0.006, -0.186 + 4.6 * x * x])
                long = (0.026 if e < 0.42 else 0.058 - 0.030 * max(e - 0.75, 0) * 4) * rnd.uniform(0.75, 1.20)
                way = np.array([x * 0.8, -1.0, -0.10])
            else:
                root = np.array([x, GUEULE_BAS(x) - 0.008, -0.216 + 5.6 * x * x])
                long = (0.044 if e < 0.40 else 0.076 - 0.045 * max(e - 0.70, 0) * 3) * rnd.uniform(0.60, 1.12)
                way = np.array([x * 0.6, 1.0, 0.04])
            way = L.unit(way)
            mid = root + way * long * 0.5 + (0, 0, -0.006)
            L.tube(b, mat, [root - way * 0.010, mid, root + way * long + (0, 0, 0.004)], [0.0064, 0.0044, 0.0005], 5, n=4)


def ancre(bag, mat, at, normal, size=0.10, up=(0, 1.0, 0)):
    """Petite ancre à jas, de face."""
    b, put = X.pose(bag, at, normal, up, size)
    L.tube(b, mat, [(0, 0.44, 0), (0, 0, 0), (0, -0.46, 0)], [0.050, 0.056, 0.070], 6, n=4)
    L.tube(b, mat, [(-0.24, 0.30, 0), (0, 0.31, 0), (0.24, 0.30, 0)], [0.036, 0.046, 0.036], 6, n=4)
    L.tube(b, mat, [(-0.40, -0.14, 0), (-0.30, -0.36, 0), (0, -0.50, 0), (0.30, -0.36, 0), (0.40, -0.14, 0)], [0.012, 0.050, 0.064, 0.050, 0.012], 6, n=13)
    for s in (-1, 1):
        L.tube(b, mat, [(s * 0.26, -0.20, 0), (s * 0.36, -0.27, 0), (s * 0.47, -0.30, 0)], [0.010, 0.050, 0.008], 5, n=5)
    X.anneau(b, mat, (0, 0.55, 0), 0.105, 0.030, (0, 0, 1.0), 12, 5)
    put()


def coquille(bag, mat, at, normal, up, size=0.085, ribs=9, high=0.42):
    """Coquille de pétoncle bombée, côtes en éventail : garde d'un sabre, épaulière, boucle."""
    c, n = np.asarray(at, float), L.unit(np.asarray(normal, float))
    u = np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    w = np.cross(u, n)
    rows, cols = 7, ribs * 4 + 1
    G = np.zeros((rows, cols, 3))
    for i, t in enumerate(np.linspace(0.06, 1.0, rows)):
        for j, v in enumerate(np.linspace(-1, 1, cols)):
            a = v * 1.28
            rib = math.cos(v * ribs * math.pi)
            r = size * t * (1 - 0.16 * v * v) * (1 + 0.030 * rib * t)
            G[i, j] = c + w * math.sin(a) * r * 1.05 + u * (math.cos(a) * r - size * 0.42) + n * (size * high * math.sin(math.pi * min(0.25 + 0.75 * t, 1.0)) * (1 - 0.45 * v * v) + size * 0.045 * rib * t)
    N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    N = L.unit(N) * np.sign((N * n).sum(-1).mean())
    H.coque(bag, mat, G, size * 0.055, N)


def verre(bag, mat, at, normal, r, high, sides=24, rings=5):
    """Vitre bombée fermée jusqu'au centre."""
    n = L.unit(np.asarray(normal, float))
    u = L.unit(np.cross(n, (0.31, 0.2, 0.93)))
    w = np.cross(n, u)
    a = np.arange(sides) / sides * math.tau
    prof = [(0.002, 1.0)] + [(math.sin(k / rings * math.pi / 2), math.cos(k / rings * math.pi / 2)) for k in range(1, rings + 1)] + [(1.0, -0.25)]
    P = np.array([np.asarray(at, float) + r * q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) + n * r * high * h for q, h in prof])
    bag.grid(mat, P, np.linspace(0, 1, len(prof)) * r, np.linspace(0, 1, sides + 1) * r * 6, closed=True, caps=False)


def basques(bag, mat, field, top, low, angles, out, rows=9, cols=15, seed=1, thick=0.0052, split=None, jag=0.018):
    """Basques d'habit pendues au ceinturon, évasées vers l'arrière : angles autour du corps (0 devant)."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 4)
    G = np.zeros((rows, cols, 3))
    for i, t in enumerate(np.linspace(0, 1, rows)):
        for j, v in enumerate(np.linspace(0, 1, cols)):
            a = angles[0] + (angles[1] - angles[0]) * v
            w = np.array([math.sin(a), 0, -math.cos(a)])
            base = np.asarray(field.around(top, a), float)
            hem = low + 0.030 * math.cos((v - 0.5) * math.pi * 2) * -1 + jag * (math.sin(v * 23 + ph[0]) * 0.5 + 0.5 * math.sin(v * 41 + ph[1]))
            y = top + (hem - top) * t
            fold = 0.013 * t ** 0.8 * math.sin(v * math.pi * 7 + ph[2] + 0.6 * t)
            away = max(w[2], 0) * out + 0.35 * out
            G[i, j] = base + w * (0.010 + away * t ** 1.25 + fold) + (0, y - base[1], 0)
    H.coque(bag, mat, G, thick)
    return G


def aquarium(c, r):
    """Ce qu'on voit par le hublot du ventre : de l'eau bleue, deux poissons dorés, des bulles, des herbes."""
    def paint(t):
        x, y = -(t.P[:, 0] - F(c[0])) / F(r), (t.P[:, 1] - F(c[1])) / F(r)
        n = L.pmap(lambda q: L.fbm(q, 26, 3, 5), t.P)
        k = L.mix((4, 30, 66), (26, 126, 170), np.clip(0.42 + 0.52 * y + 0.5 * n, 0, 1))
        ray = np.exp(-(((x * 0.9 + 0.45 * y - 0.35 + 0.05 * n) / 0.10) ** 2)) + 0.7 * np.exp(-(((x * 0.9 + 0.45 * y + 0.12) / 0.06) ** 2))
        k = L.mix(k, (96, 196, 214), np.clip(ray * L.step(-0.7, 0.9, y) * 0.45, 0, 1))
        for x0, w, top_ in ((-0.62, 0.07, 0.10), (-0.36, 0.06, -0.22), (0.44, 0.07, -0.06), (0.68, 0.06, 0.20), (0.10, 0.05, -0.42)):
            line = x0 + 0.08 * np.sin(5 * y + x0 * 7)
            k = L.mix(k, (6, 44, 34), np.exp(-(((x - line) / w) ** 2)) * L.step(top_ + 0.05, top_ - 0.12, y) * 0.92)
        for fx, fy, sz, way, tone in ((0.10, 0.18, 0.40, 1, (236, 148, 48)), (-0.30, -0.24, 0.26, -1, (214, 108, 40))):
            u, v_ = (x - fx) / sz * way, (y - fy - 0.03 * np.sin(6 * (x - fx))) / sz
            body = np.hypot(u / 0.62, v_ / 0.30)
            tail = np.maximum(np.abs(v_) - 0.42 * np.clip(-u - 0.48, 0, 1) - 0.02, np.maximum(-0.98 - u, u + 0.45))
            fin_ = np.maximum(np.abs(u + 0.05) - 0.20 * np.clip((0.56 - v_) / 0.35, 0, 1), np.maximum(0.18 - v_, v_ - 0.52))
            on = np.maximum(np.maximum(L.step(1.05, 0.92, body), L.step(0.02, -0.02, tail)), L.step(0.02, -0.02, fin_))
            k = L.mix(k, np.asarray(tone, F) * np.clip(0.80 + 0.5 * v_ + 0.25 * np.sin(u * 22), 0.4, 1.2)[:, None], on)
            k = L.mix(k, (16, 14, 12), L.step(0.065, 0.045, np.hypot(u - 0.38, v_ - 0.05)))
        for bx, by, br in ((0.46, 0.42, 0.055), (0.52, 0.58, 0.040), (0.42, 0.70, 0.030), (-0.58, 0.40, 0.045), (-0.52, 0.56, 0.030)):
            e = np.hypot(x - bx, y - by) / br
            k = L.mix(k, (176, 226, 230), np.exp(-(((e - 0.9) / 0.22) ** 2)) * 0.8)
        return k, np.zeros(len(t), F)
    return paint


def deux():
    """Le capitaine Baudroie : une armure de plongée forgée en poisson des abysses. Sa gueule encadre son
    visage, une lampe pend devant lui au bout d'une perche, des poissons nagent dans son ventre."""
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(172)
    body = C.tronc(carrure=1.08, poitrine=1.08, taille=1.20, hanches=1.06, ventre=0.42, voute=0.16)
    _, suit = H.couche(B.jupe(body.copy(), 0.94, 0.560, (0.212, 0.186), (0.282, 0.260), 10, 0.013, 4, slit=0.16, jag=0.020), None, 0.012, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0070, 7, 6), mesh=False)
    B.haut_bas(p, suit, 'combinaison', 'cuir_combi', (700, 1400), weight=sous(0.560, 0.250))

    def lames_(q, n):   # la cuirasse : lames horizontales qui se recouvrent, comme une carapace
        y = q[:, 1] + 0.10 * np.abs(q[:, 0])
        u = ((y - 0.985) / 0.0560) % 1.0
        h = 0.0105 * (1 - u) * L.step(0.985, 0.990, y) * L.step(1.372, 1.362, y) * L.step(0.985, 0.995, q[:, 1])      # rien ne dépasse sous l'ourlet de laiton
        around = np.hypot(q[:, 0], q[:, 1] - 1.168)
        keep = 1 - L.step(0.114, 0.106, around) * (q[:, 2] < 0)
        return h * keep
    shell, jf, inside = R.plastron(suit, 0.0028, 0.006, 0.009, 0.975, 0.122, 0.102, 0.0, keel=0.0, rim=0.0042, relief=lames_, name='cuirasse', mat='metal_carapace', tris=3000, bombe=0.030)
    p.put('torse', shell)
    p.cache('combinaison_haut', lambda q: inside(q) > 0.018)      # sous l'acier, l'étoffe ne suit pas les bras
    top = H.union(suit, jf)
    bag, web = L.Kitbag(), L.Kitbag()
    # Collet, puis le hublot du ventre
    pose_ = lambda a, q, y: (0.0, -0.062 * min(max(q - 0.158, 0) / 0.030, 1.0) * max(math.cos(a), 0) ** 0.8 + 0.010 * max(q - 0.158, 0) / 0.030 * math.sin(a) ** 2)
    R.tourne(bag, 'metal_cuivre', [(0.150, 1.486), (0.160, 1.470), (0.176, 1.446), (0.190, 1.424), (0.193, 1.414), (0.186, 1.408)], 32, (0, 0, 0.004), 1, 1, 0.0, pose_)
    R.tourne(bag, 'metal_laiton', [(0.142, 1.512), (0.160, 1.511), (0.166, 1.503), (0.166, 1.488), (0.158, 1.478), (0.146, 1.470)], 32, (0, 0, 0.004), 1, 1, 0.0)
    for k in range(12):
        a = (k + 0.5) / 12 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        K.dome(bag, 'metal_cuivre', w * 0.165 + (0, 1.4955, 0.004), w, 0.0080, 0.8, 7, 1)
    c = np.asarray(top.front(0.0, 1.168), float)
    regime(1.0)
    eau = c + (0, 0, -0.012)
    R_ = L.Kitbag()
    a = np.arange(30) / 30 * math.tau
    for r, z, w_ in ((0.098, -0.004, 0.0165), (0.092, -0.022, 0.0110)):
        K.closed_tube(bag, 'metal_laiton', [c + (r * math.sin(q), r * math.cos(q), z) for q in a], w_, 7, (0, 0, -1.0))
    verre(bag, 'lueur_aquarium', eau, (0, 0, -1.0), 0.094, 0.36, 26, 5)
    for k in range(10):
        q = (k + 0.5) / 10 * math.tau
        K.dome(bag, 'metal_cuivre', c + (0.101 * math.sin(q), 0.101 * math.cos(q), -0.017), (0, 0, -1.0), 0.0085, 0.8, 7, 1)
    regime(0.62)
    # Tonneau d'air dans le dos, deux tuyaux jusqu'au collet
    z0 = float(top.back(0.0, 1.170)[2])
    tun = np.array([0, 1.180, z0 + 0.094])
    r_ = lambda y: 0.112 - 0.90 * (y - 1.180) ** 2
    R.tourne(bag, 'bois_tonneau', [(0.0, 0.158)] + [(r_(1.180 + y) * (0.86 if abs(y) > 0.165 else 1.0), y) for y in (0.158, 0.170, 0.120, 0.060, 0.0, -0.060, -0.120, -0.170, -0.158)] + [(0.0, -0.158)], 18, tun, 1, 1, 0.0)
    for y in (0.140, 0.075, -0.075, -0.140):
        loop = np.array([tun + (r_(1.180 + y) * math.sin(q), y, r_(1.180 + y) * math.cos(q)) for q in np.arange(22) / 22 * math.tau])
        R.cercle(bag, 'metal_fer', loop, 0.020, 0.0045, (0, 1.0, 0))
    K.dome(bag, 'metal_laiton', tun + (0, 0.158, 0), (0, 1.0, 0), 0.030, 0.8, 12, 2)
    regime(1.0)
    for s in (-1, 1):
        P = [tun + (s * 0.020, 0.170, 0), tun + (s * 0.050, 0.235, 0.020), (s * 0.120, 1.470, z0 + 0.075), (s * 0.176, 1.492, 0.075), (s * 0.158, 1.494, 0.020)]
        L.tube(bag, 'cuir_tuyau', P, [0.0182 if k % 2 else 0.0140 for k in range(38)], 7, n=38)
    regime(0.62)
    R.ourler(bag, 'metal_laiton', jf, inside, 0.986, neck=False, r=0.0068)
    for s in (-1, 1):   # rivets le long des emmanchures
        for k in range(9):
            a, y = s * (0.80 + 0.05 * math.sin(k)), 1.360 - 0.040 * k
            q = np.asarray(top.around(y, a), float)
            if abs(q[0]) < 0.30:
                n = np.asarray(top.normal(q[None], 0.012)[0], float)
                K.dome(bag, 'metal_laiton', q + n * 0.001, n, 0.0085, 0.8, 7, 1)
    S.balanes(bag, top, np.asarray(top.around(1.335, -0.62), float), 0.034, 12, 0.0135, 5, 7)
    K.starfish(bag, 'etoile', top, np.asarray(top.around(1.060, 0.66), float), 0.040, 3)
    S.algue(bag, top, np.asarray(top.around(1.330, 0.66), float), 0.17, 4, 0.028, 7, 0.030)
    p.bag('torse', bag, 46)
    # Hanches : ceinturon à l'ancre, jupe d'écailles de cuivre, filet avec une arête prise dedans
    low = L.Kitbag()
    belt = B.ceinture(p, suit, 0.944, 0.062, boucle=None, bag=low, lift=0.005, metal='metal_laiton', clous=0.052)
    front = np.asarray(suit.front(0.0, 0.944), float) + (0, 0, -0.022)
    K.dome(low, 'metal_laiton', front + (0, 0, 0.006), (0, 0, -1.0), 0.056, 0.22, 20, 2)
    ancre(low, 'metal_cuivre', front + (0, -0.002, -0.0140), (0, 0, -1.0), 0.080)
    H.ecailles(low, 'metal_ecaille', suit, np.linspace(0.600, 0.890, 7), 20, 0.074, 0.088, lift=0.006, tilt=0.016, thick=0.0034, pointed=0.25, seed=3)
    for s in (-1, 1):   # les basques de son habit de capitaine, trempées, galon d'or au bord
        basques(low, 'drap_habit', suit, 0.918, 0.405, (math.pi - s * 0.05, math.pi - s * 1.42), 0.135, seed=5 + s)
    cols = 11

    def drape(u, v):   # filet noué à la hanche gauche
        a = -0.55 - 1.75 * v
        y = 0.952 - (0.355 + 0.05 * math.sin(6 * v)) * u
        q = np.asarray(suit.around(y, a), float)
        w = np.array([math.sin(a), 0, -math.cos(a)])
        return q + w * (0.022 + 0.018 * u + 0.008 * math.sin(9 * v + 5 * u))
    S.filet(low, 'corde_filet', S.losanges(drape, 9, cols), 0.0024)
    for v_, r in ((0.10, 0.024), (0.38, 0.026), (0.66, 0.024), (0.92, 0.026)):   # lièges de la ralingue
        q = drape(1.0, v_)
        K.ball(low, 'liege', q, r, (1.0, 0.2, 0.4), 6, 9, 0.8)
    a = -1.02   # l'arête
    w = np.array([math.sin(a), 0, -math.cos(a)])
    side = np.cross(w, (0, 1.0, 0))
    o = np.asarray(drape(0.50, 0.27), float) + w * 0.010
    L.tube(low, 'os_arete', [o + side * x + (0, 0.004 * math.sin(x * 60), 0) for x in np.linspace(-0.060, 0.055, 7)], [0.0036] * 7, 5, n=7)
    for x in np.linspace(-0.040, 0.030, 6):
        for e in (-1, 1):
            L.tube(low, 'os_arete', [o + side * x, o + side * (x + 0.010) + (0, e * 0.024 * (1 - abs(x + 0.005) * 9), 0)], [0.0026, 0.0008], 4, n=2)
    for e in (-1, 1):
        L.tube(low, 'os_arete', [o + side * 0.054, o + side * 0.078 + (0, e * 0.020, 0)], [0.0034, 0.0010], 4, n=2)
    K.ball(low, 'os_arete', o - side * 0.070, 0.0150, side, 5, 7, 1.3)
    p.bag('bassin', low, 46)
    # Bras : spalières de cuivre à crête d'épines, canons rivetés, nageoires aux avant-bras
    arm = B.manche(p, gros=1.08, ampleur=0.012, amp=0.009, mat='cuir_combi', room=0.06, tris=620)
    b, webs = L.Kitbag(), L.Kitbag()
    R.spaliere(b, 'metal_cuivre', arm, (0.128, 0.116, 0.132), (0.002, 0.004, 0.0), (0.80, 0.60, 0.0), 3, 0.0048, 'metal_laiton', 'metal_laiton')
    centre, radii = np.array([0.002, 0.004, 0.0]), np.array([0.130, 0.118, 0.134])
    bases, tips = [], []
    for k, z in enumerate((-0.88, -0.45, 0.0, 0.45, 0.88)):
        d = np.array([0.34, 1.0, z])
        foot = centre + d / np.linalg.norm(d / radii)
        bases.append(foot)
        tips.append(foot + L.unit(np.array([0.55, 0.85, z * 0.9 + 0.25])) * (0.112, 0.138, 0.146, 0.130, 0.098)[k])
    H.fusionne(b, K.fin(webs, 'nageoire_voile', 'metal_cuivre', bases, tips, (1.0, 0.3, 0), 0.30, 0.004, 0.16, 0.0066, 4, 0.05, 5, 0.3, 4))
    S.balanes(b, arm, (0.075, -0.050, -0.055), 0.022, 5, 0.0105, 4)
    p.bag('bras_d', b, 44)
    p.bag('bras_d', webs, 60, False)
    fore = B.avant_manche(p, gros=1.06, ampleur=0.010, amp=0.007, mat='cuir_combi', room=0.05, tris=420)
    b, webs = L.Kitbag(), L.Kitbag()
    R.canon(b, 'metal_carapace', fore, (-0.048, -0.095, -0.145, -0.192), 0.0075, 'metal_laiton', 0.0046, flare=0.012, bands=())
    R.coudiere(b, 'metal_cuivre', 0.088, 0.0040, 'metal_laiton')
    bases, tips = [], []
    for k, y in enumerate((-0.062, -0.096, -0.130, -0.164, -0.188)):
        q = np.asarray(H._around(fore, y, 1.75, (0, -0.012), 0.010), float)
        bases.append(q)
        tips.append(q + L.unit(np.array([0.92, 0.42 - 0.22 * k, 0.34])) * (0.088, 0.112, 0.112, 0.092, 0.060)[k])
    H.fusionne(b, K.fin(webs, 'nageoire_voile', 'metal_cuivre', bases, tips, (0.2, 0, -1.0), 0.30, 0.004, 0.14, 0.0056, 4, 0.04, 5, 0.3, 6))
    p.bag('avant_bras_d', b, 44)
    p.bag('avant_bras_d', webs, 60, False)
    B.main(p, gros=1.08, gant=True, tris=1050)
    thigh, shin, foot = B.jambes(p, 1.05, 'cuir_combi', haut=-0.120, revers=0.0, sangles=1, metal='metal_laiton', ampleur=0.014, amp=0.010, semelle='metal_plomb', tris=(600, 640, 660))
    b = L.Kitbag()
    print('   [genou : cuisse %s, tibia %s]' % (thigh.front(0.0, -0.405), shin.front(0.0, 0.0)))
    R.greve(b, 'metal_carapace', shin, (-0.060, -0.110, -0.190, -0.268, -0.302), 0.008, 'metal_laiton')
    R.genouillere(b, 'metal_cuivre', 0.098, 0.0040, 'metal_laiton', stud='metal_laiton')
    p.bag('tibia_d', b, 44)
    b = L.Kitbag()
    H.fut(b, 'metal_plomb', foot, (-0.384, -0.394, -0.4115), 24, 0.0070, (0.0, -0.045), 0.006, 0.0)
    p.bag('pied_d', b, 46)
    cap, _ = H.couche(foot, lambda q: np.minimum(-q[:, 2] - 0.112 - 0.35 * np.maximum(q[:, 1] + 0.372, 0), q[:, 1] + 0.402) / 0.003, 0.0055, 'bout_cuivre', 'metal_cuivre', 330, lambda q, n: 0.0024 * L.step(0.010, 0.006, -q[:, 2] - 0.112 - 0.35 * np.maximum(q[:, 1] + 0.372, 0)))
    p.put('pied_d', cap)
    # Tête : visage blafard et barbe trempée au fond de la gueule ; yeux de verre, perche et lampe
    v = V.Visage(largeur=1.04, longueur=1.0, machoire=1.08, menton=1.05, pommettes=1.12, joues=-0.30, nez=1.12, nez_large=1.10, bosse=0.40, arcade=1.20, rides=0.85, froncement=0.65, oeil=1.08, ouvert=0.50, tombe=0.06, levres=0.8, sourire=-0.40, oreilles=0.2, poches=0.9)
    p.put('tete', v.skin(tris=3400))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.barbe(v, full=0.0110, chin=0.020, low=-0.120, tris=650, seed=6)[0])
    p.put('tete', Q.moustache(v, thick=0.0120, wide=0.0105, droop=0.028, reach=0.038, tris=300, seed=5)[0])
    f, plein = tete_baudroie()
    p.put('tete', f.object('casque', 'metal_baudroie', 3400))
    b, webs = L.Kitbag(), L.Kitbag()
    dents_baudroie(b)
    regime(1.0)
    regards = []
    for s in (-1, 1):
        n = L.unit(np.array([s * 0.62, 0.20, -0.86]))
        at = np.asarray(plein.cast(np.array([s * 0.100, 1.800, -0.066]) + n * 0.20, -n), float) - n * 0.006
        regards.append((at, n))
        S.hublot(b, at, n, 0.0330, 'metal_laiton', None, 8, False, 0.0068, 0.60)
        verre(b, 'lueur_oeil', at, n, 0.0330, 0.62, 16, 4)
        up_ = L.unit(np.array([0, 1.0, 0]) - n * n[1])   # paupière de cuivre, froncée vers le nez
        K.dome(b, 'metal_cuivre', at - n * 0.006, up_ * 0.88 + n * 0.12 + np.array([-s * 0.40, 0, 0]), 0.0445, 0.98, 14, 4, 0.0, 1.0)
    rod = [(0, 1.822, -0.030), (0, 1.905, -0.052), (0, 1.985, -0.120), (0, 2.010, -0.215), (0, 1.982, -0.300), (0, 1.930, -0.345)]
    L.tube(b, 'metal_cuivre', rod, [0.0132 if k % 4 == 0 else 0.0088 for k in range(29)], 7, n=29)
    lamp = np.array([0, 1.876, -0.352])
    K.dome(b, 'metal_laiton', (0, 1.822, -0.030), (0, 1.0, -0.2), 0.0260, 0.6, 12, 2)
    R.tourne(b, 'metal_laiton', [(0.0, 0.062), (0.010, 0.060), (0.014, 0.050), (0.026, 0.040), (0.030, 0.028), (0.024, 0.024)], 14, lamp, 1, 1, 0.0)
    R.tourne(b, 'lueur_leurre', [(0.018, 0.034), (0.034, 0.020), (0.0420, 0.0), (0.0400, -0.018), (0.028, -0.036), (0.010, -0.046), (0.0, -0.048)], 16, lamp, 1, 1, 0.0)
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(b, 'metal_laiton', [lamp + w * q + (0, y, 0) for q, y in ((0.026, 0.030), (0.046, 0.002), (0.038, -0.028), (0.006, -0.054))], [0.0032] * 4, 4, n=7, caps=False)
    for k in range(6):   # filaments luisants
        a = k / 6 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        ln = 0.050 + 0.022 * (k % 3)
        L.tube(b, 'lueur_leurre', [lamp + w * 0.010 + (0, -0.046, 0), lamp + w * 0.024 + (0, -0.046 - ln * 0.5, 0), lamp + w * (0.018 + 0.006 * (k % 2)) + (0, -0.046 - ln, 0)], [0.0034, 0.0026, 0.0040], 4, n=5)
    regime(0.62)
    for s in (-1, 1):   # bandes rivetées : tempes et nuque, puis deux arceaux jusqu'au front
        lines = ([(0.98, 1.660), (1.35, 1.640), (1.80, 1.634), (2.30, 1.636), (3.02, 1.640)], [(0.40, 1.812), (1.10, 1.792), (1.90, 1.770), (2.50, 1.720), (2.62, 1.645)])
        for m, line in enumerate(lines):
            P = np.array([np.asarray(plein.around(y, s * a, (0, 0.01)), float) for a, y in line])
            info = K.strap(b, 'metal_cuivre', plein, P, 0.026, 0.0046, lift=0.0005, n=22, smooth=3)
            mids = info[0]
            for k in range(1, len(mids) - 1, 2):
                q = np.asarray(mids[k], float)
                n = np.asarray(plein.normal(q[None], 0.012)[0], float)
                K.dome(b, 'metal_laiton', q + n * 0.0050, n, 0.0066, 0.8, 7, 1)
    bases = [np.asarray(plein.cast(np.array([0, y, z]) * 1.0 + np.array([0, dy, dz]) * 0.3, -np.array([0, dy, dz])), float) - np.array([0, dy, dz]) * 0.004 for y, z, dy, dz in ((1.66, 0.01, 0.98, 0.20), (1.66, 0.01, 0.86, 0.50), (1.66, 0.01, 0.62, 0.78), (1.66, 0.01, 0.30, 0.95), (1.66, 0.01, -0.02, 1.0))]
    tips = [q + L.unit(np.array([0, dy, dz])) * ln for q, (dy, dz, ln) in zip(bases, ((1.0, 0.42, 0.120), (0.80, 0.70, 0.142), (0.50, 0.95, 0.138), (0.18, 1.0, 0.116), (-0.12, 1.0, 0.084)))]
    H.fusionne(b, K.fin(webs, 'nageoire_voile', 'metal_cuivre', bases, tips, (1.0, 0, 0), 0.30, 0.004, 0.14, 0.0070, 4, 0.0, 5, 0.3, 8))
    S.balanes(b, plein, np.asarray(plein.around(1.735, 1.30, (0, 0.01)), float), 0.034, 11, 0.0135, 6, 7)
    S.balanes(b, plein, np.asarray(plein.around(1.560, -1.45, (0, 0.01)), float), 0.030, 9, 0.0125, 7, 7)
    S.algue(b, plein, np.asarray(plein.around(1.780, -1.75, (0, 0.01)), float), 0.20, 4, 0.028, 9, 0.030)
    p.bag('tete', b, 46)
    p.bag('tete', webs, 60, False)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.020) | (q[:, 1] > 1.735))
    # --- Peinture

    def vert(base, amount=0.75, low=(20, 50, 46), high=(84, 138, 122), seed=5):
        """Cuivre rongé : le vert-de-gris couvre tout, le métal nu ressort sur les arêtes."""
        def paint(t):
            c, h = base(t)
            n = L.pmap(lambda q: L.fbm(q, 9, 4, seed), t.P)
            g = L.pmap(lambda q: L.fbm(q, 60, 3, seed + 1), t.P)
            bare = np.clip(L.step(35, 150, t.C1) + L.step(1.0045, 1.0015, t.G) * (t.G > 0.5) * (t.G < 1.9), 0, 1)
            on = L.step(-0.30, 0.10, n + 0.25 * g) * amount * (1 - 0.85 * bare)
            return L.mix(c, L.mix(low, high, np.clip(0.45 + 0.7 * n + 0.8 * g, 0, 1)), on), h + 0.0005 * g * on
        return paint

    def baudroie(t):
        c, h = vert(S.cuivre(3, 0.3, 0.75), 0.88)(t)
        x, y, z = t.P[:, 0], t.P[:, 1], t.P[:, 2]
        up_, lo_ = np.abs(y - GUEULE_HAUT(x) - 0.013), np.abs(y - GUEULE_BAS(x) + 0.016)
        lip = L.step(0.026, 0.014, np.minimum(up_, lo_)) * (z < -0.06) * (np.abs(x) < 0.17)
        bright, _ = S.cuivre(4, 0.10, 0.9)(t)
        c = L.mix(c, bright, lip * 0.85)
        d = (t.N * (t.P - np.array([0, 1.632, 0.004], F))).sum(1)
        c = L.mix(c, (11, 11, 12), L.step(0.004, -0.010, d) * 0.92)      # le dedans
        n = L.pmap(lambda q: L.fbm(q, 30, 3, 8), t.P)
        return c * (1 - 0.35 * L.step(0.70, 0.25, t.O) * (0.6 + n))[:, None], h

    def oeil(t):
        """Œil de poisson : ambre cerclé de noir, pupille fendue."""
        k = np.argmin(np.stack([np.linalg.norm(t.P - q.astype(F), axis=1) for q, _ in regards]), 0)
        c = np.zeros((len(t), 3), F)
        for i, (at, n) in enumerate(regards):
            m = k == i
            s_ = L.unit(np.cross((0, 1.0, 0), n))
            u = L.unit(np.cross(n, s_))
            q = (t.P[m] - at.astype(F)) / F(0.033)
            x, y = q @ s_.astype(F), q @ u.astype(F)
            r = np.hypot(x, y)
            fibre = 0.5 + 0.5 * np.sin(np.arctan2(y, x) * 23 + 4 * np.sin(np.arctan2(y, x) * 5))
            k_ = L.mix((112, 52, 8), (216, 142, 34), np.clip(1.1 - r + 0.25 * fibre, 0, 1))
            k_ = L.mix(k_, (30, 14, 5), L.step(0.80, 0.98, r))
            k_ = L.mix(k_, (6, 5, 5), L.step(1.05, 0.90, np.hypot(x / 0.24, y / 0.66)))
            c[m] = L.mix(k_, (250, 226, 170), L.step(0.15, 0.08, np.hypot(x + 0.34, y - 0.36)))
        return c, np.zeros(len(t), F)

    def leurre(t):
        d = np.linalg.norm(t.P - lamp.astype(F), axis=1)
        n = L.pmap(lambda q: L.fbm(q, 70, 2, 4), t.P)
        k = np.clip(np.abs(t.P[:, 1] - lamp[1]) / 0.046 + 0.35 * n, 0, 1)
        return L.mix((104, 160, 184), (14, 66, 142), np.where(d < 0.052, k, 0.70)), np.zeros(len(t), F)

    def combi(t):
        c, h = E.cuir((14, 21, 23), (50, 62, 60), seed=4, edge=(104, 122, 108))(t)
        n = L.pmap(lambda q: L.fbm(q, 6, 3, 9), t.P)
        return c * np.clip(1.0 + 0.45 * n, 0.65, 1.35)[:, None], h

    def tonneau(t):
        a = np.arctan2(t.P[:, 0] - F(tun[0]), t.P[:, 2] - F(tun[2]))
        c, h = M.timber(t, (54, 38, 26), (128, 94, 62), 4, axis=1, rings=80.0)
        gap = np.abs(((a / math.tau * 14) % 1) - 0.5)
        return L.mix(c, (24, 17, 13), L.step(0.455, 0.485, gap) * 0.85), h - 0.0010 * L.step(0.455, 0.485, gap)
    brass = lambda t: E.laiton(t, (74, 50, 24), (194, 146, 76), seed=5, verdigris=0.55)

    def habit(t):
        """Drap lie-de-vin délavé par le sel, galon d'or terni près des bords."""
        n = L.pmap(lambda q: L.fbm(q, 7, 4, 6), t.P)
        g = L.pmap(lambda q: L.fbm(q, 60, 3, 7), t.P)
        weave = 0.5 + 0.5 * np.sin(t.S * F(2 * math.pi / 0.0030)) * np.sin(t.V * F(2 * math.pi / 0.0030))
        c = L.mix((34, 11, 14), (86, 28, 32), np.clip(0.45 + 0.7 * n + 0.25 * g + 0.10 * weave, 0, 1))
        c = L.mix(c, (112, 92, 84), L.step(0.10, 0.45, n + 0.3 * g) * L.step(0.62, 0.42, t.P[:, 1]) * 0.55)
        c = L.mix(c, (18, 24, 20), L.step(0.52, 0.42, t.P[:, 1] + 0.05 * n) * 0.55)
        edge = np.where((t.G > 0.5) & (t.G < 2.0), t.G - 1.0, 1.0)
        for lo_, hi_ in ((0.012, 0.024), (0.030, 0.035)):
            on = L.step(lo_ - 0.001, lo_ + 0.001, edge) * L.step(hi_ + 0.001, hi_ - 0.001, edge)
            twist = 0.5 + 0.5 * np.sin((t.S + t.V) * F(2 * math.pi / 0.0060))
            c = L.mix(c, L.mix((70, 48, 20), (176, 134, 62), np.clip(0.30 + 0.6 * twist + 0.5 * g, 0, 1)), on * (0.96 - 0.5 * L.step(0.10, 0.35, g)))
        return c * np.where(t.G > 2.5, 0.55, 1.0)[:, None], 0.0003 * weave
    S.coquillages(p)
    p.paint(cuir_combi=combi, drap_habit=habit, metal_carapace=vert(S.cuivre(5, 0.35, 0.75), 0.62, seed=7), metal_cuivre=S.cuivre(6, 0.45, 0.8), metal_ecaille=vert(S.cuivre(8, 0.35, 0.75), 0.70, seed=9), metal_baudroie=baudroie, metal_laiton=brass, metal_fer=acier(0.5, 0.7, 7), metal_plomb=acier(0.05, 0.5, 6, dark=(40, 41, 46), light=(104, 106, 114)),
            lueur_aquarium=aquarium(eau, 0.094), lueur_oeil=oeil, lueur_leurre=leurre, bois_tonneau=tonneau, cuir_tuyau=E.cuir((22, 18, 16), (66, 50, 40), seed=8), cuir_sangle=E.cuir((30, 22, 18), (82, 60, 44), width=0.034), cuir_ceinture=E.cuir((28, 21, 18), (76, 56, 42), width=0.062, seed=3), cuir_gant=E.cuir((26, 21, 19), (72, 55, 44), seed=6), cuir_botte=B.cuir_botte((26, 22, 20), (70, 54, 43)),
            corde_filet=lambda t: M.cord(t, (62, 54, 40), (136, 122, 92), 0.0028), liege=lambda t: M.rock(t, (74, 50, 32), (142, 104, 70), 4), os_arete=lambda t: M.ossuary(t, (118, 108, 88), (206, 198, 174), 4, crack=0.3),
            dent_aiguille=lambda t: (L.mix((206, 214, 200), (118, 104, 74), np.clip(L.step(0.030, 0.0, t.S) + 0.2 * L.gnoise(t.P * F(120), 3), 0, 1)), np.zeros(len(t), F)), poil_barbe=E.lisse(E.poil((104, 104, 96), (178, 176, 164), (232, 230, 218), seed=3)))
    p.tile(nageoire_voile=T.Swatch(M.fin_tile((46, 22, 20), (104, 52, 40), (176, 108, 72), (30, 60, 56), 4, 5), 0.13, 0.16, 1.2, unit=True))
    p.finesse('torse_lueur_aquarium', 1.7)
    p.finesse('tete_lueur_oeil', 1.6)
    B.peindre_tete(p, v, 'pale', (150, 190, 186), 0.9, seed=4, brow=(150, 150, 140), brow_thick=1.4, dirt=0.0, ruddy=0.9, eye_shadow=0.35, stubble=0.0, extra=lambda t, q, c, h: (np.clip(c * 1.55, 0, 235), h))   # clair : il est au fond d'une gueule
    return p, sabre_petoncle(vert), None


def sabre_petoncle(vert):
    """Sabre des abysses : garde en coquille de pétoncle, dos de la lame denté comme une mâchoire."""
    def garde(b):
        L.tube(b, 'metal_laiton', [(-0.074, 0.106, 0), (-0.036, 0.090, 0), (0.012, 0.086, 0), (0.050, 0.078, 0)], [0.0064, 0.0100, 0.0115, 0.0095], 8, n=9)
        K.ball(b, 'metal_laiton', (-0.078, 0.108, 0), 0.0120, rows=5, sides=8)
        L.tube(b, 'metal_laiton', [(0.048, 0.080, 0), (0.060, 0.030, 0), (0.060, -0.060, 0), (0.036, -0.122, 0), (0.006, -0.146, 0)], [0.0092, 0.0080, 0.0076, 0.0078, 0.0070], 7, n=14)
        coquille(b, 'metal_cuivre', (0.050, -0.010, 0), (1.0, 0.16, 0), (0, -1.0, 0), 0.094, 9, 0.34)
        rnd = random.Random(5)
        for k in range(8):
            x, y, s_ = rnd.uniform(-0.030, 0.024), 0.120 + 0.100 * rnd.random() ** 1.6, 1 if k % 2 else -1
            K.barnacle(b, 'balane', (x, y, s_ * 0.0080), (0, 0, s_), rnd.uniform(0.0085, 0.0130), k)
        for k in range(11):   # dents plantées dans le dos de la lame
            y = 0.200 + 0.050 * k
            f = (y - 0.10) / 0.72
            x = 0.075 * f ** 2 - 0.056 * float(np.interp(f, [0, 0.35, 0.80, 1.0], [0.72, 0.80, 1.06, 1.0])) * (1.0 if y < 0.67 else 0.86)
            long = (0.034, 0.022, 0.028)[k % 3]
            L.tube(b, 'dent_aiguille', [(x + 0.010, y - 0.004, 0), (x - long * 0.5, y + 0.003, 0), (x - long, y + 0.016, 0)], [0.0074, 0.0052, 0.0006], 5, n=5)

    def pommeau(b):
        R.tourne(b, 'metal_laiton', [(0.0, -0.138), (0.0165, -0.140), (0.0200, -0.150), (0.0270, -0.166), (0.0250, -0.182), (0.0140, -0.194), (0.0, -0.197)], 12, (0, 0, 0), 1, 1, 0.0)
    w = sabre(garde, pommeau)
    S.coquillages(w)
    w.paint(metal_lame=vert(lambda t: E.fil(t, (30, 38, 40), (148, 160, 160), seed=5, long=0.72, notch=1.0, rust=0.16, fuller=0.55), 0.42, seed=6), metal_laiton=lambda t: E.laiton(t, (74, 50, 24), (194, 146, 76), seed=5, verdigris=0.55), metal_cuivre=S.cuivre(6, 0.40, 0.85), cuir_prise=E.cuir((26, 20, 18), (78, 58, 44), seed=6),
            dent_aiguille=lambda t: (L.mix((206, 208, 188), (118, 104, 74), np.clip(L.step(0.022, 0.0, t.S), 0, 1)), np.zeros(len(t), F)))
    return w


# --- 17.3 : le vieux baleinier -------------------------------------------------------------------

ARCHE = [(0.128, 0.930, 0.222), (0.248, 1.110, 0.262), (0.350, 1.370, 0.268), (0.382, 1.640, 0.246), (0.330, 1.885, 0.208), (0.205, 2.085, 0.160), (0.0, 2.225, 0.112)]
ARCHE_R = [0.046, 0.036, 0.035, 0.036, 0.032, 0.026, 0.017]


def arche():
    """Les deux mandibules d'un cachalot, dressées dans le dos et jointes au-dessus de la tête."""
    f = L.Field(L.ticks(-0.450, 0.450, 0.0056 * STEP), L.ticks(0.850, 2.260, 0.0056 * STEP), L.ticks(0.066, 0.330, 0.0056 * STEP))
    f.path(ARCHE, ARCHE_R, 0.02, 44, both=True)
    f.ell((0.110, 0.945, 0.220), (0.062, 0.046, 0.044), 0.03, None, both=True)          # condyles
    f.ell((0.300, 1.225, 0.272), (0.050, 0.105, 0.026), 0.03, (0, 0, 0.45), both=True)  # l'apophyse, plus large
    rnd = random.Random(5)
    line = L.spline(ARCHE, 60)
    for k in range(5):   # fentes de l'os sec
        i = rnd.randrange(8, 50)
        P = line[i:i + 9] + np.array([0.0, 0.0, -0.030]) + np.array([rnd.uniform(-0.012, 0.012), 0, 0])
        f.stroke(P, 0.0050, 0.0070, 0.0012, 0.7, 16, both=True)
    f.push(lambda p, n: 0.0030 * L.fbm(p, 14, 3, 6), [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.03)
    return f


def vertebre(c, axe, haut, r=0.084, thick=0.040, wing=0.112, spine=0.150):
    """Vertèbre de baleine posée sur l'épaule : corps en tambour, deux ailes et une épine en lame."""
    c, a, u = np.asarray(c, float), L.unit(np.asarray(axe, float)), np.asarray(haut, float)
    u = L.unit(u - a * (u @ a))
    w = np.cross(a, u)
    f = L.Field(L.ticks(-0.135, 0.230, 0.0046 * STEP), L.ticks(-0.110, 0.345, 0.0046 * STEP), L.ticks(-0.262, 0.262, 0.0046 * STEP))
    lo, hi = [q[0] for q in f.ax], [q[-1] for q in f.ax]

    def drum(X, Y, Z):
        d = [X - F(c[0]), Y - F(c[1]), Z - F(c[2])]
        h = d[0] * F(a[0]) + d[1] * F(a[1]) + d[2] * F(a[2])
        rr = np.sqrt(np.maximum(d[0] ** 2 + d[1] ** 2 + d[2] ** 2 - h * h, 0))
        waist = F(r) - F(0.012) * (1 - np.clip(np.abs(h) / F(thick), 0, 1) ** 2)
        dish = F(thick) - F(0.016) * np.clip(1 - (rr / F(r * 0.86)) ** 2, 0, 1)
        return np.maximum(rr - waist, np.abs(h) - dish)
    f.shape(drum, lo, hi, 0.010)
    for d, long in ((w, wing), (-w, wing), (u, spine)):
        P = [c + d * r * 0.62, c + d * (r + long * 0.35) + a * 0.010, c + d * (r + long * 0.70) + a * 0.026, c + d * (r + long * 0.92) + a * 0.044]
        f.path(P, [0.052, 0.044, 0.056, 0.050] if long == wing else [0.050, 0.046, 0.058, 0.044], 0.022, 18, flat=(a, 0.26))
    for s_ in (-1, 1):   # l'arc : deux piliers de chaque côté de l'épine
        f.path([c + u * r * 0.70 + w * s_ * 0.040, c + u * (r + 0.040) + w * s_ * 0.030 + a * 0.010, c + u * (r + 0.075)], [0.017, 0.013, 0.013], 0.014, 10)
    f.push(lambda p, n: 0.0024 * L.fbm(p, 18, 3, 8), lo, hi, 0.03)
    bouts = [c + d * (r + long) + a * 0.052 for d, long in ((w, wing), (-w, wing), (u, spine))]
    return f, bouts


def elme(bag, at, high, wide, seed, way=(0, 1.0, 0), count=1):
    """Feu Saint-Elme : une ou plusieurs langues violettes au bout d'une pointe."""
    rnd = random.Random(seed)
    for k in range(count):
        q = np.asarray(at, float) + (0 if k == 0 else np.array([rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.1), rnd.uniform(-1, 1)]) * wide * 0.55)
        w = high * (1.0 if k == 0 else rnd.uniform(0.50, 0.78))
        R.flamme(bag, 'lueur_elme', q - np.array([0, w * 0.06, 0]), w, wide * (1.0 if k == 0 else 0.68), seed + k * 7, np.asarray(way, float) * w * 0.10, 6)


def plaque_gravee(bag, mat, c, n, half, high=0.016, sides=30):
    """Grande plaque d'ivoire ovale, bombée ; à peindre d'après t.P (x, y)."""
    n = L.unit(np.asarray(n, float))
    u = L.unit(np.array([0, 1.0, 0]) - n * n[1])
    w = np.cross(u, n)
    a = np.arange(sides) / sides * math.tau
    prof = [(0.004, 1.0), (0.35, 0.92), (0.70, 0.62), (0.92, 0.22), (1.0, -0.05), (0.99, -0.55), (0.90, -0.60)]
    P = np.array([np.asarray(c, float) + q * (np.cos(a)[:, None] * w * half[0] + np.sin(a)[:, None] * u * half[1]) + n * high * h for q, h in prof])
    bag.grid(mat, P, np.array([q for q, _ in prof]) * half[1], np.linspace(0, 1, sides + 1), closed=True, caps=False)
    return np.array([np.asarray(c, float) + (np.cos(b) * w * half[0] + np.sin(b) * u * half[1]) * 1.02 for b in a])


def trois():
    """Le vieux baleinier : il a tué la grande baleine et porte ses os. Deux mandibules dressées en
    arche derrière la tête, des vertèbres aux épaules ; le feu Saint-Elme brûle au bout de tout."""
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(173)
    body = C.tronc(carrure=1.08, poitrine=1.08, taille=1.12, hanches=1.05, ventre=0.25, voute=0.30)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.370, (0.198, 0.168), (0.318, 0.296), 11, 0.020, 5, slit=0.40, back=0.10, jag=0.045), None, 0.013, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0085, 6, 8), mesh=False)
    B.haut_bas(p, coat, 'cire', 'cuir_cire', (1300, 2100), weight=sous(0.370, 0.258))
    bag, feu = L.Kitbag(), L.Kitbag()
    # L'arche dans le dos, ses dents, son harpon en travers
    f = arche()
    p.put('torse', f.object('arche', 'os_baleine', 1500))
    line = L.spline(ARCHE, 60)
    for s in (-1, 1):
        for k, t in enumerate(np.linspace(0.50, 0.90, 7)):
            i = int(t * 59)
            q, along = line[i] * (s, 1, 1), L.unit(line[i + 1] - line[i - 1]) * (s, 1, 1)
            inn = L.unit(np.cross(along, (0, 0, 1.0)) * s * -1.0)
            if inn[0] * s > 0:
                inn = -inn
            r = float(np.interp(t, np.linspace(0, 1, 7), ARCHE_R))
            root = q + inn * r * 0.70 + (0, 0, -0.012)
            long = 0.062 * (1 - 0.35 * abs(t - 0.66) / 0.24)
            L.tube(bag, 'dent_cachalot', [root, root + inn * long * 0.6 + (0, 0, -0.012), root + inn * long + (0, 0.012, -0.034)], [0.0135, 0.0115, 0.0016], 7, n=6)
    for y in (0.985, 1.300):   # amarres : l'arche est ficelée au dos
        for s in (-1, 1):
            i = int(np.argmin(np.abs(line[:, 1] - y)))
            q = line[i] * (s, 1, 1)
            r = float(np.interp(i / 59, np.linspace(0, 1, 7), ARCHE_R)) + 0.006
            for m in range(3):
                loop = [q + (r * math.cos(a), 0.015 * (m - 1) + 0.004 * math.sin(a), r * math.sin(a)) for a in np.arange(13) / 12 * math.tau]
                K.rope(bag, 'corde', loop, 0.0066, 13, sides=4)
            back = np.asarray(coat.around(y, math.pi - s * 0.42), float)
            K.rope(bag, 'corde', [q + (-s * r * 0.5, 0.01, -r * 0.5), back + (0, 0.012, 0.012), np.asarray(coat.around(y, math.pi), float) + (0, 0, 0.012)], 0.0075, 7, sides=4)
    harpon(bag, (0.300, 0.800, 0.330), (-0.470, 2.020, 0.330), (0, 0, 1.0), 0.0135, 'bois_hampe', 'metal_fer', 0.170, 0.046, 0.26)
    d = L.unit(np.array([-0.770, 1.220, 0]))
    K.rope(bag, 'corde', [np.array([0.300, 0.800, 0.330]) + d * t + np.array([math.cos(a) * d[1], -math.cos(a) * d[0], math.sin(a)]) * 0.0185 for t, a in zip(np.linspace(0.42, 0.64, 34), np.linspace(0, 6 * math.tau, 34))], 0.0062, 34, sides=4)
    for s, at, high, wide, seed in ((0, (0, 2.215, 0.110), 0.185, 0.070, 1), (1, (0.205, 2.112, 0.156), 0.088, 0.036, 4), (-1, (-0.205, 2.112, 0.156), 0.092, 0.036, 5), (1, (0.352, 1.875, 0.206), 0.070, 0.030, 6), (-1, (-0.352, 1.875, 0.206), 0.066, 0.030, 7)):
        elme(feu, at, high, wide, seed, (0, 1.0, 0), 4 if s == 0 else 2)
    elme(feu, (-0.470, 2.022, 0.330), 0.125, 0.046, 9, (0, 1.0, 0), 3)
    # Cuirasse : côtes de baleine liées à la corde, grande plaque gravée au milieu
    c = np.asarray(coat.front(0.0, 1.135), float) + (0, 0, -0.020)
    half = (0.104, 0.120)
    rim = plaque_gravee(bag, 'ivoire_grave', c, (0, 0.05, -1.0), half)
    K.rope(bag, 'corde', np.concatenate([rim, rim[:2]]), 0.0088, 34, sides=5)
    for s in (-1, 1):
        for k in range(6):
            y0, y1 = 1.375 - 0.058 * k, 1.300 - 0.066 * k
            end = (0.40, 0.56, 0.66, 0.66, 0.62, 0.52)[k]
            P = []
            for t in np.linspace(0, 1, 12):
                a = s * (math.pi - 0.10 - (math.pi - 0.10 - end) * t)
                y = y0 + (y1 - y0) * t ** 0.8 - 0.022 * math.sin(math.pi * t)
                q = np.asarray(coat.around(y, a), float)
                P.append(q + L.unit(q * (1, 0, 1)) * 0.0120)
            P = K.smooth_line(np.array(P), 2)
            S.os_courbe(bag, 'os_baleine', P, 0.0205, [L.unit(q * (1, 0, 1)) for q in P], 0.50, 6, 12)
            near = rim[int(np.argmin(np.linalg.norm(rim - P[-1], axis=1)))]
            K.rope(bag, 'corde', [P[-2] + (0, 0, -0.010), P[-1] + (0, 0, -0.012), near + (0, 0, -0.004)], 0.0056, 5, sides=4)
    # Col relevé du ciré, doublé, ouvert devant
    rows, cols = 5, 25
    G = np.zeros((rows, cols, 3))
    for i, t in enumerate(np.linspace(0, 1, rows)):
        for j, a in enumerate(np.linspace(0.46, math.tau - 0.46, cols)):
            back = (1 - math.cos(a)) / 2
            r = 0.126 + 0.052 * t + 0.020 * (1 - back) * t + 0.004 * math.sin(a * 7) * t
            y = 1.438 + 0.016 * back + (0.092 + 0.052 * back) * t + 0.004 * math.sin(a * 5 + 1)
            G[i, j] = (r * 1.10 * math.sin(a), y, -r * math.cos(a) + 0.018)
    H.coque(bag, 'cuir_cire', G, 0.0080, L.unit((G - (0, 1.5, 0.018)) * (1, 0, 1)))
    p.bag('torse', bag, 46)
    p.bag('torse', feu, 60, False)
    # Hanches : quatre tours de cordage, nœud, longue-vue, fanons de baleine
    low, frng = L.Kitbag(), L.Kitbag()
    B.ceinture(p, coat, 0.930, 0.066, boucle=None, bag=low, lift=0.004)
    for k in range(4):
        K.coil(low, 'corde', coat, 0.984 - 0.026 * k, 0.984 - 0.026 * k, 1.02, 0.0138, 34, sides=5, lift=0.016, wobble=0.003, seed=k)
    knot = np.asarray(coat.front(-0.070, 0.945), float) + (0, 0, -0.030)
    for k in range(3):
        a = k * 1.05
        K.closed_tube(low, 'corde', [knot + np.array([math.cos(b) * 0.034, math.sin(b) * 0.026 * math.cos(a) + 0.006 * math.sin(2 * b), math.sin(b) * 0.026 * math.sin(a) - 0.006]) for b in np.arange(11) / 11 * math.tau], 0.0135, 5)
    for k, (dx, ln) in enumerate(((-0.022, 0.265), (0.020, 0.205))):
        end = np.asarray(coat.front(knot[0] + dx * 1.4, 0.945 - ln), float) + (0, 0, -0.020)
        K.rope(low, 'corde', [knot, (knot + end) / 2 + (dx * 0.4, 0, -0.012), end], 0.0120, 9, sides=5)
        K.ball(low, 'corde', end, 0.0195, rows=4, sides=7)
    M_ = L.turn(0.10, 0.0, -0.34)   # longue-vue glissée dans les cordages, à droite
    lv = np.asarray(coat.around(0.925, 0.92), float) + (0.030, 0, -0.018)
    tube = L.Kitbag()
    R.tourne(tube, 'metal_laiton', [(0.0, 0.135), (0.0210, 0.135), (0.0235, 0.130), (0.0235, 0.112), (0.0205, 0.108), (0.0205, 0.020), (0.0225, 0.016), (0.0225, 0.004), (0.0185, 0.0), (0.0185, -0.085), (0.0205, -0.090), (0.0205, -0.100), (0.0160, -0.104), (0.0160, -0.170), (0.0190, -0.174), (0.0190, -0.186), (0.0, -0.187)], 12, (0, 0, 0), 1, 1, 0.0)
    H.fusionne(low, tube, lv, M_)
    for k in range(12):   # fanons : lames cornées, frangées au bout
        a = 0.62 + (math.tau - 1.24) * (k + 0.5) / 12
        G, N = H.pan(low, 'corne_fanon', coat, a, 0.925, 0.590 + 0.030 * math.sin(k * 2.3), 0.096, 0.012, 0.050, 6, 3, 0.0045, 0.004, 0.74, 0.0, 60 + k)
        franges_fanon(frng, G, N, k)
    p.bag('bassin', low, 46)
    p.bag('bassin', frng, 70, False)
    # Bras : vertèbre sur l'épaule, attelles d'os aux avant-bras
    arm = B.manche(p, gros=1.08, ampleur=0.012, amp=0.010, mat='cuir_cire', room=0.05, tris=620)
    vert_, bouts = vertebre((0.052, 0.070, 0.0), (0.72, 0.69, 0.0), (-0.10, 1.0, 0.0))
    p.put('bras_d', vert_.object('vertebre', 'os_baleine', 900))
    b, feu = L.Kitbag(), L.Kitbag()
    for z in (-0.055, 0.055):
        K.rope(b, 'corde', [np.array([0.035, 0.120, z * 0.9]), np.array([0.095, 0.060, z * 1.55]), np.asarray(H._around(arm, -0.075, 1.57 + z * 9, (0, 0), 0.008), float)], 0.0068, 7, sides=4)
    K.coil(b, 'corde', arm, -0.070, -0.100, 2.1, 0.0072, 30, sides=4)
    elme(feu, bouts[2] + (0, 0.010, 0), 0.090, 0.040, 21, (0, 1.0, 0), 2)
    p.bag('bras_d', b, 46)
    p.bag('bras_d', feu, 60, False)
    fore = B.avant_manche(p, gros=1.06, ampleur=0.010, amp=0.008, mat='laine_tricot', room=0.05, tris=440)
    b = L.Kitbag()
    for k in range(5):
        a = 0.35 + k * 0.62
        P = np.array([np.asarray(H._around(fore, y, a, (0, -0.012), 0.0095), float) for y in (-0.040, -0.085, -0.140, -0.192)])
        S.os_courbe(b, 'os_baleine', P, 0.0155, [L.unit((q - (0, q[1], -0.012))) for q in P], 0.50, 6, 6)
    for y in (-0.070, -0.165):
        K.coil(b, 'corde', fore, y + 0.010, y - 0.010, 2.1, 0.0060, 28, (0, -0.012), sides=4, lift=0.020)
    p.bag('avant_bras_d', b, 46)
    B.main(p, gros=1.08, gant=True, tris=1050)
    B.jambes(p, 1.04, 'laine_braies', haut=-0.030, revers=0.050, sangles=1, metal='metal_laiton', ampleur=0.012, amp=0.010, tris=(560, 860, 780))
    # Tête : vieux visage tanné, couronne de dents de cachalot, barbe nouée de cordage
    v = V.Visage(largeur=1.05, longueur=1.04, machoire=1.10, menton=1.05, pommettes=1.16, joues=-0.40, nez=1.26, nez_large=1.18, bosse=0.45, crochu=0.25, arcade=1.35, rides=1.0, froncement=0.55, oeil=1.02, ouvert=0.46, tombe=0.12, levres=0.7, sourire=-0.25, oreilles=1.15, poches=1.0)
    p.put('tete', v.skin(tris=4000))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    hair, hf = Q.cheveux(v, 'chevelure', 'poil_tete', 0.015, 900, 7, way=lambda x, y, f_: (x * 6, x * 0 - 0.5, x * 0 + 1.0), recede=0.25)
    p.put('tete', hair)
    top = H.union(coat, body)
    strands = L.Kitbag()
    cheveux_mouilles(strands, 'poil_meche', hf, top, 12, 22, (0.19, 0.245), 1.706, 1.30, (0.026, 0.042), (0.094, 0.112, 0.118, 0.122), 0.010, 0.018)
    lines, up, wide = [], [], []
    for row, (y0, f0, low, spread_) in enumerate(((-0.118, 0.092, 1.292, 0.048), (-0.128, 0.074, 1.330, 0.056), (-0.110, 0.100, 1.352, 0.040))):   # barbe en grosses mèches, trois rangs
        for k in range(7):
            e = (k - 3) / 3 + rnd.uniform(-0.08, 0.08)
            P = [v.at(e * spread_ * 0.92, y0 + 0.012 * e * e, f0 - 0.030 * e * e), v.at(e * spread_ * 1.10, y0 - 0.034, f0 + 0.014 - 0.026 * e * e), np.array([e * spread_ * 1.35 + 0.008 * math.sin(k * 2 + row), 1.415, -0.158]), np.array([e * spread_ * 0.95 + 0.012 * math.sin(k * 3 + row), low + 0.050 * abs(e) + rnd.uniform(-0.012, 0.012), -0.192])]
            lines.append(np.array(pousse(top, L.spline(np.array(P, float), 11), 0.012 + 0.006 * (2 - row))))
            up.append(np.array([e * 0.5, 0.0, -1.0]))
            wide.append(rnd.uniform(0.030, 0.040))
    W.locks(strands, 'poil_meche', lines, wide, up, 0.42, 5, 9, 0.06)
    p.put('tete', Q.barbe(v, full=0.0170, chin=0.030, low=-0.135, tris=1000, seed=6)[0])
    p.put('tete', Q.moustache(v, thick=0.0150, wide=0.0125, droop=0.034, reach=0.046, tris=440, seed=5)[0])
    for s in (-1, 1):   # deux tresses, liées d'une corde
        P = [v.at(s * 0.046, -0.092, 0.080), (s * 0.072, 1.470, -0.115), (s * 0.092, 1.380, -0.170), (s * 0.098, 1.290, -0.196), (s * 0.096, 1.225, -0.196)]
        W.braid(strands, 'poil_meche', K.smooth_line(np.array(pousse(top, L.spline(np.array(P, float), 14), 0.020)), 1), 0.042, 6, (0, 0, -1), 5, 0, 0.065, 'corde')
    p.bag('tete', strands, 70, False)
    b, feu = L.Kitbag(), L.Kitbag()
    band = np.array([H._around(hf, 1.706 + 0.014 * (1 - math.cos(a)), a, (0, 0.012), 0.004) for a in np.arange(30) / 30 * math.tau])
    R.cercle(b, 'cuir_ceinture', band, 0.030, 0.0060, (0, 1.0, 0))
    for y in (-0.012, 0.012):
        K.rope(b, 'corde', [q + (0, y, 0) + L.unit((q - (0, 1.70, 0.012)) * (1, 0, 1)) * 0.0085 for q in np.concatenate([band, band[:2]])], 0.0056, 32, sides=4)
    for k in range(15):   # couronne : quinze dents, la plus haute devant
        a = k / 15 * math.tau
        i = int(round(a / math.tau * 30)) % 30
        w = np.array([math.sin(a), 0, -math.cos(a)])
        front = (1 + math.cos(a)) / 2
        long = 0.050 + 0.046 * front ** 1.4 + (0.008 if k % 2 == 0 else -0.006)
        q = band[i] + (0, -0.004, 0) + w * 0.004
        L.tube(b, 'dent_cachalot', [q, q + w * 0.012 + (0, long * 0.45, 0), q + w * (0.010 + 0.006 * front) + (0, long, 0)], [0.0195, 0.0168, 0.0030], 8, n=7)
        if k in (0, 2, 13):
            elme(feu, q + w * 0.014 + (0, long, 0), 0.062 if k == 0 else 0.046, 0.026, 30 + k, (0, 1.0, 0), 1)
    p.bag('tete', b, 46)
    p.bag('tete', feu, 60, False)
    # --- Peinture
    def toile_cire(t):
        """Toile huilée presque noire : reflets gras, plis pâlis, sel en bas."""
        c, h = E.cuir((13, 17, 19), (48, 56, 56), seed=4, edge=(96, 104, 96))(t)
        n = L.pmap(lambda q: L.fbm(q, 6, 4, 9), t.P)
        c = c * np.clip(1.0 + 0.5 * n, 0.6, 1.4)[:, None]
        c = L.mix(c, (72, 66, 54), L.step(0.10, 0.42, n) * 0.35)
        return S.sel(t, c, (0.44, 0.52), 0.035, 5, 0.45, (118, 122, 114)), h

    def os_(t):
        """Os de baleine : jauni, poreux, fendu, vert dans les creux."""
        c, h = M.ossuary(t, (126, 115, 90), (196, 187, 160), 4, stain=(112, 92, 60), crack=0.6)
        n = L.pmap(lambda q: L.fbm(q, 40, 3, 7), t.P)
        c = c * np.clip(0.94 + 0.35 * n, 0.7, 1.2)[:, None]
        return L.mix(c, (46, 62, 50), L.step(-18, -90, t.C2) * 0.45), h
    pic = Z.lire(Z.baleine(), 0.176, 0.205, soft=1.2)

    def grave(t):
        """Scène gravée à l'aiguille et noircie à la suie, bordure de cordage."""
        x, y = -(t.P[:, 0] - F(c[0])), -(t.P[:, 1] - F(c[1]))
        n = L.pmap(lambda q: L.fbm(q, 22, 4, 3), t.P)
        k = L.mix((158, 140, 104), (214, 204, 176), np.clip(0.60 + 0.9 * n, 0, 1))
        e = np.hypot(x / F(half[0]), y / F(half[1]))
        a = np.arctan2(y, x)
        ink = pic(x, y) * L.step(0.86, 0.84, e)
        ink = np.maximum(ink, np.exp(-(((e - 0.875) / 0.010) ** 2)))
        rope_ = L.step(0.55, 0.75, np.sin(a * 46 + (e - 0.93) * 60)) * L.step(0.895, 0.905, e) * L.step(0.965, 0.955, e)
        ink = np.maximum(ink, rope_)
        k = L.mix(k, (26, 21, 24), ink * (0.95 + 0.3 * n))
        return L.mix(k, (92, 66, 36), L.step(0.97, 1.02, e) * 0.7), -0.0004 * ink

    def dent_(t):
        n = L.pmap(lambda q: L.fbm(q, 60, 3, 5), t.P)
        s_ = np.clip(t.S / 0.085, 0, 1)
        k = L.mix((112, 88, 56), (222, 214, 192), np.clip(0.15 + 1.5 * s_ + 0.35 * n, 0, 1))
        for lv in (0.24, 0.30, 0.44):   # filets gravés
            k = L.mix(k, (34, 26, 24), np.exp(-(((s_ - lv) / 0.018) ** 2)) * 0.8)
        return k, np.zeros(len(t), F)

    def fanon(t):
        n = L.pmap(lambda q: L.fbm(q, np.array([90, 5, 90], F), 3, 6), t.P)
        k = L.mix((14, 13, 14), (58, 50, 42), np.clip(0.4 + 0.9 * n, 0, 1))
        return L.mix(k, (128, 108, 74), np.exp(-(((t.G - 1.004) / 0.004) ** 2)) * 0.55), 0.0004 * n

    def tricot(t):
        c, h = E.drap(t, (20, 40, 42), (66, 100, 98), 6, weave=0.0050, dirt=0.3, worn=0.4)
        return c, h

    def visage(t, q, c, h):
        """Peau brûlée par le sel ; une vieille cicatrice de harpon descend du front à la joue."""
        x, y = q[:, 0], q[:, 1]
        line_ = 0.034 + 0.010 * np.sin(y * 40)
        on = np.exp(-(((x + line_) / 0.0022) ** 2)) * L.step(-0.052, -0.046, y) * L.step(0.066, 0.060, y) * (q[:, 2] > 0.0)
        return L.mix(c, (186, 128, 112), on * 0.75), h - 0.0008 * on
    p.paint(cuir_cire=toile_cire, os_baleine=os_, ivoire_grave=grave, dent_cachalot=dent_, corne_fanon=fanon, laine_tricot=tricot, laine_braies=lambda t: E.drap(t, (22, 22, 24), (64, 62, 60), 4, dirt=0.4), corde=lambda t: M.cord(t, (74, 58, 38), (158, 134, 94), 0.0075), bois_hampe=lambda t: M.timber(t, (48, 34, 24), (112, 82, 54), 3, axis=1),
            metal_fer=acier(0.35, 0.8, 6), metal_laiton=lambda t: E.laiton(t, (74, 50, 24), (194, 146, 76), seed=5, verdigris=0.4), cuir_ceinture=E.cuir((26, 20, 17), (72, 54, 42), width=0.066, seed=3), cuir_gant=E.cuir((28, 22, 19), (80, 60, 46), seed=6), cuir_botte=B.cuir_botte((22, 20, 20), (62, 54, 48), (84, 82, 74), 0.5), cuir_sangle=E.cuir((22, 18, 16), (62, 50, 42), width=0.020), cuir_semelle=E.cuir((18, 15, 14), (46, 38, 34)),
            poil_barbe=E.lisse(E.poil((126, 122, 112), (172, 168, 156), (208, 204, 192), (0, -1, 0.0), 190, seed=3), 0.30), poil_tete=E.lisse(E.poil((116, 112, 102), (166, 162, 150), (206, 202, 190), (0, -1, 0.3), seed=2)))
    p.tile(lueur_elme=T.Swatch(E.flamme_tile((150, 146, 206), (84, 58, 178), (34, 20, 104)), 0.10, 0.10, 1.0, unit=True),
           poil_meche=T.Swatch(M.strand_tile((92, 88, 80), (172, 168, 156), (232, 228, 216), 4, 30, wave=0.02, gap=0.5), 0.45, 0.09, 1.0, unit=True),
           poil_fanon=T.Swatch(M.strand_tile((52, 42, 30), (120, 98, 66), (184, 160, 116), 5, 26, wave=0.03, gap=0.5), 0.10, 0.10, 1.0, unit=True))
    p.finesse('torse_ivoire_grave', 2.6)
    B.peindre_tete(p, v, 'tannee', (168, 164, 206), 0.9, seed=6, brow=(204, 200, 188), brow_thick=1.7, dirt=0.15, ruddy=0.6, extra=visage, eye_shadow=0.35, stubble=0.2, stubble_color=(170, 166, 156),
                   scalp=((168, 164, 152), lambda q: L.step(0.012, -0.022, q[:, 2]) * L.step(0.075, 0.045, q[:, 1])))
    return p, couteau_depecer(os_, dent_), None


def franges_fanon(bag, G, N, seed):
    """Le bout frangé d'un fanon : deux nappes de crins."""
    rnd = np.random.default_rng(seed)
    row, n = K.resample(G[-1], 7), L.unit(K.resample(N[-1], 7))
    for side in (0, 1):
        fall = 0.062 * rnd.uniform(0.70, 1.15, 7)
        low = row - np.array([0, 1.0, 0]) * fall[:, None] + n * (0.006 if side == 0 else -0.002)
        P, S_, V_ = np.stack([row + (0, 0.010, 0), low]), np.stack([np.zeros(7), fall / 0.075]), np.linspace(0, 1, 7)
        if side == 0:
            P, S_, V_ = P[:, ::-1], S_[:, ::-1], V_[::-1]
        bag.nappe('poil_fanon', P, S_, V_)


def couteau_depecer(os_, dent_):
    """Grand couteau à dépecer : lame large, manche d'os gravé qui finit en queue de baleine."""
    def garde(b):
        S.os_courbe(b, 'os_baleine', [(-0.070, 0.112, 0), (-0.035, 0.096, 0), (0.0, 0.090, 0), (0.045, 0.088, 0), (0.078, 0.104, 0)], 0.0150, (0, 0, 1.0), 0.80, 7, 11)
        a = np.linspace(0, 5 * math.tau, 46)
        K.rope(b, 'corde', [(0.0205 * math.cos(q), 0.062 + 0.022 * k / 45, 0.0185 * math.sin(q)) for k, q in enumerate(a)], 0.0044, 46, sides=4)

    def pommeau(b):
        for s in (-1, 1):   # la queue
            G = []
            for t in np.linspace(0, 1, 6):
                c = np.array([s * 0.070 * t, -0.158 - 0.052 * t + 0.030 * t * t, 0])
                w = 0.026 * (1 - t) ** 0.7 + 0.004
                th = 0.0105 * (1 - 0.75 * t)
                G.append([c + (0, w * 0.55, 0), c + (0, 0, th), c - (0, w, 0), c - (0, 0, th)])
            G = np.array(G)
            if s < 0:
                G = G[:, ::-1]
            b.grid('os_baleine', G, np.linspace(0, 0.07, 6), np.linspace(0, 0.10, 5), closed=True)
        R.tourne(b, 'os_baleine', [(0.0135, -0.130), (0.0165, -0.142), (0.0150, -0.156), (0.0110, -0.166), (0.0, -0.172)], 10, (0, 0, 0), 1, 0.8, 0.0)
    w = sabre(garde, pommeau, grip='os_manche', half=0.062, tip=0.200, fuller=0.0, edge=lambda y: float(np.interp((y - 0.10) / 0.72, [0, 0.10, 0.45, 0.80, 1.0], [0.52, 0.70, 0.86, 1.10, 1.0])))

    def manche(t):
        c, h = os_(t)
        y = t.P[:, 1]
        for lv in (-0.110, -0.070, -0.030, 0.010, 0.045):
            c = L.mix(c, (30, 24, 24), np.exp(-(((y - lv) / 0.0016) ** 2)) * 0.85)
        zig = np.abs(((np.arctan2(t.P[:, 0], t.P[:, 2]) / math.tau * 9) % 1) - 0.5) * 2
        for lv in (-0.090, -0.010):
            c = L.mix(c, (30, 24, 24), np.exp(-(((y - lv - 0.009 * (zig - 0.5) * 2) / 0.0016) ** 2)) * 0.8)
        return c, h
    w.paint(metal_lame=lambda t: E.fil(t, (32, 35, 40), (150, 156, 162), seed=9, long=0.72, notch=1.3, rust=0.22, fuller=0.0), os_baleine=os_, os_manche=manche, corde=lambda t: M.cord(t, (74, 58, 38), (158, 134, 94), 0.0050))
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
