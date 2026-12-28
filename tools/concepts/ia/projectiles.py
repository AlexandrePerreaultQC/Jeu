"""Ce que lancent les boss 22 à 25 : menhirs, corbeaux, ronces, lames, harpons, pins… Chaque chose est
un morceau de leur modèle en pleine qualité, découpé, redressé et rapetissé : elle a donc la même
image que son boss et ne pèse que quelques Ko. Sert à integrer_boss.py ; view/zone_things.gd les montre.

Toute chose finit debout sur l'origine, sa pointe vers le haut (+Y), haute de 1 m : le jeu la
couche, l'agrandit et l'oriente comme il veut.
"""
import math

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import alleger

# Famille -> {chose: ses morceaux}. from : la pièce du modèle. take : [(début du nom d'une matière,
# où (x, y, z), à moins de (m))] : les morceaux séparés de cette matière dont le milieu est là.
# region : fonction(points) -> vrai pour ce qu'on garde, quand le morceau n'est pas séparé. tip : où
# va sa pointe (son grand axe s'en déduit) ; axis : son axe exact, si on le connaît ;
# lying : chose plate, posée à plat, tip est alors le côté qu'on voit. wide : c'est sa
# largeur qui vaut 1 m (choses plates). copies : [(tour, penchée, taille, écart)] pour une touffe,
# degrés et parts de sa hauteur. cap : ses trous se ferment. apart : {matière: triangles}, pour ce qui
# disparaîtrait dans le lot. goal : triangles, en tout. build : la chose est bâtie ici, avec l'image du boss ;
# like : elle en prend la couleur de cette matière.
THINGS = {
    'sorcier_menhirs': {
        'menhir': dict(take=[('roche_menhir', None, 9), ('lueur_rune', (0.0, 2.06, 0.30), 0.12)], axis=(0, 1, 0), goal=520, cap=True,
                       region=lambda p: (np.abs(p[:, 0]) < 0.1085) & (p[:, 1] > 1.70)),
        'pierre': dict(take=[('roche_menhir', None, 9), ('lueur_rune', (0.0, 2.06, 0.30), 0.12)], axis=(0, 1, 0), goal=190, cap=True,
                       region=lambda p: (np.abs(p[:, 0]) < 0.1085) & (p[:, 1] > 1.70)),
        'rune': dict(build='triskele', like='lueur_rune'),
    },
    'sorcier_corbeau': {
        'corbeau': dict(take=[('corbeau', None, 9), ('serre', None, 9), ('lueur_ambre', None, 9)], axis=(0.0, 0.42, -0.91), goal=460),
        'plume': dict(take=[('plume', (-0.17, 0.85, 0.29), 0.012)], tip=(0, -1, 0), goal=40),
    },
    'chevalier_gisant': {
        'tombe': dict(build='window'),
        'eclat': dict(build='shard'),
    },
    'chevalier_ronces': {
        'ronce': dict(build='bramble', arcs=[(0, 1.0, 0.55, 0.0), (70, 0.80, 0.80, 1.3), (150, 0.62, 0.95, 2.1), (215, 0.90, 0.50, 3.0), (290, 0.52, 0.85, 4.2)]),
        'liane': dict(build='bramble', strand=True),
        'petale': dict(take=[('lueur_petale', (-0.08, 1.20, -0.15), 0.012)], tip=(0, 1, 0), goal=18),
        'rose': dict(take=[('lueur_petale', (-0.06, 1.21, -0.15), 0.12)], tip=(0, 0, -1), lying=True, wide=True, goal=420),
    },
    'golem_obsidienne': {
        'obsidienne': dict(take=[('metal_lame', (-0.50, 1.74, 0.04), 0.03)], tip=(0, 1, 0), goal=170,
                           copies=[(0, 6, 1.0, 0.0), (75, 24, 0.72, 0.12), (200, 30, 0.60, 0.14), (300, 18, 0.80, 0.10)]),
        'lame': dict(take=[('metal_lame', (-0.50, 1.74, 0.04), 0.03)], tip=(0, 1, 0), goal=84),
    },
    'dragon_roi': {
        'harpon': dict(build='harpoon'),
        'glace': dict(take=[('lueur_cristal', (-0.25, 3.23, -0.56), 0.03)], tip=(0, 1, 0), goal=110,
                      copies=[(0, 5, 1.0, 0.0), (80, 24, 0.70, 0.12), (170, 32, 0.52, 0.16), (255, 20, 0.78, 0.12), (330, 38, 0.42, 0.18)]),
    },
    'dragon_colline': {
        'pin': dict(take=[('ecorce', (0.42, 3.75, -0.76), 0.05), ('rameau', (0.42, 3.75, -0.76), 0.75)], tip=(0, 1, 0), goal=210),
        'stele': dict(take=[('pierre', (-0.32, 3.66, 0.39), 0.03), ('lueur_rune', (-0.40, 3.70, 0.36), 0.55)], tip=(0, 1, 0), goal=150),
        'racine': dict(take=[('racine', (-0.67, 2.43, -0.09), 0.03)], tip=(0, 1, 0), goal=170,
                       copies=[(0, 24, 1.0, 0.10), (140, 40, 0.72, 0.16), (250, 30, 0.86, 0.12)]),
    },
    'epee_neuvieme': {
        'lame': dict(piece='', take=[('metal', None, 9), ('lueur_lame', None, 9)], axis=(0, 0, -1), goal=420),
    },
}
WELD = 5e-5               # deux sommets plus proches sont le même (m)
SHARP = math.radians(38)  # une arête plus vive que cela reste nette après l'allègement


