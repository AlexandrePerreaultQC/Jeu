"""Écrits, sceaux et instruments : charte déroulée, plume, encrier, livre de ceinture, carte marine,
astrolabe, canne d'ivoire torsadé, miroir et gants."""
import math

import numpy as np

import matieres as Mt
import opus_atours as K
import opus_lib as L
import objets as O
from metiers import section

F = np.float32


def panel(bag, mat, P, S, V, thick=0.0016):
    """Feuille mince vue des deux côtés : P (n, m, 3), S le long, V en travers. L'envers a la même
    peinture, V décalé d'un mètre pour que la recette le reconnaisse."""
    P = np.asarray(P, float)
    n, m = P.shape[:2]
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = L.unit(np.cross(dv, du))
    S, V = np.asarray(S, float), np.asarray(V, float)
    bag.grid(mat, P + N * thick / 2, S, V)                                   # la face que l'on voit du côté de N
    bag.nappe(mat, P - N * thick / 2, np.repeat(S[:, None], m, 1), V + 1.0)


# --- Charte --------------------------------------------------------------------------

def charter(bag, sheet='parchemin', wood='bois_rouleau', wide=0.205, long=0.270, r=0.0095, seal='cire_sceau', cord='lacet', shift=0.0, bend=0.034):
    """Charte tenue par son rouleau (le long de z) : la feuille pend du côté -y, son texte regarde
    +x. Le sceau de cire pend au bas de la feuille."""
    O.lathe(bag, wood, (0, 0, shift + wide / 2 + 0.030), (0, 0, -1), [(0.0004, -0.002), (0.0070, 0.0), (0.0092, 0.006), (0.0068, 0.013), (0.0044, 0.018), (0.0044, wide / 2 + 0.030), (0.0044, wide + 0.042), (0.0068, wide + 0.047), (0.0092, wide + 0.054), (0.0070, wide + 0.060), (0.0004, wide + 0.062)], 9, (0, 1, 0))
    z = shift + np.linspace(-wide / 2, wide / 2, 9)
    turn = np.linspace(-2.6, math.pi, 13)                                    # la feuille est enroulée, puis quitte le rouleau derrière la main
    curl = [np.array([math.cos(a) * (r + 0.0006 * k * 0.4), math.sin(a) * (r + 0.0006 * k * 0.4)]) for k, a in enumerate(turn)]
    u = np.linspace(0.06, 1, 12)
    fall = [np.array([-r - 0.004 + bend * (3 * q * q - 2 * q ** 3) * 0.55 + 0.020 * max(q - 0.86, 0) / 0.14, -long * q]) for q in u]
    line = np.array(curl + fall)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    wave = 0.0045 * np.sin(np.linspace(0, 3.2, 9) * 2.0)
    P = np.array([[[x + wave[j] * np.clip((k - 13) / 12, 0, 1), y - 0.004 * math.sin(j * 1.3) * np.clip((k - 13) / 12, 0, 1), zz] for j, zz in enumerate(z)] for k, (x, y) in enumerate(line)])
    panel(bag, sheet, P, S - S[12], z - shift)
    e = P[-1, 4] + np.array([0.001, 0, 0])
    for s in (-1, 1):                                                       # lacs de soie, puis le sceau
        K.rope(bag, cord, [e + [0, 0.014, s * 0.004], e + [0.003, -0.010, s * 0.006], e + [0.004, -0.034, s * 0.002]], 0.0018, 6, 4)
    wax(bag, e + [0.006, -0.050, 0], (1, 0.05, 0), 0.0225, seal)
    return e


def wax(bag, at, normal, r=0.022, mat='cire_sceau', up=(0, 1, 0)):
    """Sceau de cire : galette au bord inégal, empreinte au milieu. S du centre au bord, V le tour (0 à 1)."""
    a = lambda t, k: 1 + (0.045 * np.sin(3 * t + 0.6) + 0.030 * np.sin(5 * t + 2)) * (k >= 3)
    n = L.unit(np.asarray(normal, float))
    prof = [(0.0004, 0.0034), (r * 0.62, 0.0034), (r * 0.70, 0.0056), (r * 0.90, 0.0052), (r, 0.0014), (r * 0.90, -0.0034), (0.0004, -0.0040)]
    O.lathe(bag, mat, np.asarray(at, float), n, prof, 14, up, wobble=a)


