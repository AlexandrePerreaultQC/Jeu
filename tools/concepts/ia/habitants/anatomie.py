"""Corps humains sculptés aux articulations du jeu (src/view/body_parts.gd) : buste lofté sur des
coupes, bras, jambes, mains et pieds. Le corps nu sert surtout de mannequin aux vêtements
simulés ; seules les parties visibles deviennent des pièces.

Une silhouette = un dictionnaire de réglages (BUILD) ; chaque habitant ne donne que ses écarts."""
import math

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d

import opus_lib as L

F = np.float32

# Os du jeu (repère du modèle, puis repère de l'os parent) : côté droit, +x.
SHOULDER, ELBOW, HAND = np.array([0.305, 1.375, 0.0]), np.array([0.0, -0.265, 0.0]), np.array([0.0, -0.265, -0.03])
HIP, KNEE, ANKLE = np.array([0.115, 0.82, 0.0]), np.array([0.0, -0.41, 0.0]), np.array([0.0, -0.335, 0.0])
SOLE = 0.077
WAIST, NECK = np.array([0.0, 0.93, 0.0]), np.array([0.0, 1.47, 0.01])

BUILD = {
    'sex': 'h',          # h ou f
    'fat': 0.0,          # -1 maigre, +1 ventru
    'muscle': 0.4,
    'shoulders': 14.0,   # épaules plus larges (mm)
    'cap': 0.0,          # avancée du vêtement sur l'épaule (mm)
    'deltoid': 1.0,      # grosseur du moignon d'épaule que couvre un vêtement de buste (0 : aucun)
    'hunch': 0.0,        # dos voûté (mm)
    'inset': 0.040,      # rentre le haut du bras vers le buste (m) : l'os, lui, ne bouge pas
    'limb': 1.0,         # grosseur des bras et des jambes
    'hand': 1.0,
}

# Demi-contours du buste : y (mm), [(x, f)...] du milieu devant au milieu du dos.
TORSO_H = [
    (1530, [(0, 40), (36, 24), (55, -12), (42, -52), (0, -70)]),
    (1495, [(0, 46), (42, 28), (66, -12), (52, -58), (0, -78)]),
    (1465, [(0, 56), (54, 36), (100, -12), (78, -66), (0, -90)]),
    (1435, [(0, 72), (72, 52), (165, -6), (118, -76), (0, -100)]),
    (1405, [(0, 90), (84, 76), (212, -4), (156, -86), (0, -106)]),
    (1370, [(0, 106), (92, 98), (196, 32), (222, -8), (172, -92), (0, -112)]),
    (1300, [(0, 122), (95, 122), (178, 60), (198, 0), (164, -90), (0, -114)]),
    (1230, [(0, 130), (90, 131), (168, 74), (188, 4), (158, -86), (0, -112)]),
    (1150, [(0, 126), (84, 121), (154, 70), (174, 4), (148, -78), (0, -102)]),
    (1050, [(0, 118), (80, 110), (142, 60), (159, 4), (135, -68), (0, -88)]),
    (980, [(0, 119), (80, 110), (147, 58), (165, 2), (140, -73), (0, -92)]),
    (900, [(0, 116), (80, 107), (154, 58), (177, 0), (150, -90), (0, -112)]),
    (820, [(0, 104), (82, 100), (160, 50), (186, 0), (156, -98), (62, -126), (0, -116)]),
    (740, [(0, 84), (90, 90), (166, 42), (184, 0), (152, -92), (82, -116), (0, -94)]),
    (680, [(0, 40), (90, 80), (160, 38), (176, 0), (146, -78), (82, -98), (0, -50)]),
]
TORSO_F = [
    (1530, [(0, 36), (32, 21), (48, -12), (38, -48), (0, -64)]),
    (1495, [(0, 42), (38, 25), (58, -12), (46, -54), (0, -72)]),
    (1465, [(0, 52), (50, 33), (88, -12), (70, -62), (0, -84)]),
    (1435, [(0, 66), (66, 48), (145, -6), (106, -72), (0, -94)]),
    (1405, [(0, 80), (80, 68), (188, -4), (140, -82), (0, -100)]),
    (1370, [(0, 94), (86, 92), (172, 30), (198, -6), (152, -88), (0, -104)]),
    (1300, [(0, 112), (45, 124), (92, 134), (150, 70), (176, 4), (148, -84), (0, -104)]),
    (1230, [(0, 116), (45, 138), (90, 148), (146, 76), (166, 6), (142, -78), (0, -100)]),
    (1150, [(0, 106), (76, 108), (134, 60), (150, 4), (128, -70), (0, -90)]),
    (1050, [(0, 98), (70, 92), (124, 50), (140, 2), (118, -62), (0, -78)]),
    (980, [(0, 102), (76, 94), (140, 50), (158, 0), (134, -70), (0, -86)]),
    (900, [(0, 104), (80, 98), (156, 52), (180, 0), (154, -92), (0, -112)]),
    (820, [(0, 96), (84, 94), (166, 46), (194, 0), (164, -104), (62, -130), (0, -118)]),
    (740, [(0, 78), (90, 84), (170, 40), (190, 0), (158, -96), (82, -120), (0, -96)]),
    (680, [(0, 36), (90, 76), (162, 36), (180, 0), (150, -80), (82, -100), (0, -48)]),
]


