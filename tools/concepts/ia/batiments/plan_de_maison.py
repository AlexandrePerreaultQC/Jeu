"""Le plan d'une maison du jeu (plans.gd), prêt à habiller : ses murs percés aux places exactes de la simulation, ses ailes et leurs
toits, les noues où ils se croisent, et le dedans (murs, plancher, charpente) que l'on voit en y entrant.

Repère de la maison : x le long, z vers la façade, sol à y = 0. Un toit se dessine dans le repère de son aile (faîte le long de x, comme
Corps et Chaume de batir.py), puis Maison.poser_toit le tourne, le pose et le coupe aux noues.
"""
import de_loin
from batir import *  # noqa: F401,F403
from de_loin import ajoute, PRES


def nappe(b, mat, P, uv, c, N):
    """Une surface en grille, tournée du côté de ses normales."""
    N = np.broadcast_to(np.asarray(N, float), P.shape)
    g = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])
    a, z = Bag(), Bag()
    grid(a, mat, P, uv, np.broadcast_to(np.asarray(teinte(c) if np.ndim(c) < 2 else c), P.shape), N, False)
    v, f = a.mats[mat][0][:2]
    vu = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    if np.dot(vu, N[0, 0]) < 0:
        grid(z, mat, P, uv, np.broadcast_to(np.asarray(teinte(c) if np.ndim(c) < 2 else c), P.shape), N, True)
        a = z
    del g
    return b.merge(a)


def couper(bag, a, b, c):
    """Ce qui reste d'un sac du côté a.x + b.z <= c d'un plan debout."""
    out = Bag()
    for mat, parts in bag.mats.items():
        for v, f, uv, col, n in parts:
            d = a * v[:, 0] + b * v[:, 2] - c
            dedans = (d <= 0)[f].sum(1)
            garde = f[dedans == 3]
            V_, U_, C_, N_, F_ = [v], [uv], [col], [n], [garde]
            base = len(v)
            coupe = f[(dedans > 0) & (dedans < 3)]
            if len(coupe):
                tout = np.concatenate([v, uv, col, n], 1)
                neuf, faces = [], []
                for tri in coupe:
                    poly = []
                    for i in range(3):
                        p, q = tri[i], tri[(i + 1) % 3]
                        if d[p] <= 0:
                            poly.append(tout[p])
                        if (d[p] <= 0) != (d[q] <= 0):
                            poly.append(tout[p] + (tout[q] - tout[p]) * (d[p] / (d[p] - d[q])))
                    faces += [(base + len(neuf), base + len(neuf) + i, base + len(neuf) + i + 1) for i in range(1, len(poly) - 1)]
                    neuf += poly
                neuf = np.array(neuf)
                k = uv.shape[1]
                V_.append(neuf[:, :3])
                U_.append(neuf[:, 3:3 + k])
                C_.append(neuf[:, 3 + k:6 + k])
                N_.append(unit(neuf[:, 6 + k:]))
                F_.append(np.array(faces))
            F = np.concatenate(F_)
            if len(F):
                V, U, C, N = (np.concatenate(q) for q in (V_, U_, C_, N_))
                used, local = np.unique(F, return_inverse=True)
                out.mats.setdefault(mat, []).append((V[used], local.reshape(-1, 3), U[used], C[used], N[used]))
    for name in ('lights', 'halos', 'pools', 'flames', 'smokes'):
        setattr(out, name, [q for q in getattr(bag, name) if a * q[0] + b * q[2] <= c])
    return out


class Aile:
    """Le toit d'une aile : son gros œuvre (Corps) dans son repère, faîte le long de x, et ce qui le ramène dans celui de la maison.
    ouvert : un pignon libre à ce bout ? (-x, +x). Un bout fermé entre dans le toit du voisin, plus loin que la noue."""
    DEDANS = 1.2                                                                                                   # de combien un bout fermé dépasse la pointe de sa noue

    def __init__(self, plan, k):
        r, w = next(q for q in plan['ridges'] if q['wing'] == k), plan['wings'][k]
        x0, z0, x1, z1 = w['rect']
        self.k, self.axe, self.ouvert, self.pente, self.niveaux = k, w['axis'], r['open'], r['pitch'], w['floors']
        self.rect = (x0, z0, x1, z1)
        a, z, lo, hi = (x0, x1, z0, z1) if self.axe == 0 else (z0, z1, x0, x1)
        self.murs_x = [a, z]                                                                                      # ses pignons, le long du faîte
        a = a if self.ouvert[0] else r['from'] - self.DEDANS
        z = z if self.ouvert[1] else r['to'] + self.DEDANS
        self.c = Corps(z - a, hi - lo, w['eave'], self.pente)
        mil = (a + z) / 2
        self.mil, self.travers = mil, (lo + hi) / 2
        self.M = np.eye(3) if self.axe == 0 else np.array(((0, 0, -1.0), (0, 1.0, 0), (1.0, 0, 0)))
        self.o = np.array((mil, 0, self.travers) if self.axe == 0 else (self.travers, 0, mil))
        self.pointe = None if self.axe == 0 else (self.travers, r['from'])                                        # où sa noue commence, sur le toit du corps principal

    def local(self, x, z):
        """Un point (x, z) de la maison, dans le repère de l'aile."""
        q = self.M.T @ (np.array((x, 0, z)) - self.o)
        return float(q[0]), float(q[2])

    def monde(self, x, z):
        """Le contraire de local."""
        q = self.M @ np.array((x, 0, z)) + self.o
        return float(q[0]), float(q[2])

    def bouts(self):
        """Les pignons libres, dans le repère de l'aile : -1 et 1."""
        return [sg for sg, libre in zip((-1, 1), self.ouvert) if libre]


