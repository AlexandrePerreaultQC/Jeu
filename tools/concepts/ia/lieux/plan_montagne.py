"""Écrit le plan commun des trois montagnes du dragon que lit le jeu (src/world/dragon_layouts.gd), d'après ce qu'en a
bâti jeu_montagne.py.

    python jeu_montagne.py plan <terrain-47.json.gz> <dossier des montagnes> <fichier .gd>

Il laisse aussi dans ce dossier le sol exact de chacune (sol_<nom>.json et .bin), que tools/blender/graver_sol.gd range
dans le jeu (src/world/peak_ground.gd), et ajoute au plan de chacune ce que veut alleger_lieu.py : le terrain dessiné
sous elle et les endroits où l'on marche.
"""
import json
import os

import numpy as np
from scipy import ndimage

from montagne import COLUMN, COLUMNS, COURT, RAMP_HALF
from plans import num, vec, wrap

DUG = 0.9
BLEND = 52.0                     # largeur du raccord au relief de l'île (m)
CORE_COURT, CORE_WAY = 26.0, 7.3   # la placette et son éventail, le sentier : toujours tels quels
OPEN_TOP, OPEN_COURT, OPEN_WAY = 23.0, 15.5, 7.05   # où l'on marche : plateau, placette, demi-largeur du sentier
FOOT = 12.0                      # et au pied de la montagne, jusqu'à tant de mètres d'elle
KINDS = {'escalier': 'hill_dragon', 'glacier': 'mist_dragon', 'orgues': 'aurora_dragon'}
HEAD = '''extends RefCounted
## Plan des trois montagnes du dragon, tiré de leurs modèles. ÉCRIT PAR tools/concepts/ia/lieux/plan_montagne.py : ne pas
## modifier à la main, refaire les modèles (jeu_montagne.py) puis relancer « jeu_montagne.py plan ». Ce qui se règle est
## dans dragon_catalog.gd.
##
## Repère : le milieu du plateau en (0, 0, 0), les axes de l'île avant le quart de tour ; mètres et degrés.
## GRID    : premier point (x0, z0), nombre de points en largeur et en profondeur, tous les 4 m
## HEIGHTS : le relief où l'on marche, en centimètres sous le plateau
## EDGE    : distance (m) à ce que la montagne recouvre ; 0 : le relief est exactement celui du plan
## SUNK    : point -> de combien le terrain dessiné est plus bas (cm), sous les marches et les dalles
## FULL    : les points où l'on ne marche pas ; WAY : la corniche, voir dragon_plan.gd
## COLUMNS : où s'abriter du vent sur la corniche [mètres descendus, écart au milieu] ; COLUMN : largeur, hauteur, épaisseur
## PEAKS   : par montagne, solids : ce qui arrête, déjà dessiné par le modèle, par objet [x, z, cap, taille, bas] ;
##           trees : arbres plantés [sorte, x, z, cap, échelle]

'''


def exact(ground, core, walk):
    """Le sol exact dans les carreaux de l'île que la montagne occupe en entier ; sur leur pourtour, celui de la grille, pour
    qu'ils se rejoignent sans marche ; NONE ailleurs."""
    from jeu_montagne import AROUND as R
    from jeu_montagne import CELL, NONE, fine_points
    ours = np.pad(core[:-1, :-1] & core[1:, :-1] & core[:-1, 1:] & core[1:, 1:], 1)     # un carreau de marge
    ours = ndimage.binary_opening(ours, np.ones((2, 2)))   # chaque carreau tient à un point entouré : c'est lui qu'on perce dans la grille
    gx, gz = fine_points()
    fx, fz = gx / CELL + R, gz / CELL + R
    around = [ours[np.floor(fz + dz).astype(int) + 1, np.floor(fx + dx).astype(int) + 1] for dx in (-1e-3, 1e-3) for dz in (-1e-3, 1e-3)]
    whole, some = np.all(around, 0), np.any(around, 0)
    grid = ndimage.map_coordinates(walk, [fz.ravel(), fx.ravel()], order=1, mode='nearest').reshape(gx.shape)
    assert ours[1:-1, 1:-1][:, :int(gx.min() / CELL) + R].sum() + ours[1:-1, 1:-1][:int(gz.min() / CELL) + R].sum() == 0, 'le sol exact ne va pas assez loin'
    return np.where(whole, ground, np.where(some, grid, NONE))


