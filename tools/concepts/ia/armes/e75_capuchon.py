"""75. Le capuchon, la pèlerine et le sac du joueur : trois façons, montées sur les corps de l'élément 73. La silhouette ne change pas
(bonnet pointu à longue queue, pèlerine aux bords découpés, sac et couverture au dos) : c'est elle qui distingue un joueur d'un habitant.
Bonnet et pèlerine sont gris dans l'image, teintés par le jeu (chaperon et parements).
python e75_capuchon.py <dossier> <choix>[h|f] [brouillon] ; 75-<choix>h.glb : le joueur entier, le bonnet (« capuchon », avec la tête), la
pèlerine et le sac (« pelerine », « sac », avec le buste) dans des pièces à part. Le haut des manches y est aplati sous la pèlerine."""
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import e73_voyageur as E73  # noqa: E402
import tetes as TT  # noqa: E402
from voyageur import *  # noqa: E402,F401,F403
from e73_voyageur import *  # noqa: E402,F401,F403
import colportage as CP  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

QUEUE = [(88, -54, 60), (112, -96, 41), (106, -140, 28), (70, -170, 21.5), (14, -183, 18), (-56, -186, 15.5), (-124, -184, 13), (-176, -190, 9)]      # le bonnet du jeu : (haut, avant, rayon) en mm


