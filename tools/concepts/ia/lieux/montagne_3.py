"""47.3 Les Orgues de l'aurore : une montagne de basalte dont les colonnes montent comme des tuyaux d'orgue.

    python montagne_3.py <terrain-47.json> <images> <sortie> <mailles>
Le sentier est une chaussée de colonnes usées, des cristaux percent la roche et rendent la lumière des
aurores ; en haut, de grandes griffes noires se referment sur une géode où dort l'œuf.
"""
import sys

import numpy as np

from chantier import TILE, UP, Bag, grid, mix, spline, step, sweep, tints, unit
from gardiens import beast
from glacier import basis, burst, egg, glaze, shard
from montagne import COURT, PLATEAU, RAMP_HALF, Mountain
from roche import SNOW, Cliffs, wave

GREEN, TEAL, VIOLET = np.array((0.36, 0.84, 0.60)), np.array((0.36, 0.74, 0.82)), np.array((0.60, 0.44, 0.88))
AURORA = (GREEN, TEAL, VIOLET)
STONE = np.array((0.90, 0.90, 0.92))                  # colonnes
WORN = np.array((0.74, 0.76, 0.82))                   # têtes usées, sous les pas
LIGHTS = {'vert': '58f0a8', 'violet': 'a878ff', 'bleu': '60d0ec'}


def aurora(t):
    """Vert, bleu, violet, selon t (0 à 1)."""
    t = float(np.clip(t, 0, 1)) * 2
    return mix(AURORA[int(t)], AURORA[min(int(t) + 1, 2)], t % 1)


