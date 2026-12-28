"""Matières peintes des humains : aciers, mailles, draps, gambisons, brocarts, cuirs, cuivres.
Une recette reçoit les points de texture (opus_peinture.Texels) et rend (couleurs, relief)."""
import math

import numpy as np

import opus_lib as L
import opus_matieres as M
import opus_peinture as T
from atelier import SHOULDER

F = np.float32


def c3(*v):
    return np.asarray(v, F)


# --- Métaux ------------------------------------------------------------------------

def acier(t, dark=(30, 31, 36), light=(136, 139, 148), polish=0.75, rust=0.12, seed=0, dents=0.6, scratch=0.5, tint=None, grime=(34, 30, 30), rust_color=(120, 66, 38), edge=1.0, soot=0.0, rim=True):
    """Tôle d'acier polie : reflets peints (sol sombre, horizon clair, ciel), bosses, rayures,
    arêtes brillantes, crasse et rouille dans les creux. soot : noirci au feu."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 7, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 24, 3, seed + 2), P)
    d1, _, _ = L.pmap(lambda p: L.cells(p, 34, seed + 3), P)
    dent = L.step(0.60, 0.05, d1) * dents
    tilt = t.N[:, 1] + 0.13 * a + 0.08 * b * dents - 0.10 * dent
    mirror = np.interp(tilt, [-1.0, -0.40, -0.12, 0.02, 0.16, 0.34, 0.62, 1.0], [0.42, 0.10, 0.12, 0.30, 0.66, 0.42, 0.40, 0.80]).astype(F)
    # deux reflets francs : le soleil devant à gauche, un liseré de ciel derrière à droite
    wob = t.N + 0.10 * np.stack([b, a, -b], 1)
    s1 = np.clip(wob @ L.unit(np.array([-0.52, 0.42, -0.74], F)), 0, 1) ** 11
    s2 = np.clip(wob @ L.unit(np.array([0.90, 0.10, -0.12], F)), 0, 1) ** 9
    v = 0.26 + (mirror - 0.36) * 0.62 * polish + 0.62 * s1 * polish + 0.34 * s2 * polish + 0.08 * b
    c = L.mix(dark, light, np.clip(v, 0, 1.15))
    c = c * L.mix((1, 1, 1), (1.12, 1.0, 0.86), L.step(0.05, -0.6, t.N[:, 1]) * 0.7)   # la terre s'y reflète
    if tint is not None:
        c = L.mix(c, np.asarray(tint, F) * (0.5 + 0.7 * v)[:, None], 0.35)
    g = L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([P[:, 0] * 60 + P[:, 1] * 420, P[:, 1] * 60 - P[:, 0] * 420, P[:, 2] * 110], 1).astype(F))
    line = L.step(0.60, 0.82, g) * scratch * t.fine(0.0022)
    c = L.mix(c, np.minimum(c * 1.45 + 16, 255), line * 0.45)
    h = -0.0009 * dent + 0.0002 * b
    if soot:
        s = L.step(-0.35, 0.30, a * 0.8 + 0.5 * b + 0.25)
        c = L.mix(c, c * 0.42 + c3(10, 9, 9), s * soot)
    if rust:
        r = L.pmap(lambda p: L.fbm(p, 20, 4, seed + 5), P) - np.clip(t.C1, -300, 300) * 0.0010 - np.clip(t.C2, -120, 120) * 0.0010
        w = L.step(0.52 - rust * 0.55, 0.72 - rust * 0.45, r)
        red = np.asarray(rust_color, F) * (0.80 + 0.45 * L.step(-0.4, 0.5, b))[:, None]
        c = L.mix(c, red, w * 0.80)
        h = h + 0.0004 * w
    c = L.mix(c, grime, L.step(-40, -420, t.C1) * 0.62 + L.step(-18, -110, t.C2) * 0.30)
    c = L.mix(c, np.minimum(np.asarray(light, F) * 1.22, 255), L.step(60, 330, t.C1) * 0.72 * edge)
    return tranche(t, c, h, np.asarray(light, F) * 1.15) if rim else (c, h)


def tranche(t, c, h, bright, width=0.0034, groove=0.0092, dark=0.50, deep=0.0011):
    """Bord d'une plaque posée par habits.coque ou fut : arête usée claire, puis une gorge."""
    d = t.G - 1
    on = ((t.G > 0.9995) & (t.G < 1.9)).astype(F)
    c = L.mix(c, np.minimum(np.asarray(bright, F), 255), on * L.step(width, width * 0.25, d) * 0.72)
    if groove:
        g = np.exp(-(((d - groove) / 0.0016) ** 2)) * on * t.fine(0.0030)
        c = c * (1 - dark * g)[:, None]
        h = h - deep * g
    return c, h


