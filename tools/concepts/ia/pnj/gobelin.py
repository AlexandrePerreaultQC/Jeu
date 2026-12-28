"""PNJ 18, gobelin : trois propositions d'Opus.
18.1 Le ferrailleur ; 18.2 Le champignonneur ; 18.3 Le rat des galeries.
Le gobelin archer (19) et le chef gobelin (20) du même numéro sont de la même bande."""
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
import poils as W
import sousbois as D
import teintes as E
from bandit import acier, bandelettes, sous, toile_de_sac
from chef_bandits import pousse

VENTRE = (0.0, -0.045)      # l'axe des jupes : un gobelin porte son ventre en avant


def jupon(tronc, bas=0.600, r1=(0.275, 0.245), plis=10, creux=0.014, dents=0.050, seed=5, haut=0.868, devant=0.034, epais=0.008, name='jupon', mat='toile_sac', tris=1500, slit=0.0, froisse=0.0070, r0=(0.205, 0.178)):
    """Jupe courte sous le ventre ; son bord du haut descend devant. Rend (objet, volume)."""
    f = B.jupe(tronc.copy(), haut + 0.010, bas, r0, r1, plis, creux, seed, slit=slit, jag=dents, zc=VENTRE[1])
    bord = lambda q: haut - devant * L.step(0.05, -0.14, q[:, 2])
    return H.couche(f, lambda q: (bord(q) - q[:, 1]) / 0.010, epais, name, mat, tris, B.froisse((0.1, -1, 0.1), froisse, 8, seed), weight=sous(bas, 0.225))


def suspendre(bag, field, y, a, objet, long, lift=0.014, tour=0.0, scale=1.0, bas=None):
    """Pend un objet modelé tête en bas (origine à l'attache) contre une jupe, en suivant sa pente."""
    w = np.array([math.sin(a), 0, -math.cos(a)])
    top = H._around(field, y, a, VENTRE, lift)
    low = H._around(field, y - long * scale * 0.85, a, VENTRE, lift if bas is None else bas)
    up = L.unit(np.asarray(top, float) - np.asarray(low, float))
    n = L.unit(w - up * (w @ up))
    s = L.Kitbag()
    objet(s)
    M_ = X.repere(n, up) @ L.turn(0, 0, tour)
    H.fusionne(bag, s, top, M_, scale)
    return np.asarray(top, float), n


def deux_bouts(bag, mat, noeud, field, ends, large=0.062, lift=0.012, seed=1):
    """Les deux bouts d'un foulard qui pendent d'un nœud contre le corps."""
    rnd = np.random.default_rng(seed)
    for k, (dx, long) in enumerate(ends):
        rows = []
        for t in np.linspace(0, 1, 6):
            w = large * (0.42 + 0.58 * min(1.0, t * 2.2))
            row = []
            for e in (-1, -0.35, 0.35, 1):
                x = noeud[0] + dx * t + e * w / 2
                y = noeud[1] - long * t + 0.006 * math.sin(e * 3 + k) * t
                q = field.front(x, y) if field is not None else None
                z = min(float(q[2]) if q is not None else noeud[2], noeud[2] + 0.030 * t) - lift - 0.005 * math.sin(e * 2.6 + 4 * t + k)
                row.append((x, y, min(z, noeud[2] + 0.02 * t)))
            rows.append(row)
        Q_ = np.array(rows)
        H.coque(bag, mat, Q_, 0.0045, np.broadcast_to(np.array([0, 0, -1.0]), Q_.shape))


