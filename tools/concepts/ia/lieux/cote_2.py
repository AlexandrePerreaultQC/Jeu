"""39.2 « Le Havre rouge » : un port creusé dans la grève, ses entrepôts à pignon serrés autour de l'eau.

    python cote_2.py <terrain-39.json> <images> <dossier de sortie>
"""
import sys

import numpy as np

from chantier import (UP, Bag, Place, barrel, beam, block, boulder, coil, cord, crate, fish, flags, flat_at, lantern, lashing, lathe, mix, oar, plank, quad, rope, rubble,
                      sheet, shingles, siding, spline, step, sweep, tints, tube, tufts, turn, unit, window)
from cote_1 import CREAM, RED, awning, basket, boardwalk, brazier, chimney_stack, grass, lamp_post, logs, stall, stones_tint, string
from marine import boat, longship, mast, pennant, pier, pole_net, rack
from pignons import RUST, SILVER, SLATE, bracket, pignon
from quais import GRANITE, anchor, bascule, bollard, crane, ladder, mole, pots, quay, sacks, steps

X0, X1, Z0, Z1 = -17.0, 11.0, 38.0, 71.0                     # le bassin
CHANNEL = (-8.0, 1.0)                                        # la passe, entre les deux môles
MID = (X0 + X1) / 2
TOP, HIGH = 1.5, 6.4                                         # hauteur des quais, de la terrasse du haut
RAISED = (0.94, 0.93, 0.89)


def water(x, z):
    """Distance au bord de l'eau du port : négative dans le bassin et dans la passe."""
    def box(x0, x1, z0, z1):
        dx, dz = np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1)
        return np.where((dx < 0) & (dz < 0), np.maximum(dx, dz), np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)))
    return np.minimum(box(X0, X1, Z0, Z1), box(*CHANNEL, Z1 - 1, 96.0))


def relief(x, z, h):
    d = water(x, z)
    up = (1 - step(16, 30, np.abs(x - MID))) * (1 - step(8.0, 18.5, z)) * step(-36, -22, z)
    out = mix(h, np.maximum(h, HIGH), up)
    shore = 1 - step(64, 72, z)                                                       # passé la grève, les môles font le bord
    near = (1 - step(17.5, 27.0, d)) * shore
    out = out * (1 - near) + (TOP - 0.10) * near
    return np.where(d < 5.75, np.minimum(-4.2, h), out)


