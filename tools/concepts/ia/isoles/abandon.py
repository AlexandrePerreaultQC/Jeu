"""Ce que le temps fait aux bâtiments des lieux isolés (111 à 118), et ce qu'y laissent ceux qui passent : battants qui pendent, planches
clouées, toits troués, mousse, champignons, nids, neige ; raquettes, pièges, peaux tendues. Mêmes murs et mêmes unités que ../batiments/batir.py.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, q) for q in ('../batiments', '../meubles', '../nature', '../village')]

from noble import *  # noqa: E402,F401,F403
from noble import Ch  # noqa: E402

SOMBRE = (0.10, 0.12, 0.15)                                                                 # une vitre derrière laquelle personne ne vit
ROUILLE = (0.50, 0.37, 0.31)
NEIGE = (0.93, 0.95, 1.0)
OS = np.array((0.96, 0.94, 0.89))


def sur(b, at, rot=None):
    """Un sac à remplir autour de l'origine, posé en « at » à la sortie : with sur(b, at) as o."""
    class _Pose:
        def __enter__(self):
            self.o = Bag()
            return self.o

        def __exit__(self, *_):
            b.merge(self.o, at, matrix=np.eye(3) if rot is None else rot)
    return _Pose()


# --- Battants et planches -----------------------------------------------------------------------------------------------

def plat(m, tourne=0.0):
    """Pour poser contre ce mur un objet debout qui regarde +z ; tourne : ses degrés, dans le plan du mur."""
    return np.stack([m.d, UP, m.n], 1) @ turn(0, 0, tourne)


def rouler(leaf, pivot, degres):
    """Le même battant, tourné dans son plan autour d'un de ses gonds."""
    a = math.radians(degres)
    r = np.array(((math.cos(a), -math.sin(a), 0), (math.sin(a), math.cos(a), 0), (0, 0, 1)))
    p = np.asarray(pivot, float)
    return Bag().merge(leaf, p - r @ p, matrix=r)


def volet_pendu(b, m, s, y, w, h, rng, tint, mat='chene', sorte='z', droite=False, angle=165, roulis=12, bas=False, n=0.08, ferrure=(FER, 'droit'), decor=None, epais=0.034):
    """Un volet dont un gond a lâché. s, y : ses gonds, son bas ; bas : il tient par celui du bas (sinon par celui du haut)."""
    leaf = vantail(rng, w, h, tint, mat, sorte, None, ferrure, epais)
    if decor:
        decor(leaf, w, h)
    return poser_vantail(b, m, s, y, n, rouler(leaf, (0, h * (0.17 if bas else 0.82), 0), roulis), angle, droite)


def planches_clouees(b, m, s, y, w, h, rng, combien=3, tint=VIEUX, mat='chene', n=0.09, large=(0.13, 0.19), sors=0.20, pente=9):
    """Des planches clouées de travers sur une ouverture de milieu s et de bas y."""
    for i in range(combien):
        yc = y + h * (i + 0.5) / combien + rng.uniform(-0.03, 0.03)
        a = math.radians(rng.uniform(-pente, pente))
        g, d = w / 2 + sors * rng.uniform(0.6, 1.4), w / 2 + sors * rng.uniform(0.6, 1.4)
        l, z = rng.uniform(*large), n + 0.028 * (i % 2) + rng.uniform(0, 0.006)
        p, q = m.at(s - g, yc - g * math.tan(a), z), m.at(s + d, yc + d * math.tan(a), z)
        planche(b, mat, p, q, l, 0.026, m.n, tints(rng, tint, 0.12, 0.012), 0.007, rng)
        u = unit(q - p)
        v = np.cross(m.n, u)
        for o in (p + u * 0.07, q - u * 0.07):
            for k in (-0.28, 0.26):
                rivet(b, o + v * l * k + m.n * 0.001, m.n, 0.0105, 'forge', ROUILLE, 0.35, 7)
    return b


def porte_de_guingois(b, m, s, w, h, rng, bois=('chene', VIEUX), cadre=('chene', FUME), large=0.16, ouverte=48, roulis=-3.5, sorte='planches', ferrure=(FER, 'droit'), profond=0.20, sors=0.05,
                      mur_=('crepi', (0.55, 0.52, 0.46)), linteau=0.10, decor=None, planches=None, droite=False, epais=0.17):
    """La porte d'une maison vide : entrebâillée, elle ne tient plus que par son gond du bas."""
    s0, s1 = s - w / 2, s + w / 2
    m.percer(s0, s1, 0, h)
    embrasure(b, m, s0, s1, 0, h, profond + 0.05, mur_[0], mur_[1], None, seuil=False)
    leaf = vantail(rng, w - 0.012, h - 0.12, bois[1], bois[0], sorte, None, ferrure, 0.055, planches)
    if decor:
        decor(leaf, w - 0.012, h - 0.12)
    poser_vantail(b, m, s1 - 0.006 if droite else s0 + 0.006, 0.12, 0.05 - profond, rouler(leaf, (0, 0.17 * h, 0), roulis), -ouverte, droite)
    mat, tint = cadre
    t = np.asarray(teinte(tint))
    for sg in (-1, 1):
        q = s + sg * (w / 2 + large / 2)
        piece(b, m, (q, 0), (q, h + 0.01), large, epais - 0.03, tints(rng, t, 0.05), rng, sors, mat)
    piece(b, m, (s0 - large - linteau, h + large * 0.55), (s1 + large + linteau, h + large * 0.55), large * 1.15, epais, t, rng, sors + 0.02, mat)
    return b


