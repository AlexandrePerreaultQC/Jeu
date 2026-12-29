"""96. L'âtre des maisons (home_mesh.gd, « _hearth ») : 1,5 m de large, 1,3 m de haut, 0,8 m de profond, adossé au mur (z = 0).
Foyer de 1,1 x 0,95 m, dalle de 10 cm, tablette à 1,3 m, comme aujourd'hui ; la hotte, au-dessus, reste dans la même emprise.
Le même dessin rapetisse pour les chaumières (1,1 m) et s'élargit pour le manoir et la taverne (jusqu'à 2 m).
python e96_atre.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403
from e92_lanternes import bois_a_bruler, braises, feu  # noqa: E402
from e104_taverne import os_courbe  # noqa: E402

R_, H_, P_, O_ = 0.75, 1.30, 0.80, 0.55                                                                                    # demi-largeur, hauteur, profondeur, demi-ouverture
CUIVRE = (1.0, 0.66, 0.50)


def foyer(b, rng, dalle, suie, plaque, mat='roc'):
    """La dalle, le contrecœur de briques noircies et sa plaque de fonte, les bûches en feu. plaque : (famille, motif)."""
    for k in range(3):
        block(b, mat, (-R_ + R_ * 2 * (k + 0.5) / 3, 0.045, P_ / 2 + 0.01), (R_ * 2 / 3 - 0.008, 0.11, P_ + 0.02), tints(rng, dalle, 0.06), None, 0.014, 0.004, rng, 0.5)
    m = Mur((-O_ - 0.02, 0, 0.07), (O_ + 0.02, 0, 0.07), 1.3)
    appareiller(b, m, 0.10, 1.26, rng, 0.085, (0.17, 0.24), 'roc', suie, (0.0, 0.010), 0.008, 0.008, spread=0.12, fond=(0.09, 0.08, 0.08))
    block(b, 'crepi', (0, 1.285, 0.40), (2 * O_, 0.02, 0.76), (0.05, 0.05, 0.05), None, 0.002)
    if plaque:
        P = np.array([(-0.30, 0.0), (0.30, 0.0), (0.30, 0.42), (0.20, 0.50), (0.0, 0.56), (-0.20, 0.50), (-0.30, 0.42)])
        silhouette(b, 'forge', [tuple(k) for k in P], (0, 0.12, 0.110), X, UP, 1.0, 0.030, (0.62, 0.62, 0.66))
        signe(b, plaque[0], plaque[1], (0, 0.40, 0.126), Z, 0.38, UP, (0.90, 0.90, 0.94))
    braises(b, (0, 0.105, 0.42), 0.23, rng, 24, 0.05)
    for k, (y, z, r, y1) in enumerate(((0.245, 0.33, 0.062, 3), (0.245, 0.49, 0.056, -4), (0.345, 0.41, 0.050, 6))):
        d = 0.36 - 0.03 * k
        buche(b, (-d, y, z - 0.004 * y1), (d + 0.03, y + 0.012, z + 0.006 * y1), r, rng, 1, tint=(0.66, 0.60, 0.56))
        for q in range(7):                                                                                                 # des braises courent sur le bois
            x = rng.uniform(-0.26, 0.26)
            a = rng.uniform(-1.2, 1.9)
            block(b, 'lueur', (x, y + r * 0.95 * math.sin(a), z + r * 0.95 * math.cos(a)), (0.045, 0.014, 0.020), (1.0, rng.uniform(0.30, 0.50), 0.10), turn(rng.uniform(-10, 10), 0, 0), 0.004)
    feu(b, (0.0, 0.30, 0.42), 0.46, 6.5, 2.5, 1.9)


def chenet(b, x, rng, fait, mat='forge', tint=FER, haut=0.40):
    """Un chenet : la barre qui porte les bûches, deux pieds en crosse, le montant devant ; fait(point, sens) pose sa tête."""
    poutre(b, mat, (x, 0.185, 0.17), (x, 0.185, 0.70), 0.026, 0.030, UP, tint, 0.005, rng)
    poutre(b, mat, (x, 0.10, 0.20), (x, 0.185, 0.20), 0.026, 0.026, Z, tint, 0.005, rng)
    poutre(b, mat, (x, 0.13, 0.70), (x, 0.10 + haut, 0.70), 0.036, 0.036, Z, tint, 0.007, rng)
    for sx in (-1, 1):
        tube(b, mat, Ch.spline(np.array([(x, 0.19, 0.70), (x + sx * 0.050, 0.175, 0.71), (x + sx * 0.080, 0.125, 0.72), (x + sx * 0.112, 0.112, 0.72)]), 10), (0.013, 0.012, 0.016), 7, tint=tint)
    fait(np.array((x, 0.10 + haut, 0.70)))


def chaudron(b, at, r, h, mat, tint, rng, contenu=(0.62, 0.42, 0.24), anse=True, pieds=False):
    """Un chaudron ventru, son fond en « at » ; l'anse monte jusqu'à at + h * 2."""
    tournage(b, mat, [(0.0, 0.0), (r * 0.55, 0.012), (r * 0.90, h * 0.22), (r, h * 0.48), (r * 0.94, h * 0.76), (r * 0.84, h * 0.92), (r * 0.93, h), (r * 0.80, h), (r * 0.76, h * 0.88), (0.0, h * 0.86)], at, UP, 22, tint, rng)
    c = np.asarray(at, float)
    if contenu is not None:
        tournage(b, 'glacis', [(r * 0.80, 0.0), (r * 0.4, 0.006), (0.0, 0.006)], c + UP * h * 0.875, UP, 18, contenu)
    for w in (-1, 1):
        anneau(b, mat, c + (w * r * 0.93, h * 0.92, 0), Z, 0.020, 0.006, tint, 12, 5)
    if anse:
        a = np.linspace(0, math.pi, 15)
        tube(b, 'forge', np.stack([np.cos(a) * r * 0.93, h * 0.92 + np.sin(a) * h * 0.95, 0 * a], 1) + c, 0.0075, 6, tint=FER)
    return c + UP * h * 1.87


def pincettes(b, x, z, rng, mat, tint, tete, n=3):
    """Le serviteur : un pied, une tige, le tisonnier, la pelle et la balayette pendus autour."""
    tournage(b, mat, [(0.0, 0.0), (0.115, 0.0), (0.118, 0.012), (0.060, 0.030), (0.016, 0.050), (0.011, 0.075), (0.011, 0.72), (0.0, 0.72)], (x, 0.0, z), UP, 16, tint)
    tete((x, 0.72, z))
    for k in range(n):
        a = math.radians(-60 + 60 * k * 3 / n)
        d = np.array((math.sin(a), 0, math.cos(a)))
        p = np.array((x, 0.625, z)) + d * 0.055
        tube(b, mat, [np.array((x, 0.640, z)), p], 0.006, 5, tint=tint)
        bas = p + d * 0.022 - UP * 0.50
        tube(b, mat, [p + UP * 0.02, bas], 0.0065, 6, tint=tint)
        if k == 0:
            tube(b, mat, Ch.spline(np.array([bas, bas - UP * 0.05, bas - UP * 0.055 + d * 0.035]), 7), (0.0065, 0.003), 6, tint=tint)
        elif k == 1:
            s_ = np.cross(UP, d)
            silhouette(b, mat, [(-0.045, 0.0), (-0.050, -0.10), (0.050, -0.10), (0.045, 0.0), (0.012, 0.02), (-0.012, 0.02)], bas, s_, UP, 1.0, 0.006, tint)
        else:
            gerbe(b, bas - UP * 0.10, 0.13, 0.030, rng, (0.80, 0.68, 0.48), (0.50, 0.40, 0.32), 0.0, 0.0, False)


def jambage(b, rng, x, w, z1, y0, y1, mat, tint, joint, rang=0.235, long=(0.26, 0.44), chanfrein=0.016, spread=0.07):
    """Un piédroit de pierre, du mur (z = 0) à z1 : ses deux flancs et sa face."""
    for a, z in (((x - w / 2, y0, 0.0), (x - w / 2, y0, z1)), ((x - w / 2, y0, z1), (x + w / 2, y0, z1)), ((x + w / 2, y0, z1), (x + w / 2, y0, 0.0))):
        appareiller(b, Mur(a, z, y1 - y0), 0, y1 - y0, rng, rang, long, mat, tint, (0.0, 0.010), chanfrein, 0.010, spread, fond=joint)


def bois_empile(b, x0, x1, z0, z1, rangs, rng, y=0.0, r=0.052):
    """Des bûches fendues rangées au pied de la cheminée, bout vers la pièce."""
    n = max(2, int((x1 - x0) / (2 * r)))
    for j in range(rangs):
        for k in range(n - j % 2):
            x = x0 + (x1 - x0) * (k + 0.5 + 0.5 * (j % 2)) / n
            q = r * rng.uniform(0.90, 1.02)
            buche(b, (x, y + r + j * r * 1.72, z0 + rng.uniform(0, 0.02)), (x + rng.uniform(-0.006, 0.006), y + r + j * r * 1.72, z1 + rng.uniform(-0.03, 0.03)), q, rng, 1, tint=tints(rng, (0.62, 0.57, 0.53), 0.10), fendue=bool(rng.random() < 0.5), tourne=rng.uniform(0, 360))


def hotte_de_pierre(b, rng, y0, y1, w0, w1, d0, d1, mat, tint, rang=0.20, spread=0.09, long=0.36):
    """Une hotte de pierres appareillées, plus étroite en haut."""
    n = int(round((y1 - y0) / rang))
    pf = math.atan2(d0 - d1, y1 - y0)
    for j in range(n):
        t = (j + 0.5) / n
        y, w, d = y0 + (y1 - y0) * t, w0 + (w1 - w0) * t, d0 + (d1 - d0) * t
        h = (y1 - y0) / n - 0.008
        k = max(2, int(round(2 * w / long)))
        bords = np.linspace(-w, w, k + 1) + (0 if j % 2 else w / k * 0.0)
        if j % 2 and k > 2:
            bords = np.concatenate([[-w], np.linspace(-w + w / k, w - w / k, k), [w]])
        c, s = math.cos(pf), math.sin(pf)
        M = np.stack([X, (0, c, -s), (0, s, c)], 1)
        for a, z in zip(bords[:-1], bords[1:]):
            block(b, mat, ((a + z) / 2, y, d - 0.10 + rng.uniform(-0.008, 0.008)), (z - a - 0.008, h, 0.20), tints(rng, tint, spread), M, 0.022, 0.004, rng, 0.5)
        for sx in (-1, 1):
            q = max(1, int(round((d - 0.12) / long)))
            for i in range(q):
                a, z = (d - 0.14) * i / q, (d - 0.14) * (i + 1) / q
                block(b, mat, (sx * (w - 0.09), y, (a + z) / 2), (0.18, h, z - a - 0.008), tints(rng, tint, spread), None, 0.022, 0.004, rng, 0.5)
    block(b, 'crepi', (0, (y0 + y1) / 2, 0.10), (2 * w1 - 0.1, y1 - y0, 0.2), (0.12, 0.12, 0.13), None, 0.002)


def pan_lisse(b, mat, tint, a, c, d, e_, rng, n=(15, 13), bosse=0.006):
    """Un pan d'enduit entre quatre points (en bas à gauche, en bas à droite, en haut à droite, en haut à gauche), légèrement bosselé."""
    a, c, d, e_ = (np.asarray(k, float) for k in (a, c, d, e_))
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    U, V = u[..., None], v[..., None]
    P = (a * (1 - U) + c * U) * (1 - V) + (e_ * (1 - U) + d * U) * V
    N = unit(np.cross(c - a, e_ - a))
    g = np.sin(u * 7.1 + v * 4.3 + 1) * np.sin(v * 8.7 - u * 3.1) * np.minimum(1, 6 * np.minimum(u, 1 - u)) * np.minimum(1, 6 * np.minimum(v, 1 - v))
    P = P + N * (bosse * g)[..., None]
    Nn = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    L, H = np.linalg.norm(c - a), np.linalg.norm(e_ - a)
    C = teinte(tint) * (0.90 + 0.10 * np.clip(v * 3, 0, 1) + 0.05 * g)[..., None]
    grid(b, mat, P, np.stack([(u - 0.5) * L, (1 - v) * H], -1) / np.asarray(TILE[mat]), np.clip(C, 0, 1), Nn, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N) < 0)
    return b


