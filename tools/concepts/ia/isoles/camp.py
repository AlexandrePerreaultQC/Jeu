"""Les camps des lieux isolés (116 le campement, 117 le camp de bandits, 118 le bivouac de chasseur) : tentes de peaux, murets de pieux, étendards,
fanions sur leur corde, chariot bâché, coffres, foyers. Repère du jeu : l'entrée vers +z ; ce qui dépasse 20 cm est dans un bloc plein de home_catalog.gd,
le reste (cordes, bannières, poissons à sécher) pend plus haut que les têtes ou colle à ces blocs.
"""
from epave import *  # noqa: F401,F403
from epave import Ch  # noqa: F401
from e84_caisses import ferrures, poignee_de_corde, rouleau_d_etoffe  # noqa: F401
from e87_bois import bois_flotte, corde_de_bois  # noqa: F401
from e87_bois import billot as billot_de_bois  # noqa: F401
from e92_lanternes import braises, feu  # noqa: F401
from e96_atre import CUIVRE, chaudron  # noqa: F401
from e99_camp import buches_du_feu, cercle_de_pierres, piquet, rabat, tendue, terre_battue, volaille  # noqa: F401
from e99_camp import sur as morceau  # noqa: F401
from e104_taverne import os_courbe  # noqa: F401
from interieur import *  # noqa: F401,F403

ECORCE = np.array((0.66, 0.62, 0.60))
BOIS_NU = np.array((0.94, 0.85, 0.72))


# --- Pieux et murets -------------------------------------------------------------------------------------------------------------

def pieu(b, at, haut, r, rng, tint=ECORCE, nu=BOIS_NU, penche=(0.0, 0.0), pointe=0.24, mat='ecorce'):
    """Un pieu planté, son écorce, son bout taillé à la hache."""
    at, d = np.asarray(at, float), unit(np.array((penche[0], 1.0, penche[1])))
    p = at + d * (haut - pointe)
    tube(b, mat, [at - d * 0.08, at + d * (haut - pointe) * 0.5, p], (r * 1.06, r, r * 0.95), 8, tint=tints(rng, tint, 0.10), rng=rng, bump=0.05, caps=False)
    tournage(b, 'chene', [(r * 0.99, -0.03), (r * 0.90, 0.02), (r * 0.46, pointe * 0.58), (0.006, pointe)], p, d, 6, tints(rng, nu, 0.07), rng, facettes=True)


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


def peaux_cousues(b, S, N, nu, nv, tons, rng, mat='cuir', serre=0.30, points=0.10, fil=(0.96, 0.90, 0.78), dessous=(0.26, 0.23, 0.21), relief=0.016):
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
                   fourrure=(0.86, 0.85, 0.86), dos=(0.50, 0.49, 0.52), motif=None, mat='cuir', lampe_=1, ouvert=1.0):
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
        peaux_cousues(b, S, N, *grille, tons, rng, mat)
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
    quad(b, 'laine', (-w + 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, l - 0.08), (w - 0.08, 0.045, -l + 0.08), (-w + 0.08, 0.045, -l + 0.08), (0.34, 0.31, 0.30))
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


