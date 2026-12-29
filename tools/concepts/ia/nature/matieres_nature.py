"""Les images de la nature proposée : rameaux de feuilles et d'aiguilles découpés, écorces, mousse, herbes. python matieres_nature.py <dossier> [noms]
Tout est peint par code : une feuille est un contour, deux moitiés de tons différents, une nervure ; un rameau, des tiges qui en portent."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village')]

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
from scipy import ndimage  # noqa: E402

import matieres_village as V  # noqa: E402
from matieres_village import M  # noqa: E402
from matieres import N, fbm, lichens, mix, noise, step, times, worley  # noqa: E402

CUT = dict(leaf=(0.18, 0.22, 0.08), cut=0.42)                                                              # leaf : la lumière qui passe au travers
M.TILE.update(chenaie=(1.0, 1.0), feuillu=(1.0, 1.0), aiguille=(1.0, 1.0), ecorce1=(2.0, 1.0), ecorce2=(1.6, 1.0), ecorce3=(1.6, 0.8), mousse=(0.8, 1.0), lierre=(1.0, 1.0), palmes=(1.0, 1.0), eventail=(1.0, 1.0), stipe=(0.8, 1.0), baies=(1.0, 1.0), broussaille=(1.0, 1.0), tapis=(0.9, 0.9), fleurs=(1.0, 1.0), schiste=(1.5, 1.5), granit=(1.6, 1.6), moisson=(1.0, 1.0))
M.PAINTS.update(chenaie=CUT, feuillu=CUT, aiguille=CUT, lierre=CUT, ecorce1=dict(rough=0.95, spec=0.15, bump=1.2), ecorce2=dict(rough=0.92, spec=0.15, bump=1.1),
                ecorce3=dict(rough=0.80, spec=0.25, bump=0.8), mousse=dict(rough=1.0, spec=0.05, cut=0.45, bump=1.0), palmes=CUT, eventail=CUT, stipe=dict(rough=0.92, spec=0.15, bump=1.1), baies=CUT, broussaille=CUT, fleurs=CUT, tapis=dict(rough=1.0, spec=0.05, bump=1.0),
                schiste=dict(rough=0.80, spec=0.30, bump=1.1), granit=dict(rough=0.92, spec=0.20, bump=1.0), moisson=dict(leaf=(0.10, 0.09, 0.05), cut=0.40))


# --- Feuilles ------------------------------------------------------------------------------------------------------------

def contour(sorte, n=46):
    """Le contour d'une feuille : le pétiole en (0, 0), la pointe vers (0, 1). Rend le côté droit de bas en haut ; le gauche en est le miroir."""
    s = np.linspace(0, 1, n)
    if sorte == 'chene':                                                                                 # quatre lobes arrondis par côté
        env = np.sin(np.pi * s ** 1.25) ** 0.7
        w = 0.33 * env * (0.62 + 0.42 * np.abs(np.sin(np.pi * 4.0 * s - 0.55)) ** 0.7) * (s < 0.995)
    elif sorte == 'houx':                                                                                # petite feuille coriace, ondulée
        w = 0.27 * np.sin(np.pi * s ** 0.9) ** 0.8 * (1 + 0.16 * np.sin(2 * np.pi * 5 * s))
    elif sorte == 'saule':
        w = 0.13 * np.sin(np.pi * s ** 0.85) ** 0.9
    elif sorte == 'ronce':                                                                              # foliole dentée, large
        w = 0.33 * np.sin(np.pi * s ** 0.80) ** 0.75 * (1 + 0.10 * (((s * 11) % 1) - 0.5))
    elif sorte == 'noisetier':
        w = 0.36 * np.interp(s, (0, 0.05, 0.16, 0.36, 0.58, 0.78, 0.90, 1.0), (0, 0.42, 0.80, 0.98, 1.0, 0.66, 0.24, 0)) * (1 + 0.07 * (((s * 13) % 1) - 0.5))
    elif sorte == 'bouleau':
        w = 0.36 * np.interp(s, (0, 0.10, 0.28, 0.6, 1.0), (0, 0.62, 1.0, 0.62, 0)) * (1 + 0.10 * np.sign(np.sin(2 * np.pi * 9 * s)))
    elif sorte == 'pomme':
        w = 0.30 * np.sin(np.pi * s ** 0.85) ** 0.7 * (1 + 0.03 * np.sin(2 * np.pi * 14 * s))
    elif sorte == 'erable':                                                                              # palmée : cinq pointes
        a = np.radians(np.array([-90, -52, -8, 14, 34, 52, 66, 78, 90]))
        r = np.array([0.02, 0.26, 0.56, 0.30, 0.72, 0.40, 0.50, 0.42, 0.86])
        p = np.stack([np.cos(a) * r * 0.86, 0.16 + np.sin(a) * r], 1)
        p[0] = (0.0, 0.10)
        p[-1] = (0.0, 1.0)
        return p
    else:
        raise KeyError(sorte)
    return np.stack([w, s], 1)


class Peintre:
    """Une image découpée où l'on pose des feuilles du fond vers l'avant ; chacune ombre celles du dessous."""

    def __init__(self, large, haut):
        self.rgb = Image.new('RGB', (large, haut))
        self.a = Image.new('L', (large, haut))
        self.dr, self.da = ImageDraw.Draw(self.rgb), ImageDraw.Draw(self.a)

    def ombre(self, poly, flou, fort, dec=(0, 0)):
        p = np.asarray(poly, float) + dec
        lo = np.floor(p.min(0) - 3 * flou).astype(int)
        hi = np.ceil(p.max(0) + 3 * flou).astype(int)
        if (hi - lo).min() < 2:
            return
        m = Image.new('L', tuple(hi - lo))
        ImageDraw.Draw(m).polygon([tuple(q) for q in p - lo], fill=int(255 * fort))
        self.rgb.paste((10, 14, 8), tuple(lo), m.filter(ImageFilter.GaussianBlur(flou)))

    def poly(self, pts, ton):
        q = [tuple(x) for x in pts]
        self.dr.polygon(q, fill=tuple(int(v) for v in np.clip(ton, 0, 1) * 255))
        self.da.polygon(q, fill=255)

    def trait(self, a, b, large, ton, alpha=True):
        w = max(1, int(round(large)))
        self.dr.line((tuple(a), tuple(b)), fill=tuple(int(v) for v in np.clip(ton, 0, 1) * 255), width=w)
        if alpha:
            self.da.line((tuple(a), tuple(b)), fill=255, width=w)

    def feuille(self, at, cap, long, sorte, ton, rng, penche=1.0, pli=0.0, ombre=0.42, nervures=4, relief=1.0):
        """at : le pétiole, en pixels ; cap : l'angle vers la pointe ; penche : raccourci dû à la perspective ; pli : une moitié plus étroite."""
        c = contour(sorte)
        d = np.array((math.cos(cap), math.sin(cap)))
        n = np.array((-d[1], d[0]))
        droite = c[:, :1] * n * (1 - pli) + c[:, 1:] * d * penche
        gauche = -c[:, :1] * n * (1 + pli) + c[:, 1:] * d * penche
        arque = rng.uniform(-0.10, 0.10)
        bend = (c[:, 1:] ** 2) * n * arque
        droite, gauche = (at + (q + bend) * long for q in (droite, gauche))
        tout = np.vstack([droite, gauche[::-1]])
        if ombre:
            self.ombre(tout, long * 0.055 + 1, ombre, (long * 0.03, long * 0.07))
        ton = np.asarray(ton, float)
        up = -n[1]                                                                                     # la moitié tournée vers le ciel est plus claire
        self.poly(droite if up < 0 else gauche, ton * (1 - 0.16 * relief))
        self.poly(np.vstack([droite[:1], droite]) if up >= 0 else np.vstack([gauche[:1], gauche]), ton * (1 + 0.12 * relief))
        mid = at + (c[:, 1:] * d * penche + bend) * long
        for q in range(1, nervures + 1):
            i = int(len(c) * (0.10 + 0.72 * q / (nervures + 1)))
            j = min(i + int(len(c) * 0.13), len(c) - 1)
            for side in (droite, gauche):
                self.trait(mid[i], mid[j] + (side[j] - mid[j]) * 0.78, long * 0.010, ton * 0.93, False)
        self.trait(mid[0], mid[-2], max(long * 0.022, 1), ton * 1.26, False)

    def image(self, taille):
        """Réduit, puis étale la couleur sous le vide : les bords découpés ne bavent pas."""
        rgb = np.asarray(self.rgb.resize(taille, Image.LANCZOS), float) / 255
        a = np.asarray(self.a.resize(taille, Image.LANCZOS), float) / 255
        near = ndimage.distance_transform_edt(a < 0.5, return_distances=False, return_indices=True)
        return np.concatenate([rgb[near[0], near[1]], a[..., None]], -1)


