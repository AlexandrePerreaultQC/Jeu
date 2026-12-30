"""Petites choses toutes faites pour le décor de village : lanternes, seaux, coffres, fanions, vaisselle, bêtes de mer, paille en tas.

Même grammaire que l'atelier : la première valeur est le sac qui les reçoit, « at » le point où elles se posent ou se pendent."""
from atelier import *  # noqa: F401,F403


def seau(b, at, r=0.075, h=0.12, mat='chene', tint=FUME, ferre=('forge', FER), rng=None, dedans=('lisse', (0.10, 0.08, 0.06)), corde=0.10):
    """Le pot de graisse pendu sous l'essieu."""
    rng = rng or np.random.default_rng(3)
    o = Bag()
    lathe(o, mat, [(0, 0.0), (r * 0.86, 0.0), (r, h)], 10, per=tints(rng, tint, 0.09, 0.01, 10), rng=rng)
    for y in (0.22, 0.78):
        q = r * (0.86 + 0.14 * y)
        lathe(o, ferre[0], [(q, h * y - 0.007), (q + 0.0035, h * y - 0.006), (q + 0.0035, h * y + 0.006), (q, h * y + 0.007)], 12, tint=ferre[1])
    nappe(o, dedans[0], r * 0.97, h * 0.93, dedans[1], rng, 0.004, 10, 1)
    for s in (-1, 1):
        cord(o, spline([(s * r * 1.02, h * 0.9, 0), (s * r * 0.75, h + corde * 0.55, 0), (0, h + corde, 0)], 5), 0.0055, 5, 0.9)
    return b.merge(o, np.asarray(at, float) - (0, h + corde, 0))


def fer_de_hache(b, at, manche, tranchant, normale, long, rng, mat='fer', tint=0.62):
    """Fer de hache barbu : at au milieu de l'œil ; le tranchant regarde « tranchant »."""
    h, t, n = unit(manche), unit(tranchant), unit(normale)
    prof = ((0.00, 0.30, 0.30, 0.150), (0.28, 0.24, 0.27, 0.085), (0.62, 0.24, 0.42, 0.040), (0.88, 0.40, 0.66, 0.018), (1.0, 0.46, 0.72, 0.002))
    rows = []
    for q, up, down, e in prof:
        rows.append([t * long * (q - 0.10) + h * long * up * 0.62 + n * long * e, t * long * (q - 0.10) - h * long * down * 0.80 + n * long * e])
    for s in (-1, 1):
        P = np.array([[p - n * 2 * np.dot(p, n) * (s < 0) for p in r] for r in rows]) + np.asarray(at, float)
        c = np.array([[teinte(tint) * k] * 2 for k in (0.75, 0.8, 0.9, 1.25, 1.5)])
        flip = np.dot(np.cross(P[-1, 0] - P[0, 0], P[0, 1] - P[0, 0]), n * s) > 0
        grid(b, mat, P, np.stack([(P - P[0, 0]) @ t, (P - P[0, 0]) @ h], -1) / 0.5, np.clip(c, 0, 1), np.broadcast_to(n * s, P.shape), flip)
    for q in (0, 1):                                                                          # le dessus et le dessous
        a = np.array([[r[q], r[q] - n * 2 * np.dot(r[q], n)] for r in rows]) + np.asarray(at, float)
        want = h if q == 0 else -h
        grid(b, mat, a, np.stack([(a - a[0, 0]) @ t, (a - a[0, 0]) @ n], -1) / 0.5, np.broadcast_to(teinte(tint * 0.8), a.shape), np.broadcast_to(want, a.shape), np.dot(np.cross(a[-1, 0] - a[0, 0], a[0, 1] - a[0, 0]), want) > 0)
    k = np.array([rows[0][0], rows[0][1], rows[0][1] - n * 2 * np.dot(rows[0][1], n), rows[0][0] - n * 2 * np.dot(rows[0][0], n)]) + np.asarray(at, float)
    f = [(0, 1, 2), (0, 2, 3)]
    b.add(mat, k, f if np.dot(np.cross(k[1] - k[0], k[2] - k[0]), -t) > 0 else [x[::-1] for x in f], np.zeros((4, 2)), tint * 0.7)
    return b


def lanterne(fam, taille=1.0, rng=None, lumiere=True, mailles=(3, 1)):
    """Lanterne de voyage de chaque famille, pendue par son anneau (l'origine). 1 : fer à six pans, 2 : laiton crénelé, 3 : flotteur de verre dans son filet.
    mailles : les tours de corde debout et couchés du filet ; pour un très gros flotteur, (5, 2), qui ne dessine pas de croix dans le verre."""
    b = Bag()
    if fam == 3:
        r = 0.075
        tournage(b, 'verre', [(np.cos(t) * r if abs(t) < 1.5 else 0, np.sin(t) * r) for t in np.linspace(-np.pi / 2, np.pi / 2, 9)], (0, -0.205, 0), cotes=14, tint=(0.66, 0.86, 0.82))
        tournage(b, 'lueur', [(0, -0.018), (0.013, -0.006), (0.009, 0.020), (0, 0.045)], (0, -0.215, 0), cotes=7, tint=(1.0, 0.80, 0.42))
        a = np.linspace(0, 2 * np.pi, 19 if mailles[0] < 4 else 31)
        fil = 0.0050 * (3 / mailles[0]) ** 0.8
        for k in range(mailles[0]):
            ax = np.array((np.cos(np.pi * k / mailles[0]), 0, np.sin(np.pi * k / mailles[0])))
            p = np.stack([np.sin(a) * 0, np.cos(a), np.sin(a)], 1) * r * 1.035
            m = np.stack([ax, Y, np.cross(ax, Y)], 1)
            cord(b, p @ m.T + (0, -0.205, 0), fil, 5, 0.92)
        for k in range(mailles[1]):
            h = np.sin(np.radians(60) * ((k + 0.5) / mailles[1] * 2 - 1))
            g = np.sqrt(1 - h * h)
            cord(b, np.stack([np.sin(a) * r * 1.04 * g, 0 * a - 0.205 + h * r * 1.04, np.cos(a) * r * 1.04 * g], 1), fil * 1.1, 5, 0.92)
        cord(b, [(0, -0.128, 0), (0, -0.05, 0), (0, 0.0, 0)], 0.0065, 5, 0.92)
        boule(b, 'corde', (0, -0.124, 0), 0.015, 0.9, 7, 4)
        ton, tache, y = '8fe8c0', '6fd8b0', -0.205
    else:
        mt, ct = ('forge', FER) if fam == 1 else ('laiton', OR)
        n, r = (6, 0.056) if fam == 1 else (8, 0.054)
        lathe(b, 'lueur', [(r * 0.74, -0.262), (r * 0.86, -0.225), (r * 0.86, -0.165), (r * 0.70, -0.130)], n, tint=(1.0, 0.72, 0.36), facets=True)
        lathe(b, mt, [(0.0, -0.030), (0.012, -0.034), (0.020, -0.060), (r * 0.62, -0.078), (r * 1.22, -0.118), (r * 1.22, -0.126), (r * 0.5, -0.122), (0, -0.120)][::-1], n, tint=ct, facets=fam == 1)
        lathe(b, mt, [(0.0, -0.292), (r * 0.70, -0.290), (r * 1.16, -0.280), (r * 1.16, -0.264), (r * 0.9, -0.260), (0, -0.258)], n, tint=ct, facets=fam == 1)
        for k in range(n):
            a = k * 2 * np.pi / n
            d = np.array((np.sin(a), 0, np.cos(a))) * r
            tube(b, mt, [d + Y * -0.272, d * 1.06 + Y * -0.20, d + Y * -0.118], 0.0042, 4, tint=np.clip(teinte(ct) * 1.2, 0, 1), caps=False)
            if fam == 2:                                                                       # un petit rempart court autour du toit
                g = d * 1.18 * np.cos(np.pi / n)
                block(b, mt, g + Y * -0.108, (0.016, 0.020, 0.008), ct, turn(np.degrees(a)), 0.002)
        anneau(b, mt, (0, -0.014, 0), Z, 0.0165, 0.0036, ct, 12, 5)
        ton, tache, y = 'ffa04a', 'ff9a44', -0.20
    if lumiere:
        b.halos.append([0, y, 0, ton, 0.62])
        b.lights.append([0, y, 0, tache, 4.6, 1.5])
        b.pools.append([0, y, 0, tache, 2.0, 0.24])
    return b if taille == 1.0 else Bag().merge(b, scale=taille)


def balustre(b, a, haut, r, mat, tint, rng, cotes=8):
    prof = np.array([(0.80, 0.0), (0.80, 0.10), (0.42, 0.16), (0.55, 0.26), (1.0, 0.42), (0.86, 0.56), (0.42, 0.78), (0.42, 0.84), (0.78, 0.88), (0.78, 1.0)]) * (r, haut)
    return tournage(b, mat, prof, a, cotes=cotes, tint=tint, rng=rng)


def quad_cadre(b, mat, q, u, g, w, tint):
    """Filet plat à l'intérieur d'un rectangle (q : bas gauche, bas droite, haut droite, haut gauche), à g du bord, large de w."""
    q = [np.asarray(p, float) for p in q]
    u = unit(q[1] - q[0])
    v = unit(q[3] - q[0])
    o = [q[0] + u * g + v * g, q[1] - u * g + v * g, q[2] - u * g - v * g, q[3] + u * g - v * g]
    i = [o[0] + u * w + v * w, o[1] - u * w + v * w, o[2] - u * w - v * w, o[3] + u * w - v * w]
    n = np.cross(u, v)
    P = np.array(o + i) + n * 0.0008
    f = []
    for k in range(4):
        j = (k + 1) % 4
        f += [(k, j, 4 + j), (k, 4 + j, 4 + k)]
    return b.add(mat, P, f, np.stack([(P - P[0]) @ u, (P - P[0]) @ v], 1) / 0.5, teinte(tint), np.broadcast_to(n, P.shape))


def sculpture_pomme(b, at, r, mat='laiton', tint=OR):
    return tournage(b, mat, np.array([(0.45, 0.0), (0.60, 0.15), (0.45, 0.30), (0.95, 0.75), (1.0, 1.05), (0.75, 1.5), (0.25, 1.9), (0.18, 2.3), (0, 2.6)]) * r, at, cotes=10, tint=tint)


def toile_de_fanion(haut, sens, long, large, U, W):
    """La toile d'un fanion en queue d'aronde qui flotte : U de la hampe à la pointe, W du haut vers le bas."""
    d = unit(sens)
    s = unit(np.cross(Y, d))
    pointe = 1 - 0.24 * (1 - np.abs(W * 2 - 1))          # la queue fendue
    q = U * np.where(U > 0.6, 1 - (1 - pointe) * (U - 0.6) / 0.4, 1)
    return np.asarray(haut, float) + d * (q * long)[..., None] - Y * (W * large * (1 - 0.10 * U) + 0.10 * long * U ** 2)[..., None] + s * (0.045 * long / 0.46 * np.sin(U * 6.2 + W * 1.0) * U ** 0.7)[..., None]


def fanion(b, haut, sens, long, large, fam, embleme, rng, mat='brocart', tint=GARANCE, bord=DORE, n=(13, 4)):
    """Fanion en queue d'aronde qui flotte depuis sa hampe (haut : le coin du haut contre la hampe)."""
    P = toile_de_fanion(haut, sens, long, large, *np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1]), indexing='ij'))
    sheet(b, mat, P, tint)
    if embleme:
        i0, i1 = 2, 8
        signe_sur(b, fam, embleme, P[i0:i1] - unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))[i0:i1] * 0.004, bord)
        signe_sur(b, fam, embleme, P[i0:i1][::-1] + unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))[i0:i1][::-1] * 0.004, bord)
    return b


