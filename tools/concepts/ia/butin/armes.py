"""Butin des boss 22 à 25 qui n'est pas déjà dans leurs mains : le Marteau-menhir (22.1), la Hache
d'obsidienne (24.2), la Lance des aurores (25.2) et le Pavois de la colline (25.3). Chacun reprend les
matières de son boss.

Une arme se modèle debout, la poignée à l'origine, le côté qui frappe vers -z ; elle est rangée
couchée, la pointe vers -z, comme celles de tools/blender/armes.py. Le bouclier reste debout, face à -z.

python armes.py <copie du jeu> <dossier de sortie> [brouillon]
"""
import importlib.util
import math
import os
import random
import sys

GAME, DEST = sys.argv[1], sys.argv[2]
DRAFT = 'brouillon' in sys.argv[3:]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(GAME, 'tools/blender')] + [os.path.join(ROOT, d) for d in ('dragon', 'golem', 'chevalier', 'sorcier', 'troll')]
import bpy  # avant bmesh, que la boîte à outils importe
import numpy as np

import ecailles as D
import armurerie as R
import commun as C
import coulee as G
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
import verre as V

F = np.float32
STEP = 1.6 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=8) if DRAFT else dict(size=2048, samples=28)


def script(path):
    """Un des scripts des boss, pour ses recettes de peinture (son « main » ne part pas)."""
    spec = importlib.util.spec_from_file_location(os.path.basename(os.path.dirname(path)) + '_boss', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AURORA = script(os.path.join(ROOT, 'dragon', 'opus_2.py'))
HILL = script(os.path.join(ROOT, 'dragon', 'opus_3.py'))
BLUE = ((40, 158, 186), (150, 236, 240))                    # runes du porteur de menhirs
AMBER = ((214, 118, 26), (255, 214, 122))                   # runes du Dormeur
DAWN = ((46, 206, 140), (196, 255, 226))                    # pointes de lumière des aurores


def loop(field, y=None, z=None, reach=0.4, centre=(0.0, 0.0, 0.0), n=40, lift=0.0, tilt=0.0):
    """Anneau de corde autour d'un volume : dans le plan de hauteur y, ou dans celui de profondeur z."""
    c, out = np.array(centre, float), []
    for q in np.arange(n) / n * math.tau:
        way = np.array([math.cos(q), 0, math.sin(q)]) if z is None else np.array([math.cos(q), math.sin(q), 0])
        at = np.array([c[0], y, c[2]]) if z is None else np.array([c[0], c[1], z])
        at = at + (np.array([0, tilt * way[0], 0]) if z is None else np.array([0, 0, tilt * way[0]]))
        hit = field.cast(at + way * reach, -way, reach)
        out.append((hit if hit is not None else at + way * 0.02) + way * lift)
    return K.smooth_line(np.array(out), 2, True)


def helix(y0, y1, r, turns, n, start=0.0, flat=0.0):
    t = np.linspace(0, 1, n)
    q = start + t * turns * math.tau
    return np.stack([np.cos(q) * r, y0 + (y1 - y0) * t, np.sin(q) * r], 1)


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * 0.25


def cut_stone(f, centre, axes, half, seed, chips=5, taper=0.12, k=0.010, crown=(), room=0.01):
    """Pierre taillée à grands coups : une boîte dont chaque face penche un peu, et des éclats dans
    les arêtes. axes : trois vecteurs ; half : demi-mesures selon eux ; crown : pans de plus, chacun
    (direction, distance au centre)."""
    g = random.Random(seed)
    A_, c, half = np.array(axes, float), np.array(centre, float), np.array(half, float)
    planes = []
    for i in range(3):
        for s in (-1, 1):
            n = np.array([g.uniform(-taper, taper) for _ in range(3)])
            n[i] = s
            planes.append((L.unit(n), half[i] * g.uniform(0.95, 1.04)))
    for _ in range(chips):
        n = np.array([g.choice((-1, 1)) * g.uniform(0.5, 1.0) / h for h in half])
        n = L.unit(n)
        planes.append((n, float(np.abs(n) @ half) * g.uniform(0.80, 0.90)))
    planes += [(L.unit(c_[:3]), c_[3]) for c_ in crown]

    def fn(X, Y, Z):
        q = [(X - F(c[0])) * F(a[0]) + (Y - F(c[1])) * F(a[1]) + (Z - F(c[2])) * F(a[2]) for a in A_]
        best = None
        for n, d in planes:
            e = q[0] * F(n[0]) + q[1] * F(n[1]) + q[2] * F(n[2]) - F(d)
            best = e if best is None else smax(best, e, F(k))
        return best
    far = np.abs(A_).T @ half * 1.15 + room
    f.shape(fn, c - far, c + far, 0.002)


# --- Marteau-menhir ----------------------------------------------------------------------------------

def hammer():
    """Un petit menhir couché dans la fourche d'une branche, lié de cordes, une spirale sur chaque joue."""
    print('marteau', flush=True)
    s_ = 0.0042 * STEP
    f = L.Field(L.ticks(-0.16, 0.16, s_), L.ticks(0.69, 1.13, s_), L.ticks(-0.36, 0.34, s_))
    c = np.array([0.0, 0.905, -0.015])
    cut_stone(f, c, ((1, 0, 0), (0, 0.997, 0.07), (0, -0.07, 0.997)), (0.092, 0.135, 0.285), 5, 7)
    f.box((0, 0.920, 0.250), (0.074, 0.098, 0.07), 0.03, 0.05)
    lines = []
    for s in (-1, 1):
        def place(u, v, s=s):
            hit = f.cast((s * 0.3, c[1] + v, c[2] + u), (-s, 0, 0), 0.4)
            return hit if hit is not None else (s * 0.09, c[1] + v, c[2] + u)
        for stroke in ([(x * 0.092 * 2 - 0.128, y * 0.092 * 2) for x, y in C.spiral(2.6, 0.46, 60, 0.4)],
                       [(0.128, 0.078), (0.172, 0.0), (0.128, -0.078)], [(0.170, 0.070), (0.212, 0.0), (0.170, -0.070)]):
            line = np.array([place(u, v) for u, v in stroke], float)
            lines.append(line)
            f.stroke(f.settle(line, 0.0), 0.0085, 0.0060, 0.0015)
    f.push(lambda p, n: 0.0022 * L.fbm(p, 22, 4, 3) + 0.0010 * L.fbm(p, 90, 2, 4))
    rock = f.object('marteau_pierre', 'roche_menhir', 620)
    wood, cords, glow, small = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    haft = [(0.004, -0.375, 0.002), (-0.006, -0.20, 0.004), (0.004, 0.08, -0.003), (-0.005, 0.32, 0.004), (0.003, 0.53, -0.002), (0.0, 0.73, 0.0)]
    L.tube(wood, 'bois_manche', haft, [0.030, 0.0215, 0.0215, 0.0235, 0.0265, 0.0360], 8, n=16, ridge=0.05)
    for s in (-1, 1): # la fourche serre la pierre
        L.tube(wood, 'bois_manche', [(s * 0.004, 0.65, 0.004), (s * 0.055, 0.735, 0.006), (s * 0.112, 0.815, 0.004), (s * 0.118, 0.94, -0.002), (s * 0.108, 1.055, -0.006), (s * 0.078, 1.122, -0.004)], [0.026, 0.027, 0.0235, 0.021, 0.018, 0.009], 7, n=12, ridge=0.06)
    L.tube(wood, 'bois_manche', [(0.012, 0.40, 0.010), (0.034, 0.438, 0.030), (0.040, 0.465, 0.040)], [0.013, 0.010, 0.004], 5, n=4)
    both = f.copy()
    for s in (-1, 1):
        both.path([(s * 0.112, 0.815, 0.004), (s * 0.118, 0.94, -0.002), (s * 0.108, 1.055, -0.006)], [0.0235, 0.021, 0.018], 0.004, 12)
    for z, tilt in ((-0.034, 0.06), (-0.004, -0.05), (0.030, 0.05)):
        K.closed_tube(cords, 'corde', loop(both, z=z, centre=(0, c[1], 0), n=18, lift=0.0105, tilt=tilt), 0.0118, 4, None, ref=K.CORD)
    for s in (-1, 1): # croisées sur le nœud de la fourche
        K.rope(cords, 'corde', [(s * 0.040, 0.708, -0.030), (0, 0.682, -0.040), (-s * 0.040, 0.656, -0.022), (-s * 0.030, 0.638, 0.022), (0, 0.662, 0.040), (s * 0.046, 0.702, 0.030)], 0.0095, n=12, sides=4)
    K.coil(cords, 'corde', _around(haft, 0.0265), 0.565, 0.630, 5, 0.0090, 32, sides=4, ref=K.CORD)
    grip(small, haft, ((-0.315, -0.075), (0.065, 0.225)), 0.0262)
    for y in (-0.330, 0.050, 0.240):
        K.closed_tube(cords, 'corde', [(math.cos(q) * 0.0275, y, math.sin(q) * 0.0275) for q in np.arange(8) / 8 * math.tau], 0.0072, 4, (0, 1, 0), ref=K.CORD)
    for line in lines:
        q = f.settle(line, 0.0022)
        q = K.resample(q, max(int(L.arc_length(q)[-1] / 0.022), 5))
        L.tube(glow, 'lueur_rune_bleue', q, 0.0046, 3, up=f.normal(q, 0.02).astype(float), flat=0.9)

    def paint(t):
        c_, h = M.rock(t, (74, 80, 86), (150, 154, 152), 4, 0.35, cell=9.0, warm=(126, 118, 104))
        c_, h = M.lichens(t, c_, h, (178, 128, 52), 0.20, 24, 31, second=(150, 158, 132))
        c_, h = M.mossy(t, c_, h, (66, 84, 34), 0.30, 41, up=0.35)
        d = R.near_lines(t.P, lines, 0.03)
        return L.mix(c_, (46, 128, 146), L.step(0.022, 0.004, d) * 0.62), h
    return [rock] + wood.objects('marteau_bois', 55) + cords.objects('marteau_corde', 60) + small.objects('marteau_cuir', 60) + glow.objects('marteau_rune', 60), {'roche_menhir': paint}


def _around(haft, r):
    """Un volume bidon autour d'un manche, pour y enrouler une corde."""
    line = np.array(haft, float)
    f = L.Field(L.ticks(-0.07, 0.07, 0.007), L.ticks(line[:, 1].min() - 0.02, line[:, 1].max() + 0.02, 0.012), L.ticks(-0.07, 0.07, 0.007))
    f.path(haft, r, 0.002, 30)
    return f


def grip(bag, haft, spans, r, mat='cuir_poignee', sides=8):
    """Bandes de cuir serrées en biais sur le manche."""
    line = L.spline(np.array(haft, float), 60)
    for y0, y1 in spans:
        y = np.linspace(y0, y1, max(int((y1 - y0) / 0.030), 3))
        P = np.stack([np.interp(y, line[:, 1], line[:, 0]), y, np.interp(y, line[:, 1], line[:, 2])], 1)
        L.tube(bag, mat, P, [r * (1.0 if i % 2 else 0.955) for i in range(len(y))], sides)


# --- Hache d'obsidienne -----------------------------------------------------------------------------

def outline_distance(z, y, poly):
    """Distance signée au contour poly (z, y), négative dedans."""
    d = np.full(z.shape, 9.0)
    inside = np.zeros(z.shape, bool)
    for (z0, y0), (z1, y1) in zip(poly, np.roll(poly, -1, 0)):
        ez, ey = z1 - z0, y1 - y0
        t = np.clip(((z - z0) * ez + (y - y0) * ey) / max(ez * ez + ey * ey, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(z - z0 - t * ez, y - y0 - t * ey))
        cross = ((y0 > y) != (y1 > y)) & (z < (z1 - z0) * (y - y0) / (y1 - y0 + 1e-12) + z0)
        inside ^= cross
    return np.where(inside, -d, d)


def axe():
    """Un croissant de verre noir taillé à la masse, retenu par un manche de bois brûlé où couve la lave."""
    print('hache', flush=True)
    s_ = 0.0032 * STEP
    f = L.Field(L.ticks(-0.050, 0.050, 0.0026 * STEP), L.ticks(0.40, 0.98, s_), L.ticks(-0.36, 0.10, s_))
    edge = [(-0.305 * math.cos(q) - 0.012, 0.690 + 0.305 * math.sin(q) + 0.018 * math.cos(3 * q)) for q in np.linspace(-0.93, 0.94, 22)]
    poly = np.array(edge + [(-0.108, 0.838), (-0.046, 0.782), (0.034, 0.772), (0.060, 0.706), (0.034, 0.640), (-0.050, 0.630), (-0.118, 0.548)], float)

    def blade(X, Y, Z):
        d = outline_distance(*np.broadcast_arrays(Z[0], Y[0]), poly)[None].astype(F)
        inner = np.clip(-d, 0, 1)
        thick = F(0.0014) + F(0.031) * (1 - np.exp(-inner / F(0.060))) + F(0.004) * (Z > -0.05)
        return np.maximum(d, (np.abs(X) - thick) * F(0.72))
    f.shape(blade, (-0.05, 0.40, -0.36), (0.05, 0.98, 0.10), 0.001)
    fl = V.Flakes(17)
    g = random.Random(23)
    for s in (-1, 1): # éclats partis du tranchant, puis du plat
        for k in range(15):
            q = -0.98 + 1.88 * (k + 0.5 + g.uniform(-0.25, 0.25)) / 15
            out = np.array([0.0, math.sin(q), -math.cos(q)])
            p = np.array([s * 0.008, 0.690, -0.012]) + out * g.uniform(0.262, 0.286)
            fl.bite(f, p, L.unit((s * 0.93, 0.34 * out[1], 0.34 * out[2])), g.uniform(0.060, 0.090), g.uniform(0.006, 0.0095))
        for k in range(9):
            q = g.uniform(-0.8, 0.75)
            r = g.uniform(0.09, 0.21)
            p = np.array([s * 0.027, 0.690 + math.sin(q) * r, -0.012 - math.cos(q) * r])
            fl.bite(f, p, L.unit((s, g.uniform(-0.28, 0.28), g.uniform(-0.28, 0.28))), g.uniform(0.09, 0.15), g.uniform(0.004, 0.008))
    head = f.object('hache_lame', 'verre_noir', 640, lambda p: np.where(p[:, 2] < -0.23, 0.7, 1.0))
    wood, shards, glow, small = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    haft = [(0.0, -0.235, 0.020), (0.002, -0.12, 0.006), (-0.003, 0.10, -0.004), (0.003, 0.34, 0.004), (0.0, 0.56, 0.010), (0.0, 0.80, 0.004), (0.0, 0.868, -0.004)]
    L.tube(wood, 'bois_brule', haft, [0.030, 0.0200, 0.0190, 0.0205, 0.0235, 0.0280, 0.0160], 8, n=18, ridge=0.06)
    for (at, way, ln, wide) in (((0, 0.70, 0.035), (0.0, 0.10, 1.0), 0.215, 0.040), ((0, 0.775, 0.022), (0.0, 0.62, 0.80), 0.150, 0.030), ((0, 0.632, 0.028), (0.0, -0.46, 0.88), 0.130, 0.027), ((0, 0.84, -0.006), (0.0, 1.0, -0.12), 0.175, 0.034)):
        p, d = np.array(at, float), L.unit(way)
        V.shard(shards, 'metal_lame', [p, p + d * ln * 0.5 + (0, 0.010, 0), p + d * ln + (0, 0.030, 0)], wide, 0.017, (1, 0, 0), g, n=6)
    crack = lambda s, pts: f.settle(np.array([(s * 0.03, y, z) for z, y in pts], float), 0.0012, 14)
    for s in (-1, 1): # la lave monte du manche vers le tranchant
        for pts in ([(-0.030, 0.706), (-0.085, 0.722), (-0.128, 0.700), (-0.196, 0.728), (-0.262, 0.712)], [(-0.034, 0.690), (-0.078, 0.662), (-0.132, 0.640), (-0.170, 0.590), (-0.212, 0.560)],
                    [(-0.040, 0.728), (-0.090, 0.780), (-0.120, 0.812), (-0.168, 0.852)]):
            q = L.spline(crack(s, pts), 9)
            q = f.settle(q + np.array([[0, 0.006 * (-1) ** i, 0] for i in range(9)]), 0.0010, 8)
            L.tube(glow, 'lueur_lave', q, np.interp(np.linspace(0, 1, 9), (0, 0.3, 1), (0.0062, 0.0046, 0.0012)), 3, up=f.normal(q, 0.02).astype(float), flat=0.8, unit=True)
    trunk = _around(haft, 0.0215)
    for start, y0, y1 in ((0.2, 0.300, 0.560), (1.9, 0.225, 0.420), (3.3, 0.340, 0.575), (4.9, 0.235, 0.450)): # fentes du manche
        t = np.linspace(0, 1, 8)
        q = start + 0.55 * t + np.array([0.20 * (-1) ** i for i in range(8)])
        P = trunk.settle(np.stack([np.cos(q) * 0.03, y0 + (y1 - y0) * t, np.sin(q) * 0.03], 1), -0.0004, 10)
        L.tube(glow, 'lueur_lave', P, np.interp(t, (0, 0.55, 1), (0.0010, 0.0050, 0.0010)), 3, up=trunk.normal(P, 0.02).astype(float), flat=0.5, unit=True)
    around = f.copy()
    around.path(haft, 0.026, 0.003, 30)
    for y in (0.612, 0.632, 0.786, 0.806): # colliers de cuir qui tiennent la lame
        K.closed_tube(small, 'cuir_noir', loop(_around(haft, 0.0265), y=y, centre=(0, 0, 0.006), reach=0.06, n=10, lift=0.004), 0.0085, 4, (0, 1, 0), ref=0.0085)
    grip(small, haft, ((-0.205, 0.060), (0.100, 0.200)), 0.0238, 'cuir_noir')

    def paint(t):
        c_, h = V.obsidian(t, fl, f, 3, 1.0, 0.010)
        rim = np.hypot(t.P[:, 1] - 0.690, t.P[:, 2] + 0.012)
        hot = L.step(0.262, 0.302, rim) * L.step(-0.10, -0.16, t.P[:, 2])
        c_ = V.through(c_, hot * 0.80)
        middle = L.step(0.96, 0.62, np.abs(np.arctan2(t.P[:, 1] - 0.690, -t.P[:, 2] - 0.012))) # les pointes restent sombres
        return L.mix(c_, V.CRIMSON[3], L.step(0.292, 0.309, rim) * hot * middle * 0.8), h
    return [head] + wood.objects('hache_bois', 55) + shards.objects('hache_eclat', 30) + small.objects('hache_cuir', 60) + glow.objects('hache_lave', 60), {'verre_noir': paint}


# --- Lance des aurores --------------------------------------------------------------------------------

def crystal(bag, mat, foot, tip, wide, thick, prof, n=9, twist=0.0):
    """Longue lame de cristal à six pans, l'arête au milieu."""
    P = np.linspace(foot, tip, n)
    w = np.interp(np.linspace(0, 1, n), *np.array(prof).T)
    rows = []
    for p, k in zip(P, w):
        rows.append([p + np.array([x * wide * k, 0, z * thick * (0.35 + 0.65 * k)]) for x, z in ((1, 0), (0.30, -1), (-0.30, -1), (-1, 0), (-0.30, 1), (0.30, 1))])
    bag.grid(mat, np.array(rows)[:, ::-1], np.linspace(0, 1, n), np.linspace(0, 1, 7), closed=True, caps=True)


def spear():
    """Une perche de bouleau : la ramure du dragon tient un cristal où danse l'aurore."""
    print('lance', flush=True)
    wood, glow, metal, small = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    joints = (-0.72, -0.26, 0.26, 0.80, 1.34)
    bow = lambda y: np.array([0.004 * math.sin(y * 3.1), y, 0.004 * math.sin(y * 2.3 + 1)])
    for k, (a, b) in enumerate(zip(joints, joints[1:])):
        ys = np.linspace(a, b, 6)
        L.tube(wood, 'bois_bouleau', [bow(y) for y in ys], 0.0168 - 0.0007 * k, 8, unit=True, twist=0.9)
    head = np.array([0.0, 1.355, 0.0])
    crystal(glow, 'lueur_aurore', head, head + (0, 0.520, 0), 0.060, 0.021, ((0, 0.24), (0.10, 0.62), (0.26, 1.0), (0.52, 0.80), (0.80, 0.42), (1.0, 0.0)))
    for s in (-1, 1): # les bois : une branche, deux andouillers
        beam = [(s * 0.008, 1.300, 0), (s * 0.060, 1.352, -0.006), (s * 0.118, 1.440, -0.010), (s * 0.132, 1.545, -0.002), (s * 0.104, 1.640, 0.010)]
        L.tube(wood, 'bois_ramure', beam, [0.0165, 0.0150, 0.0120, 0.0090, 0.0055], 6, n=10, unit=True)
        tips = [(beam[-1], (-s * 0.34, 1.0, 0.10), 0.075, 0.0056)]
        for at, way, ln, r in (((s * 0.082, 1.385, -0.008), (s * 0.95, 0.50, -0.20), 0.080, 0.0086), ((s * 0.129, 1.500, -0.006), (s * 0.80, 0.85, 0.30), 0.070, 0.0072)):
            q = np.array(at) + L.unit(way) * ln
            L.tube(wood, 'bois_ramure', [at, (np.array(at) + q) / 2 + (0, -0.004, 0), q], [r, r * 0.85, r * 0.6], 5, unit=True)
            tips.append((q, way, 0.048, r * 0.6))
        for p, way, ln, r in tips:
            d = L.unit(way)
            L.tube(glow, 'lueur_pointe', [np.array(p) - d * 0.010, np.array(p) + d * ln * 0.45 + (0, 0.004, 0), np.array(p) + d * ln + (0, 0.012, 0)], [r * 1.30, r * 0.85, 0.0008], 5, unit=True)
    P = helix(0.840, 1.305, 0.0196, 5.2, 48) # le ruban d'aurore, serré sur la hampe
    wide = np.interp(np.linspace(0, 1, 48), (0, 0.25, 0.9, 1), (0.05, 0.8, 1, 0.3)) * 0.021
    up = np.array([0.0, 1.0, 0.0])
    band = np.stack([P - up * wide[:, None], P + up * wide[:, None]], 1)
    glow.nappe('lueur_ruban', band[:, ::-1], np.repeat(np.linspace(0, 1, 48)[:, None], 2, 1), np.array([0.0, 1.0]))
    rings = [(y, 0.0205) for y in joints[1:-1]] + [(1.330, 0.0235), (1.345, 0.0205), (-0.700, 0.0195)]
    for y, r in rings: # viroles d'argent, un jonc au milieu
        profile = ((-0.019, 0.90), (-0.013, 1.10), (-0.007, 0.98), (0.0, 1.32), (0.007, 0.98), (0.013, 1.10), (0.019, 0.90))
        L.tube(metal, 'metal_argent', [bow(y) + (0, dy, 0) for dy, _ in profile], [r * k for _, k in profile], 8, unit=True)
    crystal(glow, 'lueur_pointe', np.array([0, -0.715, 0]), np.array([0, -0.795, 0]), 0.0150, 0.0150, ((0, 0.8), (0.35, 1.0), (1.0, 0.0)), 4)
    L.tube(small, 'cuir_nuit', [bow(y) for y in np.linspace(-0.22, 0.20, 13)], [0.0212 if k % 2 else 0.0200 for k in range(13)], 8)
    L.tube(small, 'cuir_nuit', [bow(y) for y in np.linspace(0.32, 0.56, 8)], [0.0208 if k % 2 else 0.0196 for k in range(8)], 8)
    g = random.Random(5)
    for k in range(9): # une constellation court sur la perche
        y = 0.60 + 0.028 * k + g.uniform(-0.006, 0.006)
        q = 0.9 * k + g.uniform(-0.5, 0.5)
        n = np.array([math.cos(q), 0, math.sin(q)])
        K.dome(glow, 'lueur_etoile', bow(y) + n * 0.0150, n, g.choice((0.0036, 0.0050, 0.0066)), 0.7, 5, 1)
    return wood.objects('lance_bois', 55) + metal.objects('lance_argent', 50) + small.objects('lance_cuir', 60) + glow.objects('lance_lueur', 35), {}


# --- Pavois de la colline -----------------------------------------------------------------------------

BOARDS = ((-0.352, -0.182, 0.000, 0.0), (-0.182, 0.004, 0.034, 0.012), (0.004, 0.186, -0.004, 0.030), (0.186, 0.352, 0.018, 0.0)) # bords, dépassement en haut et en bas
RIM = ((-0.345, -0.430), (-0.352, -0.10), (-0.350, 0.24), (-0.322, 0.412), (-0.200, 0.500), (-0.060, 0.560), (0.110, 0.570), (0.250, 0.482), (0.336, 0.400),
       (0.352, 0.16), (0.350, -0.16), (0.338, -0.440), (0.230, -0.545), (0.060, -0.600), (-0.120, -0.580), (-0.260, -0.510))


def bulge(x):
    """Profondeur du pavois, qui bombe vers l'avant."""
    return -0.020 + 0.012 * (np.asarray(x) / 0.36) ** 2


def planks(bag, ring, g):
    """Quatre demi-troncs côte à côte, l'écorce devant, fendus à la hache aux deux bouts."""
    high, low = ring[ring[:, 1] > 0], ring[ring[:, 1] < 0]
    top = lambda x: np.interp(x, *high[np.argsort(high[:, 0])][:, :2].T)
    foot = lambda x: np.interp(x, *low[np.argsort(low[:, 0])][:, :2].T)
    for x0, x1, over, under in BOARDS:
        mid, half = (x0 + x1) / 2, (x1 - x0) / 2
        q = np.linspace(-0.985, 0.985, 6)
        front = mid + half * q
        cut = np.array([g.uniform(-0.012, 0.012) for _ in range(6)])
        y0, y1 = foot(front) - under + cut, top(front) + over + cut[::-1] * (1.6 if over > 0 else 0.6)
        rows = []
        for k, relief in ((0, 0.10), (0.09, 0.28), (0.15, 1.0), (0.38, 0.95), (0.62, 1.04), (0.85, 1.0), (0.91, 0.28), (1, 0.10)): # les bouts amincis laissent passer les racines
            z = bulge(front) - 0.031 * np.sqrt(1 - (q * 0.93) ** 2) * relief * (1 + g.uniform(-0.05, 0.05))
            rows.append(np.stack([front, y0 + (y1 - y0) * k, z], 1))
        n, m = len(rows), len(front)
        rows += [np.stack([front, y, bulge(front) + 0.014], 1) for y in (y0, y1)] # le dos : ses deux bords
        at = lambda i, j: i * m + j
        P = np.concatenate(rows)
        front_ = [(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)) for i in range(n - 1) for j in range(m - 1)]
        ends = [(at(n, j), at(n, j + 1), at(0, j + 1), at(0, j)) for j in range(m - 1)], [(at(n - 1, j), at(n - 1, j + 1), at(n + 1, j + 1), at(n + 1, j)) for j in range(m - 1)]
        sides = [tuple([at(i, 0) for i in range(n)] + [at(n + 1, 0), at(n, 0)])], [tuple([at(n, m - 1), at(n + 1, m - 1)] + [at(i, m - 1) for i in reversed(range(n))])]
        back = [tuple([at(n + 1, j) for j in range(m)] + [at(n, j) for j in reversed(range(m))])]
        faces, uvs = [], []
        for k, (part, a, b) in enumerate(((front_, 1, 0), (ends[0], 0, 2), (ends[1], 0, 2), (sides[0], 1, 2), (sides[1], 1, 2), (back, 1, 0))): # chaque côté a sa place dans l'image
            faces += part
            uvs += [(P[i, a], P[i, b] + 3.0 * k) for face in part for i in face]
        bag.add('bois_ecorce', P, faces, uvs)


def pavise():
    """Quatre demi-troncs ferrés que des racines ont cousus, une pierre levée au milieu."""
    print('pavois', flush=True)
    g = random.Random(8)
    ring = K.resample(L.spline(np.array([(x, y, -0.030) for x, y in RIM + RIM[:1]], float), 160), 34, True)
    logs = L.Kitbag()
    planks(logs, ring, g)
    f = L.Field(L.ticks(-0.40, 0.40, 0.012), L.ticks(-0.66, 0.64, 0.012), L.ticks(-0.080, 0.045, 0.006)) # la face, pour y poser le reste
    f.shape(lambda X, Y, Z: np.maximum(np.maximum(np.abs(X) - F(0.356), np.abs(Y) - F(0.62)), np.maximum(F(-0.045) + F(0.012) * (X / F(0.36)) ** 2 - Z, Z)), (-0.40, -0.66, -0.08), (0.40, 0.64, 0.045), 0.001)
    s2 = 0.0042 * STEP
    stone = L.Field(L.ticks(-0.15, 0.15, s2), L.ticks(-0.32, 0.33, s2), L.ticks(-0.13, -0.01, s2))
    cut_stone(stone, (0.0, -0.005, -0.066), ((1, 0, 0), (0.04, 0.999, 0), (0, 0, 1)), (0.108, 0.290, 0.036), 12, 9, 0.10, 0.012,
              crown=((-0.62, 0.78, -0.05, 0.226), (0.40, 0.90, -0.10, 0.262), (0.05, 0.75, -0.66, 0.226)), room=0.02) # de la marge devant : le dernier signe touche le bas de la pierre
    lines = [np.array([stone.cast((x, y, -0.3), (0, 0, 1), 0.4) if stone.cast((x, y, -0.3), (0, 0, 1), 0.4) is not None else (x, y, -0.10) for x, y in stroke], float)
             for stroke in _runes(('h', 'o', 'l'), 0.138, (0.0, 0.022))] # « hól », la colline, dans la langue des anciens Nordiques
    for line in lines:
        stone.stroke(stone.settle(line, 0.0), 0.0080, 0.0050, 0.0012)
    stone.push(lambda p, n: 0.0018 * L.fbm(p, 26, 4, 3) + 0.0008 * L.fbm(p, 95, 2, 4))
    rock = stone.object('pavois_pierre', 'roche_levee', 460)
    L.cull(rock, lambda p: p[:, 2] > -0.040)
    roots, iron, glow, green, back = L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag(), L.Kitbag()
    around = L.unit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0))
    out = np.cross(around, (0, 0, 1.0))
    q = np.arange(34) / 34 * math.tau * 9
    for start, r in ((0.0, 0.0155), (math.pi, 0.0125)): # deux racines tressées font le bord
        P = ring + out * (np.cos(q + start) * 0.0095)[:, None] + np.array([0, 0, 1.0]) * (np.sin(q + start) * 0.0095)[:, None]
        K.closed_tube(roots, 'racine', P, r, 5, (0, 0, 1.0), ref=0.015)
    veins = [[(-0.33, -0.36), (-0.24, -0.27), (-0.16, -0.17), (-0.10, -0.12)], [(0.33, -0.30), (0.25, -0.21), (0.17, -0.19), (0.10, -0.10)], [(-0.31, 0.38), (-0.22, 0.27), (-0.17, 0.18), (-0.10, 0.12)],
             [(0.30, 0.41), (0.21, 0.31), (0.18, 0.21), (0.10, 0.14)], [(0.02, -0.59), (0.05, -0.47), (-0.01, -0.36), (0.02, -0.27)], [(-0.02, 0.55), (0.03, 0.45), (-0.02, 0.36), (0.01, 0.27)], [(-0.345, 0.02), (-0.25, 0.05), (-0.18, 0.00), (-0.10, 0.03)], [(0.345, 0.06), (0.24, 0.03), (0.17, 0.07), (0.10, 0.02)]]
    for pts in veins: # des racines courent du bord jusqu'à la pierre
        P = L.spline(np.array([(x, y, 0.0) for x, y in pts], float), 9)
        for i, p in enumerate(P):
            hit = f.cast((p[0], p[1], -0.2), (0, 0, 1), 0.4)
            P[i] = (p[0], p[1], (hit[2] if hit is not None else -0.030) - 0.004)
        L.tube(roots, 'racine', K.smooth_line(P, 1)[::1], np.linspace(0.0135, 0.0085, 9) * g.uniform(0.85, 1.2), 4, ref=0.015)
    for y in (0.318, -0.352): # deux bandes de fer, rivetées
        xs = np.linspace(-0.345, 0.345, 11)
        z = np.array([-0.036 + 0.012 * (x / 0.36) ** 2 - 0.018 for x in xs])
        P = np.array([[(x, y + 0.019, d + 0.012), (x, y + 0.016, d), (x, y - 0.016, d), (x, y - 0.019, d + 0.012)] for x, d in zip(xs, z)])
        iron.nappe('metal_ferrure', P[::-1], np.repeat(xs[::-1, None], 4, 1), np.array([0, 0.006, 0.038, 0.044]))
        for x in (-0.300, -0.182, 0.182, 0.300):
            K.dome(iron, 'metal_ferrure', (x, y, -0.053 + 0.012 * (x / 0.36) ** 2), (0, 0, -1.0), 0.0098, 0.6, 6, 1)
    for line in lines:
        q = stone.settle(line, 0.0034)[[i for i in range(len(line)) if i % 5 in (0, 2, 3)]]          # _runes met cinq points par trait droit : les coins restent, le trait suit la pierre
        L.tube(glow, 'lueur_rune_ambre', q, 0.0046, 3, up=stone.normal(q, 0.02).astype(float), flat=0.9)
    spots = [(-0.15, 0.49), (-0.02, 0.545), (0.12, 0.55), (0.29, 0.43), (-0.31, 0.39), (-0.10, -0.24), (0.09, -0.26), (0.02, 0.262), (-0.06, 0.255), (0.10, -0.245), (-0.29, -0.44), (0.21, -0.51)]
    for x, y in spots: # touffes de mousse et d'herbe
        for _ in range(4):
            at = np.array([x + g.uniform(-0.035, 0.035), y + g.uniform(-0.012, 0.012), -0.034 - 0.012 * (abs(x) < 0.11 and abs(y) < 0.27)])
            HILL.blade(green, 'herbe', at, L.unit((g.uniform(-0.4, 0.4), 0.8, -0.65)), g.uniform(0.026, 0.050), 0.0065, g)
    for x, y, r in ((-0.128, -0.262, 0.0150), (-0.150, -0.238, 0.0105), (0.124, -0.268, 0.0125), (0.140, 0.205, 0.0100), (0.158, 0.186, 0.0130)): # champignons
        at = np.array([x, y, -0.040])
        up = L.unit((g.uniform(-0.25, 0.25), 0.90, -0.42))
        L.tube(green, 'pied_blanc', [at + (0, -r * 0.6, 0), at + up * r * 1.9 + (0, 0, -r * 0.5)], [r * 0.36, r * 0.28], 4)
        K.dome(green, 'chapeau_ambre', at + up * r * 1.7 + (0, 0, -r * 0.5), up, r, 0.80, 7, 2)
    for y in (0.330, -0.360): # deux traverses, dans le dos
        P = np.array([[(x, y + 0.026, bulge(x) + 0.013), (x, y + 0.021, bulge(x) + 0.027), (x, y - 0.021, bulge(x) + 0.027), (x, y - 0.026, bulge(x) + 0.013)] for x in (-0.325, -0.11, 0.11, 0.325)], float)
        back.nappe('bois_traverse', P, np.repeat(np.array([0, 0.22, 0.44, 0.65])[:, None], 4, 1), np.array([0, 0.015, 0.057, 0.072]))
    for x, s in ((-0.115, -1), (0.115, 1)): # la poignée et l'énarme, dans le dos
        L.tube(back, 'cuir_poignee', [(x, -0.115, 0.004), (x + s * 0.004, -0.070, 0.026), (x + s * 0.004, 0.070, 0.026), (x, 0.115, 0.004)], 0.0105, 5, n=7, flat=1.6, up=(1.0, 0, 0))
    turned = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]) # couché ici, que la rotation finale redresse
    everything = [rock] + logs.objects('pavois_bois', 45) + roots.objects('pavois_racine', 60) + iron.objects('pavois_fer', 40) + glow.objects('pavois_rune', 60) + green.objects('pavois_herbe', 60) + back.objects('pavois_cuir', 60)
    for ob in everything:
        L.place(ob, (0, 0, 0), matrix=turned)
    flat_lines = [line @ turned.T for line in lines]

    def bark(t):
        P = t.P @ turned.astype(F) # retour debout
        y, x = P[:, 1], P[:, 0]
        n = L.pmap(lambda p: L.fbm(p * np.array([1, 0.16, 1], F), 34, 4, 3), P)
        cord = L.pmap(lambda p: L.ridges(p * np.array([1, 0.13, 1], F), 46, 2, 5), P)
        grit = L.pmap(lambda p: L.fbm(p, 130, 2, 6), P)
        c_ = L.mix((52, 42, 33), (148, 128, 100), np.clip(0.48 + 0.65 * n + 0.25 * grit, 0, 1))
        c_ = L.mix(c_, (22, 17, 13), L.step(0.60, 0.90, cord) * 0.85)
        c_ = L.mix(c_, (186, 166, 132), L.step(0.46, 0.26, cord) * L.step(0.0, 0.4, grit + n) * 0.40)
        low = np.min([np.abs(x - b[1]) for b in BOARDS[:-1]], 0)
        c_ = c_ * (0.42 + 0.58 * L.step(0.002, 0.020, low))[:, None]
        cold = L.step(0.30, 0.62, y + 0.12 * n) + L.step(-0.34, -0.60, y + 0.12 * n) * 0.8
        green_ = L.mix(L.mix(HILL.MOSS[0], HILL.MOSS[1], np.clip(0.5 + grit, 0, 1)), HILL.MOSS[2], L.step(0.1, 0.6, grit + 0.5 * n))
        c_ = L.mix(c_, green_, np.clip(cold * L.step(-0.25, 0.25, n + 0.5 * grit), 0, 1) * 0.88)
        inside = L.step(0.004, 0.012, P[:, 2] - bulge(P[:, 0]).astype(F)) # le dos : bois fendu
        c_ = L.mix(c_, L.mix((104, 74, 46), (164, 126, 82), np.clip(0.5 + 0.8 * n, 0, 1)), inside * 0.9)
        return c_, 0.0012 * n - 0.0010 * L.step(0.60, 0.90, cord)

    def rocky(t):
        c_, h = M.rock(t, (70, 71, 68), (152, 150, 140), 9, 0.4, cell=8.0, warm=(128, 118, 98))
        c_, h = M.lichens(t, c_, h, (176, 128, 56), 0.24, 26, 13, second=(152, 160, 132))
        d = R.near_lines(t.P, flat_lines, 0.03)
        y = t.P[:, 2]
        n = L.pmap(lambda p: L.fbm(p, 30, 3, 15), t.P)
        c_ = L.mix(c_, L.mix(HILL.MOSS[0], HILL.MOSS[2], np.clip(0.5 + 1.2 * n, 0, 1)), np.clip(L.step(-0.16, -0.26, y + 0.10 * n) + L.step(0.22, 0.27, y + 0.08 * n), 0, 1) * 0.9)
        return L.mix(c_, (196, 104, 28), L.step(0.022, 0.004, d) * 0.55), h
    return everything, {'bois_ecorce': bark, 'roche_levee': rocky}