def prism(bag, a, b, r, rng, tint=STONE, mat='basalte', cap='roc', cap_tint=None, taper=1.0, slant=0.10, snow=0.0, spin=None, bevel=0.05, sides=6, rough=0.04):
    """Colonne de basalte de a (pied) à b (tête), hexagone un peu irrégulier, tête cassée en biais."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = basis(b - a)
    L = np.linalg.norm(b - a)
    t = np.arange(sides) * 2 * np.pi / sides + (rng.uniform(0, 1.05) if spin is None else spin)
    k = rng.uniform(1 - rough, 1 + rough, sides)
    ring = np.stack([np.cos(t) * k, np.zeros(sides), np.sin(t) * k], 1)
    tilt = rng.normal(0, slant, 2)
    top = L + (ring[:, 0] * tilt[0] + ring[:, 2] * tilt[1]) * r * taper
    R = [ring * r, ring * r * taper + UP * (top - bevel)[:, None], ring * max(r * taper - bevel, 0.02) + UP * top[:, None]]
    R = [q @ m.T + a for q in R]
    j = np.arange(sides)
    n = (j + 1) % sides
    tone = np.clip(np.asarray(tint, float) * rng.normal(1, 0.08) * (1 + rng.normal(0, 0.02, 3)), 0, 1)
    o = rng.random(2)
    for q in range(sides):                                                                  # chaque face, avec le fil de l'image debout
        P = np.array((R[0][q], R[0][n[q]], R[1][n[q]], R[1][q]))
        wide = np.linalg.norm(P[1] - P[0]) / TILE[mat][1]
        uv = np.array(((0, 0), (0, wide), (L / TILE[mat][0], wide), (L / TILE[mat][0], 0))) + o + (0, q * 0.37)
        N = np.cross(P[1] - P[0], P[3] - P[0])
        f = ((0, 1, 2), (0, 2, 3)) if N @ (P.mean(0) - (a + b) / 2) > 0 else ((0, 2, 1), (0, 3, 2))
        bag.add(mat, P, f, uv, tone * np.array((0.78, 0.78, 1.0, 1.0))[:, None])
    c = np.clip(np.asarray(WORN if cap_tint is None else cap_tint, float) * rng.normal(1, 0.10), 0, 1)
    v = np.vstack([R[1], R[2]])
    f = np.vstack([np.stack([j, n, sides + n], 1), np.stack([j, sides + n, sides + j], 1), [(sides, sides + q, sides + q + 1) for q in range(1, sides - 1)]])
    way = m[:, 1]
    out = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) @ way
    f = np.where((out < 0)[:, None], f[:, ::-1], f)
    bag.boxed(cap, v, f, c, 0.2, rng)
    if snow and way[1] > 0.8:
        q = R[2] + UP * 0.0
        mid = q.mean(0)
        v = np.vstack([q + (q - mid) * 0.02 - UP * 0.05, q + (q - mid) * 0.02 + UP * snow * 0.45, mid + (q - mid) * 0.62 + UP * snow, [mid + UP * snow * 1.12]])
        F = np.vstack([np.concatenate([np.stack([j + e * sides, n + e * sides, n + (e + 1) * sides], 1), np.stack([j + e * sides, n + (e + 1) * sides, j + (e + 1) * sides], 1)]) for e in range(2)]
                      + [np.stack([2 * sides + j, 2 * sides + n, np.full(sides, 3 * sides)], 1)])
        if np.cross(v[F[-1, 1]] - v[F[-1, 0]], v[F[-1, 2]] - v[F[-1, 0]])[1] < 0:
            F = F[:, ::-1]
        bag.add('neige', v, F, v[:, [0, 2]] / TILE['neige'][0], SNOW, smooth=True)
    return bag


def heads(bag, C, place, size, rng, tint, snowy, skirt=0.8, bevel=0.045, tilt=None, gap=0.018, snow=0.09, under=True):
    """Têtes de colonnes serrées : C (n, 2) centres sur une carte plane, place(u, v, k) -> (n, 3) dans le lieu. snowy : lesquelles gardent leur neige."""
    n = len(C)
    if not n:
        return bag
    a = np.arange(6) * np.pi / 3 + np.pi / 6
    unit6 = np.stack([np.cos(a), np.sin(a)], 1)
    r = size / np.sqrt(3)
    k = np.arange(n)[:, None].repeat(6, 1)
    inset = np.where(snowy, 0.20, bevel + 0.02)[:, None, None]
    rim = np.where(snowy, r + 0.03, r - gap)[:, None, None]
    outer, inner = C[:, None] + unit6 * rim, C[:, None] + unit6 * (rim - inset)
    lift = np.where(snowy, snow, 0.0)[:, None]
    top = place(inner[..., 0], inner[..., 1], k)
    top[..., 1] += lift
    edge = place(outer[..., 0], outer[..., 1], k)
    edge[..., 1] -= np.where(snowy, 0.03, bevel)[:, None]
    low = edge - UP * skirt
    j = np.arange(6)
    m = (j + 1) % 6
    ring = np.concatenate([np.stack([j, m, 6 + m], 1), np.stack([j, 6 + m, 6 + j], 1)])
    cap = np.array([(6, 6 + q, 7 + q) for q in range(1, 5)])
    tone = np.clip(np.asarray(tint, float) * rng.normal(1, 0.11, (n, 1)) * (1 + rng.normal(0, 0.02, (n, 3))), 0, 1)
    for which, mat in ((~snowy, 'roc'), (snowy, 'neige')):
        K = np.nonzero(which)[0]
        if len(K) == 0:
            continue
        v = np.concatenate([edge[K], top[K]], 1).reshape(-1, 3)
        f = (np.vstack([ring, cap])[None] + (np.arange(len(K)) * 12)[:, None, None]).reshape(-1, 3)
        up = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, 1]
        if up.sum() < 0:
            f = f[:, ::-1]
        c = np.repeat(tone[K], 12, 0) * np.tile(np.repeat((0.62, 1.0), 6), len(K))[:, None] if mat == 'roc' else np.tile(np.repeat(((0.86,), (1.0,)), 6, 0) * SNOW, (len(K), 1))
        bag.boxed(mat, v, f, np.clip(c, 0, 1), 0.75 if mat == 'neige' else 0.35, rng)
    if under:
        v = np.concatenate([low, edge], 1).reshape(-1, 3)
        f = (ring[None] + (np.arange(n) * 12)[:, None, None]).reshape(-1, 3)
        mid = np.repeat(edge.mean(1), 12, 0)
        out = np.einsum('ij,ij->i', np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), v[f[:, 0]] - mid[f[:, 0]])
        f = np.where((out < 0)[:, None], f[:, ::-1], f)
        s = np.tile(np.arange(12) % 6, n)
        uv = np.stack([v[:, 1] / TILE['basalte'][0], s * r / TILE['basalte'][1]], 1)
        bag.add('basalte', v, f, uv, np.repeat(tone, 12, 0) * np.tile(np.repeat((0.40, 0.95), 6), n)[:, None])
    return bag


def honeycomb(u0, u1, v0, v1, size):
    """Centres d'un pavage d'hexagones de largeur size."""
    a, b = np.arange(u0, u1, size), np.arange(v0, v1, size * np.sqrt(3) / 2)
    U, V = np.meshgrid(a, b)
    U = U + size / 2 * (np.arange(len(b)) % 2)[:, None]
    return np.stack([U.ravel(), V.ravel()], 1)


def causeway(M, rng, size=1.16, lean=0.55):
    """La chaussée : des têtes de colonnes en gradins, penchées dans le sens de la pente ; la neige gagne en montant."""
    C = honeycomb(-RAMP_HALF - 0.2, RAMP_HALF + 0.3, 0.4, M.foot + 0.2, size)[:, ::-1]                # (s, across)
    C = C[np.abs(C[:, 1]) < RAMP_HALF + 0.35]
    base = M.path_y(C[:, 0]) + rng.uniform(-0.05, 0.09, len(C))
    xz = M.path(C[:, 0], C[:, 1])
    cold = step(88, 142, base) * 1.25 - 0.22
    veil = 0.5 + 0.62 * wave(np.stack([xz[:, 0], 0 * base, xz[:, 1]], 1), 7.0, 21) - 0.25 * (np.abs(C[:, 1]) < 3) + 0.30 * (C[:, 1] < -5.2)
    snowy = veil < cold

    def place(s, a, k):
        p = M.path(s, a)
        y = base[k] + lean * (M.path_y(s) - M.path_y(C[k, 0]))
        return np.stack([p[..., 0], y, p[..., 1]], -1)
    for part in range(8):                                                                             # par tronçons : huit lampes au plus chacun
        w = (C[:, 0] // 19.2).astype(int) == part
        idx = np.nonzero(w)[0]
        worn = WORN * mix(0.86, 1.10, step(5, 1, np.abs(C[idx, 1])))[:, None]
        heads(M.objects.setdefault('chaussee_%d' % part, Bag()), C[idx], lambda s, a, k: place(s, a, idx[k]), size, rng, worn, snowy[idx], 0.95)


def crystals(M, cliffs, rng):
    """Veines de cristaux : au pied des parois du sentier, et sur les épaules de la falaise."""
    for k, s in enumerate(np.arange(9, 146, 7.4)):
        s = s + rng.uniform(-1.5, 1.5)
        for side in ((-1, 1) if 74 < s < 98 else (-1,)):
            if rng.random() < 0.16:
                continue
            p, o = M.path(s, side * 6.9), M.out(s) * -side
            at = np.array((p[0], M.path_y(s) - 0.15, p[1]))
            tone = aurora(rng.uniform(0, 1))
            b = Bag()
            burst(b, 'cristal', at, rng.uniform(0.9, 2.3), rng, int(rng.integers(5, 9)), tone, unit((o[0] * 0.55, 1, o[1] * 0.55)), 0.85)
            b.halos.append([*(at + UP * 0.8 + np.array((o[0], 0, o[1])) * 0.6), hexa(tone), rng.uniform(1.6, 2.6)])
            M.objects.setdefault('cristaux_%d' % (s // 25), Bag()).merge(b)
    top = np.nonzero(cliffs.rock & (np.linalg.norm(cliffs.p, axis=1) < 62) & ~cliffs.lip & (cliffs.h < 150))[0]
    free = [i for i in top if min(cliffs.h[i] - cliffs.h[j] for j, _, _ in cliffs.near[i] if cliffs.rock[j]) < -3.5]          # au pied d'une colonne plus haute
    used = []
    for i in rng.permutation(free):
        p = np.array((cliffs.p[i, 0], cliffs.h[i], cliffs.p[i, 1]))
        if any(np.linalg.norm(p - q) < 7.5 for q in used):
            continue
        used.append(p)
        o = unit((p[0], 0, p[2]))
        tone = aurora(0.5 + 0.5 * np.sin(p[1] * 0.075 + np.arctan2(p[2], p[0]) * 2))
        b = Bag()
        big = rng.uniform(1.8, 4.2)
        burst(b, 'cristal', p - UP * 0.2 + o * 0.5, big, rng, int(rng.integers(5, 8)), tone, unit(o * 0.6 + UP), 0.8)
        b.halos.append([*(p + UP * big * 0.4 + o * 1.4), hexa(tone), big * 1.25])
        M.objects.setdefault('veines_%d' % int((np.arctan2(p[2], p[0]) + np.pi) * 0.95), Bag()).merge(b)
        if len(used) > 34:
            break
    vein(M, cliffs, rng, [(-9, 23), (-16, 29), (-17, 36), (-25, 40), (-27, 47)], (6.2, 3.6), 'grande_veine')
    vein(M, cliffs, rng, [(-60, 22), (-61, 30), (-59, 35)], (3.8, 2.6), 'veine_tour')
    vein(M, cliffs, rng, [(-2, 47), (1, 55), (7, 59)], (3.4, 2.2), 'veine_placette')


def vein(M, cliffs, rng, line, big, name):
    """Une fracture de cristal : de grandes gerbes serrées qui descendent la falaise de colonne en colonne."""
    p = spline([(x, 0, z) for x, z in line], 60)[:, (0, 2)]
    d = np.linalg.norm(cliffs.p[:, None] - p[None], axis=2)
    pick = [i for i in np.nonzero(cliffs.rock & (d.min(1) < cliffs.size * 0.62))[0]]
    b = Bag()
    for i in sorted(pick, key=lambda i: d[i].argmin()):
        t = d[i].argmin() / 59
        q = np.array((cliffs.p[i, 0], cliffs.h[i] - 0.25, cliffs.p[i, 1]))
        o = unit((q[0], 0, q[2]))
        size = mix(big[0], big[1], t) * rng.uniform(0.72, 1.15)
        tone = aurora(np.clip(1 - t + rng.uniform(-0.12, 0.12), 0, 1))
        burst(b, 'cristal', q + o * 0.3, size, rng, int(rng.integers(6, 9)), tone, unit(o * 0.75 + UP), 0.75, thin=0.125)
        b.halos.append([*(q + UP * size * 0.35 + o * 1.6), hexa(tone), size * 1.05])
        if len(b.halos) % 5 == 3:
            M.lights.append([*(q + UP * 2.4 + o * 4.2), hexa(tone), 17.0, 2.6])
    M.objects[name] = b
    print('  %s : %d gerbes' % (name, len(pick)))


def hexa(tone, k=1.0):
    return '%02x%02x%02x' % tuple(int(np.clip(v * 255 * k, 0, 255)) for v in np.asarray(tone) / max(np.max(tone), 1e-6))


def court(M, rng, g):
    """Placette pavée de têtes de colonnes ; des filets de lumière mènent des trois gardiens à la porte."""
    size = 1.30
    C = honeycomb(-COURT - 3, COURT + 3, -COURT - 3, COURT + 3, size)
    P = C + M.court
    s, a = M.locate(P[:, 0], P[:, 1])
    d = np.linalg.norm(C, axis=1)
    open_ = (P[:, 0] < -6) & (P[:, 1] > 73)                                                     # vers l'ouest, la chaussée se perd dans l'herbe
    keep = ((d < COURT + 0.1) | (open_ & (d < COURT + 3) & (rng.random(len(C)) < 0.45))) & ~((s >= 0) & (s < 152.6) & (np.abs(a) < RAMP_HALF + 0.3))
    keep &= ~(open_ & (d > COURT - 2.2) & (rng.random(len(C)) < 0.30))
    C, P, d = C[keep], P[keep], d[keep]
    y = np.maximum(M.court_y - 0.04, M.ground(P[:, 0], P[:, 1])) + rng.uniform(0.03, 0.12, len(P))
    way = np.full(len(P), 9.0)
    for k, q in enumerate(M.statues + [M.stele]):                                               # chemins des échos
        e = M.gate + unit(M.court - M.gate) * 4.2
        mid = M.court * 0.5 + (q + e) * 0.25
        line = spline([(q[0], 0, q[1]), (mid[0], 0, mid[1]), (e[0], 0, e[1])], 40)[:, (0, 2)]
        if k < 3:
            way = np.minimum(way, np.linalg.norm(P[:, None] - line[None], axis=2).min(1))
    lit = (way < 0.60) & (np.linalg.norm(P - M.statues[1], axis=1) > 2.2)
    bag = M.objects.setdefault('placette', Bag())
    tone = WORN * (np.where((np.abs(d - 5.6) < 0.7) | (np.abs(d - 11.4) < 0.6), 0.66, 1.0) * np.where(d < 1.2, 0.6, 1.0))[:, None]
    place = lambda idx: lambda u, v, k: np.stack([u + M.court[0], y[idx][k], v + M.court[1]], -1)
    none = lambda idx: np.zeros(len(idx), bool)
    idx = np.nonzero(~lit)[0]
    heads(bag, C[idx], place(idx), size, rng, tone[idx], none(idx), 0.7)
    for i in np.nonzero(lit)[0]:                                                                # un cristal enchâssé dans la tête de la colonne
        prism(bag, (P[i, 0], y[i] - 0.7, P[i, 1]), (P[i, 0], y[i] - 0.02, P[i, 1]), size / np.sqrt(3) - 0.02, rng, STONE, spin=np.pi / 6, rough=0, slant=0)
        tone_i = aurora(np.clip((P[i, 0] - M.gate[0]) / 20, 0, 1))
        j = np.arange(6) * np.pi / 3 + np.pi / 6
        ring = np.stack([P[i, 0] + np.cos(j) * 0.40, np.full(6, y[i] + 0.015), P[i, 1] + np.sin(j) * 0.40], 1)
        v = np.vstack([ring, [[P[i, 0], y[i] + 0.075, P[i, 1]]]])
        f = np.stack([np.arange(6), np.full(6, 6), (np.arange(6) + 1) % 6], 1)
        bag.boxed('cristal', v, f, np.clip(tone_i * 0.9, 0, 1), 0, rng)
    edge = Bag()                                                                                # tronçons de colonnes au bord du vide, vers l'ouest et le sud
    for t in np.arange(0.62, 3.0, 0.115):
        r = COURT + rng.uniform(0.3, 1.4)
        x, z = M.court + r * np.array((np.cos(t + 0.0), np.sin(t + 0.0)))
        if -16 < x < -9 and z > 76 or rng.random() < 0.3:
            continue
        h = rng.uniform(0.3, 1.0) if rng.random() < 0.7 else rng.uniform(1.2, 2.6)
        prism(edge, (x, g(x, z) - 0.6, z), (x + rng.uniform(-0.1, 0.1), g(x, z) + h, z), rng.uniform(0.50, 0.72), rng)
    M.put(edge, 0, 0, y=0, name='bornes')


def pipes(bag, at, yaw, rng, base=0.9, size=0.62, back=(2.4, 5.4), rows=2, arc=1.9):
    """Socle : une colonne basse sous la statue, un buffet d'orgue derrière elle."""
    at = np.asarray(at, float)
    m = np.radians(yaw)
    fwd, side = np.array((np.sin(m), 0, np.cos(m))), np.array((np.cos(m), 0, -np.sin(m)))
    for k in range(7):
        a = k * np.pi / 3
        off = (0 if k == 6 else 1) * size * np.sqrt(3) * (np.cos(a) * side + np.sin(a) * fwd)
        prism(bag, at + off - UP * 0.8, at + off + UP * (base - (0 if k == 6 else rng.uniform(0.02, 0.35))), size, rng, spin=-m, rough=0.01, slant=0.02)
    for row in range(rows):
        n = 7 + 2 * row
        for k in range(n):
            t = (k + 0.5) / n * 2 - 1
            a = np.pi + t * arc
            R = 2.15 + row * 0.95
            p = at + (np.cos(a) * fwd + np.sin(a) * side) * R
            h = mix(back[0], back[1], (1 - abs(t) ** 1.5)) * (0.72 + 0.42 * row) * rng.uniform(0.88, 1.10)
            prism(bag, p - UP * 0.9, p + UP * h, size * rng.uniform(0.80, 1.0), rng, slant=0.25)
    return fwd, side


