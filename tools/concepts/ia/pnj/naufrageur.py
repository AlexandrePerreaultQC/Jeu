"""PNJ 16, naufrageur : trois propositions d'Opus.
16.1 L'allumeur de faux feux ; 16.2 Le plongeur de cloche ; 16.3 La chasseuse de requins.
La bande porte le bleu-vert de la mer ; chacun sert le maître du même numéro (17.1 à 17.3)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import couture as J
import coiffes as Q
import habits as H
import marine as S
import membres as C
import poils as W
import teintes as E
import visage as V
from bandit import acier, sous
from chef_bandits import plaque, plomb, pousse

VERT = ((13, 27, 29), (43, 67, 64))          # le bleu-vert de la bande
FEUX = dict(lueur_verte=S.lueur((46, 176, 78), (5, 52, 24), 0.114), lueur_rouge=S.lueur((176, 24, 12), (62, 4, 4), 0.114), lueur_blanche=S.lueur((236, 172, 88), (150, 66, 16), 0.112))


def voile(low=VERT[0], high=VERT[1], seed=3, salt=(0.60, 0.80), mud=(0.62, 0.40), bands=None, spots=None, worn=0.65, **more):
    """Toile à voile teinte : grosse trame, plis blanchis, auréoles de sel, bas crotté ; spots : pièces
    recousues (teintes.pieces_cousues)."""
    def paint(t):
        c, h = E.drap(t, low, high, seed, weave=0.0034, dirt=0.50, worn=worn, mud=mud, dirt_color=(40, 34, 27), stripes=bands, **more)
        n = L.pmap(lambda q: L.fbm(q, 5, 3, seed + 9), t.P)   # grandes plages passées au soleil
        c = c * np.clip(1.0 + 0.50 * n, 0.65, 1.35)[:, None]
        if salt:
            c = S.sel(t, c, salt, 0.030, seed, 0.42)
        if spots:
            c, h = E.pieces_cousues(t, c, h, spots, seed)
        return c, h
    return paint


def cheveux_mouilles(bag, mat, hf, top, seed=1, count=18, long=(0.20, 0.30), start=1.690, a0=0.95, wide=(0.020, 0.034), r=(0.094, 0.112, 0.120, 0.128), wave=0.010, racine=0.0):
    """Longues mèches collées par l'eau, d'une tempe à l'autre en passant par la nuque. racine :
    de combien leur départ s'enfonce sous un bandeau ou une couronne."""
    rnd = random.Random(seed)
    lines, up, w_ = [], [], []
    for j in range(count):
        a = a0 + (j + rnd.uniform(0.3, 0.7)) / count * (math.tau - 2 * a0)
        w, s = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        ln, ph = rnd.uniform(*long), rnd.uniform(0, 6)
        P = [np.array([0, start - ln * t, 0.018]) + w * (1.0, 1, 1.12) * np.interp(t, [0, 0.3, 0.7, 1.0], r) + s * wave * math.sin(7 * t + ph) * t for t in np.linspace(0, 1, 9)]
        line = np.array(pousse(top, pousse(hf, P, 0.006), 0.014), float)
        line[0] -= w * racine
        lines.append(line)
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
    arm = B.manche(p, gros=0.98, ampleur=0.013, amp=0.009, mat='toile_manche', room=0.05, tris=720)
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
    J.pelerine(p, p.tout, 'collet', 'toile_rayee', (1300, 0), lambda a: 1.322 - 0.090 * (1 - np.cos(a)) / 2, 1.474, (0.040, 0.092), 0.012, 0.003, 7, 0.0, J.lambeaux(0.010, 0.080, 5), large=0.212, encolure=0.115)
    # Écharpe de grosse laine
    p.put('torse', S.echarpe('echarpe', 'laine_echarpe', (0.0, 1.474, 0.012), (0.106, 0.112), 0.029, 2, 3, 900)[0])
    P = np.zeros((8, 4, 3))
    for i, t in enumerate(np.linspace(0, 1, 8)):
        for j, u in enumerate(np.linspace(-1, 1, 4)):
            q = np.asarray(coat.front(0.075 + 0.012 * math.sin(4 * t), 1.440 - 0.275 * t), float)
            P[i, j] = q + (u * 0.033 * (0.7 + 0.3 * t), 0, -0.036 + 0.006 * math.cos(3 * t))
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
        # Bretelles : elles sortent de sous le collet
        P = [np.asarray(coat.front(s * x, y), float) for x, y in ((0.178, 1.345), (0.169, 1.280), (0.158, 1.200), (0.146, 1.080), (0.140, 0.985))]
        K.strap(bag, 'cuir_sangle', coat, np.array(P), 0.030, 0.006, lift=0.002, n=22, smooth=3)
        P = [np.asarray(coat.back(s * x, y), float) for x, y in ((0.112, 1.262), (0.080, 1.180), (0.050, 1.120), (0.020, 1.060), (-0.030, 0.985))]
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
    for a in (0.72, -0.72):   # rabats de poche
        G, N = H.pan(low, 'toile_rabat', coat, a, 0.800, 0.735, 0.130, 0.006, 0.006, 4, 5, 0.0065, 0.002, 1.0, 0.0, 3)
        K.dome(low, 'metal_cuivre', G[2, 2] + N[2, 2] * 0.001, N[2, 2], 0.0090, 0.45, 9, 1)
    p.bag('bassin', low, 46)
    # Bras : manches larges, revers de toile écrue, corde au poignet
    fore = B.avant_manche(p, gros=0.98, ampleur=0.013, amp=0.008, mat='toile_manche', tris=520)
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
    p.cache('vareuse_haut', lambda q: q[:, 1] > 1.492)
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
        c, h = E.cuir((11, 11, 13), (44, 42, 43), seed=6)(t)
        n = L.pmap(lambda q: L.fbm(q, 30, 3, 8), t.P)
        crack = L.pmap(lambda q: L.ridges(q, 44, 2, 5), t.P)
        c = L.mix(c, (84, 80, 74), L.step(0.90, 0.98, crack) * L.step(0.0, 0.25, n) * 0.40)
        return S.sel(t, c, base + 0.055, 0.02, 3, 0.35), h - 0.0006 * L.step(0.86, 0.96, crack)

    def fumee(t, q, c, h):   # noir de lampe autour des yeux et sur l'arête du nez
        x, y = np.abs(q[:, 0]), q[:, 1]
        n = L.pmap(lambda k: L.fbm(k, 40, 3, 6), t.P)
        front = L.step(-0.01, 0.02, q[:, 2])
        soot = np.exp(-((x - 0.034) / 0.026) ** 2 - ((y - 0.000) / 0.019) ** 2) + 0.7 * np.exp(-((x - 0.050) / 0.012) ** 2 - ((y + 0.045) / 0.030) ** 2) * (q[:, 0] > 0)
        return L.mix(c, (20, 18, 18), np.clip(soot * (1.25 + 0.9 * n), 0, 1) * front * 0.90), h
    PIECES = [((0.130, 1.02, -0.16), 0.050, 0.3, (96, 40, 30)), ((-0.11, 0.62, -0.24), 0.060, -0.25, (118, 104, 82)), ((0.20, 0.56, -0.16), 0.048, 0.5, (62, 52, 42)), ((0.02, 1.02, 0.15), 0.060, 0.15, (118, 104, 82)), ((-0.18, 0.60, 0.18), 0.055, -0.4, (96, 40, 30))]
    p.paint(toile_voile=voile(spots=PIECES), toile_manche=voile(seed=6, salt=None, mud=None, worn=0.25, bleach=1.1, spots=[((0.045, -0.172, 0.035), 0.042, 0.4, (118, 104, 82))]), toile_rayee=lambda t: E.drap(t, (96, 88, 74), (170, 158, 134), 5, weave=0.0034, dirt=0.45, worn=0.5, stripes=rayures), toile_rabat=voile(seed=8, salt=None, mud=None), toile_revers=lambda t: E.drap(t, (90, 82, 68), (160, 148, 124), 8, weave=0.0034, dirt=0.5), laine_echarpe=laine,
            toile_braies=voile((46, 41, 35), (108, 98, 83), 7, None, (-0.28, -0.44)), corde=lambda t: M.cord(t, (76, 62, 42), (150, 128, 92), 0.0110), bois_cabillot=lambda t: M.bark(t, (60, 42, 28), (128, 96, 64), (32, 22, 16), 5, 70.0, 5.0, 0.3), etoupe=X.laine((78, 66, 48), (150, 132, 100), 3),
            bois_vert=planche((10, 52, 30), (34, 104, 62), 3), bois_rouge=planche((70, 12, 10), (136, 34, 26), 4), metal_fer=acier(0.55, 0.7, 7), metal_cuivre=S.cuivre(4), cuir_sangle=E.cuir((30, 23, 19), (78, 58, 43), width=0.030), cuir_botte=B.cuir_botte((30, 25, 22), (76, 60, 48)), cuir_semelle=E.cuir((24, 20, 17), (56, 43, 34)),
            toile_goudron=goudron, ruban=lambda t: E.drap(t, *VERT, 9, dirt=0.3, worn=0.6), main_nue=V.main_nue('tannee', 5, dirt=1.0, dirt_color=(34, 28, 25)), poil_tete=E.lisse(E.poil((34, 28, 23), (70, 60, 48), (104, 92, 74), (0, -1, 0.3), seed=2)), poil_barbe=E.lisse(E.poil((34, 28, 23), (76, 65, 52), (112, 98, 78), seed=3)), **FEUX)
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


# --- 16.2 : le plongeur de cloche ------------------------------------------------------------

HUBLOT = 0.089          # rayon de l'ouverture du casque
AXE = 0.004             # le casque est centré un peu derrière l'axe du corps


