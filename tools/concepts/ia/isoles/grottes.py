"""La roche des grottes (131) : une falaise, son entrée, une galerie, une salle.

Le vide est creusé dans un volume de petits cubes (les bruits de ../nature/roches.py), puis sa paroi est taillée en facettes. Mêmes cotes que le jeu
(cave_catalog.gd, SHAPE et LAYOUTS) : galerie de 8 m de large et 5,2 m de haut, salle de 24 m sur 17 et 7,6 m de haut. Les creux et les bosses sont pris
dans la roche ; ce qui s'avance dans le vide reste au-dessus des têtes, ou contre la paroi.

Repère : l'entrée à z = 0, le dehors vers +z ; la galerie puis la salle vers -z ; le sol à y = 0. Mètres.
"""
from chasse import *  # noqa: F401,F403
from chasse import Ch  # noqa: F401
from chasse import nappe  # noqa: F401  (celle d'epave.py)
from numba import njit, prange
from roches import _hache, bruit, fbm, marche
from scipy import ndimage

DEMI, HAUT, ROND = 4.0, 5.2, 2.6                                                             # la galerie : demi-largeur, hauteur, forme de sa coupe
SALLE = (0.0, -22.4, 12.0, 8.5, 7.6)                                                         # le milieu (x, z), les demi-côtés, la hauteur
COUPE = 4.6                                                                                  # la maquette est tranchée à cette hauteur


# --- Le volume ------------------------------------------------------------------------------------------------------------------------

@njit(fastmath=True, inline='always', cache=True)
def _joindre(a, b, k):
    """Le plus petit des deux, arrondi sur k mètres."""
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@njit(fastmath=True, inline='always', cache=True)
def _facette(h, dx, dy, dz, penche):
    """Ce que vaut un bloc en un point : sa saillie (0 à 1), et de combien sa face, inclinée, s'écarte ici de son milieu."""
    plan = ((h & 255) / 127.5 - 1) * dx + (((h >> 8) & 255) / 127.5 - 1) * dy + (((h >> 16) & 255) / 127.5 - 1) * dz
    return ((h >> 12) & 4095) / 4095.0, plan * penche


@njit(fastmath=True, cache=True)
def _bloc(x, y, z, s, penche, joint=0.16):
    """Le bloc de roche où tombe un point : sa saillie, le jour jusqu'au voisin, l'écart de sa face. D'un bloc à l'autre, on passe en « joint » (part de leur taille)."""
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    f1, f2, h1, h2 = 9.0, 9.0, 0, 0
    ax, ay, az, bx, by, bz = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                h = _hache(i + a, j + b, k + c, s)
                px, py, pz = i + a + (h & 1023) / 1023.0, j + b + ((h >> 10) & 1023) / 1023.0, k + c + ((h >> 20) & 1023) / 1023.0
                d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
                if d < f1:
                    f2, h2, bx, by, bz = f1, h1, ax, ay, az
                    f1, h1, ax, ay, az = d, _hache(i + a, j + b, k + c, s + 91), x - px, y - py, z - pz
                elif d < f2:
                    f2, h2, bx, by, bz = d, _hache(i + a, j + b, k + c, s + 91), x - px, y - py, z - pz
    jour = np.sqrt(f2) - np.sqrt(f1)
    un, plan = _facette(h1, ax, ay, az, penche)
    if jour < joint:
        t = 0.5 * (1 - marche(0.0, joint, jour))
        deux, autre = _facette(h2, bx, by, bz, penche)
        un, plan = un + (deux - un) * t, plan + (autre - plan) * t
    return un, jour, plan


