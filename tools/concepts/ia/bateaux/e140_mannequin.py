"""140 : le mannequin d'entraînement (src/training). Un corps complet pour BodyRig.whole() : le buste, le bassin et la tête dans le repère du modèle
(pieds en y = 0, il regarde vers -z, sa droite est +x), chaque pièce de membre autour de son articulation, comme body_parts.gd les attend.
Tout est dessiné bras le long du corps, à sa place (pour que les ombres soient justes) ; Mannequin.write() ramène ensuite chaque pièce à son articulation."""
import json
import sys

from coques import *

ARTICULATIONS = {'bras': (0.305, 1.375, 0.0), 'avant_bras': (0.305, 1.110, 0.0), 'poing': (0.305, 0.845, -0.03), 'cuisse': (0.115, 0.820, 0.0), 'tibia': (0.115, 0.410, 0.0), 'pied': (0.115, 0.410, 0.0)}
EPAULE, COUDE, MAIN, HANCHE, GENOU = (np.array(ARTICULATIONS[k]) for k in ('bras', 'avant_bras', 'poing', 'cuisse', 'tibia'))
CHEVILLE = np.array((0.115, 0.077, 0.0))
DEVANT = -Z
LAITON = (0.82, 0.70, 0.52)


class Mannequin(Objet):
    def __init__(self, nom, graine=1):
        super().__init__(nom, graine)
        self.fin = dict(cube=0.024, au_moins=0.30)

    def membre(self, nom, s):
        """La pièce d'un membre, à droite (s = 1) ou à gauche."""
        return self.partie(('poing' if s > 0 else 'poing_g') if nom == 'poing' else nom + ('_d' if s > 0 else '_g'))

    def write(self, *a, **k):
        for nom, bag in self.objects.items():
            racine = nom[:-2] if nom.endswith(('_d', '_g')) else nom
            if racine in ARTICULATIONS:
                o = np.array(ARTICULATIONS[racine]) * (-1 if nom.endswith('_g') else 1, 1, 1)
                for parts in bag.mats.values():
                    for i, part in enumerate(parts):                                          # des copies : deux morceaux peuvent partager leurs points
                        v, n = part[0] - o, part[4]
                        if racine == 'poing':                                                 # le jeu tient la main couchée : les doigts vers le dehors en x, la jointure du poignet derrière (body_rig.gd, _set_wrist)
                            q = -1 if nom.endswith('_g') else 1
                            v, n = (np.stack([-q * w[:, 1], q * w[:, 0], w[:, 2]], 1) for w in (v, n))
                        parts[i] = (v, *part[1:4], n, *part[5:])
        return super().write(*a, **k)


# --- De quoi le faire ------------------------------------------------------------------------------------------------------------------------------

def forme(b, mat, a, z, profil, tint, rng, cotes=16, n=14, plis=0.0, npli=9, bosse=0.012, cotele=0, relief=0.05, bouts=True):
    """Un corps rembourré de a à z : profil [(part, demi-largeur, demi-profondeur)] ; plis : fronces aux deux bouts ; cotele : nombre de boudins matelassés ;
    tint : une teinte, ou fonction (angle, part) -> teintes. Rend f(angle depuis le devant, part) -> points."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    e1 = unit(DEVANT - d * np.dot(DEVANT, d))
    e2 = np.cross(e1, d)
    e2 = e2 if e2[0] > 0 else -e2
    q = np.asarray(profil, float)
    rx, rz = PchipInterpolator(q[:, 0], q[:, 1]), PchipInterpolator(q[:, 0], q[:, 2])
    ph = rng.uniform(0, 6.28, 6)

    def f(A, T, bombe=True):
        A, T = np.broadcast_arrays(np.asarray(A, float), np.asarray(T, float))
        serre = np.clip(1 - np.minimum(T, 1 - T) / 0.22, 0, 1)
        k = 1 + plis * serre * np.sin(npli * A + ph[0] + 2 * T) + bosse * (np.sin(2 * A + ph[1] + 7 * T) + np.sin(3 * A + ph[2] - 9 * T))
        if cotele and bombe:
            k = k + relief * (np.abs(np.sin(cotele * A / 2)) ** 0.6 - 0.75)
        T_ = np.clip(T, 0, 1)
        return a + (z - a) * T[..., None] + e2 * (np.sin(A) * rx(T_) * k)[..., None] + e1 * (np.cos(A) * rz(T_) * k)[..., None]
    A, T = np.meshgrid(np.linspace(-np.pi, np.pi, cotes + 1), np.linspace(0, 1, n + 1), indexing='ij')
    P = f(A, T)
    e = 1e-3
    N_ = unit(np.cross(f(A + e, T) - f(A - e, T), f(A, np.minimum(T + e, 1)) - f(A, np.maximum(T - e, 0))))
    c = P - (a + (z - a) * T[..., None])
    N_ = N_ * np.where(np.sum(N_ * c, -1, keepdims=True) < 0, -1, 1)
    serre = np.clip(1 - np.minimum(T, 1 - T) / 0.22, 0, 1)
    ombre = 1 + 0.9 * plis * serre * np.sin(npli * A + ph[0] + 2 * T) * 3
    if cotele:
        ombre = ombre * (0.62 + 0.42 * np.abs(np.sin(cotele * A / 2)) ** 0.6)
    col = np.asarray(tint(A, T)) if callable(tint) else np.broadcast_to(teinte(tint), P.shape)
    L_ = np.linalg.norm(z - a)
    tour = 2 * np.pi * float(np.mean(q[:, 1:]))
    uv = np.stack([T * L_, A / (2 * np.pi) * tour], -1) / np.asarray(TILE[mat]) + rng.random(2)
    w = np.cross(P[1, n // 2 + 1] - P[1, n // 2], P[2, n // 2] - P[1, n // 2])
    grid(b, mat, P, uv, np.clip(col * ombre[..., None], 0, 1), N_, np.dot(w, N_[1, n // 2]) < 0)
    if bouts:
        for j, s in ((0, -1), (n, 1)):
            v = np.vstack([P[:-1, j], [P[:-1, j].mean(0) + d * s * 0.012]])
            t = [((i + 1) % cotes, i, cotes) for i in range(cotes)]
            if np.dot(np.cross(v[t[0][1]] - v[t[0][0]], v[t[0][2]] - v[t[0][0]]), d * s) < 0:
                t = [u[::-1] for u in t]
            b.add(mat, v, t, v[:, (0, 2)] / TILE[mat][0], np.clip(np.vstack([col[:-1, j], col[:1, j]]) * 0.8, 0, 1), np.broadcast_to(d * s, v.shape))
    return f


def devant(f, a0=1.15, t0=1.0, t1=0.0):
    """Le devant d'une forme en (u, v) de voile : u de gauche à droite, v de haut en bas ; pour rond_peint()."""
    return lambda u, v: f((np.asarray(u) - 0.5) * 2 * a0, t0 + (t1 - t0) * np.asarray(v))


def paille(b, at, sens, n, long, rng, etale=0.45, r=0.0036, tint=(0.86, 0.76, 0.52), rayon=0.02):
    """Une touffe de paille qui sort d'une couture."""
    d = unit(sens)
    for _ in range(n):
        q = unit(d + rng.normal(0, etale, 3))
        o = np.asarray(at, float) + rng.normal(0, 1, 3) * rayon * 0.6
        L_ = long * rng.uniform(0.55, 1.15)
        tube(b, 'paille', [o - q * 0.02, o + q * L_ * 0.5, o + q * L_ + (0, -0.18 * L_, 0)], (r, r, r * 0.5), 3, tint=tints(rng, tint, 0.14), caps=False)


def collerette(b, at, axe, rayon, n, long, rng, evase=0.9, **k):
    """De la paille tout autour d'une ouverture serrée par une corde."""
    d = unit(axe)
    m = vers(d)
    for q in np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 1):
        o = m @ np.array((np.sin(q), 0, np.cos(q)))
        paille(b, np.asarray(at, float) + o * rayon, d + o * evase, 2, long, rng, 0.20, rayon=0.008, **k)


def liure(b, at, axe, rx, rz, tours, fil, tint=0.70, rng=None):
    """Des tours de corde autour d'une forme ovale."""
    d = unit(axe)
    e1 = unit(DEVANT - d * np.dot(DEVANT, d))
    e2 = np.cross(e1, d)
    a = np.linspace(0, 2 * np.pi, 17)
    for k in range(tours):
        p = np.asarray(at, float) + e2 * (np.sin(a) * (rx + fil * 0.5))[:, None] + e1 * (np.cos(a) * (rz + fil * 0.5))[:, None] + d * ((k - (tours - 1) / 2) * fil * 1.9 + 0.12 * fil * np.sin(a + k))[:, None]
        cord(b, p, fil, 4, tint)


def plaque(b, mat, p, n, large, epais, tint):
    """Une lame de métal qu'on voit aussi par dedans : bande() ne fait que le dehors."""
    n = unit(n)
    bande(b, mat, p, n, large, epais, tint)
    bande(b, mat, (p + n * epais)[::-1], -n[::-1], large, epais, np.asarray(teinte(tint)) * 0.5)


def cible_peinte(b, f, cu, cv, r, rouge_, creme, mat='toile', dehors=0.007):
    rond_peint(b, f, cu, cv, 0, r, mat, creme, -1, 32, dehors, nr=5)
    for r0, r1 in ((0.76, 0.93), (0.40, 0.58), (0.0, 0.20)):
        rond_peint(b, f, cu, cv, r0 * r, r1 * r, mat, rouge_, -1, 32, dehors + 0.0035, nr=2)


