"""116. Le campement (« outpost », vingt-quatre par île) : 8 x 8 m à ciel ouvert, l'entrée vers +z. Pleins dans le jeu : la tente (x -3.6..-0.6, z -3.6..-1.4, faîte à 1.95 m),
un muret à droite (x 3.3..3.6, z -3.4..0.4) et un à gauche (x -3.6..-3.3, z 1.6..3.4), hauts de 1.1 m, le feu en (1.6, 1.4), le coffre en (1.0, -3.4), la caisse en (2.4, -3.4).
Le reste, plus bas que 20 cm ou plus haut que les têtes, se traverse. python e116_campement.py <dossier> [choix] [brouillon]"""
import sys

from camp import *  # noqa: F401,F403

TENTE, FEU_, COFFRE, CAISSE = np.array((-2.1, 0, -2.5)), np.array((1.6, 0, 1.4)), np.array((1.0, 0, -3.4)), np.array((2.4, 0, -3.4))
REGARD = unit((0.545, 0, 0.839))                                                            # d'où l'on voit la planche : les bannières s'y tournent
LE_LONG = unit((0.839, 0, -0.545))


def parties(e):
    return [e.partie(k) for k in ('sol', 'tente', 'murets', 'feu', 'camp', 'plantes')]


# --- 1. Le mur de boucliers ------------------------------------------------------------------------------------------------------

