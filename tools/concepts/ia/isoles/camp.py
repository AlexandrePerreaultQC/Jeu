"""Les camps des lieux isolés (116 le campement, 117 le camp de bandits, 118 le bivouac de chasseur) : tentes de peaux, murets de pieux, étendards,
fanions sur leur corde, chariot bâché, coffres, foyers. Repère du jeu : l'entrée vers +z ; ce qui dépasse 20 cm est dans un bloc plein de home_catalog.gd,
le reste (cordes, bannières, poissons à sécher) pend plus haut que les têtes ou colle à ces blocs.
"""
from epave import *  # noqa: F401,F403
from epave import Ch  # noqa: F401
from e84_caisses import ferrures, poignee_de_corde, rouleau_d_etoffe  # noqa: F401
from e87_bois import bois_flotte, corde_de_bois  # noqa: F401
from e87_bois import billot as billot_de_bois  # noqa: F401
from e92_lanternes import torche_1  # noqa: F401
from e92_lanternes import braises, feu  # noqa: F401
from e96_atre import CUIVRE, chaudron  # noqa: F401
from e99_camp import buches_du_feu, cercle_de_pierres, piquet, rabat, tendue, terre_battue, volaille  # noqa: F401
from e99_camp import sur as morceau  # noqa: F401
from e104_taverne import os_courbe  # noqa: F401
from interieur import *  # noqa: F401,F403
from epave import nappe  # noqa: F401  (celle d'atelier.py, réimportée juste avant, a le même nom)

ECORCE = np.array((0.98, 0.94, 0.91))
BOIS_NU = np.array((1.0, 0.93, 0.80))


# --- Pieux et murets -------------------------------------------------------------------------------------------------------------

def pieu(b, at, haut, r, rng, tint=ECORCE, nu=BOIS_NU, penche=(0.0, 0.0), pointe=0.24, mat='ecorce'):
    """Un pieu planté, son écorce, son bout taillé à la hache."""
    at, d = np.asarray(at, float), unit(np.array((penche[0], 1.0, penche[1])))
    p = at + d * (haut - pointe)
    tube(b, mat, [at - d * 0.08, at + d * (haut - pointe) * 0.5, p], (r * 1.06, r, r * 0.95), 8, tint=tints(rng, tint, 0.10), rng=rng, bump=0.05, caps=False)
    tournage(b, 'bois', [(r * 0.99, -0.03), (r * 0.90, 0.02), (r * 0.46, pointe * 0.58), (0.006, pointe)], p, d, 6, tints(rng, nu, 0.07), rng, facettes=True)


def palissade(b, a, z, haut, rng, tint=ECORCE, nu=BOIS_NU, r=(0.055, 0.075), inegal=0.12, lisses=(0.32, 0.78), dedans=None, corde=0.86, penche=0.022, pointe=0.24, un_sur=4, saute=()):
    """Une rangée de pieux pointus de a à z, liés à des perches du côté « dedans ». haut : celui des pointes les plus basses ; saute : [(s0, s1)] sans pieux."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    L_ = np.linalg.norm(z - a)
    d = (z - a) / L_
    n_ = unit(np.cross(d, UP)) if dedans is None else unit(np.asarray(dedans, float))
    s, places = 0.0, []
    while s < L_ - r[0]:
        q = rng.uniform(*r)
        if not any(u < s + q < v for u, v in saute):
            places.append((s + q, q))
        s += 2 * q * rng.uniform(0.98, 1.07)
    for s_, q in places:
        c = d * rng.normal(0, penche) + n_ * rng.normal(0, penche * 0.5)
        pieu(b, a + d * s_, haut + rng.uniform(0, inegal), q, rng, tint, nu, (c[0], c[2]), pointe * rng.uniform(0.85, 1.15))
    for t in lisses:
        y, m = t * haut, r[1] + 0.030
        tube(b, 'ecorce', [a - d * 0.07 + n_ * m + UP * y, (a + z) / 2 + n_ * (m + 0.012) + UP * (y + rng.uniform(-0.03, 0.03)), z + d * 0.07 + n_ * m + UP * y], (0.040, 0.035), 7, tint=tints(rng, tint * 1.05, 0.05), rng=rng)
        for s_, q in places[1::un_sur]:
            ligature(b, a + d * s_ + UP * y, UP, q + 0.012, 0.085, 0.012, corde)
    return places


def pierres_de_lest(b, pts, rng, tint=(0.66, 0.68, 0.72), taille=(0.10, 0.17), mat='roc'):
    """Les pierres qui tiennent le bas d'une toile."""
    for x, z in pts:
        t = rng.uniform(*taille)
        block(b, mat, (x + rng.normal(0, 0.02), t * 0.34, z + rng.normal(0, 0.02)), (t * 1.35, t * 0.95, t), tints(rng, tint, 0.10), turn(rng.uniform(0, 360), rng.uniform(-9, 9), rng.uniform(-9, 9)), t * 0.22, t * 0.06, rng, 0.75)


# --- Étoffes ---------------------------------------------------------------------------------------------------------------------

def etendard(b, haut, sens, large, long, rng, champ, signe_=None, mat='laine', bas='aronde', bandes=None, bord=None, vent=0.16, bois=('chene', FUME), n=(17, 25), traverse=True, boucles=5):
    """Une longue bannière pendue à sa traverse, sa belle face vers sens x haut. haut : le coin du haut contre le mât ; signe_ : (famille, nom, teinte, part de la largeur,
    hauteur de son milieu) ; bandes : (teintes, nombre) ; bas : « aronde », « flamme », « dents » ou « droit »."""
    haut, d = np.asarray(haut, float), unit(np.asarray(sens, float))
    N = unit(np.cross(d, UP))
    f = rng.uniform(0, 6.28, 3)
    fin = {'droit': lambda u: 0 * u, 'aronde': lambda u: 0.20 * (1 - np.abs(2 * u - 1)), 'flamme': lambda u: 0.26 * np.abs(2 * u - 1), 'dents': lambda u: 0.10 * np.abs(((3 * u) % 1) * 2 - 1)}[bas]

    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        vague = vent * ((0.18 + v) * 0.42 * np.sin(5.2 * u + 3.4 * v + f[0]) + 0.16 * v * np.sin(11.0 * u - 5.0 * v + f[1]) + 0.95 * v ** 1.6)
        return haut + d * (large * u + 0.05 * v * np.sin(3.0 * v + f[2]))[..., None] - UP * (long * v * (1 - fin(u)) - 0.012 * np.abs(np.sin(np.pi * u * (boucles - 1))) * (1 - v))[..., None] + N * vague[..., None]
    U, V_ = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    cols = None
    if bandes:
        t, m = bandes
        cols = [tuple(np.asarray(t[int((k + 0.5) / (n[0] - 1) * m) % len(t)], float)) for k in range(n[0] - 1)]
    toile(b, S(U, V_), mat, champ, rayures=cols, ourlet=bord)
    if signe_:
        fam, nom, ton, part, milieu_ = signe_
        dv = part * large / long / 2
        for s, k in ((1, 0.010), (-1, -0.010)):
            u, v = np.meshgrid(np.linspace(0.5 - part / 2, 0.5 + part / 2, 11)[::s], np.linspace(milieu_ - dv, milieu_ + dv, 11), indexing='ij')
            signe_sur(b, fam, nom, S(u, v) + N * k, ton)
    if traverse:
        tube(b, bois[0], [haut - d * 0.10 + UP * 0.045, haut + d * large / 2 + UP * 0.050, haut + d * (large + 0.10) + UP * 0.045], (0.026, 0.022), 8, tint=bois[1], rng=rng)
        for t in np.linspace(0.03, 0.97, boucles):
            a = np.linspace(0, 2 * np.pi, 9)
            c = haut + d * large * t + UP * 0.028
            cord(b, c + np.cos(a)[:, None] * UP * 0.042 + np.sin(a)[:, None] * N * 0.030, 0.008, 5, 0.90)
    return S, N


