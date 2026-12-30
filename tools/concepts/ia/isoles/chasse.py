"""Les outils des bivouacs de chasse (118) : abri de branches de sapin, peaux dans leur cerceau, corde à fourrures, traîneau, fumoir, flamme au vent,
malle d'osier, barque plate couchée, hutte de roseaux, foënes et longues plumes. Mêmes règles que camp.py."""
from camp import *  # noqa: F401,F403
from camp import Ch  # noqa: F401
from oiseaux import APPELANTS, canard_de_bois, faucon, oiseau_pendu, vu  # noqa: F401
from arbres import rameaux
from e91_clotures import clayonnage  # noqa: F401
from e111_chalet import adoucir, cor_de_chasse  # noqa: F401
from objets import oriente

VERTS = ((1.0, 1.0, 0.90), (0.94, 1.0, 0.88), (1.0, 0.98, 0.82))
ROUX = (1.0, 0.72, 0.44)
CHANVRE = 0.92
ROSEAUX = {'tint': (0.70, 0.86, 0.54), 'tete': (0.88, 0.78, 0.64), 'sombre': (0.80, 1.0)}                 # des roseaux sur pied : la tige verte, la tête beige


# --- Branches de sapin --------------------------------------------------------------------------------------------------------------

def branches(b, pieds, sens, regard, long, rng, teintes=VERTS, seches=0.10, large=0.92, sombre=(0.55, 1.18), courbe=0.05, lumiere=None):
    """Des branches de sapin : leur pied, où elles poussent, vers où elles regardent, leur longueur."""
    n = len(pieds)
    t = np.array([tints(rng, ROUX if rng.random() < seches else teintes[int(rng.integers(len(teintes)))], 0.10, 0.02) for _ in range(n)])
    return rameaux(b, 'aiguille', pieds, sens, regard, long, rng.integers(0, 2, n), t, lumiere, 2, large, sombre, courbe, rng)


def toit_de_sapin(b, S, N, rng, rangs=8, par_rang=9, long=(0.62, 0.86), bas=0.86, epais=0.045, seches=0.10):
    """Des branches couchées en rangs sur la forme S(u, v), v du faîte au sol : la pointe en bas, chaque rang couvre celui du dessous."""
    pente, cote = unit(S(0.5, 1.0) - S(0.5, 0.0)), unit(S(1.0, 0.5) - S(0.0, 0.5))
    U, V_ = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 7), indexing='ij')
    toile(b, S(U, V_), 'gazon', (0.34, 0.40, 0.29))
    P, D, R_, L_ = [], [], [], []
    for j in range(rangs):
        v = bas - (bas + 0.02) * j / (rangs - 1)
        for i in range(par_rang + 1):
            u = np.clip((i + 0.5 * (j % 2) + rng.uniform(-0.22, 0.22)) / par_rang, 0.01, 0.99)
            P.append(S(u, v) + N * (epais + rng.uniform(0, 0.035)))
            D.append(pente + cote * rng.normal(0, 0.17) + N * rng.uniform(0.05, 0.17))
            R_.append(N + cote * rng.normal(0, 0.18) + pente * rng.normal(0, 0.10))
            L_.append(rng.uniform(*long) * (0.86 if j == rangs - 1 else 1.0))
    R_ = unit(np.array(R_))
    return branches(b, P, D, R_, L_, rng, seches=seches, lumiere=unit(R_ * 0.7 + UP * 0.45))


def fourche(b, bas, haut, sens, rng, r=0.05, ouvre=0.16, long=0.34, tint=ECORCE, crochets=2):
    """Une perche de bas en haut qui finit en fourche, avec quelques chicots."""
    bas, haut, s = np.asarray(bas, float), np.asarray(haut, float), unit(np.asarray(sens, float))
    d = unit(haut - bas)
    m = (bas + haut) / 2 + rng.normal(0, 0.012, 3)
    tube(b, 'ecorce', [bas, m, haut + d * 0.03], (r, r * 0.88, r * 0.76), 8, tint=tints(rng, tint, 0.07), rng=rng, bump=0.05)
    for sg, k in ((-1, 1.0), (1, rng.uniform(0.62, 0.9))):
        tube(b, 'ecorce', [haut - d * 0.03, haut + d * long * 0.45 * k + s * sg * ouvre * 0.75, haut + d * long * k + s * sg * ouvre * 1.05], (r * 0.66, r * 0.48, r * 0.26), 7, tint=tints(rng, tint, 0.07), rng=rng)
    for _ in range(crochets):
        p = bas + (haut - bas) * rng.uniform(0.35, 0.92)
        e = unit(rng.normal(size=3) + d * 0.9)
        tube(b, 'ecorce', [p, p + e * rng.uniform(0.07, 0.13)], (r * 0.42, r * 0.22), 6, tint=tints(rng, tint, 0.07))
    return b


# --- Peaux et viande ------------------------------------------------------------------------------------------------------------------

