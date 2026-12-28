"""PNJ 19, gobelin archer : trois propositions d'Opus, une par bande du gobelin (18).
19.1 Le tireur de fourchettes ; 19.2 Le semeur de spores ; 19.3 Le tireur aveugle."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import cuisine as U
import gobelin_corps as G
import habits as H
import marine as S
import mine as N
import sousbois as D
import teintes as E
from bandit import acier, bandelettes, sous, toile_de_sac
from chef_bandits import pousse
from gobelin import VENTRE, _attache, deux_bouts, jupon, suspendre


def gilet(p, trunk, relief, mat='etoffe_gilet', tris=(1700, 520), epais=0.0085, bras=0.262, cou=(0.146, 0.136), cut=0.86, name='gilet'):
    """Vêtement sans manches sur le tronc, peau cachée dessous. Rend (volume, où)."""
    def ou(q):
        ring = np.hypot(q[:, 0] / cou[0], (q[:, 2] + 0.02) / cou[1])
        neck = np.where(q[:, 1] > 1.36, (ring - 1) * 0.14, 1.0)
        arm = (bras - np.abs(q[:, 0])) + 0.25 * np.maximum(1.30 - q[:, 1], 0)
        return (np.minimum(neck, arm) / 0.008).astype(F)
    _, vol = H.couche(trunk, ou, epais, name, mat, 0, relief, mesh=False)
    B.haut_bas(p, vol, name, mat, tris, cut=cut)
    cache = lambda q: ou(q.astype(F)) > 2.4
    p.cache('peau_haut', cache)
    p.cache('peau_bas', lambda q: cache(q) & (q[:, 1] > 0.76))
    return vol, ou


def un():
    """Le tireur de fourchettes : arc en ressorts de charrette, culs de bouteille devant les yeux,
    entonnoir où brûle une chandelle, et une botte au pied parce que l'autre lui sert de carquois."""
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(191)
    v = G.Tete(largeur=0.90, crane=1.0, machoire=0.86, menton=1.15, galoche=0.9, joues=-0.35, pommettes=1.20, leve=-0.42, tombe=0.70, oreille=0.96, oreille_haut=0.92, sourire=1.30, gueule=0.60, nez=1.05, nez_gros=0.92, crochu=1.0, bosse=1.2, oeil=1.0, verrues=6, dechire=((1, 0.70, 1.0, 0.014), (1, 0.45, -1.0, 0.012)), seed=191)
    vol = G.nu(p, v, ventre=0.72, maigre=0.85, bosse=0.85, gros=0.94, dents=dict(haut=10, bas=9, seed=9, manque=0.18), nus='g')
    trunk = vol['tronc']
    pas = (0.082, 0.076)
    toile, ou = gilet(p, trunk, U.bourre(pas, 3, 0.19, VENTRE, 0.0062, B.froisse((0.1, -1, 0.1), 0.0030, 9, 4)))
    # Bassin : torchons pendus tout autour, sur un jupon de sac
    ob, sac = jupon(trunk, 0.612, (0.256, 0.230), 9, 0.012, 0.040, 11, mat='toile_sac', tris=900)
    p.put('bassin', ob)
    low = L.Kitbag()
    B.ceinture(p, sac, 0.858, 0.040, tilt=0.030, bag=low, a=0.34, boucle=(0.052, 0.050), lift=0.007)
    fil = lambda a: 0.858 - 0.030 * math.cos(a) - 0.012
    n = 11
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        a, lng = a + rnd.uniform(-0.09, 0.09), rnd.uniform(0.165, 0.245)
        H.pan(low, 'torchon_%d' % ((k * 2 + k // 4) % 3), sac, a, fil(a), fil(a) - lng, rnd.uniform(0.092, 0.134), 0.012 + 0.007 * (k % 2), rnd.uniform(0.026, 0.050), 7, 5, 0.0048, 0.011, rnd.uniform(1.0, 1.25), 0.046, 30 + k, VENTRE, point=0.034 * (k % 3 == 1))
    q, out = _attache(sac, fil(-0.92), -0.92, 0.030)                       # une botte de fourchettes de rechange
    for k in range(4):
        s_ = L.Kitbag()
        U.fourchette(s_, 'metal_couvert', 0.185, 0.030)
        side = np.cross(out, (0, 1.0, 0))
        H.fusionne(low, s_, q + side * (0.018 * (k - 1.5)) + out * 0.004 * (k % 2) + (0, 0.050, 0), X.repere(out, (0.10 * (k - 1.5) * side[0], 1.0, 0.10 * (k - 1.5) * side[2])))
    K.closed_tube(low, 'corde', [q + np.cross(out, (0, 1.0, 0)) * 0.044 * math.cos(b) + out * (0.008 + 0.016 * math.sin(b)) + (0, -0.022, 0) for b in np.arange(16) / 16 * math.tau], 0.0060, 5, (0, 1.0, 0))
    q, out = _attache(sac, fil(1.15), 1.15, 0.026)                         # louche et bobine de fil de fer
    s_ = L.Kitbag()
    U.louche(s_, 'metal_cuivre', 0.225, 0.036)
    H.fusionne(low, s_, q + (0, 0.006, 0), X.repere(out))
    q, out = _attache(sac, fil(1.62) - 0.040, 1.62, 0.034)
    for k in range(5):
        t = np.cross(out, (0, 1.0, 0))
        K.closed_tube(low, 'metal_fil', [q + out * (0.004 * k - 0.008) + t * 0.036 * math.sin(b) + np.array([0, 0.038 * math.cos(b), 0]) for b in np.arange(16) / 16 * math.tau], 0.0030, 4, out)
    p.bag('bassin', low, 46)
    # Torse : bandoulière de petites cuillères, foulard, carquois
    bag = L.Kitbag()
    info = K.strap(bag, 'cuir_sangle', toile, [(-0.150, 1.440, 0.06), (-0.120, 1.420, -0.06), (-0.060, 1.330, -0.13), (0.060, 1.140, -0.17), (0.160, 0.990, -0.14), (0.215, 0.920, 0.00), (0.140, 1.000, 0.13), (0.0, 1.190, 0.20), (-0.120, 1.390, 0.17)], 0.046, 0.0085, 0.004, 48, True)
    for k, (q, nq, tq, wq) in enumerate(K.along(info, 0.0385, 0.02)):
        if q[2] > -0.03 or q[1] > 1.34:
            continue
        s_ = L.Kitbag()
        U.cuillere(s_, 'metal_couvert' if k % 3 else 'metal_cuivre', 0.112, 0.029)
        up = np.asarray(wq, float) * (1 if wq[1] > 0 else -1)
        H.fusionne(bag, s_, np.asarray(q, float) + nq * 0.008 + up * 0.052, X.repere(nq, up))
        L.tube(bag, 'cuir_lacet', [q + up * 0.006 - np.asarray(tq) * 0.010 + nq * 0.002, q + up * 0.006 + nq * 0.015, q + up * 0.006 + np.asarray(tq) * 0.010 + nq * 0.002], 0.0042, 4, n=5)
    scarf, tour = S.echarpe('foulard', 'etoffe_torchon', (0, 1.412, -0.036), (0.146, 0.142), 0.033, 2, 5, 860, 0.040, 0.034)
    p.put('torse', scarf)
    knot = np.array([0.118, 1.372, -0.150])
    K.ball(bag, 'etoffe_torchon', knot, 0.028, (-0.3, 0.2, -1.0), 5, 9, 0.8)
    deux_bouts(bag, 'torchon_0', knot, toile, ((0.030, 0.175), (-0.040, 0.215)), 0.070, 0.012, 6)
    boot = U.botte(0.0036)                                                  # le carquois : la botte gauche
    sole = boot.object('carquois', 'cuir_botte', 1300)
    axe, talon = np.array([-0.30, 1.0, 0.10]), np.array([0.075, 1.170, 0.262])
    M_ = X.repere((-0.55, 0.05, 0.85), axe)
    L.place(sole, talon, scale=1.05, matrix=M_)
    p.put('torse', sole)
    dans = lambda x, y, z: talon + M_ @ np.array([x, y, z]) * 1.05
    for k in range(7):
        a = k * 2.399
        x, z = 0.036 * math.sqrt((k + 0.4) / 7) * math.sin(a), 0.036 * math.sqrt((k + 0.4) / 7) * math.cos(a)
        w = L.unit(M_ @ np.array([x * 4.5, 1.0, z * 4.5]))
        U.bat_fourchette(bag, 'metal_couvert' if k % 3 else 'metal_cuivre', 'bois_manche', None, dans(x, -0.24, z), w, (-0.35 + 0.1 * k, 0, -1.0), 0.50 + 0.045 * (k % 3) + 0.05 * (k % 2), k, 0.185, 0.032)
    for y in (-0.110, -0.235):                                              # courroies du carquois
        ring = [dans(0.071 * math.sin(b) * (1 if y > -0.2 else 0.90), y, 0.004 - 0.071 * math.cos(b) * (1 if y > -0.2 else 0.90)) for b in np.arange(18) / 18 * math.tau]
        K.closed_tube(bag, 'cuir_lacet', ring, 0.0066, 5, axe)
    p.bag('torse', bag, 46)
    # Bras : moules à gâteau en épaulières ; bandes et brassard d'archer
    b = L.Kitbag()
    out = L.unit(np.array([0.78, 0.62, -0.06]))
    U.moule(b, 'metal_cuivre', out * 0.052, out, (0, 1, 0), 0.098, 0.060, 8)
    arm = vol['bras']
    K.coil(b, 'corde', arm, -0.090, -0.120, 2.0, 0.0072, 24, sides=5)
    p.bag('bras_d', b, 40)
    fore = vol['avant']
    cloth = lambda q: np.minimum(-0.040 - q[:, 1], q[:, 1] + 0.232) / 0.008
    for side in 'dg':
        base = fore if side == 'd' else vol['main']
        p.put('avant_bras_' + side, H.couche(base, cloth, 0.0070, 'bandes_' + side, 'toile_bande', 380, B.froisse((1.0, 0.25, 0.0), 0.0045, 14, 6))[0])
    b = L.Kitbag()
    Gb = H.grille(fore, (-0.066, -0.110, -0.158, -0.198), np.linspace(-1.25, 1.25, 7) + math.pi / 2 + 0.7, 0.012, (0, -0.010))
    Nb = H.coque(b, 'cuir_sangle', Gb, 0.0062)
    H.jonc(b, 'cuir_lacet', Gb, Nb, 0.0042, 4, 0.0)
    for y in (-0.082, -0.132, -0.182):
        K.closed_tube(b, 'cuir_lacet', [np.asarray(H._around(fore, y, a, (0, -0.010), 0.0165), float) for a in np.arange(16) / 16 * math.tau], 0.0046, 4, (0, 1.0, 0))
    G.deux_cotes(p, 'avant_bras', b, 46)
    # Jambes : la botte à droite, la gauche nue avec un chiffon
    shoe = U.botte()
    haut = H.clip_field(shoe.copy(), lambda x, y, z: F(-0.342) - y)
    bas = H.clip_field(shoe.copy(), lambda x, y, z: y + F(0.322))
    p.put('tibia_d', vol['tibia'].object('peau_genou_d', 'chair_gob', 260))
    p.put('tibia_d', haut.object('botte_haut', 'cuir_botte', 900))
    p.put('pied_d', bas.object('botte_bas', 'cuir_botte', 900, lambda q: np.where(q[:, 1] < -0.385, 0.6, 1.0)))
    p.cache('peau_genou_d', lambda q: q[:, 1] < -0.105)
    b = L.Kitbag()
    for y, r in ((-0.112, 0.0725), (-0.196, 0.0665)):
        K.closed_tube(b, 'cuir_lacet', [np.asarray(H._around(shoe, y, a, (0, 0.004), 0.003), float) for a in np.arange(18) / 18 * math.tau], 0.0062, 5, (0, 1.0, 0))
    K.buckle(b, 'metal_boucle', np.asarray(H._around(shoe, -0.112, 1.2, (0, 0.004), 0.009), float), (math.sin(1.2), 0, -math.cos(1.2)), (math.cos(1.2), 0, math.sin(1.2)), 0.034, 0.032, 0.0042)
    p.bag('tibia_d', b, 46)
    b = L.Kitbag()
    for k in range(3):                                                      # les griffes ont percé le bout
        G.griffe(b, 'griffe', ((k - 1) * 0.034, -0.374 + 0.004 * (k == 1), -0.222 - 0.008 * (k == 1)), ((k - 1) * 0.25, -0.10, -1.0), 0.046, 0.0135, (0, -0.22, 0))
    p.bag('pied_d', b, 60)
    p.put('tibia_g', H.couche(vol['tibia'], lambda q: np.minimum(-0.110 - q[:, 1], q[:, 1] + 0.236) / 0.008, 0.0072, 'bande_jambe', 'toile_bande', 380, B.froisse((1.0, 0.25, 0.0), 0.0045, 14, 8))[0])
    # Tête : lunettes et leur sangle, entonnoir, mentonnière
    b = L.Kitbag()
    os_ = v.casque(0.0035)
    marks = U.bouteilles(b, 'metal_cuivre', 'lueur_loupe', v, 0.012, 0.0530)
    c0 = G.CENTRE[1]
    for s in (-1, 1):
        q = marks[0 if s < 0 else 1][0]
        K.strap(b, 'cuir_sangle', os_, [q + (s * 0.058, 0.002, 0.036), (s * 0.158, c0 + 0.052, -0.200), (s * 0.176, c0 + 0.080, -0.115), (s * 0.120, c0 + 0.070, 0.02), (s * 0.004, c0 + 0.060, 0.075)], 0.026, 0.0065, 0.004, 20)
    at = np.array([0.0, 1.586, -0.108])
    top, Mt = U.entonnoir(b, 'metal_entonnoir', at, 0.196, 0.150, 0.092, 0.05, -0.10, 34)
    X.bougie(b, 'cire', 'meche_noire', 'lueur_chandelle', top + (0, -0.010, 0), 0.0165, 0.036, 5, size=1.9)
    K.closed_tube(b, 'etoffe_torchon', [at + Mt @ np.array([0.172 * math.sin(a), -0.004 + 0.004 * math.sin(5 * a), -0.180 * math.cos(a)]) for a in np.arange(28) / 28 * math.tau], [0.0165 + 0.0026 * math.sin(7 * a) for a in np.arange(28) / 28 * math.tau], 6, (0, 1.0, 0))
    for s, part in ((-1, 0.62), (-1, 0.78), (1, 0.52)):
        X.anneau(b, 'metal_laiton', v.oreille(s, part, -0.86) + np.array([0, -0.013, 0]), 0.015, 0.0030, (1.0, 0.2, 0.3), 12, 5)
    s_ = L.Kitbag()
    U.fourchette(s_, 'metal_couvert', 0.115, 0.024)
    H.fusionne(b, s_, v.oreille(1, 0.52, -0.86) + np.array([0, -0.030, 0]), L.turn(0, -0.5, 0.05))
    p.bag('tete', b, 46)
    # --- Peinture
    G.peindre(p, v, 'soufre', (206, 142, 22), 28, 0.6)
    N.matieres(p)
    p.paint(etoffe_gilet=U.rapiece(pas, 3, 0.19, VENTRE), toile_sac=toile_de_sac((60, 47, 31), (128, 104, 72), 5, mud=(0.74, 0.58)), etoffe_torchon=U.torchon((142, 130, 104), (92, 26, 22), 0.0160, 4, 0.6, (0, -0.036), 0.15),
            torchon_0=U.torchon((142, 130, 104), (90, 26, 22), 0.0160, 6, 0.8, plan=True), torchon_1=U.torchon((126, 122, 110), (28, 38, 62), 0.0135, 8, 0.8, plan=True), torchon_2=U.torchon((130, 118, 90), (98, 64, 26), 0.0190, 9, 0.9, plan=True),
            toile_bande=bandelettes((78, 66, 50), (150, 134, 106), 0.030, 6, mud=(-0.20, -0.33)), metal_couvert=lambda t: E.acier(t, (48, 47, 46), (164, 160, 150), 0.85, 0.10, 6, scratch=0.7), metal_cuivre=U.cuivre_noirci(4, 0.42, 0.55), metal_entonnoir=U.cuivre_noirci(7, 0.50, 0.62),
            metal_fers=acier(0.45, 0.6, 4), metal_fil=acier(0.25, 0.9, 6), metal_boucle=lambda t: E.laiton(t, seed=3), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.3), cuir_sangle=E.cuir((40, 28, 20), (98, 70, 46), width=0.034, seed=3), cuir_lacet=E.cuir((28, 21, 17), (76, 56, 40), seed=5), cuir_ceinture=E.cuir((36, 25, 18), (92, 64, 42), width=0.040, seed=5),
            cuir_botte=E.lisse(B.cuir_botte((36, 27, 22), (88, 64, 46)), 0.4), bois_manche=lambda t: M.timber(t, (70, 46, 28), (150, 110, 68), 4, rings=90.0), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075), lueur_loupe=U.loupe((190, 134, 28), (44, 78, 52)))
    p.finesse('tete_lueur_loupe', 1.8)
    arme = U.arc_ressort()
    arme.paint(metal_ressort=lambda t: E.acier(t, (36, 34, 34), (118, 114, 110), 0.7, 0.42, 5, scratch=0.7), metal_fers=acier(0.40, 0.7, 5), metal_couvert=lambda t: E.acier(t, (48, 47, 46), (164, 160, 150), 0.85, 0.10, 6, scratch=0.7), bois_manche=lambda t: M.timber(t, (70, 46, 28), (150, 110, 68), 4, rings=90.0),
               corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075), etoffe_chiffon=lambda t: E.drap(t, (66, 18, 16), (132, 44, 34), 7, dirt=0.5))
    return p, arme, None