def cible_de_bois(b, at, axe, r, bagues, cercle, dos='chene'):
    """Un disque de bois bombé, ses anneaux peints [(part du rayon, matière, teinte)] du bord vers le milieu, son cercle."""
    n = unit(axe)
    h = lambda q: 0.020 + 0.016 * (1 - q * q)
    parts = [q for q, _, _ in bagues] + [0.0]
    for (q1, mat, c), q0 in zip(bagues, parts[1:]):
        tournage(b, mat, [(q1 * r, h(q1)), ((q0 + q1) / 2 * r, h((q0 + q1) / 2)), (q0 * r, h(q0))], at, n, 28, c)
    tournage(b, dos, [(0, -0.004), (r, -0.004), (r, h(1))], at, n, 28, (0.5, 0.42, 0.36))
    a = np.linspace(0, 2 * np.pi, 29)
    m = vers(n)
    cercle(np.stack([np.sin(a) * r, 0 * a + 0.018, np.cos(a) * r], 1) @ m.T + np.asarray(at, float))


def fleche_plantee(b, at, sens, rng, plume=(0.62, 0.16, 0.12), long=0.44):
    """Une flèche oubliée : la hampe et son empennage ; sens : d'où elle vient."""
    d = unit(sens)
    a = np.asarray(at, float)
    tube(b, 'chene', [a - d * 0.03, a + d * long], (0.0052, 0.0052), 5, tint=(0.92, 0.84, 0.72))
    e = unit(np.cross(d, Y))
    for q in (0.4, 2.5, 4.6):
        w = e * np.cos(q) + np.cross(d, e) * np.sin(q)
        P = np.array([[a + d * long * t + w * (0.005 + h * l_) for h in (0, 1)] for t, l_ in ((0.74, 0.004), (0.79, 0.024), (0.94, 0.026), (0.985, 0.010))])
        sheet(b, 'laine', P, plume)


def piece_cousue(b, f, A, T, da, dt, mat, tint, rng, fil=(0.86, 0.78, 0.62), dehors=0.006):
    """Une pièce cousue sur une forme, à gros points."""
    a, t = np.linspace(-1, 1, 5), np.linspace(1, -1, 5)
    G = f(A + da * a[:, None], T + dt * t[None])
    c = f(np.full(1, A), np.full(1, T))[0]
    N_ = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    N_ = N_ * np.where(np.sum(N_ * (G - f(np.full((5, 5), A + np.pi), np.full((5, 5), T))), -1, keepdims=True) < 0, -1, 1)
    G = G + N_ * dehors
    uv = np.stack([a[:, None] * np.linalg.norm(G[-1, 2] - G[0, 2]) / 2 * np.ones((1, 5)), t[None] * np.linalg.norm(G[2, -1] - G[2, 0]) / 2 * np.ones((5, 1))], -1) / np.asarray(TILE[mat])
    w = np.cross(G[2, 3] - G[2, 2], G[3, 2] - G[2, 2])
    grid(b, mat, G, uv, np.broadcast_to(teinte(tint), G.shape), N_, np.dot(w, N_[2, 2]) < 0)
    for edge, ne in ((G[:, 0], N_[:, 0]), (G[-1], N_[-1]), (G[::-1, -1], N_[::-1, -1]), (G[0, ::-1], N_[0, ::-1])):
        L_ = lengths(edge)
        d = np.arange(0.012, L_[-1], 0.024)
        at = lambda q: np.stack([np.interp(d, L_, q[:, k]) for k in range(3)], 1)
        p, n = at(edge), unit(at(ne))
        w_ = np.cross(n, unit(edge[-1] - edge[0]))
        piqures(b, 'corde', p + w_ * 0.009 + n * 0.001, p - w_ * 0.009 + n * 0.001, n, 0.005, 0.004, fil)


def ruban(b, at, long, large, rng, tint, sens=(0, -1, 0), onde=0.02, mat='laine', bout=0.2):
    """Un ruban qui pend (algue, étoffe) ; se voit des deux côtés."""
    d = unit(sens)
    e = unit(np.cross(d, unit(rng.normal(0, 1, 3) * (1, 0.1, 1))))
    t = np.linspace(0, 1, 7)
    ph = rng.uniform(0, 6.28)
    n = np.cross(d, e)
    axe = np.asarray(at, float) + d * (t * long)[:, None] + n * (onde * np.sin(ph + 7 * t) * t)[:, None]
    r = large / 2 * np.interp(t, (0, 0.15, 0.7, 1), (0.6, 1.0, 0.9, bout)) * (1 + 0.18 * np.sin(ph * 2 + 13 * t))
    P = np.stack([axe - e * r[:, None], axe + e * r[:, None]], 1)
    c = teinte(tint) * (0.75 + 0.35 * t)[:, None, None]
    sheet(b, mat, P, np.broadcast_to(c, P.shape))


# --- 140.1 : l'homme de paille ----------------------------------------------------------------------------------------------------------------------

