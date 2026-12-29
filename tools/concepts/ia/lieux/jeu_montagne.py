"""Version de jeu des trois montagnes du dragon (47.1 à 47.3), une par dragon : mêmes pièces que les planches, posées
sur un relief commun aux trois, que le jeu pose tel quel sur chaque île, tourné d'un nombre entier de quarts de tour.

    python jeu_montagne.py <escalier|glacier|orgues> <terrain-47.json.gz> <images> <mailles> <sortie>
    python jeu_montagne.py plan <terrain-47.json.gz> <sortie> <dragon_layouts.gd>

Repère du jeu (« du plan ») : le milieu du plateau en (0, 0, 0), les axes de l'île ; mètres. Le premier appel écrit
<nom>.glb, <nom>.json (lumières, pièces à part, rochers) et <nom>.sol.npz (le sol exact, tous les 50 cm) ; le second,
une fois les trois bâties, le relief et les cases pleines que lit src/world/dragon_plan.gd.
Une pièce à part (gardien, feu, porte, œuf...) s'allume, bouge ou s'en va : elle a ses propres lumières et son pivot.
"""
import importlib
import json
import os
import sys

import numpy as np
from scipy import ndimage

from chantier import Bag, save_glb, step
from montagne import COLUMN, COLUMNS, COURT, PLATEAU, RAMP_HALF, WAY_FAR, WAY_OUT, Mountain

NAMES = {'escalier': 1, 'glacier': 2, 'orgues': 3}
BEASTS = ('renard', 'corbeau', 'loup')                   # ordre de ECHOES, dragon_catalog.gd
PARTS = {'mur_de_glace': 'porte', 'souffle': 'porte', 'coeur': 'coeur', 'nid': 'nid', 'oeuf': 'oeuf', 'porte': 'porte',
         **{'flottantes_%d' % k: 'flotte_%d' % k for k in range(3)},
         **{'%s_%s' % (kind, name): '%s_%d' % (kind, k) for kind in ('gardien', 'feu', 'cristal', 'signe') for k, name in enumerate(BEASTS)}}
FINE = ('placette', 'bornes', 'mur_de', 'colosse', 'gardien', 'stele', 'rigole', 'feu', 'signe', 'cristal_', 'etang', 'eboulis', 'souffle', 'fente', 'coeur', 'porte',
        'faisceaux')                                    # ombre des recoins au plus fin : ce qu'on voit de près
HIGH = ('dallage', 'trones', 'nid', 'oeuf', 'seracs', 'queue', 'couronne', 'dalles_sommet', 'bouquets')
STEP, X0, Z0, WIDE, DEEP = 0.5, -104.0, -88.0, 353, 321    # le sol exact : premier point, pas, nombre de points (x, z)
CELL, AROUND = 4.0, 60                                   # la grille de l'île, et jusqu'où on la relève (cases)
NONE = -999.0                                           # au-delà de ce que la montagne recouvre
WALK, BRINK = 7.3, 23.5                                  # demi-largeur où le sentier est net ; rayon où le plateau l'est
WALL = 5.0                                               # pente des parois au ras de là où l'on marche : lisses, on ne s'accroche pas aux points de la grille
BIT, KNEES, HEAD = 0.25, 0.40, 1.9                       # les boîtes pleines : leur grain (m), et ce qui arrête quelqu'un
SUNK = 1.4                                              # les colonnes descendent d'autant sous le sentier, qui est en pente
TALL, LEAST = 2.2, 0.6                                   # plus haut : on ne voit pas par-dessus ; plus petit (m²) : on l'oublie
SHALLOW, SCRAP, FINE_BIT = 0.3, 0.4, 0.125               # le reste : ce qui dépasse de moins (m), un bout plus petit (m²) : oubliés ; son grain
BANK, ABRUPT = 1.0, 0.45                                 # une congère : pas plus haute (m), et qui ne monte pas de plus que cela en 50 cm ; on n'y bute pas
LEVEL, NEAR = 1.0, 1.5                                   # ses boîtes ne couvrent que la roche de ce niveau, à cela près (m), et pas plus loin du plat
TOP_RIM, TOP_DROP = 13.0, 4.0                            # comme dans dragon_plan.gd : autour du plateau et sous lui, où l'on y est déjà
HOP = 0.9                                                # ce que le joueur saute à coup sûr (m) : un creux plus profond, sans issue, est comblé d'autant
VOID = 4.2                                              # sur la corniche : le côté du vide, passé cet écart


