"""Feu froid des chevaliers d'Opus : langues de flamme en pièces paramétrées, corps de feu en volume,
tresses nordiques et lames d'armure tournées.

Tuile attendue : 'lueur_flamme' (S du pied à la pointe, V autour, de 0 à 1).
"""
import math

import numpy as np

import armurerie as R
import opus_atours as K
import opus_lib as L

F = np.float32


# --- Flammes -------------------------------------------------------------------------------------------

def tongue(bag, base, way, length, r, g, sway=0.30, curl=(0, 0.30, 0), flat=0.42, n=9, sides=5, mat='lueur_flamme', turns=1.0):
    """Langue de flamme : bombée près du pied, ondulée, effilée. g : tirage (random.Random)."""
    d = L.unit(way)
    s = L.unit(np.cross(d, (0.31, 0.2, 0.93)))
    b = np.cross(d, s)
    a, ph = g.uniform(0, math.tau), g.uniform(0, math.tau)
    t = np.linspace(0, 1, n)
    wave = np.sin(ph + t * math.tau * 0.85 * turns) - math.sin(ph)
    P = np.asarray(base, float) + d * (length * t)[:, None] + (s * math.cos(a) + b * math.sin(a)) * (wave * t * sway * length * 0.42)[:, None] + np.asarray(curl, float) * (length * 0.55 * t ** 2)[:, None]
    rr = np.maximum(r * (0.62 + 1.25 * t) * (1 - t) ** 0.80 * (1 + 0.10 * np.sin(ph * 3 + t * 9)), r * 0.03)
    L.tube(bag, mat, P, rr, sides, flat=flat, up=np.broadcast_to(s * math.sin(a) - b * math.cos(a), (n, 3)), unit=True, twist=g.uniform(-3, 3))
    return P


def flame_tile(root, mid, tip, seed=0):
    """Flamme : pied presque blanc, corps vif, pointe qui s'assombrit ; veines dans la longueur."""
    def paint(u, v):
        q = u * math.tau
        n = L.gnoise(np.stack([np.cos(q) * 1.3, np.sin(q) * 1.3, v * 2.6], 1).astype(F), seed)
        s = L.gnoise(np.stack([np.cos(q) * 3.4, np.sin(q) * 3.4, v * 3.4 + n], 1).astype(F), seed + 1)
        k = v + 0.24 * n
        c = L.mix(root, mid, L.step(0.02, 0.34, k))
        c = L.mix(c, tip, L.step(0.40, 0.98, k))
        return np.clip(c * (1 + 0.46 * s)[:, None], 0, 255)
    return paint


def fire(t, root, mid, tip, seed=0, rise=(0, 1, 0), size=1.0):
    """Corps de feu en volume : veines étirées le long de rise, creux sombres."""
    r = np.asarray(rise, F)
    along = t.P @ r
    Q = t.P + np.outer(along, r) * F(-0.78)                      # étiré dans le sens de la montée
    n = L.pmap(lambda p: L.fbm(p, 13 / size, 3, seed), Q)
    s = L.pmap(lambda p: L.gnoise(p * F(52 / size), seed + 1), Q + F(0.020) * n[:, None])
    k = 0.46 + 0.50 * s + 0.42 * n
    c = L.mix(tip, mid, L.step(0.10, 0.62, k))
    c = L.mix(c, root, L.step(0.66, 1.05, k))
    return L.mix(c, tip, L.step(-10, -120, t.C1) * 0.6), np.zeros(len(t), F)


# --- Tresse ----------------------------------------------------------------------------------------------

def plait(u, v, half, period, strands=3, width=0.27, swing=0.68):
    """Tresse nordique vue à plat : u le long, v en travers (mètres), demi-hauteur half. Rend (part
    couverte, 0 à 1 ; bombé du brin, 0 à 1). Le brin du dessus coupe celui du dessous."""
    x = np.asarray(u) / period * math.tau
    top = np.full(len(x), -9.0, F)
    on, high = np.zeros(len(x), F), np.zeros(len(x), F)
    w = width * half
    for k in range(strands):
        a = x + math.tau * k / strands
        z = np.sin(2 * a)
        d = np.abs(v - swing * half * np.sin(a)) / np.sqrt(1 + (swing * half * math.tau / period * np.cos(a)) ** 2)
        over = (d < w * 1.42) & (z > top)
        on = np.where(over, L.step(w * 1.04, w * 0.84, d), on)
        high = np.where(over, np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)), high)
        top = np.where(over, z, top)
    return on.astype(F), high.astype(F)


# --- Lames et dômes d'armure ---------------------------------------------------------------------------

def facing(P, out):
    """Vrai si la plaque P (n, m, 3) doit être retournée pour regarder du côté out."""
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    return bool((N.reshape(-1, 3).mean(0) @ np.asarray(out, float)) < 0)


def hoop(bag, mat, sheath, y0, y1, grow=0.010, bead=0.0060, wave=None, tilt=0.0, n=4, m=33, shift=0.0, thick=0.006, off=0.0, start=0.0):
    """Lame fermée autour du corps, de y0 à y1, évasée de grow ; wave(a) : découpe du bas."""
    a = np.linspace(-math.pi, math.pi, m)
    rows = []
    for u in np.linspace(0, 1, n):
        row = []
        for q in a:
            y = y0 + (y1 - y0) * u + (wave(q) if wave else 0.0) * u + tilt * math.cos(q + start)
            row.append(sheath.point(y, q, off + grow * u))
        rows.append(row)
    return R.plate(bag, mat, np.array(rows), thick, bead, sides='tb' if n > 3 else 'b', shift=shift)


def cap(bag, mat, centre, radii, tilt, t0, t1, n=6, m=25, bead=0.006, thick=0.007, shift=0.0, sides='b', dent=0.0, turn=0.0):
    """Lame d'épaulière : calotte ou bande d'ellipsoïde, du pôle (t0, degrés) au bord (t1)."""
    a = np.linspace(-math.pi, math.pi, m)
    ca, sa = math.cos(tilt), math.sin(tilt)
    rows = []
    for t in np.radians(np.linspace(t0, t1, n)):
        r = math.sin(t) * (1 + dent * np.cos(a * 9) * max(0.0, math.sin(t)) ** 6)
        x, y, z = radii[0] * r * np.cos(a), np.full(m, radii[1] * math.cos(t)), radii[2] * r * np.sin(a)
        x, y = x * ca - y * sa, x * sa + y * ca
        x, z = x * math.cos(turn) - z * math.sin(turn), x * math.sin(turn) + z * math.cos(turn)
        rows.append(np.stack([x, y, z], 1) + np.asarray(centre, float))
    P = np.array(rows)
    return R.plate(bag, mat, P, thick, bead, sides=sides, shift=shift, flip=facing(P, (0, 1, 0)))