def peau_au_cerceau(rng, r=0.34, poil=(0.58, 0.46, 0.38), cuir=(0.92, 0.80, 0.66), chair=True, bois=(0.90, 0.80, 0.70)):
    """Une peau lacée dans un cerceau de saule, le milieu en 0 ; vers +z, son côté chair, ou son poil."""
    o, a = Bag(), np.linspace(0, 2 * np.pi, 41)
    ou = lambda q, k=1.0: np.stack([np.cos(q) * r * k, np.sin(q) * r * 1.07 * k, 0 * q], -1)
    tube(o, 'ecorce', ou(a), 0.0145, 7, tint=bois, caps=False, rng=rng)
    for s in (-1, 1):                                                                       # les bouts du cerceau, croisés et liés en haut
        q = np.radians(90 + s * np.array((14, -4, -16)))
        tube(o, 'ecorce', ou(q) * (1, 1, 1) + np.array(((0, 0, 0.004), (0, 0.020, 0.012 * s), (0, 0.060, 0.012 * s))), (0.013, 0.012, 0.007), 6, tint=bois)
    ligature(o, (0, r * 1.08, 0), X, 0.022, 0.05, 0.008, CHANVRE)
    f = rng.uniform(0, 6.28, 2)
    bosse = lambda t, l: np.exp(-(((a - math.radians(t) + np.pi) % (2 * np.pi) - np.pi) / l) ** 2)
    q = 0.72 + 0.030 * np.sin(5 * a + f[0]) + 0.020 * np.sin(8 * a + f[1]) + 0.12 * (bosse(40, 0.17) + bosse(140, 0.17) + bosse(-48, 0.17) + bosse(-132, 0.17)) + 0.10 * bosse(90, 0.20) + 0.08 * bosse(-90, 0.13)
    q[-1] = q[0]
    R = np.array((0.0, 0.36, 0.70, 0.90, 1.0))
    P = R[:, None, None] * (ou(a) * q[:, None])[None]
    P[..., 2] += 0.010 * np.sin(P[..., 0] * 21 + f[0]) * np.sin(P[..., 1] * 17) * (1 - R[:, None] ** 4)
    for s, est_chair in ((1, chair), (-1, not chair)):
        c = np.asarray(cuir if est_chair else poil, float) * (1.05 - 0.17 * R[:, None, None] + 0.05 * np.sin(4 * a + f[1])[None, :, None])
        c[-1] = np.asarray(poil) * 1.1
        c = np.broadcast_to(c, P.shape)
        nappe(o, 'basane' if est_chair else 'fourrure', P + Z * 0.004 * s, P[..., :2] / (0.6 if est_chair else 0.42), c, np.broadcast_to(Z * s, P.shape))
    i = np.arange(0, 40, 2)
    e = unit(np.stack([np.cos(a[i]), np.sin(a[i]), 0 * i], 1))
    cartes(o, 'poils', P[-1, i], e, np.stack([-e[:, 1], e[:, 0], 0 * i], 1), 0.042, (0, 1, 2, 3), np.asarray(poil) * 1.15, rng, Z, 0.1, 2.1)
    for k in range(20):                                                                      # le laçage, en dents de scie
        t0, t1 = a[k * 2], a[k * 2] + math.pi / 20
        p = P[-1, k * 2] * 0.97 + Z * 0.006
        cord(o, [ou(np.array(t0 - math.pi / 20)) + Z * 0.012, p, ou(np.array(t1)) + Z * 0.012], 0.0040, 4, CHANVRE)
    return o


def corde_a_fourrures(b, a, z, peaux, dehors, rng, mou=0.10):
    """Une corde tendue où sèchent des fourrures, pendues par le museau, le poil vers « dehors » : peaux, [(où, longueur, demi-largeur, teinte, dos)]."""
    a, z, n = np.asarray(a, float), np.asarray(z, float), unit(np.asarray(dehors, float))
    t = np.linspace(0, 1, 24)
    cord(b, a + (z - a) * t[:, None] - UP * (4 * mou * t * (1 - t))[:, None], 0.011, 5, CHANVRE)
    for u, long, large, ton, dos in peaux:
        p = a + (z - a) * u - UP * (4 * mou * u * (1 - u) + 0.015)
        d = unit(-UP + unit(z - a) * rng.normal(0, 0.05))
        peau(b, [p, p + d * long * 0.5 + n * 0.02, p + d * long], [n] * 3, large, ton, dos, rng, 11, 18, pattes=large * 0.85, tombe=0.35, frange=0.045, epais=0.016)
        cord(b, [p + n * 0.012 - UP * 0.03, p + UP * 0.028 + n * 0.012, p + UP * 0.028 - n * 0.012, p - n * 0.012 - UP * 0.03], 0.0055, 4, CHANVRE)


def peau_d_ours(b, S, N, u, rng, v=(0.02, 0.62), large=0.47, pattes=0.30, haut=0.17, ton=(0.76, 0.66, 0.57), dos=(0.64, 0.54, 0.47)):
    """Une peau d'ours étalée sur la pente S(u, v), pattes ouvertes, la tête en bas."""
    q = [S(u, k) + N * haut for k in np.linspace(*v, 5)]
    d = unit(q[-1] - q[0])
    s, c, T = np.cross(d, N), q[-1], np.asarray(ton, float)
    peau(b, q, [N] * 5, large, ton, dos, rng, 17, 30, pattes=pattes, tombe=0.10, frange=0.080, epais=0.034, queue=False, strie=0.035)
    tube(b, 'fourrure', [c - d * 0.12, c + d * 0.02, c + d * 0.13, c + d * 0.21, c + d * 0.30], (0.105, 0.135, 0.118, 0.070, 0.050), 12, flat=0.58, up=N, tint=T * 0.92, rng=rng)
    tube(b, 'fourrure', [c + d * 0.20 + N * 0.022, c + d * 0.325 + N * 0.010], (0.046, 0.040), 9, flat=0.70, up=N, tint=np.clip(T * 1.22, 0, 1))
    boule(b, 'basane', c + d * 0.335 + N * 0.026, 0.021, (0.30, 0.28, 0.28), 8, 5)
    for sg in (-1, 1):
        boule(b, 'fourrure', c + d * 0.055 + s * sg * 0.112 + N * 0.052, 0.040, T * 0.84, 9, 6)
        boule(b, 'basane', c + d * 0.165 + s * sg * 0.050 + N * 0.062, 0.0105, (0.24, 0.22, 0.22), 7, 4)


