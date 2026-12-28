"""Les gens de métier à leur poste (src/view/work_catalog.gd).
outils : ce qu'ils tiennent, le marteau et les tenailles du forgeron, la canne du pêcheur. Repère des armes du jeu : la
poignée à l'origine, la pointe vers -z ; le marteau frappe vers -y.
postes : ce qui est posé devant eux, l'enclume et le foyer, le panier et le seau. Repère du poste : le sol à l'origine,
l'ouvrage vers -z ; l'artisan se tient à « ahead » mètres, vers +z.

python outils.py <dossier> [outils|postes]        dans le jeu : assets/style, puis graver.gd"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import colportage as CP
import metiers as J
import objets as O
import recolte as R

FER, CHARBON = ((70, 68, 66), (138, 134, 128)), (30, 27, 25)
HEAD = -0.352           # où est la tête du marteau (m)
PIVOT, JAW, BAR = -0.150, -0.225, -0.430        # rivet et bout des mors des tenailles, bout du fer qu'elles tiennent (m)
FINESSE = {'metal_marteau': 1.6, 'bois_manche': 1.6, 'bois_canne': 0.8, 'crin_ligne': 0.08, 'metal_enclume': 1.7, 'lueur_braise': 1.4, 'osier': 1.3, 'terre_cendre': 0.7}  # de l'image (1, sinon)
BURIED = -0.22          # jusqu'où descend ce qui est posé : le sol n'est pas plat (m)
HEARTH = (1.10, 0, -0.10)       # où est le foyer, à droite de l'enclume (m)
TIP, DROP = -2.30, 0.32 # bout de la canne (m), et de combien elle se tient relevée (rad) : son fil pend d'aplomb


def forge_hammer(bag):
    """Marteau à main : tête carrée, table polie en bas, panne en travers, manche de frêne ovale et ses éclisses."""
    z = np.array([0.092, 0.086, 0.060, 0.010, -0.080, -0.200, -0.300, HEAD - 0.030])
    J.section(bag, 'bois_manche', np.stack([0 * z, 0 * z, z], 1), [0.0060, 0.0125, 0.0140, 0.0120, 0.0100, 0.0098, 0.0112, 0.0112],
              [0.0100, 0.0175, 0.0190, 0.0165, 0.0140, 0.0140, 0.0160, 0.0160], (0, 1, 0), 10)
    y = np.array([-0.0790, -0.0785, -0.0720, -0.0480, -0.0270, -0.0200, 0.0200, 0.0260, 0.0480, 0.0740, 0.0810, 0.0820])
    J.section(bag, 'metal_marteau', np.array([0, 0, HEAD]) + np.stack([0 * y, y, 0 * y], 1),
              [0.0010, 0.0205, 0.0240, 0.0235, 0.0195, 0.0240, 0.0240, 0.0195, 0.0215, 0.0240, 0.0225, 0.0010],
              [0.0010, 0.0205, 0.0240, 0.0235, 0.0195, 0.0250, 0.0250, 0.0190, 0.0125, 0.0058, 0.0036, 0.0008], (0, 0, 1), 14, power=3.6)
    CP.box(bag, 'metal_marteau', (0, 0, HEAD - 0.0305), (0.0018, 0.0115, 0.0030), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)))      # le coin
    for s in (-1, 1):                                                                                                       # les éclisses
        CP.box(bag, 'metal_marteau', (s * 0.0122, 0, HEAD + 0.070), (0.0013, 0.0060, 0.0480), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)))
        for q in (0.055, 0.100):
            K.dome(bag, 'metal_marteau', (s * 0.0135, 0, HEAD + q), (s, 0, 0), 0.0034, 0.7, 6, 1)


def tongs(bag):
    """Tenailles fermées sur un fer carré, rouge au bout qu'il martèle."""
    for s in (-1, 1):
        P = L.spline([(s * 0.0150, 0, 0.130), (s * 0.0165, 0, 0.060), (s * 0.0150, 0, -0.030), (s * 0.0070, 0, PIVOT + 0.030), (-s * 0.0060, 0, PIVOT - 0.020),
                      (-s * 0.0150, 0, PIVOT - 0.045), (-s * 0.0125, 0, JAW)], 16)
        t = np.linspace(0, 1, 16)
        J.section(bag, 'metal_tenailles', P + [0, s * 0.0030, 0], np.interp(t, [0, 0.55, 0.75, 1.0], [0.0050, 0.0058, 0.0072, 0.0050]), np.interp(t, [0, 0.55, 0.75, 0.85, 1.0], [0.0050, 0.0062, 0.0052, 0.0090, 0.0100]), (0, 1, 0), 7)
    for s in (-1, 1):
        K.dome(bag, 'metal_tenailles', (0, s * 0.0075, PIVOT), (0, s, 0), 0.0080, 0.6, 8, 1)
    z = np.array([JAW + 0.030, JAW + 0.029, JAW - 0.040, JAW - 0.090])
    J.section(bag, 'metal_fer', np.stack([0 * z, 0 * z, z], 1), [0.0010, 0.0078, 0.0078, 0.0080], [0.0010, 0.0078, 0.0078, 0.0080], (0, 1, 0), 8, power=5.0)
    z = np.array([JAW - 0.090, BAR + 0.050, BAR + 0.015, BAR + 0.001, BAR])
    J.section(bag, 'lueur_fer', np.stack([0 * z, 0 * z, z], 1), [0.0080, 0.0092, 0.0108, 0.0100, 0.0010], [0.0080, 0.0074, 0.0060, 0.0052, 0.0008], (0, 1, 0), 8, power=5.0)


