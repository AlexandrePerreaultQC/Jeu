"""119. Les ponts des rivières et des douves (IslandData.bridges) : un même dessin pour 13, 18 et 24 m (ponts.py). python e119_ponts.py <dossier> [choix] [brouillon]"""
import sys

from ponts import *  # noqa: F401,F403
from ponts import Ch, nappe  # noqa: F401
from arbres import plantes
from batir import dalles, epi, girouette, grimpante
from e103_manoir import ancre_marine
from noble import colonne, culot, toit_rond
from sacre import pile_, pignonnet

DEMI = 9.0


# --- 1. Le pont aux dragons ----------------------------------------------------------------------------------------------------------

def portail_aux_dragons(rng, bois, gris, y0=3.30, demi=3.24, prof=0.42):
    """Une porte de bois sculpté à l'entrée du pont : on arrive par +z. Quatre poteaux, deux entraits, un petit toit dont les planches de rive se croisent en têtes de dragon."""
    o = Bag()
    for sx in (-1, 1):
        for z in (-prof, prof):
            a, h = np.array((sx * (demi + 0.05), -0.75, z)), np.array((sx * (demi - 0.03), y0 + 0.02, z))
            poutre(o, 'chene', a, h, 0.26, 0.26, X, tints(rng, bois, 0.05), 0.034, rng, bouts=1)
            f = Z * (1 if z > 0 else -1)
            k = lambda t: a + (h - a) * t + f * 0.131
            frise(o, 1, 'spirales' if z > 0 else 'tresse', k(0.22), k(0.93), f, 0.175, GRAVE[1], retrait=0.002, renverse=z < 0)
            s = X * sx
            k = lambda t: a + (h - a) * t + s * 0.131
            frise(o, 1, 'runes', k(0.25), k(0.60), s, 0.15, GRAVE[1], retrait=0.002)
            for y in (-0.02, 1.42, 2.98):                                                   # les frettes de fer
                c = a + (h - a) * ((y + 0.75) / (y0 + 0.77))
                q = np.array(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))) * 0.134
                bande(o, 'forge', [c + X * i + Z * j for i, j in q], [unit(X * i + Z * j) for i, j in q], 0.055, 0.008, FER)
            block(o, 'roc', (a[0], -0.17, z), (0.52, 0.34, 0.52), tints(rng, (0.62, 0.64, 0.69), 0.08), turn(rng.uniform(-9, 9)), 0.06, 0.03, rng, 0.5)
        # entre les deux poteaux : un panneau bas, qui suit le garde-corps
        for y in (0.24, 0.54, 0.84):
            planche(o, 'chene', (sx * (demi + 0.10), y, -sx * prof), (sx * (demi + 0.10), y, sx * prof), 0.275, 0.055, X * sx, tints(rng, gris, 0.08), 0.010, rng, n=1)
        poutre(o, 'chene', (sx * demi, 1.06, -prof - 0.02), (sx * demi, 1.06, prof + 0.02), 0.17, 0.14, UP, tints(rng, bois, 0.05), 0.022, rng, n=1)
        poutre(o, 'chene', (sx * (demi - 0.03), y0 + 0.10, -prof - 0.42), (sx * (demi - 0.03), y0 + 0.10, prof + 0.42), 0.24, 0.20, UP, tints(rng, bois, 0.05), 0.030, rng, bouts=1)
        for z in (-prof, prof):                                                             # l'aisselier, courbé
            p = Ch.spline(np.array([(sx * (demi - 0.08), 2.36, z), (sx * (demi - 0.26), 2.96, z), (sx * (demi - 0.86), 3.40, z), (sx * (demi - 1.42), 3.53, z)]), 9)
            prisme(o, 'chene', p, pan(0.12, 0.17, 0.024), np.broadcast_to(Z, p.shape), tints(rng, bois, 0.05), None, rng)
    yb = y0 + 0.33
    for z in (-prof, prof):
        poutre(o, 'chene', (-demi - 0.62, yb, z), (demi + 0.62, yb, z), 0.22, 0.27, UP, tints(rng, bois, 0.05), 0.034, rng, bouts=1, courbe=0.07)
        f = Z * (1 if z > 0 else -1)
        n = 9
        x = np.linspace(-demi - 0.55, demi + 0.55, n) * (1 if z > 0 else -1)
        y = yb + 0.07 * (1 - (x / (demi + 0.62)) ** 2)
        P = np.stack([np.stack([x, y + s * 0.088, np.full(n, z) + f[2] * 0.113], 1) for s in (1, -1)], 1)
        frise_sur(o, 1, 'tresse', P, GRAVE[1], normale=f)
    pente = 0.64
    ye = yb + 0.02
    yr = ye + pente * (demi + 0.42)
    # la charpente du pignon : poinçon, contrefiches, une planche ajourée
    for z in (-prof, prof):
        poutre(o, 'chene', (0, yb + 0.16, z), (0, yr - 0.05, z), 0.20, 0.17, X, tints(rng, bois, 0.05), 0.026, rng)
        for sx in (-1, 1):
            poutre(o, 'chene', (sx * 0.10, yb + 0.30, z), (sx * 1.30, yr - pente * 1.30 - 0.05, z), 0.13, 0.13, Z, tints(rng, bois, 0.06), 0.020, rng)
            poutre(o, 'chene', (sx * 2.06, yb + 0.16, z), (sx * 2.06, yr - pente * 2.06 - 0.02, z), 0.13, 0.13, X, tints(rng, bois, 0.06), 0.020, rng)
    poutre(o, 'chene', (0, yb, -prof), (0, yb, prof), 0.17, 0.17, UP, tints(rng, bois, 0.05), 0.022, rng, n=1)
    cv = dict(mat='chene', tint=np.asarray(FUME) * (1.18, 1.22, 1.28), rang=0.21, large=0.16, epais=0.020, forme='pointu', mousse=0.26, spread=0.13)
    for sens in (0, 180):
        q, _ = pignonnet(rng, demi + 0.42, 0.66, pente, cv, ('chene', bois), (1, 'tresse', GRAVE[1]), 'dragon' if sens == 0 else None, 1.45, 0.86 if sens == 0 else 0.0, 0.30, ton_tete=0.86)
        o.merge(q, (0, ye + 0.10, 0), sens)
        for sx in (-1, 1):                                                                  # les voliges du dessous, qu'on voit d'en bas
            u, f = np.array((-sx, pente, 0)) / math.hypot(1, pente), Z * (1 if sens == 0 else -1)
            for i in range(9):
                a = np.array((sx * (demi + 0.40), ye + 0.055, 0)) + u * 0.485 * i
                q = np.array([a, a + u * 0.475, a + u * 0.475 + f * 0.64, a + f * 0.64])
                o.add('chene', np.vstack([q, q]), ((0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)), np.tile(((0, 0), (0, 0.4), (0.5, 0.4), (0.5, 0)), (2, 1)) + rng.random(2), tints(rng, gris * 0.80, 0.07), np.broadcast_to(unit(f * 0.85 + UP * 0.30), (8, 3)))
    # l'écu au corbeau, sur le poinçon
    q = Bag()
    tournage(q, 'blanc', [(0.0, 0.0), (0.45, 0.0), (0.45, 0.03), (0.40, 0.045), (0.0, 0.075)][::-1], cotes=26, tint=(0.40, 0.50, 0.60))
    anneau(q, 'forge', (0, 0.030, 0), UP, 0.45, 0.024, FER, 26, 6)
    o.merge(q, (0, yb + 0.92, prof + 0.10), matrix=vers(Z))
    signe(o, 1, 'corbeau', (0, yb + 0.92, prof + 0.182), Z, 0.66, tint=(0.95, 0.93, 0.86))
    # la grosse lanterne, au bout de sa chaîne
    k = 3.0
    chaine(o, (0, yb - 0.10, 0), (0, yb - 0.34, 0), 0.0, 0.085, 0.010)
    o.merge(lanterne(1, k, rng), (0, yb - 0.32, 0))
    o.lights.append([0, yb - 0.95, 0, 'ff9a44', 10.0, 2.2])
    return o


