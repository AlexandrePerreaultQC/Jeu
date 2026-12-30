"""La carcasse du colosse (132.3) : le troll a bâti sa caverne dans la cage d'un géant mort. Ses côtes tiennent la voûte, son crâne garde le feu, ses poings barrent l'entrée ;
partout, ce que la mer et les naufrages ont donné. Chaque morceau se dessine seul, de face vers +z, le pied à y = 0 ; la caverne les reprend."""
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from arbres import autour, plantes, poser_rocher, racines, rocher, squelette
from atelier import chaine
from colosses import OEIL_COLOSSE, RACINE
from e92_lanternes import braises, feu
from e96_atre import chaudron
from e99_camp import terre_battue
from e103_manoir import ancre_marine
from e104_taverne import os_courbe
from e117_bandits import tresor
from grottes import DUR, Grotte, nuage, pas_a_pas, plancher_de_roche, ranger, stalactites, surface, teinte_de_roche
from ponts import flotteur
from ruine import eboulis, lambeau

OSC = np.array((0.92, 0.885, 0.81))                                                          # les os du colosse, jaunis
FLOTTE_ = np.array((0.95, 0.97, 0.96))                                                       # le bois rejeté par la mer
VOILE_, SAUGE, ROUILLE_ = np.array((0.95, 0.90, 0.80)), np.array((0.50, 0.68, 0.68)), np.array((0.72, 0.42, 0.32))
GALET = np.array((0.74, 0.77, 0.82))
BRAISE, MER = 'ffae66', '7fe0d4'
COTES, AVANT_, PAS_ = 8, 5.6, 2.15                                                           # les paires de côtes, la première, l'écart
ECHINE = Ch.spline(np.array([(0, 8.9, 8.2), (0, 9.8, 3.5), (0, 10.15, -1.5), (0, 9.9, -6.5), (0.1, 9.0, -10.8), (0.2, 6.9, -14.6), (0.2, 4.6, -16.4)]), 200)


# --- Le géant ---------------------------------------------------------------------------------------------------------------------------------

def ligne_de_cote(k, w, n=44):
    """La courbe d'une côte, de l'échine au sol. k : son rang depuis l'entrée ; w : son côté."""
    z = AVANT_ - k * PAS_
    y = float(np.interp(-z, -ECHINE[:, 2], ECHINE[:, 1]))
    l = 0.82 + 0.18 * math.sin(math.pi * (k + 1.6) / (COTES + 1.4))
    return Ch.spline(np.array([(0.40 * w, y - 0.30, z), (3.2 * w * l, y + 0.22, z - 0.12), (6.9 * w * l, y - 1.45, z - 0.28), (9.25 * w * l, 5.7, z - 0.18), (9.55 * w * l, 2.8, z + 0.10), (8.7 * w * l, 0.30, z + 0.46), (8.4 * w * l, -0.55, z + 0.58)]), n)


RAYONS = ((0, 0.07, 0.30, 0.70, 1), (0.30, 0.41, 0.36, 0.28, 0.17))


def cote_geante(b, rng, k, w, t0=0.0, t1=1.0):
    p = ligne_de_cote(k, w)
    i0, i1 = int(t0 * 43), int(t1 * 43) + 1
    t = np.linspace(0, 1, 44)[i0:i1]
    os_courbe(b, p[i0:i1], np.interp(t, *RAYONS), rng, 0.68, 12, 0, Z, OSC * rng.uniform(0.95, 1.03))


def corne(b, pts, r0, rng, tons=((0.70, 0.62, 0.52), (0.24, 0.21, 0.21)), n=64, anneaux=15):
    """Une grande corne annelée, sombre à la pointe."""
    p, t = Ch.spline(np.asarray(pts, float), n), np.linspace(0, 1, n)
    r = (r0 * (1 - t) ** 0.72 + 0.025) * (1 + 0.065 * np.cos(2 * np.pi * anneaux * t ** 0.85) * (1 - t))
    tube(b, 'os', p, r, 15, tint=mix(np.asarray(tons[0]), np.asarray(tons[1]), np.clip((t[:, None] - 0.35) / 0.60, 0, 1)), rng=rng)
    return p


def crane_du_colosse(rng, taille=46.0, allume=True, triangles=24000):
    """Le crâne, sa mâchoire au sol, ses deux cornes, un feu derrière ses dents, des braises dans ses orbites. Il regarde vers +z."""
    b = Bag()
    lieu = lambda x, y, z: np.array((-z, y, x)) * taille                                        # de la sculpture au monde
    sculpture(b, 'colosse', 'os', (0, 0, 0), Z, UP, 1.0, OSC, triangles, taille=taille, creux=0.62, grain=1.3)
    k = taille / 46.0
    for w in (-1, 1):
        q = lieu(RACINE[0], RACINE[1], RACINE[2] * w)
        d = np.array((-w, 0, 0))
        corne(b, [q - d * 0.55 * k, q + (d * 0.55 + UP * 0.14 - Z * 0.10) * k, q + (d * 1.95 + UP * 0.55 - Z * 0.15) * k, q + (d * 3.05 + UP * 1.75 + Z * 0.50) * k, q + (d * 3.10 + UP * 3.15 + Z * 1.60) * k, q + (d * 2.25 + UP * 4.05 + Z * 2.70) * k], 0.60 * k, rng)
        o = lieu(OEIL_COLOSSE[0], OEIL_COLOSSE[1], OEIL_COLOSSE[2] * w)
        boule(b, 'lueur', o - Z * 0.34 * k, 0.36 * k, (0.80, 0.22, 0.07), 14, 9, 0.7, Z)              # le fond de l'orbite rougeoie, une flamme en sort
        braises(b, o - UP * 0.42 * k - Z * 0.10 * k, 0.26 * k, rng, 9, 0.10 * k)
        b.flames.append([*(o - UP * 0.40 * k + Z * 0.05 * k), 0.62 * k])
        if allume:
            b.halos.append([*(o + Z * 0.35 * k), 'ff8a38', 1.2 * k])
            b.lights.append([*(o + Z * 0.7 * k), 'ff9a4a', 5.0 * k, 1.5, 1.5])
    f = lieu(0.006, 0.010, 0.0)                                                                 # le feu dans la gueule
    braises(b, f, 0.62 * k, rng, 26, 0.24 * k)
    if allume:
        feu(b, f + UP * 0.20 * k, 1.05 * k, 11.0, 3.2, 0, (0.9, 6.0))
    else:
        b.flames.append([*(f + UP * 0.20 * k), 1.05 * k])
    return b


