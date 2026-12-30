"""99. Le feu de camp et la tente (home_mesh.gd, « campfire » et « _tent » ; building_plan.gd, TENT_STEPS).
Tente de 3,0 x 2,2 m, son faîte dans la longueur à 1,95 m, pleine pour qui la heurte (trois marches : 0,9 ; 1,35 ; 1,8 m) ; feu de 1,1 x 0,45 m.
Piquets, cordes, têtes de poteaux et trépied dépassent : du décor. Trois parties : « tente », « feu », « camp » (sièges et petites choses, à poser ou non).
python e99_camp.py <dossier> [choix] [brouillon]"""
import sys

from interieur import *  # noqa: F401,F403
from e92_lanternes import bois_a_bruler, braises, feu  # noqa: E402
from e96_atre import CUIVRE, chaudron  # noqa: E402
from e104_taverne import os_courbe  # noqa: E402
from e87_bois import billot as billot_de_bois  # noqa: E402

OU_T, OU_F = np.array((-1.25, 0, -0.75)), np.array((1.55, 0, 1.00))


def monter(e, tente, foyer_, camp, cap, sol=(0.62, 0.55, 0.47)):
    t, f = Bag(), Bag()
    tente(t)
    foyer_(f)
    camp(e.partie('camp'))
    e.partie('tente').merge(t, OU_T, cap)
    e.partie('feu').merge(f, OU_F)
    terre_battue(e.partie('terre'), 0.05, 0.25, 3.5, 2.6, e.rng, sol)
    e.arret['places'] = {'tente': [*map(float, OU_T), float(cap)], 'feu': [float(k) for k in OU_F]}


def terre_battue(b, cx, cz, rx, rz, rng, tint, haut=0.034, mat='terre'):
    """Le sol foulé d'un camp, ses bords perdus dans l'herbe. haut : son épaisseur (sous 2 cm, il ne fait pas d'ombre autour de lui)."""
    a, q = np.linspace(0, 2 * math.pi, 61), np.linspace(0, 1, 9)
    bord = 1 + 0.10 * np.sin(3 * a + 1.0) + 0.07 * np.sin(5 * a + 2.2) + 0.04 * np.sin(9 * a)
    A, Q = np.meshgrid(a, q, indexing='ij')
    R = Q * bord[:, None]
    bosse = 0.29 * haut * np.sin(A * 4 + Q * 9) * Q * (1 - Q)
    P = np.stack([cx + np.sin(A) * R * rx, haut + bosse - 2.35 * haut * np.clip(Q - 0.80, 0, 1) / 0.20, cz + np.cos(A) * R * rz], -1)
    C = np.asarray(tint, float) * (1 - 0.10 * np.cos(Q * 5 + A * 2) * Q)[..., None]
    grid(b, mat, P, P[..., [0, 2]] / np.asarray(TILE[mat]), np.clip(C, 0, 1), np.broadcast_to(UP, P.shape), np.dot(np.cross(P[0, 5] - P[0, 4], P[1, 4] - P[0, 4]), UP) < 0)
    for _ in range(16):
        t, r = rng.uniform(0, 6.28), rng.uniform(0.55, 0.95)
        block(b, 'roc', (cx + math.sin(t) * rx * r, 0.012, cz + math.cos(t) * rz * r), rng.uniform(0.04, 0.10, 3) * (1.2, 0.6, 1), tints(rng, (0.66, 0.66, 0.66), 0.10), turn(rng.uniform(0, 360)), 0.012, 0.006, rng, 0.8)


def tendue(A, B, C, D, rng, creux=0.05, plis=0.008):
    """La forme d'une toile tendue entre quatre coins (en haut à gauche, en haut à droite, en bas à droite, en bas à gauche, vus de dehors) : S(u, v) et sa normale."""
    A, B, C, D = (np.asarray(q, float) for q in (A, B, C, D))
    N = -unit(np.cross(B - A, D - A))
    ph = rng.uniform(0, 6.28, 2)

    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        p = ((A + (B - A) * u[..., None]) * (1 - v)[..., None] + (D + (C - D) * u[..., None]) * v[..., None])
        f = np.sin(np.pi * v) * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7
        return p - N * (creux * f)[..., None] + N * (plis * (np.sin(u * 23 + ph[0] + 3 * v) + 0.6 * np.sin(u * 41 + ph[1] - 4 * v)) * (0.25 + 0.75 * v))[..., None]
    return S, N


def pan(b, A, B, C, D, mat, tint, rng, creux=0.05, plis=0.008, bandes=None, n=(37, 15)):
    """La même toile, dessinée ; bandes : (teintes, nombre). Rend S(u, v) et sa normale."""
    S, N = tendue(A, B, C, D, rng, creux, plis)
    U, V_ = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    cols = None
    if bandes:
        t, m = bandes
        cols = [tuple(np.asarray(t[int((k + 0.5) / (n[0] - 1) * m) % len(t)], float)) for k in range(n[0] - 1)]
    toile(b, S(U, V_), mat, tint, rayures=cols)
    return S, N


def sur(S, N, u0, u1, v0, v1, n=(17, 17), d=0.008):
    U, V_ = np.meshgrid(np.linspace(u0, u1, n[0]), np.linspace(v0, v1, n[1]), indexing='ij')
    return S(U, V_) + N * d