def fumoir(b, at, rng, haut=1.70, r=0.62, etages=(0.96, 1.24), bois=ECORCE, viande=((0.66, 0.27, 0.21), (0.56, 0.22, 0.17), (0.74, 0.36, 0.26)), poissons=2):
    """Trois perches liées au-dessus du feu ; sur deux rangs de baguettes, la viande en lanières et quelques truites y fument."""
    at = np.asarray(at, float)
    h = haut + 0.30
    pied, tete = [], []
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.42
        d = np.array((math.sin(a), 0, math.cos(a)))
        pied.append(at + d * r - UP * 0.05)
        tete.append(at - d * 0.11 + UP * h)
        tube(b, 'ecorce', [pied[k], (pied[k] + tete[k]) / 2 + rng.normal(0, 0.012, 3), tete[k]], (0.031, 0.026, 0.017), 8, tint=tints(rng, bois, 0.07), rng=rng)
    ligature(b, at + UP * haut, UP, 0.056, 0.12, 0.012, CHANVRE)
    for j, y in enumerate(etages):
        q = [pied[k] + (tete[k] - pied[k]) * ((y + 0.05) / (h + 0.05)) for k in range(3)]
        for k in range(3):
            a, z = q[k], q[(k + 1) % 3]
            d = unit(z - a)
            tube(b, 'ecorce', [a - d * 0.09, (a + z) / 2, z + d * 0.09], (0.014, 0.012), 6, tint=tints(rng, bois, 0.08))
            ligature(b, a, UP, 0.030, 0.045, 0.008, CHANVRE)
        for i in range(3):                                                                   # les baguettes en travers, et ce qui y pend
            t = (i + 0.6) / 3.2
            a, z = q[0] + (q[1] - q[0]) * t + UP * 0.02, q[0] + (q[2] - q[0]) * t + UP * 0.02
            tube(b, 'ecorce', [a, z], 0.0085, 5, tint=tints(rng, bois, 0.08))
            m = max(1, int(np.linalg.norm(z - a) / 0.085))
            for g in range(m):
                p = a + (z - a) * (g + 0.5) / m
                if poissons and j == 0 and g == m // 2:
                    l = rng.uniform(0.22, 0.27)
                    poisson(b, p - UP * (l * 0.5 + 0.015), -UP, unit(np.cross(z - a, UP)), l, (1.0, 0.88, 0.70), rng=rng)
                    continue
                l = rng.uniform(0.15, 0.24)
                e = rng.normal(0, 0.012, 3)
                tube(b, 'croute', [p + UP * 0.010, p - UP * l * 0.5 + e, p - UP * l + e * 0.4], (0.013, 0.021, 0.008), 6, flat=0.40, up=unit(z - a), tint=tints(rng, viande[int(rng.integers(len(viande)))], 0.08))
    return b


# --- Traîneau, malle, barque plate --------------------------------------------------------------------------------------------------------

def traineau(rng, long=1.42, large=0.60, haut=0.17, bois=(0.80, 0.72, 0.64)):
    """Un traîneau de perches, l'avant relevé vers +z ; son plancher à la hauteur « haut »."""
    o, w = Bag(), large / 2
    B = np.asarray(bois, float)
    for s in (-1, 1):
        p = Ch.spline(np.array([(s * w, 0.030, -long * 0.50), (s * w, 0.026, 0.0), (s * w, 0.030, long * 0.36), (s * w, 0.085, long * 0.50), (s * w, 0.215, long * 0.575)]), 15)
        poutre(o, 'chene', p, None, 0.036, 0.052, UP, tints(rng, B, 0.05), 0.007, rng)
        for z in (-0.40, 0.0, 0.34):
            tube(o, 'chene', [(s * w, 0.04, z * long), (s * w * 0.93, haut - 0.02, z * long)], 0.018, 7, tint=tints(rng, B * 0.92, 0.05), rng=rng)
            ligature(o, (s * w * 0.95, haut - 0.026, z * long), Z, 0.024, 0.05, 0.009, CHANVRE)
    for z in (-0.40, 0.0, 0.34):
        tube(o, 'chene', [(-w * 1.02, haut - 0.022, z * long), (w * 1.02, haut - 0.022, z * long)], 0.018, 7, tint=tints(rng, B * 0.92, 0.05), rng=rng)
    tube(o, 'chene', [(-w, 0.208, long * 0.572), (w, 0.208, long * 0.572)], 0.016, 7, tint=B * 0.92)
    for k in range(5):
        x = (k - 2) * large * 0.215
        planche(o, 'chene', (x, haut + 0.012, -long * 0.46), (x, haut + 0.012, long * 0.40), large * 0.17, 0.018, UP, tints(rng, B, 0.08), 0.004, rng)
    cord(o, Ch.spline(np.array([(-w, 0.21, long * 0.575), (-w * 0.5, 0.06, long * 0.74), (0.02, 0.018, long * 0.86), (w * 0.5, 0.05, long * 0.75), (w, 0.21, long * 0.575)]), 22), 0.012, 6, CHANVRE)
    return o


