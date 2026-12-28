"""Ce que portent les marchands ambulants (PNJ 7) : crochets de portage, cages et oiseaux, chaudrons et
casseroles, armoire à tiroirs, fioles et bouquets d'herbes."""
import math

import numpy as np

import matieres as Mt
import metiers as J
import objets as O
import opus_atours as K
import opus_lib as L
import opus_matieres as M

F = np.float32


class Pack:
    """Repère d'une charge posée sur le dos : pack(x, y, z) avec x à droite, y vers le haut (depuis low)
    et z vers l'arrière (depuis le dos)."""

    def __init__(self, env, low=0.96, high=1.38, gap=0.024, lean=0.05):
        z = max(float(env.back(x, y)[2]) for x in (-0.10, 0.0, 0.10) for y in np.linspace(low, high, 9))
        self.low = low
        self.at = np.array([0.0, low, z + gap])
        self.x = np.array([1.0, 0, 0])
        self.up = L.unit(np.array([0, 1.0, lean]))
        self.out = L.unit(np.array([0, -lean, 1.0]))

    def __call__(self, x, y, z=0.0):
        return self.at + self.x * x + self.up * y + self.out * z

    def local(self, P):
        q = np.asarray(P, float) - self.at
        return q @ self.x, q @ self.up, q @ self.out


