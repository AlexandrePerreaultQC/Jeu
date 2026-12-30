"""129. La barque du débarquement (view/boat_view.gd) : mêmes cotes, mêmes places que celle du jeu ; la voile est une pièce à part.
python e129_barque.py <dossier> [choix] [brouillon]"""
import sys

from coques import *  # noqa: F401,F403

C = BARQUE
SIEGES = ((0.28, 0.06, -1.95), (0.42, -0.05, -1.25), (-0.42, -0.05, -0.95), (0.40, -0.05, 0.25), (-0.38, -0.05, 1.05))      # où se tiennent les passagers (BoatView.SEATS)
SOL, SOL_AVANT, BANC, MAT = -0.06, 0.05, 0.37, -0.42                                          # le plancher, celui de la proue, les bancs, le pied du mât
BANCS = (-1.70, -0.10, 1.45)
COTES = (-2.52, -2.02, -1.38, -0.80, -0.30, 0.32, 0.88, 1.22, 1.86, 2.26)
BORDS = (0.0, 0.17, 0.31, 0.44, 0.56, 0.675, 0.785, 0.89, 1.0)                                 # huit virures
LAITON = (0.82, 0.70, 0.52)                                                                    # le moteur blanchit le laiton : peint plus chaud
QUILLE = -0.46                                                                                # le dessous de la quille
AV, AR = [(0.05, -3.15), (0.34, -3.235), (0.66, -3.265)], [(0.04, 2.625), (0.32, 2.725), (0.66, 2.765)]      # l'étrave et l'étambot, de la quille vers le haut


def toile_au_vent(u, v, plis=0.016, creux=0.62):
    """La voile de la barque du jeu : gonflée vers la proue."""
    x = (u - 0.5) * 2 * (1.50 - 0.10 * v)
    belly = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8 * np.sin(np.pi * (0.10 + 0.86 * np.clip(v, 0, 1))) * creux
    rides = plis * (np.sin(u * 2 * np.pi * 10.5) * (1 - np.clip(v, 0, 1)) ** 1.6 + 0.5 * np.sin(u * 17 + v * 9) * v)
    return np.stack([x, 4.00 - 2.55 * v + 0.10 * np.sin(np.pi * np.clip(u, 0, 1)) * v, -0.56 - belly + rides], -1)


# --- Ce que les trois ont en commun -------------------------------------------------------------------------------------------------------------

def dedans(b, rng, bois, sol, banc, cote, calfat=(0.10, 0.09, 0.08), clous=None, cotes=True, epontille=None, large=0.142, courbes=True, etage=None):
    """Le plancher, la plate-forme de la proue, les bancs et leurs courbes, aux hauteurs du jeu. etage : la teinte des planches debout sous le banc de poupe."""
    fond = lambda y: (lambda z: float(C.large(z, y)) - 0.018)
    plancher(b, bois, fond(SOL), -1.86, 2.04, SOL, large, sol, rng, 0.020, 0.005, 12, clous=clous and (*clous, (-1.38, -0.30, 0.88, 1.86)), calfat=calfat)
    plancher(b, bois, fond(SOL_AVANT), -2.78, -1.86, SOL_AVANT, large * 0.92, sol, rng, 0.024, 0.005, 6, clous=clous and (*clous, (-2.02, -2.52)), calfat=calfat)
    w = fond(0.0)(-1.86)
    planche(b, bois, (w, -0.008, -1.858), (-w, -0.008, -1.858), 0.108, 0.022, Z, np.asarray(teinte(sol)) * 0.72, 0.004, rng)
    plancher(b, bois, fond(BANC), 2.00, 2.50, BANC, large, banc, rng, 0.030, 0.005, 5, clous=clous and (*clous, (2.08,)), calfat=calfat)
    for q in np.arange(-0.60, 0.61, 0.15):                                                   # le coffre sous le banc de poupe
        yy = np.linspace(SOL, BANC - 0.04, 12)
        ok = yy[np.asarray(C.large(2.02, yy)) - 0.03 > abs(q) + 0.070]
        if len(ok) and ok[0] < BANC - 0.10:
            planche(b, bois, (q, ok[0], 2.03), (q, BANC - 0.03, 2.03), 0.144, 0.018, -Z, tints(rng, np.asarray(teinte(etage or sol)) * 0.80, 0.08), 0.004, rng)
    for z in BANCS:
        w = float(C.large(z, BANC)) - 0.022
        for k in (-1, 1):
            r = min(float(C.large(z + k * 0.071 + q, BANC - 0.036)) for q in (-0.07, 0.07)) - 0.012
            planche(b, bois, (-r, BANC, z + k * 0.071), (r, BANC, z + k * 0.071), 0.137, 0.036, Y, tints(rng, banc, 0.06), 0.008, rng, n=3)
        if courbes:                                                                          # la courbe qui tient le banc contre le bord
            for s in (-1, 1):
                top = float(C.bord(z))
                p = [(s * (w - 0.24), BANC + 0.022, z), (s * (w - 0.10), BANC + 0.040, z), (s * (float(C.large(z, 0.50)) - 0.045), 0.50, z), (s * (float(C.large(z, top - 0.05)) - 0.034), top - 0.05, z)]
                poutre(b, bois, spline(p, 7), None, 0.046, 0.050, (-s, 0.6, 0), tints(rng, np.asarray(teinte(cote)) * 1.05, 0.05), 0.010, rng, 0.8, bouts=1, scale=[(0.8, 0.4), (1, 1), (1, 1), (0.85, 0.6)])
        if epontille:
            epontille(b, (0.0, SOL, z), BANC - 0.036 - SOL)
    zz = np.linspace(-2.30, 2.20, 14)
    for s in (-1, 1):                                                                        # la serre où les bancs reposent
        lisse(b, bois, np.stack([s * (np.asarray(C.large(zz, BANC - 0.055)) - 0.030), 0 * zz + BANC - 0.055, zz], 1), 0.030, 0.058, cote, rng, use=0.4)
    if cotes:
        for z in COTES:
            membrure(b, C, z, float(C.v(z, (SOL_AVANT if z < -1.86 else SOL) - 0.02)), 0.985, bois, cote, rng, 0.050, 0.046, n=6)


