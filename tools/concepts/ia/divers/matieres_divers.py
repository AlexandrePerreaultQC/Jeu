"""Matières du convoi, de la météorite, de la couronne et du rituel : elles s'ajoutent à celles du village (../village/matieres_village.py),
même format, tout est calculé.

    python matieres_divers.py <dossier> [nom nom …]        (sans nom : celles d'ici seulement)

Ce qui luit porte déjà sa couleur dans l'image : l'éclat d'un .glb ordinaire ne lit pas la couleur des sommets.
orfevre1 à orfevre3 : les frises de chaque famille (mêmes rangs que FRISES) en métal ou en ivoire ; trait1 à trait3 : les mêmes, en
traits de lumière. Les images de lumière (« blend » et « glow » ensemble) n'ont pas de relief : leur trou est dans l'image.
1 : fer des brumes, 2 : guilde, 3 : os et mer.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../lieux'), os.path.join(HERE, '../armes')]

import numpy as np  # noqa: E402
from scipy import ndimage  # noqa: E402

import matieres as M  # noqa: E402
import matieres_village as V  # noqa: E402
from matieres import N, fbm, mix, noise, splits, step, times, worley  # noqa: E402

LUMIERE = dict(blend=True, two=True, rough=1.0, spec=0.0)
FAMILLES = (1, 2, 3)

M.TILE.update(argent_vieux=(0.36, 0.36), gravure3=(0.96, 0.96), or_royal=(0.40, 0.40), acier_noir=(0.30, 0.30), plume=(1.0, 1.0), velours=(0.30, 0.30), rubis=(0.14, 0.14), braise=(0.14, 0.14), saphir=(0.14, 0.14), eau_marine=(0.14, 0.14),
              nacre=(0.30, 0.30), corail=(0.16, 0.16), ivoire=(0.60, 0.30), damasse=(0.40, 0.40),
              obsidienne=(4.0, 4.0), lave=(5.0, 5.0), fer_ciel=(6.0, 6.0), ambre=(3.0, 3.0), ammonite=(6.0, 3.0), verre_mer=(3.0, 3.0), sable_cuit=(4.0, 4.0), terre_cuite_ciel=(3.0, 3.0),
              marbre=(2.4, 2.4), marbre_noir=(2.4, 2.4), fer_nuit=(1.3, 1.3), or_ancien=(1.1, 1.1), perle_vive=(0.40, 0.40),
              **{'orfevre%d' % k: (0.96, 0.96) for k in FAMILLES}, **{'trait%d' % k: (0.96, 0.96) for k in FAMILLES},
              **{'%s%d' % (n, k): (1.0, 1.0) for n in ('ame', 'feu', 'vif', 'flamme', 'rayon', 'onde', 'etincelle', 'halo', 'brulure', 'suie', 'manteau') for k in FAMILLES}, **{'joint%d' % k: (2.6, 1.0) for k in FAMILLES})
M.PAINTS.update(argent_vieux=dict(rough=0.30, metal=0.45, spec=0.65, bump=0.7, glow=[0.16, 0.52]), gravure3=dict(rough=0.42, spec=0.45, bump=0.6, glow=[0.07, 0.46]),
                or_royal=dict(rough=0.27, metal=0.50, spec=0.7, bump=0.6, glow=[0.10, 0.58]), acier_noir=dict(rough=0.34, metal=0.45, spec=0.6, bump=0.7, glow=[0.08, 0.34]),
                plume=dict(rough=0.32, metal=0.45, spec=0.65, bump=0.9, glow=[0.16, 0.52], two=True), velours=dict(rough=0.92, spec=0.25, bump=0.7, glow=[0.05, 0.24]),
                rubis=dict(rough=0.10, spec=0.8, bump=0.3, glow=[0.55, 1.25], rim=0.35), braise=dict(rough=0.14, spec=0.7, bump=0.4, glow=[0.85, 1.7], rim=0.25),
                saphir=dict(rough=0.10, spec=0.8, bump=0.3, glow=[0.55, 1.2], rim=0.35), eau_marine=dict(rough=0.10, spec=0.8, bump=0.3, glow=[0.55, 1.2], rim=0.40),
                nacre=dict(rough=0.20, spec=0.6, bump=0.25, glow=[0.05, 0.56], rim=0.22), corail=dict(rough=0.55, spec=0.4, bump=0.8, glow=[0.10, 0.48]),
                ivoire=dict(rough=0.40, spec=0.45, bump=0.6, glow=[0.07, 0.46]), damasse=dict(rough=0.36, metal=0.40, spec=0.6, bump=0.5),
                obsidienne=dict(rough=0.30, spec=0.6, bump=1.0), lave=dict(rough=0.75, spec=0.2, bump=0.9, glow=[1.05, 1.75]), fer_ciel=dict(rough=0.38, metal=0.45, spec=0.6, bump=0.8),
                ambre=dict(rough=0.12, spec=0.8, bump=0.5, glow=[0.70, 1.45], rim=0.30), ammonite=dict(rough=0.62, spec=0.4, bump=1.0), verre_mer=dict(rough=0.12, spec=0.8, bump=0.5, glow=[0.55, 1.25], rim=0.35),
                sable_cuit=dict(rough=0.42, spec=0.5, bump=0.9), terre_cuite_ciel=dict(rough=0.95, spec=0.12, bump=1.1),
                perle_vive=dict(rough=0.14, spec=0.7, bump=0.15, glow=[0.42, 1.25], rim=0.35), or_ancien=dict(rough=0.34, metal=0.48, spec=0.65, bump=0.5, glow=[0.04, 0.22]), fer_nuit=dict(rough=0.42, metal=0.42, spec=0.6, bump=0.6, glow=[0.05, 0.22]), marbre=dict(rough=0.32, spec=0.5, bump=0.2), marbre_noir=dict(rough=0.28, spec=0.5, bump=0.2),
                orfevre1=dict(rough=0.40, metal=0.45, spec=0.6, bump=1.0, glow=[0.08, 0.42]), orfevre2=dict(rough=0.30, metal=0.48, spec=0.65, bump=1.0, glow=[0.09, 0.50]),
                orfevre3=dict(rough=0.42, spec=0.45, bump=0.8, glow=[0.06, 0.42]),
                **{'trait%d' % k: dict(LUMIERE, glow=[1.15, 1.7], rang=2) for k in FAMILLES}, **{'ame%d' % k: dict(rough=0.15, spec=0.6, glow=[1.0, 1.7], rim=0.6) for k in FAMILLES},
                **{'feu%d' % k: dict(rough=0.30, spec=0.3, glow=[0.80, 1.05], rim=0.35) for k in FAMILLES}, **{'vif%d' % k: dict(rough=0.22, spec=0.6, glow=[0.95, 1.45], rim=0.25) for k in FAMILLES},
                **{'flamme%d' % k: dict(LUMIERE, glow=[1.15, 1.6], rang=3) for k in FAMILLES}, **{'rayon%d' % k: dict(LUMIERE, glow=[1.9, 1.7], rang=1) for k in FAMILLES},
                **{'onde%d' % k: dict(LUMIERE, glow=[1.1, 1.5], rang=2) for k in FAMILLES}, **{'etincelle%d' % k: dict(LUMIERE, glow=[1.4, 2.0], rang=4) for k in FAMILLES},
                **{'halo%d' % k: dict(LUMIERE, glow=[0.55, 0.85], rang=1) for k in FAMILLES}, **{'manteau%d' % k: dict(LUMIERE, glow=[1.0, 1.25], rang=2, add=False) for k in FAMILLES}, **{'joint%d' % k: dict(rough=0.55, spec=0.45, bump=0.7, glow=[1.0, 1.7]) for k in FAMILLES},
                **{'brulure%d' % k: dict(rough=1.0, spec=0.05, blend=True) for k in FAMILLES}, **{'suie%d' % k: dict(rough=1.0, spec=0.05, blend=True) for k in FAMILLES})


def _grille(n=N, m=N):
    return np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(m) + 0.5) / m, indexing='ij')           # y, x


def _rampe(t, stops):
    """Une couleur par valeur : stops [(t, (r, v, b)), …]."""
    t = np.asarray(t, float)
    at = [s for s, _ in stops]
    return np.stack([np.interp(t, at, [c[k] for _, c in stops]) for k in range(3)], -1)


# --- Orfèvrerie -------------------------------------------------------------------------------------------------

def or_royal():
    """Or battu puis bruni : grandes ondes douces, un voile de coups de marteau, le brun chaud des creux."""
    warp = (0.03 * noise(7, 7, 2011), 0.03 * noise(7, 7, 2013))
    _, d, who, (ox, oy) = worley(12, 12, 2015, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 10, mode='wrap')
    big, fine = fbm(3, 3, 2017, 4, 0.5), fbm(6, 150, 2019, 3)
    h = 0.5 + 0.34 * lean + 0.30 * big + 0.008 * fine
    c = _rampe(h, [(0.18, (0.46, 0.235, 0.050)), (0.45, (0.86, 0.555, 0.150)), (0.66, (1.0, 0.760, 0.300)), (0.86, (1.0, 0.900, 0.560))])
    pit = step(0.50, 0.72, noise(40, 40, 2021)) * step(0.05, 0.45, fbm(5, 5, 2023, 3))
    return times(mix(c, (0.34, 0.17, 0.05), 0.55 * pit), 1 + 0.015 * fine), h - 0.2 * pit, 0.0022


def or_ancien():
    """L'or des grandes pièces : bruni, patiné, des creux de tabac, à peine martelé."""
    warp = (0.03 * noise(7, 7, 2851), 0.03 * noise(7, 7, 2853))
    _, d, who, (ox, oy) = worley(15, 15, 2855, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 9, mode='wrap')
    big, fine = fbm(4, 4, 2857, 5, 0.55), fbm(8, 170, 2859, 3)
    h = 0.5 + 0.26 * lean + 0.26 * big + 0.02 * fine
    c = _rampe(h, [(0.18, (0.330, 0.185, 0.060)), (0.45, (0.600, 0.395, 0.145)), (0.66, (0.780, 0.565, 0.245)), (0.88, (0.960, 0.830, 0.520))])
    pit = step(0.46, 0.70, noise(50, 50, 2861)) * step(0.05, 0.45, fbm(5, 5, 2863, 3))
    return times(mix(c, (0.24, 0.135, 0.050), 0.45 * pit), 1 + 0.03 * fine), h - 0.1 * pit, 0.0034


