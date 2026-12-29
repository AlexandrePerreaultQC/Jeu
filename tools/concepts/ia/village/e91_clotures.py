"""91. Les clôtures : une travée de 2,4 m et son poteau (1,05 m), un portillon, une auge, une barre où attacher les chevaux (1,9 m).
Cinq parties, chacune bâtie autour de son origine : « travee » (de x = 0 à 2,4), « poteau », « portillon » (ses gonds en 0), « auge », « attache » ; « suite » les répète pour la photo.
python e91_clotures.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

Z0 = -0.9
POTEAUX = ((-2.5, Z0), (-0.1, Z0), (1.5, Z0), (1.5, Z0 - 2.4))
PLACES = {'travee': (-2.5, 0, Z0), 'poteau': (-2.5, 0, Z0), 'portillon': (-0.02, 0, Z0), 'auge': (-1.45, 0, 0.55), 'attache': (2.72, 0, 0.35)}


def poser(e, travee, poteau, portillon, auge, attache, ouvert=24):
    parts = {}
    for nom, fait in (('travee', travee), ('poteau', poteau), ('portillon', portillon), ('auge', auge), ('attache', attache)):
        parts[nom] = Bag()
        fait(parts[nom], e.rng)
        e.partie(nom).merge(parts[nom], PLACES[nom], -ouvert if nom == 'portillon' else 0)
    s = e.partie('suite')
    s.merge(parts['travee'], (1.5, 0, Z0), 90)
    for x, z in POTEAUX[1:]:
        s.merge(parts['poteau'], (x, 0, z), 0 if x < 1 else 90)
    e.arret['places'] = PLACES


def brin(b, pts, r, rng, tint, mat='chene', cotes=6):
    return tube(b, mat, pts, (r, r * 0.92, r * 0.7), cotes, tint=tints(rng, tint, 0.14, 0.016), rng=rng, bump=0.12, seed=int(rng.integers(1e6)))


def clayonnage(b, x0, x1, y0, y1, rng, tint=(0.68, 0.66, 0.65), pas=0.30, serre=0.034, r=0.0172, pieux=True, haut=None):
    """Des branches souples tressées entre des pieux."""
    n = int(round((x1 - x0) / pas))
    xs = np.linspace(x0, x1, n + 1)
    if pieux:
        for i, x in enumerate(xs[1:-1]):
            h = (haut or y1 + 0.12) + rng.uniform(-0.03, 0.05)
            brin(b, [(x, -0.12, 0), (x + rng.uniform(-0.01, 0.01), h * 0.5, 0), (x + rng.uniform(-0.02, 0.02), h, 0)], 0.026, rng, np.asarray(tint) * 0.82, cotes=7)
    k = 0
    y = y0
    while y < y1:
        a, z = rng.uniform(-0.05, 0.10), rng.uniform(-0.05, 0.10)
        if k % 5 == 2:
            a = rng.uniform(0.2, 0.8)
        q = np.concatenate([[x0 + a], xs[(xs > x0 + a + 0.05) & (xs < x1 - z - 0.05)], [x1 - z]])
        p = []
        for x in q:
            i = (x - x0) / (xs[1] - xs[0])
            p.append((x, y + rng.uniform(-0.006, 0.006), 0.034 * np.cos(np.pi * (i + k))))
        brin(b, spline(p, 2 * len(p) + 1), r * rng.uniform(0.8, 1.2), rng, tint, cotes=5)
        y += serre * rng.uniform(0.86, 1.12)
        k += 1
    return b


def cadre_de_fer(b, x, y, r, large=0.040, mat='forge', tint=FER, z=0.0):
    q = np.array([(-r, r), (r, r), (r, -r), (-r, -r), (-r, r)]) * 1.02
    return bande(b, mat, np.stack([q[:, 0] + x, np.full(5, y), q[:, 1] + z], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), large, 0.005, tint, caps=False)


def eau(b, x0, x1, z0, z1, y, rng):
    P = np.stack(np.meshgrid(np.linspace(x0, x1, 9), np.linspace(z0, z1, 5), indexing='ij'), -1)
    P = np.stack([P[..., 0], y + 0.003 * np.sin(P[..., 0] * 17 + P[..., 1] * 11), P[..., 1]], -1)
    uv = P[..., (0, 2)] / 0.5
    return grid(b, 'verre', P, uv, np.broadcast_to((0.36, 0.52, 0.56), P.shape), np.broadcast_to(Y, P.shape), np.dot(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]), Y) > 0)


# --- 91.1 -------------------------------------------------------------------------------------------------------------------

F1 = np.asarray(FUME)


def travee_1(b, rng):
    clayonnage(b, 0.05, 2.35, 0.06, 0.70, rng)
    grume(b, (-0.04, 0.905, 0), (2.44, 0.905, 0), 0.048, rng, tint=(0.60, 0.57, 0.55), cotes=9, noeuds=3, mousse=0.8, courbe=0.02)
    for x in (0.62, 1.22, 1.80):
        ligature(b, (x, 0.905, 0), X, 0.050, 0.055, 0.010, 0.85)
        brin(b, [(x, 0.60, 0.0), (x, 0.90, 0.0)], 0.024, rng, (0.55, 0.535, 0.53))


def poteau_1(b, rng, haut=1.12, tete=True):
    poutre(b, 'chene', (0, -0.15, 0), (0, haut, 0), 0.150, 0.150, Z, F1, 0.020, rng, 0.6)
    for y in (0.80, 1.02):
        cadre_de_fer(b, 0, y, 0.076)
    frise(b, 1, 'spirales', (0, 0.76, 0.0765), (0, 0.24, 0.0765), Z, 0.10, GRAVE[1])
    if tete:                                                                                            # un crâne de bélier au sommet
        belier(b, (0, haut + 0.02, 0.045), 0.30, rng)


def belier(b, at, k, rng):
    """Crâne de bélier, ses deux cornes en spirale ; k : largeur."""
    o = Bag()
    lathe(o, 'os', [(0, -0.66), (0.10, -0.655), (0.135, -0.60), (0.125, -0.44), (0.15, -0.26), (0.235, -0.10), (0.265, 0.02), (0.235, 0.17), (0.13, 0.28), (0, 0.30)], 14, tint=(0.82, 0.81, 0.77))
    for mat, parts in o.mats.items():
        for v, f, uv, c, n in parts:
            fente = np.exp(-((np.abs(v[:, 0]) - 0.055) / 0.030) ** 2) * (v[:, 1] < -0.52)                       # les naseaux
            v[:] = v * (1.0, 1.0, 0.80) + np.stack([0 * v[:, 0], 0 * v[:, 0], 0.08 - v[:, 1] * 0.22], 1)
            c[:] = c * (1 - 0.8 * fente[:, None] * (v[:, 2:3] > 0.2))
    for s in (-1, 1):
        boule(o, 'lisse', (s * 0.160, -0.045, 0.235), 0.060, (0.05, 0.05, 0.05), 9, 6)
        anneau(o, 'os', (s * 0.166, -0.045, 0.262), (s * 0.55, 0.05, 1), 0.062, 0.018, (0.78, 0.77, 0.73), 12, 6)
        a = np.linspace(0, 1, 27)
        t = a * 2 * np.pi * 1.22 - 0.15
        r = 0.34 * (1 - 0.60 * a)
        p = np.stack([s * (0.13 + 0.46 * a ** 0.9), -0.12 + r * np.cos(t), -0.02 - r * np.sin(t)], 1)
        tube(o, 'os', p, np.interp(a, (0, 0.5, 1), (0.110, 0.082, 0.018)), 9, tint=(0.52, 0.48, 0.44), rng=rng, bump=0.20, seed=4)
    return b.merge(o, at, 0, -14, scale=k)


def portillon_1(b, rng):
    L = 1.44
    for k in range(7):
        x = 0.05 + (k + 0.5) * (L - 0.06) / 7
        h = 1.02 + 0.06 * np.sin(k * 2.3) + rng.uniform(-0.02, 0.02)
        poutre(b, 'chene', (x, 0.10, 0), (x, h, 0), 0.185, 0.034, Z, tints(rng, F1 * 1.05, 0.10), 0.006, rng, 0.5)
    for y in (0.28, 0.82):
        poutre(b, 'chene', (0.02, y, -0.034), (L, y, -0.034), 0.034, 0.100, Y, F1 * 0.9, 0.008, rng)
    poutre(b, 'chene', (0.08, 0.31, -0.034), (L - 0.06, 0.79, -0.034), 0.034, 0.090, Y, F1 * 0.88, 0.008, rng)
    for y in (0.28, 0.82):                                                                              # pentures en volutes
        bande(b, 'forge', [(-0.03, y, 0.020), (0.50, y, 0.020), (0.98, y, 0.020)], Z, 0.050, 0.006, FER, n=9, scale=(1.0, 0.45))
        for s in (-1, 1):
            a = np.linspace(0, 1, 13)
            r = 0.085 * (1 - 0.68 * a)
            t = a * 5.6 + np.pi / 2 * 0
            tube(b, 'forge', np.stack([0.80 + 0.12 * a + r * np.sin(t), y + s * (0.012 + 0.085 - r * np.cos(t)), 0 * a + 0.022], 1), (0.011, 0.007), 6, tint=FER)
        for x in (0.08, 0.30, 0.55, 0.78):
            rivet(b, (x, y, 0.026), Z, 0.011)
        anneau(b, 'forge', (-0.035, y, 0.010), Y, 0.022, 0.010, FER, 12, 6)
    poignee(b, (L - 0.13, 0.60, 0.018), Z, 0.050)
    signe(b, 1, 'triquetra', (L * 0.52, 0.55, 0.0175), Z, 0.30, tint=(0.66, 0.68, 0.70))


def auge_1(b, rng):
    """Un tronc évidé, cerclé de fer, sur deux billots."""
    L, r = 0.92, 0.255
    a = np.radians(np.linspace(-98, 98, 15))
    y0 = 0.40
    for (rr, mat, t, dehors) in ((r, 'ecorce', (0.62, 0.58, 0.55), 1), (r - 0.055, 'chene', F1 * 0.95, -1)):
        xs = np.linspace(-L, L, 9)
        P = np.stack([np.stack([np.full(15, x), y0 - np.cos(a) * rr * (1 + 0.03 * np.sin(4 * a + x * 3)), np.sin(a) * rr], 1) for x in (xs if dehors > 0 else xs * 0.93)])
        N = np.stack([0 * a, -np.cos(a), np.sin(a)], 1)[None] * dehors * np.ones((9, 1, 1))
        uv = np.stack([np.repeat((xs / TILE[mat][0])[:, None], 15, 1), np.repeat((a * rr / TILE[mat][1])[None], 9, 0)], -1)
        c = teinte(t) * np.interp(-np.cos(a), (-1, 0, 0.2), (0.62, 0.95, 1.05))[None, :, None] * np.ones(P.shape)
        if dehors > 0:
            c = c * mix(np.ones(3), np.array((0.72, 0.88, 0.50)), 0.5 * np.clip(np.sin(xs * 4 + 1), 0, 1)[:, None, None])
        grid(b, mat, P, uv, np.clip(c, 0, 1), N, np.dot(np.cross(P[1, 7] - P[0, 7], P[0, 8] - P[0, 7]), N[0, 7]) > 0)
    for s in (-1, 1):                                                                                    # les deux bouts, sciés, et les bords
        a2 = np.radians(np.linspace(98, -98, 13))
        prisme(b, 'ecorce', [(-s * 0.05 + s * L, y0, 0), (s * L * 1.004, y0, 0)][::s], np.stack([np.sin(a2) * r, -np.cos(a2) * r], 1), Y, (0.62, 0.58, 0.55), None, rng, None, None, True, 1, (0.88, 0.82, 0.76))
        poutre(b, 'chene', (-L, y0 + 0.030, s * (r - 0.030)), (L, y0 + 0.030, s * (r - 0.030)), 0.062, 0.022, Y, F1 * 1.25, 0.006, rng)
        planche(b, 'chene', (s * L * 0.925, y0 - 0.09, -r * 0.80), (s * L * 0.925, y0 - 0.09, r * 0.80), 0.26, 0.030, (-s, 0, 0), F1 * 0.9, 0.004, rng)
    for x in (-0.60, 0.60):
        bande(b, 'forge', np.stack([np.full(15, x), y0 - np.cos(a) * r * 1.035, np.sin(a) * r * 1.035], 1), np.stack([0 * a, -np.cos(a), np.sin(a)], 1), 0.050, 0.006, FER, caps=False)
        grume(b, (x, 0.085, -0.30), (x, 0.085, 0.30), 0.090, rng, noeuds=0, cotes=10, courbe=0)
    eau(b, -L * 0.92, L * 0.92, -r * 0.78, r * 0.78, y0 - 0.075, rng)
    sculpture(b, 'corbeau', 'forge', (0.52, y0 + 0.045, r - 0.03), (0.4, 0, -1), Y, 0.30, (0.30, 0.31, 0.35))


def attache_1(b, rng):
    for s in (-1, 1):
        x = s * 0.80
        poutre(b, 'chene', (x, -0.12, 0), (x, 1.06, 0), 0.130, 0.130, Z, F1, 0.018, rng, 0.6)
        cadre_de_fer(b, x, 0.72, 0.066)
        sculpture(b, 'dragon', 'chene', (x, 1.03, 0), (s, 0.45, 0.0), Y, 0.34, F1 * 1.1, 1400, s < 0)
        yeux(b, (x, 1.03, 0), (s, 0.45, 0), Y, 0.34, (0.80, 0.30, 0.08))
        frise(b, 1, 'torsade', (x, 0.66, 0.0665), (x, 0.18, 0.0665), Z, 0.09, GRAVE[1])
    poutre(b, 'chene', (-0.98, 0.93, 0), (0.98, 0.93, 0), 0.090, 0.090, Y, F1 * 1.05, 0.020, rng, 0.9, bouts=1)
    for x in (-0.42, 0.0, 0.42):
        poignee(b, (x, 0.925, 0.046), Z, 0.048)
        bande(b, 'forge', [(x - 0.10, 0.93, 0.0465), (x - 0.10, 0.978, 0.0), (x - 0.10, 0.93, -0.0465), (x - 0.10, 0.882, 0.0), (x - 0.10, 0.93, 0.0465)], [Z, Y, -Z, -Y, Z], 0.028, 0.004, FER, caps=False) if x else None
    cord(b, spline([(0.42, 0.855, 0.055), (0.40, 0.62, 0.075), (0.44, 0.36, 0.065), (0.38, 0.30, 0.085), (0.34, 0.44, 0.075)], 15), 0.0125, 6, 0.85)      # une longe oubliée


def hautes_terres(e):
    poser(e, travee_1, poteau_1, portillon_1, auge_1, attache_1)
    e.salir(0.20, 0.45, (0.64, 0.62, 0.52))


# --- 91.2 -------------------------------------------------------------------------------------------------------------------

M2 = np.asarray(MIEL)
CREME = np.array((0.88, 0.84, 0.76))


def palis(b, x, y0, y1, large, rng, tint, z=0.0, epais=0.020, forme='lance'):
    """Une latte de palissade au sommet découpé."""
    w = large / 2
    haut = {'lance': [(w, -0.10), (w * 0.62, -0.075), (w * 0.95, -0.045), (0, 0.035), (-w * 0.95, -0.045), (-w * 0.62, -0.075), (-w, -0.10)],
            'rond': [(w, -0.05), (w * 0.70, -0.010), (0, 0.012), (-w * 0.70, -0.010), (-w, -0.05)]}[forme]
    contour = [(-w, y0), (w, y0)] + [(p, y1 + q) for p, q in haut]
    return lame(b, [(q, -p) for p, q in contour], (x, 0, z), Y, -X, epais, 0.10, tint, 1.12, 'chene', (y1 * 0.5, 0))


def travee_2(b, rng):
    for y in (0.34, 0.80):
        poutre(b, 'chene', (0.04, y, -0.026), (2.36, y, -0.026), 0.040, 0.075, Y, M2 * 0.92, 0.008, rng)
    n = 15
    for k in range(n):
        x = 0.15 + k * 2.10 / (n - 1)
        h = 0.93 + 0.075 * np.sin(np.pi * k / (n - 1))
        palis(b, x, 0.09, h, 0.088, rng, tints(rng, M2, 0.06), 0.006)
        for y in (0.34, 0.80):
            rivet(b, (x, y, 0.017), Z, 0.0075, 'laiton', OR, cotes=6)


def poteau_2(b, rng, haut=1.06):
    poutre(b, 'chene', (0, -0.15, 0), (0, haut, 0), 0.125, 0.125, Z, M2 * 0.96, 0.012, rng, 0.4)
    poutre(b, 'chene', (0, -0.15, 0), (0, 0.10, 0), 0.160, 0.160, Z, M2 * 0.80, 0.012, rng)
    poutre(b, 'chene', (0, haut, 0), (0, haut + 0.035, 0), 0.170, 0.170, Z, M2, 0.012, rng)
    for y in (0.22, 0.98):
        cadre_de_fer(b, 0, y, 0.063, 0.030, 'laiton', OR)
    sculpture_pomme(b, (0, haut + 0.03, 0), 0.050)
    frise(b, 2, 'losanges', (0, 0.90, 0.0640), (0, 0.30, 0.0640), Z, 0.080, GRAVE[2])


def portillon_2(b, rng):
    L = 1.44
    for x in (0.05, L - 0.04):
        poutre(b, 'chene', (x, 0.08, 0), (x, 1.06, 0), 0.075, 0.050, Z, M2, 0.008, rng)
        sculpture_pomme(b, (x, 1.06, 0), 0.030)
    for y, t in ((0.16, 0.10), (0.62, 0.075)):
        poutre(b, 'chene', (0.05, y, 0), (L - 0.04, y, 0), 0.045, t, Y, M2 * 0.95, 0.008, rng)
    xs = np.linspace(0.05, L - 0.04, 15)
    arche = np.stack([xs, 0.98 + 0.20 * np.sin(np.pi * np.linspace(0, 1, 15)), 0 * xs], 1)
    prisme(b, 'chene', arche, pan(0.045, 0.070, 0.008), Y, M2, None, rng)
    for k in range(9):
        x = 0.05 + (k + 1) * (L - 0.09) / 10
        balustre(b, (x, 0.66, 0), 0.29 + 0.20 * np.sin(np.pi * (x - 0.05) / (L - 0.09)), 0.021, 'chene', tints(rng, M2, 0.05), rng, 9)
    for k in range(5):
        planche(b, 'chene', (0.09, 0.255 + 0.076 * k, 0.012), (L - 0.08, 0.255 + 0.076 * k, 0.012), 0.074, 0.022, Z, tints(rng, (0.66, 0.20, 0.17), 0.04), 0.003, rng, use=0.25)
        planche(b, 'chene', (L - 0.08, 0.255 + 0.076 * k, -0.012), (0.09, 0.255 + 0.076 * k, -0.012), 0.074, 0.010, -Z, tints(rng, M2 * 0.9, 0.05), 0.003, rng)
    signe(b, 2, 'soleil', (L / 2, 0.41, 0.0135), Z, 0.34)
    for y in (0.22, 0.90):
        bande(b, 'laiton', [(-0.03, y, 0.028), (0.34, y, 0.028)], Z, 0.045, 0.005, OR, n=5, scale=(1.0, 0.5))
        for x in (0.05, 0.16, 0.26):
            rivet(b, (x, y, 0.033), Z, 0.008, 'laiton', VIEIL_OR)
        anneau(b, 'laiton', (-0.035, y, 0.012), Y, 0.020, 0.009, OR, 12, 6)
    poignee(b, (L - 0.045, 0.74, 0.026), Z, 0.038, 'laiton', OR)


def auge_2(b, rng):
    """Une auge de pierre taillée, son bec de laiton."""
    L, H, D, e = 1.80, 0.50, 0.62, 0.085
    for z in (-1, 1):
        block(b, 'taille', (0, 0.06 + H / 2, z * (D - e) / 2), (L, H, e), tints(rng, CREME, 0.04), None, 0.012)
    for x in (-1, 1):
        block(b, 'taille', (x * (L - e) / 2, 0.06 + H / 2, 0), (e, H, D - 2 * e), tints(rng, CREME * 0.97, 0.04), None, 0.006)
    block(b, 'taille', (0, 0.03, 0), (L + 0.08, 0.09, D + 0.08), CREME * 0.90, None, 0.018)
    block(b, 'taille', (0, 0.10, 0), (L - 0.1, 0.10, D - 0.1), CREME * 0.6)
    for z in (-1, 1):
        frise(b, 2, 'pampre', (-L * 0.47 * z, 0.375, z * D / 2), (L * 0.47 * z, 0.375, z * D / 2), (0, 0, z), 0.17, GRAVE[2], retrait=0.004)
    for x in (-1, 1):
        signe(b, 2, 'tour', (x * L / 2, 0.32, 0), (x, 0, 0), 0.30, tint=(0.50, 0.10, 0.08), retrait=0.004)
        for z in (-1, 1):
            tournage(b, 'taille', [(0.050, 0.07), (0.050, 0.12), (0.036, 0.15), (0.040, 0.32), (0.036, 0.48), (0.050, 0.51), (0.050, 0.57), (0, 0.57)], (x * (L / 2 + 0.005), 0, z * (D / 2 + 0.005)), cotes=10, tint=CREME * 1.03)
    eau(b, -L / 2 + e, L / 2 - e, -D / 2 + e, D / 2 - e, 0.47, rng)
    block(b, 'taille', (0, 0.60, -D / 2 - 0.02), (0.30, 1.18, 0.24), CREME * 0.98, None, 0.020)                      # la borne et son bec
    block(b, 'taille', (0, 1.21, -D / 2 - 0.02), (0.38, 0.09, 0.32), CREME, None, 0.020)
    sculpture_pomme(b, (0, 1.24, -D / 2 - 0.02), 0.075)
    signe(b, 2, 'balance', (0, 1.02, -D / 2 + 0.10), Z, 0.20, retrait=0.004)
    tournage(b, 'laiton', [(0.060, 0), (0.060, 0.012), (0.030, 0.020), (0.026, 0.05)], (0, 0.80, -D / 2 + 0.10), Z, 14, OR)
    tube(b, 'laiton', spline([(0, 0.80, -D / 2 + 0.14), (0, 0.815, -D / 2 + 0.22), (0, 0.77, -D / 2 + 0.28)], 7), (0.026, 0.022, 0.026), 10, tint=OR)
    tube(b, 'verre', [(0, 0.77, -D / 2 + 0.28), (0, 0.66, -D / 2 + 0.295), (0, 0.47, -D / 2 + 0.30)], (0.016, 0.012, 0.018), 8, tint=(0.62, 0.80, 0.86))


def attache_2(b, rng):
    for s in (-1, 1):
        x = s * 0.80
        tournage(b, 'chene', [(0.095, -0.10), (0.095, 0.10), (0.060, 0.14), (0.052, 0.22), (0.076, 0.46), (0.072, 0.62), (0.050, 0.80), (0.074, 0.84), (0.074, 1.02), (0.050, 1.05)], (x, 0, 0), cotes=14, tint=M2, rng=rng)
        for y, r in ((0.17, 0.060), (0.815, 0.062)):
            tournage(b, 'laiton', [(r - 0.010, y - 0.016), (r, y - 0.012), (r, y + 0.012), (r - 0.010, y + 0.016)], (x, 0, 0), cotes=14, tint=OR)
        sculpture_pomme(b, (x, 1.045, 0), 0.052)
    tournage(b, 'chene', [(0.020, -0.99), (0.040, -0.98), (0.050, -0.93), (0.036, -0.88), (0.040, 0.0), (0.036, 0.88), (0.050, 0.93), (0.040, 0.98), (0.020, 0.99)], (0, 0.93, 0), X, 12, M2 * 1.02, rng)
    for x in (-0.45, 0.0, 0.45):
        tournage(b, 'laiton', [(0.040, x - 0.022), (0.047, x - 0.018), (0.047, x + 0.018), (0.040, x + 0.022)], (0, 0.93, 0), X, 14, OR)
        anneau(b, 'laiton', (x, 0.845, 0), Z, 0.044, 0.0075, OR, 18, 7)
    tube(b, 'basane', spline([(0.45, 0.80, 0.015), (0.47, 0.55, 0.03), (0.42, 0.34, 0.03), (0.37, 0.42, 0.035), (0.40, 0.62, 0.03)], 15), 0.010, 6, tint=CUIR_ROUGE)


def bourg(e):
    poser(e, travee_2, poteau_2, portillon_2, auge_2, attache_2)
    e.salir(0.16, 0.30)


# --- 91.3 -------------------------------------------------------------------------------------------------------------------

D3 = np.asarray(DERIVE)
PEINT = ((0.27, 0.45, 0.56), (0.62, 0.24, 0.20), (0.92, 0.91, 0.88))


def flotte(b, a, z, r, rng, tint=None, courbe=0.03):
    """Une branche de bois flotté, lisse et tordue."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    t = np.linspace(0, 1, 5)[:, None]
    p = a + (z - a) * t + np.sin(np.pi * t) * rng.normal(0, courbe, 3) * (1, 1, 0.5)
    return tube(b, 'bois', spline(p, 11), (r * 0.8, r * 1.05, r, r * 0.55), 7, tint=tints(rng, D3 if tint is None else tint, 0.10, 0.014), rng=rng, bump=0.12, seed=int(rng.integers(1e6)))


