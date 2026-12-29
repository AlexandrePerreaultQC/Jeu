"""82. La charrette : deux roues, deux brancards vers +x (le devant), son plateau à la hauteur d'un genou.
python e82_charrette.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

RAYON, ESSIEU = 0.48, -0.30                                                                 # rayon des roues, place de l'essieu
AR, AV = -1.20, 0.56                                                                        # arrière et avant de la caisse


def chassis(b, rng, mat, tint, roue_, ecart=0.34, bout=1.30, leve=0.05, ferre=('forge', FER), sect=(0.066, 0.085), traverses=(-1.12, -0.62, 0.02, 0.50), large=0.90, essieu=True):
    """Deux brancards courbes, leurs traverses, l'essieu et ses deux roues. Rend la hauteur du plateau."""
    y0 = RAYON + 0.045
    top = y0 + sect[1]
    for s in (-1, 1):
        path = spline([(AR - 0.03, y0 + sect[1] / 2, s * ecart), (-0.4, y0 + sect[1] / 2, s * ecart), (AV, y0 + sect[1] / 2, s * ecart),
                       (0.95, y0 + sect[1] / 2 + leve * 0.45, s * (ecart + 0.035)), (bout, y0 + sect[1] / 2 + leve, s * (ecart + 0.02))], 14)
        poutre(b, mat, path, None, sect[0], sect[1], Y, tints(rng, tint, 0.05), 0.009, rng, 0.6, bouts=1, scale=[(1, 1), (1, 1), (1, 1), (0.86, 0.84), (0.72, 0.70)])
        d = unit(path[-1] - path[-2])
        m = vers(d, Y)
        fm, ft = ferre                                                                      # le bout ferré, son anneau
        w, h = sect[0] * 0.40, sect[1] * 0.40
        sweep(b, fm, [path[-1] - d * 0.075, path[-1] + d * 0.004, path[-1] + d * 0.012], np.array(((-w, -h), (-w, h), (w, h), (w, -h))), Y, ft, rng, scale=[(1.04, 1.04), (1, 1), (0.72, 0.72)])
        at = path[-1] - d * 0.13 + (0, -sect[1] * 0.42, 0)
        anneau(b, fm, at - (0, 0.020, 0), Z, 0.026, 0.0055, ft, 12, 5)
        del m
    for x in traverses:
        poutre(b, mat, (x, top - 0.030, -large / 2), (x, top - 0.030, large / 2), 0.070, 0.050, Y, tints(rng, np.asarray(teinte(tint)) * 0.9, 0.06), 0.006, rng, bouts=1)
    if essieu:
        poutre(b, mat, (ESSIEU, RAYON, -0.50), (ESSIEU, RAYON, 0.50), 0.095, 0.095, Y, np.asarray(teinte(tint)) * 0.85, 0.010, rng, bouts=None)
        for s in (-1, 1):
            tournage(b, ferre[0], [(0.032, 0.49), (0.032, 0.62)], (ESSIEU, RAYON, 0), (0, 0, s), 10, ferre[1])
            for w in (-1, 1):                                                               # les étriers qui serrent l'essieu contre le brancard
                bande(b, ferre[0], [(ESSIEU + w * 0.055, RAYON - 0.055, s * ecart), (ESSIEU + w * 0.055, top + 0.004, s * ecart)], (w, 0, 0), 0.030, 0.006, ferre[1])
        for s in (-1, 1):
            b.merge(roue_, (ESSIEU, RAYON, s * 0.62), yaw=0 if s > 0 else 180, roll=11 * s)
    return top


def bequille(b, rng, mat, tint, x, y, z=0.0, pied=0.10, large=0.050, ferre=('forge', FER)):
    """Le bâton qui tient les brancards quand le cheval est dételé."""
    a = np.array((x + pied, 0.012, z))
    poutre(b, mat, a, (x, y, z), large, large, Z, tint, 0.007, rng, 0.8, bouts=1, scale=[(0.8, 0.8), (1, 1)])
    tournage(b, ferre[0], [(large * 0.50, 0.0), (large * 0.56, 0.01), (large * 0.58, 0.05), (large * 0.52, 0.055)], a - (0, 0.010, 0), (-pied, y, 0), 8, ferre[1])


# --- 82.1 ----------------------------------------------------------------------------------------------------------

