"""Chevalier maudit n° 1 d'Opus : le Gisant.

La statue couchée d'un tombeau s'est relevée. Elle porte encore sa dalle dans le dos et, derrière la
tête, la rosace de la chapelle : le vitrail luit tout seul. Son visage de pierre dort toujours, mais
une moitié s'est brisée et l'on voit le mort qu'elle cachait. La malédiction court dans les fêlures.
Son épée, sculptée elle aussi, s'est cassée en morceaux qu'un trait de lumière tient ensemble.

python opus_1.py <copie du jeu> <dossier de sortie> [brouillon] [corps|arme]
"""
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
ONLY = [a for a in sys.argv[3:] if a in ('corps', 'arme')]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(GAME, 'tools/blender'), HERE]
import numpy as np

import armurerie as R
import commun as C
import forme
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.5 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)
VIOLET = ((96, 26, 190), (206, 132, 255))         # la lueur des fêlures, du bord au cœur
STAIN = (112, 58, 178)                            # la pierre qu'elle éclaire

# --- Mesures (hauteur, demi-largeur, devant, derrière) -------------------------------------------------
JUPON = ((0.50, 0.308, 0.238, 0.216), (0.58, 0.302, 0.230, 0.210), (0.74, 0.280, 0.206, 0.196), (0.86, 0.250, 0.184, 0.178), (0.985, 0.206, 0.166, 0.154), (1.10, 0.228, 0.190, 0.160), (1.22, 0.264, 0.208, 0.172), (1.33, 0.290, 0.200, 0.178), (1.43, 0.276, 0.166, 0.165), (1.50, 0.196, 0.132, 0.135), (1.57, 0.112, 0.110, 0.112))
CAMAIL = ((1.34, 0.322, 0.222, 0.200), (1.40, 0.304, 0.200, 0.186), (1.45, 0.262, 0.178, 0.170), (1.51, 0.204, 0.160, 0.154), (1.57, 0.160, 0.152, 0.140), (1.63, 0.142, 0.148, 0.130), (1.69, 0.134, 0.138, 0.124))
HEAD_AT, HEAD = np.array([0.0, 1.690, -0.034]), 0.54
CROSS = (0.0, 1.232, 0.118)                       # croix du buste : x, y, rayon
ROSE = np.array([0.0, 1.872, 0.262])              # centre de la rosace
RING, HUB, PETAL = 0.325, 0.112, 0.222            # rayons : tour, moyeu, centre des huit lobes
JAMB, SPRING, APEX = 0.395, 1.62, 2.44            # l'arc brisé : demi-largeur, naissance, sommet
ARC = ((JAMB ** 2 + (APEX - SPRING) ** 2) / (2 * JAMB))   # son rayon ; centre en x = JAMB - ARC
SLAB = (0.300, 0.585, 1.475, 0.030)               # dalle : demi-largeur, bas, haut, demi-épaisseur


def hem(a):
    """Bas festonné de la cotte d'armes, selon l'angle."""
    k = np.abs(np.mod(a * 17 / math.tau, 1.0) - 0.5) * 2
    return 0.566 + 0.036 * k ** 2.2


def camail_edge(a):
    """Bas du camail, plus long sur la poitrine."""
    c = np.cos(a)
    return 1.415 - 0.052 * np.clip(c, 0, 1) ** 2 - 0.030 * np.clip(-c, 0, 1) ** 2 + 0.004 * np.abs(np.sin(a * 22))


def camail_top(a):
    """Haut du camail : il s'ouvre sous le menton."""
    return 1.655 - 0.092 * L.step(0.55, 0.90, np.cos(a))


def belt_line(a):
    """Milieu du ceinturon, posé sur les hanches."""
    return 0.806 - 0.022 * np.cos(a)


# =============================================================================
# Dalle et rosace
# =============================================================================

def window_lines(x, y):
    """Distance au réseau de pierre de la fenêtre, dans son plan, et demi-largeur du trait."""
    dx, dy = x - ROSE[0], y - ROSE[1]
    r = np.hypot(dx, dy)
    ax = np.abs(x)
    rows = [(np.abs(r - RING), 0.0195), (np.abs(r - HUB), 0.0130)]
    a = np.arctan2(dx, dy)
    k = np.round(a / (math.tau / 8))
    cx, cy = np.sin(k * math.tau / 8) * PETAL, np.cos(k * math.tau / 8) * PETAL
    lobe = PETAL * math.sin(math.pi / 8)
    u, v = dx - cx, dy - cy
    q = np.hypot(u, v)
    rows.append((np.abs(q - lobe), 0.0095))
    b = np.arctan2(u, v) - k * math.tau / 8         # redents : quatre pointes par lobe
    j = np.round((b - math.pi / 4) / (math.pi / 2)) * math.pi / 2 + math.pi / 4
    off = np.abs(np.sin(b - j)) * q
    rows.append((np.maximum(off, np.maximum(q - lobe, lobe * 0.56 - q)), 0.0062))
    arch = np.where(y > SPRING, np.abs(np.hypot(ax - (JAMB - ARC), y - SPRING) - ARC), np.where(y > SLAB[2] - 0.03, np.abs(ax - JAMB), 9.0))
    rows.append((arch, 0.0270))
    for cx, cy, rr in ((0.0, 2.286, 0.060), (0.300, 1.566, 0.066)):
        q = np.hypot(ax - cx, y - cy)
        rows.append((np.abs(q - rr), 0.0105))
        b = np.arctan2(ax - cx, y - cy)
        j = np.round(b / (math.tau / 3)) * math.tau / 3
        rows.append((np.maximum(np.abs(np.sin(b - j)) * q, np.maximum(q - rr, rr * 0.52 - q)), 0.0060))
    rows.append((np.where((ax < JAMB), np.abs(y - (SLAB[2] + 0.004)), 9.0), 0.0240))
    d = np.min([m - w for m, w in rows], 0)
    return np.maximum(d, -0.02)


