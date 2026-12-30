"""130. Le grand navire de la salle d'attente (view/voyage/ship_view.gd) : mêmes cotes, mêmes ponts, mêmes places que celui de tools/blender/navire.py.
Quatre pièces, comme dans le jeu : navire_coque, navire_pont, navire_voile, navire_flamme (celle-ci autour de la tête du mât : le jeu la fait battre).
python e130_navire.py <dossier> [choix] [brouillon]"""
import sys

from coques import *  # noqa: F401,F403

C = NAVIRE
PONT, POUPE, PROUE = 1.70, 3.45, 2.55                                                         # le pont, le gaillard d'arrière, celui d'avant
Z_POUPE, Z_PROUE, MAT = 6.4, -8.6, -4.4
BORDS = tuple(np.linspace(0, 1, 17))                                                           # seize virures
LARGE_POUPE = float(C.large(Z_POUPE, POUPE)) - 0.06                                            # demi-largeur du gaillard à son bord
LAITON = (0.82, 0.70, 0.52)                                                                    # le moteur blanchit le laiton : peint plus chaud


def toile_au_vent(u, v, plis=0.040, creux=1.9):
    """La voile du navire du jeu : gonflée vers la proue."""
    uu, vv = np.clip(u, 0, 1), np.clip(v, 0, 1)
    belly = np.sin(np.pi * uu) ** 0.8 * np.sin(np.pi * (0.08 + 0.86 * vv)) * creux
    rides = plis * (np.sin(u * 2 * np.pi * 12) * (1 - vv) ** 1.6 + 0.5 * np.sin(u * 23 + v * 8) * vv)
    return np.stack([(u - 0.5) * 2 * (5.75 - 0.10 * v), 13.15 - 6.45 * v + 0.45 * np.sin(np.pi * uu) * v, -4.92 - belly + rides], -1)


# --- La coque et les ponts, communs aux trois ------------------------------------------------------------------------------------------------------

def bordage(b, rng, mat, teintes, mats, clou, dedans_, long=5.2, spread=0.08, usure=0.05, des=8, n=44):
    clins(b, mat, C, BORDS, teintes, rng, n, 0.058, long, spread, dedans_, 0.60, mats=mats, clous=clou, pincer=1.1, des=des, usure=usure)


def fermeture(b, rng, mat, tint, traverse, dedans_=None):
    """Le tableau : il ferme la poupe de la quille au bord, planche sur planche, tenu par trois traverses ; dedans_ : la teinte de sa face vers le pont."""
    bas, haut = float(C.coupe(11.0)[2]) + 0.03, float(C.bord(11.0)) + 0.02
    yy = np.linspace(bas, haut, 13)
    w = np.asarray(C.large(11.0, np.minimum(yy, haut - 0.03))) + 0.045
    for k in range(12):
        lame(b, [(w[k], yy[k] + 0.006), (w[k + 1], yy[k + 1] - 0.006), (-w[k + 1], yy[k + 1] - 0.006), (-w[k], yy[k] + 0.006)], (0, 0, 11.03), X, Y, 0.13, 0.05, tints(rng, tint, 0.09), 1.1, mat)
    for y in (1.3, 2.5, 3.7):
        r = float(C.large(11.0, y)) + 0.10
        poutre(b, mat, (-r, y, 11.12), (r, y, 11.12), 0.16, 0.12, Y, traverse, 0.02, rng, 0.7, n=1)
    if dedans_ is not None:
        for y in np.arange(POUPE + 0.13, haut, 0.26):
            r = float(C.large(10.93, min(y, haut - 0.04))) - 0.03
            planche(b, mat, (r, y, 10.935), (-r, y, 10.935), 0.25, 0.05, -Z, tints(rng, dedans_, 0.09), 0.012, rng, n=1)


def preceinte(b, rng, mat, tint, v=0.815, large=0.17, haut=0.15, dehors=0.085, n=46, use=0.7, c=0.03, **k):
    """La lisse épaisse qui ceinture la coque, de l'étrave au tableau."""
    zz = np.linspace(C.bow + 0.02, C.stern - 0.02, n)
    fin = np.clip(np.minimum(zz - C.bow, C.stern - zz + 0.5) / 1.1, 0.30, 1.0)
    for s in (-1, 1):
        lisse(b, mat, C.p(zz, v, dehors * fin) * (s, 1, 1), large, haut, tint, rng, c=c, use=use, **k)


def ponts(b, rng, mat, sol, bord_, clou, calfat, large=0.27, spread=0.09):
    """Les trois ponts : des planches d'un seul tenant, et la fourrure qui couvre leurs bouts le long du bord."""
    for z0, z1, y, n in ((-8.66, 6.44, PONT, 18), (6.34, 10.96, POUPE, 9), (-12.80, -8.54, PROUE, 9)):
        plancher(b, mat, lambda z, y=y: float(C.large(z, y)) - 0.05, z0, z1, y, large, sol, rng, 0.05, 0.011, n, spread=spread, clous=clou and (*clou, np.arange(z0 + 0.35, z1, 1.45)), calfat=calfat)
        zz = np.linspace(z0 + 0.05, min(z1, 10.90), 22 if n > 10 else 10)
        for s in (-1, 1):
            lisse(b, mat, np.stack([s * np.maximum(np.asarray(C.large(zz, y)) - 0.13, 0.02), 0 * zz + y + 0.030, zz], 1), 0.17, 0.075, bord_, rng, c=0.018, use=0.6)


def membrures(b, rng, mat, tint, large=0.13, haut=0.12, pas=1.15, scale=None):
    """Les côtes de bois, au-dessus des ponts."""
    for k in range(-9, 9):
        z = -0.8 + k * pas
        if not -11.8 < z < 10.3:
            continue
        y = POUPE if z > Z_POUPE else PROUE if z < Z_PROUE else PONT
        if float(C.bord(z)) - y < 0.3:
            continue
        membrure(b, C, z, float(C.v(z, y)), 0.985, mat, tint, rng, large, haut, n=5, dedans=0.045, scale=scale, c=0.02)


def cloison_bois(b, rng, mat, tint, z, y0, y1, sens, large=0.29, trous=(), spread=0.09):
    """Une cloison de planches debout ; trous : (x0, x1, y du haut) laissés libres. sens : -1 si elle regarde la proue."""
    r = float(C.large(z, y0)) - 0.04
    marks = [-r]
    for x0, x1, _ in sorted(trous):
        marks += [x0, x1]
    marks.append(r)
    for i in range(0, len(marks), 2):
        a, c = marks[i], marks[i + 1]
        n = max(1, int(round((c - a) / large)))
        for k in range(n):
            x = a + (c - a) * (k + 0.5) / n
            planche(b, mat, (x, y0, z + sens * rng.uniform(0.028, 0.040)), (x, y1, z + sens * 0.034), (c - a) / n - 0.008, 0.05, Z * sens, tints(rng, tint, spread), 0.010, rng, n=1, use=0.6)
    for x0, x1, top in trous:                                                                 # au-dessus du trou
        if y1 - top > 0.06:
            planche(b, mat, (x0, (top + y1) / 2, z + sens * 0.034), (x1, (top + y1) / 2, z + sens * 0.034), y1 - top - 0.01, 0.05, Z * sens, tints(rng, tint, spread), 0.010, rng, n=1)
    quad(b, mat, *((q, h, z) for q, h in (((-r, y0), (r, y0), (r, y1), (-r, y1)) if sens > 0 else ((r, y0), (-r, y0), (-r, y1), (r, y1)))), (0.10, 0.09, 0.08))


def escalier(b, rng, mat, marche, limon, nez=None, tapis_=None):
    """L'escalier du gaillard d'arrière, à bâbord, et les deux marches de l'avant."""
    for k in range(7):
        y, z = PONT + (POUPE - PONT) * (k + 1) / 7, 6.28 - (6 - k) * 0.27
        planche(b, mat, (-2.37, y, z), (-1.13, y, z), 0.31, 0.065, Y, tints(rng, marche, 0.08), 0.012, rng, n=2)
        if nez:
            planche(b, nez[0], (-2.36, y - 0.030, z - 0.158), (-1.14, y - 0.030, z - 0.158), 0.050, 0.010, -Z, nez[1], 0.003, rng, n=1)
        if tapis_:
            sheet(b, tapis_[0], np.stack([[(-1.36, y + 0.006, z + 0.15), (-2.14, y + 0.006, z + 0.15)], [(-1.36, y + 0.006, z - 0.163), (-2.14, y + 0.006, z - 0.163)], [(-1.36, y - 0.09, z - 0.166), (-2.14, y - 0.09, z - 0.166)]], 0), tapis_[1])
    for x in (-2.41, -1.09):
        poutre(b, mat, (x, PONT - 0.02, 4.32), (x, POUPE - 0.08, 6.36), 0.085, 0.30, Y, limon, 0.020, rng, 0.7, n=3)
    for y0, y1, z, p in ((PONT, 2.12, -8.15, 0.40), (PONT, 2.54, -8.42, 0.30)):
        for i in range(2):
            planche(b, mat, (0.70, y0 + (y1 - y0) * (i + 0.5) / 2, z + p / 2), (-0.70, y0 + (y1 - y0) * (i + 0.5) / 2, z + p / 2), (y1 - y0) / 2 - 0.008, 0.03, Z, tints(rng, limon, 0.08), 0.008, rng, n=1)
        for i in range(2):
            planche(b, mat, (-0.73, y1, z - p / 4 + i * p / 2 + 0.02), (0.73, y1, z - p / 4 + i * p / 2 + 0.02), p / 2, 0.045, Y, tints(rng, marche, 0.08), 0.012, rng, n=1)
        for s in (-1, 1):
            planche(b, mat, (s * 0.70, y0, z), (s * 0.70, y1 - 0.02, z), p, 0.03, X * s, limon, 0.008, rng, n=1)


def rambardes(b, montant, barreau, main, haut=0.86, pas=0.30):
    """Les rambardes du gaillard d'arrière : devant, en laissant l'escalier, et sur les flancs jusqu'où le bord remonte ; puis les mains de l'escalier.
    montant, barreau : fonctions (b, pied, hauteur) ; main : (b, a, z)."""
    r = LARGE_POUPE
    flanc = lambda s: [np.array((s * (float(C.large(z, POUPE)) - 0.05), POUPE, z)) for z in (6.62, 7.5, 8.4, 9.25)]
    lignes = [[np.array((-1.05, POUPE, 6.48)), np.array((r - 0.02, POUPE, 6.48))], [np.array((-2.45, POUPE, 6.48)), np.array((-r + 0.02, POUPE, 6.48))]] + [[*flanc(s)] for s in (-1, 1)]
    for pts in lignes:
        for i, (a, z) in enumerate(zip(pts[:-1], pts[1:])):
            d = np.linalg.norm(z - a)
            n = max(1, int(round(d / pas)))
            for k in range(n + 1):
                if k == 0 and i:
                    continue
                (montant if k == 0 or (k == n and i == len(pts) - 2) else barreau)(b, a + (z - a) * k / n, haut)
            main(b, a + Y * haut, z + Y * haut)
    for x in (-2.41, -1.09):
        montant(b, np.array((x, PONT, 4.30)), 0.95)
        for k in (2, 4, 6):
            y, z = PONT + (POUPE - PONT) * (k + 0.2) / 7, 6.28 - (6 - k) * 0.27 - 0.04
            barreau(b, np.array((x, y, z)), haut)
        main(b, np.array((x, PONT + 0.95, 4.30)), np.array((x, POUPE + 0.86, 6.45)))


def mature(b, rng, bois, tint, vergue, corde, fer, cercles=(3.2, 5.0, 7.0, 9.4, 11.6), corde_=True):
    """Le mât, sa vergue et leurs cordages courants."""
    tube(b, bois, [(0, y, MAT) for y in (1.3, 3.0, 6.0, 8.5, 11.0, 13.4, 15.6)], (0.33, 0.32, 0.30, 0.265, 0.23, 0.18, 0.12), 14, tint=tint, rng=rng)
    tube(b, 'forge' if fer is None else fer[0], [(0, 15.5, MAT), (0, 16.42, MAT)], (0.030, 0.022), 7, tint=(0.4, 0.4, 0.42) if fer is None else fer[1])
    tube(b, bois, spline([(-6.0, 13.25, -4.75), (-3.0, 13.44, -4.75), (0, 13.5, -4.75), (3.0, 13.44, -4.75), (6.0, 13.25, -4.75)], 13), (0.08, 0.14, 0.17, 0.14, 0.08), 10, tint=vergue, rng=rng)
    r = lambda y: float(np.interp(y, (1.3, 6.0, 11.0, 15.6), (0.33, 0.30, 0.23, 0.12)))
    for y in cercles:
        if corde_:
            ligature(b, (0, y, MAT), Y, r(y), 0.17, 0.030, corde)
        else:
            tournage(b, fer[0], [(r(y), -0.07), (r(y) + 0.028, -0.06), (r(y) + 0.028, 0.06), (r(y), 0.07)], (0, y, MAT), Y, 14, fer[1])
    ligature(b, (0, 13.49, -4.62), X, 0.20, 0.30, 0.036, corde)
    tour_de_corde(b, [(-0.16, 13.60, -4.95), (0.16, 13.60, -4.95), (0.24, 13.5, -4.40), (0.15, 13.42, -4.12), (-0.15, 13.42, -4.12), (-0.24, 13.5, -4.40)], 0.032, 3, corde)
    for s in (-1, 1):                                                                        # balancines
        rope(b, (s * 5.85, 13.30, -4.75), (s * 0.05, 15.0, MAT), 0.06, 0.022, 5, 4, corde)
        rope(b, (s * 3.0, 13.55, -4.75), (s * 0.05, 14.4, MAT), 0.0, 0.020, 2, 4, corde)


def haubans(b, rng, corde, bois, fer, pied=0.0, etais=(((0, 6.6, -13.15)), ((0, 6.4, 11.62)))):
    """Trois haubans par bord et leurs enfléchures, les étais, les écoutes : les points d'attache du jeu."""
    for s in (-1, 1):
        feet = [np.array((s * (float(C.coupe(z)[0]) - 0.02), float(C.bord(z)) + 0.06 + pied, z)) for z in (MAT - 0.3, MAT + 0.7, MAT + 1.7)]
        head = np.array((s * 0.12, 13.9, MAT))
        for f in feet:
            d = unit(head - f)
            cap = f + d * 0.52
            rope(b, cap + d * 0.08, head, 0.0, 0.032, 2, 6, corde)
            for q in (0.10, 0.52):                                                           # les caps de mouton
                poulie(b, f + d * q, d, np.cross(d, Z), 1.9, bois[0], bois[1], fer)
            for w in (-1, 0, 1):
                cord(b, [f + d * 0.14 + Z * 0.045 * w, f + d * 0.48 + Z * 0.045 * w], 0.014, 4, corde)
        for k in range(1, 20):
            t = (k + 0.9) / 24
            p = [f + (head - f) * t for f in feet]
            cord(b, [p[0] - Z * 0.03, p[1], p[2] + Z * 0.03], 0.018, 4, corde * rng.uniform(0.9, 1.08) if np.ndim(corde) == 0 else corde)
        z = -3.3
        rope(b, (s * 5.6, 6.75, -5.0), (s * float(C.coupe(z)[0]), float(C.bord(z)) + 0.08, z), 0.10, 0.028, 7, 5, corde)
    for foot in etais:
        rope(b, (0, 15.0, MAT), foot, 0.10, 0.035, 9, 6, corde)


