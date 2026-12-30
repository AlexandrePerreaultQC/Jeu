"""Les oiseaux des lieux isolés : les canards de bois qui appellent les vrais, le gibier pendu par le cou, le faucon sur son perchoir. Leurs formes
sont dans village/sculptures.py ; ici, leurs couleurs. Une couleur est donnée telle qu'on la voit : vu() la prépare pour les matières peintes."""
import math

import numpy as np

from atelier import UP, X, Y, Z, Bag, cord, ligature, tube, turn, unit  # noqa: F401
from coques import poser_figure


def vu(*c):
    """La teinte à donner pour voir la couleur c à l'écran."""
    return np.asarray(c, float) ** (1 / 2.2)


BLANC_, NOIR_, GRIS_ = vu(0.90, 0.89, 0.84), vu(0.10, 0.10, 0.12), vu(0.56, 0.56, 0.54)


def _peindre(v, base, zones):
    """La couleur de chaque point : base, puis chaque (masque, couleur) par-dessus."""
    c = np.broadcast_to(np.asarray(base, float), v.shape).copy()
    for m, q in zones:
        c = np.where(np.asarray(m)[:, None], q, c)
    return c


def _moucheture(v, clair, sombre, pas=0.0052, seuil=0.25):
    """Des écailles de plumes : des rangs décalés, chacun son liseré."""
    r = np.floor(v[:, 1] / pas * 0.9)
    q = np.sin(v[:, 0] / pas * 2.6 + r * 2.1) * np.cos(v[:, 1] / pas * 5.6) * np.cos(v[:, 2] / pas * 2.4 + r)
    return np.where((q > seuil)[:, None], sombre, clair)


def _tete(v):
    return (v[:, 0] > 0.0150) & (v[:, 1] > 0.0440)


def _robe_colvert(v):
    x, y, z = v.T
    aile = (y > 0.0245) & (np.abs(z) > 0.0085) & (x < 0.018) & (x > -0.060)
    return _peindre(v, GRIS_ * 1.12, [
        (x < -0.0500, BLANC_), ((x < -0.0400) & (y < 0.0290), NOIR_), ((y > 0.0385) & (x < -0.030), NOIR_),
        ((x > 0.0130) & (y < 0.0425), vu(0.38, 0.20, 0.13)), (aile, vu(0.44, 0.37, 0.30)),
        (aile & (x > -0.040) & (x < -0.012) & (y < 0.0345), BLANC_), (aile & (x > -0.0365) & (x < -0.0155) & (y < 0.0335), vu(0.14, 0.27, 0.52)),
        ((x > 0.0130) & (y > 0.0405) & (y < 0.0445), BLANC_), (_tete(v), vu(0.08, 0.30, 0.20)), (_tete(v) & (x > 0.0470), vu(0.80, 0.62, 0.20))])


def _robe_cane(v):
    x, y, z = v.T
    b = _moucheture(v, vu(0.56, 0.42, 0.27), vu(0.27, 0.19, 0.13))
    aile = (y > 0.0245) & (np.abs(z) > 0.0085)
    return _peindre(v, b, [(aile & (x > -0.0365) & (x < -0.0155) & (y < 0.0335), vu(0.18, 0.29, 0.50)), (_tete(v), vu(0.60, 0.47, 0.31)),
                           (_tete(v) & ((y > 0.0655) | (np.abs(y - 0.0615) < 0.0013)), vu(0.25, 0.18, 0.13)), (_tete(v) & (x > 0.0470), vu(0.62, 0.38, 0.17))])


def _robe_tadorne(v):
    x, y, z = v.T
    return _peindre(v, BLANC_, [
        ((x > 0.0020) & (x < 0.0230) & (y < 0.0400), vu(0.62, 0.31, 0.14)), ((np.abs(z) > 0.0100) & (y > 0.0330) & (x < 0.0020), NOIR_), ((x < -0.0600), NOIR_),
        ((y < 0.0040) & (x < 0.0020), NOIR_), ((x > 0.0130) & (y > 0.0425), vu(0.07, 0.22, 0.18)), (_tete(v) & (x > 0.0470), vu(0.74, 0.14, 0.10))])