@njit(parallel=True, fastmath=True, cache=True)
def _creuser(org, pas, nx, ny, nz, G, S, B, P, Q, F, R, graine):
    """Distance à la paroi, négative dans le vide.
    G : galeries (x0, z0, x1, z1, demi-largeur, hauteur) ; S : salles (x, z, demi-x, demi-z, hauteur) ; B : creux en œuf (x, y, z, rx, ry, rz) ;
    P : roche laissée debout, (x0, y0, z0, x1, y1, z1, r0, r1) ; Q : tailles nettes, dans l'ordre, (0 : ôter une boîte, 1 : ôter une baie en plein cintre,
    2 : remettre de la roche, x0, y0, z0, x1, y1, z1) ; F : la falaise (avancée du pied, fruit, hauteur, creux de ses bords, largeur de l'arche) ;
    R : le relief (gros blocs : taille, saillie, pente ; petits blocs : taille, saillie ; ondes : taille, saillie ; bancs : épaisseur, saillie ; usure)."""
    D = np.empty((nx, ny, nz), np.float32)
    for i in prange(nx):
        x = org[0] + i * pas
        for j in range(ny):
            y = org[1] + j * pas
            h = max(y, 0.0)
            for k in range(nz):
                z = org[2] + k * pas
                d = 9.0
                for g in range(len(G)):
                    ux, uz = G[g, 2] - G[g, 0], G[g, 3] - G[g, 1]
                    t = ((x - G[g, 0]) * ux + (z - G[g, 1]) * uz) / (ux * ux + uz * uz + 1e-9)
                    t = min(max(t, 0.0), 1.0)
                    r = np.sqrt((x - G[g, 0] - ux * t) ** 2 + (z - G[g, 1] - uz * t) ** 2) / G[g, 4]
                    v = ((r ** ROND + (h / G[g, 5]) ** ROND) ** (1 / ROND) - 1) * min(G[g, 4], G[g, 5]) * 0.92
                    d = _joindre(d, v, 0.9)
                for g in range(len(S)):
                    q = (abs(x - S[g, 0]) / S[g, 2]) ** 4 + (abs(z - S[g, 1]) / S[g, 3]) ** 4
                    v = ((q ** (ROND / 4) + (h / S[g, 4]) ** ROND) ** (1 / ROND) - 1) * min(S[g, 2], S[g, 3], S[g, 4]) * 0.92
                    d = _joindre(d, v, 1.1)
                for g in range(len(B)):
                    v = (np.sqrt(((x - B[g, 0]) / B[g, 3]) ** 2 + ((y - B[g, 1]) / B[g, 4]) ** 2 + ((z - B[g, 2]) / B[g, 5]) ** 2) - 1) * min(B[g, 3], B[g, 4], B[g, 5]) * 0.92
                    d = _joindre(d, v, 0.6)
                # la falaise et le dessus de la montagne
                dehors = 9.0
                if F[2] > 0 and z > -11.0:
                    a = abs(x)
                    bord = max(a - F[4], 0.0)
                    pied = F[0] - F[1] * h + F[3] * bord * bord + 0.9 * fbm(x / 7.0, y / 7.0, 0.0, graine + 5, 2)
                    haut = F[2] - 0.05 * a * a / 3 + 0.35 * (-z) + 1.6 * fbm(x / 6.0, 3.0, z / 6.0, graine + 6, 2)
                    dehors = _joindre((pied - z) * 0.92, 9.0, 0.1)
                    dehors = min(dehors, (haut - y) * 0.80)
                    d = _joindre(d, dehors, 0.5)
                if -2.2 < d < 2.8:
                    un, jour, plan = _bloc(x / R[0], y / R[0], z / R[0], graine, R[2])
                    pousse = R[1] * un + plan * R[0] - 0.10 * R[1] * marche(0.10, 0.0, jour)
                    deux, jour2, _ = _bloc(x / R[3] + 7.7, y / R[3], z / R[3] + 3.1, graine + 17, 0.0)
                    pousse += R[4] * deux - 0.25 * R[4] * marche(0.14, 0.0, jour2)
                    pousse += R[6] * (0.5 + 0.5 * fbm(x / R[5], y / R[5], z / R[5], graine + 31, 3))
                    if R[8] > 0:
                        c = (y + 0.45 * fbm(x / 5.0, y / 9.0, z / 5.0, graine + 43, 2) + 0.05 * x) / R[7]
                        n = np.floor(c)
                        f = c - n
                        a0, a1 = (_hache(int(n), 3, 5, graine) & 1023) / 1023.0, (_hache(int(n) + 1, 3, 5, graine) & 1023) / 1023.0
                        pousse += R[8] * (a0 + (a1 - a0) * marche(0.80, 1.0, f))
                    pousse += R[9] * bruit(x / 0.55, y / 0.55, z / 0.55, graine + 57)
                    if dehors < d + 0.4:                                                      # dehors, la falaise avance et recule, sans trou profond
                        d -= 0.80 * (1 - 0.65 * marche(11.0, 20.0, abs(x))) * max(pousse - 0.5 * (R[1] + R[4] + R[6] + R[8]), -0.32)
                    else:                                                                     # dedans, on ne fait que creuser ; au ras du sol, moins
                        d -= max(pousse, 0.0) * (0.45 + 0.55 * marche(0.2, 2.0, h))
                for g in range(len(P)):
                    ux, uy, uz = P[g, 3] - P[g, 0], P[g, 4] - P[g, 1], P[g, 5] - P[g, 2]
                    t = ((x - P[g, 0]) * ux + (y - P[g, 1]) * uy + (z - P[g, 2]) * uz) / (ux * ux + uy * uy + uz * uz + 1e-9)
                    t = min(max(t, 0.0), 1.0)
                    e = 0.10 * fbm(x / 0.9, y / 1.6, z / 0.9, graine + 71, 2)
                    v = np.sqrt((x - P[g, 0] - ux * t) ** 2 + (y - P[g, 1] - uy * t) ** 2 + (z - P[g, 2] - uz * t) ** 2) - (P[g, 6] + (P[g, 7] - P[g, 6]) * t) * (1 + e * 2)
                    d = -_joindre(-d, v, 0.7)
                for g in range(len(Q)):
                    w = (Q[g, 4] - Q[g, 1]) / 2
                    v = abs(x - (Q[g, 4] + Q[g, 1]) / 2) - w
                    if Q[g, 0] == 1 and y > Q[g, 5] - w:
                        v = np.sqrt((v + w) ** 2 + (y - Q[g, 5] + w) ** 2) - w
                    v = max(v, abs(y - (Q[g, 5] + Q[g, 2]) / 2) - (Q[g, 5] - Q[g, 2]) / 2, abs(z - (Q[g, 6] + Q[g, 3]) / 2) - (Q[g, 6] - Q[g, 3]) / 2)
                    d = max(d, -v) if Q[g, 0] == 2 else min(d, v)
                D[i, j, k] = d
    return D