def rateliers(b, rng, bois, tint, corde, cotes=((1, (-1.4, 0.2, 1.8, 3.4)), (-1, (-1.4, 1.0, 3.4))), y=2.28, coins=None):
    """Le long du bord, à l'intérieur : une tablette, ses cabillots et des cordages lovés."""
    for s, zz in cotes:
        z = np.linspace(zz[0] - 0.7, zz[-1] + 0.7, 9)
        x = s * (np.asarray(C.large(z, y)) - 0.20)
        lisse(b, bois, np.stack([x, 0 * z + y, z], 1), 0.13, 0.055, tint, rng, c=0.012, use=0.7)
        for q in zz:
            for d in (-0.16, 0.0, 0.16):
                cabillot(b, (s * (float(C.large(q + d, y)) - 0.20), y + 0.02, q + d), Y, 1.5, bois, np.asarray(teinte(tint)) * 1.15)
            rouleau_pendu(b, (s * (float(C.large(q, y)) - 0.255), y - 0.015, q), (-s, 0, 0), 0.42, 4, 0.018, corde, rng, 0.10)


def gouvernail(b, rng, mat, tint, fer, barre, contour=None, pomme_=None):
    """Le safran derrière l'étambot, sa mèche, et la barre au-dessus du gaillard."""
    contour = contour if contour is not None else [(-0.02, -1.25), (0.30, -1.32), (0.66, -1.20), (0.84, -0.80), (0.86, -0.10), (0.74, 0.80), (0.56, 1.60), (0.36, 2.30), (0.10, 2.50), (-0.02, 2.50)]
    lame(b, contour, (0, 0.0, 11.60), Z, Y, 0.17, 0.12, tint, 1.12, mat, centre=(0.36, 0.3))
    tube(b, mat, [(0, 2.2, 11.66), (0, 3.4, 11.68), (0, 4.42, 11.70)], (0.10, 0.10, 0.085), 9, tint=tint, rng=rng)
    for y, w in ((-0.75, 0.86), (0.35, 0.80), (1.45, 0.60)):
        for s in (-1, 1):
            bande(b, fer[0], [(s * 0.088, y, 11.30), (s * 0.092, y, 11.62), (s * 0.090, y, 11.60 + w * 0.90)], X * s, 0.13, 0.014, fer[1])
            semis(b, fer[0], [(s * 0.104, y, q) for q in (11.42, 11.72, 11.60 + w * 0.78)], X * s, 0.024, np.clip(teinte(fer[1]) * 1.5, 0, 1))
    tube(b, barre[0], spline([(0, 4.34, 11.78), (0, 4.34, 11.2), (0, 4.40, 10.2), (0, 4.42, 9.25)], 9), (0.070, 0.066, 0.052, 0.040), 9, tint=barre[1], rng=rng)
    if pomme_:
        pomme_(b, np.array((0, 4.42, 9.25)))


def places_des_ecus():
    """Où pendent les écus : (bord, rang, le milieu de leur dos, leur normale)."""
    for s in (-1, 1):
        for k in range(9):
            z = -6.6 + k * 1.45
            half = lambda q: float(C.coupe(q)[0])
            lie = unit((s * (half(z + 0.5) - half(z - 0.5)), 0, 1))
            out = np.array((lie[2], 0, -lie[0])) * s
            yield s, k, np.array((s * half(z), float(C.bord(z)) - 0.40, z)) + out * 0.165, out


def laceries(b, f, rng, corde, n=22, r=0.020):
    """Les tours de corde qui lient la voile à sa vergue."""
    for u in (np.arange(n) + 0.5) / n:
        p = f(np.array([u]), np.array([0.010]))[0]
        ray = float(np.interp(abs(p[0]), (0, 6), (0.17, 0.08))) + 0.03
        y = 13.5 - 0.25 * (abs(p[0]) / 6) ** 1.7
        a = np.linspace(0, 2 * np.pi, 9)
        cord(b, np.stack([p[0] * 1.01 + 0.03 * np.sin(a / 2) * rng.choice((-1, 1)), y - 0.10 + (ray + 0.12) * np.cos(a), -4.75 - 0.03 + (ray + 0.02) * np.sin(a)], 1), r, 5, corde)


def flamme(b, mat, tint, forme=None, onde=0.10, n=17, nv=5):
    """La flamme de la tête du mât, à plat vers +z, le mât à x = 0 : 3,4 m de long."""
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, nv), indexing='ij')
    half = forme(u, v) if forme else 0.32 * (1 - 0.9 * u) * (1 - 2 * v)
    P = np.stack([onde * np.sin(u * 7.5 + v * 0.8) * u ** 0.6, half, 0.03 + 3.37 * u], -1)
    c = np.broadcast_to(teinte(tint), P.shape) if np.ndim(tint) < 3 else tint
    sheet(b, mat, P, c)
    return P


def ecu_(b, at, normale, large, haut_, champ, or_, bord, parti=None, motif=None, signe_=None, bombe=0.09):
    """Un écu en pointe, léger en triangles ; motif(b, f, clair) : ce qu'on y peint, f(u, v) étant sa surface ; signe_ : (famille, nom, part)."""
    m = face(normale, Y)
    o = Bag()

    def f(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        w = large / 2 * np.where(v < 0.34, 1.0, np.sqrt(np.clip(1 - ((v - 0.34) / 0.66) ** 2, 0.0002, None)) ** 0.92)
        x = (u * 2 - 1)
        return np.stack([x * w, haut_ * (0.5 - v), bombe * (1 - (x * w / (large / 2)) ** 2) + 0.03 * np.sin(np.pi * np.clip(v, 0, 1))], -1)
    U, W = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 10), indexing='ij')
    P = f(U, W)
    N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N_ = N_ * np.where(N_[..., 2:] < 0, -1, 1)
    c = np.broadcast_to(teinte(champ), P.shape).copy()
    if parti is not None:
        c[4:] = teinte(parti)
    uv = P[..., (1, 0)] / np.asarray(TILE['chene'])
    w = np.cross(P[4, 4] - P[4, 3], P[5, 3] - P[4, 3])
    if parti is None:
        grid(o, 'chene', P, uv, np.clip(c * 1.2, 0, 1), N_, w[2] < 0)
    else:
        for q, ct in ((slice(0, 5), champ), (slice(4, 9), parti)):
            grid(o, 'chene', P[q], uv[q], np.clip(np.broadcast_to(teinte(ct) * 1.2, P[q].shape), 0, 1), N_[q], w[2] < 0)
    grid(o, 'chene', P - Z * 0.03, uv, np.broadcast_to(np.asarray(MIEL) * 0.55, P.shape), -N_, w[2] > 0)
    rim = np.vstack([P[:, 0], P[-1, 1:], P[0, ::-1][:-1]])
    tube(o, bord[0], np.vstack([rim, rim[:1]]), 0.024, 5, tint=bord[1], caps=False)
    if signe_:
        g = np.linspace(0.12, 0.88, 7), np.linspace(0.08, 0.72, 7)
        Q = f(*np.meshgrid(*g, indexing='ij')) + Z * 0.012
        signe_net(o, signe_[0], signe_[1], Q, or_, signe_[2] if len(signe_) > 2 else 1.0)
    if motif:
        motif(o, f, or_)
    return b.merge(o, at, matrix=m)


def tonneaux(b, rng, tint, cercles, cercle_tint=None, contenus=()):
    """Les barils du jeu, à leurs places."""
    for k, (x, z, r, h) in enumerate(((2.55, -3.3, 0.33, 0.86), (2.75, -2.55, 0.30, 0.78), (2.05, -2.75, 0.29, 0.76), (2.35, 5.95, 0.29, 0.76))):
        c = contenus[k] if k < len(contenus) else None
        b.merge(tonneau(r, h, 12, 'chene', tint, cercles, rng, dessus=c is None, cercle_tint=cercle_tint, contenu=c), (x, PONT, z), float(rng.uniform(0, 90)))


def caisses(b, rng, tint, fer):
    """Les caisses du jeu, à leurs places."""
    for x, y, z, half, yaw in ((1.5, PONT, -5.9, 0.42, 12), (1.6, PONT + 0.865, -5.85, 0.29, 32), (-1.9, PONT, -6.2, 0.38, -14), (-1.2, PROUE, -9.6, 0.32, 23)):
        caisse_(b, (x, y, z), half * 2, half * 2, half * 2, rng, tint, yaw, fer=fer)


# --- Ce que les trois montrent chacun à sa façon ---------------------------------------------------------------------------------------------------

def lueur_de_cabine(b, x0, x1, y0, y1, z, barreaux, mat, tint, vitre='lueur', ton=(0.80, 0.50, 0.22)):
    """Un jour dans une porte ou une cloison qui regarde la proue : la lumière de la cabine derrière ses barreaux."""
    quad(b, vitre, (x1, y0, z), (x0, y0, z), (x0, y1, z), (x1, y1, z), ton)
    for q in np.linspace(x0, x1, barreaux + 2)[1:-1]:
        tube(b, mat, [(q, y0 - 0.01, z - 0.02), (q, y1 + 0.01, z - 0.02)], 0.012, 5, tint=tint)


def porte_ferree(b, rng, bois, cadre, fer, clair):
    """La porte de la cabine : quatre planches, deux pentures qui finissent en volute, un guichet grillagé."""
    z = Z_POUPE - 0.045
    for k in range(4):
        x = 1.01 + 0.88 * (k + 0.5) / 4
        if k in (1, 2):
            planche(b, 'chene', (x, PONT + 0.02, z), (x, 2.70, z), 0.212, 0.06, -Z, tints(rng, bois, 0.08), 0.012, rng, n=1)
            planche(b, 'chene', (x, 2.92, z), (x, 3.13, z), 0.212, 0.06, -Z, tints(rng, bois, 0.08), 0.012, rng, n=1)
        else:
            planche(b, 'chene', (x, PONT + 0.02, z), (x, 3.13, z), 0.212, 0.06, -Z, tints(rng, bois, 0.08), 0.012, rng, n=1)
    lueur_de_cabine(b, 1.23, 1.67, 2.70, 2.92, z + 0.02, 3, *fer)
    for x in (0.92, 1.98):
        poutre(b, 'chene', (x, PONT, z - 0.03), (x, 3.18, z - 0.03), 0.17, 0.17, -Z, cadre, 0.025, rng, 0.9, n=2)
    for y in (2.06, 2.56):
        bande(b, fer[0], [(1.90, y, z - 0.005), (1.30, y, z - 0.005), (1.16, y, z - 0.005)], -Z, 0.075, 0.014, fer[1])
        for s in (-1, 1):
            tube(b, fer[0], spline([(1.20, y, z - 0.014), (1.10, y + s * 0.02, z - 0.014), (1.06, y + s * 0.085, z - 0.014), (1.12, y + s * 0.115, z - 0.014), (1.15, y + s * 0.075, z - 0.014)], 9), (0.018, 0.015, 0.011, 0.008), 5, tint=fer[1])
        semis(b, fer[0], [(x, y, z - 0.020) for x in (1.82, 1.62, 1.42, 1.24)], -Z, 0.020, clair)
    anneau(b, fer[0], (1.13, 2.33, z - 0.045), Z, 0.062, 0.012, clair, 14, 5)
    rivet(b, (1.13, 2.395, z - 0.01), -Z, 0.030, fer[0], clair, 0.8, 7)


def fleche(b, at, dehors, rng, plume=(0.42, 0.10, 0.08)):
    """Une flèche restée dans le bois ; dehors : vers où sort sa hampe."""
    at, d = np.asarray(at, float), unit(dehors)
    long = 0.62
    tube(b, 'chene', [at - d * 0.03, at + d * long], 0.011, 5, tint=(0.72, 0.62, 0.50))
    u = unit(np.cross(d, Y))
    w = np.cross(d, u)
    for q in range(3):
        a = q * 2 * np.pi / 3 + 0.4
        n = u * np.cos(a) + w * np.sin(a)
        p0, p1 = at + d * (long - 0.22), at + d * (long - 0.01)
        sheet(b, 'laine', np.array([[p0, p0 + n * 0.012 + d * 0.0], [p0 + d * 0.05, p0 + d * 0.03 + n * 0.055], [p1, p1 + d * 0.01 + n * 0.055]]), plume)


def nid_de_pie(b, rng, mat, bois, sombre, fer, haut=15.25):
    """Le poste de vigie, autour du mât."""
    tournage(b, mat, [(0.10, 14.50), (0.40, 14.50), (0.52, 14.56), (0.66, haut), (0.60, haut), (0.47, 14.66), (0.10, 14.66)][::-1], (0, 0, MAT), cotes=16, per=tints(rng, bois, 0.12, 0.01, 16), facettes=True)
    for y in (14.68, 15.08):
        r = 0.52 + 0.14 * (y - 14.56) / (haut - 14.56)
        tournage(b, fer[0], [(r, y - 0.035), (r + 0.022, y - 0.030), (r + 0.022, y + 0.030), (r, y + 0.035)], (0, 0, MAT), cotes=16, tint=fer[1])
    for q in range(4):
        a = q * np.pi / 2 + np.pi / 4
        d = np.array((np.sin(a), 0, np.cos(a)))
        poutre(b, mat, np.array((0, 14.02, MAT)) + d * 0.12, np.array((0, 14.52, MAT)) + d * 0.40, 0.075, 0.075, d, sombre, 0.012, rng, 0.6, n=1)
    tournage(b, mat, [(0.61, haut - 0.02), (0.70, haut - 0.02), (0.70, haut + 0.05), (0.61, haut + 0.05)], (0, 0, MAT), cotes=16, tint=sombre)


def emplanture(b, rng, mat, tint, fer):
    """Le pied du mât : son collier, ses coins de bois, son cercle."""
    tournage(b, mat, [(0.64, 0.0), (0.64, 0.13), (0.60, 0.16), (0.44, 0.31), (0.335, 0.33)], (0, PONT, MAT), Y, 16, tint)
    tournage(b, fer[0], [(0.64, 0.035), (0.658, 0.040), (0.658, 0.100), (0.64, 0.105)], (0, PONT, MAT), Y, 16, fer[1])
    for q in range(8):
        a = q * np.pi / 4 + 0.2
        d = np.array((np.sin(a), 0, np.cos(a)))
        poutre(b, mat, np.array((0, PONT + 0.24, MAT)) + d * 0.40, np.array((0, PONT + 0.50, MAT)) + d * 0.35, 0.11, 0.055, d, np.asarray(teinte(tint)) * rng.uniform(1.0, 1.25), 0.012, rng, 0.8, n=1)


def ratelier_du_mat(b, rng, bois, fer, armes=True):
    """Des lances et des haches debout autour du mât, dans une couronne de bois."""
    tournage(b, 'chene', [(0.33, 2.62), (0.60, 2.62), (0.62, 2.65), (0.62, 2.70), (0.60, 2.73), (0.33, 2.73)], (0, 0, MAT), cotes=16, tint=bois)
    tournage(b, fer[0], [(0.62, 2.645), (0.632, 2.650), (0.632, 2.700), (0.62, 2.705)], (0, 0, MAT), cotes=16, tint=fer[1])
    for q, sorte in ((-150, 0), (-118, 1), (-92, 0), (-62, 1), (-32, 0), (60, 0), (100, 1), (140, 0)):
        a = math.radians(q)
        d = np.array((np.sin(a), 0, np.cos(a)))
        o = np.array((0, 0, MAT))
        if sorte == 0:
            lance(b, o + d * 0.70 + Y * (PONT + 0.02), o + d * 0.44 + Y * rng.uniform(3.75, 3.95), rng, 0.34, 0.075, np.cross(d, Y), tints(rng, (0.60, 0.52, 0.46), 0.1))
        else:
            hache(b, o + d * 0.66 + Y * (PONT + 0.02), o + d * 0.47 + Y * rng.uniform(3.05, 3.2), unit(np.cross(d, Y)), rng, 0.25, (0.56, 0.48, 0.42), 0.020, 0.03)