def bonnet(h, mat, bord, queue=QUEUE, ouverture=(63.0, 100.0, -17.0), epais=10.0, bas=-160.0, tris=2500, seed=1, plis=1.0, r_bord=0.0058, couture=None):
    """Le bonnet pointu et sa queue, d'un seul tenant. Rend (volume, bord de l'ouverture)."""
    hd = h.head
    k = hd.scale / 1000.0
    s = 0.0027 * h.step
    c = hd.at(0, 0, 0)
    y0 = hd.at(0, bas, 0)[1]
    loin = max(-z + r for _, z, r in queue) + 12
    f = L.Field(L.ticks(-(104 + epais) * k, (104 + epais) * k, s), L.ticks(min(y0 - 0.012, c[1] - 194 * k), c[1] + 158 * k, s), L.ticks(c[2] - 122 * k, c[2] + loin * k, s))
    f.ell(hd.at(0, 26, -22), np.array([84 + epais * 0.6, 100 + epais * 0.8, 106 + epais]) * k, 0.01)
    f.path(hd.pts([(0, -30, -26), (0, -95, -24), (0, bas, -20)]), np.array([84, 71, 82]) * k, 0.035, 20)
    f.path(hd.pts([(0, y, z) for y, z, _ in queue]), np.array([r for _, _, r in queue]) * k, 0.028, 44)
    w, haut, cy = ouverture
    fond = 6.0

    def bouche(X, Y, Z):
        P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
        x, y, fr = hd.local(P)
        low = np.clip((cy - y) / haut, 0, None)
        r = np.hypot(x / (w * (1 - 0.16 * np.clip(low, 0, 1.4))), (y - cy) / haut)
        d = np.maximum((r - 1) * min(w, haut) * 0.85, fond - fr)
        return (d * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
    rnd = np.random.default_rng(seed)
    for j in range(int(8 * plis)):                                          # plis tirés de l'arrière vers la gorge
        g = -1 if j % 2 else 1
        u = j / 8
        pts = [(g * (18 + 30 * u), 108 - 40 * u, -56 - 20 * u), (g * 78, 40 - 40 * u, -50), (g * 80, -40 - 20 * u, -14), (g * (56 - 10 * u), -118, 22 + 10 * u)]
        f.stroke(f.line(hd.pts(pts), 24), 0.014 + 0.004 * rnd.random(), 0.0027, 0.0021, 0.5, wobble=0.004, seed=seed + j)
    axe = L.spline(hd.pts([(0, y, z) for y, z, _ in queue]), 40)
    for j, i in enumerate((9, 13, 16, 20, 25, 31)):                         # la queue plisse où elle tombe
        t = L.unit(axe[i + 1] - axe[i - 1])
        f.stroke(TT.cercle(axe[i], t + np.array([0.25 * (-1) ** j, 0, 0.1]), float(np.interp(i, np.linspace(0, 39, len(queue)), [q[2] for q in queue])) * k * 0.98, 16)[1:12], 0.0065, 0.0026, 0.0014, 0.5, seed=seed + 20 + j)
    f.push(lambda P, N: (0.0014 * L.fbm(P, 26, 3, seed + 9)).astype(F))
    peau = hd.field

    def dessous(X_, Y_, Z_):                                                # jamais plus près de la peau que l'étoffe : un pli ne perce pas
        P = np.stack([a.ravel() for a in np.broadcast_arrays(X_, Y_, Z_)], 1)
        return (peau.value(P) - 0.0042).reshape(np.broadcast_shapes(X_.shape, Y_.shape, Z_.shape)).astype(F)
    f.shape(dessous, [max(a[0], b[0]) for a, b in zip(f.ax, peau.ax)], [min(a[-1], b[-1]) for a, b in zip(f.ax, peau.ax)], 0.004)
    rim = []
    for a in np.linspace(0.30, math.tau - 0.30, 44):
        x, y = w * math.sin(a), cy - haut * math.cos(a)
        x *= 1 - 0.16 * np.clip((cy - y) / haut, 0, 1.4)
        p = f.cast(hd.at(x * 1.02, y + (y - cy) * 0.02, 150), hd.at(0, 0, 0) - hd.at(0, 0, 100))
        if p is not None:
            rim.append(p)
    rim = np.array(rim)
    corps_ = f.copy()
    corps_.shape(bouche, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.004, 'cut')
    h.pieces.setdefault('capuchon', []).append(H.exposed(corps_, 'bonnet', mat, tris, lambda v: (peau.value(v) < -0.0030) | (v[:, 1] < y0 + 0.004) & (v[:, 2] < c[2] + 0.140 * k * 1000)))
    bag = L.Kitbag()
    L.tube(bag, bord, K.smooth_line(rim, 3), r_bord, 7)
    h.add('capuchon', bag, 'bonnet_ourlet', 80)
    f.queue = axe
    return f, rim


def etoffe_bonnet(clair, sombre, tissage, fil, seed, nap=0.35, piqure=170):
    """Le drap du bonnet : sa couture au milieu, du front à la pointe."""
    def peint(t):
        c, hh = Mt.cloth(t, gris(clair), gris(sombre), tissage, fil, wear=0.45, nap=nap, seed=seed)
        on = L.step(0.02, 0.05, t.P[:, 2]) + L.step(1.755, 1.775, t.P[:, 1])
        on = np.clip(on, 0, 1)
        d = t.P[:, 0]
        g = np.exp(-((d / 0.0020) ** 2)) * on
        c = c * (1 - 0.45 * g)[:, None]
        u = ((t.P[:, 1] - t.P[:, 2]) / 0.0105) % 1
        for x in (-0.0052, 0.0052):
            p = np.exp(-(((d - x) / 0.0011) ** 2)) * L.step(0.14, 0.24, u) * L.step(0.80, 0.70, u) * on
            c = L.mix(c, gris(piqure), p * 0.8)
        return c, (hh - 0.0010 * g).astype(F)
    return peint


def asseoir(h, axe, etoffe, height=0.055, gap=0.0035):
    """Le bas du bonnet se couche sur la pèlerine (comme Habitant.rest_on), sa queue exceptée : elle pend librement."""
    P_, N_ = etoffe.P.reshape(-1, 3), etoffe.N.reshape(-1, 3)
    arbre, queue = cKDTree(P_), cKDTree(L.spline(axe[8:], 80))
    its = [ob for ob in h.pieces['capuchon'] if ob.name.startswith('bonnet')]
    for ob in its:
        v = L.points(ob).astype(float)
        libre = L.step(0.026, 0.050, queue.query(v, workers=4)[0])
        low = v[libre > 0.5][:, 1].min() if (libre > 0.5).any() else v[:, 1].min()
        near = L.step(low + height, low, v[:, 1]) * libre
        _, i = arbre.query(v, workers=4)
        s = ((v - P_[i]) * N_[i]).sum(1)
        was = v.copy()
        v -= N_[i] * (np.maximum(s - gap, 0) * near)[:, None]
        L.set_points(ob, v.astype(F))
        maille.follow(ob, was)
    for ob in h.made(etoffe, 'torse'):
        maille.settle(ob, its, 0.0015)


def rentrer(h, rim, marge=0.002):
    """La barbe ne ressort pas au travers du bonnet : derrière le bord de l'ouverture, elle est dessous."""
    x0 = float(h.head.at(0, 0, 0)[0])
    cotes = []
    for s in (-1, 1):
        q = rim[(rim[:, 0] - x0) * s > 0]
        cotes.append(q[np.argsort(q[:, 1])])

    def devant(v):
        z = [np.interp(v[:, 1], q[:, 1], q[:, 2]) for q in cotes]
        return np.where(v[:, 0] < x0, z[0], z[1]) + marge - v[:, 2]
    for piece in ('tete', 'barbe', 'meches'):
        for ob in h.pieces.get(piece, []):
            if piece != 'tete' or 'barbe' in ob.name:
                maille.clip(ob, devant)
        if piece in h.pieces:
            h.pieces[piece] = [ob for ob in h.pieces[piece] if len(ob.data.polygons)]


CACHES = ('bretelles', 'laitons', 'cabillot', 'liens_bretelles')            # ce que la tenue porte sur la poitrine, et que la pèlerine recouvre


def sous_la_cape(h, pel, marge=0.007):
    """Bretelles et boutons s'arrêtent sous l'ourlet de la pèlerine : rien ne pointe au travers. Les ailerons de l'épaule s'en vont."""
    rim = pel.P[-1]
    a = np.arctan2(rim[:, 0], -rim[:, 2])
    q = np.argsort(a)
    for ob in h.pieces['torse']:
        if ob.name.startswith(CACHES):
            maille.clip(ob, lambda v: np.interp(np.arctan2(v[:, 0], -v[:, 2]), a[q], rim[q, 1], period=math.tau) + marge - v[:, 1])
    h.pieces['torse'] = [ob for ob in h.pieces['torse'] if len(ob.data.polygons)]
    h.pieces['bras_d'] = [ob for ob in h.pieces['bras_d'] if not ob.name.startswith('epaulettes')]


def cape(h, env, mat, bord, m, dents, part, forme, bas=1.205, flare=0.045, large=0.013, tris=1300, seed=1, fabric='laine', front=0.95, epais=0.0045, side=0.70, **more):
    """La pèlerine : un collet fermé dont le bas est découpé (forme), et son bord cousu."""
    pel = D.mantle(h, env, top=1.512, low=bas, side=side, front=front, back=1.0, flare=flare, m=m, seed=seed, fabric=fabric, **{'lift': 0.011, **more})
    u = (np.arange(m) / m * dents) % 1
    v = np.abs(u - 0.5) * 2
    coupe = {'pointe': v, 'feston': 1 - np.sqrt(np.clip(1 - v ** 2, 0, 1)), 'creneau': (u < 0.46).astype(float)}[forme]
    pel = D.trimmed(pel, 1 - part * coupe)
    h.worn[-1] = pel
    obs = D.sheet(h, pel, mat, 'torse', tris, 'pelerine', hem=0, thick=epais, edges='', deep=0.045)
    h.pieces['torse'] += maille.hemmed(obs, pel.hem('pelerine_bord', bord, 'low', large, 0.012, out=0.0018, step=1))
    sous_la_cape(h, pel)
    return pel


# --- Sacs ------------------------------------------------------------------------------

class Sac:
    """Le volume d'un sac au dos, dans le repère d'une charge (colportage.Pack) : boites arrondies, rabat, sangles."""

    def __init__(self, h, q, large=0.24, haut=0.46, fond=0.26, bas=-0.13):
        self.h, self.q = h, q
        s = 0.0032 * h.step
        a, b = q(-large, bas, -0.03), q(large, haut, fond)
        lo, hi = np.minimum(a, b) - 0.01, np.maximum(a, b) + 0.01
        self.ax = [L.ticks(lo[i], hi[i], s) for i in range(3)]
        self.tout = None

    def boite(self, c, half, r, bombe=0.0, pince=0.0, coupe=None, bruit_=0.0010, seed=1, k=0.006):
        """Une boîte arrondie : c, half : milieu et demi-tailles (x, y, z du repère) ; bombe : le milieu gonfle (m) ; pince : le haut
        se resserre (part) ; coupe(x, y, z) : ce qui est retiré (> 0)."""
        f = L.Field(*self.ax)
        q = self.q

        def sdf(X, Y, Z):
            P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
            x, y, z = q.local(P)
            u = np.clip((y - c[1]) / half[1], -1, 1)
            w = half[0] * (1 - pince * (0.5 + 0.5 * u)) + bombe * (1 - u * u)
            d_ = half[2] * (1 - 0.6 * pince * (0.5 + 0.5 * u)) + bombe * (1 - u * u) * (1 - np.clip(np.abs(x - c[0]) / half[0], 0, 1) ** 2)
            g = np.stack([np.abs(x - c[0]) - (w - r), np.abs(y - c[1]) - (half[1] - r), np.abs(z - c[2]) - (d_ - r)], 1)
            d = np.linalg.norm(np.maximum(g, 0), axis=1) + np.minimum(g.max(1), 0) - r
            if coupe is not None:
                d = np.maximum(d, coupe(x, y, z))
            return d.reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
        f.shape(sdf, [a[0] for a in self.ax], [a[-1] for a in self.ax], k)
        if bruit_:
            f.push(lambda P, N: (bruit_ * L.fbm(P, 20, 3, seed) + 0.6 * bruit_ * L.gnoise(P * [16, 60, 16], seed + 1)).astype(F))
        if self.tout is None:
            self.tout = f.copy()
        else:
            self.tout.d = np.minimum(self.tout.d, f.d)
        return f

    def pose(self, f, nom, mat, tris):
        self.h.pieces.setdefault('sac', []).append(f.object(nom, mat, tris))

    def sangle(self, bag, mat, pts, large=0.022, epais=0.0042, n=30):
        return K.strap(bag, mat, self.tout, np.array([self.q(*p) for p in pts]), large, epais, 0.0015, n, smooth=3)


def lies(h, bag, nom, angle=50, sheets=()):
    h.add('sac', bag, nom, angle, sheets=sheets)


def rouleau(bag, q, mat, lien, y, z, r, demi, ties=(0.20, 0.80), large=0.018):
    """La couverture roulée, serrée par deux courroies."""
    CP.bundle(bag, mat, q(-demi, y, z), q(demi, y + 0.004, z), r=r, cord='corde_lien', ties=ties)
    for t in ties:
        c = q(-demi + 2 * demi * t, y, z)
        pts = np.array([c + (q.up * math.cos(a) * 0.90 + q.out * math.sin(a)) * (r * 0.90 + 0.0052) for a in np.linspace(0, math.tau, 18, endpoint=False)])
        bande_autour(bag, lien, pts, q.x, large)


def bande_autour(bag, mat, pts, travers, large, epais=0.0036):
    """Une courroie fermée posée sur un contour."""
    c = pts.mean(0)
    o = L.unit(pts - c)
    t = np.asarray(travers, float)
    G = np.array([pts + o * e + t * w for w, e in ((-large / 2, -0.002), (-large / 2, epais), (0.0, epais * 1.15), (large / 2, epais), (large / 2, -0.002))])
    V = np.append(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]), 0)
    V[-1] = V[-2] + np.linalg.norm(pts[0] - pts[-1])
    bag.grid(mat, G, np.array([0, 0.004, large / 2, large, large + 0.004]), V, closed=True)