def chaudron(yh):
    """Un chaudron de cuivre retourné en casque : collerette du hublot ouvert sur le visage (yh : sa
    hauteur), deux bossages pour les petits hublots, le pied rond du chaudron en haut, sa lèvre en bas."""
    f = L.Field(L.ticks(-0.205, 0.205, 0.0027 * STEP), L.ticks(1.455, 1.895, 0.0027 * STEP), L.ticks(-0.205, 0.195, 0.0027 * STEP))
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    ys = [1.455, 1.486, 1.501, 1.520, 1.570, 1.640, 1.710, 1.765, 1.800, 1.900]
    rs = [0.158, 0.158, 0.146, 0.140, 0.149, 0.1540, 0.150, 0.137, 0.118, 0.060]

    def skin(X, Y, Z, off=0.0):
        q = X ** 2 + (Z - F(AXE)) ** 2
        d = np.sqrt(q) - np.interp(Y, ys, rs).astype(F) + F(off)
        top = Y - F(1.834 - off) + F(1.3) * q
        k = F(0.045)
        h = np.clip(0.5 - 0.5 * (d - top) / k, 0, 1)
        return d + (top - d) * h + k * h * (1 - h)
    f.shape(lambda X, Y, Z: np.maximum(skin(X, Y, Z), F(1.477) - Y), lo, hi, 0.002)
    f.shape(lambda X, Y, Z: np.maximum(np.maximum(np.hypot(X, Y - F(yh)) - F(HUBLOT + 0.014), F(-0.158) - Z), Z + F(0.080)), (-0.14, yh - 0.14, -0.20), (0.14, yh + 0.14, -0.05), 0.012)
    for s in (-1, 1):
        f.shape(lambda X, Y, Z: np.maximum(np.maximum(np.hypot(Y - F(yh + 0.012), Z - F(0.012)) - F(0.049), F(s) * X - F(0.170)), F(0.10) - F(s) * X), (-0.2, yh - 0.08, -0.07), (0.2, yh + 0.10, 0.09), 0.012)
    f.path([(0.066 * math.sin(a), 1.831, AXE - 0.066 * math.cos(a)) for a in np.linspace(0, math.tau, 25)], [0.0115] * 25, 0.010, 40)
    plein = f.copy()      # pour y poser balanes et algues : la coque seule est trop mince
    f.shape(lambda X, Y, Z: skin(X, Y, Z, 0.011), lo, hi, 0.003, 'cut')
    f.shape(lambda X, Y, Z: np.maximum(np.hypot(X, Y - F(yh)) - F(HUBLOT), Z + F(0.040)), (-0.11, yh - 0.11, -0.2), (0.11, yh + 0.11, -0.03), 0.003, 'cut')

    def tole(p, n):   # deux tôles agrafées : bande rivetée autour, une autre dans le dos ; coups de marteau
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        out = L.step(-0.2, 0.2, (n * (p - np.array([0, 1.65, AXE], F))).sum(1) * 10)
        d = np.minimum(np.abs(y - 1.738) - 0.0115, np.where((z > 0) & (y < 1.74), x - 0.0125, 1))
        return (0.0030 * L.step(0.0012, -0.0012, d) + 0.0011 * L.fbm(p, 34, 2, 5)) * out
    f.push(tole, lo, hi, 0.04)
    spots = [(f.around(1.738, (k + 0.5) / 20 * math.tau, (0, AXE)), 0.0064, 0.0038) for k in range(20)]
    spots += [(f.back(0.0, y), 0.0064, 0.0038) for y in np.arange(1.530, 1.72, 0.030)]
    f.lumps([q for q in spots if q[0] is not None])
    return f, plein


def meduse(c, r, high):
    """Méduse luisante dans son bocal : la cloche, les filaments, l'eau sombre. c : centre du verre."""
    def paint(t):
        x, y = (t.P[:, 0] - F(c[0])) / F(r), (t.P[:, 1] - F(c[1])) / F(high / 2)
        n = L.pmap(lambda q: L.fbm(q, 60, 3, 5), t.P)
        e = np.hypot(x / 0.66, (y - 0.22) / 0.46)
        bell = L.step(1.02, 0.86, e) * L.step(0.18, 0.26, y + 0.05 * np.cos(x * 16))
        rim = np.exp(-(((e - 0.88) / 0.11) ** 2)) * L.step(0.18, 0.26, y)
        arms = np.zeros(len(t), F)
        for k, x0 in enumerate((-0.46, -0.28, -0.10, 0.08, 0.27, 0.45)):
            line = x0 * (1 - 0.25 * (0.25 - y)) + 0.075 * np.sin(6 * y + 1.7 * k)
            arms = np.maximum(arms, np.exp(-(((x - line) / (0.060 if k % 2 else 0.036)) ** 2)) * L.step(-0.92 + 0.22 * (k % 3), -0.35, y) * (y < 0.24))
        c_ = L.mix((8, 66, 62), (2, 24, 30), np.clip(np.abs(y) * 0.7 + 0.5 * np.abs(x) + 0.6 * n, 0, 1))
        c_ = L.mix(c_, (52, 156, 140), np.clip(0.85 * bell + 0.80 * arms, 0, 1))
        return L.mix(c_, (150, 222, 204), np.clip(0.85 * rim + 0.5 * bell * np.exp(-(((y - 0.44) / 0.12) ** 2)), 0, 1)), np.zeros(len(t), F)
    return paint


def lingot(bag, mat, at, n, side, size, high=0.026):
    """Lest de plomb coulé, à chanfreins, posé sur une sangle : une habits.coque (S, V en mètres)."""
    at, n, side = (np.asarray(q, float) for q in (at, n, side))
    up = np.cross(side, n)
    up = up if up[1] > 0 else -up
    G = np.zeros((4, 4, 3))
    for i, y in enumerate((0.5, 0.36, -0.36, -0.5)):
        for j, x in enumerate((-0.5, -0.36, 0.36, 0.5)):
            edge = i in (0, 3) or j in (0, 3)
            G[i, j] = at + side * x * size[0] + up * y * size[1] + n * (high * (0.62 if edge else 1.0))
    H.coque(bag, mat, G, high * 0.62, np.tile(n, (4, 4, 1)))


def ecrou(bag, mat, at, n, side, size=0.013):
    """Écrou à oreilles d'un vieux scaphandre."""
    at, n, side = (np.asarray(q, float) for q in (at, n, side))
    K.dome(bag, mat, at, n, size * 0.62, 1.0, 7, 1)
    L.tube(bag, mat, [at + side * size + n * size * 0.95, at + n * size * 0.55, at - side * size + n * size * 0.95], [size * 0.30, size * 0.24, size * 0.30], 4, n=3)