def box(bag, mat, at, half, axes, bevel=0.0):
    """Planche ou caisse : at, le centre ; half : demi-dimensions ; axes : (x, y, z) ; bevel : arêtes
    cassées de la face z (m)."""
    x, y, z = (np.asarray(a, float) for a in axes)
    a, b, c = half
    at = np.asarray(at, float)
    rings = [(a, b, -c), (a, b, c - bevel)] + ([(a - bevel, b - bevel, c)] if bevel else [])
    P = np.array([[at + x * sx * i + y * sy * j + z * k for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, j, k in rings])
    V = np.array([0, 2 * a, 2 * (a + b), 4 * a + 2 * b, 4 * (a + b)])
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
    bag.grid(mat, P, S, V, closed=True, caps=True)


def crochets(bag, q, wide=0.165, tall=0.66, shelf=0.24, bars=(0.05, 0.26, 0.48), wood='bois_crochet', cord='corde', seed=1):
    """Crochets de portage : deux montants de frêne courbés, des barreaux liés, une tablette à l'arrière."""
    for s in (-1, 1):
        O.stick(bag, wood, [q(s * wide * 1.04, -0.06, 0.004), q(s * wide, 0.16, 0.0), q(s * wide * 0.96, 0.42, 0.002), q(s * wide * 0.92, tall, 0.010), q(s * wide * 0.96, tall + 0.055, 0.034)], 0.0125, 0.0095, knots=4, sides=7, seed=seed + s, n=12)
        L.tube(bag, wood, [q(s * wide, 0.0, -0.006), q(s * wide, -0.004, shelf * 0.6), q(s * wide * 0.98, 0.010, shelf + 0.012)], [0.0115, 0.0105, 0.0085], 7, n=5)
        L.tube(bag, wood, [q(s * wide, 0.150, 0.002), q(s * wide, 0.070, shelf * 0.40), q(s * wide, 0.002, shelf * 0.74)], 0.0070, 6, n=4)
    for y in bars:
        k = 1 - 0.08 * y / tall
        L.tube(bag, wood, [q(-wide * k - 0.022, y, -0.004), q(wide * k + 0.022, y, -0.004)], 0.0085, 6)
        for s in (-1, 1):
            lash(bag, cord, q(s * wide * k, y, -0.002), q.up, 0.0165)
    for z in np.linspace(0.045, shelf - 0.012, 4):
        L.tube(bag, wood, [q(-wide - 0.012, 0.013, z), q(wide + 0.012, 0.013, z)], 0.0075, 5)


def lash(bag, mat, at, axis, r, turns=3, cord=0.0042):
    """Ligature : quelques tours de corde serrés autour d'un joint."""
    a = L.unit(np.asarray(axis, float))
    prof = [(r * 0.80, -turns * cord)]
    for k in range(turns):
        y = (k - (turns - 1) / 2) * 2 * cord
        prof += [(r + cord * 0.7, y)]
    O.lathe(bag, mat, at, a, prof + [(r * 0.80, turns * cord)], 7)


def straps(h, env, q, mat='cuir_bretelle', x=0.108, high=0.36, low=0.02, width=0.026, side=0.125, name='bretelles'):
    """Deux sangles : du haut de la charge, par-dessus l'épaule, sous le bras, jusqu'au bas de la charge."""
    bag = L.Kitbag()
    for s in (-1, 1):
        way = [q(s * x * 0.95, high, -0.010), env.top(s * x, 0.045), env.top(s * x * 0.98, -0.045), env.front(s * x * 0.95, 1.330), env.front(s * x * 1.02, 1.200), env.around(1.095, s * 1.20), env.around(1.050, s * 2.15), q(s * side, low, -0.006)]
        K.strap(bag, mat, env, np.array([v for v in way if v is not None]), width, 0.0045, 0.003, 36, smooth=4)
        lash(bag, mat, q(s * side, low - 0.004, -0.004), q.up, 0.0175, 2, 0.0050)                    # nouée au montant
    h.add('torse', bag, name, 50)


def bundle(bag, mat, a, b, r=0.042, cord='corde', ties=(0.22, 0.78), squash=0.86, sides=12, up=(0, 1, 0)):
    """Étoffe roulée de a à b, serrée par des liens. Tuile : S le long du rouleau."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ln = np.linalg.norm(b - a)
    way = (b - a) / ln
    wob = lambda t, k: np.hypot(np.cos(t), squash * np.sin(t)) * (1 + 0.035 * np.sin(3 * t + k * 0.7))
    tight = lambda f: r * (1 - 0.16 * sum(math.exp(-((f - t) * ln / 0.014) ** 2) for t in ties))
    prof = [(0.0005, 0.010), (r * 0.42, 0.006), (r * 0.50, 0.0), (r * 0.94, 0.0)] + [(tight(f), f * ln) for f in np.linspace(0.03, 0.97, 11)] + [(r * 0.94, ln), (r * 0.50, ln), (r * 0.42, ln - 0.006), (0.0005, ln - 0.010)]
    O.lathe(bag, mat, a, way, prof, sides, tuple(up), wobble=wob)
    for t in ties:
        c = a + way * ln * t
        x, y, z = O.basis(way, up)
        K.closed_tube(bag, cord, [c + (y * math.cos(q) + z * math.sin(q) * squash) * (r * 0.90 + 0.0015) for q in np.linspace(0, math.tau, 14, endpoint=False)], 0.0036, 5, tuple(way), ref=K.CORD)


# --- Cages et oiseaux ----------------------------------------------------------------

def cage(bag, at, up=(0, 1, 0), r=0.120, tall=0.22, rods=16, dome=0.42, wire='osier_cage', base='bois_cage', ring=True, squash=1.0, perch=0.34, turn=0.0, mid=0.5, gauge=0.0023, fine=1.0):
    """Cage d'osier : plateau tourné, brins droits puis réunis en dôme, deux cercles, un perchoir et un
    anneau. at : milieu du dessous ; fine : part des facettes gardées (petite cage). Rend le milieu du
    perchoir et le haut de l'anneau."""
    few = lambda n, low: max(int(round(n * fine)), low)
    a, u, w = O.basis(up)
    at = np.asarray(at, float)
    O.lathe(bag, base, at, a, [(0.0005, 0.0), (r * 1.02, 0.0), (r * 1.05, 0.004), (r * 1.05, 0.013), (r * 1.0, 0.018), (0.0005, 0.016)], few(18, 9), tuple(u), wobble=lambda t, k: np.hypot(np.cos(t), squash * np.sin(t)))
    side = tall * (1 - dome)
    ax = lambda q: u * math.cos(q) + w * math.sin(q) * squash
    for i in range(rods):
        d = ax(i / rods * math.tau + turn)
        L.tube(bag, wire, [at + a * 0.014 + d * r * 0.99, at + a * side * 0.55 + d * r * 1.03, at + a * side + d * r, at + a * (side + (tall - side) * 0.62) + d * r * 0.74, at + a * tall + d * r * 0.10], gauge, 3, n=few(7, 5))
    for y, k in ((side * mid, 1.035), (side, 1.012)):
        K.closed_tube(bag, wire, [at + a * y + ax(q) * r * k for q in np.linspace(0, math.tau, few(20, 11), endpoint=False)], gauge * 1.35, 3 if fine < 1 else 4, tuple(a))
    O.lathe(bag, base, at + a * (tall - 0.004), a, [(r * 0.13, 0.0), (r * 0.16, 0.005), (r * 0.10, 0.011), (0.0005, 0.013)], 8)
    top = at + a * (tall + 0.022)
    if ring:
        K.closed_tube(bag, 'metal_anneau', [top + (a * math.sin(q) + u * math.cos(q)) * 0.0135 for q in np.linspace(0, math.tau, 10, endpoint=False)], 0.0022, 4, tuple(w))
    y = tall * perch
    L.tube(bag, base, [at + a * y - ax(turn + 0.4) * r * 0.98, at + a * y + ax(turn + 0.4) * r * 0.98], 0.0034, 5)
    return at + a * (y + 0.0034), top + a * 0.0135


HAUT = 0.285                                                                     # du corps aux pattes
OISEAUX = {
    'rouge_gorge': dict(dos=(98, 80, 60), calotte=(100, 82, 62), face=(198, 92, 42), joue=(196, 92, 44), poitrine=(200, 92, 42), ventre=(202, 190, 166), aile=(86, 70, 54), barre=None),
    'mesange': dict(dos=(108, 118, 84), calotte=(72, 104, 128), face=(206, 200, 182), joue=(210, 204, 186), poitrine=(212, 178, 74), ventre=(214, 190, 104), aile=(70, 98, 122), barre=(208, 204, 190), trait=(42, 48, 58)),
    'chardonneret': dict(dos=(150, 112, 72), calotte=(40, 35, 32), face=(172, 46, 36), joue=(212, 200, 178), poitrine=(188, 154, 112), ventre=(210, 196, 172), aile=(40, 35, 33), barre=(220, 174, 54)),
    'bouvreuil': dict(dos=(106, 104, 104), calotte=(36, 33, 34), face=(38, 34, 34), joue=(192, 86, 66), poitrine=(192, 84, 64), ventre=(204, 176, 156), aile=(42, 40, 42), barre=(184, 178, 166)),
    'serin': dict(dos=(146, 132, 62), calotte=(200, 164, 58), face=(214, 176, 62), joue=(208, 170, 60), poitrine=(218, 180, 66), ventre=(218, 194, 112), aile=(98, 88, 56), barre=(196, 168, 78)),
}


def bird(h, piece, name, at, way=(0, 0, -1), kind='rouge_gorge', up=(0, 1, 0), size=0.145, tris=230, look=0.0, seed=1):
    """Petit oiseau perché : at, sous ses pattes ; way : où il regarde ; look : tête tournée (rad)."""
    s = 1.0
    p = lambda *c: np.array(c, float)
    f = L.Field(L.ticks(-0.24, 0.24, 0.017), L.ticks(-0.26, 0.38, 0.017), L.ticks(-0.36, 0.66, 0.017))
    f.path([p(0, -0.035, 0.20), p(0, -0.010, 0.06), p(0, 0.060, -0.08), p(0, 0.130, -0.13)], [0.085, 0.148, 0.150, 0.110], 0.03, 14)
    turn = np.array([[math.cos(look), 0, math.sin(look)], [0, 1, 0], [-math.sin(look), 0, math.cos(look)]])
    f.ell(p(0, 0.215, -0.185), (0.112, 0.112, 0.118), 0.05)
    f.path([p(0, -0.030, 0.18), p(0, -0.075, 0.36), p(0, -0.115, 0.58)], [0.060, 0.056, 0.050], 0.02, 10, flat=((0, 1, 0.2), 0.30))
    f.path([p(s * 0.125, 0.075, -0.05), p(s * 0.135, 0.005, 0.12), p(s * 0.070, -0.055, 0.34)], [0.072, 0.080, 0.022], 0.008, 12, flat=((1, 0.1, 0), 0.34), both=True)
    mat = 'plume_' + name
    ob = f.object('oiseau_' + name, mat, tris)
    at = np.asarray(at, float)
    R = L.aim(way, up)
    base = at + R @ np.array([0, HAUT * size, 0])
    L.place(ob, base, scale=size, matrix=R)
    h.pieces.setdefault(piece, []).append(ob)
    bag = L.Kitbag()
    q = lambda *c: base + R @ (np.array(c, float) * size)
    head = lambda *c: base + R @ ((turn @ (np.array(c, float) - p(0, 0.215, -0.185)) + p(0, 0.215, -0.185)) * size)
    L.tube(bag, 'corne_bec', [head(0, 0.212, -0.285), head(0, 0.206, -0.335), head(0, 0.196, -0.378)], np.array([0.034, 0.020, 0.003]) * size, 5)
    for e in (-1, 1):
        L.tube(bag, 'corne_bec', [q(e * 0.052, -0.110, 0.020), q(e * 0.056, -0.200, 0.028), q(e * 0.056, -0.275, 0.0)], np.array([0.013, 0.010, 0.011]) * size, 4)
        for x, z in ((-0.045, -0.075), (0.0, -0.095), (0.045, -0.075), (0.0, 0.070)):
            L.tube(bag, 'corne_bec', [q(e * 0.056, -0.274, 0.0), q(e * 0.056 + x, -0.279, z)], np.array([0.011, 0.005]) * size, 3)
    h.add(piece, bag, 'pattes_' + name, 60)
    k = {n: (np.asarray(c, F) if c is not None else None) for n, c in {'barre': None, 'trait': None, **OISEAUX[kind]}.items()}

    def paint(t):
        v = ((t.P - base.astype(F)) @ R.astype(F)) / F(size)
        x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        w = (v - p(0, 0.215, -0.185).astype(F)) @ turn.astype(F)                  # repère de la tête
        hx, hy, hz = np.abs(w[:, 0]), w[:, 1], w[:, 2]
        n = L.pmap(lambda a: L.fbm(a * F(14), 1.0, 3, seed), v.astype(F))
        ny = np.clip(t.N @ R[:, 1].astype(F), -1, 1)
        c = L.mix(k['ventre'], k['dos'], L.step(-0.05, 0.25, ny + 0.10 * n + 0.6 * z * (z > 0)))
        c = L.mix(c, k['poitrine'], L.step(0.03, -0.05, z + 0.05 * n) * L.step(-0.10, -0.02, y + 0.05 * n) * L.step(0.55, 0.20, ny))
        c = L.mix(c, k['aile'], L.step(0.108, 0.122, x + 0.010 * n) * (z > -0.10) * (y < 0.16))
        far = np.hypot((z - 0.02) * 0.8 + (y - 0.03) * 0.4, 0.0 * z)
        if k['barre'] is not None:
            c = L.mix(c, k['barre'], L.step(0.024, 0.014, np.abs(far - 0.018)) * (x > 0.110))
        quill = np.sin((z * 0.55 - y) * 150)
        c = c * (1 + 0.16 * np.where((x > 0.105) & (z > 0.02), quill, 0))[:, None]                 # rémiges
        c = L.mix(c, k['aile'], L.step(0.26, 0.32, z) * (0.75 + 0.25 * np.sin(v[:, 0] * 190)))
        on = L.step(0.150, 0.125, np.sqrt(hx ** 2 + hy ** 2 + hz ** 2) + 0.012 * n) * (z < 0.02)
        head_ = L.mix(k['joue'], k['dos'], L.step(-0.005, 0.030, hz + 0.010 * n))                    # la joue s'arrête derrière l'œil
        head_ = L.mix(head_, k['calotte'], L.step(0.026, 0.046, hy + 0.10 * hz + 0.010 * n))
        head_ = L.mix(head_, k['face'], L.step(-0.050, -0.072, hz + 0.008 * n) * L.step(0.085, 0.055, hy))
        if k['trait'] is not None:
            head_ = L.mix(head_, k['trait'], L.step(0.016, 0.008, np.abs(hy - 0.012)) * (hz < 0.06))
        c = L.mix(c, head_, on)
        c = c * (0.93 + 0.14 * L.pmap(lambda a: L.gnoise(a * np.array([70, 60, 26], F), seed + 3), v.astype(F)))[:, None]
        eye = np.sqrt((hx - 0.093) ** 2 + (hy - 0.018) ** 2 + (hz + 0.060) ** 2)
        c = L.mix(c, (24, 20, 18), L.step(0.026, 0.021, eye))
        c = L.mix(c, (236, 232, 222), L.step(0.0090, 0.0060, np.sqrt((hx - 0.098) ** 2 + (hy - 0.030) ** 2 + (hz + 0.068) ** 2)))
        return c, np.zeros(len(t), F)
    h.recipes[mat] = paint
    h.dense[mat] = 1.7
    h.recipes.setdefault('corne_bec', lambda t: M.ivory(t, (70, 54, 40), (122, 96, 66), 5))


def plumage(bag, mat, cloth, rows, gap=0.030, length=0.075, width=0.034, lift=0.004, seed=1, skip=None, variants=2):
    """Rangs de plumes couchées sur une étoffe, du bas vers le haut. rows : hauteurs des rangs ; skip :
    fonction (point) des places laissées nues."""
    rnd = np.random.default_rng(seed)
    P, N = cloth.P, cloth.N
    for j, y in enumerate(rows):
        i = cloth.row(y)
        ring, nor = P[i], N[i]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1))])
        count = max(int(s[-1] / gap), 4)
        low = P[min(i + 4, len(P) - 1)] - ring
        for d in (np.arange(count) + 0.5 * (j % 2) + rnd.uniform(-0.16, 0.16, count)) / count * s[-1]:
            c = int(np.searchsorted(s, d % s[-1], side='right') - 1) % len(ring)
            p, n = ring[c], L.unit(nor[c] + [0, 0.25, 0])
            if skip is not None and skip(p):
                continue
            w = L.unit(L.unit(low[c]) + rnd.normal(0, 0.10, 3))
            w = L.unit(w - n * (w @ n) * 0.8)
            side = np.cross(w, n)
            ln, wd = length * rnd.uniform(0.85, 1.15), width * rnd.uniform(0.88, 1.12)
            up = lift + 0.0016 * rnd.random()
            G = []
            for t, k, z in ((0.0, 0.30, 0.0), (0.45, 1.0, 0.0050), (0.80, 0.86, 0.0060), (1.0, 0.16, 0.0030)):
                m = p + w * ln * t + n * (up + z)
                G.append([m - side * wd * 0.5 * k - n * 0.0030 * k, m, m + side * wd * 0.5 * k - n * 0.0030 * k])
            bag.grid(mat, np.array(G), np.array([0.05, 0.45, 0.80, 1.0]) + float(rnd.integers(0, variants)) * 100.0, np.array([0.0, 0.5, 1.0]))