def wax_paint(color=(132, 34, 30), r=0.022, seed=3):
    """Cire et empreinte : une montagne au-dessus de vagues, cernée d'un grènetis."""
    def paint(t):
        s = t.S / r                                                          # 0 au centre, 1 vers le bord
        a = t.V / r
        x, y = np.sin(a) * s, np.cos(a) * s
        c = np.tile(np.asarray(color, F), (len(t), 1)) * (0.92 + 0.12 * Mt.noise(t, 160, 3, seed))[:, None]
        peak = np.minimum(np.abs(x + 0.10) * 1.4 - 0.36 + y * -1.0 + 0.20, np.abs(x - 0.18) * 1.3 - 0.16 + y * -1.0 + 0.10)
        on = L.step(0.06, -0.02, np.maximum(-peak * -1.0, -y - 0.12)) * (s < 0.60)
        wave = np.minimum(np.abs(y + 0.20 + 0.05 * np.sin(x * 16)), np.abs(y + 0.36 + 0.05 * np.sin(x * 16 + 1)))
        on = np.maximum(on, L.step(0.055, 0.025, wave) * (s < 0.54))
        bead = L.step(0.05, 0.02, np.hypot(s - 0.61, (((a * 0.61) / 0.13) % 1 - 0.5) * 0.13))
        on = np.maximum(on, bead)
        return c * (0.80 + 0.42 * on)[:, None], (0.0006 * on).astype(F)
    return paint


def lines(t, c, y0, y1, half, gap=0.0088, ink=(52, 38, 30), seed=1, left=0.0):
    """Lignes d'écriture cursive entre les hauteurs y0 et y1 (S), sur la demi-largeur half (V)."""
    y, x = t.S, (t.V + 0.5) % 1.0 - 0.5
    row = np.floor((y - y0) / gap)
    v = (y - y0) / gap - row - 0.5
    rag = 0.5 + 0.5 * np.sin(row * 12.9898 + seed)                           # fins de ligne inégales
    on = (y > y0) & (y < y1) & (x > -half + left * (row < 3)) & (x < half * (1 - 0.16 * rag))
    q = np.stack([x * 1250 + row * 31.7, row * 7.3, v * 0.4], 1).astype(F)
    word = L.step(-0.42, -0.30, L.gnoise(np.stack([x * 150 + row * 13.1, row * 3.7, 0 * x], 1).astype(F), seed))   # les blancs entre les mots
    pen = np.abs(v + 0.30 * L.gnoise(q, seed + 2) + 0.05 * np.sin(x * 2600)) < 0.105
    tall = (np.abs(L.gnoise(np.stack([x * 420 + row * 5.1, row, 0 * x], 1).astype(F), seed + 4)) > 0.44) & (np.abs((x * 900) % 1 - 0.5) < 0.13) & (np.abs(v) < 0.40)
    return L.mix(c, ink, np.clip(pen + tall, 0, 1) * on * word * 0.82)


