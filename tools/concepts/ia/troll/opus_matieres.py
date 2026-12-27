"""Matières peintes des trolls d'Opus. Une recette reçoit les points de texture (opus_lib.Texels) et
rend (couleurs 0-255, relief en mètres) ; une tuile reçoit (u en travers, v du pied à la pointe)."""
import math

import numpy as np

import opus_lib as L

F = np.float32


def wear(t, c, edge=1.25, dirt=(40, 32, 26), grime=0.55, scale=1.0):
    """Arêtes usées plus claires, crasse au fond des creux (courbures du volume)."""
    c = L.mix(c, np.minimum(c * edge + 8, 255), L.step(50 * scale, 220 * scale, t.C1) * 0.7)
    c = L.mix(c, dirt, L.step(-25 * scale, -190 * scale, t.C1) * grime)
    return L.mix(c, dirt, L.step(-12 * scale, -70 * scale, t.C2) * grime * 0.7)


def leather(t, low, high, width=0.0, stitch=0.018, thread=(158, 132, 92), seed=0, emboss=None, edge=(150, 112, 74)):
    """Cuir tanné : grain, plis, bords usés ; width : largeur de la sangle (coutures aux bords)."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 9, 4, seed + 1), P)
    c = L.mix(low, high, L.step(-0.45, 0.45, a))
    d1, d2, k = L.pmap(lambda p: L.cells(p, 120, seed + 2), P)
    seam = L.step(0.16, 0.0, d2 - d1) * t.fine(0.0028)
    fold = L.step(0.80, 0.96, L.pmap(lambda p: L.ridges(p, 26, 2, seed + 3), P))
    m = L.pmap(lambda p: L.fbm(p, 60, 2, seed + 4), P)
    h = -0.00035 * seam - 0.0011 * fold + 0.0004 * m
    c = c * (1 - 0.16 * seam - 0.25 * fold + 0.12 * m + 0.08 * (k - 0.5))[:, None]
    scuff = L.step(0.18, 0.5, L.pmap(lambda p: L.fbm(p, np.array([34, 90, 34], F), 2, seed + 5), P))
    c = L.mix(c, c * 1.30 + 8, scuff * 0.45)
    if width:
        v = np.abs(t.V)
        w = width / 2
        c = L.mix(c, edge, L.step(w * 0.90, w * 1.0, v) * (0.45 + 0.35 * (a > 0)))
        # gorge pressée le long des bords, puis le fil
        gorge = np.exp(-(((v - w * 0.70) / 0.0026) ** 2))
        h -= 0.0010 * gorge
        c = c * (1 - 0.30 * gorge)[:, None]
        if stitch:
            ph = (t.S / stitch) % 1
            on = L.step(0.16, 0.24, ph) * L.step(0.84, 0.76, ph)
            line = np.exp(-(((v - w * 0.70) / 0.0015) ** 2)) * on
            c = L.mix(c, np.asarray(thread, F) * (0.88 + 0.16 * np.sin(ph * 20))[:, None], np.clip(line * 1.35, 0, 1) * 0.9)
            h += 0.0018 * line
            hole = np.exp(-(((v - w * 0.70) / 0.0024) ** 2)) * (1 - on)
            c = c * (1 - 0.5 * hole)[:, None]
        if emboss is not None:
            e = emboss(t)
            h -= 0.0016 * e
            c = c * (1 - 0.42 * e)[:, None]
    return wear(t, c), h


def cord(t, low, high, r, strands=3, pitch=2.6, seed=0):
    """Corde : torons en hélice et fibres ; r : rayon du tube."""
    turn = t.V / (math.tau * r)
    ph = (t.S / (r * math.tau * pitch / strands) + turn * strands) % 1
    ridge = np.sqrt(np.clip(1 - (2 * ph - 1) ** 2, 0, 1))
    fib = L.pmap(lambda p: L.gnoise(p, seed), np.stack([(t.S + t.V * 1.4) * 520, (t.V - t.S * 0.6) * 90, t.S * 0], 1).astype(F))
    a = L.pmap(lambda p: L.fbm(p, 14, 3, seed + 1), t.P)
    c = L.mix(low, high, np.clip(0.18 + 0.72 * ridge + 0.20 * fib, 0, 1))
    c = c * (0.94 + 0.22 * a)[:, None]
    h = r * 0.30 * ridge + 0.0004 * fib
    return c, h


def ossuary(t, low, high, seed=0, stain=(96, 78, 44), moss=None, crack=1.0, freq=1.0):
    """Os, ivoire : piqûres, fêlures, taches ; moss : couleur d'une mousse légère dans les creux."""
    P = t.P * freq
    a = L.pmap(lambda p: L.fbm(p, 16, 4, seed + 1), P)
    c = L.mix(low, high, L.step(-0.5, 0.3, a))
    c = L.mix(c, stain, L.step(0.05, 0.5, L.pmap(lambda p: L.fbm(p, 9, 3, seed + 2), P)) * 0.45)
    d1, _, k = L.pmap(lambda p: L.cells(p, 150, seed + 3), P)
    pit = L.step(0.34, 0.12, d1) * (k > 0.55)
    line = L.step(0.955, 0.995, L.pmap(lambda p: L.ridges(p, np.array([22, 9, 22], F), 1, seed + 4), P)) * crack
    c = c * (1 - 0.26 * pit - 0.50 * line)[:, None]
    h = -0.0006 * pit - 0.0010 * line + 0.0004 * a
    c = L.mix(c, np.asarray(stain, F) * 0.55, L.step(-30, -220, t.C1) * 0.75)
    c = L.mix(c, np.asarray(stain, F) * 0.70, L.step(-14, -80, t.C2) * 0.55)
    if moss is not None:
        g = L.step(0.0, 0.35, L.pmap(lambda p: L.fbm(p, 22, 3, seed + 6), P) + 0.004 * -t.C1 + 0.25 * t.U)
        n = L.pmap(lambda p: L.gnoise(p * 260, seed + 7), t.P)
        c = L.mix(c, np.asarray(moss, F) * (1 + 0.35 * n)[:, None], g * 0.8)
        h = h + g * (0.001 + 0.0008 * n)
    return c, h