def laiton(t, low=(98, 66, 28), high=(222, 172, 86), seed=0, verdigris=0.25, polish=0.7, green=(84, 130, 112), dents=0.4):
    """Laiton, bronze ou dorure : reflets chauds, vert-de-gris dans les creux."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 9, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 40, 3, seed + 2), P)
    tilt = t.N[:, 1] + 0.18 * a + 0.08 * b
    mirror = np.interp(tilt, [-1.0, -0.40, -0.12, 0.02, 0.16, 0.36, 0.62, 1.0], [0.30, 0.10, 0.22, 0.60, 1.0, 0.62, 0.52, 0.90]).astype(F)
    c = L.mix(low, high, np.clip(0.48 + (mirror - 0.48) * polish + 0.12 * b, 0, 1))
    c = L.mix(c, c3(120, 62, 30), L.step(0.10, 0.45, -a) * 0.25)
    if verdigris:
        w = L.step(0.40 - verdigris * 0.6, 0.62 - verdigris * 0.4, 0.8 * a + 0.5 * b - np.clip(t.C1, -300, 300) * 0.0012)
        c = L.mix(c, np.asarray(green, F) * (0.85 + 0.4 * b)[:, None], w * 0.78)
    c = L.mix(c, np.asarray(low, F) * 0.42, L.step(-40, -420, t.C1) * 0.66 + L.step(-18, -110, t.C2) * 0.28)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.18 + 10, 255), L.step(60, 330, t.C1) * 0.75)
    d1, _, _ = L.pmap(lambda p: L.cells(p, 60, seed + 3), P)
    return tranche(t, c, -0.0006 * L.step(0.6, 0.1, d1) * dents, np.asarray(high, F) * 1.15)


def _plan(t, center=(0.0, 0.0), radius=0.19, dome=0.72):
    """Coordonnées (autour, vers le bas) en mètres d'un point du corps, pour les motifs répétés ;
    à plat sur les épaules."""
    a = np.arctan2(t.P[:, 0] - F(center[0]), -(t.P[:, 2] - F(center[1])))
    u, v = a * F(radius), -t.P[:, 1]
    top = np.abs(t.N[:, 1]) > dome
    return np.where(top, t.P[:, 0], u), np.where(top, np.abs(t.P[:, 2] - F(center[1])) + v, v)


def anneaux(u, v, r=0.0074, wire=0.0021):
    """Cotte de mailles : (hauteur, éclairage, trou) des anneaux au point (u, v)."""
    du, dv = r * 1.78, r * 1.24
    best = np.full(len(u), -1.0, F)
    lit = np.zeros(len(u), F)
    row0 = np.floor(v / dv).astype(int)
    for dr in (-1, 0, 1, 2):
        row = row0 + dr
        off = (row % 2) * 0.5
        col0 = np.floor(u / du - off).astype(int)
        for dc in (0, 1):
            cu, cv = (col0 + dc + off) * du, row * dv
            x, y = (u - cu) / r, (v - cv) / r
            rad = np.hypot(x, y)
            d = np.abs(rad - 0.86) * r / wire
            h = np.sqrt(np.clip(1 - d * d, 0, 1)) + 0.55 * y * np.where(row % 2 == 0, 1, 1)   # le bas de l'anneau passe devant
            on = d < 1
            m = on & (h > best)
            best = np.where(m, h, best)
            lit = np.where(m, 0.62 - 0.38 * y / np.maximum(rad, 0.2) + 0.12 * x, lit)
    return best, lit, best < -0.9


def maille(t, dark=(34, 35, 40), light=(140, 143, 151), size=0.0105, center=(0.0, 0.0), radius=0.19, rust=0.18, seed=0, uv=None):
    """Cotte de mailles rivée, un peu rouillée ; uv : autres coordonnées (autour, vers le bas)."""
    u, v = _plan(t, center, radius) if uv is None else uv
    wob = L.pmap(lambda p: L.fbm(p, 16, 2, seed + 1), t.P)
    u, v = u + 0.0018 * wob, v + 0.0022 * L.pmap(lambda p: L.fbm(p, 13, 2, seed + 2), t.P)
    h, lit, hole = anneaux(u.astype(F), v.astype(F), size, size * 0.285)
    a = L.pmap(lambda p: L.fbm(p, 8, 3, seed + 3), t.P)
    c = L.mix(dark, light, np.clip(lit * (0.84 + 0.30 * a), 0, 1))
    red = L.step(0.40 - 0.5 * rust, 0.66 - 0.4 * rust, a + 0.4 * wob)
    c = L.mix(c, c * c3(1.05, 0.70, 0.48), red * 0.75)
    c = L.mix(c, c3(17, 16, 18), hole.astype(F) * 0.90)
    flat = L.mix(np.asarray(dark, F), np.asarray(light, F), 0.34 * np.ones(len(t), F))   # de loin : gris moyen
    near = t.fine(size * 0.42)
    row = 0.86 + 0.20 * np.sin(v / (size * 2.48) * math.tau) * t.fine(size * 2.0)
    c = L.mix(flat * (row + 0.10 * a)[:, None], c, near)
    c = L.mix(c, c3(20, 18, 18), L.step(-14, -90, t.C2) * 0.45)
    c = L.mix(c, np.minimum(c * 1.28 + 8, 255), L.step(20, 90, t.C2) * 0.45)
    return c, (0.0016 * np.clip(h, 0, 1.4)) * near


# --- Étoffes -----------------------------------------------------------------------

def au_bras(recipe):
    """La même étoffe de l'autre côté de la couture : une pièce du bras est dans le repère de l'épaule,
    mais la boue, la trame et les dessins suivent la hauteur dans celui du modèle."""
    return lambda t: recipe(T.Texels(**{**t.__dict__, 'P': t.P + SHOULDER.astype(F)}))


def drap(t, low, high, seed=0, weave=0.0024, nap=1.0, worn=0.35, dirt=0.35, dirt_color=(60, 48, 38), hem=None, bleach=1.30, mud=None, stripes=None):
    """Drap de laine : trame, bouloches, plis ombrés, usure claire sur les crêtes, crasse en bas.
    hem(points) : distance au bord (m) pour l'ourlet cousu ; mud : (haut, bas) de la boue."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 5, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 42, 3, seed + 2), P)
    x = (P[:, 0] + P[:, 2] * 0.8) / weave
    y = P[:, 1] / weave
    w = np.sin(x * math.pi) * np.sin(y * math.pi) * t.fine(weave * 1.9)
    twill = np.sin((x + y) * math.pi * 0.5) * t.fine(weave * 2.4)
    slub = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([x * 0.25, y * 0.020, P[:, 2] * 0], 1).astype(F)) * t.fine(0.004)
    c = L.mix(low, high, np.clip(0.50 + 0.55 * a + 0.22 * b, 0, 1))
    if stripes is not None:
        c = stripes(t, c)
    c = c * (1 + 0.07 * w + 0.05 * twill + 0.09 * slub * nap)[:, None]
    fade = L.step(0.05, 0.50, L.pmap(lambda p: L.fbm(p, 9, 3, seed + 4), P))
    c = L.mix(c, np.minimum(c * bleach + 10, 255), fade * worn * 0.6)
    c = L.mix(c, np.minimum(c * bleach + 12, 255), L.step(20, 150, t.C1) * worn + L.step(10, 60, t.C2) * worn * 0.45)
    c = c * (1 - 0.36 * L.step(-15, -160, t.C1) - 0.22 * L.step(-8, -60, t.C2))[:, None]
    stain = L.step(0.12, 0.42, L.pmap(lambda p: L.fbm(p, 7, 3, seed + 5), P))
    c = L.mix(c, np.asarray(dirt_color, F), stain * dirt * 0.55)
    h = 0.00018 * w + 0.00022 * slub * nap + 0.00025 * b * nap
    if mud is not None:
        m = L.step(mud[0], mud[1], P[:, 1] + 0.10 * a + 0.05 * b)
        c = L.mix(c, np.asarray(dirt_color, F) * (0.85 + 0.35 * b)[:, None], m * 0.75)
    if hem is not None:
        d = hem(P)
        seam = np.exp(-(((d - 0.015) / 0.0018) ** 2))
        c = c * (1 - 0.30 * seam - 0.10 * L.step(0.016, 0.012, d))[:, None]
        h = h + 0.0009 * L.step(0.0165, 0.0135, d) - 0.0006 * seam
    return c, h