def _parts(surface):
    """Les triangles de la surface, par morceau séparé : [(indices des triangles, milieu)]."""
    tris = surface['index'].reshape(-1, 3)
    _, spot = np.unique(np.round(surface['at'] / WELD).astype(np.int64), axis=0, return_inverse=True)
    t = spot.ravel()[tris]
    size = t.max() + 1
    links = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(size, size))
    _, label = connected_components(links, directed=False)
    label = label[t[:, 0]]
    out = []
    for k in np.unique(label):
        mine = np.nonzero(label == k)[0]
        p = surface['at'][tris[mine]].reshape(-1, 3)
        out.append((mine, (p.min(0) + p.max(0)) / 2))
    return out


def _take(surfaces, spec):
    out = []
    for prefix, where, near in spec['take']:
        found = 0
        for s in surfaces:
            if not s['material'].startswith(prefix):
                continue
            tris = s['index'].reshape(-1, 3)
            mine = [m for m, middle in _parts(s) if where is None or np.linalg.norm(middle - np.array(where)) <= near]
            if not mine:
                continue
            tris = tris[np.concatenate(mine)]
            if 'region' in spec:
                tris = tris[spec['region'](s['at'][tris].mean(1))]
            if len(tris):
                found += len(tris)
                out.append(dict(material=s['material'], at=s['at'].astype(np.float32), normal=s['normal'].astype(np.float32),
                                uv=s['uv'].astype(np.float32), index=tris.ravel()))
        if found == 0:
            raise ValueError('rien de « %s » à %s' % (prefix, where))
    return out


def _turn(axis):
    """La rotation la plus courte qui amène « axis » sur +Y."""
    a = np.asarray(axis, float)
    a /= np.linalg.norm(a)
    v, c = np.cross(a, (0, 1, 0)), a[1]
    if c < -0.9999:
        return np.diag([1.0, -1.0, -1.0])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _spin(turn, lean):
    """Penchée de « lean » degrés, puis tournée de « turn » autour de la verticale."""
    a, b = math.radians(turn), math.radians(lean)
    tilt = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ tilt


def _used(surfaces):
    return np.concatenate([s['at'][np.unique(s['index'])] for s in surfaces])


def _moved(surfaces, m, shift):
    return [dict(s, at=(s['at'] @ m.T + shift).astype(np.float32),
                 normal=(s['normal'] @ (m / np.cbrt(np.linalg.det(m))).T).astype(np.float32)) for s in surfaces]