def poing(rng, taille=22.5):
    """Un poing du géant qui sort de terre, refermé sur sa pierre : on s'abrite derrière (2.6 x 3 x 2.6 m)."""
    b = Bag()
    sculpture(b, 'poing', 'os', (-0.05, 0.02, -0.28), Z, UP, 1.0, OSC, 14000, taille=taille, creux=0.60, grain=1.4)
    boulder(b, (0.0, 0.76, 0.52), (0.62, 0.66, 0.58), 31, 3, 'roc', GALET * 0.95, None, 12, 0.05, 0.4)                    # ce qu'il tenait encore
    for i, (x, z, s) in enumerate(((1.05, 0.45, 0.62), (-1.10, 0.55, 0.56), (0.75, 1.15, 0.40), (-0.55, 1.20, 0.34), (1.15, -0.55, 0.50), (-1.05, -0.65, 0.58), (0.10, -1.20, 0.52), (1.45, 0.05, 0.26))):
        p, f = rocher(rng, (s * 1.35, s * 0.95, s * 1.05), 13, 2, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
        poser_rocher(b, rng, p, f, (x, 0, z), 'roc', GALET * rng.uniform(0.80, 1.0), 0.25, rng.uniform(0, 360), 0.06)
    anneau(b, 'forge', (-0.02, 1.10, -0.32), unit((0.05, 1, 0.05)), 0.62, 0.050, (0.50, 0.40, 0.36), 26, 8)                  # le fer qu'on lui avait mis
    chaine(b, (0.55, 1.05, 0.0), (1.32, 0.05, 0.92), 0.10, 0.20, 0.022, 'forge', (0.50, 0.40, 0.36))
    return b


# --- Ce que la mer a donné ---------------------------------------------------------------------------------------------------------------------

def filet_pendu(b, S, rng, tint=(0.46, 0.60, 0.58), n=(11, 9), boules=5):
    """Un filet jeté sur S(u, v), ses flotteurs de verre au bord du bas."""
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    P = S(u, v)
    filet_jete(b, P, tint, 0.85, (), rng, epais=0.014)
    for i in np.linspace(0, n[0] - 1, boules).astype(int):
        flotteur(b, P[i, -1] - UP * 0.10, rng.uniform(0.10, 0.15), rng)


def poisson_sec(b, at, long, rng, tint=OSC, cap=0.0, roulis=0.0):
    """L'arête d'un gros poisson couché : sa tête, son échine, ses arêtes, sa queue. at : le milieu ; long : sa longueur."""
    o = Bag()
    c = np.asarray(tint, float)
    k = long / 1.6
    boulder(o, (0.60, 0.14, 0), (0.26, 0.15, 0.115), 5, 3, 'os', c, None, 6, 0.04, 0.9)                                   # le crâne, l'opercule, la mâchoire
    boule(o, 'os', (0.42, 0.14, 0.02), 0.155, c * 0.96, 12, 7, 0.62, X)
    for s in (-1, 1):
        boule(o, 'lisse', (0.655, 0.180, s * 0.082), 0.040, (0.12, 0.11, 0.11), 10, 6, 0.40, Z)
        os_courbe(o, [(0.44, 0.05, s * 0.10), (0.62, 0.012, s * 0.095), (0.80, 0.045, s * 0.05), (0.90, 0.10, 0.0)], (0.030, 0.026, 0.020, 0.012), rng, 0.8, 7, 9, UP, c)
        for i in range(7):
            x = 0.62 + 0.036 * i
            z = s * (0.088 - 0.011 * i)
            tube(o, 'os', [(x, 0.040 + 0.006 * i, z), (x + 0.004, 0.095 + 0.004 * i, z * 0.96)], (0.010, 0.002), 5, tint=c * 1.06)
    x = np.linspace(0.36, -0.60, 21)
    y = 0.17 + 0.05 * np.sin((x + 0.6) * 3.0)
    os_courbe(o, np.stack([x, y, 0 * x], 1), np.interp(x, (-0.60, 0.36), (0.014, 0.030)), rng, 1.0, 7, 0, UP, c)
    for i in range(1, 20):
        q, l = np.array((x[i], y[i], 0)), math.sin(math.pi * (0.16 + 0.74 * (i / 20))) * 0.30
        boule(o, 'os', q, 0.030 - 0.0007 * i, c, 7, 4, 0.7, X)
        tube(o, 'os', [q, q + UP * l * 0.62 + X * -0.05], (0.010, 0.003), 5, tint=c)
        for s in (-1, 1):
            tube(o, 'os', Ch.spline(np.array([q, q + (-0.02, -0.02, s * l * 0.40), q + (-0.05, -0.55 * l - 0.02, s * l * 0.52)]), 6), (0.012, 0.011, 0.010, 0.008, 0.006, 0.002), 5, tint=tints(rng, c, 0.05))
    for j in np.linspace(-1, 1, 11):
        q = np.array((-0.60, y[-1], 0))
        tube(o, 'os', [q, q + np.array((-0.20 - 0.10 * abs(j), 0.25 * j, 0))], (0.011, 0.004), 5, tint=c)
    b.merge(o, at, matrix=turn(cap) @ turn(0, 0, 0) @ np.array(((1, 0, 0), (0, math.cos(math.radians(roulis)), -math.sin(math.radians(roulis))), (0, math.sin(math.radians(roulis)), math.cos(math.radians(roulis))))) * k)


def carapace(b, at, avant, haut, r, rng, tint=(0.62, 0.58, 0.44), bord=(0.86, 0.78, 0.58)):
    """Une carapace de tortue géante : treize plaques creusées de stries, son rebord ; at : son centre ; haut : vers son dos."""
    f = unit(np.asarray(avant, float))
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    M = np.stack([np.cross(u, f), u, f], 1)
    a, q = np.linspace(0, 2 * np.pi, 61), np.linspace(0, 1, 19)
    A, Q = np.meshgrid(a, q, indexing='ij')
    x, z = np.sin(A) * Q * 0.86, np.cos(A) * Q * (1.06 + 0.06 * np.cos(2 * A))
    sites = [(0, 0.66), (0, 0.24), (0, -0.20), (0, -0.62)] + [(s * 0.42, t) for s in (-1, 1) for t in (0.50, 0.06, -0.40)] + [(s * 0.80, t) for s in (-1, 1) for t in (0.62, 0.22, -0.18, -0.58)] + [(0, 1.02), (0, -1.0)]
    D = np.sort(np.stack([np.hypot(x - i, z - j) for i, j in sites], -1), -1)
    joint, pres = np.clip((D[..., 1] - D[..., 0]) / 0.075, 0, 1), D[..., 0]
    y = 0.46 * np.sqrt(np.maximum(1 - Q ** 2 * 0.97, 0)) + 0.030 * joint - 0.020 * joint * np.abs(np.sin(pres * 34)) * 0.4
    P = np.stack([x, y, z], -1) * r
    c = np.asarray(tint, float) * (0.52 + 0.48 * joint)[..., None] * (1 + 0.34 * np.cos(pres * 20))[..., None] ** 0.6
    c = np.where((Q > 0.90)[..., None], np.asarray(bord), c)
    o = Bag()
    surface(o, 'corne' if 'corne' in TILE else 'os', P, np.stack([x, z], -1) / 0.8, np.clip(c, 0, 1), (0, 2, 0, 1))
    surface(o, 'os', P * (0.95, 0.90, 0.95) - (0, 0.012 * r, 0), np.stack([x, z], -1) / 0.8, np.clip(np.asarray(bord) * (0.62 + 0.2 * joint)[..., None], 0, 1), (0, 9, 0, 0))
    b.merge(o, at, matrix=M)


# --- Les morceaux ------------------------------------------------------------------------------------------------------------------------------

def cote_dressee(rng, haut=6.35):
    """Une côte du géant plantée comme un menhir : des signes de la mer à l'ocre, des cordes, une lanterne d'épave, ses pierres au pied (2.4 x 6.5 x 1.6 m)."""
    b = Bag()
    p = Ch.spline(np.array([(-0.42, -0.4, 0), (-0.72, 1.2, 0), (-0.72, 3.0, 0), (-0.25, 4.8, 0), (0.55, 5.95, 0), (1.05, haut, 0)]), 60)
    t = np.linspace(0, 1, 60)
    r = np.interp(t, (0, 0.10, 0.45, 0.80, 1), (0.40, 0.47, 0.40, 0.25, 0.045))
    os_courbe(b, p, r, rng, 0.72, 16, 0, Z, OSC)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    cadre = lambda s: (np.array([np.interp(s, L, p[:, i]) for i in range(3)]), unit(np.array([np.interp(s + 0.05, L, p[:, i]) - np.interp(s - 0.05, L, p[:, i]) for i in range(3)])), float(np.interp(s, L, r)))

    def bande_peinte(s0, s1, nom, ton, n=2):                                                      # une frise peinte autour de l'os
        a = np.linspace(-1.45, 1.45, 31)
        for sens in (1, -1):
            G = []
            for w in a:
                rang = []
                for s in (s1, (s0 + s1) / 2, s0):
                    c, d, rr = cadre(s)
                    e = np.cross(d, Z) * -1
                    rang.append(c + (e * math.sin(w) * -1 + Z * math.cos(w) * 0.735) * rr * 1.022 * np.array((1, 1, 1)) * (1 if sens > 0 else 1) * np.array((1, 1, sens)))
                G.append(rang)
            G = np.array(G)
            frise_sur(b, 3, nom, G if sens > 0 else G[::-1], ton)
    bande_peinte(1.55, 1.95, 'vagues', ROUILLE_)
    bande_peinte(2.90, 3.24, 'poissons', (0.30, 0.42, 0.50))
    bande_peinte(4.10, 4.40, 'ecailles', ROUILLE_)
    for s, n in ((1.44, 4), (2.10, 3), (3.42, 3), (4.55, 4), (5.6, 3)):                              # les cordes
        c, d, rr = cadre(s)
        ligature(b, c, d, rr * 0.90, 0.05 * n, 0.024, 0.88)
    c, d, rr = cadre(5.55)                                                                        # la lanterne au bout, le verre et les os plus bas
    q = c + X * 0.42 - UP * 0.20
    cord(b, [c + X * 0.05, (c + q) / 2 + UP * 0.05, q, q - UP * 0.65], 0.016, 5, 0.9)
    b.merge(lanterne(3, 3.0, rng, False, (5, 2)), q - UP * 0.65)
    c, d, rr = cadre(4.55)
    for i, (dx, l) in enumerate(((0.36, 1.35), (0.16, 0.95))):
        s = c + np.array((dx, 0.02, 0.30))
        pendeloque(b, s, l, rng)
    flotteur(b, c + np.array((0.52, -0.55, 0.12)), 0.15, rng)
    cord(b, [c + X * 0.30 + Z * 0.10, c + np.array((0.52, -0.40, 0.12))], 0.010, 4, 0.9)
    for x, z, s in ((-0.95, 0.42, 0.62), (0.10, 0.50, 0.56), (-0.40, 0.70, 0.44), (-1.18, -0.30, 0.55), (0.18, -0.42, 0.60), (-0.45, -0.62, 0.52), (0.62, 0.12, 0.34)):
        q, f = rocher(rng, (s * 1.3, s, s * 1.05), 13, 2, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
        poser_rocher(b, rng, q, f, (x, 0, z), 'roc', GALET * rng.uniform(0.82, 1.0), 0.25, rng.uniform(0, 360), 0.06)
    plantes(b, rng, autour(rng, 7, 0.95, 1.30), 6, (0.30, 0.55), (0.86, 0.95, 0.84))
    return b


def bordage(rng, L=6.3, h=2.5):
    """Un pan de coque échoué, ses virures à clins, ses membrures, ses trous rapiécés : le fond plein de la barricade."""
    b = Bag()
    tons = (np.array((0.60, 0.68, 0.70)), np.array((0.93, 0.92, 0.86)), np.array((0.62, 0.66, 0.70)), np.array((0.55, 0.52, 0.54)))
    n = 9
    for i in range(n):
        y = 0.12 + i * h / n
        x = -L / 2
        c = tons[(0, 0, 3, 3, 3, 2, 1, 2, 0)[i]]
        dessus = lambda q: h * (1.0 - 0.26 * max(0.0, q / (L / 2)) ** 2 - 0.10 * max(0.0, -q / (L / 2)) ** 3)
        while x < L / 2 - 0.05:
            l = min(rng.uniform(1.5, 2.6), L / 2 - x)
            if y < dessus(x + l / 2):
                planche(b, 'blanc' if i > 4 or i < 2 else 'bois', (x + 0.006, y + 0.13, 0.10 - 0.010 * i), (x + l - 0.006, y + 0.13 + rng.normal(0, 0.006), 0.10 - 0.010 * i), h / n + 0.045, 0.055, unit((0, -0.10, 1.0)), tints(rng, c, 0.08), 0.010, rng, n=3)
            x += l
    for x in np.arange(-L / 2 + 0.35, L / 2, 0.92):
        poutre(b, 'chene', (x, -0.1, 0.0 - 0.02), (x, h * 0.94, -0.08), 0.14, 0.16, X, FLOTTE_ * 0.72, 0.02, rng)
    for i in range(3):                                                                               # le dos : des planches à plat, plein lui aussi
        for j in range(4):
            planche(b, 'bois', (-L / 2 + j * L / 4 + 0.02, 0.35 + i * 0.75, -0.17), (-L / 2 + (j + 1) * L / 4 - 0.02, 0.35 + i * 0.75, -0.17), 0.72, 0.04, -Z, tints(rng, FLOTTE_ * 0.80, 0.10), 0.012, rng)
    return b


def barricade(rng, L=6.4):
    """Un mur du troll : un pan de coque, des vertèbres de géant empilées devant, des côtes en étais, des pierres (6.4 x 3 x 1.2 m). Plein d'un bout à l'autre."""
    b = Bag()
    b.merge(bordage(rng, L - 0.1), (0, 0, -0.14))
    for x, y, z, k, a, r in ((-2.30, 0.62, 0.20, 13.5, 12, 0), (-1.05, 0.55, 0.26, 12.5, -20, 0), (0.20, 0.60, 0.22, 13.0, 8, 0), (1.45, 0.54, 0.24, 12.0, -10, 0), (2.55, 0.48, 0.20, 11.0, 24, 0), (-1.65, 1.27, 0.10, 12.0, -8, 6), (-0.42, 1.25, 0.12, 12.0, 16, -5), (0.85, 1.20, 0.08, 11.0, -14, 4)):
        sculpture(b, 'vertebre', 'os', (x, y - 0.42, z), turn(a) @ Z, turn(a, 0, r) @ UP, 1.0, tints(rng, OSC, 0.05), 1500, taille=k, creux=0.55, grain=1.5)
    for x, s, h in ((-3.05, 1, 3.0), (3.02, -1, 2.35), (-0.95, 1, 3.05)):                              # les côtes en étais
        q = Ch.spline(np.array([(x - 0.12 * s, -0.2, 0.42), (x - 0.20 * s, h * 0.45, 0.46), (x + 0.02 * s, h * 0.80, 0.30), (x + 0.34 * s, h, 0.10)]), 22)
        os_courbe(b, q, np.interp(np.linspace(0, 1, 22), (0, 0.15, 0.7, 1), (0.13, 0.15, 0.10, 0.03)), rng, 0.72, 11, 0, Z, OSC)
        ligature(b, q[14], unit(q[15] - q[13]), 0.115, 0.14, 0.018, 0.88)
    for i in range(24):
        x = -L / 2 + L * (i + 0.5) / 24 + rng.normal(0, 0.06)
        s = rng.uniform(0.24, 0.44)
        p, f = rocher(rng, (s * 1.3, s * 0.9, s), 12, 2, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
        poser_rocher(b, rng, p, f, (x, 0, rng.choice((0.46, 0.52, -0.36)) + rng.normal(0, 0.03)), 'roc', GALET * rng.uniform(0.80, 1.0), 0.25, rng.uniform(0, 360), 0.06)
    S = lambda u, v: np.stack([1.55 + 1.55 * u, 2.05 - 0.10 * np.sin(np.pi * u) - 1.55 * v - 0.25 * u, 0.36 + 0.22 * np.sin(v * 2.0) + 0.05 * np.sin(u * 9)], -1)
    filet_pendu(b, S, rng, boules=4)
    bouclier_rond_(b, (-2.32, 2.02, 0.16), unit((0.05, 0.1, 1.0)), 0.42, rng)
    plantes(b, rng, [(x + rng.normal(0, 0.1), 0, 0.62 + rng.uniform(0, 0.2)) for x in (-2.8, -1.9, -0.5, 0.6, 1.9, 2.9)], 6, (0.28, 0.50), (0.86, 0.95, 0.84))
    return b


def bouclier_rond_(b, at, normale, r, rng, ton=SAUGE, signe_nom='baleine'):
    """Un bouclier de naufragé, sa baleine peinte."""
    o = Bag()
    tournage(o, 'chene', [(0.0, -0.02), (r, -0.02), (r, 0.02), (r * 0.6, 0.045), (0.0, 0.055)], (0, 0, 0), UP, 30, np.asarray(ton) * 1.0)
    a = np.linspace(0, 2 * np.pi, 33)
    tube(o, 'forge', np.stack([np.sin(a) * r, 0 * a, np.cos(a) * r], 1), 0.020, 6, tint=(0.58, 0.52, 0.50), caps=False)
    u, v = np.meshgrid(np.linspace(-0.70, 0.70, 11), np.linspace(-0.70, 0.70, 11), indexing='ij')
    y = np.interp(np.hypot(u, v), (0, 0.6, 1), (0.055, 0.045, 0.02)) + 0.006
    signe_sur(o, 3, signe_nom, np.stack([u * r, y, v * r], -1), (0.96, 0.92, 0.82))
    b.merge(o, at, matrix=face(normale, UP) @ np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0))))