def _coins(v, f, angle):
    """La normale de chaque coin de chaque face : douce entre deux faces presque à plat, vive au-delà de cet angle."""
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return _adoucies(len(v), f.astype(np.int64), face, unit(face), float(np.cos(np.radians(angle))))


@njit(cache=True)
def _adoucies(n, f, face, u, seuil):
    debut = np.zeros(n + 1, np.int64)
    for t in range(len(f)):
        for c in range(3):
            debut[f[t, c] + 1] += 1
    debut = np.cumsum(debut)
    place, qui = debut.copy(), np.empty(3 * len(f), np.int64)
    for t in range(len(f)):
        for c in range(3):
            qui[place[f[t, c]]] = t
            place[f[t, c]] += 1
    out = np.empty((len(f), 3, 3))
    for t in range(len(f)):
        for c in range(3):
            s0, s1, s2 = 0.0, 0.0, 0.0
            for q in qui[debut[f[t, c]]:debut[f[t, c] + 1]]:
                if u[q, 0] * u[t, 0] + u[q, 1] * u[t, 1] + u[q, 2] * u[t, 2] >= seuil:
                    s0, s1, s2 = s0 + face[q, 0], s1 + face[q, 1], s2 + face[q, 2]
            m = np.sqrt(s0 * s0 + s1 * s1 + s2 * s2) + 1e-12
            out[t, c, 0], out[t, c, 1], out[t, c, 2] = s0 / m, s1 / m, s2 / m
    return out


# --- La grotte ------------------------------------------------------------------------------------------------------------------------