def _capped(surface):
    """La surface, ses trous fermés d'un éventail."""
    tris = surface['index'].reshape(-1, 3)
    _, first, spot = np.unique(np.round(surface['at'] / WELD).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    t = spot.ravel()[tris]
    edges = {}
    for a, b in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]):
        edges[(a, b)] = edges.get((a, b), 0) + 1
    after = {b: a for a, b in edges if (b, a) not in edges} # le bord, dans l'autre sens
    at, normal, uv, index = [surface['at']], [surface['normal']], [surface['uv']], [surface['index']]
    base = len(surface['at'])
    while after:
        start = next(iter(after))
        loop = [start]
        while loop[-1] in after:
            loop.append(after.pop(loop[-1]))
            if loop[-1] == start:
                break
        loop = loop[:-1] if loop[-1] == start else loop
        if len(loop) < 3:
            continue
        ring = surface['at'][first[loop]]
        middle = ring.mean(0)
        face = np.cross(ring - middle, np.roll(ring, -1, 0) - middle).sum(0)
        n = len(loop)
        at.append(np.vstack([ring, middle]).astype(np.float32))
        normal.append(np.tile(face / max(np.linalg.norm(face), 1e-9), (n + 1, 1)).astype(np.float32))
        uv.append(np.tile(surface['uv'][first[loop[0]]], (n + 1, 1)).astype(np.float32))
        index.append(np.array([(base + k, base + (k + 1) % n, base + n) for k in range(n)], np.uint32).ravel())
        base += n + 1
    return dict(surface, at=np.concatenate(at), normal=np.concatenate(normal), uv=np.concatenate(uv),
                index=np.concatenate(index).astype(np.uint32))


# Dans l'image du Gisant : le vitrail, et un pan de pierre nue ; (gauche, droite), (bas, haut).
GLASS, STONE = ((0.515, 0.725), (0.625, 0.385)), ((0.248, 0.328), (0.830, 0.705))


def _surface(kind, corners):
    """Une surface : trois lignes (place, normale, point de l'image) par triangle."""
    points, index = np.unique(np.round(np.asarray(corners, float).reshape(-1, 8), 5), axis=0, return_inverse=True)
    return dict(material=kind, at=points[:, :3].astype(np.float32), normal=points[:, 3:6].astype(np.float32),
                uv=points[:, 6:].astype(np.float32), index=index.ravel().astype(np.uint32))


def _shard(_pieces, _spec):
    """Un éclat de vitrail : une longue lame à quatre pans."""
    tip, foot = np.array([0, 1.0, 0]), np.array([0, 0.0, 0])
    ring = [np.array(p) for p in ((0.15, 0.36, 0), (0, 0.30, 0.05), (-0.13, 0.42, 0), (0, 0.33, -0.05))]
    out = []
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        for tri in ((a, tip, b), (b, foot, a)):
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            n /= np.linalg.norm(n)
            for p in tri:
                u, v = np.interp(p[0], (-0.15, 0.15), (0.56, 0.68)), np.interp(p[1], (0, 1), GLASS[1])
                out.append(np.concatenate([p, n, (u, v)]))
    return [_surface('lueur_vitrail', out)]


def _triskele(pieces, spec):
    """La rune des puits : trois spirales nées du même point, dans un cercle, à plat sur le sol."""
    glow = next(s for name, ss in pieces.items() if name.endswith('_corps') for s in ss if s['material'].startswith(spec['like']))
    uv = glow['uv'][np.argmin(np.linalg.norm(glow['uv'] - np.median(glow['uv'], 0), axis=1))]
    lines = []
    for arm in range(3):
        a = np.linspace(0, 2.3 * math.pi, 26)
        r = 0.205 * (1 - a / a[-1]) ** 0.8 + 0.012
        middle = 0.225 * np.array([math.cos(arm * math.tau / 3), math.sin(arm * math.tau / 3)])
        start = arm * math.tau / 3 + math.pi
        curl = middle + np.stack([np.cos(start + a), np.sin(start + a)], 1) * r[:, None]
        lines.append((curl, np.linspace(0.030, 0.014, len(a))))
    a = np.linspace(0, math.tau, 49)
    lines.append((np.stack([np.cos(a), np.sin(a)], 1) * 0.47, np.full(49, 0.020)))
    out = []
    for line, half in lines:
        along = np.gradient(line, axis=0)
        side = np.stack([-along[:, 1], along[:, 0]], 1) / np.linalg.norm(along, axis=1, keepdims=True) * half[:, None]
        for k in range(len(line) - 1):
            a, b, c, d = line[k] - side[k], line[k] + side[k], line[k + 1] + side[k + 1], line[k + 1] - side[k + 1]
            for tri in ((a, b, c), (a, c, d)):
                turn = (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0])
                for p in (tri if turn < 0 else tri[::-1]): # vu d'en haut
                    out.append((p[0], 0.0, p[1], 0, 1, 0, *uv))
    return [_surface(glow['material'], out)]