def shape(build):
    out = dict(BUILD)
    for key, value in (build or {}).items():
        if key not in BUILD:
            raise KeyError('réglage de silhouette inconnu : %s' % key)
        out[key] = value
    if out['sex'] == 'f' and 'inset' not in (build or {}):
        out['inset'] = 0.058
    return out


def _bell(y, at, wide):
    return math.exp(-((y - at) / wide) ** 2)


def deltoid(b):
    """(centre, rayons) du moignon de l'épaule droite, repère du modèle : le buste et le bras le
    partagent, si bien que la manche prolonge le vêtement."""
    k = b['limb'] * (0.92 if b['sex'] == 'f' else 1.0) * max(b['deltoid'], 1e-3)
    return np.array([SHOULDER[0] - b['inset'] - 0.010, 1.351, 0.0]), np.array([0.066, 0.064, 0.064]) * k


def torso_table(build):
    """r(y, angle) du buste ; angle 0 devant, pi derrière. Rend (y en m, angles, rayons en m)."""
    b = shape(build)
    fat, lean = max(b['fat'], 0), max(-b['fat'], 0)
    ang = np.linspace(0, math.pi, 97)
    ys, rs = [], []
    for y, pts in TORSO_F if b['sex'] == 'f' else TORSO_H:
        p = np.array(pts, float)
        x, f = p[:, 0], p[:, 1]
        front = np.clip(f / 60.0, 0, 1)
        side = np.clip(x / 120.0, 0, 1)
        belly = _bell(y, 1040, 150)
        f = f + front * fat * (112 * belly + 30 * _bell(y, 1250, 90)) - (f < 0) * fat * 24 * _bell(y, 1080, 200)
        x = x * (1 + fat * (0.30 * belly + 0.16 * _bell(y, 860, 130) + 0.10 * _bell(y, 1250, 120)))
        f = f * (1 - 0.13 * lean * _bell(y, 1130, 260))
        x = x * (1 - 0.10 * lean * _bell(y, 1130, 260))
        x = x + side * (b['shoulders'] * _bell(y, 1375, 95) + b['cap'] * _bell(y, 1392, 36))
        f = f + (0.35 * b['shoulders'] + 9 * (b['muscle'] - 0.4)) * front * _bell(y, 1290, 80)
        hump = b['hunch'] * _bell(y, 1380, 130)
        f = f - np.where(f < 0, hump, hump * 0.45)
        a = np.arctan2(x, f)
        a[0], a[-1] = 0.0, math.pi
        ys.append(y)
        rs.append(CubicSpline(a, np.hypot(x, f), bc_type=((1, 0.0), (1, 0.0)))(ang))
    order = np.argsort(ys)
    ys, rs = np.array(ys, float)[order], np.array(rs)[order]
    fine = np.arange(ys[0], ys[-1] + 1, 4.0)
    tab = gaussian_filter1d(PchipInterpolator(ys, rs, axis=0)(fine), 4, axis=0, mode='nearest')
    if b['deltoid']:
        (cx, cy, _), (rx, ry, rz) = (1000 * v for v in deltoid(b))
        aa = (np.sin(ang) / rx) ** 2 + (np.cos(ang) / rz) ** 2
        bb = cx * np.sin(ang) / rx ** 2
        cc = (cx / rx) ** 2 + ((fine[:, None] - cy) / ry) ** 2 - 1
        disc = bb ** 2 - aa * cc
        ball = np.where(disc > 0, (bb + np.sqrt(np.maximum(disc, 0))) / aa, 0.0)
        k = 26.0                                                   # raccord arrondi (mm)
        h = np.clip(0.5 + 0.5 * (ball - tab) / k, 0, 1)
        tab = np.where(ball > 0, tab + (ball - tab) * h + k * h * (1 - h), tab)
        tab = gaussian_filter1d(tab, 1.6, axis=0, mode='nearest')
    return fine / 1000.0, ang, tab / 1000.0


