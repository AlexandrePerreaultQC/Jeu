"""PNJ 9, le milicien : trois nouveaux choix.
9.1 Le sergent du guet, 9.2 La recrue au casque trop grand, 9.3 La guetteuse des grèves."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import arsenal as W
import chaussures as C
import coiffes as Q
import colportage as CP
import drapes as D
import objets as O
import visage as V
from pnj_03 import ox_horn
from pnj_05 import out_at
from pnj_06 import buttons
from taverne import horn

ARDOISE, BRUN, SAUGE, CREME = (70, 78, 84), (92, 68, 48), (98, 108, 84), (196, 186, 158)
LANCE = [0.430, 1.045, -0.265], [0.55, -0.25, 1.0], [0.03, 0.995, -0.07], [0.55, 0.02, -0.80]      # main, coude, hampe, dos de la main


def upright(h, left, pole, **more):
    """Pose du guet : la lance debout dans la main droite."""
    main_d, coude_d, arme, haut = LANCE
    h.pose.update({'mains': [left, main_d], 'coudes': [pole, coude_d], 'poing': arme, 'arme': arme, 'arme_haut': haut, **more})


def keys(bag, at, normal, r=0.030, count=3, mat='metal_cle', seed=1):
    """Trousseau : un anneau et ses clés qui pendent."""
    rnd = np.random.default_rng(seed)
    n = L.unit(np.asarray(normal, float))
    s = L.unit(np.cross([0, 1.0, 0], n))
    c = np.asarray(at, float) - [0, r, 0]
    K.closed_tube(bag, mat, [c + (s * math.cos(a) + np.array([0, 1.0, 0]) * math.sin(a)) * r for a in np.linspace(0, math.tau, 16, endpoint=False)], 0.0020, 5, tuple(n))
    for k in range(count):
        a = (k - (count - 1) / 2) * 0.72
        p = c + (s * math.sin(a) - np.array([0, 1.0, 0]) * math.cos(a)) * r + n * 0.004 * (k % 2)
        w = L.unit(s * math.sin(a) * 0.45 - np.array([0, 1.0, 0]) + n * 0.03)
        e = L.unit(np.cross(n, w))
        ln = 0.084 + 0.020 * rnd.random()
        K.closed_tube(bag, mat, [p + w * 0.012 + (w * math.cos(b) + e * math.sin(b) * 0.85) * 0.0140 for b in np.linspace(0, math.tau, 10, endpoint=False)], 0.0027, 5, tuple(n))
        L.tube(bag, mat, [p + w * 0.025, p + w * ln], 0.0034, 6)
        for q, wide in ((0.86, 0.0165), (0.66, 0.0115)):
            CP.box(bag, mat, p + w * ln * q + e * wide * 0.55, (wide * 0.62, 0.0052, 0.0018), (e, w, n))


# --- 9.1 -----------------------------------------------------------------------------

def sergent(draft, out):
    h = B.Habitant('09-milicien-1', {'muscle': 0.55, 'fat': 0.45, 'shoulders': 14, 'limb': 1.05, 'hand': 1.05}, {
        'age': 0.66, 'fat': 0.12, 'jaw': 5, 'chin': 2, 'chin_wide': 16, 'cleft': 0.6, 'nose': 1.14, 'nose_wide': 1.18, 'crooked': 3.4, 'hump': 2.0, 'brow': 1.45, 'frown': 0.55, 'cheekbone': 1.14,
        'smile': -0.12, 'squint': 0.30, 'bag': 0.70, 'fold': 0.66, 'mouth': 25, 'neck': 1.12, 'ear': 1.06}, 'halé', 91, draft)
    hd = h.head
    poil = ((74, 64, 54), (120, 106, 90), (164, 148, 126))
    h.visage(hide=lambda v: hd.local(v)[1] > 62, red=1.1, tired=0.6, dirt=0.15, beard=0.85, beard_color=(92, 82, 72), brows=(88, 74, 60), brow_grey=0.45, brow_size=1.75, look=(0.10, 0.0),
             scars=[([(50, 36, 72), (46, 10, 82), (40, -20, 86)], 2.8)], eyes=dict(iris=((98, 112, 118), (54, 66, 74), (122, 114, 90)), red=0.4))
    favoris = Q.beard(h, 'favoris', poil, thick=9, edge=[-150, -150, -92, -36, -6, 24], length=0.050, gap=0.0150, size=0.0112, low=-118, mustache=2.1, droop=0.45, way=(2.6, -0.8, -0.1), seed=6, tris=700, grey=((176, 162, 140), 0.4))
    casque = W.kettle(h, y=48, tilt=0.03, roll=-0.03, dents=((0.80, 44, 9.0), (-0.95, 30, 7.0), (2.7, 40, 8.0)), over=favoris)
    Q.hair(h, 'tete', poil, line=[(-120, -112), (-60, -104), (-10, -72), (14, -30), (30, 30), (60, 60)], thick=6, length=0.050, gap=0.0145, size=0.0105, hat=casque, tuck=6, curl=0.003, sway=0.30, tris=460, grey=((176, 162, 140), 0.4), far=0.008, want=lambda v: (lambda x, y, z: (y < 40) & (np.hypot(y + 6, z + 12) > 30))(*hd.local(v)))
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0130, red=0.8, veins=0.7, dirt=0.3)

    gamb = h.wear(1.502, 0.590, belt=(0.965, 0.022), neck=E.neckline(-0.030, 0.012), fabric='drap', ease=0.11, stretch=1.02, flare=0.085, m=136, seed=211)
    h.garment(gamb, 'drap_gambison', (1700, 1700), 0.970, 'gambison', hem=0.014, collar=0.014, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil')
    h.tuck(gamb)
    manche = h.arm_cloth((0.084, 0.080, 0.074, 0.068, 0.052), 'drap', to=-0.445, ease=0.09, stretch=1.08, seed=31)
    serre = W.cinch(manche, -0.062, -0.192, 0.0555, 0.0425, EL)
    h.sleeve(manche, 'drap_manche', (850, 620), cuff=0.014)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', serre, -0.062, -0.192, 0.0, rim='cuir_passepoil', laces='lacet', seam=2.2)
    h.add('avant_bras_d', bag, 'brassards', 45)
    braie = h.leg_cloth((0.096, 0.092, 0.085, 0.078, 0.066), 'laine', to=-0.640, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (380, 460), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.245, (880, 520), width=1.04, loose=0.005, cuff=0.032, heel=0.006)
    C.laces(h, f, 'lacet', count=4)

    env = h.envelope([gamb])
    h.belt(env, 0.965, 0.046, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.02}, thick=0.0065)
    bag = L.Kitbag()                                                        # ceinturon clouté
    for a in np.linspace(0.42, math.tau - 0.34, 23):
        n, _ = out_at(a)
        K.dome(bag, 'metal_boucle', env.around(0.965, a) + n * 0.0085, n, 0.0066, 0.6, 7, 1)
    buttons(h, env, 'corne_bouton', np.linspace(1.400, 1.035, 6), r=0.0088)
    n, s = out_at(-0.52)
    p = env.around(0.948, -0.52) + n * 0.014
    K.rope(bag, 'lacet', [p + [0, 0.018, 0] - n * 0.006, p + [0, 0.004, 0] + n * 0.003, p - [0, 0.004, 0]], 0.0030, 5, 5)
    keys(bag, p, n, seed=3)
    h.add('bas', bag, 'clefs', 55)
    h.pouch(env, 0.945, 2.05, 'cuir_bourse', tris=360, seed=5, scale=1.0)
    W.scabbard(h, env, angle=0.40, y=0.925, long=0.225, lean=0.02, wide=0.0195, slings=False, name='dague', metal='metal_dague', hilt=dict(grip=0.092, guard=0.036, wide=0.0150, pommel='noix', hilt='metal_dague', wire='metal_dague'))
    n, s = out_at(1.05)                                                     # la corne d'alarme
    p, q = env.around(0.930, 1.05) + n * 0.040, env.around(0.800, 1.05) + n * 0.050
    bag = L.Kitbag()
    pts = [q - s * 0.075 - [0, 0.020, 0], q - s * 0.030 - [0, 0.012, 0], q + s * 0.025 + [0, 0.018, 0], p * 0.6 + q * 0.4 + s * 0.060, p + s * 0.074 + [0, 0.018, 0]]
    horn(bag, 'corne_guet', pts, [0.036, 0.030, 0.0225, 0.0150, 0.0085], rim='metal_garde')
    tie = env.around(0.960, 1.05) + n * 0.010
    K.rope(bag, 'lacet', [pts[1] + n * 0.010 + [0, 0.026, 0], (pts[1] + tie) / 2 + n * 0.018, tie, (pts[3] + tie) / 2 + n * 0.012, pts[3] + n * 0.006 + [0, 0.012, 0]], 0.0028, 18, 5)
    h.add('bas', bag, 'corne_guet', 55)

    collet = D.mantle(h, env, top=1.512, low=1.238, fabric='laine', side=0.50, front=0.96, back=1.0, flare=0.035, seed=213, lift=0.010)
    collet, _ = D.dags(collet, 15, 0.16, 'feston')
    D.sheet(h, collet, 'laine_collet', 'torse', 1300, 'collet', hem=0.006, thick=0.004, edges='low', hem_mat='cuir_passepoil', deep=0.030)
    env2 = h.envelope([gamb, collet])
    D.neckcloth(h, env2, 'laine_collet', y=1.500, r=0.0200, tilt=0.032, knot=0, tails=None, folds=2, name='col_capuche', seed=4)
    p = env2.front(-0.098, 1.318)                                           # l'enseigne du guet, en étain
    n = env2.normal([p])[0].astype(float)
    bag = L.Kitbag()
    K.disc(bag, 'metal_enseigne', p + n * 0.003, n, (0, 1, 0), 0.0230, 0.14, 18, 0.005)
    h.add('torse', bag, 'enseigne', 50)

    way = [env2.back(0.150, 1.120), env2.back(0.060, 1.260), env2.back(-0.070, 1.390), env2.top(-0.128, 0.000), env2.front(-0.112, 1.380), env2.front(-0.030, 1.245), env2.front(0.060, 1.110), env2.around(1.020, 0.95), env2.around(1.010, 1.60), env2.around(1.060, 2.25)]
    bag = L.Kitbag()                                                        # guige, et l'écu rond au dos
    K.strap(bag, 'cuir_guige', env2, np.array([v for v in way if v is not None]), 0.034, 0.0045, 0.003, 60, smooth=4)
    h.add('torse', bag, 'guige', 50)
    bag = L.Kitbag()
    W.round_shield(bag, env2.back(0, 1.205) + [0, 0.010, 0.036], (0, 0.06, 1.0), (0.14, 1.0, -0.06), r=0.285, bulge=0.13, nails=12, grip=False)
    h.add('torse', bag, 'bouclier', 45, sheets=W.FACES)

    bag = L.Kitbag()                                                        # la lance et sa flamme
    W.spear(bag, butt=1.000, tip=-1.080, leaf=(0.250, 0.032), wings=0.030, cord='corde', seed=3)
    Q.tail(bag, 'lin_flamme', [(0.010, 0.004, -0.735), (0.034, 0.012, -0.728), (0.052, 0.014, -0.660), (0.046, 0.004, -0.570), (0.056, 0.010, -0.490)], [0.040, 0.050, 0.052, 0.036, 0.006], (0.35, 1.0, 0), rows=9, seed=2)
    h.add('objet', bag, 'lance', 45, sheets=())

    # peinture
    coude, epaule = manche.spot(-0.262, math.pi, (0, 0.02)), gamb.spot(0.760, -0.55)

    def gamb_(t):
        c, hh = Mt.quilt(t, ARDOISE, 0.040, 211, dirt=0.65, dirt_at=Mt.low(0.58, 0.82), wear=0.7)
        return Mt.patch(t, c, hh, *epaule, 0.105, 0.090, (98, 88, 70), 3, wide=gamb.wide, turn=0.10, thread=(190, 178, 148))
    h.recipes['drap_gambison'] = gamb_

    def manche_(t):
        c, hh = Mt.quilt(t, ARDOISE, 0.038, 212, dirt=0.35, wear=0.75)
        return Mt.patch(t, c, hh, *coude, 0.110, 0.100, (92, 66, 46), 8, wide=manche.wide, turn=0.05, thread=(190, 178, 148))
    h.recipes['drap_manche'] = manche_
    h.recipes['laine_collet'] = lambda t: Mt.cloth(t, BRUN, (70, 52, 38), 'serge', 0.0030, wear=0.7, dirt=0.3, nap=0.5, seed=213)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (76, 66, 56), (58, 52, 48), 'serge', 0.0030, wear=0.6, dirt=0.6, seed=214)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (46, 34, 26), (98, 72, 50), 4, mud=0.55, ground=C.GROUND)
    h.recipes['cuir_brassard'] = lambda t: Mt.leather(t, (62, 42, 28), (124, 88, 56), 0.0, seed=6, creases=0.6)
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (46, 32, 24), (88, 62, 42), 0.0, seed=7)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (48, 33, 24), (100, 70, 46), 0.046, stitch=0.0, seed=8)
    h.recipes['cuir_guige'] = lambda t: Mt.leather(t, (58, 40, 28), (118, 84, 54), 0.034, stitch=0.012, seed=9)
    h.recipes['cuir_bourse'] = lambda t: Mt.leather(t, (72, 50, 34), (134, 98, 64), 0.0, seed=10)
    h.recipes['corne_guet'] = ox_horn
    h.recipes['metal_dague'] = lambda t: Mt.metal(t, (74, 71, 67), (160, 152, 140), 11, polish=0.55, tarnish=W.ROUILLE, amount=0.25)
    h.recipes['corne_bouton'] = lambda t: M.ivory(t, (92, 74, 54), (164, 140, 106), 4)
    h.recipes['metal_cle'] = lambda t: M.iron(t, (70, 66, 60), (142, 134, 122), rust=W.ROUILLE, amount=0.45, seed=12)
    h.recipes['lin_flamme'] = lambda t: Mt.cloth(t, CREME, (168, 158, 132), 'toile', 0.0024, wear=0.7, dirt=0.3, seed=215, pattern=Mt.stripes(ARDOISE, 0.050, 0.42))

    def enseigne(t):
        c, hh = Mt.metal(t, (92, 90, 84), (188, 184, 172), 13, polish=0.5, tarnish=(58, 56, 52), amount=0.4)
        q = W.tower((t.V - 0.0) if t.V.min() < -0.005 else t.V - 0.5 * (t.V.min() + t.V.max()), 0.5 * (t.S.min() + t.S.max()) - t.S, 0.0125)
        return c * (1 - 0.35 * q)[:, None], hh - 0.0006 * q
    h.recipes['metal_enseigne'] = enseigne

    def ecu(x, y, t):
        r = np.hypot(x, y)
        c = np.tile(np.asarray(SAUGE, F), (len(x), 1))
        c = L.mix(c, CREME, W.tower(x, y + 0.004, 0.152))
        return L.mix(c, CREME, L.step(0.006, 0.0035, np.abs(r - 0.236)))
    h.recipes['bois_bouclier'] = W.field_of(ecu, center=(0.285, 0.0), span=0.285, chip=0.30, cuts=7, seed=5)
    W.forge(h, rust=0.45, seed=20)
    h.cord_swatch('lacet', (52, 38, 28), (122, 92, 62))
    upright(h, [-0.300, 0.965, -0.150], [-1.0, -0.05, 0.60], chest=[-0.03, 0.05, 0.0], head=[0.0, -0.10, 0.02], pieds=[[-0.150, 0, -0.03], [0.150, 0, 0.04]], pointes=[[0, 0.30, 0], [0, -0.32, 0]])
    h.finish(out, 'Le sergent du guet', "Trente hivers de rondes. Gambison matelassé, collet de laine festonné, corne d'alarme, trousseau de clés, écu à la tour dans le dos.", tete=(0.0, 1.675, -0.02), rayon=0.245)


# --- 9.2 -----------------------------------------------------------------------------

def fuzz(h, color, amount=0.75, seed=4):
    """Moustache et barbiche naissantes, peintes poil par poil : trop fines pour des mèches."""
    hd = h.head
    skin, my = h.recipes['derme_visage'], hd.mouth[1]

    def paint(t):
        c, hh = skin(t)
        x, y, z = hd.local(t.P)
        ax = np.abs(x)
        lip = L.step(1.5, 4.0, ax) * L.step(27, 21, ax) * L.step(my + 6.5 - ax * 0.30, my + 8.5 - ax * 0.30, y) * L.step(my + 18 - ax * 0.24, my + 15.5 - ax * 0.24, y) * (z > 60)
        chin = L.step(11, 6, ax) * L.step(-111, -104, y) * L.step(-86, -92, y) * (z > 50)
        u, v = np.where(lip > chin, ax * 0.42 - y * 0.90, -y), np.where(lip > chin, ax * 0.90 + y * 0.42, x)
        n = L.pmap(lambda p: L.gnoise(p, seed), np.stack([v * 0.62, u * 0.085, 0 * u], 1).astype(F))
        hair = L.step(-0.12, 0.30, n) * np.maximum(lip, chin)
        return L.mix(c, color, hair * amount), hh + 0.00025 * hair
    h.recipes['derme_visage'] = paint


def recrue(draft, out):
    h = B.Habitant('09-milicien-2', {'muscle': -0.15, 'fat': -0.35, 'shoulders': -2, 'limb': 0.95}, {
        'age': 0.12, 'fat': -0.20, 'soft': 0.25, 'jaw': -3, 'chin_wide': 11, 'nose': 1.04, 'nose_long': 2, 'tip_up': 1.5, 'brow': 0.80, 'brow_y': 2.0, 'eye': 1.08, 'open_': 1.14, 'ear': 1.20, 'ear_out': 0.62,
        'mouth': 23, 'smile': -0.22, 'neck': 0.92, 'adam': 1.7, 'fold': 0.18, 'bag': 0.18, 'hood': 0.12, 'crooked': 0.8}, 'clair', 92, draft)
    hd = h.head
    paille = ((98, 74, 46), (154, 120, 76), (198, 164, 112))
    h.visage(hide=lambda v: hd.local(v)[1] > 62, red=1.2, freckles=0.9, tired=0.15, brows=(146, 112, 72), brow_size=1.05, beard=0.25, beard_color=(150, 120, 84), look=(-0.22, 0.05), eyes=dict(iris=((96, 122, 106), (54, 74, 64), (134, 128, 92)), red=0.12))
    casque = W.kettle(h, y=46, tilt=0.02, roll=0.10, size=1.19, tall=96, brim=34, dents=((0.35, 48, 11.0), (-1.4, 40, 8.0), (2.4, 30, 9.0)), hang=True, strap='cuir_jugulaire')
    Q.hair(h, 'tete', paille, line=[(-120, -100), (-60, -92), (-10, -52), (14, -16), (30, 26), (50, 38), (90, 36)], thick=6, length=lambda p: 0.052 if hd.local(p[None])[2][0] > 20 else 0.066, gap=0.0135, size=0.0098, hat=casque, tuck=5, curl=0.007, sway=0.75, gravity=0.30, tris=620)
    fuzz(h, (150, 112, 66))
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0110, red=1.0, dirt=0.35)

    tunique = h.wear(1.494, 0.600, belt=(0.972, 0.020), neck=E.neckline(-0.040, 0.012), fabric='laine', ease=0.14, stretch=1.06, flare=0.095, m=132, seed=221)
    h.garment(tunique, 'laine_moutarde', (1000, 1500), 0.980, 'tunique', hem=0.012, collar=0.012, show=0.90, deep=1.200)
    epaules = lambda v: np.minimum(np.abs(v[:, 0]) - 0.140, v[:, 1] - 1.235)   # vues par les emmanchures
    h.tuck(tunique)
    env0 = h.envelope([tunique])
    broigne = h.wear(1.474, 0.770, belt=(0.985, 0.012), over=env0, neck=E.neckline(-0.060, 0.000), fabric='cuir', ease=0.17, stretch=1.03, flare=0.055, m=132, seed=222, lift=0.013)
    h.garment(broigne, 'cuir_broigne', (1500, 700), 0.985, 'broigne', hem=0.013, collar=0.012, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil')
    h.beneath(broigne, 'torse', 'tunique', keep=epaules)
    h.tuck(broigne, 0.018, 0.040, 'torse', 'tunique_haut', keep=epaules)
    manche = h.arm_cloth((0.080, 0.078, 0.076, 0.076, 0.072), 'laine', to=-0.330, ease=0.18, stretch=1.16, seed=32)
    h.sleeve(manche, 'laine_moutarde', (850, 420), cuff=0.038)
    h.forearms(560, hairy=0.15)
    braie = h.leg_cloth((0.092, 0.088, 0.080, 0.070, 0.056), 'laine', to=-0.680, ease=0.14, stretch=1.12, seed=5)
    h.trousers(braie, 'laine_braie', (420, 520), cuff=0.0)
    C.shoe(h, 'cuir_soulier', 'soulier', 0.105, (950, 0), width=0.98, loose=0.004)
    jambe = W.on_cloth(braie, KN)
    bag = L.Kitbag()                                                        # bandes de laine croisées sur les mollets
    for s_, a0 in ((1, 0.3), (-1, 0.3 + math.pi)):
        a = np.linspace(0, math.tau * 1.9, 30)
        pts = np.array([jambe(-0.060 - 0.225 * q / a[-1], a0 + s_ * q, 0.0035) for q in a])
        c = np.array([jambe(p[1], 0.0) * 0.5 + jambe(p[1], math.pi) * 0.5 for p in pts])
        L.tube(bag, 'laine_bande', pts, 0.0030, 6, flat=3.4, up=np.array([L.unit((p - q) * np.array([1, 0.02, 1])) for p, q in zip(pts, c)]))
    h.add('tibia_d', bag, 'bandes', 60)

    env = h.envelope([tunique, broigne])
    bag = L.Kitbag()
    for ring, a in h.armholes(env, 'broigne', want=0.092):
        K.closed_tube(bag, 'cuir_passepoil', ring, 0.0060, 6, tuple(a))
    for sd in (-1, 1):                                                      # la broigne se lace sur les flancs
        ys = np.linspace(1.195, 0.840, 9)
        for y0, y1 in zip(ys, ys[1:]):
            for k in (-1, 1):
                p, q = env.around(y0, sd * math.pi / 2 + k * 0.085), env.around(y1, sd * math.pi / 2 - k * 0.085)
                m = env.around((y0 + y1) / 2, sd * math.pi / 2)
                L.tube(bag, 'lacet', [p + [sd * 0.003, 0, 0], m + [sd * 0.007, 0, 0], q + [sd * 0.003, 0, 0]], 0.0024, 5, n=5)
                K.dome(bag, 'metal_boucle', p + [sd * 0.001, 0, 0], (sd, 0, -k * 0.2), 0.0052, 0.35, 7, 1)
    h.add('torse', bag, 'bords_broigne', 55)
    h.belt(env, 0.985, 0.032, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.03})
    n, s = out_at(0.14)                                                     # le bout de ceinture, bien trop long
    bag = L.Kitbag()
    p = env.around(0.985, 0.14) + n * 0.010
    Q.tail(bag, 'cuir_bout', [p - s * 0.030, p + s * 0.004 + n * 0.006, p + s * 0.012 - [0, 0.050, 0] + n * 0.008, env.around(0.830, 0.16) + n * 0.012, env.around(0.790, 0.17) + n * 0.014], [0.030, 0.030, 0.030, 0.030, 0.012], n, rows=9, seed=4)
    n, s = out_at(-0.62)                                                    # gobelet d'étain et miche de pain
    p = env.around(0.965, -0.62) + n * 0.020
    K.rope(bag, 'lacet', [p + [0, 0.020, 0] - n * 0.012, p + n * 0.004, p - [0, 0.030, 0]], 0.0026, 6, 5)
    O.lathe(bag, 'metal_etain', p - [0, 0.105, 0] + n * 0.012, (0, 1.0, 0), [(0.0005, 0.0), (0.024, 0.0), (0.0265, 0.003), (0.0275, 0.030), (0.0300, 0.058), (0.0320, 0.060), (0.0300, 0.0615), (0.0265, 0.056), (0.0245, 0.010), (0.0005, 0.008)], 14)
    K.closed_tube(bag, 'metal_etain', [p - [0, 0.066, 0] + n * 0.012 + s * (0.028 + 0.014 * math.cos(a)) + np.array([0, 0.020 * math.sin(a), 0]) for a in np.linspace(0, math.tau, 12, endpoint=False)], 0.0026, 5, tuple(n))
    h.add('bas', bag, 'gobelet', 60, sheets=('cuir_bout',))
    h.pouch(env, 0.945, 1.10, 'lin_musette', tris=440, seed=7, scale=1.45, drop=0.060, out=0.040)
    D.neckcloth(h, env, 'laine_echarpe', y=1.502, r=0.0215, tilt=0.028, at=0.30, tails=(0.330, 0.072), folds=2, knot=0.024, seed=5, name='echarpe')

    bag = L.Kitbag()                                                        # couvercle de tonneau
    c = np.array([-0.054, 0.0, 0.0])
    W.round_shield(bag, c, (-1.0, 0, 0), (0, 0, -1.0), r=0.215, bulge=0.05, face='bois_bouclier', back='bois_dos', rim='metal_cercle', boss=None, nails=0, grip=False, thick=0.014)
    for q in (-0.105, 0.105):
        CP.box(bag, 'bois_poignee', c + [0.016, 0, q], (0.150, 0.016, 0.007), ((0, 1.0, 0), (0, 0, 1.0), (1.0, 0, 0)))
    K.rope(bag, 'corde', [c + [0.018, 0, -0.100], c + [0.034, 0, -0.088], (-0.006, 0, -0.054), (0, 0, -0.030), (0, 0, 0.030), (-0.006, 0, 0.054), c + [0.034, 0, 0.088], c + [0.018, 0, 0.100]], 0.0085, 20, 7)
    for q in (-0.112, 0.112):
        K.ball(bag, 'corde', c + [-0.010, 0, q * 0.86], 0.0125, (1.0, 0, 0), 5, 8, 0.8)
    h.add('objet_g', bag, 'couvercle', 45, sheets=W.FACES)
    bag = L.Kitbag()                                                        # couteau de cuisine au bout d'un manche
    W.lashed_knife(bag, butt=0.995, tip=-0.960, seed=4)
    h.add('objet', bag, 'lance', 45)

    # peinture
    moutarde = (138, 108, 60)
    s = {k: broigne.spot(*v) for k, v in {'a': (1.18, 0.55), 'b': (0.90, -0.70), 'c': (1.10, 2.8)}.items()}
    h.recipes['laine_moutarde'] = lambda t: Mt.cloth(t, moutarde, (112, 86, 48), 'serge', 0.0030, wear=0.6, dirt=0.5, dirt_at=Mt.low(0.58, 0.80), nap=0.3, seed=221)

    def broigne_(t):
        c, hh = Mt.leather(t, (62, 42, 28), (128, 92, 58), 0.0, seed=22, creases=0.7)
        c, hh = W.riveted(t, c, hh, gap=(0.070, 0.082), r=0.0066, color=((70, 66, 62), (156, 148, 138)), triple=False, plates=True, wide=broigne.wide)
        for k, (key, ds, dv, turn) in enumerate((('a', 0.095, 0.080, 0.2), ('b', 0.110, 0.095, -0.15), ('c', 0.12, 0.10, 0.1))):
            c, hh = Mt.patch(t, c, hh, *s[key], ds, dv, ((104, 74, 48), (74, 52, 36), (112, 84, 56))[k], 4 + k, wide=broigne.wide, turn=turn, thread=(196, 180, 146))
        return c, hh
    h.recipes['cuir_broigne'] = broigne_
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (44, 31, 23), (86, 61, 41), 0.0, seed=23)
    genou = braie.spot(-0.400, 0.1)

    def braie_(t):
        c, hh = Mt.cloth(t, (92, 88, 78), (70, 68, 62), 'serge', 0.0030, wear=0.7, dirt=0.5, seed=223)
        return Mt.patch(t, c, hh, *genou, 0.120, 0.110, (112, 94, 66), 3, wide=braie.wide, turn=0.12, thread=(196, 180, 146))
    h.recipes['laine_braie'] = braie_
    h.recipes['laine_bande'] = lambda t: Mt.cloth(t, (122, 112, 92), (98, 90, 74), 'toile', 0.0026, wear=0.6, dirt=0.6, seed=224)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (54, 38, 28), (112, 80, 54), 5, mud=0.6, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (56, 39, 27), (116, 82, 53), 0.032, stitch=0.0, seed=24)
    h.recipes['cuir_bout'] = lambda t: Mt.leather(t, (56, 39, 27), (116, 82, 53), 0.030, stitch=0.0, seed=24)
    h.recipes['lin_musette'] = lambda t: Mt.cloth(t, (150, 136, 106), (126, 114, 90), 'toile', 0.0030, wear=0.5, dirt=0.4, seed=225)
    h.recipes['metal_etain'] = lambda t: Mt.metal(t, (92, 90, 84), (182, 178, 166), 25, polish=0.6, tarnish=(62, 60, 56), amount=0.35)
    h.recipes['metal_cercle'] = lambda t: M.iron(t, (66, 62, 58), (132, 124, 114), rust=W.ROUILLE, amount=0.55, seed=26)

    def echarpe(t):
        c, hh = Mt.cloth(t, SAUGE, (82, 92, 70), 'maillon', 0.0050, wear=0.3, seed=226)
        a = np.arctan2(t.P[:, 0], -t.P[:, 2] + 0.01) / 0.42
        k = np.where(t.P[:, 1] > 1.462, a, (1.462 - t.P[:, 1]) / 0.048)
        x = k - np.floor(k)
        c = L.mix(c, np.asarray(CREME, F) * (0.92 + 0.12 * Mt.noise(t, 160, 2, 4))[:, None], L.step(0.52, 0.55, x) * L.step(0.93, 0.90, x) * 0.95)
        return c, hh
    h.recipes['laine_echarpe'] = echarpe

    def craie(x, y, t):                                                     # une tour dessinée à la craie
        c = np.tile(np.asarray((138, 100, 64), F), (len(x), 1))
        n = L.pmap(lambda p: L.fbm(p, 1.0, 3, 7), np.stack([x * 34, y * 34, 0 * x], 1).astype(F))
        u, v = x + 0.004 * n, y + 0.004 * n - 0.004
        line = np.maximum(W.tower(u, v, 0.128, 0.0062), 0.55 * W.tower(u * 1.04 - 0.002, v * 1.03 + 0.003, 0.128, 0.0042))
        g = L.pmap(lambda p: L.gnoise(p, 8), np.stack([x * 420, y * 420, 0 * x], 1).astype(F))
        return L.mix(c, (222, 216, 200), line * np.clip(0.72 + 0.6 * g, 0, 1))
    h.recipes['bois_bouclier'] = W.field_of(craie, wood=((92, 62, 38), (156, 112, 70)), plank=0.072, center=(0.215, 0.0), span=0.215, chip=-0.30, cuts=3, seed=9)
    W.forge(h, rust=0.55, seed=40)
    h.cord_swatch('lacet', (60, 46, 34), (134, 104, 72))
    upright(h, [-0.365, 1.030, -0.200], [-0.35, -0.35, 0.90], chest=[-0.02, 0.03, 0.02], head=[-0.02, 0.16, 0.05], pieds=[[-0.120, 0, -0.03], [0.125, 0, 0.03]], pointes=[[0, 0.06, 0], [0, -0.10, 0]])
    h.finish(out, 'La recrue au casque trop grand', "Engagé hier. Casque de son oncle, couteau de cuisine ficelé au bout d'un manche, couvercle de tonneau, écharpe tricotée par sa mère.", tete=(0.0, 1.680, -0.02), rayon=0.258)


# --- 9.3 -----------------------------------------------------------------------------

def conch(h, piece='objet_g', tris=1100, seed=1):
    """Conque marine tenue par son embouchure : la spire dans le poing, la gueule en bas, tournée
    vers les doigts (-x)."""
    f = L.Field(L.ticks(-0.092, 0.084, 0.0027 * h.step), L.ticks(-0.084, 0.084, 0.0027 * h.step), L.ticks(-0.050, 0.245, 0.0027 * h.step))
    q = np.linspace(0, 1, 90)
    g = 0.10 ** (1 - q)                                                     # taille du tour, de la pointe à la gueule
    a = 4.6 * math.tau * (q - 1) + 2.2
    P = np.stack([np.cos(a) * 0.027 * g, np.sin(a) * 0.027 * g, -0.034 + 0.196 * (g - g[0]) / (1 - g[0])], 1)
    for k in range(0, 80, 10):                                               # tour après tour, pour garder les sutures
        f.path(P[k:k + 12], 0.0435 * g[k:k + 12], 0.0022, 14)
    f.path([(0, 0, 0.150), (0.004, 0, 0.196), (0.010, 0.004, 0.236)], [0.040, 0.024, 0.008], 0.018, 12)
    lip = [(-0.052 + 0.012 * math.cos(b) ** 2, 0.031 * math.cos(b), 0.150 + 0.060 * math.sin(b)) for b in np.linspace(0, math.tau, 20)]
    f.path(lip, np.full(20, 0.0085), 0.010, 30)
    f.push(lambda p, n: (0.0016 * np.maximum(np.sin(np.arctan2(p[:, 1], p[:, 0]) * 7 + p[:, 2] * 40), 0) ** 2 * L.step(0.0, 0.10, p[:, 2]) + 0.0008 * L.fbm(p, 60, 2, seed)).astype(F))
    f.ell((-0.060, 0.0, 0.150), (0.036, 0.025, 0.053), 0.006, op='cut')
    h.pieces.setdefault(piece, []).append(f.object('conque', 'os_conque', tris))
    bag = L.Kitbag()                                                        # embouchure de laiton et prise de cuir
    O.lathe(bag, 'cuir_brassard', (0, 0, -0.030), (0, 0, -1.0), [(0.0155, -0.012), (0.0165, 0.0), (0.0150, 0.020), (0.0140, 0.040)], 10)
    O.lathe(bag, 'metal_garde', (0, 0, -0.064), (0, 0, -1.0), [(0.0145, 0.0), (0.0155, 0.002), (0.0120, 0.012), (0.0105, 0.024), (0.0150, 0.036), (0.0165, 0.039), (0.0140, 0.041), (0.0040, 0.034)], 12)
    CP.lash(bag, 'lacet', (0, 0, -0.022), (0, 0, 1.0), 0.0155, turns=4, cord=0.0024)
    h.add(piece, bag, 'embouchure', 55)


def shell_paint(t):
    """Conque : crème et brun en bandes le long de la spire, nacre rosée dans la gueule."""
    c, hh = W.ivory(t, 64, (150, 118, 84), (222, 206, 172))
    n = Mt.noise(t, 46, 3, 65)
    z, b = t.P[:, 2], np.arctan2(t.P[:, 1], t.P[:, 0])
    band = L.step(0.15, 0.65, np.sin(np.log(np.clip(z + 0.050, 0.005, 1)) * 12.6 - b * 1.0 + 0.9 * n) * 0.5 + 0.5)
    c = L.mix(c, (118, 78, 50), band * L.step(-0.25, 0.35, np.sin(b * 7 + z * 40) + 0.7 * n) * 0.80)
    c = c * (1 + 0.10 * np.sin(z * 900 + 3 * n))[:, None]
    inside = np.hypot(t.P[:, 1] / 0.027, (z - 0.150) / 0.055) < 1.0
    m = inside * L.step(0.004, -0.014, t.P[:, 0])
    return L.mix(c, L.mix((186, 122, 98), (232, 200, 176), np.clip(0.55 + 0.8 * n, 0, 1)), m), hh * (1 - m)


def seal(t, low=(96, 89, 78), high=(170, 162, 145), spot=(50, 45, 40), seed=0):
    """Peau de phoque : poil ras argenté, taches sombres irrégulières, plus serrées vers le haut."""
    n, f = Mt.noise(t, 9, 3, seed + 2), Mt.noise(t, 58, 3, seed + 3)
    d1, d2, k = L.pmap(lambda p: L.cells(p, 42, seed + 1), t.P + (0.007 * np.stack([f, Mt.noise(t, 50, 2, seed + 5), n], 1)).astype(F))
    c = L.mix(low, high, np.clip(0.52 + 0.50 * n + 0.16 * f, 0, 1))
    size = np.clip(0.16 + 0.34 * k, 0.05, 0.42)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.08, 255), L.step(size + 0.20, size + 0.08, d1) * 0.35)
    c = L.mix(c, spot, L.step(size + 0.05, size - 0.05, d1) * 0.80)
    hair = L.pmap(lambda p: L.gnoise(p, seed + 4), np.stack([t.V * 1300, t.S * 130, 0 * t.S], 1).astype(F)) * t.fine(0.0011)
    return c * (1 + 0.18 * hair)[:, None], 0.0003 * hair


def guetteuse(draft, out):
    h = B.Habitant('09-milicien-3', {'sex': 'f', 'muscle': 0.45, 'fat': 0.05, 'shoulders': 8}, {
        **V.FEMME, 'age': 0.42, 'soft': 0.50, 'nose': 0.96, 'nose_long': 1, 'hump': 1.3, 'nose_wide': 1.0, 'cheekbone': 1.28, 'squint': 0.32, 'smile': 0.02, 'mouth': 24, 'lip_up': 0.88, 'jaw': -1, 'jawline': 0.45, 'chin': 0.5,
        'brow': 0.55, 'fold': 0.32, 'bag': 0.32, 'slant': 0.12}, 'mat', 93, draft)
    hd = h.head
    sel = ((106, 84, 58), (164, 138, 102), (208, 186, 146))
    h.visage(red=0.75, freckles=0.45, tired=0.25, spots=0.25, brows=(98, 74, 50), brow_size=1.15, look=(0.14, 0.02), eyes=dict(iris=((112, 134, 138), (62, 84, 92), (142, 138, 108)), red=0.20))
    Q.hair(h, 'tete', sel, line=[(-20, 30), (30, 48), (60, 62), (100, 66)], thick=5, length=0.046, gap=0.0125, size=0.0088, curl=0.004, sway=0.4, tris=300, style='raie', part=6, want=lambda v: (lambda x, y, z: (z > 30) & (np.hypot(x / 55, (y + 8) / 77) < 1))(*hd.local(v)))
    capuche, bord = Q.hood(h, 'poil_ras', opening=(63.0, 84.0, -8.0), thick=12.0, back=20.0, low=-156.0, tris=1500, folds=0.5, seed=5)
    D.fur(h, 'tete', 'bord_capuche', bord, 0.0135, ARGENTE, way=(0, -0.35, 0), rows=(-0.2, 0.7, 1.6), back=0, teeth=0.0130, length=1.9, out=0.55, seed=7)
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0165, red=0.7, veins=0.5, dirt=0.2)

    pull = h.wear(1.496, 1.05, neck=E.neckline(-0.024, 0.012), fabric='laine', ease=0.09, stretch=1.03, flare=0.02, m=108, seed=230, frames=30, lift=0.004)
    manteau = h.wear(1.482, 0.560, belt=(0.990, 0.026), neck=E.neckline(-0.050, 0.004), fabric='cuir', ease=0.12, stretch=1.03, flare=0.115, m=136, seed=231, lift=0.010)
    h.garment(pull, 'laine_pull', (420, 0), name='pull', collar=0.022, show=0)
    ourle, _ = D.dags(manteau, 30, 0.030, 'feston')
    h.garment(ourle, 'cuir_ecaille', (1900, 1900), 0.990, 'manteau', hem=0.005, collar=0.012, hem_mat='cuir_passepoil', collar_mat='cuir_passepoil')
    h.tuck(pull)
    h.tuck(manteau, 0.018, 0.040, 'torse', 'pull_haut')
    manche = h.arm_cloth((0.078, 0.074, 0.070, 0.064, 0.050), 'laine', to=-0.440, ease=0.12, stretch=1.12, seed=33)
    serre = W.cinch(manche, -0.070, -0.182, 0.0495, 0.0390, EL)
    h.sleeve(manche, 'laine_pull', (850, 620), cuff=0.026)
    bag = L.Kitbag()
    W.bracer(bag, 'cuir_brassard', serre, -0.070, -0.182, 0.0, rim='cuir_passepoil', laces='lacet', seam=2.2)
    h.add('avant_bras_d', bag, 'brassards', 45)
    braie = h.leg_cloth((0.090, 0.086, 0.078, 0.070, 0.060), 'laine', to=-0.600, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (380, 380), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.290, (880, 620), width=0.94, long=0.95, loose=0.004, cuff=0.0, calf=1.06)
    ring = []
    for a in np.linspace(0, math.tau, 22, endpoint=False):
        d = np.array([math.sin(a), 0, -math.cos(a)])
        p = f.cast(np.array([0, C.GROUND + 0.282, 0.004]) + d * 0.16, -d)
        ring.append(p if p is not None else np.array([0, C.GROUND + 0.282, 0.004]) + d * 0.060)
    D.fur(h, 'tibia_d', 'bottes', K.smooth_line(np.array(ring), 2, True), 0.0150, ARGENTE, closed=True, rows=(-0.2, 0.8, 1.7), back=1, teeth=0.0150, length=1.9, seed=4)
    bag = L.Kitbag()                                                        # lanières croisées sur la botte
    tige = W.on_field(f)
    for s_ in (-1, 1):
        a = np.linspace(0, math.tau * 1.5, 24)
        pts = np.array([tige(C.GROUND + 0.100 + 0.150 * q / a[-1], s_ * q, 0.0024) for q in a])
        L.tube(bag, 'lacet', pts, 0.0032, 5)
    h.add('tibia_d', bag, 'lanieres', 60)

    env = h.envelope([manteau])
    h.rope_belt(env, 0.990, 0.0068, turns=3, knot=0.26, ends=(0.20, 0.15), seed=6)
    bag = L.Kitbag()                                                        # flotteurs de liège et hameçons à la ceinture
    for a in (-0.42, -0.66, 0.62):
        n, s = out_at(a)
        p = env.around(0.955, a) + n * 0.024
        K.rope(bag, 'corde', [p + [0, 0.030, 0] - n * 0.010, p + [0, 0.004, 0], p - [0, 0.040, 0]], 0.0026, 6, 5)
        K.floats(bag, 'liege', [(p - [0, 0.030, 0], (0, 1.0, 0)), (p - [0, 0.076, 0], (0.05, 1.0, 0))], 0.0185, 0.022)
    for k, a in enumerate((-0.94, -1.10, -1.26)):
        n, s = out_at(a)
        K.hook(bag, 'metal_hamecon', env.around(0.905 - 0.006 * k, a) + n * 0.010, (0, 1.0, 0), n * 0.4 + s, 0.050, 0.0022)
    h.add('bas', bag, 'flotteurs', 55)
    W.scabbard(h, env, angle=1.12, y=0.930, long=0.215, lean=0.05, wide=0.0200, slings=False, name='couteau', hilt=dict(grip=0.096, guard=0.018, wide=0.0150, pommel='noix'))
    toggles(h, env, np.linspace(1.310, 1.065, 4))
    collet = D.mantle(h, env, top=1.514, low=1.335, fabric='cuir', side=0.60, front=0.92, back=1.0, flare=0.030, seed=234, lift=0.011)
    D.sheet(h, collet, 'poil_ras', 'torse', 900, 'collet', hem=0.006, thick=0.0045, edges='low', hem_mat='cuir_passepoil', deep=0.030)
    env = h.envelope([manteau, collet])

    bag = L.Kitbag()                                                        # la ligne du harpon, lovée en bandoulière
    for k in range(5):
        dx, up = (k - 2) * 0.0125, 0.007 + 0.010 * (k % 2)
        way = [env.top(0.112 + dx, 0.010), env.front(0.100 + dx, 1.390), env.front(0.018 + dx, 1.240), env.front(-0.080 + dx, 1.105), env.around(1.030 + dx, -1.10), env.around(1.010 + dx, -1.75), env.around(1.040 + dx, -2.40), env.back(-0.020 + dx, 1.180), env.back(0.066 + dx, 1.320)]
        line = L.spline(np.array([v for v in way if v is not None] + [way[0]]), 60)[:-1]
        K.closed_tube(bag, 'corde', K.smooth_line(env.settle(line, up), 2, True), 0.0060, 5, None, ref=K.CORD)
    h.add('torse', bag, 'ligne', 70)
    for sgn in (-1, 1):
        pts = [hd.at(sgn * 54, -52, 24), hd.at(sgn * 50, -84, 46), hd.at(sgn * 50, -122, 62)] + [env.front(sgn * x, y) + [0, 0, -0.016] for x, y in ((0.078, 1.410), (0.092, 1.320), (0.090, 1.225))]
        pts = L.spline(np.array(pts), 26)
        nom = 'natte_%s' % ('d' if sgn > 0 else 'g')
        Q.braid(h, 'torse', nom, pts, 0.0128, 7.0, sel, taper=0.72, up=(0, 0, -1), tris=470)
        Q.braid_end(h, 'torse', pts[-1], (0, -1.0, -0.05), tie='corde', size=0.92, name='bout_' + nom, colors=sel)
        bag = L.Kitbag()
        for i in (15, 20):                                                  # perles d'os
            K.ball(bag, 'os_perle', pts[i], 0.0128 - 0.0005 * (i - 15), L.unit(pts[i + 1] - pts[i - 1]), 5, 9, 0.7)
        h.add('torse', bag, 'perles_' + nom, 60)

    bag = L.Kitbag()
    W.harpoon(bag, butt=1.000, tip=-1.060, metal='metal_lance', seed=3)
    h.add('objet', bag, 'harpon', 45)
    conch(h)

    # peinture
    W.forge(h, rust=0.50, seed=60)
    h.recipes['poil_ras'] = lambda t: seal(t, seed=3)
    h.recipes['cuir_ecaille'] = W.scales((66, 70, 64), (160, 160, 142), wide=manteau.wide / round(manteau.wide / 0.040), row=0.0300, seed=7, stitch=(186, 172, 138))
    h.recipes['laine_pull'] = lambda t: Mt.cloth(t, (152, 138, 110), (130, 117, 92), 'maillon', 0.0056, wear=0.5, dirt=0.25, seed=232)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (58, 62, 64), (46, 50, 52), 'serge', 0.0030, wear=0.5, dirt=0.4, seed=233)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (54, 44, 36), (112, 92, 72), 6, mud=0.45, ground=C.GROUND)
    h.recipes['cuir_brassard'] = lambda t: Mt.leather(t, (58, 46, 36), (116, 92, 66), 0.0, seed=61, creases=0.6)
    h.recipes['cuir_passepoil'] = lambda t: Mt.leather(t, (44, 35, 28), (88, 70, 52), 0.0, seed=62)
    h.recipes['os_perle'] = h.recipes['os_bouton'] = lambda t: W.ivory(t, 63)
    h.recipes['os_conque'] = shell_paint
    h.swatches['liege'] = T.Swatch(M.cork_tile((94, 62, 40), (170, 122, 82), 3), 1.0, 1.0, 1.3, unit=True)
    h.recipes['metal_hamecon'] = lambda t: M.iron(t, (70, 66, 62), (146, 138, 128), rust=W.ROUILLE, amount=0.4, seed=66)
    h.cord_swatch('lacet', (50, 40, 32), (116, 92, 66))
    upright(h, [-0.235, 1.110, -0.300], [-0.75, -0.55, 0.65], chest=[0.0, 0.04, 0.0], head=[0.04, -0.14, -0.02], pieds=[[-0.140, 0, -0.03], [0.140, 0, 0.04]], pointes=[[0, 0.26, 0], [0, -0.30, 0]])
    h.finish(out, 'La guetteuse des grèves', "Elle surveille la mer et sonne la conque dès qu'une voile approche. Cotte d'écailles, capuche de phoque, harpon et sa ligne.", tete=(0.0, 1.665, -0.02), rayon=0.245)


ARGENTE = ((74, 68, 60), (134, 126, 112), (190, 180, 160))


def toggles(h, env, ys, mat='os_bouton', cord='lacet'):
    """Brandebourgs de marin : une olive d'os et deux ganses de cordon."""
    bag = L.Kitbag()
    for y in ys:
        p = env.front(0.0, y)
        n = env.normal([p])[0].astype(float)
        L.tube(bag, mat, [p + n * 0.008 + [x, 0, 0] for x in (-0.020, -0.014, 0.014, 0.020)], [0.0020, 0.0052, 0.0052, 0.0020], 7)
        for s in (-1, 1):
            q = env.front(s * 0.052, y)
            K.rope(bag, cord, [p + n * 0.006 + [s * 0.004, 0.004, 0], (p + q) / 2 + n * 0.006 + [0, 0.006, 0], q + n * 0.003, (p + q) / 2 + n * 0.006 - [0, 0.006, 0], p + n * 0.006 + [s * 0.004, -0.004, 0]], 0.0022, 12, 4)
    h.add('torse', bag, 'brandebourgs', 60)


if __name__ == '__main__':
    B.main(9, 'milicien', {1: sergent, 2: recrue, 3: guetteuse})