DUR = (2.3, 0.85, 0.34, 0.85, 0.24, 3.6, 0.50, 1.0, 0.0, 0.02)                               # de la roche cassée par blocs
BANCS = (2.6, 0.35, 0.18, 0.95, 0.14, 4.0, 0.45, 0.72, 0.62, 0.02)                           # un calcaire en bancs couchés
USEE = (3.4, 0.30, 0.16, 1.5, 0.10, 1.9, 0.75, 1.0, 0.0, 0.03)                               # une roche lavée par la mer


class Grotte:
    """relief : DUR, BANCS ou USEE ; creux, piliers : voir _creuser ; falaise : (pied, fruit, hauteur, creux des bords, demi-largeur droite)."""

    def __init__(self, graine, relief=DUR, galerie=((0.0, 5.0, 0.0, -16.0, DEMI, HAUT),), salle=(SALLE,), creux=(), piliers=(), tailles=(), falaise=(0.4, 0.14, 11.5, 0.012, 7.0), pas=0.17):
        table = lambda q, n: np.asarray(q, float).reshape(-1, n)
        self.G, self.S, self.B, self.P = table(galerie, 6), table(salle, 5), table(creux, 6), table(piliers, 8)
        self.Q = table(tailles, 7)
        self.F, self.R, self.graine, self.pas = np.asarray(falaise, float), np.asarray(relief, float), graine, pas
        self.volumes = {}

    def volume(self, nom, x, y, z, pas=None):
        """Le volume taillé dans cette boîte ((x0, x1), (y0, y1), (z0, z1))."""
        if nom not in self.volumes:
            pas = pas or self.pas
            org = np.array((x[0], y[0], z[0]), float)
            n = [int(np.ceil((q[1] - q[0]) / pas)) + 1 for q in (x, y, z)]
            self.volumes[nom] = (_creuser(org, pas, *n, self.G, self.S, self.B, self.P, self.Q, self.F, self.R, self.graine), org, pas)
        return self.volumes[nom]

    def distance(self, p, nom='dedans'):
        """La distance à la paroi en ces points : négative dans le vide."""
        D, org, pas = self.volumes[nom]
        return ndimage.map_coordinates(D, ((np.asarray(p, float) - org) / pas).reshape(-1, 3).T, order=1, mode='nearest').reshape(np.shape(p)[:-1])

    def plafond(self, x, z, nom='dedans', y0=1.0):
        """La hauteur de la voûte au-dessus de ces points."""
        D, org, pas = self.volumes[nom]
        ys = np.arange(y0, org[1] + (D.shape[1] - 1) * pas, pas)
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        d = self.distance(np.stack(np.broadcast_arrays(x[..., None], ys, z[..., None]), -1), nom)
        k = np.where((d > 0).any(-1), (d > 0).argmax(-1), len(ys) - 1)
        return ys[k]

    def paroi(self, at, vers, nom='dedans', loin=14.0):
        """Les points de la paroi atteints depuis « at » dans la direction « vers » (un, ou une liste), et leurs normales, tournées vers le vide."""
        at, vers = np.broadcast_arrays(np.asarray(at, float), unit(np.asarray(vers, float)))
        t = np.arange(0, loin, 0.05)
        d = self.distance(at[..., None, :] + vers[..., None, :] * t[:, None], nom) > 0
        k = np.where(d.any(-1), d.argmax(-1), len(t) - 1)
        p = at + vers * t[k][..., None]
        return p, self.normale(p, nom)

    def normale(self, p, nom='dedans', e=0.30):
        p = np.asarray(p, float)
        g = np.stack([self.distance(p + e * w, nom) - self.distance(p - e * w, nom) for w in np.eye(3)], -1)
        return -unit(g)

    def peau(self, nom, triangles, garde=None, plein=None):
        """La paroi : sommets et faces, tournées vers le vide. garde(centres) : les faces à garder ; plein(P) : ce qu'on ôte encore de la roche."""
        import fast_simplification
        from skimage import measure
        D, org, pas = self.volumes[nom]
        if plein is not None:
            D = plein(D, org, pas)
        v, f, *_ = measure.marching_cubes(D, 0.0, spacing=(pas,) * 3, allow_degenerate=False)
        v = v + org
        m = v[f].mean(1)
        n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if np.sum(n[::97] * self.normale(m[::97], nom)) < 0:
            f = f[:, ::-1]
        if garde is not None:
            f = f[garde(m)]
        g = np.unique(f)
        ou = np.full(len(v), -1)
        ou[g] = np.arange(len(g))
        v, f = v[g], ou[f]
        v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=max(0.0, 1 - triangles / len(f)), agg=5)
        return np.asarray(v, float), np.asarray(f, int)

    def creusee(self, p, n, nom='dedans', r=0.40):
        """Creux (positif) ou arête (négatif) de la paroi en ces points, entre -1 et 1 environ."""
        return np.clip((self.distance(p + n * r, nom) + r) / r, -1, 1)