def homme_de_paille(e):
    rng = e.rng
    sac_, sac2, cuir = (0.58, 0.535, 0.48), (0.47, 0.43, 0.39), (0.46, 0.37, 0.31)
    fer, corde = ('forge', (0.44, 0.42, 0.41)), 0.62
    pieu = (0.62, 0.54, 0.46)
    # le buste : un sac bourré, froncé au cou et à la taille, la cible peinte dessus
    b = e.partie('torse')
    f = forme(b, 'toile', (0, 0.925, 0), (0, 1.475, 0.005), [(0, 0.135, 0.105), (0.12, 0.172, 0.135), (0.42, 0.188, 0.150), (0.76, 0.232, 0.158), (0.90, 0.200, 0.130), (1, 0.066, 0.066)], sac_, rng, 32, 20, 0.055, 11, 0.012)
    g = devant(f)
    cible_peinte(b, g, 0.5, 0.42, 0.150, (0.50, 0.12, 0.10), (0.76, 0.72, 0.64))
    collerette(b, (0, 1.468, 0), Y, 0.060, 16, 0.085, rng, 1.3)
    liure(b, (0, 1.452, 0.004), Y, 0.084, 0.082, 3, 0.011, corde)
    liure(b, (0, 0.955, 0), Y, 0.150, 0.118, 3, 0.012, corde)
    piece_cousue(b, f, 1.72, 0.40, 0.34, 0.11, 'basane', cuir, rng)
    piece_cousue(b, f, -2.55, 0.62, 0.36, 0.13, 'toile', (0.44, 0.40, 0.36), rng)
    piece_cousue(b, f, -1.55, 0.24, 0.26, 0.08, 'toile', (0.52, 0.20, 0.15), rng)
    for A, T in ((0.62, 0.21), (-1.05, 0.80), (2.6, 0.30)):                                      # des coups l'ont ouvert
        o = f(np.full(1, A), np.full(1, T))[0]
        paille(b, o, o - (0, o[1], 0) + (0, -0.02, 0), 12, 0.075, rng, 0.45, rayon=0.016)
    for (A, T), s in (((0.36, 0.72), (0.35, 0.22, -1)), ((-0.16, 0.44), (-0.22, 0.10, -1)), ((2.75, 0.70), (0.30, 0.35, 1))):
        fleche_plantee(b, f(np.full(1, A), np.full(1, T))[0], s, rng)
    for s in (-1, 1):                                                                        # les épaulières : des douelles de tonneau sur la barre des bras
        tube(b, 'chene', [(s * 0.10, 1.392, 0.0), (s * 0.292, 1.380, 0.0)], (0.030, 0.027), 8, tint=pieu, rng=rng)
        collerette(b, (s * 0.196, 1.386, 0), X * s, 0.055, 9, 0.060, rng, 1.2)
    # le bassin : une culotte de sac, une jupe de lambeaux, le pieu qui dépasse derrière
    h = e.partie('bassin')
    forme(h, 'toile', (0, 0.765, 0), (0, 0.955, 0), [(0, 0.115, 0.090), (0.25, 0.178, 0.130), (0.65, 0.176, 0.134), (1, 0.140, 0.110)], sac2, rng, 24, 8, 0.045, 11)
    lanieres = [((0.50, 0.40, 0.32), 'basane'), ((0.42, 0.13, 0.10), 'laine'), ((0.46, 0.42, 0.37), 'laine')]
    for i in range(18):
        q = 2 * np.pi * i / 18
        c, m_ = lanieres[i % 3]
        o = np.array((np.sin(q) * 0.168, 0.928, -np.cos(q) * 0.132))
        n = unit((np.sin(q), 0, -np.cos(q)))
        L_, t = rng.uniform(0.17, 0.25), np.linspace(0, 1, 5)
        w = np.cross(Y, n) * 0.036
        axe = o + n * (0.012 + 0.055 * t ** 0.7)[:, None] - Y * (t * L_)[:, None]
        k = np.interp(t, (0, 0.8, 1), (1, 1.05, 0.45))[:, None]
        for sens in ((1, -1) if m_ == 'basane' else (1,)):
            P = np.stack([axe + w * k * sens, axe - w * k * sens], 1)
            sheet(h, m_, P, np.broadcast_to(teinte(tints(rng, c, 0.10)) * (0.8 + 0.25 * t)[:, None, None], P.shape))
    bande(h, 'basane', np.array([(np.sin(a) * 0.180, 0.930, -np.cos(a) * 0.143) for a in np.linspace(0, 2 * np.pi, 25)]), np.array([(np.sin(a), 0, -np.cos(a)) for a in np.linspace(0, 2 * np.pi, 25)]), 0.044, 0.007, cuir, caps=False)
    anneau(h, fer[0], (0.0, 0.930, -0.156), Z, 0.026, 0.006, fer[1], 14, 5)
    # la tête : un sac noué, deux boutons, une bouche cousue, sous un pot de fer cabossé
    t = e.partie('tete')
    k = forme(t, 'toile', (0, 1.475, 0.0), (0, 1.775, 0.005), [(0, 0.056, 0.058), (0.13, 0.082, 0.086), (0.38, 0.104, 0.114), (0.66, 0.103, 0.113), (0.9, 0.066, 0.072), (1, 0.02, 0.02)], (0.66, 0.61, 0.54), rng, 24, 14, 0.05, 9, 0.010)
    liure(t, (0, 1.492, 0.0), Y, 0.066, 0.068, 2, 0.010, corde)
    for s, r in ((-1, 0.022), (1, 0.017)):                                                      # deux boutons dépareillés
        o = k(np.full(1, s * 0.42), np.full(1, 0.50))[0]
        n = unit((s * 0.42, 0.02, -1))
        tournage(t, 'chene' if s > 0 else 'os', [(r, 0.0), (r * 1.05, 0.005), (r * 0.82, 0.008), (r * 0.70, 0.005), (0, 0.005)], o + n * 0.001, n, 12, (0.30, 0.24, 0.20) if s > 0 else (0.80, 0.76, 0.66))
        piqures(t, 'corde', [o + n * 0.009 - (0.008, 0.007, 0)], [o + n * 0.009 + (0.008, 0.007, 0)], n, 0.004, 0.003, 0.3)
    a = np.linspace(-0.56, 0.56, 12)
    P = k(a, 0.255 - 0.09 * np.cos(a * 2.2) + 0.05)
    n = unit(P * (1, 0, 1))
    cord(t, P + n * 0.002, 0.0032, 4, 0.22)
    piqures(t, 'corde', P[1:-1] + n[1:-1] * 0.004 + Y * 0.011, P[1:-1] + n[1:-1] * 0.004 - Y * 0.011, n[1:-1], 0.005, 0.004, 0.24)
    pot = [(0.140, 1.640), (0.133, 1.646), (0.126, 1.690), (0.121, 1.745), (0.105, 1.795), (0.066, 1.826), (0.0, 1.836)]
    A, J = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.arange(len(pot)), indexing='ij')
    q = np.array(pot)
    R, H = q[J, 0], q[J, 1] + 0.020 * np.cos(A) * -1 * 0
    creux = 1 - 0.13 * np.exp(-((A - 5.3) / 0.35) ** 2 - ((J - 3.2) / 1.1) ** 2) - 0.09 * np.exp(-((A - 2.2) / 0.3) ** 2 - ((J - 2.5) / 1.0) ** 2)      # ses bosses
    P = np.stack([np.sin(A) * R * creux * 0.94, H, -np.cos(A) * R * creux * 1.05], -1)
    P = (P - (0, 1.70, 0)) @ turn(0, 7, 9).T + (0.004, 1.705, 0.002)
    N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N_ = N_ * np.where(np.sum(N_ * (P - (0, 1.68, 0)), -1, keepdims=True) < 0, -1, 1)
    w = np.cross(P[3, 3] - P[3, 2], P[4, 2] - P[3, 2])
    uv = np.stack([A * 0.12, H], -1) / np.asarray(TILE['fer'])
    for s_ in (1, -1):
        grid(t, 'fer', P - N_ * (0 if s_ > 0 else 0.004), uv, np.broadcast_to(np.array((0.62, 0.59, 0.57)) * (1 if s_ > 0 else 0.4), P.shape), N_ * s_, (np.dot(w, N_[3, 2]) < 0) != (s_ < 0))
    tube(t, fer[0], P[:, 0], (0.0075,) * 2, 6, tint=fer[1], caps=False)
    for i in range(1, 24, 4):
        rivet(t, P[i, 1], N_[i, 1], 0.006)
    collerette(t, (0, 1.655, 0.02), -Y, 0.112, 14, 0.070, rng, 0.45)
    # les bras et les jambes : des boudins de paille ficelés sur des pieux
    for s in (-1, 1):
        w = lambda p: np.asarray(p, float) * (s, 1, 1)
        a = e.membre('bras', s)
        fb = forme(a, 'toile', w(EPAULE + (-0.006, 0.066, 0)), w(COUDE + (0, -0.005, 0)), [(0, 0.018, 0.018), (0.07, 0.050, 0.052), (0.20, 0.074, 0.076), (0.55, 0.065, 0.067), (0.85, 0.052, 0.054), (1, 0.034, 0.034)], tints(rng, sac_, 0.05), rng, 16, 10, 0.06, 7)
        liure(a, w(COUDE + (0, 0.035, 0)), Y, 0.044, 0.046, 3, 0.009, corde)
        liure(a, w(EPAULE + (0, -0.075, 0)), Y, 0.068, 0.070, 2, 0.009, corde)
        boule(a, 'chene', w(COUDE), 0.034, pieu, 9, 6)
        if s < 0:
            piece_cousue(a, fb, -1.2, 0.42, 0.55, 0.16, 'basane', cuir, rng, dehors=0.004)
        else:                                                                                # une plaque de fer bouillie sur l'épaule qui frappe
            for i, y in enumerate((0.030, -0.008, -0.046)):
                q = np.linspace(-1.9, 1.9, 11)
                r = 0.084 - 0.002 * i
                plaque(a, fer[0], np.stack([EPAULE[0] + np.cos(q) * r, 0 * q + EPAULE[1] + y - 0.012 * np.cos(q), np.sin(q) * r], 1), np.stack([np.cos(q), 0 * q + 0.25, np.sin(q)], 1), 0.050, 0.004, fer[1])
                for v in (-1.6, 1.6):
                    rivet(a, (EPAULE[0] + np.cos(v) * (r + 0.004), EPAULE[1] + y, np.sin(v) * (r + 0.004)), (np.cos(v), 0, np.sin(v)), 0.006)
        v = e.membre('avant_bras', s)
        forme(v, 'toile', w(COUDE + (0, 0.010, 0)), w(MAIN + (0, 0.045, 0.012)), [(0, 0.030, 0.030), (0.20, 0.050, 0.052), (0.55, 0.049, 0.050), (0.85, 0.036, 0.038), (1, 0.028, 0.030)], tints(rng, sac_, 0.05), rng, 14, 9, 0.06, 7)
        for y in (-0.055, -0.115, -0.170):
            liure(v, w(COUDE + (0, y, -0.012 * -y / 0.2)), Y, 0.046, 0.048, 1, 0.008, corde)
        collerette(v, w(MAIN + (0, 0.060, 0.010)), -Y, 0.026, 8, 0.050, rng, 0.9)
        m = e.membre('poing', s)                                                               # la main : un gant de cuir bourré, ficelé sur le manche
        forme(m, 'basane', w(MAIN + (0, 0.045, 0.008)), w(MAIN + (0, -0.040, 0.0)), [(0, 0.024, 0.030), (0.3, 0.036, 0.046), (0.7, 0.036, 0.047), (1, 0.018, 0.026)], cuir, rng, 12, 6, 0.04, 7)
        for z in (-0.036, -0.012, 0.012, 0.036):
            q = np.linspace(-0.5, 3.6, 8)
            tube(m, 'basane', [w(MAIN + (-0.030 * np.cos(u) * 1.15 - 0.002, -0.028 * np.sin(u) * 1.25 + 0.004, z)) for u in q], (0.0125, 0.0135, 0.012, 0.009), 6, tint=tints(rng, np.array(cuir) * 1.08, 0.06))
        tube(m, 'basane', [w(MAIN + p) for p in ((0.020, 0.028, -0.028), (0.002, 0.036, -0.046), (-0.022, 0.026, -0.048))], (0.014, 0.014, 0.010), 6, tint=cuir)
        # la jambe
        c = e.membre('cuisse', s)
        forme(c, 'toile', w(HANCHE + (0, 0.030, 0)), w(GENOU + (0, 0.002, 0)), [(0, 0.066, 0.076), (0.2, 0.086, 0.094), (0.6, 0.074, 0.080), (0.86, 0.056, 0.060), (1, 0.040, 0.042)], tints(rng, sac2, 0.05), rng, 16, 11, 0.05, 8)
        for y in (-0.19, -0.33):
            liure(c, w(HANCHE + (0, y, 0)), Y, 0.080 if y > -0.25 else 0.062, 0.085 if y > -0.25 else 0.066, 2, 0.010, corde)
        boule(c, 'chene', w(GENOU), 0.042, pieu, 9, 6)
        paille(c, w(HANCHE + (0.05, -0.26, -0.06)), (s * 0.8, -0.2, -1), 9, 0.06, rng, 0.5, rayon=0.012)
        j = e.membre('tibia', s)
        tube(j, 'chene', [w(GENOU + (0, 0.02, 0)), w((0.115, 0.23, 0.004)), w(CHEVILLE + (0, -0.02, 0))], (0.034, 0.036, 0.032), 9, tint=pieu, rng=rng, bump=0.05, seed=int(rng.integers(99)))
        forme(j, 'toile', w(GENOU + (0, -0.025, 0)), w((0.115, 0.165, 0)), [(0, 0.044, 0.046), (0.25, 0.064, 0.070), (0.7, 0.056, 0.061), (1, 0.040, 0.042)], tints(rng, sac_, 0.05), rng, 14, 8, 0.06, 7)
        for y in (0.335, 0.255, 0.182):
            liure(j, w((0.115, y, 0)), Y, 0.058 if y > 0.2 else 0.044, 0.063 if y > 0.2 else 0.046, 2 if y < 0.2 else 1, 0.009, corde)
        collerette(j, w((0.115, 0.165, 0)), -Y, 0.040, 10, 0.060, rng, 0.7)
        d = e.membre('pied', s)                                                                # un sabot taillé, cerclé de fer
        prof = [(-0.165, 0.020, 0.012, 0.046), (-0.140, 0.040, 0.004, 0.056), (-0.085, 0.052, 0.0, 0.074), (-0.030, 0.048, 0.0, 0.098), (0.030, 0.044, 0.0, 0.098), (0.066, 0.036, 0.0, 0.080), (0.078, 0.020, 0.012, 0.060)]
        q = np.linspace(0, 2 * np.pi, 13)
        P = np.array([[(s * (0.115 + np.cos(u) * r), np.clip((lo + hi) / 2 + np.sin(u) * (hi - lo) / 2 * 1.12, lo, hi), z_) for u in q] for z_, r, lo, hi in prof])
        N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        o = P.mean(1, keepdims=True)
        N_ = N_ * np.where(np.sum(N_ * (P - o), -1, keepdims=True) < 0, -1, 1)
        wd = np.cross(P[2, 3] - P[2, 2], P[3, 2] - P[2, 2])
        grid(d, 'chene', P, P[..., (2, 0)] / TILE['chene'], np.broadcast_to(np.array((0.66, 0.55, 0.44)), P.shape), N_, np.dot(wd, N_[2, 2]) < 0)
        for i, sg in ((0, -1), (len(prof) - 1, 1)):
            vv = np.vstack([P[i, :-1], [P[i, :-1].mean(0)]])
            tt = [((g_ + 1) % 12, g_, 12) for g_ in range(12)]
            if np.cross(vv[tt[0][1]] - vv[tt[0][0]], vv[tt[0][2]] - vv[tt[0][0]])[2] * sg < 0:
                tt = [u[::-1] for u in tt]
            d.add('chene', vv, tt, vv[:, :2], np.broadcast_to(np.array((0.60, 0.50, 0.40)), vv.shape), np.broadcast_to(Z * sg, vv.shape))
        bande(d, fer[0], P[2, :], unit(P[2] - P[2, :-1].mean(0)), 0.022, 0.004, fer[1], caps=False)
        paille(d, w((0.115, 0.098, 0.01)), Y, 12, 0.045, rng, 0.6, rayon=0.03)


