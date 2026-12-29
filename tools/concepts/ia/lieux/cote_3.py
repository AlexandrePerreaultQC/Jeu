"""39.3 « La Grande Baleine » : un village bâti dans le squelette d'une baleine géante échouée, la gueule vers la mer.

    python baleine.py <os>             # une fois : sculpte les os
    python cote_3.py <terrain-39.json> <images> <dossier de sortie> <os>
"""
import sys

import numpy as np

import baleine as W
import tourbe as T
from baleine import IVORY, longbone
from chantier import (UP, Bag, Place, barrel, beam, block, boarding, boulder, coil, cord, crate, door, doorway, fish, flags, flat_at, lantern, lashing, lathe, lengths, mix, net, oar, plank,
                      quad, rope, rubble, sheet, spline, step, sweep, tints, tube, tufts, turn, unit, window)
from cote_1 import CREAM, RED, banner, basket, boardwalk, brazier, cover, grass, logs, stall, stones_tint, wheel
from marine import boat, capstan, longship, pennant, pier, pole_net, rack
from tourbe import AMBER, BONE, DRIFT, JADE, SEA, TAR, TEAL, bone_arch, fluke, glass, hide, house, turf, workshop

SEA_BLUE = (0.36, 0.56, 0.62)
FLAT = 3.6                                                                      # hauteur du plateau
HEAD = np.array((0.0, 6.75, 44.0))                                              # la nuque du crâne
PITCH = -6.0
# Le dos, de la nuque au bout de la queue : (x, y, z), et la taille des vertèbres.
BACK = np.array([(0, 9.6, 42.8), (0, 11.2, 36), (0, 13.1, 26), (0, 13.9, 14.5), (0, 13.3, 4), (0, 11.6, -6), (-0.5, 9.5, -14), (-2.4, 7.3, -22), (-7.0, 5.5, -30), (-14.0, 4.55, -36), (-21.5, 4.1, -38.5), (-28.5, 3.9, -36.5)], float)
SIZES = ((0.0, 0.80), (0.10, 1.10), (0.30, 1.36), (0.52, 1.22), (0.68, 1.0), (0.84, 0.66), (1.0, 0.30))
RIBS = 39.2 - 4.8 * np.arange(11)                                               # z de chaque paire de côtes
BELLY = (4.9, 6.1, 7.1, 7.8, 8.2, 8.3, 8.0, 7.4, 6.6, 5.7, 5.0)                 # demi-largeur du ventre à chacune
WEST_GATE, EAST_GATE = 3, 5                                                     # travées laissées ouvertes


def relief(x, z, h):
    """La grève remblayée sous le crâne : un seuil plat, puis une rampe jusqu'à l'eau."""
    want = np.interp(z, (40, 57, 66, 75, 82), (FLAT, 3.35, 1.9, -0.2, -1.3))
    k = (1 - step(9.0, 16.0, np.abs(x))) * step(36, 41, z) * (1 - step(80, 90, z))
    return np.maximum(h, h + (want - h) * k)


def spine_y(z):
    c = spline(BACK, 200)
    return float(np.interp(-z, -c[:170, 2], c[:170, 1]))


def skull_at(q):
    """Un point du crâne (son propre repère) dans celui du village."""
    return HEAD + turn(0, PITCH) @ np.asarray(q, float)


def skeleton(P, bones, rng):
    """Échine, côtes, queue sur ses cairns, tête, nageoire."""
    c = spline(BACK, 400)
    d = lengths(c)
    v, small = W.vertebra_bag(bones, 0.8, 4), W.vertebra_bag(bones, 0.5, 9)
    b, at, marks = Bag(), 0.7, []
    while at < d[-1] - 0.3:
        t = at / d[-1]
        k = float(np.interp(t, *zip(*SIZES)))
        p = np.array([np.interp(at, d, c[:, i]) for i in range(3)])
        ahead = np.array([np.interp(at - 0.5, d, c[:, i]) for i in range(3)])
        z = unit(ahead - p)
        y = unit(UP - z * z[1] + 0.07 * rng.normal(size=3) * (1 + 2 * (t > 0.7)))
        y = unit(y - z * np.dot(y, z))
        b.merge(v if len(marks) % 2 else small, p, matrix=np.stack([np.cross(y, z), y, z], 1), scale=(k, k * float(np.interp(t, (0, 0.35, 0.8, 1), (0.85, 1.0, 0.8, 0.5))), k))
        marks.append((p, k))
        at += 1.56 * k + 0.13
    P.put(b, 0, 0, y=0, name='echine')
    for side in (-1, 1):
        b = Bag()
        for i, (z, A) in enumerate(zip(RIBS, BELLY)):
            top = spine_y(z)
            g = float(P.ground(side * A, z))
            H = top - g
            pts = [(0.62, top + 0.30, z), (0.50 * A, top + 0.45 - 0.02 * H, z - 0.15), (0.92 * A, g + 0.72 * H, z - 0.45), (1.03 * A, g + 0.38 * H, z - 0.75), (0.97 * A, g - 0.7, z - 0.9)]
            pts = np.array(pts) * (side, 1, 1) + rng.normal(0, 0.05, (5, 3))
            if side > 0 and i == 6:                                                # une côte cassée : son bout sert de banc sur la place
                p = spline(pts, 40)
                W.rib(b, p[21:], (0.10, 0.36, 0.40, 0.36, 0.30), rng=rng, seed=i + 40, n=12)
                W.rib(b, p[:13], (0.34, 0.48, 0.44, 0.30, 0.06), rng=rng, seed=i + 60, n=10)
                continue
            W.rib(b, pts, rng=rng, seed=i + (20 if side > 0 else 0))
        P.put(b, 0, 0, y=0, name='cotes_est' if side > 0 else 'cotes_ouest')
    top, low = W.head(bones, rng, gape=13.0, splay=15.0, roll=10.0)
    P.put(top, HEAD[0], HEAD[2], y=HEAD[1], pitch=PITCH, name='crane')
    P.put(low, HEAD[0], HEAD[2], y=HEAD[1], pitch=PITCH, name='machoire')
    b = Bag()
    for p, k in marks:                                                             # cairns sous la queue
        if p[2] < -27.5 and rng.random() < 0.75:
            g = float(P.ground(p[0], p[2]))
            high = p[1] - 0.75 * k - g
            for j in range(max(1, int(high / 0.34))):
                w = 1.25 * k + 0.35 - 0.10 * j
                for a in np.linspace(0, 2 * np.pi, 5, endpoint=False) + rng.uniform(0, 2):
                    boulder(b, (p[0] + np.sin(a) * w * 0.42, g + 0.12 + 0.32 * j, p[2] + np.cos(a) * w * 0.42), (0.62, 0.42, 0.55), int(rng.integers(9999)), 1, tint=stones_tint(rng), top=(0.56, 0.62, 0.44) if j == 0 else None)
    P.put(b, 0, 0, y=0, name='cairns')
    P.put(W.flipper(bones, rng, P.ground, (-9.6, 45.5), (-0.95, 0.42), 1.15), 0, 0, y=0, name='nageoire')
    return marks