def ranger(sac, mat, v, f, teinte, angle=38.0, echelle=1.0, decale=(0.0, 0.0), axe_doux=0.6):
    """Range une peau dans un sac : normales vives aux arêtes, image plaquée selon la face. teinte(p, n) -> une couleur par point ; mat : une matière, ou une
    fonction (centres, normales) -> le numéro de la matière de chaque face, avec leur liste."""
    N = _coins(v, f, angle)
    face = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    doux = np.zeros_like(v)
    for k in range(3):
        np.add.at(doux, f[:, k], face)
    vers = unit(face * (1 - axe_doux) + unit(doux)[f].mean(1) * axe_doux)
    axe = np.abs(vers).argmax(1)
    p = v[f]
    sg = np.sign(vers[np.arange(len(f)), axe])[:, None]
    a = np.where(axe[:, None] == 0, -p[..., 2] * sg, np.where(axe[:, None] == 1, p[..., 0], p[..., 0] * sg))
    b = np.where(axe[:, None] == 1, p[..., 2] * sg, -p[..., 1])
    lots = [(mat, np.ones(len(f), bool))] if isinstance(mat, str) else [(m, mat[0](p.mean(1), face) == k) for k, m in enumerate(mat[1])]
    c = teinte(p.reshape(-1, 3), N.reshape(-1, 3)).reshape(-1, 3, 3)
    for m, ici in lots:
        if not ici.any():
            continue
        tu, tv = Ch.TILE[m]
        uv = np.stack([a[ici] / (tu * echelle) + decale[0], b[ici] / (tv * echelle) + decale[1]], -1)
        q = p[ici].reshape(-1, 3)
        sac.add(m, q, np.arange(len(q)).reshape(-1, 3), uv.reshape(-1, 2), np.clip(c[ici].reshape(-1, 3), 0, 1), N[ici].reshape(-1, 3))
    return sac


def surface(b, mat, P, uv, c, vers_):
    """Une nappe de points (lignes, colonnes, 3), lisse, dont l'endroit regarde « vers_ » (une direction ; ou, avec un quatrième nombre à 1, un point qu'elle fuit)."""
    P, v = np.asarray(P, float), np.asarray(vers_, float)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)) + 1e-12)
    ref = P - v[:3] if len(v) == 4 and v[3] else np.broadcast_to(v[:3], P.shape)
    if np.sum(N * ref) < 0:
        N = -N
    return nappe(b, mat, P, uv, np.broadcast_to(np.asarray(c, float), P.shape), N)


# --- Teintes de la roche --------------------------------------------------------------------------------------------------------------

@njit(parallel=True, fastmath=True, cache=True)
def _numeros(p, s, graine):
    out = np.empty((len(p), 2))
    for i in prange(len(p)):
        a, b, _ = _bloc(p[i, 0] / s, p[i, 1] / s, p[i, 2] / s, graine, 0.0)
        out[i, 0], out[i, 1] = a, b
    return out


@njit(parallel=True, fastmath=True, cache=True)
def nuage(p, sx, sy, sz, graine, n=3):
    """Un bruit doux en ces points, de -1 à 1."""
    out = np.empty(len(p))
    for i in prange(len(p)):
        out[i] = fbm(p[i, 0] / sx, p[i, 1] / sy, p[i, 2] / sz, graine, n)
    return out