def guardians(M, rng, g, folder):
    for k, (name, q) in enumerate(zip(('renard', 'corbeau', 'loup'), M.statues)):
        yaw = float(np.degrees(np.arctan2(M.gate[0] - q[0], M.gate[1] - q[1])))
        b = Bag()
        y = g(*q)
        fwd, side = pipes(b, (q[0], y, q[1]), yaw, rng)
        on = k == 1                                                                             # un écho a déjà répondu
        tone = aurora((0.05, 0.5, 0.95)[k])
        body = beast(folder, name, 'roc', (0.98, 0.99, 1.0), (1.0, 1.0, 1.0), (0.52, 0.56, 0.66), mark=np.clip(tone * (1.0 if on else 0.55), 0, 1), size=1.42, seed=k)
        b.merge(body, (q[0], y + 0.88, q[1]), yaw)
        at = np.array((q[0], y, q[1]))
        for s in (-1, 1):
            burst(b, 'cristal', at + side * s * 1.75 + fwd * 0.55 + UP * 0.1, rng.uniform(0.7, 1.15), rng, 6, tone * (1.0 if on else 0.6), unit(side * s * 0.4 + fwd * 0.5 + UP), 0.8)
        if on:
            burst(b, 'cristal', at + UP * 5.3, 0.95, rng, 1, (0.92, 1.0, 0.97), UP, 0.0, thin=0.24)
            shard(b, 'cristal', at + UP * 5.32, -UP * 0.5, 0.21, rng, (0.92, 1.0, 0.97), foot=1.0)
            b.halos.append([*(at + UP * 5.5), LIGHTS['bleu'], 2.4])
        M.objects['gardien_%s' % name] = b
        M.lights.append([*(at + fwd * 2.4 + UP * 2.6), (LIGHTS['vert'], LIGHTS['bleu'], LIGHTS['violet'])[k], 9.0, 2.6 if on else 1.5])
        M.pools.append([*(at + fwd * 1.9 + UP * 1.0), hexa(tone), 3.6, 0.34])