def pont_aux_dragons(e, demi=DEMI):
    rng, e.pose = e.rng, False                                                                  # il enjambe l'eau : pas d'ombre peinte au sol
    s, c, g, p, r, h = (e.partie(k) for k in ('piles', 'tablier', 'garde_corps', 'portails', 'berges', 'plantes'))
    CH, GRIS = np.asarray(FUME) * 1.45, np.array((0.78, 0.83, 0.91))
    ECO = ECORCE * (0.92, 0.92, 0.94)
    xp = PILE * demi
    poteaux = np.concatenate([np.linspace(-demi + 0.55, -xp, 3), np.linspace(-xp, xp, max(3, int(round(2 * xp / 2.4)) + 1))[1:-1], np.linspace(xp, demi - 0.55, 3)])
    # --- les piles : quatre pieux, un chapeau, et en amont le brise-glace
    for sx in (-1, 1):
        x = sx * xp
        for z, pied in ((-2.98, -3.42), (-1.05, -1.20), (1.05, 1.20), (2.98, 3.42)):
            grume(s, (x + rng.normal(0, 0.03), -2.25, pied), (x, -0.40, z), 0.185, rng, 'ecorce', ECO, cotes=10, noeuds=1, mousse=0.0)
        for dx in (-0.19, 0.19):
            poutre(s, 'chene', (x + dx * 1.35, -0.545, -3.52), (x + dx * 1.35, -0.545, 3.52), 0.15, 0.25, UP, tints(rng, GRIS, 0.05), 0.028, rng, bouts=1)
        for z in (-2.98, -1.05, 1.05, 2.98):
            for dx in (-1, 1):
                rivet(s, (x + dx * 0.333, -0.545, z), X * dx, 0.034, 'forge', FER_CLAIR)
        # le brise-glace : deux flancs de rondins qui montent vers le pont, un dos ferré
        dos = np.array([(x, -1.95, -6.35), (x, -0.40, -3.72)])
        for q in (0.0, 0.33, 0.66):
            for dx in (-1, 1):
                d = np.array((dx * (0.20 + 0.30 * q), -0.30 * q - 0.04, 0.22 * q))
                grume(s, dos[0] + d, dos[1] + d, 0.125, rng, 'ecorce', ECO, cotes=8, noeuds=0)
        grume(s, dos[0] + UP * 0.05, dos[1] + UP * 0.05, 0.150, rng, 'ecorce', ECO, cotes=10, noeuds=0)
        d = unit(dos[1] - dos[0])
        w = np.cross(X, d)
        for t in (0.42, 0.62, 0.82):
            a = np.linspace(-1.15, 1.15, 7)
            m = dos[0] + (dos[1] - dos[0]) * t + UP * 0.05
            nn = np.sin(a)[:, None] * X - np.cos(a)[:, None] * w * (1 if w[1] < 0 else -1)
            bande(s, 'forge', m + nn * 0.152, nn, 0.075, 0.010, FER)
        for z, y1 in ((-3.40, -0.35),):
            grume(s, (x, -2.0, z), (x, y1, z), 0.14, rng, 'ecorce', ECO, cotes=9, noeuds=0)
    # --- les longerons, les traverses, les contrefiches
    for z in (-2.45, -1.25, 0.0, 1.25, 2.45):
        for a, q in ((-demi - 0.25, -xp + 0.38), (-xp - 0.38, xp + 0.38), (xp - 0.38, demi + 0.25)):
            dz = 0.10 if abs(a + q) < 0.1 else -0.10
            grume(s, (a, -0.245, z + dz), (q, -0.245, z + dz), 0.150, rng, 'ecorce', ECO, cotes=9, noeuds=0, courbe=0.03)
    for x in poteaux:
        pile = min(abs(x - xp), abs(x + xp)) < 0.01
        if not pile:
            grume(s, (x, -0.49, -3.66), (x, -0.49, 3.66), 0.098, rng, 'ecorce', ECO, cotes=8, noeuds=0)
        for sz in (-1, 1):
            z = sz * GARDE
            haut = 2.30 if pile else 1.20
            t = tints(rng, CH if pile else GRIS, 0.07)
            poutre(g, 'chene', (x, -0.58, z + sz * 0.02), (x, haut, z + sz * 0.02), 0.21 if pile else 0.165, 0.21 if pile else 0.165, X, t, 0.028, rng, bouts=1)
            poutre(g, 'chene', (x, -0.44, sz * 3.53), (x, 0.70, sz * 3.00), 0.095, 0.105, X, tints(rng, GRIS, 0.08), 0.016, rng, caps=False)
            if pile:                                                                        # le poteau à lanterne et son corbeau
                frise(g, 1, 'runes', (x, 1.28, z + sz * 0.127), (x, 2.10, z + sz * 0.127), Z * sz, 0.13, GRAVE[1], retrait=0.002)
                frise(g, 1, 'runes', (x, 1.28, z - sz * 0.087), (x, 2.10, z - sz * 0.087), Z * -sz, 0.13, GRAVE[1], retrait=0.002)
                q = np.array(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1))) * 0.108
                for y in (1.22, 2.18):
                    bande(g, 'forge', [np.array((x, y, z + sz * 0.02)) + X * i + Z * j for i, j in q], [unit(X * i + Z * j) for i, j in q], 0.050, 0.007, FER)
                sculpture(g, 'corbeau', 'ardoise', (x, 2.30, z + sz * 0.02), unit((0.35 * np.sign(x), 0, sz)), UP, 0.0, (0.42, 0.43, 0.48), 2600, taille=3.1, creux=0.30)
                m = np.array((x, 0, z + sz * 0.12))
                k = Ch.spline(np.array([m + UP * 1.62, m + UP * 1.86 + Z * sz * 0.20, m + UP * 2.02 + Z * sz * 0.46, m + UP * 1.98 + Z * sz * 0.62, m + UP * 1.88 + Z * sz * 0.60]), 13)
                tube(g, 'forge', k, (0.019, 0.015, 0.010), 6, tint=FER)
                g.merge(lanterne(1, 2.1, rng), k[-1] + UP * 0.02)
                g.lights.append([*(k[-1] - UP * 0.42), 'ff9a44', 7.0, 1.6])
            else:
                tournage(g, 'chene', [(0.118, 0.0), (0.118, 0.035), (0.0, 0.15)], (x, haut, z + sz * 0.02), UP, 4, t * 1.05, facettes=True)
    # --- le tablier : des planches de travers, deux chemins pour les roues, des chasse-roues
    plat_ = lambda x: 0.0 * np.asarray(x, float)
    tons = [GRIS, GRIS * (0.92, 0.92, 0.94), GRIS * (1.06, 1.03, 0.98), GRIS * (0.84, 0.84, 0.86), GRIS * (1.0, 0.95, 0.88)]
    tablier(c, rng, demi, plat_, (0.27, 0.40), 0.085, lambda q: ('chene', tints(q, tons[int(q.integers(5))], 0.05)))
    for z in (-0.86, 0.86):
        x = -demi + rng.uniform(0, 0.3)
        while x < demi - 0.4:
            l = min(rng.uniform(2.6, 4.2), demi - 0.05 - x)
            for dz in (-0.125, 0.125):
                planche(c, 'chene', (x, 0.040, z + dz + rng.normal(0, 0.008)), (x + l - 0.02, 0.040, z + dz + rng.normal(0, 0.008)), 0.235, 0.040, UP, tints(rng, GRIS * (1.10, 1.06, 1.0), 0.06), 0.010, rng, n=2, use=0.8)
                for q in (x + 0.10, x + l - 0.12):
                    rivet(c, (q, 0.040, z + dz), UP, 0.014, 'forge', FER_CLAIR, cotes=5)
            x += l
    for sz in (-1, 1):
        q = np.array([-demi + 0.95, -xp, xp, demi - 0.95])
        for a, k in zip(q[:-1], q[1:]):
            grume(c, (a + 0.04, 0.090, sz * 2.62), (k - 0.04, 0.090, sz * 2.62), 0.088, rng, 'ecorce', ECO, cotes=8, noeuds=0)
    # --- le garde-corps : la main courante, sa planche sculptée, des perches croisées
    q = np.concatenate([[-demi + 0.42], poteaux[1:-1], [demi - 0.42]])
    for sz in (-1, 1):
        z = sz * GARDE
        P = np.stack([q, 1.115 + rng.normal(0, 0.006, len(q)), np.full(len(q), z)], 1)
        fin = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
        for a, k in fin:
            tube(g, 'chene', [a, (a + k) / 2 - UP * 0.012, k], (0.080, 0.075, 0.079), 9, tint=tints(rng, GRIS * 1.03, 0.06), rng=rng, bump=0.05, seed=int(rng.integers(99)))
            l0, l1 = a * (1, 0, 0) + Z * z, k * (1, 0, 0) + Z * z
            for s2 in (1, -1):
                f = Z * sz * s2
                planche(g, 'chene', l0 + UP * 0.925 + f * 0.022, l1 + UP * 0.925 + f * 0.022, 0.165, 0.022, f, tints(rng, CH * 1.08, 0.05), 0.006, rng, n=2)
                u0, u1 = (l0, l1) if f[2] > 0 else (l1, l0)
                w = unit(u1 - u0) * 0.12
                frise(g, 1, 'tresse', u0 + w + UP * 0.925 + f * 0.023, u1 - w + UP * 0.925 + f * 0.023, f, 0.128, GRAVE[1], retrait=0.002)
            for s2 in (1, -1):
                y0, y1 = (0.20, 0.80) if s2 > 0 else (0.80, 0.20)
                m = (l1 - l0) * 0.055
                tube(g, 'ecorce', [l0 + m + UP * y0 + Z * s2 * 0.030, l1 - m + UP * y1 + Z * s2 * 0.030], (0.036, 0.030), 7, tint=tints(rng, ECORCE * 1.02, 0.08), rng=rng)
            ligature(g, (l0 + l1) / 2 + UP * 0.50, unit((1, 0.9, 0)), 0.060, 0.07, 0.011, 0.92)
    # --- les deux portails
    for sx in (-1, 1):
        p.merge(portail_aux_dragons(rng, CH, GRIS), (sx * demi, 0, 0), 90 * sx)
        rampe(r, rng, demi, sx)
        for sz in (-1, 1):
            grume(r, (sx * (demi + 0.75), -0.05, sz * 2.98), (sx * (demi + 3.30), -0.16, sz * 3.04), 0.115, rng, 'ecorce', ECO, cotes=9, noeuds=1, mousse=0.6)
        for y, z0 in ((-0.52, 3.25), (-0.76, 3.45)):
            grume(r, (sx * (demi - 0.30), y, -z0), (sx * (demi - 0.30), y, z0), 0.135, rng, 'ecorce', ECO, cotes=9, noeuds=0, mousse=0.4)
    berges(r, rng, demi, (0.60, 0.62, 0.67))
    roseliere(h, rng, ((1, 6.7, 6.3, 16, 0.55), (-1, 6.8, 5.3, 13, 0.50), (1, 6.7, -5.6, 14, 0.6), (-1, 6.8, -6.3, 15, 0.6)), demi)
    touffes(h, rng, [(sx * (demi + 0.9 + 0.9 * i), sz * (3.32 + 0.08 * i), 5) for sx in (-1, 1) for sz in (-1, 1) for i in range(3)])


