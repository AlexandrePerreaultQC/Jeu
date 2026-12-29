"""39.1 « Les Coques renversées » : un village de navires tirés sur la grève et retournés sur des murs de pierre.

    python cote_1.py <terrain-39.json> <images> <dossier de sortie> [studio]
"""
import sys

import numpy as np
from scipy import ndimage

from chantier import (UP, Bag, Place, barrel, beam, block, boarding, boulder, coil, cord, crate, door, fish, flags, flat_at, lantern, lashing, lathe, lengths,
                      mix, oar, plank, quad, rope, rubble, sheet, shield, spline, step, strakes, sweep, tints, tube, tufts, turn, unit, window)
from marine import beast, boat, capstan, curl, hull_shape, longship, mast, pier, pole_net, rack, section

TAR = (1.0, 0.95, 0.90)
SHIELDS = [((0.60, 0.20, 0.15), (0.88, 0.84, 0.74)), ((0.24, 0.36, 0.42), (0.86, 0.82, 0.72)), ((0.72, 0.53, 0.25), (0.24, 0.22, 0.21)), ((0.30, 0.40, 0.33), (0.88, 0.84, 0.74))]
RED, CREAM = (0.62, 0.22, 0.18), (0.92, 0.89, 0.81)
FLAT = 3.6                      # hauteur du plateau
TAVERN = (25.0, 45.0, -64)      # la taverne : x, z, cap
DECK = 1.16                     # le pont de la taverne, dans le repère du navire
TABLES = ((-1.25, -1.6), (1.20, -0.9), (-1.15, 3.0), (1.05, 4.0), (-0.9, 5.3))
RISE = 1.5                      # la terrasse de la grande nef au-dessus de la place
MASTS = 6.2                     # les deux bannières de son parvis, dans le jeu : de part et d'autre de la porte
# Teintes du dedans : à peine vues par la porte des planches ; claires dans le jeu, où l'on entre.
SHUT = dict(hull=(0.42, 0.36, 0.30), front=0.34, floor=0.45, stone=0.42)
LIVED = dict(hull=(0.92, 0.78, 0.60), front=(0.94, 0.82, 0.64), floor=(0.86, 0.73, 0.56), stone=(0.92, 0.90, 0.86), rib=(0.74, 0.59, 0.43))
RIBS = 1.45                     # une membrure tous les tant de mètres, vue du dedans


def roof(L, B, H, W, porch):
    """Coque retournée, coupée au maître-bau : S(t, f), t de la façade (+z) à l'étrave, f du plat-bord à la quille."""
    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        back, front = np.clip((t - 0.34) / 0.66, 0, 1), np.clip(1 - t / 0.34, 0, 1)
        b = B * np.maximum(1 - back ** 2.4, 0) ** 0.72 * (1 - 0.05 * front) + 0.10
        low = W + 0.34 * front ** 2 - 0.22 * back ** 2
        top = W + H * (1 - 0.70 * back ** 2.7) + 0.55 * front ** 2
        x, y = section(f)
        return np.stack([b * x, low + (top - low) * y, porch - t * L - 0.25 * front ** 2 * (1 - y) * -1], -1)
    return S


def braid(bag, at, normal, s0, s1, y, wide=0.09, rng=None, tint=(1.0, 0.88, 0.66), vertical=False):
    """Frise d'entrelacs sculptée : deux brins qui se croisent sur une planche."""
    n = max(3, round((s1 - s0) / 0.25)) * 4 + 1
    s = np.linspace(s0, s1, n)
    a = (s - s0) / 0.25 * np.pi
    for k in (0, 1):
        off = np.sin(a + k * np.pi) * wide
        z = 0.022 + 0.014 * np.cos(a + k * np.pi)
        p = np.stack([at(y + off[i], s[i], z[i]) if vertical else at(s[i], y + off[i], z[i]) for i in range(n)])
        sweep(bag, 'bois', p, np.array(((-0.030, -0.014), (0, 0.022), (0.030, -0.014))), normal, tint, rng, flat=True, caps=False)
    return bag