def aviron_de_queue(b, bois, tint, rng, fer, pale_tint, corde=0.9, poignee_=None, pale=True, bras=None):
    """L'aviron qui gouverne, à tribord arrière, et sa barre qui vient à la main du passeur. Rend la ligne de sa pale."""
    haut, bas = np.array((1.02, 1.35, 2.30)), np.array((1.10, -0.35, 1.72))
    d = unit(bas - haut)
    path = [haut - d * 0.02, haut + d * 0.05, haut + d * 0.9, bas - d * 0.10, bas + d * 0.05]
    tube(b, bois, path, (0.030, 0.027, 0.034, 0.031, 0.030), 9, 7, tint=tint, rng=rng)
    t = np.array((0, 0.05, 0.14, 0.34, 0.60, 0.88, 0.97, 1.0))
    large = np.array((0.030, 0.040, 0.085, 0.128, 0.140, 0.122, 0.085, 0.040))
    p = bas - d * 0.16 + d * (0.72 * t)[:, None]
    if pale:
        sweep(b, bois, p, round_section(10), X, pale_tint, rng, scale=np.stack([large, np.array((0.030, 0.026, 0.020, 0.016, 0.013, 0.010, 0.008, 0.005))], 1))
        if fer:
            for q in (0.62, 0.90):
                a, w = bas - d * 0.16 + d * 0.72 * q, float(np.interp(q, t, large))
                for s in (-1, 1):
                    bande(b, fer[0], [a + np.cross(d, X) * w * 1.02 + X * s * 0.004, a + X * s * 0.0175, a - np.cross(d, X) * w * 1.02 + X * s * 0.004], (s, 0, 0), 0.030, 0.004, fer[1])
    at = haut + d * 0.62                                                                     # l'estrope qui le tient au plat-bord
    ligature(b, at, d, 0.036, 0.11, 0.012, corde)
    tour_de_corde(b, [at + (-0.02, 0.03, 0), at + (-0.13, 0.05, 0.02), at + (-0.15, -0.06, 0.02), at + (-0.03, -0.06, 0)], 0.012, 3, corde)
    if bras:                                                                                 # la potence qui l'écarte du bord
        bras(b, np.array((float(C.large(2.10, 0.80)) - 0.03, 0.80, 2.10)), at - X * 0.02, np.array((float(C.large(2.10, 0.42)) - 0.01, 0.42, 2.10)))
    else:
        w = float(C.large(2.10, 0.80))
        poutre(b, bois, (w - 0.03, 0.800, 2.10), (1.005, 0.795, 2.10), 0.070, 0.055, Y, np.asarray(teinte(tint)) * 0.9, 0.012, rng, 0.7, bouts=1)
        poutre(b, bois, spline([(float(C.large(2.10, 0.42)) - 0.01, 0.42, 2.10), (0.66, 0.56, 2.10), (0.86, 0.765, 2.10)], 6), None, 0.052, 0.046, Z, np.asarray(teinte(tint)) * 0.8, 0.010, rng, 0.7)
    k = haut + d * 0.07
    fin = np.array((-0.04, 1.03, 1.42))
    tube(b, bois, spline([k + (0.045, 0.004, 0.02), k, (0.62, 1.20, 1.98), (0.25, 1.09, 1.62), fin], 12), (0.020, 0.023, 0.022, 0.021, 0.019), 8, tint=np.asarray(teinte(tint)) * 1.05, rng=rng)
    if poignee_:
        poignee_(b, fin, unit(fin - np.array((0.25, 1.09, 1.62))))
    ligature(b, k, d, 0.034, 0.07, 0.010, corde)
    return p, large


def mature(b, bois, tint, rng, fer, corde, haut=4.55, vergue=None, colliers='corde', boules=None):
    """Le mât et sa vergue, aux places du jeu."""
    tube(b, bois, [(0, -0.10, MAT), (0, 0.6, MAT), (0, 2.2, MAT), (0, 3.7, MAT), (0, haut, MAT)], (0.092, 0.090, 0.080, 0.064, 0.048), 12, 7, tint=tint, rng=rng)
    tube(b, bois, spline([(-1.60, 4.005, -0.52), (-0.8, 4.085, -0.52), (0, 4.105, -0.52), (0.8, 4.085, -0.52), (1.60, 4.005, -0.52)], 11), (0.028, 0.044, 0.053, 0.044, 0.028), 9, tint=vergue or tint, rng=rng)
    for y, r in ((0.55, 0.092), (1.18, 0.088), (2.30, 0.080), (3.30, 0.070)):
        if colliers == 'corde':
            ligature(b, (0, y, MAT), Y, r, 0.12, 0.012, corde)
        else:
            tournage(b, fer[0], [(r + 0.001, -0.032), (r + 0.011, -0.028), (r + 0.011, 0.028), (r + 0.001, 0.032)], (0, y, MAT), Y, 12, fer[1])
    ligature(b, (0, 4.10, -0.47), X, 0.060, 0.12, 0.012, corde)                              # la drosse, qui serre la vergue au mât
    tour_de_corde(b, [(-0.06, 4.13, -0.57), (0.06, 4.13, -0.57), (0.085, 4.10, -0.42), (0.05, 4.08, -0.34), (-0.05, 4.08, -0.34), (-0.085, 4.10, -0.42)], 0.012, 2, corde)
    tournage(b, bois, [(0.115, 0.0), (0.150, 0.02), (0.155, 0.09), (0.118, 0.115), (0.092, 0.115)], (0, SOL, MAT), Y, 10, np.asarray(teinte(tint)) * 0.85)  # l'emplanture
    if boules:
        for s in (-1, 1):
            tournage(b, boules[0], [(0.030, -0.01), (0.036, 0.0), (0.030, 0.012), (0.042, 0.045), (0.036, 0.075), (0.012, 0.10), (0, 0.105)], (s * 1.595, 4.005, -0.52), (s, -0.06, 0), 10, boules[1])


def greement(b, rng, corde=0.9, r=0.0125, bois=('chene', FUME), fer=('forge', FER), haut=4.42, avant=(0, 1.60, -3.33), arriere=((0.40, 1.02, 2.40), (0, 2.30, 1.78)), taquets=True):
    """Étais, haubans, drisse et écoutes : les mêmes points d'attache que dans le jeu. arriere : l'étai de poupe finit en patte d'oie (pied, fourche), la lanterne passe entre."""
    tete = np.array((0, haut, MAT))
    rope(b, tete, avant, 0.02, r, 6, 5, corde)
    pied, fourche = np.array(arriere[0]), np.array(arriere[1])
    rope(b, tete, fourche, 0.02, r, 5, 5, corde)
    anneau(b, fer[0], fourche - Y * 0.02, X, 0.026, 0.006, fer[1], 10, 5)
    for s in (-1, 1):
        rope(b, fourche - Y * 0.03, pied * (s, 1, 1), 0.01, r * 0.9, 3, 5, corde)
        for z in (0.32, 0.88):                                                              # deux haubans par bord, ridés par un palan
            foot = np.array((s * (float(C.large(z, 0.62)) + 0.030), 0.62, z))
            d = unit(foot - tete)
            rope(b, tete, foot - d * 0.26, 0.0, r, 2, 5, corde)
            for q in (0, 1):
                poulie(b, foot - d * (0.045 + 0.215 * q), d, np.cross(d, Z), 0.62, bois[0], bois[1], fer)
            for w in (-1, 0, 1):
                cord(b, [foot - d * 0.24 + Z * 0.016 * w, foot - d * 0.06 + Z * 0.016 * w], 0.0055, 4, corde)
            bande(b, fer[0], [foot + (0, 0.02, 0), C.p(z, 0.80, 0.030) * (s, 1, 1)], C.n(z, 0.9) * (s, 1, 1), 0.026, 0.006, fer[1])
            rivet(b, C.p(z, 0.82, 0.034) * (s, 1, 1), C.n(z, 0.85) * (s, 1, 1), 0.010, *fer)
        coin, tq = np.array((s * 1.40, 1.45, -0.60)), np.array((s * 0.955, 0.735, 1.30))     # l'écoute
        rope(b, coin, tq, 0.05, r * 0.9, 7, 5, corde)
        if taquets:
            taquet(b, tq - (0, 0.055, 0), Y, Z, 1.0, *bois, corde)
    cord(b, spline([(0.05, 4.30, MAT + 0.07), (0.10, 2.4, MAT + 0.14), (0.11, 0.98, MAT + 0.12)], 7), r, 5, corde)
    taquet(b, (0.0, 0.94, MAT + 0.088), Z, Y, 1.0, *bois, corde, 4)
    rouleau_pendu(b, (0.02, 0.92, MAT + 0.115), Z, 0.34, 4, 0.010, corde, rng)


