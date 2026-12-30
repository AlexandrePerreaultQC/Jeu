"""La coque échouée (115) : ses deux flancs bordés planche à planche d'après les blocs du jeu (home_catalog.gd, « wreck »), ses membrures, son pont
avant, son plancher, ses mâts et ses voiles crevées. Repère du jeu : la poupe éventrée (l'entrée) vers +z, la proue vers -z, tribord vers +x."""
import os
import sys

from abandon import *  # noqa: F401,F403
from abandon import Ch  # noqa: F401

_chemins = list(sys.path)
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../bateaux'))
from coques import balanes, frise_libre, glene, poser_figure, poulie, rouleau_pendu, semis  # noqa: E402,F401
sys.path[:] = _chemins                                                                      # les outils des bateaux portent les mêmes noms que ceux d'ici

E = 0.35                                                                                    # l'épaisseur des flancs, dans le jeu
LIGNE = ((3.35, 6.50), (3.36, 4.0), (3.37, 1.0), (3.35, -1.3), (3.22, -2.85), (2.70, -4.15), (1.86, -5.42), (1.00, -6.55), (0.27, -7.40))   # le bord de tribord, vu de haut
RESTES = {1: ((6.5, 1.5), (4.5, 2.3), (-3.0, 2.5)), -1: ((6.5, 2.3), (-3.0, 2.5))}           # à partir de z, la hauteur qui reste
BRECHE = (0.2, 1.8)                                                                         # le passage crevé dans le flanc de tribord
COTES = {1: ((-1.35, 3.0), (1.95, 3.3)), -1: ((-1.35, 3.2), (1.95, 3.1), (4.55, 2.9))}       # les membrures qui dépassent : (z, haut)
MAT = np.array((1.2, 0.0, -2.0))


def nappe(b, mat, P, uv, c, N):
    """Une nappe tournée vers N."""
    i, j = P.shape[0] // 2, P.shape[1] // 2
    i, j = min(i, P.shape[0] - 2), min(j, P.shape[1] - 2)
    f = np.dot(np.cross(P[i, j + 1] - P[i, j], P[i + 1, j] - P[i, j]), N[i, j]) < 0
    return grid(b, mat, P, uv, np.clip(np.broadcast_to(c, P.shape), 0, 1), np.broadcast_to(N, P.shape), f)


class Flanc:
    """Un flanc. s : la distance depuis la poupe, le long du bord ; y : la hauteur ; n : vers la mer (0 : dehors du bois). cote : 1 tribord, -1 bâbord."""

    def __init__(self, cote, rentre=0.15, evase=0.38, restes=None, breche=None):
        q = np.array(LIGNE)
        P = Ch.spline(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1), 400)
        self.c, self.P, self.S = cote, P, lengths(P)
        t = unit(np.gradient(P, axis=0))
        self.N = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1)
        self.long, self.rentre, self.evase = float(self.S[-1]), rentre, evase
        self.restes = restes or RESTES[cote]
        self.breche = tuple(sorted(self.de(z) for z in breche)) if breche else None

    def de(self, z):
        """L'abscisse du point du bord qui est à cette profondeur z."""
        return float(np.interp(-z, -self.P[:, 2], self.S))

    def avant(self, s):
        """0 au milieu, 1 à l'étrave."""
        k = np.clip((np.asarray(s, float) - self.de(-1.6)) / (self.long - self.de(-1.6)), 0, 1)
        return k * k * (3 - 2 * k)

    def at(self, s, y, n=0.0):
        s, y, n = np.broadcast_arrays(*(np.asarray(q, float) for q in (s, y, n)))
        P = np.stack([np.interp(s, self.S, self.P[:, j]) for j in range(3)], -1)
        N = unit(np.stack([np.interp(s, self.S, self.N[:, j]) for j in range(3)], -1))
        av = self.avant(s)
        r = (self.rentre + self.evase * av) * np.clip(1 - y / (1.7 + 0.9 * av), 0, 1) ** 1.7 - 0.10 * av * np.clip(y - 2.0, 0, 2)
        out = P + N * (n - r)[..., None]
        out[..., 0] = np.maximum(out[..., 0], 0.05)
        out[..., 1] = y
        return out * (self.c, 1, 1)

    def n(self, s):
        """Où regarde le bordé, vers la mer."""
        N = np.stack([np.interp(np.asarray(s, float), self.S, self.N[:, j]) for j in range(3)], -1) * (self.c, 1, 1)
        return unit(N - UP * 0.16)

    def reste(self, s):
        """La hauteur de coque qui reste, d'après les blocs du jeu ; elle remonte juste à l'étrave."""
        z = np.interp(np.asarray(s, float), self.S, self.P[:, 2])
        h = np.full(np.shape(z), self.restes[0][1], float)
        for z0, q in self.restes[1:]:
            h = np.where(z <= z0, q, h)
        return h + 0.95 * np.clip((np.asarray(s, float) - self.long + 0.95) / 0.95, 0, 1) ** 1.5

    def virure(self, r, h, s):
        """La hauteur du bas de la virure r, larges de h au milieu : elles montent vers la proue."""
        return r * h * (1 + 0.17 * self.avant(s) ** 1.4)


