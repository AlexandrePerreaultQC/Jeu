"""Le menuisier (80 et suivants) : planches, ferrures et leurs bois. Chaque planche a son numéro : ses veines et sa teinte à elle.
Le long d'une planche, S = numéro x 8 + 1 + longueur, V = tour (m) ; ses bouts sont une matière à part, « <matière>_bout »,
S = numéro x 8 + 1 + x, V = y. Un bois se peint avec fil() (dans le sens de la planche) et bout() (les cernes)."""
import copy

from butin import *  # noqa: F401,F403

PAS = 8.0
_NO = [0]


def numero():
    _NO[0] += 1
    return _NO[0] * PAS + 1.0


def planche(bag, mat, a, b, large, epais, dessus, biseau=0.004, n=2, ventre=0.0, seed=0, bouts=True):
    """Une planche de a à b. large, epais : ses demi-cotes ; dessus : le côté où l'on voit son plat ; ventre : de combien son milieu
    bombe vers le dessus (m). Les bouts vont dans « <mat>_bout » (à passer dans sheets)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = L.unit(b - a)
    d = np.asarray(dessus, float)
    d = L.unit(d - t * (d @ t))
    s = np.cross(d, t)
    k, no = biseau, numero()
    prof = np.array([(-large + k, epais), (large - k, epais), (large, epais - k), (large, -epais + k), (large - k, -epais), (-large + k, -epais), (-large, -epais + k), (-large, epais - k)])
    q = np.linspace(0, 1, n)
    P_ = a + (b - a) * q[:, None] + d * (ventre * np.sin(q * math.pi))[:, None]
    G = P_[:, None] + s * prof[None, :, :1] + d * prof[None, :, 1:]
    tour = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(prof, -1, 0) - prof, axis=1))])
    bag.grid(mat, G, no + q * np.linalg.norm(b - a), tour, closed=True)
    if bouts:
        for i, way in ((0, 1), (-1, -1)):
            bag.add(mat + '_bout', G[i][::way], [tuple(range(8))], [(no + x, y) for x, y in prof[::way]])
    return P_


def _soi(t, recette, tourne=0.0):
    """La recette d'un bois, lue dans le repère de sa planche : le fil suit l'axe 2."""
    no = np.floor(t.S / PAS)
    q = copy.copy(t)
    q.P = np.stack([t.V + no * 0.731, no * 0.417, t.S - no * PAS + no * 0.93], 1).astype(F)
    return recette(q), no


def fil(recette, ton=0.14, seed=0, chaud=0.05):
    """Peint le long des planches : recette lit t.P, son fil suivant l'axe 2 (frene, sculpte, epicea, une fonction de t) ; ton : écart d'une
    planche à l'autre."""
    def peint_(t):
        (c, h), no = _soi(t, recette)
        k = np.stack([L.gnoise(np.stack([no * 1.37 + seed, no * 0.77 + j * 9.1, 0 * no], 1).astype(F), 5 + j) for j in range(2)], 1)
        c = c * (1 + ton * 2.2 * k[:, 0])[:, None]
        return c * (1 + chaud * k[:, 1:2] * np.array([2.0, 0.0, -2.0], F)), h
    return peint_


def bout(low, high, seed=0, cerne=150.0, dark=(30, 22, 16)):
    """Le bout d'une planche : des cernes autour d'un cœur, des fentes qui en partent."""
    def peint_(t):
        no = np.floor(t.S / PAS)
        x, y = t.S - no * PAS - 1.0, t.V
        cx = 0.09 * np.sin(no * 2.3 + seed)
        cy = -0.030 - 0.05 * np.abs(np.sin(no * 1.7 + seed))
        r, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        n = bruit(t, 26, 3, seed + 1)
        c = L.mix(low, high, np.clip(0.5 + 0.34 * np.sin(r * cerne * math.tau * 0.5 + 2.2 * n) + 0.35 * n, 0, 1))
        f = np.abs(np.sin(a * 5.0 + 1.4 * n + no))
        fente = L.step(0.10, 0.02, f) * L.step(-0.05, 0.30, bruit(t, 34, 2, seed + 2))
        c = L.mix(c, dark, fente * 0.8)
        c = c * (1 + 0.24 * L.gnoise(np.stack([no * 1.37 + seed, no * 0.77, 0 * no], 1).astype(F), 5))[:, None]
        return L.mix(c, np.minimum(c * 1.3 + 12, 255), t.E * 0.5) * (1 - 0.35 * t.D)[:, None], -0.0012 * fente
    return peint_