# --- 2. Le vieux pont de pierre ------------------------------------------------------------------------------------------------------

def avant_bec(b, x, cote, y1, y2, avance, rng, ton, demi_large=0.62, bas=-2.10, nu=3.0):
    """L'avant-bec d'une pile : deux faces qui fendent l'eau, et leur chaperon de pierre."""
    p = lambda dx, y, dz: np.array((x + cote * dx, y, cote * (nu + dz)))
    for (a, da), (z, dz) in (((-demi_large, 0.0), (0.0, avance)), ((0.0, avance), (demi_large, 0.0))):
        parement(b, [p(a, bas, da), p(z, bas, dz), p(z, y1, dz), p(a, y1, da)], rng, ton, rang=0.30, long=(0.38, 0.72))
    e = 0.07                                                                                # le chaperon déborde un peu
    w0, t, w1, q = p(-demi_large - e, y1, 0), p(0, y1, avance + 1.6 * e), p(demi_large + e, y1, 0), p(0, y2, 0.02)
    for a, z in ((w0, t), (t, w1)):
        parement(b, [a - UP * 0.09, z - UP * 0.09, z, a], rng, ton, rang=0.09, long=(0.45, 0.80))
        parement(b, [a, z, q], rng, ton, rang=0.24, long=(0.42, 0.75))
    b.add('taille', np.array((w0, t, w1)) - UP * 0.09, ((0, 2, 1),), np.zeros((3, 2)), (0.40, 0.40, 0.38))


