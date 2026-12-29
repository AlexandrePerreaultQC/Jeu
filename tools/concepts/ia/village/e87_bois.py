"""87. Le bois de chauffage, dans une boîte de 2.2 x 1 x 0.7 m.
python e87_bois.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403


def corde_de_bois(b, rng, x0, x1, y0, y1, z, long, r, tint, fendues=0.6, mat='ecorce', bout=1):
    """Des bûches empilées, leurs bouts vers +z."""
    pas = r * 1.86
    j = 0
    while True:
        y = y0 + r + j * pas * 0.88
        if y + r * 0.6 > y1:
            break
        x = x0 + r + (j % 2) * pas / 2
        while x + r * 0.7 < x1:
            k = r * rng.uniform(0.90, 1.08)
            l = long * rng.uniform(0.90, 1.06)
            c = z + rng.uniform(-0.02, 0.02)
            a, q = (x + rng.uniform(-0.006, 0.006), y + rng.uniform(-0.006, 0.006), c - l / 2), (x + rng.uniform(-0.01, 0.01), y + rng.uniform(-0.006, 0.006), c + l / 2)
            f = rng.random() < fendues
            buche(b, a, q, k * (1.22 if f else 1.0), rng, bout, mat, tint, rng.choice((100, 130, 180)) if f else False, 9, rng.uniform(0, 6.28))
            x += pas * (rng.uniform(0.80, 0.90) if f else rng.uniform(0.95, 1.0))
        j += 1
    return b


def billot(b, at, r, h, rng, tint=(0.62, 0.58, 0.55), mousse=0.35, bout=1):
    at = np.asarray(at, float)
    grume(b, at + (0, 0.0, 0), at + (0, h, 0), r, rng, tint=tint, bout=bout, cotes=16, noeuds=0, courbe=0.0)
    a = np.linspace(0, 2 * np.pi, 8)[:-1]
    for t in a:                                                                               # les empattements des racines
        d = np.array((np.sin(t), 0, np.cos(t)))
        w = rng.uniform(0.85, 1.1)
        prisme(b, 'ecorce', [at + d * r * 0.80 + (0, h * 0.42 * w, 0), at + d * r * 1.02 + (0, h * 0.14, 0), at + d * r * 1.30 * w + (0, -0.01, 0)], np.array([(-1, 0), (0, 0.8), (1, 0), (0, -0.8)]) * r * 0.26, d, np.asarray(tint) * 0.9, None, rng, [(0.5, 0.5), (1, 1), (0.8, 0.5)], caps=False)
    return b


def brumes(e):
    b, rng = e.partie(), e.rng
    F = np.asarray(FUME)
    x0, x1 = -1.02, 0.46
    for x in (x0, x1):
        s = -1 if x < 0 else 1
        for z in (-0.25, 0.25):
            poutre(b, 'chene', (x, 0, z), (x, 0.93, z), 0.085, 0.085, Z, tints(rng, F, 0.08), 0.014, rng, 0.6)
        poutre(b, 'chene', (x, 0.07, -0.34), (x, 0.07, 0.34), 0.085, 0.080, Y, F * 0.9, 0.012, rng, bouts=1)
        poutre(b, 'chene', (x, 0.90, -0.36), (x, 0.90, 0.36), 0.075, 0.075, Y, F, 0.012, rng, bouts=1)
        poutre(b, 'chene', (x, 0.90, 0.0), (x, 1.13, 0.0), 0.075, 0.075, Z, F, 0.010, rng)
        sculpture(b, 'dragon', 'chene', (x + s * 0.06, 1.135, 0), (s, 0.40, 0), Y, 0.24, F * 1.10, 1200, s < 0)
        yeux(b, (x + s * 0.06, 1.135, 0), (s, 0.40, 0), Y, 0.24, (0.80, 0.30, 0.08))
        for y, z in ((0.34, 0.25), (0.34, -0.25)):
            ligature(b, (x, y, z), Y, 0.046, 0.06, 0.008, 0.75, carre=(0.044, 0.044))
    for z in (-0.18, 0.18):
        poutre(b, 'chene', (x0 - 0.06, 0.125, z), (x1 + 0.06, 0.125, z), 0.075, 0.065, Y, F * 0.85, 0.012, rng, bouts=1)
    corde_de_bois(b, rng, x0 + 0.05, x1 - 0.05, 0.155, 0.87, 0.0, 0.50, 0.066, (0.64, 0.64, 0.66), 0.62)
    # le petit toit de bardeaux, son faîte ligaturé
    poutre(b, 'chene', (x0 - 0.12, 1.135, 0), (x1 + 0.12, 1.135, 0), 0.075, 0.060, Y, F, 0.012, rng, bouts=1)
    for s in (1, -1):
        g, d = (x0 - 0.10, x1 + 0.10)[::s]
        bardeaux(b, ((g, 1.160, s * 0.012), (d, 1.160, s * 0.012)), ((g, 0.930, s * 0.44), (d, 0.930, s * 0.44)), 4, 'chene', F * 1.02, rng, 0.135, 0.016, mousse=0.16)
        frise(b, 1, 'entailles', (x0 + 0.05, 0.885, s * 0.292) if s > 0 else (x1 - 0.05, 0.885, s * 0.292), (x1 - 0.05, 0.885, s * 0.292) if s > 0 else (x0 + 0.05, 0.885, s * 0.292), (0, 0, s), 0.070, GRAVE[1])
        poutre(b, 'chene', (x0, 0.885, s * 0.270), (x1, 0.885, s * 0.270), 0.040, 0.080, Y, F * 0.95, 0.008, rng)
    for x in np.linspace(x0, x1, 5):
        ligature(b, (x, 1.150, 0), X, 0.040, 0.045, 0.008, 0.8)
    # le billot, la hache, les éclats
    billot(b, (0.86, 0, 0.02), 0.185, 0.40, rng)
    hache(b, (1.05, 0.86, 0.26), (0.82, 0.46, 0.02), (-0.4, -1, -0.1), rng, 0.17, F * 1.5)
    for (x, y, z), w, k in (((0.74, 0.05, 0.27), (0.30, 0, 0.12), 0.066), ((1.02, 0.045, -0.25), (0.10, 0, 0.30), 0.062), ((0.62, 0.045, -0.20), (0.28, 0.02, 0.06), 0.060)):
        a = np.array((x, y, z))
        buche(b, a - np.array(w) / 2 * 1.3, a + np.array(w) / 2 * 1.3, k * 1.2, rng, 1, tint=(0.60, 0.58, 0.58), fendue=120, tourne=rng.uniform(0, 6))
    for _ in range(26):
        q = np.array((0.86 + rng.normal(0, 0.16), 0.008, 0.10 + rng.normal(0, 0.14)))
        block(b, 'chene', q, (rng.uniform(0.02, 0.05), 0.010, rng.uniform(0.012, 0.025)), (1.0, 0.97, 0.90), turn(rng.uniform(0, 360), rng.uniform(-20, 20)), 0.002)
    sculpture(b, 'corbeau', 'forge', (0.06, 1.175, 0.0), (0.7, 0, 0.7), Y, 0.25, (0.30, 0.31, 0.35))
    e.salir(0.16, 0.45)


def bourg(e):
    b, rng = e.partie(), e.rng
    M = np.asarray(MIEL)
    x0, x1 = -1.04, 0.24
    rouge, creme = (0.56, 0.105, 0.090), (0.92, 0.87, 0.76)
    for x in (x0, x1):
        for z, h in ((-0.27, 1.20), (0.27, 1.02)):
            poutre(b, 'chene', (x, 0.06, z), (x, h, z), 0.066, 0.066, Z, tints(rng, M, 0.06), 0.010, rng, 0.4)
            block(b, 'chene', (x, 0.035, z), (0.10, 0.07, 0.10), M * 0.8, None, 0.010)
            sculpture_pomme(b, (x, h, z), 0.032)
            q = np.array([(-0.034, 0.034), (0.034, 0.034), (0.034, -0.034), (-0.034, -0.034), (-0.034, 0.034)])
            for y in (0.12, h - 0.06):
                bande(b, 'laiton', np.stack([q[:, 0] + x, np.full(5, y), q[:, 1] + z], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.028, 0.004, OR, caps=False)
        poutre(b, 'chene', (x, 0.13, -0.27), (x, 0.13, 0.27), 0.05, 0.06, Y, M * 0.9, 0.008, rng)
        poutre(b, 'chene', (x, 0.62, -0.27), (x, 0.62, 0.27), 0.04, 0.05, Y, M * 0.9, 0.008, rng)
    for z in (-0.18, 0.18):
        poutre(b, 'chene', (x0 - 0.03, 0.14, z), (x1 + 0.03, 0.14, z), 0.06, 0.055, Y, M * 0.85, 0.008, rng)
    # des bouleaux ronds, bien rangés
    corde_de_bois(b, rng, x0 + 0.04, x1 - 0.04, 0.168, 0.90, 0.0, 0.52, 0.060, (0.98, 0.97, 0.95), 0.10, 'ecorce', 3)
    auvent(b, ((x0 - 0.06, 1.185, -0.32), (x1 + 0.06, 1.185, -0.32)), ((x0 - 0.06, 1.000, 0.40), (x1 + 0.06, 1.000, 0.40)), [rouge, creme], 7, 0.022, 'laine', 0.10, 'creneau', bord=('laiton', OR, 0.005), rng=rng)
    poutre(b, 'chene', (x0 - 0.04, 1.165, -0.31), (x1 + 0.04, 1.165, -0.31), 0.035, 0.035, Y, M, 0.006, rng)
    poutre(b, 'chene', (x0 - 0.04, 0.980, 0.385), (x1 + 0.04, 0.980, 0.385), 0.032, 0.032, Y, M, 0.006, rng)
    # le chevalet, un bouleau qu'on scie
    for z in (-0.20, 0.20):
        for s in (-1, 1):
            poutre(b, 'chene', (0.74 + s * 0.17, 0.0, z), (0.74 - s * 0.13, 0.66, z), 0.050, 0.045, Z, tints(rng, M, 0.07), 0.008, rng)
    for s in (-1, 1):
        poutre(b, 'chene', (0.74 + s * 0.118, 0.14, -0.23), (0.74 + s * 0.118, 0.14, 0.23), 0.035, 0.045, Y, M * 0.9, 0.006, rng)
    tournage(b, 'laiton', [(0.018, 0), (0.018, 0.010), (0, 0.014)], (0.756, 0.36, 0.224), Z, 9, OR)
    buche(b, (0.752, 0.525, -0.42), (0.752, 0.525, 0.10), 0.082, rng, 3, tint=(0.98, 0.97, 0.95), cotes=12)
    buche(b, (0.752, 0.523, 0.112), (0.748, 0.510, 0.36), 0.080, rng, 3, tint=(0.98, 0.97, 0.95), cotes=12)
    scie_a_cadre(b, (0.80, 0.505, 0.106), 1.0, matrix=turn(0, 0, -8), tint=M * 1.05, corde=(0.95, 0.18, 0.14), rng=rng)
    sciure(b, (0.76, 0, 0.12), 0.17, 0.045, rng, (1.0, 0.92, 0.76), 'grains')
    # la hotte de petit bois, le fagot lié de rouge
    o = panier(0.140, 0.26, rng, 1.22, True, 1.0)
    for i in range(22):
        a, q = i * 2.4, 0.105 * np.sqrt((i + 0.5) / 22)
        p = np.array((np.sin(a) * q, 0.05, np.cos(a) * q))
        buche(o, p, p + (np.sin(a) * 0.05, rng.uniform(0.33, 0.44), np.cos(a) * 0.05), 0.019, rng, 3 if i % 2 else 1, 'ecorce', (0.90, 0.86, 0.82), False, 6)
    b.merge(o, (0.46, 0, 0.29), yaw=20)
    fagot(b, (1.03, 0.075, -0.05), 0.46, 0.070, rng, yaw=90)
    e.salir(0.16, 0.30)


def fagot(b, at, long, r, rng, yaw=0.0, n=19, lien=(0.95, 0.18, 0.14), tint=(0.74, 0.68, 0.62)):
    """Un fagot couché le long de x."""
    o = Bag()
    for i in range(n):
        a, q = i * 2.4, r * np.sqrt((i + 0.5) / n)
        p = np.array((0, np.sin(a) * q, np.cos(a) * q))
        l = long * rng.uniform(0.85, 1.1) / 2
        buche(o, p * 1.15 - X * l + rng.uniform(-0.008, 0.008, 3), p * 1.15 + X * l + rng.uniform(-0.008, 0.008, 3), rng.uniform(0.010, 0.017), rng, 1, 'ecorce', tint, False, 6)
    for t in (-0.25, 0.25):
        ligature(o, (long * t, 0, 0), X, r * 1.10, 0.03, 0.007, lien)
    return b.merge(o, at, yaw)


def bois_flotte(b, a, z, r, rng, tint=(0.94, 0.95, 0.95), noue=0.06, moignons=2, mat='bois', pointe=0.45, n=8, cotes=8):
    """Une branche rejetée par la mer : tordue, polie, pâle, ses moignons."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    s = unit(np.cross(d, Y if abs(d[1]) < 0.9 else X))
    u = np.cross(s, d)
    t = np.linspace(0, 1, n)
    k = rng.uniform(0, 6.28, 4)
    L_ = np.linalg.norm(z - a)
    p = a + (z - a) * t[:, None] + s * (noue * L_ * np.sin(2.5 * t + k[0]) * np.sin(np.pi * t))[:, None] + u * (noue * 0.6 * L_ * np.sin(4.1 * t + k[1]) * np.sin(np.pi * t))[:, None]
    q = np.linspace(0, 2 * np.pi, cotes, endpoint=False)
    sect = np.stack([-np.cos(q), np.sin(q)], 1) * r * (1 + 0.13 * np.sin(3 * q + k[2]))[:, None]
    w = np.interp(t, (0, 0.12, 0.8, 1), (0.92, 1.0, 0.78, pointe)) * (1 + 0.09 * np.sin(9 * t + k[3]))
    c = tints(rng, tint, 0.08)
    prisme(b, mat, p, sect, u, np.repeat([c], n, 0) if n != 3 else c, [mix(1.0, 0.80, 0.5 - 0.5 * np.sin(x)) * np.ones(3) for x in q], rng, w[:, None] * np.ones(2), np.linspace(0, rng.uniform(-1.2, 1.2), n), True, 2, (0.92, 0.92, 0.92))
    for _ in range(moignons):
        i = rng.integers(1, n - 1)
        e = unit(s * rng.normal() + u * abs(rng.normal()) + d * 0.7)
        l = r * rng.uniform(1.6, 3.2)
        tube(b, mat, [p[i], p[i] + e * l * 0.6, p[i] + e * l + u * l * 0.1], (r * 0.52, r * 0.36, r * 0.16), 6, tint=c * 1.02, rng=rng)
    return b