def gambison(t, low, high, quilt=0.040, center=(0.0, 0.0), radius=0.19, seed=0, thread=(176, 156, 118), diamond=False, around=None, **more):
    """Toile matelassée : piqûres verticales (ou en losange), points de fil, bourre qui gonfle."""
    u, v = _plan(t, center, radius) if around is None else around(t)
    c, h = drap(t, low, high, seed, **more)
    lines = [u] if not diamond else [(u + v) * 0.7071, (u - v) * 0.7071]
    for k, q in enumerate(lines):
        g = np.abs(((q / quilt) % 1) - 0.5) * 2         # 1 : la couture
        d = (1 - g) * quilt / 2
        gorge = np.exp(-((d / 0.0042) ** 2))
        c = c * (1 - 0.36 * gorge)[:, None]
        h = h - 0.0024 * gorge + 0.0010 * (1 - g ** 2)
        run = (v if not diamond else lines[1 - k]) / 0.0085
        stitch = np.exp(-((d / 0.0013) ** 2)) * L.step(0.18, 0.30, run % 1) * L.step(0.86, 0.74, run % 1) * t.fine(0.0030)
        c = L.mix(c, np.asarray(thread, F), stitch * 0.75)
        h = h + 0.0010 * stitch
    return c, h


def damas(t, base, figure, seed=0, size=0.115, center=(0.0, 0.0), radius=0.19, thread=0.0):
    """Brocart : grands fleurons répétés, fil brillant sur fond mat (à poser sur drap())."""
    u, v = _plan(t, center, radius)
    x, y = u / size, v / (size * 1.35)
    row = np.floor(y)
    x = x + 0.5 * (row % 2)
    fx, fy = (x % 1) - 0.5, (y % 1) - 0.5
    ax = np.abs(fx)
    r = np.hypot(fx, fy * 1.1)
    ang = np.arctan2(fx, -fy)
    petals = 0.30 + 0.085 * np.cos(ang * 5) + 0.040 * np.cos(ang * 10)
    rose = L.step(0.020, -0.012, r - petals * 0.86) * L.step(0.10, 0.125, np.abs(r - petals * 0.50) + 0.09)
    heart = L.step(0.075, 0.058, r)
    stem = L.step(0.030, 0.014, np.abs(ax - 0.40 - 0.07 * np.sin(fy * math.tau)))
    leaf = L.step(0.10, 0.07, np.hypot((ax - 0.33) * 1.1, (fy - 0.30 * np.sign(fy)) * 1.6))
    f = np.clip(np.maximum(np.maximum(rose, heart), np.maximum(stem, leaf)), 0, 1)
    satin = 0.86 + 0.22 * np.sin(v * 1900) * t.fine(0.0030)
    return f, np.asarray(figure, F) * satin[:, None] * np.ones((len(t), 1), F)