def sac_brumes(h, q):
    """75.1 : sac de cuir à rabat, boucles d'argent, poche, gobelet de frêne, couverture rayée."""
    S = Sac(h, q)
    corps_ = S.boite((0, 0.165, 0.076), (0.132, 0.152, 0.066), 0.040, bombe=0.012, pince=0.10, seed=3)
    S.pose(corps_, 'sac_corps', 'cuir_sac', 900)
    poche = S.boite((0.0, 0.090, 0.160), (0.078, 0.058, 0.024), 0.020, bombe=0.005, seed=5)
    S.pose(poche, 'sac_poche', 'cuir_sac_poche', 420)
    bas = lambda x, y, z: (0.158 + 1.1 * x * x) - y                          # le bas arrondi du rabat
    rabat = S.boite((0, 0.166, 0.078), (0.141, 0.162, 0.075), 0.044, bombe=0.012, pince=0.10, seed=3, coupe=lambda x, y, z: np.maximum(bas(x, y, z), 0.030 - z))
    S.pose(rabat, 'sac_rabat', 'cuir_rabat_sac', 760)
    bag = L.Kitbag()
    for s in (-1, 1):
        x = s * 0.062
        info = S.sangle(bag, 'cuir_bretelle', [(x, 0.322, 0.060), (x, 0.318, 0.120), (x, 0.240, 0.166), (x, 0.160, 0.182), (x, 0.112, 0.190), (x, 0.058, 0.186)], 0.021)
        i = int(np.argmin(np.abs(np.array([q.local(p)[1] for p in info[0]]) - 0.150)))
        K.buckle(bag, 'metal_argent', info[0][i] + info[1][i] * 0.003, info[1][i], info[2][i], 0.026, 0.026, 0.0024)
    for s in (-1, 1):                                                       # anneaux de portage
        anneau_plat(bag, 'metal_argent', q(s * 0.102, 0.318, 0.040), q.out + q.up * 0.4, 0.013, 0.0022, 12)
    rouleau(bag, q, 'laine_couverture', 'cuir_bretelle', -0.050, 0.074, 0.050, 0.196)
    c = q(0.158, 0.105, 0.060)                                              # gobelet de frêne, pendu par un lacet
    O.lathe(bag, 'bois_gobelet', c + q.up * 0.022, q.x * 0.42 - q.up * 0.90, [(0.0005, 0.0), (0.024, 0.001), (0.031, 0.012), (0.034, 0.034), (0.0345, 0.046), (0.0315, 0.046), (0.030, 0.034), (0.022, 0.010), (0.0005, 0.007)], 14)
    K.rope(bag, 'corde_lien', [c + q.up * 0.020, c + q.up * 0.060 - q.x * 0.004, q(0.130, 0.225, 0.070)], 0.0024, 8, 5)
    lies(h, bag, 'sac_garni')

    def rabat_(t):
        c, hh = Mt.leather(t, *BRUN, seed=22)
        x, y, z = q.local(t.P)
        d = y - (0.158 + 1.1 * x * x)
        for at, w in ((0.0045, 0.0018), (0.0125, 0.0010)):                  # bord brûlé, puis piqûres
            g = np.exp(-(((d - at) / w) ** 2)) * (z > 0.09)
            c = c * (1 - 0.40 * g)[:, None]
            hh = hh - 0.0006 * g
        u = (x / 0.0090) % 1
        p = np.exp(-(((d - 0.0125) / 0.0011) ** 2)) * L.step(0.14, 0.24, u) * L.step(0.80, 0.70, u) * (z > 0.09)
        c = L.mix(c, (166, 146, 108), p * 0.85)
        r, a = np.hypot(x, y - 0.238), np.arctan2(y - 0.238, x)             # un entrelacs repoussé, au milieu du rabat
        e = np.minimum(np.abs(r - 0.026 * (1 + 0.36 * np.cos(3 * a))), np.abs(r - 0.026 * (1 - 0.36 * np.cos(3 * a))))
        g = L.step(0.0042, 0.0016, np.minimum(e, np.abs(r - 0.041))) * (z > 0.10)
        c = c * (1 - 0.46 * g)[:, None]
        return c, (hh - 0.0009 * g).astype(F)
    h.recipes['cuir_rabat_sac'] = rabat_
    h.recipes['cuir_sac'] = cuir(((54, 39, 29), (112, 82, 56)), 20)
    h.recipes['cuir_sac_poche'] = cuir(BRUN, 21)

    def couverture(t):
        c, hh = Mt.cloth(t, (128, 122, 110), (104, 98, 88), 'serge', 0.0030, wear=0.5, dirt=0.25, nap=0.4, seed=23)
        s = float(np.ptp(t.S)) * 0.5 + float(t.S.min())
        for at in (-0.150, -0.128, 0.128, 0.150):
            c = L.mix(c, (52, 58, 68), np.exp(-(((t.S - s - at) / 0.0075) ** 4)) * 0.9)
        return c, hh
    h.recipes['laine_couverture'] = couverture
    h.recipes['bois_gobelet'] = lambda t: M.timber(t, (92, 70, 48), (168, 136, 96), 24, axis=1, rings=95, crack=0.30)