def gate(M, rng, g):
    """La porte : une haie de cristaux en travers de la chaussée, entre deux faisceaux de colonnes qui se penchent."""
    s0 = M.foot - 4.5
    down, out = M.down(s0), M.out(s0)
    D, O = np.array((down[0], 0, down[1])), np.array((out[0], 0, out[1]))
    c = M.path(s0)
    base = np.array((c[0], float(M.path_y(s0)), c[1]))
    b = Bag()
    for row, (n, high) in enumerate(((9, 8.6), (8, 6.4), (10, 3.4))):
        for k in range(n):
            t = (k + 0.5) / n * 2 - 1
            p = base + O * t * 6.5 + D * (row * 1.15 - 0.6) - UP * (0.8 + 0.72 * row)
            lean = -t * 0.34 + rng.uniform(-0.22, 0.22)
            h = high * (0.74 + 0.30 * (1 - t * t)) * rng.uniform(0.82, 1.12)
            tone = np.clip(aurora((t + 1) / 2 + rng.uniform(-0.14, 0.14)) * rng.uniform(0.85, 1.1), 0, 1)
            shard(b, 'cristal', p, unit(O * lean + UP + D * rng.uniform(-0.06, 0.12)) * h, h * 0.098 * rng.uniform(0.85, 1.2), rng, tone, tip=0.24)
    for t in (-0.7, 0, 0.7):
        b.halos.append([*(base + O * t * 6 + UP * 3.4 + D * 1.2), hexa(aurora((t + 1) / 2)), 4.6])
    M.objects['porte'] = b
    for t, col in ((-0.62, 'vert'), (0.62, 'violet')):
        M.lights.append([*(base + O * t * 6.5 + D * 3.6 + UP * 2.4), LIGHTS[col], 13.0, 3.0])
    M.pools.append([*(base + D * 5.0 + UP * 0.3), LIGHTS['bleu'], 7.0, 0.30])
    b = Bag()
    for side in (-1, 1):                                                                        # les deux faisceaux
        for k in range(15 if side < 0 else 8):                                                 # côté vide, on doit pouvoir passer
            a = k * 2.39996
            r = 0.72 * np.sqrt(k)
            p = base + O * side * ((8.6 if side < 0 else 8.1) + 0.8 * r * np.cos(a)) + D * (r * np.sin(a) - (0 if side < 0 else 0.8))
            foot = np.array((p[0], min(g(p[0], p[2]), base[1]) - 1.2, p[2]))
            h = (15.5 - 2.55 * r) * rng.uniform(0.84, 1.08)
            tip = np.array((p[0], base[1] + h, p[2])) - O * side * (0.22 * h * 0.6)
            prism(b, foot, tip, rng.uniform(0.56, 0.72), rng, slant=0.35, snow=0.0)
        q = base + O * side * 7.4 + D * 2.2
        burst(b, 'cristal', (q[0], g(q[0], q[2]) - 0.1, q[2]), 2.1, rng, 8, aurora((side + 1) / 2), unit(D * 0.5 - O * side * 0.4 + UP), 0.8)
    M.objects['faisceaux'] = b