def omoplate(rng):
    """Une tombe de marin : une omoplate de baleine dressée et gravée, des galets, un aviron rompu, des boules de verre (1.4 x 2.2 x 0.6 m)."""
    b, o = Bag(), Bag()
    q = np.array([(-0.17, 0.0), (-0.16, 0.42), (-0.24, 0.70), (-0.46, 0.98), (-0.66, 1.30), (-0.70, 1.52), (-0.56, 1.70), (-0.30, 1.82), (0.0, 1.87), (0.30, 1.83), (0.54, 1.70), (0.66, 1.50), (0.60, 1.26), (0.42, 0.96), (0.24, 0.70), (0.17, 0.42), (0.18, 0.0), (0.06, -0.02), (-0.06, -0.02), (-0.17, 0.0)])
    mid = np.array((0.0, 1.25))
    p = Ch.spline(np.vstack([q]), 70)
    m = len(p)
    w = np.linspace(0, 1, 9)[None, :, None]
    G = mid + (p[:, None] - mid) * w
    bosse = 0.085 * (1 - w[..., 0] ** 2.6) + 0.020 + 0.050 * np.exp(-((G[..., 0] - 0.10 * (G[..., 1] - 0.4)) / 0.06) ** 2) * (w[..., 0] < 0.98)          # l'épine de l'os
    for s in (1, -1):
        P = np.stack([G[..., 0], G[..., 1], s * bosse], -1)
        surface(o, 'os', P, G[..., ::-1] / 1.3, OSC * (0.80 + 0.20 * np.clip(G[..., 1:] / 0.8, 0, 1)), (0, 0, s))
    P = np.stack([np.stack([p[:, 0], p[:, 1], np.full(m, z)], 1) for z in (0.021, 0.0, -0.021)], 1)
    surface(o, 'os', P * (1.004, 1.002, 1), np.stack([P[..., 1], P[..., 2]], -1), OSC * 0.92, (0.0, 1.25, 0.0, 1))
    u, v = np.meshgrid(np.linspace(-0.36, 0.36, 13), np.linspace(1.62, 0.98, 13), indexing='ij')
    z = np.interp(np.hypot(u / 0.62, (v - 1.25) / 0.6), (0, 0.5, 1), (0.105, 0.090, 0.022)) + 0.012 + 0.050 * np.exp(-((u - 0.10 * (v - 0.4)) / 0.06) ** 2)
    signe_sur(o, 3, 'baleine', np.stack([u, v, z], -1), np.array((0.34, 0.24, 0.20)))
    b.merge(o, (0, 0.12, 0), 5, -4, 3)
    ligature(b, (0.0, 0.52, 0.0), UP, 0.165, 0.16, 0.018, 0.88)
    for i in range(20):                                                                              # les galets
        a = 2 * np.pi * i / 20 + rng.normal(0, 0.1)
        r = 0.46 * math.sqrt(rng.uniform(0.35, 1.0))
        s = rng.uniform(0.20, 0.32) * (1.15 - 0.5 * r)
        p_, f = rocher(rng, (s * 1.3, s * 0.85, s), 12, 2, 0.02, None, ((0.8, 0.03),), 0.7, 0.4)
        poser_rocher(b, rng, p_, f, (math.sin(a) * r * 1.35, 0.13 * (1 - r / 0.5), math.cos(a) * r * 0.62), 'roc', GALET * rng.uniform(0.84, 1.08), 0.5, rng.uniform(0, 360), 0.05)
    hampe(b, (0.52, 0.0, 0.16), (0.66, 1.34, -0.10), rng, 0.026, 'bois', FLOTTE_, None)
    pale = np.array([(0.655, 1.28, -0.09), (0.70, 1.72, -0.17)])
    planche(b, 'blanc', pale[0], pale[1], 0.17, 0.028, unit((0.25, 0.15, 1.0)), (0.52, 0.70, 0.72), 0.010, rng)
    for at, r in (((-0.50, 0.17, 0.28), 0.095), ((-0.62, 0.11, 0.20), 0.070), ((0.40, 0.15, 0.30), 0.080)):
        flotteur(b, at, r, rng)
    coquille(b, (-0.08, 0.22, 0.32), unit((0, 0.6, 1)), 0.085, None, (0.95, 0.86, 0.80), True)
    plantes(b, rng, [(-0.72, 0, 0.18), (0.74, 0, 0.22), (0.1, 0, 0.42)], 6, (0.24, 0.42), (0.86, 0.95, 0.84))
    return b