def sac_bourgs(h, q):
    """75.2 : sacoche rigide de messager, coins de laiton, tour repoussée sur le rabat, étui à cartes, couverture rouge."""
    S = Sac(h, q)
    corps_ = S.boite((0, 0.168, 0.066), (0.134, 0.146, 0.060), 0.013, bruit_=0.0005, seed=3, k=0.003)
    S.pose(corps_, 'sac_corps', 'cuir_sac', 700)
    bas = lambda x, y, z: (0.118 + 0.55 * np.abs(x)) - y
    rabat = S.boite((0, 0.169, 0.068), (0.139, 0.151, 0.066), 0.015, bruit_=0.0004, seed=3, k=0.003, coupe=lambda x, y, z: np.maximum(bas(x, y, z), 0.020 - z))
    S.pose(rabat, 'sac_rabat', 'cuir_rabat_sac', 560)
    bag = L.Kitbag()
    for s in (-1, 1):
        for y in (0.026, 0.314):
            for z in (0.012, 0.128):                                        # coins de laiton
                K.ball(bag, 'metal_laiton', q(s * 0.126, y + (0.007 if y < 0.1 else -0.007), z + (0.006 if z < 0.05 else -0.004)), 0.0155, q.up, 5, 8, 0.95)
        info = S.sangle(bag, 'cuir_bretelle', [(s * 0.088, 0.318, 0.040), (s * 0.088, 0.312, 0.130), (s * 0.088, 0.200, 0.136), (s * 0.088, 0.110, 0.132), (s * 0.088, 0.050, 0.130)], 0.019)
        i = int(np.argmin(np.abs(np.array([q.local(p)[1] for p in info[0]]) - 0.120)))
        K.buckle(bag, 'metal_laiton', info[0][i] + info[1][i] * 0.003, info[1][i], info[2][i], 0.024, 0.024, 0.0024)
    c = q(0, 0.118, 0.141)                                                  # serrure
    O.lathe(bag, 'metal_laiton', c - q.out * 0.006, q.out, [(0.0005, 0.010), (0.013, 0.010), (0.017, 0.007), (0.018, 0.0)], 14)
    a, b = q(-0.166, 0.020, 0.060), q(-0.166, 0.330, 0.050)                 # étui à cartes, debout à gauche
    w = L.unit(b - a)
    n = float(np.linalg.norm(b - a))
    O.lathe(bag, 'cuir_etui', a, w, [(0.0005, 0.0), (0.024, 0.0), (0.025, 0.004), (0.025, n - 0.004), (0.024, n), (0.0005, n)], 14)
    for u in (0.0, 0.030, n - 0.052, n - 0.010):
        O.lathe(bag, 'metal_laiton', a + w * u, w, [(0.0245, 0.0), (0.0272, 0.002), (0.0272, 0.012), (0.0245, 0.014)], 14)
    O.lathe(bag, 'metal_laiton', b, w, [(0.026, 0.0), (0.020, 0.010), (0.0005, 0.014)], 14)
    for y in (0.085, 0.265):
        bande_autour(bag, 'cuir_bretelle', np.array([q(-0.166, y, 0.055) + (q.x * math.cos(e) + q.out * math.sin(e)) * 0.0262 for e in np.linspace(0, math.tau, 14, endpoint=False)]), q.up, 0.016, 0.003)
    rouleau(bag, q, 'laine_couverture', 'cuir_bretelle', -0.046, 0.066, 0.047, 0.190)
    lies(h, bag, 'sac_garni')

    def tour(x, y):
        """Une tour crénelée : distance au contour plein (m), négative dedans."""
        corps__ = np.maximum(np.abs(x) - 0.020 - 0.004 * L.step(-0.02, -0.034, y), np.abs(y + 0.004) - 0.030)
        tete_ = np.maximum(np.abs(x) - 0.028, np.abs(y - 0.032) - 0.0085)
        dents = np.maximum(np.maximum(np.abs(x) - 0.028, np.abs(y - 0.044) - 0.0065), 0.0040 - np.abs((x / 0.0160 + 0.5) % 1 - 0.5) * 0.0160 - 0.0004)
        porte = np.minimum(np.maximum(np.abs(x) - 0.0075, np.abs(y + 0.026) - 0.010), np.hypot(x, y + 0.016) - 0.0075)
        fente = np.maximum(np.abs(x) - 0.0022, np.abs(y - 0.008) - 0.008)
        d = np.minimum(np.minimum(corps__, tete_), dents)
        return np.maximum(d, -np.minimum(porte, fente))

    def rabat_(t):
        c, hh = Mt.leather(t, *ROUX, seed=32)
        x, y, z = q.local(t.P)
        dos = (z > 0.10).astype(F)
        d = y - (0.118 + 0.55 * np.abs(x))
        g = np.exp(-(((d - 0.0050) / 0.0018) ** 2)) * dos
        c = c * (1 - 0.40 * g)[:, None]
        u = (x / 0.0085) % 1
        p = np.exp(-(((d - 0.0110) / 0.0011) ** 2)) * L.step(0.14, 0.24, u) * L.step(0.80, 0.70, u) * dos
        c = L.mix(c, (196, 164, 104), p * 0.85)
        e = tour(x, y - 0.228)
        plein = L.step(0.0012, -0.0012, e) * dos
        bord_ = np.exp(-((e / 0.0016) ** 2)) * dos
        or_, _ = Mt.metal(t, *LAITON, 33, polish=0.5, amount=0.3, tarnish=(66, 50, 28))
        c = L.mix(c, or_, plein * 0.85)                                      # la tour, dorée à la feuille
        c = c * (1 - 0.50 * bord_)[:, None]
        return c, (hh + 0.0008 * plein - 0.0006 * bord_).astype(F)
    h.recipes['cuir_rabat_sac'] = rabat_
    h.recipes['cuir_sac'] = cuir(((48, 27, 22), (98, 54, 40)), 30)
    h.recipes['cuir_etui'] = cuir(((62, 42, 28), (128, 90, 58)), 31)
    h.recipes['laine_couverture'] = lambda t: Mt.cloth(t, (96, 40, 36), (72, 30, 28), 'serge', 0.0028, wear=0.4, dirt=0.15, nap=0.5, seed=34)