def stele(M, rng, g, folder):
    """La stèle dit l'ordre des échos : trois petites bêtes, et sous chacune un, deux ou trois points de lumière."""
    x, z = M.stele
    y = g(x, z)
    yaw = float(np.degrees(np.arctan2(M.court[0] - x, M.court[1] - z)))
    b = Bag()
    for k, (dx, dz, h, r) in enumerate(((0, -0.35, 5.4, 1.28), (-1.75, -0.55, 3.7, 0.86), (1.72, -0.60, 4.3, 0.86), (-0.95, -1.75, 2.7, 0.80), (0.9, -1.8, 3.2, 0.80), (-2.9, 0.0, 1.5, 0.62), (2.85, -0.1, 1.9, 0.62))):
        prism(b, (dx, -0.8, dz), (dx * 1.02, h, dz - 0.10), r, rng, spin=np.pi / 6, slant=0.32 if k else 0.05, rough=0.015)
    face = -0.35 + 1.28 * np.cos(np.pi / 6) + 0.012
    ink = lambda pts, w, tone: line(b, np.array([(p[0], p[1], face) for p in pts]), w, tone)
    ink(spiral((0, 4.15), 0.55, 2.2), 0.055, GREEN)
    for s in (-1, 1):
        ink([(s * 0.10, 3.52), (s * 0.50, 3.10), (s * 0.50, 2.25), (s * 0.18, 1.85)], 0.045, TEAL)
    ink([(-0.42, 1.55), (0.0, 1.32), (0.42, 1.55)], 0.045, VIOLET)
    for k, name in enumerate(('corbeau', 'renard', 'loup')):
        px = (k - 1) * 1.38
        prism(b, (px, -0.6, 1.62 - 0.12 * (k == 1)), (px, 0.82, 1.62 - 0.12 * (k == 1)), 0.62, rng, spin=np.pi / 6, slant=0, rough=0.01)
        b.merge(beast(folder, name, 'roc', (0.98, 0.99, 1.0), (1, 1, 1), (0.52, 0.56, 0.66), mark=TEAL * 0.9, size=0.42, seed=k), (px, 0.82, 1.60 - 0.12 * (k == 1)))
        zf = 1.62 - 0.12 * (k == 1) + 0.62 * np.cos(np.pi / 6) + 0.012
        for q in range(k + 1):
            dot = np.array((px + (q - k / 2) * 0.24, 0.50, zf))
            v = np.vstack([dot + np.stack([np.cos(np.arange(6) * np.pi / 3), np.sin(np.arange(6) * np.pi / 3), np.zeros(6)], 1) * 0.078, [dot + (0, 0, 0.05)]])
            b.boxed('cristal', v, np.stack([np.arange(6), (np.arange(6) + 1) % 6, np.full(6, 6)], 1), np.clip(GREEN * 1.15, 0, 1), 0, rng)
    b.halos.append([0, 2.6, face + 0.7, LIGHTS['bleu'], 2.0])
    M.put(b, x, z, yaw, y=y, name='stele')
    f = unit((M.court[0] - x, 0, M.court[1] - z))
    M.lights.append([x + f[0] * 2.9, y + 2.4, z + f[2] * 2.9, LIGHTS['bleu'], 7.5, 1.7])