def boucliers(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    CH = np.asarray(FUME) * 1.45
    BL, BG, AR, OC, RO = (np.array(q) for q in ((0.95, 0.93, 0.88), (0.50, 0.60, 0.70), (0.34, 0.36, 0.41), (0.88, 0.74, 0.54), (0.68, 0.44, 0.38)))
    terre_battue(s, 0.0, 0.0, 4.5, 4.4, rng, (0.84, 0.79, 0.72), 0.018)
    t.merge(tente_de_peaux(rng, tete=('loup', 0.47, 'chene', MIEL), rideau_=(0.84, 0.76, 0.70), motif=(1, 'betes', (0.96, 0.95, 0.91), 0.40), lampe_=1, ouvert=1.6), TENTE, 90)
    # --- le muret de droite : des pieux, cinq boucliers dehors, les armes pendues dedans
    palissade(m, (3.42, 0, 0.36), (3.42, 0, -3.38), 0.98, rng, dedans=-X)
    styles = (('rayons', (BG, BL)), ('parti', (AR, OC)), ('cible', (BL, BG)), ('quartiers', (RO, BL)), ('rayons', (AR, BL)))
    for k, z in enumerate((-0.04, -0.78, -1.52, -2.26, -3.00)):
        bouclier(m, (3.575, 0.60 + 0.03 * math.sin(k * 2.1), z), unit((1, 0.10, 0.02)), 0.415, rng, *styles[k], rng.uniform(0, 360))
    hache(m, (3.245, 0.28, -0.52), (3.245, 0.92, -0.50), -Z, rng, 0.19, CH, normale=X)
    arc(m, (3.225, 0.62, -1.20), unit((0, 1, 0.16)), -Z, 1.25, rng)
    carquois(m, (3.215, 0.30, -1.62), unit((0, 1, -0.12)), rng)
    hache(m, (3.245, 0.25, -2.30), (3.245, 0.90, -2.34), Z, rng, 0.17, CH, normale=X)
    casque(m, (3.40, 1.12, -2.72), 95, 1.0, (0.62, 0.63, 0.66), 'acier', ('forge', FER_CLAIR), True)
    # --- le muret de gauche : des rondins couchés, une peau jetée dessus, des lances
    for r_ in range(4):
        grume(m, (-3.45, 0.13 + 0.245 * r_, 1.62 + rng.uniform(-0.04, 0.04)), (-3.45, 0.13 + 0.245 * r_, 3.38 + rng.uniform(-0.04, 0.04)), 0.130, rng, 'ecorce', ECORCE, mousse=0.25 if r_ > 1 else 0.10, courbe=0.0)
    for z in (1.62, 3.38):
        for sx in (-1, 1):
            pieu(m, (-3.45 + sx * 0.17, 0, z + 0.12 * (1 if z < 2 else -1)), 1.16 + rng.uniform(0, 0.08), 0.055, rng)
    a = np.radians((-100, -60, -15, 25, 70, 110))
    peau(m, [np.array((-3.45 - math.sin(q) * 0.175, 0.90 + math.cos(q) * 0.175 - (0.30 if abs(q) > 1.5 else 0.0), 2.72)) for q in a], [np.array((-math.sin(q), math.cos(q) + 0.1, 0)) for q in a], 0.44, (0.80, 0.77, 0.75), (0.42, 0.40, 0.42), rng, 13, 20, pattes=0.12, tombe=0.12)
    for z, x in ((1.92, -3.02), (2.10, -2.96), (3.16, -3.04)):
        lance(m, (x, 0.0, z), (-3.36, 2.02 + rng.uniform(-0.06, 0.08), z + rng.uniform(-0.05, 0.05)), rng, 0.30, 0.060, X, CH)
    hache(m, (-3.06, 1.42, 2.12), (-3.42, 1.03, 2.08), unit((-0.55, -1.0, 0.0)), rng, 0.20, CH)
    # --- l'étendard au corbeau, son mât lié au muret
    M = np.array((3.44, 0, 0.50))
    tube(m, 'chene', [M - UP * 0.1, M + UP * 2.3, M + UP * 4.72], (0.066, 0.056, 0.040), 10, tint=CH, rng=rng)
    for y in (0.35, 0.82):
        ligature(m, M + UP * y, UP, 0.070, 0.12, 0.014, 0.88)
    etendard(m, M + UP * 4.38 + LE_LONG * 0.03, LE_LONG, 0.92, 2.20, rng, (0.42, 0.52, 0.64), (1, 'corbeau', (0.95, 0.95, 0.92), 0.84, 0.30), bas='flamme', bord=(0.011, 'corde', 0.95))
    sculpture(m, 'corbeau', 'chene', M + UP * 4.70, unit(REGARD * 0.7 + LE_LONG * -0.7), UP, 0.0, CH * 1.05, 3200, taille=3.6, creux=0.45)
    P2 = np.array((3.44, 0, -3.46))
    tube(m, 'chene', [P2 - UP * 0.1, P2 + UP * 1.6, P2 + UP * 3.05], (0.052, 0.046, 0.036), 9, tint=CH, rng=rng)
    guirlande(m, P2 + UP * 2.98, TENTE + (1.52, 2.20, 0.03), rng, (BL, BG, AR), 0.18, 0.30, (0.15, 0.26), 'loque')
    guirlande(m, P2 + UP * 2.94, M + UP * 3.10, rng, (BG, BL, AR), 0.26, 0.30, (0.15, 0.26), 'loque')
    tube(m, 'forge', Ch.spline(np.array([M + UP * 2.36, M + UP * 2.50 - LE_LONG * 0.16, M + UP * 2.44 - LE_LONG * 0.30]), 8), 0.013, 6, tint=FER)
    m.merge(lanterne(1, 2.1, rng), M + UP * 2.42 - LE_LONG * 0.30)
    # --- le feu et sa broche, deux troncs à demi enterrés, le billot
    foyer(f, FEU_, rng, r=0.45)
    a, z = broche(f, FEU_, 1.12, 0.80, rng, 24)
    cuissot(f, a + (z - a) * 0.34, a + (z - a) * 0.62, rng, k=1.10)
    for (x0, z0), (x1, z1), ton, dos in (((0.35, 2.35), (0.05, 0.95), (0.88, 0.86, 0.86), (0.50, 0.48, 0.52)), ((1.10, 0.05), (2.55, 0.00), (0.80, 0.70, 0.60), (0.50, 0.42, 0.38))):
        A, B = np.array((x0, 0.055, z0)), np.array((x1, 0.055, z1))
        grume(c, A, B, 0.125, rng, 'ecorce', ECORCE, mousse=0.2, courbe=0.0)
        d = unit(B - A)
        q = (A + B) / 2 + UP * 0.130
        w = np.cross(UP, d)
        peau(c, [q + w * 0.24 - UP * 0.03, q + w * 0.10 + UP * 0.015, q - w * 0.10 + UP * 0.015, q - w * 0.24 - UP * 0.03], [UP] * 4, 0.40, ton, dos, rng, 11, 14, pattes=0.05, tombe=0.10, queue=False)
    corne(c, (0.62, 0.05, 1.92), unit((1, 0.05, -0.35)), 0.27, 0.030, UP, cercle=('laiton', ARGENT))
    chope(c, (0.86, 0.04, 2.42), 0.054, 0.14, 'chene', MIEL, ('forge', FER_CLAIR), 60, True, rng)
    # --- le coffre, la caisse, les peaux roulées
    coffre(c, COFFRE, 1, rng)
    o = caisse(0.76, 0.66, 0.74, rng, 'chene', CH, 4, 0.003)
    ferrures(o, 0.76, 0.66, 0.74, (-0.22, 0.22))
    frise(o, 1, 'runes', (-0.205, 0.36, 0.3715), (0.205, 0.36, 0.3715), Z, 0.095, GRAVE[1], retrait=0.004)
    ballot_de_peaux(o, (-0.26, 0.82, 0.02), (0.24, 0.82, -0.04), 0.115, rng, (0.84, 0.80, 0.76))
    c.merge(o, CAISSE, -5)
    touffes(p, rng, ((3.75, 0.2, 3), (3.80, -1.6, 4), (3.74, -3.2, 4), (-3.78, 1.8, 4), (-3.72, 3.3, 4), (-3.55, -1.3, 4), (-2.1, -3.85, 4), (0.2, -3.9, 4), (2.9, -3.95, 3), (3.4, 3.2, 3), (-1.4, 4.1, 3)))


# --- 2. Le chariot bâché ---------------------------------------------------------------------------------------------------------

def voyageurs(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    BO, R, C, T, D = np.asarray(MIEL) * (0.95, 0.88, 0.82), np.array((0.70, 0.31, 0.27)), np.array((1.0, 0.98, 0.91)), np.array((0.42, 0.60, 0.63)), np.array((0.93, 0.87, 0.74))
    terre_battue(s, 0.0, 0.0, 4.5, 4.4, rng, (0.90, 0.83, 0.74), 0.018)
    t.merge(chariot(rng, bois=BO * 0.8, panneau_=T, cadre=C, filet=D, bandes=(R, C)), TENTE, 90)
    # ce qui pend au flanc du chariot : poêles de cuivre, louche, seau, corde
    for x, r_, y in ((-2.95, 0.135, 0.76), (-2.55, 0.105, 0.80)):
        q = np.array((x, y, TENTE[2] + 0.965))
        tournage(t, 'laiton', [(0.0, 0.0), (r_ * 0.92, 0.004), (r_, 0.045), (r_ * 0.94, 0.046), (r_ * 0.86, 0.012), (0.0, 0.010)], q, Z, 18, (0.86, 0.72, 0.62))
        tube(t, 'forge', [q + UP * r_ * 0.96 + Z * 0.02, q + UP * (r_ + 0.20) + Z * 0.012], (0.011, 0.008), 6, tint=FER)
    louche(t, (-2.24, 0.62, TENTE[2] + 0.965), (-2.24, 0.96, TENTE[2] + 0.965), 0.05, 'chene', BO, rng)
    for j in range(4):
        a = np.linspace(0, 2 * np.pi, 17)
        cord(t, np.stack([-1.62 + 0.13 * np.sin(a), 0.78 + 0.17 * np.cos(a), np.full(17, TENTE[2] + 0.955 + 0.020 * j)], 1), 0.013, 5, 0.92)
    # --- le paravent de toile rayée et ses trois écus
    Z_ = np.linspace(0.36, -3.38, 5)
    for i, z in enumerate(Z_):
        tournage(m, 'chene', [(0.040, -0.05), (0.040, 0.06), (0.030, 0.10), (0.030, 0.98), (0.040, 1.00), (0.040, 1.04), (0.024, 1.06)], (3.45, 0, z), UP, 11, BO, rng)
        boule(m, 'dorure', (3.45, 1.115, z), 0.056, D, 11, 7)
        if i == 4:
            break
        u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 9), indexing='ij')
        L_ = z - Z_[i + 1]
        fleche_ = 0.050 * np.sin(np.pi * u) * (1 - v)
        P = np.stack([3.452 + 0.050 * np.sin(np.pi * u) * np.sin(np.pi * v * 0.9) + 0.008 * np.sin(17 * u + 3 * v + i), 1.00 - fleche_ - 0.95 * v, z - 0.03 - (L_ - 0.06) * u], -1)
        cols = [(R, C)[int(k / 12 * 4) % 2] for k in range(12)]
        toile(m, P, 'laine', 1.0, rayures=cols)
        tube(m, 'dorure', P[:, 0], 0.010, 6, tint=D, caps=False)
        for k in range(8):                                                                  # le volant festonné
            w = np.linspace(k / 8, (k + 1) / 8, 5)
            y0 = 1.00 - 0.050 * np.sin(np.pi * w)
            x0 = np.full(5, 3.468)
            zz = z - 0.03 - (L_ - 0.06) * w
            Q = np.stack([np.stack([x0, y0, zz], 1), np.stack([x0 + 0.006, y0 - 0.07 - 0.065 * np.sin(np.pi * (w * 8 - k)) ** 0.8, zz], 1)], 1)
            toile(m, Q, 'laine', (T, C)[k % 2])
            tube(m, 'dorure', Q[:, 1], 0.005, 5, tint=D, caps=False)
    for z, nom, champ in ((-0.58, 'tour', (0.70, 0.31, 0.27)), (-1.51, 'balance', (0.36, 0.48, 0.60)), (-2.45, 'cles', (0.70, 0.31, 0.27))):
        ecu(m, (3.52, 0.50, z), unit((1, 0.03, 0)), 0.40, 0.52, 2, nom, champ)
    # --- le bois fendu, rangé sous son petit toit
    o = Bag()
    corde_de_bois(o, rng, -0.80, 0.80, 0.05, 0.92, 0.0, 0.32, 0.062, (0.70, 0.62, 0.56), 0.75)
    for y in (0.28, 0.72):                                              # le fond de la pile : on ne voit pas entre les bûches
        planche(o, 'chene', (-0.84, y, 0), (0.84, y, 0), 0.44, 0.030, Z, (0.30, 0.25, 0.21), 0.004, rng)
    for x in (-0.86, 0.86):
        tournage(o, 'chene', [(0.045, -0.05), (0.045, 0.10), (0.034, 0.14), (0.034, 0.96), (0.045, 0.99), (0.045, 1.05)], (x, 0, 0), UP, 10, BO, rng)
    for sg in (-1, 1):
        planche(o, 'chene', (-0.98, 1.075, sg * 0.115), (0.98, 1.075, sg * 0.115), 0.25, 0.030, unit((0, 1, sg * 0.35)), tints(rng, BO, 0.05), 0.006, rng)
    poutre(o, 'chene', (-1.0, 1.125, 0), (1.0, 1.125, 0), 0.06, 0.05, UP, BO * 0.95, 0.010, rng)
    m.merge(o, (-3.45, 0, 2.5), 90)
    # --- le mât peint, l'étendard au soleil, le fanal
    M = np.array((3.45, 0, 0.56))
    mat_spirale(m, M - UP * 0.05, 0.056, 4.75, (R, C), 0.70)
    tournage(m, 'dorure', [(0.046, 0.0), (0.066, 0.015), (0.036, 0.05), (0.090, 0.13), (0.094, 0.17), (0.072, 0.23), (0.026, 0.27), (0.014, 0.33), (0.0, 0.40)], M + UP * 4.68, UP, 16, D)
    etendard(m, M + UP * 4.42 + LE_LONG * 0.05, LE_LONG, 0.92, 2.15, rng, (0.36, 0.50, 0.60), (2, 'soleil', DORE, 0.80, 0.33), 'brocart', 'dents', bord=(0.012, 'dorure', D), bois=('chene', BO))
    tube(m, 'laiton', Ch.spline(np.array([M + UP * 2.62, M + UP * 2.80 - LE_LONG * 0.10, M + UP * 2.84 - LE_LONG * 0.28, M + UP * 2.70 - LE_LONG * 0.36]), 12), (0.017, 0.012), 7, tint=OR)
    m.merge(lanterne(2, 2.6, rng), M + UP * 2.70 - LE_LONG * 0.355)
    P2 = np.array((3.45, 0, -3.50))
    mat_spirale(m, P2 - UP * 0.05, 0.044, 3.15, (R, C), 0.62)
    boule(m, 'dorure', P2 + UP * 3.13, 0.062, D, 11, 7)
    guirlande(m, P2 + UP * 3.00, M + UP * 3.25, rng, (R, C, T, (0.93, 0.80, 0.56)), 0.24, 0.27)
    P3 = TENTE + (-1.30, 0, 1.02)
    tube(m, 'chene', [P3 + UP * 0.6, P3 + UP * 2.95], (0.030, 0.024), 8, tint=BO)
    boule(m, 'dorure', P3 + UP * 2.98, 0.045, D, 9, 6)
    guirlande(m, P3 + UP * 2.90, P2 + UP * 2.95, rng, (R, C, T, (0.93, 0.80, 0.56)), 0.26, 0.27)
    # --- le feu, sa potence de fer, la bouilloire de cuivre
    foyer(f, FEU_, rng, 'taille', (0.80, 0.77, 0.73), 0.45, 11, (0.74, 0.64, 0.56), (0.17, 0.20), 0.60)
    q = FEU_ + (0.52, 0, -0.50)
    d = unit(FEU_ - q)
    tube(f, 'forge', Ch.spline(np.array([q - UP * 0.05, q + UP * 0.9, q + UP * 1.28 + d * 0.04, q + UP * 1.44 + d * 0.30, q + UP * 1.40 + d * 0.64, q + UP * 1.34 + d * 0.72]), 18), (0.022, 0.018, 0.012), 8, tint=FER)
    c0 = q + UP * 1.34 + d * 0.72
    h = chaudron(f, (c0[0], 0.60, c0[2]), 0.175, 0.215, 'laiton', (0.86, 0.72, 0.62), rng, (0.62, 0.50, 0.32))
    chaine(f, c0, h, 0.004, 0.050, 0.0060)
    # --- le tapis, les coussins, le goûter
    tapis(c, (0.30, 0, 1.55), 1.55, 0.98, rng, (0.80, 0.50, 0.44), 74)
    for x, z, a, ton in ((0.02, 2.05, 20, (0.74, 0.44, 0.40)), (0.10, 1.08, -14, (0.52, 0.64, 0.66)), (0.62, 2.18, 48, (0.90, 0.80, 0.62))):
        o = Bag()
        coussin(o, (0, 0.045, 0), 0.44, 0.40, 0.145, ton, 'laine', ('dorure', D))
        c.merge(o, (x, 0, z), a)
    planche(c, 'chene', (0.24, 0.092, 1.38), (0.44, 0.092, 1.78), 0.30, 0.030, UP, BO, 0.006, rng)
    pain(c, (0.30, 0.095, 1.46), 0.24, 0.13, 0.10, 25, rng, 0.90)
    fromage(c, (0.42, 0.095, 1.70), 0.075, 0.055, 10, rng)
    cruche(c, (0.66, 0.05, 1.42), 0.075, 0.19, (0.44, 0.60, 0.66), 'glacis', True, 40, rng)
    for x, z in ((0.26, 1.66), (0.60, 1.66)):
        gobelet(c, (x, 0.06, z))
    # --- le coffre rouge, la caisse d'étoffes
    coffre(c, COFFRE, 2, rng)
    o = caisse(0.78, 0.50, 0.76, rng, 'chene', BO * 1.05, 3, 0.004, ferrure=('laiton', OR))
    signe(o, 2, 'balance', (0, 0.25, 0.384), Z, 0.26, tint=(0.56, 0.20, 0.17))
    for k, (x, y, ton) in enumerate(((-0.20, 0.625, R * 1.1), (0.04, 0.620, T * 1.1), (0.26, 0.612, (0.93, 0.80, 0.56)), (-0.08, 0.80, C), (0.15, 0.79, (0.52, 0.42, 0.56)))):
        rouleau_d_etoffe(o, (x, y, -0.36 + 0.02 * k), (x, y, 0.36 - 0.03 * k), 0.105, ton, rng)
    c.merge(o, CAISSE, 6)
    touffes(p, rng, ((3.75, 0.0, 4), (3.72, -1.9, 4), (3.70, -3.3, 4), (-3.80, 1.9, 4), (-3.78, 3.2, 4), (-3.7, -1.4, 3), (-2.4, -3.9, 4), (0.2, -3.95, 4), (3.3, 3.3, 3), (-1.2, 4.1, 3)), (4, 0, 5), (0.18, 0.34))