def nave(rng, L=11.5, B=3.05, H=3.7, W=1.25, porch=1.25, moss=0.35, head='curl', ports=3, opening=0.0, shutters='bleu', shields=0, rivets=0.0, chimney=True,
         wide_door=False, rose=0.42, strake=9, nt=20, wall=(0.92, 0.83, 0.71), leaf=(0.50, 0.30, 0.22), paint=None, door_half=0.58, hearth=None):
    """Maison sous une demi-coque : façade en ogive vers +z, hublots, quille sculptée. Rend (sac, coque).
    hearth : l'âtre du jeu, (x, z, large, profond, haut) ; la maison a alors un vrai dedans, et sa cheminée au-dessus de l'âtre."""
    b = Bag()
    skin = LIVED if hearth else SHUT
    lining = ('bois', skin['hull'])
    S = roof(L, B, H, W, porch)
    mossy = (lambda t, f: np.clip(moss * step(0.45, 1.0, f) * (0.55 + 0.45 * np.sin(t * 23 + f * 9) * np.sin(t * 7 + 2)) + 0.10 * step(0.6, 1, t), 0, 0.85)) if moss else None
    if paint:                                                                    # œuvres vives peintes : elles sont en l'air
        low = max(2, round(strake * 0.38))
        cut = low / strake
        strakes(b, 'goudron', S, low, 0.050, nt, TAR, rng, 0.13, 3.4, L, down=True, phi=(0, cut), inside=lining)
        strakes(b, paint[0], S, strake - low, 0.050, nt, paint[1], rng, 0.09, 3.4, L, down=True, phi=(cut, 1), mossy=mossy, inside=lining)
        line = S(np.linspace(0.01, 0.985, 24), np.full(24, cut))                       # ligne de flottaison blanche
        for s in (-1, 1):
            sweep(b, 'blanc', line * (s, 1, 1) + np.array((s * 0.035, 0.0, 0)), np.array(((-0.02, -0.055), (-0.02, 0.055), (0.02, 0.055), (0.02, -0.055))), UP, 0.86, rng, flat=True)
    else:
        strakes(b, 'goudron', S, strake, 0.050, nt, TAR, rng, 0.13, 3.4, L, down=True, rivets=rivets, mossy=mossy, inside=lining)
    # Quille et étrave, puis la figure de proue au-dessus de la porte.
    t = np.linspace(0, 1, 22)
    ridge = S(t, np.ones(22)) * (0, 1, 1) + UP * 0.05
    foot = np.array([(0, 0.55, ridge[-1][2] - 0.16), (0, -0.2, ridge[-1][2] - 0.22)])
    line = np.vstack([ridge, foot])
    sweep(b, 'goudron', line, np.array(((-0.10, -0.12), (-0.10, 0.10), (-0.05, 0.15), (0.05, 0.15), (0.10, 0.10), (0.10, -0.12))), np.array((0.0, 0.3, 1.0)) * 0 + UP, 0.95, rng, flat=True)
    y0, z0 = ridge[0][1] - 0.10, ridge[0][2] - 0.75
    if head == 'beast':
        beast(b, curl((y0, z0), 1.65, 1.35, 0.50, 0.36), 0.30, 0.46, 'bois', (0.70, 0.57, 0.43), rng)
    else:
        p = curl((y0, z0), 1.60, 1.15, 1.25, 0.40)
        k = np.linspace(1.5, 0.42, len(p))
        sweep(b, 'bois', p, np.array([(-0.5, -0.4), (-0.5, 0.4), (-0.3, 0.5), (0.3, 0.5), (0.5, 0.4), (0.5, -0.4), (0.3, -0.5), (-0.3, -0.5)]) * (0.19, 0.28), np.array((0.0, 0, 1)), (0.66, 0.54, 0.42), rng,
              flat=True, scale=np.stack([k, k], 1))
    # Plat-bord : la lisse qui borde la coque, le bord coupé et ses arêtiers clairs.
    for s in (-1, 1):
        g = S(np.linspace(0, 0.985, 24), np.zeros(24)) * (s, 1, 1)
        sweep(b, 'bois', g + UP * 0.02, np.array(((-0.09, -0.09), (-0.09, 0.07), (0.09, 0.07), (0.09, -0.09))), UP, (0.62, 0.53, 0.43), rng, flat=True)
        f = np.linspace(0, 1, 13)
        e = S(np.zeros(13), f) * (s, 1, 1)
        e[-1] = (0, e[-1][1] + 0.02, e[-1][2])
        sweep(b, 'bois', e + (0, 0.01, 0.0), np.array(((-0.17, -0.10), (-0.17, 0.08), (-0.12, 0.11), (0.12, 0.11), (0.17, 0.08), (0.17, -0.10))), np.array((0.0, 0, 1)), (0.93, 0.83, 0.68), rng, flat=True)
        for q in (0.10, 0.24):                                                    # membrures visibles sous le porche
            f = np.linspace(0.02, 0.99, 10)
            r = S(np.full(10, q * porch / 1.25 * 0.72), f) - np.array((0.0, 0.10, 0))
            r[:, 0] = np.maximum(r[:, 0] - 0.10, 0)
            sweep(b, 'bois', r * (s, 1, 1), np.array(((-0.06, -0.06), (-0.06, 0.06), (0.06, 0.06), (0.06, -0.06))), np.array((0.0, 0, 1)), 0.5, rng, flat=True, caps=False)
    # Façade : pierres au pied, planches en ogive, porte, fenêtres et rose.
    zf = 0.0
    tf = (porch - zf) / L
    f = np.linspace(0.10, 1, 60)
    edge = S(np.full(60, tf), f)
    half = edge[0, 0] - 0.04
    at = flat_at((-half, 0, zf), (0, 0, 1))
    N = np.array((0.0, 0, 1))
    top = lambda s: float(np.interp(-abs(s - half), -edge[:, 0], edge[:, 1])) - 0.03
    dw = 0.95 if wide_door else door_half
    dh = 2.35 if wide_door else 2.02
    holes = [(half - dw, half + dw, -1, 0.10 + dh)]
    glass = []
    for s in (-1, 1):
        c = half + s * (dw + (half - dw) * 0.52)
        w = min(0.40, (half - dw) * 0.26)
        if half - dw > 1.1:
            glass.append((c - w, c + w, 1.12, 1.88))
    base = 0.62
    rubble(b, at, 2 * half, base, (0.42, 0.26), rng, [(half - dw - 0.16, half + dw + 0.16, -1, 9)], (0.05, 0.13), tint=stones_tint(rng))
    boarding(b, at, N, top, 2 * half, holes + glass, 'bois', wall, 0.21, rng=rng, bottom=lambda s: base - 0.05, battens=True, spread=0.12)
    for lo, hi, y in ((0.0, half - dw, 0.0), (half + dw, 2 * half, 0.0), (half - dw, half + dw, 0.10 + dh)):
        s = np.linspace(lo, hi, 5)
        for s0, s1 in zip(s[:-1], s[1:]):
            quad(b, 'bois', at(s1, y, -0.17), at(s0, y, -0.17), at(s0, top(s0), -0.17), at(s1, top(s1), -0.17), skin['front'])
            quad(b, 'bois', at(s0, y, -0.16), at(s1, y, -0.16), at(s1, top(s1), -0.16), at(s0, top(s0), -0.16), np.asarray(wall) * 0.5)      # l'ombre entre deux planches
    q = S(np.linspace(tf, 0.97, 9), np.zeros(9)) * (1, 0, 1) + UP * 0.09
    for a, c in zip(q[:-1], q[1:]):
        quad(b, 'bois', c * (-1, 1, 1), a * (-1, 1, 1), a, c, skin['floor'])
    door(b, at, N, half - dw, half + dw, 0.10, 0.10 + dh, 'bois', leaf, rng, opening, frame_tint=(0.90, 0.78, 0.60), wide=0.17)
    braid(b, lambda s, y, z: at(s, y, 0.06 + z), N, 0.12, 0.10 + dh, half - dw - 0.085, 0.05, rng, vertical=True)
    braid(b, lambda s, y, z: at(s, y, 0.06 + z), N, 0.12, 0.10 + dh, half + dw + 0.085, 0.05, rng, vertical=True)
    for g in glass:
        window(b, at, N, *g, 'bois', (0.95, 0.86, 0.70), (2, 3), rng, shutters, 0.95, wide=0.09)
    ybeam = 0.10 + dh + 0.42
    w = float(np.interp(ybeam, edge[:, 1], edge[:, 0])) - 0.05
    beam(b, 'bois', (-w, ybeam, zf + 0.09), (w, ybeam, zf + 0.09), 0.20, 0.24, tint=(0.74, 0.62, 0.48), rng=rng)
    braid(b, lambda s, y, z: at(s, y, 0.19 + z), N, half - w + 0.2, half + w - 0.2, ybeam, 0.075, rng, (1.0, 0.88, 0.66))
    yr = ybeam + 0.24 + rose
    if rose:                                                                     # la rose : une roue de gouvernail vitrée
        wheel(b, (0, yr, zf + 0.05), rose, rng)
    for s in (-1, 1):                                                            # poteaux du porche, contrefiches
        e = S(np.array(0.02), np.array(0.0)) * (s, 1, 1)
        x = e[0] - s * 0.16
        tube(b, 'bois', [(x, -0.25, e[2] - 0.12), (x, e[1] - 0.05, e[2] - 0.12)], (0.12, 0.105), 8, tint=(0.66, 0.56, 0.45), rng=rng)
        block(b, 'roc', (x, 0.08, e[2] - 0.12), (0.44, 0.30, 0.44), 0.82, turn(rng.uniform(-20, 20)), 0.05, 0.03, rng)
        lashing(b, (x, e[1] - 0.45, e[2] - 0.12), UP, 0.115, width=0.16)
    low = float(top(half))
    lantern(b, (0, min(low - 0.15, ybeam + 0.95 + rose), porch - 0.28), 1.35, light=True, reach=7.5, force=1.0, pool=3.0)
    # Mur de pierre en fer à cheval, sous le plat-bord.
    q = np.linspace(tf, 0.995, 46)
    side = S(q, np.zeros(46))
    path = np.vstack([side * (1, 0, 1), (side * (-1, 0, 1))[::-1][1:]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    way = unit(np.gradient(path, axis=0))
    out = np.cross(way, UP)
    out = out * np.sign(np.sum(out[:20] * path[:20] * (1, 0, 0)))
    hy = np.concatenate([side[:, 1], side[::-1][1:, 1]]) - 0.02

    def around(s, y, n):
        s = np.clip(np.asarray(s, float), 0, d[-1])
        p = np.stack([np.interp(s, d, path[:, k]) for k in range(3)], -1)
        m = np.stack([np.interp(s, d, out[:, k]) for k in range(3)], -1)
        return p + UP * np.asarray(y, float)[..., None] + m * (np.asarray(n, float) - 0.02)[..., None]
    rubble(b, around, d[-1], W + 0.3, (0.50, 0.29), rng, (), (0.05, 0.15), tint=stones_tint(rng), top=lambda s: float(np.interp(s, d, hy)))
    thick = 0.30 if hearth else 0.45                                                 # mince dans le jeu : on y passe sans mettre la tête dedans
    for i in range(0, len(path) - 3, 3):
        p, r = path[i] - out[i] * thick, path[i + 3] - out[i + 3] * thick
        quad(b, 'roc', r, p, p + UP * hy[i], r + UP * hy[i + 3], skin['stone'], two=True)
    # Hublots le long des flancs : au soir, un navire éclairé.
    for s in (-1, 1):
        for q in np.linspace(0.27, 0.62, ports):
            porthole(b, S, q, 0.235, s, rng)
    # Cordes lestées de pierres jetées par-dessus la coque.
    for q in (0.34, 0.58, 0.76):
        f = np.concatenate([np.linspace(0.0, 1, 9), np.linspace(1, 0.0, 9)[1:]])
        r = S(np.full(17, q), f)
        r[8:, 0] *= -1
        c = np.array((0, r[:, 1].mean() * 0.75, r[0, 2]))
        r = r + unit((r - c) * (1, 1, 0)) * 0.085
        ends = [np.array((r[k, 0] * 1.03, r[k, 1] - 0.42, r[k, 2])) for k in (0, -1)]
        cord(b, np.vstack([ends[0], r, ends[1]]), 0.024, 4, 0.85)
        for e in ends:
            boulder(b, e - UP * 0.12, (0.34, 0.30, 0.28), int(rng.integers(9999)), 1, tint=0.85)
            lashing(b, e - UP * 0.10, (0, 0, 1), 0.155, width=0.05)
    stack = S(np.array((porch - hearth[1]) / L if hearth else 0.52), np.array(0.62))       # là où la cheminée perce la coque
    if chimney:
        p = stack
        chimney_stack(b, (p[0], p[1] - 0.55, p[2]), 0.74, 1.95, rng)
    for i in range(shields):                                                      # boucliers au plat-bord
        for s in (-1, 1):
            q = 0.14 + 0.50 * (i + 0.5) / shields
            e, u = S(np.array(q), np.array(0.0)), S(np.array(q), np.array(0.15))
            shield(b, ((u[0] + 0.10) * s, e[1] + 0.28, e[2]), (s, 0.10, 0), 0.40, rng, SHIELDS[i % len(SHIELDS)], 4 if i % 2 else 2)
    # Herbe au pied des pierres et mousse sur le mur.
    k = rng.integers(2, len(path) - 2, 34)
    tufts(b, path[k] + out[k] * rng.uniform(0.16, 0.42, (34, 1)), (0.24, 0.55), rng, tint=(0.80, 0.86, 0.70))
    if hearth:
        flue(b, hearth, (stack[0], stack[1] - 0.45, stack[2]), 0.72, rng)
        framework(b, S, tf, L, path - out * 0.30, hy, rng)
    return b, S


def flue(b, hearth, foot, wide, rng):
    """Le conduit de pierre qui monte de l'âtre à la souche ; foot : le milieu du pied de la souche."""
    x, z, across, along, high = hearth
    low = [np.array((x + i * across / 2, high - 0.03, z + k * along / 2)) for i, k in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    top = [np.asarray(foot, float) + (i * wide / 2, 0, k * wide / 2) for i, k in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    for i in (0, 1, 3):                                                          # vers la pièce, puis les deux joues ; le dos est contre la coque
        a, c, d, e = low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]
        n = unit(np.cross(c - a, e - a))
        long, up = np.linalg.norm(c - a), np.linalg.norm((d + e - a - c) / 2)

        def at(s, y, out, a=a, c=c, d=d, e=e, n=n, long=long, up=up):
            u, v = (np.asarray(q, float)[..., None] for q in (np.asarray(s) / long, np.asarray(y) / up))
            return (a * (1 - u) + c * u) * (1 - v) + (e * (1 - u) + d * u) * v + n * np.asarray(out, float)[..., None]
        rubble(b, at, long, up, (0.52, 0.32), rng, depth=(0.02, 0.07), bevel=0.04, tint=stones_tint(rng) * 1.05)
    beam(b, 'bois', (x - across / 2 - 0.06, high + 0.02, z - along / 2 - 0.12), (x - across / 2 - 0.06, high + 0.02, z + along / 2 + 0.12), 0.16, 0.18, tint=LIVED['rib'], rng=rng)


def framework(b, S, front, L, wall, high, rng):
    """La charpente vue du dedans : membrures, carlingue sous la quille, lisse sur le mur de pierre."""
    for q in np.arange(front + 0.9 / L, 0.93, RIBS / L):
        f = np.linspace(0.0, 0.985, 10)
        r = S(np.full(10, q), f) - UP * 0.10
        r[:, 0] = np.maximum(r[:, 0] - 0.11, 0)
        for s in (-1, 1):
            sweep(b, 'bois', r * (s, 1, 1), np.array(((-0.07, -0.06), (-0.07, 0.06), (0.07, 0.06), (0.07, -0.06))), np.array((0.0, 0, 1)), tints(rng, LIVED['rib'], 0.07), rng, flat=True, caps=False)
    t = np.linspace(front + 0.2 / L, 0.95, 14)
    ridge = S(t, np.ones(14)) * (0, 1, 1) - UP * 0.10
    sweep(b, 'bois', ridge, np.array(((-0.24, -0.05), (-0.24, 0.05), (0.24, 0.05), (0.24, -0.05))), UP, np.asarray(LIVED['rib']) * 0.92, rng, flat=True)
    sweep(b, 'bois', wall[1:-1:3] + UP * high[1:-1:3, None], np.array(((-0.26, -0.05), (-0.26, 0.05), (0.26, 0.05), (0.26, -0.05))), UP, LIVED['rib'], rng, flat=True)


def stones_tint(rng):
    return tints(rng, (0.86, 0.865, 0.87), 0.04, 0.008)


def chimney_stack(b, at, wide, high, rng, tint=None):
    """Souche de cheminée en moellons, coiffée d'une dalle ; at : le milieu de son pied."""
    at = np.asarray(at, float)
    for n in ((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)):
        n = np.asarray(n, float)
        rubble(b, flat_at(at + n * wide / 2 - np.cross(UP, n) * wide / 2, n), wide, high, (0.34, 0.21), rng, depth=(0.02, 0.07), bevel=0.035, tint=stones_tint(rng) if tint is None else tint, back=True)
    block(b, 'ardoise', at + UP * (high + 0.05), (wide + 0.24, 0.10, wide + 0.24), 0.70, turn(rng.uniform(-4, 4)), 0.02, 0.02, rng)
    for x in (-1, 1):
        block(b, 'roc', at + (x * wide * 0.32, high + 0.21, 0), (0.17, 0.24, wide * 0.8), 0.72, None, 0.03, 0.02, rng)
    block(b, 'ardoise', at + UP * (high + 0.37), (wide + 0.10, 0.07, wide + 0.10), 0.62, turn(rng.uniform(-6, 6)), 0.02, 0.02, rng)
    b.smokes.append([*(at + UP * (high + 0.30)), 0.9, 7.5])


def wheel(b, at, r, rng, tint=(0.80, 0.66, 0.48)):
    """Fenêtre ronde à rayons, comme une roue de gouvernail."""
    at = np.asarray(at, float)
    a = np.linspace(0, 2 * np.pi, 17)
    disc = np.vstack([at[None], at + np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1)])
    b.add('vitre', disc + (0, 0, 0.012), [(0, i, i + 1) for i in range(1, 17)], np.vstack([(0.5, 0.55), np.stack([0.5 + 0.42 * np.cos(a), 0.55 - 0.42 * np.sin(a)], 1)]))
    ring = at + np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + 0.03], 1)
    sweep(b, 'bois', ring, np.array(((-0.05, -0.04), (-0.05, 0.05), (0.05, 0.05), (0.05, -0.04))), np.array((0.0, 0, 1)), tint, rng, flat=True, caps=False)
    for k in range(4):
        d = np.array((np.cos(k * np.pi / 4 + 0.2), np.sin(k * np.pi / 4 + 0.2), 0))
        plank(b, 'bois', at - d * (r + 0.13) + (0, 0, 0.055), at + d * (r + 0.13) + (0, 0, 0.055), 0.045, 0.04, (0, 0, 1), np.asarray(tint) * 0.9, 0.008, rng)
    hub = Bag()
    lathe(hub, 'fer', [(0.09, 0), (0.08, 0.035), (0.04, 0.06), (0, 0.065)], 10, tint=0.7)
    b.merge(hub, at + (0, 0, 0.055), pitch=90)