def rameau(p, case, sorte, rng, tons, long, brins=9, feuilles=8, ouvert=62, bois=(0.33, 0.27, 0.21), devant=16, haut=0.94, relief=1.0):
    """Un rameau dans une case (x0, y0, x1, y1) : son pied en bas au milieu, ses tiges en éventail, les plus lointaines d'abord."""
    x0, y0, x1, y1 = case
    W, H = x1 - x0, y1 - y0
    pied = np.array((x0 + W / 2, y1 - H * 0.015))
    at = lambda q: np.array((np.clip(q[0], x0 + long * 0.35, x1 - long * 0.35), np.clip(q[1], y0 + long * 0.35, y1 - 2)))
    ordre = rng.permutation(brins)
    axe = [pied, pied + (rng.uniform(-0.03, 0.03) * W, -H * 0.30), pied + (rng.uniform(-0.06, 0.06) * W, -H * 0.62)]
    for k, q in enumerate(ordre):
        t = k / max(brins - 1, 1)                                                                       # 0 : au fond, 1 : devant
        f = (q + 0.5) / brins * 2 - 1
        a = math.radians(-90 + f * ouvert * 1.5 + rng.uniform(-6, 6))
        s = 1 - 0.55 * abs(f)
        dep = np.asarray(axe[0]) + (np.asarray(axe[2]) - axe[0]) * (0.18 + 0.66 * s * rng.uniform(0.7, 1.0))
        L = H * haut * (0.62 - 0.26 * abs(f)) * rng.uniform(0.85, 1.08)
        if abs(f) > 0.75:
            L *= 0.86
        d = np.array((math.cos(a), math.sin(a)))
        n = np.array((-d[1], d[0]))
        courbe = rng.uniform(-0.16, 0.16)
        pt = lambda u: dep + d * L * u + n * L * courbe * u * u + np.array((0, 0.10 * L * u * u * abs(f)))
        us = np.linspace(0, 1, 9)
        for u, w in zip(us[:-1], us[1:]):
            p.trait(at(pt(u)), at(pt(w)), long * 0.075 * (1.25 - u), np.asarray(bois) * (0.6 + 0.6 * t))
        for j in range(feuilles):
            u = 0.16 + 0.84 * (j + rng.uniform(-0.25, 0.25)) / (feuilles - 1)
            side = -1 if j % 2 else 1
            la = a + side * math.radians(rng.uniform(28, 74)) * (1 - 0.72 * (u > 0.93)) + 2 * courbe * u
            ton = np.asarray(tons[rng.integers(len(tons))]) * (0.56 + 0.50 * t) * rng.uniform(0.88, 1.12)
            p.feuille(at(pt(min(u, 1.0))), la, long * rng.uniform(0.78, 1.14) * (0.80 + 0.2 * u), sorte, ton, rng, rng.uniform(0.62, 1.0), rng.uniform(-0.35, 0.35), relief=relief)
    for a, b in zip(axe[:-1], axe[1:]):
        p.trait(a, b, long * 0.12, np.asarray(bois) * 0.8)
    for _ in range(devant):                                                                              # quelques feuilles de face, au milieu
        q = pied + np.array((rng.normal(0, 0.15) * W, -H * rng.uniform(0.18, 0.70)))
        ton = np.asarray(tons[rng.integers(len(tons))]) * rng.uniform(0.95, 1.18)
        p.feuille(at(q), rng.uniform(-math.pi, 0) + rng.uniform(-0.4, 0.4), long * rng.uniform(0.8, 1.1), sorte, ton, rng, rng.uniform(0.7, 1.0), rng.uniform(-0.3, 0.3), relief=relief)