def coque(b, at, dehors, r, rng, tint):
    """Une petite coquille en éventail, neuf côtes : de quoi en faire des tas."""
    a, q = np.meshgrid(np.linspace(-1.15, 1.15, 10), np.array((0.06, 0.55, 1.0)), indexing='ij')
    bord = 1 + 0.06 * (np.arange(10) % 2)[:, None]
    P = np.stack([np.sin(a) * q * bord, 0.42 * np.sin(np.pi * np.clip(q * 0.62 + 0.30, 0, 1)) * np.cos(a * 0.9) + 0.05 * (np.arange(10) % 2)[:, None], np.cos(a) * q * bord - 0.5], -1) * r
    c = np.asarray(tint, float) * (0.80 + 0.28 * (np.arange(10) % 2)[:, None, None]) * (0.82 + 0.18 * q[..., None])
    M = vers(unit(np.asarray(dehors, float))) @ turn(rng.uniform(0, 360))
    surface(b, 'os', P @ M.T + at, np.stack([a, q], -1) * 0.1, np.clip(c, 0, 1), dehors)


def restes(rng):
    """Les restes de cent repas : un tas bas de coquilles, d'arêtes et d'os (1.8 x 0.35 x 2.8 m)."""
    b = Bag()
    a, q = np.linspace(0, 2 * np.pi, 41), np.linspace(0, 1, 8)
    A, Q = np.meshgrid(a, q, indexing='ij')
    haut = lambda r: 0.24 * np.maximum(1 - np.asarray(r) ** 2, 0) ** 1.1
    P = np.stack([0.86 * np.sin(A) * Q * (1 + 0.05 * np.sin(3 * A)), haut(Q) + 0.012 * np.sin(A * 5 + Q * 9), 1.36 * np.cos(A) * Q * (1 + 0.04 * np.sin(4 * A))], -1)
    surface(b, 'neige', P, P[..., [0, 2]] / 0.9, (0.80, 0.76, 0.69), UP)
    tons = ((1.0, 0.94, 0.88), (0.90, 0.93, 0.97), (0.97, 0.82, 0.73), (0.40, 0.44, 0.54))
    for _ in range(270):
        w, r = rng.uniform(0, 6.28), math.sqrt(rng.uniform(0, 1.0)) * 0.97
        at = np.array((0.86 * math.sin(w) * r, float(haut(r)) + 0.012, 1.36 * math.cos(w) * r))
        k = int(rng.integers(10))
        if k < 8:
            coque(b, at, unit(np.array((rng.normal(0, 0.40), 1.0, rng.normal(0, 0.40)))), rng.uniform(0.065, 0.105), rng, tints(rng, tons[int(rng.integers(3))], 0.06))
        elif k == 8:
            boule(b, 'glacis', at, 0.055, tints(rng, tons[3], 0.12), 7, 5, 0.5, unit(np.array((rng.normal(0, 0.6), 1, rng.normal(0, 0.6)))))
        else:
            d = unit(np.array((rng.normal(), 0.1, rng.normal()))) * rng.uniform(0.08, 0.15)
            os_long(b, at - d, at + d, 0.015, tints(rng, OSC, 0.06))
    poisson_sec(b, (0.10, 0.17, -0.25), 0.95, rng, cap=62, roulis=74)
    sculpture(b, 'vertebre', 'os', (-0.28, 0.16, 0.72), unit((0.6, 0, 1.0)), unit((0.3, 1, 0)), 1.0, OSC, 900, taille=2.6, creux=0.55)
    crabe(b, (0.36, 0.17, 0.62), 0.12, 30, (0.80, 0.50, 0.40))
    for w in np.linspace(0, 2 * np.pi, 15, endpoint=False):                                              # des dents plantées tout autour
        at = np.array((0.88 * math.sin(w), -0.02, 1.38 * math.cos(w)))
        d = unit(at * (1, 0, 1))
        tube(b, 'os', [at, at + UP * 0.13 + d * 0.02, at + UP * 0.27 - d * 0.03], (0.050, 0.040, 0.004), 7, tint=tints(rng, OSC * 1.05, 0.05))
    return b