def clan(e):
    """L'âtre aux loups : pierre noire, poutre sculptée, chenets en dragon, chaudron à la crémaillère."""
    b, rng = e.partie('atre'), e.rng
    piece_(e, 1, lampes=(), haut=3.05, poteaux=(-4.6, -2.9, -1.55, 1.55, 2.9, 4.4))
    PI, CH, AC = np.array((0.52, 0.54, 0.60)), np.asarray(FUME) * 1.12, (0.62, 0.64, 0.70)
    foyer(b, rng, PI * 0.95, (0.66, 0.60, 0.58), (1, 'corbeau'))
    for sx in (-1, 1):
        jambage(b, rng, sx * 0.65, 0.21, P_, 0.10, 1.06, 'roc', PI, (0.17, 0.18, 0.21), chanfrein=0.020)
        frise(b, 1, 'runes', (sx * 0.65, 0.16, P_ + 0.013), (sx * 0.65, 0.78, P_ + 0.013), Z, 0.085, GRAVE[1])
        block(b, 'roc', (sx * 0.655, 0.905, P_ + 0.030), (0.20, 0.25, 0.09), PI * 0.95, None, 0.02, 0.004, rng, 0.4)
        sculpture(b, 'loup', 'roc', (sx * 0.655, 0.930, P_ + 0.045), unit((sx * 0.10, -0.06, 1)), UP, 0.365, tints(rng, PI * 1.02, 0.03), 4200)
    poutre(b, 'chene', (-0.86, 1.165, P_ - 0.085), (0.86, 1.165, P_ - 0.085), 0.24, 0.225, UP, tints(rng, CH, 0.03), 0.018, rng)                                  # la poutre
    frise_large(b, 1, 'tresse', (-0.83, 1.165, P_ + 0.037), (0.83, 1.165, P_ + 0.037), Z, 0.165, AC, 1.5)
    for sx in (-1, 1):
        bande(b, 'forge', [(sx * 0.79, 1.050, P_ + 0.030), (sx * 0.79, 1.050, P_ + 0.043), (sx * 0.79, 1.282, P_ + 0.043), (sx * 0.79, 1.282, P_ - 0.20)], [(0, -1, 0.5), (0, -0.4, 1), (0, 0.4, 1), (0, 1, 0)], 0.050, 0.007, FER, 0.002)
        poutre(b, 'chene', (sx * 0.775, 1.165, 0.02), (sx * 0.775, 1.165, P_ - 0.18), 0.12, 0.215, UP, CH * 0.95, 0.012, rng)
    planche(b, 'chene', (-0.88, H_ + 0.012, P_ / 2 + 0.03), (0.88, H_ + 0.012, P_ / 2 + 0.03), P_ + 0.10, 0.040, UP, tints(rng, CH * 1.08, 0.03), 0.012, rng)
    hotte_de_pierre(b, rng, H_ + 0.012, 3.05, 0.64, 0.40, 0.60, 0.38, 'roc', PI * 1.02, 0.205)
    # au milieu de la hotte : l'écu du clan et deux haches
    zc = 0.575
    M_ = np.array((0, 1.98, zc))
    for sx in (-1, 1):
        d = unit((sx * 0.62, 0.78, -0.12))
        hache(b, M_ - d * 0.42 + Z * 0.035, M_ + d * 0.42 + Z * 0.035, unit((sx * 0.78, -0.62, 0)), rng, 0.20, FUME, 0.015, normale=Z)
    bouclier_rond(b, M_ + Z * 0.075, unit((0, 0.14, 1)), 0.275, rng, (0.36, 0.42, 0.52), (0.20, 0.21, 0.24))
    # la crémaillère et son chaudron
    tube(b, 'forge', [(-0.56, 0.98, 0.40), (0.56, 0.98, 0.40)], 0.014, 8, tint=FER)
    haut = chaudron(b, (0.0, 0.560, 0.40), 0.155, 0.215, 'forge', (0.36, 0.36, 0.39), rng)
    chaine(b, (0.0, 0.98, 0.40), haut, 0.0, 0.040, 0.0060)
    louche(b, np.array((0.07, 0.745, 0.44)), np.array((0.17, 0.95, 0.60)), 0.024, 'chene', VIEUX, rng)

    def dragon_(p):
        x = p[0]
        sculpture(b, 'dragon', 'forge', p - UP * 0.015 - Z * 0.02, unit((x * 0.6, 0.18, 1)), UP, 0.205, (0.60, 0.61, 0.65), 1700)
        yeux(b, p - UP * 0.015 - Z * 0.02, unit((x * 0.6, 0.18, 1)), UP, 0.205, (1.0, 0.50, 0.16), 'laiton')
    for x in (-0.36, 0.36):
        chenet(b, x, rng, dragon_)
    # sur la tablette
    sculpture(b, 'crane', 'os', (-0.52, H_ + 0.030, 0.70), unit((0.35, 0, 1)), UP, tint=(0.94, 0.94, 0.92), triangles=2600, taille=2.9, grain=1.6)
    for x, h in ((-0.76, 0.13), (-0.30, 0.09), (0.74, 0.15)):
        bougie(b, (x, H_ + 0.012, 0.735), h, 0.020, ('forge', FER_CLAIR))
    corne(b, (0.28, H_ + 0.050, 0.72), unit((1, 0.05, 0.12)), 0.30, 0.034, UP, cercle=('laiton', ARGENT))
    # au pied : les bûches et le tisonnier
    pincettes(b, 0.98, 0.42, rng, 'forge', FER, lambda p: sculpture(b, 'corbeau', 'forge', np.array(p) - UP * 0.004, unit((-0.8, 0, 1)), UP, 0.15, (0.50, 0.51, 0.55), 900))