def charbonnier(e):
    b, rng = e.partie(), e.rng
    top = chassis(b, rng, 'chene', FUME, roue(RAYON, 0.064, 12, 0.070, (0.076, 0.25), 'chene', FUME, rng=rng), 0.34)
    cloison(b, 'chene', (AR, top + 0.024, 0.47), X, -Z, AV - AR, 0.94, 7, 0.024, np.asarray(FUME) * 0.95, rng, 0.004, sans=('dessous',))
    y0, haut, zc = top + 0.012, 0.335, 0.470
    epais = 0.022
    ranchers = (AR + 0.05, -0.62, -0.02, AV - 0.05)
    for s in (-1, 1):
        n = (0, 0, s)
        coin = (AR, y0, zc + epais) if s > 0 else (AV, y0, -zc - epais)
        u = X * s
        for k, (h, part) in enumerate(((0.115, None), (0.105, 'tresse'), (0.105, None))):   # trois planches ; celle du milieu est sculptée
            y = y0 + (0.002, 0.121, 0.230)[k]
            o = np.asarray(coin) + Y * (y - y0 + h / 2) + np.asarray(n) * rng.uniform(-0.001, 0.0015)
            planche(b, 'chene', o, o + u * (AV - AR), h - 0.004, epais, n, tints(rng, FUME, 0.09), 0.005, rng, bouts=1)
            if part:
                frise(b, 1, part, o + u * 0.004, o + u * (AV - AR - 0.004), n, 0.096, GRAVE[1], retrait=0.0015)
        for x in ranchers:                                                                  # montants, leurs brides et leurs clous
            a = np.array((x, y0 - 0.055, s * (zc + epais + 0.019)))
            poutre(b, 'chene', a, a + (0, haut + 0.115, s * 0.012), 0.050, 0.038, n, tints(rng, np.asarray(FUME) * 0.92, 0.05), 0.007, rng, 0.8, bouts=1, scale=[(1, 1), (0.84, 0.84)])
            for y in (y0 + 0.055, y0 + 0.285):
                bande(b, 'forge', [(x - 0.036, y, s * (zc + epais - 0.002)), (x - 0.027, y, s * (zc + epais + 0.040)), (x + 0.027, y, s * (zc + epais + 0.040)), (x + 0.036, y, s * (zc + epais - 0.002))],
                      [(-1, 0, s * 0.3), (-0.7, 0, s), (0.7, 0, s), (1, 0, s * 0.3)], 0.026, 0.005, FER)
                rivet(b, (x, y, s * (zc + epais + 0.045)), n, 0.0085)
        rail = [(AR - 0.03, y0 + haut + 0.022, s * (zc + epais / 2)), (AV - 0.02, y0 + haut + 0.022, s * (zc + epais / 2)), (AV + 0.075, y0 + haut + 0.040, s * (zc + epais / 2 + 0.004))]
        poutre(b, 'chene', spline(rail, 9), None, 0.052, 0.044, Y, np.asarray(FUME) * 1.05, 0.009, rng, 0.9, bouts=1)
        sculpture(b, 'dragon', 'chene', np.asarray(rail[-1]) - (0.022, 0.004, 0), (1, 0.16, 0), Y, 0.200, np.asarray(FUME) * 0.90, 1100, s < 0)
        yeux(b, np.asarray(rail[-1]) - (0.022, 0.004, 0), (1, 0.16, 0), Y, 0.200, (0.80, 0.30, 0.08))
        d = spline([(0.30, y0 + 0.02, s * (zc + epais + 0.030)), (0.62, top + 0.02, s * 0.44)], 5)
        bande(b, 'forge', d, (0.2, 0.4, s), 0.028, 0.006, FER)
    for x, s, nom in ((AV, 1, 'corbeau'), (AR, -1, 'corbeau')):                             # devant et derrière
        for k, h in enumerate((0.155, 0.155)):
            o = np.array((x, y0 + 0.004 + k * 0.158 + h / 2, zc * s))
            planche(b, 'chene', o, o - Z * s * zc * 2, h - 0.004, epais, X * s, tints(rng, FUME, 0.09), 0.005, rng)
        poutre(b, 'chene', (x - s * 0.012, y0 + haut + 0.022, zc), (x - s * 0.012, y0 + haut + 0.022, -zc), 0.044, 0.040, Y, np.asarray(FUME) * 1.05, 0.008, rng, 0.9)
        for z in (-0.26, 0.26):
            pts = [(x, y0 + 0.03, z), (x, y0 + haut - 0.02, z)]
            bande(b, 'forge', pts, X * s, 0.034, 0.005, FER, scale=[1.0, 0.8, 1.0])
            rivets(b, [(x + s * 0.005, y0 + q, z) for q in (0.055, 0.155, 0.205, 0.300)], X * s, 0.0085)
        signe(b, 1, 'betes', (x, y0 + 0.165, 0), X * s, 0.27, tint=(0.80, 0.80, 0.78))
    for s in (-1, 1):
        chaine(b, (AR - 0.012, y0 + haut + 0.02, s * 0.40), (AR - 0.02, top - 0.03, s * 0.36), 0.03, 0.036, 0.0045)
    bequille(b, rng, 'chene', FUME, 0.98, top - 0.03)
    poutre(b, 'chene', (0.98, top - 0.015, -0.40), (0.98, top - 0.015, 0.40), 0.052, 0.048, Y, FUME, 0.007, rng, bouts=1)
    seau(b, (0.24, top - 0.05, 0.12), rng=rng)

    # Le chargement : un tas de charbon, ses sacs, la pelle et la hache.
    c = e.partie('charge')
    base = top + 0.028
    tas_plat(c, 'roc', (-0.35, AV - 0.03), (-0.45, 0.45), base + 0.23, (0.20, 0.20, 0.215), rng, 0.24, (9, 9))
    for _ in range(120):
        x, z = rng.uniform(-0.36, AV - 0.05), rng.uniform(-0.43, 0.43)
        u, v = (x + 0.35) / (AV + 0.32), (z + 0.45) / 0.90
        y = base + 0.23 + 0.24 * min(np.sin(np.pi * np.clip(u, 0, 1)), 0.9) * min(np.sin(np.pi * v), 0.9)
        r = rng.uniform(0.022, 0.052)
        block(c, 'roc', (x, y + r * 0.2, z), (r * rng.uniform(1.4, 2.2), r * rng.uniform(0.8, 1.2), r * rng.uniform(1.0, 1.4)), np.array((0.27, 0.275, 0.30)) * rng.uniform(0.65, 1.5), turn(*rng.uniform(0, 360, 3)), r * 0.28, r * 0.14, rng, 0.15)
    gris = (0.60, 0.60, 0.61)
    c.merge(sac(0.185, 0.56, rng, tint=gris), (-0.98, base, 0.24), yaw=20, roll=3)
    c.merge(sac(0.185, 0.54, rng, tint=np.asarray(gris) * 0.86), (-0.99, base, -0.20), yaw=100, pitch=-3)
    c.merge(sac(0.170, 0.50, rng, tint=np.asarray(gris) * 1.10, ouvert=('roc', (0.24, 0.24, 0.26), 0.045)), (-0.62, base, 0.27), yaw=60)
    c.merge(sac(0.175, 0.52, rng, tint=np.asarray(gris) * 0.95), (-0.64, base + 0.02, -0.18), yaw=200, pitch=5, roll=-6)
    # la pelle, plantée dans le tas
    p0, p1 = np.array((0.16, base + 0.36, 0.05)), np.array((-0.38, base + 1.02, 0.30))
    d = unit(p1 - p0)
    tube(c, 'chene', [p0, (p0 + p1) / 2, p1], (0.015, 0.0165, 0.0155), 8, 5, tint=(0.82, 0.84, 0.88), rng=rng)
    poutre(c, 'chene', p1 - unit(np.cross(d, X)) * 0.06, p1 + unit(np.cross(d, X)) * 0.06, 0.028, 0.028, d, (0.82, 0.84, 0.88), 0.006, rng, 0.9)
    n = unit(np.cross(d, np.cross((0.3, 1, 0.5), d)))
    u, v = np.linspace(-1, 1, 5), np.linspace(0, 1, 5)
    U, W = np.meshgrid(u, v, indexing='ij')
    L_ = p0 - d * (W[..., None] * 0.26 - 0.03) + np.cross(d, n) * (U * 0.105 * (1 - 0.35 * W ** 3))[..., None] + n * (0.030 * U ** 2 - 0.012 * W)[..., None]
    sheet(c, 'fer', L_, 0.50)
    sheet(c, 'fer', L_[::-1] - n * 0.004, 0.42)
    # la hache, accrochée au flanc
    h0, h1 = np.array((-0.985, y0 - 0.215, zc + epais + 0.034)), np.array((-0.955, y0 + haut + 0.085, zc + epais + 0.040))
    tube(c, 'chene', spline([h0, h0 + (0.018, 0.05, 0), (h0 + h1) / 2 - (0.010, 0, 0), h1], 8), (0.021, 0.017, 0.015, 0.018), 8, flat=0.72, up=Z, tint=(0.80, 0.82, 0.86), rng=rng)
    fer_de_hache(c, h1 - (0, 0.050, 0), Y, X, Z, 0.165, rng)
    for y in (y0 + 0.055, y0 + 0.215):
        bande(c, 'basane', [(-1.025, y, zc + epais), (-1.005, y, zc + epais + 0.058), (-0.935, y, zc + epais + 0.058), (-0.915, y, zc + epais)], [(-1, 0, 0.4), (-0.6, 0, 1), (0.6, 0, 1), (1, 0, 0.4)], 0.030, 0.004, CUIR_NOIR)
        rivets(c, [(-1.034, y, zc + epais + 0.001), (-0.906, y, zc + epais + 0.001)], Z, 0.007)
    # une peau de loup sur le bord, une lanterne au crochet, un corbeau dessus
    zr = zc + epais / 2
    peau(c, [(AV - 0.62, y0 + haut + 0.10, -zr + 0.18), (AV - 0.36, y0 + haut + 0.075, -zr + 0.06), (AV - 0.05, y0 + haut + 0.058, -zr - 0.02)], [(0, 1, 0.25), (0, 1, 0.1), (0.1, 1, -0.2)], 0.20, (1.0, 1.0, 1.0), (0.55, 0.57, 0.62), rng=rng, tombe=1.1)
    f = np.array((AV - 0.05, y0 + haut + 0.03, zr))
    tube(c, 'forge', spline([f - (0, 0.30, -0.055), f + (0, 0.10, 0.045), f + (0.0, 0.52, 0.02), f + (0.04, 0.66, 0.03), f + (0.13, 0.67, 0.06), f + (0.17, 0.60, 0.07)], 14), (0.0095, 0.0075), 6, tint=FER_CLAIR)
    c.merge(lanterne(1, rng=rng), f + (0.17, 0.605, 0.07))
    sculpture(c, 'corbeau', 'forge', f + (0.035, 0.668, 0.03), (-0.9, 0, 0.45), Y, 0.17, (0.30, 0.31, 0.35))
    e.salir(0.30, 0.45)