def build_slab():
    """Dalle du tombeau, écu, réseau de la rosace, pinacles et crochets : une seule pierre."""
    z0 = ROSE[2]
    f = L.Field(L.ticks(-0.50, 0.50, 0.0042 * STEP), L.ticks(0.50, 2.60, 0.0042 * STEP), L.ticks(0.170, 0.352, 0.0042 * STEP))
    X2, Y2 = np.meshgrid(f.ax[0], f.ax[1], indexing='ij')
    net = window_lines(X2, Y2).astype(F)
    zz = np.abs(f.ax[2] - z0)
    for k, z in enumerate(zz):                       # traits de pierre chanfreinés des deux côtés
        f.d[:, :, k] = np.maximum((net + np.maximum(z - 0.012, 0) * 0.72) * 0.82, z - 0.030)
    half, low, high, deep = SLAB
    f.box((0, (low + high) / 2, z0 - 0.004), (half, (high - low) / 2, deep), 0.006, 0.004)
    # derrière : panneau creusé, moulure, écu en relief
    f.box((0, (low + high) / 2 - 0.006, z0 + deep + 0.004), (half - 0.044, (high - low) / 2 - 0.040, 0.0150), 0.004, 0.003, None, 'cut')
    f.box((0, (low + high) / 2 - 0.006, z0 + deep - 0.014), (half - 0.066, (high - low) / 2 - 0.062, 0.0070), 0.004, 0.004)
    f.shape(lambda X, Y, Z: np.maximum(R.heater(X, Y - F(1.402), 0.150, 0.355), np.abs(Z - F(z0 + deep)) - F(0.0165)), (-0.2, 1.0, 0.2), (0.2, 1.45, 0.36), 0.004)
    f.shape(lambda X, Y, Z: np.maximum(np.abs(R.heater(X, Y - F(1.402), 0.150, 0.355) + F(0.013)) - F(0.0055), np.abs(Z - F(z0 + deep + 0.012)) - F(0.0095)), (-0.2, 1.0, 0.2), (0.2, 1.45, 0.36), 0.002)
    f.shape(lambda X, Y, Z: np.maximum(R.cross_pattee(X, Y - F(1.268), F(0.098)), np.abs(Z - F(z0 + deep + 0.012)) - F(0.0110)), (-0.2, 1.0, 0.2), (0.2, 1.45, 0.36), 0.002)
    # pinacles sur leurs consoles
    for s in (-1, 1):
        x = s * (JAMB + 0.012)
        f.path([(s * (SLAB[0] - 0.02), 1.395, z0), (s * 0.352, 1.420, z0), (x, 1.480, z0)], [0.012, 0.024, 0.036], 0.02, 12)
        f.box((x, 1.690, z0), (0.0310, 0.225, 0.0310), 0.004, 0.006)
        for y in (1.485, 1.660, 1.905):
            f.box((x, y, z0), (0.0385, 0.0105, 0.0385), 0.004, 0.003)
        for c in (1.572, 1.785):                      # petites niches sur les faces
            for way in ((0, 0, -1), (0, 0, 1), (s, 0, 0)):
                p = np.array([x, c, z0]) + np.array(way) * 0.033
                f.path([p - (0, 0.055, 0), p + (0, 0.040, 0), p + (0, 0.066, 0)], [0.0125, 0.0125, 0.003], 0.002, 10, 'cut')
        f.shape(lambda X, Y, Z: (np.maximum(np.abs(X - F(x)), np.abs(Z - F(z0))) - np.clip((F(2.200) - Y) * F(0.118), -1, 0.036)) * F(0.95) + np.maximum(F(1.91) - Y, 0), (x - 0.06, 1.88, z0 - 0.06), (x + 0.06, 2.24, z0 + 0.06), 0.003)
        for q in range(4):                            # crochets du pinacle
            y = 1.955 + 0.062 * q
            w = (2.200 - y) * 0.118
            for dx, dz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                f.path([(x + dx * w, y, z0 + dz * w), (x + dx * (w + 0.012), y + 0.014, z0 + dz * (w + 0.012)), (x + dx * (w + 0.017), y + 0.006, z0 + dz * (w + 0.017))], [0.0062, 0.0075, 0.0060], 0.003, 6)
        f.ell((x, 2.212, z0), (0.0150, 0.0180, 0.0150), 0.004)
    # crochets et fleuron de l'arc
    for s in (-1, 1):
        for y in (1.700, 1.812, 1.922, 2.028, 2.130, 2.226, 2.314):
            x = (JAMB - ARC) + math.sqrt(ARC ** 2 - (y - SPRING) ** 2)
            o = L.unit(np.array([x - (JAMB - ARC), y - SPRING, 0]))
            t = np.array([-o[1], o[0], 0])
            p = np.array([x, y, z0]) + o * 0.022
            q = [p, p + o * 0.026 + t * 0.010, p + o * 0.040 + t * 0.030, p + o * 0.030 + t * 0.045, p + o * 0.019 + t * 0.036]
            f.path([v * np.array([s, 1, 1]) for v in q], [0.0150, 0.0125, 0.0130, 0.0115, 0.0060], 0.006, 16, flat=((0, 0, 1), 0.80))
    top = np.array([0, APEX, z0])
    f.path([top - (0, 0.02, 0), top + (0, 0.050, 0)], [0.024, 0.0130], 0.006, 6)
    f.ell(top + (0, 0.058, 0), (0.024, 0.0090, 0.024), 0.004)
    f.path([top + (0, 0.06, 0), top + (0, 0.125, 0)], [0.012, 0.004], 0.006, 6)
    for a in range(4):                                # quatre feuilles
        o = np.array([math.sin(a * math.pi / 2), 0, -math.cos(a * math.pi / 2)])
        f.path([top + (0, 0.066, 0), top + (0, 0.090, 0) + o * 0.026, top + (0, 0.088, 0) + o * 0.045, top + (0, 0.072, 0) + o * 0.046], [0.0100, 0.0115, 0.0095, 0.0050], 0.005, 10)
    # ce que le temps a cassé : un pinacle, un coin, le bas de la dalle, un éclat de rosace
    def broken(planes, freq, deep_, seed):
        def fn(X, Y, Z):
            X, Y, Z = np.broadcast_arrays(X, Y, Z)
            p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
            _, _, k = L.pmap(lambda q: L.cells(q, freq, seed), p)
            n = L.pmap(lambda q: L.fbm(q, 40, 2, seed + 1), p)
            jag = deep_ * (k - 0.5) * 2 + 0.006 * n
            d = np.max([p @ np.array(w[:3], F) - F(w[3]) for w in planes], 0) + jag
            return d.reshape(X.shape).astype(F)
        return fn
    f.shape(broken([(0.35, -0.94, 0.0, -1.780)], 22, 0.020, 3), (0.33, 1.70, 0.17), (0.50, 2.60, 0.352), 0.003, 'cut')      # pinacle droit
    f.shape(broken([(0, 1, 0, 0.640)], 17, 0.040, 5), (-0.5, 0.45, 0.17), (0.5, 0.76, 0.352), 0.003, 'cut')                    # bas de la dalle
    f.shape(broken([(0.75, 0.66, 0, 0.270)], 17, 0.026, 6), (-0.5, 0.45, 0.17), (0.1, 0.96, 0.352), 0.003, 'cut')              # son coin gauche
    f.shape(broken([(0, 0, -1, -0.290), (0.55, 0.83, 0, 1.010)], 20, 0.018, 8), (0.05, 0.6, 0.27), (0.5, 1.30, 0.352), 0.003, 'cut') if False else None
    hole = np.array([ROSE[0] + 0.235, ROSE[1] + 0.120])
    f.shape(broken([(1, 0, 0, hole[0] + 0.070), (-1, 0, 0, -(hole[0] - 0.060)), (0, 1, 0, hole[1] + 0.075), (0, -1, 0, -(hole[1] - 0.060))], 24, 0.020, 9), (0.08, 1.80, 0.17), (0.36, 2.16, 0.352), 0.003, 'cut')
    f.push(lambda p, n: 0.0016 * L.fbm(p, 26, 3, 3) - 0.0040 * L.step(0.26, 0.08, L.cells(p, 26, 6)[0]) * (L.cells(p, 26, 6)[2] > 0.70))
    return f


def shard(points, seed, missing=0.0):
    """Morceau de verre resté dans son lobe : un bout du polygone, à la cassure en pointes."""
    g = random.Random(seed)
    pts = np.asarray(points, float)
    if missing <= 0:
        return pts
    c = pts.mean(0)
    n = len(pts)
    keep = max(int(n * (1 - missing)), 3)
    start = g.randrange(n)
    arc = [pts[(start + k) % n] for k in range(keep)]
    inner = [c + (p - c) * g.uniform(0.15, 0.75) for p in arc[::-1][::2]]
    return np.array(arc + inner)


def build_glass(bag):
    """Vitrail : un verre par lobe et par écoinçon, des deux côtés ; quelques-uns brisés."""
    z = ROSE[2]
    panes = []
    circle = lambda cx, cy, r, n=12: [(cx + r * math.sin(a), cy + r * math.cos(a)) for a in np.arange(n) / n * math.tau]
    panes.append((circle(ROSE[0], ROSE[1], HUB, 16), 0.0))
    lobe = PETAL * math.sin(math.pi / 8)
    for k in range(8):
        a = k * math.tau / 8
        panes.append((circle(ROSE[0] + math.sin(a) * PETAL, ROSE[1] + math.cos(a) * PETAL, lobe), {1: 1.0, 2: 0.45, 5: 0.35}.get(k, 0.0)))
    for k in range(8):                                # entre deux lobes : près du tour, près du moyeu
        a = (k + 0.5) * math.tau / 8
        for r0, r1, wide in ((0.232, RING, 0.30), (HUB, 0.200, 0.26)):
            q = [(ROSE[0] + math.sin(a + b * wide) * r, ROSE[1] + math.cos(a + b * wide) * r) for r, b in ((r1, -1), (r1, -0.5), (r1, 0), (r1, 0.5), (r1, 1), ((r0 + r1) / 2, 0.35), (r0, 0), ((r0 + r1) / 2, -0.35))]
            if r0 < HUB + 0.01:
                q = [(ROSE[0] + math.sin(a + b * wide) * r, ROSE[1] + math.cos(a + b * wide) * r) for r, b in ((r0, -1), (r0, 0), (r0, 1), ((r0 + r1) / 2, 0.40), (r1, 0), ((r0 + r1) / 2, -0.40))]
            panes.append((q, 0.55 if k == 1 and r0 > 0.2 else 0.0))
    panes.append((circle(0, 2.286, 0.060), 0.0))
    for s in (-1, 1):
        panes.append((circle(s * 0.300, 1.566, 0.066), 0.0))
        side = []
        for y in np.linspace(1.640, 2.225, 8):       # écoinçons entre la rosace et l'arc
            side.append((s * ((JAMB - ARC) + math.sqrt(ARC ** 2 - (y - SPRING) ** 2)), y))
        ring = [(ROSE[0] + s * math.sin(a) * RING, ROSE[1] + math.cos(a) * RING) for a in np.linspace(0.12, 2.42, 10)]
        for i in range(7):
            q = [side[i], side[i + 1], ring[len(ring) - 2 - i], ring[len(ring) - 1 - i]]
            panes.append((q, 1.0 if s > 0 and i in (3,) else 0.0))
    for n, (pts, gone) in enumerate(panes):
        if gone >= 1.0:
            continue
        P = shard(pts, n + 3, gone)
        area = 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
        P = P if area > 0 else P[::-1]
        c = P.mean(0)
        for face, dz in ((1, 0.0035), (-1, -0.0035)):
            verts = [(c[0], c[1], z + dz)] + [(x, y, z + dz) for x, y in P]
            m = len(P)
            faces = [(0, 1 + i, 1 + (i + 1) % m) if face > 0 else (0, 1 + (i + 1) % m, 1 + i) for i in range(m)]
            uv = [(2.460 - verts[i][1], verts[i][0]) for t_ in faces for i in t_]
            bag.add('lueur_vitrail', verts, faces, uv)