def turret(rng, w=2.5, high=3.0):
    """Lanternon de la maison du port : tour de planches, chambre de verre, flèche d'ardoise."""
    b = Bag()
    c = w / 2
    for n in ((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)):
        n = np.asarray(n, float)
        s_axis = np.cross(UP, n)
        at = flat_at(n * c - s_axis * c, n)
        siding(b, at, n, lambda y: (0, w), high, [(c - 0.36, c + 0.36, 1.35, 2.45)], 'blanc', RAISED, 0.18, rng, base=-1.8)
        window(b, at, n, c - 0.36, c + 0.36, 1.35, 2.45, 'rouge', (0.95, 0.9, 0.86), (2, 3), rng, wide=0.09)
        for s in (0.09, w - 0.09):
            plank(b, 'rouge', at(s, -1.8, 0.05), at(s, high, 0.05), 0.19, 0.05, n, (0.95, 0.90, 0.86), 0.012, rng)
        plank(b, 'rouge', at(-0.18, high + 0.08, 0.22), at(w + 0.18, high + 0.08, 0.22), 0.22, 0.30, n, (0.95, 0.90, 0.86), 0.015, rng)
        for s in np.linspace(-0.22, w + 0.22, 8):                                            # garde-corps
            beam(b, 'blanc', at(s, high + 0.15, 0.30), at(s, high + 0.95, 0.30), 0.05, 0.05, tint=0.95, rng=rng)
        beam(b, 'blanc', at(-0.30, high + 0.98, 0.30), at(w + 0.30, high + 0.98, 0.30), 0.09, 0.08, tint=0.95, rng=rng)
        for s in (0.25, w - 0.25):                                                           # consoles
            tube(b, 'rouge', [at(s, high - 0.62, 0.03), at(s, high - 0.22, 0.12), at(s, high + 0.0, 0.32)], 0.05, 5, tint=(0.95, 0.90, 0.86), rng=rng)
    y0, y1, r = high + 0.18, high + 2.15, 0.86
    for i in range(8):                                                                       # chambre de verre
        a0, a1 = (i - 0.5) * np.pi / 4, (i + 0.5) * np.pi / 4
        p, q = np.array((np.sin(a0) * r, 0, np.cos(a0) * r)), np.array((np.sin(a1) * r, 0, np.cos(a1) * r))
        quad(b, 'lueur', p + UP * (y0 + 0.35), q + UP * (y0 + 0.35), q + UP * y1, p + UP * y1, (1.0, 0.74, 0.40))
        quad(b, 'rouge', p + UP * y0, q + UP * y0, q + UP * (y0 + 0.35), p + UP * (y0 + 0.35), (0.95, 0.90, 0.86))
        beam(b, 'blanc', p * 1.03 + UP * y0, p * 1.03 + UP * (y1 + 0.02), 0.09, 0.09, up=p, tint=0.95, rng=rng)
        beam(b, 'blanc', p * 1.02 + UP * ((y0 + y1) / 2 + 0.15), q * 1.02 + UP * ((y0 + y1) / 2 + 0.15), 0.04, 0.05, tint=0.95, rng=rng)
    eave, tip = 1.28, y1 + 3.6
    for i in range(8):                                                                       # flèche
        a0, a1 = (i - 0.5) * np.pi / 4, (i + 0.5) * np.pi / 4
        p, q = np.array((np.sin(a0) * eave, y1 - 0.10, np.cos(a0) * eave)), np.array((np.sin(a1) * eave, y1 - 0.10, np.cos(a1) * eave))
        L, t = np.linalg.norm(q - p), (p + q) / 2
        apex = np.array((0, tip, 0))
        long = np.linalg.norm(apex - t)
        shingles(b, p, unit(q - p), unit(apex - t), L, long, 'ardoise', (0.44, 0.58, 0.56), 0.30, 0.34, 0.022, rng, clip=lambda s, u, L=L, long=long: abs(s - L / 2) < L / 2 * (1 - u / long) + 0.09)
        b.add('bois', [p, q, apex - UP * 0.03], ((0, 1, 2), (0, 2, 1)), ((0, 0), (0.4, 0), (0.2, 5)), 0.45)
        tube(b, 'fer', [p + UP * 0.02, apex + UP * 0.02], 0.035, 4, tint=0.5)
    lathe(b, 'fer', [(0.10, 0), (0.15, 0.12), (0.04, 0.26), (0.022, 0.4), (0.022, 1.3), (0, 1.32)], 8, (0, tip - 0.04, 0), tint=(0.80, 0.62, 0.34))
    v = Bag()                                                                                # girouette : un petit navire
    x = np.linspace(-0.62, 0.62, 9)
    low = 0.20 * (x / 0.62) ** 2 - 0.10
    top = 0.10 + 0.22 * np.abs(x / 0.62) ** 3
    p = np.concatenate([np.stack([x, low, 0 * x], 1), np.stack([x, top, 0 * x], 1)])
    f = [t for i in range(8) for t in ((i, i + 1, i + 10), (i, i + 10, i + 9), (i, i + 10, i + 1), (i, i + 9, i + 10))]
    v.add('fer', p, f, p[:, :2], (0.86, 0.66, 0.34))
    v.add('fer', [(-0.30, 0.16, 0), (0.30, 0.16, 0), (0.26, 0.66, 0), (-0.26, 0.66, 0)], ((0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)), ((0, 0), (1, 0), (1, 1), (0, 1)), (0.80, 0.62, 0.34))
    tube(v, 'fer', [(0, 0.0, 0), (0, 0.78, 0)], 0.015, 4, tint=0.6)
    b.merge(v, (0, tip + 0.85, 0), yaw=28)
    b.lights.append([0, y0 + 1.2, 0, 'ffb05a', 26.0, 3.4])
    b.halos.append([0, y0 + 1.25, 0, 'ffa848', 4.6])
    return b


