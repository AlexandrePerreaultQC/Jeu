"""Coiffes et cheveux des habitants, tout ce qui se pose sur une tête (visage.Head).

Cotes en millimètres dans le repère de la tête : x à droite, y au-dessus des yeux, f devant. Chaque
fonction ajoute ses pièces à la tête de l'Habitant h et rend le volume posé, pour que la suivante
s'y appuie."""
import math

import numpy as np

import opus_atours as K
import maille
import opus_lib as L
import poils as H
import objets as O

F = np.float32


def smooth(a, b, x):
    return L.step(a, b, x)


def around(head, P):
    """(angle autour de la tête : 0 devant, pi derrière, signe du côté ; hauteur y ; rayon), en mm."""
    x, y, f = head.local(P)
    return np.arctan2(x, f + 5.0), y, np.hypot(x, f + 5.0)


def cloth_coords(head):
    """Coordonnées de tissu d'une coiffe : S descend de la fontanelle, V fait le tour (m)."""
    def coords(t):
        x, y, f = head.local(t.P)
        a = np.arctan2(x, f + 5.0)
        top = np.arctan2(np.hypot(x, f + 5.0), y - 10.0)
        return (top * 0.105 * head.scale).astype(F), (a * 0.080 * head.scale).astype(F)
    return coords


def with_coords(t, S, V):
    import opus_peinture as T
    other = T.Texels(**t.__dict__)
    other.S, other.V = np.asarray(S, F), np.asarray(V, F)
    return other


def painted(coords, recipe):
    """Recette d'étoffe (qui lit S et V) pour une pièce sculptée."""
    return lambda t: recipe(with_coords(t, *coords(t)))


def cap_volume(h, line, thick=5.0, soft=5.0, support=None, extra=None, room=0.0):
    """Coiffe serrée : la tête gonflée au-dessus d'une ligne. line(angle) : hauteur du bord (mm)."""
    hd = h.head
    f = support or hd.field

    def mask(P):
        a, y, _ = around(hd, P)
        edge = line(a)
        return smooth(edge - soft * 0.5, edge + soft * 0.5, y)
    k = hd.scale / 1000.0
    lo, hi = (np.array([a[0] for a in f.ax]) - room, np.array([a[-1] for a in f.ax]) + room) if room else (None, None)   # coiffe ample : plus large que la tête
    vol = H.under(f, mask, (lambda P: thick(*around(hd, P)[:2]) * k) if callable(thick) else thick * k, extra=extra, sink=0.006, lo=lo, hi=hi, step=0.0018 * h.step if room else None)
    vol.rim = line                               # hair(hat=...) s'arrête sous ce bord
    return vol


def put(h, field, name, mat, tris, skin=None, keep=None):
    """Ajoute à la tête la partie d'un volume qui dépasse de la peau."""
    skin = skin or h.head.field
    ob = H.exposed(field, name, mat, tris, lambda v: (skin.value(v) < -0.0012) | (np.asarray(keep(v), bool) if keep is not None else False))
    h.pieces['tete'].append(ob)
    return ob


def _opening(hd, X, Y, Z, front, k):
    """Le visage laissé libre par un fichu : un ovale du front au menton."""
    P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
    x, y, f = hd.local(P)
    cy = (front - 128) / 2
    r = np.hypot(x / np.where(y > cy, 60.0, 54.0), (y - cy) / ((front + 128) / 2))
    d = np.maximum((r - 1) * 52, 14 - f)
    return (d * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)


def _slab(hd, X, Y, Z, half):
    """Distance (m) au plan qui aplatit chaque oreille, à half mm du milieu."""
    x, _, _ = hd.local(np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1))
    return ((half - np.abs(x)) * hd.scale / 1000.0).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)


def edge_of(h, vol, x0, y0, n=48, low=30.0, high=100.0, gap=0.0016):
    """Le bord d'une coiffe autour du visage : en partant du milieu (x0, y0 en mm), le premier point
    où elle dépasse la peau. Rend une ligne fermée, qui part du front."""
    hd = h.head
    a = np.arange(n) / n * math.tau
    r = np.arange(low, high, 1.0)
    o = np.array([[hd.at(x0 + q * math.sin(b), y0 + q * math.cos(b) * 1.2, 150) for q in r] for b in a]).reshape(-1, 3)
    w = L.unit(hd.at(0, 0, 0) - hd.at(0, 0, 100))

    def depth(f):
        t = np.arange(0, 0.26, 0.003)
        v = f.value((o[:, None] + w * t[None, :, None]).reshape(-1, 3).astype(F)).reshape(len(o), -1)
        k = np.argmax(v < 0, 1)
        i = np.arange(len(o))
        a_, b_ = v[i, np.maximum(k - 1, 0)], v[i, k]
        return np.where((v < 0).any(1), t[k] - 0.003 + 0.003 * a_ / (a_ - b_ + 1e-9), 9.0)
    skin, cloth = depth(hd.field), depth(vol)
    ahead = ((skin - cloth) > gap).reshape(n, -1) & (cloth.reshape(n, -1) < 1)
    k = np.argmax(ahead, 1)
    ok = ahead.any(1)
    i = np.arange(n) * len(r) + k
    return (o + w * cloth[:, None])[i[ok]]