def deux():
    """Le plongeur de cloche : il descend piller les cales. Chaudron de cuivre en guise de casque, deux
    outres d'air dans le dos, des plombs partout, une méduse dans un bocal pour y voir."""
    fresh()
    regime(0.64)
    p = Perso('corps')
    rnd = random.Random(62)
    body = C.tronc(carrure=1.06, poitrine=1.08, taille=1.30, hanches=1.10, ventre=0.62, voute=0.20)
    _, suit = H.couche(B.jupe(body.copy(), 0.94, 0.590, (0.224, 0.200), (0.276, 0.254), 9, 0.012, 4, slit=0.18, jag=0.012), None, 0.012, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0080, 7, 6), mesh=False)
    B.haut_bas(p, suit, 'combinaison', 'cuir_combi', (1300, 1500), weight=sous(0.590, 0.235))
    # Collerette de cuivre : un dôme posé sur les épaules, sa bride et ses écrous à oreilles
    lo, hi = (-0.262, 1.215, -0.245), (0.262, 1.530, 0.245)
    base = H.reprise(suit, lo, hi, 0.0028, 0.004)
    base.ell((0, 1.392, AXE), (0.226, 0.122, 0.172), 0.035)
    base.shape(lambda X, Y, Z: np.maximum(np.maximum(np.hypot(X, Z - F(AXE)) - F(0.153), Y - F(1.504)), F(1.380) - Y), lo, hi, 0.030)
    edge = lambda x: 1.262 + 0.120 * L.step(0.095, 0.235, np.abs(np.asarray(x, float)))

    def inside(q):
        return np.minimum(q[:, 1] - edge(q[:, 0]).astype(F), 0.233 - np.abs(q[:, 0]) + 1.0 * np.maximum(1.420 - q[:, 1], 0))

    def flange(q, n):
        d = inside(q)
        h = 0.0066 * L.step(0.0245, 0.0215, d) * L.step(-0.001, 0.002, d)
        return h + 0.0009 * L.fbm(q, 30, 2, 5)
    shell, cor = H.couche(base, lambda q: inside(q) / 0.0035, 0.009, 'collerette', 'metal_cuivre', 2500, flange, lo=lo, hi=hi)
    p.put('torse', shell)
    top = H.union(suit, cor)
    bag = L.Kitbag()
    for k in range(14):
        a = (k + 0.5) / 14 * math.tau
        y = 1.29
        for _ in range(5):
            q = np.asarray(cor.around(y, a, (0, AXE)), float)
            y = float(edge(q[0])) + 0.0115
        if abs(q[0]) > 0.226:      # sous le bras : pas d'écrou
            continue
        n = cor.normal(q[None].astype(F), 0.02)[0].astype(float)
        ecrou(bag, 'metal_laiton', q, n, L.unit(np.cross(n, (0, 1.0, 0.0))), 0.0150)
    R.tourne(bag, 'metal_laiton', [(0.150, 1.512), (0.164, 1.511), (0.170, 1.503), (0.170, 1.488), (0.163, 1.480), (0.150, 1.470)], 34, (0, 0, AXE), 1, 1, 0.0)
    for k in range(12):   # goujons du collet
        a = (k + 0.5) / 12 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        K.dome(bag, 'metal_cuivre', w * 0.169 + (0, 1.4955, AXE), w, 0.0082, 0.8, 7, 1)
    # Harnais de cuir
    for s in (-1, 1):
        P = [np.asarray(suit.front(s * x, y), float) for x, y in ((0.132, 1.300), (0.134, 1.200), (0.140, 1.080), (0.136, 0.965))]
        K.strap(bag, 'cuir_sangle', suit, np.array(P), 0.034, 0.0065, lift=0.002, n=16, smooth=3)
        c = np.asarray(suit.front(s * 0.136, 1.165), float)
        n = suit.normal(c[None].astype(F), 0.02)[0].astype(float)
        K.buckle(bag, 'metal_laiton', c + n * 0.010, n, (0, 1.0, 0), 0.036, 0.046, 0.0048)
    # Le bocal à la méduse, pendu à la bride dans sa cage de cuivre
    r, high = 0.047, 0.122
    jar = np.asarray(suit.front(0.0, 1.135), float) + (0, 0, -r - 0.012)
    prof = [(r * 0.52, high / 2), (r * 0.86, high * 0.40), (r, high * 0.20), (r, -high * 0.30), (r * 0.80, -high * 0.47), (r * 0.40, -high / 2)]
    R.tourne(bag, 'lueur_meduse', prof, 16, jar, 1, 1, 0.0)
    R.tourne(bag, 'metal_cuivre', [(0.0, high / 2 + 0.030), (0.010, high / 2 + 0.029), (0.014, high / 2 + 0.018), (r * 0.66, high / 2 + 0.012), (r * 0.70, high / 2 - 0.006), (r * 0.52, high / 2 - 0.008)], 14, jar, 1, 1, 0.0)
    R.tourne(bag, 'metal_cuivre', [(r * 0.90, -high * 0.40), (r * 0.98, -high * 0.45), (r * 0.72, -high / 2 - 0.010), (0.0, -high / 2 - 0.012)], 14, jar, 1, 1, 0.0)
    for k in range(5):
        a = (k + 0.5) / 5 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(bag, 'metal_cuivre', [jar + w * r * u + (0, y, 0) for u, y in ((0.70, high / 2), (1.07, high * 0.28), (1.10, -high * 0.10), (0.96, -high * 0.44))], [0.0034] * 4, 4, n=6, caps=False)
    K.closed_tube(bag, 'metal_cuivre', [jar + (0.013 * math.sin(a), high / 2 + 0.040 + 0.013 * math.cos(a), 0) for a in np.arange(10) / 10 * math.tau], 0.0036, 5, (0, 0, 1.0))
    q = np.asarray(top.front(0.0, 1.285), float) + (0, 0, -0.012)
    L.tube(bag, 'metal_cuivre', [q, q + (0, -0.012, -0.022), jar + (0, high / 2 + 0.050, 0.0)], [0.0052, 0.0050, 0.0044], 5, n=6)
    # Deux outres d'air en peau de chèvre, leur tuyau annelé
    z0 = float(suit.back(0.0, 1.150)[2])
    g = L.Field(L.ticks(-0.215, 0.215, 0.0042 * STEP), L.ticks(0.935, 1.460, 0.0042 * STEP), L.ticks(z0 - 0.035, z0 + 0.190, 0.0042 * STEP))
    for s in (-1, 1):
        g.ell((s * 0.089, 1.180, z0 + 0.074), (0.082, 0.160, 0.078), 0.012, (0.05, 0, s * 0.07))
        g.path([(s * 0.080, 1.300, z0 + 0.068), (s * 0.064, 1.366, z0 + 0.058), (s * 0.052, 1.405, z0 + 0.050)], [0.046, 0.0190, 0.0300], 0.020, 10)
        for x, y in ((0.150, 0.985), (0.046, 0.968)):   # pattes nouées
            g.path([(s * (0.6 * x + 0.035), 1.060, z0 + 0.086), (s * x, y + 0.030, z0 + 0.094), (s * x * 1.05, y, z0 + 0.100)], [0.036, 0.0150, 0.0210], 0.018, 10)

    def peau(q, n):
        x, y = np.abs(q[:, 0]), q[:, 1]
        a = np.arctan2(q[:, 2] - z0 - 0.07, x - 0.08)
        knot = np.exp(-(((y - 1.355) / 0.040) ** 2)) + np.exp(-(((y - 1.030) / 0.034) ** 2)) * 0.8
        return 0.0045 * knot * np.sin(a * 9 + 2) + 0.0030 * L.fbm(q, 12, 3, 4)
    g.push(peau, None, None, 0.03)
    p.put('torse', g.object('outres', 'cuir_outre', 1300, keep_largest=False))
    both = H.union(suit, g)
    for s in (-1, 1):
        for q, r_ in (((s * 0.064, 1.366, z0 + 0.058), 0.0205), ((s * 0.150, 1.015, z0 + 0.094), 0.0170), ((s * 0.046, 0.998, z0 + 0.094), 0.0170)):
            for k in range(2):
                K.closed_tube(bag, 'corde', [np.array(q) + (r_ * math.sin(a), 0.007 * (k - 0.5), r_ * math.cos(a)) for a in np.arange(9) / 9 * math.tau], 0.0046, 4, (0, 1.0, 0))
    for y in (1.255, 1.105):   # sangles qui les tiennent
        P = [H._around(both, y, math.pi + a, (0, z0 - 0.02), 0.002) for a in np.linspace(-1.34, 1.34, 22)]
        K.strap(bag, 'cuir_sangle', both, np.array(P), 0.034, 0.0065, lift=0.002, n=30, smooth=3)
    regime(1.0)
    for s in (-1, 1):   # tuyau : de l'outre au flanc de la collerette, par-dessus l'épaule
        q = np.asarray(cor.around(1.372, s * 0.74, (0, AXE)), float)
        n_ = cor.normal(q[None].astype(F), 0.02)[0].astype(float)
        P = [(s * 0.054, 1.415, z0 + 0.046), (s * 0.072, 1.500, z0 + 0.020), (s * 0.150, 1.535, 0.110), (s * 0.200, 1.505, 0.005), q + n_ * 0.058 + (s * 0.020, 0.062, 0), q + n_ * 0.034, q - n_ * 0.004]
        n = 46
        L.tube(bag, 'cuir_tuyau', P, [0.0172 if k % 2 else 0.0132 for k in range(n)], 7, n=n)
        e, d = np.array(P[-1]), L.unit(np.array(P[-1]) - np.array(P[-2]))
        L.tube(bag, 'metal_laiton', [e - d * 0.034, e - d * 0.030, e - d * 0.012, e - d * 0.006, e + d * 0.004], [0.0150, 0.0205, 0.0205, 0.0280, 0.0290], 10, n=8)
    regime(0.64)
    S.balanes(bag, cor, np.asarray(cor.around(1.400, -0.95, (0, AXE)), float), 0.036, 12, 0.0135, 5, 7)
    K.starfish(bag, 'etoile', cor, np.asarray(cor.around(1.350, 0.62, (0, AXE)), float), 0.034, 3)
    S.algue(bag, top, np.asarray(cor.around(1.345, -0.80, (0, AXE)), float), 0.15, 4, 0.026, 7, 0.030)
    p.bag('torse', bag, 46)
    # Hanches : ceinture de plombs, lanières lestées, filet à butin
    low = L.Kitbag()
    belt = B.ceinture(p, suit, 0.948, 0.056, boucle=(0.062, 0.060), bag=low, lift=0.004, metal='metal_laiton')
    pick = lambda a: int(np.argmin(np.abs(np.angle(np.exp(1j * (np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a))))))
    for a in (0.46, 0.88, -0.46, -0.88, -1.86, 1.86, 2.44, -2.44, math.pi):
        k = pick(a)
        lingot(low, 'metal_lest', belt[0][k] + belt[1][k] * 0.004, belt[1][k], L.unit(np.cross(belt[1][k], (0, 1.0, 0))), (0.066, 0.078), 0.027)
    for k, a in enumerate((0.20, 0.62, 1.05, 1.50, 1.98, 2.50, math.pi, -2.50, -1.98, -1.50, -1.05, -0.62, -0.20)):
        end = 0.640 + 0.016 * math.sin(k * 2.1)
        G, N = H.pan(low, 'cuir_lame', suit, a, 0.918, end, 0.062, 0.012, 0.034, 6, 3, 0.0065, 0.003, 1.0, 0.0, 20 + k)
        for y in (0.012, 0.030):
            K.dome(low, 'metal_laiton', G[0, 1] - (0, y + 0.012, 0) + N[0, 1] * 0.002, N[1, 1], 0.0066, 0.6, 7, 1)
        d = L.unit(G[-1, 1] - G[-2, 1])
        lingot(low, 'metal_plomb', G[-1, 1] - d * 0.016 + N[-1, 1] * 0.0005, N[-1, 1], L.unit(G[-1, 2] - G[-1, 0]), (0.070, 0.044), 0.013)
    a = -1.10   # filet à butin : pièces, coupe d'or, chandelier
    w = np.array([math.sin(a), 0, -math.cos(a)])
    side = np.cross(w, (0, 1.0, 0))
    at = np.asarray(suit.around(0.760, a), float) * (1, 0, 1) + (0, 0.752, 0) + w * 0.078
    K.ball(low, 'or_pieces', at - (0, 0.026, 0), 0.056, rows=7, sides=11, squash=0.92)
    turned = L.aim(L.unit(side * 0.45 + np.array([0, 1.0, 0])), (0, 0, 1.0))
    cup = L.Kitbag()
    R.tourne(cup, 'or_coupe', [(0.034, 0.062), (0.037, 0.050), (0.034, 0.026), (0.018, 0.008), (0.0070, 0.000), (0.0100, -0.012), (0.0070, -0.026), (0.026, -0.044), (0.027, -0.050), (0.0, -0.052)], 12, (0, 0, 0), 1, 1, 0.0035)
    H.fusionne(low, cup, at + (0, 0.066, 0) + side * 0.020, turned)
    L.tube(low, 'or_coupe', [at + side * -0.030 + (0, 0.000, 0), at - side * 0.044 + (0, 0.080, 0) + w * 0.010, at - side * 0.050 + (0, 0.118, 0) + w * 0.012], [0.0075, 0.0070, 0.0150], 7, n=6)
    cols = 9

    def sac(u, v):
        b = v * (cols - 0.5) / cols * math.tau
        r_ = np.interp(u, [0, 0.12, 0.45, 0.80, 1.0], [0.012, 0.034, 0.066, 0.052, 0.008]) + 0.004 * math.sin(3 * b + 9 * u)
        return at + (0, 0.150 - 0.248 * u, 0) + (side * math.cos(b) + w * math.sin(b)) * r_
    S.filet(low, 'corde_filet', S.losanges(sac, 9, cols), 0.0024)
    K.rope(low, 'corde', [at + (0, 0.148, 0), at + (0, 0.176, 0) - w * 0.030, np.asarray(suit.around(0.955, a), float) + w * 0.020], 0.0058, 7, sides=4)
    p.bag('bassin', low, 46)
    # Bras : manches de cuir ciré, liens aux coudes, manchettes de cuivre
    arm = B.manche(p, gros=1.08, ampleur=0.017, amp=0.012, mat='cuir_combi', room=0.06, tris=760)
    b = L.Kitbag()
    K.coil(b, 'corde', arm, -0.118, -0.140, 3, 0.0052, sides=4)
    p.bag('bras_d', b, 46)
    fore = B.avant_manche(p, gros=1.05, ampleur=0.016, amp=0.011, mat='cuir_combi', room=0.05, tris=560)
    b = L.Kitbag()
    R.canon(b, 'metal_cuivre', fore, (-0.116, -0.138, -0.168, -0.194), 0.0065, 'metal_cuivre', 0.0052, flare=0.004)
    for k in range(6):
        a = k / 6 * math.tau
        q = np.asarray(H._around(fore, -0.156, a, (0, -0.012), 0.014), float)
        K.dome(b, 'metal_laiton', q, L.unit((q - np.array([0, q[1], -0.012]))), 0.0062, 0.8, 6, 1)
    p.bag('avant_bras_d', b, 46)
    B.main(p, gros=1.07, gant=None, tris=1150)
    thigh, shin, foot = B.jambes(p, 1.06, 'cuir_combi', haut=-0.175, revers=0.0, sangles=2, metal='metal_laiton', ampleur=0.018, amp=0.012, semelle='metal_plomb', tris=(700, 760, 700))
    b = L.Kitbag()
    H.fut(b, 'metal_plomb', foot, (-0.384, -0.394, -0.4115), 24, 0.0070, (0.0, -0.045), 0.006, 0.0)   # semelle de plomb
    p.bag('pied_d', b, 46)
    cap, _ = H.couche(foot, lambda q: np.minimum(-q[:, 2] - 0.118 - 0.35 * np.maximum(q[:, 1] + 0.372, 0), q[:, 1] + 0.402) / 0.003, 0.0055, 'bout_cuivre', 'metal_cuivre', 330, lambda q, n: 0.0024 * L.step(0.010, 0.006, -q[:, 2] - 0.118 - 0.35 * np.maximum(q[:, 1] + 0.372, 0)))
    p.put('pied_d', cap)
    # Tête : bonnet de laine, trogne bouffie, moustache de morse ; le chaudron par-dessus
    v = V.Visage(largeur=1.12, longueur=0.97, machoire=1.16, menton=0.98, pommettes=1.02, joues=0.60, nez=1.10, nez_large=1.38, bosse=0.10, arcade=0.95, rides=0.75, froncement=0.10, oeil=1.10, ouvert=0.56, tombe=0.02, levres=1.06, sourire=0.55, oreilles=0.3, cou=1.2, poches=1.0, gras=0.7)
    p.put('tete', v.skin(tris=3600))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.moustache(v, thick=0.0150, wide=0.0125, droop=0.024, reach=0.044, tris=420, seed=5)[0])
    p.put('tete', R.coiffe(v, 'bonnet', 'laine_bonnet', 0.009, wide=0.056, tall=0.060, middle=-0.016, tris=900)[0])
    yh = float(v.at(0, -0.018, 0.0)[1])
    helm, plein = chaudron(yh)
    p.put('tete', helm.object('casque', 'metal_chaudron', 2700))
    b = L.Kitbag()
    regime(1.0)
    S.hublot(b, (0, yh, -0.155), (0, 0, -1.0), HUBLOT + 0.0075, 'metal_laiton', None, 12, False, 0.0092)
    for s in (-1, 1):
        S.hublot(b, (s * 0.169, yh + 0.012, 0.012), (s, 0, 0.0), 0.040, 'metal_laiton', 'lueur_algue', 6, True, 0.0085, 0.30)
    # La porte vitrée du hublot, ouverte sur sa charnière
    hinge, th = np.array([-(HUBLOT + 0.021), yh, -0.152]), math.radians(156)
    d, n = np.array([math.cos(th), 0, -math.sin(th)]), np.array([-math.sin(th), 0, -math.cos(th)])
    c = hinge + d * (HUBLOT + 0.020)
    S.hublot(b, c, n, HUBLOT + 0.004, 'metal_laiton', 'verre_hublot', 8, True, 0.0092, 0.16)
    K.dome(b, 'verre_hublot', c - n * 0.001, -n, HUBLOT, 0.05, 18, 2, 0.0, 1.0)
    for e in (np.array([0, 1.0, 0]), d):   # la croix, côté dedans
        L.tube(b, 'metal_laiton', [c - n * 0.008 - e * HUBLOT, c - n * 0.010, c - n * 0.008 + e * HUBLOT], [0.0042] * 3, 5, n=3, caps=False)
    L.tube(b, 'metal_laiton', [hinge + (0, -0.034, 0), hinge + (0, 0.034, 0)], [0.0074, 0.0074], 7, n=2)
    for y in (-0.020, 0.020):
        L.tube(b, 'metal_laiton', [hinge + (0.014, y, 0.004), hinge + (0, y, -0.002), hinge + d * 0.022 + (0, y, 0)], [0.0062] * 3, 5, n=4)
    X.anneau(b, 'metal_laiton', c + d * (HUBLOT + 0.018), 0.0110, 0.0036, n, 9, 5)
    # L'anneau de levage et le bout de corde coupé qui y pend encore
    K.dome(b, 'metal_laiton', (0, 1.828, AXE), (0, 1.0, 0), 0.0270, 0.70, 12, 2)
    X.anneau(b, 'metal_laiton', (0, 1.882, AXE), 0.0270, 0.0068, (1.0, 0, 0), 18, 7)
    for k in range(3):
        K.closed_tube(b, 'corde_levage', [np.array([0.013 * math.sin(a), 1.9085 + 0.0095 * math.cos(a), AXE + 0.009 * (k - 1)]) for a in np.arange(9) / 9 * math.tau], 0.0066, 5, (0, 0, 1.0))
    line = [(0, 1.898, 0.012), (0.004, 1.888, 0.060), (0.010, 1.850, 0.120), (0.022, 1.790, 0.166), (0.034, 1.700, 0.188), (0.030, 1.600, 0.196), (0.036, 1.545, 0.204)]
    K.rope(b, 'corde_levage', line, 0.0098, 34, sides=6)
    for k in range(5):   # brins effilochés
        a = k / 5 * math.tau
        L.tube(b, 'corde_levage', [np.array(line[-1]) + (0, 0.008, 0), np.array(line[-1]) + (0.012 * math.sin(a), -0.022, 0.010 * math.cos(a)), np.array(line[-1]) + (0.022 * math.sin(a), -0.046 - 0.006 * (k % 2), 0.016 * math.cos(a))], [0.0052, 0.0040, 0.0012], 4, n=4)
    regime(0.64)
    # Ce que la mer y a laissé
    S.balanes(b, plein, (0.098, 1.755, -0.082), 0.040, 15, 0.0150, 3, 7)
    S.balanes(b, plein, (-0.105, 1.690, 0.095), 0.036, 11, 0.0140, 4, 7)
    S.algue(b, plein, (0.105, 1.752, 0.060), 0.24, 5, 0.030, 5, 0.040)
    S.algue(b, plein, (-0.100, 1.770, -0.030), 0.13, 3, 0.024, 8, 0.030)
    p.bag('tete', b, 46)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.030) | (q[:, 1] > 1.735))
    p.cache('bonnet', lambda q: q[:, 2] > 0.060)
    # --- Peinture

    def combinaison(t):
        c, h = E.cuir((13, 27, 28), (46, 70, 65), seed=4, edge=(104, 122, 108))(t)
        n = L.pmap(lambda q: L.fbm(q, 6, 3, 9), t.P)
        c = c * np.clip(1.0 + 0.45 * n, 0.65, 1.35)[:, None]
        tall = np.abs(t.P[:, 1]).max() > 0.6      # tronc et jupe seulement : coutures du milieu et des flancs
        if tall:
            a = np.arctan2(t.P[:, 0], -t.P[:, 2])
            r_ = np.hypot(t.P[:, 0], t.P[:, 2])
            d = np.minimum(np.minimum(np.abs(t.P[:, 0]), np.abs(np.abs(a) - 0.92) * r_), np.abs(t.P[:, 1] - 1.075 + 0.012 * np.cos(2 * a)))
            along_ = np.where(np.abs(t.P[:, 1] - 1.075 + 0.012 * np.cos(2 * a)) <= d + 1e-6, a * 0.19, t.P[:, 1])
            ridge = np.exp(-((d / 0.0032) ** 2))
            c = c * (1 - 0.42 * np.exp(-(((d - 0.0050) / 0.0018) ** 2)))[:, None]
            dash = np.exp(-(((d - 0.0085) / 0.0014) ** 2)) * L.step(0.25, 0.38, (along_ / 0.0125) % 1) * L.step(0.95, 0.82, (along_ / 0.0125) % 1)
            c = L.mix(c, (168, 154, 118), dash * 0.80 * t.fine(0.003))
            c, h = S.sel(t, c, (0.700, 0.985), 0.03, 4, 0.42), h + 0.0014 * ridge
            c, h = E.pieces_cousues(t, c, h, [((0.120, 1.02, -0.20), 0.044, 0.25, (74, 52, 36)), ((-0.16, 0.99, -0.16), 0.036, -0.4, (62, 66, 50)), ((0.02, 1.02, 0.2), 0.052, 0.1, (74, 52, 36))], 5)
        wet = L.step(0.62, 0.90, t.O) * np.clip(t.N[:, 1], 0, 1)
        return c * (1 + 0.20 * wet)[:, None], h

    def casque(t):   # le cul du chaudron a longtemps été au feu ; le dedans reste noir
        c, h = S.cuivre(3, 0.42, 0.75)(t)
        n = L.pmap(lambda q: L.fbm(q, 16, 4, 6), t.P)
        soot = L.step(1.752, 1.842, t.P[:, 1] + 0.045 * n)
        c = L.mix(c, L.mix((17, 14, 13), (44, 38, 35), np.clip(0.5 + 0.9 * n, 0, 1)), soot * 0.88)
        d = (t.N * (t.P - np.array([0, 1.655, AXE], F))).sum(1)
        c = S.sel(t, c, 1.560, 0.02, 3, 0.30)
        return L.mix(c, (12, 11, 12), L.step(0.004, -0.010, d) * 0.92), h

    def verre(t):
        n = L.pmap(lambda q: L.fbm(q, 22, 3, 4), t.P)
        x, y = t.P[:, 2] * 0.7 + t.P[:, 0] * 0.7, t.P[:, 1]
        shine = np.exp(-(((x * 0.6 + (y - yh) + 0.095 + 0.004 * n) / 0.013) ** 2)) + 0.6 * np.exp(-(((x * 0.6 + (y - yh) + 0.060 + 0.004 * n) / 0.005) ** 2))
        c = L.mix((14, 34, 36), (54, 92, 88), np.clip(0.4 + 1.2 * n, 0, 1))
        return L.mix(c, (176, 206, 200), np.clip(shine, 0, 1) * 0.75), np.zeros(len(t), F)

    def algues_luisantes(t):
        n = L.pmap(lambda q: L.fbm(q, 90, 3, 3), t.P)
        w_ = L.pmap(lambda q: L.ridges(q, 55, 2, 6), t.P)
        return L.mix((6, 66, 58), (54, 190, 150), np.clip(L.step(0.45, 0.92, w_) + 0.7 * n, 0, 1)), np.zeros(len(t), F)

    def pieces(t):   # tas de monnaie : des disques qui se chevauchent
        d1, d2, who = L.pmap(lambda q: np.stack(L.cells(q, (70, 105, 70), 4), 1), t.P).T
        ring = np.exp(-(((d1 - 0.42) / 0.07) ** 2))
        c = L.mix((92, 60, 20), (206, 158, 64), np.clip(1.15 - d1 * 1.4 + 0.35 * (who - 0.5), 0, 1))
        return L.mix(L.mix(c, (236, 200, 116), ring * 0.7), (36, 22, 10), L.step(0.10, 0.0, d2 - d1) * 0.85), 0.0018 * (1 - d1)

    def outre(t):
        c, h = E.cuir((58, 40, 26), (134, 102, 68), seed=7)(t)
        n = L.pmap(lambda q: L.fbm(q, 7, 4, 8), t.P)
        hair = L.pmap(lambda q: L.fbm(q * F([1, 0.12, 1]), 220, 2, 3), t.P)
        c = L.mix(c, L.mix((40, 28, 20), (92, 68, 46), np.clip(0.5 + hair, 0, 1)), L.step(0.02, 0.22, n) * 0.85)
        x = np.abs(np.abs(t.P[:, 0]) - 0.090)
        seam = np.exp(-((x / 0.0024) ** 2)) * (t.P[:, 2] > z0 + 0.09)
        return L.mix(c, (24, 17, 13), seam * 0.8), h + 0.0008 * hair

    def tuyau(t):
        c, h = E.cuir((26, 20, 17), (74, 56, 42), seed=8)(t)
        return c * (0.72 + 0.40 * L.step(0.0135, 0.0170, 0.0152 + 0.0020 * np.sin(t.S / 0.0117 * math.pi)))[:, None], h
    brass = lambda t: E.laiton(t, (74, 50, 24), (194, 146, 76), seed=5, verdigris=0.45)
    gold = lambda t: E.laiton(t, (104, 68, 22), (226, 176, 82), seed=3, verdigris=0.05, polish=0.9)
    S.coquillages(p)
    p.paint(cuir_combi=combinaison, metal_cuivre=S.cuivre(5, 0.40, 0.75), metal_chaudron=casque, metal_laiton=brass, cuir_sangle=E.cuir((32, 23, 18), (86, 62, 44), width=0.034), cuir_ceinture=E.cuir((30, 22, 18), (80, 58, 42), width=0.056, seed=3), cuir_lame=E.cuir((36, 26, 20), (92, 66, 47), seed=6, width=0.060), cuir_tuyau=tuyau,
            cuir_outre=outre, corde=lambda t: M.cord(t, (76, 62, 42), (150, 128, 92), 0.0050), corde_levage=lambda t: M.cord(t, (70, 58, 40), (146, 124, 90), 0.0098), corde_filet=lambda t: M.cord(t, (62, 54, 40), (132, 118, 90), 0.0026), or_pieces=pieces, or_coupe=gold, metal_plomb=plomb(6),
            metal_lest=plaque([('XX', 1.0)], (0.066, 0.078), (40, 41, 46), (112, 114, 122), 5, frame=0.0060), lueur_meduse=meduse(jar, r, high), lueur_algue=algues_luisantes, verre_hublot=verre,
            laine_bonnet=lambda t: E.drap(t, (16, 34, 35), (58, 98, 92), 6, weave=0.0050, nap=1.6, dirt=0.3, worn=0.4), main_nue=V.main_nue('rose', 5, dirt=0.7), poil_barbe=E.lisse(E.poil((60, 40, 24), (126, 88, 52), (178, 140, 92), seed=3)),
            cuir_botte=B.cuir_botte((30, 24, 21), (78, 60, 46)))
    p.tile()
    B.peindre_tete(p, v, 'rose', (104, 146, 150), 0.9, seed=4, brow=(110, 78, 46), brow_thick=1.3, dirt=0.30, ruddy=1.7, stubble=0.7, stubble_color=(120, 92, 66))
    return p, couteau_plongeur(), None