def cabin(rng, ground, x, z, yaw, tint=1.0, roof_='gazon', deep=6.4, over=2.2):
    """Cabane de pêcheur sur pilotis (rorbu) : rend un sac déjà posé dans le repère du lieu, plancher à 1,5 m."""
    b = Bag()
    m = turn(yaw)
    y = 1.55
    local = lambda u, h, v: np.array((x, 0, z)) + m @ np.array((u, h, v), float)
    b.merge(pignon(rng, 4.4, deep, 1, 2.35, 0.12, 0.95, 'rouge', tint, roof_=roof_, slate=(0.95, 0.95, 0.9) if roof_ == 'gazon' else SLATE, kind='maison', sides=(1, 1), shutters='blanc', step_=False, chimney=0.7, back=True,
                    leaf=('blanc', (0.86, 0.86, 0.82)), light=False), (x, y, z), yaw)
    w, z0, z1 = 3.5, -deep - 0.3, over
    n = int((z1 - z0) / 0.30)
    for k in range(n):
        v = z0 + (k + 0.5) * (z1 - z0) / n
        plank(b, 'bois', local(-w, y + 0.0, v), local(w, y + 0.0, v), 0.285, 0.055, UP, tints(rng, (0.80, 0.73, 0.63), 0.10, 0.012), 0.01, rng, back=True)
    for u in (-w + 0.25, 0, w - 0.25):
        beam(b, 'bois', local(u, y - 0.16, z0), local(u, y - 0.16, z1), 0.18, 0.22, tint=0.55, rng=rng)
        for v in np.linspace(z0 + 0.3, z1 - 0.2, 5):
            p = local(u, 0, v)
            g = float(ground(p[0], p[2])) - 0.4
            up = y + 0.95 if (u != 0 and v > 0) else y - 0.1
            tube(b, 'bois', [(p[0], g, p[2]), (p[0], 0.5, p[2]), (p[0], up, p[2])], (0.13, 0.125, 0.10), 7, tint=mix((0.36, 0.37, 0.31), (0.64, 0.57, 0.49), np.array((0, 0.6, 1))[:, None]), rng=rng)
    for u in (-w + 0.25, w - 0.25):
        tube(b, 'bois', [local(u, y + 0.92, 0.2), local(u, y + 0.92, z1 - 0.2)], 0.04, 6, tint=0.75, rng=rng)
    b.merge(pots(rng, (2, 1)), local(-2.3, y, 1.1), yaw + 90)
    barrel(b, local(2.5, y, 0.55), rng=rng)
    for k in range(2):
        oar(b, local(1.62 + 0.12 * k, y, 0.42), local(1.60 + 0.10 * k, y + 2.5, 0.16), rng)
    lantern(b, local(-1.55, y + 2.28, 0.42), 1.0, light=True, reach=7, force=1.0, pool=2.4)
    return b


HOUSES = [  # nom, x, z, cap, étage du quai (True) ou du haut, réglages
    # Le rang du fond, face à la mer : trois maisons de chaque côté du grand escalier.
    ('fond_1', -20.3, 30.4, 0, True, dict(W=5.4, floors=2, storey=2.55, kind='maison', paint='blanc', tint=RAISED, trim=('bleu', (0.60, 0.72, 0.76)), shutters='bleu', shutter_tint=(0.60, 0.72, 0.76), lace=True, finial='fleche', flower=True, sides=(2, 0), slate=SLATE)),
    ('fond_2', -14.4, 30.4, 0, True, dict(W=6.0, floors=3, paint='rouge', arcade=2.2, shop=True, open_=2, drop=5.6, badge='poisson', sides=(2, 0))),
    ('fond_3', -8.6, 30.4, 0, True, dict(W=5.4, floors=3, storey=2.35, paint='ocre', arcade=2.2, load='caisse', drop=7.6, slate=RUST, leaf=('bois', (0.40, 0.52, 0.52)), sides=(0, 2))),
    ('fond_4', 2.7, 30.4, 0, True, dict(W=5.6, floors=3, storey=2.45, paint='bleu', tint=(0.86, 0.92, 0.94), arcade=2.2, load='balle', drop=3.6, open_=3, sides=(2, 0), leaf=('bois', (0.62, 0.50, 0.38)))),
    ('fond_5', 8.5, 30.4, 0, True, dict(W=5.6, floors=2, storey=2.7, rise=1.3, kind='maison', paint='ocre', tint=(1.0, 0.98, 0.92), trim=('blanc', RAISED), shutters='rouge', shutter_tint=(0.86, 0.82, 0.80), motif='soleil', slate=RUST, sides=(0, 0), badge='ancre')),
    ('fond_6', 14.5, 30.4, 0, True, dict(W=6.0, floors=3, storey=2.6, paint='rouge', tint=(0.92, 0.84, 0.82), arcade=2.2, shop=True, load='baril', drop=8.0, sides=(0, 2))),
    # La rive ouest.
    ('ouest_1', -24.6, 42.2, 90, True, dict(W=5.6, floors=3, storey=2.35, paint='rouge', tint=(0.96, 0.92, 0.88), load='caisse', drop=4.6, sides=(2, 0))),
    ('ouest_2', -24.6, 48.4, 90, True, dict(W=6.0, floors=2, storey=2.6, kind='maison', paint='ocre', trim=('blanc', RAISED), shutters='blanc', flower=True, slate=SLATE, sides=(0, 0), lace=True)),
    ('ouest_3', -24.6, 54.6, 90, True, dict(W=5.6, floors=2, storey=2.6, paint='rouge', load='baril', drop=3.2, slate=SILVER, roof_='bois', sides=(0, 2), open_=1)),
    # La rive est.
    ('est_1', 18.6, 44.0, -90, True, dict(W=7.0, floors=2, storey=2.7, rise=1.1, kind='maison', columns=3, paint='bleu', tint=(0.84, 0.92, 0.94), arcade=2.4, badge='ancre', shop=True, slate=SLATE, sides=(2, 2), lace=True, flower=True)),
    ('est_2', 18.6, 51.0, -90, True, dict(W=5.6, floors=3, storey=2.35, paint='rouge', tint=(1.0, 0.95, 0.92), load='balle', drop=5.4, slate=RUST, sides=(0, 2))),
    # La terrasse du haut.
    ('haut_1', -17.5, 7.0, 14, False, dict(W=6.2, D=9.0, floors=1, storey=2.6, rise=1.05, kind='maison', paint='rouge', roof_='gazon', slate=(0.95, 0.95, 0.9), shutters='blanc', back=True)),
    ('haut_2', -28.5, 12.0, 38, False, dict(W=6.0, D=8.5, floors=2, storey=2.45, rise=1.1, kind='maison', paint='blanc', tint=RAISED, trim=('rouge', (0.94, 0.88, 0.84)), shutters='rouge', slate=RUST, back=True)),
    ('haut_3', 12.0, 7.0, -14, False, dict(W=6.2, D=9.0, floors=1, storey=2.6, rise=1.05, kind='maison', paint='ocre', roof_='gazon', slate=(0.90, 0.95, 0.85), shutters='blanc', back=True)),
    ('haut_4', 23.5, 12.0, -36, False, dict(W=6.0, D=8.5, floors=2, storey=2.45, rise=1.1, kind='maison', paint='rouge', tint=(0.94, 0.86, 0.84), slate=SLATE, shutters='blanc', back=True)),
]