def ivory(t, low, high, seed=0, rings=0.0, root=(92, 60, 30)):
    """Dents et défenses : pied sombre et jauni, stries le long, cernes discrets en travers."""
    a = L.pmap(lambda p: L.fbm(p, 26, 3, seed + 1), t.P)
    g = np.clip(t.G + 0.16 * a, 0, 1)
    c = L.mix(low, high, L.step(0.10, 0.75, g))
    c = L.mix(c, root, L.step(0.22, 0.0, g) * 0.85)
    s = L.pmap(lambda p: L.gnoise(p, seed + 2), np.stack([t.V * 420, t.S * 26, t.S * 0], 1).astype(F))
    crack = L.step(0.60, 0.85, s) * t.fine(0.003)
    c = c * (1 - 0.24 * crack + 0.06 * s)[:, None]
    h = -0.0004 * crack
    if rings:
        r = L.step(0.4, 1.0, np.sin(t.S * math.tau / rings + 3.0 * a)) * (1 - g * 0.6)
        c = c * (1 - 0.10 * r)[:, None]
        h = h - 0.0004 * r
    return c, h


def horn(t, low, high, seed=0, dirt=(62, 46, 34)):
    """Ongles et griffes : stries dans la longueur, lunule sale, bout usé et ébréché."""
    s1 = L.pmap(lambda p: L.gnoise(p, seed + 1), np.stack([t.V * 300, t.S * 14, t.S * 0 + 3], 1).astype(F))
    s2 = L.pmap(lambda p: L.gnoise(p, seed + 2), np.stack([t.V * 900, t.S * 30, t.S * 0 + 5], 1).astype(F)) * t.fine(0.0022)
    a = L.pmap(lambda p: L.fbm(p, 40, 3, seed + 3), t.P)
    c = L.mix(low, high, np.clip(0.30 + 0.65 * t.G + 0.35 * a, 0, 1)) * (1 + 0.13 * s1 + 0.07 * s2)[:, None]
    c = L.mix(c, dirt, L.step(0.24, 0.02, t.G) * 0.75)
    c = L.mix(c, dirt, L.step(0.10, 0.42, a) * 0.45)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.14, 255), L.step(0.80, 0.98, t.G) * 0.6)
    return c, 0.0004 * s1 + 0.0002 * s2


def iron(t, low, high, rust=(126, 66, 34), amount=0.5, seed=0, dents=1.0, bright=1.55):
    """Fer forgé : coups de marteau, rouille en plaques dans les creux, arêtes brillantes."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 12, 4, seed + 1), P)
    c = L.mix(low, high, L.step(-0.5, 0.5, a))
    d1, _, _ = L.pmap(lambda p: L.cells(p, 58, seed + 2), P)
    dent = L.step(0.75, 0.1, d1) * dents
    h = -0.0012 * dent
    r = L.pmap(lambda p: L.fbm(p, 24, 4, seed + 3), P)
    grain = L.pmap(lambda p: L.gnoise(p * 300, seed + 4), P)
    w = L.step(0.30 - amount * 0.55, 0.55 - amount * 0.45, r - np.clip(t.C1, -200, 200) * 0.0008)
    red = np.asarray(rust, F) * (0.78 + 0.42 * L.step(-0.4, 0.5, L.pmap(lambda p: L.fbm(p, 60, 2, seed + 5), P)))[:, None]
    c = L.mix(c, red * (1 + 0.28 * grain)[:, None], w * 0.88)
    h = h + w * (0.0004 + 0.0004 * grain)
    scratch = L.step(0.62, 0.8, L.pmap(lambda p: L.gnoise(p, seed + 6), np.stack([P[:, 0] * 40 + P[:, 1] * 300, P[:, 1] * 40 - P[:, 0] * 300, P[:, 2] * 60], 1).astype(F)))
    c = L.mix(c, c * 1.5 + 14, scratch * 0.35 * (1 - w))
    c = L.mix(c, np.minimum(np.asarray(high, F) * bright, 255), L.step(60, 260, t.C1) * 0.7)
    return c, h


def bark(t, low, high, groove=(30, 20, 14), seed=0, across=95.0, along_=9.0, deep=1.0, moss=None, lichen=None):
    """Écorce de tube : côtes le long (S, V en mètres), fentes, lichen."""
    q = np.stack([t.V * across, t.S * along_, t.P[:, 0] * 3], 1).astype(F)
    w = L.pmap(lambda p: L.fbm(p, np.array([0.35, 0.8, 1], F), 2, seed + 1), q)
    q[:, 0] += w * 1.6
    r = L.pmap(lambda p: L.ridges(p, 1.0, 2, seed + 2), q)
    a = L.pmap(lambda p: L.fbm(p, 13, 3, seed + 3), t.P)
    crack = L.step(0.62, 0.90, r)
    c = L.mix(low, high, L.step(-0.4, 0.5, a - 0.5 * crack))
    fine = L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([t.V * 700, t.S * 60, t.V * 0], 1).astype(F))
    c = c * (1 + 0.16 * fine)[:, None]
    c = L.mix(c, groove, crack * 0.85)
    h = (-0.0035 * crack + 0.0005 * fine) * deep
    if lichen is not None:
        c, h = lichens(t, c, h, lichen, 0.42, 26, seed + 9)
    if moss is not None:
        c, h = mossy(t, c, h, moss, 0.5, seed + 11)
    return wear(t, c, 1.2, groove), h


def timber(t, low, high, seed=0, axis=1, rings=70.0, crack=1.0, dark=(38, 24, 16)):
    """Bois sculpté : veines en 3D autour d'un axe (0 x, 1 y, 2 z), fentes de séchage."""
    P = t.P
    s = np.full(3, 1.0, F)
    s[axis] = 0.085
    w = L.pmap(lambda p: L.fbm(p, 5, 2, seed + 1), P)
    bend = np.full(3, 0.016, F)
    bend[axis] = 0.0  # les veines ondulent en travers, jamais en boucles
    q = P * s + w[:, None] * bend
    n = L.pmap(lambda p: L.fbm(p, rings, 2, seed + 2), q)
    f = L.pmap(lambda p: L.gnoise(p * 330, seed + 3), P * s)
    c = L.mix(low, high, L.step(-0.45, 0.45, n + 0.30 * f))
    broken = L.step(-0.05, 0.40, L.pmap(lambda p: L.fbm(p, 13, 2, seed + 6), P * np.where(s < 1, 0.35, 1.0).astype(F)))
    split = L.step(0.90, 0.99, L.pmap(lambda p: L.ridges(p, 26, 1, seed + 4), q)) * crack * broken
    c = L.mix(c, dark, split * 0.65)
    h = 0.0007 * n + 0.0004 * f - 0.0026 * split
    a = L.pmap(lambda p: L.fbm(p, 8, 3, seed + 5), P)
    c = c * (1 + 0.20 * a)[:, None]
    return wear(t, c, 1.28, dark), h