def mur_ouvert(b, m, s0, s1, y0, y1, n=0.03, tint=0.10):
    """Là où des planches manquent, on ne voit que du noir."""
    quad(b, 'chene', m.at(s0, y0, n), m.at(s1, y0, n), m.at(s1, y1, n), m.at(s0, y1, n), tint)


def enduit_tombe(b, m, s, y, rx, ry, rng, brique=(0.62, 0.41, 0.33), joint=(0.70, 0.66, 0.58), bord=CREME, n=0.0, rang=0.080, long=(0.18, 0.24), mat='tuile', limites=None):
    """Une plaque d'enduit tombée : dessous, les briques. limites(s, y) : vrai là où l'on a le droit d'en voir (entre deux poteaux)."""
    k = 26
    a = np.linspace(0, 2 * np.pi, k + 1)[:-1]
    r = 1 + 0.16 * np.sin(3 * a + rng.uniform(0, 6)) + 0.12 * np.sin(5 * a + rng.uniform(0, 6)) + rng.uniform(-0.09, 0.09, k)
    C = np.stack([s + np.cos(a) * r * rx, y + np.sin(a) * r * ry], 1)
    P = m.at(C[:, 0], C[:, 1], np.full(k, n + 0.004))
    o = m.at(s, y, n + 0.004)
    b.add('crepi', np.vstack([o[None], P]), [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)], np.vstack([[(s, y)], C]) / TILE['crepi'][0], np.asarray(joint) * 0.80, np.broadcast_to(m.n, (k + 1, 3)))

    def dans(q, e=1.0):
        d = (q - (s, y)) / (rx, ry)
        t = np.arctan2(d[1], d[0]) % (2 * np.pi)
        return np.hypot(*d) < np.interp(t, np.append(a, 2 * np.pi), np.append(r, r[0])) * e
    j = 0
    for yy in np.arange(y - 1.35 * ry, y + 1.35 * ry, rang):
        x = s - 1.4 * rx - rng.uniform(0, long[1])
        while x < s + 1.4 * rx:
            l = rng.uniform(*long)
            q = np.array((x + l / 2, yy + rang / 2))
            if dans(q, 0.96) and (limites is None or limites(*q)):
                block(b, mat, m.at(q[0], q[1], n + 0.004), np.abs(m.d) * (l - 0.012) + UP * (rang - 0.012) + np.abs(m.n) * rng.uniform(0.016, 0.034), tints(rng, brique, 0.13, 0.016), None, 0.005, 0.002, rng, 0.3)
            x += l
            j += 1
    for i in range(k):                                                                      # la cassure claire de l'enduit
        i2 = (i + 1) % k
        p, q = C[i], C[i2]
        e = 0.030 * rng.uniform(0.6, 1.5)
        u = unit(np.append(q - p, 0))
        d = np.array((u[1], -u[0])) * e
        A = m.at(np.array((p[0], q[0], q[0] + d[0], p[0] + d[0])), np.array((p[1], q[1], q[1] + d[1], p[1] + d[1])), np.array((0.018, 0.018, 0.001, 0.001)) + n)
        quad(b, 'crepi', A[0], A[3], A[2], A[1], np.asarray(bord) * rng.uniform(0.95, 1.06), two=True)
    return b


# --- Toits -----------------------------------------------------------------------------------------------------------------

def troue(trous, graine=0):
    """Pour couvrir(dessin=…) : les pièces tombées. trous : [(le long, montée depuis l'égout, demi-longueur, demi-hauteur)], vus de dehors."""
    def dessin(x, y, c):
        for x0, y0, rx, ry in trous:
            q = ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2
            if q < 1.0 + 0.45 * math.sin(6.1 * x + graine) * math.sin(5.3 * y + 1.7 * graine):
                return None
        return c
    return dessin