def acier_noir():
    """Fer forgé de nuit : presque noir, des facettes, les arêtes bleuies au feu puis polies."""
    warp = (0.03 * noise(9, 9, 2031), 0.03 * noise(9, 9, 2033))
    _, d, who, (ox, oy) = worley(12, 12, 2035, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 6, mode='wrap')
    big, fine = fbm(4, 4, 2037, 5, 0.6), fbm(40, 40, 2039, 3, 0.6)
    h = 0.5 + 0.62 * lean + 0.22 * big + 0.08 * fine
    c = _rampe(h, [(0.12, (0.105, 0.105, 0.120)), (0.45, (0.250, 0.250, 0.275)), (0.70, (0.430, 0.430, 0.455)), (0.92, (0.70, 0.69, 0.68))])
    c = mix(c, (0.36, 0.215, 0.145), 0.45 * step(0.28, 0.62, fbm(6, 6, 2041, 5, 0.6)))
    return times(c, 1 + 0.06 * fine), h, 0.0030


def fer_nuit():
    """Le même fer, pour de grandes pièces : larges coups de marteau, rayures, un peu de rouille, presque noir."""
    warp = (0.03 * noise(7, 7, 2231), 0.03 * noise(7, 7, 2233))
    _, d, who, (ox, oy) = worley(13, 13, 2235, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 9, mode='wrap')
    big, fine = fbm(4, 4, 2237, 5, 0.6), fbm(60, 60, 2239, 3, 0.6)
    scratch = fbm(5, 150, 2241, 3)
    h = 0.5 + 0.34 * lean + 0.24 * big + 0.05 * fine
    c = _rampe(h, [(0.12, (0.115, 0.115, 0.130)), (0.45, (0.215, 0.217, 0.240)), (0.70, (0.330, 0.333, 0.360)), (0.92, (0.56, 0.56, 0.57))])
    c = mix(c, (0.300, 0.190, 0.130), 0.38 * step(0.26, 0.62, fbm(6, 6, 2243, 5, 0.6)))
    return times(c, 1 + 0.05 * fine + 0.05 * scratch), h, 0.0055


def argent_vieux():
    """Argent noirci : poli sur les bosses, presque noir dans les creux."""
    warp = (0.03 * noise(8, 8, 2045), 0.03 * noise(8, 8, 2047))
    _, d, who, (ox, oy) = worley(10, 10, 2049, warp=warp)
    lean = ndimage.gaussian_filter(ox * np.cos(who * 6.3) + oy * np.sin(who * 6.3), 9, mode='wrap')
    big, fine = fbm(4, 4, 2053, 5, 0.55), fbm(7, 160, 2055, 3)
    h = 0.5 + 0.40 * lean + 0.30 * big + 0.03 * fine
    c = _rampe(h, [(0.16, (0.190, 0.185, 0.195)), (0.42, (0.460, 0.455, 0.465)), (0.66, (0.740, 0.735, 0.730)), (0.90, (0.96, 0.95, 0.92))])
    return times(c, 1 + 0.04 * fine), h, 0.0020


