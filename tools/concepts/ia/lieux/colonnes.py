"""Les colonnes du sentier du dragon : on s'y met à l'abri des rafales qui descendent du sommet.

Où elles sont et la place qu'elles tiennent : COLUMNS et COLUMN, dans montagne.py, que le jeu lit aussi. Repère d'une
colonne : son pied au milieu du sentier à cet endroit, x vers le vide, z vers l'aval. Le vent vient donc de -z, et l'abri
est du côté +z : c'est là qu'elle porte sa lumière, qu'on voit en montant. Le givre s'accroche du côté du vent.
Une sorte de colonne par montagne : pierres levées (47.1), os et glace (47.2), tuyaux d'orgue (47.3).
"""
import numpy as np
from scipy.interpolate import LinearNDInterpolator

from chantier import UP, Bag, block, boulder, shield, step, tints, tube, unit
from glacier import burst, icicle, shard
from montagne import COLUMN, COLUMNS
from ossements import bone, rib
from pierres import BRONZE, EMBER, bowl, ribbon, runes, spiral
from roche import SNOW, wave

LEE = np.array((0.0, 0.0, 1.0))                          # vers l'abri
COLD = (84.0, 140.0)                                     # hauteur où la neige commence, et où elle est partout


def stand(M, make, seed):
    """Pose toutes les colonnes. make(k, rng, cold) -> un sac dans le repère de la colonne ; cold : part de neige (0 à 1)."""
    for k, (s, across) in enumerate(COLUMNS):
        p, y = M.path(s, across), float(M.path_y(s))
        d = unit(M.path(s + 0.2, across) - M.path(s - 0.2, across))
        o = np.array((d[1], -d[0]))
        o = o if o @ M.out(s) > 0 else -o
        m = np.stack([(o[0], 0, o[1]), UP, (d[0], 0, d[1])], 1)
        rng = np.random.default_rng(seed + k)
        M.objects['colonne_%d' % k] = Bag().merge(make(k, rng, float(step(*COLD, y))), (p[0], y, p[1]), matrix=m)


def monolith(bag, size, rng, tint, mat='roc', rows=13, sides=22, deep=2.0, taper=0.80, cut=0.0, rough=0.07, seed=0):
    """Grande pierre dressée : flancs bombés, arêtes usées par le vent, éclats, sommet en biais (cut). Rend sa face abritée :
    skin(x, y) -> z, pour y graver."""
    w, h, t = size
    a = np.arange(sides) * 2 * np.pi / sides + np.pi / sides
    c, s = np.cos(a), np.sin(a)
    ring = np.stack([c * w / 2, s * t / 2], 1) * ((np.abs(c) ** 5 + np.abs(s) ** 5) ** (-1 / 5))[:, None]
    y = np.concatenate([[-deep], np.linspace(-0.4, h, rows)])
    k = np.interp(y, (-deep, 0, 0.35 * h, h), (1.10, 1.02, 1.0, taper))
    P = np.stack([np.stack([ring[:, 0] * q, np.full(sides, v), ring[:, 1] * q], 1) for q, v in zip(k, y)])
    out = unit(P * (1, 0, 1))
    P = P + out * (rough * t * (0.9 * wave(P.reshape(-1, 3), 3.4, seed) + 0.5 * wave(P.reshape(-1, 3), 1.1, seed + 1)).reshape(len(y), sides))[..., None]
    for _ in range(7):                                                                          # éclats arrachés aux arêtes
        at = P[int(rng.integers(3, len(y))), int(rng.integers(sides))]
        near = np.exp(-(np.linalg.norm(P - at, axis=2) / rng.uniform(0.35, 0.75)) ** 2)
        P = P - out * (near * rng.uniform(0.06, 0.16) * t)[..., None]
    high = step(0.6 * h, h, y)[:, None]
    P[..., 1] += high * (P[..., 0] / w * cut + 0.10 * wave(P.reshape(-1, 3), 1.3, seed + 2).reshape(len(y), sides))
    crown = P[-1] * (0.74, 1, 0.70) + UP * 0.16
    v = np.vstack([P.reshape(-1, 3), crown, [crown.mean(0) + UP * 0.05]])
    j, m, n = np.arange(sides), (np.arange(sides) + 1) % sides, sides
    f = np.vstack([np.concatenate([np.stack([q * n + j, (q + 1) * n + j, q * n + m], 1), np.stack([q * n + m, (q + 1) * n + j, (q + 1) * n + m], 1)]) for q in range(len(y))]
                  + [np.stack([len(y) * n + j, np.full(n, (len(y) + 1) * n), len(y) * n + m], 1)])
    side = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (side * v[f].mean(1) * (1, 0, 1))[:n * 8].sum() < 0:
        f = f[:, ::-1]
    c = np.asarray(tint, float) * (0.74 + 0.28 * step(-0.6, 2.2, v[:, 1]) + 0.07 * wave(v, 1.7, seed + 3))[:, None]
    bag.boxed(mat, v, f, np.clip(c, 0, 1), 0.45, rng)
    lee = P.reshape(-1, 3)
    lee = lee[lee[:, 2] > 0.25 * t]
    return LinearNDInterpolator(lee[:, :2], lee[:, 2], fill_value=0.42 * t)


