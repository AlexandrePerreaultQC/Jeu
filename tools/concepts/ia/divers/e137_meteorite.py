"""137 La météorite : sa roche (rayon 10 m, comme aujourd'hui), le feu de sa chute, son cratère (rayon d'impact 7 m, terre brûlée jusqu'à 12 m) et ses éclats.

Pièces de chaque modèle, toutes autour de (0, 0, 0) comme dans le jeu :
  rocher            la roche ; le jeu la fait tourner sur elle-même pendant la chute ;
  manteau           le feu autour d'elle (images sans fond) ; il ne tourne pas, sa queue suit la ligne d'où elle arrive (COME_FROM) ;
  cratere           le sol soulevé, au plus 0,9 m de haut comme les pierres d'aujourd'hui, à plat au milieu : le golem en sort ;
  brulure           la terre brûlée, à plat, 6 cm au-dessus du sol ;
  eclat_1 à eclat_6 les éclats, semés aux tailles et aux distances du jeu.
On ne voit jamais la roche et le cratère ensemble.

    python e137_meteorite.py <dossier> [choix] [brouillon]"""
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from atelier_divers import *  # noqa: E402,F401,F403
from scipy.spatial import ConvexHull, SphericalVoronoi, Voronoi, cKDTree  # noqa: E402

R, IMPACT, BORD = 10.0, 7.0, 11.9
ARRIERE = unit(np.array((-400.0, 800.0, -260.0)))                                            # d'où elle vient : la queue de feu
SOL = 0.060                                                                                    # les images à plat passent juste au-dessus du terrain
FLAMMES = [(2.6, 9.7, 40, 2, 0.0, 1.0), (5.5, 7.6, 54, 1, 0.37, 1.0), (0.6, 10.4, 24, 3, 0.71, 1.0)]                       # manteau : départ, rayon, longueur, tours, décalage, clarté
CHAUD = {1: 'lave', 2: 'ambre', 3: 'verre_mer'}


# --- Tailler ----------------------------------------------------------------------------------------------------

def enveloppe(p):
    """La peau convexe d'un nuage de points : ses sommets, ses triangles tournés vers le dehors."""
    p = np.asarray(p, float)
    h = ConvexHull(p)
    f = h.simplices.copy()
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    f[np.sum(n * h.equations[:, :3], 1) < 0] = f[np.sum(n * h.equations[:, :3], 1) < 0][:, ::-1]
    used, back = np.unique(f, return_inverse=True)
    return p[used], back.reshape(-1, 3)


def rentrer(poly, d, coins=0, rng=None):
    """Un polygone convexe dont chaque côté recule de d ; coins : combien de pointes cassées."""
    p = np.asarray(poly, float)
    x, y = p[:, 0], p[:, 1]
    if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
        p = p[::-1]
    out = p.copy()
    d = np.broadcast_to(np.asarray(d, float), (len(p),))
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        t = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        n = np.array((t[1], -t[0]))
        out = Ch._clip(out, n[0], n[1], float(n @ a - d[i]))
        if out is None:
            return None
    m = out.mean(0)
    for _ in range(coins):
        c = out[rng.integers(len(out))] - m
        w = math.atan2(c[1], c[0]) + rng.uniform(-0.35, 0.35)
        n = np.array((math.cos(w), math.sin(w)))
        got = Ch._clip(out, n[0], n[1], float(n @ m + n @ c * rng.uniform(0.76, 0.93)))
        out = out if got is None else got
    keep = np.linalg.norm(out - np.roll(out, 1, 0), axis=1) > 0.02 * np.linalg.norm(np.ptp(out, axis=0))
    return out[keep] if keep.sum() > 2 else None


def coque(d, lo, pas):
    """La peau d'un volume échantillonné (d < 0 : dedans) : un sommet par petit cube traversé, deux triangles par arête traversée."""
    s = d < 0
    n = [k - 1 for k in d.shape]
    total = np.zeros(n, np.int16)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                total += s[i:n[0] + i, j:n[1] + j, k:n[2] + k]
    mixte = (total > 0) & (total < 8)
    rang = np.full(n, -1)
    rang[mixte] = np.arange(mixte.sum())
    cubes = np.argwhere(mixte)
    acc, many = np.zeros((len(cubes), 3)), np.zeros(len(cubes))
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for a in (0, 1):
            for b in (0, 1):
                p = cubes.copy()
                p[:, u] += a
                p[:, w] += b
                q = p.copy()
                q[:, ax] += 1
                v0, v1 = d[tuple(p.T)], d[tuple(q.T)]
                hit = (v0 < 0) != (v1 < 0)
                at = p.astype(float)
                at[:, ax] += np.where(hit, v0 / np.where(hit, v0 - v1, 1), 0)
                acc[hit] += at[hit]
                many[hit] += 1
    v = np.asarray(lo, float) + acc / many[:, None] * pas
    faces = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        first, second = [slice(None)] * 3, [slice(None)] * 3
        first[ax], second[ax] = slice(0, -1), slice(1, None)
        m = np.argwhere(s[tuple(first)] != s[tuple(second)])
        m = m[(m[:, u] > 0) & (m[:, w] > 0) & (m[:, u] < n[u]) & (m[:, w] < n[w])]
        eu, ew = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]
        q = np.stack([rang[tuple((m - eu - ew).T)], rang[tuple((m - ew).T)], rang[tuple(m.T)], rang[tuple((m - eu).T)]], 1)
        dehors_ = s[tuple(m.T)]
        q = np.where(dehors_[:, None], q, q[:, ::-1])
        court = np.linalg.norm(v[q[:, 0]] - v[q[:, 2]], axis=1) <= np.linalg.norm(v[q[:, 1]] - v[q[:, 3]], axis=1)
        faces += [np.where(court[:, None], q[:, (0, 1, 2)], q[:, (0, 1, 3)]), np.where(court[:, None], q[:, (0, 2, 3)], q[:, (1, 2, 3)])]
    return v, np.concatenate(faces)


def doux_max(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1)
    return b + (a - b) * h + k * h * (1 - h)


def dalle(bag, fam, mat, poly, place, h, rng, tint=1.0, bas=-0.35, jour=0.62, taille=0.14, pointes=2, penche=None, tuile=1.0):
    """Une plaque taillée, sa paroi rougie au pied. poly : son contour (convexe, autour de l'origine) ; place(q, y) -> le point du contour q à la hauteur y ;
    h : son épaisseur ; jour : jusqu'où monte la chaleur ; penche : une fonction qui la déplace en bloc."""
    move = penche or (lambda p: p)
    n = len(poly)
    m = poly.mean(0)
    k = lambda t: 0.90 + 0.10 * np.clip((t - bas) / (0.66 * h - bas), 0, 1)
    mid = [place(m + (q - m) * 1.0, h * rng.uniform(0.60, 0.72)) for q in poly]
    top = [place(m + (q - m) * (1 - taille * rng.uniform(0.7, 1.4)), h * rng.uniform(0.92, 1.02)) for q in poly]
    inside = [place(m + (poly[rng.integers(n)] - m) * rng.uniform(0.05, 0.50), h * rng.uniform(1.00, 1.13)) for _ in range(pointes)]
    low = [place(m + (q - m) * 0.90, bas) for q in poly]
    v, f = enveloppe(move(np.array(low + mid + top + inside)))
    maille(bag, mat, v, f, tint, tuile=tuile)
    if jour > 0:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([mid, mid[:1]]), axis=0), axis=1))]) / TILE['joint1'][0] + rng.random()
        y0, y1 = bas * 0.30, h * jour
        for i in range(n):
            a, b = m + (poly[i] - m) * (k(y0) + 0.012), m + (poly[(i + 1) % n] - m) * (k(y0) + 0.012)
            c, d = m + (poly[(i + 1) % n] - m) * (k(y1) + 0.012), m + (poly[i] - m) * (k(y1) + 0.012)
            bag.add('joint%d' % fam, move(np.array([place(a, y0), place(b, y0), place(c, y1), place(d, y1)])), ((0, 1, 2), (0, 2, 3)), ((s[i], 0.98), (s[i + 1], 0.98), (s[i + 1], 0.02), (s[i], 0.02)), 1.0)
    return bag


def eclat_taille(bag, mat, rng, taille=(1.0, 0.8, 0.9), n=13, tint=1.0, chaud=None, part=0.0, at=(0, 0, 0)):
    """Un éclat à facettes, dans une boule de diamètre 1 ; chaud, part : la matière qui luit et sa part des faces."""
    p = unit(rng.normal(size=(n, 3))) * rng.uniform(0.36, 0.5, (n, 1)) * np.asarray(taille, float) + np.asarray(at, float)
    v, f = enveloppe(p)
    if chaud is None:
        return maille(bag, mat, v, f, tint)
    fn = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    vive = fn @ unit(rng.normal(size=3)) > 1 - 2 * part
    if vive.any():
        maille(bag, chaud, v, f[vive], 1.0)
    return maille(bag, mat, v, f[~vive], tint)