class Peak(Mountain):
    """La montagne du jeu : dans le repère des planches pendant qu'on la bâtit, dans celui du plan quand on l'écrit."""

    def __init__(self, survey, name):
        super().__init__(survey, name)
        self.game = True

    def out_of(self, p):
        """Du repère des planches à celui du plan (n, 3)."""
        a, p = self.t['turn'], np.asarray(p, float)
        x, z = p[..., 0], p[..., 2]
        return np.stack([x * np.cos(a) + z * np.sin(a), p[..., 1] - self.top, -x * np.sin(a) + z * np.cos(a)], -1)

    def placed(self, bag, pivot=None, yaw=0.0):
        """Une copie d'un sac dans le repère du plan, ou dans celui de son pivot."""
        out = Bag().merge(bag, (0, -self.top, 0), np.degrees(self.t['turn']))
        if pivot is None:
            return out
        at = self.out_of(pivot)
        return Bag().merge(Bag().merge(out, -at), (0, 0, 0), -(np.degrees(self.t['turn']) + yaw))


def lights_of(bag, floor=None):
    """Les lumières d'un sac, comme les range chantier.write()."""
    num = lambda a: [round(float(v), 3) for v in a]
    return dict(lights=[[*num(p[:3]), p[3], float(p[4]), float(p[5])] for p in bag.lights],
                halos=[[*num(p[:3]), p[3], round(float(p[4]), 3)] for p in bag.halos],
                pools=[[*num(p[:3]), p[3], round(float(p[4]), 3), float(p[5]), *num(p[6:7])] for p in bag.pools],
                flames=[[*num(p[:3]), *num(p[3:])] for p in bag.flames],
                smokes=[[*num(p[:3]), *num(p[3:5])] for p in bag.smokes], mirrors=[])


def spray(bag, area=0.03):
    """Des points semés sur toutes les faces d'un sac, environ un par « area » (m²), plus ses sommets."""
    rng = np.random.default_rng(1)
    for mat, parts in bag.mats.items():
        if mat in ('herbe', 'filet'):
            continue
        for v, f, *_ in parts:
            a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            many = np.clip(np.ceil(np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 / area), 1, 3000).astype(int)
            who = np.repeat(np.arange(len(f)), many)
            r, t = np.sqrt(rng.random(len(who))), rng.random(len(who))
            yield np.concatenate([v, a[who] * (1 - r)[:, None] + b[who] * (r * (1 - t))[:, None] + c[who] * (r * t)[:, None]])


def tops(bags):
    """Le plus haut point de ces pièces autour de chaque point du sol exact."""
    out = np.full(WIDE * DEEP, NONE)
    for bag in bags:
        for p in spray(bag):
            ix, iz = np.rint((p[:, 0] - X0) / STEP).astype(int), np.rint((p[:, 2] - Z0) / STEP).astype(int)
            ok = (ix >= 0) & (ix < WIDE) & (iz >= 0) & (iz < DEEP)
            np.maximum.at(out, iz[ok] * WIDE + ix[ok], p[ok, 1])
    return out.reshape(DEEP, WIDE)


def cover(still):
    """Les cases de la grille de l'île (4 m) que la montagne recouvre, autour du milieu."""
    out = np.zeros((2 * AROUND, 2 * AROUND), bool)
    for bag in still.values():
        for p in spray(bag, 0.25):
            k, i = np.floor(p[:, 0] / CELL).astype(int) + AROUND, np.floor(p[:, 2] / CELL).astype(int) + AROUND
            out[i.clip(0, 2 * AROUND - 1), k.clip(0, 2 * AROUND - 1)] = True
    return out