def rod(bag):
    """Canne de noisetier : liens de chanvre sous les mains et le long du scion, un fil de crin."""
    ends = np.array([(0, 0, 0.30), (0.003, 0.002, 0.0), (-0.004, 0.010, -0.70), (0.004, 0.006, -1.40), (0, -0.012, -1.95), (0, -0.034, TIP)])
    P = L.spline(ends, 33)
    t = np.linspace(0, 1, 33)
    R = 0.0135 - 0.0099 * t + sum(0.0016 * np.exp(-((t - q) / 0.012) ** 2) for q in (0.16, 0.30, 0.41, 0.58, 0.67, 0.83))        # ses noeuds
    for part in (slice(0, 17), slice(16, 33)):          # en deux : l'image y est deux fois plus fine
        L.tube(bag, 'bois_canne', P[part], R[part], 7)
    for at, turns in ((0.045, 9), (-0.215, 9), (-1.0, 4), (-1.45, 4), (-1.88, 4)):
        k = int(np.argmin(np.abs(P[:, 2] - at)))
        CP.lash(bag, 'corde', P[k], (0, 0, 1.0), R[k] * 0.98, turns=turns, cord=0.0046)
    top, down = P[-1], np.array([0, -math.cos(DROP), math.sin(DROP)])
    L.tube(bag, 'crin_ligne', [top + [0, 0.006, 0.012], top + [0, 0.007, -0.004], top + down * 0.05, top + down * 1.4, top + down * 2.9], [0.0018, 0.0020, 0.0020, 0.0020, 0.0020], 3, n=7)


def anvil(bag):
    """Enclume à une bigorne sur son billot cerclé."""
    rough = lambda a, k: 1 + 0.030 * np.sin(3 * a + 1.0) + 0.022 * np.sin(5 * a + 0.6 * k)
    O.lathe(bag, 'bois_billot', (0, 0, 0), (0, 1.0, 0), [(0.222, BURIED), (0.212, 0.0), (0.200, 0.20), (0.197, 0.42), (0.194, 0.528), (0.184, 0.540), (0.090, 0.542), (0.004, 0.541)], 18, (0, 0, 1.0), wobble=rough)
    for y in (0.115, 0.455):
        O.lathe(bag, 'metal_cercle', (0, 0, 0), (0, 1.0, 0), [(0.198, y - 0.022), (0.213, y - 0.021), (0.213, y + 0.021), (0.198, y + 0.022)], 18, (0, 0, 1.0), wobble=rough)
    y = np.array([0.534, 0.536, 0.566, 0.590, 0.630, 0.670, 0.704, 0.724])                     # le pied, la taille
    J.section(bag, 'metal_enclume', np.stack([0 * y - 0.005, y, 0 * y], 1), [0.128, 0.134, 0.130, 0.092, 0.076, 0.084, 0.118, 0.140],
              [0.096, 0.102, 0.098, 0.064, 0.050, 0.050, 0.054, 0.056], (0, 0, 1.0), 16, power=3.4)
    x = np.array([0.221, 0.220, 0.212, 0.040, -0.150, -0.158, -0.166, -0.230, -0.310, -0.380, -0.418, -0.424])               # la table et la bigorne
    top = np.array([0.798, 0.799, 0.802, 0.802, 0.802, 0.797, 0.790, 0.791, 0.796, 0.803, 0.807, 0.806])
    tall = np.array([0.036, 0.040, 0.044, 0.046, 0.046, 0.043, 0.038, 0.035, 0.028, 0.018, 0.008, 0.001])
    J.section(bag, 'metal_enclume', np.stack([x, top - tall, 0 * x], 1), [0.048, 0.052, 0.056, 0.057, 0.057, 0.054, 0.048, 0.043, 0.033, 0.020, 0.009, 0.001], tall, (0, 1.0, 0), 16, power=3.2)
    for q in ((0.182, 0.022),):                                                             # le trou carré de la table
        CP.box(bag, 'terre_cendre', (q[0], 0.8012, q[1]), (0.011, 0.011, 0.0016), ((1.0, 0, 0), (0, 0, 1.0), (0, 1.0, 0)))


