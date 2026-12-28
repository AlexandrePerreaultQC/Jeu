"""PNJ 20, chef gobelin : trois propositions d'Opus.
20.1 Le roi Casserole ; 20.2 La vieille Amanite ; 20.3 Le roi des cristaux.
Chacun commande le gobelin (18) et l'archer (19) du même numéro."""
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
from bandit import acier, bandelettes, toile_de_sac
from chef_bandits import pousse
from gobelin import VENTRE, _attache, deux_bouts, jupon, suspendre
from gobelin_archer import gilet


def armoiries(base, centre=(0.0, 0.985), r=0.180, fond=(38, 32, 42), fil=(178, 140, 68)):
    """Écusson cousu au dos du manteau : couteau et fourchette croisés sous une couronne."""
    traits = []
    d, e = np.array([0.634, 0.773]), np.array([0.773, -0.634])
    o, haut_ = np.array([-0.092, -0.118]), np.array([0.040, 0.043])
    traits.append((o, haut_, 0.0075))                                     # manche de la fourchette
    traits.append((haut_ - e * 0.026, haut_ + e * 0.026, 0.0062))
    for k in (-1, 0, 1):
        traits.append((haut_ + e * 0.026 * k, haut_ + e * 0.026 * k + d * 0.062, 0.0046))
    m = lambda q: np.array([-q[0], q[1]])
    traits.append((m(o), m(o + d * 0.085), 0.0095))                       # manche, puis lame du couteau
    traits.append((m(o + d * 0.100), m(o + d * 0.235) + e * 0.0, 0.0150))
    cour = [(-0.062, 0.096), (-0.074, 0.146), (-0.036, 0.120), (0.0, 0.158), (0.036, 0.120), (0.074, 0.146), (0.062, 0.096), (-0.062, 0.096)]
    traits += [(np.array(a), np.array(b), 0.0050) for a, b in zip(cour, cour[1:])]

    def paint(t):
        c, h = base(t)
        x, y = -(t.P[:, 0] - F(centre[0])), t.P[:, 1] - F(centre[1])
        on = (t.P[:, 2] > 0.05) * (1 - H.envers(t))
        n = L.pmap(lambda p: L.fbm(p, 26, 3, 4), t.P)
        m_ = L.pmap(lambda p: L.fbm(p, 90, 3, 5), t.P)
        bord = np.hypot(x, y) - F(r) - 0.005 * np.sin(7 * np.arctan2(x, y))
        drap_ = np.asarray(fond, F) * (1.0 + 0.45 * n + 0.25 * m_)[:, None]
        c = L.mix(c, np.asarray(fond, F) * 0.35, np.exp(-((bord / 0.006) ** 2)) * on * 0.8)
        c = L.mix(c, drap_, L.step(0.0012, -0.0012, bord) * on)
        dd = np.full(len(t), 1.0, F)
        for a, b, w in traits:
            a, b = np.asarray(a, F), np.asarray(b, F)
            ab = b - a
            k = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / F(ab @ ab), 0, 1)
            dd = np.minimum(dd, np.hypot(x - a[0] - k * ab[0], y - a[1] - k * ab[1]) - F(w))
        point = 0.80 + 0.30 * np.sin((x * 0.8 + y) * 1500) * t.fine(0.004)
        c = L.mix(c, np.asarray(fil, F) * (point * (0.92 + 0.35 * m_))[:, None], L.step(0.0012, -0.0012, dd) * on * L.step(-0.62, -0.30, m_ + 0.4 * n))
        run = np.arctan2(x, y) * F(r / 0.013)
        c = L.mix(c, np.asarray(fil, F) * 0.92, np.exp(-(((bord + 0.011) / 0.0028) ** 2)) * L.step(0.25, 0.40, run % 1) * L.step(0.98, 0.84, run % 1) * on * 0.9)
        return c, h + 0.0009 * L.step(0.002, -0.002, dd) * on + 0.0010 * L.step(0.002, -0.002, bord) * on
    return paint


