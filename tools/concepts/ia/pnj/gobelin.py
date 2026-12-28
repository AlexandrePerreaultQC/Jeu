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
import mine as N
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


def _attache(field, y, a, lift):
    """Point et direction vers l'extérieur, pour pendre un objet à la ceinture."""
    return np.asarray(H._around(field, y, a, VENTRE, lift), float), np.array([math.sin(a), 0.0, -math.cos(a)])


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


TETE = next((a.split('=')[1] for a in OPTIONS if a.startswith('tete=')), 'nue')      # 18.1 : tete=nue|couteaux


def houppe(p, b, v):
    """Tête nue : une touffe de crins gras nouée d'un bout de torchon, une fourchette en travers."""
    rnd = random.Random(7)
    sol = v.f
    q0 = np.asarray(sol.top(0.0, -0.050), float)
    n = L.unit(np.array([0.0, 1.0, 0.42]))
    e1 = np.array([1.0, 0, 0])
    e2 = np.cross(n, e1)
    rond = lambda a: e1 * math.cos(a) + e2 * math.sin(a)
    for k in range(34):                                      # mèches tirées du crâne vers le nœud
        a = k / 34 * math.tau + rnd.uniform(-0.07, 0.07)
        far = rnd.uniform(0.105, 0.150) * (0.78 if math.sin(a) < -0.5 else 1.0)
        P = [np.asarray(sol.settle([q0 + rond(a) * far * u - n * 0.030 * u], 0.0028 + 0.0040 * (1 - u))[0], float) for u in (1.0, 0.72, 0.44)] + [q0 + n * 0.014 + rond(a) * 0.0215, q0 + n * 0.038 + rond(a) * 0.0135]
        P = L.spline(np.array(P), 8)
        K.lame(b, 'poil_houppe', P, np.interp(np.linspace(0, 1, 8), [0, 0.25, 0.7, 1], [0.004, 0.024, 0.022, 0.011]), L.unit(np.array([sol.normal([q], 0.01)[0] for q in P], float) + n * 0.4), 0.16, rnd)
    for k in range(34):                                      # la touffe : elle monte, puis retombe en arrière
        a = k * 2.399963
        r = 0.0045 + 0.0105 * math.sqrt((k + 0.5) / 34)
        long = rnd.uniform(0.185, 0.270) * (1.12 - 0.35 * r / 0.015)
        d = L.unit(n * 1.0 + rond(a) * (0.30 + 19 * r) * 0.8 + np.array([0, 0, 0.18]))
        c = q0 + n * 0.036 + rond(a) * r
        fall = np.array([0, -1.0, 0.25])
        P = np.array([c, c + d * long * 0.30, c + d * long * 0.62 + fall * long * 0.10, c + d * long * 0.86 + fall * long * 0.36])
        P = L.spline(P, 7)
        K.lame(b, 'poil_houppe', P, np.interp(np.linspace(0, 1, 7), [0, 0.35, 0.8, 1], [0.011, 0.025, 0.018, 0.0015]), rond(a) + n * 0.2, 0.22, rnd, True)
    for y, r in ((0.0190, 0.0262), (0.0300, 0.0248), (0.0410, 0.0230)):
        K.closed_tube(b, 'etoffe_chiffon', [q0 + n * (y + 0.0015 * math.sin(3 * a)) + rond(a) * r for a in np.arange(16) / 16 * math.tau], 0.0075, 5, n)
    for s_, long in ((-1, 0.105), (1, 0.080)):               # les deux bouts du lien
        c = q0 + n * 0.030 + rond(math.pi / 2) * 0.026 + e1 * s_ * 0.008
        P = [c, c + (s_ * 0.022, 0.006, 0.026), c + (s_ * 0.044, -0.030 * long / 0.08, 0.044), c + (s_ * 0.056, -long, 0.050)]
        H.coque(b, 'etoffe_chiffon', np.array([[np.asarray(q, float) + (e * (0.006 + 0.007 * min(i, 2)), 0, 0.004 * math.sin(i * 2 + e)) for e in (-1, 0, 1)] for i, q in enumerate(P)]), 0.0032, np.broadcast_to(np.array([0, 0.3, 1.0]), (4, 3, 3)))
    sac = L.Kitbag()
    U.fourchette(sac, 'metal_couvert', 0.245, 0.040)
    H.fusionne(b, sac, q0 + n * 0.032 + e1 * 0.118 + (0, 0.020, -0.002), X.repere((0.05, 0.2, -1.0), (1.0, 0.18, 0.0)))