# --- Chaudronnerie -------------------------------------------------------------------

def cauldron(bag, at, up=(0, 1, 0), r=0.150, tall=0.200, mat='metal_chaudron', side=(1, 0, 0), bail=True, legs=True):
    """Chaudron ventru : trois pieds, deux oreilles, une anse. at : le fond."""
    a, u, w = O.basis(up, side)
    at = np.asarray(at, float)
    prof = [(0.0005, 0.0), (0.45, 0.010), (0.80, 0.16), (0.98, 0.42), (1.0, 0.56), (0.90, 0.78), (0.84, 0.88), (0.93, 0.98), (0.95, 1.0), (0.89, 1.0), (0.79, 0.88), (0.86, 0.66), (0.80, 0.30), (0.0005, 0.12)]
    O.lathe(bag, mat, at, a, [(max(x * r, 0.0005), y * tall) for x, y in prof], 20, tuple(u))
    if legs:
        for q in (0.4, 2.5, 4.6):
            d = u * math.cos(q) + w * math.sin(q)
            L.tube(bag, mat, [at + d * r * 0.62 + a * tall * 0.10, at + d * r * 0.72 - a * 0.020, at + d * r * 0.76 - a * 0.040], [0.0120, 0.0090, 0.0080], 6)
    if bail:
        rim = at + a * tall * 0.93
        for s in (-1, 1):
            K.closed_tube(bag, mat, [rim + u * s * (r * 0.93 + 0.004) + (u * s * math.cos(b) + a * math.sin(b)) * 0.012 for b in np.linspace(0, math.tau, 9, endpoint=False)], 0.0040, 5, tuple(w))
        L.tube(bag, 'metal_fer', [rim + (u * math.cos(b) * (r * 0.93 + 0.012) + a * math.sin(b) * r * 0.92 + w * math.sin(b) * r * 0.30) for b in np.linspace(0, math.pi, 13)], 0.0042, 5)