def un():
    """Le roi Casserole : il a mangé toute l'auberge, puis il a mis la cuisine. Un lustre pour
    couronne, un chaudron pour cuirasse, des bouilloires aux épaules, la nappe en manteau royal et
    des saucisses en grand cordon."""
    fresh()
    regime(0.62)
    p = Perso('corps')
    rnd = random.Random(201)
    v = G.Tete(largeur=1.14, crane=0.98, machoire=1.26, menton=1.10, galoche=0.45, joues=1.45, pommettes=1.15, arcade=1.2, fronce=1.1, leve=0.16, tombe=0.30, oreille=0.94, oreille_haut=1.05, sourire=1.20, gueule=0.95, bouche=1.12, nez=0.95, nez_gros=1.55, crochu=0.5, bosse=0.8, oeil=0.98, verrues=10, gras=0.9, dechire=((-1, 0.66, 1.0, 0.017),), seed=201)
    vol = G.nu(p, v, ventre=1.32, maigre=0.0, bosse=0.95, gros=1.26, carrure=1.10, dents=dict(haut=8, bas=8, crocs=(0.62, 0.052), seed=5, manque=0.10))
    trunk = vol['tronc']
    # Bassin : jupon de sac, plaques à four en tassettes, chapelets
    ob, sac = jupon(trunk, 0.585, (0.292, 0.262), 10, 0.013, 0.045, 23, mat='toile_sac', tris=1000, r0=(0.222, 0.196))
    p.put('bassin', ob)
    low = L.Kitbag()
    B.ceinture(p, sac, 0.852, 0.050, tilt=0.034, bag=low, a=0.0, boucle=(0.074, 0.066), lift=0.007)
    fil = lambda a: 0.852 - 0.034 * math.cos(a) - 0.012
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        Gp, Np = H.pan(low, 'metal_plaque_four', sac, a, fil(a), fil(a) - 0.150 - 0.012 * (k % 2), 0.142, 0.016 + 0.005 * (k % 2), 0.030, 4, 4, 0.0055, 0.0, 1.10, 0.0, 60 + k, VENTRE)
        H.jonc(low, 'metal_fers', Gp, Np, 0.0052, 5, 0.002)
        for e in (0, 3):
            K.dome(low, 'metal_cuivre', Gp[0, e] * 0.8 + Gp[1, 1 + (e > 0)] * 0.2 + Np[0, e] * 0.004, Np[0, e], 0.0070, 0.6, 7, 1)
    q, out = _attache(sac, fil(0.98), 0.98, 0.040)                         # tresse d'ail, couperet, clefs
    U.tresse_ail(low, 'ail', 'paille', q + (0, 0.000, 0), out, 6)
    s_ = L.Kitbag()
    U.hachoir(s_, 'metal_lame', 'bois_manche', 0.205)
    q, out = _attache(sac, fil(-0.98), -0.98, 0.040)
    H.fusionne(low, s_, q + (0, 0.012, 0), X.repere(out) @ L.turn(0, 0, 0.12), 1.05)
    q, out = _attache(sac, fil(0.46), 0.46, 0.036)
    X.anneau(low, 'metal_laiton', q + (0, -0.016, 0), 0.0190, 0.0034, out, 14, 5)
    for k in range(3):
        R.clef(low, 'metal_laiton' if k == 1 else 'metal_fers', q + (0.010 * (k - 1), -0.032, -0.004 * k), (0.30 * (k - 1), -1.0, 0), (1.0, 0, 0.2), 0.105 + 0.012 * (k % 2), 0.0046, 2)
    p.bag('bassin', low, 46)
    # Torse : le chaudron, sa lèvre, ses anses, son robinet
    bag = L.Kitbag()
    rangs = [(0.193, 1.296, 0.036), (0.207, 1.302, 0.036), (0.219, 1.292, 0.034), (0.213, 1.278, 0.032), (0.206, 1.266, 0.028), (0.222, 1.226, 0.012), (0.240, 1.165, -0.022), (0.2530, 1.090, -0.056), (0.2585, 1.010, -0.078), (0.2560, 0.940, -0.086), (0.244, 0.880, -0.090), (0.251, 0.866, -0.090), (0.244, 0.850, -0.090)]
    Pc, Nc = U.chaudron(bag, 'metal_cuivre', rangs, 0.985, 0.955, 38)

    def ventre(y, a, lift=0.0):
        """Point du chaudron à la hauteur y, vu sous l'angle a, et sa normale."""
        ys = [r[1] for r in rangs[2:]][::-1]
        r, z = np.interp(y, ys, [r[0] for r in rangs[2:]][::-1]), np.interp(y, ys, [r[2] for r in rangs[2:]][::-1])
        i = int(np.argmin([abs(q[1] - y) for q in rangs]))
        j = int(round(a / math.tau * 38)) % 38
        n = Nc[i, j]
        return np.array([r * 0.985 * math.sin(a), y, z - r * 0.955 * math.cos(a)]) + n * lift, n
    for y in (1.232, 0.934):                                              # cerclages rivetés
        ring = np.array([ventre(y, a, 0.002)[0] for a in np.arange(38) / 38 * math.tau])
        nor = np.array([ventre(y, a)[1] for a in np.arange(38) / 38 * math.tau])
        R.bande(bag, 'metal_fers', np.concatenate([ring, ring[:1]]), np.concatenate([nor, nor[:1]]), 0.024, 0.0040)
        H.rivets(bag, 'metal_cuivre', ring[1::3] + nor[1::3] * 0.004, nor[1::3], 0.0072)
    for s in (-1, 1):                                                     # anses
        q, n = ventre(1.150, s * 0.92, 0.004)
        K.dome(bag, 'metal_fers', q, n, 0.0240, 0.35, 10)
        X.anneau(bag, 'metal_fers', q + n * 0.014 + (0, -0.036, 0), 0.0400, 0.0078, n, 18, 6)
    q, n = ventre(0.972, 0.0, 0.0)                                        # robinet au nombril, sa goutte
    s_ = L.Kitbag()
    R.tourne(s_, 'metal_laiton', [(0.010, 0.030), (0.016, 0.028), (0.018, 0.012), (0.028, 0.008), (0.030, 0.000)], 12, inner=0.0)
    H.fusionne(bag, s_, q, U.vers(n))
    L.tube(bag, 'metal_laiton', [q + n * 0.024, q + n * 0.052, q + n * 0.070 + (0, -0.012, 0), q + n * 0.072 + (0, -0.036, 0)], [0.0130, 0.0120, 0.0110, 0.0125], 8, n=8)
    L.tube(bag, 'metal_laiton', [q + n * 0.044 + (0, 0.008, 0), q + n * 0.044 + (0, 0.034, 0)], [0.0080, 0.0066], 6)
    L.tube(bag, 'metal_laiton', [q + n * 0.044 + (-0.026, 0.038, 0), q + n * 0.044 + (0, 0.040, 0), q + n * 0.044 + (0.026, 0.038, 0)], [0.0075, 0.0055, 0.0075], 6, n=5)
    # Pièce rivetée sur une bosse
    A_, Y_ = np.linspace(0.50, 0.84, 5), np.linspace(1.075, 0.995, 4)
    Gp = np.array([[ventre(y + 0.010 * math.sin(a * 9), a, 0.0045)[0] for a in A_] for y in Y_])
    Np = np.array([[ventre(y, a)[1] for a in A_] for y in Y_])
    H.coque(bag, 'metal_fers', Gp, 0.0036, Np)
    H.rivets(bag, 'metal_cuivre', np.array([Gp[i, j] * 0.86 + Gp[1, 2] * 0.14 for i in (0, 3) for j in (0, 2, 4)]) + Np[1, 2] * 0.004, np.broadcast_to(Np[1, 2], (6, 3)), 0.0062)
    # Grand cordon de saucisses, sa médaille en moule à gâteau
    cord = [np.array([-0.165, 1.408, -0.060]), np.array([-0.150, 1.330, -0.150])]
    for t in np.linspace(0, 1, 7):
        cord.append(ventre(1.262 - 0.310 * t, -0.62 + 1.42 * t, 0.024)[0])
    U.saucisses(bag, 'saucisse', 'corde', cord, 7, 0.0250, 0.004, 5)
    q, n = ventre(0.925, 0.86, 0.014)
    U.moule(bag, 'metal_laiton', q + (0, -0.018, 0), n, (0, 1, 0), 0.100, 0.060, 8, 0.46)
    # Serviette à carreaux nouée au cou
    scarf, tour = S.echarpe('serviette', 'etoffe_serviette', (0, 1.414, -0.030), (0.158, 0.146), 0.030, 1, 4, 620, 0.036, 0.030)
    p.put('torse', scarf)
    rows = []
    for i, y in enumerate(np.linspace(1.392, 1.196, 7)):
        half = 0.150 * (1 - i / 6) ** 0.85 + 0.006
        row = []
        for e in np.linspace(-1, 1, 7):
            a = e * half / 0.200
            if y > 1.285:
                z = trunk.front(e * half, y)
                q = np.array([e * half, y, min(float(z[2]) if z is not None else -0.12, -0.120) - 0.020 - 0.034 * i / 6])
            else:
                q = ventre(y, a, 0.012)[0]
            row.append(q + (0, 0.004 * math.sin(e * 6), -0.004 * math.cos(e * 7 + i * 0.4)))
        rows.append(row)
    H.coque(bag, 'etoffe_bavoir', np.array(rows), 0.0050, np.broadcast_to(np.array([0, 0.1, -1.0]), (7, 7, 3)))
    # Manteau royal : la nappe de l'auberge, bordée d'une hermine en serpillière
    Gc, Nc_ = H.cape(bag, 'etoffe_nappe', 1.440, 0.430, 1.18, None, 0.300, 0.110, (0.225, 0.330), 13, 31, 8, 0.024, 0.0065, 0.035, 11, (0, 0.020))
    ourlet = K.resample(Gc[-1], 46)
    nor = L.unit(K.resample(Nc_[-1], 46))
    B.ourlet_fourrure(bag, 'poil_hermine', ourlet + (0, 0.012, 0), L.unit(nor * 0.30 + (0, -1.0, 0)), 0.060, 0.0250, 81, rows=1)
    ring = np.array([H._around(trunk, 1.424 - 0.030 * math.cos(a), a, (0, 0.0), 0.030) for a in np.linspace(0.62, math.tau - 0.62, 40)], float)
    nor = L.unit((ring - (0, 0, 0.0)) * (1, 0, 1))
    for k, (dy, long) in enumerate(((0.000, 0.092), (0.026, 0.074), (0.046, 0.050))):
        B.ourlet_fourrure(bag, 'poil_hermine', ring + (0, dy, 0) - nor * 0.006 * k, L.unit(nor * (0.75 + 0.12 * k) + (0, -0.66, 0)), long, 0.0235, 82 + k, rows=1)
    for k in range(9):                                                    # mouchetures noires
        a = 0.86 + (math.tau - 1.72) * k / 8
        q = np.asarray(H._around(trunk, 1.408 - 0.030 * math.cos(a), a, (0, 0), 0.066), float)
        w = L.unit(np.array([math.sin(a), 0, -math.cos(a)]) * 0.45 + (0, -1.0, 0))
        L.tube(bag, 'poil_noir', [q, q + w * 0.024, q + w * 0.056], [0.0058, 0.0070, 0.0006], 5, n=5)
    for s in (-1, 1):                                                     # bretelles du chaudron
        K.strap(bag, 'cuir_sangle', trunk, [(s * 0.110, 1.300, -0.15), (s * 0.150, 1.400, -0.10), (s * 0.175, 1.460, 0.00), (s * 0.150, 1.400, 0.17), (s * 0.120, 1.280, 0.22)], 0.036, 0.0080, 0.010, 22)
    p.bag('torse', bag, 46)
    p.cache('peau_haut', lambda q: (q[:, 1] < 1.235) & (q[:, 1] > 0.905))
    p.cache('peau_bas', lambda q: (q[:, 1] > 0.70) & (q[:, 1] < 0.785))
    # Bras : bouilloires, manche de linge, maniques matelassées et cuillers de bois
    b = L.Kitbag()
    U.bouilloire(b, 'metal_cuivre', 'bois_manche', (0.046, 0.048, -0.004), (0.60, 0.80, -0.10), (0.80, -0.55, -0.30), 1.12)
    K.coil(b, 'cuir_sangle', vol['bras'], -0.100, -0.140, 2.0, 0.0085, 26, sides=5)
    p.bag('bras_d', b, 46)
    fore = vol['avant']
    quilt = B.matelasse(0.036, 0.0042, 0.070, (0, -0.010))
    for side in ('avant_bras_d', 'avant_bras_g'):
        p.put(side, H.couche(fore, lambda q: np.minimum(-0.040 - q[:, 1], q[:, 1] + 0.222) / 0.008, 0.0130, 'manique', 'etoffe_manique', 520, quilt)[0])
    b = L.Kitbag()
    for k, a in enumerate((0.95, 1.55, 2.15)):
        up, lo = (np.asarray(H._around(fore, y, a, (0, -0.010), 0.0215), float) for y in (-0.030, -0.220))
        s_ = L.Kitbag()
        U.cuillere(s_, 'bois_manche' if k != 1 else 'metal_couvert', 0.205, 0.040)
        H.fusionne(b, s_, lo, X.repere((math.sin(a), 0, -math.cos(a)), lo - up))
    for y in (-0.092, -0.176):
        K.closed_tube(b, 'cuir_sangle', [np.asarray(H._around(fore, y, a, (0, -0.010), 0.0290 if 0.6 < a < 2.5 else 0.0190), float) for a in np.arange(20) / 20 * math.tau], 0.0062, 5, (0, 1.0, 0))
    G.deux_cotes(p, 'avant_bras', b, 46)
    # Jambes : moules aux genoux, fers à gaufres en jambières, braies rapiécées
    p.put('cuisse_d', H.couche(vol['cuisse'], lambda q: (q[:, 1] + 0.372) / 0.008, 0.0120, 'braies', 'etoffe_culotte', 620, B.froisse((0.1, -1, 0.1), 0.0060, 9, 12))[0])
    p.cache('peau_cuisse_d', lambda q: q[:, 1] > -0.350)
    b = L.Kitbag()
    shin = vol['tibia']
    U.moule(b, 'metal_cuivre', (0, 0.004, -0.052), (0, 0.08, -1.0), (0, 1, 0), 0.100, 0.060, 8, 0.58)
    for y in (0.020, -0.024):
        K.coil(b, 'cuir_sangle', shin, y, y, 1.02, 0.0066, 16, sides=4)
    ys = lambda k, a: (-0.076, -0.140, -0.215, -0.296)[k]
    for face, (a0, a1) in enumerate(((-1.15, 1.15), (math.pi - 1.15, math.pi + 1.15))):
        Gp = np.array([[np.asarray(H._around(shin, ys(k, 0), a, (0, 0), 0.016), float) for a in np.linspace(a0, a1, 7)] for k in range(4)])
        Np = L.unit(Gp * (1, 0, 1))
        H.coque(b, 'metal_gaufre', Gp, 0.0050, Np)
        H.jonc(b, 'metal_fers', Gp, Np, 0.0048, 5, 0.001)
    for s in (-1, 1):                                                     # charnières et crochets
        for y in (-0.120, -0.250):
            q = np.asarray(H._around(shin, y, s * math.pi / 2, (0, 0), 0.018), float)
            L.tube(b, 'metal_fers', [q + (0, -0.018, 0), q + (0, 0.018, 0)], 0.0090, 6)
    p.bag('tibia_d', b, 46)
    b = L.Kitbag()
    K.closed_tube(b, 'metal_laiton', [(0.052 * math.sin(a), -0.318 + 0.004 * math.cos(a), 0.004 - 0.058 * math.cos(a)) for a in np.arange(18) / 18 * math.tau], 0.0085, 6, (0, 1.0, 0))
    p.bag('tibia_d', b, 46)
    # Tête : la couronne, une dent d'or, moustache de graisse, anneaux
    b = L.Kitbag()
    feux = U.couronne_lustre(b, 'metal_laiton', 'metal_cuivre', 'metal_couvert', 'metal_verre', 'cire', 'meche_noire', 'lueur_flamme', (0, 1.580, -0.104), 0.050, 1.00, 1.06)
    K.closed_tube(b, 'etoffe_bourrelet', [np.array([0.192 * math.sin(a), 1.566 + 0.004 * math.sin(6 * a) + 0.010 * math.cos(a) * -0.6, -0.106 - 0.205 * math.cos(a)]) for a in np.arange(30) / 30 * math.tau], [0.0190 + 0.0030 * math.sin(7 * a) for a in np.arange(30) / 30 * math.tau], 7, (0, 1.0, 0))
    line = L.spline(np.array([v.at(*q) for q in v.fente], float), 61)
    q = line[36] + (0, v.baille + 0.004, 0.004)
    L.tube(b, 'metal_or', [q, q + (0.001, -0.014, -0.003), q + (0.001, -0.027, 0.000)], [0.0110, 0.0100, 0.0030], 7, n=5)
    for s, part, r in ((-1, 0.62, 0.024), (-1, 0.80, 0.017), (1, 0.70, 0.026)):
        q = v.oreille(s, part, -0.86)
        X.anneau(b, 'metal_laiton', q + (0, -r * 0.86, 0), r, 0.0040, (1.0, 0.2, 0.3), 16, 5)
        if r > 0.02:
            s_ = L.Kitbag()
            U.cuillere(s_, 'metal_couvert', 0.110, 0.030) if s < 0 else U.fourchette(s_, 'metal_couvert', 0.110, 0.022)
            H.fusionne(b, s_, q + (0, -r * 1.80, 0), L.turn(0, 0.4, 0.05))
    p.bag('tete', b, 46)
    p.feux = feux
    # --- Peinture
    G.peindre(p, v, 'mousse', (214, 96, 26), 41, 0.55)
    cu = U.cuivre_noirci(4, 0.42, 0.60)
    nappe = U.torchon((158, 146, 120), (100, 24, 22), 0.0340, 8, 0.62, plan=True)
    p.paint(metal_cuivre=cu, metal_fers=acier(0.50, 0.6, 4), metal_plaque_four=U.fonte(9, 0.7, 0.42), metal_lame=acier(0.35, 1.0, 8), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.35), metal_or=lambda t: E.laiton(t, (120, 80, 24), (232, 184, 84), 7, 0.0, 0.9), metal_boucle=lambda t: E.laiton(t, seed=3),
            metal_couvert=lambda t: E.acier(t, (48, 47, 46), (156, 152, 144), 0.85, 0.14, 6, scratch=0.7), metal_gaufre=U.gaufre(U.fonte(5, 0.5, 0.30)), metal_verre=lambda t: (L.mix((56, 74, 84), (186, 204, 206), L.step(-0.3, 0.8, t.N[:, 1] + 0.3 * np.sin(t.V * 900))), np.zeros(len(t), F)),
            etoffe_nappe=armoiries(nappe), etoffe_serviette=U.torchon((160, 150, 124), (44, 60, 92), 0.0170, 5, 0.7, (0, -0.030), 0.155), etoffe_bavoir=U.torchon((160, 150, 124), (44, 60, 92), 0.0170, 6, 0.95, plan=True), etoffe_manique=U.torchon((128, 116, 92), (104, 58, 30), 0.0300, 7, 0.8, (0, -0.010), 0.060),
            etoffe_culotte=lambda t: E.drap(t, (40, 34, 40), (92, 80, 84), 6, dirt=0.6, worn=0.5), etoffe_bourrelet=lambda t: E.drap(t, (60, 16, 18), (118, 38, 34), 7, dirt=0.5), toile_sac=toile_de_sac((48, 38, 27), (108, 88, 62), 5, mud=(0.72, 0.54)),
            cuir_sangle=E.cuir((36, 25, 18), (90, 64, 42), width=0.036, seed=3), cuir_ceinture=E.cuir((30, 21, 16), (82, 56, 38), width=0.050, seed=6), bois_manche=lambda t: M.timber(t, (54, 37, 25), (124, 90, 56), 4, rings=90.0), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075),
            saucisse=U.boyau(), ail=U.gousse_ail(), paille=lambda t: E.drap(t, (92, 78, 44), (170, 148, 92), 5, dirt=0.3), cire=lambda t: E.drap(t, (150, 136, 100), (206, 194, 156), 3, dirt=0.35), meche_noire=E.uni((26, 22, 20)), poil_noir=E.uni((22, 20, 22)))
    p.tile(lueur_flamme=T.Swatch(E.flamme_tile(), 0.06, 0.05, 1.0, unit=True), poil_hermine=T.Swatch(M.strand_tile((92, 84, 74), (150, 142, 126), (188, 182, 166), 6, 24, wave=0.03, gap=0.4), 0.09, 0.07, 1.0, unit=True))
    p.finesse('tete_metal_cuivre', 1.3)
    return p, U.bassinoire(), U.plaque_foyer()


if __name__ == '__main__':
    B.finir(*{1: un}[CHOICE](), tete=1.50)