def stone_pier(b, at, high, rng, wide=1.25):
    at = np.asarray(at, float)
    n = max(2, round(high / 0.52))
    for k in range(n):
        w = wide * (1.10 - 0.16 * k / n)
        y = at[1] + (k + 0.5) * high / n
        for s in (-0.25, 0.25):
            size = (w * 0.5, high / n * 1.02, w) if k % 2 else (w, high / n * 1.02, w * 0.5)
            off = (s * w, 0, 0) if k % 2 else (0, 0, s * w)
            block(b, 'roc', at * (1, 0, 1) + (off[0], y, off[2]), size, stones_tint(rng), turn(rng.uniform(-5, 5)), 0.06, 0.035, rng)


def mouth(P, rng, g):
    """Sous le palais : la taverne « la Grand-Gueule ». Le feu brûle sous l'évent, la fumée sort par le nez de la bête."""
    b = Bag()
    for s in (-1, 1):
        stone_pier(b, (s * 3.7, FLAT - 0.25, 44.9), 2.95, rng, 1.5)
        for z, x in ((55.4, 3.05), (61.0, 2.25)):                                    # étais de bois sous la mâchoire du haut
            top = skull_at((s * x, -0.10, z - HEAD[2]))
            foot = np.array((s * (x + 0.10), g(s * x, z) - 0.3, z + 0.3))
            tube(b, 'bois', [foot, (foot + top) / 2 + (s * 0.05, 0, 0), top], (0.24, 0.22, 0.19), 9, tint=(0.70, 0.60, 0.48), rng=rng)
            for q in (0.30, 0.62, 0.93):
                lashing(b, foot + (top - foot) * q, top - foot, 0.215, width=0.24)
            block(b, 'roc', foot + (0, 0.38, 0), (0.95, 0.42, 0.95), stones_tint(rng), turn(rng.uniform(-9, 9)), 0.07, 0.04, rng)
    y = FLAT + (0.03 if P.game else 0.12)
    for k in range(38):                                                              # plancher
        z = 45.6 + k * 0.29
        w = 3.15 + 0.10 * np.sin(k * 2.7)
        plank(b, 'bois', (-w, y + rng.uniform(-0.01, 0.01), z), (w, y + rng.uniform(-0.01, 0.01), z), 0.27, 0.06, UP, tints(rng, (0.80, 0.71, 0.60), 0.08, 0.012), 0.012, rng)
    fx, fz = 0.25, 52.3
    for a in np.linspace(0, 2 * np.pi, 11, endpoint=False):
        boulder(b, (fx + np.sin(a) * 0.95, y + 0.17, fz + np.cos(a) * 0.95), (0.58, 0.46, 0.5), int(rng.integers(999)), 1, tint=0.62)
    for a in (0.3, 1.2, 2.2, 2.9):
        tube(b, 'bois', [(fx + np.sin(a) * 0.7, y + 0.16, fz + np.cos(a) * 0.7), (fx - np.sin(a) * 0.55, y + 0.42, fz - np.cos(a) * 0.55)], 0.085, 6, tint=0.35)
    b.flames.append([fx, y + 0.22, fz, 2.2])
    b.lights.append([fx, y + 1.5, fz, 'ff8f3c', 15.0, 4.2, 1.1])
    b.pools.append([fx, y + 0.8, fz, 'ff9440', 5.2, 0.40])
    b.halos.append([fx, y + 0.8, fz, 'ff8c3a', 3.0])
    b.smokes.append([*skull_at((0.25, 2.3, 8.3)), 1.9, 17.0])
    for s in (-1, 1):                                                                 # broche : deux côtes fourchues et une perche
        longbone(b, (fx + s * 1.35, y, fz), (fx + s * 1.15, y + 1.55, fz), 0.075, rng, 7, 1.4)
    tube(b, 'fer', [(fx - 1.5, y + 1.52, fz), (fx + 1.5, y + 1.52, fz)], 0.03, 6, tint=0.6)
    for x in (-0.6, -0.2, 0.2, 0.6):
        fish(b, (fx + x, y + 1.52, fz), 0.62, yaw=rng.uniform(60, 120), rng=rng, tint=(0.96, 0.74, 0.52))
    for x, z in ((-2.0, 48.6), (2.05, 48.9), (-2.1, 55.0), (2.2, 55.6), (0.1, 57.6)):          # tables : une rondelle de vertèbre, tabourets d'os
        lathe(b, 'os', [(0.30, y), (0.22, y + 0.12), (0.18, y + 0.42), (0.27, y + 0.64)], 9, (x, 0, z), IVORY * 0.88, rng=rng)
        lathe(b, 'os', [(0.60, y + 0.64), (0.66, y + 0.68), (0.66, y + 0.75), (0.60, y + 0.79), (0, y + 0.78)], 14, (x, 0, z), IVORY, rng=rng)
        for a in rng.uniform(0, 0.8) + np.arange(4) * np.pi / 2:
            px, pz = x + np.sin(a) * 1.02, z + np.cos(a) * 1.02
            lathe(b, 'os', [(0.20, y), (0.15, y + 0.08), (0.14, y + 0.34), (0.21, y + 0.42), (0.20, y + 0.46), (0, y + 0.47)], 8, (px, 0, pz), tints(rng, IVORY * 0.92, 0.05, 0.01), rng=rng)
        for _ in range(3):
            a, r = rng.uniform(0, 6.3), rng.uniform(0.2, 0.45)
            lathe(b, 'bois', [(0.050, 0), (0.056, 0.13), (0.046, 0.13), (0.044, 0.10), (0, 0.10)], 8, (x + np.sin(a) * r, y + 0.79, z + np.cos(a) * r), (1.0, 0.90, 0.74))
        glass(b, skull_at((x * 0.9, 0.35, z - HEAD[2])), 0.15, AMBER, rng.uniform(1.0, 1.6), pool=1.8, force=0.9)
    # Le comptoir et ses barriques, contre la branche ouest.
    for k in range(6):
        plank(b, 'bois', (-3.0, y + 0.10 + 0.17 * k, 50.0), (-3.0, y + 0.10 + 0.17 * k, 53.6), 0.16, 0.05, (1, 0, 0), tints(rng, (0.66, 0.54, 0.42), 0.08), 0.01, rng, back=True)
    plank(b, 'bois', (-3.12, y + 1.12, 49.8), (-3.12, y + 1.12, 53.8), 0.55, 0.07, UP, (0.88, 0.76, 0.60), 0.015, rng, back=True)
    for k, z in enumerate((50.4, 51.4, 52.4, 53.4)):
        barrel(b, (-4.05, y + 0.42, z), 0.36, 0.95, rng, rot=turn(0, 0, 90) @ turn(rng.uniform(0, 360)))
    for z in (49.9, 53.9):
        barrel(b, (-3.7, y - 0.1, z), rng=rng)
    P.put(b, 0, 0, y=0, name='gueule')
    P.floors.append([-3.2, 3.2, 45.5, 56.6, y + 0.02])
    e = Bag()                                                                          # les yeux
    for s in (-1, 1):
        glass(e, skull_at((s * 4.35, 3.50, 6.55)), 0.66, TEAL, 0.0, True, 0, 2.6, 15.0, halo=3.6)
    P.put(e, 0, 0, y=0, name='yeux')


