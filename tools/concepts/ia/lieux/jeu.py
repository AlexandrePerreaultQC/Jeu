"""Version de jeu des lieux choisis par Alexandre : mêmes pièces que les planches, posées sur un relief calé sur la
grille de l'île (points tous les 4 m), avec des maisons où l'on entre.

    python jeu.py <coques|baleine> <images> <dossier de sortie> [os]

Écrit <nom>.glb et <nom>.json : alleger_lieu.py et graver_lieu.gd en tirent assets/decor/lieux/<nom>.res, et
plans.py src/world/coast_layouts.gd.
"""
import json
import sys

import numpy as np

from chantier import Place

CELL, N = 4.0, 513
FLAT = 3.6                      # hauteur du plateau (m au-dessus de la mer)
SPAN = (-84, 84, -72, 128)      # le morceau de grille travaillé (x, z), en mètres
CENTRE = (0.0, 20.0)            # le milieu du village dans le repère des planches : la place, libre de meubles
DIM = 0.35                      # part de l'ombre peinte que garde une pièce fermée : entière, elle y ferait nuit


def shore(x, z):
    """La grève : un plateau, puis une pente douce jusqu'à l'eau, à peine ondulée."""
    s = z - 2.2 * np.sin(x * 0.051 + 0.7) - 1.3 * np.sin(x * 0.117 + 2.1)
    return np.interp(s, (34, 44, 52, 60, 68, 75, 82, 90, 100, 116), (FLAT, 3.35, 2.75, 1.85, 0.85, 0.0, -0.9, -1.9, -3.2, -5.0))


def sprinkled(bag, area=0.01):
    """Des points semés sur toutes les faces d'un objet, environ deux par « area » (m²)."""
    rng, spots = np.random.default_rng(1), []
    for parts in bag.mats.values():
        for v, f, *_ in parts:
            a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            many = np.clip(np.ceil(np.linalg.norm(np.cross(b - a, c - a), axis=1) / area), 1, 400).astype(int)
            who = np.repeat(np.arange(len(f)), many)
            r, t = np.sqrt(rng.random(len(who))), rng.random(len(who))
            spots.append(a[who] * (1 - r)[:, None] + b[who] * (r * (1 - t))[:, None] + c[who] * (r * t)[:, None])
    return np.concatenate(spots)


