"""Matières peintes des habitants : peau humaine, yeux, étoffes, broderies, mailles, métaux, osier.

Une recette reçoit les points de texture (opus_peinture.Texels) et rend (couleurs 0-255, relief en
mètres). Pour les étoffes, S et V sont des mètres de tissu : S descend, V fait le tour."""
import math

import numpy as np

import opus_anatomie as A
import opus_lib as L
import opus_matieres as M

F = np.float32

# Teints : clair, foncé, rouge (joues, nez), ombre (cernes, creux).
TONES = {
    'pale': ((214, 172, 146), (184, 134, 108), (200, 108, 92), (132, 92, 84)),
    'clair': ((204, 157, 125), (168, 118, 88), (190, 98, 78), (118, 80, 70)),
    'halé': ((192, 142, 106), (152, 102, 72), (176, 88, 64), (104, 68, 56)),
    'mat': ((172, 122, 88), (132, 86, 58), (152, 76, 56), (88, 56, 44)),
    'brun': ((128, 84, 58), (92, 56, 38), (122, 58, 42), (58, 36, 30)),
    'noir': ((96, 62, 44), (64, 40, 28), (98, 46, 36), (40, 25, 20)),
}


def noise(t, freq, octaves=3, seed=0):
    return L.pmap(lambda p: L.fbm(p, freq, octaves, seed), t.P)


def skin(t, tone='clair', age=0.3, seed=0, red=0.5, dirt=0.0, freckles=0.0, spots=0.0, veins=0.0, hairy=0.0, base=None, freckle_at=1.0):
    """Peau humaine, sans les traits du visage. red : rougeurs ; dirt : crasse dans les creux."""
    hi, lo, blush, deep = (np.asarray(c, F) for c in (base or TONES[tone]))
    a, b = noise(t, 14, 4, seed + 1), noise(t, 5, 2, seed + 2)
    even = 0.30 + 0.70 * min(age / 0.6, 1.0)                    # une peau jeune est plus unie
    c = L.mix(lo, hi, 1 - (1 - L.step(-0.75, 0.35, a + 0.4 * b)) * even)
    c = L.mix(c, blush, np.clip(0.10 + 0.55 * noise(t, 22, 3, seed + 3), 0, 1) * red * 0.55)
    # grain : pores et fines ridules croisées, jamais des points noirs
    p1, p2, k = L.pmap(lambda p: L.cells(p, 520, seed + 4), t.P)
    fine = t.fine(0.0016)
    seam = L.step(0.22, 0.0, p2 - p1) * fine
    c = c * (1 - 0.035 * seam + 0.035 * (k - 0.5) * fine)[:, None]
    h = -0.00008 * seam + 0.00012 * a
    if age > 0.35:
        q = min((age - 0.35) * 1.5, 1.0)
        ln = L.step(0.80, 0.97, L.pmap(lambda p: L.ridges(p + 0.004 * L.gnoise(p * 40, seed + 6)[:, None], np.array([42, 120, 42], F), 2, seed + 5), t.P)) * t.fine(0.0022)
        c = c * (1 - 0.13 * q * ln)[:, None]
        h = h - 0.00025 * q * ln
    if freckles:                                 # taches de rousseur : petites, serrées, jamais noires
        tan = L.mix(lo, hi, 0.30) * np.array((0.90, 0.78, 0.68), F)
        for freq, big, share in ((300, 0.36, 0.45), (200, 0.27, 0.62)):
            d, _, k = L.pmap(lambda p: L.cells(p, freq, seed + 7 + freq), t.P)
            on = L.step(big * k, big * k * 0.35, d) * (k > share) * L.step(-0.35, 0.30, noise(t, 34, 2, seed + 9))
            c = L.mix(c, tan, np.clip(on * freckles * freckle_at, 0, 1) * 0.72)
    if spots:
        d, _, k = L.pmap(lambda p: L.cells(p + 0.004 * L.gnoise(p * 90, seed + 9)[:, None], 62, seed + 8), t.P)
        c = L.mix(c, lo * F(0.70), L.step(0.34 * k, 0.34 * k - 0.14, d) * (k > 0.62) * spots * 0.55)
    if veins:
        v = L.step(0.90, 0.985, L.pmap(lambda p: L.ridges(p + 0.012 * L.gnoise(p * 24, seed + 10)[:, None], 26, 1, seed + 11), t.P))
        c = L.mix(c, c * np.array((0.80, 0.88, 0.98), F), v * veins * 0.8)
        h = h + 0.0005 * v * veins
    if hairy:
        q = np.stack([t.P[:, 0] * 900, t.P[:, 1] * 110, t.P[:, 2] * 900], 1).astype(F)
        s = L.step(0.55, 0.85, L.gnoise(q, seed + 12)) * t.fine(0.0014)
        c = c * (1 - 0.35 * s * hairy)[:, None]
    # creux plus rouges et plus sombres, bosses un peu plus claires
    c = L.mix(c, deep, L.step(-60, -650, t.C1) * 0.55)
    c = L.mix(c, np.minimum(hi * F(1.06), 255), L.step(60, 420, t.C1) * 0.35)
    if dirt:
        w = L.step(-0.15, 0.40, noise(t, 9, 4, seed + 13) - 0.0012 * np.clip(t.C1, -300, 300)) * dirt
        c = L.mix(c, c * np.array((0.56, 0.48, 0.42), F), w * 0.75)
    return c, h


def _band(x, a, b, soft):
    return L.step(a - soft, a + soft, x) * L.step(b + soft, b - soft, x)