def rabat(b, sx, z, w, faite, coin, mat, tint, rng, ouvert=0.0, lien=0.52, plis=4, ample=0.030, bandes=None, bord=None, n=(25, 17), serre=0.0):
    """Un pan de l'entrée, du faîte au sol. sx : -1 à gauche, 1 à droite ; coin : hauteur du bas de la pente (sous elle, le bord est droit) ; ouvert : de 0 (fermé) à 1 (tiré et noué)."""
    U, V_ = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')                                    # u : 0 dehors, 1 au milieu
    x = w * (1 - U)                                                                                                        # la place de chaque fil, une fois fermé
    haut = faite - (faite - coin) * (1 - U)
    y = haut * (1 - V_) + 0.015 * V_
    limite = np.where(y > coin, w * (faite - y) / (faite - coin), w)
    x = np.minimum(x, limite)
    if ouvert:
        s = 1 - ouvert * 0.66 * np.exp(-((V_ - lien) / np.where(V_ < lien, 0.30, 0.42)) ** 2)
        x = limite - (limite - x) * s
    vague = np.sin(U * plis * 2 * math.pi + 0.6) + 0.3 * np.sin(U * plis * 4 * math.pi + V_ * 2)
    P = np.stack([sx * x, y, z + ample * (0.25 + 0.75 * V_) * vague * (1 if ouvert else 0.45)], -1)
    if sx > 0:
        P = P[::-1]
    cols = None
    if bandes:
        t, m = bandes
        c = [tuple(np.asarray(t[int((k + 0.5) / (n[0] - 1) * m) % len(t)], float)) for k in range(n[0] - 1)]
        cols = c if sx < 0 else c[::-1]
    toile(b, P, mat, tint, rayures=cols)
    if bord:
        i = -1 if sx < 0 else 0
        tube(b, bord[0], P[i] + Z * 0.004, bord[2] if len(bord) > 2 else 0.012, 6, tint=bord[1], caps=False)
    if ouvert:
        j = int(round(lien * (n[1] - 1)))
        a, c = P[0, j], P[-1, j]
        a, c = (a + (c - a) * serre, c) if sx < 0 else (a, c + (a - c) * serre)             # serre : la part du pan, du côté de la pente, que le lien laisse libre
        m = (a + c) / 2
        t = np.linspace(0, 2 * math.pi, 21)
        cord(b, np.stack([m[0] + np.sin(t) * (abs(a[0] - c[0]) / 2 + 0.014), np.full(21, m[1]), m[2] + np.cos(t) * (ample + 0.026)], 1), 0.012, 6, 0.95)
    return P


def piquet(b, haut, sol, rng, bois, corde=0.95, r=0.0085):
    """Une corde de tente, son nœud de tension et son piquet."""
    haut, sol = np.asarray(haut, float), np.asarray(sol, float)
    d = unit((sol - haut) * (1, 0, 1))
    cord(b, [haut, (haut + sol) / 2 - UP * 0.015, sol + UP * 0.10], r, 6, corde)
    p = haut + (sol + UP * 0.10 - haut) * 0.62
    tube(b, 'chene', [p - UP * 0.05 + d * 0.012, p + UP * 0.05 + d * 0.012], 0.012, 6, tint=bois)
    tube(b, 'chene', [sol + d * 0.05 - UP * 0.04, sol - d * 0.045 + UP * 0.17], (0.021, 0.016), 7, tint=bois, rng=rng)


def cercle_de_pierres(b, rng, r, n, tint, sorte='roc', haut=(0.17, 0.24)):
    """Le tour d'un foyer : pierres brutes, blocs taillés ou galets ; la cendre et les braises au milieu."""
    nappe(b, 'terre', r * 0.98, 0.012, (0.30, 0.29, 0.29), rng, 0.045, 22, 5)
    for k in range(n):
        a = 2 * math.pi * (k + (rng.uniform(-0.10, 0.10) if sorte != 'taille' else 0)) / n
        d, large = np.array((math.sin(a), 0, math.cos(a))), 2 * math.pi * r / n
        if sorte == 'taille':
            h = haut[1]
            pts = [d * r * k_ + np.cross(UP, d) * s * large * 0.485 * k_ for k_, s in ((1.24, -1), (1.24, 1), (0.92, 1), (0.92, -1))]
            block(b, 'taille', d * r * 1.08 + UP * h * 0.46, (large * 1.02, h, r * 0.32), tints(rng, tint, 0.07), turn(math.degrees(a)), 0.020, 0.004, rng, 0.4)
        elif sorte == 'galet':
            o = Bag()
            boule(o, 'roc', (0, 0, 0), 1.0, tints(rng, tint, 0.09), 12, 7)
            b.merge(o, d * r * 1.06 + UP * 0.055, math.degrees(a) + rng.uniform(-14, 14), scale=(large * rng.uniform(0.50, 0.60), rng.uniform(*haut) * 0.55, r * rng.uniform(0.17, 0.22)))
        else:
            h = rng.uniform(*haut)
            block(b, 'roc', d * r * 1.08 + UP * h * 0.42, (large * rng.uniform(0.92, 1.12), h, r * rng.uniform(0.34, 0.46)), tints(rng, tint, 0.10), turn(math.degrees(a) + rng.uniform(-9, 9), rng.uniform(-7, 7), rng.uniform(-7, 7)), 0.045, 0.012, rng, 0.7)
    braises(b, (0, 0.045, 0), r * 0.56, rng, 34, 0.055)