def rime(bag, size, cold, rng, many=22, skin=0.5):
    """Le givre que le vent accroche : des plumes couchées contre lui, plus serrées en montant."""
    w, h, t = size
    for _ in range(int(many * (0.35 + 0.65 * cold))):
        x, y = rng.uniform(-0.48, 0.48) * w, rng.uniform(0.18, 0.98) ** 0.8 * h
        way = unit(np.array((x * 0.35 + rng.normal(0, 0.12), rng.uniform(0.05, 0.45), -1.0)))
        long = rng.uniform(0.25, 0.62) * (0.7 + 0.5 * cold)
        shard(bag, 'givre', (x, y, -t * skin * (0.92 - 0.10 * (abs(2 * x / w) ** 4))), way * long, long * 0.26, rng, (0.93, 0.97, 1.0), 4, 0.45, 1.0, 0.6, 0.86)


def cap(bag, size, y, cold, rng, seed):
    """La neige posée sur la tête, tirée vers l'aval par le vent."""
    if cold > 0.15:
        w, _, t = size
        boulder(bag, (0, y, 0.12), (w * 0.86, 0.34 + 0.40 * cold, t * 1.05), seed, 2, 'neige', SNOW, soft=0.9, cuts=3, rough=0.05)


# --- 47.1 : les pierres levées ------------------------------------------------------------------------------------------

def giant_stone(M):
    """Une pierre plus haute que trois hommes, levée par les géants : la spirale, des runes et un feu pendu du côté abrité."""
    stone = np.array((0.88, 0.86, 0.84))

    def make(k, rng, cold):
        b = Bag()
        w, h, t = COLUMN[0] * rng.uniform(0.98, 1.10), COLUMN[1] + rng.uniform(-0.3, 0.9), COLUMN[2] * rng.uniform(0.86, 0.98)
        skin = monolith(b, (w, h, t), rng, stone * rng.uniform(0.92, 1.04), cut=rng.uniform(-0.9, 0.9), seed=600 + 7 * k)
        z = lambda x, y, up: float(skin(x, y)) + up
        eye = h - 1.75                                                                          # la spirale, au-dessus du feu
        for up, wide, mat, tone in ((0.012, 0.25, 'roc', (0.30, 0.26, 0.25)), (0.026, 0.13, 'cristal', EMBER)):
            ribbon(b, mat, [(u * 0.74, eye + v * 0.74, z(u * 0.74, eye + v * 0.74, up)) for u, v in spiral(2.5, 46)], LEE, wide, tone)
        for s in (-1, 1):                                                                       # trois runes de chaque côté du feu
            for q in range(3):
                runes(b, lambda u, v, s=s, q=q: np.array((s * 0.86 + u, 1.20 + q * 0.74 + v, z(s * 0.86 + u, 1.20 + q * 0.74 + v, 0.024))), LEE, 1, 0.46, rng, EMBER * 0.95, 0.15)
        r, at = 0.36, np.array((0.0, 2.30, z(0, 2.3, 0.62)))
        for s in (-1, 1):                                                                       # la potence de fer
            tube(b, 'acier', [(s * 0.34, 3.0, z(s * 0.34, 3.0, -0.05)), (s * 0.30, 3.02, at[2] * 0.72), at + (s * 0.33, 0.24, 0)], 0.035, 5, 6, tint=BRONZE)
            tube(b, 'acier', [(s * 0.26, 2.05, z(s * 0.26, 2.05, -0.05)), at + (s * 0.12, 0.02, -0.05)], 0.045, 5, tint=BRONZE)
        bowl(b, at, r, rng, True, 11.0, 2.5, 5.2)
        for q in range(5):                                                                      # pierres de calage, à demi enfouies
            a = q * 1.257 + rng.uniform(-0.3, 0.3)
            e = np.array((np.cos(a) * w * 0.56, 0, np.sin(a) * t * 0.66))
            boulder(b, e + UP * (-0.02 - 0.72 * e[2]), (rng.uniform(0.6, 1.0), 0.5, rng.uniform(0.5, 0.8)), 40 * k + q, 1, tint=stone * 0.90)
        rime(b, (w, h, t), cold, rng)
        cap(b, (w * 0.82, h, t * 0.80), h + 0.16, cold, rng, 800 + k)
        return b
    return make