# --- La chute ------------------------------------------------------------------------------------------------------

def manteau(e, fam, couches, proue=None):
    """Le feu autour de la roche : des jupes de flammes qui partent de ses flancs vers la queue. couches : [(départ sur l'axe, rayon, longueur, tours de l'image, décalage, clarté)] ;
    proue : (rayon, ouverture en degrés, clarté) de l'air qui brûle devant elle."""
    b = e.legere('manteau')
    w = ARRIERE
    u0 = unit(np.cross(w, Y))
    v0 = np.cross(w, u0)
    a = np.linspace(0, TAU, 49)
    rond_ = np.cos(a)[:, None] * u0 + np.sin(a)[:, None] * v0
    for depart, r, long, tours, dec, clair in couches:
        t = np.linspace(0, 1, 15)
        axe = depart + long * t ** 1.25
        q = r * (1 + 0.16 * np.sin(np.pi * np.clip(t * 2.4, 0, 1))) * (1 - 0.80 * step(0.10, 1.0, t))
        ride = 1 + 0.06 * np.sin(3 * a[:, None] + 9 * t[None] + 6 * dec) * step(0.05, 0.4, t)[None]
        lent = (1.5 * np.sin(3 * a + 5 * dec) + 1.1 * np.sin(7 * a + 11 * dec) + 0.7 * np.sin(12 * a))[:, None] * (1 - t[None]) ** 3   # il ne part pas partout du même endroit
        P = w * (axe[None] + lent)[..., None] + rond_[:, None] * (q[None] * ride)[..., None]
        uv = np.stack([np.repeat((a / TAU * tours + dec)[:, None], len(t), 1), np.repeat((0.06 + 0.93 * t)[None], len(a), 0)], -1)
        grid(b, 'manteau%d' % fam, P, uv, np.full(P.shape, clair), np.broadcast_to(rond_[:, None], P.shape))
    if proue:
        r, ouvre, clair = proue
        q = np.radians(np.linspace(0, ouvre, 9))
        P = (-w * np.cos(q)[None, :, None] + rond_[:, None] * np.sin(q)[None, :, None]) * r
        uv = np.stack([np.repeat((a / TAU * 3)[:, None], len(q), 1), np.repeat((0.015 + 0.30 * np.linspace(0, 1, 9) ** 1.6)[None], len(a), 0)], -1)
        grid(b, 'manteau%d' % fam, P, uv, np.full(P.shape, clair), P / r)
    return b


# --- Le cratère -------------------------------------------------------------------------------------------------------

def brulure(e, fam, r=12.6, suie=8.6, tours=5, graine=0.0):
    """La terre brûlée : une tache ronde, et par-dessus des rayons de suie de longueurs inégales."""
    b = e.legere('brulure')
    disque(b, 'suie%d' % fam, suie, SOL - 0.006, 48)
    a, t = np.linspace(0, TAU, 73), np.linspace(0, 1, 9)
    loin = r * (1 + 0.08 * np.sin(3 * a + 1 + graine) + 0.06 * np.sin(5 * a + 2.2 * graine) + 0.03 * np.sin(11 * a))
    P = np.stack([np.sin(a)[:, None] * loin[:, None] * t, np.full((73, 9), SOL), np.cos(a)[:, None] * loin[:, None] * t], -1)
    uv = np.stack([np.repeat((a / TAU * tours + graine)[:, None], 9, 1), np.repeat((0.004 + 0.99 * t)[None], 73, 0)], -1)
    grid(b, 'brulure%d' % fam, P, uv, np.ones(P.shape), np.broadcast_to(Y, P.shape))
    return b


def bourrelet(bag, mat, r0, r1, haut, sommet=0.32, graine=0, tint=1.0, n=88, rangs=9, trous=0.0, fond=-0.04):
    """La terre soulevée tout autour : haute de « haut » vers « sommet » (part de sa largeur, depuis le dedans), inégale, coupée de trous."""
    a, t = np.linspace(0, TAU, n + 1), np.linspace(0, 1, rangs)
    dehors_ = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    force = np.clip(0.72 + 0.62 * bruit3(dehors_ * 1.0, 31 + graine, 3.2, 3) - trous, 0.06, 1.25)
    force[-1] = force[0]
    ri = r0 * (1 + 0.07 * np.sin(4 * a + graine) + 0.05 * np.sin(9 * a + 2 * graine))
    ro = r1 * (1 + 0.08 * np.sin(3 * a + 1.7 * graine) + 0.05 * np.sin(8 * a))
    r = ri[:, None] + (ro - ri)[:, None] * t
    form = np.where(t < sommet, np.sin(np.clip(t / sommet, 0, 1) * np.pi / 2) ** 0.8, np.clip(1 - (t - sommet) / (1 - sommet), 0, 1) ** 1.7)
    P = np.stack([np.sin(a)[:, None] * r, 0 * r, np.cos(a)[:, None] * r], -1)
    motte = bruit3(P.reshape(-1, 3) * (1, 0, 1), 57 + graine, 2.1, 3).reshape(r.shape)
    motte[-1] = motte[0]
    P[..., 1] = fond + (haut - fond) * form * force[:, None] * (1 + 0.42 * motte)
    P[:, 0, 1] = P[:, -1, 1] = fond
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    N_ = unit(np.cross(e2, e1))
    c = np.asarray(tint, float) * ((0.82 + 0.30 * form[None] + 0.25 * motte) * (1 - 0.5 * step(0.70, 1.0, t)[None]))[..., None]
    return grid(bag, mat, P, P[..., (0, 2)] / np.asarray(TILE[mat]), np.clip(np.broadcast_to(c, P.shape), 0, 1.4), N_)


def chemin(rng, r0, angle, long, pas=(0.40, 0.85), zig=0.55):
    """Une fêlure qui s'éloigne du centre : une ligne brisée, à plat."""
    p = [np.array((math.sin(angle), math.cos(angle))) * r0]
    a, fait = angle, 0.0
    while fait < long:
        a = angle + (a - angle) * 0.35 + rng.uniform(-zig, zig)
        k = rng.uniform(*pas)
        p.append(p[-1] + np.array((math.sin(a), math.cos(a))) * k)
        fait += k
    return np.array(p)


def fissure(bag, fam, terre, pts, large, levre=0.17, haut=0.055, tint=1.0, rng=None, y=SOL):
    """Une fêlure ouverte dans le sol : le feu au fond, ses parois rougies, la terre soulevée des deux côtés. large : sa demi-largeur, à chaque point."""
    p = np.asarray(pts, float)
    n = len(p)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    s = np.stack([d[:, 1], -d[:, 0]], 1)
    w = np.broadcast_to(np.asarray(large, float), (n,))
    k = np.clip(w / max(w.max(), 1e-6), 0.25, 1)
    bump = (rng.uniform(0.65, 1.35, (n, 2)) if rng is not None else np.ones((n, 2))) * k[:, None]
    at = lambda off, h: np.stack([p[:, 0] + s[:, 0] * off, np.broadcast_to(h, (n,)), p[:, 1] + s[:, 1] * off], 1)
    long = lengths(np.stack([p[:, 0], 0 * p[:, 0], p[:, 1]], 1))
    g, hg = levre * bump[:, 0], y + haut * bump[:, 0]
    r_, hr = levre * bump[:, 1], y + haut * bump[:, 1]
    fond = y + 0.012
    rows = [at(-w - g, y - 0.06), at(-w - g * 0.28, hg), at(-w * 0.86, fond), at(w * 0.86, fond), at(w + r_ * 0.28, hr), at(w + r_, y - 0.06)]
    for i, mat in enumerate((terre, 'joint%d' % fam, CHAUD[fam], 'joint%d' % fam, terre)):
        P = np.stack([rows[i], rows[i + 1]], 1)
        nn = unit(np.cross(np.gradient(P, axis=0), (P[:, 1] - P[:, 0])[:, None]))
        nn *= np.sign(nn[..., 1:2] + 1e-9)
        if mat.startswith('joint'):
            v = (0.30, 0.98) if i == 1 else (0.98, 0.30)
            uv = np.stack([np.repeat((long / 2.6)[:, None], 2, 1), np.repeat(np.array(v)[None], n, 0)], -1)
        else:
            uv = P[..., (0, 2)] / np.asarray(TILE[mat])
        c = teinte(tint if mat == terre else 1.0)
        flip = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] < 0
        grid(bag, mat, P, uv, np.broadcast_to(c, P.shape), nn, flip)
    return bag