def voliges_a_nu(t, c, rng, cote_, trous, debord=0.45, cote=0.45, coule=0.05, leve=0.07, bois=('chene', VIEUX), casse=0.14):
    """Sous les pièces tombées d'un pan (1 : devant, -1 : derrière) : les voliges grises, quelques-unes cassées, et du noir entre elles."""
    o = Bag()
    p, k = c.pente, math.hypot(1, c.pente)
    ze, xm, yr = c.D / 2 + debord, c.W / 2 + cote, c.faite
    ye = yr - p * ze
    n = np.array((0, 1, cote_ * p)) / k
    at = lambda x, m_, e: np.array((x * cote_, ye + p * m_ / k, cote_ * (ze - m_ / k))) + n * e
    for x0, y0, rx, ry in trous:
        g, d = max(x0 - 1.5 * rx, -xm + 0.02), min(x0 + 1.5 * rx, xm - 0.02)
        bas, haut = max(y0 - 1.5 * ry, 0.02), min(y0 + 1.5 * ry, ze * k - 0.02)
        q = [at(g, bas, leve * 0.55), at(d, bas, leve * 0.55), at(d, haut, leve * 0.55), at(g, haut, leve * 0.55)]
        quad(o, bois[0], *q, 0.10)
        m_ = bas + 0.08
        while m_ < haut:
            a, z = g, d
            if rng.random() < casse:
                a, z = (g, x0 + rng.uniform(-0.6, 0.2) * rx) if rng.random() < 0.5 else (x0 + rng.uniform(-0.2, 0.6) * rx, d)
            planche(o, bois[0], at(a, m_, leve * 0.82), at(z, m_ + rng.uniform(-0.012, 0.012), leve * 0.82), 0.155, 0.018, n, tints(rng, bois[1], 0.13, 0.012), 0.004, rng)
            m_ += 0.166
    if coule:
        o.bend(lambda v: v - np.stack([0 * v[:, 0], coule * (1 - np.clip(np.abs(v[:, 0]) / xm, 0, 1) ** 2) * np.clip((v[:, 1] - ye) / (yr - ye), 0, 1), 0 * v[:, 0]], 1))
    return t.merge(o, (c.centre[0], 0, c.centre[1]))


def tuiles_tombees(b, pts, rng, tint, mat='tuile', taille=(0.17, 0.018, 0.25), etale=0.45, n=9):
    """Au pied du mur, ce que le toit a perdu. pts : [(x, z)]."""
    for x, z in pts:
        for i in range(n):
            q = rng.normal(0, etale * 0.45, 2)
            k = rng.uniform(0.55, 1.0)
            block(b, mat, (x + q[0], 0.018 + 0.030 * (i % 3) * math.exp(-(q @ q) * 9), z + q[1] * 0.7), np.asarray(taille) * (k, 1, rng.uniform(0.6, 1.0)), tints(rng, tint, 0.12, 0.012),
                  turn(rng.uniform(0, 360), rng.uniform(-16, 16), rng.uniform(-16, 16)), 0.004, 0.003, rng, 0.2)
    return b


# --- Ce qui pousse, ce qui niche ------------------------------------------------------------------------------------------

def champignons(b, at, dehors, rng, k=0.10, n=4, tint=(0.80, 0.62, 0.44), bord=(0.96, 0.90, 0.78)):
    """Des polypores en étages sur un vieux tronc : at, le plus bas ; dehors : où ils poussent."""
    d = unit(dehors)
    s = np.cross(UP, d)
    for i in range(n):
        r = k * rng.uniform(0.65, 1.25) * (1 - 0.10 * i)
        o = np.asarray(at, float) + UP * k * 0.62 * i + s * k * rng.uniform(-0.6, 0.6)
        a = np.linspace(-1.75, 1.75, 11)
        rim = np.stack([o + d * r * math.cos(q) * 0.92 + s * r * math.sin(q) for q in a])
        c0, c1 = tints(rng, tint, 0.08), np.asarray(bord)
        dos = o + UP * r * 0.34 - d * 0.01
        mi = rim * 0.62 + dos * 0.38 + UP * r * 0.08
        P = np.stack([np.broadcast_to(dos, rim.shape), mi, rim], 1)
        N = unit(np.stack([np.broadcast_to(UP + d * 0.3, rim.shape), np.broadcast_to(UP + d * 0.4, rim.shape), unit(rim - o) + UP * 0.35], 1))
        C = np.stack([np.broadcast_to(c0 * 0.72, rim.shape), np.broadcast_to(c0, rim.shape), np.broadcast_to(c1, rim.shape)], 1)
        fl = np.dot(np.cross(P[5, 1] - P[5, 0], P[6, 1] - P[5, 1]), N[5, 1]) < 0
        grid(b, 'lisse', P, np.zeros(P.shape[:2] + (2,)), np.clip(C, 0, 1), N, fl)
        Q = np.stack([rim, np.broadcast_to(o - UP * r * 0.10, rim.shape)], 1)                  # le dessous, pâle
        grid(b, 'lisse', Q, np.zeros(Q.shape[:2] + (2,)), np.broadcast_to(c1 * 0.62, Q.shape), np.broadcast_to(-UP + d * 0.5, Q.shape), not fl)
    return b


