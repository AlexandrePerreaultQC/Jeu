"""La pierre qui pousse dans la chair : fentes d'où sort la lueur, demi-géodes, tranches d'agate, roue
de wagonnet. Formes, matières et armes du chef des galeries (PNJ 20.3)."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import habits as H
import mine as N
import teintes as E
from bandit import acier
from cuisine import vers

VIOLET = N.VIOLET
# Bandes d'une agate, du cœur vers l'écorce ; la rouille y met un peu de chaud.
AGATE = ((150, 112, 176), (92, 54, 132), (176, 158, 190), (70, 36, 104), (118, 78, 150), (140, 78, 46), (52, 28, 78), (104, 66, 136), (164, 144, 172), (60, 34, 84), (84, 50, 112), (36, 22, 52))


# --- Fentes -----------------------------------------------------------------------------------------

def brisees(at, sens, pas=0.030, n=5, seed=1, virage=0.60, branches=1):
    """Tracés en zigzag dans un plan, comme une pierre qui se fend. sens : angle, 0 vers +y, pi/2
    vers +x. Rend des lignes (n, 2), la plus longue d'abord."""
    rnd = np.random.default_rng(seed)
    out = []

    def tracer(q, sens, n, reste):
        P = [q]
        for _ in range(n):
            a = sens + rnd.uniform(-virage, virage)
            q = q + np.array([math.sin(a), math.cos(a)]) * pas * rnd.uniform(0.70, 1.30)
            P.append(q)
        out.append(np.array(P))
        if reste:
            for i in (1, 3):
                if i < n and rnd.random() < 0.75:
                    tracer(P[i], sens + (1 if rnd.random() < 0.5 else -1) * rnd.uniform(0.75, 1.15), max(n - i - 1, 2), reste - 1)
    tracer(np.asarray(at, float), sens, n, branches)
    return out


def fendre(field, lines, width=0.0105, depth=0.0070, n=16, creuse=True):
    """Pose des fentes sur un volume et les creuse (à faire avant de le mailler). Rend les points et
    les normales de chacune, pour filets()."""
    out = []
    for P in lines:
        P = field.settle(K.resample(np.asarray(P, float), n))
        out.append((P, np.asarray(field.normal(P), float)))
    if creuse:
        for P, _ in out:
            field.stroke(P, width, depth, 0.0014, 0.55)
    return out


def filets(bag, mat, fentes, r=0.0036, lift=0.0006, seed=1):
    """La lueur au fond des fentes : un filet plat, large au départ, qui meurt en pointe."""
    rnd = np.random.default_rng(seed)
    for P, N_ in fentes:
        u = np.linspace(0, 1, len(P))
        rr = r * np.interp(u, [0, 0.10, 0.55, 1.0], [0.75, 1.0, 0.72, 0.06]) * (1 + 0.22 * rnd.uniform(-1, 1, len(P)))
        L.tube(bag, mat, P + N_ * lift, rr, 4, up=np.cross(np.gradient(P, axis=0), N_), flat=0.45, unit=True)


def pres(p, fentes, rayon):
    """1 sur une fente, 0 à plus de rayon : la lueur qui déteint sur la peau."""
    d = np.full(len(p), 1.0, F)
    for P, _ in fentes:
        near = (np.abs(p - P.mean(0).astype(F)) < F(np.abs(P - P.mean(0)).max() + rayon)).all(1)
        if near.any():
            d[near] = np.minimum(d[near], L.seg_dist(p[near], P)[0])
    return np.exp(-(d / F(rayon * 0.5)) ** 2)


# --- Demi-géode -------------------------------------------------------------------------------------