def face(t, head, tone='clair', seed=0, red=0.6, beard=0.0, beard_color=(70, 58, 52), brows=(62, 44, 32), brow_size=1.0, lips=None, dirt=0.0,
         freckles=0.0, spots=0.0, tired=0.4, makeup=0.0, drunk=0.0, brow_grey=0.0, scars=(), lash=1.0, base=None):
    """Le visage d'une tête (visage.Head) : joues, lèvres, cernes, sourcils, barbe naissante."""
    p = head.face
    age = p['age']
    hi, lo, blush, deep = (np.asarray(c, F) for c in (base or TONES[tone]))
    x, y, f = head.local(t.P)
    ax = np.abs(x)
    nose = L.step(74, 26, np.hypot(ax * 0.85, (y + 14) * 1.25)) * (f > 30)     # surtout le nez et les pommettes
    c, h = skin(t, tone, age, seed, red * 0.6, dirt * 0.7, freckles, spots, 0.0, base=base, freckle_at=0.14 + 1.05 * nose)
    n1, n2 = noise(t, 40, 3, seed + 21), noise(t, 120, 2, seed + 22)
    nose_y = -37 * p['long'] - p['nose_long'] + p['tip_up']

    def spot(cx, cy, cf, rx, ry, rf, power, color, soft=0.7):
        nonlocal c
        d = np.sqrt(((ax - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((f - cf) / rf) ** 2)
        c = L.mix(c, color, L.step(1.0, 1 - soft, d + 0.18 * n1) * power)
    spot(42, -30 * p['long'], 74, 26, 20, 30, 0.50 * red + 0.4 * drunk, blush)             # joues
    spot(0, nose_y, 108, 15, 14, 18, 0.45 * red + 0.75 * drunk, blush)                      # nez
    spot(0, -103 * p['long'], 92, 18, 13, 18, 0.22 * red, blush)
    spot(72, -8, -8, 14, 34, 28, 0.42, blush)                                               # oreilles
    spot(0, 45, 92, 46, 26, 30, 0.16, np.minimum(hi * np.array((1.03, 1.02, 0.96), F), 255))
    spot(0, -4, 100, 6, 30, 16, 0.22, np.minimum(hi * F(1.07), 255))                         # arête
    if drunk:                                                                                # petites veines
        v = L.step(0.86, 0.97, L.pmap(lambda q: L.ridges(q + 0.003 * L.gnoise(q * 90, seed + 41)[:, None], 130, 1, seed + 40), t.P)) * t.fine(0.0011)
        on = np.clip(L.step(30, 8, np.hypot(ax - 40, (y + 30) * 1.2)) + L.step(20, 6, np.hypot(ax, y - nose_y)), 0, 1)
        c = L.mix(c, (150, 44, 44), v * on * drunk * 0.55)
    e = head.eye_shape
    ex, a_, slant = e['ex'], e['a'], e['slant']
    u, w = (ax - ex) / a_, y - (ax - ex) * slant
    # orbites et cernes
    spot(ex - 10, -6, 84, 13, 9, 14, 0.30 * tired + 0.10 * age, deep)
    spot(ex + 2, -11, 84, 18, 7, 16, 0.55 * tired, L.mix(deep, (120, 92, 108), 0.35))
    spot(ex, 9, 84, 20, 8, 16, 0.24 + 0.20 * makeup, deep * F(0.95))
    # bord des paupières : rose dedans, trait de cils dehors
    up = e['hu'] * (1 - np.abs(np.clip(u, -1, 1)) ** 2.3) - 0.4
    low = -e['hl'] * (1 - np.abs(np.clip(u, -1, 1)) ** 2.1) - 0.4
    near = (np.abs(u) < 1.12) & (f > 55)
    c = L.mix(c, (176, 96, 84), near * np.clip(L.step(1.5, 0.2, np.abs(w - up)) + L.step(1.6, 0.3, np.abs(w - low)), 0, 1) * 0.55)
    line = np.exp(-(((w - up - 1.0) / (0.85 + 0.55 * makeup)) ** 2)) * L.step(1.14, 0.9, np.abs(u))
    c = L.mix(c, (34, 24, 22), near * line * (0.62 + 0.30 * makeup) * lash)
    line = np.exp(-(((w - low + 0.9) / 0.7) ** 2)) * L.step(1.05, 0.7, np.abs(u)) * L.step(-0.7, 0.3, u)
    c = L.mix(c, (52, 36, 32), near * line * (0.26 + 0.35 * makeup) * lash)
    # lèvres
    mw, my, g, sm = head.mouth
    cor = my + 6.5 * sm - 0.5
    mu = np.clip(ax / mw, 0, 1.2)
    mid = my + (cor - my) * mu ** 2
    top = (4.2 + 4.6 * (0.5 + 0.5 * p['lip_up'])) * np.clip(1 - mu ** 2.2, 0, 1) - 1.5 * np.exp(-((x / 3.2) ** 2))
    bot = (6.2 + 4.6 * (0.5 + 0.5 * p['lip_low'])) * np.clip(1 - mu ** 2.0, 0, 1) ** 0.75 + g
    dy = y - mid
    lip = L.step(top + 0.9, top - 1.1, dy + 0.5 * n2) * L.step(-bot - 1.2, -bot + 1.4, dy + 0.5 * n2) * (f > 70) * (mu < 1.05)
    color = np.asarray(lips if lips is not None else L.mix(blush, deep, 0.25), F)
    crease = L.gnoise(np.stack([x * 1.6, y * 0.10, f * 0], 1).astype(F), seed + 23)
    c = L.mix(c, color * (0.94 + 0.12 * crease)[:, None], lip * (0.72 if lips is None else 0.86))
    c = L.mix(c, np.minimum(color * 1.28 + 10, 255), lip * np.exp(-(((dy + 0.62 * bot) / 2.0) ** 2)) * np.clip(1 - mu, 0, 1) * 0.35)
    inside = np.exp(-((dy / 1.1) ** 2)) * (mu < 1.02) * (f > 70) * (g < 0.5)
    c = L.mix(c, (70, 30, 28), inside * 0.80)
    if g >= 0.5:                                                                             # bouche ouverte : le fond
        hole = (dy < 1.2 + 0.3 * g) & (dy > -g * 1.3 - 1.0) & (mu < 0.82) & (t.N[:, 2] * -1 < 0.75) & (f < 92 - 2 * g)
        c = L.mix(c, (56, 20, 20), hole * 0.92)
    # narines
    hole = L.step(5.6, 3.0, np.hypot((ax - 6.6 * p['nose_wide']) * 1.0, (y - (nose_y - 11.5)) * 1.0)) * (t.N[:, 1] < 0.1) * (f > 92)
    c = L.mix(c, (52, 26, 24), hole * 0.75)
    # sourcils peints : base des poils modelés, ou sourcils fins
    if brow_size:
        by = 18.5 + p['brow_y']
        arch = by + 3.4 * np.sin(np.clip((ax - 9) / 40, 0, 1) * math.pi * 0.72) - 3.5 * np.clip((ax - 36) / 16, 0, 1) + 0.8 * p['brow_tail'] * np.clip((ax - 24) / 26, 0, 1) - 3.0 * p['frown'] * np.clip(1 - (ax - 8) / 16, 0, 1)
        thick = 3.6 * brow_size * np.clip((ax - 6) / 6, 0, 1) * np.clip((54 - ax) / 26, 0, 1) ** 0.7
        s = L.gnoise(np.stack([(x * 0.55 + y * np.sign(x) * 0.95) * 1.05, (y * 0.5 - ax * 0.4) * 0.20, f * 0.02], 1).astype(F), seed + 24)
        on = L.step(thick + 0.8, thick - 1.4, np.abs(y - arch) + 1.0 * s) * L.step(0.15, 1.1, thick) * (f > 40)
        tint = L.mix(brows, (168, 162, 154), np.clip(brow_grey * (0.7 + 0.6 * s), 0, 1))
        c = L.mix(c, tint * (0.95 + 0.25 * s)[:, None], on * (0.62 + 0.30 * L.step(-0.3, 0.5, s)))
        h = h + 0.0003 * on * s
    # barbe naissante
    if beard:
        zone = np.interp(ax, [0, 12, 28, 44, 60, 72], [-56, -54, -60, -50, -34, -14]).astype(F) * F(p['long'])
        on = L.step(zone + 5, zone - 7, y) * L.step(-26, -10, f) * L.step(-150, -122, y) * (1 - lip) * (0.85 + 0.4 * n1)
        q = np.stack([x * 1.25, y * 0.62, f * 1.25], 1).astype(F)
        d, _, k = L.pmap(lambda v: L.cells(v, 1.0, seed + 25), q)
        dot = L.step(0.42, 0.18, d) * t.fine(0.0009)
        c = L.mix(c, L.mix(c, beard_color, 0.55), on * beard * 0.62)
        c = L.mix(c, beard_color, on * dot * beard * 0.75)
        h = h + 0.00016 * on * dot
    # rides fines peintes, plus nombreuses avec l'âge
    if age > 0.3:
        q = min((age - 0.3) * 1.35, 1.0)
        for j, ln in enumerate(fine_lines(head)):
            c, h = A.lines(t, c, h, [(ln[0], ln[1] / 1000 * head.scale, 0.0004 * q * ln[2])], 1 - 0.22 * q, seed + 30 + j)
    for pts, width in scars:
        c, h = A.scar(t, c, h, head.skin(pts, 18), width / 1000, tuple(np.minimum(hi * 1.06, 255)), seed=seed + 60)
    return c, h


def fine_lines(head):
    """Rides trop fines pour la sculpture : (points, largeur mm, force)."""
    if hasattr(head, 'lines'):
        return head.lines
    e, p = head.eye_shape, head.face
    ex, a = e['ex'], e['a']
    out = []
    rnd = np.random.default_rng(5)
    for s in (-1, 1):
        for j in range(3):                                                   # sous les yeux
            y0 = -9.5 - 2.6 * j
            out.append(([(s * (ex - 11 + j), y0 + 1.5, 86), (s * (ex + 2), y0 - 2.4, 86), (s * (ex + 15), y0 + rnd.uniform(0, 2), 78)], 0.70, 0.40))
        for j, dy in enumerate((8, 2, -5, -12)):                              # pattes d'oie
            out.append(([(s * (ex + a + 3), dy * 0.4, 75), (s * (ex + a + 11), dy * 0.9, 65), (s * (ex + a + 18 + rnd.uniform(-3, 4)), dy * 1.7 - 1, 54)], 0.80, 0.42))
        for j in range(4):                                                   # joues
            out.append(([(s * (52 - 4 * j), -34 - 7 * j, 66), (s * (50 - 4 * j), -52 - 8 * j, 66), (s * (44 - 4 * j), -68 - 7 * j, 66)], 0.80, 0.25))
    for j, y0 in enumerate((32, 42, 52, 61, 69)):                             # front
        w = 40 - 3 * j
        out.append(([(x_, y0 + 1.8 * math.sin(x_ * 0.11 + j * 2.2) - 0.002 * x_ * x_, 94 - 0.012 * x_ * x_) for x_ in np.linspace(-w, w, 9)], 0.7, 0.9))
    out.append(([(-30, -132, 30), (0, -138, 40), (30, -132, 30)], 0.8, 0.7))
    head.lines = [(head.skin(pts, 16), w, k) for pts, w, k in out]
    return head.lines


def eye(iris=((92, 116, 132), (54, 74, 92), (128, 118, 84)), white=(222, 214, 202), blind=0.0, red=0.25, look=(0.0, 0.0), pupil=0.105, size=0.285):
    """Œil : S est l'angle au centre de la pupille (0 à 1), V le tour. iris : clair, bord, cœur."""
    hi, rim, core = (np.asarray(c, F) for c in iris)

    def paint(t):
        s, a = t.S, t.V * math.tau
        x, y = s * np.cos(a), s * np.sin(a)
        q = np.stack([np.cos(a) * 9, np.sin(a) * 9, s * 5], 1).astype(F)
        ray = L.fbm(q, 1.0, 3, 5)
        r = s / size
        c = np.tile(np.asarray(white, F), (len(t), 1))
        vein = L.step(0.78, 0.96, L.ridges(np.stack([x * 9, y * 9, s * 0], 1).astype(F), 1.0, 2, 8)) * L.step(0.35, 0.60, s)
        c = L.mix(c, (190, 92, 84), vein * red * 0.6)
        c = L.mix(c, (206, 140, 126), L.step(0.44, 0.70, s) * (0.35 + 0.4 * red))
        ir = L.mix(core, hi, L.step(0.40, 0.72, r + 0.10 * ray)) * (0.86 + 0.42 * ray)[:, None]
        ir = L.mix(ir, rim, L.step(0.76, 0.99, r))
        ir = ir * (0.78 + 0.34 * L.step(0.3, -0.8, y / size))[:, None]          # plus clair en bas
        if blind:
            ir = L.mix(ir, (176, 186, 190), blind * 0.80)
        c = L.mix(c, ir, L.step(1.06, 0.97, r))
        c = L.mix(c, L.mix((14, 11, 11), (150, 162, 168), blind), L.step(pupil + 0.012, pupil - 0.008, s))
        glint = L.step(0.052, 0.034, np.hypot(x + 0.085, y - 0.105))
        c = L.mix(c, (250, 250, 246), glint * (0.95 - 0.5 * blind))
        c = L.mix(c, np.minimum(c * 1.35 + 12, 255), L.step(0.10, 0.04, np.hypot((x - 0.09) * 0.8, y + 0.13)) * 0.45)
        return c, np.zeros(len(t), F)
    return paint


# --- Étoffes ----------------------------------------------------------------------

def cloth(t, color, second=None, weave='toile', thread=0.0024, melange=0.5, wear=0.5, dirt=0.0, dirt_at=None, seed=0, pattern=None, fade=0.3, fold=1.0, dirt_color=(74, 62, 48), nap=0.0):
    """Étoffe teinte : trame, fils chinés, plis, usure, crasse. second : couleur des fils de trame ;
    pattern(S, V) -> (couleurs ou None, masque) ; dirt_at(points) : où elle se salit (0 à 1) ;
    nap : drap foulé, la trame disparaît sous le duvet."""
    base = np.asarray(color, F)
    two = np.asarray(second if second is not None else base * 0.80, F)
    a, b = noise(t, 7, 4, seed + 1), noise(t, 32, 3, seed + 2)
    c = np.tile(base, (len(t), 1))
    if pattern is not None:
        pc, w = pattern(t.S, t.V)
        c = L.mix(c, pc, w) if pc is not None else c * w[:, None]
    show = t.fine(thread * 1.35) * (1 - nap)
    S, V = t.S / thread, t.V / thread
    if weave == 'serge':
        d = np.sin(math.tau * (S + V) * 0.5)
        under = 0.5 + 0.5 * d
        rel = d
    elif weave == 'chevron':
        z = np.abs(((t.V / (thread * 11)) % 2) - 1) * 11
        d = np.sin(math.tau * (S * 0.5 + z * 0.5))
        under = 0.5 + 0.5 * d
        rel = d
    elif weave == 'maillon':                                                     # tricot
        d = np.sin(math.tau * V * 0.5) * 0.6 + 0.6 * np.sin(math.tau * (S * 0.5 + np.abs((V % 2) - 1) * 0.45))
        under = 0.5 + 0.45 * d
        rel = d
    else:
        d = np.sin(math.pi * S) * np.sin(math.pi * V)
        under = (d > 0).astype(F)
        rel = np.abs(np.sin(math.pi * S) * (d > 0) + np.sin(math.pi * V) * (d <= 0)) - 0.5
    c = L.mix(c, c * (two / np.maximum(base, 8))[None], np.clip(under, 0, 1) * (0.25 + 0.55 * show))
    warp = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([t.V / thread * 0.9, t.S * 26, t.S * 0], 1).astype(F))
    weft = L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([t.S / thread * 0.9, t.V * 26, t.S * 0], 1).astype(F))
    grain = L.pmap(lambda p: L.gnoise(p * 620, seed + 5), t.P)
    c = c * (1 + melange * (0.16 * warp + 0.14 * weft) + 0.10 * a + 0.07 * b + 0.05 * grain)[:, None]
    h = 0.00022 * rel * show + 0.00012 * (warp + weft) * melange + 0.0005 * b * 0.4
    if nap:
        fuzz = L.pmap(lambda p: L.fbm(p, np.array([260, 150, 260], F), 2, seed + 6), t.P)
        c = c * (1 + 0.13 * nap * fuzz)[:, None]
        h = h + 0.00025 * nap * fuzz
    # plis : fond plus sombre et plus saturé, crêtes passées
    c = L.mix(c, c * np.array((0.60, 0.60, 0.64), F), L.step(-12, -95, t.C2) * 0.62 * fold)
    c = L.mix(c, c * 0.62, L.step(-40, -420, t.C1) * 0.40 * fold)
    pale = np.minimum(c * 1.20 + 10, 255)
    c = L.mix(c, pale, L.step(14, 90, t.C2) * (0.30 + 0.35 * wear))
    c = L.mix(c, np.minimum(c * 1.16 + 16, 255), L.step(0.05, 0.45, a) * fade * 0.6)
    if wear > 0.4:
        rub = L.step(0.15, 0.42, noise(t, 18, 3, seed + 7) + np.clip(t.C1, -200, 300) * 0.0011)
        c = L.mix(c, np.minimum(c * 1.18 + 20, 255), rub * (wear - 0.4) * 0.85)
    if dirt:
        w = np.asarray(dirt_at(t.P), F) if dirt_at is not None else 0.35
        m = L.step(0.25, 0.75, w + 0.55 * noise(t, 12, 4, seed + 8) + 0.15 * warp)
        c = L.mix(c, np.asarray(dirt_color, F) * (0.85 + 0.35 * b)[:, None], m * dirt * 0.85)
    return c, h


