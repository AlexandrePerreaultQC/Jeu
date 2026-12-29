"""Maisons de tourbe du village de la baleine : pignons de planches entre deux murs de pierre, toits d'herbe, os et flotteurs de verre.

Chaque fonction rend un sac (Bag) ; la façade est à z = 0 et regarde vers +z, la maison s'étend vers -z.
"""
import numpy as np

from baleine import IVORY, longbone
from chantier import (_ICO, UP, Bag, barrel, beam, block, boarding, boulder, cord, crate, door, fish, flat_at, grid, lantern, lashing, lathe, mix, plank, quad, rope,
                      rubble, sheet, spline, step, sweep, tints, tube, tufts, turn, unit, window)
from cote_1 import basket, stones_tint

TAR = ('goudron', (1.0, 0.95, 0.90))
DRIFT = ('bois', (1.0, 0.99, 0.96))                                           # bois flotté, gris d'argent
BONE = (0.98, 0.95, 0.87)
TURF = (0.92, 1.0, 0.80)
TEAL, SEA, JADE, AMBER = (0.30, 0.86, 0.80), (0.34, 0.66, 0.92), (0.46, 0.90, 0.58), (1.0, 0.72, 0.36)
HALO = {TEAL: '35d6c4', SEA: '4aa2f0', JADE: '62dc84', AMBER: 'ffa04a'}


def glass(bag, at, r=0.17, tone=TEAL, drop=0.0, light=False, pool=2.0, force=1.0, reach=7.5, halo=None):
    """Flotteur de verre soufflé dans son filet, pendu sous « at » au bout d'une corde de longueur drop."""
    at = np.asarray(at, float)
    c = at - UP * (drop + r * 1.25)
    v, f = _ICO[1]
    bag.boxed('verre', c + v * r, f, np.clip(np.asarray(tone) * (0.80 + 0.35 * np.clip(v[:, 1:2], -0.6, 1)), 0, 1), 1.0)
    a = np.linspace(0, 2 * np.pi, 9)
    for k in range(3):
        d = np.array((np.cos(k * np.pi / 3), 0, np.sin(k * np.pi / 3)))
        cord(bag, c + r * 1.05 * (np.cos(a)[:, None] * UP + np.sin(a)[:, None] * d), 0.0085 + 0.02 * r, 3, 0.9)
    cord(bag, c + r * 1.06 * np.stack([np.cos(a), 0 * a, np.sin(a)], 1), 0.0085 + 0.02 * r, 3, 0.9)
    if drop:
        rope(bag, at, c + UP * r, 0, 0.010 + 0.01 * r, sides=4)
    else:
        rope(bag, c + UP * r, c + UP * r * 1.35, 0, 0.010 + 0.01 * r, sides=4)
    glow = HALO.get(tuple(tone), '35d6c4')
    bag.halos.append([*c, glow, (halo or 4.6 * r) * force ** 0.5])
    if pool:
        bag.pools.append([*c, glow, pool, 0.24 * force])
    if light:
        bag.lights.append([*c, glow, reach, 1.5 * force])
    return bag


def fluke(bag, at, size=0.62, tint=BONE, rng=None, mat='blanc', thick=0.06, normal=(0, 0, 1)):
    """Queue de baleine découpée, au faîte du pignon. at : le pied de sa tige."""
    low = np.array([(0.055, 0.0), (0.050, 0.30), (0.085, 0.46), (0.24, 0.53), (0.46, 0.60), (0.70, 0.78), (0.86, 1.00)])
    top = np.array([(0.0, 0.0), (0.0, 0.36), (0.0, 0.62), (0.10, 0.755), (0.30, 0.80), (0.58, 0.88), (0.86, 1.00)])
    n = unit(normal)
    x = unit(np.cross(UP, n))
    at = np.asarray(at, float)
    for s in (-1, 1):
        q = lambda p, z: at + np.multiply.outer(p[:, 0] * s * size, x) + np.multiply.outer(p[:, 1] * size, UP) + n * z
        for z, face in ((thick / 2, 1), (-thick / 2, -1)):
            for i in range(len(low) - 1):
                v = np.vstack([q(low[i:i + 2], z), q(top[i:i + 2], z)])
                f = [(0, 1, 3), (0, 3, 2)] if s * face > 0 else [(0, 3, 1), (0, 2, 3)]
                bag.add(mat, v, f, np.vstack([low[i:i + 2], top[i:i + 2]]) * (0.4, 0.8), tint)
        for line, out in ((low, 1), (top[2:], -1)):
            v = np.vstack([q(line, thick / 2), q(line, -thick / 2)])
            m = len(line)
            f = [t for i in range(m - 1) for t in ((i, m + i, i + 1), (i + 1, m + i, m + i + 1))]
            f = f if s * out > 0 else [(a, c, b) for a, b, c in f]
            bag.add(mat, v, f, v[:, :2], np.asarray(tint) * 0.72)
    return bag