class Maison:
    """Une maison entière d'après son plan. murs : ses murs du dehors (Mur), chacun avec son côté (« cote » : 0 devant, 1 derrière, 2 à droite,
    3 à gauche), son aile, son étage (« niveau »), ses bouts vus de dehors (« bouts », à gauche puis à droite : 1 un angle, -1 un coin
    rentrant, 0 le mur continue), ses vraies fenêtres (« fenetres » : milieu, bas, largeur, hauteur) et sa porte (« porte » : milieu ou None)."""

    def __init__(self, nom, plan):
        self.nom, self.p = nom, plan
        self.t, self.sol, self.H, self.epais = plan['wall'], plan['floor'], plan['size'][1], plan['thick']
        self.W, self.D = plan['size'][0], plan['size'][2]
        self.etage = plan['split'] if plan['split'] < self.H - 0.01 else None
        self.ailes = [Aile(plan, k) for k in range(len(plan['wings']))]
        self.murs = [self._mur(f) for f in plan['faces']]
        self.pente = self.ailes[0].pente
        self.cache = 0.4 * self.epais                                                                             # un mur monte jusque dans l'épaisseur du chaume : aucun jour, même là où il se soulève

    def dessus(self, m):
        """La hauteur s -> y où s'arrête un mur du dehors."""
        return lambda s: float(m.top(s)) + (self.cache - 0.02 if m.dernier else 0.0)

    def _mur(self, f):
        g, d = {0: ((f['from'], f['line']), (f['to'], f['line'])), 1: ((f['to'], f['line']), (f['from'], f['line'])),
                2: ((f['line'], f['to']), (f['line'], f['from'])), 3: ((f['line'], f['from']), (f['line'], f['to']))}[f['side']]
        haut = f['hi'] > self.H - 0.01
        pignon = haut and any(q['wing'] == f['wing'] and q['side'] == f['side'] for q in self.p['gables'])
        m = Mur((g[0], f['lo'], g[1]), (d[0], f['lo'], d[1]), f['hi'] - f['lo'], self.ailes[f['wing']].pente if pignon else 0.0)
        envers = f['side'] in (1, 2)
        s = lambda at: f['to'] - at if envers else at - f['from']
        m.cote, m.aile, m.niveau, m.dernier = f['side'], f['wing'], 0 if f['lo'] < 0.01 else 1, haut
        m.bouts = f['ends'][::-1] if envers else list(f['ends'])
        m.fenetres = [(s(w['at']), w['lo'] - f['lo'], w['w'], w['hi'] - w['lo']) for w in f['windows']]
        m.porte = s(f['door_hole']['at']) if f['door'] else None
        return m

    @property
    def facade(self):
        return next(m for m in self.murs if m.porte is not None)

    def baies(self, m):
        """Les vrais trous d'un mur : ceux que la simulation connaît."""
        out = [(s - w / 2, s + w / 2, y, y + h) for s, y, w, h in m.fenetres]
        if m.porte is not None:
            out.append((m.porte - self.p['door_w'] / 2, m.porte + self.p['door_w'] / 2, 0.0, self.p['door_h']))
        return out

    def angles(self, niveau=0):
        """Les angles du dehors : (le pied, dehors du premier mur, dehors du second), le premier mur finissant là."""
        murs = [m for m in self.murs if m.niveau == niveau]
        for m in murs:
            if m.bouts[1] == 1:
                autre = min((q for q in murs if q.bouts[0] == 1), key=lambda q: np.linalg.norm(q.a - m.b))
                yield m.b, m.n, autre.n

    def rentrants(self, niveau=0):
        for m in self.murs:
            if m.niveau == niveau and m.bouts[1] == -1:
                yield m.b, m.n

    # --- Dedans ------------------------------------------------------------------------------------------------------

    def salles(self):
        """Ce qu'on foule au rez-de-chaussée, aile par aile : [x0, z0, x1, z1], d'un mur à l'autre, passages compris."""
        for a in self.ailes:
            x0, z0, x1, z1 = a.rect
            q = [x0 + self.t, z0 + self.t, x1 - self.t, z1 - self.t]
            if a.k:                                                                                              # une aile de façade : son sol rejoint celui du corps principal
                q[1] = self.ailes[0].rect[3] - self.t
            yield q

    def dans(self, x, z, marge=0.0):
        """Ce point est-il dans une pièce ? marge : à cette distance des murs au moins."""
        x, z = np.asarray(x, float), np.asarray(z, float)
        out = np.zeros(np.broadcast(x, z).shape, bool)
        for x0, z0, x1, z1 in self.salles():
            out |= (x >= x0 + marge) & (x <= x1 - marge) & (z >= z0 + marge) & (z <= z1 - marge)
        return out

    def sous_toit(self, x, z):
        """La hauteur du dessous du toit, au-dessus de ce point."""
        out = np.full(np.broadcast(np.asarray(x), np.asarray(z)).shape, -np.inf)
        for a in self.ailes:
            q = np.asarray(z) - a.travers if a.axe == 0 else np.asarray(x) - a.travers
            le_long = np.asarray(x) if a.axe == 0 else np.asarray(z)
            y = a.c.faite - a.pente * np.abs(q)
            la = (le_long >= a.murs_x[0] - (0 if a.ouvert[0] else 9)) & (le_long <= a.murs_x[1] + (0 if a.ouvert[1] else 9)) & (np.abs(q) <= a.c.D / 2)
            out = np.maximum(out, np.where(la, y, -np.inf))
        return out

    def envers(self, m):
        """Le même mur, vu de dedans : sa face intérieure, ses vrais trous en miroir. Sous un étage, il s'arrête à ses solives."""
        t = self.t
        s0, s1 = (t * m.bouts[0], m.long - t * m.bouts[1])
        haut = m.haut + m_pente(self, m) * t + self.cache if m.dernier else m.haut - 0.20
        out = Mur(m.at(s1, 0.0, -t), m.at(s0, 0.0, -t), haut, m.pignon)
        out.trous = [(s1 - b, s1 - a, y0, y1) for a, b, y0, y1 in self.baies(m)]
        out.dehors, out.niveau, out.cote = m, m.niveau, m.cote
        return out

    def meubles(self, sorte=None, ou='furniture'):
        """Les boîtes des meubles, en bas ou à l'étage (« above »)."""
        return [np.array(f['box']) for f in self.p.get(ou, ()) if sorte in (None, f['kind'])]

    def gonds(self, m, deux=False):
        """Comment ouvrir la porte vers dedans sans rien toucher : (gonds à droite ?, degrés), vue de dehors ; le plus possible contre le mur."""
        w, s = self.p['door_w'] / (2 if deux else 1), m.porte
        large = np.array((0.16, 0, 0.16) * 2) * (-1, -1, -1, 1, 1, 1)                                               # un coffre dessiné et son couvercle dépassent un peu de sa boîte
        boites = self.meubles() + [q + large for q in self.meubles('chest')] + [np.array((r['x0'], r['y0'], r['z0'], r['x1'], r['y1'], r['z1'])) for r in self.p['decks']['ramps']]
        for angle in (174, 160, 120, 100, 88, 76, 62):
            a, bons = math.radians(angle), []
            for droite in (False, True):
                sg = 1 if droite else -1
                g = s + sg * self.p['door_w'] / 2
                if angle > 90 and any(q[0] - 0.12 < g + sg * w and q[1] + 0.12 > g and not (q[0] < s < q[1]) if droite else q[1] + 0.12 > g - w and q[0] - 0.12 < g and not (q[0] < s < q[1])
                                      for q in self.baies(m)):                                                    # il cacherait une fenêtre
                    continue
                u = np.linspace(0.2, w, 9)
                p = m.at(g - sg * u * math.cos(a), np.zeros(9), -self.t - 0.05 - u * math.sin(a))
                if not self.dans(p[:, 0], p[:, 2], 0.0).all():
                    continue
                if any(((p[:, 0] > q[0] - 0.08) & (p[:, 0] < q[3] + 0.08) & (p[:, 2] > q[2] - 0.08) & (p[:, 2] < q[5] + 0.08)).any() for q in boites):
                    continue
                bons.append(droite)
            if bons and (not deux or len(bons) == 2):
                return bons[0], angle
        return False, 62

    # --- Toits -------------------------------------------------------------------------------------------------------

    def noue(self, sac, k, jeu=0.05):
        """Coupe, dans le repère de la maison, le toit de l'aile k là où celui d'une autre passe au-dessus."""
        if k:
            x, z = self.ailes[k].pointe                                                                         # l'aile garde ce qui est devant ses deux noues
            sac = couper(sac, 1.0, -1.0, x - z + jeu)
            return couper(sac, -1.0, -1.0, -x - z + jeu)
        for a in self.ailes[1:]:
            x, z = a.pointe
            gauche, droite = couper(sac, 1.0, 0.0, x), couper(sac, -1.0, 0.0, -x)
            sac = couper(gauche, 1.0, 1.0, x + z + jeu).merge(couper(droite, -1.0, 1.0, z - x + jeu))
        return sac

    def garde(self, k, x, z, marge=0.0):
        """Ce point du toit de l'aile k est-il de son côté des noues, à cette marge au moins ?"""
        if k:
            xp, zp = self.ailes[k].pointe
            return z - zp >= abs(x - xp) + marge
        return all(z - a.pointe[1] <= abs(x - a.pointe[0]) - marge for a in self.ailes[1:])

    def devant_une_baie(self, x, z, marge):
        """Ce point du dehors est-il devant une porte ou une fenêtre ?"""
        for m in self.murs:
            s, n = m.s(x, z), float(np.dot(np.array((x, 0, z)) - m.a, m.n))
            if -0.1 < n < 1.2 and any(a - marge < s < b + marge for a, b, _, _ in self.baies(m)):
                return True
        return False

    def poser_toit(self, b, sac, k, jeu=0.05):
        """Ajoute à b ce qui est dessiné dans le repère de l'aile k, coupé à ses noues (jeu : de combien les deux toits s'y recouvrent)."""
        a = self.ailes[k]
        return b.merge(self.noue(Bag().merge(sac, a.o, matrix=a.M), k, jeu))