def rock(t, low, high, seed=0, speck=0.5, crack=(34, 32, 34), cell=7.0, deep=1.0, warm=None):
    """Roche : bancs, grain de cristaux, fissures ramifiées."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 6, 5, seed + 1), P)
    c = L.mix(low, high, L.step(-0.45, 0.45, a))
    if warm is not None:
        c = L.mix(c, warm, L.step(0.05, 0.5, L.pmap(lambda p: L.fbm(p, 4, 3, seed + 2), P)) * 0.5)
    q = P + 0.035 * np.stack([L.pmap(lambda p, k=k: L.fbm(p, 14, 2, seed + 3 + k), P) for k in range(3)], 1)
    d1, d2, k = L.pmap(lambda p: L.cells(p, cell, seed + 7), q)
    line = L.step(0.055, 0.0, d2 - d1)
    f1, f2, _ = L.pmap(lambda p: L.cells(p, cell * 3.1, seed + 8), q)
    thin = L.step(0.05, 0.0, f2 - f1) * (k > 0.35)
    c = c * (0.90 + 0.22 * k)[:, None]
    g1, _, gk = L.pmap(lambda p: L.cells(p, 260, seed + 9), P)
    c = L.mix(c, c * 1.40 + 10, (gk > 1 - 0.16 * speck) * 0.75)
    c = L.mix(c, c * 0.55, (gk < 0.13 * speck) * 0.80)
    rough = L.pmap(lambda p: L.fbm(p, 48, 3, seed + 10), P)
    h = (0.0016 * rough - 0.0036 * line - 0.0018 * thin + 0.0004 * (gk - 0.5)) * deep
    c = c * (1 + 0.16 * rough)[:, None]
    c = L.mix(c, crack, np.clip(line * 0.80 + thin * 0.55, 0, 1))
    return wear(t, c, 1.25, crack, 0.6), h


def lichens(t, c, h, color, amount=0.4, freq=18, seed=0, second=None):
    """Lichens : rosettes plates au bord dentelé, plus claires au pourtour."""
    q = t.P + 0.012 * np.stack([L.pmap(lambda p, k=k: L.fbm(p, 55, 2, seed + k), t.P) for k in range(3)], 1)
    d1, _, k = L.pmap(lambda p: L.cells(p, freq, seed + 4), q)
    r = 0.46 * np.clip((k - (1 - amount)) / max(amount, 1e-3), 0, 1) ** 0.5
    on = L.step(r, r - 0.06, d1) * (k > 1 - amount)
    n = L.pmap(lambda p: L.gnoise(p * 210, seed + 5), t.P)
    rim = L.step(r - 0.15, r - 0.03, d1)
    col = np.asarray(color, F)
    if second is not None:
        col = L.mix(color, second, ((k * 37.0) % 1 > 0.5).astype(F))
    tint = col * (0.80 + 0.32 * rim + 0.20 * n)[:, None]
    return L.mix(c, tint, on * 0.92), h + on * (0.0010 + 0.0007 * n + 0.0006 * rim)


def mossy(t, c, h, color, amount=0.5, seed=0, tip=(150, 164, 70), up=0.45, thick=0.0030):
    """Mousse rase qui gagne les dessus et les creux d'une autre matière."""
    f = L.pmap(lambda p: L.fbm(p, 11, 4, seed + 1), t.P)
    w = L.step(0.52 - amount, 0.70 - amount, f * 0.6 + (t.U - up) * 0.55 - np.clip(t.C2, -80, 80) * 0.0022)
    n = L.pmap(lambda p: L.gnoise(p * 240, seed + 2), t.P)
    m = L.pmap(lambda p: L.fbm(p, 50, 2, seed + 3), t.P)
    col = L.mix(np.asarray(color, F) * 0.55, color, np.clip(0.6 + 0.55 * m + 0.35 * n, 0, 1))
    col = L.mix(col, tip, L.step(0.35, 0.9, n + 0.5 * m) * 0.55)
    return L.mix(c, col, w * 0.95), h + w * (thick + 0.0011 * n + 0.0012 * m)