def buches_du_feu(b, rng, r, tint, n=6, haut=0.30, gros=0.050):
    """Des bûches dressées les unes contre les autres, leur bout qui rougeoie."""
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.22, 0.22)
        d = np.array((math.sin(a), 0, math.cos(a)))
        p, q = d * r * 0.80 + UP * 0.075, d * r * 0.07 + UP * (haut + rng.uniform(-0.03, 0.05))
        buche(b, p, q, gros * rng.uniform(0.85, 1.15), rng, 1, tint=tints(rng, tint, 0.06))
        for t in rng.uniform(0.45, 0.95, 4):
            c = p + (q - p) * t + rng.normal(0, 1, 3) * gros * 0.55
            block(b, 'lueur', c, (0.034, 0.016, 0.022), (1.0, rng.uniform(0.28, 0.50), 0.10), turn(*rng.uniform(0, 360, 3)), 0.004)


def clan(e):
    """La tente aux dragons : deux croisées de planches gravées, laine rayée au corbeau ; un trépied de fer, le chaudron du clan."""
    rng = e.rng
    CH, G = np.asarray(FUME) * 1.35, (0.84, 0.86, 0.93)
    L1, L2 = np.array((0.40, 0.45, 0.54)), np.array((0.66, 0.67, 0.70))

    def tente(b):
        w, h, l = 1.10, 1.93, 1.40
        pente = (h - 0.08) / w
        for z in (-l, l):
            for sx in (-1, 1):                                                                                             # les planches de rive, croisées au-dessus du faîte
                o = Z * sx * 0.030
                a, c = np.array((sx * (w + 0.045), 0.0, z)) + o, np.array((-sx * 0.30, h + 0.30 * pente, z)) + o
                poutre(b, 'chene', a, c, 0.175, 0.054, Z, tints(rng, CH, 0.04), 0.013, rng)
                av = unit((-sx * 0.95, 0.42, 0.0))
                sculpture(b, 'dragon', 'chene', c - unit(c - a) * 0.03, av, unit((sx * 0.42, 0.95, 0)), 0.46, tints(rng, CH * 1.12, 0.03), 3800, sx > 0)
                yeux(b, c - unit(c - a) * 0.03, av, unit((sx * 0.42, 0.95, 0)), 0.46, (0.98, 0.60, 0.22), 'laiton')
                if z > 0:
                    p0, p1 = a + (c - a) * 0.06 + Z * 0.0285, a + (c - a) * 0.70 + Z * 0.0285
                    frise(b, 1, 'tresse', p0 if sx < 0 else p1, p1 if sx < 0 else p0, Z, 0.110, GRAVE[1])
            rivets(b, [(0.0, h + 0.01, z + 0.060 * np.sign(z))], Z * np.sign(z), 0.022)
        for sx in (-1, 1):
            poutre(b, 'chene', (sx * (w + 0.01), 0.065, -l - 0.10), (sx * (w + 0.01), 0.065, l + 0.10), 0.115, 0.13, UP, tints(rng, CH, 0.04), 0.014, rng)
        poutre(b, 'chene', (-w, 0.065, -l), (w, 0.065, -l), 0.10, 0.12, UP, tints(rng, CH, 0.04), 0.014, rng)
        tube(b, 'chene', [(0, h - 0.025, -l - 0.36), (0, h - 0.035, 0), (0, h - 0.025, l + 0.36)], 0.042, 9, tint=CH, rng=rng)
        for sx in (-1, 1):
            z0, z1 = (-l + 0.03, l - 0.03) if sx < 0 else (l - 0.03, -l + 0.03)
            S, N = pan(b, (sx * 0.025, h + 0.02, z0), (sx * 0.025, h + 0.02, z1), (sx * (w - 0.015), 0.13, z1), (sx * (w - 0.015), 0.13, z0), 'laine', L1, rng, 0.050, 0.006, ((L1, L1, L2), 21), (43, 15))
            signe_sur(b, 1, 'corbeau', sur(S, N, 0.5 - 0.19, 0.5 + 0.19, 0.27, 0.27 + 0.38 * 2.72 / 2.12), (0.95, 0.96, 1.0))
            frise_sur(b, 1, 'spirales', sur(S, N, 0.0, 1.0, 0.885, 0.985, (43, 3)), G)
            for k in range(8):                                                                                             # les laçages au sol
                u = (k + 0.5) / 8
                p = S(u, 1.0)
                cord(b, [p, p + (sx * 0.055, -0.03, 0), p + (sx * 0.075, -0.115, 0)], 0.007, 5, 0.92)
        rabat(b, -1, l - 0.055, w - 0.05, h - 0.04, 0.02, 'laine', L1 * 1.05, rng, 0.0, bord=('laine', G, 0.012))
        rabat(b, 1, l - 0.050, w - 0.05, h - 0.04, 0.02, 'laine', L1 * 1.05, rng, 1.0, 0.56, 4, 0.034, bord=('laine', G, 0.012))
        for sx in (-1, 1):
            rabat(b, sx, -l + 0.05, w - 0.05, h - 0.04, 0.02, 'laine', L1 * 0.9, rng)
        for y in (0.50, 0.85, 1.20):                                                                                       # les brandebourgs du pan fermé
            boule(b, 'os', (-0.035, y, l - 0.030), 0.015, IVOIRE, 8, 5)
        quad(b, 'laine', (-w + 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, -l + 0.08), (-w + 0.08, 0.045, -l + 0.08), (0.34, 0.31, 0.31))
        peau(b, [np.array((0.34, 0.070, z)) for z in (l - 0.12, 0.6, -0.2)], [UP] * 3, 0.62, (0.90, 0.88, 0.88), (0.54, 0.52, 0.55), rng, 13, 20, pattes=0.12, tombe=0.5)
        traversin(b, (0.32, 0.16, 0.42), 0.62, 0.125, (0.44, 0.17, 0.17), 'laine', ('forge', FER_CLAIR), sens=X)
        b.merge(lampe(1, 1.25, rng), (0.12, h - 0.08, l - 0.34))

    def foyer_(b):
        cercle_de_pierres(b, rng, 0.43, 9, (0.60, 0.62, 0.68))
        buches_du_feu(b, rng, 0.40, (0.66, 0.62, 0.60))
        feu(b, (0, 0.13, 0), 0.66, 8.0, 2.8, 3.0, (0.7, 4.4))
        haut = np.array((0, 1.52, 0))
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.35
            d = np.array((math.sin(a), 0, math.cos(a)))
            tube(b, 'forge', Ch.spline(np.array([d * 0.74 + UP * 0.0, d * 0.66 + UP * 0.10, d * 0.30 + UP * 0.92, haut - d * 0.03, haut - d * 0.11 + UP * 0.17, haut - d * 0.19 + UP * 0.18]), 18), (0.017, 0.016, 0.014, 0.012, 0.007), 7, tint=FER, rng=rng)
        anneau(b, 'forge', haut - UP * 0.02, UP, 0.040, 0.011, FER_CLAIR, 16, 6)
        c = chaudron(b, (0, 0.62, 0), 0.190, 0.235, 'forge', (0.62, 0.62, 0.66), rng, (0.50, 0.34, 0.22))
        chaine(b, haut - UP * 0.04, c + UP * 0.02, 0.0, 0.050, 0.0065)
        louche(b, (0.10, 0.80, 0.03), (0.30, 1.10, 0.10), 0.045, 'chene', CH, rng)

    def camp(b):
        grume(b, (0.95, 0.165, -0.62), (2.55, 0.165, -0.30), 0.165, rng, tint=(0.62, 0.60, 0.60), mousse=0.25)
        d = unit(np.array((1.60, 0, 0.32)))
        q = np.array((1.72, 0.340, -0.465))
        peau(b, [q - np.cross(UP, d) * 0.12 * s for s in (1, 0, -1)][::-1], [UP] * 3, 0.66, (0.90, 0.88, 0.88), (0.54, 0.52, 0.55), rng, 13, 18, pattes=0.08, tombe=1.4, queue=False)
        bouclier_rond(b, (2.42, 0.36, -0.12), unit((0.30, 0.42, 1)), 0.34, rng, (0.60, 0.68, 0.82), (0.34, 0.35, 0.40), quartiers=4)
        billot_de_bois(b, (2.72, 0, 1.15), 0.20, 0.34, rng, (0.66, 0.63, 0.61), 0.2)
        hache(b, (2.98, 0.80, 1.30), (2.74, 0.395, 1.165), unit((-0.62, -1.0, -0.25)), rng, 0.19, CH)
        corne(b, (0.62, 0.05, 1.98), unit((1, 0.05, -0.35)), 0.27, 0.030, UP, cercle=('laiton', ARGENT))
        chope(b, (2.30, 0.022, 1.92), 0.054, 0.14, 'chene', CH, ('forge', FER_CLAIR), 60, True, rng)
    monter(e, tente, foyer_, camp, 34)