# --- 47.2 : les os de l'ancêtre et la glace -----------------------------------------------------------------------------

def ancestor(M, folder):
    """Tour à tour : une omoplate plantée debout, une mâchoire prise dans la glace, une lame de glace qu'embrasse une
    défense. Un feu follet attend du côté abrité ; ceux qui ont mal choisi leur moment ont laissé leurs armes."""
    from montagne_2 import BLUE, ICE, wisp
    blade_bone = bone(folder, 'omoplate', snow=SNOW, share=0.55, tile=0.55)
    jaw = bone(folder, 'machoire', snow=SNOW, share=0.45, tile=0.55)

    def fitted(raw, turned, wide, high):
        """Un os tourné, ramené à la largeur et à la hauteur voulues, le pied à -1,4 m."""
        b = Bag().merge(raw, matrix=np.asarray(turned, float))
        v = np.concatenate([q[0] for parts in b.mats.values() for q in parts])
        lo, hi = v.min(0), v.max(0)
        k = min(wide / (hi[0] - lo[0]), (high + 1.4) / (hi[1] - lo[1]))
        return Bag().merge(b, (-(lo[0] + hi[0]) / 2 * k, -1.4 - lo[1] * k, -(lo[2] + hi[2]) / 2 * k), scale=k)

    def slab(b, x, size, k, tone=1.0, sub=3):
        """Une lame de glace dressée, plus haute que le vent."""
        boulder(b, (x, size[1] * 0.26, 0), size, k, sub, 'glace', ICE * tone, cuts=12, rough=0.05, soft=0.20)

    def signed(b, x, y, r):
        """La spirale bleue des anciens, gravée sur la face abritée de ce qui est déjà là."""
        v = np.concatenate([q[0] for parts in b.mats.values() for q in parts])
        u = np.stack([x + spiral(2.3, 44)[:, 0] * r, y + spiral(2.3, 44)[:, 1] * r], 1)
        z = np.array([v[np.hypot(v[:, 0] - a, v[:, 1] - c) < 0.22][:, 2].max(initial=0.0) for a, c in u])
        z = np.convolve(np.pad(z, 3, mode='edge'), np.ones(7) / 7, 'valid')
        for up, wide, mat, tone in ((0.02, 0.24, 'fossile', (0.40, 0.36, 0.34)), (0.05, 0.12, 'cristal', BLUE * 1.15)):
            ribbon(b, mat, np.column_stack([u, z + up]), LEE, wide, tone)

    def make(k, rng, cold):
        b = Bag()
        w, h, t = COLUMN
        kind = k % 3
        side = 1 if k % 2 else -1
        if kind == 0:                                                                            # le bord large en bas : c'est lui qui abrite
            b.merge(fitted(blade_bone, np.diag((side, -1.0, -1.0)), 3.5, h + 0.9), roll=rng.uniform(-3, 3))
            signed(b, side * 0.05, 3.1, 0.62)
        elif kind == 1:
            b.merge(fitted(jaw, np.array(((0, side, 0), (0, 0, 1), (1.0, 0, 0))), 3.3, h + 0.9), (-side * 0.15, 0, 0.1), roll=rng.uniform(-3, 3))
            slab(b, side * 0.62, (1.9, 7.2, 1.35), 60 + k)
        else:
            slab(b, 0.1, (2.75, 9.6, 1.85), 60 + k)
            slab(b, side * 1.05, (1.5, 6.0, 1.5), 70 + k, 0.93, 2)
            p = rib(b, [(-side * 1.75, -0.9, 0.15), (-side * 2.0, 1.8, -0.1), (-side * 1.55, 4.4, 0.05), (-side * 0.2, 6.5, 0.25)], 0.31, rng, 18)
            for q in rng.integers(9, 16, 5):
                icicle(b, p[q] - UP * 0.16, rng.uniform(0.4, 1.3), 0.075, rng)
            rime(b, (w * 0.95, h * 0.9, t), max(cold, 0.4), rng, 26, 0.42)
        for q in range(7):                                                                      # la glace qui la tient
            a = q * 0.898 + rng.uniform(-0.2, 0.2)
            e = np.array((np.cos(a) * 1.5, 0, np.sin(a) * 0.85))
            burst(b, 'glace', e - UP * (0.25 + 0.72 * e[2]), rng.uniform(0.7, 1.35), rng, 4, ICE * rng.uniform(0.88, 1.04), unit(e * 0.35 + UP), 0.55)
        wisp(b, (0, 1.95, 1.15), 0.95, 11.5, 3.1, None, 5.6)
        burst(b, 'cristal', (side * 0.95, -0.62, 0.95), 0.85, rng, 5, BLUE * 1.2, unit((side * 0.3, 1, 0.5)), 0.8)
        if kind != 1:                                                                            # un bouclier abandonné, contre l'abri
            shield(b, (-side * 0.95, -0.28, 1.02), unit((-side * 0.15, 0.35, 1.0)), 0.62, rng, ((0.20, 0.36, 0.50), (0.86, 0.86, 0.80)) if k % 2 else ((0.56, 0.18, 0.15), (0.86, 0.82, 0.72)), 6)
        return b
    return make


