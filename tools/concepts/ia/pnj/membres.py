"""Corps humains, un volume par os du jeu : tronc, bras, avant-bras, poing, cuisse, tibia, pied.

Côté droit (+x) seulement, sauf le tronc : le côté gauche est un miroir, ou une deuxième pièce si
le personnage n'est pas symétrique. Chaque volume est dans le repère de son os (body_parts.gd).
Ces corps servent de moule : les vêtements (habits.py) poussent par-dessus.
"""
import math

import numpy as np

import opus_anatomie as A
import opus_lib as L
from atelier import STEP

F = np.float32


def tronc(carrure=1.0, poitrine=1.0, taille=1.0, hanches=1.0, ventre=0.0, femme=False, voute=0.0, plat=False, step=0.0036, low=0.47, high=1.56, side=0.43, front=0.33, back=0.34):
    """Du haut des cuisses à la base du cou, d'un seul tenant : bassin et torse y sont découpés
    ensuite. ventre : bedaine ; voute : dos rond ; plat : buste
    lisse, pour une cuirasse ; side, front, back : étendue du volume."""
    f = L.Field(L.ticks(-side, side, step * STEP), L.ticks(low, high, step * STEP), L.ticks(-front, back, step * STEP))
    c, p, w, h = carrure, poitrine, taille, hanches * (1.06 if femme else 1.0)
    b = 0.030 * voute
    f.ell((0, 0.800, 0.004), (0.178 * h, 0.125, 0.132), 0.04)
    f.ell((0, 0.985, -0.002), ((0.144 if femme else 0.162) * w, 0.150, 0.116 * (0.5 + 0.5 * w)), 0.075)
    f.ell((0, 1.185, 0.006 + b * 0.5), (0.200 * c, 0.190, 0.136 * p), 0.05)
    f.ell((0, 1.320, 0.012 + b), (0.218 * c, 0.105, 0.112), 0.05)
    f.path([(-0.262 * c, 1.378, 0.004 + b * 0.4), (-0.12, 1.420, 0.012 + b), (0, 1.440, 0.014 + b), (0.12, 1.420, 0.012 + b), (0.262 * c, 1.378, 0.004 + b * 0.4)], [0.056, 0.062, 0.066, 0.062, 0.056], 0.04, 20)
    f.path([(0, 1.36, 0.012 + b), (0, 1.52, 0.004)], [0.090, 0.066], 0.05, 8)
    if plat:     # sous une cuirasse ou un matelas : pas de pectoraux
        f.ell((0, 1.215, -0.050 * p), (0.176 * c, 0.165, 0.092), 0.06)
    elif femme:
        f.ell((0.078, 1.225, -0.098), (0.074, 0.070, 0.062), 0.035, (0.12, 0.14, 0), both=True)
    else:
        f.ell((0.088 * c, 1.262, -0.078 * p), (0.108, 0.078, 0.048), 0.045, (0.10, 0.20, -0.10), both=True)
        f.ell((0, 1.225, -0.082 * p), (0.110 * c, 0.095, 0.042), 0.045)
    f.ell((0.100 * c, 1.265, 0.100 + b * 1.2), (0.092, 0.110, 0.044), 0.045, both=True)
    f.ell((0.080, 0.800, 0.070), (0.088, 0.085, 0.070), 0.035, both=True)
    f.path([(0.115, 0.82, 0), (0.118, 0.70, -0.002), (0.116, low - 0.05, 0)], [0.104, 0.098, 0.088], 0.03, 8, both=True)
    if ventre > 0:
        f.ell((0, 1.010 - 0.02 * ventre, -0.052 - 0.034 * ventre), (0.150 + 0.036 * ventre, 0.150, 0.080 + 0.046 * ventre), 0.06)
        f.ell((0, 1.000, 0.0), (0.160 + 0.034 * ventre, 0.110, 0.120 + 0.012 * ventre), 0.05)
    return f