def bourgeois(e):
    """Le pavillon rayé : toit à festons, rideaux noués, fanions au soleil ; un foyer de pierre taillée et sa broche."""
    rng = e.rng
    BO, R, C = np.asarray(MIEL) * (0.95, 0.88, 0.82), np.array((0.54, 0.17, 0.16)), np.array((0.82, 0.79, 0.72))

    def tente(b):
        w, h, l, y0 = 1.04, 1.95, 1.46, 1.00
        for sx in (-1, 1):
            z0, z1 = (-l, l) if sx < 0 else (l, -l)
            auvent(b, ((sx * 0.02, h, z0), (sx * 0.02, h, z1)), ((sx * (w + 0.17), y0, z0), (sx * (w + 0.17), y0, z1)), (R, C), 9, 0.045, 'laine', 0.170, 'rond', 8, ('dorure', OR, 0.008), 0.0, rng)
            pan(b, (sx * (w + 0.02), y0 + 0.045, z0), (sx * (w + 0.02), y0 + 0.045, z1), (sx * (w + 0.05), 0.01, z1), (sx * (w + 0.05), 0.01, z0), 'laine', C, rng, 0.02, 0.020, ((C, R), 9), (55, 9))
            tube(b, 'chene', [(sx * (w + 0.17), y0, z0), (sx * (w + 0.17), y0, z1)], 0.020, 8, tint=BO)
            for z in (-l, -l / 3, l / 3, l):
                piquet(b, (sx * (w + 0.18), y0 + 0.01, z), (sx * (w + 0.72), 0, z + 0.12 * np.sign(z)), rng, BO)
        for sx in (-1, 1):
            rabat(b, sx, l - 0.03, w + 0.10, h - 0.03, y0 + 0.02, 'laine', C, rng, 1.0, 0.50, 5, 0.040, ((C, R), 4), ('dorure', OR, 0.010))
            rabat(b, sx, -l + 0.03, w + 0.10, h - 0.03, y0 + 0.02, 'laine', C, rng, 0.0, bandes=((C, R), 4))
        for z in (-l - 0.01, l + 0.03):                                                                                    # les mâts, leurs pommes dorées, leurs fanions
            tournage(b, 'chene', [(0.040, 0.0), (0.040, 0.06), (0.032, 0.10), (0.030, 2.32)], (0, 0, z), UP, 12, BO, rng)
            tournage(b, 'dorure', [(0.034, 2.30), (0.042, 2.32), (0.022, 2.345), (0.050, 2.40), (0.050, 2.425), (0.022, 2.475), (0.010, 2.51), (0.0, 2.56)], (0, 0, z), UP, 14, OR)
            fanion(b, (0.0, 2.29, z), unit((0.86, 0, 0.20)), 0.62, 0.30, 2, 'soleil', rng, 'brocart', R)
        ecu(b, (0, 1.60, l + 0.085), unit((0, 0.04, 1)), 0.34, 0.44, 2, 'tour', (0.60, 0.13, 0.115))
        tube(b, 'chene', [(0, h - 0.03, -l), (0, h - 0.03, l)], 0.030, 8, tint=BO)
        # dedans : un tapis, un lit de camp, une lanterne
        quad(b, 'brocart', (-0.86, 0.045, l - 0.10), (0.86, 0.045, l - 0.10), (0.86, 0.045, -l + 0.10), (-0.86, 0.045, -l + 0.10), (0.72, 0.40, 0.36))
        for z in (1.02, -0.72):
            for sx in (-1, 1):
                poutre(b, 'chene', (0.38 - 0.30 * sx, 0.02, z), (0.38 + 0.30 * sx, 0.40, z), 0.040, 0.030, Z, BO, 0.006, rng)
        o = Bag()
        matelas(o, 0.70, -0.85, 1.14, 0.37, 0.48, (0.92, 0.90, 0.86), rng)
        coussin(o, (0, 0.455, 0.93), 0.52, 0.30, 0.10, (0.90, 0.90, 0.90), 'laine')
        P = nappage(0.36, -0.84, 0.66, 0.482, 0.20, rng, 0.05, 0.012)
        toile(o, P, 'laine', R * 1.1)
        b.merge(o, (0.38, 0, 0))
        b.merge(lampe(2, 1.25, rng), (-0.10, h - 0.08, l - 0.42))

    def foyer_(b):
        cercle_de_pierres(b, rng, 0.43, 11, (0.80, 0.77, 0.73), 'taille', (0.17, 0.20))
        buches_du_feu(b, rng, 0.38, (0.74, 0.64, 0.56), haut=0.24)
        feu(b, (0, 0.11, 0), 0.56, 8.0, 2.8, 3.0, (0.7, 4.4))
        for sx in (-1, 1):                                                                                                 # les landiers et la broche
            x = sx * 0.68
            tube(b, 'forge', [(x, 0, 0), (x, 0.80, 0)], (0.017, 0.014), 8, tint=FER)
            for sz in (-1, 1):
                tube(b, 'forge', Ch.spline(np.array([(x, 0.78, 0), (x, 0.80, sz * 0.045), (x, 0.88, sz * 0.055), (x, 0.92, sz * 0.080)]), 8), (0.012, 0.010, 0.006), 6, tint=FER_CLAIR)
                tube(b, 'forge', Ch.spline(np.array([(x, 0.10, 0), (x, 0.06, sz * 0.09), (x, 0.0, sz * 0.16)]), 7), 0.012, 6, tint=FER)
        tube(b, 'forge', [(-0.86, 0.845, 0), (0.80, 0.845, 0), (0.80, 0.845, 0)], 0.012, 8, tint=FER_CLAIR)
        tube(b, 'forge', [(0.80, 0.845, 0), (0.86, 0.845, 0), (0.87, 0.80, 0.02), (0.87, 0.72, 0.06), (0.88, 0.71, 0.065)], 0.011, 7, tint=FER)
        tube(b, 'chene', [(0.88, 0.71, 0.065), (0.99, 0.71, 0.065)], (0.016, 0.021, 0.016), 8, tint=BO)
        for x, tour in ((-0.33, 20), (0.0, 200), (0.33, 60)):
            volaille(b, (x, 0.845, 0), tour, rng)

    def camp(b):
        for at, cap in (((0.98, 0, -0.32), 28), ((2.62, 0, 0.02), -34)):
            o = Bag()
            for z in (-0.17, 0.17):                                                                                        # un pliant : deux croix de bois, une toile rouge
                for sx in (-1, 1):
                    poutre(o, 'chene', (-0.22 * sx, 0.0, z + 0.014 * sx), (0.22 * sx, 0.45, z + 0.014 * sx), 0.042, 0.026, Z, tints(rng, BO, 0.04), 0.006, rng)
                rivets(o, [(0, 0.225, z + 0.028)], Z, 0.012)
            for sx in (-1, 1):
                tube(o, 'chene', [(sx * 0.225, 0.455, -0.225), (sx * 0.225, 0.455, 0.225)], 0.017, 8, tint=BO)
            u = np.linspace(-1, 1, 13)
            P = np.stack([np.stack([u * 0.240, 0.470 - 0.050 * (1 - u ** 2), np.full(13, z)], 1) for z in (-0.195, -0.07, 0.07, 0.195)], 1)
            toile(o, P, 'brocart', R, ourlet=(0.008, 'dorure', OR))
            b.merge(o, at, cap)
        b.merge(tonneau(0.21, 0.50, 16, 'chene', MIEL, 'laiton', rng), (2.86, 0, 1.12), 20)
        for x, z, a in ((2.79, 1.20, 40), (2.94, 1.10, 160)):
            chope(b, (x, 0.475, z), 0.050, 0.13, 'chene', MIEL, ('laiton', OR), a, True, rng)
        pain(b, (0.52, 0.10, 1.95), 0.26, 0.14, 0.11, 25, rng, 0.82)
        planche(b, 'chene', (0.30, 0.036, 1.90), (0.78, 0.036, 2.02), 0.26, 0.030, UP, BO, 0.006, rng)
        fromage(b, (0.68, 0.036, 2.02), 0.075, 0.055, 10, rng)
    monter(e, tente, foyer_, camp, 34, (0.68, 0.60, 0.50))