def nid(b, at, r, rng, brins=70, tint=(0.62, 0.55, 0.47)):
    """Un nid abandonné : des branchettes tressées en couronne."""
    at = np.asarray(at, float)
    for i in range(brins):
        a = rng.uniform(0, 2 * np.pi)
        q = r * rng.uniform(0.72, 1.05)
        o = at + (math.cos(a) * q, r * rng.uniform(-0.10, 0.42), math.sin(a) * q)
        d = unit(np.array((-math.sin(a), rng.normal(0, 0.28), math.cos(a))) + rng.normal(0, 0.30, 3))
        l = r * rng.uniform(0.6, 1.3)
        tube(b, 'ecorce', [o - d * l / 2, o + unit(o - at) * r * 0.05, o + d * l / 2], (0.008, 0.011, 0.005), 4, tint=tints(rng, tint, 0.14))
    a = np.linspace(0, 2 * np.pi, 13)
    P = np.stack([np.stack([at[0] + np.cos(a) * g, np.full(13, at[1] + h), at[2] + np.sin(a) * g], 1) for g, h in ((r * 0.80, r * 0.16), (r * 0.45, 0.0), (0.0, -r * 0.04))], 1)
    grid(b, 'terre', P, P[..., (0, 2)], np.broadcast_to((0.42, 0.36, 0.30), P.shape), np.broadcast_to(UP, P.shape), np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0)
    return b