def village(survey):
    P = Place(survey, 'cote-2')
    P.shape_ground(relief)
    P.mirror = lambda x, z: water(x, z) < 9.5 or z > 66
    g = lambda x, z: float(P.ground(x, z))
    rng = np.random.default_rng(392)
    P.clear_roads(75, lambda x, z: x > 50)
    P.lane([(62, 13), (50, 6), (38, 2), (28, 2), (18, 14), (14, 18)], 1.8)
    P.lane([(28, 2), (14, 0), (MID, 8), (-14, 2), (-24, 6)], 1.7)
    P.yard(MID, 6, 6)
    P.yard(MID, 24, 7)
    # Les quais, les môles, le pont.
    ends = [(X0, Z1), (X1, Z1)]
    quay(P, (X0, Z0), (X1, Z0), (0, 1), 11.2, rng, TOP, 'quai_fond', planks=3.4)
    quay(P, (X0, Z1), (X0, Z0 - 3), (1, 0), 11.2, rng, TOP, 'quai_ouest', planks=3.0, skip=((Z1 - Z0, 99),))
    quay(P, (X1, Z0 - 3), (X1, Z1), (-1, 0), 11.2, rng, TOP, 'quai_est', planks=3.0, skip=((0, 3),))
    b = Bag()
    ladder(b, (-10.8, Z0), (0, 1), TOP, rng)
    ladder(b, (X0, 60.5), (1, 0), TOP, rng)
    ladder(b, (X1, 47.0), (-1, 0), TOP, rng)
    P.put(b, 0, 0, y=0, name='quai_fond')
    zb = 77.0
    mole(P, [(-21.5, 71.0), (-14.5, 75.4), (CHANNEL[0] - 0.2, zb)], 3.6, 1.95, rng, 'mole_ouest', rocks=1)
    mole(P, [(CHANNEL[1] + 0.2, zb), (9.0, 75.4), (16.0, 71.0)], 3.6, 1.95, rng, 'mole_est', rocks=1)
    P.put(bascule(np.random.default_rng(12), CHANNEL[1] - CHANNEL[0], 2.6), sum(CHANNEL) / 2, zb, y=2.02, name='pont')
    # Les maisons.
    for k, (name, x, z, yaw, low, how) in enumerate(HOUSES):
        how = dict(how)
        D = how.pop('D', 10.0)
        P.put(pignon(np.random.default_rng(700 + k), D=D, light=k in (1, 3, 5, 7, 9), **how), x, z, yaw, y=TOP + 0.05 if low else g(x, z) - 0.02, name=name)
    # Le grand escalier et la maison du port, qui veille au-dessus des toits.
    b = Bag()
    steps(b, MID, 19.2, 7.8, TOP - 0.05, g(MID, 7.0) + 0.04, 3.0, rng)
    for z in (19.0, 13.4, 7.8):
        for s in (-1, 1):
            y = np.interp(z, (7.8, 19.2), (HIGH, TOP))
            block(b, 'roc', (MID + s * 1.75, y + 0.55, z), (0.62, 1.7, 0.62), 0.84, None, 0.05, 0.03, rng)
            lantern(b, (MID + s * 1.75, y + 1.92, z), 1.15, light=z == 13.4 and s < 0, reach=9, force=1.2, pool=2.6)
    flags(b, lambda x, z: 0 * x + TOP - 0.02, (MID, 24.8), 7.0, 11.4, 0, 1.0, rng, tint=(0.74, 0.75, 0.77))
    quad(b, 'terre', (MID - 3.6, TOP - 0.02, 30.6), (MID + 3.6, TOP - 0.02, 30.6), (MID + 3.6, TOP - 0.02, 19), (MID - 3.6, TOP - 0.02, 19), 0.6)
    flags(b, P.ground, (MID, 4.4), 9.0, 6.4, 0, 0.95, rng, drop=0.05, edge=0.8)
    P.put(b, 0, 0, y=0, name='escalier')
    P.floors.append([MID - 3.6, MID + 3.6, 19, 30.4, TOP + 0.05])
    hall = pignon(np.random.default_rng(55), 8.6, 14.0, 2, 2.9, 0.7, 1.12, 'blanc', RAISED, ('rouge', (0.95, 0.90, 0.86)), ('rouge', (0.86, 0.80, 0.78)), slate=SLATE, kind='maison', columns=3, lace=True, finial='', chimney=0.80, shutters='rouge',
                  shutter_tint=(0.90, 0.85, 0.82), flower=True, back=True, sides=(3, 3))
    R = 0.7 + 5.8 + 0.25 + 1.12 * 4.3
    hall.merge(turret(np.random.default_rng(56)), (0, R - 0.35, -2.4))
    yh = P.put(hall, MID, 0.0, 0, name='maison_du_port', sink=0.02)
    # La grue, le navire à quai, les barques.
    P.put(crane(np.random.default_rng(5), 'filet'), X1 + 2.7, 61.5, -90, y=TOP + 0.06, name='grue')
    ship = longship(np.random.default_rng(6), 19.0, 2.5, 2.1, (0.74, 0.33, 0.27), None, sail_up=False, mast=10.2, tint=(0.60, 0.48, 0.36))
    P.put(ship, 6.9, 55.5, 2, y=0.05, name='navire')
    P.put(boat(np.random.default_rng(7), 5.6, mat='rouge', tint=(0.95, 0.9, 0.86)), -14.6, 50.0, 4, y=-0.18, name='barque_1')
    P.put(boat(np.random.default_rng(8), 5.0, 0.78, 0.56, 'bleu', (0.80, 0.88, 0.90)), -14.7, 57.0, -5, y=-0.17, name='barque_2')
    P.put(boat(np.random.default_rng(9), 5.2, mat='blanc', tint=(0.90, 0.90, 0.86)), -9.6, 41.0, 84, y=-0.17, name='barque_3')
    P.put(boat(np.random.default_rng(10), 4.8, 0.76, 0.55), -1.2, 49.5, -38, y=-0.17, name='barque_4')
    r = Bag()
    for a, c, s in (((X1 + 0.6, 2.0, 47.5), (8.6, 1.95, 48.0), 0.3), ((X1 + 0.6, 2.0, 64.5), (8.2, 2.1, 63.6), 0.3), ((X0 - 0.6, 2.0, 52.5), (-15.0, 0.55, 52.4), 0.25), ((X0 - 0.6, 2.0, 59.6), (-15.1, 0.5, 59.2), 0.25)):
        rope(r, a, c, s, 0.024)
    P.put(r, 0, 0, y=0, name='amarres')
    # Cabanes sur pilotis, à l'ouest de la passe.
    for k, (x, z, yaw, cover) in enumerate(((-29.5, 78.5, 8, 'gazon'), (-37.5, 78.0, -4, 'bois'), (-45.5, 76.0, -12, 'gazon'))):
        P.put(cabin(np.random.default_rng(80 + k), P.ground, x, z, yaw, (1.0, 0.96, 0.93) if k != 1 else (0.92, 0.84, 0.82), cover), 0, 0, y=0, name='cabane_%d' % (k + 1))
        P.floors.append([x - 3.4, x + 3.4, z - 6.5, z + 2.1, 1.60])
    P.put(pier(P.ground, [(-23.5, 70.6), (-50.0, 68.8)], 2.2, 1.5, np.random.default_rng(4)), 0, 0, y=0, name='passerelle')
    P.put(boat(np.random.default_rng(11), 5.2), -33.6, 82.0, 10, y=-0.17, name='barque_5')
    life(P, rng, g)
    greens(P, rng, g)
    people(P)
    P.view('haut', (2.0, 25, 106), (-3.4, 0.5, 38), 55, hour=15.5, cloud=0.2)
    P.view('bassin', (-6.5, 2.1, 69.0), (-2.2, 6.6, 28), 62, hour=16.6, cloud=0.3)
    P.view('quai', (-19.4, TOP + 1.75, 57.8), (-7.6, 5.2, 30), 60, hour=16.6, cloud=0.3)
    P.view('maison', (-9.5, TOP + 1.8, 40.2), (-13.0, 5.4, 30.0), 66, hour=16.8, cloud=0.3)
    P.view('pont', (-11.5, 2.4, 94.0), (-1.2, 6.0, 66), 52, hour=16.6, cloud=0.3)
    P.view('cabanes', (-26.0, 2.6, 93.0), (-36.0, 3.4, 74.0), 48, hour=16.6, cloud=0.3)
    P.view('nuit', (-6.5, 2.1, 69.0), (-2.2, 6.6, 28), 62, hour=22.5, night=1.0)
    P.view('nuit2', (13.2, TOP + 1.75, 41.0), (-9.0, 4.8, 31.5), 62, hour=22.5, night=1.0)
    return P