def bone_arch(bag, x0, x1, z, high, r=0.10, rng=None, cross=0.35):
    """Deux petites côtes croisées en ogive autour d'une porte."""
    mid = (x0 + x1) / 2
    for s, x in ((-1, x0), (1, x1)):
        reach = abs(x - mid)
        p = spline([(x, -0.15, z), (x + s * 0.10, high * 0.40, z + 0.02), (mid + s * reach * 0.72, high * 0.80, z + 0.03 * s), (mid - s * cross, high * 1.10, z + 0.05 * s)], 12)
        tube(bag, 'os', p, (r * 1.25, r * 1.05, r * 0.9, r * 0.45), 7, tint=mix((0.78, 0.70, 0.56), IVORY, np.linspace(0, 1, 12)[:, None] ** 0.5), rng=rng, flat=0.85)
    lashing(bag, (mid, high * 1.03, z + 0.01), (1, 0, 0), r * 0.95, width=0.16)
    return bag


def skin(bag, mat, P, tint, center):
    """Nappe dont la face visible tourne le dos à center, quel que soit l'ordre de ses points."""
    P = np.asarray(P, float)
    m = P.reshape(-1, 3).mean(0) - np.asarray(center, float)
    n = np.cross(P[:-1, 1:] - P[:-1, :-1], P[1:, :-1] - P[:-1, :-1]).reshape(-1, 3).sum(0)
    c = np.asarray(tint, float)
    if np.dot(n, m) < 0:
        P, c = P[::-1], c[::-1] if c.ndim == 3 else c
    return sheet(bag, mat, P, np.clip(c, 0, 1))