def fine_points():
    return np.meshgrid(X0 + np.arange(WIDE) * STEP, Z0 + np.arange(DEEP) * STEP)


def exact_ground(M, still):
    """Le sol où l'on marche, tous les 50 cm : le sentier, la placette et le plateau tels que le jeu les calcule, et
    ailleurs le dessus de la roche."""
    gx, gz = fine_points()
    a = M.t['turn']
    x, z = gx * np.cos(a) - gz * np.sin(a), gx * np.sin(a) + gz * np.cos(a)
    s, across = M.locate(x, z)
    r, d = np.hypot(gx, gz), np.hypot(x - M.court[0], z - M.court[1])
    high = np.maximum(tops([bag for name, bag in still.items() if name != 'queue']), M.ground(x, z) - M.top)
    if 'queue' in still:                                                # la queue du 47.2 : une bosse douce sur le plateau
        bump = np.clip(tops([still['queue']]), 0, 0.45)
        bump = ndimage.gaussian_filter(np.where(r < BRINK, bump, 0), 1.0)
    else:
        bump = np.zeros_like(high)
    out = np.where(r < BRINK, bump, high)
    out = np.minimum(out, bump + WALL * np.maximum(r - BRINK, 0))
    way = (s >= 0) & (r >= BRINK)
    out = np.where(way, np.minimum(out, M.path_y(s) - M.top + WALL * np.maximum(np.abs(across) - WALK, 0)), out)
    path = way & (np.abs(across) <= WALK)
    out = np.where(path, M.path_y(s) - M.top, np.minimum(out, M.court_y - M.top + WALL * np.maximum(d - COURT - 1.0, 0)))
    court = (d < COURT + 1.0) & ~path
    out = np.where(court, M.court_y - M.top, out)
    return open_up(out, (r < BRINK) | path | court, lambda g: (r < PLATEAU + TOP_RIM) & (g > -TOP_DROP) & ~path)


def open_up(ground, kept, top):
    """Ce sol, sans rien où l'on resterait pris : les fentes plus étroites que le corps sont comblées, puis les creux
    dont on ne ressort pas en sautant de proche en proche. kept : là où l'on marche, qu'on ne touche pas ; top(sol) : le
    sommet et son bord, où le jeu ne laisse pas monter par la falaise : ce n'est pas une issue pour qui est dessous."""
    ground = np.where(kept, ground, ndimage.grey_closing(ground, footprint=np.ones((3, 3))))
    for _ in range(6):
        summit = top(ground)
        lost = ~leaves(ground, kept, summit)
        if not lost.any():
            break
        level, below = spill(ground, lost), spill(np.where(summit, np.inf, ground), lost & ~summit)
        shut = np.isinf(below)                                          # entouré par le sommet seul : on l'y rattache
        level = np.where(lost & ~summit, np.where(shut, np.maximum(level, HOP - TOP_DROP + 0.2), below), level)
        ground = np.where(lost, np.maximum(ground, level - HOP), ground)
        ground = np.where(kept, ground, ndimage.grey_closing(ground, footprint=np.ones((3, 3))))
    return ground


def shifts(reach):
    """Les cases à moins de tant de pas : (di, dk, celles que l'on survole)."""
    for di in range(-reach, reach + 1):
        for dk in range(-reach, reach + 1):
            far = max(abs(di), abs(dk))
            if far:
                yield di, dk, [(round(di * n / far), round(dk * n / far)) for n in range(1, far)]


def moved(a, di, dk, empty):
    """Ce que voit chaque case à (di, dk) d'elle."""
    out = np.full_like(a, empty)
    h, w = a.shape
    out[max(-di, 0):h - max(di, 0), max(-dk, 0):w - max(dk, 0)] = a[max(di, 0):h - max(-di, 0), max(dk, 0):w - max(-dk, 0)]
    return out