def bordee(b, mat, F, a, z, bas, haut, n0, n1, e, tint, rng, casse=(None, None), pas=0.42, salir=None):
    """Une planche de bordé, de l'abscisse a à z. bas, haut : ses rives, fonctions de s ; n0, n1 : de combien elle s'écarte en bas et en haut ; casse : à chaque
    bout, ses échardes (décalages le long de la planche, de bas en haut) ou None ; salir(s, y) : un facteur de teinte."""
    nv = 6 if casse[0] is not None or casse[1] is not None else 2
    v, u = np.linspace(0, 1, nv), np.linspace(0, 1, max(2, int((z - a) / pas) + 2))
    da, dz = (np.interp(v, np.linspace(0, 1, len(q)), q) if q is not None else 0 * v for q in casse)
    S = (a + da) + ((z + dz) - (a + da)) * u[:, None]
    Y0, Y1 = bas(S), haut(S)
    Yy = Y0 + (Y1 - Y0) * v
    n = np.broadcast_to(n0 + (n1 - n0) * v, S.shape)
    P, Q, N = F.at(S, Yy, n), F.at(S, Yy, n - e), F.n(S)
    o, k = rng.random(2), np.asarray(TILE[mat])
    uv = np.stack([S / k[0] + o[0], Yy / k[1] + o[1]], -1)
    c = np.asarray(tint, float) * np.ones(S.shape + (3,))
    if salir is not None:
        c = c * salir(S, Yy)
    c = c * (1 - 0.16 * np.abs(2 * v - 1) ** 5)[None, :, None]
    nappe(b, mat, P, uv, c, N)
    nappe(b, mat, Q, uv + 0.31, c * 0.86, -N)
    for j, d in ((0, -1), (-1, 1)):                                                         # ses deux rives
        nappe(b, mat, np.stack([P[:, j], Q[:, j]], 1), np.stack([uv[:, j], uv[:, j] + (0, 0.05)], 1), np.stack([c[:, j]] * 2, 1) * (0.55 if d < 0 else 1.05), np.broadcast_to(unit(UP * d + N[:, :1] * 0.5), (len(u), 2, 3)))
    for i, d, q in ((0, -1, casse[0]), (-1, 1, casse[1])):                                    # ses deux bouts, clairs s'ils sont cassés
        t = unit(P[i, 0] - P[i + (1 if d < 0 else -1), 0])
        nappe(b, mat, np.stack([P[i], Q[i]], 0), np.stack([uv[i], uv[i] + (0.05, 0)], 0), np.stack([c[i]] * 2, 0) * (1.30 if q is not None else 0.7), np.broadcast_to(unit(t + UP * 0.2), (2, nv, 3)))
    return b


def echardes(rng, fort, n=6):
    """Les dents d'une planche rompue."""
    q = rng.uniform(-1, 1, n) * fort
    q[rng.integers(n)] += fort * rng.uniform(0.6, 1.4) * rng.choice((-1, 1))
    return q