def low(y0, y1):
    """Salissure qui monte du bas : pleine à y0, nulle à y1."""
    return lambda P: L.step(y1, y0, P[:, 1])


def seam(t, c, h, at, axis='V', width=0.0016, stitch=0.011, thread=(150, 132, 100), depth=0.0010, both=0.0, wide=None, limit=None):
    """Couture : gorge et points, à V = at (ou S = at). both : deux rangs écartés d'autant ;
    wide : tour de l'étoffe, pour passer la jointure ; limit(points) : où elle existe."""
    x, l = (t.V, t.S) if axis == 'V' else (t.S, t.V)
    d = x - at
    if wide:
        d = (d + wide / 2) % wide - wide / 2
    on = np.ones(len(t), F) if limit is None else np.asarray(limit(t), F)
    groove = np.exp(-((d / (width * 1.3)) ** 2)) * on
    c = c * (1 - 0.42 * groove)[:, None]
    h = h - depth * groove
    if stitch:
        for s in ((-both, both) if both else (0.0,)):
            ph = (l / stitch) % 1
            dash = L.step(0.14, 0.24, ph) * L.step(0.80, 0.70, ph)
            w = np.exp(-(((d - s) / (width * 0.62)) ** 2)) * dash * on
            c = L.mix(c, np.asarray(thread, F) * (0.9 + 0.14 * np.sin(ph * 30))[:, None], np.clip(w * 1.3, 0, 1) * 0.92)
            h = h + 0.0009 * w
            c = c * (1 - 0.35 * np.exp(-(((d - s) / (width * 1.0)) ** 2)) * (1 - dash) * on)[:, None]
    return c, h