def leaves(ground, kept, summit):
    """D'où gagne-t-on, à pied, en sautant ou en tombant, un endroit où l'on marche ou le bord de la montagne ? On ne passe
    pas de la falaise au sommet."""
    free = kept | (ground <= NONE + 1.0)
    free[[0, -1], :] = free[:, [0, -1]] = True
    steps = []
    for di, dk, between in shifts(2):
        top = moved(ground, di, dk, np.inf)
        for mid in between:
            top = np.maximum(top, moved(ground, *mid, np.inf))
        steps.append((di, dk, (top <= ground + HOP) & (summit | ~moved(summit, di, dk, False))))
    while True:
        more = free.copy()
        for di, dk, ok in steps:
            more |= ok & moved(free, di, dk, False)
        if (more == free).all():
            return free
        free = more


def spill(ground, lost):
    """Pour chaque case d'un creux, la hauteur du plus bas passage vers le dehors."""
    level = np.where(lost, np.inf, ground)
    while True:
        low = level
        for di, dk in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            low = np.minimum(low, moved(level, di, dk, np.inf))
        new = np.where(lost, np.maximum(ground, low), level)
        if (new == level).all():
            return level
        level = new


def boxes(points, at, yaw, reach, low, most=5):
    """Les boîtes pleines d'un objet, dans son propre repère : ce qui dépasse entre les genoux et la tête, couvert de
    rectangles, du plus grand au plus petit ; ce qui est plus haut qu'un homme d'abord, pour qu'une table devant une
    pierre levée ne la rabaisse pas. points : dans le repère du plan ; at : son milieu ; low : son sol."""
    a, side = np.radians(yaw), int(2 * reach / BIT)
    dx, dz, y = points[:, 0] - at[0], points[:, 2] - at[1], points[:, 1] - low
    u, w = dx * np.cos(a) - dz * np.sin(a), dx * np.sin(a) + dz * np.cos(a)
    here = (np.hypot(u, w) < reach) & (y > KNEES) & (y < 8.0)
    i, k, y = ((w[here] + reach) / BIT).astype(int), ((u[here] + reach) / BIT).astype(int), y[here]
    high, body = np.zeros((side + 1, side + 1)), np.zeros((side + 1, side + 1), bool)
    np.maximum.at(high, (i, k), y)
    body[i[y < HEAD], k[y < HEAD]] = True
    body = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(body, 3), iterations=2)[3:-3, 3:-3])
    tall = body & (ndimage.grey_closing(high, 3) > TALL)
    tall = ndimage.binary_opening(tall, np.ones((2, 2)))
    out = []
    for full in (tall, body & ~tall):
        while len(out) < most:
            found = widest(full)
            if found is None or found[0] * BIT * BIT < LEAST or min(found[3] - found[1], found[4] - found[2]) * BIT < 0.5:
                break
            _, i0, k0, i1, k1 = found
            full[i0:i1, k0:k1] = False
            top = high[i0:i1, k0:k1]
            top = float(np.clip(np.median(top[top > 0]), KNEES + 0.2, 6.0)) if (top > 0).any() else HEAD
            cu, cw = (k0 + k1) / 2 * BIT - reach, (i0 + i1) / 2 * BIT - reach
            out.append([round(float(at[0] + cu * np.cos(a) + cw * np.sin(a)), 2), round(float(at[1] - cu * np.sin(a) + cw * np.cos(a)), 2), round(float(yaw) % 360, 1),
                        [round((k1 - k0) * BIT, 2), round(top, 2), round((i1 - i0) * BIT, 2)], round(float(low), 2)])
    return out