def main(survey, folder, path):
    from jeu_montagne import AROUND as R
    from jeu_montagne import CELL, NAMES, STEP, WIDE, X0, Z0, Peak
    M = Peak(survey, 'plan')
    M.prepare(DUG)
    n = M.ISLAND_N
    ix = M.i % n - (round(M.t['at'][0] / CELL) + n // 2)
    iz = M.i // n - (round(M.t['at'][1] / CELL) + n // 2)
    inside = (np.abs(ix) <= R) & (np.abs(iz) <= R)

    def grid(v):
        out = np.full((2 * R + 1, 2 * R + 1), np.nan)
        out[iz[inside] + R, ix[inside] + R] = v[inside]
        return out
    walk, sunk = grid(M.walk) - M.top, grid(M.walk - M.h)
    built = {name: np.load(os.path.join(folder, name + '.sol.npz'))['cover'] for name in NAMES}
    x, z = np.meshgrid((np.arange(2 * R + 1) - R) * CELL, (np.arange(2 * R + 1) - R) * CELL)
    a = M.t['turn']
    mx, mz = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
    s, across = M.locate(mx, mz)
    r, d = np.hypot(x, z), np.hypot(mx - M.court[0], mz - M.court[1])
    way = (s >= 0) & (np.abs(across) <= CORE_WAY) & (r > OPEN_TOP)
    # Au pied, le relevé donne déjà la hauteur de la placette sous la corniche : c'est elle que l'on suit.
    low = walk - sunk
    walk = np.where(way & (np.abs(across) <= OPEN_WAY), -np.interp(s, np.arange(len(M.depth)), M.depth), walk)
    sunk = walk - low
    fan = M.way_out(mx, mz)
    full = np.any(list(built.values()), 0)
    full |= ndimage.binary_closing(np.pad(full, 4), iterations=2)[4:-4, 4:-4]
    core = np.zeros(walk.shape, bool)
    for dz in (0, 1):
        for dx in (0, 1):
            core[dz:dz + 2 * R, dx:dx + 2 * R] |= full
    core |= way | (d < COURT + 1.5) | (fan > 0.5) & (d < CORE_COURT) | (r < OPEN_TOP + 5)
    core = ndimage.binary_fill_holes(core)
    edge = ndimage.distance_transform_edt(~core) * CELL
    keep = np.nonzero(edge <= BLEND + CELL)
    z0, z1, x0, x1 = keep[0].min(), keep[0].max(), keep[1].min(), keep[1].max()
    cut = lambda g: g[z0:z1 + 1, x0:x1 + 1]
    assert np.isfinite(cut(walk)).all(), 'le relevé ne va pas assez loin'
    open_ = (r <= OPEN_TOP) | way & (np.abs(across) <= OPEN_WAY) | (d <= OPEN_COURT) | (fan > 0.5)
    shut = core & ~open_
    text = HEAD + 'const GRID := {"x0": %d, "z0": %d, "wide": %d, "deep": %d}\n' % ((x0 - R) * CELL, (z0 - R) * CELL, x1 - x0 + 1, z1 - z0 + 1)
    text += 'const BLEND := %.1f ## largeur du raccord au relief de l\'île (m)\n' % BLEND
    text += 'const COURT := %s ## milieu de la placette\nconst COURT_Y := %s\n' % (vec(*M.out_of((M.court[0], 0, M.court[1]))[[0, 2]]), num(M.court_y - M.top))
    text += 'const WAY := {\n\t"turn0": %.6f, "hand": %.1f, "foot": %.1f,\n\t"depth": [\n%s\n\t],\n\t"turns": [\n%s\n\t],\n}\n' % (
        M.turn0, M.hand, M.foot, wrap((num(v, 3) for v in M.depth), '\t\t'), wrap((num(v, 5) for v in M.turns), '\t\t'))
    text += 'const COLUMNS := [%s]\nconst COLUMN := Vector3(%s)\n' % (', '.join('[%s, %s]' % (num(s), num(a)) for s, a in COLUMNS), ', '.join(num(v) for v in COLUMN))
    text += 'const PEAKS := {\n'
    for name in NAMES:
        p = json.load(open(os.path.join(folder, name + '.json')))
        text += '\t"%s": {\n\t\t"kind": "%s",\n\t\t"solids": {\n' % (name, KINDS[name])
        for kind, groups in p['solids'].items():
            text += '\t\t\t"%s": [\n%s\n\t\t\t],\n' % (kind, '\n'.join('\t\t\t\t[%s],' % ', '.join('[%s, %s, %s, %s, %s]' % (num(b[0]), num(b[1]), num(b[2], 1), vec(*b[3]), num(b[4])) for b in g) for g in groups))
        text += '\t\t},\n\t\t"trees": [%s],\n\t},\n' % ', '.join('["%s", %s, %s, %s, %s]' % (t[0], num(t[1]), num(t[2]), num(t[3], 1), num(t[4])) for t in p['trees'])
    text += '}\n'
    ints = lambda g: wrap(('%d' % v for v in np.round(g).astype(int).ravel()), '\t')
    text += 'const HEIGHTS := [\n%s\n]\n' % ints(cut(walk) * 100)
    text += 'const EDGE := [\n%s\n]\n' % ints(np.minimum(cut(edge), 99))
    low = np.round(cut(sunk) * 100).astype(int).ravel()
    text += 'const SUNK := {\n%s\n}\n' % wrap(('%d: %d' % (k, low[k]) for k in np.flatnonzero(low > 0)), '\t')
    text += 'const FULL := [\n%s\n]\n' % wrap(('%d' % k for k in np.flatnonzero(cut(shut))), '\t')
    open(path, 'w').write(text)
    for name in NAMES:
        fine = exact(np.load(os.path.join(folder, name + '.sol.npz'))['ground'], core, walk)
        (np.round(fine * 128) / 128).astype('<f4').tofile(os.path.join(folder, 'sol_%s.bin' % name))
        json.dump(dict(first=[X0, Z0], step=STEP, wide=WIDE), open(os.path.join(folder, 'sol_%s.json' % name), 'w'))
        print('sol exact %s : %d points sur %d, de %.1f à %.1f m' % (name, (fine > -900).sum(), fine.size, fine[fine > -900].min(), fine.max()))
        path = os.path.join(folder, name + '.json')
        p = json.load(open(path))
        near = open_ | (edge > 0) & (edge <= FOOT)
        p.update(centre=[0, 0], homes=[], core=core.astype(int).ravel().tolist(), walk=np.stack([x, walk, z], -1)[near].round(2).tolist(),
                 grid=dict(x0=-R * CELL, z0=-R * CELL, wide=2 * R + 1, deep=2 * R + 1, h=(walk - sunk).round(2).ravel().tolist()))
        json.dump(p, open(path, 'w'))
    np.savez(os.path.join(folder, 'plan.npz'), core=core, walk=walk, sunk=sunk, shut=shut, edge=edge)
    rim = (edge > 0) & (edge <= 6)
    print('coeur %d points, pleins %d, creux %d ; grille %d x %d ; relief au bord du coeur : %s m sous le plateau' % (
        core.sum(), shut.sum(), (low > 0).sum(), x1 - x0 + 1, z1 - z0 + 1, np.percentile(walk[rim], (0, 25, 50, 75, 100)).round(1)))