def turf(bag, rng, half, W, D, wall, rise, over=0.36, back=1.9, tint=TURF, ridge=None, ends=(False, False), nz=11, seed=0, tuft=34, deep=0.05, dark=0.42, front=0.10):
    """Toit de tourbe : deux pans épais qui débordent sur les murs, une lèvre d'herbe devant, une croupe derrière.
    ridge(z) : hauteur du faîte si elle change (la grande maison) ; ends : flancs à nu, avec leurs pierres (sinon une voisine
    s'y appuie : le flanc est fermé tout de même, on le voit là où elle est moins profonde) ; front : le nu des pierres de la façade."""
    R = wall + half * rise
    top = ridge or (lambda z: R)
    zs = np.linspace(over, -D, nz)
    c = np.array(((0.0, 1.0, 0.36), (0.22, 0.78, 0.36), (0.48, 0.52, 0.34), (0.76, 0.24, 0.32), (1.05, 0.0, 0.26)))      # (part de la demi-largeur, part de la pente, épaisseur)
    rows = []
    for z in zs:
        k = (top(z) - wall)
        pts = [(half * a, wall + k * b + e) for a, b, e in c] + [(half + (W / 2 - half) * 0.62, wall + 0.10), (W / 2 + 0.03, wall - 0.12)]
        rows.append([(x, y, z) for x, y in pts])
    P = np.array(rows)
    bump = np.sin(P[..., 2] * 1.7 + seed) * 0.045 + np.sin(P[..., 0] * 2.3 + P[..., 2] * 0.9 + seed * 2) * 0.04
    P[..., 1] += bump * np.linspace(0.4, 1, P.shape[1])[None]
    for s in (1, -1):
        q = P * (s, 1, 1)
        q[..., 1] += 0.03 * np.sin(q[..., 0] * 3 + q[..., 2] * 2.1 + seed)
        q[:, 0, 1] = P[:, 0, 1]
        shade = tints(rng, tint, 0.05, 0.02) * (1 + 0.13 * np.sin(q[..., 2] * 1.3 + q[..., 0] * 1.9 + seed))[..., None]
        inside = (0, 0.4 * wall, -D / 2)
        skin(bag, 'gazon', q, shade, inside)
        lip = np.stack([q[0], q[0] + np.stack([0 * q[0, :, 0], -np.interp(np.arange(P.shape[1]), (0, 4, 6), (0.34, 0.32, 0.20)), np.full(P.shape[1], -0.05)], 1)], 1)      # lèvre de terre devant
        skin(bag, 'terre', lip, (0.62, 0.56, 0.46), inside)
        f = np.radians((0, 18, 36, 54, 70, 82, 90))                                                       # croupe arrondie, pierres à son pied
        tail = np.stack([q[-1] * (1 - 0.30 * (1 - np.cos(k)), np.cos(k) ** 0.75, 1) + (0, -0.35 * np.sin(k) ** 6, -back * np.sin(k)) for k in f], 1)
        tail += (0.05 * np.sin(tail[..., 0] * 4 + tail[..., 1] * 3 + seed))[..., None] * (0.3, 0.4, 1) * np.sin(2 * f)[None, :, None]
        shade = np.asarray(tint) * (0.95 + 0.11 * np.sin(tail[..., 0] * 2.7 + tail[..., 1] * 3.1 + seed))[..., None]
        skin(bag, 'gazon', tail, shade, inside)
        rim = tail[-1]                                                                                     # flanc de la croupe : ferme l'arc entre le mur et le sol
        low = np.linspace(0, 1, 6)
        flank = np.stack([np.stack([e[0] + s * (0.30 * low + 0.06 * np.sin(low * np.pi)) * (e[1] + 0.3) / (wall + 0.18), e[1] + (-0.3 - e[1]) * low, np.full(6, e[2])], 1) for e in rim])
        flank[..., 0] += s * 0.06 * np.sin(flank[..., 2] * 2.1 + flank[..., 1] * 3 + seed) * low[None]
        skin(bag, 'gazon', flank, np.asarray(tint) * (0.88 + 0.10 * np.sin(flank[..., 2] * 1.9 + flank[..., 1] * 2.4 + seed))[..., None], inside)
        for k in range(3):
            i = (k + 0.4) / 3 * (len(rim) - 1)
            p = [np.interp(i, np.arange(len(rim)), flank[:, -2, j]) for j in range(3)]
            boulder(bag, (p[0] + s * 0.05, 0.12, p[2]), rng.uniform(0.75, 1.1, 3) * (0.50, 0.52, 0.62), int(rng.integers(9999)), 1, tint=stones_tint(rng), top=(0.56, 0.64, 0.42))
        foot = tail[:, -1]
        for k in range(4):
            i = (k + 0.5) / 4 * (len(foot) - 1)
            p = np.array([np.interp(i, np.arange(len(foot)), foot[:, j]) for j in range(3)])
            boulder(bag, (p[0], 0.10, p[2] - 0.06), rng.uniform(0.75, 1.1, 3) * (0.72, 0.50, 0.46), int(rng.integers(9999)), 1, tint=stones_tint(rng), top=(0.56, 0.64, 0.42))
        tufts(bag, [(foot[j, 0], 0.0, foot[j, 2] - 0.25) for j in range(1, len(foot))], (0.30, 0.60), rng, tint=(0.88, 0.96, 0.70))
        under = np.array([(0, top(over) + 0.02, over - 0.04), (s * half * 1.08, wall - 0.02, over - 0.04), (s * half * 1.08, wall - 0.02, -deep), (0, top(-deep) + 0.02, -deep)])
        quad(bag, 'bois', *(under if s < 0 else under[::-1]), tint=dark)
        under = np.array([(s * half * 1.08, wall - 0.02, over - 0.04), (s * (W / 2 + 0.03), wall - 0.30, over - 0.04), (s * (W / 2 + 0.03), wall - 0.30, -deep), (s * half * 1.08, wall - 0.02, -deep)])
        quad(bag, 'terre', *(under if s < 0 else under[::-1]), tint=(0.50, 0.45, 0.37))                    # et le dessous de la rive, au-dessus des pierres
        side = 0 if s < 0 else 1
        x = s * (W / 2 + 0.03)
        zz = np.r_[front, zs[zs < front - 0.05]]                                                           # les rangs du toit : le flanc suit son bord, sans jour
        flank = ((0, wall - 0.12), (0.10, wall * 0.62), (0.24, 0.55), (0.30, -0.3)) if ends[side] else ((0, wall - 0.12), (0, 0.55), (0, -0.3))
        f = np.stack([np.stack([np.full(len(zz), x + s * dx), np.full(len(zz), y), zz], 1) for dx, y in flank], 1)
        f[:, 0, 1] = np.interp(zz, zs[::-1], q[::-1, -1, 1])
        if ends[side]:
            f[:, 1:, 0] += s * (0.09 * np.sin(f[:, 1:, 2] * 2.1 + f[:, 1:, 1] * 3 + seed) + 0.10 * np.sin(np.pi * np.clip(f[:, 1:, 1] / wall, 0, 1)))
        skin(bag, 'gazon', f, np.asarray(tint) * (0.86 + 0.10 * np.sin(f[..., 2] * 1.9 + f[..., 1] * 2.4 + seed))[..., None], inside)
        edge = f[0] - (s * 0.002, 0, 0)                                                                    # sans toucher le flanc : une forme lointaine réunirait terre et gazon
        cap = np.stack([edge, np.stack([np.full(len(flank), s * (W / 2 - 0.08)), f[0, :, 1], f[0, :, 2]], 1)], 1)          # de la façade au flanc
        skin(bag, 'terre', cap, (0.50, 0.45, 0.37), (0, 0.4 * wall, -D))
        if ends[side]:                                                                                     # flanc à nu : pierres au pied, tourbe au-dessus
            start = (x + s * 0.30, -0.25, 0.05) if s > 0 else (x + s * 0.30, -0.25, -D)
            rubble(bag, flat_at(start, (s, 0, 0)), D, 1.30, (0.52, 0.30), rng, tint=stones_tint(rng), top=lambda q_: 1.02 + 0.16 * np.sin(q_ * 1.7 + seed), back=False, depth=(0.04, 0.14))
            tufts(bag, [(x + s * rng.uniform(0.02, 0.30), y, -rng.uniform(0.1, D)) for y in (0.95, 0.75, 0.0, 0.0) for _ in range(5)], (0.22, 0.46), rng, up=unit((s, 1.2, 0)), tint=(0.88, 0.96, 0.70))
    tip = []
    for k in range(tuft):                                                                                  # herbes du faîte, de la lèvre et des noues
        if k % 3 == 0:
            z = rng.uniform(-D * 0.96, over)
            tip.append((rng.normal(0, 0.12), top(z) + 0.36, z))
        else:
            z = over - 0.04 if k % 3 == 1 else rng.uniform(-D * 0.8, over)
            u = rng.uniform(-1.05, 1.05) * half
            tip.append((u, wall + (top(z) - wall) * (1 - abs(u) / half / 1.05) + 0.30, z))
    tufts(bag, tip, (0.22, 0.46), rng, tint=(0.90, 0.98, 0.70), lean=0.35, cards=2)
    return P


