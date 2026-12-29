"""PNJ 10, le soldat : trois nouveaux choix.
10.1 La sentinelle de la haute ville, 10.2 La capitaine au manteau bleu, 10.3 L'arbalétrier du rempart."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import arsenal as W
import chaussures as C
import coiffes as Q
import drapes as D
import visage as V
from pnj_01 import crete
from pnj_05 import out_at
from pnj_06 import chain

INDIGO, NUIT, CREME = (38, 50, 72), (28, 37, 54), (196, 186, 158)
ECRU = (172, 156, 122)                                                      # la toile des gambisons
LOUP = ((66, 62, 56), (122, 114, 100), (182, 172, 150))


def blason(x, y, t, size=0.250, field=INDIGO, ink=CREME):
    """Face de bouclier aux couleurs de la haute ville : la montagne enneigée sur deux vagues."""
    c = np.tile(np.asarray(field, F), (len(x), 1))
    return L.mix(c, ink, W.crest(x, y, size))


def edged(h, garment, name, mat, r=0.0055):
    """Emmanchures d'un vêtement sans manches, bordées d'un cordon de cuir."""
    bag = L.Kitbag()
    for ring, a in h.armholes(garment, name):
        K.closed_tube(bag, mat, ring[::2], r, 6, a, ref=K.CORD)
    h.add('torse', bag, 'emmanchures', 60)


# --- 10.1 ----------------------------------------------------------------------------

def sentinelle(draft, out):
    h = B.Habitant('10-soldat-1', {'muscle': 0.55, 'fat': 0.0, 'shoulders': 12, 'limb': 1.02}, {
        'age': 0.30, 'fat': -0.10, 'jaw': 3, 'chin': 1.0, 'chin_wide': 14, 'cleft': 0.4, 'nose': 1.06, 'nose_wide': 1.02, 'hump': 1.4, 'brow': 1.25, 'frown': 0.35, 'cheekbone': 1.16,
        'smile': -0.04, 'squint': 0.16, 'mouth': 25, 'neck': 1.08, 'fold': 0.34, 'bag': 0.30, 'crooked': 0.8}, 'mat', 101, draft)
    brun = ((36, 26, 21), (66, 48, 36), (102, 78, 58))
    _, cache = W.bascinet(h, line=(42.0, 32.0, -62.0), cheek=(1.02, 1.20), low=-60.0, peak=(172.0, -40.0))
    h.visage(hide=lambda v: cache(v), red=0.7, tired=0.25, dirt=0.10, beard=0.75, beard_color=(58, 44, 36), brows=(44, 32, 26), brow_size=1.45, look=(-0.16, 0.0),
             scars=[([(-44, -26, 78), (-40, -44, 82), (-33, -58, 88)], 2.2)], eyes=dict(iris=((92, 70, 46), (48, 36, 26), (128, 102, 66)), red=0.15))
    Q.beard(h, 'barbe', brun, thick=6, edge=[-74, -66, -60, -46, -30, -10], length=0.026, gap=0.0115, size=0.0088, low=-124, mustache=1.15, droop=0.55, lips=(12.5, 16.5), seed=6, tris=620)
    camail, bord = W.mail_coif(h, opening=(59.0, 84.0, -20.0), thick=6.0, low=-150.0, tris=1300)
    for ob in h.pieces['tete']:
        if ob.name.startswith('camail'):
            maille.clip(ob, lambda v: np.where(cache(v, 0.35), -1.0, 1.0))
    bag = L.Kitbag()                                                        # le camail est bordé de cuir
    K.closed_tube(bag, 'cuir_passepoil', bord, 0.0034, 6, None)
    h.add('tete', bag, 'bord_camail', 60)
    h.hands('poing', 'poing', bar=0.0150, bar_left=0.0130, red=0.6, veins=0.5, dirt=0.2)

    gamb = h.wear(1.500, 0.560, belt=(0.975, 0.022), neck=E.neckline(-0.024, 0.014), fabric='drap', ease=0.08, stretch=1.02, flare=0.075, m=128, seed=241)
    h.garment(gamb, 'drap_gambison', (420, 900), 0.970, 'gambison', hem=0.012, collar=0.020, show=0.660, deep=1.390, hem_mat='cuir_passepoil', collar_mat='drap_gambison')
    h.tuck(gamb)
    cotte = h.wear(1.480, 0.605, belt=(0.975, 0.020), over=h.envelope([gamb]), neck=E.neckline(-0.036, 0.004), fabric='toile', ease=0.06, stretch=1.02, flare=0.070, m=128, seed=242, lift=0.006)
    h.garment(cotte, 'metal_maille', (0, 900), 0.970, 'cotte', hem=0.0, collar=0.0, show=0.700)
    surcot = h.wear(1.470, 0.648, belt=(0.975, 0.016), over=h.envelope([cotte]), neck=E.neckline(-0.046, -0.002), fabric='drap', ease=0.07, stretch=1.02, flare=0.070, m=136, seed=243, lift=0.009)
    h.garment(surcot, 'drap_brigandine', (1900, 1300), 0.975, 'surcot', hem=0.012, collar=0.012, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil', holes=h.seam_x() - 0.010)
    h.beneath(surcot, 'torse', 'gambison')
    h.tuck(surcot, 0.018, 0.040, 'torse', 'gambison_haut')
    env = h.envelope([gamb, cotte, surcot])
    collet = D.mantle(h, env, top=1.512, low=1.296, fabric='toile', side=0.58, front=0.98, back=1.0, flare=0.018, seed=244, lift=0.008, ease=0.05)
    D.sheet(h, collet, 'metal_maille', 'torse', 1200, 'collet', hem=0, thick=0.003, edges='', deep=0.030, lining='fond_ombre')
    dessous = h.arm_cloth((0.074, 0.070, 0.067, 0.064, 0.050), 'drap', to=-0.445, ease=0.08, stretch=1.07, seed=41)
    serre = W.cinch(dessous, -0.066, -0.196, 0.0520, 0.0405, EL)
    h.sleeve(dessous, 'drap_manche', (420, 620), cuff=0.012, head_rows=dessous.row(-0.180), cuff_mat='cuir_passepoil')
    manche = h.arm_cloth((0.084, 0.082, 0.080, 0.079), 'toile', to=-0.232, ease=0.10, stretch=1.06, seed=42)
    h.sleeve(manche, 'metal_maille', (1050, 0), name='mailles', cuff=0.0)
    edged(h, surcot, 'surcot', 'cuir_passepoil')
    bag = L.Kitbag()
    W.bracer(bag, 'metal_plate', serre, -0.066, -0.196, 0.0015, rim='metal_garde', seam=2.2)
    h.add('avant_bras_d', bag, 'canons', 45)
    bag = L.Kitbag()
    W.spaulder(bag, 'metal_plate', lames=5, radii=(0.103, 0.096, 0.100), turn=(-0.40, 1.95), half=1.20, fit=W.over_shoulder(h))
    h.add('bras_d', bag, 'epauliere', 45)

    braie = h.leg_cloth((0.094, 0.089, 0.080, 0.073, 0.060), 'laine', to=-0.640, ease=0.10, stretch=1.08)
    h.trousers(braie, 'laine_braie', (420, 460), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.205, (880, 420), width=1.00, loose=0.003, cuff=0.0, heel=0.007)
    C.laces(h, f, 'lacet', count=4)
    bag = L.Kitbag()                                                        # genouillères et grèves
    W.poleyn(bag, 'metal_plate', W.on_cloth(braie, KN))
    W.greave(bag, 'metal_plate', W.on_cloth(braie, KN), y0=-0.095, y1=-0.290, half=1.45)
    h.add('tibia_d', bag, 'jambieres', 45)

    h.belt(env, 0.975, 0.040, 'cuir_ceinture', buckle={'mat': 'metal_garde', 'x': 0.0}, thick=0.006)
    W.scabbard(h, env, angle=-1.18, y=0.930, long=0.760, lean=0.30)
    h.pouch(env, 0.945, 0.95, 'cuir_bourse', tris=360, seed=5, scale=0.95)

    bag = L.Kitbag()
    W.sword(bag, long=0.780, wide=0.0245, grip=0.106, guard=0.100)
    h.add('objet', bag, 'epee', 45)
    bag = L.Kitbag()
    W.heater(bag, (0.100, 0.045, 0.0), (0, 1.0, 0), (0, 0, -1.0), half=0.205, tall=0.560, bend=0.050)
    h.add('objet_g', bag, 'ecu', 45, sheets=('bois_ecu', 'cuir_dos'))

    # peinture
    s0, v0 = surcot.spot(1.200, 0.0)

    def brigandine(t):
        c, hh = Mt.cloth(t, INDIGO, NUIT, 'serge', 0.0028, wear=0.45, dirt=0.35, dirt_at=Mt.low(0.64, 0.84), nap=0.4, seed=243)
        c2, h2 = W.riveted(t, c.copy(), hh.copy(), gap=(0.050, 0.058), r=0.0040, triple=False, wide=surcot.wide)
        dv = (t.V - v0 + surcot.wide / 2) % surcot.wide - surcot.wide / 2
        free = L.step(0.108, 0.120, np.maximum(np.abs(dv), np.abs(t.S - s0 + 0.012)))          # rien ne perce l'emblème
        c, hh = L.mix(c, c2, free), hh * (1 - free) + h2 * free
        return crete(t, c, hh, s0, v0, 0.185, CREME, surcot.wide, worn=0.10, seed=4)
    h.recipes['drap_brigandine'] = brigandine
    h.recipes['drap_gambison'] = lambda t: Mt.quilt(t, (168, 156, 128), 0.036, 241, dirt=0.45, dirt_at=Mt.low(0.55, 0.72), wear=0.5)
    h.recipes['drap_manche'] = lambda t: Mt.quilt(t, (168, 156, 128), 0.034, 242, dirt=0.25, wear=0.5)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (64, 60, 56), (50, 48, 46), 'serge', 0.0030, wear=0.5, dirt=0.4, seed=245)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (42, 32, 26), (96, 70, 50), 4, mud=0.40, ground=C.GROUND)
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (46, 33, 25), (92, 65, 44), 0.0, seed=7)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (50, 35, 25), (106, 74, 48), 0.040, stitch=0.012, seed=8)
    h.recipes['cuir_bourse'] = lambda t: Mt.leather(t, (66, 46, 32), (126, 92, 60), 0.0, seed=10)
    h.recipes['bois_ecu'] = W.field_of(lambda x, y, t: blason(x, y - 0.045, t, 0.235), center=(0.280, 0.0), span=0.205, chip=0.22, cuts=6, boards=False, seed=6)
    W.forge(h, steel=((66, 63, 60), (128, 122, 114)), rust=0.12, clean=0.8, seed=30)
    h.cord_swatch('lacet', (48, 36, 28), (116, 88, 60))
    main_d, coude_d = [0.375, 1.040, -0.290], [0.75, -0.55, 0.60]
    arme = [0.16, 0.93, -0.33]
    h.pose.update({'mains': [[-0.300, 1.090, -0.290], main_d], 'coudes': [[-0.85, -0.45, 0.45], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [0.50, -0.38, -0.78],
                   'chest': [-0.02, 0.10, 0.0], 'head': [-0.01, -0.16, 0.0], 'pieds': [[-0.150, 0, -0.10], [0.150, 0, 0.08]], 'pointes': [[0, 0.16, 0], [0, -0.42, 0]]})
    h.finish(out, 'La sentinelle de la haute ville', "Personne ne passe la porte sans son regard. Bacinet et camail de mailles, brigandine indigo à l'emblème de la montagne, épée tirée, écu au bras.", tete=(0.0, 1.690, -0.02), rayon=0.250)


# --- 10.2 ----------------------------------------------------------------------------

def capitaine(draft, out):
    h = B.Habitant('10-soldat-2', {'sex': 'f', 'muscle': 0.50, 'fat': 0.0, 'shoulders': 8}, {
        **V.FEMME, 'age': 0.34, 'soft': 0.72, 'eye': 1.14, 'nose': 0.84, 'nose_long': 0, 'hump': 0.7, 'nose_wide': 0.84, 'cheekbone': 1.20, 'squint': 0.12, 'smile': 0.06, 'mouth': 23, 'lip_up': 1.10, 'lip_low': 1.24, 'jaw': -3.0, 'chin': -0.4,
        'brow': 0.28, 'brow_tail': 4.5, 'fold': 0.20, 'bag': 0.20, 'slant': 0.12}, 'clair', 102, draft)
    hd = h.head
    k = hd.scale / 1000
    cendre = ((106, 90, 66), (148, 129, 98), (188, 171, 136))
    h.visage(red=0.55, freckles=0.25, tired=0.25, spots=0.15, brows=(104, 86, 62), brow_size=0.95, brow_grey=0.1, look=(0.18, 0.0), makeup=0.18, lips=(158, 84, 74),
             scars=[([(39, 38, 84), (36, 30, 88), (34, 24, 90)], 1.3), ([(37, -14, 84), (35, -24, 86), (32, -33, 88)], 1.2)], eyes=dict(iris=((104, 124, 134), (56, 72, 84), (138, 142, 120)), red=0.12))
    nuque = hd.at(0, -46, -92)
    masse = lambda g: [g.ell(hd.at(0, -10, -72), np.array([56, 52, 38]) * k, 0.02), g.ell(nuque, np.array([30, 26, 20]) * k, 0.010)]
    tete = Q.hair(h, 'tete', cendre, line=[(-120, -78), (-60, -70), (-10, -34), (16, 12), (46, 38), (74, 55), (100, 63)], thick=7.5, soft=34, length=0.112, gap=0.0105, size=0.0066, style='arriere', gravity=0.12, sway=0.05, smooth=True, tris=2300, extra=masse, ears=True)
    for s in (-1, 1):                                                       # deux nattes serrées de chaque côté, de la tempe à la nuque
        for n_, (a, b) in enumerate(((60, 54), (30, 78))):
            way = [(s * a * 0.94, b, 54 - 18 * n_), (s * (a + 12), b + 2, 6), (s * (a + 4), b - 26, -48), (s * 34, b * 0.2 - 14, -84), (s * 10, -40, -98)]
            pts = []
            for p in L.spline(np.array(way, float), 24):
                q = hd.at(*p)
                o = L.unit(q - hd.at(0, 8, -14))
                e = tete.cast(q + o * 0.10, -o)
                pts.append((e if e is not None else q) - o * (0.0010 + 0.0075 * max(0.0, 1 - len(pts) / 3)))      # le bout de la tempe naît sous les cheveux
            Q.braid(h, 'tete', 'natte_%s%d' % ('d' if s > 0 else 'g', n_), np.array(pts), 0.0074, 11, cendre, taper=0.95, up=(0, 1, 0), tris=430)
    h.hands('poing', 'poing', bar=0.0150, bar_left=0.0150, red=0.6, veins=0.5)

    tunique = h.wear(1.496, 0.520, belt=(0.985, 0.022), neck=E.neckline(-0.022, 0.014), fabric='laine', ease=0.10, stretch=1.03, flare=0.115, m=132, seed=251)
    h.garment(tunique, 'laine_tunique_grise', (420, 1300), 0.980, 'tunique', hem=0.014, collar=0.020, show=0.800, deep=1.390, hem_mat='cuir_passepoil')
    h.tuck(tunique)
    cuirasse = h.wear(1.466, 0.735, belt=(1.000, 0.010), over=h.envelope([tunique]), neck=E.neckline(-0.052, -0.006), fabric='cuir', ease=0.035, stretch=1.0, flare=0.060, m=132, seed=252, lift=0.011)
    h.garment(cuirasse, 'metal_lamelle', (1900, 1000), 0.990, 'cuirasse', hem=0.010, collar=0.012, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil', holes=h.seam_x() - 0.012)
    h.beneath(cuirasse, 'torse', 'tunique')
    h.tuck(cuirasse, 0.018, 0.040, 'torse', 'tunique_haut')
    manche = h.arm_cloth((0.070, 0.063, 0.057, 0.053, 0.045), 'laine', to=-0.442, ease=0.08, stretch=1.06, seed=43)
    serre = W.cinch(manche, -0.062, -0.196, 0.0495, 0.0385, EL)
    h.sleeve(manche, 'laine_tunique_grise', (850, 620), cuff=0.014, cuff_mat='cuir_passepoil')
    edged(h, cuirasse, 'cuirasse', 'cuir_passepoil')
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', serre, -0.062, -0.196, 0.0, rim='cuir_passepoil', laces='lacet', seam=2.2)
    h.add('avant_bras_d', bag, 'brassards', 45)
    braie = h.leg_cloth((0.090, 0.085, 0.076, 0.066, 0.050), 'laine', to=-0.575, ease=0.10, stretch=1.08)
    h.trousers(braie, 'laine_braie', (380, 420), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.300, (880, 640), width=0.94, long=0.96, loose=0.004, cuff=0.0, heel=0.010, calf=1.14)
    C.laces(h, f, 'lacet', count=3)

    env = h.envelope([tunique, cuirasse])
    h.belt(env, 1.000, 0.042, 'cuir_ceinture', buckle={'mat': 'metal_garde', 'x': 0.0}, thick=0.006)
    W.scabbard(h, env, angle=0.95, y=0.955, long=0.230, lean=0.04, wide=0.0200, slings=False, name='dague', hilt=dict(grip=0.094, guard=0.038, wide=0.0155, pommel='disque'))
    h.pouch(env, 0.965, -0.85, 'cuir_bourse', tris=360, seed=6, scale=0.95)

    cloche = D.bell(tunique, 0.62, 0.20, 0.050)
    cape = D.cape(h, h.envelope([tunique, cuirasse, cloche]), top=1.498, low=0.250, half=1.05, flare=0.110, seed=254, m=104, lift=0.014, extra=[cloche])
    D.level(cape, 0.262, rounded=0.020)
    D.sheet(h, cape, 'laine_manteau', 'torse', 2000, 'manteau', hem=0.014, thick=0.005, edges='low,sides', hem_mat='laine_galon', lining='laine_doublure')
    h.beneath(cape, 'torse', 'emmanchures')
    line, nrm, dehors = D.edges(cape, 'high', out=True)                     # col de loup, sur les épaules et la nuque
    D.fur(h, 'torse', 'col_loup', line - [0, 0.012, 0], 0.030, LOUP, way=dehors * 0.2 + nrm * 0.4 - [0, 0.8, 0], front=nrm, back=1, rows=(-0.7, 0.0, 0.7, 1.4, 2.1), teeth=0.0120, length=2.4, out=0.30, seed=5)
    env2 = h.envelope([tunique, cuirasse, cape])
    way = [hd.at(-8, -42, -99), hd.at(-46, -74, -80), hd.at(-74, -112, -30), hd.at(-80, -140, 26)] + [env2.front(x, y) - [0, 0, z] for x, y, z in ((-0.074, 1.420, 0.034), (-0.068, 1.345, 0.020), (-0.072, 1.265, 0.018), (-0.080, 1.190, 0.017))]
    natte = L.spline(np.array(way), 34)                                     # sa longue natte, ramenée sur l'épaule
    Q.braid(h, 'tete', 'natte', natte, 0.0165, 8.0, cendre, taper=0.66, up=(0, 0, -1), tris=720)
    Q.braid_end(h, 'tete', natte[-1], (0, -1.0, -0.05), tie='cuir_passepoil', size=1.10, name='bout_natte', colors=cendre)
    bag = L.Kitbag()                                                        # deux agrafes et leur chaîne
    bouts = []
    for s in (-1, 1):
        p = env2.front(s * 0.104, 1.402)
        n = env2.normal([p], 0.02)[0].astype(float)
        K.disc(bag, 'metal_garde', p + n * 0.012, n, (0, 1, 0), 0.0250, 0.35, 16, 0.004)
        K.dome(bag, 'metal_garde', p + n * 0.020, n, 0.0085, 0.8, 9, 2)
        bouts.append(p + n * 0.016)
    for drop in (0.0, 0.030):
        mid = [env.front(x, y - drop) + [0, 0, -0.008] for x, y in ((-0.060, 1.352), (0.0, 1.330), (0.060, 1.352))]
        chain(bag, 'metal_garde', L.spline(np.array([bouts[0]] + mid + [bouts[1]]), 26), 0.0056, 0.0017)
    h.add('torse', bag, 'agrafes', 55)

    bag = L.Kitbag()                                                        # l'épée à deux mains, plantée devant elle
    W.sword(bag, long=0.950, wide=0.0285, grip=0.225, guard=0.128, droop=0.0, fuller=0.40, scale=1.0)
    P.shift(h.add('objet', bag, 'espadon', 45), (0, 0, -0.050))

    # peinture
    h.recipes['laine_tunique_grise'] = lambda t: Mt.cloth(t, (122, 112, 94), (98, 92, 80), 'serge', 0.0030, wear=0.4, dirt=0.4, dirt_at=Mt.low(0.50, 0.70), nap=0.4, seed=251)
    h.recipes['metal_lamelle'] = W.lamellar((60, 57, 54), (108, 102, 94), lace=(34, 44, 62), wide=cuirasse.wide / round(cuirasse.wide / 0.0245), row=0.0520, seed=3, amount=0.04, tone=0.18, laces=(0.0, 0.42))
    h.dense['metal_lamelle'] = 1.25
    s0, v0 = cape.spot(1.120, math.pi)

    def manteau(t):
        c, hh = Mt.cloth(t, INDIGO, NUIT, 'serge', 0.0030, wear=0.35, dirt=0.45, dirt_at=Mt.low(0.24, 0.44), nap=0.7, seed=254)
        return crete(t, c, hh, s0, v0, 0.380, CREME, None, worn=0.10, seed=5)
    h.recipes['laine_manteau'] = manteau
    h.recipes['laine_galon'] = lambda t: Mt.cloth(t, (150, 124, 78), (124, 100, 62), 'serge', 0.0020, wear=0.2, seed=255)
    h.recipes['laine_doublure'] = lambda t: Mt.cloth(t, (92, 84, 74), (74, 68, 62), 'serge', 0.0030, wear=0.2, seed=256)
    h.dense['laine_doublure'] = 0.45
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (52, 54, 58), (42, 44, 48), 'serge', 0.0030, wear=0.5, dirt=0.3, seed=257)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (44, 33, 27), (100, 73, 52), 5, mud=0.35, ground=C.GROUND)
    h.recipes['cuir_brassard'] = lambda t: Mt.leather(t, (52, 38, 29), (108, 78, 54), 0.0, seed=6, creases=0.5)
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (46, 33, 25), (90, 64, 44), 0.0, seed=7)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (48, 34, 25), (102, 71, 47), 0.042, stitch=0.012, seed=8)
    h.recipes['cuir_bourse'] = lambda t: Mt.leather(t, (62, 44, 32), (122, 88, 58), 0.0, seed=10)
    W.forge(h, rust=0.12, clean=0.9, seed=50)
    h.cord_swatch('lacet', (48, 36, 28), (116, 88, 60))
    main_d, coude_d = [0.012, 1.036, -0.272], [0.80, -0.55, 0.55]
    h.pose.update({'mains': [[-0.012, 1.128, -0.272], main_d], 'coudes': [[-0.80, -0.55, 0.60], coude_d], 'poing': [-0.12, 0.98, 0.12], 'arme': [0, -1.0, 0], 'arme_haut': [0, 0, -1.0],
                   'chest': [0.02, 0.0, 0.0], 'head': [0.02, 0.14, 0.0], 'pieds': [[-0.128, 0, -0.03], [0.128, 0, 0.03]], 'pointes': [[0, 0.30, 0], [0, -0.30, 0]]})
    h.finish(out, 'La capitaine au manteau bleu', "Elle a tenu le rempart tout un hiver. Cuirasse à lamelles lacée de bleu, épée à deux mains, col de loup, manteau brodé à l'emblème.", tete=(0.0, 1.650, -0.02), rayon=0.245)


# --- 10.3 ----------------------------------------------------------------------------

def arbaletrier(draft, out):
    h = B.Habitant('10-soldat-3', {'muscle': 0.60, 'fat': 0.40, 'shoulders': 16, 'limb': 1.06, 'hand': 1.05}, {
        'age': 0.60, 'fat': 0.20, 'full': 0.2, 'jaw': 4, 'chin_wide': 16, 'nose': 1.20, 'nose_wide': 1.24, 'nose_long': 1, 'hump': 0.8, 'tip': 1.25, 'brow': 1.45, 'frown': 0.25, 'cheekbone': 1.10, 'cheek_y': 1.0,
        'smile': 0.18, 'squint': 0.42, 'bag': 0.62, 'fold': 0.60, 'mouth': 25, 'neck': 1.14, 'ear': 1.08}, 'halé', 103, draft)
    hd = h.head
    k = hd.scale / 1000
    gris = ((74, 67, 58), (122, 112, 97), (172, 161, 142))
    h.visage(hide=lambda v: hd.local(v)[1] > 62, red=1.2, tired=0.4, spots=0.3, brows=(140, 130, 114), brow_size=1.95, brow_grey=0.5, look=(-0.10, 0.0), eyes=dict(iris=((78, 98, 104), (44, 58, 66), (110, 112, 92)), red=0.3))
    menton = hd.at(0, -128, 76)
    barbe = Q.beard(h, 'barbe', gris, thick=11, long=26, edge=[-60, -56, -52, -34, -8, 20], length=0.052, gap=0.0140, size=0.0115, mustache=2.0, droop=0.60, seed=8, tris=900, grey=((184, 174, 154), 0.30),
                    shape=lambda g: g.path(hd.pts([(0, -100, 70), (0, -136, 72)]), np.array([34, 17]) * k, 0.014, 12))
    camail, bord = W.mail_coif(h, opening=(62.0, 84.0, -14.0), thick=6.5, low=-150.0, tris=1200)
    chapeau = W.kettle(h, y=48, tilt=0.02, roll=0.02, brim=40.0, drop=20.0, dents=((-0.70, 40, 8.0), (2.4, 36, 8.0)), over=barbe)
    chapeau.trim(h, 0.006, 'camail')
    h.hands('poing', 'poing', bar=0.0165, bar_left=0.0190, red=0.8, veins=0.7, spots=0.3, dirt=0.3)

    jaque = h.wear(1.498, 0.585, belt=(0.965, 0.022), neck=E.neckline(-0.028, 0.012), fabric='drap', ease=0.12, stretch=1.03, flare=0.090, m=136, seed=261)
    h.garment(jaque, 'drap_jaque', (1700, 1700), 0.970, 'jaque', hem=0.014, collar=0.016, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil')
    h.tuck(jaque)
    manche = h.arm_cloth((0.086, 0.082, 0.077, 0.071, 0.054), 'drap', to=-0.445, ease=0.10, stretch=1.09, seed=44)
    serre = W.cinch(manche, -0.062, -0.192, 0.0565, 0.0430, EL)
    for side, mat in (('g', 'drap_manche_g'), ('d', 'drap_manche_d')):
        h.sleeve(manche, mat, (850, 620), name='manche_' + side, cuff=0.014, cuff_mat='cuir_passepoil')
        bag = L.Kitbag()
        W.bracer(bag, 'cuir_brassard', serre, -0.062, -0.192, 0.0, rim='cuir_passepoil', laces='lacet', seam=2.2)
        h.add('avant_bras_d', bag, 'brassard_' + side, 45)
        if side == 'g':
            h.to_left('bras_d', 'avant_bras_d')
    braie = h.leg_cloth((0.098, 0.094, 0.086, 0.079, 0.066), 'laine', to=-0.640, ease=0.13, stretch=1.10)
    h.trousers(braie, 'laine_braie', (420, 460), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.235, (880, 520), width=1.06, loose=0.005, cuff=0.034, heel=0.006, calf=1.06)
    C.laces(h, f, 'lacet', count=4)
    bag = L.Kitbag()
    W.poleyn(bag, 'metal_plate', W.on_cloth(braie, KN), tall=0.060, half=1.0, wing=0.0)
    h.add('tibia_d', bag, 'genouilleres', 45)

    env = h.envelope([jaque])
    sur = [env.front(x, y) - [0, 0, 0.019] for x, y in ((0.001, 1.445), (0.003, 1.395), (0.006, 1.345))]
    natte = L.spline(np.array([menton + [0, 0.006, 0.004], menton + [0, -0.028, -0.014], *sur]), 22)      # la natte de sa barbe, sur la poitrine
    Q.braid(h, 'tete', 'natte_barbe', natte, 0.0150, 5.0, gris, taper=0.62, up=(0, 0, -1), tris=460)
    Q.braid_end(h, 'tete', natte[-1], (0, -1.0, 0.02), tie='cuir_lien', size=1.05, name='bout_barbe', colors=gris)
    bag = L.Kitbag()                                                        # et son anneau de laiton
    K.ball(bag, 'metal_garde', natte[10], 0.0165, L.unit(natte[11] - natte[9]), 6, 11, 0.62)
    h.add('tete', bag, 'anneau_barbe', 55)
    h.belt(env, 0.965, 0.048, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.055}, thick=0.0070)
    W.quiver(h, env, angle=1.18, y=0.925, tall=0.250, seed=4)
    W.scabbard(h, env, angle=-1.15, y=0.930, long=0.430, lean=0.24, wide=0.0255, slings=False, name='coutelas', hilt=dict(grip=0.104, guard=0.052, wide=0.0225, pommel='noix'))
    n, s = out_at(-0.06)                                                    # le croc qui bande l'arc
    p = env.around(0.945, -0.06) + n * 0.014
    bag = L.Kitbag()
    q = p - [0, 0.030, 0] + n * 0.004
    K.strap(bag, 'cuir_ceinture', env, np.array([env.around(y, -0.06) for y in (0.985, 0.955, 0.925, 0.900)]), 0.030, 0.0045, 0.008, 12, smooth=2)
    for e in (-1, 1):
        K.rope(bag, 'metal_plate', [q + s * e * 0.010 + [0, 0.012, 0], q + s * e * 0.014 - [0, 0.030, 0], q + s * e * 0.014 - [0, 0.052, 0] + n * 0.012, q + s * e * 0.014 - [0, 0.046, 0] + n * 0.030, q + s * e * 0.013 - [0, 0.026, 0] + n * 0.034], [0.0050, 0.0050, 0.0048, 0.0042, 0.0022], 16, 6)
    K.rope(bag, 'metal_plate', [q - s * 0.016 + [0, 0.006, 0], q + s * 0.016 + [0, 0.006, 0]], 0.0058, 3, 6)
    h.add('bas', bag, 'croc', 55)

    way = [env.back(0.170, 1.080), env.back(0.070, 1.240), env.back(-0.070, 1.390), env.top(-0.135, 0.000), env.front(-0.118, 1.380), env.front(-0.030, 1.240), env.front(0.070, 1.100), env.around(1.020, 0.95), env.around(1.010, 1.60), env.around(1.040, 2.20)]
    bag = L.Kitbag()                                                        # guige, et le pavois au dos
    K.strap(bag, 'cuir_guige', env, np.array([v for v in way if v is not None]), 0.036, 0.0045, 0.003, 60, smooth=4)
    h.add('torse', bag, 'guige', 50)
    bag = L.Kitbag()
    W.pavise(bag, env.back(0, 1.060) + [0, 0.020, 0.052], (0, 0.03, 1.0), (0.05, 1.0, -0.03), half=0.215, tall=0.860)
    h.add('torse', bag, 'pavois', 45, sheets=('bois_pavois', 'bois_dos'))

    bag = L.Kitbag()
    W.crossbow(bag)
    h.add('objet', bag, 'arbalete', 45)

    # peinture
    bleu, coude = INDIGO, manche.spot(-0.262, math.pi, (0, 0.02))

    def jaque_(t):
        c, hh = Mt.quilt(t, ECRU, 0.052, 261, thread=(112, 98, 74), diag=True, deep=0.26, dirt=0.45, dirt_at=Mt.low(0.58, 0.80), wear=0.6)
        c2, _ = Mt.quilt(t, bleu, 0.052, 261, thread=(138, 130, 108), diag=True, deep=0.34, dirt=0.35, dirt_at=Mt.low(0.58, 0.80), wear=0.6)
        return L.mix(c, c2, L.step(-0.0012, 0.0012, t.P[:, 0])), hh
    h.recipes['drap_jaque'] = jaque_

    def manche_g(t):
        c, hh = Mt.quilt(t, bleu, 0.048, 262, thread=(138, 130, 108), diag=True, deep=0.34, dirt=0.25, wear=0.6)
        return Mt.patch(t, c, hh, *coude, 0.110, 0.100, (92, 66, 46), 8, wide=manche.wide, turn=0.05, thread=(190, 178, 148))
    h.recipes['drap_manche_g'] = manche_g
    h.recipes['drap_manche_d'] = lambda t: Mt.quilt(t, ECRU, 0.048, 263, thread=(112, 98, 74), diag=True, deep=0.26, dirt=0.35, wear=0.6)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (72, 66, 60), (56, 53, 50), 'serge', 0.0030, wear=0.6, dirt=0.5, seed=264)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (46, 34, 27), (102, 74, 52), 4, mud=0.55, ground=C.GROUND)
    h.recipes['cuir_brassard'] = lambda t: Mt.leather(t, (60, 42, 29), (122, 87, 57), 0.0, seed=6, creases=0.6)
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (46, 33, 25), (90, 64, 43), 0.0, seed=7)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (50, 35, 25), (104, 73, 48), 0.048, stitch=0.0, seed=8)
    h.recipes['cuir_guige'] = lambda t: Mt.leather(t, (58, 41, 29), (118, 84, 55), 0.036, stitch=0.012, seed=9)
    h.recipes['cuir_lien'] = lambda t: Mt.leather(t, (50, 35, 26), (98, 70, 47), 0.0, seed=11)

    def pavois(x, y, t):
        c = blason(x, y - 0.090, t, 0.270)
        band = L.step(0.004, -0.004, np.abs(y + 0.245) - 0.034)            # une bande au bas, et le bord
        return L.mix(c, CREME, band)
    h.recipes['bois_pavois'] = W.field_of(pavois, center=(0.430, 0.0), span=0.215, chip=0.30, cuts=9, plank=0.070, seed=8)
    W.forge(h, rust=0.38, clean=0.35, seed=70)
    h.cord_swatch('lacet', (52, 38, 28), (122, 92, 62))
    main_d, coude_d = [0.205, 1.045, -0.275], [0.85, -0.55, 0.45]
    arme = [-0.80, 0.42, -0.42]
    h.pose.update({'mains': [[-0.060, 1.150, -0.400], main_d], 'coudes': [[-0.55, -0.85, 0.30], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [0.36, 0.90, 0.22],
                   'chest': [-0.01, -0.06, 0.0], 'head': [0.0, 0.10, 0.02], 'pieds': [[-0.150, 0, -0.05], [0.155, 0, 0.05]], 'pointes': [[0, 0.26, 0], [0, -0.34, 0]]})
    h.finish(out, "L'arbalétrier du rempart", "Il ne rate jamais deux fois. Jaque matelassée mi-partie, chapel de fer, arbalète d'acier, carquois, croc de ceinture, pavois dans le dos.", tete=(0.0, 1.675, -0.02), rayon=0.258)


if __name__ == '__main__':
    B.main(10, 'soldat', {1: sentinelle, 2: capitaine, 3: arbaletrier})