def laceries(b, f, rng, corde=0.9, n=12, r=0.008):
    """Les tours de corde qui lient la voile à sa vergue."""
    for u in (np.arange(n) + 0.5) / n:
        p = f(np.array([u]), np.array([0.012]))[0]
        y = 4.105 - 0.10 * abs(2 * u - 1) ** 1.6
        a = np.linspace(0, 2 * np.pi, 9)
        ry, rz = 0.062 + 0.012 * rng.random(), 0.058
        q = np.stack([p[0] * 1.03 + 0.010 * np.sin(a / 2) * rng.choice((-1, 1)), y - 0.018 + ry * np.cos(a), -0.52 + rz * np.sin(a)], 1)
        cord(b, q, r, 5, corde * rng.uniform(0.9, 1.05))


def avirons_ranges(b, rng, bois, tint, pale, cotes=(-1, 1), decor=None):
    """Une rame couchée sur les bancs de chaque bord, la pale vers la proue ; elle suit le bord sans gêner les passagers."""
    for s in cotes:
        a, z = np.array((s * 0.700, BANC + 0.028, 1.60)), np.array((s * 0.830, BANC + 0.034, -1.62))
        d = unit(z - a)
        tube(b, bois, [a - d * 0.06, a + d * 0.10, a + d * 0.16, (a + z) / 2, z], (0.015, 0.018, 0.022, 0.024, 0.024), 7, tint=tint, rng=rng)
        t = np.array((0, 0.12, 0.35, 0.70, 0.94, 1.0))
        p = z + d * (0.66 * t)[:, None] - X * s * (0.17 * t ** 1.5)[:, None]
        sweep(b, bois, p, round_section(8), Y, pale, rng, scale=np.stack([np.array((0.024, 0.040, 0.062, 0.066, 0.056, 0.030)), np.array((0.024, 0.020, 0.014, 0.010, 0.008, 0.005))], 1))
        if decor:
            decor(b, p, s)


# --- 129.1 : le passeur des brumes ---------------------------------------------------------------------------------------------------------------