def plume():
    """Une demi-plume d'acier : x le long de la tige (du pied à la pointe), y de la tige (en haut) au bord (en bas). Barbes gravées en biais, bord poli."""
    y, x = _grille()
    bend = 0.030 * np.sin(np.pi * y) + 0.004 * noise(9, 5, 2051)
    line = (x * 13 - (y + bend) * 5.2) % 1                                                  # 13 rangs de barbes : l'image se répète en longueur
    fine = (x * 104 - (y + bend) * 41.6) % 1
    groove = np.exp(-(np.minimum(line, 1 - line) / 0.045) ** 2)
    hair = 0.5 + 0.5 * np.cos(2 * np.pi * fine)
    h = 0.55 + 0.25 * np.sin(np.pi * line) + 0.20 * hair - 0.65 * groove
    shine = step(0.30, 1.0, y) * 0.62 + 0.38 * step(0.35, 1.0, h)
    c = _rampe(shine, [(0.0, (0.200, 0.203, 0.225)), (0.40, (0.420, 0.425, 0.450)), (0.75, (0.72, 0.725, 0.74)), (1.0, (0.96, 0.95, 0.92))])
    c = times(c, (1 - 0.72 * groove) * (0.90 + 0.13 * hair))
    quill = np.exp(-(y / 0.030) ** 2)
    c = mix(c, (0.74, 0.72, 0.68), 0.8 * quill)
    edge = step(0.945, 0.985, y)
    return mix(c, (0.98, 0.96, 0.92), 0.85 * edge), np.maximum(h, 1.2 * quill) + 0.3 * edge, 0.010


def velours():
    """Velours cramoisi : le poil couché ici, relevé là ; jamais délavé."""
    nap, big, fine = fbm(5, 7, 2061, 4, 0.55), fbm(3, 3, 2063, 3), noise(230, 230, 2065)
    t = np.clip(0.46 + 0.42 * nap + 0.16 * big, 0, 1)
    c = _rampe(t, [(0.0, (0.115, 0.010, 0.016)), (0.40, (0.300, 0.026, 0.034)), (0.72, (0.520, 0.060, 0.062)), (1.0, (0.760, 0.170, 0.150))])
    return times(c, 1 + 0.10 * fine), 0.5 * nap + 0.10 * fine, 0.0020


def _gemme(stops, seed, eclats=1.0):
    """Une pierre taillée en cabochon : le feu au fond, des voiles, quelques inclusions."""
    warp = (0.10 * fbm(3, 3, seed, 3), 0.10 * fbm(3, 3, seed + 2, 3))
    swirl = fbm(3, 3, seed + 4, 5, 0.55, warp=warp)
    edge, _, who, _ = worley(5, 5, seed + 6, warp=warp)
    vein = (1 - step(0.0, 0.07, edge)) * step(-0.1, 0.4, noise(3, 3, seed + 8))
    t = np.clip(0.46 + 0.62 * swirl + 0.16 * (who - 0.5) + 0.42 * eclats * vein, 0, 1)
    return _rampe(t, stops), 0.4 * swirl + 0.2 * vein, 0.0010


def rubis():
    return _gemme([(0.0, (0.20, 0.000, 0.022)), (0.45, (0.58, 0.010, 0.050)), (0.78, (0.92, 0.070, 0.090)), (1.0, (1.0, 0.42, 0.36))], 2071)


def braise():
    return _gemme([(0.0, (0.26, 0.020, 0.005)), (0.35, (0.70, 0.090, 0.012)), (0.65, (1.0, 0.300, 0.040)), (0.86, (1.0, 0.600, 0.160)), (1.0, (1.0, 0.90, 0.56))], 2091, 1.4)


def saphir():
    return _gemme([(0.0, (0.012, 0.030, 0.150)), (0.45, (0.030, 0.130, 0.460)), (0.78, (0.100, 0.330, 0.800)), (1.0, (0.56, 0.80, 1.0))], 2111)


def eau_marine():
    return _gemme([(0.0, (0.010, 0.130, 0.130)), (0.45, (0.060, 0.400, 0.370)), (0.78, (0.240, 0.720, 0.640)), (1.0, (0.76, 1.0, 0.93))], 2131)


def nacre():
    """Nacre : crème, avec des reflets roses et verts qui glissent en bandes."""
    warp = (0.12 * fbm(3, 3, 2151, 3), 0.12 * fbm(3, 3, 2153, 3))
    a, b = fbm(3, 4, 2155, 3, 0.5, warp=warp), fbm(4, 3, 2157, 3, 0.5, warp=warp)
    y, x = _grille()
    lines = 0.5 + 0.5 * np.sin(2 * np.pi * (9 * (y + 0.09 * a) + 0.6 * b))
    c = mix((0.90, 0.845, 0.780), (1.0, 0.975, 0.930), lines)
    c = mix(c, (0.98, 0.70, 0.72), 0.55 * step(0.05, 0.50, a))
    c = mix(c, (0.62, 0.90, 0.84), 0.55 * step(0.05, 0.50, b))
    c = mix(c, (0.74, 0.76, 0.98), 0.38 * step(0.10, 0.50, -a))
    return c, 0.3 * lines + 0.3 * a, 0.0008


def perle_vive():
    """Une perle qui luit du dedans : la nacre, tirée vers le vert de la mer."""
    c, h, k = nacre()
    y, x = _grille()
    voile = np.clip(0.5 + 0.9 * fbm(2, 2, 2871, 4, 0.5, warp=(0.2 * fbm(2, 2, 2873, 3), 0.2 * fbm(2, 2, 2875, 3))), 0, 1)
    return times(mix(times(c, 0.92), (0.46, 0.86, 0.78), 0.55 * voile), 0.66), h, k


def corail():
    """Corail rouge : une peau grenue, des pores pâles, de fines stries le long de la branche."""
    y, x = _grille()
    big, fine = fbm(4, 4, 2171, 4), noise(120, 120, 2173)
    _, d, who, _ = worley(17, 17, 2175, 0.8, warp=(0.01 * noise(9, 9, 2177), 0.01 * noise(9, 9, 2179)))
    pore = 1 - step(0.10, 0.22, d)
    ridge = 0.5 + 0.5 * np.cos(2 * np.pi * (24 * y + 1.2 * fbm(3, 5, 2181, 3)))
    c = _rampe(np.clip(0.45 + 0.5 * big + 0.18 * ridge + 0.08 * fine, 0, 1), [(0.0, (0.36, 0.030, 0.028)), (0.45, (0.66, 0.085, 0.060)), (0.80, (0.88, 0.210, 0.140)), (1.0, (0.98, 0.42, 0.30))])
    c = mix(c, (0.98, 0.78, 0.66), 0.75 * pore * (who > 0.25))
    return c, 0.35 * ridge + 0.3 * big - 0.6 * pore, 0.0016