def _runes(word, high, at, gap=1.12):
    """Des runes l'une sous l'autre : lignes de points (x, y), vues de devant (x vers la gauche du porteur)."""
    out = []
    for i, name in enumerate(word):
        y0 = at[1] + ((len(word) - 1) / 2 - i) * high * gap
        for stroke in G.RUNES[name]:
            pts = np.concatenate([np.linspace(a, b, 6)[:-1] for a, b in zip(stroke, stroke[1:])] + [np.array(stroke[-1:])])
            out.append([(at[0] - x * high, y0 + y * high) for x, y in pts])
    return out


# --- Peinture -------------------------------------------------------------------------------------------

def shine(colors, seed):
    """Tuile lumineuse : le cœur clair, les bords plus sombres."""
    def paint(u, v):
        p = np.stack([np.asarray(u, F) * 2, np.asarray(v, F) * 6, np.asarray(u, F) * 0 + seed], 1)
        return L.mix(*colors, np.clip(0.5 + 0.9 * L.fbm(p.astype(F), 2.2, 3, seed), 0, 1))
    return paint


def dawn(u, v):
    """Le cristal de la lance : vert au pied, bleu, violet à la pointe, l'arête presque blanche."""
    u, v = np.asarray(u, F), np.asarray(v, F)
    ray = L.gnoise(np.stack([u * 9, v * 1.4, u * 0], 1).astype(F), 3)
    n = L.fbm(np.stack([u * 5, v * 9, u * 0 + 2], 1).astype(F), 1.0, 3, 4)
    c = L.mix(L.mix((40, 206, 128), (30, 158, 196), L.step(0.10, 0.52, v + 0.10 * ray)), (134, 78, 214), L.step(0.46, 0.92, v + 0.12 * ray))
    c = c * (0.80 + 0.42 * np.clip(0.5 + ray + 0.5 * n, 0, 1))[:, None]
    ridge = np.minimum(np.abs(np.mod(u * 6 + 0.5, 1) - 0.5) * 2, 1)
    c = L.mix(c, (226, 255, 244), L.step(0.22, 0.03, ridge) * 0.62)
    return np.clip(L.mix(c, (240, 255, 250), L.step(0.90, 1.0, v) * 0.7 + L.step(0.50, 0.80, n) * 0.4), 0, 255)