def guirlande(b, a, z, rng, tons, mou=0.30, pas=0.27, taille=(0.17, 0.25), forme='pointe', mat='laine', corde=0.88):
    """Des fanions sur une corde tendue entre deux points. forme : « pointe », « loque » ou « aronde »."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    L_ = np.linalg.norm(z - a)
    t = np.linspace(0, 1, max(12, int(L_ / 0.16)))
    p = a + (z - a) * t[:, None] - UP * (4 * mou * t * (1 - t))[:, None]
    cord(b, p, 0.010, 5, corde)
    n = int(L_ / pas)
    d = unit((z - a) * (1, 0, 1))
    N = np.cross(d, UP)
    for i in range(n):
        s = (i + 0.5) / n
        c = a + (z - a) * s - UP * 4 * mou * s * (1 - s)
        l, h = taille[0] * rng.uniform(0.85, 1.1), taille[1] * rng.uniform(0.8, 1.15)
        o = rng.normal(0, 0.05) + 0.05
        bas = {'pointe': (0.0, 0.0), 'aronde': (0.46, 0.80), 'loque': (0.30, rng.uniform(0.2, 0.9))}[forme]
        P = np.stack([np.stack([c + d * l * (u - 0.5) * (1 - v * (1 - bas[0] / 0.5) if forme != 'aronde' else 1) - UP * h * v * (1 if forme != 'aronde' else 1 - 0.32 * (1 - abs(2 * u - 1))) + N * (o * v + 0.02 * math.sin(9 * v + i + 5 * u)) for v in (0, 0.5, 1)]) for u in (0, 0.5, 1)])
        toile(b, P, mat, tints(rng, tons[i % len(tons)], 0.05))
    return p


def peaux_cousues(b, S, N, nu, nv, tons, rng, mat='cuir', serre=0.30, points=0.10, fil=(0.96, 0.90, 0.78), dessous=(0.62, 0.54, 0.48), relief=0.016):
    """Une couverture de peaux de plusieurs bêtes, cousues bord à bord, chaque rang recouvrant celui du dessous. S(u, v), N : la forme de la toile (tendue)."""
    U, V_ = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 13), indexing='ij')
    toile(b, S(U, V_) - N * 0.010, mat, dessous)
    X_ = np.array([[(i + (0.5 * (j % 2) if 0 < i < nu else 0) + (rng.uniform(-serre, serre) if 0 < i < nu else 0)) / nu for i in range(nu + 1)] for j in range(nv)])
    X_ = np.clip(np.sort(X_, 1), 0, 1)
    f = rng.uniform(0, 6.28, (nv + 1, nu + 1, 2))
    Yv = lambda j, u: np.clip((j + (0.10 * np.sin(9 * u + f[j, 0, 0]) + 0.06 * np.sin(23 * u + f[j, 0, 1]) if 0 < j < nv else 0)) / nv, 0, 1)
    for j in range(nv):
        for i in range(nu):
            if X_[j, i + 1] - X_[j, i] < 0.02:
                continue
            s, t = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-0.10 if j else 0.0, 1, 6), indexing='ij')
            bord = lambda k, t_: X_[j, k] + (0.012 * np.sin(5 * t_ + f[j, k, 0]) if 0 < k < nu else 0)
            u = bord(i, t) + (bord(i + 1, t) - bord(i, t)) * s
            v0, v1 = Yv(j, u), Yv(j + 1, u)
            v = np.clip(v0 + (v1 - v0) * t, 0, 1)
            c = tints(rng, np.asarray(tons[int(rng.integers(len(tons)))], float), 0.10)
            q = np.exp(-((s - 0.5) / 0.28) ** 2)[..., None]
            P = S(u, v) + N * (relief * np.clip(t, 0, 1) + 0.004 + 0.010 * (1 - (2 * s - 1) ** 2))[..., None]
            C = np.clip(c * (0.92 + 0.14 * q) * (1 - 0.10 * np.clip(t, 0, 1)[..., None]), 0, 1)
            nappe(b, mat, P, np.stack([u, v], -1) * 3.1, C, np.broadcast_to(N, P.shape))
            if i:                                                                           # les points, en travers de la couture
                h = np.linalg.norm(S(X_[j, i], j / nv) - S(X_[j, i], (j + 1) / nv))
                for t_ in np.arange(0.06, 0.97, points / max(h, 0.1)):
                    u_, v_ = float(bord(i, t_)), float(Yv(j, np.float64(X_[j, i])) + t_ / nv)
                    p, e = S(u_, min(v_, 1.0)) + N * (relief * t_ + 0.014), S(min(u_ + 0.01, 1.0), min(v_, 1.0)) - S(u_, min(v_, 1.0))
                    e = unit(e) * 0.030
                    k = 0.35 * (1 if int(t_ * 40) % 2 else -1) * unit(np.cross(N, e)) * 0.030
                    tube(b, 'corde', [p - e + k, p + N * 0.006, p + e - k], 0.0055, 4, tint=fil)
    return S, N


def tente_de_peaux(rng, w=1.08, h=1.93, l=1.46, tons=((0.72, 0.62, 0.54), (0.56, 0.50, 0.47), (0.84, 0.76, 0.66), (0.62, 0.56, 0.54)), bois=ECORCE, grille=(4, 3), tete=('loup', 0.40, 'chene', FUME), rideau_=(0.50, 0.44, 0.41),
                   fourrure=(0.86, 0.85, 0.86), dos=(0.50, 0.49, 0.52), motif=None, mat='cuir', lampe_=1, ouvert=1.0, points=0.10):
    """Une tente à deux pentes couverte de peaux cousues, sa faîtière le long de z, son entrée vers +z. motif : (famille, nom, teinte, part) peint sur les deux pentes."""
    b = Bag()
    for z in (-l, l):
        for sx in (-1, 1):
            o = Z * sx * 0.045
            tube(b, 'ecorce', [np.array((sx * (w + 0.05), -0.05, z)) + o, np.array((sx * w * 0.5, h * 0.5 + 0.01, z)) + o, np.array((-sx * 0.19, h + 0.36, z)) + o], (0.052, 0.046, 0.030), 8, tint=tints(rng, bois, 0.06), rng=rng)
        ligature(b, (0, h + 0.02, z), unit((0.25, 1, 0)), 0.075, 0.13, 0.013, 0.90)
    tube(b, 'ecorce', [(0, h - 0.045, -l - 0.40), (0, h - 0.065, 0), (0, h - 0.045, l + 0.40)], 0.047, 9, tint=tints(rng, bois, 0.05), rng=rng)
    if tete:
        nom, long, mt, ton = tete
        for s in (-1, 1):
            sculpture(b, nom, mt, (0, h - 0.045, s * (l + 0.36)), Z * s, UP, long, ton, 3400, creux=0.45)
            ligature(b, (0, h - 0.05, s * (l + 0.34)), Z, 0.056, 0.10, 0.012, 0.92)
    for sx in (-1, 1):
        z0, z1 = (-l + 0.02, l - 0.02) if sx < 0 else (l - 0.02, -l + 0.02)
        S, N = tendue((sx * 0.030, h + 0.015, z0), (sx * 0.030, h + 0.015, z1), (sx * (w + 0.01), 0.03, z1), (sx * (w + 0.01), 0.03, z0), rng, 0.050, 0.007)
        peaux_cousues(b, S, N, *grille, tons, rng, mat, points=points)
        if motif:
            fam, nom, ton, part = motif
            dv = part * 2 * l / math.hypot(w, h) / 2
            signe_sur(b, fam, nom, morceau(S, N, 0.5 - part / 2, 0.5 + part / 2, 0.52 - dv, 0.52 + dv, (13, 13), 0.034), ton)
        pierres_de_lest(b, [(sx * (w + 0.06), z) for z in np.linspace(-l + 0.12, l - 0.12, 6)], rng)
    q = np.linspace(-l, l, 9)
    tube(b, 'fourrure', np.stack([0 * q, h + 0.030 + 0.006 * np.sin(q * 9), q], 1), (0.050, 0.070, 0.074, 0.066, 0.050), 8, tint=dos, rng=rng, bump=0.10)
    for sg in (-1, 1):
        cartes(b, 'poils', np.stack([0 * q + sg * 0.05, 0 * q + h + 0.03, q], 1), np.array((sg * 0.8, -0.6, 0)), Z, 0.10, (0, 1, 2, 3), np.asarray(fourrure) * 0.9, rng, np.array((sg, 0.7, 0)), 0.15, 2.2)
    tint = np.asarray(rideau_, float)
    rabat(b, -1, l - 0.075, w - 0.05, h - 0.05, 0.02, mat, tint, rng, 0.0 if ouvert < 1.5 else 1.0, bord=('fourrure', dos, 0.022))
    rabat(b, 1, l - 0.070, w - 0.05, h - 0.05, 0.02, mat, tint * 1.05, rng, 1.0 if ouvert else 0.0, 0.56, 4, 0.034, bord=('fourrure', dos, 0.022))
    for sx in (-1, 1):
        rabat(b, sx, -l + 0.06, w - 0.05, h - 0.05, 0.02, mat, tint * 0.95, rng)
    quad(b, 'laine', (-w + 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, -l + 0.08), (-w + 0.08, 0.045, -l + 0.08), (0.58, 0.52, 0.48))
    peau(b, [np.array((0.34, 0.075, z)) for z in (l - 0.14, l * 0.4, -0.25)], [UP] * 3, 0.60, fourrure, dos, rng, 13, 20, pattes=0.12, tombe=0.5)
    if lampe_:
        b.merge(lampe(lampe_, 1.25, rng), (0.12, h - 0.10, l - 0.36))
    return b


# --- Choses du camp --------------------------------------------------------------------------------------------------------------

def coffre(b, at, fam, rng, yaw=0.0, large=1.1, haut=0.60, prof=0.70):
    """Le coffre du camp, fermé, dans les tons de sa famille (dans le jeu, c'est celui de la planche 80)."""
    bois, mt, fer = {1: (np.asarray(FUME) * 1.15, 'forge', FER_CLAIR), 2: (np.array((0.66, 0.24, 0.20)), 'laiton', OR), 3: (np.asarray(DERIVE) * 1.0, 'laiton', BRONZE)}[fam]
    o = Bag()
    hc, w = haut * 0.60, large / 2
    o.merge(caisse(large - 0.02, hc, prof - 0.03, rng, 'chene', bois, 2, 0.003, couvercle=False), (0, 0, 0))
    a = np.radians(np.linspace(-90, 90, 13))
    y, z = hc + 0.006 + np.cos(a) * (haut - hc), np.sin(a) * prof * 0.5
    ny, nz = unit(np.stack([np.cos(a) / (haut - hc), np.sin(a) / (prof * 0.5)], 1)).T
    for k in range(6):
        i = slice(k * 2, k * 2 + 3)
        P = np.stack([np.stack([0 * a[i] + x, y[i], z[i]], 1) for x in (-w, -w / 3, w / 3, w)], 1)
        nappe(o, 'chene', P, np.stack([P[..., 0], np.broadcast_to(a[i][:, None], P.shape[:2]) * 0.35], -1) / 0.6, tints(rng, bois, 0.07), np.stack([0 * P[..., 0], np.repeat(ny[i][:, None], 4, 1), np.repeat(nz[i][:, None], 4, 1)], -1))
    for sx in (-1, 1):
        silhouette(o, 'chene', [(-q * sx, h_) for q, h_ in zip(z, y)][::sx], (sx * (w - 0.015), 0, 0), Z * -sx, UP, 1.0, 0.030, tints(rng, bois * 0.92, 0.04))
        poignee_de_corde(o, (sx * (w + 0.012), hc * 0.62, 0), (sx, 0, 0), 0.20)
    fz = prof * 0.5 + 0.004
    for x in (-w * 0.62, 0.0, w * 0.62):
        p = [(x, 0.03, fz)] + [(x, y_ + 0.004, z_ * 1.012) for y_, z_ in zip(y[::-1], z[::-1])] + [(x, 0.03, -fz)]
        n_ = [Z] + [np.array((0, q, r_)) for q, r_ in zip(ny[::-1], nz[::-1])] + [-Z]
        bande(o, mt, p, n_, 0.055, 0.007, fer)
        rivets(o, [(x, hc * t, fz + 0.007) for t in (0.2, 0.75)], Z, 0.011, mat=mt, tint=np.clip(teinte(fer) * 1.25, 0, 1))
    block(o, mt, (0, hc - 0.05, fz + 0.012), (0.13, 0.15, 0.022), np.clip(teinte(fer) * 1.1, 0, 1), None, 0.012)
    anneau(o, mt, (0, hc - 0.085, fz + 0.036), Z, 0.032, 0.008, np.clip(teinte(fer) * 1.3, 0, 1), 14, 6)
    return b.merge(o, at, yaw)


def foyer(b, at, rng, sorte='roc', tint=(0.60, 0.62, 0.68), r=0.44, n=9, bois=(0.66, 0.62, 0.60), haut=(0.17, 0.24), flamme=0.66, buches_=6):
    """Le feu du camp : son cercle de pierres (« roc », « taille » ou « galet »), ses bûches, ses braises, sa flamme et sa fumée."""
    o = Bag()
    cercle_de_pierres(o, rng, r, n, tint, sorte, haut)
    buches_du_feu(o, rng, r * 0.92, bois, buches_)
    feu(o, (0, 0.13, 0), flamme, 8.0, 2.8, 3.0, (0.7, 4.4))
    return b.merge(o, at)


def cuissot(b, a, z, rng, tint=(0.80, 0.62, 0.46), k=1.0):
    """Un cuissot rôti enfilé sur la broche de a à z, son os qui dépasse."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    m = (a + z) / 2
    tournage(b, 'croute', [(0.0, -0.20 * k), (0.062 * k, -0.19 * k), (0.115 * k, -0.12 * k), (0.135 * k, -0.02 * k), (0.112 * k, 0.08 * k), (0.066 * k, 0.16 * k), (0.034 * k, 0.21 * k), (0.0, 0.22 * k)], m, d, 13, tint, rng)
    tube(b, 'os', [m + d * 0.18 * k, m + d * 0.33 * k], (0.017 * k, 0.015 * k), 7, tint=IVOIRE)
    boule(b, 'os', m + d * 0.345 * k, 0.028 * k, IVOIRE, 8, 5)
    for t in (-0.09, 0.02, 0.12):
        a_ = np.linspace(0, 2 * np.pi, 13)
        m_ = vers(d)
        r_ = float(np.interp(t, (-0.12, -0.02, 0.08, 0.16), (0.118, 0.138, 0.115, 0.070))) * k
        cord(b, np.stack([np.sin(a_) * r_, np.full(13, t * k), np.cos(a_) * r_], 1) @ m_.T + m, 0.0055, 5, 0.95)


def broche(b, at, long, haut, rng, yaw=0.0, fer=('forge', FER_CLAIR), bois=ECORCE):
    """Deux fourches de bois et la broche posée dessus ; rend a, z : ses deux bouts."""
    m = turn(yaw)
    at = np.asarray(at, float)
    bouts = []
    for sx in (-1, 1):
        p = at + m @ np.array((sx * long / 2, 0, 0))
        tube(b, 'ecorce', [p - UP * 0.05, p + UP * haut * 0.86], (0.034, 0.029), 7, tint=tints(rng, bois, 0.06), rng=rng)
        for s in (-1, 1):
            tube(b, 'ecorce', [p + UP * haut * 0.84, p + UP * haut + m @ np.array((0, 0, s * 0.055)), p + UP * (haut + 0.12) + m @ np.array((0, 0, s * 0.085))], (0.026, 0.020, 0.012), 6, tint=tints(rng, bois, 0.06))
        bouts.append(p + UP * (haut + 0.012))
    d = unit(bouts[1] - bouts[0])
    tube(b, fer[0], [bouts[0] - d * 0.14, bouts[1] + d * 0.12, bouts[1] + d * 0.16, bouts[1] + d * 0.17 - UP * 0.13, bouts[1] + d * 0.30 - UP * 0.14], 0.011, 7, tint=fer[1])
    return bouts


def tapis(b, at, long, large, rng, tint, yaw=0.0, mat='brocart', frange=(0.93, 0.88, 0.76)):
    """Un tapis étalé sur la terre battue, un peu ondulé, ses franges aux deux bouts."""
    o = Bag()
    U, V_ = np.meshgrid(np.linspace(-0.5, 0.5, 15), np.linspace(-0.5, 0.5, 9), indexing='ij')
    P = np.stack([U * long, 0.052 + 0.012 * np.sin(U * 11 + V_ * 3) * np.cos(V_ * 7), V_ * large], -1)
    nappe(o, mat, P, P[..., (0, 2)] / 0.62, tint, np.broadcast_to(UP, P.shape))
    for sx in (-1, 1):
        p = np.stack([np.full(13, sx * long / 2), np.full(13, 0.055), np.linspace(-0.5, 0.5, 13) * large], 1)
        cartes(o, 'fetus', p, X * sx, Z, 0.09, (0, 1), frange, rng, UP, 0.10, 1.9)
    return b.merge(o, at, yaw)


def rideau_d_arche(b, forme, z, mat, tint, rng, bandes=None, bord=None, ouvert=0.55, lien=0.46, plis=4, ample=0.032, n=(21, 17)):
    """Les deux pans d'une ouverture en arche, tirés et noués. forme(y) : la demi-largeur libre à cette hauteur ; y va de forme.bas à forme.haut."""
    for sx in (-1, 1):
        U, V_ = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')                               # u : 0 dehors, 1 au milieu
        y = forme.haut - (forme.haut - forme.bas) * V_
        large = np.vectorize(forme)(y)
        s = 1 - ouvert * np.exp(-((V_ - lien) / np.where(V_ < lien, 0.34, 0.55)) ** 2)
        x = large - large * U * s
        P = np.stack([sx * x, y, z + ample * (np.sin(U * plis * 2 * math.pi + 0.6) + 0.3 * np.sin(U * plis * 4 * math.pi + V_ * 2)) * (0.3 + 0.7 * V_)], -1)
        cols = None
        if bandes:
            t, m = bandes
            cols = [tuple(np.asarray(t[int((k + 0.5) / (n[0] - 1) * m) % len(t)], float)) for k in range(n[0] - 1)]
        if sx > 0:
            P, cols = P[::-1], cols[::-1] if cols else None
        toile(b, P, mat, tint, rayures=cols)
        if bord:
            i = -1 if sx < 0 else 0
            tube(b, bord[0], P[i] + Z * 0.004, 0.010, 6, tint=bord[1], caps=False)


def sur_forme(S, dehors, u0=0.0, u1=1.0, v0=0.0, v1=1.0, n=(17, 17), d=0.0):
    """Un morceau d'une étoffe S(u, v), décalé de d vers « dehors » (une direction, vraie au milieu de l'étoffe), même là où elle se plie."""
    U, V_ = np.meshgrid(np.linspace(u0, u1, n[0]), np.linspace(v0, v1, n[1]), indexing='ij')
    e = 2e-3

    def normale(u, v):
        return unit(np.cross(S(np.clip(u + e, 0, 1), v) - S(np.clip(u - e, 0, 1), v), S(u, np.clip(v + e, 0, 1)) - S(u, np.clip(v - e, 0, 1))))
    sens = np.sign(np.dot(normale(np.array(0.5), np.array(0.5)), dehors)) or 1.0
    return S(U, V_) + normale(U, V_) * sens * d


def tapis_orne(b, S, dehors, champ, bordure, or_, rng, long, large, medaillon=(2, 'soleil'), frise_=(2, 'rosettes'), bord=0.16, mat=('brocart', 'laine'), n=(25, 17), franges=(0.93, 0.88, 0.76)):
    """Un tapis de prix posé sur la forme S(u, v), u le long de ses « long » mètres : son champ, sa bordure entre deux galons, son médaillon."""
    toile(b, sur_forme(S, dehors, n=n), mat[0], champ)
    bu, bv = bord / long, bord / large
    for u0, u1, v0, v1, m in ((0, 1, 0, bv, (n[0], 2)), (0, 1, 1 - bv, 1, (n[0], 2)), (0, bu, bv, 1 - bv, (2, n[1])), (1 - bu, 1, bv, 1 - bv, (2, n[1]))):
        toile(b, sur_forme(S, dehors, u0, u1, v0, v1, m, 0.004), mat[1], bordure, dessous=False)
    if frise_:
        for v0, v1 in ((bv * 0.22, bv * 0.78), (1 - bv * 0.78, 1 - bv * 0.22)):
            frise_sur(b, *frise_, sur_forme(S, dehors, 0.02, 0.98, v0, v1, (n[0], 3), 0.008), or_)
        for u0, u1 in ((bu * 0.22, bu * 0.78), (1 - bu * 0.78, 1 - bu * 0.22)):
            q = sur_forme(S, dehors, u0, u1, bv, 1 - bv, (3, n[1]), 0.008)
            frise_sur(b, *frise_, np.swapaxes(q, 0, 1), or_)
    if medaillon:
        k = min(large - 2 * bord, long * 0.6) * 0.92
        signe_sur(b, *medaillon, sur_forme(S, dehors, 0.5 - k / 2 / long, 0.5 + k / 2 / long, 0.5 - k / 2 / large, 0.5 + k / 2 / large, (13, 13), 0.008), or_)
    if franges is not None:
        for u, s in ((0.0, -1), (1.0, 1)):
            v = np.linspace(0.0, 1.0, 13)
            p, q = S(np.full(13, u), v), S(np.full(13, abs(u - 0.02)), v)
            cartes(b, 'fetus', p, unit(p[6] - q[6]), unit(p[-1] - p[0]), 0.09, (0, 1), franges, rng, np.asarray(dehors, float), 0.10, 1.9)
    return S


def tapis_au_sol(b, at, long, large, rng, champ, bordure, or_=DORE, yaw=0.0, y=0.040, **k):
    """Le même tapis, étalé sur la terre, un peu ondulé."""
    m, at, f = turn(yaw), np.asarray(at, float), rng.uniform(0, 6.28, 2)

    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return np.stack([(u - 0.5) * long, y + 0.010 * np.sin(u * 9 + v * 3 + f[0]) * np.cos(v * 6 + f[1]), (v - 0.5) * large], -1) @ m.T + at
    return tapis_orne(b, S, UP, champ, bordure, or_, rng, long, large, **k)


def enseigne_pendue(b, haut, sens, rng, motif, champ, or_=DORE, forme='rond', large=0.58, long=0.62, chaine_=0.24, fer=('forge', FER)):
    """Une enseigne de boutique pendue par deux chaînes, peinte des deux côtés. haut : d'où elle pend ; sens : sa droite, vue de face ; motif : (famille, nom)."""
    haut, d = np.asarray(haut, float), unit(np.asarray(sens, float))
    N = unit(np.cross(d, UP))
    a = np.linspace(0, 2 * np.pi, 21)[:-1]
    pts = {'rond': [(0.5 * math.cos(q), 0.5 * math.sin(q)) for q in a],
           'ecu': [(-0.5, 0.5), (-0.5, -0.05), (-0.40, -0.29), (-0.22, -0.43), (0, -0.5), (0.22, -0.43), (0.40, -0.29), (0.5, -0.05), (0.5, 0.5)],
           'planche': [(-0.5, 0.40), (-0.5, -0.40), (-0.40, -0.5), (0.40, -0.5), (0.5, -0.40), (0.5, 0.40), (0.40, 0.5), (-0.40, 0.5)]}[forme]
    pts = np.array(pts) * (large, long)
    c = haut - UP * (chaine_ + long / 2)
    silhouette(b, 'blanc', pts, c, d, UP, 1.0, 0.040, tints(rng, champ, 0.04))
    p = c + pts[:, :1] * d + pts[:, 1:] * UP
    p = np.vstack([p, p[:1]])
    bande(b, fer[0], p, unit(p - c), 0.062, 0.010, fer[1], caps=False)
    for s in (1, -1):
        signe(b, *motif, c + N * s * 0.0215 + UP * 0.02 * long, N * s, long * 0.74, UP, or_, 0.003)
    y = {'rond': 0.42, 'ecu': 0.5, 'planche': 0.5}[forme]
    for s in (-1, 1):
        q = c + d * s * large * 0.30 + UP * long * y * (0.94 if forme == 'rond' else 1.0)
        chaine(b, q, haut + d * s * large * 0.30, 0.0, 0.040, 0.0052, *fer)


# --- Tentes d'étoffes et flancs de navire ----------------------------------------------------------------------------------------

def feston(b, a, z, bas, dehors, n, tons, long=0.13, mat='laine', galon=DORE):
    """Une bordure en écailles d'étoffe le long de a, z ; bas : vers où elle pend."""
    a, z, bas, N = (np.asarray(q, float) for q in (a, z, unit(np.asarray(bas, float)), unit(np.asarray(dehors, float))))
    for k in range(n):
        u = np.linspace(k / n, (k + 1) / n, 7)
        p = a + (z - a) * u[:, None]
        q = p + bas * (0.035 + long * np.sin(np.pi * np.linspace(0, 1, 7)) ** 0.7)[:, None] + N * 0.012
        toile(b, np.stack([p, q], 1) if np.dot(np.cross(z - a, -bas), N) > 0 else np.stack([p, q], 1)[::-1], mat, np.asarray(tons[k % len(tons)], float))
        if galon is not None:
            tube(b, 'dorure', q, 0.0065, 5, tint=galon, caps=False)


def tente_d_etoffes(rng, w, h, l, mat, tint, bandes=None, pieces=((), ()), mats_=('chene', FUME), pomme=('dorure', DORE), feston_=None, rideau_=('laine', (0.60, 0.20, 0.17), None), motif=None, dedans=(0.50, 0.42, 0.38), lampe_=2, ouvert=1.0,
                    rames=None, creux=0.060, tapis_=(0.52, 0.42, 0.38), lest=(0.66, 0.68, 0.72)):
    """Une tente à deux pentes de toile, rapiécée, sa faîtière le long de z, son entrée vers +z. pieces : par pente, [(u0, u1, v0, v1, matière, teinte, rayures ou None)] ;
    rames : la teinte des pelles, si les montants sont des rames ; feston_ : (teintes, nombre)."""
    b = Bag()
    for z in (-l, l):
        for sx in (-1, 1):
            o = Z * sx * 0.042
            a, c = np.array((sx * (w + 0.05), -0.05, z)) + o, np.array((-sx * 0.20, h + 0.36, z)) + o
            tube(b, mats_[0], [a, c], (0.044, 0.034), 9, tint=tints(rng, mats_[1], 0.05), rng=rng)
            d = unit(c - a)
            if rames is not None:                                                           # la pelle, plate, vue de face
                e = np.array((d[1], -d[0], 0.0))
                p = [c + d * q + e * r for q, r in ((-0.05, 0.034), (0.10, 0.075), (0.46, 0.088), (0.56, 0.062), (0.56, -0.062), (0.46, -0.088), (0.10, -0.075), (-0.05, -0.034))]
                silhouette(b, mats_[0], [(np.dot(q - c, e), np.dot(q - c, d)) for q in p], c, e, d, 1.0, 0.028, tints(rng, rames, 0.05))
            elif pomme:
                boule(b, pomme[0], c + d * 0.045, 0.062, pomme[1], 12, 7)
                tournage(b, pomme[0], [(0.044, -0.03), (0.052, -0.02), (0.052, 0.0), (0.036, 0.012)], c, d, 10, pomme[1])
        ligature(b, (0, h + 0.02, z), unit((0.25, 1, 0)), 0.070, 0.12, 0.012, 0.92)
    tube(b, mats_[0], [(0, h - 0.045, -l - 0.30), (0, h - 0.060, 0), (0, h - 0.045, l + 0.30)], 0.042, 9, tint=tints(rng, mats_[1], 0.04), rng=rng)
    U, V_ = np.meshgrid(np.linspace(0, 1, 43), np.linspace(0, 1, 15), indexing='ij')
    for k, sx in enumerate((-1, 1)):
        z0, z1 = (-l + 0.02, l - 0.02) if sx < 0 else (l - 0.02, -l + 0.02)
        S, N = tendue((sx * 0.030, h + 0.015, z0), (sx * 0.030, h + 0.015, z1), (sx * (w + 0.01), 0.04, z1), (sx * (w + 0.01), 0.04, z0), rng, creux, 0.007)
        cols = None
        if bandes:
            t, m = bandes
            cols = [tuple(np.asarray(t[int((j + 0.5) / 42 * m) % len(t)], float)) for j in range(42)]
        toile(b, S(U, V_), mat, tint, rayures=cols)
        for u0, u1, v0, v1, mt, ton, ray in pieces[k]:
            j = rng.normal(0, 0.012, 4)
            q = lambda u, v, d, u0=u0, u1=u1, v0=v0, v1=v1, j=j: S(u0 + (u1 - u0) * u + j[0] * (1 - v) + j[1] * v, v0 + (v1 - v0) * v + j[2] * (1 - u) + j[3] * u) + N * d
            nu = 13
            uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, 7), indexing='ij')
            rr = [tuple(np.asarray(ray[0][int((i + 0.5) / (nu - 1) * ray[1]) % len(ray[0])], float)) for i in range(nu - 1)] if ray else None
            toile(b, q(uu, vv, 0.012), mt, ton, rayures=rr)
            t = np.linspace(0, 1, 13)
            for a, c, e in ((t, 0 * t, (0, 1)), (t, 0 * t + 1, (0, -1)), (0 * t, t, (1, 0)), (0 * t + 1, t, (-1, 0))):        # ses points, tout autour
                for i in range(0, 13, 1):
                    p = q(np.array(a[i]), np.array(c[i]), 0.016)
                    f = q(np.array(np.clip(a[i] + 0.05 * e[0], 0, 1)), np.array(np.clip(c[i] + 0.05 * e[1], 0, 1)), 0.016) - p
                    f = unit(f) * 0.028
                    tube(b, 'corde', [p - f, p + N * 0.007, p + f], 0.0055, 4, tint=0.95)
        if motif:
            fam, nom, ton, part = motif
            dv = part * 2 * l / math.hypot(w, h) / 2
            signe_sur(b, fam, nom, morceau(S, N, 0.5 - part / 2, 0.5 + part / 2, 0.50 - dv, 0.50 + dv, (13, 13), 0.020), ton)
        bas = unit(np.array((sx * w, -h, 0)))
        if feston_:
            feston(b, (sx * 0.035, h + 0.030, z0), (sx * 0.035, h + 0.030, z1), bas, N, feston_[1], feston_[0])
        for z in (-l + 0.10, 0.0, l - 0.10):
            piquet(b, (sx * (w * 0.99), 0.10, z), (sx * (w + 0.17), 0.0, z), rng, FUME)
        pierres_de_lest(b, [(sx * (w + 0.05), z) for z in (-l * 0.55, l * 0.55)], rng, lest)
    if feston_:
        tube(b, 'dorure', [(0, h + 0.045, -l), (0, h + 0.035, 0), (0, h + 0.045, l)], 0.020, 7, tint=pomme[1] if pomme else DORE)
    mt, ton, ray = rideau_
    for sx in (-1, 1):
        rabat(b, sx, l - 0.072, w - 0.05, h - 0.05, 0.02, mt, np.asarray(ton, float) * (1.0 if sx < 0 else 1.05), rng, ouvert, 0.54, 4, 0.032, bandes=ray, bord=('dorure', DORE, 0.009) if pomme else None, serre=0.30)
        rabat(b, sx, -l + 0.06, w - 0.05, h - 0.05, 0.02, mt, np.asarray(ton, float) * 0.95, rng, bandes=ray)
    quad(b, 'laine', (-w + 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, -l + 0.08), (-w + 0.08, 0.045, -l + 0.08), tapis_)
    if lampe_:
        b.merge(lampe(lampe_, 1.25, rng), (0.10, h - 0.10, l - 0.36))
    return b


