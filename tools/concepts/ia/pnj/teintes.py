"""Matières peintes des humains : aciers, mailles, draps, gambisons, brocarts, cuirs, cuivres.
Une recette reçoit les points de texture (opus_peinture.Texels) et rend (couleurs, relief)."""
import math

import numpy as np

import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32


def c3(*v):
    return np.asarray(v, F)


# --- Métaux ------------------------------------------------------------------------

def acier(t, dark=(52, 56, 64), light=(188, 194, 202), polish=0.75, rust=0.12, seed=0, dents=0.6, scratch=0.5, tint=None, grime=(34, 30, 30), rust_color=(120, 66, 38), edge=1.0, soot=0.0, rim=True):
    """Tôle d'acier polie : reflets peints (sol sombre, horizon clair, ciel), bosses, rayures,
    arêtes brillantes, crasse et rouille dans les creux. soot : noirci au feu."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 7, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 24, 3, seed + 2), P)
    d1, _, _ = L.pmap(lambda p: L.cells(p, 34, seed + 3), P)
    dent = L.step(0.60, 0.05, d1) * dents
    tilt = t.N[:, 1] + 0.16 * a + 0.10 * b * dents - 0.10 * dent
    mirror = np.interp(tilt, [-1.0, -0.40, -0.12, 0.02, 0.16, 0.34, 0.62, 1.0], [0.34, 0.12, 0.20, 0.52, 0.92, 0.60, 0.50, 0.86]).astype(F)
    v = 0.46 + (mirror - 0.46) * polish + 0.10 * b
    c = L.mix(dark, light, np.clip(v, 0, 1))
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
    on = (t.G > 0.9995).astype(F)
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


def maille(t, dark=(44, 46, 52), light=(168, 172, 180), size=0.0074, center=(0.0, 0.0), radius=0.19, rust=0.18, seed=0, uv=None):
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
    near = t.fine(size * 0.50)
    c = L.mix(flat * (0.9 + 0.3 * a)[:, None], c, near)
    c = L.mix(c, c3(20, 18, 18), L.step(-14, -90, t.C2) * 0.45)
    c = L.mix(c, np.minimum(c * 1.28 + 8, 255), L.step(20, 90, t.C2) * 0.45)
    return c, (0.0016 * np.clip(h, 0, 1.4)) * near


# --- Étoffes -----------------------------------------------------------------------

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