def widest(full, fresh=None):
    """Le plus grand rectangle plein d'une grille : (surface, i0, k0, i1, k1) ; avec « fresh », celui qui contient le plus
    de ces cases-là, d'au moins 50 cm de large."""
    best, run = None, np.zeros(full.shape[1], int)
    if fresh is not None:
        total = np.pad(fresh.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        thin = int(np.ceil(0.5 / FINE_BIT))
    for i, row in enumerate(full):
        run = np.where(row, run + 1, 0)
        stack = []
        for k in range(len(run) + 1):
            now = run[k] if k < len(run) else 0
            start = k
            while stack and stack[-1][1] >= now:
                start, tall = stack.pop()
                area = tall * (k - start)
                if fresh is not None:
                    area = 0 if min(tall, k - start) < thin else total[i + 1, k] - total[i + 1 - tall, k] - total[i + 1, start] + total[i + 1 - tall, start]
                if tall and (best is None or area > best[0]):
                    best = (area, i + 1 - tall, start, i + 1, k)
            stack.append((start, now))
    return best


def solids(M, still, parts):
    """Ce qui arrête sur le plateau et la placette, déjà dessiné par le modèle : {sorte: [[x, z, cap, taille, bas], ...]}."""
    turned = np.degrees(M.t['turn'])
    flat = lambda q: M.out_of((q[0], 0.0, q[1]))[[0, 2]]
    cloud = lambda bags: np.concatenate([p for bag in bags for p in spray(bag, 0.01)])
    out = dict(rock=[], statue=[], stele=[], stone=[])
    rocks = cloud([still[n] for n in ('trones', 'seracs', 'bouquets') if n in still])
    for q in M.rocks:
        out['rock'].append(boxes(rocks, flat(q), np.degrees(np.arctan2(-q[0], -q[1])) + turned, 4.2, 0.0))
    low = M.court_y - M.top
    for k, q in enumerate(M.statues):
        bag, at, yaw = parts['gardien_%d' % k]
        look = np.degrees(np.arctan2(M.gate[0] - q[0], M.gate[1] - q[1])) + turned
        out['statue'].append(boxes(cloud([Bag().merge(bag, at, yaw)]), flat(q), look, 5.2, low))
    look = np.degrees(np.arctan2(M.court[0] - M.stele[0], M.court[1] - M.stele[1])) + turned
    out['stele'].append(boxes(cloud([still['stele']]), flat(M.stele), look, 4.6, low))
    # Les vasques de la porte, les mâchoires, les gerbes de cristal : ce qui mord sur la placette.
    rest = cloud([bag for name, bag in still.items() if name.startswith(('colosse', 'faisceaux', 'machoires', 'crane', 'bornes', 'pied', 'eboulis'))])
    x, z = rest[:, 0], rest[:, 2]
    a = M.t['turn']
    s, across = M.locate(x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a))
    centre = flat(M.court)
    rest = rest[(np.hypot(x - centre[0], z - centre[1]) < COURT + 1.5) & ~((s >= 0) & (np.abs(across) < WALK))]
    down = M.down(M.foot)
    out['stone'].append(boxes(rest, centre, np.degrees(np.arctan2(down[0], down[1])) + turned, COURT + 1.5, low, most=12) if len(rest) else [])
    shafts = cloud([bag for name, bag in still.items() if name.startswith('colonne')])
    out['column'] = [[column(M, s, across, shafts)] for s, across in COLUMNS]
    out['loose'] = []
    for heap in loose(M, still, [box for groups in out.values() for group in groups for box in group]):
        near = [np.min([np.hypot(b[0] - flat(q)[0], b[1] - flat(q)[1]) for b in heap]) for q in M.rocks]
        k = int(np.argmin(near))                                        # le bout d'un rocher : qui le contourne doit le savoir
        (out['rock'][k].extend(heap) if near[k] < 4.5 else out['loose'].append(heap))
    return out


