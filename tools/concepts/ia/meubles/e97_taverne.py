"""97. Le comptoir et l'estrade de la taverne (home_mesh.gd, « counter » et « _stage »).
Comptoir : 3,4 m de long, 1,05 m de haut, 0,6 m de profond, le plateau dépasse de 12 cm côté clients (ici vers +z).
Estrade : 3,4 x 0,25 x 1,4 m contre un mur, la tenture derrière le musicien, une lanterne à chaque coin du fond.
Chacun sa partie, bâtie autour de son milieu ; les tonneaux du fond ne sont là que pour la photo (élément 83).
python e97_taverne.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403
from e104_taverne import luth, os_courbe  # noqa: E402

LC, HC, PC = 1.70, 1.05, 0.30                                                                                              # comptoir : demi-longueur, hauteur, demi-profondeur
LE, HE, PE = 1.70, 0.25, 1.40                                                                                              # estrade
OU_C, OU_E = np.array((-2.85, 0, 1.75)), np.array((2.75, 0, 0.02))
SALLE = dict(x0=-7.2, x1=7.2, z1=5.6, haut=3.05, poteaux=(-6.2, -4.75, -0.75, 0.72, 4.80, 6.4))


def monter(e, comptoir, estrade):
    c, s = Bag(), Bag()
    comptoir(c)
    estrade(s)
    e.partie('comptoir').merge(c, OU_C)
    e.partie('estrade').merge(s, OU_E)
    e.arret['places'] = {'comptoir': [float(k) for k in OU_C], 'estrade': [float(k) for k in OU_E]}


def tonneaux_du_fond(e, tint, cercles, bois, mat, cannelle):
    """Le mur derrière le comptoir : trois fûts couchés sur un râtelier, leurs cannelles, des chopes pendues."""
    s, rng = e.partie('salle'), np.random.default_rng(7)
    M = np.stack([X, Z, -UP], 1)
    for x in (-1.45, -0.48, 0.48, 1.45):
        for z in (0.10, 0.62):
            poutre(s, mat, (OU_C[0] + x, 0, z), (OU_C[0] + x, 1.32, z), 0.085, 0.085, Z, tints(rng, bois, 0.05), 0.010, rng)
    for z in (0.10, 0.62):
        poutre(s, mat, (OU_C[0] - 1.58, 1.35, z), (OU_C[0] + 1.58, 1.35, z), 0.10, 0.10, UP, tints(rng, bois, 0.05), 0.012, rng)
    for x in (-0.965, 0.0, 0.965):
        t = tonneau(0.325, 0.74, 16, 'chene', tint, cercles, rng, dessus=True)
        s.merge(t, OU_C + (x, 1.70, -1.75 + 0.03), matrix=M)
        robinet(s, OU_C + (x, 1.505, -1.75 + 0.76), Z, *cannelle, 1.5)
        for sx in (-1, 1):
            block(s, mat, OU_C + (x + sx * 0.25, 1.435, -1.75 + 0.36), (0.10, 0.09, 0.62), tints(rng, bois, 0.05), turn(0, 0, sx * 22), 0.012)
    for k in range(9):
        x = -1.36 + 2.72 * k / 8
        tube(s, 'forge', [OU_C + (x, 1.30, -1.75 + 0.66), OU_C + (x, 1.255, -1.75 + 0.675), OU_C + (x, 1.250, -1.75 + 0.70)], 0.005, 5, tint=FER)


def tabouret(b, at, h, r, bois, rng, mat='chene', pieds=3, dessus=None):
    x, y, z = at
    tournage(b, mat, [(0.0, h - 0.045), (r * 0.92, h - 0.045), (r, h - 0.035), (r, h - 0.010), (r * 0.94, h), (0.0, h)], at, UP, 20, bois, rng)
    for k in range(pieds):
        a = 2 * math.pi * (k + 0.25) / pieds
        d = np.array((math.sin(a), 0, math.cos(a)))
        tube(b, mat, [np.array(at) + UP * (h - 0.04) + d * r * 0.55, np.array(at) + d * r * 0.98], (0.019, 0.023, 0.017), 8, tint=np.asarray(bois) * 0.95, rng=rng)
    if dessus:
        dessus(np.array((x, y + h, z)))


def tenture(b, x0, x1, haut_y, bas_y, z, mat, tint, rng, embleme=None, plis=4, ample=0.030, galon=None, frange=None, creux=0.0):
    """Une étoffe pendue à plat, qui ondule à peine ; embleme : (famille, motif, taille, hauteur du milieu, teinte), cousu dessus."""
    ph = rng.uniform(0, 6.28, 2)

    def S(u, v):
        w = 0.35 + 0.65 * v
        return np.stack([x0 + (x1 - x0) * u, haut_y + (bas_y - haut_y) * v + 0 * u, z + ample * w * (np.sin(u * plis * 2 * math.pi + ph[0]) + 0.35 * np.sin(u * plis * 4.4 * math.pi + ph[1] + v)) + creux * np.sin(np.pi * v) * np.sin(np.pi * u)], -1)
    u, v = np.meshgrid(np.linspace(0, 1, 41), np.linspace(0, 1, 15), indexing='ij')
    P = S(u, v)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N = np.where(N[..., 2:3] < 0, -N, N)
    vague = (P[..., 2] - z) / max(ample, 1e-3) if ample > 0 else 0 * u
    C = np.clip(teinte(tint) * (0.90 + 0.10 * vague)[..., None], 0, 1)
    grid(b, mat, P, np.stack([P[..., 0], -P[..., 1]], -1) / np.asarray(TILE[mat]), C, N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), Z) < 0)
    grid(b, mat, P - N * 0.010, np.stack([P[..., 0], -P[..., 1]], -1) / np.asarray(TILE[mat]), C * 0.6, -N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), Z) >= 0)
    if galon:
        fam, nom, large, t = galon
        for v0 in (0.0, 1.0 - large / abs(haut_y - bas_y)):
            q = np.stack([S(np.linspace(0, 1, 41), np.full(41, v0 + k * large / abs(haut_y - bas_y))) for k in (0, 0.5, 1)], 1)
            frise_sur(b, fam, nom, q + Z * 0.007, t)
    if embleme:
        fam, nom, taille, y, t = embleme
        U, V_ = np.linspace(0.5 - taille / 2 / abs(x1 - x0), 0.5 + taille / 2 / abs(x1 - x0), 17), np.linspace((haut_y - y - taille / 2) / (haut_y - bas_y), (haut_y - y + taille / 2) / (haut_y - bas_y), 17)
        uu, vv = np.meshgrid(U, V_, indexing='ij')
        signe_sur(b, fam, nom, S(uu, vv) + Z * 0.010, t)
    if frange is not None:
        for k in np.linspace(0.01, 0.99, int(abs(x1 - x0) / 0.055)):
            p = S(np.array((k,)), np.array((1.0,)))[0]
            tournage(b, 'laine', [(0.005, 0.0), (0.012, -0.012), (0.014, -0.055), (0.0, -0.056)][::-1], p, UP, 6, frange)
    return S


def clan(e):
    """Le comptoir du clan : madriers, boucliers, têtes de dragon ; l'estrade aux deux proues, sa tenture au corbeau."""
    rng = e.rng
    piece_(e, 1, lampes=(-0.05,), **SALLE)
    CH, AC = np.asarray(FUME) * 1.10, (0.62, 0.64, 0.70)
    tonneaux_du_fond(e, FUME, 'fer', np.array((0.44, 0.43, 0.45)), 'chene', ('forge', FER_CLAIR))

    def comptoir(b):
        zf = PC
        block(b, 'chene', (0, 0.50, -0.02), (2 * LC - 0.10, 0.90, 2 * PC - 0.10), CH * 0.7, None, 0.004)
        for k in range(20):                                                                                                # la façade : des planches debout
            x = -LC + 0.05 + (2 * LC - 0.10) * (k + 0.5) / 20
            planche(b, 'chene', (x, 0.10, zf - 0.035), (x, 0.94, zf - 0.035), (2 * LC - 0.10) / 20 - 0.006, 0.035, Z, tints(rng, CH * 1.05, 0.08), 0.007, rng)
        for y, h in ((0.075, 0.15), (0.905, 0.13)):
            poutre(b, 'chene', (-LC, y, zf - 0.045), (LC, y, zf - 0.045), 0.10, h, UP, tints(rng, CH, 0.04), 0.014, rng)
        frise_large(b, 1, 'runes', (-LC + 0.10, 0.905, zf + 0.0065), (LC - 0.10, 0.905, zf + 0.0065), Z, 0.095, GRAVE[1], 1.1)
        for x in (-LC + 0.05, -0.58, 0.58, LC - 0.05):
            poutre(b, 'chene', (x, 0.0, zf - 0.020), (x, 0.97, zf - 0.020), 0.125, 0.125, Z, tints(rng, CH, 0.05), 0.016, rng)
            rivets(b, [(x, y, zf + 0.044) for y in (0.10, 0.90)], Z, 0.013)
        for sx in (-1, 1):
            planche(b, 'chene', (sx * (LC - 0.02), 0.02, 0.0), (sx * (LC - 0.02), 0.97, 0.0), 0.56, 0.05, X * sx, tints(rng, CH, 0.05), 0.012, rng)
            signe(b, 1, 'betes', (sx * (LC - 0.019), 0.52, 0.0), X * sx, 0.44, UP, (0.80, 0.82, 0.90))
            av = unit((sx * 0.42, 0.16, 1.0))
            sculpture(b, 'dragon', 'chene', (sx * (LC - 0.07), 0.80, zf + 0.005), av, UP, 0.40, tints(rng, CH * 1.12, 0.03), 3600)
            yeux(b, (sx * (LC - 0.07), 0.80, zf + 0.005), av, UP, 0.40, (0.98, 0.60, 0.22), 'laiton')
        for x, (a, c), q in ((-1.115, ((0.36, 0.42, 0.52), (0.20, 0.21, 0.24)), 4), (0.0, ((0.46, 0.17, 0.16), (0.20, 0.21, 0.24)), 6), (1.115, ((0.36, 0.42, 0.52), (0.20, 0.21, 0.24)), 4)):
            bouclier_rond(b, (x, 0.500, zf + 0.030), unit((0, 0.10, 1)), 0.275, rng, a, c, quartiers=q)
        for z, l in ((-0.16, 0.385), (0.24, 0.385)):                                                                       # le plateau : deux madriers ferrés
            planche(b, 'chene', (-LC - 0.09 + rng.uniform(-0.02, 0.02), HC, z), (LC + 0.09 + rng.uniform(-0.02, 0.02), HC, z), l, 0.078, UP, tints(rng, CH * 1.18, 0.05), 0.016, rng)
        frise(b, 1, 'entailles', (-LC - 0.05, HC - 0.040, 0.4335), (LC + 0.05, HC - 0.040, 0.4335), Z, 0.060, GRAVE[1])
        for x in (-1.30, 0.0, 1.30):
            bande(b, 'forge', [(x, HC - 0.085, 0.443), (x, HC + 0.004, 0.443), (x, HC + 0.004, -0.362), (x, HC - 0.085, -0.362)], [(0, 0, 1), (0, 1, 0.4), (0, 1, -0.4), (0, 0, -1)], 0.055, 0.007, (0.44, 0.44, 0.46), 0.002)
            rivets(b, [(x, HC + 0.008, z) for z in (-0.28, -0.05, 0.10, 0.34)], UP, 0.012)
        buche(b, (-LC + 0.12, 0.165, 0.475), (LC - 0.12, 0.165, 0.475), 0.045, rng, 1, tint=(0.60, 0.57, 0.55), cotes=11)          # la barre où poser le pied
        for x in (-1.2, 0.0, 1.2):
            bande(b, 'forge', [(x, 0.26, zf + 0.02), (x, 0.235, 0.475), (x, 0.165, 0.526), (x, 0.10, 0.475), (x, 0.09, zf + 0.02)], [(0, 1, 0), (0, 1, 0.5), (0, 0, 1), (0, -1, 0.5), (0, -1, 0)], 0.034, 0.007, FER, 0.002)
        # dessus : un tonnelet sur son berceau, des chopes, le pain et le fromage
        o = tonneau(0.150, 0.40, 14, 'chene', FUME, 'fer', rng, dessus=True)
        b.merge(o, (-0.62, HC + 0.215, -0.22), matrix=np.stack([X, Z, -UP], 1))
        for z in (-0.12, 0.10):
            silhouette(b, 'chene', [(-0.19, 0.0), (0.19, 0.0), (0.17, 0.13), (0.10, 0.085), (0.0, 0.068), (-0.10, 0.085), (-0.17, 0.13)], (-0.62, HC, z), X, UP, 1.0, 0.045, CH * 1.1)
        robinet(b, (-0.62, HC + 0.125, 0.180), Z, 'forge', FER_CLAIR, 1.25)
        for x, z, a in ((-0.60, 0.33, 40), (-0.30, 0.20, 10), (-0.16, 0.30, 70), (0.98, 0.26, 120), (-1.18, 0.24, 200)):
            chope(b, (x, HC, z), 0.054, 0.14, 'chene', FUME, ('forge', FER_CLAIR), a, True, rng)
        cruche(b, (1.24, HC, 0.02), 0.095, 0.27, (0.50, 0.46, 0.44), yaw=60, rng=rng)
        planche(b, 'chene', (0.22, HC + 0.024, 0.16), (0.66, HC + 0.024, 0.20), 0.27, 0.024, UP, np.asarray(MIEL) * 0.9, 0.007, rng)
        pain(b, (0.34, HC + 0.024, 0.19), 0.25, 0.14, 0.11, 14, rng, 0.82)
        fromage(b, (0.54, HC + 0.024, 0.20), 0.082, 0.060, 40, rng)
        corne(b, (-1.42, HC + 0.040, 0.08), unit((1, 0.05, 0.5)), 0.30, 0.034, UP, cercle=('laiton', ARGENT))
        bougie(b, (0.84, HC, -0.12), 0.16, 0.022, ('forge', FER_CLAIR))
        bougie(b, (-1.50, HC, -0.18), 0.12, 0.022, ('forge', FER_CLAIR))
        for k in range(11):
            a, r = rng.uniform(0, 6.28), rng.uniform(0, 0.05)
            tournage(b, 'dorure', [(0.0, 0.0), (0.014, 0.0), (0.014, 0.004), (0.0, 0.004)], (0.10 + math.sin(a) * r, HC + 0.004 * (k % 4), 0.33 + math.cos(a) * r), UP, 9, OR)

    def estrade(b):
        for k in range(12):
            x = -LE + 2 * LE * (k + 0.5) / 12
            planche(b, 'chene', (x, HE, 0.0), (x, HE, PE - 0.10), 2 * LE / 12 - 0.007, 0.055, UP, tints(rng, CH * 1.15, 0.07), 0.009, rng)
        block(b, 'chene', (0, 0.10, PE / 2), (2 * LE - 0.06, 0.18, PE - 0.10), CH * 0.45, None, 0.004)
        poutre(b, 'chene', (-LE - 0.02, 0.128, PE - 0.055), (LE + 0.02, 0.128, PE - 0.055), 0.12, 0.250, UP, tints(rng, CH, 0.03), 0.018, rng)
        frise_large(b, 1, 'spirales', (-LE + 0.10, 0.128, PE + 0.0065), (LE - 0.10, 0.128, PE + 0.0065), Z, 0.190, AC, 1.5)
        for sx in (-1, 1):
            poutre(b, 'chene', (sx * (LE - 0.045), 0.128, 0.0), (sx * (LE - 0.045), 0.128, PE - 0.11), 0.10, 0.245, UP, tints(rng, CH, 0.03), 0.016, rng)
            frise_large(b, 1, 'spirales', (sx * (LE + 0.0065), 0.128, PE - 0.14 if sx > 0 else 0.04), (sx * (LE + 0.0065), 0.128, 0.04 if sx > 0 else PE - 0.14), X * sx, 0.190, AC, 1.5)
            for x in (0.82,):
                bande(b, 'forge', [(sx * x, 0.02, PE + 0.010), (sx * x, 0.262, PE + 0.010), (sx * x, 0.262, PE - 0.20)], [(0, 0, 1), (0, 1, 1), (0, 1, 0)], 0.055, 0.007, (0.44, 0.44, 0.46), 0.002)
                rivets(b, [(sx * x, y, PE + 0.014) for y in (0.05, 0.205)], Z, 0.012)
            # la proue : un poteau qui se cambre et finit en dragon
            c = Ch.spline(np.array([(sx * 1.60, HE - 0.05, 0.14), (sx * 1.60, 1.30, 0.13), (sx * 1.59, 2.10, 0.15), (sx * 1.57, 2.42, 0.24), (sx * 1.55, 2.62, 0.40)]), 22)
            poutre(b, 'chene', c, None, 0.120, 0.150, Z, tints(rng, CH, 0.03), 0.020, rng, scale=np.interp(np.linspace(0, 1, 22), (0, 0.7, 1), (1.0, 0.95, 0.72)))
            av = unit((-sx * 0.10, 0.05, 1))
            sculpture(b, 'dragon', 'chene', c[-1] - Z * 0.03, av, UP, 0.50, tints(rng, CH * 1.12, 0.03), 4200)
            yeux(b, c[-1] - Z * 0.03, av, UP, 0.50, (0.98, 0.60, 0.22), 'laiton')
            frise(b, 1, 'runes', (sx * 1.60, 0.40, 0.2145), (sx * 1.60, 1.72, 0.2085), Z, 0.080, GRAVE[1])
            q = np.array((sx * 1.60, 2.26, 0.215))
            tube(b, 'forge', Ch.spline(np.array([q + (0, -0.12, -0.03), q + (0, 0.02, 0.10), q + (0, 0.06, 0.235)]), 9), 0.011, 6, tint=FER)
            b.merge(lampe(1, 1.35, rng), q + (0, 0.045, 0.235))
        poutre(b, 'chene', (-1.72, 2.52, 0.085), (1.72, 2.52, 0.085), 0.11, 0.13, UP, tints(rng, CH, 0.03), 0.016, rng)
        tube(b, 'forge', [(-1.44, 2.40, 0.150), (1.44, 2.40, 0.150)], 0.013, 7, tint=FER)
        tenture(b, -1.36, 1.36, 2.37, 0.62, 0.150, 'laine', (0.40, 0.46, 0.56), rng, (1, 'corbeau', 1.02, 1.56, (0.90, 0.92, 0.98)), 5, 0.026, (1, 'tresse', 0.115, (0.74, 0.76, 0.82)), (0.80, 0.81, 0.84))
        for k in range(12):
            anneau(b, 'forge', (-1.32 + 2.64 * k / 11, 2.388, 0.150), X, 0.026, 0.005, FER_CLAIR, 12, 5)
        # le tabouret, le luth, le tambour
        tabouret(b, (-0.62, HE, 0.72), 0.46, 0.185, CH * 1.2, rng, dessus=lambda p: peau(b, [p + (-0.17, 0.012, 0.0), p + (0.0, 0.020, 0.01), p + (0.17, 0.012, 0.0)], [UP] * 3, 0.24, (1.0, 0.99, 0.98), (0.80, 0.78, 0.78), rng, 11, 14, pattes=0.05, tombe=1.6, queue=False))
        luth(b, (0.02, HE + 0.30, 0.62), unit((0.24, 1, -0.30)), unit((0.05, 0.28, 1)), 0.90, ((0.44, 0.36, 0.32), (0.30, 0.25, 0.23)), (0.86, 0.74, 0.54))
        o = Bag()
        tournage(o, 'chene', [(0.205, 0.0), (0.215, 0.04), (0.200, 0.16), (0.215, 0.28), (0.205, 0.32)], cotes=20, tint=(0.46, 0.17, 0.16))
        tournage(o, 'basane', [(0.212, 0.318), (0.206, 0.330), (0.0, 0.336)], cotes=20, tint=(0.95, 0.90, 0.80))
        for y in (0.035, 0.290):
            anneau(o, 'forge', (0, y, 0), UP, 0.219, 0.012, FER_CLAIR, 26, 6)
        for k in range(12):
            a, z_ = 2 * math.pi * k / 12, 2 * math.pi * (k + 0.5) / 12
            cord(o, [(math.sin(a) * 0.222, 0.285, math.cos(a) * 0.222), (math.sin(z_) * 0.222, 0.040, math.cos(z_) * 0.222)], 0.005, 5, 0.9)
            cord(o, [(math.sin(z_) * 0.222, 0.040, math.cos(z_) * 0.222), (math.sin(a + 2 * math.pi / 12) * 0.222, 0.285, math.cos(a + 2 * math.pi / 12) * 0.222)], 0.005, 5, 0.9)
        b.merge(o, (0.72, HE, 0.72), 15, pitch=0)
        for sx in (-1, 1):
            tube(b, 'chene', [(0.72 + sx * 0.05, HE + 0.348, 0.60), (0.72 + sx * 0.10, HE + 0.348, 0.90)], (0.008, 0.010, 0.016), 7, tint=MIEL)
    monter(e, comptoir, estrade)