# --- 82.2 ----------------------------------------------------------------------------------------------------------

def receveur(e):
    b, rng = e.partie(), e.rng
    rouge_ = (0.70, 0.185, 0.175)
    r_ = roue(RAYON, 0.060, 12, 0.066, (0.074, 0.25), 'chene', MIEL, OR, 'laiton', rng=rng)
    for mat, parts in r_.mats.items():                                                         # jantes peintes de rouge, rais de bois clair
        if mat == 'chene':
            for i, (v, f, uv, c, n) in enumerate(parts):
                if np.hypot(v[:, 0], v[:, 1]).min() > RAYON * 0.80:
                    parts[i] = (v, f, uv, np.clip(c / np.asarray(MIEL) * rouge_ * 1.15, 0, 1), n)
    top = chassis(b, rng, 'chene', MIEL, r_, 0.34, ferre=('laiton', OR), leve=0.07)
    cloison(b, 'chene', (AR, top + 0.024, 0.47), X, -Z, AV - AR, 0.94, 7, 0.024, np.asarray(MIEL) * 0.80, rng, 0.004, sans=('dessous',))
    y0, zc, haut = top + 0.010, 0.462, 0.235
    long = AV - AR
    galerie = 0.105

    def pan_peint(a, u, n, long, cases, emblemes):
        """Un côté : cadre de chêne miel, panneaux rouges en creux, leur filet doré, et une galerie de balustres au-dessus."""
        a, u, n = np.asarray(a, float), unit(u), unit(n)
        t = 0.034
        for y, h in ((0.026, 0.052), (haut - 0.022, 0.044)):
            planche(b, 'chene', a + Y * y + n * t, a + Y * y + n * t + u * long, h, t, n, tints(rng, MIEL, 0.05), 0.006, rng, use=0.7, bouts=1)
        w = 0.046
        xs = np.linspace(0, long, cases + 1)
        for i, x in enumerate(xs):
            x = np.clip(x, w / 2, long - w / 2)
            planche(b, 'chene', a + u * x + Y * 0.052 + n * (t + 0.001), a + u * x + Y * (haut - 0.044) + n * (t + 0.001), w, t, n, tints(rng, MIEL, 0.05), 0.006, rng, use=0.7)
            for y in (0.026, haut - 0.022):
                rivet(b, a + u * x + Y * y + n * t, n, 0.0085, 'laiton', OR)
        for i in range(cases):
            x0, x1 = xs[i] + w * (0.5 if i else 1.0) - 0.004, xs[i + 1] - w * (0.5 if i < cases - 1 else 1.0) + 0.004
            q = [a + u * x0 + Y * 0.050, a + u * x1 + Y * 0.050, a + u * x1 + Y * (haut - 0.042), a + u * x0 + Y * (haut - 0.042)]
            quad(b, 'chene', *(p + n * 0.016 for p in q), np.asarray(rouge_) * rng.uniform(0.92, 1.08) * 1.1)
            g = 0.016
            quad_cadre(b, 'laiton', [p + n * 0.0175 for p in q], u, g, 0.006, OR)
            if emblemes and emblemes[i]:
                signe(b, 2, emblemes[i], a + u * (x0 + x1) / 2 + Y * (haut + 0.006) / 2 + n * 0.0165, n, 0.125)
        planche(b, 'chene', a + Y * (haut + galerie + 0.012) + n * (t + 0.004) - u * 0.0, a + Y * (haut + galerie + 0.012) + n * (t + 0.004) + u * long, 0.030, t + 0.010, n, tints(rng, MIEL, 0.04), 0.008, rng, use=1.0, bouts=1)
        k = int(round(long / 0.108))
        for i in range(k):
            balustre(b, a + u * (long * (i + 0.5) / k) + n * (t / 2) + Y * (haut - 0.002), galerie, 0.0155, 'chene', tints(rng, MIEL, 0.06), rng)

    pan_peint((AR, y0, zc), X, Z, long, 4, ('soleil', 'tour', 'tour', 'soleil'))
    pan_peint((AV, y0, -zc), -X, -Z, long, 4, ('soleil', 'tour', 'tour', 'soleil'))
    pan_peint((AV - 0.034, y0, zc), -Z, X, 2 * zc, 2, ('cles', 'cles'))
    pan_peint((AR + 0.034, y0, -zc), Z, -X, 2 * zc, 2, ('balance', 'balance'))
    for x in (AR + 0.008, AV - 0.008):                                                          # quatre poteaux à pomme de laiton
        for s in (-1, 1):
            z = s * (zc + 0.024)
            poutre(b, 'chene', (x, top - 0.03, z), (x, y0 + haut + galerie + 0.045, z), 0.062, 0.062, X, tints(rng, MIEL, 0.04), 0.009, rng, 0.9)
            tournage(b, 'laiton', np.array([(0.040, 0.0), (0.042, 0.006), (0.030, 0.012), (0.015, 0.020), (0.018, 0.028), (0.031, 0.044), (0.034, 0.058), (0.026, 0.074), (0.009, 0.086), (0.006, 0.096), (0, 0.100)]), (x, y0 + haut + galerie + 0.044, z), cotes=12, tint=OR)
    bequille(b, rng, 'chene', MIEL, 0.98, top - 0.03, ferre=('laiton', OR))
    poutre(b, 'chene', (0.98, top - 0.015, -0.40), (0.98, top - 0.015, 0.40), 0.052, 0.048, Y, MIEL, 0.007, rng, bouts=1)
    seau(b, (0.24, top - 0.05, 0.12), tint=MIEL, ferre=('laiton', OR), rng=rng)

    c = e.partie('charge')
    base = top + 0.026
    for z in (-0.24, 0.24):                                                                     # deux futailles de vin sur leur berceau
        poutre(c, 'chene', (-0.36, base + 0.020, z), (0.50, base + 0.020, z), 0.050, 0.060, Y, np.asarray(MIEL) * 0.8, 0.006, rng, bouts=1)
    for x in (-0.15, 0.29):
        fut = tonneau(0.215, 0.70, 16, 'chene', tints(rng, (0.74, 0.74, 0.74), 0.05), 'laiton', rng, True, True)
        tournage(fut, 'laiton', [(0.016, 0), (0.016, 0.04), (0.011, 0.045), (0.011, 0.075), (0.017, 0.08), (0.017, 0.095), (0, 0.097)], (0, 0.70 - 0.03, 0.125), (0, 1, 0), 9, OR)
        signe(fut, 2, 'tour', (0, 0.70 - 0.026, -0.03), Y, 0.17, up=(0, 0, -1), tint=(0.46, 0.10, 0.07))
        c.merge(fut, matrix=np.stack([X, Z, -Y], 1), at=(x, base + 0.044 + 0.180, -0.35))
    c.merge(caisse(0.46, 0.21, 0.62, rng, 'chene', MIEL, 2, ferrure=('laiton', OR)), (-0.665, base, 0.02))
    coffret(c, (-0.66, base + 0.245, 0.10), 0.42, 0.27, 0.32, rng, yaw=12)
    for x, z, y, r in ((-1.02, 0.27, 0.10, 0.135), (-1.03, -0.05, 0.08, 0.135), (-1.00, -0.31, 0.08, 0.125), (-0.66, -0.23, 0.245, 0.105)):
        s_ = sac(r, r * 2.7, rng, tint=LIN)
        rivet(s_, (0, r * 2.19, r * 0.32), (0, 0.1, 1), 0.030, 'lisse', (0.62, 0.07, 0.05), 0.35, 10)
        c.merge(s_, (x, base + y, z), yaw=rng.uniform(-40, 40) - 60)
    rouleau_de_toile(c, (0.50, y0 + haut + galerie + 0.088, -0.62), (0.50, y0 + haut + galerie + 0.088, 0.58), 0.058, rng)
    f = np.array((AV - 0.008, y0 + haut + galerie, zc + 0.062))                                  # la hampe du fanion et sa lanterne
    tube(c, 'chene', [f - (0, 0.28, 0), f + (0, 0.86, 0)], (0.0145, 0.0115), 8, 4, tint=MIEL, rng=rng)
    for y in (-0.22, -0.02):
        anneau(c, 'laiton', f + (0, y, 0), Y, 0.017, 0.0055, OR, 12, 5)
    sculpture_pomme(c, f + (0, 0.86, 0), 0.030)
    fanion(c, f + (0, 0.82, 0), (-1, 0, 0.25), 0.46, 0.22, 2, 'tour', rng)
    tube(c, 'laiton', spline([f + (0, 0.42, 0), f + (0.06, 0.47, 0.03), f + (0.13, 0.46, 0.06), f + (0.155, 0.415, 0.07)], 8), 0.0055, 6, tint=OR)
    c.merge(lanterne(2, rng=rng), f + (0.155, 0.420, 0.07))
    e.salir(0.26, 0.35)