def travee_3(b, rng):
    for k, y in enumerate((0.16, 0.27, 0.40)):
        flotte(b, (-0.06 + rng.uniform(0, 0.06), y, 0.03 * (-1) ** k), (2.46 - rng.uniform(0, 0.06), y + rng.uniform(-0.03, 0.03), 0.03 * (-1) ** k), 0.040, rng)
    # deux bordés d'épave, encore peints
    prisme(b, 'bois', spline([(-0.03, 0.555, 0.022), (1.2, 0.53, 0.026), (2.43, 0.56, 0.022)], 7), pan(0.020, 0.120, 0.004), Y, PEINT[0], None, rng)
    prisme(b, 'bois', spline([(0.02, 0.700, 0.026), (1.2, 0.675, 0.020), (2.38, 0.690, 0.026)], 7), pan(0.020, 0.105, 0.004), Y, PEINT[2], None, rng)
    flotte(b, (-0.08, 0.93, 0.0), (2.48, 0.91, 0.0), 0.046, rng, D3 * 1.06, 0.02)
    # un filet pend de la lisse, ses flotteurs
    xs = np.linspace(0.55, 1.95, 13)
    rows = [np.stack([xs + 0.015 * np.sin(q * 5), 0.935 - 0.62 * q - 0.05 * np.sin(np.pi * (xs - 0.55) / 1.4) * q, 0.052 + 0.035 * np.sin(q * 2.6) + 0.010 * np.sin(xs * 24 + q * 6)], 1) for q in np.linspace(0, 1, 8)]
    filet_jete(b, np.stack(rows, 1), flotteurs=(1, 4, 8, 11), rng=rng)
    for x in (0.30, 2.10):
        ligature(b, (x, 0.925, 0), X, 0.046, 0.06, 0.011, 0.95)
        flotte(b, (x, -0.05, 0.0), (x + 0.02, 0.96, 0.0), 0.030, rng)
    cord(b, [(2.10, 0.87, 0.05), (2.10, 0.78, 0.055)], 0.0065, 5, 0.92)
    tournage(b, 'verre', [(np.cos(t) * 0.062 if abs(t) < 1.5 else 0, np.sin(t) * 0.062) for t in np.linspace(-np.pi / 2, np.pi / 2, 9)], (2.10, 0.72, 0.062), cotes=14, tint=(0.40, 0.72, 0.68))