def couteau_plongeur():
    """Couteau de scaphandrier : lame large, dos en scie pour les cordages, garde de cuivre, balanes."""
    regime(1.0)
    w = Perso('arme')
    teeth = lambda y: 1.0 - 0.10 * (y - 0.085) / 0.465
    w.put('arme', R.lame_epee('lame', 'metal_lame', 0.039, 0.085, 0.550, tip=0.115, thick=0.0105, fuller=0.40, tris=600, edge=teeth))
    b = L.Kitbag()
    for k in range(9):   # dents de scie rapportées le long du dos
        y = 0.150 + 0.027 * k
        x = -0.039 * teeth(y)
        b.add('metal_lame', np.array([(x + 0.004, y - 0.0125, 0.0022), (x + 0.004, y + 0.0125, 0.0022), (x + 0.004, y + 0.0125, -0.0022), (x + 0.004, y - 0.0125, -0.0022), (x - 0.0125, y + 0.0060, 0.0)], float), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [(0.0, 0.0), (0.02, 0.0), (0.01, 0.01)] * 4)
    R.poignee(b, 'corde_manche', -0.150, 0.066, 0.0165, 12, 9, 0.0022)
    L.tube(b, 'metal_cuivre', [(-0.074, 0.092, 0), (-0.040, 0.076, 0), (0, 0.072, 0), (0.040, 0.076, 0), (0.074, 0.092, 0)], [0.0125, 0.0118, 0.0160, 0.0118, 0.0125], 8, n=11, flat=0.85, up=(0, 0, 1.0))
    for s in (-1, 1):
        K.ball(b, 'metal_cuivre', (s * 0.078, 0.095, 0), 0.0165, rows=6, sides=9)
    R.tourne(b, 'metal_cuivre', [(0.0, -0.134), (0.0175, -0.136), (0.0215, -0.146), (0.0260, -0.160), (0.0245, -0.174), (0.0150, -0.184), (0.0, -0.187)], 12, (0, 0, 0), 1, 1, 0.0)
    X.anneau(b, 'metal_cuivre', (0, -0.202, 0), 0.0155, 0.0038, (0, 0, 1.0), 11, 5)
    rnd = random.Random(5)
    for k in range(9):   # balanes à la naissance de la lame
        x, y, s = rnd.uniform(-0.030, 0.022), 0.104 + 0.085 * rnd.random() ** 1.6, 1 if k % 2 else -1
        K.barnacle(b, 'balane', (x, y, s * 0.0085), (0, 0, s), rnd.uniform(0.0085, 0.0125), k)
    w.bag('arme', b, 42)
    S.coquillages(w)
    w.paint(metal_lame=lambda t: E.fil(t, (34, 40, 44), (150, 160, 164), seed=4, long=0.465, notch=0.8, rust=0.22, fuller=0.40), metal_cuivre=S.cuivre(4, 0.45, 0.8), corde_manche=lambda t: M.cord(t, (30, 44, 42), (96, 118, 106), 0.0060))
    return w


