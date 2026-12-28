"""Négoce : plateau d'épices, trébuchet, ceintures d'étoffe, pelleteries, ambre, soieries et coiffes
de parade, pour les marchands."""
from habitant import *  # noqa: F401,F403
import coiffes as Q
import colportage as CP
import objets as O


class Frame:
    """Repère posé dans l'espace : f(x, y, z) = at + x * droite + y * haut + z * dehors."""

    def __init__(self, at, up=(0, 1, 0), out=(0, 0, -1.0)):
        self.at = np.asarray(at, float)
        self.up = L.unit(np.asarray(up, float))
        o = np.asarray(out, float)
        self.out = L.unit(o - self.up * (o @ self.up))
        self.x = np.cross(self.out, self.up)
        self.x = self.x if self.x[0] >= 0 else -self.x
        self.axes = (self.x, self.up, self.out)

    def __call__(self, x, y, z=0.0):
        return self.at + self.x * x + self.up * y + self.out * z


def facing(bag, mat, P, S, V, n):
    """Grille ouverte, vue du côté n."""
    P = np.asarray(P, float)
    c = np.cross(P[0, -1] - P[0, 0], P[-1, 0] - P[0, 0])
    if c @ np.asarray(n, float) < 0:
        P, V = P[:, ::-1], np.asarray(V)[::-1]
    bag.grid(mat, P, S, V)


def board(f, low, high, seed=1, wide=1.0, **more):
    """Bois de caisse, fil dans le sens de chaque planche. f : repère de la caisse (Frame)."""
    axes = [np.asarray(a, F) for a in (f.x, f.up, f.out)]

    def paint(t):
        q = t.P - np.asarray(f.at, F)
        x, y, z = (q @ a for a in axes)
        nx, ny, _ = (np.abs(t.N @ a) for a in axes)
        side, top = nx > 0.6, ny > 0.6
        S = np.where(side, z, x)
        V = np.where(top, z, y) + np.where(side, 0.31, np.where(top, 0.17, 0.0))
        return Mt.planks(Q.with_coords(t, S.astype(F), V.astype(F)), low, high, wide, seed, **more)
    return paint


# --- Épices --------------------------------------------------------------------------

EPICES = (                                                                  # couleur sombre, claire, grain (m, 0 : poudre)
    ((132, 34, 22), (182, 62, 34), 0.0),                                     # piment doux
    ((176, 112, 26), (222, 164, 52), 0.0),                                   # curcuma
    ((40, 32, 28), (92, 74, 62), 0.0052),                                    # poivre noir
    ((92, 104, 58), (150, 158, 98), 0.0075),                                 # cardamome
    ((150, 40, 18), (204, 82, 30), -0.0060),                                 # safran, en filaments
    ((108, 68, 40), (156, 108, 66), 0.0),                                    # cannelle
    ((150, 116, 70), (200, 164, 108), 0.0046),                               # coriandre
    ((186, 160, 130), (220, 198, 170), 0.0),                                 # gingembre
)


def tray(bag, f, half=(0.200, 0.118), tall=0.042, cols=4, rows=2, wood='bois_plateau', heap='epice_tas', high=0.030, seed=1, n=7):
    """Éventaire à casiers, plein de tas d'épices (peinture : spices). f : milieu du fond, dehors vers
    le client. Rend les milieux des casiers."""
    rnd = np.random.default_rng(seed)
    t = 0.0052
    CP.box(bag, wood, f(0, -0.004, 0), (half[0] + t, 0.0045, half[1] + t), f.axes)
    for s in (-1, 1):
        CP.box(bag, wood, f(s * half[0], tall / 2, 0), (t, tall / 2 + 0.003, half[1] + t), f.axes)
        CP.box(bag, wood, f(0, tall / 2, s * half[1]), (half[0] + t * 1.6, tall / 2 + 0.003, t), f.axes)
    a, b = half[0] / cols, half[1] / rows
    for i in range(1, cols):
        CP.box(bag, wood, f(-half[0] + 2 * a * i, tall * 0.42, 0), (0.0026, tall * 0.42, half[1]), f.axes)
    for j in range(1, rows):
        CP.box(bag, wood, f(0, tall * 0.42, -half[1] + 2 * b * j), (half[0], tall * 0.42, 0.0026), f.axes)
    places = []
    u = np.linspace(-1, 1, n)
    for k in range(cols * rows):
        i, j = k % cols, k // cols
        cx, cz = -half[0] + a * (2 * i + 1), -half[1] + b * (2 * j + 1)
        px, pz, h = rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), high * rnd.uniform(0.85, 1.2)
        G = np.zeros((n, n, 3))
        for p, z in enumerate(u):
            for q, x in enumerate(u):
                rise = max(1 - math.hypot((x - px) * 0.86, (z - pz) * 0.86), 0) ** 0.9
                G[p, q] = f(cx + x * (a - 0.003), tall * 0.44 + h * rise, cz + z * (b - 0.003))
        s = 100.0 * (k % len(EPICES)) + 50 + u * b
        facing(bag, heap, G, s, u * a, f.up)
        places.append(f(cx, tall * 0.44, cz))
    return places