# --- Outils de motif ------------------------------------------------------------------

def melange(t, *zones):
    """Peint plusieurs matières dans un même objet : (masque 0..1 ou None, recette). La première
    est le fond ; les autres passent par-dessus selon leur masque."""
    _, base = zones[0]
    c, h = base(t)
    for where, paint in zones[1:]:
        w = np.clip(where(t), 0, 1)
        m = np.nonzero(w > 0.004)[0]
        if len(m) == 0:
            continue
        c2, h2 = paint(t.part(m))
        c[m] = L.mix(c[m], c2, w[m])
        h[m] = h[m] + (h2 - h[m]) * w[m]
    return c, h


def lisse(recipe, part=0.12):
    """La même recette sans les creux et bosses fins du volume : sur une surface à fine sculpture, ils
    feraient des taches de léopard."""
    def paint(t):
        t.C1 = t.C1 * F(part)
        return recipe(t)
    return paint


def trait(p, line, width, soft=0.0012):
    """1 sur la ligne (n, 3), 0 à côté."""
    return L.step(width / 2 + soft, width / 2 - soft, L.seg_dist(p, np.asarray(line, F))[0])


def galon(t, d, width, ground, thread, freq=0.020, along=None, seed=0):
    """Galon tissé : bande autour de la distance d (0 au milieu), petits losanges. Rend (masque,
    couleurs)."""
    s = along if along is not None else (t.P[:, 0] + t.P[:, 2]) + t.P[:, 1] * 0.0
    on = L.step(width / 2 + 0.0010, width / 2 - 0.0010, np.abs(d))
    x = np.abs(((s / freq) % 1) - 0.5) * 2
    y = np.abs(d) / (width / 2)
    los = L.step(0.12, 0.04, np.abs(x - (1 - y * 1.25))) * (y < 0.72)
    edge = L.step(0.72, 0.80, y)
    c = L.mix(np.asarray(ground, F) * np.ones((len(t), 1), F), np.asarray(thread, F), np.clip(np.maximum(los, edge), 0, 1))
    c = c * (0.90 + 0.16 * np.sin(s * 3000) * t.fine(0.003))[:, None]
    return on, c