def bay(i, side):
    """Milieu, cap et largeur de la travée i (entre les côtes i et i+1)."""
    a, c = (np.array((side * BELLY[k] * 0.99, 0, RIBS[k] - 0.85)) for k in (i, i + 1))
    mid, d = (a + c) / 2, a - c
    n = unit(np.cross(d, UP)) * 1.0
    n = n if n[0] * side < 0 else -n                                                    # vers la rue
    return mid - n * 0.42, float(np.degrees(np.arctan2(n[0], n[2]))), float(np.linalg.norm(d))


def houses(P, rng):
    white, blue, moss, drift = ('blanc', (0.96, 0.96, 0.90)), ('bleu', (0.95, 1.0, 1.0)), ('bois', (1.0, 0.90, 0.76)), DRIFT
    red, teal, ochre = ('rouge', (1.0, 0.94, 0.90)), ('bleu', (0.80, 1.0, 0.98)), ('ocre', (1.0, 0.98, 0.94))
    rows = {
        -1: [dict(D=6.0, leaf=teal, light=True), 'os', dict(D=8.4, face=blue, leaf=red, door_at=0.55, tone=JADE), None, dict(D=8.0, face=drift, leaf=ochre, half=1.80, light=True, tone=SEA), dict(D=9.0, face=moss, leaf=teal, door_at=0.55, open_=62),
             'verre', dict(D=8.0, face=drift, leaf=red, top='croisee', tone=JADE), dict(D=8.6, face=white, leaf=teal, door_at=0.55, light=True), dict(D=6.5, leaf=ochre, tone=SEA)],
        1: [dict(D=6.2, face=drift, leaf=red, door_at=0.55, tone=SEA), 'poisson', dict(D=8.0, leaf=ochre, light=True, tone=JADE), dict(D=9.2, face=white, leaf=red, door_at=0.55, half=1.82, open_=58), dict(D=8.2, leaf=teal, top='croisee'), None,
            dict(D=8.0, face=blue, leaf=ochre, light=True), dict(D=9.0, face=drift, leaf=teal, door_at=0.55, tone=JADE), dict(D=8.0, face=moss, leaf=red, tone=SEA, light=True), dict(D=6.5, leaf=teal, door_at=0.55)]}
    for side, row in rows.items():
        for i, how in enumerate(row):
            if how is None:
                continue
            p, yaw, wide = bay(i, side)
            gate = WEST_GATE if side < 0 else EAST_GATE
            free = [i in (0, gate + 1), i in (9, gate - 1)]                                   # flancs à nu (vers la mer, vers la terre)
            ends = tuple(free[::-1] if side > 0 else free)                                     # gauche, droite vu de la rue
            ends = ends if side < 0 else ends
            r = np.random.default_rng(900 + i + (50 if side > 0 else 0))
            out = wide / 2                                                                         # les talus de tourbe : flancs, fond et butte
            if isinstance(how, str):
                bag = workshop(r, how, W=wide, ends=ends)
                if P.game:
                    P.banks(p[0], p[2], yaw, [(-out, -3.1, -1.85, 0.1, 2.2), (1.85, -3.1, out, 0.1, 2.2), (-out, -8.4, out, -3.05, 2.2),
                                              (-1.3, -8.0, 1.3, -3.05, 3.1), (-0.5, -7.6, 0.5, -3.05, 4.0), (-1.3, -1.2, 1.3, -0.4, 0.9)])
            elif P.game:
                bag = house(r, W=wide, wall=1.80, rise=1.45, ends=ends, **{**how, 'half': 1.72, 'open_': 95, 'door_wide': 1.20, 'door_high': 2.05, 'inside': True})
                c = p + turn(yaw) @ (0, 0, -how['D'] / 2)
                P.home('turf_house_%s' % ('west' if how.get('door_at', -0.55) < 0 else 'east'), c[0], c[2], yaw, (3.84, 2.15, how['D'] - 0.1), plain=(i + (side > 0)) % 2 == 1)
                rear = -how['D'] - 1.9
                P.banks(p[0], p[2], yaw, [(-out, rear, -1.94, 0.1, 1.9), (1.94, rear, out, 0.1, 1.9), (-1.92, rear, 1.92, -how['D'], 2.2)])
            else:
                bag = house(r, W=wide, wall=1.75 + 0.05 * (i % 3), rise=1.40 + 0.06 * ((i * 2) % 3), ends=ends, **how)
            P.put(bag, p[0], p[2], yaw, name='maison_%s%d' % ('e' if side > 0 else 'o', i))


def great_hall(P, rng):
    """La Maison de l'Échine : le dos de la baleine sort du toit d'herbe comme une crête."""
    z0, D, half, Wd, wall = -12.4, 14.0, 3.9, 10.2, 2.35
    ridge = lambda z: max(wall + 0.45, spine_y(z0 + z) - FLAT - 0.70)
    b = Bag()
    R = ridge(0)
    rise = (R - wall) / half
    at = flat_at((-half, 0, 0), (0, 0, 1))
    top = T.under_roof(half, wall, R)
    holes = [(half - 0.85, half + 0.85, -1, 2.35), (0.75, 1.75, 0.95, 1.85), (2 * half - 1.75, 2 * half - 0.75, 0.95, 1.85)]
    boarding(b, at, (0, 0, 1), top, 2 * half, holes, 'goudron', TAR[1], 0.24, 0.05, 0.0, rng=rng, battens=True)
    for s0, s1, right in ((half - 0.85, half - 0.01, False), (half + 0.01, half + 0.85, P.game)):
        door(b, at, (0, 0, 1), s0, s1, 0.10, 2.32, 'bleu', (0.66, 0.92, 0.90), rng, (85 if right else 95) if P.game else 0, frame_mat='blanc', frame_tint=BONE, wide=0.12, right=right, cased=not P.game)
    if P.game:
        doorway(b, at, (0, 0, 1), half - 0.85, half + 0.85, 0.10, 2.32, 'blanc', BONE, 0.12, rng=rng)   # un seul cadre : on passe entre les battants
        T.room(b, rng, at, half, D, wall, ridge, [(0.0, half - 0.85, 0.0), (half - 0.85, half + 0.85, 2.35), (half + 0.85, 2 * half, 0.0)])
        P.home('whale_hall', 0, z0 - D / 2, 0, (8.3, 2.5, D - 0.1))
        P.banks(0, z0, 0, [(-5.1, -D - 2.6, -4.17, 0.3, 2.4), (4.17, -D - 2.6, 5.1, 0.3, 2.4), (-4.15, -D - 2.6, 4.15, -D, 3.0)])
    for h in holes[1:]:
        window(b, at, (0, 0, 1), *h, 'blanc', BONE, (3, 3), rng, shutters='rouge', shutter_tint=(0.94, 0.82, 0.78))
    wheel(b, (0, R - 1.05, 0.05), 0.42, rng, BONE)
    turf(b, rng, half, Wd, D, wall, rise, over=0.7, back=2.6, ridge=ridge, ends=(True, True), nz=15, seed=2.4, tuft=90, front=0.25)
    for s in (-1, 1):
        foot, apex = np.array((s * (half + 0.55), wall - 0.55 * rise + 0.02, 0.66)), np.array((0, R + 0.10, 0.66))
        plank(b, 'blanc', foot, apex + unit(apex - foot) * 0.12, 0.30, 0.06, (0, 0, 1), BONE, 0.015, rng, back=True)
        width = Wd / 2 - half
        x0 = half if s > 0 else -Wd / 2
        rubble(b, flat_at((x0, -0.2, 0.25), (0, 0, 1)), width, wall + 0.3, (0.42, 0.25), rng, tint=stones_tint(rng), top=lambda q, x0=x0: wall + 0.28 - 0.30 * abs(x0 + q) / (Wd / 2), depth=(0.04, 0.14))
        quad(b, 'roc', *np.array([(s * half, -0.2, 0.30), (s * half, wall + 0.3, 0.30), (s * half, wall + 0.3, -0.2), (s * half, -0.2, -0.2)])[::-s], tint=0.55)       # la joue du mur, de la porte aux pierres
        block(b, 'roc', (s * (half + 0.10), 0.35, 1.05), (0.9, 0.9, 0.9), stones_tint(rng), turn(rng.uniform(-6, 6)), 0.07, 0.04, rng)
        lantern(b, (s * 1.35, 2.75, 0.42), 1.25, light=s > 0, force=1.3, reach=10, pool=3.0)
    bone_arch(b, -1.35, 1.35, 0.42, 2.95, 0.15, rng, 0.45)
    fluke(b, (0, R + 0.02, 0.72), 1.25, BONE, rng, thick=0.09)
    for k, (w, d) in enumerate(((3.4, 0.8), (4.4, 1.6))):
        block(b, 'roc', (0, 0.10 - 0.09 * k, 0.55 + d / 2), (w, 0.20, d), 0.80 - 0.05 * k, None, 0.05, 0.02, rng)
    P.put(b, 0, z0, 0, y=FLAT, name='maison_echine')


