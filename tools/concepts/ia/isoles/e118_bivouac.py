"""118. Le bivouac de chasseur (« hunter_camp », quatre par île, en forêt) : 7,2 x 7,2 m à ciel ouvert, l'entrée vers +z. Pleins dans le jeu : la tente (x -3.0..-0.4, z -3.0..-1.0,
faîte à 1.95 m), un muret à gauche (x -3.0..-2.7, z 0.4..2.6, haut de 0.9 m), le feu en (1.5, 0.6), le coffre en (1.4, -2.6), la caisse en (2.5, -2.6). Un râtelier et un tas de
bois, dessinés par le jeu, sont à côté. Le reste, plus bas que 20 cm ou plus haut que les têtes, se traverse. python e118_bivouac.py <dossier> [choix] [brouillon]"""
import sys

from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from chasse import nappe  # noqa: F401

TENTE, FEU_, COFFRE, CAISSE = np.array((-1.7, 0, -2.0)), np.array((1.5, 0, 0.6)), np.array((1.4, 0, -2.6)), np.array((2.5, 0, -2.6))
FEUILLE = np.array(adoucir([(0.0, 0.50), (0.09, 0.42), (0.06, 0.34), (0.20, 0.27), (0.12, 0.16), (0.27, 0.06), (0.13, -0.03), (0.21, -0.15), (0.07, -0.22), (0.025, -0.32), (0.03, -0.50), (-0.03, -0.50), (-0.025, -0.32),
                            (-0.07, -0.22), (-0.21, -0.15), (-0.13, -0.03), (-0.27, 0.06), (-0.12, 0.16), (-0.20, 0.27), (-0.06, 0.34), (-0.09, 0.42)], 1))
REGARD = unit((0.545, 0, 0.839))                                                            # d'où l'on voit la planche
LE_LONG = unit((0.839, 0, -0.545))
ROSEAUX = {'tint': (0.70, 0.86, 0.54), 'tete': (0.88, 0.78, 0.64), 'sombre': (0.80, 1.0)}                 # des roseaux sur pied : la tige verte, la tête beige


def parties(e):
    return [e.partie(k) for k in ('sol', 'tente', 'muret', 'feu', 'camp', 'plantes')]


# --- 1. L'affût du trappeur ------------------------------------------------------------------------------------------------------