def m_pente(maison, m):
    """La pente du toit au-dessus de ce mur."""
    return maison.ailes[m.aile].pente


# De combien relever les teintes sombres de chaque famille dans la lumière du jeu (de_loin.eclaircir) : la plus noire, davantage.
ECLAT = {1: (2.6, 0.17), 2: (0.9, 0.17), 3: (1.2, 0.17)}
CHAUD = (1.10, 1.0, 0.88)


class Batiment(Objet):
    """Une maison complète. L'ombre des recoins, calculée pour le dehors, y est bien moins forte dans les pièces : on y cherche du butin."""
    CLAIR = 0.80                                                                                                   # ce qu'une pièce garde de clarté, au plus sombre

    def __init__(self, nom, graine, maison, famille):
        super().__init__(nom, graine)
        self.maison, self.famille, self.pose, self.finesse = maison, famille, False, 150
        self.arret = {'salles': [[round(float(v), 3) for v in q] for q in maison.salles()]}                          # alleger_objet.py : le dedans reste plein, même de loin

    def finir(self, dossier, brouillon=False, **k):
        """Le modèle complet, puis ses deux formes lointaines (<nom>_moyen, <nom>_loin), chacune avec son ombrage."""
        nom, tout = self.name, dict(self.objects)
        for suffixe, taille in (('', None), ('_moyen', de_loin.MOYEN), ('_loin', de_loin.LOINTAIN)):
            self.name, self.lights, self.halos, self.pools, self.flames, self.smokes = nom + suffixe, [], [], [], [], []
            self.objects = {q: de_loin.de_pres(sac) if taille is None else de_loin.reduire(sac, **taille) for q, sac in tout.items()}
            super().finir(dossier, brouillon, **k)
        self.name = nom

    def write(self, *a, **k):
        """Avant d'écrire, les teintes ombrées passent à la lumière du jeu, et les formes lointaines reprennent la clarté du modèle complet."""
        for sac in self.objects.values():
            de_loin.eclaircir(sac, *ECLAT[self.famille], CHAUD, ('chaume', 'fetus', 'paille'))
        if self.name.endswith(('_moyen', '_loin')):
            for q, sac in self.objects.items():
                de_loin.accorder(sac, self.complet[q])
        else:
            self.complet = {q: Bag().merge(sac) for q, sac in self.objects.items()}
        self.objects = {q: de_loin.nu(sac) for q, sac in self.objects.items()}
        return super().write(*a, **k)

    def indoors(self, v, n, k):
        m = self.maison
        ici = m.dans(v[:, 0], v[:, 2], -0.06) & (v[:, 1] > m.sol - 0.08) & (v[:, 1] < m.sous_toit(v[:, 0], v[:, 2]) + 0.10)
        return np.where(ici, self.CLAIR + (1 - self.CLAIR) * k, k)