def parchment(long=0.27, half=0.088, seed=5, title=(120, 36, 32)):
    """Parchemin manuscrit : lettrine rouge, lignes serrées, bords roussis."""
    def paint(t):
        n, m = Mt.noise(t, 14, 4, seed), Mt.noise(t, 90, 3, seed + 1)
        c = L.mix((186, 164, 122), (222, 206, 168), np.clip(0.60 + 0.55 * n + 0.14 * m, 0, 1))
        front = t.V < 0.5
        y, x = t.S, np.where(front, t.V, t.V - 1.0)
        rim = np.minimum(half + 0.014 - np.abs(x), long + 0.008 - y)
        c = L.mix(c, (140, 104, 66), L.step(0.012, 0.0, rim + 0.005 * n) * 0.75)
        d = lines(t, c, 0.050, long - 0.050, half - 0.006, seed=seed, left=0.034)
        d = L.mix(d, title, ((np.hypot((x + half - 0.020) / 0.0135, (y - 0.064) / 0.0135) < 1) & (np.hypot((x + half - 0.018) / 0.0070, (y - 0.064) / 0.0085) > 1)) * 0.88)
        d = L.mix(d, title, ((np.abs(y - 0.036) < 0.0052) & (np.abs(x) < half * 0.62) & (L.gnoise(np.stack([x * 420, 0 * x, 0 * x], 1).astype(F), 9) > -0.18)) * 0.80)
        d = lines(t, d, long - 0.036, long - 0.024, 0.030, ink=(66, 48, 36), seed=seed + 9)
        return np.where(front[:, None], d, c * F(0.94)), (0.0002 * m).astype(F)
    return paint


# --- Plume, encre, livre -------------------------------------------------------------

def ink_set(bag, at, n, side, leather='cuir_etui', horn='corne', brass='metal_laiton', cord='lacet', drop=0.055):
    """Écritoire de ceinture : l'étui à plumes et le cornet à encre, pendus par un cordon."""
    at, n, s = np.asarray(at, float), L.unit(np.asarray(n, float)), L.unit(np.asarray(side, float))
    down = np.array([0, -1.0, 0])
    a, b = at + down * drop - s * 0.014, at + down * (drop + 0.035) + s * 0.026
    O.lathe(bag, leather, a, down + n * 0.06, [(0.0005, -0.004), (0.0125, -0.002), (0.0145, 0.004), (0.0140, 0.040), (0.0152, 0.042), (0.0152, 0.050), (0.0136, 0.052), (0.0118, 0.140), (0.0105, 0.172), (0.0004, 0.176)], 10)
    for y in (0.0455, 0.150):
        O.lathe(bag, brass, a + (down + n * 0.06) * y, down + n * 0.06, [(0.0118, -0.004), (0.0162, -0.003), (0.0162, 0.003), (0.0118, 0.004)], 10)
    O.lathe(bag, horn, b, down + s * 0.10, [(0.0004, -0.004), (0.0165, -0.003), (0.0178, 0.004), (0.0160, 0.022), (0.0122, 0.040), (0.0060, 0.056), (0.0005, 0.062)], 10)
    O.lathe(bag, brass, b, down + s * 0.10, [(0.0004, -0.010), (0.0060, -0.009), (0.0176, -0.0045), (0.0190, 0.001), (0.0172, 0.004)], 10)
    for p in (a + down * -0.002, b + down * -0.008):
        K.rope(bag, cord, [at + n * 0.003, (at + p) / 2 + n * 0.007, p], 0.0020, 7, 4)


def girdle_book(h, bag, at, n, side, leather='cuir_livre', pages='papier_tranche', brass='metal_laiton', size=(0.074, 0.096, 0.030), drop=0.075):
    """Livre de ceinture : sa couverture de cuir se prolonge et se noue sous la ceinture."""
    at, n = np.asarray(at, float), L.unit(np.asarray(n, float))
    s = L.unit(np.asarray(side, float) - n * (np.asarray(side, float) @ n))
    w, tall, deep = size
    c = at + np.array([0, -drop - tall / 2, 0]) + n * (deep / 2 + 0.004)
    up = np.array([0, 1.0, 0])
    section(bag, pages, [c - up * (tall / 2 - 0.003), c + up * (tall / 2 - 0.003)], w / 2 - 0.003, deep / 2 - 0.003, n, 12, power=8.0)
    for k in (-1, 1):                                                       # les plats, puis le dos
        section(bag, leather, [c + n * k * (deep / 2 - 0.0015) - up * tall / 2, c + n * k * (deep / 2 - 0.0015) + up * tall / 2], w / 2, 0.0028, n, 10, power=8.0)
    section(bag, leather, [c - s * w / 2 - up * tall / 2, c - s * w / 2 + up * tall / 2], 0.0045, deep / 2, n, 10, power=3.0)
    for y in (-0.28, 0.28):                                                 # fermoirs
        section(bag, brass, [c + s * w / 2 + up * tall * y - n * deep * 0.56, c + s * w / 2 + up * tall * y + n * deep * 0.56], 0.0045, 0.0016, s, 8, power=4.0)
    top = c + up * tall / 2                                                 # la peau froncée, et son nœud
    O.lathe(bag, leather, top - up * 0.004, L.unit(at - top + up * 0.01), [(w * 0.46, 0.0), (w * 0.34, 0.016), (w * 0.20, 0.036), (0.0085, 0.056), (0.0130, 0.066), (0.0150, 0.073), (0.0110, 0.080), (0.0005, 0.083)], 14, tuple(s), wobble=lambda t, k: (1 + 0.10 * np.sin(7 * t)) * np.where(k < 3, np.hypot(np.cos(t), 0.45 * np.sin(t)) ** 0.8, 1.0))