def under_roof(half, wall, R):
    """Le haut d'une façade : le dessous du toit de turf(), pour que le jour n'y passe pas (s : depuis son bord gauche)."""
    return lambda s: R + 0.03 - np.abs(s - half) / (half * 1.08) * (R - wall + 0.04)


def room(b, rng, at, half, D, wall, ridge, front, gap=0.10):
    """L'intérieur d'une maison à pignon : plancher, murs et rampants de planches, chevrons d'os.
    ridge(z) : le faîte ; front : pans de la façade vus du dedans, (de, à, bas), laissant la porte."""
    x, tint = half - 0.02, (1.0, 0.86, 0.68)                                                           # bois neuf : il y fait clair
    n = max(2, round(D / 1.6))
    zs = np.linspace(-gap, -D + 0.12, n + 1)
    for z0, z1 in zip(zs[:-1], zs[1:]):
        for s in (-1, 1):
            low = [(s * x, 0.0, z0), (s * x, 0.0, z1), (s * x, wall + 0.02, z1), (s * x, wall + 0.02, z0)]
            slope = [(s * x, wall, z0), (s * x, wall, z1), (0, ridge(z1) - 0.06, z1), (0, ridge(z0) - 0.06, z0)]
            quad(b, 'bois', *(low if s < 0 else low[::-1]), tint=tint)
            quad(b, 'bois', *(slope if s < 0 else slope[::-1]), tint=tint)
        quad(b, 'bois', (-x, 0.07, z0), (x, 0.07, z0), (x, 0.07, z1), (-x, 0.07, z1), (0.88, 0.75, 0.58))
    end = zs[-1]
    for s0, s1 in ((-x, 0.0), (0.0, x)):                                                                    # le pignon du fond
        a, c = (wall if e else ridge(end) - 0.06 for e in (s0, s1))
        b.boxed('bois', [(s0, 0, end), (s1, 0, end), (s1, c, end), (s0, a, end)], [(0, 1, 2), (0, 2, 3)], tint)
    gable = under_roof(half, wall, ridge(0))
    for lo, hi, y in front:
        s = np.linspace(lo, hi, 4)
        for s0, s1 in zip(s[:-1], s[1:]):
            b.boxed('bois', [at(s1, y, -gap), at(s0, y, -gap), at(s0, max(y, gable(s0)), -gap), at(s1, max(y, gable(s1)), -gap)], [(0, 1, 2), (0, 2, 3)], tint)
    for z in zs[1:-1]:
        for s in (-1, 1):
            tube(b, 'os', [(s * (x - 0.05), 0.0, z), (s * (x - 0.07), wall, z), (s * 0.03, ridge(z) - 0.16, z)], (0.085, 0.075, 0.05), 6, tint=IVORY * 0.9, rng=rng)
        tube(b, 'bois', [(-x, wall + 0.12, z), (x, wall + 0.12, z)], 0.055, 6, tint=(0.78, 0.64, 0.48), rng=rng)