def volaille(b, at, tour, rng, tint=(0.80, 0.68, 0.52)):
    """Une volaille rôtie enfilée sur la broche (l'axe x), ses cuisses ficelées."""
    o = Bag()
    c = np.asarray(tint, float)
    tournage(o, 'croute', [(0.0, -0.125), (0.040, -0.120), (0.075, -0.080), (0.092, -0.025), (0.090, 0.030), (0.070, 0.085), (0.040, 0.118), (0.0, 0.128)], (0, 0, 0), X, 16, c)
    for sz in (-1, 1):
        q = Ch.spline(np.array([(-0.030, -0.035, sz * 0.060), (0.030, -0.075, sz * 0.088), (0.095, -0.060, sz * 0.062), (0.150, -0.045, sz * 0.030)]), 10)
        tube(o, 'croute', q, (0.036, 0.046, 0.026, 0.013), 9, tint=c * 0.94)
        boule(o, 'os', q[-1] + (0.012, 0, 0), 0.016, IVOIRE, 7, 5)
        tube(o, 'croute', Ch.spline(np.array([(-0.085, 0.030, sz * 0.055), (-0.055, 0.010, sz * 0.105), (0.000, 0.022, sz * 0.100)]), 8), (0.018, 0.021, 0.010), 7, tint=c * 0.9)
    for x in (-0.060, 0.060):
        a = np.linspace(0, 2 * math.pi, 17)
        r = float(np.interp(x, (-0.060, 0.060), (0.085, 0.083)))
        cord(o, np.stack([np.full(17, x), np.sin(a) * r, np.cos(a) * r], 1), 0.0045, 5, 0.95)
    a = math.radians(tour)
    return b.merge(o, at, matrix=np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a)))))