def cuir(low, high, **more):
    return lambda t: M.leather(t, low, high, **more)


def fer(low=(58, 56, 56), high=(122, 118, 114), **more):
    return lambda t: M.iron(t, low, high, **more)


# --- Tuiles --------------------------------------------------------------------------------

def lamelle_tile(low, high, edge, seed=0, holes=True, lace=(120, 50, 36), rust=(118, 66, 38), amount=0.3):
    """Lamelle d'armure : v du haut (0) au bas (1), trous et lacets, arête claire, rouille."""
    low, high, edge = (np.asarray(k, F) for k in (low, high, edge))

    def paint(u, v):
        p = np.stack([u * 3, v * 6, u * 0], 1).astype(F)
        n = L.fbm(p, 1.0, 3, seed)
        x = np.abs(u - 0.5) * 2
        c = L.mix(low, high, np.clip(0.25 + 0.75 * v + 0.4 * n - 0.3 * x * x, 0, 1))
        c = L.mix(c, rust, L.step(0.45 - amount, 0.75 - amount, n + 0.35 * (1 - v)) * 0.6)
        c = L.mix(c, edge, np.maximum(L.step(0.88, 0.97, x), L.step(0.93, 0.985, v)) * 0.75)
        if holes:
            for vy in (0.40, 0.56):
                d = np.hypot((x - 0.46) * 0.9, (v - vy) * 2.4)
                c = L.mix(c, (16, 14, 14), L.step(0.115, 0.08, d))
            band = L.step(0.05, 0.03, np.abs(v - 0.48)) * L.step(0.52, 0.46, x)
            c = L.mix(c, np.asarray(lace, F) * (0.9 + 0.25 * np.sin(u * 60))[:, None], band * 0.95)
        return c * (0.45 + 0.55 * L.step(0.0, 0.30, v))[:, None]
    return paint


