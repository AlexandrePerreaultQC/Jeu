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
        c = np.array([[tint * k] * 2 for k in (0.75, 0.8, 0.9, 1.25, 1.5)])[..., None] * np.ones(3)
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


def lanterne(fam, taille=1.0, rng=None, lumiere=True):
    """Lanterne de voyage de chaque famille, pendue par son anneau (l'origine). 1 : fer à six pans, 2 : laiton crénelé, 3 : flotteur de verre dans son filet."""
    b = Bag()
    if fam == 3:
        r = 0.075
        tournage(b, 'verre', [(np.cos(t) * r if abs(t) < 1.5 else 0, np.sin(t) * r) for t in np.linspace(-np.pi / 2, np.pi / 2, 9)], (0, -0.205, 0), cotes=14, tint=(0.62, 1.0, 0.86))
        tournage(b, 'lueur', [(0, -0.018), (0.013, -0.006), (0.009, 0.020), (0, 0.045)], (0, -0.215, 0), cotes=7, tint=(1.0, 0.80, 0.42))
        for ax in (X, unit((0.5, 0, 0.87)), unit((-0.5, 0, 0.87))):
            a = np.linspace(0, 2 * np.pi, 19)
            p = np.stack([np.sin(a) * 0, np.cos(a), np.sin(a)], 1) * r * 1.035
            m = np.stack([ax, Y, np.cross(ax, Y)], 1)
            cord(b, p @ m.T + (0, -0.205, 0), 0.0050, 5, 0.92)
        a = np.linspace(0, 2 * np.pi, 19)
        cord(b, np.stack([np.sin(a) * r * 1.04, 0 * a - 0.205, np.cos(a) * r * 1.04], 1), 0.0055, 5, 0.92)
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


def fanion(b, haut, sens, long, large, fam, embleme, rng, mat='brocart', tint=GARANCE, bord=DORE, n=(13, 4)):
    """Fanion en queue d'aronde qui flotte depuis sa hampe (haut : le coin du haut contre la hampe)."""
    d = unit(sens)
    s = unit(np.cross(Y, d))
    u, v = np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1])
    U, W = np.meshgrid(u, v, indexing='ij')
    pointe = 1 - 0.26 * np.abs(W * 2 - 1) ** 0.001 * 0 - 0.24 * (1 - np.abs(W * 2 - 1))          # la queue fendue
    q = U * np.where(U > 0.6, 1 - (1 - pointe) * (U - 0.6) / 0.4, 1)
    P = np.asarray(haut, float) + d * (q * long)[..., None] - Y * (W * large * (1 - 0.10 * U) + 0.10 * long * U ** 2)[..., None] + s * (0.045 * long / 0.46 * np.sin(U * 6.2 + W * 1.0) * U ** 0.7)[..., None]
    if (np.cross(d, -Y) @ s) < 0:
        pass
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


def coffret(b, at, long, haut, prof, rng, yaw=0.0, mat='basane', tint=CUIR_ROUGE):
    """Coffre du péage : cuir rouge, bandes de laiton, serrure en tour."""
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
    signe(o, 2, 'tour', (0, haut * 0.56, z + 0.007), Z, 0.12)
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