def life(P, rng, g):
    """Ce qui traîne sur les quais : étals, casiers, tonneaux, sacs, ancres, filets, bois, lampadaires."""
    b, y = Bag(), TOP + 0.06
    here = lambda bag, x, z, yaw=0.0: b.merge(bag, (x, y, z), yaw)
    here(stall(rng, ((0.40, 0.52, 0.57), CREAM)), -3.0, 33.6, 0)
    here(stall(rng, (RED, CREAM)), -21.2, 34.4, 62)
    for x, z, yaw, rows in ((-19.2, 45.5, 90, (4, 3, 2)), (-19.4, 64.5, 90, (3, 2, 1)), (13.4, 40.8, 0, (3, 2))):
        here(pots(rng, rows), x, z, yaw)
    here(anchor(rng), -18.9, 40.8, 60)
    here(anchor(rng, 1.5), 16.4, 67.0, -60)
    for x, z, yaw, n in ((2.4, 34.8, 10, 6), (13.8, 48.0, 90, 7), (-22.6, 62.0, 90, 6)):
        here(sacks(rng, n), x, z, yaw)
    for x, z in ((-17.4, 32.2), (-16.6, 32.5), (-11.6, 32.6), (5.6, 32.2), (11.2, 32.4), (12.0, 32.7), (17.6, 33.6), (17.2, 40.0), (16.6, 47.4), (17.4, 56.4), (16.6, 57.0), (17.2, 57.6), (-23.4, 45.4), (-22.8, 51.6), (-23.2, 58.4), (-22.4, 58.9)):
        barrel(b, (x, y, z), rng=rng, lid=rng.random() < 0.6)
    for x, z, f in ((-0.4, 34.6, 'poisson'), (-6.2, 34.8, 'poisson'), (-18.6, 36.2, None), (15.0, 36.6, None), (15.8, 36.2, None), (15.3, 58.6, None), (-20.2, 57.4, 'poisson'), (-20.6, 50.0, None)):
        crate(b, (x, y, z), rng=rng, yaw=rng.uniform(-30, 30), fill=f)
    crate(b, (15.4, y + 0.52, 36.4), rng=rng, yaw=12)
    for x, z in ((-4.8, 34.6), (-1.6, 35.0), (-20.4, 36.4), (-19.6, 54.4), (0.6, 36.0)):
        basket(b, (x, y, z), rng, rng.uniform(0.26, 0.34))
    for x, z in ((-15.6, 36.6), (4.8, 36.7), (12.6, 53.0), (-18.2, 48.6), (12.4, 65.6)):
        coil(b, (x, y, z))
    P.put(b, 0, 0, y=0, name='etalage')
    for k, (x, z, yaw) in enumerate(((-20.8, 68.0, 90), (17.4, 65.0, 72))):
        P.put(pole_net(np.random.default_rng(30 + k), 3.6, 2.0, 6, 1), x, z, yaw, y=y, name='filets')
    P.put(rack(np.random.default_rng(21), 6.5), -26.0, 65.4, 90, y=g(-26.0, 65.4), name='sechoir')
    P.put(rack(np.random.default_rng(22), 6.0), 25.8, 66.5, 78, y=g(25.8, 66.5), name='sechoir_2')
    yard = Bag()                                                                                    # bois d'œuvre et barque sur tréteaux, au bout du quai est
    for k in range(18):
        r_, c = k // 6, k % 6
        plank(yard, 'bois', (17.4 + c * 0.31, y + 0.24 + 0.11 * r_, 59.6 + rng.uniform(-0.2, 0.2)), (17.4 + c * 0.31, y + 0.24 + 0.11 * r_, 64.4 + rng.uniform(-0.3, 0.3)), 0.28, 0.09, UP, tints(rng, (0.96, 0.84, 0.64), 0.07), 0.01, rng, back=True)
    for z in (60.6, 63.4):
        beam(yard, 'bois', (17.1, y + 0.07, z), (19.3, y + 0.07, z), 0.16, 0.14, tint=0.6, rng=rng)
    P.put(yard, 0, 0, y=0, name='etalage')
    P.put(boat(np.random.default_rng(15), 5.0, 0.8, 0.6, oars=False), 15.2, 68.4, 84, y=y + 0.72, roll=180, name='barque_6')
    # Lampadaires au bord de l'eau : ce sont eux qui se mirent dans le bassin.
    for x, z, yaw in ((-15.9, 36.9, -60), (-8.4, 36.9, -90), (3.4, 36.9, -90), (9.9, 36.9, -120), (X0 - 1.0, 44.4, 0), (X0 - 1.0, 60.4, 0), (X0 - 1.0, 68.6, 0), (X1 + 1.0, 43.5, 180), (X1 + 1.0, 52.4, 180), (X1 + 1.0, 68.6, 180)):
        lamp_post(P, x, z, yaw, rng, y=TOP + 0.05, light=(x, z) in ((-8.4, 36.9), (X0 - 1.0, 60.4), (X1 + 1.0, 52.4)), name='lampes', high=2.9)
    for x, z, yaw in ((-12.0, 76.2, 20), (5.4, 76.2, 160)):
        lamp_post(P, x, z, yaw, rng, y=1.95, light=False, name='lampes', high=2.6)
    # Des lanternes tendues en travers du grand escalier.
    for z, h in ((29.6, 6.0), (24.0, 6.6)):
        string(P, (MID - 2.7, h, z), (MID + 2.7, h, z), rng, 3, 0.5, 'guirlandes', 1.0)