def un():
    """Le ferrailleur : il a vidé la cuisine d'une auberge et se bat dedans. Passoire en casque,
    poêle en cuirasse, jupe de couverts, râpes aux poignets, marmite sur le dos ; sa lanterne est
    une râpe où brûle une chandelle, pendue au bout d'une louche."""
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(181)
    v = G.Tete(leve=-0.55, tombe=0.45, oreille=1.02, sourire=1.2, gueule=0.75, nez=1.0, nez_gros=1.05, dechire=((1, 0.62, 1.0, 0.016), (-1, 0.80, -1.0, 0.012)), verrues=7, seed=181)
    vol = G.nu(p, v, ventre=1.12, maigre=0.45, bosse=0.9, dents=dict(seed=4, manque=0.16))
    trunk = vol['tronc']
    ob, sac = jupon(trunk, 0.590, seed=5)
    p.put('bassin', ob)
    # Bassin : ceinture sous le ventre, couverts tout autour, torchon devant
    low = L.Kitbag()
    info = B.ceinture(p, sac, 0.856, 0.046, tilt=0.030, bag=low, a=0.30, boucle=(0.058, 0.054), lift=0.005)
    fil = lambda a: 0.856 - 0.030 * math.cos(a) - 0.014
    pieces = (lambda s: U.cuillere(s, 'metal_couvert', 0.165, 0.038), lambda s: U.fourchette(s, 'metal_couvert', 0.172, 0.028), lambda s: U.couteau_table(s, 'metal_couvert', 'bois_manche', 0.185, 0.024), lambda s: U.fourchette(s, 'metal_cuivre', 0.150, 0.026, 3), lambda s: U.cuillere(s, 'metal_cuivre', 0.150, 0.044))
    n = 19
    for k in range(n):
        a = 0.46 + (math.tau - 0.92) * k / (n - 1)
        top, out = suspendre(low, sac, fil(a), a, pieces[(k * 2 + k // 5) % 5], 0.165, 0.017, rnd.uniform(-0.10, 0.10), 0.98 + 0.10 * (k % 2))
        X.anneau(low, 'metal_fers', top + (0, 0.004, 0) + out * 0.002, 0.0085, 0.0021, np.cross(out, (0, 1.0, 0)), 8, 4)
    H.pan(low, 'etoffe_tablier', sac, 0.02, 0.822, 0.612, 0.150, 0.016, 0.030, 7, 5, 0.0050, 0.007, 1.10, 0.0, 3, VENTRE)
    p.bag('bassin', low, 48)
    # Torse : la poêle en plastron, ses sangles, le foulard à carreaux
    bag = L.Kitbag()
    c, axe = np.array([0.0, 1.216, -0.158]), L.unit(np.array([0.06, 0.24, -1.0]))
    U.poele(bag, 'metal_poele', c, axe, (-0.86, 0.50, 0), 0.136, 0.036, 0.150)
    for s in (-1, 1):
        info = K.strap(bag, 'cuir_sangle', trunk, [(s * 0.075, 1.320, -0.14), (s * 0.135, 1.420, -0.10), (s * 0.170, 1.465, 0.00), (s * 0.140, 1.400, 0.17), (-s * 0.010, 1.200, 0.20), (-s * 0.150, 1.060, 0.12)], 0.034, 0.0075, 0.003, 30)
        k = 3
        K.buckle(bag, 'metal_boucle', info[0][k] + info[1][k] * 0.004, info[1][k], info[2][k], 0.044, 0.040, 0.0046)
        K.strap(bag, 'cuir_sangle', trunk, [(s * 0.095, 1.150, -0.15), (s * 0.170, 1.135, -0.06), (s * 0.170, 1.130, 0.06), (0.0, 1.150, 0.17)], 0.028, 0.0070, 0.003, 22)
    scarf, tour = S.echarpe('foulard', 'etoffe_torchon', (0, 1.412, -0.036), (0.146, 0.140), 0.031, 1, 3, 620, 0.040, 0.030)
    p.put('torse', scarf)
    knot = np.array([-0.096, 1.366, -0.172])
    K.ball(bag, 'etoffe_torchon', knot, 0.026, (0.3, 0.2, -1.0), 5, 9, 0.8)
    deux_bouts(bag, 'etoffe_tablier', knot, trunk, ((-0.050, 0.150), (0.012, 0.185)), 0.066, 0.010, 4)
    # Dos : la marmite et son fourbi, la louche qui porte la lanterne
    m0 = np.array([0.020, 0.985, 0.292])
    U.marmite(bag, 'metal_marmite', m0, 0.122, 0.190, 24, pente=0.10)
    for s in (-1, 1):   # bretelles
        K.strap(bag, 'cuir_sangle', H.union(trunk), [(s * 0.165, 1.440, 0.06), (s * 0.150, 1.330, 0.20), (s * 0.120, 1.200, 0.21), (s * 0.115, 1.120, 0.20)], 0.026, 0.0070, 0.010, 16)
    L.tube(bag, 'bois_manche', [m0 + (0.06, 0.12, 0.00), m0 + (0.10, 0.24, 0.015), m0 + (0.118, 0.300, 0.020)], [0.012, 0.012, 0.013], 7, n=4)     # rouleau à pâte
    d = L.unit(np.array([0.058, 0.18, 0.02]))
    L.tube(bag, 'bois_manche', [m0 + (0.112, 0.285, 0.020), m0 + np.array([0.112, 0.285, 0.020]) + d * 0.012, m0 + np.array([0.112, 0.285, 0.020]) + d * 0.150, m0 + np.array([0.112, 0.285, 0.020]) + d * 0.162], [0.012, 0.030, 0.030, 0.012], 9, n=0)
    L.tube(bag, 'bois_manche', [m0 + np.array([0.112, 0.285, 0.020]) + d * 0.160, m0 + np.array([0.112, 0.285, 0.020]) + d * 0.215], [0.011, 0.014], 7, n=0)
    w0, wd = m0 + (-0.010, 0.13, 0.055), L.unit(np.array([-0.06, 1.0, 0.30]))                             # fouet de cuisine
    L.tube(bag, 'metal_couvert', [w0, w0 + wd * 0.13], [0.0085, 0.0070], 7, n=2)
    wx, wz = L.unit(np.cross(wd, (0, 0, 1.0))), None
    wz = np.cross(wx, wd)
    for k in range(4):
        q = wx * math.cos(k * math.pi / 4) + wz * math.sin(k * math.pi / 4)
        L.tube(bag, 'metal_couvert', [w0 + wd * 0.125, w0 + wd * 0.180 + q * 0.030, w0 + wd * 0.235 + q * 0.038, w0 + wd * 0.272, w0 + wd * 0.235 - q * 0.038, w0 + wd * 0.180 - q * 0.030, w0 + wd * 0.125], 0.0024, 4, n=15)
    for k, (dx, dz, ln, tilt) in enumerate(((0.030, -0.030, 0.23, 0.10), (-0.045, -0.040, 0.20, -0.22))):   # cuiller de bois, fourchette à rôtir
        s_ = L.Kitbag()
        U.cuillere(s_, 'bois_manche', ln, 0.052) if k == 0 else U.fourchette(s_, 'metal_fers', ln, 0.040, 2, 0.016)
        H.fusionne(bag, s_, m0 + (dx, 0.10, dz), X.repere((0, 0, 1.0), (0.05, -1.0, 0.1)) @ L.turn(0, 0, tilt), 1.0)
    pole = [m0 + (-0.060, 0.080, 0.010), m0 + (-0.110, 0.290, 0.004), (-0.190, 1.520, 0.255), (-0.282, 1.790, 0.170), (-0.346, 1.880, 0.050), (-0.360, 1.862, -0.040), (-0.352, 1.822, -0.056), (-0.340, 1.836, -0.074)]
    L.tube(bag, 'metal_couvert', pole, [0.0135, 0.0115, 0.0100, 0.0092, 0.0088, 0.0080, 0.0070, 0.0050], 7, n=26, flat=0.62)
    for y in (0.10, 0.20):
        a = np.linspace(0, 2.6 * math.tau, 20)
        q = m0 + (-0.060 - 0.05 * (y - 0.08) / 0.21, y + 0.008, 0.008)
        K.rope(bag, 'corde', [q + (0.0175 * math.cos(b), 0.012 * j / 19, 0.0175 * math.sin(b)) for j, b in enumerate(a)], 0.0046, 20, sides=4)
    lampe = np.array([-0.353, 1.816, -0.058])
    U.lanterne_rape(bag, 'lueur_rape', 'metal_fers', lampe, 0.056, 0.146, 0.5)
    p.bag('torse', bag, 46)
    # Bras : couvercles en épaulières, râpes en canons
    b = L.Kitbag()
    out = L.unit(np.array([0.74, 0.67, 0.0]))
    U.couvercle(b, 'metal_cuivre', 'bois_manche', out * 0.050, out, (0, 1, 0), 1.02, 26)
    K.coil(b, 'cuir_sangle', vol['bras'], -0.105, -0.135, 2.0, 0.0080, 26, sides=5)
    p.bag('bras_d', b, 46)
    b = L.Kitbag()
    U.rape(b, 'metal_rape', 'metal_dent', 'metal_fers', vol['avant'], (-0.052, -0.105, -0.165, -0.215), 0.012, (0, -0.008), 5, 9)
    G.deux_cotes(p, 'avant_bras', b, 46)
    # Jambes : louches aux genoux, chiffons aux tibias
    b = L.Kitbag()
    s_ = L.Kitbag()
    R.tourne(s_, 'metal_cuivre', [(0.0, 0.032), (0.020, 0.030), (0.040, 0.018), (0.052, 0.002), (0.058, 0.000), (0.058, -0.005)], 18, inner=0.0030)
    H.fusionne(b, s_, (0, 0.004, -0.050), U.vers((0, 0.10, -1.0)))
    for y in (0.022, -0.020):
        K.coil(b, 'cuir_sangle', vol['tibia'], y, y, 1.02, 0.0062, 16, sides=4)
    p.bag('tibia_d', b, 46)
    p.put('tibia_d', H.couche(vol['tibia'], lambda q: np.minimum(-0.088 - q[:, 1], q[:, 1] + 0.312) / 0.008, 0.0075, 'bandes', 'toile_bande', 420, B.froisse((1.0, 0.25, 0.0), 0.0045, 14, 6))[0])
    # Tête : passoire sur un bourrelet de chiffon, fourchettes plantées, anneau et petite cuiller
    b = L.Kitbag()
    at = (0.004, 1.584, -0.108)
    place = U.passoire(b, 'metal_passoire', 'metal_cuivre', at, (0.96, 1.02), 34, 0.085)
    M_ = L.turn(0.085, 0, 0)
    K.closed_tube(b, 'etoffe_chiffon', [np.asarray(at) + M_ @ np.array([0.188 * math.sin(a), -0.014 + 0.004 * math.sin(5 * a), -0.198 * math.cos(a)]) for a in np.arange(30) / 30 * math.tau], [0.0185 + 0.0030 * math.sin(7 * a) for a in np.arange(30) / 30 * math.tau], 7, (0, 1.0, 0))
    for k, (a, u, lean) in enumerate(((-2.05, 0.42, 0.30), (-2.42, 0.62, 0.05), (-1.72, 0.66, -0.20))):
        q, nq = place(a, u)
        d = L.unit(nq * 0.8 + np.array([lean * 0.4, 0.9, 0.25]))
        s_ = L.Kitbag()
        U.fourchette(s_, 'metal_couvert', 0.215, 0.032)
        H.fusionne(b, s_, q - d * 0.016, X.repere((-0.5, 0.0, -1.0), -d))
    for s, part in ((-1, 0.70), (1, 0.46)):
        q = v.oreille(s, part, -0.86)
        X.anneau(b, 'metal_laiton', q + (0, -0.014, 0), 0.016, 0.0030, (1.0, 0.2, 0.3), 12, 5)
        if s < 0:
            s_ = L.Kitbag()
            U.cuillere(s_, 'metal_couvert', 0.105, 0.028)
            H.fusionne(b, s_, q + (0, -0.032, 0), L.turn(0, 0.5, 0.06))
    tip = np.asarray(v.at(*v.nez[-1]), float)
    X.anneau(b, 'metal_laiton', tip + (0, -0.010, 0.012), 0.0135, 0.0030, (1.0, 0.0, 0.25), 12, 5)
    p.bag('tete', b, 46)
    # --- Peinture
    G.peindre(p, v, 'olive', (206, 142, 22), 18, 0.65)
    cu = S.cuivre(4, 0.42, 0.62, 0.9)
    p.paint(toile_sac=toile_de_sac((60, 47, 31), (132, 108, 74), 5, mud=(0.72, 0.56)), etoffe_torchon=U.torchon((166, 154, 126), (112, 30, 25), 0.0160, 4, 0.5, (0, -0.036), 0.15), etoffe_tablier=U.torchon((160, 148, 120), (110, 30, 25), 0.0160, 6, 0.7, plan=True),
            etoffe_chiffon=lambda t: E.drap(t, (66, 18, 16), (132, 44, 34), 7, dirt=0.5), toile_bande=bandelettes((78, 66, 50), (150, 134, 106), 0.030, 6, mud=(-0.20, -0.33)),
            metal_poele=U.sourire(U.fonte(3), 0.142, 1.044), metal_marmite=U.fonte(8, 0.35, 0.30), metal_passoire=U.percer(lambda t: E.acier(t, (44, 45, 48), (150, 152, 154), 0.72, 0.20, 5, scratch=0.8), U.trous_passoire((0.96, 1.02))),
            metal_couvert=lambda t: E.acier(t, (48, 47, 46), (164, 160, 150), 0.85, 0.10, 6, scratch=0.7), metal_cuivre=cu, metal_rape=U.percer(lambda t: E.acier(t, (40, 41, 44), (138, 140, 142), 0.7, 0.26, 9), U.trous_rape()),
            metal_dent=acier(0.05, 1.0, 3), metal_fers=acier(0.45, 0.6, 4), metal_boucle=lambda t: E.laiton(t, seed=3), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.3), cuir_sangle=E.cuir((40, 28, 20), (98, 70, 46), width=0.030, seed=3), cuir_ceinture=E.cuir((36, 25, 18), (92, 64, 42), width=0.046, seed=5),
            bois_manche=lambda t: M.timber(t, (70, 46, 28), (150, 110, 68), 4, rings=90.0), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075), lueur_rape=U.rape_lueur(0.056, 0.146))
    p.finesse('torse_metal_poele', 1.5)
    p.finesse('torse_lueur_rape', 1.8)
    p.finesse('tete_metal_passoire', 1.7)
    arme = U.ciseau()
    arme.paint(metal_lame=lambda t: E.fil(t, (36, 38, 42), (150, 152, 156), seed=8, long=0.46, notch=1.2, rust=0.30, fuller=0.0), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.3), metal_fers=acier(0.40, 0.7, 5), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075),
               etoffe_chiffon=lambda t: E.drap(t, (66, 18, 16), (132, 44, 34), 7, dirt=0.5))
    return p, arme, None