def harpon_plante(rng):
    """Le harpon d'un baleinier qui n'est pas revenu, sa ligne, son flotteur, son bouclier (0.6 x 1.5 x 0.6 m)."""
    b = Bag()
    harpon(b, (-0.07, -0.05, 0.02), (0.22, 1.47, -0.08), rng, Z, FLOTTE_, 0.42, True)
    Ch.coil(b, (0.20, 0.03, 0.22), 0.17, 5, 0.022)
    flotteur(b, (-0.24, 0.10, 0.26), 0.105, rng)
    bouclier_rond_(b, (-0.12, 0.30, 0.12), unit((-0.10, 0.45, 1.0)), 0.31, rng)
    for x, z, s in ((-0.10, 0.0, 0.20), (0.12, -0.10, 0.17), (0.02, 0.16, 0.13)):
        p, f = rocher(rng, (s * 1.3, s, s), 11, 2, 0.02, None, ((0.8, 0.03),), 0.7, 0.4)
        poser_rocher(b, rng, p, f, (x, 0, z), 'roc', GALET * rng.uniform(0.85, 1.0), 0.4, rng.uniform(0, 360), 0.05)
    plantes(b, rng, [(0.30, 0, -0.16), (-0.30, 0, -0.10)], 6, (0.22, 0.36), (0.86, 0.95, 0.84))
    return b


def ossements(rng):
    """Un grand poisson dont il ne reste que l'arête, un crâne à cornes, des os rongés (1.6 x 0.5 x 1.6 m)."""
    b = Bag()
    poisson_sec(b, (0.02, 0.03, -0.12), 1.62, rng, cap=-22, roulis=0)
    crane_cornu(b, (-0.40, 0.14, 0.50), unit((0.45, -0.18, 1.0)), UP, 0.36, rng, OSC, sorte='belier', grand=0.95)
    for a, z in (((0.20, 0.03, 0.52), (0.62, 0.03, 0.36)), ((0.50, 0.03, 0.66), (0.22, 0.03, 0.78)), ((-0.72, 0.03, 0.10), (-0.60, 0.03, 0.42)), ((-0.70, 0.03, -0.46), (-0.36, 0.03, -0.60))):
        os_long(b, a, z, 0.030, tints(rng, OSC, 0.05))
    plantes(b, rng, autour(rng, 6, 0.70, 0.92), 6, (0.16, 0.32), (0.86, 0.95, 0.84))
    return b