def lookout(P, rng, bones):
    """La vigie au sommet de l'échine, sa passerelle le long des vertèbres et son échelle."""
    b = Bag()
    z = 20.2
    y = spine_y(z) + 2.75
    for k in range(9):
        plank(b, 'bois', (-1.35, y, z - 1.2 + 0.30 * k), (1.35, y, z - 1.2 + 0.30 * k), 0.28, 0.06, UP, tints(rng, (0.82, 0.72, 0.60), 0.08), 0.012, rng, back=True)
    for s in (-1, 1):
        beam(b, 'bois', (s * 0.75, y - 0.12, z - 1.4), (s * 0.75, y - 0.12, z + 1.4), 0.14, 0.16, tint=0.62, rng=rng)
        for e in (-1, 1):
            tube(b, 'bois', [(s * 1.9, y - 2.35, z + e * 0.5), (s * 1.15, y - 0.12, z + e * 1.1)], 0.07, 6, tint=0.7, rng=rng)
            tube(b, 'bois', [(s * 1.28, y - 0.1, z + e * 1.3), (s * 1.28, y + 1.05, z + e * 1.3)], 0.05, 6, tint=0.75, rng=rng)
        for h in (0.55, 1.0):
            rope(b, (s * 1.28, y + h, z - 1.3), (s * 1.28, y + h, z + 1.3), 0.05, 0.022)
    rope(b, (-1.28, y + 1.0, z - 1.3), (1.28, y + 1.0, z - 1.3), 0.05, 0.022)
    tube(b, 'bois', [(0.9, y, z - 1.1), (0.94, y + 4.3, z - 1.1)], (0.06, 0.035), 7, tint=(0.80, 0.70, 0.58), rng=rng)
    pennant(b, (0.94, y + 4.25, z - 1.1), (1, 0, -0.35), 2.2, 0.55, np.asarray(SEA_BLUE) * 1.25, seed=2)
    glass(b, (-0.95, y + 2.05, z + 1.05), 0.26, TEAL, 0, True, 2.4, 1.3, 9)
    tube(b, 'bois', [(-0.95, y, z + 1.25), (-0.95, y + 2.1, z + 1.25), (-0.95, y + 2.12, z + 1.0)], 0.045, 6, tint=0.72, rng=rng)
    zs = np.arange(z + 1.6, 38.4, 0.31)                                                    # la passerelle court du côté est, vers le crâne
    ys = np.array([spine_y(q) for q in zs]) + 1.05
    for k, (q, h) in enumerate(zip(zs, ys)):
        slope = np.gradient(ys)[k] / 0.31
        plank(b, 'bois', (0.95, h + rng.uniform(-0.012, 0.012), q), (2.0, h + rng.uniform(-0.012, 0.012), q), 0.28, 0.05, (0, 1, -slope), tints(rng, (0.80, 0.71, 0.60), 0.09), 0.01, rng, back=True)
    line = np.stack([0 * zs + 2.02, ys, zs], 1)
    for off, r in (((0, -0.08, 0), 0.05), ((0, 0.95, 0), 0.022), ((0, 0.5, 0), 0.016)):
        cord(b, line[::5] + off, r, 5, 0.9)
    for p in line[::8]:
        tube(b, 'bois', [p + (0, -0.15, 0), p + (0.04, 1.0, 0)], 0.035, 5, tint=0.75, rng=rng)
    a, c = np.array((1.75, ys[0] + 0.02, z + 1.75)), np.array((1.15, y + 0.95, z + 1.30))
    for s in (-0.26, 0.26):
        tube(b, 'bois', [a + (s, 0, 0), c + (s, 0, 0)], 0.035, 5, tint=0.72, rng=rng)
    for k in range(6):
        p = a + (c - a) * (k + 0.5) / 6
        tube(b, 'bois', [p - (0.26, 0, 0), p + (0.26, 0, 0)], 0.022, 5, tint=0.8, rng=rng)
    end = np.array((2.3, ys[-1], zs[-1] - 0.2))                                              # échelle de corde jusqu'à la rue
    foot = np.array((2.9, FLAT + 0.05, zs[-1] - 0.1))
    n = int((end[1] - foot[1]) / 0.36)
    for s in (-0.24, 0.24):
        rope(b, end + (0, 0.1, s), foot + (0, 0, s), 0, 0.018)
    for k in range(n):
        p = foot + (end - foot) * (k + 0.6) / n
        tube(b, 'bois', [p - (0, 0, 0.27), p + (0, 0, 0.27)], 0.022, 5, tint=0.8, rng=rng)
    P.put(b, 0, 0, y=0, name='vigie')