def demi(bag, at, normal, r, seed=1, nombre=12, long=0.85, gros=0.165, haut=(0, 1, 0), ecorce=True, pans=20, profond=0.42, ecarte=0.5, ovale=1.0,
         roche='roche', tranche='agate_bord', fond='lueur_coeur', pointe='lueur_cristal'):
    """Géode ouverte posée sur un volume, l'ouverture vers normal : écorce de roche bosselée, tranche
    d'agate, cavité qui luit, cristaux qui débordent. long et gros : taille des cristaux, en rayons ;
    ovale : étirement dans le sens haut. Rend le tour de la tranche (pans, 3)."""
    rnd = np.random.default_rng(seed)
    ph = rnd.uniform(0, 6, 4)
    a = np.arange(pans) / pans * math.tau
    tour = 1 + 0.085 * np.sin(2 * a + ph[0]) + 0.060 * np.sin(3 * a + ph[1]) + 0.035 * np.sin(5 * a + ph[2])

    def ring(k, y, bruit=0.0):
        q = r * k * tour * (1 + bruit * rnd.uniform(-1, 1, pans))
        return np.stack([q * np.sin(a), r * (y + bruit * 0.6 * rnd.uniform(-1, 1, pans)), -q * np.cos(a) * ovale], 1)
    s = L.Kitbag()
    V = np.linspace(0, r * 6, pans + 1)
    if ecorce:
        rows = [ring(0.06, -0.68), ring(0.50, -0.62, 0.07), ring(0.88, -0.42, 0.08), ring(1.14, -0.14, 0.07), ring(1.13, 0.02, 0.05), ring(0.92, 0.01), ring(0.66, -0.26), ring(0.34, -profond - 0.06), ring(0.05, -profond - 0.10)]
        s.grid(roche, np.array(rows), np.linspace(0, r * 2.6, len(rows)), V, closed=True, caps=True)
    rows = [ring(0.05, -profond), ring(0.38, -profond * 0.92), ring(0.72, -profond * 0.52), ring(0.95, 0.010), ring(0.95, -0.030), ring(0.73, -profond * 0.52 - 0.05), ring(0.38, -profond * 0.92 - 0.05), ring(0.05, -profond - 0.05)]
    s.grid(fond, np.array(rows), np.array([0, 0.34, 0.68, 1.0, 1.0, 0.68, 0.34, 0.0]), np.linspace(0, 1, pans + 1), closed=True, caps=True)
    K.closed_tube(s, tranche, ring(0.99, 0.022), [r * 0.074 * (1 + 0.16 * math.sin(4 * q + ph[3])) for q in a], 6, (0, 1.0, 0))
    for k in range(nombre):
        b, q = k * 2.399 + ph[3], math.sqrt((k + 0.35) / nombre)
        t = float(np.interp(b % math.tau, np.append(a, math.tau), np.append(tour, tour[0])))
        foot = np.array([0.80 * q * t * math.sin(b), -profond * (1 - q ** 2.2) - 0.06, -0.80 * q * t * math.cos(b) * ovale]) * r
        way = np.array([ecarte * q * math.sin(b) + rnd.uniform(-0.12, 0.12), 1.0, -ecarte * q * math.cos(b) + rnd.uniform(-0.12, 0.12)])
        N.cristal(s, pointe, foot, way, r * long * (1.15 - 0.55 * q) * rnd.uniform(0.78, 1.22), r * gros * (1 - 0.35 * q) * rnd.uniform(0.85, 1.15), seed * 31 + k, 6, 0.30, 0.4)
    M_ = vers(normal, haut)
    H.fusionne(bag, s, at, M_)
    return ring(1.16, -0.02) @ M_.T + np.asarray(at, float)


def eboulis(bag, field, points, seed=1, r=(0.012, 0.024), mat='roche', sink=0.35):
    """Éclats de roche à moitié pris dans la peau, posés sur field près des points."""
    rnd = np.random.default_rng(seed)
    P = field.settle(np.asarray(points, float))
    for k, (q, n) in enumerate(zip(P, np.asarray(field.normal(P), float))):
        g = rnd.uniform(*r)
        N.caillou(bag, mat, q - n * g * sink, n + rnd.uniform(-0.35, 0.35, 3), g, seed * 17 + k)


# --- Roue de wagonnet -------------------------------------------------------------------------------