def deux():
    """Le champignonneur : il cultive les champignons luisants des grottes, et ils poussent aussi
    sur lui. Grand chapeau aux lamelles qui éclairent son visage, cuirasse d'écorce de bouleau,
    épaules de polypores, jupe de feuilles, et une souche en fleurs sur le dos."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(182)
    v = G.Tete(leve=-0.60, tombe=0.75, oreille=1.06, oreille_haut=0.92, sourire=0.75, gueule=0.45, nez=0.72, nez_gros=1.25, crochu=0.9, joues=0.45, menton=1.25, galoche=0.6, oeil=1.12, ouvert=0.74, pommettes=1.15, verrues=11, seed=182)
    vol = G.nu(p, v, ventre=0.95, maigre=0.45, bosse=1.1, dents=dict(haut=7, bas=6, crocs=(0.55, 0.030), seed=6, manque=0.2))
    trunk = vol['tronc']
    # Jupe : mousse dessous, trois rangs de feuilles, ceinture de racines tressées
    ob, mousse = jupon(trunk, 0.615, (0.262, 0.236), 9, 0.012, 0.030, 7, name='jupon', mat='mousse_masse', tris=900, froisse=0.0090)
    p.put('bassin', ob)
    low = L.Kitbag()
    bord = lambda a: 0.858 - 0.030 * math.cos(a)
    noms = ['feuille_0', 'feuille_0', 'feuille_1', 'feuille_0', 'feuille_2']
    D.jupe_feuilles(low, noms, mousse, [lambda a: bord(a) - 0.108, lambda a: bord(a) - 0.055, lambda a: bord(a) - 0.004], 15, 0.150, 0.088, VENTRE, 0.008, 0.018, 3)
    ring = np.array([H._around(mousse, bord(a), a, VENTRE, 0.0) for a in np.arange(30) / 30 * math.tau], float)
    D.tresse(low, 'racine_brune', ring, L.unit((ring - (0, 0, VENTRE[1])) * (1, 0, 1)), 0.0125, 11, 5, 66)
    for k, (a, drop) in enumerate(((-0.62, 0.020), (-0.98, 0.045))):   # bocaux de spores
        q = np.asarray(H._around(mousse, bord(a) - 0.010, a, VENTRE, 0.050), float)
        D.bocal(low, q + (0, -drop, 0), 0.034 - 0.004 * k, 0.082 - 0.008 * k)
        K.rope(low, 'corde', [q + (0, -drop, 0), q + (0, 0.012, 0)], 0.0030, 3, sides=4)
    a = 0.72                                                            # chapelet de champignons à sécher
    q = np.asarray(H._around(mousse, bord(a) - 0.006, a, VENTRE, 0.034), float)
    w = np.array([math.sin(a), 0, -math.cos(a)])
    K.rope(low, 'corde', [q, q + w * 0.012 + (0, -0.09, 0), q + w * 0.016 + (0, -0.175, 0)], 0.0028, 7, sides=4)
    for k in range(5):
        c = q + w * (0.010 + 0.002 * k) + (0, -0.030 - 0.034 * k, 0)
        D.champignon(low, c + (0, 0.004, 0), (0.35 * (-1) ** k, 0.9, 0.0), 0.012, 0.024 + 0.003 * (k % 2), 40 + k, 'chapeau_brun', 'pied_champi', 10)
    p.bag('bassin', low, 50)
    # Torse : lames d'écorce de bouleau cousues de racines
    bag = L.Kitbag()
    ang = np.linspace(-1.20, 1.20, 13)
    sag = lambda a: -0.010 * math.cos(a * 1.3)
    blades = H.lames(bag, 'ecorce_bouleau', trunk, (1.330, 1.232, 1.134, 1.036, 0.944), 0.116, ang, 0.012, 0.0, 0.0050, 0.0030, 'racine_brune', VENTRE, 3, 0.006, sag)
    for x in (-0.52, 0.52):   # coutures en croix
        for (g0, _), (g1, _) in zip(blades, blades[1:]):
            j = int(np.argmin(np.abs(ang - x)))
            for e in (-1, 1):
                a_, b_ = g0[1, j] * (1, 1, 1), g1[1, j]
                side = L.unit(g0[1, j + 1] - g0[1, j - 1]) * 0.016 * e
                m = (a_ + b_) / 2
                n = L.unit(m * (1, 0, 1) - (0, 0, VENTRE[1]))
                L.tube(bag, 'racine_brune', [a_ - side + n * 0.004 + (0, -0.012, 0), m + n * 0.014, b_ + side + n * 0.006 + (0, 0.010, 0)], 0.0046, 4, n=5)
    # Pèlerine de mousse : une nappe et trois rangs de brins
    hem = lambda a: 1.345 - (0.115 if math.cos(a) > 0 else 0.150) * abs(math.cos(a)) ** 1.5
    Gm, Nm = H.mantelet(bag, 'mousse_masse', trunk, hem, 0.42, 0.62, 1.462, 7, 27, 0.012, 0.010, folds=9, fold=0.010, jag=lambda u: 0.10 * math.sin(u * 40), seed=3)
    for i, long in ((6, 0.062), (4, 0.052), (2, 0.044)):
        row = K.resample(Gm[i], 40)
        nor = L.unit(K.resample(Nm[i], 40))
        D.frange_mousse(bag, trunk, row + nor * 0.006, long, 10 + i, gap=0.021)
    # Souche sur le dos, tenue par ses propres racines ; trois grands champignons éclairent la nuque
    sur = D.souche(bag, 'ecorce_souche', 'coeur_bois', (0.0, 1.035, 0.292), 0.104, 0.235, 5, -0.16, 24)
    for s in (-1, 1):
        D.racine(bag, 'racine_brune', pousse(trunk, [(s * 0.085, 1.120, 0.225), (s * 0.150, 1.300, 0.210), (s * 0.175, 1.440, 0.090), (s * 0.150, 1.440, -0.060), (s * 0.105, 1.330, -0.140), (s * 0.055, 1.235, -0.160)], 0.022), 0.019, 0.008, 6, 26, 3 + s, 0.12, 3)
        D.racine(bag, 'racine_brune', pousse(trunk, [(s * 0.095, 1.060, 0.215), (s * 0.190, 1.080, 0.110), (s * 0.205, 1.075, -0.020), (s * 0.150, 1.060, -0.150)], 0.024), 0.016, 0.006, 6, 20, 7 + s, 0.12, 2)
    for k, (dx, dz, high, r, lean) in enumerate(((0.000, 0.012, 0.300, 0.112, 0.02), (-0.062, 0.030, 0.185, 0.080, -0.34), (0.058, 0.036, 0.215, 0.072, 0.40), (0.030, -0.040, 0.120, 0.046, 0.30), (-0.040, -0.030, 0.100, 0.040, -0.20))):
        D.champignon(bag, (dx, 1.225, 0.330 + dz), (lean, 1.0, 0.22), high, r, 60 + k, 'lueur_champi', 'pied_champi', 18, r > 0.06)
    for k, (a, t, r) in enumerate(((2.2, 0.62, 0.060), (2.6, 0.36, 0.052), (4.0, 0.70, 0.058), (3.7, 0.42, 0.066), (3.2, 0.15, 0.048))):   # polypores au flanc
        q, n = sur(a, t)
        K.shelf(bag, 'polypore', q, n, r, 0.34, k + 3, 12)
    for k in range(4):   # fougères
        a = 0.9 + k * 1.5
        d = np.array([math.sin(a) * 0.8, 0.85, 0.35 + 0.35 * math.cos(a)])
        K.fern(bag, 'feuille_0', 'racine_brune', (0.075 * math.sin(a), 1.245, 0.335 + 0.05 * math.cos(a)), d, 0.200, 0.058, 8, 0.45, k)
    q, n = sur(2.0, 0.90)
    K.snail(bag, 'escargot_coquille', 'escargot_corps', q, n, (0, 1.0, 0.2), 0.030)
    p.bag('torse', bag, 50)
    # Bras : trois polypores étagés sur mousse ; racines et champignons aux avant-bras
    b = L.Kitbag()
    arm = vol['bras']
    D.frange_mousse(b, arm, np.array([H._around(arm, 0.030, a, (0, 0), 0.004) for a in np.linspace(0.1, math.tau, 22)]), 0.075, 21, gap=0.022)
    for k, (y, r) in enumerate(((0.052, 0.112), (0.002, 0.094), (-0.044, 0.074))):
        K.shelf(b, 'polypore', np.asarray(H._around(arm, y, 1.45, (0, 0), 0.0), float), (1.0, 0.0, -0.12), r, 0.30, 20 + k, 16)
    D.racines_bras(b, 'racine_brune', arm, -0.105, -0.205, 0.0092, 1.6, n=22, seed=3)
    p.bag('bras_d', b, 50)
    b = L.Kitbag()
    fore = vol['avant']
    H.fut(b, 'ecorce_bouleau', fore, (-0.060, -0.110, -0.165, -0.205), 14, 0.010, (0, -0.010), 0.0040, 0.0036, 'racine_brune')
    D.racines_bras(b, 'racine_brune', fore, -0.040, -0.225, 0.0078, 1.7, (0, -0.010), 24, 5, 0.014)
    D.bouquet(b, H._around(fore, -0.095, 1.15, (0, -0.010), 0.012), (0.9, 0.45, -0.35), 3, 0.021, 4, 0.020)
    G.deux_cotes(p, 'avant_bras', b, 50)
    # Jambes : manchons de mousse, racines
    b = L.Kitbag()
    shin = vol['tibia']
    for y, long in ((-0.052, 0.070), (-0.105, 0.066)):
        D.frange_mousse(b, shin, np.array([H._around(shin, y, a, (0, 0), 0.006) for a in np.linspace(0, math.tau, 20)[:-1]]), long, int(-y * 400), gap=0.021, closed=True)
    D.racines_bras(b, 'racine_brune', shin, -0.090, -0.290, 0.0086, 1.9, n=26, seed=9)
    for a, y in ((0.5, -0.17), (3.9, -0.21)):
        q = np.asarray(H._around(shin, y, a, (0, 0), 0.010), float)
        D.feuille(b, 'feuille_1', q, (0.2, 1.0, 0.0), q * (1, 0, 1), 0.085, 0.042)
    p.bag('tibia_d', b, 50)
    # Tête : le chapeau, ses verrues, trois petits passagers ; une barbe de mycélium
    b = L.Kitbag()
    at, r, haut = (0.0, 1.592, -0.074), 0.318, 0.198
    sur = D.chapeau(b, 'dessus_chapeau', 'lueur_lamelles', at, r, haut, 4, 0.15, 0.03, 44, entaille=((2.35, 0.13, 0.17),))
    for k in range(17):
        a, u = k * 2.399 + 0.3, 0.16 + 0.74 * math.sqrt((k + 0.5) / 17)
        q, n = sur(a, u)
        K.dome(b, 'verrue', q - n * 0.004, n, rnd.uniform(0.012, 0.024) * (1.15 - 0.4 * u), 0.50, 7, 2)
    for k, (a, u, n_) in enumerate(((-0.75, 0.62, 4), (2.9, 0.66, 5))):
        q, n = sur(a, u)
        D.bouquet(b, q - n * 0.006, L.unit(n + (0, 0.5, 0)), n_, 0.026, 11 + k, 0.030)
    q, n = sur(0.95, 0.60)
    K.snail(b, 'escargot_coquille', 'escargot_corps', q - n * 0.002, n, (0.2, 0.0, -1.0), 0.030)
    K.closed_tube(b, 'mousse_masse', [np.array([0.186 * math.sin(a), 1.578, -0.108 - 0.190 * math.cos(a)]) for a in np.arange(26) / 26 * math.tau], [0.020 + 0.004 * math.sin(5 * a) for a in np.arange(26) / 26 * math.tau], 6, (0, 1.0, 0))
    chin = [v.at(x, -0.150 + 0.9 * x * x, 0.150 - 1.0 * x * x) for x in np.linspace(-0.085, 0.085, 13)] + [v.at(x, -0.160 + 0.9 * x * x, 0.120 - 1.0 * x * x) for x in np.linspace(-0.070, 0.070, 9)]
    K.hang(b, 'brins_mycelium', v.f, v.f.settle(np.array(chin, float), 0.002), 0.120, 0.017, 0.010, 5, 0.18, 0.55, 5, True, 0.30, 0.85)
    for s, part in ((1, 0.60), (-1, 0.44), (-1, 0.76)):
        q = v.oreille(s, part, 0.86)
        D.bouquet(b, q - (0, 0.004, 0), (0.2 * s, 1.0, -0.2), 2, 0.018, 30 + s, 0.014)
    p.bag('tete', b, 50)
    # --- Peinture
    G.peindre(p, v, 'lilas', (214, 196, 96), 28, 0.7)
    D.matieres(p)
    p.paint(dessus_chapeau=D.peau_chapeau(at, r, (58, 22, 38), (124, 66, 70), (188, 172, 142), 5, 0.42, 0.5, (176, 140, 118)), lueur_lamelles=D.lamelles(at, r, nombre=60), verrue=lambda t: E.drap(t, (142, 126, 100), (204, 190, 160), 6, dirt=0.3))
    p.tile(polypore=T.Swatch(M.cap_tile((66, 40, 28), (186, 128, 74), (240, 224, 190), (206, 188, 152), 6, spots=0, bands=0.34), 0.15, 0.22, 1.2, unit=True),
           chapeau_brun=T.Swatch(M.cap_tile((112, 66, 34), (176, 122, 66), (0, 0, 0), (206, 180, 138), 9, spots=0), 0.08, 0.12, 0.9, unit=True),
           brins_mycelium=T.Swatch(M.strand_tile((120, 116, 104), (186, 182, 166), (222, 220, 206), 7, 26, wave=0.05, gap=0.5), 0.12, 0.05, 1.0, unit=True))
    p.finesse('tete_dessus_chapeau', 1.2)
    return p, D.dague_silex(), None


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux}[CHOICE](), tete=1.52)