def rouleau_de_toile(b, a, z, r, rng, teintes=((0.60, 0.115, 0.095), LIN), mat='toile', tours=9):
    """Bâche roulée à rayures, deux sangles de cuir."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    m = vers(d)
    L_ = np.linalg.norm(z - a)
    ang = np.linspace(0, 2 * np.pi, 13)
    for k in range(tours):
        y = np.array((k, k + 1)) / tours * L_
        P = np.stack([np.stack([np.sin(ang) * r * (1 + 0.03 * np.sin(3 * ang)), np.full(13, q), np.cos(ang) * r], 1) for q in y[::-1]], 1) @ m.T + a
        n = np.stack([np.stack([np.sin(ang), 0 * ang, np.cos(ang)], 1)] * 2, 1) @ m.T
        grid(b, mat, P, np.stack([np.stack([ang * r] * 2, 1), np.stack([y[::-1]] * 13, 0)], -1) * 1.3, np.broadcast_to(teinte(teintes[k % 2]) * rng.uniform(0.94, 1.05), P.shape), n)
    for s, o in ((-1, a), (1, z)):                                                                # la tranche : une spirale d'ombre
        for q, (r0, r1) in enumerate(((r, r * 0.72), (r * 0.72, r * 0.42), (r * 0.42, 0.004))):
            P = np.stack([np.stack([np.sin(ang) * g, np.full(13, s * -0.006 * q), np.cos(ang) * g], 1) for g in (r0, r1)], 1) @ m.T + o
            grid(b, mat, P, P[..., :2] * 2, np.broadcast_to(teinte(teintes[1]) * (0.86, 0.60, 0.40)[q], P.shape), np.broadcast_to(d * s, P.shape), s > 0)
    for t in (0.22, 0.78):
        c = a + d * L_ * t
        p = np.stack([np.sin(ang) * (r + 0.001), 0 * ang, np.cos(ang) * (r + 0.001)], 1) @ m.T + c
        bande(b, 'basane', p, unit(p - c), 0.032, 0.005, CUIR, caps=False)
        k = c + m @ np.array((0, 0, r + 0.007))
        anneau(b, 'laiton', k, m @ Z, 0.019, 0.0035, OR, 10, 4)
    return b


def coffret(b, at, long, haut, prof, rng, yaw=0.0, mat='basane', tint=CUIR_ROUGE, embleme='tour'):
    """Coffre du péage : cuir rouge, bandes de laiton, serrure en tour (embleme=None : sans)."""
    o = Bag()
    x, z = long / 2, prof / 2
    block(o, mat, (0, haut * 0.36, 0), (long, haut * 0.72, prof), tint, chamfer=0.008, rng=rng, soft=0.2)
    a = np.linspace(0, np.pi, 9)
    P = np.stack([np.stack([np.full(9, q), haut * 0.72 + np.sin(a) * haut * 0.30, np.cos(a) * z], 1) for q in (-x, x)], 0)
    n = np.stack([0 * a, np.sin(a), np.cos(a)], 1)
    grid(o, mat, P[:, ::-1] if True else P, np.stack(np.meshgrid((0, long / 0.4), a * z / 0.4, indexing='ij'), -1)[:, ::-1], np.broadcast_to(teinte(tint) * 1.06, P.shape), np.broadcast_to(n[None], P.shape)[:, ::-1], np.cross(P[1, 4] - P[0, 4], P[0, 5] - P[0, 4])[1] > 0)
    for s, q in ((-1, 0), (1, 1)):
        c = np.vstack([P[q], [(s * x, haut * 0.72, 0)]])
        f = [(i, i + 1, 9) for i in range(8)]
        if np.cross(c[1] - c[0], c[9] - c[0])[0] * s < 0:
            f = [t[::-1] for t in f]
        o.add(mat, c, f, c[:, (2, 1)] / 0.4, teinte(tint) * 0.95)
    for q in (-x + 0.022, 0, x - 0.022):
        arc_ = np.stack([np.full(9, q), haut * 0.72 + np.sin(a) * haut * 0.30, np.cos(a) * z], 1)
        pts = np.vstack([[(q, 0.004, z)], arc_, [(q, 0.004, -z)]])
        nn = np.vstack([[(0, 0, 1)], n, [(0, 0, -1)]])
        bande(o, 'laiton', pts, nn, 0.036, 0.005, OR)
        rivets(o, [(q, y, z + 0.005) for y in (0.03, haut * 0.30, haut * 0.60)], Z, 0.007, mat='laiton', tint=OR)
    for y in (haut * 0.70,):
        for s in (-1, 1):
            bande(o, 'laiton', [(-x, y, s * z), (x, y, s * z)], (0, 0, s), 0.022, 0.004, VIEIL_OR)
    if embleme:
        signe(o, 2, embleme, (0, haut * 0.56, z + 0.007), Z, 0.12)
    return b.merge(o, at, yaw)


def aviron(b, a, z, rng, mat='bois', tint=(0.84, 0.82, 0.78), pale=(0.20, 0.34, 0.42)):
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    L_ = np.linalg.norm(z - a)
    tube(b, mat, [a, a + d * 0.10, a + d * 0.14, a + d * L_ * 0.72], (0.016, 0.017, 0.021, 0.018), 7, tint=tint, rng=rng)
    p = [a + d * L_ * q for q in (0.70, 0.78, 0.90, 1.0)]
    sweep(b, mat, p, np.array(((-1, 0), (-0.6, 0.16), (0.6, 0.16), (1, 0), (0.6, -0.16), (-0.6, -0.16))) * 0.052, Y, np.asarray(pale) * 1.6, rng, scale=[(0.34, 1.9), (0.80, 1.3), (1.0, 0.8), (0.82, 0.5)])
    return b


def nasse(b, at, long, r, rng, yaw=0.0):
    """Nasse à crabes : des arceaux de bois, un filet, une corde."""
    o = Bag()
    a = np.linspace(0, np.pi, 11)
    for q in (-0.5, -0.17, 0.17, 0.5):
        tube(o, 'bois', np.stack([np.full(11, q * long), np.sin(a) * r * 1.25, np.cos(a) * r], 1), 0.0085, 6, tint=(0.62, 0.56, 0.50), rng=rng)
    for y, z in ((0.006, -1), (0.006, 0), (0.006, 1)):
        poutre(o, 'bois', (-long / 2 - 0.02, y, z * r), (long / 2 + 0.02, y, z * r), 0.030, 0.014, Y, (0.66, 0.60, 0.54), 0.003, rng)
    for q in (0.25, 0.5, 0.75):
        t = q * np.pi
        tube(o, 'bois', [(-long / 2, np.sin(t) * r * 1.25, np.cos(t) * r), (long / 2, np.sin(t) * r * 1.25, np.cos(t) * r)], 0.0075, 5, tint=(0.62, 0.56, 0.50), rng=rng)
    P = np.stack([np.stack([np.full(11, q * long), np.sin(a) * r * 1.27, np.cos(a) * r * 1.02], 1) for q in (-0.5, -0.17, 0.17, 0.5)], 0)
    sheet(o, 'filet', P, (0.62, 0.66, 0.60))
    for s in (-1, 1):
        c = np.vstack([P[0 if s < 0 else -1], [(s * long / 2, 0, 0)]])
        for f in ([(i, i + 1, 11) for i in range(10)],):
            o.add('filet', c, f, c[:, (2, 1)] / 0.9, (0.62, 0.66, 0.60))
    return b.merge(o, at, yaw)


# --- Autour des tonneaux ----------------------------------------------------------------------------------------------------

def frise_ronde(b, fam, nom, rayon, y0, y1, tint=1.0, n=30, retrait=0.002, tour=(0, 360), part=(0.0, 1.0)):
    """Bande sculptée autour d'une forme ronde ; rayon(y) rend son rayon."""
    a = np.radians(np.linspace(*tour, n + 1))
    P = np.stack([np.stack([np.sin(a) * (rayon(y) + retrait), np.full(n + 1, y), np.cos(a) * (rayon(y) + retrait)], 1) for y in (y1, (y0 + y1) / 2, y0)], 1)
    N = np.broadcast_to(np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None], P.shape)
    s = a * rayon((y0 + y1) / 2)
    tours = max(1, round(s[-1] / 0.96 * 4)) / 4 if abs(tour[1] - tour[0]) > 359 else s[-1] / 0.96                        # l'image se referme sur elle-même
    row = V.FRISES[fam].index(nom)
    v = (row + 0.012 + 0.976 * (part[0] + (part[1] - part[0]) * np.linspace(0, 1, 3))) / 8
    uv = np.stack(np.meshgrid((a - a[0]) / (a[-1] - a[0]) * tours, v, indexing='ij'), -1)
    return grid(b, 'frise%d' % fam, P, uv, np.broadcast_to(teinte(tint), P.shape), N)


def signe_rond(b, fam, nom, r, y, haut, cap=0.0, tint=DORE, retrait=0.003, n=7):
    """Emblème peint sur une forme ronde, tourné vers « cap » (0 : devant)."""
    a = np.radians(cap) + np.linspace(-0.5, 0.5, n) * haut / r
    P = np.stack([np.stack([np.sin(a) * (r + retrait), np.full(n, q), np.cos(a) * (r + retrait)], 1) for q in (y + haut / 2, y - haut / 2)], 1)
    return signe_sur(b, fam, nom, P, tint)


def poignee(b, at, n, r=0.035, mat='forge', tint=FER):
    """Anneau de fer sur sa plaque."""
    n = unit(n)
    m = face(n)
    block(b, mat, np.asarray(at, float) + n * 0.004, (0.045, 0.050, 0.008), tint, m, 0.003)
    anneau(b, mat, np.asarray(at, float) + n * 0.018 - Y * r * 0.86, n + Y * 0.12, r, 0.006, np.clip(teinte(tint) * 1.15, 0, 1), 12, 5)
    return b


def robinet(b, at, sens, mat='laiton', tint=OR, k=1.0):
    """Cannelle : un tube, sa clé, son bec."""
    o = Bag()
    tournage(o, mat, np.array([(0.018, 0.0), (0.018, 0.018), (0.012, 0.024), (0.012, 0.080), (0.016, 0.086), (0.016, 0.104), (0.0, 0.108)]) * k, axe=Z, cotes=9, tint=tint)
    tube(o, mat, np.array([(0, 0, 0.092), (0, -0.030, 0.094), (0, -0.046, 0.094)]) * k, (0.010 * k, 0.009 * k, 0.010 * k), 8, tint=tint)
    tube(o, mat, np.array([(0, 0.010, 0.062), (0, 0.045, 0.062)]) * k, 0.006 * k, 6, tint=tint)
    poutre(o, mat, np.array((-0.026, 0.047, 0.062)) * k, np.array((0.026, 0.047, 0.062)) * k, 0.012 * k, 0.014 * k, Y, tint, 0.003)
    return b.merge(o, at, matrix=face(sens))


def maillet(b, at, yaw=0.0, k=1.0, tint=VIEUX, rng=None):
    o = Bag()
    tournage(o, 'chene', np.array([(0.036, 0.0), (0.043, 0.008), (0.043, 0.118), (0.036, 0.126), (0, 0.126)]) * k, (-0.063 * k, 0.043 * k, 0), X, 10, tint, rng)
    tournage(o, 'forge', np.array([(0.044, 0.0), (0.046, 0.002), (0.046, 0.014), (0.044, 0.016)]) * k, (-0.050 * k, 0.043 * k, 0), X, 12, FER)
    tournage(o, 'forge', np.array([(0.044, 0.0), (0.046, 0.002), (0.046, 0.014), (0.044, 0.016)]) * k, (0.036 * k, 0.043 * k, 0), X, 12, FER)
    tube(o, 'chene', np.array([(0, 0.043, 0.03), (0, 0.034, 0.18), (0, 0.016, 0.34)]) * k, np.array((0.013, 0.012, 0.015)) * k, 7, tint=np.clip(teinte(tint) * 1.2, 0, 1), rng=rng)
    return b.merge(o, at, yaw)


def louche(b, bas, haut, r=0.052, mat='chene', tint=VIEUX, rng=None):
    """Louche de bois : son creux en bas, sa queue recourbée en haut."""
    bas, haut = np.asarray(bas, float), np.asarray(haut, float)
    d = unit(haut - bas)
    tube(b, mat, spline([bas, bas + d * 0.10, haut, haut + d * 0.02 + unit(np.cross(d, Y) if abs(d[1]) < 0.98 else X) * 0.05], 8), (0.011, 0.010, 0.010, 0.007), 7, flat=0.8, tint=tint, rng=rng)
    t = np.linspace(-1.4, 0.35, 5)
    tournage(b, mat, [(0, -r)] + [(np.cos(q) * r, np.sin(q) * r) for q in t[1:]] + [(np.cos(0.35) * r * 0.84, np.sin(0.35) * r), (r * 0.5, -r * 0.5), (0, -r * 0.65)], bas, Y, 10, tint, rng)
    return b