def loft(field, table, origin=(0.0, 0.0), k=None, both=True):
    """Remplit un volume neuf avec une table r(y, angle) ; origin : axe (x, z)."""
    ys, ang, tab = table
    ga = np.gradient(tab, ang, axis=1) / np.maximum(tab, 0.01)
    gy = np.clip(np.gradient(tab, ys, axis=0), -4, 4)
    norm = (1 / np.sqrt(1 + ga ** 2 + gy ** 2)).astype(F)
    tab = tab.astype(F)
    X, Z = field.ax[0] - F(origin[0]), field.ax[2] - F(origin[1])
    rho = np.hypot(X[:, None], Z[None, :])
    a = np.arctan2(np.abs(X)[:, None], -Z[None, :]) / math.pi * (len(ang) - 1)
    j0 = np.minimum(a.astype(int), len(ang) - 2)
    wa = (a - j0).astype(F)
    y = field.ax[1]
    iy = np.interp(np.clip(y, ys[0], ys[-1]), ys, np.arange(len(ys)))
    i0 = np.minimum(iy.astype(int), len(ys) - 2)
    wy = (iy - i0).astype(F)
    out = np.empty_like(field.d)
    for j in range(len(y)):
        row = tab[i0[j]] * (1 - wy[j]) + tab[i0[j] + 1] * wy[j]
        nr = norm[i0[j]] * (1 - wy[j]) + norm[i0[j] + 1] * wy[j]
        d = (rho - (row[j0] * (1 - wa) + row[j0 + 1] * wa)) * (nr[j0] * (1 - wa) + nr[j0 + 1] * wa)
        over = max(float(y[j] - ys[-1]), float(ys[0] - y[j]))
        out[:, j, :] = np.maximum(d, F(over)) if over > 0 else d
    field.d = out if k is None else np.minimum(field.d, out)
    return field


def torso(build, step=0.005, legs=True, arms=False, low=0.30):
    """Le buste entier et le haut des cuisses : mannequin des vêtements."""
    b = shape(build)
    f = L.Field(L.ticks(-0.42, 0.42, step), L.ticks(low, 1.56, step), L.ticks(-0.36, 0.30, step))
    loft(f, torso_table(b))
    if b['sex'] == 'f':
        f.ell((0.078, 1.262, -0.098), (0.066, 0.064, 0.060), 0.030, both=True)
    elif b['muscle'] > 0.5:
        f.ell((0.085, 1.285, -0.085), (0.085, 0.060, 0.042), 0.035, both=True)
    if legs:
        for side in (-1, 1):
            f.path([(side * 0.112, 0.80, 0.0), (side * 0.128, 0.60, -0.004), (side * 0.135, 0.41, 0.0), (side * 0.140, 0.25, 0.012)],
                   np.array([0.088, 0.080, 0.058, 0.056]) * b['limb'], 0.02, 16)
    if arms:
        for side in (-1, 1):
            f.path([(side * (SHOULDER[0] - b['inset']), 1.372, 0.0), (side * 0.292, 1.25, 0.0), (side * 0.302, 1.12, 0.0)],
                   np.array([0.066, 0.056, 0.050]) * b['limb'], 0.03, 14)
    return f