def spices(tones=EPICES, shade=None):
    """Peinture des tas : poudres, grains ou filaments selon le casier."""
    def paint(t):
        k = np.clip(np.floor(t.S / 100.0), 0, len(tones) - 1).astype(int)
        n = Mt.noise(t, 60, 3, 5)
        g = Mt.noise(t, 420, 2, 9)
        c = np.zeros((len(t), 3), F)
        h = np.zeros(len(t), F)
        for i, (low, high, grain) in enumerate(tones):
            m = np.nonzero(k == i)[0]
            if not len(m):
                continue
            P = t.P[m]
            if grain == 0:
                c[m] = L.mix(low, high, np.clip(0.55 + 0.35 * n[m] + 0.30 * g[m], 0, 1))
            elif grain > 0:
                d, _, w = L.pmap(lambda p: L.cells(p, 1.0 / grain, 3 + i), P)
                ball = np.clip(1 - (d / 0.62) ** 2, 0, 1)
                c[m] = L.mix(np.asarray(low, F) * 0.45, L.mix(low, high, np.clip(0.25 + 0.75 * w, 0, 1)), ball ** 0.6)
                h[m] = 0.0010 * ball
            else:                                                            # filaments en tous sens
                q = np.stack([P[:, 0] * 0.35 + P[:, 2], P[:, 2] * 0.35 - P[:, 0]], 1)
                w = np.maximum(np.abs(np.sin(q[:, 0] * 900 + 5 * n[m])), np.abs(np.sin(q[:, 1] * 820 + 6 * g[m])))
                c[m] = L.mix(np.asarray(low, F) * 0.7, high, np.clip((w - 0.55) * 2.0, 0, 1))
                h[m] = 0.0006 * w
        return c, h.astype(F)
    return paint


def cinnamon(bag, at, way, up, count=7, long=0.085, r=0.0052, mat='bois_cannelle', cord='corde', seed=1):
    """Petit fagot de bâtons de cannelle, lié."""
    rnd = np.random.default_rng(seed)
    a, u, w = O.basis(way, up)
    at = np.asarray(at, float)
    for i in range(count):
        q, m = i * 2.4, r * 1.75 * math.sqrt(i)
        c = at + (u * math.cos(q) + w * math.sin(q)) * m
        ln = long * rnd.uniform(0.86, 1.10)
        L.tube(bag, mat, [c - a * ln / 2, c + a * ln / 2 + u * rnd.uniform(-0.002, 0.002)], r, 6)
    CP.lash(bag, cord, at, a, r * (1.0 + 1.75 * math.sqrt(count - 1)), 3, 0.0022)


def scoop(bag, at, way, up, mat='metal_laiton', wide=0.017, long=0.115):
    """Petite pelle d'épicier, plantée dans un tas : way : vers le manche."""
    a, u, w = O.basis(way, up)
    at = np.asarray(at, float)
    O.lathe(bag, mat, at + a * 0.030, a, [(0.0052, 0.0), (0.0045, 0.012), (0.0040, long - 0.060), (0.0062, long - 0.045), (0.0058, long - 0.036), (0.0005, long - 0.034)], 7)
    for s in (0, 1):                                                         # creux et dos de la pelle
        rr = wide - 0.0010 * s
        P = np.array([[at + a * z + (w * math.cos(q) * rr + u * math.sin(q) * rr * 0.75) * k for q in np.linspace(math.pi, math.tau, 8)] for z, k in ((-0.026, 0.92), (0.0, 1.0), (0.022, 0.94), (0.034, 0.30))])
        facing(bag, mat, P if s == 0 else P + u * 0.0010, np.array([0, 0.026, 0.048, 0.062]), np.linspace(0, 0.05, 8), -u if s == 0 else u)


def balance(bag, at=(0, 0, 0.082), down=(0, 0, 1.0), along=(0, 1.0, 0), half=0.108, drop=0.128, r=0.040, mat='metal_laiton', cord='corde_soie', tip=0.0, load=(None, None)):
    """Trébuchet pendu au poing : fléau, aiguille, deux plateaux. at : le milieu du fléau ; tip : le fléau
    penche (rad). load : ce qu'il y a dans chaque plateau ('poids' ou une matière de tas)."""
    d, e = L.unit(np.asarray(down, float)), L.unit(np.asarray(along, float))
    s_ = np.cross(d, e)
    at = np.asarray(at, float)
    L.tube(bag, mat, [at - d * 0.150, at - d * 0.060, at - d * 0.006], [0.0052, 0.0040, 0.0032], 6)          # tige tenue dans le poing
    K.closed_tube(bag, mat, [at - d * 0.158 + (d * math.cos(q) + e * math.sin(q)) * 0.0115 for q in np.linspace(0, math.tau, 12, endpoint=False)], 0.0024, 5, tuple(s_))
    b = e * math.cos(tip) + d * math.sin(tip)
    L.tube(bag, mat, [at - b * half, at - b * half * 0.55 - d * 0.006, at - d * 0.004, at + b * half * 0.55 - d * 0.006, at + b * half], [0.0022, 0.0034, 0.0056, 0.0034, 0.0022], 6)
    K.dome(bag, mat, at - d * 0.004 + s_ * 0.004, s_, 0.0085, 0.4, 9, 2)
    K.dome(bag, mat, at - d * 0.004 - s_ * 0.004, -s_, 0.0085, 0.4, 9, 2)
    L.tube(bag, mat, [at - d * 0.006 + s_ * 0.006, at - d * 0.052 + s_ * 0.006 + b * 0.052 * tip], [0.0020, 0.0005], 4)
    for k, s in enumerate((-1, 1)):
        p = at + b * half * s
        c = p + d * drop
        K.closed_tube(bag, mat, [p + (d * math.cos(q) + e * math.sin(q)) * 0.0050 for q in np.linspace(0, math.tau, 8, endpoint=False)], 0.0013, 4, tuple(s_))
        O.lathe(bag, mat, c + d * 0.012, -d, [(0.0005, 0.0), (r * 0.60, 0.0024), (r * 0.94, 0.0090), (r * 1.02, 0.0125), (r * 0.98, 0.0135), (r * 0.58, 0.0050), (0.0005, 0.0030)], 16)
        for q in (0.4, 2.5, 4.6):
            L.tube(bag, cord, [p + d * 0.006, c + (e * math.cos(q) + s_ * math.sin(q)) * r * 0.99], 0.0010, 3)
        if load[k] == 'poids':
            for (x, y), w, t in (((0.010, 0.006), 0.0085, 0.017), ((-0.014, 0.004), 0.0066, 0.012), ((0.0, -0.016), 0.0052, 0.009)):
                O.lathe(bag, mat, c + d * 0.008 + e * x + s_ * y, -d, [(w, 0.0), (w * 1.05, t * 0.8), (w * 0.8, t), (w * 0.30, t * 1.05), (w * 0.42, t * 1.35), (0.0004, t * 1.5)], 8)
        elif load[k]:
            O.lathe(bag, load[k], c + d * 0.009, -d, [(r * 0.62, 0.0), (r * 0.44, 0.0080), (r * 0.18, 0.0150), (0.0005, 0.0165)], 12)