def feu_de_carapace(rng, haut=1.15, allumee=True, portee=9.0, force=2.5):
    """Un feu dans une carapace de tortue retournée, sur trois défenses liées."""
    b = Bag()
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.25
        d = np.array((math.sin(a), 0, math.cos(a)))
        q = Ch.spline(np.array([d * 0.44 - UP * 0.05, d * 0.27 + UP * 0.28, d * 0.16 + UP * 0.58, d * 0.30 + UP * 0.86, d * 0.50 + UP * (haut + 0.12)]), 24)
        os_courbe(b, q, np.interp(np.linspace(0, 1, 24), (0, 0.3, 0.7, 1), (0.065, 0.060, 0.045, 0.012)), rng, 1.0, 10, 0, UP, OSC)
    ligature(b, (0, 0.55, 0), UP, 0.215, 0.13, 0.020, 0.88)
    carapace(b, (0, haut - 0.05, 0), Z, -UP, 0.52, rng)
    braises(b, (0, haut - 0.16, 0), 0.38, rng, 26, 0.16)
    if allumee:
        feu(b, (0, haut - 0.02, 0), 0.62, portee, force)
    else:
        b.flames.append([0, haut - 0.02, 0, 0.62])
    for k in range(3):
        a = 2 * math.pi * k / 3 + 1.3
        pendeloque(b, np.array((math.sin(a) * 0.44, haut - 0.12, math.cos(a) * 0.47)), 0.42, rng)
    return b


def arbre_flotte(rng, k=1.0, lampes=False):
    """Un arbre entier rejeté par la mer et replanté, blanc comme un os : filets, boules de verre, poissons qui sèchent."""
    o = Bag()
    t = Ch.spline(np.array([(0, 0, 0), (0.14, 0.8, 0.05), (-0.10, 1.7, 0.0), (0.18, 2.6, -0.08), (0.02, 3.4, 0.05), (0.26, 4.3, 0.0)]), 24)
    c = np.array((0.95, 0.96, 0.96))
    pose = squelette(o, 'bois', rng, t, np.interp(np.linspace(0, 1, 24), (0, 0.3, 0.7, 0.9, 1), (0.36, 0.28, 0.17, 0.07, 0.02)), c,
                     [(9, (1.0, 0.28, 0.25), 2.1, 0.140), (11, (-1.0, 0.36, 0.20), 2.0, 0.145), (14, (0.6, 0.5, -0.7), 1.5, 0.100), (16, (-0.8, 0.6, -0.3), 1.5, 0.100), (18, (0.9, 0.6, 0.3), 1.2, 0.075), (20, (-0.3, 0.9, 0.6), 1.0, 0.055)],
                     fut=dict(cannelures=((3, 0.16, 0.12), (7, 0.10, 0.09)), tour=3.2, bosses=0.08, evase=(0.60, 0.7)), tordu=0.42, tombe=0.05)
    racines(o, 'bois', rng, 9, 0.36, c * 0.96, 1.10, 0.50, jeu=0.35)
    bouts = [(q[0], q[1]) for q in pose[1:] if q[1].max() > 0.07]
    p, r = bouts[0]
    n = len(p)
    i0, i1 = int(n * 0.30), int(n * 0.95)                                                             # le filet sur la plus basse branche
    A_, B_ = p[i0], p[min(i1, n - 1)]
    S = lambda u, v: A_ + (B_ - A_) * u[..., None] + UP * (0.08 - 0.10 * np.sin(np.pi * u) - 1.15 * v * (0.75 + 0.25 * np.sin(u * 3 + 0.5)))[..., None] + Z * (0.10 + 0.16 * np.sin(v * 2.4) + 0.05 * np.sin(u * 8))[..., None]
    filet_pendu(o, S, rng, (0.46, 0.62, 0.60), (9, 8), 4)
    p, r = bouts[1]
    for j, w in enumerate(np.linspace(0.35, 0.92, 5)):                                                 # les poissons qui sèchent sur l'autre
        q = p[min(int(len(p) * w), len(p) - 1)]
        cord(o, [q + UP * 0.04, q - UP * 0.22], 0.008, 4, 0.9)
        poisson(o, q - UP * 0.44, -UP, Z, 0.40, tints(rng, ((0.86, 0.90, 0.92), (1.0, 0.90, 0.78))[j % 2], 0.06), rng=rng)
    for j, (p, r) in enumerate(bouts[2:5]):
        q = p[int(len(p) * 0.72)]
        cord(o, [q + UP * 0.03, q - UP * (0.34 + 0.10 * j)], 0.010, 4, 0.9)
        if j == 1:
            o.merge(lanterne(3, 1.9, rng, lampes, (5, 2)), q - UP * (0.30 + 0.10 * j))
        else:
            flotteur(o, q - UP * (0.46 + 0.10 * j), 0.12, rng)
    return Bag().merge(o, scale=k)


PIECES = {'menhir': (cote_dressee, 2.9), 'mur': (barricade, 6.8), 'poing': (poing, 3.2), 'tombe': (omoplate, 1.8), 'tertre': (restes, 2.0), 'relique': (harpon_plante, 1.2), 'os': (ossements, 1.9),
          'vasque': (lambda rng: feu_de_carapace(rng, allumee=False), 1.4), 'arbre': (arbre_flotte, 4.4)}


# --- La caverne ----------------------------------------------------------------------------------------------------------------------------------

def rocher_creux(e, rng):
    """La salle : 39 m de large, 13 m de haut, en gros blocs ; l'entrée vers +z."""
    g = Grotte(49, DUR, galerie=((0.0, 15.0, 0.0, 34.0, 4.0, 5.2),), salle=((0.0, -1.0, 19.5, 19.0, 13.2),), falaise=(0.0, 0.0, 0.0, 0.0, 0.0))
    g.volume('dedans', (-23.5, 23.5), (-0.45, 16.6), (-24.0, 30.0), 0.27)
    v, f = g.peau('dedans', 62000, garde=lambda m: (m[:, 1] > -0.30) & (g.distance(m) < 0.6) & (m[:, 1] < 16.2) & (m[:, 2] < 29.4))
    m = v[f].mean(1)

    def rouille(p, n, c):
        t = pas_a_pas(nuage(p, 5.0, 3.0, 5.0, 77, 3), 0.15, 0.60)[:, None]
        return c * (1 + (np.array((1.05, 0.93, 0.84)) - 1) * t)
    peint = teinte_de_roche(g, (0.84, 0.84, 0.88), plus=rouille)
    galerie = m[:, 2] > 18.2
    voute = ~galerie & (m[:, 1] > 7.0)
    fond = ~galerie & ~voute & (m[:, 2] < -9.0)
    reste = ~galerie & ~voute & ~fond
    for nom, ici in (('galerie', galerie), ('voute', voute), ('fond', fond), ('mur_g', reste & (m[:, 0] < 0)), ('mur_d', reste & (m[:, 0] >= 0))):
        ranger(e.partie(nom), 'roc', v, f[ici], peint, 38.0, 1.35)
    plancher_de_roche(g, e.partie('sol'), 'terre', (0.92, 0.88, 0.85), rng, (-22.5, 22.5), (-23.0, 29.0), 0.45, 0.05, 0.9, 1.3)
    return g