def crosse_de_fanal(b, x, fer, k, fam, rng, volute=False, z=6.48):
    """Un fanal au bord du gaillard : sa crosse part du poteau et le tient au-dessus du pont."""
    y = 5.21 + 0.20 * 1.97 * k                                                                 # où est l'anneau quand la lueur est à sa place
    tube(b, fer[0], spline([(x, POUPE + 0.80, z), (x, y - 0.30, z), (x, y + 0.24, z - 0.02), (x, y + 0.40, z - 0.12), (x, y + 0.36, z - 0.25), (x, y + 0.20, z - 0.30), (x, y + 0.06, z - 0.27)], 18), (0.040, 0.034, 0.028, 0.022, 0.015), 7, tint=fer[1])
    tournage(b, fer[0], [(0.040, -0.05), (0.062, -0.03), (0.062, 0.03), (0.040, 0.05)], (x, POUPE + 1.05, z), Y, 9, np.clip(teinte(fer[1]) * 1.2, 0, 1))
    b.merge(lanterne(fam, 1.0, rng), (x, y + 0.045, z - 0.275), scale=1.97 * k)
    if volute:
        tube(b, fer[0], spline([(x, y - 0.25, z), (x, y - 0.05, z - 0.10), (x, y + 0.10, z - 0.06), (x, y + 0.10, z + 0.02)], 9), (0.018, 0.015, 0.010), 6, tint=fer[1])


def pieces_(b, f, rng, liste, fil=(0.80, 0.72, 0.58), k=2.6, dehors=0.030):
    """Des pièces cousues sur la grande voile, à gros points : (u, v, demi-largeur, demi-hauteur, teinte)."""
    for u, w, du, dv, c in liste:
        jeu = rng.uniform(-0.012, 0.012, (7, 7, 1)) * k * (1, 0.6, 0) * (np.abs(np.linspace(-1, 1, 7))[:, None, None] > 0.9)
        for s in (-1, 1):
            P = sur_voile(f, u - du, u + du, w - dv, w + dv, 7, dehors, s) + jeu
            sheet(b, 'toile', P, c)
            N_ = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
            N_ = N_ * np.where(N_[..., 2:] * s < 0, -1, 1)
            for edge, ne in ((P[:, 0], N_[:, 0]), (P[-1], N_[-1]), (P[::-1, -1], N_[::-1, -1]), (P[0, ::-1], N_[0, ::-1])):
                L_ = lengths(edge)
                d = np.arange(0.03 * k, L_[-1], 0.062 * k)
                at = lambda q: np.stack([np.interp(d, L_, q[:, j]) for j in range(3)], 1)
                q, n = at(edge), unit(at(ne))
                t = unit(edge[-1] - edge[0])
                w_ = np.cross(n, t)
                piqures(b, 'corde', q + (w_ * 0.018 - t * 0.006) * k + n * 0.004, q + (t * 0.006 - w_ * 0.018) * k + n * 0.004, n, 0.010 * k, 0.006 * k, fil)


# --- 130.1 : le drakkar noir ---------------------------------------------------------------------------------------------------------------------

def drakkar(e):
    b, p, v, fl, rng = e.partie('navire_coque'), e.partie('navire_pont'), e.partie('navire_voile'), e.partie('navire_flamme'), e.rng
    e.quille, e.finesse = -1.75, 260
    noir, fume, sombre = (0.90, 0.83, 0.77), (0.58, 0.53, 0.50), (0.44, 0.41, 0.40)
    fer, clair, corde = ('forge', (0.40, 0.40, 0.42)), (0.66, 0.66, 0.69), 0.62
    bordage(b, rng, 'chene', [noir] * 13 + [np.asarray(fume) * 0.92, fume, fume], ['goudron'] * 13 + ['chene'] * 3, ('forge', (0.52, 0.52, 0.54), 0.024, 0.62), np.asarray(sombre) * 1.35, 5.2, 0.10, 0.03, 7)
    # l'étrave s'élargit pour porter le cou du dragon, l'étambot s'enroule en queue
    boucle = crosse((7.75, 12.35), 1.00, 0.26, -42, 250, 19)
    ka = np.linspace(0.92, 0.30, 19)
    path, dos = quille(b, 'chene', C, [(0, -12.55), (1, -12.92), (3, -13.15), (4.2, -13.32, 1.1, 1.1), (4.85, -13.42, 1.75, 1.55), (5.35, -13.46, 2.0, 1.80)],
                       [(0.3, 10.98), (1.5, 11.10), (3.0, 11.20), (4.3, 11.36), (5.3, 11.66), (6.2, 11.92), (6.75, 11.90)] + [(y, z, k, k) for (y, z), k in zip(boucle, ka)],
                       0.36, 0.50, sombre, rng, (10.2, -12.0), 92, 20, 0.12, 0.05)
    fermeture(b, rng, 'chene', np.asarray(fume) * 0.9, sombre, np.asarray(fume) * 0.95)
    for i in range(2, 27, 3):                                                                # les piquants de la queue
        q = float(np.interp(i, (0, 27), (0.36, 1.0)))
        t = unit(path[i + 1] - path[i - 1])
        lame(b, np.array([(-0.17, 0), (0.045, 0.27), (0.21, 0.41), (0.17, 0)]) * q, path[i] - dos[i] * 0.21 * q, -t, -dos[i], 0.115 * q, 0.2, (0.46, 0.42, 0.40), 1.2, 'chene')
    preceinte(b, rng, 'chene', sombre)
    for s in (-1, 1):
        frise_bord(b, C, 1, 'tresse', -12.2, 10.7, 0.715, 0.790, s, (0.74, 0.65, 0.56), 60, 0.068)
        for z0, z1 in ((-12.3, -7.35), (5.75, 10.7)):                                          # les panneaux sculptés de la proue et de la poupe
            frise_bord(b, C, 1, 'corbeaux' if z0 < 0 else 'spirales', z0, z1, 0.852, 0.965, s, (0.74, 0.65, 0.56), 18, 0.070)
        for z in (-12.3, -9.85, -7.35, -4.42, -1.52, 1.38, 4.28, 5.75, 8.2, 10.7):
            sangle(b, C, z, 0.695, 0.995, s, *fer, 0.15, 0.022, 0.072, 6, 0.034)
    # les ponts, les cloisons, l'escalier
    clou = ('forge', (0.42, 0.42, 0.44), 0.020)
    ponts(p, rng, 'chene', (0.80, 0.755, 0.70), np.asarray(sombre) * 1.1, clou, (0.10, 0.09, 0.08))
    cloison_bois(p, rng, 'chene', np.asarray(fume) * 0.94, Z_POUPE, PONT, POUPE - 0.05, -1, trous=((1.01, 1.89, 3.14),))
    cloison_bois(p, rng, 'chene', np.asarray(fume) * 0.94, Z_PROUE, PONT, PROUE - 0.05, 1)
    for z, y, s in ((Z_POUPE - 0.09, POUPE - 0.11, -1), (Z_PROUE + 0.09, PROUE - 0.11, 1)):      # la poutre sculptée du bord des gaillards
        r = float(C.large(z, y)) - 0.03
        poutre(p, 'chene', (-r, y, z), (r, y, z), 0.15, 0.24, Y, sombre, 0.02, rng, 0.8, n=5)
        frise(p, 1, 'tresse', (-r * s, y, z + s * 0.078), (r * s, y, z + s * 0.078), (0, 0, s), 0.17, (0.74, 0.65, 0.56))
    escalier(p, rng, 'chene', (0.68, 0.63, 0.59), sombre, fer)
    porte_ferree(p, rng, fume, sombre, fer, clair)
    membrures(p, rng, 'chene', sombre, scale=[(1.1, 1.2), (1.0, 1.0), (0.9, 0.9)])
    plat_bord(p, 'chene', C, 0.34, 0.18, np.asarray(sombre) * 1.12, rng, 0.035, 44, 0.9, 0.035)
    r_ = float(C.large(10.98, 4.80)) + 0.10
    poutre(p, 'chene', (-r_, 4.90, 11.0), (r_, 4.90, 11.0), 0.30, 0.18, Y, np.asarray(sombre) * 1.12, 0.035, rng, 0.9, n=2)
    for s in (-1, 1):                                                                        # ferré de loin en loin
        for z in (-11.4, -9.2, -5.15, -0.8, 3.55, 6.1, 8.6, 10.3):
            c = C.p(z, 1.0) * (s, 1, 1) + (0, 0.035, 0)
            t = unit((C.p(z + 0.05, 1.0) - C.p(z - 0.05, 1.0)) * (s, 1, 1))
            w = np.cross(t, Y) * s
            bande(p, fer[0], [c - w * 0.18 - Y * 0.095, c - w * 0.18 + Y * 0.095, c + w * 0.18 + Y * 0.095, c + w * 0.18 - Y * 0.095], [-w, -w * 0.6 + Y, w * 0.6 + Y, w], 0.17, 0.016, fer[1])
            semis(p, fer[0], [c + Y * 0.112 - w * 0.10, c + Y * 0.112 + w * 0.10], Y, 0.028, clair)
        poutre(p, 'chene', (0, 4.92, -13.05), (s * 1.42, 4.62, -11.85), 0.26, 0.24, Y, np.asarray(sombre) * 1.05, 0.04, rng, 0.8)      # la guirlande
    # les rambardes : des planches découpées entre des poteaux ferrés
    fuseau = np.array([(0.055, 0.0), (0.055, 0.12), (0.034, 0.18), (0.075, 0.33), (0.082, 0.44), (0.036, 0.60), (0.036, 0.66), (0.060, 0.74), (0.060, 0.86)])

    def montant(q, at, h):
        poutre(q, 'chene', at - Y * 0.05, at + Y * (h + 0.10), 0.125, 0.125, Z, sombre, 0.02, rng, 0.9, n=1)
        planche(q, fer[0], at + Y * (h + 0.095) - X * 0.07, at + Y * (h + 0.095) + X * 0.07, 0.14, 0.03, Y, fer[1], 0.006, n=1)
        rivet(q, at + Y * (h + 0.095), Y, 0.040, 'forge', clair, 0.9, 6)

    def barreau(q, at, h):
        u = X if abs(at[2] - 6.48) < 0.05 else Z
        k = fuseau * (1, h / 0.86)
        lame(q, np.vstack([k, k[::-1] * (-1, 1)]), at, u, Y, 0.045, 0.12, tints(rng, fume, 0.08), 1.2, 'chene')
    rambardes(p, montant, barreau, lambda q, a, z: poutre(q, 'chene', a, z, 0.15, 0.10, Y, np.asarray(sombre) * 1.1, 0.022, rng, 0.9, pas=0.9), pas=0.30)
    bois_de_cerf(p, (1.45, 3.86, 6.385), 0.62, 180)
    # le dragon
    tete, taille = np.array((0, 8.62, -13.55)), 20.0
    bois = (0.56, 0.50, 0.465)
    place = poser_figure(b, 'b_dragon', 'chene', tete, AVANT, Y, taille, bois, 7600, creux=0.34, grain=0.5,
                         autre=(lambda q: (q[:, 0] > 0.006) & (q[:, 0] < 0.057) & (np.abs(q[:, 2]) < 0.0078) & (q[:, 1] < 0.0015) & (q[:, 1] > -0.0185), 'chene', (0.62, 0.15, 0.13)))
    crocs(b, place, figures.CROCS_DRAGON, taille, 'os', (0.86, 0.80, 0.68))
    for s in (-1, 1):
        rivet(b, place((0.0130, 0.0132, 0.0166 * s)), (s, 0.1, -0.25), 0.064, 'laiton', (0.95, 0.62, 0.24), 0.8, 11)
        rivet(b, place((0.0136, 0.0132, 0.0184 * s)), (s, 0.1, -0.25), 0.027, 'lisse', (0.05, 0.04, 0.04), 0.7, 7)
    a = np.linspace(0, 2 * np.pi, 25)
    tour = unit(np.stack([np.cos(a), 0 * a, np.sin(a)], 1))
    for y, zc, rx, rz in ((5.28, -13.46, 0.415, 0.565), (5.68, -13.565, 0.405, 0.555)):          # les colliers de fer du cou
        q = np.stack([np.cos(a) * rx, y - 0.075 * np.sin(a), zc + np.sin(a) * rz], 1)
        bande(b, fer[0], q, tour, 0.18, 0.030, fer[1], caps=False)
        semis(b, fer[0], q[:-1:2] + tour[:-1:2] * 0.028, tour[:-1:2], 0.030, clair)
    b.merge(lanterne(1, 1.0, rng), (0, 7.60, -14.48), scale=2.7)                              # pendue à sa mâchoire
    chaine(b, (0, 7.98, -14.45), (0, 7.56, -14.48), 0.0, 0.115, 0.016)
    b.merge(lanterne(1, 1.0, rng), (0, 6.98, 12.72), scale=2.7)                               # et à la boucle de la queue
    chaine(b, (0, 7.42, 12.70), (0, 6.94, 12.72), 0.0, 0.115, 0.016)
    gouvernail(b, rng, 'chene', np.asarray(fume) * 0.9, fer, ('chene', (0.70, 0.63, 0.57)), pomme_=lambda q, at: ligature(q, at + Z * 0.22, Z, 0.045, 0.40, 0.018, 0.55))
    couleurs = (((0.40, 0.085, 0.070), (0.20, 0.19, 0.19)), ((0.58, 0.52, 0.43), (0.34, 0.075, 0.065)), ((0.24, 0.24, 0.26), (0.54, 0.48, 0.40)))
    for s, k, at, n in places_des_ecus():
        c = couleurs[(k + (s > 0)) % 3]
        bouclier_rond(b, at, unit(n + Y * rng.uniform(-0.03, 0.06)), 0.48, rng, *c, quartiers=(4, 2, 6)[(k + (s > 0)) % 3], cercle=fer, haut=turn(0, 0, rng.uniform(-25, 25)) @ Y)
    for s, k, dx, dy, vers_ in ((-1, 2, 0.16, 0.14, (0.55, -0.45)), (-1, 6, -0.20, 0.12, (0.45, 0.50)), (1, 4, 0.10, -0.16, (0.60, 0.40))):      # des flèches y sont restées
        at, n = [(q, m) for t, j, q, m in places_des_ecus() if (t, j) == (s, k)][0]
        fleche(b, at + Z * dx + Y * dy + n * 0.02, n * 0.52 + Y * vers_[0] * 0.5 + Z * vers_[1] * 1.6, rng)
    # le mât et tout son gréement
    mature(b, rng, 'chene', (0.50, 0.46, 0.43), (0.50, 0.46, 0.43), corde, fer)
    haubans(b, rng, corde, ('chene', (0.46, 0.42, 0.40)), fer, etais=((0, 6.6, -13.12), (0, 6.35, 11.70)))
    nid_de_pie(b, rng, 'chene', fume, sombre, fer)
    sculpture(b, 'corbeau', 'forge', (0.62, 15.27, -4.46), (0.25, 0, -0.97), Y, 0.85, (0.34, 0.35, 0.40), 1200)
    emplanture(p, rng, 'chene', sombre, fer)
    rateliers(p, rng, 'chene', sombre, corde)
    # sur le pont
    tonneaux(p, rng, fume, 'fer')
    caisses(p, rng, (0.66, 0.61, 0.56), fer)
    glene(p, (-1.35, PONT, -4.95), 0.36, 5, 0.026, corde, rng)
    glene(p, (float(C.large(5.2, PONT)) - 0.52, PONT, 5.05), 0.32, 5, 0.024, corde, rng)
    glene(p, (0.9, PROUE, -9.7), 0.34, 5, 0.026, corde, rng)
    grappin(p, (0.10, PROUE + 0.17, -10.7), rng, 2.5, fer, 150)
    for z, yaw in ((-1.15, -90), (0.55, -90), (2.25, -90), (3.95, -90)):                       # les coffres des rameurs, contre le bord de tribord
        coffre_ferre(p, (float(C.large(z, PONT)) - 0.44, PONT, z), 1.02, 0.46, 0.46, rng, tints(rng, (0.56, 0.51, 0.47), 0.10), fer, yaw=yaw)
    x = float(C.large(0.55, PONT)) - 0.44
    peau(p, [(x + 0.05, PONT + 0.475, 0.05), (x + 0.05, PONT + 0.485, 0.55), (x + 0.05, PONT + 0.475, 1.05)], [Y, Y, Y], 0.25, (0.80, 0.76, 0.72), (0.42, 0.40, 0.40), rng, pattes=0.14, tombe=1.4, queue=False, frange=0.07)
    ratelier_du_mat(p, rng, sombre, fer)
    for x in (-1.05, LARGE_POUPE - 0.02):                                                    # les deux fanaux du gaillard, sur leur crosse de fer
        crosse_de_fanal(p, x, fer, 1.15, 1, rng)
    # la voile : laine noircie, deux bandes de sang, un grand corbeau pâle dans son cercle, des pièces cousues
    dents = rng.uniform(0, 1, 97)

    def f(u, w):
        q = toile_au_vent(u, np.minimum(w, 1))
        loque = np.interp(np.clip(np.asarray(u) * 96, 0, 96), np.arange(97), dents)
        q[..., 1] += np.where(w > 0.95, (loque - 0.35) * 0.42 * np.clip((w - 0.95) / 0.05, 0, 1), 0)
        return q
    nuit, sang, pale = np.array((0.45, 0.405, 0.36)), np.array((0.40, 0.075, 0.060)), (0.80, 0.74, 0.64)
    voile(v, f, 6, 20, [nuit, nuit * 1.06, ('laine', sang), ('laine', sang * 0.95), nuit * 1.04, nuit, nuit * 1.08, nuit * 0.97, ('laine', sang * 0.95), ('laine', sang), nuit, nuit * 0.94],
          ralingue=(0.040, 'corde', 0.55), coutures=(0.24, 0.21, 0.19))
    r = 2.45
    for s in (-1, 1):
        signe_disque(v, 1, 'corbeau', f, 0.50, 0.47, r * 0.90, 0.70, pale, s, 0.055, 60, 9)
        rond_peint(v, f, 0.50, 0.47, r, r + 0.18, 'toile', pale, s, 96, 0.050, 0.010, rng)
        rond_peint(v, f, 0.50, 0.47, r + 0.30, r + 0.36, 'toile', np.asarray(pale) * 0.9, s, 96, 0.050, 0.003, rng)
    pieces_(v, f, rng, [(0.085, 0.62, 0.060, 0.105, (0.50, 0.45, 0.38)), (0.80, 0.80, 0.055, 0.085, (0.30, 0.28, 0.28)), (0.385, 0.905, 0.050, 0.055, (0.46, 0.41, 0.34)), (0.915, 0.24, 0.045, 0.10, (0.44, 0.40, 0.33)), (0.20, 0.30, 0.045, 0.07, (0.36, 0.33, 0.30))])
    laceries(v, f, rng, corde, 24, 0.022)
    garcettes(v, f, (0.115, 0.23), 16, 0.55, 0.014, corde, rng)
    # la flamme : une longue langue de laine rouge, fendue et mangée par le vent
    mange = rng.uniform(0, 1, 18)
    flamme(fl, 'laine', sang * 1.25, lambda u, w: 0.32 * (1 - 0.62 * u) * (1 - 2 * w) + np.where(u > 0.55, 1, 0) * (np.interp(u * 17, np.arange(18), mange) - 0.5) * 0.10 * (1 - 2 * w))
    e.salir(0.02, 0.0)


