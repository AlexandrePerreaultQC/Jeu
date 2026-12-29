"""84. Les caisses et les sacs, dans une boîte de 1.6 x 1.25 x 0.8 m.
python e84_caisses.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403


def ferrures(b, long, haut, prof, xs, mat='forge', tint=FER, large=0.040, clous=(0.12, 0.5, 0.88), dessus=True):
    """Bandes de fer qui montent devant, passent sur le couvercle et redescendent derrière."""
    z, y1 = prof / 2 + 0.001, haut + 0.034
    for x in xs:
        if dessus:
            bande(b, mat, [(x, 0.01, z), (x, y1 + 0.002, z), (x, y1 + 0.002, -z), (x, 0.01, -z)], [(0, 0, 1), (0, 0.7, 0.7), (0, 0.7, -0.7), (0, 0, -1)], large, 0.005, tint)
        else:
            for s in (1, -1):
                bande(b, mat, [(x, 0.01, s * z), (x, haut, s * z)], (0, 0, s), large, 0.005, tint)
        for y in clous:
            for s in (1, -1):
                rivet(b, (x, haut * y, s * (z + 0.005)), (0, 0, s), 0.0085, mat, np.clip(teinte(tint) * 1.5, 0, 1))
    return b


def poignee_de_corde(b, at, n, large=0.16, tombe=0.075, r=0.012, tint=0.95):
    n = unit(n)
    s = np.cross(Y, n)
    at = np.asarray(at, float)
    cord(b, spline([at - s * large / 2, at - s * large / 2 + n * 0.035 - Y * tombe * 0.45, at + n * 0.045 - Y * tombe, at + s * large / 2 + n * 0.035 - Y * tombe * 0.45, at + s * large / 2], 11), r, 6, tint)
    for k in (-1, 1):
        boule(b, 'corde', at + s * k * large / 2 + n * 0.010, r * 1.7, tint, 7, 4)
    return b


def lingots(b, at, rng, yaw=0.0, mat='forge', tint=(0.50, 0.51, 0.54), rangs=((3, 0), (2, 0.5), (1, 1.0))):
    """Barres de fer empilées."""
    o = Bag()
    for e, (n, k) in enumerate(rangs):
        for i in range(n):
            x = (i + k - 1) * 0.078
            q = np.array(((-0.034, 0), (-0.024, 0.044), (0.024, 0.044), (0.034, 0)))
            prisme(o, mat, [(x, e * 0.046, -0.13 + rng.uniform(-0.008, 0.008)), (x, e * 0.046, 0.13 + rng.uniform(-0.008, 0.008))], q, Y, tints(rng, tint, 0.14), None, rng)
    return b.merge(o, at, yaw)


def forgeron(e):
    b, rng = e.partie(), e.rng
    # la grande caisse ferrée, ses runes
    o = caisse(0.80, 0.56, 0.72, rng, 'chene', FUME, 4, 0.003, bois_use=0.6)
    ferrures(o, 0.80, 0.56, 0.72, (-0.24, 0.24))
    for s in (-1, 1):
        poignee_de_corde(o, (s * 0.408, 0.42, 0), (s, 0, 0))
        frise(o, 1, 'runes', (-s * 0.215, 0.305, s * 0.3605), (s * 0.215, 0.305, s * 0.3605), (0, 0, s), 0.088, GRAVE[1], retrait=0.004)
    signe(o, 1, 'corbeau', (0, 0.135, 0.3625), Z, 0.17, tint=ARGENT)
    b.merge(o, (-0.375, 0, 0.005), yaw=2)
    # par-dessus, un coffre à outils entrouvert : fourrures et barres de fer
    o = caisse(0.52, 0.27, 0.42, rng, 'chene', np.asarray(FUME) * 0.92, 2, 0.003, couvercle=False, dedans=('paille', (0.86, 0.80, 0.66), 0.04))
    ferrures(o, 0.52, 0.27, 0.42, (-0.16, 0.16), dessus=False, clous=(0.25, 0.75), large=0.032)
    for x, z, r in ((-0.13, 0.02, 0.080), (0.02, -0.02, 0.085)):
        ballot_de_peaux(o, (x, 0.295, -0.20 + z), (x + 0.02, 0.295, 0.17 + z), r, rng, ((0.82, 0.78, 0.74), (0.55, 0.52, 0.52))[x > 0])
    lingots(o, (0.170, 0.245, 0.0), rng, 4, rangs=((2, 0.6), (1, 1.1)))
    b.merge(o, (-0.42, 0.598, -0.03), yaw=-9)
    # une caisse basse, un rouleau de chaîne, une hache plantée
    o = caisse(0.60, 0.40, 0.56, rng, 'chene', np.asarray(FUME) * 1.08, 3, 0.003)
    ferrures(o, 0.60, 0.40, 0.56, (-0.17, 0.17))
    signe(o, 1, 'triquetra', (0, 0.20, 0.283), Z, 0.22, tint=ARGENT)
    h0, h1 = np.array((-0.03, 0.455, 0.03)), np.array((0.20, 0.80, -0.10))
    tube(o, 'chene', spline([h0, (h0 + h1) / 2 + (0.012, 0, 0), h1], 6), (0.018, 0.015, 0.019), 8, flat=0.75, up=Z, tint=(0.86, 0.86, 0.88), rng=rng)
    d = unit(h1 - h0)
    fer_de_hache(o, h0 + d * 0.030, d, unit(np.cross(d, (0.45, 0, 0.9))) * -1, unit((0.45, 0, 0.9) - d * np.dot(d, (0.45, 0, 0.9))), 0.15, rng)
    for k in range(3):
        a = np.linspace(0, 2 * np.pi, 23)
        r = 0.098 - 0.012 * k
        p = np.stack([np.sin(a) * r - 0.165, np.full(23, 0.452 + 0.016 * k), np.cos(a) * r + 0.11], 1)
        chaine_sur(o, p, 0.036, 0.0052)
    b.merge(o, (0.47, 0, -0.09), yaw=-6)
    # les sacs devant et dessus
    gris = (0.68, 0.67, 0.66)
    s_ = sac(0.170, 0.50, rng, tint=gris)
    signe_rond(s_, 1, 'betes', 0.172, 0.18, 0.20, 0, (0.20, 0.20, 0.21), 0.006)
    b.merge(s_, (0.10, 0, 0.27), yaw=10, roll=4)
    b.merge(sac(0.150, 0.40, rng, tint=np.asarray(gris) * 0.86, ouvert=('roc', (0.24, 0.24, 0.26), 0.05)), (0.62, 0, 0.290), yaw=60)
    charbon(b, (0.62, 0.385, 0.290), 0.115, rng, 15)
    e.salir(0.18, 0.40)


def chaine_sur(b, p, maillon=0.04, fil=0.005, mat='forge', tint=FER_CLAIR):
    """Des maillons le long d'une ligne quelconque."""
    p = np.asarray(p, float)
    s = lengths(p)
    n = int(s[-1] / (maillon * 0.74))
    for i in range(n):
        at, q = (np.array([np.interp((i + t) / n * s[-1], s, p[:, k]) for k in range(3)]) for t in (0.5, 0.55))
        d = unit(q - at)
        side = unit(np.cross(d, Y))
        w, up = (side, np.cross(side, d)) if i % 2 == 0 else (np.cross(side, d), side)
        a = np.linspace(0, 2 * np.pi, 9)
        tube(b, mat, at + np.sin(a)[:, None] * w * maillon * 0.30 + np.cos(a)[:, None] * d * maillon * 0.5, fil, 4, up=np.broadcast_to(up, (9, 3)), tint=tint, caps=False)
    return b