def bourgeois(e):
    """Le comptoir d'étain et son petit théâtre : pilastres, arcades dorées, colonne à trois cannelles, rideaux rouges, soleil d'or."""
    rng = e.rng
    piece_(e, 2, lampes=(-0.02,), **SALLE)
    BO, S, R = np.asarray(MIEL) * (0.90, 0.84, 0.78), np.array((0.62, 0.47, 0.37)), np.array((0.60, 0.10, 0.11))
    tonneaux_du_fond(e, MIEL, 'laiton', np.array((0.62, 0.50, 0.40)), 'chene', ('dorure', OR))

    def comptoir(b):
        zf = PC
        m = Mur((-LC, 0, zf - 0.03), (LC, 0, zf - 0.03), HC)
        block(b, 'chene', (0, 0.50, -0.02), (2 * LC - 0.02, 0.92, 2 * PC - 0.08), BO * 0.75, None, 0.004)
        block(b, 'chene', (0, 0.065, 0.0), (2 * LC + 0.03, 0.13, 2 * PC + 0.02), BO * 0.85, None, 0.012, 0.001, rng, 0.2)
        n = 5
        for k in range(n):
            a, z = 2 * LC * k / n, 2 * LC * (k + 1) / n
            panneau(b, m, a + 0.055, z - 0.055, 0.135, 0.800, 0.0, rng, BO, 0.070, 0.030, champ=S)
            nom = ('cles', 'soleil', 'tour', 'soleil', 'balance')[k]
            signe(b, 2, nom, ((a + z) / 2 - LC, 0.468, zf + 0.0035), Z, 0.32 if nom != 'tour' else 0.36, UP, DORE)
        for k in range(n + 1):
            x = -LC + 2 * LC * k / n + (0.045 if k == 0 else -0.045 if k == n else 0)
            tournage(b, 'chene', [(0.034, 0.0), (0.042, 0.02), (0.028, 0.05), (0.038, 0.18), (0.040, 0.32), (0.028, 0.58), (0.040, 0.62), (0.030, 0.66), (0.044, 0.70)], (x, 0.13, zf + 0.004), UP, 14, BO * 1.06, rng)
            anneau(b, 'dorure', (x, 0.735, zf + 0.004), UP, 0.034, 0.007, OR, 18, 6)
        poutre(b, 'chene', (-LC - 0.01, 0.885, zf - 0.02), (LC + 0.01, 0.885, zf - 0.02), 0.09, 0.125, UP, BO, 0.010, rng)
        frise_large(b, 2, 'arcs', (-LC, 0.885, zf + 0.0265), (LC, 0.885, zf + 0.0265), Z, 0.100, DORE, 1.2)
        for sx in (-1, 1):
            q = Mur((sx * (LC - 0.01), 0, zf if sx > 0 else -PC), (sx * (LC - 0.01), 0, -PC if sx > 0 else zf), HC)
            panneau(b, q, 0.05, 0.55, 0.135, 0.940, 0.0, rng, BO, 0.075, 0.028, champ=S)
        block(b, 'chene', (0, HC - 0.060, 0.03), (2 * LC + 0.18, 0.050, 2 * PC + 0.16), BO * 1.02, None, 0.012, 0.001, rng, 0.2)
        block(b, 'acier', (0, HC - 0.018, 0.03), (2 * LC + 0.20, 0.036, 2 * PC + 0.18), (0.62, 0.63, 0.66), None, 0.012)                                                     # le plateau d'étain
        q = [(-LC - 0.10, HC - 0.018, -0.35), (-LC - 0.10, HC - 0.018, 0.40), (-LC - 0.07, HC - 0.018, 0.43), (LC + 0.07, HC - 0.018, 0.43), (LC + 0.10, HC - 0.018, 0.40), (LC + 0.10, HC - 0.018, -0.35)]
        tube(b, 'dorure', q, 0.021, 10, tint=OR)
        tube(b, 'dorure', [(-LC + 0.10, 0.185, 0.485), (LC - 0.10, 0.185, 0.485)], 0.020, 10, tint=OR)                     # la barre de cuivre jaune
        for x in np.linspace(-LC + 0.12, LC - 0.12, 5):
            tube(b, 'dorure', Ch.spline(np.array([(x, 0.075, zf + 0.02), (x, 0.085, 0.42), (x, 0.165, 0.482)]), 9), 0.013, 8, tint=OR)
            boule(b, 'dorure', (x, 0.185, 0.485), 0.031, OR, 12, 7)
        # la colonne à trois cannelles
        o = Bag()
        tournage(o, 'dorure', [(0.0, 0.0), (0.105, 0.0), (0.110, 0.012), (0.062, 0.035), (0.044, 0.070), (0.052, 0.120), (0.040, 0.165), (0.040, 0.265), (0.058, 0.290), (0.036, 0.315), (0.030, 0.36), (0.050, 0.385), (0.0, 0.40)], cotes=20, tint=OR)
        tube(o, 'dorure', [(-0.24, 0.245, 0), (0.24, 0.245, 0)], 0.026, 12, tint=OR)
        for x in (-0.19, 0.0, 0.19):
            robinet(o, (x, 0.245, 0.022), Z, 'dorure', OR, 1.25)
        for sx in (-1, 1):
            boule(o, 'dorure', (sx * 0.25, 0.245, 0), 0.036, OR, 12, 7)
        signe(o, 2, 'tour', (0, 0.485, 0.0), Z, 0.001, UP, DORE)
        sculpture_pomme(o, (0, 0.395, 0), 0.040, 'dorure', OR)
        b.merge(o, (-0.62, HC, -0.06))
        for k in range(3):
            chope(b, (-0.80 + 0.19 * k, HC, 0.17 + 0.03 * (k % 2)), 0.050, 0.135, 'chene', MIEL, ('laiton', OR), 40 + 90 * k, True, rng)
        for i, (n_, y) in enumerate(((3, 0.0), (2, 0.105), (1, 0.21))):                                                    # les gobelets en pyramide
            for k in range(n_):
                gobelet(b, (0.10 + (k - (n_ - 1) / 2) * 0.085, HC + y, 0.02), 0.034, 0.103, 'acier', (0.80, 0.81, 0.84), None) if False else \
                    gobelet(b, (0.10 + (k - (n_ - 1) / 2) * 0.085, HC + y, 0.02), 0.034, 0.103, 'acier', (0.80, 0.81, 0.84), (0.30, 0.30, 0.32))
        for k, (x, t, c) in enumerate(((0.52, (0.20, 0.32, 0.24), (0.60, 0.16, 0.14)), (0.64, (0.34, 0.16, 0.18), (0.86, 0.70, 0.36)), (0.76, (0.20, 0.32, 0.24), (0.60, 0.16, 0.14)))):
            bouteille(b, (x, HC, -0.10 + 0.04 * (k % 2)), 0.30, t, 0, c)
        o = Bag()
        tournage(o, 'laiton', [(0.0, 0.0), (0.060, 0.0), (0.062, 0.010), (0.026, 0.026), (0.028, 0.040), (0.108, 0.072), (0.124, 0.100), (0.115, 0.100), (0.096, 0.076), (0.0, 0.054)], (0, 0, 0), UP, 20, OR)
        tas(o, pomme(), (0, 0.112, 0), (0.066, 0.066), 0.032, rng, 2)
        b.merge(o, (1.02, HC, 0.10))
        chandelier(b, (1.44, HC, -0.04), 3, 0.34, 0.13, 'dorure', OR, 0.12, rng, 25)
        livres(b, (-1.52, HC, -0.12), X, Z, 3, rng, (0.20, 0.25), (0.040, 0.056), 0.19)
        cruche(b, (-1.18, HC, -0.04), 0.080, 0.24, (0.93, 0.93, 0.92), 'glacis', True, 40, rng, (0.24, 0.36, 0.60))

    def estrade(b):
        for k in range(12):
            x = -LE + 2 * LE * (k + 0.5) / 12
            planche(b, 'chene', (x, HE, 0.0), (x, HE, PE - 0.02), 2 * LE / 12 - 0.005, 0.045, UP, tints(rng, BO * 1.10, 0.05), 0.006, rng)
        block(b, 'chene', (0, 0.10, PE / 2 - 0.02), (2 * LE - 0.03, 0.20, PE - 0.06), BO * 0.7, None, 0.004)
        m = Mur((-LE, 0, PE - 0.045), (LE, 0, PE - 0.045), HE)
        for k in range(6):
            panneau(b, m, 2 * LE * k / 6 + 0.012, 2 * LE * (k + 1) / 6 - 0.012, 0.012, 0.205, 0.0, rng, BO, 0.032, 0.026, champ=R * 0.9, table=0.008)
            signe(b, 2, ('soleil', 'cles')[k % 2], (-LE + 2 * LE * (k + 0.5) / 6, 0.108, PE - 0.0215), Z, 0.135, UP, DORE)
        poutre(b, 'chene', (-LE - 0.02, HE - 0.016, PE - 0.005), (LE + 0.02, HE - 0.016, PE - 0.005), 0.07, 0.044, UP, BO * 1.08, 0.012, rng)
        for sx in (-1, 1):
            block(b, 'chene', (sx * (LE - 0.012), 0.12, PE / 2), (0.030, 0.235, PE - 0.04), BO * 0.95, None, 0.006)
            colonne(b, (sx * 1.56, HE, 0.20), 2.02, 0.070, rng, 'chene', BO * 1.05, 18, 0.0, 'simple', 0.05, None)
            for y in (0.62, 1.75):
                anneau(b, 'dorure', (sx * 1.56, HE + y, 0.20), UP, 0.074, 0.010, OR, 24, 6)
            rideau(b, (sx * 1.50, 0, 0.16), (sx * 0.62, 0, 0.16), 2.30, HE + 0.03, Z, 'brocart', R, rng, 7, 0.034, 1.15, 0.36, (0.86, 0.66, 0.30), 16)
            tube(b, 'dorure', Ch.spline(np.array([(sx * 1.58, 1.20, 0.10), (sx * 1.42, 1.14, 0.245), (sx * 1.22, 1.15, 0.215), (sx * 1.16, 1.19, 0.10)]), 12), 0.013, 7, tint=OR)
            tournage(b, 'laine', [(0.007, 0.0), (0.020, -0.02), (0.026, -0.13), (0.0, -0.135)][::-1], (sx * 1.34, 1.13, 0.245), UP, 8, (0.86, 0.66, 0.30))
            q = np.array((sx * 1.56, 1.92, 0.275))
            tube(b, 'dorure', Ch.spline(np.array([q + (0, -0.14, 0), q + (0, 0.0, 0.07), q + (0, 0.06, 0.20)]), 9), 0.010, 6, tint=OR)
            b.merge(lampe(2, 1.20, rng), q + (0, 0.045, 0.20))
        block(b, 'chene', (0, 2.34, 0.17), (3.44, 0.07, 0.34), BO, None, 0.012, 0.001, rng, 0.2)                            # l'entablement du petit théâtre
        planche(b, 'chene', (-1.70, 2.485, 0.330), (1.70, 2.485, 0.330), 0.225, 0.030, Z, BO * 0.95, 0.005, rng)
        frise_large(b, 2, 'pampre', (-1.68, 2.485, 0.3315), (1.68, 2.485, 0.3315), Z, 0.185, DORE, 1.5)
        block(b, 'chene', (0, 2.615, 0.18), (3.50, 0.045, 0.40), BO * 1.05, None, 0.012, 0.001, rng, 0.2)
        for k in range(13):
            block(b, 'chene', (-1.65 + 3.30 * k / 12, 2.680, 0.345), (0.145, 0.085, 0.050), tints(rng, BO * 1.05, 0.04), None, 0.007)
        nb = 15                                                                                                            # le lambrequin : des festons rouges, un gland à chaque pointe
        for k in range(nb):
            a, z = -1.46 + 2.92 * k / nb, -1.46 + 2.92 * (k + 1) / nb
            u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 6), indexing='ij')
            P = np.stack([a + (z - a) * u, 2.310 - v * (0.13 + 0.10 * np.sin(np.pi * u)), 0.285 + 0.022 * np.sin(np.pi * u) * (0.4 + v)], -1)
            toile(b, P[::1], 'brocart', tints(rng, R, 0.05))
            q = np.stack([a + (z - a) * np.linspace(0, 1, 9), 2.310 - 0.13 - 0.10 * np.sin(np.pi * np.linspace(0, 1, 9)), 0.287 + 0.022 * np.sin(np.pi * np.linspace(0, 1, 9)) * 1.4], 1)
            tube(b, 'laine', q, 0.012, 6, tint=(0.80, 0.60, 0.28))
        # la toile de fond : la nuit et le soleil d'or
        tenture(b, -1.44, 1.44, 2.30, HE + 0.02, 0.070, 'laine', (0.26, 0.34, 0.50), rng, (2, 'soleil', 1.16, 1.50, DORE), 3, 0.010)
        for k in range(26):
            x, y = rng.uniform(-1.05, 1.05), rng.uniform(0.75, 2.12)
            if (x / 0.70) ** 2 + ((y - 1.50) / 0.70) ** 2 > 1:
                boule(b, 'dorure', (x, y, 0.086), rng.uniform(0.010, 0.019), OR, 7, 4, 0.4, Z)
        for k in range(5):                                                                                                 # la rampe : cinq coquilles, une bougie derrière chacune
            x = -1.28 + 2.56 * k / 4
            coquille(b, (x, HE + 0.065, PE - 0.055), unit((0, 0.35, 1)), 0.135, UP, (0.96, 0.84, 0.62))
            bougie(b, (x, HE, PE - 0.135), 0.085, 0.015, ('dorure', OR), pied=False, lumiere=False)
        b.lights.append([0.0, HE + 0.30, PE - 0.16, 'ffb060', 3.2, 1.0])
        tabouret(b, (-0.42, HE, 0.70), 0.44, 0.175, BO, rng, dessus=lambda p: coussin(b, p - UP * 0.01, 0.33, 0.33, 0.085, R, 'laine', ('laiton', OR)))
        luth(b, (0.10, HE + 0.30, 0.62), unit((0.22, 1, -0.28)), unit((0.0, 0.26, 1)), 0.90, ((0.72, 0.48, 0.32), (0.42, 0.27, 0.20)), (0.97, 0.84, 0.60))
        tournage(b, 'dorure', [(0.0, 0.0), (0.12, 0.0), (0.122, 0.012), (0.03, 0.03), (0.013, 0.05), (0.013, 0.86), (0.0, 0.86)], (-0.98, HE, 0.92), UP, 16, OR)                                       # le pupitre
        n_ = unit((0.30, 0.55, -1.0))
        n_ = unit((0.42, 0.50, -0.75))
        s_ = unit(np.cross(UP, n_))
        u_ = np.cross(n_, s_)
        M = np.stack([s_, u_, n_], 1)
        block(b, 'dorure', np.array((-0.98, HE + 0.97, 0.92)), (0.40, 0.29, 0.012), OR, M, 0.004)
        for sx in (-1, 1):
            block(b, 'lisse', np.array((-0.98, HE + 0.97, 0.92)) + s_ * sx * 0.085 + n_ * 0.010, (0.160, 0.225, 0.006), (0.94, 0.89, 0.76), M, 0.002)
            block(b, 'lisse', np.array((-0.98, HE + 0.97, 0.92)) + s_ * sx * 0.085 - n_ * 0.010, (0.160, 0.225, 0.006), (0.94, 0.89, 0.76), M, 0.002)
    monter(e, comptoir, estrade)