def lanternon(b, v, centre, sol_, rng, ton, tuile, bois, cap=20):
    """Une petite tourelle à jour, posée sur un avant-bec : son balcon rond, six colonnettes, un toit pointu de tuiles, une lanterne qu'on voit de loin."""
    x, z = centre
    tc = ton((x, 1.0, z), rng)
    culot(b, centre, 0.82, sol_ - 0.62, sol_, rng, 'taille', tc, 3, 0.40, 26)
    m = MurRond(centre, 0.80, 1.08, base=sol_)
    assises(b, m.at, [(0, 0), (m.long, 0), (m.long, 1.08), (0, 1.08)], rng, lambda p, r: ton((x, sol_ + p[1], z), r), 0.27, (0.26, 0.42), chanfrein=0.012)
    a = np.linspace(0, 2 * np.pi, 27)
    dedans_ = lambda r, y: np.stack([x + np.sin(a) * r, np.full(27, y), z + np.cos(a) * r], 1)
    for r, k in ((0.785, 1), (0.62, -1)):                                                   # le mortier dehors, le parement dedans
        P = np.stack([dedans_(r, sol_), dedans_(r, sol_ + 1.08)], 1)
        nappe(b, 'taille', P, np.stack([np.stack([a * r, 0 * a], 1), np.stack([a * r, 0 * a - 1.08], 1)], 1) / np.asarray(TILE['taille']), np.asarray(tc) * (0.55 if k > 0 else 0.80), np.stack([np.sin(a), 0 * a, np.cos(a)], 1)[:, None] * k)
    b.add('taille', np.vstack([[(x, sol_ + 0.02, z)], dedans_(0.63, sol_ + 0.02)]), [(0, i, i + 1) for i in range(1, 27)], np.zeros((28, 2)) + 0.3, np.asarray(tc) * 0.7)
    h = sol_ + 1.08
    tournage(b, 'taille', [(0.60, h), (0.84, h + 0.001), (0.88, h + 0.04), (0.88, h + 0.09), (0.84, h + 0.125), (0.62, h + 0.125), (0.58, h + 0.09), (0.58, h + 0.012)], (x, 0, z), UP, 26, np.asarray(tc) * 1.06)
    for k in range(6):
        t = math.radians(60 * k + 30 + cap)
        colonne(b, (x + 0.70 * math.sin(t), h + 0.125, z + 0.70 * math.cos(t)), 1.32, 0.070, rng, 'taille', np.asarray(tc) * 1.04, 10)
    h += 0.125 + 1.32
    tournage(b, 'taille', [(0.56, h), (0.83, h + 0.001), (0.83, h + 0.13), (0.90, h + 0.18), (0.94, h + 0.19), (0.94, h + 0.25), (0.56, h + 0.25), (0.56, h + 0.01)], (x, 0, z), UP, 26, np.asarray(tc) * 1.02)
    toit_rond(v, centre, [(1.12, h + 0.17), (0.94, h + 0.40), (0.60, h + 1.05), (0.28, h + 1.72), (0.04, h + 2.32)], rng, 'tuile', tuile, 0.165, 0.150, 0.015, forme='ecaille', mousse=0.16, spread=0.12, dessous=('chene', bois))
    epi(v, (x, h + 2.30, z), 0.46, rng, 'or', 0.9)
    girouette(v, (x, h + 2.56, z), rng, 'fanion', 0.85, cap, 0.85)
    v.merge(lanterne(2, 2.9, rng), (x, h + 0.10, z))
    v.lights.append([x, h - 0.55, z, 'ff9a44', 11.0, 2.4])