def jeune_arbre(b, at, haut, rng, ecorce='ecorce3', tint=(0.96, 0.95, 0.93), feuilles=((0.86, 0.92, 0.62), (0.96, 0.94, 0.58), (0.78, 0.86, 0.58)), cases=(1,), penche=(0.06, 0.0), n=90, taille=(0.26, 0.42)):
    """Un arbrisseau qui a pris racine là où il ne devrait pas."""
    at = np.asarray(at, float)
    t = np.linspace(0, 1, 9)
    fut = at + np.stack([penche[0] * haut * t ** 1.5 + 0.03 * np.sin(4 * t + 1), haut * t, penche[1] * haut * t ** 1.5 + 0.03 * np.sin(5 * t)], 1)
    tube(b, ecorce, fut, np.linspace(0.030, 0.006, 9) * haut / 1.8, 7, tint=tint)
    P, S, R = [], [], []
    for i in range(15):
        u = rng.uniform(0.28, 0.96)
        o = np.array([np.interp(u, t, fut[:, j]) for j in range(3)])
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        l = haut * (0.34 * (1 - u) + 0.13) * rng.uniform(0.8, 1.2)
        d = unit((math.cos(a), rng.uniform(0.5, 1.0), math.sin(a)))
        q = np.stack([o, o + d * l * 0.55, o + d * l + UP * l * 0.10])
        tube(b, ecorce, q, (0.010, 0.007, 0.003), 5, tint=np.asarray(tint) * 0.82)
        for _ in range(max(2, n // 15)):
            w = rng.uniform(0.35, 1.0)
            P.append(o + d * l * w)
            S.append(unit(d * 0.6 + rng.normal(0, 0.55, 3)))
            R.append(unit(rng.normal(0, 1, 3) + UP * 0.5))
    m = len(P)
    pal = np.asarray(feuilles)
    c = np.clip(pal[rng.integers(len(pal), size=m)] * rng.uniform(0.86, 1.10, (m, 1)), 0, 1)
    return rameaux(b, 'feuillu', np.array(P), np.array(S), np.array(R), rng.uniform(*taille, m), np.asarray(cases)[rng.integers(len(cases), size=m)], c, unit(np.array(P) - at - UP * haut * 0.55 + UP * 0.5), 2, 1.0, rng=rng)


# --- La neige ----------------------------------------------------------------------------------------------------------------

def neige_sur(b, dessus, x0, x1, z0, z1, rng, epais=0.20, bord=0.30, pas=0.20, fin=0.03):
    """Une couche de neige sur dessus(x, z), arrondie aux bords, plus ou moins épaisse."""
    ph = rng.uniform(0, 6.28, 6)
    lim = lambda a, z: np.concatenate([[a, a + 0.04, a + 0.12], np.linspace(a + 0.22, z - 0.22, max(2, int((z - a) / pas))), [z - 0.12, z - 0.04, z]])
    G, H_ = np.meshgrid(lim(x0, x1), lim(z0, z1), indexing='ij')
    w = np.clip(np.minimum(np.minimum(G - x0, x1 - G), np.minimum(H_ - z0, z1 - H_)) / bord, 0, 1)
    e = epais * (1 + 0.22 * np.sin(1.5 * G + ph[0]) * np.sin(1.9 * H_ + ph[1]) + 0.10 * np.sin(3.7 * G + ph[2] + H_) * np.sin(3.1 * H_ + ph[3]))
    Y_ = dessus(G, H_) + fin + e * np.sqrt(1 - (1 - w) ** 2)
    P = np.stack([G, Y_, H_], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N = np.where(N[..., 1:2] < 0, -N, N)
    C = np.asarray(NEIGE) * (0.86 + 0.14 * np.sqrt(w))[..., None]
    grid(b, 'neige', P, np.stack([G, H_], -1) / TILE['neige'][0], np.clip(C, 0, 1), N, np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0)
    J = []                                                                                      # la lèvre qui déborde des bords
    for q in (P[0], P[-1], P[:, 0], P[:, -1]):
        J.append(q)
    for q, s in zip(J, (X * -1, X, Z * -1, Z)):
        L = np.stack([q + s * 0.03 + UP * 0.03, q + s * 0.05 - UP * 0.05, q - UP * 0.10], 1)
        n_ = np.stack([np.broadcast_to(unit(UP + s), q.shape), np.broadcast_to(s, q.shape), np.broadcast_to(unit(s - UP), q.shape)], 1)
        grid(b, 'neige', L, L[..., (0, 1)] / 4.0, np.broadcast_to(np.asarray(NEIGE) * 0.90, L.shape), n_, np.dot(np.cross(L[1, 1] - L[1, 0], L[2, 0] - L[1, 0]), n_[1, 1]) < 0)
    return b


def neige_au_sol(b, rng, r=9.0, epais=0.10, tas=(), sentier=(), vide=None, pas=0.28):
    """Un tapis de neige qui s'amincit au loin. tas : [(x, z, rayon, haut)] des congères ; sentier : [(x, z, rayon)] tassé ; vide(x, z) : là où il n'y en a pas (la maison)."""
    ph = rng.uniform(0, 6.28, 6)
    u = np.arange(-r, r + pas / 2, pas)
    G, H_ = np.meshgrid(u, u, indexing='ij')
    d = np.hypot(G, H_)
    onde = 0.5 * np.sin(0.9 * G + ph[0]) * np.sin(1.1 * H_ + ph[1]) + 0.3 * np.sin(2.3 * G + ph[2]) * np.sin(2.7 * H_ + ph[3]) + 0.2 * np.sin(4.9 * G + H_ + ph[4]) * np.sin(5.3 * H_ + ph[5])
    y = epais * (1 + 0.55 * onde)
    for x, z, q, h in tas:
        y = y + h * np.exp(-((G - x) ** 2 + (H_ - z) ** 2) / q ** 2)
    for x, z, q in sentier:
        y = y - epais * 0.72 * np.exp(-((G - x) ** 2 + (H_ - z) ** 2) / q ** 2)
    y = y - 0.55 * np.clip((d + 0.7 * onde - (r - 2.0)) / 2.0, 0, 1) ** 1.5
    if vide is not None:
        y = np.where(vide(G, H_), -0.30, y)
    P = np.stack([G, y, H_], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    N = np.where(N[..., 1:2] < 0, -N, N)
    grid(b, 'neige', P, np.stack([G, H_], -1) / TILE['neige'][0], np.broadcast_to(NEIGE, P.shape), N, np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0)
    return b


def bonnet(b, at, taille, rng, rot=None):
    """Un peu de neige restée sur une souche, un tas de bois, un appui."""
    boulder(b, np.asarray(at, float) + UP * taille[1] * 0.10, taille, int(rng.integers(99)), 2, 'neige', NEIGE, rot, cuts=0, rough=0.05, soft=0.95)
    return b


# --- Les affaires du trappeur --------------------------------------------------------------------------------------------------

def raquette(rng, L=0.98, large=0.34, bois=('chene', (0.86, 0.72, 0.56)), lacis=(0.84, 0.78, 0.66)):
    """Une raquette à neige, debout, la tête en haut, son lacis vers +z."""
    o = Bag()
    a = np.linspace(0, 2 * np.pi, 41)
    yn = -np.cos(a)                                                                             # -1 : le talon, 1 : la tête
    w = np.where(yn < 0.1, np.clip((yn + 1) / 1.1, 0, 1) ** 0.62, np.sqrt(np.clip(1 - ((yn - 0.1) / 0.95) ** 2, 0, 1)))
    x = np.sign(np.sin(a)) * w * large / 2
    P = np.stack([x, yn * L / 2, 0.16 * np.clip(yn - 0.45, 0, 1) ** 2], 1)
    tube(o, bois[0], P, 0.0135, 7, flat=0.85, up=Z, tint=bois[1], caps=False)
    tube(o, bois[0], [(0, -L / 2 + 0.03, 0), (0, -L / 2 - 0.10, 0)], (0.017, 0.012), 6, tint=bois[1])
    demi = lambda y: float(np.interp(y, yn[:21], x[:21]))
    fl = lambda y: 0.16 * max(y / (L / 2) - 0.45, 0) ** 2
    for y in (0.24 * L, -0.15 * L):
        d = demi(y / (L / 2))
        poutre(o, bois[0], (-d, y, fl(y)), (d, y, fl(y)), 0.030, 0.016, Z, np.asarray(teinte(bois[1])) * 0.92, 0.004, rng)
    ys = np.linspace(-0.40 * L, 0.45 * L, 19)
    for i, y in enumerate(ys):
        for sg in (-1, 1):
            y2 = y + 0.17 * L
            if y2 < 0.485 * L:
                d0, d1 = demi(y / (L / 2)), demi(min(y2 / (L / 2), 0.999))
                cord(o, [(sg * d0, y, fl(y)), (0, (y + y2) / 2, 0.004 + fl((y + y2) / 2)), (-sg * d1, y2, fl(y2))], 0.0030, 4, lacis)
        if i % 2:
            d = demi(y / (L / 2))
            cord(o, [(-d, y, fl(y)), (d, y, fl(y))], 0.0030, 4, lacis)
    for sg in (-1, 1):                                                                          # la bride du pied
        planche(o, 'cuir', (sg * 0.055, 0.02 * L, 0.012), (sg * 0.050, 0.16 * L, 0.030), 0.030, 0.006, Z, (0.46, 0.33, 0.26), 0.002)
    planche(o, 'cuir', (-0.085, 0.10 * L, 0.020), (0.085, 0.10 * L, 0.020), 0.038, 0.007, Z, (0.46, 0.33, 0.26), 0.002)
    return o


def piege(rng, k=1.0, ferme=0.0, fer=('forge', ROUILLE)):
    """Un piège à mâchoires, à plat dans (x, z), rouillé ; ferme : 0 tendu, 1 refermé."""
    o = Bag()
    r = 0.155 * k
    for sg in (-1, 1):
        q = math.radians(8 + 78 * ferme)
        u = np.array((sg * math.cos(q), math.sin(q), 0))
        a = np.linspace(0, np.pi, 15)
        P = np.stack([u * math.sin(t) * r + Z * math.cos(t) * r for t in a]) + UP * 0.022 * k
        tube(o, fer[0], P, 0.0105 * k, 6, flat=0.6, up=np.cross(u, Z), tint=fer[1])
        n = unit(np.cross(Z, u) * sg)
        n = n if n[1] > 0 else -n
        for t in np.linspace(0.34, np.pi - 0.34, 7):
            p = u * math.sin(t) * r + Z * math.cos(t) * r + UP * 0.022 * k
            tube(o, fer[0], [p, p + n * 0.034 * k], (0.0095 * k, 0.001), 5, tint=np.asarray(fer[1]) * 1.15)
    for sg in (-1, 1):                                                                          # les deux ressorts et le socle
        planche(o, fer[0], (0, 0.012 * k, sg * r * 0.9), (0, 0.030 * k, sg * r * 1.95), 0.040 * k, 0.007 * k, UP, np.asarray(fer[1]) * 0.9, 0.002)
        planche(o, fer[0], (0, 0.036 * k, sg * r * 0.95), (0, 0.034 * k, sg * r * 1.95), 0.034 * k, 0.006 * k, UP, np.asarray(fer[1]) * 1.05, 0.002)
    planche(o, fer[0], (0, 0.010 * k, -r), (0, 0.010 * k, r), 0.030 * k, 0.010 * k, UP, np.asarray(fer[1]) * 0.85, 0.002)
    planche(o, fer[0], (-r * 0.9, 0.010 * k, 0), (r * 0.9, 0.010 * k, 0), 0.026 * k, 0.010 * k, UP, np.asarray(fer[1]) * 0.85, 0.002)
    tournage(o, fer[0], [(0, -0.004 * k), (0.042 * k, -0.004 * k), (0.042 * k, 0.003 * k), (0, 0.004 * k)], (0, 0.028 * k, 0), UP, 12, np.asarray(fer[1]) * 1.1)
    return o


def chaine(b, pts, rng, maille=0.050, fil=0.0065, tint=ROUILLE, mat='forge'):
    """Une chaîne le long d'une ligne : un maillon à plat, un debout."""
    P = spline(np.asarray(pts, float), 40)
    L = lengths(P)
    for i, q in enumerate(np.arange(maille / 2, L[-1], maille * 0.72)):
        p = np.array([np.interp(q, L, P[:, j]) for j in range(3)])
        d = unit(np.array([np.interp(q + 0.01, L, P[:, j]) - np.interp(q - 0.01, L, P[:, j]) for j in range(3)]))
        s = unit(np.cross(d, UP if abs(d[1]) < 0.9 else X))
        n = np.cross(d, s) if i % 2 else s
        a = np.linspace(0, 2 * np.pi, 11)
        w = np.cross(n, d)
        tube(b, mat, p + np.cos(a)[:, None] * d * maille * 0.52 + np.sin(a)[:, None] * w * maille * 0.29, fil, 4, tint=tint, caps=False)
    return b


def peau_tendue(rng, large=1.15, haut=1.55, bois=('ecorce', (0.66, 0.60, 0.55)), cuir=(0.88, 0.76, 0.62), poil=(0.40, 0.33, 0.29)):
    """Une peau lacée sur un cadre de perches, debout, le côté chair vers +z."""
    o = Bag()
    w, h = large / 2, haut
    A = [np.array(q, float) for q in ((-w * 0.94, -0.02, 0), (w * 1.02, -0.02, 0.02), (w * 0.96, h, 0), (-w, h * 0.98, 0.02))]
    for i, j, e in ((0, 3, 0.16), (1, 2, 0.13), (0, 1, 0.17), (3, 2, 0.20)):
        d = unit(A[j] - A[i])
        p, q = A[i] - d * e + (0, 0.16 * h * (i == 0 and j == 1), 0), A[j] + d * e + (0, 0.17 * h * (i == 0 and j == 1), 0)
        tube(o, bois[0], [p, (p + q) / 2 + rng.normal(0, 0.012, 3), q], (0.034, 0.031, 0.027), 8, tint=tints(rng, bois[1], 0.08), rng=rng)
    c = np.array((0, h * 0.57, 0.015))
    a = np.linspace(0, 2 * np.pi, 49)
    bosse = lambda t, l: np.exp(-(((a - math.radians(t) + np.pi) % (2 * np.pi) - np.pi) / l) ** 2)
    r = 0.60 + 0.30 * (bosse(38, 0.20) + bosse(142, 0.20)) + 0.36 * (bosse(-52, 0.18) + bosse(-128, 0.18)) + 0.22 * bosse(90, 0.24) + 0.12 * bosse(-90, 0.13) + 0.02 * np.sin(9 * a)
    B = np.stack([np.cos(a) * r * w * 0.93, np.sin(a) * r * h * 0.44, 0.016 * np.sin(4 * a)], 1)
    B[-1] = B[0]
    R = np.array((0.0, 0.34, 0.68, 0.90, 1.0))
    P = c + R[:, None, None] * B[None]
    P[..., 2] += 0.012 * np.sin(P[..., 0] * 17) * np.sin(P[..., 1] * 13)
    ton = np.asarray(cuir) * (1.04 - 0.16 * R[:, None, None] - 0.10 * np.sin(5 * a)[None, :, None] * R[:, None, None] ** 2)
    ton[-1] = np.asarray(poil) * 1.2
    for s in (1, -1):
        N = np.broadcast_to(Z * s, P.shape)
        fl = np.dot(np.cross(P[2, 1] - P[2, 0], P[3, 0] - P[2, 0]), Z * s) < 0
        grid(o, 'basane' if s > 0 else 'fourrure', P + Z * 0.004 * s, P[..., :2] / (0.6 if s > 0 else 0.5), np.clip(ton if s > 0 else np.broadcast_to(poil, P.shape), 0, 1), N, fl)
    i = np.arange(0, 48, 2)
    e = unit(np.stack([np.cos(a[i]), np.sin(a[i]), 0 * a[i]], 1))
    cartes(o, 'poils', P[-1, i], e, np.stack([-e[:, 1], e[:, 0], 0 * e[:, 0]], 1), 0.05, (0, 1, 2, 3), np.asarray(poil) * 1.1, rng, Z, 0.1, 2.0)
    for k in range(0, 48, 3):                                                                   # le laçage, jusqu'à la perche la plus proche
        p = P[-1, k]
        cible = min((np.array((-w * 0.97, p[1], 0)), np.array((w * 0.99, p[1], 0)), np.array((p[0], h * 0.99, 0)), np.array((p[0], 0.15 * h, 0))), key=lambda q: np.linalg.norm(q - p))
        cord(o, [p - unit(p - c) * 0.02 + Z * 0.008, (p + cible) / 2 + Z * 0.012, cible + Z * 0.034], 0.0048, 4, (0.86, 0.80, 0.70))
    for q in A:
        q = q + (0, 0.16 * h * (q[1] < 0.1), 0)
        ligature(o, q, Y, 0.040, 0.08, 0.008)
    return o


def griffes(b, m, s, y, h, rng, n=4, tint=(0.12, 0.11, 0.11), pas=0.085, penche=0.32, nu=0.0):
    """Des traits creusés dans le bois : coups de griffes, ou jours comptés."""
    for i in range(n):
        q, e = s + i * pas, rng.uniform(0.85, 1.1)
        P = [m.at(q + penche * h * (0.5 - t) * 0.5, y + h * e * (t - 0.5), nu + 0.0015) for t in (0, 0.5, 1)]
        for a, z, l0, l1 in ((P[0], P[1], 0.002, 0.012), (P[1], P[2], 0.012, 0.002)):
            d = unit(np.cross(m.n, z - a))
            quad(b, 'chene', a - d * l0, a + d * l0, z + d * l1, z - d * l1, tint, two=True)
    return b


def verriere(b, vb, m, s, y, w, h, arc, n, rng, couleur, maille=(0.150, 0.200), plomb=((0.12, 0.12, 0.14), 0.014), losange=True):
    """Un vitrail que l'on voit des deux côtés, verre à verre dans ses plombs, en losanges ou en carreaux. couleur(x, y) : la teinte d'un verre
    (x depuis le milieu, y depuis le bas), None s'il manque."""
    top = arc_plein(w, h, arc)
    a, c = maille
    e = plomb[1] / 2
    for j in range(int(2 * h / c) + 2 if losange else int(h / c)):
        for i in range(int(w / a) + 2 if losange else int(round(w / a))):
            if losange:
                x0, y0 = (i + 0.5 * (j % 2)) * a + (w / 2) % a - a, j * c / 2
                P = np.array([(x0 - a / 2, y0), (x0, y0 - c / 2), (x0 + a / 2, y0), (x0, y0 + c / 2)])
            else:
                x0, y0 = (i + 0.5) * a, (j + 0.5) * c
                P = np.array([(x0 - a / 2, y0 - c / 2), (x0 + a / 2, y0 - c / 2), (x0 + a / 2, y0 + c / 2), (x0 - a / 2, y0 + c / 2)])
            P[:, 0] = np.clip(P[:, 0], 0, w)
            P[:, 1] = np.clip(P[:, 1], 0, [float(top(q)) for q in P[:, 0]])
            aire = abs(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])) / 2
            ton = couleur(x0 - w / 2, y0) if aire > a * c * 0.08 else None
            if ton is None:
                continue
            quad(b, 'forge', *(m.at(s - w / 2 + u, y + v, n) for u, v in P), plomb[0], two=True)
            k = 1 - 2 * e / min(a, c) * (1.30 if losange else 1.0)
            Q = P.mean(0) + (P - P.mean(0)) * k
            for d, sens in ((0.006, 1), (-0.006, -1)):
                v = np.array([m.at(s - w / 2 + u, y + q, n + d) for u, q in Q])[::sens]
                vb.add('vitrail', v, ((0, 1, 2), (0, 2, 3)), np.stack([v @ m.d, v[:, 1]], 1) / 0.8 + rng.random(2), np.clip(ton, 0, 1), np.broadcast_to(m.n * sens, v.shape))
    return b


def vertebre(b, at, d, k, rng, tint=OS, epine=1.0, ailes=1.0):
    """Une vertèbre de baleine : son corps en bobine, son épine, ses deux ailes. d : le sens de l'échine ; k : sa taille (1 : 0.37 m de large)."""
    at, d = np.asarray(at, float), unit(d)
    u = unit(UP - d * d[1]) if abs(d[1]) < 0.94 else unit(Z - d * d[2])
    w = np.cross(d, u)
    c = tints(rng, tint, 0.05)
    tournage(b, 'os', [(0.0, -0.15 * k), (0.185 * k, -0.15 * k), (0.15 * k, -0.06 * k), (0.15 * k, 0.06 * k), (0.185 * k, 0.15 * k), (0.0, 0.15 * k)], at, d, 11, c, rng)
    if epine:
        poutre(b, 'os', at + u * 0.12 * k, at + u * (0.14 + 0.46 * epine) * k - d * 0.10 * k, 0.055 * k, 0.17 * k, d, tints(rng, tint, 0.05), 0.02 * k, rng)
    for sg in (-1, 1):
        if ailes:
            poutre(b, 'os', at + w * sg * 0.13 * k, at + w * sg * (0.13 + 0.50 * ailes) * k - u * 0.14 * k, 0.15 * k, 0.05 * k, u, tints(rng, tint, 0.05), 0.016 * k, rng)
    return b
