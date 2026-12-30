"""112. La scierie (« sawmill ») : 9.4 x 7.2 m, murs de 3.2 m, pente 0.7, porte de 2.6 x 2.6 m au milieu, toujours ouverte ; fenêtres de 1.0 x 1.1 m, à 1.1 m
du sol, à x = ±2.91 devant, ±2.35 derrière et au milieu de chaque pignon. Un gardien y dort : de la lumière la nuit. Le jeu pose déjà autour la pile de troncs,
les planches et le chevalet (89). python e112_scierie.py <dossier> [choix] [brouillon]"""
import sys

from abandon import plat
from bois import *  # noqa: F401,F403
from e87_bois import billot
from e89_scierie import treteau
from e92_lanternes import lanterne_du_bourg, potence_dragon

W, D, H, P = 9.4, 7.2, 3.2, 0.7
A, Z0 = W / 2, D / 2


SILHOUETTES.update(voilier=[(-0.50, 0.16), (-0.42, 0.02), (0.36, 0.02), (0.56, 0.22), (0.05, 0.17), (0.05, 0.25), (0.40, 0.30), (0.045, 0.84), (0.045, 0.98), (0.0, 0.98), (0.0, 0.88), (-0.36, 0.30), (0.0, 0.25), (0.0, 0.17)])


def baies(c):
    return [(c.avant, c.avant.s(-2.914, 0)), (c.avant, c.avant.s(2.914, 0)), (c.arriere, c.arriere.s(-2.35, 0)), (c.arriere, c.arriere.s(2.35, 0)), (c.droite, D / 2), (c.gauche, D / 2)]


def souche_et_haches(b, at, rng, tint, k=1.0):
    """Un billot, deux haches plantées dedans, des éclats autour."""
    at = np.asarray(at, float)
    billot(b, at, 0.30 * k, 0.50 * k, rng, mousse=0.35)
    for (x, z), (hx, hz) in (((0.05, 0.08), (0.52, 0.30)), ((-0.09, -0.08), (-0.40, 0.26))):
        hache(b, at + (hx * k, 1.10 * k, hz * k), at + (x * k, 0.52 * k, z * k), (-hx, -0.8, -hz), rng, 0.20, tint, 0.019, 0.02, None, 'acier', 0.55)
    for _ in range(9):
        a, q, w = rng.uniform(0, 6.28), rng.uniform(0.4, 0.85), rng.uniform(0, 3.14)
        o = at + (math.sin(a) * q, 0.02, math.cos(a) * q)
        d = np.array((math.sin(w), 0, math.cos(w))) * rng.uniform(0.05, 0.11)
        poutre(b, 'chene', o - d, o + d + UP * 0.01, 0.045, 0.02, UP, tints(rng, (1.0, 0.95, 0.86), 0.06), 0.004, rng)


def planches_appuyees(b, m, s, rng, n, haut, tint, mat='chene', nu=0.10):
    """Des planches neuves debout contre le mur."""
    for k in range(n):
        q = s + (k - n / 2) * 0.17 + rng.uniform(-0.04, 0.04)
        h = haut * rng.uniform(0.86, 1.05)
        p0, p1 = m.at(q, 0.02, nu + 0.50 + 0.03 * (k % 3)), m.at(q + rng.uniform(-0.10, 0.10), h, nu + 0.05 + 0.02 * (k % 2))
        planche(b, mat, p0, p1, rng.uniform(0.17, 0.24), 0.036, unit(m.n + UP * 0.2), tints(rng, tint, 0.07), 0.005, rng)


# --- 1. La grande scie des bûcherons ---------------------------------------------------------------------------------------------------