def pan(bag, at, face, handle, r=0.095, deep=0.034, long=0.190, mat='metal_cuivre', inner='metal_etain', bar='metal_fer', sides=20):
    """Poêle ou casserole : at, le milieu du fond ; face : où regarde l'ouverture ; handle : le manche."""
    a = L.unit(np.asarray(face, float))
    d = np.asarray(handle, float)
    d = L.unit(d - a * (d @ a))
    at = np.asarray(at, float)
    O.lathe(bag, mat, at, a, [(0.0005, 0.0), (r * 0.80, 0.0), (r * 0.90, 0.006), (r * 0.985, deep * 0.94), (r * 1.03, deep), (r * 1.03, deep + 0.0030)], sides, tuple(d))
    O.lathe(bag, inner, at, a, [(r * 1.03, deep + 0.0030), (r * 0.965, deep + 0.0020), (r * 0.87, 0.0085), (r * 0.78, 0.0036), (0.0005, 0.0036)], sides, tuple(d))
    p = at + a * deep * 0.86
    J.section(bag, bar, [p + d * r * 0.93, p + d * (r + 0.030) + a * 0.006, p + d * (r + long * 0.55) + a * 0.012, p + d * (r + long * 0.92) + a * 0.010, p + d * (r + long) + a * 0.010], [0.0120, 0.0080, 0.0085, 0.0110, 0.0040], [0.0045, 0.0032, 0.0032, 0.0032, 0.0030], a, 8, power=3.0)
    for s in (-1, 1):
        K.dome(bag, bar, p + d * (r * 0.92) + np.cross(a, d) * s * 0.0070 - d * 0.0005 + a * 0.004, a * 0.3 - d, 0.0032, 0.6, 6, 2)
    return p + d * (r + long)