# --- 140.2 : le maître d'armes de bois ---------------------------------------------------------------------------------------------------------------

def rotule(b, at, axe, r, bois, or_, rng):
    """Une rotule de laiton entre deux joues de bois tourné."""
    d = unit(axe)
    boule(b, 'laiton', at, r, or_, 14, 9)
    tournage(b, 'laiton', [(r * 0.42, r * 0.90), (r * 0.42, r * 1.12), (0, r * 1.14)], at, d, 10, np.asarray(or_) * 0.85)
    tournage(b, 'laiton', [(r * 0.42, r * 0.90), (r * 0.42, r * 1.12), (0, r * 1.14)], at, -d, 10, np.asarray(or_) * 0.85)


def maitre_de_bois(e):
    rng = e.rng
    miel, noyer = (0.80, 0.735, 0.66), (0.46, 0.38, 0.33)
    rouge_, creme, marine, dore = (0.52, 0.085, 0.075), (0.84, 0.80, 0.71), (0.17, 0.27, 0.50), (0.86, 0.66, 0.34)
    or_ = ('dorure', (0.92, 0.84, 0.74))
    # le buste : un gambison matelassé, mi-parti, la cible de bois sanglée dessus
    b = e.partie('torse')

    def parti(A, T):
        return np.where((np.sin(A) > 0)[..., None], np.array(rouge_), np.array(creme))
    f = forme(b, 'laine', (0, 0.920, 0), (0, 1.445, 0.0), [(0, 0.150, 0.118), (0.10, 0.152, 0.120), (0.40, 0.176, 0.140), (0.72, 0.215, 0.152), (0.90, 0.190, 0.130), (1, 0.080, 0.078)], parti, rng, 96, 16, 0.0, 9, 0.0, 24, 0.045)
    for T in (0.985, 0.02):
        a = np.linspace(-np.pi, np.pi, 25)
        cord(b, f(a, T, False) * (1.02, 1, 1.02), 0.0075, 5, dore)
    tournage(b, 'laine', [(0.082, 1.430), (0.090, 1.452), (0.082, 1.486), (0.066, 1.492), (0.060, 1.470)], (0, 0, 0), Y, 20, rouge_)          # le col
    tournage(b, 'chene', [(0.056, 1.440), (0.056, 1.500), (0, 1.505)], (0, 0, 0.0), Y, 16, miel)
    bagues = [(1.0, 'rouge', (0.70, 0.62, 0.60)), (0.80, 'blanc', (0.82, 0.80, 0.75)), (0.60, 'rouge', (0.70, 0.62, 0.60)), (0.40, 'blanc', (0.82, 0.80, 0.75)), (0.20, 'dorure', or_[1])]
    cible_de_bois(b, (0, 1.215, -0.150), (0, 0.06, -1), 0.128, bagues, lambda p: tube(b, 'laiton', p, (0.0085,) * 2, 7, tint=OR, caps=False))
    for i in range(8):
        q = (i + 0.5) * np.pi / 4
        rivet(b, (np.sin(q) * 0.114, 1.215 + np.cos(q) * 0.114, -0.176), DEVANT, 0.0050, 'laiton', OR)
    for s in (-1, 1):                                                                        # ses sangles
        for T0, T1 in ((0.72, 0.985), (0.40, 0.33)):
            q = np.linspace(0, 1, 7)
            A = s * np.interp(q, (0, 1), (0.52, 1.0 if T0 > 0.5 else 2.9))
            P = f(A, T0 + (T1 - T0) * q, False) * (1.035, 1, 1.035)
            bande(b, 'basane', P, unit(P * (1, 0, 1)), 0.024, 0.005, (0.46, 0.32, 0.24))
        tube(b, 'chene', [(s * 0.150, 1.385, 0), (s * 0.262, 1.378, 0)], (0.046, 0.036), 12, tint=miel)
        tournage(b, 'laiton', [(0.052, 0.0), (0.056, 0.006), (0.052, 0.012), (0.034, 0.012)], (s * 0.222, 1.380, 0), X * s, 14, OR)
    # le bassin : le chêne tourné, la ceinture, un court jupon à festons
    h = e.partie('bassin')
    tournage(h, 'chene', [(0.0, 0.742), (0.075, 0.748), (0.128, 0.785), (0.150, 0.840), (0.146, 0.900), (0.128, 0.938), (0.0, 0.940)], (0, 0, 0), Y, 22, miel)
    a = np.linspace(-np.pi, np.pi, 97)
    t = np.linspace(0, 1, 6)
    plis = 1 + 0.035 * np.sin(12 * a)[:, None] * t
    feston = 0.028 * np.abs(np.cos(6 * a))
    R = 0.160 + 0.062 * t ** 0.8
    P = np.stack([np.sin(a)[:, None] * R * plis, 0.930 - (0.165 + feston[:, None]) * t, -np.cos(a)[:, None] * R * 0.84 * plis], -1)
    N_ = unit(P * (1, 0, 1) + Y * 0.02)
    c = np.where((np.sin(a) > 0)[:, None, None], np.array(creme), np.array(rouge_)) * (0.80 + 0.22 * t)[None, :, None] * (0.86 + 0.2 * np.sin(12 * a))[:, None, None]
    uv = np.stack([a[:, None] * 0.17 * np.ones(6), 0.17 * t * np.ones((97, 1))], -1) / np.asarray(TILE['laine'])
    w = np.cross(P[1, 1] - P[1, 0], P[2, 0] - P[1, 0])
    grid(h, 'laine', P, uv, np.clip(c, 0, 1), N_, np.dot(w, N_[1, 0]) < 0)
    cord(h, P[:, -1], 0.0062, 5, dore)
    q = np.linspace(0, 2 * np.pi, 29)
    bande(h, 'basane', np.stack([np.sin(q) * 0.166, 0 * q + 0.922, -np.cos(q) * 0.137], 1), np.stack([np.sin(q), 0 * q, -np.cos(q)], 1), 0.040, 0.007, (0.42, 0.28, 0.21), caps=False)
    for u in q[1:-1:2]:
        rivet(h, (np.sin(u) * 0.173, 0.922, -np.cos(u) * 0.144), (np.sin(u), 0, -np.cos(u)), 0.0060, 'laiton', OR)
    tournage(h, 'laiton', [(0.030, 0.0), (0.032, 0.006), (0.024, 0.012), (0, 0.014)], (0, 0.922, -0.142), DEVANT, 16, OR)
    gland_(h, (0.052, 0.905, -0.150), (0.1, -1, -0.12), 1.7, dore)
    cord(h, [(0.030, 0.922, -0.149), (0.052, 0.905, -0.150)], 0.005, 4, dore)
    # la tête : un œuf de chêne au visage à peine taillé, un armet de laiton, son plumet
    t = e.partie('tete')
    tournage(t, 'chene', [(0.0, 1.462), (0.046, 1.468), (0.052, 1.500), (0.046, 1.522), (0.058, 1.540)], (0, 0, 0.004), Y, 18, noyer)
    tete = forme(t, 'chene', (0, 1.525, -0.004), (0, 1.790, 0.004), [(0, 0.030, 0.034), (0.10, 0.058, 0.068), (0.30, 0.080, 0.096), (0.58, 0.093, 0.112), (0.82, 0.076, 0.092), (0.95, 0.040, 0.050), (1, 0.010, 0.012)], (0.86, 0.79, 0.71), rng, 28, 18, 0, 9, 0.0)
    au = lambda A, T, d=0.0: tete(np.full(1, A), np.full(1, T))[0] + unit((np.sin(A), 0, -np.cos(A))) * d
    tube(t, 'chene', [au(0, 0.60, -0.004), au(0, 0.50, 0.004), au(0, 0.40, 0.014), au(0, 0.355, 0.004)], (0.007, 0.010, 0.013, 0.008), 7, tint=(0.85, 0.78, 0.70))
    for s in (-1, 1):
        A = np.linspace(0.16, 0.62, 6) * s                                                      # l'arcade, l'œil incrusté, la bouche
        tube(t, 'chene', [au(q, 0.605 - 0.05 * (abs(q) - 0.16), 0.0) for q in A], (0.004, 0.008, 0.007, 0.003), 6, tint=(0.80, 0.72, 0.64))
        o = au(s * 0.37, 0.505)
        n = unit((s * 0.37, 0, -1))
        boule(t, 'os', o - n * 0.002, 0.0145, (0.86, 0.84, 0.78), 10, 5, 0.45, n)
        boule(t, 'lisse', o + n * 0.0035, 0.0070, (0.05, 0.05, 0.06), 8, 4, 0.5, n)
    m_ = np.linspace(-0.40, 0.40, 7)
    tube(t, 'chene', [au(q, 0.235 + 0.10 * q * q, 0.0005) for q in m_], (0.002, 0.0055, 0.0065, 0.0055, 0.002), 6, tint=(0.40, 0.17, 0.13))
    heaume = [(0.118, 1.672), (0.121, 1.678), (0.114, 1.712), (0.104, 1.752), (0.082, 1.792), (0.046, 1.818), (0.0, 1.826)]
    A, J = np.meshgrid(np.linspace(0, 2 * np.pi, 33), np.arange(7), indexing='ij')
    q = np.array(heaume)
    nuque = np.where(J < 2, -0.075 * np.clip(-np.cos(A), 0, 1) ** 1.2 * 1.0, 0) + np.where(J == 2, -0.020 * np.clip(-np.cos(A), 0, 1), 0)
    P = np.stack([np.sin(A) * q[J, 0] * 0.90, q[J, 1] + nuque, -np.cos(A) * q[J, 0] * 1.08], -1) + (0, 0, 0.004)
    N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N_ = N_ * np.where(np.sum(N_ * (P - (0, 1.70, 0)), -1, keepdims=True) < 0, -1, 1)
    w = np.cross(P[3, 3] - P[3, 2], P[4, 2] - P[3, 2])
    for s_ in (1, -1):
        grid(t, 'acier', P - N_ * (0 if s_ > 0 else 0.004), np.stack([A * 0.12, q[J, 1]], -1) / np.asarray(TILE['acier']), np.broadcast_to(np.array((0.70, 0.70, 0.72)) * (1 if s_ > 0 else 0.45), P.shape), N_ * s_, (np.dot(w, N_[3, 2]) < 0) != (s_ < 0))
    tube(t, 'laiton', P[:, 0], (0.0068,) * 2, 6, tint=OR, caps=False)
    tube(t, 'laiton', P[:, 2] + N_[:, 2] * 0.001, (0.0050,) * 2, 5, tint=OR, caps=False)
    for i in range(1, 33, 4):
        rivet(t, (P[i, 1] + P[i, 2]) / 2, N_[i, 1], 0.0055, 'laiton', OR)
    u = np.linspace(-0.92, 1.35, 13)                                                          # la crête et son plumet rouge
    arete = np.stack([0 * u, 1.735 + 0.094 * np.cos(u), 0.004 + 0.122 * np.sin(u)], 1)
    tube(t, 'laiton', arete, (0.006, 0.011, 0.011, 0.006), 6, tint=OR)
    for i, v in enumerate(np.linspace(-0.55, 1.30, 9)):
        o = np.array((0, 1.735 + 0.100 * np.cos(v), 0.004 + 0.128 * np.sin(v)))
        d = unit((0, np.cos(v), np.sin(v)))
        L_ = 0.105 + 0.045 * np.sin((i + 1) / 10 * np.pi)
        for x, k in ((0.0, 1.0), (-1, 0.84), (1, 0.84)):                                       # trois rangs, ouverts en éventail
            c = X * x * 0.034
            plume_libre(t, np.array([o + X * x * 0.006, o + d * L_ * 0.5 * k + Z * 0.010 + c * 0.6, o + d * L_ * 0.85 * k + Z * 0.045 + c, o + d * L_ * k + Z * 0.085 + c * 1.35]), None, 0.030, X + Y * x * 0.5, 'laine', tints(rng, rouge_ if x == 0 else np.array(rouge_) * 1.35 if i % 3 else creme, 0.05), epais=0.012, contraste=0.5)
    # les membres : des fuseaux tournés, des rotules et des garnitures de laiton
    for s in (-1, 1):
        w = lambda p: np.asarray(p, float) * (s, 1, 1)

        def fuseau(q, a, z, prof, c=miel, cotes=16, filets=()):
            a, z = w(a), w(z)
            L_ = np.linalg.norm(z - a)
            tournage(q, 'chene', [(r, u_ * L_) for u_, r in prof], a, z - a, cotes, tints(rng, c, 0.03))
            for u_, r in filets:
                tournage(q, 'laiton', [(r - 0.004, u_ * L_ - 0.007), (r + 0.003, u_ * L_ - 0.005), (r + 0.003, u_ * L_ + 0.005), (r - 0.004, u_ * L_ + 0.007)], a, z - a, cotes, OR)
        a = e.membre('bras', s)
        rotule(a, w(EPAULE), Z, 0.050, miel, OR, rng)
        fuseau(a, EPAULE + (0, -0.030, 0), COUDE + (0, 0.022, 0), [(0, 0.020), (0.06, 0.044), (0.30, 0.056), (0.62, 0.050), (0.90, 0.036), (1, 0.020)], filets=((0.13, 0.048), (0.80, 0.042)))
        q = np.linspace(-1.7, 1.7, 13)                                                          # l'épaulière matelassée, à lames
        for i, (y, r) in enumerate(((0.050, 0.070), (0.010, 0.080), (-0.034, 0.082))):
            p = np.stack([s * (EPAULE[0] - 0.012 + np.cos(q) * r), EPAULE[1] + y - 0.018 * np.cos(q) + 0 * q, np.sin(q) * r * 1.05], 1)
            n = np.stack([s * np.cos(q), 0 * q + (0.9, 0.35, 0.10)[i], np.sin(q)], 1)
            plaque(a, 'acier', p, n, 0.058, 0.004, (0.72, 0.72, 0.74))
            tube(a, 'laiton', p + unit(np.cross(np.gradient(p, axis=0), n)) * 0.028 * s, (0.0036,) * 2, 5, tint=OR)
        tournage(a, 'acier', [(0.066, 0.0), (0.050, 0.020), (0.026, 0.030), (0, 0.032)], w(EPAULE + (-0.012, 0.062, 0)), Y, 16, (0.72, 0.72, 0.74))
        v = e.membre('avant_bras', s)
        rotule(v, w(COUDE), Z, 0.037, miel, OR, rng)
        bas = MAIN + (0, 0.048, 0.006)
        fuseau(v, COUDE + (0, -0.020, 0), bas, [(0, 0.016), (0.07, 0.034), (0.30, 0.046), (0.65, 0.038), (0.92, 0.026), (1, 0.018)], filets=((0.16, 0.038), (0.84, 0.030)))
        m = e.membre('poing', s)                                                               # la main : une paume, quatre doigts articulés refermés
        boule(m, 'laiton', w(MAIN + (0, 0.048, 0.006)), 0.024, OR, 12, 7)
        block(m, 'chene', w(MAIN + (0.016, 0.004, 0)), (0.030, 0.072, 0.084), miel, None, 0.010)
        for z in (-0.031, -0.0105, 0.0105, 0.031):
            c_ = [w(MAIN + p + (0, 0, z)) for p in ((0.022, -0.030, 0), (-0.004, -0.040, 0), (-0.030, -0.018, 0), (-0.028, 0.014, 0))]
            for p0, p1 in zip(c_[:-1], c_[1:]):
                tube(m, 'chene', [p0, (p0 + p1) / 2, p1], (0.0085, 0.0104, 0.0085), 7, tint=miel)
            for p0 in c_[1:3]:
                boule(m, 'laiton', p0, 0.0098, OR, 7, 4)
        tube(m, 'chene', [w(MAIN + p) for p in ((0.012, 0.030, -0.030), (-0.010, 0.036, -0.044), (-0.028, 0.026, -0.040))], (0.011, 0.012, 0.008), 7, tint=miel)
        c = e.membre('cuisse', s)
        rotule(c, w(HANCHE), X, 0.056, miel, OR, rng)
        fuseau(c, HANCHE + (0, -0.035, 0), GENOU + (0, 0.030, 0), [(0, 0.024), (0.05, 0.056), (0.28, 0.078), (0.60, 0.066), (0.92, 0.044), (1, 0.024)], filets=((0.12, 0.066), (0.83, 0.054)), cotes=18)
        j = e.membre('tibia', s)
        rotule(j, w(GENOU), X, 0.046, miel, OR, rng)
        tournage(j, 'acier', [(0.052, 0.0), (0.046, 0.014), (0.026, 0.026), (0, 0.030)], w(GENOU + (0, 0.002, -0.030)), DEVANT, 16, (0.72, 0.72, 0.74))
        tournage(j, 'laiton', [(0.050, -0.003), (0.056, 0.0), (0.054, 0.006), (0.048, 0.006)], w(GENOU + (0, 0.002, -0.030)), DEVANT, 16, OR)
        fuseau(j, GENOU + (0, -0.028, 0), CHEVILLE + (0, 0.020, 0), [(0, 0.020), (0.06, 0.040), (0.30, 0.058), (0.65, 0.044), (0.93, 0.030), (1, 0.018)], filets=((0.13, 0.047), (0.84, 0.035)))
        d = e.membre('pied', s)                                                                # le pied : un soulier de noyer au bout ferré de laiton
        boule(d, 'laiton', w(CHEVILLE + (0, 0.002, 0)), 0.032, OR, 12, 7)
        prof = [(-0.168, 0.012, 0.006, 0.022), (-0.150, 0.030, 0.0, 0.036), (-0.105, 0.043, 0.0, 0.050), (-0.045, 0.043, 0.0, 0.066), (0.010, 0.037, 0.0, 0.070), (0.050, 0.035, 0.0, 0.062), (0.068, 0.020, 0.004, 0.046)]
        q = np.linspace(0, 2 * np.pi, 15)
        P = np.array([[(s * (0.115 + np.cos(u) * r), np.clip((lo + hi) / 2 + np.sin(u) * (hi - lo) / 2 * 1.15, lo, hi), z_) for u in q] for z_, r, lo, hi in prof])
        N_ = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        N_ = N_ * np.where(np.sum(N_ * (P - P.mean(1, keepdims=True)), -1, keepdims=True) < 0, -1, 1)
        wd = np.cross(P[3, 3] - P[3, 2], P[4, 2] - P[3, 2])
        for part, mm, ct in ((slice(0, 3), 'laiton', OR), (slice(2, None), 'chene', noyer)):
            grid(d, mm, P[part], P[part][..., (2, 0)] / TILE[mm], np.broadcast_to(teinte(ct), P[part].shape), N_[part], np.dot(wd, N_[3, 2]) < 0)
        for i, sg in ((0, -1), (len(prof) - 1, 1)):
            vv = np.vstack([P[i, :-1], [P[i, :-1].mean(0) + Z * sg * 0.004]])
            tt = [((g_ + 1) % 14, g_, 14) for g_ in range(14)]
            if np.cross(vv[tt[0][1]] - vv[tt[0][0]], vv[tt[0][2]] - vv[tt[0][0]])[2] * sg < 0:
                tt = [u[::-1] for u in tt]
            d.add('laiton' if i == 0 else 'chene', vv, tt, vv[:, :2], np.broadcast_to(teinte(OR if i == 0 else noyer), vv.shape), np.broadcast_to(Z * sg, vv.shape))