def border(b, F, rng, choix, h=0.27, epais=0.050, clin=0.026, long=(1.7, 3.2), bruit=0.10, salir=None, clous=None, manque=0.03, rangs=None, depuis=0, fin=None):
    """Tout le bordé d'un flanc, à clins (ou à franc-bord : clin = 0). choix(r, s, rng) : (matière, teinte) de chaque planche ; clous : (matière, teinte, rayon,
    écart) le long des recouvrements ; manque : la part des planches arrachées, au-dessus de la deuxième. Rend, par virure, les morceaux posés (a, z)."""
    S = np.arange(0.02, F.long, 0.04)
    poses = []
    for r in range(depuis, rangs or int(math.ceil(3.6 / h))):
        ym = F.virure(r + 0.5, h, S)
        q = bruit * (np.sin(2.3 * S + 1.7 * r + rng.uniform(0, 6)) + 0.7 * np.sin(5.1 * S + 2.1 * r)) * 0.6
        ok = ym < F.reste(S) + q
        if F.breche:
            ok &= (S < F.breche[0]) | (S > F.breche[1])
        i = np.flatnonzero(np.diff(np.concatenate([[False], ok, [False]]).astype(int)))
        lot = []
        for a, z in zip(S[i[::2]], S[np.minimum(i[1::2], len(S) - 1)]):
            if z - a < 0.30:
                continue
            cut = [a]
            while cut[-1] < z:
                q = cut[-1] + rng.uniform(*long) * (0.55 if len(cut) == 1 and r % 2 else 1)
                cut.append(z if q > z - 0.7 else q)
            for k, (p0, p1) in enumerate(zip(cut[:-1], cut[1:])):
                if r > 1 and rng.random() < manque and len(cut) > 2:
                    continue
                passage = [F.breche and min(abs(p - w) for w in F.breche) < 0.06 for p in (p0, p1)]
                casse = [None, None]
                if k == 0:                                                                  # la poupe, une marche, ou le bord de la brèche
                    casse[0] = echardes(rng, 0.06 if passage[0] else 0.13)
                if k == len(cut) - 2 and p1 < F.long - 0.1:
                    casse[1] = echardes(rng, 0.06 if passage[1] else 0.13)
                mat, tint = choix(r, (p0 + p1) / 2, rng)
                bordee(b, mat, F, p0 + (0 if casse[0] is not None else 0.004), p1 - (0 if casse[1] is not None else 0.004), lambda s, r=r: F.virure(r, h, s) + 0.003, lambda s, r=r: F.virure(r + 1, h, s) + (0.045 if clin else -0.003),
                       clin + rng.uniform(-0.004, 0.006), -clin * 0.4, epais, tint, rng, casse, salir=salir)
                lot.append((p0, p1))
                if clous and r >= 1:
                    s = np.arange(p0 + 0.08, p1 - 0.05, clous[3])
                    semis(b, clous[0], F.at(s, F.virure(r, h, s) + 0.030, clin + 0.004), F.n(s), clous[2], clous[1])
        poses.append(lot)
    return poses


def membrures(b, F, rng, mat, tint, pas=0.80, large=0.13, haut=0.17, plus=(-0.15, 0.30), sauf=()):
    """Les côtes de bois, derrière le bordé ; celles du jeu (COTES) dépassent. plus : de combien les autres montent au-dessus de ce qui reste."""
    fait = [(F.de(z), h, 0.24) for z, h in COTES[F.c]]
    for s in np.arange(0.22, F.long - 0.5, pas):
        if min(abs(s - q[0]) for q in fait) < pas * 0.55 or (F.breche and F.breche[0] - 0.12 < s < F.breche[1] + 0.12):
            continue
        fait.append((s, float(F.reste(s)) + rng.uniform(*plus), large))
    for s, h, w in fait:
        y = np.linspace(0.0, h, 7)
        P = F.at(s, y, -0.075 - haut / 2)
        poutre(b, mat, P, None, w, haut, -F.n(s) * (1, 0, 1), tints(rng, tint, 0.08), 0.014, rng, 0.8, bouts=1, scale=(1.0, 1.0, 0.86))
    return fait


