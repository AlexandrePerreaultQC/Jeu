"""133. Le convoi : le chariot du trésor, ses deux roues qui tournent, sa charge et son attelage, aux tailles de src/view/cart_view.gd.

Il se dessine ici le devant vers +x, puis orienter() le tourne vers -z, l'avant du jeu. Pièces : « caisse », « bache », « coffre », « charge »
(à ôter quand il est pillé), « roue_g » et « roue_d » (pivot : le milieu de la roue), « attelage ».
python e133_convoi.py <dossier> [choix] [brouillon]"""
import sys

from atelier_divers import *  # noqa: F401,F403

R, LARGE, VOIE, ESSIEU = 0.55, 0.115, 0.86, -0.20                                             # roues : rayon, largeur, écart à l'axe ; place de l'essieu
PLAN, RIVE, HAYON = 0.770, 1.150, 1.000                                                        # dessus du plancher, haut des ridelles, haut du hayon (le coffre se voit)
LONG, FLANC = 1.130, 0.730                                                                     # demi-longueur et demi-largeur de la caisse, au dehors
COFFRE = np.array((-0.45, PLAN, 0.0))                                                          # le coffre : 1,0 x 0,6 x 0,7 m, tourné vers l'arrière
PALONNIER, JOUG, BOUT = 1.35, 3.35, 3.50                                                       # l'attelage, d'arrière en avant
CHEVAUX, TRAIT = 0.55, 0.30                                                                    # écart d'un cheval à l'axe, d'un trait à son cheval


# --- Ce que les trois chariots ont en commun ----------------------------------------------------------------------------

def plateau(b, rng, mat, tint, fer, planches=8):
    """Longerons, traverses, plancher, essieu et sa sellette."""
    t = teinte(tint)
    for s in (-1, 1):
        poutre(b, mat, (-1.085, 0.676, s * 0.46), (1.085, 0.676, s * 0.46), 0.085, 0.092, Y, tints(rng, t * 0.82, 0.05), 0.010, rng, bouts=1)
        for w in (-1, 1):                                                                       # l'essieu serré sous le longeron
            bande(b, fer[0], [(ESSIEU + w * 0.066, 0.490, s * 0.46), (ESSIEU + w * 0.066, 0.725, s * 0.46)], (w, 0, 0), 0.040, 0.007, fer[1])
        tournage(b, fer[0], [(0.044, 0.70), (0.040, 0.74), (0.038, 0.99)], (ESSIEU, R, 0), (0, 0, s), 10, teinte(fer[1]) * 0.9)
    for x in (-0.98, -0.52, 0.25, 0.72):
        poutre(b, mat, (x, 0.692, -0.66), (x, 0.692, 0.66), 0.080, 0.058, Y, tints(rng, t * 0.76, 0.05), 0.008, rng, bouts=1)
    cloison(b, mat, (-1.09, PLAN, 0.668), X, -Z, 2.18, 1.336, planches, 0.045, t * 0.86, rng, 0.004, sans=('dessous',))
    poutre(b, mat, (ESSIEU, R, -0.735), (ESSIEU, R, 0.735), 0.105, 0.112, Y, t * 0.78, 0.014, rng, bouts=None)
    poutre(b, mat, (ESSIEU, 0.618, -0.56), (ESSIEU, 0.618, 0.56), 0.150, 0.030, Y, t * 0.70, 0.006, rng, bouts=None)


def attelage(a, fam, rng):
    """Timon, fourche, palonnier, joug et quatre traits, aux mêmes places qu'aujourd'hui ; les chevaux du jeu s'y mettent."""
    mat, bois = {1: ('chene', np.asarray(FUME) * 0.92), 2: ('chene', np.asarray(MIEL) * 0.95), 3: ('bois', np.asarray(DERIVE) * 0.92)}[fam]
    fer = {1: ('forge', FER), 2: ('laiton', OR), 3: ('laiton', BRONZE)}[fam]
    y = 0.82
    fin = {1: 3.36, 2: 3.37, 3: 3.32}[fam]
    corps = np.array([(1.10, y, 0), (1.8, y, 0), (2.6, y, 0), (fin, y, 0)])
    poutre(a, mat, spline(corps, 9), None, 0.100, 0.100, Y, bois, 0.018, rng, 0.8, bouts=None, scale=[(1, 1), (1, 1), (0.92, 0.92), (0.74, 0.74)])
    for s in (-1, 1):                                                                           # la fourche : deux bras courbes sous le plancher
        bras = [(-0.12, 0.580, s * 0.27), (0.50, 0.578, s * 0.235), (1.00, 0.600, s * 0.155), (1.24, 0.715, s * 0.092), (1.56, 0.812, s * 0.074)]
        poutre(a, mat, spline(bras, 13), None, 0.062, 0.076, Y, tints(rng, bois * 0.92, 0.05), 0.010, rng, 0.6, bouts=None, scale=[(1.1, 1.1), (1, 1), (1, 1), (0.8, 0.86), (0.46, 0.60)])
    frette(a, fer[0], (1.475, y, 0), X, (0.092, 0.056), 0.045, 0.007, fer[1], 0.010)
    frette(a, fer[0], (1.225, y - 0.040, 0), X, (0.122, 0.092), 0.040, 0.007, fer[1], 0.010)

    # le palonnier : fuselé, ferré aux bouts, un piton pour chaque trait
    poutre(a, mat, [(PALONNIER, y, q) for q in (-0.75, -0.42, 0, 0.42, 0.75)], None, 0.100, 0.090, Y, tints(rng, bois * 1.02, 0.03), 0.014, rng, 0.8, bouts=None, scale=[(0.66, 0.70), (0.92, 0.92), (1, 1), (0.92, 0.92), (0.66, 0.70)])
    tournage(a, fer[0], [(0.050, 0.0), (0.052, 0.006), (0.030, 0.012), (0.024, 0.030), (0.014, 0.040), (0, 0.042)], (PALONNIER, y + 0.049, 0), Y, 12, fer[1])
    for s in (-1, 1):
        frette(a, fer[0], (PALONNIER, y, s * 0.715), Z, (0.036, 0.034), 0.070, 0.005, fer[1])
        frette(a, fer[0], (PALONNIER, y, s * 0.10), Z, (0.050, 0.045), 0.030, 0.006, fer[1])
        crochet = spline([(PALONNIER, y, s * 0.745), (PALONNIER, y + 0.004, s * 0.800), (PALONNIER, y + 0.045, s * 0.845), (PALONNIER, y + 0.092, s * 0.850)], 8)
        tube(a, fer[0], crochet, (0.013, 0.012, 0.010, 0.009), 6, tint=fer[1])
        tube(a, fer[0], [(PALONNIER, y + 0.035, s * 0.25), (PALONNIER, y + 0.088, s * 0.25)], 0.011, 6, tint=fer[1])
        for q in (0.25, 0.85):
            anneau(a, fer[0], (PALONNIER + 0.012, y + 0.100, s * q), Z, 0.021, 0.0065, np.clip(teinte(fer[1]) * 1.15, 0, 1), 12, 5)

    # le joug, tenu au-dessus du timon
    if fam == 3:
        t = np.linspace(-1, 1, 25)
        os_ = np.stack([JOUG - 0.030 * t ** 2, 1.050 - 0.020 * t ** 2 + 0.012 * np.cos(3 * np.pi * t), 0.70 * t], 1)
        ton = np.asarray(IVOIRE) * (0.90 - 0.22 * np.abs(t)[:, None] ** 2.5) * (1, 0.985, 0.955)
        tube(a, 'os', os_, (0.024, 0.031, 0.038, 0.040, 0.046, 0.040, 0.038, 0.031, 0.024), 10, flat=0.80, up=Y, tint=ton, rng=rng, bump=0.09, seed=4)
        for q, g in ((0.44, 0.045), (0.62, 0.035)):
            for w in (-1, 1):
                ligature(a, (JOUG - 0.030 * (q / 0.7) ** 2, 1.050 - 0.020 * (q / 0.7) ** 2 + 0.012 * math.cos(3 * math.pi * q / 0.7), w * q), Z, 0.033 if q < 0.5 else 0.027, g, 0.0062, 0.86)
    else:
        poutre(a, mat, [(JOUG, 1.05, q) for q in (-0.70, -0.35, 0, 0.35, 0.70)], None, 0.090, 0.070, Y, tints(rng, bois * 0.95, 0.03), 0.014, rng, 0.8, bouts=1, scale=[(0.72, 0.74), (0.92, 0.9), (1, 1), (0.92, 0.9), (0.72, 0.74)])
        for s in (-1, 1):
            frise(a, fam, 'entailles' if fam == 1 else 'losanges', (JOUG + s * 0.0455, 1.05, s * 0.24), (JOUG + s * 0.0455, 1.05, -s * 0.24), (s, 0, 0), 0.052, GRAVE[fam])
    for s in (-1, 1):
        frette(a, fer[0], (JOUG, 1.05, s * 0.285), Z, (0.047, 0.037), 0.034, 0.006, fer[1], 0.007)

    # les traits : du palonnier à l'épaule du cheval, un peu écartés de son flanc
    x = np.array((PALONNIER + 0.03, 1.70, 2.10, 2.55, 2.90, 3.25))
    for c in (-1, 1):
        for s in (-1, 1):
            z = c * CHEVAUX + s * (TRAIT + np.array((0, 0.004, 0.018, 0.030, 0.026, 0.0)))
            ligne = np.stack([x, np.array((0.92, 0.915, 0.918, 0.920, 0.920, 0.92)), z], 1)
            if fam == 1:                                                                       # une chaîne, puis une courroie noire cloutée
                p = spline(ligne, 25)
                chaine_le_long(a, p[:7], 0.074, 0.0080, 'forge', FER, 4, 9, 0.80)
                sangle(a, p[6:], (0, 0, s), 0.040, 0.010, np.asarray(CUIR_NOIR) * 1.25)
                rivets(a, [q + (0, 0, s * 0.005) for q in p[8:24:2]], (0, 0, s), 0.0085)
            elif fam == 2:
                p = spline(ligne, 25)
                sangle(a, p, (0, 0, s), 0.044, 0.010, np.asarray(CUIR_ROUGE) * 1.10)
                rivets(a, [q + (0, 0, s * 0.005) for q in p[2:24:2]], (0, 0, s), 0.0100, mat='laiton', tint=OR)
            else:
                cord(a, spline(ligne, 15), 0.0150, 6, (0.80, 0.80, 0.78))
                for q in (1.62, 3.12):
                    at = np.array([np.interp(q, x, ligne[:, k]) for k in range(3)])
                    ligature(a, at, X, 0.0165, 0.050, 0.0050, 0.80)
            anneau(a, fer[0], (3.262, 0.92, z[-1]), Z, 0.024, 0.0070, fer[1], 12, 5)

    if fam == 1:                                                                                # le timon finit en tête de loup, une chaîne tient le joug
        sculpture(a, 'loup', 'chene', (fin - 0.012, y + 0.004, 0), X, Y, 0.152, np.asarray(NOIR) * 1.25, 1500, creux=0.45)
        frette(a, 'forge', (fin - 0.045, y, 0), X, 0.039, 0.036, 0.007, FER, 0.008)
        for q in (1.72, 2.02, 2.32, 2.62, 2.92):
            frette(a, 'forge', (q, y, 0), X, float(np.interp(q, (1.1, 1.8, 2.6, fin), (0.05, 0.05, 0.046, 0.037))) + 0.0005, 0.026, 0.005, FER, 0.0075)
        for s in (-1, 1):
            chaine_le_long(a, [(3.20, y + 0.044, s * 0.030), (3.27, 0.95, s * 0.075), (JOUG - 0.01, 1.03, s * 0.095)], 0.046, 0.0062)
        anneau(a, 'forge', (3.20, y + 0.046, 0), X, 0.034, 0.0085, FER, 12, 5, (-100, 100))
    elif fam == 2:                                                                              # un ruban rouge tourne autour du timon ; une pomme dorée, des grelots
        t = np.linspace(0, 1, 97)
        q = 1.72 + (3.10 - 1.72) * t
        demi = np.interp(q, (1.1, 1.8, 2.6, fin), (0.05, 0.05, 0.046, 0.037))
        w = t * TAU * 6
        carre = 1 / np.maximum(np.maximum(np.abs(np.sin(w)), np.abs(np.cos(w))), 0.74)
        d = np.stack([0 * t, np.cos(w), np.sin(w)], 1)
        ruban = np.stack([q, y + d[:, 1] * demi * carre, d[:, 2] * demi * carre], 1)
        bande(a, 'basane', ruban, d, 0.040, 0.004, np.asarray(CUIR_ROUGE) * 1.35, caps=False)
        for q in (1.68, 3.14):
            frette(a, 'laiton', (q, y, 0), X, float(np.interp(q, (1.1, 1.8, 2.6, fin), (0.05, 0.05, 0.046, 0.037))) + 0.001, 0.040, 0.006, OR, 0.008)
        tournage(a, 'laiton', np.array([(0.040, 0.0), (0.050, 0.010), (0.048, 0.022), (0.026, 0.030), (0.024, 0.038), (0.043, 0.060), (0.046, 0.080), (0.034, 0.102), (0.014, 0.114), (0.013, 0.122), (0, 0.128)]), (fin, y, 0), X, 14, OR)
        for s in (-1, 1):
            sangle(a, spline([(3.24, y + 0.040, s * 0.028), (3.28, 0.95, s * 0.075), (JOUG, 1.090, s * 0.090), (JOUG + 0.050, 1.05, s * 0.090), (JOUG - 0.02, 1.010, s * 0.080), (3.27, 0.90, s * 0.045)], 14), (0.3, 0, s), 0.030, 0.008, np.asarray(CUIR_ROUGE) * 1.15)
        for q in (-0.20, -0.10, 0.0, 0.10, 0.20):
            tube(a, 'laiton', [(JOUG, 1.086, q), (JOUG, 1.112, q)], 0.0045, 5, tint=OR)
            boule(a, 'laiton', (JOUG, 1.130 + 0.010 * (q == 0), q), 0.022 + 0.007 * (q == 0), OR, 10, 7)
    else:                                                                                       # la mâchoire d'une baleine pour joug, une dent torse au bout
        for q, large in ((1.66, 0.09), (2.25, 0.06), (2.85, 0.06), (3.22, 0.09)):
            demi = float(np.interp(q, (1.1, 1.8, 2.6, fin), (0.05, 0.05, 0.046, 0.037)))
            ligature(a, (q, y, 0), X, demi, large, 0.0095, 0.92, (demi, demi))
        torse(a, 'ivoire', [(fin - 0.02, y, 0), (fin + 0.07, y + 0.002, 0), (BOUT, y + 0.022, 0)], (0.036, 0.024, 0.003), 2.0, 3, 0.26, np.array([(0.82, 0.74, 0.60), (0.96, 0.93, 0.87), (1, 1, 0.98)]), 18)
        for k in range(5):                                                                      # le joug lié au timon
            w = np.linspace(0, TAU, 15)
            cord(a, np.stack([JOUG - 0.030 + 0.018 * (k - 2) + 0.052 * np.cos(w) * 0.9, 0.935 + 0.165 * np.sin(w), 0.046 * np.sign(np.cos(w)) * np.abs(np.cos(w)) ** 0.5 + 0.010 * (k - 2)], 1), 0.0088, 5, 0.92 - 0.04 * (k % 2))
    return a


