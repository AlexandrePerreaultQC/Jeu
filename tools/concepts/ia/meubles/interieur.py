"""Les pièces où l'on pose les meubles (un bout de mur et de plancher par famille, dans la partie « salle », qui ne va pas dans le jeu), et ce
que les meubles partagent : panneaux de menuisier, matelas, couvertures, rideaux, coussins. Mêmes ateliers que ../batiments et ../village."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../batiments'), os.path.join(HERE, '../village')]

from citadelle import *  # noqa: E402,F401,F403
from e108_rempart import au_sol, dallage  # noqa: E402,F401
from e110_trone import capiton, coussin  # noqa: E402,F401

# Ce que chaque famille met dans une pièce : l'enduit, le bois des poteaux, les lames du sol, le bas du mur.
PIECES = {1: dict(mur=(0.64, 0.66, 0.71), bois=np.array((0.40, 0.38, 0.38)), sol=np.array((0.52, 0.49, 0.48)), bas=(0.50, 0.53, 0.59), frise=('tresse', (0.66, 0.68, 0.74))),
          2: dict(mur=(0.94, 0.87, 0.74), bois=np.array((0.62, 0.50, 0.40)), sol=np.array((0.84, 0.73, 0.60)), bas=np.array((0.80, 0.66, 0.52)), frise=('pampre', DORE)),
          3: dict(mur=(0.93, 0.94, 0.93), bois=np.array((0.78, 0.78, 0.76)), sol=np.array((0.82, 0.82, 0.80)), bas=np.array((0.50, 0.64, 0.66)), frise=('vagues', (0.96, 0.96, 0.94)))}


def plancher(b, x0, x1, z0, z1, rng, tint, large=0.25, y=0.0, mat='chene'):
    """Des lames de bois le long de x, de z0 (le mur) à z1, sur un lit sombre."""
    quad(b, 'crepi', (x0, y + 0.004, z1), (x1, y + 0.004, z1), (x1, y + 0.004, z0), (x0, y + 0.004, z0), (0.13, 0.11, 0.10))
    n, R, C = max(1, int(round((z1 - z0) / large))), [], []
    for j in range(n):
        s = -rng.uniform(0, 1.8)
        while s < x1 - x0:
            l = rng.uniform(1.5, 2.8)
            if min(s + l, x1 - x0) - max(s, 0) > 0.02:
                R.append((max(s, 0), min(s + l, x1 - x0), j * (z1 - z0) / n, (j + 1) * (z1 - z0) / n))
                C.append(tints(rng, tint, 0.09, 0.012))
            s += l
    return paves(b, au_sol(x0, z1, y + 0.010), R, rng.uniform(0, 0.004, len(R)), 0.006, mat, np.array(C), rng, 0.007)


def panneau(b, m, s0, s1, y0, y1, n, rng, tint, cadre=0.07, epais=0.030, mat='chene', champ=None, table=0.012):
    """Un panneau de menuisier contre un mur : son cadre, son creux, sa table en relief. champ : la teinte du milieu."""
    M = np.stack([m.d, UP, m.n], 1)
    w, h, champ = s1 - s0, y1 - y0, np.asarray(tint if champ is None else champ, float)
    for s, y, lw, lh in ((s0 + cadre / 2, (y0 + y1) / 2, cadre, h), (s1 - cadre / 2, (y0 + y1) / 2, cadre, h), ((s0 + s1) / 2, y1 - cadre / 2, w - 2 * cadre, cadre), ((s0 + s1) / 2, y0 + cadre / 2, w - 2 * cadre, cadre)):
        if lh > lw:
            poutre(b, mat, m.at(s, y - lh / 2, n + epais / 2), m.at(s, y + lh / 2, n + epais / 2), lw, epais, m.n, tints(rng, tint, 0.05), 0.006, rng, 0.3)
        else:
            poutre(b, mat, m.at(s - lw / 2, y, n + epais / 2), m.at(s + lw / 2, y, n + epais / 2), lh, epais, m.n, tints(rng, tint, 0.05), 0.006, rng, 0.3)
    block(b, mat, m.at((s0 + s1) / 2, (y0 + y1) / 2, n + epais * 0.18), (w - 2 * cadre, h - 2 * cadre, epais * 0.36), champ * 0.80, M, 0.002)
    if table:
        block(b, mat, m.at((s0 + s1) / 2, (y0 + y1) / 2, n + epais * 0.36), (w - 2 * cadre - 0.05, h - 2 * cadre - 0.05, 2 * table), tints(rng, champ, 0.04), M, 0.010, 0.001, rng, 0.2)
    return b


def piece_(e, fam, x0=-3.6, x1=3.6, z1=4.2, haut=2.75, lampes=(), sol=None):
    """Le bout de pièce derrière un meuble, contre le mur du fond (z = 0). lampes : les x où pend une lanterne. Rend le mur."""
    s, rng, P = e.partie('salle'), np.random.default_rng(40 + fam), PIECES[fam]
    e.finesse, e.pose = 280, False
    m = Mur((x0, 0, 0), (x1, 0, 0), haut)
    L = m.long
    if sol is None:
        plancher(s, x0, x1, 0.0, z1, rng, P['sol'])
    else:
        sol(s, x0, x1, z1, rng)
    if fam == 1:
        crepir(s, m, P['mur'], 'crepi', 0.42, haut, rng, sale=0.25)
        moellons(s, m, 0.0, 0.50, rng, (0.46, 0.25), P['bas'], 'roc', (0.03, 0.08), 0.03, joint=(0.20, 0.21, 0.24))
        for x in np.linspace(0.35, L - 0.35, 5):
            poutre(s, 'chene', m.at(x, 0.46, 0.05), m.at(x, haut, 0.05), 0.20, 0.13, m.n, tints(rng, P['bois'], 0.06), 0.012, rng)
        poutre(s, 'chene', m.at(0, haut - 0.13, 0.08), m.at(L, haut - 0.13, 0.08), 0.26, 0.18, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    elif fam == 2:
        crepir(s, m, P['mur'], 'crepi', 0.95, haut, rng, sale=0.15)
        k = 9
        for i in range(k):
            panneau(s, m, L * i / k + 0.02, L * (i + 1) / k - 0.02, 0.12, 0.98, 0.0, rng, P['bas'], 0.075, 0.035)
        block(s, 'chene', m.at(L / 2, 0.06, 0.03), (L, 0.12, 0.07), P['bas'] * 0.85, None, 0.008)
        poutre(s, 'chene', m.at(0, 1.00, 0.03), m.at(L, 1.00, 0.03), 0.06, 0.09, m.n, P['bas'] * 1.05, 0.012, rng)
        for x in np.linspace(L / k * 1.0, L - L / k * 1.0, 4):
            poutre(s, 'chene', m.at(x, 1.03, 0.03), m.at(x, haut, 0.03), 0.15, 0.08, m.n, tints(rng, P['bois'], 0.06), 0.012, rng)
        poutre(s, 'chene', m.at(0, haut - 0.12, 0.06), m.at(L, haut - 0.12, 0.06), 0.24, 0.14, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    else:
        crepir(s, m, P['mur'], 'crepi', 0.95, haut, rng, sale=0.12)
        n = int(L / 0.19)
        for i in range(n):
            poutre(s, 'blanc', m.at((i + 0.5) * L / n, 0.0, 0.015), m.at((i + 0.5) * L / n, 1.02, 0.015), L / n - 0.006, 0.035, m.n, tints(rng, P['bas'], 0.07), 0.006, rng)
        poutre(s, 'bois', m.at(0, 1.05, 0.03), m.at(L, 1.05, 0.03), 0.07, 0.09, m.n, tints(rng, P['bois'], 0.05), 0.012, rng)
        for x in np.linspace(0.3, L - 0.3, 5):
            poutre(s, 'bois', m.at(x, 1.08, 0.02), m.at(x, haut, 0.02), 0.13, 0.07, m.n, tints(rng, P['bois'], 0.07), 0.012, rng)
        poutre(s, 'bois', m.at(0, haut - 0.12, 0.06), m.at(L, haut - 0.12, 0.06), 0.22, 0.14, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    nom, t = P['frise']
    frise_large(s, fam, nom, m.at(0.0, haut - (0.13 if fam == 1 else 0.12), 0.172 if fam == 1 else 0.132), m.at(L, haut - (0.13 if fam == 1 else 0.12), 0.172 if fam == 1 else 0.132), m.n, 0.17, t, 1.6)
    for x in lampes:
        q = m.at(x - x0, 2.28, 0.0)
        poutre(s, 'forge', q + Z * 0.02, q + Z * 0.34, 0.026, 0.026, UP, FER, 0.004, rng)
        tube(s, 'forge', [q + Z * 0.03 - UP * 0.24, q + Z * 0.14 - UP * 0.10, q + Z * 0.27 - UP * 0.012], 0.010, 6, tint=FER)
        s.merge(lanterne(fam, 1.25, rng), q + Z * 0.33 - UP * 0.015)
    return m


# --- La literie --------------------------------------------------------------------------------------------------------------------------

def matelas(b, large, z0, z1, y0, y1, tint=LIN, rng=None, mat='laine', raies=None):
    """Un matelas de toile bourré de laine : ses flancs ronds, ses capitons, ses raies."""
    n, k = 15, 25
    a = np.linspace(-1, 1, n)
    z = np.linspace(-1, 1, k)
    U, W = np.meshgrid(a, z, indexing='ij')
    g = (1 - np.abs(U) ** 8) ** 0.5 * (1 - np.abs(W) ** 14) ** 0.5
    bosses = 1 - 0.10 * np.exp(-((np.sin(U * math.pi * 1.5)) ** 2 + (np.sin(W * math.pi * 3)) ** 2) / 0.10)
    for sg in (1, -1):
        P = np.stack([U * large / 2, (y0 + y1) / 2 + sg * (y1 - y0) / 2 * g * bosses, (z0 + z1) / 2 + W * (z1 - z0) / 2], -1)
        N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        N = np.where((N[..., 1:2] * sg) < 0, -N, N)
        C = np.broadcast_to(teinte(tint), P.shape) * (0.70 + 0.32 * g[..., None])
        if raies is not None:
            C = np.where((np.floor((U + 1) * 7.0).astype(int) % 2 == 0)[..., None], C, C * np.asarray(raies))
        grid(b, mat, P, np.stack([P[..., 0], P[..., 2]], -1) / np.asarray(TILE[mat]), np.clip(C, 0, 1), N, sg < 0)
    return b


def nappage(x, z0, z1, y, tombe, rng, r=0.06, plis=0.022, n=(41, 25), bosse=0.02, ondes=9.0, libre=0.0):
    """La forme d'une étoffe étalée sur un lit large de 2x, qui retombe de « tombe » des deux côtés : (n0, n1, 3), de gauche à droite puis de z0 à z1.
    libre : de combien le bas s'écarte ; à donner à toile(), entière ou coupée en carreaux."""
    plat, coin = x - r, math.pi / 2 * r
    s = np.concatenate([np.linspace(-(plat + coin + tombe), -(plat + coin), 7)[:-1], np.linspace(-(plat + coin), -plat, 5)[:-1], np.linspace(-plat, plat, n[0] - 20), np.linspace(plat, plat + coin, 5)[1:], np.linspace(plat + coin, plat + coin + tombe, 7)[1:]])
    z = np.linspace(z0, z1, n[1])
    S, ZZ = np.meshgrid(s, z, indexing='ij')
    a, sg = np.abs(S), np.sign(S)
    t = np.clip((a - plat) / coin, 0, 1) * math.pi / 2
    bas = np.clip(a - plat - coin, 0, None)
    X_ = np.where(a <= plat, a, plat + r * np.sin(t))
    Y_ = np.where(a <= plat, y, y - r * (1 - np.cos(t))) - bas
    ph = rng.uniform(0, 6.28, 4)
    k = np.clip(bas / max(tombe, 1e-3), 0, 1)
    onde = np.sin(ZZ * ondes * 2 + ph[0] + sg) + 0.5 * np.sin(ZZ * ondes * 3.7 + ph[1] + 2 * sg)
    X_ = X_ + plis * k ** 0.8 * onde + libre * k
    Y_ = Y_ + bosse * (1 - (np.clip(a / plat, 0, 1)) ** 2) + 0.006 * np.sin(S * 11 + ph[2]) * np.sin(ZZ * 7 + ph[3]) * (1 - k)
    return np.stack([X_ * sg, Y_, ZZ + 0.012 * k * np.sin(ZZ * ondes + ph[3])], -1)


