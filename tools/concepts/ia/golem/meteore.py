"""Matières d'une météorite pour les golems : croûte de fusion aux creux de pouce, fer-nickel poli et
attaqué à l'acide (lamelles croisées à soixante degrés), cristaux d'olivine qui luisent."""
import math

import numpy as np

import coulee as G
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
GOLD = ((24, 17, 8), (112, 78, 8), (222, 176, 24), (255, 232, 128))        # lave dorée : peau, sombre, vif, blanc
OLIVINE = ((12, 22, 8), (46, 76, 16), (126, 156, 30), (238, 232, 146))     # cristal : fond, corps, vif, cœur
TAIL = ((244, 176, 62), (218, 118, 16), (104, 32, 6))                      # traîne de feu : pied, corps, pointe
FAMILIES = L.unit(np.array([(1, 1, 1), (-1, 1, 1), (1, -1, 1), (1, 1, -1)], float) @ L.turn(0.35, 0.60, 0.20).T).astype(F)


def crust(t, seed=0, apex=(0, 1.45, 0.55), hot=None, low=(25, 21, 21), high=(82, 70, 62)):
    """Croûte de fusion : peau noire et mate, filets coulés depuis apex, arêtes usées, rouille, fentes
    de retrait. hot (0 à 1) : là où les fentes rougeoient encore."""
    P = t.P
    n = L.pmap(lambda p: L.fbm(p, 4.5, 4, seed + 1), P)
    b = L.pmap(lambda p: L.fbm(p, 19, 3, seed + 2), P)
    g = L.pmap(lambda p: L.gnoise(p * 130, seed + 3), P) * t.fine(0.008)
    o = P - np.asarray(apex, F)
    r = np.linalg.norm(o, axis=1)
    turn = np.arctan2(o[:, 1], o[:, 0])
    flow = L.gnoise(np.stack([np.cos(turn) * 26, np.sin(turn) * 26, r * 4 + 0.6 * n], 1).astype(F), seed + 4) * t.fine(0.014)
    c = L.mix(low, high, np.clip(0.34 + 0.50 * n + 0.22 * flow + 0.18 * b + 0.22 * t.U, 0, 1))
    c = c * (1 + 0.13 * g)[:, None]
    rust = L.step(0.18, 0.52, L.pmap(lambda p: L.fbm(p, 8, 4, seed + 5), P) - 0.0016 * np.clip(t.C1, -80, 80))
    c = L.mix(c, np.asarray((128, 78, 42), F) * (0.8 + 0.4 * b)[:, None], rust * 0.55)
    c = L.mix(c, (10, 9, 10), np.clip(L.step(-6, -55, t.C1) * 0.62 + L.step(-2, -20, t.C2) * 0.32 + L.step(0.66, 0.30, t.O) * 0.42, 0, 0.9))
    c = L.mix(c, (154, 138, 122), L.step(18, 95, t.C1) * 0.62)
    w = np.stack([b, n, -b], 1) * F(0.012)
    d1, d2, k = L.pmap(lambda p: L.cells(p, 12, seed + 6), P + w)
    crack = L.step(0.055, 0.012, d2 - d1) * L.step(0.35, 0.6, k)
    c = L.mix(c, (7, 6, 7), crack * 0.85)
    if hot is not None:
        k = np.clip(hot, 0, 1)
        c = G.glow_on(c, k * L.step(0.34, 0.0, d2 - d1) * 0.55, (150, 104, 14), 0.55)
        c = L.mix(c, G.heat(np.clip(0.30 + 0.62 * L.step(0.075, 0.0, d2 - d1), 0, 1), GOLD), k * L.step(0.10, 0.030, d2 - d1))
    return c, 0.0012 * b + 0.0007 * g - 0.0022 * crack


