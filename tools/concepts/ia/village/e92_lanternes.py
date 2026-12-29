"""92. Les feux du village : la lanterne de porte (sa potence au mur), la torche murale, le brasero et le réverbère.
Quatre parties, chacune bâtie autour de son origine : « lanterne » et « torche » (le point du mur où elles tiennent, le mur derrière, vers -z),
« brasero » et « reverbere » (le sol) ; « mur » n'est là que pour la photo.
python e92_lanternes.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

MUR = -0.34
PLACES = {'reverbere': (-1.62, 0, 0.0), 'brasero': (-0.52, 0, 0.16), 'torche': (0.62, 1.42, MUR), 'lanterne': (1.36, 1.98, MUR)}
FEU, TACHE = 'ffa04a', 'ff9a44'


def poser(e, reverbere, brasero, torche, lanterne_, mur):
    for nom, fait in (('reverbere', reverbere), ('brasero', brasero), ('torche', torche), ('lanterne', lanterne_)):
        o = Bag()
        fait(o, e.rng)
        e.partie(nom).merge(o, PLACES[nom])
    mur(e.partie('mur'), e.rng)
    e.arret['places'] = PLACES


def feu(b, at, taille, portee=7.0, force=2.2, tache=2.6, fumee=None):
    x, y, z = at
    b.flames.append([x, y, z, taille])
    b.halos.append([x, y + 0.30 * taille, z, FEU, 1.1 * taille ** 0.5])
    b.lights.append([x, y + 0.35 * taille, z, TACHE, portee, force])
    b.pools.append([x, y, z, TACHE, tache, 0.30])
    if fumee:
        b.smokes.append([x, y + taille * 0.8, z, *fumee])


def braises(b, at, r, rng, n=26, haut=0.06):
    """Des charbons, noirs dessous, rouges entre eux."""
    charbon(b, at, r, rng, n, (0.15, 0.14, 0.15), (r * 0.18, r * 0.34), 'roc', haut)
    for k in range(int(n * 0.8)):
        a, q = rng.uniform(0, 6.28), r * np.sqrt(rng.random()) * 0.9
        k_ = r * rng.uniform(0.10, 0.20)
        block(b, 'lueur', (at[0] + np.sin(a) * q, at[1] + haut * (1 - (q / r) ** 2) + rng.uniform(-0.2, 0.6) * k_, at[2] + np.cos(a) * q), (k_ * 1.6, k_, k_ * 1.3), (1.0, rng.uniform(0.26, 0.52), 0.10), turn(*rng.uniform(0, 360, 3)), k_ * 0.3, k_ * 0.12, rng)


def bois_a_bruler(b, at, r, rng, n=5, tint=(0.50, 0.46, 0.44)):
    for k in range(n):
        a = k * 2 * np.pi / n + rng.uniform(-0.3, 0.3)
        d = np.array((np.sin(a), 0, np.cos(a)))
        buche(b, np.asarray(at) + d * r * 0.95 + Y * 0.0, np.asarray(at) - d * r * 0.20 + Y * r * rng.uniform(0.75, 1.0), r * rng.uniform(0.13, 0.17), rng, 1, tint=tint)


# --- 92.1 -------------------------------------------------------------------------------------------------------------------

F = np.asarray(FUME)


def lanterne_de_fer(k, rng):
    return lanterne(1, k, rng)


def potence_dragon(b, rng, long=0.36, k=1.65, tete=0.30):
    """Un bras de chêne qui finit en tête de dragon ; la lanterne pend de sa gueule."""
    block(b, 'forge', (0, -0.06, 0.012), (0.11, 0.42, 0.024), FER, None, 0.008)
    for y in (0.10, -0.22):
        rivet(b, (0, y, 0.024), Z, 0.014)
    poutre(b, 'chene', (0, 0.0, 0.02), (0, 0.055, long * 0.62), 0.060, 0.070, Y, F * 1.05, 0.012, rng, 0.8)
    tube(b, 'forge', spline([(0, -0.20, 0.03), (0, -0.13, long * 0.34), (0, 0.015, long * 0.52)], 9), (0.012, 0.010), 7, tint=FER)
    sculpture(b, 'dragon', 'chene', (0, 0.055, long * 0.50), (0, 0.10, 1), Y, tete, F * 1.12, 1700)
    yeux(b, (0, 0.055, long * 0.50), (0, 0.10, 1), Y, tete, (0.85, 0.32, 0.08))
    z = long * 0.50 + tete * 0.62
    chaine(b, (0, 0.02, z), (0, -0.10, z), 0.0, 0.034, 0.0045)
    b.merge(lanterne_de_fer(k, rng), (0, -0.095, z))


def lanterne_1(b, rng):
    potence_dragon(b, rng)


def torche_1(b, rng):
    block(b, 'forge', (0, -0.05, 0.010), (0.15, 0.36, 0.020), FER, None, 0.010)
    signe(b, 1, 'triquetra', (0, 0.055, 0.0205), Z, 0.12, tint=ARGENT)
    for x in (-0.055, 0.055):
        for y in (-0.21, 0.11):
            rivet(b, (x, y, 0.020), Z, 0.009)
    bas, haut = np.array((0, -0.26, 0.10)), np.array((0, 0.26, 0.24))
    d = unit(haut - bas)
    tube(b, 'chene', [bas - d * 0.06, haut], (0.020, 0.024, 0.030), 9, 5, tint=F, rng=rng)
    for q, r in ((0.22, 0.046), (0.62, 0.052)):
        p = bas + (haut - bas) * q
        anneau(b, 'forge', p, d, r * 0.75, 0.008, FER, 14, 6)
        tube(b, 'forge', [(0, p[1] - 0.01, 0.015), p - (0, 0, r * 0.72)], (0.011, 0.009), 6, tint=FER)
    fers = []
    for k in range(7):                                                                                  # la cage : sept fers en volute
        a = k * 2 * np.pi / 7
        s = unit(np.cross(d, X))
        o = X * np.sin(a) + s * np.cos(a)
        p = spline([haut - d * 0.04 + o * 0.026, haut + d * 0.03 + o * 0.085, haut + d * 0.12 + o * 0.092, haut + d * 0.19 + o * 0.128, haut + d * 0.175 + o * 0.150], 13)
        tube(b, 'forge', p, (0.0075, 0.007, 0.004), 6, tint=FER_CLAIR if k % 2 else FER)
        fers.append(o)
    for h, r in ((0.045, 0.089), (0.125, 0.094)):
        anneau(b, 'forge', haut + d * h, d, r, 0.0065, FER, 22, 6)
    tube(b, 'paille', [haut + d * 0.0, haut + d * 0.06, haut + d * 0.14], (0.045, 0.074, 0.050), 10, tint=(0.36, 0.30, 0.26), rng=rng, bump=0.2)
    braises(b, haut + d * 0.13, 0.060, rng, 9, 0.02)
    feu(b, haut + d * 0.13, 0.43, 6.5, 1.9, 0.0001, (0.40, 2.4))


def brasero_1(b, rng):
    """Une corbeille de fer sur trois pattes de loup, cerclée de runes."""
    for k in range(3):
        a = k * 2 * np.pi / 3 + np.pi / 6 * 0 + np.pi
        o = np.array((np.sin(a), 0, np.cos(a)))
        p = spline([o * 0.30 + Y * 0.80, o * 0.34 + Y * 0.60, o * 0.23 + Y * 0.36, o * 0.34 + Y * 0.10, o * 0.41 + Y * 0.035], 15)
        tube(b, 'forge', p, (0.022, 0.026, 0.022, 0.024, 0.030), 8, tint=FER, rng=rng)
        for s in (-1, 0, 1):                                                                              # les griffes
            u = np.array((np.cos(a), 0, -np.sin(a)))
            tube(b, 'forge', spline([o * 0.40 + Y * 0.045 + u * s * 0.016, o * 0.445 + Y * 0.040 + u * s * 0.036, o * 0.475 + Y * 0.008 + u * s * 0.042], 6), (0.018, 0.014, 0.004), 6, tint=FER_CLAIR)
        sculpture(b, 'loup', 'forge', o * 0.330 + Y * 0.775, o + Y * 0.15, Y, 0.17, (0.52, 0.53, 0.56), 900)
    anneau(b, 'forge', (0, 0.34, 0), Y, 0.215, 0.012, FER, 30, 7)
    tournage(b, 'forge', [(0.0, 0.52), (0.17, 0.53), (0.285, 0.62), (0.335, 0.74), (0.345, 0.76), (0.345, 0.88), (0.335, 0.885), (0.325, 0.88), (0.325, 0.76), (0.27, 0.66), (0.0, 0.62)], cotes=26, tint=np.array([teinte(FER)] * 7 + [teinte((0.22, 0.21, 0.21))] * 4))
    frise_ronde(b, 1, 'runes', lambda y: 0.3455, 0.775, 0.865, GRAVE[1], 40, 0.003)
    for k in range(12):                                                                                  # des pointes, au bord
        a = k * np.pi / 6
        o = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'forge', spline([o * 0.335 + Y * 0.87, o * 0.355 + Y * 0.95, o * (0.39 if k % 2 else 0.345) + Y * (1.02 if k % 2 else 1.06)], 7), (0.011, 0.009, 0.0025), 6, tint=FER_CLAIR if k % 2 else FER)
    braises(b, (0, 0.80, 0), 0.30, rng, 34, 0.08)
    bois_a_bruler(b, (0, 0.86, 0), 0.26, rng)
    feu(b, (0, 0.90, 0), 0.86, 9.0, 2.6, 3.0, (0.7, 4.4))


def reverbere_1(b, rng):
    for k in range(6):                                                                                   # un cairn cale le poteau
        a = k * np.pi / 3 + rng.uniform(-0.2, 0.2)
        block(b, 'roc', (np.sin(a) * 0.19, 0.07, np.cos(a) * 0.19), (0.24, 0.19, 0.19), tints(rng, (0.80, 0.80, 0.83), 0.12), turn(np.degrees(a), rng.uniform(-8, 8), rng.uniform(-10, 10)), 0.055, 0.012, rng, 0.8)
    for k in range(4):
        a = k * np.pi / 2 + 0.4 + rng.uniform(-0.2, 0.2)
        block(b, 'roc', (np.sin(a) * 0.13, 0.21, np.cos(a) * 0.13), (0.20, 0.13, 0.15), tints(rng, (0.80, 0.80, 0.83), 0.12), turn(np.degrees(a), rng.uniform(-8, 8), rng.uniform(-10, 10)), 0.045, 0.010, rng, 0.8)
    poutre(b, 'chene', (0, -0.2, 0), (0, 2.48, 0), 0.135, 0.135, Z, F, 0.022, rng, 0.6, scale=None)
    for s, z in ((1, 0.0685), (-1, -0.0685)):
        frise(b, 1, 'tresse', (0, 2.02, z), (0, 0.62, z), (0, 0, s), 0.095, GRAVE[1])
    q = np.array([(-0.069, 0.069), (0.069, 0.069), (0.069, -0.069), (-0.069, -0.069), (-0.069, 0.069)])
    for y in (0.52, 2.12):
        bande(b, 'forge', np.stack([q[:, 0], np.full(5, y), q[:, 1]], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.050, 0.006, FER, caps=False)
    poutre(b, 'chene', (-0.10, 2.40, 0), (0.42, 2.40, 0), 0.080, 0.095, Y, F, 0.014, rng, bouts=1)
    poutre(b, 'chene', (0.05, 2.05, 0), (0.32, 2.36, 0), 0.060, 0.060, Z, F * 0.95, 0.010, rng, courbe=0.03)
    sculpture(b, 'dragon', 'chene', (0.36, 2.41, 0), (1, 0.18, 0), Y, 0.38, F * 1.12, 1700)
    yeux(b, (0.36, 2.41, 0), (1, 0.18, 0), Y, 0.38, (0.85, 0.32, 0.08))
    chaine(b, (0.46, 2.36, 0), (0.46, 2.20, 0), 0.0, 0.036, 0.005)
    b.merge(lanterne_de_fer(1.9, rng), (0.46, 2.21, 0))
    sculpture(b, 'corbeau', 'forge', (0.0, 2.485, 0.0), (0.4, 0, 1), Y, 0.36, (0.30, 0.31, 0.35))


def mur_1(b, rng):
    for k in range(9):
        grume(b, (0.18, 0.13 + 0.262 * k, MUR - 0.13), (1.86, 0.13 + 0.262 * k, MUR - 0.13), 0.133, rng, 'chene', np.asarray(VIEUX) * 1.02, noeuds=0, mousse=0.0, courbe=0.0, bout_tint=(0.78, 0.74, 0.70))


def brumes(e):
    poser(e, reverbere_1, brasero_1, torche_1, lanterne_1, mur_1)
    e.salir(0.20, 0.45, (0.64, 0.62, 0.54))


# --- 92.2 -------------------------------------------------------------------------------------------------------------------

M = np.asarray(MIEL)
CREME = np.array((0.88, 0.84, 0.76))


def lanterne_du_bourg(k=1.0, rng=None):
    """Grande lanterne de laiton à six vitres, couronnée d'un rempart ; l'origine à son anneau, 0,52 m de haut."""
    b = Bag()
    n, r = 6, 0.105
    a = np.arange(n + 1) * 2 * np.pi / n
    A = lambda rr, y: np.stack([np.sin(a) * rr, np.full(n + 1, y), np.cos(a) * rr], 1)
    P = np.stack([A(r, -0.17), A(r * 0.86, -0.44)], 1)
    for i in range(n):                                                                                   # les vitres, ambre et rouge
        c = (1.0, 0.72, 0.34) if i % 3 else (1.0, 0.47, 0.20)
        sheet(b, 'lueur', P[i:i + 2], c, normals=np.repeat(unit(P[i:i + 1] + P[i + 1:i + 2]) * (1, 0, 1), 2, 0))
        tube(b, 'laiton', [P[i, 0], P[i, 1]], 0.0075, 6, tint=OR)
        m = (P[i, 0] + P[i + 1, 0]) / 2
        u = unit(P[i + 1, 0] - P[i, 0])
        for q in (-0.6, 0.0, 0.6):
            block(b, 'laiton', m + u * q * r * 0.50 + Y * 0.030, (0.026, 0.038, 0.012), OR, np.stack([u, Y, unit(m * (1, 0, 1))], 1), 0.003)
    lathe(b, 'laiton', [(0, -0.49), (0.020, -0.485), (0.026, -0.470), (r * 0.60, -0.462), (r * 1.02, -0.450), (r * 1.02, -0.434), (0, -0.432)], n, tint=OR, facets=True)
    lathe(b, 'laiton', [(0, -0.176), (r * 1.18, -0.176), (r * 1.18, -0.156), (r * 1.02, -0.150), (r * 0.62, -0.085), (r * 0.34, -0.070), (r * 0.34, -0.045), (0.012, -0.030), (0, -0.028)], n, tint=OR, facets=True)
    anneau(b, 'laiton', (0, -0.014, 0), Z, 0.020, 0.005, OR, 14, 6)
    b.halos.append([0, -0.31, 0, FEU, 0.85])
    b.lights.append([0, -0.31, 0, TACHE, 6.5, 1.9])
    b.pools.append([0, -0.31, 0, TACHE, 2.6, 0.28])
    return b if k == 1.0 else Bag().merge(b, scale=k)


def volute(b, a0, r0, r1, tours, centre, plan, fil=0.010, sens=1, mat='laiton', tint=OR, n=22):
    t = np.linspace(0, 1, n)
    r = r0 + (r1 - r0) * t
    q = np.radians(a0) + sens * t * tours * 2 * np.pi
    p = np.asarray(centre, float) + np.outer(np.cos(q) * r, plan[0]) + np.outer(np.sin(q) * r, plan[1])
    tube(b, mat, p, (fil, fil * 0.55), 7, tint=tint)
    return p[0]


def lanterne_2(b, rng):
    block(b, 'laiton', (0, -0.04, 0.009), (0.10, 0.44, 0.018), OR, None, 0.006)
    signe(b, 2, 'tour', (0, 0.10, 0.0185), Z, 0.10, tint=(0.44, 0.09, 0.07))
    for y in (0.165, -0.245):
        rivet(b, (0, y, 0.018), Z, 0.011, 'laiton', VIEIL_OR)
    tube(b, 'laiton', spline([(0, -0.20, 0.018), (0, -0.05, 0.10), (0, 0.10, 0.20), (0, 0.12, 0.30), (0, 0.055, 0.345), (0, 0.030, 0.310)], 19), (0.013, 0.012, 0.007), 8, tint=OR)
    volute(b, 90, 0.075, 0.018, 1.3, (0, 0.028, 0.115), (Z, Y), 0.009, 1)
    tube(b, 'laiton', [(0, 0.115, 0.018), (0, 0.105, 0.19)], 0.008, 6, tint=OR)
    b.merge(lanterne_du_bourg(0.86, rng), (0, 0.112, 0.285))


def torche_2(b, rng):
    block(b, 'laiton', (0, -0.04, 0.009), (0.14, 0.34, 0.018), OR, None, 0.008)
    signe(b, 2, 'soleil', (0, 0.05, 0.0185), Z, 0.12, tint=(0.44, 0.09, 0.07))
    bas, haut = np.array((0, -0.27, 0.11)), np.array((0, 0.24, 0.235))
    d = unit(haut - bas)
    L = np.linalg.norm(haut - bas)
    m = vers(d)
    o = Bag()
    tournage(o, 'laiton', [(0, -0.05), (0.012, -0.045), (0.020, -0.02), (0.012, 0.0), (0.018, 0.015)], cotes=12, tint=OR)
    tournage(o, 'basane', [(0.018, 0.015), (0.022, 0.10), (0.020, 0.24)], cotes=12, tint=CUIR_ROUGE)
    for y in np.linspace(0.04, 0.22, 7):
        tournage(o, 'laiton', [(0.020, y - 0.003), (0.024, y), (0.020, y + 0.003)], cotes=12, tint=OR)
    tournage(o, 'laiton', [(0.020, 0.24), (0.034, 0.25), (0.022, 0.27), (0.030, 0.34), (0.052, L - 0.03), (0.078, L + 0.07), (0.088, L + 0.12), (0.098, L + 0.125), (0.098, L + 0.150), (0.082, L + 0.150), (0.066, L + 0.06), (0, L + 0.05)], cotes=20, tint=np.array([teinte(OR)] * 9 + [teinte((0.30, 0.26, 0.24))] * 3))
    frise_ronde(o, 2, 'arcs', lambda y: np.interp(y, (0.34, L - 0.03, L + 0.07), (0.030, 0.052, 0.078)) + 0.001, L - 0.045, L + 0.055, GRAVE[2], 22, 0.002)
    for k in range(10):
        a = k * np.pi / 5
        block(o, 'laiton', (np.sin(a) * 0.092, L + 0.165, np.cos(a) * 0.092), (0.030, 0.034, 0.012), OR, turn(np.degrees(a)), 0.003)
    braises(o, (0, L + 0.105, 0), 0.066, rng, 12, 0.035)
    b.merge(o, bas, matrix=m)
    for q in (0.18, 0.60):
        p = bas + (haut - bas) * q
        tube(b, 'laiton', [(0, p[1] - 0.01, 0.012), p], 0.010, 7, tint=OR)
        anneau(b, 'laiton', p, d, 0.027 if q < 0.5 else 0.036, 0.008, OR, 16, 6)
    feu(b, haut + d * 0.14, 0.43, 6.5, 1.9, 0.0001, (0.40, 2.4))


def brasero_2(b, rng):
    """Une vasque de laiton crénelée sur un balustre de pierre."""
    block(b, 'taille', (0, 0.06, 0), (0.56, 0.14, 0.56), CREME * 0.92, None, 0.018)
    tournage(b, 'taille', [(0.235, 0.13), (0.235, 0.18), (0.16, 0.22), (0.115, 0.28), (0.165, 0.44), (0.160, 0.52), (0.10, 0.62), (0.10, 0.65), (0.17, 0.70), (0.17, 0.74), (0, 0.74)], cotes=20, tint=CREME)
    for y, r in ((0.285, 0.119), (0.635, 0.104)):
        tournage(b, 'laiton', [(r - 0.012, y - 0.020), (r, y - 0.014), (r, y + 0.014), (r - 0.012, y + 0.020)], cotes=20, tint=OR)
    tournage(b, 'laiton', [(0.0, 0.735), (0.14, 0.74), (0.27, 0.80), (0.345, 0.90), (0.360, 0.925), (0.375, 0.93), (0.375, 0.99), (0.360, 0.995), (0.335, 0.985), (0.325, 0.92), (0.24, 0.84), (0.0, 0.81)], cotes=28, tint=np.array([teinte(OR)] * 8 + [teinte((0.30, 0.26, 0.24))] * 4))
    frise_ronde(b, 2, 'rosettes', lambda y: 0.3755, 0.935, 0.987, GRAVE[2], 44, 0.002)
    for k in range(16):
        a = (k + 0.5) * np.pi / 8
        block(b, 'laiton', (np.sin(a) * 0.360, 1.018, np.cos(a) * 0.360), (0.070, 0.058, 0.024), OR, turn(np.degrees(a)), 0.005)
    for k in range(4):                                                                                   # quatre boucliers, quatre anneaux
        a = k * np.pi / 2
        o = np.array((np.sin(a), 0, np.cos(a)))
        signe_rond(b, 2, ('tour', 'cles', 'soleil', 'balance')[k], 0.166, 0.47, 0.17, np.degrees(a), (0.50, 0.10, 0.08), 0.003)
        a += np.pi / 4
        o = np.array((np.sin(a), 0, np.cos(a)))
        anneau(b, 'laiton', o * 0.36 + Y * 0.855, unit(np.cross(o, Y)) * 0.5 + o, 0.042, 0.0075, OR, 16, 6)
    braises(b, (0, 0.925, 0), 0.315, rng, 36, 0.09)
    bois_a_bruler(b, (0, 0.98, 0), 0.26, rng)
    feu(b, (0, 1.02, 0), 0.86, 9.0, 2.6, 3.0, (0.7, 4.4))


def reverbere_2(b, rng):
    block(b, 'taille', (0, 0.10, 0), (0.42, 0.24, 0.42), CREME * 0.94, None, 0.022)
    block(b, 'taille', (0, 0.25, 0), (0.32, 0.08, 0.32), CREME, None, 0.018)
    tournage(b, 'chene', [(0.090, 0.28), (0.090, 0.36), (0.058, 0.41), (0.052, 0.50), (0.078, 0.78), (0.074, 0.98), (0.050, 1.42), (0.048, 1.50), (0.060, 1.54), (0.060, 1.60), (0.046, 1.64), (0.042, 2.10), (0.066, 2.16), (0.066, 2.24), (0.040, 2.28), (0.034, 2.50)], cotes=16, tint=M, rng=rng)
    for y, r in ((0.455, 0.059), (1.46, 0.055), (1.57, 0.066), (2.20, 0.072)):
        tournage(b, 'laiton', [(r - 0.012, y - 0.022), (r, y - 0.016), (r, y + 0.016), (r - 0.012, y + 0.022)], cotes=16, tint=OR)
    sculpture_pomme(b, (0, 2.49, 0), 0.052)
    for s in (-1, 1):
        d = np.array((s, 0, 0))
        tube(b, 'laiton', spline([d * 0.05 + Y * 1.98, d * 0.16 + Y * 2.12, d * 0.30 + Y * 2.34, d * 0.44 + Y * 2.36, d * 0.485 + Y * 2.29, d * 0.445 + Y * 2.265], 19), (0.014, 0.013, 0.008), 8, tint=OR)
        volute(b, 90, 0.085, 0.020, 1.3, d * 0.175 + Y * 2.255, (d, Y), 0.0095, 1)
        b.merge(lanterne_du_bourg(1.0, rng), d * 0.425 + Y * 2.345)
    ecu(b, (0, 1.18, 0.058), Z, 0.24, 0.30, 2, 'tour')


def mur_2(b, rng):
    T = np.array((0.52, 0.47, 0.44))
    for k in range(4):                                                                                     # soubassement de pierre, colombage et chaux
        for j in range(2):
            block(b, 'taille', (0.20 + 0.42 * k + 0.21 + 0.0 * j, 0.10 + 0.21 * j, MUR - 0.09), (0.412, 0.202, 0.24), tints(rng, CREME * 0.95, 0.08), None, 0.014)
    P = np.array([[(0.22, 2.40, MUR - 0.02), (0.22, 0.44, MUR - 0.02)], [(1.84, 2.40, MUR - 0.02), (1.84, 0.44, MUR - 0.02)]])
    U, W = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing='ij')
    G = P[0, 0] + (P[1, 0] - P[0, 0]) * U[..., None] + (P[0, 1] - P[0, 0]) * W[..., None]
    sheet(b, 'crepi', G, (0.96, 0.92, 0.83))
    for x in (0.27, 1.02, 1.79):
        poutre(b, 'chene', (x, 0.44, MUR - 0.045), (x, 2.40, MUR - 0.045), 0.13, 0.10, Z, tints(rng, T, 0.06), 0.012, rng)
    for y in (0.48, 1.06, 2.36):
        poutre(b, 'chene', (0.20, y, MUR - 0.048), (1.86, y, MUR - 0.048), 0.10, 0.12, Y, tints(rng, T, 0.06), 0.012, rng, bouts=1)
    poutre(b, 'chene', (1.09, 0.56, MUR - 0.050), (1.72, 0.98, MUR - 0.050), 0.09, 0.09, Y, T, 0.010, rng)


def bourg(e):
    poser(e, reverbere_2, brasero_2, torche_2, lanterne_2, mur_2)
    e.salir(0.16, 0.30)


# --- 92.3 -------------------------------------------------------------------------------------------------------------------

D = np.asarray(DERIVE)


def lanterne_3(b, rng):
    planche(b, 'bois', (0, -0.24, 0.022), (0, 0.18, 0.022), 0.12, 0.022, Z, D, 0.004, rng)
    for y in (0.13, -0.19):
        rivet(b, (0, y, 0.022), Z, 0.012, 'laiton', BRONZE)
    tube(b, 'os', spline([(0, -0.17, 0.020), (0, -0.02, 0.09), (0, 0.10, 0.20), (0, 0.12, 0.30), (0, 0.05, 0.37)], 17), (0.034, 0.030, 0.026, 0.020, 0.010), 9, flat=0.8, tint=IVOIRE, rng=rng, bump=0.05, seed=2)
    for y, z in ((-0.13, 0.038), (-0.05, 0.075)):
        ligature(b, (0, y, z), (0, 0.8, 0.5), 0.034, 0.05, 0.009, 0.95)
    b.merge(lanterne(3, 1.75, rng), (0, 0.075, 0.325))


def torche_3(b, rng):
    planche(b, 'bois', (0, -0.22, 0.020), (0, 0.13, 0.020), 0.15, 0.020, Z, D, 0.004, rng)
    signe(b, 3, 'poissons', (0, 0.065, 0.0205), Z, 0.12, tint=(0.20, 0.34, 0.44))
    bas, haut = np.array((0, -0.30, 0.10)), np.array((0, 0.24, 0.235))
    d = unit(haut - bas)
    corne(b, haut + d * 0.06, -d, 0.46, 0.062, Z, 'os', (0.56, 0.50, 0.44), (0.20, 0.18, 0.17), ('laiton', BRONZE), True)
    for q, r in ((0.40, 0.050), (0.78, 0.066)):
        p = bas + (haut - bas) * q
        anneau(b, 'laiton', p + (0, 0, 0.006), d, r, 0.009, BRONZE, 18, 6)
        tube(b, 'laiton', [(0, p[1] - 0.01, 0.018), p - (0, 0, r * 0.9)], 0.011, 7, tint=BRONZE)
    for k in range(7):                                                                                    # des éclats de bois flotté liés, trempés d'huile
        a = k * 2 * np.pi / 7
        o = X * np.sin(a) + unit(np.cross(d, X)) * np.cos(a)
        tube(b, 'bois', [haut + d * 0.02 + o * 0.022, haut + d * (0.16 + 0.03 * (k % 3)) + o * 0.042], (0.017, 0.012), 6, tint=tints(rng, (0.40, 0.38, 0.37), 0.12), rng=rng)
    ligature(b, haut + d * 0.115, d, 0.050, 0.035, 0.008, 0.62)
    braises(b, haut + d * 0.165, 0.052, rng, 8, 0.02)
    feu(b, haut + d * 0.165, 0.43, 6.5, 1.9, 0.0001, (0.40, 2.4))


def brasero_3(b, rng):
    """Un chaudron de bronze pendu dans trois côtes de baleine."""
    for k in range(3):
        a = k * 2 * np.pi / 3 + np.pi
        o = np.array((np.sin(a), 0, np.cos(a)))
        p = spline([o * 0.47 + Y * -0.02, o * 0.36 + Y * 0.30, o * 0.33 + Y * 0.62, o * 0.42 + Y * 0.94, o * 0.60 + Y * 1.17], 17)
        tube(b, 'os', p, (0.050, 0.047, 0.044, 0.036, 0.016), 10, flat=0.8, tint=IVOIRE, rng=rng, bump=0.05, seed=int(11 + k))
        ligature(b, o * 0.335 + Y * 0.53, Y, 0.050, 0.07, 0.011, 0.95)
        for s in (-1, 1):
            u = np.array((np.cos(a), 0, -np.sin(a)))
            cord(b, [o * 0.335 + Y * 0.53, o * 0.17 + u * s * 0.20 + Y * 0.525], 0.012, 6, 0.95)
        anneau(b, 'laiton', o * 0.352 + Y * 0.775, np.cross(o, Y), 0.036, 0.008, BRONZE, 14, 6)
        ligature(b, o * 0.372 + Y * 0.80, o * 0.3 + Y, 0.045, 0.05, 0.010, 0.95)
    V_ = np.array((0.60, 0.74, 0.80))
    tournage(b, 'laiton', [(0.0, 0.44), (0.15, 0.45), (0.27, 0.53), (0.325, 0.66), (0.315, 0.78), (0.335, 0.80), (0.345, 0.815), (0.345, 0.845), (0.325, 0.850), (0.300, 0.83), (0.295, 0.70), (0.20, 0.56), (0.0, 0.52)], cotes=26, tint=np.array([V_] * 8 + [np.array((0.28, 0.27, 0.27))] * 5))
    frise_ronde(b, 3, 'vagues', lambda y: np.interp(y, (0.53, 0.66, 0.78), (0.27, 0.325, 0.315)) + 0.001, 0.620, 0.735, (0.70, 0.80, 0.80), 40, 0.003)
    braises(b, (0, 0.765, 0), 0.275, rng, 32, 0.08)
    for k in range(6):
        a = k * np.pi / 3 + rng.uniform(-0.3, 0.3)
        o = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'bois', [o * 0.24 + Y * 0.80, -o * 0.04 + Y * 1.03], (0.030, 0.022), 7, tint=tints(rng, D * 0.75, 0.12), rng=rng)
    feu(b, (0, 0.86, 0), 0.86, 9.0, 2.6, 3.0, (0.7, 4.4))


def reverbere_3(b, rng):
    for k in range(9):
        a = k * 2 * np.pi / 9
        r = 0.20 + 0.03 * (k % 2)
        block(b, 'roc', (np.sin(a) * r, 0.05, np.cos(a) * r), (0.17, 0.15, 0.15), tints(rng, (0.80, 0.83, 0.84), 0.14), turn(np.degrees(a), rng.uniform(-9, 9), rng.uniform(-9, 9)), 0.050, 0.010, rng, 0.9)
    tube(b, 'bois', spline([(0, -0.2, 0), (0.012, 0.8, 0.0), (-0.012, 1.7, 0.0), (0.0, 2.62, 0.0)], 13), (0.090, 0.076, 0.064, 0.048), 11, tint=D, rng=rng, bump=0.05, seed=5)
    tournage(b, 'laiton', [(0.050, 2.60), (0.062, 2.61), (0.062, 2.65), (0.03, 2.68), (0, 2.685)], cotes=12, tint=(0.60, 0.74, 0.80))
    p = spline([(-0.62, 2.18, 0.03), (-0.3, 2.36, 0.04), (0.0, 2.41, 0.045), (0.3, 2.36, 0.04), (0.62, 2.18, 0.03)], 17)
    tube(b, 'os', p, (0.018, 0.034, 0.040, 0.034, 0.018), 9, flat=0.85, tint=IVOIRE, rng=rng, bump=0.05, seed=4)
    ligature(b, (0, 2.40, 0.02), Y, 0.082, 0.10, 0.012, 0.95)
    for x, y, k in ((-0.56, 2.235, 1.9), (0.56, 2.235, 1.9), (0.27, 2.345, 1.35)):
        b.merge(lanterne(3, k, rng), (x, y, 0.035))
    ligature(b, (0, 1.12, 0), Y, 0.075, 0.24, 0.016, 0.95)
    ligature(b, (0, 0.34, 0), Y, 0.086, 0.12, 0.016, 0.92)
    bouee(b, (0.02, 1.36, 0.12), 0.085, 0.21, ((0.60, 0.17, 0.14), (0.92, 0.91, 0.86)), -Y + Z * 0.1)
    bouee(b, (0.10, 1.30, 0.10), 0.070, 0.18, ((0.22, 0.38, 0.47), (0.92, 0.91, 0.86)), -Y + X * 0.2 + Z * 0.1)
    cord(b, spline([(0.02, 1.40, 0.10), (0.0, 1.60, 0.075), (0, 1.70, 0.07)], 7), 0.009, 5, 0.95)
    etoile(b, (0, 0.80, 0.078), 0.060, 10, Z)


def mur_3(b, rng):
    for k in range(13):
        c = (0.27, 0.45, 0.56) if k < 10 else (0.92, 0.91, 0.88)
        planche(b, 'bois', (0.20, 0.10 + 0.185 * k, MUR - 0.004), (1.86, 0.10 + 0.185 * k, MUR - 0.004), 0.200, 0.030, unit((0, 0.10, 1)), tints(rng, c, 0.07), 0.005, rng, use=0.8)
    for x in (0.20, 1.86):
        poutre(b, 'bois', (x, 0.0, MUR - 0.02), (x, 2.48, MUR - 0.02), 0.12, 0.12, Z, (0.92, 0.91, 0.88), 0.012, rng, 0.8)
    poutre(b, 'bois', (0.12, 2.50, MUR - 0.02), (1.94, 2.50, MUR - 0.02), 0.14, 0.10, Y, (0.92, 0.91, 0.88), 0.012, rng, 0.8)


def greves(e):
    poser(e, reverbere_3, brasero_3, torche_3, lanterne_3, mur_3)
    e.salir(0.16, 0.30, (0.66, 0.62, 0.54))


CHOIX = {'numero': 92, 'element': "Lanternes, torches et brasero", 'boite': (4.2, 2.8, 1.4), 'choix': {
    1: {'titre': 'Les feux des brumes', 'texte': "lanternes de fer dans des gueules de dragon, corbeille à têtes de loup cerclée de runes", 'fait': brumes},
    2: {'titre': 'Les feux du bourg', 'texte': "lanternes de laiton crénelées à vitres d'ambre et de rouge, vasque aux quatre emblèmes", 'fait': bourg},
    3: {'titre': 'Les feux de grève', 'texte': "flotteurs de verre, corne à huile, chaudron de bronze dans trois côtes de baleine", 'fait': greves}}}

VUES = {'jeu': {'decor': 'lanternes', 'cap': 20, 'plongee': 8}, 'groupe': [('r0_1', 1.0)], 'groupe_haut': 380, 'rangs': [
    (680, [{'cap': 14, 'plongee': 8, 'marge': 1.02, 'large': 1.0}, {'scene': 1, 'nuit': 1, 'cap': -10, 'plongee': 5, 'look': [0.06, 1.34, 0], 'half': 1.46, 'gens': [['villager', -1.06, -0.62, 62, 3, '']], 'large': 1.16}]),
    (440, [{'cap': 34, 'plongee': 4, 'look': [1.36, 1.92, -0.08], 'half': 0.36, 'large': 1.0}, {'cap': 34, 'plongee': 8, 'look': [0.62, 1.54, -0.1], 'half': 0.44, 'large': 1.0},
           {'cap': 14, 'plongee': 20, 'look': [-0.52, 0.72, 0.16], 'half': 0.72, 'large': 1.0, 'sans': ['reverbere']}, {'cap': 20, 'plongee': 2, 'look': [-1.50, 2.10, 0], 'half': 0.66, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