def pas_a_pas(x, a, b):
    """0 sous a, 1 au-delà de b, doux entre les deux."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def teinte_de_roche(g, base, nom='dedans', blocs=0.12, clair=0.42, sombre=0.55, pied=(0.86, 0.84, 0.82), taches=0.12, bancs=None, plus=None):
    """La couleur d'une paroi : ses blocs un peu différents, ses arêtes usées plus claires, ses creux sombres, son pied humide.
    bancs : (épaisseur, écart, teinte chaude) d'une roche en couches ; plus(p, n, c) : ce que le lieu y ajoute."""
    base = np.asarray(base, float)

    def peindre(p, n):
        gros, petit = _numeros(p, g.R[0], g.graine), _numeros(p + (7.7 * g.R[3], 0, 3.1 * g.R[3]), g.R[3], g.graine + 17)
        k = 1 + blocs * (2 * gros[:, 0] - 1) + blocs * 0.6 * (2 * petit[:, 0] - 1) + taches * nuage(p, 2.6, 1.9, 2.6, g.graine + 201)
        creux = g.creusee(p, n, nom, 0.45)
        k *= 1 + clair * np.clip(-creux, 0, 1) - sombre * np.clip(creux, 0, 1)
        c = base * k[:, None]
        if bancs is not None:
            q = p[:, 1] + 0.45 * nuage(p, 5.0, 9.0, 5.0, g.graine + 43, 2) + 0.05 * p[:, 0]
            b = np.floor(q / bancs[0] * 1.7).astype(int)
            r = np.random.default_rng(g.graine).random((64, 2))[b % 64]
            c = c * (1 + bancs[1] * (2 * r[:, :1] - 1)) * (1 + (np.asarray(bancs[2]) - 1) * r[:, 1:])
        c = c * (1 + (np.asarray(pied) - 1) * (1 - pas_a_pas(p[:, 1], 0.0, 1.1))[:, None])
        return np.clip(plus(p, n, c) if plus else c, 0, 1)
    return peindre


# --- Le sol, la maquette, les concrétions ------------------------------------------------------------------------------------------------

def plancher_de_roche(g, b, mat, tint, rng, x=(-14.5, 14.5), z=(-33.0, 1.0), pas=0.30, bosses=0.05, bord=0.8, echelle=1.0, hauteur=None, sauf=None, nom='dedans'):
    """Le sol, à peine bosselé, qui remonte au pied des parois et passe dessous. hauteur(x, z) : un creux ou une marche ; tint : une teinte ou tint(p)."""
    X_, Z_ = np.meshgrid(np.arange(x[0], x[1] + pas, pas), np.arange(z[1], z[0] - pas, -pas), indexing='ij')
    P = np.stack([X_, np.zeros_like(X_), Z_], -1)
    d = g.distance(P + (0, 0.25, 0), nom)
    q = P.reshape(-1, 3)
    P[..., 1] = bosses * (0.6 * nuage(q, 2.4, 1, 2.4, g.graine + 301, 2) + 0.4 * nuage(q, 0.7, 1, 0.7, g.graine + 302, 2)).reshape(d.shape) + 0.30 * pas_a_pas(d, -0.75, 0.35) - bosses * 0.5
    if hauteur is not None:
        P[..., 1] += hauteur(X_, Z_)
    use = d < bord
    f = use[:-1, :-1] | use[1:, :-1] | use[:-1, 1:] | use[1:, 1:]
    if sauf is not None:
        f &= ~sauf((X_[:-1, :-1] + X_[1:, 1:]) / 2, (Z_[:-1, :-1] + Z_[1:, 1:]) / 2)
    i, j = np.nonzero(f)
    m = X_.shape[1]
    a, bb, c, e = i * m + j, (i + 1) * m + j, i * m + j + 1, (i + 1) * m + j + 1
    F = np.concatenate([np.stack([a, bb, e], 1), np.stack([a, e, c], 1)])
    v = P.reshape(-1, 3)
    n = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]])
    N = np.zeros_like(v)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    N = unit(N + (0, 1e-9, 0))
    c = tint(v) if callable(tint) else np.asarray(tint, float) * (1 + 0.12 * nuage(v, 1.7, 1, 1.7, g.graine + 303, 3))[:, None]
    tu, tv = Ch.TILE[mat]
    b.add(mat, v, F, np.stack([v[:, 0] / (tu * echelle), v[:, 2] / (tv * echelle)], 1), np.clip(c * np.ones((len(v), 3)), 0, 1), N)
    return b