def cages(e, rng):
    """L'échine et les côtes, les voiles et les filets tendus entre elles."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ECHINE, axis=0), axis=1))])
    b = e.partie('echine')
    for q in np.arange(0.3, s[-1], 1.13):
        c = np.array([np.interp(q, s, ECHINE[:, i]) for i in range(3)])
        d = unit(np.array([np.interp(q + 0.2, s, ECHINE[:, i]) - np.interp(q - 0.2, s, ECHINE[:, i]) for i in range(3)]))
        sculpture(b, 'vertebre', 'os', c - UP * 0.35, d, UP - d * d[1], 1.0, tints(rng, OSC, 0.05), 1100, taille=24.0, creux=0.55, grain=1.5)
    for w, nom in ((-1, 'cage_g'), (1, 'cage_d')):
        b = e.partie(nom)
        for k in range(COTES):
            if (k, w) == (2, 1):                                                                       # l'une d'elles s'est rompue, son bout est tombé
                cote_geante(b, rng, k, w, 0.0, 0.50)
                cote_geante(b, rng, k, w, 0.86, 1.0)
                q = Ch.spline(np.array([(6.9, 0.30, 4.6), (8.0, 0.62, 3.0), (8.1, 0.66, 1.2), (7.2, 0.22, -0.4)]), 26)
                os_courbe(b, q, np.interp(np.linspace(0, 1, 26), (0, 0.5, 1), (0.30, 0.29, 0.22)), rng, 0.70, 12, 0, UP, OSC)
            else:
                cote_geante(b, rng, k, w)
            p = ligne_de_cote(k, w)[39]
            for _ in range(4):                                                                         # les pierres qui la calent
                r = rng.uniform(0.45, 0.95)
                q, f = rocher(rng, (r * 1.3, r * 0.9, r), 13, 2, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
                poser_rocher(b, rng, q, f, (p[0] + rng.normal(0.25 * w, 0.42), 0, p[2] + rng.normal(0, 0.50)), 'roc', GALET * rng.uniform(0.74, 0.96), 0.25, rng.uniform(0, 360), 0.06)

    def entre(k, w, t0, t1, creux=0.45):
        """La nappe tendue de la côte k à la suivante, vue du milieu de la salle."""
        i, j = (k, k + 1) if w < 0 else (k + 1, k)
        A, Z_ = ligne_de_cote(i, w), ligne_de_cote(j, w)
        prend = lambda P, t: np.stack([np.interp(t * 43, np.arange(44), P[:, c]) for c in range(3)], -1)

        def S(u, v):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            t = t0 + (t1 - t0) * v
            return prend(A, t) * (1 - u[..., None]) + prend(Z_, t) * u[..., None] + np.array((-w, 0.10, 0)) * (0.30 + creux * np.sin(np.pi * u) * np.sin(np.pi * np.clip(v * 1.1, 0, 1)) + 0.05 * np.sin(u * 11 + v * 4))[..., None]
        return S
    for k, w, t0, t1, ton, mat, signe_ in ((3, -1, 0.36, 0.80, VOILE_, 'toile', 'baleine'), (6, -1, 0.34, 0.76, ROUILLE_ * 1.1, 'toile', None), (4, 1, 0.36, 0.82, SAUGE * 1.15, 'toile', 'poissons'), (0, 1, 0.33, 0.62, VOILE_, 'toile', None), (6, 1, 0.36, 0.80, np.array((0.78, 0.66, 0.54)), 'basane', None)):
        b, S = e.partie('cage_g' if w < 0 else 'cage_d'), entre(k, w, t0, t1)
        lambeau(b, S, rng, 2.2, 5.4, ton, mat, 0.30, (0.05, 0.05, 0.08), ((0.30, 0.72, 0.14), (0.74, 0.40, 0.10)), (21, 37), None, 0.10, 0.02)
        if signe_:
            u, v = np.meshgrid(np.linspace(0.14, 0.86, 13), np.linspace(0.16, 0.50, 13), indexing='ij')
            signe_sur(b, 3, signe_, S(u, v) + X * -w * 0.03, ROUILLE_ if ton is VOILE_ else VOILE_)
    for k, w in ((1, -1), (5, 1)):
        filet_pendu(e.partie('cage_g' if w < 0 else 'cage_d'), entre(k, w, 0.32, 0.72), rng, (0.44, 0.58, 0.56), (11, 15), 5)


def pendu(b, k, w, t, long, chose, rng, maillon=0.22):
    """Une chose pendue à une côte par sa chaîne ; t : où, le long de la côte."""
    q = ligne_de_cote(k, w)[int(t * 43)] - UP * 0.30
    chaine(b, q + UP * 0.1, q - UP * long, 0.0, maillon, maillon * 0.12, 'forge', (0.50, 0.44, 0.42))
    b.merge(chose, q - UP * long)
    return q - UP * long


def grand_foyer(rng, allume=True):
    """Le feu du troll : un cercle de blocs, des troncs, sa marmite pendue à trois mâts rompus."""
    b = Bag()
    for i in range(13):
        a = 2 * np.pi * i / 13
        s = rng.uniform(0.50, 0.68)
        p, f = rocher(rng, (s * 1.15, s * 0.80, s * 0.80), 13, 2, 0.03, None, ((0.8, 0.04),), 0.75, 0.42)
        poser_rocher(b, rng, p, f, (math.sin(a) * 1.20, 0, math.cos(a) * 1.20), 'roc', GALET * rng.uniform(0.66, 0.86), 0.25, math.degrees(a), 0.06)
    for i in range(7):
        a = 2 * np.pi * i / 7 + 0.3
        d = np.array((math.sin(a), 0, math.cos(a)))
        bois_flotte(b, d * 0.98 + UP * 0.10, d * -0.12 + UP * 0.72, 0.095, rng, (0.42, 0.36, 0.34), 0.03, 1)
    braises(b, (0, 0.10, 0), 0.92, rng, 40, 0.24)
    for k in range(3):
        a = 2 * np.pi * k / 3 + 0.9
        d = np.array((math.sin(a), 0, math.cos(a)))
        bois_flotte(b, d * 1.95, d * -0.28 + UP * 4.05, 0.115, rng, FLOTTE_ * 0.80, 0.02, 1, n=12)
    ligature(b, (0, 3.55, 0), UP, 0.24, 0.30, 0.034, 0.88)
    h = chaudron(b, (0, 1.42, 0), 0.72, 0.78, 'forge', (0.46, 0.44, 0.46), rng, (0.62, 0.54, 0.34))
    chaine(b, (0, 3.50, 0), h, 0.0, 0.20, 0.024, 'forge', (0.50, 0.44, 0.42))
    if allume:
        feu(b, (0, 0.52, 0), 1.35, 14.0, 3.6, 0, (1.0, 9.0))
    else:
        b.flames.append([0, 0.52, 0, 1.35])
    return b


def butin(e, rng):
    """Ce que le troll a tiré des épaves : tonneaux, ancre, barque pendue, cloche, trésor, sa couche."""
    g, d, m = e.partie('butin_g'), e.partie('butin_d'), e.partie('tresor')
    tresor(m, (-0.4, 0, -9.5), 2.6, 1.15, 0.62, rng, 130)
    for x, z, a, k in ((-1.9, -9.0, 30, 1.0), (2.6, -9.2, -24, 1.1)):
        bouclier_rond_(m, (x, 0.62, z), unit((math.sin(math.radians(a)), 0.45, math.cos(math.radians(a)))), 0.62 * k, rng, (SAUGE, ROUILLE_)[int(x > 0)])
    for x, z, w in ((-0.9, -8.6, 0.25), (1.5, -8.7, -0.30)):
        harpon(m, (x, 0.0, z), (x + w * 1.2, 2.45, z - 0.35), rng, Z, FLOTTE_, 0.60, True)
    # l'ancre, couchée sur le flanc, une patte en l'air
    o = Bag()
    ancre_marine(o, (0, 0, 0), rng, 3.2, 0)
    M = np.stack([UP, unit((0.86, 0.0, 0.50)), np.cross(UP, unit((0.86, 0.0, 0.50)))], 1)
    g.merge(o, (-10.9, 1.02, 0.4), matrix=turn(0, 8, 0) @ M)
    # des tonneaux, des caisses, un filet jeté dessus
    for x, z, k, a in ((8.0, -2.2, 1.35, 0), (9.2, -3.1, 1.45, 30), (7.9, -3.7, 1.25, 60)):
        d.merge(tonneau(0.36, 1.02, 20, 'chene', np.asarray(FUME) * 1.25, 'fer', rng), (x, 0, z), a, scale=k)
    o = Bag()
    o.merge(tonneau(0.36, 1.02, 20, 'chene', np.asarray(FUME) * 1.25, 'fer', rng), (0, 0, 0))
    d.merge(o, (6.4, 0.48, -1.2), 62, 90, scale=1.3)
    d.merge(caisse(1.25, 0.95, 1.05, rng, 'bois', FLOTTE_ * 0.86, 3, 0.012), (10.0, 0, -0.9), -18)
    g.merge(caisse(1.15, 0.85, 1.0, rng, 'bois', FLOTTE_ * 0.86, 3, 0.012), (-9.6, 0, -4.3), 24)
    g.merge(tonneau(0.36, 1.02, 20, 'chene', np.asarray(FUME) * 1.25, 'fer', rng), (-8.2, 0, -5.0), 10, scale=1.4)
    # la couche : des voiles et des peaux
    for x, z, a, l, w, h, ton, mat in ((6.6, -6.9, 14, 3.6, 2.1, 0.42, (0.62, 0.50, 0.42), 'fourrure'), (6.2, -6.6, -8, 2.8, 1.5, 0.62, (0.86, 0.80, 0.72), 'fourrure'), (8.0, -7.4, 30, 1.4, 0.9, 0.80, SAUGE, 'laine')):
        o = Bag()
        coussin(o, (0, 0, 0), l, w, h, ton, mat)
        d.merge(o, (x, 0.02, z), a)
    # ce qui pend aux côtes
    for k, w, t, long in ((1, 1, 0.34, 2.9), (5, -1, 0.34, 2.7), (3, 1, 0.30, 3.3), (2, -1, 0.31, 3.2)):
        o = lanterne(3, 5.4, rng, True, (5, 2))
        o.lights = [[*q[:3], MER, 9.5, 2.3, *q[6:]] for q in o.lights]
        pendu(d if w > 0 else g, k, w, t, long, o, rng)
    o = Bag()
    cloche(o, -0.30, 1.05, 0.62, 'laiton', (0.80, 0.80, 0.70))
    pendu(g, 4, -1, 0.27, 3.0, o, rng)
    o = Bag().merge(barque_plate(rng), (0, 0, 0), 90, scale=2.0)
    lo = -0.10
    q0, q1 = ligne_de_cote(6, 1)[13], ligne_de_cote(7, 1)[13]
    c = np.array(((q0[0] + q1[0]) / 2 + 0.2, 4.9, (q0[2] + q1[2]) / 2 + 0.5))
    d.merge(o, c + UP * lo, 0, 0, 8)
    for q, z in ((q0, 1.5), (q1, -1.5)):
        for s in (-1, 1):
            cord(d, [q - UP * 0.3, c + np.array((s * 0.72, 0.42, z))], 0.030, 6, 0.9)
    # les restes des repas
    r = e.partie('restes')
    poisson_sec(r, (-7.0, 0.05, 7.4), 3.0, rng, cap=52)
    for x, z, a, l in ((4.4, 6.2, 20, 0.85), (-2.4, -5.8, 80, 0.75), (9.6, 9.6, -30, 0.95), (-5.6, -2.4, 140, 0.80), (3.2, 9.8, 64, 0.70), (5.2, 1.4, 110, 0.65)):
        v = turn(a) @ X * l / 2
        os_long(r, np.array((x, 0.085, z)) - v, np.array((x, 0.10, z)) + v, 0.085, tints(rng, OSC, 0.05))
    for x, z, a, l, s in ((-3.6, 7.8, 24, 0.90, 'taureau'), (3.9, 4.0, -28, 0.75, 'belier'), (-5.0, -4.6, 60, 0.80, 'taureau')):
        crane_cornu(r, (x, 0.30 * l, z), unit((math.sin(math.radians(a)), -0.20, math.cos(math.radians(a)))), UP, l, rng, OSC, sorte=s)
    eboulis(r, rng, [(11.5, 3.0, 2.2, 14), (-12.0, -7.0, 2.4, 14), (12.0, -9.0, 2.2, 12), (-12.0, 7.5, 2.0, 12)], (0.62, 0.63, 0.68), 'roc', (0.30, 0.90))


def arene(e):
    """Toute la caverne : le troll au milieu, l'entrée vers +z."""
    rng = e.rng
    g = rocher_creux(e, rng)
    cages(e, rng)
    e.partie('crane').merge(crane_du_colosse(rng, 52.0), (-0.45, -0.14, -13.4), 2, 0, 4)
    p = e.partie('poings')
    p.merge(poing(rng), (-7.7, 0, 9.4), 24)
    p.merge(poing(rng), (7.9, 0, 9.0), -30)
    f = e.partie('feux')
    f.merge(grand_foyer(rng), (-4.5, 0, 1.4), 20)
    terre_battue(f, -4.5, 1.4, 2.1, 2.0, rng, (0.58, 0.54, 0.52), 0.055)
    c = feu_de_carapace(rng, 1.15, True, 13.0, 3.4)
    for x, z in ((6.3, 4.4), (-6.6, -8.4), (6.0, -9.6), (-5.0, 11.4), (5.3, 11.0)):
        f.merge(c, (x, 0, z), 40 * x, scale=1.35)
    butin(e, rng)
    haut = e.partie('stalactites')
    stalactites(g, haut, rng, [(x, z) for x, z in zip(rng.uniform(-15, 15, 60), rng.uniform(-16, 14, 60)) if abs(x) > 4.0], (0.66, 0.67, 0.72), 'roc', (0.8, 3.0), (0.12, 0.36), 6.5, echelle=1.3)
