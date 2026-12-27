"""PNJ 16, naufrageur : trois propositions d'Opus.
16.1 L'allumeur de faux feux ; 16.2 Le plongeur de cloche ; 16.3 La harponneuse.
La bande porte le bleu-vert de la mer ; chacun sert le maître du même numéro (17.1 à 17.3)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import coiffes as Q
import habits as H
import marine as S
import membres as C
import poils as W
import teintes as E
import visage as V
from bandit import acier, sous
from chef_bandits import pousse

VERT = ((14, 34, 36), (50, 88, 86))          # le bleu-vert de la bande
FEUX = dict(lueur_verte=S.lueur((66, 196, 96), (10, 84, 40)), lueur_rouge=S.lueur((206, 42, 18), (92, 10, 6)), lueur_blanche=S.lueur((236, 176, 92), (176, 84, 22)))


def voile(low=VERT[0], high=VERT[1], seed=3, salt=(0.62, 0.86), mud=(0.62, 0.40), bands=None, **more):
    """Toile à voile teinte : grosse trame, plis blanchis, auréoles de sel, bas crotté."""
    def paint(t):
        c, h = E.drap(t, low, high, seed, weave=0.0034, dirt=0.40, worn=0.65, mud=mud, dirt_color=(44, 38, 30), stripes=bands, **more)
        return S.sel(t, c, salt, 0.030, seed, 0.55), h
    return paint


def cheveux_mouilles(bag, mat, hf, top, seed=1, count=18, long=(0.20, 0.30), start=1.690, a0=0.95, wide=(0.020, 0.034), r=(0.094, 0.112, 0.120, 0.128), wave=0.010):
    """Longues mèches collées par l'eau, d'une tempe à l'autre en passant par la nuque."""
    rnd = random.Random(seed)
    lines, up, w_ = [], [], []
    for j in range(count):
        a = a0 + (j + rnd.uniform(0.3, 0.7)) / count * (math.tau - 2 * a0)
        w, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        ln, ph = rnd.uniform(*long), rnd.uniform(0, 6)
        P = [np.array([0, start - ln * t, 0.018]) + w * (1.0, 1, 1.12) * np.interp(t, [0, 0.3, 0.7, 1.0], r) + s * wave * math.sin(7 * t + ph) * t for t in np.linspace(0, 1, 9)]
        lines.append(pousse(top, pousse(hf, P, 0.006), 0.014))
        up.append(L.unit(w + np.array([0, 0.2, 0])))
        w_.append(rnd.uniform(*wide))
    W.locks(bag, mat, lines, w_, up, 0.34, 5, 9, 0.05)


def chapeau_goudron(bag, mat, y0, r=(0.110, 0.126), high=0.098, brim=0.070, seed=3, center=(0.0, 0.016), lean=0.05):
    """Chapeau rond de matelot, toile goudronnée : calotte basse, bord relevé et gondolé."""
    ph = np.random.default_rng(seed).uniform(0, 6, 4)

    def warp(a, q, y):
        u = max(q - r[0], 0) / brim
        return (0.006 * math.sin(3 * a + ph[0]) * u - 0.004 * math.sin(2 * a + ph[1]) * (1 - u), u ** 1.6 * (0.030 + 0.013 * math.cos(2 * a + ph[2]) + 0.008 * math.sin(3 * a + ph[3])) + lean * (-math.cos(a)) * q * -1.0)
    prof = [(0.0, high), (r[0] * 0.45, high * 0.985), (r[0] * 0.80, high * 0.90), (r[0] * 0.98, high * 0.70), (r[0] * 1.03, high * 0.35), (r[0], 0.004), (r[0] * 1.10, -0.004), (r[0] + brim * 0.45, -0.007), (r[0] + brim * 0.80, -0.002), (r[0] + brim, 0.008)]
    P, N = R.tourne(bag, mat, prof, 26, (center[0], y0, center[1]), 1.0, r[1] / r[0], 0.0065, warp)
    return P