def corne(b, at, sens, long=0.24, r=0.030, haut=Y, mat='os', tint=(0.58, 0.52, 0.45), bout=(0.20, 0.18, 0.17), cercle=('forge', FER_CLAIR), creux=True):
    """Corne à boire : sa bouche en « at », tournée vers l'opposé de « sens » ; elle se courbe vers « haut »."""
    at, d, u = np.asarray(at, float), unit(sens), unit(haut)
    p = spline([at, at + d * long * 0.38 - u * long * 0.02, at + d * long * 0.76 + u * long * 0.10, at + d * long + u * long * 0.34], 9)
    c = mix(np.asarray(tint, float), np.asarray(bout, float), np.linspace(0, 1, 9)[:, None] ** 1.6)
    k = 8
    a = np.linspace(0, 2 * np.pi, k + 1)
    rr = along((r, r * 0.88, r * 0.56, r * 0.12), 9)
    dd = unit(np.gradient(p, axis=0))
    w = unit(np.cross(dd, u))
    nn = np.cross(w, dd)
    P = p[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * w[:, None] + np.sin(a)[None, :, None] * nn[:, None])
    N = np.cos(a)[None, :, None] * w[:, None] + np.sin(a)[None, :, None] * nn[:, None]
    e1, e2 = P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]
    grid(b, mat, P, np.stack([np.repeat((lengths(p) / 0.4)[:, None], k + 1, 1), np.repeat((a * r / 0.4)[None], 9, 0)], -1), np.repeat(c[:, None], k + 1, 1), N, np.dot(np.cross(e1, e2), N[0, 0]) > 0)
    m = vers(-d)
    for q in (0.012, 0.36):
        i = q * long
        rq = np.interp(q, np.linspace(0, 1, 9), rr) + 0.0015
        tournage(b, cercle[0], [(rq * 0.98, -0.011), (rq + 0.002, -0.009), (rq + 0.002, 0.009), (rq * 0.98, 0.011)], at + d * i - u * (0.004 if q > 0.1 else 0), d, 10, cercle[1])
    if creux:
        v = np.stack([np.sin(a[:-1]) * r * 0.97, 0 * a[:-1], np.cos(a[:-1]) * r * 0.97], 1) @ m.T + at
        b.add(mat, v, [(0, i, i + 1) for i in range(1, k - 1)], v[:, :2], (0.16, 0.10, 0.07), np.broadcast_to(-d, v.shape))
    return b


def gobelet(b, at, r=0.036, h=0.095, mat='laiton', tint=OR, vin=(0.34, 0.06, 0.06)):
    tournage(b, mat, np.array([(0.0, 0.0), (0.78, 0.0), (0.80, 0.05), (0.30, 0.14), (0.24, 0.34), (0.42, 0.42), (0.92, 0.56), (1.0, 0.80), (0.96, 1.0), (0.86, 1.0), (0.84, 0.90), (0.0, 0.90)]) * (r, h), at, cotes=12, tint=np.array([teinte(tint)] * 10 + [teinte(vin)] * 2))
    return b


def bougie(b, at, h=0.12, r=0.015, mat=('laiton', OR), pied=True, lumiere=True):
    o = Bag()
    if pied:
        tournage(o, mat[0], np.array([(0, 0), (0.046, 0), (0.048, 0.006), (0.018, 0.014), (0.012, 0.050), (0.026, 0.060), (0.026, 0.066), (r, 0.068), (0, 0.068)]), cotes=12, tint=mat[1])
    y = 0.066 if pied else 0
    tournage(o, 'lisse', [(r, y), (r, y + h * 0.95), (r * 0.7, y + h), (0, y + h * 0.985)], cotes=9, tint=(0.96, 0.90, 0.74))
    tournage(o, 'lueur', [(0, 0), (0.0075, 0.010), (0.0055, 0.026), (0, 0.044)], (0, y + h + 0.004, 0), cotes=6, tint=(1.0, 0.82, 0.42))
    if lumiere:
        o.halos.append([0, y + h + 0.02, 0, 'ffb050', 0.34])
        o.lights.append([0, y + h + 0.06, 0, 'ffa550', 2.6, 0.7])
    return b.merge(o, at)


def jupe(b, r, y, tombe, tint, mat='brocart', plis=9, bord=None, rng=None, evase=1.13, n=54):
    """Nappe ronde posée sur un tonneau : le dessus à plat, le tour en plis."""
    rng = rng or np.random.default_rng(3)
    a = np.linspace(0, 2 * np.pi, n + 1)
    ph = rng.uniform(0, 6.28)
    q = np.array((0.0, 0.10, 0.35, 0.70, 1.0))
    wave = np.sin(a * plis + ph) + 0.35 * np.sin(a * (plis * 2 + 1) + ph * 2)
    rows = [np.stack([np.sin(a) * k * r, np.full(n + 1, y + 0.004), np.cos(a) * k * r], 1) for k in (0.0, 0.55, 0.96)]
    for t in q[1:]:
        R = r * (1.0 + (evase - 1) * t) + 0.012 + 0.020 * t * wave
        rows.append(np.stack([np.sin(a) * R, y + 0.002 - tombe * t * (1 + 0.035 * np.sin(3 * a + ph)), np.cos(a) * R], 1))
    P = np.stack(rows, 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))])
    uv = np.stack([np.repeat((a * r / TILE[mat][0])[:, None], len(s), 1), np.repeat((s / TILE[mat][1])[None], n + 1, 0)], -1)
    uv[:, :3] = P[:, :3, (0, 2)] / TILE[mat][0]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    N = unit(np.cross(e2, e1))
    N[:, :3] = Y
    c = teinte(tint) * (1 + 0.16 * (wave[:, None] * np.array((0, 0, 0, 0.3, 0.6, 0.9, 1.0))[None])[..., None])
    if not bord:
        grid(b, mat, P, uv, np.clip(c, 0, 1), N, False)
        return b
    k = 0.84                                                                                       # le galon : le bas de l'étoffe, dans une autre matière
    cut = P[:, -2] * (1 - k) + P[:, -1] * k
    grid(b, mat, np.concatenate([P[:, :-1], cut[:, None]], 1), np.concatenate([uv[:, :-1], (uv[:, -2] * (1 - k) + uv[:, -1] * k)[:, None]], 1), np.clip(c, 0, 1), N, False)
    bm, bc = bord
    Q = np.stack([cut, P[:, -1]], 1)
    grid(b, bm, Q, np.stack([np.repeat((a * r / TILE[bm][0])[:, None], 2, 1), np.repeat(np.array((0.0, 0.08))[None], n + 1, 0)], -1), np.clip(np.broadcast_to(teinte(bc), Q.shape) * (1 + 0.16 * wave)[:, None, None], 0, 1), N[:, -2:], False)
    return b


# --- La mer ---------------------------------------------------------------------------------------------------------------------

def crabe(b, at, k=0.10, yaw=0.0, tint=(0.66, 0.36, 0.26)):
    """Petit crabe, pinces devant (+z) ; k : largeur de sa carapace."""
    o = Bag()
    T = np.asarray(tint, float)
    n, m = 16, 6
    a = np.linspace(0, 2 * np.pi, n + 1)
    for top in (1, -1):                                                                             # la carapace : large devant, dentelée, bombée ; le ventre pâle
        q = np.linspace(0, 1, m)
        R = (1 + 0.05 * np.where(np.cos(a) > -0.2, np.cos(a * 9), 0))[:, None] * q[None]
        x = np.sin(a)[:, None] * R * 0.50 * (1 + 0.10 * np.cos(a))[:, None]
        z = np.cos(a)[:, None] * R * 0.36
        h = (0.17 if top > 0 else -0.09) * (1 - q[None] ** 2.6) + 0.014 * np.sin(x * 30) * np.sin(z * 26) * top
        P = np.stack([x, 0.20 + h, z], -1)
        P[-1] = P[0]
        N = unit(np.stack([x * 1.1 * q[None], np.full_like(x, 0.55 * top), z * 1.6 * q[None]], -1))
        c = mix(T * 1.10, T * 0.72, (np.exp(-((x * 0.9) ** 2 + (z + 0.05) ** 2) / 0.02))[..., None]) if top > 0 else np.broadcast_to((0.90, 0.80, 0.68), P.shape)
        c = mix(c, np.asarray((0.94, 0.80, 0.62)), (q[None] ** 8 * 0.45 * np.ones((n + 1, 1)))[..., None])
        grid(o, 'croute', P, np.stack([x, z], -1) / 0.5, np.clip(c, 0, 1), N, top < 0)
    for s in (-1, 1):
        for i, t in enumerate((-0.80, -0.35, 0.05, 0.40)):                                              # quatre pattes plates et courtes
            d = np.array((s * np.cos(t), 0, -np.sin(t) * -1.0))
            d = np.array((s * np.cos(t), 0, np.sin(t) - 0.10))
            q = np.array((s * 0.36, 0.19, d[2] * 0.30))
            tube(o, 'croute', [q, q + d * 0.20 + (0, 0.10, 0), q + d * 0.36 + (0, -0.06, 0), q + d * 0.44 + (0, -0.19, 0)], (0.055, 0.052, 0.034, 0.008), 6, flat=0.65, tint=np.stack([T * 0.95, T, T * 1.1, np.minimum(T * 1.5, 1)]))
        q = np.array((s * 0.34, 0.20, 0.22))                                                             # les pinces, repliées devant la bouche
        tube(o, 'croute', [q, q + (s * 0.17, 0.03, 0.10), q + (s * 0.16, 0.02, 0.24)], (0.060, 0.075, 0.060), 7, tint=T)
        g = q + (s * 0.16, 0.02, 0.24)
        tube(o, 'croute', [g, g + (-s * 0.05, 0.01, 0.11), g + (-s * 0.17, 0.0, 0.20), g + (-s * 0.29, -0.01, 0.20)], (0.060, 0.100, 0.066, 0.010), 8, flat=0.72, tint=np.stack([T, T * 1.08, T * 1.2, (0.25, 0.18, 0.16)]))
        tube(o, 'croute', [g + (-s * 0.07, 0.0, 0.07), g + (-s * 0.17, -0.01, 0.10), g + (-s * 0.27, -0.01, 0.155)], (0.030, 0.030, 0.007), 6, tint=np.stack([T, T * 1.2, (0.25, 0.18, 0.16)]))
        tube(o, 'croute', [(s * 0.09, 0.24, 0.34), (s * 0.10, 0.31, 0.38)], (0.016, 0.014), 5, tint=T)
        boule(o, 'glacis', (s * 0.10, 0.325, 0.385), 0.024, (0.08, 0.08, 0.09), 7, 5)
    return b.merge(o, at, yaw, scale=k)


def coquille(b, at, normal=Y, k=0.07, haut=None, tint=(0.92, 0.80, 0.70), fine=False):
    """Coquille en éventail, posée à plat (haut : le côté de sa charnière si on la dresse). fine : côtes et bord festonné bien nets, pour une grande."""
    m = face(normal, haut if haut is not None else (Z if abs(unit(normal)[2]) < 0.9 else Y))
    u, v = np.linspace(-1, 1, 57 if fine else 15), np.linspace(0, 1, 9 if fine else 5)
    U, W = np.meshgrid(u, v, indexing='ij')
    a = U * 1.15
    r = (0.08 + 0.92 * W) * (1 - 0.10 * U ** 2) + (0.028 * np.cos(U * 7 * np.pi) * W ** 3 if fine else 0)
    P = np.stack([np.sin(a) * r * 0.58, np.cos(a) * r - 0.38, 0.22 * np.sin(np.pi * np.clip(W * 0.85 + 0.12, 0, 1)) * (1 - 0.6 * U ** 2) + 0.022 * np.cos(U * 7 * np.pi) * W + 0.02], -1) * k
    c = mix(np.asarray(tint, float), np.asarray(tint, float) * (0.86, 0.62, 0.55), (0.5 + 0.5 * np.sin(W * 14))[..., None] * 0.7)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N = np.where((N[..., 2] < 0)[..., None], -N, N)
    j = len(u) // 2
    flip = np.cross(P[j + 1, 2] - P[j, 2], P[j, 3] - P[j, 2])[2] > 0
    if fine:
        grid(b, 'glacis', P @ m.T + np.asarray(at, float) - m[:, 2] * 0.010 * k, P[..., :2] / 0.5, c * 0.92, -N @ m.T, not flip)
    return grid(b, 'glacis', P @ m.T + np.asarray(at, float), P[..., :2] / 0.5, c, N @ m.T, flip)