# --- Le dedans, par famille -----------------------------------------------------------------------------------------------

# L'enduit, le bois des poteaux et des poutres, les lames du sol, le lambris du bas (matière, teinte, hauteur), les voliges sous le toit.
PIECES = {1: dict(mur=(0.80, 0.80, 0.80), bois=('chene', np.array((0.56, 0.52, 0.49))), sol=('chene', np.array((0.80, 0.75, 0.70))), bas=('chene', np.array((0.68, 0.63, 0.59)), 0.95), sous=('chene', np.array((0.62, 0.58, 0.55)))),
          2: dict(mur=(0.86, 0.83, 0.77), bois=('chene', np.array((0.60, 0.49, 0.40))), sol=('chene', np.array((0.84, 0.73, 0.60))), bas=('chene', np.array((0.78, 0.64, 0.51)), 0.95), sous=('chene', np.array((0.58, 0.49, 0.41)))),
          3: dict(mur=(0.80, 0.83, 0.84), bois=('bois', np.array((0.72, 0.72, 0.71))), sol=('bois', np.array((0.76, 0.77, 0.77))), bas=('blanc', np.array((0.58, 0.67, 0.70)), 0.95), sous=('bois', np.array((0.60, 0.60, 0.59))))}


def hors(m, y0, y1, marge=0.0, bords=(0.0, 0.0)):
    """Les parts d'un mur [s0, s1] que rien ne perce entre y0 et y1."""
    libres = [(-bords[0], m.long + bords[1])]
    for a, z, lo, hi in m.trous:
        if lo < y1 and hi > y0:
            libres = [(p, q) for u, v in libres for p, q in ((u, min(v, a - marge)), (max(u, z + marge), v)) if q - p > 0.04]
    return libres


def lames(b, x0, z0, x1, z1, y, rng, mat, tint, large=0.26):
    """Un plancher de lames le long de x, sur un lit sombre."""
    dans, b = b, Bag()
    P = np.array([[(x0, y - 0.012, z0), (x0, y - 0.012, z1)], [(x1, y - 0.012, z0), (x1, y - 0.012, z1)]])
    nappe(b, mat, P, P[..., (0, 2)] / np.asarray(TILE[mat]), tint * 0.30, UP)
    n, R, C = max(1, int(round((z1 - z0) / large))), [], []
    for j in range(n):
        s = -rng.uniform(0, 1.9)
        while s < x1 - x0:
            l = rng.uniform(1.9, 3.2)
            if min(s + l, x1 - x0) - max(s, 0) > 0.05:
                R.append((max(s, 0), min(s + l, x1 - x0), j * (z1 - z0) / n, (j + 1) * (z1 - z0) / n))
                C.append(tints(rng, tint, 0.075, 0.010))
            s += l
    at = lambda s, w, d=0.0: np.stack([x0 + np.asarray(s, float), y + np.asarray(d, float) * np.ones(np.shape(s)), z1 - np.asarray(w, float)], -1)
    paves(b, at, R, rng.uniform(-0.003, 0.002, len(R)), 0.007, mat, np.array(C), rng, 0.008, fond=-0.012)
    return de_loin.a_plat(dans, b, 'bardage', lambda sac, teinte_: nappe(sac, 'bardage', P + (0, 0.012, 0), P[..., (2, 0)] / np.asarray(TILE['bardage']), teinte_, UP), UP)