def passeur(e):
    b, v, rng = e.partie('barque_coque'), e.partie('barque_voile'), e.rng
    e.quille = QUILLE
    noir, fume, sombre = (0.90, 0.83, 0.77), (0.58, 0.53, 0.50), (0.44, 0.41, 0.40)
    fer, clair = ('forge', (0.40, 0.40, 0.42)), (0.66, 0.66, 0.69)
    clins(b, 'chene', C, BORDS, [noir] * 6 + [np.asarray(fume) * 0.92, fume], rng, 30, 0.024, 1.5, 0.10, np.asarray(sombre) * 1.35, 0.30, mats=['goudron'] * 6 + ['chene'] * 2, clous=('forge', (0.52, 0.52, 0.54), 0.0085, 0.185), des=1, usure=0.03)
    # la quille d'un seul élan : l'étrave s'élargit pour porter le cou, l'étambot s'enroule en queue de dragon
    boucle = crosse((1.735, 2.955), 0.245, 0.070, -42, 240, 17)
    ka = np.linspace(0.90, 0.32, 17)
    path, dos = quille(b, 'chene', C, AV + [(0.88, -3.285, 1.15, 1.10), (1.04, -3.318, 1.75, 1.50), (1.17, -3.330, 1.80, 1.62)],
                       AR + [(1.02, 2.800), (1.25, 2.838, 0.96, 0.94)] + [(y, z, k, k) for (y, z), k in zip(boucle, ka)], 0.105, 0.135, sombre, rng, n=72)
    for i in range(2, 24, 3):                                                                # les piquants de la queue
        q = float(np.interp(i, (0, 24), (0.36, 1.0)))
        t = unit(path[i + 1] - path[i - 1])
        lame(b, [(-0.045 * q, 0), (0.012 * q, 0.070 * q), (0.055 * q, 0.105 * q), (0.045 * q, 0)], path[i] - dos[i] * 0.056 * q, -t, -dos[i], 0.030 * q, 0.2, (0.46, 0.42, 0.40), 1.2, 'chene')
    for s in (-1, 1):
        for z0, z1 in ((-2.82, -1.40), (-0.64, -0.36), (0.36, 0.46), (1.18, 2.36)):              # la frise sculptée, entre les boucliers
            frise_bord(b, C, 1, 'tresse', z0, z1, 0.905, 0.985, s, (0.74, 0.65, 0.56), 14, 0.026)
        for z in (-2.82, -1.40, 1.18, 2.36):
            sangle(b, C, z, 0.885, 0.995, s, *fer, 0.040, 0.006, 0.022)
    dedans(b, rng, 'chene', (0.70, 0.66, 0.62), (0.62, 0.57, 0.54), sombre, clous=('forge', (0.42, 0.42, 0.44), 0.006),
           epontille=lambda q, at, h: poutre(q, 'chene', at, np.asarray(at) + (0, h, 0), 0.075, 0.075, Z, sombre, 0.014, rng, 0.8))
    plat_bord(b, 'chene', C, 0.100, 0.056, np.asarray(sombre) * 1.12, rng)
    for s in (-1, 1):                                                                        # ferré de loin en loin
        for z in (-2.35, -1.55, 0.02, 1.72, 2.42):
            c = C.p(z, 1.0) * (s, 1, 1) + (0, 0.010, 0)
            t = unit((C.p(z + 0.02, 1.0) - C.p(z - 0.02, 1.0)) * (s, 1, 1))
            w = np.cross(t, Y) * s
            bande(b, fer[0], [c - w * 0.056 - Y * 0.030, c - w * 0.055 + Y * 0.030, c + w * 0.055 + Y * 0.030, c + w * 0.056 - Y * 0.030], [-w, -w * 0.6 + Y, w * 0.6 + Y, w], 0.055, 0.005, fer[1])
            semis(b, fer[0], [c + Y * 0.035 - w * 0.03, c + Y * 0.035 + w * 0.03], Y, 0.009, clair)
        poutre(b, 'chene', (0, 1.13, -3.20), (s * 0.40, 1.02, -2.76), 0.075, 0.075, Y, np.asarray(sombre) * 1.05, 0.014, rng, 0.8)      # la guirlande, qui lie les deux bords à l'étrave
    # la bande de fer qui racle les galets, puis le dragon
    bas = (path[:, 1] < 0.98) & (path[:, 2] < -1.5)
    ferrure = path[bas] + dos[bas] * 0.066
    bande(b, fer[0], ferrure, dos[bas], 0.072, 0.010, fer[1])
    semis(b, fer[0], ferrure[1::2] + dos[bas][1::2] * 0.008, dos[bas][1::2], 0.013, clair)
    tete, taille = np.array((0, 1.985, -3.335)), 5.3
    bois = (0.56, 0.50, 0.465)
    place = poser_figure(b, 'b_dragon', 'chene', tete, AVANT, Y, taille, bois, 5200, creux=0.34,
                         autre=(lambda p: (p[:, 0] > 0.006) & (p[:, 0] < 0.057) & (np.abs(p[:, 2]) < 0.0078) & (p[:, 1] < 0.0015) & (p[:, 1] > -0.0185), 'chene', (0.62, 0.15, 0.13)))
    crocs(b, place, figures.CROCS_DRAGON, taille, 'os', (0.86, 0.80, 0.68))
    for s in (-1, 1):
        rivet(b, place((0.0130, 0.0132, 0.0166 * s)), (s, 0.1, -0.25), 0.017, 'laiton', (0.95, 0.62, 0.24), 0.8, 9)
        rivet(b, place((0.0136, 0.0132, 0.0184 * s)), (s, 0.1, -0.25), 0.007, 'lisse', (0.05, 0.04, 0.04), 0.7, 6)
    a = np.linspace(0, 2 * np.pi, 21)
    for y, k in ((1.112, 1.04), (1.205, 1.0)):                                                 # les colliers de fer, où le cou s'emmanche
        p = np.stack([np.cos(a) * 0.104 * k, y + 0 * a - 0.020 * np.sin(a), -3.345 + np.sin(a) * 0.142 * k], 1)
        bande(b, fer[0], p, unit(np.stack([np.cos(a), 0 * a, np.sin(a)], 1)), 0.046, 0.009, fer[1], caps=False)
        semis(b, fer[0], p[::2] + unit(np.stack([np.cos(a), 0 * a, np.sin(a)], 1))[::2] * 0.008, np.stack([np.cos(a), 0 * a, np.sin(a)], 1)[::2], 0.008, clair)
    b.merge(lanterne(1, 1.0, rng), (0, 1.730, -3.565))                                        # pendue à sa mâchoire
    chaine(b, (0, 1.825, -3.560), (0, 1.718, -3.565), 0.0, 0.032, 0.0045)
    croc = spline([(0.0, 1.42, 2.82), (0.0, 1.62, 2.58), (0.0, 1.86, 2.44), (0.0, 1.88, 2.30), (0.0, 1.82, 2.245)], 10)
    tube(b, fer[0], croc, (0.016, 0.013, 0.011, 0.009, 0.007), 7, tint=fer[1])
    b.merge(lanterne(1, 1.0, rng), (0, 1.820, 2.250), scale=1.25)
    for s in (-1, 1):                                                                        # trois boucliers de chaque bord
        for q, z in enumerate((-1.02, 0.0, 0.81)):
            n = unit(C.n(z, 0.93) * (s, 0.35, 1))
            bouclier_rond(b, C.p(z, 0.90, 0.060) * (s, 1, 1) + (0, 0.015, 0), n, 0.262, rng, *(((0.40, 0.085, 0.070), (0.20, 0.19, 0.19)), ((0.58, 0.52, 0.43), (0.34, 0.075, 0.065)), ((0.24, 0.24, 0.26), (0.54, 0.48, 0.40)))[(q + (s > 0)) % 3], quartiers=(4, 2, 4)[(q + (s > 0)) % 3], cercle=fer)
    # à bord
    aviron_de_queue(b, 'chene', (0.66, 0.60, 0.55), rng, fer, (0.52, 0.47, 0.44), 0.62, poignee_=lambda q, at, d: ligature(q, at - d * 0.10, d, 0.021, 0.18, 0.009, 0.55))
    mature(b, 'chene', (0.50, 0.46, 0.43), rng, fer, 0.62)
    greement(b, rng, 0.60, 0.013, ('chene', (0.46, 0.42, 0.40)), fer, avant=(0, 1.66, -3.25))
    avirons_ranges(b, rng, 'chene', (0.70, 0.64, 0.58), (0.50, 0.45, 0.42))
    coffre_ferre(b, (-0.36, SOL, 0.575), 0.50, 0.27, 0.32, rng, (0.52, 0.47, 0.44), fer)
    glene(b, (0.36, SOL, 0.80), 0.175, 4, 0.0135, 0.66, rng)
    grappin(b, (-0.24, SOL_AVANT + 0.055, -2.20), rng, 0.72, fer, 10)
    glene(b, (-0.10, SOL_AVANT, -2.48), 0.12, 3, 0.011, 0.60, rng)
    seau(b, (0.24, BANC + 0.004, 2.14), 0.100, 0.16, 'chene', (0.56, 0.52, 0.49), fer, rng, corde=0.13)
    peau(b, [(-0.52, BANC + 0.012, 1.455), (0.0, BANC + 0.020, 1.45), (0.46, BANC + 0.012, 1.445)], [Y, Y, Y], 0.150, (0.80, 0.76, 0.72), (0.42, 0.40, 0.40), rng, pattes=0.10, tombe=1.6, queue=False, frange=0.05)
    sculpture(b, 'corbeau', 'forge', (-1.02, 4.105, -0.52), (-0.35, 0, 0.94), Y, 0.34, (0.34, 0.35, 0.40), 1200)
    # la voile : laine noircie, deux lés de sang, un corbeau pâle dans son cercle et des pièces cousues
    dents = rng.uniform(0, 1, 61)

    def f(u, w):
        P = toile_au_vent(u, np.minimum(w, 1))
        loque = np.interp(np.clip(np.asarray(u) * 60, 0, 60), np.arange(61), dents)
        P[..., 1] += np.where(w > 0.94, (loque - 0.35) * 0.150 * np.clip((w - 0.94) / 0.06, 0, 1), 0)
        return P
    nuit, sang, pale = (0.45, 0.405, 0.36), (0.40, 0.075, 0.060), (0.80, 0.74, 0.64)
    voile(v, f, 5, 13, [nuit, ('laine', sang), np.asarray(nuit) * 1.08, np.asarray(nuit) * 1.0, ('laine', np.asarray(sang) * 0.94), np.asarray(nuit) * 0.94], ralingue=(0.014, 'corde', 0.55), coutures=(0.24, 0.21, 0.19))
    for s in (-1, 1):
        signe_disque(v, 1, 'corbeau', f, 0.50, 0.45, 0.565, 0.70, pale, s, 0.012, 48, 6)
        rond_peint(v, f, 0.50, 0.45, 0.60, 0.645, 'toile', pale, s, 56, 0.011, 0.012, rng)
        rond_peint(v, f, 0.50, 0.45, 0.675, 0.690, 'toile', np.asarray(pale) * 0.9, s, 56, 0.011, 0.004, rng)
    pieces(v, f, rng, [(0.085, 0.62, 0.10, 0.10, (0.50, 0.45, 0.38)), (0.80, 0.80, 0.085, 0.085, (0.30, 0.28, 0.28)), (0.42, 0.87, 0.075, 0.065, (0.46, 0.41, 0.34)), (0.90, 0.24, 0.075, 0.10, (0.44, 0.40, 0.33))])
    laceries(v, f, rng, 0.60, 13, 0.0095)
    garcettes(v, f, (0.115,), 9, 0.20, 0.0065, 0.60, rng)
    e.salir(0.02, 0.0)