def white_birch(seed, tip=0.0):
    """Écorce de bouleau blanche, lenticelles noires, un peu de rose dessous ; tip : bout sombre."""
    def paint(u, v):
        q, v = np.asarray(u, F) * math.tau, np.asarray(v, F)
        a, b = np.cos(q), np.sin(q)
        at = lambda k, along_: np.stack([a * k, b * k, v * along_], 1).astype(F)
        n = L.fbm(at(1, 7), 1.2, 4, seed)
        slit = L.gnoise(at(1.9, 40), seed + 2)
        c = L.mix((150, 154, 160), (238, 238, 232), np.clip(0.58 + 0.8 * n, 0, 1))
        c = L.mix(c, (206, 160, 132), L.step(0.25, 0.6, L.gnoise(at(1.4, 9), seed + 5)) * 0.45)
        c = L.mix(c, (30, 30, 38), L.step(0.36, 0.50, slit + 0.30 * n) * 0.92)
        c = L.mix(c, (44, 42, 46), L.step(0.42, 0.58, L.gnoise(at(1.0, 5), seed + 9)) * 0.8)
        return np.clip(L.mix(c, (52, 84, 82), L.step(0.55, 1.0, v) * tip), 0, 255)
    return paint


def silver(u, v):
    """Argent poli : le jonc brille, les creux sont noircis."""
    v = np.asarray(v, F)
    n = L.gnoise(np.stack([np.asarray(u, F) * 9, v * 5, v * 0], 1).astype(F), 3)
    bright = 0.5 + 0.5 * np.cos((v - 0.5) * math.tau * 3)
    return L.mix((70, 80, 100), (232, 240, 248), np.clip(bright * 0.9 + 0.25 * n, 0, 1))