def _quatre(peindre, cote=1024, sur=2):
    G = cote * sur
    p = Peintre(G, G)
    m = 10 * sur
    for q in range(4):
        x, y = (q % 2) * G / 2, (q // 2) * G / 2
        peindre(p, q, (x + m, y + m, x + G / 2 - m, y + G / 2 - m), sur)
    return p.image((cote, cote)), None, 0


VERTS = [(0.47, 0.52, 0.29), (0.53, 0.57, 0.32), (0.41, 0.48, 0.28), (0.59, 0.60, 0.34), (0.45, 0.52, 0.34)]
SAUGES = [(0.46, 0.53, 0.38), (0.53, 0.59, 0.45), (0.40, 0.48, 0.35), (0.60, 0.65, 0.52)]


def chenaie():
    """Quatre rameaux de chêne."""
    rng = np.random.default_rng(1201)
    return _quatre(lambda p, q, c, sur: rameau(p, c, 'chene', rng, VERTS, 62 * sur, (12, 11, 13, 12)[q], (8, 9, 8, 8)[q], (64, 58, 68, 60)[q], devant=(24, 20, 26, 22)[q]))


def feuillu():
    """Quatre rameaux : houx ou olivier de mer, bouleau, pommier, érable."""
    rng = np.random.default_rng(1207)

    def peindre(p, q, c, sur):
        if q == 0:
            rameau(p, c, 'houx', rng, SAUGES, 40 * sur, 12, 12, 64, devant=34)
        elif q == 1:
            rameau(p, c, 'bouleau', rng, [(0.74, 0.74, 0.42), (0.82, 0.80, 0.48), (0.66, 0.68, 0.40)], 42 * sur, 11, 11, 60, (0.24, 0.20, 0.18), 26)
        elif q == 2:
            rameau(p, c, 'pomme', rng, VERTS, 52 * sur, 10, 9, 62, devant=20)
        else:
            rameau(p, c, 'erable', rng, [(0.74, 0.64, 0.42), (0.82, 0.70, 0.46), (0.66, 0.58, 0.38)], 74 * sur, 8, 6, 60, devant=12)
    return _quatre(peindre)


def aiguille():
    """Quatre branches de conifère : plate de sapin, retombante d'épicéa, bouquet de pin, rameau sec à cônes."""
    rng = np.random.default_rng(1213)
    tons = [(0.27, 0.37, 0.27), (0.32, 0.42, 0.30), (0.22, 0.32, 0.25), (0.38, 0.47, 0.33)]

    def epine(p, a, cap, L, w, ton):
        d = np.array((math.cos(cap), math.sin(cap)))
        p.trait(a, a + d * L * 0.6, w, ton * 0.85)
        p.trait(a + d * L * 0.55, a + d * L, max(w - 1, 1), ton * 1.18)

    def brosse(p, pts, L, w, serre, t, angle=(38, 62), bois=(0.34, 0.25, 0.19), secs=False):
        """Une tige garnie d'aiguilles des deux côtés, puis dessus."""
        pts = np.asarray(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        n = int(s[-1] / serre)
        for a, b in zip(pts[:-1], pts[1:]):
            p.trait(a, b, w * 2.2, np.asarray(bois) * (0.6 + 0.5 * t))
        for j in range(n):
            u = s[-1] * j / n
            q = np.array([np.interp(u, s, pts[:, i]) for i in (0, 1)])
            i = min(np.searchsorted(s, u, 'right'), len(pts) - 1)
            cap = math.atan2(*(pts[i] - pts[i - 1])[::-1])
            fin = 0.55 + 0.45 * min(1, (s[-1] - u) / (L * 1.4))
            for side in (-1, 1):
                ton = np.asarray(tons[rng.integers(4)]) * (0.55 + 0.55 * t) * rng.uniform(0.82, 1.18)
                if secs and rng.random() < 0.55:
                    continue
                epine(p, q, cap + side * math.radians(rng.uniform(*angle)), L * fin * rng.uniform(0.8, 1.1), w, ton)
        epine(p, pts[-1], cap, L * 0.6, w, np.asarray(tons[3]) * (0.6 + 0.5 * t))

    def peindre(p, q, c, sur):
        x0, y0, x1, y1 = c
        W, H = x1 - x0, y1 - y0
        pied = np.array((x0 + W / 2, y1))
        if q in (0, 1):                                                                                  # une palme : un axe, des rameaux de plus en plus courts
            bout = np.array((x0 + W * (0.5 + 0.03 * (q == 0)), y0 + H * 0.05))
            rows = 11
            for k in list(range(rows)):
                u = 0.06 + 0.86 * k / rows
                for side in ((-1, 1) if k % 2 else (1, -1)):
                    a = pied + (bout - pied) * (u + rng.uniform(-0.02, 0.02))
                    L = W * 0.46 * (1 - u) ** 0.62 * rng.uniform(0.86, 1.05) * (0.72 if k == 0 else 1)
                    way = np.array((side * math.cos(math.radians(38)), -math.sin(math.radians(38))))
                    tombe = (0.10 if q == 0 else 0.42)
                    pts = [a + way * L * v + np.array((0, tombe * L * v * v)) for v in np.linspace(0, 1, 6)]
                    brosse(p, pts, (17 if q == 0 else 20) * sur, 1.6 * sur, 3.0 * sur, 0.25 + 0.6 * (k / rows))
                    for v in (0.35, 0.62):                                                              # des brindilles de second rang
                        o = np.asarray(pts[int(v * 5)])
                        m = np.array((side * math.cos(math.radians(74)), -math.sin(math.radians(74))))
                        brosse(p, [o + m * L * 0.34 * z + np.array((0, tombe * 0.3 * L * z * z)) for z in np.linspace(0, 1, 4)], 15 * sur, 1.5 * sur, 3.2 * sur, 0.35 + 0.6 * (k / rows))
            brosse(p, [pied + (bout - pied) * v for v in np.linspace(0, 1, 7)], 18 * sur, 1.7 * sur, 2.8 * sur, 0.95)
        elif q == 2:                                                                                     # le pin : des pinceaux de longues aiguilles
            for k in range(17):
                t = k / 16
                a = math.radians(-90 + rng.uniform(-70, 70) * (1 - 0.3 * t))
                o = pied + np.array((math.cos(a) * W * 0.38, math.sin(a) * H * 0.70)) * rng.uniform(0.35, 1.0) ** 0.6
                p.trait(pied + (o - pied) * 0.1, o, 5 * sur, np.array((0.36, 0.27, 0.20)) * (0.6 + 0.5 * t))
                for _ in range(100):
                    b = a + rng.normal(0, 0.95)
                    ton = np.asarray(tons[rng.integers(4)]) * (0.55 + 0.6 * t) * rng.uniform(0.8, 1.2)
                    z = np.clip(o + np.array((math.cos(b), math.sin(b))) * 60 * sur * rng.uniform(0.7, 1.05), (x0 + 2, y0 + 2), (x1 - 2, y1 - 2))
                    p.trait(o, (o + z) / 2, 1.7 * sur, ton * 0.85)
                    p.trait((o + z) / 2, z, 1.3 * sur, ton * 1.15)
        else:                                                                                            # le bois mort : brindilles nues, lichen, deux cônes
            for k in range(9):
                f = (k + 0.5) / 9 * 2 - 1
                a = math.radians(-90 + f * 58 + rng.uniform(-8, 8))
                L = H * (0.86 - 0.34 * abs(f))
                pts = [pied + np.array((math.cos(a), math.sin(a))) * L * v + rng.normal(0, 5 * sur, 2) * v for v in np.linspace(0, 1, 6)]
                for i, (g, h) in enumerate(zip(pts[:-1], pts[1:])):
                    p.trait(g, h, (5.5 - i * 0.9) * sur, np.array((0.42, 0.36, 0.31)) * rng.uniform(0.8, 1.15))
                    for side in (-1, 1):
                        e = h + np.array((math.cos(a + side * 0.8), math.sin(a + side * 0.8))) * L * 0.16 * rng.uniform(0.5, 1.1)
                        p.trait(h, e, 2.0 * sur, np.array((0.40, 0.34, 0.29)))
                    if rng.random() < 0.5:
                        for _ in range(16):
                            z = h + rng.normal(0, 9 * sur, 2)
                            p.trait(h, z, 1.5 * sur, np.array((0.58, 0.63, 0.50)) * rng.uniform(0.8, 1.1))
    return _quatre(peindre)


# --- Écorces et mousse -----------------------------------------------------------------------------------------------------

def _grandes(c, h, m):
    return c, h, m


def ecorce1():
    """Vieux chêne : crêtes longues, crevasses profondes, lichen gris. La longueur du tronc suit la largeur de l'image."""
    warp = (0.030 * fbm(4, 6, 1221, 4), 0.022 * fbm(5, 5, 1223, 4))
    r1 = np.abs(fbm(3, 24, 1225, 4, 0.50, warp=warp))
    r2 = np.abs(fbm(8, 46, 1227, 3, 0.55, warp=warp))
    crack = 1 - step(0.0, 0.15, r1)
    fine = 1 - step(0.0, 0.12, r2)
    cross = step(0.32, 0.55, noise(26, 9, 1229, warp=warp)) * (1 - crack)
    g = noise(120, 180, 1231)
    h = 0.75 - 0.62 * crack - 0.24 * fine - 0.18 * cross + 0.05 * g + 0.10 * fbm(6, 9, 1233, 3)
    c = mix((0.215, 0.185, 0.16), (0.60, 0.56, 0.50), step(0.10, 0.85, h))
    c = mix(c, (0.50, 0.41, 0.33), 0.35 * step(0.0, 0.5, fbm(5, 7, 1235, 3)))
    return lichens(times(c, 1 + 0.12 * g), 1237, 1.0), h, 0.034


def ecorce2():
    """Conifère : longues plaques qui se soulèvent en écailles minces, brun roux dans les joints, gris au dehors."""
    warp = (0.050 * fbm(6, 9, 1241, 4), 0.022 * fbm(8, 9, 1243, 4))
    edge, d, who, (ox, oy) = worley(6, 24, 1245, 1.0, warp=warp)
    edge2, d2, who2, (ox2, oy2) = worley(15, 46, 1246, 1.0, warp=warp)
    crack = 1 - step(0.0, 0.17, np.abs(fbm(3, 19, 1255, 4, 0.55, warp=warp)))
    g = noise(150, 210, 1247)
    big = fbm(4, 5, 1249, 4)
    h = 0.42 + 0.20 * step(0.0, 0.22, edge) + 0.13 * step(0.0, 0.25, edge2) + 0.16 * (who - 0.5) + 0.12 * (who2 - 0.5) + 0.16 * ox2 - 0.42 * crack + 0.05 * g + 0.08 * big
    c = mix((0.25, 0.165, 0.12), (0.62, 0.53, 0.46), step(0.12, 0.80, h))
    c = mix(c, (0.64, 0.42, 0.29), 0.42 * step(0.55, 0.85, who2) * step(0.35, 0.6, h))
    return lichens(times(c, 1 + 0.12 * g), 1251, 0.8), h, 0.022


def ecorce3():
    """Bouleau, hêtre : peau pâle et lisse, lenticelles en travers, quelques crevasses noires."""
    big, g = fbm(4, 4, 1261, 4), noise(170, 170, 1263)
    lent = step(0.42, 0.60, noise(90, 14, 1265)) * step(-0.1, 0.3, noise(12, 5, 1267))
    ragged = step(0.42, 0.66, fbm(8, 5, 1269, 4) + 0.10 * noise(60, 30, 1271))
    peel = step(0.30, 0.45, noise(26, 3, 1273)) * step(0.0, 0.5, noise(6, 4, 1275))
    h = 0.6 + 0.10 * big - 0.25 * lent - 0.55 * ragged + 0.12 * peel + 0.02 * g
    c = mix((0.76, 0.74, 0.70), (0.97, 0.96, 0.92), step(-0.4, 0.4, big))
    c = mix(c, (0.80, 0.66, 0.54), 0.45 * peel)
    c = mix(c, (0.22, 0.20, 0.19), np.clip(0.72 * lent + 0.95 * ragged, 0, 1))
    return times(c, 1 + 0.05 * g), h, 0.008


def mousse():
    """Une bande de mousse : elle se répète le long de l'image ; ses bords, en haut et en bas, sont rongés."""
    big, mid, fine = fbm(5, 6, 1281, 4), fbm(18, 22, 1283, 3), noise(150, 190, 1285)
    y = np.linspace(-1, 1, N)[:, None]
    a = step(0.0, 0.16, 0.92 - np.abs(y) - 0.42 * (0.5 - 0.9 * fbm(7, 5, 1287, 4)) + 0.10 * mid)
    h = 0.5 + 0.35 * big + 0.35 * mid + 0.12 * fine
    c = mix((0.16, 0.20, 0.085), (0.52, 0.56, 0.25), step(0.1, 0.95, h))
    c = mix(c, (0.62, 0.58, 0.30), 0.35 * step(0.25, 0.6, mid + 0.3 * fine))
    c = times(c, 1 + 0.22 * fine)
    return np.concatenate([np.clip(c, 0, 1), a[..., None]], -1), h, 0.020


def lierre():
    """Barbe de lichen et de mousse qui pend (deux cases), lierre grimpant (deux cases)."""
    rng = np.random.default_rng(1291)

    def peindre(p, q, c, sur):
        x0, y0, x1, y1 = c
        W, H = x1 - x0, y1 - y0
        if q < 2:                                                                                       # ici le pied est en haut : ça pend
            base = [(0.50, 0.56, 0.42), (0.58, 0.63, 0.50), (0.42, 0.48, 0.36)] if q == 0 else [(0.34, 0.41, 0.18), (0.42, 0.48, 0.22), (0.28, 0.34, 0.15)]
            for k in range(330):
                t = k / 330
                f = rng.uniform(-1, 1)
                a = np.array((x0 + W * (0.5 + 0.46 * f), y0 + H * rng.uniform(0.0, 0.10)))
                L = H * rng.uniform(0.25, 0.95) * (1 - 0.45 * abs(f))
                ton = np.asarray(base[rng.integers(3)]) * (0.55 + 0.6 * t) * rng.uniform(0.85, 1.15)
                z, sw, ph = a.copy(), rng.uniform(-0.10, 0.10) * W, rng.uniform(0, 6.3)
                for s in np.linspace(0.12, 1, 8):
                    b = a + np.array((sw * s * s + 5 * sur * math.sin(5 * s + ph), L * s))
                    b = np.clip(b, (x0 + 2, y0), (x1 - 2, y1 - 2))
                    p.trait(z, b, (3.4 - 2.0 * s) * sur, ton * (0.8 + 0.4 * s))
                    z = b
        else:
            for k in range(7):
                f = (k + 0.5) / 7 * 2 - 1
                x = x0 + W * (0.5 + 0.40 * f)
                z = np.array((x, float(y1)))
                ph = rng.uniform(0, 6.3)
                for j in range(17):
                    b = np.array((x + 16 * sur * math.sin(j * 0.7 + ph), y1 - H * (0.86 - 0.16 * (k % 3)) * (j + 1) / 17))
                    p.trait(z, b, 3.4 * sur, (0.30, 0.25, 0.20))
                    side = -1 if j % 2 else 1
                    ton = np.asarray([(0.30, 0.40, 0.20), (0.36, 0.46, 0.24), (0.25, 0.34, 0.18)][rng.integers(3)]) * rng.uniform(0.8, 1.15)
                    p.feuille(b, -math.pi / 2 + side * rng.uniform(0.7, 1.9), 40 * sur * rng.uniform(0.75, 1.1), 'erable', ton, rng, rng.uniform(0.75, 1.0), nervures=2)
                    z = b
    return _quatre(peindre)


def palmes():
    """Quatre palmes debout, côte à côte, le pied en bas : pleine, déchirée par le vent, jeune et étroite, morte."""
    rng = np.random.default_rng(1301)
    G = 2048
    p = Peintre(G, G)
    for q in range(4):
        x0, W = q * G / 4, G / 4
        cx = x0 + W / 2
        base = ([(0.42, 0.50, 0.24), (0.50, 0.57, 0.28), (0.36, 0.45, 0.23)], [(0.46, 0.51, 0.30), (0.54, 0.57, 0.34), (0.38, 0.45, 0.27)], [(0.46, 0.55, 0.28), (0.56, 0.62, 0.32), (0.40, 0.50, 0.26)],
                [(0.52, 0.40, 0.24), (0.62, 0.49, 0.31), (0.42, 0.32, 0.20)])[q]
        n = (64, 58, 60, 50)[q]
        for k in range(n):
            u = 0.10 + 0.88 * k / (n - 1)                                                                         # du pied à la pointe
            y = G * (0.985 - 0.95 * u)
            L = W * 0.485 * (0.42 + 0.58 * np.sin(np.pi * min(u * 0.92 + 0.10, 1)) ** 0.8) * (1 - 0.55 * max(u - 0.8, 0) / 0.2) * (0.62 if q == 2 else 1.0)
            for side in (-1, 1):
                if q in (1, 3) and rng.random() < (0.16 if q == 1 else 0.28):
                    continue
                l = L * rng.uniform(0.90, 1.04) * (rng.uniform(0.55, 1.0) if q == 1 and rng.random() < 0.3 else 1.0)
                a = math.radians(54 - 30 * u ** 1.6 + rng.uniform(-5, 5) * (2 if q in (1, 3) else 1))
                w = G * 0.0062 * (1.0 if q != 2 else 0.85)
                ton = np.asarray(base[rng.integers(3)]) * rng.uniform(0.84, 1.14)
                d = np.array((side * math.sin(a), -math.cos(a)))
                nn = np.array((-d[1], d[0]))
                o = np.array((cx + side * 3, y))
                sag = (0.16 if q in (1, 3) else 0.07) * l
                pts = [o + d * l * t + np.array((0, sag * t * t)) for t in np.linspace(0, 1, 7)]
                wid = w * np.array((0.55, 1.0, 1.08, 1.0, 0.8, 0.45, 0.04))
                up_, dn = np.array([z - nn * v for z, v in zip(pts, wid)]), np.array([z + nn * v for z, v in zip(pts, wid)])
                poly = np.vstack([up_, dn[::-1]])
                poly[:, 0] = np.clip(poly[:, 0], x0 + 3, x0 + W - 3)
                p.ombre(poly, 4, 0.34, (0, 4))
                p.poly(poly, ton * 0.88)
                half = np.vstack([up_, np.array(pts)[::-1]])
                half[:, 0] = np.clip(half[:, 0], x0 + 3, x0 + W - 3)
                p.poly(half, ton * 1.12)
        for k in range(24):
            y0, y1 = G * (0.995 - 0.95 * k / 24), G * (0.995 - 0.95 * (k + 1) / 24)
            w = 13 * (1 - k / 25) + 3
            p.trait((cx, y0), (cx, y1), w, np.array((0.60, 0.60, 0.36)) if q != 3 else np.array((0.58, 0.45, 0.28)))
            p.trait((cx + w * 0.22, y0), (cx + w * 0.22, y1), max(w * 0.4, 1), (np.array((0.44, 0.46, 0.25)) if q != 3 else np.array((0.42, 0.32, 0.20))), False)
    return p.image((1024, 1024)), None, 0


def eventail():
    """Une feuille en éventail : quarante plis pointus autour du pétiole, au milieu de l'image (le bas reste ouvert)."""
    rng = np.random.default_rng(1311)
    G = 2048
    p = Peintre(G, G)
    c = np.array((G / 2, G * 0.56))
    n = 42
    for k in list(range(0, n, 2)) + list(range(1, n, 2)):
        a = math.radians(-90 + (k / (n - 1) * 2 - 1) * 148)
        L = G * 0.425 * (0.80 + 0.20 * math.cos(a + math.pi / 2)) * rng.uniform(0.93, 1.03)
        d = np.array((math.cos(a), math.sin(a)))
        nn = np.array((-d[1], d[0]))
        w = L * math.radians(296 / n) * 0.52
        ton = np.asarray([(0.36, 0.46, 0.27), (0.43, 0.52, 0.30), (0.31, 0.41, 0.25)][rng.integers(3)]) * rng.uniform(0.90, 1.12)
        split = rng.uniform(0.50, 0.66)
        t = np.array((0.02, split, 0.86, 1.0))
        ww = np.array((0.03, split * 1.02, 0.36, 0.02)) * w
        P = c + d * L * t[:, None]
        bend = rng.uniform(-0.05, 0.05) * L * (t ** 3)[:, None] * nn
        up_, dn, P = P - nn * ww[:, None] + bend, P + nn * ww[:, None] + bend, P + bend
        p.ombre(np.vstack([up_, dn[::-1]]), 7, 0.30, (0, 7))
        p.poly(np.vstack([up_, dn[::-1]]), ton * 0.80)
        p.poly(np.vstack([up_, P[::-1]]), ton * 1.14)
        p.trait(P[0], P[2], 3, ton * 1.35, False)
    for r, k in ((46, 0.62), (30, 1.05)):
        p.poly([c + r * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 20)], np.array((0.44, 0.48, 0.27)) * k)
    return p.image((1024, 1024)), None, 0


def stipe():
    """Tronc de palmier : des anneaux en travers, des fibres dans la longueur (la longueur suit la largeur de l'image)."""
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    rows = 9
    u = x * rows + 0.30 * fbm(3, 7, 1321, 3) + 0.10 * noise(9, 40, 1323)
    f = u % 1
    who = np.floor(u) % rows
    ledge = step(0.0, 0.10, f) * (1 - 0.55 * f)
    fib = noise(26, 170, 1325) + 0.6 * noise(60, 300, 1327)
    tooth = fbm(8, 60, 1329, 3)
    h = 0.30 + 0.55 * ledge + 0.10 * fib + 0.10 * tooth
    rng = np.random.default_rng(1331)
    tone = rng.uniform(0.88, 1.10, rows)[who.astype(int)]
    c = mix((0.20, 0.165, 0.135), (0.70, 0.63, 0.53), step(0.22, 0.95, h))
    c = times(c, tone * (1 + 0.13 * fib))
    return lichens(c, 1333, 0.7), h, 0.016


def baies():
    """À poser par-dessus les feuilles, quatre cases : baies rouges du houx, fleurs blanches et roses de la haie, baies orange de l'argousier, fleurs jaunes de l'ajonc."""
    rng = np.random.default_rng(1401)

    def bille(p, q, r, ton):
        p.ombre([q + r * 1.1 * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 12)], r * 0.5, 0.5, (0, r * 0.45))
        for k, (f, dx) in enumerate(((1.0, 0.0), (0.82, 0.10), (0.55, 0.22), (0.24, 0.42))):
            p.poly([q + np.array((-dx * r, -dx * r)) + r * f * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 14)], np.asarray(ton) * (0.66, 0.92, 1.12, 1.0)[k] + (0.45 if k == 3 else 0))

    def fleur(p, q, r, ton, coeur, petales=5):
        a0 = rng.uniform(0, 6.28)
        plat = rng.uniform(0.6, 1.0)
        for k in range(petales):
            a = a0 + 2 * np.pi * k / petales
            d, n = np.array((math.cos(a), math.sin(a) * plat)), np.array((-math.sin(a), math.cos(a) * plat))
            pts = np.array([q + d * r * (0.56 - 0.46 * math.cos(x)) + n * r * (0.36 - 0.10 * math.cos(x)) * math.sin(x) for x in np.linspace(0, 2 * np.pi, 15)])
            p.ombre(pts, r * 0.12, 0.25, (0, r * 0.08))
            p.poly(pts, np.asarray(ton) * rng.uniform(0.90, 1.06))
            p.trait(q, q + d * r * 0.62, r * 0.05, np.asarray(ton) * 0.82, False)
        p.poly([q + r * 0.24 * np.array((math.cos(x), math.sin(x) * plat)) for x in np.linspace(0, 6.28, 12)], coeur)

    def peindre(p, q, c, sur):
        x0, y0, x1, y1 = c
        W, H = x1 - x0, y1 - y0
        if q in (0, 2):
            for _ in range((9, 0, 17)[q]):
                o = np.array((x0 + W * rng.uniform(0.16, 0.84), y0 + H * rng.uniform(0.14, 0.86)))
                if q == 0:
                    for k in range(rng.integers(4, 8)):
                        z = o + rng.normal(0, 17 * sur, 2)
                        p.trait(o + (0, -16 * sur), z, 2.5 * sur, (0.30, 0.34, 0.16))
                        bille(p, z, 13 * sur * rng.uniform(0.85, 1.1), np.array((0.72, 0.075, 0.06)) * rng.uniform(0.8, 1.15))
                else:
                    a = rng.uniform(-2.4, -0.7)
                    d = np.array((math.cos(a), math.sin(a)))
                    p.trait(o - d * 46 * sur, o + d * 46 * sur, 3 * sur, (0.38, 0.32, 0.27))
                    for k in range(19):
                        z = o + d * rng.uniform(-44, 44) * sur + np.array((-d[1], d[0])) * rng.normal(0, 7 * sur)
                        bille(p, z, 7.6 * sur * rng.uniform(0.85, 1.12), np.array((0.95, 0.47, 0.07)) * rng.uniform(0.82, 1.08))
        elif q == 1:
            for _ in range(13):
                o = np.array((x0 + W * rng.uniform(0.14, 0.86), y0 + H * rng.uniform(0.14, 0.86)))
                fleur(p, o, 34 * sur * rng.uniform(0.75, 1.1), [(0.96, 0.95, 0.92), (0.95, 0.80, 0.82), (0.97, 0.90, 0.88)][rng.integers(3)], (0.88, 0.70, 0.24))
        else:
            for _ in range(30):
                o = np.array((x0 + W * rng.uniform(0.12, 0.88), y0 + H * rng.uniform(0.12, 0.88)))
                a = rng.uniform(-2.6, -0.5)
                for k in range(4):
                    z = o + np.array((math.cos(a), math.sin(a))) * k * 13 * sur
                    fleur(p, z, 13 * sur * rng.uniform(0.8, 1.1), np.array((0.98, 0.80, 0.12)) * rng.uniform(0.88, 1.05), (0.90, 0.60, 0.08), 3)
    return _quatre(peindre)