# --- 129.2 : le canot au cygne -------------------------------------------------------------------------------------------------------------------

def cygne(e):
    b, v, rng = e.partie('barque_coque'), e.partie('barque_voile'), e.rng
    e.quille = QUILLE
    miel, noyer, creme, rouge_ = (0.90, 0.80, 0.68), (0.50, 0.40, 0.34), (0.80, 0.78, 0.73), (0.66, 0.60, 0.60)
    or_, dore, laiton = ('dorure', (0.92, 0.84, 0.74)), (0.86, 0.66, 0.34), ('laiton', LAITON)
    clins(b, 'chene', C, BORDS, [creme] * 4 + [miel] * 3 + [rouge_], rng, 30, 0.022, 1.9, 0.05, np.asarray(miel) * 0.86, 0.30, mats=['blanc'] * 4 + ['chene'] * 3 + ['rouge'], clous=('laiton', LAITON, 0.008, 0.185), des=3)
    volute = crosse((1.560, 2.730), 0.260, 0.040, -64, 440, 26, -1)
    kv = np.linspace(1.0, 0.34, 26)
    path, dos = quille(b, 'chene', C, AV + [(0.88, -3.285, 1.2, 1.15), (1.06, -3.318, 1.9, 1.7), (1.22, -3.335, 1.7, 1.7)],
                       AR + [(0.98, 2.795), (1.18, 2.812)] + [(y, z, 1.0, k) for (y, z), k in zip(volute, kv)], 0.105, 0.130, noyer, rng, n=84)
    for s in (-1, 1):                                                                        # le filet d'or de la volute, sa rose au cœur
        bout = path[:44] + X * s * 0.054
        tube(b, or_[0], bout, (0.006, 0.010, 0.012, 0.012), 5, tint=or_[1])
        for q in range(6):
            a = q * np.pi / 3
            boule(b, or_[0], (s * 0.052, 1.560 + 0.040 * np.sin(a), 2.730 + 0.040 * np.cos(a)), 0.022, or_[1], 7, 4, 0.7, X)
        boule(b, 'laiton', (s * 0.062, 1.560, 2.730), 0.020, OR, 8, 5)
    front = (path[:, 1] < 1.0) & (path[:, 2] < -2.6)
    bande(b, 'laiton', path[front] + dos[front] * 0.064, dos[front], 0.050, 0.008, OR)
    for s in (-1, 1):
        frise_bord(b, C, 2, 'pampre', -1.62, 2.42, 0.905, 0.985, s, (1.0, 0.80, 0.42), 30, 0.024)
        for q, r, m in ((0.890, 0.013, or_), (0.565, 0.011, or_)):
            tube(b, m[0], ligne(C, q, -3.17, 2.695, 30, 0.024, s), r, 6, tint=m[1])
        aile(b, C, s, *or_)
        for z in (-1.62, 2.42):
            sangle(b, C, z, 0.895, 0.995, s, 'laiton', LAITON, 0.034, 0.005, 0.024, clou=0)
        for z in (-0.95, 0.0, 0.95, 1.90):                                                    # les médaillons de la frise
            at, n = C.p(z, 0.945, 0.028) * (s, 1, 1), C.n(z, 0.945) * (s, 1, 1)
            tournage(b, 'laiton', [(0.0, 0.020), (0.022, 0.017), (0.036, 0.008), (0.047, 0.012), (0.054, 0.0)][::-1], at, n, 14, OR)
    dedans(b, rng, 'chene', (0.96, 0.88, 0.78), (0.86, 0.76, 0.66), np.asarray(miel) * 0.84, clous=('laiton', LAITON, 0.006), calfat=(0.20, 0.15, 0.11), etage=(0.86, 0.76, 0.66),
           epontille=lambda q, at, h: balustre(q, at, h, 0.050, 'chene', miel, rng, 10))
    plat_bord(b, 'chene', C, 0.104, 0.050, noyer, rng, use=0.35, c=0.016)
    for s in (-1, 1):
        for d in (-0.050, 0.050):
            tube(b, 'laiton', ligne(C, 1.0, -3.17, 2.68, 30, d, s, 0.032), 0.0065, 5, tint=OR)
        poutre(b, 'chene', (0, 1.13, -3.20), (s * 0.40, 1.02, -2.76), 0.075, 0.070, Y, noyer, 0.016, rng, 0.4)
    # le cygne : blanc, le bec et le collier d'or, un fanal au bec
    tete, taille = np.array((0, 2.070, -3.330)), 5.5
    blanc = (0.80, 0.78, 0.74)
    place = poser_figure(b, 'b_cygne', 'lisse', tete, AVANT, Y, taille, blanc, 5000, creux=0.50, autre=(lambda p: (p[:, 0] > 0.0268) & (p[:, 1] > -0.02), 'dorure', (1.0, 0.94, 0.84)))
    for s in (-1, 1):
        rivet(b, place((0.0212, 0.0172, 0.0122 * s)), (s, 0.1, -0.2), 0.014, 'lisse', (0.04, 0.035, 0.035), 0.7, 9)
    at, axe = place((0.0225, -0.0790, 0)), unit((0, 0.92, 0.39))
    tournage(b, 'laiton', [(0.088, -0.034), (0.102, -0.032), (0.106, -0.014), (0.100, 0.0), (0.108, 0.016), (0.104, 0.034), (0.090, 0.036)], at, axe, 18, OR)
    m = vers(axe)
    for q in range(8):
        a = q * np.pi / 4
        tournage(b, 'laiton', [(0.014, 0.0), (0.011, 0.030), (0.016, 0.040), (0, 0.058)], at + np.array((np.sin(a) * 0.100, 0.030, np.cos(a) * 0.100)) @ m.T, axe, 6, OR)
        boule(b, 'lisse', at + np.array((np.sin(a + 0.39) * 0.108, 0.0, np.cos(a + 0.39) * 0.108)) @ m.T, 0.013, (0.52, 0.05, 0.06), 7, 4)
    bec = place((0.0520, -0.0040, 0))
    chaine(b, bec + (0, 0.0, 0), bec - (0, 0.115, 0), 0.0, 0.030, 0.0042, 'laiton', LAITON)
    b.merge(lanterne(2, 1.0, rng), bec - (0, 0.105, 0))
    # le dossier du passeur, à la tour des hauts bourgs, et son coussin
    dossier = [(-0.200, 0.0), (0.200, 0.0), (0.245, 0.42), (0.290, 0.70), (0.310, 0.80), (0.235, 0.825), (0.200, 0.94), (0.110, 1.035), (0.0, 1.075), (-0.110, 1.035), (-0.200, 0.94), (-0.235, 0.825), (-0.310, 0.80), (-0.290, 0.70), (-0.245, 0.42)]
    o = np.array((0, BANC - 0.02, 2.405))
    lame(b, dossier, o, X, Y, 0.040, 0.10, (0.66, 0.60, 0.60), 1.10, 'rouge')
    tube(b, or_[0], np.array([(x, y, 0) for x, y in dossier[2:] + dossier[2:3]]) + o, 0.021, 7, tint=or_[1])
    tournage(b, 'laiton', np.array([(0.45, 0.0), (0.60, 0.15), (0.45, 0.30), (0.95, 0.75), (1.0, 1.05), (0.75, 1.5), (0.25, 1.9), (0.18, 2.3), (0, 2.6)]) * 0.030, o + (0, 1.075, 0), Y, 10, OR)
    for s in (-1, 1):
        chateau_peint(b, lambda u, w, s=s: np.stack([np.asarray(u, float) - 0.5, 1.10 - np.asarray(w, float), 0 * np.asarray(u, float)], -1) + o, 0.5, 0.415, 0.185, s, ('dorure', (1.0, 0.92, 0.80)), ('lisse', (0.16, 0.035, 0.035)), 0.0225, 9, 0.002)
        boule(b, 'laiton', o + (s * 0.310, 0.815, 0), 0.032, OR, 9, 6)
    coussin(b, (0, BANC + 0.004, 2.175), 0.50, 0.29, 0.10, 'laine', (0.56, 0.085, 0.080), rng, dore)
    for x, z in ((-0.41, 1.45), (0.36, 1.45), (-0.50, -1.70)):
        coussin(b, (x, BANC + 0.004, z), 0.33, 0.24, 0.075, 'laine', (0.56, 0.085, 0.080), rng, dore)
    # la lanterne de poupe, sur sa crosse de laiton
    tube(b, 'laiton', spline([(0, 1.80, 2.72), (0, 2.02, 2.74), (0, 2.26, 2.80), (0, 2.36, 2.93), (0, 2.31, 3.06), (0, 2.23, 3.08)], 16), (0.020, 0.016, 0.013, 0.011, 0.009), 8, tint=OR)
    boule(b, 'laiton', (0, 1.90, 2.728), 0.032, OR, 9, 6)
    b.merge(lanterne(2, 1.0, rng), (0, 2.235, 3.08), scale=1.45)
    # à bord
    pale, large = aviron_de_queue(b, 'chene', miel, rng, laiton, (0.66, 0.60, 0.60), 0.98, poignee_=lambda q, at, d: tournage(q, 'laiton', [(0.018, -0.03), (0.024, -0.02), (0.020, 0.0), (0.030, 0.022), (0.022, 0.045), (0, 0.052)], at, d, 9, OR))
    mature(b, 'chene', (0.92, 0.82, 0.70), rng, laiton, 0.98, haut=4.62, vergue=(0.92, 0.82, 0.70), colliers='laiton', boules=laiton)
    sculpture_pomme(b, (0, 4.60, MAT), 0.040)
    fanion(b, (0, 4.575, MAT - 0.045), (0.10, 0, -1), 0.72, 0.24, 2, 'tour', rng, tint=(0.60, 0.10, 0.085))
    greement(b, rng, 0.98, 0.0125, ('chene', miel), laiton, avant=(0, 1.215, -3.150), arriere=((0.42, 1.02, 2.38), (0, 2.34, 1.76)))
    avirons_ranges(b, rng, 'chene', miel, (0.66, 0.16, 0.12))
    coffret(b, (0.40, SOL, 0.80), 0.46, 0.27, 0.28, rng, 0.0, tint=(0.58, 0.20, 0.15))
    anneau(b, 'laiton', (0, 1.205, -3.150), X, 0.028, 0.007, LAITON, 12, 5)
    corbeille = panier(0.150, 0.16, rng, contenu=('lisse', (0.16, 0.10, 0.07), 0.02))
    tas(corbeille, pomme(), (0, 0.125, 0), (0.115, 0.115), 0.040, rng, 2)
    b.merge(corbeille, (-0.54, SOL, 0.42), 30)
    tapis(b, (-0.30, 0.16), (0.03, 1.32), SOL + 0.006, rng)
    glene(b, (-0.10, SOL_AVANT, -2.42), 0.135, 4, 0.0115, 1.0, rng)
    # la voile : cinq lés de crème et d'écarlate, la tour dans son médaillon, l'ourlet festonné et ses glands
    def f(u, w):
        P = toile_au_vent(u, np.minimum(w, 1), 0.014)
        P[..., 1] -= 0.075 * np.abs(np.sin(np.pi * 10 * np.asarray(u))) ** 0.7 * np.clip((np.asarray(w) - 0.93) / 0.07, 0, 1)
        return P
    lin, ecarlate = (0.86, 0.82, 0.74), (0.56, 0.085, 0.075)
    voile(v, f, 8, 14, [lin, ('laine', ecarlate), lin, ('laine', ecarlate), lin], ralingue=(0.0135, 'corde', dore), coutures=(0.84, 0.66, 0.34))
    for s in (-1, 1):
        rond_peint(v, f, 0.50, 0.45, 0.0, 0.70, 'laine', (0.17, 0.27, 0.50), s, 48, 0.009, nr=5)
        rond_peint(v, f, 0.50, 0.45, 0.665, 0.715, 'dorure', or_[1], s, 48, 0.0125)
        rond_peint(v, f, 0.50, 0.45, 0.735, 0.748, 'dorure', or_[1], s, 48, 0.0125)
        chateau_peint(v, f, 0.50, 0.45, 0.46, s, ('dorure', (1.0, 0.90, 0.74)), ('laine', (0.17, 0.27, 0.50)), 0.020)
    for k in range(11):
        p = f(np.array([k / 10]), np.array([1.0]))[0]
        gland_(v, p, -Y, 1.25, dore)
    laceries(v, f, rng, 0.98, 14, 0.0085)
    garcettes(v, f, (0.115,), 10, 0.17, 0.006, 0.98, rng)
    e.salir(0.02, 0.0)