def malle_d_osier(rng, large=0.70, haut=0.42, prof=0.62, tint=(0.96, 0.92, 0.84), sangle=(0.56, 0.36, 0.28), ouvre=104):
    """Une malle d'osier ouverte, son couvercle retenu derrière, ses sangles de cuir ; l'intérieur attend ses provisions (fond à la moitié de sa hauteur)."""
    o, w, d, e = Bag(), large / 2, prof / 2, 0.028
    T = np.asarray(tint, float)
    for a, z, n in (((-w, d), (w, d), Z), ((w, -d), (-w, -d), -Z), ((w, d), (w, -d), X), ((-w, -d), (-w, d), -X)):
        A, B = np.array((a[0], 0, a[1])), np.array((z[0], 0, z[1]))
        quad(o, 'osier', A, B, B + UP * haut, A + UP * haut, tints(rng, T, 0.03), two=False)
        A, B = A - n * e, B - n * e
        quad(o, 'osier', B, A, A + UP * haut, B + UP * haut, T * 0.62, two=False)
        tube(o, 'osier', [A + n * e / 2 + UP * haut, B + n * e / 2 + UP * haut], 0.021, 7, tint=T * (0.96, 0.88, 0.76))
        tube(o, 'osier', [A + n * e / 2 + UP * 0.02, B + n * e / 2 + UP * 0.02], 0.019, 7, tint=T * (0.96, 0.88, 0.76))
    for sx in (-1, 1):
        for sz in (-1, 1):
            tube(o, 'osier', [(sx * (w - e / 2), 0, sz * (d - e / 2)), (sx * (w - e / 2), haut, sz * (d - e / 2))], 0.022, 7, tint=T * (0.96, 0.88, 0.76))
    c, m = Bag(), turn(0, -ouvre, 0)
    for y, s in ((0.020, 1), (-0.020, -1)):
        quad(c, 'osier', *[(x, y, z) for x, z in (((-w, prof), (w, prof), (w, 0), (-w, 0)) if s > 0 else ((-w, 0), (w, 0), (w, prof), (-w, prof)))], T * (1.0 if s > 0 else 0.86), two=False)
    for p, q in (((-w, 0, 0), (w, 0, 0)), ((w, 0, 0), (w, 0, prof)), ((w, 0, prof), (-w, 0, prof)), ((-w, 0, prof), (-w, 0, 0))):
        tube(c, 'osier', [p, q], 0.024, 7, tint=T * (0.96, 0.88, 0.76))
    for x in (-w * 0.52, w * 0.52):
        bande(c, 'cuir', [(x, 0.026, 0), (x, 0.026, prof * 0.5), (x, 0.024, prof + 0.02), (x, -0.10, prof + 0.05)], [UP, UP, unit(UP + Z), Z], 0.050, 0.008, sangle)
        bande(o, 'cuir', [(x, 0.0, d + 0.006), (x, haut * 0.92, d + 0.006)], Z, 0.050, 0.008, sangle)
        block(o, 'laiton', (x, haut * 0.74, d + 0.016), (0.070, 0.055, 0.014), OR, None, 0.005)
        cord(o, [(x * 1.5, haut, -d + 0.02), (x * 1.55, haut + 0.18, -d - 0.02), (x * 1.5, haut + prof * 0.62, -d - 0.08)], 0.008, 5, CHANVRE)
    o.merge(c, (0, haut + 0.01, -d), matrix=m)
    return o


def barque_plate(rng, long=2.16, large=0.88, creux=0.265, bois=(0.95, 0.97, 0.96), brai=(0.40, 0.42, 0.47), lisse_=(0.47, 0.64, 0.66), dedans=1.30):
    """Une barque de marais à fond plat, posée sur son fond, l'avant vers +x ; dedans : ce qui éclaircit son creux, à l'ombre."""
    o, B = Bag(), np.asarray(bois, float)
    demi = lambda x, k=1.0: k * large / 2 * (1 - 0.30 * np.abs(2 * np.asarray(x, float) / long) ** 2.5)
    xs = np.linspace(-long / 2, long / 2, 15)
    leve = lambda x: 0.055 * np.clip(np.abs(2 * np.asarray(x, float) / long) - 0.55, 0, 1) ** 1.5 * 3
    kf = 0.86                                                                               # le fond, un peu plus étroit que les plats-bords
    for k in range(4):
        for s, y, ton, mat in ((-1, 0.0, brai, 'chene'), (1, 0.022, B * dedans, 'bois')):
            z0, z1 = demi(xs, kf) * (-1 + k * 0.5 + 0.008), demi(xs, kf) * (-0.5 + k * 0.5 - 0.008)
            P = np.stack([np.stack([xs, y + leve(xs), z0], 1), np.stack([xs, y + leve(xs), z1], 1)], 1)
            nappe(o, mat, P, np.stack([P[..., 0] + 0.37 * k, P[..., 2]], -1) / 0.9, tints(rng, ton, 0.07), np.broadcast_to(UP * s, P.shape))
    for sz in (-1, 1):
        for r_ in range(2):                                                                  # deux virures à clins par bord
            f0, f1 = r_ / 2, (r_ + 1) / 2
            ligne = lambda f, out: np.stack([xs, f * creux + leve(xs) * (1 - 0.5 * f), sz * (demi(xs, kf + (1 - kf) * f) + out)], 1)
            for s, d0, d1, ton, mat in ((1, 0.012 * (1 - r_) + 0.018 * r_, 0.004, (brai if r_ == 0 else B), 'chene' if r_ == 0 else 'bois'), (-1, -0.012, -0.012, B * dedans * 0.96, 'bois')):
                P = np.stack([ligne(f0, d0 + (0.012 if s > 0 else 0)), ligne(f1, d1)], 1)
                nappe(o, mat, P, np.stack([P[..., 0] + 0.5 * r_, P[..., 1]], -1) / 0.9, tints(rng, ton, 0.06), np.broadcast_to(Z * sz * s, P.shape))
        P = np.stack([xs, creux + leve(xs) * 0.5, sz * demi(xs)], 1)
        poutre(o, 'blanc', P, None, 0.050, 0.032, UP, tints(rng, lisse_, 0.04), 0.007, rng)
    for sx in (-1, 1):                                                                      # les deux tableaux, qui s'ouvrent vers le haut
        z0, z1 = float(demi(long / 2, kf)), float(demi(long / 2))
        y0, y1 = float(leve(long / 2)), creux + float(leve(long / 2)) * 0.5
        for s in (1, -1):
            x0, x1 = sx * (long / 2 + 0.012 * s), sx * (long / 2 + 0.045 + 0.012 * s)
            q = [np.array((x0, y0, -z0)), np.array((x0, y0, z0)), np.array((x1, y1, z1)), np.array((x1, y1, -z1))]
            P = np.array([[q[0], q[3]], [q[1], q[2]]])
            nappe(o, 'bois', P, np.stack([P[..., 2], P[..., 1]], -1) / 0.9, tints(rng, B * (0.95 if s > 0 else dedans * 0.96), 0.05), np.broadcast_to(X * sx * s, P.shape))
        poutre(o, 'blanc', (sx * (long / 2 + 0.045), y1, -z1 - 0.02), (sx * (long / 2 + 0.045), y1, z1 + 0.02), 0.055, 0.034, UP, lisse_, 0.007, rng)
    for x in (-0.70, -0.24, 0.24, 0.70):                                                     # les courbes
        w = float(demi(x, kf)) - 0.02
        poutre(o, 'bois', (x, 0.045, -w), (x, 0.045, w), 0.045, 0.045, UP, tints(rng, B * 1.10, 0.05), 0.006, rng)
        for sz in (-1, 1):
            poutre(o, 'bois', (x, 0.03, sz * w), (x, creux * 0.94, sz * (float(demi(x)) - 0.028)), 0.045, 0.038, X, tints(rng, B * 1.10, 0.05), 0.006, rng)
    for x in (-0.47, 0.47):
        planche(o, 'bois', (x, creux * 0.80, -float(demi(x)) + 0.03), (x, creux * 0.80, float(demi(x)) - 0.03), 0.20, 0.028, UP, tints(rng, B * 1.10, 0.04), 0.006, rng)
    for sx in (-1, 1):
        anneau(o, 'forge', (sx * (long / 2 + 0.075), creux * 0.62, 0), X, 0.034, 0.008, ROUILLE)
    return o