def lisse_de(b, F, rng, mat, tint, y, a, z, large=0.10, haut=0.14, n=-0.02, pas=0.45, **k):
    """Une longue pièce le long du bord : préceinte, plat-bord. y : sa hauteur, fonction de s."""
    s = np.linspace(a, z, max(3, int((z - a) / pas) + 1))
    return poutre(b, mat, F.at(s, y(s), n), None, large, haut, UP, tints(rng, tint, 0.05), 0.016, rng, 0.8, **k)


def dedans_a(z, marge=0.0):
    """La demi-largeur libre à l'intérieur de la coque, à cette profondeur."""
    q = np.array(LIGNE)
    return np.interp(-np.asarray(z, float), -q[:, 1], q[:, 0]) - E - marge


def fond(b, rng, mat, tint, large=0.27, trous=lambda x, z: False, spread=0.10, y=0.045, epais=0.05):
    """Le plancher de la cale, planches en long, les trous laissant voir le sable."""
    for x in np.arange(-3.0 + large / 2, 3.0, large):
        z1 = 6.35 + rng.uniform(-0.75, 0.10)
        zs = np.arange(-6.6, 0.0, 0.05)
        ok = zs[dedans_a(zs, -0.12) > abs(x) + large / 2]
        z0 = float(ok.min()) if len(ok) else 0.0
        cut = [z1]
        while cut[-1] > z0:
            q = cut[-1] - rng.uniform(1.6, 3.4)
            cut.append(z0 if q < z0 + 0.8 else q)
        for a, z in zip(cut[:-1], cut[1:]):
            m = (a + z) / 2
            if trous(x, m):
                continue
            planche(b, mat, (x, y + rng.uniform(-0.008, 0.008), a - 0.006), (x, y + rng.uniform(-0.008, 0.008), z + 0.006), large - 0.012, epais, UP, tints(rng, tint, spread), 0.009, rng)
    for z in np.arange(-5.6, 6.0, 1.15):                                                    # les varangues, dans les trous
        q = float(dedans_a(z, 0.05))
        poutre(b, mat, (-q, -0.045, z), (q, -0.045, z), 0.16, 0.10, UP, tints(rng, np.asarray(tint) * 0.8, 0.06), 0.012, rng)


def pont_avant(b, rng, mat, tint, large=0.26, spread=0.09, barrot=None, jag=0.22):
    """Le gaillard d'avant : son dessus à 2.50 m, ses barrots dessous ; rend la rive arrière (z de chaque planche)."""
    for x in np.arange(-3.0 + large / 2, 3.0, large):
        zs = np.arange(-7.0, -2.6, 0.05)
        ok = zs[dedans_a(zs, -0.10) > abs(x) + large / 2]
        if not len(ok):
            continue
        planche(b, mat, (x, 2.50 + rng.uniform(-0.006, 0.006), -2.60 + rng.uniform(-jag, 0.06)), (x, 2.50, max(float(ok.min()), -6.15)), large - 0.010, 0.055, UP, tints(rng, tint, spread), 0.009, rng)
    for z in (-2.85, -3.75, -4.65, -5.55):
        q = float(dedans_a(z, -0.10))
        poutre(b, mat, (-q, 2.375, z), (q, 2.375, z), 0.16, 0.14, UP, tints(rng, barrot if barrot is not None else tint, 0.06), 0.014, rng, 0.7)


def tronc_casse(b, mat, pts, r0, r1, rng, tint, cotes=12, dents=9, long=0.55):
    """Un mât : rond, fuselé, rompu au bout en échardes."""
    p = Ch.spline(np.asarray(pts, float), 10)
    tube(b, mat, p, np.linspace(r0, r1, 6), cotes, tint=tint, rng=rng)
    d = unit(p[-1] - p[-2])
    u = unit(np.cross(d, UP if abs(d[1]) < 0.9 else X))
    w = np.cross(d, u)
    for i in range(dents):
        a = 2 * math.pi * i / dents + rng.uniform(-0.2, 0.2)
        q = (u * math.cos(a) + w * math.sin(a)) * r1 * rng.uniform(0.35, 0.80)
        tube(b, mat, [p[-1] + q - d * 0.05, p[-1] + q * 1.05 + d * long * rng.uniform(0.25, 1.0)], (r1 * 0.34, r1 * 0.05), 4, tint=np.clip(np.asarray(tint) * rng.uniform(1.15, 1.45), 0, 1), caps=False)
    return p