def flanc_de_navire(b, m, rng, choix, haut=None, h=0.24, clin=0.030, epais=0.045, manque=0.40, long=(1.4, 3.1), n=0.0, clous=('forge', ROUILLE)):
    """Un mur fait du bordé d'un navire, à clins. choix(r, rng) : (matière, teinte) de la virure r ; manque : la part de planches absentes au dernier rang."""
    haut = haut or m.haut
    rangs_ = int(math.ceil(haut / h - 0.2))
    dehors = unit(m.n - UP * 0.12)
    for r in range(rangs_):
        y, s = (r + 0.5) * h, 0.0
        while s < m.long - 0.05:
            e = min(s + rng.uniform(*long), m.long)
            e = m.long if m.long - e < 0.6 else e
            if not (r == rangs_ - 1 and rng.random() < manque):
                mat, ton = choix(r, rng)
                planche(b, mat, m.at(s + 0.004, y + rng.normal(0, 0.006), n), m.at(e - 0.004, y + rng.normal(0, 0.006), n), h + clin * 1.4, epais, dehors, tints(rng, ton, 0.08), 0.009, rng)
                if clous:
                    q = np.arange(s + 0.10, e - 0.05, 0.42)
                    semis(b, clous[0], np.stack([m.at(t, y - h * 0.40, n + epais / 2 + 0.017) for t in q]), np.broadcast_to(dehors, (len(q), 3)), 0.012, clous[1])
            s = e