# --- 3. L'abri en côtes de baleine -----------------------------------------------------------------------------------------------

COTE = np.array(((1.06, -0.12), (1.10, 0.30), (1.04, 0.78), (0.86, 1.22), (0.56, 1.60), (0.20, 1.87), (-0.05, 1.96)))     # une côte : (écart au faîte, hauteur)


class Voute:
    """Ce que les côtes laissent libre dessous : la demi-largeur à chaque hauteur."""
    bas, haut = 0.03, 1.86

    def __call__(self, y):
        return float(np.interp(y, COTE[:, 1], COTE[:, 0])) * 0.96


def baleinier(e):
    rng = e.rng
    s, t, m, f, c, p = parties(e)
    BF, BLEU, VOILE, TE = np.array((0.95, 0.96, 0.95)), np.array((0.62, 0.68, 0.73)), np.array((0.94, 0.93, 0.87)), np.array((0.50, 0.68, 0.70))
    OSS = np.array((1.0, 0.985, 0.93))
    terre_battue(s, 1.5, 1.35, 1.7, 1.6, rng, (0.86, 0.90, 0.92), 0.018)
    # --- la tente : cinq paires de côtes, des peaux et des voiles lacées entre elles, l'échine sur le faîte
    b, l = Bag(), 1.42
    q = Ch.spline(np.column_stack([COTE, 0 * COTE[:, 0]]), 22)
    zs = np.linspace(-l, l, 5)
    for i, z in enumerate(zs):
        for sx in (-1, 1):
            r_ = np.interp(np.linspace(0, 1, 22), (0, 0.15, 0.6, 1), (0.066, 0.058, 0.046, 0.024))
            os_courbe(b, q * (sx, 1, 1) + (0, 0.02 * sx, z + rng.uniform(-0.02, 0.02)), r_, rng, 0.70, 9, 22, Z, OSS)
    tons = (((BLEU, 'basane'), (VOILE, 'toile'), (TE, 'toile'), (BLEU * 0.94, 'basane')), ((TE, 'toile'), (BLEU, 'basane'), (VOILE, 'toile'), (BLEU, 'basane')))
    w = np.linspace(0, 1, 13)
    for sx in (-1, 1):
        for i in range(4):
            u, v = np.meshgrid(np.linspace(0, 1, 9), w, indexing='ij')
            k = (np.interp(v * (len(q) - 1.8) + 0.8, np.arange(len(q)), q[:, 0]), np.interp(v * (len(q) - 1.8) + 0.8, np.arange(len(q)), q[:, 1]))
            creux = 0.050 * np.sin(np.pi * u) * np.sin(np.pi * np.clip(v * 1.05, 0, 1))
            n_ = np.gradient(np.stack(k, -1), axis=1)
            n_ = unit(np.stack([n_[..., 1], -n_[..., 0]], -1))
            x, y = k[0] - n_[..., 0] * (creux + 0.004), k[1] - n_[..., 1] * (creux + 0.004)
            P = np.stack([sx * x, np.maximum(y, 0.0), zs[i] + (zs[i + 1] - zs[i]) * u], -1)
            ton, mat = tons[(sx + 1) // 2][i]
            toile(b, P if sx < 0 else P[::-1], mat, ton)
            for j in range(1, 12):                                                          # le laçage, d'un œillet à l'autre autour de la côte
                for a, sg in ((P[0, j], 1), (P[-1, j], -1)):
                    cord(b, [a + Z * sg * 0.045 + n_[0, j][0] * sx * X * 0.012 + UP * n_[0, j][1] * 0.012, a + X * sx * n_[0, j][0] * 0.055 + UP * n_[0, j][1] * 0.055 - Z * sg * 0.01, a - Z * sg * 0.045 + UP * 0.05 + X * sx * 0.012], 0.0065, 4, 0.92)
    for i, z in enumerate(np.linspace(-l - 0.05, l + 0.02, 11)):
        vertebre(b, (0, 1.985, z), Z, 0.52, rng, OSS, 0.55 + 0.35 * math.sin(math.pi * (i + 1.5) / 13), 0.0)
    v = Voute()
    rideau_d_arche(b, v, l - 0.06, 'toile', TE, rng, ((TE, VOILE), 5), None, 0.60, 0.50, 4, 0.030)
    silhouette(b, 'toile', [(-v(y), y) for y in np.linspace(0.02, 1.9, 12)][::-1] + [(v(y), y) for y in np.linspace(0.02, 1.9, 12)], (0, 0, -l + 0.03), X, UP, 1.0, 0.014, VOILE * 0.95)
    quad(b, 'laine', (-0.98, 0.045, l - 0.1), (0.98, 0.045, l - 0.1), (0.98, 0.045, -l + 0.1), (-0.98, 0.045, -l + 0.1), (0.40, 0.42, 0.44))
    coussin(b, (0.38, 0.05, 0.62), 0.66, 1.45, 0.150, (0.46, 0.60, 0.68), 'laine', 'corde')
    coussin(b, (0.38, 0.17, 1.02), 0.50, 0.32, 0.120, (0.93, 0.92, 0.88), 'laine')
    b.merge(lampe(3, 1.35, rng), (-0.05, 1.86, l - 0.38))
    for sx in (-1, 1):                                                                      # la mâchoire, dressée en ogive à l'entrée
        g = Ch.spline(np.array([(sx * 1.17, -0.10, l + 0.13), (sx * 1.22, 0.55, l + 0.15), (sx * 1.02, 1.25, l + 0.16), (sx * 0.52, 1.93, l + 0.15), (-sx * 0.10, 2.42, l + 0.13 + 0.05 * sx), (-sx * 0.36, 2.60, l + 0.13 + 0.05 * sx)]), 26)
        os_courbe(b, g, np.interp(np.linspace(0, 1, 26), (0, 0.12, 0.55, 1), (0.125, 0.105, 0.080, 0.030)), rng, 0.68, 11, 26, Z, OSS)
    ligature(b, (0, 2.33, l + 0.13), unit((0.3, 1, 0)), 0.075, 0.15, 0.013, 0.92)
    for x, y, k in ((-0.50, 1.66, 0.9), (0.46, 1.70, 0.8)):
        coquille(b, (x * 1.32, y * 0.93, l + 0.25), Z, 0.075 * k, None, (0.95, 0.86, 0.80), True)
    t.merge(b, TENTE, 90)
    # --- le muret de droite : bois flotté entre des côtes, un filet et ses flotteurs
    for z in (0.34, -0.62, -1.55, -2.48, -3.36):
        os_courbe(m, Ch.spline(np.array([(3.52, -0.12, z), (3.60, 0.42, z), (3.55, 0.88, z), (3.40, 1.20, z)]), 12), (0.062, 0.054, 0.044, 0.022), rng, 0.72, 9, 12, Z, OSS)
    for r_, (y, k) in enumerate(((0.11, 0.115), (0.33, 0.108), (0.54, 0.100), (0.74, 0.094), (0.92, 0.082))):
        z0 = 0.44 + rng.uniform(-0.10, 0.10)
        mid = -1.45 + rng.uniform(-0.5, 0.5)
        bois_flotte(m, (3.44, y, z0), (3.43, y + rng.uniform(-0.02, 0.02), mid), k, rng, BF, 0.012, 1)
        bois_flotte(m, (3.45, y, -3.46 + rng.uniform(-0.08, 0.1)), (3.44, y + rng.uniform(-0.02, 0.02), mid + 0.12), k, rng, BF * (0.94, 0.96, 0.98), 0.012, 1)
    U, V_ = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 11), indexing='ij')
    P = np.stack([3.60 + 0.03 * np.sin(6 * U + 5 * V_) + 0.02, 1.06 - 0.10 * np.sin(np.pi * U * 3) ** 2 - 0.86 * V_, 0.10 - 2.35 * U], -1)
    filet_jete(m, P, (0.50, 0.68, 0.68), 0.92, (), rng)
    for i, u in enumerate(np.linspace(0.03, 0.97, 7)):
        bouee(m, (3.64, 0.93 - 0.05 * (i % 2), 0.10 - 2.35 * u), 0.062, 0.15, ((0.80, 0.46, 0.40), (0.96, 0.95, 0.91)) if i % 2 else ((0.46, 0.64, 0.68), (0.96, 0.95, 0.91)))
    etoile(m, (3.60, 0.62, -2.95), 0.13, 20, X, (0.86, 0.50, 0.34))
    for z, k in ((-0.35, 0), (-0.52, 1)):
        aviron(m, (3.16 - 0.04 * k, 0.0, z), (3.36, 2.05, z - 0.10 - 0.05 * k), rng, pale=(0.42, 0.60, 0.66))
    # --- le muret de gauche : le séchoir à poissons, une natte derrière
    for z in (1.66, 2.50, 3.34):
        bois_flotte(m, (-3.46, -0.05, z), (-3.44, 1.16, z), 0.050, rng, BF, 0.02, 0)
    for y in (0.62, 1.08):
        bois_flotte(m, (-3.40, y, 1.55), (-3.40, y, 3.45), 0.030, rng, BF, 0.010, 0)
    nat = np.stack(np.meshgrid(np.linspace(1.66, 3.34, 11), np.linspace(1.04, 0.04, 7), indexing='ij'), -1)
    nat = np.stack([np.full(nat.shape[:2], -3.50) + 0.012 * np.sin(nat[..., 0] * 9), nat[..., 1], nat[..., 0]], -1)
    toile(m, nat, 'osier', (0.84, 0.86, 0.84))
    toile(m, nat[::-1] + X * 0.006, 'osier', (0.84, 0.86, 0.84))
    for y in (0.62, 1.08):
        for z in np.arange(1.80, 3.30, 0.205):
            h = rng.uniform(0.30, 0.36)
            poisson(m, (-3.355, y - 0.045 - h * 0.45, z + rng.normal(0, 0.012)), -UP, Z, h, tints(rng, ((0.86, 0.90, 0.92), (1.0, 0.90, 0.78))[int(z * 10) % 2], 0.06), rng=rng)
            cord(m, [(-3.355, y - 0.055, z), (-3.385, y + 0.035, z), (-3.42, y - 0.02, z)], 0.006, 4, 0.92)
    # --- le mât de bois flotté, la queue de baleine, la bannière
    M = np.array((3.44, 0, 0.60))
    bois_flotte(m, M - UP * 0.1, M + UP * 4.55 + (0.03, 0, 0.02), 0.072, rng, BF, 0.012, 3, n=12)
    sculpture(m, 'queue', 'os', M + UP * 4.42 + (0.03, 0, 0.02), Z, UP, 0.0, OSS, 3000, taille=6.6, creux=0.62)
    etendard(m, M + UP * 4.18 + LE_LONG * 0.05, LE_LONG, 0.95, 2.00, rng, (0.56, 0.68, 0.70), (3, 'baleine', (0.97, 0.96, 0.92), 0.84, 0.36), 'toile', 'aronde', bord=(0.011, 'corde', 0.95), bois=('bois', BF))
    P2 = np.array((3.46, 0, -3.52))
    bois_flotte(m, P2 - UP * 0.1, P2 + UP * 3.1, 0.055, rng, BF, 0.015, 2)
    for a, z_, mou in ((P2 + UP * 3.0, M + UP * 3.0, 0.30), (TENTE + (1.60, 2.50, 0.0), P2 + UP * 3.02, 0.16)):          # les flotteurs de verre, sur leur corde
        u = np.linspace(0, 1, 26)
        g = a + (z_ - a) * u[:, None] - UP * (4 * mou * u * (1 - u))[:, None]
        cord(m, g, 0.012, 5, 0.92)
        for k in (5, 12, 19):
            m.merge(lanterne(3, 1.55, rng, k == 12), g[k] - UP * 0.01)
        for k in (2, 8, 9, 15, 16, 22, 23):
            coquille(m, g[k] - UP * 0.07, unit(REGARD + UP * 0.1), 0.055, None, ((0.95, 0.86, 0.80), (0.86, 0.90, 0.92))[k % 2])
    # --- le feu de galets, le trépied de bois flotté, la marmite
    foyer(f, FEU_, rng, 'galet', (0.78, 0.80, 0.82), 0.44, 13, (0.88, 0.86, 0.82), (0.18, 0.24), 0.62)
    haut = FEU_ + UP * 1.62
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        d = np.array((math.sin(a), 0, math.cos(a)))
        bois_flotte(f, FEU_ + d * 0.62, haut - d * 0.10 + UP * 0.22, 0.036, rng, BF, 0.03, 1)
    ligature(f, haut, UP, 0.070, 0.12, 0.012, 0.92)
    h = chaudron(f, FEU_ + UP * 0.62, 0.185, 0.22, 'laiton', (0.86, 0.72, 0.62), rng, (0.62, 0.54, 0.38))
    cord(f, [haut, (haut + h) / 2 + (0.01, 0, 0), h], 0.012, 6, 0.95)
    for a in (150, 176, 202, 228):
        d = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        q0, q1 = FEU_ + d * 0.70, FEU_ + d * 0.40 + UP * 0.62
        tube(f, 'chene', [q0 - UP * 0.03, q1], (0.012, 0.007), 6, tint=(0.82, 0.72, 0.60), rng=rng)
        w_ = unit(q1 - q0)
        poisson(f, q0 + (q1 - q0) * 0.66, w_, unit(np.cross(w_, d)), 0.29, (1.0, 0.92, 0.76), rng=rng)
    # --- les nattes, les coussins, les crabes
    for x, z, a in ((0.25, 1.70, 80), (1.30, 0.10, 8)):
        o = Bag()
        g = np.stack(np.meshgrid(np.linspace(-0.62, 0.62, 9), np.linspace(-0.36, 0.36, 5), indexing='ij'), -1)
        nappe(o, 'osier', np.stack([g[..., 0], 0.050 + 0.006 * np.sin(g[..., 0] * 9), g[..., 1]], -1), g / 0.5, (0.86, 0.88, 0.86), np.broadcast_to(UP, g.shape[:2] + (3,)))
        coussin(o, (-0.30, 0.05, 0.02), 0.42, 0.40, 0.13, ((0.46, 0.60, 0.68), (0.93, 0.92, 0.88))[int(x > 1)], 'laine', 'corde')
        c.merge(o, (x, 0, z), a)
    block(c, 'roc', (2.62, 0.055, 1.98), (0.56, 0.12, 0.42), (0.80, 0.83, 0.86), turn(24), 0.04, 0.012, rng, 0.8)
    crabe(c, (2.55, 0.125, 1.95), 0.15, 40, (0.84, 0.58, 0.48))
    crabe(c, (2.76, 0.125, 2.05), 0.12, -70, (0.84, 0.58, 0.48))
    for k in range(6):
        boule(c, 'glacis', (2.62 + rng.normal(0, 0.10), 0.135, 1.84 + rng.normal(0, 0.03)), 0.036, (0.24, 0.30, 0.40), 7, 5, 0.6)
    # --- le coffre de grève, la caisse à nasses
    coffre(c, COFFRE, 3, rng)
    o = caisse(0.78, 0.52, 0.76, rng, 'bois', BF * 0.95, 3, 0.012)
    nasse(o, (0.0, 0.56, 0.05), 0.62, 0.17, rng, 82)
    bouee(o, (0.30, 0.64, 0.24), 0.080, 0.19)
    c.merge(o, CAISSE, -7)
    touffes(p, rng, ((3.85, 0.4, 5), (3.86, -1.4, 5), (3.84, -3.3, 5), (-3.80, 1.7, 5), (-3.78, 3.3, 5), (-3.7, -1.2, 4), (-2.1, -4.0, 5), (0.2, -3.95, 5), (3.3, 3.4, 4), (-1.2, 4.1, 4)), (6,), (0.30, 0.58), (0.92, 0.96, 0.84))