def cauldron(rng):
    """Le foyer commun : trois côtes en trépied, un chaudron, des rondins où s'asseoir."""
    b = Bag()
    for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        boulder(b, (np.sin(a) * 1.0, 0.15, np.cos(a) * 1.0), (0.52, 0.42, 0.46), int(rng.integers(999)), 1, tint=0.66)
    for a in (0.2, 1.3, 2.3, 3.0):
        tube(b, 'bois', [(np.sin(a) * 0.75, 0.14, np.cos(a) * 0.75), (-np.sin(a) * 0.6, 0.40, -np.cos(a) * 0.6)], 0.085, 6, tint=0.35)
    top = np.array((0, 3.35, 0))
    for k in range(3):
        a = k * 2 * np.pi / 3 + 0.5
        d = np.array((np.sin(a), 0, np.cos(a)))
        tube(b, 'os', spline([d * 1.95 + UP * -0.2, d * 1.75 + UP * 1.4, d * 0.75 + UP * 2.8, top - d * 0.28 + UP * 0.35], 12), (0.17, 0.15, 0.12, 0.06), 8, tint=IVORY, rng=rng, flat=0.8)
    lashing(b, top - UP * 0.10, UP, 0.17, width=0.22)
    tube(b, 'fer', [top - UP * 0.2, (0, 1.62, 0)], 0.018, 5, tint=0.55)
    lathe(b, 'fer', [(0.0, 0.72), (0.30, 0.76), (0.50, 0.95), (0.55, 1.20), (0.48, 1.42), (0.53, 1.46), (0.46, 1.46), (0.42, 1.36)], 14, tint=0.42)
    lathe(b, 'poisson', [(0.44, 1.36), (0, 1.37)], 12, tint=(0.80, 0.66, 0.42))
    tube(b, 'fer', [(0.48, 1.40, 0), (0.30, 1.62, 0), (-0.30, 1.62, 0), (-0.48, 1.40, 0)], 0.018, 5, tint=0.5)
    b.flames.append([0, 0.20, 0, 1.9])
    b.lights.append([0, 1.9, 0.5, 'ff8f3c', 14.0, 3.6, 0.6])
    b.halos.append([0, 0.9, 0, 'ff8c3a', 2.6])
    b.pools.append([0, 1.0, 0, 'ff9440', 6.0, 0.40])
    b.smokes.append([0, 1.5, 0, 1.3, 11.0])
    for a in (0.9, 2.6, 4.2, 5.6):
        d = np.array((np.sin(a), 0, np.cos(a)))
        s = np.cross(UP, d)
        tube(b, 'bois', [d * 2.7 - s * 0.9 + UP * 0.22, d * 2.7 + s * 0.9 + UP * 0.22], 0.23, 9, tint=tints(rng, (0.66, 0.55, 0.43), 0.08), rng=rng)
    return b


def street(P, rng, g):
    """La nef : dalles, foyer, étals, flotteurs pendus à l'échine, peaux tendues, filets."""
    b = Bag()
    flags(b, P.ground, (0, 18.0), 3.4, 53.0, 0, 0.72, rng, drop=0.05, edge=0.7)
    flags(b, P.ground, (0, 14.6), 9.0, 9.0, 20, 0.80, rng, drop=0.10, edge=1.4)
    for side, i in ((-1, WEST_GATE), (1, EAST_GATE)):
        p, yaw, _ = bay(i, side)
        flags(b, P.ground, ((p[0] + side * 1.0) * 0.72, p[2]), 2.4, 9.0, yaw, 0.70, rng, drop=0.08, edge=0.5)
    flags(b, P.ground, (0, 61.5), 3.6, 9.5, 0, 0.75, rng, drop=0.12, edge=0.9)
    P.put(b, 0, 0, y=0, name='dalles')
    P.put(cauldron(np.random.default_rng(4)), 0, 14.4, name='foyer')
    b = Bag()                                                                                  # les flotteurs de l'échine
    for k, z in enumerate(np.arange(39.0, -9.5, -1.55)):
        x = (-1) ** k * rng.uniform(0.25, 1.5)
        if abs(z - 14.4) < 1.6 or (1.0 < z < 6.5 and k % 2):
            continue
        r = (0.17, 0.24, 0.14, 0.30, 0.19)[k % 5]
        tone = (TEAL, SEA, TEAL, JADE, TEAL, JADE, SEA)[k % 7]
        high = spine_y(z) - 0.15
        drop = high - g(x, z) - rng.uniform(3.1, 5.4)
        glass(b, (x, high, z), r, tone, max(0.4, drop), k in (3, 9, 21, 27), 3.0, 1.25, 11.0)
    P.put(b, 0, 0, y=0, name='flotteurs')
    b = Bag()                                                                                  # guirlandes de petits flotteurs, de côte en côte
    for i, h in ((1, 0.56), (3, 0.52), (7, 0.55)):
        A = BELLY[i]
        y = FLAT + h * (spine_y(RIBS[i]) - FLAT)
        a, c = np.array((-A * 1.0, y, RIBS[i] - 0.6)), np.array((A * 1.0, y, RIBS[i] - 0.6))
        t = np.linspace(0, 1, 15)
        sag = 1.25
        cord(b, a + (c - a) * t[:, None] - UP * (sag * 4 * t * (1 - t))[:, None], 0.018, 4, 0.9)
        for k in range(9):
            q = (k + 0.5) / 9
            glass(b, a + (c - a) * q - UP * (sag * 4 * q * (1 - q)), (0.10, 0.13)[k % 2], (AMBER, TEAL, JADE, SEA)[(k + i) % 4], 0.04, pool=0, halo=0.62)
    P.put(b, 0, 0, y=0, name='guirlandes')
    b = Bag()
    for side, i in ((-1, WEST_GATE), (1, EAST_GATE)):                                            # peaux tendues au-dessus des passages
        A0, A1 = BELLY[i], BELLY[i + 1]
        za, zc = RIBS[i] - 0.7, RIBS[i + 1] - 0.7
        b.merge(hide([(side * A0 * 1.0, FLAT + 4.9, za), (side * A1 * 1.0, FLAT + 4.9, zc), (side * (A1 + 4.6), FLAT + 3.9, zc), (side * (A0 + 4.6), FLAT + 3.9, za)], rng, sag=0.45))
        for q in (za, zc):
            x = side * ((A0 if q == za else A1) + 4.7)
            longbone(b, (x, FLAT - 0.3, q), (x - side * 0.12, FLAT + 4.0, q), 0.12, rng, 8, 1.35)
        glass(b, (side * (A0 + 2.4), FLAT + 4.0, (za + zc) / 2), 0.22, TEAL if side < 0 else JADE, 0.45, True, 3.0, 1.2, 9.0)
    b.merge(net(Bag(), ((8.25, FLAT + 6.4, RIBS[3] - 0.5), (8.4, FLAT + 6.2, RIBS[4] - 0.5), (8.5, FLAT + 4.3, RIBS[4] - 0.7), (8.3, FLAT + 4.4, RIBS[3] - 0.7)), 0.35, floats=6, rng=rng))
    P.put(b, 0, 0, y=0, name='peaux')
    b = Bag()                                                                                  # étals, tonneaux, paniers, bois
    for x, z, yaw, colors in ((-4.0, 22.2, 62, (SEA_BLUE, CREAM)), (4.4, 26.6, -78, ((0.86, 0.84, 0.76), SEA_BLUE))):
        b.merge(stall(rng, colors), (x, g(x, z), z), yaw)
    for x, z in ((-5.6, 30.6), (-6.3, 17.4), (6.9, 18.6), (6.3, 30.4), (-6.2, 6.4), (5.6, 1.6), (-4.4, -3.8), (4.6, -3.4), (3.8, 35.8), (-4.4, 35.4), (-6.7, 10.6), (3.3, -10.6), (-3.4, -10.4)):
        barrel(b, (x, g(x, z), z), rng=rng, lid=rng.random() < 0.6)
    for x, z, f in ((-6.4, 9.4, None), (6.4, 17.4, 'poisson'), (-5.4, 24.6, 'poisson'), (5.4, 24.2, 'poisson'), (6.0, 6.2, None), (-3.9, 36.4, None)):
        crate(b, (x, g(x, z), z), rng=rng, yaw=rng.uniform(-30, 30), fill=f)
    for x, z in ((-3.2, 23.8), (-5.2, 21.0), (3.4, 25.2), (5.6, 28.0), (2.6, 16.8), (-2.4, 12.2), (-5.9, 31.4)):
        basket(b, (x, g(x, z), z), rng, rng.uniform(0.26, 0.34), fill='poisson' if rng.random() < 0.8 else None)
    for x, z in ((-2.9, 33.0), (4.9, 9.4), (3.0, 41.2)):
        coil(b, (x, g(x, z), z))
    a = np.array((3.4, g(3.4, 9.6) + 0.32, 9.6))                                                 # le bout de la côte cassée, en banc
    W.rib(b, [a + (-1.6, 0.0, -1.0), a + (-0.6, 0.10, -0.5), a + (0.5, 0.10, 0.2), a + (1.5, -0.02, 1.2)], (0.12, 0.36, 0.38, 0.36, 0.14), rng=rng, seed=77, n=12)
    for q in (-0.9, 0.9):
        boulder(b, a + (q, -0.28, q * 0.72), (0.6, 0.36, 0.5), int(rng.integers(999)), 1, tint=0.75)
    P.put(b, 0, 0, y=0, name='marche')
    b = Bag()                                                                                  # bannières à la queue de baleine, pendues aux côtes
    for side, i, colors in ((-1, 2, (SEA_BLUE, CREAM)), (1, 2, (RED, CREAM)), (-1, 5, (RED, CREAM)), (1, 7, (SEA_BLUE, CREAM)), (-1, 8, (SEA_BLUE, CREAM)), (1, 9, (RED, CREAM))):
        A, top = BELLY[i], spine_y(RIBS[i]) - FLAT
        flag = Bag()
        banner(flag, (0, 0, 0), 0.92, 2.5, (colors[0], np.asarray(colors[0]) * 1.12), rng)
        fluke(flag, (0, -1.72, 0.13), 0.50, colors[1], rng, 'toile', 0.012)
        lathe_at = (side * (A * 1.0 - 0.75), FLAT + 0.62 * top, RIBS[i] - 0.05)
        beam(b, 'bois', (side * (A + 0.05), lathe_at[1] + 0.03, RIBS[i] - 0.05), (side * (A - 1.35), lathe_at[1] + 0.03, RIBS[i] - 0.05), 0.07, 0.07, tint=0.7, rng=rng)
        b.merge(flag, lathe_at, 0)
    P.put(b, 0, 0, y=0, name='bannieres')
    for k, (x, z) in enumerate(((-4.4, 67.5), (4.4, 67.5), (-3.6, -8.2), (3.6, -8.2))):
        P.put(brazier(np.random.default_rng(200 + k)), x, z, name='braseros')