# --- 16.3 : la chasseuse de requins -----------------------------------------------------------

GUEULE = ([1.400, 1.430, 1.460, 1.520, 1.600, 1.660, 1.725, 1.768, 1.815, 1.870], [-0.205, -0.150, -0.112, -0.052, -0.006, 0.000, -0.060, -0.155, -0.290, -0.420])   # bord de la gueule : hauteurs, profondeurs


def bezier(a, b, c, u):
    a, b, c, u = np.asarray(a, float), np.asarray(b, float), np.asarray(c, float), np.asarray(u, float)[:, None]
    return a * (1 - u) ** 2 + 2 * b * u * (1 - u) + c * u ** 2


def aileron(bag, mat, avant, arriere, pointe, dessus, thick=0.016, rows=8):
    """Nageoire de requin : avant et arriere, (racine, poignée) des deux bords qui se rejoignent à la
    pointe ; dessus : direction de l'épaisseur."""
    u = np.linspace(0, 1, rows) ** 0.9
    A, Z = bezier(*avant, pointe, u), bezier(*arriere, pointe, u)
    n = L.unit(np.asarray(dessus, float))
    v, e = np.array([0, 0.10, 0.36, 0.74, 1.0, 0.74, 0.36, 0.10]), np.array([0, 0.62, 1.0, 0.46, 0, -0.46, -1.0, -0.62])
    P = np.array([[a + (z - a) * q + n * h * thick * (1 - 0.80 * k) for q, h in zip(v, e)] for a, z, k in zip(A, Z, u)])
    long = float(np.linalg.norm(np.diff(A, axis=0), axis=1).sum())
    bag.grid(mat, P, u * long, np.linspace(0, 2 * float(np.linalg.norm(Z[0] - A[0])), 9), closed=True, caps=True)


def tete_requin():
    """Capuche taillée dans une tête de requin : son museau fait visière, sa gueule encadre le visage."""
    f = L.Field(L.ticks(-0.205, 0.205, 0.0030 * STEP), L.ticks(1.392, 1.930, 0.0030 * STEP), L.ticks(-0.345, 0.225, 0.0030 * STEP))
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.path([(0, 1.500, 0.050), (0, 1.600, 0.040), (0, 1.685, 0.012), (0, 1.752, -0.055)], [0.124, 0.130, 0.129, 0.119], 0.03, 16)
    f.path([(0, 1.752, -0.050), (0, 1.797, -0.140), (0, 1.832, -0.225), (0, 1.850, -0.285)], [0.121, 0.098, 0.062, 0.028], 0.04, 16, flat=((0, 1.0, 0.40), 0.74))
    f.ell((0, 1.462, 0.036), (0.166, 0.062, 0.124), 0.04)
    f.ell((0, 1.436, -0.048), (0.134, 0.046, 0.122), 0.03)                                       # mâchoire du bas : un col
    f.path([(0.066, 1.812, -0.160), (0.108, 1.792, -0.090), (0.122, 1.748, -0.010)], [0.010, 0.0165, 0.012], 0.022, 14, both=True)   # arcades
    f.ell((0.120, 1.762, -0.088), (0.022, 0.019, 0.024), 0.006, None, 'cut', both=True)          # orbites
    f.path([(0, 1.392, 0.0), (0, 1.500, 0.002), (0, 1.640, -0.004), (0, 1.672, -0.010)], [0.090, 0.092, 0.107, 0.104], 0.01, 16, 'cut')
    f.shape(lambda X, Y, Z: (Z - np.interp(Y, *GUEULE).astype(F)) * F(0.62), lo, hi, 0.006, 'cut')
    for k in range(5):   # ouïes
        z = 0.004 + 0.024 * k
        line = [(0.16, 1.590, z + 0.006), (0.17, 1.548, z - 0.004), (0.17, 1.505 + 0.004 * k, z + 0.004)]
        P = [f.cast((0.30, y, q), (-1.0, 0, 0)) for _, y, q in line]
        if all(q is not None for q in P):
            f.stroke(P, 0.0052, 0.0085, 0.0026, 0.55, 14, both=True)
    f.stroke([(0.030, 1.822, -0.262), (0.045, 1.812, -0.250), (0.052, 1.806, -0.232)], 0.005, 0.006, 0.0015, 0.6, 10, both=True)     # narines

    def cuir_epais(p, n):   # la peau séchée se plisse au cou et sur les arcades
        return 0.0022 * L.fbm(p, 16, 3, 4) + 0.0016 * np.sin(p[:, 1] * 210 + 6 * L.fbm(p, 6, 2, 8)) * L.step(1.62, 1.52, p[:, 1]) * L.step(-0.02, 0.05, p[:, 2])
    f.push(cuir_epais, lo, hi, 0.03)
    return f


def dents_requin(bag, f, gum='gencive', mat='dent_requin'):
    """Les dents de la capuche : deux rangs en haut sous le museau, un rang sur le col."""
    zs, ys = np.array(GUEULE[1]), np.array(GUEULE[0])
    up, down = slice(5, None), slice(0, 5)

    def arc(front, side, count, back):   # demi-tour vu de dessus : (x, z) d'un coin de la gueule à l'autre
        q = np.linspace(-1, 1, count)
        a = np.sign(q) * np.abs(q) ** 0.92 * math.pi / 2
        return np.stack([side * np.sin(a) * (0.80 + 0.20 * np.abs(np.sin(a))), back + (front - back) * np.cos(a) ** 0.85], 1)
    for part, front, side, back, count, s, size in ((up, -0.226, 0.110, -0.008, 15, -1, 0.046), (up, -0.206, 0.099, -0.012, 12, -1, 0.030), (down, -0.152, 0.106, -0.030, 13, 1, 0.042)):
        XZ = arc(front, side, count, back)
        order = np.argsort(zs[part])
        Y = np.interp(XZ[:, 1], zs[part][order], ys[part][order])
        P = np.stack([XZ[:, 0], Y, XZ[:, 1]], 1)
        if size > 0.040:
            L.tube(bag, gum, P + (0, -s * 0.0065, 0), [0.0080] * len(P), 6, n=22, up=(0, 1.0, 0))
        for k, q in enumerate(P):
            e = abs(2 * k / (count - 1) - 1)
            face = L.unit(np.array([q[0] * 6.0, 0.0, -1.0 + 0.7 * e]))
            S.dent(bag, mat, q + (0, -s * 0.004, 0), np.array([-q[0] * 1.2, s * 1.0, 0.10 - 0.10 * e]), face, size * (1 - 0.42 * e ** 2) * (1.0 if k % 3 else 0.88), 0.74)


