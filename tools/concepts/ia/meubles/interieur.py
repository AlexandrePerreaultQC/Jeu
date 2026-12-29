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
          2: dict(mur=(0.86, 0.83, 0.77), bois=np.array((0.62, 0.50, 0.40)), sol=np.array((0.84, 0.73, 0.60)), bas=np.array((0.80, 0.66, 0.52)), frise=('pampre', DORE)),
          3: dict(mur=(0.78, 0.81, 0.83), bois=np.array((0.74, 0.74, 0.73)), sol=np.array((0.76, 0.77, 0.77)), bas=np.array((0.58, 0.67, 0.70)), frise=('vagues', (0.96, 0.96, 0.94)))}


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
                C.append(tints(rng, tint, 0.055, 0.010))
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


def lampe(fam, k, rng):
    """La lanterne de la famille, avec dedans une vraie flamme : à l'intérieur, sa lumière reste chaude même sous le verre de mer."""
    o = lanterne(fam, k, rng)
    if fam == 3:
        for h in o.halos:
            h[3] = 'cfe6d0'
        for l in o.lights:
            l[3], l[5] = 'ffc488', l[5] * 0.8
        for q in o.pools:
            q[3] = 'ffc488'
    return o


def piece_(e, fam, x0=-5.4, x1=5.0, z1=4.6, haut=2.75, lampes=(), sol=None, poteaux=(-4.6, -2.9, -1.45, 1.45, 2.9, 4.4), zm=0.0):
    """Le bout de pièce derrière un meuble, contre le mur du fond (z = zm). lampes : les x où pend une lanterne. Rend le mur."""
    s, rng, P = e.partie('salle'), np.random.default_rng(40 + fam), PIECES[fam]
    e.finesse, e.pose = 280, False
    m = Mur((x0, 0, zm), (x1, 0, zm), haut)
    L = m.long
    if sol is None:
        plancher(s, x0, x1, zm, z1, rng, P['sol'])
    else:
        sol(s, x0, x1, z1, rng)
    if fam == 1:
        crepir(s, m, P['mur'], 'crepi', 0.42, haut, rng, sale=0.25)
        moellons(s, m, 0.0, 0.50, rng, (0.46, 0.25), P['bas'], 'roc', (0.03, 0.08), 0.03, joint=(0.20, 0.21, 0.24))
        for x in np.array(poteaux) - x0:
            poutre(s, 'chene', m.at(x, 0.46, 0.05), m.at(x, haut, 0.05), 0.20, 0.13, m.n, tints(rng, P['bois'], 0.06), 0.012, rng)
        poutre(s, 'chene', m.at(0, haut - 0.13, 0.08), m.at(L, haut - 0.13, 0.08), 0.26, 0.18, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    elif fam == 2:
        crepir(s, m, P['mur'], 'crepi', 0.95, haut, rng, sale=0.15)
        k = 13
        block(s, 'chene', m.at(L / 2, 0.55, -0.01), (L, 1.0, 0.03), P['bas'] * 0.5, None, 0.002)
        for i in range(k):
            panneau(s, m, L * i / k + 0.02, L * (i + 1) / k - 0.02, 0.12, 0.98, 0.0, rng, P['bas'], 0.075, 0.035)
        block(s, 'chene', m.at(L / 2, 0.06, 0.03), (L, 0.12, 0.07), P['bas'] * 0.85, None, 0.008)
        poutre(s, 'chene', m.at(0, 1.00, 0.03), m.at(L, 1.00, 0.03), 0.06, 0.09, m.n, P['bas'] * 1.05, 0.012, rng)
        for x in np.array(poteaux) - x0:
            poutre(s, 'chene', m.at(x, 1.03, 0.03), m.at(x, haut, 0.03), 0.15, 0.08, m.n, tints(rng, P['bois'], 0.06), 0.012, rng)
        poutre(s, 'chene', m.at(0, haut - 0.12, 0.06), m.at(L, haut - 0.12, 0.06), 0.24, 0.14, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    else:
        crepir(s, m, P['mur'], 'crepi', 0.95, haut, rng, sale=0.12)
        n = int(L / 0.19)
        for i in range(n):
            poutre(s, 'blanc', m.at((i + 0.5) * L / n, 0.0, 0.015), m.at((i + 0.5) * L / n, 1.02, 0.015), L / n - 0.006, 0.035, m.n, tints(rng, P['bas'], 0.07), 0.006, rng)
        poutre(s, 'bois', m.at(0, 1.05, 0.03), m.at(L, 1.05, 0.03), 0.07, 0.09, m.n, tints(rng, P['bois'], 0.05), 0.012, rng)
        for x in np.array(poteaux) - x0:
            poutre(s, 'bois', m.at(x, 1.08, 0.02), m.at(x, haut, 0.02), 0.13, 0.07, m.n, tints(rng, P['bois'], 0.07), 0.012, rng)
        poutre(s, 'bois', m.at(0, haut - 0.12, 0.06), m.at(L, haut - 0.12, 0.06), 0.22, 0.14, m.n, tints(rng, P['bois'], 0.04), 0.014, rng)
    nom, t = P['frise']
    frise_large(s, fam, nom, m.at(0.0, haut - (0.13 if fam == 1 else 0.12), 0.172 if fam == 1 else 0.132), m.at(L, haut - (0.13 if fam == 1 else 0.12), 0.172 if fam == 1 else 0.132), m.n, 0.17, t, 1.6)
    for x in lampes:
        q = m.at(x - x0, 2.28, 0.0)
        poutre(s, 'forge', q + Z * 0.02, q + Z * 0.34, 0.026, 0.026, UP, FER, 0.004, rng)
        tube(s, 'forge', [q + Z * 0.03 - UP * 0.24, q + Z * 0.14 - UP * 0.10, q + Z * 0.27 - UP * 0.012], 0.010, 6, tint=FER)
        s.merge(lampe(fam, 1.25, rng), q + Z * 0.33 - UP * 0.015)
    return m


# --- La literie --------------------------------------------------------------------------------------------------------------------------

def matelas(b, large, z0, z1, y0, y1, tint=LIN, rng=None, mat='laine', raies=None, taille=None):
    """Un matelas de toile bourré de laine : ses flancs ronds, ses capitons, ses raies. taille(z) : de combien il se resserre à cet endroit."""
    n, k = 15, 25
    a = np.linspace(-1, 1, n)
    z = np.linspace(-1, 1, k)
    U, W = np.meshgrid(a, z, indexing='ij')
    g = (1 - np.abs(U) ** 8) ** 0.5 * (1 - np.abs(W) ** 14) ** 0.5
    bosses = 1 - 0.10 * np.exp(-((np.sin(U * math.pi * 1.5)) ** 2 + (np.sin(W * math.pi * 3)) ** 2) / 0.10)
    for sg in (1, -1):
        P = np.stack([U * large / 2, (y0 + y1) / 2 + sg * (y1 - y0) / 2 * g * bosses, (z0 + z1) / 2 + W * (z1 - z0) / 2], -1)
        if taille is not None:
            P[..., 0] *= taille(P[..., 2])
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


def traversin(b, at, large, r, tint, mat='brocart', bagues=('dorure', OR), glands=None, sens=X):
    """Un traversin : le rouleau, ses bagues, un gland à chaque bout."""
    q = np.linspace(-1, 1, 23)
    prof = [(r * (1 - abs(k) ** 9) ** 0.5 * (0.97 + 0.03 * math.cos(k * 14)), k * large / 2) for k in q]
    o = Bag()
    tournage(o, mat, prof, (0, 0, 0), X, 20, tint)
    for sx in (-1, 1):
        if bagues:
            for k in (0.62, 0.70):
                anneau(o, bagues[0], (sx * k * large / 2, 0, 0), X, r * 0.985, 0.006, bagues[1], 20, 5)
        if glands is not None:
            boule(o, bagues[0], (sx * large * 0.505, 0, 0), 0.014, bagues[1], 8, 5)
            tournage(o, 'laine', [(0.006, 0.0), (0.015, 0.018), (0.019, 0.070), (0.0, 0.072)], (sx * large * 0.512, 0, 0), unit((sx, -1.1, 0.2)), 8, glands)
    return b.merge(o, at, matrix=vers(sens) @ vers(X).T)


def rideau(b, a, z, haut_y, bas_y, dehors, mat, tint, rng, plis=7, ample=0.035, lien=None, serre=0.35, galon=None, n=(45, 15), vers=0.5):
    """Un rideau pendu de a à z (deux points au sol de sa tringle), serré à la hauteur « lien » s'il est noué ; vers : le côté où on l'a tiré (0 : a, 1 : z)."""
    a, z, dehors = np.asarray(a, float), np.asarray(z, float), unit(dehors)
    u, v = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij')
    y = haut_y + (bas_y - haut_y) * v
    w = np.ones_like(y)
    if lien is not None:
        w = 1 - (1 - serre) * np.exp(-((y - lien) / np.where(y > lien, 0.42, 0.26)) ** 2)
    ph = rng.uniform(0, 6.28)
    vague = np.sin(u * plis * 2 * math.pi + ph) + 0.3 * np.sin(u * plis * 4 * math.pi + 2 * ph + v)
    P = a + (z - a) * ((u - vers) * w + vers)[..., None] + dehors * (ample * (0.55 + 0.45 * v) * vague * (0.7 + 0.5 * w))[..., None]
    P[..., 1] = y + (0.012 * np.cos(u * plis * 2 * math.pi) if lien is None else 0)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N = np.where((N[n[0] // 2, n[1] // 2] @ dehors) < 0, -N, N)
    C = np.clip(teinte(tint) * (0.86 + 0.20 * vague)[..., None], 0, 1)
    uv = np.stack([u * np.linalg.norm(z - a) * 1.8, (haut_y - y)], -1) / np.asarray(TILE[mat])
    flip = np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N[0, 0]) < 0
    grid(b, mat, P, uv, C, N, flip)
    grid(b, mat, P - N * 0.004, uv, C * 0.92, -N, not flip)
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


VUE = {'scene': 2, 'lentille': 32, 'creux': [-5.6, 5.2, -0.3, 4.8]}


def vue(look, half, large, cap, plongee, **k):
    return {**VUE, 'look': list(look), 'half': half, 'large': large, 'cap': cap, 'plongee': plongee, **k}


def vertebre_debout(b, at, haut, epine, tint=(1.0, 0.985, 0.94), triangles=5200):
    """Une vertèbre de baleine debout sur « at » (son dessous), haute de « haut » : pied de table, siège, billot. epine : où pointe son épine."""
    return sculpture(b, 'billot', 'os', np.asarray(at, float) + UP * haut / 2, UP, epine, tint=tint, triangles=triangles, taille=haut / 0.0676, grain=2.2, creux=0.80)


# --- Ce qu'on pose sur les meubles -------------------------------------------------------------------------------------------------------

def chandelier(b, at, bras=3, haut=0.34, r=0.13, mat='forge', tint=FER_CLAIR, cire=0.11, rng=None, cap=0.0, lumiere=1.0):
    """Un chandelier à branches : pied tourné, bras en crosse, une bougie au bout de chacun et une au milieu."""
    o = Bag()
    tournage(o, mat, np.array([(0.0, 0.0), (0.075, 0.0), (0.078, 0.010), (0.040, 0.026), (0.014, 0.045), (0.022, 0.075), (0.012, 0.095), (0.012, 0.62 * haut), (0.026, 0.66 * haut), (0.012, 0.70 * haut), (0.012, haut), (0.030, haut + 0.012), (0.0, haut + 0.012)]), cotes=14, tint=tint)
    pts = [np.array((0, haut + 0.008, 0))]
    for k in range(bras):
        a = 2 * math.pi * k / bras + math.radians(cap)
        d = np.array((math.sin(a), 0, math.cos(a)))
        q = np.array([UP * haut * 0.62, d * r * 0.45 + UP * haut * 0.50, d * r * 0.95 + UP * haut * 0.60, d * r + UP * haut * 0.80])
        tube(o, mat, Ch.spline(q, 14), 0.0075, 6, tint=tint)
        tube(o, mat, Ch.spline(np.array([d * r * 0.45 + UP * haut * 0.50, d * r * 0.30 + UP * haut * 0.40, d * r * 0.18 + UP * haut * 0.45]), 8), (0.006, 0.003), 5, tint=tint)
        tournage(o, mat, [(0.010, 0.0), (0.030, 0.012), (0.030, 0.018), (0.016, 0.018)], d * r + UP * haut * 0.80, UP, 12, tint)
        pts.append(d * r + UP * (haut * 0.80 + 0.014))
    for k, p in enumerate(pts):
        bougie(o, p, cire * (1.0 if rng is None else rng.uniform(0.7, 1.15)), 0.013, pied=False, lumiere=False)
    c = UP * (haut + cire + 0.03)
    o.halos.append([*c, 'ffb050', 0.55])
    o.lights.append([*(c + UP * 0.08), 'ffa550', 3.6, 1.15 * lumiere])
    return b.merge(o, at)


def assiette(b, at, r=0.115, mat='acier', tint=(0.78, 0.79, 0.82), debout=None, motif=None, incline=14):
    """Une assiette, à plat, ou debout contre un fond (debout : vers qui elle regarde)."""
    prof = [(0.0, 0.006), (r * 0.60, 0.006), (r * 0.70, 0.016), (r * 0.98, 0.022), (r, 0.020), (r * 0.72, 0.010), (r * 0.55, 0.0), (0.0, 0.0)][::-1]
    o = Bag()
    tournage(o, mat, prof, cotes=22, tint=tint)
    if motif:
        fam, nom, t = motif
        signe(o, fam, nom, (0, 0.0065, 0), UP, r * 1.05, -Z, t)
    if debout is None:
        return b.merge(o, at)
    n = unit(unit(debout) * math.cos(math.radians(incline)) + UP * math.sin(math.radians(incline)))
    s_ = unit(np.cross(UP, n))
    u = np.cross(n, s_)
    return b.merge(o, np.asarray(at, float) + u * r, matrix=np.stack([s_, n, -u], 1))


def bol(b, at, r=0.085, h=0.065, mat='chene', tint=VIEUX, soupe=(0.62, 0.42, 0.24), rng=None, morceaux=6):
    tournage(b, mat, [(0.0, 0.0), (r * 0.50, 0.0), (r * 0.52, h * 0.10), (r * 0.86, h * 0.55), (r, h), (r * 0.93, h), (r * 0.80, h * 0.62), (0.0, h * 0.60)], at, UP, 18, tint, rng)
    if soupe is not None:
        rng = rng or np.random.default_rng(2)
        tournage(b, 'glacis', [(r * 0.90, 0.0), (r * 0.45, 0.004), (0.0, 0.004)], np.asarray(at, float) + UP * h * 0.80, UP, 18, soupe)
        for _ in range(morceaux):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.1, 0.62) * r
            boule(b, 'lisse', np.asarray(at, float) + (math.sin(a) * q, h * 0.83, math.cos(a) * q), 0.012, ((0.86, 0.50, 0.20), (0.90, 0.82, 0.58), (0.44, 0.56, 0.26))[int(rng.integers(3))], 6, 4, 0.7)
    return b


def livres(b, at, sens, dehors, n, rng, haut=(0.20, 0.28), epais=(0.032, 0.060), prof=0.17, tons=((0.66, 0.21, 0.18), (0.32, 0.42, 0.56), (0.38, 0.50, 0.40), (0.70, 0.52, 0.34), (0.44, 0.38, 0.44)), or_=OR, penche=True):
    """Une rangée de livres : dos vers « dehors », le dernier appuyé sur les autres."""
    at, e, n_ = np.asarray(at, float), unit(sens), unit(dehors)
    x = 0.0
    for k in range(n):
        h, w = rng.uniform(*haut), rng.uniform(*epais)
        t = tints(rng, tons[int(rng.integers(len(tons)))], 0.10)
        a = math.radians(13) if penche and k == n - 1 else 0.0
        u = UP * math.cos(a) - e * math.sin(a)
        d = e * math.cos(a) + UP * math.sin(a)
        M = np.stack([d, u, n_], 1)
        c = at + e * (x + (h * math.sin(a) if a else 0)) + d * w / 2 + u * h / 2
        block(b, 'basane', c, (w, h, prof), t, M, 0.006)
        block(b, 'lisse', c + u * 0.002, (w * 0.74, h - 0.006, prof - 0.012), (0.90, 0.85, 0.72), M @ np.diag((1.0, 1.0, 1.0)), 0.002)
        block(b, 'basane', c + n_ * (prof / 2 - 0.004), (w * 1.02, h, 0.014), t, M, 0.006)
        for q in (0.16, 0.30, 0.74, 0.86):
            block(b, 'laiton' if q in (0.30, 0.74) else 'basane', c + n_ * (prof / 2 + 0.004) + u * h * (q - 0.5), (w * 1.05, 0.006, 0.006), or_ if q in (0.30, 0.74) else t * 0.8, M, 0.002)
        x += w + 0.002
    return b


def pot(b, at, r=0.075, h=0.17, mat='glacis', tint=(0.60, 0.36, 0.24), couvre=(0.80, 0.77, 0.70), rng=None, bande_=None):
    """Un pot de grès, fermé d'un carré de toile et d'une ficelle ; couvre : None s'il est ouvert."""
    tournage(b, mat, [(0.0, 0.0), (r * 0.70, 0.0), (r * 0.76, h * 0.04), (r, h * 0.38), (r * 0.94, h * 0.68), (r * 0.66, h * 0.88), (r * 0.72, h), (r * 0.62, h), (r * 0.56, h * 0.90), (0.0, h * 0.86)], at, UP, 16, tint, rng)
    if bande_ is not None:
        tournage(b, mat, [(r * 1.004, h * 0.40), (r * 0.985, h * 0.52)], at, UP, 16, bande_)
    if couvre is not None:
        c = np.asarray(at, float) + UP * h
        a = np.linspace(0, 2 * math.pi, 25)
        w = 1 + 0.10 * np.sin(a * 6)
        P = np.stack([np.stack([np.sin(a) * q * w ** k, np.full(25, y), np.cos(a) * q * w ** k], 1) for q, y, k in ((0.0, 0.016, 0), (r * 0.55, 0.014, 0), (r * 0.76, 0.0, 0), (r * 0.76, -0.018, 0.4), (r * 1.02, -0.040, 1.4))], 1) + c
        N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        N[:, 0] = UP
        grid(b, 'toile', P, np.stack([P[..., 0], P[..., 2]], -1) / np.asarray(TILE['toile']), np.broadcast_to(teinte(couvre), P.shape), N, np.dot(np.cross(P[0, 2] - P[0, 1], P[1, 1] - P[0, 1]), UP) < 0)
        cord(b, np.stack([np.sin(a) * r * 0.79, 0 * a - 0.014, np.cos(a) * r * 0.79], 1) + c, 0.0045, 5, 0.9)
    return b


def bocal(b, at, r=0.05, h=0.14, tint=(0.56, 0.72, 0.70), dedans=(0.62, 0.46, 0.20), bouchon=(0.72, 0.56, 0.40)):
    """Un bocal de verre épais, ce qu'on y garde, son bouchon."""
    tournage(b, 'verre', [(0.0, 0.0), (r * 0.94, 0.0), (r, h * 0.06), (r, h * 0.72), (r * 0.72, h * 0.86), (r * 0.72, h * 0.95), (0.0, h * 0.95)], at, UP, 14, np.asarray(dedans) * 0.55 + np.asarray(tint) * 0.45)
    tournage(b, 'chene', [(r * 0.62, 0.0), (r * 0.68, 0.03), (0.0, 0.032)], np.asarray(at, float) + UP * h * 0.93, UP, 10, bouchon)
    return b


def bouquet_sec(b, at, rng, long=0.30, r=0.05, tint=(0.70, 0.78, 0.56), lien=(0.80, 0.74, 0.62), fleurs=None):
    """Des herbes mises à sécher, la tête en bas, pendues par leur lien."""
    o = Bag()
    gerbe(o, (0, 0, 0), long, r, rng, tint, lien, 0.0, 0.0, False)
    M = np.diag((1.0, -1.0, -1.0))
    b.merge(o, np.asarray(at, float) - UP * 0.02, matrix=M)
    cord(b, [np.asarray(at, float) + UP * 0.05, np.asarray(at, float) - UP * long * 0.45], 0.0045, 5, 0.9)
    if fleurs is not None:
        for _ in range(9):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.2, 1.1) * r * 1.4
            boule(b, 'lisse', np.asarray(at, float) + (math.sin(a) * q, -long * rng.uniform(0.86, 1.02), math.cos(a) * q), 0.011, fleurs, 6, 4)
    return b


def parchemin(b, a, z, r=0.022, tint=(0.90, 0.84, 0.70), ruban=(0.56, 0.12, 0.12)):
    a, z = np.asarray(a, float), np.asarray(z, float)
    tube(b, 'lisse', [a, z], r, 10, tint=tint)
    c, d = (a + z) / 2, unit(z - a)
    m = vers(d)
    t = np.linspace(0, 2 * math.pi, 13)
    bande(b, 'brocart', np.stack([np.sin(t) * r * 1.02, 0 * t, np.cos(t) * r * 1.02], 1) @ m.T + c, unit(np.stack([np.sin(t), 0 * t, np.cos(t)], 1) @ m.T), 0.022, 0.003, ruban, caps=False)
    return b