def bras(gros=1.0, femme=False, step=0.0032, room=0.0):
    """Du deltoïde au coude ; origine à l'épaule, coude à (0, -0,265, 0)."""
    g = gros * (0.88 if femme else 1.0)
    r = 0.155 * max(g, 1.0) + room
    f = L.Field(L.ticks(-r - 0.02, r, step * STEP), L.ticks(-0.375, 0.150 + room, step * STEP), L.ticks(-r, r, step * STEP))
    f.ell((-0.018, -0.020, 0.0), (0.080 * g, 0.084, 0.082 * g), 0.02)
    f.path([(-0.012, -0.010, 0.0), (0, -0.130, 0.004), (0, -0.265, 0.002)], [0.068 * g, 0.060 * g, 0.049 * g], 0.03, 14)
    f.ell((0.004, -0.140, -0.030), (0.044 * g, 0.080, 0.034 * g), 0.030)
    f.ell((0.004, -0.125, 0.034), (0.046 * g, 0.088, 0.032 * g), 0.030)
    f.ell((0, -0.265, 0.004), (0.050 * g, 0.050 * g, 0.050 * g), 0.02)
    return f


def muscles_bras(f, g=1.0, force=1.0):
    """Creuse les sillons d'un bras nu : trois chefs du deltoïde, biceps, triceps (repère de l'épaule)."""
    for at, r, h in (((0.004, -0.165, -0.064), 0.036, 0.0070), ((0.036, -0.115, 0.058), 0.036, 0.0055), ((0.066, -0.030, -0.010), 0.045, 0.0045), ((0.030, -0.020, -0.072), 0.036, 0.0035)):
        q = f.settle(np.array([np.array(at) * (g, 1, g)]), 0.0)[0]
        f.lumps([(q, r, h * force)])
    lines = (([(-0.010, 0.040, -0.085), (0.028, -0.045, -0.080), (0.056, -0.128, -0.026)], 0.015, 0.0052), ([(-0.010, 0.036, 0.085), (0.030, -0.050, 0.078), (0.056, -0.128, 0.024)], 0.015, 0.0050),
             ([(0.022, 0.066, -0.040), (0.066, -0.010, -0.040), (0.064, -0.105, -0.014)], 0.012, 0.0024), ([(0.022, 0.066, 0.040), (0.066, -0.010, 0.040), (0.064, -0.105, 0.014)], 0.012, 0.0024),
             ([(0.058, -0.130, -0.012), (0.052, -0.180, -0.026), (0.044, -0.238, -0.024)], 0.013, 0.0045), ([(0.056, -0.126, 0.016), (0.050, -0.180, 0.026), (0.040, -0.232, 0.022)], 0.013, 0.0042),
             ([(-0.050, -0.095, -0.020), (-0.050, -0.165, -0.016), (-0.044, -0.240, -0.010)], 0.014, 0.0045))
    for k, (line, wide, deep) in enumerate(lines):
        f.stroke(f.line([np.array(q) * (g, 1, g) for q in line], 18), wide, deep * force, 0.0, 0.35, seed=k)
    return f


def muscles_torse(f, force=1.0):
    """Haut d'un torse nu : clavicules, trapèzes, pectoraux, et un moignon d'épaule sous le deltoïde."""
    for s in (-1, 1):
        f.ell((s * 0.268, 1.374, 0.0), (0.074, 0.066, 0.070), 0.06)
        f.path([(s * 0.140, 1.340, -0.080), (s * 0.215, 1.362, -0.050), (s * 0.275, 1.374, -0.022)], [0.036, 0.040, 0.040], 0.050, 10)
        f.path([(s * 0.050, 1.520, 0.040), (s * 0.115, 1.478, 0.036), (s * 0.205, 1.436, 0.020)], [0.030, 0.035, 0.030], 0.030, 12)
        f.stroke(f.line([(s * 0.018, 1.408, -0.14), (s * 0.085, 1.428, -0.12), (s * 0.170, 1.430, -0.08)], 20), 0.020, -0.0050, 0.0, 0.7, seed=9)
        f.stroke(f.line([(s * 0.018, 1.255, -0.17), (s * 0.090, 1.232, -0.17), (s * 0.165, 1.262, -0.13), (s * 0.205, 1.318, -0.09)], 24), 0.022, 0.0070 * force, 0.0, 0.4, seed=3)
        f.stroke(f.line([(s * 0.165, 1.425, -0.075), (s * 0.198, 1.380, -0.098), (s * 0.212, 1.330, -0.092)], 14), 0.018, 0.0050 * force, 0.0, 0.35, seed=5)
    f.stroke(f.line([(0.0, 1.418, -0.12), (0.0, 1.330, -0.16), (0.0, 1.230, -0.17)], 18), 0.018, 0.0070 * force, 0.0, 0.35, seed=7)
    return f