def greens(P, rng, g):
    """Murets, jardins, linge, sapins et rochers : la terrasse et les bords."""
    b = Bag()
    for x0, x1, z, h in ((-16.5, MID - 2.6, 14.6, 1.1), (MID + 2.6, 11.0, 14.6, 1.1)):               # murets de soutènement
        at = flat_at((x0, g((x0 + x1) / 2, z + 0.8) - 0.15, z + 0.4), (0, 0, 1))
        rubble(b, at, x1 - x0, h, (0.58, 0.32), rng, tint=stones_tint(rng), top=lambda s, h=h: h - 0.06 + 0.07 * np.sin(s * 1.9))
        for s in np.arange(0.35, x1 - x0 - 0.2, 0.70):
            block(b, 'roc', at(s, h + 0.02, -0.18), (0.68, 0.17, 0.60), tints(rng, GRANITE, 0.07, 0.01), turn(rng.uniform(-5, 5)), 0.045, 0.03, rng)
    P.put(b, 0, 0, y=0, name='murets')
    line = Bag()                                                                                    # le linge qui sèche
    for x, z in ((-12.6, 11.4), (-8.2, 11.8)):
        y = g(x, z)
        tube(line, 'bois', [(x, y - 0.3, z), (x, y + 2.1, z)], 0.05, 6, tint=0.75, rng=rng)
    a, c = np.array((-12.6, g(-12.6, 11.4) + 2.0, 11.4)), np.array((-8.2, g(-8.2, 11.8) + 2.0, 11.8))
    rope(line, a, c, 0.12, 0.010)
    for k, (t, w, h, tone) in enumerate(((0.16, 0.62, 0.95, CREAM), (0.36, 0.50, 0.70, (0.72, 0.36, 0.28)), (0.55, 0.80, 1.10, (0.90, 0.90, 0.88)), (0.78, 0.55, 0.80, (0.42, 0.54, 0.60)))):
        p = a + (c - a) * t - UP * 0.10
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, 5), np.linspace(0, 1, 5), indexing='ij')
        sheet(line, 'toile', np.stack([p[0] + u * w, p[1] - v * h, p[2] + 0.07 * np.sin(v * 5 + k) * v + 0.04 * np.sin(u * 9 + k)], -1), tone)
    P.put(line, 0, 0, y=0, name='murets')
    rocks = Bag()
    spots = [(-14, 10, 4), (-6, 12, 2.5), (1.5, 12, 2.5), (9, 10, 4), (-24, 8, 4), (19, 8, 4), (-32, 14, 4), (28, 14, 4), (-12, 16.5, 3), (6, 16.5, 3), (MID, -16, 6), (-16, -4, 4), (11, -4, 4), (-37, 40, 5), (-38, 50, 5), (32, 40, 5), (31, 52, 5), (-30, 66, 4), (27.5, 58, 4)]
    for k in range(26):
        x, z = (rng.uniform(-62, -26), 66 + rng.uniform(-3, 9)) if k < 13 else (rng.uniform(22, 50), 0)
        if k >= 13:
            z = 74 + (x - 22) * 0.9 + rng.uniform(-6, 5)
        s = rng.uniform(0.6, 1.8)
        boulder(rocks, (x, g(x, z) + s * 0.1, z), (s * 1.3, s * 0.85, s * 1.1), int(rng.integers(9999)), 2 if s > 1 else 1, tint=tints(rng, (0.80, 0.82, 0.84), 0.06, 0.01), top=(0.56, 0.62, 0.47))
        spots.append((x, z, s * 1.6))
    bank = []                                                                                      # enrochement au pied du môle, là où la grève s'arrête net
    for x, z in rng.uniform((7.5, 71), (22.5, 90), (900, 2)):
        off = np.hypot(x - np.clip(x, 9.0, 16.0), z - np.interp(x, (9.0, 16.0), (75.4, 71.0)))
        if off > 2.5 and -1.5 < g(x, z) < 0.42 and all(np.hypot(x - a, z - c) > 1.15 for a, c in bank) and rng.random() < 1.1 - (z - 74) * 0.05:
            bank.append((x, z))
            s = rng.uniform(0.55, 1.15)
            boulder(rocks, (x, max(g(x, z), -0.9) + s * 0.22, z), (s * 1.25, s * 0.95, s * 1.15), int(rng.integers(9999)), 1, tint=tints(rng, (0.72, 0.75, 0.78), 0.06, 0.01), top=(0.62, 0.66, 0.58))
    P.put(rocks, 0, 0, y=0, name='rochers')
    grass(P, rng, 230, spots, 36.0)
    for x, z, s in ((-41, 8, 1.2), (-38, -6, 1.3), (-28, -8, 1.1), (-19, -14, 1.3), (-10, -26, 1.25), (4, -28, 1.35), (14, -14, 1.2), (24, -8, 1.25), (35, -2, 1.1), (45, 0, 1.3), (-46, 22, 1.05), (56, 3, 1.2), (-26, -24, 1.0), (30, -22, 1.25),
                    (-35, 27, 1.1), (30, 28, 1.05), (39, 30, 1.15), (-43, 36, 1.0), (-37, 58, 0.9), (33, 60, 0.95)):
        P.tree('pine', x, z, s, rng.uniform(0, 360))