def ivoire():
    """Ivoire de baleine poli : des lignes de croissance très douces, le miel des vieux objets."""
    y, x = _grille()
    big, fine = fbm(3, 5, 2191, 4), fbm(5, 90, 2193, 3)
    ring = 0.5 + 0.5 * np.sin(2 * np.pi * (11 * y + 1.6 * fbm(2, 3, 2195, 3)))
    crack = splits(16, (0.10, 0.45), (0.0008, 0.0022), 2197)
    c = _rampe(np.clip(0.52 + 0.45 * big + 0.12 * ring + 0.08 * fine, 0, 1), [(0.0, (0.60, 0.445, 0.270)), (0.40, (0.83, 0.725, 0.555)), (0.75, (0.95, 0.885, 0.765)), (1.0, (1.0, 0.975, 0.905))])
    return times(c, 1 - 0.60 * crack), 0.3 * big + 0.2 * ring - 0.5 * crack, 0.0014


def damasse():
    """Acier damassé : des veines de deux fers corroyés ensemble."""
    warp = (0.16 * fbm(3, 3, 2211, 4), 0.16 * fbm(3, 3, 2213, 4))
    y, x = np.meshgrid((np.arange(N) + 0.5) / N, (np.arange(N) + 0.5) / N, indexing='ij')
    w = 0.5 + 0.5 * np.sin(2 * np.pi * (14 * (y + warp[1]) + 0.8 * noise(4, 4, 2215)))
    c = mix((0.20, 0.20, 0.215), (0.70, 0.70, 0.70), step(0.25, 0.80, w))
    return times(c, 1 + 0.07 * noise(8, 160, 2217)), 0.4 * w, 0.0012


# --- La pierre du ciel --------------------------------------------------------------------------------------------

def obsidienne():
    """Verre de volcan : noir et brun, des cassures en coquille aux ondes concentriques, des bulles crevées, un peu de cendre dans les creux."""
    warp = (0.05 * fbm(4, 4, 2231, 4), 0.05 * fbm(4, 4, 2233, 4))
    edge, d, who, (ox, oy) = worley(6, 6, 2235, warp=warp)
    lean = ox * np.cos(who * 25) + oy * np.sin(who * 25)
    rings = np.sin(2 * np.pi * (d * 9 + who * 5)) * step(0.0, 0.25, edge)
    big, fine = fbm(4, 4, 2237, 6, 0.55), noise(170, 170, 2239)
    flake = worley(22, 22, 2241, warp=warp)[0]
    bubble = step(0.44, 0.62, noise(70, 70, 2243)) * step(0.02, 0.35, fbm(5, 5, 2245, 3))
    h = 0.5 + 0.50 * lean + 0.022 * rings + 0.20 * big + 0.10 * step(0.0, 0.3, flake) - 0.35 * bubble
    c = _rampe(np.clip(h, 0, 1), [(0.05, (0.040, 0.034, 0.034)), (0.42, (0.105, 0.092, 0.088)), (0.70, (0.205, 0.182, 0.172)), (0.95, (0.42, 0.385, 0.36))])
    ash = step(0.10, 0.55, fbm(4, 4, 2247, 5)) * step(0.55, 0.30, h)
    c = mix(c, (0.34, 0.30, 0.275), 0.45 * ash)
    c = mix(c, (0.26, 0.075, 0.035), 0.40 * step(0.18, 0.55, fbm(3, 3, 2249, 4)))                    # obsidienne acajou
    return times(c, 1 + 0.10 * fine), h, 0.075


def lave():
    """Roche fondue : une peau noire qui se déchire sur l'orange et le jaune."""
    warp = (0.09 * fbm(3, 3, 2261, 5, 0.6), 0.09 * fbm(3, 3, 2263, 5, 0.6))
    edge, d, who, _ = worley(6, 6, 2265, warp=warp)
    edge2, _, who2, _ = worley(17, 17, 2267, warp=warp)
    big = fbm(3, 3, 2269, 5, 0.6)
    heat = np.clip(1.05 - 2.4 * edge + 0.55 * big + 0.30 * (1 - step(0.0, 0.16, edge2)) - 0.25 * (who > 0.55), 0, 1)
    c = _rampe(heat, [(0.0, (0.050, 0.018, 0.012)), (0.22, (0.200, 0.030, 0.012)), (0.42, (0.680, 0.090, 0.015)), (0.64, (1.0, 0.300, 0.030)), (0.84, (1.0, 0.600, 0.120)), (1.0, (1.0, 0.890, 0.480))])
    return times(c, 1 + 0.10 * noise(80, 80, 2271)), 0.8 * step(0.0, 0.35, edge) + 0.2 * big, 0.06


def fer_ciel():
    """Fer du ciel : un métal doré, brun dans les creux, où se croisent de longues aiguilles sur trois sens, comme l'acide les révèle."""
    y, x = _grille()
    x = x + 0.005 * noise(5, 5, 2281)
    y = y + 0.005 * noise(5, 5, 2283)
    out = np.zeros((N, N))
    for k, (a, b) in enumerate(((11, 5), (-4, 12), (14, -11))):                                # des pentes entières : l'image se referme
        s, t = (a * x + b * y) * 4 + 0.35 * noise(3, 3, 2285 + k), (-b * x + a * y) * 0.55
        band = np.floor(s).astype(int)
        r = np.random.default_rng(2291 + k).random(4096)
        f = s - band
        u = (t + 7 * r[band % 4093]) % 1
        long = 0.35 + 0.6 * r[(band * 3 + 11) % 4093]
        point = np.clip(1 - np.abs(u - 0.5) / (long / 2), 0, 1) ** 0.4                              # l'aiguille s'effile aux deux bouts
        thin = np.clip(1 - np.abs(f - 0.5) / (0.46 * point + 1e-3), 0, 1)
        out = np.maximum(out, step(0.0, 0.45, thin) * (0.35 + 0.65 * r[(band * 5 + 3) % 4093]) * (point > 0))
    big, fine = fbm(3, 3, 2301, 5, 0.55), noise(200, 200, 2303)
    t = np.clip(0.42 + 0.11 * out + 0.52 * big + 0.02 * fine, 0, 1)
    c = _rampe(t, [(0.0, (0.150, 0.080, 0.045)), (0.35, (0.420, 0.255, 0.115)), (0.65, (0.780, 0.535, 0.245)), (0.88, (0.980, 0.780, 0.440)), (1.0, (1.0, 0.930, 0.700))])
    crust = step(0.10, 0.48, fbm(4, 4, 2305, 5, 0.6))
    c = mix(c, (0.120, 0.080, 0.062), 0.70 * crust)
    return times(c, 1 + 0.06 * fine), 0.10 * out * (1 - crust) + 0.5 * big + 0.25 * crust, 0.040