def _robe_sarcelle(v):
    x, y, z = v.T
    b = _moucheture(v, vu(0.62, 0.61, 0.57), vu(0.36, 0.35, 0.34), 0.0040)
    aile = (y > 0.0245) & (np.abs(z) > 0.0085) & (x < 0.018)
    return _peindre(v, b, [
        ((x > 0.0150) & (y < 0.0430), _moucheture(v, vu(0.74, 0.62, 0.46), vu(0.28, 0.20, 0.15), 0.0046, 0.35)), ((x < -0.0420) & (y < 0.0300), vu(0.82, 0.68, 0.32)),
        (aile & (x > -0.0365) & (x < -0.0155) & (y < 0.0335), vu(0.10, 0.44, 0.27)), ((x > 0.0130) & (y > 0.0425), vu(0.44, 0.20, 0.10)),
        (_tete(v) & (((x - 0.036) / 0.0125) ** 2 + ((y - 0.0600) / 0.0056) ** 2 < 1) & (np.abs(z) > 0.0045), vu(0.09, 0.38, 0.25)), (_tete(v) & (x > 0.0470), vu(0.22, 0.22, 0.24))])


APPELANTS = {'colvert': _robe_colvert, 'cane': _robe_cane, 'tadorne': _robe_tadorne, 'sarcelle': _robe_sarcelle}


def canard_de_bois(b, at, cap, sorte='colvert', long=0.40, roulis=0.0, corde=True, triangles=2200):
    """Un appelant : un canard de bois peint, posé en « at », le bec vers le cap (degrés, 0 = +z) ; corde : l'anneau et le bout de sa ligne."""
    m = turn(cap, 0, roulis)
    k = long / 0.148
    p = poser_figure(b, 'canard', 'blanc', at, m @ Z, m @ UP, k, (1, 1, 1), triangles, creux=0.55, grain=0.22, nuance=APPELANTS[sorte])
    for s in (-1, 1):                                                                               # l'œil, un clou de verre
        q = p((0.0436, 0.0624, s * 0.0106))
        tube(b, 'lisse', [q - m @ X * 0.002, q + m @ X * 0.002], 0.0019 * k, 7, tint=(0.10, 0.10, 0.11))
    if corde:
        cord(b, [p((0.0300, 0.0080, 0)), p((0.0420, 0.0035, 0.004)), p((0.0520, 0.0020, 0.014)), p((0.0440, 0.0018, 0.026))], 0.006, 5, 0.92)
    return p


def _robe_faisan(v):
    x, y, z = v.T
    b = _moucheture(v, vu(0.60, 0.28, 0.10), vu(0.20, 0.10, 0.07), 0.0062, 0.30)
    aile = (np.abs(z) > 0.0150) & (y < -0.040) & (y > -0.125)
    queue = y < -0.1080
    rayes = np.sin(y / 0.0017) > 0.62
    return _peindre(v, b, [
        (aile, _moucheture(v, vu(0.66, 0.52, 0.34), vu(0.40, 0.25, 0.15), 0.0056, 0.15)), (queue, vu(0.66, 0.51, 0.30)), (queue & rayes, vu(0.20, 0.13, 0.09)),
        ((x > 0.0105) & (y < -0.0900) & (y > -0.130), vu(0.52, 0.46, 0.38)), ((y > -0.0150), BLANC_), ((y > -0.0085), vu(0.05, 0.17, 0.20)),
        ((x > 0.0130) & (((x - 0.0178) / 0.0062) ** 2 + ((y - 0.0062) / 0.0056) ** 2 < 1) & (np.abs(z) > 0.0035), vu(0.72, 0.09, 0.07)), ((x > 0.0245) & (y > -0.0120), vu(0.78, 0.72, 0.56))])


def _robe_pendu(v):
    x, y, z = v.T
    aile = (np.abs(z) > 0.0150) & (y < -0.040)
    return _peindre(v, vu(0.62, 0.61, 0.58), [
        ((y > -0.0520), vu(0.38, 0.19, 0.12)), (y < -0.1000, BLANC_), (aile, vu(0.42, 0.35, 0.28)), (aile & (y < -0.0700) & (y > -0.0920), BLANC_), (aile & (y < -0.0730) & (y > -0.0890), vu(0.13, 0.26, 0.52)),
        ((x > 0.0105) & (y < -0.0880), vu(0.80, 0.45, 0.16)), ((y > -0.0185), BLANC_), ((y > -0.0130), vu(0.08, 0.30, 0.20)), ((y > -0.0200) & ((x > 0.0232) | ((x > 0.0205) & (y < 0.0005))), vu(0.80, 0.62, 0.20))])