def scarf(h, mat, front=46.0, side=8.0, back=-46.0, thick=5.0, tris=1500, folds=7, knot='nuque', name='foulard', seed=1, tails=(0.085, 0.030)):
    """Foulard noué. front, side, back : hauteur du bord (mm) ; knot : 'nuque', 'menton', 'front'
    ou None. Plis qui convergent vers le nœud, bord roulé."""
    hd = h.head
    chin = knot == 'menton'

    def line(a):
        c = np.cos(a)
        y = np.where(c > 0, side + (front - side) * np.abs(c) ** 1.4, side + (back - side) * np.abs(c) ** 1.2)
        return y
    if chin:                                     # descend devant les oreilles et passe sous le menton
        def line(a):                              # noqa: F811
            c = np.abs(np.arctan2(np.sin(a), np.cos(a)))
            return np.interp(c, [0, 0.75, 1.05, 1.30, 1.6, math.pi], [front, front - 8, front - 40, -135, -150, -150]).astype(F)
    mass = None
    if chin:                                     # un fichu ample : il ne moule ni l'oreille ni la nuque
        k = hd.scale / 1000.0

        def mass(g):
            g.ell(hd.at(0, 14, -22), np.array([86, 98, 90]) * k, 0.012)
            g.path(hd.pts([(0, -10, -40), (0, -85, -44), (0, -140, -42), (0, -190, -36)]), np.array([82, 74, 80, 99]) * k, 0.020, 20)
            g.path(hd.pts([(66, 8, 14), (60, -58, 20), (30, -112, 44)]), np.array([19, 20, 17]) * k, 0.014, 16, both=True)
            face_ = lambda X, Y, Z: _opening(hd, X, Y, Z, front - 7, k)              # au front, c'est la coiffe qui borde
            g.shape(face_, [a[0] for a in g.ax], [a[-1] for a in g.ax], 0.005, 'cut')
    head = None
    if chin:                                     # l'étoffe est tendue sur l'oreille aplatie
        head = hd.field.copy()
        flat = lambda X, Y, Z: _slab(hd, X, Y, Z, 80.0)
        head.shape(flat, [a[0] for a in head.ax], [a[-1] for a in head.ax], 0.010, 'cut')
    vol = cap_volume(h, line, thick, 5.0, support=head, extra=mass, room=0.024 if chin else 0.0)
    at = {'nuque': (0, back + 6, -96), 'menton': (0, -128, 62), 'front': (0, front - 4, 98), None: (0, 60, -100)}[knot]
    c = hd.at(*at)
    if knot in ('nuque', 'front'):               # il se noue sur l'étoffe, où que le crâne la porte
        d = L.unit(c - hd.at(0, at[1], 0))
        met = vol.cast(c + d * 0.08, -d)
        c = c if met is None else met
    rnd = np.random.default_rng(seed)
    for k in range(folds):
        t = (k + 0.5) / folds * 2 - 1
        if knot == 'nuque':
            pts = [(t * 84, 34 + 42 * (1 - t * t), 40 - 40 * abs(t)), (t * 82, 22 + 50 * (1 - t * t), -30), (t * 38, 8 + 34 * (1 - t * t), -84), (t * 7, back + 10, -98)]
        elif knot == 'front':
            pts = [(t * 60, 60 + 40 * (1 - t * t), -50), (t * 72, 62 + 30 * (1 - t * t), 20), (t * 36, 54 + 10 * (1 - t * t), 76), (t * 7, front, 97)]
        else:
            s = -1 if k % 2 else 1
            r = 4 + 7 * k
            pts = [(s * 40, 92 - r * 0.5, 30 - r), (s * 80, 40 - r * 0.4, 20 - r), (s * 90, -28, 14 - r * 0.8), (s * 62, -100, 42 - r * 0.6)]
        q = vol.line(hd.pts(pts), 26)
        deep = 0.0011 if chin else 0.0030
        vol.stroke(q, (0.0140 if chin else 0.0085) + 0.004 * rnd.random(), deep, deep * 0.6, 0.6 if chin else 0.45, wobble=0.003, seed=seed + k)
    vol.push(lambda P, N: 0.0011 * L.fbm(P, 34, 3, seed + 20))
    if knot:                                     # le nœud, puis deux bouts qui pendent
        d = L.unit(c - hd.at(0, at[1], 0))
        vol.ell(c + d * 0.008, (0.017, 0.014, 0.012), 0.008)
        vol.stroke([c + d * 0.02 + np.array([-0.012, 0.010, 0]), c + d * 0.021, c + d * 0.02 + np.array([0.012, -0.009, 0])], 0.004, 0.0035, 0.001, 0.4)
    if chin:                                     # bas coupé net dans la nuque, bord roulé autour du visage
        k = hd.scale / 1000.0

        def floor(X, Y, Z):
            q = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
            x, y, f = hd.local(q)
            return ((y + 172 - 0.10 * np.abs(x) - 6 * np.sin(x * 0.05 + 1)) * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
        vol.shape(floor, [a[0] for a in vol.ax], [a[-1] for a in vol.ax], 0.004, 'cut')
        rim = edge_of(h, vol, 0.0, (front - 128) / 2)
        rim = K.smooth_line(np.roll(rim, len(rim) // 2, 0)[2:-1], 3)
        bag = L.Kitbag()
        n = vol.normal(rim, 0.006).astype(float)
        L.tube(bag, mat, rim - n * 0.0008, 0.0036, 5)
        h.add('tete', bag, name + '_bord', 80)
    put(h, vol, name, mat, tris)
    if knot and tails:
        bag = L.Kitbag()
        d = L.unit(c - hd.at(0, at[1], 0))
        for s in (-1, 1):
            ln, wd = tails[0] * (1.0 if s > 0 else 0.8), tails[1]
            side_ = np.array([s, 0, 0.0])
            P = [c + d * 0.010, c + d * 0.020 + side_ * 0.016 + [0, -0.010, 0], c + d * 0.022 + side_ * 0.026 + [0, -ln * 0.55, 0], c + d * 0.014 + side_ * 0.030 + [0, -ln, 0]]
            tail(bag, mat, P, np.array([0.35, 0.8, 1.0, 1.05]) * wd, d + side_ * (0.9 if knot == 'nuque' else 0.25), seed + 3 + s)
        h.add('tete', bag, name + '_bouts')
    return vol


def tail(bag, mat, points, widths, up, seed=1, rows=7, thick=0.0022):
    """Bout de tissu ou de ruban : bande souple, vue des deux côtés."""
    P = L.spline(np.asarray(points, float), rows)
    W = np.interp(np.linspace(0, 1, rows), np.linspace(0, 1, len(widths)), widths)
    T, N, B = L.frames(P, np.broadcast_to(np.asarray(up, float), P.shape))
    S = L.arc_length(P)
    wave = np.sin(np.linspace(0, 5, rows) + seed)[:, None]
    cols = [(-0.5, 0.0), (-0.17, 0.10), (0.17, -0.06), (0.5, 0.05)]
    top = np.stack([P + B * (c * W)[:, None] + N * (z * W)[:, None] * (1 + 0.6 * wave) + N * thick / 2 for c, z in cols], 1)
    V = np.array([c for c, _ in cols]) * float(np.mean(widths))
    bag.grid(mat, top, S, V)
    bag.nappe(mat, top - N[:, None] * thick, np.repeat(S[:, None], 4, 1), V)


def brimmed(h, mat, crown, brim, y=44.0, tilt=0.0, center=(0, -6), squash=(0.94, 1.10), wave=None, dent=None, dint=None, under=None, name='chapeau', sides=34, band=None, thick=2.6, fray=0.0, seed=1, roll=0.0, turned=None):
    """Chapeau à bord, tourné puis déformé. crown : [(rayon, hauteur)...] du sommet au bas de la
    calotte (mm) ; brim : [(rayon, hauteur)...] de la calotte au bord ; wave(angle, part) : hauteur
    en plus (mm) ; dent(angle, y) : creux du dessus de la calotte ; dint(angle, y) : creux de son
    côté (mm) ; turned(angle) : de combien le bord se relève contre la calotte (radians) ; under :
    matière du dessous ; band : (matière, hauteur mm).
    S descend du sommet au bord, V fait le tour (m)."""
    hd = h.head
    rnd = np.random.default_rng(seed)
    a = np.arange(sides) / sides * math.tau
    ct, st = math.cos(tilt), math.sin(tilt)
    cr, sr = math.cos(roll), math.sin(roll)
    r0, z0 = crown[-1]
    up = np.asarray(turned(a), float) if turned is not None else np.zeros(sides)

    def ringed(r, z, part, inward=0.0):
        rr = np.full(sides, r - inward, float)
        zz = np.full(sides, z, float)
        if part > 0 and wave is not None:
            zz = zz + wave(a, part)
        if part > 0 and fray:
            rr = rr + fray * part * part * np.convolve(np.tile(jag, 3), np.ones(3) / 3, 'same')[sides:2 * sides]
        if part <= 0 and dent is not None:                                   # au centre, le creux est le même tout autour
            q = np.asarray(dent(a, z), float)
            zz = zz + q.mean() + (q - q.mean()) * min(r / 45.0, 1.0)
        if part <= 0 and dint is not None and r > 1:
            rr = rr - np.asarray(dint(a, z), float)
        if part > 0:                                                         # bord relevé, plié au pied de la calotte
            q = up * min(part * 1.6, 1.0)
            o, w = rr - r0, zz - z0
            rr, zz = r0 + o * np.cos(q) - w * np.sin(q) + 2.0 * np.sin(q), z0 + o * np.sin(q) + w * np.cos(q)
        x, f = rr * np.sin(a) * squash[0], rr * np.cos(a) * squash[1]
        yy, ff = zz * ct - f * st, zz * st + f * ct                          # penché vers l'avant ou l'arrière
        xx, yy = x * cr - yy * sr, x * sr + yy * cr
        return np.array([hd.at(center[0] + xx[k], y + yy[k], center[1] + ff[k]) for k in range(sides)])
    jag = rnd.uniform(-1, 1, sides)
    if crown[0][0] > 1:                                                      # le sommet se ferme
        crown = [(0.4, crown[0][1])] + list(crown)
    rows = [ringed(r, z, 0) for r, z in crown] + [ringed(r, z, (k + 1) / len(brim)) for k, (r, z) in enumerate(brim)]
    G = np.array(rows)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    ref = 0.10 * hd.scale
    V = np.linspace(0, 1, sides + 1) * math.tau * ref
    bag = L.Kitbag()
    bag.grid(mat, G, S, V, closed=True)
    low = [ringed(r, z - thick * (0.4 if k == len(brim) - 1 else 1.0), (k + 1) / len(brim)) for k, (r, z) in reversed(list(enumerate(brim)))]
    low.append(ringed(r0 - thick, z0 - thick, 0))
    inner = float(np.interp(z0 + 22, [z for _, z in crown[::-1]], [r for r, _ in crown[::-1]]))
    low.append(ringed(min(r0 - thick - 3, inner - thick - 1.5), z0 + 22, 0))
    Gu = np.array([G[-1]] + low)
    Su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Gu, axis=0), axis=2).mean(1))])
    bag.grid(under or mat, Gu, S[-1] + 0.001 + Su, V, closed=True)
    if band:
        bm, tall = band
        r1 = float(np.interp(z0 + tall, [z for _, z in crown[::-1]], [r for r, _ in crown[::-1]]))
        ring = np.array([ringed(r1 + 0.6, z0 + tall, 0), ringed(r1 + 2.6, z0 + tall - 1.2, 0), ringed(r0 + 3.0, z0 + 1.5, 0), ringed(r0 + 0.5, z0 + 0.2, 0)])
        bag.grid(bm, ring, np.array([0, 0.002, tall * 0.001 + 0.002, tall * 0.001 + 0.004]), V, closed=True)
    h.add('tete', bag, name, 60, fix=False)
    return G