def porthole(b, S, t, f, s, rng, r=0.21):
    """Hublot rond percé dans la coque, cerclé de fer."""
    p = S(np.array(t), np.array(f))
    e = 0.01
    n = unit(np.cross(S(np.array(t + e), np.array(f)) - p, S(np.array(t), np.array(f + e)) - p))
    n = n * (1 if n[0] > 0 else -1)
    p, n = p * (s, 1, 1), n * (s, 1, 1)
    x = unit(np.cross(UP, n))
    m = np.stack([x, np.cross(n, x), n], 1)
    h = Bag()
    a = np.linspace(0, 2 * np.pi, 13)
    h.add('vitre', np.vstack([(0, 0, 0.05), np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a + 0.05], 1)]), [(0, i, i + 1) for i in range(1, 13)],
          np.vstack([(0.5, 0.55), np.stack([0.5 + 0.40 * np.cos(a), 0.55 - 0.40 * np.sin(a)], 1)]))
    sweep(h, 'fer', np.stack([np.cos(a) * (r + 0.02), np.sin(a) * (r + 0.02), 0 * a + 0.04], 1), np.array(((-0.045, -0.06), (-0.04, 0.04), (0.04, 0.04), (0.045, -0.06))), np.array((0.0, 0, 1)), 0.72, rng, flat=True, caps=False)
    for q in (0, np.pi / 2):
        d = np.array((np.cos(q), np.sin(q), 0)) * r
        plank(h, 'fer', -d + (0, 0, 0.068), d + (0, 0, 0.068), 0.028, 0.02, (0, 0, 1), 0.6, 0.004, caps=False)
    b.merge(h, p, matrix=m)


if __name__ == '__main__' and sys.argv[-1] == 'studio':
    from chantier import Studio
    rng = np.random.default_rng(11)
    P = Studio('nef')
    h, S = nave(rng, opening=0, head='beast')
    P.put(h, 0, 0, name='nef')
    P.shade(cell=0.12)
    P.view('a', (6.5, 2.2, 9.0), (0.2, 2.6, -1.5), 50)
    P.view('b', (-13.5, 4.8, 0.5), (0, 2.0, -4.5), 46)
    P.view('c', (2.2, 1.7, 5.2), (0, 2.3, 0), 62)
    P.view('n', (6.5, 2.2, 9.0), (0.2, 2.6, -1.5), 50, night=1.0)
    P.write(sys.argv[3], sys.argv[2], {})


# --- Le village -----------------------------------------------------------------------------------------------------

def skeleton(rng, L=15.0, half=1.9, deep=1.7):
    """Navire en chantier : quille, étraves et membrures à nu, quelques virures posées, étais et échafaud."""
    from marine import hull_shape
    b = Bag()
    S = hull_shape(L, half, deep, (0.25, 1.1), 0.30, 2.6)
    wood = (0.86, 0.72, 0.54)
    strakes(b, 'bois', S, 5, 0.035, 25, wood, rng, 0.07, 3.0, L, down=False, phi=(0.52, 1.0), inside=('bois', (0.70, 0.58, 0.44)))
    keel = S(np.linspace(0, 1, 33), np.ones(33)) * (0, 1, 1) - UP * 0.06
    sweep(b, 'bois', keel, np.array(((-0.07, -0.10), (-0.07, 0.10), (0.07, 0.10), (0.07, -0.10))), np.array((0.0, 0, 1)), (0.74, 0.60, 0.44), rng, flat=True)
    for q in np.linspace(0.09, 0.91, 14):
        f = np.linspace(0.0, 1, 11)
        r = S(np.full(11, q), f)
        r[:, 0] = np.maximum(r[:, 0] - 0.07, 0)
        r[:, 1] += 0.04
        r = np.vstack([r, r[::-1][1:] * (-1, 1, 1)])
        r[0] += UP * rng.uniform(0.05, 0.35)
        r[-1] += UP * rng.uniform(0.05, 0.35)
        sweep(b, 'bois', r, np.array(((-0.055, -0.05), (-0.055, 0.05), (0.055, 0.05), (0.055, -0.05))), np.array((0.0, 0, 1)), tints(rng, (0.84, 0.70, 0.52), 0.06), rng, flat=True)
    top = float(S(np.array(0.0), np.array(0.0))[1])
    p = curl((top - 0.6, L / 2 - 0.35), 1.1, 1.9, 0.75, 0.40)
    k = np.linspace(1, 0.45, len(p))
    box = np.array([(-0.5, -0.4), (-0.5, 0.4), (-0.3, 0.5), (0.3, 0.5), (0.5, 0.4), (0.5, -0.4), (0.3, -0.5), (-0.3, -0.5)])
    sweep(b, 'bois', p, box * (0.17, 0.28), np.array((0.0, 0, 1)), wood, rng, flat=True, scale=np.stack([k, k], 1))
    p = curl((top - 0.6, -L / 2 + 0.35), 0.9, 1.5, 0.5, 0.42, back=True)
    k = np.linspace(1, 0.55, len(p))
    sweep(b, 'bois', p, box * (0.17, 0.28), np.array((0.0, 0, -1)), wood, rng, flat=True, scale=np.stack([k, k], 1))
    for q in np.linspace(0.18, 0.82, 5):                                           # étais
        for s in (-1, 1):
            e = S(np.array(q), np.array(0.50)) * (s, 1, 1)
            tube(b, 'bois', [e + (0, -0.05, 0), (e[0] + s * rng.uniform(1.0, 1.4), -0.9, e[2] + rng.uniform(-0.3, 0.3))], (0.06, 0.07), 7, tint=(0.66, 0.60, 0.52), rng=rng)
    for z in np.linspace(-L * 0.36, L * 0.36, 5):                                    # tins sous la quille
        block(b, 'bois', (0, -0.30, z), (1.5, 0.30, 0.34), (0.60, 0.53, 0.45), None, 0.03, 0.02, rng)
        block(b, 'bois', (0, -0.62, z), (2.2, 0.34, 0.38), (0.52, 0.46, 0.40), None, 0.03, 0.02, rng)
    x = half + 1.15                                                                # échafaud d'un côté
    for z in (-3.6, 0, 3.6):
        for dx in (0, 1.0):
            tube(b, 'bois', [(x + dx, -1.0, z), (x + dx, 2.3, z)], 0.055, 7, tint=(0.70, 0.64, 0.56), rng=rng)
        beam(b, 'bois', (x - 0.15, 1.05, z), (x + 1.15, 1.05, z), 0.08, 0.10, tint=0.62, rng=rng)
        lashing(b, (x, 1.05, z), UP, 0.06, width=0.14)
        lashing(b, (x + 1, 1.05, z), UP, 0.06, width=0.14)
    for k in range(4):
        plank(b, 'bois', (x + 0.10 + k * 0.26, 1.15, -4.2 + rng.uniform(-0.3, 0.1)), (x + 0.10 + k * 0.26, 1.15, 4.2 + rng.uniform(-0.1, 0.3)), 0.24, 0.045, UP, tints(rng, (0.80, 0.70, 0.57), 0.08), 0.01, rng, back=True)
    tube(b, 'bois', [(x + 1.05, -1.0, 4.9), (x + 1.05, 2.0, 4.0)], 0.04, 6, tint=0.7, rng=rng)
    tube(b, 'bois', [(x + 0.55, -1.0, 4.9), (x + 0.55, 2.0, 4.0)], 0.04, 6, tint=0.7, rng=rng)
    for k in range(6):
        u = (k + 0.7) / 7
        tube(b, 'bois', [(x + 0.52, -1.0 + 3 * u, 4.9 - 0.9 * u), (x + 1.08, -1.0 + 3 * u, 4.9 - 0.9 * u)], 0.025, 5, tint=0.75, rng=rng)
    return b