# --- Bras et jambes nus --------------------------------------------------------

def arm(build, step=0.0024, ball=1.0):
    """Bras droit nu, de l'épaule au poignet ; repère de l'épaule, comme le jeu. ball : grosseur du
    moignon de l'épaule (moins de 1 : sous une manche, qui suit l'épaule du vêtement)."""
    b = shape(build)
    k, m = b['limb'] * (0.86 if b['sex'] == 'f' else 1.0), b['muscle']
    dx = b['inset']
    f = L.Field(L.ticks(-0.16, 0.12, step), L.ticks(-0.53, 0.10, step), L.ticks(-0.12, 0.11, step))
    at, r = deltoid({**b, 'deltoid': 1.0})
    f.ell(at - SHOULDER, r * ball, 0.01)
    f.path([(-dx, -0.02, 0.0), (-dx * 0.55, -0.13, 0.004), (0, -0.265, 0.004)], np.array([0.056, 0.049, 0.041]) * k, 0.03, 16)
    f.ell((-dx * 0.6, -0.135, -0.018), np.array([0.040, 0.072, 0.034]) * k * (0.9 + 0.35 * m), 0.03)
    f.ell((-dx * 0.55, -0.125, 0.022), np.array([0.042, 0.080, 0.032]) * k * (0.9 + 0.30 * m), 0.03)
    f.ell((0, -0.262, 0.026), np.array([0.022, 0.020, 0.018]) * k, 0.015)
    f.path([(0, -0.262, 0.004), (0.002, -0.33, -0.004), (0, -0.40, -0.014), (0, -0.462, -0.023), (0, -0.50, -0.027)],
           np.array([0.041, 0.043, 0.034, 0.0265, 0.027]) * k, 0.02, 22)
    f.ell((0.012, -0.325, -0.014), np.array([0.034, 0.062, 0.032]) * k * (0.92 + 0.25 * m), 0.025)
    f.ell((-0.010, -0.330, 0.010), np.array([0.032, 0.060, 0.030]) * k * (0.92 + 0.20 * m), 0.025)
    return f


def leg(build, step=0.0028, foot_=True):
    """Jambe droite nue ; repère de la hanche."""
    b = shape(build)
    k, m = b['limb'] * (0.95 if b['sex'] == 'f' else 1.0), b['muscle']
    f = L.Field(L.ticks(-0.13, 0.13, step), L.ticks(-0.835, 0.06, step), L.ticks(-0.24, 0.12, step))
    f.path([(0, 0.0, 0.0), (0.004, -0.20, -0.004), (0, -0.41, -0.004)], np.array([0.086, 0.074, 0.053]) * k, 0.03, 16)
    f.ell((0.004, -0.17, -0.030), np.array([0.062, 0.140, 0.050]) * k * (0.9 + 0.2 * m), 0.04)
    f.ell((0, -0.412, -0.030), np.array([0.036, 0.042, 0.030]) * k, 0.022)
    f.path([(0, -0.41, 0.0), (0, -0.52, 0.010), (0, -0.66, 0.014), (0, -0.745, 0.016)], np.array([0.050, 0.050, 0.036, 0.033]) * k, 0.02, 20)
    f.ell((0.004, -0.515, 0.030), np.array([0.044, 0.085, 0.036]) * k * (0.9 + 0.25 * m), 0.03)
    f.path([(0, -0.44, -0.040), (0, -0.60, -0.024), (0, -0.70, -0.014)], np.array([0.016, 0.014, 0.012]) * k, 0.02, 12)
    if foot_:
        bare_foot(f, np.array([0, -0.745, 0.0]), k)
    return f