MAP = (20.6, 7.2, 24)          # la carte gravée : au bord du chemin, tournée vers qui arrive


def map_stone(P, bones, rng, g):
    """L'omoplate dressée où la côte de l'île est gravée : on s'y donne rendez-vous."""
    b = Bag().merge(W.dress(*W.load(bones, 'omoplate'), 1, 0.35, 0.4, 6, 1.0), (0, -0.9, 0))
    a = np.linspace(0, 2 * np.pi, 33)
    r = 0.92 + 0.10 * np.sin(3 * a + 0.4) + 0.07 * np.sin(5 * a + 2) + 0.04 * np.sin(9 * a)
    p = np.stack([np.sin(a) * r * 1.05, 2.35 + np.cos(a) * r * 0.80, 0 * a + 0.17], 1)
    tube(b, 'terre', p, 0.028, 4, tint=(0.42, 0.20, 0.13), caps=False)
    for x, y in ((0.02, 2.42), (-0.45, 2.1), (0.5, 2.65), (0.36, 1.95), (-0.3, 2.8)):
        lathe_ = [(0.055, 0), (0, 0.02)]
        dot = Bag()
        lathe(dot, 'terre', lathe_, 7, tint=(0.22, 0.36, 0.40))
        b.merge(dot, (x, y, 0.17), pitch=90)
    for k in range(5):
        boulder(b, (-0.8 + 0.4 * k, 0.05, rng.uniform(-0.3, 0.45)), (0.7, 0.5, 0.6), int(rng.integers(999)), 1, tint=stones_tint(rng))
    P.put(b, *MAP, name='carte', scale=0.82)