def voile_crevee(b, f, nu, nv, teinte_, trou, rng, mat='toile', ourlet=0.90):
    """Une voile en lambeaux : f(u, v) → les points, u le long de la vergue, v vers le bas ; teinte_(u, v) ; trou(u, v) : vrai où la toile est partie."""
    u, v = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    U, V_ = np.meshgrid(u, v, indexing='ij')
    P = f(U, V_)
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    C = np.array([[teinte_(p, q) for q in v] for p in u])
    k = np.asarray(TILE[mat])
    du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean() * nu / k[0]
    dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean() * nv / k[1]
    uv = np.stack([U * du, V_ * dv], -1)
    F = []
    for i in range(nu):
        for j in range(nv):
            coins = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            la = [c for c in coins if not trou(u[c[0]], v[c[1]])]                              # un coin parti : il reste un triangle, donc un bord en dents
            if len(la) == 4:
                F += [(la[0], la[1], la[2]), (la[0], la[2], la[3])]
            elif len(la) == 3:
                F.append(tuple(la))
    if not F:
        return P
    ix = np.array([[i * (nv + 1) + j for i, j in t] for t in F])
    a = P.reshape(-1, 3)[ix[0]]
    if np.dot(np.cross(a[1] - a[0], a[2] - a[0]), N.reshape(-1, 3)[ix[0, 0]]) < 0:
        ix = ix[:, ::-1]
    b.add(mat, P.reshape(-1, 3), ix, uv.reshape(-1, 2), np.clip(C, 0, 1).reshape(-1, 3), N.reshape(-1, 3))
    b.add(mat, P.reshape(-1, 3) - N.reshape(-1, 3) * 0.004, ix[:, ::-1], uv.reshape(-1, 2), np.clip(C * 0.90, 0, 1).reshape(-1, 3), -N.reshape(-1, 3))
    return P


def haubans(b, pieds, tete, rng, pas=0.38, fil=0.016, tint=0.80, manque=0.12):
    """Une échelle de haubans : ses cordes, des pieds à la tête, et ses enfléchures."""
    pieds = [np.asarray(p, float) for p in pieds]
    tete = np.asarray(tete, float)
    for p in pieds:
        cord(b, [p, (p + tete) / 2 - UP * 0.04, tete], fil, 5, tint)
    L_ = np.linalg.norm(pieds[0] - tete)
    for q in np.arange(0.55, L_ * 0.86, pas):
        for p0, p1 in zip(pieds[:-1], pieds[1:]):
            if rng.random() < manque:
                continue
            a, z = p0 + (tete - p0) * q / L_, p1 + (tete - p1) * q / L_
            cord(b, [a, (a + z) / 2 - UP * 0.035, z], fil * 0.62, 4, tint)


def mat_couche(b, rng, mat, tint, r=0.24, long=8.0, cercles=('forge', FER), cotes=11):
    """Le mât abattu à côté de l'épave (« fallen_mast » : 0.6 x 0.7 x 8 m), le long de z, rompu vers +z."""
    p = tronc_casse(b, mat, [(0, 0.30, -long / 2), (0, 0.27, 0), (0, 0.31, long / 2 - 0.45)], r * 0.80, r * 1.08, rng, tint, cotes)
    for z in (-3.5, -2.2, -0.6, 1.2, 2.9):
        y = float(np.interp(z, p[:, 2], p[:, 1]))
        k = r * (0.80 + 0.28 * (z + long / 2) / long)
        tournage(b, cercles[0], [(k * 0.9, -0.045), (k + 0.016, -0.045), (k + 0.022, 0.0), (k + 0.016, 0.045), (k * 0.9, 0.045)], (0, y, z), Z, cotes, cercles[1])
    return p