# --- 140.3 : le naufragé -----------------------------------------------------------------------------------------------------------------------------

def bois_flotte(b, pts, rr, rng, tint=(0.74, 0.72, 0.69), cotes=9, noeuds=1):
    """Une branche roulée par la mer : tordue, bosselée, un moignon de rameau."""
    p = spline(np.asarray(pts, float), 9)
    p[1:-1] += rng.normal(0, 1, (7, 3)) * np.mean(rr) * 0.12
    tube(b, 'bois', p, rr, cotes, tint=tints(rng, tint, 0.06), rng=rng, bump=0.09, seed=int(rng.integers(999)))
    for _ in range(noeuds):
        i = int(rng.integers(3, 6))
        d = unit(np.cross(p[i + 1] - p[i - 1], rng.normal(0, 1, 3)) + 0.4 * (p[i + 1] - p[i - 1]))
        r = float(np.interp(i / 8, np.linspace(0, 1, len(rr)), rr))
        tube(b, 'bois', [p[i], p[i] + d * r * 1.5, p[i] + d * r * 2.3], (r * 0.5, r * 0.38, r * 0.26), 6, tint=tints(rng, tint, 0.08))
    return p


def pince(b, at, sens, plat, k, rng, tint=(0.56, 0.36, 0.27), ouvert=0.5):
    """Une grosse pince de crabe : la paume, le doigt fixe et le doigt mobile."""
    d, n = unit(sens), unit(plat)
    n = unit(n - d * np.dot(n, d))
    c = np.cross(n, d)
    o = np.asarray(at, float)
    q = lambda x, y, z=0.0: o + (d * x + c * y + n * z) * k
    tube(b, 'lisse', spline([q(-0.10, 0), q(0.15, 0.02), q(0.50, 0.04), q(0.80, 0.03)], 7), np.array((0.12, 0.26, 0.34, 0.20)) * k, 10, tint=tint, flat=0.62, up=np.broadcast_to(n, (7, 3)))
    for s, a in ((1, 0.10 + ouvert * 0.35), (-1, 0.16)):
        p = spline([q(0.60, s * 0.16), q(0.98, s * (0.24 + a * 0.4)), q(1.30, s * (0.16 + a * 0.4)), q(1.52, s * (0.02 + a * 0.3))], 7)
        tube(b, 'lisse', p, np.array((0.17, 0.15, 0.10, 0.018)) * k, 8, tint=np.asarray(tint) * (1.08 if s > 0 else 0.95), flat=0.75, up=np.broadcast_to(n, (7, 3)))
        for i in (2, 3, 4):
            boule(b, 'os', p[i] - c * s * 0.10 * k, 0.040 * k, (0.86, 0.80, 0.70), 6, 4)