# --- Mer -----------------------------------------------------------------------------

def chart(bag, mat='parchemin_carte', cord='lacet', long=0.40, r=0.0215, low=-0.170):
    """Carte marine roulée le long de z, un pan qui bâille."""
    turn = np.linspace(0, 2.25 * math.tau, 44)
    rad = r * (0.62 + 0.38 * turn / turn[-1])
    rad[-7:] += np.linspace(0, 0.012, 7)
    z = np.linspace(low, low + long, 11)
    P = np.array([[[math.cos(a) * q * (1 + 0.03 * math.sin(3 * j)), math.sin(a) * q, zz + 0.004 * math.sin(a * 0.5) * (1 if j in (0, 10) else 0)] for j, zz in enumerate(z)] for a, q in zip(turn, rad)])
    line = np.stack([np.cos(turn) * rad, np.sin(turn) * rad], 1)
    S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    panel(bag, mat, P, S, z, 0.0014)
    for k in (0.24, 0.80):
        zz = low + long * k
        K.closed_tube(bag, cord, [(math.cos(a) * (r + 0.0016), math.sin(a) * (r + 0.0016), zz + 0.002 * math.sin(2 * a)) for a in np.linspace(0, math.tau, 16, endpoint=False)], 0.0021, 5, (0, 0, 1), ref=K.CORD)


def chart_paint(seed=4):
    """Côtes, profondeurs, rumbs et rose des vents."""
    def paint(t):
        x, y = t.S, (t.V + 0.4) % 1.0 - 0.4
        n, m = Mt.noise(t, 12, 4, seed), Mt.noise(t, 90, 3, seed + 1)
        c = L.mix((178, 156, 114), (216, 200, 160), np.clip(0.6 + 0.5 * n + 0.15 * m, 0, 1))
        q = np.stack([x * 13, y * 13, 0 * x], 1).astype(F)
        land = L.fbm(q, 1.0, 5, seed + 3)
        c = L.mix(c, (120, 138, 132), L.step(0.02, -0.10, land) * 0.42)      # la mer, lavée de bleu
        c = L.mix(c, (150, 128, 78), L.step(0.06, 0.20, land) * 0.45)
        for lv, w, a in ((0.03, 0.013, 0.90), (-0.05, 0.007, 0.42), (-0.12, 0.007, 0.30)):
            c = L.mix(c, (58, 44, 36), L.step(w, w * 0.3, np.abs(land - lv)) * a)
        for ox, oy in ((0.205, 0.040), (0.120, -0.110)):                     # rumbs qui partent de deux roses
            a = np.arctan2(y - oy, x - ox)
            d = np.hypot(x - ox, y - oy)
            ray = np.abs(((a / math.tau * 16) % 1) - 0.5) * math.tau / 16 * d
            c = L.mix(c, (126, 52, 44), L.step(0.0011, 0.0005, math.pi / 16 * d - ray) * 0.45)
            star = d < 0.016 * (0.45 + 0.55 * np.abs(np.cos(a * 4)) ** 3)
            c = L.mix(c, (126, 46, 40), star * 0.85)
            c = L.mix(c, (58, 44, 36), L.step(0.0012, 0.0005, np.abs(d - 0.0185)) * 0.8)
        return c, (0.0002 * m).astype(F)
    return paint


