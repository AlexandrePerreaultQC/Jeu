"""PNJ 7, le colporteur : trois nouveaux choix.
7.1 L'oiseleur, 7.2 La rétameuse, 7.3 L'herboriste ambulant."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import colportage as CP
import drapes as D
import metiers as J
import objets as O
import recolte as R
import visage as V
from pnj_05 import out_at


# --- 7.1 -----------------------------------------------------------------------------

def oiseleur(draft, out):
    h = B.Habitant('07-colporteur-1', {'muscle': -0.05, 'fat': -0.05, 'shoulders': 2}, {
        'age': 0.50, 'long': 1.06, 'fat': -0.20, 'nose': 1.15, 'nose_long': 6, 'hump': 1.4, 'nose_wide': 0.96, 'smile': 0.80, 'squint': 0.40, 'fold': 0.55, 'bag': 0.35, 'cheekbone': 1.15, 'mouth': 25, 'lip_up': 0.55,
        'brow': 0.7, 'brow_tail': 6, 'chin': 1.5, 'crook': 1.1, 'neck': 0.96}, 'halé', 71, draft)
    hd = h.head
    h.visage(hide=lambda v: hd.local(v)[1] > 62, red=0.6, tired=0.25, spots=0.25, brows=(84, 62, 44), brow_grey=0.25, brow_size=1.15, look=(-0.40, 0.0), eyes=dict(iris=((104, 92, 62), (60, 50, 36), (146, 118, 72)), red=0.12))
    brun = ((74, 54, 40), (118, 92, 66), (160, 130, 96))
    crown = [(6, 86), (30, 88), (56, 83), (74, 67), (84, 40), (88, 13), (89, 0)]
    G = Q.brimmed(h, 'laine_feutre', crown, [(100, -3), (118, -6), (139, -8), (157, -7)], y=45, tilt=-0.10, roll=-0.09, wave=lambda a, p: p * (8 * np.sin(2 * a + 0.3) + 5 * np.sin(3 * a + 1.2)),
                  dent=lambda a, z: -10 * np.exp(-((np.asarray(z) - 84) / 12.0) ** 2) * np.cos(a), turned=lambda a: 0.60 * np.exp(-(np.abs(((a - 1.3 + math.pi) % math.tau) - math.pi) / 0.9) ** 4),
                  under='laine_feutre_dessous', band=('laine_ruban', 17), sides=36, fray=2.5, seed=6, thick=3.2)
    bord = Q.Crown(h, G, len(crown))
    bord.trim(h, 0.004)
    Q.hair(h, 'tete', brun, line=[(-120, -100), (-60, -92), (-10, -56), (14, -14), (34, 30), (60, 60)], thick=6, length=0.062, gap=0.0140, size=0.0100, hat=bord, tuck=6, curl=0.006, sway=0.40, tris=520,
           want=lambda v: bord.above(v) < 0.001, keep=lambda v: bord.above(v) > 0.004)
    Q.beard(h, 'barbe', brun, thick=3.5, long=14, wide=0.80, top=1, length=0.032, curl=0.0035, gap=0.0116, size=0.0080, mustache=1.0, seed=5, tris=440, grey=((146, 130, 106), 0.18))
    bag = L.Kitbag()                                                        # les plumes du ruban
    for a, way, up, ln, wd, mat, var in ((-0.62, (-0.36, 0.80, 0.40), (-0.55, 0.10, -0.85), 0.215, 0.034, 'plume_faisan', 0), (-0.78, (-0.62, 0.72, 0.30), (-0.50, 0.20, -0.85), 0.150, 0.030, 'plume_jaune', 0),
                                         (-0.92, (-0.72, 0.52, 0.42), (-0.45, 0.25, -0.85), 0.165, 0.030, 'plume_geai', 0), (-1.10, (-0.62, 0.40, 0.66), (-0.75, 0.30, -0.55), 0.200, 0.032, 'plume_faisan', 1),
                                         (-1.26, (-0.70, 0.22, 0.70), (-0.80, 0.50, -0.30), 0.125, 0.028, 'plume_rouge', 0)):
        d = np.array([math.sin(a), 0, -math.cos(a)])
        p = hd.at(math.sin(a) * 84, 54, math.cos(a) * 96 - 6) + d * 0.004
        Q.feather(bag, mat, p, way, up, ln, wd, bend=0.6, rows=8, seed=2, variant=var)
    h.add('tete', bag, 'plumes', 70)
    h.hands('poing', 'poing', bar=0.0165, bar_left=0.0050, veins=0.7, dirt=0.2)

    chemise = h.wear(1.500, 1.05, neck=E.neckline(-0.020, 0.010), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=161, frames=30, lift=0.004)
    manteau = h.wear(1.486, 0.500, belt=(0.985, 0.024), neck=E.neckline(-0.045, 0.010, point=0.040), fabric='drap', ease=0.13, stretch=1.04, flare=0.130, m=132, seed=162, lift=0.010)
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.022, show=0)
    h.garment(manteau, 'drap_manteau', (1250, 1250), 0.975, 'manteau', hem=0.014, collar=0.012, hem_mat='drap_bord', collar_mat='drap_bord')
    h.tuck(chemise)
    h.tuck(manteau, 0.018, 0.040, 'torse', 'chemise_haut')
    dessous = h.arm_cloth((0.058, 0.056, 0.054, 0.052, 0.040), 'lin', to=-0.466, ease=0.12, stretch=1.10, seed=17)
    h.sleeve(dessous, 'lin_chemise', (0, 340), name='poignet', cuff=0.018, head_rows=dessous.row(-0.405))
    manche = h.arm_cloth((0.076, 0.074, 0.071, 0.068, 0.058), 'drap', to=-0.436, ease=0.14, stretch=1.12, seed=22)
    h.sleeve(manche, 'drap_manche', (700, 650), cuff=0.034, cuff_mat='drap_bord')
    braie = h.leg_cloth((0.092, 0.088, 0.081, 0.074, 0.060), 'laine', to=-0.660, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (460, 500), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.225, (900, 520), loose=0.004, cuff=0.028)
    C.laces(h, f, 'lacet', count=4)

    env = h.envelope([manteau])
    h.belt(env, 0.985, 0.030, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.0})
    h.pouch(env, 0.950, 0.78, 'cuir_bourse', 420, seed=5, scale=0.95)
    collet = D.mantle(h, env, top=1.510, low=1.255, fabric='drap', side=0.50, front=0.90, back=1.0, flare=0.030, seed=163, lift=0.008)
    D.sheet(h, collet, 'drap_collet', 'torse', 650, 'collet', hem=0, thick=0.003, edges='', deep=0.030)
    bag = L.Kitbag()                                                        # collet de plumes, en rangs
    CP.plumage(bag, 'plume_collet', collet, (1.292, 1.338, 1.384, 1.428, 1.468), gap=0.032, length=0.082, width=0.040, lift=0.003, seed=2, variants=4)
    h.add('torse', bag, 'plumes_collet', 70, sheets=('plume_collet',))
    env = h.envelope([manteau, collet])

    bag = L.Kitbag()                                                        # l'appeau, à son cou
    p0 = env.front(0.004, 1.235)
    n0 = env.normal([p0], 0.02)[0].astype(float)
    for s in (-1, 1):
        q = np.array([env.top(s * 0.072, 0.008), env.front(s * 0.066, 1.435), env.front(s * 0.034, 1.335), p0 + n0 * 0.008])
        ln = env.settle(L.spline(q, 26), 0.0085)
        ln[-1] = p0 + n0 * 0.010
        K.rope(bag, 'lacet', ln, 0.0022, 26, 4)
    t0 = L.unit(np.array([0.25, -1.0, 0]) + n0 * 0.1)
    O.lathe(bag, 'bois_appeau', p0 + n0 * 0.012 - t0 * 0.004, t0, [(0.0005, 0.0), (0.0070, 0.001), (0.0095, 0.012), (0.0085, 0.022), (0.0105, 0.034), (0.0118, 0.048), (0.0105, 0.058), (0.0060, 0.0585), (0.0005, 0.050)], 9)
    h.add('torse', bag, 'appeau', 60)

    # les cages : deux empilées sur les crochets, un ballot d'étoffe dessus, deux petites pendues à la perche
    q = CP.Pack(env, low=0.985, gap=0.020)
    bag = L.Kitbag()
    CP.crochets(bag, q, wide=0.150, tall=0.655, shelf=0.265, bars=(0.05, 0.27, 0.475), seed=3)
    O.stick(bag, 'bois_crochet', [q(-0.315, 0.640, 0.022), q(-0.15, 0.652, 0.012), q(0.02, 0.655, 0.008), q(0.16, 0.650, 0.012), q(0.310, 0.632, 0.024)], 0.0090, 0.0078, knots=5, sides=6, seed=8, n=12)
    for s in (-1, 1):
        CP.lash(bag, 'corde', q(s * 0.140, 0.651, 0.010), q.x, 0.0160)
    h.add('torse', bag, 'crochets', 50)
    CP.straps(h, env, q, high=0.375, x=0.112, side=0.138)
    bag = L.Kitbag()
    y, birds = 0.024, []
    for r, tall, z, tr, kinds in ((0.136, 0.245, 0.150, 0.0, (('bouvreuil', -0.055, 2.6), ('mesange', 0.050, 3.5))), (0.110, 0.200, 0.142, 0.2, (('chardonneret', 0.012, 2.8),))):
        perch, top = CP.cage(bag, q(0.0, y, z), q.up, r, tall, rods=16 if r > 0.12 else 14, turn=tr, squash=0.96)
        for kind, x, a in kinds:
            birds.append((kind, perch + q.x * x, (math.sin(a), 0.0, -math.cos(a)), 0.128))
        for s in (-1, 1):                                                   # chaque cage tient au montant par un lien
            K.rope(bag, 'corde', [q(s * 0.146, y + tall * 0.50, 0.0), q(s * r * 0.98, y + tall * 0.44, z - r * 0.30)], 0.0026, 5, 4)
        y += tall + 0.020
    CP.bundle(bag, 'toile_ballot', q(-0.150, y + 0.052, 0.078), q(0.152, y + 0.050, 0.082), 0.044, up=q.up)
    for s, kind, drop, a in ((-1, 'serin', 0.030, 0.5), (1, 'mesange_2', 0.052, -0.4)):
        p = q(s * 0.268, 0.640, 0.020)
        tall = 0.128
        perch, _ = CP.cage(bag, p - [0, drop + 0.036 + tall, 0], (0, 1, 0), 0.057, tall, rods=10, dome=0.46, gauge=0.0020, fine=0.55, turn=0.3 * s)
        K.rope(bag, 'corde', [p + [0, 0.008, 0.008], p + [0, 0.0, 0.012], p - [0, drop * 0.6, 0.002], p - [0, drop + 0.004, 0]], 0.0024, 7, 4)
        CP.lash(bag, 'corde', p, q.x, 0.0118, 2, 0.0036)
        birds.append((kind, perch, (math.sin(a), 0.0, -math.cos(a)), 0.100))
    h.add('torse', bag, 'cages', 50)
    for i, (kind, p, way, size) in enumerate(birds):
        CP.bird(h, 'torse', kind, p, way, kind.split('_')[0], size=size, tris=190, look=(0.5, -0.4, 0.3, 0.6, -0.5)[i], seed=3 + i)

    CP.bird(h, 'objet', 'rouge_gorge', (0.014, 0.041, -0.024), (-0.80, 0, -0.60), 'rouge_gorge', size=0.150, tris=320, look=-0.15, seed=9)
    bag = L.Kitbag()                                                        # petite cage portée par son anneau
    perch, _ = CP.cage(bag, (-0.205, 0.0, 0.0), (1, 0, 0), 0.078, 0.165, rods=13, dome=0.46, gauge=0.0021)
    h.add('objet_g', bag, 'cage', 50)
    CP.bird(h, 'objet_g', 'serin_petit', perch, (0.0, -0.75, -0.66), 'serin', up=(1, 0, 0), size=0.112, tris=210, look=0.4, seed=6)

    # peinture
    CP.paints(h)
    mousse, terre, creme = (78, 82, 58), (92, 72, 52), (176, 164, 136)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (152, 140, 114), 'toile', 0.0022, wear=0.3, dirt=0.2, seed=161)
    s = {key: manteau.spot(*v) for key, v in {'devant': (0.660, 0.42), 'cote': (0.820, -1.05), 'dos': (0.700, 2.5), 'cote2': (0.640, 1.75), 'dos2': (0.790, -2.5)}.items()}

    def manteau_(t):
        c, hh = Mt.cloth(t, mousse, (62, 66, 48), 'serge', 0.0030, wear=0.5, dirt=0.5, dirt_at=Mt.low(0.50, 0.72), nap=0.4, seed=162)
        for key, ds, dv, col, tr, sd in (('devant', 0.095, 0.085, (118, 92, 58), 0.08, 1), ('cote', 0.110, 0.090, (96, 60, 48), -0.10, 2), ('dos', 0.120, 0.105, (84, 88, 86), 0.05, 3), ('cote2', 0.085, 0.080, (136, 112, 70), 0.12, 4), ('dos2', 0.100, 0.090, (70, 60, 46), -0.06, 5)):
            c, hh = Mt.patch(t, c, hh, *s[key], ds, dv, col, sd, turn=tr, wide=manteau.wide, thread=(190, 176, 140))
        return Mt.seam(t, c, hh, manteau.spot(0.9, 0.0)[1], wide=manteau.wide, stitch=0.0)
    h.recipes['drap_manteau'] = manteau_

    def manche_(t):
        c, hh = Mt.cloth(t, mousse, (62, 66, 48), 'serge', 0.0030, wear=0.5, dirt=0.3, nap=0.4, seed=163)
        s0, v0 = manche.spot(-0.275, 2.6, (0, 0.02))
        return Mt.patch(t, c, hh, s0, v0, 0.090, 0.080, terre, 8, wide=manche.wide, turn=0.1, thread=(190, 176, 140))
    h.recipes['drap_manche'] = manche_
    h.recipes['drap_bord'] = lambda t: Mt.cloth(t, (100, 78, 52), (80, 62, 44), 'serge', 0.0024, wear=0.4, seed=164)
    h.recipes['drap_collet'] = lambda t: Mt.cloth(t, (86, 78, 66), None, 'serge', 0.0030, seed=165)
    h.dense['drap_collet'] = 0.4
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (88, 74, 58), (66, 56, 46), 'serge', 0.0030, wear=0.5, dirt=0.4, dirt_at=Mt.low(-0.66, -0.42), seed=166)
    feutre = lambda t: Mt.cloth(t, (92, 72, 52), (72, 56, 42), 'feutre', 0.0040, wear=0.4, dirt=0.3, nap=0.8, seed=167)
    h.recipes['laine_feutre'] = feutre
    h.recipes['laine_feutre_dessous'] = lambda t: (feutre(t)[0] * F(0.75), np.zeros(len(t), F))
    h.recipes['laine_ruban'] = lambda t: Mt.cloth(t, (112, 48, 40), (90, 38, 34), 'serge', 0.0020, seed=168)
    h.recipes['toile_ballot'] = lambda t: Mt.cloth(t, (182, 168, 138), (156, 142, 112), 'toile', 0.0022, wear=0.2, dirt=0.3, seed=169, pattern=Mt.stripes((124, 46, 38), 0.044, 0.44, axis='S'))
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (54, 38, 28), (112, 80, 54), 4, mud=0.35, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (56, 38, 26), (116, 80, 50), 0.030, stitch=0.011, seed=9)
    h.recipes['cuir_bretelle'] = lambda t: Mt.leather(t, (66, 44, 30), (132, 92, 58), 0.026, stitch=0.0, seed=10)
    h.recipes['cuir_bourse'] = lambda t: Mt.leather(t, (76, 52, 34), (146, 104, 66), 0.0, seed=11)
    h.recipes['metal_boucle'] = lambda t: Mt.metal(t, (96, 74, 42), (188, 152, 92), 5)
    h.recipes['bois_appeau'] = lambda t: M.timber(t, (98, 62, 38), (168, 118, 76), 5, axis=1, rings=170, crack=0.1)
    h.cord_swatch('lacet', (60, 44, 32), (128, 98, 66))
    h.swatches['plume_faisan'] = Q.feather_swatch((92, 58, 34), (166, 118, 70), bars=6.0, bar=(44, 32, 26))
    h.swatches['plume_jaune'] = Q.feather_swatch((178, 132, 44), (224, 178, 70), bars=0.0)
    h.swatches['plume_geai'] = Q.feather_swatch((62, 90, 112), (104, 134, 150), bars=9.0, bar=(28, 32, 40))
    h.swatches['plume_rouge'] = Q.feather_swatch((112, 40, 34), (168, 68, 50), bars=0.0)
    h.swatches['plume_collet'] = CP.collar_swatch()
    main_d, coude_d = [0.300, 1.230, -0.350], [0.85, -0.75, 0.35]
    poing = B.grip(main_d, coude_d, 6)
    h.pose.update({'mains': [[-0.400, 0.900, -0.110], main_d], 'coudes': [[-0.95, 0.05, 0.50], coude_d], 'poing': poing, 'arme': poing, 'arme_haut': [0, 1.0, 0],
                   'chest': [-0.05, 0.04, 0.0], 'head': [0.05, -0.22, 0.05], 'pieds': [[-0.130, 0, 0.05], [0.140, 0, -0.06]], 'pointes': [[0, 0.26, 0], [0, -0.22, 0]]})
    h.finish(out, "L'oiseleur", "Il vend le chant du matin. Cages d'osier empilées sur le dos, collet de plumes, appeau au cou et rouge-gorge apprivoisé.", tete=(0.0, 1.690, -0.02), rayon=0.262)


# --- 7.2 -----------------------------------------------------------------------------

def retameuse(draft, out):
    h = B.Habitant('07-colporteur-2', {'sex': 'f', 'muscle': 0.45, 'fat': 0.10, 'shoulders': 5}, {
        **V.FEMME, 'age': 0.42, 'nose': 0.98, 'nose_wide': 1.22, 'smile': 0.90, 'mouth': 25, 'lip_up': 1.10, 'lip_low': 1.12, 'cheekbone': 1.18, 'squint': 0.22, 'fold': 0.35, 'bag': 0.20, 'jawline': 0.35, 'chin': 0.6, 'eye': 1.06}, 'noir', 72, draft)
    hd = h.head
    h.visage(low=1.350, wide=0.110, hide=lambda v: hd.local(v)[1] > 74, red=0.25, tired=0.15, brows=(24, 18, 16), brow_size=1.05, lips=(112, 54, 50), look=(-0.12, 0.0), eyes=dict(iris=((70, 46, 30), (36, 24, 18), (104, 72, 44)), red=0.08))
    suie = hd.pts([(38, -22, 80), (46, -30, 76), (52, -42, 70)])            # une traînée de suie sur la joue
    peau = h.recipes['derme_visage']

    def visage_(t):
        c, hh = peau(t)
        d = np.min([np.linalg.norm(t.P - p.astype(F), axis=1) for p in L.spline(suie, 9)], 0)
        n = L.pmap(lambda p: L.fbm(p, 70, 3, 4), t.P)
        return L.mix(c, (26, 22, 21), L.step(0.0110, 0.0030, d + 0.006 * n) * 0.55), hh
    h.recipes['derme_visage'] = visage_
    noir = ((20, 16, 15), (42, 33, 29), (74, 58, 48))
    foulard = Q.scarf(h, 'lin_turban', front=62, side=22, back=-34, thick=11.0, knot='nuque', seed=8, tails=(0.150, 0.052), folds=9, tris=1800)
    Q.hair(h, 'tete', noir, line=[(-120, -76), (-60, -62), (-10, -16), (14, 22), (30, 48), (60, 72)], thick=5, length=0.030, gap=0.0085, size=0.0065, hat=foulard, tuck=10, curl=0.006, sway=0.6, tris=520, ears=True)
    bag = L.Kitbag()                                                        # anneaux de cuivre
    for s in (-1, 1):
        lobe = hd.field.cast(hd.at(s * 130, -33, -7), hd.at(0, 0, 0) - hd.at(s * 100, 0, 0))
        lobe = hd.at(s * 78, -33, -7) if lobe is None else lobe
        c = lobe + [s * 0.003, -0.019, 0]
        K.closed_tube(bag, 'metal_cuivre', [c + [0, math.cos(a) * 0.019, math.sin(a) * 0.019] for a in np.linspace(0, math.tau, 16, endpoint=False)], 0.0021, 5, (1, 0, 0))
    h.add('tete', bag, 'anneaux', 70)

    def noircie(t, c, hh):                                                  # la suie reste aux doigts
        n = Mt.noise(t, 60, 3, 8)
        return L.mix(c, (26, 22, 21), np.clip(L.step(0.020, 0.060, t.P[:, 0] + 0.012 * n) * 0.6 + L.step(0.2, 0.6, n) * 0.25, 0, 0.7)), hh
    h.hands('poing', 'poing', bar=0.0105, bar_left=0.0120, stain=noircie)

    chemise = h.wear(1.490, 1.05, neck=E.neckline(-0.050, 0.004), fabric='lin', ease=0.09, stretch=1.03, flare=0.02, m=108, seed=171, frames=32, lift=0.004)
    robe = h.wear(1.462, 0.400, belt=(1.000, 0.024), neck=E.neckline(-0.095, -0.012, sharp=1.2), fabric='laine', ease=0.11, stretch=1.04, flare=0.165, m=132, seed=172, lift=0.009)
    h.garment(chemise, 'lin_chemise', (1000, 0), name='chemise', collar=0.014, show=0, deep=1.200)
    h.garment(robe, 'laine_robe', (1400, 1900), 0.990, 'robe', hem=0.013, collar=0.010, hem_mat='laine_ourlet', collar_mat='laine_ourlet', plug=False)
    epaules = lambda v: np.minimum(np.abs(v[:, 0]) - 0.140, v[:, 1] - 1.235)   # vues par les emmanchures du gilet
    h.tuck(chemise)
    h.beneath(robe, 'torse', 'chemise', keep=epaules)
    h.tuck(robe, 0.018, 0.040, 'torse', 'chemise_haut', keep=epaules)
    D.bare(h, 'torse', 'robe', lambda v: np.maximum(0.155 - np.abs(v[:, 0]), 1.290 - v[:, 1]))
    manche = h.arm_cloth((0.074, 0.078, 0.080, 0.076), 'lin', to=-0.235, ease=0.16, stretch=1.14, seed=23)
    h.sleeve(manche, 'lin_chemise', (900, 0), cuff=0.030, inside=0.05)
    h.forearms(tris=650, upper=-0.19)
    braie = h.leg_cloth((0.088, 0.084, 0.076, 0.070, 0.060), 'laine', to=-0.600, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (300, 420), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.250, (880, 560), width=0.94, long=0.95, loose=0.004, cuff=0.032, heel=0.006)
    C.laces(h, f, 'lacet', count=4)

    env = h.envelope([chemise, robe])
    ouvert = lambda y: 0.36 + 0.24 * np.clip((1.12 - y) / 0.30, 0, 1) + 0.34 * np.clip((y - 1.30) / 0.18, 0, 1)
    gilet = D.vest(h, env, top=1.478, low=0.830, gap=ouvert, fabric='cuir', seed=173, lift=0.011, flare=0.045)
    D.sheet(h, gilet, 'cuir_gilet', 'torse', 1500, 'gilet', hem=0.009, thick=0.005, hem_mat='cuir_passepoil', lining='cuir_doublure')
    env2 = h.envelope([chemise, robe, gilet])
    bag = L.Kitbag()
    for ring, a in h.armholes(gilet, 'gilet'):
        K.closed_tube(bag, 'cuir_passepoil', ring, 0.0052, 5, tuple(a))
    for s, col in ((-1, 0), (1, -1)):                                       # clous de cuivre au bord
        for i in np.linspace(gilet.row(1.42), gilet.row(0.87), 9).astype(int):
            j = 3 if col == 0 else -4
            K.dome(bag, 'metal_cuivre', gilet.P[i, j] + gilet.N[i, j] * 0.002, gilet.N[i, j], 0.0060, 0.55, 7, 2)
    h.add('torse', bag, 'clous', 60)
    h.belt(env, 1.000, 0.034, 'cuir_ceinture', buckle={'mat': 'metal_laiton', 'x': 0.0})
    h.beneath(gilet, 'torse', 'ceinture', gap=0.004)
    bag = L.Kitbag()                                                        # à la ceinture : marteau, cisaille, fil de laiton
    n, s = out_at(0.52)
    p = env.around(0.985, 0.52) + n * 0.016
    L.tube(bag, 'bois_manche', [p + [0, 0.052, 0] + n * 0.004, p - [0, 0.080, 0], p - [0, 0.165, 0] + n * 0.010], [0.0085, 0.0090, 0.0110], 7, n=6)
    J.section(bag, 'metal_fer', [p + [0, 0.056, 0] + n * 0.004 - s * 0.048, p + [0, 0.058, 0] + n * 0.004 - s * 0.020, p + [0, 0.058, 0] + n * 0.004 + s * 0.018, p + [0, 0.058, 0] + n * 0.004 + s * 0.030, p + [0, 0.058, 0] + n * 0.004 + s * 0.046], [0.0020, 0.0110, 0.0125, 0.0120, 0.0125], [0.0100, 0.0110, 0.0125, 0.0120, 0.0125], (0, 1, 0), 8, power=3.0)
    n, s = out_at(-0.55)
    c = env.around(0.930, -0.55) + n * 0.022
    for j in range(4):
        K.closed_tube(bag, 'metal_laiton', [c + (s * math.cos(a) + np.array([0, 1.0, 0]) * math.sin(a)) * (0.040 - 0.0022 * j) + n * (0.0030 * (j % 2)) for a in np.linspace(0, math.tau, 16, endpoint=False)], 0.0021, 4, tuple(n))
    K.rope(bag, 'corde', [c + [0, 0.062, 0] - n * 0.008, c + [0, 0.040, 0] + n * 0.008, c + [0, 0.030, 0] - n * 0.004], 0.0026, 6, 4)
    h.add('bas', bag, 'outils', 60)

    # le chaudron, la bouilloire, les poêles et les louches
    q = CP.Pack(env2, low=0.985, gap=0.020)
    bag = L.Kitbag()
    CP.crochets(bag, q, wide=0.152, tall=0.60, shelf=0.270, bars=(0.05, 0.27, 0.50), seed=5)
    CP.cauldron(bag, q(0, 0.052, 0.165), q.up, 0.150, 0.205, side=(1, 0, 0))
    CP.kettle(bag, q(-0.020, 0.262, 0.150), q.up, (0.75, 0, 0.66), 0.084)
    CP.pan(bag, q(0.182, 0.215, 0.075), (0.93, 0, 0.36), (0, 1, 0.05), r=0.100, deep=0.036, long=0.215)
    CP.pan(bag, q(-0.182, 0.250, 0.070), (-0.93, 0, 0.36), (0, 1, 0.05), r=0.082, deep=0.040, long=0.190)
    CP.pan(bag, q(-0.212, 0.115, 0.125), (-0.90, 0, 0.44), (0, 1, 0.10), r=0.064, deep=0.032, long=0.170)
    for x, ln, r in ((0.095, 0.235, 0.030), (0.052, 0.200, 0.026), (-0.100, 0.215, 0.028)):
        CP.ladle(bag, q(x, 0.512, 0.018), -q.up, q.out, ln, r)
    for s, hang in ((1, q(0.182, 0.500, 0.075)), (-1, q(-0.182, 0.505, 0.070))):                    # les poêles pendent au barreau
        K.rope(bag, 'corde', [q(s * 0.158, 0.508, -0.004), q(s * 0.170, 0.514, 0.030), hang + q.up * 0.004 + q.x * s * 0.010, hang - q.up * 0.004, q(s * 0.160, 0.492, 0.028), q(s * 0.156, 0.490, -0.004)], 0.0032, 12, 4)
    K.rope(bag, 'corde', [q(-0.150, 0.180, 0.0), q(-0.140, 0.190, 0.170), q(0.0, 0.196, 0.330), q(0.140, 0.190, 0.170), q(0.150, 0.180, 0.0)], 0.0046, 26, 6)
    h.add('torse', bag, 'chaudrons', 50)
    CP.straps(h, env2, q, high=0.375, x=0.108, side=0.138)

    bag = L.Kitbag()                                                        # la casserole qu'elle vient de rétamer
    CP.pan(bag, (0, -0.030, -0.215), (0, -1, 0), (0, 0, 1), r=0.104, deep=0.052, long=0.190)
    h.add('objet', bag, 'casserole', 50)

    # peinture
    CP.paints(h)
    brique, ocre, encre = (112, 60, 42), (186, 142, 74), (52, 54, 56)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, (178, 160, 124), (152, 136, 104), 'toile', 0.0022, wear=0.3, dirt=0.3, seed=171)

    def robe_(t):
        c, hh = Mt.cloth(t, brique, (90, 48, 36), 'serge', 0.0028, wear=0.4, dirt=0.5, dirt_at=Mt.low(0.40, 0.62), nap=0.4, seed=172)
        for up, wide, motif in ((0.060, 0.044, 'losanges'), (0.106, 0.022, 'chevrons')):
            c, hh = Mt.embroidery(t, c, hh, robe.hem_at(t, up), wide, motif, ocre, None, wide=robe.wide, cell=0.046 if motif == 'losanges' else 0.022, edge=ocre)
        return c, hh
    h.recipes['laine_robe'] = robe_
    h.recipes['laine_ourlet'] = lambda t: Mt.cloth(t, (146, 108, 58), (118, 88, 50), 'serge', 0.0022, seed=174)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, encre, (42, 44, 46), 'serge', 0.0028, wear=0.5, dirt=0.3, seed=175)
    coords = Q.cloth_coords(hd)
    turban = lambda t: Mt.cloth(t, (178, 122, 48), (146, 98, 42), 'toile', 0.0022, wear=0.1, seed=176, pattern=Mt.several(Mt.stripes((112, 52, 40), 0.052, 0.30), Mt.stripes((58, 74, 76), 0.052, 0.10, 0.5)) if hasattr(Mt, 'several') else None)
    h.recipes['lin_turban'] = lambda t: Q.painted(coords, turban)(t)
    h.recipes['cuir_gilet'] = CP.soot(lambda t: Mt.leather(t, (62, 46, 36), (122, 92, 66), 0.0, seed=12, creases=0.5), 0.30, 6, 7.0)
    h.recipes['cuir_doublure'] = lambda t: Mt.leather(t, (70, 54, 42), (112, 90, 70), 0.0, seed=13)
    h.dense['cuir_doublure'] = 0.35
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (42, 32, 26), (84, 62, 46), 0.0, seed=14)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (44, 34, 30), (96, 74, 58), 4, mud=0.30, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (48, 36, 28), (106, 78, 54), 0.034, stitch=0.011, seed=9)
    h.recipes['cuir_bretelle'] = lambda t: Mt.leather(t, (60, 44, 34), (124, 92, 62), 0.026, stitch=0.0, seed=10)
    h.recipes['metal_laiton'] = lambda t: Mt.metal(t, (112, 82, 40), (222, 178, 100), 5)
    h.recipes['bois_manche'] = lambda t: M.timber(t, (96, 64, 42), (166, 122, 80), 5, axis=1, rings=120, crack=0.2)
    h.cord_swatch('lacet', (52, 40, 32), (120, 94, 66))
    main_d, coude_d = [0.440, 1.265, -0.270], [0.85, -0.80, 0.25]
    arme = L.unit(np.array([0.10, 0.985, -0.14])).tolist()
    h.pose.update({'mains': [[-0.150, 1.205, -0.182], main_d], 'coudes': [[-0.80, -0.75, 0.45], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [-0.42, 0.10, -0.90],
                   'chest': [-0.06, 0.03, 0.0], 'head': [0.05, 0.06, -0.04], 'pieds': [[-0.135, 0, -0.05], [0.150, 0, 0.05]], 'pointes': [[0, 0.24, 0], [0, -0.30, 0]]})
    h.finish(out, 'La rétameuse', "On l'entend venir de loin : chaudron, poêles et louches tintent sur son dos. Elle répare tout ce qui fuit.", tete=(0.0, 1.665, -0.02), rayon=0.240)


# --- 7.3 -----------------------------------------------------------------------------

def herboriste(draft, out):
    h = B.Habitant('07-colporteur-3', {'muscle': -0.15, 'fat': -0.05, 'hunch': 8}, {
        'age': 0.78, 'long': 1.04, 'fat': -0.25, 'nose': 1.10, 'nose_long': 3, 'nose_wide': 1.12, 'hump': 1.0, 'bag': 0.60, 'hood': 0.65, 'fold': 0.60, 'smile': 0.65, 'squint': 0.35, 'brow': 1.0, 'cheekbone': 1.20, 'ear': 1.15,
        'lip_up': 0.5, 'mouth': 24.5}, 'mat', 73, draft)
    hd = h.head
    h.visage(hide=lambda v: hd.local(v)[1] > 70, red=0.55, tired=0.45, spots=0.6, brows=(120, 108, 92), brow_grey=0.85, brow_size=1.55, look=(0.12, 0.02), eyes=dict(iris=((86, 96, 70), (48, 54, 42), (124, 112, 72)), red=0.2))
    blanc = ((104, 94, 80), (156, 144, 124), (196, 184, 160))
    bonnet = Q.beanie(h, 'laine_bonnet', front=50, side=20, back=-26, tall=50, slouch=34, roll=16, tris=1200, roll_mat='laine_bonnet_bord', folds=8)
    Q.hair(h, 'tete', blanc, line=[(-120, -96), (-60, -84), (-10, -46), (14, -10), (30, 44), (60, 70)], thick=6, length=0.056, gap=0.0135, size=0.0095, hat=bonnet, tuck=8, curl=0.005, sway=0.35, tris=440, want=lambda v: hd.local(v)[1] < 26)
    Q.beard(h, 'barbe', blanc, thick=8, long=58, wide=1.05, top=3, length=0.054, curl=0.0040, gap=0.0152, size=0.0118, seed=7, mustache=1.45, tris=800, fork=0.35)
    bag = L.Kitbag()                                                        # brins cueillis en chemin, glissés dans le bord
    for a, kind, ln in ((-0.70, 'lavande', 0.085), (-0.95, 'achillee', 0.075), (-1.20, 'sauge', 0.080)):
        d = np.array([math.sin(a), 0, -math.cos(a)])
        CP.herbs(bag, hd.at(math.sin(a) * 88, 46, math.cos(a) * 104 - 6) + d * 0.006, (d[0] * 0.75, 0.85, d[2] * 0.35), kind, ln, 4, 0.008, seed=4)
    h.add('tete', bag, 'brins', 60)
    h.hands('poing', 'tient', bar=0.0125, bar_left=0.0120, spots=0.6)

    robe = h.wear(1.486, 0.225, belt=(0.985, 0.022), neck=E.neckline(-0.040, 0.010), fabric='laine', ease=0.14, stretch=1.05, flare=0.150, m=132, seed=181, lift=0.010, beyond=0.12)
    h.garment(robe, 'laine_robe', (1400, 2000), 0.985, 'robe', hem=0.013, collar=0.012, hem_mat='laine_ourlet', collar_mat='laine_ourlet')
    h.tuck(robe)
    dessous = h.arm_cloth((0.056, 0.054, 0.052, 0.050, 0.039), 'lin', to=-0.468, ease=0.10, stretch=1.10, seed=17)
    h.sleeve(dessous, 'lin_dessous', (0, 320), name='poignet', cuff=0.016, head_rows=dessous.row(-0.395))
    manche = h.arm_cloth((0.078, 0.078, 0.080, 0.084, 0.082), 'laine', to=-0.430, ease=0.14, stretch=1.12, seed=24)
    h.sleeve(manche, 'laine_manche', (620, 560), cuff=0.030, cuff_mat='laine_ourlet', lined=0.10)
    h.hose((96, 84, 66), shoe=0.105)
    f = C.shoe(h, 'cuir_soulier', 'soulier', 0.105, (900, 0), width=1.0)
    C.laces(h, f, 'lacet', count=3)

    env = h.envelope([robe])
    pelerine = D.mantle(h, env, top=1.514, low=1.190, side=0.46, front=0.88, back=1.0, flare=0.035, seed=182, fabric='laine')
    D.sheet(h, pelerine, 'laine_pelerine', 'torse', 1200, 'pelerine', hem=0.012, thick=0.005, edges='low', hem_mat='laine_ourlet', deep=0.045)
    env2 = h.envelope([robe, pelerine])
    h.rope_belt(env, 0.985, 0.0068, turns=2, knot=-0.30, ends=(0.24, 0.18), seed=6)
    h.pouch(env, 0.950, 0.62, 'cuir_bourse', 400, seed=7, scale=0.95)
    bag = L.Kitbag()                                                        # mortier dans son filet, serpe
    n, s = out_at(-0.92)
    p = env.around(0.985, -0.92) + n * 0.046
    CP.mortar(bag, p - [0, 0.150, 0], (0, 1, 0), s * 0.6 + n * 0.3, 0.040, 0.066)
    for a in np.linspace(0, math.tau, 4, endpoint=False):
        d = s * math.cos(a) + n * math.sin(a)
        K.rope(bag, 'corde', [p - [0, 0.152, 0] + d * 0.026, p - [0, 0.105, 0] + d * 0.044, p - [0, 0.060, 0] + d * 0.030, p - n * 0.030], 0.0021, 8, 4)
    n, s = out_at(1.18)
    p = env.around(0.985, 1.18) + n * 0.014
    L.tube(bag, 'bois_manche', [p + [0, 0.045, 0], p - [0, 0.020, 0], p - [0, 0.075, 0]], [0.0085, 0.0095, 0.0110], 7)
    J.section(bag, 'metal_fer', [p + [0, 0.040, 0], p + [0, 0.075, 0] + s * 0.006, p + [0, 0.108, 0] + s * 0.030, p + [0, 0.112, 0] + s * 0.064, p + [0, 0.092, 0] + s * 0.092], [0.0060, 0.0095, 0.0110, 0.0085, 0.0010], [0.0022, 0.0020, 0.0018, 0.0014, 0.0006], n, 6)
    h.add('bas', bag, 'mortier', 60)

    # deux nattes au bout de la barbe, serrées par des anneaux
    menton = hd.at(0, -150, 70)
    for sgn in (-1, 1):
        pts = [hd.at(sgn * 14, -138, 74), hd.at(sgn * 19, -168, 74)]
        for y in np.linspace(float(menton[1]) - 0.045, 1.150, 6):
            c = env2.front(sgn * (0.030 + 0.016 * (menton[1] - y)), y)
            pts.append(c + [0, 0, -0.0155])
        pts = L.spline(np.array(pts), 30)
        Q.braid(h, 'torse', 'natte_%s' % ('d' if sgn > 0 else 'g'), pts, 0.0130, 7.5, blanc, taper=0.70, up=(0, 0, -1), tris=470)
        Q.braid_end(h, 'torse', pts[-1], (0, -1.0, -0.05), tie='metal_laiton', mat='poil_bout', size=0.80, name='bout_natte', colors=blanc)

    # l'armoire à tiroirs, ses fioles et ses bouquets
    q = CP.Pack(env2, low=0.985, gap=0.018)
    bag = L.Kitbag()
    CP.crochets(bag, q, wide=0.142, tall=0.56, shelf=0.200, bars=(0.05, 0.27, 0.48), seed=7)
    places = CP.cabinet(bag, q, wide=0.168, tall=0.400, deep=0.140, cols=3, rows=4, y0=0.022, z0=0.016)
    for sgn in (-1, 1):                                                     # fioles rangées sur les côtés, dans des boucles de cuir
        for i, (y, z) in enumerate(((0.075, 0.050), (0.075, 0.110), (0.215, 0.052), (0.215, 0.112))):
            CP.vial(bag, q(sgn * 0.186, y, z), q.up, 0.0165, 0.082, 'verre_fiole_%d' % ((i + (sgn > 0) * 2) % 4))
        for y in (0.100, 0.240):
            K.closed_tube(bag, 'cuir_bretelle', [q(sgn * (0.186 + 0.0195 * math.cos(a)), y, 0.081 + 0.052 * math.sin(a)) for a in np.linspace(0, math.tau, 11, endpoint=False)], 0.0045, 3, tuple(q.up))
        CP.box(bag, 'bois_armoire', q(sgn * 0.186, 0.068, 0.081), (0.021, 0.005, 0.058), (q.x, q.up, q.out))
        CP.box(bag, 'bois_armoire', q(sgn * 0.186, 0.208, 0.081), (0.021, 0.005, 0.058), (q.x, q.up, q.out))
    # au-dessus : une perche où sèchent les bouquets
    for sgn in (-1, 1):
        L.tube(bag, 'bois_crochet', [q(sgn * 0.128, 0.415, 0.090), q(sgn * 0.132, 0.560, 0.096), q(sgn * 0.128, 0.690, 0.104)], [0.0085, 0.0080, 0.0075], 6, n=5)
    L.tube(bag, 'bois_crochet', [q(-0.185, 0.678, 0.104), q(0.0, 0.684, 0.104), q(0.185, 0.678, 0.104)], 0.0080, 6, n=5)
    for i, (x, kind, ln, st) in enumerate(((-0.150, 'lavande', 0.180, 9), (-0.076, 'sauge', 0.170, 8), (0.0, 'achillee', 0.185, 8), (0.076, 'pavot', 0.175, 8), (0.150, 'sauge', 0.165, 7))):
        CP.herbs(bag, q(x, 0.640, 0.104), -q.up, kind, ln, st, 0.022, seed=10 + i)
    h.add('torse', bag, 'armoire', 50)
    CP.straps(h, env2, q, high=0.360, x=0.108, side=0.134)

    # le bâton, sa gourde ; la fiole qu'il propose
    bag = L.Kitbag()
    O.stick(bag, 'bois_baton', [(0.004, 0, -0.62), (-0.006, 0.004, -0.36), (0.004, 0, 0.0), (0, 0.004, 0.50), (0, 0, 1.045)], 0.0150, 0.0115, 7, 8, seed=9, n=24)
    for a in range(3):                                                      # la racine en crosse, au sommet
        b = a / 3 * math.tau + 0.5
        L.tube(bag, 'bois_baton', [(0.004, 0, -0.60), (0.004 + math.cos(b) * 0.018, math.sin(b) * 0.018, -0.645), (0.004 + math.cos(b) * 0.030, math.sin(b) * 0.030, -0.685 - 0.012 * a), (0.004 + math.cos(b + 0.7) * 0.022, math.sin(b + 0.7) * 0.022, -0.722 - 0.010 * a)], [0.0120, 0.0095, 0.0072, 0.0030], 6, n=8)
    K.rope(bag, 'corde', [(0.004, 0.018, -0.560), (0.0, 0.040, -0.540), (0.0, 0.050, -0.500)], 0.0028, 7, 5)
    h.add('objet', bag, 'baton', 60)
    R.gourd(h, 'objet', (0.0, 0.052, -0.470), (0.0, 0.03, -1.0), size=0.82)
    bag = L.Kitbag()
    CP.vial(bag, (0.0, 0.0, 0.034), (0, 0, -1), 0.0205, 0.112, 'verre_offert', neck=0.42, sides=14)
    K.closed_tube(bag, 'corde', [(math.cos(a) * 0.0105, math.sin(a) * 0.0105, -0.0605) for a in np.linspace(0, math.tau, 9, endpoint=False)], 0.0024, 4, (0, 0, 1))
    h.add('objet_g', bag, 'fiole', 60)

    # peinture
    CP.paints(h)
    CP.herb_paints(h)
    R.paints(h)
    olive, rouille, lin = (82, 78, 54), (124, 80, 48), (172, 158, 128)

    def robe_(t):
        c, hh = Mt.cloth(t, olive, (66, 64, 46), 'serge', 0.0030, wear=0.4, dirt=0.5, dirt_at=Mt.low(0.22, 0.46), nap=0.4, seed=181)
        return Mt.embroidery(t, c, hh, robe.hem_at(t, 0.056), 0.040, 'feuilles', (150, 134, 84), None, wide=robe.wide, cell=0.046, edge=(150, 134, 84))
    h.recipes['laine_robe'] = robe_
    h.recipes['laine_manche'] = lambda t: Mt.cloth(t, olive, (66, 64, 46), 'serge', 0.0030, wear=0.4, dirt=0.2, nap=0.4, seed=183)
    h.recipes['laine_ourlet'] = lambda t: Mt.cloth(t, (96, 70, 46), (76, 56, 40), 'serge', 0.0024, wear=0.3, seed=184)
    h.recipes['lin_dessous'] = lambda t: Mt.cloth(t, lin, (146, 134, 108), 'toile', 0.0022, wear=0.2, seed=185)

    def pelerine_(t):
        c, hh = Mt.cloth(t, rouille, (100, 64, 42), 'serge', 0.0030, wear=0.4, dirt=0.2, nap=0.4, seed=186)
        return Mt.embroidery(t, c, hh, pelerine.hem_at(t, 0.040), 0.030, 'noeuds', (176, 146, 92), None, cell=0.040, edge=(176, 146, 92))
    h.recipes['laine_pelerine'] = pelerine_
    coords = Q.cloth_coords(hd)
    tricot = lambda t: Mt.cloth(t, (66, 78, 62), (52, 62, 50), 'maillon', 0.0044, wear=0.4, seed=187)
    h.recipes['laine_bonnet'] = lambda t: Q.painted(coords, tricot)(t)
    h.recipes['laine_bonnet_bord'] = lambda t: Mt.cloth(t, (128, 92, 54), (104, 74, 46), 'maillon', 0.0040, wear=0.3, seed=188)

    def armoire_(t):                                                        # planches debout sur les côtés, couchées ailleurs
        a, ha = M.timber(t, (84, 48, 31), (134, 84, 54), 6, axis=0, rings=60, crack=0.2)
        b, hb = M.timber(t, (84, 48, 31), (134, 84, 54), 7, axis=1, rings=60, crack=0.2)
        on = np.abs(t.N @ q.x.astype(F)) > 0.6
        return np.where(on[:, None], b, a).astype(F), np.where(on, hb, ha).astype(F)
    h.recipes['bois_armoire'] = armoire_
    h.recipes['bois_tiroir'] = CP.drawer_paint(q, places)
    h.dense['bois_tiroir'] = 1.5
    h.recipes['ivoire_bouton'] = lambda t: M.ivory(t, (146, 128, 96), (208, 194, 160), 5)
    for i, col in enumerate(((150, 74, 40), (62, 100, 72), (158, 132, 54), (92, 58, 84))):
        h.recipes['verre_fiole_%d' % i] = CP.glass(col, 0.50 + 0.06 * (i % 2))
        h.dense['verre_fiole_%d' % i] = 0.9
    h.recipes['verre_offert'] = CP.glass((92, 150, 64), 0.52)
    h.dense['verre_offert'] = 1.8
    h.recipes['pierre_mortier'] = lambda t: (L.mix((86, 82, 76), (136, 130, 118), np.clip(0.5 + 0.7 * Mt.noise(t, 90, 4, 6), 0, 1)), (0.0003 * Mt.noise(t, 220, 2, 7)).astype(F))
    h.recipes['bois_pilon'] = h.recipes['bois_manche'] = lambda t: M.timber(t, (104, 74, 48), (172, 130, 86), 5, axis=1, rings=130, crack=0.2)
    h.recipes['bois_baton'] = lambda t: M.timber(t, (70, 50, 36), (134, 100, 68), 7, axis=2, rings=80, crack=0.4)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (58, 42, 32), (118, 86, 60), 4, mud=0.30, ground=C.GROUND)
    h.recipes['cuir_bretelle'] = lambda t: Mt.leather(t, (62, 42, 30), (126, 88, 58), 0.026, stitch=0.0, seed=10)
    h.recipes['cuir_bourse'] = lambda t: Mt.leather(t, (72, 48, 32), (140, 98, 64), 0.0, seed=11)
    h.recipes['metal_laiton'] = lambda t: Mt.metal(t, (112, 82, 40), (214, 170, 96), 5)
    h.cord_swatch('lacet', (60, 44, 32), (128, 98, 66))
    h.pose.update({'mains': [[-0.200, 1.125, -0.318], [0.430, 1.045, -0.265]], 'coudes': [[-0.66, -0.50, 0.75], [0.55, -0.25, 1.0]], 'poing': [0.03, 0.995, -0.07], 'arme': [0.03, 0.995, -0.07], 'arme_haut': [0.55, 0.02, -0.80],
                   'chest': [-0.10, 0.0, 0.0], 'head': [0.10, 0.10, -0.05], 'pieds': [[-0.120, 0, -0.05], [0.130, 0, 0.05]], 'pointes': [[0, 0.24, 0], [0, -0.24, 0]]})
    h.finish(out, "L'herboriste ambulant", 'Un remède pour chaque mal, un prix pour chaque bourse. Armoire à tiroirs sur le dos, bouquets séchés, fioles, serpe et mortier.', tete=(0.0, 1.690, -0.03), rayon=0.262)


if __name__ == '__main__':
    B.main(7, 'colporteur', {1: oiseleur, 2: retameuse, 3: herboriste})