# --- 82.3 ----------------------------------------------------------------------------------------------------------

def pecheur(e):
    b, rng = e.partie(), e.rng
    r_ = roue(RAYON, 0.066, 10, 0.074, (0.080, 0.25), 'bois', (0.90, 0.90, 0.88), BRONZE, 'laiton', rng=rng, cloute=False)
    for k in range(5):                                                                            # jantes cousues de corde
        a = 2 * np.pi * k / 5 + 0.3
        q = RAYON - 0.012 - 0.037
        ligature(r_, (np.cos(a) * q, np.sin(a) * q, 0), (-np.sin(a), np.cos(a), 0), 0.03, 0.055, 0.0075, 0.92, (0.040, 0.034))
    for s in (-1, 1):
        tournage(r_, 'os', [(0.050, 0.0), (0.052, 0.010), (0.038, 0.030), (0.020, 0.040), (0, 0.043)], (0, 0, s * 0.125), (0, 0, s), 10, IVOIRE)
    top = chassis(b, rng, 'bois', (0.70, 0.68, 0.66), r_, 0.30, ferre=('laiton', BRONZE), sect=(0.070, 0.078), traverses=(-1.05, -0.62, 0.02, 0.42), large=0.70, leve=0.02)
    # la moitié avant d'une barque : S(t, f), t de l'étrave (0) à l'arrière (1), f du plat-bord (0) à la quille (1)
    quille, haut, large, etrave, arriere = top + 0.006, 0.385, 0.475, 0.86, AR

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = np.sin(np.clip(t * 1.32, 0, 1) * np.pi / 2) ** 0.82                                   # la largeur s'ouvre depuis l'étrave
        w = large * g * (1 - 0.08 * np.clip(t - 0.6, 0, 1))
        a = f * np.pi / 2
        x = etrave + (arriere - etrave) * t - 0.24 * f ** 1.6 * (1 - t) ** 2 * 1.2
        y = quille + haut * (1 - f) ** 1.05 * (1 + 0.55 * (1 - t) ** 2.4) + 0.10 * f ** 2 * (1 - t) ** 3
        return np.stack([x, y, w * (np.cos(a) ** 0.72)], -1)

    bois_, bleu, brai = (0.86, 0.90, 0.92), (0.27, 0.45, 0.56), (0.32, 0.34, 0.38)                  # bois nu, virure peinte, carène goudronnée
    bordage(b, 'bois', S, 6, (bleu, bois_, bois_, bois_, brai, brai), rng, 16, 0.016, 1.3, (0.64, 0.65, 0.65), f=(0.0, 0.97))
    t = np.linspace(0, 1, 15)
    for s in (-1, 1):                                                                             # le plat-bord, cloué de bronze
        g = S(t, 0 * t) * (1, 1, s) + (0, 0.010, 0)
        poutre(b, 'bois', g, None, 0.052, 0.030, Y, (0.86, 0.86, 0.84), 0.008, rng, 0.8, bouts=2)
        for q in (3, 5, 7, 9, 11, 13):
            rivet(b, g[q] + (0, 0.015, 0), Y, 0.0085, 'laiton', BRONZE)
    P = S(0 * t[:9], np.linspace(1, 0, 9))
    etr = np.vstack([P * (1, 1, 0) + (0.016, 0, 0), [(etrave + 0.030, quille + haut * 1.55 + 0.12, 0), (etrave + 0.022, quille + haut * 1.55 + 0.25, 0)]])
    poutre(b, 'bois', spline(etr, 13), None, 0.050, 0.075, X, (0.80, 0.79, 0.77), 0.010, rng, 0.8, bouts=2)
    sculpture(b, 'queue', 'os', etr[-1] - (0, 0.02, 0), (1, 0, 0), Y, 0.235, IVOIRE, 1100)
    ligature(b, etr[-1] - (0, 0.05, 0), Y, 0.03, 0.075, 0.0085, 0.95, (0.040, 0.029))
    # le tableau arrière : des planches de dérive entre deux membrures
    fs = np.linspace(0, 0.94, 7)
    R = S(1 + 0 * fs, fs)
    for k in range(4):
        y1, y2 = np.interp((k, k + 1), (0, 4), (R[-1, 1], R[0, 1]))
        z1 = np.interp((y1 + y2) / 2, R[::-1, 1], R[::-1, 2]) - 0.008
        planche(b, 'bois', (AR + 0.002, (y1 + y2) / 2, z1), (AR + 0.002, (y1 + y2) / 2, -z1), y2 - y1 - 0.004, 0.024, -X, tints(rng, (0.74, 0.73, 0.71), 0.08, 0.01), 0.005, rng, bouts=2)
    for s in (-1, 1):
        planche(b, 'bois', (AR - 0.014, R[-1, 1] + 0.01, s * 0.20), (AR - 0.014, R[0, 1] + 0.03, s * 0.24), 0.060, 0.026, -X, (0.62, 0.61, 0.60), 0.006, rng, bouts=2)
        for y in (0.08, 0.20, 0.32):
            rivet(b, (AR - 0.0145, quille + y, s * 0.215), -X, 0.009, 'laiton', BRONZE)
    signe(b, 3, 'poissons', (AR - 0.004, quille + 0.20, 0), -X, 0.24, tint=(0.90, 0.92, 0.90))
    for x in (-0.92, -0.42, 0.10):                                                                # varangues de baleine au-dedans et bancs
        tt = (x - etrave) / (arriere - etrave)
        fr = np.linspace(0.02, 0.9, 7)
        c = S(tt + 0 * fr, fr) - (0, -0.004, 0.022)
        for s in (-1, 1):
            tube(b, 'os', c * (1, 1, s), (0.014, 0.017, 0.019), 6, flat=0.7, tint=IVOIRE, rng=rng)
    for s in (-1, 1):                                                                             # la coque liée aux brancards
        for x in (-0.98, 0.33):
            ligature(b, (x, top - 0.040, s * 0.30), X, 0.03, 0.10, 0.011, 0.92, (0.040, 0.050))
    for x in (0.99,):
        poutre(b, 'bois', (x, top - 0.015, -0.38), (x, top - 0.015, 0.38), 0.052, 0.050, Y, (0.78, 0.77, 0.75), 0.010, rng, bouts=2)
        for s in (-1, 1):
            ligature(b, (x, top - 0.015, s * 0.325), X, 0.03, 0.05, 0.009, 0.95, (0.038, 0.040))
    bequille(b, rng, 'os', IVOIRE, 0.98, top - 0.035, ferre=('laiton', BRONZE))

    c = e.partie('charge')
    fond_ = quille + 0.05
    # l'arche de côtes de baleine et ses poissons qui sèchent
    for s in (-1, 1):
        a = spline([(-0.86, fond_ + 0.12, s * 0.375), (-0.88, fond_ + 0.42, s * 0.455), (-0.90, fond_ + 0.78, s * 0.40), (-0.92, fond_ + 1.02, s * 0.19), (-0.93, fond_ + 1.07, s * 0.015)], 13)
        tube(c, 'os', a, (0.030, 0.028, 0.025, 0.020, 0.014), 8, flat=0.72, up=-X, tint=IVOIRE, rng=rng)
        ligature(c, a[4], a[5] - a[3], 0.026, 0.07, 0.008, 0.95)
    ligature(c, (-0.93, fond_ + 1.075, 0), Z, 0.019, 0.075, 0.0085, 0.95)
    barre = np.array((-0.905, fond_ + 0.74, 0))
    tube(c, 'bois', [barre - (0, 0, 0.42), barre, barre + (0, 0, 0.42)], 0.014, 7, tint=(0.86, 0.85, 0.83), rng=rng)
    for k, z in enumerate((-0.28, -0.14, 0.0, 0.14, 0.28)):
        L_ = rng.uniform(0.27, 0.33)
        cord(c, [barre + (0, 0.015, z), barre + (0.015, -0.05, z)], 0.0045, 4, 0.9)
        poisson(c, barre + (0.012, -0.05 - L_ * 0.60, z), (rng.uniform(-0.05, 0.05), -1, rng.uniform(-0.05, 0.05)), (0.35, 0, 1) if k % 2 else (-0.35, 0, 1), L_, (0.74, 0.72, 0.68), (0.96, 0.92, 0.84), rng, 0.95)
    # deux paniers de harengs, une nasse, des filets par-dessus bord, des avirons, une bouée
    for x, z, r in ((-0.62, 0.17, 0.185), (-0.60, -0.20, 0.165)):
        p = panier(r, 0.24, rng, 1.14, False, (0.92, 0.90, 0.86))
        nappe(p, 'poisson', r * 0.90, 0.19, (0.72, 0.80, 0.86), rng, 0.05)
        for k in range(13):
            a, q = rng.uniform(0, 6.28), r * 0.62 * rng.random() ** 0.5
            poisson(p, (np.sin(a) * q, 0.245 + 0.030 * (1 - q / r) + 0.012 * (k % 3), np.cos(a) * q), (np.cos(a * 3 + k), rng.uniform(-0.15, 0.25), np.sin(a * 3 + k)), (rng.uniform(-0.8, 0.8), 0.7, rng.uniform(-0.8, 0.8)),
                    rng.uniform(0.16, 0.21), (0.58, 0.72, 0.80), (1.0, 1.0, 1.0), rng, 1.0, 0.02)
        c.merge(p, (x, fond_ + 0.05, z))
    nasse(c, (-0.16, fond_ + 0.06, -0.13), 0.40, 0.17, rng, yaw=70)
    xs = np.linspace(-0.40, 0.40, 13)                                                             # le filet retombe sur le flanc
    tt = (xs - etrave) / (arriere - etrave)
    lignes = []
    for q in np.linspace(0, 1, 9):
        if q < 0.45:
            g = S(tt, 0 * tt)
            lignes.append(g + np.stack([0 * xs, 0.055 - 0.10 * (0.45 - q) + 0.02 * np.sin(xs * 22), -(0.45 - q) * 0.62 + 0 * xs], 1))
        else:
            f_ = (q - 0.45) / 0.55 * 0.44 * (1 + 0.22 * np.sin(xs * 9))
            g = S(tt, f_)
            lignes.append(g + np.stack([0 * xs, 0.030 * (1 - q) + 0 * xs, 0.034 + 0.016 * np.sin(xs * 26 + q * 4)], 1))
    N_ = np.stack(lignes, 1)
    sheet(c, 'filet', N_, (0.55, 0.62, 0.58))
    sheet(c, 'filet', N_ + (0.012, 0.010, 0.006), (0.40, 0.46, 0.44))
    cord(c, N_[:, -1], 0.0085, 5, 0.85)
    for i in (1, 4, 7, 10):
        boule(c, 'bois', N_[i, -1] + (0, -0.006, 0.012), 0.032, tints(rng, (0.82, 0.70, 0.56), 0.1), 8, 5, 0.8, X)
    for k, z in enumerate((0.03, -0.05)):
        aviron(c, (-1.27, fond_ + 0.36 + 0.03 * k, -0.26 + z), (0.98, fond_ + 0.42 + 0.03 * k, -0.30 + z * 1.4), rng)
    p = S(np.array(0.32), np.array(0.0)) + (0, 0.02, 0.018)                                       # la glène de corde et la bouée au flanc
    for k in range(4):
        a = np.linspace(0, 2 * np.pi, 17)
        r = 0.110 + 0.010 * (k % 2)
        cord(c, np.stack([np.sin(a) * r * 0.72, np.cos(a) * r - 0.115, 0.012 * k + 0.005 * np.sin(a * 3)], 1) + p + (0.02, 0, 0.004), 0.0085, 5, 0.95 - 0.05 * k)
    f = etr[-1] + (0.0, -0.055, 0)
    tube(c, 'laiton', spline([f, f + (0.05, 0.045, 0.04), f + (0.115, 0.045, 0.08), f + (0.135, 0.005, 0.095)], 8), 0.0065, 6, tint=BRONZE)
    c.merge(lanterne(3, 1.15, rng), f + (0.135, 0.010, 0.095))
    e.salir(0.28, 0.35, (0.66, 0.60, 0.52))