class Crown:
    """L'ouverture d'un chapeau (rendu par brimmed) : où s'arrêtent la peau et les cheveux. rows :
    nombre de tours de la calotte. Se passe aussi à hair(hat=...)."""

    def __init__(self, h, G, rows):
        ring = np.asarray(G[rows], float)
        self.c = ring.mean(0)
        n = np.linalg.svd(ring - self.c)[2][2]
        self.n = n * np.sign(n[1])
        x, y, z = h.head.local(ring)
        a = np.arctan2(x, z + 5.0)
        k = np.argsort(a)
        self.a, self.y = a[k].astype(float), y[k].astype(float)

    def above(self, v):
        """Hauteur (m) au-dessus du pied de la calotte."""
        return (np.asarray(v, float) - self.c) @ self.n

    def rim(self, a):
        return np.interp(np.asarray(a, float), self.a, self.y, period=math.tau)

    def trim(self, h, up=0.002, name='visage'):
        """Coupe net la peau qui monterait dans le chapeau."""
        for ob in h.pieces['tete']:
            if ob.name.startswith(name):
                maille.clip(ob, lambda v: up - self.above(v))


def beanie(h, mat, front=40.0, side=16.0, back=-30.0, tall=14.0, thick=5.0, slouch=0.0, tris=1100, roll=9.0, name='bonnet', roll_mat=None, folds=0):
    """Bonnet tricoté : calotte un peu molle et bord roulé. tall : hauteur au-dessus du crâne (mm) ;
    slouch : la pointe retombe derrière ; folds : plis mous de la calotte."""
    hd = h.head
    k = hd.scale / 1000.0

    def line(a):
        c = np.cos(a)
        return np.where(c > 0, side + (front - side) * np.abs(c) ** 1.3, side + (back - side) * np.abs(c) ** 1.3)

    def mass(g):
        lo, hi = [q[0] for q in g.ax], [q[-1] for q in g.ax]
        low = min(front, side) - 6
        top = 112 + tall
        c = max(low + 24, top - 62)
        g.ell(hd.at(0, c, -14), np.array([75 + thick * 1.1, top - c, 91 + thick * 1.1]) * k, 0.012)
        g.path(hd.pts([(0, side * 0.6 + back * 0.4 + 14, -14), (0, c + 6, -14)]), np.array([72 + thick, 74 + thick]) * k, 0.012, 8)
        if slouch:                               # la pointe retombe derrière
            g.path(hd.pts([(0, top - 34, -30), (0, top - 22, -74 - slouch), (0, top - 52 - slouch, -104 - slouch)]), np.array([56, 40, 24]) * k, 0.030, 16)

        def under(X, Y, Z):
            q = np.stack([u.ravel() for u in np.broadcast_arrays(X, Y, Z)], 1)
            a, y, _ = around(hd, q)
            return ((y - line(a)) * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
        g.shape(under, lo, hi, 0.003, 'cut')
    vol = cap_volume(h, line, thick, 4.0, extra=mass if tall > 2 else None, room=0.024 + (tall * (1.0 if tall > 40 else 0.6) + slouch) * k if tall > 2 else 0.0)
    rnd = np.random.default_rng(4)
    for j in range(folds):
        q = j / folds * math.tau + 0.4
        y1 = 112 + tall
        pts = [(math.sin(q) * 66, y1 - 44, math.cos(q) * 78 - 14), (math.sin(q + 0.35) * 44, y1 - 14, math.cos(q + 0.35) * 50 - 16), (math.sin(q + 0.5) * 12, y1 - 2, math.cos(q + 0.5) * 12 - 18)]
        vol.stroke(vol.line(hd.pts(pts), 20), 0.010 + 0.004 * rnd.random(), 0.0042, 0.0024, 0.5, wobble=0.003, seed=j)
    put(h, vol, name, mat, tris)
    if roll:
        bag = L.Kitbag()
        pts = []
        for a in np.arange(40) / 40 * math.tau:
            y = float(line(np.array([a]))[0])
            p = vol.cast(hd.at(140 * math.sin(a), y + 2, 140 * math.cos(a) - 5), hd.at(0, y + 2, -5) - hd.at(140 * math.sin(a), y + 2, 140 * math.cos(a) - 5))
            pts.append(p if p is not None else hd.at(80 * math.sin(a), y, 90 * math.cos(a)))
        pts = K.smooth_line(np.array(pts), 3, True)
        k = hd.scale / 1000.0
        n = L.unit((pts - hd.at(0, 30, -5)) * np.array([1, 0, 1]))
        up = np.array([0, 1.0, 0])
        prof = [(-0.2, -0.5), (0.45, -0.62), (0.62, -0.1), (0.55, 0.45), (0.0, 0.62)]
        bulge = max(roll * 0.55, 4.2) * k                                   # assez épais pour ne pas laisser percer la calotte
        grid = []
        for o, u in prof[::-1]:                                             # chaque rang suit la calotte à sa propre hauteur
            q = pts + up * (u * roll * k * 1.5)
            over = 0.0024 if o > 0.3 else 0.0                               # la calotte allégée a des facettes : on passe devant
            grid.append(q + n * (o * bulge + over - np.clip(vol.value(q), -0.012, 0.012))[:, None])
        grid = np.array(grid)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(1))])
        V = np.append(L.arc_length(pts), L.arc_length(np.vstack([pts, pts[:1]]))[-1])
        bag.grid(roll_mat or mat, grid, s, V, closed=True)
        h.add('tete', bag, name + '_bord', 80)
    return vol


def framed(h, rim, cy, cloths, skin=0.0030, cloth=0.0010):
    """Coupe net la peau et l'étoffe de part et d'autre du bord d'une coiffe (rim), vu de face autour
    de (0, cy) mm : aucune ne perce l'autre, l'ourlet cache les deux coupes."""
    hd = h.head
    x, y, _ = hd.local(np.asarray(rim, float))
    a, r = np.arctan2(x, y - cy), np.hypot(x, y - cy)
    k = np.argsort(a)
    a, r = a[k], r[k]

    def past(v):
        x, y, z = hd.local(v)
        return (np.hypot(x, y - cy) - np.interp(np.arctan2(x, y - cy), a, r, period=math.tau)) * hd.scale / 1000.0, z
    for ob in list(h.pieces['tete']):
        if ob.name.startswith('visage'):
            maille.clip(ob, lambda v: (lambda d, z: np.where(z > 0, skin - d, 1.0))(*past(v)))
        elif ob.name.split('.')[0] in cloths:
            maille.clip(ob, lambda v: (lambda d, z: np.where(z > 0, d + cloth, 1.0))(*past(v)))