def cotes_de_navire(b, m, rng, mat, tint, pas=1.25, monte=0.85, devers=0.26, large=0.12, epais=0.15, n=-0.10, sauf=()):
    """Les membrures derrière ce bordé ; elles montent plus haut que lui et s'ouvrent vers dehors, comme les côtes d'une bête."""
    k = max(2, int(round(m.long / pas)))
    for i in range(k + 1):
        s = min(max(m.long * i / k, large * 0.6), m.long - large * 0.6)
        if i in sauf:
            continue
        up_ = monte * rng.uniform(0.70, 1.15)
        P = np.array([m.at(s, y, n + devers * max(0.0, (y - m.haut * 0.92) / 0.95) ** 1.7) for y in (-0.05, m.haut * 0.5, m.haut * 0.92, m.haut + up_ * 0.35, m.haut + up_ * 0.72, m.haut + up_)])
        poutre(b, mat, P, None, large, epais, m.n, tints(rng, tint, 0.08), 0.012, rng, 0.8, bouts=1, scale=(1.0, 1.0, 1.0, 0.92, 0.78, 0.58))


# --- Le chariot ------------------------------------------------------------------------------------------------------------------

class Arceau:
    """La demi-ellipse d'une bâche : haute de h au-dessus de bas, large de 2 w."""

    def __init__(self, w, bas, haut):
        self.w, self.bas, self.haut = w, bas, haut

    def __call__(self, y):
        return self.w * math.sqrt(max(0.0, 1 - max(0.0, (y - self.bas) / (self.haut - self.bas)) ** 2.4))

    def at(self, a, k=1.0):
        """a : l'angle, de -90 (à gauche) à 90 (à droite)."""
        a = np.radians(np.asarray(a, float))
        return np.stack([np.sin(a) * self.w * k, self.bas + (self.haut - self.bas) * np.clip(np.cos(a), 0, 1) ** (1 / 1.2) * k], -1)