def broussaille():
    """Quatre rameaux de buisson : argousier (feuilles étroites et argentées), ajonc (épines), ronce (trois folioles), noisetier."""
    rng = np.random.default_rng(1411)

    def peindre(p, q, c, sur):
        x0, y0, x1, y1 = c
        W, H = x1 - x0, y1 - y0
        if q == 0:
            rameau(p, c, 'saule', rng, [(0.58, 0.63, 0.52), (0.68, 0.72, 0.63), (0.50, 0.56, 0.46), (0.76, 0.79, 0.72)], 62 * sur, 13, 15, 60, (0.42, 0.37, 0.33), 40)
        elif q == 1:
            pied = np.array((x0 + W / 2, y1 - 4))
            for k in range(17):
                t = k / 16
                f = rng.uniform(-1, 1)
                a = math.radians(-90 + f * 62)
                L = H * (0.90 - 0.30 * abs(f)) * rng.uniform(0.8, 1.0)
                d = np.array((math.cos(a), math.sin(a)))
                p.trait(pied, pied + d * L, 4 * sur, np.array((0.36, 0.38, 0.22)) * (0.6 + 0.5 * t))
                for j in range(46):
                    u = 0.12 + 0.88 * j / 45
                    o = pied + d * L * u
                    b = a + rng.choice((-1, 1)) * rng.uniform(0.35, 1.25)
                    ton = np.asarray([(0.36, 0.45, 0.24), (0.44, 0.52, 0.28), (0.30, 0.39, 0.22)][rng.integers(3)]) * (0.62 + 0.5 * t) * rng.uniform(0.85, 1.15)
                    z = o + np.array((math.cos(b), math.sin(b))) * 26 * sur * rng.uniform(0.6, 1.1)
                    z = np.clip(z, (x0 + 2, y0 + 2), (x1 - 2, y1 - 2))
                    p.trait(o, (o + z) / 2, 3.2 * sur, ton * 0.85)
                    p.trait((o + z) / 2, z, 1.8 * sur, ton * 1.25)
        elif q == 2:
            rameau(p, c, 'ronce', rng, [(0.36, 0.45, 0.24), (0.43, 0.51, 0.27), (0.31, 0.40, 0.23), (0.50, 0.40, 0.25)], 52 * sur, 10, 10, 66, (0.40, 0.24, 0.20), 24)
        else:
            rameau(p, c, 'noisetier', rng, [(0.42, 0.50, 0.27), (0.48, 0.55, 0.30), (0.36, 0.45, 0.25), (0.52, 0.56, 0.31)], 40 * sur, 14, 12, 62, (0.36, 0.29, 0.22), 60, relief=0.45)
    return _quatre(peindre)


