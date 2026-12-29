"""Ce qu'on voit dans une écurie : selles, fers à cheval, filets à foin, têtes de cheval de bois, porte coupée. Pour e106 (l'écurie) et e100 (les stalles)."""
from noble import *  # noqa: F401,F403


def fer_a_cheval(b, at, n, haut, k, mat='forge', tint=FER_CLAIR, clous=True):
    """Un fer à cheval à plat contre n, ouvert vers « haut » ; k : sa hauteur."""
    n, haut = unit(n), unit(np.asarray(haut, float) - unit(n) * np.dot(haut, unit(n)))
    s = np.cross(haut, n)
    a = np.radians(np.linspace(-146, 146, 23))
    r = k * 0.5 * (1 - 0.10 * (np.abs(a) / a[-1]) ** 3)
    ligne = lambda f, z: np.asarray(at, float) + np.outer(np.sin(a) * r * f * 0.92, s) - np.outer(np.cos(a) * r * f, haut) + n * z
    prisme(b, mat, ligne(1.0, k * 0.022), pan(k * 0.17, k * 0.045, k * 0.008), n, tint)
    if clous:
        for i in (4, 6, 8, 14, 16, 18):
            boule(b, mat, ligne(1.0, k * 0.048)[i], k * 0.018, np.asarray(teinte(tint)) * 0.6, 6, 4)
    return b


def tete_de_cheval(b, at, ex, ey, k, mat='chene', tint=FUME, epais=0.07):
    """Une tête de cheval découpée dans un madrier (les pignons croisés) : son œil et sa crinière gravés."""
    ex, ey = unit(ex), unit(ey)
    n = np.cross(ex, ey)
    silhouette(b, mat, 'cheval', at, ex, ey, k, epais, tint)
    o = np.asarray(at, float)
    for sg in (1, -1):
        w = n * sg * (epais / 2 + 0.002)
        boule(b, 'lisse', o + ex * 0.27 * k + ey * 0.62 * k + w, 0.022 * k, (0.75, 0.72, 0.62), 8, 5)
        for u0, v0, u1, v1 in ((0.10, 0.70, -0.02, 0.60), (0.04, 0.58, -0.09, 0.48), (-0.02, 0.46, -0.15, 0.35), (-0.06, 0.33, -0.20, 0.21), (0.52, 0.36, 0.60, 0.40), (0.42, 0.38, 0.26, 0.48)):
            a, z = o + ex * u0 * k + ey * v0 * k + w, o + ex * u1 * k + ey * v1 * k + w
            planche(b, mat, a, z, 0.030 * k, 0.010, n * sg, np.asarray(teinte(tint)) * 0.45, 0.002)
    return b


def hippocampe(b, at, ex, ey, k, mat='os', tint=IVOIRE):
    """Un hippocampe sculpté, tourné vers ex, debout le long de ey ; k : sa hauteur ; at : le milieu de son ventre."""
    ex, ey = unit(ex), unit(ey)
    n = np.cross(ex, ey)
    o = np.asarray(at, float)
    f = lambda q: o + np.outer(np.asarray(q)[:, 0], ex) * k + np.outer(np.asarray(q)[:, 1], ey) * k
    corps_ = spline(np.array([(-0.03, 0.36, 0), (-0.06, 0.26, 0), (0.0, 0.14, 0), (0.05, 0.0, 0), (0.03, -0.14, 0), (-0.05, -0.27, 0), (-0.05, -0.40, 0), (0.05, -0.47, 0), (0.14, -0.41, 0), (0.12, -0.33, 0), (0.06, -0.35, 0)]), 44)
    t = np.linspace(0, 1, len(corps_))
    r = np.interp(t, (0, 0.10, 0.24, 0.38, 0.55, 0.72, 0.88, 1), (0.055, 0.060, 0.085, 0.105, 0.075, 0.042, 0.026, 0.012)) * (1 + 0.10 * np.sin(t * 2 * np.pi * 21))
    tube(b, mat, f(corps_), r * k, 11, 0, 0.72, n, tint)
    tete = spline(np.array([(-0.07, 0.36, 0), (0.0, 0.42, 0), (0.10, 0.40, 0), (0.20, 0.36, 0), (0.30, 0.33, 0)]), 15)
    tube(b, mat, f(tete), np.interp(np.linspace(0, 1, 15), (0, 0.3, 0.55, 0.9, 1), (0.05, 0.080, 0.045, 0.030, 0.038)) * k, 9, 0, 0.8, n, tint)
    for q, u, l in (((-0.03, 0.46), (-0.25, 1), 0.10), ((0.03, 0.47), (0.05, 1), 0.10), ((-0.08, 0.41), (-0.8, 0.8), 0.09), ((-0.11, 0.30), (-1, 0.3), 0.07)):                    # la crête
        p = f([(q[0], q[1])])[0]
        d = unit(ex * u[0] + ey * u[1])
        tube(b, mat, [p - d * 0.03 * k, p + d * l * k], (0.026 * k, 0.006 * k), 6, tint=tint)
    dos = np.array([(-0.04, 0.10), (-0.20, 0.13), (-0.27, 0.04), (-0.24, -0.06), (-0.13, -0.11), (-0.03, -0.10)])
    silhouette(b, mat, dos, o, ex, ey, k, 0.035 * k, np.asarray(teinte(tint)) * 0.88)
    for sg in (1, -1):
        boule(b, 'lisse', f([(0.045, 0.425)])[0] + n * sg * 0.058 * k, 0.018 * k, (0.10, 0.10, 0.12), 8, 5)
    return b