def ladle(bag, at, way, front, long=0.250, r=0.030, mat='metal_etain'):
    """Louche pendue par son crochet : at, le crochet ; way : vers la cuillère ; front : son creux."""
    w, n = L.unit(np.asarray(way, float)), np.asarray(front, float)
    n = L.unit(n - w * (n @ w))
    at = np.asarray(at, float)
    e = at + w * long
    L.tube(bag, mat, [at - n * 0.014 + w * 0.010, at - w * 0.006 - n * 0.006, at, at + w * 0.030, at + w * long * 0.7, e - n * 0.004], [0.0026, 0.0030, 0.0034, 0.0040, 0.0036, 0.0046], 5, n=12)
    c = e + w * r * 0.7
    O.lathe(bag, mat, c - n * r * 0.55, n, [(0.0005, 0.0), (r * 0.62, 0.004), (r * 0.94, r * 0.42), (r, r * 0.74), (r * 0.90, r * 0.72), (r * 0.60, r * 0.22), (0.0005, r * 0.16)], 11, tuple(w))


def kettle(bag, at, up=(0, 1, 0), side=(1, 0, 0), r=0.080, mat='metal_cuivre'):
    """Bouilloire ventrue : couvercle, bec en col de cygne et anse."""
    a, u, w = O.basis(up, side)
    at = np.asarray(at, float)
    O.lathe(bag, mat, at, a, [(0.0005, 0.0), (r * 0.86, 0.0), (r * 0.94, 0.006), (r, r * 0.34), (r * 0.95, r * 0.66), (r * 0.74, r * 0.98), (r * 0.52, r * 1.14), (r * 0.54, r * 1.19), (r * 0.48, r * 1.22), (r * 0.30, r * 1.32), (r * 0.08, r * 1.37), (r * 0.07, r * 1.43), (r * 0.13, r * 1.50), (r * 0.09, r * 1.57), (0.0005, r * 1.58)], 18, tuple(u))
    L.tube(bag, mat, [at + a * r * 0.30 + u * r * 0.86, at + a * r * 0.42 + u * r * 1.24, at + a * r * 0.86 + u * r * 1.42, at + a * r * 1.14 + u * r * 1.66], [r * 0.24, r * 0.17, r * 0.115, r * 0.085], 8, n=9)
    L.tube(bag, 'metal_fer', [at + a * r * 1.02 + u * r * 0.66, at + a * r * 1.60 + u * r * 0.60, at + a * r * 1.98, at + a * r * 1.60 - u * r * 0.60, at + a * r * 1.02 - u * r * 0.66], 0.0042, 5, n=12)
    return at + a * r * 1.98