def un():
    """L'allumeur de faux feux : il porte les feux d'un navire, rouge à gauche, vert à droite, blanc
    derrière. De loin, la nuit, un capitaine croit suivre un autre bateau."""
    fresh()
    regime(0.66)
    p = Perso('corps')
    rnd = random.Random(11)
    body = C.tronc(carrure=0.98, poitrine=0.98, taille=0.95, voute=0.42)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.450, (0.184, 0.150), (0.300, 0.274), 11, 0.018, 8, slit=0.42, back=0.10, jag=0.040), None, 0.013, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0075, 7, 6), mesh=False)
    B.haut_bas(p, coat, 'vareuse', 'toile_voile', (1500, 1900), weight=sous(0.450, 0.270))
    bag, fine = L.Kitbag(), L.Kitbag()
    # Boutonnage : cabillots de bois et ganses de corde
    for y in (1.330, 1.235, 1.140, 1.045):
        c = np.asarray(coat.front(0.0, y), float) + (0, 0, -0.011)
        L.tube(bag, 'bois_cabillot', [c + (-0.024, 0.003, 0), c, c + (0.024, -0.003, 0)], [0.0040, 0.0075, 0.0040], 6, n=5)
        for s in (-1, 1):
            q = np.asarray(coat.front(s * 0.056, y + 0.004), float) + (0, 0, -0.004)
            K.rope(bag, 'corde', [q, (q + c) / 2 + (0, 0.010, -0.002), c + (s * 0.004, 0.002, -0.006), (q + c) / 2 + (0, -0.010, -0.002), q], 0.0034, 12, sides=4)
            K.ball(bag, 'corde', q, 0.0070, rows=4, sides=6)
    # Collet taillé dans une voile rayée
    H.mantelet(bag, 'toile_rayee', coat, lambda a: 1.330 - 0.090 * (1 - math.cos(a)) / 2, 0.40, 0.58, 1.474, 7, 29, 0.012, 0.0075, folds=9, fold=0.010, flare=0.012, jag=lambda u: 0.12 * abs(math.sin(u * 25)) * (0.4 + 0.6 * abs(math.sin(u * 9.7))), seed=5)
    # Écharpe de grosse laine
    p.put('torse', S.echarpe('echarpe', 'laine_echarpe', (0.0, 1.474, 0.012), (0.106, 0.112), 0.029, 2, 3, 900)[0])
    P = np.zeros((8, 4, 3))
    for i, t in enumerate(np.linspace(0, 1, 8)):
        for j, u in enumerate(np.linspace(-1, 1, 4)):
            q = np.asarray(coat.front(0.075 + 0.012 * math.sin(4 * t), 1.440 - 0.275 * t), float)
            P[i, j] = q + (u * 0.033 * (0.7 + 0.3 * t), 0, -0.030 + 0.006 * math.cos(3 * t))
    H.coque(bag, 'laine_echarpe', P, 0.0110, np.tile([0, 0, -1.0], (8, 4, 1)))
    # Feux de position : la planche qui cache la lampe au porteur, la tablette, le fanal
    for s, glow, wood in ((1, 'lueur_verte', 'bois_vert'), (-1, 'lueur_rouge', 'bois_rouge')):
        turned = L.turn(0.0, -s * 0.16, 0.0)
        o = np.array([s * 0.205, 1.482, -0.006])
        put = lambda x, y, z: o + turned @ np.array([s * x, y, z])
        G = np.array([[put(0.004 * math.sin(z * 30), y + (0.024 if y > 0.1 else 0.0) * math.cos(z * 12), z) for z in np.linspace(-0.120, 0.120, 6)] for y in (0.186, 0.090, -0.010)])
        H.coque(bag, wood, G, 0.0130, np.tile(turned @ np.array([s, 0, 0.0]), (3, 6, 1)))
        G = np.array([[put(x, 0.0, z) for z in np.linspace(-0.082, 0.082, 4)] for x in (0.004, 0.066, 0.126)])
        H.coque(bag, wood, G, 0.0130, np.tile([0, 1.0, 0], (3, 4, 1)))
        for z in (-0.070, 0.070):
            L.tube(bag, 'metal_fer', [put(0.010, 0.074, z), put(0.052, 0.050, z), put(0.098, 0.010, z)], [0.0046] * 3, 5, n=5)
        S.fanal(bag, put(0.070, 0.006, 0.0), 0.056, 0.110, glow)
        P = [np.asarray(coat.front(s * x, y), float) for x, y in ((0.196, 1.420), (0.176, 1.330), (0.158, 1.200), (0.146, 1.080), (0.140, 0.985))]
        K.strap(bag, 'cuir_sangle', coat, np.array(P), 0.030, 0.006, lift=0.002, n=22, smooth=3)
        P = [np.asarray(coat.back(s * x, y), float) for x, y in ((0.186, 1.430), (0.150, 1.330), (0.080, 1.180), (0.020, 1.060), (-0.030, 0.985))]
        K.strap(bag, 'cuir_sangle', coat, np.array(P), 0.030, 0.006, lift=0.002 + 0.006 * (s > 0), n=22, smooth=3)
        c = np.asarray(coat.front(s * 0.158, 1.205), float)
        K.buckle(bag, 'metal_cuivre', c + (0, 0, -0.012), (0, 0, -1.0), (0, 1.0, 0), 0.036, 0.044, 0.0046)
    p.bag('torse', bag, 46)
    # Hanches : ceinture de corde, feu de poupe, burette d'huile, étoupe, croc de rechange
    low = L.Kitbag()
    for k, y in enumerate((0.966, 0.944, 0.922)):
        q = K.ring(coat, y, 42, tilt=0.003 * (-1) ** k)
        n = L.unit((q - np.array([0, 0, 0.004])) * (1, 0, 1))
        K.rope(low, 'corde', np.concatenate([q + n * 0.008, q[:1] + n[:1] * 0.008]), 0.0115, 76, sides=5)
    c = np.asarray(coat.front(0.030, 0.944), float) + (0, 0, -0.024)
    K.ball(low, 'corde', c, 0.024, rows=5, sides=8, squash=0.85)
    for s, ln in ((-1, 0.150), (1, 0.215)):
        e = [c, c + (s * 0.016, -0.050, -0.010)] + [np.asarray(coat.front(0.030 + s * (0.018 + 0.05 * t), 0.944 - ln * t), float) + (0, 0, -0.012) for t in (0.6, 1.0)]
        K.rope(low, 'corde', e, 0.0095, 14, sides=5)
        K.ball(low, 'corde', e[-1], 0.0140, rows=4, sides=7)
    back = np.asarray(coat.back(0.0, 0.800), float) + (0, 0, 0.062)
    S.fanal(low, back - (0, 0.060, 0), 0.052, 0.108, 'lueur_blanche')
    hook = np.asarray(coat.back(0.0, 0.950), float) + (0, 0, 0.022)
    K.rope(low, 'corde', [back + (0, 0.124, 0), back + (0, 0.142, -0.006), hook], 0.0062, 8, sides=5)
    a = 1.02   # burette
    w = np.array([math.sin(a), 0, -math.cos(a)])
    at = np.asarray(coat.around(0.810, a), float) * (1, 0, 1) + np.array([0, 0.790, 0]) + w * 0.050
    R.tourne(low, 'metal_cuivre', [(0.0, 0.104), (0.012, 0.102), (0.013, 0.082), (0.024, 0.066), (0.040, 0.040), (0.046, 0.010), (0.044, -0.030), (0.036, -0.046), (0.0, -0.048)], 14, at, 1, 1, 0.0)
    side = np.cross(w, (0, 1.0, 0))
    L.tube(low, 'metal_cuivre', [at + side * 0.036 + (0, -0.010, 0), at + side * 0.070 + (0, 0.030, 0), at + side * 0.088 + (0, 0.092, 0)], [0.0100, 0.0068, 0.0040], 6, n=7)
    L.tube(low, 'metal_cuivre', [at - side * 0.012 + (0, 0.094, 0), at - side * 0.062 + (0, 0.070, 0), at - side * 0.044 + (0, 0.000, 0)], [0.0042] * 3, 5, n=8)
    K.rope(low, 'corde', [at + (0, 0.100, 0), np.asarray(coat.around(0.940, a), float) + w * 0.026], 0.0046, 5, sides=4)
    a = -1.10   # torches d'étoupe
    w = np.array([math.sin(a), 0, -math.cos(a)])
    side = np.cross(w, (0, 1.0, 0))
    for j, dy in ((-1, 0.0), (0, 0.018), (1, -0.010)):
        q = np.asarray(coat.around(0.930, a), float) + w * (0.026 + 0.012 * (j == 0)) + side * 0.026 * j
        L.tube(low, 'bois_cabillot', [q + (0, 0.060 + dy, 0), q, q + w * 0.030 - (0, 0.200 - dy, 0) + side * 0.016 * j], [0.0085, 0.0095, 0.0085], 6, n=5)
        e = q + w * 0.031 - (0, 0.215 - dy, 0) + side * 0.017 * j
        L.tube(low, 'etoupe', [e + (0, 0.050, 0), e + (0, 0.020, 0), e - (0, 0.022, 0), e - (0, 0.050, 0)], [0.012, 0.0225, 0.0235, 0.0110], 7, n=7)
    p.bag('bassin', low, 46)
    # Bras : manches larges, revers de toile écrue, corde au poignet
    arm = B.manche(p, gros=0.98, ampleur=0.013, amp=0.009, mat='toile_voile', room=0.05, tris=720)
    fore = B.avant_manche(p, gros=0.98, ampleur=0.013, amp=0.008, mat='toile_voile', tris=520)
    b = L.Kitbag()
    H.fut(b, 'toile_revers', fore, (-0.098, -0.120, -0.152, -0.184), 18, 0.010, (0, -0.012), 0.0085, rim=0.0)
    for k in range(3):
        a = np.arange(13) / 13 * math.tau
        K.closed_tube(b, 'corde', [np.asarray(H._around(fore, -0.172 - 0.010 * k, q, (0, -0.012), 0.013), float) for q in a], 0.0052, 5, (0, 1.0, 0))
    p.bag('avant_bras_d', b, 46)
    B.main(p, gros=1.0, gant=None, tris=1150)
    B.jambes(p, 1.0, 'toile_braies', haut=-0.130, revers=0.046, sangles=1, metal='metal_cuivre', ampleur=0.016, amp=0.011, tris=(680, 760, 720))
    # Tête : figure creuse noircie de fumée, sourire en coin, tignasse trempée, chapeau goudronné
    v = V.Visage(largeur=0.93, longueur=1.06, machoire=0.96, menton=1.10, galoche=0.20, pommettes=1.25, joues=-0.75, nez=1.18, nez_large=0.98, bosse=0.35, crochu=0.45, arcade=1.15, rides=0.85, froncement=0.35, ouvert=0.44, pente=0.05, tombe=0.12, poches=0.8, levres=0.72, sourire=0.95, oreilles=1.05)
    p.put('tete', v.skin(tris=4400))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.barbe(v, full=0.0050, chin=0.0150, low=-0.128, tris=800, seed=7, groove=0.6)[0])
    p.put('tete', Q.moustache(v, thick=0.0075, wide=0.0068, droop=0.024, reach=0.034, tris=260, seed=3)[0])
    base = float(v.at(0, 0.068, 0.0)[1])
    hair, hf = Q.cheveux(v, 'chevelure', 'poil_tete', 0.012, 700, 5, way=lambda x, y, f: (x * 5, x * 0 - 1.0, x * 0 - 0.3))
    p.put('tete', hair)
    strands = L.Kitbag()
    cheveux_mouilles(strands, 'poil_meche', hf, coat, 9, 20, (0.17, 0.27), base + 0.002)
    lines = []
    for s in (-1, 1):
        for k, x in enumerate((0.058, 0.046)):
            lines.append(pousse(hf, [v.at(s * x, 0.072, 0.066), v.at(s * (x + 0.014), 0.030, 0.066), v.at(s * (x + 0.020), -0.030, 0.052), v.at(s * (x + 0.016 - 0.01 * k), -0.085 - 0.02 * k, 0.058)], 0.004))
    W.locks(strands, 'poil_meche', lines, 0.016, [np.array([1.0 if i > 1 else -1.0, 0, -0.8]) for i in range(4)], 0.35, 5, 7, 0.05)
    p.bag('tete', strands, 70, False)
    b = L.Kitbag()
    chapeau_goudron(b, 'toile_goudron', base)
    loop = np.array([(0.1135 * math.sin(a), base + 0.018 + 0.0055 * math.cos(a), 0.016 - 0.1300 * math.cos(a)) for a in np.arange(26) / 26 * math.tau])
    R.cercle(b, 'ruban', loop, 0.026, 0.0045, (0, 1.0, 0))
    for x, ln, sd in ((-0.020, 0.150, 1), (0.024, 0.205, 4)):   # pans du ruban dans le dos
        P = np.array([[(x + u * 0.014 + 0.012 * math.sin(4 * t + sd), base + 0.022 - ln * max(t - 0.12, 0) / 0.88 + 0.010 * math.sin(math.pi * min(t / 0.3, 1)), 0.150 + 0.050 * min(t / 0.3, 1) + 0.008 * math.sin(6 * t + sd)) for u in (-1, 0, 1)] for t in np.linspace(0, 1, 7)])
        H.coque(b, 'ruban', P, 0.0040, np.tile([0, 0.2, 1.0], (7, 3, 1)))
    c = v.at(0.083, -0.040, -0.012)   # anneau d'oreille
    K.closed_tube(b, 'metal_cuivre', [np.array(c) + (0.003, -0.012 + 0.0135 * math.cos(a), 0.0135 * math.sin(a)) for a in np.arange(12) / 12 * math.tau], 0.0028, 5, (1.0, 0, 0))
    p.bag('tete', b, 46)
    p.cache('peau_tete', lambda q: q[:, 1] > base + 0.030)
    # --- Peinture

    def rayures(t, c):   # voile rayée, délavée
        n = L.pmap(lambda q: L.fbm(q, 9, 2, 4), t.P)
        a = np.arctan2(t.P[:, 0], -(t.P[:, 2] - 0.01)) * 0.20 + 0.004 * n
        return L.mix(c, L.mix(VERT[0], VERT[1], np.clip(0.55 + 0.5 * n, 0, 1)), L.step(0.235, 0.265, np.abs(((a / 0.076) % 1) - 0.5)) * 0.90)

    def laine(t):
        c, h = E.drap(t, (92, 82, 66), (162, 148, 122), 6, weave=0.0050, nap=1.6, dirt=0.45, worn=0.4)
        round_ = np.arctan2(t.P[:, 0], -(t.P[:, 2] - 0.012)) * 0.108
        s_ = np.where(t.G > 0, t.S, round_)
        band = L.step(0.22, 0.27, np.abs(((s_ / 0.075) % 1) - 0.5))
        return L.mix(c, L.mix(c, VERT[1], 0.86) * 0.70, band), h + 0.0008 * np.sin(s_ * 900) * t.fine(0.007)

    def planche(low, high, seed):
        def paint(t):
            c, h = M.timber(t, (54, 44, 36), (112, 96, 78), seed, axis=2, rings=60.0, crack=0.8)
            n = L.pmap(lambda q: L.fbm(q, 26, 4, seed + 1), t.P)
            coat_ = L.step(-0.26, -0.12, n) * (1 - 0.65 * L.step(20, 120, t.C1))
            return L.mix(c, L.mix(low, high, np.clip(0.55 + 0.9 * n, 0, 1)), coat_ * 0.92), h + 0.0006 * coat_
        return paint

    def goudron(t):
        c, h = E.cuir((13, 13, 15), (54, 52, 52), seed=6)(t)
        n = L.pmap(lambda q: L.fbm(q, 30, 3, 8), t.P)
        crack = L.pmap(lambda q: L.ridges(q, 44, 2, 5), t.P)
        c = L.mix(c, (92, 88, 80), L.step(0.86, 0.96, crack) * L.step(-0.1, 0.2, n) * 0.55)
        return S.sel(t, c, base + 0.055, 0.02, 3, 0.35), h - 0.0006 * L.step(0.86, 0.96, crack)

    def fumee(t, q, c, h):   # noir de lampe autour des yeux et sur l'arête du nez
        x, y = np.abs(q[:, 0]), q[:, 1]
        n = L.pmap(lambda k: L.fbm(k, 40, 3, 6), t.P)
        front = L.step(-0.01, 0.02, q[:, 2])
        soot = np.exp(-((x - 0.034) / 0.026) ** 2 - ((y - 0.000) / 0.019) ** 2) + 0.7 * np.exp(-((x - 0.050) / 0.012) ** 2 - ((y + 0.045) / 0.030) ** 2) * (q[:, 0] > 0)
        return L.mix(c, (20, 18, 18), np.clip(soot * (0.95 + 0.9 * n), 0, 1) * front * 0.80), h
    p.paint(toile_voile=voile(), toile_rayee=lambda t: E.drap(t, (96, 88, 74), (170, 158, 134), 5, weave=0.0034, dirt=0.45, worn=0.5, stripes=rayures), toile_revers=lambda t: E.drap(t, (90, 82, 68), (160, 148, 124), 8, weave=0.0034, dirt=0.5), laine_echarpe=laine,
            toile_braies=voile((50, 45, 38), (118, 108, 92), 7, (0.0,), (-0.28, -0.44)), corde=lambda t: M.cord(t, (76, 62, 42), (150, 128, 92), 0.0110), bois_cabillot=lambda t: M.bark(t, (60, 42, 28), (128, 96, 64), (32, 22, 16), 5, 70.0, 5.0, 0.3), etoupe=X.laine((78, 66, 48), (150, 132, 100), 3),
            bois_vert=planche((10, 52, 30), (34, 104, 62), 3), bois_rouge=planche((70, 12, 10), (136, 34, 26), 4), metal_fer=acier(0.55, 0.7, 7), metal_cuivre=S.cuivre(4), cuir_sangle=E.cuir((30, 23, 19), (78, 58, 43), width=0.030), cuir_botte=B.cuir_botte((30, 25, 22), (76, 60, 48)), cuir_semelle=E.cuir((24, 20, 17), (56, 43, 34)),
            toile_goudron=goudron, ruban=lambda t: E.drap(t, *VERT, 9, dirt=0.3, worn=0.6), main_nue=V.main_nue('tannee', 5, dirt=1.0, dirt_color=(34, 28, 25)), poil_tete=E.lisse(E.poil((34, 28, 23), (70, 60, 48), (104, 92, 74), (0, -1, 0.3), seed=2)), poil_barbe=E.lisse(E.poil((40, 34, 28), (92, 80, 64), (142, 128, 104), seed=3)), **FEUX)
    p.tile(poil_meche=W.strands((32, 27, 22), (74, 63, 50), (118, 104, 84), 4, 30, wide=0.09, long=0.20))
    B.peindre_tete(p, v, 'tannee', (150, 162, 150), 0.6, seed=6, brow=(66, 56, 44), brow_thick=1.1, dirt=0.55, ruddy=1.05, stubble=0.6, stubble_color=(92, 82, 68), extra=fumee)
    return p, croc(), None