def _swatch(surfaces, kind, where):
    """Le coin de l'image (bas, haut) d'un morceau de cette matière, le plus près de « where »."""
    best = None
    for s in surfaces:
        if s['material'] == kind:
            for mine, middle in _parts(s):
                far = np.linalg.norm(middle - np.array(where))
                if best is None or far < best[0]:
                    uv = s['uv'][s['index'].reshape(-1, 3)[mine].ravel()]
                    best = (far, uv.min(0) * 0.98 + uv.max(0) * 0.02, uv.min(0) * 0.02 + uv.max(0) * 0.98)
    return best[1:]


def _bramble(pieces, spec):
    """Des ronces légères : des tiges à quatre pans qui s'arquent, avec épines et feuilles. strand :
    un seul brin qui ondule de bas en haut, pour qu'ils se suivent bout à bout."""
    body = next(ss for name, ss in pieces.items() if name.endswith('_corps'))
    near = (-0.17, 2.10, 0.01)
    skins = {kind: _swatch(body, kind, near) for kind in ('ronce', 'epine', 'feuille')}
    out = {kind: [] for kind in skins}
    rng = np.random.default_rng(7)

    def tri(kind, points, uv):
        n = np.cross(points[1] - points[0], points[2] - points[0])
        n = n / max(np.linalg.norm(n), 1e-9)
        low, high = skins[kind]
        for p, w in zip(points, uv):
            out[kind].append(np.concatenate([p, n, low + (high - low) * np.array(w)]))
    stems = []
    if spec.get('strand'):
        t = np.linspace(0, 1, 11)
        stems.append((np.stack([0.10 * np.sin(t * math.tau), t, 0.07 * np.sin(t * 2 * math.tau)], 1), np.full(11, 0.030), 9))
    else:
        for turn, high, reach, bend in spec['arcs']: # une tige sort du sol, s'arque et pique vers le bas
            t = np.linspace(0, 1, 9)
            r = reach * (0.08 + 0.92 * t ** 1.4)
            a = math.radians(turn) + 0.45 * np.sin(t * 2.6 + bend) * t
            y = high * np.sin(np.minimum(t * 2.15, 2.62)) ** 0.9
            stems.append((np.stack([np.cos(a) * r * 0.62, y, np.sin(a) * r * 0.62], 1), np.linspace(0.042, 0.010, 9), 6))
    for line, half, thorns in stems:
        along = np.gradient(line, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        side = np.cross(along, (0.31, 0.1, 0.95))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        up = np.cross(side, along)
        ring = np.stack([line + (side * math.cos(q) + up * math.sin(q)) * half[:, None] for q in np.arange(4) * math.pi / 2], 1)
        for k in range(len(line) - 1):
            for i in range(4):
                a, b, c, d = ring[k, i], ring[k, (i + 1) % 4], ring[k + 1, (i + 1) % 4], ring[k + 1, i]
                v0, v1 = k / (len(line) - 1), (k + 1) / (len(line) - 1)
                tri('ronce', (a, d, c), ((i / 4, v0), (i / 4, v1), ((i + 1) / 4, v1)))
                tri('ronce', (a, c, b), ((i / 4, v0), ((i + 1) / 4, v1), ((i + 1) / 4, v0)))
        for j in range(thorns):
            k = 1 + j * (len(line) - 2) // thorns
            q = rng.uniform(0, math.tau)
            away = side[k] * math.cos(q) + up[k] * math.sin(q)
            across = np.cross(along[k], away)
            foot, size = line[k] + away * half[k] * 0.6, 0.050 + 0.030 * rng.random()
            tip = foot + away * size + along[k] * size * 0.35
            base = [foot + along[k] * 0.022, foot - along[k] * 0.011 + across * 0.018, foot - along[k] * 0.011 - across * 0.018]
            for i in range(3):
                tri('epine', (base[i], base[(i + 1) % 3], tip), ((0.1, 0.1), (0.9, 0.1), (0.5, 0.9)))
            if j % 2 == 0: # une feuille, vue des deux côtés
                q += 2.2
                away = side[k] * math.cos(q) + up[k] * math.sin(q)
                across = np.cross(along[k], away) * 0.055
                foot = line[k] + away * half[k]
                leaf = (foot, foot + away * 0.085 + across, foot + away * 0.19 + along[k] * 0.03, foot + away * 0.085 - across)
                uv = ((0.5, 0.02), (0.98, 0.45), (0.5, 0.98), (0.02, 0.45))
                for order in ((0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)):
                    tri('feuille', [leaf[i] for i in order], [uv[i] for i in order])
    return [_surface(kind, corners) for kind, corners in out.items()]


def _harpoon(pieces, _spec):
    """Un harpon entier (dans le dos du dragon, ils sont cassés) : hampe, fer à deux barbes, douille
    et corde enroulée dont le bout flotte."""
    body = next(ss for name, ss in pieces.items() if name.endswith('_corps'))
    skins = {'hampe': _swatch(body, 'hampe', (0.47, 3.27, 0.82)), 'metal_fer': _swatch(body, 'metal_fer', (0.35, 2.88, 0.57)),
             'corde': _swatch(body, 'corde', (0.43, 3.09, 0.72))}
    out = {kind: [] for kind in skins}

    def tri(kind, points, uv):
        points = [np.array(p, float) for p in points]
        n = np.cross(points[1] - points[0], points[2] - points[0])
        low, high = skins[kind]
        for p, w in zip(points, uv):
            out[kind].append(np.concatenate([p, n / max(np.linalg.norm(n), 1e-9), low + (high - low) * np.array(w)]))

    def tube(kind, line, half, sides, repeat=1.0):
        line = np.array(line, float)
        along = np.gradient(line, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        side = np.cross(along, (0.2, 0.1, 0.97))
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        up = np.cross(side, along)
        turn = np.arange(sides + 1) * math.tau / sides
        ring = [[line[k] + (side[k] * math.cos(q) + up[k] * math.sin(q)) * half[k] for q in turn] for k in range(len(line))]
        for k in range(len(line) - 1):
            v0, v1 = (k * repeat / (len(line) - 1)) % 1.0, 1.0 if repeat == 1.0 and k == len(line) - 2 else ((k + 1) * repeat / (len(line) - 1)) % 1.0
            if v1 < v0:
                v1 = 1.0
            for i in range(sides):
                a, b, c, d = ring[k][i], ring[k][i + 1], ring[k + 1][i + 1], ring[k + 1][i]
                tri(kind, (a, d, c), ((i / sides, v0), (i / sides, v1), ((i + 1) / sides, v1)))
                tri(kind, (a, c, b), ((i / sides, v0), ((i + 1) / sides, v1), ((i + 1) / sides, v0)))

    tube('hampe', [(0, y, 0) for y in (0.0, 0.004, 0.30, 0.56, 0.70)], (0.004, 0.0135, 0.0145, 0.015, 0.014), 7)
    tube('metal_fer', [(0, y, 0) for y in (0.655, 0.66, 0.74, 0.80)], (0.015, 0.021, 0.018, 0.010), 7) # la douille
    def blade(outline, thick): # une lame plate, plus épaisse au milieu
        outline = [np.array((x, y, 0.0)) for x, y in outline]
        middle = sum(outline) / len(outline)
        low, high = np.min(outline, 0), np.max(outline, 0)
        at = lambda p: tuple((p[:2] - low[:2]) / (high[:2] - low[:2]))
        for z in (1, -1):
            top = middle + (0, 0, thick * z)
            for i in range(len(outline)):
                p, q = outline[i], outline[(i + 1) % len(outline)]
                tri('metal_fer', (top, p, q) if z > 0 else (top, q, p), (at(top), at(p), at(q)) if z > 0 else (at(top), at(q), at(p)))
    blade([(0, 1.0), (-0.026, 0.93), (-0.013, 0.88), (-0.009, 0.78), (0.009, 0.78), (0.013, 0.88), (0.026, 0.93)], 0.011)
    for x in (1, -1): # les barbes, tournées vers l'arrière
        ring = [(0.006 * x, 0.92), (0.030 * x, 0.885), (0.058 * x, 0.815), (0.030 * x, 0.845), (0.008 * x, 0.865)]
        blade(ring if x < 0 else ring[::-1], 0.008)
    turns = np.linspace(0, 1, 24)
    tube('corde', [(0.0185 * math.cos(t * 4 * math.tau), 0.545 + 0.075 * t, 0.0185 * math.sin(t * 4 * math.tau)) for t in turns], [0.0066] * 24, 4, 4.0)
    loose = np.linspace(0, 1, 15) # son bout, qui claque au vent
    tube('corde', [(0.0185 + 0.17 * t + 0.03 * math.sin(t * 7), 0.545 - 0.30 * t ** 1.6 + 0.03 * math.sin(t * 9), 0.05 * math.sin(t * 6)) for t in loose], [0.0062] * 15, 4, 3.0)
    return [_surface(kind, corners) for kind, corners in out.items()]


def _window(_pieces, _spec):
    """La dalle du Gisant, redessinée légère : une fenêtre en ogive, son vitrail dans un cadre de
    pierre, des crochets le long de l'arc."""
    arch = [(math.cos(a) - 0.5, math.sin(a)) for a in np.linspace(0, math.radians(60), 6)] # demi-ogive, de la naissance à la pointe

    def outline(half, low, spring, top):
        side = [(half, low), (half, (low + spring) / 2)] + [(half * 2 * x, spring + (top - spring) * y / math.sin(math.radians(60))) for x, y in arch]
        side[-1] = (0.0, top)
        return np.array(side + [(-x, y) for x, y in side[-2::-1]], float)
    outer, lip, inner = outline(0.235, 0.0, 0.56, 0.95), outline(0.195, 0.10, 0.57, 0.885), outline(0.170, 0.13, 0.575, 0.85)
    faces = {'roche_dalle': [], 'lueur_vitrail': []}

    def add(kind, points):
        """Un polygone convexe, vu du côté où ses points tournent dans le sens direct."""
        p = np.array(points, float)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= max(np.linalg.norm(n), 1e-9)
        (u0, u1), (v0, v1) = GLASS if kind == 'lueur_vitrail' else STONE
        wide = 0.17 if kind == 'lueur_vitrail' else 0.29
        across = p[:, 0] + (p[:, 2] if kind == 'roche_dalle' else 0) # les tranches aussi ont leur grain
        uv = np.stack([u0 + (u1 - u0) * (across / wide + 1) / 2, v0 + (v1 - v0) * np.clip(p[:, 1], 0, 1)], 1)
        for k in range(1, len(p) - 1):
            faces[kind].append(np.concatenate([p[[0, k, k + 1]], np.tile(n, (3, 1)), uv[[0, k, k + 1]]], 1))
    deep, raised, back = 0.030, 0.052, 0.012
    for side in (-1, 1): # devant (-Z) puis derrière
        flip = (lambda q: q) if side > 0 else (lambda q: q[::-1])
        ring = lambda pts, z: np.c_[pts, np.full(len(pts), z * side)]
        a, b, c, d = ring(outer, deep), ring(lip, raised), ring(inner, back), ring(inner, back)
        n = len(a)
        for k in range(n):
            j = (k + 1) % n
            add('roche_dalle', flip([a[k], a[j], b[j], b[k]]))
            add('roche_dalle', flip([b[k], b[j], c[j], c[k]]))
        add('lueur_vitrail', flip(list(d)))
    for k in range(len(outer)): # la tranche
        j = (k + 1) % len(outer)
        p, q = outer[k], outer[j]
        add('roche_dalle', [(*p, deep), (*p, -deep), (*q, -deep), (*q, deep)])
    for k, size in [(3, 0.030), (5, 0.030), (7, 0.052)]: # crochets et fleuron
        for x in ({outer[k][0], -outer[k][0]} if k < 7 else {0.0}):
            at = np.array([x, outer[k][1] + size * 0.4, 0])
            tips = [at + np.array(t) * size for t in ((1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1))]
            for i in range(4):
                add('roche_dalle', [tips[(i + 1) % 4], tips[i], at + (0, size * 1.5, 0)])
                add('roche_dalle', [tips[i], tips[(i + 1) % 4], at - (0, size, 0)])
    return [_surface(kind, np.concatenate(tris)) for kind, tris in faces.items()]


BUILDERS = {'window': _window, 'shard': _shard, 'triskele': _triskele, 'bramble': _bramble, 'harpoon': _harpoon}


def extract(pieces, start, spec):
    """Une chose de THINGS, prise dans les pièces « start… » d'un modèle (alleger.load)."""
    if 'build' in spec:
        return BUILDERS[spec['build']](pieces, spec)
    name = start + '_' + spec.get('piece', 'corps') if spec.get('piece', 'corps') else start
    got = _take(pieces[name], spec)
    if spec.get('cap'):
        got = [_capped(s) if s['material'].startswith('roche') else s for s in got]
    points = _used(got)
    axis = spec.get('axis')
    if axis is None:
        _, _, main = np.linalg.svd(points - points.mean(0), full_matrices=False)
        main = main[2 if spec.get('lying') else 0]
        axis = main * (1 if main @ np.array(spec['tip'], float) > 0 else -1)
    got = _moved(got, _turn(axis), 0)
    points = _used(got)
    low, high = points.min(0), points.max(0)
    size = max(high[0] - low[0], high[2] - low[2]) if spec.get('wide') else high[1] - low[1]
    foot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
    if 'copies' in spec: # la touffe part du pied de chaque branche
        base = points[points[:, 1] < low[1] + 0.06 * (high[1] - low[1])].mean(0)
        foot = np.array([base[0], low[1], base[2]])
    got = _moved(got, np.eye(3) / size, -foot / size)
    if 'copies' in spec:
        whole = []
        for turn, lean, grow, out in spec['copies']:
            m = _spin(turn, lean)
            whole += _moved(got, m * grow, m @ np.array([0, 0, 0]) + _spin(turn, 0) @ np.array([0, -0.04, out]))
        got = whole
    got = _merged(got)
    apart = spec.get('apart', {})
    out = _fewer([s for s in got if s['material'] not in apart], spec['goal'] - sum(apart.values()))
    for kind, goal in apart.items():
        out += _fewer([s for s in got if s['material'] == kind], goal)
    return out


def _fewer(surfaces, goal):
    """Ramenées à « goal » triangles par Blender : il traverse les coutures de l'image, qu'alleger.py
    garde. Trop grossier pour un visage, assez bon pour ce qui passe en un instant."""
    import bpy
    count = alleger.triangles(surfaces)
    at, _, uv, tris, owner = alleger._all(surfaces)
    _, first, spot = np.unique(np.round(at / WELD).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    faces = spot.ravel()[tris]
    good = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])
    faces, tris = faces[good], tris[good]
    mesh = bpy.data.meshes.new('chose')
    mesh.from_pydata(at[first].tolist(), [], faces.tolist())
    mesh.uv_layers.new().data.foreach_set('uv', uv[tris].astype(np.float32).ravel())
    mesh.polygons.foreach_set('material_index', owner[tris[:, 0]].astype(np.int32))
    for s in surfaces:
        mesh.materials.append(bpy.data.materials.new(s['material']))
    thing = bpy.data.objects.new('chose', mesh)
    bpy.context.scene.collection.objects.link(thing)
    if count > goal:
        less = thing.modifiers.new('moins', 'DECIMATE')
        less.ratio = goal / count
        less.use_collapse_triangulate = True
    done = thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    done.polygons.foreach_set('use_smooth', np.ones(len(done.polygons), bool))
    done.set_sharp_from_angle(angle=SHARP)
    done.calc_loop_triangles()
    corners = np.empty(len(done.loop_triangles) * 3, np.int32)
    done.loop_triangles.foreach_get('loops', corners)
    kind = np.empty(len(done.loop_triangles), np.int32)
    done.loop_triangles.foreach_get('material_index', kind)
    where, spots = np.empty(len(done.vertices) * 3, np.float32), np.empty(len(done.loops), np.int32)
    done.vertices.foreach_get('co', where)
    done.loops.foreach_get('vertex_index', spots)
    normal, skin = np.empty(len(done.loops) * 3, np.float32), np.empty(len(done.loops) * 2, np.float32)
    done.corner_normals.foreach_get('vector', normal)
    done.uv_layers[0].data.foreach_get('uv', skin)
    whole = np.concatenate([where.reshape(-1, 3)[spots], normal.reshape(-1, 3), skin.reshape(-1, 2)], 1)[corners]
    out = []
    for k, s in enumerate(surfaces):
        mine = whole[np.repeat(kind == k, 3)]
        if len(mine):
            points, index = np.unique(np.round(mine, 5), axis=0, return_inverse=True)
            out.append(dict(material=s['material'], at=points[:, :3].astype(np.float32), normal=points[:, 3:6].astype(np.float32),
                            uv=points[:, 6:].astype(np.float32), index=index.ravel().astype(np.uint32)))
    bpy.data.objects.remove(thing)
    bpy.data.meshes.remove(mesh)
    return out


def _merged(surfaces):
    """Une surface par matière."""
    out = {}
    for s in surfaces:
        if s['material'] not in out:
            out[s['material']] = dict(s)
            continue
        o = out[s['material']]
        o['index'] = np.concatenate([o['index'], s['index'] + len(o['at'])]).astype(np.uint32)
        for k in ('at', 'normal', 'uv'):
            o[k] = np.concatenate([o[k], s[k]])
    return list(out.values())