def oiseau_pendu(b, at, dehors, rng, sorte='faisan', k=3.4, corde=0.10, triangles=2400):
    """Un faisan ou un canard colvert pendu par le cou en « at » (le nœud, au-dessus), la gorge vers « dehors »."""
    at, d = np.asarray(at, float), unit(np.asarray(dehors, float) * (1, 0, 1))
    h = unit(UP + np.cross(UP, d) * rng.normal(0, 0.05))
    q = at - UP * corde
    poser_figure(b, sorte, 'basane', q, d, h, k * rng.uniform(0.95, 1.05), (1, 1, 1), triangles, creux=0.55, grain=1.4, nuance={'faisan': _robe_faisan, 'colvert': _robe_pendu}[sorte])
    a = np.linspace(0, 2 * np.pi, 13)
    e = np.cross(UP, d)
    cord(b, q - UP * 0.004 * k + (np.cos(a)[:, None] * d + np.sin(a)[:, None] * e) * 0.0066 * k, 0.0055, 5, 0.92)
    cord(b, [q - d * 0.0060 * k - UP * 0.004 * k, q + UP * corde * 0.4 - d * 0.006, at], 0.0050, 5, 0.92)


def _robe_faucon(v):
    x, y, z = v.T
    dos = (x < -0.004 + 0.0002 * y) | (np.abs(z) > 0.0135)
    barre = np.sin(y / 0.0014 + np.abs(z) * 160) > 0.25
    chap = (y > 0.0835 - 0.36 * (x - 0.0070)) & (x < 0.0205)
    plume = y > 0.1062
    return _peindre(v, vu(0.84, 0.77, 0.64), [
        (barre & (y < 0.0700), vu(0.40, 0.31, 0.24)), (dos, vu(0.30, 0.34, 0.40)), (dos & (np.sin(y / 0.0016 + x * 300) > 0.72), vu(0.44, 0.48, 0.53)),
        ((y < -0.0080), vu(0.36, 0.38, 0.42)), ((y < -0.0080) & (np.sin(y / 0.0011) > 0.5), vu(0.20, 0.21, 0.24)), ((y < 0.0140) & (x > -0.0060) & (y > -0.0060), vu(0.84, 0.62, 0.16)),
        (x > 0.0225, vu(0.30, 0.33, 0.38)), (chap, vu(0.56, 0.09, 0.08)), (chap & (np.abs(z) < 0.0011), vu(0.86, 0.68, 0.28)), (plume, vu(0.90, 0.88, 0.80)), (plume & (x < -0.0050), vu(0.14, 0.34, 0.24))])


def faucon(b, at, avant, rng, k=3.5, triangles=4200):
    """Un faucon chaperonné sur son perchoir, les serres en « at » ; ses jets de cuir et ses deux grelots."""
    at, d = np.asarray(at, float), unit(np.asarray(avant, float) * (1, 0, 1))
    p = poser_figure(b, 'faucon', 'basane', at, d, UP, k, (1, 1, 1), triangles, creux=0.52, grain=1.4, nuance=_robe_faucon)
    for s in (-1, 1):
        a = np.linspace(0, 2 * np.pi, 11)
        e = np.cross(d, UP)
        c = p((0.0048, 0.0080, s * 0.0092))
        cord(b, c + (np.cos(a)[:, None] * d + np.sin(a)[:, None] * e) * 0.0044 * k, 0.0045, 5, (0.62, 0.36, 0.26))
        q = p((0.0010, 0.0075, s * 0.0135))
        tube(b, 'laiton', [q + UP * 0.012, q, q - UP * 0.012], (0.005, 0.013, 0.005), 8, tint=(0.95, 0.84, 0.58))
        cord(b, [c - d * 0.012, c - d * 0.035 - UP * 0.10 + e * s * 0.01, c - d * 0.020 - UP * (0.24 + 0.03 * s)], 0.0050, 5, (0.62, 0.36, 0.26))
    return p