def shore(P, rng, g):
    """Ponton, arche d'os, barques de peau, séchoirs, cabestan."""
    P.put(pier(P.ground, [(-18.5, 63 if P.game else 62), (-18.5, 92)], 2.5, 1.35, np.random.default_rng(5), rail=(-1,)), 0, 0, y=0, name='ponton')
    P.floors.append([-19.8, -17.2, 62, 92, 1.40])
    b = Bag()
    y = g(-18.5, 60.6)
    for s in (-1, 1):
        pts = np.array([(s * 2.3, y - 0.6, 60.6), (s * 2.75, y + 2.0, 60.7), (s * 1.9, y + 4.4, 60.8 + 0.1 * s), (-s * 0.55, y + 6.0, 60.8 + 0.18 * s)]) + (-18.5, 0, 0)
        W.rib(b, pts, (0.34, 0.36, 0.30, 0.22, 0.10), 0.7, rng=rng, seed=90 + s, n=16)
    lashing(b, (-18.5, y + 5.55, 60.8), (1, 0, 0), 0.24, width=0.34)
    glass(b, (-18.5, y + 5.3, 60.8), 0.36, TEAL, 0.55, True, 3.4, 1.5, 11)
    for z, s in ((69.0, 1), (77.0, -1), (85.0, 1), (91.6, -1)):
        x = -18.5 + s * 1.32
        tube(b, 'bois', [(x, 1.0, z), (x, 3.7, z), (x - s * 0.35, 3.82, z)], 0.05, 6, tint=0.72, rng=rng)
        glass(b, (x - s * 0.35, 3.8, z), 0.20, (TEAL, JADE, SEA, TEAL)[int(z) % 4], 0.06, z in (77.0,), 2.4, 1.1)
    P.put(b, 0, 0, y=0, name='arche')
    skin = dict(mat='toile', rail=tuple(IVORY * 0.96), inside=(0.86, 0.78, 0.66))
    for k, (x, z, yaw, L, tint) in enumerate(((-15.8, 78.0, 3, 6.2, (0.90, 0.80, 0.66)), (-21.3, 84.5, -4, 5.6, (0.84, 0.72, 0.58)), (-15.9, 87.6, -3, 5.0, (0.92, 0.84, 0.70)))):
        P.put(boat(np.random.default_rng(60 + k), L, 0.86, 0.62, tint=tint, **skin), x, z, yaw, y=-0.18, name='barque_%d' % k)
    P.put(boat(np.random.default_rng(66), 5.8, 0.84, 0.62, tint=(0.88, 0.78, 0.64), oars=False, **skin), 12.6, 60.5, 64, y=g(12.6, 60.5) + 0.88, roll=180, name='barque_4')
    b = Bag()                                                                                   # ses tréteaux
    for d in (-1.5, 1.5):
        m = turn(64) @ (0, 0, d)
        x, z = 12.6 + m[0], 60.5 + m[2]
        side = turn(64) @ (1, 0, 0)
        for s in (-1, 1):
            tube(b, 'bois', [(x + side[0] * s * 0.75, g(x, z) - 0.1, z + side[2] * s * 0.75), (x + side[0] * s * 0.2, g(x, z) + 0.72, z + side[2] * s * 0.2)], 0.055, 6, tint=0.7, rng=rng)
        beam(b, 'bois', (x - side[0] * 0.8, g(x, z) + 0.62, z - side[2] * 0.8), (x + side[0] * 0.8, g(x, z) + 0.62, z + side[2] * 0.8), 0.10, 0.10, tint=0.66, rng=rng)
    for x, z in ((14.8, 58.6), (15.3, 59.6), (-13.8, 60.6), (-14.6, 61.4), (-22.2, 62.6)):
        barrel(b, (x, g(x, z), z), rng=rng, lid=rng.random() < 0.6)
    for x, z, f in ((-13.2, 62.2, 'poisson'), (-22.8, 60.8, None), (10.6, 57.6, None)):
        crate(b, (x, g(x, z), z), rng=rng, yaw=rng.uniform(-30, 30), fill=f)
    P.put(b, 0, 0, y=0, name='greve')
    boardwalk(P, [(0, 66.0), (0.4, 70.0), (0.2, 74.6)], 1.9, rng, name='passerelle')
    skin['oars'] = True
    P.put(boat(np.random.default_rng(67), 5.6, 0.86, 0.62, tint=(0.90, 0.80, 0.66), **skin), -5.6, 74.4, 158, y=g(-5.6, 74.4) + 0.10, roll=9, pitch=-3, name='barque_5')
    P.put(boat(np.random.default_rng(68), 5.0, 0.82, 0.60, tint=(0.84, 0.72, 0.58), **skin), 5.8, 73.0, 196, y=g(5.8, 73.0) + 0.12, roll=-11, pitch=-3, name='barque_6')
    b = Bag()                                                                                   # bois flotté, algues, amarres
    for x, z, yaw, L in ((-9.4, 71.2, 70, 3.4), (10.6, 71.8, 110, 2.8), (3.0, 71.6, 35, 1.6), (-12.4, 73.4, 100, 2.2)):
        m = turn(yaw) @ (0, 0, L / 2)
        a, c = np.array((x - m[0], g(x - m[0], z - m[2]) + 0.10, z - m[2])), np.array((x + m[0], g(x + m[0], z + m[2]) + 0.13, z + m[2]))
        tube(b, 'bois', spline([a, (a + c) / 2 + (0.10, 0.12, 0.08), c], 9), (0.16, 0.14, 0.12, 0.05), 8, tint=(0.96, 0.94, 0.90), rng=rng, bump=0.12, seed=int(rng.integers(99)))
        tube(b, 'bois', [(a + c) / 2 + (0, 0.1, 0), (a + c) / 2 + m * 0.35 + (0.2, 0.55, 0.1)], (0.07, 0.02), 6, tint=(0.92, 0.90, 0.86), rng=rng)
    for x, z, x2, z2 in ((-5.0, 71.6, -3.2, 68.4), (5.4, 70.4, 4.6, 68.2)):
        rope(b, (x, g(x, z) + 0.65, z), (x2, g(x2, z2) + 0.45, z2), 0.12, 0.022)
        tube(b, 'bois', [(x2, g(x2, z2) - 0.3, z2), (x2, g(x2, z2) + 0.75, z2)], 0.08, 7, tint=0.7, rng=rng)
    for x, z, k in ((-7.8, 70.2, 5), (8.6, 69.4, 4)):
        coil(b, (x, g(x, z), z))
        basket(b, (x + 0.8, g(x + 0.8, z + 0.3), z + 0.3), rng, 0.32)
    P.put(b, 0, 0, y=0, name='greve')
    P.put(rack(np.random.default_rng(21), 7.0), 18.6, 53.0, 62, name='sechoir')
    P.put(rack(np.random.default_rng(22), 6.0), -27.5, 53.5, 98, name='sechoir_2')
    P.put(pole_net(np.random.default_rng(23), 3.8, 2.0, 6, 2), 20.5, 62.0, -28, name='filet')
    P.put(capstan(np.random.default_rng(24)), 9.8, 66.0, name='cabestan')


def backs(P, rng, g):
    """Derrière les maisons : tourbe qui sèche, bois, tonneaux, petits enclos de pierre."""
    b = Bag()
    for side, gate in ((-1, WEST_GATE), (1, EAST_GATE)):
        for i in range(10):
            if i == gate:
                continue
            p, yaw, _ = bay(i, side)
            out = turn(yaw) @ (0, 0, -1)
            q = p + out * 11.6 + np.array((0, 0, rng.uniform(-0.6, 0.6)))
            y = g(q[0], q[2])
            kind = (i + (side > 0)) % 4
            if kind == 0:                                                                       # tas de tourbe en épi
                for r in range(5):
                    for k in range(7 - r):
                        a = (k - (6 - r) / 2) * 0.36
                        block(b, 'terre', (q[0] + rng.uniform(-0.04, 0.04), y + 0.10 + 0.17 * r, q[2] + a), (0.95 - 0.12 * r, 0.16, 0.33), tints(rng, (0.62, 0.52, 0.42), 0.10), turn(rng.uniform(-7, 7), 0, rng.uniform(-4, 4)), 0.03, 0.02, rng)
            elif kind == 1:
                logs(b, (q[0], y, q[2]), 1.9, 4, rng)
                barrel(b, (q[0] + 0.4, y, q[2] + 1.6), rng=rng)
            elif kind == 2:                                                                     # enclos : muret en rond et choux
                for a in np.linspace(0.5, 5.8, 15):
                    boulder(b, (q[0] + np.sin(a) * 1.9 + side * 0.8, y + 0.22, q[2] + np.cos(a) * 1.7), rng.uniform(0.8, 1.15, 3) * (0.74, 0.62, 0.56), int(rng.integers(9999)), 1, tint=stones_tint(rng), top=(0.56, 0.64, 0.42))
                tufts(b, [(q[0] + side * 0.8 + rng.uniform(-1.1, 1.1), y, q[2] + rng.uniform(-1.0, 1.0)) for _ in range(12)], (0.24, 0.42), rng, tint=(0.70, 0.92, 0.66), wide=(1.3, 1.7))
            else:
                crate(b, (q[0], y, q[2]), rng=rng, yaw=rng.uniform(-30, 30))
                barrel(b, (q[0] + 0.2, y, q[2] - 1.0), rng=rng)
                oar(b, (q[0] - side * 0.5, y + 0.05, q[2] + 0.9), (q[0] - side * 1.5, y + 1.9, q[2] + 1.1), rng)
    P.put(b, 0, 0, y=0, name='arrieres')