def etaler(b, P, mat, tint, rng=None, galon=None, dessous=None):
    """L'étoffe elle-même, vue de dessus ; galon : (matière, teinte, combien de rangs) sur les deux bords qui pendent."""
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N = np.where((N[len(P) // 2, P.shape[1] // 2] @ UP) < 0, -N, N)
    s, z = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, P.shape[1] // 2], axis=0), axis=1))]), P[0, :, 2]
    uv = np.stack(np.meshgrid(s, z, indexing='ij'), -1) / np.asarray(TILE[mat])
    creux = np.clip(0.94 + 7.0 * (np.abs(P[..., 0]) - np.abs(P[..., 0]).mean(1, keepdims=True)), 0.72, 1.12)
    C = np.clip(np.broadcast_to(teinte(tint), P.shape) * creux[..., None], 0, 1)
    k = galon[2] if galon else 0
    w = lambda q: np.dot(np.cross(q[0, 1] - q[0, 0], q[1, 0] - q[0, 0]), N[len(P) // 2, 2]) < 0
    milieu = slice(k, len(P) - k) if k else slice(None)
    flip = w(P[len(P) // 2:, 2:])
    grid(b, mat, P[milieu], uv[milieu], C[milieu], N[milieu], flip)
    if galon:
        gm, gt, _ = galon
        for q in (slice(0, k + 1), slice(len(P) - k - 1, None)):
            G = np.clip(np.broadcast_to(teinte(gt), P[q].shape) * creux[q][..., None], 0, 1)
            grid(b, gm, P[q], uv[q] * np.asarray(TILE[mat]) / np.asarray(TILE[gm]), G, N[q], flip)
    grid(b, mat, P - N * 0.008, uv, C * (0.55 if dessous is None else 1) * (1 if dessous is None else np.asarray(dessous)), -N, not flip)
    return b


def oreiller(b, at, large, prof, haut, tint, penche=0.0, yaw=0.0, mat='laine', passe=None, rng=None, glands=None):
    """Un oreiller, couché ou appuyé (penche : en degrés, le dos vers -z)."""
    o = Bag()
    coussin(o, (0, 0, 0), large, prof, haut, tint, mat, passe, rng)
    if glands:
        for sx in (-1, 1):
            for sz in (-1, 1):
                q = np.array((sx * large * 0.485, haut * 0.5, sz * prof * 0.485))
                boule(o, 'laiton', q, 0.012, OR, 7, 4)
                tournage(o, 'laine', [(0.006, 0.0), (0.016, 0.02), (0.020, 0.075), (0.0, 0.078)], q + (sx * 0.004, 0, sz * 0.004), unit((sx, -0.6, sz)), 7, glands)
    a, y = math.radians(penche), math.radians(yaw)
    M = np.array(((math.cos(y), 0, math.sin(y)), (0, 1, 0), (-math.sin(y), 0, math.cos(y)))) @ np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    return b.merge(o, at, matrix=M)


def rideau(b, a, z, haut_y, bas_y, dehors, mat, tint, rng, plis=7, ample=0.035, lien=None, serre=0.35, galon=None, n=(45, 15)):
    """Un rideau pendu de a à z (deux points au sol de sa tringle), serré à la hauteur « lien » s'il est noué."""
    a, z, dehors = np.asarray(a, float), np.asarray(z, float), unit(dehors)
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    y = haut_y + (bas_y - haut_y) * v
    w = np.ones_like(y)
    if lien is not None:
        w = 1 - (1 - serre) * np.exp(-((y - lien) / np.where(y > lien, 0.42, 0.26)) ** 2)
    ph = rng.uniform(0, 6.28)
    vague = np.sin(u * plis * 2 * math.pi + ph) + 0.3 * np.sin(u * plis * 4 * math.pi + 2 * ph + v)
    P = a + (z - a) * ((u - 0.5) * w + 0.5)[..., None] + dehors * (ample * (0.55 + 0.45 * v) * vague * (0.7 + 0.5 * w))[..., None]
    P[..., 1] = y + (0.012 * np.cos(u * plis * 2 * math.pi) if lien is None else 0)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N = np.where((N[n[0] // 2, n[1] // 2] @ dehors) < 0, -N, N)
    C = np.clip(teinte(tint) * (0.86 + 0.20 * vague)[..., None], 0, 1)
    uv = np.stack([u * np.linalg.norm(z - a) * 1.8, (haut_y - y)], -1) / np.asarray(TILE[mat])
    flip = np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N[0, 0]) < 0
    grid(b, mat, P, uv, C, N, flip)
    grid(b, mat, P - N * 0.004, uv, C * 0.7, -N, not flip)
    if galon:
        tube(b, 'corde', P[:, -1] + UP * 0.004, 0.010, 6, tint=galon)
    if lien is not None:
        j = int(np.argmin(np.abs(y[0] - lien)))
        c = P[:, j].mean(0)
        d = unit(z - a)
        t = np.linspace(0, 2 * math.pi, 21)
        r1, r2 = np.linalg.norm(P[-1, j] - P[0, j]) / 2 + 0.012, ample * 1.0 + 0.018
        tube(b, 'corde', np.stack([c + d * math.sin(q) * r1 + dehors * math.cos(q) * r2 for q in t]), 0.012, 6, tint=(0.95, 0.74, 0.34) if galon is None else galon, caps=False)
        tournage(b, 'laine', [(0.010, 0.0), (0.026, 0.03), (0.032, 0.13), (0.0, 0.135)], c + dehors * r2 - UP * 0.15, UP, 9, (0.88, 0.66, 0.26) if galon is None else galon)
    return b


VUE = {'scene': 2, 'lentille': 32, 'creux': [-3.8, 3.8, -0.3, 4.4]}


def vue(look, half, large, cap, plongee, **k):
    return {**VUE, 'look': list(look), 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, **k}