def posee(e, bag_d):
    """Les deux roues : celle de droite est faite le dehors vers +z ; l'autre lui tourne le dos."""
    for nom, s in (('roue_d', 1), ('roue_g', -1)):
        e.partie(nom).merge(bag_d, (ESSIEU, R, s * VOIE), yaw=0 if s > 0 else 180, roll=9 * s)
        e.pivot(nom, (ESSIEU, R, s * VOIE))


def corps_de_coffre(k, mat, tint, rng, haut=0.40, l=1.0, p=0.70, rangs=3, epais=0.022, jeu=0.004):
    """Quatre murs de planches, l'avant vers +z, posés sur y = 0."""
    for s in (-1, 1):
        for u, n, long, prof in ((X * s, Z * s, l, p), (-Z * s, X * s, p, l)):
            cloison(k, mat, -u * (long / 2 - 0.014) + n * (prof / 2 - 0.014) + Y * 0.022, u, Y, long - 0.028, haut - 0.022, rangs, epais, tint, rng, jeu)


def bombe(l=1.0, p=0.70, haut=0.40, dessus=0.60, n=11, plein=0.72):
    """Le profil d'un couvercle bombé : ses points (z, y) et leurs normales, de l'avant (+z) vers l'arrière."""
    a = np.linspace(0, np.pi, n)
    z = p / 2 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** plein
    y = haut + (dessus - haut) * np.sin(a) ** 0.92
    q = np.stack([z, y], 1)
    d = np.gradient(q, axis=0)
    m = np.stack([d[:, 1], -d[:, 0]], 1)
    m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    m[0], m[-1] = (1, 0), (-1, 0)
    return q, m


def sac_scelle(r, h, rng, tint, cire=None, ouvert=None, mat='lisse'):
    s_ = sac(r, h, rng, tint=tint, **({'ouvert': ouvert} if ouvert else {}))
    if cire is not None:
        rivet(s_, (0, r * 2.19, r * 0.32), (0, 0.1, 1), 0.030, mat, cire, 0.35, 10)
    return s_