def etched(t, seed=0, size=0.0150, low=(46, 46, 52), dark=(24, 23, 27), tone=1.0):
    """Fer-nickel attaqué : quatre familles de lamelles, chacune avec son reflet, liserés clairs."""
    P = t.P + L.pmap(lambda p: np.stack([L.fbm(p, 9, 2, seed + j) for j in range(3)], 1), t.P) * F(0.0035)
    n = L.pmap(lambda p: L.fbm(p, 6, 3, seed + 5), t.P)
    b = L.pmap(lambda p: L.fbm(p, 40, 2, seed + 6), t.P)
    c = L.mix(dark, low, np.clip(0.55 + 0.6 * n + 0.3 * b, 0, 1))
    fine = t.fine(size * 0.7)
    h = np.zeros(len(t), F)
    for j, f in enumerate(FAMILIES):
        s = P @ f / F(size * (1 + 0.18 * j)) + 7.7 * j
        i = np.floor(s)
        d = np.abs(s - i - 0.5)
        wide = 0.17 + 0.24 * G.hashed(i, j * 2.3, seed)
        q = np.stack([P[:, 0] * 9 + i * 3.1, P[:, 1] * 9 + j * 5.7, P[:, 2] * 9], 1).astype(F)
        here = L.step(-0.10, 0.02, L.pmap(lambda p: L.gnoise(p, seed + 11), q))
        shine = 0.5 + 0.5 * np.sin(2.3 * j + 3.4 * (t.N @ np.roll(FAMILIES, 1, 0)[j]) + 2.2 * G.hashed(i, j * 7.1, seed))
        plate = L.step(wide, wide - 0.05, d) * here * fine
        c = L.mix(c, L.mix((56, 55, 62), (118, 115, 118), shine) * F(tone), plate * 0.66)
        rim = L.step(0.045, 0.0, np.abs(d - wide)) * here * fine
        c = L.mix(c, np.asarray((156, 151, 142), F) * tone, rim * 0.42)
        h = h + 0.0004 * plate
    c = L.mix(c, (120, 72, 38), L.step(0.24, 0.55, n - 0.0020 * np.clip(t.C1, -80, 80)) * 0.45)
    c = L.mix(c, (14, 13, 15), np.clip(L.step(-6, -60, t.C1) * 0.70 + L.step(-2.5, -22, t.C2) * 0.35 + L.step(0.68, 0.30, t.O) * 0.42, 0, 0.92))
    c = L.mix(c, (186, 180, 170), L.step(24, 110, t.C1) * 0.42)
    return c, h


def crystal(bag, mat, at, way, ln, r, g, sides=6):
    """Cristal : prisme à six pans et pointe décentrée. Tuile : S depuis la pointe, V d'un pan à l'autre."""
    d = L.unit(way)
    u = L.unit(np.cross(d, (0.31, 0.2, 0.93)))
    v = np.cross(d, u)
    a = np.arange(sides) / sides * math.tau + g.uniform(0, 1)
    k = np.array([g.uniform(0.82, 1.14) for _ in a])
    at = np.asarray(at, float)
    ring = lambda s, q, tilt: at + d * (ln * s) + ((np.cos(a) * k)[:, None] * u + (np.sin(a) * k)[:, None] * v) * r * q + d * (np.cos(a - tilt) * r * 0.55 * (s > 0.5))[:, None]
    t0 = g.uniform(0, math.tau)
    rows = [np.broadcast_to(at + d * ln + (u * math.cos(t0) + v * math.sin(t0)) * r * 0.22, (sides, 3)) + ((np.cos(a))[:, None] * u + (np.sin(a))[:, None] * v) * r * 0.02, ring(g.uniform(0.60, 0.76), 0.96, t0), ring(0.0, 0.78, 0)]
    bag.grid(mat, np.array(rows)[::-1], np.array([1.0, 0.34, 0.0]), np.linspace(0, 1, sides + 1), closed=True)


def gem_tile(colors=OLIVINE, sides=6, seed=0):
    """Tuile d'un cristal ; u : autour (un pan par sixième), v : de la pointe au pied."""
    tones = [(0.30 + 0.62 * ((k * 0.618 + 0.21 * seed) % 1.0)) for k in range(sides)]

    def paint(u, v):
        x = np.asarray(u) * sides
        i = np.clip(np.floor(x).astype(int), 0, sides - 1)
        f = x - i
        tone = np.asarray(tones, F)[i]
        n = L.gnoise(np.stack([x * 1.3, np.asarray(v) * 4.0, x * 0], 1).astype(F), seed + 3)
        s = L.gnoise(np.stack([x * 7, np.asarray(v) * 1.2, x * 0], 1).astype(F), seed + 4)
        tip = L.step(0.36, 0.30, v)
        k = 0.20 + 0.52 * tone + 0.16 * n + 0.10 * s + 0.12 * tip * np.where(i % 2, 1, -1) + 0.16 * L.step(0.55, 1.0, v)
        k = k + 0.34 * L.step(0.060, 0.015, np.minimum(f, 1 - f)) + 0.26 * L.step(0.035, 0.0, np.abs(np.asarray(v) - 0.34))
        return G.heat(np.clip(k, 0.05, 0.97), colors)
    return paint