def capitaine(e):
    """Le comptoir-chaloupe et le pont du musicien : coque à clins, plateau cerclé de corde, voile à la baleine entre deux côtes."""
    rng = e.rng
    piece_(e, 3, lampes=(0.0,), **SALLE)
    BL, BOIS, OS_ = np.array((0.88, 0.90, 0.90)), np.array((0.80, 0.79, 0.76)), np.array((0.88, 0.91, 0.96))
    SAR = np.array((0.40, 0.55, 0.59))
    tonneaux_du_fond(e, (0.80, 0.80, 0.78), 'corde', np.array((0.72, 0.72, 0.71)), 'bois', ('laiton', BRONZE))

    def comptoir(b):
        def S(t, f):                                                                                                       # un flanc de chaloupe : la proue à gauche, le tableau à droite
            t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
            large = np.interp(t, (0, 0.05, 0.14, 0.30, 0.55, 0.85, 1.0), (0.03, 0.20, 0.40, 0.555, 0.60, 0.585, 0.53))
            haut = 0.955 + 0.16 * np.clip(1 - t / 0.16, 0, 1) ** 2
            bas = 0.045 + 0.30 * np.clip(1 - t / 0.12, 0, 1) ** 1.6
            a = f * math.pi / 2
            x = LC + 0.02 - (2 * LC + 0.10) * t + 0.10 * np.clip(1 - t / 0.12, 0, 1) * (1 - f)
            return np.stack([x, bas + (haut - bas) * (1 - np.sin(a) ** 1.35), large * np.cos(a) ** 0.52], -1)
        o = Bag()
        bordage(o, 'blanc', S, 7, [SAR, BL, BL, BL * 0.97, SAR * 1.12, SAR * 1.08, SAR * 1.04], rng, 26, 0.017, 1.25, dedans=(0.62, 0.60, 0.56), spread=0.05, cotes=(1,))
        t = np.linspace(0, 1, 30)
        poutre(o, 'bois', S(t, 0 * t) + (0, 0.002, 0.010), None, 0.050, 0.050, UP, tints(rng, BOIS, 0.03), 0.012, rng)
        cord(o, S(t[2:-1], 0 * t[2:-1] + 0.155) + (0, 0, 0.024), 0.015, 7, 0.95)
        et = np.array([S(np.array((0.0,)), np.array((f,)))[0] * (1, 1, 0) for f in np.linspace(1.0, 0.0, 9)])
        et = np.vstack([et, [et[-1] + (0.045, 0.12, 0), et[-1] + (0.055, 0.22, 0)]])
        poutre(o, 'bois', Ch.spline(et, 24), None, 0.070, 0.095, Z, tints(rng, BOIS, 0.03), 0.014, rng)
        sculpture(o, 'queue', 'os', et[-1] - (0.004, 0.035, 0), (1, 0.1, 0), UP, 0.27, OS_, 3000)
        ligature(o, et[-1] - (0.004, 0.02, 0), (0.12, 1, 0), 0.052, 0.065, 0.011, (0.80, 0.78, 0.72), (0.045, 0.058))
        w = float(S(np.array((1.0,)), np.array((0.0,)))[0][2])                                                              # le tableau arrière, à droite
        f = np.linspace(0, 1, 12)
        c = S(np.ones(12), f)
        silhouette(o, 'blanc', [(-k[2], k[1]) for k in c] + [(0.0, 0.955)], (float(c[0, 0]) + 0.012, 0, 0), -Z, UP, 1.0, 0.040, SAR * 1.1)
        M = np.diag((-1.0, 1.0, 1.0))
        q = Bag()                                                                                                          # la proue du côté gauche : on retourne tout d'un bloc
        q.merge(o)
        b.merge(o, (0, 0, -0.17), 0)
        for x in (-1.15, 0.0, 1.15):                                                                                       # derrière : une cloison de planches
            pass
        cloison(b, 'bois', (LC - 0.05, 0.02, -0.28), -X, UP, 2 * LC - 0.12, 0.93, 6, 0.035, (0.66, 0.64, 0.60), rng)
        # le plateau suit la coque : des lames de pont, un tour de cordage
        k = S(np.linspace(0.02, 1.0, 24), np.zeros(24))
        k = np.stack([k[:, 0], k[:, 2] - 0.17 + 0.050], 1)
        pts = [(x, -z) for x, z in k] + [(float(k[-1, 0]) - 0.055, -float(k[-1, 1]) + 0.05), (float(k[-1, 0]) - 0.055, 0.345), (float(k[0, 0]) - 0.02, 0.345)]
        silhouette(b, 'chene', pts, (0, HC - 0.024, 0), X, -Z, 1.0, 0.048, BOIS * 1.02, 0.85)
        for z in (-0.22, -0.09, 0.04, 0.17, 0.30):
            quad(b, 'goudron', (-LC - 0.02, HC + 0.0006, z + 0.004), (LC - 0.28 - 0.25 * max(z, 0), HC + 0.0006, z + 0.004), (LC - 0.28 - 0.25 * max(z, 0), HC + 0.0006, z - 0.004), (-LC - 0.02, HC + 0.0006, z - 0.004), (0.30, 0.30, 0.32))
        bord = np.array([(x, HC - 0.024, -y) for x, y in pts])
        cord(b, bord, 0.019, 7, 0.95)
        aviron(b, (LC - 0.30, 0.175, 0.545), (-LC + 0.05, 0.175, 0.545), rng, pale=(0.24, 0.36, 0.42))                                                                                   # un aviron pour poser le pied
        for x in (-1.05, 0.0, 0.95):
            tube(b, 'laiton', Ch.spline(np.array([(x, 0.10, 0.33), (x, 0.09, 0.50), (x, 0.15, 0.565)]), 8), 0.012, 7, tint=BRONZE)
        etoile(b, (0.66, 0.56, 0.452), 0.095, 15, unit((0, -0.28, 1)))
        # la cloche du bord, sur sa potence
        for sx in (-1, 1):
            tournage(b, 'laiton', [(0.036, 0.0), (0.038, 0.012), (0.015, 0.030), (0.013, 0.36), (0.022, 0.375), (0.0, 0.40)], (-1.30 + sx * 0.165, HC, -0.06), UP, 12, np.asarray(BRONZE) * 1.25)
        o = Bag()
        cloche(o, 0.0, 0.200, 0.130, 'laiton', OR, None, ('bois', BOIS, 0.36), ('laiton', BRONZE), 22, 0.45, 0.055)
        b.merge(o, (-1.30, HC + 0.345, -0.06), scale=1.0)
        cord(b, [(-1.30, HC + 0.09, -0.06), (-1.295, HC + 0.05, -0.05), (-1.30, HC + 0.012, -0.03)], 0.007, 6, 0.95)
        for x, z, a in ((-0.74, 0.22, 40), (-0.55, 0.10, 100), (0.56, 0.24, 160), (0.84, 0.16, 30)):
            chope(b, (x, HC, z), 0.054, 0.14, 'bois', (0.90, 0.90, 0.88), ('laiton', BRONZE), a, True, rng)
        planche(b, 'chene', (-0.34, HC + 0.024, 0.14), (0.16, HC + 0.024, 0.18), 0.26, 0.024, UP, BOIS * 0.80, 0.008, rng)
        for i in range(3):
            poisson(b, (-0.09 + 0.012 * i, HC + 0.064, 0.090 + 0.072 * i), unit((1.0, 0, 0.10 + 0.05 * i)), unit((0, 0.35, 1)), 0.34 - 0.03 * i, ((0.60, 0.68, 0.72), (0.70, 0.66, 0.60), (0.55, 0.64, 0.70))[i], rng=rng)
        for i, x in enumerate((0.22, 0.33, 0.44)):
            bouteille(b, (x, HC, -0.17 + 0.03 * (i % 2)), 0.29, ((0.20, 0.36, 0.34), (0.34, 0.24, 0.16), (0.20, 0.36, 0.34))[i], 0, (0.56, 0.16, 0.13))
        coquille(b, (1.02, HC + 0.055, 0.02), unit((-0.1, 0.4, 1)), 0.115, UP, (0.94, 0.80, 0.70))
        tournage(b, 'chene', [(0.095, 0.0), (0.095, 0.018), (0.060, 0.030), (0.0, 0.028)], (-0.92, HC, -0.12), UP, 18, BOIS * 0.8, rng)
        for i in range(3):
            a = 2 * math.pi * i / 3 + 0.5
            d = np.array((math.sin(a), 0, math.cos(a)))
            p = np.array((-0.92, HC, -0.12))
            tube(b, 'os', Ch.spline(np.array([p + UP * 0.015 + d * 0.080, p + UP * 0.14 + d * 0.125, p + UP * 0.30 + d * 0.070, p + UP * 0.385 + d * 0.004]), 14), (0.012, 0.007), 7, tint=OS_)
        b.merge(lampe(3, 1.35, rng), (-0.92, HC + 0.385, -0.12))
        # un filet jeté sur l'arrière, ses flotteurs
        u, v = np.linspace(0, 1, 15), np.linspace(0, 1, 11)
        P_ = np.zeros((15, 11, 3))
        for i, a in enumerate(u):
            for j, w_ in enumerate(v):
                t_ = 0.80 + 0.185 * a
                q_ = S(np.array((t_,)), np.array((0.02 + 0.42 * w_ * (0.80 + 0.20 * math.sin(a * 6))),))[0]
                P_[i, j] = q_ + (0, 0, -0.17 + 0.030 + 0.012 * math.sin(a * 9 + w_ * 5))
        filet_jete(b, P_, (0.50, 0.60, 0.56), 0.85, (1, 4, 7, 10, 13), rng)

    def estrade(b):
        for k in range(9):                                                                                                 # un bout de pont : des bordés calfatés, dans l'autre sens
            z = (PE - 0.03) * (k + 0.5) / 9
            planche(b, 'chene', (-LE, HE, z), (LE, HE, z), (PE - 0.03) / 9 - 0.009, 0.050, UP, tints(rng, BOIS * 1.02, 0.06), 0.005, rng)
        block(b, 'goudron', (0, HE - 0.034, PE / 2 - 0.02), (2 * LE - 0.03, 0.050, PE - 0.05), (0.30, 0.30, 0.32), None, 0.002)
        for y, t_ in ((0.145, BL), (0.050, SAR)):
            planche(b, 'blanc', (-LE, y, PE - 0.030), (LE, y, PE - 0.030), 0.094, 0.030, Z, tints(rng, t_, 0.04), 0.008, rng)
            for sx in (-1, 1):
                planche(b, 'blanc', (sx * (LE - 0.004), y, 0.0), (sx * (LE - 0.004), y, PE - 0.04), 0.094, 0.030, X * sx, tints(rng, t_, 0.04), 0.008, rng)
        frise(b, 3, 'vagues', (-LE + 0.06, 0.145, PE - 0.0285), (LE - 0.06, 0.145, PE - 0.0285), Z, 0.080, (0.26, 0.40, 0.48))
        cord(b, np.array([(-LE - 0.006, HE - 0.018, 0.02), (-LE - 0.006, HE - 0.018, PE - 0.02), (-LE + 0.015, HE - 0.018, PE - 0.010), (LE - 0.015, HE - 0.018, PE - 0.010), (LE + 0.006, HE - 0.018, PE - 0.02), (LE + 0.006, HE - 0.018, 0.02)]), 0.018, 7, 0.95)
        for sx in (-1, 1):                                                                                                 # les bittes, leur cordage
            p = np.array((sx * 1.56, HE, PE - 0.14))
            tournage(b, 'chene', [(0.085, 0.0), (0.085, 0.05), (0.062, 0.075), (0.058, 0.30), (0.085, 0.335), (0.090, 0.37), (0.060, 0.405), (0.0, 0.415)], p, UP, 14, BOIS * 0.86, rng)
            for i in range(4):
                anneau(b, 'corde', p + UP * (0.135 + 0.030 * i), UP, 0.074, 0.0145, 0.95, 18, 6)
            c = np.array([p + UP * 0.20 + (sx * 0.06, 0, -0.06), (sx * 1.60, HE + 0.13, 0.85), (sx * 1.60, HE + 0.26, 0.24)])
            cord(b, Ch.spline(c, 16), 0.0145, 7, 0.95)
            # deux côtes de baleine en ogive, la voile entre elles
            c = Ch.spline(np.array([(sx * 1.58, HE - 0.02, 0.17), (sx * 1.64, 0.95, 0.155), (sx * 1.55, 1.65, 0.150), (sx * 1.22, 2.25, 0.145), (sx * 0.62, 2.66, 0.140), (-sx * 0.05, 2.80, 0.135 + 0.02 * sx)]), 34)
            os_courbe(b, c, np.interp(np.linspace(0, 1, 34), (0, 0.10, 0.5, 0.85, 1), (0.090, 0.070, 0.060, 0.042, 0.018)), rng, 0.70, 12, 34, tint=tints(rng, OS_, 0.03))
            ligature(b, c[13], c[14] - c[12], 0.064, 0.07, 0.011, (0.80, 0.78, 0.72))
            b.merge(lampe(3, 1.30, rng), c[17] + (0, -0.05, 0.12))
            tube(b, 'forge', [c[17] + (0, 0.02, 0.03), c[17] + (0, -0.03, 0.12)], 0.008, 6, tint=FER)
        ligature(b, (0, 2.775, 0.135), X, 0.050, 0.10, 0.012, (0.80, 0.78, 0.72))
        tube(b, 'bois', [(-1.22, 2.10, 0.160), (0, 2.115, 0.165), (1.22, 2.10, 0.160)], (0.024, 0.034, 0.024), 9, tint=BOIS)                      # la vergue
        for x in (-0.55, 0.55):
            cord(b, [(x, 2.11, 0.165), (x * 0.25, 2.72, 0.15)], 0.009, 6, 0.95)
        S_ = tenture(b, -1.14, 1.14, 2.075, 0.52, 0.155, 'toile', (0.92, 0.92, 0.88), rng, (3, 'baleine', 0.98, 1.36, (0.22, 0.38, 0.48)), 3, 0.014, None, None, 0.085)
        for v0 in (0.045, 0.925):                                                                                          # deux bandes bleues, en haut et en bas
            u_ = np.linspace(0, 1, 41)
            q = np.stack([S_(u_, np.full(41, v0 + k * 0.032)) for k in (0, 1)], 1) + Z * 0.006
            N = np.broadcast_to(Z, q.shape)
            grid(b, 'toile', q, np.stack([q[..., 0], q[..., 1]], -1) / np.asarray(TILE['toile']), np.broadcast_to(teinte((0.40, 0.56, 0.62)), q.shape), N, np.dot(np.cross(q[0, 1] - q[0, 0], q[1, 0] - q[0, 0]), Z) < 0)
        for k in range(13):
            x = -1.10 + 2.20 * k / 12
            anneau(b, 'corde', (x, 2.092, 0.163), X, 0.040, 0.0075, 0.95, 14, 5)
        # le siège, le luth, la glène, une petite ancre
        vertebre_debout(b, (-0.60, HE, 0.70), 0.40, (0.35, 0, -1), tints(rng, (1.0, 0.985, 0.94), 0.02), 3600)
        coussin(b, (-0.60, HE + 0.395, 0.70), 0.36, 0.36, 0.080, (0.36, 0.48, 0.57), 'laine', 'corde')
        luth(b, (0.02, HE + 0.30, 0.62), unit((0.24, 1, -0.30)), unit((0.0, 0.28, 1)), 0.90, ((0.74, 0.70, 0.62), (0.44, 0.56, 0.60)), (0.95, 0.90, 0.78))
        for k in range(4):
            a = np.linspace(0, 2 * math.pi, 28)
            cord(b, np.stack([0.98 + np.sin(a) * (0.175 - 0.006 * k), np.full(28, HE + 0.018 + 0.031 * k), 0.82 + np.cos(a) * (0.175 - 0.006 * k)], 1), 0.0165, 7, 0.95)
        b.merge(tonneau(0.165, 0.40, 14, 'chene', (0.80, 0.80, 0.78), 'corde', rng), (0.62, HE, 0.46), 15)
        chope(b, (0.62, HE + 0.375, 0.47), 0.050, 0.13, 'bois', (0.90, 0.90, 0.88), ('laiton', BRONZE), 60, True, rng)
    monter(e, comptoir, estrade)