def maquette(g, sac, mat, teinte, tranche, triangles=26000, epais=1.7, coupe=COUPE, nom='dedans'):
    """La grotte ouverte au couteau à mi-hauteur : ses murs, leur tranche nette, leur dos. tranche : (matière, teinte) de la coupe."""
    def plein(D, org, pas):
        loin = ndimage.distance_transform_edt(D > 0).astype(np.float32) * pas
        lisse = ndimage.gaussian_filter(loin, 1.2 / pas * 0.5)
        y = org[1] + np.arange(D.shape[1]) * pas
        q = np.maximum(np.maximum(-D, lisse - epais), (y - coupe)[None, :, None])
        q[:, 0] = 1
        return np.pad(q[1:-1, 1:-1, 1:-1], 1, constant_values=1.0)
    v, f = g.peau(nom, triangles, plein=plein)
    dehors = (v[f][:, :, 1].min(1) > coupe - 0.06) | (g.distance(v[f].mean(1), nom) > 0.9)          # la tranche et le dos ; le reste est la paroi
    ranger(sac, mat, v, f[~dehors], teinte)
    ranger(sac, tranche[0], v, f[dehors], lambda p, q: np.asarray(tranche[1]) * np.where(q[:, 1:2] > 0.7, 1.0, 0.62), 30, 2.0)
    return sac


def concretion(b, at, long, r, rng, tint, mat='roc', sens=-1, cotes=9, anneaux=None, bout=0.012, echelle=1.0):
    """Une stalactite (sens -1) ou une stalagmite (1) : un cône bosselé, ses bourrelets, sa pointe."""
    n = max(6, int(long / 0.16))
    t = np.linspace(0, 1, n)
    prof = r * ((1 - t) ** (1.25 if sens < 0 else 0.80) * (1 - bout / r) + bout / r)
    prof *= 1 + 0.16 * np.sin(t * long * (anneaux or rng.uniform(5, 9)) + rng.uniform(0, 6)) * (1 - t) + rng.normal(0, 0.05, n)
    a = np.linspace(0, 2 * np.pi, cotes + 1)
    w = 1 + 0.16 * np.sin(2 * a + rng.uniform(0, 6)) + 0.08 * np.sin(3 * a + rng.uniform(0, 6))
    w[-1] = w[0]
    penche = rng.normal(0, 0.035, 2) * long
    P = np.empty((n, cotes + 1, 3))
    P[..., 0] = at[0] + (prof[:, None] * w) * np.cos(a) + (penche[0] * t ** 1.5)[:, None]
    P[..., 2] = at[2] + (prof[:, None] * w) * np.sin(a) + (penche[1] * t ** 1.5)[:, None]
    P[..., 1] = at[1] + (sens * long * t)[:, None]
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(du, dv) * (1 if sens < 0 else -1) + 1e-12)
    N[:, -1] = N[:, 0]
    tu, tv = Ch.TILE[mat]
    uv = np.stack([np.broadcast_to(a / (2 * np.pi) * max(1, round(2 * np.pi * r / (tu * echelle))), P.shape[:2]), np.broadcast_to((t * long / (tv * echelle))[:, None], P.shape[:2])], -1)
    c = np.asarray(tint, float) * (1 + rng.normal(0, 0.06)) * (0.84 + 0.36 * t)[:, None, None] * np.ones(P.shape)
    grid(b, mat, P, uv, np.clip(c, 0, 1), N, np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N[0, 0]) < 0)
    return at + np.array((penche[0], sens * long, penche[1]))