def patch(t, c, h, s0, v0, ds, dv, color, seed=0, thread=(196, 180, 146), turn=0.0, wide=None, stitch=0.012, weave=0.0030, stripes=None):
    """Pièce cousue : rectangle irrégulier de tissu, bord replié et gros points."""
    dvv = t.V - v0
    if wide:
        dvv = (dvv + wide / 2) % wide - wide / 2
    x, y = dvv * math.cos(turn) - (t.S - s0) * math.sin(turn), dvv * math.sin(turn) + (t.S - s0) * math.cos(turn)
    n = L.gnoise(np.stack([x * 34, y * 34, 0 * x + seed], 1).astype(F), seed + 1)
    gap = np.maximum(np.abs(x) - dv / 2, np.abs(y) - ds / 2) + 0.0030 * n                # < 0 dedans
    m = np.nonzero(gap < 0.012)[0]
    if len(m) == 0:
        return c, h
    x, y, gap = x[m], y[m], gap[m]
    inside = L.step(0.0010, -0.0010, gap)
    base = np.tile(np.asarray(color, F), (len(m), 1))
    if stripes is not None:
        base = L.mix(base, stripes[0], (np.sin(math.tau * x / stripes[1]) > 0.2).astype(F))
    w1 = L.gnoise(np.stack([x / weave, y * 24, 0 * x], 1).astype(F), seed + 2)
    w2 = L.gnoise(np.stack([x * 24, y / weave, 0 * x], 1).astype(F), seed + 3)
    a = L.fbm(t.P[m], 20, 3, seed + 4)
    base = base * (1 + 0.15 * w1 + 0.13 * w2 + 0.16 * a)[:, None]
    # plis du dessous repris, bord épais, ombre portée
    base = L.mix(base, base * 0.62, L.step(-12, -95, t.C2[m]) * 0.5)
    edge = np.exp(-(((gap + 0.0035) / 0.0026) ** 2))
    base = np.minimum(base * (1 + 0.16 * edge)[:, None], 255)
    around = L.step(0.0055, 0.0, gap) * (1 - inside)
    cc = c[m] * (1 - 0.45 * around)[:, None]
    cc = L.mix(cc, base, inside)
    hh = h[m] + inside * (0.0011 + 0.0006 * edge + 0.00012 * (w1 + w2))
    # points passés par-dessus le bord
    per = np.where(np.abs(x) - dv / 2 > np.abs(y) - ds / 2, y, x)
    ph = (per / stitch) % 1
    tick = L.step(0.36, 0.42, ph) * L.step(0.64, 0.58, ph) * L.step(0.0062, 0.0050, np.abs(gap + 0.0012))
    cc = L.mix(cc, thread, tick * 0.92)
    hh = hh + 0.0009 * tick
    c[m], h[m] = cc, hh
    return c, h