CHOIX = {'numero': 97, 'element': "Le comptoir et l'estrade de la taverne", 'boite': (3.4, 1.05, 0.6), 'choix': {
    1: {'titre': "La grande salle du clan", 'texte': "comptoir aux boucliers et aux dragons ; estrade à deux proues, tenture au corbeau, tambour", 'fait': clan},
    2: {'titre': "Le comptoir d'étain et son théâtre", 'texte': "arcades dorées, trois cannelles, barre de laiton ; rideaux rouges et soleil d'or", 'fait': bourgeois},
    3: {'titre': "Le comptoir-chaloupe et le pont", 'texte': "flanc de barque à clins, cloche de bord ; voile à la baleine entre deux côtes", 'fait': capitaine}}}
V = {'creux': [-7.4, 7.4, -0.3, 5.8]}
C_, E_ = (-2.85, 0.92, 1.75), (2.75, 1.32, 0.45)
VUES = {'groupe_haut': 560, 'jeu': {'decor': 'salle_de_taverne', 'cap': -28, 'plongee': 16}, 'groupe': [('r0_0', 0.6), ('r1_0', 0.4)], 'rangs': [
    (860, [vue(C_, 1.36, 1.36, 24, 11, **V), vue((-2.75, 0.94, 1.75), 1.30, 0.90, -34, 9, **V)]),
    (860, [vue(E_, 1.62, 1.24, -14, 7, **V), vue((2.75, 1.30, 0.45), 1.62, 1.02, 22, 6, nuit=1, clarte=2.0, **V)]),
    (640, [vue((-3.05, 1.12, 1.85), 0.62, 1.20, 12, 20, **V), vue((2.75, 0.62, 0.9), 0.70, 1.06, 20, 14, **V)])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