def astrolabe(bag, at, normal, r=0.040, mat='metal_astrolabe', plain='metal_laiton', up=(0, 1, 0)):
    """Astrolabe de mer : disque gravé, anneau de suspension et alidade qui tourne."""
    n, u = L.unit(np.asarray(normal, float)), np.asarray(up, float)
    u = L.unit(u - n * (u @ n))
    s = np.cross(u, n)
    c = np.asarray(at, float)
    K.disc(bag, mat, c, n, u, r, 0.03, 26, 0.0050, (0.0, 0.78, 0.80, 1.0))
    for w in (0.62, 0.62 + math.pi):                                        # alidade
        d = s * math.cos(w) + u * math.sin(w)
        section(bag, plain, [c + n * 0.0042, c + n * 0.0042 + d * r * 0.55, c + n * 0.0042 + d * r * 0.93], [0.0042, 0.0034, 0.0016], 0.0011, n, 8, power=4.0)
    K.dome(bag, plain, c + n * 0.0050, n, 0.0045, 0.6, 8, 2)
    top = c + u * (r + 0.004)
    section(bag, plain, [c + u * r * 0.95, top + u * 0.004], [0.0100, 0.0050], 0.0022, n, 8, power=4.0)
    K.closed_tube(bag, plain, [top + u * 0.0085 + (u * math.cos(a) + n * math.sin(a)) * 0.0075 for a in np.linspace(0, math.tau, 14, endpoint=False)], 0.0014, 5, tuple(s))
    return top + u * 0.0160


def astrolabe_paint(r=0.040, seed=3):
    """Laiton gravé : graduations du bord, cercles excentrés, chiffres."""
    metal = lambda t: Mt.metal(t, (104, 78, 40), (214, 176, 104), seed, hammered=0.1)

    def paint(t):
        c, h = metal(t)
        x, y = t.V / r, (t.S - r) / r
        d, a = np.hypot(x, y), np.arctan2(y, x)
        cut = L.step(0.022, 0.010, np.abs(d - 0.79)) + L.step(0.016, 0.006, np.abs(d - 0.97))
        tick = np.abs(((a / math.tau * 36) % 1) - 0.5) > 0.44
        fine = np.abs(((a / math.tau * 108) % 1) - 0.5) > 0.40
        cut = cut + ((d > 0.80) & (d < 0.955) & tick) + ((d > 0.89) & (d < 0.955) & fine) * 0.8
        for ox, oy, q in ((0.0, 0.16, 0.50), (0.0, -0.20, 0.40), (0.0, 0.0, 0.30), (0.0, -0.05, 0.62)):
            cut = cut + L.step(0.020, 0.008, np.abs(np.hypot(x - ox, y - oy) - q)) * (d < 0.78)
        cut = np.clip(cut + L.step(0.014, 0.006, np.minimum(np.abs(x), np.abs(y))) * (d < 0.78), 0, 1)
        return L.mix(c, (52, 38, 24), cut * 0.72), h - 0.0005 * cut
    return paint