def soot(paint, amount=0.7, seed=4, freq=9.0, color=(30, 27, 26)):
    """Noir de fumée sur un métal."""
    def out(t):
        c, h = paint(t)
        n = Mt.noise(t, freq, 4, seed)
        return L.mix(c, color, np.clip(L.step(-0.35, 0.45, n) * amount, 0, 1)), h
    return out


def hammered(paint, cell=0.011, deep=0.0005, seed=2):
    """Coups de marteau sur du cuivre ou du laiton battu."""
    def out(t):
        c, h = paint(t)
        d, e, k = L.pmap(lambda p: L.cells(p, 1.0 / cell, seed), t.P)
        dent = np.clip(1 - d * 1.5, 0, 1)
        return c * (0.88 + 0.20 * dent + 0.08 * (k - 0.5))[:, None], (h - deep * dent).astype(F)
    return out


# --- Herboristerie -------------------------------------------------------------------

def vial(bag, at, up=(0, 1, 0), r=0.014, tall=0.060, glass='verre_fiole', cork='bois_bouchon', neck=0.44, sides=10):
    """Fiole : panse, col, bouchon de liège. La liqueur est peinte (voir glass)."""
    a = L.unit(np.asarray(up, float))
    at = np.asarray(at, float)
    O.lathe(bag, glass, at, a, [(0.0005, 0.0), (r * 0.80, 0.0), (r, tall * 0.07), (r, tall * 0.55), (r * 0.80, tall * 0.68), (r * neck, tall * 0.76), (r * neck, tall * 0.94), (r * (neck + 0.14), tall * 0.97), (r * (neck + 0.12), tall)], sides)
    O.lathe(bag, cork, at + a * tall * 0.985, a, [(r * neck, 0.0), (r * neck * 1.02, tall * 0.10), (r * neck * 0.9, tall * 0.13), (0.0005, tall * 0.135)], 7)


def glass(liquor, level=0.62, clear=(156, 168, 160), glow=0.0):
    """Verre et sa liqueur : S monte le long de la fiole (rapporté à sa hauteur), V fait le tour."""
    def paint(t):
        s = t.S / max(float(t.S.max()), 1e-6)
        lo = np.asarray(liquor, F)
        c = L.mix(lo * 0.62, lo * 1.12, np.clip(s / level, 0, 1))
        c = L.mix(c, clear, L.step(level - 0.015, level + 0.015, s))
        c = L.mix(c, np.minimum(lo * 1.45 + 20, 255), L.step(0.020, 0.006, np.abs(s - level)))
        v = t.V / max(float(t.V.max()), 1e-6)
        shine = L.step(0.055, 0.020, np.abs(((v * 2) % 1) - 0.30)) * (s > 0.12) * (s < 0.70)
        return L.mix(c, (236, 240, 232), shine * 0.75), np.zeros(len(t), F)
    return paint


def cabinet(bag, q, wide=0.180, tall=0.44, deep=0.150, cols=3, rows=4, wood='bois_armoire', front='bois_tiroir', knob='ivoire_bouton', y0=0.02, z0=0.01):
    """Petite armoire à tiroirs, dos au porteur : ses tiroirs regardent vers l'arrière. Rend la fonction
    des places (x, y, z) dans son repère et les milieux des tiroirs."""
    ax = (q.x, q.up, q.out)
    c = q(0, y0 + tall / 2, z0 + deep / 2)
    box(bag, wood, c, (wide, tall / 2, deep / 2), ax)
    for y, g, d in ((y0 + 0.008, 0.012, 0.012), (y0 + tall - 0.006, 0.014, 0.016)):                     # plinthe et corniche
        box(bag, wood, q(0, y, z0 + deep / 2 + 0.003), (wide + g, d, deep / 2 + g), ax, bevel=0.007)
    a, b = (wide * 2 - 0.030) / cols, (tall - 0.060) / rows
    places = []
    for i in range(cols):
        for j in range(rows):
            x, y = -wide + 0.015 + a * (i + 0.5), y0 + 0.030 + b * (j + 0.5)
            box(bag, front, q(x, y, z0 + deep + 0.002), (a / 2 - 0.004, b / 2 - 0.004, 0.006), ax, bevel=0.004)
            O.lathe(bag, knob, q(x, y - b * 0.20, z0 + deep + 0.007), q.out, [(0.0032, 0.0), (0.0030, 0.005), (0.0066, 0.008), (0.0070, 0.012), (0.0005, 0.0165)], 6)
            places.append((x, y, a / 2 - 0.004, b / 2 - 0.004))
    return places