# --- 129.3 : la barque d'os ------------------------------------------------------------------------------------------------------------------------

def os_et_mer(e):
    b, v, rng = e.partie('barque_coque'), e.partie('barque_voile'), e.rng
    e.quille = QUILLE
    gris, sale, ivoire = (0.74, 0.74, 0.73), (0.50, 0.50, 0.50), (0.78, 0.74, 0.65)
    gre = ('bois', gris, 5)
    peint = lambda *l: [gre] + list(l)
    fer = ('forge', (0.42, 0.40, 0.39))
    clins(b, 'bois', C, BORDS, [gris] * 8, rng, 30, 0.026, 1.15, 0.13, (0.62, 0.61, 0.59), 0.30, usure=0.12,
          mats=[[gre]] * 3 + [peint(('bleu', (0.62, 0.66, 0.68), 3)), peint(('bleu', (0.62, 0.66, 0.68), 2), ('bois', (0.55, 0.52, 0.48), 1)), peint(('blanc', (0.74, 0.73, 0.69), 2)), peint(('bois', (0.56, 0.53, 0.49), 2)), [('bleu', (0.60, 0.64, 0.66), 3), ('bois', gris, 1)]])
    coutures_bord(b, C, BORDS, rng, -3.00, 2.55, 0.088, 0.66, 0.014, 4, 0.026, 0.032)
    path, dos = quille(b, 'bois', C, AV + [(0.90, -3.29, 1.05, 1.05), (1.06, -3.305, 1.1, 1.1)], AR + [(0.98, 2.795, 1.05, 1.05), (1.14, 2.815, 1.1, 0.9)], 0.110, 0.140, sale, rng, n=44)
    dedans(b, rng, 'bois', (0.72, 0.70, 0.67), (0.80, 0.78, 0.74), sale, calfat=(0.12, 0.11, 0.10), clous=('chene', (0.40, 0.36, 0.33), 0.007), cotes=False, courbes=False,
           epontille=lambda q, at, h: tournage(q, 'os', [(0.060, 0.0), (0.040, h * 0.16), (0.030, h * 0.5), (0.040, h * 0.84), (0.062, h)], at, Y, 9, ivoire))
    plat_bord(b, 'bois', C, 0.096, 0.052, (0.62, 0.61, 0.60), rng, use=0.8)
    for z, h in ((-2.42, 0.15), (-1.84, 0.22), (-1.36, 0.28), (-0.66, 0.31), (-0.16, 0.31), (0.60, 0.30), (1.10, 0.28), (1.68, 0.24), (2.12, 0.18)):
        cote_os(b, C, z, float(C.v(z, (SOL_AVANT if z < -1.86 else SOL) - 0.01)), h, rng, 0.037 if abs(z) < 1.5 else 0.032, tint=ivoire)
        for s in (-1, 1):                                                                    # amarrée au plat-bord
            p = C.p(z, 1.0) * (s, 1, 1)
            i = unit((s, 0, 0))
            tour_de_corde(b, [p - i * 0.090 + (0, 0.004, -0.034), p + i * 0.054 + (0, 0.004, -0.034), p + i * 0.054 + (0, 0.004, 0.034), p - i * 0.090 + (0, 0.004, 0.034)], 0.010, 2, 0.66, n=12, cotes=4)
    # l'étrave : des vertèbres, puis le crâne de la bête, une boule de verre dans la gueule
    cou = spline([(0, 1.02, -3.300), (0, 1.22, -3.330), (0, 1.42, -3.330), (0, 1.60, -3.330), (0, 1.74, -3.385)], 40)
    dc = unit(np.gradient(cou, axis=0))
    for i, k in ((3, 3.40), (13, 3.20), (23, 3.00), (32, 2.70)):
        poser_figure(b, 'cervicale', 'os', cou[i], dc[i], np.cross(dc[i], X) * -1, k, tints(rng, ivoire, 0.05), 620, creux=0.35)
    tour_de_corde(b, [(-0.085, 1.09, -3.40), (0.085, 1.09, -3.40), (0.085, 1.07, -3.22), (-0.085, 1.07, -3.22)], 0.014, 5, 0.62, n=30)
    gueule = crane_marin(b, (0, 1.800, -3.640), (0, -0.10, -1), Y, 5.6, ivoire, 24)
    b.merge(lanterne(3, 1.0, rng), gueule(0.135, 0.165), scale=1.10)
    # l'étambot : une queue de baleine taillée dans le bois flotté
    poser_figure(b, 'b_queue', 'blanc', (0, 1.10, 2.835), (0, 0.22, -1), (0, 1, 0.22), 7.2, None, 1800, creux=0.40, grain=0.9, nuance=robe)
    tour_de_corde(b, [(-0.075, 1.15, 2.74), (0.075, 1.15, 2.74), (0.075, 1.16, 2.92), (-0.075, 1.16, 2.92)], 0.013, 5, 0.62, n=30)
    croc = spline([(0.0, 1.30, 2.80), (0.0, 1.62, 2.66), (0.0, 1.88, 2.50), (0.0, 1.93, 2.34), (0.0, 1.88, 2.26)], 12)
    tube(b, 'os', croc, (0.026, 0.024, 0.019, 0.014, 0.008), 8, tint=ivoire)
    b.merge(lanterne(3, 1.0, rng), (0, 1.885, 2.262), scale=1.30)
    # dehors : le filet et ses boules de verre, des coquillages, une étoile
    for s, z0, z1 in ((-1, 0.70, 1.62), (1, -1.28, -0.74)):
        zz = np.linspace(z0, z1, 9) if s < 0 else np.linspace(z1, z0, 9)
        rang = [C.p(zz, 0.93, -0.055), C.p(zz, 1.0, -0.02) + (0, 0.046, 0), C.p(zz, 0.985, 0.052), C.p(zz, 0.86, 0.040), C.p(zz, 0.70, 0.050) - np.stack([0 * zz, 0.05 * np.sin(np.linspace(0, np.pi, 9)), 0 * zz], 1)]
        P = np.stack(rang, 1) * (s, 1, 1)
        filet_jete(b, P, (0.40, 0.50, 0.48), 0.66, (), rng, (False, True, True, True), 0.0075)
        for i, r in ((1, 0.062), (4, 0.075), (6, 0.058)):
            flotteur(b, P[i, -1] + (s * r * 0.55, -r * 0.4, 0), r, rng)
    for s in (-1, 1):
        for z, k in ((-2.62, 0.075), (-2.12, 0.095), (-1.60, 0.075), (-0.40, 0.090), (0.24, 0.075), (1.90, 0.085), (2.36, 0.070)):
            coquille(b, C.p(z, 0.945, 0.020) * (s, 1, 1), C.n(z, 0.945) * (s, 1, 1), k, tint=tints(rng, (0.80, 0.70, 0.60), 0.12), haut=-Y)
        etoile(b, C.p(-1.05 if s < 0 else 1.40, 0.925, 0.026) * (s, 1, 1), 0.085, 20, C.n(1.0, 0.925) * (s, 1, 1))
    # à bord
    pale, large = aviron_de_queue(b, 'bois', (0.78, 0.76, 0.72), rng, None, None, 0.66, poignee_=lambda q, at, d: ligature(q, at - d * 0.09, d, 0.021, 0.16, 0.009, 0.62), pale=False,
                                  bras=lambda q, a, z, bas: tube(q, 'os', spline([a, (a * 0.6 + z * 0.4) + Y * 0.06, z + Y * 0.02, z + X * 0.07 - Y * 0.05], 10), (0.040, 0.034, 0.028, 0.012), 8, tint=ivoire, rng=rng))
    d = unit(pale[-1] - pale[0])
    omoplate = [(-0.026, -0.02), (0.026, -0.02), (0.050, 0.10), (0.085, 0.24), (0.145, 0.42), (0.168, 0.54), (0.130, 0.615), (0.04, 0.640), (-0.07, 0.625), (-0.135, 0.560), (-0.118, 0.40), (-0.066, 0.22), (-0.038, 0.10)]
    lame(b, omoplate, pale[0] + d * 0.08, unit(np.cross(d, X)), d, 0.030, 0.22, ivoire, 1.08, 'os')
    tube(b, 'os', [pale[0] + d * 0.05 + X * 0.012, pale[0] + d * 0.34 + X * 0.024, pale[0] + d * 0.60 + X * 0.010], (0.022, 0.014, 0.004), 6, tint=ivoire)      # l'épine de l'omoplate
    ligature(b, pale[0] + d * 0.06, d, 0.040, 0.12, 0.010, 0.62)
    mature(b, 'bois', (0.72, 0.70, 0.67), rng, fer, 0.66, vergue=(0.66, 0.64, 0.61))
    tube(b, fer[0], [(0, 4.52, MAT), (0, 4.80, MAT)], 0.008, 6, tint=fer[1])
    poisson(b, (0, 4.76, MAT - 0.02), (0.12, 0, -1), Y, 0.46, (0.62, 0.70, 0.72), (0.86, 0.82, 0.74), rng, 1.1)                                                 # la girouette
    greement(b, rng, 0.64, 0.0135, ('os', (0.66, 0.62, 0.55)), fer, avant=(0, 1.22, -3.24), arriere=((0.40, 1.02, 2.38), (0, 2.34, 1.76)))
    avirons_ranges(b, rng, 'bois', (0.78, 0.76, 0.72), (0.40, 0.50, 0.54), cotes=(-1,))
    for q in range(2):                                                                       # deux harpons, de l'autre bord
        harpon(b, (0.590 + 0.075 * q, BANC + 0.030 + 0.012 * q, 1.62 - 0.10 * q), (0.725 + 0.055 * q, BANC + 0.040 + 0.010 * q, -1.62 + 0.22 * q), rng, Y, (0.70, 0.66, 0.60), 0.36, corde=False)
    nasse(b, (0.38, SOL, 0.86), 0.44, 0.165, rng, 90)
    b.merge(panier(0.140, 0.15, rng, contenu=('lisse', (0.42, 0.48, 0.52), 0.03), anse=False), (-0.54, SOL, 0.42), 20)
    for k, (x, z, y) in enumerate(((-0.52, 0.40, 0.10), (-0.57, 0.45, 0.115))):
        poisson(b, (x, y, z), (1, 0.12, 0.6 - 1.1 * k), Y, 0.30, (0.42, 0.50, 0.56), (0.82, 0.82, 0.78), rng)
    for x, z, r in ((-0.20, -2.42, 0.085), (-0.02, -2.56, 0.070), (0.12, -2.38, 0.095)):
        flotteur(b, (x, SOL_AVANT + r * 1.02, z), r, rng)
    glene(b, (-0.22, SOL_AVANT, -2.10), 0.13, 4, 0.0125, 0.66, rng)
    peau(b, [(-0.52, BANC + 0.012, 1.455), (0.0, BANC + 0.020, 1.45), (0.46, BANC + 0.012, 1.445)], [Y, Y, Y], 0.150, (0.66, 0.60, 0.54), (0.42, 0.38, 0.35), rng, pattes=0.10, tombe=1.6, queue=False, frange=0.03)
    # la voile : des morceaux couleur de sable et de houle, tendus sur des lattes d'os
    rangs = 6

    def f(u, w):
        u, w = np.asarray(u, float), np.asarray(w, float)
        P = toile_au_vent(u, np.minimum(w, 1), 0.010)
        k = np.abs(np.sin(np.pi * rangs * np.clip(w, 0, 1))) ** 0.8
        P[..., 0] *= 1 - 0.050 * k * np.clip((np.abs(u - 0.5) - 0.30) / 0.2, 0, 1)
        P[..., 2] -= 0.030 * k * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5
        return P
    sable, houle, algue = (0.74, 0.68, 0.58), (0.30, 0.42, 0.45), (0.46, 0.52, 0.48)
    clair, h2 = np.asarray(sable) * 0.92, np.asarray(houle) * 0.88
    plan = [[('toile', sable), ('toile', clair), ('toile', sable)], [('laine', houle), ('laine', houle), ('laine', h2)], [('laine', h2), ('laine', houle), ('laine', houle)],
            [('laine', houle), ('laine', houle), ('laine', h2)], [('toile', clair), ('toile', sable), ('toile', sable)], [('toile', algue), ('toile', clair), ('toile', algue)]]
    for k, l in enumerate(plan):
        voile(v, lambda u, w, k=k: f(u, (k + w) / rangs), 5, 3, l, ralingue=None, coutures=(0.24, 0.22, 0.20))
    t, un = np.linspace(0, 1, 25), np.ones(17)
    uu = np.linspace(0, 1, 17)
    for edge in (f(0 * t, t), f(0 * t + 1, t), f(uu, 0 * uu), f(uu, un)):
        cord(v, edge, 0.0145, 5, 0.62)
    for k in range(1, rangs):
        p = f(np.linspace(-0.012, 1.012, 13), np.full(13, k / rangs))
        tube(v, 'os', p, (0.012, 0.019, 0.021, 0.019, 0.012), 7, tint=tints(rng, ivoire, 0.05), rng=rng, flat=0.8)
        for q in np.linspace(0.05, 0.95, 8):
            c = f(np.array([q]), np.array([k / rangs]))[0]
            a = np.linspace(0, 2 * np.pi, 8)
            cord(v, np.stack([c[0] + 0.012 * np.sin(a / 2), c[1] + 0.027 * np.cos(a), c[2] + 0.027 * np.sin(a)], 1), 0.0075, 4, 0.62)
    for s in (-1, 1):
        signe_net(v, 3, 'baleine', sur_voile(f, 0.245, 0.755, 0.155, 0.735, 15, 0.013, s), (0.90, 0.88, 0.80), 0.98)
    laceries(v, f, rng, 0.62, 12, 0.0095)
    e.salir(0.02, 0.0)