def _cristal(stops, seed):
    """Grand cristal : des plans qui se croisent au fond, des voiles, des fêlures claires."""
    warp = (0.03 * noise(4, 4, seed), 0.03 * noise(4, 4, seed + 2))
    edge, d, who, (ox, oy) = worley(5, 5, seed + 4, warp=warp)
    edge2, _, who2, _ = worley(11, 11, seed + 6, warp=warp)
    deep = fbm(3, 3, seed + 8, 5, 0.55)
    vein = np.maximum(1 - step(0.0, 0.035, edge), 0.45 * (1 - step(0.0, 0.03, edge2)))
    lean = ox * np.cos(who * 25) + oy * np.sin(who * 25)
    t = np.clip(0.42 + 0.45 * deep + 0.30 * lean + 0.16 * (who2 - 0.5) + 0.42 * vein, 0, 1)
    return _rampe(t, stops), 0.5 * lean + 0.3 * deep - 0.2 * vein, 0.05


def ambre():
    return _cristal([(0.0, (0.260, 0.070, 0.010)), (0.35, (0.680, 0.255, 0.025)), (0.65, (0.980, 0.520, 0.080)), (0.86, (1.0, 0.760, 0.260)), (1.0, (1.0, 0.950, 0.700))], 2321)


def verre_mer():
    return _cristal([(0.0, (0.015, 0.130, 0.120)), (0.35, (0.060, 0.370, 0.330)), (0.65, (0.190, 0.680, 0.590)), (0.86, (0.480, 0.900, 0.800)), (1.0, (0.88, 1.0, 0.95))], 2341)


def ammonite():
    """Coquille changée en pierre : x le long de la spire, y en travers. Lignes de croissance serrées, bandes d'ocre et de nacre éteinte, piqûres, croûte de sable."""
    y, x = _grille()
    bend = 0.020 * np.sin(2 * np.pi * y) + 0.012 * fbm(4, 4, 2361, 3)
    grow = 0.5 + 0.5 * np.sin(2 * np.pi * (46 * (x + bend)))
    coarse = 0.5 + 0.5 * np.sin(2 * np.pi * (9 * (x + bend) + 0.4 * fbm(3, 3, 2363, 3)))
    big, fine = fbm(3, 3, 2365, 5, 0.55), noise(170, 170, 2367)
    pit = step(0.40, 0.64, noise(60, 60, 2369)) * step(0.0, 0.35, fbm(5, 5, 2371, 3))
    edge = worley(8, 5, 2373, warp=(0.05 * fbm(5, 5, 2375, 3), 0.05 * fbm(5, 5, 2377, 3)))[0]
    crack = (1 - step(0.0, 0.030, edge)) * step(0.0, 0.35, noise(3, 3, 2379))
    h = 0.5 + 0.14 * grow + 0.16 * coarse + 0.24 * big - 0.40 * pit - 0.45 * crack
    c = _rampe(np.clip(h, 0, 1), [(0.05, (0.300, 0.235, 0.180)), (0.40, (0.580, 0.490, 0.390)), (0.68, (0.800, 0.725, 0.610)), (0.95, (0.960, 0.910, 0.810))])
    c = mix(c, (0.640, 0.405, 0.235), 0.42 * step(0.05, 0.50, fbm(4, 3, 2381, 4)))
    c = mix(c, (0.560, 0.690, 0.650), 0.30 * step(0.16, 0.50, fbm(3, 4, 2383, 4)))
    return times(c, 1 + 0.08 * fine), h, 0.060


def sable_cuit():
    """Sable fondu par le choc : des coulées de verre vert pâle prises dans une croûte de grains."""
    big, fine = fbm(4, 4, 2401, 5, 0.6), noise(210, 210, 2403)
    _, d, who, _ = worley(26, 26, 2405)
    run = step(0.08, 0.20, fbm(5, 5, 2407, 4, 0.55))
    grain_ = mix((0.42, 0.355, 0.255), (0.80, 0.725, 0.565), np.clip(0.5 + 0.6 * big + 0.30 * fine + 0.06 * (who - 0.5), 0, 1))
    lip = np.exp(-((fbm(5, 5, 2407, 4, 0.55) - 0.06) / 0.05) ** 2)
    glass = mix((0.070, 0.225, 0.195), (0.520, 0.780, 0.660), np.clip(0.42 + 0.9 * fbm(6, 6, 2409, 4), 0, 1))
    return mix(mix(grain_, (0.225, 0.190, 0.130), 0.55 * lip), glass, 0.90 * run), 0.4 * big * (1 - run) + 0.25 * run + 0.10 * fine * (1 - run), 0.030


def terre_cuite_ciel():
    """Terre retournée et brûlée : mottes noires, cendre, quelques pierres éclatées."""
    big, fine = fbm(4, 4, 2421, 5, 0.6), fbm(28, 28, 2423, 3)
    edge, _, who, _ = worley(12, 12, 2425, warp=(0.03 * fbm(6, 6, 2427, 3), 0.03 * fbm(6, 6, 2429, 3)))
    edge2, _, who2, _ = worley(29, 29, 2433, warp=(0.03 * fbm(6, 6, 2435, 3), 0.03 * fbm(6, 6, 2437, 3)))
    clod = np.clip(0.30 + 0.45 * step(0.0, 0.22, edge) * (0.4 + 0.6 * who) + 0.45 * step(0.0, 0.30, edge2) * who2, 0, 1)
    c = mix((0.060, 0.048, 0.042), (0.265, 0.215, 0.180), np.clip(0.35 + 0.55 * big + 0.35 * fine + 0.35 * (who - 0.5), 0, 1) * clod)
    c = mix(c, (0.44, 0.40, 0.375), 0.45 * step(0.10, 0.55, fbm(5, 5, 2431, 5)))
    return c, 0.55 * clod + 0.35 * big + 0.25 * fine, 0.055


