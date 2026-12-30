"""115. L'épave (« wreck ») : 7 x 15 m, la poupe éventrée (4 m) vers +z sert d'entrée, la proue pointe vers le large ; les flancs debout sont les blocs du jeu
(home_catalog.gd), le gaillard d'avant à 2.5 m abrite le coffre ; le mât abattu (« fallen_mast », 0.6 x 0.7 x 8 m) est couché à bâbord.
python e115_epave.py <dossier> [choix] [brouillon]"""
import sys

from epave import *  # noqa: F401,F403
from e89_scierie import ancre
from e98_autel import corail
from e104_taverne import os_courbe

W, D = 7.0, 15.0
ABATTU = (np.array((-4.9, 0.0, -0.6)), 8.0)                                                 # où est couché le mât, et de combien de degrés il est tourné
ALGUE = np.array((0.80, 0.92, 0.74))


def verdir(fort=1.0, haut=0.9):
    """Le bas de la coque a verdi, par vagues ; le haut a blanchi de sel."""
    def f(s, y):
        k = fort * np.clip(1.15 - (y + 0.16 * np.sin(2.1 * s) + 0.10 * np.sin(5.3 * s + 1.0)) / haut, 0, 1)[..., None]
        return (1 - k) + k * ALGUE * 0.92
    return f


def sur(b, at, rot=None):
    """Un sac à remplir autour de l'origine, posé en « at » à la sortie : with sur(b, at) as o."""
    class _Pose:
        def __enter__(self):
            self.o = Bag()
            return self.o

        def __exit__(self, *_):
            b.merge(self.o, at, matrix=np.eye(3) if rot is None else rot)
    return _Pose()


def bande_du_flanc(F, a, z, y0, y1, n=0.012, pas=0.30):
    """Une bande du bordé, prête pour une frise : de gauche à droite pour qui la regarde du large, puis de haut en bas."""
    s = np.linspace(a, z, max(3, int(abs(z - a) / pas) + 1))
    s = s if F.c > 0 else s[::-1]
    return np.stack([F.at(s, y1(s), n), F.at(s, (y0(s) + y1(s)) / 2, n), F.at(s, y0(s), n)], 1)


def fragments_poupe(b, rng, mat, choix, h=0.25, epais=0.055, dents=0.16):
    """Ce qui reste du tableau : un pan à bâbord (1.4 m), un autre à tribord (1.9 m), rompus vers le milieu."""
    for sg, haut in ((-1, 1.4), (1, 1.9)):
        for r in range(int(haut / h)):
            y = (r + 0.5) * h
            x0, x1 = 2.0 + rng.uniform(-dents, dents * 0.5), 3.16
            planche(b, mat, (sg * x0, y, 6.46), (sg * x1, y, 6.46), h - 0.008, epais, Z, choix(r, y, rng), 0.012, rng)
        for x in (2.32, 2.96):
            poutre(b, mat, (sg * x, 0.0, 6.31), (sg * x, haut + rng.uniform(-0.05, 0.22), 6.31), 0.15, 0.16, Z, choix(0, 0.5, rng), 0.014, rng, 0.8, bouts=1)