def awning(P, corners, sag=0.5, colors=(CREAM, RED), bands=6, rng=None):
    """Voile tendue au-dessus de la place, entre des mâts ; corners : quatre points."""
    a, b, c, d = (np.asarray(p, float) for p in corners)
    u, v = np.linspace(0, 1, bands * 2 + 1), np.linspace(0, 1, 9)
    U, V = np.meshgrid(u, v, indexing='ij')
    p = (a * (1 - U)[..., None] + b * U[..., None]) * (1 - V)[..., None] + (d * (1 - U)[..., None] + c * U[..., None]) * V[..., None]
    p = p - UP * (sag * (4 * U * (1 - U) * 0.6 + 4 * V * (1 - V) * 0.6 - 0.5 * (4 * U * (1 - U)) * (4 * V * (1 - V))))[..., None]
    bag = Bag()
    sheet(bag, 'toile', p, columns=[np.asarray(colors[(k // 2) % 2]) for k in range(len(u) - 1)])
    for line in (p[0], p[-1], p[:, 0], p[:, -1]):
        cord(bag, line, 0.020, 4, 0.9)
    P.objects.setdefault('tente', Bag()).merge(bag)


def string(P, a, b, rng, count=4, sag=0.9, name='guirlande', force=0.8):
    """Corde de lanternes entre deux points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    bag = Bag()
    rope(bag, a, b, sag, 0.016, n=11)
    for k in range(count):
        t = (k + 0.5) / count
        p = a + (b - a) * t - UP * (sag * 4 * t * (1 - t) + 0.02)
        lantern(bag, p, 0.95, pool=2.4, force=force)
    P.objects.setdefault(name, Bag()).merge(bag)


def boardwalk(P, points, wide, rng, high=0.13, name='passerelle', tint=(0.86, 0.79, 0.69)):
    """Chemin de planches posé sur le sable : il suit le relief."""
    p = spline([(a, 0, b) for a, b in points], 200)
    d = lengths(p)
    n = int(d[-1] / 0.27)
    s = (np.arange(n) + 0.5) * d[-1] / n
    c = np.stack([np.interp(s, d, p[:, k]) for k in range(3)], 1)
    way = unit(np.gradient(c, axis=0))
    side = np.cross(UP, way)
    y = P.ground(c[:, 0], c[:, 2])
    y = ndimage.gaussian_filter1d(y, 3) + high
    b = Bag()
    for k in range(n):
        if rng.random() < 0.02:
            continue
        w = wide / 2 + rng.uniform(-0.05, 0.12, 2)
        q = c[k] + UP * (y[k] + rng.uniform(-0.012, 0.012))
        t = unit(side[k] + way[k] * rng.uniform(-0.03, 0.03))
        plank(b, 'bois', q - t * w[0], q + t * w[1], 0.25, 0.05, UP + way[k] * -np.gradient(y)[k] / 0.27, tints(rng, tint, 0.10, 0.012), 0.012, rng)
    for e in (-1, 1):
        q = c[::4] + side[::4] * e * wide * 0.33 + UP * (y[::4] - 0.11)[:, None]
        sweep(b, 'bois', q, np.array(((-0.07, -0.07), (-0.07, 0.06), (0.07, 0.06), (0.07, -0.07))), UP, 0.62, rng, flat=True)
    P.objects.setdefault(name, Bag()).merge(b)


def lamp_post(P, x, z, yaw, rng, y=None, light=False, name='lampes', high=2.45):
    l = Bag()
    tube(l, 'bois', [(0, -0.4, 0), (rng.uniform(-0.05, 0.05), high, rng.uniform(-0.05, 0.05))], (0.07, 0.05), 7, tint=(0.84, 0.75, 0.63), rng=rng)
    beam(l, 'bois', (-0.10, high - 0.16, 0), (0.62, high - 0.10, 0), 0.06, 0.08, tint=(0.80, 0.70, 0.58), rng=rng)
    tube(l, 'bois', [(0.02, high - 0.62, 0), (0.42, high - 0.16, 0)], 0.026, 5, tint=0.72, rng=rng)
    lashing(l, (0, high - 0.16, 0), UP, 0.06, width=0.12)
    lantern(l, (0.52, high - 0.16, 0), 1.05, light=light, pool=2.6, reach=8)
    P.put(l, x, z, yaw, y=y, name=name)


def sentry(rng, paint='bleu', tint=(0.80, 0.86, 0.86)):
    """Cabane de pêcheur : une barque coupée en deux, debout sur son maître-bau."""
    S = hull_shape(6.4, 1.02, 0.95, (0.10, 0.42), 0.45)
    h = Bag()
    strakes(h, 'goudron', S, 2, 0.022, 15, TAR, rng, 0.10, 2.4, 6.4, down=False, phi=(0, 0.42), trange=(0.0, 0.5), inside=('bois', (0.40, 0.35, 0.30)))
    strakes(h, paint, S, 3, 0.022, 15, tint, rng, 0.10, 2.4, 6.4, down=False, phi=(0.42, 1), trange=(0.0, 0.5), inside=('bois', (0.40, 0.35, 0.30)))
    t = np.linspace(0.01, 0.5, 13)
    for s in (-1, 1):
        sweep(h, 'bois', S(t, 0 * t) * (s, 1, 1) + UP * 0.01, np.array(((-0.045, -0.04), (-0.045, 0.04), (0.045, 0.04), (0.045, -0.04))), UP, (0.90, 0.80, 0.66), rng, flat=True)
    keel = S(np.linspace(0, 0.5, 17), np.ones(17)) * (0, 1, 1)
    sweep(h, 'bois', np.vstack([S(np.array(0.0), np.array(0.0)) * (0, 1, 1) + (0, 0.22, 0.06), keel]), np.array(((-0.04, -0.06), (-0.04, 0.05), (0.04, 0.05), (0.04, -0.06))), np.array((0.0, -1.0, 0.001)), (0.66, 0.56, 0.45), rng, flat=True)
    b = Bag()
    deep = float(S(np.array(0.5), np.array(0.0))[1])
    b.merge(h, (0, 0, -deep + 0.0), yaw=180, pitch=-90)
    q = np.linspace(0, 0.5, 40)
    e = S(q, 0 * q)
    half = float(e[-1, 0]) - 0.03
    at = flat_at((-half, 0, -0.10), (0, 0, 1))
    top = lambda s: float(np.interp(-abs(s - half), -e[::-1, 0], e[::-1, 2]))
    door_ = (half - 0.42, half + 0.42, -1, 1.80)
    boarding(b, at, (0, 0, 1), top, 2 * half, [door_], 'bois', (0.92, 0.84, 0.72), 0.17, rng=rng, spread=0.10)
    door(b, at, (0, 0, 1), half - 0.42, half + 0.42, 0.04, 1.78, 'bois', tints(rng, (0.62, 0.50, 0.38), 0.10), rng, 0, frame_tint=(0.88, 0.76, 0.58), wide=0.10)
    lantern(b, (0, 2.42, 0.22), 0.8, pool=1.8, force=0.8)
    coil(b, (half + 0.35, 0, 0.1))
    return b


def basket(b, at, rng, r=0.30, h=0.34, fill='poisson'):
    lathe(b, 'corde', [(r * 0.72, 0), (r * 0.95, h * 0.55), (r, h)], 10, at, tint=tints(rng, (0.86, 0.72, 0.52), 0.08), rng=rng)
    lathe(b, 'corde', [(r * 1.04, h - 0.02), (r * 1.04, h + 0.03), (r * 0.92, h + 0.03)], 10, at, tint=0.72)
    if fill:
        lathe(b, fill, [(r * 0.94, h * 0.80), (r * 0.55, h * 0.98), (0, h * 1.02)], 10, at, tint=0.92)


def stall(rng, colors=(RED, CREAM), hang=True):
    """Étal de poisson : table inclinée, caisses, jupe de toile, perche où pendent les prises."""
    b = Bag()
    front, back, y0, y1 = 0.48, -0.48, 0.74, 1.02
    for k in range(5):
        a = (k + 0.5) / 5
        z, y = front + (back - front) * a, y0 + (y1 - y0) * a
        plank(b, 'bois', (-1.5, y, z), (1.5, y, z), 0.20, 0.04, (0, 0.96, 0.28), tints(rng, (0.92, 0.82, 0.68), 0.08), 0.008, rng, back=True)
    for x in (-1.35, 1.35):
        beam(b, 'bois', (x, 0, front - 0.06), (x, y0, front - 0.06), 0.09, 0.09, tint=0.78, rng=rng)
        beam(b, 'bois', (x, -0.1, back + 0.02), (x, 2.35, back + 0.02), 0.09, 0.09, tint=0.78, rng=rng)
    n = 12
    for k in range(n):                                                              # jupe rayée, à peine plissée
        x0, x1 = -1.5 + 3.0 * k / n, -1.5 + 3.0 * (k + 1) / n
        w0, w1 = 0.05 * np.sin(k * 1.9), 0.05 * np.sin((k + 1) * 1.9)
        c = np.asarray(colors[k % 2])
        quad(b, 'toile', (x0, 0.18, front + 0.03 + w0), (x1, 0.18, front + 0.03 + w1), (x1, y0 - 0.02, front + 0.02), (x0, y0 - 0.02, front + 0.02), c)
    m = turn(0, np.degrees(np.arctan2(y1 - y0, front - back)))
    for k, x in enumerate(np.linspace(-1.05, 1.05, 4)):
        c = Bag()
        crate(c, (0, 0, 0), (0.60, 0.14, 0.66), rng, (0.90, 0.80, 0.64), slats=1, fill='poisson')
        for q in range(5):
            f = Bag()
            fish(f, (0, 0, 0), rng.uniform(0.46, 0.56), rng=rng, tint=((0.94, 0.95, 0.96), (0.95, 0.80, 0.70), (0.80, 0.88, 0.94), (0.96, 0.92, 0.80))[k])
            c.merge(f, (-0.22 + q * 0.11, 0.165, -0.27 + rng.uniform(-0.03, 0.03)), pitch=-90, yaw=rng.uniform(-9, 9))
        b.merge(c, (x, (y0 + y1) / 2 + 0.02, 0), matrix=m)
    if hang:
        tube(b, 'bois', [(-1.75, 2.30, back + 0.02), (1.75, 2.30, back + 0.02)], 0.04, 6, tint=0.85, rng=rng)
        for x in np.arange(-1.25, 1.3, 0.25):
            if abs(x) > 0.2:
                fish(b, (x, 2.27, back + 0.08), rng.uniform(0.55, 0.75), yaw=rng.uniform(60, 120), rng=rng)
        lantern(b, (0, 2.27, back + 0.12), 1.0, pool=2.4)
    return b


def grass(P, rng, n, spots, dune=36.0):
    """Herbe là où l'on ne marche pas, par bouquets ; sur le sable (z > dune), des oyats pâles et hauts. spots : [x, z, rayon]."""
    bag = Bag()
    for _ in range(n):
        x0, z0, r = spots[int(rng.integers(len(spots)))]
        a, q = rng.uniform(0, 6.283), r * rng.random() ** 0.5
        x, z = x0 + np.cos(a) * q, z0 + np.sin(a) * q
        sand = z > dune
        k = int(rng.integers(4, 10)) if sand else int(rng.integers(2, 5))
        p = np.stack([x + rng.normal(0, 0.34 if sand else 0.26, k), np.zeros(k), z + rng.normal(0, 0.34 if sand else 0.26, k)], 1)
        p[:, 1] = P.ground(p[:, 0], p[:, 2])
        tufts(bag, p, (0.50, 1.05) if sand else (0.28, 0.60), rng, tint=(0.95, 0.94, 0.82) if sand else (0.80, 0.90, 0.72))
    P.objects.setdefault('herbes', Bag()).merge(bag)


def village(survey, P=None):
    P = P or Place(survey, 'cote-1')
    HALL, SQUARE = (1.5, -5.5), (1.5, 18.5)

    def terrace(x, z, h):                                                            # la grande nef domine la place
        if P.game:                                                                   # un talus d'une case, aux points de la grille
            return h + RISE * np.interp(x, (-12, -8, 8, 12), (0, 1, 1, 0)) * np.interp(z, (-32, -28, 0, 4), (0, 1, 1, 0))
        d = np.maximum(np.abs(x - HALL[0]) / 12.0, np.abs(z - (HALL[1] - 5.0)) / 15.5)
        return h + 1.5 * (1 - step(0.86, 1.12, d))
    P.shape_ground(terrace)
    P.mirror = lambda x, z: z > 66                                                    # les lanternes du ponton, dans l'eau
    g = lambda x, z: float(P.ground(x, z))
    P.clear_roads(75, lambda x, z: x > 46)
    P.lane([(58, 13), (44, 3), (24, 8), (12, 14), (3, 20), (2, 32), (2, 42)], 2.0)
    P.yard(*SQUARE, 9.5)
    rng = np.random.default_rng(39)
    homes = [  # x, z, cap, longueur, demi-largeur, hauteur, proue, volets, porte ouverte, boucliers, porte, dessous peint
        (-13.2, 4.8, 19, 11.0, 2.95, 3.6, 'curl', 'bleu', 0, 0, (0.50, 0.30, 0.22), ('rouge', (0.92, 0.86, 0.80))), (-20.8, 15.2, 47, 12.5, 3.2, 3.9, 'beast', 'ocre', 62, 0, (0.40, 0.46, 0.44), ('bleu', (0.84, 0.92, 0.90))),
        (-24.0, 28.2, 73, 10.5, 2.85, 3.5, 'curl', 'rouge', 0, 3, (0.44, 0.38, 0.30), None),
        (16.0, 5.0, -19, 11.5, 3.0, 3.7, 'curl', 'ocre', 0, 3, (0.34, 0.42, 0.48), None), (23.6, 15.2, -46, 12.5, 3.25, 4.0, 'beast', 'bleu', 0, 0, (0.52, 0.34, 0.22), ('blanc', (0.80, 0.82, 0.80))),
        (27.2, 28.2, -73, 10.5, 2.85, 3.4, 'curl', 'rouge', 58, 0, (0.42, 0.44, 0.36), ('rouge', (0.80, 0.84, 0.84)))]
    if P.game:                                                                       # hors du talus, large d'une case dans le jeu
        homes[0] = (-14.95, 4.0) + homes[0][2:]
    walls = ((0.95, 0.87, 0.75), (0.90, 0.87, 0.81), (0.98, 0.88, 0.72), (0.92, 0.88, 0.80), (0.96, 0.88, 0.76), (0.93, 0.85, 0.73))
    green = []
    for k, (x, z, yaw, L, B, H, head, shut, opening, sh, leaf, paint) in enumerate(homes):
        h, _ = nave(np.random.default_rng(100 + k), L, B, H, head=head, shutters=shut, opening=95 if P.game else opening, shields=sh, moss=(0.45, 0.60, 0.35, 0.5, 0.40, 0.6)[k], wall=walls[k], leaf=leaf, paint=paint,
                    door_half=0.70 if P.game else 0.58, hearth=(B - 0.45, -4.3, 0.8, 1.4, 1.2) if P.game else None)    # comme dans coast_homes.gd
        name = 'nef_%d' % (k + 1)
        P.put(h, x, z, yaw, name=name, sink=0.02)
        m = turn(yaw)
        if P.game:
            deep = L - 1.25
            c = np.array((x, 0, z)) + m @ (0, 0, -deep / 2)
            P.home('hull_house', c[0], c[2], yaw, (2 * B + 0.5, 2.4, deep))
            stern(P, x, z, yaw, B + 0.25, deep / 2, ((0.80, 0.93, 1.16, 1.62),), 1.62)
        front = np.array((x, 0, z)) + m @ (0, 0, 2.8)
        P.yard(front[0], front[2], 2.2)
        f = Bag()
        flags(f, P.ground, (front[0], front[2]), 2.2, 4.0, yaw, 0.62, rng, drop=0.10, edge=0.5)
        P.objects[name].merge(f)
        side = Bag()                                                                  # au flanc : rames, tonneaux, bois fendu
        for q in range(3):
            oar(side, (B + 0.75 + 0.16 * q, 0, -1.2 - 0.5 * q), (B * 0.98 + 0.05 * q, 2.9, -1.5 - 0.5 * q), rng)
        barrel(side, (-B - 0.55, 0, 0.5), rng=rng, lid=k % 2 == 0)
        barrel(side, (-B - 0.80, 0, -0.35), 0.26, 0.66, rng=rng)
        logs(side, (B + 0.55, 0, -4.2), 2.2, 5, rng)
        P.put(side, x, z, yaw, name=name)
        for q in ((B + 0.9, -3), (-B - 0.9, -3), (B + 0.9, -7), (-B - 0.9, -7), (0, -L - 0.5)):
            e = np.array((x, 0, z)) + m @ (q[0], 0, q[1])
            green.append((e[0], e[2], 2.2))
        if opening and not P.game:                                                   # le feu, derrière la porte ouverte
            q = np.array((x, 0, z)) + m @ (0, 0, -2.6)
            P.put(hearth(rng), q[0], q[2], name=name, y=g(x, z) + 0.08)
    hall, S = nave(np.random.default_rng(77), 22.0, 5.2, 6.6, 1.9, 2.2, 0.40, 'beast', 5, 95 if P.game else 0, 'rouge', 7, chimney=True, wide_door=True, rose=0.80, strake=13, nt=30, wall=(0.96, 0.87, 0.73), leaf=(0.56, 0.24, 0.18),
                   paint=('rouge', (0.86, 0.82, 0.78)), hearth=(3.77, -13.61, 0.9, 1.8, 1.5) if P.game else None)      # comme dans coast_homes.gd
    P.put(hall, *HALL, 0, name='grande_nef', sink=0.02)
    if P.game:
        P.home('hull_hall', HALL[0], HALL[1] - 9.9, 0, (11.0, 3.4, 19.8))
        stern(P, HALL[0], HALL[1], 0, 5.5, 9.9, ((0.83, 0.95, 1.16, 1.59), (0.56, 0.78, 1.59, 1.84)), 1.84)
        P.stern_steps(hall, *HALL, 0, 19.8, (3.4, 4.4, 5.4))
        P.put(forecourt(P, HALL, rng, g), 0, 0, y=0, name='terrasse')
    else:
        court = Bag()
        flags(court, P.ground, (HALL[0], HALL[1] + 4.2), 6.0, 5.6, 0, 0.90, rng, drop=0.04, edge=0.6)
        y0, y1, zt = g(HALL[0], HALL[1] + 13.5), g(HALL[0], HALL[1] + 7.2), HALL[1] + 7.6
        at = flat_at((HALL[0] - 11.5, y0 - 0.1, zt), (0, 0, 1))
        for s0, s1 in ((0.0, 9.3), (13.7, 23.0)):                                          # soutènement de la terrasse
            rubble(court, lambda s, y, n, s0=s0: at(s + s0, y, n), s1 - s0, y1 - y0 + 0.22, (0.62, 0.34), rng, tint=stones_tint(rng), top=lambda s: y1 - y0 + 0.10 + 0.10 * np.sin(s * 2.1))
            for s in np.arange(s0 + 0.35, s1 - 0.2, 0.72):
                block(court, 'roc', at(s, y1 - y0 + 0.20, -0.16), (0.70, 0.17, 0.62), tints(rng, (0.84, 0.85, 0.86), 0.07, 0.008), turn(rng.uniform(-5, 5)), 0.045, 0.03, rng)
        for k in range(6):                                                               # degrés
            h = (y1 - y0) * (6 - k) / 6
            for s in np.arange(-1.65, 1.7, 1.1):
                block(court, 'roc', (HALL[0] + s, y0 + h / 2 - 0.04, zt + 0.15 + k * 0.36), (1.08, h + 0.08, 0.40), tints(rng, (0.86, 0.87, 0.88), 0.06, 0.008), None, 0.04, 0.02, rng)
        for s in (-1, 1):
            block(court, 'roc', (HALL[0] + s * 2.5, y1 + 0.35, zt - 0.1), (0.75, 0.95, 0.75), 0.86, None, 0.06, 0.03, rng)
            court.merge(brazier(rng), (HALL[0] + s * 2.5, y1 + 0.82, zt - 0.1), scale=0.9)
            m_, top_ = mast(rng, 7.4, 0.10, flag=np.array((0.76, 0.26, 0.21) if s < 0 else (0.44, 0.56, 0.60)), tint=(0.86, 0.77, 0.65), stones=False)
            banner(m_, (s * 0.0, 6.6, 0.10), 1.15, 3.4, (np.array(RED) * 1.2, np.array(CREAM)) if s < 0 else ((0.40, 0.52, 0.57), np.array(CREAM)), rng)
            court.merge(m_, (HALL[0] + s * 7.4, y1, zt - 0.9))
        flags(court, P.ground, (HALL[0], zt + 6.5), 4.6, 8.0, 0, 0.80, rng, drop=0.05, edge=0.8)
        P.put(court, 0, 0, y=0, name='terrasse')
    # Le chantier naval, sur la cale qui descend à la mer.
    zc, xc = 50.0, 2.0
    slope = np.degrees(np.arctan2(g(xc, zc - 7) - g(xc, zc + 7), 14.0))
    P.put(skeleton(np.random.default_rng(8)), xc, zc, y=g(xc, zc) + 0.66, pitch=slope, name='chantier')
    slip = Bag()
    for s in (-1, 1):
        beam(slip, 'bois', (xc + s * 0.95, g(xc, 40) + 0.10, 40), (xc + s * 0.95, g(xc, 58) + 0.10, 58), 0.24, 0.24, tint=(0.80, 0.73, 0.64), rng=rng, seg=4)
        beam(slip, 'bois', (xc + s * 0.95, g(xc, 58) + 0.10, 58), (xc + s * 0.95, -1.4, 80), 0.24, 0.24, tint=(0.56, 0.57, 0.50), rng=rng, seg=4)
    for z in np.arange(40.5, 79, 1.5):
        y = np.interp(z, (40, 58, 80), (g(xc, 40) + 0.0, g(xc, 58) + 0.0, -1.5))
        tube(slip, 'bois', [(xc - 1.7 + rng.uniform(-0.1, 0.1), y - 0.04, z), (xc + 1.7 + rng.uniform(-0.1, 0.1), y - 0.04, z)], 0.12, 7, tint=mix((0.80, 0.73, 0.64), (0.50, 0.52, 0.45), np.clip((z - 60) / 10, 0, 1)), rng=rng)
    for k in range(16):                                                               # bois d'œuvre empilé
        r, c = k // 6, k % 6
        plank(slip, 'bois', (xc - 5.6 + c * 0.32 + 0.1 * r, g(xc - 5, 47) + 0.22 + 0.12 * r, 43.8 + rng.uniform(-0.2, 0.2)), (xc - 5.6 + c * 0.32 + 0.1 * r, g(xc - 5, 47) + 0.02 + 0.12 * r, 49.6 + rng.uniform(-0.3, 0.3)), 0.29, 0.09, UP, tints(rng, (0.96, 0.84, 0.64), 0.07), 0.01, rng, back=True)
    P.put(slip, 0, 0, y=0, name='cale')
    P.put(capstan(np.random.default_rng(3)), xc, 35.0, 20)
    r = Bag()
    rope(r, (xc, g(xc, 35) + 0.5, 35.5), (xc, g(xc, 42) + 0.65, 42.6), 0.12, 0.03)
    P.put(r, 0, 0, y=0, name='cale')
    # La taverne : un navire debout, calé sur le sable, une voile en guise de toit.
    tavern(P, np.random.default_rng(17), *TAVERN)
    # Ponton, navire long, barques.
    P.put(pier(P.ground, [(-20, 63 if P.game else 55), (-20, 92)], 2.6, 1.25, np.random.default_rng(4)), 0, 0, y=0, name='ponton')
    P.put(longship(np.random.default_rng(5), stripe=(0.74, 0.33, 0.27), deck=0.34 if P.game else None), -15.6, 83, -3, y=0.0, name='navire')
    P.put(boat(np.random.default_rng(6), 5.4), -23.6, 82, 176, y=-0.18, name='barque_1')
    P.put(boat(np.random.default_rng(7), 4.6, 0.75, 0.55, 'bleu', (0.80, 0.88, 0.88)), -23.4, 74.5, 184, y=-0.16, name='barque_2')
    r = Bag()
    for a, b_, s in (((-18.7, 1.7, 77), (-17.2, 1.1, 76.5), 0.25), ((-18.7, 1.7, 90.5), (-16.6, 1.5, 91), 0.25), ((-21.3, 1.7, 85), (-23.3, 0.35, 84.6), 0.2)):
        rope(r, a, b_, s, 0.022)
    P.put(r, 0, 0, y=0, name='ponton')
    for z in (57, 66, 78, 91):
        lamp_post(P, -21.35, z, 0, rng, y=1.0, light=z in (66, 91), name='ponton')
    boardwalk(P, ([(-20, 63.2)] if P.game else []) + [(-20, 55.5), (-19.5, 47), (-15, 38), (-9, 29), (-4, 23)], 2.0, rng)
    for x, z, yaw in ((-21.6, 46.6, 20), (-14.8, 33.6, -40), (7.4, 33.5, 200), (15.0, 32.0, 160)):
        lamp_post(P, x, z, yaw, rng, light=x < 0)
    P.put(boat(np.random.default_rng(12), 5.6), 11.5, 62, 14, pitch=5, roll=9, name='barque_3', sink=0.06)
    P.put(boat(np.random.default_rng(13), 5.0, 0.8, 0.6, 'rouge', (0.92, 0.88, 0.84)), 15.6, 63.5, -8, pitch=4, roll=-8, name='barque_4', sink=0.05)
    P.put(boat(np.random.default_rng(14), 5.0, 0.8, 0.6, oars=False), -10.5, 52.5, 62, y=g(-10.5, 52.5) + 0.78, roll=180, name='barque_5')
    # Cabanes debout, séchoirs, filets, mâts, voile et lanternes.
    for x, z, yaw, c, t in ((-28.5, 37.5, 78, 'rouge', (0.90, 0.86, 0.82)), (-27.4, 41.2, 86, 'blanc', (0.84, 0.86, 0.84)), (-26.8, 44.9, 92, 'bleu', (0.82, 0.90, 0.90)), (9.6, 5.2, -6, 'ocre', (0.88, 0.86, 0.80)), (-6.8, 5.0, 8, 'bleu', (0.82, 0.90, 0.90))):
        P.put(sentry(np.random.default_rng(int(abs(x * 10))), c, t), x, z, yaw, name='cabanes', scale=1.12)
    for k, (x, z, yaw, L) in enumerate(((-9.5, 41.0, -16, 7.5), (12.5, 41.0, 12, 6.5), (38.5, 38, 24, 7.5))):
        P.put(rack(np.random.default_rng(20 + k), L), x, z, yaw, name='sechoir_%d' % (k + 1))
    P.put(pole_net(np.random.default_rng(30), 4.0, 2.1, 7, 2), -32, 51, 28, name='filet_1')
    P.put(pole_net(np.random.default_rng(31), 3.8, 1.9, 6, 2), -29, 59, 12, name='filet_2')
    tops = {}
    for k, (x, z, high, yard, nest, steps, flag) in enumerate(((-7.4, 25.6, 10.4, (8.4, 2.4), False, 0, RED), (10.6, 25.6, 13.0, (10.0, 2.8), True, 21, (0.80, 0.64, 0.36)), (-7.0, 11.6, 9.2, None, False, 0, (0.36, 0.48, 0.52)),
                                                               (10.4, 11.4, 9.4, None, False, 0, RED), (-16.5, 41, 9.5, (7.4, 2.1), False, 0, (0.36, 0.48, 0.52)), (19.0, 33.4, 9.5, (7.4, 2.1), False, 0, RED))):
        m, top = mast(np.random.default_rng(40 + k), high, yard=yard, nest=nest, flag=np.asarray(flag) * 1.12, steps=steps, tint=(0.88, 0.79, 0.67))
        y = P.put(m, x, z, name='mat_%d' % k)
        tops[k] = np.array((x, y, z)) + top
    at = lambda k, share: np.array((tops[k][0], g(tops[k][0], tops[k][2]) + share, tops[k][2]))
    awning(P, (at(2, 5.9), at(3, 6.1), at(1, 4.4), at(0, 4.0)), 0.9, (CREAM, np.array(RED) * 1.25), 7)
    for a, b_, n in ((0, 1, 6), (0, 4, 4), (1, 5, 3), (2, 3, 5)):
        string(P, at(a, 5.6 if a != 2 else 7.4), at(b_, 5.6 if a != 2 else 7.4), rng, n, 1.0, 'guirlande_%d%d' % (a, b_), 1.3)
    string(P, at(4, 5.4), np.array((-20.6, 3.4, 57)), rng, 4, 0.9, 'guirlande_45', 1.2)
    market(P, rng, g)
    # Rochers, herbe et sapins.
    rocks = Bag()
    for k in range(34):
        x = rng.uniform(-60, 48)
        z = 58 + rng.uniform(-4, 14) + (0 if P.game else max(0, x - 12) * 0.62)
        s = rng.uniform(0.5, 1.9)
        if abs(x - 2) < 6 or -30 < x < -11 or (9 < x < 34 and z < 68):
            continue
        boulder(rocks, (x, g(x, z) + s * 0.10, z), (s * 1.3, s * 0.85, s * 1.1), int(rng.integers(9999)), 2 if s > 1 else 1, tint=tints(rng, (0.80, 0.82, 0.84), 0.06, 0.01), top=(0.56, 0.62, 0.47) if z < 66 else None)
        cover(P, x, z, s)
        green.append((x, z, s * 1.6))
    P.put(rocks, 0, 0, y=0, name='rochers')
    green += [(-9.6, 41, 4), (12.5, 41, 4), (-29, 41, 3), (38, 38, 4), (-11, 14, 3), (13.5, 16, 2.5), (-15, 26, 3), (17, 26, 3), (-9, 1, 3), (12, 0, 3), (-31, 50, 4), (33, 47, 5), (8, 47, 3), (-6, 49, 3)]
    grass(P, rng, 240, green)
    for x, z, s in ((-43, 12, 1.15), (-38, -2, 1.3), (-29, -6, 1.05), (-21, -12, 1.25), (-12, -25, 1.2), (3, -35, 1.4), (15, -26, 1.15), (25, -12, 1.3), (35, -5, 1.1), (46, 1, 1.3), (54, 24, 1.05), (-46, 26, 1.0), (58, 5, 1.2), (-22, -28, 1.0), (31, -24, 1.25), (-33, -18, 1.2), (-37, 33, 0.95), (45, 33, 1.0)):
        P.tree('pine', x, z, s, rng.uniform(0, 360))
    if P.game:
        solids(P, g)
        return P
    people(P)
    P.view('haut', (33, 25, 73), (-3.5, 0, 22), 45, hour=15.5, cloud=0.2)
    P.view('mer', (6.5, 2.8, 109), (-4.5, 4.6, 40), 40, hour=16.2, cloud=0.25)
    P.view('rue', (-7.2, 1.75, 30.2), (3.6, 3.9, 0), 56, sol=True, hour=17.4)
    P.view('maison', (-10.4, 1.9, 19.4), (-22.0, 3.0, 13.2), 52, sol=True, hour=17.9)
    P.view('taverne', (31, 1.9, 62.5), (24.0, 2.5, 44), 47, sol=True, hour=17.4)
    P.view('chantier', (8.8, 1.9, 58.0), (0.4, 2.6, 46.5), 60, sol=True, hour=16.6, cloud=0.25)
    P.view('nuit', (-18.6, 3.4, 71), (1.0, 4.8, 15), 50, hour=22.5, night=1.0)
    P.view('nuit2', (-6.4, 1.8, 29.6), (4.6, 3.6, 0), 60, sol=True, hour=22.5, night=1.0)
    return P


def forecourt(P, HALL, rng, g):
    """Version de jeu du parvis : les degrés suivent la pente du talus, un muret bas borde la terrasse."""
    b = Bag()
    x0, y1 = HALL[0], FLAT + RISE
    flags(b, P.ground, (x0, HALL[1] + 2.9), 6.0, 4.9, 0, 0.90, rng, drop=0.04, edge=0.5)
    for s0, s1 in ((-8.6, x0 - 2.2), (x0 + 2.2, 8.6)):
        at = flat_at((s0, y1 - 0.55, -0.10), (0, 0, 1))
        rubble(b, at, s1 - s0, 1.0, (0.62, 0.34), rng, tint=stones_tint(rng), top=lambda s: 0.98 + 0.06 * np.sin(s * 2.1), back=True)
        for s in np.arange(0.35, s1 - s0 - 0.2, 0.72):
            block(b, 'roc', at(s, 1.04, -0.16), (0.70, 0.17, 0.62), tints(rng, (0.84, 0.85, 0.86), 0.07, 0.008), turn(rng.uniform(-5, 5)), 0.045, 0.03, rng)
    for k in range(6):                                                               # degrés
        for s in np.arange(-1.65, 1.7, 1.1):
            block(b, 'roc', (x0 + s, y1 - 0.24 - 0.25 * k, 0.33 + 0.667 * k), (1.08, 0.36, 0.72), tints(rng, (0.86, 0.87, 0.88), 0.06, 0.008), None, 0.04, 0.02, rng)
    for s in (-1, 1):
        block(b, 'roc', (x0 + s * 2.5, y1 + 0.30, -0.25), (0.75, 1.05, 0.75), 0.86, None, 0.06, 0.03, rng)
        b.merge(brazier(rng), (x0 + s * 2.5, y1 + 0.82, -0.25), scale=0.9)
        m, _ = mast(rng, 7.4, 0.10, flag=np.array((0.76, 0.26, 0.21) if s < 0 else (0.44, 0.56, 0.60)), tint=(0.86, 0.77, 0.65), stones=False)
        banner(m, (0.0, 6.6, 0.10), 1.15, 3.4, (np.array(RED) * 1.2, np.array(CREAM)) if s < 0 else ((0.40, 0.52, 0.57), np.array(CREAM)), rng)
        b.merge(m, (x0 + s * MASTS, y1, -1.1))
    for k in range(22):                                                              # le talus : des pierres dans l'herbe
        x, z = rng.uniform(-10.5, 10.5), rng.uniform(0.8, 3.6)
        if abs(x - x0) > 2.7:
            s = rng.uniform(0.45, 1.05)
            boulder(b, (x, g(x, z) + s * 0.06, z), (s * 1.2, s * 0.75, s), int(rng.integers(9999)), 1, tint=stones_tint(rng), top=(0.56, 0.62, 0.47))
    flags(b, P.ground, (x0, 8.4), 4.6, 8.0, 0, 0.80, rng, drop=0.05, edge=0.8)
    return b


def stern(P, x, z, yaw, half, deep, flanks, end):
    """L'arrière effilé d'une coque, au-delà des pièces : ses flancs et sa poupe, en parts de sa demi-taille."""
    boxes = [(s * a * half, -z1 * deep, s * b * half, -z0 * deep, 2.4) for s in (-1, 1) for a, b, z0, z1 in flanks]
    if end < 1.84:
        boxes.append((-0.72 * half, -1.84 * deep, 0.72 * half, -end * deep - 0.02, 2.4))
    boxes.append((-0.42 * half, -2.0 * deep - 0.9, 0.42 * half, -1.84 * deep - 0.02, 2.4))
    P.banks(x, z, yaw, boxes)


def cover(P, x, z, s):
    """Un rocher de la grève où l'on se cache arrête aussi les flèches ; les petits s'enjambent, ceux de l'eau sont au large."""
    if P.game and s > 0.95 and P.ground(x, z) > 0.15:
        P.solid(x, z, (s * 1.05, s * 0.50, s * 0.88))


def solids(P, g):
    """Ce qui arrête les gens et les flèches, en boîtes (la taverne et le ponton ont leurs planchers)."""
    for x, z, yaw in ((-2.6, 16.6, 24), (5.9, 16.2, -22), (1.6, 13.4, 0)):
        P.solid(x, z, (3.0, 1.0, 1.0), yaw)
    for x, z, yaw in ((-28.5, 37.5, 78), (-27.4, 41.2, 86), (-26.8, 44.9, 92), (9.6, 5.2, -6), (-6.8, 5.0, 8)):
        P.solid(x, z, (1.9, 3.4, 1.3), yaw)
    P.solid(2.0, 50.0, (3.2, 2.0, 12.6), y=g(2.0, 50.0) + 0.2)                          # le navire en chantier
    for s in (-1, 1):                                                                 # l'étrave et la poupe de la taverne, jusqu'au sol
        e = turn(TAVERN[2]) @ (0, 0, s * 8.1)
        P.solid(TAVERN[0] + e[0], TAVERN[1] + e[2], (0.7, 2.4, 1.3), TAVERN[2])
    P.solid(-4.8, 46.6, (2.0, 0.6, 5.8))
    P.solid(2.0, 35.0, (1.1, 1.5, 1.1), 20)
    for x, z, yaw in ((11.5, 62, 14), (15.6, 63.5, -8), (-10.5, 52.5, 62)):
        P.solid(x, z, (1.5, 0.9, 4.8), yaw)
    for x, z in ((-7.4, 25.6), (10.6, 25.6), (-7.0, 11.6), (10.4, 11.4), (-16.5, 41), (19.0, 33.4), (1.5 - MASTS, -1.1), (1.5 + MASTS, -1.1)):
        P.solid(x, z, (0.5, 7.0, 0.5))
    P.solid(-1.0, -0.25, (0.8, 1.0, 0.8))
    P.solid(4.0, -0.25, (0.8, 1.0, 0.8))
    P.well = (7.6, 29.4)


def banner(b, at, wide, high, colors, rng):
    """Longue bannière pendue à sa traverse, le bas en deux pointes."""
    x, y, z = at
    beam(b, 'bois', (x - wide * 0.62, y, z), (x + wide * 0.62, y, z), 0.06, 0.06, tint=0.8, rng=rng)
    u, v = np.linspace(-0.5, 0.5, 7), np.linspace(0, 1, 9)
    U, V = np.meshgrid(u, v, indexing='ij')
    point = np.where(V > 0.99, 0.55 * (1 - np.abs(np.abs(U) - 0.25) / 0.25), 0)
    p = np.stack([x + U * wide, y - 0.04 - V * high - point, z + 0.05 + 0.09 * np.sin(V * 6 + 1) * V + 0.03 * np.sin(U * 9)], -1)
    sheet(b, 'toile', p, columns=[np.asarray(colors[0] if k in (0, 1, 4, 5) else colors[1]) for k in range(6)])


def logs(b, at, long, rows, rng):
    """Bois fendu, empilé contre le mur."""
    for r in range(rows):
        for k in range(7 - r // 2):
            z = at[2] - long / 2 + (k + 0.5 + 0.25 * (r % 2)) * long / 7.4
            tube(b, 'bois', [(at[0] - 0.24, at[1] + 0.10 + r * 0.165, z), (at[0] + 0.26 + rng.uniform(-0.04, 0.04), at[1] + 0.10 + r * 0.165, z)], rng.uniform(0.075, 0.095), 6, tint=tints(rng, (0.78, 0.66, 0.52), 0.10), rng=rng, facets=True)


def hearth(rng):
    fire = Bag()
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        boulder(fire, (np.sin(a) * 0.55, 0.12, np.cos(a) * 0.55), (0.34, 0.26, 0.3), int(rng.integers(999)), 1, tint=0.7)
    for a in (0.3, 1.4, 2.6):
        tube(fire, 'bois', [(np.sin(a) * 0.5, 0.12, np.cos(a) * 0.5), (-np.sin(a) * 0.4, 0.30, -np.cos(a) * 0.4)], 0.06, 6, tint=0.4)
    fire.flames.append([0, 0.18, 0, 1.1])
    fire.lights.append([0, 1.1, 0.4, 'ff9a45', 8.0, 2.6, 1.6])
    return fire


def brazier(rng):
    f = Bag()
    lathe(f, 'fer', [(0.10, 0.75), (0.34, 0.85), (0.44, 1.14), (0.40, 1.14), (0.28, 0.90), (0, 0.86)], 10, tint=0.5)
    for a in (0, 2.1, 4.2):
        tube(f, 'fer', [(np.sin(a) * 0.40, 0, np.cos(a) * 0.40), (np.sin(a) * 0.10, 0.55, np.cos(a) * 0.10), (np.sin(a) * 0.32, 0.97, np.cos(a) * 0.32)], 0.028, 5, tint=0.45)
    for a in np.linspace(0, 5, 6):
        tube(f, 'bois', [(np.sin(a) * 0.24, 0.94, np.cos(a) * 0.24), (-np.sin(a) * 0.12, 1.24, -np.cos(a) * 0.12)], 0.045, 5, tint=0.3)
    f.flames.append([0, 1.02, 0, 1.4])
    f.lights.append([0, 1.7, 0.3, 'ff8c3a', 11.0, 2.6, 0.0])
    f.halos.append([0, 1.4, 0, 'ff8c3a', 2.0])
    f.pools.append([0, 1.2, 0, 'ff9440', 4.6, 0.34])
    return f


def tavern(P, rng, x, z, yaw):
    """Vieux navire échoué debout : passerelle, voile tendue sur le pont, lanternes et tonneaux."""
    b = Bag()
    ship = longship(rng, 18.0, 2.5, 2.1, (0.36, 0.48, 0.52), (((0.24, 0.36, 0.42)), (0.88, 0.84, 0.74)), sail_up=None, mast=8.2, tint=(0.60, 0.50, 0.40))
    b.merge(ship)
    top = 1.95
    a, c = np.array((0, top + 3.2, 6.2)), np.array((0, top + 3.0, -6.0))
    for s in (-1, 1):                                                                 # la voile fait un toit à deux pans
        u, v = np.linspace(0, 1, 15), np.linspace(0, 1, 6)
        U, V = np.meshgrid(u, v, indexing='ij')
        ridge = a + (c - a) * U[..., None] - UP * (0.35 * np.sin(np.pi * U))[..., None]
        eave = np.stack([s * (2.55 + 0.25 * np.sin(np.pi * U)), top + 0.95 + 0.06 * np.sin(U * 28), a[2] + (c[2] - a[2]) * U], -1)
        p = ridge * (1 - V)[..., None] + eave * V[..., None] - UP * (0.28 * np.sin(np.pi * V))[..., None]
        p = p if s < 0 else p
        sheet(b, 'toile', p, columns=[np.array((0.93, 0.90, 0.82)) if (k // 2) % 2 else np.array((0.44, 0.56, 0.60)) for k in range(14)])
        for k in (0, 7, 14):
            tube(b, 'bois', [(eave[k, 0, 0] * 0.96, 0.9, eave[k, 0, 2]), eave[k, 0] + (0, 0.02, 0)], 0.05, 6, tint=0.75, rng=rng)
        cord(b, eave[:, 0], 0.02, 4)
        for k in (2, 5, 9, 12):
            lantern(b, eave[k, 0] - (0, 0.02, 0), 1.0, pool=2.6, force=1.0, light=k in (5,) and s > 0, reach=9)
    cord(b, a + (c - a) * np.linspace(-0.06, 1.06, 9)[:, None] - UP * (0.35 * np.sin(np.pi * np.clip(np.linspace(-0.06, 1.06, 9), 0, 1)))[:, None], 0.03, 5)
    for z0 in np.linspace(-6.0, 6.0, 5):                                                 # béquilles
        for s in (-1, 1):
            tube(b, 'bois', [(s * 1.7, 0.55, z0), (s * 3.1, -0.9, z0 + rng.uniform(-0.3, 0.3))], (0.10, 0.12), 7, tint=(0.70, 0.64, 0.55), rng=rng)
    n = 15                                                                             # passerelle à tasseaux
    p, q = np.array((6.6, -0.62, 1.2)), np.array((2.35, 1.42, 1.2))
    if P.game:
        q = np.array((2.30, DECK + 0.02, 1.2))
        tavern_deck(b, rng)
    for k in range(n):
        c0 = p + (q - p) * (k + 0.5) / n
        plank(b, 'bois', c0 + (0, 0, -0.72), c0 + (0, 0, 0.72), np.linalg.norm(q - p) / n - 0.02, 0.05, np.cross(UP, (0, 0, 1)) * 0 + np.array((0.43, 0.90, 0)), tints(rng, (0.80, 0.72, 0.62), 0.08), 0.01, rng, back=True)
    for s in (-0.55, 0.55):
        beam(b, 'bois', p + (0, -0.12, s), q + (0, -0.12, s), 0.12, 0.16, tint=0.62, rng=rng)
        tube(b, 'bois', [p + (0, 0.95, s * 1.3), q + (0, 0.95, s * 1.3)], 0.035, 6, tint=0.8, rng=rng)
        for t in (0.03, 0.5, 0.97):
            tube(b, 'bois', [p + (q - p) * t + (0, -0.1, s * 1.3), p + (q - p) * t + (0, 1.0, s * 1.3)], 0.04, 6, tint=0.75, rng=rng)
    y = float(P.ground(x, z))
    P.put(b, x, z, yaw, y=y + 0.62, pitch=0 if P.game else 1.5, roll=0 if P.game else 2.0, name='taverne')
    m = turn(yaw)
    s = Bag()
    for dx, dz, lid in ((4.6, 3.4, True), (5.3, 3.0, False), (4.9, 4.2, True), (4.4, -2.6, True)):
        d = m @ (dx, 0, dz)
        barrel(s, (x + d[0], float(P.ground(x + d[0], z + d[2])), z + d[2]), rng=rng, lid=lid)
    P.put(s, 0, 0, y=0, name='taverne')
    d = m @ (6.6, 0, 1.2)
    P.yard(x + d[0], z + d[2], 2.6)


def tavern_deck(b, rng):
    """Le pont de la taverne, au ras du plat-bord : planches, garde-corps de corde, tables sur des barriques."""
    S = hull_shape(18.0, 2.5, 2.1, (0.25, 1.05), 0.30, 2.6)
    f = np.linspace(0, 0.8, 41)
    zs = np.arange(-6.6, 6.7, 0.29)
    wide = []
    for z in zs:
        e = S(np.full(41, 0.5 - z / 18.0), f)
        h = e[:, 1] - 0.42 * 2.1
        wide.append(float(np.interp(-DECK, -h, e[:, 0])) - 0.05)
    for z, w in zip(zs, wide):
        plank(b, 'bois', (-w, DECK + rng.uniform(-0.008, 0.008), z), (w, DECK + rng.uniform(-0.008, 0.008), z), 0.275, 0.05, UP, tints(rng, (0.84, 0.74, 0.60), 0.09, 0.012), 0.012, rng, back=True)
    for s in (-1, 1):                                                                  # garde-corps
        posts = [z for z in np.linspace(-6.3, 6.3, 11) if s < 0 or abs(z - 1.2) > 0.75]
        if s > 0:
            posts = sorted(posts + [0.40, 2.00])
        line = [np.array((s * (np.interp(z, zs, wide) - 0.04), DECK, z)) for z in posts]
        for e in line:
            tube(b, 'bois', [e - (0, 0.3, 0), e + (0, 0.95, 0)], (0.05, 0.042), 6, tint=(0.80, 0.70, 0.56), rng=rng)
        for e0, e1 in zip(line[:-1], line[1:]):
            if s > 0 and e0[2] < 1.2 < e1[2]:
                continue
            for y in (0.50, 0.88):
                rope(b, e0 + (0, y, 0), e1 + (0, y, 0), 0.05, 0.020)
    for x, z in TABLES:                                                                # tables : une barrique et son plateau
        barrel(b, (x, DECK, z), 0.30, 0.72, rng)
        lathe(b, 'bois', [(0.52, 0.74), (0.55, 0.77), (0.52, 0.80), (0, 0.80)], 14, (x, DECK, z), (0.90, 0.78, 0.60), rng=rng)
        for _ in range(3):
            a, r = rng.uniform(0, 6.3), rng.uniform(0.15, 0.38)
            lathe(b, 'bois', [(0.050, 0), (0.056, 0.13), (0.046, 0.13), (0.044, 0.10), (0, 0.10)], 8, (x + np.sin(a) * r, DECK + 0.80, z + np.cos(a) * r), (1.0, 0.90, 0.74))
    for k, z in enumerate((-5.5, -4.9)):                                                # la réserve, à la poupe
        barrel(b, (0.45 - 0.9 * k, DECK, z), rng=rng, lid=True)
    plank(b, 'bois', (-1.15, DECK + 1.02, -4.1), (0.65, DECK + 1.02, -4.1), 0.52, 0.07, UP, (0.90, 0.78, 0.60), 0.015, rng, back=True)          # comptoir
    for k in range(5):
        plank(b, 'bois', (-1.1, DECK + 0.10 + 0.19 * k, -3.95), (0.6, DECK + 0.10 + 0.19 * k, -3.95), 0.18, 0.05, (0, 0, 1), tints(rng, (0.66, 0.54, 0.42), 0.08), 0.01, rng, back=True)


def market(P, rng, g):
    """Les étals de poisson sous la voile, et ce qui traîne autour."""
    b = Bag()
    for k, (x, z, yaw) in enumerate(((-2.6, 16.6, 24), (5.9, 16.2, -22), (1.6, 13.4, 0))):
        b.merge(stall(rng, ((RED, CREAM), ((0.40, 0.52, 0.57), CREAM), ((0.78, 0.60, 0.32), CREAM))[k]), (x, g(x, z), z), yaw)
    P.put(b, 0, 0, y=0, name='marche')
    for x, z in ((-5.6, 17.2), (-5.9, 16.3), (8.7, 15.2), (-9.0, 23.4), (12.2, 23.8), (5.2, 33.6), (-0.6, 33.2), (-18.4, 25.0), (21.2, 25.2), (-13.6, 12.0), (12.6, 13.0)):
        barrel(b, (x, g(x, z), z), rng=rng, lid=rng.random() < 0.6)
    for x, z, f in ((8.4, 16.6, 'poisson'), (9.2, 16.0, None), (-6.3, 18.4, 'poisson'), (10.5, 37.4, 'poisson'), (15.6, 37.4, None), (-18.0, 53.4, None), (-22.4, 53.6, 'poisson'), (-6.8, 43.6, 'poisson'), (4.0, 13.0, None), (-9.8, 22.6, None)):
        crate(b, (x, g(x, z), z), rng=rng, yaw=rng.uniform(-30, 30), fill=f)
    for x, z in ((-0.6, 18.0), (3.6, 17.6), (0.2, 17.4), (6.8, 18.2), (-3.8, 18.6), (9.4, 24.4), (-8.6, 24.6), (-6.2, 42.0)):
        basket(b, (x, g(x, z), z), rng, rng.uniform(0.26, 0.34), fill='poisson' if rng.random() < 0.8 else None)
    for x, z in ((0.4, 32.2), (-10.5, 38.6), (12.8, 59.8), (-17.6, 51.0)):
        coil(b, (x, g(x, z), z))


def lay_fish(rng):
    from chantier import fish
    b = Bag()
    fish(b, (0, 0, 0), rng.uniform(0.52, 0.66), rng=rng)
    return Bag().merge(b, (0, 0.03, 0), pitch=-90)


def people(P):
    for p in (('merchant', -3.0, 15.2, 24, 0), ('villager', -1.0, 19.4, 205, 1), ('villager', 6.4, 14.8, -22, 2), ('pauper', 4.6, 18.6, 160, 3), ('farmer', 8.2, 21.6, 230, 4), ('villager', 5.6, 47.5, 260, 5),
              ('villager', -2.4, 53, 90, 6), ('militia', -1.6, 3.6, 0, 7), ('militia', 4.7, 3.6, 0, 8), ('villager', 13.4, 38.6, 0, 9), ('pedlar', -10.8, 31.4, 140, 10), ('burgher', -9.4, 32.8, 320, 11), ('villager', -19.6, 64, 180, 12),
              ('musician', 28.6, 52.6, 20, 13), ('villager', 25.6, 54.2, 60, 14), ('villager', -16.6, 18.4, 47, 15)):
        P.person(*p, *(('', 1.27) if p[1] < -18 and p[2] > 58 else ()))


if __name__ == '__main__' and sys.argv[-1] != 'studio':
    P = village(sys.argv[1])
    P.shade()
    P.write(sys.argv[3], sys.argv[2], dict(village=9, radius=118, spare=[]))