def tear(t, c, h, s0, v0, size, seed=0, under=(46, 36, 30), wide=None, long_=1.6, edge=(196, 182, 152)):
    """Accroc effiloché : trou sombre, bords clairs et fils."""
    dv = t.V - v0
    if wide:
        dv = (dv + wide / 2) % wide - wide / 2
    m = np.nonzero((np.abs(dv) < size * 2.4) & (np.abs(t.S - s0) < size * 2.4 * long_))[0]
    if len(m) == 0:
        return c, h
    x, y = dv[m] / size, (t.S[m] - s0) / (size * long_)
    n = L.fbm(np.stack([x * 1.3, y * 1.3, 0 * x + seed], 1).astype(F), 1.0, 3, seed)
    r = np.hypot(x, y) + 0.75 * n
    threads = L.gnoise(np.stack([dv[m] * 700, t.S[m] * 30, 0 * x], 1).astype(F), seed + 1)
    hole = L.step(0.62, 0.52, r - 0.16 * (threads > 0.35))
    rim = np.exp(-(((r - 0.70) / 0.13) ** 2))
    cc = L.mix(c[m], edge, rim * (0.45 + 0.45 * (threads > 0)))
    c[m] = L.mix(cc, np.asarray(under, F) * (1 + 0.2 * threads)[:, None], hole * 0.95)
    h[m] = h[m] - 0.0016 * hole + 0.0004 * rim
    return c, h


# --- Motifs : rendent (couleurs, masque) en fonction de (S, V) ---------------------

def stripes(color, period, share=0.4, axis='V', soft=0.03, phase=0.0):
    def paint(S, V):
        x = ((V if axis == 'V' else S) / period + phase) % 1
        w = L.step(0.5 - share / 2 - soft, 0.5 - share / 2 + soft, x) * L.step(0.5 + share / 2 + soft, 0.5 + share / 2 - soft, x)
        return np.tile(np.asarray(color, F), (len(S), 1)), w * 0.92
    return paint


def damask(color, cell=0.115, soft=0.030, share=1.0):
    """Damas : grands fleurons ton sur ton dans un réseau en ogive. color : le ton brillant."""
    def paint(S, V):
        u, v = V / cell, S / (cell * 1.45)
        row = np.floor(v + 0.5)
        x = ((u + 0.5 * (row % 2) + 0.5) % 1) - 0.5                          # un rang sur deux décalé
        y = v - row
        r, a = np.hypot(x * 1.25, y), np.arctan2(x * 1.25, -y)
        leaf = 0.30 + 0.085 * np.cos(5 * a) + 0.055 * np.cos(2 * a)          # la fleur
        d = np.minimum(np.abs(r - leaf * 0.52) - 0.030, np.where(r < leaf, np.maximum(leaf * 0.68 - r, r - leaf), r - leaf))
        d = np.minimum(d, np.hypot(x * 1.25, y) - 0.055)
        net = np.abs(np.abs(x) - 0.5 * (0.5 + 0.5 * np.cos(y * math.tau)) * 0.98) - 0.020      # l'ogive
        bud = np.hypot((np.abs(x) - 0.5) * 1.2, (np.abs(y) - 0.5)) - 0.075
        d = np.minimum(np.minimum(d, net), bud)
        return np.tile(np.asarray(color, F), (len(S), 1)), L.step(soft, -soft, d) * 0.85 * share
    return paint


def slashed(t, cloth_, under, wide, count=9, share=0.60, edge=(170, 142, 92), s0=0.0, s1=1.0, seed=3):
    """Manche à crevés : bandes d'étoffe (cloth_ : (couleur, relief)) entre lesquelles bouffe un linge
    clair (under), entre S = s0 et s1 (m). Rend (couleur, relief)."""
    c, h = cloth_
    ph = (t.V / wide * count) % 1
    e = (np.abs(ph - 0.5) * 2 - share) / (1 - share)                         # < 0 sur la bande, 0 à 1 dans la fente
    span = L.step(s0, s0 + 0.018, t.S) * L.step(s1, s1 - 0.018, t.S)
    close = 0.55 * (1 - span)                                                # les fentes finissent en pointe
    e = np.where(span > 0, e - close * 2, -1)
    m = L.step(-0.02, 0.10, e)
    puff = np.sin(t.S * 210 + 2.2 * np.floor(t.V / wide * count + 0.5) + 1.6 * noise(t, 40, 2, seed))
    lin = np.tile(np.asarray(under, F), (len(t), 1)) * (0.88 + 0.14 * puff)[:, None]
    c = L.mix(c, lin, m)
    h = np.where(m > 0.5, 0.0008 * puff - 0.0012, h + 0.0010)
    rim = np.exp(-(((e + 0.10) / 0.075) ** 2)) * (span > 0.02)
    c = L.mix(c, edge, np.clip(rim * 1.1, 0, 1) * 0.9)
    return c, (h + 0.0005 * rim).astype(F)


def tartan(base, bands, sett):
    """Carreaux de laine : bands = [(position, largeur, couleur, force)...] en parts du sett (m)."""
    base = np.asarray(base, F)

    def paint(S, V):
        c = np.tile(base, (len(S), 1))
        for x in (S, V):
            u = (x / sett) % 1
            for at, wide, color, power in bands:
                d = np.abs((u - at + 0.5) % 1 - 0.5)
                c = L.mix(c, color, L.step(wide / 2 + 0.008, wide / 2 - 0.008, d) * power * 0.62)
        return c, np.ones(len(S), F)
    return paint


def several(*patterns):
    """Superpose des motifs (le dernier dessus)."""
    def paint(S, V):
        c, w = patterns[0](S, V)
        c, w = c.copy(), w.copy()
        for q in patterns[1:]:
            c2, w2 = q(S, V)
            c = L.mix(c, c2, np.where(w > 0, w2, 1.0))
            w = np.maximum(w, w2)
        return c, w
    return paint


def _dist_poly(x, y, pts, closed=False):
    pts = list(pts) + ([pts[0]] if closed else [])
    d = np.full(len(x), 9.0, F)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ex, ey = bx - ax, by - ay
        k = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - k * ex, y - ay - k * ey))
    return d