def sac_greves(h, q):
    """75.3 : panier de pêche en osier, couvercle de bois flotté, filet et flotteurs, voile roulée."""
    S = Sac(h, q)
    corps_ = S.boite((0, 0.160, 0.078), (0.136, 0.150, 0.068), 0.046, bombe=0.010, pince=-0.10, bruit_=0.0006, seed=3)
    S.pose(corps_, 'sac_corps', 'osier_panier', 900)
    bag = L.Kitbag()
    tour_ = lambda y, e: np.array([S.tout.around(q(0, y, 0.078)[1], a, (q(0, y, 0.078)[0], q(0, y, 0.078)[2])) + np.array([math.sin(a), 0, -math.cos(a)]) * e for a in np.linspace(0, math.tau, 30, endpoint=False)])
    for y, r in ((0.028, 0.0070), (0.150, 0.0050), (0.286, 0.0085)):       # bourrelets d'osier tressé
        K.closed_tube(bag, 'corde', tour_(y, 0.002), r, 7, (0, 1.0, 0), ref=K.CORD)
    lid = [q(0, 0.318, 0.078) + (q.x * math.sin(a) * 0.146 * abs(math.sin(a)) ** 0.0 + q.out * -math.cos(a) * 0.078) for a in np.linspace(0, math.tau, 26, endpoint=False)]
    lid = np.array([q(0, 0.300, 0.078) + (q.x * np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.62 * 0.144 - q.out * np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.62 * 0.076) for a in np.linspace(0, math.tau, 28, endpoint=False)])
    c = lid.mean(0)
    rows = [c + (lid - c) * w + q.up * y for w, y in ((0.94, -0.006), (1.0, 0.000), (1.0, 0.012), (0.92, 0.019), (0.55, 0.026), (0.02, 0.028))]
    bag.grid('bois_couvercle', np.array(rows), np.array([0, 0.01, 0.022, 0.034, 0.08, 0.14]), np.linspace(0, 0.74, 29), closed=True)
    for s in (-1, 1):                                                       # charnières et lanière à cabillot
        info = S.sangle(bag, 'cuir_bretelle', [(s * 0.070, 0.332, 0.030), (s * 0.070, 0.334, 0.110), (s * 0.070, 0.296, 0.156), (s * 0.070, 0.230, 0.162), (s * 0.070, 0.170, 0.162)], 0.018)
        i = int(np.argmin(np.abs(np.array([q.local(p)[1] for p in info[0]]) - 0.218)))
        p, n = info[0][i], info[1][i]
        L.tube(bag, 'os_cabillot', [p + n * 0.007 - q.x * 0.017, p + n * 0.008, p + n * 0.007 + q.x * 0.017], [0.0036, 0.0058, 0.0036], 7)
    # le filet : des mailles en losange drapées sur le panier, et ses flotteurs
    noeud = lambda u, v: q(-0.150 + 0.30 * u, 0.205 - 0.150 * v - 0.030 * math.sin(math.pi * u) * v, 0.10)
    m_, n_ = 9, 5
    pts = np.array([[noeud(i / (m_ - 1), j / (n_ - 1)) for i in range(m_)] for j in range(n_)])
    for j in range(n_):
        for i in range(m_):
            u = (i + 0.5 * (j % 2)) / (m_ - 0.5)
            p = noeud(u, j / (n_ - 1))
            e = S.tout.cast(p + q.out * 0.16, -q.out)
            pts[j, i] = (e if e is not None else p) + q.out * 0.0045
    for j in range(n_ - 1):
        for i in range(m_):
            for i2 in ((i, i - 1) if j % 2 == 0 else (i, i + 1)):
                if 0 <= i2 < m_:
                    a, b = pts[j, i], pts[j + 1, i2]
                    L.tube(bag, 'corde_fine', [a, (a + b) / 2 + q.out * 0.002, b], 0.0015, 4)
    K.rope(bag, 'corde', pts[0] + q.out * 0.002, 0.0036, 24, 5)
    for i, x in ((1, 0), (4, 1), (7, 0)):                                   # flotteurs de liège et de verre
        p = pts[n_ - 1, i] + q.out * 0.016 - q.up * 0.012
        if x:
            K.ball(bag, 'verre_flotteur', p + q.out * 0.010 - q.up * 0.010, 0.027, (0, 1.0, 0), 8, 12)
            for a in (0.0, math.pi / 2):
                u = q.x * math.cos(a) + q.out * math.sin(a)
                K.closed_tube(bag, 'corde_fine', [p + q.out * 0.010 - q.up * 0.010 + (u * math.cos(e) + q.up * math.sin(e)) * 0.0282 for e in np.linspace(0, math.tau, 14, endpoint=False)], 0.0015, 4, None)
        else:
            O.lathe(bag, 'liege_flotteur', p + q.x * -0.014, q.x, [(0.0005, 0.0), (0.012, 0.0), (0.0165, 0.004), (0.0165, 0.024), (0.012, 0.028), (0.0005, 0.028)], 10)
    rouleau(bag, q, 'lin_rouleau', 'cuir_bretelle', -0.050, 0.074, 0.049, 0.200)
    lies(h, bag, 'sac_garni')

    def osier(t):
        x, y, z = q.local(t.P)
        side = np.abs(t.N[:, 0]) > np.abs(t.N[:, 2])
        u = np.where(side, z + 0.2, x) / 0.0230
        v = y / 0.0078
        row = np.floor(v)
        e = (v % 1) * 2 - 1
        rond = np.sqrt(np.clip(1 - e * e, 0, 1))
        dessus = 0.5 + 0.5 * np.cos(math.pi * (u + row))
        n = L.pmap(lambda p: L.gnoise(p, 6), np.stack([row * 1.7, u * 0.8, 0 * u], 1).astype(F))
        fib = L.pmap(lambda p: L.gnoise(p, 7), np.stack([v * 9, u * 3, 0 * u], 1).astype(F))
        c = L.mix((78, 58, 38), (176, 144, 98), np.clip(0.50 + 0.45 * n + 0.18 * fib, 0, 1))
        c = c * (0.46 + 0.42 * rond + 0.22 * dessus)[:, None]
        c = L.mix(c, c * 0.5, L.step(-20, -120, t.C1) * 0.6)
        return c, (0.0024 * rond * (0.45 + 0.55 * dessus)).astype(F)
    h.recipes['osier_panier'] = osier
    h.recipes['bois_couvercle'] = lambda t: M.timber(t, (96, 86, 72), (170, 158, 138), 41, axis=0, rings=60, crack=0.18)
    h.recipes['liege_flotteur'] = lambda t: _liege(t)
    h.recipes['lin_rouleau'] = lambda t: Mt.cloth(t, (146, 134, 108), (122, 112, 90), 'toile', 0.0028, wear=0.5, dirt=0.35, seed=43)