def crete_couteaux(p, b, v):
    """Calotte de cuir bardée d'une bande de fer, où une rangée de lames de cuisine fait la crête."""
    rnd = random.Random(12)
    os_ = v.casque(0.0015)
    c0 = np.array([0.0, 1.500, G.CENTRE[2] + 0.022])

    def tour_bas(a):   # le bord : court sur le front, échancré aux oreilles, long sur la nuque
        return np.interp(np.abs(a), [0, 0.30, 0.75, 1.15, 1.45, 1.80, 2.3, math.pi], [1.578, 1.566, 1.558, 1.546, 1.570, 1.560, 1.505, 1.482]) + 0.0035 * np.sin(np.asarray(a) * 9.0 + 0.6)

    def bord(q):
        return ((q[:, 1] - tour_bas(np.arctan2(q[:, 0], -(q[:, 2] - c0[2])))) / 0.0040).astype(F)
    calotte, cf = H.couche(os_, bord, 0.0042, 'calotte', 'cuir_calotte', 1250, B.froisse((0.2, 1.0, 0.1), 0.0022, 14, 5))
    p.put('tete', calotte)
    dirs = lambda t: np.array([0, math.sin(t), -math.cos(t)])
    ligne = np.array([np.asarray(cf.cast(c0 + dirs(t) * 0.5, -dirs(t)), float) for t in np.linspace(0.62, 2.72, 22)])
    info = K.strap(b, 'metal_fers', cf, ligne, 0.044, 0.0060, 0.0015, 30)
    for k in range(1, len(info[0]), 2):
        for s_ in (-1, 1):
            K.dome(b, 'metal_couvert', info[0][k] + info[3][k] * s_ * 0.0165 + info[1][k] * 0.0010, info[1][k], 0.0046, 0.7, 6, 1)
    tour = []
    for a in np.arange(48) / 48 * math.tau:
        a = (a + math.pi) % math.tau - math.pi
        tour.append(np.asarray(cf.around(float(tour_bas(a)) + 0.003, a, (0.0, c0[2])), float))
    tour = np.array(tour)
    K.closed_tube(b, 'cuir_sangle', tour, 0.0034, 5)
    for k in range(0, 48, 2):                                # gros points de couture le long du bord
        q = tour[k]
        out = L.unit(q - np.array([0, q[1] - 0.05, c0[2]]))
        L.tube(b, 'corde', [q + out * 0.0020 + (0, -0.004, 0), q + out * 0.0050 + (0, 0.005, 0), q + out * 0.0016 + (0, 0.014, 0)], 0.0017, 4, n=4)
    n = 9
    for k in range(n):                                       # les lames : couteaux d'office, tranchelards, un couperet au milieu
        t = 0.80 + 1.66 * k / (n - 1)
        i = int(np.argmin(np.abs(np.linspace(0.62, 2.72, len(info[0])) - t)))
        q, m = info[0][i], info[1][i]
        long = (0.092, 0.128, 0.150, 0.176, 0.158, 0.170, 0.138, 0.112, 0.078)[k] * rnd.uniform(0.96, 1.05)
        large = (0.030, 0.034, 0.038, 0.040, 0.056, 0.038, 0.036, 0.032, 0.028)[k]
        up = L.unit(m + np.array([rnd.uniform(-0.10, 0.10), 0.10, 0.34]))
        front = L.unit(np.array([rnd.uniform(-0.30, 0.30), 0, -1.0]) - up * (np.array([0, 0, -1.0]) @ up))
        lame_cuisine(b, 'metal_tranchoir', q - m * 0.006, up, front, long, large, k == 4)
        L.tube(b, 'corde', [q + front * large * 0.62 + m * 0.004, q + np.cross(m, front) * 0.008 + m * 0.006, q - front * large * 0.45 + m * 0.004], 0.0030, 4, n=5)


def lame_cuisine(bag, mat, pied, haut, avant, long, large, couperet=False):
    """Lame de couteau sans manche, le tranchant vers l'avant ; couperet : bout carré."""
    side = L.unit(np.cross(haut, avant))
    t = np.array([0.0, 0.10, 0.30, 0.52, 0.72, 0.88, 0.97, 1.0])
    belly = np.ones(8) if couperet else np.clip(1 - np.clip((t - 0.25) / 0.75, 0, 1) ** 2.2, 0.03, 1)
    dos = np.zeros(8) if couperet else -0.10 * np.clip((t - 0.6) / 0.4, 0, 1) ** 2
    long = long * (0.72 if couperet else 1.0)
    P, g = [], []
    for u, w, d in zip(t, belly, dos):
        c = np.asarray(pied, float) + haut * long * u
        e = 0.0026 * (1 - 0.55 * u)
        back, edge = c + avant * large * (-0.42 - d), c + avant * large * (-0.42 + w)
        mid = back + (edge - back) * 0.30
        P.append([edge, mid + side * e, back + side * e, back - side * e, mid - side * e])
        g.append([1.0, 0.30, 0.0, 0.0, 0.30])
    bag.grid(mat, np.array(P), t * long, np.array([0, 0.3, 0.45, 0.55, 0.7, 1.0]) * large * 2, closed=True, caps=True, grads=np.array(g).ravel())