# --- 130.2 : la nef au cygne --------------------------------------------------------------------------------------------------------------------------

def aile_levee(b, s, rng, mat, tint, envers, or_):
    """Une aile de cygne à demi levée : son os doré part de l'encolure, trois rangs de couvertures en écailles, puis onze grandes plumes au bout doré
    qui retombent par-dessus le bord. Dessinée à plat, en (z, hauteur), puis posée contre la coque et au-dessus d'elle, un peu évasée."""
    e = 0.04
    dos_ = spline(np.array([(-13.28, 5.52), (-13.02, 6.08), (-12.50, 6.60), (-11.75, 6.96), (-10.90, 7.08), (-10.10, 6.98), (-9.45, 6.72)]), 60)
    fuite = spline(np.array([(-6.15, 5.85), (-6.75, 4.92), (-7.45, 4.28), (-8.25, 3.92), (-9.10, 3.78), (-9.95, 3.82), (-10.75, 3.96), (-11.45, 4.16), (-12.05, 4.40), (-12.55, 4.72)])[::-1], 60)
    le_long = lambda ligne_, t: np.stack([np.interp(t, np.linspace(0, 1, 60), ligne_[:, k]) for k in range(2)], -1)

    def P(q, o):
        z, y = q[..., 0], q[..., 1]
        h = C.bord(z)
        x = C.large(z, np.minimum(y, h)) + 0.26 * np.maximum(y - h, 0)
        return np.stack([s * (np.maximum(x, 0.40) + 0.25 + o), y, z], -1)

    def plume(u, f0, f1, demi, o, n, ton, dore=0.0, dessous=False, tige=0.0):
        """La plume de rang u (0 : contre le cou, 1 : au bout de l'aile), de f0 à f1 de la largeur de l'aile."""
        a, z = le_long(dos_, 0.03 + 0.93 * u), le_long(fuite, u)
        L_ = np.linalg.norm(z - a)
        rond = f1 - 1.15 * demi / L_
        f = np.concatenate([np.linspace(f0, rond, n), rond + (f1 - rond) * np.sin(np.radians((24, 46, 66, 81, 90)))])
        d = unit(z - a)
        w = np.array((d[1], -d[0]))                                                             # vers la plume d'en dessous (contre le cou)
        axe = a + (z - a) * f[:, None] - w * (0.050 * L_ * np.sin(np.pi * f))[:, None]
        r = demi * np.minimum(0.62 + 0.75 * (f - f0) / (f1 - f0), 1.0) * np.sqrt(np.clip(1 - (np.clip(f - rond, 0, None) / (f1 - rond)) ** 2, 0.0004, 1))
        cols = np.array((-1.0, -0.52, 0.0, 0.52, 1.0))
        q = axe[:, None] + w * (r[:, None] * cols)[..., None]
        bombe = np.array((0.000, 0.030, 0.024, 0.034, 0.008)) + 0.030 * cols
        G = P(q, o + bombe * np.minimum(r / demi * 1.4, 1)[:, None])
        N_ = unit(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)))
        N_ = N_ * np.where(N_[..., :1] * s < 0, -1, 1)
        w_ = np.cross(G[1, 2] - G[1, 1], G[2, 1] - G[1, 1])                                       # le sens des triangles de grid()
        tourne = np.dot(w_, N_[1, 1]) < 0
        fonce = np.clip(0.80 + 0.28 * (f - f0) / (f1 - f0), 0, 1.04)[:, None, None] * (1 + (np.array((0.70, 1.0, 0.90, 1.04, 0.86)) - 1))[None, :, None]
        uv = np.stack([np.repeat((f * L_)[:, None], 5, 1), r[:, None] * cols], -1)
        k = len(f) - 1 if not dore else int(np.searchsorted(f * L_, f1 * L_ - dore))
        for part, m_, c in ((slice(0, k + 1), mat, np.asarray(teinte(tint)) * ton), (slice(k, None), or_[0], np.asarray(teinte(or_[1])))):
            if part.start == k and not dore:
                continue
            grid(b, m_, G[part], uv[part] / np.asarray(TILE[m_]), np.clip(c * (fonce[part] if m_ == mat else fonce[part] ** 0.5), 0, 1), N_[part], tourne)
        if dessous:
            grid(b, mat, G - N_ * 0.022, uv / np.asarray(TILE[mat]), np.clip(np.asarray(teinte(envers)) * ton * fonce, 0, 1), -N_, not tourne)
        if tige:
            tube(b, or_[0], (G[:, 2] + N_[:, 2] * tige * 0.4)[:-3], (tige, tige * 0.9, tige * 0.4), 4, tint=or_[1], caps=False)
    for i in range(11):
        plume(i / 10, 0.03, 1.0, 0.400, 0.0, 7, rng.uniform(0.95, 1.04), 0.34, True, 0.024)
    for i in range(11):
        plume((i + 0.35) / 10.6, 0.17, 0.615, 0.315, 0.055, 4, rng.uniform(0.97, 1.05), 0.0, False, 0.019)
    for i in range(12):
        plume((i + 0.2) / 12.2, 0.06, 0.375, 0.262, 0.100, 3, rng.uniform(0.98, 1.06))
    for i in range(14):
        plume((i + 0.3) / 15.2, 0.0, 0.195, 0.205, 0.140, 2, rng.uniform(0.98, 1.06))
    q = P(dos_[::3], 0.10)
    tube(b, or_[0], q, (0.10, 0.165, 0.155, 0.135, 0.105, 0.07, 0.03), 9, tint=or_[1])
    n = unit(np.array((s * 1.0, 0.25, -0.55)))                                                   # à l'épaule, une rose
    c = q[1] + n * 0.14
    tournage(b, or_[0], [(0.27, -0.10), (0.29, -0.02), (0.25, 0.04), (0.0, 0.05)], c, n, 14, or_[1])
    e1 = unit(np.cross(n, Y))
    for a in np.arange(6) * np.pi / 3:
        boule(b, or_[0], c + n * 0.055 + (e1 * np.cos(a) + np.cross(n, e1) * np.sin(a)) * 0.155, 0.085, or_[1], 7, 4, 0.7, n)
    boule(b, 'rouge', c + n * 0.075, 0.070, (0.72, 0.30, 0.28), 8, 4, 0.8, n)


def arche(cx, y0, large, haut, n=9, rise=0.9):
    """Le contour (x, y) d'une baie en arc, de bas en bas."""
    a = np.linspace(0, np.pi, n)
    h = haut - large / 2 * rise
    return np.array([(cx + large / 2, y0)] + [(cx + np.cos(q) * large / 2, y0 + h + np.sin(q) * large / 2 * rise) for q in a] + [(cx - large / 2, y0)])


def verriere(b, cx, y0, large, haut, z, mat, cadre, rng):
    """Une baie en arc qui regarde la proue : ses carreaux de couleur sertis de plomb, son cadre."""
    miel, bleu, rouge_, vert = (1.0, 0.74, 0.34), (0.16, 0.32, 0.70), (0.78, 0.12, 0.10), (0.20, 0.52, 0.34)
    h = haut - large / 2 * 0.9
    toit = lambda x: y0 + h + 0.9 * np.sqrt(np.maximum((large / 2) ** 2 - (np.asarray(x) - cx) ** 2, 0))
    xs, ys = cx + large * np.array((-0.5, -0.17, 0.17, 0.5)), y0 + h * np.linspace(0, 1, 5)
    dessin = ((bleu, miel, vert, miel, rouge_), (miel, rouge_, miel, bleu, miel), (vert, miel, bleu, miel, rouge_))
    for i in range(3):
        for j in range(5):
            x = np.linspace(xs[i + 1], xs[i], 5)                                                # de gauche à droite pour qui regarde vers la poupe
            bas = np.full(5, ys[j])
            top = np.full(5, ys[j + 1]) if j < 4 else toit(x)
            P = np.stack([np.stack([x, top, 0 * x + z], 1), np.stack([x, bas, 0 * x + z], 1)], 1)
            c = np.clip(np.asarray(dessin[i][j]) * rng.uniform(0.88, 1.10), 0, 1)
            grid(b, 'vitrail', P, P[..., :2] / 0.8, np.broadcast_to(c, P.shape), np.broadcast_to(-Z, P.shape))
    plomb = lambda p, q: tube(b, 'forge', [p, q], 0.011, 4, tint=(0.34, 0.34, 0.36), caps=False)
    for x in xs[1:-1]:
        plomb((x, y0, z - 0.006), (x, float(toit(x)), z - 0.006))
    for y in ys[1:]:
        plomb((xs[0], y, z - 0.006), (xs[-1], y, z - 0.006))
    q = arche(cx, y0, large, haut)
    poutre(b, mat, np.array([(x, y, z - 0.03) for x, y in q]), None, 0.09, 0.10, -Z, cadre, 0.016, rng, 0.5)
    planche(b, mat, (cx - large / 2 - 0.09, y0 - 0.03, z - 0.04), (cx + large / 2 + 0.09, y0 - 0.03, z - 0.04), 0.16, 0.06, Y, cadre, 0.012, rng, n=1)


def porte_en_arc(b, rng, mat, tint, cadre, cadre_tint, fer, clair):
    """La porte de la cabine : son battant peint sous un arc, deux pentures de laiton, une rosace."""
    z = Z_POUPE - 0.040
    q = arche(0, 0, 0.88, 1.40, 11, 0.72)
    lame(b, q * (-1, 1), (1.45, PONT + 0.02, z), -X, Y, 0.06, 0.04, tint, 1.15, mat, centre=(0, 0.8))
    for x in (1.23, 1.45, 1.67):
        planche(b, mat, (x, PONT + 0.03, z - 0.031), (x, PONT + 1.12, z - 0.031), 0.014, 0.004, -Z, np.asarray(teinte(tint)) * 0.45, 0.001, n=1)
    r = arche(1.45, PONT, 1.06, 1.52, 13, 0.72)
    poutre(b, cadre, np.array([(x, y, z - 0.02) for x, y in r]), None, 0.13, 0.17, -Z, cadre_tint, 0.025, rng, 0.5)
    for y in (2.02, 2.62):
        bande(b, fer[0], [(1.87, y, z - 0.032), (1.40, y, z - 0.032), (1.20, y, z - 0.032)], -Z, 0.060, 0.012, fer[1])
        for s in (-1, 1):
            tube(b, fer[0], spline([(1.24, y, z - 0.040), (1.14, y + s * 0.015, z - 0.040), (1.10, y + s * 0.075, z - 0.040), (1.16, y + s * 0.10, z - 0.040)], 8), (0.015, 0.012, 0.008), 5, tint=fer[1])
        semis(b, fer[0], [(x, y, z - 0.046) for x in (1.80, 1.62, 1.44, 1.28)], -Z, 0.016, clair)
    for a in np.arange(6) * np.pi / 3:
        boule(b, fer[0], (1.45 + np.cos(a) * 0.075, 2.33 + np.sin(a) * 0.075, z - 0.036), 0.038, fer[1], 7, 4, 0.6, -Z)
    boule(b, fer[0], (1.45, 2.33, z - 0.042), 0.034, clair, 8, 5)
    anneau(b, fer[0], (1.13, 2.33, z - 0.060), Z, 0.050, 0.010, clair, 14, 5)
    for s in (-1, 1):                                                                        # les deux colonnes du porche
        colonne(b, (1.45 + s * 0.67, PONT, z - 0.07), 1.46, 0.062, cadre, cadre_tint, ('dorure', (0.92, 0.84, 0.74)), rng)