def _liege(t):
    a = Mt.noise(t, 26, 3, 5)
    d, _, k = L.pmap(lambda p: L.cells(p, 170, 6), t.P)
    c = L.mix((112, 78, 48), (178, 138, 94), np.clip(0.5 + 0.7 * a, 0, 1)) * (1 - 0.35 * L.step(0.30, 0.10, d) * (k > 0.5))[:, None]
    return c, (-0.0005 * L.step(0.30, 0.10, d)).astype(F)


# --- Les trois façons -------------------------------------------------------------------

def bretelles(h, k, env):
    """Les deux sangles du sac, sur la tenue. Rend le repère du sac, sans pèlerine dessous."""
    q = CP.Pack(env, low=1.030, high=1.38, gap=0.030, lean=0.045)
    CP.straps(h, env, q, 'cuir_bretelle', x=0.112, high=0.345, low=0.030, width=0.028, side=0.128)
    h.recipes['cuir_bretelle'] = cuir((NOIR, ROUX, BRUN)[k - 1], 50, 0.028, stitch=0.010)
    return q


def pelerine(h, k, env, **more):
    """La pèlerine de la famille k, posée sur env."""
    if k == 1:
        return cape(h, env, 'laine_chaperon', 'laine_galon_pelerine', 128, 16, 0.20, 'pointe', large=0.015, seed=751, **more)
    if k == 2:
        return cape(h, env, 'drap_chaperon', 'drap_galon_pelerine', 140, 14, 0.150, 'creneau', bas=1.212, large=0.012, seed=752, fabric='drap', **more)
    return cape(h, env, 'laine_chaperon', 'laine_galon_pelerine', 126, 14, 0.150, 'feston', bas=1.205, large=0.014, seed=753, flare=0.052, **more)