def nappe_lue(P):
    """La hauteur d'une nappe de drape() en tout point (x, z)."""
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((P[:, 0, 0], P[len(P) // 2, ::-1, 2]), P[:, ::-1, 1])
    x0, x1, z0, z1 = P[0, 0, 0], P[-1, 0, 0], P[len(P) // 2, -1, 2], P[len(P) // 2, 0, 2]
    return lambda x, z: f(np.stack([np.clip(x, x0, x1), np.clip(z, z0, z1)], -1))


def fleche(b, talon, sens, long, rng, tint=(0.80, 0.80, 0.82), plumes=(0.62, 0.60, 0.60), fer=0.62):
    """Une flèche : le talon en « talon », trois plumes, une pointe de fer."""
    talon, d = np.asarray(talon, float), unit(sens)
    tube(b, 'chene', [talon, talon + d * long], 0.0055, 5, tint=tint, caps=False)
    u = unit(np.cross(d, X if abs(d[0]) < 0.8 else Y))
    w = np.cross(d, u)
    tour_ = rng.uniform(0, TAU)
    for k in range(3):
        o = math.cos(tour_ + k * TAU / 3) * u + math.sin(tour_ + k * TAU / 3) * w
        q = [talon + d * 0.026 + o * 0.005, talon + d * 0.180 + o * 0.005, talon + d * 0.140 + o * 0.027, talon + d * 0.014 + o * 0.031]
        quad(b, 'toile', *q, np.asarray(plumes) * rng.uniform(0.85, 1.1))
    fer_de_lance(b, talon + d * (long - 0.01), d, 0.060, 0.018, u, fer, 'fer', False)
    return b


def fagot_de_fleches(b, at, sens, rng, n=12, long=0.72, plumes=(0.86, 0.83, 0.78), lien=CUIR_NOIR):
    """Un fagot de flèches serré par deux courroies ; at : le milieu."""
    at, d = np.asarray(at, float), unit(sens)
    u = unit(np.cross(d, Y if abs(d[1]) < 0.9 else X))
    w = np.cross(d, u)
    for k in range(n):
        q = 0.0135 * math.sqrt(k + 0.6)
        a = k * 2.39996
        o = (math.cos(a) * u + math.sin(a) * w) * q
        fleche(b, at - d * long / 2 + o + d * rng.uniform(-0.02, 0.02) + o * 0.35, d - o * 0.10, long, rng, plumes=plumes)
    a = np.linspace(0, TAU, 13)
    r = 0.0135 * math.sqrt(n + 0.6) + 0.007
    for q in (-0.10, 0.14):
        p = np.stack([math.cos(x) * u + math.sin(x) * w for x in a]) * r
        bande(b, 'basane', at + d * q + p, unit(p), 0.030, 0.005, np.asarray(lien) * 1.4, caps=False)
    return b


# --- 133.1 ----------------------------------------------------------------------------------------------------------

def coffre_ferre(rng):
    """Un coffre-fort de chêne noir, bardé de fer, trois cadenas."""
    k = Bag()
    l, p, h = 1.0, 0.70, 0.405
    bois = np.asarray(FUME) * 0.80
    corps_de_coffre(k, 'chene', bois, rng, h)
    q, m = bombe(l, p, h, 0.592)
    for i in range(len(q) - 1):                                                                 # le couvercle : des douelles
        c, n = (q[i] + q[i + 1]) / 2, unit(m[i] + m[i + 1])
        planche(k, 'chene', (-l / 2 + 0.014, c[1] - n[1] * 0.012, c[0] - n[0] * 0.012), (l / 2 - 0.014, c[1] - n[1] * 0.012, c[0] - n[0] * 0.012), np.linalg.norm(q[i + 1] - q[i]) + 0.002, 0.020, (0, n[1], n[0]), tints(rng, bois * 1.05, 0.10), 0.004, rng)
    for s in (-1, 1):                                                                           # les joues du couvercle
        v = np.vstack([np.stack([np.full(len(q), s * (l / 2 - 0.016)), q[:, 1] - 0.010, q[:, 0] * 0.97], 1), [(s * (l / 2 - 0.016), h, 0)]])
        f = [(i, i + 1, len(q)) if s > 0 else (i + 1, i, len(q)) for i in range(len(q) - 1)]
        k.add('chene', v, [t[::-1] for t in f], v[:, (2, 1)] / 0.6, bois * 0.9)
        k.add('chene', v, f, v[:, (2, 1)] / 0.6, bois * 0.9)
    acier = np.asarray(FER) * 0.92
    for x in (-0.462, -0.160, 0.160, 0.462):                                                    # quatre bandes montent, passent dessus et redescendent
        big = abs(x) > 0.4
        pts = np.vstack([[(x, 0.0, p / 2 - 0.013)], np.stack([np.full(len(q), x), q[:, 1] + m[:, 1] * 0.001, q[:, 0] + m[:, 0] * 0.001], 1), [(x, 0.0, -p / 2 + 0.013)]])
        nn = np.vstack([[(0, 0, 1)], np.stack([0 * m[:, 0], m[:, 1], m[:, 0]], 1), [(0, 0, -1)]])
        bande(k, 'forge', pts, nn, 0.076 if big else 0.058, 0.008, acier)
        for y in (0.055, 0.150, 0.245, 0.340):
            for s in (-1, 1):
                rivet(k, (x, y, s * (p / 2 - 0.005)), (0, 0, s), 0.0115)
        for i in range(2, len(q) - 2, 2):
            rivet(k, (x, q[i, 1] + m[i, 1] * 0.009, q[i, 0] + m[i, 0] * 0.009), (0, m[i, 1], m[i, 0]), 0.0115)
    for s in (-1, 1):
        for w in (-0.175, 0.0, 0.175):                                                          # les joues : trois bandes, leurs clous
            bande(k, 'forge', [(s * (l / 2 - 0.013), 0.0, w), (s * (l / 2 - 0.013), 0.395, w)], (s, 0, 0), 0.050, 0.007, acier)
            rivets(k, [(s * (l / 2 - 0.006), y, w) for y in (0.06, 0.20, 0.34)], (s, 0, 0), 0.010)
        for y, g in ((0.026, 0.050), (0.378, 0.046)):                                           # deux ceintures
            bande(k, 'forge', [(-l / 2 + 0.008, y, s * (p / 2 - 0.011)), (l / 2 - 0.008, y, s * (p / 2 - 0.011))], (0, 0, s), g, 0.009, acier * 1.06)
            bande(k, 'forge', [(s * (l / 2 - 0.011), y, -p / 2 + 0.008), (s * (l / 2 - 0.011), y, p / 2 - 0.008)], (s, 0, 0), g, 0.009, acier * 1.06)
        poignee(k, (s * (l / 2 - 0.005), 0.265, 0), (s, 0, 0), 0.055)
    # trois moraillons et leurs cadenas, une plaque au corbeau
    bande(k, 'forge', [(-0.110, 0.225, p / 2 - 0.012), (0.110, 0.225, p / 2 - 0.012)], Z, 0.200, 0.010, acier * 0.85)
    signe(k, 1, 'noeud', (0, 0.195, p / 2 - 0.001), Z, 0.130, tint=(0.86, 0.86, 0.84))
    for x, g in ((0.0, 1.25), (-0.318, 1.0), (0.318, 1.0)):
        i = 2
        pts = [(x, q[i, 1] + 0.004, q[i, 0] + 0.010), (x, h + 0.02, p / 2 + 0.004), (x, h - 0.055 * g, p / 2 + 0.004)]
        bande(k, 'forge', pts, [(0, 0.7, 0.7), (0, 0.1, 1), (0, 0, 1)], 0.052 * g, 0.009, acier * 1.15)
        rivet(k, np.asarray(pts[0]) + (0, 0.002, 0.008), (0, 0.7, 0.7), 0.010)
        y = h - 0.050 * g
        anneau(k, 'forge', (x, y - 0.010 * g, p / 2 + 0.020), X, 0.020 * g, 0.0065 * g, np.clip(acier * 1.4, 0, 1), 12, 5)
        block(k, 'forge', (x, y - 0.066 * g, p / 2 + 0.022), (0.074 * g, 0.076 * g, 0.032 * g), acier * 1.25, chamfer=0.010, soft=0.3)
        tube(k, 'forge', [(x + 0.024 * g * c, y - 0.030 * g + 0.030 * g * max(0.0, s_), p / 2 + 0.022) for c, s_ in ((-1, 0), (-0.9, 0.5), (-0.5, 0.92), (0, 1), (0.5, 0.92), (0.9, 0.5), (1, 0))], 0.0065 * g, 6, tint=np.clip(acier * 1.5, 0, 1))
        tournage(k, 'lisse', [(0.0095 * g, 0.0), (0.0, 0.001)], (x, y - 0.062 * g, p / 2 + 0.0385 * g + 0.001 * (g > 1)), Z, 8, (0.05, 0.05, 0.06))
    return k


def ferre(e):
    b, rng = e.partie('caisse'), e.rng
    bois = np.asarray(FUME) * 0.90
    plateau(b, rng, 'chene', bois, ('forge', FER))
    y0, epais = 0.700, 0.046
    # les ridelles : trois fortes planches, celle du haut sculptée de corbeaux, celle du milieu d'un entrelacs
    for s in (-1, 1):
        u, n = X * s, Z * s
        a = -u * (LONG - 0.035) + n * FLANC
        for i, (y, h, part) in enumerate(((y0 + 0.066, 0.130, None), (y0 + 0.200, 0.134, 'tresse'), (y0 + 0.336, 0.134, 'corbeaux'))):
            o = a + Y * y + n * rng.uniform(-0.001, 0.0015)
            planche(b, 'chene', o, o + u * (LONG * 2 - 0.07), h, epais, n, tints(rng, bois, 0.07), 0.006, rng, bouts=1)
            if part:
                frise(b, 1, part, o + u * 0.05, o + u * (LONG * 2 - 0.12), n, 0.120, np.asarray(GRAVE[1]) * (0.98 if i == 1 else 0.86), retrait=0.0015)
        rail = n * (FLANC - 0.020)
        poutre(b, 'chene', -u * (LONG - 0.04) + rail + Y * 1.131, u * (LONG - 0.04) + rail + Y * 1.131, 0.080, 0.040, Y, bois * 1.06, 0.010, rng, 0.9)
        for x in (-0.86, 0.40, 1.00):                                                          # bandes de fer, clouées à travers les trois planches
            pts = [(x, 1.156, s * (FLANC - 0.062)), (x, 1.156, s * (FLANC + 0.012)), (x, 1.130, s * (FLANC + 0.021)), (x, 1.105, s * (FLANC + 0.003)), (x, 0.690, s * (FLANC + 0.003))]
            bande(b, 'forge', pts, [(0, 1, 0), (0, 1, 0.4 * s), (0, 0.2, s), (0, 0, s), (0, 0, s)], 0.056, 0.007, FER)
            rivets(b, [(x, y, s * (FLANC + 0.009)) for y in (0.725, 0.800, 0.900, 1.035)], n, 0.0115)
        for x in (-0.55, -0.20, 0.12):                                                         # près de la roue, des bandes plus minces
            bande(b, 'forge', [(x, 1.105, s * (FLANC + 0.001)), (x, 0.700, s * (FLANC + 0.001))], n, 0.034, 0.004, FER)
            rivets(b, [(x, y, s * (FLANC + 0.004)) for y in (0.73, 0.90, 1.035)], n, 0.0085, haut=0.4)
    # devant et derrière
    for s in (-1, 1):                                                                            # le hayon est plus bas : le coffre se voit par-dessus
        n, u = X * s, -Z * s
        haut = 1.131 if s > 0 else HAYON - 0.019
        for i, (y, h) in enumerate(((y0 + 0.074, 0.146), (y0 + 0.222, 0.146), (y0 + 0.350, 0.106))[:3 if s > 0 else 2]):
            o = n * LONG - u * 0.690 + Y * y + n * rng.uniform(-0.001, 0.0015)
            planche(b, 'chene', o, o + u * 1.380, h, epais, n, tints(rng, bois, 0.07), 0.006, rng)
        poutre(b, 'chene', n * (LONG - 0.020) - u * 0.68 + Y * haut, n * (LONG - 0.020) + u * 0.68 + Y * haut, 0.074, 0.040, Y, bois * 1.06, 0.010, rng, 0.9)
        yf = y0 + (0.348 if s > 0 else 0.246)
        frise(b, 1, 'entailles', n * (LONG + 0.001) - u * 0.62 + Y * yf, n * (LONG + 0.001) + u * 0.62 + Y * yf, n, 0.070 if s > 0 else 0.056, GRAVE[1], retrait=0.002)
        for z in (-0.40, 0.40):
            pts = [(s * (LONG + 0.003), haut - 0.022, z), (s * (LONG + 0.003), 0.690, z)]
            bande(b, 'forge', pts, n, 0.060, 0.007, FER)
            rivets(b, [(s * (LONG + 0.010), y, z) for y in ((0.725, 0.83, 0.94, 1.05) if s > 0 else (0.725, 0.82, 0.945))], n, 0.0115)
        signe(b, 1, 'betes' if s > 0 else 'corbeau', (s * (LONG + 0.001), y0 + (0.150 if s > 0 else 0.108), 0), n, 0.285 if s > 0 else 0.208, tint=(0.84, 0.84, 0.82))
    for s in (-1, 1):                                                                            # le hayon : ses pentures et ses chaînes
        for y in (0.760,):
            bande(b, 'forge', [(-LONG - 0.004, y, s * 0.665), (-LONG - 0.004, y, s * 0.23)], -X, 0.042, 0.007, FER, scale=[1.0, 0.85, 0.35])
            rivets(b, [(-LONG - 0.011, y, s * z) for z in (0.62, 0.52, 0.33)], -X, 0.0095)
        chaine_le_long(b, spline([(-LONG - 0.010, 1.120, s * 0.690), (-LONG - 0.040, 0.985, s * 0.620), (-LONG - 0.012, 0.935, s * 0.520)], 9), 0.048, 0.0060)
    # quatre montants : ils percent la rive et finissent en têtes de dragon
    for x in (-1, 1):
        for s in (-1, 1):
            p0 = np.array((x * 1.100, 0.620, s * 0.703))
            pts = [p0, p0 * (1, 0, 1) + Y * 0.95, p0 * (1, 0, 1) + Y * 1.17, p0 + (x * 0.022, 0.640, s * 0.004), p0 + (x * 0.085, 0.722, s * 0.010)]
            w = spline(pts, 14)
            poutre(b, 'chene', w, None, 0.090, 0.090, (0, 0, 1), tints(rng, bois * 0.94, 0.04), 0.014, rng, 0.9, bouts=1, scale=[(1, 1), (1, 1), (0.98, 0.98), (0.88, 0.92), (0.78, 0.84)])
            for y, g in ((0.735, 0.040), (1.100, 0.050)):
                frette(b, 'forge', (p0[0], y, p0[2]), Y, 0.0455, g, 0.007, FER, haut=X)
                for d in ((x, 0, 0), (0, 0, s)):
                    rivet(b, np.array((p0[0], y, p0[2])) + np.asarray(d) * 0.053, d, 0.0115)
            d = unit(w[-1] - w[-2])
            avant = unit((x * 1.0, 0.42, s * 0.05))
            nuque = w[-1] - avant * 0.030
            sculpture(b, 'dragon', 'chene', nuque, avant, Y, 0.340, bois * 1.02, 1700, s * x < 0, creux=0.36)
            yeux(b, nuque, avant, Y, 0.340, (1.0, 0.36, 0.08), 'braise')
            frette(b, 'forge', w[-1] - d * 0.060, d, (0.0385, 0.0375), 0.024, 0.006, FER, haut=(0, 0, 1))
    # les roues, et l'attelage
    r_ = roue(R, LARGE, 12, 0.088, (0.104, 0.206), 'chene', bois, FER, 'forge', rng=rng)
    frise_de_roue(r_, 1, 'entailles', R - 0.012 - 0.044, 0.060, LARGE / 2 + 0.0015, np.asarray(GRAVE[1]) * 0.92, 48)
    for k in range(18):                                                                          # des crampons mordent le chemin
        a = TAU * k / 18
        d = np.array((math.cos(a), math.sin(a), 0))
        block(r_, 'forge', d * (R - 0.004), (0.030, 0.010, LARGE * 0.86), np.asarray(FER) * 1.1, np.stack([(-d[1], d[0], 0), d, Z], 1), 0.003)
    for k in range(12):                                                                          # chaque rais, son collier
        q = TAU * (k + 0.5) / 12
        d = np.array((math.cos(q), math.sin(q), 0))
        frette(r_, 'forge', d * 0.185, d, (0.0205, 0.0185), 0.020, 0.004, FER, haut=Z)
    tournage(r_, 'forge', [(0.062, 0.0), (0.064, 0.007), (0.052, 0.014), (0.045, 0.024), (0.026, 0.036), (0.010, 0.048), (0, 0.052)], (0, 0, 0.101), Z, 12, np.asarray(FER) * 1.15)
    posee(e, r_)
    attelage(e.partie('attelage'), 1, rng)
    k = e.partie('coffre')
    k.merge(coffre_ferre(rng), COFFRE, yaw=-90)
    for x, z1 in ((-0.62, 0.30), (-0.28, -0.26)):                                                # deux chaînes le tiennent aux ridelles
        q, m = bombe(1.0, 0.70, 0.405, 0.592)
        pts = [(x, 1.165, -0.70), (x, PLAN + 0.33, -0.525)]
        dessus = float(np.interp(-(x - COFFRE[0]), q[::-1, 0], q[::-1, 1])) + PLAN + 0.022
        pts = [(x, 1.150, -0.700), (x, dessus - 0.06, -0.545), (x, dessus, -0.470), (x, dessus + 0.003, -0.15), (x, dessus + 0.003, 0.15), (x, dessus, 0.470), (x, dessus - 0.06, 0.545), (x, 1.150, 0.700)]
        chaine_le_long(k, np.asarray(pts), 0.074, 0.0088, 'forge', np.asarray(FER) * 1.10, 4, 9, 0.80)
        for s in (-1, 1):
            anneau(k, 'forge', (x, 1.158, s * 0.700), X, 0.026, 0.0075, np.asarray(FER) * 1.1, 12, 5)

    # La charge : sous une bâche de cuir noir lacée aux ridelles ; des sacs, des lances, des flèches, une peau de loup.
    t = e.partie('bache')
    bosses = ((0.62, 0.27, 0.34, 0.33, 1.50), (0.57, -0.29, 0.36, 0.33, 1.44), (0.86, 0.0, 0.17, 0.46, 1.33), (0.33, 0.04, 0.20, 0.44, 1.35))

    def hauteur(x, z):
        h = np.where(np.abs(z) > 0.655, 1.163, 1.110)
        for cx, cz, rx, rz, top in bosses:
            h = np.maximum(h, 1.0 + (top - 1.0) * np.sqrt(np.maximum(1 - (np.abs(x - cx) / rx) ** 2.4 - (np.abs(z - cz) / rz) ** 2.4, 0)))
        return h
    P = drape(hauteur, (0.155, 1.066), (-0.764, 0.764), (30, 42), 2.4, 3, 0.012, rng, sol=0.93)
    P[:, 0] += (0, -0.030, 0.006)                                                                # le bord retombe un peu sur la rive
    P[:, -1] += (0, -0.030, -0.006)
    P[-1, :, 1] = np.minimum(P[-1, :, 1], 1.175)
    P[-2, :, 1] = np.minimum(P[-2, :, 1], 1.225)
    cuir_ = np.array((0.44, 0.385, 0.35))
    sheet(t, 'basane', P, cuir_ * (0.88 + 0.16 * np.sin(P[..., 0] * 7 + 1) * np.sin(P[..., 2] * 6))[..., None])
    sheet(t, 'basane', P[::-1] - (0, 0.006, 0), cuir_ * 0.55)
    for ligne in (P[0], P[-1], P[:, 0], P[:, -1]):                                                # un ourlet cousu
        cord(t, ligne + (0, 0.003, 0), 0.0075, 5, 0.55)
    dessus = nappe_lue(P)
    for x in (0.30, 0.60, 0.94):                                                                 # trois cordes la plaquent, nouées à des anneaux
        zz = np.linspace(0.752, -0.752, 25)
        xx = x + 0.030 * np.sin(np.linspace(0, np.pi, 25) * (1 if x < 0.5 else -1))
        q = np.stack([xx, dessus(xx, zz) + 0.010, zz], 1)
        bouts = [(x, 1.050, FLANC + 0.030), (x, 1.050, -FLANC - 0.030)]
        cord(t, np.vstack([[bouts[0]], [(x, 1.140, FLANC + 0.034)], q, [(x, 1.140, -FLANC - 0.034)], [bouts[1]]]), 0.0098, 5, 0.78)
        for p_ in bouts:
            sg = np.sign(p_[2])
            anneau(t, 'forge', np.asarray(p_) - (0, 0.020, 0), X, 0.022, 0.0062, FER, 11, 5)
            rivet(t, (p_[0], 1.048, sg * (FLANC + 0.002)), (0, 0, sg), 0.014)
            noeud(t, np.asarray(p_) + (0, 0.010, 0), 0.0095, 0.085, (0, 0, sg), 0.78, rng)
    c = e.partie('charge')
    loup = Bag()                                                                                 # la peau épouse la bâche
    peau(loup, [(0.28, 0, -0.44), (0.44, 0, -0.20), (0.58, 0, 0.08), (0.70, 0, 0.34), (0.80, 0, 0.58)], [(0, 1, 0)] * 5, 0.215, (0.80, 0.80, 0.82), (0.36, 0.37, 0.42), rng=rng, tombe=0.0, frange=0.065, nu=13, nv=24)
    loup.bend(lambda v: v + Y * (dessus(v[:, 0], v[:, 2]) + 0.014)[:, None])
    c.merge(loup)
    for x, z, r, h, g, cap in ((0.03, 0.42, 0.170, 0.52, 0.56, 20), (0.02, 0.09, 0.160, 0.48, 0.62, 110), (0.04, -0.46, 0.165, 0.50, 0.50, 200)):
        c.merge(sac(r, h, rng, tint=(g * 1.02, g * 1.0, g * 0.97)), (x, PLAN, z), yaw=cap, roll=rng.uniform(-4, 4))
    c.merge(tonneau(0.155, 0.46, 14, 'chene', bois * 1.05, 'fer', rng, True), (0.04, PLAN, -0.18))
    for k, (dz, dy) in enumerate(((0.0, 0.0), (0.045, 0.012), (0.022, 0.044), (-0.030, 0.040))):   # les lances de l'escorte, le long de la rive
        lance(c, (-1.02 + 0.05 * k, 1.200 + dy, -0.598 + dz), (1.28 + 0.06 * (k % 3), 1.560 + dy * 1.4, -0.640 + dz), rng, 0.27, 0.052, Z, np.asarray(FUME) * rng.uniform(0.95, 1.2))
    for x in (-0.55, 0.78):
        yb = 1.200 + (x + 1.02) / 2.30 * 0.36 + 0.022
        w = np.linspace(0, TAU, 13)
        for q in (-0.012, 0.012):
            cord(c, np.stack([np.full(13, x + q), yb + np.sin(w) * 0.052, -0.600 + 0.008 - (x + 1.02) / 2.3 * 0.042 + np.cos(w) * 0.062], 1), 0.0080, 5, 0.75)
    fagot_de_fleches(c, (-0.945, 1.055, -0.43), (0.04, -0.92, -0.30), rng, 11, 0.66)
    fagot_de_fleches(c, (-0.955, 1.045, 0.45), (-0.05, -0.90, 0.34), rng, 9, 0.66)
    c.merge(sac(0.125, 0.36, rng, tint=(0.60, 0.58, 0.55)), (-0.965, PLAN, 0.02), yaw=70)
    # deux boucliers de l'escorte aux flancs, l'étendard noir et son corbeau, les lanternes dans la gueule des dragons
    for s in (-1, 1):
        bouclier_rond(c, (0.705, 0.868, s * (FLANC + 0.026)), (0.02, 0.06, s), 0.232, rng, np.asarray(SANG) * 1.15, np.asarray(SUIE) * 0.8, ('forge', FER), 4)
        rivet(c, (0.705, 1.106, s * (FLANC + 0.024)), (0, 0.4, s), 0.012)
        g = np.array((-1.100 - 0.085 - 0.200, 1.342 + 0.070, s * 0.718))
        chaine_le_long(c, [g + (0, 0.000, 0), g - (0, 0.075, 0)], 0.036, 0.0046)
        c.merge(lanterne(1, 1.10, rng), g - (0, 0.075, 0))
    f = np.array((LONG + 0.034, 0.72, 0.560))                                                    # sa hampe, contre le devant de la caisse, dans deux brides
    for y in (0.90, 1.12):
        a = np.linspace(-100, 100, 9)
        bande(c, 'forge', [f + (0.0245 * math.cos(math.radians(w)), y - 0.72, 0.0245 * math.sin(math.radians(w))) for w in a], [(math.cos(math.radians(w)), 0, math.sin(math.radians(w))) for w in a], 0.034, 0.005, FER)
    tube(c, 'chene', [f, f + (0.004, 0.86, 0), f + (0.0, 1.70, 0.0)], (0.0215, 0.0185, 0.0155), 8, 5, tint=np.asarray(FUME) * 1.05, rng=rng)
    for y in (1.62, 1.98, 2.36):
        tournage(c, 'forge', [(0.0185, -0.014), (0.0215, -0.010), (0.0215, 0.010), (0.0185, 0.014)], (f[0], y, f[2]), Y, 9, FER)
    fanion(c, f + (-0.010, 1.650, 0), (-1, 0, 0.16), 0.62, 0.34, 1, 'corbeau', rng, 'laine', (0.30, 0.285, 0.31), (0.90, 0.89, 0.86), (15, 6))
    sculpture(c, 'envol', 'forge', f + (0, 1.695, 0), X, Y, 0.1, (0.42, 0.43, 0.48), 1900, taille=1.75, creux=0.3)
    e.salir(0.34, 0.50)
    orienter(e, 90)


# --- 133.2 ----------------------------------------------------------------------------------------------------------

LAQUE = np.array((0.66, 0.165, 0.150))                                                         # la laque rouge des panneaux


def tour_doree(b, at, haut, r, mat='or_royal', tint=(0.96, 0.94, 0.92), creneaux=6, toit=True):
    """Une tour crénelée au bout d'un poteau, une pomme pour toit."""
    prof = np.array([(1.30, 0.0), (1.34, 0.03), (1.05, 0.09), (0.98, 0.52), (1.06, 0.56), (1.36, 0.66), (1.36, 0.74), (1.10, 0.74), (1.06, 0.69), (0.0, 0.69)]) * (r, haut)
    o = Bag()
    tournage(o, mat, prof, cotes=14, tint=tint)
    for k in range(creneaux):
        a = TAU * (k + 0.5) / creneaux
        d = np.array((math.sin(a), 0, math.cos(a)))
        block(o, mat, d * r * 1.22 + Y * haut * 0.80, (r * 0.70, haut * 0.13, r * 0.28), tint, turn(math.degrees(a)), 0.0018)
    for k in range(4):
        a = TAU * k / 4
        d = np.array((math.sin(a), 0, math.cos(a)))
        m = face(d)
        q = np.array([(-0.24, -0.12), (0.24, -0.12), (0.24, 0.06), (0, 0.16), (-0.24, 0.06)]) * (r, haut)
        v = np.stack([q[:, 0], q[:, 1], 0 * q[:, 0]], 1) @ m.T + d * r * 1.035 + Y * haut * 0.33
        o.add('lisse', v, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], q / 0.14, (0.16, 0.07, 0.05), np.repeat(d[None], 5, 0))
    if toit:
        tournage(o, mat, np.array([(0.95, 0.69), (0.80, 0.86), (0.30, 1.06), (0.22, 1.12), (0.30, 1.17), (0.20, 1.24), (0, 1.26)]) * (r, haut), cotes=12, tint=tint)
    return b.merge(o, at)


def coffre_de_guilde(rng, OR=(0.94, 0.92, 0.90)):
    """Un coffre de cuir rouge bardé d'orfèvrerie, ses rubis, sa serrure en tour, quatre pieds de laiton."""
    k = Bag()
    l, p, bas, h = 1.0, 0.70, 0.045, 0.400
    cuir_ = np.asarray(CUIR_ROUGE) * 1.02
    block(k, 'basane', (0, (bas + h) / 2, 0), (l - 0.03, h - bas, p - 0.03), cuir_, chamfer=0.010, rng=rng, soft=0.2)
    q, m = bombe(l, p, h, 0.590, 15, 0.86)
    q2 = np.stack([q[:, 0] * (p - 0.03) / p, q[:, 1]], 1)
    P = np.stack([np.stack([np.full(len(q), s * (l / 2 - 0.015)), q2[:, 1], q2[:, 0]], 1) for s in (-1, 1)], 0)
    n = np.stack([0 * m[:, 0], m[:, 1], m[:, 0]], 1)
    grid(k, 'basane', P[:, ::-1], np.stack(np.meshgrid((0, l / 0.4), np.linspace(0, 2.4, len(q)), indexing='ij'), -1), np.broadcast_to(cuir_ * 1.06, P.shape), np.broadcast_to(n[None], P.shape)[:, ::-1])
    for i, s in ((0, -1), (1, 1)):
        c = np.vstack([P[i], [(s * (l / 2 - 0.015), h, 0)]])
        f = [(j, j + 1, len(q)) for j in range(len(q) - 1)]
        if np.cross(c[1] - c[0], c[-1] - c[0])[0] * s < 0:
            f = [t[::-1] for t in f]
        k.add('basane', c, f, c[:, (2, 1)] / 0.4, cuir_ * 0.95)
    z = p / 2 - 0.0135
    # ceintures d'orfèvrerie devant, derrière, aux joues
    for s in (-1, 1):
        for y, g, nom in ((bas + 0.040, 0.076, 'losanges'), (h - 0.036, 0.070, 'quatrefeuilles')):
            for u, nn, long, prof in ((X * s, Z * s, l, p), (-Z * s, X * s, p, l)):
                o = nn * (prof / 2 - 0.013) + Y * y
                bande(k, 'or_royal', [o - u * (long / 2 - 0.010), o + u * (long / 2 - 0.010)], nn, g, 0.006, np.asarray(OR) * 0.95)
                frise(k, 2, nom, o + nn * 0.0062 - u * (long / 2 - 0.045), o + nn * 0.0062 + u * (long / 2 - 0.045), nn, g * 0.94, 1.0, retrait=0.001, mat='orfevre2')
    for x in (-0.455, -0.215, 0.215, 0.455):                                                     # les sangles d'or passent par-dessus
        big = abs(x) > 0.3
        w = 0.066 if big else 0.050
        pts = np.vstack([[(x, bas, z)], np.stack([np.full(len(q), x), q2[:, 1] + m[:, 1] * 0.001, q2[:, 0] + m[:, 0] * 0.001], 1), [(x, bas, -z)]])
        nn = np.vstack([[(0, 0, 1)], n, [(0, 0, -1)]])
        bande(k, 'or_royal', pts, nn, w, 0.009, OR)
        for y in (0.160, 0.225, 0.290):
            for s in (-1, 1):
                rivet(k, (x, y, s * (z + 0.009)), (0, 0, s), 0.011, 'or_royal', OR)
        for i in (3, 5, 9, 11):
            rivet(k, (x, q2[i, 1] + m[i, 1] * 0.010, q2[i, 0] + m[i, 0] * 0.010), n[i], 0.011, 'or_royal', OR)
        i = 7
        cabochon(k, 'rubis', (x, q2[i, 1] + 0.009, q2[i, 0]), Y, 0.020, 0.5, 1.0, 1.0, 10, 3, Z, serti=('or_royal', OR, 0.3))
    for s in (-1, 1):                                                                            # l'arête du couvercle, aux deux bouts
        o = P[0 if s < 0 else 1] + np.array((s * 0.002, 0, 0))
        tube(k, 'or_royal', o, 0.0095, 6, tint=OR, caps=False)
        poignee(k, (s * (l / 2 - 0.013), 0.285, 0), (s, 0, 0), 0.052, 'or_royal', OR)
        for w in (-1, 1):
            tournage(k, 'or_royal', [(0, 0.0), (0.030, 0.002), (0.042, 0.022), (0.030, 0.042), (0.038, 0.050), (0, 0.052)], (s * (l / 2 - 0.055), 0, w * (p / 2 - 0.055)), Y, 12, OR)
    # la serrure : une plaque en tour, son moraillon, son trou de clé
    o = np.array((0, 0.262, z + 0.001))
    contour = np.array([(-0.075, -0.085), (0.075, -0.085), (0.066, -0.060), (0.066, 0.055), (0.082, 0.062), (0.082, 0.100), (0.050, 0.100), (0.050, 0.084), (0.020, 0.084), (0.020, 0.100), (-0.020, 0.100), (-0.020, 0.084), (-0.050, 0.084), (-0.050, 0.100), (-0.082, 0.100), (-0.082, 0.062), (-0.066, 0.055), (-0.066, -0.060)])
    lame(k, contour, o + Z * 0.006, X, Y, 0.012, 0.05, OR, 1.15, 'or_royal', (0, 0))
    bande(k, 'or_royal', [(0, 0.470, 0.318), (0, 0.415, z + 0.014), (0, 0.330, z + 0.016)], [(0, 0.5, 0.9), (0, 0.1, 1), (0, 0, 1)], 0.052, 0.010, np.clip(np.asarray(OR) * 1.05, 0, 1))
    cabochon(k, 'rubis', (0, 0.345, z + 0.026), Z, 0.0185, 0.6, 1.1, 1.0, 12, 3, serti=('or_royal', OR, 0.3))
    tournage(k, 'lisse', [(0.0125, 0.0), (0.0, 0.001)], (0, 0.262, z + 0.0145), Z, 10, (0.05, 0.03, 0.03))
    block(k, 'lisse', (0, 0.240, z + 0.0135), (0.011, 0.036, 0.002), (0.05, 0.03, 0.03), chamfer=0.0005)
    return k


def tresor(e):
    b, rng = e.partie('caisse'), e.rng
    miel = np.asarray(MIEL) * 0.92
    dore = ('laiton', OR)
    plateau(b, rng, 'chene', miel, dore)
    y0, haut = 0.700, 0.300                                                                     # le panneau peint ; au-dessus, la galerie de balustres
    zc = FLANC - 0.036

    def pan(a, u, n, long, cases, emblemes, galerie=True):
        """Un côté : une plinthe à arcs, des panneaux de laque rouge dans leur cadre doré, une galerie, une main courante."""
        a, u, n = np.asarray(a, float), unit(u), unit(n)
        t = 0.036
        for y, h in ((0.036, 0.072), (haut - 0.018, 0.036)):
            planche(b, 'chene', a + Y * y + n * t, a + Y * y + n * t + u * long, h, t, n, tints(rng, miel, 0.04), 0.007, rng, use=0.7)
        frise(b, 2, 'arcs', a + Y * 0.036 + n * t + u * 0.03, a + Y * 0.036 + n * t + u * (long - 0.03), n, 0.064, (0.90, 0.74, 0.50), retrait=0.0015)
        w = 0.050
        xs = np.linspace(0, long, cases + 1)
        for i, x in enumerate(xs):
            x = np.clip(x, w / 2, long - w / 2)
            planche(b, 'chene', a + u * x + Y * 0.070 + n * (t + 0.001), a + u * x + Y * (haut - 0.034) + n * (t + 0.001), w, t, n, tints(rng, miel, 0.04), 0.006, rng, use=0.7)
            tournage(b, 'laiton', [(0.017, 0.0), (0.018, 0.003), (0.011, 0.006), (0.009, 0.011), (0, 0.013)], a + u * x + Y * (haut - 0.018) + n * t, n, 10, OR)
        for i in range(cases):
            x0, x1 = xs[i] + w * (0.5 if i else 1.0) - 0.004, xs[i + 1] - w * (0.5 if i < cases - 1 else 1.0) + 0.004
            y1, y2 = 0.070, haut - 0.034
            q = [a + u * x0 + Y * y1, a + u * x1 + Y * y1, a + u * x1 + Y * y2, a + u * x0 + Y * y2]
            quad(b, 'chene', *(p + n * 0.014 for p in q), LAQUE * rng.uniform(0.95, 1.06) * 1.1)
            quad_cadre(b, 'laiton', [p + n * 0.0155 for p in q], u, 0.016, 0.0075, OR)
            m = 0.040                                                                           # un second filet, plus fin
            q = [a + u * (x0 + m) + Y * (y1 + m), a + u * (x1 - m) + Y * (y1 + m), a + u * (x1 - m) + Y * (y2 - m), a + u * (x0 + m) + Y * (y2 - m)]
            quad_cadre(b, 'laiton', [p + n * 0.0150 for p in q], u, 0.0, 0.0045, VIEIL_OR)
            signe(b, 2, emblemes[i], a + u * (x0 + x1) / 2 + Y * (y1 + y2) / 2 + n * 0.0145, n, 0.135)
        main = (RIVE if galerie else HAYON + 0.012) - y0 - 0.018
        planche(b, 'chene', a + Y * main + n * (t + 0.004), a + Y * main + n * (t + 0.004) + u * long, 0.036, t + 0.012, n, LAQUE * 0.96, 0.010, rng, use=0.3)
        bande(b, 'laiton', [a + Y * main + n * (t + 0.006), a + Y * main + n * (t + 0.006) + u * long], n, 0.010, 0.003, OR, caps=False)
        if not galerie:
            return
        k = int(round(long / 0.105))
        for i in range(k):
            balustre_fin(b, a + u * (long * (i + 0.5) / k) + n * (t / 2) + Y * (haut - 0.002), RIVE - y0 - haut - 0.032, 0.0185, 'laiton', np.asarray(OR) * 0.92)

    flanc = ('tour', 'soleil', 'cles', 'tour')
    pan((-LONG + 0.03, y0, zc), X, Z, 2 * LONG - 0.06, 4, flanc)
    pan((LONG - 0.03, y0, -zc), -X, -Z, 2 * LONG - 0.06, 4, flanc[::-1])
    pan((LONG - 0.036, y0, zc), -Z, X, 2 * zc, 3, ('balance', 'tour', 'balance'))
    pan((-LONG + 0.036, y0, -zc), Z, -X, 2 * zc, 3, ('cles', 'tour', 'cles'), False)
    for x in (-1, 1):                                                                           # quatre poteaux, une tour dorée sur chacun de ceux de derrière
        for s in (-1, 1):
            p = np.array((x * (LONG - 0.026), 0, s * (FLANC - 0.026)))
            poutre(b, 'chene', p + Y * 0.640, p + Y * 1.170, 0.078, 0.078, X, tints(rng, miel, 0.03), 0.012, rng, 0.9)
            for y in (0.665, 1.000, 1.140):
                frette(b, 'laiton', p + Y * y, Y, 0.0395, 0.026, 0.006, OR, haut=X)
            tournage(b, 'laiton', [(0, 0.0), (0.022, 0.012), (0.034, 0.030), (0.030, 0.040)], p + Y * 0.604, Y, 10, OR)
            if x < 0:
                tour_doree(b, p + Y * 1.168, 0.140, 0.034)
    # les roues : jantes laquées de rouge et d'or, quatorze rais tournés
    r_ = roue(R, LARGE, 0, 0.084, (0.100, 0.206), 'chene', LAQUE * 1.02, np.asarray(FER) * 1.05, 'forge', rng=rng, cloute=False)
    frise_de_roue(r_, 2, 'rosettes', R - 0.012 - 0.042, 0.066, LARGE / 2 + 0.0015, (1.0, 0.94, 0.80), 56)
    for z in (-1, 1):
        for q in (R - 0.020, R - 0.090):
            anneau(r_, 'or_royal', (0, 0, z * (LARGE / 2 - 0.002)), Z, q, 0.0060, 0.92, 40, 5)
    prof = np.array([(0.0225, 0.080), (0.0190, 0.130), (0.0245, 0.146), (0.0245, 0.164), (0.0155, 0.180), (0.0275, 0.300), (0.0160, 0.402), (0.0235, 0.416), (0.0235, 0.432), (0.0180, 0.468)])
    c = np.array([teinte(miel * 1.02)] * len(prof))
    c[2:4] = LAQUE * 1.05
    c[7:9] = LAQUE * 1.05
    for k in range(14):
        q = TAU * (k + 0.5) / 14
        tournage(r_, 'chene', prof, (0, 0, 0), (math.cos(q), math.sin(q), 0), 7, c)
    tournage(r_, 'laiton', [(0.070, 0.0), (0.074, 0.007), (0.060, 0.016), (0.052, 0.022), (0.048, 0.032), (0.034, 0.040), (0, 0.044)], (0, 0, 0.100), Z, 16, OR)
    for k in range(8):
        q = TAU * k / 8
        boule(r_, 'laiton', (math.cos(q) * 0.061, math.sin(q) * 0.061, 0.112), 0.0095, OR, 7, 5)
    cabochon(r_, 'rubis', (0, 0, 0.140), Z, 0.026, 0.55, 1.0, 1.0, 12, 3, serti=('laiton', OR, 0.28))
    posee(e, r_)
    attelage(e.partie('attelage'), 2, rng)
    k = e.partie('coffre')
    k.merge(coffre_de_guilde(rng), COFFRE, yaw=-90)

    # Le dais : trois arceaux dorés, un brocart rouge à la tour d'or, ses lambrequins.
    t = e.partie('bache')
    x0, x1, base, top, demi = -0.055, 1.165, RIVE - 0.004, 1.765, FLANC - 0.010
    a = np.linspace(0, np.pi, 27)
    ovale = lambda k=1.0, dy=0.0: (demi * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.80 * k, base + (top - base) * np.sin(a) ** 0.86 * k + dy)
    arceaux = (x0 + 0.03, 0.555, x1 - 0.03)
    xs = np.linspace(x0, x1, 23)
    z_, y_ = ovale()
    creux_ = np.min([np.abs(xs - q) for q in arceaux], axis=0) / 0.29
    P = np.stack([np.repeat(xs[:, None], len(a), 1), np.repeat(y_[None], len(xs), 0), np.repeat(z_[None], len(xs), 0)], -1)
    centre = np.array((0, base, 0))
    creuse = 0.036 * np.clip(creux_, 0, 1)[:, None] ** 1.3 * np.sin(a)[None] ** 0.5
    P = P - unit((P - centre) * (0, 1, 1)) * creuse[..., None]
    P[..., 1] += 0.004 * np.sin(P[..., 2] * 26 + P[..., 0] * 8)
    rouge = np.array((0.80, 0.150, 0.120))
    sheet(t, 'brocart', P, rouge)
    sorti = lambda Q, d: Q + unit((Q - centre) * (0, 1, 1)) * d
    for s in (1, -1):                                                                            # au bas, un galon d'or ; dans chaque travée, un emblème
        tour_ = P if s > 0 else P[::-1, ::-1]                                                     # vu du dehors : de gauche à droite, du bas vers le faîte
        G = np.stack([sorti(tour_[:, 0], 0.004) + (0, 0.010, 0), sorti((tour_[:, 0] + tour_[:, 1]) / 2, 0.004) + (0, 0.004, 0), sorti(tour_[:, 1], 0.004)], 1)
        frise_sur(t, 2, 'tours', G[:, ::-1], (1.0, 0.90, 0.74), mat='orfevre2', part=(0.02, 0.98))
        tube(t, 'laiton', tour_[:, 0] + (0, 0.004, s * 0.004), 0.0095, 6, tint=OR)
        tube(t, 'laiton', sorti(tour_[:, 1], 0.004), 0.0055, 5, tint=OR)
        for x, nom in ((0.265, 'tour'), (0.845, 'tour')):
            o = Bag()
            g = 0.300
            u_ = np.linspace(-0.5, 0.5, 9) * g
            along_ = lengths(tour_[len(xs) // 2])
            mid = float(np.interp(0.375, along_, np.arange(len(a))))
            E = np.zeros((9, 9, 3))
            for i, du in enumerate(u_):
                xx = x + du * s
                for j, dv in enumerate(np.linspace(0.5, -0.5, 9) * g):
                    q = np.interp(np.interp(mid, np.arange(len(a)), along_) + dv, along_, np.arange(len(a)))
                    q0 = int(min(q, len(a) - 2))
                    fi = np.interp(xx, tour_[:, 0, 0] if s > 0 else tour_[::-1, 0, 0], np.arange(len(xs)) if s > 0 else np.arange(len(xs))[::-1])
                    i0 = int(min(fi, len(xs) - 2))
                    a_, b_ = q - q0, fi - i0
                    E[i, j] = (tour_[i0, q0] * (1 - b_) + tour_[i0 + 1, q0] * b_) * (1 - a_) + (tour_[i0, q0 + 1] * (1 - b_) + tour_[i0 + 1, q0 + 1] * b_) * a_
            signe_sur(o, 2, nom, sorti(E, 0.0055), np.asarray(DORE) * (1.0, 0.94, 0.80))
            t.merge(o)
    for x in arceaux:                                                                            # les arceaux : une baguette d'or dessus, un cercle de bois dessous
        w = np.stack([np.full(len(a), x), y_, z_], 1)
        out = unit((w - (x, base, 0)) * (0, 1, 1))
        bande(t, 'laiton', w + out * 0.003, out, 0.030, 0.007, OR, caps=False)
        tube(t, 'chene', w - out * 0.024, 0.0135, 7, up=X, tint=miel, caps=False)
        rivets(t, [w[i] + out[i] * 0.010 for i in (3, 6, 9, 13, 17, 20, 23)], Y, 0.009, mat='laiton', tint=OR)
    for x, s in ((x1, 1), (x0, -1)):                                                             # les lambrequins, devant et derrière
        g = np.linspace(1 / 9, 8 / 9, 57) * np.pi
        f = 9
        long = 0.060 + 0.055 * np.abs(np.sin(g * f)) ** 0.55
        z1, y1 = demi * np.sign(np.cos(g)) * np.abs(np.cos(g)) ** 0.80, base + (top - base) * np.sin(g) ** 0.86
        haut_ = np.stack([np.full(57, x + s * 0.004), y1 - 0.004, z1], 1)
        bas_ = np.stack([np.full(57, x + s * 0.016) + s * 0.010 * np.sin(g * f * 2), np.maximum(y1 - 0.012 - long * (0.45 + 0.55 * np.sin(g)), base + 0.0), z1 * (1 - 0.13 * (1 - np.sin(g)))], 1)
        Q = np.stack([haut_, (haut_ + bas_) / 2 + (s * 0.004, 0, 0), bas_], 1)
        Q = Q if s < 0 else Q
        n_ = np.broadcast_to(X * s, Q.shape)
        c_ = np.repeat((np.where((np.floor(g * f / np.pi).astype(int) % 2) == 0, 1.0, 0.0))[:, None], 3, 1)[..., None]
        teint = c_ * np.asarray(LIN) * 0.92 + (1 - c_) * np.array((0.50, 0.085, 0.070))
        sheet(t, 'toile', Q, teint, normals=n_)
        cord(t, bas_, 0.0048, 5, (1.0, 0.86, 0.50))
        bande(t, 'laiton', haut_ + (s * 0.002, 0.004, 0), np.repeat((X * s)[None], 57, 0), 0.026, 0.006, OR, caps=False)
        for i in range(57):
            if abs(np.sin(g[i] * f)) < 0.09:                       # un gland d'or entre deux festons
                tournage(t, 'laiton', np.array([(0, 0.0), (0.008, 0.004), (0.0055, 0.012), (0.011, 0.018), (0.013, 0.046), (0, 0.047)]), bas_[i] - (0, 0.046, 0), Y, 7, OR)
    # la crête : des fleurons le long du faîte
    faite = P[:, 13]
    for i in range(1, len(faite) - 1, 3):
        tournage(t, 'laiton', np.array([(0.020, 0.0), (0.022, 0.006), (0.010, 0.014), (0.017, 0.030), (0.014, 0.042), (0.004, 0.056), (0, 0.060)]), faite[i] + (0, 0.002, 0), Y, 9, OR)
    tube(t, 'laiton', faite + (0, 0.005, 0), 0.0095, 6, tint=OR)

    # La charge : des sacs scellés, une cassette qui déborde, des rouleaux d'étoffe, une aiguière.
    c = e.partie('charge')
    cire = (0.62, 0.07, 0.05)
    for x, z, y, r, cap in ((0.14, 0.44, 0, 0.175, 40), (0.16, 0.08, 0, 0.180, 150), (0.13, -0.30, 0, 0.170, 250), (0.42, 0.26, 0, 0.185, 70), (0.44, -0.12, 0, 0.180, 10), (0.27, 0.20, 0.30, 0.150, 200), (0.28, -0.14, 0.29, 0.140, 320)):
        c.merge(sac_scelle(r, r * 2.75, rng, np.asarray(LIN) * rng.uniform(0.86, 0.98), cire), (x, PLAN + y, z), yaw=cap)
    for k_, (z, q) in enumerate(((-0.50, 0.060), (-0.375, 0.055))):
        rouleau_de_toile(c, (0.02, PLAN + 0.075 + 0.03 * k_, z), (1.03, PLAN + 0.075 + 0.03 * k_, z), q, rng, ((0.60, 0.115, 0.095), LIN) if k_ == 0 else (INDIGO, (0.92, 0.80, 0.50)))
    c.merge(caisse(0.52, 0.30, 0.42, rng, 'chene', miel, 3, ferrure=('laiton', OR)), (0.78, PLAN, 0.28), yaw=90)
    # derrière le coffre : une bourse ouverte pleine de pièces, une aiguière d'or, deux bourses
    ouvert = sac(0.120, 0.24, rng, tint=np.asarray(LIN) * 0.95, ouvert=('or_royal', (0.80, 0.78, 0.74), 0.05))
    c.merge(ouvert, (-0.955, PLAN, 0.30), yaw=30)
    for _ in range(46):
        w, q = rng.uniform(0, TAU), 0.088 * math.sqrt(rng.random())
        tournage(c, 'or_royal', [(0, 0), (0.0165, 0), (0.0165, 0.0035), (0, 0.0035)], (-0.955 + math.cos(w) * q, PLAN + 0.252 + 0.020 * (1 - q / 0.09) + rng.uniform(0, 0.012), 0.30 + math.sin(w) * q), rng.normal(0, 0.55, 3) * (1, 0, 1) + Y, 8, rng.uniform(0.80, 1.0))
    for z, r in ((0.02, 0.095), (-0.42, 0.105)):
        c.merge(sac_scelle(r, r * 2.7, rng, np.asarray(CUIR_ROUGE) * 1.35 if z < 0 else np.asarray(LIN) * 0.9, (0.95, 0.93, 0.90) if z < 0 else cire, mat='or_royal' if z < 0 else 'lisse'), (-0.965, PLAN, z), yaw=rng.uniform(0, 360))
    tournage(c, 'laiton', np.array([(0.040, 0.0), (0.044, 0.008), (0.018, 0.022), (0.016, 0.040), (0.046, 0.075), (0.055, 0.115), (0.046, 0.160), (0.020, 0.200), (0.018, 0.235), (0.032, 0.262), (0.028, 0.262), (0, 0.225)]), (-0.970, PLAN, -0.215), Y, 14, OR)
    tube(c, 'laiton', spline([(-0.970, PLAN + 0.242, -0.195), (-0.970, PLAN + 0.250, -0.145), (-0.970, PLAN + 0.185, -0.130), (-0.970, PLAN + 0.120, -0.162)], 9), 0.0065, 6, tint=OR)
    # le fanion à la tour, les deux lanternes de laiton
    f = np.array((LONG + 0.078, 0.86, 0.640))                                                     # la hampe, contre le poteau de devant
    tube(c, 'chene', [f + (0, -0.16, 0), f + (0, 1.62, 0)], (0.0200, 0.0145), 8, 5, tint=LAQUE * 1.2, rng=rng)
    boule(c, 'or_royal', f + (0, -0.165, 0), 0.025, 0.95, 9, 6)
    for y in (0.02, 0.25):
        tournage(c, 'laiton', [(0.0215, -0.014), (0.0255, -0.010), (0.0255, 0.010), (0.0215, 0.014)], f + (0, y, 0), Y, 10, OR)
        block(c, 'laiton', f + (-0.045, y, 0.012), (0.062, 0.022, 0.030), OR, chamfer=0.004)
    for y in (0.98, 1.34, 1.52):
        tournage(c, 'laiton', [(0.0190, -0.010), (0.0225, -0.006), (0.0225, 0.006), (0.0190, 0.010)], f + (0, y - 0.0, 0), Y, 10, OR)
    tour_doree(c, f + (0, 1.60, 0), 0.095, 0.022)
    fanion(c, f + (-0.012, 1.560, 0), (-1, 0, 0.14), 0.66, 0.30, 2, 'tour', rng, tint=np.asarray(GARANCE) * 1.1, n=(15, 5))
    for s in (-1, 1):
        o = np.array((-LONG + 0.026, 1.10, s * (FLANC + 0.012)))
        tube(c, 'laiton', spline([o + (0, 0.02, 0), o + (-0.03, 0.10, s * 0.03), o + (-0.05, 0.25, s * 0.06), o + (-0.055, 0.36, s * 0.115), o + (-0.055, 0.345, s * 0.165)], 13), (0.0105, 0.0085, 0.0070), 6, tint=OR)
        boule(c, 'laiton', o + (-0.055, 0.338, s * 0.170), 0.013, OR, 8, 5)
        c.merge(lanterne(2, 1.15, rng), o + (-0.055, 0.332, s * 0.168))
    e.salir(0.30, 0.40)
    orienter(e, 90)


# --- 133.3 ----------------------------------------------------------------------------------------------------------

def ecailles_de_nacre(k, q, m, l, rangs, colonnes, rng, mat='nacre'):
    """Un couvercle couvert d'écailles de nacre, qui se recouvrent du faîte vers les bords ; q, m : le profil (z, y) et ses normales."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    demi = s[-1] / 2
    lu = lambda t: (np.array([np.interp(t, s, q[:, i]) for i in (0, 1)]), unit(np.array([np.interp(t, s, m[:, i]) for i in (0, 1)])))
    pas, large = demi / rangs, l / colonnes
    for cote in (-1, 1):
        for r in range(rangs):
            for c in range(colonnes + (r % 2)):
                x = -l / 2 + large * (c + (0.0 if r % 2 else 0.5))
                haut_ = demi + cote * (demi - pas * (r + 1.55))                                    # le haut de l'écaille, vers le faîte ; r = 0 au bord
                haut_ = np.clip(haut_, 0, s[-1])
                t = np.linspace(0, 1, 5)
                w = large * 0.54 * np.array((0.80, 1.0, 0.98, 0.70, 0.08))
                P = []
                for i, u in enumerate(t):
                    p, n = lu(np.clip(haut_ + cote * u * pas * 1.62, 0, s[-1]))
                    leve = 0.004 + 0.013 * u
                    P.append([(np.clip(x + g * w[i], -l / 2, l / 2), p[1] + n[1] * (leve - 0.006 * abs(g)), p[0] + n[0] * (leve - 0.006 * abs(g))) for g in (-1, 0, 1)])
                P = np.asarray(P)
                P = P.transpose(1, 0, 2)
                _, n = lu(haut_)
                N_ = np.array((0, n[1], n[0]))
                flip = np.dot(np.cross(P[1, 1] - P[0, 1], P[0, 2] - P[0, 1]), N_) > 0
                NN = np.broadcast_to(N_, P.shape) + np.array((-0.35, 0, 0.35))[:, None, None] * X
                tint = np.clip(np.array((0.80, 0.80, 0.78)) * rng.uniform(0.78, 1.06) + rng.uniform(-0.03, 0.03, 3), 0, 1)
                grid(k, mat, P, P[..., (0, 1)] / 0.4 + rng.random(2), np.broadcast_to(tint, P.shape) * np.array((0.62, 0.85, 1.0, 1.0, 0.95))[None, :, None], unit(NN), flip)


def coffre_de_nacre(rng):
    """Un coffre de bois de mer cerclé de bronze, le couvercle couvert de nacre, une grande coquille pour serrure."""
    k = Bag()
    l, p, h = 1.0, 0.70, 0.385
    bois = np.array((0.86, 0.88, 0.88))
    corps_de_coffre(k, 'bois', bois, rng, h, rangs=3)
    q, m = bombe(l - 0.02, p - 0.01, h, 0.570, 13, 0.80)
    P = np.stack([np.stack([np.full(len(q), s * (l / 2 - 0.020)), q[:, 1] - 0.004, q[:, 0] * 0.985], 1) for s in (-1, 1)], 0)
    n = np.stack([0 * m[:, 0], m[:, 1], m[:, 0]], 1)
    grid(k, 'bois', P[:, ::-1], np.stack(np.meshgrid((0, 0.4), np.linspace(0, 1.5, len(q)), indexing='ij'), -1), np.broadcast_to(bois * 0.5, P.shape), np.broadcast_to(n[None], P.shape)[:, ::-1])
    for i, s in ((0, -1), (1, 1)):
        c = np.vstack([P[i], [(s * (l / 2 - 0.020), h, 0)]])
        f = [(j, j + 1, len(q)) for j in range(len(q) - 1)]
        if np.cross(c[1] - c[0], c[-1] - c[0])[0] * s < 0:
            f = [t[::-1] for t in f]
        k.add('bois', c, f, c[:, (2, 1)] / 0.6, bois * 0.9)
    ecailles_de_nacre(k, q, m, l - 0.050, 6, 13, rng)
    vert = np.array((0.78, 0.76, 0.74))
    for x in (-0.470, 0.0, 0.470):                                                               # trois cercles de bronze
        pts = np.vstack([[(x, 0.0, p / 2 - 0.013)], np.stack([np.full(len(q), x), q[:, 1] + m[:, 1] * 0.013, q[:, 0] + m[:, 0] * 0.010], 1), [(x, 0.0, -p / 2 + 0.013)]])
        nn = np.vstack([[(0, 0, 1)], n, [(0, 0, -1)]])
        if x == 0:
            pts, nn = pts[4:], nn[4:]
        bande(k, 'laiton', pts, nn, 0.058, 0.009, vert)
        for i in range(2 if x else 4, len(q) - 2, 2):
            rivet(k, (x, q[i, 1] + m[i, 1] * 0.022, q[i, 0] + m[i, 0] * 0.019), n[i], 0.0115, 'laiton', np.clip(vert * 1.3, 0, 1))
        if x:
            for y in (0.07, 0.19, 0.31):
                for s in (-1, 1):
                    rivet(k, (x, y, s * (p / 2 - 0.004)), (0, 0, s), 0.0115, 'laiton', np.clip(vert * 1.3, 0, 1))
    for s in (-1, 1):
        frise(k, 3, 'vagues', (-s * (l / 2 - 0.055), 0.075, s * (p / 2 - 0.012)), (s * (l / 2 - 0.055), 0.075, s * (p / 2 - 0.012)), (0, 0, s), 0.100, np.asarray(GRAVE[3]) * 0.95, retrait=0.003)
        for y in (h - 0.014, h + 0.008):                                                         # le bord du couvercle : deux tours de corde
            cord(k, [(-l / 2 + 0.012, y, s * (p / 2 - 0.004)), (l / 2 - 0.012, y, s * (p / 2 - 0.004))], 0.0105, 6, 0.92)
            cord(k, [(s * (l / 2 - 0.006), y, -p / 2 + 0.006), (s * (l / 2 - 0.006), y, p / 2 - 0.006)], 0.0105, 6, 0.92)
        o = np.array((s * (l / 2 - 0.004), 0.262, 0))                                            # poignées de corde
        cord(k, spline([o + (0, 0.03, -0.095), o + (s * 0.028, -0.020, -0.080), o + (s * 0.040, -0.062, 0), o + (s * 0.028, -0.020, 0.080), o + (0, 0.03, 0.095)], 13), 0.0125, 6, 0.95)
        for w in (-1, 1):
            boule(k, 'corde', o + (s * 0.006, 0.034, w * 0.096), 0.021, 0.95, 8, 5)
            etoile(k, (s * (l / 2 - 0.012), 0.135, w * 0.20), 0.052, 40 * w + 10, (s, 0, 0))
    coquille(k, (0, 0.375, p / 2 - 0.004), (0, 0.22, 1), 0.200, Y, (1.0, 0.93, 0.88), fine=True)
    boule(k, 'nacre', (0, 0.316, p / 2 + 0.030), 0.030, (0.86, 0.835, 0.80), 14, 9)
    for x, y, g, cap in ((-0.240, 0.250, 0.056, 20), (0.262, 0.215, 0.066, 65)):
        etoile(k, (x, y, p / 2 - 0.012), g, cap, Z)
    coquille(k, (0.180, 0.300, p / 2 - 0.010), (0.1, 0.1, 1), 0.060, Y, (0.96, 0.86, 0.78))
    coquille(k, (-0.340, 0.165, p / 2 - 0.010), (-0.1, 0.1, 1), 0.052, (0.4, 1, 0), (0.90, 0.80, 0.74))
    return k


def barque(e):
    b, rng = e.partie('caisse'), e.rng
    derive = np.array((0.74, 0.77, 0.79))
    vert = np.asarray(BRONZE)
    plateau(b, rng, 'bois', derive * 0.95, ('laiton', vert), 7)
    # la coque : S(t, f), t de l'étrave (0) à l'arcasse (1), f du plat-bord (0) à la quille (1) ; elle tient dans la caisse du jeu
    quille, etrave, arcasse, large = 0.640, 1.130, -1.120, 0.742

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = np.sin(np.clip(t * 1.42, 0, 1) * np.pi / 2) ** 0.66 * (1 - 0.12 * np.clip((t - 0.70) / 0.30, 0, 1) ** 2)
        a = f * np.pi / 2
        x = etrave + (arcasse - etrave) * t - 0.20 * f ** 1.5 * (1 - t) ** 2.2
        tonture = 0.31 * (1 - t) ** 3.0 + 0.030 * np.clip((t - 0.62) / 0.38, 0, 1) ** 2
        y = quille + (RIVE - 0.012 - quille + tonture) * (1 - f) ** 0.96 + 0.16 * f ** 2 * (1 - t) ** 4
        return np.stack([x, y, large * g * np.cos(a) ** 0.36], -1)

    def dehors(t, f):
        d = 1e-3
        m = unit(np.cross(S(np.clip(t + d, 0, 1), f) - S(np.clip(t - d, 0, 1), f), S(t, np.clip(f + d, 0, 1)) - S(t, np.clip(f - d, 0, 1))))
        return m * np.where(m @ np.array((0.0, -0.35, 1.0)) < 0, -1, 1)[..., None]

    bord_de = lambda x: S(np.array((x - etrave) / (arcasse - etrave)), np.array(0.0))
    houle, os_, brai = np.array((0.19, 0.40, 0.42)), np.array((0.86, 0.87, 0.84)), np.array((0.30, 0.31, 0.34))
    bordage(b, 'bois', S, 7, (houle * 1.35, os_, os_ * 0.95, derive * 1.05, derive, brai, brai), rng, 22, 0.017, 1.2, derive * 0.72, f=(0.0, 0.965))
    t = np.linspace(0, 1, 21)
    for s in (-1, 1):                                                                             # plat-bord, liston de corde, clous de bronze
        g = S(t, 0 * t) * (1, 1, s) + (0, 0.012, 0)
        poutre(b, 'bois', g, None, 0.062, 0.034, Y, os_ * 0.92, 0.009, rng, 0.8, bouts=2)
        for q in range(2, 20, 2):
            rivet(b, g[q] + (0, 0.017, 0), Y, 0.0095, 'laiton', np.clip(vert * 1.2, 0, 1))
        tt = np.linspace(0.03, 0.995, 27)
        cord(b, (S(tt, 0 * tt + 0.150) + dehors(tt, 0 * tt + 0.150) * 0.020) * (1, 1, s), 0.0120, 6, 0.92)
        tt = np.linspace(0.035, 0.985, 41)                                                        # une frise de vagues court sur la virure peinte
        Q = np.stack([S(tt, 0 * tt + q) + dehors(tt, 0 * tt + q) * r for q, r in ((0.022, 0.009), (0.075, 0.018), (0.124, 0.023))], 1) * (1, 1, s)
        frise_sur(b, 3, 'vagues', Q[::-1] if s > 0 else Q, (0.52, 0.86, 0.90), part=(0.05, 0.95))
    # l'étrave monte en tête de léviathan ; l'étambot en queue de baleine
    fs = np.linspace(1, 0, 9)
    etr = np.vstack([S(0 * fs, fs) * (1, 1, 0) + (0.018, 0, 0), [(etrave + 0.045, 1.545, 0), (etrave + 0.060, 1.620, 0)]])
    poutre(b, 'bois', spline(etr, 16), None, 0.066, 0.100, X, derive * 1.05, 0.012, rng, 0.8, bouts=2, scale=[(1, 1), (1, 1), (0.98, 1), (0.95, 0.94), (0.86, 0.84)])
    sculpture(b, 'leviathan', 'os', etr[-1] - (0.030, 0.015, 0), (1, 0.12, 0), Y, 0.430, np.asarray(IVOIRE) * (0.90, 0.87, 0.80), 3200, creux=0.30)
    ligature(b, etr[-1] - (0.012, 0.060, 0), unit((0.25, 1, 0)), 0.03, 0.085, 0.0092, 0.92, (0.032, 0.048))
    ligature(b, etr[-3] - (0.0, 0.02, 0), Y, 0.03, 0.055, 0.0092, 0.92, (0.034, 0.054))
    # l'arcasse, plus basse que le plat-bord : des planches, leur cadre courbe, deux anneaux, l'emblème de la baleine
    fs = np.linspace(0, 0.955, 15)
    T = S(1 + 0 * fs, fs)
    n_, y_haut = 3, HAYON + 0.010
    y_bas = T[-1, 1]
    for i in range(n_):
        y1, y2 = np.interp((i, i + 1), (0, n_), (y_bas, y_haut))
        z1 = np.interp((y1 + y2) / 2, T[::-1, 1], T[::-1, 2]) - 0.004
        planche(b, 'bois', (arcasse - 0.004, (y1 + y2) / 2, -z1), (arcasse - 0.004, (y1 + y2) / 2, z1), y2 - y1 - 0.004, 0.030, -X, tints(rng, os_ * 0.88 if i else derive * 0.95, 0.06, 0.01), 0.006, rng, bouts=2)
    for s in (-1, 1):
        cadre = S(np.ones(13), np.linspace(0.02, 0.86, 13))
        d_ = unit(np.gradient(cadre, axis=0))
        hors = np.stack([0 * d_[:, 0], -d_[:, 2], d_[:, 1]], 1)                                    # vers le dehors de la coque, dans le plan de l'arcasse
        hors = hors * np.sign(hors[:, 2])[:, None]
        cadre = (cadre - hors * 0.026) * (1, 1, s) + (-0.024, 0, 0)
        poutre(b, 'bois', cadre, None, 0.040, 0.062, hors * (1, 1, s), derive * 0.92, 0.008, rng, 0.8, bouts=2)
        for q in (2, 5, 8, 11):
            rivet(b, cadre[q] + (-0.020, 0, 0), -X, 0.0105, 'laiton', np.clip(vert * 1.2, 0, 1))
        anneau(b, 'laiton', (arcasse - 0.034, 0.915, s * 0.330), X, 0.040, 0.0085, vert, 16, 6)
        rivet(b, (arcasse - 0.006, 0.956, s * 0.330), -X, 0.014, 'laiton', vert)
    planche(b, 'bois', (arcasse - 0.026, y_bas + 0.034, -T[-3, 2] - 0.01), (arcasse - 0.026, y_bas + 0.034, T[-3, 2] + 0.01), 0.072, 0.044, -X, derive * 0.85, 0.008, rng, bouts=2)
    poutre(b, 'bois', (arcasse - 0.008, y_haut + 0.012, -0.640), (arcasse - 0.008, y_haut + 0.012, 0.640), 0.060, 0.036, Y, os_ * 0.90, 0.010, rng, 0.8, bouts=2)
    signe(b, 3, 'baleine', (arcasse - 0.006, 0.872, 0), -X, 0.275, tint=(0.16, 0.34, 0.37))
    for s in (-1, 1):                                                                             # deux queues sculptées aux coins de la poupe
        g = S(np.array(1.0), np.array(0.0)) * (1, 1, s)
        poutre(b, 'bois', g + (0.012, -0.20, -s * 0.026), g + (-0.022, 0.120, -s * 0.022), 0.062, 0.062, X, derive * 0.98, 0.010, rng, 0.8, bouts=2)
        sculpture(b, 'queue', 'os', g + (-0.022, 0.100, -s * 0.022), (-1, 0, s * 0.5), Y, 0.215, np.asarray(IVOIRE) * (0.92, 0.89, 0.83), 700)
        ligature(b, g + (-0.018, 0.085, -s * 0.023), Y, 0.027, 0.050, 0.0085, 0.92, (0.032, 0.032))
    for x in (-0.78, 0.46):                                                                       # quatre cales calent la coque sur le plateau
        for s in (-1, 1):
            z1 = float(S(np.array((x - etrave) / (arcasse - etrave)), np.array(0.62))[2])
            block(b, 'bois', (x, PLAN + 0.040, s * (z1 + 0.040)), (0.15, 0.085, 0.085), derive * 0.75, turn(0, 0, 0), 0.012, 0.004, rng, 0.2)
    # au-dedans, des membrures
    for q in (0.30, 0.52, 0.74):
        fr = np.linspace(0.02, 0.62, 6)
        c = S(q + 0 * fr, fr) - dehors(q + 0 * fr, fr) * 0.030
        for s in (-1, 1):
            tube(b, 'os', c * (1, 1, s), (0.017, 0.020, 0.022), 6, flat=0.7, tint=np.asarray(IVOIRE) * 0.92, rng=rng)
    # la coque liée à ses longerons
    for s in (-1, 1):
        for x in (-0.80, 0.52):
            w = np.linspace(0, TAU, 17)
            for i in range(4):
                cord(b, np.stack([np.full(17, x + 0.022 * (i - 1.5)), 0.672 + np.sin(w) * 0.066, s * 0.46 + np.cos(w) * 0.058], 1), 0.0100, 5, 0.90 - 0.05 * (i % 2))
    r_ = roue(R, LARGE, 10, 0.090, (0.108, 0.206), 'bois', (0.88, 0.89, 0.88), vert, 'laiton', rng=rng, cloute=False)
    for k in range(6):                                                                            # jantes cousues de corde
        a = TAU * k / 6 + 0.005
        q = R - 0.012 - 0.045
        ligature(r_, (np.cos(a) * q, np.sin(a) * q, 0), (-np.sin(a), np.cos(a), 0), 0.03, 0.072, 0.0092, 0.92, (0.0465, LARGE / 2 + 0.001))
    for k in range(10):
        a = TAU * (k + 0.5) / 10
        d = np.array((math.cos(a), math.sin(a), 0))
        ligature(r_, d * 0.150, d, 0.0215, 0.036, 0.0065, 0.92)
    tournage(r_, 'os', [(0.078, 0.0), (0.082, 0.010), (0.066, 0.020), (0.060, 0.024), (0, 0.026)], (0, 0, 0.100), Z, 14, np.asarray(IVOIRE) * 0.92)
    coquille(r_, (0, -0.008, 0.122), Z, 0.122, Y, (0.98, 0.88, 0.80), fine=False)
    posee(e, r_)
    attelage(e.partie('attelage'), 3, rng)
    k = e.partie('coffre')
    k.merge(coffre_de_nacre(rng), COFFRE, yaw=-90)

    # Le toit : la cage d'une baleine, ses côtes plantées dans le plat-bord et liées à une échine de vertèbres, un filet jeté dessus.
    t = e.partie('bache')
    xs = (-0.060, 0.190, 0.435, 0.670)
    faite = lambda x: 1.715 - 0.16 * (np.asarray(x, float) - 0.25) ** 2

    def cote(x, k=0.0, bas=-0.150):
        """L'arc d'une côte au droit de x, un peu gonflé (k), du dedans de la coque au faîte."""
        _, y0, z0 = bord_de(x)
        h = float(faite(x))
        z0, y0 = float(z0), float(y0)
        return spline([(x, y0 + bas, z0 - 0.075), (x, y0 + 0.010, z0 - 0.040 + k * 0.5), (x + 0.004, y0 + (h - y0) * 0.40, z0 + 0.004 + k), (x, y0 + (h - y0) * 0.74, z0 * 0.76 + k), (x - 0.008, h - 0.020 + k * 0.7, z0 * 0.36), (x - 0.012, h + k, 0.024)], 19)

    for x in xs:
        for s in (-1, 1):
            p = cote(x) * (1, 1, s)
            tube(t, 'os', p, (0.020, 0.031, 0.032, 0.029, 0.025, 0.019), 9, flat=0.66, up=X, tint=np.asarray(IVOIRE) * (0.92, 0.905, 0.87) * rng.uniform(0.92, 1.04), rng=rng, bump=0.07, seed=int(rng.integers(99)))
            ligature(t, p[4], unit(p[5] - p[3]), 0.031, 0.055, 0.0085, 0.92)
    ech = np.linspace(-0.165, 0.80, 8)
    for i, x in enumerate(ech):
        sculpture(t, 'dorsale', 'os', (x, float(faite(x)) + 0.006, 0), X, Y, 0.150, np.asarray(IVOIRE) * (0.90, 0.87, 0.80) * rng.uniform(0.92, 1.03), 480, creux=0.35)
    # le filet, tendu sur les côtes ; des flotteurs de verre pris dedans
    nx = np.linspace(-0.115, 0.735, 17)
    N_ = []
    for x in nx:
        demi = cote(float(x), 0.026)[4:] + (0, 0.004, 0)
        c = spline(np.vstack([demi, [(x, float(faite(x)) + 0.040, 0.0)], (demi * (1, 1, -1))[::-1]]), 25)
        creux = 0.060 * min(np.abs(x - np.asarray(xs)).min() / 0.122, 1.0) ** 1.5
        c = c - unit((c - (x, 1.25, 0)) * (0, 1, 1)) * (creux * (0.35 + 0.65 * np.sin(np.linspace(0, np.pi, 25))))[:, None]
        c[:, 0] = x + 0.012 * np.sin(np.linspace(0, 9, 25) + x * 5)
        N_.append(c)
    N_ = np.stack(N_, 0)
    filet_jete(t, N_, (0.34, 0.50, 0.50), 0.88, (), rng, (True, True, True, True), 0.0090)
    for x, u_, r in ((0.065, 0.30, 0.066), (0.312, 0.67, 0.074), (0.555, 0.34, 0.060)):
        i, j = int(np.argmin(np.abs(nx - x))), int(u_ * 24)
        p = N_[i, j] + unit((N_[i, j] - (N_[i, j, 0], 1.25, 0)) * (0, 1, 1)) * (r * 0.55)
        boule(t, 'verre', p, r, (0.46, 0.80, 0.76), 14, 9)
        w = np.linspace(0, TAU, 17)
        for ax in (X, Z):
            m = np.stack([ax, Y, np.cross(ax, Y)], 1)
            cord(t, np.stack([np.sin(w) * 0, np.cos(w), np.sin(w)], 1) * r * 1.03 @ m.T + p, 0.0045, 5, 0.90)
    for i in (1, 5, 9, 13):                                                                       # flotteurs de liège au bord du filet
        for j in (0, -1):
            boule(t, 'bois', N_[i, j] + (0, -0.006, 0.012 * (1 if j == 0 else -1)), 0.032, tints(rng, (0.72, 0.58, 0.45), 0.1), 8, 5, 0.8, X)

    # La charge : barils, nasses, panier de poissons, avirons et harpons au flanc, un crabe sur la rive.
    c = e.partie('charge')
    for x, z, r, h in ((0.13, 0.225, 0.185, 0.50), (0.14, -0.215, 0.185, 0.50)):
        c.merge(tonneau(r, h, 14, 'bois', tints(rng, derive * 0.95, 0.06), 'laiton', rng, True, cercle_tint=vert), (x, PLAN, z), yaw=rng.uniform(0, 360))
    p = panier(0.190, 0.26, rng, 1.14, False, (0.90, 0.86, 0.80))
    nappe(p, 'poisson', 0.171, 0.205, (0.72, 0.80, 0.86), rng, 0.05)
    for q in range(13):
        w, d = rng.uniform(0, TAU), 0.118 * rng.random() ** 0.5
        poisson(p, (math.sin(w) * d, 0.265 + 0.030 * (1 - d / 0.19) + 0.012 * (q % 3), math.cos(w) * d), (math.cos(w * 3 + q), rng.uniform(-0.15, 0.25), math.sin(w * 3 + q)), (rng.uniform(-0.8, 0.8), 0.7, rng.uniform(-0.8, 0.8)), rng.uniform(0.17, 0.22), (0.58, 0.72, 0.80), (1.0, 1.0, 1.0), rng, 1.0, 0.02)
    c.merge(p, (0.535, PLAN, 0.0))
    nasse(c, (0.135, PLAN + 0.505, 0.00), 0.50, 0.170, rng, yaw=86)
    p2 = panier(0.115, 0.17, rng, 1.10, False, (0.86, 0.82, 0.74))                                # derrière le coffre : un panier de coquillages, une glène
    for q in range(9):
        w, d = rng.uniform(0, TAU), 0.070 * rng.random() ** 0.5
        coquille(p2, (math.sin(w) * d, 0.165 + 0.012 * (q % 3), math.cos(w) * d), unit(rng.normal(0, 0.5, 3) * (1, 0, 1) + Y), rng.uniform(0.055, 0.080), rng.normal(size=3), np.array((0.95, 0.82, 0.74)) * rng.uniform(0.85, 1.08))
    c.merge(p2, (-0.955, PLAN + 0.02, -0.30))
    coil(c, (-0.945, PLAN + 0.018, 0.285), 0.120, 6, 0.021, 0.92)
    c.merge(sac(0.105, 0.29, rng, tint=(0.70, 0.74, 0.70)), (-0.965, PLAN, 0.0), yaw=40)
    for s, z0 in ((1, 0.0),):                                                                     # deux avirons et un harpon couchés au bord
        for q in range(2):
            aviron(c, (-1.36 + 0.06 * q, 1.200 + 0.036 * q, 0.600 - 0.052 * q), (0.84, 1.330 + 0.036 * q, 0.235 - 0.050 * q), rng)
    harpon(c, (-1.26, 1.200, -0.600), (0.90, 1.345, -0.215), rng, Y, np.asarray(CLAIR) * 0.95, 0.40)
    trident(c, (-1.16, 1.235, -0.545), (0.94, 1.400, -0.165), rng, Y, np.asarray(CLAIR) * 0.90)
    crabe(c, bord_de(0.30) + (0, 0.032, 0.006), 0.075, -60, (0.62, 0.42, 0.33))
    for i, (x, z) in enumerate(((0.60, 1), (0.86, 1), (0.72, -1))):                              # des coquilles et des étoiles semées sur la coque
        tt = (x - etrave) / (arcasse - etrave)
        o, n = S(np.array(tt), np.array(0.34)) * (1, 1, z), dehors(np.array(tt), np.array(0.34)) * (1, 1, z)
        if i % 2:
            etoile(c, o + n * 0.022, 0.062, 25, n, (0.62, 0.45, 0.34))
        else:
            coquille(c, o + n * 0.020, n, 0.075, Y, (0.95, 0.84, 0.76))
    o = np.array((etrave + 0.330, 1.655, 0.0))                                                    # la lanterne de verre pend à la mâchoire
    cord(c, [o, o - (0, 0.035, 0)], 0.0060, 5, 0.92)
    c.merge(lanterne(3, 1.12, rng), o - (0, 0.030, 0))
    for s in (-1, 1):
        g = S(np.array(1.0), np.array(0.0)) * (1, 1, s) + (-0.040, 0.075, s * 0.012)
        tube(c, 'laiton', spline([g + (0.01, -0.02, 0), g + (-0.045, 0.030, s * 0.040), g + (-0.095, 0.020, s * 0.075), g + (-0.105, -0.015, s * 0.082)], 9), 0.0070, 6, tint=vert)
        c.merge(lanterne(3, 0.90, rng), g + (-0.105, -0.012, s * 0.082))
    e.salir(0.32, 0.35, (0.66, 0.60, 0.52))
    orienter(e, 90)


# --- Planche --------------------------------------------------------------------------------------------------------

CHOIX = {'numero': 133, 'element': 'Le convoi', 'boite': (1.86, 1.6, 4.65), 'choix': {
    1: {'titre': 'Le chariot ferré', 'texte': 'chêne noir bardé de fer, quatre têtes de dragon, coffre-fort enchaîné, boucliers et lances de l’escorte, étendard au corbeau', 'fait': ferre},
    2: {'titre': 'Le chariot du trésor', 'texte': 'laque rouge et or, dais de brocart à la tour, balustres, roues à rais tournés, coffre aux rubis, grelots sur le joug', 'fait': tresor},
    3: {'titre': 'La barque à roues', 'texte': 'une coque peinte sur deux roues, le toit en côtes et vertèbres de baleine, un filet et ses flotteurs de verre, coffre de nacre', 'fait': barque}}}

CHEVAL = [['horse', -0.55, -2.9, 180], ['horse', 0.55, -2.9, 180]]
GARDES = [['convoy_guard', -1.8, -2.2, 180, 1, ''], ['convoy_guard', 1.8, -2.2, 180, 2, ''], ['convoy_guard', 0, 3.0, 180, 3, '']]
SUITE = {'scene': 2, 'betes': CHEVAL}
JOUR = {'decor': 'convoi', 'scene': 2}

VUES = {
    'avant': (430, [
        {**JOUR, 'gens': GARDES, 'look': [0, 0.95, -0.9], 'half': 1.75, 'cap': 140, 'plongee': 9, 'large': 1.25, 'mot': 'sur la route'},
        {**JOUR, 'look': [0, 0.80, -0.45], 'half': 1.20, 'cap': 36, 'plongee': 12, 'large': 0.95, 'mot': 'de derrière'},
        {**JOUR, 'nuit': 1, 'look': [0, 0.95, -0.9], 'half': 1.75, 'cap': 118, 'plongee': 7, 'large': 1.0, 'mot': 'la nuit'}]),
    'rangs': [
        (760, [{'cap': 141, 'plongee': 12, 'marge': 1.02, 'large': 1.0}, {**SUITE, 'gens': [['convoy_guard', 1.25, 1.10, 180, 3, '']], 'look': [0, 1.16, -0.98], 'half': 1.80, 'cap': 134, 'plongee': 7, 'large': 1.0}]),
        (620, [{**SUITE, 'look': [0, 1.00, -0.15], 'half': 1.32, 'cap': 38, 'plongee': 12, 'large': 1.0}, {'cap': 24, 'plongee': 17, 'look': [0, 1.03, 0.80], 'half': 0.55, 'large': 1.0}]),
        (440, [{'cap': 148, 'plongee': 12, 'look': [0.30, 1.05, -1.0], 'half': 0.52, 'large': 1.0}, {'cap': 86, 'plongee': 6, 'look': [0.8, 0.80, 0.0], 'half': 0.68, 'large': 1.0},
               {'cap': 160, 'plongee': 16, 'look': [0, 0.93, -2.75], 'half': 0.62, 'large': 1.0}, {**SUITE, 'nuit': 1, 'gens': GARDES[2:], 'look': [0, 1.10, 0.35], 'half': 1.45, 'cap': 44, 'plongee': 9, 'large': 1.35}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