def narwhal(bag, top=-0.40, low=1.045, r=0.0135, ivory='ivoire_canne', metal='metal_argent', wood='bois_canne', turns=9.0):
    """Canne : pommeau d'argent, haut d'ivoire torsadé, bas de bois ferré."""
    n = 34
    z = np.linspace(top + 0.050, top + 0.62, n)
    a = np.arange(12) / 12 * math.tau
    rows = []
    for zz in z:
        f = (zz - z[0]) / (z[-1] - z[0])
        tw = f * turns * math.tau * 0.5
        rr = r * (1 - 0.10 * f) * (1 + 0.075 * np.cos(4 * (a - tw)))
        rows.append(np.stack([np.cos(a) * rr, np.sin(a) * rr, np.full(12, zz)], 1))
    bag.grid(ivory, np.array(rows), z - z[0], np.linspace(0, 1, 13) * math.tau * r, closed=True)
    O.lathe(bag, wood, (0, 0, z[-1] - 0.002), (0, 0, 1), [(0.0004, 0.0), (r * 0.86, 0.0005), (r * 0.80, 0.10), (r * 0.68, low - z[-1] - 0.045), (r * 0.66, low - z[-1] - 0.040)], 9)
    O.lathe(bag, metal, (0, 0, z[-1] - 0.016), (0, 0, 1), [(r * 0.90, 0.0), (r * 1.14, 0.003), (r * 1.14, 0.009), (r * 0.98, 0.012), (r * 0.98, 0.022), (r * 1.10, 0.026), (r * 1.06, 0.032), (r * 0.80, 0.034)], 12)
    O.lathe(bag, metal, (0, 0, low - 0.046), (0, 0, 1), [(r * 0.66, 0.0), (r * 0.80, 0.002), (r * 0.74, 0.036), (r * 0.40, 0.046), (0.0004, 0.048)], 9)
    O.lathe(bag, metal, (0, 0, top + 0.060), (0, 0, -1), [(r * 0.95, 0.0), (r * 1.22, 0.003), (r * 1.22, 0.012), (r * 0.92, 0.016), (r * 0.86, 0.024), (r * 1.35, 0.036), (r * 1.62, 0.050), (r * 1.45, 0.066), (r * 0.80, 0.076), (0.0004, 0.079)], 14)


# --- Toilette ------------------------------------------------------------------------

def mirror(bag, metal='metal_argent', glass='verre_miroir', r=0.056, neck=0.052, back=None):
    """Miroir à main : manche tourné le long de z, glace du côté +y, dos du côté -y, ciselé ou émaillé
    (back : la matière, voir enamel)."""
    O.lathe(bag, metal, (0, 0, 0.066), (0, 0, -1), [(0.0004, -0.004), (0.0088, 0.0), (0.0104, 0.008), (0.0070, 0.016), (0.0066, 0.050), (0.0076, 0.090), (0.0060, 0.104), (0.0098, 0.110), (0.0060, 0.118), (0.0048, 0.124)], 10)
    c = np.array([0, 0, -neck - r])
    K.disc(bag, metal, c - [0, 0.0008, 0], (0, -1, 0), (0, 0, -1), r, 0.02 if back else 0.16, 24, 0.0048, (0.0, 0.40, 0.72, 0.92, 1.0))
    if back:
        K.disc(bag, back, c - [0, 0.0030, 0], (0, -1, 0), (0, 0, -1), r * 0.84, 0.06, 24, 0.0010, (0.0, 0.5, 0.8, 1.0))
        K.closed_tube(bag, metal, [c + [math.sin(a) * r * 0.90, -0.0040, math.cos(a) * r * 0.90] for a in np.linspace(0, math.tau, 24, endpoint=False)], 0.0036, 5, (0, 1, 0), ref=K.CORD)
    K.disc(bag, glass, c + [0, 0.0030, 0], (0, 1, 0), (0, 0, -1), r * 0.84, 0.02, 24, 0.0010, (0.0, 0.6, 1.0))
    K.closed_tube(bag, metal, [c + [math.sin(a) * r * 0.93, 0.0022, math.cos(a) * r * 0.93] for a in np.linspace(0, math.tau, 26, endpoint=False)], 0.0052, 6, (0, 1, 0), ref=K.CORD)
    for a in np.linspace(0, math.tau, 8, endpoint=False):                    # perles du cadre
        K.ball(bag, metal, c + [math.sin(a) * (r + 0.005), 0.0010, math.cos(a) * (r + 0.005)], 0.0046, (0, 1, 0), 4, 7)
    return c