def hearth(bag, at=HEARTH, half=0.350, courses=4, tall=0.152):
    """Foyer de pierres sèches, son lit de braises."""
    rnd = np.random.default_rng(4)
    at = np.asarray(at, float)
    O.lathe(bag, 'terre_cendre', at, (0, 1.0, 0), [(half * 1.18, BURIED), (half * 1.18, 0.52), (half * 0.95, 0.575), (half * 0.60, 0.618)], 4, (1.0, 0, 1.0))
    O.lathe(bag, 'lueur_braise', at, (0, 1.0, 0), [(half * 0.60, 0.618), (half * 0.42, 0.632), (half * 0.20, 0.640), (0.004, 0.642)], 4, (1.0, 0, 1.0))
    for row in range(-1, courses):
        y = (row + 0.5) * tall
        cap = row == courses - 1
        for side in range(4):
            a = side * math.pi / 2
            n, w = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
            cuts = np.sort(np.concatenate([[-1.0, 1.0], (np.array([-0.36, 0.30]) if (row + side) % 2 else np.array([-0.18, 0.44])) + rnd.uniform(-0.09, 0.09, 2)]))
            shift = 0.12 if (row + side) % 2 else -0.12                                     # les angles se croisent d'un rang à l'autre
            for u0, u1 in zip(cuts[:-1], cuts[1:]):
                mid, wide = ((u0 + u1) / 2 + shift * 0.5) * half, (u1 - u0) / 2 * half
                turn, lean = rnd.uniform(-0.05, 0.05, 2)
                z = L.unit(n + w * turn + np.array([0, lean, 0]))
                x = L.unit(np.cross([0, 1.0, 0], z))
                CP.box(bag, 'pierre_foyer', at + w * mid + n * (half - 0.060 + (0.020 if cap else 0.0) + rnd.uniform(-0.008, 0.012)) + [0, y, 0],
                       (wide - 0.005, tall / 2 - 0.004, 0.072 + (0.010 if cap else 0.0)), (x, np.cross(z, x), z), bevel=0.016)
    for k in range(30):                                                                     # les charbons
        a, r = rnd.uniform(0, math.tau), 0.235 * math.sqrt(rnd.uniform(0, 1))
        size = rnd.uniform(0.020, 0.036)
        p = at + [math.cos(a) * r, 0.640 - 0.30 * r * r / 0.235 + size * 0.35, math.sin(a) * r]
        K.ball(bag, 'lueur_braise' if r < 0.110 else 'pierre_charbon', p, size, rnd.normal(0, 1, 3), 3, 5, rnd.uniform(0.65, 0.95))