def veil(u, v):
    """Le ruban : du bleu nuit au vert vif, un liseré presque blanc."""
    u, v = np.asarray(u, F), np.asarray(v, F)
    ray = L.gnoise(np.stack([u * 5, v * 7, u * 0], 1).astype(F), 6)
    c = L.mix((24, 66, 148), (54, 226, 150), L.step(0.10, 0.85, v + 0.15 * ray))
    c = c * (0.75 + 0.5 * np.clip(0.5 + ray, 0, 1))[:, None]
    return np.clip(L.mix(c, (214, 255, 236), L.step(0.72, 0.95, np.abs(u - 0.5) * 2) * (0.3 + 0.6 * v)), 0, 255)


def cap(u, v):
    """Chapeau de champignon : ambre au bord, roux au sommet, des points clairs."""
    v = np.asarray(v, F)
    c = L.mix((168, 62, 22), (244, 168, 70), L.step(0.15, 0.95, v))
    dots = L.gnoise(np.stack([np.asarray(u, F) * 9, v * 5, v * 0], 1).astype(F), 8)
    return L.mix(c, (255, 236, 200), L.step(0.34, 0.46, dots) * 0.9)


def main():
    pieces, recipes = {}, {}
    for name, build in (('marteau', hammer), ('hache', axe), ('lance', spear), ('pavois', pavise)):
        pieces['butin_' + name], own = build()
        recipes.update(own)
    recipes['metal_ferrure'] = lambda t: M.iron(t, (52, 48, 46), (128, 120, 112), amount=0.55, seed=5)
    char = lambda t: M.bark(t, (15, 13, 14), (66, 58, 56), (6, 5, 6), seed=5, across=120, along_=7)
    swatches = {
        'corde': T.Swatch(lambda t: M.cord(t, (84, 66, 42), (172, 148, 106), K.CORD, seed=3), 0.1634, math.tau * K.CORD, 1.4, wrap=True, lie='across'),
        'bois_manche': T.Swatch(lambda t: M.bark(t, (78, 66, 52), (150, 134, 108), seed=5, across=110, along_=8, lichen=(150, 158, 122)), 0.40, 0.17, 0.9, wrap=True, lie='across'),
        'bois_brule': T.Swatch(char, 0.36, 0.17, 0.8, wrap=True, lie='across'),
        'bois_bouleau': T.Swatch(white_birch(4), 0.54, 0.10, 1.0, unit=True),
        'bois_ramure': T.Swatch(white_birch(7, tip=0.9), 0.30, 0.07, 1.1, unit=True),
        'bois_traverse': T.Swatch(lambda t: M.timber(t, (96, 70, 44), (160, 124, 82), seed=4), 0.60, 0.075, 0.6),
        'chapeau_ambre': T.Swatch(cap, 0.03, 0.03, 0.8, unit=True, shade=1.0),
        'pied_blanc': T.Swatch(lambda t: (np.tile(np.array((188, 176, 150), F), (len(t), 1)), np.zeros(len(t), F)), 0.03, 0.03, 0.4),
        'cuir_poignee': T.Swatch(lambda t: M.leather(t, (58, 40, 27), (112, 78, 50), seed=6), 0.24, 0.17, 1.0, wrap=True, lie='across'),
        'cuir_noir': T.Swatch(lambda t: M.leather(t, (30, 20, 20), (82, 46, 40), seed=8), 0.24, 0.16, 0.9, wrap=True, lie='across'),
        'cuir_nuit': T.Swatch(lambda t: M.leather(t, (22, 28, 52), (62, 80, 120), seed=9), 0.24, 0.14, 0.9, wrap=True, lie='across'),
        'metal_lame': T.Swatch(V.shard_paint(seed=2), 0.24, 2 * V.EDGE, 1.2, v0=-V.EDGE, variants=3),
        'metal_argent': T.Swatch(silver, 0.038, 0.14, 1.0, unit=True),
        'racine': T.Swatch(lambda t: M.bark(t, (58, 46, 34), (142, 118, 88), seed=12, across=120, along_=7, moss=(74, 86, 42)), 0.36, math.tau * 0.015, 1.0, wrap=True, lie='across'),
        'herbe': T.Swatch(M.strand_tile((44, 54, 26), (92, 106, 48), (150, 156, 84), 4, 8, gap=0.2), 0.05, 0.03, 0.9, unit=True),
        'lueur_rune_bleue': T.Swatch(lambda t: (L.mix(*BLUE, L.step(-0.5, 0.5, L.fbm(t.P, 60, 3, 3))), np.zeros(len(t), F)), 0.12, 0.02, 0.6, wrap=True, lie='across', shade=1.0),
        'lueur_rune_ambre': T.Swatch(lambda t: (L.mix(*AMBER, L.step(-0.5, 0.5, L.fbm(t.P, 60, 3, 4))), np.zeros(len(t), F)), 0.12, 0.02, 0.6, wrap=True, lie='across', shade=1.0),
        'lueur_lave': T.Swatch(shine(((255, 74, 40), (255, 206, 140)), 2), 0.10, 0.02, 0.6, unit=True, shade=1.0),
        'lueur_aurore': T.Swatch(dawn, 0.46, 0.16, 1.1, unit=True, shade=1.0),
        'lueur_pointe': T.Swatch(shine(DAWN, 5), 0.07, 0.04, 0.9, unit=True, shade=1.0),
        'lueur_etoile': T.Swatch(lambda t: (np.tile(np.array((214, 255, 240), F), (len(t), 1)), np.zeros(len(t), F)), 0.02, 0.02, 0.4, shade=1.0),
        'lueur_ruban': T.Swatch(veil, 0.70, 0.040, 1.0, unit=True, shade=1.0),
    }
    print('peinture', flush=True)

    def density(ob, p):
        for start, value in (('marteau_pierre', 1.0), ('hache_lame', 1.25), ('pavois_pierre', 1.15), ('pavois_bois', 0.72), ('pavois_fer', 0.8)):
            if ob.name.startswith(start):
                return np.full(len(p), value)
        return np.full(len(p), 0.9)
    T.finish(pieces, os.path.join(DEST, 'butin.png'), os.path.join(DEST, 'butin.glb'), recipes, swatches, density=density, up=(0, math.sin(0.5), math.cos(0.5)), lay=R.LAY, **QUALITY)


if __name__ == '__main__':
    main()