def trappeur(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    CH, ROUX_ = np.asarray(FUME) * 1.45, np.array((0.98, 0.75, 0.53))
    terre_battue(s, 0.1, 0.0, 3.9, 3.8, rng, (0.80, 0.76, 0.70), 0.018)
    # --- l'abri : des perches croisées, un toit de sapin, une peau d'ours jetée dessus, les bois d'un grand cerf
    b, w, h, l = Bag(), 0.98, 1.90, 1.24
    for i, z in enumerate((-l, -0.62, 0.02, 0.60, l)):
        for sx in (-1, 1):
            o = Z * sx * 0.05
            k = rng.uniform(0.16, 0.46) + (0.62 if i == 4 and sx < 0 else 0.0)
            fourche(b, np.array((sx * (w + 0.06), -0.06, z)) + o, np.array((-sx * 0.10 * (1 + k), h + k, z + rng.normal(0, 0.03))) + o, Z, rng, 0.046, 0.11, 0.24)
        ligature(b, (0, h + 0.03, z), unit((0.25, 1, 0)), 0.075, 0.12, 0.013, 0.90)
    tube(b, 'ecorce', [(0, h - 0.06, -l - 0.34), (0, h - 0.08, 0), (0, h - 0.05, l + 0.215)], 0.047, 9, tint=ECORCE, rng=rng)
    pentes = {}
    for sx in (-1, 1):
        z0, z1 = (-l + 0.02, l - 0.02) if sx < 0 else (l - 0.02, -l + 0.02)
        S, N = tendue((sx * 0.04, h, z0), (sx * 0.04, h, z1), (sx * (w - 0.02), 0.03, z1), (sx * (w - 0.02), 0.03, z0), rng, 0.02, 0.004)
        pentes[sx] = (S, N)
        toit_de_sapin(b, S, N, rng, 8, 8)
    a = np.array([(x, 0, -l + 0.02) for x in np.linspace(-0.74, 0.74, 8)] + [(x, 0.62, -l + 0.02) for x in np.linspace(-0.46, 0.46, 5)] + [(x, 1.12, -l + 0.02) for x in (-0.2, 0.2)])
    branches(b, a - Z * 0.05, UP + rng.normal(0, 0.10, a.shape), np.broadcast_to(-Z, a.shape), 0.86, rng)                                                # le fond, bouché de branches debout
    silhouette(b, 'gazon', [(-w + 0.05, 0.02), (w - 0.05, 0.02), (0.02, h - 0.05), (-0.02, h - 0.05)], (0, 0, -l + 0.06), X, UP, 1.0, 0.014, (0.34, 0.40, 0.29))
    peau_d_ours(b, *pentes[-1], 0.37, rng)                                                   # une peau d'ours, étalée sur la pente
    bois_de_cerf(b, (0, h + 0.10, l + 0.20), 0.86, 0, True)
    ligature(b, (0, h - 0.02, l + 0.20), Z, 0.056, 0.12, 0.012, 0.92)
    cuir = np.array((0.80, 0.70, 0.62))
    rabat(b, -1, l - 0.075, w - 0.08, h - 0.08, 0.02, 'basane', cuir, rng, 1.0, 0.50, 4, 0.032, bord=('fourrure', (0.74, 0.64, 0.56), 0.024), serre=0.30)
    rabat(b, 1, l - 0.070, w - 0.08, h - 0.08, 0.02, 'basane', cuir * 0.94, rng, 1.0, 0.56, 4, 0.034, bord=('fourrure', (0.74, 0.64, 0.56), 0.024), serre=0.30)
    a = np.array([(x, 0.05 + 0.02 * k, z) for k, z in enumerate(np.linspace(-0.9, 1.0, 5)) for x in (-0.5, -0.1, 0.3)])
    branches(b, a, np.array((0.3, 0.05, 1.0)) + rng.normal(0, 0.25, a.shape) * (1, 0.1, 1), np.broadcast_to(UP, a.shape), 0.8, rng, seches=0.15, sombre=(0.80, 1.18))            # la litière
    peau(b, [np.array((0.30, 0.16, z)) for z in (l - 0.16, 0.4, -0.35)], [UP] * 3, 0.58, (0.86, 0.85, 0.86), (0.50, 0.49, 0.52), rng, 13, 20, pattes=0.12, tombe=0.4)
    b.merge(lampe(1, 1.2, rng), (0.12, h - 0.14, l - 0.36))
    t.merge(b, TENTE, 90)
    # --- l'affût : deux claies tressées, du sapin fiché dedans ; dessus, les peaux dans leurs cerceaux, les raquettes, le piège
    for x, sens in ((-2.735, 90), (-2.965, 90)):
        o = Bag()
        clayonnage(o, -1.10, 1.10, 0.05, 0.80, rng, (0.86, 0.80, 0.74), 0.275, 0.040, 0.0165, True, 0.90)
        m.merge(o, (x, 0, 1.5), sens)
    quad(m, 'terre', (-2.76, 0.0, 2.58), (-2.76, 0.0, 0.42), (-2.76, 0.80, 0.42), (-2.76, 0.80, 2.58), (0.42, 0.38, 0.34), two=True)
    quad(m, 'terre', (-2.94, 0.0, 0.42), (-2.94, 0.0, 2.58), (-2.94, 0.80, 2.58), (-2.94, 0.80, 0.42), (0.42, 0.38, 0.34), two=True)
    z = np.linspace(0.46, 2.54, 13)
    a = np.stack([np.full(13, -2.85) + rng.normal(0, 0.03, 13), np.full(13, 0.50), z], 1)
    branches(m, a, np.stack([rng.normal(-0.10, 0.10, 13), np.ones(13), rng.normal(0, 0.16, 13)], 1), np.stack([np.where(np.arange(13) % 2, 1.0, -1.0), 0 * z, rng.normal(0, 0.4, 13)], 1), rng.uniform(0.56, 0.72, 13), rng, sombre=(0.70, 1.18))
    a = np.stack([np.full(9, -3.03), np.full(9, 0.02), np.linspace(0.5, 2.5, 9)], 1)
    branches(m, a, np.stack([np.full(9, 0.06), np.ones(9), rng.normal(0, 0.18, 9)], 1), np.broadcast_to(-X, (9, 3)), rng.uniform(0.70, 0.86, 9), rng, sombre=(0.62, 1.18))
    A = np.stack([-Z, UP, X], 1)                                                            # une chose à plat contre le muret, vers le camp
    for z_, y, r, ton, chair, pen in ((0.82, 0.50, 0.335, (0.72, 0.62, 0.54), True, -5), (1.56, 0.47, 0.300, (0.98, 0.76, 0.55), False, 4)):
        m.merge(peau_au_cerceau(rng, r, ton, chair=chair), (-2.665, y, z_), matrix=A @ turn(0, -4, pen))
    for z_, pen in ((2.12, 13), (2.40, -10)):
        m.merge(raquette(rng, 0.92, 0.30), (-2.660 + 0.02 * (pen < 0), 0.54, z_), matrix=A @ turn(0, -3, pen))
    # la perche tordue qui porte la lanterne, au bout de l'affût
    M = np.array((-2.86, 0, 2.70))
    g = Ch.spline(np.array([M - UP * 0.08, M + (0.03, 1.10, 0.02), M + (-0.03, 2.10, -0.02), M + (0.12, 2.72, 0.06), M + (0.42, 2.86, 0.12), M + (0.62, 2.72, 0.16)]), 24)
    tube(m, 'ecorce', g, np.interp(np.linspace(0, 1, 24), (0, 0.6, 1), (0.050, 0.036, 0.014)), 9, tint=ECORCE, rng=rng, bump=0.06)
    ligature(m, M + UP * 0.72, UP, 0.056, 0.10, 0.012, 0.9)
    m.merge(lanterne(1, 2.0, rng), g[-1] - UP * 0.01)
    arc(m, (-2.80, 1.42, 2.70), unit((0.03, 1, 0.05)), Z, 1.30, rng)
    ligature(m, (-2.835, 1.42, 2.70), UP, 0.060, 0.05, 0.010, 0.9)
    # --- la corde à fourrures, de l'abri à une perche derrière la caisse
    P2 = np.array((3.02, 0, -2.98))
    fourche(m, P2 - UP * 0.08, P2 + UP * 2.86, LE_LONG, rng, 0.050, 0.10, 0.24)
    haut = TENTE + (l + 0.02, 2.90, 0.02)
    tube(t, 'ecorce', [TENTE + (l + 0.02, 1.7, -0.02), haut - UP * 0.05 + (0, 0.16, 0)], (0.036, 0.020), 8, tint=ECORCE, rng=rng)
    corde_a_fourrures(m, haut, P2 + UP * 2.90, [
        (0.11, 0.60, 0.120, ROUX_, ROUX_ * (0.88, 0.84, 0.80)), (0.24, 0.46, 0.085, (0.97, 0.97, 0.96), (0.93, 0.93, 0.93)), (0.36, 0.60, 0.125, (0.78, 0.78, 0.80), (0.58, 0.58, 0.62)),
        (0.49, 0.42, 0.080, (0.97, 0.97, 0.96), (0.93, 0.93, 0.93)), (0.62, 0.64, 0.135, ROUX_, ROUX_ * (0.88, 0.84, 0.80)), (0.76, 0.50, 0.130, (0.76, 0.66, 0.57), (0.60, 0.51, 0.44)),
        (0.89, 0.56, 0.110, (0.86, 0.84, 0.82), (0.66, 0.64, 0.64))], REGARD, rng, 0.06)
    # --- le feu et son fumoir, deux troncs à demi enterrés pour s'asseoir, la hache plantée dans l'un d'eux
    foyer(f, FEU_, rng, r=0.42, flamme=0.44)
    fumoir(f, FEU_, rng)
    for (x0, z0), (x1, z1), poil in (((0.22, 1.86), (-0.02, 0.34), (0.90, 0.89, 0.90)), ((0.80, -0.66), (2.30, -0.80), None)):
        A_, B_ = np.array((x0, 0.062, z0)), np.array((x1, 0.062, z1))
        grume(c, A_, B_, 0.130, rng, tint=ECORCE * 0.92, noeuds=1, mousse=0.35)
        if poil:
            d, m_ = unit(B_ - A_), A_ * 0.45 + B_ * 0.55
            k = np.cross(UP, d)
            peau(c, [m_ + k * x + UP * y for x, y in ((0.34, -0.050), (0.16, 0.080), (0.0, 0.142), (-0.16, 0.080), (-0.34, -0.050))], [k + UP * 0.2, k * 0.7 + UP, UP, UP - k * 0.7, UP * 0.2 - k], 0.36, poil, (0.62, 0.61, 0.64), rng, 11, 18, pattes=0.08, tombe=0.0, queue=False)
    hache(c, (1.86, 0.66, -0.46), (1.94, 0.20, -0.74), unit((0.1, -1.0, -0.25)), rng, 0.18, CH)
    carquois(m, (-2.62, 0.02, 0.50), unit((-0.10, 1, -0.04)), rng)
    c.merge(piege(rng, 1.15), (-1.95, 0.02, 1.05), 35)
    c.merge(piege(rng, 1.0, 1.0), (-2.10, 0.02, 1.75), -40)
    a = np.array([(-0.20, 0.04, -2.3), (-0.12, 0.06, -1.8), (0.02, 0.045, -2.05)])
    branches(c, a, np.array([(1, 0.02, 0.2), (1, 0.02, -0.3), (0.9, 0.02, 0.5)]), np.broadcast_to(UP, a.shape), 0.62, rng, seches=0.0, sombre=(0.85, 1.18))
    # --- le coffre ; la caisse sur son traîneau, les ballots de peaux
    coffre(c, COFFRE, 1, rng, 0, 0.9, 0.55, 0.6)
    o = traineau(rng, 1.30, 0.60)
    q = caisse(0.62, 0.36, 0.60, rng, 'chene', CH, 3, 0.004)
    ferrures(q, 0.62, 0.36, 0.60, (-0.18, 0.18))
    o.merge(q, (0, 0.19, -0.06))
    ballot_de_peaux(o, (-0.25, 0.67, -0.02), (0.25, 0.67, -0.08), 0.120, rng, (0.80, 0.69, 0.59))
    c.merge(o, CAISSE + (0, 0, 0.06), -6)
    touffes(p, rng, ((3.35, 0.4, 3), (3.4, -1.4, 4), (3.3, -3.1, 4), (-3.35, 0.9, 5), (-3.35, 2.2, 5), (-3.35, -1.2, 5), (-1.7, -3.35, 5), (0.2, -3.4, 4), (2.4, -3.35, 3), (3.1, 3.1, 3), (-1.0, 3.6, 3)), (0, 0, 6, 4), (0.24, 0.50))
    champignons(m, np.array((-2.98, 0.30, 2.60)), Z, rng, 0.07, 3)


# --- 2. La halte de la vénerie -----------------------------------------------------------------------------------------------------

def venerie(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    VERT_, CREME_, OCRE, BO = np.array((0.40, 0.56, 0.45)), np.array((0.97, 0.93, 0.83)), np.array((0.96, 0.78, 0.46)), np.asarray(MIEL) * (0.92, 0.84, 0.78)
    ROUGE_, DO = np.array((0.70, 0.29, 0.25)), np.array((0.93, 0.87, 0.74))
    terre_battue(s, 0.1, 0.0, 3.9, 3.8, rng, (0.90, 0.83, 0.74), 0.018)
    # --- le pavillon vert, le cerf d'or sur ses pentes, une bande crème à feuillages
    w, h, l = 0.98, 1.93, 1.24
    b = tente_d_etoffes(rng, w, h, l, 'laine', VERT_, mats_=('chene', BO), pomme=('dorure', DO), feston_=((CREME_, ROUGE_), 12), rideau_=('laine', CREME_, ((CREME_, VERT_), 7)), dedans=(0.50, 0.52, 0.42), tapis_=(0.62, 0.30, 0.26), lampe_=2, ouvert=1.0)
    for sx in (-1, 1):
        z0, z1 = (-l + 0.02, l - 0.02) if sx < 0 else (l - 0.02, -l + 0.02)
        S, N = tendue((sx * 0.045, h + 0.012, z0), (sx * 0.045, h + 0.012, z1), (sx * (w + 0.025), 0.04, z1), (sx * (w + 0.025), 0.04, z0), rng, 0.052, 0.004)
        U, V_ = np.meshgrid(np.linspace(0, 1, 29), np.linspace(0.80, 0.965, 4), indexing='ij')
        toile(b, S(U, V_) + N * 0.010, 'laine', ROUGE_, dessous=False)
        sens = np.sign(np.dot(N, np.cross(S(0.6, 0.5) - S(0.4, 0.5), S(0.5, 0.6) - S(0.5, 0.4))))
        for i in range(11):                                                                  # des feuilles de chêne dorées
            silhouette_sur(b, 'laine', FEUILLE * (1, -1 if i % 2 else 1), S, (i + 0.5) / 11, 0.882, 0.225 / (2 * l), 0.225 / math.hypot(w, h), OCRE, 0.018, 1, (sens,))
        for v in (0.80, 0.965):
            u = np.linspace(0, 1, 15)
            tube(b, 'dorure', S(u, 0 * u + v) + N * 0.014, 0.008, 5, tint=DO, caps=False)
        silhouette_sur(b, 'laine', 'cerf', S, 0.50, 0.44, 0.98 / (2 * l), 0.98 / math.hypot(w, h), OCRE, 0.007, 2, (sens,))
    bois_de_cerf(b, (0, h + 0.08, l + 0.295), 0.62, 0, True, (0.94, 0.80, 0.50), (1.0, 0.90, 0.64))
    t.merge(b, TENTE, 90)
    # --- le râtelier de chasse : panneaux verts au cerf, arcs, cor, épieux ; au-dessus, le tableau du jour et le faucon
    for z in (0.44, 1.50, 2.56):
        haut_ = 1.02 if z == 1.50 else 1.98
        tournage(m, 'chene', [(0.052, -0.05), (0.052, 0.10), (0.036, 0.14), (0.036, 0.82), (0.052, 0.86), (0.052, 0.92), (0.034, 0.97), (0.034, haut_ - 0.06), (0.044, haut_)], (-2.85, 0, z), UP, 12, BO, rng)
    boule(m, 'dorure', (-2.85, 1.065, 1.50), 0.056, DO, 12, 7)
    boule(m, 'dorure', (-2.85, 2.03, 0.44), 0.060, DO, 12, 7)
    for z0, z1 in ((0.475, 1.467), (1.533, 2.525)):
        for sg in (1, -1):
            quad(m, 'blanc', *[(-2.85 + sg * 0.030, y, z) for y, z in (((0.10, z1), (0.10, z0), (0.84, z0), (0.84, z1)) if sg > 0 else ((0.10, z0), (0.10, z1), (0.84, z1), (0.84, z0)))], VERT_ * 1.06, two=False)
            for y in (0.13, 0.81):
                poutre(m, 'chene', (-2.85 + sg * 0.040, y, z0), (-2.85 + sg * 0.040, y, z1), 0.075, 0.035, X * sg, BO, 0.006, rng)
            silhouette(m, 'dorure', 'cerf', (-2.85 + sg * 0.036, 0.26, (z0 + z1) / 2), Z * -sg, UP, 0.42, 0.010, DO)
    poutre(m, 'chene', (-2.85, 0.90, 0.46), (-2.85, 0.90, 2.54), 0.12, 0.05, UP, BO, 0.010, rng)
    poutre(m, 'chene', (-2.85, 1.93, 0.36), (-2.85, 1.93, 2.90), 0.075, 0.075, UP, BO, 0.012, rng)
    for k, (z, quoi) in enumerate(((0.66, 'faisan'), (0.98, 'lievre'), (1.30, 'faisan'), (1.72, 'colvert'), (2.04, 'lievre'))):
        at = np.array((-2.80, 1.89, z))
        if quoi == 'lievre':
            lievre(m, at, rng, 90)
        else:
            oiseau_pendu(m, at, unit((1, 0, 0.5)), rng, quoi, 2.9, 0.05)
    faucon(m, (-2.85, 1.975, 2.78), unit((0.75, 0, 0.66)), rng, 3.7)
    for y0, y1, z0 in ((0.30, 1.72, 0.90), (0.24, 1.66, 1.10)):                              # deux arcs, debout devant les panneaux
        arc(m, (-2.70, (y0 + y1) / 2 - 0.12, z0), unit((-0.05, 1, 0)), -Z, 1.25, rng, (0.92, 0.72, 0.52))
    carquois(m, (-2.70, 0.16, 1.98), unit((-0.03, 1, 0.10)), rng, (0.70, 0.30, 0.24), 8, (CREME_, OCRE))
    carquois(m, (-2.70, 0.16, 2.22), unit((-0.03, 1, -0.08)), rng, (0.44, 0.52, 0.42), 8, (CREME_, ROUGE_))
    o = cor_de_chasse(rng, 0.19, (0.96, 0.84, 0.58))
    m.merge(o, (-2.76, 0.64, 1.50), matrix=np.stack([-Z, UP, X], 1))
    for k, z in enumerate((0.36, 0.30)):                                                     # les épieux
        lance(m, (-2.66 + 0.05 * k, 0.0, z), (-2.84, 2.38 - 0.08 * k, z + 0.04), rng, 0.36, 0.085, X, BO, pennon=None)
    # --- le mât, ses bois dorés, la flamme verte au cerf
    M = np.array((-2.85, 0, 3.04))
    tournage(m, 'chene', [(0.062, -0.05), (0.062, 0.9), (0.050, 2.6), (0.036, 4.30)], M, UP, 12, BO, rng)
    for y in (0.95, 2.10, 4.24):
        tournage(m, 'dorure', [(0.045, -0.03), (0.070, -0.02), (0.070, 0.02), (0.045, 0.03)], M + UP * y, UP, 14, DO)
    boule(m, 'dorure', M + UP * 4.34, 0.072, DO, 12, 7)
    bois_de_cerf(m, M + UP * 4.36, 0.34, 33, False, (0.94, 0.80, 0.50), (1.0, 0.90, 0.64))
    S = flamme_au_vent(m, M + UP * 4.16 + LE_LONG * 0.05, LE_LONG, 0.72, 2.75, rng, VERT_, CREME_)
    silhouette_sur(m, 'laine', 'cerf', S, 0.335, 0.47, 0.52 / 2.75, 0.52 / 0.61, OCRE, 0.014)
    signe_sur(m, 2, 'soleil', S(*np.meshgrid(np.linspace(0.022, 0.148, 7), np.linspace(0.22, 0.76, 7), indexing='ij')) + REGARD * 0.012, ROUGE_)
    # --- le feu, deux faisans à la broche
    foyer(f, FEU_, rng, 'taille', (0.80, 0.77, 0.73), 0.42, 11, (0.74, 0.64, 0.56), (0.17, 0.20), 0.58)
    a, z = broche(f, FEU_, 1.12, 0.80, rng, 24, ('laiton', OR), np.asarray(BO))
    for k in (0.32, 0.64):
        o = Bag()
        volaille(o, (0, 0, 0), 25 + 60 * k, rng)
        f.merge(o, a + (z - a) * k, matrix=np.stack([unit(z - a), UP, np.cross(unit(z - a), UP)], 1))
    # --- le tapis, les coussins, le plateau
    tapis_au_sol(c, (0.05, 0, 1.55), 1.70, 1.02, rng, (0.74, 0.34, 0.29), VERT_ * 0.92, OCRE, 78, medaillon=(2, 'soleil'))
    for x, z, a, ton in ((-0.18, 2.12, 20, VERT_ * 1.15), (-0.28, 1.12, -14, OCRE), (0.42, 2.28, 48, CREME_)):
        o = Bag()
        coussin(o, (0, 0.045, 0), 0.44, 0.40, 0.145, ton, 'laine', ('dorure', DO))
        c.merge(o, (x, 0, z), a)
    tournage(c, 'laiton', [(0.0, 0.0), (0.205, 0.002), (0.235, 0.020), (0.240, 0.018), (0.215, -0.006), (0.0, -0.008)], (0.22, 0.070, 1.62), UP, 24, OR)
    for x, z in ((0.12, 1.56), (0.20, 1.74), (0.33, 1.68)):
        gobelet(c, (x, 0.080, z))
    for k in range(5):
        boule(c, 'lisse', (0.30 + 0.05 * math.cos(k * 1.3), 0.105, 1.53 + 0.05 * math.sin(k * 1.3)), 0.032, ((0.86, 0.30, 0.24), (0.84, 0.72, 0.36))[k % 2], 8, 5)
    # --- le coffre rouge ; la malle d'osier et son goûter
    coffre(c, COFFRE, 2, rng, 0, 0.9, 0.55, 0.6)
    o = malle_d_osier(rng)
    U, V_ = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(-1, 1, 11), indexing='ij')
    P = np.stack([U * 0.40, 0.33 + 0.10 * np.exp(-((np.abs(V_) - 1.0) / 0.22) ** 2) + 0.012 * np.sin(U * 7) * np.cos(V_ * 6) - 0.16 * np.clip(V_ - 1.0, 0, 1), V_ * 0.33], -1)
    toile(o, P[:, ::-1], 'laine', CREME_)
    for k in (3, 9):
        tube(o, 'laine', P[k] + UP * 0.004, 0.007, 5, tint=ROUGE_, caps=False)
    pain(o, (-0.17, 0.36, 0.10), 0.34, 0.15, 0.12, 18, rng, 0.92)
    pain(o, (-0.14, 0.42, -0.06), 0.32, 0.14, 0.11, -10, rng, 0.86)
    fromage(o, (0.17, 0.35, 0.13), 0.115, 0.085, 30, rng)
    for x, z, w_ in ((0.05, -0.17, 8), (0.18, -0.16, -9)):
        bouteille(o, (x, 0.34, z), 0.30, (0.30, 0.42, 0.30), 0, (0.56, 0.16, 0.13))
    for k in range(6):
        boule(o, 'lisse', (0.02 + 0.065 * (k % 3), 0.385 + 0.03 * (k // 3), 0.03 + 0.06 * (k // 3)), 0.036, ((0.80, 0.24, 0.19), (0.82, 0.66, 0.30))[k % 2], 9, 6)
    c.merge(o, CAISSE, -8)
    touffes(p, rng, ((3.35, 0.2, 4), (3.35, -1.8, 4), (3.3, -3.1, 4), (-3.35, 0.9, 5), (-3.35, 2.2, 5), (-3.35, -1.4, 4), (-1.9, -3.35, 5), (0.2, -3.4, 4), (2.6, 3.2, 3), (-0.8, 3.7, 3)), (4, 0, 2, 0), (0.20, 0.42))


def lievre(b, at, rng, yaw):
    """Un lièvre pendu par les pattes de derrière (celui de l'étal 85)."""
    from e85_etal import lapin
    return lapin(b, at, rng, 0.44, tints(rng, (0.98, 0.88, 0.76), 0.06), yaw)


# --- 3. La hutte de roseaux ----------------------------------------------------------------------------------------------------------

def marais(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    BF, TE, VOILE = np.array((0.95, 0.96, 0.95)), np.array((0.47, 0.64, 0.66)), np.array((0.94, 0.93, 0.87))
    terre_battue(s, 0.4, 0.3, 3.5, 3.3, rng, (0.80, 0.80, 0.80), 0.018)
    t.merge(hutte_de_roseaux(rng), TENTE, 90)
    # --- le muret : une barque plate couchée sur le flanc, calée par deux pieux
    m.merge(barque_plate(rng), (-2.985, 0.45, 1.5), matrix=np.stack([Z, X, UP], 1) @ turn(0, 0, 0))
    for z in (0.72, 2.30):
        bois_flotte(m, (-2.70, -0.05, z), (-2.98, 1.12, z + 0.03), 0.034, rng, BF, 0.02, 0)
    a = np.stack([np.full(16, -3.06) + rng.normal(0, 0.03, 16), np.full(16, -0.03), np.linspace(0.40, 2.62, 16)], 1)
    plumets(m, a, np.stack([rng.normal(0.02, 0.05, 16), np.ones(16), rng.normal(0, 0.10, 16)], 1), np.stack([-np.ones(16), 0 * a[:, 0], rng.normal(0, 0.6, 16)], 1), rng.uniform(1.0, 1.28, 16), rng, **ROSEAUX)
    for z, k in ((0.44, 0), (2.60, 1)):                                                     # les coins, garnis de roseaux
        a = np.array([(-2.90 + 0.05 * i, -0.03, z + (0.05 if k else -0.05) * (i % 2)) for i in range(4)])
        plumets(m, a, UP + rng.normal(0, 0.08, (4, 3)), np.stack([rng.normal(0, 1, 4), 0 * a[:, 0], np.ones(4)], 1), rng.uniform(0.95, 1.15, 4), rng, **ROSEAUX)
    foene(m, (-2.36, 0.0, 0.92), (-2.80, 1.98, 0.80), rng)
    foene(m, (-2.44, 0.0, 1.16), (-2.82, 2.12, 1.10), rng, 3, 0.12, 0.24)
    bois_flotte(m, (-2.40, 0.0, 1.80), (-2.86, 2.62, 1.98), 0.020, rng, BF, 0.01, 0, pointe=0.9)      # la perche
    glene(m, (-2.62, 0.52, 1.52), 0.15, 4, 0.012, 0.92, rng)
    for z, q in ((0.98, 'cane'), (2.02, 'tadorne')):                                         # deux appelants pendus au plat-bord
        at = np.array((-2.70, 0.86, z))
        canard_de_bois(m, at - UP * 0.42 + X * 0.05, 5 if z < 1.5 else 175, q, 0.38, 0, False)
        cord(m, [at + (-0.05, 0.05, 0), at + (0.02, 0.0, 0), at + (0.04, -0.20, 0.03), at + (0.05, -0.33, 0.06 if z < 1.5 else -0.06)], 0.007, 5, 0.92)
    # --- la perche courbe et son fanal de verre
    M = np.array((-2.84, 0, 2.74))
    g = Ch.spline(np.array([M - UP * 0.08, M + (-0.04, 1.20, 0.02), M + (0.02, 2.30, 0.0), M + (0.26, 3.00, 0.02), M + (0.66, 3.16, 0.04), M + (0.90, 2.96, 0.05)]), 26)
    tube(m, 'bois', g, np.interp(np.linspace(0, 1, 26), (0, 0.6, 1), (0.046, 0.034, 0.013)), 9, tint=BF, rng=rng, bump=0.06)
    ligature(m, M + UP * 0.70, UP, 0.052, 0.10, 0.012, 0.9)
    m.merge(lanterne(3, 2.0, rng), g[-1] - UP * 0.01)
    # --- la corde aux canards, de la hutte à une perche derrière la caisse
    P2 = np.array((3.02, 0, -2.98))
    bois_flotte(m, P2 - UP * 0.08, P2 + UP * 3.0, 0.050, rng, BF, 0.015, 2)
    haut = TENTE + (1.32, 2.92, 0.0)
    bois_flotte(t, TENTE + (1.16, 1.2, 0.05), haut + UP * 0.12, 0.034, rng, BF, 0.01, 0)
    a, z, u = haut, P2 + UP * 2.90, np.linspace(0, 1, 26)
    g = a + (z - a) * u[:, None] - UP * (4 * 0.07 * u * (1 - u))[:, None]
    cord(m, g, 0.012, 5, 0.92)
    for k, q in ((3, 'colvert'), (7, 'colvert'), (11, 'plumes'), (15, 'colvert'), (19, 'flotteur'), (23, 'plumes')):
        if q == 'colvert':
            oiseau_pendu(m, g[k], unit(REGARD + LE_LONG * rng.normal(0, 0.4)), rng, 'colvert', 3.5, 0.06)
        elif q == 'flotteur':
            m.merge(lanterne(3, 1.5, rng, False), g[k] - UP * 0.01)
        else:
            for i in (-1, 0, 1):
                longue_plume(m, g[k] - UP * 0.05, g[k] - UP * (0.44 - 0.05 * abs(i)) + LE_LONG * 0.10 * i, REGARD, 0.036)
            cord(m, [g[k] + UP * 0.01, g[k] - UP * 0.06], 0.012, 6, 0.9)
    # --- le feu de galets, deux canards à la broche
    foyer(f, FEU_, rng, 'galet', (0.78, 0.80, 0.82), 0.42, 13, (0.88, 0.86, 0.82), (0.18, 0.23), 0.60)
    a, z = broche(f, FEU_, 1.12, 0.80, rng, 24, ('forge', FER_CLAIR), BF)
    for k in (0.32, 0.64):
        o = Bag()
        volaille(o, (0, 0, 0), 25 + 60 * k, rng, (0.76, 0.58, 0.42))
        f.merge(o, a + (z - a) * k, matrix=np.stack([unit(z - a), UP, np.cross(unit(z - a), UP)], 1))
    # --- la flottille d'appelants, les nattes
    planche(c, 'bois', (0.10, 0.055, 2.86), (1.60, 0.055, 2.60), 0.27, 0.045, UP, BF, 0.012, rng)                      # ceux du jour, qui sèchent sur leur planche
    for u, a, q in ((0.12, 62, 'colvert'), (0.42, 95, 'cane'), (0.72, 48, 'tadorne')):
        canard_de_bois(c, (0.10 + 1.50 * u, 0.080, 2.86 - 0.26 * u), a, q, 0.40)
    for x, z, a, q in ((2.15, 2.55, 20, 'sarcelle'), (0.75, 3.26, 74, 'colvert')):
        canard_de_bois(c, (x, 0.012, z), a, q, 0.40)
    tournage(c, 'terre', [(0.0, 0.0), (0.050, 0.0), (0.060, 0.045), (0.054, 0.085), (0.0, 0.080)], (1.82, 0.0, 2.30), UP, 12, (0.80, 0.70, 0.62))
    tournage(c, 'lisse', [(0.0, 0.0), (0.047, 0.0)], (1.82, 0.088, 2.30), UP, 12, (0.42, 0.62, 0.50))
    tube(c, 'bois', [(1.83, 0.075, 2.30), (1.94, 0.165, 2.24)], (0.006, 0.0045), 5, tint=BF)
    for x, z, a in ((0.25, 1.45, 84), (1.45, -0.72, 6)):
        o = Bag()
        g = np.stack(np.meshgrid(np.linspace(-0.62, 0.62, 9), np.linspace(-0.36, 0.36, 5), indexing='ij'), -1)
        nappe(o, 'osier', np.stack([g[..., 0], 0.050 + 0.006 * np.sin(g[..., 0] * 9), g[..., 1]], -1), g / 0.5, (0.80, 0.83, 0.80), np.broadcast_to(UP, g.shape[:2] + (3,)))
        coussin(o, (-0.30, 0.05, 0.02), 0.42, 0.40, 0.13, ((0.46, 0.60, 0.68), (0.93, 0.92, 0.88))[int(x > 1)], 'laine', 'corde')
        c.merge(o, (x, 0, z), a)
    # --- le coffre de grève ; la caisse pleine d'appelants
    coffre(c, COFFRE, 3, rng, 0, 0.9, 0.55, 0.6)
    o = caisse(0.68, 0.40, 0.68, rng, 'bois', BF * 0.95, 3, 0.012, couvercle=False)
    quad(o, 'paille', (-0.32, 0.30, 0.32), (0.32, 0.30, 0.32), (0.32, 0.30, -0.32), (-0.32, 0.30, -0.32), (0.86, 0.80, 0.68))
    for x, y, z, a, q, ro in ((-0.13, 0.29, 0.10, 70, 'tadorne', 6), (0.16, 0.30, -0.02, 20, 'cane', -8), (-0.10, 0.31, -0.18, 110, 'sarcelle', 0), (0.02, 0.44, 0.02, 42, 'colvert', 4)):
        canard_de_bois(o, (x, y, z), a, q, 0.34, ro, False)
    c.merge(o, CAISSE, -7)
    a = []
    for x, z in ((-2.9, -3.25), (-2.3, -3.28), (-1.6, -3.24), (-0.9, -3.28), (-3.22, -2.6), (-3.24, -1.9), (-3.22, -1.3)):       # des roseaux verts contre la hutte
        a += [(x + rng.normal(0, 0.10), -0.03, z + rng.normal(0, 0.06)) for _ in range(5)]
    a = np.array(a)
    plumets(p, a, UP + rng.normal(0, 0.09, a.shape), rng.normal(size=a.shape) * (1, 0.05, 1), rng.uniform(1.0, 1.5, len(a)), rng, **ROSEAUX)
    touffes(p, rng, ((3.35, 0.4, 4), (3.35, -1.4, 4), (3.3, -3.1, 4), (-3.35, 0.7, 4), (-3.38, 2.4, 4), (0.2, -3.4, 5), (2.6, 3.2, 4), (-1.0, 3.6, 4)), (6, 6, 4), (0.28, 0.56), (0.92, 0.96, 0.84))


CHOIX = {'numero': 118, 'element': 'Le bivouac de chasseur', 'boite': (7.2, 3.0, 7.2), 'choix': {
    1: {'titre': "L'affût du trappeur", 'texte': "abri de branches de sapin et peau d'ours, bois de cerf, peaux dans leurs cerceaux, corde à fourrures, viande au fumoir", 'fait': trappeur},
    2: {'titre': 'La halte de la vénerie', 'texte': "pavillon vert au cerf d'or, râtelier d'arcs et de cors, faisans pendus, faucon sur son perchoir, malle d'osier", 'fait': venerie},
    3: {'titre': 'La hutte de roseaux', 'texte': "roseaux courbés en ogive, barque plate couchée en muret, canards de bois peints, foënes, fanal de verre", 'fait': marais}}}


def rangs(qui, detail, **k):
    """qui : la personne du camp (sa sorte, son apparence) ; detail : la petite vue du milieu ; k : ce qui change pour toutes les vues."""
    vue_ = {'scene': 2, 'creux': [-3.6, 3.6, -3.5, 3.6], 'lentille': 28, 'look': [-0.10, 1.50, -0.25], **k}
    la = {'gens': [[qui[0], -0.45, 2.45, 65, 0, '', 0.0, {'breed': qui[1]}]]}
    return [(940, [{**vue_, **la, 'half': 4.00, 'cap': 33, 'plongee': 15, 'large': 1.22}, {**vue_, 'half': 3.75, 'cap': -36, 'plongee': 12, 'large': 1.04}]),
            (640, [{**vue_, 'look': [-0.95, 1.10, -1.95], 'half': 1.55, 'cap': 68, 'plongee': 8, 'large': 1.0, 'lentille': 42}, {**vue_, **detail},
                   {**vue_, **la, 'half': 3.85, 'cap': 30, 'plongee': 13, 'large': 1.02, 'nuit': True}])]


VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:hunter_camp', 'cap': 33, 'plongee': 24}, 'groupe': [('r0_0', 1.0)],
        'rangs': rangs(('patron', 0), {'look': [-2.6, 0.95, 1.5], 'half': 1.40, 'cap': 62, 'plongee': 10, 'large': 0.95})}
CHOIX['choix'][2]['vues'] = {'rangs': rangs(('burgher', 2), {'look': [-2.75, 1.22, 1.65], 'half': 1.45, 'cap': 58, 'plongee': 6, 'large': 0.95})}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(('pauper', 0), {'look': [-2.3, 0.85, 1.6], 'half': 1.45, 'cap': 56, 'plongee': 12, 'large': 0.95})}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