def avant_bras(gros=1.0, femme=False, step=0.0030, room=0.0, wrist=0.031):
    """Du coude au poignet (0, -0,20, -0,022) ; origine au coude."""
    g = gros * (0.88 if femme else 1.0)
    r = 0.115 * max(g, 1.0) + room
    f = L.Field(L.ticks(-r, r, step * STEP), L.ticks(-0.290, 0.105 + room, step * STEP), L.ticks(-r - 0.03, r, step * STEP))
    f.ell((0, 0, 0.004), (0.050 * g, 0.050 * g, 0.050 * g), 0.02)
    f.path([(0, 0, 0.002), (0, -0.075, -0.006), (0, -0.155, -0.016), (0, -0.235, -0.027)], [0.047 * g, 0.049 * g, 0.038 * g, wrist * g], 0.02, 16)
    f.ell((0.012, -0.065, -0.016), (0.040 * g, 0.072, 0.036 * g), 0.025)
    return f


def poing(gros=1.0, femme=False, step=0.0016, gant=0.0, room=0.0, tenue=0.0170):
    """Poing droit fermé sur un manche posé à l'origine le long de z (l'arme vers -z). L'avant-bras
    arrive de -x, le dos de la main est en +y, les ongles et le pouce en -y. gant : épaisseur d'un
    gant (m). Le poing tourne avec l'arme, jusqu'à un quart de tour de l'avant-bras : il finit par un
    talon rond, sans bout de bras ; le poignet appartient à l'avant-bras (voir poignet). Rend (volume,
    repères des doigts)."""
    g = gros * (0.90 if femme else 1.0)
    f = L.Field(L.ticks(-0.135, 0.075 + room, step * STEP), L.ticks(-0.075 - room, 0.085 + room, step * STEP), L.ticks(-0.080 - room, 0.080 + room, step * STEP))
    e = gant
    span = 0.0236 * g
    fr = 0.0112 * g + e
    # talon rond, dos de la main bombé, paume
    f.path([(-0.063, 0.007, 0.000), (-0.050, 0.012, 0.0)], [0.031 * g + e, 0.032 * g + e], 0.012, 4, flat=((0, 1, 0), 0.86))
    f.ell((-0.046, 0.021, 0.002), (0.046, 0.0185 * g + e, 0.0450 * g + e), 0.014, (0, 0, 0.36))
    f.ell((-0.050, -0.010, -0.022), (0.031, 0.0190 * g + e, 0.0230 * g + e), 0.012, (0, 0.25, 0))
    f.ell((-0.046, -0.007, 0.024), (0.031, 0.0170 * g + e, 0.0190 * g + e), 0.012)
    f.ell((-0.022, 0.004, 0.0), (0.020, 0.030, 0.042 * g), 0.010)
    f.ell((-0.004, 0.002, 0.0), (0.0275 + e * 0.5, 0.0270 + e * 0.5, 0.0440 * g), 0.004)   # le creux est plein : une main vide ne montre pas de trou, un manche le traverse
    marks = {'phalanges': [], 'bouts': [], 'jointures': []}
    for k in range(4):   # index vers l'arme (-z), auriculaire derrière
        z = (k - 1.5) * span
        size = fr * (0.98, 1.04, 1.0, 0.86)[k]
        R = tenue + size * 0.98
        lag = (0.0, 0.0, 0.0, -0.05)[k]
        arc = []
        for deg, rr, bulk in ((118, 1.42, 1.10), (92, 1.34, 1.02), (64, 1.18, 0.96), (38, 1.20, 1.08), (8, 1.05, 0.94), (-24, 1.12, 1.02), (-56, 1.02, 0.92), (-88, 0.98, 0.88), (-112, 0.96, 0.66)):
            a = math.radians(deg) + lag
            arc.append((np.array([math.cos(a), math.sin(a), 0]) * R * rr + np.array([0, 0, z]), size * bulk))
        f.path([q for q, _ in arc], [r for _, r in arc], 0.0045, 40)
        marks['jointures'].append(arc[0][0] + np.array([0, size * 0.5, 0]))
        marks['phalanges'].append([arc[1][0], arc[3][0], arc[5][0], arc[7][0]])
        marks['bouts'].append((arc[7][0], L.unit(np.array([math.cos(math.radians(-88)), math.sin(math.radians(-88)), 0]))))
        f.path([(-0.066, 0.019 + e, z * 0.62), (-0.034, 0.0335 + e, z * 0.92), arc[0][0]], [0.0075 * g, 0.0088 * g, size * 0.96], 0.012, 12)   # métacarpiens
    # pouce replié par-dessus l'index et le majeur
    thumb = [(-0.066, -0.010, -0.030), (-0.040, -0.026 - e, -0.0420 * g), (-0.008, -0.0405 - e, -0.0400 * g), (0.0205, -0.0385 - e, -0.0300 * g)]
    f.path(thumb, [0.0165 * g + e, 0.0150 * g + e, 0.0132 * g + e, 0.0098 * g + e], 0.0065, 26)
    f.ell(thumb[2], (0.0135 * g + e,) * 3, 0.006)
    marks['pouce'] = (np.array(thumb[3]), np.array([0.6, -0.8, 0.1]))
    marks['r'] = fr
    if not gant:
        for k in range(4):   # plis des phalanges et tendons
            z = (k - 1.5) * span
            for deg in (92, 38, -24):
                a = math.radians(deg)
                c = np.array([math.cos(a), math.sin(a), 0]) * (tenue + fr * 2.05)
                f.stroke(f.settle([c + (0, 0, z - span * 0.42), c + (0, 0, z), c + (0, 0, z + span * 0.42)]), 0.0022, 0.0009, 0.0, 0.5)
    return f, marks