def felures(bag, fam, terre, rng, count=11, r0=4.6, long=(3.4, 6.6), large=(0.10, 0.19), tint=1.0, bras=0.7, **how):
    """Les fêlures du jeu : onze, tout autour, qui s'amincissent en s'éloignant ; elles se divisent. Rend leurs lignes."""
    out = []
    for k in range(count):
        a = TAU * k / count + rng.uniform(-0.22, 0.22)
        p = chemin(rng, r0 * rng.uniform(0.92, 1.08), a, rng.uniform(*long))
        w = rng.uniform(*large) * np.clip(1 - np.linspace(0, 1, len(p)) ** 1.5, 0.05, 1)
        fissure(bag, fam, terre, p, w, tint=tint, rng=rng, **how)
        out.append(p)
        for _ in range(2):
            if rng.random() < bras and len(p) > 4:
                i = int(rng.integers(1, len(p) - 2))
                way = math.atan2(*(p[i + 1] - p[i])) + rng.choice((-1, 1)) * rng.uniform(0.5, 0.95)
                q = chemin(rng, 0, way, rng.uniform(0.9, 2.2), (0.30, 0.60)) + p[i]
                fissure(bag, fam, terre, q, w[i] * 0.72 * np.clip(1 - np.linspace(0, 1, len(q)) ** 1.4, 0.05, 1), levre=0.12, tint=tint, rng=rng)
                out.append(q)
    return out


def semis_du_jeu(e, sortes, count=40, haut=0.30, debout=False):
    """Les pierres du jeu : la même loi de distance et de taille (rayon 0,18 à 0,75 m, plus petites au loin). La maille mesure 1 m."""
    rng = e.rng
    places = {n: [] for n in sortes}
    for k in range(count):
        a = TAU * (k * 0.381966 + rng.uniform(-0.03, 0.03))
        d = IMPACT * 0.62 + (BORD * 1.22 - IMPACT * 0.62) * rng.random() ** 1.5
        size = rng.uniform(0.22, 0.75) * (1 - 0.55 * d / (BORD * 1.25))
        turned = (rng.uniform(0, 360), rng.uniform(-25, 25) if debout else rng.uniform(0, 360), rng.uniform(-25, 25) if debout else rng.uniform(0, 360))
        places[sortes[k % len(sortes)]].append(((math.sin(a) * d, SOL + size * haut, math.cos(a) * d), turned, 2 * size))
    for n, q in places.items():
        e.semer(n, q)
    return places


def finir_lot(e, solides, fam, couleur):
    """Ombrage : la roche seule en l'air, le cratère au sol ; les lueurs de nuit."""
    e.groupes = [(['rocher'], 40.0), (solides, 0.0)]
    e.sans_ombre = {'rocher'}
    e.pose = False                                                                             # la terre brûlée fait déjà le tour du cratère
    for k in range(3):                                                                      # les trois fumées du jeu
        a = TAU * k / 3 + 0.7
        e.partie('cratere').smokes.append([math.sin(a) * 1.7, 0.3, math.cos(a) * 1.7, 0.9, 5.5])


# --- 1. Le cœur de braise ---------------------------------------------------------------------------------------------

def lame_de_verre(bag, fam, mat, pied, sens, dos, long, large, rng, tint=1.0, chaude=0.36):
    """Une longue lame d'obsidienne : quatre pans inégaux, la pointe en biais, le pied encore rouge."""
    d = unit(sens)
    s = unit(np.cross(d, np.asarray(dos, float) + rng.normal(size=3) * 0.25))
    n = np.cross(s, d)
    t = np.array((0.0, chaude, 0.70, 1.0))
    w = np.array((0.62, 1.0, 0.72, 0.0)) * large / 2
    ep = w * rng.uniform(0.38, 0.55)
    k = rng.uniform(-0.45, 0.45)
    axe = np.asarray(pied, float) + d * (t * long)[:, None] - n * (0.10 * long * t ** 2)[:, None] + s * (rng.uniform(-0.05, 0.05) * long * t ** 2)[:, None]
    rings = np.stack([axe - s * w[:, None], axe + n * ep[:, None] + s * (k * w)[:, None], axe + s * w[:, None], axe - n * (0.8 * ep)[:, None] - s * (0.6 * k * w)[:, None]], 1)
    m = rings.mean(1)
    for j in range(4):
        a, b = rings[:, j], rings[:, (j + 1) % 4]
        q = np.array([a[0], b[0], b[1], a[1]])
        if np.dot(np.cross(q[1] - q[0], q[3] - q[0]), q.mean(0) - m[:2].mean(0)) < 0:
            a, b = b, a
        u = rng.random()
        bag.add('joint%d' % fam, [a[0], b[0], b[1], a[1]], ((0, 1, 2), (0, 2, 3)), ((u, 0.98), (u + large / 2.6, 0.98), (u + large / 2.6, 0.02), (u, 0.02)), 1.0)
        maille(bag, mat, [a[1], b[1], b[2], a[2], (a[3] + b[3]) / 2], [(0, 1, 2), (0, 2, 3), (3, 2, 4)], tint)
    return bag


def braise(e):
    rng = e.rng
    b = e.partie('rocher')
    R0 = 8.15
    v, f = ico(4)
    maille(b, 'lave', v * (R0 + 0.25 * bruit3(v, 5, 3.0, 3))[:, None], f, 1.0, 1.0)
    N_ = 84
    graines = unit(fibonacci(N_) + rng.normal(size=(N_, 3)) * 0.075)
    sv = SphericalVoronoi(graines)
    sv.sort_vertices_of_regions()
    nues = {int(np.argmax(graines @ unit(d))) for d in ((0.55, -0.62, 0.62), (-0.80, -0.25, 0.60), (0.30, -0.30, -0.90))}       # là où la croûte a sauté
    for k, reg in enumerate(sv.regions):
        c = unit(sv.vertices[reg].mean(0))
        e1 = unit(np.cross(c, (0.31, 1.0, 0.17)))
        e2 = np.cross(c, e1)
        q = sv.vertices[reg]
        q = q / (q @ c)[:, None] - c
        poly = np.stack([q @ e1, q @ e2], 1)
        devant = step(-0.2, 0.9, float(c @ -ARRIERE))                                          # face au vent, la pierre a fondu : de larges joints
        if k in nues:
            for _ in range(4):
                off = unit(c + e1 * rng.uniform(-0.13, 0.13) + e2 * rng.uniform(-0.13, 0.13))
                o = Bag()
                eclat_taille(o, 'obsidienne', rng, (1.0, 0.8, 0.7), 11, rng.uniform(0.9, 1.3))
                b.merge(o, off * (R0 + 0.25), rng.uniform(0, 360), rng.uniform(0, 360), 0, rng.uniform(0.7, 1.5))
            continue
        poly = rentrer(poly, (0.13 + 0.16 * devant) / R0 * rng.uniform(0.8, 1.3, len(poly)), int(rng.integers(0, 3)), rng)
        if poly is None:
            continue
        h = np.clip(1.45 + 0.75 * float(bruit3(c[None], 77, 2.2, 3)[0]) + rng.uniform(-0.25, 0.35), 0.75, 2.5)
        place = lambda p, y, c=c, e1=e1, e2=e2: unit(c + p[0] * e1 + p[1] * e2) * (R0 + y)
        ax, w = unit(rng.normal(size=3)), math.radians(rng.normal(0, 5.0) if rng.random() < 0.8 else rng.choice((-1, 1)) * rng.uniform(9, 17))
        axe = unit(ax - c * (ax @ c))
        m = c * (R0 + h * 0.4)
        K = np.array(((0, -axe[2], axe[1]), (axe[2], 0, -axe[0]), (-axe[1], axe[0], 0)))
        rot = np.eye(3) + math.sin(w) * K + (1 - math.cos(w)) * K @ K
        bouge = lambda p, rot=rot, m=m: (p - m) @ rot.T + m
        t = rng.uniform(0.85, 1.35)
        dalle(b, 1, 'obsidienne', poly, place, h, rng, (t * 1.02, t, t * rng.uniform(0.96, 1.04)), jour=rng.uniform(0.50, 0.72), penche=bouge, tuile=2.2)
    # la chevelure de lames, couchée par le vent de la chute
    crete = unit(np.cross(ARRIERE, X))
    for k in range(84):
        a, w = rng.uniform(-1.22, 0.95), rng.normal(0, 0.27)
        o = unit(ARRIERE * math.cos(a) + crete * math.sin(a) + np.cross(ARRIERE, crete) * w)
        force = math.cos(a * 0.92) * math.exp(-(w / 0.52) ** 2)
        long = (2.6 + 5.4 * force) * rng.uniform(0.75, 1.2)
        lame_de_verre(b, 1, 'obsidienne', o * (R0 + 0.35), unit(o * 0.72 + ARRIERE * 0.80 + rng.normal(size=3) * 0.10), o - ARRIERE * 0.6, long, (0.80 + 0.75 * force) * rng.uniform(0.8, 1.25), rng, rng.uniform(0.95, 1.45))
    manteau(e, 1, FLAMMES)

    # le cratère : la croûte s'est refermée en dalles au milieu, soulevées sur le bord
    c = e.partie('cratere')
    brulure(e, 1)
    a = np.linspace(0, TAU, 61)
    q = 5.4 * (1 + 0.06 * np.sin(5 * a) + 0.05 * np.sin(8 * a + 1))
    P = np.stack([np.stack([np.sin(a) * q * k, np.full(61, SOL + 0.012), np.cos(a) * q * k], 1) for k in (0.0, 0.5, 1.0)], 1)
    grid(c, 'lave', P, P[..., (0, 2)] / 3.4, np.ones(P.shape), np.broadcast_to(Y, P.shape))
    bourrelet(c, 'terre_cuite_ciel', 4.7, 8.6, 0.34, 0.30, 1, 1.15, trous=0.05)
    g = 1.32
    pts = np.array([(i * g + (j % 2) * g / 2, j * g * 0.87) for i in range(-8, 9) for j in range(-9, 10)], float) + rng.uniform(-0.24, 0.24, (17 * 19, 2))
    vor = Voronoi(pts)
    for i, reg in enumerate(vor.point_region):
        verts = vor.regions[reg]
        r = float(np.linalg.norm(pts[i]))
        if -1 in verts or r > 6.9 or not verts:
            continue
        if r > 5.0 and rng.random() < 0.40 or r > 3.4 and rng.random() < 0.10:
            continue
        poly = rentrer(vor.vertices[verts], rng.uniform(0.045, 0.085) + 0.02 * (r > 3), int(rng.integers(0, 2)), rng)
        if poly is None:
            continue
        at = poly.mean(0)
        o = np.array((at[0], 0, at[1])) / max(r, 1e-6)
        leve = 0.0 if r < 2.5 else rng.uniform(2, 9) if r < 3.9 else rng.uniform(16, 38)
        fine = 0.075 if r < 3.9 else rng.uniform(0.12, 0.22)
        size = float(np.abs((poly - at) @ o[[0, 2]]).max())
        axe = np.cross(Y, o)
        w = math.radians(leve)
        K = np.array(((0, -axe[2], axe[1]), (axe[2], 0, -axe[0]), (-axe[1], axe[0], 0)))
        rot = np.eye(3) + math.sin(w) * K + (1 - math.cos(w)) * K @ K
        bord = np.array((at[0], 0.02, at[1])) + o * size * 0.55
        bouge = lambda p, rot=rot, m=bord: (p - m) @ rot.T + m
        t = rng.uniform(0.95, 1.45)
        dalle(c, 1, 'obsidienne', poly, lambda p, y: np.array((p[0], SOL + 0.012 + y, p[1])), fine, rng, t, bas=-0.05, jour=0.75, taille=0.10, pointes=2, penche=bouge)
    felures(c, 1, 'terre_cuite_ciel', rng, 11, 5.4, (3.0, 6.0), (0.09, 0.18), 1.2)
    for k in range(6):
        o = e.partie('eclat_%d' % (k + 1))
        eclat_taille(o, 'obsidienne', rng, ((1.0, 0.75, 0.9), (1.0, 0.55, 0.8), (0.8, 1.0, 0.7), (1.0, 0.6, 1.0), (0.9, 0.9, 0.9), (1.0, 0.45, 0.6))[k], 15, 1.25, 'lave' if k % 2 == 0 else None, 0.16)
    semis_du_jeu(e, ['eclat_%d' % (k + 1) for k in range(6)], 42)
    c.halos.append([0, 0.6, 0, 'ff5a1e', 6.5])
    c.lights.append([0, 1.6, 0, 'ff6a28', 12.0, 1.7])
    finir_lot(e, ['cratere'], 1, 'ff5a1e')