def poteau_3(b, rng, haut=1.10):
    p = spline([(0, -0.15, 0), (0.01, 0.40, 0.0), (0.0, 0.85, 0.0), (0.0, haut, 0)], 9)
    tube(b, 'bois', p, (0.098, 0.088, 0.084, 0.080), 11, tint=D3 * 0.98, rng=rng, bump=0.05, seed=8)
    tournage(b, 'bois', [(0.084, 0), (0.100, 0.01), (0.100, 0.05), (0.070, 0.085), (0, 0.095)], (0, haut - 0.01, 0), cotes=11, tint=D3 * 1.06, rng=rng)
    ligature(b, (0, 0.93, 0), Y, 0.092, 0.12, 0.016, 0.95)
    ligature(b, (0, 0.30, 0), Y, 0.098, 0.09, 0.016, 0.92)
    tournage(b, 'lisse', [(0.0885, 0.66), (0.0885, 0.78)], cotes=11, tint=(0.92, 0.91, 0.88))
    tournage(b, 'lisse', [(0.0895, 0.70), (0.0895, 0.74)], cotes=11, tint=(0.60, 0.17, 0.14))
    coquille(b, (0, 0.55, 0.093), Z, 0.085, Y)


def portillon_3(b, rng):
    """Un safran de barque : des bordés peints entre deux côtes de baleine."""
    L = 1.44
    for k, (y, w) in enumerate(((0.17, 0.155), (0.33, 0.155), (0.49, 0.155), (0.65, 0.155), (0.81, 0.150))):
        c = (PEINT[0], PEINT[2], PEINT[2], PEINT[0], (0.90, 0.90, 0.86))[k]
        x1 = L - 0.03 - 0.02 * abs(k - 2)
        planche(b, 'bois', (0.04, y, 0.016), (x1, y, 0.016), w, 0.024, Z, tints(rng, c, 0.05), 0.004, rng, use=0.9)
        planche(b, 'bois', (x1, y, -0.010), (0.04, y, -0.010), w, 0.010, -Z, tints(rng, D3 * 0.9, 0.06), 0.004, rng)
    for x, s in ((0.13, 1), (L - 0.17, -1)):
        p = spline([(x, 0.06, 0.036), (x + s * 0.05, 0.45, 0.050), (x + s * 0.02, 0.86, 0.040), (x - s * 0.06, 1.12, 0.020)], 11)
        tube(b, 'os', p, (0.044, 0.040, 0.036, 0.022), 9, flat=0.62, tint=IVOIRE, rng=rng, bump=0.05, seed=3)
        for y in (0.20, 0.52, 0.80):
            cord(b, [(x + s * 0.03 - 0.05, y, 0.022), (x + s * 0.035, y, 0.088), (x + s * 0.03 + 0.05, y, 0.022)], 0.010, 5, 0.95)
    flotte(b, (0.02, 0.955, 0.012), (L, 0.965, 0.012), 0.036, rng, D3 * 1.05, 0.012)
    signe(b, 3, 'ancre', (L / 2, 0.44, 0.0300), Z, 0.40, tint=(0.20, 0.34, 0.44))
    for y in (0.24, 0.82):                                                                                 # des gonds de corde
        for d in (-0.022, 0.0, 0.022):
            anneau(b, 'corde', (-0.02, y + d, 0.0), Y, 0.062, 0.011, (0.95, 0.95, 0.95), 14, 6, aplati=0.8)
    cord(b, spline([(L - 0.04, 0.96, 0.03), (L + 0.04, 0.90, 0.05), (L + 0.03, 0.74, 0.05), (L - 0.02, 0.80, 0.05), (L - 0.03, 0.94, 0.04)], 13), 0.013, 6, 0.95)