def _brin(p, o, a, L, w, ton, plie=0.25):
    """Une tige ronde qui ploie ; rend ses points et l'angle de son bout."""
    pts, q, b = [o], np.asarray(o, float), a
    for k in range(8):
        b = b + plie * (1 if math.cos(a) > 0 else -1) / 8
        q = q + np.array((math.cos(b), math.sin(b))) * L / 8
        pts.append(q)
    for k in range(8):
        p.trait(pts[k], pts[k + 1], w * (1.1 - k / 9), np.asarray(ton) * (0.62 + 0.07 * k))
    return pts, b


def _lame(p, o, a, L, w, ton, plie=0.5):
    """Un brin large, peint d'un contour effilé."""
    pts, q, b = [np.asarray(o, float)], np.asarray(o, float), a
    for k in range(9):
        b = b + plie * (1 if math.cos(a) > 0 else -1) * (k / 9) / 4.5
        q = q + np.array((math.cos(b), math.sin(b))) * L / 9
        pts.append(q)
    pts = np.array(pts)
    d = np.gradient(pts, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    ww = w * np.linspace(1, 0.05, 10)[:, None] ** 0.7
    p.poly(np.vstack([pts - n * ww, pts[::-1]]), np.asarray(ton) * 0.82)
    p.poly(np.vstack([pts, (pts + n * ww)[::-1]]), np.asarray(ton) * 1.12)
    return pts


def fleurs():
    """Huit plantes des champs, quatre par rang, le pied en bas : fougère, bruyère, digitale, chardon ; marguerites, coquelicots, oyat, armérie.
    Chacune est peinte pour une carte large des trois quarts de sa hauteur, puis serrée dans sa case."""
    rng = np.random.default_rng(1431)
    G, S = 2048, 2
    toutes = np.zeros((1024, 1024, 4))

    vert = [(0.38, 0.48, 0.22), (0.45, 0.55, 0.26), (0.32, 0.42, 0.21)]
    for q in range(8):
        p = Peintre(G * 3 // 8, G // 2)
        brin, lame = (lambda *k, p=p: _brin(p, *k)), (lambda *k, p=p: _lame(p, *k))
        x0, y1, W, H = 8, G / 2 - 4, G * 3 / 8 - 16, G / 2 - 16
        cx = x0 + W / 2
        keep = lambda z: np.array((np.clip(z[0], x0 + 2, x0 + W - 2), np.clip(z[1], y1 - H, y1)))
        if q == 0:                                                                                      # fougère
            for k in range(11):
                t = k / 10
                f = (k * 0.382 % 1) * 2 - 1
                a = math.radians(-90 + 34 * f)
                L = min(H * (0.96 - 0.20 * abs(f)), 0.49 * W / (abs(math.sin(math.radians(56 * f))) + 0.19))          # les frondes du bord sont plus courtes : rien ne sort de la case
                pts = [np.array((cx, float(y1)))]
                b = a
                for j in range(22):
                    b += 0.75 * f / 22 + 0.012 * np.sign(f)
                    pts.append(pts[-1] + np.array((math.cos(b), math.sin(b))) * L / 22)
                pts = np.array(pts)
                base = np.asarray(vert[rng.integers(3)]) * (0.55 + 0.55 * t)
                for j in range(3, 22):
                    u = j / 22
                    d = pts[j] - pts[j - 1]
                    c = math.atan2(d[1], d[0])
                    l = L * 0.20 * math.sin(math.pi * min(u * 0.94 + 0.12, 1)) ** 0.9
                    for side in (-1, 1):
                        m = c + side * 1.12
                        tip = keep(pts[j] + np.array((math.cos(m), math.sin(m))) * l)
                        nn = np.array((-math.sin(m), math.cos(m))) * L * 0.0165
                        mid = (pts[j] + tip) / 2
                        p.poly([keep(pts[j] - nn), keep(mid - nn * 0.9), tip, keep(mid), pts[j]], base * 0.86)
                        p.poly([pts[j], keep(mid), tip, keep(mid + nn * 0.9), keep(pts[j] + nn)], base * 1.14)
                for j in range(22):
                    p.trait(keep(pts[j]), keep(pts[j + 1]), 5 * (1.1 - j / 22), base * (0.7, 0.62, 0.55))
        elif q == 1:                                                                                    # bruyère
            for k in range(34):
                t, f = k / 33, rng.uniform(-1, 1)
                L = H * (0.80 - 0.32 * abs(f)) * rng.uniform(0.75, 1.0)
                pts, _ = brin((cx + f * W * 0.08, y1), math.radians(-90 + 40 * f), L, 4 * S, (0.38, 0.33, 0.24), 0.12)
                pts = np.array(pts)
                for j in range(64):
                    u = rng.uniform(0.18, 1.0) * 8
                    i = min(int(u), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u - i)
                    if u < 3.6:
                        z = o + rng.normal(0, 8 * S, 2)
                        p.trait(keep(o), keep(z), 2.4 * S, np.array((0.36, 0.44, 0.26)) * rng.uniform(0.7, 1.15) * (0.6 + 0.5 * t))
                    else:
                        z = keep(o + rng.normal(0, 6.0 * S * (1.25 - u / 12), 2))
                        ton = np.asarray([(0.66, 0.40, 0.60), (0.76, 0.50, 0.68), (0.55, 0.32, 0.52)][rng.integers(3)]) * (0.66 + 0.45 * t) * rng.uniform(0.88, 1.12)
                        p.poly([z + 3.4 * S * np.array((math.cos(x), 1.25 * math.sin(x))) for x in np.linspace(0, 6.28, 8)], ton)
        elif q == 2:                                                                                    # digitale
            for k in range(20):
                lame((cx + rng.normal(0, 14 * S), y1), math.radians(-90 + rng.uniform(-75, 75)), H * rng.uniform(0.18, 0.34), 13 * S, np.asarray(vert[rng.integers(3)]) * rng.uniform(0.75, 1.1), 0.8)
            for f, L in ((-0.42, 0.72), (0.38, 0.80), (-0.02, 0.96)):
                pts, _ = brin((cx + f * 30 * S, y1), math.radians(-90 + 13 * f), H * L, 5 * S, (0.44, 0.50, 0.28), 0.05)
                pts = np.array(pts)
                for j in range(30):
                    u = 3.0 + 4.9 * j / 29
                    i = min(int(u), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u - i)
                    g = (1 - (u - 3.0) / 5.6)
                    side = (-1, 1, 0.25)[j % 3]
                    z = keep(o + np.array((side * 17 * S * g, 11 * S * g)))
                    r = 9.5 * S * g + 2 * S
                    ton = np.asarray([(0.70, 0.36, 0.56), (0.78, 0.46, 0.64)][j % 2]) * rng.uniform(0.9, 1.08)
                    p.ombre([z + r * 1.1 * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 9)], 5, 0.30, (0, 5))
                    p.poly([o, keep(z + (-r * 0.75, r * 0.2)), keep(z + (-r * 0.9, r * 1.2)), keep(z + (r * 0.9, r * 1.2)), keep(z + (r * 0.75, r * 0.2))], ton)
                    p.poly([keep(z + (-r * 0.62, r * 1.16)), keep(z + (r * 0.62, r * 1.16)), keep(z + (0, r * 0.75))], (0.93, 0.80, 0.85))
        elif q == 3:                                                                                    # chardon
            for k in range(16):
                a = math.radians(-90 + rng.uniform(-80, 80))
                pts = lame((cx, y1), a, H * rng.uniform(0.22, 0.42), 9 * S, np.array((0.46, 0.54, 0.42)) * rng.uniform(0.75, 1.1), 0.6)
                for j in range(2, 10):
                    for side in (-1, 1):
                        b = math.atan2(*(pts[j] - pts[j - 1])[::-1]) + side * 1.1
                        p.trait(keep(pts[j]), keep(pts[j] + np.array((math.cos(b), math.sin(b))) * 17 * S * (1.1 - j / 10)), 2.6 * S, (0.52, 0.60, 0.48))
            for f, L in ((-0.8, 0.62), (0.75, 0.70), (0.25, 0.86), (-0.25, 0.92)):
                pts, _ = brin((cx, y1), math.radians(-90 + 16 * f), H * L * 0.9, 4.5 * S, (0.46, 0.53, 0.40), 0.10)
                z = keep(np.array(pts[-1]))
                for j in range(44):
                    a = math.radians(-90 + rng.uniform(-52, 52))
                    p.trait(z, keep(z + np.array((math.cos(a), math.sin(a))) * 38 * S * rng.uniform(0.7, 1.0)), 2.2 * S, np.array((0.62, 0.42, 0.68)) * rng.uniform(0.75, 1.15))
                p.poly([z + 15 * S * np.array((math.cos(x), 0.95 * math.sin(x))) for x in np.linspace(0, 6.28, 16)], (0.40, 0.48, 0.35))
                for j in range(26):
                    a, r = rng.uniform(0, 6.28), rng.uniform(2, 14) * S
                    o = z + r * np.array((math.cos(a), math.sin(a)))
                    p.trait(o, o + 7 * S * np.array((math.cos(a), math.sin(a) - 0.5)), 1.6 * S, (0.58, 0.64, 0.50))
        elif q in (4, 5):                                                                                # marguerites, coquelicots
            for k in range(46):
                lame((cx + rng.normal(0, W * 0.11), y1), math.radians(-90 + rng.uniform(-42, 42)), H * rng.uniform(0.25, 0.62), 4.6 * S, np.asarray(vert[rng.integers(3)]) * rng.uniform(0.72, 1.12), 0.5)
            for k in range(11 if q == 4 else 7):
                f = (k * 0.618 % 1) * 2 - 1
                pts, b = brin((cx + f * W * 0.12, y1), math.radians(-90 + 12 * f), H * rng.uniform(0.52, 0.90) * (1 - 0.22 * abs(f)), 2.8 * S, (0.42, 0.50, 0.26), 0.14)
                z = keep(np.array(pts[-1]))
                plat = rng.uniform(0.45, 0.95)
                if q == 4:
                    r = 25 * S * rng.uniform(0.8, 1.1)
                    z = keep(z + (0, r))
                    p.ombre([z + r * np.array((math.cos(x), plat * math.sin(x))) for x in np.linspace(0, 6.28, 14)], 8, 0.30, (0, 10))
                    for j in range(17):
                        a = 2 * np.pi * j / 17 + rng.normal(0, 0.05)
                        d, n = np.array((math.cos(a), plat * math.sin(a))), np.array((-math.sin(a), plat * math.cos(a)))
                        p.poly([z + d * r * 0.2, z + d * r * 0.6 + n * r * 0.13, z + d * r * rng.uniform(0.92, 1.04), z + d * r * 0.6 - n * r * 0.13], np.array((0.95, 0.94, 0.90)) * rng.uniform(0.86, 1.03))
                    p.poly([z + r * 0.30 * np.array((math.cos(x), plat * math.sin(x))) for x in np.linspace(0, 6.28, 12)], (0.90, 0.68, 0.16))
                else:
                    r = 34 * S * rng.uniform(0.8, 1.05)
                    z = keep(z + (0, r * 0.8))
                    for j, (dx, dy, k_) in enumerate(((0, -0.30, 0.72), (-0.42, 0.0, 0.88), (0.42, 0.02, 0.96), (0, 0.26, 1.10))):
                        o = z + np.array((dx, dy)) * r
                        pts2 = [o + r * 0.62 * np.array((1.12 * math.cos(x), 0.80 * math.sin(x))) * (1 + 0.05 * math.sin(5 * x)) for x in np.linspace(0, 6.28, 20)]
                        p.ombre(pts2, 6, 0.30, (0, 6))
                        p.poly([keep(x) for x in pts2], np.array((0.80, 0.16, 0.10)) * k_)
                    p.poly([z + r * 0.17 * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 10)], (0.14, 0.12, 0.13))
        elif q == 6:                                                                                    # oyat des dunes
            for k in range(76):
                t, f = k / 75, rng.uniform(-1, 1)
                ton = np.asarray([(0.60, 0.62, 0.40), (0.68, 0.67, 0.45), (0.52, 0.56, 0.36), (0.74, 0.70, 0.48)][rng.integers(4)]) * (0.62 + 0.45 * t)
                pts = lame((cx + f * W * 0.07, y1), math.radians(-90 + 34 * f), H * rng.uniform(0.55, 0.92) * (1 - 0.22 * abs(f)), 3.2 * S, ton, 0.75)
            for f in (-0.6, -0.1, 0.35, 0.75):
                pts, b = brin((cx + f * W * 0.05, y1), math.radians(-90 + 17 * f), H * rng.uniform(0.82, 0.95), 2.2 * S, (0.70, 0.64, 0.42), 0.10)
                pts = np.array(pts)
                for j in range(40):
                    u = 6.2 + 1.8 * j / 39
                    i = min(int(u), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u - i)
                    p.trait(keep(o), keep(o + np.array((rng.choice((-1, 1)) * 6 * S, -11 * S))), 2.6 * S, np.array((0.84, 0.76, 0.52)) * rng.uniform(0.82, 1.08))
        else:                                                                                           # armérie : un coussin et des pompons
            for k in range(120):
                f = rng.uniform(-1, 1)
                lame((cx + f * W * 0.24, y1), math.radians(-90 + 50 * f + rng.uniform(-14, 14)), H * rng.uniform(0.16, 0.36), 2.6 * S, np.array((0.42, 0.52, 0.32)) * rng.uniform(0.62, 1.15), 0.3)
            for k in range(13):
                f = (k * 0.618 % 1) * 2 - 1
                pts, b = brin((cx + f * W * 0.18, y1 - H * 0.05), math.radians(-90 + 16 * f), H * rng.uniform(0.38, 0.76), 2.2 * S, (0.56, 0.52, 0.36), 0.10)
                z = keep(np.array(pts[-1]) + (0, 16 * S))
                r = 18 * S * rng.uniform(0.85, 1.1)
                for j in range(34):
                    a, d = rng.uniform(0, 6.28), rng.random() ** 0.5
                    o = z + r * d * np.array((math.cos(a), 0.82 * math.sin(a)))
                    ton = np.array((0.90, 0.56, 0.68)) * (0.72 + 0.42 * (0.5 - 0.5 * math.sin(a) * d)) * rng.uniform(0.92, 1.08)
                    p.poly([o + 4.6 * S * np.array((math.cos(x), math.sin(x))) for x in np.linspace(0, 6.28, 7)], ton)
        toutes[(q // 4) * 512:(q // 4 + 1) * 512, (q % 4) * 256:(q % 4 + 1) * 256] = p.image((256, 512))
    return toutes, None, 0


def tapis():
    """La mousse en nappe : elle se répète dans les deux sens."""
    big, mid, fine = fbm(5, 5, 1421, 4), fbm(20, 20, 1423, 3), noise(170, 170, 1425)
    h = 0.5 + 0.30 * big + 0.36 * mid + 0.12 * fine
    c = mix((0.17, 0.21, 0.095), (0.50, 0.55, 0.27), step(0.1, 0.95, h))
    c = mix(c, (0.62, 0.59, 0.33), 0.35 * step(0.25, 0.6, mid + 0.3 * fine))
    return times(c, 1 + 0.20 * fine), h, 0.022


def rosettes(c, seed, sortes):
    """De grands lichens ronds et rongés. sortes : (ton du cœur, ton du bord, cellules, rayon, part des cellules)."""
    where = step(-0.15, 0.25, fbm(3, 3, seed + 31, 3))
    for k, (tone, rim, cells, r, share) in enumerate(sortes):
        w = tuple(0.16 / cells * fbm(cells * 3, cells * 3, seed + j + k, 4, 0.7) for j in (7, 9))
        _, d, who, _ = worley(cells, cells, seed + k, warp=w)
        d = d + 0.10 * noise(min(cells * 9, 220), min(cells * 9, 220), seed + 11 + k)
        size = r * (0.55 + 0.45 * ((who * 7.3) % 1))
        spot = (1 - step(size * 0.86, size, d)) * (who < share) * where
        crumbs = 0.78 + 0.22 * step(-0.3, 0.2, noise(210, 210, seed + 21 + k))
        c = mix(c, mix(tone, rim, step(0.45, 0.95, d / size)), 0.86 * spot * crumbs)
    return c


def schiste():
    """Ardoise en place : des feuillets minces qui courent le long de l'image, cassés en petites marches."""
    y = (np.arange(N)[:, None] + 0.5) / N
    q = (y + 0.016 * fbm(3, 3, 1501, 4) + 0.0035 * fbm(9, 12, 1503, 3)) % 1
    rng = np.random.default_rng(1505)
    n = 30
    cut = np.concatenate([[0], np.sort((np.arange(1, n) + rng.uniform(-0.42, 0.42, n - 1)) / n), [1]])
    k = np.clip(np.searchsorted(cut, q, 'right') - 1, 0, n - 1)
    t = np.minimum(q - cut[k], cut[k + 1] - q)
    tone = rng.random(n)[k]
    chip = step(0.05, 0.22, fbm(7, 30, 1507, 4) + 0.35 * (tone - 0.5))
    lam = fbm(5, 120, 1509, 2)
    big = fbm(3, 3, 1511, 4)
    joint = (1 - step(0.0, 0.0035, t)) * step(-0.25, 0.2, noise(9, 30, 1513))
    h = 0.34 + 0.36 * tone + 0.20 * chip + 0.10 * lam + 0.16 * big - 0.42 * joint
    c = mix((0.255, 0.275, 0.315), (0.66, 0.70, 0.745), step(0.10, 1.05, h))
    c = mix(c, (0.56, 0.46, 0.37), 0.42 * step(0.10, 0.5, fbm(3, 9, 1515, 4)))
    c = times(c, (1 + 0.10 * noise(190, 190, 1517)) * (1 - 0.30 * joint))
    return lichens(c, 1519, 0.9), h, 0.030


def granit():
    """Granit : grains blancs, gris et noirs, une peau usée, de grands lichens orange et verts d'eau."""
    _, _, who, _ = worley(190, 190, 1531)
    _, _, who2, _ = worley(64, 64, 1533)
    big, mid = fbm(3, 3, 1535, 5, 0.55), fbm(16, 16, 1537, 4)
    edge, *_ = worley(3, 3, 1539, warp=(0.06 * fbm(5, 5, 1541, 3), 0.06 * fbm(5, 5, 1543, 3)))
    crack = (1 - step(0.0, 0.020, edge)) * step(0.0, 0.25, noise(3, 3, 1545))
    c = mix((0.44, 0.44, 0.445), (0.66, 0.65, 0.63), step(-0.45, 0.45, big))
    c = mix(c, (0.80, 0.785, 0.76), 0.42 * (who > 0.72))
    c = mix(c, (0.27, 0.27, 0.28), 0.46 * (who < 0.16))
    c = mix(c, (0.68, 0.57, 0.51), 0.30 * (who2 > 0.72) * step(-0.1, 0.3, fbm(4, 4, 1547, 3)))
    c = mix(c, (0.33, 0.335, 0.34), 0.50 * step(0.08, 0.5, fbm(5, 4, 1549, 5)))                                      # coulures sombres
    c = times(c, (1 - 0.60 * crack) * (1 + 0.10 * mid))
    c = rosettes(c, 1551, (((0.60, 0.645, 0.555), (0.74, 0.775, 0.69), 5, 0.52, 0.50), ((0.34, 0.35, 0.34), (0.48, 0.49, 0.47), 8, 0.40, 0.30), ((0.62, 0.43, 0.20), (0.76, 0.57, 0.28), 7, 0.44, 0.34), ((0.70, 0.52, 0.24), (0.80, 0.64, 0.34), 15, 0.40, 0.18)))
    h = 0.5 + 0.42 * big + 0.20 * mid + 0.05 * (who - 0.5) - 0.45 * crack
    return c, h, 0.024


def moisson():
    """Ce qui pousse haut et cache un homme, quatre par rang, le pied en bas ; une carte est deux fois plus haute que large.
    Blé, seigle, orge, chanvre ; herbes des prés, molinie aux plumets sombres, fougère aigle, lin et bleuets."""
    rng = np.random.default_rng(1561)
    LW, LH = 1024, 2048
    toutes = np.zeros((2048, 2048, 4))
    ron = lambda z, r, plat=1.0, m=9, a=0.0: [z + r * np.array((math.cos(x + a), plat * math.sin(x + a))) for x in np.linspace(0, 6.28, m)[:-1]]
    for q in range(8):
        p = Peintre(LW, LH)
        y1, W, H = LH - 6, LW - 24, LH - 40
        cx = LW / 2
        keep = lambda z: np.array((np.clip(z[0], 8, LW - 8), np.clip(z[1], 8, y1)))
        d_ = lambda a: np.array((math.cos(a), math.sin(a)))

        def epi(o, a, long, large, ton, barbe, barbes_ton, plie=0.25, n=11):
            """Un épi : deux rangs de grains en chevron, leurs barbes ; il se courbe."""
            pts, b = [np.asarray(o, float)], a
            for _ in range(n):
                b += plie / n * (1 if math.cos(a) >= 0 else -1)
                pts.append(pts[-1] + d_(b) * long / n)
            pts = np.array(pts)
            for j in range(n):
                d = pts[j + 1] - pts[j]
                c = math.atan2(d[1], d[0])
                g = math.sin(math.pi * min(0.18 + 0.78 * j / (n - 1), 1)) ** 0.6
                for side in (-1, 1):
                    m = c + side * 0.42
                    z = pts[j] + d_(m + side * 1.0) * large * 0.32 * g
                    tip = z + d_(m) * large * 1.15 * g
                    nn = d_(m + math.pi / 2) * large * 0.30 * g
                    if barbe:
                        e = c + side * rng.uniform(0.10, 0.30)
                        p.trait(tip, keep(tip + d_(e) * barbe * rng.uniform(0.75, 1.05)), 2.6, np.asarray(barbes_ton) * rng.uniform(0.85, 1.1))
                    t = np.asarray(ton) * rng.uniform(0.88, 1.10)
                    p.poly([keep(x) for x in (z, (z + tip) / 2 + nn, tip, (z + tip) / 2)], t * (1.12 if side * math.cos(c) < 0 or side < 0 else 0.96))
                    p.poly([keep(x) for x in (z, (z + tip) / 2, tip, (z + tip) / 2 - nn)], t * (0.86 if side > 0 else 0.98))

        if q in (0, 1, 2):
            tige_, feuille_, grain, barbe_ = (((0.72, 0.59, 0.30), (0.66, 0.60, 0.31), (0.88, 0.69, 0.35), (0.90, 0.76, 0.46)), ((0.60, 0.59, 0.39), (0.55, 0.58, 0.38), (0.76, 0.69, 0.47), (0.82, 0.77, 0.58)),
                                              ((0.67, 0.64, 0.35), (0.56, 0.61, 0.33), (0.80, 0.72, 0.40), (0.89, 0.81, 0.53)))[q]
            for k in range(30):                                                                              # le fond : des tiges sans épi, à l'ombre
                x = cx + rng.uniform(-0.40, 0.40) * W
                _brin(p, (x, y1), math.radians(-90 + rng.uniform(-4, 4)), H * rng.uniform(0.45, 0.78), 9, np.asarray(tige_) * 0.66, 0.05)
            n = 15
            for k in rng.permutation(n):
                f = (k + 0.5) / n * 2 - 1
                x = cx + f * W * 0.36 + rng.normal(0, 12)
                a = math.radians(-90 + rng.uniform(-4.5, 4.5) * (1 - 0.6 * abs(f)) - 2.5 * f)                       # près des bords, elles penchent vers le dedans
                L = H * rng.uniform(0.70, 0.84)
                for j in range(3):
                    u = rng.uniform(0.18, 0.80)
                    side = rng.choice((-1, 1))
                    _lame(p, (x + math.cos(a) * L * u, y1 + math.sin(a) * L * u), math.radians(-90 + side * rng.uniform(16, 40)), H * rng.uniform(0.12, 0.22), 9, np.asarray(feuille_) * rng.uniform(0.75, 1.08), rng.uniform(1.2, 3.4))
                pts, b = _brin(p, (x, y1), a, L, 11, np.asarray(tige_) * rng.uniform(0.90, 1.08) * 1.25, (0.06, 0.12, 0.10)[q])
                long, large, barbe, plie = ((H * 0.105, 34, 26, 0.35), (H * 0.125, 27, 62, 0.75), (H * 0.085, 31, 150, 1.0))[q]
                epi(pts[-1], b, long * rng.uniform(0.88, 1.1), large, grain, barbe, barbe_, plie * rng.uniform(0.5, 1.3), (11, 14, 10)[q])
        elif q == 3:                                                                                    # chanvre : des mains de sept doigts, étagées
            vert = [(0.30, 0.42, 0.20), (0.36, 0.49, 0.23), (0.26, 0.37, 0.19), (0.42, 0.53, 0.26)]

            def main(o, a, r, ton):
                for j in (-3, 3, -2, 2, -1, 1, 0):
                    b = a + j * 0.36
                    L = r * (1.0, 0.92, 0.72, 0.44)[abs(j)]
                    nn = d_(b + math.pi / 2) * L * 0.085
                    tip = o + d_(b) * L
                    mid = o + d_(b) * L * 0.48
                    p.poly([keep(x) for x in (o, mid - nn, tip, mid)], ton * 0.84)
                    p.poly([keep(x) for x in (o, mid, tip, mid + nn)], ton * 1.14)

            for k in rng.permutation(9):
                f = (k + 0.5) / 9 * 2 - 1
                x = cx + f * W * 0.36
                top = H * rng.uniform(0.86, 0.98) * (1 - 0.10 * abs(f))
                a = math.radians(-90 + 4 * f)
                t = 0.62 + 0.45 * rng.random()
                pts, _ = _brin(p, (x, y1), a, top * 0.96, 17, (0.50, 0.53, 0.33), 0.03)
                pts = np.array(pts)
                for j in range(26):
                    u = 0.10 + 0.86 * j / 25
                    i = min(int(u * 8), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u * 8 - i)
                    side = -1 if j % 2 else 1
                    c = math.radians(-90 + side * rng.uniform(38, 74))
                    e = keep(o + d_(c) * W * 0.055 * (1.2 - u * 0.6))
                    p.trait(o, e, 5, (0.44, 0.50, 0.28))
                    main(e, c + side * rng.uniform(-0.1, 0.5), W * (0.150 - 0.055 * u) * rng.uniform(0.85, 1.15), np.asarray(vert[rng.integers(4)]) * t * rng.uniform(0.9, 1.15))
                for j in range(20):                                                                          # la tête, serrée
                    o = pts[-1] + rng.normal(0, 1, 2) * (W * 0.018, H * 0.018)
                    main(keep(o), math.radians(-90 + rng.uniform(-60, 60)), W * 0.050 * rng.uniform(0.7, 1.2), np.asarray((0.50, 0.58, 0.30)) * rng.uniform(0.85, 1.15))
        elif q == 4:                                                                                    # herbes des prés
            vert = [(0.40, 0.49, 0.23), (0.48, 0.55, 0.27), (0.34, 0.43, 0.21), (0.56, 0.58, 0.32)]
            for k in range(120):
                t = k / 119
                f = rng.uniform(-1, 1)
                _lame(p, (cx + f * W * 0.25, y1), math.radians(-90 + 7 * f + rng.uniform(-6, 6)), H * rng.uniform(0.38, 0.80) * (1 - 0.18 * abs(f)), 9.5, np.asarray(vert[rng.integers(4)]) * (0.52 + 0.55 * t), rng.uniform(0.2, 1.5))
            for k in range(17):
                f = (k * 0.618 % 1) * 2 - 1
                L = H * rng.uniform(0.74, 0.97) * (1 - 0.10 * abs(f))
                sorte = k % 4
                pts, b = _brin(p, (cx + f * W * 0.22, y1), math.radians(-90 + 5.5 * f), L, 6.5, (0.66, 0.62, 0.38), 0.10)
                pts = np.array(pts)
                at = lambda u: pts[min(int(u * 8), 7)] + (pts[min(int(u * 8), 7) + 1] - pts[min(int(u * 8), 7)]) * (u * 8 - min(int(u * 8), 7))
                if sorte == 0:                                                                               # fléole : un cylindre serré
                    for j in range(120):
                        u = 0.86 + 0.14 * rng.random()
                        p.poly(ron(keep(at(u) + rng.normal(0, 5.5, 2)), 4.2), np.asarray((0.70, 0.66, 0.44)) * rng.uniform(0.80, 1.12))
                elif sorte == 1:                                                                             # dactyle : des paquets écartés
                    for u, w in ((0.80, 40), (0.86, 30), (0.91, 24), (0.96, 18), (1.0, 14)):
                        o = at(min(u, 0.999)) + d_(b + rng.choice((-1, 1)) * 1.0) * w * 0.9
                        p.trait(at(min(u, 0.999)), o, 4, (0.62, 0.58, 0.36))
                        for j in range(26):
                            p.poly(ron(keep(o + rng.normal(0, w * 0.30, 2)), 5.0, 1.5), np.asarray((0.66, 0.60, 0.42)) * rng.uniform(0.80, 1.14))
                elif sorte == 2:                                                                             # brome : des épillets qui pendent
                    for j in range(16):
                        u = 0.76 + 0.24 * j / 15
                        o = at(min(u, 0.999))
                        e = o + np.array((rng.choice((-1, 1)) * rng.uniform(18, 58), rng.uniform(6, 40)))
                        p.trait(o, keep(e), 3, (0.64, 0.60, 0.38))
                        p.poly([keep(x) for x in (e, e + (8, 16), e + (0, 46), e + (-8, 16))], np.asarray((0.76, 0.68, 0.44)) * rng.uniform(0.85, 1.12))
                else:                                                                                        # oseille : un épi roux
                    for j in range(120):
                        u = 0.70 + 0.30 * rng.random() ** 0.8
                        p.poly(ron(keep(at(min(u, 0.999)) + rng.normal(0, 13 * (1.25 - u), 2) * (2.4, 1)), 5.0), np.asarray((0.60, 0.33, 0.24)) * rng.uniform(0.80, 1.15))
        elif q == 5:                                                                                    # molinie : une gerbe fine, des plumets sombres
            for k in range(170):
                t, f = k / 169, rng.uniform(-1, 1)
                ton = np.asarray([(0.52, 0.54, 0.31), (0.60, 0.57, 0.35), (0.44, 0.49, 0.29), (0.68, 0.60, 0.38)][rng.integers(4)]) * (0.55 + 0.50 * t)
                _lame(p, (cx + f * W * 0.13, y1), math.radians(-90 + 11 * f), H * rng.uniform(0.46, 0.80) * (1 - 0.26 * abs(f)), 6.5, ton, 1.0)
            for k in range(22):
                f = (k * 0.618 % 1) * 2 - 1
                pts, b = _brin(p, (cx + f * W * 0.10, y1), math.radians(-90 + 8.5 * f), H * rng.uniform(0.72, 0.96) * (1 - 0.10 * abs(f)), 5.5, (0.72, 0.64, 0.42), 0.12)
                pts = np.array(pts)
                for j in range(100):
                    u = 0.76 + 0.24 * rng.random()
                    i = min(int(u * 8), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u * 8 - i)
                    c = b + rng.normal(0, 0.55)
                    g = 30 * (1.05 - abs(u - 0.86) * 4.5)
                    p.trait(keep(o), keep(o + d_(c) * max(g, 6) * rng.uniform(0.5, 1.0)), 4.0, np.asarray([(0.42, 0.28, 0.34), (0.52, 0.38, 0.36), (0.34, 0.23, 0.30)][rng.integers(3)]) * rng.uniform(0.85, 1.15))
        elif q == 6:                                                                                    # fougère aigle : des crosses, des ailes étagées
            for k, (f, h) in enumerate(((-0.85, 0.62), (0.80, 0.70), (-0.40, 0.80), (0.45, 0.88), (0.0, 0.97))):
                t = 0.60 + 0.11 * k
                pts, b = _brin(p, (cx + f * W * 0.10, y1), math.radians(-90 + 9 * f), H * h, 15, (0.52, 0.45, 0.26), 0.10)
                pts = np.array(pts)
                for j in range(15):
                    u = 0.30 + 0.69 * j / 14
                    i = min(int(u * 8), 7)
                    o = pts[i] + (pts[i + 1] - pts[i]) * (u * 8 - i)
                    L = W * (0.36 - 0.10 * abs(f)) * math.sin(math.pi * min(0.30 + 0.66 * (1 - (u - 0.30) / 0.69), 1)) ** 0.9 * (1.05 - 0.72 * (u - 0.30) / 0.69)
                    for side in (-1, 1):
                        c = math.radians(-90 + side * (72 - 22 * (u - 0.3)))
                        base = mix(np.array((0.36, 0.46, 0.21)), np.array((0.62, 0.47, 0.24)), np.float64(np.clip(rng.normal(0.18, 0.22), 0, 0.9))) * t * rng.uniform(0.88, 1.12)
                        m = 17
                        for g in range(m):
                            v = (g + 1) / m
                            o2 = o + d_(c + side * 0.20 * v) * L * v + np.array((0, 26 * v * v))
                            l = L * 0.24 * min(1.0, 1.25 * (1.04 - v)) * min(1.0, 0.5 + v * 3)
                            for s2 in (-1, 1):
                                e = c + side * 0.2 * v + s2 * 1.12
                                tip = o2 + d_(e) * l
                                nn = d_(e + math.pi / 2) * L * 0.021
                                p.poly([keep(x) for x in (o2 - nn, (o2 + tip) / 2 - nn, tip, (o2 + tip) / 2 + nn, o2 + nn)], base * (1.12 if s2 * side < 0 else 0.88))
                            if g:
                                p.trait(keep(prev), keep(o2), 5, base * 0.7)
                            prev = o2
        else:                                                                                           # lin et bleuets
            vert = [(0.46, 0.53, 0.33), (0.40, 0.48, 0.30), (0.52, 0.57, 0.37)]
            for k in range(70):
                f = rng.uniform(-1, 1)
                _lame(p, (cx + f * W * 0.26, y1), math.radians(-90 + 7 * f + rng.uniform(-6, 6)), H * rng.uniform(0.25, 0.62), 6.5, np.asarray(vert[rng.integers(3)]) * rng.uniform(0.55, 1.0), 0.5)
            for k in range(30):
                f = (k * 0.618 % 1) * 2 - 1
                pts, b = _brin(p, (cx + f * W * 0.24, y1), math.radians(-90 + 5.5 * f), H * rng.uniform(0.56, 0.90) * (1 - 0.10 * abs(f)), 6, (0.50, 0.55, 0.34), 0.10)
                z = keep(np.array(pts[-1]))
                if k % 3:                                                                                    # lin : cinq pétales pâles
                    r = 30 * rng.uniform(0.85, 1.1)
                    pl = rng.uniform(0.5, 0.95)
                    for j in range(5):
                        c = j * 1.2566 + 0.3
                        p.poly([keep(z + r * np.array((math.cos(c + e) * g, pl * math.sin(c + e) * g))) for e, g in ((0, 0.1), (-0.5, 0.75), (-0.28, 1.0), (0.28, 1.0), (0.5, 0.75))], np.asarray((0.50, 0.62, 0.86)) * rng.uniform(0.88, 1.10))
                    p.poly(ron(z, 6), (0.92, 0.90, 0.70))
                else:                                                                                        # bleuet : une couronne effrangée
                    for j in range(22):
                        c = j * 0.2856 + rng.normal(0, 0.08)
                        e = z + 36 * np.array((math.cos(c), 0.72 * math.sin(c))) * rng.uniform(0.75, 1.0)
                        p.trait(z, keep(e), 5.5, np.asarray((0.24, 0.33, 0.76)) * rng.uniform(0.85, 1.2))
                    p.poly(ron(z, 11), (0.42, 0.26, 0.56))
                    p.poly([keep(x) for x in (z + (-9, 6), z + (9, 6), z + (7, 34), z + (-7, 34))], (0.42, 0.47, 0.32))
        toutes[(q // 4) * 1024:(q // 4 + 1) * 1024, (q % 4) * 512:(q % 4 + 1) * 512] = p.image((512, 1024))
    return toutes, None, 0


NATURE = ('chenaie', 'feuillu', 'aiguille', 'ecorce1', 'ecorce2', 'ecorce3', 'mousse', 'lierre', 'palmes', 'eventail', 'stipe', 'baies', 'broussaille', 'tapis', 'fleurs', 'schiste', 'granit', 'moisson')
M.MAKERS.update({k: globals()[k] for k in NATURE})


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    V.make(sys.argv[1], sys.argv[2:] or NATURE)