def carpet(t, deep, mid, tip, seed=0, brown=(104, 84, 46), pale=(128, 128, 62), up=(0, 1, 0), drawn=0.30):
    """Tapis de mousse : coussins plus clairs sur le dessus, brins couchés vers le bas sur les
    flancs, quelques plaques sèches. up : le ciel ; drawn : étirement des brins (1 : aucun)."""
    P, up = t.P, np.asarray(up, F)
    a = L.pmap(lambda p: L.fbm(p, 3.6, 3, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 12, 3, seed + 2), P)
    # brins : bruit étiré dans le sens de la pente, isolés sur le dessus
    flat = L.step(0.45, 0.80, np.abs(t.U))
    bent = P + 0.004 * np.stack([L.pmap(lambda p, k=k: L.gnoise(p * 45, seed + 3 + k), P) for k in range(3)], 1)
    hung = bent - ((1 - drawn) * (P @ up))[:, None] * up

    def lay(noise):
        """Le même bruit, étiré sur les flancs et rond sur le dessus."""
        out = np.zeros(len(P), F)
        for q, w in ((bent, flat), (hung, 1 - flat)):
            m = np.nonzero(w > 0.004)[0]
            if len(m):
                out[m] += w[m] * L.pmap(noise, q[m])
        return out
    f1 = lay(lambda p: L.gnoise(p * 150, seed + 7)) * t.fine(0.0050)
    f2 = lay(lambda p: L.gnoise(p * 330, seed + 8)) * t.fine(0.0026)
    d1 = lay(lambda p: L.cells(p, 62, seed + 9)[0])
    k1 = lay(lambda p: L.cells(p, 62, seed + 9)[2])
    star = np.clip(1.05 - 1.35 * d1, 0, 1)
    top = np.clip(0.5 + t.C2 / 90.0, 0, 1) * np.clip(t.O, 0.3, 1)
    lum = 0.02 + 0.52 * top + 0.20 * a + 0.16 * b + 0.26 * (star - 0.35) + 0.16 * f1 + 0.13 * f2 + 0.14 * t.U + 0.10 * (k1 - 0.5)
    c = L.mix(deep, mid, np.clip(lum * 1.7, 0, 1))
    c = L.mix(c, tip, L.step(0.56, 1.05, lum) * 0.85)
    c = L.mix(c, c * 0.35 + np.asarray(pale, F) * 0.65 * np.clip(0.55 + lum, 0.4, 1.2)[:, None], L.step(0.10, 0.45, L.pmap(lambda p: L.fbm(p, 5.5, 3, seed + 10), P)) * 0.55)
    c = L.mix(c, np.asarray(brown, F) * np.clip(0.45 + lum, 0.35, 1.2)[:, None], L.step(0.20, 0.42, L.pmap(lambda p: L.fbm(p, 8, 3, seed + 11), P)) * 0.55)
    h = 0.0034 * star + 0.0016 * f1 + 0.0009 * f2 + 0.0014 * b
    return c, h


# --- Tuiles (mèches, feuilles, chapeaux) --------------------------------------

def strand_tile(root, mid, tip, seed=0, strands=30, wave=0.030, gap=0.65, speck=0.0, grow=1.0, short=1.0):
    """Mèches de mousse, de poil ou d'algue : brins irréguliers (bruit étiré à trois finesses, qui
    se referme en travers de la tuile), pied sombre, pointe claire. gap : contraste entre brins ;
    short : brins plus courts (la mousse)."""
    root, mid, tip = (np.asarray(k, F) for k in (root, mid, tip))

    def paint(u, v):
        tau = math.tau
        sway = L.gnoise(np.stack([np.cos(tau * u) * 0.9, np.sin(tau * u) * 0.9, v * 2.0], 1).astype(F), seed + 5)
        bent = tau * (u + wave * (0.7 * np.sin(v * 4.6 + seed) + 1.2 * sway))

        def streak(count, along, k):
            r = count / tau
            return L.gnoise(np.stack([r * np.cos(bent), r * np.sin(bent), v * along * short + k * 7.3], 1).astype(F), seed + k)
        lock, strand, fine = streak(strands * 0.36, 1.1, 0), streak(strands, 1.6, 1), streak(strands * 2.1, 2.4, 2)
        c = L.mix(root, mid, L.step(0.0, 0.42, v + 0.26 * lock))
        c = L.mix(c, tip, L.step(0.36, 1.05, v + 0.36 * strand + 0.16 * lock) * 0.9 * grow)
        c = c * np.clip(0.84 + gap * (0.46 * lock + 0.86 * strand + 0.76 * fine), 0.24, 1.35)[:, None]
        if speck:
            k = L.gnoise(np.stack([u * 30, v * 34, u * 0], 1).astype(F), seed + 3)
            c = L.mix(c, np.minimum(tip * 1.15, 255), L.step(0.52, 0.72, k) * speck)
        return c * (0.50 + 0.50 * L.step(0.0, 0.24, v))[:, None]
    return paint


def leaf_tile(dark, light, vein, seed=0, teeth=0):
    """Feuille : nervure centrale et latérales, limbe tacheté."""
    dark, light, vein = (np.asarray(k, F) for k in (dark, light, vein))

    def paint(u, v):
        x = np.abs(u - 0.5) * 2
        n = L.gnoise(np.stack([u * 9, v * 9, u * 0], 1), seed)
        c = L.mix(dark, light, np.clip(0.35 + 0.45 * v + 0.35 * n + 0.15 * x, 0, 1))
        side = np.abs(((v * 7 - x * 1.6) % 1) - 0.5)
        c = L.mix(c, vein, L.step(0.10, 0.03, side) * 0.45 * L.step(1.0, 0.7, x))
        c = L.mix(c, vein, L.step(0.10, 0.03, x) * 0.8)
        c = L.mix(c, dark * 0.6, L.step(0.55, 0.85, L.gnoise(np.stack([u * 16, v * 16, u * 0], 1), seed + 1)) * 0.5)
        return c * (0.62 + 0.38 * L.step(0.0, 0.25, v))[:, None]
    return paint


def cap_tile(center, rim, spot, gill, seed=0, spots=0.55, bands=0.0):
    """Chapeau : v de 0 (centre) à 0,6 (bord) puis 1 (dessous, lamelles) ; u : tour."""
    center, rim, spot, gill = (np.asarray(k, F) for k in (center, rim, spot, gill))

    def paint(u, v):
        a = u * math.tau
        r = np.clip(v / 0.60, 0, 1)
        q = np.stack([r * np.cos(a), r * np.sin(a), r * 0], 1).astype(F)
        n = L.fbm(q, 3.0, 3, seed)
        c = L.mix(center, rim, np.clip(L.step(0.25, 1.0, r + 0.25 * n), 0, 1))
        streak = L.gnoise(np.stack([np.cos(a) * 9, np.sin(a) * 9, r * 2.0], 1), seed + 1)
        c = c * (1 + 0.14 * streak + 0.12 * n)[:, None]
        if bands:
            c = c * (1 + bands * np.sin(r * 26 + 2.4 * n))[:, None]
        if spots:
            d1, _, k = L.cells(q, 4.6, seed + 2)
            size = 0.16 + 0.20 * k
            on = L.step(size, size - 0.07, d1) * (k > 1 - spots)
            shadow = L.step(size + 0.10, size, d1) * (k > 1 - spots)
            c = c * (1 - 0.25 * shadow)[:, None]
            c = L.mix(c, spot, on)
        c = c * (1 - 0.35 * L.step(0.90, 1.0, r))[:, None]
        g = L.step(0.62, 0.66, v)
        fin = 0.5 + 0.5 * np.sin(a * 34)
        under = L.mix(gill * 0.42, gill, fin * 0.8 + 0.2) * (1.0 - 0.55 * L.step(0.66, 1.0, v))[:, None]
        return L.mix(c, under, g)
    return paint