def house(rng, W=4.8, D=8.0, half=1.72, wall=1.80, rise=1.45, face=TAR, trim=BONE, leaf=('bleu', (0.62, 0.86, 0.86)), door_at=-0.55, windows=1, open_=0.0, lamp='verre', ends=(False, False), chimney=0.62,
          top='queue', arch=True, loft=True, light=False, tone=TEAL, warm=1.0, sign=None, door_wide=0.92, door_high=1.90, inside=False):
    """Petite maison de tourbe. face : (matière, teinte) des planches ; leaf : celles de la porte ; tone : verre du flotteur ;
    inside : une vraie pièce derrière la porte (version de jeu)."""
    b = Bag()
    R = wall + half * rise
    at = flat_at((-half, 0, 0), (0, 0, 1))
    gable = under_roof(half, wall, R)
    d0 = half + door_at - door_wide / 2
    holes = [(d0, d0 + door_wide, -1, door_high + 0.02)]
    side = 1 if door_at < 0 else -1
    w0 = half + side * 0.86 - 0.36
    if windows:
        holes.append((w0, w0 + 0.72, 0.95, 1.62))
    if loft:
        holes.append((half - 0.28, half + 0.28, wall + 0.62, wall + 1.14))
    boarding(b, at, (0, 0, 1), gable, 2 * half, holes, face[0], face[1], 0.21, 0.04, 0.0, rng=rng, battens=True, spread=0.08)
    door(b, at, (0, 0, 1), d0, d0 + door_wide, 0.06, door_high, leaf[0], tints(rng, leaf[1], 0.05, 0.01), rng, open_, frame_mat='blanc', frame_tint=trim, wide=0.11)
    if inside:
        room(b, rng, at, half, D, wall, lambda z: R, [(0.0, d0, 0.0), (d0, d0 + door_wide, door_high), (d0 + door_wide, 2 * half, 0.0)])
    elif open_:
        quad(b, 'lueur', at(d0, 0.06, -1.5), at(d0 + 0.92, 0.06, -1.5), at(d0 + 0.92, 1.9, -1.5), at(d0, 1.9, -1.5), (0.75, 0.42, 0.18))
    if windows:
        window(b, at, (0, 0, 1), w0, w0 + 0.72, 0.95, 1.62, 'blanc', trim, (2, 2), rng, shutters=leaf[0], shutter_tint=leaf[1], glass=warm, wide=0.08)
    if loft:
        window(b, at, (0, 0, 1), half - 0.28, half + 0.28, wall + 0.62, wall + 1.14, 'blanc', trim, (2, 2), rng, glass=warm, wide=0.07)
    if arch:
        bone_arch(b, d0 - half - 0.24, d0 - half + door_wide + 0.24, 0.20, door_high + 0.30, 0.085, rng, 0.22)
    turf(b, rng, half, W, D, wall, rise, ends=ends, seed=float(rng.uniform(0, 9)))
    for s in (-1, 1):                                                                                      # rives sculptées, posées devant la lèvre d'herbe
        foot, apex = np.array((s * (half + 0.44), wall - 0.44 * rise + 0.04, 0.34)), np.array((0, R + 0.06, 0.34))
        d = unit(apex - foot)
        n = np.array((-d[1], d[0], 0)) * s
        plank(b, 'blanc', foot, apex + d * 0.10, 0.23, 0.05, (0, 0, 1), trim, 0.012, rng, back=True)
        plank(b, face[0], foot - n * 0.13 + (0, 0, 0.03), apex + d * 0.02 - n * 0.13 + (0, 0, 0.03), 0.07, 0.04, (0, 0, 1), np.asarray(face[1]) * 0.9, 0.01, rng)
        width = W / 2 - half
        x0 = half if s > 0 else -W / 2
        rubble(b, flat_at((x0, -0.2, 0.10), (0, 0, 1)), width, wall + 0.25, (0.34, 0.20), rng, tint=stones_tint(rng), top=lambda q, s=s, x0=x0: wall + 0.22 - 0.30 * abs(x0 + q) / (W / 2), depth=(0.03, 0.12), bevel=0.04)
        inner = np.array([(s * half, -0.2, 0.12), (s * half, wall + 0.15, 0.12), (s * half, wall + 0.15, -0.2), (s * half, -0.2, -0.2)])
        quad(b, 'roc', *(inner if s < 0 else inner[::-1]), tint=0.55)
        tufts(b, [(s * (half + width * q), wall + 0.10 - 0.10 * q, 0.10) for q in (0.2, 0.55, 0.9)] + [(s * (half + width * rng.random()), 0, 0.30) for _ in range(3)], (0.18, 0.40), rng, tint=(0.88, 0.96, 0.70))
    if top == 'queue':
        fluke(b, (0, R + 0.02, 0.37), 0.68, trim, rng)
    elif top == 'croisee':
        for s in (-1, 1):
            longbone(b, (-s * 0.36, R + 0.62, 0.40 + 0.03 * s), (s * 0.30, R - 0.30, 0.40 + 0.03 * s), 0.055, rng, 6, 1.5)
        lashing(b, (0, R + 0.16, 0.40), (0, 0, 1), 0.07, width=0.12)
    if lamp:
        y = wall + 0.42
        s = -side
        p = np.array((s * 0.02 + (d0 + door_wide / 2 - half), door_high + 0.72, 0.05))
        beam(b, 'bois', p, p + (0, 0.05, 0.82), 0.07, 0.08, tint=0.62, rng=rng)
        if lamp == 'verre':
            glass(b, p + (0, 0.02, 0.74), 0.17, tone, 0.06, light, 2.4, 1.0)
        else:
            lantern(b, p + (0, 0.02, 0.74), 1.05, light=light, pool=2.4)
    if chimney:
        z = -D * chimney
        barrel(b, (0.12, R + 0.12, z), 0.27, 0.72, rng, (0.60, 0.50, 0.40), lid=False)
        b.smokes.append([0.12, R + 0.85, z, 0.75, 6.0])
    if sign:
        sign(b, np.array((side * (half + 0.35), 0, 0.2)))
    block(b, 'roc', (d0 + door_wide / 2 - half, 0.03, 0.62), (1.35, 0.20, 0.62), 0.80, turn(rng.uniform(-5, 5)), 0.05, 0.03, rng)
    return b