def stalactites(g, b, rng, ou, tint, mat='roc', long=(0.5, 2.0), r=(0.07, 0.22), bas=3.2, nom='dedans', echelle=1.0, grappe=3):
    """Des grappes de stalactites sous la voûte, en ces points (x, z) ; aucune ne descend sous « bas »."""
    pointes = []
    for x, z in ou:
        for q in range(int(rng.integers(1, grappe + 1))):
            xx, zz = x + rng.normal(0, 0.30) * (q > 0), z + rng.normal(0, 0.30) * (q > 0)
            y = float(g.plafond(xx, zz, nom))
            l = min(rng.uniform(*long) * (1.0 if q == 0 else 0.55), y - bas)
            if l > 0.25:
                pointes.append(concretion(b, np.array((xx, y + 0.12, zz)), l + 0.12, rng.uniform(*r) * (1.0 if q == 0 else 0.7) * (0.6 + 0.4 * l), rng, tint, mat, echelle=echelle))
    return pointes


def contour(salle=SALLE, n=720):
    """Le pied de la paroi d'une salle, avant ses creux : points (x, z), normales vers la roche et longueur parcourue."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    p = np.stack([salle[0] + salle[2] * np.sign(c) * np.abs(c) ** 0.5, salle[1] + salle[3] * np.sign(s) * np.abs(s) ** 0.5], 1)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    q = unit(np.stack([d[:, 1], -d[:, 0]], 1))
    return p, q, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def tailler(g, e, mat, teinte, dehors=None, triangles=(34000, 20000), echelle=1.0, angle=38.0, x=(-15.6, 15.6), z=(-34.6, 0.6), haut=11.6, matieres=None):
    """La paroi, en morceaux : la galerie, la voûte et les deux côtés de la salle (chacun ses lampes) ; dehors : (matière, teinte) de la falaise."""
    g.volume('dedans', x, (-0.45, haut), z)
    v, f = g.peau('dedans', triangles[0], garde=lambda m: (m[:, 2] < -1.0) & (m[:, 1] > -0.30) & (g.distance(m) < 0.6) & (m[:, 1] < haut - 0.3))
    m = v[f].mean(1)
    galerie = m[:, 2] > g.S[0, 1] + g.S[0, 3] + 0.3
    voute = ~galerie & (m[:, 1] > COUPE)
    for nom, ici in (('galerie', galerie), ('voute', voute), ('mur_g', ~galerie & ~voute & (m[:, 0] < 0)), ('mur_d', ~galerie & ~voute & (m[:, 0] >= 0))):
        ranger(e.partie(nom), matieres or mat, v, f[ici], teinte, angle, echelle)
    if dehors:
        g.volume('dehors', (-27.5, 27.5), (-0.6, g.F[2] + 4.5), (-10.5, 5.5), 0.22)
        v, f = g.peau('dehors', triangles[1], garde=lambda m: (m[:, 2] > -1.5 - 8.4 * ((m[:, 1] > 6.6) | (np.abs(m[:, 0]) > 9))) & (m[:, 1] > -0.4) & (np.abs(m[:, 0]) < 26.8) & (m[:, 2] < 5.2))
        ranger(e.partie('falaise'), dehors[0], v, f, dehors[1], angle, echelle * 1.2)
    return g


def caillasse(b, g, rng, tint, n=150, taille=(0.05, 0.17), mat='roc', nom='dedans'):
    """Des pierres tombées au pied des parois : jamais plus de 15 cm là où l'on marche."""
    p, q, _ = contour(g.S[0])
    for _ in range(n):
        i = int(rng.integers(len(p)))
        d = rng.uniform(-0.15, 1.1)
        x, z = p[i] - q[i] * d
        if g.distance(np.array((x, 0.5, z)), nom) > 0.1:
            continue
        k = rng.uniform(*taille) * (1.6 if d < 0.2 else 1.0)
        boulder(b, (x, k * 0.25, z), (k * 1.4, k, k * 1.1), int(rng.integers(9999)), 1, mat, tints(rng, tint, 0.14), turn(rng.uniform(0, 360)), 8, 0.10, 0.25)
    return b