def naufrage(e):
    rng = e.rng
    bois_, ivoire = (0.74, 0.72, 0.69), (0.78, 0.74, 0.65)
    corde, algues = 0.64, ((0.50, 0.54, 0.37), (0.60, 0.56, 0.40), (0.42, 0.49, 0.39))
    # le buste : une épine de bois flotté, une cage de côtes, une boule de verre pour cœur, la cible sur une carapace
    b = e.partie('torse')
    bois_flotte(b, [(0, 0.90, 0.045), (0.006, 1.10, 0.060), (-0.004, 1.30, 0.050), (0, 1.50, 0.012)], (0.040, 0.036, 0.038, 0.034), rng)
    p = bois_flotte(b, [(-0.292, 1.372, 0.0), (-0.13, 1.398, 0.018), (0.02, 1.402, 0.020), (0.292, 1.378, 0.0)], (0.032, 0.040, 0.042, 0.031), rng, noeuds=0)
    liure(b, (0, 1.395, 0.028), X, 0.060, 0.050, 4, 0.011, corde)
    for i, (y, rx, rz) in enumerate(((1.335, 0.168, 0.125), (1.265, 0.190, 0.142), (1.195, 0.192, 0.146), (1.125, 0.180, 0.138), (1.060, 0.158, 0.122))):
        for s in (-1, 1):
            a = np.linspace(2.95, 0.30 + 0.05 * i, 9)
            q = np.stack([s * np.sin(a) * rx, y + 0.055 * (np.cos(a) * -1) * 0.5 - 0.03 * np.sin(a), -np.cos(a) * rz + 0.012], 1)
            tube(b, 'os', q, (0.013, 0.0165, 0.0175, 0.015, 0.010), 7, tint=tints(rng, ivoire, 0.06), rng=rng, flat=0.7, up=np.stack([np.sin(a) * s, 0 * a, -np.cos(a)], 1))
        liure(b, (0, y - 0.028, 0.056), Y, 0.044, 0.044, 1, 0.009, corde)
    flotteur(b, (0.0, 1.195, 0.0), 0.088, rng, fil=0.07)
    tortue = Bag()
    carapace(tortue, (0, 0, 0), DEVANT, 0.150, rng, Y, (0.50, 0.41, 0.27), bord=corde, tour=18)
    b.merge(tortue, (0, 1.205, -0.146))
    d = lambda u, v: np.stack([(np.asarray(u) - 0.5) * 0.30, 1.205 + (0.5 - np.asarray(v)) * 0.30, -0.146 - 0.30 * 0.150 * np.clip(1 - ((np.asarray(u) - 0.5) / 0.46) ** 2 - ((np.asarray(v) - 0.5) / 0.5) ** 2, 0, 1) ** 0.72], -1)
    for r0, r1, c in ((0.092, 0.116, (0.84, 0.82, 0.75)), (0.046, 0.068, (0.84, 0.82, 0.75)), (0.0, 0.022, (0.70, 0.17, 0.12))):          # des ronds de peinture, passés à la main
        rond_peint(b, d, 0.5, 0.5, r0, r1, 'lisse', c, -1, 30, 0.0098, 0.035, rng, nr=2)
    for s in (-1, 1):                                                                        # elle pend à l'épaule par deux bouts de corde
        cord(b, spline([(s * 0.085, 1.325, -0.150), (s * 0.105, 1.390, -0.090), (s * 0.110, 1.425, 0.010), (s * 0.095, 1.350, 0.075)], 9), 0.010, 5, corde)
        cord(b, spline([(s * 0.110, 1.110, -0.150), (s * 0.185, 1.090, -0.060), (s * 0.170, 1.080, 0.040), (s * 0.030, 1.090, 0.095)], 9), 0.010, 5, corde)
    # un filet jeté sur l'épaule, ses petits flotteurs, des algues
    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 8), indexing='ij')
    a = -2.55 + 1.75 * u
    y = 1.435 - 0.42 * v - 0.05 * np.sin(np.pi * u)
    r = np.interp(1.45 - y, (0, 0.06, 0.20, 0.45), (0.11, 0.215, 0.215, 0.225))
    P = np.stack([np.sin(a) * r, y, -np.cos(a) * r * 0.80], -1)
    filet_jete(b, P, (0.42, 0.52, 0.48), corde, (), rng, (False, True, True, True), 0.006)
    for i in (1, 3, 5, 7):
        boule(b, 'chene', P[i, -1], 0.021, tints(rng, (0.80, 0.50, 0.32), 0.1), 8, 5)
    etoile(b, (0.150, 1.375, -0.075), 0.050, 20, unit((0.5, 0.35, -1)), (0.50, 0.39, 0.32))
    for i in range(9):
        q = rng.uniform(-1, 1)
        ruban(b, (q * 0.20, 1.392 - 0.02 * abs(q), 0.030 * rng.choice((-1, 1))), rng.uniform(0.16, 0.34), 0.026, rng, algues[i % 3], (q * 0.15, -1, 0.05), 0.025)
    # le bassin : une vertèbre de baleine, une ceinture de cordage, une jupe d'algues et de cordes
    h = e.partie('bassin')
    tournage(h, 'os', [(0.0, 0.770), (0.110, 0.772), (0.122, 0.790), (0.098, 0.830), (0.094, 0.872), (0.118, 0.912), (0.108, 0.932), (0.0, 0.934)], (0, 0, 0.005), Y, 18, ivoire)
    for s in (-1, 1):
        tube(h, 'os', spline([(s * 0.080, 0.865, 0.010), (s * 0.135, 0.872, 0.015), (s * 0.178, 0.886, 0.025)], 6), (0.040, 0.028, 0.034, 0.024), 8, tint=ivoire, flat=0.45, up=np.broadcast_to(Z, (6, 3)))
    q = np.linspace(0, 2 * np.pi, 25)
    for i, r in enumerate((0.150, 0.158, 0.154)):
        cord(h, np.stack([np.sin(q) * r, 0.915 - 0.024 * i + 0.006 * np.sin(2 * q + i), -np.cos(q) * r * 0.84], 1), 0.015, 5, 0.66)
    for i in range(26):
        a = 2 * np.pi * i / 26 + rng.uniform(-0.08, 0.08)
        o = np.array((np.sin(a) * 0.158, 0.885, -np.cos(a) * 0.134))
        if i % 4 == 1:
            z = o + (np.sin(a) * 0.03, -rng.uniform(0.17, 0.25), -np.cos(a) * 0.03)
            cord(h, spline([o, (o + z) / 2 + rng.normal(0, 0.008, 3), z], 5), 0.0085, 4, corde)
            if i % 8 == 1:
                flotteur(h, z - Y * 0.024, 0.026, rng, fil=0.09)
            else:
                coquille(h, z - Y * 0.014, unit((np.sin(a), 0.1, -np.cos(a))), 0.034, Y, tints(rng, (0.86, 0.74, 0.62), 0.1))
        else:
            ruban(h, o, rng.uniform(0.18, 0.29), 0.040, rng, algues[i % 3], (np.sin(a) * 0.22, -1, -np.cos(a) * 0.22), 0.020)
    # la tête : une bouée de bois peinte, des yeux de coquillage, un sourire de dents, une chevelure d'algues
    t = e.partie('tete')
    tournage(t, 'bois', [(0.036, 1.462), (0.034, 1.520), (0.0, 1.522)], (0, 0, 0.002), Y, 10, bois_)
    liure(t, (0, 1.496, 0.002), Y, 0.040, 0.040, 3, 0.010, corde)
    prof = np.array([(0.034, 1.512), (0.072, 1.530), (0.098, 1.566), (0.108, 1.608), (0.108, 1.648), (0.098, 1.692), (0.076, 1.732), (0.050, 1.760), (0.030, 1.776), (0.0, 1.780)])
    for part, mt, c in ((slice(0, 4), 'blanc', (0.80, 0.78, 0.72)), (slice(3, 6), 'rouge', (0.74, 0.62, 0.58)), (slice(5, None), 'blanc', (0.80, 0.78, 0.72))):
        tournage(t, mt, prof[part], (0, 0, 0), Y, 22, c)
    rayon = PchipInterpolator(prof[:-1, 1], prof[:-1, 0])
    au = lambda a, y, d=0.0: np.array((np.sin(a) * (rayon(y) + d), y, -np.cos(a) * (rayon(y) + d)))
    for s in (-1, 1):
        n = unit(au(s * 0.44, 1.640) * (1, 0, 1) + (0, 0.02, 0))
        o = au(s * 0.44, 1.640)
        tournage(t, 'os', [(0.031, -0.004), (0.029, 0.006), (0.019, 0.013), (0.013, 0.010), (0, 0.009)], o, n, 12, (0.82, 0.78, 0.70))                 # deux patelles vides
        boule(t, 'verre' if s > 0 else 'lisse', o + n * 0.012, 0.0125, (0.30, 0.62, 0.55) if s > 0 else (0.05, 0.06, 0.06), 8, 5, 0.7, n)
        a = np.linspace(0.12, 0.78, 6) * s
        tube(t, 'bois', [au(q, 1.683 + 0.010 * np.cos(i), 0.004) for i, q in enumerate(a)], (0.006, 0.011, 0.009, 0.004), 6, tint=(0.56, 0.52, 0.48))
    a = np.linspace(-0.74, 0.74, 15)
    y_ = 1.572 + 0.030 * (a / 0.74) ** 2
    haut_, bas_ = np.array([au(q, y + 0.015, 0.0018) for q, y in zip(a, y_)]), np.array([au(q, y - 0.015, 0.0018) for q, y in zip(a, y_)])
    P = np.stack([haut_, bas_], 1)
    n = unit(P * (1, 0, 1))
    w = np.cross(P[1, 1] - P[1, 0], P[2, 0] - P[1, 0])
    grid(t, 'lisse', P, P[..., :2], np.broadcast_to(np.array((0.07, 0.05, 0.05)), P.shape), n, np.dot(w, n[1, 0]) < 0)
    for i, q in enumerate(np.linspace(-0.66, 0.66, 9)):
        y = 1.572 + 0.030 * (q / 0.74) ** 2
        for sg in (1, -1):
            if (i, sg) in ((3, -1), (6, 1)):
                continue
            q_ = q + (0.04 if sg < 0 else 0)
            tube(t, 'os', [au(q_, y + sg * 0.016, 0.002), au(q_, y + sg * 0.004, 0.006), au(q_, y - sg * 0.002, 0.004)], (0.0085, 0.0072, 0.003), 5, tint=tints(rng, (0.86, 0.82, 0.72), 0.08))
    bois_flotte(t, [au(0, 1.632, -0.008), au(0, 1.622, 0.018), au(0.05, 1.612, 0.046)], (0.013, 0.012, 0.008), rng, noeuds=0, cotes=7)                # le nez : un bout de branche
    anneau(t, 'forge', (0, 1.795, 0), X, 0.020, 0.006, (0.50, 0.38, 0.30), 12, 5)
    liure(t, (0, 1.758, 0), Y, 0.054, 0.054, 2, 0.010, corde)
    for i in range(24):
        a = np.pi + (i / 23 - 0.5) * 2 * 2.30
        o = au(a, 1.752, 0.004)
        L_ = rng.uniform(0.16, 0.33)
        k = np.linspace(0, 1, 6)
        yy = 1.752 - k * L_
        rr = np.array([rayon(np.clip(q, 1.60, 1.76)) for q in yy]) + 0.010 + 0.014 * k + 0.004 * np.sin(9 * k + i)
        aa = a + 0.10 * np.sin(5 * k + i)
        axe = np.stack([np.sin(aa) * rr, yy, -np.cos(aa) * rr], 1)
        e_ = np.stack([np.cos(aa), 0 * aa, np.sin(aa)], 1)
        l_ = 0.017 * np.interp(k, (0, 0.2, 0.8, 1), (0.7, 1, 0.9, 0.3))
        P = np.stack([axe - e_ * l_[:, None], axe + e_ * l_[:, None]], 1)
        sheet(t, 'laine', P, np.broadcast_to(teinte(tints(rng, algues[i % 3], 0.1)) * (0.8 + 0.35 * k)[:, None, None], P.shape))
    etoile(t, au(-0.62, 1.735, 0.006), 0.040, 30, unit((-0.5, 0.6, -0.8)), (0.50, 0.39, 0.32))
    # les membres : bois flotté et os, liés de cordage ; une pince à la place de chaque main
    for s in (-1, 1):
        w = lambda q: np.asarray(q, float) * (s, 1, 1)
        a = e.membre('bras', s)
        bois_flotte(a, [w(EPAULE + (0, 0.030, 0)), w(EPAULE + (0.012, -0.10, 0.012)), w(EPAULE + (0.004, -0.19, 0.004)), w(COUDE)], (0.042, 0.038, 0.034, 0.036), rng)
        liure(a, w(COUDE + (0, 0.014, 0)), Y, 0.038, 0.038, 4, 0.009, corde)
        q = Bag()
        if s > 0:
            carapace(q, (0, 0, 0), unit((0.80, 0.50, -0.42)), 0.112, rng, Y, (0.50, 0.42, 0.31), (0.20, 0.17, 0.12), bord=corde, tour=14)      # deux carapaces pour épaulières
        else:
            carapace(q, (0, 0, 0), unit((-0.80, 0.50, -0.42)), 0.106, rng, Y, (0.41, 0.43, 0.33), (0.17, 0.18, 0.13), bord=corde, tour=14)
        a.merge(q, w(EPAULE + (0.032, 0.030, 0)))
        for i in range(4):
            ruban(a, w(EPAULE + (0.055, -0.03, -0.05 + 0.033 * i)), rng.uniform(0.10, 0.19), 0.024, rng, algues[i % 3], (s * 0.12, -1, 0))
        v = e.membre('avant_bras', s)
        os_ = np.array([(0.0, 0.0), (0.026, 0.004), (0.033, 0.020), (0.024, 0.045), (0.017, 0.09), (0.016, 0.13), (0.020, 0.17), (0.028, 0.196), (0.022, 0.212), (0, 0.216)])
        o, z = w(COUDE + (0, 0.018, 0)), w(MAIN + (0, 0.040, 0.004))
        tournage(v, 'os', os_ * (1, np.linalg.norm(z - o) / 0.216), o, z - o, 10, tints(rng, ivoire, 0.05))
        bois_flotte(v, [o + (s * 0.020, -0.015, 0.016), (o + z) / 2 + (s * 0.024, 0, 0.018), z + (s * 0.012, 0.02, 0.014)], (0.018, 0.020, 0.015), rng, noeuds=0, cotes=7)
        for k in (0.24, 0.52, 0.80):
            liure(v, o + (z - o) * k + (s * 0.010, 0, 0.008), Y, 0.036, 0.031, 2, 0.0075, corde)
        m = e.membre('poing', s)                                                               # la pince se referme sur le manche
        pince(m, w(MAIN + (0.012, 0.048, 0.012)), w((-0.16, -1, -0.10)), (0, 0.0, 1), 0.105, rng, ouvert=0.75)
        pince(m, w(MAIN + (0.018, 0.034, -0.026)), w((-0.35, -1, -0.10)), (0, 0.0, 1), 0.072, rng, (0.50, 0.33, 0.25), ouvert=0.6)
        liure(m, w(MAIN + (0.003, 0.050, 0.004)), Y, 0.030, 0.030, 3, 0.008, corde)
        c = e.membre('cuisse', s)
        bois_flotte(c, [w(HANCHE + (0, 0.030, 0)), w(HANCHE + (0.012, -0.14, -0.012)), w(HANCHE + (-0.002, -0.28, 0.006)), w(GENOU)], (0.054, 0.052, 0.044, 0.044), rng, cotes=10)
        bois_flotte(c, [w(HANCHE + (0.045, -0.02, 0.020)), w(HANCHE + (0.050, -0.19, 0.024)), w(GENOU + (0.034, 0.06, 0.010))], (0.022, 0.026, 0.018), rng, noeuds=0, cotes=7)
        for y in (-0.10, -0.24, -0.36):
            liure(c, w(HANCHE + (0.014, y, 0.004)), Y, 0.068 - 0.03 * (-y), 0.062 - 0.03 * (-y), 3, 0.010, corde)
        j = e.membre('tibia', s)
        o, z = w(GENOU + (0, 0.022, 0)), w(CHEVILLE + (0, 0.005, 0))
        tournage(j, 'os', np.array([(0.0, 0.0), (0.036, 0.004), (0.046, 0.026), (0.034, 0.058), (0.025, 0.12), (0.022, 0.19), (0.024, 0.26), (0.034, 0.315), (0.030, 0.338), (0, 0.342)]) * (1, np.linalg.norm(z - o) / 0.342), o, z - o, 11, tints(rng, ivoire, 0.05))
        bois_flotte(j, [o + (s * 0.034, -0.04, 0.012), (o + z) / 2 + (s * 0.034, 0, 0.018), z + (s * 0.022, 0.03, 0.012)], (0.020, 0.023, 0.017), rng, noeuds=0, cotes=7)
        for k in (0.30, 0.55, 0.80):
            liure(j, o + (z - o) * k + (s * 0.014, 0, 0.006), Y, 0.044, 0.036, 2, 0.0085, corde)
        tournage(j, 'os', [(0.040, -0.004), (0.036, 0.010), (0.020, 0.022), (0, 0.026)], w(GENOU + (0, 0.004, -0.036)), DEVANT, 11, (0.70, 0.58, 0.46))        # une patelle pour rotule
        d = e.membre('pied', s)                                                                # le pied : une planche d'épave et trois orteils de branche
        poutre(d, 'bois', w((0.115, 0.030, 0.070)), w((0.115, 0.024, -0.085)), 0.090, 0.040, Y, tints(rng, bois_, 0.06), 0.010, rng, 0.8, n=2)
        for x, l_ in ((-0.030, 0.150), (0.0, 0.168), (0.031, 0.146)):
            tube(d, 'bois', spline([w((0.115 + x, 0.042, -0.040)), w((0.115 + x * 1.15, 0.040, -0.100)), w((0.115 + x * 1.35, 0.012, -l_))], 6), (0.018, 0.017, 0.007), 7, tint=tints(rng, bois_, 0.08), rng=rng)
        tube(d, 'bois', [w(CHEVILLE + (0, 0.018, 0)), w((0.115, 0.040, 0.0))], (0.032, 0.038), 9, tint=bois_)
        liure(d, w((0.115, 0.068, 0.0)), Y, 0.036, 0.036, 3, 0.009, corde)
        balanes(d, [w((0.150, 0.050, 0.045)), w((0.085, 0.050, 0.052)), w((0.140, 0.050, 0.020))], [Y, Y, Y], rng, 0.010)