def loose(M, still, done):
    """Le reste : ce que l'on voit à hauteur d'homme là où l'on marche à plat (les cornes au bord du plateau, un dossier de
    pierre tombé) et que ni le sol exact ni les boîtes déjà faites n'arrêtent. Une liste de boîtes par tas."""
    gx, gz = fine_points()
    ground = exact_ground(M, still)
    wide, deep = int((WIDE - 1) * STEP / BIT), int((DEEP - 1) * STEP / BIT)
    x, z = X0 + (np.arange(wide) + 0.5) * BIT, Z0 + (np.arange(deep) + 0.5) * BIT
    x, z = np.meshgrid(x, z)
    under = lambda px, pz: ndimage.map_coordinates(ground, [(pz - Z0) / STEP, (px - X0) / STEP], order=1, mode='nearest')
    a = M.t['turn']
    s, across = M.locate(x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a))
    centre = M.out_of((M.court[0], 0.0, M.court[1]))
    flat = (np.hypot(x, z) < BRINK) | (s >= 0) & (np.abs(across) < WALK) | (np.hypot(x - centre[0], z - centre[2]) < COURT)
    points = np.concatenate([p for name, bag in still.items() if name != 'queue' for p in spray(bag, 0.01)])
    points = points[(points[:, 0] > X0) & (points[:, 0] < X0 + (wide - 1) * BIT) & (points[:, 2] > Z0) & (points[:, 2] < Z0 + (deep - 1) * BIT)]
    over = points[:, 1] - under(points[:, 0], points[:, 2])
    points, over = points[(over > 0) & (over < 8.0)], over[(over > 0) & (over < 8.0)]
    i, k = ((points[:, 2] - Z0) / BIT).astype(int), ((points[:, 0] - X0) / BIT).astype(int)
    high = np.zeros((deep, wide))
    np.maximum.at(high, (i, k), over)
    high = ndimage.median_filter(high, 3)
    bank = (high < BANK) & (ndimage.grey_dilation(high, 3) - ndimage.grey_erosion(high, 3) < ABRUPT)
    points, i, k, over = points[over > KNEES], i[over > KNEES], k[over > KNEES], over[over > KNEES]
    body = np.zeros((deep, wide), bool)
    body[i[over < HEAD], k[over < HEAD]] = True
    body &= ~bank                                                       # le dessus plat d'une pierre basse revient : ses bords l'entourent
    body = ndimage.binary_fill_holes(ndimage.binary_closing(body, iterations=2))
    held = np.zeros_like(body)
    for bx, bz, yaw, size, _ in done:
        c, n = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        held |= (np.abs((x - bx) * c - (z - bz) * n) < size[0] / 2) & (np.abs((x - bx) * n + (z - bz) * c) < size[2] / 2)
    heaps, many = ndimage.label(body, np.ones((3, 3)))
    inside = ndimage.distance_transform_edt(body & ~held & flat) * BIT
    floor = under(x, z)
    out = []
    for heap in range(1, many + 1):
        here = heaps == heap
        left = here & flat & (inside > 0)
        while inside[left].max(initial=0) > SHALLOW:                     # par niveaux : un tas peut longer tout le sentier, ou pendre dans le vide
            low = floor[left].max() - LEVEL
            slab = left & (floor >= low - LEVEL)
            left &= ~slab
            low = float(np.median(floor[slab]))
            stands = here & (np.abs(floor - low) <= LEVEL) & (ndimage.distance_transform_edt(~slab) * BIT <= NEAR)
            lumps, count = ndimage.label(stands, np.ones((3, 3)))
            for lump in range(1, count + 1):
                part = lumps == lump
                if inside[part & slab].max(initial=0) <= SHALLOW:
                    continue
                found = [box for box in wrapped(x[part], z[part], held[part], points[part[i, k]], low) if not in_the_way(M, box)]
                if found:                                               # enfoncées d'un niveau : rien dessous, même en pente
                    out.append([[*box[:3], [box[3][0], round(box[3][1] + LEVEL, 2), box[3][2]], round(box[4] - LEVEL, 2)] for box in found])
    return out