def spiral(c, r, turns, n=34):
    a = np.linspace(0, 2 * np.pi * turns, n)
    k = np.linspace(0.08, 1, n) * r
    return np.stack([c[0] + np.sin(a) * k, c[1] + np.cos(a) * k], 1)


def line(bag, p, w, tone, mat='cristal'):
    """Filet de lumière incrusté dans une face tournée vers +z."""
    p = np.asarray(p, float)
    d = unit(np.gradient(p, axis=0))
    side = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1) * w / 2
    v = np.stack([p - side, p + side], 1).reshape(-1, 3)
    o = np.arange(len(p) - 1) * 2
    f = np.concatenate([np.stack([o, o + 2, o + 1], 1), np.stack([o + 1, o + 2, o + 3], 1)])
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])[2] < 0:
        f = f[:, ::-1]
    return bag.add(mat, v, f, v[:, :2], np.clip(tone, 0, 1), np.tile((0.0, 0, 1), (len(v), 1)))


def claw(bag, foot, tip, r, rng, bend=0.22, tint=STONE):
    """Griffe : une colonne courbe qui s'effile."""
    foot, tip = np.asarray(foot, float), np.asarray(tip, float)
    mid = (foot + tip) / 2 + unit(np.cross(np.cross(tip - foot, UP), tip - foot)) * -np.linalg.norm(tip - foot) * bend * 0.5
    p = spline([foot, mid, tip], 9)
    a = -np.arange(6) * np.pi / 3
    k = np.array((1, 0.96, 0.90, 0.82, 0.73, 0.62, 0.49, 0.33, 0.10))
    sect = np.stack([np.cos(a), np.sin(a)], 1) * r * rng.uniform(0.93, 1.07, (6, 1))
    return sweep(bag, 'basalte', p, sect, None, np.clip(np.asarray(tint) * rng.normal(1, 0.08), 0, 1), rng, flat=True, scale=np.stack([k, k], 1))