def foene(b, bas, haut, rng, dents=5, large=0.17, long=0.20, bois=(0.95, 0.97, 0.96), fer=('forge', (0.62, 0.60, 0.60))):
    """Une foëne à anguilles : une longue hampe, un peigne de dents barbelées. Le peigne est du côté de « haut », à plat selon X local."""
    bas, haut = np.asarray(bas, float), np.asarray(haut, float)
    d = unit(haut - bas)
    s = unit(np.cross(d, Z if abs(d[2]) < 0.9 else X))
    tube(b, 'bois', [bas, (bas + haut) / 2 + s * 0.008, haut], (0.017, 0.016, 0.014), 7, tint=bois, rng=rng)
    tube(b, fer[0], [haut - d * 0.09, haut + d * 0.02], (0.021, 0.018), 8, tint=fer[1])
    for i in range(dents):
        k = (i - (dents - 1) / 2) / ((dents - 1) / 2)
        l = long * (1.0 - 0.16 * abs(k))
        p = [haut + d * 0.005, haut + d * 0.030 + s * k * large * 0.40, haut + d * 0.075 + s * k * large * 0.5, haut + d * l + s * k * large * 0.52]
        tube(b, fer[0], p, (0.008, 0.008, 0.0075, 0.002), 6, tint=fer[1])
        q = p[3] - d * 0.030
        tube(b, fer[0], [q, q - d * 0.022 + s * (0.014 if k <= 0 else -0.014)], (0.0045, 0.001), 5, tint=fer[1])
    return b


# --- Étoffes et plumes ----------------------------------------------------------------------------------------------------------------------

def silhouette_sur(b, mat, pts, S, u0, v0, ku, kv, tint, d=0.014, fin=2, faces=(1, -1)):
    """Une silhouette (ou un nom de SILHOUETTES) cousue sur l'étoffe S(u, v), son milieu en (u0, v0) ; ku, kv : ce que valent sa largeur et sa hauteur 1 en u et en v."""
    q = np.asarray(SILHOUETTES[pts] if isinstance(pts, str) else pts, float)
    q = q - (q.max(0) + q.min(0)) / 2
    f = trianguler(q)
    T = q[f]
    for _ in range(fin):                                                                     # plus fine, elle suit les plis
        m = (T + np.roll(T, -1, 1)) / 2
        T = np.concatenate([np.stack([T[:, i], m[:, i], m[:, i - 1]], 1) for i in range(3)] + [m])
    q = T.reshape(-1, 2)
    U, V_ = u0 + q[:, 0] * ku, v0 - q[:, 1] * kv
    e = 3e-3
    n = unit(np.cross(S(U + e, V_) - S(U - e, V_), S(U, V_ + e) - S(U, V_ - e)))
    P, F_ = S(U, V_), np.arange(len(q)).reshape(-1, 3)
    for s in faces:
        v = P + n * d * s
        b.add(mat, v, oriente(v, F_, n * s), q, tint, n * s)
    return b


def flamme_au_vent(b, haut, sens, large, long, rng, champ, tete, galon=DORE, vent=0.085, mat='laine', coupe=0.56, tombe=0.16):
    """Une longue flamme à deux queues qui file depuis son mât : champ, sa teinte ; tete, celle du carré du guindant. Rend S(u, v), u au fil du vent, v de haut en bas."""
    haut, d = np.asarray(haut, float), unit(np.asarray(sens, float))
    N, f = unit(np.cross(d, UP)), rng.uniform(0, 6.28, 3)

    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        h = large * (1 - 0.46 * u)
        onde = vent * long * np.clip(u * 3, 0, 1) * (0.62 * np.sin(6.6 * u + 1.2 * v + f[0]) + 0.30 * np.sin(13.0 * u - 1.8 * v + f[1])) * 0.55
        y = -(large - h) * 0.42 - v * h - tombe * long * u ** 1.7 + 0.030 * long * u * np.sin(7.5 * u + f[2])
        return haut + d * (long * u * 0.97)[..., None] + UP * y[..., None] + N * onde[..., None]
    g = lambda u: np.clip((u - coupe) / (1 - coupe), 0, 1)
    for u0, u1, ton, k in ((0.0, 0.17, tete, 5), (0.17, coupe, champ, 11)):
        U, V_ = np.meshgrid(np.linspace(u0, u1, k), np.linspace(0, 1, 9), indexing='ij')
        toile(b, S(U, V_), mat, ton)
    U, V_ = np.meshgrid(np.linspace(coupe, 1, 13), np.linspace(0, 1, 5), indexing='ij')
    toile(b, S(U, V_ * (0.5 - 0.5 * g(U)) + 1e-3 * V_), mat, champ)
    toile(b, S(U, 1 - (1 - V_) * (0.5 - 0.5 * g(U)) - 1e-3 * (1 - V_)), mat, champ)
    if galon is not None:
        u = np.linspace(0, 1, 27)
        w = np.linspace(coupe, 1, 13)
        for q in (S(u, 0 * u), S(u, 0 * u + 1), S(w, 0.5 - 0.5 * g(w)), S(w, 0.5 + 0.5 * g(w)), S(np.full(9, 0.17), np.linspace(0, 1, 9)), S(np.zeros(9), np.linspace(0, 1, 9))):
            tube(b, 'dorure', q, 0.010, 6, tint=galon, caps=False)
    return S