CHOIX = {'numero': 116, 'element': 'Le campement', 'boite': (8.0, 3.0, 8.0), 'choix': {
    1: {'titre': 'Le mur de boucliers', 'texte': "tente de peaux cousues à têtes de loup, boucliers peints sur leurs pieux, étendard au corbeau, cuissot à la broche", 'fait': boucliers},
    2: {'titre': 'Le chariot bâché', 'texte': "chariot peint et sa bâche rayée, paravent aux trois écus, mât au soleil, tapis et goûter près du feu", 'fait': voyageurs},
    3: {'titre': "L'abri en côtes de baleine", 'texte': "peaux et voiles lacées sur des côtes, mâchoire en ogive, séchoir à poissons, flotteurs de verre qui luisent la nuit", 'fait': baleinier}}}


def rangs(qui, **k):
    """qui : la personne du camp (sa sorte, son apparence) ; k : ce qui change pour toutes les vues."""
    vue_ = {'scene': 2, 'creux': [-3.9, 3.9, -3.9, 3.9], 'lentille': 28, 'look': [-0.22, 1.55, -0.30], **k}
    la = {'gens': [[qui[0], -0.95, 3.15, 70, 0, '', 0.0, {'breed': qui[1]}]]}
    return [(940, [{**vue_, **la, 'half': 4.40, 'cap': 33, 'plongee': 15, 'large': 1.22}, {**vue_, 'half': 4.05, 'cap': -36, 'plongee': 12, 'large': 1.04}]),
            (640, [{**vue_, 'look': [-1.35, 1.05, -2.40], 'half': 1.66, 'cap': 70, 'plongee': 8, 'large': 1.0, 'lentille': 42}, {**vue_, 'look': [1.55, 0.62, 1.40], 'half': 1.30, 'cap': 16, 'plongee': 13, 'large': 0.95},
                   {**vue_, **la, 'nuit': 1, 'half': 4.15, 'cap': 27, 'plongee': 14, 'large': 1.2, 'clarte': 1.5}])]


VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:outpost', 'cap': 34, 'plongee': 22}, 'groupe': [('r0_0', 1.0)], 'rangs': rangs(('patron', 0))}
CHOIX['choix'][2]['vues'] = {'rangs': rangs(('merchant', 2))}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(('pauper', 0), scene=3)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