# --- 2. L'étoile de fer -----------------------------------------------------------------------------------------------

def geode(bag, vers_, plan, creux, rng, cristaux, relief):
    """Une géode ouverte dans une cassure plate : des bandes de fer, d'agate et d'or autour d'un creux tapissé d'ambre. vers_ : la direction de la cassure ; plan : sa distance ;
    creux(angle) : le rayon du trou ; relief(p) : ce que la cassure a d'inégal."""
    m = face(vers_, Y)
    a = np.linspace(0, TAU, 97)
    q = creux(a)
    q[-1] = q[0]
    big = float(q.mean())
    bord = np.stack([np.cos(a), np.sin(a)], 1)
    b = Bag()
    rangs = [(1.36, 'fer_ciel', 0.55, 0.02), (1.27, 'or_ancien', 0.95, 0.16), (1.21, 'marbre_noir', 1.5, 0.05), (1.14, 'marbre', 0.74, 0.12), (1.075, 'or_ancien', 1.15, 0.24), (1.00, 'ambre', 0.95, 0.10)]
    for (k0, mat, t, h0), (k1, h1) in zip(rangs, [(r[0], r[3]) for r in rangs[1:]] + [(0.90, -0.55)]):
        ks = np.linspace(k0, k1, 3)
        hs = np.array((h0, (h0 + h1) / 2 + 0.05, h1))
        xy = bord[:, None] * (q[:, None] * ks * (1 + 0.012 * np.sin(17 * a)[:, None] * np.sin(9 * ks)))[..., None]
        P = np.concatenate([xy, (hs[None] + relief(xy))[..., None]], -1)
        n = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        n *= np.sign(n[..., 2:])
        uv = np.stack([np.repeat((a * big / TILE[mat][0])[:, None], 3, 1), np.repeat((ks * big / TILE[mat][1])[None], 97, 0)], -1)
        grid(b, mat, P, uv, np.broadcast_to(teinte(t), P.shape), n, np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[2] < 0)
    s = np.linspace(0, 1, 10)                                                                 # le fond du creux
    xy = bord[:, None] * (q[:, None] * 0.90 * np.cos(s * np.pi / 2))[..., None]
    P = np.concatenate([xy, np.broadcast_to((-0.55 - 0.78 * big * np.sin(s * np.pi / 2))[None], (97, 10))[..., None]], -1)
    n = unit(np.array((0, 0, 0.3 * big)) - P)
    grid(b, 'ambre', P, P[..., :2] / 3.0, np.broadcast_to((0.95 - 0.35 * s)[None, :, None], P.shape), n, np.dot(np.cross(P[0, 5] - P[0, 4], P[1, 4] - P[0, 4]), n[0, 4]) < 0)
    for k in range(cristaux):
        u = 1 - (k + 0.5) / cristaux * 0.97                                                    # du bord (0) au fond (1)
        w = k * 2.39996
        i = int((w % TAU) / TAU * 96)
        r = q[i] * 0.93 * math.cos(u * np.pi / 2)
        p = np.array((math.cos(w) * r, math.sin(w) * r, -0.50 - 0.74 * big * math.sin(u * np.pi / 2)))
        d = unit(unit(np.array((0, 0, 0.55 * big)) - p) + rng.normal(size=3) * 0.24)
        long = big * (0.24 + 0.46 * u ** 0.8) * rng.uniform(0.70, 1.30)
        cristal(b, 'ambre', p - d * 0.15, d, long, long * rng.uniform(0.15, 0.23), rng, (rng.uniform(0.70, 1.15),) * 3, 6, 0.28)
    for k in range(int(cristaux * 0.35)):                                                     # des cubes d'or sur les bords
        w = rng.uniform(0, TAU)
        r = float(np.interp(w, a, q)) * rng.uniform(1.0, 1.30)
        size = rng.uniform(0.16, 0.46)
        xy = np.array((math.cos(w) * r, math.sin(w) * r))
        block(b, 'or_ancien', (*xy, 0.12 + float(relief(xy[None])[0])), (size,) * 3, 1.25, turn(*rng.uniform(0, 90, 3)), 0.0)
    return bag.merge(b, unit(vers_) * plan, matrix=m)