class Patch(Place):
    """Un morceau de grève idéal, dont les points sont ceux de la grille du jeu."""

    def __init__(self, name):
        xs, zs = np.arange(SPAN[0], SPAN[1] + 1, CELL), np.arange(SPAN[2], SPAN[3] + 1, CELL)
        X, Z = np.meshgrid(xs, zs)
        X, Z = X.ravel(), Z.ravel()
        i = ((Z / CELL + N // 2) * N + X / CELL + N // 2).astype(int)
        self.name, self.i, self.x, self.z = name, i, X, Z
        self.t = dict(seed=0, at=[0.0, 0.0], turn=0.0)
        self.h = shore(X, Z)
        self.h0 = np.full(len(X), 99.0)
        self.road, self.road0 = np.full(len(X), 99.0), np.zeros(len(X))
        self.inland = self.inland0 = np.full(len(X), 0.2)
        self.shape, self.ix0, self.iz0 = (len(zs), len(xs)), int(xs[0] / CELL) + N // 2, int(zs[0] / CELL) + N // 2
        self.where = np.arange(len(X)).reshape(self.shape)
        self.objects, self.plan = {}, dict(seed=0, at=[0.0, 0.0], turn=0.0, views=[], people=[], trees=[])
        self.lights, self.halos, self.pools, self.flames, self.smokes, self.floors, self.mirror = [], [], [], [], [], [], None
        self.game = True
        self.homes, self.solids, self.lanes, self.well = [], [], [], None

    def indoors(self, v, n, k):
        """Les faces qui regardent le milieu d'une maison où l'on entre : murs, plancher et charpente vus du dedans."""
        k = k.copy()
        for h in self.homes:
            a, (wide, _, deep) = np.radians(h['yaw']), h['size']
            low = float(self.ground(h['x'], h['z']))
            near = np.hypot(v[:, 0] - h['x'], v[:, 2] - h['z']) < np.hypot(wide, deep) / 2
            p, m = v[near], n[near]
            x, z = p[:, 0] - h['x'], p[:, 2] - h['z']
            u, w = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
            nu, nw = m[:, 0] * np.cos(a) - m[:, 2] * np.sin(a), m[:, 0] * np.sin(a) + m[:, 2] * np.cos(a)
            axis = np.clip(w, 1.5 - deep / 2, deep / 2 - 1.5)
            to = np.stack([-u, low + 1.4 - p[:, 1], axis - w], 1)
            inside = (np.abs(u) < wide / 2) & (np.abs(w) < deep / 2 - 0.02) & (np.sum(to * np.stack([nu, m[:, 1], nw], 1), 1) > 0)
            at = np.flatnonzero(near)[inside]
            k[at] = 1 - (1 - k[at]) * DIM
        return k

    # Ce que le jeu doit connaître en plus de l'image. Tout est dans le repère des planches ; write_game le ramène à la place.

    def home(self, kind, x, z, yaw, size, **more):
        """Bâtiment où l'on entre : son milieu, son cap, sa taille (long, haut des murs, profond)."""
        self.homes.append(dict(kind=kind, x=float(x), y=round(float(self.ground(x, z)), 3), z=float(z), yaw=float(yaw), size=[round(float(s), 3) for s in size], **more))

    def solid(self, x, z, size, yaw=0.0, y=None):
        """Boîte pleine posée au sol : (large, haut, profond)."""
        self.solids.append(dict(x=float(x), z=float(z), yaw=float(yaw), size=[round(float(s), 3) for s in size],
                                y=round(float(self.ground(x, z) if y is None else y), 3)))

    def banks(self, x, z, yaw, boxes):
        """Ce qui épaissit une maison dehors (talus de tourbe, poupe fermée) : [x0, z0, x1, z1, haut], porte en (0, 0) vers +z."""
        a = np.radians(yaw)
        for x0, z0, x1, z1, high in boxes:
            u, w = (x0 + x1) / 2, (z0 + z1) / 2
            self.solid(x + u * np.cos(a) + w * np.sin(a), z - u * np.sin(a) + w * np.cos(a), (abs(x1 - x0), high, abs(z1 - z0)), yaw)

    def stern_steps(self, bag, x, z, yaw, back, levels, slices=3):
        """Une coque fermée au-delà de ses pièces arrête aussi les flèches en hauteur : par tranche, sa largeur à chaque
        niveau (m). bag : la coque dans son repère, avant put() ; back : où finissent les pièces."""
        p = sprinkled(bag)
        p = p[p[:, 2] < -back]
        cut, boxes = np.linspace(-back, p[:, 2].min(), slices + 1), []
        for z0, z1 in zip(cut[:-1], cut[1:]):
            for high in levels:
                wide = []
                for near, far in zip(np.linspace(z0, z1, 4)[:-1], np.linspace(z0, z1, 4)[1:]):
                    row = p[(np.abs(p[:, 1] - high) < 0.15) & (p[:, 2] <= near) & (p[:, 2] >= far), 0]
                    wide.append(min(row.max(), -row.min()) if len(row) else 0.0)
                if min(wide) > 0.3:
                    boxes.append((-min(wide), z1, min(wide), z0 - 0.02, high))
        self.banks(x, z, yaw, boxes)

    def solid_from(self, name, low=0.35, high=1.8, step=1.3, gap=0.6, least=0.45):
        """Les boîtes d'un objet courbe (côtes, mâchoires) : sa part à hauteur d'homme, tranche par tranche. Une pièce plus
        basse n'arrête rien au-dessus d'elle."""
        every = sprinkled(self.objects[name])
        over = every[:, 1] - self.ground(every[:, 0], every[:, 2])
        p = every[(over > low) & (over < high)]
        for k in np.unique(np.floor(p[:, 2] / step)):
            q = p[np.floor(p[:, 2] / step) == k]
            q = q[np.argsort(q[:, 0])]
            for run in np.split(q, np.nonzero(np.diff(q[:, 0]) > gap)[0] + 1):
                lo, hi = run.min(0), run.max(0)
                if hi[0] - lo[0] > least / 2 and len(run) > 12:
                    here = np.all((every[:, (0, 2)] >= lo[[0, 2]]) & (every[:, (0, 2)] <= hi[[0, 2]]), axis=1)
                    tall = over[here].max()
                    self.solid((lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2, (max(hi[0] - lo[0], least), 2.6 if tall > high - 0.05 else tall, max(hi[2] - lo[2], least)))

    def lane(self, points, half=1.6, n=40):
        super().lane(points, half, n)
        self.lanes.append([[float(a), float(b)] for a, b in points])

    def write_game(self, folder, images):
        extra = dict(homes=self.homes, solids=self.solids, well=self.well, lanes=self.lanes, centre=CENTRE,
                     grid=dict(x0=SPAN[0], z0=SPAN[2], wide=self.shape[1], deep=self.shape[0],
                               h=[round(float(v), 2) for v in self.h], road=[round(float(min(v, 99.0)), 1) for v in self.road]))
        return self.write(folder, images, {}, extra)


def main(which, images, out, bones=None):
    if which == 'coques':
        import cote_1
        P = cote_1.village(None, Patch('coques'))
        P.shade()
    else:
        import cote_3
        P = cote_3.village(None, bones, Patch('baleine'))
        P.shade(strength=0.66)
    P.write_game(out, images)


if __name__ == '__main__':
    main(*sys.argv[1:])