def selle(b, at, yaw, rng, cuir=(0.52, 0.36, 0.27), tapis=(0.45, 0.12, 0.10), bord=(0.90, 0.74, 0.40), k=1.0, mat_tapis='laine', etriers=('forge', FER_CLAIR), ornement=None):
    """Une selle posée sur son tapis, l'avant vers +x ; at : le dessus de ce qui la porte (une barre ronde, un tonneau)."""
    o = Bag()

    def coupe(s, r=0.21):                                                                                           # le long du dos rond, puis tout droit vers le bas
        s = np.asarray(s, float)
        a = np.clip(np.abs(s) / r, 0, 1.35)
        z = np.sin(a) * r + np.maximum(np.abs(s) - 1.35 * r, 0) * 0.10
        y = np.cos(a) * r - r - np.maximum(np.abs(s) - 1.35 * r, 0) * 0.99
        return np.sign(s) * z, y
    u, s = np.meshgrid(np.linspace(-0.36, 0.33, 9), np.linspace(-0.56, 0.56, 25), indexing='ij')
    for i, (du, haut, ton, mat, e) in enumerate(((1.0, 0.0, tapis, mat_tapis, 0.012),)):
        z, y = coupe(s)
        P = np.stack([u * du, y + 0.012 + 0.006 * np.sin(9 * u + 3 * s), z * 1.02], -1)
        e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
        N = unit(np.cross(e2, e1))
        lisiere = (np.abs(s) > 0.50) | (u < -0.30) | (u > 0.27)
        c = np.where(lisiere[..., None], np.asarray(teinte(bord)), np.asarray(teinte(ton)))
        uv = np.stack([u, s], -1) / np.asarray(TILE[mat])
        grid(o, mat, P, uv, c, N, False)
        grid(o, mat, P - N * e, uv, c * 0.6, -N, True)
    u, s = np.meshgrid(np.linspace(-0.27, 0.25, 21), np.linspace(-0.235, 0.235, 15), indexing='ij')
    z, y = coupe(s)
    arcon = 0.115 * np.exp(-((u - 0.215) / 0.045) ** 2) * (1 - 0.55 * (np.abs(s) / 0.235) ** 1.5) + 0.135 * np.exp(-((u + 0.235) / 0.055) ** 2) * (1 - 0.45 * (np.abs(s) / 0.235) ** 2)
    P = np.stack([u + 0.03 * (np.abs(s) / 0.235) ** 2 * np.sign(u), y + 0.060 + arcon - 0.012 * np.cos(np.clip(u * 7, -1.5, 1.5)), z * 1.08], -1)
    e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(e2, e1))
    c = np.asarray(teinte(cuir)) * (1.0 + 0.10 * np.sin(5 * u + 2)[..., None] - 0.22 * np.clip(arcon * 6, 0, 1)[..., None] * 0.4)
    grid(o, 'cuir', P, np.stack([u, s], -1) / np.asarray(TILE['cuir']), np.clip(c, 0, 1), N, False)
    grid(o, 'cuir', P - N * 0.035, np.stack([u, s], -1) / np.asarray(TILE['cuir']), np.clip(c * 0.5, 0, 1), -N, True)
    for q in (0, -1):                                                                                                # le jonc des deux arçons
        tube(o, 'cuir', P[q] + (0, 0.006, 0), 0.016, 6, tint=np.asarray(teinte(cuir)) * 0.72)
    for sg in (-1, 1):
        for j in range(2):                                                                                           # les quartiers
            g = [(-0.17, 0.0), (0.20, 0.0), (0.24, -0.16), (0.17, -0.33), (0.0, -0.39), (-0.13, -0.33), (-0.19, -0.16)] if j == 0 else [(-0.11, 0.0), (0.14, 0.0), (0.15, -0.12), (0.06, -0.20), (-0.06, -0.19), (-0.12, -0.10)]
            zz, yy = coupe(np.array([sg * 0.22]))
            silhouette(o, 'cuir', g, (0.0, yy[0] + 0.055, zz[0] * 1.0 + sg * (0.045 + 0.018 * j)), X, unit((0, 1, -sg * 0.10)), 1.0, 0.014, np.asarray(teinte(cuir)) * (0.94 - 0.14 * j))
        zz, yy = coupe(np.array([sg * 0.22]))
        x, y0, z0 = 0.05, yy[0], zz[0] + sg * 0.085
        planche(o, 'cuir', (x, y0 + 0.02, z0), (x, y0 - 0.42, z0 + sg * 0.02), 0.032, 0.010, (0, 0, sg), np.asarray(teinte(cuir)) * 0.66, 0.002)
        a = np.linspace(-0.55, np.pi + 0.55, 13)
        e_ = np.stack([x + np.cos(a) * 0.062, y0 - 0.505 + np.sin(a) * 0.080, np.full(13, z0 + sg * 0.02)], 1)
        tube(o, etriers[0], e_, 0.0085, 6, tint=etriers[1])
        poutre(o, etriers[0], e_[0], e_[-1], 0.050, 0.012, UP, etriers[1], 0.002)
        if ornement:
            boule(o, ornement[0], (0.21, y0 + 0.17, sg * 0.06), 0.024, ornement[1], 9, 6)
    return b.merge(o, at, yaw, scale=k)