def conque(bag, at, turned, size=0.080, shell='lueur_conque', rows=17, cols=20):
    """Grande conque pendue la pointe en bas : spire en haut, épaule à pointes, lèvre évasée vers -z
    d'où sort la lumière. at : le centre. À peindre avec nacre(at, turned, size)."""
    ys = np.linspace(1.0, -1.0, rows)
    P = np.zeros((rows, cols, 3))
    for i, y in enumerate(ys):
        r = float(np.interp(y, [-1.0, -0.86, -0.55, -0.20, 0.12, 0.28, 0.42, 0.62, 0.82, 1.0], [0.055, 0.090, 0.250, 0.430, 0.560, 0.530, 0.360, 0.220, 0.105, 0.012]))
        for j in range(cols):
            a = j / cols * math.tau                                                   # 0 : la lèvre, vers -z
            q = math.atan2(math.sin(a - 0.15), math.cos(a - 0.15))
            whorl = 0.055 * math.cos(math.tau * y * 3.2 - a) * (y > 0.20)
            knob = 0.150 * max(0.0, math.cos(3.5 * a)) ** 3 * math.exp(-((y - 0.17) / 0.075) ** 2) * (abs(q) > 0.55)
            lip = 0.300 * math.exp(-((q - 0.30) / 0.30) ** 2) * math.exp(-((y + 0.26) / 0.42) ** 4)
            k = r * (1 + whorl) + knob + lip
            P[i, j] = (k * math.sin(a), y, -k * math.cos(a))
    P = np.asarray(at, float) + (P * size) @ np.asarray(turned, float).T
    bag.grid(shell, P, (1 - ys) * size, np.linspace(0, math.tau * 0.45 * size, cols + 1), closed=True, caps=True)


def nacre(at, turned, size):
    """Peinture de conque() : la fente rose et or, la coquille éclairée du dedans, bandes brunes."""
    def paint(t):
        q = (t.P - np.asarray(at, F)) @ np.asarray(turned, F) / F(size)
        a, y = np.arctan2(q[:, 0], -q[:, 2]), q[:, 1]
        n = L.pmap(lambda k: L.fbm(k, 5, 3, 4), q)
        slit = np.exp(-(((a + 0.10 + 0.10 * y) / (0.20 + 0.10 * np.clip(-y, 0, 1))) ** 2)) * L.step(0.24, 0.10, y) * L.step(-0.92, -0.70, y)
        lip = np.exp(-(((a - 0.36) / 0.24) ** 2)) * L.step(0.26, 0.10, y) * L.step(-0.80, -0.60, y)
        band = L.step(0.15, 0.55, np.sin(a * 5 + y * 9 + 5 * n))
        c = L.mix((96, 50, 34), (40, 20, 16), np.clip(0.30 + 0.45 * band + 0.6 * n + 0.35 * np.clip(y, 0, 1), 0, 1))
        c = L.mix(c, (176, 70, 48), np.clip(lip * 1.1, 0, 1))
        return L.mix(L.mix(c, (226, 112, 40), np.clip(slit * 1.5, 0, 1)), (255, 206, 120), np.clip(slit * 1.8 - 1.0, 0, 1)), np.zeros(len(t), F)
    return paint


def harpon(bag, foot, tip, up, r=0.0105, wood='bois_hampe', iron='metal_harpon', head=0.135, wide=0.030, shank=0.16):
    """Harpon : hampe de bois, tige de fer, tête à deux barbelures. up : normale au plat de la tête."""
    a, b = np.asarray(foot, float), np.asarray(tip, float)
    d = L.unit(b - a)
    n = L.unit(np.asarray(up, float) - d * (np.asarray(up, float) @ d))
    w = np.cross(d, n)
    neck, sock = b - d * head, b - d * (head + shank)
    L.tube(bag, wood, [a, (a + sock) / 2 + n * r * 0.3, sock + d * 0.01], [r * 0.92, r * 1.05, r], 7, n=7)
    L.tube(bag, iron, [sock - d * 0.030, sock, sock + d * 0.022, neck + d * head * 0.30], [r * 1.22, r * 1.28, r * 0.74, r * 0.62], 6, n=7)
    G = [(0.0, 0.0, 0.0), (0.02, 0.24, 0.0), (0.0, 0.62, 0.34)]   # (recul, avancée, part de largeur)
    edge = [(-0.16, 1.0), (0.10, 0.50), (0.30, 0.62), (0.70, 0.34), (1.0, 0.012)]
    rows = []
    for t, k in edge:
        c = neck + d * head * t
        rows.append([c + w * wide * k, c + n * r * 0.62 * (1 - 0.8 * max(t, 0)), c - w * wide * k, c - n * r * 0.62 * (1 - 0.8 * max(t, 0))])
    P = np.array(rows)
    P[0, 1] = neck + d * head * 0.16 + n * r * 0.5   # le creux entre les barbelures
    P[0, 3] = neck + d * head * 0.16 - n * r * 0.5
    bag.grid(iron, P, np.array([q[0] for q in edge]) * head, np.linspace(0, wide * 4, 5), closed=True, caps=False)


def ivoire(t):
    """Dents de marine.dent : S de la racine (0) à la pointe (1)."""
    n = L.gnoise(t.P * F(90), 5)
    return L.mix((112, 92, 64), (212, 205, 184), np.clip(L.step(0.0, 0.42, t.S) + 0.16 * n, 0, 1)), np.zeros(len(t), F)


def requin(ventre=None, seed=3, dark=((17, 21, 22), (60, 67, 67)), pale=((72, 70, 62), (126, 121, 108)), bars=None):
    """Peau de requin : dos ardoise, ventre pâle (ventre(points, normales), 0 à 1), grain de râpe,
    vieilles balafres blanches ; bars(points) : phase des rayures de requin-tigre."""
    def paint(t):
        n = L.pmap(lambda q: L.fbm(q, 8, 4, seed), t.P)
        g = L.pmap(lambda q: L.fbm(q, 260, 2, seed + 1), t.P)
        part = ventre(t.P, t.N) if ventre else np.zeros(len(t), F)
        belly = L.step(0.36, 0.64, part + 0.42 * n)
        c = L.mix(dark[0], dark[1], np.clip(0.42 + 0.9 * n + 0.18 * g, 0, 1))
        if bars is not None:
            w_ = np.sin(bars(t.P) + 3.2 * n)
            c = c * (1 - 0.42 * L.step(0.25, 0.75, w_))[:, None]
        c = L.mix(c, L.mix(pale[0], pale[1], np.clip(0.55 + 0.8 * n + 0.12 * g, 0, 1)), belly * 0.94)
        cut = L.pmap(lambda q: L.ridges(q * F([1.0, 0.45, 1.0]), 9, 1, seed + 6), t.P)
        old = L.step(0.965, 0.990, cut) * L.step(0.12, 0.26, L.pmap(lambda q: L.fbm(q, 4, 2, seed + 7), t.P))
        c = L.mix(c, (132, 134, 130), old * 0.42)
        c = c * np.clip(1 + 0.006 * np.clip(t.C1, -60, 60), 0.62, 1.40)[:, None]
        c = L.mix(c, (30, 26, 23), L.step(0.75, 0.25, t.O) * 0.45)
        return c, 0.00055 * g - 0.0007 * old
    return paint