def colonne(b, at, haut, r, mat, tint, or_, rng, cotes=10):
    """Une colonnette : sa base et son chapiteau dorés, son fût torsadé d'un filet."""
    at = np.asarray(at, float)
    tournage(b, mat, [(r * 0.9, haut * 0.10), (r * 0.82, haut * 0.5), (r * 0.76, haut * 0.86)], at, Y, cotes, tint)
    for y, k in ((0.0, 1), (haut, -1)):
        tournage(b, or_[0], [(r * 1.45, 0.0), (r * 1.45, 0.045), (r * 1.05, 0.065), (r * 1.25, 0.095), (r * 0.9, 0.125), (r * 0.82, haut * 0.11)], at + Y * y, Y * k, cotes, or_[1])
    a = np.linspace(0, 2 * np.pi * 3, 25)
    cord(b, np.stack([np.sin(a) * r * 0.86, haut * (0.12 + 0.74 * a / a[-1]), np.cos(a) * r * 0.86], 1) + at, 0.011, 4, (0.86, 0.66, 0.34))


def banquette(b, rng, z0, z1, places, bois, cadre, etoffe, or_, gland):
    """Le banc qui suit le bord de tribord, derrière l'équipage : ses panneaux ajourés de quatre-feuilles et ses coussins."""
    haut = PONT + 0.44
    zz = np.linspace(z0, z1, 11)
    r = np.asarray(C.large(zz, haut)) - 0.10
    lisse(b, 'chene', np.stack([r - 0.24, 0 * zz + haut - 0.025, zz], 1), 0.50, 0.055, bois, rng, c=0.018, use=0.5)
    zf = np.linspace(z0, z1, 19)
    x = np.asarray(C.large(zf, haut)) - 0.10 - 0.45
    P = np.stack([np.stack([x, 0 * zf + y, zf], 1) for y in (haut - 0.055, PONT + 0.05)], 1)
    frise_libre(b, 2, 'quatrefeuilles', P, or_[1])
    lisse(b, 'chene', np.stack([x - 0.006, 0 * zf + PONT + 0.04, zf], 1)[::2], 0.045, 0.085, cadre, rng, c=0.012)
    pas = (z1 - z0) / places
    for k in range(places + 1):
        z = z0 + pas * k
        q = float(C.large(z, haut)) - 0.55
        poutre(b, 'chene', (q - 0.012, PONT, z), (q - 0.012, haut - 0.05, z), 0.085, 0.060, -X, cadre, 0.014, rng, 0.5, n=1)
        if k < places:
            zc = z + pas / 2
            c = float(C.large(zc, haut)) - 0.10 - 0.235
            t = math.degrees(math.atan2(float(C.large(zc + 0.3, haut)) - float(C.large(zc - 0.3, haut)), 0.6))
            coussin(b, (c, haut, zc), 0.44, pas - 0.10, 0.13, 'laine', tints(rng, etoffe, 0.06), rng, gland, t)


def grand_tapis(b, xs, zs, y, rng, champ, bordure, or_, frange=0.16):
    """Le grand tapis du pont : son champ de brocart, sa bordure où court un pampre d'or, ses franges."""
    (x0, x1), (z0, z1) = xs, zs
    w = 0.36

    def aplat(mat, a, c, h, tint, n=5):
        zz = np.linspace(a[1], c[1], n)
        sheet(b, mat, np.stack([np.stack([np.full(n, x), y + h + 0 * zz, zz], 1) for x in (a[0], c[0])], 0), tint)
    aplat('brocart', (x0 + w, z0 + w), (x1 - w, z1 - w), 0.006, champ, 9)
    for a, c in (((x0, z0), (x0 + w, z1)), ((x1 - w, z0), (x1, z1)), ((x0 + w, z0), (x1 - w, z0 + w)), ((x0 + w, z1 - w), (x1 - w, z1))):
        aplat('laine', a, c, 0.006, bordure, 7)
    g, h = 0.07, y + 0.011
    f = lambda P: frise_libre(b, 2, 'pampre', np.asarray(P, float), or_, normale=Y, mat=None)
    zz, xx = np.linspace(z0 + g, z1 - g, 9), np.linspace(x0 + w, x1 - w, 5)
    f([[(x0 + w - g, h, z), (x0 + g, h, z)] for z in zz])                                     # lus depuis le milieu du tapis
    f([[(x1 - w + g, h, z), (x1 - g, h, z)] for z in zz[::-1]])
    f([[(x, h, z0 + w - g), (x, h, z0 + g)] for x in xx[::-1]])
    f([[(x, h, z1 - w + g), (x, h, z1 - g)] for x in xx])
    for a, c in (((x0 + w - 0.02, z0 + w - 0.02), (x0 + w + 0.02, z1 - w + 0.02)), ((x1 - w - 0.02, z0 + w - 0.02), (x1 - w + 0.02, z1 - w + 0.02)), ((x0 + w, z0 + w - 0.02), (x1 - w, z0 + w + 0.02)), ((x0 + w, z1 - w - 0.02), (x1 - w, z1 - w + 0.02))):
        aplat('laine', a, c, 0.012, (0.80, 0.58, 0.26), 5)
    for z, s in ((z0, -1), (z1, 1)):
        x = np.arange(x0 + 0.02, x1, 0.052)
        a = np.stack([x, 0 * x + y + 0.006, 0 * x + z], 1)
        piqures(b, 'corde', a, a + np.stack([rng.uniform(-0.015, 0.015, len(x)), 0 * x - 0.004, 0 * x + s * frange], 1), Y, 0.026, 0.008, (0.86, 0.66, 0.34))