def vieux_pont(e, demi=DEMI):
    rng, e.pose = e.rng, False
    m, d, g, v, r, h = (e.partie(k) for k in ('arches', 'pave', 'parapets', 'toits', 'berges', 'plantes'))
    bosse, xp, ep = 0.083 * demi, PILE * demi, 0.60
    dos = lambda x: bosse * (1 - np.minimum(np.abs(np.asarray(x, float)) / demi, 1.0) ** 2)
    PI, CLE, TUI, BR = np.array((0.84, 0.81, 0.75)), np.array((0.93, 0.90, 0.83)), np.array((0.60, 0.41, 0.35)), np.array((0.60, 0.53, 0.50))
    TONS = [PI, PI * 1.05, PI * (0.88, 0.89, 0.92), PI * (1.0, 0.95, 0.88), PI * 0.92]

    def ton(p, q, base=None):
        c = tints(q, TONS[int(q.integers(5))] if base is None else base, 0.05, 0.010)
        k = float(np.clip((EAU + 0.34 - p[1]) / 0.40 + q.normal(0, 0.10), 0, 1))             # au ras de l'eau, la pierre est mouillée et verdie
        return c * (1 - k) + c * np.array((0.74, 0.82, 0.62)) * k
    arches = [Arche(0.0, 2 * (xp - ep), 0.10 * bosse / 0.747, 1.10, 0.42)] + [Arche(sx * (xp + ep + 0.967 * demi) / 2, 0.967 * demi - xp - ep, -0.22, 0.80, 0.33) for sx in (-1, 1)]

    def percer(p):
        for a in arches:
            p = a.percer(p)
            if p is None:
                return None
        return p
    # --- les tympans : la pierre, le mortier derrière, les arcs
    x = np.linspace(-demi, demi, 61)
    contour = np.vstack([[(-demi, -1.95), (demi, -1.95)], np.stack([x, dos(x) - 0.14], 1)[::-1]])
    bords = np.sort(np.concatenate([x] + [a.x + np.array((-1.001, -0.999, 0.999, 1.001)) * a.demi for a in arches]))
    bas = np.full(len(bords), -1.95)
    for a in arches:
        y = a.dessous(bords)
        bas = np.where(np.isnan(y), bas, y)
    for c in (-1, 1):
        at = lambda s, y, n=0.0, c=c: np.stack([c * np.asarray(s, float), np.broadcast_to(y, np.shape(s)) + 0.0, c * (3.0 + np.broadcast_to(n, np.shape(s)))], -1)
        P = np.stack([np.stack([bords, bas, np.full(len(bords), c * 2.985)], 1), np.stack([bords, dos(bords) - 0.12, np.full(len(bords), c * 2.985)], 1)], 1)
        nappe(m, 'crepi', P, P[..., :2] / np.asarray(TILE['crepi']), (0.46, 0.45, 0.42), np.broadcast_to(Z * c, P.shape))
        assises(m, at, contour, rng, ton, 0.29, (0.42, 0.86), percer=percer, sors=(0.004, 0.022))
        arches[0].voussoirs(m, at, 23, rng, (CLE, PI * 0.94), 0.045, cle=CLE * 1.04)
        for a in arches[1:]:
            a.voussoirs(m, at, 11, rng, (CLE * 0.97, PI * 0.94), 0.038)
        courbe_de_pierre(m, -demi, demi, lambda q: dos(q) - 0.16, c * 2.99, [(0, 0), (0, 0.16), (0.14, 0.16), (0.14, 0.085), (0.05, 0.0)], rng, CLE * 0.97, c)
    for a in arches:
        a.voute(m, rng, lambda y, q: np.clip(ton((0, y - 0.10, 0), q) * 1.12, 0, 1), 3.0, 0.40)
    for sx in (-1, 1):
        for x_, s_ in ((xp - ep, -1), (xp + ep, 1)):                                        # les flancs des piles, sous l'eau
            q = [(sx * x_, -2.1, -3.0), (sx * x_, -2.1, 3.0), (sx * x_, -0.98, 3.0), (sx * x_, -0.98, -3.0)]
            quad(m, 'taille', *(q if sx * s_ < 0 else q[1::-1] + q[:1:-1]), (0.42, 0.48, 0.38))
        for c in (-1, 1):
            tour = sx == c
            avant_bec(m, sx * xp, c, -0.02 if tour else 0.02, 0.52 if tour else 0.62, 1.42 if tour else 1.10, rng, lambda p, q: np.clip(ton(p, q) * 1.22, 0, 1), 0.62)
            if tour:
                lanternon(m, v, (sx * xp, c * 3.66), 0.60 * bosse / 0.747, rng, ton, TUI, BR, 20 if sx > 0 else 200)
            else:
                plantes(h, rng, [(sx * xp + rng.normal(0, 0.18), 0.36, c * (3.18 + abs(rng.normal(0, 0.10)))) for _ in range(5)], 0, (0.18, 0.34), (0.90, 1.0, 0.78), 2, 0.9)
    # --- la chaussée : des pavés de travers, usés sous les roues
    at = lambda s, y, n=0.0: np.stack([np.asarray(y, float) + 0 * np.asarray(s, float), dos(y) + n, np.asarray(s, float)], -1)
    q = np.linspace(-demi, demi, 25)
    P = np.stack([np.stack([q, dos(q) - 0.012, np.full(25, z)], 1) for z in (-2.8, 2.8)], 1)
    nappe(d, 'terre', P, P[..., (0, 2)] / np.asarray(TILE['terre']), (0.60, 0.62, 0.60), np.broadcast_to(UP, P.shape))
    PV = np.array((0.78, 0.77, 0.75))

    def pave_(p, q):
        usure = math.exp(-((abs(p[0]) - 0.85) / 0.30) ** 2)
        c = tints(q, PV * (1 + 0.16 * usure), 0.10, 0.012)
        k = float(np.clip((abs(p[0]) - 2.05) / 0.6 + q.normal(0, 0.25), 0, 0.7))                 # la mousse gagne les bords
        return np.clip(c * (1 - k) + c * np.array((0.66, 0.76, 0.52)) * k, 0, 1)
    assises(d, at, [(-2.74, -demi), (2.74, -demi), (2.74, demi), (-2.74, demi)], rng, pave_, 0.29, (0.24, 0.46), 'roc', (0.004, 0.020), 0.030, 0.018)
    # --- les parapets : trois assises, des pilastres, un couronnement arrondi
    pil = np.concatenate([np.linspace(-xp, xp, 5), [-(xp + demi) / 2, (xp + demi) / 2]])
    for c in (-1, 1):
        for z0, vers_ in ((2.985, 1), (2.765, -1)):
            at = lambda s, y, n=0.0, w=c * vers_, z0=z0, c=c: np.stack([w * np.asarray(s, float), dos(s) + y, c * z0 + w * np.broadcast_to(n, np.shape(s))], -1)
            q = np.linspace(-demi, demi, 25)
            nappe(g, 'crepi', np.stack([at(q, np.full(25, y), -0.015) for y in (0.0, 1.0)], 1), np.stack([np.stack([q, 0 * q + y], 1) for y in (0, 1)], 1), (0.46, 0.45, 0.42), np.broadcast_to(Z * c * vers_, (25, 2, 3)))
            assises(g, at, [(-demi, 0.0), (demi, 0.0), (demi, 1.0), (-demi, 1.0)], rng, lambda p, r_: ton((0, 0.8, 0), r_), 0.333, (0.42, 0.80))
        courbe_de_pierre(g, -demi, demi, lambda q: dos(q) + 1.0, c * 2.875, [(-0.165, 0), (-0.165, 0.07), (-0.10, 0.145), (0.10, 0.145), (0.165, 0.07), (0.165, 0)], rng, CLE * 0.98, c, 0.86)
        for x_ in pil:
            block(g, 'taille', (x_, float(dos(x_)) + 0.49, c * 2.875), (0.36, 1.06, 0.31), tints(rng, CLE * 0.95, 0.05), None, 0.022, 0.004, rng, 0.2)
        for sx in (-1, 1):                                                                  # les piliers des bouts
            x_, z_ = sx * (demi + 0.05), c * 2.92
            pile_(g, (x_, z_), 0.56, 0.56, -0.70, 1.42, rng, 'taille', PI * 0.98, 0.35, (0.26, 0.40))
            block(g, 'taille', (x_, 1.48, z_), (0.72, 0.13, 0.72), tints(rng, CLE, 0.04), None, 0.045, 0.004, rng, 0.2)
            if sx == c:
                tournage(g, 'taille', [(0.20, 1.54), (0.15, 1.60), (0.12, 1.65), (0.20, 1.72), (0.25, 1.86), (0.20, 2.00), (0.10, 2.08), (0.0, 2.10)], (x_, 0, z_), UP, 16, tints(rng, CLE, 0.04))
            else:
                g.merge(lanterne(2, 2.3, rng), (x_, 1.54 + 0.292 * 2.3, z_))
        ecu(g, (0, bosse + 0.50, c * 3.02), Z * c, 0.62, 0.82, 2, 'tour', (0.56, 0.13, 0.115), (0.93, 0.84, 0.64), ('laiton', (0.70, 0.66, 0.60)))
    # --- les culées, les chemins, le lierre
    for sx in (-1, 1):
        rampe(r, rng, demi + 0.10, sx, 'terre', (0.84, 0.86, 0.86))
        dalles(r, [(sx * (demi + 0.36 + 0.5 * i), z, 0.52, 0.62) for i in range(2) for z in np.arange(-2.2, 2.3, 0.72)], rng, (0.76, 0.76, 0.75), haut=0.045)
    berges(r, rng, demi, (0.72, 0.71, 0.70), mousse=0.8, tapis_=(0.66, 0.75, 0.50))
    F = Mur((-demi, -0.55, 3.0), (demi, -0.55, 3.0), 2.0)
    grimpante(h, F, 0.75, 0.0, 1.85, rng, 1.3, 0.03, pieds=78, long=(0.26, 0.42))
    grimpante(h, F, 2 * demi - 1.25, 0.1, 1.55, rng, 1.0, 0.03, pieds=46, long=(0.24, 0.38))
    G = Mur((demi, -0.55, -3.0), (-demi, -0.55, -3.0), 2.0)
    grimpante(h, G, 1.0, 0.0, 1.75, rng, 1.2, 0.03, pieds=60, long=(0.24, 0.40))
    roseliere(h, rng, ((1, 6.7, 6.1, 14, 0.55), (-1, 6.8, 5.5, 13, 0.50), (1, 6.7, -5.6, 14, 0.6), (-1, 6.8, -6.3, 15, 0.6)), demi)
    touffes(h, rng, [(sx * (demi + 0.5 + 0.8 * i), sz * (3.35 + 0.08 * i), 6) for sx in (-1, 1) for sz in (-1, 1) for i in range(3)])