CHOIX = {'numero': 129, 'element': 'La barque du débarquement', 'choix': {
    1: {'titre': 'Le passeur des brumes', 'texte': "chêne goudronné et ferré, tête de dragon, boucliers, voile rapiécée au corbeau pâle, lanternes de fer", 'fait': passeur},
    2: {'titre': 'Le canot au cygne', 'texte': "cygne blanc aux ailes dorées, bordé peint et frise de pampre, coussins, tour des hauts bourgs sur la voile", 'fait': cygne},
    3: {'titre': "La barque d'os", 'texte': "bois flotté cousu de corde, côtes de baleine, crâne de bête de mer, voile à lattes d'os, verre et filets", 'fait': os_et_mer},
}}

SEULE = dict(marge=1.04, glisse=(0, 0.40, 0))
VUES = {'jeu': dict(ile='traversee', reste=11, plage=2, oeil=(-6.6, 2.9, 4.6), vise=(-0.1, 1.45, -0.55), champ=46),
        'aujourdhui': (560, [dict(decor='barque_jeu', cap=238, plongee=13, large=1.0), dict(ile='traversee', reste=11, plage=2, oeil=(-6.6, 2.9, 4.6), vise=(-0.1, 1.45, -0.55), champ=44, large=1.30)]),
        'rangs': [(820, [dict(SEULE, cap=238, plongee=13, large=1.0), dict(ile='traversee', reste=11, plage=2, oeil=(-6.6, 2.9, 4.6), vise=(-0.1, 1.45, -0.55), champ=44, large=1.30)]),
                  (560, [dict(cap=212, plongee=8, look=(0, 1.35, -2.75), half=0.98, large=1.0), dict(cap=18, plongee=50, look=(0, 0.30, -0.10), half=1.55, sans=('barque_voile',), large=1.25), dict(cap=318, plongee=10, look=(0, 1.10, 2.2), half=1.10, large=1.0)]),
                  (560, [dict(ile='traversee', reste=0, plage=7, oeil=(-5.4, 2.2, -6.4), vise=(0.0, 1.35, -0.6), champ=46, large=1.25), dict(ile='traversee', reste=16, plage=2, heure=21.4, oeil=(-6.2, 1.9, 5.0), vise=(0, 1.5, -0.4), champ=44, large=1.1)])]}


if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