def tub(bag, at, r=0.150, tall=0.300, water=0.24, rope_=True, sides=16):
    """Seau de douves cerclé, de l'eau dedans ; une anse de corde rabattue."""
    at = np.asarray(at, float)
    O.lathe(bag, 'bois_douve', at, (0, 1.0, 0), [(r * 0.84, BURIED * 0.4), (r * 0.86, 0.0), (r * 0.93, tall * 0.5), (r, tall), (r - 0.014, tall), (r - 0.018, tall * 0.70)], sides, (0, 0, 1.0))
    for y in (0.16, 0.74):
        q = r * (0.86 + 0.14 * y)
        O.lathe(bag, 'metal_cercle', at, (0, 1.0, 0), [(q - 0.004, tall * y - 0.012), (q + 0.005, tall * y - 0.011), (q + 0.006, tall * y + 0.011), (q - 0.002, tall * y + 0.012)], sides, (0, 0, 1.0))
    O.lathe(bag, 'metal_eau', at, (0, 1.0, 0), [(r - 0.014, water), (r * 0.5, water), (0.004, water)], sides, (0, 0, 1.0))
    if rope_:
        for s in (-1, 1):
            CP.box(bag, 'bois_douve', at + [s * (r - 0.004), tall + 0.012, 0], (0.008, 0.030, 0.024), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)))
        K.rope(bag, 'corde', [at + [-r - 0.012, tall + 0.022, 0], at + [-r * 0.92, tall + 0.036, r * 0.55], at + [0, tall + 0.018, r * 1.10], at + [r * 0.92, tall + 0.036, r * 0.55], at + [r + 0.012, tall + 0.022, 0]], 0.0075, 14, 6)


def catch(bag, at=(0.62, 0, 0.10)):
    """Panier d'osier et la pêche du matin."""
    at = np.asarray(at, float)
    O.lathe(bag, 'osier', at, (0, 1.0, 0), [(0.150, BURIED * 0.4), (0.158, 0.0)], 22, (0, 0, 1.0))
    R.basket(bag, at, long=(1.0, 0, 0.25), r=(0.175, 0.230), tall=0.270, squash=0.78, fill=0.80, handle=None, rim=0.013)
    rnd = np.random.default_rng(6)
    for k in range(7):
        a = 0.25 + k * 0.42 + rnd.uniform(-0.2, 0.2)
        way = np.array([math.cos(a), rnd.uniform(-0.05, 0.18), math.sin(a)])
        O.fish(bag, 'poisson', at + [rnd.uniform(-0.07, 0.07), 0.232 + 0.012 * k, rnd.uniform(-0.05, 0.05)] - way * 0.13, way, (rnd.uniform(-0.4, 0.4), 1.0, rnd.uniform(-0.4, 0.4)), rnd.uniform(0.24, 0.31), 0.070, seed=k)


def used_iron(t):
    """Fer de forge : sombre et bosselé, poli là où il frappe."""
    c, h = M.iron(t, *FER, rust=(96, 60, 40), amount=0.18, seed=5)
    bright = L.step(0.066, 0.076, np.abs(t.P[:, 1]))
    return L.mix(c, np.array([186, 182, 176], np.float32) * (0.92 + 0.10 * Mt.noise(t, 60, 3, 2)[:, None]), bright * 0.85), h * (1 - 0.8 * bright)


def red_hot(t):
    """Fer rouge : presque jaune au bout, il s'éteint vers les tenailles, sous des écailles sombres."""
    hot = L.step(JAW - 0.085, BAR + 0.030, t.P[:, 2] + 0.02 * Mt.noise(t, 40, 3, 6))
    c = L.mix(np.array([92, 26, 14], np.float32), np.array([255, 132, 40], np.float32), hot)
    scale = L.step(0.25, 0.45, Mt.noise(t, 110, 3, 8)) * 0.45
    return L.mix(c, c * 0.45, scale), 0.0004 * scale


def handled(t):
    """Manche de frêne noirci par les mains et le charbon."""
    c, h = M.timber(t, (104, 78, 52), (176, 140, 96), 7, axis=2, rings=130, crack=0.5)
    dirty = L.step(-0.20, 0.06, t.P[:, 2] + 0.05 * Mt.noise(t, 22, 3, 4)) * 0.55 + L.step(-0.28, -0.33, t.P[:, 2]) * 0.45
    return L.mix(c, np.array(CHARBON, np.float32), np.clip(dirty, 0, 0.8) * 0.75), h


def trodden(t):
    """Table d'enclume polie par le marteau, le reste noir de forge."""
    c, h = M.iron(t, (34, 34, 35), (78, 76, 74), rust=(74, 48, 36), amount=0.24, seed=21)
    bright = L.step(0.70, 0.95, t.N[:, 1]) * L.step(0.770, 0.790, t.P[:, 1])
    return L.mix(c, np.array([132, 130, 127], np.float32) * (0.90 + 0.14 * Mt.noise(t, 26, 4, 22)[:, None]), bright * 0.85), h * (1 - 0.8 * bright)