def mur_du_dedans(b, m, fam, rng, poteaux=2.5, cache=0.0, coffres=()):
    """La face intérieure d'un mur (Maison.envers) : enduit, lambris bas, plinthe, poteaux, sablière, et le bois autour des baies. Aucun poteau contre un des coffres : son couvercle s'ouvre jusqu'au mur."""
    P = PIECES[fam]
    (mb, tb), (mat, bas, h) = P['bois'], P['bas']
    haut, dans, b = float(m.top(m.long / 2)), b, Bag()
    crepir(b, m, P['mur'], 'crepi', h - 0.02, haut, rng, 0.004, 1.3, 0.12)
    ajoute(dans, b, de_loin.TOUT)
    b = Bag()
    y = m.haut - (cache + 0.10 if m.dehors.dernier else 0.02)
    reserves = [q for q in (_contre(m, c) for c in coffres) if q]
    for a, z in hors(m, 0.05, h - 0.05, 0.05):                                                                    # le lambris, planches debout d'un tenant
        n = max(1, int(round((z - a) / 0.30)))
        for i in range(n):
            u, v = a + (z - a) * i / n, a + (z - a) * (i + 1) / n
            lo = [t[2] for t in m.trous if t[0] < (u + v) / 2 < t[1]]
            quad(b, mat, m.at(u, 0, 0.002), m.at(v, 0, 0.002), m.at(v, min(lo + [h]), 0.002), m.at(u, min(lo + [h]), 0.002), tints(rng, bas, 0.10))
        for u, v, lo in _sous_les_baies(m, a, z, h) if de_loin.ACTIF else ():                                      # de loin, d'un tenant ; le reste du bois s'y perd
            quad(dans, mat + de_loin.LOIN, m.at(u, 0, 0.002), m.at(v, 0, 0.002), m.at(v, lo, 0.002), m.at(u, lo, 0.002), bas, ((0, 0), (1, 0), (1, 1), (0, 1)))
        for u, v in _sauf(a, z, reserves):
            poutre(b, mb, m.at(u, h, 0.016), m.at(v, h, 0.016), 0.075, 0.05, m.n, tints(rng, tb, 0.05), 0.010, rng, sans=('dessous',))
        poutre(b, mb, m.at(a, 0.16, 0.012), m.at(z, 0.16, 0.012), 0.12, 0.035, m.n, tints(rng, tb * 0.9, 0.05), 0.008, rng, sans=('dessous',))
    for a, z in _sauf(0, m.long, [t[:2] for t in m.trous if t[3] > y - 0.20]):                                       # la sablière s'arrête à une porte aussi haute qu'elle
        poutre(b, mb, m.at(a, y - 0.10, 0.02), m.at(z, y - 0.10, 0.02), 0.19, 0.10, m.n, tints(rng, tb, 0.04), 0.014, rng, sans=('dessous',))
    k = max(1, int(round(m.long / poteaux)))
    for s in np.linspace(0.07, m.long - 0.07, k + 1):
        if all(not (u < s < v) for u, v in reserves) and all(not (t[0] - 0.16 < s < t[1] + 0.16) for t in m.trous):
            poutre(b, mb, m.at(s, 0.0, 0.004), m.at(s, y - 0.19, 0.004), 0.15, 0.07, m.n, tints(rng, tb, 0.06), 0.012, rng, sans=('dessous',))
    for a, z, lo, hi in m.trous:                                                                                  # le bois autour des baies
        for s in (a - 0.045, z + 0.045):
            planche(b, mb, m.at(s, lo - (0.09 if lo > 0.1 else 0), 0.022), m.at(s, hi + 0.09, 0.022), 0.09, 0.035, m.n, tints(rng, tb * 1.08, 0.05), 0.006, rng)
        planche(b, mb, m.at(a, hi + 0.045, 0.022), m.at(z, hi + 0.045, 0.022), 0.09, 0.035, m.n, tints(rng, tb * 1.08, 0.05), 0.006, rng)
        if lo > 0.1:
            poutre(b, mb, m.at(a - 0.12, lo - 0.02, 0.045), m.at(z + 0.12, lo - 0.02, 0.045), 0.12, 0.045, UP, tints(rng, tb * 1.1, 0.05), 0.008, rng)
    if m.pignon:                                                                                                  # les rampants, et un poinçon
        for sg in (-1, 1):
            piece(b, m, (m.long / 2 + sg * m.long / 2, m.haut - cache - 0.09), (m.long / 2, haut - cache - 0.09), 0.14, 0.09, tb, rng, 0.03, mb)
        piece(b, m, (m.long / 2, y - 0.02), (m.long / 2, haut - cache - 0.12), 0.14, 0.09, tb, rng, 0.026, mb)
    return ajoute(dans, b, PRES)