def bare_foot(f, ankle, k=1.0, toes=True, age=0.4):
    """Pied nu sous la cheville (la semelle est 77 mm plus bas)."""
    a = np.asarray(ankle, float)
    p = lambda x, y, fr: a + np.array([x, y, -fr])
    f.ell(p(0.030 * k, -0.004, -0.018), (0.011, 0.012, 0.012), 0.010)
    f.ell(p(-0.032 * k, 0.003, -0.012), (0.011, 0.012, 0.013), 0.010)
    f.ell(p(0, -0.044, -0.050), (0.031 * k, 0.034, 0.032), 0.018)
    f.path([p(0, -0.010, -0.010), p(-0.004, -0.030, 0.045), p(-0.004, -0.050, 0.105)], [0.034 * k, 0.029 * k, 0.020], 0.022, 14)
    f.path([p(0.012, -0.052, -0.030), p(0.022, -0.056, 0.040), p(0.026, -0.058, 0.105)], [0.026, 0.021, 0.018], 0.020, 14)
    f.path([p(-0.012, -0.048, -0.030), p(-0.020, -0.044, 0.040), p(-0.024, -0.056, 0.110)], [0.026, 0.019, 0.020], 0.020, 14)
    marks = []
    if toes:
        for x, ln, r in ((-0.030, 0.186, 0.0125), (-0.009, 0.180, 0.0088), (0.007, 0.171, 0.0084), (0.021, 0.160, 0.0080), (0.034, 0.146, 0.0080)):
            f.path([p(x * 0.92, -0.056, ln - 0.062), p(x, -0.052, ln - 0.030), p(x * 1.04, -0.063, ln - r)], [r * 1.0, r * 1.10, r * 0.98], 0.005, 12)
            marks.append((p(x * 1.04, -0.063 + r * 0.62, ln - r * 1.1), r))
    y0 = float(a[1] - SOLE)
    f.shape(lambda X, Y, Z: -(Y - F(y0)), a + (-0.09, -SOLE - 0.05, -0.26), a + (0.09, -SOLE + 0.02, 0.12), 0.006, 'keep')
    return marks


# --- Mains ---------------------------------------------------------------------

FINGERS = {  # base (x le long, z vers le petit doigt), phalanges, rayon
    'index': ((0.088, -0.029), (0.043, 0.026, 0.021), 0.0094),
    'majeur': ((0.092, -0.009), (0.047, 0.030, 0.022), 0.0096),
    'annulaire': ((0.087, 0.011), (0.044, 0.028, 0.022), 0.0090),
    'auriculaire': ((0.079, 0.029), (0.034, 0.021, 0.019), 0.0080),
}
GESTURES = {  # par doigt : flexions (base, milieu, bout) en degrés, écart
    'poing': {'index': (62, 84, 36, 0), 'majeur': (66, 85, 38, 0), 'annulaire': (70, 84, 38, 0), 'auriculaire': (76, 80, 34, 0), 'pouce': 'ferme', 'wrist': 22},
    'libre': {'index': (18, 26, 14, -5), 'majeur': (26, 32, 16, -1), 'annulaire': (32, 36, 18, 3), 'auriculaire': (36, 38, 18, 8), 'pouce': 'ouvert', 'wrist': 0},
    'tient': {'index': (48, 58, 24, -2), 'majeur': (54, 62, 26, 0), 'annulaire': (58, 64, 28, 2), 'auriculaire': (62, 62, 26, 5), 'pouce': 'pince', 'wrist': 14},
    'plate': {'index': (4, 8, 4, -4), 'majeur': (5, 8, 4, 0), 'annulaire': (7, 10, 5, 3), 'auriculaire': (10, 12, 6, 8), 'pouce': 'ouvert', 'wrist': 0},
}