def couteau(b, at, sens, long=0.24, plat=Y, manche=('chene', VIEUX), garde=('forge', FER)):
    """Couteau couché : du pommeau vers la pointe ; plat : la normale de sa lame."""
    at, d, n = np.asarray(at, float), unit(sens), unit(plat)
    s = np.cross(n, d)
    tube(b, manche[0], [at, at + d * long * 0.20, at + d * long * 0.40], (0.013, 0.011, 0.012), 7, flat=0.7, up=n, tint=manche[1])
    q = [at + d * long * 0.40 - s * 0.012, at + d * long * 0.40 + s * 0.013, at + d * long * 0.82 + s * 0.013, at + d * long + s * 0.002, at + d * long * 0.72 - s * 0.012]
    for w in (1, -1):
        v = np.array(q) + n * 0.0016 * w
        f = [(0, 1, 2), (0, 2, 4), (4, 2, 3)]
        if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), n * w) < 0:
            f = [t[::-1] for t in f]
        b.add('fer', v, f, np.stack([(v - at) @ d, (v - at) @ s], 1) / 0.5, 1.0, np.broadcast_to(n * w, v.shape))
    block(b, garde[0], at + d * long * 0.40, (0.034, 0.012, 0.012), garde[1], np.stack([s, d, np.cross(s, d)], 1), 0.002)
    return b


# --- La paille et le bois --------------------------------------------------------------------------------------------------------