def glass_paint(t):
    """Verres de couleur, plombs noirs, grisaille et suie : quadrilobes violets et azur sur fond
    contraire, cœurs de rubis, croix d'ambre au moyeu, écoinçons de cobalt."""
    x, y = t.V, 2.460 - t.S
    dx, dy = x - ROSE[0], y - ROSE[1]
    r, a = np.hypot(dx, dy), np.arctan2(dx, dy)
    k = np.round(a / (math.tau / 8))
    cx, cy = np.sin(k * math.tau / 8) * PETAL, np.cos(k * math.tau / 8) * PETAL
    u, v = dx - cx, dy - cy
    q = np.hypot(u, v)
    b = np.arctan2(u, v) - k * math.tau / 8
    lobe = PETAL * math.sin(math.pi / 8)
    violet, azure, cobalt, ruby, amber, plum = (104, 26, 190), (30, 74, 196), (18, 32, 138), (172, 12, 42), (226, 128, 22), (52, 12, 104)
    P = np.stack([x, y, x * 0], 1).astype(F)
    far = np.full(len(t), 9.0, F)                    # distance au plomb le plus proche

    def paint(c, where, colour, edge):
        """Un verre : sa couleur là où where, et son plomb le long de edge."""
        np.minimum(far, np.where(where, np.abs(edge), 9.0), out=far)
        return L.mix(c, colour, where.astype(F))
    d1, d2, ident = L.cells(P, 15, 5)
    c = np.zeros((len(t), 3), F)
    c[:] = cobalt
    c = L.mix(c, azure, L.step(0.55, 0.60, ident) * 0.8)
    c = L.mix(c, plum, L.step(0.25, 0.20, ident) * 0.8)
    np.minimum(far, (d2 - d1) * 0.030, out=far)
    odd = np.mod(k, 2) > 0.5
    inside = q < lobe
    far = np.where(inside, 9.0, far).astype(F)
    foil = R.quatrefoil(q * np.sin(b), q * np.cos(b), lobe * 0.76)
    for on, ground, leaf in ((inside & odd, cobalt, violet), (inside & ~odd, plum, azure)):
        c = paint(c, on, ground, np.where(foil > 0, np.minimum(np.abs(np.sin(2 * b)) * q * 0.7, np.abs(np.cos(2 * b)) * q * 9 + 9), 9.0))
        c = paint(c, on & (foil < 0), leaf, foil)
        c = paint(c, on & (q < lobe * 0.27), ruby, q - lobe * 0.27)
    hub = r < HUB
    far = np.where(hub, 9.0, far).astype(F)
    c = paint(c, hub, plum, np.where(r > HUB * 0.80, np.abs(np.mod(a * 16 / math.tau, 1) - 0.5) * r * 0.39, 9.0))
    c = paint(c, r < HUB * 0.80, ruby, r - HUB * 0.80)
    cross = R.cross_pattee(dx, dy, HUB * 0.72)
    c = paint(c, cross < 0, amber, cross)
    ax = np.abs(x)
    for ox, oy, rr in ((0.0, 2.286, 0.060), (0.300, 1.566, 0.066)):
        d = np.hypot(ax - ox, y - oy)
        w = np.arctan2(ax - ox, y - oy)
        far = np.where(d < rr, 9.0, far).astype(F)
        c = paint(c, d < rr, violet, np.abs(np.sin(1.5 * w + math.pi / 2)) * d)
        c = paint(c, d < rr * 0.50, ruby, d - rr * 0.50)
    # chaque verre : plus clair au milieu, bulles, stries, traits de grisaille ; suie par-dessus
    n = L.fbm(P, 16, 3, 3)
    c = c * (0.62 + 0.62 * L.step(0.001, 0.016, far) + 0.34 * n)[:, None]
    seeds, _, w = L.cells(P, 130, 9)
    c = c * (1 + 0.45 * L.step(0.22, 0.05, seeds) * (w > 0.72))[:, None]
    vine = L.ridges(P, 34, 1, 12)
    c = c * (1 - 0.40 * L.step(0.90, 0.97, vine))[:, None]
    c = L.mix(c, (6, 4, 10), L.step(0.0036, 0.0020, far) * 0.95)
    soot = L.step(0.05, 0.50, L.fbm(P, 8, 3, 8))
    return c * (1 - 0.40 * soot)[:, None], np.zeros(len(t), F)


# =============================================================================
# Corps
# =============================================================================