def rouleau_d_etoffe(b, a, z, r, tint, rng, mat='brocart'):
    """Coupon d'étoffe roulé, son bout qui retombe un peu."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    m = vers(d)
    ang = np.linspace(0, 2 * np.pi, 13)
    L_ = np.linalg.norm(z - a)
    P = np.stack([np.stack([np.sin(ang) * r, np.full(13, q), np.cos(ang) * r], 1) for q in (L_, L_ / 2, 0)], 1) @ m.T + a
    N = np.stack([np.stack([np.sin(ang), 0 * ang, np.cos(ang)], 1)] * 3, 1) @ m.T
    grid(b, mat, P, np.stack([np.stack([ang * r] * 3, 1), np.repeat(np.array((L_, L_ / 2, 0))[None], 13, 0)], -1) / TILE[mat][0], np.broadcast_to(tints(rng, tint, 0.05), P.shape), N)
    for s, o in ((-1, a), (1, z)):
        for q, (r0, r1, k) in enumerate(((r, r * 0.66, 0.92), (r * 0.66, r * 0.60, 0.40), (r * 0.60, r * 0.30, 0.80), (r * 0.30, 0.003, 0.35))):
            G = np.stack([np.stack([np.sin(ang) * g, np.full(13, -s * 0.004 * (q % 2)), np.cos(ang) * g], 1) for g in (r0, r1)], 1) @ m.T + o
            grid(b, mat, G, G[..., :2] / 0.6, np.broadcast_to(teinte(tint) * k, G.shape), np.broadcast_to(d * s, G.shape), s > 0)
    return b


def colis(b, at, size, rng, yaw=0.0, tint=LIN, ficelle=(0.62, 0.12, 0.09), cachet=True, mat='toile'):
    """Paquet de toile ficelé et cacheté."""
    o = Bag()
    x, y, z = size
    block(o, mat, (0, y / 2, 0), size, tint, chamfer=min(size) * 0.16, jitter=0.01, rng=rng, soft=0.6)
    for w, half, h in ((0, z, x), (1, x, z)):
        p = np.array([(0, 0, -half / 2), (0, y, -half / 2), (0, y, half / 2), (0, 0, half / 2), (0, 0, -half / 2)]) * 1.012
        p = p if w == 0 else p[:, (2, 1, 0)]
        cord(o, p + (0, 0.001, 0), 0.0052, 4, np.asarray(ficelle) * 1.5)
    if cachet:
        rivet(o, (0, y * 1.012, 0), Y, 0.026, 'lisse', (0.62, 0.07, 0.05), 0.30, 9)
    return b.merge(o, at, yaw)


def negociant(e):
    b, rng = e.partie(), e.rng
    # la caisse de la guilde : bois miel, coins de laiton, panneau rouge à la tour
    o = caisse(0.78, 0.58, 0.70, rng, 'chene', MIEL, 4, 0.002, ferrure=('laiton', OR))
    for s in (1, -1):
        quad(o, 'chene', *[(s * x, y, s * 0.3615) for x, y in ((-0.235, 0.115), (0.235, 0.115), (0.235, 0.475), (-0.235, 0.475))], (0.74, 0.19, 0.175))
        quad_cadre(o, 'laiton', [(s * x, y, s * 0.3625) for x, y in ((-0.235, 0.115), (0.235, 0.115), (0.235, 0.475), (-0.235, 0.475))], X * s, 0.016, 0.008, OR)
        signe(o, 2, 'tour', (0, 0.295, s * 0.3620), (0, 0, s), 0.30)
        poignee(o, (s * 0.392, 0.42, 0), (s, 0, 0), 0.046, 'laiton', OR)
    b.merge(o, (-0.385, 0, 0.0), yaw=-2)
    # par-dessus : une caisse de vin ouverte, la paille et les goulots cachetés
    o = caisse(0.54, 0.25, 0.42, rng, 'chene', np.asarray(MIEL) * 1.05, 2, 0.003, couvercle=False, dedans=('paille', (1.0, 0.95, 0.80), 0.05), ferrure=('laiton', OR))
    signe(o, 2, 'cles', (0, 0.125, 0.214), Z, 0.17, tint=(0.44, 0.09, 0.07))
    for i in range(4):
        for j in range(2):
            bouteille(o, (-0.18 + i * 0.12, 0.075, -0.09 + j * 0.18), 0.27, ((0.10, 0.20, 0.13), (0.24, 0.07, 0.07), (0.10, 0.17, 0.20))[(i + j) % 3], 0, ((0.62, 0.07, 0.05), (0.80, 0.62, 0.36))[(i * 3 + j) % 2], couche=(rng.uniform(-0.12, 0.12), 1, rng.uniform(-0.12, 0.12)))
    pts = np.stack([rng.uniform(-0.24, 0.24, 22), np.full(22, 0.245), rng.uniform(-0.19, 0.19, 22)], 1)
    bouchon(o, pts, Y, rng, 0.12, (1.0, 0.96, 0.84), penche=1.1)
    b.merge(o, (-0.42, 0.618, -0.05), yaw=8)
    # la caisse rouge et ses coupons d'étoffe
    o = caisse(0.62, 0.42, 0.52, rng, 'chene', (0.74, 0.21, 0.19), 3, 0.002, ferrure=('laiton', OR))
    signe(o, 2, 'soleil', (0, 0.21, 0.2645), Z, 0.26)
    for (x, y, z), t in (((0, 0.500, 0.125), (0.70, 0.13, 0.11)), ((0, 0.500, 0.0), (0.92, 0.86, 0.72)), ((0, 0.500, -0.125), (0.24, 0.32, 0.42)), ((0, 0.605, 0.065), (0.60, 0.50, 0.30))):
        rouleau_d_etoffe(o, (-0.27 + rng.uniform(-0.02, 0.02), y, z), (0.27 + rng.uniform(-0.02, 0.02), y, z), 0.060, t, rng)
    b.merge(o, (0.44, 0, -0.10), yaw=5)
    s_ = sac(0.165, 0.48, rng, tint=LIN)
    signe_rond(s_, 2, 'balance', 0.167, 0.18, 0.20, 0, (0.50, 0.11, 0.09), 0.006)
    b.merge(s_, (0.115, 0, 0.275), yaw=-6, roll=-3)
    b.merge(sac(0.150, 0.36, rng, tint=np.asarray(LIN) * 0.94, ouvert=('grains', (1.0, 0.90, 0.68), 0.06)), (0.665, 0, 0.275), yaw=30)
    colis(b, (0.395, 0, 0.300), (0.20, 0.13, 0.15), rng, 14)
    colis(b, (0.400, 0.131, 0.300), (0.15, 0.09, 0.11), rng, -20, (0.80, 0.74, 0.64))
    e.salir(0.16, 0.30)


def maree(e):
    b, rng = e.partie(), e.rng

    def cageot(long, haut, prof, yaw_, plein, tint):
        o = caisse(long, haut, prof, rng, 'bois', tint, 3, 0.020, 0.013, 0.045, couvercle=False, bois_use=0.6)
        if plein == 'poisson':
            tas_plat(o, 'verre', (-long / 2 + 0.03, long / 2 - 0.03), (-prof / 2 + 0.03, prof / 2 - 0.03), haut * 0.78, (0.80, 0.92, 0.95), rng, 0.02)
            for _ in range(20):
                block(o, 'glacis', (rng.uniform(-long / 2 + 0.05, long / 2 - 0.05), haut * 0.82, rng.uniform(-prof / 2 + 0.05, prof / 2 - 0.05)), rng.uniform(0.02, 0.045, 3), (0.80, 0.92, 0.96), turn(*rng.uniform(0, 360, 3)), 0.004)
            n = int(long / 0.075)
            for k in range(n):
                x = -long / 2 + 0.06 + (long - 0.12) * k / (n - 1)
                poisson(o, (x, haut * 0.93 + 0.020 * (k % 2), rng.uniform(-0.02, 0.02)), (rng.uniform(-0.12, 0.12), 0.05, 1 if k % 2 else -1), (1, 0.55, 0), prof * rng.uniform(0.80, 0.92), (0.58, 0.72, 0.80), (1.0, 1.0, 1.0), rng)
        elif plein == 'moules':
            tas_plat(o, 'roc', (-long / 2 + 0.03, long / 2 - 0.03), (-prof / 2 + 0.03, prof / 2 - 0.03), haut * 0.80, (0.20, 0.22, 0.27), rng, 0.05)
            for _ in range(46):
                p = np.array((rng.uniform(-long / 2 + 0.05, long / 2 - 0.05), haut * 0.88 + rng.uniform(0, 0.03), rng.uniform(-prof / 2 + 0.05, prof / 2 - 0.05)))
                d = unit(rng.normal(size=3) * (1, 0.45, 1))
                tournage(o, 'glacis', np.array([(0, -0.040), (0.013, -0.024), (0.017, 0.006), (0.011, 0.030), (0, 0.040)]), p, d, 6, np.asarray((0.15, 0.18, 0.27)) * rng.uniform(0.8, 1.4))
        return o
    b.merge(cageot(0.76, 0.27, 0.62, 0, None, DERIVE), (-0.39, 0, 0.0), yaw=2)
    o = cageot(0.74, 0.27, 0.60, 0, None, np.asarray(DERIVE) * 1.06)
    signe(o, 3, 'ancre', (0, 0.135, 0.306), Z, 0.20, tint=(0.20, 0.34, 0.42))
    b.merge(o, (-0.375, 0.272, 0.01), yaw=-4)
    b.merge(cageot(0.72, 0.24, 0.58, 0, 'poisson', np.asarray(DERIVE) * 0.96), (-0.385, 0.545, 0.0), yaw=3)
    b.merge(cageot(0.58, 0.26, 0.50, 0, 'moules', np.asarray(DERIVE) * 1.02), (0.47, 0, -0.12), yaw=-7)
    for s, x in ((1, -0.02), (-1, -0.755)):
        poignee_de_corde(b, (x, 0.45, 0.0), (s, 0, 0))
    # nasse, bouées, sac de sel, corde, filet et algues
    nasse(b, (0.46, 0.262, -0.12), 0.46, 0.19, rng, yaw=8)
    crabe(b, (0.42, 0.295, -0.06), 0.12, 30)
    s_ = sac(0.160, 0.46, rng, tint=(0.78, 0.80, 0.78))
    signe_rond(s_, 3, 'rose', 0.162, 0.175, 0.19, 0, (0.20, 0.34, 0.42), 0.006)
    b.merge(s_, (0.115, 0, 0.270), yaw=8, roll=3)
    b.merge(sac(0.145, 0.34, rng, tint=(0.70, 0.72, 0.70), ouvert=('grains', (1.0, 1.0, 1.0), 0.06)), (0.665, 0, 0.285), yaw=-20)
    for (x, y, z), ax, t in (((0.345, 0.075, 0.300), (0.9, 0.25, 0.3), ((0.58, 0.18, 0.14), (0.90, 0.89, 0.84))), ((0.46, 0.09, 0.345), (-0.5, 0.9, 0.1), ((0.22, 0.38, 0.47), (0.90, 0.89, 0.84)))):
        bouee(b, (x, y, z), 0.075, 0.18, t, ax)
    xs = np.linspace(-0.62, -0.20, 12)
    rows = []
    for q in np.linspace(0, 1, 9):
        y = 0.815 if q < 0.25 else 0.815 - (q - 0.25) / 0.75 * (0.50 + 0.05 * np.sin(xs * 21))
        z = 0.06 + q / 0.25 * 0.255 if q < 0.25 else 0.328 + 0.012 * np.sin(xs * 33 + q * 6)
        rows.append(np.stack([xs + 0.02 * np.sin(q * 5), np.full(12, 1.0) * y + (0.010 * np.sin(xs * 30) if q < 0.25 else 0), np.full(12, 1.0) * z], 1))
    filet_jete(b, np.stack(rows, 1), flotteurs=(2, 5, 8), rng=rng, bordure=(False, True, True, True))
    for k in range(4):
        a = np.linspace(0, 2 * np.pi, 19)
        r = 0.115 + 0.008 * (k % 2)
        cord(b, np.stack([np.sin(a) * r - 0.665, 0.800 + 0.018 * k + 0.004 * np.sin(3 * a), np.cos(a) * r - 0.13], 1), 0.0105, 5, 0.95 - 0.05 * k)
    e.salir(0.16, 0.30, (0.66, 0.60, 0.52))


CHOIX = {'numero': 84, 'element': 'Les caisses et les sacs', 'boite': (1.6, 1.25, 0.8), 'choix': {
    1: {'titre': 'Les caisses du forgeron', 'texte': "chêne noirci bardé de fer, bandes de runes, fourrures roulées, barres de fer, chaîne et hache", 'fait': forgeron},
    2: {'titre': 'Les caisses du négociant', 'texte': "panneaux rouges à la tour dorée, coins de laiton, vin dans la paille, coupons d'étoffe, colis cachetés", 'fait': negociant},
    3: {'titre': 'Les cageots de la marée', 'texte': "claies de bois de mer, poissons sur la glace, moules, nasse et crabe, bouées peintes, filet", 'fait': maree}}}

VUES = {'jeu': {'decor': 'crates'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (560, [{'cap': 24, 'plongee': 16, 'marge': 1.06, 'large': 1.0}, {'scene': 1, 'cap': -18, 'plongee': 9, 'look': [0.12, 0.88, 0], 'half': 0.98, 'gens': [['villager', 1.30, -0.20, -70, 3, '']], 'large': 1.0}]),
    (420, [{'cap': 14, 'plongee': 30, 'look': [-0.40, 0.80, 0], 'half': 0.36, 'large': 1.0}, {'cap': 4, 'plongee': 10, 'look': [-0.20, 0.30, 0.3], 'half': 0.38, 'large': 1.0},
           {'cap': 26, 'plongee': 24, 'look': [0.45, 0.36, 0.1], 'half': 0.38, 'large': 1.0}, {'cap': -152, 'plongee': 16, 'marge': 1.06, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