def _contre(m, boite):
    """Le bout de ce mur, vu de dedans, où s'adosse un meuble : (début, fin), ou None."""
    coins = [np.array((boite[i], 0, boite[j])) - m.a * (1, 0, 1) for i in (0, 3) for j in (2, 5)]
    loin, le_long = [float(q @ m.n) for q in coins], [float(q @ m.d) for q in coins]
    if not (-0.1 < min(loin) < 0.35 and m.a[1] - 0.5 < boite[1] < m.a[1] + 1.5 and max(le_long) > 0 and min(le_long) < m.long):
        return None
    return min(le_long) - 0.35, max(le_long) + 0.35


def _sauf(a, z, reserves):
    """Ce qui reste de [a, z] hors de ces intervalles."""
    libres = [(a, z)]
    for u, v in reserves:
        libres = [q for p, r in libres for q in ((p, min(r, u)), (max(p, v), r)) if q[1] - q[0] > 0.05]
    return libres


def _sous_les_baies(m, a, z, h):
    """Le pan [a, z] du bas d'un mur, coupé au droit de ses fenêtres : (début, fin, hauteur)."""
    coupes = sorted({a, z} | {q for t in m.trous for q in t[:2] if a < q < z})
    for u, v in zip(coupes[:-1], coupes[1:]):
        yield u, v, min([t[2] for t in m.trous if t[0] < (u + v) / 2 < t[1]] + [h])


def charpente(maison, k, fam, rng, pas=0.95, entraits=2.9, dessous=None):
    """Sous le toit de l'aile k, dans son repère : voliges, chevrons, panne faîtière et entraits. dessous(x, z) : la hauteur de la sous-face."""
    a, t, L, volige = maison.ailes[k], maison.t, Bag(), Bag()
    (mb, tb), (mv, tv) = PIECES[fam]['bois'], PIECES[fam]['sous']
    c = a.c
    dessous = dessous or (lambda x, z: c.faite - c.pente * np.abs(z))
    x0, x1 = -c.W / 2 + (t if a.ouvert[0] else 0), c.W / 2 - (t if a.ouvert[1] else 0)
    zi, g = c.D / 2 - t, math.hypot(1, c.pente)
    X_, S_ = _partager_(x0, x1, 1.2), np.linspace(0, zi, 4)
    for sg in (1, -1):
        G, H_ = np.meshgrid(X_, S_ * sg, indexing='ij')
        P = np.stack([G, dessous(G, H_) - 0.012, H_], -1)
        nappe(volige, mv, P, np.stack([G, np.abs(H_) * g], -1) / np.asarray(TILE[mv]), tv, unit((0, -1, -c.pente * sg)))
        for x in np.linspace(x0 + 0.10, x1 - 0.10, max(2, int(round((x1 - x0) / pas)) + 1)):
            p, q = np.array((x, float(dessous(x, zi * sg)) - 0.065, zi * sg)), np.array((x, float(dessous(x, 0.0)) - 0.065, 0.0))
            poutre(L, mb, p, q, 0.10, 0.11, unit((0, -1, -c.pente * sg)), tints(rng, tb, 0.07), 0.012, rng, sans=('dessous',))
    n = max(2, int((x1 - x0) / 2.2))
    x = np.linspace(x0, x1, n + 1)
    poutre(L, mb, np.stack([x, dessous(x, 0 * x) - 0.20, 0 * x], 1), None, 0.18, 0.20, UP, tints(rng, tb, 0.04), 0.018, rng, sans=('dessus',))
    y = c.H - (0.16 if maison.etage is None else 0.06)
    m = max(1, int(round((x1 - x0) / entraits)))
    for i in range(1, m + 1):
        q = x0 + (x1 - x0) * i / (m + 1)
        lieu = a.o + a.M @ np.array((q, 0, 0))
        if k and lieu[2] < maison.ailes[0].rect[3]:                                                                # au-dessus du corps principal, c'est lui qui porte
            continue
        poutre(L, mb, (q, y, -zi), (q, y, zi), 0.17, 0.19, UP, tints(rng, tb, 0.05), 0.018, rng)
        poutre(L, mb, (q, y + 0.08, 0), (q, float(dessous(q, 0.0)) - 0.28, 0), 0.14, 0.14, X, tints(rng, tb, 0.05), 0.014, rng)
        for sg in (1, -1):
            poutre(L, mb, (q, y + 0.55, 0.04 * sg), (q, float(dessous(q, 0.42 * zi)) - 0.12, 0.42 * zi * sg), 0.10, 0.10, X, tints(rng, tb, 0.05), 0.010, rng)
    return ajoute(ajoute(Bag(), L, PRES), volige, de_loin.TOUT)


def _partager_(lo, hi, pas):
    return np.linspace(lo, hi, max(2, int(math.ceil((hi - lo) / pas))) + 1)


MARCHE = 0.26                                                                                                      # deck_plan.gd, STEP_RISE : les marches se dessinent où tombent les flèches