def guirlande(b, a, z, n, rng, teintes, k=0.62, mou=0.10):
    """Des fanions en pointe pendus le long d'un étai."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    t = np.linspace(0.10, 0.90, n)
    d = unit((z - a) * (1, 0, 1))
    for i, q in enumerate(t):
        p = a + (z - a) * q - Y * mou * 4 * q * (1 - q)
        w = (z - a) / np.linalg.norm(z - a) * k * 0.36
        sway = X * rng.uniform(-0.10, 0.10)
        P = np.array([[p - w, p - w * 0.55 - Y * k * 0.55 + sway * 0.4, p - Y * k + sway], [p, p - Y * k * 0.55 + sway * 0.7, p - Y * k * 1.02 + sway], [p + w, p + w * 0.55 - Y * k * 0.55 + sway * 0.4, p - Y * k * 1.02 + sway]])
        sheet(b, 'laine', P, teintes[i % len(teintes)])
    return d


def nef_au_cygne(e):
    b, p, v, fl, rng = e.partie('navire_coque'), e.partie('navire_pont'), e.partie('navire_voile'), e.partie('navire_flamme'), e.rng
    e.quille, e.finesse = -1.75, 260
    miel, noyer, creme, rouge_ = (0.90, 0.80, 0.68), (0.50, 0.40, 0.34), (0.80, 0.78, 0.73), (0.66, 0.60, 0.60)
    or_, dore, laiton, clair = ('dorure', (0.92, 0.84, 0.74)), (0.86, 0.66, 0.34), ('laiton', LAITON), OR
    marine, ecarlate, lin = (0.17, 0.27, 0.50), (0.56, 0.085, 0.075), (0.86, 0.82, 0.74)
    bordage(b, rng, 'chene', [creme] * 8 + [miel] * 5 + [rouge_] * 3, ['blanc'] * 8 + ['chene'] * 5 + ['rouge'] * 3, ('laiton', LAITON, 0.022, 0.62), np.asarray(miel) * 0.88, 6.0, 0.05, 0.0, 8)
    # l'étrave porte le cygne, l'étambot finit en volute de violon
    volute = crosse((7.35, 11.58), 1.02, 0.15, -62, 450, 27, -1)
    kv = np.linspace(1.0, 0.36, 27)
    path, dos = quille(b, 'chene', C, [(0, -12.55), (1, -12.92), (3, -13.15), (4.2, -13.32, 1.1, 1.1), (4.85, -13.42, 1.85, 1.70), (5.55, -13.48, 1.9, 1.9)],
                       [(0.3, 10.98), (1.5, 11.10), (3.0, 11.20), (4.3, 11.32), (5.3, 11.44), (6.0, 11.66)] + [(y, z, 1.0, k) for (y, z), k in zip(volute, kv)],
                       0.36, 0.48, noyer, rng, (10.2, -12.0), 104, 20, 0.12, 0.05, 0.4)
    fermeture(b, rng, 'rouge', rouge_, noyer, np.asarray(miel) * 0.95)
    for s in (-1, 1):                                                                        # la volute : son filet d'or, sa rose au cœur
        n = int(np.argmin(np.abs(path[:90, 1] - 5.15) + 9 * (np.arange(90) < 34)))
        tube(b, or_[0], path[:n] + X * s * 0.185, (0.02, 0.035, 0.042, 0.042), 5, tint=or_[1])
        boule(b, or_[0], path[n - 1] + X * s * 0.185, 0.075, or_[1], 8, 5, 0.6, X)
        for q in np.arange(6) * np.pi / 3:
            boule(b, or_[0], (s * 0.18, 7.35 + 0.15 * np.sin(q), 11.58 + 0.15 * np.cos(q)), 0.085, or_[1], 7, 4, 0.7, X)
        boule(b, 'laiton', (s * 0.22, 7.35, 11.58), 0.075, OR, 8, 5)
    front = (path[:, 1] < 4.2) & (path[:, 2] < -11.0)
    bande(b, 'laiton', path[front] + dos[front] * 0.235, dos[front], 0.17, 0.022, OR)
    preceinte(b, rng, 'chene', noyer, use=0.35)
    for s in (-1, 1):
        zz = np.linspace(-12.97, 10.95, 45)
        fin = np.clip(np.minimum(zz + 13, 11.6 - zz) / 1.1, 0.35, 1.0)
        for w, r, d in ((0.500, 0.034, 0.070), (0.992, 0.040, 0.075), (0.700, 0.030, 0.070), (0.797, 0.030, 0.095)):   # les filets d'or
            tube(b, or_[0], C.p(zz, w, d * fin) * (s, 1, 1), r, 6, tint=or_[1])
        frise_bord(b, C, 2, 'arcs', -12.0, 10.75, 0.704, 0.790, s, (1.0, 0.80, 0.42), 60, 0.070)
        frise_bord(b, C, 2, 'pampre', 5.75, 10.75, 0.850, 0.965, s, (1.0, 0.80, 0.42), 18, 0.072)
        for z in (5.75, 10.75):
            sangle(b, C, z, 0.835, 0.985, s, 'laiton', LAITON, 0.13, 0.020, 0.074, 4, 0)
        aile_levee(b, s, rng, 'lisse', (0.80, 0.78, 0.74), (1.0, 0.98, 0.94), or_)
    # les ponts, la façade du gaillard, l'escalier
    ponts(p, rng, 'chene', (0.96, 0.88, 0.78), noyer, ('laiton', LAITON, 0.018), (0.20, 0.15, 0.11), spread=0.06)
    cloison_bois(p, rng, 'chene', np.asarray(miel) * 0.92, Z_POUPE, PONT, POUPE - 0.05, -1, 0.36, ((1.01, 1.89, 3.02),), 0.05)
    cloison_bois(p, rng, 'chene', np.asarray(miel) * 0.92, Z_PROUE, PONT, PROUE - 0.05, 1, 0.36, (), 0.05)
    for z, y, s in ((Z_POUPE - 0.09, POUPE - 0.11, -1), (Z_PROUE + 0.09, PROUE - 0.11, 1)):
        r = float(C.large(z, y)) - 0.03
        poutre(p, 'chene', (-r, y, z), (r, y, z), 0.15, 0.25, Y, noyer, 0.025, rng, 0.4, n=5)
        frise_libre(p, 2, 'rosettes', [[(q, y + 0.09, z + s * 0.079), (q, y - 0.09, z + s * 0.079)] for q in np.linspace(-r * s, r * s, 9)], (1.0, 0.80, 0.42), normale=(0, 0, s))
    porte_en_arc(p, rng, 'rouge', (0.72, 0.62, 0.60), 'chene', noyer, laiton, clair)
    for x in (-0.42, 0.24):
        verriere(p, x, 2.14, 0.50, 0.94, Z_POUPE - 0.042, 'chene', noyer, rng)
    colonne(p, (-0.92, PONT, Z_POUPE - 0.11), 1.50, 0.062, 'chene', noyer, or_, rng)
    escalier(p, rng, 'chene', miel, noyer, laiton, ('laine', ecarlate))
    membrures(p, rng, 'chene', np.asarray(miel) * 0.80, 0.12, 0.10)
    plat_bord(p, 'chene', C, 0.34, 0.17, noyer, rng, 0.035, 44, 0.35, 0.045)
    r_ = float(C.large(10.98, 4.80)) + 0.10
    poutre(p, 'chene', (-r_, 4.90, 11.0), (r_, 4.90, 11.0), 0.30, 0.17, Y, noyer, 0.045, rng, 0.35, n=2)
    for s in (-1, 1):
        for d in (-0.165, 0.165):                                                              # le plat-bord fileté de laiton
            tube(p, 'laiton', ligne(C, 1.0, -12.7, 10.85, 40, d, s, 0.105), 0.021, 5, tint=OR)
        poutre(p, 'chene', (0, 4.92, -13.05), (s * 1.42, 4.62, -11.85), 0.26, 0.22, Y, noyer, 0.045, rng, 0.4)
    # les rambardes : des balustres tournés, des poteaux à pomme de laiton
    def montant(q, at, h):
        poutre(q, 'chene', at - Y * 0.05, at + Y * (h + 0.09), 0.125, 0.125, Z, noyer, 0.026, rng, 0.35, n=1)
        sculpture_pomme(q, at + Y * (h + 0.085), 0.058)

    def main(q, a, z):
        poutre(q, 'chene', a, z, 0.14, 0.085, Y, noyer, 0.026, rng, 0.35, pas=0.9)
        tube(q, 'laiton', [np.asarray(a) + Y * 0.046, np.asarray(z) + Y * 0.046], 0.018, 5, tint=OR)
    rambardes(p, montant, lambda q, at, h: balustre(q, at, h, 0.058, 'chene', miel, rng, 7), main, pas=0.26)
    # le cygne : blanc, le bec et la couronne d'or, un fanal au bec
    tete, taille = np.array((0, 9.05, -13.52)), 21.0
    k = taille / 5.5
    place = poser_figure(b, 'b_cygne', 'lisse', tete, AVANT, Y, taille, (0.80, 0.78, 0.74), 7000, creux=0.50, grain=0.5, autre=(lambda q: (q[:, 0] > 0.0268) & (q[:, 1] > -0.02), 'dorure', (1.0, 0.94, 0.84)))
    for s in (-1, 1):
        rivet(b, place((0.0212, 0.0172, 0.0122 * s)), (s, 0.1, -0.2), 0.014 * k, 'lisse', (0.04, 0.035, 0.035), 0.7, 10)
    at, axe = place((0.0225, -0.0790, 0)), unit((0, 0.92, 0.39))
    tournage(b, 'laiton', np.array([(0.088, -0.034), (0.102, -0.032), (0.106, -0.014), (0.100, 0.0), (0.108, 0.016), (0.104, 0.034), (0.090, 0.036)]) * k, at, axe, 22, OR)
    m = vers(axe)
    for q in np.arange(8) * np.pi / 4:
        tournage(b, 'laiton', np.array([(0.014, 0.0), (0.011, 0.030), (0.016, 0.040), (0, 0.058)]) * k, at + np.array((np.sin(q) * 0.100, 0.030, np.cos(q) * 0.100)) * k @ m.T, axe, 7, OR)
        boule(b, 'lisse', at + np.array((np.sin(q + 0.39) * 0.108, 0.0, np.cos(q + 0.39) * 0.108)) * k @ m.T, 0.013 * k, (0.52, 0.05, 0.06), 8, 5)
    bec = place((0.0520, -0.0040, 0))
    chaine(b, bec, bec - Y * 0.42, 0.0, 0.115, 0.016, 'laiton', LAITON)
    b.merge(lanterne(2, 1.0, rng), bec - Y * 0.38, scale=3.0)
    tube(b, 'laiton', spline([(0, 8.10, 11.62), (0, 8.75, 11.70), (0, 9.35, 12.05), (0, 9.55, 12.62), (0, 9.36, 13.05), (0, 9.12, 13.08)], 18), (0.075, 0.058, 0.046, 0.036, 0.028), 8, tint=OR)
    boule(b, 'laiton', (0, 8.42, 11.65), 0.115, OR, 10, 6)
    b.merge(lanterne(2, 1.0, rng), (0, 9.12, 13.08), scale=3.6)                               # le grand fanal de poupe
    gouvernail(b, rng, 'chene', miel, laiton, ('chene', noyer), pomme_=lambda q, at: tournage(q, 'laiton', np.array([(0.018, -0.03), (0.024, -0.02), (0.020, 0.0), (0.034, 0.024), (0.026, 0.050), (0, 0.060)]) * 2.1, at, -Z, 10, OR))
    # les écus : la tour, les chevrons, la bande
    def tour_(o, f, c):
        chateau_peint(o, f, 0.5, 0.40, 0.235, 1, ('dorure', (1.0, 0.90, 0.74)), ('laine', marine), 0.014, 0.11, 0.005)

    def chevrons(o, f, c):
        for y in (0.13, -0.09):
            for s in (-1, 1):
                pave_peint(o, f, 0.5, 0.42, np.array(((0, y), (0, y + 0.105), (0.27, y - 0.135), (0.27, y - 0.240)))[:: s] * (s, 1), 'rouge', (0.72, 0.60, 0.58), 1, 0.012, 9)

    def fleurs(o, f, c):
        for x, y in ((-0.17, 0.19), (0.17, 0.19), (0.0, -0.15)):
            rond_peint(o, f, 0.5 + x / 0.8, 0.40 - y / 0.98, 0, 0.082, 'dorure', (1.0, 0.90, 0.74), 1, 30, 0.012, lobes=6, creux=-0.62)
            rond_peint(o, f, 0.5 + x / 0.8, 0.40 - y / 0.98, 0, 0.038, 'laine', (0.62, 0.09, 0.08), 1, 10, 0.017)
    motifs = ((('laine', marine), tour_), (creme, chevrons), ((0.62, 0.13, 0.115), fleurs))
    for s, i, at, n in places_des_ecus():
        champ, motif = motifs[(i + (s > 0)) % 3]
        ecu_(b, at + Y * 0.02, n, 0.80, 0.98, champ[1] if isinstance(champ[0], str) else champ, None, laiton, motif=motif)
    # le mât, le gréement, la hune crénelée, les fanions
    mature(b, rng, 'chene', (0.92, 0.82, 0.70), (0.92, 0.82, 0.70), 0.98, laiton, corde_=False)
    for s in (-1, 1):
        tournage(b, 'laiton', np.array([(0.030, -0.01), (0.040, 0.0), (0.030, 0.014), (0.046, 0.050), (0.038, 0.085), (0.012, 0.115), (0, 0.12)]) * 2.6, (s * 5.98, 13.25, -4.75), (s, -0.06, 0), 10, OR)
    haubans(b, rng, 0.98, ('chene', miel), laiton, etais=((0, 5.14, -12.62), (0, 6.42, 11.62)))
    anneau(b, 'laiton', (0, 5.09, -12.62), X, 0.09, 0.026, LAITON, 12, 5)
    hune(b, rng, miel, noyer, rouge_, creme, laiton)
    for q in ((0, 5.14, -12.62), (0, 6.42, 11.62)):
        guirlande(b, (0, 15.0, MAT), q, 10, rng, (ecarlate, lin, marine, (0.95, 0.80, 0.42)))
    emplanture(p, rng, 'chene', noyer, laiton)
    rateliers(p, rng, 'chene', noyer, 0.98)
    o = Bag()
    cloche(o, 0.0, 0.50, 0.34, 'laiton', OR, None, ('chene', noyer, 0.60), laiton)
    p.merge(o, (0, 3.52, MAT + 0.62), scale=0.62)                                             # la cloche du bord
    for s in (-1, 1):
        tube(p, 'laiton', spline([(s * 0.20, 3.20, MAT + 0.24), (s * 0.20, 3.34, MAT + 0.40), (s * 0.195, 3.53, MAT + 0.62)], 7), (0.026, 0.020), 6, tint=OR)
    # sur le pont : un grand tapis sous l'équipage, un banc derrière lui
    grand_tapis(p, (-1.35, 2.35), (-2.55, 4.45), PONT + 0.004, rng, (0.72, 0.15, 0.12), marine, (0.95, 0.74, 0.38))
    banquette(p, rng, -1.75, 4.65, 5, miel, noyer, (0.70, 0.12, 0.10), (None, (1.0, 0.80, 0.42)), dore)
    tonneaux(p, rng, miel, 'laiton', LAITON)
    caisses(p, rng, (0.92, 0.82, 0.70), laiton)
    glene(p, (-1.35, PONT, -4.95), 0.36, 5, 0.026, 0.98, rng)
    glene(p, (float(C.large(5.45, PONT)) - 0.48, PONT, 5.28), 0.27, 4, 0.024, 0.98, rng)
    glene(p, (0.9, PROUE, -9.7), 0.34, 5, 0.026, 0.98, rng)
    grappin(p, (0.10, PROUE + 0.17, -10.7), rng, 2.5, ('forge', FER), 150)
    corbeille = panier(0.24, 0.24, rng, contenu=('lisse', (0.16, 0.10, 0.07), 0.02))
    tas(corbeille, pomme(), (0, 0.19, 0), (0.18, 0.18), 0.062, rng, 2)
    p.merge(corbeille, (-1.9, PONT + 0.80, -6.2), 30)
    for x in (-1.05, LARGE_POUPE - 0.02):
        crosse_de_fanal(p, x, ('laiton', OR), 1.15, 2, rng, True)
    # la voile : onze lés de crème et d'écarlate, la tour dans son médaillon, l'ourlet festonné et ses glands
    def f(u, w):
        q = toile_au_vent(u, np.minimum(w, 1), 0.034)
        q[..., 1] -= 0.26 * np.abs(np.sin(np.pi * 11 * np.asarray(u))) ** 0.7 * np.clip((np.asarray(w) - 0.94) / 0.06, 0, 1)
        return q
    voile(v, f, 6, 20, [('laine', ecarlate) if i % 2 else lin for i in range(11)], ralingue=(0.040, 'corde', dore), coutures=(0.84, 0.66, 0.34))
    for s in (-1, 1):
        rond_peint(v, f, 0.50, 0.47, 0.0, 2.62, 'laine', marine, s, 72, 0.045, nr=9)
        rond_peint(v, f, 0.50, 0.47, 2.50, 2.70, 'dorure', or_[1], s, 72, 0.070)
        rond_peint(v, f, 0.50, 0.47, 2.80, 2.86, 'dorure', or_[1], s, 72, 0.055)
        chateau_peint(v, f, 0.50, 0.47, 1.68, s, ('dorure', (1.0, 0.90, 0.74)), ('laine', marine), 0.085, 0.45, 0.025)
    for i in range(12):
        gland_(v, f(np.array([i / 11]), np.array([1.0]))[0], -Y, 4.4, dore)
    laceries(v, f, rng, 0.98, 22, 0.020)
    garcettes(v, f, (0.115,), 22, 0.55, 0.014, 0.98, rng)
    # la flamme : écarlate, fendue, la tour d'or près du mât
    o = Bag()
    g = lambda u, w: np.stack([0.03 + 3.37 * np.asarray(u, float), 0.34 * (1 - 0.55 * np.asarray(u, float)) * (1 - 2 * np.asarray(w, float)), 0.10 * np.sin(np.asarray(u, float) * 7.5) * np.asarray(u, float) ** 0.6], -1)
    U, W = np.meshgrid(np.linspace(0, 1, 19), np.linspace(0, 1, 5), indexing='ij')
    fente = 1 - 0.30 * np.clip((U - 0.6) / 0.4, 0, 1) * (1 - np.abs(2 * W - 1))
    sheet(o, 'brocart', g(U * fente, W), (0.60, 0.10, 0.085))
    for s in (-1, 1):
        chateau_peint(o, g, 0.13, 0.5, 0.20, s, ('dorure', (1.0, 0.90, 0.74)), ('brocart', (0.60, 0.10, 0.085)), 0.012, 0.2, 0.006)
        for w in (0.04, 0.96):
            u = np.linspace(0, 0.98, 15)
            cord(o, g(u, np.full(15, w)), 0.014, 4, dore) if s > 0 else None
    fl.merge(o, (0, 0, 0), -90)
    e.salir(0.02, 0.0)


def hune(b, rng, bois, sombre, rouge_, creme, laiton):
    """La hune de la nef : une petite tour ronde, crénelée, ses douelles rouges et blanches."""
    n = 16
    for k in range(2):
        q = [np.clip(np.asarray(rouge_ if k == 0 else creme) * rng.uniform(0.94, 1.06), 0, 1) for _ in range(n)]
        o = Bag()
        tournage(o, 'rouge' if k == 0 else 'blanc', [(0.10, 14.50), (0.36, 14.50), (0.52, 14.62), (0.60, 14.68), (0.60, 15.14), (0.54, 15.14), (0.47, 14.70), (0.10, 14.70)][::-1], (0, 0, MAT), cotes=n, per=q, facettes=True)
        for mt, parts in o.mats.items():                                                         # une douelle sur deux
            for i, part in enumerate(parts):
                if i % 2 == k:
                    b.mats.setdefault(mt, []).append(part)
    for y in (14.70, 15.10):
        tournage(b, laiton[0], [(0.60, y - 0.030), (0.622, y - 0.025), (0.622, y + 0.025), (0.60, y + 0.030)], (0, 0, MAT), cotes=n, tint=OR)
    tournage(b, 'chene', [(0.52, 15.12), (0.66, 15.12), (0.68, 15.16), (0.68, 15.20), (0.52, 15.20)], (0, 0, MAT), cotes=n, tint=sombre)
    for i in range(8):
        a = i * 45 + 22.5
        d = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        block(b, 'chene', np.array((0, 15.30, MAT)) + d * 0.61, (0.24, 0.22, 0.09), tints(rng, bois, 0.05), turn(a), 0.018)
        if i % 2 == 0:
            poutre(b, 'chene', np.array((0, 14.02, MAT)) + d * 0.12, np.array((0, 14.52, MAT)) + d * 0.40, 0.075, 0.075, d, sombre, 0.016, rng, 0.4, n=1)


# --- 130.3 : la carcasse ------------------------------------------------------------------------------------------------------------------------------

def cote_dehors(b, z, s, haut, rng, r, tint, v0=0.30, creux=0.4, n=17):
    """Une côte de baleine contre le dehors du bordé : elle embrasse la coque, dépasse le bord et se referme au-dessus."""
    vv = np.linspace(v0, 1.0, 8)
    P = C.p(z, vv, 0.05 + r * 0.7)
    out = np.array((1.0, 0, 0))
    if haut > 0.3:
        P = np.vstack([P, [P[-1] + Y * haut * 0.40 + out * 0.05, P[-1] + Y * haut * 0.75 - out * creux * 0.35, P[-1] + Y * haut - out * creux]])
        q, ray = spline(P * (s, 1, 1), n), (r * 0.55, r * 0.95, r * 1.08, r * 1.05, r, r * 0.78, r * 0.22)
    else:                                                                                    # coupée devant l'équipage : sa tête, renflée et ronde
        q = np.vstack([spline(P * (s, 1, 1), n - 5), [(P[-1] + Y * haut * h + out * d) * (s, 1, 1) for h, d in ((0.45, 0.010), (0.75, 0.016), (0.95, 0.010), (1.08, -0.004), (1.13, -0.012))]])
        ray = np.concatenate([np.interp(np.linspace(0, 1, n - 5), (0, 0.2, 0.45, 0.8, 1.0), (0.55, 0.95, 1.08, 1.0, 0.90)), (0.92, 1.12, 1.16, 0.86, 0.10)]) * r
    q[:, 2] += rng.uniform(-0.05, 0.05) * np.linspace(0, 1, n) ** 2
    tube(b, 'os', q, ray, 8, tint=tints(rng, tint, 0.06), rng=rng, flat=0.74, up=unit(np.stack([np.full(n, s * 1.0), 0 * q[:, 1], 0 * q[:, 1]], 1)))


def rondache(b, at, normale, r, rng, champ, embleme, tint, bord, haut=Y):
    """Un bouclier rond de planches flottées, sans umbo : un emblème peint, le bord cousu d'une grosse corde."""
    m = face(normale, haut)
    o = Bag()
    dome = lambda x, y: 0.055 * (1 - (x * x + y * y) / (r * r))
    a = np.linspace(0, 2 * np.pi, 25)
    for k in range(5):                                                                       # cinq planches debout
        x0, x1 = (np.array((k, k + 1)) / 2.5 - 1) * r
        x = np.linspace(x0 + 0.004, x1 - 0.004, 3)
        y = np.sqrt(np.maximum(r * r - x * x, 0))
        P = np.stack([np.stack([x, y * q, dome(x, y * q)], 1) for q in np.linspace(1, -1, 6)], 1)
        c = tints(rng, champ, 0.07)
        grid(o, 'bois', P, np.stack([P[..., 1] / 2.0, P[..., 0] / 0.6 + rng.random()], -1), np.clip(np.broadcast_to(c * 1.15, P.shape), 0, 1), np.broadcast_to(Z, P.shape))
        D = P[:, ::5] * (1, 1, 0) - Z * 0.03
        grid(o, 'bois', D, D[..., :2] / 0.6, np.broadcast_to(teinte(champ) * 0.5, D.shape), np.broadcast_to(-Z, D.shape), True)
    g = np.linspace(-1, 1, 9) * r * 0.80
    G, H = np.meshgrid(g, -g, indexing='ij')
    signe_net(o, 3, embleme, np.stack([G, H, dome(G, H) + 0.014], -1), tint, 0.98)
    cord(o, np.stack([np.sin(a) * r, np.cos(a) * r, 0 * a + 0.005], 1), 0.036, 6, bord)
    return b.merge(o, at, matrix=m)


