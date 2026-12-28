"""PNJ 4, le fermier : trois nouveaux choix.
4.1 Le semeur, 4.2 La maraîchère, 4.3 L'apiculteur."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import drapes as D
import objets as O
import recolte as R
import visage as V


def clog(t, low=(112, 82, 54), high=(178, 140, 96), seed=7):
    """Sabot de tous les jours : bois brut, boue, dedans plus sombre."""
    c, hh = M.timber(t, low, high, seed, axis=2, rings=80, crack=1.0)
    y = t.P[:, 1] - C.GROUND
    c = L.mix(c, (92, 78, 58), L.step(0.050, 0.006, y + 0.024 * Mt.noise(t, 24, 4, 3)) * 0.85)
    inside = (np.hypot(t.P[:, 0], (t.P[:, 2] - 0.012) * 0.72) < 0.036) & (t.N[:, 1] < 0.75) & (y > 0.03)
    return L.mix(c, c * 0.55, inside * 0.6), hh


def gloves(h, env, y, angle, mat='cuir_gant', piece='bas', name='gants'):
    """Paire de grands gants glissée dans la ceinture : poignets évasés en haut, doigts qui pendent."""
    n = np.array([math.sin(angle), 0, -math.cos(angle)])
    side = np.array([math.cos(angle), 0, math.sin(angle)])
    bag = L.Kitbag()
    for k, (off, lean) in enumerate(((-0.022, -0.10), (0.020, 0.13))):
        p = env.around(y, angle) + n * (0.015 + 0.012 * k) + side * off
        d = L.unit(np.array([0, -1.0, 0]) + side * lean)
        s = L.unit(np.cross(d, n))
        ring = lambda q, a, b, m=12: np.array([q + s * a * math.cos(t) + n * b * math.sin(t) for t in np.arange(m) / m * math.tau])
        prof = [(-0.062, 0.050, 0.016), (-0.058, 0.052, 0.018), (-0.020, 0.040, 0.016), (0.020, 0.032, 0.013), (0.050, 0.038, 0.014), (0.085, 0.041, 0.014), (0.098, 0.036, 0.010), (0.102, 0.004, 0.002)]
        G = np.array([ring(p + d * z, a, b) for z, a, b in prof])
        bag.grid(mat, G, np.array([q[0] for q in prof]) + 0.062, np.linspace(0, 1, 13) * 0.21, closed=True)
        bag.grid(mat, np.array([ring(p - d * 0.062, 0.050, 0.016), ring(p - d * 0.058, 0.044, 0.011), ring(p - d * 0.030, 0.010, 0.002)])[:, ::-1], np.array([0, 0.01, 0.04]), np.linspace(0, 1, 13) * 0.21, closed=True)
        rnd = np.random.default_rng(3 + k)
        for j, (x, ln) in enumerate(((-0.029, 0.060), (-0.010, 0.074), (0.010, 0.070), (0.028, 0.054))):   # les doigts, un peu repliés
            a = p + d * 0.090 + s * x
            w = L.unit(d + s * (x * 3.0 + rnd.normal(0, 0.05)) + n * rnd.uniform(-0.1, 0.25))
            L.tube(bag, mat, [a, a + w * ln * 0.5, a + w * ln - n * 0.006, a + w * (ln + 0.004) - n * 0.008], [0.0100, 0.0108, 0.0095, 0.002], 7)
        a = p + d * 0.048 + s * 0.034 * (1 if k else -1)
        w = L.unit(d * 0.85 + s * (0.55 if k else -0.55) + n * 0.2)
        L.tube(bag, mat, [a, a + w * 0.026, a + w * 0.050, a + w * 0.054], [0.0115, 0.0118, 0.0100, 0.002], 7)
    h.add(piece, bag, name, 60)


# --- 4.1 -----------------------------------------------------------------------------

def semeur(draft, out):
    h = B.Habitant('04-fermier-1', {'muscle': 0.45, 'fat': -0.15, 'hunch': 8}, {
        'age': 0.62, 'fat': -0.25, 'nose': 1.10, 'nose_long': 2, 'hump': 1.0, 'jaw': 2, 'chin': 1, 'brow': 1.1, 'fold': 0.75, 'bag': 0.5, 'hood': 0.55, 'squint': 0.32, 'smile': 0.35, 'cheekbone': 1.15, 'ear': 1.10, 'mouth': 25, 'crooked': 1.5}, 'halé', 41, draft)
    hd = h.head
    gris = ((84, 76, 66), (128, 118, 102), (166, 154, 132))
    crown = [(8, 96), (40, 99), (64, 92), (78, 68), (86, 30), (90, 0)]
    G = Q.brimmed(h, 'paille_chapeau', crown, [(104, -3), (126, -8), (150, -11), (174, -12), (196, -10)], y=42, tilt=-0.11, roll=0.05, wave=lambda a, p: p * (8 * np.sin(2 * a + 0.9) + 6 * np.sin(3 * a + 2.2)),
                  dent=lambda a, z: -9 * np.exp(-((np.asarray(z) - 96) / 12.0) ** 2) * np.cos(a - 2.4), under='paille_dessous', band=('lin_ruban', 19), sides=44, fray=7, seed=6, thick=3.8)
    h.visage(red=1.0, dirt=0.30, spots=0.35, tired=0.35, beard=0.80, beard_color=(120, 110, 96), brows=(104, 90, 74), brow_grey=0.6, brow_size=1.25, look=(0.04, 0.02), eyes=dict(iris=((98, 112, 96), (56, 68, 58), (128, 116, 76)), red=0.35))
    bord = Q.Crown(h, G, len(crown))
    bord.trim(h)
    bag = L.Kitbag()                                                        # trois épis au ruban
    p0 = hd.at(80, 54, 26)
    for k, (way, ln) in enumerate((((0.55, 0.72, 0.30), 0.200), ((0.36, 0.86, 0.12), 0.215), ((0.68, 0.50, 0.46), 0.180))):
        R.wheat(bag, p0 + np.array([0.002 * k, -0.004 * k, 0.005 * k]), way, ln, seed=k + 2, grains=7, up=(0.6, 0, -0.8))
    h.add('tete', bag, 'epis', 60)
    Q.hair(h, 'tete', gris, line=[(-120, -98), (-72, -84), (-46, -58), (-26, -14), (4, 8), (18, 12), (48, 60)], thick=6, length=0.040, gap=0.0135, size=0.0092, hat=bord, tuck=6, sway=0.35, curl=0.003, tris=460,
           want=lambda v: bord.above(v) < 0.001, keep=lambda v: bord.above(v) > 0.004)
    h.hands('libre', 'tient', dirt=0.55, red=0.7, spots=0.3, bar_left=0.0090)

    blouse = h.wear(1.482, 0.520, belt=(0.985, 0.022), neck=E.neckline(-0.050, 0.010, point=0.045), fabric='toile', ease=0.20, stretch=1.07, flare=0.120, m=128, seed=71)
    h.garment(blouse, 'lin_blouse', (2100, 1900), 0.990, 'blouse', hem=0.012, collar=0.014)
    h.tuck(blouse)
    manche = h.arm_cloth((0.074, 0.070, 0.068, 0.067, 0.060), 'toile', to=-0.380, ease=0.20, stretch=1.18, seed=11)
    h.sleeve(manche, 'lin_manche', (850, 520), cuff=0.032)
    h.forearms(520, hairy=0.4)
    braie = h.leg_cloth((0.094, 0.092, 0.086, 0.080, 0.072), 'laine', to=-0.560, ease=0.16, stretch=1.12)
    h.trousers(braie, 'laine_braie', (560, 460), cuff=0.038)
    h.legs(feet=False, tris=(0, 600, 0), dirt=0.8)
    C.shoe(h, 'bois_sabot', 'sabot', 0.105, (900, 0), width=1.04)
    R.clog_straw(h)

    env = h.envelope([blouse])
    h.rope_belt(env, 0.985, 0.0064, turns=3, knot=0.42, ends=(0.24, 0.17), seed=3)
    D.neckcloth(h, env, 'lin_mouchoir', at=0.10, tails=(0.105, 0.040))
    a0 = 1.48                                                                # gourde à la hanche droite
    n0 = np.array([math.sin(a0), 0, -math.cos(a0)])
    q = env.around(0.985, a0)
    low = env.around(0.845, a0)
    at = np.maximum(np.abs(low @ n0), 0) * n0 + [0, 0.905, 0] + n0 * 0.050
    R.gourd(h, 'bas', at, (0.02, 1, 0.06), 0.92)
    bag = L.Kitbag()
    K.rope(bag, 'corde', [at - [0, 0.040, 0] + n0 * 0.020, at + [0, 0.020, 0] + n0 * 0.024, q + n0 * 0.016, q - [0, 0.012, 0] + n0 * 0.004], 0.0030, 12, 5)
    K.rope(bag, 'corde', [at - [0, 0.040, 0] - n0 * 0.018, at + [0, 0.018, 0] - n0 * 0.006, q + n0 * 0.010 + [0, 0.004, 0]], 0.0030, 10, 5)
    h.add('bas', bag, 'cordon_gourde')

    # le semoir : un sac de grain en bandoulière
    a1 = -0.72
    n1 = np.array([math.sin(a1), 0, -math.cos(a1)])
    t1 = np.array([math.cos(a1), 0, math.sin(a1)])
    c1 = env.around(1.060, a1) + n1 * 0.098
    rim = R.sack(h, 'torse', c1, L.unit(np.array([0, 1.0, 0]) + n1 * 0.30), t1, r=0.128, tall=0.215, squash=0.74, env=env, fill=0.026, seed=5)
    way = [rim(0.0) - [0, 0.030, 0], rim(0.0) + [0, 0.012, 0], env.front(0.035, 1.180), env.front(0.075, 1.310), env.top(0.112, 0.000), env.back(0.070, 1.330), env.back(-0.040, 1.190), env.around(1.085, -2.35), rim(math.pi) + [0, 0.012, 0], rim(math.pi) - [0, 0.030, 0]]
    bag = L.Kitbag()
    K.strap(bag, 'lin_sangle', env, np.array([v for v in way if v is not None]), 0.046, 0.0042, 0.004, 64, smooth=4)
    h.add('torse', bag, 'sangle', 50)

    # peinture
    bleu, creme = (78, 84, 86), (186, 172, 138)
    bas_ = lambda P: L.step(0.74, 0.50, P[:, 1]) * 0.7 + 0.12

    def blouse_(t):
        c, hh = Mt.cloth(t, bleu, (64, 72, 76), 'toile', 0.0026, wear=0.75, dirt=0.55, dirt_at=bas_, fade=0.8, seed=71)
        w = blouse.wide
        s0 = blouse.hem_at(t, 0.0, 0)
        for at_, wide, motif in ((0.070, 0.022, 'chevrons'), (0.098, 0.030, 'losanges'), (0.126, 0.022, 'chevrons')):   # plastron brodé
            c, hh = Mt.embroidery(t, c, hh, s0 + at_, wide, motif, creme, None, wide=w, cell=0.022, edge=creme if motif == 'losanges' else None)
        x = np.abs((t.V + w / 2) % w - w / 2)
        for k in range(9):                                                   # fronces sous le plastron
            c = L.mix(c, np.asarray(bleu, F) * 0.62, np.exp(-(((x - 0.012 - 0.020 * k) / 0.0024) ** 2)) * L.step(0.140, 0.155, t.S - s0) * L.step(0.30, 0.16, t.S - s0) * 0.5)
        return Mt.embroidery(t, c, hh, blouse.hem_at(t, 0.030), 0.018, 'croix', creme, None, wide=w, cell=0.026)
    h.recipes['lin_blouse'] = blouse_

    def manche_(t):
        c, hh = Mt.cloth(t, bleu, (64, 72, 76), 'toile', 0.0026, wear=0.7, dirt=0.35, fade=0.7, seed=72)
        return Mt.embroidery(t, c, hh, float(manche.S[-1].mean()) - 0.052, 0.020, 'chevrons', creme, None, wide=manche.wide, cell=0.020)
    h.recipes['lin_manche'] = manche_
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (104, 86, 66), (84, 70, 54), 'serge', 0.0034, dirt=0.8, dirt_at=lambda P: np.full(len(P), 0.45, F), wear=0.8, nap=0.3, seed=73)
    h.recipes['lin_mouchoir'] = lambda t: Mt.cloth(t, (134, 70, 50), (116, 58, 44), 'toile', 0.0022, pattern=Mt.several(Mt.stripes((188, 160, 122), 0.030, 0.06), Mt.stripes((188, 160, 122), 0.030, 0.06, 'S')), wear=0.6, dirt=0.3, seed=74)
    raies = Mt.several(Mt.stripes((66, 74, 80), 0.3500, 0.050), Mt.stripes((66, 74, 80), 0.3500, 0.018, phase=0.055))
    h.recipes['lin_sac'] = lambda t: Mt.cloth(t, (154, 136, 104), (132, 114, 84), 'toile', 0.0042, wear=0.6, dirt=0.45, seed=75, pattern=raies)
    h.recipes['lin_sangle'] = lambda t: Mt.cloth(t, (146, 128, 98), (120, 104, 78), 'serge', 0.0030, wear=0.6, dirt=0.45, seed=76, pattern=Mt.stripes((66, 74, 80), 0.0230, 0.16, phase=0.5))
    h.recipes['paille_chapeau'] = lambda t: Mt.straw(t, (206, 172, 106), (122, 90, 46), 0.0125, 3, 0.5)
    h.recipes['paille_dessous'] = lambda t: (Mt.straw(t, (196, 160, 98), (112, 82, 42), 0.0125, 4, 0.3)[0] * F(0.92), np.zeros(len(t), F))
    h.dense['paille_dessous'] = 0.8
    h.recipes['lin_ruban'] = lambda t: Mt.cloth(t, (66, 74, 78), None, 'serge', 0.0024, wear=0.6, seed=77)
    h.recipes['bois_sabot'] = clog
    h.cord_swatch('corde')
    R.paints(h)
    main_d, coude_d = [0.600, 1.130, -0.245], [0.35, -0.90, 0.50]
    h.pose.update({'mains': [[-0.275, 1.065, -0.255], main_d], 'coudes': [[-0.85, -0.30, 0.65], coude_d], 'poing': B.grip(main_d, coude_d, 8), 'arme': [0, 0.1, -1],
                   'pieds': [[-0.140, 0, -0.17], [0.150, 0, 0.15]], 'pointes': [[0, 0.12, 0], [0, -0.22, 0]], 'chest': [-0.05, -0.10, 0.0], 'head': [0.05, -0.06, 0.0]})
    h.finish(out, 'Le semeur', "Il sème à la volée. Chapeau de paille piqué d'épis, blouse brodée, sac de grain en bandoulière, gourde, sabots pleins de paille.", tete=(0.0, 1.655, -0.02), rayon=0.262)


# --- 4.2 -----------------------------------------------------------------------------

def maraichere(draft, out):
    h = B.Habitant('04-fermier-2', {'sex': 'f', 'muscle': 0.5, 'fat': 0.55, 'shoulders': 6, 'limb': 1.06, 'hand': 1.06}, {
        **V.FEMME, 'age': 0.42, 'fat': 0.45, 'smile': 0.85, 'squint': 0.22, 'nose': 0.98, 'cheekbone': 1.2, 'mouth': 24.5, 'chin': 1.0}, 'clair', 42, draft)
    hd = h.head
    h.visage(low=1.352, wide=0.112, red=1.35, freckles=0.5, tired=0.25, brows=(120, 88, 54), brow_size=0.95, lips=(158, 84, 74), look=(0.03, 0.0), eyes=dict(iris=((92, 112, 122), (54, 74, 86), (128, 124, 92)), red=0.15))
    chatain = ((92, 64, 38), (142, 104, 62), (186, 146, 94))
    fichu = Q.scarf(h, 'lin_fichu', front=70, side=26, back=-52, thick=6.0, knot='nuque', seed=6, tails=(0.125, 0.046), folds=8, tris=1500)

    def front(v):
        x, y, z = hd.local(v)
        return (y > 2) & (z > -14)
    Q.hair(h, 'tete', chatain, line=[(-120, 150), (-30, 60), (-8, 14), (14, 14), (30, 36), (50, 46), (80, 46), (100, 47)], thick=4.0, length=0.050, gap=0.0080, size=0.0060, want=front, hat=fichu, tuck=14, part=3.0, tris=700, ears=False, smooth=True,
           way=lambda p, n: np.array([np.sign(p[0] - 0.002) * 1.0, -0.45, 0.15]), gravity=0.05, sway=0.02)
    h.hands('poing', 'poing', dirt=0.65, red=1.0, bar=0.0155, bar_left=0.0130)

    chemise = h.wear(1.470, 0.280, belt=(0.985, 0.022), neck=E.neckline(-0.075, -0.004), fabric='lin', ease=0.15, stretch=1.04, flare=0.165, m=128, seed=81)
    h.garment(chemise, 'lin_chemise', (900, 1100), 0.930, 'chemise', hem=0.010, collar=0.020, show=0.560, deep=1.160)
    h.tuck(chemise, 0.012, 0.050)
    robe = h.wear(1.436, 0.395, belt=(0.985, 0.022), over=h.envelope([chemise]), neck=E.neckline(-0.150, -0.030, sharp=1.4), fabric='laine', ease=0.05, stretch=1.02, flare=0.165, m=128, seed=82, lift=0.005)
    h.garment(robe, 'laine_robe', (1500, 1900), 0.990, 'robe', hem=0.014, collar=0.012, plug=False)
    epaules = lambda v: np.minimum(np.abs(v[:, 0]) - 0.140, v[:, 1] - 1.235)
    h.beneath(robe, 'torse', 'chemise', keep=epaules)
    h.tuck(robe, 0.024, 0.045, 'torse', 'chemise_haut', keep=epaules)
    manche = h.arm_cloth((0.070, 0.078, 0.086, 0.082, 0.056), 'lin', to=-0.345, ease=0.20, stretch=1.20, seed=12)
    h.sleeve(manche, 'lin_manche', (850, 380), cuff=0.034, sink=0.45)
    h.forearms(560)
    h.hose((120, 108, 88), shoe=0.250)
    C.shoe(h, 'cuir_botte', 'botte', 0.250, (850, 520), width=0.98, cuff=0.030, heel=0.008, calf=1.10)
    bag = L.Kitbag()
    for ring, a in h.armholes(h.envelope([robe]), 'robe'):
        K.closed_tube(bag, 'laine_passepoil', ring, 0.0055, 6, a, ref=K.CORD)
    h.add('torse', bag, 'emmanchures', 60)

    env = h.envelope([chemise, robe])
    natte = [hd.at(-16, -50, -92), hd.at(-46, -84, -66), hd.at(-66, -120, -34), env.top(-0.098, -0.020) + [0, 0.014, 0]] + [env.front(x, y) + [0, 0, -0.017] for x, y in ((-0.090, 1.385), (-0.088, 1.300), (-0.092, 1.215), (-0.094, 1.140))]
    Q.braid(h, 'torse', 'natte', np.array(natte), 0.0175, 9.0, chatain, taper=0.72, tris=1000)
    Q.braid_end(h, 'torse', natte[-1], tie='laine_passepoil', colors=chatain)
    tablier = D.apron(h, env, 0.992, 0.440, 0.74, seed=83, flare=0.13, m=60)
    D.sheet(h, tablier, 'lin_tablier', 'bas', 950, 'tablier', hem=0.014)
    h.clothes.append('tablier')
    env = h.envelope([chemise, robe, tablier])
    h.belt(env, 0.985, 0.036, 'lin_lien', thick=0.004)
    bag = L.Kitbag()                                                        # nœud du tablier, dans le dos
    a0 = math.pi - 0.10
    n0 = np.array([math.sin(a0), 0, -math.cos(a0)])
    p0 = env.around(0.985, a0) + n0 * 0.010
    side = np.array([math.cos(a0), 0, math.sin(a0)])
    for s in (-1, 1):
        q = [env.around(0.985 - ln, a0 + s * (0.08 + 0.10 * ln)) for ln in (0.04, 0.13, 0.23)]
        Q.tail(bag, 'lin_lien', [p0 + n0 * 0.004] + [v + n0 * 0.010 for v in q], [0.022, 0.034, 0.038, 0.040], n0, seed=s + 5)
        Q.tail(bag, 'lin_lien', [p0 + n0 * 0.006, p0 + side * s * 0.040 + [0, 0.022, 0] + n0 * 0.016, p0 + side * s * 0.068 - [0, 0.004, 0] + n0 * 0.014, p0 + side * s * 0.040 - [0, 0.020, 0] + n0 * 0.010, p0 + n0 * 0.006], [0.020, 0.034, 0.036, 0.034, 0.020], n0, seed=s + 9, rows=11)
    K.ball(bag, 'lin_lien', p0 + n0 * 0.010, 0.016, n0, 6, 10, 0.8)
    h.add('torse', bag, 'noeud_tablier')

    # tresse d'oignons et plantoir à la ceinture
    a1 = 1.30
    n1 = np.array([math.sin(a1), 0, -math.cos(a1)])
    s1 = np.array([math.cos(a1), 0, math.sin(a1)])
    bag = L.Kitbag()
    pts = [env.around(0.985 - ln, a1) + n1 * (0.012 + 0.10 * ln) for ln in (0.0, 0.10, 0.20, 0.30)]
    K.rope(bag, 'paille_tresse', pts, 0.0090, 14, 6)
    rnd = np.random.default_rng(3)
    for k in range(8):
        f = 0.16 + 0.115 * k
        c = pts[0] * (1 - f) + pts[-1] * f + n1 * (0.020 + 0.010 * (k % 2)) + s1 * (0.026 if k % 2 else -0.026) * (0.8 + 0.3 * rnd.random())
        R.onion(bag, c, L.unit(np.array([0, 1.0, 0]) - s1 * (0.7 if k % 2 else -0.7) - n1 * 0.35), 0.0265 + 0.004 * rnd.random())
    h.add('bas', bag, 'tresse_oignons', 60)
    bag = L.Kitbag()
    a2 = 2.05
    n2 = np.array([math.sin(a2), 0, -math.cos(a2)])
    s2 = np.array([math.cos(a2), 0, math.sin(a2)])
    q = env.around(0.985, a2) + n2 * 0.020
    O.lathe(bag, 'bois_manche', q + [0, 0.060, 0], (0.02, -1, 0.0), [(0.0005, -0.002), (0.0110, 0.0), (0.0125, 0.03), (0.0120, 0.10), (0.0135, 0.135)], 9)
    O.lathe(bag, 'metal_outil', q + [0, 0.060, 0] + L.unit(np.array([0.02, -1, 0.0])) * 0.130, (0.02, -1, 0.0), [(0.0125, 0.0), (0.0150, 0.004), (0.0145, 0.020), (0.0090, 0.070), (0.0005, 0.110)], 9)
    L.tube(bag, 'bois_manche', [q + [0, 0.062, 0] - s2 * 0.045, q + [0, 0.066, 0], q + [0, 0.062, 0] + s2 * 0.045], [0.0098, 0.0118, 0.0098], 8, n=6)
    h.add('bas', bag, 'plantoir', 60)

    # le panier, pendu à la main gauche
    bag = L.Kitbag()
    tall = 0.150
    base = np.array([-tall * 2.2, 0.0, 0.0])                                  # +x monte quand le bras pend
    a, u, w = R.basket(bag, base, (1, 0, 0), (0, 0, 1), r=(0.125, 0.165), tall=tall, squash=0.76, fill=0.70)
    at = lambda up, l, x: base + a * up + u * l + w * x
    R.cabbage(bag, at(0.165, -0.062, 0.010), 0.070, a, seed=2)
    R.cabbage(bag, at(0.150, 0.070, -0.042), 0.054, a, seed=5)
    for k, (l, x, dl, dx) in enumerate(((0.045, 0.062, 0.35, 0.65), (0.072, 0.056, 0.55, 0.60), (0.018, 0.070, 0.10, 0.75), (0.100, 0.046, 0.80, 0.45))):
        R.carrot(bag, at(0.158, l, x), a * 0.62 + u * dl + w * dx * 0.9, 0.130, 0.0170, seed=k + 3, leaves=2, top=0.13)
    for k in range(3):
        R.leek(bag, at(0.115, -0.010 + 0.020 * k, -0.062), a * 0.80 - u * (0.75 - 0.16 * k) - w * 0.30, 0.30, 0.0125, seed=k + 1, leaves=4)
    R.turnip(bag, at(0.150, 0.004, 0.030), a + u * 0.25 + w * 0.2, 0.031, seed=2, leaves=0)
    R.turnip(bag, at(0.148, 0.112, 0.004), a * 0.8 + u * 0.6, 0.029, seed=4, leaves=2)
    h.add('objet_g', bag, 'panier', 60)
    # la botte de carottes, dans la main droite
    bag = L.Kitbag()
    rnd = np.random.default_rng(8)
    for k in range(6):
        q = k * 2.399
        d = np.array([math.cos(q) * 0.24, math.sin(q) * 0.24, -1.0])
        R.carrot(bag, np.array([math.cos(q) * 0.0135, math.sin(q) * 0.0135, 0.052 + 0.006 * (k % 3)]), d * [-1, -1, 1], 0.150 + 0.016 * rnd.random(), 0.0165 + 0.002 * rnd.random(), seed=k + 11, leaves=2, top=0.235)
    for z in (0.044, 0.050):
        K.closed_tube(bag, 'corde', [np.array([math.cos(q) * 0.0205, math.sin(q) * 0.0205, z]) for q in np.linspace(0, math.tau, 14, endpoint=False)], 0.0030, 5, (0, 0, 1), ref=K.CORD)
    h.add('objet', bag, 'botte_carottes', 60)

    # peinture
    creme, sauge = (178, 164, 136), (92, 100, 80)
    rayures = Mt.several(Mt.stripes((104, 60, 52), 0.052, 0.24), Mt.stripes((66, 74, 78), 0.052, 0.07, phase=0.5))

    def chemise_(t):
        c, hh = Mt.cloth(t, creme, (158, 146, 120), 'toile', 0.0022, wear=0.35, dirt=0.35, dirt_at=Mt.low(0.27, 0.45), seed=81)
        low = t.P[:, 1] < 0.70
        if low.any():                                                        # le bas est un jupon rayé
            j, jh = Mt.cloth(t, (162, 146, 118), (142, 128, 102), 'serge', 0.0028, wear=0.5, dirt=0.75, dirt_at=Mt.low(0.27, 0.46), seed=84, pattern=rayures)
            c, hh = np.where(low[:, None], j, c), np.where(low, jh, hh)
        return c, hh
    h.recipes['lin_chemise'] = chemise_
    h.recipes['lin_manche'] = lambda t: Mt.cloth(t, creme, (158, 146, 120), 'toile', 0.0022, wear=0.35, dirt=0.25, seed=85)

    def robe_(t):
        c, hh = Mt.cloth(t, sauge, (76, 84, 68), 'serge', 0.0030, wear=0.6, dirt=0.75, dirt_at=Mt.low(0.38, 0.66), fade=0.5, nap=0.2, seed=82)
        s1 = robe.hem_at(t, 0.036)
        c, hh = Mt.embroidery(t, c, hh, s1, 0.030, 'feuilles', (186, 164, 112), None, wide=robe.wide, cell=0.044, edge=(148, 82, 60))
        for d in (0.25, 0.75):
            c, hh = Mt.seam(t, c, hh, d * robe.wide, wide=robe.wide, stitch=0.0, both=0.0)
        return c, hh
    h.recipes['laine_robe'] = robe_
    h.recipes['laine_passepoil'] = lambda t: Mt.cloth(t, (148, 82, 60), None, 'serge', 0.0022, seed=86)
    st = [tablier.spot(*v) for v in ((0.66, 0.30), (0.58, -0.34))]

    def tablier_(t):
        terre = lambda P: L.step(0.88, 0.50, P[:, 1]) * 0.75 + 0.10
        c, hh = Mt.cloth(t, (152, 140, 116), (130, 120, 100), 'toile', 0.0028, dirt=0.95, dirt_at=terre, wear=0.6, seed=83, dirt_color=(82, 62, 42))
        for k, (s0, v0) in enumerate(st):                                    # mains essuyées : traînées de terre
            x, y = (t.V - v0) / 0.052, (t.S - s0) / 0.085
            f = L.step(1.0, 0.25, np.hypot(x, y) + 0.45 * Mt.noise(t, 34, 3, 20 + k)) * (0.55 + 0.45 * np.sin(x * 9 + k))
            c = L.mix(c, (88, 66, 44), np.clip(f, 0, 1) * 0.62)
        return Mt.patch(t, c, hh, *tablier.spot(0.545, 0.42), 0.085, 0.075, (112, 98, 74), 6, turn=0.12, thread=(196, 182, 150))
    h.recipes['lin_tablier'] = tablier_
    h.recipes['lin_lien'] = lambda t: Mt.cloth(t, (148, 136, 112), None, 'toile', 0.0026, dirt=0.4, seed=87)
    coords = Q.cloth_coords(hd)
    pois = Mt.several(Mt.stripes((190, 172, 134), 0.040, 0.05), Mt.stripes((190, 172, 134), 0.040, 0.05, 'S'), Mt.stripes((92, 46, 40), 0.040, 0.14, phase=0.5))
    h.recipes['lin_fichu'] = lambda t: Mt.cloth(Q.with_coords(t, *coords(t)), (138, 74, 56), (120, 62, 50), 'toile', 0.0024, pattern=pois, wear=0.5, dirt=0.2, seed=88)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (48, 36, 28), (98, 74, 52), 6, mud=0.95, mud_to=0.17, ground=C.GROUND)
    h.recipes['bois_manche'] = lambda t: M.timber(t, (86, 58, 36), (150, 108, 68), 4, axis=1, rings=120, crack=0.6)
    h.recipes['metal_outil'] = lambda t: M.iron(t, (78, 74, 70), (152, 144, 134), rust=(94, 60, 40), amount=0.45, seed=6)
    h.cord_swatch('corde')
    h.cord_swatch('paille_tresse', (126, 98, 54), (206, 176, 112))
    R.paints(h)
    h.pose.update({'mains': [[-0.455, 0.905, -0.105], [0.315, 1.115, -0.335]], 'coudes': [[-0.75, -0.10, 0.90], [0.90, -0.55, 0.35]], 'poing': [0.06, 0.98, -0.12], 'arme': [0.06, 0.98, -0.12], 'arme_haut': [0.95, 0.0, 0.25],
                   'chest': [0.03, -0.04, -0.03], 'head': [0.02, -0.08, -0.05], 'hips': [0, 0.04, -0.03], 'pieds': [[-0.150, 0, -0.06], [0.160, 0, 0.05]], 'pointes': [[0, 0.20, 0], [0, -0.25, 0]]})
    h.finish(out, 'La maraîchère', "Elle nourrit tout le village : panier de choux, carottes, poireaux et navets, tresse d'oignons, jupon rayé, tablier terreux.", tete=(0.0, 1.640, -0.02), rayon=0.222)


# --- 4.3 -----------------------------------------------------------------------------

def apiculteur(draft, out):
    h = B.Habitant('04-fermier-3', {'muscle': 0.15, 'fat': 0.20}, {
        'age': 0.52, 'fat': 0.10, 'nose': 1.08, 'nose_wide': 1.12, 'smile': 0.85, 'squint': 0.30, 'fold': 0.55, 'bag': 0.4, 'brow': 0.9, 'mouth': 25.5, 'lip_low': 0.9, 'cheekbone': 1.15, 'chin': 1.0}, 'brun', 43, draft)
    hd = h.head
    h.visage(red=0.6, tired=0.35, brows=(44, 36, 32), brow_grey=0.08, brow_size=1.25, look=(0.02, -0.02), eyes=dict(iris=((96, 70, 44), (52, 36, 26), (132, 98, 58)), red=0.2))
    poivre = ((40, 34, 30), (70, 62, 56), (104, 94, 84))
    vol, _ = Q.hood(h, 'lin_capuche', opening=(62.0, 92.0, -14.0), thick=9.0, back=18.0, low=-158.0, tris=1700, folds=0.9, seed=4)
    Q.beard(h, 'barbe', poivre, thick=7, long=16, wide=0.92, top=2, length=0.042, curl=0.0060, gap=0.0135, size=0.0100, seed=6, mustache=1.25, tris=800, lips=(20.0, 19.0))
    h.hands('poing', 'tient', bar=0.0115, bar_left=0.0135)

    robe = h.wear(1.486, 0.310, belt=(0.985, 0.022), neck=E.neckline(-0.040, 0.010), fabric='toile', ease=0.16, stretch=1.05, flare=0.155, m=132, seed=91)
    h.garment(robe, 'lin_robe', (1900, 2500), 0.990, 'robe', hem=0.014, collar=0.012)
    h.tuck(robe)
    manche = h.arm_cloth((0.076, 0.076, 0.076, 0.072, 0.050), 'toile', to=-0.452, ease=0.18, stretch=1.16, seed=13)
    h.sleeve(manche, 'lin_manche', (850, 750), cuff=0.030)
    braie = h.leg_cloth((0.094, 0.092, 0.086, 0.078, 0.050), 'laine', to=-0.710, ease=0.16, stretch=1.12)
    k = braie.row(-0.44)
    h.pieces['tibia_d'] += P.shift(braie.object('braie_bas', 'laine_braie', 520, rows=(k, len(braie.P) - 1)) + braie.hem('braie_revers', 'laine_braie', 'low', 0.012, 0.03), (0, -KN, 0))
    bag = L.Kitbag()                                                        # chevilles ficelées : pas une abeille n'entre
    for y in (-0.262, -0.270, -0.278):
        i = braie.row(KN + y)
        ring = braie.P[i][::3] + [0, -KN, 0]
        c = ring.mean(0)
        K.closed_tube(bag, 'corde', c + (ring - c) * 0.985 + L.unit((ring - c) * [1, 0, 1]) * 0.0012, 0.0036, 5, ref=K.CORD)
    h.add('tibia_d', bag, 'liens')
    C.shoe(h, 'cuir_soulier', 'soulier', 0.110, (900, 420))

    env = h.envelope([robe])
    collet = D.mantle(h, env, top=1.520, low=1.225, fabric='toile', side=0.56, front=0.92, back=0.96, flare=0.035, seed=92, lift=0.008)
    D.sheet(h, collet, 'lin_capuche_bas', 'torse', 1500, 'collet', hem=0.012, thick=0.004)
    env = h.envelope([robe, collet])
    h.rope_belt(h.envelope([robe]), 0.985, 0.0064, turns=2, knot=-0.35, ends=(0.26, 0.20), seed=5)
    gloves(h, h.envelope([robe]), 0.985, 0.62)

    # masque d'osier relevé sur le front
    bag = L.Kitbag()
    n = L.unit(np.array([0.0, 0.88, -0.47]))
    up = L.unit(np.array([0.0, 0.47, 0.88]))
    R.mask(bag, hd.at(0, 118, 34), n, up, half=(0.086, 0.104), deep=0.044)
    for s in (-1, 1):                                                        # ses cordons, noués derrière
        p = hd.at(0, 118, 34) + np.array([s * 0.084, 0, 0])
        K.rope(bag, 'corde', [p, vol.cast(hd.at(s * 130, 60, -30), hd.at(0, 60, -30) - hd.at(s * 130, 60, -30)) + [s * 0.003, 0, 0], hd.at(s * 40, 30, -128)], 0.0024, 10, 5)
    h.add('tete', bag, 'masque', 60, sheets=('osier_masque',))

    # la ruche de paille, sur le dos
    bag = L.Kitbag()
    dos = env.back(0.0, 1.17)
    base, haut = np.array([0.0, 1.030, float(dos[2]) + 0.152]), L.unit(np.array([0.0, 1.0, -0.07]))
    R.skep(bag, base, haut, 0.142, 0.250, (0, 0, 1))
    rnd = np.random.default_rng(7)
    for k in range(9):                                                       # quelques abeilles à l'entrée
        a, y = rnd.uniform(-0.55, 0.55), rnd.uniform(0.02, 0.17)
        d = np.array([math.sin(a), 0, math.cos(a)])
        R.bee(bag, base + haut * y + d * 0.142 * (1.02 if y < 0.12 else 0.96), d, (rnd.normal(0, 0.6), 1, 0))
    O.lathe(bag, 'bois_plateau', base - haut * 0.020, haut, [(0.0005, 0.0), (0.150, 0.0), (0.153, 0.004), (0.153, 0.016), (0.150, 0.020), (0.0005, 0.020)], 22, (0, 0, 1))
    h.add('torse', bag, 'ruche', 50)
    bag = L.Kitbag()
    for s in (-1, 1):
        x = s * 0.108
        way = [base + haut * 0.205 + [x * 0.9, 0, -0.085], env.top(x, 0.045), env.top(x * 0.98, -0.045), env.front(x * 0.95, 1.330), env.front(x * 1.02, 1.200), env.around(1.095, s * 1.20), env.around(1.060, s * 2.15), base + haut * 0.010 + [s * 0.125, 0, -0.075]]
        K.strap(bag, 'cuir_bretelle', env, np.array([v for v in way if v is not None]), 0.026, 0.0045, 0.003, 52, smooth=4)
    h.add('torse', bag, 'bretelles', 50)

    R.smoker(h, 'objet')
    bag = L.Kitbag()                                                        # rayon de miel dans son cadre de bois
    c = np.array([0.0, 0.0, -0.088])
    R.comb(bag, c, (-1, 0, 0), (0, 0, -1), half=(0.062, 0.056), thick=0.021)
    L.tube(bag, 'bois_cadre', [c + [0, -0.082, -0.054], c + [0, 0, -0.056], c + [0, 0.082, -0.054]], [0.0085, 0.0095, 0.0085], 6, n=6)
    L.tube(bag, 'bois_cadre', [c + [0, 0, 0.030], c + [0, 0, 0.065], [0, 0, 0.0], [0, 0, 0.048]], [0.0095, 0.0120, 0.0130, 0.0115], 8, n=12)
    for y, z, w in ((0.022, -0.012, (0, 0.6, -1)), (-0.028, 0.012, (0, -1, -0.4)), (0.006, 0.034, (0, 0.3, 1))):
        R.bee(bag, c + [-0.0115, y, z], (-1, 0, 0), w)
    h.add('objet_g', bag, 'rayon', 60)
    bag = L.Kitbag()                                                        # deux sur l'épaule, une sur la capuche
    for p, w in ((env.top(0.150, -0.02), (0.4, 0, -1)), (env.top(-0.165, 0.01), (1, 0, 0.3))):
        R.bee(bag, p, env.normal([p])[0], w)
    h.add('torse', bag, 'abeilles', 60)

    # peinture
    ecru, ocre = (160, 148, 122), (156, 112, 54)

    def robe_(t):
        c, hh = Mt.cloth(t, ecru, (140, 128, 104), 'toile', 0.0030, wear=0.5, dirt=0.65, dirt_at=Mt.low(0.30, 0.62), seed=91)
        s1 = robe.hem_at(t, 0.052)
        c, hh = Mt.embroidery(t, c, hh, s1, 0.052, 'alveoles', ocre, None, wide=robe.wide, cell=0.050, edge=ocre)
        x = (t.V + robe.wide / 2) % robe.wide - robe.wide / 2
        front = L.step(0.0022, 0.0010, np.abs(x)) * L.step(1.02, 1.04, t.P[:, 1])
        return L.mix(c, np.asarray(ecru, F) * 0.45, front * 0.8), hh - 0.0010 * front
    h.recipes['lin_robe'] = robe_

    def manche_(t):
        c, hh = Mt.cloth(t, ecru, (140, 128, 104), 'toile', 0.0030, wear=0.5, dirt=0.35, seed=92)
        return Mt.embroidery(t, c, hh, float(manche.S[-1].mean()) - 0.048, 0.034, 'alveoles', ocre, None, wide=manche.wide, cell=0.033, edge=ocre)
    h.recipes['lin_manche'] = manche_
    coords = Q.cloth_coords(hd)
    h.recipes['lin_capuche'] = lambda t: Mt.cloth(Q.with_coords(t, *coords(t)), (150, 136, 108), (130, 116, 92), 'toile', 0.0030, wear=0.5, dirt=0.3, seed=93)
    h.recipes['lin_capuche_bas'] = lambda t: Mt.embroidery(t, *Mt.cloth(t, (150, 136, 108), (130, 116, 92), 'toile', 0.0030, wear=0.5, dirt=0.3, seed=93), collet.hem_at(t, 0.026), 0.026, 'alveoles', ocre, None, wide=collet.wide, cell=0.025)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (88, 78, 64), (72, 64, 54), 'serge', 0.0032, dirt=0.6, dirt_at=lambda P: np.full(len(P), 0.4, F), wear=0.6, seed=94)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (52, 38, 28), (108, 80, 54), 7, mud=0.6, ground=C.GROUND)
    h.recipes['cuir_gant'] = lambda t: M.leather(t, (92, 66, 40), (168, 130, 84), 0.0, seed=18)
    h.recipes['cuir_bretelle'] = lambda t: M.leather(t, (64, 44, 28), (128, 92, 58), 0.026, seed=19)
    h.recipes['paille_ruche'] = R.skep_paint(base, haut, (0, 0, 1), 0.142, 0.250)
    h.dense['paille_ruche'] = 1.0
    h.recipes['bois_plateau'] = lambda t: M.timber(t, (84, 58, 36), (152, 112, 70), 5, axis=0, rings=70, crack=0.7)
    h.recipes['bois_cadre'] = lambda t: M.timber(t, (110, 78, 46), (182, 138, 88), 6, axis=1, rings=110, crack=0.4)
    h.cord_swatch('corde')
    R.paints(h)
    R.honey_paints(h)
    import taverne as V3
    h.recipes['lueur_braise'] = V3.glow()
    main_d, coude_d = [0.400, 0.905, -0.185], [0.70, -0.15, 0.95]
    h.pose.update({'mains': [[-0.205, 1.130, -0.305], main_d], 'coudes': [[-0.70, -0.60, 0.75], coude_d], 'poing': B.grip(main_d, coude_d, 90), 'arme': [0.0, 0.0, -1.0], 'arme_haut': [0, 1, 0],
                   'chest': [-0.06, 0.04, 0.0], 'head': [0.02, 0.10, 0.02], 'pieds': [[-0.140, 0, -0.08], [0.150, 0, 0.06]], 'pointes': [[0, 0.16, 0], [0, -0.26, 0]]})
    h.finish(out, "L'apiculteur", "Il ne craint pas les piqûres : ruche de paille sur le dos, masque d'osier relevé, pot à fumée et rayon de miel.", tete=(0.0, 1.655, -0.02), rayon=0.232)


if __name__ == '__main__':
    B.main(4, 'fermier', {1: semeur, 2: maraichere, 3: apiculteur})