def bouclier(b, at, normale, r, rng, motif, tons, roulis=0.0, umbo=('forge', FER_CLAIR), bord=(0.40, 0.35, 0.33)):
    """Un bouclier rond de planches peintes : motif 'rayons' (huit pointes tournantes), 'parti', 'quartiers', 'cible' ou 'uni'."""
    m = face(normale, UP) @ turn(0, 0, roulis)
    o = Bag()
    n = 24
    bombe = lambda q: 0.050 * r / 0.42 * (1 - (q / r) ** 2)
    a = np.linspace(0, 2 * np.pi, n + 1)
    R = np.array((0.20, 0.45, 0.72, 0.97)) * r
    for j in range(len(R) - 1):
        for i in range(n):
            t = a[i:i + 2]
            P = np.stack([np.stack([np.cos(t) * q, np.sin(t) * q, 0 * t + bombe(q)], 1) for q in (R[j], R[j + 1])], 1)
            if motif == 'rayons':
                k = ((i + j * 1.0) // 3) % 2
            elif motif == 'parti':
                k = int(math.sin((a[i] + a[i + 1]) / 2 + 0.6) > 0)
            elif motif == 'quartiers':
                k = (i // (n // 4)) % 2
            elif motif == 'cible':
                k = j % 2
            else:
                k = 0
            x = float(P[..., 0].mean())
            c = np.asarray(tons[int(k)]) * (0.94 + 0.10 * ((math.floor(x / 0.15) * 0.37) % 1)) * (0.80 if abs((x / 0.15) % 1) < 0.10 else 1)
            nappe(o, 'blanc', P, P[..., (1, 0)] / np.asarray(TILE['blanc']), c, np.broadcast_to(Z, P.shape))
    q = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1)
    tube(o, 'cuir', q, 0.026 * r / 0.42, 6, tint=bord, caps=False)
    v = np.vstack([[(0, 0, -0.02)], q * 0.98 - Z * 0.02])
    o.add('chene', v, [(0, i + 1, i) for i in range(1, n + 1)], v[:, :2] / 0.6, (0.50, 0.46, 0.44), np.broadcast_to(-Z, v.shape))
    tournage(o, umbo[0], [(0.115, 0.0), (0.110, 0.012), (0.076, 0.016), (0.066, 0.050), (0.036, 0.078), (0.0, 0.086)], (0, 0, bombe(0.1 * r)), Z, 14, umbo[1])
    t = a[:-1:3]
    semis(o, umbo[0], np.stack([np.cos(t) * 0.093, np.sin(t) * 0.093, 0 * t + bombe(0.09) + 0.010], 1), np.broadcast_to(Z, (len(t), 3)), 0.010, umbo[1])
    return b.merge(o, at, matrix=m)


# --- 1. Le drakkar aux boucliers -------------------------------------------------------------------------------------------------

def drakkar(e):
    b, bois, v, o, p, rng = e.partie('coque'), e.partie('bois'), e.partie('voiles'), e.partie('objets'), e.partie('plantes'), e.rng
    DK, CL = np.array((0.56, 0.52, 0.50)), np.array((0.72, 0.67, 0.63))
    RO, OC, BL, GB = np.array((0.60, 0.25, 0.20)), np.array((0.86, 0.66, 0.36)), np.array((0.90, 0.88, 0.82)), np.array((0.34, 0.46, 0.54))
    H = 0.27
    flancs = {c: Flanc(c, breche=BRECHE if c > 0 else None) for c in (1, -1)}

    def choix(r, s, g):
        if r in (7, 8):
            return 'blanc', tints(g, RO if r == 8 else GB * 1.05, 0.07)
        return 'chene', tints(g, DK if g.random() < 0.86 else CL, 0.09)
    for c, F in flancs.items():
        border(b, F, rng, choix, H, 0.045, 0.030, (1.7, 3.4), 0.10, verdir(), ('forge', (0.40, 0.36, 0.34), 0.017, 0.21), 0.03)
        membrures(b, F, rng, 'chene', DK * 1.12, 0.84)
        lot = ((0.35, F.breche[0] - 0.25), (F.breche[1] + 0.25, F.de(-2.6))) if F.breche else ((0.35, F.de(-2.6)),)
        for a, z in lot:                                                                    # la frise de la dernière virure
            a = max(a, F.de(4.3)) if c > 0 else a
            if z - a > 0.6:
                frise_libre(b, 1, 'tresse', bande_du_flanc(F, a, z, lambda s: F.virure(8, H, s) + 0.055, lambda s: F.virure(9, H, s) - 0.02, 0.030), np.array((0.95, 0.86, 0.66)))
        a0 = F.de(4.35) if c > 0 else 0.12
        for a, z in (((a0, F.breche[0] - 0.05), (F.breche[1] + 0.05, F.long - 0.10)) if F.breche else ((a0, F.long - 0.10),)):
            lisse_de(b, F, rng, 'chene', DK * 1.05, lambda s: F.virure(9, H, s) + 0.05 + 0.52 * np.clip((s - F.long + 0.95) / 0.95, 0, 1) ** 1.5, a, z, 0.15, 0.10, -0.07)
    # --- l'étrave et son dragon
    pts = Ch.spline(np.array([(0, -0.15, -6.75), (0, 1.1, -7.16), (0, 2.4, -7.42), (0, 3.5, -7.66), (0, 4.1, -7.92)]), 12)
    poutre(b, 'chene', pts, None, 0.30, 0.44, -Z, DK * 1.15, 0.03, rng, 0.8, scale=np.linspace(1.0, 0.78, 12))
    for sg in (-1, 1):
        P = np.stack([pts[2:] + (sg * 0.1535, 0, 0) + unit(np.cross(X, np.gradient(pts, axis=0)[2:])) * q for q in (-0.13, 0.0, 0.13)], 1)
        frise_libre(b, 1, 'spirales', P if sg > 0 else P[::-1], GRAVE[1], normale=(sg, 0, 0))
    poser_figure(b, 'b_dragon', 'chene', (0.0, 5.32, -8.30), unit((0, -0.06, -1)), UP, 7.6, DK * 1.30, 5200, creux=0.42)
    for sg in (-1, 1):
        boule(b, 'dorure', (sg * 0.142, 5.53, -8.52), 0.050, (0.95, 0.80, 0.42), 8, 6)
    # --- la poupe éventrée, et la queue du dragon
    fragments_poupe(b, rng, 'chene', lambda r, y, g: tints(g, DK * 1.1, 0.09))
    sculpture(b, 'queue', 'chene', (2.62, 1.80, 6.34), X, UP, 0.0, DK * 1.35, 2600, taille=15.0, creux=0.42)
    # --- le pont avant, la cale
    pont_avant(bois, rng, 'chene', CL, barrot=DK * 1.2)
    poutre(bois, 'chene', (-2.92, 2.40, -2.62), (2.92, 2.40, -2.62), 0.13, 0.24, UP, DK * 1.25, 0.02, rng, 0.8)
    for a, z in ((-2.75, -0.12), (0.12, 2.75)):
        frise(bois, 1, 'runes', (a, 2.40, -2.5535), (z, 2.40, -2.5535), Z, 0.17, np.array((0.95, 0.86, 0.66)))
    trou = troue(((-0.9, 4.6, 0.75, 0.9), (1.7, -0.6, 0.6, 0.8), (-2.0, -1.4, 0.5, 0.6)), 3)
    fond(bois, rng, 'chene', CL * 0.92, 0.29, lambda x, z: trou(x, z, 1) is None)
    # --- le mât, sa vergue rompue, sa voile rayée en lambeaux
    tronc_casse(bois, 'chene', [MAT, (1.2, 2.8, -2.0), (1.22, 5.35, -2.03)], 0.20, 0.155, rng, CL, long=0.6)
    for y in (0.35, 1.3, 2.7, 4.2):
        tournage(bois, 'forge', [(0.17, -0.04), (0.205, -0.04), (0.212, 0.0), (0.205, 0.04), (0.17, 0.04)], (1.2, y, -2.0), UP, 12, FER)
    V0, V1 = np.array((-2.35, 4.02, -1.78)), np.array((3.55, 5.16, -1.70))
    tube(bois, 'chene', [V0, (V0 + V1) / 2 + (0, 0.06, 0), V1], (0.060, 0.095, 0.060), 9, tint=CL, rng=rng)
    for j in range(5):
        a = np.linspace(0, 2 * np.pi, 13)
        cord(bois, np.stack([1.2 + 0.24 * np.cos(a), 4.72 + 0.05 * j + 0.05 * np.sin(a), -1.90 + 0.24 * np.sin(a)], 1), 0.018, 5, 0.70)
    f_ = rng.uniform(0, 6.28, 5)

    def toile_(u, w):
        P = V0 + (V1 - V0) * (0.03 + 0.94 * u)[..., None]
        chute = 2.15 + 0.45 * np.sin(3.1 * u + 0.6)
        return P + np.stack([0.10 * np.sin(5 * w + f_[0]) * w, -0.07 - chute * w, 0.10 + 0.62 * np.sin(np.pi * np.clip(w * 0.72, 0, 1)) * (0.45 + 0.55 * np.sin(np.pi * u)) + 0.05 * np.sin(u * 40) * w], -1)

    def trou_(u, w):
        return w > 0.62 + 0.30 * math.sin(9.5 * u + f_[1]) + 0.13 * math.sin(27 * u + f_[2]) or (math.sin(7 * u + f_[3]) + math.sin(9 * w + f_[4] + 5 * u) > 1.52)
    ray = lambda u, w: (np.array((0.80, 0.26, 0.21)) if int(u * 11) % 2 == 0 else np.array((0.97, 0.92, 0.81))) * (1 - 0.18 * w)
    voile_crevee(v, toile_, 44, 16, ray, trou_, rng)
    for q in np.linspace(0.05, 0.95, 12):
        c = V0 + (V1 - V0) * q
        a = np.linspace(0, 2 * np.pi, 9)
        cord(v, np.stack([c[0] + 0 * a, c[1] + 0.11 * np.cos(a), c[2] + 0.11 * np.sin(a)], 1), 0.012, 4, 0.86)
    haubans(bois, [flancs[-1].at(flancs[-1].de(z), 2.45, -0.1) for z in (-0.5, -1.0)], (1.15, 4.75, -2.0), rng, fil=0.020)
    cord(bois, [(1.2, 5.0, -2.05), (0.6, 3.95, -5.2), (0.0, 3.75, -7.45)], 0.020, 5, 0.72)
    # --- les boucliers, au bord
    styles = (('rayons', (RO, BL)), ('parti', (GB, BL)), ('quartiers', (OC, np.array((0.30, 0.28, 0.28)))), ('rayons', (GB, OC)), ('cible', (RO, BL)), ('uni', (OC, OC)), ('parti', (RO, np.array((0.30, 0.28, 0.28)))))
    k = 0
    for c, F in flancs.items():
        for z in np.arange(5.85, -3.2, -0.70):
            k += 1
            if (c > 0 and (z > 4.1 or -0.35 < z < 2.3)) or k in (4, 9, 17):
                continue
            s = F.de(z)
            motif, tons = styles[k % len(styles)]
            bouclier(o, F.at(s, 2.13 + rng.uniform(-0.03, 0.03), 0.10), unit(F.n(s) + UP * 0.22), 0.405, rng, motif, tons, rng.uniform(0, 360))
    for at, n, r_, i in (((3.72, 0.335, 5.35), (1, 0.42, 0.15), 40, 0), ((-3.95, 0.055, 3.25), (0.05, 1, 0.1), 10, 3), ((2.52, 0.36, 6.68), (0.10, 0.35, 1), 200, 2)):
        bouclier(o, at, unit(n), 0.405, rng, *styles[i], r_)
    # --- les rames, l'ancre, la lanterne, des peaux sous le pont
    for a, z in (((-2.72, 0.10, 5.6), (-2.60, 0.16, 2.15)), ((-2.50, 0.12, 5.9), (-2.68, 0.20, 2.45)), ((2.62, 0.10, -0.2), (2.55, 0.14, -2.4))):
        aviron(o, a, z, rng, 'chene', CL * 1.15, (0.62, 0.25, 0.20))
    with sur(o, (4.35, 0.10, -1.25), turn(20) @ turn(0, -82, 0)) as q:
        ancre(q, (0, 0, 0), 1.65, rng, tint=(0.62, 0.52, 0.47))
    chaine(o, [(4.35, 0.06, -1.0), (4.6, 0.03, -0.2), (4.0, 0.03, 0.5), (3.55, 0.25, 0.05)], rng, 0.11, 0.016, (0.60, 0.48, 0.42))
    o.merge(lanterne(1, 2.3, rng), (-0.95, 2.28, -3.2))
    for x, z, a, ton in ((-1.75, -4.1, 20, (0.80, 0.74, 0.70)), (1.35, -4.55, -30, (0.62, 0.55, 0.50))):
        block(o, 'fourrure', (x, 0.10, z), (0.85, 0.09, 1.05), ton, turn(a), 0.035, 0.02, rng, 0.9)
    glene(o, (-1.3, 0.05, 2.9), 0.30, 4, 0.022, 0.72, rng)
    # --- le mât abattu, sa vergue et un lambeau
    with sur(e.partie('mat'), ABATTU[0], turn(ABATTU[1])) as q:
        mat_couche(q, rng, 'chene', CL * 0.95)
        voile_crevee(q, lambda u, w: np.stack([-0.10 - 0.95 * w - 0.10 * np.sin(6 * u), 0.50 * (1 - w) ** 2.2 + 0.035 + 0.05 * np.sin(9 * u + 4 * w) * (1 - w) + 0.02, -1.9 + 2.9 * u + 0.12 * np.sin(5 * w)], -1), 18, 8, ray, lambda u, w: w > 0.72 + 0.26 * math.sin(11 * u), rng)
        for z in (-1.7, -0.4, 0.9):
            cord(q, [(-0.2, 0.42, z), (0.15, 0.53, z + 0.1), (0.42, 0.10, z + 0.25), (0.9, 0.02, z + 0.1)], 0.018, 5, 0.75)
    # --- balanes au pied, oyats
    for c, F in flancs.items():
        s = rng.uniform(0.2, F.long - 1.0, 70)
        if F.breche:
            s = s[(s < F.breche[0]) | (s > F.breche[1])]
        balanes(b, F.at(s, np.abs(rng.normal(0, 0.28, len(s))) + 0.05, 0.030), F.n(s), rng, 0.045)
    herbes_de_dune(p, rng)


# --- 2. La caraque de la guilde --------------------------------------------------------------------------------------------------

def balustre(b, at, h, tint, mat='blanc', r=0.040):
    return tournage(b, mat, [(r * 1.1, 0.0), (r * 1.1, 0.05), (r * 0.55, 0.08), (r * 1.25, h * 0.36), (r * 0.60, h * 0.66), (r * 0.75, h * 0.84), (r * 1.1, h * 0.88), (r * 1.1, h)], at, UP, 7, tint)


def caraque(e):
    b, bois, v, o, p, vb, rng = e.partie('coque'), e.partie('bois'), e.partie('voiles'), e.partie('objets'), e.partie('plantes'), e.partie('verre'), e.rng
    MI, BR = np.array((0.86, 0.77, 0.67)), np.array((0.58, 0.52, 0.49))
    TE, CR, DO = np.array((0.38, 0.57, 0.60)), np.array((0.95, 0.91, 0.81)), np.array((0.95, 0.80, 0.42))
    H = 0.30
    flancs = {c: Flanc(c, breche=BRECHE if c > 0 else None) for c in (1, -1)}

    def choix(r, s, g):
        if r >= 6:
            return ('blanc', tints(g, TE, 0.06)) if g.random() < 0.90 else ('chene', tints(g, MI, 0.06))
        if r == 5:
            return 'blanc', tints(g, CR, 0.04)
        return 'chene', tints(g, MI if g.random() < 0.88 else BR * 1.15, 0.07)
    for c, F in flancs.items():
        border(b, F, rng, choix, H, 0.055, 0.0, (1.9, 3.6), 0.09, verdir(1.0, 0.8), None, 0.025)
        membrures(b, F, rng, 'chene', BR * 1.15, 0.90, 0.15)
        fin = F.long - 0.12
        for y, large, haut, ton, n in ((lambda s: F.virure(2.5, H, s), 0.11, 0.15, BR, 0.030), (lambda s: F.virure(5.0, H, s), 0.12, 0.13, BR, 0.035), (lambda s: F.virure(6.0, H, s), 0.08, 0.065, DO, 0.030)):
            for a, z in ((0.10, F.breche[0] - 0.04), (F.breche[1] + 0.04, fin)) if F.breche else ((0.10, fin),):
                bas = float(y(np.array(a)))
                a_ = max(a, F.de(4.45)) if c > 0 and bas > 1.45 and a < 1 else a
                lisse_de(b, F, rng, 'dorure' if ton is DO else 'chene', ton, y, a_, z, large, haut, n)
        a0 = F.de(4.35) if c > 0 else 0.12
        for a, z in ((a0, F.breche[0] - 0.05), (F.breche[1] + 0.05, fin)) if F.breche else ((a0, fin),):
            lisse_de(b, F, rng, 'blanc', CR, lambda s: F.virure(8, H, s) + 0.05 + 0.58 * np.clip((s - F.long + 0.95) / 0.95, 0, 1) ** 1.5, a, z, 0.20, 0.10, -0.05)
            frise_libre(b, 2, 'losanges', bande_du_flanc(F, a + 0.05, min(z, F.de(-3.1)), lambda s: F.virure(6.0, H, s) + 0.13, lambda s: F.virure(8.0, H, s) - 0.08, 0.012), DORE)
        s = np.linspace(F.de(-4.05), F.de(-5.15), 9) if c > 0 else np.linspace(F.de(-5.15), F.de(-4.05), 9)
        q = np.stack([F.at(s, y, 0.016) for y in np.linspace(3.02, 1.86, 9)], 1)
        signe_sur(b, 2, 'soleil', q, DORE)                                                   # un soleil doré à chaque joue
    # --- l'étrave, le cheval marin doré, le beaupré rompu
    pts = Ch.spline(np.array([(0, -0.15, -6.70), (0, 1.1, -7.10), (0, 2.4, -7.40), (0, 3.4, -7.66)]), 10)
    poutre(b, 'chene', pts, None, 0.32, 0.46, -Z, BR, 0.03, rng, 0.8, scale=np.linspace(1.0, 0.86, 10))
    tournage(b, 'dorure', [(0.0, -0.10), (0.24, -0.08), (0.28, 0.0), (0.20, 0.07), (0.13, 0.12), (0.17, 0.17), (0.0, 0.18)], (0, 3.46, -7.70), unit((0, 1, -0.2)), 14, DO)
    sculpture(b, 'hippocampe', 'dorure', (0.0, 3.58, -7.76), -Z, unit((0, 1, -0.10)), 0.0, DO, 3600, taille=12.5, creux=0.40)
    tronc_casse(bois, 'chene', [(0.50, 2.66, -4.7), (0.42, 3.62, -7.3), (0.36, 4.52, -9.7)], 0.155, 0.105, rng, MI * 0.95, long=0.5)
    for z, y in ((-6.3, 3.26), (-8.2, 3.96)):
        for j in range(4):
            a = np.linspace(0, 2 * np.pi, 13)
            cord(bois, np.stack([0.43 + 0.165 * np.cos(a), y + 0.17 * np.sin(a) + 0.013 * j, np.full(13, z + 0.042 * j)], 1), 0.018, 5, 0.75)
    cord(bois, [(0.40, 4.0, -8.3), (0.1, 3.0, -8.3), (0.0, 1.5, -7.35)], 0.020, 5, 0.72)
    # --- la poupe : un coin du château arrière, sa fenêtre, son fanal
    F1 = Mur(np.array((2.02, 0, 6.47)), np.array((3.20, 0, 6.47)), 1.9)
    for r_ in range(8):
        y = 0.12 + r_ * 0.24
        for x0, x1 in ((2.02 + rng.uniform(-0.10, 0.06), 3.18),) if y < 0.80 or y > 1.62 else ((2.94, 3.18), (2.05, 2.22)):
            planche(b, 'blanc' if y > 0.8 else 'chene', (x0, y, 6.46), (x1, y, 6.46), 0.232, 0.055, Z, tints(rng, TE if y > 0.8 else MI, 0.06), 0.010, rng)
    pal = ((0.95, 0.70, 0.30), (0.55, 0.78, 0.72), (0.90, 0.86, 0.66), (0.78, 0.32, 0.24))
    verriere(b, vb, F1, 0.56, 0.86, 0.70, 0.78, Ogive(0.5), 0.0, rng, lambda x, y: None if math.sin(7 * x + 4 * y) > 0.72 else np.asarray(pal[int(rng.integers(4))]), (0.14, 0.18))
    for x in (2.21, 2.95):
        colonne(b, (x, 0.80, 6.50), 0.92, 0.045, rng, 'dorure', DO, 9, 0.0, 'simple', 0.04, None)
    for y, k in ((0.80, 0.10), (1.72, 0.12)):
        poutre(b, 'blanc', (2.04, y, 6.50), (3.24, y, 6.50), 0.10, k, UP, CR, 0.014, rng, 0.7)
    frise(b, 2, 'pampre', (2.08, 1.84, 6.494), (3.18, 1.84, 6.494), Z, 0.17, DORE)
    for sg, haut in ((-1, 1.4), (1, 1.9)):
        for x in (2.10, 3.02):
            poutre(b, 'chene', (sg * x, 0.0, 6.33), (sg * x, haut + rng.uniform(-0.02, 0.15), 6.33), 0.16, 0.16, Z, BR, 0.016, rng, 0.8, bouts=1)
    for r_ in range(5):
        y = 0.12 + r_ * 0.24
        planche(b, 'blanc' if y > 0.8 else 'chene', (-3.18, y, 6.46), (-2.02 + rng.uniform(-0.12, 0.10), y, 6.46), 0.232, 0.055, Z, tints(rng, TE if y > 0.8 else MI, 0.06), 0.010, rng)
    poutre(b, 'blanc', (-3.24, 1.28, 6.49), (-2.0, 1.28, 6.49), 0.12, 0.10, UP, CR, 0.014, rng, 0.7)
    for x in (-3.05, -2.80, -2.55):
        balustre(b, (x, 1.33, 6.48), 0.42, CR)
    frise(b, 2, 'arcs', (-3.14, 1.06, 6.494), (-2.12, 1.06, 6.494), Z, 0.18, DORE)
    tube(b, 'forge', Ch.spline(np.array([(3.08, 1.75, 6.42), (3.14, 2.70, 6.46), (3.05, 3.22, 6.60), (2.80, 3.36, 6.78), (2.62, 3.26, 6.84)]), 14), (0.036, 0.022), 7, tint=FER)
    b.merge(lanterne(2, 3.3, rng), (2.62, 3.22, 6.84))
    # --- le gaillard d'avant et sa balustrade
    pont_avant(bois, rng, 'chene', MI * 1.02, barrot=BR * 1.1)
    poutre(bois, 'blanc', (-2.95, 2.40, -2.62), (2.95, 2.40, -2.62), 0.13, 0.26, UP, CR, 0.02, rng, 0.8)
    frise(bois, 2, 'arcs', (-2.85, 2.40, -2.5535), (2.85, 2.40, -2.5535), Z, 0.20, DORE)
    lignes = [([np.array((x, 2.50, -2.72)) for x in (-2.85, -1.90, -0.95, 0.0)]), ([np.array((x, 2.50, -2.72)) for x in (2.10, 2.85)])]
    for c, F in flancs.items():
        lignes.append([F.at(s, 2.50, -0.22) * (1, 1, 1) for s in np.linspace(F.de(-2.75), F.long - 1.05, 7)])
    for ligne in lignes:
        for i, q in enumerate(ligne):
            poutre(bois, 'blanc', q, q + UP * 0.92, 0.105, 0.105, Z, tints(rng, CR, 0.03), 0.012, rng, 0.7)
            boule(bois, 'dorure', q + UP * 1.00, 0.062, DO, 9, 6)
            if i + 1 < len(ligne):
                w = ligne[i + 1]
                n = max(1, int(round(np.linalg.norm(w - q) / 0.19)))
                for j in range(1, n):
                    if rng.random() > 0.08:
                        balustre(bois, q + (w - q) * j / n + UP * 0.06, 0.70, tints(rng, CR, 0.04))
                for y, k in ((0.05, 0.07), (0.80, 0.09)):
                    poutre(bois, 'blanc', q + UP * y, w + UP * y, 0.10, k, UP, tints(rng, TE if y > 0.5 else CR, 0.04), 0.012, rng, 0.7)
    trou = troue(((-1.0, 3.9, 0.7, 0.8), (1.6, -0.9, 0.5, 0.7)), 5)
    fond(bois, rng, 'chene', MI * 0.96, 0.30, lambda x, z: trou(x, z, 1) is None)
    # --- le mât, sa hune, son échelle de haubans, sa vergue
    tronc_casse(bois, 'chene', [MAT, (1.2, 2.8, -2.0), (1.2, 5.30, -2.0)], 0.20, 0.145, rng, MI, long=0.5)
    for y in (0.3, 1.5, 2.9):
        tournage(bois, 'forge', [(0.17, -0.04), (0.207, -0.04), (0.214, 0.0), (0.207, 0.04), (0.17, 0.04)], (1.2, y, -2.0), UP, 12, FER)
    h0 = np.array((1.2, 4.32, -2.0))
    tournage(bois, 'chene', [(0.16, -0.30), (0.24, -0.26), (0.54, -0.02), (0.54, 0.03), (0.16, 0.03)], h0, UP, 16, BR)
    for i in range(16):
        a, z = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
        if i in (3, 4):
            continue
        d0, d1 = np.array((math.sin(a), 0, math.cos(a))), np.array((math.sin(z), 0, math.cos(z)))
        quad(bois, 'blanc', h0 + d0 * 0.52 + UP * 0.02, h0 + d1 * 0.52 + UP * 0.02, h0 + d1 * 0.60 + UP * 0.58, h0 + d0 * 0.60 + UP * 0.58, tints(rng, TE if i % 2 else CR, 0.05), two=True)
    a = np.linspace(0, 2 * np.pi, 25)
    for y, k in ((0.10, 0.545), (0.58, 0.615)):
        tube(bois, 'dorure' if y > 0.3 else 'forge', h0 + np.stack([np.sin(a) * k, 0 * a + y, np.cos(a) * k], 1), 0.024, 6, tint=DO if y > 0.3 else FER, caps=False)
    for c, F in flancs.items():
        haubans(bois, [F.at(F.de(z), 2.46, 0.02) for z in (-1.15, -1.75, -2.35)], h0 + (c * 0.35, -0.10, 0.0), rng, 0.36, 0.022)
    cord(bois, [h0 + UP * 0.9, (0.6, 4.15, -5.4), (0.05, 3.45, -7.5)], 0.022, 5, 0.72)
    with sur(v, (1.2, 5.22, -2.0)) as q:
        fanion(q, (0, 0, 0), unit((-0.86, -0.06, 0.52)), 2.05, 0.62, 2, 'soleil', rng, 'laine', (0.27, 0.45, 0.54), DORE)
    V0, V1 = np.array((-1.95, 3.52, -1.72)), np.array((4.55, 4.06, -1.72))
    tube(bois, 'chene', [V0, (V0 + V1) / 2 + (0, 0.05, 0), V1], (0.060, 0.100, 0.060), 9, tint=MI, rng=rng)
    for j in range(5):
        a = np.linspace(0, 2 * np.pi, 13)
        cord(bois, np.stack([1.2 + 0.25 * np.cos(a), 3.70 + 0.05 * j + 0.06 * np.sin(a), -1.87 + 0.25 * np.sin(a)], 1), 0.018, 5, 0.75)
    f_ = rng.uniform(0, 6.28, 5)
    U0 = V0 + (V1 - V0) * 0.53                                                              # la moitié bâbord est encore ferlée

    def toile_(u, w):
        P = U0 + (V1 - U0) * (0.02 + 0.95 * u)[..., None]
        return P + np.stack([0.06 * np.sin(5 * w + f_[0]) * w, -0.08 - 2.55 * w, 0.12 + 0.50 * np.sin(np.pi * np.clip(w * 0.75, 0, 1)) * (0.4 + 0.6 * np.sin(np.pi * u)) + 0.04 * np.sin(u * 30) * w], -1)
    trou_ = lambda u, w: w > 0.74 + 0.22 * math.sin(8.5 * u + 0.9) + 0.10 * math.sin(25 * u + f_[2]) or (math.sin(8 * u + 2.2) + math.sin(9 * w + 0.6 + 5 * u) > 1.72)

    def ton(u, w):
        x, y = (u - 0.50) * 2.95, (w - 0.40) * 2.55
        d, a = math.hypot(x, y), math.atan2(x, y)
        rayon = abs((a * 12 / (2 * math.pi) + 0.5) % 1 - 0.5)
        dore = d < 0.36 or (0.43 < d < 0.82 and rayon < 0.36 * (1 - (d - 0.43) / 0.42))
        return (np.array((0.90, 0.68, 0.30)) if dore else np.array((0.97, 0.94, 0.85))) * (1 - 0.14 * w)
    voile_crevee(v, toile_, 40, 34, ton, trou_, rng)
    P = V0 + (U0 - V0) * np.linspace(0.03, 0.97, 9)[:, None] + UP * 0.03 + Z * 0.12
    tube(v, 'toile', P, np.array((0.07, 0.15, 0.17, 0.14, 0.17, 0.15, 0.16, 0.17, 0.09)), 9, tint=(0.95, 0.92, 0.83), rng=rng, bump=0.12)
    for q in P[1::2]:
        a = np.linspace(0, 2 * np.pi, 11)
        cord(v, np.stack([q[0] + 0 * a, q[1] - 0.02 + 0.19 * np.cos(a), q[2] - 0.06 + 0.19 * np.sin(a)], 1), 0.013, 4, 0.80)
    # --- la palanquée oubliée au bout de la vergue
    c = np.array((-1.78, 2.86, -1.45))
    with sur(o, c, turn(18) @ turn(0, 6, 5)) as q:
        q.merge(caisse(0.62, 0.42, 0.44, rng, 'chene', MI, 3), (0.05, -0.34, 0.02))
        q.merge(tonneau(0.17, 0.46, 12, 'chene', BR * 1.3, rng=rng), (-0.10, 0.08, 0.05), 30, 80)
        a = np.linspace(0, 2 * np.pi, 13)
        for t in np.linspace(0, np.pi, 7)[:-1]:
            P = np.stack([np.cos(a) * 0.50 * math.cos(t), np.sin(a) * 0.46 - 0.02, np.cos(a) * 0.42 * math.sin(t)], 1)
            cord(q, P, 0.013, 4, 0.80)
        for y in (-0.26, 0.0, 0.24):
            k = math.sqrt(max(0.05, 1 - (y / 0.46) ** 2))
            cord(q, np.stack([np.cos(a) * 0.50 * k, 0 * a + y, np.sin(a) * 0.42 * k], 1), 0.013, 4, 0.80)
    cord(o, [c + UP * 0.44, V0 + (0.12, -0.05, 0.0)], 0.022, 5, 0.75)
    poulie(o, c + UP * 0.52, UP, Z, 2.2, 'chene', BR)
    # --- amphores et rouleau d'étoffe contre le bord, l'ancre dehors
    for x, z, a, k in ((-2.72, 5.35, 82, 1.0), (-2.70, 4.55, 98, 0.95), (-2.55, 5.0, 60, 0.9)):
        with sur(o, (x, 0.05 + 0.115 * k, z), turn(a) @ turn(0, 0, 90)) as q:
            tournage(q, 'terre', [(0.0, -0.36 * k), (0.035 * k, -0.33 * k), (0.105 * k, -0.10 * k), (0.115 * k, 0.06 * k), (0.07 * k, 0.19 * k), (0.035 * k, 0.24 * k), (0.035 * k, 0.33 * k), (0.052 * k, 0.35 * k), (0.03 * k, 0.36 * k)], (0, 0, 0), UP, 13, tints(rng, (0.80, 0.52, 0.40), 0.06), rng)
            for sg in (-1, 1):
                tube(q, 'terre', Ch.spline(np.array([(sg * 0.034 * k, 0.30 * k, 0), (sg * 0.085 * k, 0.29 * k, 0), (sg * 0.090 * k, 0.17 * k, 0)]), 6), 0.011 * k, 5, tint=(0.76, 0.50, 0.38))
    with sur(o, (4.45, 0.10, -2.1), turn(-15) @ turn(0, -82, 0)) as q:
        ancre(q, (0, 0, 0), 1.85, rng, tint=(0.62, 0.54, 0.50))
    chaine(o, [(4.45, 0.06, -1.85), (4.7, 0.03, -0.8), (4.1, 0.03, -0.3), (3.62, 0.60, -0.62), (3.42, 1.55, -0.70)], rng, 0.12, 0.018, (0.60, 0.50, 0.44))
    o.merge(lanterne(2, 1.7, rng), (-0.95, 2.28, -3.2))
    # --- le mât abattu : bagues de cuivre, poulie, un pan de voile
    with sur(e.partie('mat'), ABATTU[0], turn(ABATTU[1])) as q:
        mat_couche(q, rng, 'chene', MI * 0.95, cercles=('laiton', (0.80, 0.72, 0.58)))
        voile_crevee(q, lambda u, w: np.stack([-0.10 - 1.05 * w - 0.10 * np.sin(6 * u), 0.50 * (1 - w) ** 2.2 + 0.035 + 0.05 * np.sin(9 * u + 4 * w) * (1 - w) + 0.02, -2.4 + 3.0 * u + 0.12 * np.sin(5 * w)], -1), 18, 8, lambda u, w: np.array((0.96, 0.92, 0.82)) * (1 - 0.1 * w),
                     lambda u, w: w > 0.74 + 0.24 * math.sin(10 * u), rng)
        for z in (-2.2, -0.9, 0.4):
            cord(q, [(-0.2, 0.42, z), (0.15, 0.53, z + 0.1), (0.42, 0.10, z + 0.25), (0.9, 0.02, z + 0.1)], 0.018, 5, 0.75)
        poulie(q, (0.95, 0.10, 0.55), X, UP, 2.2, 'chene', BR)
    for c, F in flancs.items():
        s = rng.uniform(0.2, F.long - 1.0, 50)
        if F.breche:
            s = s[(s < F.breche[0]) | (s > F.breche[1])]
        balanes(b, F.at(s, np.abs(rng.normal(0, 0.24, len(s))) + 0.05, 0.006), F.n(s), rng, 0.045)
    herbes_de_dune(p, rng)


# --- 3. L'étreinte du kraken -----------------------------------------------------------------------------------------------------

def kraken(e):
    b, bois, k_, v, o, p, rng = e.partie('coque'), e.partie('bois'), e.partie('kraken'), e.partie('voiles'), e.partie('objets'), e.partie('plantes'), e.rng
    FL, SO, SA = np.array((0.88, 0.92, 0.92)), np.array((0.66, 0.72, 0.74)), np.array((0.47, 0.66, 0.68))
    CO, NA = np.array((0.70, 0.36, 0.33)), np.array((0.97, 0.88, 0.80))                       # le corail éteint du dos, la nacre des ventouses
    H = 0.28
    flancs = {c: Flanc(c, breche=BRECHE if c > 0 else None) for c in (1, -1)}

    def choix(r, s, g):
        if r >= 6 and g.random() < 0.45:
            return 'blanc', tints(g, SA, 0.08)
        return 'bois', tints(g, FL if g.random() < 0.75 else SO * 1.08, 0.08)
    for c, F in flancs.items():
        border(b, F, rng, choix, H, 0.050, 0.030, (1.5, 3.0), 0.14, verdir(1.3, 1.1), None, 0.11)
        membrures(b, F, rng, 'bois', SO, 0.78, 0.14, plus=(-0.10, 0.45))
        a0 = F.de(4.35) if c > 0 else 0.12
        for a, z in (((a0, F.breche[0] - 0.05), (F.breche[1] + 0.05, F.de(-3.4))) if F.breche else ((0.12, F.de(1.0)), (F.de(-0.2), F.de(-4.2)))):
            lisse_de(b, F, rng, 'bois', FL, lambda s: F.virure(8, H, s) + 0.12, a, z, 0.17, 0.09, -0.06, bouts=1)
    pts = Ch.spline(np.array([(0, -0.15, -6.75), (0, 1.1, -7.16), (0, 2.4, -7.42), (0, 3.5, -7.62)]), 10)
    poutre(b, 'bois', pts, None, 0.30, 0.42, -Z, SO, 0.03, rng, 0.9, scale=np.linspace(1.0, 0.84, 10), bouts=1)
    sculpture(b, 'leviathan', 'os', (0.0, 3.72, -7.70), unit((0, -0.10, -1)), UP, 0.0, (0.97, 0.94, 0.87), 4200, taille=9.0, creux=0.45)
    fragments_poupe(b, rng, 'bois', lambda r, y, g: tints(g, FL if g.random() < 0.7 else SO, 0.08))
    pont_avant(bois, rng, 'bois', FL, barrot=SO, jag=0.40)
    poutre(bois, 'bois', (-2.92, 2.40, -2.66), (2.92, 2.40, -2.66), 0.13, 0.22, UP, SO, 0.02, rng, 0.9)
    trou = troue(((-1.2, 4.2, 0.9, 1.1), (1.5, 0.4, 0.7, 1.0), (-1.8, -1.2, 0.6, 0.8), (1.2, 5.4, 0.5, 0.7)), 2)
    fond(bois, rng, 'bois', FL * 0.95, 0.28, lambda x, z: trou(x, z, 1) is None)
    tronc_casse(bois, 'bois', [MAT, (1.2, 2.8, -2.0), (1.24, 5.35, -2.04)], 0.20, 0.15, rng, FL * 0.95, long=0.7)
    # --- les bras du kraken
    helice = [(1.2 + 0.36 * math.sin(a), 3.15 + 2.1 * (a - 1.2) / 12.0, -2.0 + 0.36 * math.cos(a)) for a in np.arange(1.2, 13.3, 0.65)]
    axe = np.array((1.2, 0, -2.0))
    bras = (
        ([(-4.15, -0.5, 4.75), (-4.00, 0.8, 4.45), (-3.72, 2.0, 3.85), (-2.95, 2.95, 2.95), (-1.65, 3.30, 2.00), (-0.35, 3.10, 1.25), (0.55, 3.20, 0.95), (0.85, 3.70, 1.05), (0.50, 4.10, 1.30), (0.05, 3.95, 1.35), (0.05, 3.62, 1.22)], 0.42, None),
        ([(2.95, -0.5, -6.75), (2.55, 1.0, -6.35), (2.05, 2.45, -6.0), (1.05, 3.20, -6.25), (-0.15, 3.42, -6.85), (-0.72, 3.10, -7.45), (-0.55, 2.62, -8.05), (0.20, 2.52, -8.25), (0.78, 2.90, -7.80), (0.80, 3.60, -7.10), (0.35, 4.45, -6.80), (-0.20, 5.15, -7.05), (-0.42, 5.45, -7.55), (-0.18, 5.32, -7.95), (0.05, 5.02, -7.80)], 0.40, None),
        ([(4.15, -0.5, -3.55), (3.92, 1.1, -3.25), (3.40, 2.55, -2.85), (2.35, 3.05, -2.05)] + helice + [(1.85, 5.62, -1.75), (2.35, 5.95, -1.85), (2.45, 6.30, -2.15), (2.15, 6.42, -2.35), (1.95, 6.18, -2.30)], 0.38, lambda q: axe * (1, 0, 1) - q * (1, 0, 1) if q[0] < 2.0 and q[1] < 5.45 else np.array((-0.6, -0.5, -0.2))),
        ([(4.30, -0.5, 2.95), (3.98, 1.0, 2.75), (3.55, 2.45, 2.35), (3.28, 3.15, 1.35), (3.30, 2.95, 0.35), (3.62, 2.05, -0.35), (3.88, 0.95, -0.70), (4.25, 0.18, -1.15), (4.85, 0.12, -1.10), (5.15, 0.11, -0.65), (4.95, 0.10, -0.30), (4.65, 0.09, -0.45)], 0.40, None),
        ([(-2.75, -0.5, 7.60), (-2.70, 0.7, 7.25), (-2.62, 1.65, 6.70), (-2.50, 2.02, 6.05), (-2.42, 1.80, 5.45), (-2.50, 1.45, 5.10), (-2.62, 1.55, 4.80), (-2.62, 1.80, 4.95)], 0.34, None),
        ([(-3.95, -0.5, -4.85), (-3.45, 1.0, -4.60), (-2.85, 2.35, -4.45), (-1.85, 3.00, -4.45), (-0.85, 2.95, -4.10), (-0.15, 2.92, -3.40), (0.05, 2.78, -2.75), (-0.10, 2.40, -2.35), (-0.45, 2.25, -2.30), (-0.62, 2.45, -2.42)], 0.36, None))
    for q, r0, vers_ in bras:
        tentacule(k_, q, r0, rng, CO, NA, n=max(44, len(q) * 6), vers_=vers_)
    # --- la voile, prise dans l'étreinte
    f_ = rng.uniform(0, 6.28, 5)
    V0, V1 = np.array((-0.55, 4.55, -1.62)), np.array((3.15, 4.85, -1.66))
    tube(bois, 'bois', [V0 - (0.5, 0.06, 0), (V0 + V1) / 2, V1 + (0.5, 0.05, 0)], (0.055, 0.085, 0.055), 8, tint=FL * 0.9, rng=rng)
    voile_crevee(v, lambda u, w: V0 + (V1 - V0) * u[..., None] + np.stack([0.10 * np.sin(5 * w + f_[0]) * w, -0.05 - 1.75 * w, 0.06 + 0.32 * np.sin(np.pi * w * 0.8) + 0.05 * np.sin(u * 22) * w], -1), 30, 14, lambda u, w: np.array((0.72, 0.84, 0.83)) * (1 - 0.18 * w) * (0.90 if int(u * 8) % 2 else 1.05),
                 lambda u, w: w > 0.60 + 0.34 * math.sin(10 * u + f_[1]) + 0.12 * math.sin(29 * u) or math.sin(9 * u + f_[3]) + math.sin(10 * w + f_[4]) > 1.45, rng)
    # --- la mer a tout pris : coraux, moules, balanes, étoiles
    F, G = flancs[1], flancs[-1]
    for q, k, ton in ((F.at(F.de(2.95), 2.36, -0.10), 0.62, (0.92, 0.50, 0.42)), (G.at(G.de(1.1), 2.36, -0.12), 0.66, (0.95, 0.76, 0.48)), (np.array((-1.7, 2.50, -3.0)), 0.60, (0.52, 0.82, 0.78)), (np.array((2.35, 2.50, -3.25)), 0.55, (0.92, 0.50, 0.42)), (G.at(G.de(-3.2), 2.55, -0.10), 0.50, (0.55, 0.80, 0.78))):
        corail(o, q, k, rng, ton)
        o.lights.append([*(q + UP * 0.45), '58e0cc', 3.6, 1.0, 0.0])
        o.halos.append([*(q + UP * 0.40), '58e0cc', 0.75])
    for c, F in flancs.items():
        s = rng.uniform(0.2, F.long - 1.0, 120)
        if F.breche:
            s = s[(s < F.breche[0]) | (s > F.breche[1])]
        y = np.abs(rng.normal(0, 0.55, len(s))) + 0.05
        y = np.minimum(y, F.reste(s) - 0.15)
        balanes(b, F.at(s, y, 0.030), F.n(s), rng, 0.055)
        for _ in range(9):                                                                  # les moules, en grappes
            s0, y0 = rng.uniform(0.4, F.long - 1.4), rng.uniform(0.15, 0.95)
            if F.breche and F.breche[0] - 0.2 < s0 < F.breche[1] + 0.2:
                continue
            for _ in range(8):
                s1, y1 = s0 + rng.normal(0, 0.13), max(0.05, y0 + rng.normal(0, 0.11))
                boule(b, 'glacis', F.at(s1, y1, 0.035), 0.045, tints(rng, (0.20, 0.26, 0.36), 0.12), 6, 4, 0.55, unit(F.n(s1) + rng.normal(0, 0.5, 3)))
        for _ in range(5):
            s0 = rng.uniform(0.6, F.long - 1.4)
            if not (F.breche and F.breche[0] - 0.2 < s0 < F.breche[1] + 0.2):
                etoile(o, F.at(s0, rng.uniform(0.5, 1.5), 0.045), rng.uniform(0.12, 0.17), rng.uniform(0, 70), F.n(s0), ((0.86, 0.50, 0.34), (0.90, 0.66, 0.40), (0.72, 0.40, 0.50))[int(rng.integers(3))])
    # --- un filet pris au bord, ses flotteurs ; les lanternes de verre
    U, V_ = np.meshgrid(np.linspace(0, 1, 19), np.linspace(0, 1, 13), indexing='ij')
    s = G.de(0.9) + (G.de(-1.9) - G.de(0.9)) * U
    Q = G.at(s, 2.62 - 1.95 * V_ - 0.16 * np.sin(np.pi * U) * V_, 0.06 + 0.05 * np.sin(7 * U) * V_)
    filet_jete(o, Q, (0.42, 0.62, 0.62), 0.92, (), rng)
    for u in (0.08, 0.30, 0.52, 0.74, 0.94):
        boule(o, 'bois', G.at(G.de(0.9) + (G.de(-1.9) - G.de(0.9)) * u, 2.66, 0.02), 0.085, tints(rng, (0.95, 0.66, 0.40), 0.08), 10, 6, 0.8)
    for at, h in (((-0.95, 2.28, -3.2), 0.10), ((-2.78, 3.0, 1.95), 0.45), ((2.80, 3.2, 1.95), 0.55)):
        cord(o, [np.asarray(at, float), np.asarray(at, float) - UP * h], 0.014, 5, 0.9)
        o.merge(lanterne(3, 2.4, rng), np.asarray(at, float) - UP * h)
    # --- le mât abattu, un bras jeté dessus
    with sur(e.partie('mat'), ABATTU[0], turn(ABATTU[1])) as q:
        mat_couche(q, rng, 'bois', FL * 0.95, cercles=('corde', 0.85))
        tentacule(q, [(-0.55, -0.35, 2.35), (-0.45, 0.35, 2.15), (0.0, 0.78, 1.80), (0.42, 0.42, 1.45), (0.35, 0.08, 1.05), (-0.20, 0.06, 0.80)], 0.20, rng, CO, NA, n=40)
        for z in (-3.0, -1.9, -0.6):
            balanes(q, [(0.17 * math.sin(t), 0.27 + 0.20 * math.cos(t), z + rng.normal(0, 0.12)) for t in rng.uniform(-1.2, 1.2, 6)], [(0.6 * math.sin(t), 1, 0) for t in rng.uniform(-1, 1, 6)], rng, 0.05)
        etoile(q, (0.05, 0.52, -2.5), 0.14, 20, UP, (0.86, 0.50, 0.34))
    for at, k, ton in (((4.3, 0.02, 4.6), 0.14, (0.86, 0.50, 0.34)), ((-3.9, 0.02, 1.2), 0.13, (0.72, 0.40, 0.50)), ((1.1, 0.02, 7.6), 0.13, (0.90, 0.66, 0.40))):
        etoile(o, at, k, rng.uniform(0, 70), UP, ton)
    herbes_de_dune(p, rng)


def herbes_de_dune(p, rng, lieux=((3.75, 5.9, 7), (3.9, 3.0, 5), (3.85, -1.9, 6), (2.9, -5.2, 6), (-3.8, 5.6, 7), (-3.9, -3.6, 6), (-2.6, -5.9, 5), (-5.6, 2.9, 5), (-5.3, -4.4, 6))):
    for x, z, n in lieux:
        plantes(p, rng, [(x + rng.normal(0, 0.22), 0.0, z + rng.normal(0, 0.28)) for _ in range(n)], 6, (0.32, 0.62), (0.92, 0.96, 0.84), 3, 0.8)


CHOIX = {
    'numero': 115, 'element': "L'épave", 'boite': (W, 5.6, D),
    'choix': {
        1: {'titre': 'Le drakkar aux boucliers', 'texte': "bordé à clins goudronné, tête de dragon, boucliers peints au bord, voile rayée en lambeaux, ancre de fer", 'fait': drakkar},
        2: {'titre': 'La caraque de la guilde', 'texte': "coque peinte et dorée, cheval marin à la proue, hune et haubans, fenêtre et fanal de poupe, voile au soleil", 'fait': caraque},
        3: {'titre': "L'étreinte du kraken", 'texte': "bois blanchi pris dans des bras géants pétrifiés, coraux qui luisent la nuit, moules, crâne de serpent de mer", 'fait': kraken},
    },
}


def rang(haut=2.0, demi=6.3, cap=33, arriere=-138, plongee=17, nuit=1.0, detail=((0.0, 4.3, -7.9), 1.9, -118, 2, 28), entree=((0.0, 1.9, 1.0), 3.1, 7, 6), gens=(('farmer', 1.0, 8.6, 200, 3, ''),), **k):
    vue = {'scene': 3, 'creux': [-3.4, 3.4, -6.6, 6.6], 'look': [0.0, haut, 0.0], 'lentille': 28, **k}
    gens = [list(q) for q in gens]
    return [(940, [{**vue, 'cap': cap, 'plongee': plongee, 'half': demi, 'large': 1.22, 'gens': gens}, {**vue, 'cap': arriere, 'plongee': plongee - 3, 'half': demi, 'large': 1.04}]),
            (640, [{**vue, 'look': list(entree[0]), 'half': entree[1], 'cap': entree[2], 'plongee': entree[3], 'large': 1.0}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': detail[3], 'lentille': detail[4], 'large': 0.95},
                   {**vue, 'nuit': 1, 'cap': cap - 6, 'plongee': plongee, 'half': demi - 0.2, 'large': 1.2, 'clarte': nuit, 'gens': gens}])]


VUES = {'groupe_haut': 0, 'jeu': {'decor': 'maison:wreck', 'cap': 34, 'plongee': 20}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