def mirror_paint(low=(74, 82, 86), high=(196, 204, 200)):
    """Glace d'étain poli : un ciel pâle, un reflet en biais, le bord terni."""
    def paint(t):
        x, y = t.V, t.S - 0.047
        d = np.hypot(x, y) / 0.047
        c = L.mix(low, high, np.clip(0.55 - 6.0 * y + 0.10 * Mt.noise(t, 30, 3, 4), 0, 1))
        for at, w, a in ((-0.010, 0.0065, 0.75), (0.006, 0.0026, 0.55)):     # reflets en biais
            c = L.mix(c, (232, 236, 230), L.step(w, w * 0.4, np.abs((x + y) * 0.7071 - at)) * a)
        return L.mix(c, (70, 66, 60), L.step(0.80, 1.02, d) * 0.55), np.zeros(len(t), F)
    return paint


def enamel(field, petal, gold, r=0.047):
    """Dos de miroir en émail cloisonné : une rose à huit pétales, un rang de perles, filets d'or."""
    def paint(t):
        x, y = t.V, t.S - r
        d, a = np.hypot(x, y) / r, np.arctan2(y, x)
        edge = 0.34 + 0.26 * np.abs(np.cos(4 * a)) ** 0.6                                                # bord des pétales
        c = L.mix(np.asarray(field, F), np.asarray(field, F) * 1.35, np.clip(0.5 + 0.8 * Mt.noise(t, 60, 3, 5), 0, 1))
        c = L.mix(c, L.mix(np.asarray(petal, F) * 0.72, petal, np.clip(d / 0.5, 0, 1)), L.step(edge + 0.02, edge - 0.02, d))
        line = np.maximum(L.step(0.030, 0.014, np.abs(d - edge)), np.maximum(L.step(0.026, 0.012, np.abs(d - 0.72)), L.step(0.16, 0.14, d)))
        line = np.maximum(line, L.step(0.030, 0.012, np.abs(np.sin(8 * a)) * d * 0.22) * (d < edge) * (d > 0.14))      # nervures
        bead = np.hypot((d - 0.86) * r, ((a / math.tau * 20) % 1 - 0.5) * math.tau * 0.86 * r / 20)
        c = L.mix(c, petal, L.step(0.0030, 0.0022, bead))
        return L.mix(c, gold, line), (0.0006 * line).astype(F)
    return paint


def glove(bag, mat, at, down, face, size=1.0, spread=0.10, bend=0.0):
    """Gant de peau vide, pendu par sa manchette. down : vers les doigts ; face : le dos du gant."""
    d, n = L.unit(np.asarray(down, float)), L.unit(np.asarray(face, float))
    n = L.unit(n - d * (n @ d))
    s = np.cross(d, n)
    p = np.asarray(at, float)
    q = lambda x, y, z=0.0: p + s * x * size + d * y * size + n * (z + bend * y * y * 6) * size
    section(bag, mat, [q(0, -0.004), q(0, 0.020), q(0, 0.052), q(0, 0.070), q(0, 0.105), q(0, 0.128)], np.array([0.046, 0.044, 0.034, 0.033, 0.041, 0.038]) * size, np.array([0.010, 0.011, 0.012, 0.012, 0.013, 0.010]) * size, n, 14, power=3.0)
    for x, ln, a in ((-0.030, 0.052, -0.16), (-0.010, 0.062, -0.05), (0.011, 0.060, 0.06), (0.030, 0.048, 0.18)):
        b, tip = q(x, 0.118), q(x + math.sin(a) * ln + spread * x, 0.122 + ln, 0.004)
        L.tube(bag, mat, [b, (b + tip) / 2 + n * 0.003 * size, tip], np.array([0.0105, 0.0098, 0.0062]) * size, 7, n=5, flat=0.72, up=tuple(n))
    L.tube(bag, mat, [q(-0.032, 0.064), q(-0.050, 0.086), q(-0.058, 0.114, 0.004)], np.array([0.0125, 0.0110, 0.0068]) * size, 7, n=5, flat=0.75, up=tuple(n))