def auge_3(b, rng):
    """L'avant d'une barque, scié et calé : il tient l'eau comme il tenait la mer."""
    L, W, H = 1.86, 0.36, 0.42

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = np.sin(np.clip(t * 1.5 + 0.02, 0, 1) * np.pi / 2) ** 0.8
        a = f * np.pi / 2
        x = L * 0.55 - L * t - 0.18 * f ** 1.5 * (1 - t) ** 3
        y = 0.13 + H * (1 - f) ** 0.95 * (1 + 0.36 * (1 - t) ** 3)
        return np.stack([x, y, W * g * np.cos(a) ** 0.62], -1)
    bordage(b, 'bois', S, 4, (PEINT[1], D3 * 1.05, D3 * 1.0, D3 * 0.95), rng, 16, 0.016, 1.2, D3 * 0.8, f=(0.0, 0.985))
    for s in (1, -1):
        p = np.stack([S(t, 0.0) for t in np.linspace(0.0, 1.0, 13)]) * (1, 1, s) + (0, 0.004, 0)
        prisme(b, 'bois', p, pan(0.050, 0.030, 0.006), Y, (0.90, 0.90, 0.88), None, rng)
    prisme(b, 'bois', spline([S(0, 0.0) + (0.02, 0.10, 0), S(0, 0.0) + (0.02, 0, 0), S(0, 0.5) + (0.03, 0, 0), S(0, 0.95) + (0.02, 0, 0)], 9), pan(0.050, 0.070, 0.010), Z, D3 * 0.92, None, rng)
    x1 = L * 0.55 - L
    for k in range(3):
        planche(b, 'bois', (x1 - 0.005, 0.20 + 0.125 * k, W * 0.90), (x1 - 0.005, 0.20 + 0.125 * k, -W * 0.90), 0.122, 0.024, (-1, 0, 0), tints(rng, D3, 0.08), 0.004, rng)
        planche(b, 'bois', (x1 + 0.018, 0.20 + 0.125 * k, -W * 0.90), (x1 + 0.018, 0.20 + 0.125 * k, W * 0.90), 0.122, 0.010, (1, 0, 0), tints(rng, D3 * 0.8, 0.08), 0.004, rng)
    xs = np.linspace(x1 + 0.03, L * 0.55 - 0.16, 12)
    yw = 0.43
    half = np.array([np.interp(x, np.sort([S(t, 0.22)[0] for t in np.linspace(0, 1, 20)]), np.array([S(t, 0.22)[2] for t in np.linspace(0, 1, 20)])[::-1]) for x in xs]) * 0.97
    P = np.stack([np.stack([np.full(5, x), yw + 0.003 * np.sin(x * 17 + np.arange(5)), np.linspace(-h, h, 5)], 1) for x, h in zip(xs, half)])
    grid(b, 'verre', P, P[..., (0, 2)] / 0.5, np.broadcast_to((0.36, 0.52, 0.56), P.shape), np.broadcast_to(Y, P.shape), np.dot(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]), Y) > 0)
    for x in (-0.55, 0.45):                                                                                 # calée sur deux vertèbres
        tournage(b, 'os', [(0.13, 0.0), (0.105, 0.06), (0.12, 0.15), (0, 0.16)], (x, -0.01, 0.0), cotes=11, tint=(0.90, 0.88, 0.82))
        for s in (-1, 1):
            tube(b, 'os', spline([(x, 0.07, s * 0.10), (x, 0.10, s * 0.28), (x, 0.17, s * 0.40)], 7), (0.045, 0.035, 0.018), 7, flat=0.6, tint=(0.90, 0.88, 0.82), rng=rng)
    crabe(b, (0.20, 0.0, 0.52), 0.13, -30)