# --- Ceintures d'étoffe --------------------------------------------------------------

def sash(h, env, y=0.985, wide=0.090, mat='soie_ceinture', ridges=4, lift=0.0045, deep=0.0055, tilt=0.0, knot=-0.45, ends=((0.40, 0.070), (0.33, 0.064)), piece='torse', seed=1, cols=52, thick=0.004):
    """Large ceinture d'étoffe enroulée : ses plis se resserrent vers le nœud, deux bouts pendent.
    y : milieu ; wide : hauteur ; ridges : nombre de plis ; knot : angle du nœud (0 : devant).
    Rend le bas de chaque bout, pour des franges : (milieu, travers, demi-largeur, dehors)."""
    a = np.linspace(0, math.tau, cols, endpoint=False)
    near = np.exp(-((((a - knot + math.pi) % math.tau) - math.pi) / 0.34) ** 2)
    n_ = 3 * ridges + 1
    v = np.linspace(-0.5, 0.5, n_)
    phase = 0.35 * np.sin(2 * a + seed) + 0.25 * np.sin(3 * a + 2 * seed)
    d = np.stack([np.sin(a), np.zeros(cols), -np.cos(a)], 1)
    rows = []
    for j in range(n_)[::-1]:
        w = wide * (1 - 0.42 * near)
        yy = y - tilt * np.cos(a) + v[j] * w + 0.0035 * np.sin(2 * a + 1.3 + seed)
        p = np.array([env.around(q, b) for q, b in zip(yy, a)])
        puff = np.abs(np.sin((v[j] + 0.5) * ridges * math.pi + phase * (0.3 + 1.4 * abs(v[j] * (1 - abs(v[j])) * 4))))
        edge = 1.0 if 0 < j < n_ - 1 else 0.0
        rows.append(p + d * (lift + (deep * puff + 0.001) * edge * (1 + 0.8 * near))[:, None])
    G = np.array(rows)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    ring = np.linalg.norm(np.diff(np.vstack([G[n_ // 2], G[n_ // 2][:1]]), axis=0), axis=1)
    V = np.concatenate([[0], np.cumsum(ring)])
    bag = L.Kitbag()
    bag.grid(mat, G, S, V, closed=True)
    n = np.array([math.sin(knot), 0, -math.cos(knot)])
    s = np.array([math.cos(knot), 0, math.sin(knot)])
    c = env.around(y - tilt * math.cos(knot), knot) + n * (lift + deep + 0.004)
    # le nœud : une passe serrée par-dessus, une boule de plis
    O.lathe(bag, mat, c - np.array([0, wide * 0.30, 0]) + n * 0.002, (0, 1.0, 0.0), [(0.0005, 0.0), (0.019, 0.004), (0.026, wide * 0.18), (0.024, wide * 0.36), (0.017, wide * 0.56), (0.0005, wide * 0.60)], 11, tuple(n), wobble=lambda t, k: (0.80 + 0.12 * np.cos(5 * t + k)) * (1 + 0.25 * np.abs(np.sin(t))))
    lows = []
    for k, (ln, w) in enumerate(ends):
        side = 1 if k % 2 else -1
        path = [c - [0, wide * 0.16, 0] + n * 0.004]
        for f in (0.22, 0.5, 0.8, 1.0):
            yy = c[1] - wide * 0.16 - ln * f
            q = env.around(yy, knot + side * (0.05 + 0.10 * f))
            path.append((c if q is None else q) * np.array([1.0, 0, 1.0]) + np.array([0, yy, 0]) + n * (0.010 + 0.005 * k + 0.004 * math.sin(5 * f + k)))
        Q.pan(bag, mat, path, s, (w * 0.26, w * 0.42, w * 0.5, w * 0.52), (0.004, 0.0055, 0.0060, 0.0055), n, waves=2.4, phase=0.7 + k, thick=thick * 0.6, rows=9, cols=11)
        lows.append((np.array(path[-1]), s, w * 0.52, n))
    h.add(piece, bag, 'ceinture_etoffe', 60)
    return lows


def tassels(bag, mat, lows, count=7, long=0.034, r=0.0021, seed=1):
    """Franges au bas des bouts d'une ceinture."""
    rnd = np.random.default_rng(seed)
    for p, s, w, n in lows:
        for x in np.linspace(-0.92, 0.92, count):
            q = p + s * x * w + n * 0.0015
            L.tube(bag, mat, [q + [0, 0.004, 0], q - [0, long * 0.5, 0] + s * rnd.uniform(-0.002, 0.002), q - [0, long * rnd.uniform(0.85, 1.1), 0] + s * rnd.uniform(-0.004, 0.004)], [r * 0.8, r, r * 0.5], 3)


# --- Pelleterie ----------------------------------------------------------------------

def swatch(h, name, colors, seed=1, res=2.2, gloss=0.08, contrast=0.30, edge=0.18):
    """Couleurs d'une fourrure : les pointes ('meche_' + name) et son duvet ('poil_' + name)."""
    lock, base = 'meche_' + name, 'poil_' + name
    if lock not in h.swatches:
        h.swatches[lock] = H.lock_swatch(np.asarray(colors[0]) * 1.05, colors[1], colors[2], seed, res=res, strands=20, gloss=gloss, edge=edge, contrast=contrast)
    mid, tip = (np.clip(np.asarray(c, F) * 1.12, 0, 240) for c in colors[1:3])
    h.recipes[base] = lambda t: (L.mix(mid, tip, np.clip(0.40 + 0.7 * Mt.noise(t, 200, 3, seed), 0, 1)), np.zeros(len(t), F))
    h.dense.setdefault(base, 0.5)
    return lock, base


def furred(h, piece, name, cloth, ys, colors, length=0.052, teeth=0.020, lift=0.002, out=0.30, seed=1, fur=None):
    """Étoffe entièrement couverte de fourrure (collet, cape courte) : ys, hauteurs des rangs de poils,
    du bas vers le haut. fur : nom commun des couleurs."""
    lock, _ = swatch(h, fur or name, colors, seed)
    rows = [cloth.row(y) for y in ys]
    h.pieces.setdefault(piece, []).append(H.toison('toison_' + name, lock, cloth.P, cloth.N, rows, length, teeth, lift, out, closed=cloth.closed, seed=seed))


def tube_grid(points, radii, n=20, sides=9, up=(0, 0, -1.0), flat=1.0):
    """Boudin en grille : (P, N), pour y coucher une fourrure."""
    P = L.spline(np.asarray(points, float), n)
    R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    T_, N_, B_ = L.frames(P, np.broadcast_to(np.asarray(up, float), P.shape))
    a = np.linspace(0, math.tau, sides, endpoint=False)
    d = np.cos(a)[None, :, None] * N_[:, None] * flat + np.sin(a)[None, :, None] * B_[:, None]
    return P[:, None] + d * R[:, None, None], np.broadcast_to(L.unit(np.cos(a)[None, :, None] * N_[:, None] + np.sin(a)[None, :, None] * B_[:, None] * flat), (n, sides, 3)).copy()


def tail(h, piece, name, points, r=0.026, colors=((92, 44, 24), (156, 84, 44), (206, 138, 82)), tip=None, tip_at=0.72, rows=8, length=0.052, teeth=0.021, seed=1, fur=None, up=(0, 0, -1.0), cap='metal_bague'):
    """Queue de bête touffue pendue par sa base : fine en haut, pleine aux deux tiers, en pointe ;
    tip : couleurs du bout."""
    fur = fur or name
    lock, base = swatch(h, fur, colors, seed)
    prof = np.array([0.34, 0.62, 0.92, 1.0, 0.98, 0.80, 0.46, 0.10]) * r
    n = 22
    P, N = tube_grid(points, prof, n, 8, up)
    bag = L.Kitbag()
    ln = L.arc_length(P.mean(1))
    bag.grid(base, P, ln, np.linspace(0, math.tau * r, 9), closed=True)
    if cap:
        axis = L.unit(P[0].mean(0) - P[2].mean(0))
        O.lathe(bag, cap, P[0].mean(0) - axis * 0.010, axis, [(r * 0.46, 0.0), (r * 0.44, 0.012), (r * 0.30, 0.018), (0.0005, 0.020)], 8)
    h.add(piece, bag, 'corps_' + name, 60)
    total = ln[-1]
    where = np.linspace(total - length * 0.62, 0.004, rows)
    idx = np.interp(where, ln, np.arange(n))
    white = np.array([w / total > tip_at - 0.10 for w in where]) if tip is not None else np.zeros(rows, bool)
    if tip is not None:
        lock2, _ = swatch(h, fur + '_bout', tip, seed + 1)
        h.pieces[piece].append(H.toison('bout_' + name, lock2, P, N, idx[white], length, teeth, 0.001, 0.30, True, seed=seed + 2))
    h.pieces[piece].append(H.toison('toison_' + name, lock, P, N, idx[~white], length, teeth, 0.001, 0.30, True, seed=seed))


def hide(h, piece, name, path, across, out, profile, colors, rows=11, length=0.058, teeth=0.020, seed=1, fur=None, sag=0.010, legs=(), skin='cuir_peau', cols=9, lift=0.0015, ears=None):
    """Peau de bête à plat, vue des deux côtés : poil d'un côté, cuir de l'autre. path : ligne du dos, du
    cou à la croupe ; profile : demi-largeurs ; out : le côté du poil ; legs : pattes, [(place sur le
    dos 0-1, côté, longueur, largeur, sens)...]. Le poil descend de la tête vers la croupe."""
    fur = fur or name
    lock, base = swatch(h, fur, colors, seed)
    n = 24
    C = L.spline(np.asarray(path, float), n)
    W = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(profile)), profile)
    T_ = L.unit(np.gradient(C, axis=0))
    out_ = np.broadcast_to(np.asarray(out, float), C.shape)
    N = L.unit(out_ - T_ * (out_ * T_).sum(1, keepdims=True))
    e = np.cross(T_, N)
    e = np.where((e @ np.asarray(across, float))[:, None] < 0, -e, e)
    v = np.linspace(-1, 1, cols)
    P = C[:, None] + e[:, None] * (v[None, :] * W[:, None])[..., None] - N[:, None] * (sag * v[None, :] ** 2 * (1 + 0.6 * np.sin(np.linspace(0, 9, n) + seed))[:, None])[..., None]
    NN = L.unit(N[:, None] + e[:, None] * (v * 0.45)[None, :, None])
    s = L.arc_length(C)
    bag = L.Kitbag()
    facing(bag, base, P, s, v * W.mean(), N[n // 2])
    facing(bag, skin, P - NN * 0.004, s, v * W.mean(), -N[n // 2])
    pelts = [(P, NN, s, rows, length)]
    for at, side, ln, wd, way in legs:                                       # pattes : petites bandes au bord
        i = int(round(at * (n - 1)))
        root = P[i, -2 if side > 0 else 1]
        q = L.spline(np.array([root, root + np.asarray(way, float) * ln * 0.5, root + np.asarray(way, float) * ln - N[i] * 0.004]), 10)
        t_ = L.unit(np.gradient(q, axis=0))
        ee = L.unit(np.cross(t_, N[i]))
        w_ = np.interp(np.linspace(0, 1, 10), [0, 0.5, 0.85, 1], [wd, wd * 0.72, wd * 0.62, wd * 0.30])
        u = np.linspace(-1, 1, 5)
        PP = q[:, None] + ee[:, None] * (u[None, :] * w_[:, None])[..., None] - N[i] * (0.004 * u ** 2)[None, :, None]
        NP = L.unit(N[i] + ee[:, None] * (u * 0.5)[None, :, None])
        sl = L.arc_length(q)
        facing(bag, base, PP, sl, u * wd, N[i])
        facing(bag, skin, PP - NP * 0.004, sl, u * wd, -N[i])
        pelts.append((PP, NP, sl, max(int(ln / 0.022), 3), length * 0.62))
    h.add(piece, bag, 'peau_' + name, 60, fix=False)
    if ears:                                                                 # oreilles : (place sur le dos 0-1, longueur, couleur du dedans)
        at, ln, inner = ears
        i = int(round(at * (n - 1)))
        bag = L.Kitbag()
        for side in (-1, 1):
            root = C[i] + e[i] * side * W[i] * 0.74
            way = L.unit(-T_[i] * 0.75 + e[i] * side * 0.55 + N[i] * 0.55)
            for mat_, k, off in ((base, 1.0, 0.0), (inner, 0.66, 0.0030)):
                L.tube(bag, mat_, [root + N[i] * off, root + way * ln * 0.55 * k + N[i] * off, root + way * ln * k + N[i] * off], [ln * 0.36 * k, ln * 0.27 * k, 0.0008], 7, n=5, flat=0.42, up=tuple(e[i]))
        h.add(piece, bag, 'oreilles_' + name, 60)
    for j, (P_, N_, s_, k, ln) in enumerate(pelts):
        idx = np.interp(np.linspace(s_[-1] - ln * 0.55, 0.002, k), s_, np.arange(len(s_)))
        h.pieces[piece].append(H.toison('toison_%s_%d' % (name, j), lock, P_, N_, idx, ln, teeth if j == 0 else teeth * 0.8, lift, 0.30, False, seed=seed + j))
    return P, N


def fur_hat(h, colors, name='toque_fourrure', y=(34.0, 22.0), fur='toque_fourrure', tall=70.0, thick=30.0, seed=1, length=0.040, teeth=0.019, rows=6, sides=34, tilt=0.0):
    """Bord de chapeau en fourrure, épais, tout autour de la tête. y : bas du bord devant et derrière (mm)."""
    hd = h.head
    lock, base = swatch(h, fur, colors, seed)
    a = np.linspace(0, math.tau, sides, endpoint=False)
    low = (y[0] + y[1]) / 2 + (y[0] - y[1]) / 2 * np.cos(a)
    prof = [(74, 1.02), (82 + thick * 0.45, 1.06), (82 + thick * 0.86, 0.88), (82 + thick, 0.60), (82 + thick * 0.92, 0.28), (82 + thick * 0.55, 0.04), (80, -0.02), (74, 0.10)]
    bump = 1 + 0.02 * np.sin(3 * a + seed) + 0.015 * np.sin(5 * a)
    P = np.array([[hd.at(math.sin(q) * r * 0.95 * b, lo + tall * t + tilt * math.sin(q) * r, math.cos(q) * r * 1.12 * b - 6) for q, lo, b in zip(a, low, bump)] for r, t in prof])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    bag = L.Kitbag()
    bag.grid(base, P, s, np.linspace(0, 1, sides + 1) * math.tau * 0.1, closed=True)
    h.add('tete', bag, 'corps_' + name, 60)
    fine = np.linspace(0, len(P) - 1, 29)
    G = np.stack([np.stack([np.interp(fine, np.arange(len(P)), P[:, j, k]) for k in range(3)], 1) for j in range(sides)], 1)
    du, dv = np.gradient(G, axis=0), np.roll(G, -1, 1) - np.roll(G, 1, 1)
    N = L.unit(np.cross(dv, du))
    if (N * (G - G.mean((0, 1)))).sum(2).mean() < 0:
        N = -N
    ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    idx = np.interp(np.linspace(ln[-1] * 0.72, ln[-1] * 0.02, rows), ln, np.arange(len(G)))
    h.pieces['tete'].append(H.toison('toison_' + name, lock, G, N, idx, length, teeth, 0.002, 0.34, True, seed=seed))
    return P


def beads(bag, mat, line, r=0.0085, gap=1.0, seed=1, sides=7, rows=4, odd=None, spread=0.35):
    """Collier de grosses perles inégales (ambre, corail) le long d'une ligne. odd : (matière, un rang sur n)."""
    rnd = np.random.default_rng(seed)
    P = np.asarray(line, float)
    s = L.arc_length(P)
    mid = s[-1] / 2
    d = 0.0
    k = 0
    while d < s[-1]:
        q = r * (1 + spread * math.exp(-((d - mid) / (s[-1] * 0.22)) ** 2)) * rnd.uniform(0.86, 1.10)
        p = np.array([np.interp(d + q, s, P[:, j]) for j in range(3)])
        e = np.array([np.interp(d + q + 0.004, s, P[:, j]) for j in range(3)]) - p
        m = odd[0] if odd and k % odd[1] == odd[1] - 1 else mat
        if np.linalg.norm(e) < 1e-6:
            break
        K.ball(bag, m, p, q, L.unit(e), rows, sides, rnd.uniform(0.80, 1.0))
        d += q * 2 * gap * 0.98
        k += 1


def amber(t):
    """Ambre : miel sombre au bord, clair au cœur, quelques paillettes."""
    n = Mt.noise(t, 60, 3, 4)
    s = np.clip(0.5 + 0.8 * Mt.noise(t, 24, 2, 9), 0, 1)
    c = L.mix((134, 62, 18), (222, 142, 46), np.clip(0.55 + 0.6 * n, 0, 1))
    c = L.mix(c, (236, 182, 92), L.step(0.65, 0.95, s) * 0.6)
    c = L.mix(c, (84, 40, 18), L.step(0.55, 0.75, Mt.noise(t, 240, 2, 2)) * 0.5)
    return c, np.zeros(len(t), F)


# --- Soieries ------------------------------------------------------------------------

def bolt(bag, mat, a, b, r=0.034, core='bois_rouleau', turns=5, sides=16, up=(0, 1, 0), stick=0.022):
    """Coupon de soie enroulé sur sa tige : a, b, les bouts. Peinture : spirale aux bouts (S au-delà du
    rouleau). Rend l'axe."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ln = np.linalg.norm(b - a)
    w = (b - a) / ln
    wob = lambda t, k: 1 + 0.020 * np.sin(2 * t + 1.0) + 0.012 * np.sin(5 * t + 0.6 * k)
    prof = [(r * 0.22, 0.0015), (r * 0.60, 0.0), (r * 0.96, 0.0005), (r, 0.004), (r * 1.01, ln * 0.33), (r * 1.0, ln * 0.66), (r, ln - 0.004), (r * 0.96, ln - 0.0005), (r * 0.60, ln), (r * 0.22, ln - 0.0015)]
    O.lathe(bag, mat, a, w, prof, sides, tuple(up), wobble=wob)
    if core:
        O.lathe(bag, core, a - w * stick, w, [(0.0005, 0.0), (r * 0.17, 0.001), (r * 0.20, 0.005), (r * 0.20, ln + 2 * stick - 0.005), (r * 0.17, ln + 2 * stick - 0.001), (0.0005, ln + 2 * stick)], 8)
    return w


def swatches_fan(bag, at, down, along, out, mats, long=0.235, wide=0.034, spread=0.95, ring='metal_laiton', seed=1):
    """Échantillons de soie en éventail sous un anneau : down, along, out : vers le bas, en travers, vers
    le client."""
    rnd = np.random.default_rng(seed)
    d, e, o = (L.unit(np.asarray(v, float)) for v in (down, along, out))
    at = np.asarray(at, float)
    K.closed_tube(bag, ring, [at + (d * math.cos(q) + e * math.sin(q)) * 0.019 for q in np.linspace(0, math.tau, 14, endpoint=False)], 0.0026, 5, tuple(o))
    for i, m in enumerate(mats):
        f = (i - (len(mats) - 1) / 2) / max((len(mats) - 1) / 2, 1)
        q = f * spread
        way = d * math.cos(q) + e * math.sin(q)
        p = at + way * 0.017 + o * (0.0035 * (i % 2) - 0.002)
        ln = long * rnd.uniform(0.88, 1.10)
        path = [p - way * 0.006, p + way * ln * 0.22, p + way * ln * 0.50 + d * ln * 0.06 * abs(f), p + way * ln * 0.72 + d * ln * 0.20 * abs(f) + o * 0.006, p + way * ln * 0.84 + d * ln * 0.40 * abs(f) + o * 0.003]
        a = np.cross(way, o)
        Q.pan(bag, m, path, a, (wide * 0.16, wide * 0.36, wide * 0.48, wide * 0.52), (0.0010, 0.0030, 0.0042, 0.0046), o, waves=1.6, phase=0.5 + i, thick=0.0016, rows=8, cols=6)


def silk(color, second=None, seed=1, sheen=0.55, pattern=None):
    """Soie : trame très fine, larges reflets."""
    second = second if second is not None else tuple(np.asarray(color) * 0.72)

    def paint(t):
        c, h = Mt.cloth(t, color, second, 'toile', 0.0012, wear=0.0, seed=seed, pattern=pattern)
        n = Mt.noise(t, 16, 2, seed + 4)
        c = L.mix(c, np.clip(np.asarray(color, F) * 1.45 + 18, 0, 250), np.clip(0.5 + 1.2 * n, 0, 1) ** 2 * sheen * 0.5)
        return c, h * 0.4
    return paint


# --- Coiffe de parade ----------------------------------------------------------------

def escoffion(h, mat, line=(66.0, 16.0, -46.0), horns=((30, 66, -14), (68, 116, -20), (98, 172, -26)), radii=(52, 47, 33), dome=(56.0, 70.0), thick=5.0, tris=2100, name='escoffion', rim='soie_galon', cell=19.0, pearl='perle', gem=None):
    """Coiffe à deux cornes arrondies, résille d'or et perles (peinture : resille). line : hauteur du
    bord devant, aux tempes, derrière (mm) ; horns, radii : une corne, de la base au bout ; dome :
    hauteur et rayon du creux entre elles ; cell : maille de la résille (mm) ; gem : pierre du front.
    Rend son volume et la fonction qui dit où la peau est cachée."""
    hd = h.head
    k = hd.scale / 1000.0
    front, side, back = line

    def edge(a):
        c = np.cos(a)
        return np.where(c > 0, side + (front - side) * np.abs(c) ** 1.1, side + (back - side) * np.abs(c) ** 1.3)

    def mass(g):
        lo, hi = [q[0] for q in g.ax], [q[-1] for q in g.ax]
        for s in (-1, 1):
            g.path(hd.pts([(s * x, y, f) for x, y, f in horns]), np.array(radii) * k, 0.016, 24)
        g.path(hd.pts([(0, side + 14, -26), (0, dome[0], -26)]), np.array([dome[1] + 8, dome[1]]) * k, 0.012, 8)

        def under(X, Y, Z):
            q = np.stack([u.ravel() for u in np.broadcast_arrays(X, Y, Z)], 1)
            a, y, _ = Q.around(hd, q)
            return ((y - edge(a)) * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
        g.shape(under, lo, hi, 0.003, 'cut')
    vol = Q.cap_volume(h, edge, thick, 4.0, extra=mass, room=0.125)
    Q.put(h, vol, name, mat, tris)
    bag = L.Kitbag()
    pts = []
    for a in np.arange(44) / 44 * math.tau:                                  # bourrelet d'or au bord
        y = float(edge(np.array([a]))[0]) + 3
        o = hd.at(190 * math.sin(a), y, 190 * math.cos(a) - 8)
        p = vol.cast(o, hd.at(0, y, -8) - o)
        pts.append(p if p is not None else hd.at(82 * math.sin(a), y, 98 * math.cos(a) - 8))
    pts = K.smooth_line(np.array(pts), 3, True)
    K.closed_tube(bag, rim, pts, 0.0072, 7, (0, 1, 0), ref=K.CORD)
    for i in range(-14, 15):                                                 # perles aux croisements de la résille
        for j in range(-6, 16):
            if (i + j) % 2:
                continue
            x, y = i * cell / 2 * 1.0, 62 + j * cell / 2
            if y < float(edge(np.array([math.atan2(x, 90)]))[0]) + 9:
                continue
            o = hd.at(x, y, 190)
            p = vol.cast(o, hd.at(x, y, 0) - o)
            if p is None:
                continue
            n = vol.normal(p[None], 0.004)[0].astype(float)
            if n @ L.unit(o - p) < 0.42:
                continue
            K.dome(bag, pearl, p + n * 0.0002, n, 0.0043, 0.95, 6, 2)
    if gem:                                                                 # agrafe au creux du front
        o = hd.at(0, front + 12, 190)
        p = vol.cast(o, hd.at(0, front + 12, 0) - o)
        n = vol.normal(p[None], 0.006)[0].astype(float)
        K.disc(bag, 'metal_or', p + n * 0.0005, n, (0, 1, 0), 0.0135, 0.4, 12, 0.004)
        K.dome(bag, gem, p + n * 0.0052, n, 0.0078, 0.75, 9, 3)
        for q in np.arange(6) / 6 * math.tau:
            e, u = np.array([1.0, 0, 0]), L.unit(np.cross(n, [1.0, 0, 0]))
            K.ball(bag, pearl, p + n * 0.004 + (e * math.cos(q) + u * math.sin(q)) * 0.0128, 0.0036, n, 3, 6)
        L.tube(bag, 'metal_or', [p + n * 0.004 - [0, 0.014, 0], p + n * 0.004 - [0, 0.022, 0]], 0.0009, 4)
        K.ball(bag, pearl, p + n * 0.005 - [0, 0.028, 0], 0.0062, (0, 1, 0), 4, 8, 1.25)
    h.add('tete', bag, 'perles_coiffe', 70)

    def hidden(v):
        a, y, _ = Q.around(hd, np.asarray(v, float))
        return y > edge(a) + 9
    return vol, hidden


def veil(h, vol, mat='voile_soie', long=0.46, side=0.085, front=2.0, deep=100.0, reach=165.0, fabric='soie', tris=1500, frames=72, seed=1, step=0.0095, lift=0.010, others=(), name='voile'):
    """Voile simulé : épinglé sur le devant d'une coiffe (vol), il retombe dans le dos et sur les
    tempes. long : longueur à partir du front (m) ; side : ce qui dépasse de chaque côté (m) ; front,
    deep, reach : où il est épinglé, la profondeur et la largeur de la coiffe (mm). Bord : bordered."""
    import drapes as D
    hd = h.head
    xs = np.linspace(-reach, reach, 133)
    fs = np.linspace(front, front - deep, 11)
    edge, crest = [], []
    for x in xs:                                                             # le bord épinglé, et le plus haut de la coiffe derrière lui
        hits = [vol.cast(hd.at(x, 360, f), hd.at(x, 0, f) - hd.at(x, 360, f)) for f in fs]
        high = [hd.local(p[None])[1][0] if p is not None else -1.0 for p in hits]
        ok = high[0] > 60
        edge.append(hits[0] if ok else None)
        crest.append(max(high) if max(high) > 60 else None)
    i0, i1 = (i for i in (min(i for i, e in enumerate(edge) if e is not None), max(i for i, e in enumerate(edge) if e is not None)))
    xs, edge, crest = xs[i0:i1 + 1], np.array(edge[i0:i1 + 1]), np.array(crest[i0:i1 + 1], float)
    line = K.smooth_line(np.array([hd.at(x, y, front) for x, y in zip(xs, crest)]), 4)
    pin = K.smooth_line(edge, 3)
    x_ = L.unit(hd.at(100, 0, 0) - hd.at(-100, 0, 0))
    back = L.unit(hd.at(0, 0, -100) - hd.at(0, 0, 0))
    ends = lambda q, up: np.concatenate([[q[0] - x_ * side + [0, up, 0]], q, [q[-1] + x_ * side + [0, up, 0]]])
    line, pin = ends(line, 0.004) + [0, lift, 0], ends(pin, 0.0) + [0, 0.0030, 0]
    s = L.arc_length(line)
    m = int(round(s[-1] / step)) + 1
    q = np.linspace(0, s[-1], m)
    row = np.stack([np.interp(q, s, line[:, k]) for k in range(3)], 1)
    n = int(round(long / step)) + 1
    P0 = row[None] + back[None, None] * (np.arange(n) * step)[:, None, None]
    far = np.where(q < s[1], q - s[1], np.where(q > s[-2], q - s[-2], 0.0))           # coins de devant arrondis : ils ne chiffonnent pas
    P0 -= x_[None, None] * (far[None] * (1 - np.clip(0.10 + np.arange(n) * step / 0.13, 0, 1) ** 0.7)[:, None])[..., None]
    pins = np.zeros((n, m))
    tops = [int(np.argmax(np.where(xs < 0, crest, -1))), int(np.argmax(np.where(xs > 0, crest, -1)))]   # épinglé d'une corne à l'autre
    pins[0, (q > s[1 + tops[0]] - 0.012) & (q < s[1 + tops[1]] + 0.012)] = 1.0
    goal = P0.copy()
    goal[0] = np.stack([np.interp(q, s, pin[:, k]) for k in range(3)], 1)
    P = E.simulate(P0, None, pins, goal, [vol, hd.field, h.collider(), *h.worn, *others], False, frames, fabric, seed=seed, move=0.25)
    S, V, wide = E.lengths(P0, False)
    P = E.relax(P, 1, False)
    for _ in range(3):                                                       # la maille allégée ne laisse pas percer la coiffe
        v = P.reshape(-1, 3)
        inside = np.all([(v[:, k] > vol.ax[k][0] + 0.008) & (v[:, k] < vol.ax[k][-1] - 0.008) for k in range(3)], 0)
        i = np.nonzero(inside)[0]
        d = vol.value(v[i].astype(F))
        i, d = i[d < 0.0055], d[d < 0.0055]
        v[i] += vol.normal(v[i].astype(F), 0.004).astype(float) * (0.0055 - d)[:, None]
        P = v.reshape(P.shape)
    cloth = E.Etoffe(P, S, V, wide, False)
    if (cloth.N * (cloth.P - hd.at(0, 0, 0))).sum(2).mean() < 0:
        cloth = E.Etoffe(P, S, V, wide, False, True)
    cloth.ys = P0[:, m // 2, 1]
    D.sheet(h, cloth, mat, 'tete', tris, name, hem=0, thick=0.0016, edges='')
    return cloth


def bordered(cloth, recipe, gold=(176, 146, 92), wide=0.0085, line=0.0022):
    """Étoffe à liseré : un galon peint le long des quatre bords, et un fil juste après."""
    long, across = float(cloth.S.max()), float(cloth.V[-1])

    def paint(t):
        c, h = recipe(t)
        d = np.minimum(np.minimum(t.S, long - t.S), np.minimum(t.V, across - t.V))
        rib = 0.5 + 0.5 * np.sin((t.S + t.V) * 2600)
        k = np.maximum(L.step(wide, wide * 0.88, d), L.step(line * 0.5, line * 0.3, np.abs(d - wide - line * 1.6)))
        return L.mix(c, np.asarray(gold, F) * (0.82 + 0.26 * rib)[:, None], k), h + 0.0004 * k * rib
    return paint


def netting(hd, cloth_, gold=(196, 160, 96), cell=19.0, y0=62.0):
    """Résille d'or tendue sur une coiffe sculptée : losanges vus de face, de côté et du dessus."""
    def paint(t):
        c, h = cloth_(t)
        x, y, f = hd.local(t.P)
        n = np.abs(t.N @ hd.hd.R.astype(F))
        near = np.full(len(t), 9.0, F)
        for (u, v), w in (((x, y - y0), n[:, 2]), ((f, y - y0), n[:, 0]), ((x, f), n[:, 1])):
            a = np.abs(((u + v) / cell + 0.5) % 1 - 0.5) * cell * 0.707
            b = np.abs(((u - v) / cell + 0.5) % 1 - 0.5) * cell * 0.707
            near = np.where(w >= n.max(1) - 1e-4, np.minimum(a, b), near)
        m = L.step(1.5, 0.8, near)
        shade = L.step(3.4, 1.4, near) * (1 - m)
        c = c * (1 - 0.35 * shade)[:, None]
        twist = 0.82 + 0.18 * np.sin((x + 1.7 * y + 0.8 * f) * 2.2)
        return L.mix(c, np.asarray(gold, F) * twist[:, None], m), h + 0.0009 * m
    return paint