def herbs(bag, at, down=(0, -1, 0), kind='lavande', long=0.170, stems=11, r=0.020, seed=1, tie='corde'):
    """Bouquet d'herbes séchées, pendu la tête en bas : tiges liées, feuilles et fleurs.
    kind : lavande, achillee, sauge, pavot."""
    rnd = np.random.default_rng(seed)
    d = L.unit(np.asarray(down, float))
    u = L.unit(np.cross(d, (0.3, 0.1, 1.0)))
    w = np.cross(d, u)
    at = np.asarray(at, float)
    leaf = 'feuille_' + kind
    for i in range(stems):
        a, m = i * 2.4, math.sqrt((i + 0.5) / stems)
        o = u * math.cos(a) + w * math.sin(a)
        ln = long * rnd.uniform(0.80, 1.08)
        b, e = at - d * 0.030 + o * r * 0.35 * m, at + d * ln + o * r * 2.1 * m
        mid = (b + e) / 2 + o * r * 0.25
        L.tube(bag, 'tige_seche', [b, mid, e], [0.0017, 0.0016, 0.0011], 3)
        if kind == 'lavande':
            for k in range(3):
                O.lathe(bag, 'fleur_lavande', e + L.unit(e - mid) * (k * 0.0115 - 0.020), L.unit(e - mid), [(0.0012, 0.0), (0.0050 - 0.0007 * k, 0.0040), (0.0012, 0.0100)], 4)
        elif kind == 'achillee':
            O.lathe(bag, 'fleur_achillee', e, L.unit(e - mid), [(0.0012, -0.012), (0.0120, -0.002), (0.0150, 0.002), (0.0100, 0.0065), (0.0005, 0.0080)], 8)
        elif kind == 'pavot':
            O.lathe(bag, 'fleur_pavot', e, L.unit(e - mid), [(0.0015, -0.006), (0.0092, 0.005), (0.0040, 0.0160), (0.0084, 0.0175), (0.0005, 0.0190)], 7)
        if kind != 'lavande' and kind != 'pavot' or i % 2 == 0:
            for k in range(4 if kind == 'sauge' else 2):
                t = rnd.uniform(0.30, 0.92)
                p = b * (1 - t) ** 2 + mid * 2 * t * (1 - t) + e * t * t
                s = L.unit(o * rnd.uniform(0.3, 1.0) + np.cross(o, d) * rnd.normal(0, 0.8) + d * 0.8)
                big = (0.042, 0.017) if kind == 'sauge' else (0.030, 0.007)
                K.leaf(bag, leaf, p, s, o + 0.2 * rnd.normal(0, 1, 3), big[0] * rnd.uniform(0.8, 1.2), big[1], bend=rnd.uniform(0.0, 0.5))
    lash(bag, tie, at + d * 0.004, d, r * 0.36, 3, 0.0030)
    L.tube(bag, tie, [at - d * 0.004, at - d * 0.045], 0.0019, 4)


def mortar(bag, at, up=(0, 1, 0), way=(0.3, 0, -1), r=0.040, tall=0.066, mat='pierre_mortier', wood='bois_pilon'):
    """Mortier de pierre et son pilon."""
    a = L.unit(np.asarray(up, float))
    at = np.asarray(at, float)
    O.lathe(bag, mat, at, a, [(0.0005, 0.0), (r * 0.80, 0.0), (r * 0.82, tall * 0.10), (r * 0.62, tall * 0.20), (r * 0.78, tall * 0.42), (r * 0.97, tall * 0.78), (r * 1.06, tall * 0.94), (r * 1.04, tall), (r * 0.84, tall), (r * 0.74, tall * 0.72), (0.0005, tall * 0.42)], 14)
    d = L.unit(a + L.unit(np.asarray(way, float)) * 0.45)
    p = at + a * tall * 0.62
    O.lathe(bag, wood, p, d, [(0.0005, -0.012), (0.0110, -0.006), (0.0125, 0.004), (0.0080, 0.022), (0.0070, 0.050), (0.0098, 0.076), (0.0088, 0.086), (0.0005, 0.090)], 8)


def paints(h, *more):
    """Peintures communes aux trois colporteurs."""
    h.recipes['bois_crochet'] = lambda t: M.timber(t, (94, 66, 44), (158, 120, 80), 6, axis=1, rings=70, crack=0.3)
    h.recipes['bois_cage'] = lambda t: M.timber(t, (86, 58, 38), (150, 108, 70), 5, axis=0, rings=60, crack=0.2)
    h.recipes['osier_cage'] = lambda t: (L.mix((112, 80, 46), (184, 144, 92), np.clip(0.5 + 0.6 * Mt.noise(t, 60, 3, 3), 0, 1)), np.zeros(len(t), F))
    h.recipes['metal_anneau'] = lambda t: Mt.metal(t, (78, 72, 64), (150, 142, 128), 4)
    h.recipes['metal_fer'] = lambda t: Mt.metal(t, (52, 48, 45), (112, 106, 98), 5)
    h.recipes['metal_etain'] = lambda t: Mt.metal(t, (96, 92, 84), (184, 176, 160), 6, tarnish=(74, 70, 62), amount=0.35)
    h.recipes['metal_cuivre'] = hammered(lambda t: Mt.metal(t, (112, 56, 32), (216, 126, 78), 7, tarnish=(70, 44, 34), amount=0.35))
    h.recipes['metal_chaudron'] = soot(hammered(lambda t: Mt.metal(t, (56, 52, 49), (122, 114, 104), 8), 0.018), 0.55)
    h.recipes['bois_bouchon'] = lambda t: M.timber(t, (106, 74, 48), (170, 126, 82), 5, axis=1, rings=200, crack=0.2)
    h.dense['metal_cuivre'] = 1.3
    h.cord_swatch('corde', (86, 66, 42), (168, 136, 92))