def workshop(rng, kind='os', W=4.8, D=6.5, half=1.85, wall=1.95, rise=1.25, trim=BONE, tone=JADE, ends=(False, False)):
    """Atelier ouvert sur la rue : 'os' (le sculpteur d'os), 'poisson' (la poissonnière) ou 'verre' (le souffleur de flotteurs)."""
    b = Bag()
    R = wall + half * rise
    deep = 3.0
    turf(b, rng, half, W, D, wall, rise, ends=ends, seed=float(rng.uniform(0, 9)), deep=deep + 0.1, dark=0.85)
    at = flat_at((-half, 0, -deep), (0, 0, 1))
    top = under_roof(half, wall, R)
    boarding(b, at, (0, 0, 1), top, 2 * half, [], 'bois', (0.92, 0.78, 0.62), 0.22, gap=0.0, rng=rng, spread=0.10)
    for s in (-1, 1):
        q = [(0, 0, -deep - 0.04), (s * half, 0, -deep - 0.04), (s * half, float(top(0)), -deep - 0.04), (0, float(top(half)), -deep - 0.04)]
        quad(b, 'bois', *(q if s > 0 else [q[1], q[0], q[3], q[2]]), tint=(0.46, 0.39, 0.31))               # derrière les planches : pas de jour entre elles
        q = [(s * half, 0, 0), (s * half, 0, -deep), (s * half, wall, -deep), (s * half, wall, 0)]
        quad(b, 'bois', *(q if s < 0 else q[::-1]), tint=(0.90, 0.76, 0.60))
        longbone(b, (s * (half - 0.05), -0.1, 0.12), (s * (half - 0.12), wall + 0.12, 0.12), 0.125, rng, 8, 1.35)
        foot, apex = np.array((s * (half + 0.44), wall - 0.44 * rise + 0.04, 0.34)), np.array((0, R + 0.06, 0.34))
        plank(b, 'blanc', foot, apex, 0.23, 0.05, (0, 0, 1), trim, 0.012, rng, back=True)
        x0 = half if s > 0 else -W / 2
        rubble(b, flat_at((x0, -0.2, 0.10), (0, 0, 1)), W / 2 - half, wall + 0.25, (0.34, 0.20), rng, tint=stones_tint(rng), top=lambda q, x0=x0: wall + 0.22 - 0.30 * abs(x0 + q) / (W / 2), depth=(0.03, 0.12), bevel=0.04)
    tube(b, 'os', spline([(-half - 0.2, wall - 0.02, 0.14), (0, wall + 0.26, 0.18), (half + 0.2, wall - 0.02, 0.14)], 12), (0.10, 0.15, 0.10), 8, tint=IVORY, rng=rng)                # linteau : une côte
    fluke(b, (0, R + 0.02, 0.37), 0.68, trim, rng)
    for k in range(3):                                                                                      # établi
        plank(b, 'bois', (-1.25, 0.86, -0.55 - 0.26 * k), (1.25, 0.86, -0.55 - 0.26 * k), 0.25, 0.06, UP, tints(rng, (0.86, 0.74, 0.58), 0.07), 0.01, rng, back=True)
    for x in (-1.05, 1.05):
        for z in (-0.52, -1.10):
            beam(b, 'bois', (x, 0, z), (x, 0.82, z), 0.10, 0.10, tint=0.70, rng=rng)
    if kind == 'os':
        for k in range(7):
            x = -1.0 + 0.32 * k
            longbone(b, (x, 0.94, -0.62), (x + rng.uniform(-0.12, 0.12), 0.94, -1.05), rng.uniform(0.035, 0.06), rng, 6, 1.5)
        for k in range(5):
            longbone(b, (-1.2 + 0.6 * k, 1.35 + 0.2 * (k % 2), -deep + 0.08), (-0.95 + 0.6 * k, 1.95 + 0.1 * (k % 2), -deep + 0.08), 0.05, rng, 6, 1.4)
        fluke(b, (0.95, 0.90, -0.85), 0.42, IVORY, rng, 'os')
    elif kind == 'poisson':
        for k, tone_ in enumerate(((0.94, 0.95, 0.96), (0.95, 0.80, 0.70), (0.80, 0.88, 0.94))):
            basket(b, (-0.85 + 0.85 * k, 0.90, -0.82), rng, 0.30, 0.22)
        for x in np.arange(-1.45, 1.5, 0.26):
            fish(b, (x, wall + 0.08 + 0.22 * (1 - (x / 1.6) ** 2), 0.16), rng.uniform(0.46, 0.62), yaw=rng.uniform(55, 125), rng=rng, tint=((0.94, 0.95, 0.96), (0.95, 0.80, 0.70), (0.96, 0.92, 0.80))[int(rng.integers(3))])
    else:
        for k in range(9):
            glass(b, (-1.45 + 0.36 * k, wall + 0.02 + 0.24 * (1 - ((k - 4) / 4.5) ** 2), 0.16), (0.10, 0.14, 0.12)[k % 3], (TEAL, JADE, SEA, AMBER)[k % 4], 0.06 + 0.12 * (k % 2), light=k == 4, pool=0, halo=0.55)
        for k in range(6):
            glass(b, (-1.0 + 0.4 * k, 1.16, -0.82), 0.12, (SEA, TEAL, AMBER, JADE)[k % 4], 0, pool=0, halo=0.4)
    glass(b, (0, wall + 0.75, -1.3), 0.20, tone if kind != 'poisson' else AMBER, 0.25, True, 3.0, 1.2)
    for x, z in ((-1.35, -1.9), (1.4, -2.1)):
        barrel(b, (x, 0, z), rng=rng, lid=rng.random() < 0.5)
    return b