def filet_a_foin(b, at, rng, k=1.0, tint=(0.96, 0.92, 0.80), corde=0.9):
    """Un filet rond plein de foin, pendu à at."""
    o = Bag()
    boulder(o, (0, -0.42, 0), (0.56, 0.66, 0.50), int(rng.integers(999)), 3, 'paille', tint, cuts=3, rough=0.06, soft=0.95)
    r = unit(rng.normal(size=(80, 3)))
    cartes(o, 'fetus', r * (0.27, 0.32, 0.24) + (0, -0.42, 0), r * 0.8 - UP * 0.4, np.cross(r, UP + 0.01), 0.17 * rng.uniform(0.7, 1.4, 80), (0, 1), np.clip(np.asarray(teinte(tint)) * 1.05, 0, 1), rng, unit(r + 0.3 * UP), 0.0, 1.8)
    for i in range(8):                                                                                               # les mailles, en deux hélices
        for sg in (-1, 1):
            t = np.linspace(0, 1, 13)
            a = i * np.pi / 4 + sg * t * 2.2
            q = np.sin(np.pi * np.clip(t, 0.02, 1)) ** 0.7
            cord(o, np.stack([np.cos(a) * 0.292 * q, -0.06 - 0.70 * t, np.sin(a) * 0.262 * q], 1), 0.0075, 4, corde)
    cord(o, [(0, 0.0, 0), (0, -0.10, 0)], 0.014, 5, corde)
    return b.merge(o, at, rng.uniform(0, 360), scale=k)


def porte_coupee(b, m, s, w, h, rng, tint, croix, mat='blanc', mat_croix='blanc', cadre=None, n=0.03, y=0.0):
    """Le battant du bas d'une porte coupée, sous une fenêtre : le box d'un cheval vu du dehors (le mur reste plein derrière)."""
    o = battant_croise(rng, w, h, tint, croix, mat, mat_croix, 0.10, 1, 0.04)
    poser_vantail(b, m, s - w / 2, y, n + 0.02, o, 0)
    if cadre:
        for sg in (-1, 1):
            planche(b, cadre[0], m.at(s + sg * (w / 2 + 0.055), y, n + 0.012), m.at(s + sg * (w / 2 + 0.055), y + h, n + 0.012), 0.11, 0.05, m.n, tints(rng, cadre[1], 0.04), 0.008, rng)
    for sg in (-1, 1):
        planche(b, 'forge', m.at(s + sg * w * 0.36, y + h * 0.5, n + 0.075), m.at(s + sg * w * 0.50, y + h * 0.5, n + 0.075), 0.05, 0.012, m.n, FER, 0.002)
    return b