CHOIX = {'numero': 140, 'element': "Le mannequin d'entraînement", 'sorte': Mannequin, 'choix': {
    1: {'titre': "L'homme de paille", 'texte': "sacs bourrés et ficelés sur des pieux, pot de fer cabossé, boutons pour les yeux, cible peinte, vieilles flèches", 'fait': homme_de_paille},
    2: {'titre': 'Le maître de bois', 'texte': "chêne tourné, rotules de laiton, gambison matelassé, casque à plumet, cible de bois sanglée", 'fait': maitre_de_bois},
    3: {'titre': 'Le naufragé', 'texte': "bois flotté et côtes de baleine, tête de bouée, chevelure d'algues, pinces de crabe, cœur de verre, cible sur une carapace", 'fait': naufrage},
}}

PIECES = ['torse', 'bassin', 'tete', 'poing', 'poing_g'] + [m + c for m in ('bras', 'avant_bras', 'cuisse', 'tibia', 'pied') for c in ('_d', '_g')]


def seul(cap, arme='', geste='', temps=0.0, **k):
    """Le mannequin sur les os du jeu, sur l'ardoise."""
    plus = {'corps': '{modele}', **({'geste': geste, 'temps': temps} if geste else {})}
    return dict(dict(cap=cap, plongee=5, look=(0, 0.93, 0), half=1.05, sans=PIECES, gens=[['joueur', 0, 0, 0, 2, arme, 0, plus]]), **k)