def people(P):
    y = TOP + 0.06
    for p in (('merchant', -3.0, 32.4, 0, 0, '', y), ('villager', -2.4, 35.4, 185, 1, '', y), ('villager', -7.6, 34.2, 200, 2, '', y), ('burgher', -16.4, 35.4, 60, 3, '', y), ('pedlar', 6.6, 34.4, 140, 4, '', y), ('villager', 12.6, 45.6, 270, 5, '', y),
              ('villager', 13.2, 57.8, 240, 6, '', y), ('militia', MID - 2.6, 18.0, 0, 7, '', y), ('villager', -18.4, 52.6, 90, 8, '', y), ('pauper', -20.8, 60.8, 30, 9, '', y), ('villager', -3.0, 77.0, 100, 10, '', 2.42),
              ('farmer', -10.5, 5.6, 40, 11), ('villager', 4.6, 6.2, -30, 12), ('villager', -31.6, 79.6, 10, 13, '', 1.6), ('musician', 1.2, 33.8, 20, 14, '', y), ('burgher', -19.0, 37.8, 70, 15, '', y), ('villager', -15.0, 34.2, 180, 16, '', y)):
        P.person(*p[:6], *(() if len(p) < 7 else (p[6],))) if len(p) > 5 else P.person(*p)


if __name__ == '__main__':
    P = village(sys.argv[1])
    P.shade()
    P.write(sys.argv[3], sys.argv[2], dict(village=9, radius=118, spare=[]))