def bourgeois(e):
    """La cheminée du bourgmestre : calcaire, colonnes, hotte aux armes de la ville, chenets et chaudron de cuivre."""
    b, rng = e.partie('atre'), e.rng
    piece_(e, 2, lampes=(), haut=3.05, poteaux=(-4.6, -2.9, -1.55, 1.55, 2.9, 4.4))
    PI = np.array((0.73, 0.70, 0.67))
    foyer(b, rng, PI * 0.92, (0.80, 0.62, 0.54), (2, 'soleil'), 'taille')
    for sx in (-1, 1):
        jambage(b, rng, sx * 0.66, 0.18, 0.70, 0.10, 1.05, 'taille', PI * 0.96, PI * 0.45, chanfrein=0.012)
        colonne(b, (sx * 0.655, 0.10, P_ - 0.075), 0.95, 0.072, rng, 'taille', PI, 20, 0.0, 'simple', 0.05, None)
        block(b, 'taille', (sx * 0.655, 0.145, P_ - 0.075), (0.20, 0.09, 0.20), PI, None, 0.012)
        block(b, 'taille', (sx * 0.655, 1.030, P_ - 0.075), (0.21, 0.05, 0.21), PI, None, 0.012)
        for y in (0.42, 0.72):
            anneau(b, 'dorure', (sx * 0.655, y, P_ - 0.075), UP, 0.074, 0.008, OR, 24, 6)
    block(b, 'taille', (0, 1.150, P_ / 2 + 0.005), (1.60, 0.20, P_ + 0.01), PI, None, 0.014, 0.001, rng, 0.2)
    frise_large(b, 2, 'arcs', (-0.775, 1.150, P_ + 0.0115), (0.775, 1.150, P_ + 0.0115), Z, 0.155, DORE, 1.4)
    block(b, 'taille', (0, 1.275, P_ / 2 + 0.03), (1.70, 0.055, P_ + 0.06), PI * 1.03, None, 0.016, 0.001, rng, 0.2)
    for k in range(9):                                                                                                     # la tablette porte un petit rempart
        x = -0.80 + 1.60 * k / 8
        block(b, 'taille', (x, 1.326, P_ + 0.030), (0.095, 0.052, 0.045), tints(rng, PI * 1.02, 0.03), None, 0.007)
    for sx in (-1, 1):
        for z in (0.18, 0.40, 0.62):
            block(b, 'taille', (sx * 0.826, 1.326, z), (0.045, 0.052, 0.095), tints(rng, PI * 1.02, 0.03), None, 0.007)
    # la hotte : enduit crème, chaînes de pierre aux deux arêtes, corniche
    y0, y1, w0, w1, d0, d1 = 1.30, 3.05, 0.66, 0.40, 0.64, 0.38
    A = [np.array((sx * w, y, d)) for y, w, d in ((y0, w0, d0), (y1, w1, d1)) for sx in (-1, 1)]
    CR = (0.80, 0.76, 0.69)
    pan_lisse(b, 'crepi', CR, A[0], A[1], A[3], A[2], rng)
    pan_lisse(b, 'crepi', CR, A[1], (w0, y0, 0), (w1, y1, 0), A[3], rng)
    pan_lisse(b, 'crepi', CR, (-w0, y0, 0), A[0], A[2], (-w1, y1, 0), rng)
    for sx in (-1, 1):
        a, z = np.array((sx * w0, y0, d0)), np.array((sx * w1, y1, d1))
        u_ = unit(z - a)
        n = 11
        for k in range(n):
            c = a + (z - a) * (k + 0.5) / n
            l, p = (0.20, 0.12) if k % 2 else (0.12, 0.20)
            ex = unit(X - u_ * u_[0])
            M = np.stack([ex, u_, np.cross(ex, u_)], 1)
            block(b, 'taille', c - np.array((sx * (l / 2 - 0.015), 0, p / 2 - 0.015)), (l, np.linalg.norm(z - a) / n - 0.007, p), tints(rng, PI, 0.05), M, 0.010, 0.002, rng, 0.3)
    block(b, 'taille', (0, 1.345, 0.33), (1.38, 0.07, 0.68), PI, None, 0.018, 0.001, rng, 0.2)
    q = 0.36
    zc = d0 + (d1 - d0) * q + 0.030
    ecu(b, (0, y0 + (y1 - y0) * q + 0.02, zc), unit((0, 0.17, 1)), 0.50, 0.64, 2, 'tour')
    # le foyer : chenets de laiton, chaudron de cuivre au bout d'une potence
    def pomme_(p):
        sculpture_pomme(b, p, 0.042, 'dorure', OR)
    for x in (-0.36, 0.36):
        chenet(b, x, rng, pomme_, 'dorure', OR, 0.36)
    tube(b, 'forge', Ch.spline(np.array([(-0.50, 0.60, 0.30), (-0.50, 0.94, 0.30), (-0.44, 1.00, 0.33), (0.10, 1.00, 0.42)]), 22), 0.014, 8, tint=FER)
    tube(b, 'forge', Ch.spline(np.array([(-0.50, 0.74, 0.30), (-0.34, 0.84, 0.34), (-0.22, 0.99, 0.37)]), 12), 0.010, 7, tint=FER)
    haut = chaudron(b, (0.06, 0.575, 0.415), 0.150, 0.200, 'laiton', CUIVRE, rng, (0.80, 0.56, 0.30))
    chaine(b, (0.06, 1.00, 0.415), haut, 0.0, 0.034, 0.0050)
    # la tablette : deux gardes dorés, deux chandeliers, une cruche
    for sx in (-1, 1):
        sculpture(b, 'garde', 'dorure', (sx * 0.70, 1.302, 0.70), Z, UP, tint=OR, triangles=2600, taille=2.35)
        o = Bag()
        chandelier(o, (0, 0, 0), 2, 0.20, 0.085, 'dorure', OR, 0.10, rng, 90)
        o.lights = []
        b.merge(o, (sx * 0.40, 1.302, 0.735))
    assiette(b, (0.0, 1.302, 0.685), 0.115, 'glacis', (0.93, 0.93, 0.92), Z, (2, 'cles', (0.20, 0.30, 0.52)), 14)
    # au pied : un panier de bûches et le serviteur
    b.merge(panier(0.20, 0.24, rng, 1.12, True, (0.92, 0.84, 0.74)), (-1.02, 0, 0.42))
    for k in range(5):
        a = k * 1.3
        d = np.array((math.cos(a), 0, math.sin(a)))
        buche(b, np.array((-1.02, 0.10, 0.42)) - d * 0.05, np.array((-1.02, 0.42 + 0.03 * (k % 2), 0.42)) + d * 0.13, 0.043, rng, 1, tint=(0.70, 0.62, 0.56), fendue=k % 2 == 0)
    pincettes(b, 1.00, 0.40, rng, 'dorure', OR, lambda p: sculpture_pomme(b, np.array(p) + UP * 0.02, 0.026, 'dorure', OR))