def longue_plume(b, pied, bout, dehors, large=0.045, tons=((0.94, 0.94, 0.92), (0.40, 0.43, 0.48)), courbe=0.05, bague=(0.56, 0.36, 0.28)):
    """Une plume de héron, du pied au bout, sa belle face vers « dehors » : pâle, la pointe sombre."""
    a, z, n = np.asarray(pied, float), np.asarray(bout, float), unit(np.asarray(dehors, float))
    t = np.linspace(0, 1, 11)
    p = a + (z - a) * t[:, None] + n * (courbe * np.sin(np.pi * t))[:, None]
    s = unit(np.cross(n, z - a))
    w = large * np.interp(t, (0, 0.14, 0.24, 0.45, 0.80, 1), (0.02, 0.05, 0.75, 1.0, 0.85, 0.03))
    P = np.stack([p - s * w[:, None], p + n * 0.004, p + s * (w * 0.72)[:, None]], 1)
    c = mix(np.asarray(tons[0]), np.asarray(tons[1]), np.clip((t - 0.52) / 0.20, 0, 1)[:, None, None] * np.ones((1, 3, 1)))
    for sg in (1, -1):
        nappe(b, 'toile', P + n * 0.0015 * sg, np.stack([np.broadcast_to(t[:, None], P.shape[:2]), P[..., 1]], -1), c, np.broadcast_to(n * sg, P.shape))
    tube(b, 'os', [a, p[4] + n * 0.004, p[-2] + n * 0.003], (0.0048, 0.0036, 0.0012), 5, tint=(0.96, 0.92, 0.84))
    if bague is not None:
        tube(b, 'cuir', [a, a + (z - a) * 0.08], 0.008, 6, tint=bague)


# --- Hutte de roseaux ---------------------------------------------------------------------------------------------------------------------------

OGIVE = np.array(((1.00, -0.04), (0.995, 0.42), (0.90, 0.88), (0.66, 1.32), (0.35, 1.68), (0.03, 1.93)))        # une botte : (écart au faîte, hauteur)