def poignet(gros=1.0, femme=False, gant=0.0, step=0.0024, bout=(0, -0.265, -0.03), haut=0.120):
    """Bout de l'avant-bras, dans la matière de la main : il entre dans le talon du poing et finit en
    boule, pour tenir dans tous les angles. Origine au coude ; bout : centre du poing ; haut : d'où il part."""
    g = gros * (0.90 if femme else 1.0)
    c = np.asarray(bout, float)
    way = c / np.linalg.norm(c)
    r = 0.0290 * g + gant
    f = L.Field(L.ticks(-0.050, 0.050, step * STEP), L.ticks(c[1] - 0.010, c[1] + haut + 0.004, step * STEP), L.ticks(c[2] - 0.046, c[2] + 0.060, step * STEP))
    f.path([c - way * (haut + 0.020), c - way * 0.080, c - way * 0.052], [r * 1.10, r * 0.97, r], 0.010, 10, flat=((0, 0, 1), 0.90))
    f.ell(c - way * 0.062 + (0.021 * g, 0, 0.004), (0.012 * g, 0.017, 0.014 * g), 0.012)   # os du poignet
    return f


def cuisse(gros=1.0, femme=False, step=0.0036, room=0.0):
    """De la hanche (origine) au genou (0, -0,41, 0)."""
    g = gros
    r = 0.150 * max(g, 1.0) + room
    f = L.Field(L.ticks(-r, r, step * STEP), L.ticks(-0.535, 0.110, step * STEP), L.ticks(-r, r, step * STEP))
    f.path([(0, 0.02, 0.0), (0.002, -0.150, -0.004), (0, -0.290, -0.006), (0, -0.410, -0.002)], [0.100 * g, 0.092 * g, 0.076 * g, 0.060 * g], 0.03, 16)
    f.ell((0.006, -0.170, -0.040), (0.070 * g, 0.140, 0.050 * g), 0.035)
    f.ell((0, -0.160, 0.044), (0.064 * g, 0.140, 0.046 * g), 0.035)
    f.ell((0, -0.410, -0.006), (0.060 * g, 0.058, 0.062 * g), 0.02)
    return f