def roue(bag, mat, at, normal, r=0.060, rayons=6, gros=0.010, tour=0.0, haut=(0, 1, 0)):
    """Roue de fonte : jante, boudin, rayons en S, moyeu. L'axe suit normal."""
    s = L.Kitbag()
    rond = lambda q, y: [(q * math.sin(a), y, -q * math.cos(a)) for a in np.arange(26) / 26 * math.tau]
    K.closed_tube(s, mat, rond(r, 0.0), gros, 6, (0, 1.0, 0))
    K.closed_tube(s, mat, rond(r * 1.14, -gros * 0.55), gros * 0.55, 5, (0, 1.0, 0))
    for k in range(rayons):
        a = tour + k / rayons * math.tau
        P = [(q * r * math.sin(a + b), h * gros, -q * r * math.cos(a + b)) for q, b, h in ((0.14, 0.0, 0.5), (0.45, 0.22, 0.7), (0.72, 0.10, 0.4), (0.97, -0.08, 0.0))]
        L.tube(s, mat, P, [gros * 0.90, gros * 0.62, gros * 0.58, gros * 0.85], 5, n=6)
    R.tourne(s, mat, [(0.0, gros * 1.9), (r * 0.12, gros * 1.8), (r * 0.21, gros * 1.3), (r * 0.25, gros * 0.5), (r * 0.25, -gros * 0.5), (0.0, -gros * 0.6)], 10, inner=0.0)
    H.fusionne(bag, s, at, vers(normal, haut))


# --- Peinture ---------------------------------------------------------------------------------------

def coeur(lueur=VIOLET, seed=3):
    """Paroi de la cavité : presque noire au bord, elle s'éclaire vers le fond ; grains de quartz."""
    core, mid, edge = (np.asarray(k, F) for k in lueur)

    def paint(t):
        s = np.clip(t.S, 0, 1)
        d1, d2, k = L.pmap(lambda p: L.cells(p, 95, seed), t.P)
        c = L.mix(mid * 0.95, edge * 0.75, np.clip(s * 1.15 + 0.30 * (k - 0.5), 0, 1))
        c = L.mix(c, core, L.step(0.16, 0.02, d2 - d1) * L.step(0.95, 0.25, s) * 0.55)
        return c * (0.70 + 0.55 * k)[:, None], np.zeros(len(t), F)
    return paint


def filon(lueur=VIOLET, seed=5):
    """Lueur d'une fente : blanche au milieu, violette au bout."""
    core, mid, edge = (np.asarray(k, F) for k in lueur)

    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 60, 2, seed), t.P)
        c = L.mix(L.mix(core, mid, np.full(len(t), 0.45, F)), mid * 0.92, L.step(0.0, 0.45, t.S + 0.35 * n))
        return L.mix(c, edge, L.step(0.55, 1.0, t.S) * 0.8), np.zeros(len(t), F)
    return paint


def bandes(w, p, seed=3, nombre=22, palette=AGATE, force=1.0):
    """Bandes d'agate : w de 0 (cœur) à 1 (écorce) en chaque point p. Filets clairs entre deux bandes."""
    pal = np.asarray(palette, F)
    order = np.random.default_rng(seed).permutation(len(pal) * 3) % len(pal)
    n = L.pmap(lambda q: L.fbm(q, 42, 3, seed), p)
    b = np.clip(w + 0.0045 * n, 0, 1.2) * nombre
    k = np.floor(b).astype(int)
    f = (b - k).astype(F)
    pick = lambda j: pal[order[np.clip(j, 0, len(order) - 1)]]
    c = L.mix(pick(k), pick(k + 1), L.step(0.80, 1.0, f))
    fin = 0.5 + 0.5 * np.sin(b * math.tau * 4)
    c = c * (0.86 + 0.20 * fin + 0.10 * n)[:, None]
    c = L.mix(c, (188, 176, 194), np.exp(-(((f - 0.90) / 0.045) ** 2)) * (k % 3 == 0) * 0.55)
    return c * F(force)


def tranche(t):
    """Bord d'agate d'une géode : trois ou quatre bandes couchées dans l'épaisseur."""
    v = np.abs((t.V / max(float(t.V.max()), 1e-6)) * 2 - 1)
    return bandes(0.15 + 0.62 * v, t.P, 6, 12, force=0.60), np.zeros(len(t), F)