def bois_tile(low, high, seed=0):
    """Manche de bois : fibres le long (v), usure."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(u, v):
        a = L.gnoise(np.stack([np.cos(u * math.tau) * 6, np.sin(u * math.tau) * 6, v * 3.0], 1).astype(F), seed)
        b = L.gnoise(np.stack([np.cos(u * math.tau) * 20, np.sin(u * math.tau) * 20, v * 7.0], 1).astype(F), seed + 1)
        return L.mix(low, high, np.clip(0.5 + 0.5 * a + 0.35 * b, 0, 1)) * (0.92 + 0.12 * b)[:, None]
    return paint


def uni(color, grain=0.10, seed=0):
    """Couleur unie, un peu de grain (cils, liens, doublures)."""
    color = np.asarray(color, F)

    def paint(t):
        n = L.pmap(lambda p: L.fbm(p, 60, 2, seed), t.P)
        return color * (1 + grain * n)[:, None], np.zeros(len(t), F)
    return paint


def poil(low, mid, high, along=(0, -1, 0), freq=150.0, seed=0, gloss=0.30, frise=False):
    """Barbe, cheveux ou fourrure peints brin à brin dans le sens along ; frise : bouclés."""
    import poils
    way = poils.lay(along)
    return lambda t: poils.fur(t, way, low, mid, high, freq, seed, None, gloss, frise)


def pan_brode(low, high, thread, motif=None, seed=0, wide=0.014, inset=0.010, lining=(60, 44, 34), **more):
    """Pan d'étoffe à galon et motif : motif(V, S) -> part de fil, en mètres (centre, vers le bas)."""
    thread = np.asarray(thread, F)

    def paint(t):
        c, h = drap(t, low, high, seed, **more)
        d = t.G - 1
        face = ((t.G > 0.9995) & (t.G < 1.9)).astype(F)
        band = L.step(wide / 2 + 0.0008, wide / 2 - 0.0008, np.abs(d - inset - wide / 2)) * face
        tress = 0.80 + 0.26 * np.sin((t.S + t.V) * 900) * t.fine(0.006)
        c = L.mix(c, thread * tress[:, None], band * 0.92)
        h = h + 0.0010 * band
        if motif is not None:
            m = np.clip(motif(t.V, t.S), 0, 1) * face
            satin = 0.86 + 0.20 * np.sin((t.S - t.V) * 1500) * t.fine(0.0040)
            c = L.mix(c, thread * satin[:, None], m * 0.94)
            h = h + 0.0009 * m
        return L.mix(c, np.asarray(lining, F) * (0.9 + 0.1 * tress)[:, None], L.step(1.9, 2.1, t.G)), h
    return paint


def chene(t, low=(58, 38, 24), high=(142, 102, 64), pitch=0.066, seed=0, wet=0.3, across=0, stain=None):
    """Planches de chêne, fil vertical : veines longues, flammes, gerces, joints sombres. across :
    axe en travers des planches ; stain(points) : coulures de fer (0 à 1)."""
    P = t.P
    u = P[:, across]
    k = np.floor(u / pitch + 0.5)
    dx = u - k * pitch
    r = np.sin(k * 12.9898 + seed * 3.1) * 43758.5
    r = (r - np.floor(r)).astype(F)
    y = P[:, 1] + r * 3
    side = P[:, 2 if across == 0 else 0]
    bend = L.pmap(lambda p: L.gnoise(p, seed + 1), np.stack([k * 7.3, y * 2.6, k * 0], 1).astype(F))
    veins = np.sin((dx * (150 + 60 * r) + 3.2 * bend + 5.0 * np.cos(y * (3 + 3 * r)) * dx / pitch) * 2.0 + r * 6)
    g1 = L.pmap(lambda p: L.gnoise(p, seed + 2), np.stack([u * 230, y * 5.0, side * 40], 1).astype(F))
    g2 = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([u * 620, y * 13.0, side * 90], 1).astype(F)) * t.fine(0.0028)
    v = 0.44 + 0.14 * veins + 0.26 * g1 + 0.24 * g2 + 0.26 * (r - 0.5)
    c = L.mix(low, high, np.clip(v, 0, 1))
    gerce = L.step(0.52, 0.72, L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([u * 150, y * 2.4, side * 30], 1).astype(F))) * t.fine(0.0035)
    c = c * (1 - 0.55 * gerce)[:, None]
    d = pitch / 2 - np.abs(dx)
    c = L.mix(c, np.minimum(c * 1.28 + 6, 255), np.exp(-(((d - 0.0055) / 0.0022) ** 2)) * 0.55)
    joint = L.step(0.0034, 0.0012, d)
    c = c * (1 - 0.78 * joint)[:, None]
    n = L.pmap(lambda p: L.fbm(p, 5, 3, seed + 9), P)
    c = L.mix(c, (48, 42, 36), L.step(0.08, 0.50, n) * wet)
    if stain is not None:
        c = L.mix(c, (40, 34, 34), np.clip(stain(P), 0, 1) * 0.55)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.28, 255), L.step(50, 300, t.C1) * 0.55)
    return c, -0.0011 * joint - 0.0006 * gerce + 0.0002 * g2