def gerbe(b, at, h=0.95, r=0.12, rng=None, tint=(1.0, 0.98, 0.92), lien=(0.62, 0.12, 0.09), penche=0.0, yaw=0.0, epis=True):
    """Gerbe de blé debout, serrée à mi-hauteur ; penche : degrés."""
    rng = rng or np.random.default_rng(4)
    o = Bag()
    n = 16
    a = np.linspace(0, 2 * np.pi, n + 1)
    t = np.array((0.0, 0.02, 0.22, 0.42, 0.50, 0.58, 0.76, 0.90))
    q = np.array((1.05, 1.10, 0.86, 0.62, 0.58, 0.64, 1.02, 1.28))
    ph = rng.uniform(0, 6.28, 2)
    R = r * q[None] * (1 + 0.05 * np.sin(5 * a[:, None] + ph[0]) + 0.04 * np.sin(8 * a[:, None] + ph[1] + 3 * t[None]))
    P = np.stack([np.sin(a)[:, None] * R, np.repeat((t * h)[None], n + 1, 0), np.cos(a)[:, None] * R], -1)
    P[-1] = P[0]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    uv = np.stack([-np.repeat((t * h / 1.2)[None], n + 1, 0), np.repeat((a * r / 1.2)[:, None], len(t), 1)], -1) * 1.6 + rng.random(2)
    c = teinte(tint) * np.interp(t, (0, 0.2, 0.5, 0.6, 1), (0.72, 0.95, 0.78, 0.95, 1.0))[None, :, None]
    grid(o, 'chaume', P[:, ::-1], uv[:, ::-1], np.clip(np.broadcast_to(c, P.shape), 0, 1)[:, ::-1], unit(np.cross(e1, e2))[:, ::-1])
    if epis:
        k = 26
        g = np.linspace(0, 2 * np.pi, k, endpoint=False) + rng.uniform(-0.1, 0.1, k)
        for ring, count, lift in ((1.12, k, 0.80), (0.66, k // 2, 0.88), (0.25, k // 4, 0.92)):
            aa = g[:: k // count]
            out = np.stack([np.sin(aa), 0 * aa, np.cos(aa)], 1)
            cartes(o, 'fetus', out * r * ring + Y * h * lift, out * 0.42 * ring + Y, np.stack([np.cos(aa), 0 * aa, -np.sin(aa)], 1), 0.25, (2, 3), np.clip(teinte(tint) * 1.05, 0, 1), rng, unit(out + 0.8 * Y), 0.10, 1.5)
    ring = np.stack([np.sin(a[:-1]) * r * 0.62, np.full(n, h * 0.485), np.cos(a[:-1]) * r * 0.62], 1)
    for y in (-0.014, 0.0, 0.014):
        cord(o, np.vstack([ring, ring[:1]]) + (0, y, 0), 0.0075, 4, np.asarray(lien) * 1.5)
    noeud(o, ring[2], 0.009, 0.13, unit(ring[2] * (1, 0, 1)), np.asarray(lien) * 1.5, rng)
    return b.merge(o, at, matrix=turn(yaw) @ turn(0, penche))


def buche(b, a, z, r, rng, bout=1, mat='ecorce', tint=(0.60, 0.56, 0.53), fendue=False, cotes=9, tourne=0.0):
    """Une bûche ronde, ou fendue en quartier (fendue : angle de l'écorce, en degrés, 0 pour une ronde)."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    c = tints(rng, tint, 0.14)
    if not fendue:
        k = np.linspace(0, 2 * np.pi, cotes, endpoint=False) + tourne
        s = np.stack([-np.cos(k), np.sin(k)], 1) * r * (1 + rng.uniform(-0.06, 0.06, cotes))[:, None]
        return prisme(b, mat, [a, z], s, Y, c, None, rng, None, None, True, bout, (1.0, 0.97, 0.92))
    k = np.linspace(-fendue / 2, fendue / 2, 4) * np.pi / 180 + tourne
    s = np.vstack([np.stack([-np.cos(k), np.sin(k)], 1) * r, [(0.0, 0.0)]]) - np.array((-np.cos(tourne), np.sin(tourne))) * r * 0.5
    d = unit(z - a)
    w, n = np.cross(d, Y), Y
    prisme(b, mat, [a, z], s, Y, c, (1, 1, 1, None, None), rng, caps=False)
    prisme(b, 'chene', [a, z], s, Y, tints(rng, (1.0, 0.98, 0.94), 0.10), (None, None, None, 1, 1), rng, caps=False)
    for o, sg in ((a, -1), (z, 1)):
        v = o + s[:, :1] * w + s[:, 1:] * n
        f = [(4, i, i + 1) for i in range(3)]
        if np.dot(np.cross(v[f[1][1]] - v[4], v[f[1][2]] - v[4]), d) * sg < 0:
            f = [t[::-1] for t in f]
        cell = np.array(divmod(bout, 2)[::-1], float) * 0.5 + 0.25
        b.add('bout', v, f, cell + (s - s[4]) * 0.19 / r, tints(rng, (1.0, 0.97, 0.92), 0.08), np.broadcast_to(d * sg, v.shape))
    return b


def meule(b, at, rx, rz, h, rng, tint=(1.0, 0.96, 0.86), n=26, rangs=9, brins=150, galbe_=None, mat='paille', long=0.17, cellules=(0, 1)):
    """Un tas de foin arrondi et ses brins qui dépassent. Rend la fonction P(angle en degrés, hauteur 0..1) -> (point, normale)."""
    at = np.asarray(at, float)
    a = np.linspace(0, 2 * np.pi, n + 1)
    t = np.concatenate([np.linspace(0, 0.90, rangs - 1), (0.945, 0.975, 0.992, 1.0)])
    rangs = len(t)
    galbe_ = galbe_ or ((0, 0.12, 0.35, 0.62, 0.82, 0.94, 1.0), (0.93, 1.0, 1.0, 0.86, 0.60, 0.34, 0.03))
    ta, qa = (list(z) for z in galbe_)                                                                    # le sommet s'arrondit au lieu de finir en pointe
    qa_ = lambda x: float(np.interp(x, ta, qa))
    m0 = qa_(0.90)
    haut = [(z, m0 * np.sqrt(max(1 - ((z - 0.90) / 0.10) ** 2.2, 0)) * (1 - 0.10 * (z - 0.90) / 0.10)) for z in (0.90, 0.925, 0.95, 0.97, 0.985, 0.995, 1.0)]
    galbe_ = ([z for z in ta if z < 0.90] + [z for z, _ in haut], [w for z, w in zip(ta, qa) if z < 0.90] + [max(w, 0.02) for _, w in haut])
    q = np.interp(t, *galbe_)
    k = rng.uniform(0, 6.28, 6)

    def forme(A, T, Q):
        lump = 0.040 * np.sin(3 * A + k[0] + 2 * T) + 0.030 * np.sin(5 * A + k[1] - 5 * T) + 0.018 * np.sin(9 * A + k[2] + 9 * T)
        r = Q * (1 + lump)
        c, s = np.sin(A), np.cos(A)
        sup = (np.abs(c) ** 2.6 + np.abs(s) ** 2.6) ** (-1 / 2.6)                                    # plus carré qu'une ellipse
        return np.stack([c * r * rx * sup, T * h * (1 + 0.03 * np.sin(4 * A + k[3]) * (1 - T ** 3)), s * r * rz * sup], -1) + at
    A, T = np.meshgrid(a, t, indexing='ij')
    P = forme(A, T, np.repeat(q[None], n + 1, 0))
    P[:, -1] = np.stack([at[0] + (P[:, -1, 0] - at[0]) * 0.02, np.full(n + 1, at[1] + h), at[2] + (P[:, -1, 2] - at[2]) * 0.02], 1)          # le faîte, fermé
    P[-1] = P[0]
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    e1[0] = e1[-1] = (P[1] - P[-2]) / 2
    N = unit(np.cross(e1, e2))
    N[:, -1] = Y
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[n // 8], axis=0), axis=1))])
    uv = np.stack([np.repeat((a * (rx + rz) / 2 / TILE[mat][0])[:, None], rangs, 1), -np.repeat((s / TILE[mat][1])[None], n + 1, 0)], -1)
    c = teinte(tint) * (0.90 + 0.14 * np.sin(4 * A + 6 * T + k[4])[..., None] * np.sin(7 * A + k[5])[..., None]) * np.interp(T, (0, 0.2, 1), (0.74, 0.95, 1.05))[..., None]
    grid(b, mat, P[:, ::-1], uv[:, ::-1], np.clip(c, 0, 1)[:, ::-1], N[:, ::-1])

    def ou(angle, haut):
        A_, T_ = np.radians(np.asarray(angle, float)), np.asarray(haut, float)
        p = forme(A_, T_, np.interp(T_, *galbe_))
        e = 1e-2
        u = forme(A_ + e, T_, np.interp(T_, *galbe_)) - forme(A_ - e, T_, np.interp(T_, *galbe_))
        w = forme(A_, np.minimum(T_ + e, 1), np.interp(np.minimum(T_ + e, 1), *galbe_)) - forme(A_, np.maximum(T_ - e, 0), np.interp(np.maximum(T_ - e, 0), *galbe_))
        return p, unit(np.cross(u, w))
    if brins:
        p, m = ou(rng.uniform(0, 360, brins), rng.uniform(0.02, 0.97, brins) ** 0.9)
        d = m * 0.55 - Y * 0.75 + rng.normal(0, 0.35, m.shape)
        cartes(b, 'fetus', p - m * 0.010, d, np.cross(m, d), long * rng.uniform(0.7, 1.35, brins), cellules, np.clip(teinte(tint) * 1.05, 0, 1), rng, unit(m + 0.3 * Y), 0.0, 1.8)
    return ou


def fourche(b, bas, haut, rng, dents=3, large=0.17, tint=BLOND, mat='chene'):
    """Fourche de bois : ses dents en bas."""
    bas, haut = np.asarray(bas, float), np.asarray(haut, float)
    d = unit(haut - bas)
    s = unit(np.cross(d, Z if abs(d[2]) < 0.9 else X))
    n = np.cross(s, d)
    k = bas + d * 0.30
    tube(b, mat, [k, (k + haut) / 2 + n * 0.010, haut], (0.015, 0.015, 0.013), 7, 4, tint=tint, rng=rng)
    for i in range(dents):
        q = (i / (dents - 1) * 2 - 1) if dents > 1 else 0
        tube(b, mat, spline([k + d * 0.02, k - d * 0.06 + s * q * large * 0.42, k - d * 0.18 + s * q * large * 0.5 - n * 0.012, bas + s * q * large * 0.44 - n * 0.045], 7), (0.0115, 0.0105, 0.009, 0.003), 6, tint=np.clip(teinte(tint) * 0.95, 0, 1), rng=rng)
    ligature(b, k + d * 0.02, d, 0.016, 0.05, 0.006, 0.8)
    return b


def faucille(b, at, plat, haut, k=0.26, rng=None, manche=('chene', MIEL)):
    """Faucille : plat, la normale de sa lame ; haut, où va le manche."""
    m = face(plat, haut)
    a = np.radians(np.linspace(-75, 175, 13))
    r = k * 0.5
    out = np.stack([np.cos(a) * r, np.sin(a) * r - r * 0.4, 0 * a], 1)
    w = np.interp(np.linspace(0, 1, 13), (0, 0.15, 0.7, 1), (0.016, 0.028, 0.024, 0.002))
    c = np.array((0, -r * 0.4, 0))
    inn = c + (out - c) * (1 - w / r)[:, None]
    for s in (1, -1):
        P = np.stack([out, inn], 1) + (0, 0, s * 0.0016)
        col = np.stack([np.full((13, 3), 0.85), np.full((13, 3), 1.0)], 1)
        grid(b, 'fer', P @ m.T + np.asarray(at, float), P[..., :2] / 0.5, col, np.broadcast_to(m[:, 2] * s, P.shape), s > 0 if np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[2] > 0 else s < 0)
    p = out[0]
    d = unit(np.array((0.25, -1.0, 0)))
    tube(b, manche[0], np.array([p - d * 0.01, p + d * 0.05, p + d * 0.13]) @ m.T + np.asarray(at, float), (0.010, 0.014, 0.012), 7, tint=manche[1], rng=rng)
    return b


# --- Le marché ---------------------------------------------------------------------------------------------------------------------

def auvent(b, arriere, avant, teintes, larges=9, creux=0.05, mat='laine', valance=0.20, feston='rond', nv=7, bord=None, vent=0.0, rng=None):
    """Toile tendue entre deux barres (deux points chacune, de gauche à droite vu de devant), et son volant. feston : « rond », « creneau », « loques »."""
    rng = rng or np.random.default_rng(6)
    a0, a1, f0, f1 = (np.asarray(p, float) for p in (*arriere, *avant))
    sub = 6 if valance else 2
    n = larges * sub
    u, v = np.linspace(0, 1, n + 1), np.linspace(0, 1, nv)
    U, W = np.meshgrid(u, v, indexing='ij')
    P = (a0 * (1 - U)[..., None] + a1 * U[..., None]) * (1 - W)[..., None] + (f0 * (1 - U)[..., None] + f1 * U[..., None]) * W[..., None]
    P = P - Y * (creux * (4 * W * (1 - W) + 0.9 * np.sin(U * np.pi * larges * 0.5) ** 2 * W * (1 - W)))[..., None]
    if vent:
        P = P + Y * (vent * np.sin(U * 9 + W * 5) * W * (1 - W) * 4)[..., None]
    col = [np.asarray(teintes[(k // sub) % len(teintes)], float) for k in range(n)]
    sheet(b, mat, P, columns=col)
    if valance:
        t = (np.arange(n + 1) % sub) / sub
        if feston == 'rond':
            long = valance * (0.55 + 0.45 * np.sqrt(np.maximum(1 - (2 * t - 1) ** 2, 0)))
        elif feston == 'creneau':
            long = np.full(n + 1, valance)
        else:
            long = valance * rng.uniform(0.45, 1.15, n + 1)
        d = unit(f1 - f0)
        out = unit(np.cross(d, Y))
        out = out if np.dot(out, f0 - a0) > 0 else -out
        for k in range(larges):
            i = np.arange(k * sub, (k + 1) * sub + 1)
            top = P[i, -1]
            tube(b, mat, top + out * 0.004, 0.0115, 6, tint=np.asarray(teintes[k % len(teintes)], float) * 0.92, caps=False)        # l'ourlet, sur la barre
            L_ = long[i].copy()
            if feston == 'rond':
                L_[-1] = valance * 0.55
            if feston == 'creneau':
                L_[:] = valance if k % 2 == 0 else valance * 0.58
            q = np.stack([top, top - Y * (L_ * 0.5)[:, None] + out * (0.012 + 0.010 * np.sin(i * 0.9))[:, None], top - Y * L_[:, None] + out * (0.004 + 0.022 * np.sin(i * 0.7 + 1))[:, None]], 1)
            sheet(b, mat, q, np.asarray(teintes[k % len(teintes)], float) * 0.96)
            if bord:
                tube(b, bord[0], q[:, -1] + out * 0.002, bord[2] if len(bord) > 2 else 0.007, 5, tint=bord[1], caps=False)
    return P


def balance(b, at, h=0.42, large=0.34, yaw=0.0, mat='laiton', tint=OR, penche=0.10):
    """Balance à deux plateaux."""
    o = Bag()
    tournage(o, mat, np.array([(0, 0), (0.075, 0), (0.078, 0.010), (0.034, 0.024), (0.014, 0.050), (0.010, h * 0.55), (0.018, h * 0.60), (0.010, h * 0.66), (0.008, h * 0.96), (0.018, h), (0.010, h + 0.025), (0, h + 0.030)]), cotes=12, tint=tint)
    a, c = np.array((-large / 2, h - 0.02 + penche * large / 2, 0)), np.array((large / 2, h - 0.02 - penche * large / 2, 0))
    tube(o, mat, spline([a, (0, h - 0.004, 0), c], 9), (0.0045, 0.009, 0.0045), 6, tint=tint)
    for p in (a, c):
        y = p[1] - 0.20
        for q in range(3):
            t = 2 * np.pi * q / 3
            tube(o, mat, [p, (p[0] + np.sin(t) * 0.062, y, np.cos(t) * 0.062)], 0.0016, 3, tint=np.asarray(teinte(tint)) * 0.8, caps=False)
        tournage(o, mat, [(0, -0.018), (0.040, -0.014), (0.066, 0.0), (0.069, 0.003), (0.062, 0.002), (0.036, -0.009), (0, -0.012)], (p[0], y, 0), cotes=14, tint=tint)
    return b.merge(o, at, yaw)


def ballot_de_peaux(b, a, z, r, rng, tint=(0.80, 0.76, 0.72), mat='fourrure', liens=2, corde=1.0):
    """Peaux roulées, le poil dehors, deux liens."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    m = vers(d)
    L_ = np.linalg.norm(z - a)
    ang = np.linspace(0, 2 * np.pi, 15)
    ys = np.linspace(0, L_, 7)
    pinch = 1 - 0.14 * sum(np.exp(-((ys / L_ - q) / 0.07) ** 2) for q in ((0.25, 0.75) if liens == 2 else (0.5,)))
    bump = 1 + 0.05 * np.sin(3 * ang[:, None] + ys[None] * 6) + 0.03 * np.sin(5 * ang[:, None])
    P = np.stack([np.sin(ang)[:, None] * r * pinch * bump, np.repeat(ys[None], 15, 0), np.cos(ang)[:, None] * r * pinch * bump], -1)
    P[-1] = P[0]
    N = np.stack([np.repeat(np.sin(ang)[:, None], 7, 1), 0 * P[..., 0], np.repeat(np.cos(ang)[:, None], 7, 1)], -1)
    c = tints(rng, tint, 0.08)
    grid(b, mat, P[:, ::-1] @ m.T + a, np.stack([np.repeat((ang * r)[:, None], 7, 1), np.repeat(ys[None], 15, 0)], -1)[:, ::-1] / 0.5, np.broadcast_to(c, P.shape), N[:, ::-1] @ m.T)
    for s, o, j in ((-1, a, 0), (1, z, -1)):
        cartes(b, 'poils', P[:-1, j] @ m.T + a, d * s * 0.7 + (N[:-1, j] @ m.T) * 0.35, np.cross(N[:-1, j] @ m.T, d), 0.055, (0, 1, 2, 3), np.clip(c * 1.05, 0, 1), rng, N[:-1, j] @ m.T, 0.15, 2.4)
        for q, (r0, r1, sh) in enumerate(((r * 0.97, r * 0.70, 0.95), (r * 0.70, r * 0.66, 0.35), (r * 0.62, r * 0.36, 0.85), (r * 0.36, r * 0.32, 0.30), (r * 0.28, 0.003, 0.75))):
            G = np.stack([np.stack([np.sin(ang) * g, np.full(15, s * (0.004 - 0.006 * (q % 2))), np.cos(ang) * g], 1) for g in (r0, r1)], 1) @ m.T + o
            grid(b, 'basane', G, G[..., :2] * 2.5, np.broadcast_to(np.array((0.60, 0.53, 0.47)) * sh, G.shape), np.broadcast_to(d * s, G.shape), s > 0)
    for t in ((0.25, 0.75) if liens == 2 else (0.5,)):
        rr = r * 0.90
        for w in (-0.008, 0.008):
            p = np.stack([np.sin(ang) * rr, np.full(15, t * L_ + w), np.cos(ang) * rr], 1) @ m.T + a
            cord(b, p, 0.0068, 5, corde)
        noeud(b, a + d * t * L_ + unit(Y * 0.6 + np.cross(d, Y)) * rr, 0.009, 0.10, unit(Y * 0.6 + np.cross(d, Y)), corde, rng)
    return b


def bois_de_cerf(b, at, k=0.45, yaw=0.0, crane=True, tint=(0.86, 0.80, 0.70), pointe=(1.0, 0.98, 0.92)):
    """Massacre : deux bois ramifiés sur leur crâne, contre un poteau (le dos vers -z)."""
    o = Bag()
    for s in (-1, 1):
        fut = spline([(s * 0.05, 0.02, 0.03), (s * 0.22, 0.20, 0.10), (s * 0.44, 0.52, 0.16), (s * 0.40, 0.84, 0.24), (s * 0.30, 1.02, 0.34)], 12)
        c = mix(np.asarray(tint), np.asarray(pointe), np.linspace(0, 1, 12)[:, None] ** 2)
        tube(o, 'os', fut, (0.050, 0.043, 0.037, 0.028, 0.008), 7, tint=c)
        for i, v, l in ((1, (s * 0.05, 0.05, 0.36), 0.34), (4, (s * 0.36, 0.10, 0.18), 0.30), (7, (s * 0.34, 0.18, 0.05), 0.30), (9, (s * 0.20, 0.30, -0.12), 0.24)):
            d = unit(v)
            q = fut[i]
            tube(o, 'os', spline([q, q + d * l * 0.55, q + d * l + Y * l * 0.30], 6), (0.032, 0.024, 0.005), 6, tint=mix(np.asarray(tint), np.asarray(pointe), np.linspace(0.2, 1, 6)[:, None]))
    if crane:
        t = np.array((0.0, 0.25, 0.6, 1.0))
        sweep(o, 'os', [(0, 0.12, 0.02), (0, -0.02, 0.10), (0, -0.24, 0.12), (0, -0.42, 0.10)], np.array(((-1, 0), (-0.75, 0.75), (0, 1), (0.75, 0.75), (1, 0), (0.6, -0.5), (-0.6, -0.5))) * 0.095, Z, IVOIRE, scale=[(1.0, 1.0), (1.05, 1.1), (0.72, 0.85), (0.42, 0.5)])
        for s in (-1, 1):
            rivet(o, (s * 0.090, -0.03, 0.12), (s, 0, 0.45), 0.040, 'os', (0.12, 0.10, 0.09), 0.12, 8)
        del t
    return b.merge(o, at, yaw, scale=k)


def filet_jete(b, P, tint=(0.52, 0.60, 0.56), corde=0.85, flotteurs=(), rng=None, bordure=(True, True, True, True), epais=0.0085):
    """Un filet (nu, nv, 3) avec sa corde de bordure et ses flotteurs [rang dans la bordure du bas]."""
    rng = rng or np.random.default_rng(2)
    sheet(b, 'filet', P, tint)
    for on, line in zip(bordure, (P[:, 0], P[-1], P[:, -1], P[0])):
        if on:
            cord(b, line, epais, 5, corde)
    for i in flotteurs:
        boule(b, 'bois', P[i, -1] + (0, 0.004, 0.012), 0.034, tints(rng, (0.86, 0.76, 0.64), 0.1), 8, 5, 0.8, X)
    return b


def bouee(b, at, r=0.085, h=0.20, teintes=((0.70, 0.17, 0.13), (0.94, 0.92, 0.86)), axe=Y, corde=True):
    """Bouée de bois peinte, une boucle de corde au sommet."""
    o = Bag()
    prof = np.array([(0, 0), (0.55, 0.02), (0.90, 0.16), (1.0, 0.36), (1.0, 0.37), (0.92, 0.62), (0.91, 0.63), (0.55, 0.88), (0.18, 1.0), (0, 1.0)]) * (r, h)
    c = np.array([teinte(teintes[k]) for k in (0, 0, 0, 0, 1, 1, 0, 0, 0, 0)])
    tournage(o, 'lisse', prof, cotes=12, tint=c)
    if corde:
        cord(o, [(0, h * 0.97, 0), (0.018, h + 0.035, 0), (0, h + 0.055, 0), (-0.018, h + 0.035, 0), (0, h * 0.97, 0)], 0.0065, 5, 0.95)
    return b.merge(o, at, matrix=vers(axe))


def etoile(b, at, k=0.07, cap=0.0, normal=Y, tint=(0.60, 0.37, 0.28)):
    """Étoile de mer."""
    m = face(normal, Z if abs(unit(normal)[2]) < 0.9 else Y)
    a = np.radians(cap) + np.linspace(0, 2 * np.pi, 11)[:-1]
    r = np.where(np.arange(10) % 2 == 0, 1.0, 0.34)
    rim = np.stack([np.sin(a) * r, np.cos(a) * r, 0 * a], 1) * k
    mid = np.stack([np.sin(a) * r * 0.55, np.cos(a) * r * 0.55, np.where(r > 0.5, 0.13, 0.09)], 1) * k
    v = np.vstack([rim, mid, [(0, 0, 0.20 * k)]])
    f = []
    for i in range(10):
        j = (i + 1) % 10
        f += [(j, i, 10 + i), (j, 10 + i, 10 + j), (10 + j, 10 + i, 20)]
    c = np.vstack([np.repeat([np.asarray(tint) * 0.8], 10, 0), np.repeat([np.asarray(tint)], 10, 0), [np.asarray(tint) * 1.2]])
    return b.add('croute', v @ m.T + np.asarray(at, float), f, v[:, :2] / 0.2, np.clip(c * 1.4, 0, 1))


def charbon(b, at, r, rng, n=16, tint=(0.17, 0.17, 0.19), taille=(0.035, 0.065), mat='roc', haut=0.05):
    """Morceaux de charbon (ou de minerai, de sel) en tas rond."""
    at = np.asarray(at, float)
    for i in range(n):
        q = r * np.sqrt((i + 0.5) / n)
        a = i * 2.4
        k = rng.uniform(*taille)
        block(b, mat, at + (np.sin(a) * q, haut * (1 - (q / r) ** 2) + k * 0.15, np.cos(a) * q), (k, k * 0.8, k * 0.9), tints(rng, tint, 0.18), turn(*rng.uniform(0, 360, 3)), k * 0.18, k * 0.12, rng)
    return b


# --- Le fer ------------------------------------------------------------------------------------------------------------------------

def oriente(v, f, n):
    """Retourne les triangles qui ne regardent pas du côté de n (une direction, ou une normale par point)."""
    v, f = np.asarray(v, float), np.array([tuple(t) for t in f], int)
    n = np.broadcast_to(np.asarray(n, float), v.shape)
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = np.sum(g * n[f].mean(1), 1) < 0
    f[bad] = f[bad][:, ::-1]
    return f


def lame(b, contour, at, u, v, epais=0.008, biseau=0.18, tint=0.62, fil=1.45, mat='fer', centre=None):
    """Une lame plate découpée selon un contour (vu de face, dans le plan u, v), le plat au milieu et un tranchant clair autour."""
    q = np.asarray(contour, float)
    c = q.mean(0) if centre is None else np.asarray(centre, float)
    u, v, at = unit(u), unit(v), np.asarray(at, float)
    n = np.cross(u, v)
    k = len(q)
    inn = c + (q - c) * (1 - biseau)
    for s in (1, -1):
        w = np.vstack([q, inn, [c]])
        z = np.concatenate([np.full(k, 0.0004), np.full(k + 1, epais / 2)]) * s
        P = at + w[:, :1] * u + w[:, 1:] * v + z[:, None] * n
        f = [(k + i, k + (i + 1) % k, 2 * k) for i in range(k)]
        for i in range(k):
            j = (i + 1) % k
            f += [(i, j, k + j), (i, k + j, k + i)]
        t = teinte(tint)
        col = np.vstack([np.repeat([np.clip(t * fil, 0, 1)], k, 0), np.repeat([t], k + 1, 0)])
        d = P[:k] - (at + c[0] * u + c[1] * v)
        nn = np.vstack([unit(n * s + unit(d) * 0.55), np.repeat([n * s], k + 1, 0)])
        b.add(mat, P, oriente(P, f, n * s), w / 0.5, col, nn)
    return b


def fer_de_lance(b, at, sens, long=0.30, large=0.055, plat=Z, tint=0.62, mat='acier', douille=True, forme=((0.0, 0.30), (0.10, 0.42), (0.30, 1.0), (0.62, 0.66), (1.0, 0.03))):
    """Fer de lance à nervure : at au bas de sa feuille."""
    at, d = np.asarray(at, float), unit(sens)
    p = at + d * (np.array([q for q, _ in forme]) * long)[:, None]
    sect = np.array([(-1, 0), (0, 0.17), (1, 0), (0, -0.17)]) * large / 2
    prisme(b, mat, p, sect, plat, tint, (1.35, 0.85, 1.25, 0.95), None, [(w, max(w, 0.4)) for _, w in forme], caps=False)
    if douille:
        tournage(b, mat, [(0.019, -0.10), (0.021, -0.095), (0.015, 0.0), (0.012, 0.05)], at, d, 9, np.asarray(teinte(tint)) * 0.8)
    return b


def hampe(b, bas, haut, rng, r=0.016, mat='chene', tint=FUME, talon=('forge', FER)):
    bas, haut = np.asarray(bas, float), np.asarray(haut, float)
    d = unit(haut - bas)
    tube(b, mat, [bas, (bas + haut) / 2 + rng.uniform(-0.004, 0.004, 3), haut], r, 7, tint=tint, rng=rng)
    if talon:
        tournage(b, talon[0], [(0, -0.02), (r * 0.7, 0.0), (r * 1.12, 0.02), (r * 1.12, 0.07), (r, 0.075)], bas, d, 8, talon[1])
    return d


def lance(b, bas, haut, rng, fer=0.30, large=0.055, plat=Z, tint=FUME, corde=0.8, mat='chene', pennon=None):
    d = hampe(b, bas, haut, rng, 0.0155, mat, tint)
    fer_de_lance(b, np.asarray(haut, float) + d * 0.02, d, fer, large, plat)
    if corde:
        ligature(b, np.asarray(haut, float) - d * 0.14, d, 0.0165, 0.07, 0.006, corde)
    return b


def hallebarde(b, bas, haut, tranchant, rng, k=1.0, tint=MIEL, fer=0.62, clous=('laiton', OR), mat='acier'):
    """Hallebarde : une hache en croissant, un crochet derrière, une pique au bout."""
    haut = np.asarray(haut, float)
    d = hampe(b, bas, haut, rng, 0.0165, 'chene', tint, clous)
    t = unit(np.asarray(tranchant, float) - d * np.dot(tranchant, d))
    n = np.cross(t, d)
    fer_de_lance(b, haut + d * 0.05 * k, d, 0.34 * k, 0.040 * k, n, fer, mat, forme=((0.0, 0.6), (0.12, 1.0), (0.5, 0.62), (1.0, 0.03)))
    a = np.radians(np.linspace(-62, 62, 9))
    arc_ = np.stack([0.215 - 0.055 * (1 - np.cos(a * 1.3)) + 0.010 * np.abs(np.sin(a)), np.sin(a) * 0.165], 1) * k
    croissant = np.vstack([[(0.012, -0.052), (0.075, -0.060)], arc_ + (0.0, 0.0), [(0.075, 0.050), (0.012, 0.046)]])
    lame(b, croissant, haut - d * 0.075 * k, t, d, 0.010, 0.20, fer, mat=mat, centre=(0.105 * k, 0))
    lame(b, np.array([(-0.012, 0.036), (-0.075, 0.030), (-0.150, -0.045), (-0.080, -0.022), (-0.012, -0.040)]) * k, haut - d * 0.075 * k, t, d, 0.010, 0.24, fer, mat=mat, centre=(-0.062 * k, 0.002))
    tournage(b, mat, [(0.021, -0.17), (0.023, -0.165), (0.023, 0.03), (0.017, 0.06)], haut - d * 0.02, d, 8, fer * 0.8)
    for y in (-0.13, -0.04):
        rivet(b, haut + d * y + n * 0.022, n, 0.007, clous[0], clous[1])
        rivet(b, haut + d * y - n * 0.022, -n, 0.007, clous[0], clous[1])
    return b


def epee(b, at, sens, plat=Z, long=0.95, rng=None, garde=('laiton', OR), manche=CUIR_ROUGE, large=0.052, fer=0.72, lame_=True):
    """Épée : at au pommeau, sens vers la pointe."""
    at, d, n = np.asarray(at, float), unit(sens), unit(plat)
    s = np.cross(n, d)
    m = np.stack([s, d, np.cross(s, d)], 1)
    tournage(b, garde[0], [(0, -0.030), (0.020, -0.024), (0.027, -0.002), (0.020, 0.018), (0.012, 0.024)], at, d, 10, garde[1])
    tube(b, 'basane', [at + d * 0.02, at + d * 0.075, at + d * 0.135], (0.0125, 0.0150, 0.0125), 8, tint=manche)
    for q in np.linspace(0.035, 0.125, 6):
        anneau(b, garde[0], at + d * q, d, 0.0145, 0.0016, garde[1], 8, 3)
    block(b, garde[0], at + d * 0.148, (0.185, 0.022, 0.026), garde[1], m, 0.006)
    for q in (-1, 1):
        boule(b, garde[0], at + d * 0.148 + s * q * 0.094, 0.0150, garde[1], 8, 5)
    if lame_:
        p = at + d * np.array((0.155, long * 0.55, long * 0.90, long))[:, None]
        prisme(b, 'acier', p, np.array([(-1, 0), (-0.32, 0.13), (0.32, 0.13), (1, 0), (0.32, -0.13), (-0.32, -0.13)]) * large / 2, n, fer, (1.3, 0.85, 1.25, 1.25, 0.85, 1.3), None, [(1, 1), (0.86, 0.9), (0.72, 0.8), (0.03, 0.2)], caps=False)
    return b


def fourreau(b, at, sens, plat=Z, long=0.82, tint=CUIR_NOIR, garde=('laiton', OR), large=0.062):
    at, d, n = np.asarray(at, float), unit(sens), unit(plat)
    sect = np.array([(-1, 0), (-0.7, 0.24), (0.7, 0.24), (1, 0), (0.7, -0.24), (-0.7, -0.24)]) * large / 2
    prisme(b, 'basane', [at, at + d * long * 0.6, at + d * long], sect, n, tint, None, None, [(1, 1), (0.9, 1), (0.62, 0.9)])
    for q, w in ((0.03, 1.10), (0.93, 0.80)):
        prisme(b, garde[0], [at + d * long * (q - 0.03), at + d * long * (q + 0.05)], sect * w, n, garde[1])
    return b


def ecu(b, at, normale, large=0.50, haut_=0.66, fam=2, embleme='tour', champ=(0.60, 0.13, 0.115), or_=DORE, bord=('laiton', OR), haut=Y, parti=None, bombe=0.075):
    """Écu bombé en pointe, son bord ferré et son emblème ; at : le milieu du dos."""
    m = face(normale, haut)
    nu, nv = 13, 11
    v = np.linspace(0, 1, nv)
    w = large / 2 * np.where(v < 0.34, 1.0, np.sqrt(np.maximum(1 - ((v - 0.34) / 0.66) ** 2.0, 0)) ** 0.92)
    w[-1] = 0.006
    u = np.linspace(-1, 1, nu)
    x = u[:, None] * w[None]
    top = 0.018 * np.cos(u * np.pi) - 0.018
    y = haut_ * (0.5 - v)[None] + (top[:, None] * (1 - v)[None] ** 6)
    z = bombe * (1 - (x / (large / 2)) ** 2) + 0.02 * np.sin(np.pi * v)[None]
    P = np.stack([x, np.broadcast_to(y, x.shape), z], -1)
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N = np.where(N[..., 2:] < 0, -N, N)
    c = np.broadcast_to(teinte(champ), P.shape).copy()
    if parti is not None:
        c[nu // 2:] = teinte(parti)
    o = Bag()
    uv = np.stack([y * np.ones_like(x), x], -1) / np.asarray(TILE['chene'])
    grid(o, 'chene', P, uv, np.clip(c * 1.2, 0, 1), N, np.dot(np.cross(P[7, 5] - P[6, 5], P[6, 6] - P[6, 5]), Z) > 0)
    grid(o, 'chene', P - N * 0.012, uv, np.broadcast_to(np.asarray(MIEL) * 0.7, P.shape), -N, np.dot(np.cross(P[7, 5] - P[6, 5], P[6, 6] - P[6, 5]), Z) < 0)
    rim = np.vstack([P[:, 0], P[-1, 1:], P[::-1, -1][1:], P[0, ::-1][1:]])
    out = unit((rim - (0, haut_ * 0.08, 0)) * (1, 1, 0))
    bande(o, bord[0], rim, unit(out + Z * 0.9), 0.030, 0.006, bord[1], caps=False)
    for i in range(0, len(rim) - 1, 3):
        rivet(o, rim[i] - out[i] * 0.004 + Z * 0.008, out[i] * 0.4 + Z, 0.0065, bord[0], np.clip(teinte(bord[1]) * 1.15, 0, 1))
    signe_sur(o, fam, embleme, (P + N * 0.0035)[2:11, 1:8] * (0.92, 1, 1), or_)
    return b.merge(o, at, matrix=m)


def casque(b, at, yaw=0.0, k=1.0, tint=(0.66, 0.67, 0.70), mat='acier', bord=('laiton', OR), nasal=False):
    """Chapel de fer : sa calotte à arête, son bord qui descend. Ou casque à nasal."""
    o = Bag()
    if nasal:
        tournage(o, mat, [(0.112, 0.0), (0.116, 0.03), (0.110, 0.085), (0.082, 0.150), (0.040, 0.195), (0, 0.222)], cotes=16, tint=tint)
        tournage(o, bord[0], [(0.114, 0.0), (0.120, 0.002), (0.120, 0.030), (0.114, 0.032)], cotes=16, tint=bord[1])
        lame(o, [(-0.016, 0.03), (-0.013, -0.075), (0.013, -0.075), (0.016, 0.03)], (0, 0, 0.121), X, Y, 0.008, 0.2, 0.72)
        for a in (0, 90):
            q = np.radians(np.linspace(0, 180, 11))
            arc_ = np.stack([np.cos(q) * 0.112, 0.03 + np.sin(q) * 0.195, 0 * q], 1) @ turn(a).T
            bande(o, bord[0], arc_, unit(arc_ - (0, 0.03, 0)), 0.018, 0.004, bord[1], caps=False)
    else:
        tournage(o, mat, [(0.185, -0.046), (0.187, -0.040), (0.118, 0.018), (0.114, 0.055), (0.098, 0.108), (0.058, 0.150), (0, 0.166)], cotes=18, tint=tint)
        tournage(o, mat, [(0.185, -0.046), (0.120, 0.010), (0.112, 0.012), (0.0, 0.10)][::-1], cotes=18, tint=np.asarray(tint) * 0.4)
        q = np.radians(np.linspace(0, 180, 11))
        arc_ = np.stack([0 * q, 0.02 + np.sin(q) * 0.148, np.cos(q) * 0.115], 1)
        bande(o, mat, arc_, unit(arc_ - (0, 0.02, 0)), 0.022, 0.006, np.clip(np.asarray(tint) * 1.2, 0, 1), caps=False)
        anneau(o, bord[0], (0, -0.043, 0), Y, 0.186, 0.0045, bord[1], 20, 5)
        for i in range(8):
            a = 2 * np.pi * i / 8
            rivet(o, (np.sin(a) * 0.119, 0.034, np.cos(a) * 0.119), (np.sin(a), 0, np.cos(a)), 0.0070, bord[0], bord[1])
    return b.merge(o, at, yaw, scale=k)


def harpon(b, bas, haut, rng, plat=Z, tint=CLAIR, long=0.42, corde=True):
    """Harpon de baleinier : une hampe de bois, un long fer, sa pointe à deux barbes, sa ligne."""
    haut = np.asarray(haut, float)
    d = hampe(b, bas, haut, rng, 0.0175, 'bois', tint, None)
    tournage(b, 'fer', [(0.021, -0.10), (0.021, 0.0), (0.010, 0.05), (0.0085, long * 0.80)], haut, d, 8, 0.55)
    s = np.cross(unit(plat), d)
    lame(b, np.array([(0, 0.170), (0.040, 0.060), (0.052, -0.020), (0.014, 0.030), (0.008, -0.03), (-0.008, -0.03), (-0.014, 0.030), (-0.052, -0.020), (-0.040, 0.060)]), haut + d * long * 0.80, s, d, 0.010, 0.22, 0.72, centre=(0, 0.055))
    ligature(b, haut - d * 0.05, d, 0.020, 0.09, 0.007, 0.95)
    if corde:
        p = haut - d * 0.10
        cord(b, spline([p, p - d * 0.16 + unit(np.cross(d, X) + 0.2 * X) * 0.05, p - d * 0.42 + s * 0.03, p - d * 0.62], 11), 0.0065, 5, 0.95)
    return b


def trident(b, bas, haut, rng, plat=Z, tint=CLAIR, fer=('laiton', BRONZE)):
    haut = np.asarray(haut, float)
    d = hampe(b, bas, haut, rng, 0.0165, 'bois', tint, None)
    s = np.cross(unit(plat), d)
    tournage(b, fer[0], [(0.020, -0.09), (0.022, -0.085), (0.016, 0.02), (0.012, 0.05)], haut, d, 9, fer[1])
    for q in (-1, 0, 1):
        o = haut + d * 0.04
        tip = o + s * q * 0.085 + d * (0.30 if q else 0.34)
        tube(b, fer[0], spline([o, o + s * q * 0.075 + d * 0.05, o + s * q * 0.088 + d * 0.16, tip], 9), (0.010, 0.0095, 0.008, 0.002), 6, tint=fer[1])
        lame(b, np.array([(0, 0.055), (0.020, -0.008), (0.0, 0.006), (-0.020, -0.008)]), tip - d * 0.045, s, d, 0.006, 0.25, 0.9, 1.2, fer[0], (0, 0.012))
    return b


def hache(b, bas, haut, tranchant, rng, long=0.17, tint=FUME, r=0.0165, courbe=0.02, normale=None, mat='acier', fer=0.50):
    """Hache entière : manche courbe de bas en haut, fer barbu au bout."""
    bas, haut = np.asarray(bas, float), np.asarray(haut, float)
    d = unit(haut - bas)
    t = unit(np.asarray(tranchant, float) - d * np.dot(tranchant, d))
    n = np.cross(d, t)
    p = spline([bas, bas * 0.6 + haut * 0.4 + t * courbe, haut], 7)
    tube(b, 'chene', p, (r * 1.15, r * 0.9, r), 7, flat=0.75, up=n, tint=tint, rng=rng)
    return fer_de_hache(b, haut - d * 0.035, d, t, n, long, rng, mat, fer)


def bouclier_rond(b, at, normale, r, rng, teinte_a=GARANCE, teinte_b=SUIE, cercle=('forge', FER), quartiers=4, haut=Y, embleme=None):
    """Bouclier rond peint en quartiers, son umbo et son cercle."""
    m = face(normale, haut)
    o = Bag()
    n = 24
    a = np.linspace(0, 2 * np.pi, n + 1)
    for k in range(n):
        c = teinte_a if (k * quartiers // n) % 2 == 0 else teinte_b
        q = np.stack([np.stack([np.sin(a[k:k + 2]) * g, np.cos(a[k:k + 2]) * g, np.full(2, 0.030 * (1 - (g / r) ** 2))], 1) for g in (r * 0.24, r * 0.62, r)], 1)
        grid(o, 'chene', q, q[..., (1, 0)] / TILE['chene'], np.broadcast_to(np.asarray(teinte(c)) * 1.25, q.shape), np.broadcast_to(Z, q.shape), True)
        grid(o, 'chene', q - (0, 0, 0.012), q[..., (1, 0)] / TILE['chene'], np.broadcast_to(np.asarray(MIEL) * 0.6, q.shape), np.broadcast_to(-Z, q.shape), False)
    p = np.stack([np.sin(a) * r, np.cos(a) * r, 0 * a], 1)
    bande(o, cercle[0], p, unit(p), 0.030, 0.007, cercle[1], caps=False)
    tournage(o, cercle[0], [(r * 0.34, 0.0), (r * 0.34, 0.010), (r * 0.25, 0.016), (r * 0.20, 0.050), (r * 0.10, 0.070), (0, 0.074)], (0, 0, 0.020), Z, 14, np.clip(teinte(cercle[1]) * 1.25, 0, 1))
    for k in range(8):
        t = 2 * np.pi * (k + 0.5) / 8
        rivet(o, (np.sin(t) * r * 0.90, np.cos(t) * r * 0.90, 0.010), Z, 0.009)
    if embleme:
        signe(o, embleme[0], embleme[1], (0, 0, 0.034), Z, r * 1.5, tint=embleme[2])
    return b.merge(o, at, matrix=m)


# --- Le bois de charpente -----------------------------------------------------------------------------------------------------------

def bardeaux(b, faite, egout, rangs, mat='chene', tint=FUME, rng=None, large=0.16, epais=0.016, recouvre=1.45, forme='droit', irregulier=0.5, spread=0.11, hue=0.010, mousse=0.0, vert=(0.74, 0.86, 0.50), dessin=None):
    """Un pan de toit en bardeaux, lauzes ou ardoises. faite, egout : deux points chacun, de gauche à droite vus de dehors.
    dessin(le long, montée, teinte) : un motif de couleurs, en mètres depuis le milieu de l'égout ; None : la pièce est tombée."""
    rng = rng or np.random.default_rng(5)
    f0, f1, e0, e1 = (np.asarray(p, float) for p in (*faite, *egout))
    N = unit(np.cross(e1 - e0, (f0 + f1 - e0 - e1) / 2))
    bas = {'droit': ((0, 0), (1, 0)), 'pointu': ((0, 0.42), (0.5, 0), (1, 0.42)), 'ecaille': ((0, 0.46), (0.14, 0.17), (0.36, 0.0), (0.64, 0.0), (0.86, 0.17), (1, 0.46))}[forme]
    V_, F_, U_, C_, M_ = [], [], [], [], []
    base = 0
    pente = np.linalg.norm((f0 + f1 - e0 - e1) / 2)
    k = len(bas)
    onde = rng.uniform(0, 6.28, 4)

    def verdure(x, y):                                                                                    # la mousse vient en nappes, plus drue vers l'égout
        z = np.sin(1.9 * x + onde[0] + 0.8 * y) * np.sin(2.7 * y + onde[1]) + 0.6 * np.sin(4.3 * x + onde[2] - 2.1 * y) * np.sin(5.1 * y + onde[3])
        return np.clip((z * 0.5 + 0.5 + 0.25 * (1 - y / max(pente, 0.1)) - (1 - mousse * 0.9)) * 2.6 + rng.normal(0, 0.16), 0, 0.85)
    for r in range(rangs):
        s0, s1 = r / rangs, min((r + recouvre) / rangs, 1.0)
        A, B = (lambda s: e0 + (f0 - e0) * s), (lambda s: e1 + (f1 - e1) * s)
        W = np.linalg.norm(B(s0) - A(s0))
        n = max(1, int(round(W / large)))
        cut = np.arange(n + 1, dtype=float) + (0.5 if r % 2 else 0.0)
        cut[1:-1] += rng.uniform(-0.12, 0.12, max(n - 1, 0)) * irregulier * 2
        cut = np.clip(np.concatenate([[0.0], cut, [n]]) / n, 0, 1)
        cut = np.unique(np.round(cut, 5))
        jeu = 0.0030 / max(W, 0.1)
        for u0, u1 in zip(cut[:-1], cut[1:]):
            if u1 - u0 < 0.02 / max(W, 0.1):
                continue
            u0, u1 = u0 + jeu, u1 - jeu
            low = rng.uniform(-1, 1) * irregulier * 0.10 / rangs
            lift = epais * rng.uniform(0.9, 1.35)
            q = np.array([(u0 + (u1 - u0) * x, s0 + low + y * 0.55 / rangs) for x, y in bas])
            line = np.array([A(s) + (B(s) - A(s)) * u for u, s in q])
            up = np.array([A(s1) + (B(s1) - A(s1)) * u for u in (u1, u0)])
            v = np.vstack([line + N * (lift + 0.002), up + N * 0.003, line + N * 0.001])
            f = [(0, i, i + 1) for i in range(1, k + 1)] + [(k + 2 + i, k + 2 + i + 1, i + 1) for i in range(k - 1)] + [(k + 2 + i, i + 1, i) for i in range(k - 1)] + [(k + 2, 0, k + 1), (k - 1, 2 * k + 1, k)]
            o = rng.random(2)
            wide = (u1 - u0) * W
            uv = np.array([(sy * pente, ux * W) for ux, sy in q] + [(s1 * pente, u1 * W), (s1 * pente, u0 * W)] + [(sy * pente - 0.02, ux * W) for ux, sy in q]) / np.asarray(TILE[mat]) + o
            c = tints(rng, tint, spread, hue)
            if dessin:
                c = dessin(((u0 + u1) * 0.5 - 0.5) * W, s0 * pente, c)
                if c is None:
                    continue
                c = np.asarray(c)
            if mousse:
                g = verdure((u0 + u1) * 0.5 * W, s0 * pente)
                c = c * ((1 - g) + g * np.asarray(vert))
            col = np.repeat([c], 2 * k + 2, 0)
            col[k:k + 2] *= 0.72
            col[k + 2:] *= 0.55
            V_.append(v)
            F_.append(np.array(f) + base)
            U_.append(uv)
            C_.append(col)
            nn = np.repeat([N], 2 * k + 2, 0)
            nn[k + 2:] = unit(e0 - f0)
            M_.append(nn)
            base += len(v)
            del wide
    v, f, uv, c, nn = np.concatenate(V_), np.concatenate(F_), np.concatenate(U_), np.concatenate(C_), np.concatenate(M_)
    b.add(mat, v, f, uv, np.clip(c, 0, 1), nn)
    return b


def grume(b, a, z, r, rng, mat='ecorce', tint=(0.62, 0.58, 0.55), bout=1, bout_tint=(1.0, 0.97, 0.92), cotes=12, noeuds=2, mousse=0.0, courbe=0.02):
    """Un tronc abattu : l'écorce, ses nœuds coupés, un peu de mousse dessus, les deux bouts sciés."""
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    up = Y if abs(d[1]) < 0.9 else X
    s = np.cross(d, up)
    n = np.cross(s, d)
    t = np.linspace(0, 1, 6)
    side = rng.uniform(-1, 1) * courbe
    p = a + (z - a) * t[:, None] + s * (np.sin(np.pi * t) * side)[:, None] + n * (np.sin(np.pi * t) * abs(side) * 0.3)[:, None]
    k = np.linspace(0, 2 * np.pi, cotes, endpoint=False)
    sect = np.stack([-np.cos(k), np.sin(k)], 1) * r * (1 + rng.uniform(-0.045, 0.045, cotes))[:, None]
    c = tints(rng, tint, 0.10)
    faces = []
    for i in range(cotes):
        h = np.sin((k[i] + np.pi / cotes))
        g = max(h, 0) * mousse
        faces.append(np.clip(mix(np.ones(3) * (0.62 if h < -0.4 else 1.0), np.array((0.72, 0.88, 0.50)), np.clip(g * 1.2, 0, 0.85)), 0, 1.3))
    prisme(b, mat, p, sect, n, c, faces, rng, np.linspace(1.05, 0.94, 6)[:, None] * np.ones(2), None, True, bout, bout_tint)
    for _ in range(noeuds):
        q, w = rng.uniform(0.12, 0.88), rng.uniform(-0.3, 1.3) * np.pi
        o = a + (z - a) * q
        e = unit(s * np.cos(w) + n * np.sin(w) + d * 0.35)
        l = r * rng.uniform(1.10, 1.30)
        prisme(b, mat, [o + e * r * 0.8, o + e * l], np.stack([-np.cos(k[::2]), np.sin(k[::2])], 1) * r * rng.uniform(0.16, 0.26), d, c * 0.9, None, rng, None, None, (False, True), bout, bout_tint)
    return b


def dents_de_scie(b, a, z, haut, normale, n=40, dent=0.012, tint=0.80, mat='fer', epais=0.002):
    """Lame de scie droite de a à z (son dos), les dents vers « haut »."""
    a, z, h, nn = np.asarray(a, float), np.asarray(z, float), np.asarray(haut, float), unit(normale)
    t = np.linspace(0, 1, 2 * n + 1)
    top = a + (z - a) * t[:, None]
    bot = top + h + unit(h) * (np.arange(2 * n + 1) % 2)[:, None] * dent
    for s in (1, -1):
        P = np.stack([top, bot], 1) + nn * s * epais / 2
        c = np.stack([np.full((2 * n + 1, 3), tint * 0.8), np.full((2 * n + 1, 3), min(tint * 1.2, 1))], 1)
        f = np.dot(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]), nn * s) > 0
        grid(b, mat, P, np.stack([np.repeat((t * np.linalg.norm(z - a))[:, None], 2, 1), np.repeat(np.array((0, np.linalg.norm(h)))[None], 2 * n + 1, 0)], -1) / 0.5, c, np.broadcast_to(nn * s, P.shape), f)
    return b


def scie_a_cadre(b, at, k=1.0, yaw=0.0, matrix=None, tint=MIEL, corde=0.9, rng=None, fer=('laiton', OR)):
    """Scie à refendre dans son cadre : debout dans le plan x, y, sa lame en bas."""
    o = Bag()
    for s in (-1, 1):
        poutre(o, 'chene', (s * 0.36, -0.04, 0), (s * 0.33, 0.40, 0), 0.034, 0.022, Z, tint, 0.006, rng)
        tournage(o, fer[0], [(0, 0), (0.010, 0), (0.010, 0.016), (0, 0.018)], (s * 0.355, 0.0, 0.011), Z, 8, fer[1])
    poutre(o, 'chene', (-0.34, 0.19, 0), (0.34, 0.19, 0), 0.026, 0.018, Z, np.asarray(tint) * 0.92, 0.005, rng)
    dents_de_scie(o, (-0.35, 0.018, 0), (0.35, 0.018, 0), (0, -0.042, 0), Z, 34, 0.010)
    for s in (-1, 1):
        t = np.linspace(-0.325, 0.325, 25)
        cord(o, np.stack([t, 0.385 + 0.005 * np.cos(t * 44 + (s > 0) * np.pi), 0.005 * np.sin(t * 44 + (s > 0) * np.pi)], 1), 0.0045, 4, corde)
    poutre(o, 'chene', (0.0, 0.39, 0.004), (0.02, 0.20, 0.012), 0.020, 0.008, Z, np.asarray(tint) * 1.1, 0.002)
    return b.merge(o, at, yaw, matrix=matrix, scale=k)


def sciure(b, at, r, h, rng, tint=(1.0, 0.90, 0.72), mat='terre'):
    """Un petit tas de sciure."""
    o = Bag()
    nappe(o, mat, r, 0.0, tint, rng, h, 14, 4)
    return b.merge(o, at)


# --- Pierre et eau -------------------------------------------------------------------------------------------------------

def assises_rondes(b, r0, r1, y0, y1, rangs, n, rng, mat='roc', tint=(0.62, 0.64, 0.68), bevel=0.024, spread=0.13, hue=0.012, jeu=0.006, tilt=0.010, fruit=0.0, flou=0.006, centre=(0, 0)):
    """Un anneau de pierres taillées, assise par assise, joints croisés ; fruit : ce que chaque assise du dessous dépasse."""
    from pierres import slabs, wedges
    h = (y1 - y0) / rangs
    for k in range(rangs):
        dehors = r1 + fruit * (rangs - 1 - k)
        P, _ = wedges((r0, dehors), (n,), rng, centre, np.pi / n * (k % 2) + rng.uniform(-0.05, 0.05))
        m = len(P)
        slabs(b, P, y0 + (k + 1) * h + rng.uniform(-flou, flou, m), h + 0.004, np.array([tints(rng, tint, spread, hue) for _ in range(m)]), rng, mat, bevel, jeu, tilt)
    return b


def eau_du_puits(b, r, y, haut, mat='roc', tint=(0.34, 0.36, 0.40), eau=(0.36, 0.52, 0.56)):
    """Le dedans d'un puits : la paroi sombre et l'eau, au fond."""
    a = np.linspace(0, 2 * np.pi, 25)
    ys = np.linspace(haut, y, 4)
    P = np.stack([np.stack([np.sin(a) * r, np.full(25, q), np.cos(a) * r], 1) for q in ys], 1)
    N = -P * (1, 0, 1) / r
    c = teinte(tint)[None, None] * np.interp(ys, (y, haut), (0.30, 1.0))[None, :, None] * np.ones(P.shape)
    uv = np.stack([np.repeat((a * r / TILE[mat][0])[:, None], 4, 1), np.repeat((ys / TILE[mat][1])[None], 25, 0)], -1)
    grid(b, mat, P, uv, c, N, np.dot(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]), N[0, 0]) > 0)
    return nappe(b, 'verre', r, y, eau, np.random.default_rng(3), 0.004, 20, 4)


def cloche(b, axe_y, h=0.50, r=0.34, mat='laiton', tint=OR, frise_=None, mouton=('chene', FUME, 0.56), battant=('forge', FER), cotes=24, dedans=0.45, pivot=0.10):
    """Cloche pendue sous son axe (le long de x, à la hauteur axe_y) : le vase, le mouton de bois qui la porte, ses brides, son battant."""
    o = Bag()
    prof = np.array([(0.0, 0.0), (0.24, 0.0), (0.46, -0.05), (0.52, -0.12), (0.53, -0.22), (0.55, -0.42), (0.61, -0.62), (0.73, -0.80), (0.92, -0.93), (1.0, -0.985), (0.99, -1.0), (0.93, -1.0), (0.70, -0.80), (0.56, -0.60), (0.50, -0.20), (0.0, -0.10)]) * (r, h)
    k = np.array([1.0] * 10 + [0.95] + [dedans] * 5)[:, None]
    y0 = axe_y - pivot
    tournage(o, mat, prof[::-1] + (0, y0), cotes=cotes, tint=(teinte(tint) * k)[::-1])
    for q, w in ((0.52, -0.155), (0.545, -0.40), (0.80, -0.845)):                                       # filets tournés
        tournage(o, mat, [(q * r, y0 + (w - 0.018) * h), (q * r + 0.010, y0 + (w - 0.008) * h), (q * r + 0.010, y0 + (w + 0.008) * h), (q * r, y0 + (w + 0.018) * h)], cotes=cotes, tint=np.clip(teinte(tint) * 1.12, 0, 1))
    if frise_:
        fam, nom, t = frise_
        frise_ronde(o, fam, nom, lambda y: np.interp((y - y0) / h, (-0.62, -0.42, -0.22), (0.61, 0.55, 0.53)) * r, y0 - 0.60 * h, y0 - 0.44 * h, t, cotes + 6, 0.003)
    m, t, long = mouton
    poutre(o, m, (-long / 2, axe_y + 0.02, 0), (long / 2, axe_y + 0.02, 0), 0.115, 0.150, Y, t, 0.018, np.random.default_rng(2), bouts=1)
    for s in (-1, 1):
        x = s * r * 0.30
        bande(o, battant[0], [(x, y0 - 0.02, 0.064), (x, axe_y + 0.10, 0.064), (x, axe_y + 0.105, -0.064), (x, y0 - 0.02, -0.064)], [Z, Z + Y, -Z + Y, -Z], 0.026, 0.006, battant[1])
        tournage(o, battant[0], [(0.018, 0), (0.018, 0.14)], (s * long / 2, axe_y, 0), (s, 0, 0), 9, battant[1])
    tube(o, battant[0], [(0, y0 - 0.10 * h, 0), (0, y0 - 0.95 * h, 0)], (0.010, 0.012), 7, tint=battant[1])
    boule(o, battant[0], (0, y0 - 1.04 * h, 0), 0.042, battant[1], 10, 6, 1.15)
    return b.merge(o)


def treuil(b, y, x, rng, r=0.075, mat='chene', tint=FUME, corde=0.9, jusque=1.25, tours=11, part=(-0.30, 0.22), au=0.10, corde_mat='corde'):
    """Le tambour d'un puits, sa corde enroulée et le bout qui descend jusqu'au seau. Rend le bas de la corde."""
    tournage(b, mat, [(0.036, -x), (0.036, -x * 0.88), (r, -x * 0.86), (r, x * 0.86), (0.036, x * 0.88), (0.036, x)], (0, y, 0), X, 14, tint, rng)
    a = np.linspace(0, 2 * np.pi * tours, tours * 10 + 1)
    p = np.stack([np.interp(a, (0, a[-1]), part), y + np.cos(a) * (r + 0.012), np.sin(a) * (r + 0.012)], 1)
    cord(b, p, 0.0125, 5, corde)
    bas = np.array((au, jusque, r + 0.012))
    cord(b, [(au, y, r + 0.013), (au, (y + jusque) / 2, r + 0.012), bas], 0.0125, 6, corde)
    return bas
