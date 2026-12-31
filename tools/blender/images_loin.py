"""Le calcul de images_loin.gd : les faces lointaines dont l'image s'étire reprennent celle de la face de près qu'elles
couvrent (même matière, même côté, la plus proche). Les formes ne changent pas.

  python3 images_loin.py <dossier> [--mesure]      (--mesure : dit la part de surface étirée, sans rien écrire)
"""
import glob
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

REACH = 0.5        # m : au-delà, la face de près n'est pas la bonne
FACING = 0.6       # cosinus entre les deux faces
SIDE = 0.5         # m : ce que pèsent deux faces opposées quand on cherche la plus proche
STRETCHED = 0.5    # écart permis entre les deux images, en part de celle de près...
UNSEEN = 0.05      # m : ... et celui qui ne se voit pas de si loin
NOTCHES = 40       # crans d'une image par mètre : deux coins au même cran n'en font qu'un
SMALL = 1e-5       # m² : une face de près plus petite ne sert pas de repère
APART = 0.08       # m : un point de repère tous les tant, sur les faces de près
TRIES = 8          # points de repère essayés


def sides(at, tris):
    a, b, c = (at[tris[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    return n / np.maximum(area, 1e-12)[:, None], area / 2


def ways(at, uv, tris):
    """De combien l'image avance par mètre, dans chaque sens : (faces, 2 sens d'image, 3)."""
    a = at[tris[:, 0]]
    e, f = at[tris[:, 1]] - a, at[tris[:, 2]] - a
    ee, ef, ff = (e * e).sum(1), (e * f).sum(1), (f * f).sum(1)
    turn = np.maximum(ee * ff - ef * ef, 1e-18)[:, None]
    p, q = (e * ff[:, None] - f * ef[:, None]) / turn, (f * ee[:, None] - e * ef[:, None]) / turn
    du, dv = uv[tris[:, 1]] - uv[tris[:, 0]], uv[tris[:, 2]] - uv[tris[:, 0]]
    return p[:, None, :] * du[:, :, None] + q[:, None, :] * dv[:, :, None]


def straighten(path):
    plan, data = json.load(open(path)), open(path[:-5] + '.bin', 'rb').read()
    n, sizes = plan['count'], plan['sizes']
    at = np.frombuffer(data, np.float32, n * 3).reshape(-1, 3).astype(float)
    uv = np.frombuffer(data, np.float32, n * 2, n * 12).reshape(-1, 2).astype(float)
    layer = np.frombuffer(data, np.int32, n, n * 20)
    index = np.split(np.frombuffer(data, np.int32, sum(sizes), n * 24), np.cumsum(sizes)[:-1])
    near = index[0].reshape(-1, 3)
    normal, area = sides(at, near)
    good = area > SMALL
    near, normal, area = near[good], normal[good], area[good]
    maps = ways(at, uv, near)
    many = np.clip(np.ceil(area / APART ** 2), 1, 400).astype(int)
    who, rng = np.repeat(np.arange(len(near)), many), np.random.default_rng(1)
    a, b = np.sqrt(rng.random(len(who))), rng.random(len(who))
    a[many[who] == 1], b[many[who] == 1] = 2 / 3, 0.5
    spots = np.einsum('nk,nkc->nc', np.stack([1 - a, a * (1 - b), a * b], 1), at[near][who])
    trees = {}
    for m in np.setdiff1d(layer[near[:, 0]], plan['laid']):
        mine = np.flatnonzero(layer[near[who, 0]] == m)
        trees[m] = mine, cKDTree(np.concatenate([spots[mine], normal[who[mine]] * SIDE / 2], 1))
    shares, out, added, images, count = [], [], [], [], n
    for far in index[1:]:
        far = far.reshape(-1, 3).copy()
        facing, wide = sides(at, far)
        middle, like = at[far].mean(1), np.full(len(far), -1)
        for m, (mine, tree) in trees.items():
            these = np.flatnonzero((layer[far[:, 0]] == m) & (wide > SMALL))
            if not len(these):
                continue
            gap, k = tree.query(np.concatenate([middle[these], facing[these] * SIDE / 2], 1), min(TRIES, len(mine)))
            gap, k = gap.reshape(len(these), -1), k.reshape(len(these), -1)
            found = who[mine[k]]
            fits = (np.einsum('nkc,nc->nk', normal[found], facing[these]) >= FACING) & (gap < REACH)
            first = fits.argmax(1)
            row = np.arange(len(these))
            like[these] = np.where(fits.any(1), found[row, first], -1)
        t = np.flatnonzero(like >= 0)
        grads, start = maps[like[t]], near[like[t], 0]
        wanted = uv[start][:, None] + np.einsum('nij,nkj->nki', grads, at[far[t]] - at[start][:, None])
        pace = np.linalg.norm(grads, axis=2).max(1)
        now, roll = uv[far[t]], [1, 2, 0]
        off = np.linalg.norm((now[:, roll] - now) - (wanted[:, roll] - wanted), axis=2)
        long = np.linalg.norm(at[far[t]][:, roll] - at[far[t]], axis=2)
        bad = (off > pace[:, None] * np.maximum(STRETCHED * long, UNSEEN)).any(1)
        shares.append(100 * wide[t[bad]].sum() / max(wide.sum(), 1e-9))
        old, image = far[t[bad]].ravel(), wanted[bad].reshape(-1, 2)
        if len(old):
            keys = np.column_stack([old, np.round(image * NOTCHES).astype(np.int64)])
            _, first, turn = np.unique(keys, axis=0, return_index=True, return_inverse=True)
            added.append(old[first])
            images.append(image[first])
            far[t[bad]] = (count + turn.ravel()).reshape(-1, 3)
            count += len(first)
        out.append(far)
    if added and '--mesure' not in sys.argv:
        with open(path[:-5] + '.fait', 'wb') as f:
            for part in (np.array([count - n]), np.concatenate(added), np.concatenate(images).astype(np.float32), *out):
                f.write((part if part.dtype == np.float32 else part.astype(np.int32)).tobytes())
    return '%s : étiré %s %%, sommets %d + %d' % (path.split('/')[-1][:-5], ' '.join('%.0f' % s for s in shares), n, count - n)


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(straighten, sorted(glob.glob(sys.argv[1] + '/*.json'))):
            print(line)