# --- 47.3 : les tuyaux d'orgue ------------------------------------------------------------------------------------------

def organ(M):
    """Un bouquet de tuyaux de basalte, cassé du côté du vent ; dans son creux, une gerbe aux couleurs de l'aurore, verte
    en bas du sentier, violette en haut."""
    from montagne_3 import aurora, hexa, prism
    r = 0.47                                                                                    # d'un tuyau ; il en faut trois de front
    rows = ((-0.72, 2, 0.55), (0.02, 3, 0.98), (0.76, 2, 0.80))                                  # z, combien, hauteur : cassés, entiers, à demi

    def make(k, rng, cold):
        b = Bag()
        w, h, t = COLUMN
        tone = aurora(1.0 - k / (len(COLUMNS) - 1))
        for z, many, share in rows:
            for q in range(many):
                x = (q - (many - 1) / 2) * r * 1.86
                high = (h + 0.7) * share * rng.uniform(0.84, 1.06)
                lean = rng.normal(0, 0.05, 2)
                prism(b, (x, -1.9, z), (x + lean[0] * high * 0.4, high, z + lean[1] * high * 0.3), r * rng.uniform(0.95, 1.06), rng, slant=0.28, snow=0.15 if rng.random() < cold else 0.0, spin=np.pi / 6, rough=0.05)
        for s in (-1, 1):                                                                       # deux petits, de chaque côté de l'abri
            prism(b, (s * 1.36, -1.7, 0.45), (s * 1.42, rng.uniform(1.1, 2.4), 0.50), r * 0.72, rng, slant=0.30, snow=0.12 if rng.random() < cold else 0.0)
        for x, y, z, high, many, way in ((0.0, 2.35, 0.55, 1.15, 7, (0, 0.35, 1.0)), (-0.75, -0.75, 1.05, 0.95, 5, (-0.3, 1, 0.5)), (0.85, -0.70, 1.00, 0.70, 4, (0.4, 1, 0.4)), (0.05, h * 0.86, 0.35, 0.9, 5, (0, 0.8, 0.7))):
            burst(b, 'cristal', (x, y, z), high * rng.uniform(0.9, 1.15), rng, many, tone, unit(np.array(way, float)), 0.75)
        b.halos += [[0, 2.55, 1.05, hexa(tone), 2.9], [0, -0.1, 1.3, hexa(tone), 1.5]]
        b.lights.append([0, 2.7, 1.7, hexa(tone), 11.0, 2.4])
        b.pools.append([0, 0.4, 1.7, hexa(tone), 5.2, 0.36])
        rime(b, (w * 0.85, h * 0.66, t * 1.15), cold, rng, 20, 0.62)
        return b
    return make