def deux():
    """Le semeur de spores : coiffé d'un coprin qui fond en encre, il souffle les joues pleines et
    tire des vesses-de-loup luisantes. Gilet d'amadou, jupe plissée comme des lamelles, bocaux en
    bandoulière, arc de racines qui bourgeonne encore."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(192)
    v = G.Tete(largeur=1.02, machoire=1.02, menton=0.95, joues=1.35, pommettes=0.9, leve=-0.66, tombe=0.70, oreille=1.02, oreille_haut=0.90, sourire=0.62, gueule=0.80, bouche=0.72, nez=0.62, nez_gros=1.35, crochu=0.2, bosse=0.0, oeil=1.10, ouvert=0.80, fronce=0.4, verrues=9, seed=192)
    vol = G.nu(p, v, ventre=0.90, maigre=0.40, bosse=1.05, dents=dict(haut=5, bas=5, crocs=None, seed=5, manque=0.15))
    trunk = vol['tronc']
    # Jupe plissée comme le dessous d'un chapeau, un second rang plus court par-dessus
    ob, plis = jupon(trunk, 0.598, (0.272, 0.246), 26, 0.0105, 0.018, 13, name='plisse', mat='lamelle_jupe', tris=2300, froisse=0.0010)
    p.put('bassin', ob)
    low = L.Kitbag()
    bord = lambda a: 0.858 - 0.030 * math.cos(a)
    ring = np.array([H._around(plis, bord(a), a, VENTRE, 0.0) for a in np.arange(30) / 30 * math.tau], float)
    D.tresse(low, 'racine_brune', ring, L.unit((ring - (0, 0, VENTRE[1])) * (1, 0, 1)), 0.0120, 11, 5, 66)
    for k in range(22):                                                  # coulures d'encre à l'ourlet
        a = math.tau * (k + rnd.uniform(-0.3, 0.3)) / 22
        q = np.asarray(H._around(plis, 0.625, a, VENTRE, -0.004), float)
        ln, r = rnd.uniform(0.020, 0.062), rnd.uniform(0.0048, 0.0070)
        L.tube(low, 'encre', [q + (0, 0.010, 0), q + (0, -ln * 0.4 - 0.02, 0), q + (0, -ln - 0.02, 0)], [r * 1.4, r * 0.6, r * 0.40], 5, n=5)
        K.ball(low, 'lueur_goutte' if k % 5 == 2 else 'encre', q + (0, -ln - 0.026, 0), r, rows=4, sides=6, squash=1.2)
    for a, n_, size in ((0.50, 4, 0.034), (-0.85, 3, 0.030), (2.5, 4, 0.032), (4.3, 3, 0.030)):      # touffes à la ceinture
        q = np.asarray(H._around(plis, bord(a) + 0.004, a, VENTRE, 0.018), float)
        D.bouquet(low, q, L.unit(np.array([math.sin(a) * 0.8, 0.9, -math.cos(a) * 0.8])), n_, size, int(a * 10) % 50, 0.026)
    p.bag('bassin', low, 50)
    # Torse : gilet d'amadou lacé de racines
    croix = B.froisse((0.1, -1, 0.1), 0.0060, 8, 6)
    toile, ou = gilet(p, trunk, lambda q, n: croix(q, n) - 0.0035 * np.exp(-(q[:, 0] / 0.006) ** 2) * (q[:, 2] < 0), 'cuir_amadou', (1800, 520), 0.0095, name='gilet')
    bag = L.Kitbag()
    for k in range(6):                                                   # laçage devant
        y = 1.215 - 0.056 * k
        for e in (-1, 1):
            P = [toile.front(x, y + e * x * 0.35) for x in (-0.030, 0.0, 0.030)]
            if all(q is not None for q in P):
                L.tube(bag, 'racine_brune', [np.asarray(P[0], float) + (0, 0, 0.002), np.asarray(P[1], float) + (0, 0, -0.008), np.asarray(P[2], float) + (0, 0, 0.002)], 0.0044, 4, n=6)
    # Barbe-de-Jupiter : lichen pâle qui pend des épaules et du dos
    hem = lambda a: 1.350 - (0.085 if math.cos(a) > 0 else 0.120) * abs(math.cos(a)) ** 1.5
    Gm, Nm = H.mantelet(bag, 'lichen_masse', toile, hem, 0.44, 0.66, 1.462, 7, 27, 0.012, 0.012, folds=9, fold=0.010, jag=lambda u: 0.10 * math.sin(u * 40), seed=6)
    for i, long in ((6, 0.115), (4, 0.085), (2, 0.060)):
        row, nor = K.resample(Gm[i], 40), L.unit(K.resample(Nm[i], 40))
        D.frange_mousse(bag, toile, row + nor * 0.006, long, 10 + i, 'brins_lichen', 0.021)
    # Bandoulière de bocaux
    info = K.strap(bag, 'cuir_bandouliere', toile, [(-0.150, 1.440, 0.06), (-0.120, 1.420, -0.06), (-0.060, 1.330, -0.13), (0.060, 1.140, -0.17), (0.160, 0.990, -0.14), (0.215, 0.920, 0.00), (0.140, 1.000, 0.13), (0.0, 1.190, 0.20), (-0.120, 1.390, 0.17)], 0.034, 0.0085, 0.005, 48, True)
    done = 0
    for q, nq, tq, wq in K.along(info, 0.072, 0.02):
        q, nq = np.asarray(q, float), np.asarray(nq, float)
        if q[2] > -0.05 or q[1] > 1.275 or done >= 4:
            continue
        r = 0.0315 - 0.002 * done
        D.bocal(bag, q + L.unit(nq * (1, 0, 1)) * (r + 0.010) + (0, 0.016, 0), r, 0.078 - 0.005 * done)
        K.dome(bag, 'metal_clou', q + nq * 0.002 + (0, 0.004, 0), nq, 0.0080, 0.6, 7)
        done += 1
    # Carquois : un rouleau de bouleau plein de vesses-de-loup
    axe, talon = np.array([-0.30, 1.0, 0.10]), np.array([0.088, 0.985, 0.262])
    M_ = X.repere((-0.55, 0.05, 0.85), axe)
    s_ = L.Kitbag()
    R.tourne(s_, 'ecorce_bouleau', [(0.068, 0.330), (0.070, 0.322), (0.066, 0.200), (0.063, 0.060), (0.060, 0.004), (0.0, 0.0)], 18, inner=0.0055, warp=lambda a, q, y: (0.003 * math.sin(3 * a), 0.012 * math.sin(2 * a + 1) * (y > 0.3)))
    H.fusionne(bag, s_, talon, M_)
    dans = lambda x, y, z: talon + M_ @ np.array([x, y, z], float)
    for y in (0.050, 0.270):
        r = 0.072
        rng = np.array([dans(r * math.sin(b), y, -r * math.cos(b)) for b in np.arange(18) / 18 * math.tau])
        D.tresse(bag, 'racine_brune', rng, L.unit(rng - dans(0, y, 0)), 0.0062, 6, 4, 34)
    D.frange_mousse(bag, toile, np.array([dans(0.074 * math.sin(b), 0.322, -0.074 * math.cos(b)) for b in np.arange(17) / 17 * math.tau]), 0.060, 31, 'brins_lichen', 0.022, closed=True, back=True)
    for k in range(8):
        a, q = k * 2.399, 0.040 * math.sqrt((k + 0.4) / 8)
        x, z = q * math.sin(a), q * math.cos(a)
        D.fleche_spore(bag, dans(x, 0.030, z), L.unit(M_ @ np.array([x * 4.6, 1.0, z * 4.6])), 0.490 + 0.050 * (k % 3) + 0.045 * (k % 2), 0.0215 - 0.0015 * (k % 3), k, plume=None)
    for s in (-1, 1):
        D.racine(bag, 'racine_brune', pousse(toile, [(s * 0.020 + 0.06, 1.050, 0.225), (s * 0.140, 1.180, 0.200), (s * 0.170, 1.440, 0.060), (s * 0.150, 1.430, -0.070), (s * 0.110, 1.340, -0.130)], 0.020), 0.014, 0.006, 6, 24, 3 + s, 0.12, 2)
    p.bag('torse', bag, 50)
    # Bras : bolets en épaulières, polypores en écailles sur l'avant-bras
    b = L.Kitbag()
    arm = vol['bras']
    ep = np.array([0.036, 0.040, 0.0])
    sur = D.chapeau(b, 'dessus_bolet', 'lueur_bolet', ep, 0.116, 0.078, 6, 0.04, -0.62, 24, 0.035, 0.08, sz=1.05)
    for k in range(6):
        q, n = sur(k * 2.4, 0.25 + 0.09 * k)
        K.dome(b, 'verrue', q - n * 0.003, n, rnd.uniform(0.0075, 0.0130), 0.5, 6, 1)
    D.frange_mousse(b, arm, np.array([H._around(arm, 0.004, a, (0, 0), 0.004) for a in np.linspace(0.1, math.tau, 22)]), 0.090, 23, 'brins_lichen', 0.022)
    D.racines_bras(b, 'racine_brune', arm, -0.115, -0.205, 0.0088, 1.6, n=22, seed=3)
    p.bag('bras_d', b, 50)
    b = L.Kitbag()
    fore = vol['avant']
    for k, (y, r) in enumerate(((-0.070, 0.056), (-0.108, 0.051), (-0.146, 0.045), (-0.180, 0.039))):
        a = 1.30 + 0.16 * (-1) ** k
        K.shelf(b, 'polypore', np.asarray(H._around(fore, y, a, (0, -0.010), -0.002), float), (math.sin(a), 0.10, -math.cos(a)), r, 0.34, 30 + k, 12)
    D.racines_bras(b, 'racine_brune', fore, -0.040, -0.225, 0.0074, 2.2, (0, -0.010), 30, 5, 0.004)
    G.deux_cotes(p, 'avant_bras', b, 50)
    # Jambes : un escalier de polypores autour du tibia, manchon de lichen
    b = L.Kitbag()
    shin = vol['tibia']
    for k in range(5):
        a, y = 0.4 + 1.15 * k, -0.075 - 0.040 * k
        K.shelf(b, 'polypore', np.asarray(H._around(shin, y, a, (0, 0), -0.002), float), (math.sin(a), 0.10, -math.cos(a)), 0.046 - 0.003 * k, 0.32, 50 + k, 11)
    D.frange_mousse(b, shin, np.array([H._around(shin, -0.262, a, (0, 0), 0.006) for a in np.linspace(0, math.tau, 20)[:-1]]), 0.062, 9, 'brins_lichen', 0.021, closed=True)
    D.tresse(b, 'racine_brune', np.array([H._around(shin, -0.262, a, (0, 0), 0.0) for a in np.arange(16) / 16 * math.tau], float), np.array([(math.sin(a), 0, -math.cos(a)) for a in np.arange(16) / 16 * math.tau]), 0.0068, 5, 4, 30)
    p.bag('tibia_d', b, 50)
    # Tête : le coprin, ses mèches et ses coulures ; un champignon au bout du nez
    b = L.Kitbag()
    at, r, haut = (0.0, 1.566, -0.090), 0.236, 0.345
    sur = D.chapeau(b, 'dessus_coprin', 'lueur_lamelles', at, r, haut, 7, 0.10, 0.05, 44, 0.022, 0.050, D.CLOCHE, D.SOUS_CLOCHE, 1.04, ((0.75, 0.13, 0.11), (2.2, 0.20, 0.16), (3.8, 0.14, 0.13), (5.35, 0.16, 0.10)))
    D.meches_coprin(b, 'meche_coprin', sur, ((0.20, 6), (0.33, 10), (0.45, 13), (0.56, 15), (0.66, 17), (0.76, 18), (0.86, 18)), 0.078, 0.050, 5)
    D.coulures(b, 'encre', 'lueur_goutte', sur, 30, 6, (0.012, 0.075), (0.38, 0.24))
    q, n = sur(-0.9, 0.52)
    D.bouquet(b, q - n * 0.008, L.unit(n + (0, 0.5, 0)), 4, 0.026, 21, 0.030)
    K.closed_tube(b, 'lichen_masse', [np.array([0.180 * math.sin(a), 1.572, -0.108 - 0.186 * math.cos(a)]) for a in np.arange(26) / 26 * math.tau], [0.018 + 0.004 * math.sin(5 * a) for a in np.arange(26) / 26 * math.tau], 6, (0, 1.0, 0))
    tip = np.asarray(v.at(*v.nez[-2]), float)
    D.champignon(b, tip + (0.006, 0.020, -0.006), (0.18, 1.0, -0.25), 0.034, 0.0185, 12, sides=12)
    D.champignon(b, tip + (-0.012, 0.018, 0.000), (-0.5, 1.0, -0.15), 0.022, 0.0120, 15, sides=10)
    for s, part in ((1, 0.56), (-1, 0.40), (-1, 0.74)):
        q = v.oreille(s, part, 0.86)
        D.bouquet(b, q - (0, 0.004, 0), (0.2 * s, 1.0, -0.2), 2, 0.018, 30 + s, 0.014)
    p.bag('tete', b, 50)
    # --- Peinture
    o = np.array(G.CENTRE, F)

    def taches(t, q, c, h):                                               # l'encre lui coule sur la figure
        x, y = q[:, 0], q[:, 1]
        run = L.gnoise(np.stack([x * 52, y * 3.0, x * 0], 1).astype(F), 8)
        k = L.step(0.10, 0.34, run) * L.step(-0.02, 0.075, y + 0.09 * L.gnoise(np.stack([x * 40, x * 0, x * 0], 1).astype(F), 4))
        return L.mix(c, (20, 18, 24), np.clip(k, 0, 1) * 0.86), h
    G.peindre(p, v, 'blafarde', (92, 162, 134), 28, 0.35, extra=taches)
    D.matieres(p)
    lichen = ((60, 70, 54), (122, 134, 104), (176, 184, 150))
    p.paint(dessus_coprin=D.coprin_peau(at, haut), lueur_lamelles=D.lamelles(at, r, nombre=54, force=0.80), encre=D.encre_noire, lueur_goutte=lambda t: (L.mix((150, 214, 186), (30, 120, 108), L.step(0.15, 0.7, np.abs(t.S - 0.3))), np.zeros(len(t), F)),
            lamelle_jupe=D.plisse(VENTRE, 0.860, 0.598), cuir_amadou=D.amadou(), cuir_bandouliere=E.cuir((40, 28, 20), (98, 70, 46), width=0.034, seed=3), metal_clou=S.cuivre(4, 0.5, 0.5, 0.5), lichen_masse=lambda t: M.carpet(t, *lichen, seed=5),
            dessus_bolet=D.peau_chapeau(ep, 0.116, (46, 28, 20), (98, 62, 40), (140, 118, 84), 5, 0.0, 0.2, (118, 84, 54)), lueur_bolet=D.lamelles(ep, 0.116, nombre=40, force=0.80), verrue=lambda t: E.drap(t, (120, 104, 80), (184, 170, 140), 6, dirt=0.35))
    p.tile(polypore=T.Swatch(M.cap_tile((56, 36, 28), (150, 104, 64), (206, 190, 158), (176, 160, 130), 6, spots=0, bands=0.34), 0.15, 0.22, 1.2, unit=True),
           brins_lichen=T.Swatch(M.strand_tile(*lichen, 7, 26, wave=0.07, gap=0.5), 0.12, 0.08, 1.0, unit=True),
           meche_coprin=T.Swatch(M.strand_tile((120, 88, 60), (168, 150, 120), (196, 186, 160), 8, 18, wave=0.04, gap=0.25), 0.08, 0.05, 1.0, unit=True))
    p.finesse('tete_dessus_coprin', 1.2)
    return p, D.arc_racine(), None



def trois():
    """Le tireur aveugle : né au fond des galeries, il vise à l'oreille comme ses chauves-souris.
    Deux cristaux cousus sur son bandeau, oreilles dressées, ailes en cape, perchoir dans le dos,
    arc fait des os d'une aile."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(193)
    v = G.Tete(largeur=0.92, crane=0.94, machoire=0.92, menton=0.90, galoche=0.2, joues=-0.25, pommettes=1.10, arcade=1.1, leve=1.05, tombe=0.0, oreille=0.92, oreille_haut=1.42, sourire=0.95, gueule=0.85, nez=0.26, nez_gros=1.25, crochu=0.0, bosse=0.0, oeil=0.9, verrues=3, dechire=((-1, 0.60, 1.0, 0.018), (1, 0.42, 1.0, 0.013)), seed=193)
    vol = G.nu(p, v, ventre=0.62, maigre=0.95, bosse=1.10, gros=0.95, dents=dict(haut=8, bas=9, seed=7, manque=0.12))
    trunk = vol['tronc']
    # Gilet de poil, jupon de toile noire
    poil = lambda q, n: 0.0060 * L.fbm(q * np.array([1, 0.4, 1], F), 34, 3, 5) + 0.0040 * L.gnoise(q * np.array([120, 30, 120], F), 6)
    toile, ou = gilet(p, trunk, poil, 'poil_gilet', (1800, 480), 0.0130, bras=0.248, cou=(0.158, 0.150))
    ob, sac = jupon(trunk, 0.612, (0.254, 0.228), 9, 0.012, 0.050, 17, mat='toile_noire', tris=900)
    p.put('bassin', ob)
    low = L.Kitbag()
    B.ceinture(p, sac, 0.856, 0.056, tilt=0.030, bag=low, a=0.0, boucle=(0.070, 0.066), lift=0.007)
    fil = lambda a: 0.856 - 0.030 * math.cos(a) - 0.016
    n = 15
    for k in range(n):                                                    # lanières ; un éclat de cristal au bout d'une sur deux
        a = math.tau * (k + 0.5) / n
        lng = 0.190 + 0.045 * rnd.random() + 0.03 * (k % 2)
        Gp, Np = H.pan(low, 'cuir_laniere', sac, a, fil(a), fil(a) - lng, 0.070, 0.014 + 0.005 * (k % 2), 0.040, 6, 3, 0.0068, 0.006, 0.82, 0.010, 40 + k, VENTRE, point=0.026)
        q, nq = Gp[-2, 1], Np[-2, 1]
        K.dome(low, 'metal_fers', q + nq * 0.004, nq, 0.0082, 0.6, 7)
        if k % 2 == 0:
            N.cristal(low, 'lueur_cristal', Gp[-1, 1] + nq * 0.004 + (0, 0.030, 0), (0, -1.0, 0), 0.072, 0.0105, 90 + k, 6, 0.40, 0.4)
            K.closed_tube(low, 'corde', [Gp[-1, 1] + nq * (0.004 + 0.0125 * math.cos(b)) + np.cross(nq, (0, 1.0, 0)) * 0.0135 * math.sin(b) + (0, 0.008, 0) for b in np.arange(9) / 9 * math.tau], 0.0036, 4, (0, 1.0, 0))
    B.bourse(p, 'bassin', *_attache(sac, fil(0.90), 0.90, 0.016), size=1.05, seed=4)
    q, out = _attache(sac, fil(-0.92), -0.92, 0.034)                       # crâne de chauve-souris et cordelette
    s_ = X.crane('crane', 'os_clair', 420, q + (0, -0.052, 0), X.repere(out), 0.62)
    p.put('bassin', s_)
    K.rope(low, 'corde', [q + (0, 0.010, 0), q + (0, -0.030, 0)], 0.0036, 4, sides=4)
    p.bag('bassin', low, 46)
    # Corset de cuir noir, baleines d'os, lacé devant
    tour = lambda q: np.arctan2(q[:, 0], VENTRE[1] - q[:, 2])
    haut_ = lambda a: 1.108 - 0.040 * np.cos(a) + 0.016 * np.cos(3 * a)
    cotes = lambda q, n: 0.0030 * np.exp(-(((tour(q) / 0.45 + 0.5) % 1.0 - 0.5) / 0.11) ** 2) + 0.0016 * L.gnoise(q * np.array([30, 90, 30], F), 7) - 0.0050 * np.exp(-(q[:, 0] / 0.0075) ** 2) * (q[:, 2] < 0)
    ob, serre = H.couche(toile, lambda q: np.minimum(q[:, 1] - 0.878, haut_(tour(q)) - q[:, 1]) / 0.006, 0.0085, 'corset', 'cuir_corset', 1150, cotes, lo=(-0.32, 0.86, -0.36), hi=(0.32, 1.20, 0.30), cadre=True)
    p.put('torse', ob)
    p.cache('gilet_haut', lambda q: (q[:, 1] > 0.890) & (q[:, 1] < 1.050))
    p.cache('gilet_bas', lambda q: q[:, 1] > 0.890)
    # Cape : deux ailes repliées, les doigts en éventail
    bag, voile = L.Kitbag(), L.Kitbag()
    for s in (-1, 1):
        bases = [(s * 0.225, 1.430, 0.070), (s * 0.205, 1.440, 0.120), (s * 0.165, 1.450, 0.165), (s * 0.110, 1.448, 0.195), (s * 0.045, 1.440, 0.212)]
        tips = [(s * 0.405, 1.020, 0.150), (s * 0.375, 0.830, 0.235), (s * 0.270, 0.690, 0.310), (s * 0.140, 0.665, 0.345), (s * 0.022, 0.790, 0.335)]
        H.fusionne(bag, K.fin(voile, 'membrane', 'os_cape', bases, tips, (s * 0.35, 0.10, 1.0), 0.17, 0.004, 0.05, 0.0100, 8, 0.085, 6, 0.4, 5 + s))
        poignet = np.array([s * 0.232, 1.452, 0.060])                      # le pouce griffu fait agrafe d'épaule
        L.tube(bag, 'os_cape', [(s * 0.045, 1.448, 0.206), (s * 0.140, 1.470, 0.150), poignet], [0.0120, 0.0135, 0.0165], 7, n=9)
        L.tube(bag, 'griffe', [poignet, poignet + (s * 0.014, 0.030, -0.020), poignet + (s * 0.006, 0.040, -0.052), poignet + (-s * 0.004, 0.024, -0.074)], [0.0130, 0.0100, 0.0062, 0.0010], 7, n=9)
    for k in range(6):                                                    # laçage du corset
        y = 1.050 - 0.030 * k
        for e in (-1, 1):
            P = [np.asarray(serre.front(x, y + e * x * 0.40), float) for x in (-0.030, 0.0, 0.030)]
            L.tube(bag, 'corde', [P[0] + (0, 0, 0.001), P[1] + (0, 0, -0.007), P[2] + (0, 0, 0.001)], 0.0040, 4, n=5)
            K.dome(bag, 'metal_fers', P[1 + e], serre.normal(P[1 + e][None])[0], 0.0066, 0.5, 6, 1)
    # Col de poil, collier de dents
    ring = np.array([H._around(toile, 1.418 - 0.036 * math.cos(a), a, (0, -0.02), 0.010) for a in np.arange(44) / 44 * math.tau], float)
    nor = L.unit((ring - (0, 0, -0.02)) * (1, 0, 1))
    for k, long in ((0, 0.066), (1, 0.052)):
        B.ourlet_fourrure(bag, 'poil_col', np.concatenate([ring, ring[:1]]) + (0, 0.020 * k, 0), L.unit(np.concatenate([nor, nor[:1]]) * 0.70 + (0, -0.70, 0)), long, 0.0195, 50 + k, rows=2 - k)
    neck = np.array([H._around(toile, 1.290 - 0.032 * math.cos(a * 2.0), a, VENTRE, 0.012) for a in np.linspace(-0.72, 0.72, 13)], float)
    K.rope(bag, 'corde', neck, 0.0040, 24, sides=4)
    for k in range(1, 12, 2):
        q = neck[k]
        n_ = L.unit(q * (1, 0, 1) - (0, 0, VENTRE[1]))
        if k == 5 or k == 7:
            continue
        L.tube(bag, 'os_clair', [q + n_ * 0.003, q + n_ * 0.011 + (0, -0.024, 0), q + n_ * 0.004 + (0, -0.050, 0)], [0.0082, 0.0062, 0.0008], 6, n=6, flat=0.65, up=n_)
    q = neck[6]
    n_ = L.unit(q * (1, 0, 1) - (0, 0, VENTRE[1]))
    N.cristal(bag, 'lueur_cristal', q + n_ * 0.010 + (0, 0.012, 0), (0, -1.0, 0), 0.095, 0.0155, 7, 6, 0.45, 0.3)
    for y in (0.004, -0.008):
        K.closed_tube(bag, 'metal_fil', [q + n_ * (0.010 + 0.018 * math.cos(b)) + np.cross(n_, (0, 1.0, 0)) * 0.018 * math.sin(b) + (0, y, 0) for b in np.arange(10) / 10 * math.tau], 0.0032, 4, (0, 1.0, 0))
    # Perchoir : une perche, sa barre, trois bêtes qui dorment, une cage de cristal
    foot, top = np.array([-0.085, 0.900, 0.250]), np.array([-0.120, 1.915, 0.300])
    L.tube(bag, 'bois_manche', [foot, (foot + top) / 2 + (0.010, 0, 0.004), top], [0.0165, 0.0145, 0.0135], 7, n=9)
    barre = lambda x: np.array([x, 1.862 - 0.10 * (x + 0.12), 0.300 + 0.02 * math.sin(x * 9)])
    L.tube(bag, 'bois_manche', [barre(x) for x in (-0.440, -0.300, -0.120, 0.060, 0.215)], [0.0095, 0.0115, 0.0125, 0.0112, 0.0090], 7, n=13)
    a = np.linspace(0, 3 * math.tau, 26)
    K.rope(bag, 'corde', [barre(-0.12) + (0.017 * math.sin(z) * 1.1 + 0.012 * math.cos(z * 0.5), 0.018 * math.cos(z * 0.5 + 0.4), -0.019 * math.cos(z)) for z in a], 0.0052, 26, sides=4)
    for k, (x, big, awake) in enumerate(((-0.392, 1.06, False), (-0.262, 1.20, True), (0.012, 1.02, False))):
        N.chauve_souris(p, 'torse', bag, barre(x) + (0, -0.018, 0), (0.18 - 0.10 * k, 0, -1.0), big, 5 + k, awake)
    N.cage(bag, 'metal_fil', 'lueur_cristal', barre(0.172) + (0, -0.026, 0), 0.040, 0.112)
    for y in (1.020, 1.250):                                               # la perche est liée au harnais
        q = foot + (top - foot) * (y - foot[1]) / (top - foot)[1]
        K.closed_tube(bag, 'cuir_lacet', [q + (0.024 * math.sin(b), 0, -0.024 * math.cos(b)) for b in np.arange(12) / 12 * math.tau], 0.0075, 5, (0, 1.0, 0))
    for s in (-1, 1):
        K.strap(bag, 'cuir_lacet', toile, [(-0.090, 1.050, 0.20), (s * 0.110 - 0.02, 1.200, 0.21), (s * 0.170, 1.440, 0.06), (s * 0.130, 1.400, -0.09), (s * 0.100, 1.240, -0.14), (s * 0.170, 1.050, -0.10), (s * 0.205, 0.980, 0.03)], 0.034, 0.0080, 0.006, 40)
    # Carquois de cuir et ses flèches de cristal
    axe, talon = np.array([0.42, 1.0, 0.06]), np.array([-0.020, 1.030, 0.345])
    M_ = X.repere((0.1, 0.0, 1.0), axe)
    s_ = L.Kitbag()
    R.tourne(s_, 'cuir_laniere', [(0.060, 0.330), (0.063, 0.322), (0.057, 0.200), (0.052, 0.060), (0.048, 0.004), (0.0, 0.0)], 16, inner=0.0055)
    H.fusionne(bag, s_, talon, M_)
    dans = lambda x, y, z: talon + M_ @ np.array([x, y, z], float)
    for y, r in ((0.050, 0.0545), (0.180, 0.0590), (0.318, 0.0655)):
        K.closed_tube(bag, 'cuir_lacet', [dans(r * math.sin(b), y, -r * math.cos(b)) for b in np.arange(16) / 16 * math.tau], 0.0060, 5, axe)
    for k in range(7):
        a_, q = k * 2.399, 0.034 * math.sqrt((k + 0.4) / 7)
        x, z = q * math.sin(a_), q * math.cos(a_)
        N.fleche_cristal(bag, dans(x, 0.030, z), L.unit(M_ @ np.array([x * 4.6, 1.0, z * 4.6])), 0.415 + 0.045 * (k % 3) + 0.040 * (k % 2), 0.080, 0.0130, k, plume=None)
    p.bag('torse', bag, 38)
    p.bag('torse', voile, 75, False)
    # Bras : poil aux épaules, lanières ; brassard d'os
    b = L.Kitbag()
    arm = vol['bras']
    for k, (y, long) in enumerate(((0.040, 0.075), (0.004, 0.080), (-0.034, 0.070))):
        row = np.array([H._around(arm, y, a, (0, 0), 0.004) for a in np.linspace(0, math.tau, 20)], float)
        B.ourlet_fourrure(b, 'poil_col', row, L.unit(row * (1, 0, 1) * 6 + (0, -0.9, 0)), long, 0.0200, 60 + k, rows=1)
    K.coil(b, 'cuir_lacet', arm, -0.120, -0.200, 3.2, 0.0070, 40, sides=4)
    p.bag('bras_d', b, 46)
    b = L.Kitbag()
    fore = vol['avant']
    H.fut(b, 'cuir_laniere', fore, (-0.052, -0.100, -0.160, -0.212), 16, 0.009, (0, -0.010), 0.0055, 0.0040, 'cuir_lacet')
    for k, a in enumerate((0.75, 1.25, 1.75, 2.25)):                        # os de doigts liés sur le cuir
        P = np.array([H._around(fore, y, a, (0, -0.010), 0.0215) for y in (-0.050, -0.090, -0.135, -0.180, -0.216)], float)
        L.tube(b, 'os_clair', P, [0.0080, 0.0056, 0.0052, 0.0056, 0.0078], 6, n=9)
    for y in (-0.080, -0.186):
        K.closed_tube(b, 'corde', [np.asarray(H._around(fore, y, a, (0, -0.010), 0.0275 if 0.5 < a < 2.5 else 0.0190), float) for a in np.arange(20) / 20 * math.tau], 0.0050, 4, (0, 1.0, 0))
    G.deux_cotes(p, 'avant_bras', b, 46)
    # Jambes : guêtres de poil, éperon de cristal au genou
    shin = vol['tibia']
    p.put('tibia_d', H.couche(shin, lambda q: np.minimum(-0.080 - q[:, 1], q[:, 1] + 0.300) / 0.008, 0.0120, 'guetre', 'poil_guetre', 520, lambda q, n: 0.0050 * L.gnoise(q * np.array([110, 30, 110], F), 8))[0])
    b = L.Kitbag()
    K.coil(b, 'cuir_lacet', shin, -0.095, -0.285, 4.2, 0.0068, 54, sides=4, lift=0.012)
    s_ = L.Kitbag()
    R.tourne(s_, 'cuir_laniere', [(0.0, 0.030), (0.022, 0.027), (0.040, 0.015), (0.050, -0.002), (0.052, -0.012)], 14, (0, 0, 0), 1.0, 1.25, 0.0060)
    H.fusionne(b, s_, (0, 0.000, -0.040), U.vers((0, 0.08, -1.0)))
    N.cristal(b, 'lueur_cristal', (0, 0.004, -0.062), (0, 0.35, -1.0), 0.052, 0.0135, 77, 6, 0.42, 0.4)
    p.bag('tibia_d', b, 42)
    # Tête : bandeau, deux cristaux pour yeux, crête de crins, canines, anneaux
    b = L.Kitbag()
    os_ = v.casque(0.0060)
    ex, ey, ef, er = v.oeil
    c0 = G.CENTRE[1]
    tour = lambda q: np.arctan2(q[:, 0], G.CENTRE[2] + 0.02 - q[:, 2])
    milieu = lambda a: np.interp(np.abs(a), (0, 0.35, 0.8, 1.5, 2.4, math.pi), (c0 + 0.018, c0 + 0.021, c0 + 0.036, c0 + 0.082, c0 + 0.074, c0 + 0.062)).astype(F)
    plis_ = lambda q, n: 0.0022 * np.sin((q[:, 1] - milieu(tour(q))) * 310 + 3.0 * L.gnoise(q * np.array([16, 16, 16], F), 5)) + 0.0016 * L.gnoise(q * F(60), 6)
    ob, tissu = H.couche(os_, lambda q: (0.036 + 0.004 * np.sin(5 * tour(q)) - np.abs(q[:, 1] - milieu(tour(q)))) / 0.007, 0.0075, 'bandeau', 'etoffe_bandeau', 900, plis_)
    p.put('tete', ob)
    for s, r in ((-1, 0.030), (1, 0.0265)):
        q = np.asarray(tissu.front(s * ex, c0 + ey + 0.004), float)
        n_ = L.unit(np.array([s * 0.26, 0.05, -1.0]))
        k_ = L.Kitbag()
        R.tourne(k_, 'metal_fers', [(r * 0.98, 0.016), (r * 1.10, 0.018), (r * 1.26, 0.012), (r * 1.34, 0.001), (r * 1.34, -0.006)], 16, inner=0.0040)
        H.fusionne(b, k_, q + n_ * 0.002, U.vers(n_))
        N.cristal(b, 'lueur_cristal', q - n_ * 0.002, n_, 0.040, r * 1.02, 30 + s, 8, 0.52, 0.15)
        for a in np.arange(6) / 6 * math.tau + 0.3:                         # gros points de couture
            d = U.vers(n_) @ np.array([math.sin(a), 0, -math.cos(a)])
            L.tube(b, 'corde', [q + n_ * 0.008 + d * r * 1.24, q + n_ * 0.010 + d * r * 1.44, q - n_ * 0.004 + d * r * 1.70], [0.0024, 0.0030, 0.0020], 4, n=4)
    knot = np.asarray(tissu.around(c0 + 0.062, math.pi, (0, G.CENTRE[2])), float)
    K.ball(b, 'etoffe_bandeau', knot + (0, 0, 0.014), 0.022, (0, 0, 1.0), 5, 9, 0.8)
    for s in (-1, 1):
        P = [knot + (0, 0, 0.014), knot + (s * 0.030, -0.030, 0.038), knot + (s * 0.046, -0.095, 0.050), knot + (s * 0.066, -0.170, 0.044)]
        H.coque(b, 'etoffe_bandeau', np.array([[np.asarray(q) + (e * (0.010 + 0.020 * min(i, 2) / 2), 0, 0.004 * math.sin(i * 2 + e)) for e in (-1, 0, 1)] for i, q in enumerate(P)]), 0.0040, np.broadcast_to(np.array([0, 0, 1.0]), (4, 3, 3)))
    for k in range(22):                                                    # crête de crins raides, du front à la nuque
        t = k / 21
        a = 0.42 + 2.05 * t
        d = np.array([0, math.sin(a), -math.cos(a)])
        q = os_.cast(np.array([rnd.uniform(-0.010, 0.010), c0 + 0.02, G.CENTRE[2] + 0.02]) + d * 0.5, -d)
        if q is None:
            continue
        q = np.asarray(q, float)
        ln = (0.075 + 0.055 * math.sin(math.pi * t)) * rnd.uniform(0.85, 1.15)
        w = L.unit(d + np.array([rnd.uniform(-0.18, 0.18), 0, 0.30]))
        for e in (-0.5, 0.5):
            K.lame(b, 'poil_crete', np.array([q - d * 0.006, q + w * ln * 0.4, q + w * ln * 0.8 + (e * 0.006, 0, 0.006), q + w * ln + (e * 0.012, 0, 0.014)]), np.array([0.010, 0.0125, 0.0075, 0.0008]), np.repeat(np.array([[e * 2.0, 0.0, 0.3]]), 4, 0), 0.3, rnd, True)
    line = L.spline(np.array([v.at(*q) for q in v.fente], float), 61)
    for s in (-1, 1):                                                       # longues canines du haut
        i = 30 + s * 9
        q = line[i] + (0, v.baille + 0.003, 0.002)
        L.tube(b, 'dent_gob', [q, q + (0, -0.020, -0.006), q + (0, -0.044, 0.000)], [0.0082, 0.0066, 0.0008], 7, n=6)
    for s, part, e in ((-1, 0.36, 0.90), (-1, 0.48, 0.90), (1, 0.62, 0.88), (1, 0.30, -0.88)):
        X.anneau(b, 'metal_laiton', v.oreille(s, part, e) + np.array([0, 0.004 * e, 0]), 0.0135, 0.0030, (1.0, 0.2, 0.3), 12, 5)
    q = v.oreille(1, 0.30, -0.88) + np.array([0, -0.014, 0])
    N.cristal(b, 'lueur_cristal', q, (0, -1.0, 0), 0.050, 0.0080, 71, 6, 0.45, 0.3)
    p.bag('tete', b, 40)
    # --- Peinture
    G.peindre(p, v, 'terre', (150, 110, 60), 38, 0.55)
    N.matieres(p)
    N.ailes(p)
    p.paint(poil_gilet=N.fourrure_rat((24, 21, 22), (66, 56, 52), (118, 102, 90), (0, -1.0, 0), 6), poil_guetre=N.fourrure_rat((24, 21, 22), (62, 52, 48), (110, 94, 82), (0, -1.0, 0), 8), toile_noire=toile_de_sac((28, 26, 30), (70, 66, 70), 7, mud=(0.74, 0.58)), cuir_laniere=E.lisse(N.cuir_mineur((40, 29, 25), (98, 72, 54), 4), 0.45),
            cuir_lacet=E.cuir((26, 20, 17), (72, 54, 40), seed=5), cuir_ceinture=E.cuir((28, 21, 17), (78, 56, 40), width=0.056, seed=6), cuir_corset=E.lisse(N.cuir_mineur((26, 22, 24), (70, 58, 60), 9), 0.35), cuir_bourse=E.cuir((40, 29, 22), (96, 70, 48), seed=7), etoffe_bandeau=N.bandeau_uses(), os_clair=lambda t: M.ossuary(t, (92, 82, 62), (160, 148, 122), 4, crack=0.6), bois_manche=lambda t: M.timber(t, (44, 32, 24), (96, 74, 54), 4, rings=70.0),
            os_cape=lambda t: M.ossuary(t, (64, 50, 46), (124, 100, 86), 5, crack=0.4), metal_fers=acier(0.45, 0.6, 4), metal_fil=acier(0.25, 0.9, 6), metal_boucle=lambda t: E.laiton(t, seed=3), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.25))
    p.tile(poil_crete=T.Swatch(M.strand_tile((18, 16, 19), (56, 46, 50), (112, 92, 96), 9, 22, wave=0.02, gap=0.4), 0.075, 0.03, 1.0, unit=True))
    p.finesse('torse_lueur_cristal', 1.2)
    p.finesse('tete_lueur_cristal', 1.6)
    return p, N.arc_aile(), None


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE](), tete=1.50)