def greens(P, rng, g, marks):
    rocks, spots = Bag(), []
    for k in range(34):
        x = rng.uniform(-62, 48)
        z = 62 + rng.uniform(-4, 14) + (0 if P.game else max(0, x - 12) * 0.62)
        s = rng.uniform(0.5, 1.9)
        if abs(x) < 11 or -29 < x < -11 or (9 < x < 24 and z < 72):
            continue
        if P.game and abs(x) > 44:                                                              # au-delà, l'île garde son relief : ils flotteraient
            continue
        boulder(rocks, (x, g(x, z) + s * 0.10, z), (s * 1.3, s * 0.85, s * 1.1), int(rng.integers(9999)), 2 if s > 1 else 1, tint=tints(rng, (0.80, 0.82, 0.84), 0.06, 0.01), top=(0.56, 0.62, 0.47) if z < 68 else None)
        cover(P, x, z, s)
        spots.append((x, z, s * 1.6))
    P.put(rocks, 0, 0, y=0, name='rochers')
    spots += [(s * (BELLY[i] + 9.6), RIBS[i], 3.0) for s in (-1, 1) for i in range(0, 11, 2)] + [(p[0], p[2], 1.8) for p, k in marks if p[2] < -26] + [(-10, 48, 3), (10, 47, 3), (-26, 44, 4), (25, 43, 4), (-12, -20, 4), (9, -20, 4), (-6, -28, 3)]
    grass(P, rng, 260, spots)
    for x, z, s in ((-43, 12, 1.15), (-36, -4, 1.3), (-27, -14, 1.05), (-33, 24, 1.0), (13, -30, 1.3), (22, -20, 1.2), (28, -6, 1.25), (37, 0, 1.1), (47, 1, 1.3), (54, 26, 1.05), (-46, 28, 1.0), (58, 5, 1.2), (3, -40, 1.35), (31, -28, 1.25), (-40, -24, 1.2), (-38, 38, 0.95), (36, 34, 1.0),
                    (30, 26, 1.1), (-30, 4, 1.15)):
        P.tree('pine', x, z, s, rng.uniform(0, 360))


def solids(P):
    """Ce qui arrête les gens et les flèches, en boîtes : les os debout sont découpés d'après leur forme."""
    for name in ('cotes_est', 'cotes_ouest', 'machoire', 'nageoire', 'cairns', 'echine'):                 # l'échine : le bout de la queue, près du sol
        P.solid_from(name)
    for s in (-1, 1):
        P.solid(s * 3.7, 44.9, (1.6, 3.0, 1.6))
        P.solid(s * 3.1, 55.6, (0.9, 2.6, 0.9))
        P.solid(s * 2.3, 61.2, (0.9, 2.6, 0.9))
    for x, z in ((-2.0, 48.6), (2.05, 48.9), (-2.1, 55.0), (2.2, 55.6)):                       # les tables de la gueule
        P.solid(x, z, (1.2, 0.8, 1.2))
    P.solid(-3.2, 51.8, (0.9, 1.15, 4.0))
    P.solid(0.25, 52.3, (1.9, 0.6, 1.9))
    P.solid(0.0, 14.4, (2.2, 1.4, 2.2))                                                       # le chaudron
    P.solid(-4.0, 22.2, (3.0, 1.0, 1.0), 62)
    P.solid(4.4, 26.6, (3.0, 1.0, 1.0), -78)
    P.solid(*MAP[:2], (2.2, 2.6, 0.7), MAP[2])
    P.solid(9.8, 66.0, (1.1, 1.5, 1.1))
    P.solid(12.6, 60.5, (1.5, 1.1, 5.2), 64)
    for x, z, yaw in ((-5.6, 74.4, 158), (5.8, 73.0, 196)):
        P.solid(x, z, (1.5, 0.9, 4.8), yaw)
    P.well = (3.5, 33.4)


def people(P):
    y = FLAT + 0.14
    for p in (('merchant', -4.7, 22.4, 62, 0), ('villager', -2.6, 21.0, 240, 1), ('villager', 5.1, 26.8, -78, 2), ('villager', 2.6, 27.6, 100, 3), ('farmer', 2.2, 12.6, 330, 4), ('villager', -2.4, 14.0, 80, 5), ('pauper', 1.8, 16.9, 210, 6),
              ('musician', -1.9, 17.0, 150, 7), ('militia', -1.9, -10.6, 0, 8), ('militia', 1.9, -10.6, 0, 9), ('villager', -5.0, 30.0, 95, 10), ('villager', -1.6, 27.4, 175, 11), ('burgher', -4.6, 6.8, 60, 12), ('burgher', -3.6, 7.4, 230, 13),
              ('villager', -17.9, 73.5, 200, 14, '', 1.40), ('villager', -13.4, 58.8, 60, 15), ('villager', 9.0, 63.8, 150, 16), ('villager', 1.6, 47.6, 30, 17, '', y), ('villager', -1.0, 55.6, 240, 18, '', y), ('merchant', -3.6, 52.0, 90, 19, '', y),
              ('villager', 0.6, 60.6, 170, 20), ('militia', 0.4, 20.8, 0, 21, '', spine_y(20.2) + 2.81), ('pedlar', 11.8, 13.4, 265, 22)):
        P.person(*p)


def village(survey, bones, P=None):
    P = P or Place(survey, 'cote-3')
    P.shape_ground(relief)
    P.mirror = lambda x, z: z > 66 or x < -13 and z > 60
    g = lambda x, z: float(P.ground(x, z))
    rng = np.random.default_rng(393)
    P.clear_roads(75, lambda x, z: x > 46)
    P.lane([(58, 13), (44, 6), (28, 11), (16, 12.6), (6, 12.8)], 1.9)
    P.lane([(0, 66), (0, 40), (0, 14), (0, -9)], 2.4)
    P.lane([(-6, 22.4), (-15, 23), (-20, 36), (-19, 50), (-18.5, 62)], 1.6)
    P.yard(0, 14.5, 6.0)
    P.yard(0, -7, 4.0)
    marks = skeleton(P, bones, rng)
    mouth(P, rng, g)
    houses(P, rng)
    great_hall(P, np.random.default_rng(17))
    lookout(P, np.random.default_rng(18), bones)
    street(P, np.random.default_rng(19), g)
    map_stone(P, bones, rng, g)
    shore(P, np.random.default_rng(20), g)
    backs(P, np.random.default_rng(23), g)
    greens(P, rng, g, marks)
    if P.game:
        solids(P)
        return P
    people(P)
    P.view('mer', (-10.5, 2.6, 83.5), (0.9, 7.0, 53), 57, hour=16.2, cloud=0.25)
    P.view('haut', (-44, 36, 88), (0.5, 1, 18), 47, hour=15.5, cloud=0.2)
    P.view('nef', (2.0, 1.75, 34.5), (-1.0, 5.2, 6), 66, sol=True, hour=16.0, cloud=0.25)
    P.view('maison', (1.4, 1.7, 1.2), (-8.0, 2.9, 9.4), 60, sol=True, hour=16.4, cloud=0.25)
    P.view('gueule', (-2.4, FLAT + 1.85, 46.6), (0.9, 4.9, 62), 72, hour=16.2, cloud=0.25)
    P.view('dos', (-17, 9.5, -31), (-0.5, 7.0, -4), 58, hour=13.0, cloud=0.25)
    P.view('nuit', (-10.5, 2.6, 83.5), (0.9, 7.0, 53), 57, hour=22.5, night=1.0)
    P.view('nuit2', (2.4, 1.75, 31.0), (-0.8, 4.6, 6), 68, sol=True, hour=22.5, night=1.0)
    P.view('nuit3', (1.4, 1.7, 1.2), (-8.0, 2.9, 9.4), 60, sol=True, hour=22.5, night=1.0)
    return P


if __name__ == '__main__':
    P = village(sys.argv[1], sys.argv[4])
    P.shade(strength=0.66)
    P.write(sys.argv[3], sys.argv[2], dict(village=9, radius=118, spare=[]))