def partie(scene, cap, half, look, lui, moi, **k):
    """Une leçon : le mannequin (corps proposé, ou celui d'aujourd'hui) devant un joueur. lui, moi : (arme, geste, secondes, plus)."""
    un = lambda x, z, q, no, d, c: ['joueur', x, z, q, no, d[0], 0, {**c, **({'geste': d[1], 'temps': d[2]} if d[1] else {}), **d[3]}]
    corps = {} if k.pop('actuel', False) else {'corps': '{modele}'}
    return dict(dict(scene=scene, cap=cap, plongee=6, look=look, half=half, sans=PIECES, gens=[un(0, 0, 0, 2, lui, corps), un(0.10, 1.45, 180, 4, moi, {})]), **k)


COUP, GARDE = ('sword', 'attaque', 0.48, {}), ('sword', '', 0, {'shield': 1, 'blocking': True})
FIXE, FRAPPE = ('', '', 0, {}), ('axe', 'attaque', 0.30, {})
VUES = {'jeu': dict(decor='joueur_jeu:2', cap=20, plongee=5, look=(0, 0.93, 0), half=1.05),
        'aujourdhui': (560, [dict(decor='joueur_jeu:2', cap=20, plongee=5, look=(0, 0.93, 0), half=1.05, large=0.6), partie(2, 62, 1.12, (0.05, 0.98, 0.62), FIXE, COUP, actuel=True, large=1.2), partie(2, 118, 1.12, (0.05, 1.0, 0.62), FRAPPE, GARDE, actuel=True, large=1.2)]),
        'rangs': [(900, [seul(22, large=0.62), seul(200, large=0.62), partie(2, 62, 1.12, (0.05, 0.98, 0.62), FIXE, COUP, large=1.25)]),
                  (640, [seul(26, look=(0, 1.44, 0), half=0.45, large=1.0), seul(215, 'axe', 'attaque', 0.25, look=(0, 1.05, 0), half=1.22, large=0.8), partie(2, 118, 1.12, (0.05, 1.0, 0.62), FRAPPE, GARDE, large=1.35)])]}
CHOIX['choix'][3]['vues'] = json.loads(json.dumps({'rangs': VUES['rangs']}).replace('"scene": 2', '"scene": 3'))


if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