# --- 3. Le pont aux mâchoires ------------------------------------------------------------------------------------------------------------

def arche_de_machoires(b, x, rng, cote, os_=IVOIRE * np.array((0.92, 0.92, 0.90))):
    """Les deux mâchoires d'une baleine, dressées en ogive : leurs pieds dans les pierres, leurs pointes liées ; elles penchent vers la berge."""
    ligne = lambda sz: Ch.spline(np.array([(x + cote * dx, y, sz * z) for z, y, dx in ((3.30, -0.70, 0.0), (3.52, 0.50, 0.02), (3.60, 1.70, 0.06), (3.36, 3.05, 0.14), (2.62, 4.30, 0.24), (1.46, 5.14, 0.32), (0.10, 5.52, 0.38))]), 30)
    for sz in (-1, 1):
        p = ligne(sz)
        os_courbe(b, p, (0.200, 0.215, 0.210, 0.195, 0.165, 0.130, 0.085), rng, 0.66, 13, 0, X, os_)
        d = unit(np.gradient(p, axis=0))
        for i, l in ((9, 0.16), (17, 0.13), (23, 0.10)):
            ligature(b, p[i], d[i], 0.205 if i < 12 else (0.180 if i < 20 else 0.140), l, 0.020, 0.88)
        for i in np.linspace(12, 26, 9).astype(int):                                         # les trous des nerfs, le long de la gencive
            q = p[i] + np.cross(d[i], X) * (0.17 if i < 20 else 0.12) * (1 if np.dot(np.cross(d[i], X), (0, -1, 0)) > 0 else -1)
            boule(b, 'crepi', q, 0.024, (0.42, 0.40, 0.37), 6, 4, 0.5, np.cross(d[i], X))
    h = ligne(1)[-1] * (1, 1, 0)
    ligature(b, h - UP * 0.02, Z, 0.125, 0.40, 0.026, 0.90)
    sculpture(b, 'queue', 'os', h + UP * 0.06, X * cote, UP, 0.0, os_ * 1.03, 3000, taille=7.6, creux=0.62)
    return h, ligne


def duc_d_albe(b, x, z, haut, rng, tint, cote):
    """Trois troncs rejetés par la mer, plantés ensemble dans le lit et liés de cordages."""
    a = [(x + 0.17 * math.sin(t), z + 0.17 * math.cos(t), t) for t in (0.4, 2.5, 4.6)]
    for k, (u, w, t) in enumerate(a):
        bois_flotte(b, (u + 0.16 * math.sin(t), -2.25, w + 0.16 * math.cos(t) + 0.20 * cote), (u, haut - 0.26 * k, w), 0.155 - 0.012 * k, rng, tint, 0.022, 1, pointe=0.80, cotes=10)
    for y, l in ((-0.42, 0.14), (0.62, 0.16), (haut - 0.66, 0.18)):
        ligature(b, (x, y, z), UP, 0.325, l, 0.022, 0.86)