def plumets(b, pieds, sens, regard, long, rng, tint=(0.94, 0.86, 0.79), cases=(1, 2), large=0.50, sombre=(0.72, 1.0), tete=None):
    """Des roseaux en plumets (image « moisson ») : leur pied, où ils poussent, vers où ils regardent, leur longueur ; tete : la teinte de leurs têtes, si leur tige en a une autre."""
    P, s, n = (np.asarray(q, float).reshape(-1, 3) for q in (pieds, sens, regard))
    m = len(P)
    s = unit(s)
    n = unit(n - s * np.sum(n * s, 1, keepdims=True))
    L_ = np.broadcast_to(np.asarray(long, float), (m,))[:, None]
    w = np.cross(s, n) * L_ * large / 2
    k = np.asarray(cases)[rng.integers(len(cases), size=m)]
    u, v, e = (k % 4) / 4, (k // 4) / 2, 0.004
    V = np.stack([P - w, P + w, P + w + s * L_, P - w + s * L_], 1).reshape(-1, 3)
    UV = np.stack([np.stack([u + e, v + 0.5 - e], 1), np.stack([u + 0.25 - e, v + 0.5 - e], 1), np.stack([u + 0.25 - e, v + e], 1), np.stack([u + e, v + e], 1)], 1).reshape(-1, 2)
    c = np.array([tints(rng, (1, 1, 1), 0.10, 0.02) for _ in range(m)])[:, None] * (np.asarray((tint, tint, tete or tint, tete or tint), float) * np.array((sombre[0], sombre[0], sombre[1], sombre[1]))[:, None])[None]
    f = (np.arange(m)[:, None, None] * 4 + np.array(((0, 1, 2), (0, 2, 3)))[None]).reshape(-1, 3)
    return b.add('moisson', V, f, UV, np.clip(c, 0, 1).reshape(-1, 3), np.repeat(unit(n * 0.6 + UP * 0.7)[:, None], 4, 1).reshape(-1, 3))


def botte(b, chemin, r, rng, tint, liens=(), cotes=7, corde=CHANVRE):
    """Une botte de roseaux le long d'un chemin ; r : son rayon, ou un par point ; liens : où la corde la serre (0 à 1)."""
    p = np.asarray(chemin, float)
    tube(b, 'chaume', p, r, cotes, tint=tint, rng=rng, bump=0.07)
    R = np.interp(np.linspace(0, 1, 20), np.linspace(0, 1, np.size(r)), np.atleast_1d(r)) if np.size(r) > 1 else np.full(20, float(r))
    for t in liens:
        i = t * (len(p) - 1)
        k = int(min(i, len(p) - 2))
        q = p[k] + (p[k + 1] - p[k]) * (i - k)
        ligature(b, q, unit(p[k + 1] - p[k]), float(np.interp(t, np.linspace(0, 1, 20), R)) + 0.004, 0.045, 0.0085, corde)


class Porte:
    """L'ouverture de la hutte : droite, puis en ogive."""
    bas, haut, demi = 0.03, 1.40, 0.52

    def __call__(self, y):
        return self.demi * (1.0 if y < 1.0 else math.sqrt(max(1 - ((y - 1.0) / 0.46) ** 2, 0.02)))


def pieds_effiloches(b, pieds, dehors, rng, tint, long=0.20, n=3):
    """Au pied des bottes, des brins cassés qui s'écartent."""
    P = np.repeat(np.asarray(pieds, float), n, 0)
    D = np.repeat(np.asarray(dehors, float), n, 0)
    m = len(P)
    a = np.cross(UP, D)
    P = P + D * rng.uniform(0.0, 0.03, (m, 1)) + a * rng.uniform(-0.05, 0.05, (m, 1))
    haut = P + UP * (long * rng.uniform(0.7, 1.3, (m, 1)))
    bas = P + D * rng.uniform(0.05, 0.15, (m, 1)) + a * rng.normal(0, 0.05, (m, 1))
    for i in range(m):
        tube(b, 'chaume', [haut[i], (haut[i] + bas[i]) / 2 + D[i] * 0.004, bas[i]], (0.0085, 0.0085, 0.006), 4, tint=tints(rng, tint, 0.14))


# un canard qui s'envole, vu de côté : son corps, son aile proche, son aile lointaine, sa tête
VOL = {'corps': [(0.50, 0.215), (0.43, 0.255), (0.38, 0.300), (0.31, 0.300), (0.24, 0.255), (0.10, 0.250), (-0.10, 0.250), (-0.30, 0.225), (-0.52, 0.260), (-0.47, 0.175), (-0.30, 0.115), (-0.10, 0.060), (0.08, 0.070), (0.20, 0.120), (0.29, 0.180), (0.37, 0.195), (0.45, 0.180)],
       'pres': [(0.12, 0.17), (0.07, 0.36), (-0.05, 0.56), (-0.21, 0.74), (-0.40, 0.86), (-0.385, 0.75), (-0.435, 0.70), (-0.39, 0.62), (-0.43, 0.56), (-0.37, 0.49), (-0.395, 0.43), (-0.33, 0.37), (-0.30, 0.28), (-0.16, 0.14), (-0.02, 0.12)],
       'loin': [(0.20, 0.20), (0.28, 0.40), (0.34, 0.58), (0.345, 0.78), (0.27, 0.71), (0.255, 0.645), (0.195, 0.635), (0.19, 0.545), (0.13, 0.52), (0.13, 0.42), (0.07, 0.36), (0.05, 0.21)],
       'miroir': [(0.055, 0.31), (0.025, 0.375), (-0.365, 0.485), (-0.345, 0.405)],
       'poitrail': [(0.24, 0.253), (0.12, 0.249), (0.06, 0.16), (0.09, 0.075), (0.20, 0.122), (0.285, 0.180)],
       'tete': [(0.420, 0.258), (0.38, 0.300), (0.31, 0.300), (0.245, 0.262), (0.292, 0.185), (0.37, 0.195), (0.415, 0.190)],
       'bec': [(0.50, 0.215), (0.420, 0.256), (0.414, 0.190), (0.45, 0.180)]}


def enseigne_au_canard(rng, k=0.54, corps=(0.97, 0.97, 0.94), aile=(0.50, 0.64, 0.70), loin=(0.56, 0.54, 0.54), tete=(0.40, 0.58, 0.46), bec=(0.92, 0.74, 0.42), poitrail=(0.68, 0.46, 0.38)):
    """Une planche découpée et peinte, un canard qui s'envole vers +x, sa face vers +z ; son milieu en 0."""
    o = Bag()
    for nom, z, e, ton in (('loin', -0.018, 0.016, loin), ('corps', 0.0, 0.022, corps), ('poitrail', 0.001, 0.024, poitrail), ('tete', 0.002, 0.026, tete), ('bec', 0.002, 0.026, bec), ('pres', 0.021, 0.016, aile), ('miroir', 0.023, 0.018, corps)):
        q = np.asarray(adoucir(VOL[nom], 1)) - (0.0, 0.42)
        silhouette(o, 'blanc', q, (0, 0, z), X, UP, k, e, ton)
    tube(o, 'laiton', [k * np.array((0.268, -0.205, 0)) + Z * 0.013, k * np.array((0.300, -0.125, 0)) + Z * 0.013], 0.006, 5, tint=(0.95, 0.95, 0.92))
    return o


def hutte_de_roseaux(rng, l=1.26, n=27, paille=(0.88, 0.90, 0.96), vieille=(0.70, 0.74, 0.82), rideau_=('basane', (0.62, 0.68, 0.73)), enseigne=True):
    """Une hutte de bottes de roseaux courbées en ogive, leurs plumets croisés au faîte ; son faîte le long de z, son entrée vers +z."""
    b, T, G = Bag(), np.asarray(paille, float), np.asarray(vieille, float)
    q = Ch.spline(np.column_stack([OGIVE, 0 * OGIVE[:, 0]]), 13)
    for sx in (-1, 1):                                                                       # la natte dessous, qui ferme tout
        P = np.stack([np.stack([sx * (q[:, 0] - 0.05), np.maximum(q[:, 1] - 0.03, 0.0), np.full(13, z)], 1) for z in np.linspace(-l, l, 9)], 0)
        toile(b, P if sx < 0 else P[::-1], 'chaume', T * 0.60)
        pied, sens, regard, long = [], [], [], []
        for i in range(n):
            z = -l + (i + 0.5 + 0.25 * sx) * 2 * l / n
            r = rng.uniform(0.043, 0.060)
            p = q * (sx, 1, 1) + (sx * rng.uniform(-0.012, 0.012), 0, z) + np.column_stack([rng.normal(0, 0.007, 13), 0 * q[:, 0], rng.normal(0, 0.006, 13)])
            bout = np.array(((-sx * 0.10, 2.06, z + rng.normal(0, 0.02)), (-sx * 0.20, 2.20 + rng.uniform(-0.04, 0.05), z + rng.normal(0, 0.03))))
            c = tints(rng, mix(T, G, rng.random() ** 1.5), 0.08)
            tube(b, 'chaume', np.vstack([p, bout]), np.interp(np.linspace(0, 1, 15), (0, 0.08, 0.75, 1), (r * 1.22, r, r * 0.86, r * 0.42)), 7, tint=c, rng=rng, bump=0.07)
            pieds_effiloches(b, [p[1] + (sx * r * 0.7, 0, 0)], [(sx, 0, 0)], rng, c)
            d = unit(bout[1] - bout[0])
            for _ in range(2 if i % 3 else 1):
                pied.append(bout[1] - d * 0.10)
                sens.append(d + rng.normal(0, 0.16, 3))
                regard.append((rng.normal(0, 0.5), 0.1, 1) if rng.random() < 0.4 else (-sx, 0.2, rng.normal(0, 0.4)))
                long.append(rng.uniform(0.40, 0.58))
        plumets(b, pied, sens, regard, long, rng)
        for y, s_ in ((0.42, 0), (0.98, 1), (1.46, 2)):                                       # les gaules qui serrent les bottes, cousues à la corde
            x = float(np.interp(y, q[:, 1], q[:, 0]))
            k = int(np.argmin(np.abs(q[:, 1] - y)))
            t = unit(q[min(k + 1, 12)] - q[max(k - 1, 0)])
            o = np.array((sx * t[1], -t[0], 0.0))
            a = np.array((sx * x, y, 0)) + o * 0.082
            zz = np.linspace(-l - 0.10, l + 0.10, 7)
            tube(b, 'ecorce', a + np.stack([0 * zz, 0.008 * np.sin(zz * 3 + s_), zz], 1), (0.021, 0.018), 7, tint=tints(rng, (0.92, 0.82, 0.72), 0.05), rng=rng)
            for z in np.linspace(-l + 0.12, l - 0.12, 7):
                w = np.linspace(0, 2 * np.pi, 9)
                cord(b, a + np.cos(w)[:, None] * o * 0.030 + np.sin(w)[:, None] * np.array((sx * t[0], t[1], 0)) * 0.026 + (0, 0, z) + Z * (0.02 * np.sin(w / 2))[:, None], 0.0075, 5, CHANVRE)
    ogive = lambda x: float(np.interp(abs(x), q[::-1, 0], q[::-1, 1]))                        # la hauteur de l'arche au-dessus de x
    for z, s in ((-l + 0.05, -1), (l - 0.05, 1)):                                            # les deux pignons, bottes debout ; devant, la porte
        for x in np.arange(-0.88, 0.881, 0.088):
            h = ogive(x) - 0.04
            y0 = 0.0 if s < 0 or abs(x) > Porte.demi + 0.03 else 1.44
            if h - y0 > 0.08:
                botte(b, [(x, y0 - 0.03 * (y0 == 0), z), (x + rng.normal(0, 0.006), (y0 + h) / 2, z + 0.012 * s), (x, h, z)], (0.050, 0.046, 0.040), rng, tints(rng, mix(T, G, rng.random() ** 1.5), 0.10), cotes=6)
        for y in ((0.45, 1.05) if s < 0 else (0.45, 1.05)):
            for a, c in (((-1, 1),) if s < 0 else ((-1, -Porte.demi), (Porte.demi, 1))):
                w = float(np.interp(y, q[:, 1], q[:, 0])) - 0.04
                tube(b, 'ecorce', [(max(a, -w), y, z + s * 0.066), (min(c, w), y, z + s * 0.066)], 0.016, 6, tint=(0.92, 0.82, 0.72))
    for sx in (-1, 1):                                                                       # la grosse botte qui borde l'entrée
        p = q * (sx, 1, 1) * (1.02, 1, 1) + (0, 0.02, l + 0.06)
        p = np.vstack([p, [(-sx * 0.13, 2.13, l + 0.06 + 0.05 * sx), (-sx * 0.27, 2.34, l + 0.06 + 0.05 * sx)]])
        botte(b, p, np.interp(np.linspace(0, 1, 15), (0, 0.8, 1), (0.098, 0.082, 0.040)), rng, T, (0.10, 0.22, 0.34, 0.46, 0.58, 0.70), 9)
        d = unit(p[-1] - p[-2])
        plumets(b, [p[-1] - d * 0.12] * 4, [d + rng.normal(0, 0.15, 3) for _ in range(4)], [Z, -Z, (0.8, 0, 1), (-0.8, 0, 1)], 0.62, rng)
        tube(b, 'ecorce', [(sx * Porte.demi, -0.03, l - 0.02), (sx * (Porte.demi + 0.01), 1.48, l - 0.02)], (0.032, 0.028), 7, tint=(0.90, 0.80, 0.70), rng=rng)
    ligature(b, (0, 2.03, l + 0.06), UP, 0.105, 0.13, 0.014, CHANVRE)
    botte(b, [(-0.70, 1.45, l + 0.015), (0, 1.47, l + 0.03), (0.70, 1.45, l + 0.015)], 0.052, rng, T * 0.96, (0.12, 0.30, 0.5, 0.70, 0.88))
    rideau_d_arche(b, Porte(), l - 0.02, *rideau_, rng, None, ('corde', 0.92), 0.58, 0.52, 4, 0.028)
    if enseigne:                                                                             # au-dessus de la porte, un canard de bois peint
        b.merge(enseigne_au_canard(rng), (0.0, 1.715, l + 0.125))
        for x, y in ((-0.17, 1.60), (0.13, 1.60)):
            cord(b, [(x * 0.35, 2.00, l + 0.13), (x * 0.8, 1.80, l + 0.10), (x, y, l + 0.108)], 0.0065, 5, CHANVRE)
    quad(b, 'osier', (-0.92, 0.045, l - 0.1), (0.92, 0.045, l - 0.1), (0.92, 0.045, -l + 0.1), (-0.92, 0.045, -l + 0.1), (0.80, 0.78, 0.70))
    return b