MOTIFS = {  # frises : distance au trait dans une case de -0,5 à 0,5 (x le long, y en travers)
    'losanges': lambda x, y: np.minimum(np.abs(np.abs(x) + np.abs(y) - 0.40), np.hypot(x, y) - 0.10),
    'vagues': lambda x, y: np.abs(y - 0.22 * np.sin(x * math.tau)),
    'chevrons': lambda x, y: np.abs(y - 0.55 * (np.abs(x) - 0.25)),
    'noeuds': lambda x, y: np.minimum(np.abs(y - 0.24 * np.sin(x * math.tau)), np.abs(y + 0.24 * np.sin(x * math.tau))),
    'croix': lambda x, y: np.minimum(np.maximum(np.abs(x) - 0.30, np.abs(y)), np.maximum(np.abs(y) - 0.30, np.abs(x))),
    'feuilles': lambda x, y: np.minimum(np.abs(y - 0.16 * np.sin(x * math.tau)), np.minimum(np.hypot((x - 0.25) * 1.3, (y + 0.10) * 2.2 + (x - 0.25)) - 0.16, np.hypot((x + 0.25) * 1.3, (y - 0.10) * 2.2 + (x + 0.25)) - 0.16)),
    'points': lambda x, y: np.hypot(x, y) - 0.16,
    'alveoles': lambda x, y: np.abs(np.maximum(np.abs(x) * 0.866 + np.abs(y) * 0.5, np.abs(y)) - 0.36),
    'grecque': lambda x, y: _dist_poly(x, y, [(-0.5, 0.3), (0.3, 0.3), (0.3, -0.3), (-0.2, -0.3), (-0.2, 0.05), (0.06, 0.05)]),
    'etoiles': lambda x, y: np.minimum(np.maximum(np.abs(x) - 0.34, np.abs(y) - 0.02 - 0.05 * (1 - np.abs(x) * 2)), np.minimum(np.maximum(np.abs(y) - 0.34, np.abs(x) - 0.02 - 0.05 * (1 - np.abs(y) * 2)), np.maximum(np.abs(np.abs(x) - np.abs(y)) - 0.03, np.hypot(x, y) - 0.26))),
}


def embroidery(t, c, h, at, width, motif, thread, ground=None, axis='S', cell=None, edge=None, raise_=0.0007, limit=None, wide=None, shine=0.35, line=0.07):
    """Galon brodé, à S (ou V) = at, large de width. motif : clé de MOTIFS ; ground : couleur du
    fond ; edge : couleur des deux lisérés ; limit(points) : masque."""
    x, l = (t.S, t.V) if axis == 'S' else (t.V, t.S)
    d = x - at
    if wide and axis == 'V':
        d = (d + wide / 2) % wide - wide / 2
    m = np.nonzero(np.abs(d) < width * 0.62)[0]
    if len(m) == 0:
        return c, h
    on = np.ones(len(m), F) if limit is None else np.asarray(limit(t), F)[m]
    y = d[m] / width
    cell = cell or width
    if wide and axis == 'S':
        cell = wide / max(round(wide / cell), 1)
    u = (l[m] / cell) % 1 - 0.5
    cc, hh = c[m], h[m]
    tw = L.gnoise(np.stack([l[m] * 900, d[m] * 120, 0 * u], 1).astype(F), 3)
    band = L.step(0.52, 0.48, np.abs(y)) * on
    if ground is not None:
        g = np.asarray(ground, F) * (0.94 + 0.10 * tw)[:, None]
        g = L.mix(g, g * 0.60, L.step(-12, -95, t.C2[m]) * 0.6)
        cc = L.mix(cc, g, band * 0.95)
        hh = hh + raise_ * 0.8 * band
    dist = MOTIFS[motif](u, y * 1.12)
    ink = L.step(line, line * 0.45, dist) * band * L.step(0.47, 0.42, np.abs(y))
    col = np.asarray(thread, F)
    glow = np.clip(0.80 + shine * (0.6 * tw + 0.9 * np.clip(t.C2[m] / 60, -0.6, 0.8)), 0.45, 1.5)
    cc = L.mix(cc, np.minimum(col * glow[:, None], 255), ink * 0.95)
    hh = hh + raise_ * ink
    if edge is not None:
        e = np.exp(-(((np.abs(y) - 0.46) / 0.050) ** 2)) * on
        cc = L.mix(cc, np.minimum(np.asarray(edge, F) * glow[:, None], 255), e * 0.92)
        hh = hh + raise_ * e
    c[m], h[m] = cc, hh
    return c, h


# --- Autres matières -----------------------------------------------------------------

def quilt(t, color, gap=0.046, seed=0, thread=(170, 156, 124), diag=False, puff=0.0036, deep=0.50, **more):
    """Gambison : étoffe matelassée, boudins verticaux (ou losanges) et piqûres ; deep : ombre des creux."""
    c, h = cloth(t, color, seed=seed, **more)
    if diag:
        u, v = (t.S + t.V) / gap, (t.S - t.V) / gap
        a, b = np.abs((u % 1) - 0.5) * 2, np.abs((v % 1) - 0.5) * 2
        e = np.minimum(1 - a, 1 - b)
        l = np.where(1 - a < 1 - b, v, u) * gap
    else:
        e = 1 - np.abs(((t.V / gap) % 1) - 0.5) * 2
        l = t.S
    round_ = np.sqrt(np.clip(1 - (1 - np.clip(e, 0, 1)) ** 2, 0, 1))
    pull = 0.0006 * np.sin(l * 330) * L.step(0.5, 0.0, e)
    h = h + puff * round_ + pull
    c = c * (1 - deep + deep * L.step(0.0, 0.30, e))[:, None] * (0.94 + 0.10 * round_)[:, None]
    ph = (l / 0.0105) % 1
    dash = L.step(0.12, 0.22, ph) * L.step(0.78, 0.68, ph) * L.step(0.055, 0.025, e)
    return L.mix(c, thread, dash * 0.75), h + 0.0004 * dash