def pont_aux_machoires(e, demi=DEMI):
    rng, e.pose = e.rng, False
    m, c, f, t, r, h = (e.partie(k) for k in ('machoires', 'cordages', 'filets', 'tablier', 'berges', 'plantes'))
    creux, xp, xj = 0.030 * demi, PILE * demi, demi - 0.05
    y_ = lambda x: -creux * (1 - np.minimum(np.abs(np.asarray(x, float)) / demi, 1.0) ** 2)
    FL = np.array((0.88, 0.92, 0.92))
    TEAL, ROUGE_, BLANC_, VERT_, BLEU_ = (0.56, 0.71, 0.72), (0.76, 0.50, 0.43), (0.96, 0.96, 0.92), (0.62, 0.74, 0.63), (0.52, 0.66, 0.73)
    # --- le grand câble : de l'ancre à la mâchoire, puis en courbe jusqu'au milieu du pont
    cable = lambda x: np.stack([np.asarray(x, float), float(y_(0)) + 1.12 + (3.30 + creux - 1.12) * (np.abs(x) / xj) ** 2, 2.97 + 0.34 * (np.abs(x) / xj) ** 2], -1)
    for sx in (-1, 1):
        haut, _ = arche_de_machoires(m, sx * demi, rng, sx)
        cord(c, [haut - UP * 0.10, haut - UP * 1.25], 0.018, 5, 0.90)
        c.merge(lanterne(3, 3.4, rng), haut - UP * 1.22)
        c.lights.append([*(haut - UP * 1.8), '9ce8cc', 10.0, 1.8])
        for sz in (-1, 1):
            for q in ((0.46, 0.10, 0.66), (-0.42, 0.42, 0.56), (0.16, -0.48, 0.60), (-0.52, -0.16, 0.44), (0.62, -0.42, 0.36)):
                pierre(r, rng, (sx * (demi + q[0]), float(sol(demi + q[0], demi)) - 0.04, sz * (3.42 + q[1])), (q[2] * 1.2, q[2] * 0.95, q[2]), 'roc', tints(rng, (0.76, 0.79, 0.80), 0.07), 12, 2)
            # le hauban de terre et sa vieille ancre, une patte dans le sable, l'autre en l'air
            v = unit(np.array((-sx, 0.10, -0.14 * sz)))
            u = unit(UP - v * v[1])
            o = Bag()
            ancre_marine(o, (0, 0, 0), rng, 1.75, 0, 0, (0.62, 0.56, 0.53))
            A = np.array((sx * (demi + 4.05), -0.02, sz * 4.35))
            r.merge(o, A, matrix=np.stack([u, v, np.cross(u, v)], 1))
            A, H = A + v * 1.92, np.array((sx * (demi + 0.12), 3.30, sz * 3.36))
            cord(c, [H, (H + A) / 2 - UP * 0.10, A], 0.050, 7, 0.84)
            vertebre(r, (sx * (demi + 0.95), float(sol(demi + 0.95, demi)) + 0.17, sz * 3.72), unit((0.4 * sz, 0.15, 1.0)), 1.1, rng, IVOIRE * np.array((0.94, 0.94, 0.92)), 0.6, 0)
    X_ = np.linspace(-xj, xj, 45)
    for sz in (-1, 1):
        cord(c, cable(X_) * (1, 1, sz), 0.056, 7, 0.86)
        # la main courante, le bord du tablier, le filet
        main = lambda x: np.stack([np.asarray(x, float), np.minimum(y_(x) + 1.09, cable(x)[..., 1] - 0.03), 2.94 + 0.10 * (np.abs(x) / xj) ** 8 * 3], -1) * (1, 1, sz)
        cord(c, main(X_), 0.032, 6, 0.93)
        bord = lambda x: np.stack([np.asarray(x, float), y_(x) - 0.075, np.full(np.shape(x), 2.93 * sz)], -1)
        cord(c, bord(X_), 0.040, 6, 0.84)
        lacage(c, bord(np.linspace(-demi + 0.1, demi - 0.1, 30)), (0.19, 0.105), rng, int(demi / 0.17), 0.0115, 0.94, 7)
        for x in le_long(demi, 0.90, 0.55):
            a, z = cable(x) * (1, 1, sz), bord(x)
            cord(c, [a, z], 0.0135, 5, 0.92)
            boule(c, 'corde', a - UP * 0.01, 0.050, 0.86, 7, 4)
            boule(c, 'corde', main(x), 0.040, 0.90, 7, 4)
        U, V_ = np.meshgrid(np.linspace(-xj + 0.12, xj - 0.12, 49)[::sz], np.linspace(0, 1, 6), indexing='ij')
        a, z = main(U), bord(U) + UP * 0.10
        P = a + (z - a) * V_[..., None] + Z * sz * (0.05 * np.sin(np.pi * V_) * (1 + 0.6 * np.sin(5.1 * U)))[..., None]
        filet_jete(f, P, (0.46, 0.64, 0.64), 0.90, (), rng, (False,) * 4)
    # --- le tablier : des planches d'épaves, certaines encore peintes
    peint = (TEAL, ROUGE_, BLANC_, VERT_, BLEU_, TEAL, BLANC_)

    def planche_(q):
        k = q.random()
        if k < 0.56:
            return 'bois', tints(q, FL * q.uniform(0.80, 1.04), 0.05)
        if k < 0.66:
            return 'bois', tints(q, FL * (0.60, 0.58, 0.58), 0.06)
        return 'blanc', tints(q, np.asarray(peint[int(q.integers(7))]) * q.uniform(0.88, 1.06), 0.05)
    tablier(t, rng, demi, y_, (0.17, 0.31), 0.055, planche_, (3.00, 3.17), (0.012, 0.036), 0.014, 2, 0.55)
    for z in (-1.9, -0.65, 0.65, 1.9):
        cord(c, np.stack([X_, y_(X_) - 0.10, np.full(45, z)], 1), 0.045, 6, 0.80)
    for x in le_long(demi, 1.8, 0.9):
        bois_flotte(t, (x, float(y_(x)) - 0.185, -3.22), (x, float(y_(x)) - 0.185, 3.22), 0.062, rng, FL * 0.94, 0.010, 1)
    # --- les deux palées : des troncs rejetés par la mer, un couple de navire pour chapeau
    for sx in (-1, 1):
        x = sx * xp
        for sz in (-1, 1):
            duc_d_albe(t, x, sz * 3.36, 2.42, rng, np.clip(FL * 1.12, 0, 1), sz)
            bois_flotte(t, (x, -2.2, sz * 1.25), (x, float(y_(x)) - 0.42, sz * 1.10), 0.14, rng, FL * 0.92, 0.02, 0, pointe=0.9)
            for q in range(7):
                a = rng.uniform(-1.9, 1.9)
                n = np.array((math.sin(a), 0, math.cos(a) * sz))
                grappe_de_moules(r, np.array((x, -0.70 + rng.uniform(-0.12, 0.16), sz * 3.42)) + n * 0.33, n, rng, 6, 0.10)
            a = rng.uniform(-2.2, 2.2, 22)
            n = np.stack([np.sin(a), 0 * a, np.cos(a) * sz], 1)
            balanes(r, np.array((x, -0.55, sz * 3.40)) + n * 0.325 + UP * rng.normal(0, 0.13, 22)[:, None], n, rng, 0.050)
            # une potence en côte de baleine porte la lanterne au-dessus de l'eau
            k = Ch.spline(np.array([(x, 1.52, sz * 3.60), (x, 2.02, sz * 3.92), (x, 2.26, sz * 4.30), (x, 2.20, sz * 4.62)]), 12)
            os_courbe(m, k, (0.060, 0.052, 0.040, 0.022), rng, 0.7, 8, 0, X, IVOIRE * np.array((0.94, 0.94, 0.92)))
            ligature(m, k[1], UP, 0.080, 0.12, 0.014, 0.9)
            cord(c, [k[-2], k[-2] - UP * 0.16], 0.012, 5, 0.9)
            c.merge(lanterne(3, 2.5, rng), k[-2] - UP * 0.14)
        for dz in (-0.11, 0.11):
            poutre(t, 'bois', (x + dz * 1.6, float(y_(x)) - 0.36, -3.70), (x + dz * 1.6, float(y_(x)) - 0.36, 3.70), 0.15, 0.24, UP, tints(rng, FL * 0.80, 0.06), 0.03, rng, bouts=1)
    # --- ce que la mer a donné : boules de verre, fanions, une cloche
    for sz in (-1, 1):
        for x, k in ((-demi * 0.30, 3), (demi * 0.16, 2), (demi * 0.78, 3)):
            for i in range(k):
                a = np.array((x + 0.24 * (i - (k - 1) / 2), 0, 3.02 * sz))
                y = float(y_(x)) + 0.62 - 0.17 * (i % 2) - 0.05 * i
                cord(c, [np.array((a[0], float(y_(x)) + 1.08, 2.95 * sz)), a + UP * (y + 0.10) + Z * sz * 0.05], 0.009, 4, 0.9)
                flotteur(f, a + UP * y + Z * sz * 0.09, rng.uniform(0.085, 0.13), rng, ((0.52, 0.78, 0.74), (0.60, 0.80, 0.62), (0.80, 0.66, 0.44))[int(rng.integers(3))])
        for sx in (-1, 1):
            guirlande(f, (sx * (demi + 0.04), 3.62, sz * 3.30), (sx * xp, 2.36, sz * 3.36), rng, ((0.50, 0.68, 0.70), BLANC_, (0.76, 0.44, 0.35), (0.50, 0.60, 0.66)), 0.16, 0.30, (0.19, 0.28), 'pointe', 'toile', 0.92)
    k = np.array((demi + 0.02, 0, 3.52))
    p = Ch.spline(np.array([k + (0, 1.56, 0.06), k + (0, 2.10, 0.36), k + (0, 2.34, 0.72), k + (0, 2.30, 1.02)]), 12)
    os_courbe(m, p, (0.068, 0.058, 0.044, 0.024), rng, 0.7, 8, 0, X, IVOIRE * np.array((0.94, 0.94, 0.92)))
    q = Bag()
    cloche(q, 0.0, 0.40, 0.25, 'laiton', (0.66, 0.79, 0.72), (3, 'vagues', (0.60, 0.74, 0.70)), ('bois', FL * 0.8, 0.42))
    c.merge(q, p[8] - UP * 0.10, 90)
    cord(c, [p[8] - UP * 0.10 - UP * 0.52, p[8] - UP * 0.98 + Z * 0.02], 0.013, 5, 0.95)
    boule(c, 'corde', p[8] - UP * 1.0 + Z * 0.02, 0.036, 0.9, 7, 5, 1.5)
    # --- les bouts : du sable foulé, des bois flottés, des oyats
    for sx in (-1, 1):
        rampe(r, rng, demi, sx, 'neige', (0.68, 0.63, 0.55))
        for i, x in enumerate((0.16, 0.95, 1.80)):
            bois_flotte(r, (sx * (demi + x), 0.0 - 0.055 * x, -2.75 + 0.1 * i), (sx * (demi + x + rng.normal(0, 0.06)), 0.0 - 0.055 * x, 2.75 - 0.12 * i), 0.085, rng, FL, 0.012, 1)
    berges(r, rng, demi, (0.74, 0.77, 0.78), mousse=0.0, gros=((8.2, 4.35, 0.80), (8.3, -4.55, 0.95), (7.6, -5.4, 0.60), (7.3, 5.1, 0.55)))
    for sx in (-1, 1):
        plantes(h, rng, [(sx * (demi + rng.uniform(-1.2, 3.6)), -0.17, sz * rng.uniform(3.9, 6.8)) for sz in (-1, 1) for _ in range(16)], 6, (0.34, 0.66), (0.92, 0.94, 0.80), 3, 0.9)