def marbre():
    """Marbre blanc cassé à veines grises et dorées."""
    warp = (0.16 * fbm(3, 3, 2441, 5, 0.6), 0.16 * fbm(3, 3, 2443, 5, 0.6))
    a = 1 - step(0.0, 0.060, np.abs(fbm(3, 3, 2445, 4, 0.55, warp=warp)))
    b = 1 - step(0.0, 0.030, np.abs(fbm(5, 5, 2447, 4, 0.55, warp=warp)))
    c = mix((0.80, 0.770, 0.715), (0.95, 0.925, 0.875), step(-0.4, 0.5, fbm(4, 4, 2449, 5)))
    c = mix(c, (0.46, 0.440, 0.425), 0.62 * a)
    return mix(c, (0.72, 0.520, 0.260), 0.50 * b * step(0.0, 0.4, noise(3, 3, 2451))), 0.1 * a, 0.002


def marbre_noir():
    """Marbre noir à veines d'or pâle."""
    warp = (0.18 * fbm(3, 3, 2461, 5, 0.6), 0.18 * fbm(3, 3, 2463, 5, 0.6))
    a = 1 - step(0.0, 0.026, np.abs(fbm(3, 3, 2465, 4, 0.55, warp=warp)))
    b = 1 - step(0.0, 0.020, np.abs(fbm(6, 6, 2467, 4, 0.55, warp=warp)))
    c = mix((0.055, 0.052, 0.060), (0.170, 0.160, 0.165), step(-0.4, 0.5, fbm(4, 4, 2469, 5)))
    c = mix(c, (0.80, 0.665, 0.430), 0.80 * a * step(-0.3, 0.3, noise(4, 4, 2471)))
    return mix(c, (0.45, 0.42, 0.40), 0.45 * b * step(0.0, 0.4, noise(3, 3, 2473))), 0.1 * a, 0.002


# --- Frises de métal et de lumière ------------------------------------------------------------------------------------

_ROWS = {}


def _rangs(k):
    if k not in _ROWS:
        _ROWS[k] = np.concatenate((V._frises1, V._frises2, V._frises3)[k - 1](), 0)
    return _ROWS[k]


def _orfevre(k):
    """Les huit bandes d'une famille, fondues et ciselées : reliefs polis, creux noircis."""
    m = _rangs(k)
    inside = ndimage.distance_transform_edt(m > 0.5)
    h = np.sqrt(np.clip(1 - (1 - np.minimum(inside / 7.0, 1)) ** 2, 0, 1))
    h = ndimage.gaussian_filter(h, 0.8, mode='wrap')
    lap = np.clip(h - ndimage.gaussian_filter(h, 2.4, mode='wrap'), 0, 1)
    ao = np.clip(ndimage.gaussian_filter(h, 7.0, mode='wrap') - h, 0, 1)
    big, fine = fbm(5, 5, 2501 + k, 4), noise(150, 150, 2511 + k)
    t = np.clip(0.10 + 0.66 * h + 0.9 * lap - 0.6 * ao + 0.12 * big + 0.03 * fine, 0, 1)
    stops = {1: [(0.0, (0.045, 0.045, 0.055)), (0.28, (0.150, 0.150, 0.170)), (0.62, (0.52, 0.525, 0.545)), (1.0, (0.98, 0.97, 0.94))],
             2: [(0.0, (0.170, 0.055, 0.020)), (0.28, (0.440, 0.205, 0.045)), (0.62, (0.950, 0.650, 0.200)), (1.0, (1.0, 0.930, 0.620))],
             3: [(0.0, (0.105, 0.130, 0.140)), (0.28, (0.480, 0.420, 0.335)), (0.62, (0.900, 0.830, 0.700)), (1.0, (1.0, 0.985, 0.930))]}[k]
    return _rampe(t, stops), h, 0.0052


def gravure3():
    """Les bandes de la mer gravées à la pointe sur l'ivoire : le fond clair, l'encre sépia dans les traits."""
    m = _rangs(3)
    c, _, _ = ivoire()
    ink = ndimage.gaussian_filter(m, 0.9, mode='wrap')
    halo = np.clip(ndimage.gaussian_filter(m, 5.0, mode='wrap') - ink, 0, 1)
    c = times(c, 1 - 0.22 * halo)
    c = mix(c, (0.155, 0.110, 0.085), 0.86 * ink * (0.86 + 0.14 * noise(60, 60, 2571)))
    return c, -0.6 * ink, 0.0030