def banniere(base, traits, centre, taille=1.0, r=0.085, fond=(30, 20, 40), fil=(150, 144, 150), devant=True):
    """Écusson brodé : traits, liste de (bout, bout, demi-largeur), dessinés autour de centre (x, y)."""
    signe = -1 if devant else 1

    def paint(t):
        c, h = base(t)
        x, y = -(t.P[:, 0] - F(centre[0])), t.P[:, 1] - F(centre[1])
        on = (signe * t.P[:, 2] > 0.02) * (1 - H.envers(t))
        n = L.pmap(lambda p: L.fbm(p, 40, 3, 4), t.P)
        m = L.pmap(lambda p: L.fbm(p, 130, 3, 5), t.P)
        bord = np.hypot(x, y) - F(r)
        c = L.mix(c, np.asarray(fond, F) * (1.0 + 0.45 * n + 0.25 * m)[:, None], L.step(0.0012, -0.0012, bord) * on)
        d = np.full(len(t), 1.0, F)
        for a, b, w in traits:
            a, b = np.asarray(a, F) * F(taille), np.asarray(b, F) * F(taille)
            ab = b - a
            k = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / F(ab @ ab), 0, 1)
            d = np.minimum(d, np.hypot(x - a[0] - k * ab[0], y - a[1] - k * ab[1]) - F(w * taille))
        d = np.minimum(d, np.abs(bord + F(0.0050)) - F(0.0016))
        rive = np.where(t.G < 2.5, t.G - 1, 1.0)                              # distance au bord de l'étoffe
        d = np.minimum(d, np.minimum(np.abs(rive - F(0.0130)) - F(0.0022), np.abs(rive - F(0.0205)) - F(0.0009)))
        point = 0.80 + 0.30 * np.sin((x * 0.8 + y) * 2400) * t.fine(0.0026)
        ligne = L.step(0.0009, -0.0009, d) * on
        c = L.mix(c, np.asarray(fil, F) * (point * (0.92 + 0.35 * m))[:, None], ligne * L.step(-0.62, -0.30, m + 0.4 * n))
        return c, h + 0.0008 * ligne
    return paint


def _pics():
    """Emblème de la mine : deux pics croisés, un cristal dressé au-dessus."""
    out = []
    d, e = np.array([0.612, 0.791]), np.array([0.791, -0.612])
    for s in (1, -1):
        m = lambda q: np.array([s * q[0], q[1]])
        h = np.array([0.082, 0.062])
        out.append((m(h - d * 0.235), m(h), 0.0078))
        P = [h - e * 0.082 - d * 0.034, h - e * 0.046 - d * 0.004, h + d * 0.006, h + e * 0.046 - d * 0.004, h + e * 0.082 - d * 0.034]
        out += [(m(a), m(b), w) for a, b, w in zip(P, P[1:], (0.0060, 0.0100, 0.0100, 0.0060))]
    c = [(0, 0.166), (0.027, 0.128), (0.024, 0.040), (0, 0.016), (-0.024, 0.040), (-0.027, 0.128), (0, 0.166)]
    out += [(a, b, 0.0056) for a, b in zip(c, c[1:])]
    return out + [((0.0, 0.158), (-0.006, 0.030), 0.0036)]


PICS = _pics()


def matieres(p, lueur=VIOLET):
    """Ce que ces formes ajoutent aux matières de la bande (mine.matieres)."""
    N.matieres(p, lueur)
    p.paint(lueur_cristal=N.quartz(lueur, force=0.86), lueur_coeur=coeur(lueur), lueur_filon=filon(lueur), agate_bord=tranche)


# --- Armes ------------------------------------------------------------------------------------------