def un():
    """Le ferrailleur : il a vidé la cuisine d'une auberge et se bat dedans. Poêle en cuirasse, jupe de couverts, râpes aux poignets, marmite sur le dos ; sa lanterne est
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
    # Tête : à choisir (tete=nue|couteaux), puis anneaux et petite cuiller
    b = L.Kitbag()
    {'nue': houppe, 'couteaux': crete_couteaux}[TETE](p, b, v)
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
    cu = U.cuivre_noirci(4, 0.42, 0.50)
    p.paint(toile_sac=toile_de_sac((60, 47, 31), (132, 108, 74), 5, mud=(0.72, 0.56)), etoffe_torchon=U.torchon((166, 154, 126), (112, 30, 25), 0.0160, 4, 0.5, (0, -0.036), 0.15), etoffe_tablier=U.torchon((160, 148, 120), (110, 30, 25), 0.0160, 6, 0.7, plan=True),
            etoffe_chiffon=lambda t: E.drap(t, (66, 18, 16), (132, 44, 34), 7, dirt=0.5), toile_bande=bandelettes((78, 66, 50), (150, 134, 106), 0.030, 6, mud=(-0.20, -0.33)),
            metal_poele=U.sourire(U.fonte(3), 0.142, 1.044), metal_marmite=U.fonte(8, 0.35, 0.30), metal_tranchoir=lambda t: E.fil(t, (40, 41, 44), (158, 160, 162), seed=6, long=0.18, notch=0.8, rust=0.24, fuller=0.0),
            cuir_calotte=E.cuir((34, 23, 17), (92, 62, 42), width=0.30, seed=8),
            metal_couvert=lambda t: E.acier(t, (48, 47, 46), (164, 160, 150), 0.85, 0.10, 6, scratch=0.7), metal_cuivre=cu, metal_rape=U.percer(lambda t: E.acier(t, (40, 41, 44), (138, 140, 142), 0.7, 0.26, 9), U.trous_rape()),
            metal_dent=acier(0.05, 1.0, 3), metal_fers=acier(0.45, 0.6, 4), metal_boucle=lambda t: E.laiton(t, seed=3), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.3), cuir_sangle=E.cuir((40, 28, 20), (98, 70, 46), width=0.030, seed=3), cuir_ceinture=E.cuir((36, 25, 18), (92, 64, 42), width=0.046, seed=5),
            bois_manche=lambda t: M.timber(t, (70, 46, 28), (150, 110, 68), 4, rings=90.0), corde=lambda t: M.cord(t, (70, 56, 38), (150, 128, 90), 0.0075), lueur_rape=U.rape_lueur(0.056, 0.146))
    p.finesse('torse_metal_poele', 1.5)
    p.finesse('torse_lueur_rape', 1.8)
    p.tile(poil_houppe=T.Swatch(M.strand_tile((17, 15, 15), (50, 42, 38), (104, 90, 78), 9, 22, wave=0.03, gap=0.4), 0.110, 0.03, 1.0, unit=True))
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
    Gm, Nm = H.mantelet(bag, 'mousse_masse', trunk, hem, 0.42, 0.62, 1.462, 7, 27, 0.018, 0.010, folds=9, fold=0.010, jag=lambda u: 0.10 * math.sin(u * 40), seed=3)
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
    p.paint(dessus_chapeau=D.peau_chapeau(at, r, (38, 14, 25), (92, 38, 44), (172, 156, 126), 5, 0.42, 0.5, (150, 112, 90)), lueur_lamelles=D.lamelles(at, r, nombre=60, force=0.86), verrue=lambda t: E.drap(t, (120, 104, 80), (184, 170, 140), 6, dirt=0.35))
    p.tile(polypore=T.Swatch(M.cap_tile((66, 40, 28), (186, 128, 74), (240, 224, 190), (206, 188, 152), 6, spots=0, bands=0.34), 0.15, 0.22, 1.2, unit=True),
           chapeau_brun=T.Swatch(M.cap_tile((112, 66, 34), (176, 122, 66), (0, 0, 0), (206, 180, 138), 9, spots=0), 0.08, 0.12, 0.9, unit=True),
           brins_mycelium=T.Swatch(M.strand_tile((104, 98, 84), (158, 152, 132), (194, 190, 170), 7, 26, wave=0.05, gap=0.5), 0.12, 0.05, 1.0, unit=True))
    p.finesse('tete_dessus_chapeau', 1.2)
    return p, D.dague_silex(), None


def trois():
    """Le rat des galeries : il creuse la nuit sous le château et revend ce qui brille. Capuche de
    cuir rembourrée, chandelle à miroir sur le front, tablier de carrier, hotte d'osier pleine de
    cristaux qui luisent, et son rat apprivoisé sur la tête."""
    fresh()
    regime(0.60)
    p = Perso('corps')
    rnd = random.Random(183)
    v = G.Tete(largeur=0.97, leve=-0.62, tombe=0.55, oreille=1.00, oreille_haut=1.05, sourire=0.55, gueule=0.40, bouche=0.86, nez=1.18, nez_gros=0.86, crochu=0.15, bosse=0.2, joues=0.10, menton=0.85, oeil=1.24, ouvert=0.84, pente=0.10, pommettes=1.15, machoire=0.92, verrues=5, dechire=((-1, 0.55, -1.0, 0.014), (1, 0.78, 1.0, 0.012)), seed=183)
    vol = G.nu(p, v, ventre=0.74, maigre=0.70, bosse=1.15, dents=dict(haut=8, bas=8, crocs=None, seed=8, manque=0.25))
    trunk = vol['tronc']
    # Chemise de toile, jupon du même tissu
    limp = B.froisse((0.1, -1, 0.1), 0.0075, 8, 12)

    def col(q):
        ring = np.hypot(q[:, 0] / 0.150, (q[:, 2] + 0.02) / 0.140)
        neck = np.where(q[:, 1] > 1.36, (ring - 1) * 0.14, 1.0)
        arm = (0.262 - np.abs(q[:, 0])) + 0.25 * np.maximum(1.30 - q[:, 1], 0)
        return (np.minimum(neck, arm) / 0.008).astype(F)
    _, toile = H.couche(trunk, col, 0.0075, 'chemise', 'toile_chemise', 0, limp, mesh=False)
    B.haut_bas(p, toile, 'chemise', 'toile_chemise', (1500, 500), cut=0.86)
    cache = lambda q: col(q.astype(F)) > 2.4
    p.cache('peau_haut', cache)
    p.cache('peau_bas', lambda q: cache(q) & (q[:, 1] > 0.76))
    ob, sac = jupon(trunk, 0.600, (0.262, 0.236), 9, 0.013, 0.050, 9, mat='toile_chemise', tris=1100, froisse=0.0080)
    p.put('bassin', ob)
    # Bassin : ceinture, tablier de cuir devant, cuir de glisse derrière, outils
    low = L.Kitbag()
    B.ceinture(p, sac, 0.856, 0.054, tilt=0.030, bag=low, a=-0.24, boucle=(0.066, 0.062), lift=0.007)
    fil = lambda a: 0.856 - 0.030 * math.cos(a) - 0.018
    H.pan(low, 'cuir_tablier', sac, 0.0, 0.830, 0.568, 0.250, 0.017, 0.030, 9, 7, 0.0080, 0.008, 1.06, 0.022, 4, VENTRE)
    Gp, Np = H.pan(low, 'cuir_poche', sac, -0.34, 0.752, 0.664, 0.096, 0.030, 0.014, 4, 4, 0.0070, 0.0, 0.96, 0.0, 6, VENTRE)
    H.rivets(low, 'metal_fers', [Gp[0, 0], Gp[0, -1]], [Np[0, 0], Np[0, -1]], 0.0062, 6)
    for k, x in enumerate((-0.62, 0.0, 0.55)):                         # craies et mèche dans la poche
        q = (Gp[0, 1] + Gp[0, 2]) / 2 + (Gp[0, 2] - Gp[0, 1]) * x - Np[0, 1] * 0.006
        L.tube(low, 'cire', [q + (0, -0.02, 0), q + (0.002 * k, 0.030 + 0.012 * (k % 2), 0)], [0.0068, 0.0060], 6, n=3)
    H.pan(low, 'cuir_tablier', sac, math.pi, 0.836, 0.640, 0.300, 0.014, 0.022, 7, 7, 0.0090, 0.004, 0.72, 0.0, 5, VENTRE)
    N.maillet(low, 'metal_outil', 'bois_manche', *[np.asarray(q, float) for q in _attache(sac, fil(1.02), 1.02, 0.044)])
    for k, a in enumerate((1.42, 1.60, 1.78)):
        N.burin(low, 'metal_outil', *_attache(sac, fil(a) + 0.004, a, 0.020), long=0.170 - 0.022 * k)
    B.bourse(p, 'bassin', *_attache(sac, fil(-1.02), -1.02, 0.012), size=1.12, seed=3)
    q, n = _attache(sac, fil(-1.02) - 0.022, -1.02, 0.045)
    N.grappe(low, 'lueur_cristal', q, (n[0], 0.9, n[2]), 5, 0.060, 0.0110, 5, 0.018, 0.55)
    for k in range(4):                                                  # corde lovée
        a, c = -1.62, 0.0
        q, n = _attache(sac, fil(a) - 0.068, a, 0.020 + 0.006 * (k % 2))
        t = np.cross(n, (0, 1.0, 0))
        K.closed_tube(low, 'corde', [q + t * (0.040 + 0.004 * k) * math.sin(b) + np.array([0, 1.0, 0]) * (0.072 - 0.003 * k) * math.cos(b) + n * 0.005 * math.sin(2 * b + k) for b in np.arange(22) / 22 * math.tau], 0.0062, 5, n)
    p.bag('bassin', low, 48)
    # Torse : bavette du tablier et ses bretelles
    bag = L.Kitbag()
    ang = np.linspace(-0.66, 0.66, 9)
    ys = [lambda a: 1.318 - 0.060 * abs(a) ** 1.5, 1.250, 1.170, 1.090, 1.010, 0.940, 0.872]
    Gb = H.grille(toile, ys, ang, 0.010, VENTRE)
    Nb = H.coque(bag, 'cuir_tablier', Gb, 0.0085)
    H.jonc(bag, 'cuir_lacet', Gb, Nb, 0.0052, 5, 0.001, skip=('bas',))
    for s, j in ((-1, 0), (1, -1)):
        top = Gb[0, j]
        info = K.strap(bag, 'cuir_lacet', toile, [top + (0, -0.020, 0), (s * 0.150, 1.400, -0.090), (s * 0.168, 1.462, 0.01), (s * 0.140, 1.400, 0.17), (-s * 0.030, 1.200, 0.21), (-s * 0.150, 1.020, 0.12)], 0.034, 0.0080, 0.006, 30)
        K.buckle(bag, 'metal_boucle', info[0][2] + info[1][2] * 0.004, info[1][2], info[2][2], 0.044, 0.040, 0.0046)
        H.rivets(bag, 'metal_fers', [top + Nb[0, j] * 0.004 + (0, -0.026, 0)], [Nb[0, j]], 0.0080, 7)
    Gq = H.grille(toile, [1.120, 1.078, 1.030, 0.985], np.linspace(-0.02, 0.44, 5), 0.0225, VENTRE)      # poche de poitrine
    Nq = H.coque(bag, 'cuir_poche', Gq, 0.0075)
    H.rivets(bag, 'metal_fers', [Gq[0, 0], Gq[0, -1], Gq[-1, 0], Gq[-1, -1]], [Nq[0, 0], Nq[0, -1], Nq[-1, 0], Nq[-1, -1]], 0.0056, 6)
    top = (Gq[0, 1] + Gq[0, 3]) / 2 - Nq[0, 2] * 0.010
    N.grappe(bag, 'lueur_cristal', top + (0, -0.012, 0), (0.05, 1.0, -0.12), 5, 0.088, 0.0125, 8, 0.018, 0.5)
    # Col de taupe, griffes de fouisseur en collier
    hem = lambda a: 1.372 - 0.030 * math.cos(a) - (0.050 if math.cos(a) < 0 else 0.0) * abs(math.cos(a))
    Gm, Nm = H.mantelet(bag, 'poil_masse', toile, hem, 0.20, 0.34, 1.470, 6, 29, 0.010, 0.020, seed=5)
    for i, long in ((5, 0.060), (3, 0.052), (1, 0.044)):
        row, nor = K.resample(Gm[i], 44), L.unit(K.resample(Nm[i], 44))
        B.ourlet_fourrure(bag, 'poil_col', row + nor * 0.008, L.unit(nor * 0.55 + (0, -0.85, 0)), long, 0.0200, 20 + i, rows=1 if i < 5 else 2)
    neck = np.array([H._around(H.union(toile), 1.268 - 0.030 * math.cos(a * 2.2), a, VENTRE, 0.024) for a in np.linspace(-0.80, 0.80, 15)], float)
    K.rope(bag, 'corde', neck, 0.0040, 26, sides=4)
    for k in range(1, 14, 2):
        q = neck[k]
        n = L.unit(q * (1, 0, 1) - (0, 0, VENTRE[1]))
        ln = 0.050 - 0.010 * abs(k - 7) / 6
        L.tube(bag, 'griffe_taupe', [q + n * 0.003, q + n * 0.010 + (0, -ln * 0.5, 0), q + n * 0.004 + (0, -ln, 0)], [0.0085, 0.0068, 0.0008], 6, n=6, flat=0.65, up=n)
    # Hotte : osier, cristaux en gerbe, roche, pic et corde
    dans = N.hotte(bag, 'osier', 'osier_bord', (0.0, 0.975, 0.285), (0.100, 0.146), 0.335, 0.82, 30, 0.14)
    for k in range(17):
        a, q = k * 2.399 + 0.6, math.sqrt((k + 0.3) / 17)
        d = np.array([0.95 * q * math.sin(a), 1.0, 0.70 * q * math.cos(a) + 0.10])
        o = dans(0.100 * q * math.sin(a), 0.275, 0.078 * q * math.cos(a))
        N.cristal(bag, 'lueur_cristal', o, d, (0.50 - 0.20 * q) * rnd.uniform(0.86, 1.14), (0.030 - 0.009 * q) * rnd.uniform(0.9, 1.15), 40 + k, 6, 0.24, 0.5)
    for k in range(9):
        a = k / 9 * math.tau + 0.3
        N.caillou(bag, 'roche', dans(0.108 * math.sin(a), 0.318, 0.086 * math.cos(a)), (0.3 * math.sin(a), 1, 0.3 * math.cos(a)), rnd.uniform(0.022, 0.036), 60 + k)
    for s in (-1, 1):                                                   # bretelles de corde
        K.rope(bag, 'corde', pousse(toile, [(s * 0.085, 1.250, 0.230), (s * 0.150, 1.400, 0.170), (s * 0.178, 1.462, 0.02), (s * 0.168, 1.350, -0.100), (s * 0.200, 1.190, -0.070), (s * 0.205, 1.080, 0.030), (s * 0.120, 1.030, 0.170)], 0.026), 0.0095, 40, sides=6)
    N.pic(bag, 'metal_outil', 'bois_manche', (0.262, 1.560, 0.318), (0.40, 1.0, -0.05), (0.10, 0.0, -1.0), 0.205, 0.66, 0.0130)
    for k in range(5):
        q = dans(-0.150 - 0.003 * (k % 2), 0.185, 0.010)
        K.closed_tube(bag, 'corde', [q + np.array([-0.010 - 0.010 * math.sin(2 * b + k), (0.088 - 0.004 * k) * math.cos(b), (0.058 + 0.004 * k) * math.sin(b)]) for b in np.arange(22) / 22 * math.tau], 0.0070, 5, (-1.0, 0, 0))
    p.bag('torse', bag, 38)
    # Bras : épaulière de cuir hérissée de cristaux ; corde ; manchette et burins
    b = L.Kitbag()
    arm = vol['bras']
    H.epauliere(b, 'cuir_tablier', (0.012, 0.000, 0.0), (0.112, 0.104, 0.112), (1.0, 0.62, 0.0), (1.20, 1.10), 6, 11, 0.0075, 0.0048, 'cuir_lacet')
    for a in np.linspace(-1.15, 1.15, 7):                               # clous le long du bord
        w = L.unit(np.array([0.92 * math.cos(a), 0.02 + 0.10 * math.cos(a), math.sin(a)]))
        K.dome(b, 'metal_fers', np.array([0.012, 0.004, 0.0]) + w * (0.112, 0.104, 0.112) + w * 0.005, w, 0.0068, 0.6, 7)
    for k, (d, ln, r) in enumerate((((0.75, 1.0, -0.05), 0.105, 0.0150), ((1.0, 0.72, -0.45), 0.074, 0.0125), ((1.0, 0.70, 0.42), 0.080, 0.0125), ((0.35, 1.0, -0.40), 0.060, 0.0110))):
        w = L.unit(np.array(d))
        N.cristal(b, 'lueur_cristal', np.array([0.014, 0.010, 0.0]) + w * (0.112, 0.104, 0.104), w, ln, r, 80 + k, 6, 0.32, 0.4)
    K.coil(b, 'corde', arm, -0.105, -0.150, 3.0, 0.0072, 34, sides=5)
    p.bag('bras_d', b, 38)
    b = L.Kitbag()
    fore = vol['avant']
    H.fut(b, 'cuir_tablier', fore, (-0.050, -0.100, -0.160, -0.215), 16, 0.010, (0, -0.010), 0.0060, 0.0042, 'cuir_lacet')
    for y in (-0.078, -0.180):
        K.closed_tube(b, 'cuir_lacet', [np.asarray(H._around(fore, y, a, (0, -0.010), 0.019), float) for a in np.arange(18) / 18 * math.tau], 0.0058, 5, (0, 1.0, 0))
    for k, a in enumerate((0.95, 1.45, 1.95)):
        q = np.asarray(H._around(fore, -0.045 + 0.006 * (k % 2), a, (0, -0.010), 0.024), float)
        N.burin(b, 'metal_outil', q, (math.sin(a), 0, -math.cos(a)), long=0.165, r=0.0070)
    G.deux_cotes(p, 'avant_bras', b, 46)
    # Jambes : genouillères cloutées, bandes de cuir
    b = L.Kitbag()
    shin = vol['tibia']
    s_ = L.Kitbag()
    R.tourne(s_, 'cuir_tablier', [(0.0, 0.032), (0.022, 0.029), (0.040, 0.017), (0.050, 0.000), (0.052, -0.012)], 16, (0, 0, 0), 1.0, 1.25, 0.0060)
    H.fusionne(b, s_, (0, 0.000, -0.040), U.vers((0, 0.08, -1.0)))
    for a, r in ((0.4, 0.034), (2.5, 0.034), (4.6, 0.034), (0.0, 0.0)):
        K.dome(b, 'metal_fers', (r * math.sin(a), 0.002 + 1.1 * r * math.cos(a), -0.076 + 0.010 * (r > 0)), (0.5 * math.sin(a) * (r > 0), 0.5 * math.cos(a) * (r > 0), -1.0), 0.0080, 0.6, 7)
    for y in (0.026, -0.026):
        K.coil(b, 'cuir_lacet', shin, y, y, 1.02, 0.0066, 16, sides=4)
    p.bag('tibia_d', b, 46)
    p.put('tibia_d', H.couche(shin, lambda q: np.minimum(-0.092 - q[:, 1], q[:, 1] + 0.306) / 0.008, 0.0085, 'bandes', 'cuir_bande', 460, B.froisse((1.0, 0.30, 0.0), 0.0050, 13, 7))[0])
    # Tête : la capuche rembourrée, sa couture, la chandelle, le rat ; dents et moustaches de rongeur
    b = L.Kitbag()
    os_ = v.casque(0.0050)
    joue = lambda y: np.interp(y, [-0.170, -0.090, -0.020, 0.050, 0.090], [0.150, 0.146, 0.150, 0.150, 0.128])      # bord devant les oreilles
    front = lambda x: 0.094 - 1.1 * np.asarray(x) ** 2
    loc = lambda q: (q[:, 0] - G.CENTRE[0], q[:, 1] - G.CENTRE[1], G.CENTRE[2] - q[:, 2])

    def cuir(q):
        x, y, f = loc(q)
        a, b_ = np.abs(x) - joue(y), y - front(x)
        k = np.maximum(0.030 - np.abs(a - b_), 0) / 0.030
        e = np.maximum(a, b_) + k * k * 0.030 * 0.25
        return (np.minimum(np.where(f > 0.0, e, 1.0), y + 0.150 - 0.10 * L.step(0.05, -0.10, f)) / 0.0055).astype(F)

    def bourre(q, n):
        x, y, f = loc(q)
        a = np.arctan2(x, f + 0.02)
        rolls = 0.5 + 0.5 * np.cos(np.arctan2(x, y + 0.02) * 9)                                   # boudins piqués, du front à la nuque
        top = L.step(0.045, 0.090, y)
        limp = 0.0045 * np.sin(y * 150 + 1.6 * np.sin(a * 3)) * L.step(-0.03, -0.11, y)
        return (0.0125 * top * np.sqrt(rolls) + limp + 0.0020 * L.fbm(q, 18, 3, 4)).astype(F)
    hood, cf = H.couche(os_, cuir, 0.0080, 'capuche', 'cuir_capuche', 2300, bourre, band=0.035)
    p.put('tete', hood)
    p.cache('peau_tete', lambda q: (cuir(q.astype(F)) > 3.0) & (np.abs(q[:, 0]) < 0.205))
    rim = v.casque(0.0125)
    tour_ = [(-float(joue(y)), y) for y in np.linspace(-0.148, 0.050, 11)] + [(x, float(front(x)) - 0.030 * (abs(x) / 0.150) ** 6) for x in np.linspace(-0.136, 0.136, 15)] + [(float(joue(y)), y) for y in np.linspace(0.050, -0.148, 11)]
    line = [rim.front(x, G.CENTRE[1] + y) for x, y in tour_]
    line = K.smooth_line(np.array([q for q in line if q is not None], float), 3)
    L.tube(b, 'cuir_lacet', line, 0.0066, 6, up=(0, 0, -1.0), n=52)
    for s in (-1, 1):                                                   # jugulaire nouée
        q = line[0] if s < 0 else line[-1]
        L.tube(b, 'cuir_lacet', [q + (0, 0.020, 0), q + (-s * 0.010, -0.018, 0.004), np.asarray(v.at(s * 0.060, -0.196, 0.076), float), np.asarray(v.at(s * 0.004, -0.212, 0.096), float)], 0.0064, 5, n=10)
    at = np.asarray(cf.front(0.088, G.CENTRE[1] + 0.106), float)
    miroir = N.chandelle_reflecteur(b, 'metal_laiton', 'cire', 'meche_noire', 'lueur_chandelle', at + (0, -0.006, -0.006), (0.10, 0.10, -1.0), (0, 1, 0.05), 1.16)
    tour = [np.asarray(cf.around(G.CENTRE[1] + 0.088 + 0.010 * math.cos(a), a, (0, G.CENTRE[2])), float) for a in np.arange(36) / 36 * math.tau]
    tour = np.array(tour) + L.unit((np.array(tour) - np.array(G.CENTRE)) * (1, 0, 1)) * 0.003
    K.closed_tube(b, 'cuir_lacet', K.smooth_line(tour, 2, True), 0.0088, 5, (0, 1.0, 0))
    siege = np.asarray(cf.cast(np.array([-0.052, 1.80, -0.060]), np.array([0, -1.0, 0])), float)
    N.poser_rat(p, 'tete', b, siege + (0, 0.001, 0), (0.12, 0.0, -1.0), (-0.12, 1.0, 0.02), 1.24, [(0, 0.014, 0.086), (-0.016, 0.000, 0.122), (-0.030, -0.040, 0.150), (-0.022, -0.090, 0.166), (-0.044, -0.135, 0.158)])
    x0, y0, f0 = v.fente[3]
    for s in (-1, 1):                                                   # incisives
        q = np.asarray(v.at(s * 0.0098, y0 + v.baille + 0.006, f0 - 0.001), float)
        L.tube(b, 'dent_gob', [q, q + (0, -0.020, -0.007), q + (-s * 0.001, -0.041, -0.006)], [0.0096, 0.0092, 0.0050], 6, n=6, flat=0.55, up=(1.0, 0, 0))
        for k in range(4):                                              # moustaches
            q = np.asarray(v.sur(s * (0.040 + 0.006 * (k % 2)), -0.056 - 0.012 * k, -0.002), float)
            L.tube(b, 'griffe', [q, q + (s * 0.050, 0.016 - 0.012 * k, -0.018), q + (s * 0.112, 0.012 - 0.026 * k, 0.004)], [0.0016, 0.0012, 0.0004], 3, n=6)
    X.anneau(b, 'metal_fers', v.oreille(-1, 0.72, -0.86) + np.array([0, -0.014, 0]), 0.017, 0.0032, (1.0, 0.2, 0.3), 12, 5)
    p.bag('tete', b, 46)
    # --- Peinture
    G.peindre(p, v, 'ardoise', (196, 190, 214), 38, 0.55)
    p.paint(lueur_oeil=G.oeil((132, 112, 168), (56, 44, 70), 0.50, (44, 28, 66)))
    N.matieres(p)
    p.paint(toile_chemise=toile_de_sac((40, 38, 40), (96, 90, 84), 7, mud=(0.74, 0.58)), cuir_tablier=E.lisse(N.cuir_mineur((42, 31, 24), (104, 78, 54), 4), 0.45), cuir_poche=E.lisse(N.cuir_mineur((34, 25, 20), (84, 60, 42), 6), 0.45), cuir_capuche=E.lisse(N.cuir_mineur((30, 24, 21), (80, 60, 46), 8, part=0.28), 0.40), cuir_lacet=E.cuir((26, 20, 17), (72, 54, 40), seed=5), cuir_ceinture=E.cuir((28, 21, 17), (78, 56, 40), width=0.054, seed=6), cuir_bande=bandelettes((40, 31, 26), (88, 68, 52), 0.030, 6, mud=(-0.20, -0.33)), cuir_bourse=E.cuir((40, 29, 22), (96, 70, 48), seed=7),
            poil_masse=N.fourrure_rat((20, 20, 22), (52, 50, 52), (90, 86, 84), (0, -1.0, 0), 6), osier=N.osier((0.0, 0.975, 0.285)), osier_bord=lambda t: M.cord(t, (58, 42, 26), (140, 108, 66), 0.0070), griffe_taupe=G.griffe_peinte, metal_outil=lambda t: E.acier(t, (34, 35, 39), (128, 130, 134), 0.75, 0.30, 5, scratch=0.9), metal_fers=acier(0.45, 0.6, 4), metal_boucle=lambda t: E.laiton(t, seed=3), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.25),
            lueur_miroir=N.poli(miroir))
    p.finesse('tete_lueur_miroir', 1.4)
    p.finesse('torse_lueur_cristal', 1.2)
    return p, N.eclat(), None


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE](), tete=1.52)
