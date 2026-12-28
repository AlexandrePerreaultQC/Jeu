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
import geode as Y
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
    vol = G.nu(p, v, ventre=1.32, maigre=0.0, bosse=0.95, gros=1.26, carrure=1.10, dents=dict(haut=8, bas=8, crocs=(0.62, 0.052), seed=5, manque=0.10), tris=(1300, 900, 4300))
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
    G.peindre(p, v, 'marais', (214, 96, 26), 41, 0.55)
    cu = U.cuivre_noirci(4, 0.42, 0.60)
    nappe = U.torchon((136, 124, 100), (84, 22, 21), 0.0340, 8, 0.75, plan=True)
    p.paint(metal_cuivre=cu, metal_fers=acier(0.50, 0.6, 4), metal_plaque_four=U.fonte(9, 0.7, 0.42), metal_lame=acier(0.35, 1.0, 8), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.35), metal_or=lambda t: E.laiton(t, (120, 80, 24), (232, 184, 84), 7, 0.0, 0.9), metal_boucle=lambda t: E.laiton(t, seed=3),
            metal_couvert=lambda t: E.acier(t, (48, 47, 46), (156, 152, 144), 0.85, 0.14, 6, scratch=0.7), metal_gaufre=U.gaufre(U.fonte(5, 0.5, 0.30)), metal_verre=lambda t: (L.mix((56, 74, 84), (186, 204, 206), L.step(-0.3, 0.8, t.N[:, 1] + 0.3 * np.sin(t.V * 900))), np.zeros(len(t), F)),
            etoffe_nappe=armoiries(nappe), etoffe_serviette=U.torchon((160, 150, 124), (44, 60, 92), 0.0170, 5, 0.7, (0, -0.030), 0.155), etoffe_bavoir=U.torchon((160, 150, 124), (44, 60, 92), 0.0170, 6, 0.95, plan=True), etoffe_manique=U.torchon((128, 116, 92), (104, 58, 30), 0.0300, 7, 0.8, (0, -0.010), 0.060),
            etoffe_culotte=lambda t: E.drap(t, (40, 34, 40), (92, 80, 84), 6, dirt=0.6, worn=0.5), etoffe_bourrelet=lambda t: E.drap(t, (60, 16, 18), (118, 38, 34), 7, dirt=0.5), toile_sac=toile_de_sac((48, 38, 27), (108, 88, 62), 5, mud=(0.72, 0.54)),
            cuir_sangle=E.cuir((36, 25, 18), (90, 64, 42), width=0.036, seed=3), cuir_ceinture=E.cuir((30, 21, 16), (82, 56, 38), width=0.050, seed=6), bois_manche=lambda t: M.timber(t, (54, 37, 25), (124, 90, 56), 4, rings=90.0), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075),
            saucisse=U.boyau(), ail=U.gousse_ail(), paille=lambda t: E.drap(t, (92, 78, 44), (170, 148, 92), 5, dirt=0.3), cire=lambda t: E.drap(t, (150, 136, 100), (206, 194, 156), 3, dirt=0.35), meche_noire=E.uni((26, 22, 20)), poil_noir=E.uni((22, 20, 22)))
    p.tile(lueur_flamme=T.Swatch(E.flamme_tile(), 0.06, 0.05, 1.0, unit=True), poil_hermine=T.Swatch(M.strand_tile((92, 84, 74), (150, 142, 126), (188, 182, 166), 6, 24, wave=0.03, gap=0.4), 0.09, 0.07, 1.0, unit=True))
    p.finesse('tete_metal_cuivre', 1.3)
    return p, U.bassinoire(), U.plaque_foyer()