def tentacule(b, pts, r0, rng, dessus, dessous, mat='lisse', n=60, cotes=11, bout=0.10, ventouses=True, vers_=None, spread=0.05, plis=0.05, serre=1.25, taches=None):
    """Un bras géant, pétrifié : fuselé, ridé, deux rangs de ventouses du côté « vers_ » (une direction, ou une fonction du point) ; taches : la teinte
    des plaques pâles de son dos. Rend (points, rayons)."""
    p = Ch.spline(np.asarray(pts, float), n)
    s = lengths(p)
    t = s / s[-1]
    r = r0 * ((1 - t) ** 0.80 * (1 - bout) + bout)
    d = unit(np.gradient(p, axis=0))
    if vers_ is None:
        g = -np.gradient(d, axis=0)                                                         # à l'intérieur du pli
        g = np.stack([np.convolve(np.pad(-g[:, j], 8, 'edge'), np.ones(17) / 17, 'valid') for j in range(3)], 1)
    else:
        g = np.array([vers_(q) for q in p]) if callable(vers_) else np.broadcast_to(np.asarray(vers_, float), p.shape)
    w = unit(g - d * np.sum(g * d, 1)[:, None] + 1e-9)
    u = np.cross(d, w)
    a = np.linspace(0, 2 * np.pi, cotes + 1)
    ride = 1 + plis * np.sin(s * 2 * np.pi / (r0 * 0.62))[:, None] * (0.4 + 0.6 * np.clip(-np.cos(a), 0, 1))
    R = r[:, None] * ride * (1 - 0.16 * np.clip(np.cos(a), 0, 1) ** 2)                        # un peu plat sous les ventouses
    P = p[:, None] + (w[:, None] * np.cos(a)[None, :, None] + u[:, None] * np.sin(a)[None, :, None]) * R[..., None]
    N = np.broadcast_to(w[:, None] * np.cos(a)[None, :, None] + u[:, None] * np.sin(a)[None, :, None], P.shape)
    k = np.clip((np.cos(a) + 0.15) * 1.6, 0, 1)[None, :, None]
    dos = np.broadcast_to(np.asarray(dessus, float), P.shape)
    if taches is not None:
        f = rng.uniform(0, 6.28, 3)
        q = np.sin(s[:, None] * 5.1 / r0 * 0.4 + f[0] + 2.1 * np.sin(a + f[1])) + np.sin(s[:, None] * 13.0 / r0 * 0.4 - 1.7 * np.cos(2 * a + f[2]))
        dos = dos + (np.asarray(taches, float) - dos) * np.clip(q * 0.9 - 0.45, 0, 0.85)[..., None]
    c = dos * (1 - k) + np.asarray(dessous) * k
    c = c * (1 + 0.10 * np.sin(s * 9.0 + 2 * np.sin(s * 3.1)))[:, None, None] * (1 - 0.12 * (ride[..., None] < 1))
    nappe(b, mat, P, np.stack(np.broadcast_arrays(s[:, None] / 0.9, a[None] / (2 * np.pi) * max(1, round(r0 * 6))), -1), c, N)
    if ventouses:
        q = r0 * 0.35
        while q < s[-1] * 0.94:
            i = int(np.searchsorted(s, q))
            i = min(i, len(s) - 1)
            e = r[i] * 0.42
            for sg in (-1, 1):
                o = unit(w[i] * 0.90 + u[i] * sg * 0.52)
                at = p[i] + o * r[i] * 0.88 + d[i] * sg * e * 0.45
                tournage(b, 'lisse', [(e * 0.62, -0.10 * e), (e * 0.92, 0.12 * e), (e, 0.36 * e), (e * 0.80, 0.52 * e), (e * 0.52, 0.34 * e), (0.0, 0.10 * e)], at, o, 9, tints(rng, np.asarray(dessous) * 1.10, spread))
            q += e * 2 * serre
    return p, r