def attache_3(b, rng):
    """Deux bittes d'amarrage, une côte de baleine entre elles."""
    for s in (-1, 1):
        x = s * 0.80
        tube(b, 'bois', [(x, -0.12, 0), (x, 0.5, 0), (x, 0.98, 0)], (0.105, 0.095, 0.092), 12, tint=D3, rng=rng, bump=0.05, seed=int(3 + s))
        tournage(b, 'laiton', [(0.094, 0.97), (0.108, 0.98), (0.108, 1.03), (0.07, 1.07), (0, 1.08)], (x, 0, 0), cotes=14, tint=BRONZE)
        ligature(b, (x, 0.60, 0), Y, 0.096, 0.20, 0.018, 0.95)
    p = spline([(-1.02, 0.845, 0.0), (-0.5, 0.915, 0.0), (0.0, 0.94, 0.0), (0.5, 0.915, 0.0), (1.02, 0.845, 0.0)], 17)
    tube(b, 'os', p, (0.036, 0.052, 0.056, 0.052, 0.036), 10, tint=IVOIRE, rng=rng, bump=0.04, seed=6)
    for s in (-1, 1):
        ligature(b, (s * 0.80, 0.880, 0), Y, 0.108, 0.10, 0.015, 0.95)
    for x in (-0.36, 0.0, 0.36):
        ligature(b, (x, 0.93, 0), X, 0.058, 0.045, 0.010, 0.95)
        anneau(b, 'laiton', (x, 0.825, 0), Z, 0.046, 0.008, BRONZE, 18, 7)
    for k in range(4):                                                                                      # la glène de corde au pied
        a = np.linspace(0, 2 * np.pi, 23)
        cord(b, np.stack([np.sin(a) * (0.19 - 0.006 * k) + 0.44, 0.020 + 0.030 * k + 0 * a, np.cos(a) * (0.19 - 0.006 * k) + 0.20], 1), 0.0165, 6, 0.95 - 0.03 * k)
    cord(b, spline([(0.36, 0.78, 0.02), (0.33, 0.50, 0.08), (0.40, 0.22, 0.20), (0.56, 0.12, 0.30)], 11), 0.0165, 6, 0.95)