def _trait(k):
    """Les huit bandes d'une famille en traits de lumière : le cœur blanc, le halo de la couleur de la famille ; sans fond."""
    m = _rangs(k)
    core = ndimage.gaussian_filter(m, 1.1, mode='wrap')
    glow = np.clip(ndimage.gaussian_filter(m, 4.5, mode='wrap') * 1.15, 0, 1)
    c = _rampe(np.clip(core, 0, 1), {1: [(0.0, (0.15, 0.42, 1.0)), (0.6, (0.56, 0.80, 1.0)), (1.0, (0.96, 0.99, 1.0))], 2: [(0.0, (1.0, 0.42, 0.06)), (0.6, (1.0, 0.72, 0.28)), (1.0, (1.0, 0.95, 0.78))],
                                          3: [(0.0, (0.04, 0.78, 0.62)), (0.6, (0.38, 0.95, 0.82)), (1.0, (0.92, 1.0, 0.97))]}[k])
    a = np.clip(0.92 * core + 0.46 * glow, 0, 1)
    fade = np.minimum((np.arange(N // 8) + 0.5) / 7.0, (N // 8 - np.arange(N // 8) - 0.5) / 7.0).clip(0, 1)      # chaque rang s'éteint avant son voisin
    return np.concatenate([c, (a * np.tile(fade, 8)[:, None])[..., None]], -1), None, 0


# --- La lumière du rituel ---------------------------------------------------------------------------------------------

COEURS = {1: ((0.05, 0.20, 0.80), (0.24, 0.56, 1.0), (0.78, 0.92, 1.0)), 2: ((0.85, 0.24, 0.02), (1.0, 0.62, 0.14), (1.0, 0.95, 0.74)), 3: ((0.00, 0.42, 0.36), (0.18, 0.88, 0.72), (0.86, 1.0, 0.96))}


def _chaud(t, k):
    low, mid, hot = COEURS[k]
    return _rampe(t, [(0.0, low), (0.45, mid), (0.85, hot), (1.0, (1.0, 1.0, 1.0))])


def _ame(k):
    """L'intérieur d'une âme : des voiles de lumière enroulés les uns dans les autres."""
    warp = (0.22 * fbm(2, 3, 2521 + k, 4, 0.55), 0.22 * fbm(2, 3, 2531 + k, 4, 0.55))
    a = np.abs(fbm(3, 3, 2541 + k, 4, 0.5, warp=warp))
    t = np.clip(0.95 - 2.5 * a + 0.35 * fbm(4, 4, 2551 + k, 4, warp=warp), 0.05, 1)
    return _chaud(t, k), None, 0


def _vif(k):
    """Un trait qui luit, presque uni : signes, filets, bords."""
    low, mid, hot = COEURS[k]
    return _rampe(np.clip(0.62 + 0.30 * fbm(4, 4, 2811 + k, 4), 0, 1), [(0.0, mid), (0.55, mix(np.asarray(mid), np.asarray(hot), 0.62)), (1.0, hot)]), None, 0


def _feu(k):
    """Le feu d'une âme, à la hauteur de la flamme : blanc au pied, la couleur dans les pointes, des veines qui montent."""
    y, x = _grille()
    up = 1 - y
    warp = (0.0, 0.10 * fbm(3, 3, 2821 + k, 4))
    veins = fbm(9, 2, 2831 + k, 5, 0.6, warp=warp)
    t = np.clip(1.02 - 0.98 * up + 0.50 * veins * (0.35 + up), 0, 1)
    low, mid, hot = COEURS[k]
    return _rampe(t, [(0.0, low), (0.34, mid), (0.66, mix(np.asarray(mid), np.asarray(hot), 0.75)), (0.86, hot), (1.0, (1.0, 1.0, 1.0))]), 0.4 * veins, 0.01


def _flamme(k):
    """Quatre langues de feu d'âme, l'une à côté de l'autre, le pied en bas de l'image ; sans fond."""
    n = N // 2
    y, x = _grille(N, n)
    out, alpha = np.zeros((N, 4 * n, 3)), np.zeros((N, 4 * n))
    up = 1 - y
    for q in range(4):
        rng = np.random.default_rng(2561 + 7 * k + q)
        p = rng.uniform(0, 6.3, 6)
        sway = 0.10 * up ** 1.4 * np.sin(5.2 * up + p[0]) + 0.045 * up * np.sin(11 * up + p[1])
        wide = 0.30 * np.sin(np.pi * np.clip(up / 0.97, 0, 1) ** 0.56) ** 0.92 * (1 + 0.13 * np.sin(8 * up + p[2]))              # une goutte : ventrue en bas, effilée en haut
        d = np.abs(x - 0.5 - sway) / np.maximum(wide, 1e-4)
        body = np.clip(1 - d, 0, 1)
        tongues = np.zeros_like(body)
        for s in range(3):                                                                    # des flammèches qui se détachent
            side = (-1) ** s * rng.uniform(0.7, 1.1)
            u = np.clip((up - rng.uniform(0.18, 0.40)) / rng.uniform(0.30, 0.42), 0, 1)
            path = 0.5 + sway + side * (0.145 * np.sin(np.pi * np.clip(u * 0.75 + 0.1, 0, 1)) + 0.03 * np.sin(9 * up + p[3 + s]))
            w = 0.055 * np.sin(np.pi * u) ** 0.8
            tongues = np.maximum(tongues, np.clip(1 - np.abs(x - path) / np.maximum(w, 1e-4), 0, 1) * (u > 0) * (u < 1))
        flick = 0.16 * noise(3, 5, 2601 + 9 * k + q, N)[:, ::2]
        t = np.clip(1.02 * body ** 1.15 + 0.34 * tongues + flick * (body > 0) - 0.26 * up, 0, 1)
        a = np.clip(1.7 * np.maximum(body, 0.80 * tongues), 0, 1) ** 1.25 * np.clip(up / 0.030, 0, 1) * (1 - 0.25 * up)
        halo = np.exp(-(np.abs(x - 0.5 - sway) / 0.22) ** 2) * np.sin(np.pi * np.clip(up * 1.02, 0, 1)) ** 0.8 * 0.22 * np.clip((0.5 - np.abs(x - 0.5)) / 0.08, 0, 1)
        out[:, q * n:(q + 1) * n] = _chaud(np.where(a > 0.02, t, 0.35), k)
        alpha[:, q * n:(q + 1) * n] = np.maximum(a, halo)
    return np.concatenate([out, alpha[..., None]], -1)[:, ::2], None, 0


def _rayon(k):
    """La colonne : des filets de lumière debout qui se répètent autour, éteints en bas et tout en haut."""
    y, x = _grille()
    up = 1 - y
    long = 0.5 + 0.5 * fbm(14, 2, 2621 + k, 4, 0.6)
    thin = np.clip(noise(46, 1, 2631 + k) * 1.2, 0, 1) ** 2
    a = (0.16 + 0.62 * step(0.42, 0.86, long) + 0.60 * thin) * (0.86 + 0.14 * noise(6, 9, 2641 + k))
    fade = step(0.0, 0.010, up) * (1 - step(0.10, 1.0, up)) ** 1.35
    return np.concatenate([_chaud(np.clip(0.42 + 0.62 * a, 0, 1), k), (np.clip(a, 0, 1) * fade)[..., None]], -1), None, 0


def _onde(k):
    """Un anneau qui s'élargit : x autour, y du dehors (en haut) vers le dedans. Un front net, une traîne en filets."""
    y, x = _grille()
    front = 0.10 + 0.022 * fbm(9, 2, 2651 + k, 3)
    d = y - front
    a = np.where(d < 0, np.exp(-(d / 0.018) ** 2), np.exp(-d / 0.20) * (0.62 + 0.38 * noise(30, 2, 2661 + k)) * (1 - step(0.62, 0.98, y)))
    a = np.clip(a + 0.85 * np.exp(-(d / 0.016) ** 2), 0, 1)
    return np.concatenate([_chaud(np.clip(a * 1.05, 0, 1), k), a[..., None]], -1), None, 0


def _etincelle(k):
    """Un grain de lumière, rond."""
    y, x = _grille(256, 256)
    r = np.hypot(x - 0.5, y - 0.5) * 2
    a = np.clip(np.exp(-(r / 0.16) ** 2) + 0.42 * np.exp(-(r / 0.42) ** 2) - 0.004, 0, 1) * (1 - step(0.80, 1.0, r))
    return np.concatenate([_chaud(np.clip(np.exp(-(r / 0.30) ** 2) + 0.30, 0, 1), k), a[..., None]], -1), None, 0


def _halo(k):
    """La lueur que le sol reçoit : un disque doux."""
    y, x = _grille(512, 512)
    r = np.hypot(x - 0.5, y - 0.5) * 2
    a = np.clip(1 - r, 0, 1) ** 1.7 * 0.85
    return np.concatenate([_chaud(np.clip(0.30 + 0.45 * (1 - r), 0, 1), k), a[..., None]], -1), None, 0


# --- La chute : le feu autour de la roche, le sol brûlé ------------------------------------------------------------------

def _manteau(k):
    """Le feu de la chute, enroulé autour de la roche : x autour, y du front (en haut) vers la queue (en bas) ; des langues qui s'effilent."""
    y, x = _grille()
    warp = (0.05 * fbm(4, 3, 2701 + k, 4), 0.05 * fbm(4, 3, 2711 + k, 4))
    tongue = 0.5 + 0.5 * noise(9, 1, 2721 + k, warp=warp)
    thin = 0.5 + 0.5 * fbm(24, 3, 2731 + k, 4, 0.6, warp=warp)
    reach = 0.34 + 0.64 * step(0.25, 0.85, 0.7 * tongue + 0.3 * thin)
    t = np.clip(1.15 - y / reach, 0, 1.15)
    a = np.clip(t * 1.5, 0, 1) * (0.45 + 0.75 * thin) * step(0.0, 0.10, y)
    low, mid, hot = {1: ((0.42, 0.03, 0.00), (1.0, 0.30, 0.03), (1.0, 0.82, 0.38)), 2: ((0.55, 0.17, 0.01), (1.0, 0.60, 0.12), (1.0, 0.94, 0.66)), 3: ((0.00, 0.30, 0.27), (0.12, 0.80, 0.66), (0.82, 1.0, 0.93))}[k]
    c = _rampe(np.clip(t * 0.80 + 0.35 * thin * t, 0, 1), [(0.0, low), (0.40, mid), (0.85, hot), (1.0, (1.0, 1.0, 0.96))])
    return np.concatenate([c, np.clip(a, 0, 1)[..., None]], -1), None, 0


def _brulure(k):
    """Le sol brûlé, en rayons : x autour (se répète), y du centre (en haut) vers le bord (en bas) où il s'effiloche."""
    y, x = _grille()
    streak = 0.5 + 0.5 * fbm(16, 2, 2741 + k, 5, 0.62)
    fine = 0.5 + 0.5 * fbm(52, 7, 2751 + k, 3, 0.6)
    reach = 0.42 + 0.60 * step(0.20, 0.80, 0.70 * streak + 0.30 * fine)
    a = np.clip((reach - y) / 0.30, 0, 1) ** 0.85 * (0.62 + 0.42 * fine)
    a = np.clip(a * 1.05, 0, 0.96)
    core = {1: ((0.040, 0.033, 0.030), (0.115, 0.080, 0.060)), 2: ((0.090, 0.055, 0.028), (0.330, 0.215, 0.100)), 3: ((0.120, 0.120, 0.100), (0.420, 0.410, 0.335))}[k]
    c = mix(core[0], core[1], np.clip(0.75 * fine + 0.45 * y, 0, 1))
    dust = step(0.60, 0.74, noise(90, 40, 2761 + k))                                             # cendre, poussière d'or ou de verre
    c = mix(c, {1: (0.40, 0.36, 0.33), 2: (0.90, 0.66, 0.30), 3: (0.62, 0.86, 0.76)}[k], (0.55, 0.60, 0.55)[k - 1] * dust)
    return np.concatenate([c, a[..., None]], -1), None, 0


def _joint(k):
    """La paroi d'un joint : la pierre froide en haut de l'image, puis rougie, puis blanche de chaleur en bas ; x le long du joint (se répète)."""
    y, x = _grille()
    warp = (0.05 * fbm(5, 3, 2881 + k, 4), 0.05 * fbm(5, 3, 2885 + k, 4))
    veins, fine = fbm(9, 3, 2891 + k, 5, 0.6, warp=warp), noise(90, 40, 2895 + k)
    t = np.clip((y - 0.30) / 0.66 + 0.34 * veins * step(0.05, 0.45, y), 0, 1)
    roche = {1: (0.050, 0.043, 0.043), 2: (0.115, 0.068, 0.034), 3: (0.090, 0.120, 0.106)}[k]
    low, mid, hot = {1: ((0.46, 0.030, 0.008), (1.0, 0.250, 0.030), (1.0, 0.780, 0.360)), 2: ((0.42, 0.130, 0.010), (1.0, 0.520, 0.080), (1.0, 0.900, 0.560)), 3: ((0.010, 0.250, 0.220), (0.080, 0.700, 0.580), (0.720, 1.0, 0.920))}[k]
    c = _rampe(t, [(0.0, roche), (0.16, mix(np.asarray(roche), np.asarray(low), 0.55)), (0.40, low), (0.68, mid), (0.95, hot), (1.0, hot)])
    return times(c, 1 + 0.08 * fine), 0.5 * veins, 0.03


def _suie(k):
    """Une tache ronde et douce, sous ce qui est tombé."""
    y, x = _grille(512, 512)
    r = np.hypot(x - 0.5, y - 0.5) * 2 + 0.16 * fbm(5, 5, 2771 + k, 4, n=512)
    a = np.clip((1 - r) / 0.62, 0, 1) ** 1.2 * 0.82
    c = {1: (0.045, 0.036, 0.032), 2: (0.105, 0.070, 0.040), 3: (0.150, 0.150, 0.125)}[k]
    return np.concatenate([np.broadcast_to(np.asarray(c, float), (512, 512, 3)), a[..., None]], -1), None, 0


SEULES = ('perle_vive', 'or_ancien', 'fer_nuit', 'argent_vieux', 'gravure3', 'or_royal', 'acier_noir', 'plume', 'velours', 'rubis', 'braise', 'saphir', 'eau_marine', 'nacre', 'corail', 'ivoire', 'damasse', 'obsidienne', 'lave', 'fer_ciel', 'ambre', 'verre_mer',
          'ammonite', 'sable_cuit', 'terre_cuite_ciel', 'marbre', 'marbre_noir')
PAR_FAMILLE = {'orfevre': _orfevre, 'trait': _trait, 'ame': _ame, 'feu': _feu, 'vif': _vif, 'flamme': _flamme, 'rayon': _rayon, 'onde': _onde, 'etincelle': _etincelle, 'halo': _halo, 'manteau': _manteau, 'brulure': _brulure, 'suie': _suie, 'joint': _joint}
M.MAKERS.update({k: globals()[k] for k in SEULES})
M.MAKERS.update({'%s%d' % (n, k): (lambda fn=fn, k=k: fn(k)) for n, fn in PAR_FAMILLE.items() for k in FAMILLES})
NOUVELLES = SEULES + tuple('%s%d' % (n, k) for n in PAR_FAMILLE for k in FAMILLES)
SANS_OMBRE = tuple('%s%d' % (n, k) for n in ('trait', 'ame', 'feu', 'vif', 'flamme', 'rayon', 'onde', 'etincelle', 'halo', 'manteau', 'brulure', 'suie') for k in FAMILLES)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    V.make(sys.argv[1], sys.argv[2:] or NOUVELLES)