def summit(M, rng, g):
    top = M.top
    gap = np.arctan2(*M.out(0.0)[::-1])                                                        # le sentier débouche ici
    crown = Bag()
    turns = [gap + t for t in np.linspace(0.42, 2 * np.pi - 0.42, 13)]
    for k, a in enumerate(turns):
        d, side = np.array((np.cos(a), 0, np.sin(a))), np.array((-np.sin(a), 0, np.cos(a)))
        big = 1.0 if k % 2 == 0 else 0.66
        for q, (off, share) in enumerate(((0.0, 1.0), (1.25, 0.70), (-1.2, 0.60), (0.55, 0.44), (-2.2, 0.34), (2.3, 0.38))):
            if q > 3 and big < 1:
                continue
            H = 25.0 * big * share * rng.uniform(0.90, 1.10)
            foot = d * (25.6 + rng.uniform(-0.4, 0.8) + 0.4 * (q % 2)) + side * off * 1.35
            tip = d * (25.6 - 0.50 * H + rng.uniform(-0.6, 0.6)) + side * (off * 1.5 + rng.uniform(-0.8, 0.8))
            claw(crown, foot + UP * (top - 2.4), tip + UP * (top + H), 1.62 * (0.50 + 0.50 * share) * (0.75 + 0.25 * big), rng, 0.34 + rng.uniform(-0.05, 0.08))
        tone = aurora(0.5 + 0.5 * np.sin(a * 2.0))
        p = d * 23.7 + UP * (top - 0.1)
        burst(crown, 'cristal', p, rng.uniform(1.4, 2.8) * (0.7 + 0.3 * big), rng, 8, tone, unit(-d * 0.55 + UP), 0.85)
        crown.halos.append([*(p - d * 0.6 + UP * 1.1), hexa(tone), 2.6])
        if k % 3 == 1:
            M.lights.append([*(p - d * 2.2 + UP * 2.0), hexa(tone), 11.0, 1.9])
        M.pools.append([*(p - d * 1.8 + UP * 1.0), hexa(tone), 4.2, 0.24])
    M.objects['couronne'] = crown
    floor = Bag()                                                                              # la neige soufflée découvre les têtes des colonnes
    size = 1.5
    C = honeycomb(-PLATEAU, PLATEAU, -PLATEAU, PLATEAU, size)
    r = np.linalg.norm(C, axis=1)
    w = wave(np.stack([C[:, 0], 0 * r, C[:, 1]], 1), 9.0, 5) + 0.9 * step(8, 2.5, r) + 0.45 * step(17.5, 22, r)
    keep = (r < PLATEAU - 0.4) & (w > 0.28) & (r > 1.8)
    C, r = C[keep], r[keep]
    y = M.ground(C[:, 0], C[:, 1]) + rng.uniform(0.02, 0.10, len(C))
    heads(floor, C, lambda u, v, k: np.stack([u, y[k], v], -1), size, rng, WORN * 1.05, rng.random(len(C)) < 0.12, 0.3, under=False)
    M.objects['dalles_sommet'] = floor
    rocks = Bag()
    for q in M.rocks:                                                                          # six bouquets de colonnes où s'abriter du souffle
        y0 = g(*q)
        for k in range(10):
            a, r = k * 2.39996, 0.60 * np.sqrt(k)
            h = (3.7 - 0.95 * r) * rng.uniform(0.74, 1.10)
            x, z = q[0] + r * np.cos(a), q[1] + r * np.sin(a)
            prism(rocks, (x, y0 - 0.5, z), (x + 0.04 * np.cos(a) * h, y0 + h, z + 0.04 * np.sin(a) * h), rng.uniform(0.50, 0.62), rng, slant=0.22, snow=0.13)
        a = np.arctan2(-q[1], -q[0]) + rng.uniform(-0.8, 0.8)
        d = np.array((np.cos(a), 0, np.sin(a)))
        tone = aurora(rng.random())
        burst(rocks, 'cristal', np.array((q[0], y0 - 0.05, q[1])) + d * 1.95, rng.uniform(0.7, 1.3), rng, 6, tone, unit(d * 0.6 + UP), 0.8)
        rocks.halos.append([*(np.array((q[0], y0 + 0.6, q[1])) + d * 2.4), hexa(tone), 1.6])
    M.objects['bouquets'] = rocks
    geode(M, rng, top)


def geode(M, rng, top):
    """Le nid : une géode ouverte, tapissée de cristaux tournés vers l'œuf."""
    b = Bag()
    n, m = 30, 9
    a = np.linspace(0, 2 * np.pi, n + 1)
    lip = 1.05 + 0.75 * np.sin(a + 2.39) + 0.20 * np.sin(a * 3 + 1) + 0.13 * np.sin(a * 7 + 2)       # bord haut derrière, bas devant
    lip = np.clip(lip, 0.30, 2.4)
    for shell, mat, tone, R in ((1, 'roc', (0.78, 0.80, 0.88), 2.75), (0, 'cristal', VIOLET * 0.50, 2.42)):
        t = np.linspace(0, 1, m)
        h = -0.35 + (lip[:, None] + 0.35) * t[None]
        w = R * np.sqrt(np.clip(1 - ((h - 0.35) / 2.7) ** 2, 0.05, 1)) * (1 + 0.035 * np.sin(a[:, None] * 5 + h * 2) + 0.02 * np.sin(a[:, None] * 11 - h * 3))
        P = np.stack([np.cos(a)[:, None] * w, h, np.sin(a)[:, None] * w], -1)
        e1, e2 = np.gradient(P, axis=0), np.gradient(P, axis=1)
        N = unit(np.cross(e2, e1))
        sign = 1 if shell else -1
        N = N * np.where((N * P * (1, 0, 1)).sum(-1).mean() * sign < 0, -1, 1)
        flip = np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), N[0, 0]) < 0
        c = np.asarray(tone, float) * (0.85 + 0.30 * rng.random((n + 1, m, 1)))
        c[-1] = c[0]
        grid(b, mat, P, np.stack([np.broadcast_to(a[:, None] * R / TILE[mat][0], h.shape), h / TILE[mat][1]], -1), np.clip(c, 0, 1), N, flip)
        if shell:
            rim = P[:, -1]
        else:
            P2 = np.stack([rim, P[:, -1]], 1)                                                    # la tranche
            N2 = np.broadcast_to(UP, P2.shape)
            flip = np.cross(P2[0, 1] - P2[0, 0], P2[1, 0] - P2[0, 0])[1] < 0
            grid(b, 'cristal', P2, np.stack([np.broadcast_to(a[:, None], P2.shape[:2]), np.broadcast_to((0.0, 0.3), P2.shape[:2])], -1), np.broadcast_to(VIOLET * 0.9, P2.shape), N2, flip)
    for k in range(74):
        q, h = rng.uniform(0, 2 * np.pi), rng.random()
        L = float(np.interp(q, a, lip))
        y = -0.1 + (L - 0.05) * h
        w = 2.42 * np.sqrt(max(1 - ((y - 0.35) / 2.7) ** 2, 0.05))
        p = np.array((np.cos(q) * w, y, np.sin(q) * w))
        d = unit(-p * (1, 0, 1) + UP * (0.55 + 0.9 * h) * 1.4 + rng.normal(0, 0.35, 3))
        long = rng.uniform(0.45, 1.0) * (0.8 + 0.8 * h)
        shard(b, 'cristal', p - d * 0.08, d * long, long * 0.17, rng, np.clip(mix(VIOLET, TEAL, rng.random() * 0.75) * rng.uniform(0.75, 1.15), 0, 1))
    for k in range(16):                                                                            # éclats autour
        q = rng.uniform(0, 2 * np.pi)
        p = np.array((np.cos(q), 0, np.sin(q))) * rng.uniform(2.9, 3.9)
        if rng.random() < 0.5:
            burst(b, 'cristal', p, rng.uniform(0.3, 0.75), rng, 4, aurora(rng.random()), unit(p * 0.25 + UP), 0.7)
        else:
            prism(b, p - UP * 0.3, p + UP * rng.uniform(0.15, 0.55), rng.uniform(0.25, 0.42), rng)
    egg(b, (0, 0.10, 0), 2.25, (0.50, 0.92, 0.88), rng, (0.80, 0.86, 0.98), 'roc')
    b.halos.append([0, 1.5, 0, LIGHTS['violet'], 3.6])
    M.put(b, 0, 0, 0, y=top, name='nid')
    M.lights.append([0, top + 2.9, 0, 'b088ff', 12.0, 3.2])
    M.pools.append([0, top + 0.5, 0, LIGHTS['violet'], 6.5, 0.34])