def greves(e):
    poser(e, travee_3, poteau_3, portillon_3, auge_3, attache_3)
    e.salir(0.16, 0.30, (0.66, 0.62, 0.54))


CHOIX = {'numero': 91, 'element': "Les clôtures", 'boite': (6.4, 1.3, 4.6), 'choix': {
    1: {'titre': "L'enclos des hautes terres", 'texte': "branches tressées, crânes de bélier, portillon ferré, tronc évidé, barre à têtes de dragon", 'fait': hautes_terres},
    2: {'titre': 'La clôture du bourg', 'texte': "lattes en fer de lance, portillon au soleil, auge de pierre à son bec, barre aux anneaux de laiton", 'fait': bourg},
    3: {'titre': 'La clôture des grèves', 'texte': "bois flotté, bordés peints et filet, demi-barque en guise d'auge, côte de baleine où attacher les chevaux", 'fait': greves}}}

VUES = {'jeu': {'decor': 'cloture', 'cap': 22, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (640, [{'cap': 16, 'plongee': 15, 'marge': 1.02, 'large': 1.12}, {'scene': 1, 'cap': -20, 'plongee': 9, 'look': [0.45, 0.80, -0.3], 'half': 1.42, 'gens': [['villager', 1.35, 0.35, -60, 3, '']], 'large': 1.0}]),
    (420, [{'cap': 12, 'plongee': 10, 'look': [-1.75, 0.58, -0.9], 'half': 0.68, 'large': 1.0, 'sans': ['auge']}, {'cap': -4, 'plongee': 10, 'look': [0.66, 0.62, -0.7], 'half': 0.68, 'large': 1.0},
           {'cap': 22, 'plongee': 26, 'look': [-1.45, 0.38, 0.55], 'half': 0.62, 'large': 1.15}, {'cap': 16, 'plongee': 10, 'look': [2.72, 0.58, 0.35], 'half': 0.66, 'large': 1.15}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