def capuchon(h, k):
    """Le bonnet de la famille k et son bord. Rend (volume, bord de l'ouverture)."""
    if k == 1:
        vol, rim = bonnet(h, 'laine_chaperon_bonnet', 'laine_galon_bonnet', seed=3)
        rim = K.smooth_line(rim, 3)
        o = L.unit((rim - rim.mean(0)) * [1, 1, 0.15])                      # bord de loup autour du visage
        D.fur(h, 'capuchon', 'loup', rim + o * 0.0105 + [0, 0, 0.006], r=0.0125, colors=((52, 50, 50), (98, 92, 86), (156, 148, 136)), way=o * 0.55 + np.array([0, 0, 0.9]), front=np.broadcast_to([0, 0, -1.0], rim.shape), teeth=0.0130, length=1.7, seed=4)
        return vol, rim
    if k == 2:
        return bonnet(h, 'drap_chaperon_bonnet', 'drap_galon_bonnet', seed=4, plis=0.75, epais=9.0, r_bord=0.0072)
    return bonnet(h, 'laine_chaperon_bonnet', 'laine_galon_bonnet', seed=5, epais=11.0, r_bord=0.0085)


def embout(k, bout):
    """Ce qui finit la queue du bonnet."""
    w = L.unit(bout[-1] - bout[-4])
    bag = L.Kitbag()
    if k == 1:                                                              # une pointe d'argent
        O.lathe(bag, 'metal_argent', bout[-1] - w * 0.016, w, [(0.0125, 0.0), (0.0140, 0.002), (0.0130, 0.014), (0.0085, 0.026), (0.0050, 0.030), (0.0062, 0.036), (0.0005, 0.042)], 12)
    elif k == 2:                                                            # un gland de fil et de laiton
        O.lathe(bag, 'metal_laiton', bout[-1] - w * 0.012, w, [(0.0115, 0.0), (0.0140, 0.003), (0.0140, 0.010), (0.0095, 0.014)], 12)
        for j in range(9):
            a = j / 9 * math.tau
            o = np.array([math.cos(a), 0, math.sin(a)])
            L.tube(bag, 'drap_galon_gland', [bout[-1] + w * 0.000 + o * 0.006, bout[-1] + w * 0.024 + o * 0.011, bout[-1] + w * 0.052 + o * 0.012], [0.0050, 0.0056, 0.0030], 5)
    else:                                                                   # un nœud de corde et une perle d'os
        for j in range(3):
            K.closed_tube(bag, 'corde', TT.cercle(bout[-1] - w * (0.004 + 0.0062 * j), w, 0.0125, 12), 0.0036, 5, None, ref=K.CORD)
        K.ball(bag, 'os_cabillot', bout[-1] + w * 0.010, 0.0115, w, 6, 10, 0.95)
        for s in (-1, 1):
            e = bout[-1] + w * 0.016 + X * 0.004 * s
            K.rope(bag, 'corde', [bout[-1], e + w * 0.018 + X * 0.005 * s, e + w * 0.040 + X * 0.002 * s], 0.0034, 6, 5)
    return bag


def agrafe(k, env):
    """Ce qui ferme la pèlerine à la gorge ; env : le volume de la pèlerine."""
    gorge = L.Kitbag()
    at = lambda x, y: (lambda p: (p, env.normal([p], 0.02)[0].astype(float)))(env.front(x, y))
    if k == 1:                                                              # une fibule ronde
        p, n = at(0.0, 1.452)
        c = p + n * 0.006
        anneau_plat(gorge, 'metal_argent', c, n, 0.0235, 0.0042, 20)
        for a in (-0.55, 0.55):
            K.ball(gorge, 'metal_argent', c + np.array([math.sin(a), -math.cos(a), 0]) * 0.0235, 0.0066, n, 5, 8)
        L.tube(gorge, 'metal_argent', [c + [-0.036, 0.010, -0.003], c + [0.0, 0.003, -0.007], c + [0.044, -0.008, -0.002]], [0.0030, 0.0032, 0.0008], 6)
    elif k == 2:                                                            # trois boutons
        for y in (1.466, 1.438, 1.410):
            p, n = at(0.0, y)
            K.dome(gorge, 'metal_laiton', p + n * 0.0012, n, 0.0100, 0.62, 10, 2)
    else:                                                                   # deux cabillots
        for y in (1.458, 1.424):
            p, n = at(0.0, y)
            L.tube(gorge, 'os_cabillot', [p + n * 0.007 - X * 0.021, p + n * 0.009, p + n * 0.007 + X * 0.021], [0.0042, 0.0072, 0.0042], 8)
            for s in (-1, 1):
                a, na = at(s * 0.034, y + 0.002)
                K.rope(gorge, 'corde', [a + na * 0.003, p + n * 0.005 + X * s * 0.012 + Y * 0.006, p + n * 0.012, p + n * 0.005 + X * s * 0.012 - Y * 0.006, a + na * 0.003 - Y * 0.004], 0.0025, 12, 5)
    return gorge


SACS = {1: sac_brumes, 2: sac_bourgs, 3: sac_greves}


def accessoires(h, k, haut, f_):
    env = h.envelope([haut])
    bretelles(h, k, env)
    pel = pelerine(h, k, env)
    vol, rim = capuchon(h, k)
    rentrer(h, rim)
    asseoir(h, vol.queue, pel)
    env2 = h.envelope([haut, pel])
    SACS[k](h, CP.Pack(env2, low=1.062, high=1.38, gap=-0.026, lean=0.045))
    h.add('capuchon', embout(k, vol.queue), 'embout', 50)
    h.add('torse', agrafe(k, env2), 'pelerine_agrafe', 50)
    peindre(h, k, pel)
    return pel