def etoile(lueur=VIOLET):
    """Masse : une géode éclatée au bout d'un manche de pic. Les cristaux en sortent de partout ;
    quatre griffes de fer la tiennent."""
    regime(1.0)
    w = Perso('arme')
    c = np.array([0.0, 0.822, 0.0])
    f = L.Field(L.ticks(-0.100, 0.100, 0.0032 * STEP), L.ticks(0.722, 0.922, 0.0032 * STEP), L.ticks(-0.100, 0.100, 0.0032 * STEP))
    f.ell(c, (0.068, 0.074, 0.068), 0.01)

    def eclats(q, n):
        d1, d2, k = L.cells(q, 17.0, 5, 0.85)
        return 0.012 * (k - 0.5) - 0.007 * L.step(0.14, 0.02, d2 - d1) + 0.004 * L.fbm(q, 26, 3, 5)
    f.push(eclats, None, None, 0.03)
    w.put('arme', f.object('noyau', 'roche', 620))
    b = L.Kitbag()
    rnd = np.random.default_rng(12)
    total = 27
    for k in range(total):
        y = 1 - 2 * (k + 0.5) / total
        if y < -0.66:
            continue
        a, q = k * 2.399, math.sqrt(1 - y * y)
        d = np.array([q * math.cos(a), y, q * math.sin(a)])
        grand = k % 2 == 0
        N.cristal(b, 'lueur_cristal', c + d * 0.046, d + rnd.uniform(-0.10, 0.10, 3), (0.150 if grand else 0.092) * rnd.uniform(0.88, 1.12) + 0.045 * max(y, 0) ** 3, (0.0275 if grand else 0.0180) * rnd.uniform(0.9, 1.1), 60 + k, 6, 0.36, 0.45)
    N.grappe(b, 'lueur_cristal', (0, -0.176, 0), (0, -1.0, 0), 5, 0.055, 0.0095, 4, 0.012, 0.55)
    w.bag('arme', b, 18)
    b = L.Kitbag()
    L.tube(b, 'bois_manche', [(0, -0.184, 0), (0.002, -0.050, 0.001), (-0.002, 0.160, 0), (0.002, 0.420, -0.001), (0, 0.760, 0)], [0.0190, 0.0168, 0.0160, 0.0158, 0.0175], 8, n=16)
    R.tourne(b, 'metal_fers', [(0.040, 0.768), (0.045, 0.758), (0.036, 0.728), (0.027, 0.690), (0.0235, 0.640), (0.0265, 0.630), (0.0235, 0.618)], 14, inner=0.0040)
    for k in range(4):                                                    # griffes de fer
        a = (k + 0.5) / 4 * math.tau
        d = np.array([math.cos(a), 0, math.sin(a)])
        L.tube(b, 'metal_fers', [d * 0.034 + (0, 0.738, 0), d * 0.070 + (0, 0.772, 0), d * 0.086 + (0, 0.822, 0), d * 0.074 + (0, 0.874, 0), d * 0.056 + (0, 0.900, 0)], [0.0120, 0.0115, 0.0100, 0.0080, 0.0020], 6, n=10, up=np.cross(d, (0, 1.0, 0)), flat=0.62)
        K.dome(b, 'metal_fers', d * 0.036 + (0, 0.716, 0), d, 0.0060, 0.6, 6, 1)
    for y in (-0.160, 0.128, 0.470):
        R.tourne(b, 'metal_fers', [(0.0205, 0.013), (0.0225, 0.008), (0.0225, -0.008), (0.0205, -0.013)], 12, (0, y, 0), inner=0.0040)
    a = np.linspace(0, 13 * math.tau, 105)
    K.rope(b, 'cuir_lacet', [(0.0172 * math.cos(q), 0.108 - 0.236 * k / 104, 0.0172 * math.sin(q)) for k, q in enumerate(a)], 0.0090, 105, sides=5)
    w.bag('arme', b, 46)
    matieres(w, lueur)
    w.paint(metal_fers=acier(0.45, 0.6, 4), cuir_lacet=E.cuir((30, 22, 18), (82, 60, 44), seed=3))
    w.finesse('arme_lueur_cristal', 1.2)
    return w


DALLE = 0.312                                                             # rayon de la tranche d'agate, prise sous la jante
CENTRE = np.array([0.0, -0.030])                                          # milieu du bouclier


def _onde(a, seed=0):
    """Contour ondulé des bandes d'agate (autour de 1)."""
    return 1 + 0.090 * np.sin(2 * a + 0.7 + seed) + 0.065 * np.sin(3 * a + 2.1) + 0.036 * np.sin(5 * a + 4.0) + 0.018 * np.sin(8 * a + 1.0)


def anneau_plat(bag, mat, rows, thick, normals):
    """Anneau fermé sans couture : rangs (n, m, 3) de l'endroit, puis l'envers à thick derrière. t.G vaut
    3 à l'envers, comme habits.coque."""
    P, N_ = np.asarray(rows, float), np.asarray(normals, float)
    back = (P - N_ * thick)[::-1]
    G_ = np.concatenate([P, back, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G_[:, 0], axis=0), axis=1))])
    grads = np.concatenate([np.full(len(P), 1.5), np.full(len(P), 3.0), [1.5]])
    bag.grid(mat, G_, d, np.linspace(0, math.tau * float(np.linalg.norm(P[-1, 0, :2])), P.shape[1] + 1), closed=True, grads=np.repeat(grads, P.shape[1]))