def hide(corners, rng, tint=(0.95, 0.88, 0.78), sag=0.35, n=(4, 3), lace=True):
    """Peaux de phoque cousues, tendues entre quatre points et lacées de corde ; n : pièces en long et en travers."""
    a, b, c, d = (np.asarray(p, float) for p in corners)
    u, v = np.linspace(0, 1, n[0] * 2 + 1), np.linspace(0, 1, n[1] * 2 + 1)
    U, V = np.meshgrid(u, v, indexing='ij')
    p = (a * (1 - U)[..., None] + b * U[..., None]) * (1 - V)[..., None] + (d * (1 - U)[..., None] + c * U[..., None]) * V[..., None]
    mid = (a + b + c + d) / 4
    pinch = 0.10 * (4 * U * (1 - U) * (np.abs(V - 0.5) * 2) ** 3 + 4 * V * (1 - V) * (np.abs(U - 0.5) * 2) ** 3)
    p = p + (mid - p) * pinch[..., None] - UP * (sag * np.sin(np.pi * U) * np.sin(np.pi * V))[..., None]
    bag = Bag()
    if np.cross(p[0, -1] - p[0, 0], p[-1, 0] - p[0, 0])[1] < 0:
        p = p[::-1]
    N = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    for i in range(n[0]):
        for j in range(n[1]):
            k = np.ix_(range(2 * i, 2 * i + 3), range(2 * j, 2 * j + 3))
            q = p[k]
            uv = np.stack(np.meshgrid(np.linspace(0, 0.8, 3), np.linspace(0, 0.8, 3), indexing='ij'), -1) + rng.random(2)
            col = np.broadcast_to(np.clip(tints(rng, tint, 0.07, 0.014), 0, 1), (3, 3, 3))
            grid(bag, 'toile', q, uv, col, N[k])
    for k in range(1, n[0]):
        cord(bag, p[2 * k] + N[2 * k] * 0.008, 0.012, 3, 0.55)
    for k in range(1, n[1]):
        cord(bag, p[:, 2 * k] + N[:, 2 * k] * 0.008, 0.012, 3, 0.55)
    if lace:
        for x in (p[0, 0], p[-1, 0], p[-1, -1], p[0, -1]):
            y = min((a, b, c, d), key=lambda e: np.linalg.norm(e - x))
            rope(bag, x, y + unit(y - mid) * 0.35, 0, 0.018, sides=4)
        for line in (p[0], p[-1], p[:, 0], p[:, -1]):
            cord(bag, line, 0.020, 4, 0.85)
    return bag