def flat_tile(low, high, seed=0, freq=9.0, stripes=0.0):
    """Petites pièces unies : dégradé du pied (v = 0) à la pointe, un peu de grain."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(u, v):
        n = L.gnoise(np.stack([u * freq, v * freq * 1.6, u * 0], 1), seed)
        c = L.mix(low, high, np.clip(v + 0.25 * n, 0, 1))
        if stripes:
            c = c * (1 - 0.35 * L.step(0.2, 0.8, np.sin(v * stripes * math.tau)))[:, None]
        return c * (1 + 0.10 * L.gnoise(np.stack([u * 40, v * 40, u * 0], 1), seed + 1))[:, None]
    return paint


def speckle_tile(base, spot, seed=0):
    """Œuf : fond uni, mouchetures plus serrées au gros bout."""
    base, spot = np.asarray(base, F), np.asarray(spot, F)

    def paint(u, v):
        n = L.gnoise(np.stack([u * 6, v * 6, u * 0], 1), seed)
        d, _, k = L.cells(np.stack([u, v, u * 0], 1).astype(F), 13.0, seed + 1)
        c = base * (1 + 0.10 * n)[:, None]
        return L.mix(c, spot, L.step(0.36 * k, 0.36 * k - 0.10, d) * (k > 0.35) * (0.45 + 0.55 * L.step(0.8, 0.2, v)))
    return paint


# --- Mer ------------------------------------------------------------------------

def hull(t, low, high, seed=0, wide=0.115, show=0.096, tar=(26, 24, 24), nail=0.072, salt=(172, 172, 160), paint=None, ports=()):
    """Bordage de coque : bois délavé, goudron dans les joints, clous rivetés près du bord. show :
    hauteur visible, le reste est dans l'ombre de la planche du dessus ; paint : couleur d'une
    vieille peinture écaillée ; ports : abscisses de trous de nage."""
    q = np.stack([t.S * 0.55, t.V * 6.0, t.S * 0 + seed], 1).astype(F)
    w = L.pmap(lambda p: L.fbm(p, 4, 2, seed + 1), q)
    grain = L.pmap(lambda p: L.fbm(p, np.array([3, 26, 1], F), 3, seed + 2), q + (w * 0.05)[:, None])
    fine = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([t.S * 30, t.V * 850, t.S * 0], 1).astype(F)) * t.fine(0.0024)
    a = L.pmap(lambda p: L.fbm(p, 5, 3, seed + 4), t.P)
    c = L.mix(low, high, L.step(-0.45, 0.45, grain + 0.25 * fine + 0.35 * a))
    if paint is not None:
        flake = L.pmap(lambda p: L.fbm(p, np.array([9, 30, 9], F), 4, seed + 7), t.P) + 0.25 * grain
        c = L.mix(c, np.asarray(paint, F) * (0.86 + 0.24 * fine + 0.16 * a)[:, None], L.step(-0.02, 0.06, flake) * 0.92)
    split = L.step(0.90, 0.985, L.pmap(lambda p: L.ridges(p, np.array([1.6, 13, 1], F), 1, seed + 5), q)) * L.step(-0.1, 0.35, a)
    c = L.mix(c, tar, split * 0.85)
    c = L.mix(c, salt, L.step(0.12, 0.50, L.pmap(lambda p: L.fbm(p, np.array([9, 22, 9], F), 3, seed + 6), t.P)) * 0.30)
    c = L.mix(c, (74, 82, 52), L.step(0.10, 0.42, L.pmap(lambda p: L.fbm(p, np.array([7, 15, 7], F), 3, seed + 8), t.P)) * 0.34)
    h = 0.0008 * grain + 0.0004 * fine - 0.0026 * split
    d = np.hypot(((t.S / nail) % 1 - 0.5) * nail, t.V - 0.024)
    rust = L.step(0.030, 0.006, np.hypot(((t.S / nail) % 1 - 0.5) * nail * 1.8, np.maximum(0.024 - t.V, (t.V - 0.024) * 1.6)))
    c = L.mix(c, (104, 62, 40), rust * 0.42)
    head = L.step(0.0095, 0.0075, d)
    c = L.mix(c, np.array((92, 78, 66), F) * (1.25 - 60 * np.clip(d, 0, 0.01))[:, None], head)
    h = h + 0.0030 * np.sqrt(np.clip(1 - (d / 0.0095) ** 2, 0, 1))
    for s in ports:
        o = np.hypot(t.S - s, t.V - show * 0.50)
        ring = np.exp(-(((o - 0.027) / 0.005) ** 2))
        c = L.mix(c, np.asarray(high, F) * 1.12, ring * 0.7)
        c = L.mix(c, (12, 11, 12), L.step(0.0225, 0.0195, o))
        h = h + 0.0022 * ring
    edge = L.step(0.010, 0.002, t.V)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.18, 255), edge * 0.55)
    shadow = L.step(show - 0.026, show - 0.002, t.V)
    c = c * (1 - 0.62 * shadow)[:, None]
    c = L.mix(c, tar, L.step(show - 0.012, show - 0.004, t.V) * 0.7)
    return c * (0.90 + 0.16 * L.step(0.05, 0.015, t.V))[:, None], h


FISH_BONES = [  # arête de poisson, de -0,5 à 0,5
    [(0.0, 0.50), (-0.13, 0.40), (-0.155, 0.27), (-0.07, 0.17), (0.07, 0.17), (0.155, 0.27), (0.13, 0.40), (0.0, 0.50)],
    [(0.0, 0.17), (0.012, -0.05), (0.0, -0.34)],
    [(-0.035, 0.315), (0.035, 0.365)], [(-0.035, 0.365), (0.035, 0.315)],
    [(0.0, -0.34), (-0.15, -0.50), (0.0, -0.43), (0.15, -0.50), (0.0, -0.34)],
] + [[(-0.19 + 0.022 * k, 0.03 - 0.088 * k), (0.004, 0.085 - 0.088 * k), (0.19 - 0.022 * k, 0.03 - 0.088 * k)] for k in range(5)]


def sail(t, red=(126, 40, 32), cream=(196, 180, 146), band=0.082, seed=0, down=0.40, mark=None):
    """Voile de laine rayée, salie : trame, plis, accrocs, reprises, auréoles de sel, bas boueux.
    mark : (S, V, taille) d'une arête de poisson peinte au goudron."""
    P = t.P
    a = L.pmap(lambda p: L.fbm(p, 7, 4, seed + 1), P)
    v = t.V + 0.004 * L.gnoise(P * 11, seed + 2) + (band if mark else 0.0)
    k = np.abs(((v / band) % 2) - 1)
    c = L.mix(cream, red, L.step(0.45, 0.55, k + 0.05 * a))
    weave = np.sin(t.V * 2300) * np.sin(t.S * 2300) * t.fine(0.0028)
    slub = L.pmap(lambda p: L.gnoise(p, seed + 3), np.stack([t.V * 420, t.S * 34, t.V * 0], 1).astype(F))
    warp = L.pmap(lambda p: L.gnoise(p, seed + 5), np.stack([t.V * 40, t.S * 380, t.V * 0], 1).astype(F))
    c = c * (0.92 + 0.34 * a + 0.05 * weave + 0.11 * slub + 0.09 * warp)[:, None]
    fade = L.step(0.05, 0.45, L.pmap(lambda p: L.fbm(p, np.array([26, 7, 26], F), 3, seed + 6), P))
    c = L.mix(c, np.asarray(cream, F) * 0.78, fade * 0.42)                       # teinture passée
    seam = np.exp(-(((((v / band) + 0.5) % 1 - 0.5) * band / 0.0024) ** 2))
    stitch = (np.sin(t.S * 700) > 0.2) * np.exp(-(((np.abs((((v / band) + 0.5) % 1 - 0.5) * band) - 0.0052) / 0.0011) ** 2))
    c = c * (1 - 0.42 * seam)[:, None]
    c = L.mix(c, (52, 42, 33), stitch * 0.7)
    ring = L.pmap(lambda p: L.fbm(p, 9, 2, seed + 4), P)
    c = L.mix(c, (150, 142, 120), L.step(0.030, 0.0, np.abs(ring - 0.16)) * 0.40)
    c = c * (1 - 0.24 * L.step(0.10, 0.34, ring + 0.3 * a))[:, None]
    h = np.zeros(len(t), F)
    if mark:
        s0, v0, size = mark
        q = np.stack([(t.V - v0) / size, (s0 - t.S) / size, t.V * 0], 1).astype(F)
        q[:, :2] += 0.012 * np.stack([L.gnoise(P * 60, seed + 11), L.gnoise(P * 60, seed + 12)], 1)
        d = np.full(len(t), 9.0, F)
        for line in FISH_BONES:
            d = np.minimum(d, L.seg_dist(q, np.array([(x, y, 0) for x, y in line], F))[0])
        ink = L.step(0.030, 0.018, d) * L.step(-0.42, 0.02, L.pmap(lambda p: L.fbm(p, 48, 3, seed + 13), P) + 0.10)
        c = L.mix(c, (30, 25, 23), ink * 0.86)
    mud = L.step(down * 0.40, down * 1.0, t.S + 0.12 * a)
    c = L.mix(c, (62, 52, 40), mud * 0.70)
    fold = np.sin(t.V * 42 + 1.6 * np.sin(t.S * 6 + seed) + a * 2) + 0.5 * np.sin(t.V * 88 + 2.4 * np.sin(t.S * 9 + seed * 2) + a * 3)
    c = c * (0.86 + 0.17 * fold)[:, None]
    # reprise cousue
    x, y = t.V - 0.035, t.S - down * 0.42
    if not mark:
        gap = np.maximum(np.abs(x + 0.2 * y) - 0.030, np.abs(y) - 0.036)
        patch = L.step(0.002, 0.0, gap)
        c = L.mix(c, np.array((98, 84, 62), F) * (1 + 0.10 * weave + 0.24 * a + 0.12 * slub)[:, None], patch * 0.9)
        c = L.mix(c, (48, 38, 30), L.step(0.0030, 0.0014, np.abs(gap)) * (np.sin((x + y) * 620) > 0.1) * 0.8)
        h = h + 0.0012 * patch
    # accrocs effilochés, étirés dans le sens de la chute, plus nombreux vers le bas
    q = P * np.array([1.5, 0.85, 1.5], F) + 0.0035 * np.stack([slub, warp, slub * 0], 1)
    d1, _, luck = L.pmap(lambda p: L.cells(p, 15, seed + 21), q)
    d1 = d1 + 0.10 * L.pmap(lambda p: L.fbm(p, 60, 3, seed + 22), P)
    bad = luck > 0.93 - 0.12 * mud
    torn = L.step(0.24, 0.17, d1) * bad
    c = L.mix(c, np.asarray(cream, F) * 0.72, L.step(0.36, 0.24, d1) * bad * L.step(-0.2, 0.3, slub) * 0.5)
    c = L.mix(c, (22, 18, 16), torn * 0.92)
    return c * (0.55 + 0.45 * L.step(0.0, 0.09, t.S))[:, None], h + 0.0011 * fold + 0.0002 * weave + 0.0003 * slub - 0.0011 * seam - 0.0014 * torn


