"""89. La scierie : trois pièces qui vont ensemble, chacune dans sa boîte : le tas de rondins (2.2 x 1.3 x 4.2 m), la pile de planches
(1.7 x 0.95 x 3.4 m) et le chevalet (2.8 x 1 x 1 m).
python e89_scierie.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

PLACES = {'rondins': (-1.90, 0, -0.75), 'planches': (1.05, 0, -0.95), 'chevalet': (0.95, 0, 1.75)}


def poser(e, noms):
    """Chaque pièce est bâtie autour de son origine, puis posée à sa place dans la cour."""
    for nom, fait in noms.items():
        o = Bag()
        fait(o, e.rng)
        e.partie(nom).merge(o, PLACES[nom])
        e.arret.setdefault('places', {})[nom] = PLACES[nom]


def pile(b, rng, r, rangs, long, **k):
    """Des troncs en pyramide, le long de z ; rend leurs centres."""
    out = []
    for j, n in enumerate(rangs):
        for i in range(n):
            x, y = (i - (n - 1) / 2) * r * 2.02, r + j * r * 1.76 + 0.075
            q = r * rng.uniform(0.94, 1.04)
            dz = rng.uniform(-0.10, 0.10)
            l = long / 2 * rng.uniform(0.95, 1.02)
            a, z = (x, y, dz + l), (x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.01, 0.01), dz - l)
            grume(b, a, z, q, rng, **k)
            out.append((x, y, dz + l, q))
    return out


def planches_en_pile(b, rng, mat, tint, large, long, rangs, n, y0=0.13, epais=0.042, cale=0.038, spread=0.10, cale_tint=None, x0=0.0, bouts=0, desordre=0.02, retrait=None):
    """Des planches le long de z, séparées par des tasseaux pour sécher ; rend le dessus."""
    w = large / n
    y = y0
    for j in range(rangs):
        out = retrait[j] if retrait is not None else 0
        for i in range(n - out):
            x = x0 - large / 2 + w * (i + 0.5 + out / 2)
            d = rng.uniform(-desordre, desordre)
            l = long / 2 * rng.uniform(0.97, 1.0)
            poutre(b, mat, (x + rng.uniform(-0.004, 0.004), y + epais / 2, d + l), (x + rng.uniform(-0.004, 0.004), y + epais / 2, d - l), w - 0.012, epais, Y, tints(rng, tint, spread), 0.005, rng, 0.6, bouts=bouts)
        y += epais
        if j < rangs - 1:
            for z in np.linspace(-long * 0.40, long * 0.40, 4):
                poutre(b, mat, (x0 - large / 2 - 0.02, y + cale / 2, z), (x0 + large / 2 + 0.02, y + cale / 2, z), 0.045, cale, Y, teinte(cale_tint if cale_tint is not None else tint) * 0.85, 0.004, rng, bouts=bouts)
            y += cale
    return y


def treteau(b, x, rng, mat, tint, haut=0.66, large=0.80, bois=0.085, pied=0.16):
    """Un X de chevalet : ses quatre pieds, sa traverse."""
    for z, s in ((-1, 1), (1, -1)):
        poutre(b, mat, (x - 0.02, 0.0, z * large / 2), (x + 0.02, haut + 0.20, -z * pied), bois, bois * 0.8, X, tints(rng, tint, 0.08), 0.010, rng, 0.6, bouts=1)
        del s
    poutre(b, mat, (x + 0.05, 0.20, -large * 0.36), (x + 0.05, 0.20, large * 0.36), bois * 0.6, bois * 0.8, Y, np.asarray(teinte(tint)) * 0.9, 0.008, rng)


# --- 89.1 : la scierie des brumes ---------------------------------------------------------------------------------------------------

def rondins_1(b, rng):
    F = np.asarray(FUME)
    for z in (-1.35, 0.0, 1.35):
        poutre(b, 'chene', (-1.08, 0.04, z), (1.08, 0.04, z), 0.13, 0.085, Y, F * 0.9, 0.015, rng, bouts=1)
        for s in (-1, 1):
            poutre(b, 'chene', (s * 1.045, 0.0, z), (s * 1.075, 0.78, z), 0.095, 0.095, Z, tints(rng, F, 0.08), 0.015, rng, 0.6)
            if z:
                sculpture(b, 'loup', 'chene', (s * 1.075, 0.755, z), (s, 0.45, 0), Y, 0.23, F * 1.12, 1000, s < 0)
    logs = pile(b, rng, 0.232, (4, 3, 2), 4.0, tint=(0.70, 0.68, 0.68), mousse=0.70, noeuds=3, courbe=0.025, cotes=16, bout_tint=(0.88, 0.85, 0.82))
    for z in (-0.75, 0.95):                                                                              # deux chaînes par-dessus la pile
        t = np.array([(-1.02, 0.42), (-0.86, 0.60), (-0.62, 0.86), (-0.44, 1.10), (-0.23, 1.235), (0.0, 1.19), (0.23, 1.235), (0.44, 1.10), (0.62, 0.86), (0.86, 0.60), (1.02, 0.42)]) + (0, 0.02)
        chaine_en_ligne(b, spline(np.stack([t[:, 0], t[:, 1], 0 * t[:, 0] + z], 1), 40), 0.085, 0.010, tint=FER_CLAIR)
    for i, nom in ((1, 'triquetra'), (4, 'corbeau'), (5, 'triquetra')):                                       # la marque du bûcheron au bout des troncs
        x, y, z, r = logs[i]
        signe(b, 1, nom, (x, y, z + 0.004), Z, r * 1.45, tint=(0.13, 0.13, 0.14))
    hache(b, (0.30, 1.72, 1.38), (0.215, 1.235, 1.25), (0.0, -1, -0.45), rng, 0.19, F * 1.5)
    sculpture(b, 'corbeau', 'forge', (-0.22, 1.315, 0.35), (-0.8, 0, 0.6), Y, 0.27, (0.30, 0.31, 0.35))
    x, y = logs[0][:2]
    for _ in range(16):
        bouchon(b, (rng.choice((-1, 1)) * rng.uniform(1.0, 1.12), 0.01, rng.uniform(-1.9, 1.9)), Y, rng, 0.17, (0.44, 0.52, 0.32), 'herbe', (0, 1), 0.6)


def chaine_en_ligne(b, p, maillon=0.05, fil=0.006, mat='forge', tint=FER_CLAIR):
    p = np.asarray(p, float)
    s = lengths(p)
    n = int(s[-1] / (maillon * 0.74))
    for i in range(n):
        at, q = (np.array([np.interp((i + t) / n * s[-1], s, p[:, k]) for k in range(3)]) for t in (0.5, 0.55))
        d = unit(q - at)
        side = unit(np.cross(d, Z if abs(d[2]) < 0.9 else Y))
        w = side if i % 2 == 0 else np.cross(side, d)
        a = np.linspace(0, 2 * np.pi, 11)
        tube(b, mat, at + np.sin(a)[:, None] * w * maillon * 0.30 + np.cos(a)[:, None] * d * maillon * 0.5, fil, 5, up=np.broadcast_to(np.cross(w, d), (11, 3)), tint=tint, caps=False)
    return b


def planches_1(b, rng):
    F = np.asarray(FUME)
    for z in (-1.25, 0.0, 1.25):
        poutre(b, 'chene', (-0.84, 0.065, z), (0.84, 0.065, z), 0.14, 0.13, Y, F * 0.8, 0.018, rng, bouts=1)
    y = planches_en_pile(b, rng, 'chene', F * 1.12, 1.58, 3.35, 8, 6, 0.13, 0.044, 0.036, 0.13, F * 0.9, bouts=1, retrait=(0, 0, 0, 0, 0, 0, 1, 2))
    for z in (-1.05, 0.98):                                                                                       # deux sangles de fer rivées
        t = [(-0.815, 0.10), (-0.815, 0.655), (-0.66, y + 0.004), (0.66, y + 0.004), (0.815, 0.655), (0.815, 0.10)]
        bande(b, 'forge', [(p[0], p[1], z) for p in t], [(-1, 0, 0), (-0.8, 0.5, 0), (-0.3, 1, 0), (0.3, 1, 0), (0.8, 0.5, 0), (1, 0, 0)], 0.055, 0.007, FER)
        for x in (-0.4, 0, 0.4):
            rivet(b, (x, y + 0.010, z), Y, 0.012)
    frise(b, 1, 'runes', (-0.60, y + 0.0015, 1.36), (0.60, y + 0.0015, 1.36), Y, 0.13, GRAVE[1])
    # des outils restés dessus : herminette, coins de fer, maillet ; une peau pour s'asseoir
    peau(b, [(0.62, y + 0.012, -0.40), (0.30, y + 0.014, -0.36), (0.0, y + 0.014, -0.30), (-0.42, y + 0.012, -0.26)], [Y] * 4, 0.36, (1.0, 0.97, 0.94), (0.62, 0.62, 0.65), rng, tombe=0.0, pattes=0.14)
    maillet(b, (-0.36, y, 0.44), 60, 1.35, F * 1.3, rng)
    for x, z, w in ((0.12, 0.50, 20), (0.24, 0.42, -30), (0.10, 0.36, 75)):
        lame(b, [(-0.024, -0.075), (0.024, -0.075), (0.032, 0.075), (-0.032, 0.075)], (x, y + 0.012, z), turn(w) @ X, turn(w) @ Z * -1, 0.026, 0.1, 0.55, mat='forge')
    hache(b, (0.52, y + 0.022, 0.86), (0.02, y + 0.030, 0.70), (0.3, 0, -1), rng, 0.16, F * 1.6)


def chevalet_1(b, rng):
    F = np.asarray(FUME)
    for x in (-0.98, 0.72):
        treteau(b, x, rng, 'chene', F, 0.62, 0.84, 0.10)
        ligature(b, (x, 0.57, 0.0), X, 0.080, 0.05, 0.011, 0.85)
    poutre(b, 'chene', (-0.98, 0.16, 0.0), (0.72, 0.16, 0.0), 0.07, 0.09, Y, F * 0.9, 0.010, rng)
    # une poutre qu'on équarrit, sa tête de dragon presque finie
    y = 0.80
    grume(b, (1.36, y, 0), (0.18, y, 0), 0.165, rng, tint=(0.70, 0.68, 0.68), mousse=0.5, noeuds=1, courbe=0.0, cotes=16, bout_tint=(0.88, 0.85, 0.82))
    poutre(b, 'chene', (0.22, y, 0), (-0.98, y, 0), 0.245, 0.245, Y, (0.92, 0.92, 0.90), 0.018, rng, 0.8, bouts=1)
    frise(b, 1, 'torsade', (-0.95, y, 0.1235), (-0.30, y, 0.1235), Z, 0.150, (0.98, 0.96, 0.90))
    frise(b, 1, 'torsade', (-0.30, y, -0.1235), (-0.95, y, -0.1235), -Z, 0.150, (0.98, 0.96, 0.90))
    sculpture(b, 'dragon', 'chene', (-0.93, y - 0.02, 0), (-1, 0.32, 0), Y, 0.60, (0.90, 0.90, 0.88), 2600)
    # la grande scie à deux mains dans son trait, les ciseaux, les copeaux
    dents_de_scie(b, (0.62, y + 0.13, -0.86), (0.62, y + 0.13, 0.86), (0, -0.12, 0), X, 44, 0.020, 0.62, 'acier', 0.005)
    for s in (-1, 1):
        tube(b, 'chene', [(0.62, y - 0.02, s * 0.88), (0.62, y + 0.30, s * 0.88)], (0.018, 0.020), 8, tint=F * 1.5, rng=rng)
        tournage(b, 'forge', [(0.022, -0.02), (0.024, -0.018), (0.024, 0.13), (0.022, 0.132)], (0.62, y + 0.02, s * 0.88), Y, 9, FER)
    maillet(b, (-0.22, y + 0.123, 0.0), 100, 1.0, F * 1.3, rng)
    for x, w in ((-0.52, 12), (-0.60, -8)):
        tube(b, 'chene', [(x, y + 0.140, -0.04), (x + 0.01, y + 0.140, 0.05)], (0.012, 0.015), 7, tint=(0.92, 0.85, 0.75))
        poutre(b, 'acier', (x, y + 0.138, -0.04), (x - 0.01, y + 0.128, -0.17), 0.018, 0.004, Y, 0.62, 0.0005)
    sciure(b, (0.62, 0, 0.06), 0.30, 0.075, rng, (1.0, 0.92, 0.76), 'grains')
    copeaux(b, (-0.62, 0, 0.12), 0.42, 40, rng)


def copeaux(b, at, r, n, rng, tint=(1.0, 0.98, 0.90), boucle=0.036):
    """Des copeaux de rabot, en boucles, tombés en rond."""
    at = np.asarray(at, float)
    for _ in range(n):
        q, a = r * np.sqrt(rng.random()), rng.uniform(0, 6.28)
        k = boucle * rng.uniform(0.5, 1.2)
        t = np.linspace(0, rng.uniform(5.0, 10.0), 11)
        rr = k * (0.30 + 0.70 * t / t[-1])
        ax = unit(rng.normal(size=3) * (1, 0.4, 1))
        m = vers(ax)
        p = np.stack([np.sin(t) * rr, 0 * t, np.cos(t) * rr], 1)
        w = np.array((0, rng.uniform(0.005, 0.011), 0))
        P = np.stack([p - w, p + w], 1) @ m.T
        P = P - (0, P[..., 1].min(), 0) + at + (np.sin(a) * q, 0.002, np.cos(a) * q)
        n_ = np.stack([np.sin(t), 0 * t, np.cos(t)], 1)[:, None] @ m.T
        uv = np.stack([np.repeat((t * k)[:, None], 2, 1), np.repeat(np.array((0, 0.02))[None], 11, 0)], -1) / 0.6 + rng.random(2)
        c = np.broadcast_to(tints(rng, tint, 0.06), P.shape)
        f = np.dot(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]), n_[0, 0]) > 0
        grid(b, 'chene', P, uv, c, np.broadcast_to(n_, P.shape), f)
        grid(b, 'chene', P, uv, c * 0.85, np.broadcast_to(-n_, P.shape), not f)
    return b


# --- 89.2 : le chantier du charpentier ------------------------------------------------------------------------------------------------

def rondins_2(b, rng):
    M = np.asarray(MIEL)
    for z in (-1.30, 1.30):
        poutre(b, 'chene', (-1.09, 0.045, z), (1.09, 0.045, z), 0.14, 0.09, Y, M * 0.85, 0.012, rng, bouts=0)
        for s in (-1, 1):
            poutre(b, 'chene', (s * 1.04, 0.0, z), (s * 1.04, 0.92, z), 0.090, 0.090, Z, tints(rng, M, 0.05), 0.012, rng, 0.4)
            sculpture_pomme(b, (s * 1.04, 0.92, z), 0.040)
            q = np.array([(-0.046, 0.046), (0.046, 0.046), (0.046, -0.046), (-0.046, -0.046), (-0.046, 0.046)])
            for y in (0.14, 0.84):
                bande(b, 'laiton', np.stack([q[:, 0] + s * 1.04, np.full(5, y), q[:, 1] + z], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), 0.034, 0.004, OR, caps=False)
    logs = pile(b, rng, 0.232, (4, 3, 2), 4.0, mat='chene', tint=(0.94, 0.90, 0.82), noeuds=2, courbe=0.010, cotes=16, bout=0, bout_tint=(1.0, 0.97, 0.90))
    for i, (x, y, z, r) in enumerate(logs):                                                                       # les bouts peints en rouge, la marque dorée
        if i in (0, 2, 5, 7):
            tournage(b, 'chene', [(r * 0.90, -0.004), (r * 0.90, 0.003), (0, 0.003)], (x, y, z), Z, 20, (0.72, 0.17, 0.155), rng)
            signe(b, 2, ('tour', 'soleil', 'cles', 'balance')[(0, 2, 5, 7).index(i)], (x, y, z + 0.006), Z, r * 1.35)
        else:
            signe(b, 2, 'tour', (x, y, z + 0.004), Z, r * 0.95, tint=(0.52, 0.12, 0.10))
    for z in (-0.70, 0.90):                                                                                      # deux sangles rouges à boucle
        t = np.array([(-0.98, 0.30), (-0.90, 0.52), (-0.66, 0.83), (-0.46, 1.09), (-0.23, 1.232), (0.0, 1.215), (0.23, 1.232), (0.46, 1.09), (0.66, 0.83), (0.90, 0.52), (0.98, 0.30)])
        p = spline(np.stack([t[:, 0], t[:, 1], 0 * t[:, 0] + z], 1), 25)
        out = unit((p - (0, 0.35, z)) * (1, 1, 0))
        bande(b, 'basane', p, out, 0.065, 0.007, (0.56, 0.17, 0.14))
        anneau(b, 'laiton', p[17] + out[17] * 0.012, out[17], 0.045, 0.007, OR, 14, 5)
    # la canne à mesurer du maître, posée dessus
    poutre(b, 'chene', (-0.05, 1.262, -1.5), (0.02, 1.262, 1.3), 0.035, 0.018, Y, M * 1.1, 0.003, rng)
    for k in range(9):
        block(b, 'laiton', (-0.05 + 0.07 * (k / 8), 1.2725, -1.4 + 2.6 * k / 8), (0.036, 0.003, 0.010), OR, None, 0.001)


def planches_2(b, rng):
    M = np.asarray(MIEL)
    for z in (-1.25, 0.0, 1.25):
        block(b, 'roc', (-0.62, 0.05, z), (0.26, 0.10, 0.24), (0.80, 0.80, 0.82), None, 0.02, 0.006, rng)
        block(b, 'roc', (0.62, 0.05, z), (0.26, 0.10, 0.24), (0.76, 0.76, 0.78), None, 0.02, 0.006, rng)
        poutre(b, 'chene', (-0.82, 0.125, z), (0.82, 0.125, z), 0.09, 0.055, Y, M * 0.8, 0.008, rng, bouts=0)
    y = planches_en_pile(b, rng, 'chene', M * 1.06, 1.56, 3.35, 7, 6, 0.152, 0.042, 0.038, 0.07, M * 0.9, bouts=0, desordre=0.008)
    # une bâche rayée roulée sur le côté, à demi tirée
    ro, cr = (0.56, 0.105, 0.090), (0.92, 0.87, 0.76)
    xs = np.linspace(-0.86, 0.86, 13)
    zs = np.linspace(-1.70, -0.10, 12)
    P = np.stack([np.stack([xs, np.where(np.abs(xs) > 0.80, y - 0.30, y + 0.012) + 0.010 * np.sin(z * 9 + xs * 4), np.full(13, z) + 0.02 * np.sin(xs * 7)], 1) for z in zs], 1)
    P[1, :, 0], P[-2, :, 0] = -0.80, 0.80
    P[1, :, 1], P[-2, :, 1] = y + 0.004, y + 0.004
    col = [ro if (j // 2) % 2 == 0 else cr for j in range(11)]
    for j in range(11):
        sheet(b, 'laine', P[:, j:j + 2], col[j])
    tube(b, 'laiton', P[:, -1] + (0, 0.006, 0), 0.008, 5, tint=OR, caps=False)
    for x in (-0.55, 0.55):
        sac_de_sable(b, (x, y + 0.012, -1.28), rng)
    # l'équerre, le compas, le rabot et ses copeaux, un cruchon
    equerre(b, (0.30, y + 0.002, 0.35), 0.52, 25)
    rabot(b, (-0.38, y, 0.55), rng, 70)
    copeaux(b, (-0.30, y, 0.78), 0.22, 22, rng)
    copeaux(b, (-0.55, 0, 1.86), 0.24, 14, rng)
    cruche(b, (0.56, y, 1.05), 0.085, 0.22, (0.88, 0.78, 0.60), yaw=-30)
    chope(b, (0.40, y, 1.18), 0.045, 0.11, 'chene', M, ('laiton', OR), yaw=40, rng=rng)
    signe(b, 2, 'tour', (0.0, y + 0.0015, 1.36), Y, 0.40, up=-Z, tint=(0.52, 0.12, 0.10))


def sac_de_sable(b, at, rng, r=0.10):
    o = sac(r, 0.20, rng, tint=LIN)
    return b.merge(o, at)


def equerre(b, at, k, yaw):
    o = Bag()
    poutre(o, 'acier', (0, 0.004, 0), (k, 0.004, 0), 0.040, 0.004, Y, 0.60, 0.0005)
    poutre(o, 'chene', (0, 0.010, -0.02), (0, 0.010, k * 0.62), 0.046, 0.020, Y, (0.60, 0.44, 0.34), 0.003)
    for z in (0.04, 0.12):
        rivet(o, (0, 0.020, z), Y, 0.007, 'laiton', OR)
    return b.merge(o, at, yaw)


def rabot(b, at, rng, yaw=0.0, k=1.0, tint=(0.70, 0.52, 0.40)):
    o = Bag()
    block(o, 'chene', (0, 0.036, 0), (0.30, 0.066, 0.066), tint, None, 0.008, rng=rng, soft=0.2)
    tube(o, 'chene', spline([(-0.115, 0.066, 0), (-0.135, 0.115, 0), (-0.105, 0.135, 0)], 6), (0.015, 0.013, 0.012), 7, tint=np.asarray(tint) * 0.9, rng=rng)
    tournage(o, 'chene', [(0.013, 0), (0.017, 0.016), (0.022, 0.034), (0.014, 0.050), (0, 0.054)], (0.105, 0.066, 0), Y, 9, np.asarray(tint) * 0.9)
    block(o, 'chene', (-0.012, 0.092, 0), (0.016, 0.075, 0.044), tint, turn(0, 0, 32), 0.003)
    block(o, 'acier', (0.004, 0.095, 0), (0.004, 0.095, 0.040), 0.62, turn(0, 0, 32), 0.001)
    block(o, 'laiton', (0, 0.003, 0), (0.302, 0.005, 0.068), OR, None, 0.001)
    return b.merge(o, at, yaw, scale=k)


def chevalet_2(b, rng):
    M = np.asarray(MIEL)
    for x in (-0.88, 0.88):                                                                                       # deux tréteaux d'atelier
        poutre(b, 'chene', (x, 0.655, -0.44), (x, 0.655, 0.44), 0.105, 0.085, Y, tints(rng, M, 0.05), 0.010, rng, bouts=0)
        for z in (-0.32, 0.32):
            for s in (-1, 1):
                poutre(b, 'chene', (x + s * 0.03, 0.645, z), (x + s * 0.21, 0.0, z * 1.18), 0.060, 0.060, Z, tints(rng, M, 0.07), 0.008, rng, 0.4)
            poutre(b, 'chene', (x - 0.14, 0.24, z * 1.10), (x + 0.14, 0.24, z * 1.10), 0.045, 0.045, Y, M * 0.9, 0.006, rng)
        bande(b, 'laiton', [(x - 0.053, 0.70, 0.4405), (x + 0.053, 0.70, 0.4405)], Z, 0.05, 0.004, OR)
    # un pan de colombage qu'on assemble : deux sablières, trois poteaux, une croix
    y, e_ = 0.760, 0.115
    for z in (-0.355, 0.355):
        poutre(b, 'chene', (-1.36, y, z), (1.36, y, z), e_, e_, Y, tints(rng, (0.98, 0.95, 0.88), 0.04), 0.008, rng, 0.4, bouts=0)
    for x in (-1.10, -0.10, 0.92):
        poutre(b, 'chene', (x, y, -0.300), (x, y, 0.300), e_ * 0.92, e_ * 0.94, Y, tints(rng, (0.94, 0.90, 0.82), 0.05), 0.008, rng, 0.4)
    for a, z in (((-1.05, -0.29), (-0.15, 0.29)), ((-1.05, 0.29), (-0.15, -0.29)), ((-0.04, 0.29), (0.86, -0.29))):
        poutre(b, 'chene', (a[0], y - 0.012, a[1]), (z[0], y - 0.012, z[1]), 0.070, 0.066, Y, tints(rng, (0.92, 0.87, 0.78), 0.05), 0.006, rng, 0.4)
    for x in (-1.10, -0.10, 0.92):
        for z in (-0.355, 0.355):
            tournage(b, 'chene', [(0.012, 0), (0.011, 0.034), (0, 0.036)], (x, y + e_ / 2 - 0.004, z), Y, 7, (0.70, 0.52, 0.40))
    frise(b, 2, 'rosettes', (-1.34, y, 0.4135), (1.34, y, 0.4135), Z, 0.095, (1.0, 0.98, 0.92))
    # la scie dans son trait, le maillet, les chevilles dans un panier, les copeaux
    scie_a_cadre(b, (0.42, y + 0.020, 0.355), 1.0, matrix=turn(90) @ turn(0, 0, -7), tint=M * 1.05, corde=(0.95, 0.18, 0.14), rng=rng)
    maillet(b, (-0.62, y + e_ / 2, 0.355), 95, 1.05, (0.72, 0.56, 0.44), rng)
    equerre(b, (-0.36, y + e_ / 2 - 0.002, -0.33), 0.44, 8)
    o = panier(0.115, 0.13, rng, 1.2, True, 1.0)
    for i in range(20):
        a, q = i * 2.4, 0.085 * np.sqrt((i + 0.5) / 20)
        p = np.array((np.sin(a) * q, 0.07, np.cos(a) * q))
        tube(o, 'chene', [p, p + (np.sin(a) * 0.03, 0.11, np.cos(a) * 0.03)], 0.0105, 6, tint=tints(rng, (0.86, 0.74, 0.60), 0.1))
    b.merge(o, (1.22, 0, 0.30), yaw=30)
    sciure(b, (0.42, 0, 0.36), 0.20, 0.055, rng, (1.0, 0.92, 0.76), 'grains')
    copeaux(b, (-0.45, 0, 0.30), 0.40, 44, rng)


# --- 89.3 : le chantier naval ----------------------------------------------------------------------------------------------------------

def rondins_3(b, rng):
    D = np.asarray(DERIVE)
    for z in (-1.30, 0.05, 1.35):                                                                                    # des côtes de baleine en guise de berceau
        for s in (-1, 1):
            p = spline([(0.0, 0.040, z), (s * 0.70, 0.045, z), (s * 1.03, 0.30, z), (s * 1.05, 0.86, z)], 13)
            sweep(b, 'os', p, np.array(((-1, 0), (-0.7, 0.6), (0, 0.85), (0.7, 0.6), (1, 0), (0.7, -0.6), (0, -0.85), (-0.7, -0.6))) * 0.045, Z, IVOIRE, rng, scale=np.interp(np.linspace(0, 1, 13), (0, 0.6, 1), (1.0, 1.05, 0.5))[:, None] * np.ones(2))
    logs = pile(b, rng, 0.228, (4, 3, 2), 3.9, mat='bois', tint=(0.80, 0.83, 0.85), noeuds=4, courbe=0.035, cotes=16, bout=2, bout_tint=(0.84, 0.85, 0.85))
    for z in (-0.80, 0.80):
        t = np.array([(-0.99, 0.30), (-0.90, 0.52), (-0.66, 0.82), (-0.46, 1.08), (-0.23, 1.215), (0.0, 1.17), (0.23, 1.215), (0.46, 1.08), (0.66, 0.82), (0.90, 0.52), (0.99, 0.30)]) + (0, 0.012)
        for w in (-0.022, 0.012, 0.046):
            cord(b, spline(np.stack([t[:, 0], t[:, 1], 0 * t[:, 0] + z + w], 1), 27), 0.0165, 6, 0.95)
        noeud(b, (0.0, 1.20, z + 0.04), 0.016, 0.24, Y, 0.95, rng)
    for i in (1, 6):
        x, y, z, r = logs[i]
        signe(b, 3, ('ancre', 'baleine')[i == 6], (x, y, z + 0.004), Z, r * 1.35, tint=(0.20, 0.32, 0.38))
    ancre(b, (0.55, 0.0, 2.12), 1.05, rng, (-10, -14, 6))
    for _ in range(14):                                                                                                 # bernicles et goémon sur le bois
        x, y, z, r = logs[rng.integers(0, 7)]
        q = np.array((x, y + r * 0.96, rng.uniform(-1.6, 1.6)))
        for _ in range(3):
            tournage(b, 'croute', [(0.022, 0), (0.013, 0.018), (0.008, 0.016), (0, 0.010)], q + rng.uniform(-0.05, 0.05, 3) * (1, 0.1, 1), Y, 7, (0.90, 0.88, 0.82))
    for _ in range(10):
        bouchon(b, (rng.choice((-1, 1)) * rng.uniform(0.92, 1.02), 0.06, rng.uniform(-1.7, 1.8)), (0, 0.4, 0), rng, 0.20, (0.24, 0.32, 0.20), 'herbe', (0, 1), 0.8)


def ancre(b, at, h, rng, pose=(0, 0, 0), tint=(0.55, 0.52, 0.50), mat='fer'):
    """Ancre à jas de bois, debout sur sa croix."""
    o = Bag()
    prisme(o, mat, [(0, 0.05 * h, 0), (0, 0.5 * h, 0), (0, 0.93 * h, 0)], np.array([(-1, 0), (-0.6, 0.6), (0.6, 0.6), (1, 0), (0.6, -0.6), (-0.6, -0.6)]) * 0.030 * h, Z, tint, None, rng, [(1.25, 1.25), (1, 1), (0.8, 0.8)])
    a = np.radians(np.linspace(-68, 68, 13))
    p = np.stack([np.sin(a) * 0.40 * h, 0.42 * h - np.cos(a) * 0.40 * h + 0.02 * h, 0 * a], 1)
    prisme(o, mat, p, np.array([(-1, 0), (-0.6, 0.6), (0.6, 0.6), (1, 0), (0.6, -0.6), (-0.6, -0.6)]) * 0.030 * h, Z, tint, None, rng, np.interp(np.linspace(0, 1, 13), (0, 0.5, 1), (0.55, 1.25, 0.55))[:, None] * np.ones(2))
    for s in (-1, 1):
        q = p[0 if s < 0 else -1]
        d = unit(q - p[2 if s < 0 else -3])
        lame(o, np.array([(-0.075, -0.02), (0.075, -0.02), (0.0, 0.17)]) * h, q - d * 0.06 * h, Z, d, 0.016, 0.2, 0.52, 1.25, mat, (0, 0.04 * h))
    poutre(o, 'bois', (0, 0.86 * h, -0.36 * h), (0, 0.86 * h, 0.36 * h), 0.070 * h, 0.075 * h, Y, DERIVE, 0.012, rng, bouts=2)
    for s in (-0.16, 0.16):
        ligature(o, (0, 0.86 * h, s * h), Z, 0.05 * h, 0.05 * h, 0.009 * h, 0.95)
    anneau(o, mat, (0, 0.985 * h, 0), X, 0.060 * h, 0.012 * h, tint, 16, 6)
    cord(o, spline([(0, 1.03 * h, 0.0), (0.10 * h, 0.80 * h, 0.09 * h), (0.16 * h, 0.35 * h, 0.12 * h), (0.36 * h, 0.03, 0.16 * h), (0.62 * h, 0.02, 0.02 * h), (0.55 * h, 0.02, -0.20 * h)], 31), 0.016 * h, 6, 0.95)
    return b.merge(o, at, *pose)


def planches_3(b, rng):
    D = np.asarray(DERIVE)
    for z in (-1.20, 0.0, 1.20):                                                                                      # des vertèbres sous la pile
        for x in (-0.55, 0.55):
            tournage(b, 'os', [(0.0, 0), (0.125, 0.0), (0.130, 0.02), (0.100, 0.065), (0.130, 0.11), (0.125, 0.128), (0, 0.128)], (x, 0, z), Y, 12, (0.92, 0.90, 0.85), rng)
            for t in (0.4, 2.5, 4.6):
                poutre(b, 'os', (x + np.sin(t) * 0.10, 0.065, z + np.cos(t) * 0.10), (x + np.sin(t) * 0.24, 0.055, z + np.cos(t) * 0.24), 0.05, 0.03, Y, (0.90, 0.88, 0.82), 0.008, rng)
        poutre(b, 'bois', (-0.84, 0.155, z), (0.84, 0.155, z), 0.085, 0.055, Y, D * 0.85, 0.010, rng, bouts=2)
    # des bordés longs et souples, plus clairs ; ceux du dessus ploient, un peint en bleu
    y = 0.184
    for j in range(6):
        n = 5 if j < 5 else 3
        w = 1.50 / 5
        for i in range(n):
            x = -0.75 + w * (i + 0.5 + (5 - n) / 2)
            d, l = rng.uniform(-0.05, 0.05), 1.66 * rng.uniform(0.95, 1.02)
            t = np.linspace(-1, 1, 9)
            sag = 0.018 * t ** 2 * (0.4 + 0.2 * j)
            p = np.stack([np.full(9, x) + rng.uniform(-0.01, 0.01), y + 0.018 + sag, d + t * l], 1)
            c = tints(rng, (0.27, 0.45, 0.56) if (i, j) in ((1, 4), (2, 5), (4, 2)) else D * 1.12, 0.09)
            poutre(b, 'bois', p[::-1], None, w - 0.016, 0.034, Y, c, 0.005, rng, 0.8, bouts=2, scale=np.stack([np.interp(t, (-1, -0.75, 0.8, 1), (0.62, 1, 1, 0.55)), np.ones(9)], 1))
        y += 0.034
        if j < 5:
            for z in (-1.15, 0.0, 1.15):
                poutre(b, 'bois', (-0.78, y + 0.021, z), (0.78, y + 0.021, z), 0.05, 0.036, Y, D * 0.8, 0.005, rng, bouts=2)
            y += 0.040
    for z in (-0.95, 0.95):
        t = [(-0.785, 0.10), (-0.785, 0.52), (-0.50, y + 0.010), (0.0, y + 0.016), (0.50, y + 0.010), (0.785, 0.52), (0.785, 0.10)]
        for w in (-0.013, 0.013):
            cord(b, spline([(p[0], p[1], z + w) for p in t], 23), 0.0125, 6, 0.95)
    # membrures courbes empilées, maillet à calfater, étoupe, coquilles
    for k in range(4):
        a = np.linspace(0.10, 1.45, 9)
        p = np.stack([-0.36 + 0.78 * np.sin(a) * 0.92, np.full(9, y + 0.026 + 0.050 * k), -0.20 + 0.62 * np.cos(a) + 0.03 * k], 1)
        poutre(b, 'bois', p, None, 0.075, 0.046, Y, tints(rng, (0.96, 0.94, 0.90), 0.07), 0.008, rng, 0.7, bouts=2)
    maillet(b, (-0.42, y + 0.004, 0.78), -30, 1.15, (0.86, 0.84, 0.80), rng)
    for k in range(3):
        a = np.linspace(0, 2 * np.pi, 19)
        cord(b, np.stack([np.sin(a) * (0.085 + 0.006 * k) + 0.42, y + 0.014 + 0.018 * k + 0 * a, np.cos(a) * (0.085 + 0.006 * k) + 0.74], 1), 0.0115, 5, (0.86, 0.80, 0.68))
    crabe(b, (0.10, y + 0.004, 1.25), 0.12, 15)


def chevalet_3(b, rng):
    D = np.asarray(DERIVE)
    for x in (-0.82, 0.70):
        treteau(b, x, rng, 'bois', D, 0.36, 0.86, 0.085, 0.26)
        ligature(b, (x, 0.315, 0.0), X, 0.070, 0.05, 0.010, 0.95)
        poutre(b, 'bois', (x, 0.330, -0.24), (x, 0.330, 0.24), 0.08, 0.05, Y, D * 0.95, 0.008, rng)
    # une barque en construction : la quille, l'étrave, les membrures, trois virures posées
    quille, haut, large, etrave, arriere = 0.375, 0.50, 0.42, 1.30, -1.26

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = np.sin(np.clip(t * 1.30, 0, 1) * np.pi / 2) ** 0.85 * (1 - 0.34 * np.clip(t - 0.62, 0, 1) ** 1.2 * 2)
        a = f * np.pi / 2
        x = etrave + (arriere - etrave) * t - 0.30 * f ** 1.6 * (1 - t) ** 2 * 1.2
        y = quille + haut * (1 - f) ** 1.05 * (1 + 0.42 * (1 - t) ** 2.4 + 0.12 * t ** 3) + 0.12 * f ** 2 * (1 - t) ** 3
        return np.stack([x, y, large * g * np.cos(a) ** 0.72], -1)
    bois_ = (0.96, 0.95, 0.92)
    bordage(b, 'bois', S, 4, ((0.27, 0.45, 0.56), bois_, bois_, (0.90, 0.90, 0.88)), rng, 18, 0.016, 1.3, (0.80, 0.80, 0.78), f=(0.42, 0.985))
    for t in np.linspace(0.12, 0.94, 9):                                                                                # les membrures dépassent
        f = np.linspace(0.0, 0.97, 9)
        for s in (-1, 1):
            p = S(np.full(9, t), f) * (1, 1, s) * (1, 1, 0.93) + (0, 0.006, 0)
            p[0, 1] += 0.055
            poutre(b, 'bois', p, None, 0.030, 0.040, X, tints(rng, (0.98, 0.95, 0.90), 0.05), 0.005, rng, 0.6, bouts=2)
    q = S(np.linspace(0, 1, 13), np.ones(13)) * (1, 1, 0)
    poutre(b, 'bois', q - (0, 0.030, 0), None, 0.055, 0.075, Y, (0.90, 0.88, 0.84), 0.008, rng, 0.7, bouts=2)
    P = S(0 * np.arange(9.0), np.linspace(1, 0, 9)) * (1, 1, 0)
    et = np.vstack([P + (0.016, 0, 0), [(etrave + 0.040, quille + haut * 1.42 + 0.14, 0)]])
    poutre(b, 'bois', spline(et, 13), None, 0.050, 0.075, X, (0.92, 0.90, 0.86), 0.010, rng, 0.8, bouts=2)
    sculpture(b, 'queue', 'os', et[-1] - (0, 0.02, 0), X, Y, 0.21, IVOIRE, 1100)
    ligature(b, et[-1] - (0, 0.05, 0), Y, 0.03, 0.06, 0.0085, 0.95, (0.040, 0.029))
    P = S(np.ones(7), np.linspace(0, 1, 7))                                                                              # l'étambot et son tableau
    v = np.vstack([P * (1, 1, 1), (P * (1, 1, -1))[::-1][1:]])
    c = v.mean(0)
    w = np.vstack([v, [c]])
    f = [(i, i + 1, len(v)) for i in range(len(v) - 1)] + [(len(v) - 1, 0, len(v))]
    for nx in (-1, 1):
        b.add('bois', w + (nx * 0.012, 0, 0), oriente(w, f, (nx, 0, 0)), w[:, (2, 1)] / np.asarray(TILE['bois']), (0.88, 0.88, 0.86))
    for s in (-1, 1):                                                                                                   # des serre-joints de bois tiennent la dernière virure
        for t in (0.34, 0.66):
            p = S(t, 0.44) * (1, 1, s)
            for z in (-0.045, 0.045):
                poutre(b, 'chene', p + (0, -0.05, z), p + (0, 0.10, z), 0.030, 0.026, X, MIEL, 0.004, rng)
            tube(b, 'chene', [p + (0, 0.065, -0.11), p + (0, 0.065, 0.11)], 0.010, 7, tint=(0.70, 0.56, 0.44))
            boule(b, 'chene', p + (0, 0.065, s * 0.12), 0.018, (0.70, 0.56, 0.44), 8, 5)
    # le pot de brai sur ses braises, la brosse, le maillet, les copeaux
    o = Bag()
    tournage(o, 'forge', [(0.0, 0.065), (0.085, 0.075), (0.118, 0.14), (0.108, 0.225), (0.122, 0.24), (0.112, 0.243), (0.098, 0.20), (0, 0.20)], cotes=14, tint=np.array([teinte(FER) * 0.8] * 6 + [np.array((0.05, 0.045, 0.045))] * 2))
    for t in (0.3, 2.4, 4.5):
        tube(o, 'forge', [(np.sin(t) * 0.09, 0.10, np.cos(t) * 0.09), (np.sin(t) * 0.15, 0.0, np.cos(t) * 0.15)], (0.012, 0.009), 6, tint=FER)
    for i in range(12):
        a, r = i * 2.4, 0.10 * np.sqrt((i + 0.5) / 12)
        block(o, 'lueur' if i % 3 == 0 else 'roc', (np.sin(a) * r, 0.022, np.cos(a) * r), (0.045, 0.035, 0.04), (1.0, 0.42, 0.16) if i % 3 == 0 else (0.17, 0.16, 0.17), turn(*rng.uniform(0, 360, 3)), 0.008)
    tube(o, 'bois', [(0.03, 0.21, 0.0), (0.12, 0.42, 0.06)], (0.012, 0.013), 7, tint=D * 1.1)
    o.halos.append([0, 0.05, 0, 'ff7a30', 0.32])
    o.lights.append([0, 0.10, 0, 'ff8840', 2.2, 0.8])
    b.merge(o, (1.22, 0, 0.34))
    maillet(b, (-1.22, 0, 0.36), 30, 1.1, (0.86, 0.84, 0.80), rng)
    copeaux(b, (-0.10, 0, 0.32), 0.42, 34, rng, (1.0, 0.98, 0.92))


def choix(r, p, c, boue=(0.62, 0.52, 0.42), fort=0.40):
    def fait(e):
        poser(e, {'rondins': r, 'planches': p, 'chevalet': c})
        e.salir(0.18, fort, boue)
    return fait


CHOIX = {'numero': 89, 'element': 'La scierie', 'boite': (6.0, 1.3, 4.2), 'choix': {
    1: {'titre': 'La scierie des brumes', 'texte': "troncs moussus sous les chaînes, planches ferrées, poutre qu'on taille en dragon, scie à deux mains", 'fait': choix(rondins_1, planches_1, chevalet_1)},
    2: {'titre': 'Le chantier du charpentier', 'texte': "troncs pelés aux bouts marqués, planches au séchage, pan de colombage qu'on assemble", 'fait': choix(rondins_2, planches_2, chevalet_2, fort=0.30)},
    3: {'titre': 'Le chantier naval', 'texte': "bois de mer sur des côtes de baleine, bordés souples, ancre, barque en construction, pot de brai", 'fait': choix(rondins_3, planches_3, chevalet_3, (0.66, 0.60, 0.52), 0.30)}}}

VUES = {'jeu': {'decor': 'log_pile', 'avec': [['plank_stack', 2.95, 0, -0.2, 0], ['sawhorse', 2.85, 0, 2.5, 0]], 'look': [1.3, 0.5, 0.6], 'half': 1.9, 'cap': 25, 'plongee': 16}, 'groupe': [('r0_0', 1.0)], 'groupe_haut': 330, 'rangs': [
    (640, [{'cap': 20, 'plongee': 17, 'marge': 1.03, 'large': 1.12}, {'scene': 1, 'cap': -14, 'plongee': 10, 'look': [0.40, 0.84, 0.4], 'half': 1.74, 'gens': [['villager', 2.45, 2.25, -95, 3, ''], ['villager', -0.42, 1.55, 60, 4, '']], 'large': 1.0}]),
    (440, [{'cap': 26, 'plongee': 12, 'look': [-1.75, 0.68, 0.9], 'half': 0.86, 'large': 1.0}, {'cap': -20, 'plongee': 24, 'look': [1.05, 0.66, -0.3], 'half': 0.86, 'large': 1.0},
           {'cap': 14, 'plongee': 14, 'look': [0.95, 0.52, 1.75], 'half': 0.72, 'large': 1.35}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