CHOIX = {'numero': 82, 'element': 'La charrette', 'boite': (2.6, 1.2, 1.4), 'choix': {
    1: {'titre': 'La charrette du charbonnier', 'texte': "chêne noirci et ferré, entrelacs, têtes de dragon, charbon et sacs gris, corbeau sur la lanterne", 'fait': charbonnier},
    2: {'titre': 'Le chariot du receveur', 'texte': "panneaux rouges à la tour dorée, balustres, roues à jantes peintes, futailles, coffre du péage", 'fait': receveur},
    3: {'titre': 'La carriole du pêcheur', 'texte': "l'avant d'une barque sur deux roues, arche en côtes de baleine, harengs, filets, flotteur de verre", 'fait': pecheur}}}

VUES = {'jeu': {'decor': 'cart'}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (640, [{'cap': 28, 'plongee': 14, 'marge': 1.04, 'large': 1.0}, {'scene': 1, 'cap': -24, 'plongee': 8, 'look': [0.10, 0.90, 0], 'half': 1.13, 'gens': [['villager', 1.52, 0.30, -100, 4, '']], 'large': 1.0}]),
    (460, [{'cap': 62, 'plongee': 10, 'look': [0.45, 0.85, 0.35], 'half': 0.44, 'large': 1.0}, {'cap': 14, 'plongee': 26, 'look': [-0.25, 0.95, 0.15], 'half': 0.46, 'large': 1.0},
           {'cap': -148, 'plongee': 16, 'marge': 1.06, 'large': 1.0}, {'scene': 1, 'nuit': 1, 'cap': 40, 'plongee': 6, 'look': [0.25, 0.85, 0], 'half': 0.95, 'large': 1.0}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