def etages(b, maison, fam, rng):
    """L'étage, si la maison en a un : son plancher, son plafond et ses solives, la trémie, l'escalier et ses rampes, aux places de deck_plan.gd."""
    P, (mb, tb) = PIECES[fam], PIECES[fam]['bois']
    decks = maison.p['decks']
    for x0, y0, z0, x1, y1, z1 in (f['box'] for f in decks['floors'] if f['draw'] == 'plank'):
        lames(b, x0, z0, x1, z1, y1, rng, *P['sol'])
        Q = np.array([[(x0, y0, z0), (x0, y0, z1)], [(x1, y0, z0), (x1, y0, z1)]])
        ajoute(b, nappe(Bag(), P['sous'][0], Q, Q[..., (0, 2)] / np.asarray(TILE[P['sous'][0]]), P['sous'][1], -UP), de_loin.TOUT)
        solives = Bag()
        n = max(1, int(round((x1 - x0) / 0.95)))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            poutre(solives, mb, (x, y0 - 0.045, z0), (x, y0 - 0.045, z1), 0.13, 0.11, -UP, tints(rng, tb, 0.06), 0.014, rng, sans=('dessous',))
        ajoute(b, solives, PRES)
    for r in decks['ramps']:
        _volee(b, r, fam, rng, [f['box'] for f in decks['floors'] if f['draw'] == 'plank'][0][1])
    for q in (q['box'] for q in decks['rails'] if q['draw'] == 'wood'):
        _rampe(b, q, fam, rng)
    return b


def _volee(b, r, fam, rng, dessous):
    """Une volée le long de x, pleine jusqu'au sol, et le bois qui borde sa trémie (dessous : la hauteur du plafond)."""
    P, (mb, tb), (mat, bas, _) = PIECES[fam], PIECES[fam]['bois'], PIECES[fam]['bas']
    n = max(1, math.ceil(abs(r['y1'] - r['y0']) / MARCHE))
    x0, x1, z0, z1 = r['x0'], r['x1'], r['z0'], r['z1']
    pas, haut, L, plein = (x1 - x0) / n, [r['y0'] + (r['y1'] - r['y0']) * (k + 0.5) / n for k in range(n)], Bag(), Bag()
    sol = PIECES[fam]['sol'][1]
    for k, y in enumerate(haut):
        xa, xb = x0 + k * pas, x0 + (k + 1) * pas
        av, y_ = (xa, haut[k - 1] if k else 0.0) if x1 > x0 else (xb, 0.0)
        planche(L, P['sol'][0], (xa + pas / 2 - 0.015, y - 0.025, z0), (xa + pas / 2 - 0.015, y - 0.025, z1 + 0.03), abs(pas) + 0.03, 0.05, UP, tints(rng, sol * 1.12, 0.06), 0.010, rng)
        quad(plein, mat, (av, y_ - 0.02, z0), (av, y_ - 0.02, z1), (av, y - 0.04, z1), (av, y - 0.04, z0), tints(rng, bas * 0.9, 0.06))
        quad(plein, mat, (xa, 0, z1), (xb, 0, z1), (xb, y - 0.03, z1), (xa, y - 0.03, z1), tints(rng, bas, 0.08))
    quad(plein, mat, (x1, 0, z1), (x1, 0, z0), (x1, dessous, z0), (x1, dessous, z1), bas)
    ajoute(b, plein, de_loin.TOUT)
    poutre(L, mb, (x0, haut[0] - 0.12, z1 + 0.012), (x1 - 0.02, haut[-1] - 0.02, z1 + 0.012), 0.20, 0.045, Z, tints(rng, tb, 0.05), 0.010, rng)      # le limon
    poutre(L, mb, (x0 - 0.02, 0, z1), (x0 - 0.02, 1.05, z1), 0.13, 0.13, X, tints(rng, tb, 0.05), 0.016, rng)
    y = r['y1'] - 0.10
    for p, q, vers in (((x0, y, z1), (x1, y, z1), -Z), ((x0, y, z0), (x0, y, z1), X)):
        poutre(L, mb, p, q, 0.22, 0.05, vers, tints(rng, tb * 1.05, 0.05), 0.010, rng)
    return ajoute(b, L, PRES)


def _rampe(b, q, fam, rng):
    """Un garde-corps plein, comme dans la simulation : des planches debout entre deux poteaux, sous une main courante."""
    (mb, tb), (mat, bas, _) = PIECES[fam]['bois'], PIECES[fam]['bas']
    x0, y0, z0, x1, y1, z1 = q
    long_x = x1 - x0 > z1 - z0
    p, z = (np.array((x0, 0, (z0 + z1) / 2)), np.array((x1, 0, (z0 + z1) / 2))) if long_x else (np.array(((x0 + x1) / 2, 0, z0)), np.array(((x0 + x1) / 2, 0, z1)))
    d, n = unit(z - p), Z if long_x else X
    l, B, plein = float(np.linalg.norm(z - p)), Bag(), Bag()
    for i in range(k := max(1, int(round(l / 0.21)))):
        a = p + d * l * (i + 0.5) / k
        planche(B, mat, a + UP * (y0 + 0.06), a + UP * (y1 - 0.09), l / k - 0.012, 0.035, n, tints(rng, bas, 0.09), 0.007, rng)
    for sg in (-1, 1):
        o = n * 0.012 * sg
        c = (p + o + UP * y0, z + o + UP * y0, z + o + UP * (y1 - 0.08), p + o + UP * (y1 - 0.08))
        quad(plein, mat, *(c if np.dot(np.cross(d, UP), n * sg) > 0 else (c[1], c[0], c[3], c[2])), bas * 0.8)
    ajoute(b, plein, de_loin.TOUT)
    poutre(B, mb, p + UP * (y1 - 0.045), z + UP * (y1 - 0.045), 0.13, 0.09, UP, tints(rng, tb * 1.1, 0.05), 0.018, rng)
    poutre(B, mb, p + UP * (y0 + 0.05), z + UP * (y0 + 0.05), 0.09, 0.10, UP, tints(rng, tb, 0.05), 0.012, rng)
    for a in (p + d * 0.05, z - d * 0.05):
        poutre(B, mb, a + UP * (y0 - 0.02), a + UP * (y1 + 0.08), 0.11, 0.11, n, tints(rng, tb, 0.05), 0.016, rng)
    return ajoute(b, B, PRES)