def bouclier(b, at, normale, r, rng, motif, tons, roulis=0.0, umbo=('acier', (0.62, 0.63, 0.66)), bord=(0.40, 0.35, 0.33)):
    """Un bouclier rond de planches peintes, ses joints et ses éraflures. motif : 'rayons' (huit pointes tournantes), 'parti', 'quartiers', 'cible' ou 'uni'."""
    m = face(normale, UP) @ turn(0, 0, roulis)
    o, s = Bag(), r / 0.42
    bombe = lambda q: 0.050 * s * (1 - (q / r) ** 2)
    pose_ = lambda x, y, k=0.0: np.stack([x, y, bombe(np.hypot(x, y)) + k], -1)
    secteurs, torsion = {'rayons': (8, 1.0), 'parti': (2, 1.6), 'quartiers': (4, 0.0), 'cible': (1, 0.0), 'uni': (1, 0.0)}[motif]
    R = np.array((0.20, 0.42, 0.70, 0.97)) * r
    anneaux = ((0, 2), (1, 3), (2, 4)) if motif == 'cible' else ((0, 4),)
    for k in range(secteurs):
        for i, (r0, r1) in enumerate(anneaux):
            Q, A = np.meshgrid(R[r0:r1], np.linspace(k, k + 1, 24 // secteurs + 1) * 2 * np.pi / secteurs, indexing='ij')
            A = A + torsion * Q / r
            P = pose_(np.cos(A) * Q, np.sin(A) * Q)
            nappe(o, 'blanc', P, P[..., (1, 0)] / np.asarray(TILE['blanc']), tints(rng, tons[(k + i) % len(tons)], 0.03), np.broadcast_to(Z, P.shape))
    for x in np.arange(-2.5, 3) * 0.135 * s:                                                # les joints des planches
        y = np.linspace(-1, 1, 7) * math.sqrt((0.965 * r) ** 2 - x * x)
        P = np.stack([pose_(np.full(7, x + q * 0.0030 * s), y, 0.0018) for q in (-1, 1)], 0)
        nappe(o, 'chene', P, P[..., :2], (0.22, 0.19, 0.17), np.broadcast_to(Z, P.shape))
    for _ in range(5):                                                                      # le bois à nu où une lame a mordu
        t, q, u = rng.uniform(0, 6.28), rng.uniform(0.35, 0.80) * r, rng.uniform(0, 3.14)
        c, d, w = np.array((math.cos(t), math.sin(t))) * q, np.array((math.cos(u), math.sin(u))) * rng.uniform(0.025, 0.060) * s, np.array((-math.sin(u), math.cos(u))) * 0.0045 * s
        P = np.stack([np.stack([pose_(*(c + d * v + w * h * (1 - abs(v))), 0.0030) for v in (-1, 0, 1)]) for h in (-1, 1)])
        nappe(o, 'bois', P, P[..., :2] / 0.6, (1.0, 0.90, 0.76), np.broadcast_to(Z, P.shape))
    a = np.linspace(0, 2 * np.pi, 25)
    q = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1)
    tube(o, 'cuir', q, 0.026 * s, 6, tint=bord, caps=False)
    v = np.vstack([[(0, 0, -0.02)], q * 0.98 - Z * 0.02])
    o.add('chene', v, [(0, i + 1, i) for i in range(1, 25)], v[:, :2] / 0.6, (0.50, 0.46, 0.44), np.broadcast_to(-Z, v.shape))
    tournage(o, umbo[0], [(0.115, 0.0), (0.110, 0.012), (0.076, 0.016), (0.066, 0.050), (0.036, 0.078), (0.0, 0.086)], (0, 0, float(bombe(0.1 * r))), Z, 14, umbo[1])
    t = a[:-1:3]
    semis(o, umbo[0], np.stack([np.cos(t) * 0.093, np.sin(t) * 0.093, 0 * t + bombe(0.09) + 0.010], 1), np.broadcast_to(Z, (len(t), 3)), 0.010, umbo[1])
    return b.merge(o, at, matrix=m)