def mail(t, color=(118, 120, 122), dark=(26, 26, 28), size=0.0105, seed=0, rust=0.25, bright=1.5):
    """Cotte de mailles : anneaux enfilés, un rang sur deux couché dans l'autre sens."""
    a = noise(t, 16, 3, seed + 1)
    row = t.S / (size * 0.62)
    c = np.tile(np.asarray(dark, F), (len(t), 1))
    h = np.zeros(len(t), F) - 0.0014
    base = np.asarray(color, F) * (1 + 0.22 * a)[:, None]
    red = L.step(0.80 - rust, 1.05 - rust, 0.5 + noise(t, 30, 3, seed + 2) - 0.0010 * np.clip(t.C1, -200, 200))
    base = L.mix(base, (92, 62, 44), red * 0.6)
    for off in (0, 1):
        i = np.floor((row + off) / 2)
        y = ((row + off) / 2 - i - 0.5) * 2 * 0.62 * size
        x = ((t.V / size + 0.5 * off) % 1 - 0.5) * size
        r = np.hypot(x, y * 1.02)
        ring = np.clip(1 - ((r - size * 0.40) / (size * 0.135)) ** 2, 0, 1)
        z = np.sqrt(ring) * size * 0.13 + (x * 0.10 if off else -x * 0.10) + 0.0003
        on = (ring > 0.02) & (z > h)
        lum = 0.55 + 0.75 * ring + 0.55 * np.clip(-y / size, -0.4, 0.5)
        col = np.minimum(base * lum[:, None], 255)
        c = np.where(on[:, None], col, c)
        h = np.where(on, z, h)
    c = L.mix(c, np.minimum(np.asarray(color, F) * bright, 255), L.step(20, 110, t.C2) * L.step(0.0002, 0.001, h) * 0.45)
    return c * (1 - 0.35 * L.step(-10, -90, t.C2))[:, None], h * 0.75


def leather(t, low, high, width=0.0, stitch=0.018, thread=(158, 132, 92), seed=0, edge=(150, 112, 74), creases=0.4):
    """Cuir souple : grain fin, nuances larges, quelques plis longs ; width : largeur de la sangle
    (bords teints et coutures ; stitch=0 : sans fil)."""
    P = t.P
    a, m = noise(t, 9, 4, seed + 1), noise(t, 60, 3, seed + 4)
    c = L.mix(low, high, L.step(-0.45, 0.45, a + 0.10 * m))
    d1, d2, k = L.pmap(lambda p: L.cells(p, 150, seed + 2), P)
    pore = L.step(0.16, 0.0, d2 - d1) * t.fine(0.0022)
    q = P * np.array([15, 34, 15], F) + 0.35 * noise(t, 18, 2, seed + 6)[:, None]
    fold = L.step(0.90, 0.995, L.pmap(lambda p: L.ridges(p, 1.0, 1, seed + 3), q)) * L.step(0.0, 0.35, noise(t, 7, 2, seed + 7)) * creases
    scuff = L.step(0.18, 0.5, L.pmap(lambda p: L.fbm(p, np.array([34, 90, 34], F), 2, seed + 5), P))
    c = c * (1 - 0.10 * pore - 0.22 * fold + 0.10 * m + 0.06 * (k - 0.5))[:, None]
    c = L.mix(c, c * 1.26 + 7, scuff * 0.38)
    h = -0.00028 * pore - 0.0007 * fold + 0.0004 * m
    if width:
        v, w = np.abs(t.V), width / 2
        c = L.mix(c, edge, L.step(w * 0.90, w, v) * (0.40 + 0.35 * (a > 0)))
        gorge = np.exp(-(((v - w * 0.72) / 0.0022) ** 2))
        h = h - 0.0009 * gorge
        c = c * (1 - 0.28 * gorge)[:, None]
        if stitch:
            ph = (t.S / stitch) % 1
            on = L.step(0.14, 0.22, ph) * L.step(0.86, 0.78, ph)
            line = np.exp(-(((v - w * 0.72) / 0.0013) ** 2)) * on
            c = L.mix(c, np.asarray(thread, F), np.clip(line * 1.3, 0, 1) * 0.85)
            h = h + 0.0014 * line
    return M.wear(t, c), h


def metal(t, low_, high, seed=0, polish=0.6, tarnish=(60, 48, 34), amount=0.3, hammered=0.4, scratches=0.5, freq=1.0):
    """Métal travaillé (étain, laiton, cuivre, acier) : reflets doux peints, patine, martelage."""
    P = t.P * F(freq)
    a = L.pmap(lambda p: L.fbm(p, 18, 4, seed + 1), P)
    c = L.mix(low_, high, np.clip(0.42 + 0.45 * t.U * polish + 0.35 * a + np.clip(t.C2, -80, 80) * 0.004, 0, 1))
    sky = np.exp(-(((t.U - 0.52) / 0.17) ** 2)) * polish
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.45 + 18, 255), sky * 0.55)
    c = c * (1 - 0.30 * polish * np.exp(-(((t.U + 0.10) / 0.22) ** 2)))[:, None]
    h = np.zeros(len(t), F)
    if hammered:
        d, _, k = L.pmap(lambda p: L.cells(p, 95, seed + 2), P)
        dent = L.step(0.75, 0.05, d) * hammered
        h = h - 0.0007 * dent
        c = c * (1 + 0.10 * (k - 0.5) * hammered)[:, None]
    dull = L.step(0.40 - amount * 0.5, 0.75 - amount * 0.5, L.pmap(lambda p: L.fbm(p, 34, 4, seed + 3), P) - np.clip(t.C1, -300, 300) * 0.0010)
    c = L.mix(c, tarnish, dull * 0.72)
    if scratches:
        s = L.step(0.66, 0.84, L.pmap(lambda p: L.gnoise(p, seed + 6), np.stack([P[:, 0] * 60 + P[:, 1] * 420, P[:, 1] * 60 - P[:, 0] * 420, P[:, 2] * 80], 1).astype(F)))
        c = L.mix(c, np.minimum(c * 1.35 + 12, 255), s * scratches * 0.5 * (1 - dull))
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.35 + 10, 255), L.step(90, 420, t.C1) * 0.65)
    return c, h


def straw(t, light=(214, 182, 110), dark=(140, 104, 52), band=0.0125, seed=0, worn=0.4):
    """Paille tressée cousue en spirale : S en travers des rangs, V le long."""
    row = np.floor(t.S / band)
    y = (t.S / band) % 1
    tint = L.gnoise(np.stack([row * 0.73, t.V * 6, row * 0], 1).astype(F), seed + 1)
    ph = t.V / (band * 1.15) + 0.5 * (row % 2)
    k = np.abs((ph % 1) - 0.5) * 2
    arm = np.abs(y - 0.5) * 2
    fold = np.sin((ph + np.abs(y - 0.5) * 0.9) * math.tau)
    fibre = L.gnoise(np.stack([(t.V + (y - 0.5) * band * np.sign(fold)) * 1500, t.S * 380, row * 0.3], 1).astype(F), seed + 2) * t.fine(0.0012)
    lum = 0.52 + 0.26 * fold * t.fine(band * 0.4) + 0.20 * tint + 0.15 * fibre + 0.10 * (1 - k)
    c = L.mix(dark, light, np.clip(lum, 0, 1))
    c = c * (0.52 + 0.48 * L.step(1.0, 0.72, arm))[:, None]
    h = 0.0012 * np.sqrt(np.clip(1 - arm ** 2, 0, 1)) + 0.0004 * fold
    d = noise(t, 9, 4, seed + 3)
    c = L.mix(c, np.asarray(dark, F) * 0.66, L.step(0.05, 0.45, d) * worn * 0.75)
    return c, h