def trois():
    """La chasseuse de requins : son manteau est un requin-tigre entier, la gueule en capuche, les
    nageoires aux épaules, l'aileron dans le dos ; une conque à la hanche lui sert de lampe."""
    fresh()
    regime(0.64)
    p = Perso('corps')
    rnd = random.Random(63)
    body = C.tronc(carrure=0.97, poitrine=1.02, taille=0.92, hanches=1.0, femme=True, voute=0.10)
    skirt = B.jupe(body.copy(), 0.95, 0.500, (0.184, 0.158), (0.292, 0.268), 7, 0.014, 5, slit=0.34, back=0.05, jag=0.034)
    _, coat = H.couche(skirt, None, 0.013, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.0045, 6, 5), mesh=False)
    for k in range(5):   # entailles des ouïes sur les côtes
        a = 0.92 + 0.150 * k
        P = [H._around(coat, y, a + 0.07 * math.sin(3.0 * t) + 0.05 * t, (0, 0), 0.0) for t, y in zip(np.linspace(0, 1, 4), np.linspace(1.265 - 0.006 * k, 1.105 + 0.006 * k, 4))]
        coat.stroke(np.array(P), 0.0070, 0.0100, 0.0030, 0.5, 18, both=True)
    B.haut_bas(p, coat, 'manteau', 'requin_manteau', (2000, 1700), weight=sous(0.500, 0.262))
    arm = B.manche(p, gros=1.0, femme=True, ampleur=0.011, amp=0.008, mat='toile_manche', room=0.05, tris=700)
    bag = L.Kitbag()
    # Fermeture : deux bandes de cuir à œillets et un laçage de corde
    eyes_ = {}
    for s in (-1, 1):
        P = [np.asarray(coat.front(s * x, y), float) for x, y in ((0.036, 1.390), (0.040, 1.270), (0.036, 1.130), (0.034, 0.985))]
        K.strap(bag, 'cuir_sangle', coat, np.array(P), 0.026, 0.0055, lift=0.002, n=18, smooth=3)
        eyes_[s] = [np.asarray(coat.front(s * 0.037, y), float) + (0, 0, -0.0095) for y in np.linspace(1.365, 1.010, 8)]
        for q in eyes_[s]:
            K.closed_tube(bag, 'metal_cuivre', [q + (0.0062 * math.sin(a), 0.0062 * math.cos(a), 0) for a in np.arange(8) / 8 * math.tau], 0.0022, 4, (0, 0, 1.0))
    for k in range(7):
        for s in (-1, 1):
            a, b = eyes_[s][k], eyes_[-s][k + 1]
            K.rope(bag, 'corde', [a, (a + b) / 2 + (0, 0, -0.0085 - 0.004 * (s > 0)), b], 0.0036, 5, sides=4)
    # Pèlerine de peau : le bas de la capuche, étalé sur les épaules
    cape = J.pelerine(p, p.tout, 'pelerine', 'requin_pelerine', (900, 300), lambda a: 1.320 - 0.030 * np.cos(a) - 0.045 * np.cos(2 * a) * L.step(1.0, 1.4, a), 1.470, (0.043, 0.098), 0.013, 0.007, 6, 0.0, J.lambeaux(0.016, 0.085, 5))
    # Corde de harpon portée en bandoulière : quatre tours lâches
    top = coat
    for k in range(4):
        loop = H.baudrier(coat, (-0.150 + 0.016 * k, 1.405 + 0.004 * k), (0.178, 0.985 + 0.014 * k), 40, 0.0165 + 0.004 * (k % 2))
        over = (loop[:, 0] < 0.06) & (loop[:, 1] > 1.20)      # par-dessus la pèlerine, sans contourner le bras droit
        loop[over] = pousse(cape, loop[over], 0.0080 + 0.004 * (k % 2))
        K.rope(bag, 'corde', np.concatenate([loop, loop[:1]]), 0.0088, 74, sides=5)
    c = np.asarray(coat.front(0.045, 1.190), float) + (0, 0, -0.022)   # l'amarrage qui tient les tours
    for k in range(5):
        a = np.arange(10) / 10 * math.tau
        d, e = L.unit(np.array([0.60, -0.80, 0])), np.array([0.80, 0.60, 0])
        K.closed_tube(bag, 'corde', [c + d * (0.011 * (k - 2)) + e * 0.034 * math.cos(q) + np.array([0, 0, -0.0135 * math.sin(q)]) for q in a], 0.0050, 4, d)
    # Aileron dorsal et deux harpons de rechange
    z = lambda y: float(coat.back(0.0, y)[2])
    aileron(bag, 'requin_nageoire', ((0, 1.352, z(1.352) - 0.012), (0, 1.300, z(1.30) + 0.150)), ((0, 1.112, z(1.112) - 0.012), (0, 1.150, z(1.15) + 0.080)), (0, 1.060, z(1.15) + 0.215), (1.0, 0, 0), 0.0190, 9)
    for k, (x0, x1, y1) in enumerate(((-0.088, -0.232, 1.850), (-0.122, -0.292, 1.770))):
        harpon(bag, (x0, 0.830 + 0.03 * k, 0.215 - 0.012 * k), (x1, y1, 0.176), (0, 0, 1.0))
    P = np.array([(-0.090, 0.930, 0.205), (-0.106, 1.020, 0.204), (-0.124, 1.120, 0.200)])   # leur étui
    L.tube(bag, 'cuir_etui', P + (0, 0, 0), [0.0330, 0.0360, 0.0400], 9, n=6, flat=0.72, up=(0, 0, 1.0))
    for y in (0.955, 1.095):
        q = np.array([np.interp(y, P[:, 1], P[:, 0]), y, np.interp(y, P[:, 1], P[:, 2])])
        K.closed_tube(bag, 'corde', [q + (0.0400 * math.sin(a), 0.004 * math.sin(a), 0.0300 * math.cos(a)) for a in np.arange(12) / 12 * math.tau], 0.0050, 4, (0, 1.0, 0))
    p.bag('torse', bag, 46)
    # Hanches : écharpe verte, ceinture à dents de requin, conque allumée, queue du requin
    low = L.Kitbag()
    K.strap(low, 'drap_vert', coat, K.ring(coat, 0.962, 44), 0.084, 0.011, lift=0.003, n=44, closed=True, smooth=4)
    for a, lo_, w_, sd in ((-0.34, 0.560, 0.088, 3), (-0.56, 0.650, 0.074, 8)):
        H.pan(low, 'drap_vert', coat, a, 0.955, lo_, w_, 0.018, 0.026, 9, 5, 0.006, 0.010, 1.10, 0.10, sd)
    belt = B.ceinture(p, coat, 0.932, 0.040, boucle=None, bag=low, lift=0.013, metal='metal_cuivre')
    count = len(belt[0])
    for k, (q, n, t_, x_) in enumerate(K.along(belt, 0.044)):
        n = L.unit(np.asarray(n, float))
        S.dent(low, 'dent_requin', np.asarray(q, float) + n * 0.0070 - (0, 0.010, 0), (n[0] * 0.10, -1.0, n[2] * 0.10), n, 0.040 + 0.006 * math.sin(k * 2.3), 0.74)
    front = np.asarray(coat.front(0.0, 0.936), float) + (0, 0, -0.024)   # boucle : un hameçon à requin
    L.tube(low, 'metal_cuivre', [front + q for q in ((0.050, 0.020, 0), (0.010, 0.022, -0.004), (-0.030, 0.018, -0.004), (-0.044, -0.006, -0.002), (-0.026, -0.030, 0), (0.004, -0.028, -0.002), (0.012, -0.010, -0.006))], [0.0060, 0.0066, 0.0070, 0.0068, 0.0060, 0.0046, 0.0008], 7, n=16)
    a = 1.02
    w = np.array([math.sin(a), 0, -math.cos(a)])
    side = np.cross(w, (0, 1.0, 0))
    at = np.asarray(coat.around(0.770, a), float) * (1, 0, 1) + (0, 0.765, 0) + w * 0.072
    ry = L.turn(0.0, math.atan2(-w[0], -w[2]) + 0.45, 0.0)
    conque(low, at, ry, 0.100)
    K.dome(low, 'metal_cuivre', at + (0, 0.082, 0), (0, 1.0, 0), 0.0150, 1.1, 8, 2)
    X.anneau(low, 'metal_cuivre', at + (0, 0.108, 0), 0.0130, 0.0036, side, 10, 5)
    K.rope(low, 'corde', [at + (0, 0.118, 0), np.asarray(coat.around(0.930, a), float) + w * 0.026], 0.0052, 5, sides=4)
    # Queue : un pan de peau qui se resserre puis s'ouvre en deux lobes
    zb = lambda y: float(coat.back(0.0, max(y, 0.53))[2])
    rows = [(0.905, 0.092, 0.0), (0.800, 0.082, 0.0), (0.680, 0.062, 0.004), (0.560, 0.040, 0.012), (0.460, 0.030, 0.020), (0.415, 0.034, 0.022)]
    G = np.array([[(x * w_, y, zb(y) + 0.016 + dz + 0.012 * (1 - x * x)) for x in np.linspace(-1, 1, 5)] for y, w_, dz in rows])
    H.coque(low, 'requin_queue', G, 0.0110, np.tile([0, 0.05, 1.0], (6, 5, 1)))
    c = c_tail = np.array([0, 0.440, zb(0.5) + 0.036])
    aileron(low, 'requin_nageoire', (c + (0.022, 0.034, 0), c + (0.112, 0.000, 0.004)), (c + (-0.010, -0.030, 0), c + (0.052, -0.066, 0.004)), c + (0.196, -0.200, 0.020), (0, 0.05, 1.0), 0.0120, 7)
    aileron(low, 'requin_nageoire', (c + (-0.022, 0.034, 0), c + (-0.090, 0.004, 0.004)), (c + (0.010, -0.030, 0), c + (-0.040, -0.052, 0.004)), c + (-0.132, -0.128, 0.018), (0, 0.05, 1.0), 0.0120, 6)
    p.bag('bassin', low, 46)
    # Bras : manches de toile verte, nageoires en épaulières, brassards de peau lacés
    b = L.Kitbag()
    aileron(b, 'requin_nageoire', ((0.004, 0.068, -0.108), (0.222, 0.128, -0.112)), ((-0.006, 0.072, 0.098), (0.128, 0.060, 0.092)), (0.262, -0.150, 0.092), (0.55, 1.0, 0), 0.0190, 10)
    G = R.spaliere(b, 'requin_pelerine', arm, (0.112, 0.100, 0.114), (0.002, 0.000, 0.0), (0.80, 0.60, 0.0), 1, 0.0034, 'cuir_sangle', 'metal_cuivre')
    K.coil(b, 'corde', arm, -0.130, -0.150, 3, 0.0050, sides=4)
    p.bag('bras_d', b, 46)
    fore = B.avant_manche(p, gros=1.0, femme=True, ampleur=0.009, amp=0.006, mat='toile_manche', tris=460)
    b = L.Kitbag()
    R.canon(b, 'requin_pelerine', fore, (-0.052, -0.098, -0.150, -0.190), 0.0062, 'cuir_sangle', 0.0038, flare=0.010)
    for k in range(4):   # laçage du dessus
        y = -0.070 - 0.030 * k
        for e in (-1, 1):
            P = [H._around(fore, y - 0.013 * (e * (2 * u - 1)), 1.25 + 0.62 * (2 * u - 1), (0, -0.012), 0.0145 + 0.003 * math.sin(math.pi * u)) for u in (0, 0.5, 1)]
            K.rope(b, 'corde', P, 0.0034, 5, sides=4)
    p.bag('avant_bras_d', b, 46)
    B.main(p, gros=1.0, femme=True, gant=True, tris=1050)
    B.jambes(p, 0.97, 'toile_braies', haut=-0.045, revers=0.050, sangles=2, metal='metal_cuivre', ampleur=0.011, amp=0.009, tris=(660, 760, 740))
    # Tête : visage dur et hâlé, morsure à la joue, tresses décolorées ; la gueule autour
    v = V.Visage(femme=True, largeur=0.97, longueur=0.97, machoire=0.86, menton=0.88, pommettes=1.22, joues=0.02, nez=0.84, nez_large=0.92, bosse=0.14, casse=0.22, arcade=0.52, oeil=1.10, pente=0.13, ouvert=0.46, rides=0.10, froncement=0.28, levres=1.16, bouche=0.96, sourire=-0.05, oreilles=0.7, poches=0.10)
    p.put('tete', v.skin(tris=4000))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0015)
    p.bag('tete', eyes, 80)
    hair, hf = Q.cheveux(v, 'chevelure', 'poil_tete', 0.013, 900, 6, way=lambda x, y, f: (x * 7, -0.30 - 0.9 * L.step(0.05, -0.02, y), x * 0 - 0.6))
    p.put('tete', hair)
    f = tete_requin()
    p.put('tete', f.object('capuche_requin', 'requin_tete', 2500))
    b = L.Kitbag()
    dents_requin(b, f)
    for s in (-1, 1):   # petit œil noir du requin
        q = np.array([s * 0.1130, 1.7620, -0.0880])
        K.dome(b, 'oeil_requin', q, (s, 0.05, -0.42), 0.0150, 0.75, 11, 3, 0.0, 1.0)
        X.anneau(b, 'requin_paupiere', q + np.array([s, 0.05, -0.42]) * 0.001, 0.0165, 0.0036, (s, 0.05, -0.42), 12, 5)
    S.balanes(b, f, (0.105, 1.640, 0.120), 0.030, 7, 0.0095, 4)
    p.bag('tete', b, 46)
    strands = L.Kitbag()
    for s in (-1, 1):   # une tresse de chaque côté, passée par-dessus la mâchoire
        P = [v.at(s * 0.064, 0.040, 0.050), v.at(s * 0.077, -0.020, 0.052), v.at(s * 0.074, -0.085, 0.062), (s * 0.088, 1.500, -0.118), (s * 0.090, 1.440, -0.172), (s * 0.086, 1.360, -0.178), (s * 0.080, 1.260, -0.176), (s * 0.082, 1.170, -0.166)]
        P = pousse(coat, L.spline(np.array(P, float), 22), 0.020)
        W.braid(strands, 'poil_meche', K.smooth_line(P, 1), 0.034, 9, (0, 0, -1), 5, 0, 0.055, 'corde')
        lines = [pousse(hf, [v.at(s * x, 0.084, 0.050), v.at(s * (x + 0.016), 0.048, 0.072), v.at(s * (x + 0.020), 0.000, 0.066), v.at(s * (x + 0.014), -0.050 - 0.02 * j, 0.066)], 0.004) for j, x in enumerate((0.040, 0.054))]
        W.locks(strands, 'poil_meche', lines, 0.016, [np.array([s * 0.8, 0, -0.8])] * 2, 0.35, 5, 7, 0.05)
        lines = [pousse(hf, [v.at(s * x0, 0.092, 0.052), v.at(s * (x0 + 0.3 * (x1 - x0)), 0.070, 0.086), v.at(s * (x0 + 0.7 * (x1 - x0)), 0.044, 0.094), v.at(s * x1, y1, 0.084)], 0.005) for x0, x1, y1 in ((0.004, 0.034, 0.028), (0.014, 0.050, 0.020), (0.026, 0.062, 0.002), (-0.004, 0.018, 0.038))]
        W.locks(strands, 'poil_meche', lines, 0.018, [np.array([s * 0.3, 0.2, -1.0])] * 4, 0.30, 5, 7, 0.06)
    p.bag('tete', strands, 70, False)
    p.cache('peau_tete', lambda q: (q[:, 2] > 0.050) | (q[:, 1] > 1.750))
    p.cache('manteau_haut', lambda q: q[:, 1] > 1.470)
    # --- Peinture
    a_ = lambda q: np.abs(np.arctan2(q[:, 0], -q[:, 2]))
    BOUTS = np.array([(0.262, -0.150, 0.092), (0, 1.060, z(1.15) + 0.215), c_tail + (0.196, -0.200, 0.020), c_tail + (-0.132, -0.128, 0.018)], F)   # pointes blanches
    belly = lambda q, n: L.step(1.02, 0.30, a_(q))
    stripes = lambda q: q[:, 1] * 62

    def manteau(t):
        c, h = requin(belly, 3, bars=stripes)(t)
        slit = np.zeros(len(t), F)
        for k in range(5):   # la chair rouge au fond des ouïes
            a = 0.92 + 0.150 * k
            u = np.clip((1.265 - 0.006 * k - t.P[:, 1]) / 0.155, 0, 1)
            slit = np.maximum(slit, np.exp(-((np.abs(a_(t.P) - (a + 0.07 * np.sin(3.0 * u) + 0.05 * u)) * 0.16 / 0.0050) ** 2)) * (t.P[:, 1] > 1.105) * (t.P[:, 1] < 1.268))
        c = L.mix(c, (74, 18, 16), slit * 0.85)
        c = S.sel(t, c, (0.640,), 0.03, 4, 0.35)
        return c, h

    def tete(t):
        c, h = requin(lambda q, n: np.maximum(L.step(1.475, 1.440, q[:, 1]) * L.step(0.04, -0.03, q[:, 2]), L.step(-0.10, -0.60, n[:, 1]) * L.step(0.0, -0.08, q[:, 2])), 5, bars=lambda q: (q[:, 2] - 0.25 * q[:, 1]) * 62)(t)
        x, y, z = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2]
        inward = (t.N * (t.P - np.array([0, 1.60, 0.0], F))).sum(1)
        palate = L.step(0.0, -0.02, inward)
        c = L.mix(c, L.mix((40, 12, 13), (104, 40, 36), np.clip(0.4 + 6 * (-z), 0, 1)), palate * 0.92)
        for k in range(5):
            zk = 0.004 + 0.024 * k
            on = np.exp(-(((z - zk - 0.006 * np.cos((y - 1.548) * 34)) / 0.0036) ** 2)) * L.step(1.500, 1.512, y) * L.step(1.594, 1.582, y) * (x > 0.10)
            c = L.mix(c, (70, 17, 16), on * 0.80 * (1 - palate))
        return c, h

    def nageoire(t):
        n = L.pmap(lambda q: L.fbm(q, 9, 4, 4), t.P)
        c, h = requin(None, 6)(t)
        rays = L.pmap(lambda q: L.fbm(q, 60, 2, 5), t.P)
        c = c * np.clip(0.92 + 0.35 * rays + 0.25 * n, 0.6, 1.3)[:, None]
        near = np.min(np.stack([np.linalg.norm(t.P - q, axis=1) for q in BOUTS]), 0)
        return L.mix(c, (128, 124, 112), L.step(0.100, 0.060, near + 0.030 * n) * 0.85), h

    def morsure(t, q, c, h):   # demi-lune de points sur la joue gauche, noir de fumée sous les yeux
        x, y = q[:, 0], q[:, 1]
        front_ = L.step(-0.01, 0.02, q[:, 2])
        n = L.pmap(lambda k: L.fbm(k, 60, 3, 6), t.P)
        for k in range(8):
            a = 0.5 + 2.4 * k / 7
            cx, cy = -0.054 + 0.026 * math.cos(a + 1.2), -0.032 + 0.028 * math.sin(a + 1.2)
            e = np.hypot((x - cx) / 0.0030, (y - cy) / 0.0058)
            c = L.mix(c, (206, 150, 134), L.step(1.0, 0.6, e) * front_ * 0.75)
            c = L.mix(c, (112, 54, 46), np.exp(-(((e - 1.05) / 0.22) ** 2)) * front_ * 0.5)
        band = np.exp(-(((np.abs(x) - 0.036) / 0.021) ** 4)) * L.step(-0.024, -0.020, y + 0.05 * (np.abs(x) - 0.036)) * L.step(-0.006, -0.011, y + 0.05 * (np.abs(x) - 0.036))
        return L.mix(c, (19, 17, 18), np.clip(band * (1.1 + 0.8 * n), 0, 1) * front_ * 0.86), h

    S.coquillages(p)
    p.paint(requin_manteau=manteau, requin_pelerine=requin(None, 7, bars=lambda q: np.arctan2(q[:, 0], -q[:, 2]) * 13), requin_nageoire=nageoire, requin_queue=requin(None, 8, bars=stripes), requin_tete=tete, requin_paupiere=E.uni((92, 94, 92), 0.2), dent_requin=ivoire, gencive=E.uni((104, 42, 38), 0.3), oeil_requin=lambda t: (L.mix((9, 9, 11), (70, 82, 88), L.step(0.75, 0.98, t.N[:, 1] * 0.8 + 0.35 * np.abs(t.N[:, 0]))), np.zeros(len(t), F)),
            toile_manche=voile(seed=6, salt=None, mud=None, worn=0.25, bleach=1.1), drap_vert=voile(seed=4, salt=(0.640,), mud=None, low=(12, 38, 38), high=(44, 92, 86)), toile_braies=voile((38, 35, 32), (92, 85, 74), 7, None, (-0.28, -0.44)), corde=lambda t: M.cord(t, (78, 64, 44), (156, 134, 98), 0.0085), metal_cuivre=S.cuivre(4), metal_harpon=acier(0.45, 0.85, 6, dark=(28, 28, 32), light=(128, 128, 134)),
            bois_hampe=lambda t: M.bark(t, (56, 42, 30), (124, 98, 70), (30, 22, 16), 5, 60.0, 5.0, 0.3), cuir_sangle=E.cuir((32, 23, 18), (84, 60, 43), width=0.026), cuir_ceinture=E.cuir((30, 22, 18), (80, 58, 42), width=0.040, seed=3), cuir_etui=E.cuir((36, 26, 20), (92, 66, 47), seed=6), cuir_gant=E.cuir((34, 26, 21), (84, 64, 48), seed=6), cuir_botte=B.cuir_botte((30, 25, 22), (76, 60, 48)), cuir_semelle=E.cuir((24, 20, 17), (56, 43, 34)),
            lueur_conque=nacre(at, ry, 0.100), poil_tete=E.lisse(E.poil((50, 30, 18), (98, 62, 36), (136, 94, 56), (0, -1, 0.3), seed=2)))
    p.tile(poil_meche=W.strands((48, 28, 17), (118, 74, 42), (180, 130, 82), 4, 30, wide=0.09, long=0.20))
    p.finesse('capuche_requin', 1.3)
    B.peindre_tete(p, v, 'halee', (128, 158, 150), 0.30, seed=5, brow=(70, 44, 26), brow_thick=0.95, dirt=0.08, ruddy=0.9, freckles=0.12, extra=morsure, lips=1.5, age=0.05, eye_shadow=0.30)
    return p, harpon_court(), None