def etoile_de_fer(e):
    rng = e.rng
    b = e.partie('rocher')
    pas = 0.19
    x = np.arange(-12.2, 12.2, pas).astype(np.float32)
    P = np.stack(np.meshgrid(x, x, x, indexing='ij'), -1).reshape(-1, 3)
    forme = np.array((1.04, 0.92, 1.0))
    base = lambda p: np.linalg.norm(p / forme, axis=1) - 9.9 - 0.75 * bruit3(p, 41, 0.17, 2)
    d = base(P)
    for v in ((-0.9, 0.5, 0.3), (0.2, -1, 0.35), (-0.3, -0.2, -1), (0.9, 0.1, -0.7), (-0.5, -0.8, 0.6)):       # de grandes cassures anciennes
        d = doux_max(d, P @ unit(np.array(v)) - rng.uniform(8.3, 9.0), 0.7)
    dirs = unit(fibonacci(210) + rng.normal(size=(210, 3)) * 0.10)                             # les coups de pouce que l'air laisse dans le fer
    loin = np.linspace(6.5, 11.5, 60)
    D = d.reshape(len(x), len(x), len(x))
    lire = lambda q: D[tuple(np.clip(np.rint((q - x[0]) / pas).astype(int), 0, len(x) - 1).T)]
    for c in dirs:
        line = lire(c * loin[:, None])
        at = c * loin[int(np.argmin(np.abs(line)))]
        r, fond = rng.uniform(1.25, 2.6), rng.uniform(0.38, 0.72)
        o = at + c * (r - fond)
        lo = np.clip(((o - r - 0.6 - x[0]) / pas).astype(int), 0, len(x) - 1)
        hi = np.clip(((o + r + 0.6 - x[0]) / pas).astype(int) + 2, 1, len(x))
        s = tuple(slice(i, j) for i, j in zip(lo, hi))
        g = np.stack(np.meshgrid(x[s[0]], x[s[1]], x[s[2]], indexing='ij'), -1)
        D[s] = doux_max(D[s], r - np.linalg.norm(g - o, axis=-1), 0.14)
    d = D.reshape(-1)
    geodes = ((unit(np.array((0.42, 0.12, 0.90))), 5.2, 4.9, 74, 1), (unit(np.array((-0.72, -0.30, -0.62))), 6.9, 3.0, 40, 2), (unit(np.array((-0.62, 0.62, 0.48))), 8.1, 1.75, 26, 3))
    for vers_, plan, r, count, g in geodes:
        relief = lambda xy, g=g: 0.14 * np.sin(xy[..., 0] * 1.1 + g) * np.sin(xy[..., 1] * 0.9 + 2 * g) + 0.05 * np.sin(xy[..., 0] * 2.9 + xy[..., 1] * 2.3)
        creux = lambda a, g=g, r=r: r * (1 + 0.10 * np.sin(2 * a + g) + 0.07 * np.sin(3 * a + 2.1 * g) + 0.03 * np.sin(7 * a + g))
        m = face(vers_, Y)
        q = P @ m
        q[:, 2] -= plan
        d = doux_max(d, q[:, 2] - relief(q[:, :2]), 0.10)
        flat = np.hypot(q[:, 0], q[:, 1])
        trou = np.maximum(flat - creux(np.arctan2(q[:, 1], q[:, 0])) * 1.10, -q[:, 2] - r * 1.0)
        d = np.maximum(d, -trou)
        geode(b, vers_, plan, creux, rng, count, relief)
    fente = np.full(len(P), 9.0)                                                              # trois fentes par où l'on voit le dedans
    for v, c, large in (((0.80, -0.55, 0.10), 0.6, 0.23), ((-0.25, 0.75, 0.62), -1.0, 0.20), ((-0.62, 0.1, 0.78), 1.4, 0.17)):
        u = unit(np.array(v))
        fente = np.minimum(fente, np.abs(P @ u - c + 0.75 * bruit3(P, 61, 0.55, 2)) - large * 1.5 * (0.80 + 0.70 * np.clip(bruit3(P, 67, 0.30, 1) + 0.35, 0, 1)))
    d = np.maximum(d, -np.maximum(fente, 7.7 - np.linalg.norm(P, axis=1)))
    v, f = coque(d.reshape(D.shape).astype(float), (x[0],) * 3, pas)
    garde = np.ones(len(f), bool)
    m_ = v[f].mean(1)
    garde &= np.linalg.norm(m_, axis=1) > 7.4                                                  # le fond des fentes et des creux ne se voit pas
    for vers_, plan, r, *_ in geodes:
        q = m_ @ face(vers_, Y)
        dedans = np.hypot(q[:, 0], q[:, 1]) < r * 1.32
        garde |= np.abs(q[:, 2] - plan) < 0.5
        garde &= ~(dedans & (q[:, 2] < plan - 0.45) & (q[:, 2] > 0))
    f = f[garde]
    used, back = np.unique(f, return_inverse=True)
    v, f = v[used], back.reshape(-1, 3)
    v, f = alleger(v, f, 12500)
    n = lisses(v, f)
    voisins = cKDTree(v).query(v, k=14)[1]
    bosse = np.sum((v - v[voisins].mean(1)) * n, 1)                                            # les crêtes polies, les creux noircis
    t = np.clip(0.80 + 2.6 * np.clip(bosse, -0.16, 0.16), 0.40, 1.25)
    t *= 1 - 0.38 * step(0.1, 0.6, bruit3(v, 71, 0.35, 3))
    maille(b, 'fer_ciel', v, f, t[:, None] * np.array((1.0, 0.95, 0.86)), 0.82)
    w, g = ico(4)                                                                              # le coeur, qui luit au fond des fentes sans boucher les géodes
    w = w * forme * 7.55
    ok = np.ones(len(w), bool)
    for vers_, plan, r, *_ in geodes:
        z = w @ face(vers_, Y)
        ok &= (z[:, 2] < plan - 0.25) & ((np.hypot(z[:, 0], z[:, 1]) > r * 1.0) | (z[:, 2] < 0))
    maille(b, 'vif2', w, g[ok[g].all(1)], (0.70, 0.36, 0.14), 1.0)
    manteau(e, 2, FLAMMES)

    # le cratère : le sol s'est changé en pavés d'ambre, des cristaux ont poussé tout autour
    c = e.partie('cratere')
    brulure(e, 2, graine=1.0)
    disque(c, 'or_ancien', 3.7, SOL + 0.014, 40, tint=0.55)
    g = 0.86
    for i in range(-6, 7):
        for j in range(-6, 7):
            p = np.array((i * g + (j % 2) * g / 2, j * g * 0.866))
            r = float(np.linalg.norm(p))
            if r > 3.75:
                continue
            a = np.arange(6) / 6 * TAU + np.pi / 6
            poly = np.stack([np.cos(a), np.sin(a)], 1) * g * 0.545 * rng.uniform(0.93, 1.0, (6, 1)) + p
            haut = 0.05 + 0.03 * rng.random() + (rng.uniform(0.02, 0.24) if r > 2.7 else 0)
            t = rng.uniform(0.62, 1.05)
            low, mid, top = (np.concatenate([poly * 1.0 if k == 1.0 else p + (poly - p) * k, np.full((6, 1), h)], 1)[:, (0, 2, 1)] for k, h in ((1.0, SOL - 0.02), (0.97, SOL + haut - 0.02), (0.84, SOL + haut)))
            v, f = enveloppe(np.vstack([low, mid, top]))
            maille(c, 'ambre', v, f, (t, t, t))
    bourrelet(c, 'terre_cuite_ciel', 3.9, 8.4, 0.34, 0.34, 2, (2.0, 1.45, 0.95), trous=0.02)
    for k in range(26):                                                                       # la couronne de cristaux, penchés vers le dehors
        a = TAU * k / 26 + rng.uniform(-0.08, 0.08)
        if rng.random() < 0.16:
            continue
        o = np.array((math.sin(a), 0, math.cos(a)))
        r = rng.uniform(4.25, 5.7)
        for q in range(int(rng.integers(4, 8))):
            off = o * (r + rng.uniform(-0.45, 0.45)) + np.cross(Y, o) * rng.uniform(-0.55, 0.55)
            long = rng.uniform(0.35, 1.05) if q else rng.uniform(0.85, 1.25)
            d = unit(Y * 0.75 + o * rng.uniform(0.35, 1.05) + np.cross(Y, o) * rng.uniform(-0.45, 0.45))
            cristal(c, 'ambre', off, d, long, long * rng.uniform(0.13, 0.20), rng, (rng.uniform(0.80, 1.08),) * 3, 6, 0.30)
    for p in felures(c, 2, 'terre_cuite_ciel', rng, 11, 5.6, (3.0, 5.6), (0.09, 0.17), (1.9, 1.4, 0.95)):
        for q in p[1:-1:2]:
            for _ in range(int(rng.integers(1, 4))):
                w = rng.uniform(0, TAU)
                long = rng.uniform(0.16, 0.42)
                cristal(c, 'ambre', (q[0] + 0.12 * math.sin(w), SOL, q[1] + 0.12 * math.cos(w)), unit((0.6 * math.sin(w), 1, 0.6 * math.cos(w))), long, long * 0.17, rng, 0.95, 5, 0.3)
    for k in range(6):
        o = e.partie('eclat_%d' % (k + 1))
        if k < 4:                                                                              # du fer aux mêmes coups de pouce
            v, f = ico(3)
            q = np.ones(len(v))
            for h in unit(rng.normal(size=(9, 3))):
                q = np.minimum(q, 1 - 0.34 * np.sqrt(np.clip(1 - (np.arccos(np.clip(v @ h, -1, 1)) / rng.uniform(0.5, 0.85)) ** 2, 0, 1)))
            v, f = alleger(v * q[:, None] * 0.5 * np.array((1.0, rng.uniform(0.6, 0.9), rng.uniform(0.7, 1.0))), f, 220)
            bosse = np.linalg.norm(v, axis=1)
            maille(o, 'fer_ciel', v, f, np.clip(0.80 + 2.6 * (bosse - 0.36), 0.55, 1.35), 0.55, 0.5)
            if k % 2:
                for _ in range(5):
                    d = unit((rng.normal() * 0.4, 1, rng.normal() * 0.4))
                    cristal(o, 'ambre', d * 0.24, d, 0.36, 0.06, rng, 1.0, 5)
        else:
            for _ in range(5):
                d = unit(rng.normal(size=3))
                cristal(o, 'ambre', -d * 0.28, d, rng.uniform(0.6, 0.95), rng.uniform(0.09, 0.14), rng, rng.uniform(0.85, 1.05), 6)
    semis_du_jeu(e, ['eclat_%d' % (k + 1) for k in range(6)], 42)
    c.halos.append([0, 0.6, 0, 'ff9a2e', 6.5])
    c.lights.append([0, 1.6, 0, 'ffa040', 12.0, 1.5])
    finir_lot(e, ['cratere'], 2, 'ff9a2e')