def os_long(b, a, z, r, tint, rng, cotes=8):
    """Un os long, ses deux têtes renflées."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    L_ = np.linalg.norm(z - a)
    p = np.array([(0.0, 0.0), (1.25, 0.02), (1.55, 0.07), (1.05, 0.15), (0.72, 0.28), (0.66, 0.5), (0.72, 0.72), (1.02, 0.86), (1.50, 0.94), (1.2, 0.985), (0.0, 1.0)]) * (r, L_)
    return tournage(b, 'os', p, a, z - a, cotes, tints(rng, tint, 0.06))


def hublot(b, x, y, r, z, rng, verre=(0.34, 0.86, 0.76)):
    """Un jour rond dans la cloison : un culot de verre vert, son bourrelet de corde."""
    a = np.linspace(0, 2 * np.pi, 13)
    v = np.vstack([np.stack([x + np.cos(a[:-1]) * r, y + np.sin(a[:-1]) * r, 0 * a[:-1] + z], 1), [(x, y, z - 0.03)]])
    b.add('vitrail', v, [((i + 1) % 12, i, 12) for i in range(12)], v[:, :2] / 0.8, np.vstack([np.broadcast_to(teinte(verre) * 0.7, (12, 3)), [np.clip(teinte(verre) * 1.2, 0, 1)]]), np.broadcast_to(-Z, v.shape))
    for k, w in ((1.06, 0.034), (1.30, 0.028)):
        cord(b, np.stack([x + np.cos(a) * r * k, y + np.sin(a) * r * k, 0 * a + z - 0.02], 1), w, 5, 0.70)


def porte_de_machoire(b, rng, bois, ivoire):
    """La porte de la cabine : des planches de grève sous l'arc que font deux mâchoires de baleine."""
    z = Z_POUPE - 0.045
    for k, c in enumerate(((0.62, 0.66, 0.68), bois, (0.62, 0.66, 0.68), bois)):
        planche(b, 'bleu' if k % 2 == 0 else 'bois', (1.01 + 0.88 * (k + 0.5) / 4, PONT + 0.02, z), (1.01 + 0.88 * (k + 0.5) / 4, 3.10 - 0.05 * (k % 2), z), 0.212, 0.06, -Z, tints(rng, c, 0.08), 0.012, rng, n=1)
    for y in (2.02, 2.72):
        planche(b, 'bois', (1.86, y, z - 0.030), (1.04, y + rng.uniform(-0.03, 0.03), z - 0.030), 0.13, 0.035, -Z, tints(rng, (0.52, 0.50, 0.47), 0.08), 0.010, rng, n=1)
        for x in (1.12, 1.45, 1.78):
            piqures(b, 'corde', [(x - 0.03, y - 0.05, z - 0.066), (x + 0.03, y - 0.05, z - 0.066)], [(x - 0.03, y + 0.05, z - 0.066), (x + 0.03, y + 0.05, z - 0.066)], -Z, 0.022, 0.014, 0.66)
    hublot(b, 1.45, 2.38, 0.13, z - 0.035, rng)
    for s in (-1, 1):
        p = spline([(1.45 + s * 0.62, PONT - 0.02, z - 0.07), (1.45 + s * 0.66, 2.35, z - 0.09), (1.45 + s * 0.52, 2.95, z - 0.10), (1.45 + s * 0.20, 3.30, z - 0.11), (1.45 - s * 0.06, 3.40, z - 0.12)], 14)
        tube(b, 'os', p, (0.105, 0.088, 0.078, 0.062, 0.040), 8, tint=tints(rng, ivoire, 0.05), rng=rng)
        for q in np.linspace(0.18, 0.80, 7):                                                 # les dents y sont encore
            i = q * 13
            at = p[int(i)] + (p[min(int(i) + 1, 13)] - p[int(i)]) * (i % 1)
            d = unit(np.array((1.45, 2.40, at[2])) - at)
            tube(b, 'os', [at + d * 0.05, at + d * 0.12, at + d * 0.165], (0.030, 0.022, 0.004), 5, tint=(0.88, 0.85, 0.77))
    ligature(b, (1.45, 3.375, z - 0.115), X, 0.085, 0.20, 0.018, 0.66)
    anneau(b, 'os', (1.13, 2.38, z - 0.055), Z, 0.048, 0.013, ivoire, 12, 5)


def ombre_de_poisson(u, w):
    """La demi-hauteur de la flamme en poisson : gueule ouverte contre le mât, corps, queue fourchue."""
    h = np.interp(u, (0.0, 0.05, 0.22, 0.45, 0.70, 0.80, 0.90, 1.0), (0.17, 0.22, 0.34, 0.30, 0.13, 0.08, 0.20, 0.34))
    return h * (1 - 2 * w)