def build_head():
    """Bassinet et visage endormi, dont un côté s'est brisé sur le crâne du mort."""
    fine = 0.0022 * STEP
    f = L.Field(L.ticks(-0.180, 0.180, 0.0040 * STEP, (-0.150, 0.150, fine)), L.ticks(1.500, 2.030, fine), L.ticks(-0.235, 0.190, 0.0040 * STEP, (-0.225, 0.040, fine)))
    h = C.old_head(f, HEAD_AT, scale=HEAD, age=0.0, gaunt=0.35, frown=0.0, brow=0.60, hook=0.25, nose=0.92, slant=0.02, ears=False, neck=False)
    h.ell((0.072, -0.088, 0.138), (0.066, 0.090, 0.082), 0.060, both=True)            # joues pleines, orbites peu profondes
    h.ell((0.080, 0.020, 0.170), (0.056, 0.040, 0.044), 0.040, both=True)
    h.ell((0.036, -0.082, 0.198), (0.040, 0.056, 0.044), 0.045, both=True)
    # paupières closes, plis doux
    h.ell((0.080, -0.004, 0.184), (0.0405, 0.0360, 0.0370), 0.006, both=True)
    h.stroke([(0.046, -0.010, 0.212), (0.064, -0.021, 0.222), (0.084, -0.024, 0.222), (0.104, -0.019, 0.212), (0.118, -0.008, 0.196)], 0.0075, 0.0060, 0.0022, taper=0.4, n=16, both=True)
    h.stroke([(0.044, 0.014, 0.214), (0.064, 0.026, 0.220), (0.086, 0.028, 0.218), (0.108, 0.020, 0.204)], 0.0070, 0.0036, 0.0010, taper=0.5, n=16, both=True)
    # bassinet pointu, ouvert sur le visage
    helm = L.Field(*f.ax)
    helm.path([(0, 1.690, 0.004), (0, 1.780, 0.002), (0, 1.862, 0.010), (0, 1.934, 0.026), (0, 1.996, 0.040)], [0.137, 0.139, 0.118, 0.068, 0.008], 0.01, 40, flat=((1, 0, 0), 0.955))
    helm.path([(0, 1.640, 0.004), (0, 1.700, 0.004)], [0.134, 0.137], 0.01, 6, flat=((1, 0, 0), 0.955))
    helm.ell((0, 1.688, -0.150), (0.0830, 0.1080, 0.105), 0.006, None, 'cut')
    helm.ell((0, 1.560, -0.150), (0.0830, 0.0900, 0.105), 0.020, None, 'cut')
    rim = [(-0.080, 1.560, -0.098), (-0.0860, 1.640, -0.104), (-0.0800, 1.735, -0.110), (-0.048, 1.788, -0.124), (0, 1.803, -0.131), (0.048, 1.788, -0.124), (0.0800, 1.735, -0.110), (0.0860, 1.640, -0.104), (0.080, 1.560, -0.098)]
    helm.path(rim, 0.0085, 0.004, 60)
    # arête du bassinet, bandeau d'orfèvre
    helm.path([(0, 1.806, -0.134), (0, 1.880, -0.106), (0, 1.945, -0.044), (0, 1.998, 0.036)], [0.006, 0.007, 0.007, 0.006], 0.008, 24)
    ring = [(0.1385 * math.sin(a), 1.812 - 0.006 * math.cos(a), 0.006 - 0.143 * math.cos(a)) for a in np.linspace(0, math.tau, 49)]
    helm.path(ring, 0.0130, 0.004, 96)
    for k in range(16):
        a = math.tau * (k + 0.5) / 16
        helm.ell((0.149 * math.sin(a), 1.812 - 0.006 * math.cos(a), 0.006 - 0.153 * math.cos(a)), (0.0095, 0.0115, 0.0095) if k % 2 else (0.0125, 0.0070, 0.0125), 0.003)
    for k in range(11):                               # couronne à fleurons ; quelques-uns sont tombés
        a = math.tau * k / 11 + 0.10
        if k in (0, 4, 10):
            continue
        o, side = np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
        p = np.array([0.1435 * math.sin(a), 1.822, 0.006 - 0.1475 * math.cos(a)])
        tall = 0.066 if k % 2 else 0.046
        helm.path([p, p + (0, tall * 0.62, 0) + o * 0.004, p + (0, tall, 0) + o * 0.010], [0.0085, 0.0062, 0.0028], 0.003, 8)
        for q in (-1, 1):
            helm.path([p + (0, tall * 0.42, 0) + o * 0.003, p + (0, tall * 0.62, 0) + side * q * 0.013 + o * 0.005, p + (0, tall * 0.52, 0) + side * q * 0.0205 + o * 0.007], [0.0052, 0.0062, 0.0032], 0.003, 8)
    f.d = np.minimum(f.d, helm.d)
    # la cassure : tout le côté -x du visage, par éclats
    skull_at = HEAD_AT + np.array([0, 0.010, 0.016])

    def gone(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        p = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
        n = L.pmap(lambda q: L.gnoise(q * 24, 4), p)
        jag = 0.026 * (np.abs(n) - 0.30) + 0.004 * L.pmap(lambda q: L.gnoise(q * 70, 6), p)
        low = np.clip(F(1.690) - p[:, 1], 0, 1)                                    # la bouche et le menton restent entiers
        d = np.max([p[:, 0] - F(-0.027) + 0.22 * np.clip(p[:, 1] - F(1.690), 0, 1) + 0.50 * low, F(1.548) - p[:, 1] - 0.30 * p[:, 0], p[:, 1] - F(1.846) - 0.45 * p[:, 0], F(-0.200) - p[:, 0], p[:, 2] - F(-0.002)], 0) + jag
        return d.reshape(X.shape).astype(F)
    whole = f.copy()
    f.shape(gone, (-0.180, 1.51, -0.235), (0.05, 1.90, 0.03), 0.002, 'cut')
    f.push(lambda p, n: 0.0010 * L.fbm(p, 60, 3, 4))
    cracks = R.fracture(f, h.at(0.006, 0.10, 0.215), (0.8, 0.9, 0), 0.20, 3, 0.017, 0.7, 0.35) + R.fracture(f, h.at(0.010, -0.060, 0.29), (0.9, -0.15, 0.2), 0.12, 5, 0.013, 0.7, 0.3) + R.fracture(f, (-0.070, 1.858, -0.085), (0.10, 0.9, 0.7), 0.17, 7, 0.018, 0.7, 0.4)
    skull = K.human_skull(0.0018 * STEP)
    return f, h, cracks, skull, skull_at, whole


def build_body():
    print('dalle', flush=True)
    slab = build_slab()
    print('corps', flush=True)
    s_ = 0.0046 * STEP
    f = L.Field(L.ticks(-0.535, 0.535, s_), L.ticks(0.49, 1.70, s_), L.ticks(-0.262, 0.262, s_))
    jupon = C.Sheath(0.48, 1.70, lambda Y, Q: C.oval(Y, Q, JUPON) + C.drape(Y, Q, 0.99, 0.50, 17, 0.024, 3, start=0.55, hollow=0.12))
    mailed = C.Sheath(0.48, 1.70, lambda Y, Q: C.oval(Y, Q, JUPON) - 0.017 + 0.6 * C.drape(Y, Q, 0.99, 0.50, 17, 0.024, 3, start=0.55, hollow=0.12))
    collar = C.Sheath(1.30, 1.70, lambda Y, Q: C.oval(Y, Q, CAMAIL) + 0.004 * np.sin(Q * 7 + 1) * np.sin(Y * 40))
    f.shape(lambda X, Y, Z: np.maximum(mailed.dist(X, Y, Z), F(0.532) + F(0.006) * np.sin(np.arctan2(X, -Z) * 23) - Y), (-0.32, 0.49, -0.27), (0.32, 0.80, 0.26), 0.003)
    f.shape(lambda X, Y, Z: np.maximum(jupon.dist(X, Y, Z), hem(np.arctan2(X, -Z)).astype(F) - Y), (-0.34, 0.49, -0.27), (0.34, 1.62, 0.26), 0.002)
    f.shape(lambda X, Y, Z: np.maximum(mailed.dist(X, Y, Z, -0.030), Y - F(0.62)), (-0.32, 0.45, -0.27), (0.32, 0.66, 0.26), 0.010, 'cut')
    f.shape(lambda X, Y, Z: np.maximum(collar.dist(X, Y, Z), np.maximum(camail_edge(np.arctan2(X, -Z)).astype(F) - Y, Y - camail_top(np.arctan2(X, -Z)).astype(F))), (-0.36, 1.30, -0.27), (0.36, 1.70, 0.26), 0.003)
    f.box((0, 1.215, 0.205), (0.175, 0.200, 0.040), 0.02, 0.045)          # le dos tient à la dalle
    for s in (-1, 1):                                                       # épaulières à trois lames
        for k in range(3):
            f.ell((s * (0.352 + 0.034 * k), 1.470 - 0.050 * k, 0.004), (0.158 - 0.016 * k, 0.066, 0.152 - 0.008 * k), 0.003, (0, 0, -s * (0.28 + 0.13 * k)))
    # coussin de pierre sous la nuque
    f.ell((0, 1.600, 0.176), (0.205, 0.082, 0.062), 0.02)
    f.path([(-0.212, 1.600, 0.176), (-0.216, 1.668, 0.176), (0, 1.690, 0.176), (0.216, 1.668, 0.176), (0.212, 1.600, 0.176)], 0.0085, 0.006, 40)
    for s in (-1, 1):
        f.path([(s * 0.214, 1.664, 0.176), (s * 0.242, 1.690, 0.174), (s * 0.262, 1.664, 0.172)], [0.010, 0.0165, 0.0060], 0.004, 12)
        for k in range(4):
            f.stroke([(s * (0.10 + 0.03 * k), 1.640 - 0.012 * k, 0.12), (s * (0.150 + 0.02 * k), 1.622 - 0.016 * k, 0.13)], 0.010, 0.005, 0.002, n=10)
    # ceinturon de plaques, croix en relief, lacets
    def reliefs(p, n):
        a, r, _ = jupon.polar(p)
        y = p[:, 1]
        dy = np.abs(y - belt_line(a))
        k = np.abs(np.mod(a * 19 / math.tau, 1.0) - 0.5) * 2
        plaque = L.step(0.030, 0.026, dy) * L.step(0.93, 0.84, k)
        band = L.step(0.022, 0.018, dy) * 0.35
        out = 0.0125 * np.maximum(plaque, band) * (y < 0.90)
        d = R.cross_pattee(p[:, 0] - CROSS[0], y - CROSS[1], CROSS[2])
        out = out + 0.0085 * L.step(0.0035, -0.0035, d) * (p[:, 2] < 0)
        return out + 0.0014 * L.fbm(p, 30, 3, 3) - 0.0035 * L.step(0.24, 0.08, L.cells(p, 24, 6)[0]) * (L.cells(p, 24, 6)[2] > 0.74)
    f.push(reliefs)
    core = np.array([0.012, CROSS[1] + 0.010, -0.23])
    cracks = []
    for way, ln, seed in (((-0.55, 1.0, 0), 0.34, 11), ((0.95, 0.55, 0), 0.40, 12), ((0.35, -1.0, 0), 0.55, 13), ((-1.0, -0.42, 0), 0.40, 14)):
        cracks += R.fracture(f, core, way, ln, seed, 0.026, 0.66, 0.34)
    cracks += R.fracture(f, (0.41, 1.53, 0.04), (0.5, -0.8, -0.5), 0.22, 15, 0.022) + R.fracture(f, (-0.40, 1.54, -0.02), (-0.4, -0.7, 0.5), 0.22, 16, 0.022)
    outline = [f.settle(np.stack([line[:, 0] + CROSS[0], line[:, 1] + CROSS[1], np.full(len(line), float(f.front(CROSS[0], CROSS[1])[2]))], 1)) for line in R.cross_outline(CROSS[2] * 1.035)]
    slab_cracks = []
    for start, way, ln, seed in (((0.05, 1.27, 0.30), (0.75, 0.80, 0), 0.46, 21), ((0.0, 1.22, 0.30), (-0.25, -1.0, 0), 0.62, 22), ((-0.02, 1.30, 0.30), (-0.8, 0.45, 0), 0.34, 23)):
        slab_cracks += R.fracture(slab, start, way, ln, seed, 0.028, 0.62, 0.32)
    print('tête', flush=True)
    hf, hd, head_cracks, skull, skull_at, whole = build_head()
    print('allègement', flush=True)
    body = f.object('gisant', 'roche_corps', 10500, lambda p: np.where((p[:, 2] < 0) & (p[:, 1] > 1.02), 0.7, 1.0))
    L.cull(body, lambda p: (np.abs(p[:, 0]) < 0.10) & (p[:, 1] > 1.60) & (p[:, 2] < 0.10))
    stone = slab.object('dalle', 'roche_dalle', 11600, lambda p: np.where(p[:, 1] > 1.46, 0.55, 1.0), keep_largest=False)
    R.crumbs(stone)
    head = hf.object('tete', 'roche_tete', 6200, lambda p: np.where((p[:, 2] < -0.06) & (np.abs(p[:, 0]) < 0.10) & (p[:, 1] < 1.80), 0.45, 1.0), keep_largest=False)
    R.crumbs(head, 200)
    L.cull(head, lambda p: p[:, 1] < 1.545 + 0 * p[:, 0] if False else (p[:, 1] < 1.60) & (p[:, 2] > -0.10))
    bone = skull.object('crane', 'os_crane', 2000)
    L.cull(bone, lambda p: (p[:, 0] > 0.030) | (p[:, 2] > 0.030))
    L.place(bone, skull_at, (0, 0.05, 0), 1.24)
    mane = R.lion(0.0026 * STEP)
    muzzle = mane.object('lion_d', 'roche_lion', 1500, lambda p: np.where(p[:, 2] < -0.03, 0.6, 1.0))
    other = L.twin(muzzle, 'lion_g')
    for s, ob in ((1, muzzle), (-1, other)):
        way = L.unit((s * 0.52, 0.10, -0.85))
        L.place(ob, f.cast(np.array([s * 0.400, 1.462, 0.0]) + way * 0.4, -way) + way * 0.020, scale=1.0, matrix=L.aim(way))
    glow, glass, eye = L.Kitbag(), L.Kitbag(), L.Kitbag()
    R.veins(glow, 'lueur_felure', f, cracks, 0.0034)
    R.veins(glow, 'lueur_felure', slab, slab_cracks, 0.0034)
    R.veins(glow, 'lueur_felure', hf, head_cracks, 0.0020)
    for line in outline:
        L.tube(glow, 'lueur_felure', f.settle(line, 0.0006), 0.0046, 3, up=f.normal(line, 0.02).astype(float), flat=1.2)
    lash = hf.settle(hd.pts([(0.048, -0.012, 0.214), (0.064, -0.021, 0.224), (0.084, -0.024, 0.224), (0.104, -0.019, 0.214), (0.116, -0.010, 0.200)]))
    L.tube(glow, 'lueur_felure', L.spline(lash, 9), [0.0006, 0.0013, 0.0015, 0.0013, 0.0005], 3, up=hf.normal(L.spline(lash, 9), 0.01).astype(float))
    build_glass(glass)
    K.ball(eye, 'lueur_oeil', skull_at + L.turn(0, 0.05, 0) @ np.array([-0.0275, -0.010, -0.052]) * 1.24, 0.0128, (0, 0, -1), 6, 12)
    corps = [body, stone, head, bone, muzzle, other] + glow.objects('lueurs', 60) + glass.objects('verres', 80, fix=False) + eye.objects('oeil', 85)
    return corps, dict(f=f, jupon=jupon, mailed=mailed, collar=collar, cracks=cracks, slab_cracks=slab_cracks, head_cracks=head_cracks, hd=hd, whole=whole, outline=outline)


# =============================================================================
# Bras et jambes
# =============================================================================

def build_arm():
    print('bras', flush=True)
    f = L.Field(L.ticks(-0.135, 0.135, 0.0032 * STEP), L.ticks(-0.840, 0.120, 0.0032 * STEP), L.ticks(-0.150, 0.165, 0.0032 * STEP))
    f.path([(0, -0.628, -0.002), (0, -0.590, -0.001), (0, -0.505, 0.003)], [0.043, 0.050, 0.083], 0.006, 16)      # manchette en sablier
    f.path([(0, -0.555, 0.001), (0, -0.480, 0.003)], [0.044, 0.079], 0.004, 8, 'cut')
    f.path([(0.0835 * math.sin(a), -0.505, 0.003 - 0.0835 * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0058, 0.003, 64)
    f.path([(0, -0.370, 0.012), (0, -0.440, 0.006), (0, -0.560, 0.001)], [0.062, 0.069, 0.049], 0.006, 16)
    f.ell((0, 0.004, 0), (0.096, 0.094, 0.098), 0.01)
    f.path([(0, -0.030, 0), (0, -0.170, 0.004), (0, -0.320, 0.012)], [0.090, 0.082, 0.063], 0.010, 18)
    for y, r in ((-0.075, 0.0945), (-0.130, 0.0900), (-0.185, 0.0850)):     # lames du haut du bras
        f.path([(r * math.sin(a), y + 0.010 * math.cos(a), 0.004 - r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0055, 0.006, 64)
    f.ell((0, -0.352, 0.018), (0.076, 0.062, 0.078), 0.004)                  # cubitière
    f.path([(0, -0.352, 0.070), (0, -0.344, 0.128)], [0.030, 0.003], 0.012, 6)
    for s in (-1, 1):                                                         # rosaces de coude
        f.ell((s * 0.079, -0.352, 0.012), (0.0125, 0.050, 0.050), 0.003)
        for k in range(8):
            a = math.tau * k / 8
            f.stroke([(s * 0.090, -0.352 + 0.014 * math.cos(a), 0.012 + 0.014 * math.sin(a)), (s * 0.088, -0.352 + 0.048 * math.cos(a), 0.012 + 0.048 * math.sin(a))], 0.0062, 0.0040, 0.001, taper=0.2, n=6)
        f.ell((s * 0.0905, -0.352, 0.012), (0.0070, 0.0110, 0.0110), 0.002)
    grip = R.fist(f, 0.0188, 0.0205)
    f.path([(0, -0.600, -0.002), (0, -0.655, -0.010)], [0.040, 0.044], 0.012, 6)
    for p, o in R.knuckles(grip)[::2]:                                        # gadelings
        f.path([p - o * 0.006, p + o * 0.013], [0.0085, 0.0015], 0.003, 5)
    f.push(lambda p, n: 0.0010 * L.fbm(p, 38, 3, 5) - 0.0030 * L.step(0.24, 0.08, L.cells(p, 30, 6)[0]) * (L.cells(p, 30, 6)[2] > 0.76))
    cracks = R.fracture(f, (0.03, -0.12, -0.10), (0.2, -1, 0.1), 0.30, 31, 0.022, 0.7, 0.4) + R.fracture(f, (0, -0.40, -0.08), (0.15, -1, 0), 0.30, 33, 0.020, 0.7, 0.35) + R.fracture(f, (-0.05, -0.10, 0.07), (-0.2, -1, 0.1), 0.24, 35, 0.022, 0.7, 0.3)
    arm = f.object('bras', 'roche_bras', 4300, lambda p: np.where(p[:, 1] < -0.62, 0.55, 1.0))
    L.cull(arm, lambda p: (p[:, 1] > -0.555) & (p[:, 1] < -0.50) & (np.hypot(p[:, 0], p[:, 2]) < 0.040))
    glow = L.Kitbag()
    R.veins(glow, 'lueur_felure', f, cracks, 0.0030)
    return [arm] + glow.objects('lueurs_bras', 60), dict(f=f, cracks=cracks)


def build_leg():
    print('jambe', flush=True)
    f = L.Field(L.ticks(-0.125, 0.125, 0.0034 * STEP), L.ticks(-0.870, 0.050, 0.0034 * STEP), L.ticks(-0.320, 0.130, 0.0034 * STEP))
    f.path([(0, 0.02, 0), (0, -0.180, -0.004), (0, -0.340, -0.006)], [0.084, 0.088, 0.075], 0.02, 16)
    f.path([(0, -0.430, -0.006), (0, -0.540, 0.012), (0, -0.680, 0.010), (0, -0.790, 0.006)], [0.070, 0.079, 0.060, 0.049], 0.01, 24)
    f.path([(0, -0.470, -0.074), (0, -0.600, -0.060), (0, -0.745, -0.041)], [0.008, 0.0105, 0.007], 0.010, 16)
    for y, r, z, w in ((-0.332, 0.082, -0.008, 0.0090), (-0.296, 0.085, -0.007, 0.0050), (-0.462, 0.078, -0.006, 0.0090), (-0.486, 0.080, -0.002, 0.0050), (-0.752, 0.054, 0.006, 0.0070)):
        f.path([(r * math.sin(a), y + (0.016 * math.cos(a) if y < -0.7 else 0), z - r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], [w] * 2, 0.005, 64)
    for y, r, z in ((-0.560, 0.0800, 0.012), (-0.655, 0.0660, 0.011)):       # courroies de la grève, bouclées des deux côtés
        f.path([(r * math.sin(a), y, z - r * math.cos(a)) for a in np.linspace(0, math.tau, 33)], 0.0060, 0.002, 64, flat=((0, 0, 1), 1.0))
        for s in (-1, 1):
            f.box((s * (r + 0.004), y, z - 0.004), (0.0055, 0.0135, 0.0115), 0.003, 0.002)
            f.box((s * (r + 0.010), y, z - 0.004), (0.0050, 0.0065, 0.0050), 0.001, 0.001, None, 'cut')
    f.ell((0, -0.400, -0.024), (0.080, 0.064, 0.074), 0.004)                  # genouillère
    f.path([(0, -0.340, -0.082), (0, -0.400, -0.104), (0, -0.458, -0.082)], [0.006, 0.010, 0.006], 0.012, 12)
    for s in (-1, 1):
        f.ell((s * 0.084, -0.400, 0.000), (0.0115, 0.052, 0.048), 0.003)
        for k in range(5):
            a = -0.9 + 0.45 * k
            f.stroke([(s * 0.092, -0.400 + 0.010 * math.sin(a), -0.018 + 0.010 * math.cos(a)), (s * 0.092, -0.400 + 0.052 * math.sin(a), -0.018 + 0.062 * math.cos(a))], 0.0060, 0.0036, 0.001, taper=0.2, n=6)
    f.ell((0, -0.806, 0.034), (0.045, 0.048, 0.046), 0.012)
    f.path([(0, -0.788, 0.010), (0, -0.792, -0.060), (0, -0.808, -0.140), (0, -0.820, -0.215), (0, -0.828, -0.295)], [0.050, 0.056, 0.050, 0.037, 0.008], 0.012, 30, flat=((0, 1, 0), 0.82))
    for k, z in enumerate((-0.075, -0.110, -0.145, -0.180, -0.212)):         # lames du soleret
        w = 0.060 - 0.0045 * k
        f.stroke(f.line([(-w, -0.835, z + 0.020), (-w * 0.7, -0.785, z + 0.004), (0, -0.755 - 0.012 * k, z), (w * 0.7, -0.785, z + 0.004), (w, -0.835, z + 0.020)], 18), 0.0070, 0.0040, 0.0022, taper=0.2)
    f.shape(lambda X, Y, Z: -(Y - F(R.SOLE)), (-0.2, -0.90, -0.35), (0.2, -0.80, 0.2), 0.003, 'keep')
    f.push(lambda p, n: 0.0012 * L.fbm(p, 34, 3, 5) - 0.0030 * L.step(0.24, 0.08, L.cells(p, 27, 6)[0]) * (L.cells(p, 27, 6)[2] > 0.76))
    cracks = R.fracture(f, (0.02, -0.36, -0.10), (0.1, -1, 0), 0.34, 41, 0.024, 0.7, 0.35)
    leg = f.object('jambe', 'roche_jambe', 3300)
    L.cull(leg, lambda p: p[:, 1] > 0.0)
    glow = L.Kitbag()
    R.veins(glow, 'lueur_felure', f, cracks, 0.0030)
    return [leg] + glow.objects('lueurs_jambe', 60), dict(f=f, cracks=cracks)


# =============================================================================
# Peinture
# =============================================================================

def stone(t, seed=0, soot=1.0, moss=0.10, lichen=1.0, tone=1.0):
    """Calcaire tendre taillé, vieilli dehors : grain, coups de ciseau, coulées noires, lichens."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 4.5, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 24, 3, seed + 2), P)
    c = L.mix((92, 86, 76), (160, 151, 133), L.step(-0.55, 0.50, a + 0.45 * b)) * F(tone)
    g = L.pmap(lambda p: L.gnoise(p * 330, seed + 3), P) * t.fine(0.0030)
    _, _, k = L.pmap(lambda p: L.cells(p, 210, seed + 4), P)
    c = c * (1 + 0.055 * g + 0.10 * (k - 0.5))[:, None]
    d1, _, q = L.pmap(lambda p: L.cells(p, 75, seed + 5), P)
    pit = L.step(0.32, 0.12, d1) * (q > 0.70)
    chisel = L.pmap(lambda p: L.gnoise(p, seed + 6), np.stack([(P[:, 0] + 0.5 * P[:, 1]) * 210, (P[:, 1] - 0.4 * P[:, 0]) * 26, P[:, 2] * 120], 1).astype(F)) * L.step(-0.1, 0.4, L.pmap(lambda p: L.fbm(p, 9, 2, seed + 7), P))
    h = 0.0004 * b + 0.00035 * chisel - 0.0011 * pit
    c = c * (1 - 0.20 * pit)[:, None]
    # croûte noire sous les saillies et coulées de pluie
    s = L.pmap(lambda p: L.fbm(p, np.array([26, 2.6, 26], F), 4, seed + 8), P)
    under = L.step(0.55, -0.45, t.U)
    c = L.mix(c, (46, 43, 42), np.clip(L.step(0.02, 0.50, s + 0.25 * under - 0.10) * (0.25 + 0.75 * under) * 0.80 * soot, 0, 0.9))
    c = L.mix(c, (38, 33, 30), np.clip(L.step(-18, -190, t.C1) * 0.55 + L.step(-8, -60, t.C2) * 0.35 + L.step(0.75, 0.35, t.O) * 0.35, 0, 0.85))
    c = L.mix(c, (196, 187, 166), L.step(60, 260, t.C1) * 0.55)
    if lichen:
        c, h = M.lichens(t, c, h, (158, 110, 38), 0.10 * lichen, 19, seed + 11, second=(164, 150, 92))
        c, h = M.lichens(t, c, h, (124, 134, 116), 0.16 * lichen, 30, seed + 12)
    if np.any(moss):
        c, h = M.mossy(t, c, h, (76, 92, 40), moss, seed + 13, up=0.45, thick=0.0018)
    return c, h


def flakes(t, seed, much=0.5, freq=30):
    """Restes d'une peinture ancienne : elle tient dans les creux et part par écailles."""
    n = L.pmap(lambda p: L.fbm(p, freq, 4, seed), t.P)
    m = L.pmap(lambda p: L.fbm(p, 5, 2, seed + 1), t.P)
    return L.step(0.12, -0.06, n + 0.45 * m + 0.10 - 0.35 * (much - 0.5) + np.clip(t.C1, -150, 150) * 0.0012)


def lit(t, c, h, lines, reach=0.020):
    """Bords d'une fêlure : pierre sombre, puis rougie de violet par la lueur."""
    d = R.near_lines(t.P, lines, reach + 0.01)
    c = L.mix(c, STAIN, L.step(reach, 0.0035, d) * 0.62)
    c = L.mix(c, (54, 22, 92), L.step(0.0070, 0.0030, d) * 0.75)
    return c, h - 0.0016 * L.step(0.0065, 0.0025, d)


def main():
    corps, info = build_body()
    bras, arm = build_arm()
    jambe, leg = build_leg()
    zero = lambda t: np.zeros(len(t), F)
    jupon, mailed, collar, hd = info['jupon'], info['mailed'], info['collar'], info['hd']

    def corps_(t):
        c, h = stone(t, 2, moss=0.05)
        a, r, r0 = jupon.polar(t.P)
        y = t.P[:, 1]
        _, _, r1 = collar.polar(t.P)
        # cotte d'armes : restes d'azur et de gueules, croix d'or
        cloth = (y > hem(a)) & (r > r0 - 0.010) & (y < camail_edge(a)) & (np.abs(t.P[:, 0]) < 0.300)
        on = cloth * flakes(t, 51, 0.42)
        quarter = (t.P[:, 0] > 0) ^ (y > CROSS[1])
        d = R.cross_pattee(t.P[:, 0], y - CROSS[1], CROSS[2])
        shade = np.where(quarter[:, None], np.array((40, 66, 118), F), np.array((134, 40, 36), F))
        c = L.mix(c, shade, on * (d > 0.004) * 0.68)
        gilt = flakes(t, 55, 0.62)
        c = L.mix(c, (190, 146, 62), (cloth & (d < 0.0) & (t.P[:, 2] < 0)) * gilt * 0.70)
        edge = L.step(0.0062, 0.0040, np.abs(y - hem(a) - 0.0115)) * cloth
        c, h = L.mix(c, (196, 152, 66), edge * gilt * 0.75), h + 0.0012 * edge
        # mailles sculptées
        for where, u in (((r < r0 - 0.008) & (y < 0.66), a * 0.280), ((np.abs(r - r1) < 0.014) & (y > camail_edge(a) - 0.002) & (np.abs(t.P[:, 0]) < 0.335), a * 0.190)):
            m = np.nonzero(where)[0]
            if len(m):
                z, k = R.mail(u[m], y[m], 0.0135)
                c[m] = c[m] * (0.46 + 0.62 * z + 0.12 * (k - 0.5))[:, None]
                h[m] += 0.0030 * z
        # ceinturon : un quadrilobe par plaque
        dy = y - belt_line(a)
        m = np.nonzero((np.abs(dy) < 0.034) & (r > r0 + 0.002))[0]
        if len(m):
            x = (np.mod(a[m] * 19 / math.tau, 1.0) - 0.5) * math.tau / 19 * r[m]
            q = R.quatrefoil(x, dy[m], 0.0205)
            groove = L.step(0.0034, 0.0014, np.abs(q)) + L.step(0.0040, 0.0060, np.abs(q + 0.012)) * 0
            boss = L.step(0.0090, 0.0060, np.hypot(x, dy[m]))
            h[m] += -0.0020 * groove + 0.0022 * boss
            c[m] = L.mix(c[m], (192, 148, 62), gilt[m] * 0.75 * (1 - 0.5 * groove))
            c[m] = L.mix(c[m], (58, 46, 34), groove * 0.60)
            c[m] = L.mix(c[m], (116, 30, 34), boss * flakes(t, 57, 0.8)[m] * 0.8)
        # coussin : ramages
        m = np.nonzero((t.P[:, 2] > 0.105) & (y > 1.50) & (np.abs(t.P[:, 0]) < 0.30))[0]
        if len(m):
            u = np.abs(np.mod((t.P[m, 0] + y[m]) * 17, 1) - 0.5)
            v = np.abs(np.mod((t.P[m, 0] - y[m]) * 17, 1) - 0.5)
            line = np.maximum(L.step(0.055, 0.030, u), L.step(0.055, 0.030, v))
            h[m] -= 0.0012 * line
            c[m] = L.mix(c[m], (126, 40, 40), flakes(t, 59, 0.40)[m] * 0.5 * (1 - line))
        return lit(t, c, h, info['cracks'] + info['outline'])

    def dalle(t):
        c, h = stone(t, 5, soot=1.15, moss=0.10 + 0.14 * L.step(1.0, 0.6, t.P[:, 1]), tone=0.94)
        x, y, z = t.P.T
        back = (z > ROSE[2] + 0.014) & (t.N[:, 2] > 0.5)
        gilt = flakes(t, 61, 0.45)
        # écu : quartiers d'azur et de gueules, croix d'or ; épitaphe dessous
        d = R.heater(x, y - 1.402, 0.150, 0.355)
        cross = R.cross_pattee(x, y - 1.268, 0.098)
        on = back & (d < -0.018)
        shade = np.where(((x > 0) ^ (y > 1.268))[:, None], np.array((134, 40, 36), F), np.array((40, 66, 118), F))
        c = L.mix(c, shade, on * (cross > 0.003) * flakes(t, 63, 0.62) * 0.72)
        c = L.mix(c, (194, 150, 64), (on & (cross < 0)) * gilt * 0.8)
        c = L.mix(c, (194, 150, 64), (back & (np.abs(d + 0.013) < 0.007)) * gilt * 0.8)
        m = np.nonzero(back & (y < 1.045) & (np.abs(x) < 0.235))[0]
        if len(m):
            ink = R.blackletter(-x[m], y[m], [(0.0, 0.968 - 0.066 * k, 0.215) for k in range(5)], 0.0290, 4)
            c[m] = L.mix(c[m], (44, 38, 36), ink * 0.80)
            h[m] -= 0.0018 * ink
            rule = L.step(0.0030, 0.0014, np.abs(np.mod(y[m] - 0.968 + 0.0135, 0.066) - 0.0)) * (np.abs(x[m]) < 0.218)
            c[m] = L.mix(c[m], (80, 70, 62), rule * 0.45)
        # le verre teinte la pierre qui le tient
        d = np.hypot(x - ROSE[0], y - ROSE[1])
        near = L.step(0.016, 0.004, np.abs(z - ROSE[2])) * (y > 1.50)
        c = L.mix(c, STAIN, near * 0.55 * (d < 0.42))
        return lit(t, c, h, info['slab_cracks'])

    def tete(t):
        c, h = stone(t, 8, soot=0.75, moss=0.02, lichen=0.6)
        x, y, z = t.P.T
        q = (t.P - hd.o.astype(F)) / F(hd.s)
        face = (np.abs(x) < 0.080) & (z < -0.095) & (y < 1.80)
        c = L.mix(c, (184, 174, 154), face * L.step(-0.2, 0.4, L.pmap(lambda p: L.fbm(p, 14, 3, 9), t.P)) * 0.45)
        c = L.mix(c, (172, 92, 78), L.step(1.1, 0.6, np.linalg.norm(np.stack([q[:, 0] / 0.070, (q[:, 1] + 0.178) / 0.026, (-q[:, 2] - 0.225) / 0.05], 1), axis=1)) * flakes(t, 71, 0.8) * 0.45)
        d = np.abs(y - 1.812 + 0.006 * np.cos(np.arctan2(x, -(z - 0.006))))
        band = L.step(0.0160, 0.0120, d) * (np.hypot(x, z - 0.006) > 0.133)
        c = L.mix(c, (196, 152, 66), band * flakes(t, 73, 0.70) * 0.80)
        # l'intérieur de la cassure : pierre fraîche, puis violette au fond
        deep = -info['whole'].value(t.P)
        inner = L.step(0.003, 0.007, deep)
        fresh = L.mix((118, 108, 94), (168, 156, 136), L.step(-0.4, 0.4, L.pmap(lambda p: L.fbm(p, 30, 3, 19), t.P)))
        c, h = L.mix(c, fresh, inner * 0.85), h * (1 - inner)
        c = L.mix(c, STAIN, inner * L.step(0.010, 0.050, deep) * 0.45)
        return lit(t, c, h, info['head_cracks'], 0.012)

    def bras_(t):
        c, h = stone(t, 11, moss=0.02, lichen=0.8)
        a = np.arctan2(t.P[:, 0], -t.P[:, 2])
        y = t.P[:, 1]
        m = np.nonzero((y > -0.330) & (y < -0.225))[0]
        z, k = R.mail(a[m] * 0.072, y[m], 0.0125)
        c[m] = c[m] * (0.48 + 0.60 * z)[:, None]
        h[m] += 0.0020 * z
        for q in (-0.522, -0.538):
            line = L.step(0.0026, 0.0012, np.abs(y - q))
            c, h = L.mix(c, (190, 146, 62), line * flakes(t, 75, 0.7) * 0.7), h - 0.0010 * line
        return lit(t, c, h, arm['cracks'], 0.016)

    def jambe_(t):
        c, h = stone(t, 14, moss=0.06 + 0.12 * L.step(-0.70, -0.84, t.P[:, 1]))
        y = t.P[:, 1]
        for q in (-0.332, -0.462, -0.752):                                    # bords dorés
            c = L.mix(c, (176, 134, 58), L.step(0.0100, 0.0070, np.abs(y - q - (0.016 * np.cos(np.arctan2(t.P[:, 0], -t.P[:, 2])) if q < -0.7 else 0))) * flakes(t, 81, 0.6) * 0.7)
        c = L.mix(c, (84, 72, 56), L.step(-0.72, -0.85, t.P[:, 1] + 0.05 * L.pmap(lambda p: L.fbm(p, 14, 3, 5), t.P)) * 0.55)
        return lit(t, c, h, leg['cracks'], 0.018)

    def lion_(t):
        c, h = stone(t, 17, moss=0.06)
        return L.mix(c, (168, 128, 60), flakes(t, 77, 0.30) * 0.50), h

    def glow(t):
        n = L.fbm(t.P, 40, 3, 3)
        return L.mix(*VIOLET, L.step(-0.45, 0.45, n)), zero(t)

    recipes = {
        'roche_corps': corps_, 'roche_dalle': dalle, 'roche_tete': tete, 'roche_bras': bras_, 'roche_jambe': jambe_, 'roche_lion': lion_,
        'os_crane': lambda t: M.ossuary(t, (112, 92, 68), (188, 168, 132), 4, stain=(74, 52, 60)),
        'lueur_felure': glow,
    }
    swatches = {
        'lueur_vitrail': T.Swatch(glass_paint, 1.000, 0.840, 1.15, v0=-0.420, shade=1.0),
        'lueur_oeil': T.Swatch(eye_tile, 0.05, 0.05, 1.0, unit=True, shade=1.0),
    }

    def regions(ob, p):
        if ob.name == 'dalle':
            return np.where(p[:, 2] > ROSE[2], 1, 0)
        if ob.name == 'tete':
            return np.where((p[:, 2] < -0.085) & (p[:, 1] < 1.80), 0, 1)
        return None

    def density(ob, p):
        n = len(p)
        if ob.name == 'tete':
            return np.where((p[:, 2] < -0.085) & (p[:, 1] < 1.80), 2.3, 1.0)
        if ob.name == 'dalle':
            return np.where((p[:, 2] < 0.24) & (p[:, 1] < 1.45), 0.45, 0.92)
        for start, value in (('crane', 2.0), ('lion', 1.4), ('gisant', 1.0), ('bras', 1.15), ('jambe', 0.85), ('lueurs', 0.7)):
            if ob.name.startswith(start):
                return np.full(n, value)
        return np.full(n, 0.9)

    print('peinture', flush=True)
    T.finish({'chevalier_corps': corps, 'chevalier_bras': bras, 'chevalier_jambe': jambe}, os.path.join(DEST, 'monstres.png'), os.path.join(DEST, 'monstres.glb'), recipes, swatches, density=density, regions=regions, **QUALITY)


def eye_tile(u, v):
    """Braise violette : cœur presque blanc, bord sombre. v : du regard vers l'arrière."""
    c = L.mix((240, 206, 255), (168, 60, 255), L.step(0.02, 0.22, v))
    return L.mix(c, (54, 8, 110), L.step(0.24, 0.60, v))


# =============================================================================
# Épée
# =============================================================================

CUTS = ((0.330, 0.30), (0.520, -0.42), (0.735, 0.26), (0.930, -0.34))   # cassures de la lame : hauteur, pente
DRIFT = ((0, 0, 0), (0.007, 0.022, 0.040), (-0.007, 0.046, -0.055), (0.009, 0.070, 0.070), (0.001, 0.096, -0.040))  # morceaux : x, écart, angle


def build_sword():
    """Épée de pierre en cinq morceaux, tenus par un trait de lumière ; debout, poignée à l'origine."""
    print('épée', flush=True)
    f = L.Field(L.ticks(-0.160, 0.160, 0.0024 * STEP), L.ticks(-0.245, 1.250, 0.0024 * STEP), L.ticks(-0.048, 0.048, 0.0024 * STEP))
    edges = [-1.0] + [c for c, _ in CUTS] + [9.0]

    def piece(k):
        dx, up, turn_ = DRIFT[k]
        mid = 0.5 * (max(edges[k], 0.14) + min(edges[k + 1], 1.10))
        c, s = math.cos(turn_), math.sin(turn_)

        def fn(X, Y, Z):
            x, y = X - F(dx), Y - F(mid + up)
            x, y = x * F(c) + y * F(s), -x * F(s) + y * F(c) + F(mid)
            w = np.clip(F(0.0540) - (y - F(0.14)) * F(0.0200), 0.004, 1) * np.clip((F(1.105) - y) / F(0.135), 0.0, 1) ** F(0.72)
            th = F(0.0155) - np.clip(y - F(0.14), 0, 1) * F(0.0045)
            gorge = F(0.0045) * np.clip(1 - (x / F(0.0105)) ** 2, 0, 1) * (y < F(0.76))      # gouttière
            d = (np.abs(x) / np.maximum(w, 0.002) + (np.abs(Z) + gorge) / th - 1) * F(0.0115)
            jag = F(0.010) * np.sin(x * F(170) + F(k)) + F(0.006) * np.sin(x * F(410) + F(2 * k))
            if k > 0:
                h0, tilt = CUTS[k - 1]
                d = np.maximum(d, (F(h0) + x * F(tilt) + jag) - y)
            if k < len(CUTS):
                h0, tilt = CUTS[k]
                jag2 = F(0.010) * np.sin(x * F(170) + F(k + 1)) + F(0.006) * np.sin(x * F(410) + F(2 * k + 2))
                d = np.maximum(d, y - (F(h0) + x * F(tilt) + jag2))
            return d
        return fn
    for k in range(5):
        f.shape(piece(k), (-0.09, 0.120, -0.03), (0.09, 1.24, 0.03), 0.0005)
    # garde aux bouts tréflés, noyau, fusée, pommeau à la croix
    f.path([(-0.118, 0.122, 0), (-0.055, 0.134, 0), (0, 0.136, 0), (0.055, 0.134, 0), (0.118, 0.122, 0)], [0.0110, 0.0125, 0.0165, 0.0125, 0.0110], 0.004, 30, flat=((0, 0, 1), 0.95))
    for s in (-1, 1):
        for a in (-1.15, 0.0, 1.15):
            f.ell((s * (0.124 + 0.0135 * math.cos(a)), 0.121 + 0.0145 * math.sin(a), 0), (0.0105, 0.0105, 0.0100), 0.003)
    f.box((0, 0.136, 0), (0.026, 0.020, 0.019), 0.006, 0.006)
    f.path([(0, -0.115, 0), (0, -0.010, 0), (0, 0.118, 0)], [0.0150, 0.0185, 0.0160], 0.003, 16)
    f.path([(0, -0.110, 0), (0, -0.126, 0)], [0.018, 0.014], 0.003, 4)
    f.shape(lambda X, Y, Z: np.maximum(np.hypot(X, Y + F(0.166)) - F(0.0400), np.abs(Z) - F(0.0155) - F(0.0045) * np.clip(1 - ((X ** 2 + (Y + F(0.166)) ** 2) / F(0.030 ** 2)), 0, 1)) , (-0.05, -0.22, -0.03), (0.05, -0.11, 0.03), 0.004)
    f.push(lambda p, n: 0.0008 * L.fbm(p, 50, 3, 5) - 0.0026 * L.step(0.26, 0.08, L.cells(p, 34, 6)[0]) * (L.cells(p, 34, 6)[2] > 0.74))
    stone_ = f.object('epee_pierre', 'roche_epee', 2300, keep_largest=False)
    glow = L.Kitbag()
    P = [(0.0, 0.20, 0), (0.002, 0.40, 0), (-0.003, 0.62, 0), (0.004, 0.86, 0), (0.0, 1.06, 0)]
    L.tube(glow, 'lueur_ame', P, [0.0150, 0.0150, 0.0140, 0.0120, 0.0040], 6, n=22, flat=0.30, up=np.broadcast_to(np.array([1.0, 0, 0]), (22, 3)))
    cuts = []
    for k, (y, tilt) in enumerate(CUTS):
        cuts.append(np.array([(x, y + (DRIFT[k][1] + DRIFT[k + 1][1]) / 2 + x * tilt, 0) for x in (-0.05, 0.0, 0.05)]))
    lines = R.cross_outline(0.0260)
    for z in (-1, 1):
        for line in lines:
            q = np.stack([line[:, 0], line[:, 1] - 0.166, np.full(len(line), z * 0.020)], 1)
            L.tube(glow, 'lueur_ame', f.settle(q[::2], 0.0004), 0.0014, 3)

    def pierre(t):
        c, h = stone(t, 21, moss=0.0, lichen=0.6, soot=0.7)
        d = R.near_lines(t.P, cuts, 0.10)
        c = L.mix(c, STAIN, L.step(0.030, 0.006, d) * 0.55)
        x, y, z = t.P.T
        ph = np.mod(y / 0.0125 + 0.22 * np.arctan2(x, z), 1)
        wire = (np.abs(y + 0.002) < 0.108) * L.step(0.0, 0.18, ph) * L.step(1.0, 0.82, ph)
        c = L.mix(c, c * 0.45, (np.abs(y + 0.002) < 0.108) * (1 - wire) * 0.9)
        h = h + 0.0016 * wire
        guard = (y > 0.10) & (y < 0.155) & (np.abs(x) < 0.14)
        c = L.mix(c, (192, 148, 62), (guard | (y < -0.12)) * flakes(t, 79, 0.55) * 0.70)
        return lit(t, c, h, [], 0.01)
    recipes = {'roche_epee': pierre, 'lueur_ame': lambda t: (L.mix((120, 40, 220), (216, 150, 255), L.step(-0.4, 0.4, L.fbm(t.P, 30, 3, 5))), np.zeros(len(t), F))}
    return T.finish({'epee': [stone_] + glow.objects('ame', 60)}, os.path.join(DEST, 'armes.png'), os.path.join(DEST, 'armes.glb'), recipes, {}, up=(0, math.sin(0.5), math.cos(0.5)), lay=R.LAY, **dict(QUALITY, size=QUALITY['size'] // 2))


if __name__ == '__main__':
    if 'arme' not in ONLY:
        forme.clear()
        main()
    if 'corps' not in ONLY:
        L.FIELDS.clear()
        L.PLACES.clear()
        forme.clear()
        build_sword()