def greve(e):
    b, rng = e.partie(), e.rng
    x0, x1 = -1.00, 0.52
    # deux paires de côtes de baleine plantées, nouées en haut
    for x in (x0, x1):
        for s in (-1, 1):
            p = spline([(x, -0.02, s * 0.18), (x, 0.36, s * 0.335), (x, 0.78, s * 0.27), (x, 1.12, s * 0.02)], 13)
            sweep(b, 'os', p, np.array(((-1, 0), (-0.7, 0.6), (0, 0.85), (0.7, 0.6), (1, 0), (0.7, -0.6), (0, -0.85), (-0.7, -0.6))) * 0.036, X, IVOIRE, rng, scale=np.interp(np.linspace(0, 1, 13), (0, 0.3, 1), (1.15, 1.0, 0.5))[:, None] * np.ones(2))
        ligature(b, (x, 1.085, 0.0), X, 0.050, 0.075, 0.010, 0.95)
    for s in (-1, 1):
        bois_flotte(b, (x0 - 0.10, 0.075, s * 0.20), (x1 + 0.10, 0.075, s * 0.20), 0.046, rng, noue=0.012, moignons=1, pointe=0.9)
    bois_flotte(b, (x0 - 0.14, 1.105, 0.0), (x1 + 0.16, 1.105, 0.0), 0.034, rng, noue=0.015, moignons=2)
    # des bois flottés empilés en long, du gros au menu
    y = 0.12
    for j, (n, r) in enumerate(((5, 0.062), (6, 0.054), (6, 0.050), (6, 0.046), (5, 0.042), (5, 0.038), (4, 0.034))):
        y += r
        w = (0.215, 0.255, 0.27, 0.26, 0.235, 0.20, 0.14)[j]
        for i in range(n):
            z = -w + 2 * w * i / (n - 1) + rng.uniform(-0.01, 0.01)
            o = rng.uniform(-0.10, 0.10)
            a, c = (x0 - 0.02 + o * 0.6, y + rng.uniform(-0.008, 0.008), z), (x1 + 0.04 + o, y + rng.uniform(-0.012, 0.012), z + rng.uniform(-0.03, 0.03))
            if rng.random() < 0.5:
                a, c = c, a
            bois_flotte(b, a, c, r * rng.uniform(0.85, 1.1), rng, tints(rng, (0.90, 0.92, 0.93), 0.10), 0.018, 1 if j < 5 else 2)
        y += r * 0.72
    tour = np.array([(-0.26, 0.085), (-0.325, 0.27), (-0.315, 0.43), (-0.262, 0.575), (-0.165, 0.690), (0.0, 0.728), (0.165, 0.690), (0.262, 0.575), (0.315, 0.43), (0.325, 0.27), (0.26, 0.085)])
    for x in (-0.66, 0.30):                                                                      # deux cordes serrent la pile
        q = spline(np.stack([0 * tour[:, 0] + x, tour[:, 1], tour[:, 0]], 1), 25)
        cord(b, q, 0.0135, 6, 0.95)
        noeud(b, (x, 0.44, 0.330), 0.013, 0.15, Z, 0.95, rng)
    # le filet jeté par-dessus, l'algue, le flotteur qui éclaire
    xs = np.linspace(-0.34, 0.20, 10)
    rows = []
    for q in np.linspace(0, 1, 9):
        rows.append(np.stack([xs + 0.02 * np.sin(6 * q), np.interp(q, (0, 0.25, 0.5, 0.72, 1), (0.742, 0.700, 0.575, 0.43, 0.24)) + 0.02 * np.sin(xs * 20) * q, np.interp(q, (0, 0.25, 0.5, 0.72, 1), (-0.02, 0.180, 0.285, 0.345, 0.360)) + 0.006 * np.sin(xs * 30 + q * 4)], 1))
    filet_jete(b, np.stack(rows, 1), flotteurs=(1, 4, 7), rng=rng)
    b.merge(lanterne(3, 0.95, rng), (x1 + 0.13, 1.095, 0.0))
    # une souche rejetée par la mer, sa hache à manche d'os et une étoile
    c = np.array((0.86, 0.0, 0.0))
    q = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    tronc = np.stack([-np.cos(q), np.sin(q)], 1) * 0.15 * (1 + 0.12 * np.sin(3 * q + 1))[:, None]
    prisme(b, 'bois', [c, c + (0.0, 0.16, 0), c + (0.01, 0.30, 0.005), c + (0.02, 0.44, 0.01)], tronc, X, (0.90, 0.91, 0.91), None, rng, [(1.2, 1.2), (0.98, 0.98), (0.93, 0.93), (0.90, 0.90)], None, True, 2, (0.95, 0.95, 0.94))
    for i in range(9):
        t = 2 * np.pi * i / 9 + rng.uniform(-0.2, 0.2)
        d = np.array((np.sin(t), 0, np.cos(t)))
        l = rng.uniform(0.17, 0.27)
        tube(b, 'bois', spline([c + d * 0.10 + (0, 0.14, 0), c + d * 0.19 + (0, 0.055, 0), c + d * (0.12 + l) + (0, 0.018, 0), c + d * (0.17 + l) + np.array((np.cos(t), 0.05, -np.sin(t))) * 0.06], 8), (0.060, 0.046, 0.030, 0.008), 7, tint=tints(rng, (0.90, 0.92, 0.92), 0.07), rng=rng)
    hache(b, (1.06, 0.92, 0.18), (0.85, 0.49, 0.02), (-0.4, -1, -0.1), rng, 0.17, (0.86, 0.86, 0.84))
    ligature(b, (1.045, 0.89, 0.165), unit((0.21, 0.43, 0.16)), 0.018, 0.10, 0.006, 0.95)
    etoile(b, (0.78, 0.452, 0.055), 0.055, 10)
    coquille(b, (0.64, 0.014, 0.30), Y, 0.055)
    crabe(b, (1.02, 0.0, 0.30), 0.12, 20)
    for x, z in ((-0.85, 0.30), (-0.30, 0.33), (0.36, 0.30), (0.70, 0.22), (1.0, 0.16)):
        bouchon(b, np.array([(x + rng.uniform(-0.05, 0.05), 0.02, z)] * 4), (0, 0.6, 0.5), rng, 0.13, (0.24, 0.32, 0.20), 'herbe', (0, 1), 0.9)
    e.salir(0.14, 0.30, (0.66, 0.60, 0.52))