# --- 3. L'ammonite du ciel ---------------------------------------------------------------------------------------------

PAS_SPIRE, COTES = 1.68, 20                                                                    # de combien un tour est plus grand que le suivant ; côtes par tour


def spirale(t, phi, k=1.0, grand=10.0, debut=-0.70, nervures=True):
    """Un point de la coquille. t : tours comptés depuis la bouche vers le coeur ; phi : 0 sur le dos, 180 contre le tour d'avant ; k : plus petit, en dedans."""
    t, phi = np.broadcast_arrays(np.asarray(t, float), np.asarray(phi, float))
    rv = grand * PAS_SPIRE ** -t
    ri = rv / PAS_SPIRE * 0.97
    a, b, mid = (rv - ri) / 2, 0.285 * rv, (rv + ri) / 2
    c, s = np.cos(phi), np.sin(phi)
    x, z = np.sign(c) * np.abs(c) ** 0.88, np.sign(s) * np.abs(s) ** 0.88
    relief = 0.0
    if nervures:
        f = np.abs(np.degrees(phi))
        ph = t * COTES + 0.42 * np.sin(np.radians(f) * 1.3) - 0.30 * (1 - f / 180) ** 2
        fork = 0.25 * step(82, 40, f)
        crest = lambda u: np.exp(-((u - np.round(u)) / (0.17 - 0.045 * step(82, 45, f))) ** 2)
        relief = np.maximum(crest(ph - fork), crest(ph + fork)) * 0.062 * (0.25 + 0.75 * step(165, 110, f)) * step(178, 150, f)
        relief = relief + 0.022 * np.exp(-(f / 7.0) ** 2)
    w = debut - t * TAU
    out = mid + a * x * k * (1 + 0 * relief) + rv * relief * c
    return np.stack([np.cos(w) * out, np.sin(w) * out, b * z * k + rv * relief * s], -1), relief / 0.062


def tour(bag, mat, t0, t1, nt, nphi, k=1.0, dedans=False, trou=None, tint=(1, 1, 1), nervures=True, large=170, uv=None):
    """Un morceau de la coquille, de t0 à t1 ; trou(t, phi) > 0 : là où elle est cassée. Rend les bords de la cassure, déjà épaissis de nacre."""
    t, ph = np.meshgrid(np.linspace(t0, t1, nt), np.radians(np.linspace(-large, large, nphi)), indexing='ij')
    P, relief = spirale(t, ph, k, nervures=nervures)
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    centre = spirale(t, ph, 0.0, nervures=False)[0]
    n *= np.sign(np.sum(n * (P - centre), -1, keepdims=True)) * (-1 if dedans else 1)
    rv = 10.0 * PAS_SPIRE ** -t
    if uv is None:
        U = np.stack([t * 9.0 * PAS_SPIRE ** -0.3, ph / np.pi * 1.6 * (rv / 10) ** 0.5], -1)
    else:
        U = uv(t, ph)
    c = np.asarray(tint, float) * (0.74 + 0.44 * np.clip(relief, 0, 1) + 0.08 * np.sin(t * 13))[..., None] if nervures else np.broadcast_to(np.asarray(tint, float), P.shape)
    b = Bag()
    flip = np.dot(np.cross(P[3, 4] - P[3, 3], P[4, 3] - P[3, 3]), n[3, 3]) < 0
    grid(b, mat, P, U, np.clip(np.broadcast_to(c, P.shape), 0, 1.3), n, flip)
    if trou is not None:
        v, f, u, c, nn = b.mats[mat][0]
        q = trou(t, ph).reshape(-1)
        f = f[q[f].mean(1) <= 0]
        b.mats[mat][0] = (v, f, u, c, nn)
        ar = np.concatenate([f[:, (0, 1)], f[:, (1, 2)], f[:, (2, 0)]])
        cle = np.sort(ar, 1)
        _, inv, many = np.unique(cle[:, 0].astype(np.int64) * len(v) + cle[:, 1], return_inverse=True, return_counts=True)
        seul = ar[many[inv] == 1]
        seul = seul[np.abs(q[seul]).max(1) < 0.9]                                                 # les bords de la cassure, pas ceux du morceau
        for i, j in seul:
            ep = 0.36 * float(rv.reshape(-1)[i]) / 10
            b.add('nacre', [v[j], v[i], v[i] - nn[i] * ep, v[j] - nn[j] * ep], ((0, 1, 2), (0, 2, 3)), ((0, 0), (1, 0), (1, 1), (0, 1)), (0.66, 0.60, 0.56))
    bag.merge(b)
    return bag