def croc():
    """Croc de naufrageur : de quoi harponner une amarre, une caisse ou un marin."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    L.tube(b, 'bois_manche', [(0, -0.140, 0), (0, -0.040, 0), (0.001, 0.120, 0), (0, 0.290, 0)], [0.0170, 0.0158, 0.0150, 0.0142], 8, n=10)
    a = np.linspace(0, 9 * math.tau, 100)
    K.rope(b, 'corde', np.stack([0.0165 * np.cos(a), -0.090 + 0.165 * a / a[-1], 0.0165 * np.sin(a)], 1), 0.0050, 100, sides=4)
    L.tube(b, 'metal_croc', [(0, 0.225, 0), (0, 0.300, 0), (0, 0.330, 0)], [0.0180, 0.0195, 0.0165], 8, n=5)
    for y in (0.240, 0.285):
        for s in (-1, 1):
            K.dome(b, 'metal_croc', (0, y, s * 0.0180), (0, 0, s), 0.0062, 0.6, 7, 1)
    L.tube(b, 'metal_croc', [(0, 0.322, 0), (0.001, 0.420, 0), (0.0, 0.500, 0), (0, 0.565, 0)], [0.0170, 0.0145, 0.0115, 0.0008], 7, n=9, flat=0.8, up=(0, 0, 1.0))
    L.tube(b, 'metal_croc', [(0, 0.335, 0), (-0.030, 0.392, 0), (-0.078, 0.428, 0), (-0.120, 0.400, 0), (-0.124, 0.345, 0), (-0.096, 0.300, 0)], [0.0165, 0.0168, 0.0160, 0.0142, 0.0110, 0.0008], 7, n=16, flat=0.8, up=(0, 0, 1.0))
    X.anneau(b, 'metal_croc', (0, -0.156, 0), 0.0170, 0.0040, (0, 0, 1.0), 12, 5)
    K.rope(b, 'corde', [(0, -0.172, 0), (0.010, -0.200, 0.006), (0.004, -0.232, 0.0)], 0.0056, 7, sides=4)
    w.bag('arme', b, 42)
    w.paint(bois_manche=lambda t: M.bark(t, (50, 38, 30), (118, 96, 72), (28, 22, 17), 7, 60.0, 5.0, 0.35), corde=lambda t: M.cord(t, (30, 26, 22), (92, 80, 62), 0.0052), metal_croc=acier(0.50, 0.85, 6, dark=(26, 26, 30), light=(126, 126, 132)))
    return w


if __name__ == '__main__':
    B.finir(*{1: un}[CHOICE]())
