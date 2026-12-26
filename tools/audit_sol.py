"""Cherche ce qui flotte dans les formes écrites par tools/audit_sol.gd.
python audit_sol.py <dossier> [nombre de cas montrés]

En l'air : un morceau qui ne touche ni le sol, ni un autre morceau relié au sol.
Vide : un morceau posé dont un coin du dessous reste au-dessus du sol (objet sur une pente)."""
import collections, json, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

FOLDER = sys.argv[1]
SHOWN = int(sys.argv[2]) if len(sys.argv) > 2 else 12
TOUCH = 0.06   # m : jeu toléré entre deux morceaux qui se tiennent
GAP = 0.2      # m : jour toléré sous un morceau posé
SQUARE = 4.0   # m : cases où l'on cherche les voisins

info = json.load(open(FOLDER + '/noms.json'))
N, CELL = int(info['n']), info['cell']
HALF = (N - 1) * CELL / 2
H = np.fromfile(FOLDER + '/sol.bin', dtype='<f4').reshape(2, N, N)
RAW = np.fromfile(FOLDER + '/formes.bin', dtype='<f4')


def ground(x, z, H):
    """Le sol tel qu'il est dessiné : deux triangles par case."""
    fx = np.clip((x + HALF) / CELL, 0, N - 1.001); fz = np.clip((z + HALF) / CELL, 0, N - 1.001)
    i, j = fx.astype(int), fz.astype(int); tx, tz = fx - i, fz - j
    a, b, c, d = H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]
    return np.where(tx + tz <= 1, a + (b - a) * tx + (c - a) * tz, d + (c - d) * (1 - tx) + (b - d) * (1 - tz))


def parts(corners):
    """Numéro de morceau de chaque coin : les triangles qui partagent un point."""
    _, ids = np.unique(np.round(corners * 100).astype(np.int64), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3); n = ids.max() + 1
    rows = np.concatenate([ids[:, 0], ids[:, 1]]); cols = np.concatenate([ids[:, 1], ids[:, 2]])
    _, label = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)
    return label[ids.ravel()]


lows, highs, airs, gaps, owners = [], [], [], [], []
at = 0
for k, piece in enumerate(info['pieces']):
    copies, corners = int(piece['copies']), int(piece['corners'])
    moves = RAW[at:at + copies * 12].reshape(copies, 4, 3); at += copies * 12
    shape = RAW[at:at + corners * 3].reshape(corners, 3); at += corners * 3
    label = parts(shape) if copies == 1 else np.zeros(corners, int) # semé : l'objet entier
    order = np.argsort(label, kind='stable'); label = label[order]; shape = shape[order]
    first = np.flatnonzero(np.r_[True, label[1:] != label[:-1]])
    for m in moves:
        p = shape @ m[:3] + m[3]
        above = p[:, 1] - ground(p[:, 0], p[:, 2], H[0])
        roof = p[:, 1] - ground(p[:, 0], p[:, 2], H[1])
        above = np.where(np.abs(roof) < np.abs(above), roof, above)
        low = np.minimum.reduceat(p, first); high = np.maximum.reduceat(p, first)
        size = np.diff(np.r_[first, len(p)])
        sole = p[:, 1] < np.repeat(low[:, 1], size) + 0.05
        lows.append(low); highs.append(high); airs.append(np.minimum.reduceat(above, first))
        gaps.append(np.maximum.reduceat(np.where(sole, above, -9.0), first))
        owners.append(np.full(len(first), k))
low, high = np.concatenate(lows), np.concatenate(highs)
air, gap, owner = np.concatenate(airs), np.concatenate(gaps), np.concatenate(owners)
print(len(low), 'morceaux')

# Voisins qui se touchent, case par case.
box_low, box_high = low - TOUCH / 2, high + TOUCH / 2
a, b = np.floor(box_low[:, [0, 2]] / SQUARE).astype(int), np.floor(box_high[:, [0, 2]] / SQUARE).astype(int)
cells = collections.defaultdict(list)
for n in range(len(low)):
    for x in range(a[n, 0], b[n, 0] + 1):
        for z in range(a[n, 1], b[n, 1] + 1):
            cells[x, z].append(n)
rows, cols = [], []
for members in cells.values():
    m = np.array(members)
    for s in range(0, len(m), 400):
        q = m[s:s + 400]
        hit = np.all((box_low[q, None] <= box_high[None, m]) & (box_low[None, m] <= box_high[q, None]), axis=2)
        i, j = np.nonzero(hit); rows.append(q[i]); cols.append(m[j])
rows, cols = np.concatenate(rows), np.concatenate(cols)
_, group = connected_components(coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(len(low),) * 2), directed=False)
held = np.zeros(group.max() + 1, bool); held[group[air <= 0.05]] = True

names = [p['path'].split('/Ile/')[-1].split('main/')[-1] for p in info['pieces']]
homes = np.array([[c[1], c[3]] for c in info['buildings']]); kinds = [c[0] for c in info['buildings']]


def show(title, chosen, depth):
    print('\n%s : %d' % (title, len(chosen)))
    sorts = collections.defaultdict(list)
    for n in chosen:
        middle = (low[n] + high[n]) / 2
        d = np.hypot(*(homes - middle[[0, 2]]).T); k = d.argmin()
        where = kinds[k] if d[k] < 14 else '-'
        sorts[(where, ''.join(c for c in names[owner[n]] if not c.isdigit())[:46])].append((depth[n], n))
    for key, found in sorted(sorts.items(), key=lambda e: -max(e[1])[0])[:SHOWN * 3]:
        worst, n = max(found)
        print('%5d x  %5.2f m  %-14s %-46s en (%.1f, %.1f, %.1f) taille %s' % (len(found), worst, *key,
              *((low[n] + high[n]) / 2), np.round(high[n] - low[n], 1)))


show('EN L’AIR', np.flatnonzero(~held[group]), air)
show('VIDE DESSOUS', np.flatnonzero((air <= 0.05) & (gap > GAP)), gap)

if '--cas' in sys.argv: # un cas par ligne, pour aller les voir
    for n in sorted(np.flatnonzero((air <= 0.05) & (gap > GAP)), key=lambda n: -gap[n]):
        print('CAS %.2f %s (%.1f, %.1f, %.1f) %s' % (gap[n], names[owner[n]].split('/')[-2], *((low[n] + high[n]) / 2), np.round(high[n] - low[n], 1)))