def ammonite(e):
    rng = e.rng
    b = e.partie('rocher')
    F1 = lambda t, ph: 0.62 - np.hypot((t - 0.36) / 0.20, (np.degrees(ph) - 88) / 84) + 0.13 * np.sin(t * 95) * np.sin(ph * 6) + 0.09 * np.sin(t * 47 + 5 * ph)       # la grande cassure
    F2 = lambda t, ph: 0.62 - np.hypot((t - 0.74) / 0.105, (np.degrees(ph) + 66) / 66) + 0.13 * np.sin(t * 90) * np.sin(ph * 6 + 1) + 0.09 * np.sin(t * 51 + 5 * ph)       # une autre, sur l'autre face
    F3 = lambda t, ph: 0.60 - np.hypot((t - 1.36) / 0.10, (np.degrees(ph) - 60) / 60) + 0.12 * np.sin(t * 80 + 1) * np.sin(ph * 5)
    trous = lambda t, ph: np.maximum(np.maximum(F1(t, ph), F2(t, ph)), F3(t, ph))
    for t0, t1, nt, np_ in ((0.0, 1.0, 161, 29), (1.0, 2.0, 141, 19), (2.0, 3.0, 101, 13), (3.0, 4.6, 101, 9)):
        tour(b, 'ammonite', t0, t1, nt, np_, trou=trous, tint=np.array((0.90, 0.90, 0.92)) * (1.0 - 0.05 * t0))
    # dedans : le moule de verre, et les cloisons des loges
    for t0, t1, s0, s1 in ((0.18, 0.56, 2, 172), (0.60, 0.88, -172, 2), (1.24, 1.48, -5, 172)):
        t, ph = np.meshgrid(np.linspace(t0, t1, 34), np.radians(np.linspace(s0, s1, 13)), indexing='ij')
        P, _ = spirale(t, ph, 0.58, nervures=False)
        n = unit(P - spirale(t, ph, 0.0, nervures=False)[0])
        grid(b, 'verre_mer', P, np.stack([t * 14, ph * 0.9], -1), np.full(P.shape, 1.2), n, np.dot(np.cross(P[3, 4] - P[3, 3], P[4, 3] - P[3, 3]), n[3, 3]) < 0)
        loges = np.arange(t0 + 0.012, t1, 0.040)
        for q in loges:
            r_, ph_ = np.meshgrid(np.linspace(0.50, 0.965, 5), np.radians(np.linspace(s0, s1, 21)), indexing='ij')
            ride = 0.0045 * np.sin(ph_ * 9) * np.clip((r_ - 0.6) / 0.35, 0, 1)
            for cote, dt in ((1, 0.0), (-1, 0.0050)):
                P = spirale(q + dt + 0.014 * (1 - r_ ** 2) + ride, ph_, r_, nervures=False)[0]
                w = -0.70 - q * TAU
                axe = np.array((math.sin(w), -math.cos(w), 0.0)) * -cote                         # vers la bouche, ou vers le coeur
                n = np.broadcast_to(axe, P.shape)
                grid(b, 'nacre', P, np.stack([r_ * 5, ph_ * 2], -1), np.broadcast_to(np.array((0.92, 0.84, 0.78)) * (0.55 + 0.5 * r_[..., None]), P.shape), n,
                     np.dot(np.cross(P[2, 9] - P[2, 8], P[3, 8] - P[2, 8]), axe) < 0)
            for ph1 in np.radians(np.arange(s0 + 14, s1 - 6, 17)):                               # des cristaux de mer dans chaque loge
                at = q + 0.040 * rng.uniform(0.35, 0.80)
                p0, p1 = (spirale(np.array(at), np.array(ph1 + rng.uniform(-0.08, 0.08)), k, nervures=False)[0] for k in (0.54, rng.uniform(0.74, 0.97)))
                long = float(np.linalg.norm(p1 - p0))
                cristal(b, 'verre_mer', p0, p1 - p0 + rng.normal(size=3) * 0.12 * long, long, long * rng.uniform(0.16, 0.24), rng, rng.uniform(1.0, 1.4), 5, 0.4)
    # les épines, là où chaque côte se divise
    for i in range(int(COTES * 2.2)):
        for s in (-1, 1):
            f = 74.0
            t = (i + 0.5 - 0.42 * math.sin(math.radians(f) * 1.3) + 0.30 * (1 - f / 180) ** 2 + 0.5) / COTES
            if t < 0.02 or trous(np.array(t), np.array(s * math.radians(f))) > -0.18:
                continue
            p, _ = spirale(np.array(t), np.array(s * math.radians(f)))
            c0 = spirale(np.array(t), np.array(0.0), 0.0, nervures=False)[0]
            rv = 10 * PAS_SPIRE ** -t
            casse = rng.random() < 0.22
            long = rv * rng.uniform(0.15, 0.20) * (0.35 if casse else 1.0)
            o = unit(p - c0)
            r0 = rv * 0.036
            tube(b, 'ammonite', [p - o * 0.10 * rv / 10, p + o * long * 0.5 + unit(c0) * long * 0.05, p + o * long + unit(c0) * long * 0.22], (r0 * 1.35, r0 * 0.72, r0 * (0.55 if casse else 0.08)), 6, tint=np.array(((0.62, 0.55, 0.48), (0.95, 0.88, 0.78), (1.05, 1.0, 0.92))), caps=casse)
    # la bouche : une lèvre épaisse, la gorge qui s'enfonce dans la lumière
    ph = np.radians(np.linspace(-180, 180, 57))
    prof = ((1.0, 0.004), (1.05, 0.000), (1.06, -0.006), (1.01, -0.011), (0.93, -0.009), (0.88, 0.002))
    P = np.stack([spirale(np.full(57, dt), ph, k, nervures=False)[0] for k, dt in prof], 1)
    centre = spirale(np.array(-0.010), np.array(0.0), 0.0, nervures=False)[0]
    n = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    sens = np.array((math.sin(-0.70), -math.cos(-0.70), 0.0))
    if np.sum(n[:, 3] @ sens) > 0:                                                             # la lèvre regarde devant la bouche
        n = -n
    grid(b, 'nacre', P, np.stack([np.repeat(ph[:, None] * 6, 6, 1), np.repeat(np.arange(6)[None] * 0.8, 57, 0)], -1), np.broadcast_to((0.74, 0.68, 0.63), P.shape), n, np.dot(np.cross(P[28, 3] - P[28, 2], P[29, 2] - P[28, 2]), n[28, 2]) < 0)
    t, ph2 = np.meshgrid(np.linspace(0.0, 0.10, 10), ph, indexing='ij')
    k = 0.885 - 2.6 * t
    P = spirale(t, ph2, k, nervures=False)[0]
    n = unit(spirale(t, ph2, 0.0, nervures=False)[0] - P)
    grid(b, 'joint3', P, np.stack([ph2 * 1.2, 0.34 + 0.64 * (t / 0.10) ** 0.8], -1), np.ones(P.shape), n, np.dot(np.cross(P[3, 9] - P[3, 8], P[4, 8] - P[3, 8]), n[3, 8]) < 0)
    fond = spirale(np.array(0.085), np.array(0.0), 0.0, nervures=False)[0]
    for q in range(34):
        a, r_ = rng.uniform(-np.pi, np.pi), rng.uniform(0.15, 0.58)
        p0 = spirale(np.array(0.075), np.array(a), r_, nervures=False)[0]
        way = unit(centre - fond) + rng.normal(size=3) * 0.22
        cristal(b, 'verre_mer', p0, way, rng.uniform(1.4, 4.2) * (1.15 - r_), rng.uniform(0.22, 0.46), rng, rng.uniform(1.0, 1.4), 6, 0.35)
    boule(b, 'verre_mer', fond, 1.7, 1.2, 14, 9)
    boule(b, 'perle_vive', (math.cos(-0.7 - 4.6 * TAU) * 0.35, math.sin(-0.7 - 4.6 * TAU) * 0.35, 0), 0.92, 1.0, 18, 12)     # une perle au coeur de la spirale
    # des fêlures où passe la lumière
    for q in range(17):
        t, f = rng.uniform(0.02, 1.9), rng.uniform(-150, 150)
        dt, df = rng.uniform(-0.5, 0.5), rng.choice((-1, 1))
        line, larg = [], []
        for i in range(12):
            if trous(np.array(t), np.array(math.radians(f))) > 0 or abs(f) > 158 or t < 0.01:
                break
            p, _ = spirale(np.array(t), np.array(math.radians(f)))
            c0 = spirale(np.array(t), np.array(0.0), 0.0, nervures=False)[0]
            line.append(p + unit(p - c0) * 0.05)
            t += (dt + rng.uniform(-1, 1)) * 0.016
            f += df * rng.uniform(5, 13)
        if len(line) > 4:
            line = np.array(line)
            nn = unit(line - np.array([spirale(np.array(0.0), np.array(0.0), 0.0, nervures=False)[0] * 0 + unit(p * (1, 1, 0)) * np.linalg.norm(p[:2]) * 0.9 for p in line]))
            d = unit(np.gradient(line, axis=0))
            s = unit(np.cross(nn, d))
            w = 0.075 * np.sin(np.pi * np.linspace(0.08, 0.95, len(line)))[:, None]
            for side in (1, -1):
                P = np.stack([line - s * w * side, line + s * w * side], 1)
                grid(b, 'verre_mer', P, P[..., :2] / 3, np.full(P.shape, 1.1), np.broadcast_to(nn[:, None] * side, P.shape))
    manteau(e, 3, FLAMMES)

    # le cratère : le sable a fondu ; l'éclaboussure s'est figée en verre, la spirale est restée imprimée
    c = e.partie('cratere')
    brulure(e, 3, graine=2.0)
    a = np.linspace(0, TAU, 61)
    P = np.stack([np.stack([np.sin(a) * q, np.full(61, SOL + 0.012), np.cos(a) * q], 1) for q in (0.0, 2.0, 4.1)], 1)
    grid(c, 'verre_mer', P, P[..., (0, 2)] / 3.0, np.full(P.shape, 0.62), np.broadcast_to(Y, P.shape))
    nt = 300
    t, q = np.meshgrid(np.linspace(0, 3.7, nt), np.linspace(0, 1, 7), indexing='ij')            # l'empreinte
    rv = 3.95 * PAS_SPIRE ** -t
    r = rv * (1 - q * (1 - 0.90 / PAS_SPIRE) * 0.93)
    ph = t * COTES + 0.5 * np.sin(q * 2.6)
    crest = np.exp(-((ph - np.round(ph)) / 0.24) ** 2)
    y = SOL + 0.005 + (0.050 + 0.085 * crest * (rv / 3.95) ** 0.5) * np.sin(np.pi * np.clip(q, 0, 1)) ** 0.55
    w = 0.4 - t * TAU
    P = np.stack([np.sin(w) * r, y, np.cos(w) * r], -1)
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    n *= np.sign(n[..., 1:2] + 1e-9)
    grid(c, 'ammonite', P, np.stack([t * 6, q * 0.5], -1), np.broadcast_to(np.array((0.92, 0.90, 0.88)) * (0.50 + 0.62 * crest[..., None]), P.shape), n, np.cross(P[3, 4] - P[3, 3], P[4, 3] - P[3, 3])[1] < 0)
    bourrelet(c, 'sable_cuit', 3.75, 8.4, 0.30, 0.30, 3, (0.92, 0.90, 0.88), trous=-0.18)
    na = 240
    a = np.linspace(0, TAU, na + 1)
    haut = np.zeros(na + 1)
    langues = []
    for k in range(30):
        w = TAU * k / 30 + rng.uniform(-0.05, 0.05)
        if k % 10 in (4,) or rng.random() < 0.08:
            continue
        h = rng.uniform(0.38, 0.88)
        dd = (a - w + np.pi) % TAU - np.pi
        haut = np.maximum(haut, h * np.exp(-np.abs(dd / 0.040) ** 1.25) + 0.20 * np.exp(-(dd / 0.10) ** 2))
        langues.append((w, h))
    t = np.linspace(0, 1, 6)
    rr = lambda h: 4.55 + 0.22 * np.sin(5 * a)[:, None] + (h[:, None] * t) * 0.35 + 0.55 * h[:, None] * t ** 2.2
    for side, ep in ((1, 0.05), (-1, 0.0)):
        ro = rr(haut) + ep * (1 - t)
        P = np.stack([np.sin(a)[:, None] * ro, SOL - 0.02 + haut[:, None] * t, np.cos(a)[:, None] * ro], -1)
        n = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        want = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None] * side
        n *= np.sign(np.sum(n * want, -1, keepdims=True) + 1e-9)
        clair = np.broadcast_to((0.60 + 0.55 * t)[None, :, None], P.shape)
        i = 5
        fl = np.dot(np.cross(P[i, 1] - P[i, 0], P[i + 1, 0] - P[i, 0]), want[i, 0]) < 0
        o = Bag()
        grid(o, 'verre_mer', P, np.stack([np.repeat((a * 4.6 / 3)[:, None], 6, 1), np.repeat((t * 0.3)[None], na + 1, 0)], -1), clair, n, fl)
        v, f, *rest = o.mats['verre_mer'][0]
        o.mats['verre_mer'][0] = (v, f[(v[f][:, :, 1].max(1) > SOL + 0.03)], *rest)
        c.merge(o)
    for w, h in langues:                                                                      # une goutte figée au bout de chaque langue
        i = int(round(w / TAU * na)) % na
        h = haut[i]
        r_ = float(rr(haut)[i, -1])
        boulder(c, (math.sin(a[i]) * (r_ + 0.03), SOL + h + 0.02, math.cos(a[i]) * (r_ + 0.03)), (0.09 + 0.09 * h, 0.13 + 0.12 * h, 0.09 + 0.09 * h), int(rng.integers(99)), 1, 'verre_mer', 1.15, cuts=0, rough=0.03, soft=1.0)
    felures(c, 3, 'sable_cuit', rng, 11, 5.8, (2.6, 5.4), (0.08, 0.16), (1.0, 0.96, 0.90))
    for k in range(6):
        o = e.partie('eclat_%d' % (k + 1))
        if k in (0, 3):                                                                        # une petite ammonite
            s = Bag()
            for t0, t1, nt, np_ in ((0.0, 1.0, 61, 7), (1.0, 2.6, 41, 5)):
                tour(s, 'ammonite', t0, t1, nt, np_, tint=(0.88, 0.82, 0.73))
            for i, (v, f, u, cc, nn) in enumerate(s.mats['ammonite']):
                s.mats['ammonite'][i] = (v, f, u * 0.4, cc, nn)
            boule(s, 'verre_mer', spirale(np.array(0.01), np.array(0.0), 0.0, nervures=False)[0], 2.6, 1.0, 9, 6)
            o.merge(s, (0, 0, 0), pitch=-90 if k else -62, scale=0.052)
        elif k in (1, 4):                                                                      # un morceau de coquille, ses côtes
            s = Bag()
            tour(s, 'ammonite', 0.0, 0.11, 19, 8, large=70, tint=(0.92, 0.86, 0.76))
            tour(s, 'nacre', 0.0, 0.11, 9, 9, k=0.90, dedans=True, large=70, tint=(0.86, 0.76, 0.70), nervures=False)
            m = np.concatenate([p[0] for parts in s.mats.values() for p in parts]).mean(0)
            o.merge(s, -m * 0.15, scale=0.15)
        else:
            for _ in range(3):
                eclat_taille(o, 'verre_mer', rng, (0.8, 0.45, 0.6), 11, rng.uniform(0.8, 1.05), at=rng.normal(size=3) * 0.16)
    semis_du_jeu(e, ['eclat_%d' % (k + 1) for k in range(6)], 42)
    c.halos.append([0, 0.6, 0, '49e0c0', 6.5])
    c.lights.append([0, 1.6, 0, '5fe8cc', 12.0, 1.4])
    finir_lot(e, ['cratere'], 3, '49e0c0')