def wicker(t, light=(168, 124, 76), dark=(84, 54, 32), row=0.0115, stake=0.034, seed=0, wear_=0.4):
    """Osier : brins tressés devant et derrière les montants. S : hauteur, V : tour."""
    r = np.floor(t.S / row)
    y = ((t.S / row) % 1 - 0.5) * 2
    ph = t.V / stake + 0.5 * (r % 2)
    over = np.cos(ph * math.tau)
    z = 0.0030 * over * 0.6 + 0.0032 * np.sqrt(np.clip(1 - y * y, 0, 1))
    tint = L.gnoise(np.stack([r * 0.61, t.V * 3.0, r * 0], 1).astype(F), seed + 1)
    fibre = L.gnoise(np.stack([t.V * 60, t.S * 1500, r * 0], 1).astype(F), seed + 2) * t.fine(0.0012)
    lum = 0.42 + 0.22 * over + 0.26 * np.sqrt(np.clip(1 - y * y, 0, 1)) + 0.28 * tint + 0.12 * fibre
    c = L.mix(dark, light, np.clip(lum, 0, 1))
    post = np.abs(((t.V / stake + 0.25) % 0.5) - 0.25) * 2 * stake * 2
    stick = L.step(0.0052, 0.0034, post) * L.step(-0.2, -0.75, over)
    c = L.mix(c, np.asarray(light, F) * 0.92, stick * 0.8)
    z = z + 0.0016 * stick
    c = c * (0.40 + 0.60 * L.step(1.0, 0.55, np.abs(y)))[:, None]
    d = noise(t, 7, 4, seed + 3)
    c = L.mix(c, np.asarray(dark, F) * 0.70, L.step(0.05, 0.5, d) * wear_ * 0.7)
    return c, z


def planks(t, low_, high, wide=0.05, seed=0, dark=(34, 24, 18), nails=0.0, paint=None, chip=0.5):
    """Bois en planches : S le long du fil, V en travers. paint : peinture écaillée."""
    k = np.floor(t.V / wide)
    y = (t.V / wide) % 1
    q = np.stack([t.V * 260, t.S * 9 + k * 7.7, k * 3.1], 1).astype(F)
    w = L.pmap(lambda p: L.fbm(p, np.array([0.12, 0.5, 1], F), 2, seed + 1), q)
    g = L.pmap(lambda p: L.fbm(p, 1.0, 3, seed + 2), q + (w * 2.4)[:, None] * np.array([1, 0, 0], F))
    f = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([t.V * 1500, t.S * 40, k], 1).astype(F)) * t.fine(0.0014)
    a = noise(t, 8, 3, seed + 4)
    tint = L.gnoise(np.stack([k * 1.7, k * 0.3, 0 * k], 1).astype(F), seed + 5)
    c = L.mix(low_, high, np.clip(0.48 + 0.42 * g + 0.16 * f + 0.22 * a + 0.35 * tint, 0, 1))
    crack = L.step(0.86, 0.98, L.pmap(lambda p: L.ridges(p, 1.0, 1, seed + 6), np.stack([t.V * 60, t.S * 3.2, k], 1).astype(F))) * L.step(0.0, 0.3, a)
    h = 0.0005 * g + 0.0002 * f - 0.0016 * crack
    if paint is not None:
        flake = L.pmap(lambda p: L.fbm(p, np.array([1, 1, 1], F), 4, seed + 7), np.stack([t.V * 60, t.S * 22, k], 1).astype(F)) + 0.35 * g + np.clip(t.C1, 0, 300) * 0.0016
        on = L.step(0.55 - chip * 0.6, 0.45 - chip * 0.6, flake)
        c = L.mix(c, np.asarray(paint, F) * (0.92 + 0.12 * f + 0.12 * a)[:, None], on * 0.95)
        h = h + 0.0003 * on
    joint = L.step(0.055, 0.0, np.minimum(y, 1 - y)) if wide < 1 else 0 * y
    c = L.mix(c, dark, np.clip(crack * 0.8 + joint * 0.85, 0, 1))
    h = h - 0.0022 * joint
    if nails:
        d = np.hypot(((t.S / nails) % 1 - 0.5) * nails, (y - 0.5) * wide)
        c = L.mix(c, (58, 54, 52), L.step(0.0048, 0.0036, d))
        h = h + 0.0012 * L.step(0.0048, 0.0030, d)
    return M.wear(t, c, 1.22, dark, 0.45), h


def sole(t, color=(46, 34, 26), seed=0):
    c, h = M.leather(t, np.asarray(color) * 0.75, np.asarray(color) * 1.2, seed=seed)
    mud = L.step(-0.1, 0.4, noise(t, 20, 3, seed + 5))
    return L.mix(c, (92, 78, 60), mud * 0.6), h


def boot(t, low_, high, seed=0, mud=0.5, mud_to=0.10, ground=-0.822, **more):
    """Cuir de chaussure : plis de marche, semelle boueuse. ground : hauteur du sol dans le repère."""
    c, h = M.leather(t, low_, high, seed=seed, **more)
    y = t.P[:, 1] - ground
    w = L.step(mud_to, mud_to * 0.15, y + 0.03 * noise(t, 26, 4, seed + 7))
    c = L.mix(c, np.array((104, 88, 66), F) * (0.9 + 0.3 * noise(t, 60, 2, seed + 8))[:, None], w * mud)
    return c, h + 0.0004 * w * mud


def fur(locks, root, mid, tip, seed=0, contrast=1.1, shine=0.12):
    return lambda t: locks.paint(t, root, mid, tip, seed=seed, contrast=contrast, shine=shine)


def lace(t, c, h, up, wide, cell=0.0110, rows=(0.0125, 0.0215, 0.0305), dark=0.42):
    """Dentelle au bord d'une manche ou d'un col : festons, puis des rangs de jours. up : hauteur
    au-dessus du bord (m) ; wide : tour de l'étoffe ; dark : ce qu'on voit au travers."""
    cell = wide / max(round(wide / cell), 3)
    q = (t.V / cell) % 1 - 0.5
    gone = L.step(0.0050, 0.0058, np.hypot(q * cell, up - 0.0056)) * (up < 0.0056)                       # entre les festons
    for i, y in enumerate(rows):
        x = ((t.V / cell + 0.5 * (i % 2)) % 1 - 0.5) * cell
        gone = np.maximum(gone, L.step(0.0031, 0.0022, np.hypot(x, up - y)))
        ring = L.step(0.0010, 0.0004, np.abs(np.hypot(x, up - y) - 0.0040))                              # fil autour du jour
        c, h = L.mix(c, np.minimum(c * 1.10, 255), ring), h + 0.0004 * ring
    return c * (1 - (1 - dark) * gone)[:, None], h - 0.0006 * gone