def carcasse(e):
    b, p, v, fl, rng = e.partie('navire_coque'), e.partie('navire_pont'), e.partie('navire_voile'), e.partie('navire_flamme'), e.rng
    e.quille, e.finesse = -1.75, 260
    gris, sale, ivoire = (0.74, 0.74, 0.73), (0.50, 0.50, 0.50), (0.78, 0.74, 0.65)
    fer, corde = ('forge', (0.42, 0.40, 0.39)), 0.66
    gre = ('bois', gris, 5)
    peint = lambda *l: [gre] + list(l)
    bleu_, brun = ('bleu', (0.62, 0.66, 0.68), 2), ('bois', (0.55, 0.52, 0.48), 1)
    bordage(b, rng, 'bois', [gris] * 16, [[gre]] * 6 + [peint(brun)] * 3 + [peint(bleu_, brun)] * 2 + [peint(('blanc', (0.74, 0.73, 0.69), 2))] + [peint(('bois', (0.56, 0.53, 0.49), 2))] * 2 + [[('bleu', (0.60, 0.64, 0.66), 3), ('bois', gris, 1)]] * 2,
            None, (0.66, 0.65, 0.63), 3.4, 0.13, 0.12)
    coutures_bord(b, C, BORDS, rng, -12.4, 10.6, 0.34, corde, 0.048, 7, 0.060, 0.105, 0.045, 1.1)
    path, dos = quille(b, 'bois', C, [(0, -12.55), (1, -12.92), (3, -13.15), (4.3, -13.33, 1.1, 1.05), (5.05, -13.42, 1.35, 1.15)], [(0.3, 10.98), (1.5, 11.10), (3.0, 11.20), (4.3, 11.32, 1.05, 1.05), (5.1, 11.42, 1.2, 1.0)],
                       0.38, 0.52, sale, rng, (10.2, -12.0), 60, 20, 0.12, 0.05, 0.8)
    fermeture(b, rng, 'bois', (0.62, 0.61, 0.59), sale, (0.66, 0.65, 0.63))
    for s in (-1, 1):                                                                        # un gros cordage pour préceinte
        zz = np.linspace(-12.98, 10.98, 60)
        fin = np.clip(np.minimum(zz + 13, 11.5 - zz) / 1.1, 0.35, 1.0)
        cord(b, C.p(zz, 0.815, 0.115 * fin) * (s, 1, 1), 0.088, 8, 0.70)
        frise_bord(b, C, 3, 'vagues', -12.0, 10.7, 0.715, 0.790, s, (0.60, 0.78, 0.82), 60, 0.070)
    # les côtes de la baleine : hautes à tribord et aux deux bouts, basses devant l'équipage
    for k in range(-3, 13):
        z = -5.875 + 1.45 * (k - 1)
        if not -12.2 < z < 10.4:
            continue
        for s in (-1, 1):
            haut = float(np.interp(z, (-12.2, -9, -5.4, -1.8, 2, 6, 8.5, 10.4), (0.9, 1.45, 1.0, 1.35, 1.65, 1.5, 1.35, 0.95)))
            if (s < 0 and -4.2 < z < 6.2) or -5.4 < z < -2.4:
                haut = 0.20
            cote_dehors(b, z, s, haut, rng, 0.118 if abs(z) < 8 else 0.10, ivoire, 0.34 if abs(z) < 8 else 0.45, 0.62 if haut > 0.3 else 0.0)
            q, i = C.p(z, 1.0) * (s, 1, 1), X * s                                              # amarrée au plat-bord
            tour_de_corde(p, [q - i * 0.20 + (0, -0.06, -0.12), q + i * 0.24 + (0, -0.06, -0.12), q + i * 0.24 + (0, 0.10, 0.12), q - i * 0.20 + (0, 0.13, 0.12)], 0.034, 2, corde, n=14, cotes=5)
    # les ponts, la cloison, l'escalier
    ponts(p, rng, 'bois', (0.78, 0.76, 0.72), sale, ('chene', (0.40, 0.36, 0.33), 0.020), (0.12, 0.11, 0.10), 0.29, 0.13)
    cloison_bois(p, rng, 'bois', (0.64, 0.63, 0.61), Z_POUPE, PONT, POUPE - 0.05, -1, 0.31, ((1.01, 1.89, 3.02),), 0.14)
    cloison_bois(p, rng, 'bois', (0.64, 0.63, 0.61), Z_PROUE, PONT, PROUE - 0.05, 1, 0.31, (), 0.14)
    for z, y, s in ((Z_POUPE - 0.09, POUPE - 0.11, -1), (Z_PROUE + 0.09, PROUE - 0.11, 1)):
        r = float(C.large(z, y)) - 0.03
        poutre(p, 'bois', (-r, y, z), (r, y, z), 0.15, 0.24, Y, sale, 0.03, rng, 0.8, n=5)
        frise_libre(p, 3, 'coquilles', [[(q, y + 0.09, z + s * 0.079), (q, y - 0.09, z + s * 0.079)] for q in np.linspace(-r * s, r * s, 9)], (0.80, 0.80, 0.74), normale=(0, 0, s))
    porte_de_machoire(p, rng, (0.60, 0.58, 0.55), ivoire)
    for x in (-0.50, 0.22):
        hublot(p, x, 2.56, 0.19, Z_POUPE - 0.045, rng)
    escalier(p, rng, 'bois', (0.78, 0.76, 0.72), sale)
    plat_bord(p, 'bois', C, 0.33, 0.16, (0.66, 0.65, 0.63), rng, 0.035, 44, 0.8, 0.045)
    r_ = float(C.large(10.98, 4.80)) + 0.10
    poutre(p, 'bois', (-r_, 4.90, 11.0), (r_, 4.90, 11.0), 0.30, 0.16, Y, (0.66, 0.65, 0.63), 0.045, rng, 0.8, n=2)
    for s in (-1, 1):
        poutre(p, 'bois', (0, 4.92, -13.05), (s * 1.42, 4.62, -11.85), 0.26, 0.22, Y, sale, 0.045, rng, 0.8)
    # les rambardes : des os longs, une main courante de bois flotté, un filet tendu
    def montant(q, at, h):
        os_long(q, at - Y * 0.02, at + Y * (h + 0.12), 0.066, ivoire, rng)

    def main(q, a, z):
        d = unit(z - a)
        tube(q, 'bois', [a - d * 0.10, a, (a + z) / 2 + Y * rng.uniform(-0.02, 0.02), z, z + d * 0.10], (0.050, 0.060, 0.064, 0.058, 0.046), 8, tint=tints(rng, (0.70, 0.68, 0.65), 0.08), rng=rng)
        for g in (a, z):
            ligature(q, g, d, 0.062, 0.12, 0.016, corde)
    rambardes(p, montant, lambda q, at, h: tube(q, 'os', [at, at + Y * h * 0.5 + rng.uniform(-0.012, 0.012, 3), at + Y * h], (0.030, 0.021, 0.027), 6, tint=tints(rng, ivoire, 0.08)), main, pas=0.33)
    # l'étrave : des vertèbres, puis le crâne de la bête, une boule de verre dans la gueule
    cou = spline([(0, 4.70, -13.36), (0, 5.60, -13.50), (0, 6.50, -13.50), (0, 7.40, -13.50), (0, 8.42, -13.86)], 120)
    lc, dc, bas = lengths(cou), unit(np.gradient(cou, axis=0)), 0.20
    for k in (13.6, 12.9, 12.2, 11.5, 10.8, 10.0, 9.2):                                       # l'une sur l'autre, jusque sous la nuque
        i = int(np.argmin(np.abs(lc - bas - 0.0235 * k)))
        poser_figure(b, 'cervicale', 'os', cou[i], dc[i], np.cross(dc[i], X) * -1, k, tints(rng, ivoire, 0.05), 620, creux=0.35, grain=0.5)
        bas += 0.0465 * k
    tour_de_corde(b, [(-0.34, 5.18, -13.80), (0.34, 5.18, -13.80), (0.34, 5.10, -13.02), (-0.34, 5.10, -13.02)], 0.050, 5, corde, n=30)
    gueule = crane_marin(b, (0, 8.22, -14.72), (0, -0.10, -1), Y, 21.0, (0.77, 0.74, 0.67), 24, 4600, 2400)
    b.merge(lanterne(3, 1.0, rng), gueule(0.50, 0.62), scale=3.4)
    # l'étambot : une queue de baleine taillée dans le bois flotté, deux boules de verre à ses pointes
    queue_ = poser_figure(b, 'b_queue', 'blanc', (0, 4.85, 11.55), (0, 0.22, -1), (0, 1, 0.22), 28.0, None, 3000, creux=0.40, grain=0.3, nuance=robe)
    a = np.linspace(0, 2 * np.pi, 21)
    for k in range(4):                                                                       # la liure qui la tient à l'étambot
        cord(b, np.array([queue_((0.0236 * np.cos(q), 0.0085 + 0.0036 * k + 0.0008 * np.sin(q + k), 0.0162 * np.sin(q))) for q in a]), 0.048, 5, corde)
    balanes(b, [queue_((x, y, z)) for x, y, z in ((0.018, 0.026, 0.006), (-0.0185, 0.034, 0.003), (-0.0165, 0.040, 0.0065), (0.0165, 0.038, -0.005), (-0.0165, 0.047, -0.002), (0.0, 0.031, 0.0130), (0.004, 0.039, 0.0115), (-0.004, 0.035, -0.0122))],
            [queue_(n) - queue_((0, 0, 0)) for n in ((1, 0, 0.3), (-1, 0, 0), (-1, 0, 0.5), (1, 0, -0.3), (-1, 0.2, -0.2), (0, 0, 1), (0.2, 0, 1), (0, 0, -1))], rng, 0.075)
    for s in (-1, 1):                                                                        # une boule de verre à chaque pointe, sa corde passée autour de la nageoire
        c, d = queue_((0.0125, 0.1055, 0.077 * s)), unit(queue_((0.0145, 0.1025, 0.084 * s)) - queue_((0.0105, 0.1080, 0.070 * s)))
        n = unit(queue_((1, 0, 0)) - queue_((0, 0, 0)))
        a = np.linspace(0, 2 * np.pi, 13)
        t = unit(np.cross(d, n))
        for w in (-0.03, 0.03):
            cord(b, c + d * w + n * np.cos(a)[:, None] * 0.085 + t * np.sin(a)[:, None] * 0.185, 0.024, 5, corde)
        bas = c - Y * 0.17
        cord(b, [bas, bas - Y * 0.45], 0.024, 5, corde)
        flotteur(b, bas - Y * 0.68, 0.24, rng)
    croc = spline([(0.0, 4.70, 10.86), (0.0, 6.30, 10.72), (0.0, 7.45, 10.20), (0.0, 7.80, 9.55), (0.0, 7.62, 9.12)], 16)
    tube(b, 'os', croc, (0.135, 0.125, 0.100, 0.072, 0.040), 9, tint=ivoire, rng=rng)
    cord(b, [croc[-1] + Y * 0.02, croc[-1] - Y * 0.18], 0.022, 5, corde)
    b.merge(lanterne(3, 1.0, rng), croc[-1] - Y * 0.16, scale=2.9)
    omoplate = np.array([(-0.03, 2.55), (0.16, 2.55), (0.18, 1.90), (0.26, 1.20), (0.46, 0.30), (0.76, -0.45), (0.92, -0.95), (0.80, -1.28), (0.46, -1.40), (0.10, -1.36), (-0.02, -1.20), (-0.02, 0.4)])[::-1]
    gouvernail(b, rng, 'os', ivoire, ('basane', (0.34, 0.27, 0.22)), ('bois', (0.74, 0.72, 0.68)), omoplate, lambda q, at: ligature(q, at + Z * 0.20, Z, 0.045, 0.36, 0.018, corde))
    for s in (-1, 1):                                                                       # l'épine de l'omoplate
        tube(b, 'os', [(s * 0.075, 2.10, 11.72), (s * 0.105, 0.90, 11.80), (s * 0.115, -0.20, 11.98), (s * 0.075, -0.95, 12.16)], (0.05, 0.06, 0.05, 0.012), 6, tint=ivoire)
    # les boucliers : des carapaces, et des rondaches à la baleine
    for s, k, at, n in places_des_ecus():
        n = unit(n + Y * rng.uniform(-0.03, 0.06))
        if (k + (s > 0)) % 2 == 0:
            carapace(b, at - n * 0.03 - Y * 0.015, n, 0.47, rng, turn(0, 0, rng.uniform(-9, 9)) @ Y, tints(rng, (0.50, 0.41, 0.27), 0.10))
        else:
            q = (k + (s > 0)) // 2 % 2
            rondache(b, at - n * 0.02, n, 0.48, rng, ((0.30, 0.42, 0.46), (0.72, 0.68, 0.60))[q], ('baleine', 'poissons')[q], ((0.92, 0.90, 0.82), (0.20, 0.33, 0.38))[q], corde)
    for s, z0, z1 in ((-1, 6.4, 8.7), (1, -10.6, -7.9), (-1, -11.3, -9.1), (1, 6.4, 8.7)):          # des filets pendus, leurs boules de verre
        zz = np.linspace(z0, z1, 11) if s < 0 else np.linspace(z1, z0, 11)
        rang = [C.p(zz, 0.96, -0.24), C.p(zz, 1.0, -0.10) + (0, 0.17, 0), C.p(zz, 0.99, 0.25), C.p(zz, 0.88, 0.20), C.p(zz, 0.74, 0.22) - np.stack([0 * zz, 0.22 * np.sin(np.linspace(0, np.pi, 11)), 0 * zz], 1)]
        P = np.stack(rang, 1) * (s, 1, 1)
        filet_jete(b, P, (0.40, 0.50, 0.48), corde, (), rng, (False, True, True, True), 0.026)
        for i, r in ((1, 0.21), (4, 0.26), (7, 0.23), (9, 0.18)):
            flotteur(b, P[i, -1] + (s * r * 0.55, -r * 0.4, 0), r, rng)
    # le mât, le gréement, la corbeille de vigie
    mature(b, rng, 'bois', (0.70, 0.68, 0.65), (0.64, 0.62, 0.59), corde, fer)
    haubans(b, rng, corde, ('os', (0.66, 0.62, 0.55)), fer, etais=((0, 5.35, -12.86), (0, 5.42, 11.20)))
    corbeille_de_vigie(b, rng, ivoire, corde)
    vertebre(p, (0, PONT, MAT), 0.66, 0.46, 0.34, rng, ivoire, ((78, 0.70), (-78, 0.70), (180, 0.90)), 0.26)     # le mât passe dans une vertèbre de la bête
    rateliers(p, rng, 'bois', sale, corde)
    tournage(p, 'os', [(0.35, 2.62), (0.58, 2.60), (0.62, 2.66), (0.58, 2.73), (0.35, 2.71)], (0, 0, MAT), cotes=16, tint=np.asarray(ivoire) * 0.95)
    for q in (-150, -112, -40, 40, 130):                                                # les harpons, debout autour du mât
        d = np.array((math.sin(math.radians(q)), 0, math.cos(math.radians(q))))
        harpon(p, np.array((0, PONT + 0.02, MAT)) + d * 0.86, np.array((0, rng.uniform(3.4, 3.6), MAT)) + d * 0.47, rng, np.cross(d, Y), tints(rng, (0.70, 0.66, 0.60), 0.1), 0.46, corde=False)
    # sur le pont : tonneaux, caisses, nasses, paniers de poissons, sièges de vertèbre
    tonneaux(p, rng, (0.66, 0.64, 0.61), 'corde', 0.66)
    for x, y, z, half, yaw in ((1.5, PONT, -5.9, 0.42, 12), (1.6, PONT + 0.865, -5.85, 0.29, 32), (-1.9, PONT, -6.2, 0.38, -14), (-1.2, PROUE, -9.6, 0.32, 23)):
        caisse_(p, (x, y, z), half * 2, half * 2, half * 2, rng, (0.72, 0.70, 0.67), yaw, 'bois')
    for z, r in ((-1.20, 0.22), (0.45, 0.24), (2.10, 0.225), (3.75, 0.215)):
        q = rng.uniform(-14, 14)
        vertebre(p, (float(C.large(z, PONT)) - 0.52, PONT, z), r, r * 1.55, 0.0, rng, ivoire, ((q, 0.85), (180 + q, 0.85), (90 + q, 1.0)))
    for z, r in ((-0.35, 0.20), (1.30, 0.17), (1.62, 0.13), (2.95, 0.21), (4.55, 0.16)):
        flotteur(p, (float(C.large(z, PONT)) - 0.36, PONT + r * 1.03, z), r, rng)
    nasse(p, (2.86, PONT, 5.05), 0.85, 0.27, rng, 70)
    p.merge(panier(0.26, 0.26, rng, contenu=('lisse', (0.42, 0.48, 0.52), 0.03), anse=False), (-2.15, PONT, -5.35), 20)
    for x, z, y in ((-2.12, -5.40, 0.27), (-2.20, -5.30, 0.30)):
        poisson(p, (x, PONT + y - 0.02, z), (1, 0.12, 0.8), Y, 0.46, (0.42, 0.50, 0.56), (0.82, 0.82, 0.78), rng)
    glene(p, (-1.35, PONT, -4.95), 0.36, 5, 0.030, corde, rng)
    glene(p, (0.9, PROUE, -9.7), 0.34, 5, 0.030, corde, rng)
    grappin(p, (0.10, PROUE + 0.17, -10.7), rng, 2.5, fer, 150)
    for x, z, r in ((-0.55, -11.2, 0.24), (-0.95, -10.9, 0.19), (0.65, -11.5, 0.21)):
        flotteur(p, (x, PROUE + r * 1.03, z), r, rng)
    for x in (-1.05, LARGE_POUPE - 0.02):                                                    # les deux fanaux : des boules de verre au bout d'une côte
        y = 5.21 + 0.205 * 1.97 * 1.25
        q = spline([(x, POUPE + 0.30, 6.55), (x, 4.9, 6.64), (x, y - 0.05, 6.58), (x, y + 0.24, 6.36), (x, y + 0.12, 6.16)], 14)
        tube(p, 'os', q, (0.066, 0.060, 0.052, 0.042, 0.018), 8, tint=ivoire, rng=rng)
        ligature(p, (x, 4.26, 6.62), Y, 0.064, 0.16, 0.018, corde)
        p.merge(lanterne(3, 1.0, rng), q[-1] + (0, -0.02, 0), scale=1.97 * 1.25)
    # la voile : des morceaux couleur de sable et de houle, tendus sur des lattes d'os, la baleine au milieu
    rangs = 6

    def f(u, w):
        u, w = np.asarray(u, float), np.asarray(w, float)
        q = toile_au_vent(u, np.minimum(w, 1), 0.022)
        k = np.abs(np.sin(np.pi * rangs * np.clip(w, 0, 1))) ** 0.8
        q[..., 0] *= 1 - 0.050 * k * np.clip((np.abs(u - 0.5) - 0.30) / 0.2, 0, 1)
        q[..., 2] -= 0.090 * k * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5
        return q
    sable, houle, algue = (0.74, 0.68, 0.58), (0.30, 0.42, 0.45), (0.46, 0.52, 0.48)
    clair_, h2 = np.asarray(sable) * 0.92, np.asarray(houle) * 0.88
    plan = [[('toile', sable), ('toile', clair_), ('toile', sable), ('toile', clair_)], [('laine', houle), ('laine', h2), ('laine', houle), ('laine', houle)], [('laine', h2), ('laine', houle), ('laine', houle), ('laine', h2)],
            [('laine', houle), ('laine', houle), ('laine', h2), ('laine', houle)], [('toile', clair_), ('toile', sable), ('toile', sable), ('toile', algue)], [('toile', algue), ('toile', clair_), ('toile', algue), ('toile', sable)]]
    for k, l in enumerate(plan):
        voile(v, lambda u, w, k=k: f(u, (k + w) / rangs), 10, 4, l, ralingue=None, coutures=(0.24, 0.22, 0.20))
    t = np.linspace(0, 1, 37)
    for edge in (f(0 * t, t), f(0 * t + 1, t), f(t, 0 * t), f(t, 0 * t + 1)):
        cord(v, edge, 0.042, 5, 0.62)
    for k in range(1, rangs):
        q = f(np.linspace(-0.012, 1.012, 25), np.full(25, k / rangs))
        tube(v, 'os', q, (0.040, 0.062, 0.070, 0.062, 0.040), 8, tint=tints(rng, ivoire, 0.05), rng=rng, flat=0.8)
        for g in np.linspace(0.04, 0.96, 13):
            c = f(np.array([g]), np.array([k / rangs]))[0]
            a = np.linspace(0, 2 * np.pi, 8)
            cord(v, np.stack([c[0] + 0.04 * np.sin(a / 2), c[1] + 0.088 * np.cos(a), c[2] + 0.088 * np.sin(a)], 1), 0.021, 4, 0.62)
    W_, H_ = mesures(f, 0.5, 0.45)
    for s in (-1, 1):
        signe_net(v, 3, 'baleine', sur_voile(f, 0.5 - 2.75 / W_, 0.5 + 2.75 / W_, 0.445 - 2.75 / H_, 0.445 + 2.75 / H_, 24, 0.050, s), (0.90, 0.88, 0.80), 0.98)
    laceries(v, f, rng, 0.62, 22, 0.024)
    # la flamme : un poisson que le vent gonfle
    q = flamme(fl, 'laine', (0.62, 0.66, 0.62), ombre_de_poisson, 0.11, 25, 7)
    n = unit(np.cross(np.gradient(q, axis=0), np.gradient(q, axis=1)))
    for s in (-1, 1):
        for i, j in ((6, 0), (10, 0), (14, 0)):                                              # ses rayures, peintes des deux côtés
            sheet(fl, 'laine', q[i:i + 3] + n[i:i + 3] * 0.007 * s, (0.26, 0.40, 0.46))
        boule(fl, 'lisse', q[2, 2] + n[2, 2] * 0.006 * s, 0.050, (0.92, 0.90, 0.82), 9, 4, 0.25, n[2, 2] * s)
        boule(fl, 'lisse', q[2, 2] + n[2, 2] * 0.014 * s, 0.024, (0.05, 0.05, 0.05), 7, 4, 0.4, n[2, 2] * s)
    e.salir(0.02, 0.0)


def corbeille_de_vigie(b, rng, ivoire, corde):
    """Le poste de vigie : une grande corbeille d'osier pendue dans des os."""
    prof = np.array([(0.10, 14.50), (0.42, 14.50), (0.50, 14.58), (0.62, 14.90), (0.66, 15.22), (0.62, 15.22), (0.58, 14.92), (0.45, 14.64), (0.10, 14.62)])
    tournage(b, 'osier', prof[::-1], (0, 0, MAT), cotes=18, tint=(0.80, 0.72, 0.60))
    a = np.linspace(0, 2 * np.pi, 19)
    for y, r, w in ((15.23, 0.645, 0.048), (14.90, 0.63, 0.030), (14.57, 0.50, 0.034)):
        cord(b, np.stack([np.sin(a) * r, 0 * a + y, np.cos(a) * r + MAT], 1), w, 6, corde)
    for q in range(6):
        t = q * np.pi / 3 + 0.3
        d = np.array((np.sin(t), 0, np.cos(t)))
        o = np.array((0, 0, MAT))
        tube(b, 'os', spline([o + d * 0.14 + Y * 13.95, o + d * 0.42 + Y * 14.38, o + d * 0.66 + Y * 14.82, o + d * 0.72 + Y * 15.30, o + d * 0.66 + Y * 15.52], 10), (0.045, 0.050, 0.046, 0.036, 0.010), 6, tint=tints(rng, ivoire, 0.06))


CHOIX = {'numero': 130, 'element': 'Le grand navire de la salle d\'attente', 'choix': {
    1: {'titre': 'Le drakkar noir', 'texte': "chêne goudronné et ferré, dragon de proue, queue hérissée, dix-huit boucliers, voile rapiécée au corbeau pâle", 'fait': drakkar},
    2: {'titre': 'La nef au cygne', 'texte': "cygne blanc aux ailes levées, plumes au bout doré, bordé peint, galerie sculptée, écus, vitraux, tapis et bancs de coussins, voile au château", 'fait': nef_au_cygne},
    3: {'titre': 'La carcasse', 'texte': "bois flotté cousu entre les côtes d'une baleine, crâne de bête de mer, queue taillée, carapaces, filets, verre et harpons, voile à lattes d'os", 'fait': carcasse},
}}

VUES = {'jeu': dict(ile='voyage', joueurs=5),
        'aujourdhui': (560, [dict(decor='navire_jeu', cap=235, plongee=9, marge=1.02, ouvre={'navire_flamme': [0, 15.9, -4.4, 0, 170, 0]}, large=1.0), dict(ile='voyage', joueurs=5, large=1.30), dict(ile='voyage', joueurs=5, arrivee=1, large=1.15)]),
        'rangs': [(820, [dict(cap=235, plongee=9, marge=1.02, ouvre={'navire_flamme': [0, 15.9, -4.4, 0, 170, 0]}, large=1.0), dict(ile='voyage', joueurs=5, large=1.30)]),
                  (560, [dict(ile='voyage', joueurs=5, arrivee=1, large=1.15), dict(ile='voyage', joueurs=5, oeil=(-2.6, 3.6, -6.4), vise=(1.2, 2.7, 2.5), champ=58, large=1.15)]),
                  (560, [dict(cap=222, plongee=4, look=(0, 6.3, -11.6), half=3.6, sans=('navire_flamme',), large=1.0), dict(cap=205, plongee=14, look=(0.2, 3.4, 5.6), half=2.4, sans=('navire_voile',), large=1.2),
                         dict(cap=318, plongee=8, look=(0, 4.8, 9.6), half=4.3, sans=('navire_flamme',), large=1.0)])]}


if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