def hood(h, mat, opening=(62.0, 78.0, -6.0), thick=11.0, back=26.0, peak=0.0, low=-150.0, tris=1900, folds=1.0, name='capuche', seed=1):
    """Capuche relevée, un peu décollée du visage. opening : (demi-largeur, demi-hauteur, centre y) de
    l'ouverture ; back : volume en plus derrière ; peak : pointe (mm) ; low : jusqu'où elle descend
    dans le cou. La peau cachée est retirée. Rend (volume, bord de l'ouverture)."""
    hd = h.head
    k = hd.scale / 1000.0
    s = 0.0027 * h.step
    c = hd.at(0, 0, 0)
    y0 = hd.at(0, low, 0)[1]
    f = L.Field(L.ticks(-(104 + thick) * k, (104 + thick) * k, s), L.ticks(y0 - 0.012, c[1] + (144 + thick + peak * 0.3) * k, s), L.ticks(c[2] - 120 * k, c[2] + (134 + thick + back + peak * 1.1) * k, s))
    f.ell(hd.at(0, 26, -14 - back * 0.4), np.array([84 + thick * 0.6, 100 + thick * 0.8, 102 + thick + back * 0.55]) * k, 0.01)
    f.path(hd.pts([(0, -30, -26), (0, -95, -24), (0, low, -20)]), np.array([84, 70, 78]) * k, 0.035, 20)
    if peak:
        f.path(hd.pts([(0, 96, -40), (0, 108 + peak * 0.25, -92 - peak * 0.4), (0, 96 - peak * 0.1, -124 - peak)]), np.array([46, 26, 7]) * k, 0.030, 18)
    outer = f
    w, tall, cy = opening
    behind = 6.0                                    # l'ouverture creuse jusqu'à ce plan (mm devant les oreilles)

    def mouth(X, Y, Z):
        P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
        x, y, fr = hd.local(P)
        low_ = np.clip((cy - y) / tall, 0, None)
        r = np.hypot(x / (w * (1 - 0.18 * np.clip(low_, 0, 1.4))), (y - cy) / tall)
        d = (r - 1) * min(w, tall) * 0.85
        d = np.maximum(d, behind - fr)
        return (d * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
    rnd = np.random.default_rng(seed)
    for j in range(int(7 * folds)):                # plis tirés de l'arrière vers la gorge
        s_ = -1 if j % 2 else 1
        u = j / 7
        pts = [(s_ * (20 + 30 * u), 108 - 40 * u, -50 - 20 * u), (s_ * 78, 40 - 40 * u, -46), (s_ * 80, -40 - 20 * u, -14), (s_ * (56 - 10 * u), -118, 22 + 10 * u)]
        outer.stroke(outer.line(hd.pts(pts), 24), 0.010 + 0.004 * rnd.random(), 0.0050, 0.0026, 0.5, wobble=0.004, seed=seed + j)
    outer.push(lambda P, N: 0.0014 * L.fbm(P, 26, 3, seed + 9))
    rim = []                                       # ourlet de l'ouverture
    for a in np.linspace(0.30, math.tau - 0.30, 40):
        x, y = w * math.sin(a), cy - tall * math.cos(a)
        x *= 1 - 0.18 * np.clip((cy - y) / tall, 0, 1.4)
        p = outer.cast(hd.at(x * 1.02, y + (y - cy) * 0.02, 150), hd.at(0, 0, 0) - hd.at(0, 0, 100))
        if p is not None:
            rim.append(p)
    body = outer.copy()
    body.shape(mouth, [a[0] for a in f.ax], [a[-1] for a in f.ax], 0.004, 'cut')
    skin = hd.field
    ob = H.exposed(body, name, mat, tris, lambda v: (skin.value(v) < -0.0030) | (v[:, 1] < y0 + 0.004))
    h.pieces['tete'].append(ob)

    def bare(v):                                    # la peau qui reste : celle que l'ouverture montre, et la gorge
        x, y, fr = hd.local(v)
        return np.where(y < low + 14, 1.0, np.where(fr < behind - 3, -1.0, body.value(v) + 0.0035))
    for o in h.pieces['tete']:
        if o.name.startswith('visage'):
            maille.clip(o, bare)
    if len(rim) > 10:
        bag = L.Kitbag()
        L.tube(bag, mat, K.smooth_line(np.array(rim), 3), 0.0042, 6)
        h.add('tete', bag, name + '_ourlet', 80)
    return outer, np.array(rim)


def horned(h, mat, horns, opening=(56.0, 74.0, -8.0), low=-150.0, tris=2600, name='bonnet_cornes', seed=1, thick=8.0, room=0.34, step=0.0030):
    """Bonnet de bouffon : capuche ajustée dont partent des cornes molles. horns : [(points en mm,
    rayons en mm)...]. Rend (volume, bouts des cornes et leur direction)."""
    hd = h.head
    k = hd.scale / 1000.0
    c = hd.at(0, 0, 0)
    pts = np.concatenate([hd.pts(p) for p, _ in horns])
    s = step * h.step
    f = L.Field(*[L.ticks(min(a, c[i] - (0.115 if i != 1 else -low * k)) - 0.03, max(b, c[i] + 0.125) + 0.03, s) for i, (a, b) in enumerate(zip(pts.min(0), pts.max(0)))])
    f.ell(hd.at(0, 24, -12), np.array([80 + thick, 96 + thick, 98 + thick]) * k, 0.01)
    f.path(hd.pts([(0, -30, -20), (0, -95, -20), (0, -150, -18), (0, low - 10, -14)]), np.array([80, 68, 74, 78 + max(-150 - low, 0) * 0.9]) * k, 0.030, 20)
    tips = []
    for p, r in horns:
        q = hd.pts(p)
        f.path(q, np.asarray(r, float) * k, 0.022, 34)
        line = L.spline(q, 40)
        tips.append((line[-1], L.unit(line[-1] - line[-4])))
        wrinkle = np.linspace(0.18, 0.80, 7)                                  # plis en travers, plus serrés au coude
        for j, u in enumerate(wrinkle):
            i = int(u * 39)
            t = L.unit(line[min(i + 1, 39)] - line[max(i - 1, 0)])
            a = L.unit(np.cross(t, [0.2, 0.3, 1.0]))
            b = np.cross(t, a)
            rr = float(np.interp(u, np.linspace(0, 1, len(r)), r)) * k * 1.25
            ring = f.settle([line[i] + rr * (a * math.cos(w) + b * math.sin(w)) + t * 0.006 * math.sin(2 * w + j) for w in np.linspace(0.3 * j, 0.3 * j + 4.6, 16)])
            f.stroke(ring, 0.006, 0.0030, 0.0016, 0.5, seed=seed + j)
    w, tall, cy = opening

    def mouth(X, Y, Z):
        P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
        x, y, fr = hd.local(P)
        r = np.hypot(x / w, (y - cy) / tall)
        d = np.maximum((r - 1) * min(w, tall) * 0.85, 6 - fr)
        return (d * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)

    def floor(X, Y, Z):
        P = np.stack([a.ravel() for a in np.broadcast_arrays(X, Y, Z)], 1)
        return ((hd.local(P)[1] - low) * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.shape(floor, lo, hi, 0.004, 'cut')
    f.shape(mouth, lo, hi, 0.004, 'cut')
    f.push(lambda P, N: 0.0010 * L.fbm(P, 30, 3, seed + 9))
    rim = K.smooth_line(edge_of(h, f, 0.0, cy), 3, True)
    put(h, f, name, mat, tris)
    framed(h, rim, cy, (name,))
    bag = L.Kitbag()
    K.closed_tube(bag, mat, rim, 0.0040, 5, f.normal(rim, 0.006).astype(float))
    h.add('tete', bag, name + '_bord', 80)
    return f, tips


def headband(h, vol, mat, points, width=0.011, thick=0.0028, lift=0.0024, n=46, name='lien_tete', smooth_=3):
    """Lien qui fait le tour de la tête en passant par trois points (mm), par-dessus vol."""
    hd = h.head
    p = [hd.at(*q) for q in points]
    c = np.mean(p, 0)
    axis = L.unit(np.cross(p[1] - p[0], p[2] - p[0]))
    u = L.unit(p[0] - c)
    v = np.cross(axis, u)
    line = []
    for a in np.linspace(0, math.tau, 48, endpoint=False):
        d = u * math.cos(a) + v * math.sin(a)
        q = vol.cast(c + d * 0.17, -d)
        if q is not None:
            line.append(q)
    bag = L.Kitbag()
    info = K.strap(bag, mat, vol, K.smooth_line(np.array(line), 4, True), width, thick, lift, n, closed=True, smooth=smooth_)
    h.add('tete', bag, name)
    return info


def combed(h, style='arriere', part=0.0, fall=1.0):
    """Sens du peigne. arriere : tout vers la nuque ; raie : de part et d'autre d'une raie (x mm) ;
    frange : vers le front."""
    hd = h.head

    def way(p, n):
        x, y, z = (float(q[0]) for q in hd.local(p[None]))
        top = float(smooth(48, 92, y))
        s = 1.0 if x > part else -1.0
        if style == 'raie':
            return np.array([s * (0.15 + 1.0 * top), -fall * (1 - 0.70 * top), 0.30 + 0.10 * top])
        if style == 'frange':
            front = float(smooth(-30, 30, z))
            return np.array([s * 0.25, -fall * (1 - 0.6 * top), (1 - front) * 0.35 - front * 0.9 * top])
        return np.array([s * (0.10 + 0.22 * top), -fall * (1 - 0.95 * top), 0.50 + 0.75 * top])
    return way


# --- Cheveux tout faits --------------------------------------------------------------

BOUC = [-82, -90, -150, -190, -190, -190]


def beard(h, name, colors, thick=6.0, long=0.0, wide=1.0, top=0.0, lips=(13.0, 18.0), length=0.040, gap=0.0145, size=0.0098, mustache=1.0, tris=1100, curl=0.0, seed=4, low=-150.0, fork=0.0, way=(2.2, -1.0, -0.12), gravity=0.5, shape=None, edge=None, droop=0.62, **more):
    """Barbe. thick : épaisseur (mm) ; long : longueur sous le menton (mm) ; top : remonte (mm) sur
    les joues ; lips : demi-tailles dégagées autour de la bouche ; mustache : longueur, 0 pour
    aucune ; droop : de combien elle tombe (0 : relevée de côté) ; fork : pointe fourchue (mm) ; edge : hauteurs du bord (mm), du milieu aux tempes
    (BOUC pour un bouc)."""
    hd = h.head
    k = hd.scale / 1000.0
    lg = h.head.face['long']
    my = hd.mouth[1]
    bord = edge or [-72, -64, -60, -48, -28, -4]

    def mask(v):
        x, y, z = hd.local(v)
        ax = np.abs(x)
        rim = np.interp(ax, [0, 14, 30, 46, 62, 74], bord) * lg + top * smooth(20, 50, ax)
        m = smooth(rim + 5, rim - 17, y) * smooth(low - 14, low, y) * smooth(-10, 14, z)        # le bord naît de la peau
        return m * smooth(1.0, 1.35, np.hypot(ax / lips[0], (y - my) / (lips[1] * 0.62)))

    def deep(v):
        x, y, z = hd.local(v)
        return (thick * (0.55 + 0.75 * smooth(-60, -108, y))) * k

    def mass(g):
        if long > 0:
            big = max(wide - 1.0, 0.0)                    # une barbe large ne remonte pas devant la bouche
            for s in ((-1, 1) if fork else (0,)):
                lip = 78 + hd.face['chin'] + thick          # l'avant du menton, barbe comprise : la suite descend de là
                g.path(hd.pts([(s * 5, -84 * lg - big * 18, lip - 6), (s * 7, -108 * lg - big * 22, lip + 3), (s * (10 + fork * 0.4), -112 * lg - long * 0.55, lip + 1), (s * (8 + fork), -112 * lg - long, lip - 12)]), np.array([15 * wide, 26 * wide, 24 * wide, 7]) * k, 0.026, 24, flat=((0, 0, 1), 0.72))
            g.path(hd.pts([(-34 * min(wide, 1.0), -100 * lg, 58), (-26 * wide, -108 * lg - long * 0.45, 66), (-10 * min(wide, 1.0), -108 * lg - long * 0.8, 66)]), np.array([19, 17, 7]) * min(wide * 1.2, 1.0) * k, 0.016, 14, flat=((0, 0, 1), 0.66), both=True)
        if shape:
            shape(g)

        def bouche(X, Y, Z):                    # la bouche reste dégagée, quelle que soit la masse de la barbe
            q = np.stack([u.ravel() for u in np.broadcast_arrays(X, Y, Z)], 1)
            x, y, z = hd.local(q)
            tall = lips[1] * 0.62
            d = (np.hypot(x / lips[0], (y - my + 1.5) / tall) - 1.02) * min(lips[0], tall)
            front = 86.0 + 1.25 * np.clip(d, 0, None)                       # un cône ouvert vers l'avant : la barbe s'épaissit peu à peu, sans marche
            return ((front - z) * 0.62 * k).reshape(np.broadcast_shapes(X.shape, Y.shape, Z.shape)).astype(F)
        r = np.array([lips[0] + 50, lips[1] * 0.62 + 50, 1]) * k
        c = hd.at(0, my, 90)
        g.shape(bouche, [c[0] - r[0], c[1] - r[1], c[2] - 0.060], [c[0] + r[0], c[1] + r[1], c[2] + 0.060], 0.004, 'cut')
    vol = H.under(hd.field, mask, deep, extra=mass)
    y1 = -112 * lg - long

    def want(v):
        x, y, z = hd.local(v)
        return (mask(v) > 0.30) | ((y < -112 * lg) & (y > y1 - 6) & (z > 34) & (hd.field.value(v) > 0.003))

    def span(p):
        x, y, z = hd.local(p[None])
        return float(length * (0.8 + 0.5 * math.exp(-(float(x[0]) / 34) ** 2)) * (1.0 if y[0] > -100 else 0.85))
    lk = H.cover(vol, want, lambda p, n: np.array([p[0] / 0.06 * 0.12 * way[0], way[1], way[2]]), span, gap, size, seed=seed, lift=(-0.0015, 0.0025, 0.0005), gravity=gravity, free=0.6, steps=7, curl=curl, profile=(0.50, 0.95, 1.0, 0.78, 0.18), under=-0.8)
    lk.near([vol, hd.field], 0.013)
    lk.only(lambda p: p[0, 1] - p[-1, 1] > 0.45 * float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()))
    if mustache:
        def lip(v):
            x, y, z = hd.local(v)
            ax = np.abs(x)
            return (ax < 32) & (y < my + 21 - ax * 0.22) & (y > my + 9.0 - ax * 0.30) & (z > 68)
        lk.extend(H.cover(hd.field, lip, lambda p, n: np.array([np.sign(p[0]) * (0.7 + abs(p[0]) * 12), -droop, 0.05]), 0.030 * mustache, 0.0070, 0.0062, seed=seed + 2, lift=(0.0004, 0.0042, 0.0030), gravity=0.52 * droop, steps=6, curl=curl, profile=(0.45, 0.95, 1.0, 0.75, 0.16), bend=100.0))
    h.hair(name, vol, lk, colors, tris, rows=5, **more)
    return vol


def hair(h, name, colors, line=None, thick=6.0, length=0.075, gap=0.0165, size=0.0115, way=None, gravity=0.45, curl=0.0, sway=0.15, free=0.5, tris=1000, seed=8, ears=True, support=None, extra=None, keep=None, part=0.0, style='arriere', rows=5, want=None, hat=None, tuck=0.0, far=0.011, bald=None, loose=(), room=0.0, soft=0.0, **more):
    """Cheveux peignés. soft : sur quelle largeur ils naissent de la peau, au front et aux tempes (mm) ; 0 : un bord épais, qu'une coiffe ou des mèches cachent. room : place en plus autour de la tête, pour un chignon (m). loose : mèches échappées, [(points en mm, demi-largeur mm)...]. bald : [(f, y)...] hauteur au-dessus de laquelle le crâne est nu. far : de combien une pointe peut quitter la tête ou la masse. tuck : de combien ils passent sous la coiffe (mm), s'ils sont plus minces qu'elle. hat : volume de la coiffe portée (scarf, beanie...) : rien ne dépasse dessous. line : [(f, y)...] ligne d'implantation sur le côté (mm), du dos au front ;
    way(point, normale), ou style et part (voir combed) ; ears : dégage les oreilles."""
    hd = h.head
    k = hd.scale / 1000.0
    line = line or [(-120, -84), (-60, -66), (-10, -30), (18, 6), (50, 44), (80, 74), (100, 80)]
    fs, ys = [p[0] for p in line], [p[1] for p in line]
    slope = np.diff(ys) / np.diff(fs)

    def ear(x, y, z):
        return np.hypot((np.abs(x) - 71) * 0.9, (y + 4) * 0.9, dtype=F) + np.where(np.abs(x) < 50, 40, 0) + np.clip(np.abs(z + 14) - 18, 0, 40)

    def within(x, y, z):
        """Distance au bord des cheveux (mm), le coin de la tempe arrondi."""
        a = (y - np.interp(z, fs, ys)) / np.sqrt(1 + np.interp(z, (np.array(fs[1:]) + fs[:-1]) / 2, slope) ** 2)
        b = ear(x, y, z) - 29 if ears else a + 100
        t = np.clip(0.5 + (b - a) / 32, 0, 1)
        return b * (1 - t) + a * t - 16 * t * (1 - t)

    def mask(v):
        x, y, z = hd.local(v)
        edge = np.interp(z, fs, ys)
        m = smooth(-4, 5, within(x, y, z)) if soft else smooth(edge - 5, edge + 6, y)
        if bald:
            top = np.interp(z, [q[0] for q in bald], [q[1] for q in bald])
            m = m * smooth(top + 5, top - 7, y)
        if hat is not None:
            m = m * smooth(-1 + tuck, -7 + tuck, y - hat.rim(np.arctan2(x, z + 5.0)))
        if ears and not soft:
            m = m * smooth(25, 33, ear(x, y, z))
        return m
    if soft:
        full = thick * k
        thick = lambda v: full * (0.16 + 0.84 * smooth(0, soft, within(*hd.local(v))))
    f = support or hd.field
    lo, hi = (np.array([a[0] for a in f.ax]), np.array([a[-1] for a in f.ax]) + [0, room, room * 0.5]) if room else (None, None)
    vol = H.under(f, mask, thick * k if not callable(thick) else thick, extra=extra, lo=lo, hi=hi, step=0.0018 * h.step if room else None)
    way = way or combed(h, style, part)
    lk = H.cover(vol, (lambda v: (mask(v) > 0.5) & np.asarray(want(v), bool)) if want else (lambda v: mask(v) > 0.5), way, length, gap, size, seed=seed, lift=(-0.0015, 0.0030, 0.0010), gravity=gravity, free=free, steps=8, curl=curl, sway=sway, profile=(0.45, 0.95, 1.0, 0.82, 0.18), under=-0.25)
    lk.near([vol, hd.field], far)
    for pts, r in loose:
        p = L.spline(hd.pts(pts), 10)
        lk.add(p, np.interp(np.linspace(0, 1, 10), [0, 0.2, 0.6, 1.0], [0.6, 1.0, 0.8, 0.12]) * r * k, L.unit(p - hd.at(0, 0, -5)), 0.5)
    h.hair(name, vol, lk, colors, tris, rows=rows, keep=keep, **more)
    return vol


def handlebar(h, name, colors, reach=54.0, rise=16.0, size=6.0, count=9, seed=5, lift=5.0, dip=3.0, start=(3.0, 3.5), **more):
    """Moustache en guidon : les mèches partent sous le nez, passent sur le coin des lèvres, puis
    remontent en une seule pointe. reach, rise : demi-largeur et hauteur des pointes (mm) ; dip :
    hauteur du creux au-dessus de la bouche ; start : départ des mèches sous le nez (mm, et hasard)."""
    hd = h.head
    k = hd.scale / 1000.0
    my = hd.mouth[1]
    rnd = np.random.default_rng(seed)
    lk = H.Locks()
    for s in (-1, 1):
        for j in range(count):
            u = j / (count - 1) * 2 - 1                       # du haut (-1) au bas (1)
            w = 1 - 0.10 * rnd.random()
            line = [(start[0] + start[1] * rnd.random(), my + 14 - 4.5 * u, 98), (16, my + 11 - 6.0 * u, 95), (31, my + dip + 1.5 - 5.0 * u, 88), (reach * 0.82, my + dip - 2.6 * u, 76), (reach * 0.97 * w, my + dip + rise * 0.50 - 1.2 * u, 68), (reach * w * 0.98, my + dip + rise * w, 64)]
            p = hd.skin([(s * x, y, f) for x, y, f in line], 13)
            n = hd.field.normal(p, 0.010).astype(float)
            up = np.interp(np.linspace(0, 1, 13), [0, 0.2, 0.55, 0.8, 1.0], [0.8, 0.9 * lift, lift, lift * 1.15, lift * 1.3]) * (1 + 0.30 * (1 - u * u) + 0.10 * rnd.normal())
            lk.add(p + n * (up * k)[:, None], np.interp(np.linspace(0, 1, 13), [0, 0.18, 0.55, 0.85, 1.0], [0.55, 1.0, 0.95, 0.45, 0.10]) * size * k, n, 0.5)
    h.hair(name, None, lk, colors, 0, rows=8, **more)
    return lk


def pan(bag, mat, path, across, wide, ripple, out, waves=2.6, phase=0.6, thick=0.0028, rows=12, cols=25, scallop=0.0, teeth=6, sag=0.0):
    """Pan d'étoffe drapé, fermé sur ses bords. path : ligne du milieu, du haut vers le bas ; across :
    sens de la largeur ; wide, ripple : demi-largeur et creux des plis le long (m) ; out : le dessus ;
    waves : nombre de plis ; scallop : dents du bord (part de la longueur) ; sag : les coins tombent (m)."""
    u = np.linspace(0, 1, rows)
    fine = L.spline(np.asarray(path, float), rows * 6)
    s = L.arc_length(fine) / L.arc_length(fine)[-1]
    grow = lambda q: np.interp(u, np.linspace(0, 1, len(q)), q)
    W, A = grow(np.asarray(wide, float)), grow(np.asarray(ripple, float))
    v = np.linspace(-1, 1, cols)
    e = L.unit(np.asarray(across, float))
    end = 1 - scallop * (0.5 + 0.5 * np.cos(v * math.pi * teeth))
    G, N = np.zeros((rows, cols, 3)), np.zeros((rows, cols, 3))
    for j, x in enumerate(v):
        t = u * end[j]
        P = np.stack([np.interp(t, s, fine[:, k]) for k in range(3)], 1)
        T = np.gradient(P, axis=0)
        n = L.unit(np.cross(np.broadcast_to(e, T.shape), T))
        n = np.where((n @ np.asarray(out, float))[:, None] < 0, -n, n) if abs(n[rows // 2] @ np.asarray(out, float)) > 0.05 else n
        fold = np.sin(x * math.pi * waves + phase + 0.5 * np.sin(3 * u)) + 0.35 * np.sin(x * math.pi * waves * 1.9 + 1.3 + phase)
        G[:, j] = P + e * (x * W)[:, None] + n * (A * fold)[:, None] - np.array([0, 1.0, 0]) * (sag * x * x * u)[:, None]
        N[:, j] = n
    du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
    M_ = L.unit(np.cross(dv, du))
    M_ = np.where((M_ * N).sum(2)[..., None] < 0, -M_, M_)
    th = np.full(rows, thick / 2)
    th[-1] = 0.0002
    loop = np.concatenate([G + M_ * th[:, None, None], (G - M_ * th[:, None, None])[:, ::-1]], 1)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, cols // 2], axis=0), axis=1))])
    side = v * float(W.mean())
    V = np.concatenate([side, side[-1] + thick + (side - side[0]), [2 * (side[-1] - side[0]) + side[0] + 2 * thick]])
    bag.grid(mat, loop, S, V, closed=True)
    return G


def chaperon(h, mat, y=(46.0, 24.0), roll=16.0, side=-1, crest=1.0, tail=0.300, tris=2300, name='coiffe_roulee', seed=1):
    """Chaperon de bourgeois : bourrelet d'étoffe torsadé autour de la tête, crête drapée qui retombe
    du côté side, et cornette qui pend de l'autre (tail : sa longueur, m). y : hauteur du bourrelet
    devant et derrière (mm). Rend son volume."""
    hd = h.head
    k = hd.scale / 1000.0
    ym, dy = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2
    rx, rf = 75 + roll * 0.42, 93 + roll * 0.42

    def centre(q):
        return (np.sin(q) * rx, ym + dy * np.cos(q) + 1.8 * np.sin(3 * q + seed), -8 + np.cos(q) * rf)
    a = np.linspace(0, math.tau, 41)
    ring = np.array([hd.at(*centre(q)) for q in a])

    def mass(g):                                                            # le fond bouffe un peu au-dessus du bourrelet
        g.ell(hd.at(-side * 4, 74, -16), np.array([76, 50, 92]) * k, 0.010)
        g.path(ring[:22], np.full(22, roll) * k, 0.005, 44)
        g.path(ring[20:], np.full(21, roll) * k, 0.005, 44)
    f = cap_volume(h, lambda q: ym + dy * np.cos(q) - 2, 6.0, 4.0, extra=mass, room=0.030)
    for j in range(15):                                                     # l'étoffe est tordue
        q = j / 15 * math.tau + np.linspace(0, 0.62, 12)
        w = np.linspace(-1.9, 1.7, 12)
        c = np.array([hd.at(*centre(z)) for z in q])
        d = L.unit(np.stack([np.sin(q) * rf, 0 * q, -np.cos(q) * rx], 1))
        f.stroke(f.settle(c + (d * np.cos(w)[:, None] + np.array([0, 1.0, 0]) * np.sin(w)[:, None]) * roll * k), 0.0095, 0.0044, 0.0022, 0.6, seed=seed + j)
    for j in range(9):                                                      # plis du fond, tirés vers la crête
        q = j / 9 * math.tau + 0.3
        pts = [(side * 22 + 8 * math.sin(q), 124, -10 + 8 * math.cos(q)), (side * 10 + 44 * math.sin(q), 110, -12 + 50 * math.cos(q)), (66 * math.sin(q), 78, -12 + 80 * math.cos(q))]
        f.stroke(f.line(hd.pts(pts), 18), 0.011, 0.0040, 0.0024, 0.5, wobble=0.003, seed=seed + 40 + j)
    f.push(lambda p, n: 0.0008 * L.fbm(p, 40, 3, seed + 9))
    f.rim = lambda q: ym + dy * np.cos(q) - roll * 0.55
    put(h, f, name, mat, tris)
    bag, s = L.Kitbag(), side
    pan(bag, mat, hd.pts([(-s * 20, 112, -8), (s * 14, 131, -4), (s * 62, 126, 0), (s * 98, 92, 4), (s * 114, 40, 6), (s * 113, 40 - 66 * crest, 4)]), hd.at(0, 0, 1) - hd.at(0, 0, 0),
        np.array([16, 42, 62, 76, 86, 94]) * k, np.array([2, 8, 10, 11, 13, 15]) * k, (s, 0.9, 0), waves=2.4, phase=0.5 + seed, rows=13, cols=29, scallop=0.10, teeth=7, sag=0.022)
    if tail:
        m = tail / k                                                        # elle sort de sous le bourrelet et tombe droit, un peu vrillée
        x0 = rx + roll * 0.55
        pan(bag, mat, hd.pts([(-s * (x0 - 26), ym + 22, 10), (-s * (x0 + 2), ym + 18, 12), (-s * (x0 + 13), ym - 4, 14), (-s * (x0 + 9), ym - m * 0.25, 20), (-s * (x0 + 6), ym - m * 0.55, 30), (-s * (x0 + 8), ym - m * 0.80, 38), (-s * (x0 + 12), ym - m, 42)]), hd.at(0, 0, 1) - hd.at(0, 0, 0),
            np.array([13, 15, 16, 17, 18, 20, 22]) * k, np.array([2, 3.5, 4.5, 5, 5, 5, 5]) * k, (-s, 0.5, 0), waves=1.1, phase=1.2, rows=20, cols=9, scallop=0.10, teeth=1)
    h.add('tete', bag, name + '_pans', 60)
    return f


def beret(h, mat, y=(48.0, 26.0), wide=112.0, puff=26.0, side=-1, lean=26.0, band=8.0, tris=1900, name='toque', gathers=16, seed=2):
    """Toque de velours : un large plateau froncé dans un bandeau, penché du côté side. y : hauteur du
    bandeau devant et derrière (mm) ; wide : rayon du plateau ; lean : de combien il glisse (mm)."""
    hd = h.head
    k = hd.scale / 1000.0
    ym, dy = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2
    rx, rf = 77 + band * 0.3, 95 + band * 0.3
    a = np.linspace(0, math.tau, 41)
    ring = np.array([hd.at(np.sin(q) * rx, ym + dy * np.cos(q), -8 + np.cos(q) * rf) for q in a])
    c = np.array([side * lean, 100.0, -20.0])
    tilt = side * 0.17

    def mass(g):
        g.ell(hd.at(side * 8, 84, -14), np.array([80, 40, 94]) * k, 0.012)
        g.ell(hd.at(*c), np.array([wide, puff, wide * 1.06]) * k, 0.016, rot=(0.07, 0.0, -tilt))
        for a_, b_ in ((0, 22), (20, 41)):
            g.path(ring[a_:b_], np.full(b_ - a_, band) * k, 0.004, 44)
    f = cap_volume(h, lambda q: ym + dy * np.cos(q) - 2, 6.0, 4.0, extra=mass, room=0.075)
    rnd = np.random.default_rng(seed)
    for j in range(gathers):                                                 # fronces, du bandeau au bord du plateau
        q = (j + 0.4 * rnd.random()) / gathers * math.tau
        s_, c_ = math.sin(q), math.cos(q)
        edge = c + np.array([s_ * wide * 0.98, -puff * 0.35 + s_ * wide * math.tan(tilt) * -1.0 * side * side, c_ * wide * 1.02])
        pts = [(s_ * (rx + 6), ym + dy * c_ + band + 3, -8 + c_ * (rf + 6)), tuple((np.array([s_ * rx * 1.05, ym + dy * c_ + 26, -8 + c_ * rf * 1.05]) + edge) / 2), tuple(edge), tuple(c + (edge - c) * 0.62 + [0, puff * 0.80, 0])]
        f.stroke(f.line(hd.pts(pts), 18), 0.011 + 0.003 * rnd.random(), 0.0046, 0.0030, 0.6, wobble=0.003, seed=seed + j)
    f.push(lambda p, n: 0.0009 * L.fbm(p, 34, 3, seed + 9))
    f.rim = lambda q: ym + dy * np.cos(q) - band * 0.6
    put(h, f, name, mat, tris)
    return f


def bow(bag, mat, at, normal, side, size=1.0, loops=1.0, tails=(), seed=5, knot=0.016):
    """Nœud : boule, deux boucles (loops) et des bouts, chacun donné par (sens, longueur, largeur)."""
    p, n, a = np.asarray(at, float), L.unit(np.asarray(normal, float)), L.unit(np.asarray(side, float))
    u = L.unit(np.cross(a, n))
    u = u if u[1] >= 0 else -u
    if loops:
        for s in (-1, 1):
            z = size * loops
            tail(bag, mat, [p + n * 0.006, p + a * s * 0.040 * z + u * 0.022 * z + n * 0.016 * z, p + a * s * 0.068 * z - u * 0.004 * z + n * 0.014 * z, p + a * s * 0.040 * z - u * 0.020 * z + n * 0.010 * z, p + n * 0.006], np.array([0.020, 0.034, 0.036, 0.034, 0.020]) * z, n, seed=s + seed, rows=11)
    for k, (way, ln, wd) in enumerate(tails):
        d = L.unit(np.asarray(way, float))
        tail(bag, mat, [p + n * 0.004, p + d * ln * 0.35 + n * 0.012 * size, p + d * ln * 0.70 + n * 0.012 * size, p + d * ln + n * 0.006 * size], np.array([0.40, 0.95, 1.0, 0.55]) * wd, n, seed=seed + 7 + k, rows=8)
    K.ball(bag, mat, p + n * 0.008 * size, knot * size, n, 6, 10, 0.8)


def braid(h, piece, name, points, radius, turns, colors, taper=0.7, up=(0, 0, -1), tris=700, tip=None):
    """Tresse sculptée : trois brins fondus dans un volume, peints mèche par mèche."""
    b = H.braid(points, radius, turns, up, taper=taper)
    p = np.concatenate(b.lines)
    f = L.Field(*[L.ticks(a - radius * 1.6, z + radius * 1.6, max(radius * 0.16, 0.0017) * h.step) for a, z in zip(p.min(0), p.max(0))])
    b.fuse(f, 0.0008)
    mat = 'poil_' + name
    h.pieces[piece].append(f.object(name, mat, tris))
    h.recipes[mat] = lambda t: b.paint(t, *colors, seed=h.seed, fine=0.8, contrast=1.2)
    h.dense[mat] = 1.5
    return b


def braid_end(h, piece, at, way=(0, -1.0, -0.05), tie='laine_lien', mat='poil_bout', size=1.0, name='bout_natte', colors=None):
    """Bout d'une tresse : un lien serré, puis une touffe peinte aux couleurs des cheveux (colors)."""
    if colors:
        h.recipes[mat] = lambda t: (L.mix(np.asarray(colors[0], F), np.asarray(colors[2], F), np.clip(0.4 + 0.8 * L.gnoise(np.stack([t.V * 900, t.S * 40, t.S * 0], 1).astype(F), 4), 0, 1)), np.zeros(len(t), F))
    bag = L.Kitbag()
    e, way = np.asarray(at, float), L.unit(np.asarray(way, float))
    O.lathe(bag, tie, e - way * 0.006 * size, way, [(0.012 * size, 0), (0.0135 * size, 0.002), (0.0135 * size, 0.016 * size), (0.0115 * size, 0.018 * size)], 8)
    a, b = L.unit(np.cross(way, (0.1, 0.0, 1.0))), None
    b = np.cross(way, a)
    for j in range(7):
        q = j / 7 * math.tau
        o = (a * math.cos(q) + b * math.sin(q)) * size
        L.tube(bag, mat, [e + way * 0.010 * size + o * 0.006, e + way * 0.030 * size + o * 0.011, e + way * 0.056 * size + o * 0.005], np.array([0.0050, 0.0055, 0.0008]) * size, 5)
    h.add(piece, bag, name, 70)


# --- Plumes --------------------------------------------------------------------------

def feather(bag, mat, base, way, up, length=0.20, width=0.034, bend=0.35, curl=0.0, rows=9, seed=1, variant=0):
    """Plume souple : tige et barbes, vue des deux côtés. bend : courbure vers le bas ; curl : bout qui
    s'enroule. Tuile : S du pied (0) à la pointe (1), V en travers."""
    w, u = L.unit(np.asarray(way, float)), np.asarray(up, float)
    u = L.unit(u - w * (u @ w))
    P = [np.asarray(base, float)]
    d = w.copy()
    for k in range(rows - 1):
        f = k / (rows - 1)
        d = L.unit(d - u * (bend / rows + curl / rows * f * f * 3))
        P.append(P[-1] + d * length / (rows - 1))
    P = np.array(P)
    T, N, B = L.frames(P, np.broadcast_to(u, P.shape))
    t = np.linspace(0, 1, rows)
    W = width * np.interp(t, [0, 0.10, 0.22, 0.55, 0.85, 1.0], [0.10, 0.18, 0.80, 1.0, 0.72, 0.10])
    cols = [(-0.5, -0.10), (-0.24, 0.02), (0.0, 0.05), (0.24, 0.02), (0.5, -0.10)]
    G = np.stack([P + B * (c * W)[:, None] + N * (z * W)[:, None] for c, z in cols], 1)
    V = np.array([0, 0.26, 0.5, 0.74, 1.0])
    S = t + variant * 100.0                       # opus_peinture.VARIANT
    bag.grid(mat, G, S, V)
    bag.nappe(mat, G - N[:, None] * 0.0010, np.repeat(S[:, None], 5, 1), V)


def feather_tile(root, tip, quill=(206, 190, 158), bars=0.0, bar=(40, 32, 28), seed=0):
    """Barbes obliques de part et d'autre de la tige ; bars : bandes en travers (faisan, oie sauvage)."""
    root, tip = np.asarray(root, F), np.asarray(tip, F)

    def paint(u, v):
        x = np.abs(u - 0.5) * 2
        ph = v * 34 - x * 7.0 + 0.7 * L.gnoise(np.stack([u * 4, v * 9, 0 * u + seed], 1).astype(F), seed)
        s = np.sin(ph * math.pi)
        c = L.mix(root, tip, np.clip(v * 0.9 + 0.25 * x, 0, 1))
        c = c * (0.86 + 0.18 * s)[:, None]
        if bars:
            b = np.sin((v - 0.16 * x) * math.tau * bars + 0.8 * L.gnoise(np.stack([u * 3, v * 6, 0 * u + 7], 1).astype(F), seed + 1))
            c = L.mix(c, np.asarray(bar, F), L.step(0.25, 0.55, b) * 0.85)
        c = c * (1 - 0.35 * L.step(0.80, 1.0, x))[:, None]
        return L.mix(c, quill, L.step(0.075, 0.035, x) * L.step(1.0, 0.86, v) * 0.9)
    return paint


def feather_swatch(root, tip, variants=2, **more):
    import opus_peinture as T
    tiles = [feather_tile(root, tip, seed=3 + 5 * k, **more) for k in range(variants)]

    class Plume(T.Swatch):
        def recipe(self, t):
            c, h = np.zeros((len(t), 3), F), np.zeros(len(t), F)
            for k in np.unique(t.K):
                m = np.nonzero(t.K == k)[0]
                c[m] = tiles[int(k) % len(tiles)](t.V[m], t.S[m])
            return c, h
    return Plume(None, 0.20, 0.036, 1.5, unit=True, variants=variants, shade=1.0)


def bell(bag, mat, at, r=0.011, down=(0, -1, 0)):
    """Grelot : boule fendue et son anneau."""
    d = L.unit(np.asarray(down, float))
    K.ball(bag, mat, np.asarray(at, float) + d * r * 1.35, r, d, 6, 9)
    K.link(bag, mat, np.asarray(at, float) + d * r * 0.15, d, np.cross(d, [0.3, 0.1, 1.0]), r * 0.75, r * 0.65, r * 0.14, 4, 7)


def bell_paint(low=(112, 78, 32), high=(226, 178, 88), seed=3):
    """Laiton, avec la fente et les deux trous du grelot."""
    import matieres as Mt

    def paint(t):
        c, h = Mt.metal(t, low, high, seed)
        s, a = t.S, (t.V % 1)
        slit = L.step(0.052, 0.034, np.minimum(np.abs(a - 0.25), np.abs(a - 0.75))) * L.step(0.42, 0.50, s) * (s < 1.001)
        band = np.exp(-(((s - 0.44) / 0.035) ** 2)) * (t.S <= 1.0)
        c = L.mix(c, (26, 18, 12), slit * 0.92)
        return L.mix(c, np.asarray(low, F) * 0.8, band * 0.5), h
    return paint