def tibia(gros=1.0, step=0.0033, room=0.0):
    """Du genou (origine) à la cheville (0, -0,335, 0)."""
    g = gros
    r = 0.130 * max(g, 1.0) + room
    f = L.Field(L.ticks(-r, r, step * STEP), L.ticks(-0.415, 0.120 + room, step * STEP), L.ticks(-r - 0.01, r, step * STEP))
    f.ell((0, 0, -0.004), (0.059 * g, 0.057, 0.061 * g), 0.02)
    f.path([(0, 0, 0.0), (0, -0.110, 0.012), (0, -0.230, 0.014), (0, -0.335, 0.006), (0, -0.380, 0.004)], [0.056 * g, 0.056 * g, 0.044 * g, 0.038 * g, 0.040 * g], 0.02, 18)
    f.ell((0.003, -0.105, 0.036), (0.048 * g, 0.082, 0.038 * g), 0.030)
    return f


def pied(step=0.0026, long=1.0, large=1.0, bout=0.0, talon=0.014, semelle=0.012, room=0.0):
    """Pied chaussé, coordonnées prises du genou : cheville à -0,335, semelle à -0,412. bout :
    pointe relevée ou carrée (> 0 : plus carrée)."""
    f = L.Field(L.ticks(-0.105 - room, 0.105 + room, step * STEP), L.ticks(-0.418, -0.240, step * STEP), L.ticks(-0.255 * long - room, 0.125 + room, step * STEP))
    w = large
    toe = -0.195 * long
    f.path([(0, -0.235, 0.010), (0, -0.335, 0.008)], [0.052, 0.050], 0.02, 8)
    f.ell((0, -0.340, 0.012), (0.049, 0.048, 0.056), 0.02)
    f.ell((0, -0.372, 0.034), (0.043 * w, 0.040, 0.046), 0.02)                                                        # talon
    f.path([(0, -0.336, -0.010), (0.002, -0.360, -0.070), (0.004, -0.374, -0.130 * long), (0.003, -0.382, toe + 0.035)], [0.048, 0.046 * w, 0.041 * w, 0.030 * w], 0.025, 18, flat=((0, 1, 0), 0.86))
    f.ell((0.004, -0.386, toe + 0.050), ((0.047 + 0.006 * bout) * w, 0.030, 0.052), 0.018)
    f.ell((0.004, -0.392, -0.060), (0.034 * w, 0.018, 0.090), 0.02)                                                    # cambrure
    f.ell((-0.012, -0.384, toe + 0.040), (0.026 * w, 0.026, 0.040), 0.014)                                             # gros orteil, côté dedans
    f.shape(lambda X, Y, Z: F(-0.402) - Y, (-0.2, -0.43, -0.4), (0.2, -0.36, 0.2), 0.004, 'keep')
    if semelle:   # l'empreinte du pied, un peu débordante ; le talon, plus haut
        ys = f.ax[1]
        low_ = (ys > -0.404) & (ys < -0.372)
        print_ = f.d[:, low_, :].min(axis=1)[:, None, :]
        X, Y, Z = f.ax[0][:, None, None], f.ax[1][None, :, None], f.ax[2][None, None, :]
        f.d = np.minimum(f.d, np.maximum(print_ - F(0.0045), np.abs(Y - F(-0.402)) - F(semelle * 0.70)))
        if talon:
            f.d = np.minimum(f.d, np.maximum(np.maximum(print_ - F(0.0050), F(0.004) - Z), np.abs(Y - F(-0.402)) - F(talon * 0.80)))
        f.shape(lambda X, Y, Z: F(-0.412) - Y, (-0.2, -0.43, -0.4), (0.2, -0.39, 0.2), 0.001, 'keep')
    return f


def step_(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- Mains nues --------------------------------------------------------------------

def ongles(bag, mat, marks, g=1.0, long=0.010):
    """Ongles des quatre doigts et du pouce."""
    r = marks['r']
    for at, out in marks['bouts']:
        way = L.unit(np.array([-out[1] * -1.0, out[0] * -1.0, 0.0]))
        way = np.array([-0.98, -0.10, 0.0])
        A.nail(bag, mat, np.asarray(at) + out * r * 0.80 + way * r * -0.15, way, out, r * 1.45, long * g, 0.34, 0.10, 0.10, 0.75, rows=3, arc=4)
    at, out = marks['pouce']
    out = L.unit(out)
    way = L.unit(np.array([0.9, 0.35, 0.35]))
    A.nail(bag, mat, at + out * r * 0.78 - way * r * 0.2, way, out, r * 1.65, long * 1.2 * g, 0.34, 0.10, 0.10, 0.75, rows=3, arc=4)