def chariot(rng, long=2.85, demi=0.80, roues=(0.50, 0.42), plancher_=0.52, rive=1.02, haut=1.95, bois=(0.62, 0.50, 0.44), panneau_=(0.40, 0.60, 0.62), cadre=(0.96, 0.92, 0.82), filet=(0.95, 0.80, 0.42), bandes=((0.54, 0.17, 0.16), (0.90, 0.86, 0.77)),
            larges=8, bache=True, embleme=('soleil', DORE), frise_=(2, 'pampre', DORE), fer=('laiton', OR), dedans=True, brancards=False):
    """Un chariot de voyage, sa longueur le long de z, son ouverture vers +z : caisse peinte, roues cerclées, bâche sur ses arceaux."""
    b = Bag()
    B, P_, C_, D_ = (np.asarray(q, float) for q in (bois, panneau_, cadre, filet))
    l = long / 2
    for sx in (-1, 1):                                                                      # les longerons et les roues
        poutre(b, 'chene', (sx * demi * 0.62, plancher_ - 0.09, -l + 0.06), (sx * demi * 0.62, plancher_ - 0.09, l - 0.02), 0.10, 0.13, UP, tints(rng, B, 0.05), 0.012, rng)
        for z, r in ((-l + 0.52, roues[0]), (l - 0.50, roues[1])):
            b.merge(roue(r, 0.07, 10 if r > 0.45 else 8, 0.07, (0.075, 0.24), 'chene', tints(rng, C_ * 0.92, 0.03), fer[1], fer[0], 2, rng), (sx * (demi + 0.17), r, z), 90)
    for z, r in ((-l + 0.52, roues[0]), (l - 0.50, roues[1])):
        poutre(b, 'chene', (-demi - 0.14, r, z), (demi + 0.14, r, z), 0.09, 0.09, UP, tints(rng, B, 0.05), 0.010, rng)
        for sx in (-1, 1):
            block(b, 'chene', (sx * demi * 0.62, (r + plancher_ - 0.15) / 2, z), (0.10, max(0.03, plancher_ - 0.15 - r + 0.08), 0.14), tints(rng, B, 0.05), None, 0.010)
    quad(b, 'chene', (-demi, plancher_, l), (demi, plancher_, l), (demi, plancher_, -l), (-demi, plancher_, -l), B * 0.9, two=True)
    ev = 0.09                                                                               # les ridelles s'évasent
    hr = rive - plancher_
    for sx in (-1, 1):
        m = Mur(np.array((sx * demi, 0, l)) if sx > 0 else np.array((-demi, 0, -l)), np.array((sx * demi, 0, -l)) if sx > 0 else np.array((-demi, 0, l)), hr)
        at = lambda s, y, n_=0.0: np.array((sx * (demi + ev * y / hr + n_), plancher_ + y, (l - s) if sx > 0 else (s - l)))
        n0 = unit((sx, -ev / hr, 0))
        for i in range(4):
            s0, s1 = long * i / 4 + 0.05, long * (i + 1) / 4 - 0.05
            quad(b, 'blanc', at(s0, 0.06), at(s1, 0.06), at(s1, hr - 0.06), at(s0, hr - 0.06), tints(rng, P_, 0.05), two=True)
            for e0, e1, y0, y1 in ((s0, s1, 0.10, 0.10), (s0, s1, hr - 0.115, hr - 0.115)):
                tube(b, 'dorure', [at(e0 + 0.03, y0, 0.006), at(e1 - 0.03, y1, 0.006)], 0.007, 5, tint=D_)
        for i in range(5):
            s = min(max(long * i / 4, 0.035), long - 0.035)
            poutre(b, 'blanc', at(s, -0.03, 0.012), at(s, hr + 0.02, 0.012), 0.075, 0.045, n0, tints(rng, C_, 0.03), 0.010, rng, 0.7)
        for y, k in ((0.02, 0.085), (hr - 0.02, 0.095)):
            poutre(b, 'blanc', at(-0.03, y, 0.018), at(long + 0.03, y, 0.018), 0.055, k, UP, tints(rng, C_, 0.03), 0.012, rng, 0.7)
        if frise_:
            q = [at(0.05, hr * 0.52, 0.030), at(long - 0.05, hr * 0.52, 0.030)]
            planche(b, 'blanc', at(0.02, hr * 0.52, 0.024), at(long - 0.02, hr * 0.52, 0.024), 0.13, 0.016, n0, tints(rng, C_, 0.03), 0.004, rng)
            frise(b, frise_[0], frise_[1], q[0], q[1], n0, 0.105, frise_[2])
    for sz in (-1, 1):                                                                      # l'avant et l'arrière
        for x0, x1 in ((-demi, 0.0), (0.0, demi)):
            quad(b, 'blanc', *(np.array((sz * x, y, sz * (l + 0.004))) for x, y in ((x0 + 0.03, plancher_), (x1 - 0.03, plancher_), (x1 - 0.03, rive - 0.04), (x0 + 0.03, rive - 0.04))), tints(rng, P_ * 0.96, 0.04), two=True)
        for x in (-demi + 0.03, 0.0, demi - 0.03):
            poutre(b, 'blanc', (x, plancher_ - 0.03, sz * (l + 0.018)), (x, rive, sz * (l + 0.018)), 0.075, 0.040, Z * sz, tints(rng, C_, 0.03), 0.008, rng, 0.7)
        poutre(b, 'blanc', (-demi - 0.10, rive - 0.02, sz * (l + 0.022)), (demi + 0.10, rive - 0.02, sz * (l + 0.022)), 0.055, 0.085, UP, tints(rng, C_, 0.03), 0.010, rng, 0.7)
    if bache:
        arc_ = Arceau(demi + ev + 0.045, rive - 0.02, haut)
        t = np.linspace(-l - 0.10, l + 0.16, larges * 3 + 1)
        a = np.linspace(-90, 90, 21)
        cote = np.abs(((t + l) / long * 4 + 1e-6) % 1 - 0.5) * 2                            # 1 sur un arceau, 0 entre deux
        cote[(t < -l) | (t > l)] = 1.0
        G = np.stack([np.concatenate([arc_.at(a, 1 - 0.035 * (1 - c ** 2)) + (0, 0.006 * math.sin(7 * z)), np.full((21, 1), z)], 1) for z, c in zip(t, cote)], 0)
        G[..., 1] += np.interp(t, (-l - 0.10, -l, l, l + 0.16), (-0.03, 0, 0, 0.05))[:, None] * np.cos(np.radians(a)) ** 0.5
        cols = [np.asarray(bandes[int((k + 0.5) / (larges * 3) * larges) % len(bandes)], float) for k in range(larges * 3)]
        toile(b, G, 'laine', 1.0, rayures=cols)
        for i in range(5):                                                                  # les arceaux se devinent, les cordes les tiennent
            z = -l + long * i / 4
            for sx in (-1, 1):
                p = np.append(arc_.at(sx * 88), z)
                cord(b, [p + (sx * 0.012, 0.03, 0), p + (sx * 0.020, -0.05, 0), (sx * (demi + ev * 0.6 + 0.035), rive - 0.17, z)], 0.008, 5, 0.92)
        for sx in (-1, 1):                                                                  # le bord festonné
            for k in range(larges * 2):
                z0, z1 = t[0] + (t[-1] - t[0]) * k / (larges * 2), t[0] + (t[-1] - t[0]) * (k + 1) / (larges * 2)
                u = np.linspace(0, 1, 7)
                x = sx * (arc_.w + 0.012)
                Q = np.stack([np.stack([0 * u + x, 0 * u + arc_.bas + 0.015, z0 + (z1 - z0) * u], 1), np.stack([0 * u + x + sx * 0.012, arc_.bas - 0.028 - 0.060 * np.sin(np.pi * u) ** 0.7, z0 + (z1 - z0) * u], 1)], 1)
                toile(b, Q, 'laine', np.asarray(bandes[(k // 2 + 1) % len(bandes)], float))
                tube(b, 'dorure', Q[:, 1], 0.006, 5, tint=D_, caps=False)
        for z, k in ((t[0], 1.0), (t[-1], 1.0)):
            q = np.concatenate([arc_.at(np.linspace(-90, 90, 25), k), np.full((25, 1), z)], 1)
            q[:, 1] += (0.05 if z > 0 else -0.03) * np.cos(np.radians(np.linspace(-90, 90, 25))) ** 0.5
            tube(b, 'dorure', q, 0.014, 6, tint=D_, caps=False)
        if embleme:
            for sx in (-1, 1):
                a0, a1 = (sx * 16, sx * 78) if sx > 0 else (-16, -78)
                dz = 0.40
                u, v = np.meshgrid(np.linspace(-dz, dz, 11), np.linspace(a0, a1, 11), indexing='ij')
                u = u if sx < 0 else -u
                q = np.stack([np.append(arc_.at(v_, 1.012), z_ - 0.18) for z_, v_ in zip(u.ravel(), v.ravel())]).reshape(11, 11, 3)
                signe_sur(b, 2, embleme[0], q, embleme[1])
        f = Arceau(arc_.w * 0.965, rive, haut - 0.03)
        rideau_d_arche(b, f, l + 0.05, 'laine', bandes[-1], rng, (bandes[::-1], 3), ('dorure', D_))
        q = Arceau(arc_.w * 0.97, rive, haut - 0.03)
        silhouette(b, 'laine', [tuple(q.at(a_)) for a_ in np.linspace(-90, 90, 19)][::-1], (0, 0, -l - 0.06), X, UP, 1.0, 0.012, np.asarray(bandes[-1]) * 0.92)
        if dedans:
            quad(b, 'laine', (-demi, rive - 0.18, l - 0.10), (demi, rive - 0.18, l - 0.10), (demi, rive - 0.18, -l), (-demi, rive - 0.18, -l), (0.30, 0.25, 0.24))
            coussin(b, (0.18, rive - 0.17, l - 0.42), 0.95, 0.50, 0.14, np.asarray(bandes[0]) * 1.1, 'laine')
            coussin(b, (-0.28, rive - 0.08, l - 0.50), 0.42, 0.36, 0.15, (0.92, 0.80, 0.52), 'laine')
            b.merge(lampe(2, 1.2, rng), (-0.10, haut - 0.09, l - 0.24))
    if brancards:
        for sx in (-1, 1):
            tube(b, 'chene', Ch.spline(np.array([(sx * 0.34, plancher_ - 0.12, l), (sx * 0.36, 0.30, l + 0.55), (sx * 0.30, 0.10, l + 1.35)]), 10), (0.036, 0.032, 0.024), 8, tint=B)
    return b


# --- Les outils de la chasse -----------------------------------------------------------------------------------------------------

def arc(b, at, haut, ventre, long, rng, tint=(0.80, 0.66, 0.52), corde_=0.95):
    """Un arc bandé : at au milieu de sa poignée, « haut » le long de l'arc, « ventre » du côté opposé à la corde."""
    at, h, v = np.asarray(at, float), unit(np.asarray(haut, float)), unit(np.asarray(ventre, float))
    t = np.linspace(-1, 1, 17)
    p = at + h * (t * long / 2)[:, None] - v * (0.17 * long * np.abs(t) ** 1.9 - 0.050 * long * np.clip(np.abs(t) - 0.80, 0, 1) * 5 * 0.4)[:, None]
    tube(b, 'chene', p, 0.017 * (1 - 0.55 * np.abs(t) ** 1.5) + 0.003, 7, tint=tint, rng=rng)
    tube(b, 'cuir', [at - h * 0.075, at + h * 0.075], 0.021, 8, tint=(0.56, 0.42, 0.34))
    cord(b, [p[1], p[-2]], 0.0035, 4, corde_)


def carquois(b, at, haut, rng, tint=(0.62, 0.46, 0.36), n=7, plumes=((0.93, 0.92, 0.88), (0.62, 0.66, 0.72)), k=1.0):
    """Un carquois de cuir plein de flèches ; at : son fond."""
    at, h = np.asarray(at, float), unit(np.asarray(haut, float))
    tournage(b, 'cuir', [(0.0, 0.0), (0.046 * k, 0.004), (0.050 * k, 0.03 * k), (0.060 * k, 0.40 * k), (0.066 * k, 0.52 * k), (0.056 * k, 0.525 * k), (0.052 * k, 0.44 * k), (0.0, 0.43 * k)], at, h, 12, tint, rng)
    for y in (0.07, 0.30, 0.49):
        tournage(b, 'basane', [(0.052 * k, (y - 0.014) * k), (0.068 * k, (y - 0.012) * k), (0.068 * k, (y + 0.012) * k), (0.052 * k, (y + 0.014) * k)], at, h, 12, np.asarray(tint) * 0.72)
    m = vers(h)
    for i in range(n):
        a = 2 * math.pi * i / n + 0.3
        q = np.array((math.sin(a) * 0.034, 0, math.cos(a) * 0.034)) * k * (1 if i else 0)
        d = unit(m @ np.array((q[0] * 1.6 + rng.normal(0, 0.02), 1.0, q[2] * 1.6 + rng.normal(0, 0.02))))
        p0 = at + m @ (q + np.array((0, 0.40 * k, 0)))
        l = rng.uniform(0.33, 0.42) * k
        tube(b, 'chene', [p0, p0 + d * l], 0.0048 * k, 5, tint=(0.92, 0.82, 0.68))
        e1 = unit(np.cross(d, (0.3, 0.1, 1)))
        for j in range(3):
            w = math.cos(j * 2.094) * e1 + math.sin(j * 2.094) * np.cross(d, e1)
            z0, z1 = p0 + d * (l - 0.115 * k), p0 + d * (l - 0.012 * k)
            quad(b, 'laine', z0, z0 + w * 0.020 * k + d * 0.018 * k, z1 + w * 0.022 * k, z1, plumes[(i + (j == 0)) % 2], two=True)


def mat_spirale(b, at, r, h, tons, pas=0.62, mat='blanc', n=4):
    """Un mât peint en spirale : tons, deux teintes ou plus."""
    at = np.asarray(at, float)
    m = len(tons)
    y = np.linspace(0, h, max(12, int(h / pas * 10)))
    for k, ton in enumerate(tons):
        w = np.linspace(k / m, (k + 1) / m, n) * 2 * np.pi
        A = y[:, None] * 2 * np.pi / pas + w[None]
        N = np.stack([np.sin(A), 0 * A, np.cos(A)], -1)
        P = at + N * (r * np.interp(y / h, (0, 1), (1.0, 0.78)))[:, None, None] + np.stack([0 * A, np.broadcast_to(y[:, None], A.shape), 0 * A], -1)
        nappe(b, mat, P, np.stack([A * r, P[..., 1]], -1) / 0.6, ton, N)


def touffes(b, rng, lieux, cases=(6, 0, 4), haut=(0.20, 0.42), tint=(0.88, 0.95, 0.80)):
    """Des herbes au pied des murets et des tentes. lieux : [(x, z, combien)]."""
    for x, z, n in lieux:
        plantes(b, rng, [(x + rng.normal(0, 0.10), 0.0, z + rng.normal(0, 0.14)) for _ in range(n)], int(cases[int(rng.integers(len(cases)))]), haut, tint, 2, 0.8)


# --- Crânes, cages et ronces : les repaires des hors-la-loi et des bêtes ---------------------------------------------------------

def crane_cornu(b, at, avant, haut, long, rng, os_=IVOIRE, corne_=((0.46, 0.40, 0.37), (0.86, 0.80, 0.72)), sorte='belier', grand=1.0, triangles=4700):
    """Le crâne d'une bête à cornes ; at : sa nuque ; avant : vers son nez ; long : de l'un à l'autre. sorte : « belier » (cornes en volute) ou « taureau » (en croissant)."""
    at, f = np.asarray(at, float), unit(avant)
    u = unit(np.asarray(haut, float) - f * np.dot(haut, f))
    m = np.stack([f, u, np.cross(f, u)], 1)
    sculpture(b, 'cornu', 'os', at, avant, haut, long, os_, triangles, creux=0.42, grain=1.6)
    q = np.linspace(0, 1, 70)
    for w in (-1, 1):
        pied = np.array((-0.172, 0.207, 0.170))
        if sorte == 'belier':
            a, R = np.radians(60 + 385 * q), (0.34 - 0.20 * q) * grand
            c = pied - np.array((math.cos(a[0]), math.sin(a[0]), 0)) * R[0]
            p = np.stack([c[0] + np.cos(a) * R, c[1] + np.sin(a) * R, pied[2] + 0.46 * grand * q ** 0.85], 1)
            r = (0.118 * (1 - q) ** 0.70 + 0.008) * grand * (1 + 0.075 * np.cos(2 * np.pi * 21 * q ** 0.85) * (1 - q))
        else:
            p = Ch.spline(pied + np.array(((0, 0, 0), (-0.02, 0.05, 0.24), (0.03, 0.13, 0.50), (0.16, 0.30, 0.66), (0.34, 0.52, 0.62))) * grand, 70)
            r = (0.092 * (1 - q) ** 0.62 + 0.006) * grand * (1 + 0.05 * np.cos(2 * np.pi * 14 * q) * (q < 0.42))
        ton = mix(np.asarray(corne_[0]), np.asarray(corne_[1]), np.clip((q[:, None] - 0.45) / 0.55, 0, 1))
        tube(b, 'os', at + (p * (1, 1, w)) @ m.T * long, r * long, 10, tint=ton, rng=rng)
    return m


def os_long(b, a, z, r, tint=IVOIRE):
    """Un os de patte, renflé aux deux bouts."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    s = unit(np.cross(d, UP if abs(d[1]) < 0.9 else X))
    tube(b, 'os', [a, a + (z - a) * 0.12, a + (z - a) * 0.5, a + (z - a) * 0.88, z], (r * 1.25, r * 0.80, r * 0.62, r * 0.80, r * 1.25), 7, tint=tint)
    for q in (a, z):
        for w in (-1, 1):
            boule(b, 'os', q + s * w * r * 0.75, r * 0.95, tint, 7, 4)


def pendeloque(b, haut, long, rng, os_=IVOIRE, plumes=((0.34, 0.35, 0.40), (0.86, 0.85, 0.82))):
    """Ce qui cliquette au vent : une corde, des os en travers, une dent, deux plumes."""
    haut = np.asarray(haut, float)
    cord(b, [haut, haut - UP * long * 0.5 + X * rng.normal(0, 0.01), haut - UP * long], 0.007, 4, 0.80)
    for t in np.linspace(0.30, 0.92, max(2, int(long / 0.16))):
        a, l = rng.uniform(0, 6.28), rng.uniform(0.07, 0.12)
        d = np.array((math.cos(a), rng.normal(0, 0.2), math.sin(a)))
        os_long(b, haut - UP * long * t - d * l, haut - UP * long * t + d * l, 0.014, tints(rng, os_, 0.06))
    for w in (-1, 1):
        p = haut - UP * long + X * w * 0.012
        d = unit(np.array((w * 0.30, -1, rng.normal(0, 0.2))))
        s = unit(np.cross(d, Z))
        quad(b, 'laine', p - s * 0.004, p + s * 0.004, p + d * 0.20 + s * 0.022, p + d * 0.20 - s * 0.022, plumes[int(rng.integers(2))], two=True)
        quad(b, 'laine', p + d * 0.20 - s * 0.022, p + d * 0.20 + s * 0.022, p + d * 0.29 + s * 0.003, p + d * 0.29 - s * 0.003, plumes[0], two=True)


def cage(b, haut, r, h, rng, fer=('forge', (0.60, 0.50, 0.45)), n=11, penche=(0.05, 0.03), corbeau=True):
    """Une cage de fer pendue à sa chaîne, sa porte ouverte, un oiseau dessus. haut : son crochet ; h : de lui au fond."""
    mt, ton = fer
    m = vers(unit((penche[0], 1, penche[1])), Z)
    with sur(b, haut, m) as o:
        anneau(o, mt, (0, -0.05, 0), Z, 0.045, 0.010, ton, 14, 6)
        for i in range(n):
            if i in (2, 3):
                continue
            a = 2 * math.pi * i / n
            d = np.array((math.sin(a), 0, math.cos(a)))
            tube(o, mt, Ch.spline(np.array([d * 0.02 - UP * 0.09, d * r * 0.62 - UP * 0.15, d * r * 0.98 - UP * 0.34, d * r - UP * h * 0.65, d * r * 0.96 - UP * h]), 11), 0.0095, 5, tint=tints(rng, ton, 0.06))
        for y, k in ((0.34, 1.0), (0.34 + (h - 0.34) * 0.5, 1.02), (h, 0.98)):
            a = np.linspace(0, 2 * np.pi, 25)
            bande(o, mt, np.stack([np.sin(a) * r * k, 0 * a - y, np.cos(a) * r * k], 1), np.stack([np.sin(a), 0 * a, np.cos(a)], 1), 0.038, 0.010, ton, caps=False)
        tournage(o, 'chene', [(0.0, -h - 0.03), (r * 0.97, -h - 0.03), (r * 0.97, -h), (0.0, -h)], cotes=16, tint=(0.60, 0.54, 0.50), rng=rng)
        cartes(o, 'fetus', [(math.sin(t) * r * 0.6, -h, math.cos(t) * r * 0.6) for t in np.linspace(0, 6.0, 9)], UP * 0.5, X, 0.16, (0, 1), (0.90, 0.82, 0.62), rng, UP, 0.8, 1.8)
        a = 2 * math.pi * 3.6 / n                                                           # la porte, qui bat
        p = np.array((math.sin(a), 0, math.cos(a))) * r
        d = unit(p * 0.9 + np.cross(UP, p) * 0.5)
        for t in (0.02, 0.5, 0.98):
            tube(o, mt, [p + d * 0.30 * r / 0.36 * t - UP * 0.42, p + d * 0.30 * r / 0.36 * t - UP * (h - 0.06)], 0.0090, 5, tint=ton)
        for y in (0.42, h - 0.06):
            tube(o, mt, [p - UP * y, p + d * 0.30 * r / 0.36 - UP * y], 0.0100, 5, tint=ton)
        if corbeau:
            sculpture(o, 'corbeau', 'laine', (r * 0.30, -0.165, r * 0.35), unit((0.6, 0, 0.8)), UP, 0.0, (0.30, 0.32, 0.38), 1800, taille=3.0, creux=0.55)


def ronces(b, m, s0, s1, rng, n=6, haut=1.0, tige=(0.66, 0.46, 0.43), feuille=(0.62, 0.72, 0.50), nu=0.20):
    """Des ronces au pied d'un mur : leurs tiges en arceaux, leurs épines, leurs feuilles."""
    for _ in range(n):
        s, l, h = rng.uniform(s0, s1), rng.uniform(0.35, 0.80) * rng.choice((-1, 1)), haut * rng.uniform(0.55, 1.0)
        P = Ch.spline(np.stack([m.at(s, -0.03, nu + 0.02), m.at(s + l * 0.25, h * 0.80, nu + 0.06), m.at(s + l * 0.65, h, nu + 0.14), m.at(s + l * 1.05, h * 0.55, nu + 0.22), m.at(s + l * 1.2, h * 0.16, nu + 0.24)]), 22)
        tube(b, 'ecorce', P, (0.015, 0.012, 0.005), 5, tint=tints(rng, tige, 0.10))
        for i in range(1, 21):
            d, a = unit(P[i + 1] - P[i - 1]), rng.uniform(0, 6.28)
            c = unit(np.cross(d, m.n + 0.01))
            o = c * math.cos(a) + np.cross(d, c) * math.sin(a)
            v = np.array((P[i] - d * 0.012, P[i] + d * 0.012, P[i] + np.cross(d, o) * 0.007, P[i] + o * 0.040 - d * 0.010))
            b.add('chene', v, ((0, 1, 3), (1, 2, 3), (2, 0, 3), (1, 0, 3), (2, 1, 3), (0, 2, 3)), v[:, :2], (0.80, 0.66, 0.54))
        plantes(b, rng, P[[4, 8, 11, 15]] - UP * 0.10, 2, (0.24, 0.40), feuille, 2, 1.0, 0.14, 0.5, mat='broussaille', colonnes=2)