CHOIX = {'numero': 137, 'element': 'La météorite', 'boite': (20, 20, 20), 'choix': {
    1: {'titre': 'Le cœur de braise', 'texte': 'des plaques d’obsidienne sur un cœur de lave, une chevelure de lames noires : elle annonce l’idole qui sort du cratère', 'fait': braise},
    2: {'titre': 'L’étoile de fer', 'texte': 'un bloc de fer doré, creusé par l’air et cassé sur des géodes d’ambre ; le cratère se couvre de pavés et de cristaux d’ambre', 'fait': etoile_de_fer},
    3: {'titre': 'L’ammonite du ciel', 'texte': 'une coquille géante changée en pierre, cassée sur ses loges de verre de mer ; le sable fondu garde la spirale et l’éclaboussure', 'fait': ammonite}}}

CRATERE = ['rocher', 'manteau']
ECLATS = ['eclat_%d' % k for k in range(1, 7)]
AU_SOL = ['cratere', 'brulure'] + ECLATS
TEMOINS = [{'x': 3.6, 'z': 9.6, 'cap': 200, 'qui': 5, 'armure': 2}, {'x': -8.2, 'z': 4.4, 'cap': 120, 'qui': 3, 'armure': 1, 'arme': 'sword'}]
SEULE = {'sans': AU_SOL + ['manteau'], 'nu': 1}
POSE = {'scene': 2, 'sans': CRATERE, 'joueurs': TEMOINS, 'look': [0, 0.5, 0], 'half': 6.4, 'cap': 20, 'plongee': 24, 'creux': [8.6]}
FEU = {1: [[1.0, 0.80, 0.30], [1.0, 0.30, 0.04]], 2: [[1.0, 0.92, 0.55], [1.0, 0.58, 0.10]], 3: [[0.75, 1.0, 0.92], [0.08, 0.72, 0.60]]}


def vues(k, seule, dos, details, tourne=(0, 0, 0)):
    """La roche, de deux côtés ; sa chute, de près et depuis le sol ; le cratère le jour et la nuit ; des détails."""
    chute = {'scene': 2, 'chute': {'modele': '{modele}', 'part': 0.12, 'sans': AU_SOL, 'fixe': ['manteau'], 'feu': FEU[k], 'halo': 0, 'tourne': list(tourne)}, 'loin': 6}
    return {'rangs': [
        (720, [{**SEULE, 'look': [0, 0, 0], 'half': 12.2, **seule, 'large': 1.0}, {**chute, 'look': [-56, 111, -36], 'half': 26, 'cap': 0, 'plongee': -8, 'large': 1.25}]),
        (600, [{**POSE, 'large': 1.0, 'mot': 'le jour'}, {**POSE, 'nuit': 1, 'large': 1.0, 'mot': 'la nuit'}]),
        (460, [{**SEULE, 'look': [0, 0, 0], 'half': 12.6, 'mot': 'l’autre côté', **dos, 'large': 0.8}] + [{**SEULE, **d, 'large': 0.9} if d.pop('roche', 0) else {**POSE, 'joueurs': [], **d, 'large': 0.9} for d in details] +
              [{**chute, 'look': [-24, 58, -15], 'half': 74, 'cap': 0, 'plongee': -6, 'large': 0.8, 'mot': 'de loin'}])]}


for k_, v_ in {1: vues(1, {'cap': 25, 'plongee': 8, 'look': [-0.6, 1.6, 0], 'half': 13.0}, {'cap': 205, 'plongee': 10, 'look': [0.6, 1.6, 0], 'half': 13.4}, [{'roche': 1, 'cap': 38, 'plongee': -14, 'look': [5.0, -5.2, 6.0], 'half': 3.7}, {'cap': 30, 'plongee': 22, 'look': [3.2, 0.3, 3.9], 'half': 1.7}]),
               2: vues(2, {'cap': 38, 'plongee': 6}, {'cap': 222, 'plongee': -12}, [{'roche': 1, 'cap': 25, 'plongee': 7, 'look': [2.2, 0.6, 5.0], 'half': 4.2}, {'cap': 30, 'plongee': 22, 'look': [2.6, 0.3, 4.4], 'half': 1.7}], (0, -30, 0)),
               3: vues(3, {'cap': -14, 'plongee': 6, 'half': 11.4}, {'cap': 62, 'plongee': 30, 'half': 11.6, 'mot': 'la bouche'}, [{'roche': 1, 'cap': -28, 'plongee': 6, 'look': [-6.8, -2.6, 1.6], 'half': 4.4}, {'cap': 30, 'plongee': 26, 'look': [1.9, 0.2, 3.7], 'half': 2.0}], (0, 0, 0))}.items():
    CHOIX['choix'][k_]['vues'] = v_

HIER = {'scene': 2, 'decor': 'cratere', 'joueurs': TEMOINS, 'look': [0, 0.5, 0], 'half': 6.4, 'cap': 20, 'plongee': 24}
VUES = {'avant': (440, [{'scene': 2, 'chute': {'part': 0.12}, 'look': [-56, 111, -36], 'half': 26, 'cap': 0, 'plongee': -8, 'loin': 6, 'large': 1.0}, {**HIER, 'large': 1.0, 'mot': 'le jour'}, {**HIER, 'nuit': 1, 'large': 1.0, 'mot': 'la nuit'}]), 'rangs': []}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