def bucherons(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F, OC, PI, TOIT = np.asarray(FUME), np.array((0.84, 0.75, 0.64)), np.array((0.70, 0.72, 0.74)), np.array((0.62, 0.50, 0.46))
    av = c.avant
    porte(b, av, A, 2.6, 2.6, rng, ('chene', F * 1.10), ('chene', F), 0.34, ouverte=66, deux=True, ferrure=(FER, 'crosses'), mur_=('chene', F * 0.7), linteau=0.10, sors=0.12, profond=0.26, seuil=None)
    for m, s in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 1.10, rng, ('chene', F), mur_=('chene', F * 0.7), linteau=0.08, plomb='carreaux', meneaux=(1, 0), vb=v, sors=0.12, plomb_pas=0.17, n=0.06,
                volets=dict(tint=F * 0.92, sorte='planches', ferrure=(FER, 'lance'), ouvert=165))
    # --- des dosses à bord sauvage entre des troncs entiers
    for m in c.murs:
        moellons(b, m.decale(0.12), 0, 0.50, rng, (0.66, 0.38), PI, profond=(0.05, 0.16), mousse=0.45)
        dosses(b, m, 0.46, H if not m.pignon else H + P * D / 2, rng, 0.37, OC)
    for x in (-A, A):
        for z in (-Z0, Z0):
            o = np.array((x * 1.012, 0, z * 1.016))
            tube(b, 'ecorce', [o, o + UP * 1.6, o + UP * (H + 0.05)], (0.235, 0.215, 0.200), 13, tint=(0.72, 0.70, 0.70), rng=rng, bump=0.05)
    for m in (c.droite, c.gauche):
        piece(b, m, (0.05, H + 0.02), (D - 0.05, H + 0.02), 0.24, 0.20, F, rng, 0.17)
        frise(b, 1, 'entailles', m.at(0.4, H + 0.02, 0.172), m.at(D - 0.4, H + 0.02, 0.172), m.n, 0.18, GRAVE[1])
        piece(b, m, (D / 2, H + 0.12), (D / 2, float(m.top(D / 2)) - 0.10), 0.24, 0.18, F, rng, 0.16)
        for sg in (-1, 1):
            piece(b, m, (D / 2 + sg * 1.75, H + 0.12), (D / 2 + sg * 0.10, H + 1.62), 0.18, 0.15, F * 1.05, rng, 0.15, arc=0.10)
    # la lame ronde et ses deux haches au pignon de droite
    q = c.droite.at(D / 2, H + 0.98, 0.24)
    for sg in (-1, 1):
        o = Bag()
        hache(o, (-sg * 0.98, -0.62, 0.0), (sg * 0.82, 0.50, 0.0), (sg * 0.55, -0.85, 0), rng, 0.42, F * 1.45, 0.036, 0.02, Z, 'acier', 0.62)
        b.merge(o, q + X * 0.05 * (sg > 0), matrix=plat(c.droite))
    lame_ronde(b, q + X * 0.10, X, 0.50, 26)
    # le portail : montants tressés, la scie à deux mains, les potences à tête de dragon
    for sg in (-1, 1):
        s = A + sg * 1.47
        frise(b, 1, 'tresse', av.at(s, 2.52, 0.122), av.at(s, 0.14, 0.122), av.n, 0.25, GRAVE[1])
    frise(b, 1, 'runes', av.at(A - 1.62, 2.80, 0.142), av.at(A + 1.62, 2.80, 0.142), av.n, 0.20, GRAVE[1])
    passe_partout(b, av, A, 2.42, 2.15, 0.17, bois=F, penche=0)
    for sg in (-1, 1):
        o = Bag()
        potence_dragon(o, rng)
        b.merge(o, av.at(A + sg * 1.90, 2.32, 0.14))
    # --- le toit de bardeaux roux, son lanterneau où part la poussière
    y = couvrir(t, c, rng, 0.80, 0.80, 'chene', TOIT, 0.30, 0.23, 0.028, 'pointu', 0.30, 0.14, 0.016, bois=('chene', F), coule=0.10, vert=(0.66, 0.74, 0.50))
    faitieres(t, c, rng, y, 0.80, 0.13, 0.9, 'chene', TOIT * 0.9, 0.10, mortier=(0.3, 0.3, 0.32))
    L = Corps(3.9, 1.9, 0.92, 0.72, (0.0, 0.0), c.faite - 0.72)
    for m in L.murs:
        if m.pignon:
            Ch.boarding(t, m.at, m.n, lambda s, m=m: float(m.top(s)) - 0.02, m.long, (), 'chene', F * 1.15, 0.20, 0.04, 0.008, rng, lambda s: -0.2, 0.0, False, spread=0.12)
        else:
            quad(t, 'lisse', m.at(0, 0, -0.10), m.at(m.long, 0, -0.10), m.at(m.long, m.haut, -0.10), m.at(0, m.haut, -0.10), (0.06, 0.06, 0.07))
            for k in range(5):
                planche(t, 'chene', m.at(0.05, 0.13 + 0.165 * k, 0.0), m.at(m.long - 0.05, 0.13 + 0.165 * k, 0.0), 0.17, 0.030, unit(m.n * 0.75 + UP * 0.66), tints(rng, OC, 0.07), 0.005, rng)
            for s in np.linspace(0.06, m.long - 0.06, 4):
                poutre(t, 'chene', m.at(s, -0.1, 0.03), m.at(s, m.haut + 0.02, 0.03), 0.13, 0.13, m.n, F, 0.012, rng)
    yl = couvrir(t, L, rng, 0.36, 0.40, 'chene', TOIT, 0.26, 0.21, 0.026, 'pointu', 0.22, 0.13, 0.016, bois=('chene', F), coule=0.02, vert=(0.66, 0.74, 0.50))
    faitieres(t, L, rng, yl, 0.40, 0.11, 0.8, 'chene', TOIT * 0.9, 0.02, mortier=(0.3, 0.3, 0.32))
    rives(t, L, rng, yl, 0.42, 0.36, 0.20, 0.05, 'chene', F * 1.05, (1, 'entailles', GRAVE[1]), 0.30)
    for p, u, o, sz in rives(t, c, rng, y, 0.80, 0.80, 0.36, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 0.66):
        haut_ = np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)
        sculpture(t, 'loup', 'chene', p - u * 0.14, unit(u + UP * 0.12), unit(haut_), 0.82, F * 1.20, 2600, sz * o[0] < 0)
    sculpture(t, 'corbeau', 'ardoise', (0.9, yl + 0.05, 0), unit((0.8, 0, 0.6)), UP, 0.62, (0.42, 0.43, 0.48), 2600)
    # --- la cour : la grue et son banc de scie, les haches, les planches
    grue(b, (-7.05, 0, 5.0), (1.0, 0, 0.18), rng, 5.1, 2.6, tint=F, pend=1.10, sens=(1, 0.09, 0.30))
    b.merge(banc_de_scie(rng, 'chene', F * 1.25), (-3.55, 0, 6.65), 4)
    souche_et_haches(b, (3.15, 0, 5.75), rng, F * 1.4)
    planches_appuyees(b, av, av.s(4.12, 0), rng, 5, 2.35, (1.0, 0.95, 0.86))
    for x, z, w in ((4.5, 6.2, 70), (4.9, 5.75, 62), (4.62, 5.9, 66)):
        d = np.array((math.sin(math.radians(w)), 0, math.cos(math.radians(w)))) * 0.75
        grume(b, np.array((x, 0.15 if x != 4.62 else 0.42, z)) - d, np.array((x, 0.15 if x != 4.62 else 0.42, z)) + d, 0.155, rng, tint=(0.72, 0.68, 0.66), noeuds=1, courbe=0.0)
    dalles(b, [(0.0, Z0 + 0.6, 2.8, 0.9), (0.4, Z0 + 1.55, 2.3, 0.8), (-0.3, Z0 + 2.45, 1.8, 0.8)], rng, PI)
    herbes_au_pied(b, c, rng, 110, (0, 6, 1, 4), (0.26, 0.58), (0.78, 0.92, 0.80), [(0, Z0 + 0.5, 2.0), (4.1, Z0 + 0.4, 0.7)])
    dedans(b, c, rng, murs=(0.46, 0.38, 0.30), plancher=('chene', F), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


# --- 2. La scierie à vent --------------------------------------------------------------------------------------------------------------------

def triqueballe(rng, mat, tint, r=0.98, ecorce=(0.72, 0.68, 0.66)):
    """Le diable à grumes : deux très grandes roues, un tronc pendu sous l'essieu. La flèche va vers +x."""
    o = Bag()
    t = np.asarray(teinte(tint))
    for sg in (-1, 1):
        o.merge(roue(r, 0.085, 12, 0.10, (0.11, 0.34), mat, t, rng=rng), (0, r, sg * 0.80))
    poutre(o, mat, (0, r, -0.92), (0, r, 0.92), 0.16, 0.18, UP, t, 0.016, rng)
    poutre(o, mat, (0, r + 0.17, -0.52), (0, r + 0.17, 0.52), 0.17, 0.16, UP, t * 1.06, 0.016, rng)
    poutre(o, mat, (-0.50, r + 0.34, 0), (3.05, 0.70, 0), 0.13, 0.15, UP, t * 1.05, 0.016, rng)
    poutre(o, mat, (2.86, 0.76, -0.46), (2.86, 0.76, 0.46), 0.075, 0.075, UP, t, 0.012, rng)
    grume(o, (-1.75, 0.50, 0.02), (2.05, 0.46, -0.02), 0.265, rng, tint=ecorce, mousse=0.2, noeuds=3, courbe=0.03, cotes=16)
    for x in (-0.30, 0.34):
        a = np.linspace(-0.35 * np.pi, 1.35 * np.pi, 15)
        tour = np.stack([np.full(15, x), 0.49 - np.sin(a) * -0.305 - 0.0, np.cos(a) * 0.305], 1)
        chaine_en_ligne(o, np.vstack([(x * 0.3, r - 0.05, 0.12), (x, 0.49 + 0.10, 0.31), tour[::-1][2:-2], (x * 0.3, r - 0.05, -0.12)]), 0.060, 0.008, 'forge', FER_CLAIR)
    return o


def tour_du_moulin(t, v, rng, xm, y0, y1, r, bois, planches, tuile, voile, bande, R=3.7, angle=21):
    """La tour à huit pans posée à cheval sur le faîte : ses planches, sa galerie, son bonnet de tuiles et ses quatre ailes."""
    o, ov = Bag(), Bag()
    coin = lambda k, q: np.array((math.sin(math.radians(45 * k + 22.5)) * q, 0.0, math.cos(math.radians(45 * k + 22.5)) * q)) / math.cos(math.pi / 8)
    h = y1 - y0
    for k in range(8):
        a, z = coin(k - 1, r), coin(k, r)
        m = Mur(a + UP * y0, z + UP * y0, h)
        if k in (0, 4):
            fenetre(o, m, m.long / 2, h - 1.10, 0.44, 0.66, rng, ('chene', bois), 0.12, 0.09, 0.05, (1, 0), plomb='losanges', mur_=('chene', bois), vb=ov, linteau=0.02)
        Ch.boarding(o, m.at, m.n, lambda s: h, m.long, m.trous, 'blanc', planches, 0.20, 0.035, 0.006, rng, spread=0.06)
        poutre(o, 'chene', z + UP * y0, z + UP * y1, 0.15, 0.15, unit(z), tints(rng, bois, 0.05), 0.014, rng)
        for yy in (h * 0.42, h - 0.07):
            piece(o, m, (0, yy), (m.long, yy), 0.15, 0.12, bois, rng, 0.05)
        console(o, m, 0.02, h * 0.42 + 0.02, 0.50, 0.50, rng, bois, large=0.10, n=0.03)
        for q in (0.12, 0.30, 0.48):
            poutre(o, 'chene', coin(k - 1, r + q) + UP * (y0 + h * 0.42 + 0.10), coin(k, r + q) + UP * (y0 + h * 0.42 + 0.10), 0.175, 0.055, UP, tints(rng, bois * 1.25, 0.06), 0.008, rng, caps=False)
    pts = np.array([coin(k, r + 0.52) + UP * (y0 + h * 0.42 + 0.12) for k in range(9)])
    balustrade(o, pts, 0.62, rng, 'chene', bois * 1.1, 'bois', 0.22)
    toit_rond(o, (0, 0), [(r + 0.36, y1 - 0.10), (r + 0.18, y1 + 0.18), (r * 1.02, y1 + 0.62), (r * 0.72, y1 + 1.22), (r * 0.30, y1 + 1.66), (0.05, y1 + 2.05)], rng, 'tuile', tuile, 0.17, 0.16, 0.015, mur=r, dessous=('chene', np.clip(bois * 2.1, 0, 1)))
    tournage(o, 'blanc', [(r + 0.02, y1 - 0.34), (r + 0.12, y1 - 0.27), (r + 0.14, y1 - 0.20), (r + 0.25, y1 - 0.13), (r + 0.25, y1 - 0.05)], cotes=32, tint=planches)
    epi(o, (0, y1 + 1.98, 0), 0.85, rng, 'or', 1.0)
    c = np.array((0, y1 + 0.52, 0))
    tube(o, 'chene', [c, c + Z * (r + 0.90) + UP * 0.05], (0.17, 0.15), 12, tint=bois * 1.1, rng=rng)
    block(o, 'chene', c + Z * (r + 0.12), (0.62, 0.62, 0.46), bois, None, 0.03, 0.004, rng)
    a = Bag()
    ailes(a, (0, 0, 0), rng, R, angle, ('chene', bois * 1.15), voile, bande)
    o.merge(a, c + Z * (r + 0.88) + UP * 0.05, matrix=turn(0, -5, 0))
    t.merge(o, (xm, 0, 0))
    v.merge(ov, (xm, 0, 0))


def vent(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BR, OC, CL = np.array((0.46, 0.42, 0.42)), np.array((0.90, 0.76, 0.54)), np.array((0.95, 0.90, 0.80))
    PI, TU, BQ, VE = np.array((0.82, 0.79, 0.73)), np.array((0.56, 0.38, 0.33)), np.array((0.62, 0.41, 0.33)), np.array((0.33, 0.46, 0.38))
    av = c.avant
    porte(b, av, A, 2.6, 2.6, rng, ('blanc', VE), ('chene', BR), 0.24, ouverte=66, sorte='z', ferrure=((0.56, 0.52, 0.44), 'crosses'), mur_=('taille', PI * 0.8), deux=True, seuil=None, profond=0.24, linteau=0.12)
    for m, s in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 1.10, rng, ('chene', BR), 0.16, 0.11, 0.055, (1, 0), plomb='losanges', mur_=('crepi', OC), linteau=0.04, vb=v, volets=dict(tint=VE, mat='blanc', sorte='z', ferrure=None, ouvert=170))
    for m in c.murs:
        crepir(b, m, OC, rng=rng, y0=0.80, sale=0.28)
        appareiller(b, m.decale(0.07), 0, 0.34, rng, 0.17, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, mousse=0.10)
        appareiller(b, m.decale(0.03), 0.34, 0.84, rng, 0.080, (0.20, 0.25), 'tuile', BQ, (0.0, 0.006), 0.005, 0.011, 0.13, 0.02, fond=(0.74, 0.70, 0.62))
        P_ = appuyer(m, 1.10)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.16)
        coupe = next(i for i in range(len(P_) - 1) if P_[i] < A < P_[i + 1]) if m is av else None
        for p_, q_ in ([(P_, mo)] if coupe is None else [(P_[:coupe + 1], mo[:coupe]), (P_[coupe + 1:], mo[coupe + 1:])]):
            colombage(b, m, 0.86, H, p_, q_, rng, BR, 0.17, arc=0.08, sabliere=(0.16, 0.20))
        if m.pignon:
            colombage_pignon(b, m, H, rng, BR, entraits=(0.42,), montants=(-0.95, 0.95, -2.0, 2.0), arc=0.07)
            frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(D - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
    # au pignon de droite, le soleil de la guilde : une lame dorée, un visage au milieu
    q = c.droite.at(D / 2, H + 1.05, 0.07)
    lame_ronde(b, q, X, 0.80, 22, 0.03, (0.92, 0.80, 0.56), 'laiton', ('laiton', OR))
    medaillon(b, c.droite, D / 2, H + 1.05, 0.44, rng, 2, 'soleil', (0.48, 0.14, 0.11), OR, ('laiton', OR), 0.07)
    y = couvrir(t, c, rng, 0.70, 0.66, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.08, 0.11, 0.016, bois=('chene', BR), coule=0.05)
    faitieres(t, c, rng, y, 0.66, 0.14, 0.36, 'tuile', TU * 1.02, 0.05)
    rives(t, c, rng, y, 0.68, 0.70, 0.28, 0.055, 'chene', BR * 1.1, (2, 'losanges', GRAVE[2]))
    for sx in (-1, 1):
        epi(t, (sx * (A + 0.68), y + 0.05, 0), 0.72, rng, 'or', 0.9)
    tour_du_moulin(t, v, rng, -1.55, 4.55, 8.35, 1.22, BR, CL, TU, (0.96, 0.92, 0.82), (0.76, 0.44, 0.35))
    cheminee(t, (3.05, 3.9, -1.15), 7.15, 0.78, 0.62, rng, 'brique', BQ, 'mitre', 1.0, mitre=2)
    # le portail : linteau gravé, deux lanternes, l'enseigne aux scies
    frise(b, 2, 'losanges', av.at(A - 1.62, 2.80, 0.062), av.at(A + 1.62, 2.80, 0.062), av.n, 0.15, GRAVE[2])
    for sg in (-1, 1):
        q = av.at(A + sg * 1.86, 2.58, 0.05)
        poutre(b, 'forge', q, q + Z * 0.42, 0.03, 0.035, UP, FER, 0.004, rng)
        b.merge(lanterne_du_bourg(0.92, rng), q + Z * 0.38 - UP * 0.04)
    # --- la cour : le banc, le diable à grumes, des poutres équarries
    b.merge(banc_de_scie(rng, 'chene', np.array((0.66, 0.60, 0.56)), lame=(0.80, 0.80, 0.82)), (-3.75, 0, 6.70), -5)
    b.merge(triqueballe(rng, 'chene', np.array((0.60, 0.50, 0.44))), (4.35, 0, 6.35), -24)
    planches_appuyees(b, av, av.s(4.12, 0), rng, 5, 2.30, (1.0, 0.95, 0.86))
    for i, (x, yy) in enumerate(((-6.35, 0.11), (-6.08, 0.11), (-5.81, 0.11), (-6.22, 0.35), (-5.95, 0.35), (-6.08, 0.59))):
        poutre(b, 'chene', (x, yy, 2.0 + rng.uniform(-0.1, 0.1)), (x, yy, -1.6 + rng.uniform(-0.1, 0.1)), 0.23, 0.22, UP, tints(rng, (0.94, 0.86, 0.76), 0.06), 0.014, rng, bouts=2)
    marches(b, Z0, 1, 3.0, rng, 'taille', PI, 0.085, 0.6)
    herbes_au_pied(b, c, rng, 110, (4, 5, 7, 2, 6), (0.24, 0.50), (0.94, 1.0, 0.88), [(0, Z0 + 0.5, 2.2), (4.1, Z0 + 0.4, 0.7)])
    dedans(b, c, rng, murs=(0.58, 0.48, 0.36), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


# --- 3. Le chantier naval --------------------------------------------------------------------------------------------------------------------

def demi_coque(rng, k, tons):
    """L'enseigne : la moitié d'une coque peinte, clouée à plat. tons : les teintes du plat-bord à la quille."""
    o, q = Bag(), Barque(5.4, 0.78, 0.0, 1.25)
    n = 11
    bordage(o, 'blanc', q.S, n, [tons[min(int(i * len(tons) / n), len(tons) - 1)] for i in range(n)], rng, 26, 0.03, 3.0, None, cotes=(1,))
    tt = np.linspace(0, 1, 25)
    for f in (0.0, 1.0):
        L = q.S(tt, np.full(25, f)) * (1, 1, f < 0.5)
        tube(o, 'blanc', L, 0.055, 7, tint=tons[1])
    for t0 in (0.0, 1.0):
        L = q.S(np.full(9, t0), np.linspace(0, 1, 9)) * (1, 1, 0.5)
        tube(o, 'blanc', np.vstack([L[0] + unit(L[0] - L[1]) * 0.30, L]), 0.075, 7, tint=tons[1])
    s = Bag()
    return s.merge(o, (0, 0, 0), scale=k)


def chantier(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    DE, BL, SA = np.array((0.90, 0.93, 0.95)), np.array((0.97, 0.98, 0.95)), np.array((0.40, 0.58, 0.61))
    RO, GR, TOIT = np.array((0.66, 0.36, 0.31)), np.array((0.78, 0.81, 0.83)), np.array((0.70, 0.78, 0.84))
    av = c.avant
    porte(b, av, A, 2.6, 2.6, rng, ('blanc', SA * 1.1), ('bois', DE), 0.24, 0.0, 66, 'z', ((0.50, 0.58, 0.62), 'droit'), mur_=('bois', DE * 0.7), linteau=0.14, deux=True, seuil=None)
    for m, s in baies(c):
        fenetre(b, m, s, 1.10, 1.0, 1.10, rng, ('blanc', BL), 0.18, 0.10, 0.06, (1, 1), volets=dict(tint=SA, mat='blanc', sorte='z', ferrure=None, ouvert=166), mur_=('bois', DE * 0.6), vb=v)
    for m in c.murs:
        moellons(b, m.decale(0.08), 0, 0.36, rng, (0.60, 0.34), GR, profond=(0.03, 0.12), mousse=0.15)
        Ch.boarding(b, m.at, m.n, lambda s: H, m.long, m.trous, 'blanc', BL, 0.21, 0.045, 0.007, rng, lambda s: 0.30, 0.0, False, 0.012, 0.0, 0.035)
        if m.pignon:
            Ch.siding(b, m.at, m.n, lambda y: (max(0.0, (y - H) / P), D - max(0.0, (y - H) / P)), H + P * D / 2 - 0.02, (), 'blanc', SA * 1.45, 0.18, rng, 0.022, H, 0.06)
            planche(b, 'blanc', m.at(0.0, H, 0.065), m.at(D, H, 0.065), 0.20, 0.06, m.n, BL, 0.010, rng)
            frise(b, 3, 'vagues', m.at(0.3, H, 0.097), m.at(D - 0.3, H, 0.097), m.n, 0.15, SA * 0.9)
    for x in (-A, A):
        for z in (-Z0, Z0):
            o = np.array((x * 1.008, 0, z * 1.010))
            tube(b, 'bois', [o, o + UP * 1.6 + rng.normal(0, 0.01, 3), o + UP * (H + 0.02)], (0.190, 0.175, 0.160), 12, tint=tints(rng, DE, 0.03), rng=rng)
            for y in (0.70, 2.55):
                ligature(b, o + UP * y, Y, 0.180, 0.20, 0.015)
    b.merge(demi_coque(rng, 0.50, (SA * 0.85, BL, RO, RO * 0.94, RO)), c.droite.at(D / 2 + 0.02, H + 0.34, 0.10), matrix=plat(c.droite))
    # --- bardeaux gris de mer, rives blanches à vagues, deux oiseaux au bout du faîte
    y = couvrir(t, c, rng, 0.75, 0.70, 'bois', TOIT, 0.27, 0.21, 0.024, 'ecaille', 0.04, 0.10, 0.008, bois=('bois', DE), coule=0.05, vert=(0.78, 0.84, 0.72))
    faitieres(t, c, rng, y, 0.70, 0.13, 0.9, 'bois', TOIT * 1.05, 0.05, mortier=(0.5, 0.52, 0.52))
    rives(t, c, rng, y, 0.72, 0.75, 0.32, 0.06, 'blanc', BL, (3, 'vagues', SA * 0.9))
    girouette(t, (A - 0.35, y + 0.02, 0), rng, 'voilier', 1.15, 24)
    epi(t, (-A - 0.66, y + 0.03, 0), 0.62, rng, 'os', 1.0)
    cheminee(t, (2.9, 3.9, -1.2), 7.0, 0.72, 0.66, rng, 'chaux', (0.93, 0.94, 0.92), 'dalle', 1.0)
    # le portail : deux membrures de navire en ogive, une lanterne de verre
    zo = Z0 + 1.02
    for sg in (-1, 1):
        u = np.linspace(0, 1, 15)
        x = sg * (1.74 + 0.16 * np.sin(np.pi * u * 0.9) - 1.62 * np.clip((u - 0.60) / 0.40, 0, 1) ** 1.7)
        p = np.stack([x, -0.1 + 3.55 * np.sin(u * np.pi / 2) ** 0.98, np.full(15, zo)], 1)
        for i in range(14):
            poutre(b, 'bois', p[i], p[i + 1], 0.17, 0.21, Z, tints(rng, DE * 0.98, 0.03), 0.018, rng, caps=i in (0, 13))
    ligature(b, (0, 3.42, zo), X, 0.115, 0.34, 0.018)
    b.merge(lanterne(3, 1.35, rng), (0, 3.22, zo))
    # --- la cour : la barque sur ses tins, la bigue qui lève un couple
    ou, yaw = np.array((-5.15, 0, 6.35)), 7
    b.merge(barque_en_chantier(rng, neuf=(1.0, 0.95, 0.85)), ou, yaw)
    tete = np.array((-7.05, 6.05, 5.75))
    for p in ((-8.55, 0, 4.35), (-8.0, 0, 7.95)):
        p = np.asarray(p, float)
        tube(b, 'bois', [p, (p + tete) / 2 + (0.05, 0, 0), tete + unit(tete - p) * 0.42], (0.125, 0.115, 0.080), 11, tint=tints(rng, DE, 0.03), rng=rng)
    ligature(b, tete, unit((0.4, 1, 0)), 0.15, 0.30, 0.016)
    cord(b, [tete, (-5.6, 5.55, 1.2)], 0.018, 5, 0.9)
    q = Barque()
    f = np.linspace(0.0, 1.0, 9)
    U = np.vstack([q.S(np.full(9, 0.45), f), (q.S(np.full(9, 0.45), f) * (1, 1, -1))[::-1][1:]]) * (0, 1, 1)
    o = Bag()
    for i in range(len(U) - 1):
        poutre(o, 'chene', U[i], U[i + 1], 0.070, 0.085, unit(np.cross(X, U[i + 1] - U[i])), (1.0, 0.95, 0.85), 0.008, rng, caps=i in (0, len(U) - 2))
    poutre(o, 'chene', (0, 1.42, -0.96), (0, 1.42, 0.96), 0.05, 0.10, UP, (1.0, 0.95, 0.85), 0.008, rng)
    pose = tete + (0.05, -3.10, 0.0)
    b.merge(o, pose, 64)
    pal = tete - UP * 0.42
    for yy in (0.0, -0.72):
        tournage(b, 'bois', [(0, -0.05), (0.10, -0.05), (0.085, 0), (0.10, 0.05), (0, 0.05)], pal + UP * yy, X, 14, MIEL)
    for x in (-0.05, 0.0, 0.05):
        cord(b, [pal + (0, 0.0, x), pal + (0, -0.72, x)], 0.011, 4, 0.92)
    for sg in (-1, 1):
        cord(b, [pal - UP * 0.80, pose + turn(64) @ np.array((0, 1.44, sg * 0.72))], 0.013, 5, 0.92)
    cord(b, [pal, (-7.6, 3.2, 6.6), (-7.95, 1.1, 7.75)], 0.013, 5, 0.92)
    # l'atelier sous la voile : un mât qu'on taille, le brai qui chauffe
    TO = [np.array((0.90, 0.88, 0.82)), np.array((0.90, 0.88, 0.82)), np.array((0.50, 0.63, 0.67))]
    auvent(b, ((1.95, 2.72, Z0 + 0.62), (5.25, 2.72, Z0 + 0.62)), ((1.95, 2.24, Z0 + 3.15), (5.25, 2.24, Z0 + 3.15)), TO, 9, 0.16, 'toile', 0.24, 'loques', bord=None, vent=0.03, rng=rng)
    for x in (1.95, 5.25):
        tube(b, 'bois', [(x, 0, Z0 + 3.20), (x, 2.52, Z0 + 3.15)], (0.060, 0.050), 9, tint=tints(rng, DE, 0.04), rng=rng)
        cord(b, [(x, 2.36, Z0 + 3.15), (x + (0.5 if x > 3 else -0.35), 0.02, Z0 + 4.05)], 0.011, 4, 0.92)
    o = Bag()
    for x in (2.55, 4.55):
        treteau(o, x, rng, 'bois', DE * 0.95, 0.62, 0.80, 0.09)
    tube(o, 'chene', [(1.60, 0.79, 0.0), (3.4, 0.80, 0.0), (5.70, 0.79, 0.0)], (0.120, 0.110, 0.075), 8, tint=(1.0, 0.95, 0.85), rng=rng)
    copeaux(o, (3.4, 0, 0.1), 0.6, 46, rng)
    b.merge(o, (0, 0, Z0 + 2.15))
    b.merge(tonneau(0.32, 0.84, 18, 'bois', DE * 0.92, 'fer', rng, False, contenu=('lisse', (0.08, 0.08, 0.09), 0.86)), (A + 0.62, 0, Z0 - 0.55))
    for i, (z, w) in enumerate(((-1.35, 0.03), (-1.75, -0.02), (-2.15, 0.02))):
        aviron(b, c.droite.at(D / 2 + 1.5 + 0.40 * i, 2.65, 0.10), c.droite.at(D / 2 + 1.5 + 0.40 * i + w, 0.02, 0.46), rng, 'bois', DE, (0.66, 0.36, 0.31) if i % 2 else (0.40, 0.58, 0.61))
    dalles(b, [(0.0, Z0 + 0.6, 2.6, 0.9), (0.35, Z0 + 1.55, 2.1, 0.8), (-0.2, Z0 + 2.45, 1.7, 0.8)], rng, (0.80, 0.82, 0.84))
    herbes_au_pied(b, c, rng, 100, (6, 7, 6), (0.26, 0.55), (0.96, 0.98, 0.86), [(0, Z0 + 0.5, 2.2), (3.4, Z0 + 0.6, 1.9)])
    dedans(b, c, rng, murs=(0.60, 0.60, 0.56), plancher=('bois', DE * 0.9), haut=H - 0.1, ou=(0, 1.5, -1.5), force=1.3)


CHOIX = {'numero': 112, 'element': "La scierie", 'boite': (W + 1.6, 6.3, D + 1.6), 'choix': {
    1: {'titre': "La grande scie des bûcherons", 'texte': "planches à bord sauvage entre des troncs entiers, bardeaux roux, lanterneau, grue à tenailles, têtes de loup", 'fait': bucherons},
    2: {'titre': "La scierie à vent", 'texte': "murs ocre à pans de bois, tuiles rousses, moulin à ailes à cheval sur le toit, soleil en lame dorée, diable à grumes", 'fait': vent},
    3: {'titre': "Le chantier naval", 'texte': "planches blanches et sarcelle, demi-coque en enseigne, barque en construction, bigue, atelier sous une voile", 'fait': chantier}}}


def rang(scene=2, haut=2.75, demi=6.9, detail=((A, 4.3, 0.0), 2.3, 62), porche=2.7, look_x=-0.4, gens=(('farmer', 0.55, 7.2, 20, 4, ''),), cap=28, **k):
    vue = {'scene': scene, 'creux': [-A, A, -Z0, Z0], 'look': [look_x, haut, 0.6], 'lentille': 28, **k}
    gens = [list(q) for q in gens]
    return [(940, [{**vue, 'cap': cap, 'plongee': 7, 'half': demi, 'large': 1.28, 'gens': gens}, {**vue, 'cap': -146, 'plongee': 12, 'half': demi, 'large': 0.98}]),
            (640, [{**vue, 'look': [-2.6, 1.75, Z0 + 1.4], 'half': porche, 'cap': 14, 'plongee': 5, 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 6, 'large': 0.95},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 7, 'half': demi - 0.2, 'large': 1.2, 'gens': gens}])]


VUES = {'groupe_haut': 520, 'jeu': {'decor': 'maison:sawmill', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][2]['vues'] = {'rangs': rang(2, 5.35, 8.0, detail=((-1.5, 8.6, 2.0), 3.9, 24), cap=33)}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, 2.9, 7.5, look_x=-1.7, gens=(('fisher', 0.55, 7.2, 20, 2, ''),))}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