def naufrages(e):
    """La barque retournée : la coque sur des poteaux flottés, une voile en paroi ; une côte de baleine tient la marmite, le poisson fume."""
    rng = e.rng
    BL, BOIS, OS_ = np.array((0.86, 0.88, 0.88)), np.array((0.80, 0.79, 0.76)), np.array((0.88, 0.91, 0.96))
    SAR = np.array((0.40, 0.55, 0.59))

    def tente(b):
        def S(t, f):                                                                                                       # la coque, la quille en l'air : t de la proue (à droite) à la poupe, f du plat-bord à la quille
            t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
            a = f * math.pi / 2
            large = np.interp(t, (0, 0.03, 0.10, 0.25, 0.50, 0.80, 1.0), (0.02, 0.17, 0.42, 0.72, 0.86, 0.80, 0.60))
            bas = 1.04 - 0.15 * (2 * t - 0.95) ** 2 * (1 + 0.5 * (t < 0.45))
            quille = 1.93 - 0.42 * np.clip(1 - t / 0.20, 0, 1) ** 2 - 0.10 * np.clip((t - 0.80) / 0.20, 0, 1) ** 2
            return np.stack([1.66 - 3.22 * t + 0.10 * f * np.clip(1 - t / 0.15, 0, 1) * -1, bas + (quille - bas) * np.sin(a) ** 1.12, large * np.cos(a) ** 0.60], -1)
        bordage_retourne(b, S, 7, [SAR * 1.05, BL, BL * 0.98, BL * 0.96, BL * 0.94, SAR * 1.12, SAR * 1.06], rng)
        t = np.linspace(0.03, 1.0, 26)
        poutre(b, 'bois', S(t, 0 * t + 1.0) + UP * 0.018, None, 0.062, 0.075, UP, tints(rng, BOIS, 0.03), 0.012, rng)
        for sg in (-1, 1):
            poutre(b, 'bois', S(t, 0 * t) * (1, 1, sg) - UP * 0.012, None, 0.050, 0.045, UP, tints(rng, BOIS, 0.03), 0.010, rng)
            cord(b, S(t, 0 * t + 0.16) * (1, 1, sg) + (0, 0, sg * 0.022), 0.012, 6, 0.95)
        silhouette(b, 'blanc', [(-q[2], q[1]) for q in S(np.ones(11), np.linspace(0, 1, 11))] + [(q[2], q[1]) for q in S(np.ones(11), np.linspace(1, 0, 11))], (float(S(1.0, 0.0)[0]) - 0.012, 0, 0), Z, UP, 1.0, 0.030, SAR)
        for x in (-0.85, 0.05, 0.90):                                                                                      # les bancs de nage, vus d'en dessous
            z = float(np.interp(x, (-1.56, -0.9, 0.05, 0.85, 1.35), (0.60, 0.80, 0.85, 0.72, 0.42)))
            planche(b, 'bois', (x, 1.10, -z), (x, 1.10, z), 0.20, 0.030, UP, tints(rng, BOIS * 0.85, 0.04), 0.006, rng)
        for x, z in ((-1.12, 0.74), (0.92, 0.70), (-1.12, -0.74), (0.92, -0.70)):                                              # quatre fourches de bois flotté
            z_ = z * 1.0
            tube(b, 'bois', Ch.spline(np.array([(x + 0.03, -0.05, z_ * 1.10), (x - 0.02, 0.45, z_ * 1.04), (x + 0.02, 0.86, z_), (x + 0.10, 1.06, z_ * 0.99)]), 12), (0.056, 0.047, 0.042, 0.026), 9, tint=(0.88, 0.86, 0.82), rng=rng)
            tube(b, 'bois', Ch.spline(np.array([(x + 0.012, 0.80, z_), (x - 0.055, 0.94, z_), (x - 0.115, 1.07, z_ * 0.99)]), 8), (0.036, 0.030, 0.018), 8, tint=(0.88, 0.86, 0.82), rng=rng)
            ligature(b, (x + 0.01, 0.80, z_), UP, 0.045, 0.075, 0.010, 0.92)
        # la voile du fond, la baleine peinte ; un pan replié à gauche
        T_ = (0.72, 0.75, 0.75)
        Sv, N = pan(b, (1.46, 1.00, -0.62), (-1.46, 0.98, -0.72), (-1.62, 0.01, -1.06), (1.62, 0.01, -0.98), 'toile', T_, rng, 0.05, 0.014, None, (31, 11))
        signe_sur(b, 3, 'baleine', (sur(Sv, N, 0.5 - 0.15, 0.5 + 0.15, 0.06, 0.94, d=-0.012))[::-1], (0.22, 0.38, 0.48))
        for z0, z1, x in ((-0.72, 0.30, -1.50),):
            pan(b, (x, 0.98, z0), (x + 0.02, 1.00, z1), (x - 0.12, 0.01, z1 + 0.16), (x - 0.14, 0.01, z0 - 0.28), 'toile', T_, rng, 0.04, 0.016, None, (21, 11))
        for k in range(7):
            p = np.array((1.46 - 2.92 * k / 6, 0.99, -0.645 - 0.02 * k / 6 * 4))
            cord(b, [p + (0, -0.05, 0.01), p + (0, 0.05, 0.03), p + (0.02, -0.02, 0.05)], 0.008, 5, 0.92)
        # un filet et ses flotteurs, jetés sur la coque
        U, V_ = np.meshgrid(np.linspace(0.62, 0.90, 13), np.linspace(0.86, 0.10, 9), indexing='ij')
        P = S(U, V_)
        P = P + np.array((0, 0.6, 0.8)) * 0.034
        filet_jete(b, P[::-1], (0.50, 0.60, 0.56), 0.85, (1, 4, 7, 10), rng)
        # le couchage, la lampe, la caisse, les avirons
        quad(b, 'laine', (-1.35, 0.045, 0.72), (1.20, 0.045, 0.72), (1.20, 0.045, -0.90), (-1.35, 0.045, -0.90), (0.66, 0.68, 0.68))
        coussin(b, (-0.30, 0.04, -0.18), 1.55, 0.66, 0.135, (0.80, 0.82, 0.82), 'laine', 'corde')
        coussin(b, (-0.12, 0.10, -0.16), 1.10, 0.68, 0.110, (0.36, 0.48, 0.57), 'laine')
        coussin(b, (-0.93, 0.11, -0.18), 0.30, 0.52, 0.125, (0.86, 0.86, 0.84), 'laine')
        cord(b, [(0.05, 1.09, 0.44), (0.05, 1.02, 0.46), (0.05, 0.98, 0.46)], 0.007, 5, 0.92)
        b.merge(lampe(3, 1.35, rng), (0.05, 0.98, 0.46))
        b.merge(tonneau(0.17, 0.42, 14, 'chene', (0.80, 0.80, 0.78), 'corde', rng), (0.88, 0, 0.18), 15)
        for k, x in enumerate((1.12, 1.26)):
            aviron(b, (x, 0.02, 0.98 - 0.05 * k), (x - 0.55 - 0.1 * k, 1.72, 0.40), rng, pale=(0.40, 0.56, 0.62))

    def foyer_(b):
        cercle_de_pierres(b, rng, 0.42, 13, (0.76, 0.78, 0.80), 'galet', (0.18, 0.24))
        buches_du_feu(b, rng, 0.38, (0.86, 0.84, 0.80), 7, 0.27, 0.042)
        feu(b, (0, 0.12, 0), 0.60, 8.0, 2.8, 3.0, (0.7, 4.4))
        c = Ch.spline(np.array([(0.80, -0.12, -0.42), (0.86, 0.45, -0.42), (0.74, 1.05, -0.33), (0.42, 1.44, -0.16), (0.02, 1.52, 0.0)]), 26)
        os_courbe(b, c, np.interp(np.linspace(0, 1, 26), (0, 0.10, 0.6, 1), (0.080, 0.062, 0.048, 0.022)), rng, 0.70, 11, 26, tint=tints(rng, OS_, 0.03))
        for k in range(5):
            d = np.array((math.sin(k * 1.3), 0, math.cos(k * 1.3)))
            block(b, 'roc', c[1] * (1, 0, 1) + d * 0.13 + UP * 0.05, (0.15, 0.14, 0.13), tints(rng, (0.74, 0.76, 0.78), 0.08), turn(k * 74.0, 8, -6), 0.040, 0.010, rng, 0.8)
        ligature(b, c[24], c[25] - c[23], 0.030, 0.06, 0.009, 0.92)
        h = chaudron(b, (0.03, 0.66, 0.0), 0.165, 0.205, 'laiton', (0.82, 0.68, 0.58), rng, (0.60, 0.52, 0.36))
        cord(b, [c[24] - UP * 0.02, h], 0.010, 6, 0.95)
        for k, a in enumerate((292, 318, 344, 12)):                                                                       # le poisson fume, planté autour du feu
            d = np.array((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
            p, q = d * 0.66, d * 0.36 + UP * 0.64
            tube(b, 'chene', [p - UP * 0.03, q], (0.012, 0.007), 6, tint=(0.80, 0.70, 0.58), rng=rng)
            t = unit(q - p)
            poisson(b, p + (q - p) * 0.66, t, unit(np.cross(t, d)), 0.30, ((1.0, 0.92, 0.76), (0.96, 0.96, 0.90))[k % 2], rng=rng)

    def camp(b):
        vertebre_debout(b, (1.05, 0, -0.42), 0.42, (-0.5, 0, -1), tints(rng, (1.0, 0.985, 0.94), 0.02), 3600)
        coussin(b, (1.05, 0.41, -0.42), 0.36, 0.36, 0.080, (0.36, 0.48, 0.57), 'laine', 'corde')
        vertebre_debout(b, (2.75, 0, 0.35), 0.38, (1, 0, -0.4), tints(rng, (1.0, 0.985, 0.94), 0.02), 3600)
        nasse(b, (2.72, 0.0, 1.62), 0.56, 0.19, rng, 62)
        bouee(b, (0.40, 0.09, 1.95), 0.090, 0.21, axe=unit((1, 0.25, 0.3)))
        for k in range(4):
            a = np.linspace(0, 2 * math.pi, 28)
            cord(b, np.stack([0.02 + np.sin(a) * (0.17 - 0.006 * k), np.full(28, 0.035 + 0.030 * k), 1.55 + np.cos(a) * (0.17 - 0.006 * k)], 1), 0.016, 7, 0.95)
        coquille(b, (2.22, 0.03, 2.02), UP, 0.075, None, (0.92, 0.84, 0.76), True)
    monter(e, tente, foyer_, camp, 13, (0.80, 0.76, 0.68))


CHOIX = {'numero': 99, 'element': 'Le feu de camp et la tente', 'boite': (3.0, 1.95, 2.2), 'choix': {
    1: {'titre': 'Le camp du clan', 'texte': "tente aux quatre dragons, laine rayée au corbeau ; trépied de fer et chaudron", 'fait': clan},
    2: {'titre': 'Le pavillon rayé', 'texte': "toit à festons, rideaux noués, fanions au soleil ; foyer taillé, volailles à la broche", 'fait': bourgeois},
    3: {'titre': 'La barque retournée', 'texte': "coque sur bois flotté, voile à la baleine ; marmite pendue à une côte, poissons à fumer", 'fait': naufrages}}}
V = {'scene': 2, 'lentille': 32, 'creux': [-2.6, 3.2, -1.9, 2.6]}


def ici(look, half, large, cap, plongee, **k):
    return {**V, 'look': list(look), 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, **k}




def rangs(**k):
    qui = [['villager', 0.62, -1.15, -8, 3, '']]
    return [(900, [ici((-0.10, 1.16, 0.1), 1.86, 1.34, 6, 10, gens=qui, **k), ici((-1.10, 1.12, 0.0), 1.66, 0.88, -36, 8, **k)]),
            (800, [ici((-0.10, 1.10, 0.1), 1.74, 1.42, 14, 9, nuit=1, clarte=1.7, **k), ici((1.55, 0.72, 1.0), 1.00, 0.78, 10, 14, **k)]),
            (560, [ici((-0.70, 0.74, 0.4), 0.92, 1.10, 26, 10, **k), ici((-1.0, 1.95, 0.0), 0.92, 1.00, -20, 4, **k)])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'feu', 'cap': 24, 'plongee': 14}, 'groupe': [('r0_0', 1.0)], 'rangs': rangs()}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(scene=3)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