def mountain(survey, folder):
    M = Mountain(survey, 'montagne-3')
    M.widen()
    M.dig(0.9)
    M.pave()
    g = lambda x, z: float(M.floor(x, z))
    rng = np.random.default_rng(473)

    def veined(tone, c, top, rng):
        return tone * mix(1.0, 0.86 + 0.28 * (0.5 + 0.5 * wave(np.array([[c[0], top, c[1]]]), 24.0, 8)[0]), 1.0)
    cliffs = Cliffs(M, 2.5, 1, hexes=True, clump=9.0)
    cliffs.build(lambda k: M.objects.setdefault('orgues_%d' % k, Bag()), 'basalte', base=STONE, rough=0.0, thick=0.35, bevel=0.07, paint=veined)
    causeway(M, rng)
    crystals(M, cliffs, np.random.default_rng(31))
    court(M, np.random.default_rng(32), g)
    gate(M, np.random.default_rng(33), g)
    guardians(M, np.random.default_rng(34), g, folder)
    stele(M, np.random.default_rng(35), g, folder)
    summit(M, np.random.default_rng(36), g)
    ice = Bag()
    for k, (p, r) in enumerate(M.ice):
        def height(x, z):
            s, a = M.locate(x, z)
            return M.path_y(s) + 0.13
        glaze(ice, p, r, height, np.random.default_rng(50 + k))
    M.objects['verglas'] = ice
    sp = lambda s, a, up: (*M.path(s, a), up)
    at = lambda s, a, up: (float(M.path(s, a)[0]), float(M.path_y(s)) + up, float(M.path(s, a)[1]))
    M.view('haut', (-112, 104, 118), (-6, 104, 14), 48, hour=8.6, cloud=0.25)
    M.view('placette', (-1.5, 70.5, 99.0), (-2.2, 55.5, 72), 60, hour=8.6, cloud=0.25)
    M.view('porte', (3.2, 56.4, 77.8), (-12, 61.6, 71.8), 66, hour=8.6, cloud=0.25)
    M.view('gardiens', (-4.5, 55.7, 78.0), (6.4, 56.9, 76.4), 58, hour=8.6, cloud=0.25)
    M.view('montee', at(101, 1.5, 1.9), at(66, -1.5, 4.5), 66, hour=9.0, cloud=0.25)
    M.view('montee2', at(30, 2.2, 2.2), at(62, 1.5, 1.0), 66, hour=9.0, cloud=0.25)
    M.view('sommet', (-7.2, 153.1, 5.4), (1.0, 153.3, -0.9), 64, hour=9.4, cloud=0.25)
    M.view('nuit', (-112, 104, 118), (-6, 104, 14), 48, hour=22.5, night=1.0)
    M.view('nuit2', (-1.5, 70.5, 99.0), (-2.2, 55.5, 72), 60, hour=22.5, night=1.0)
    M.view('nuit3', (-7.2, 153.1, 5.4), (1.0, 153.3, -0.9), 64, hour=22.5, night=1.0)
    M.view('nuit4', (3.2, 56.4, 77.8), (-12, 61.6, 71.8), 66, hour=22.5, night=1.0)
    M.view('stele', (-1.4, 55.9, 77.6), (-8.4, 56.6, 84.6), 58, hour=13.0, cloud=0.25)
    for h in (10.0, 12.0, 14.0, 17.5):
        M.view('h%d' % h, (-96, 104, 92), (-6, 106, 12), 56, hour=h, cloud=0.25)
    return M


if __name__ == '__main__':
    M = mountain(sys.argv[1], sys.argv[4])
    fine = [k for k in M.objects if k.startswith(('placette', 'bornes', 'porte', 'faisceaux', 'gardien', 'stele'))]
    high = [k for k in M.objects if k in ('couronne', 'dalles_sommet', 'bouquets', 'nid')]
    M.shade(cell=0.6, strength=0.55, only=[k for k in M.objects if k not in fine + high])
    M.shade(cell=0.2, strength=0.62, only=fine)
    M.shade(cell=0.2, strength=0.62, only=high)
    M.write(sys.argv[3], sys.argv[2], dict(dragon=True, radius=100, spare=[[-50, 112, 38]]))