def hand(gesture='poing', bar=0.0165, size=1.0, bulk=1.0, age=0.3, step=0.00105):
    """Main droite dans le repère du poing du jeu : poignée le long de z à l'origine, doigts vers
    +x, dos de la main vers +y, pouce vers -z. Rend (volume, repères des ongles et des plis).
    La main gauche est son miroir (x -> -x)."""
    g = GESTURES[gesture]
    s = 1.10 * size
    w = math.radians(g['wrist'])
    grip = np.array([0.0745, -(0.0130 * bulk + bar / s), 0.0]) if gesture not in ('libre', 'plate') else np.array([0.078, -0.012, 0.0])
    looser = (bar / s - 0.015) * 1000 if gesture == 'poing' else 0.0           # gros manche : doigts moins fermés
    # la paume se relève pour que le poignet reste dans l'axe de l'avant-bras
    tilt = math.atan2(-grip[1], grip[0]) if gesture not in ('libre', 'plate') else w
    c, n = math.cos(tilt), math.sin(tilt)
    R = np.array([[c, -n, 0], [n, c, 0], [0, 0, 1.0]])
    at = lambda p: (R @ (np.asarray(p, float) - grip)) * s
    f = L.Field(L.ticks(-0.125 * s, 0.125 * s, step * s), L.ticks(-0.075 * s, 0.066 * s, step * s), L.ticks(-0.088 * s, 0.062 * s, step * s))
    b = bulk
    put = lambda pts, rad, k=0.004, m=20, op='add', flat=None: f.path([at(p) for p in pts], np.asarray(rad) * s, k * s, m, op, (R @ np.asarray(flat[0], float), flat[1]) if flat else None)
    ell = lambda p, r, k=0.006, op='add': f.ell(at(p), np.asarray(r) * s, k * s, (0, 0, tilt), op)
    # poignet et paume
    put([(-0.050, 0.0, 0.0), (-0.012, 0.0, 0.0), (0.012, 0.0, 0.0)], np.array([0.0275, 0.0265, 0.0275]) * b, 0.010, 10, flat=((0, 1, 0), 0.76))
    for x, z, r in ((0.030, -0.014, 0.0165), (0.034, 0.012, 0.0160), (0.060, -0.017, 0.0150), (0.060, 0.013, 0.0145)):
        ell((x, 0.0, z), (0.034, r * 0.86 * b, 0.024 * b), 0.012)
    ell((0.032, -0.010, -0.022), (0.030, 0.0135 * b, 0.0165 * b), 0.010)    # base du pouce
    ell((0.032, -0.009, 0.024), (0.032, 0.0120 * b, 0.0130 * b), 0.010)     # talon de la main
    marks = {'nails': [], 'knuckles': [], 'creases': [], 'phalanges': {}}
    for name, ((bx, bz), bones, r) in FINGERS.items():
        flex = g[name]
        r = r * b
        base = np.array([bx, 0.001, bz])
        spread = math.radians(flex[3])
        ell(base + (0, 0.0035, 0), (0.0105, 0.0088 * b, 0.0098 * b), 0.007)
        put([(0.030, 0.003, bz * 0.62), base], [r * 0.95, r * 1.02], 0.009, 8)
        p, a = base.copy(), 0.0
        pts, rad = [p.copy()], [r * 1.05]
        joints = [p.copy()]
        for j, (ln, bend) in enumerate(zip(bones, flex[:3])):
            a += math.radians(bend - looser * (1.5, 0.9, 0.0)[j])
            way = np.array([math.cos(a) * math.cos(spread), -math.sin(a), math.cos(a) * math.sin(spread) + (0.05 * bz / 0.03 if gesture == 'libre' else 0)])
            way /= np.linalg.norm(way)
            q = p + way * ln
            if j == 0:                                                        # là où se porte une bague
                marks['phalanges'][name] = (at(p + way * ln * 0.56), R @ way, r * s * 0.97, R @ np.array([math.sin(a), math.cos(a), 0.0]))
            pts += [p + way * ln * 0.45, q - way * ln * 0.10]
            shrink = (1.0, 0.93, 0.86)[j]
            rad += [r * shrink * 0.94, r * shrink * (1.03 if j < 2 else 0.92)]
            if j < 2:
                joints.append(q.copy())
            p, last = q, way
        pts.append(p - last * r * 0.55)
        rad.append(r * 0.74)
        put(pts, rad, 0.0028, 40)
        up = np.array([math.sin(a), math.cos(a), 0.0])                       # dessus du bout du doigt
        marks['nails'].append((at(p - last * r * 1.30 + up * r * 0.70), R @ last, R @ up, r * s))
        for i, q in enumerate(joints):
            aa = sum(math.radians(v) for v in flex[:i]) + math.radians(flex[i]) * 0.5
            out = np.array([math.sin(aa), math.cos(aa), 0.0])
            ell(q + out * r * 0.30, (r * 0.92, r * 0.92, r * (0.98 if i else 1.08)), 0.0045)
            marks['knuckles'].append((at(q + out * r * 1.15), R @ out, r * s))
    # pouce
    z0 = -0.024
    if g['pouce'] == 'ferme':
        pts = [(0.014, -0.006, z0), (0.040, -0.024, -0.044), (0.070, -0.036 - bar * 0.95, -0.037), (0.092, -0.041 - bar * 1.05, -0.020), (0.099, -0.041 - bar * 1.05, -0.010)]
        nail_up = np.array([0.35, -0.90, -0.25])
    elif g['pouce'] == 'pince':
        pts = [(0.014, -0.006, z0), (0.042, -0.022, -0.046), (0.074, -0.036, -0.048), (0.100, -0.046, -0.040), (0.108, -0.049, -0.036)]
        nail_up = np.array([0.1, -0.5, -0.85])
    else:
        pts = [(0.014, -0.004, z0), (0.040, -0.014, -0.045), (0.071, -0.022, -0.056), (0.094, -0.028, -0.058), (0.101, -0.030, -0.057)]
        nail_up = np.array([0.1, 0.30, -0.95])
    put(pts, np.array([0.0135, 0.0118, 0.0106, 0.0098, 0.0072]) * b, 0.006, 28)
    ell(np.array(pts[2]) + nail_up * 0.003, (0.0108 * b,) * 3, 0.005)
    marks['knuckles'].append((at(np.array(pts[2]) + L.unit(nail_up) * 0.0105), R @ L.unit(nail_up), 0.0105 * s * b))
    tip, way = np.array(pts[-1]), L.unit(np.array(pts[-1]) - np.array(pts[-2]))
    nu = L.unit(nail_up - way * (nail_up @ way))
    marks['nails'].insert(0, (at(tip - way * 0.0075 + nu * 0.0080 * b), R @ way, R @ nu, 0.0100 * s * b))
    # tendons, plis des jointures, ongles en creux
    if age > 0.3:
        for (bx, bz), _, r in FINGERS.values():
            q = min((age - 0.3) * 1.6, 1.0)
            f.stroke([at((0.012, 0.020, bz * 0.45)), at((0.045, 0.020, bz * 0.72)), at((bx - 0.012, 0.018, bz * 0.95))], 0.0064 * s, -0.0010 * q * s, 0, 0.5, 14)
    for q, out, r in marks['knuckles']:
        side = np.array([0, 0, 1.0])
        way = np.cross(out, side)
        for t in (-0.30, 0.0, 0.30):
            line = [q + way * r * t - side * r * 0.62, q + way * r * (t * 1.15) + out * r * 0.06, q + way * r * t + side * r * 0.62]
            f.stroke(line, 0.0017 * s, 0.0006 * (0.5 + age) * s, 0, 0.6, 8)
    for q, way, up, r in marks['nails']:                                      # lit de l'ongle
        side = np.cross(way, up)
        rim = [q + way * r * a_ + side * r * 0.70 * b_ + up * r * 0.05 for a_, b_ in ((1.0, -0.95), (0.2, -1.0), (-0.42, -0.70), (-0.55, 0.0), (-0.42, 0.70), (0.2, 1.0), (1.0, 0.95))]
        f.stroke(rim, 0.0016 * s, 0.0008 * s, 0.0002 * s, 0.2, 20)
    marks['scale'] = s
    marks['wrist'] = at((-0.030, 0.0, 0.0))
    return f, marks