CHOIX = {'numero': 119, 'element': 'Les ponts', 'boite': (25.0, 7.5, 9.0), 'choix': {
    1: {'titre': 'Le pont aux dragons', 'texte': "rondins et planches, portails à têtes de dragon, main courante sculptée, poteaux au corbeau, lanternes de fer, brise-glace", 'fait': pont_aux_dragons},
    2: {'titre': 'Le vieux pont de pierre', 'texte': "dos d'âne à trois arches, avant-becs, parapets, deux tourelles à lanterne aux toits de tuiles, écu à la tour, lierre", 'fait': vieux_pont},
    3: {'titre': 'Le pont aux mâchoires', 'texte': "suspendu à deux mâchoires de baleine, planches d'épaves repeintes, filets, boules de verre, cloche et ancres de navire", 'fait': pont_aux_machoires}}}


def rangs(passant, bosse=0.0, detail=None, **k):
    """passant : sa sorte et son apparence ; bosse : de combien le milieu du tablier monte ; detail : la petite vue du milieu ; k : ce qui change pour toutes les vues."""
    passage = k.pop('passage', {})
    vue_ = {'scene': 2, 'creux': [-12.4, 12.4, -200, 200], 'riviere': {'pont': 18.0, 'eau': -0.75}, 'glisse': [0, 0.15, 0], 'lentille': 26, **k}
    la = lambda x, z, cap: {'gens': [[passant[0], x, z, cap, 0, '', 0.15 + bosse * (1 - (x / 9) ** 2), {'breed': passant[1]}]]}
    return [(980, [{**vue_, **la(-1.5, 0.3, 82), 'look': [0.35, 2.45, 0], 'half': 5.85, 'cap': 25, 'plongee': 9, 'large': 1.0}]),
            (700, [{**vue_, **la(6.4, 0.5, 75), 'look': [9.0, 2.95, 0], 'half': 4.55, 'cap': 72, 'plongee': 4, 'large': 1.0, 'lentille': 36, **passage},
                   {**vue_, 'half': 2.05, 'cap': 30, 'plongee': 8, 'large': 1.0, 'lentille': 34, **detail},
                   {**vue_, **la(-1.5, 0.3, 82), 'look': [5.4, 2.1, 0], 'half': 4.7, 'cap': 47, 'plongee': 6, 'large': 1.12, 'nuit': True}])]


VUES = {'groupe_haut': 330, 'jeu': {'decor': 'pont', 'cap': 24, 'plongee': 14}, 'groupe': [('r0_0', 1.0)], 'rangs': rangs(('militia', 0), 0.0, {'look': [4.6, 0.75, 2.7], 'half': 2.05})}
CHOIX['choix'][2]['vues'] = {'rangs': rangs(('burgher', 2), 0.75, {'look': [4.6, 1.9, 3.2], 'half': 3.3, 'cap': 38}, passage={'look': [7.6, 2.55, 0.75], 'half': 4.5})}
CHOIX['choix'][3]['vues'] = {'rangs': rangs(('pauper', 0), -0.27, {'look': [5.4, 0.9, 3.0], 'half': 2.5, 'cap': 36}, scene=3, creux=[-13.4, 13.4, -200, 200])}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