def harpon_court():
    """Harpon à main : hampe courte, tête barbelée, sa ligne enroulée."""
    regime(1.0)
    w = Perso('arme')
    b = L.Kitbag()
    harpon(b, (0, -0.150, 0), (0, 0.575, 0), (0, 0, 1.0), 0.0155, 'bois_hampe', 'metal_harpon', 0.170, 0.044, 0.120)
    a = np.linspace(0, 8 * math.tau, 90)
    K.rope(b, 'corde', np.stack([0.0170 * np.cos(a), -0.085 + 0.155 * a / a[-1], 0.0170 * np.sin(a)], 1), 0.0052, 90, sides=4)
    a = np.linspace(0, 4 * math.tau, 40)
    K.rope(b, 'corde', np.stack([0.0190 * np.cos(a), 0.215 + 0.040 * a / a[-1], 0.0190 * np.sin(a)], 1), 0.0046, 40, sides=4)
    K.rope(b, 'corde', [(0.018, 0.235, 0), (0.046, 0.170, 0.006), (0.050, 0.090, 0.010), (0.034, 0.010, 0.008), (0.018, -0.070, 0)], 0.0046, 16, sides=4)
    X.anneau(b, 'metal_harpon', (0, -0.162, 0), 0.0165, 0.0040, (0, 0, 1.0), 12, 5)
    K.rope(b, 'corde', [(0, -0.176, 0), (0.008, -0.200, 0.004), (0.002, -0.216, 0.0)], 0.0040, 6, sides=4)
    S.dent(b, 'dent_requin', (0.002, -0.210, 0), (0.05, -1.0, 0), (0, 0, 1.0), 0.046, 0.72)
    w.bag('arme', b, 42)
    w.paint(bois_hampe=lambda t: M.bark(t, (52, 39, 29), (120, 95, 68), (28, 21, 16), 7, 60.0, 5.0, 0.35), corde=lambda t: M.cord(t, (70, 58, 42), (146, 126, 92), 0.0050), metal_harpon=acier(0.42, 0.9, 6, dark=(28, 28, 32), light=(132, 132, 138)),
            dent_requin=ivoire)
    return w


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