def capitaine(e):
    """Le foyer du baleinier : hotte ronde passée à la chaux, carreaux bleus, deux mâchoires en ogive, poissons à fumer."""
    b, rng = e.partie('atre'), e.rng
    piece_(e, 3, lampes=(), haut=3.05, poteaux=(-4.6, -2.9, -1.55, 1.55, 2.9, 4.4))
    GR, CH, OS_ = np.array((0.62, 0.68, 0.72)), (0.80, 0.83, 0.84), np.array((0.88, 0.91, 0.96))
    foyer(b, rng, GR, (0.74, 0.72, 0.72), None)
    m = Mur((-R_, 0, P_ - 0.012), (R_, 0, P_ - 0.012), 1.3)
    for sx in (-1, 1):
        block(b, 'crepi', (sx * 0.65, 0.575, P_ / 2 - 0.01), (0.20, 0.95, P_ - 0.02), CH, None, 0.012)
    block(b, 'crepi', (0, 1.145, P_ / 2 - 0.01), (1.50, 0.20, P_ - 0.02), CH, None, 0.012)
    pas = 0.1875
    cases = [(sx * 0.65, 0.10 + pas * (k + 0.5)) for sx in (-1, 1) for k in range(5)] + [(-0.65 + pas * k * 1.0 * (1.30 / (7 * pas)), 1.145) for k in range(8)]
    motifs_ = ('ancre', None, 'poissons', None, 'baleine', None, 'rose', None)
    for i, (x, y) in enumerate(cases):                                                                                     # les carreaux
        k = int(round((y - 0.10) / pas + abs(x) * 3 + (x > 0)))
        if y > 1.1:
            k = i
        clair = k % 2 == 0
        l = pas - 0.008
        block(b, 'glacis', (x, y, P_ - 0.012), (l if y < 1.1 else 1.30 / 7 - 0.008, l, 0.022), tints(rng, (0.94, 0.95, 0.94) if clair else (0.40, 0.58, 0.62), 0.05), None, 0.006)
        if clair:
            signe(b, 3, motifs_[(i * 2) % 8], (x, y, P_ + 0.0005), Z, 0.135, UP, (0.20, 0.36, 0.46))
        else:
            for a in range(4):
                d = np.array((math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4), 0))
                boule(b, 'glacis', (x + d[0] * 0.075, y + d[1] * 0.075, P_ - 0.001), 0.010, (0.92, 0.94, 0.94), 7, 4)
    planche(b, 'bois', (-0.84, H_, P_ / 2 + 0.03), (0.84, H_, P_ / 2 + 0.03), P_ + 0.08, 0.050, UP, (0.80, 0.79, 0.76), 0.014, rng)                                      # la tablette : une planche de marée
    cord(b, np.array([(-0.84, H_ - 0.026, 0.02), (-0.848, H_ - 0.026, P_ + 0.055), (-0.80, H_ - 0.026, P_ + 0.076), (0.80, H_ - 0.026, P_ + 0.076), (0.848, H_ - 0.026, P_ + 0.055), (0.84, H_ - 0.026, 0.02)]), 0.014, 7, 0.95)
    # la hotte : une cloche de chaux, un rang d'écailles bleues, sa frise de vagues
    a, v = np.meshgrid(np.linspace(0, math.pi, 33), np.linspace(0, 1, 21), indexing='ij')
    prof = lambda t: np.interp(t, (0, 0.06, 0.18, 0.36, 0.58, 0.80, 1.0), (1.0, 0.985, 0.90, 0.72, 0.55, 0.47, 0.45))
    k = prof(v)
    w = 0.70 * k
    d = 0.66 * k + 0.02
    ca, sa = np.cos(a), np.sin(a)
    bos = 1 + 0.010 * np.sin(a * 5 + v * 6) * np.sin(v * 9 + 1)
    P = np.stack([-np.sign(ca) * np.abs(ca) ** 0.72 * w * bos, H_ + (3.05 - H_) * v, np.abs(sa) ** 0.72 * d * bos], -1)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    C = teinte(CH) * (0.84 + 0.16 * np.clip(v * 4, 0, 1))[..., None]
    grid(b, 'crepi', P, np.stack([np.broadcast_to(s_[:, None], v.shape), (1 - v) * 1.75], -1) / np.asarray(TILE['crepi']), np.clip(C, 0, 1), N, np.dot(np.cross(P[16, 1] - P[16, 0], P[17, 0] - P[16, 0]), N[16, 0]) < 0)
    fr = lambda t, dd: np.stack([-np.sign(ca[:, 0]) * np.abs(ca[:, 0]) ** 0.72 * 0.70 * prof(t) * 1.012, np.full(33, H_ + 1.75 * t), np.abs(sa[:, 0]) ** 0.72 * (0.66 * prof(t) + 0.02) * 1.012], 1) + unit(np.stack([-ca[:, 0], 0 * ca[:, 0], sa[:, 0]], 1)) * dd
    for t, n_, c_ in ((0.072, 25, (0.40, 0.58, 0.62)), (0.128, 24, (0.52, 0.68, 0.71)), (0.184, 23, (0.40, 0.58, 0.62))):                                                    # trois rangs d'écailles de faïence
        ligne = fr(t, 0.006)
        l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ligne, axis=0), axis=1))])
        for i in range(n_):
            s = l[-1] * (i + 0.5 + (0.5 if n_ == 23 else 0) * 0) / n_
            c = np.array([np.interp(s, l, ligne[:, j]) for j in range(3)])
            tg = unit(np.array([np.interp(min(s + 0.03, l[-1]), l, ligne[:, j]) - np.interp(max(s - 0.03, 0), l, ligne[:, j]) for j in range(3)]))
            nn = unit(np.cross(tg, UP))
            nn = nn if nn @ (c * (1, 0, 1)) > 0 else -nn
            up_ = unit(np.array(fr(t + 0.04, 0)[16]) - fr(t - 0.04, 0)[16])
            up_ = unit(UP - nn * 0.35)
            r_ = l[-1] / n_ * 0.50
            q = [(math.cos(g) * r_, math.sin(g) * r_ * 1.15) for g in np.linspace(math.pi, 2 * math.pi, 9)] + [(r_, 0.035), (-r_, 0.035)]
            silhouette(b, 'glacis', q, c, unit(np.cross(up_, nn)), up_, 1.0, 0.012, tints(rng, c_, 0.06), 0.8)
    # deux mâchoires de baleine, dressées de chaque côté, qui se croisent au-dessus
    for sx in (-1, 1):
        c = Ch.spline(np.array([(sx * 0.845, 0.0, 0.74), (sx * 0.905, 0.55, 0.755), (sx * 0.90, 1.10, 0.77), (sx * 0.78, 1.62, 0.745), (sx * 0.50, 2.08, 0.66), (sx * 0.10, 2.40, 0.55), (-sx * 0.08, 2.50, 0.52 + 0.03 * sx)]), 34)
        os_courbe(b, c, np.interp(np.linspace(0, 1, 34), (0, 0.10, 0.5, 0.85, 1), (0.088, 0.064, 0.056, 0.040, 0.016)), rng, 0.62, 12, 34, tint=tints(rng, OS_, 0.03))
        ligature(b, c[15], c[16] - c[14], 0.058, 0.07, 0.011, (0.80, 0.78, 0.72))
    ligature(b, (0, 2.445, 0.54), UP, 0.052, 0.085, 0.012, (0.80, 0.78, 0.72))
    b.merge(lampe(3, 1.10, rng), (0, 2.38, 0.60))
    # à fumer : des poissons pendus à une perche, une bouilloire de cuivre sur son trépied
    tube(b, 'bois', [(-0.56, 0.985, 0.66), (0.56, 0.985, 0.66)], 0.013, 7, tint=(0.70, 0.66, 0.60))
    for k, x in enumerate((-0.43, -0.29, -0.15, 0.17, 0.31, 0.45)):
        l = 0.29 + 0.04 * (k % 2)
        cord(b, [(x, 0.99, 0.66), (x, 0.945, 0.66)], 0.0035, 5, 0.9)
        poisson(b, (x, 0.955 - l * 0.5, 0.66), (0, 1, 0), unit((1.0 * (-1) ** k, 0, 0.55)), l, ((0.74, 0.60, 0.44), (0.66, 0.58, 0.50), (0.78, 0.66, 0.48))[k % 3], (0.92, 0.82, 0.62), rng=rng)
    for x in (-0.36, 0.36):                                                                                                # des chenets en harpons
        chenet(b, x, rng, lambda p: tournage(b, 'laiton', [(0.018, -0.01), (0.034, 0.012), (0.030, 0.045), (0.010, 0.075), (0.0, 0.082)], p, UP, 12, np.asarray(BRONZE) * 1.3), 'forge', FER, 0.26)
    # sur la tablette : une maquette, des boules de verre, une coquille
    b.merge(nef(rng, 0.34, mats=2), (-0.30, H_ + 0.036, 0.735), -8)
    for x in (-0.40, -0.22):
        block(b, 'chene', (x, H_ + 0.022, 0.735), (0.022, 0.044, 0.085), (0.62, 0.60, 0.58), None, 0.004)
    for x, r, t_ in ((0.24, 0.068, (0.52, 0.78, 0.74)), (0.37, 0.050, (0.62, 0.76, 0.62))):
        boule(b, 'verre', (x, H_ + r, 0.72), r, t_, 18, 12)
        for a_ in range(3):
            anneau(b, 'corde', (x, H_ + r, 0.72), unit((math.cos(a_ * 1.047), 0, math.sin(a_ * 1.047))), r * 1.04, 0.0042, 0.9, 22, 5)
    coquille(b, (0.56, H_ + 0.055, 0.74), unit((-0.1, 0.35, 1)), 0.10, UP, (0.94, 0.80, 0.70))
    # au pied : du bois flotté, un seau
    for k in range(7):
        x = -1.12 + 0.055 * k
        c = Ch.spline(np.array([(x, 0.05 + 0.055 * (k % 3), 0.12), (x + rng.uniform(-0.04, 0.04), 0.06 + 0.055 * (k % 3), 0.35), (x + rng.uniform(-0.05, 0.05), 0.05 + 0.05 * (k % 3), 0.66)]), 9)
        tube(b, 'bois', c, (0.022, 0.034, 0.020), 8, tint=tints(rng, (0.86, 0.85, 0.82), 0.05), rng=rng, bump=0.12)
    seau(b, (1.06, 0, 0.45), 0.13, 0.22, 'chene', (0.78, 0.78, 0.76), ('laiton', BRONZE), rng, ('glacis', (0.36, 0.52, 0.56)))


CHOIX = {'numero': 96, 'element': "L'âtre", 'boite': (1.5, 1.3, 0.8), 'choix': {
    1: {'titre': "L'âtre aux loups", 'texte': "pierre noire, têtes de loup sous la poutre tressée, chenets en dragon, chaudron", 'fait': clan},
    2: {'titre': "La cheminée du bourgmestre", 'texte': "calcaire à colonnes, hotte aux armes de la ville, gardes dorés, chaudron de cuivre", 'fait': bourgeois},
    3: {'titre': "Le foyer du baleinier", 'texte': "hotte ronde à la chaux, carreaux et écailles bleus, mâchoires en ogive, poissons à fumer", 'fait': capitaine}}}
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'atre', 'cap': 28, 'plongee': 12}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (980, [vue((0, 1.30, 0.35), 1.52, 1.36, 26, 6), vue((0, 1.30, 0.35), 1.48, 0.90, -36, 6)]),
    (720, [vue((0, 1.24, 0.35), 1.52, 1.10, 20, 5, nuit=1, clarte=2.0), vue((0.0, 0.62, 0.5), 0.64, 1.22, 8, 8), vue((0.30, 1.42, 0.5), 0.58, 0.82, 24, 9)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