def braises(t, seed=0, hot=(255, 208, 110), mid=(250, 112, 30), cold=(96, 20, 10), size=60.0):
    """Charbons ardents : grains sombres, fentes blanches de chaleur."""
    d1, d2, k = L.pmap(lambda p: L.cells(p, size, seed), t.P)
    e = L.step(0.02, 0.42, d2 - d1)
    n = L.pmap(lambda p: L.fbm(p, 24, 3, seed + 2), t.P)
    c = L.mix(hot, mid, np.clip(e * 1.4 + 0.3 * n, 0, 1))
    return L.mix(c, cold, L.step(0.25, 0.95, e + 0.45 * n + 0.35 * (k - 0.5))), np.zeros(len(t), F)


def flamme_tile(core=(255, 208, 116), mid=(246, 128, 32), tip=(196, 44, 14)):
    """Langue de feu : claire au pied, orange, rouge à la pointe (v)."""
    core, mid, tip = (np.asarray(k, F) for k in (core, mid, tip))

    def paint(u, v):
        n = L.gnoise(np.stack([np.cos(u * math.tau) * 2, np.sin(u * math.tau) * 2, v * 4], 1).astype(F), 3)
        w = v + 0.16 * n
        return L.mix(L.mix(core, mid, L.step(0.05, 0.50, w)), tip, L.step(0.45, 1.0, w))
    return paint


def fil(t, dark=(38, 40, 46), light=(150, 154, 164), seed=0, long=0.9, notch=0.5, rust=0.08, fuller=0.72, tint=None):
    """Lame affûtée (armures.lame_epee) : gorge sombre, arêtes nettes, tranchant blanc, reflets qui
    glissent dans la longueur, ébréchures."""
    x, s = np.clip(t.G, 0, 1), t.S
    p = np.stack([t.V * 0 + np.round(t.V * 40), s * 5.0, x * 1.2], 1).astype(F)
    n = L.pmap(lambda q: L.gnoise(q, seed), p)
    streak = L.pmap(lambda q: L.gnoise(q, seed + 1), np.stack([t.V * 700, s * 14, x * 0], 1).astype(F)) * t.fine(0.0022)
    band = np.exp(-(((s * 3.1 + 0.35 * x + 0.25 * n) % 1 - 0.5) / 0.17) ** 2)     # ciel couché en biais
    v = 0.36 + 0.30 * band + 0.10 * n + 0.10 * streak
    on = L.step(fuller + 0.02, fuller - 0.03, s / max(long, 1e-3))
    v = v - 0.24 * L.step(0.27, 0.20, x) * on + 0.34 * np.exp(-(((x - 0.255) / 0.022) ** 2)) * on
    v = v + 0.18 * L.step(0.77, 0.80, x) + 0.40 * L.step(0.90, 0.985, x)
    c = L.mix(dark, light, np.clip(v, 0, 1.35))
    if tint is not None:
        c = c * (np.asarray(tint, F) / 128)
    d = L.pmap(lambda q: L.gnoise(q, seed + 2), np.stack([t.V * 60, s * 60, x * 6], 1).astype(F))
    c = L.mix(c, np.asarray(dark, F) * 0.8, L.step(0.45, 0.60, d) * L.step(0.86, 0.96, x) * notch)
    if rust:
        r = L.pmap(lambda q: L.fbm(q, 26, 3, seed + 3), t.P)
        c = L.mix(c, (96, 60, 42), L.step(0.55 - rust, 0.75 - rust, r + 0.25 * L.step(0.12, 0.0, s)) * 0.7)
    return c, 0.0006 * L.step(0.27, 0.24, x) * -on