def collar_swatch():
    """Plumes mêlées du collet de l'oiseleur : oie grise, faisan barré, canard, perdrix."""
    import coiffes as Q
    import opus_peinture as T
    tiles = [Q.feather_tile((92, 86, 78), (146, 138, 124), seed=3), Q.feather_tile((96, 62, 38), (164, 118, 72), seed=8, bars=5.0, bar=(46, 34, 28)),
             Q.feather_tile((70, 72, 70), (112, 114, 108), seed=13, bars=3.0, bar=(44, 44, 44)), Q.feather_tile((120, 98, 72), (178, 154, 118), seed=18)]

    class Plume(T.Swatch):
        def recipe(self, t):
            c = np.zeros((len(t), 3), F)
            for k in np.unique(t.K):
                m = np.nonzero(t.K == k)[0]
                c[m] = tiles[int(k) % len(tiles)](t.V[m], t.S[m])
            return c, np.zeros(len(t), F)
    return Plume(None, 0.082, 0.040, 1.8, unit=True, variants=4, shade=1.0)


def herb_paints(h):
    """Couleurs des herbes séchées."""
    plain = lambda dark, light, freq=120, seed=3: (lambda t: (L.mix(dark, light, np.clip(0.5 + 0.7 * Mt.noise(t, freq, 3, seed), 0, 1)), np.zeros(len(t), F)))
    h.recipes['tige_seche'] = plain((86, 82, 50), (132, 122, 74))
    h.recipes['fleur_lavande'] = plain((78, 60, 92), (134, 108, 142), 260)
    h.recipes['fleur_achillee'] = plain((150, 128, 78), (208, 188, 128), 300)
    h.recipes['fleur_pavot'] = plain((104, 100, 74), (158, 146, 104), 200)

    def leaf_(dark, light):
        def paint(t):
            c = L.mix(dark, light, np.clip(0.45 + 0.7 * Mt.noise(t, 90, 3, 5), 0, 1))
            return c, np.zeros(len(t), F)
        return paint
    h.recipes['feuille_sauge'] = leaf_((82, 92, 68), (132, 140, 106))
    h.recipes['feuille_achillee'] = leaf_((84, 88, 50), (128, 126, 74))
    h.recipes['feuille_lavande'] = leaf_((94, 100, 78), (134, 138, 106))
    h.recipes['feuille_pavot'] = leaf_((92, 90, 58), (136, 128, 80))


def drawer_paint(q, places, wood=((92, 56, 34), (164, 110, 68)), paper=(204, 190, 154), ink=(66, 48, 38)):
    """Façades des tiroirs : bois ciré, et sur chacune une étiquette avec le dessin de la plante."""
    centres = np.array([(x, y) for x, y, _, _ in places])

    def paint(t):
        c, hh = M.timber(t, *wood, 6, axis=0, rings=80, crack=0.15)
        x, y, z = q.local(t.P)
        d = (x[:, None] - centres[:, 0]) ** 2 + (y[:, None] - centres[:, 1]) ** 2
        i = d.argmin(1)
        a, b = x - centres[i, 0], y - centres[i, 1] - 0.012
        on = (t.N @ q.out.astype(F)) > 0.6
        label = L.step(0.0205, 0.0195, np.abs(a)) * L.step(0.0135, 0.0125, np.abs(b)) * on
        stem = L.step(0.0010, 0.0004, np.abs(a - 0.002 * np.sin(b * 300 + i))) * (np.abs(b) < 0.0095)
        n = 3 + i % 3
        s = (b + 0.0095) / 0.019 * n
        side = np.where(np.floor(s) % 2 == 0, 1.0, -1.0)
        f = s % 1
        leaf = L.step(1.0, 0.75, np.hypot((a * side - 0.0052) / 0.0050, (f - 0.55) / 0.40)) * (np.abs(b) < 0.0100)
        bloom = L.step(0.0030, 0.0022, np.hypot(a, b - 0.0085)) * (i % 2 == 0)
        p = L.mix(paper, (170, 150, 112), np.clip(0.35 * Mt.noise(t, 120, 3, 4) + 0.2, 0, 1))
        p = L.mix(p, ink, np.maximum(stem, leaf * 0.75))
        p = L.mix(p, np.where((i % 4 < 2)[:, None], np.array((150, 62, 48), F), np.array((92, 74, 118), F)), bloom)
        return L.mix(c, p, label), hh * (1 - label)
    return paint