def deux():
    """La vieille Amanite : la mère de tout le sous-bois. Chapeau rouge grand comme un parapluie,
    robe à volants de tramètes, épaules de fougères, collier d'escargots, pipe de racine ; ses
    petits regardent derrière elle depuis leur berceau d'écorce."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(202)
    v = G.Tete(largeur=1.06, crane=0.96, machoire=1.02, menton=1.40, galoche=1.0, joues=0.70, pommettes=1.28, arcade=1.15, fronce=0.3, leve=-0.66, tombe=0.95, oreille=1.10, oreille_haut=0.95, sourire=0.95, gueule=0.42, bouche=0.92, nez=1.22, nez_gros=1.25, crochu=1.6, bosse=1.4, oeil=1.06, ouvert=0.70, rides=1.35, verrues=15, seed=202)
    vol = G.nu(p, v, ventre=1.15, maigre=0.25, bosse=1.22, gros=1.08, carrure=0.98, mamelles=0.85, dents=dict(haut=4, bas=4, crocs=(0.50, 0.030), seed=8, manque=0.35), tris=(1700, 1100, 4400))
    trunk = vol['tronc']
    # Robe : mousse dessous, quatre volants de tramètes
    ob, robe = jupon(trunk, 0.490, (0.292, 0.268), 9, 0.012, 0.030, 9, name='robe', mat='mousse_masse', tris=1000, froisse=0.0090)
    p.put('bassin', ob)
    low, voile = L.Kitbag(), L.Kitbag()
    bord = lambda a: 0.858 - 0.030 * math.cos(a)
    for k, (dy, r, n) in enumerate(((0.246, 0.136, 14), (0.170, 0.132, 13), (0.094, 0.126, 13), (0.020, 0.118, 12))):
        for j in range(n):
            a = math.tau * (j + 0.5 * (k % 2) + rnd.uniform(-0.10, 0.10)) / n
            q = np.asarray(H._around(robe, bord(a) - dy + rnd.uniform(-0.010, 0.010), a, VENTRE, 0.006 + 0.003 * k), float)
            D.eventail(voile, 'tramete', q, (math.sin(a), 0, -math.cos(a)), r * rnd.uniform(0.94, 1.10), 2.95, 20 * k + j, 10, 4, 0.26, 0.075, 0.0036, rnd.uniform(-0.10, 0.10))
    ring = np.array([H._around(robe, bord(a), a, VENTRE, 0.004) for a in np.arange(30) / 30 * math.tau], float)
    D.tresse(low, 'racine_brune', ring, L.unit((ring - (0, 0, VENTRE[1])) * (1, 0, 1)), 0.0145, 11, 5, 66)
    for a, n_, size in ((0.10, 5, 0.036), (1.75, 3, 0.028), (3.6, 4, 0.030)):
        q = np.asarray(H._around(robe, bord(a) + 0.004, a, VENTRE, 0.022), float)
        D.bouquet(low, q, L.unit(np.array([math.sin(a) * 0.8, 0.9, -math.cos(a) * 0.8])), n_, size, int(a * 10), 0.030)
    for k, (a, drop) in enumerate(((-0.66, 0.030), (-0.98, 0.060), (0.86, 0.040))):     # bocaux de remèdes
        q = np.asarray(H._around(robe, bord(a) - 0.010, a, VENTRE, 0.074), float)
        D.bocal(low, q + (0, -drop, 0), 0.036 - 0.004 * k, 0.086 - 0.008 * k)
        K.rope(low, 'corde', [q + (0, -drop, 0), q + (0, 0.012, 0) - np.array([math.sin(a), 0, -math.cos(a)]) * 0.030], 0.0032, 3, sides=4)
    p.bag('bassin', low, 50)
    p.bag('bassin', voile, 60, False)
    # Corsage : écorce de bouleau noir lacée, mousse aux seins et aux épaules
    bag = L.Kitbag()
    mousse, ou = gilet(p, trunk, lambda q, n: 0.0060 * L.fbm(q, 42, 3, 5) + 0.0040 * L.gnoise(q * F(120), 6), 'mousse_masse', (1500, 420), 0.0110, bras=0.250, cou=(0.158, 0.146))
    tour = lambda q: np.arctan2(q[:, 0], VENTRE[1] - q[:, 2])
    haut_ = lambda a: 1.128 - 0.034 * np.cos(2 * a) - 0.020 * np.cos(a)
    lattes = lambda q, n: 0.0036 * np.abs(np.sin(tour(q) * 8.5)) ** 0.6 + 0.0018 * L.gnoise(q * np.array([60, 160, 60], F), 7) - 0.0060 * np.exp(-(q[:, 0] / 0.0085) ** 2) * (q[:, 2] < 0)
    ob, corset = H.couche(mousse, lambda q: np.minimum(q[:, 1] - 0.876, haut_(tour(q)) - q[:, 1]) / 0.006, 0.0090, 'corset', 'ecorce_corset', 1150, lattes, lo=(-0.33, 0.86, -0.38), hi=(0.33, 1.22, 0.30), cadre=True)
    p.put('torse', ob)
    p.cache('gilet_haut', lambda q: (q[:, 1] > 0.890) & (q[:, 1] < 1.055))
    p.cache('gilet_bas', lambda q: q[:, 1] > 0.890)
    for k in range(6):
        y = 1.070 - 0.032 * k
        for e in (-1, 1):
            P = [np.asarray(corset.front(x, y + e * x * 0.40), float) for x in (-0.034, 0.0, 0.034)]
            L.tube(bag, 'racine_brune', [P[0] + (0, 0, 0.001), P[1] + (0, 0, -0.009), P[2] + (0, 0, 0.001)], 0.0046, 4, n=5)
    # Pèlerine de mousse et fougères en grand col
    hem = lambda a: 1.330 - (0.070 if math.cos(a) > 0 else 0.130) * abs(math.cos(a)) ** 1.5
    Gm, Nm = H.mantelet(bag, 'mousse_masse', mousse, hem, 0.52, 0.86, 1.462, 6, 25, 0.014, 0.012, folds=9, fold=0.010, jag=lambda u: 0.10 * math.sin(u * 40), seed=6)
    for i, long in ((5, 0.075), (3, 0.060)):
        row, nor = K.resample(Gm[i], 36), L.unit(K.resample(Nm[i], 36))
        D.frange_mousse(bag, mousse, row + nor * 0.006, long, 10 + i, gap=0.023)
    fern = L.Kitbag()
    for k in range(7):                                                    # col de fougères, du côté gauche au côté droit par l'arrière
        a = 1.45 + (math.tau - 2.90) * k / 6
        w = np.array([math.sin(a), 0, -math.cos(a)])
        q = np.asarray(H._around(mousse, 1.425, a, (0, 0.02), 0.004), float)
        K.fern(fern, 'feuille_0', 'racine_brune', q, L.unit(w * 0.95 + (0, 0.62, 0)), 0.245 + 0.02 * (k % 2), 0.090, 9, 0.62, 30 + k)
    p.bag('torse', fern, 60, False)
    # Collier d'escargots, de glands et de rosée
    neck = np.array([H._around(mousse, 1.322 - 0.115 * math.cos(a * 1.25), a, VENTRE, 0.016) for a in np.linspace(-0.98, 0.98, 21)], float)
    K.rope(bag, 'corde', neck, 0.0046, 40, sides=4)
    for k, i in enumerate((2, 5, 8, 10, 12, 15, 18)):
        q = neck[i]
        n = L.unit(q * (1, 0, 1) - (0, 0, VENTRE[1] + 0.03))
        if k in (1, 3, 5):                                                # coquilles
            r = 0.036 if k == 3 else 0.027
            t = np.linspace(0, 1, 18)
            a = t * math.tau * 2.1
            rr = r * (0.10 + 0.78 * t ** 1.2)
            s = np.cross((0, 1.0, 0), n)
            P = q + (0, -r * 0.92, 0) + n * r * 0.30 + np.cos(a)[:, None] * rr[:, None] * s + np.sin(a)[:, None] * rr[:, None] * np.array([0, 1.0, 0]) + ((1 - t) * r * 0.45)[:, None] * n
            L.tube(bag, 'escargot_coquille', P, r * (0.12 + 0.40 * t ** 1.1), 6, unit=True)
        elif k in (0, 6):
            K.ball(bag, 'lueur_spores', q + n * 0.012 + (0, -0.022, 0), 0.0135, tuple(n), 5, 8)
        else:                                                             # glands
            K.ball(bag, 'gland', q + n * 0.010 + (0, -0.024, 0), 0.0125, (0, 1.0, 0), 5, 8, 1.35)
            K.dome(bag, 'gland_cupule', q + n * 0.010 + (0, -0.014, 0), (0, 1.0, 0), 0.0145, 0.7, 8, 2)
    # Dans le dos : le berceau d'écorce et les trois petits
    axe = X.repere((0, 0.0, 1.0), (0, 1.0, 0.16))
    dans = D.berceau(bag, 'ecorce_souche', 'mousse_masse', (0.0, 0.985, 0.345), axe, 0.118, 0.215)
    for k, (x, z, high, r, lean) in enumerate(((0.000, -0.020, 0.255, 0.066, 0.02), (-0.066, 0.012, 0.195, 0.052, -0.30), (0.062, 0.006, 0.170, 0.048, 0.34))):
        D.petit(bag, dans(x, 0.060, z), (-lean, 1.0, 0.12), high, r, (-lean * 0.6, 0.0, 1.0), 3 + k)
    for s in (-1, 1):
        D.racine(bag, 'racine_brune', pousse(mousse, [(s * 0.105, 1.060, 0.235), (s * 0.160, 1.260, 0.225), (s * 0.180, 1.430, 0.100), (s * 0.160, 1.440, -0.050), (s * 0.130, 1.340, -0.130), (s * 0.150, 1.160, -0.170)], 0.024), 0.018, 0.008, 6, 26, 3 + s, 0.12, 3)
        D.racine(bag, 'racine_brune', pousse(mousse, [(s * 0.100, 1.010, 0.230), (s * 0.200, 1.010, 0.120), (s * 0.225, 0.990, -0.020)], 0.026), 0.016, 0.007, 6, 16, 7 + s, 0.12, 2)
    p.bag('torse', bag, 50)
    # Bras : fougères qui retombent, manches de mousse, bracelets de racines
    b, fern = L.Kitbag(), L.Kitbag()
    arm = vol['bras']
    for k, a in enumerate((0.55, 1.15, 1.75, 2.45)):
        w = np.array([math.sin(a), 0, -math.cos(a)])
        K.fern(fern, 'feuille_%d' % (0 if k != 2 else 1), 'racine_brune', np.array([0.010, 0.074, 0.0]) + w * 0.050, L.unit(w + (0, 0.30, 0)), 0.225, 0.084, 8, 1.05, 50 + k)
    for y, long in ((0.030, 0.085), (-0.030, 0.085)):
        D.frange_mousse(b, arm, np.array([H._around(arm, y, a, (0, 0), 0.004) for a in np.linspace(0.1, math.tau, 20)]), long, int(90 + y * 300), gap=0.023)
    D.racines_bras(b, 'racine_brune', arm, -0.120, -0.210, 0.0088, 1.5, n=20, seed=3)
    p.bag('bras_d', b, 50)
    p.bag('bras_d', fern, 60, False)
    b = L.Kitbag()
    fore = vol['avant']
    H.fut(b, 'ecorce_corset', fore, (-0.055, -0.110, -0.165, -0.210), 14, 0.010, (0, -0.010), 0.0050, 0.0044, 'racine_brune')
    D.racines_bras(b, 'racine_brune', fore, -0.040, -0.228, 0.0078, 1.7, (0, -0.010), 24, 5, 0.016)
    D.bouquet(b, H._around(fore, -0.115, 1.30, (0, -0.010), 0.014), (1.0, 0.45, -0.20), 4, 0.025, 4, 0.026)
    G.deux_cotes(p, 'avant_bras', b, 50)
    # Jambes
    b = L.Kitbag()
    shin = vol['tibia']
    for y, long in ((-0.060, 0.080), (-0.125, 0.080), (-0.190, 0.080)):
        D.frange_mousse(b, shin, np.array([H._around(shin, y, a, (0, 0), 0.006) for a in np.linspace(0, math.tau, 18)[:-1]]), long, int(-y * 400), gap=0.024, closed=True)
    D.racines_bras(b, 'racine_brune', shin, -0.200, -0.300, 0.0088, 1.6, n=20, seed=9)
    p.bag('tibia_d', b, 50)
    # Tête : le grand chapeau, son voile dans la nuque, sa marmaille au sommet
    b = L.Kitbag()
    at, r, haut = (0.0, 1.586, -0.060), 0.372, 0.176
    sur = D.chapeau(b, 'dessus_amanite', 'lueur_lamelles', at, r, haut, 8, 0.13, -0.05, 46, 0.040, 0.13, entaille=((2.0, 0.12, 0.13), (5.0, 0.16, 0.10)))
    for k in range(34):
        a, u = k * 2.399 + 0.9 + rnd.uniform(-0.16, 0.16), 0.22 + 0.73 * math.sqrt((k + 0.5) / 34)
        q, n = sur(a, u)
        D.verrue(b, 'verrue', q - n * 0.002, n, (0.0125 + 0.0235 * rnd.random() ** 1.6) * (1.15 - 0.35 * u), 300 + k)
    for k, (x, z, high, r_, lean) in enumerate(((0.010, -0.010, 0.120, 0.074, 0.05), (-0.072, 0.020, 0.074, 0.050, -0.40), (0.074, 0.034, 0.066, 0.046, 0.46))):    # trois jeunes amanites en couronne
        q, _ = sur(math.atan2(x, -z), math.hypot(x, z) / r)
        D.champignon(b, q - (0, 0.010, 0), (lean, 1.0, 0.04), high, r_, 70 + k, 'chapeau_petit', 'pied_champi', 18, True)
    q, n = sur(-0.62, 0.72)
    D.bouquet(b, q - n * 0.006, L.unit(n + (0, 0.5, 0)), 5, 0.028, 14, 0.034)
    q, n = sur(0.80, 0.70)
    K.snail(b, 'escargot_coquille', 'escargot_corps', q - n * 0.002, n, (-1.0, 0.0, 0.10), 0.036)
    A_ = np.linspace(1.98, math.tau - 1.98, 21)                          # le voile
    dent = [rnd.uniform(-0.030, 0.045) for _ in A_]
    Gv = np.array([[(np.array(at) + (((0.262 + 0.050 * t + 0.010 * t * math.sin(9 * a)) * math.sin(a)), -0.004 - (0.165 + dent[j]) * t + 0.045 * math.cos(a) * -1 * 0.4, -(0.262 + 0.030 * t + 0.010 * t * math.sin(9 * a)) * math.cos(a))) for j, a in enumerate(A_)] for t in (0.0, 0.35, 0.7, 1.0)])
    H.coque(b, 'voile_amanite', Gv, 0.0035, L.unit((Gv - np.array(at)) * (1, 0, 1)))
    for j in range(1, 21, 3):                                             # gouttes de rosée au bord du voile
        K.ball(b, 'lueur_spores', Gv[-1, j] + (0, -0.010, 0), 0.0085, (0, 1.0, 0), 4, 7, 1.2)
    K.closed_tube(b, 'mousse_masse', [np.array([0.188 * math.sin(a), 1.574, -0.108 - 0.192 * math.cos(a)]) for a in np.arange(26) / 26 * math.tau], [0.022 + 0.004 * math.sin(5 * a) for a in np.arange(26) / 26 * math.tau], 6, (0, 1.0, 0))
    roots = [np.asarray(v.sur(s * x, y, 0.004), float) for s in (-1, 1) for x, y in ((0.156, 0.078), (0.163, 0.062), (0.168, 0.044), (0.171, 0.026), (0.148, 0.090))]
    K.hang(b, 'brins_mycelium', v.f, v.f.settle(np.array(roots), 0.004), 0.225, 0.017, 0.012, 6, 0.10, 0.30, 5, True, 0.30, 0.98)
    chin = [v.at(x, -0.150 + 0.9 * x * x, 0.150 - 1.0 * x * x) for x in np.linspace(-0.040, 0.040, 6)]
    K.hang(b, 'brins_mycelium', v.f, v.f.settle(np.array(chin, float), 0.002), 0.060, 0.013, 0.010, 4, 0.18, 0.55, 7, True, 0.30, 0.85)
    # Pipe de racine : le fourneau luit
    line = L.spline(np.array([v.at(*q) for q in v.fente], float), 61)
    q = line[14] + (0, v.baille * 0.2, 0.012)
    w = L.unit(np.array([-0.50, -0.34, -0.80]))
    P = [q, q + w * 0.060 + (0, -0.012, 0), q + w * 0.125 + (0, -0.030, 0), q + w * 0.165 + (0, -0.018, 0)]
    L.tube(b, 'bois_pipe', P, [0.0050, 0.0058, 0.0074, 0.0140], 7, n=12)
    R.tourne(b, 'bois_pipe', [(0.0190, 0.044), (0.0228, 0.038), (0.0222, 0.016), (0.0160, 0.002), (0.0, -0.006)], 14, P[-1], inner=0.0046)
    K.dome(b, 'lueur_spores', P[-1] + (0, 0.031, 0), (0, 1.0, 0), 0.0168, 0.75, 10, 3)
    tip = np.asarray(v.at(*v.nez[-2]), float)
    D.champignon(b, tip + (0.006, 0.022, -0.004), (0.18, 1.0, -0.25), 0.030, 0.0160, 12, sides=12)
    for s, part in ((1, 0.55), (-1, 0.40), (-1, 0.70)):
        q = v.oreille(s, part, 0.86)
        D.bouquet(b, q - (0, 0.004, 0), (0.2 * s, 1.0, -0.2), 2, 0.019, 30 + s, 0.014)
    for s in (-1, 1):                                                     # escargots en boucles d'oreilles
        q = v.oreille(s, 0.62, -0.86)
        K.rope(b, 'corde', [q, q + (0, -0.026, 0)], 0.0028, 3, sides=4)
        K.snail(b, 'escargot_coquille', 'escargot_corps', q + (0, -0.032, 0), (0, -1.0, 0), (0, 0, -1.0), 0.0165)
    p.bag('tete', b, 50)
    # --- Peinture
    G.peindre(p, v, 'prune', (222, 178, 74), 42, 0.7)
    D.matieres(p)
    p.paint(dessus_amanite=D.peau_chapeau(at, r, (50, 11, 15), (82, 25, 20), (182, 168, 136), 5, 0.0, 0.45, (132, 74, 46)), lueur_lamelles=D.lamelles(at, r, nombre=72, force=0.88), verrue=lambda t: E.drap(t, (106, 92, 70), (182, 168, 138), 6, dirt=0.40), bois_pipe=lambda t: M.timber(t, (70, 40, 22), (142, 94, 52), 6, rings=70.0),
            ecorce_corset=D.ecorce((30, 24, 24), (92, 78, 68), 5, (70, 84, 44), 0.30), voile_amanite=lambda t: E.drap(t, (112, 102, 84), (188, 176, 150), 7, dirt=0.45, worn=0.4), gland=lambda t: M.timber(t, (70, 48, 26), (140, 104, 58), 5, rings=60.0), gland_cupule=lambda t: E.drap(t, (48, 36, 26), (104, 82, 58), 4, dirt=0.3),
            chair_petit=lambda t: E.drap(t, (128, 112, 92), (182, 166, 140), 4, dirt=0.25), lueur_petit=lambda t: (np.full((len(t), 3), (250, 196, 84), F), np.zeros(len(t), F)), noir_petit=E.uni((22, 16, 18)))
    p.tile(tramete=T.Swatch(D.tramete_tile(3), 0.150, 0.24, 1.2, unit=True),
           chapeau_petit=T.Swatch(M.cap_tile((66, 13, 15), (94, 30, 22), (186, 172, 142), (40, 146, 128), 6, spots=0.62), 0.12, 0.20, 1.2, unit=True),
           brins_mycelium=T.Swatch(M.strand_tile((104, 98, 84), (158, 152, 132), (194, 190, 170), 7, 26, wave=0.05, gap=0.5), 0.12, 0.05, 1.0, unit=True))
    p.finesse('tete_dessus_amanite', 1.2)
    return p, D.masse_morille(), D.bouclier_grave()


def trois():
    """Cœur-de-Géode : il croque les cristaux de la mine depuis l'enfance, et ils ont fini par percer.
    Ils lui font une couronne, des défenses, une crête dans le dos et un cœur qui luit. Manteau de
    peaux de rats, roue de wagonnet à la ceinture, lampe de mineur."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(203)
    v = G.Tete(largeur=1.04, crane=0.96, machoire=1.20, menton=1.30, galoche=1.00, joues=0.10, pommettes=1.40, arcade=1.35, fronce=1.10, leve=0.42, tombe=-0.05, oreille=0.96, oreille_haut=1.08, sourire=0.10, gueule=0.62, bouche=1.06, nez=0.74, nez_gros=1.16, crochu=1.30, bosse=1.90, oeil=1.06, ouvert=0.72, pente=0.30, rides=1.10, verrues=3, dechire=((1, 0.62, 1.0, 0.020), (-1, 0.48, -1.0, 0.016), (-1, 0.80, 1.0, 0.012)), seed=203)
    ex, ey, ef, er = v.oeil
    zig = lambda pts: [v.at(*q) for q in pts]
    fentes_tete = Y.fendre(v.f, [zig([(ex + 0.030, ey - 0.020, 0.170), (ex + 0.040, ey - 0.052, 0.160), (ex + 0.026, ey - 0.078, 0.160), (ex + 0.044, ey - 0.112, 0.130)]),
                                 zig([(ex + 0.004, ey - 0.036, 0.180), (ex - 0.010, ey - 0.056, 0.180), (ex + 0.002, ey - 0.080, 0.170)]),
                                 zig([(ex + 0.040, ey + 0.010, 0.160), (ex + 0.062, ey + 0.000, 0.130), (ex + 0.076, ey + 0.016, 0.100), (ex + 0.092, ey - 0.004, 0.070)]),
                                 zig([(ex - 0.006, ey + 0.040, 0.190), (ex - 0.022, ey + 0.060, 0.190), (ex - 0.012, ey + 0.084, 0.170)])], 0.0085, 0.0052, 12)
    note = {}
    X0, Y0, OV = 0.0, 1.168, 1.18                                         # le cœur : milieu et étirement

    def sculpte(f):
        f.ell((0.092, 1.262, -0.108), (0.084, 0.052, 0.034), 0.030, (0.10, 0.28, 0.22), both=True)          # pectoraux
        for y in (1.040, 0.984, 0.930):                                   # ventre en tablettes
            f.stroke([np.asarray(f.front(x, y - 0.10 * abs(x)), float) for x in np.linspace(-0.082, 0.082, 7)], 0.0150, 0.0062, 0.0020, 0.6)
        f.stroke([np.asarray(f.front(0.0, y), float) for y in np.linspace(1.080, 0.890, 8)], 0.0140, 0.0065, 0.0020, 0.5)
        q = np.asarray(f.front(X0, Y0), float)
        note['coeur'] = q
        a = np.arange(17) / 16 * math.tau
        f.path([np.asarray(f.front(X0 + 0.084 * math.sin(k), Y0 + 0.084 * OV * math.cos(k)), float) + (0, 0, 0.006) for k in a], [0.017] * 17, 0.024, 34)
        f.ell(q + (0, 0, -0.004), (0.070, 0.070 * OV, 0.052), 0.010, None, 'cut')
        lines = []
        for k, sens in enumerate((0.45, 1.20, 1.95, 2.60, 3.35, 4.15, 4.90, 5.75)):
            for P in Y.brisees((X0 + 0.100 * math.sin(sens), Y0 + 0.100 * OV * math.cos(sens)), sens, 0.027, 5 if k % 2 else 6, 40 + k, 0.62):
                P = P[np.abs(P[:, 0]) < 0.158]
                P = P[(P[:, 1] > 0.900) & (P[:, 1] < 1.392)]
                if len(P) > 2:
                    lines.append([np.asarray(f.front(x, y), float) for x, y in P])
        note['fentes'] = Y.fendre(f, lines, 0.0100, 0.0065, 12)
    pres_coeur = lambda q: np.where((q[:, 2] < -0.02) & (np.abs(q[:, 0]) < 0.19) & (q[:, 1] > 0.90), 0.45, 1.0)
    vol = G.nu(p, v, ventre=0.55, maigre=0.55, bosse=1.10, gros=1.28, carrure=1.16, dents=dict(haut=9, bas=7, crocs=None, seed=5, manque=0.15), tris=(3300, 1000, 4600), sculpte=sculpte, poids=pres_coeur, yeux=(-1,))
    trunk = vol['tronc']
    # Bassin : pagne de fourrure, ceinture à roue, bannière de la mine, lampe, chaîne
    ob, sac = jupon(trunk, 0.560, (0.282, 0.258), 9, 0.012, 0.045, 31, name='pagne', mat='poil_masse', tris=800, r0=(0.214, 0.188))
    p.put('bassin', ob)
    low, poil = L.Kitbag(), L.Kitbag()
    fil = lambda a: 0.858 - 0.032 * math.cos(a) - 0.012
    A_ = np.linspace(0.46, math.tau - 0.46, 41)
    vers_bas = np.stack([np.sin(A_) * 0.42, -np.ones(41), -np.cos(A_) * 0.42], 1)
    for dy, long, seed in ((0.040, 0.120, 3), (0.140, 0.125, 5), (0.232, 0.120, 7)):
        B.ourlet_fourrure(poil, 'poil_col', np.array([H._around(sac, fil(a) - dy, a, VENTRE, 0.005) for a in A_], float), L.unit(vers_bas), long, 0.046, seed, rows=1, wide=0.078)
    p.bag('bassin', poil, 60, False)
    B.ceinture(p, sac, 0.858, 0.062, tilt=0.032, bag=low, a=0.0, boucle=None, lift=0.010, clous=0.080)
    q, out = _attache(sac, fil(0.0) + 0.012, 0.0, 0.034)
    Y.roue(low, 'metal_jante', q, out + (0, 0.10, 0), 0.052, 6, 0.0096, 0.3)
    H.pan(low, 'etoffe_banniere', sac, 0.0, fil(0.0) - 0.004, 0.415, 0.214, 0.022, 0.040, 11, 7, 0.0055, 0.010, 1.02, 0.030, 8, VENTRE, point=0.055)
    for s in (-1, 1):                                                     # tôles de wagonnet sur les hanches
        Gp, Np = H.pan(low, 'metal_tole', sac, s * 0.86, fil(0.86) - 0.004, 0.660, 0.138, 0.030, 0.026, 4, 4, 0.0060, 0.0, 0.92, 0.0, 6 + s, VENTRE)
        H.jonc(low, 'metal_fers', Gp, Np, 0.0050, 5, 0.002)
        for i, j in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
            K.dome(low, 'metal_fers', Gp[i, j] * 0.72 + Gp[1, 1 if j == 0 else 2] * 0.28 + Np[i, j] * 0.004, Np[i, j], 0.0075, 0.6, 7, 1)
    for a0, a1, drop in ((0.95, 2.05, 0.085),):                           # chaîne, du côté que l'écu ne cache pas
        P, N_ = [], []
        for u in np.linspace(0, 1, 9):
            a = a0 + (a1 - a0) * u
            P.append(H._around(sac, fil(a) - 0.004 - drop * math.sin(math.pi * u), a, VENTRE, 0.056))
            N_.append((math.sin(a), 0, -math.cos(a)))
        K.chain(low, 'metal_fers', np.array(P, float), 0.046, 0.0062, np.array(N_), 8, 4)
    q, out = _attache(sac, fil(0.52) - 0.020, 0.52, 0.074)
    L.tube(low, 'metal_laiton', [q + (0, 0.032, 0) - out * 0.040, q + (0, 0.030, 0) - out * 0.012, q + (0, 0.006, 0)], [0.0042, 0.0042, 0.0036], 5, n=6)
    lampe = K.lantern(low, 'metal_laiton', 'lueur_lampe', q, 0.040, 0.078)
    p.bag('bassin', low, 46)
    # Torse : le cœur, ses éclats et ses fentes
    bag = L.Kitbag()
    bord = Y.demi(bag, note['coeur'] + (0, 0, 0.003), (0, 0.06, -1.0), 0.080, 5, nombre=15, long=1.30, gros=0.185, ecorce=False, pans=22, profond=0.44, ecarte=0.95, ovale=OV)
    Y.eboulis(bag, trunk, bord + L.unit(bord - note['coeur']) * 0.010, 8, (0.012, 0.022))
    Y.filets(bag, 'lueur_filon', note['fentes'], 0.0036)
    # Crête de cristaux le long du dos
    for k in range(8):
        y = 1.420 - 0.064 * k
        q = np.asarray(trunk.back(0.014 * (1 if k % 2 else -1), y), float)
        big = 0.45 + 0.55 * math.sin(math.pi * (k + 1.4) / 9.2)
        N.cristal(bag, 'lueur_cristal', q + (0, 0, -0.030 + 0.010 * k), (rnd.uniform(-0.18, 0.18), 0.70 - 0.05 * k, 1.0), 0.420 * big, 0.041 * (0.6 + 0.4 * big), 200 + k, 6, 0.30, 0.4)
        for s in (-1, 1):
            q = np.asarray(trunk.back(s * (0.052 + 0.012 * (k % 2)), y - 0.026), float)
            N.cristal(bag, 'lueur_cristal', q + (0, 0, -0.026 + 0.008 * k), (s * rnd.uniform(0.40, 0.70), 0.46, 1.0), 0.270 * big * rnd.uniform(0.8, 1.2), 0.0255, 220 + 2 * k + (s > 0), 6, 0.30, 0.4)
    # Manteau de peaux de rats, col à queues, chaîne d'agrafe
    fur = L.Kitbag()
    Gc, Nc_ = H.cape(bag, 'poil_masse', 1.450, 0.470, 1.42, None, 0.300, 0.075, (0.215, 0.305), 12, 27, 6, 0.022, 0.009, 0.050, 14, (0, 0.020))
    for i, long, seed in ((11.0, 0.115, 21), (9.1, 0.158, 23), (7.2, 0.158, 25), (5.3, 0.152, 27), (3.4, 0.140, 28)):
        c = np.linspace(0, 26, 40)
        r_ = np.clip(i + (0.55 * np.sin(c * 0.55 + seed) + 0.30 * np.sin(c * 1.35 + 2 * seed)) * (i < 11), 0, 10.999)
        j, k = np.minimum(r_.astype(int), 10), np.minimum(c.astype(int), 25)
        fr, fc = (r_ - j)[:, None], (c - k)[:, None]
        lit = lambda Z: (Z[j, k] * (1 - fc) + Z[j, k + 1] * fc) * (1 - fr) + (Z[j + 1, k] * (1 - fc) + Z[j + 1, k + 1] * fc) * fr
        row, nor = lit(Gc), L.unit(lit(Nc_))
        B.ourlet_fourrure(fur, 'poil_col', row + nor * 0.007, L.unit(nor * 0.30 + (0, -1.0, 0)), long, 0.049, seed, rows=1, wide=0.096)
    hem = lambda a: 1.362 - 0.010 * math.cos(a) - (0.060 if math.cos(a) < 0 else 0.0) * abs(math.cos(a))
    Gm, Nm = H.mantelet(bag, 'poil_masse', trunk, hem, 0.62, 0.88, 1.468, 6, 25, 0.014, 0.018, seed=5)
    for i, long in ((5, 0.085), (3, 0.075), (1, 0.060)):
        row, nor = K.resample(Gm[i], 40), L.unit(K.resample(Nm[i], 40))
        B.ourlet_fourrure(fur, 'poil_col', row + nor * 0.008, L.unit(nor * 0.60 + (0, -0.80, 0)), long, 0.033, 30 + i, rows=1, wide=0.057)
    p.bag('torse', fur, 60, False)
    row, nor = K.resample(Gm[5], 13), L.unit(K.resample(Nm[5], 13))
    N.queues(bag, 'queue_rat', [row[i] + nor[i] * 0.010 for i in (0, 1, 2, 10, 11, 12)], [nor[i] for i in (0, 1, 2, 10, 11, 12)], 0.190, 0.0085, 4)
    agrafes = [np.asarray(H._around(trunk, 1.392, a, (0, 0.012), 0.034), float) for a in (-0.80, 0.80)]
    for q, a in zip(agrafes, (-0.80, 0.80)):
        n = np.array([math.sin(a), 0.25, -math.cos(a)])
        K.dome(bag, 'metal_jante', q, n, 0.030, 0.40, 12, 3)
        X.anneau(bag, 'metal_fers', q, 0.031, 0.0060, n, 14, 5)
    K.chain(bag, 'metal_fers', [agrafes[0] + (0.012, -0.020, -0.004)] + [np.asarray(H._around(trunk, y, a, (0, 0.012), 0.014), float) for a, y in ((-0.45, 1.335), (0.0, 1.312), (0.45, 1.335))] + [agrafes[1] + (-0.012, -0.020, -0.004)], 0.040, 0.0056, None, 8, 4)
    p.bag('torse', bag, 38)
    # Bras : épaules éclatées en géodes, fentes jusqu'au coude
    b = L.Kitbag()
    arm = vol['bras']
    bord = Y.demi(b, (0.030, 0.052, -0.010), (0.72, 0.80, -0.46), 0.096, 7, nombre=12, long=1.95, gros=0.265, profond=0.40, ecarte=0.85)
    Y.eboulis(b, arm, [H._around(arm, y, a, (0, 0), 0.0) for a, y in ((-0.7, -0.045), (0.1, -0.060), (0.9, -0.058), (1.7, -0.050), (2.5, -0.058), (0.5, -0.098), (1.4, -0.092))], 9, (0.013, 0.025))
    lines = []
    for k, (a0, y0) in enumerate(((-0.25, -0.085), (0.95, -0.110), (2.20, -0.080))):
        for P in Y.brisees((a0 * 0.075, y0), math.pi, 0.030, 5, 70 + k, 0.60):
            lines.append([H._around(arm, max(y, -0.255), x / 0.075, (0, 0), 0.0) for x, y in P])
    Y.filets(b, 'lueur_filon', Y.fendre(arm, lines, n=11, creuse=False), 0.0034, 0.0010)
    p.bag('bras_d', b, 38)
    b = L.Kitbag()
    fore = vol['avant']
    H.fut(b, 'cuir_lacet', fore, (-0.040, -0.110, -0.170, -0.232), 14, 0.006, (0, -0.010), 0.0050, 0.0040, 'cuir_lacet')
    for y0, y1, lift in ((-0.158, -0.216, 0.0120), (-0.108, -0.170, 0.0155), (-0.056, -0.120, 0.0190)):
        H.fut(b, 'metal_tole', fore, (y0, (y0 + y1) / 2, y1), 14, lift, (0, -0.010), 0.0060, 0.0050, 'metal_fers')
    for y in (-0.074, -0.196):
        for a in np.arange(7) / 7 * math.tau:
            K.dome(b, 'metal_fers', np.asarray(H._around(fore, y, a, (0, -0.010), 0.0245 if y > -0.1 else 0.0175), float), (math.sin(a), 0, -math.cos(a)), 0.0068, 0.6, 6, 1)
    N.grappe(b, 'lueur_cristal', H._around(fore, -0.128, 1.20, (0, -0.010), 0.010), (1.0, 0.30, -0.40), 6, 0.078, 0.0125, 6, 0.022, 0.8, 'roche')
    G.deux_cotes(p, 'avant_bras', b, 38)
    # Jambes : genoux de géode, jambières de tôle
    b = L.Kitbag()
    shin = vol['tibia']
    N.grappe(b, 'lueur_cristal', (0.002, 0.006, -0.048), (0.05, 0.42, -1.0), 7, 0.092, 0.0165, 12, 0.030, 0.85, 'roche')
    H.fut(b, 'cuir_lacet', shin, (-0.060, -0.150, -0.230, -0.300), 14, 0.006, (0, 0.010), 0.0050, 0.0040, 'cuir_lacet')
    for y0, y1, lift, wide in ((-0.196, -0.274, 0.0130, 1.15), (-0.138, -0.212, 0.0165, 1.25), (-0.080, -0.154, 0.0200, 1.35)):   # lames de tôle, une arête devant
        A2 = np.linspace(-wide, wide, 9)
        Gj = np.array([[H._around(shin, y - 0.012 * (1 - abs(a) / wide) * (y < (y0 + y1) / 2), a, (0, 0.010), lift + 0.012 * max(1 - abs(a) / 0.5, 0)) for a in A2] for y in np.linspace(y0, y1, 4)], float)
        Nj = H.coque(b, 'metal_tole', Gj, 0.0060)
        H.jonc(b, 'metal_fers', Gj, Nj, 0.0048, 5, 0.001)
        for j in (1, -2):
            K.dome(b, 'metal_fers', (Gj[1, j] + Gj[2, j]) / 2 + Nj[1, j] * 0.004, Nj[1, j], 0.0078, 0.6, 6, 1)
    p.bag('tibia_d', b, 38)
    f_ = L.Kitbag()
    C_ = np.arange(19) / 18 * math.tau
    B.ourlet_fourrure(f_, 'poil_col', np.array([H._around(shin, -0.285, a, (0, 0.006), 0.004) for a in C_], float), L.unit(np.stack([np.sin(C_) * 0.6, -np.ones(19), -np.cos(C_) * 0.6], 1)), 0.070, 0.024, 9, rows=1, wide=0.040)
    p.bag('tibia_d', f_, 60, False)
    # Tête : cercle de fer percé par la couronne de cristaux, défenses, œil de pierre
    b, g = L.Kitbag(), L.Kitbag()
    os_ = v.casque(0.0030)
    tour = lambda a, y, lift=0.0: np.asarray(os_.around(y - 0.010 * math.cos(a), a, (0, G.CENTRE[2])), float) + np.array([math.sin(a), 0, -math.cos(a)]) * lift
    loop = K.smooth_line(np.array([tour(a, 1.584, 0.004) for a in np.arange(36) / 36 * math.tau]), 2, True)
    R.cercle(b, 'metal_tole', loop, 0.038, 0.0065, (0, 1.0, 0.10), 12, 'metal_fers')
    for k in range(13):                                                   # la couronne : courte devant, haute derrière
        a = k / 13 * math.tau + rnd.uniform(-0.08, 0.08)
        arr = (1 - math.cos(a)) / 2
        q = tour(a, 1.604)
        d = np.array([0.42 * math.sin(a), 1.0, -0.34 * math.cos(a) + 0.10])
        N.cristal(g, 'lueur_cristal', q * 0.88 + np.array([0, 1.590, G.CENTRE[2]]) * 0.12, d + (rnd.uniform(-0.08, 0.08), 0, rnd.uniform(-0.08, 0.08)), (0.150 + 0.170 * arr) * (1.0 if k % 2 == 0 else 0.72) * rnd.uniform(0.92, 1.08), 0.0235 + 0.011 * arr, 300 + k, 6, 0.28, 0.4)
        for e in (-1, 1):
            c = a + e * 0.17
            N.cristal(g, 'lueur_cristal', tour(c, 1.602, -0.006), (0.75 * math.sin(c), 1.0, -0.70 * math.cos(c)), 0.074 * rnd.uniform(0.75, 1.25), 0.0125, 330 + 2 * k + (e > 0), 6, 0.30, 0.4)
    for k in range(6):                                                    # au sommet, les plus hauts
        a, q = k * 2.4, 0.070 * math.sqrt(k / 5)
        top = np.asarray(os_.top(q * math.sin(a), G.CENTRE[2] + 0.030 - q * math.cos(a)), float)
        N.cristal(g, 'lueur_cristal', top + (0, -0.030, 0), (0.30 * math.sin(a) * (k > 0) + 0.03, 1.0, -0.26 * math.cos(a) * (k > 0) + 0.14), 0.355 - 0.026 * k, 0.0330 - 0.002 * k, 360 + k, 6, 0.24, 0.4)
    Y.eboulis(b, os_, [tour(a, 1.612) for a in np.arange(15) / 15 * math.tau + 0.1], 14, (0.011, 0.020))
    N.grappe(g, 'lueur_cristal', v.at(ex + 0.004, ey + 0.002, ef - 0.004), (0.62, 0.42, -0.90), 9, 0.128, 0.0205, 41, 0.030, 0.95)        # l'œil de pierre
    Y.filets(b, 'lueur_filon', fentes_tete, 0.0036)
    line = L.spline(np.array([v.at(*q) for q in v.fente], float), 61)
    for i, s, long, r in ((12, -1, 0.098, 0.0150), (48, 1, 0.112, 0.0160), (19, -1, 0.052, 0.0098), (41, 1, 0.046, 0.0092)):     # défenses
        N.cristal(g, 'lueur_cristal', line[i] + (0, -v.baille - 0.014, 0.006), (s * 0.20, 1.0, -0.36), long, r, 370 + i, 6, 0.55, 0.3)
    for k, x in enumerate((0.0, 0.026, -0.024, 0.050, -0.048)):           # barbiche
        q = np.asarray(v.f.settle(np.array([v.at(x, -0.176 + 1.2 * x * x, 0.176 - 1.0 * abs(x))]))[0], float)
        N.cristal(g, 'lueur_cristal', q + (0, 0.010, 0.008), (x * 5, -1.0, -0.30), 0.088 - 0.9 * abs(x), 0.0125 - 0.05 * abs(x), 380 + k, 6, 0.40, 0.3)
    for s, part, n_, long in ((1, 0.34, 4, 0.070), (-1, 0.40, 4, 0.066), (1, 0.86, 3, 0.050), (-1, 0.62, 3, 0.054)):               # oreilles
        N.grappe(g, 'lueur_cristal', v.oreille(s, part, 0.78), (s * 0.25, 1.0, -0.12), n_, long, 0.0105, 50 + int(part * 100) + s, 0.016, 0.6)
    for s, part in ((1, 0.55), (-1, 0.66)):
        X.anneau(b, 'metal_fers', v.oreille(s, part, -0.90) + np.array([0, -0.014, 0]), 0.0190, 0.0038, (0.3, 0, 1.0), 14, 5)
    p.bag('tete', b, 46)
    p.bag('tete', g, 18)
    # --- Peinture : la peau tourne à la pierre autour du cœur, la lueur y déteint
    o = note['coeur'].astype(F)

    def pierreuse(t, c, h):
        d = np.sqrt(((t.P - o) * np.array([1.0, 1.0 / OV, 1.0], F) ** 1).astype(F) ** 2 @ np.ones(3, F))
        n = L.pmap(lambda q: L.fbm(q, 24, 3, 6), t.P)
        roc, relief = M.rock(t, (38, 36, 48), (116, 110, 128), 4, cell=18.0)
        k = L.step(0.200, 0.095, d + 0.045 * n) * (t.P[:, 1] > 0.6)
        c = L.mix(c, roc, k * 0.85)
        halo = np.clip(0.55 * L.step(0.150, 0.075, d) + 0.70 * Y.pres(t.P, note['fentes'], 0.016), 0, 1) * (t.P[:, 1] > 0.6)
        return L.mix(c, (128, 78, 186), halo * 0.55), h + relief * k

    def fendue(t, q, c, h):
        return L.mix(c, (128, 78, 186), Y.pres(t.P, fentes_tete, 0.013) * 0.50), h
    G.peindre(p, v, 'basalte', (226, 166, 44), 43, 0.5, corps=G.peau('basalte', 43, 0.5, G.ventre_clair, extra=pierreuse), extra=fendue)
    Y.matieres(p)
    p.paint(poil_masse=N.fourrure_rat((18, 17, 20), (46, 43, 48), (84, 78, 80), (0, -1.0, 0), 6), etoffe_banniere=Y.banniere(lambda t: E.drap(t, (34, 20, 44), (82, 54, 98), 9, dirt=0.55, worn=0.45, bleach=1.2), Y.PICS, (0.0, 0.665), 0.52, 0.086),
            metal_fers=acier(0.45, 0.6, 4), metal_tole=lambda t: E.acier(t, (30, 30, 34), (104, 104, 110), 0.55, 0.70, 8, scratch=0.9), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.25), metal_boucle=acier(0.45, 0.6, 4), metal_jante=lambda t: E.acier(t, (40, 41, 46), (150, 152, 158), 0.80, 0.20, 6, scratch=1.0), cuir_ceinture=E.cuir((28, 21, 17), (78, 56, 40), width=0.062, seed=6), cuir_lacet=E.cuir((26, 20, 17), (72, 54, 40), seed=5))
    p.tile(lueur_lampe=T.Swatch(M.lamp_tile((70, 34, 12), (214, 124, 40), (255, 214, 128), 6), 0.10, 0.20, 0.9, unit=True, shade=1.0))
    p.finesse('tete_lueur_cristal', 1.25)
    p.finesse('torse_lueur_cristal', 1.2)
    p.finesse('bassin_etoffe_banniere', 1.4)
    return p, Y.etoile(), Y.bouclier_agate()


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE](), tete=1.50)