def terre_battue(b, x0, z0, x1, z1, y, tint=(0.80, 0.72, 0.62)):
    """Le sol d'une écurie."""
    X_, Z_ = np.meshgrid(_partager_(x0, x1, 1.0), _partager_(z0, z1, 1.0), indexing='ij')
    P = np.stack([X_, np.full(X_.shape, y), Z_], -1)
    return ajoute(b, nappe(Bag(), 'terre', P, P[..., (0, 2)] / np.asarray(TILE['terre']), tint, UP), de_loin.TOUT)


def dedans_de_maison(b, maison, fam, rng, dessous=None, terre=False):
    """Tout l'intérieur : plancher (ou terre battue), murs, charpente, et la poutre qui porte le toit entre deux ailes. dessous : {aile: hauteur de la sous-face}."""
    P = PIECES[fam]
    for q in maison.salles():
        terre_battue(b, *q, maison.sol) if terre else lames(b, *q, maison.sol, rng, *P['sol'])
    for m in maison.murs:
        mur_du_dedans(b, maison.envers(m), fam, rng, cache=maison.cache, coffres=maison.meubles('chest') + maison.meubles('chest', 'above'))
    etages(b, maison, fam, rng)
    for a in maison.ailes:
        maison.poser_toit(b, charpente(maison, a.k, fam, rng, dessous=(dessous or {}).get(a.k)), a.k)
        if a.k:                                                                                                    # le passage vers cette aile, et l'arbalétrier de chaque noue
            x0, _, x1, _ = a.rect
            z = maison.ailes[0].rect[3] - maison.t / 2
            mb, tb = P['bois']
            y = maison.H - 0.16
            noues = Bag()
            poutre(noues, mb, (x0 + maison.t * 0.5, y, z), (x1 - maison.t * 0.5, y, z), 0.24, 0.24, UP, tb, 0.02, rng)
            xp, zp = a.pointe
            for x in (x0 + maison.t, x1 - maison.t):
                u = np.linspace(0, 1, 5)
                X_, Z_ = xp + (x - xp) * u, zp + abs(x - xp) * u
                Y_ = a.c.faite - a.pente * np.abs(X_ - xp) - 0.09
                poutre(noues, mb, np.stack([X_, Y_, Z_], 1), None, 0.15, 0.14, UP, tb * 0.95, 0.014, rng)
            ajoute(b, noues, PRES)
    return b


# --- Ce que partagent tous les styles ---------------------------------------------------------------------------------

PIED = -0.55                                                                                                       # les fondations descendent jusque-là : le terrain penche


def ouvertures(b, mai, rng, une_porte, une_fenetre):
    """Perce et habille la porte et toutes les vraies fenêtres. Aucun verre : on y tire, on y voit."""
    for m in mai.murs:
        if m.porte is not None:
            une_porte(m, m.porte, mai.p['door_w'], mai.p['door_h'], *mai.gonds(m))
        for s, y, w, h in m.fenetres:
            une_fenetre(m, s, y, w, h)


def debords(m, d):
    """Une pièce couchée dépasse d'un angle, pas là où le mur continue."""
    return -d * abs(m.bouts[0]), m.long + d * abs(m.bouts[1])


def couchee(b, m, y, large, epais, rng, tint, sors, mat='chene', depasse=0.05, marge=0.0, c=0.02):
    """Une pièce de bois couchée tout le long d'un mur, à la hauteur y, coupée par ce qui le perce."""
    d = debords(m, depasse)
    for a, z in hors(m, y - large / 2, y + large / 2, marge, (-d[0], d[1] - m.long)):
        piece(b, m, (a, y), (z, y), large, epais, tint, rng, sors, mat, c=c)
    return b


def pignons(mai):
    """Les murs qui montent jusqu'au faîte."""
    return [m for m in mai.murs if m.pignon]


def plus_grand_vide(mai, sauf=()):
    """Le mur du rez-de-chaussée qui a le plus long pan sans rien : (mur, début, fin)."""
    return max(((m, a, z) for m in mai.murs if m.niveau == 0 and m.porte is None and m not in sauf for a, z in hors(m, 0.4, 2.4, 0.62)), key=lambda q: q[2] - q[1])


def souche(b, mai, rng, sorte, tint, chapeau, retire=0.10, **k):
    """La cheminée, du manteau de l'âtre au-dessus du toit, dans la boîte de la simulation."""
    x0, y0, z0, x1, y1, z1 = mai.p['chimney'][0]
    return cheminee(b, ((x0 + x1) / 2, y0 - 0.06, (z0 + z1) / 2), y1 - retire, x1 - x0, z1 - z0, rng, sorte, tint, chapeau, **k)


def leve_de_porte(mai, a, large, haut):
    """Le chaume se soulève au-dessus de la porte, si elle est sous cette aile."""
    f = mai.facade
    if f.aile != a.k or f.pignon:
        return ()
    p = f.at(f.porte, 0.0)
    x, z = a.local(p[0], p[2])
    return ((x, large, haut, 1 if z > 0 else -1),)