def bouclier_agate(lueur=VIOLET):
    """Bouclier : une roue de wagonnet garnie d'une tranche d'agate. Le cœur de la pierre luit à
    travers ; des cristaux ont fendu la jante, et son rat préféré y monte la garde, couronne en tête."""
    regime(1.0)
    w = Perso('bouclier')
    b = L.Kitbag()
    A_ = np.arange(44) / 44 * math.tau
    creux, clair = 0.250, 0.640                                           # w au bord de la cavité, puis au bord de la partie qui luit
    bombe = lambda q: -0.012 - 0.030 * (1 - (q / DALLE) ** 2)

    def rayon(v, a):
        """Rayon où passe la bande v (0 au cœur, 1 à la jante) sous l'angle a."""
        lit = clair * DALLE * _onde(a)
        return lit * v / clair if v <= clair else lit + (DALLE - lit) * (v - clair) / (1 - clair)

    def point(v, a, out=0.0):
        q = rayon(v, a)
        return np.array([CENTRE[0] + q * math.sin(a), CENTRE[1] + q * math.cos(a), bombe(q) - out])
    for mat, rows in (('lueur_agate', np.linspace(creux, clair, 5)), ('agate', np.linspace(clair, 1.0, 5))):
        G_ = np.array([[point(v, a) for a in A_] for v in rows])
        n_ = np.array([[L.unit(np.array([math.sin(a) * rayon(v, a) * 0.68, math.cos(a) * rayon(v, a) * 0.68, -1.0])) for a in A_] for v in rows])
        anneau_plat(b, mat, G_, 0.020, n_)
    demi(b, (CENTRE[0], CENTRE[1], bombe(0.0) + 0.008), (0, 0, -1.0), 0.088, 9, nombre=14, long=1.05, gros=0.170, ecorce=False, pans=22, profond=0.34, ecarte=0.70)
    # Jante, boudin, crampons
    rond = lambda q, z, n=40: [(CENTRE[0] + q * math.sin(a), CENTRE[1] + q * math.cos(a), z) for a in np.arange(n) / n * math.tau]
    J_ = np.arange(44) / 44 * math.tau
    anneau_plat(b, 'metal_jante', [[(CENTRE[0] + q * math.sin(a), CENTRE[1] + q * math.cos(a), z) for a in J_] for q, z in ((0.291, -0.024), (0.300, -0.033), (0.314, -0.036), (0.327, -0.030), (0.334, -0.016), (0.334, 0.012))], 0.009,
                [[L.unit(np.array([math.sin(a) * k, math.cos(a) * k, -math.sqrt(1 - k * k)])) for a in J_] for k in (-0.60, -0.25, 0.10, 0.65, 0.96, 0.999)])
    K.closed_tube(b, 'metal_jante', rond(0.340, 0.006), 0.0095, 6, (0, 0, 1.0))
    for k in range(8):                                                    # crampons boulonnés qui mordent la pierre
        a = (k + 0.5) / 8 * math.tau
        d, t = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0])
        o = np.array([CENTRE[0], CENTRE[1], 0])
        L.tube(b, 'metal_fers', [o + d * 0.322 + (0, 0, -0.036), o + d * 0.296 + (0, 0, -0.041), o + d * 0.262 + (0, 0, bombe(0.262) - 0.012), o + d * 0.246 + (0, 0, bombe(0.246) - 0.003)], [0.0200, 0.0190, 0.0150, 0.0060], 6, n=7, up=t, flat=0.40)
        K.dome(b, 'metal_fers', o + d * 0.306 + (0, 0, -0.045), (0, 0, -1.0), 0.0095, 0.7, 6, 1)
    # Énarmes
    for y in (0.10, -0.14):
        L.tube(b, 'cuir_lacet', [(-0.100, y, 0.004), (-0.066, y, 0.046), (0.0, y, 0.058), (0.066, y, 0.046), (0.100, y, 0.004)], [0.016] * 5, 6, n=9, up=(0, 1.0, 0), flat=0.45)
    # Le rat, couronné, sur le haut de la jante ; sa queue pend devant la pierre
    rat, regard, droit, taille = np.array([0.075, CENTRE[1] + 0.3425, 0.030]), (0.10, 0.0, -1.0), (0.21, 1.0, 0.0), 1.34
    M_ = X.repere(regard, droit)
    gc = L.Kitbag()
    R.tourne(gc, 'metal_laiton', [(0.0135, 0.0080), (0.0128, 0.0)], 10, inner=0.0016)
    for k in range(5):
        a = k / 5 * math.tau
        L.tube(gc, 'metal_laiton', [(0.0130 * math.sin(a), 0.006, -0.0130 * math.cos(a)), (0.0155 * math.sin(a), 0.020, -0.0155 * math.cos(a))], [0.0040, 0.0006], 4, n=2)
        K.ball(gc, 'lueur_cristal', (0.0157 * math.sin(a), 0.0205, -0.0157 * math.cos(a)), 0.0026, rows=3, sides=5)
    H.fusionne(b, gc, rat + M_ @ np.array([0.0, 0.0815, -0.054]) * taille, M_ @ L.turn(-0.22, 0, 0.12), taille)
    N.poser_rat(w, 'bouclier', b, rat, regard, droit, taille, [(0.006, 0.006, 0.078), (0.036, 0.006, 0.066), (0.054, 0.005, 0.020), (0.056, 0.000, -0.040), (0.050, -0.034, -0.058), (0.060, -0.075, -0.054), (0.050, -0.112, -0.052)])
    w.bag('bouclier', b, 46)
    # Cristaux qui ont crevé la jante
    g = L.Kitbag()
    for a, n_, long, r, seed in ((-0.86, 7, 0.125, 0.0200, 21), (2.30, 6, 0.100, 0.0175, 24), (-2.55, 3, 0.074, 0.0140, 27)):
        d = np.array([math.sin(a), math.cos(a), 0])
        N.grappe(g, 'lueur_cristal', np.array([CENTRE[0], CENTRE[1], -0.026]) + d * 0.306, d * 0.62 + (0, 0, -0.80), n_, long, r, seed, 0.034, 0.85, 'roche')
    w.bag('bouclier', g, 18)
    matieres(w, lueur)

    def profondeur(t):
        """w (0 au cœur, 1 à la jante) en chaque point peint."""
        x, y = t.P[:, 0] - F(CENTRE[0]), t.P[:, 1] - F(CENTRE[1])
        q, a = np.hypot(x, y), np.arctan2(x, y)
        lit = F(clair * DALLE) * _onde(a).astype(F)
        return np.where(q < lit, F(clair) * q / lit, F(clair) + F(1 - clair) * (q - lit) / (F(DALLE) - lit))

    def pierre(force, envers=0.45):
        def paint(t):
            v = profondeur(t)
            n = L.pmap(lambda p: L.fbm(p, 9, 3, 7), t.P)
            c = bandes(v, t.P, 4, 24)
            c = L.mix(c, (30, 18, 42), np.exp(-(((v - F(clair)) / 0.020) ** 2)) * 0.9)      # bande sombre où la lueur s'arrête
            fissure = L.step(0.975, 0.997, L.pmap(lambda p: L.ridges(p, 7, 2, 9), t.P))
            c = L.mix(c, (206, 190, 214), fissure * 0.35)
            return c * (F(force) * (1.0 + 0.30 * n))[:, None] * np.where(t.G > 2.5, F(envers), F(1.0))[:, None], np.zeros(len(t), F)
        return paint

    def allumee(t):
        c, h = pierre(0.80)(t)
        v = profondeur(t)
        return c * (0.80 - 0.32 * L.step(F(creux), F(clair), v))[:, None], h
    w.paint(agate=pierre(0.72), lueur_agate=allumee, metal_jante=lambda t: E.acier(t, (28, 29, 33), (120, 122, 128), 0.80, 0.35, 6, scratch=1.0), metal_fers=acier(0.45, 0.6, 4), metal_laiton=lambda t: E.laiton(t, seed=5, verdigris=0.10), cuir_lacet=E.cuir((30, 22, 18), (82, 60, 44), seed=3), griffe=E.uni((70, 62, 54)))
    w.finesse('bouclier_lueur_agate', 1.25)
    w.finesse('bouclier_agate', 1.15)
    return w