def shield(t, pattern, r, seed=0, wood=(122, 96, 66), rim=(78, 58, 40)):
    """Bouclier de planches peintes : motif, écailles de peinture, entailles, cercle de cuir cousu.
    pattern(x, y, rayon, angle) -> couleurs, en parts du rayon."""
    x, y = t.V / r, (r - t.S) / r
    d, a = np.hypot(x, y), np.arctan2(y, x)
    board = L.pmap(lambda p: L.fbm(p, np.array([1, 1, 1], F), 3, seed + 1), np.stack([t.V * 210, t.S * 9, t.S * 0], 1).astype(F))
    joint = np.exp(-(((((t.V / 0.056) + 0.5) % 1 - 0.5) * 0.056 / 0.0016) ** 2))
    base = L.mix(np.asarray(wood, F) * 0.62, wood, L.step(-0.4, 0.4, board))
    paint = pattern(x, y, d, a) * (0.92 + 0.14 * board)[:, None]
    chips = L.pmap(lambda p: L.fbm(p, np.array([34, 13, 34], F), 4, seed + 2), t.P) + 0.45 * L.step(0.72, 0.98, d) + 0.6 * joint
    c = L.mix(paint, base, L.step(0.18, 0.27, chips))
    c = c * (1 - 0.45 * joint)[:, None]
    h = -0.0012 * joint + 0.0005 * board - 0.0007 * L.step(0.18, 0.27, chips)
    cut = L.step(0.955, 0.995, L.pmap(lambda p: L.ridges(p, 9, 1, seed + 3), t.P)) * L.step(0.0, 0.3, L.pmap(lambda p: L.fbm(p, 6, 2, seed + 4), t.P))
    c = L.mix(c, np.asarray(wood, F) * 1.15, cut * 0.8)
    h = h - 0.0020 * cut
    edge = L.step(0.875, 0.895, d)
    c = L.mix(c, np.asarray(rim, F) * (0.9 + 0.3 * board)[:, None], edge)
    stitch = L.step(0.022, 0.012, np.abs(d - 0.905)) * (np.sin(a * 46) > 0.0)
    c = L.mix(c, (150, 128, 92), stitch * 0.75)
    c = L.mix(c, (70, 78, 60), L.step(0.10, 0.45, L.pmap(lambda p: L.fbm(p, 8, 3, seed + 5), t.P)) * 0.30)
    return c, h + 0.0020 * edge