def in_the_way(M, box):
    """Sur la corniche, on ne pose rien de plus que ses colonnes, sauf ce qui se dresse du côté du vide : ni ce qui dépasse
    de la paroi, ni une pierre basse où l'on buterait en courant."""
    a = M.t['turn']
    x, z = box[0] * np.cos(a) - box[1] * np.sin(a), box[0] * np.sin(a) + box[1] * np.cos(a)
    s, across = (float(v) for v in M.locate(np.array(x), np.array(z)))
    if s < 0 or abs(across) > WALK + 1.0 or np.hypot(box[0], box[1]) < BRINK or np.hypot(x - M.court[0], z - M.court[1]) < COURT:
        return False
    return across < VOID or box[3][1] < 0.9 or any(np.hypot(s - c, across - side) < 4.0 for c, side in COLUMNS)


def wrapped(x, z, held, points, low, most=7):
    """Des boîtes de n'importe quel cap, toutes dans ce tas de cases, jusqu'à ce qu'il n'en dépasse plus grand-chose : à
    chaque fois celle qui couvre le plus de ce qui ne l'est pas encore."""
    at = np.array([(x.min() + x.max()) / 2, (z.min() + z.max()) / 2])
    reach = float(np.hypot(x - at[0], z - at[1]).max()) + 2 * FINE_BIT
    side = int(2 * reach / FINE_BIT) + 1
    cells = {}                                                          # (x, z) -> déjà couverte ?
    for a, b, c in zip(x, z, held):
        cells[round((a - X0) / BIT - 0.5), round((b - Z0) / BIT - 0.5)] = bool(c)
    grid = (np.arange(side) + 0.5) * FINE_BIT - reach
    u, w = np.meshgrid(grid, grid)
    out = []
    views = {}
    for yaw in range(0, 90, 10):
        a = np.radians(yaw)
        px, pz = at[0] + u * np.cos(a) + w * np.sin(a), at[1] - u * np.sin(a) + w * np.cos(a)
        ix, iz = np.floor((px - X0) / BIT).astype(int), np.floor((pz - Z0) / BIT).astype(int)
        full = np.array([[(p, q) in cells for p, q in zip(r, t)] for r, t in zip(ix, iz)])
        fresh = full & ~np.array([[cells.get((p, q), False) for p, q in zip(r, t)] for r, t in zip(ix, iz)])
        views[yaw] = [px, pz, full, fresh]
    while len(out) < most:
        best = None
        for yaw, (px, pz, full, fresh) in views.items():
            found = widest(full, fresh)
            if found and (best is None or found[0] > best[0]):
                best = (*found, yaw)
        if best is None or best[0] * FINE_BIT ** 2 < SCRAP:
            break
        _, i0, k0, i1, k1, yaw = best
        a = np.radians(yaw)
        cu, cw = (k0 + k1) / 2 * FINE_BIT - reach, (i0 + i1) / 2 * FINE_BIT - reach
        bx, bz = at[0] + cu * np.cos(a) + cw * np.sin(a), at[1] - cu * np.sin(a) + cw * np.cos(a)
        size = (k1 - k0) * FINE_BIT, (i1 - i0) * FINE_BIT
        within = lambda qx, qz: (np.abs((qx - bx) * np.cos(a) - (qz - bz) * np.sin(a)) < size[0] / 2) & (np.abs((qx - bx) * np.sin(a) + (qz - bz) * np.cos(a)) < size[1] / 2)
        for view in views.values():
            view[3] &= ~within(view[0], view[1])
        y = points[within(points[:, 0], points[:, 2]), 1] - low
        top = float(np.clip(np.percentile(y, 80), KNEES + 0.2, 6.0)) if len(y) else HEAD
        out.append([round(float(bx), 2), round(float(bz), 2), float(yaw), [round(size[0], 2), round(top, 2), round(size[1], 2)], round(low, 2)])
    return out