def sooty(t):
    """Pierres du foyer, noircies vers le haut."""
    c, h = M.rock(t, (92, 88, 82), (148, 142, 130), 23, speck=0.4, cell=9.0, deep=0.7)
    soot = L.step(0.30, 0.66, t.P[:, 1] + 0.10 * Mt.noise(t, 9, 3, 24)) * 0.70
    return L.mix(c, np.array([44, 40, 38], np.float32), soot), h


def embers(t):
    c = L.mix(np.array([120, 24, 10], np.float32), np.array([255, 146, 46], np.float32), L.step(-0.25, 0.45, Mt.noise(t, 30, 3, 25)))
    crust = L.step(0.12, 0.34, Mt.noise(t, 55, 3, 26))
    rim = L.step(0.13, 0.20, np.hypot(t.P[:, 0] - HEARTH[0], t.P[:, 2] - HEARTH[2]))        # le bord du lit refroidit
    return L.mix(c, np.array([40, 26, 23], np.float32), np.maximum(crust * 0.75, rim * 0.92)), 0.0015 * crust


FAMILIES = {            # image -> son côté et ses pièces : [(ce qui la bâtit, ses réglages)...]
    'outils': (512, {'marteau_forge': [(forge_hammer, {})], 'tenailles_forge': [(tongs, {})], 'canne_peche': [(rod, {})]}),
    'postes': (1024, {'poste_forge': [(anvil, {}), (hearth, {}), (tub, {'at': (-0.70, 0, -0.10), 'r': 0.190, 'tall': 0.40, 'water': 0.33, 'rope_': False})],
                      'poste_peche': [(catch, {}), (tub, {'at': (-0.60, 0, 0.05)})]}),
}


if __name__ == '__main__':
    for family, (side, pieces) in FAMILIES.items():
        if family not in (sys.argv[2:] or FAMILIES):
            continue
        h = B.Habitant(family)
        h.pieces = {}
        for name, parts in pieces.items():
            bag = L.Kitbag()
            for build, more in parts:
                build(bag, **more)
            h.add(name, bag, name, 40, sheets=('poisson',))
        h.recipes.update({'metal_marteau': used_iron, 'bois_manche': handled, 'lueur_fer': red_hot, 'metal_enclume': trodden, 'pierre_foyer': sooty, 'lueur_braise': embers,
                          'metal_tenailles': lambda t: M.iron(t, (52, 50, 50), (112, 108, 104), rust=(96, 60, 40), amount=0.30, seed=11),
                          'metal_fer': lambda t: M.iron(t, (58, 52, 50), (120, 108, 100), rust=(110, 48, 28), amount=0.45, seed=12),
                          'metal_cercle': lambda t: M.iron(t, (56, 52, 50), (112, 104, 96), rust=(118, 66, 40), amount=0.55, seed=13),
                          'metal_eau': lambda t: Mt.leather(t, (30, 40, 44), (46, 60, 64), 0.0, seed=14),
                          'bois_canne': lambda t: M.timber(t, (92, 66, 42), (168, 124, 78), 9, axis=2, rings=90, crack=0.35),
                          'bois_billot': lambda t: M.timber(t, (74, 62, 50), (132, 112, 86), 15, axis=1, rings=46, crack=1.0),
                          'bois_douve': lambda t: Mt.planks(t, (72, 62, 52), (126, 108, 86), 0.052, seed=16),
                          'terre_cendre': lambda t: M.rock(t, (30, 28, 27), (66, 62, 58), 17, speck=0.7, cell=16.0, deep=0.6),
                          'pierre_charbon': lambda t: M.rock(t, (22, 21, 22), (52, 50, 50), 18, speck=0.3, cell=30.0, deep=0.5),
                          'osier': lambda t: Mt.wicker(t, (142, 118, 84), (72, 54, 38), 0.0125, 0.036, seed=19),
                          'crin_ligne': lambda t: Mt.leather(t, (176, 170, 156), (212, 206, 190), 0.0, seed=3)})
        h.cord_swatch('corde', (92, 74, 48), (182, 156, 112))
        h.cord_swatch('osier_bord', (92, 72, 50), (164, 134, 96), seed=5)
        h.swatches['poisson'] = T.Swatch(O.fish_tile(seed=2), 1.0, 1.0, 1.6, unit=True, lie='across')
        P.finish(h.pieces, os.path.join(sys.argv[1], family), h.recipes, h.swatches, size=side, samples=16,
                 density=lambda ob, p: np.full(len(p), FINESSE.get(ob.material_slots[0].material.name, 1.0), np.float32))