def fin_tile(root, web, edge, spot, seed=0, rays=5):
    """Nageoire : rayons sombres, membrane veinée, taches et liseré clair."""
    root, web, edge, spot = (np.asarray(k, F) for k in (root, web, edge, spot))

    def paint(u, v):
        n = L.fbm(np.stack([u * 5, v * 3, u * 0], 1).astype(F), 1.0, 3, seed)
        c = L.mix(root, web, L.step(0.05, 0.55, v + 0.2 * n))
        c = L.mix(c, edge, L.step(0.62, 1.0, v + 0.16 * n) * 0.85)
        near = np.abs(((u * (rays - 1) + 0.5) % 1) - 0.5)
        fine = np.abs(((u * (rays - 1) * 6 + 0.8 * v + 0.5) % 1) - 0.5)
        c = c * (0.84 + 0.20 * L.step(0.05, 0.25, fine))[:, None]
        c = L.mix(c, root * 0.55, L.step(0.11, 0.03, near) * 0.75)
        d, _, k = L.cells(np.stack([u * 13, v * 6, u * 0], 1).astype(F), 1.0, seed + 1)
        c = L.mix(c, spot, L.step(0.30, 0.20, d) * (k > 0.55) * 0.7)
        return c * (0.62 + 0.38 * L.step(0.0, 0.30, v))[:, None]
    return paint


def barnacle_tile(shell=(176, 170, 152), groove=(92, 84, 74), hole=(26, 24, 26), seed=0):
    """Balane : plaques striées jusqu'au bord (v = 0,6), puis le trou sombre."""
    shell, groove, hole = (np.asarray(k, F) for k in (shell, groove, hole))

    def paint(u, v):
        n = L.fbm(np.stack([u * 7, v * 7, u * 0], 1).astype(F), 1.0, 3, seed)
        plate = np.abs(((u * 6 + 0.06 * n) % 1) - 0.5)
        c = L.mix(groove, shell, L.step(0.02, 0.16, plate) * 0.75 + 0.25)
        c = c * (0.78 + 0.34 * L.step(0.0, 0.58, v) + 0.12 * np.sin(v * 46 + 2 * n) + 0.10 * n)[:, None]
        c = L.mix(c, (96, 110, 82), L.step(0.30, 0.0, v) * 0.4)
        return L.mix(c, hole, L.step(0.60, 0.68, v))
    return paint


def kelp_tile(deep, mid, light, seed=0):
    """Lame de varech : nervure claire, fronces en chevron, bord roux translucide."""
    deep, mid, light = (np.asarray(k, F) for k in (deep, mid, light))

    def paint(u, v):
        n = L.fbm(np.stack([u * 2.2, v * 5, u * 0], 1).astype(F), 1.0, 3, seed)
        x = np.abs(u - 0.5) * 2
        crease = np.sin(v * 58 - x * 7 + 3.4 * n)
        c = L.mix(deep, mid, np.clip(0.25 + 0.75 * L.step(0.0, 0.8, v) + 0.45 * n, 0, 1))
        c = c * (0.86 + 0.24 * crease * (0.25 + 0.75 * x))[:, None]
        c = L.mix(c, light, L.step(0.66, 1.0, x + 0.12 * n) * 0.62)
        c = L.mix(c, light * 0.92, np.exp(-((x / 0.10) ** 2)) * 0.55)
        c = c * (1 - 0.40 * np.exp(-(((x - 0.20) / 0.07) ** 2)))[:, None]
        d, _, k = L.cells(np.stack([u * 5, v * 17, u * 0], 1).astype(F), 1.0, seed + 1)
        c = L.mix(c, (148, 140, 112), L.step(0.26, 0.18, d) * (k > 0.72) * 0.7)
        return np.clip(c, 0, 255) * (0.58 + 0.42 * L.step(0.0, 0.22, v))[:, None]
    return paint