def column(M, s, across, shafts):
    """La boîte d'une colonne du sentier, en travers du vent : la même pour les trois montagnes, sauf si celle-ci se
    voit moins haute. shafts : des points semés sur les colonnes."""
    d = M.path(s + 0.2, across) - M.path(s - 0.2, across)
    x, _, z = M.out_of(np.insert(M.path(s, across), 1, 0.0))
    low = float(M.path_y(s) - M.top)
    mine = shafts[np.hypot(shafts[:, 0] - x, shafts[:, 2] - z) < COLUMN[0] / 2, 1] - low
    tall = round(float(np.clip(np.percentile(mine, 98), TALL, COLUMN[1])), 1) if len(mine) else COLUMN[1]
    return [round(float(x), 2), round(float(z), 2), round(float(np.degrees(np.arctan2(d[0], d[1]) + M.t['turn'])) % 360, 1),
            [COLUMN[0], round(tall + SUNK, 2), COLUMN[2]], round(low - SUNK, 2)]


def build(which, survey, images, folder, out):
    k = NAMES[which]
    M = importlib.import_module('montagne_%d' % k).mountain(survey, folder, Peak(survey, which))
    names = list(M.objects)
    fine = [n for n in names if n.startswith(FINE)]
    high = [n for n in names if n in HIGH]
    columns = [n for n in names if n.startswith('colonne')]
    M.shade(cell=0.6, strength=0.55, only=[n for n in names if n not in fine + high + columns])
    M.shade(cell=0.2, strength=0.62, only=fine)
    M.shade(cell=0.2, strength=0.62, only=high)
    for name in columns:                                                # une à la fois : elles sont loin les unes des autres
        M.shade(cell=0.2, strength=0.62, only=[name])
    still, parts, fires = {}, {}, Bag()
    for name, bag in M.objects.items():
        if name in PARTS:
            at, yaw = M.pivots.get(name, ((0.0, M.top, 0.0), 0.0))
            parts[PARTS[name]] = (M.placed(bag, at, yaw), M.out_of(at), yaw + np.degrees(M.t['turn']))
        else:
            still[name] = M.placed(bag)
    loose = Bag()                                                       # ce que les bâtisseurs ont rangé avec le lieu
    loose.lights, loose.halos, loose.pools, loose.flames, loose.smokes = M.lights, M.halos, M.pools, M.flames, M.smokes
    for bag in [M.placed(loose)] + list(still.values()):
        for kind in ('lights', 'halos', 'pools', 'flames', 'smokes'):
            getattr(fires, kind).extend(getattr(bag, kind))
    os.makedirs(out, exist_ok=True)
    save_glb(os.path.join(out, which + '.glb'), still)
    save_glb(os.path.join(out, which + '.parts.glb'), {n: p[0] for n, p in parts.items()})
    np.savez(os.path.join(out, which + '.sol.npz'), ground=exact_ground(M, still).astype(np.float32), cover=cover(still))
    plan = dict(name=which, turn=M.t['turn'], top=M.top, solids=solids(M, still, parts),
                parts={n: dict(at=[round(float(v), 3) for v in p[1]], yaw=round(float(p[2]) % 360, 2), **lights_of(p[0])) for n, p in parts.items()},
                slots=[[round(float(v), 3) for v in M.out_of(s)] for s in M.slots],
                trees=[[t[0], *[round(float(v), 2) for v in M.out_of((t[1], 0, t[2]))[[0, 2]]], round(float(t[3]), 1), round(float(t[4]), 2)] for t in M.plan['trees'] if M.way_out(t[1], t[2]) < 0.05],
                paints=sorted({m for bag in M.objects.values() for m in bag.mats}), **lights_of(fires))
    json.dump(plan, open(os.path.join(out, which + '.json'), 'w'))
    M.report()
    print('  pièces à part :', ' '.join('%s %d' % (n, p[0].triangles()) for n, p in sorted(parts.items())))
    print('  fixe : %d triangles' % sum(b.triangles() for b in still.values()))


if __name__ == '__main__':
    if sys.argv[1] == 'plan':
        import plan_montagne
        plan_montagne.main(*sys.argv[2:])
    else:
        build(*sys.argv[1:])