CHOIX = {'numero': 87, 'element': 'Le bois de chauffage', 'boite': (2.2, 1.0, 0.7), 'choix': {
    1: {'titre': 'Le bûcher des brumes', 'texte': "toit de bardeaux à têtes de dragon, bûches fendues, billot, hache et corbeau", 'fait': brumes},
    2: {'titre': 'La réserve du bourg', 'texte': "bouleau bien rangé sous une toile crénelée, chevalet, scie à cadre, hotte et fagot", 'fait': bourg},
    3: {'titre': 'Le bois de grève', 'texte': "bois flottés entre des côtes de baleine, cordes, filet, souche polie et flotteur de verre", 'fait': greve}}}

VUES = {'jeu': {'decor': 'firewood'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (560, [{'cap': 22, 'plongee': 14, 'marge': 1.06, 'large': 1.0}, {'scene': 1, 'cap': -18, 'plongee': 8, 'look': [0.18, 0.88, 0], 'half': 0.98, 'gens': [['villager', 1.56, 0.0, -75, 3, '']], 'large': 1.0}]),
    (420, [{'cap': 14, 'plongee': 14, 'look': [-0.50, 0.62, 0.1], 'half': 0.44, 'large': 1.0}, {'cap': 30, 'plongee': 24, 'look': [0.80, 0.36, 0.05], 'half': 0.42, 'large': 1.0},
           {'cap': -40, 'plongee': 14, 'look': [-0.60, 0.84, 0.0], 'half': 0.42, 'large': 1.0}, {'cap': -152, 'plongee': 14, 'marge': 1.06, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