def peindre(h, k, pel):
    R = h.recipes
    if k == 1:
        R['laine_chaperon'] = lambda t: Mt.cloth(t, gris(142), gris(112), 'serge', 0.0032, wear=0.5, dirt=0.10, nap=0.5, seed=761)
        R['laine_chaperon_bonnet'] = etoffe_bonnet(142, 112, 'serge', 0.0032, 762, 0.5)
        R['laine_galon_pelerine'] = lambda t: Mt.cloth(t, gris(140), gris(100), 'chevron', 0.0022, wear=0.35, seed=763)
        R['laine_galon_bonnet'] = lambda t: Mt.cloth(t, gris(134), gris(100), 'chevron', 0.0022, wear=0.35, seed=764)
    elif k == 2:
        def drap(t):
            c, hh = Mt.cloth(t, gris(146), gris(124), 'serge', 0.0022, wear=0.30, nap=0.75, seed=771)
            return Mt.embroidery(t, c, hh, pel.hem_at(t, 0.060), 0.016, 'grecque', gris(188), None, wide=pel.wide, cell=0.018, edge=gris(96), shine=0.1)
        R['drap_chaperon'] = drap
        R['drap_chaperon_bonnet'] = etoffe_bonnet(146, 124, 'serge', 0.0022, 772, 0.75, 186)
        R['drap_galon_pelerine'] = lambda t: Mt.cloth(t, gris(140), gris(112), 'serge', 0.0020, wear=0.3, seed=773)
        R['drap_galon_bonnet'] = lambda t: Mt.cloth(t, gris(140), gris(112), 'serge', 0.0020, wear=0.3, seed=774)
        R['drap_galon_gland'] = lambda t: Mt.cloth(t, gris(140), gris(104), 'serge', 0.0016, wear=0.3, seed=775)
    else:
        def feutre(t):
            c, hh = Mt.cloth(t, gris(140), gris(120), 'toile', 0.0036, wear=0.55, dirt=0.10, nap=0.9, seed=781)
            return Mt.embroidery(t, c, hh, pel.hem_at(t, 0.052), 0.024, 'vagues', gris(186), None, wide=pel.wide, cell=0.034, edge=None, shine=0.1)
        R['laine_chaperon'] = feutre
        R['laine_chaperon_bonnet'] = etoffe_bonnet(140, 120, 'toile', 0.0036, 782, 0.9)
        R['laine_galon_pelerine'] = lambda t: tor(t, pel)
        R['laine_galon_bonnet'] = lambda t: Mt.cloth(t, gris(138), gris(104), 'maillon', 0.0040, wear=0.4, seed=783)


def tor(t, pel):
    """Un bord surjeté de gros points de laine."""
    c, hh = Mt.cloth(t, gris(134), gris(108), 'toile', 0.0026, wear=0.4, seed=784)
    u = (t.V / 0.0105) % 1
    g = np.clip(np.sin(math.pi * u), 0, 1) ** 0.6
    return c * (0.62 + 0.42 * g)[:, None], (hh + 0.0014 * g).astype(F)


AVEC_LE_BUSTE = ('pelerine', 'sac')
ZONES = {**E73.ZONES_TENUE, **TT.ZONES_TETE, 'laine_chaperon': CHAPERON, 'drap_chaperon': CHAPERON, 'poil_loup': 0, 'meche_loup': 0}


def joueur(k, sexe, out, draft):
    h = TT.nouvelle(k, sexe, '75-%d%s' % (k, sexe), draft)
    TT.tete(h, k, None, E73.COUPE[k][1] if sexe == 'h' else None, meches=True, plein=True)
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0130, red=0.6, veins=0.3 if sexe == 'h' else 0.05, dirt=0.12)
    haut, _ = E73.TENUES[k](h, sexe == 'f')
    accessoires(h, k, haut, sexe == 'f')
    return finir(h, out, CHOIX['choix'][k]['titre'], ZONES, a_part={'pelerine': ('torse', 'pelerine')})


# --- La planche --------------------------------------------------------------------------

def vu(sexe, tenue, chaperon, peau, cheveux, cap, **more):
    return {'personne': '/tmp/w/75/75-{k}' + sexe, 'teinte': {'tenue': tenue, 'chaperon': chaperon, 'peau': peau, 'cheveux': cheveux}, 'fond': 'ardoise', 'main': 'fists', 'cap': cap, 'look': [0, 0.93, 0], 'half': 1.02, **more}


VUES = {
    'groupe': [('r0_0', 0.5), ('r0_3', 0.5)], 'groupe_haut': 600,
    'rangs': [(900, [vu('h', 'grenat', 'assorti', 'halee', 'chatain', -28), vu('f', 'azur', 'nuit', 'claire', 'roux', 26), vu('h', 'violette', 'assorti', 'brune', 'noir', 150), vu('f', 'lagon', 'ocre', 'doree', 'noir', -152)]),
              (520, [vu('h', 'grenat', 'assorti', 'halee', 'chatain', -22, look=[0, 1.52, 0], half=0.36), vu('h', 'grenat', 'assorti', 'halee', 'chatain', 72, look=[0, 1.50, 0.06], half=0.38), vu('h', 'grenat', 'assorti', 'halee', 'chatain', 168, look=[0, 1.24, 0.1], half=0.38), vu('f', 'azur', 'nuit', 'claire', 'roux', -30, look=[0, 1.50, 0], half=0.40)])],
    'jeu': {'main': 'fists', 'armure': 0, 'qui': 3, 'fond': 'ardoise', 'cap': 150, 'look': [0, 0.93, 0], 'half': 1.02},
}
CHOIX = {'numero': 75, 'element': 'Le capuchon, la pèlerine et le sac du joueur', 'choix': {
    1: {'titre': 'Le capuchon de loup', 'texte': "bord de fourrure, embout et fibule d'argent, dents pointues ; sac de cuir, gobelet de frêne, couverture rayée"},
    2: {'titre': 'Le capuchon du messager', 'texte': "bord crénelé, boutons de laiton, gland de fil ; sacoche rigide à la tour dorée, étui à cartes, couverture rouge"},
    3: {'titre': 'Le capuchon du large', 'texte': "bord en festons brodé de vagues, cabillots d'os ; panier d'osier, filet et flotteurs, voile roulée"}}}


if __name__ == '__main__':
    for a in sys.argv[2].split(','):
        for sexe in (a[1:] or 'hf'):
            joueur(int(a[0]), sexe, os.path.join(sys.argv[1], '75-%s%s' % (a[0], sexe)), 'brouillon' in sys.argv)