def volute(bag, mat, at, u, v, r, tours=1.6, sens=1, depart=0.0, large=0.008, epais=0.004, n=26):
    """Un fer plat qui s'enroule dans le plan (u, v) ; at : le centre ; rend le point de départ."""
    at, u, v = np.asarray(at, float), np.asarray(u, float), np.asarray(v, float)
    S_ = De.spiral(0, 0, r, tours, depart, sens, n)
    pts = at + S_[:, :1] * u + S_[:, 1:] * v
    J.section(bag, mat, pts, np.linspace(large * 0.75, large, n), np.full(n, epais), np.cross(u, v), 6, power=4)
    return pts


def penture(bag, mat, points, out, large, epais=0.006, n=0, clous=(), tete=0.0085):
    """Une ferrure plate clouée : points, sa ligne ; out : son endroit (un, ou par point) ; clous : ses parts (0 à 1)."""
    bande(bag, mat, points, out, large, epais, n)
    P_ = np.asarray(points, float)
    N_ = np.broadcast_to(np.asarray(out, float), P_.shape)
    s = L.arc_length(P_)
    for c in clous:
        q = c * s[-1]
        p, m = np.array([np.interp(q, s, P_[:, k]) for k in range(3)]), L.unit(np.array([np.interp(q, s, N_[:, k]) for k in range(3)]))
        rivet(bag, mat, p + m * epais * 0.45, m, tete, 0.62, 7)


CHENE = ((58, 44, 33), (112, 86, 60))
CHENE_NOIR = ((38, 30, 25), (82, 64, 48))
FLOTTE = ((92, 88, 80), (164, 156, 142))                                   # bois flotté, gris


def veines(low, high, seed=0, fente=0.4, usure=0.45, crasse=0.35, pas=0.0115, noeuds=0.35):
    """Un bois débité en planches, à lire dans fil() : des cernes coupés en long, des pores fins, de rares nœuds, des fentes. pas : l'écart
    des cernes (m), à garder au-dessus de 5 points de l'image."""
    def peint_(t):
        x, y, z = t.P.T
        champ = lambda fx, fz, o, k: L.pmap(lambda p: L.fbm(p, 1.0, o, seed + k), np.stack([x * fx, y * 7.1, z * fz], 1).astype(F))
        w, a = champ(7, 1.1, 3, 1), champ(3.2, 2.6, 3, 2)
        # un nœud de loin en loin : les cernes le contournent
        cell = np.floor(z / 0.62)
        kx = 0.055 * np.sin(cell * 12.9 + y * 55 + seed) + 0.5 * 0.17
        kz = (cell + 0.5 + 0.28 * np.sin(cell * 7.7 + y * 31)) * 0.62
        on = (np.sin(cell * 5.3 + y * 77 + seed * 1.9) > 1 - 2 * noeuds).astype(F)
        dx, dz = (x - y / 0.417 * 0.731 - kx), (z - kz) * 0.34
        d = np.hypot(dx, dz)
        tire = on * np.exp(-(d / 0.030) ** 2)
        r = (x + 0.022 * w + 0.022 * tire * np.sign(dx)) / pas
        f = r - np.floor(r)
        cerne = L.step(0.10, 0.80, f) * L.step(1.0, 0.90, f)
        pores = champ(330, 9.0, 2, 3)
        c = L.mix(high, low, np.clip(0.30 + 0.38 * cerne + 0.42 * a + 0.34 * pores, 0, 1))
        c = L.mix(c, np.asarray(low, F) * 0.55, on * L.step(0.0135, 0.0060, d) * 0.85)
        fend = L.step(0.93, 0.995, 1 - np.abs(champ(24, 0.55, 2, 4))) * L.step(-0.02, 0.35, champ(9, 1.6, 2, 5)) * fente
        c = L.mix(c, np.asarray(low, F) * 0.30, fend * 0.9)
        n = bruit(t, 9, 3, seed + 6)
        c = c * (1 - crasse * 0.45 * L.step(0.0, 0.55, n))[:, None]
        c = L.mix(c, np.minimum(np.asarray(high, F) * 1.32 + 14, 255), np.clip(t.E * usure + 0.25 * usure * L.step(60, 420, t.C1), 0, 0.8))
        c = L.mix(c, np.asarray(low, F) * 0.42, np.clip(L.step(0.75, 0.30, t.O) * 0.55 + t.D * 0.45, 0, 0.8))
        return c, (0.0006 * (cerne - 0.5) + 0.0003 * pores - 0.0024 * fend).astype(F)
    return peint_


def chene(bas=CHENE[0], haut=CHENE[1], seed=0, crack=0.4, ton=0.14, **k):
    return fil(veines(bas, haut, seed, crack, **k), ton, seed)


def bois_de(e, mat, teintes_, seed=0, crack=0.4, ton=0.14, **k):
    """Les deux recettes d'un bois de planche : son fil et ses bouts."""
    e.recipes[mat] = chene(teintes_[0], teintes_[1], seed, crack, ton, **k)
    e.recipes[mat + '_bout'] = bout(np.asarray(teintes_[0]) * 0.92, np.asarray(teintes_[1]) * 1.02, seed)