def lamp_tile(dark, glass, flame, panes=6, seed=0):
    """Vitres de lanterne : flamme, verre inégal, suie en haut, plomb des bords."""
    dark, glass, flame = (np.asarray(k, F) for k in (dark, glass, flame))

    def paint(u, v):
        x = np.abs(((u * panes) % 1) - 0.5) * 2
        n = L.fbm(np.stack([u * 14, v * 6, u * 0], 1).astype(F), 1.0, 3, seed)
        c = L.mix(glass, dark, np.clip(0.55 * x ** 2 + 0.95 * L.step(0.34, 0.0, v + 0.10 * n) + 0.35 * L.step(0.78, 1.0, v), 0, 1))
        c = c * (0.90 + 0.22 * n)[:, None]
        wide = 0.42 * np.sqrt(np.clip((v - 0.26) / 0.42, 0, 1)) * np.sqrt(np.clip((0.96 - v) / 0.22, 0, 1))
        c = L.mix(c, flame, L.step(1.35, 0.55, x / np.maximum(wide, 1e-3)) * (v > 0.27) * (v < 0.96))
        return L.mix(c, dark * 0.5, L.step(0.90, 0.99, x))
    return paint


def glass_tile(deep, light, rope_, seed=0, turns=6, rows=4):
    """Flotteur de verre soufflé dans son filet : reflets, bulles, cordelettes en losanges."""
    deep, light, rope_ = (np.asarray(k, F) for k in (deep, light, rope_))

    def paint(u, v):
        n = L.fbm(np.stack([u * 6, v * 4, u * 0], 1).astype(F), 1.0, 3, seed)
        c = L.mix(deep, light, np.clip(L.step(0.75, 0.15, v) * 0.55 + 0.35 * n, 0, 1))
        c = L.mix(c, light * 1.25, np.exp(-(((v - 0.72) / 0.10) ** 2)) * 0.45)
        for k in (1, -1):
            q = np.abs(((u * turns + k * v * rows) % 1) - 0.5)
            c = c * (1 - 0.55 * np.exp(-(((q - 0.40) / 0.05) ** 2)))[:, None]
            twist = 0.82 + 0.25 * np.sin((u * turns - k * v * rows) * 40)
            c = L.mix(c, rope_ * twist[:, None], L.step(0.425, 0.455, q))
        return L.mix(c, rope_ * 0.8, np.maximum(L.step(0.09, 0.06, v), L.step(0.92, 0.95, v)))
    return paint


def cork_tile(low, high, seed=0):
    """Liège brun, crevassé."""
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(u, v):
        p = np.stack([u * 5, v * 3, u * 0], 1).astype(F)
        n = L.fbm(p, 1.0, 3, seed)
        c = L.mix(low, high, L.step(-0.4, 0.4, n))
        crack = L.step(0.86, 0.98, L.ridges(p, np.array([1, 3, 1], F), 1, seed + 1))
        c = L.mix(c, low * 0.35, crack * 0.8)
        d, _, k = L.cells(p * np.array([3, 3, 1], F), 1.0, seed + 2)
        c = L.mix(c, low * 0.45, L.step(0.26, 0.14, d) * (k > 0.5) * 0.8)
        return L.mix(c, low * 0.4, np.maximum(L.step(0.12, 0.04, v), L.step(0.88, 0.96, v)) * 0.7)
    return paint


def net(t, c, h, a, b, cord_=(122, 104, 72), size=0.0027, knot=0.0052, cell=0.040, where=1.0, seed=0):
    """Filet noué posé sur une surface : a, b numéros (réels) des deux familles de cordelettes,
    cell mètres entre elles (peut varier). Rend (couleurs, relief) avec l'ombre portée sous les cordes."""
    n = L.pmap(lambda p: L.gnoise(p, seed), t.P * 26)
    a, b = a + 0.05 * n, b + 0.05 * L.pmap(lambda p: L.gnoise(p, seed + 1), t.P * 24)
    da, db = (np.abs((q % 1) - 0.5) for q in (a, b))
    da, db = (0.5 - da) * cell, (0.5 - db) * cell
    d = np.minimum(da, db)
    k = np.hypot(da, db)
    rise = np.maximum(np.sqrt(np.clip(1 - (d / size) ** 2, 0, 1)), 1.5 * np.sqrt(np.clip(1 - (k / knot) ** 2, 0, 1)))
    shade = np.maximum(L.step(size * 2.6, size * 0.9, d), L.step(knot * 2.0, knot * 0.9, k))
    twist = 0.84 + 0.20 * np.sin((np.where(da < db, b, a)) * cell * 1400) * t.fine(0.0040)
    c = L.mix(c, c * (0.46, 0.48, 0.52), shade * where)
    c = L.mix(c, np.asarray(cord_, F) * (twist * (1 + 0.30 * n))[:, None], (rise > 0.05) * where)
    return c, h + 0.0030 * rise * where


def leopard(t, c, noise, dark=(0.42, 0.46, 0.50), light=1.42, pale=0.0, seed=0, size=1.0):
    """Robe de phoque léopard : éclaboussures sombres sur le clair, claires sur le sombre, de
    toutes tailles, plus serrées par plages. pale (0 à 1) : où la peau est claire."""
    P = t.P + 0.012 * np.stack([L.pmap(lambda p, k=k: L.gnoise(p * 17, seed + k), t.P) for k in range(3)], 1)
    many = L.pmap(lambda p: L.fbm(p, 3.2, 2, seed + 5), t.P)
    out = c
    for k, (freq, force) in enumerate(((13, 0.85), (27, 0.75), (52, 0.55))):
        s = L.pmap(lambda p: L.fbm(p, np.array([1.0, 0.72, 1.0], F) * freq / size, 2, seed + 10 + k), P) + 0.16 * many
        fine = t.fine(0.35 / freq)
        out = L.mix(out, c * np.asarray(dark, F), L.step(0.215, 0.275, s) * fine * force * (0.25 + 0.75 * pale))
        s = L.pmap(lambda p: L.fbm(p, np.array([1.0, 0.72, 1.0], F) * freq * 1.2 / size, 2, seed + 20 + k), P) - 0.16 * many
        out = L.mix(out, np.minimum(c * light + 9, 255), L.step(0.245, 0.315, s) * fine * force * 0.62 * (1 - 0.8 * pale))
    return out