def fournaise(t, seed=0, core=(255, 142, 46), mid=(228, 80, 14), low=(142, 26, 8), dark=(54, 10, 7), size=9.0):
    """Feu vu par une fente : clarté d'un seul tenant, plus rouge vers le bas, quelques charbons."""
    n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.45, 1], F), size * 3, 3, seed), t.P)
    m = L.pmap(lambda p: L.fbm(p, size * 6, 3, seed + 4), t.P)
    v = np.clip(0.62 + 0.75 * n, 0, 1)
    c = L.mix(L.mix(low, mid, L.step(0.10, 0.52, v)), core, L.step(0.52, 0.95, v))
    return L.mix(c, dark, L.step(0.30, 0.46, m) * 0.75), np.zeros(len(t), F)


def pieces_cousues(t, c, h, spots, seed=0, thread=(196, 176, 132)):
    """Rapiéçages : spots, liste de (centre 3D, taille, angle, couleur) cousus à gros points."""
    for k, (at, size, angle, color) in enumerate(spots):
        q = t.P - np.asarray(at, F)
        near = np.nonzero((q * q).sum(1) < (size * 1.7) ** 2)[0]
        if len(near) == 0:
            continue
        n = L.unit(t.N[near].mean(0) + 1e-6)
        u = L.unit(np.cross([0, 1, 0], n) + 1e-6)
        w = np.cross(n, u)
        x, y = q[near] @ u.astype(F), q[near] @ w.astype(F)
        ca, sa = math.cos(angle), math.sin(angle)
        x, y = x * ca + y * sa, -x * sa + y * ca
        e = np.maximum(np.abs(x) - size * 0.80, np.abs(y) - size) + 0.0016 * L.gnoise(q[near] * F(70), seed + k)
        facing = (t.N[near] @ n.astype(F)) > 0.0   # un pli de la manche ne troue pas la pièce
        on = L.step(0.0012, -0.0012, e) * facing
        weave = (0.92 + 0.10 * np.sin(x * 1300) * np.sin(y * 1300) * t.fine(0.003)[near] + 0.16 * L.fbm(q[near], 30, 3, seed + k))[:, None]
        c[near] = L.mix(c[near], np.asarray(color, F) * weave, on * 0.96)
        run = np.where(np.abs(x) - size * 0.80 > np.abs(y) - size, y, x)
        st = np.exp(-(((e + 0.0040) / 0.0016) ** 2)) * L.step(0.30, 0.42, (run / 0.0105) % 1) * L.step(0.98, 0.86, (run / 0.0105) % 1)
        c[near] = L.mix(c[near], np.asarray(thread, F), st * facing * 0.85 * t.fine(0.0028)[near])
        edge = np.exp(-(((e - 0.0010) / 0.0022) ** 2)) * facing
        c[near] = c[near] * (1 - 0.40 * edge)[:, None]
        h[near] = h[near] + 0.0016 * on
    return c, h


def fourrure_tile(root, mid, tip, seed=0, count=22):
    """Touffes de fourrure (franges, ourlets)."""
    return M.strand_tile(root, mid, tip, seed, count, wave=0.05, gap=0.55)
