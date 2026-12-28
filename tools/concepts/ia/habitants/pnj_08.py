"""PNJ 8, le riche marchand : trois nouveaux choix.
8.1 Le marchand d'épices, 8.2 Le marchand de fourrures, 8.3 La maîtresse des soies."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import colportage as CP
import drapes as D
import negoce as N
import objets as O
import visage as V
from pnj_05 import out_at
from pnj_06 import buttons

OR = (176, 146, 92)


def gold(h, *names, low=(112, 82, 40), high=(226, 184, 108), seed=5):
    for n in names or ('metal_or',):
        h.recipes[n] = lambda t: Mt.metal(t, low, high, seed)


# --- 8.1 -----------------------------------------------------------------------------

def epices(draft, out):
    h = B.Habitant('08-marchand-1', {'muscle': -0.05, 'fat': 0.80, 'shoulders': 2}, {
        'age': 0.66, 'fat': 0.40, 'nose': 1.12, 'nose_wide': 1.16, 'nose_long': 3, 'hump': 1.1, 'smile': 0.90, 'squint': 0.35, 'bag': 0.45, 'hood': 0.40, 'fold': 0.45, 'brow': 0.6, 'cheekbone': 1.10, 'mouth': 25, 'lip_up': 0.90, 'lip_low': 1.05,
        'ear': 1.08, 'eye': 1.05}, 'brun', 81, draft)
    hd = h.head
    h.visage(hide=lambda v: hd.local(v)[1] > 68, red=0.3, tired=0.3, spots=0.3, brows=(150, 138, 120), brow_grey=0.9, brow_size=1.55, look=(0.10, -0.03), eyes=dict(iris=((76, 52, 32), (40, 28, 20), (112, 80, 48)), red=0.15))
    blanc = ((112, 100, 84), (164, 150, 128), (204, 190, 164))
    calotte = Q.beanie(h, 'soie_calotte', front=58, side=38, back=6, tall=9, thick=4.5, slouch=0, roll=11, tris=950, roll_mat='soie_calotte_bord')
    Q.hair(h, 'tete', blanc, line=[(-120, -84), (-60, -70), (-10, -30), (14, 2), (30, 40), (60, 66)], thick=4, length=0.030, gap=0.0098, size=0.0070, hat=calotte, tuck=6, curl=0.004, sway=0.40, tris=420, want=lambda v: hd.local(v)[1] < 40)
    Q.beard(h, 'barbe', blanc, thick=7, long=34, wide=0.98, top=3, length=0.050, curl=0.0032, gap=0.0125, size=0.0088, mustache=1.40, seed=4, tris=640)
    bag = L.Kitbag()                                                        # bouton de perle au sommet, anneau d'oreille
    p = calotte.cast(hd.at(0, 260, -12), hd.at(0, 0, -12) - hd.at(0, 100, -12))
    K.ball(bag, 'metal_or', p + [0, 0.004, 0], 0.0088, (0, 1, 0), 4, 9, 0.8)
    K.ball(bag, 'perle', p + [0, 0.013, 0], 0.0052, (0, 1, 0), 4, 8)
    lobe = hd.field.cast(hd.at(-130, -33, -7), hd.at(0, 0, 0) - hd.at(-100, 0, 0))
    lobe = hd.at(-78, -33, -7) if lobe is None else lobe
    K.closed_tube(bag, 'metal_or', [lobe + [-0.003, -0.010 + math.cos(a) * 0.0105, math.sin(a) * 0.0105] for a in np.linspace(0, math.tau, 12, endpoint=False)], 0.0018, 5, (1, 0, 0))
    h.add('tete', bag, 'bijoux', 70)
    h.hands('poing', 'poing', bar=0.0062, bar_left=0.0125, veins=0.5)
    h.finger_ring('annulaire', stone='verre_rubis', big=1.2)
    h.finger_ring('index')
    h.finger_ring('majeur', left=True, stone='verre_rubis', big=1.2)

    chemise = h.wear(1.502, 1.05, neck=E.neckline(-0.014, 0.012), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=190, frames=30, lift=0.004)
    robe = h.wear(1.484, 0.150, belt=(0.985, 0.060), neck=E.neckline(-0.050, 0.008, point=0.034), fabric='soie', ease=0.11, stretch=1.03, flare=0.120, m=136, seed=191, lift=0.010)
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.018, show=0)
    h.garment(robe, 'soie_robe', (1300, 1900), 0.985, 'robe', hem=0.014, collar=0.012, hem_mat='soie_galon', collar_mat='soie_galon')
    h.tuck(chemise)
    h.tuck(robe, 0.018, 0.040, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.070, 0.068, 0.066, 0.062, 0.045), 'soie', to=-0.460, ease=0.10, stretch=1.12, seed=17)
    h.sleeve(manche, 'soie_manche', (0, 520), name='manche', cuff=0.024, cuff_mat='soie_galon', head_rows=manche.row(EL + 0.02))
    h.hose((150, 128, 92), shoe=0.060)
    C.shoe(h, 'cuir_babouche', 'soulier', 0.058, (850, 0), width=0.98, point=0.042)

    env = h.envelope([chemise, robe])
    lows = N.sash(h, env, y=0.985, wide=0.098, mat='soie_ceinture', ridges=4, knot=0.42, ends=((0.42, 0.075), (0.34, 0.068)), seed=3)
    bag = L.Kitbag()
    N.tassels(bag, 'cordon_or', lows, count=7)
    h.add('torse', bag, 'franges', 60)
    env1 = h.envelope([chemise, robe])
    ouvert = lambda y: 0.46 + 0.34 * np.clip((1.02 - y) / 0.75, 0, 1) + 0.12 * np.clip((y - 1.36) / 0.12, 0, 1)
    manteau = D.vest(h, env1, top=1.502, low=0.235, gap=ouvert, fabric='drap', m=128, step=0.0115, seed=193, lift=0.016, flare=0.170, belt=None)
    angle = lambda v: np.arctan2(np.abs(v[:, 0]), -v[:, 2])
    for piece in ('torse', 'bas'):                                          # sous le manteau, la robe ne se voit pas
        D.bare(h, piece, 'robe', lambda v: np.maximum.reduce([ouvert(v[:, 1]) + 0.22 - angle(v), (0.275 - v[:, 1]) * 6, (v[:, 1] - 1.40) * 6]))
    manteau = h.sew(manteau)                                                # ses manches larges, cousues à lui
    h.cut_armholes(D.sheet(h, manteau, 'drap_manteau', 'torse', 2000, 'manteau', hem=0.018, thick=0.005, edges='low,high,sides', hem_mat='soie_galon', lining='soie_doublure'), manteau.hole)
    large = h.arm_cloth((0.080, 0.084, 0.094, 0.104, 0.112), 'drap', to=-0.372, ease=0.10, stretch=1.02, seed=18, on=manteau)
    D.hang(large, start=EL + 0.040, over=0.075, narrow=0.45, arm=0.052, wave=0.004)
    h.sleeve(large, 'drap_manche', (760, 520), name='manche_large', cuff=0.018, cuff_mat='soie_galon', lined=0.10)
    D.bare(h, 'torse', 'manteau_envers', lambda v: np.maximum(ouvert(v[:, 1]) + 0.42 - angle(v), (0.60 - v[:, 1]) * 4))
    h.beneath(manteau, 'torse', 'ceinture_etoffe', gap=0.004)
    env2 = h.envelope([chemise, robe, manteau])

    # l'éventaire : casiers d'épices, poignées, sangle de cou
    z = min(float(env2.front(x, 1.045)[2]) for x in (-0.12, 0.0, 0.12)) - 0.136
    f = N.Frame((0.0, 1.040, z), (0, 0.955, -0.30))
    bag = L.Kitbag()
    places = N.tray(bag, f, half=(0.202, 0.118), tall=0.040, cols=4, rows=2, seed=2)
    for s in (-1, 1):                                                       # poignées tournées aux deux bouts
        O.lathe(bag, 'bois_plateau', f(s * 0.224, -0.020, 0.060), (0, 1.0, 0.0), [(0.0005, -0.052), (0.0125, -0.050), (0.0140, -0.040), (0.0095, -0.030), (0.0118, 0.0), (0.0122, 0.030), (0.0096, 0.062), (0.0140, 0.072), (0.0155, 0.084), (0.0095, 0.094), (0.0005, 0.095)], 9)
        CP.box(bag, 'bois_plateau', f(s * 0.213, 0.004, 0.060), (0.012, 0.006, 0.014), f.axes)
        a, b = f(s * 0.207, 0.036, -0.085), env2.front(s * 0.118, 1.335)
        L.tube(bag, 'cuir_sangle', [a, (a + b) / 2 + [s * 0.012, 0.010, -0.012], b + [0, 0, -0.006]], [0.0036, 0.0036, 0.0036], 6, n=9, flat=3.4, up=(s * 0.8, 0.2, -0.6))
        K.ball(bag, 'metal_or', a + [s * 0.004, 0.002, 0], 0.0062, (s, 0, 0), 3, 7)
    N.cinnamon(bag, places[5] + f.up * 0.026, (0.9, 0.18, -0.25), (0, 1, 0), 6, 0.078, 0.0050, seed=3)
    N.scoop(bag, places[1] + f.up * 0.022, L.unit(np.array([0.25, 0.80, -0.35])), (0, 0.2, 1.0))
    h.add('torse', bag, 'eventaire', 50)
    bag = L.Kitbag()
    way = [env2.front(-0.118, 1.335), env2.front(-0.108, 1.430), env2.top(-0.092, 0.0), env2.back(-0.060, 1.470), env2.back(0.0, 1.455), env2.back(0.060, 1.470), env2.top(0.092, 0.0), env2.front(0.108, 1.430), env2.front(0.118, 1.335)]
    K.strap(bag, 'cuir_sangle', env2, np.array([v for v in way if v is not None]), 0.024, 0.0045, 0.003, 40, smooth=4)
    h.add('torse', bag, 'sangle_cou', 50)

    planche = N.board(f, (92, 54, 35), (142, 92, 60), 3)
    bag = L.Kitbag()                                                        # le trébuchet : safran contre poids de laiton
    N.balance(bag, tip=0.10, load=('poids', 'epice_safran'))
    h.add('objet', bag, 'trebuchet', 50)

    # peinture
    safran, canard, prune = (164, 108, 44), (40, 66, 62), (78, 42, 52)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, (196, 184, 156), (172, 160, 132), 'toile', 0.0018, wear=0.1, seed=190)
    raies = Mt.several(Mt.damask((200, 142, 62), 0.105), Mt.stripes((120, 52, 36), 0.092, 0.075))
    h.recipes['soie_robe'] = lambda t: N.silk(safran, (138, 88, 36), 191, 0.45, raies)(t)
    h.recipes['soie_manche'] = lambda t: N.silk(safran, (138, 88, 36), 192, 0.45, Mt.stripes((120, 52, 36), 0.046, 0.12))(t)
    h.recipes['soie_galon'] = lambda t: Mt.cloth(t, OR, (146, 118, 72), 'serge', 0.0016, seed=194)
    h.recipes['soie_doublure'] = lambda t: Mt.cloth(t, (124, 60, 46), (104, 50, 40), 'toile', 0.0016, seed=195)
    h.dense['soie_doublure'] = 0.4
    fleurons = Mt.damask((58, 90, 82), 0.120)

    def manteau_(t):
        c, hh = Mt.cloth(t, canard, (32, 54, 52), 'serge', 0.0024, wear=0.15, nap=0.6, seed=193, pattern=fleurons)
        c, hh = Mt.embroidery(t, c, hh, manteau.hem_at(t, 0.058), 0.052, 'grecque', OR, None, cell=0.050, edge=OR)
        return Mt.embroidery(t, c, hh, manteau.hem_at(t, 0.108), 0.026, 'losanges', OR, None, cell=0.030)
    h.recipes['drap_manteau'] = manteau_

    def manche_(t):
        c, hh = Mt.cloth(t, canard, (32, 54, 52), 'serge', 0.0024, wear=0.15, nap=0.6, seed=196, pattern=fleurons)
        return Mt.embroidery(t, c, hh, large.hem_at(t, 0.042), 0.034, 'losanges', OR, None, wide=large.wide, cell=0.036, edge=OR)
    h.recipes['drap_manche'] = manche_
    h.recipes['soie_ceinture'] = N.silk(prune, (62, 34, 42), 197, 0.6, Mt.stripes(OR, 0.030, 0.10, axis='S'))
    coords = Q.cloth_coords(hd)

    def calotte_(t):
        c, hh = N.silk(prune, (62, 34, 42), 198, 0.4)(t)
        for at, wide, motif, cell in ((0.034, 0.020, 'points', 0.020), (0.066, 0.030, 'losanges', 0.030), (0.100, 0.024, 'etoiles', 0.026)):
            c, hh = Mt.embroidery(t, c, hh, at, wide, motif, OR, None, cell=cell, edge=OR if motif == 'losanges' else None)
        return c, hh
    h.recipes['soie_calotte'] = lambda t: Q.painted(coords, calotte_)(t)
    h.recipes['soie_calotte_bord'] = h.recipes['soie_galon']
    h.recipes['bois_plateau'] = planche
    h.recipes['epice_tas'] = N.spices()
    h.dense['epice_tas'] = 1.7
    h.recipes['epice_safran'] = lambda t: (L.mix((150, 40, 18), (208, 88, 32), np.clip(0.5 + 0.8 * Mt.noise(t, 420, 2, 3), 0, 1)), np.zeros(len(t), F))
    h.recipes['bois_cannelle'] = lambda t: M.timber(t, (92, 52, 32), (158, 100, 62), 4, axis=0, rings=150, crack=0.3)
    h.recipes['cuir_babouche'] = lambda t: Mt.boot(t, (104, 46, 34), (168, 88, 62), 4, mud=0.06, ground=C.GROUND)
    h.recipes['cuir_sangle'] = lambda t: Mt.leather(t, (58, 38, 28), (120, 82, 54), 0.024, stitch=0.0, seed=9)
    gold(h, 'metal_or', 'metal_bague')
    h.recipes['metal_laiton'] = lambda t: Mt.metal(t, (112, 82, 40), (222, 178, 100), 6)
    h.recipes['verre_rubis'] = lambda t: (L.mix((92, 18, 24), (196, 56, 58), np.clip(0.3 + 0.7 * t.U, 0, 1)), np.zeros(len(t), F))
    h.recipes['perle'] = lambda t: (L.mix((168, 154, 132), (224, 212, 190), np.clip(0.4 + 0.6 * t.U, 0, 1)), np.zeros(len(t), F))
    h.cord_swatch('corde', (92, 70, 48), (156, 124, 84))
    h.cord_swatch('corde_soie', (120, 44, 44), (176, 80, 70))
    h.recipes['cordon_or'] = lambda t: (L.mix((140, 108, 60), (208, 172, 106), np.clip(0.5 + 0.8 * Mt.noise(t, 300, 2, 4), 0, 1)), np.zeros(len(t), F))
    main_d, coude_d = [0.425, 1.315, -0.315], [0.25, -1.0, 0.30]
    haut = f(-0.224, 0.0, 0.060)
    h.pose.update({'mains': [[haut[0], haut[1] + 0.012, haut[2]], main_d], 'coudes': [[-0.95, -0.35, 0.45], coude_d], 'poing': B.grip(main_d, coude_d, 82), 'arme': [0.0, 1.0, 0.0], 'arme_haut': [1.0, 0, 0],
                   'chest': [0.02, 0.0, 0.0], 'head': [-0.04, 0.10, -0.04], 'pieds': [[-0.135, 0, 0.03], [0.140, 0, -0.04]], 'pointes': [[0, 0.30, 0], [0, -0.26, 0]]})
    h.finish(out, "Le marchand d'épices", 'Ses parfums arrivent avant lui. Éventaire de safran, de poivre et de curcuma, trébuchet de laiton, soie rayée et manteau brodé.', tete=(0.0, 1.680, -0.02), rayon=0.250)


# --- 8.2 -----------------------------------------------------------------------------

LOUP = ((58, 48, 40), (112, 98, 80), (170, 152, 126))
RENARD = ((104, 48, 24), (168, 88, 44), (214, 142, 82))
NEIGE = ((150, 136, 116), (194, 180, 154), (222, 210, 186))
ZIBELINE = ((34, 26, 22), (70, 52, 42), (112, 88, 70))


def fourrures(draft, out):
    h = B.Habitant('08-marchand-2', {'muscle': 0.50, 'fat': 0.75, 'shoulders': 12, 'limb': 1.08, 'hand': 1.06}, {
        'age': 0.50, 'fat': 0.40, 'nose': 1.14, 'nose_wide': 1.24, 'nose_long': 1, 'hump': 0.9, 'brow': 1.2, 'cheekbone': 1.18, 'smile': 0.60, 'squint': 0.45, 'fold': 0.42, 'bag': 0.35, 'mouth': 26, 'lip_low': 1.05, 'neck': 1.10, 'chin_wide': 13}, 'pale', 82, draft)
    hd = h.head
    h.visage(hide=lambda v: hd.local(v)[1] > 60, red=1.55, freckles=0.25, tired=0.30, brows=(122, 80, 46), brow_size=1.60, look=(0.12, 0.0), eyes=dict(iris=((92, 116, 128), (52, 74, 88), (134, 130, 100)), red=0.22))
    roux = ((82, 46, 26), (138, 84, 48), (186, 128, 80))
    calotte = Q.beanie(h, 'velours_calotte', front=64, side=54, back=34, tall=38, thick=7, slouch=0, roll=0, tris=700, folds=7)
    N.fur_hat(h, LOUP, y=(35, 16), tall=64, thick=27, fur='loup', seed=2)
    Q.hair(h, 'tete', roux, line=[(-120, -112), (-60, -108), (-10, -70), (14, -24), (30, 30), (60, 60)], thick=6, length=0.074, gap=0.0145, size=0.0110, hat=calotte, tuck=6, curl=0.006, sway=0.30, tris=600, want=lambda v: hd.local(v)[1] < 24)
    Q.beard(h, 'barbe', roux, thick=9, long=48, wide=1.03, top=4, length=0.056, curl=0.0055, gap=0.0150, size=0.0116, mustache=1.55, seed=6, tris=800)
    bag = L.Kitbag()                                                        # agrafe d'or au bord de la toque
    p = hd.at(0, 62, 132)
    K.disc(bag, 'metal_or', p + [0, 0, -0.004], (0, 0.10, -1.0), (0, 1, 0), 0.0190, 0.45, 14, 0.004)
    K.ball(bag, 'ambre', p + [0, 0.001, -0.014], 0.0086, (0, 0, -1), 5, 9, 0.75)
    for k, (ln, lean, bend) in enumerate(((0.205, -0.42, 0.30), (0.165, -0.62, 0.34))):          # deux plumes de faisan
        Q.feather(bag, 'plume_faisan', p + [0.004, 0.006, 0.004], L.unit(np.array([lean, 0.90, 0.30])), (0, 0.2, -1.0), ln, 0.026, bend=bend, curl=0.1, rows=9, seed=3 + k, variant=k)
    h.add('tete', bag, 'agrafe', 60, sheets=('plume_faisan',))
    h.hands('poing', 'poing', bar=0.0140, bar_left=0.0120, red=0.8, veins=0.5)
    h.finger_ring('index', metal='metal_argent')
    h.finger_ring('annulaire', stone='ambre', big=1.3)

    chemise = h.wear(1.502, 1.05, neck=E.neckline(-0.014, 0.012), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=200, frames=30, lift=0.004)
    manteau = h.wear(1.488, 0.340, belt=(0.985, 0.048), neck=E.neckline(-0.034, 0.010), fabric='velours', ease=0.12, stretch=1.03, flare=0.160, m=136, seed=201, lift=0.012)
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.020, show=0)
    h.garment(manteau, 'velours_manteau', (1300, 1700), 0.985, 'manteau', hem=0, collar=0.010, collar_mat='soie_galon')
    h.tuck(chemise)
    h.tuck(manteau, 0.018, 0.040, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.079, 0.077, 0.076, 0.077, 0.074), 'velours', to=-0.440, ease=0.10, stretch=1.045, seed=26)
    h.sleeve(manche, 'velours_manche', (700, 600), cuff=0)
    D.fur(h, 'avant_bras_d', 'poignets', manche.P[-1] + [0, 0.008, 0], 0.0215, LOUP, closed=True, back=1, teeth=0.0150, length=1.9, seed=3, shift=(0, -EL, 0))
    D.fur(h, 'bas', 'ourlet', manteau.P[-1] + [0, 0.014, 0], 0.0230, LOUP, closed=True, rows=(-0.2, 0.8, 1.7), back=0, teeth=0.0185, length=1.9, seed=2)
    braie = h.leg_cloth((0.096, 0.092, 0.085, 0.078, 0.066), 'laine', to=-0.640, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (240, 420), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.240, (880, 480), width=1.06, loose=0.006, cuff=0.0)
    C.laces(h, f, 'lacet', count=4)
    haut = L.Field.cast
    ring = []
    for a in np.linspace(0, math.tau, 20, endpoint=False):                  # tour de fourrure au haut des bottes
        d = np.array([math.sin(a), 0, -math.cos(a)])
        p = haut(f, np.array([0, KN * 0 + C.GROUND + 0.232, 0.0]) + d * 0.16, -d)
        ring.append(p if p is not None else np.array([0, C.GROUND + 0.232, 0]) + d * 0.062)
    D.fur(h, 'tibia_d', 'bottes', K.smooth_line(np.array(ring), 2, True), 0.0170, ZIBELINE, closed=True, rows=(-0.2, 0.8, 1.7), back=1, teeth=0.0165, length=1.9, seed=4)

    env = h.envelope([manteau])
    h.belt(env, 0.985, 0.046, 'cuir_ceinture', buckle={'mat': 'metal_or', 'x': 0.0}, thick=0.0065)
    bag = L.Kitbag()                                                        # plaques d'or de la ceinture
    for a in np.linspace(0.42, math.tau - 0.42, 12):
        n, s = out_at(a)
        p = env.around(0.985, a) + n * 0.0115
        CP.box(bag, 'metal_or', p, (0.0165, 0.0160, 0.0032), (s, (0, 1, 0), n), bevel=0.0024)
    h.add('torse', bag, 'plaques', 50)
    buttons(h, env, 'metal_or', np.linspace(1.235, 1.040, 4), r=0.0092)

    collet = D.mantle(h, env, top=1.512, low=1.232, fabric='cuir', side=0.54, front=0.92, back=1.08, flare=0.035, seed=203, lift=0.010)
    D.sheet(h, collet, 'cuir_peau', 'torse', 500, 'collet', hem=0, thick=0.003, edges='', deep=0.030)
    N.furred(h, 'torse', 'collet', collet, np.linspace(1.262, 1.490, 8), LOUP, length=0.060, teeth=0.0165, lift=0.002, out=0.30, fur='loup', seed=5)
    D.fur(h, 'torse', 'encolure', collet.P[0] + [0, 0.002, 0], 0.0200, LOUP, closed=True, back=1, teeth=0.0150, length=2.0, out=0.40, seed=6)
    env2 = h.envelope([manteau, collet])
    q = [env2.top(-0.100, -0.030), env2.front(-0.098, 1.420), env2.front(-0.068, 1.310), env2.front(0.0, 1.250), env2.front(0.068, 1.310), env2.front(0.098, 1.420), env2.top(0.100, -0.030)]
    line = env2.settle(L.spline(np.array(q), 60), 0.026)
    bag = L.Kitbag()
    N.beads(bag, 'ambre', K.smooth_line(line, 3), r=0.0092, spread=0.55, seed=3, odd=('metal_argent', 5))
    h.add('torse', bag, 'ambre', 60)

    menton = hd.at(0, -168, 72)                                             # la barbe finit en une grosse natte, ferrée d'argent
    pts = [hd.at(0, -128, 78), menton] + [env2.front(0.0, y) + [0, 0, -0.032] for y in (float(menton[1]) - 0.030, 1.265, 1.205)]
    pts = L.spline(np.array(pts), 30)
    Q.braid(h, 'torse', 'natte', pts, 0.0195, 4.6, roux, taper=0.72, up=(0, 0, -1), tris=620)
    Q.braid_end(h, 'torse', pts[-1], (0, -1.0, -0.05), tie='metal_argent', mat='poil_bout', size=1.15, name='bout_natte', colors=roux)
    bag = L.Kitbag()
    for i, r in ((13, 0.0212), (20, 0.0188)):
        ax = L.unit(pts[i + 1] - pts[i - 1])
        O.lathe(bag, 'metal_argent', pts[i] - ax * 0.008, ax, [(r * 0.96, 0.0), (r * 1.08, 0.002), (r * 1.02, 0.008), (r * 1.08, 0.014), (r * 0.96, 0.016)], 12)
    h.add('torse', bag, 'anneaux_barbe', 60)

    for k, (a, colors, tip, ln, r) in enumerate(((-0.62, ZIBELINE, None, 0.270, 0.027), (-0.88, NEIGE, ZIBELINE, 0.240, 0.022), (-1.16, RENARD, NEIGE, 0.310, 0.031))):      # queues à la ceinture
        n, s = out_at(a)
        p = env.around(0.955, a) + n * (r * 0.9)
        low = env.around(0.955 - ln, a) + n * (r * 1.05)
        N.tail(h, 'bas', 'queue_%d' % k, [p, p * 0.6 + low * 0.4 + n * 0.006, low, low - [0, 0.030, 0] + s * 0.006], r, colors, tip, rows=7, teeth=0.0215, length=0.056, seed=7 + k, fur=('zibeline', 'neige', 'renard')[k], up=tuple(n), cap='metal_or')
        bag = L.Kitbag()
        K.rope(bag, 'lacet', [p + [0, 0.010, 0], p + [0, 0.028, 0] - n * r * 0.6], 0.0028, 4, 4)
        h.add('bas', bag, 'lien_%d' % k, 60)

    # la peau de renard qu'il fait admirer : local z descend, y regarde le client
    path = [(0, 0.060, -0.118), (0, 0.034, -0.088), (0, 0.010, -0.050), (0, 0.003, 0.0), (0, 0.006, 0.050), (0, 0.012, 0.130), (0, 0.012, 0.240), (0, 0.010, 0.350), (0, 0.008, 0.440)]
    N.hide(h, 'objet', 'renard', path, (1, 0, 0), (0, 1.0, 0), (0.007, 0.018, 0.029, 0.024, 0.016, 0.018, 0.048, 0.070, 0.077, 0.074, 0.070, 0.076, 0.082, 0.078, 0.052), RENARD, rows=19, length=0.054, teeth=0.0128, seed=11, fur='renard', ears=(0.135, 0.046, 'poil_neige'),
           legs=((0.50, 1, 0.105, 0.019, (0.62, 0.05, 0.78)), (0.50, -1, 0.105, 0.019, (-0.62, 0.05, 0.78)), (0.88, 1, 0.135, 0.022, (0.36, 0.05, 0.93)), (0.88, -1, 0.135, 0.022, (-0.36, 0.05, 0.93))))
    N.tail(h, 'objet', 'queue_renard', [(0, 0.010, 0.420), (0, 0.014, 0.500), (0.004, 0.012, 0.600), (0.010, 0.010, 0.700)], 0.036, RENARD, NEIGE, tip_at=0.76, rows=8, length=0.062, teeth=0.0235, seed=12, fur='renard', up=(0, 1.0, 0), cap=None)

    # peinture
    vin, creme = (86, 38, 36), (190, 176, 148)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (166, 152, 124), 'toile', 0.0018, wear=0.1, seed=200)
    ton = Mt.damask((110, 54, 48), 0.130)

    def manteau_(t):
        c, hh = Mt.cloth(t, vin, (66, 30, 30), 'serge', 0.0024, wear=0.2, dirt=0.2, dirt_at=Mt.low(0.34, 0.50), nap=0.9, seed=201, pattern=ton)
        x, y, on = np.abs(t.P[:, 0]), t.P[:, 1], t.P[:, 2] < 0
        g = np.zeros(len(t), F)
        for y0 in np.linspace(1.235, 1.040, 4):                             # brandebourgs d'or
            d = np.abs(np.hypot(y - y0, 0) - 0.0055)
            g = np.maximum(g, L.step(0.0024, 0.0012, d) * (x < 0.078) * (x > 0.010))
            g = np.maximum(g, L.step(0.0024, 0.0012, np.abs(np.hypot(x - 0.088, y - y0) - 0.0110)))
        g = g * on
        c, hh = L.mix(c, OR, g * 0.95), hh + 0.0009 * g
        return Mt.embroidery(t, c, hh, manteau.hem_at(t, 0.066), 0.036, 'noeuds', OR, None, wide=manteau.wide, cell=0.046, edge=OR)
    h.recipes['velours_manteau'] = manteau_

    def manche_(t):
        c, hh = Mt.cloth(t, vin, (66, 30, 30), 'serge', 0.0024, wear=0.2, nap=0.9, seed=202, pattern=ton)
        return Mt.embroidery(t, c, hh, manche.hem_at(t, 0.062), 0.030, 'noeuds', OR, None, wide=manche.wide, cell=0.040, edge=OR)
    h.recipes['velours_manche'] = manche_
    coords = Q.cloth_coords(hd)
    velours = lambda t: Mt.cloth(t, (66, 40, 52), (52, 32, 42), 'serge', 0.0022, wear=0.1, nap=0.9, seed=204)
    h.recipes['velours_calotte'] = lambda t: Q.painted(coords, velours)(t)
    h.recipes['soie_galon'] = lambda t: Mt.cloth(t, OR, (146, 118, 72), 'serge', 0.0016, seed=205)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (66, 60, 54), (52, 48, 44), 'serge', 0.0028, wear=0.4, dirt=0.3, seed=206)
    h.recipes['cuir_peau'] = lambda t: Mt.leather(t, (142, 112, 82), (196, 168, 130), 0.0, seed=8)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (48, 34, 28), (104, 76, 56), 4, mud=0.25, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (44, 30, 24), (96, 66, 48), 0.046, stitch=0.0, seed=9)
    h.recipes['ambre'] = N.amber
    h.swatches['plume_faisan'] = Q.feather_swatch((112, 68, 38), (176, 126, 74), bars=9, bar=(48, 32, 26))
    gold(h, 'metal_or', 'metal_bague')
    h.recipes['metal_argent'] = lambda t: Mt.metal(t, (92, 88, 80), (200, 192, 174), 8, tarnish=(58, 54, 50), amount=0.4)
    h.cord_swatch('lacet', (52, 38, 30), (118, 90, 62))
    main_d, coude_d = [0.340, 1.340, -0.370], [0.85, -0.75, 0.25]
    h.pose.update({'mains': [[-0.345, 0.985, -0.165], main_d], 'coudes': [[-1.0, -0.05, 0.60], coude_d], 'poing': B.grip(main_d, coude_d, 82), 'arme': [0.0, 1.0, 0.0], 'arme_haut': [0.10, 0, -1.0],
                   'chest': [0.03, 0.0, 0.0], 'head': [0.02, -0.06, 0.03], 'pieds': [[-0.128, 0, -0.03], [0.132, 0, 0.03]], 'pointes': [[0, 0.30, 0], [0, -0.30, 0]]})
    h.finish(out, 'Le marchand de fourrures', "Il passe l'hiver au nord et en revient chargé de peaux. Collet et toque de loup, renard roux, queues à la ceinture, collier d'ambre.", tete=(0.0, 1.690, -0.02), rayon=0.262)


# --- 8.3 -----------------------------------------------------------------------------

def soies(draft, out):
    h = B.Habitant('08-marchand-3', {'sex': 'f', 'muscle': -0.10, 'fat': 0.28}, {
        **V.FEMME, 'age': 0.40, 'fat': 0.30, 'nose': 0.90, 'nose_long': 1, 'hump': 0.8, 'nose_wide': 0.92, 'smile': 0.75, 'mouth': 22.5, 'lip_up': 1.02, 'lip_low': 1.06, 'cheekbone': 1.18, 'brow': 0.25, 'brow_y': 3.0, 'brow_tail': 7, 'eye': 1.12,
        'squint': 0.12, 'hood': 0.30, 'fold': 0.25, 'bag': 0.18}, 'mat', 83, draft)
    hd = h.head
    coiffe, cache = N.escoffion(h, 'soie_coiffe', gem='verre_emeraude', cell=22.5)
    h.visage(low=1.310, wide=0.150, hide=cache, red=0.55, tired=0.15, makeup=0.60, lips=(132, 56, 52), brows=(46, 32, 26), brow_size=0.90, look=(0.10, 0.0), eyes=dict(iris=((92, 112, 76), (46, 60, 44), (142, 124, 72)), red=0.06))
    h.hands('poing', 'poing', bar=0.0062, bar_left=0.0245, red=0.2)
    h.finger_ring('annulaire', stone='verre_emeraude', big=1.2)
    h.finger_ring('annulaire', left=True, stone='verre_emeraude', big=1.2)
    h.finger_ring('index', left=True)

    chemise = h.wear(1.486, 1.05, neck=E.neckline(-0.070, 0.004, sharp=1.2), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=210, frames=30, lift=0.004)
    robe = h.wear(1.474, 0.095, belt=(1.140, 0.046), neck=E.neckline(-0.150, -0.004, sharp=1.7), fabric='velours', ease=0.10, stretch=1.03, flare=0.190, m=140, seed=211, lift=0.010)
    h.garment(chemise, 'soie_guimpe', (420, 0), name='chemise', collar=0.010, collar_mat='soie_galon', show=0, deep=1.280, plug=0.100)
    h.garment(robe, 'velours_robe', (1400, 2500), 0.965, 'robe', hem=0.014, collar=0.026, hem_mat='soie_galon', collar_mat='soie_revers')
    h.tuck(chemise)
    h.tuck(robe, 0.020, 0.040, 'torse', 'chemise_haut')
    dessous = h.arm_cloth((0.054, 0.052, 0.050, 0.047, 0.036), 'soie', to=-0.468, ease=0.10, stretch=1.10, seed=17)
    h.sleeve(dessous, 'soie_guimpe', (0, 420), name='poignet', cuff=0.014, cuff_mat='soie_galon', head_rows=dessous.row(EL + 0.02))
    manche = h.arm_cloth((0.070, 0.072, 0.080, 0.108, 0.142), 'velours', to=-0.446, ease=0.14, stretch=1.08, seed=28)
    D.hang(manche, start=EL + 0.010, over=0.110, narrow=0.24, arm=0.044, wave=0.008)
    h.sleeve(manche, 'velours_manche', (650, 900), cuff=0.016, cuff_mat='soie_galon', lined=0.19)
    h.recipes['velours_manche_envers'] = lambda t: N.silk((178, 124, 52), (146, 98, 40), 214, 0.5)(t)
    h.hose((120, 96, 92), shoe=0.080)
    C.shoe(h, 'cuir_soulier', 'soulier', 0.080, (850, 0), width=0.88, long=0.94, point=0.022)

    voile = N.veil(h, coiffe, 'voile_soie', tris=1500)
    env = h.envelope([chemise, robe])
    h.belt(env, 1.140, 0.044, 'soie_haute', buckle={'mat': 'metal_or', 'x': 0.0})
    bag = L.Kitbag()                                                        # ceinture d'orfèvre, basse sur les hanches, et son pendant
    tour = [env.around(0.968 - 0.012 * math.cos(a), a) + out_at(a)[0] * 0.0065 for a in np.linspace(0, math.tau, 40, endpoint=False)]
    K.closed_tube(bag, 'metal_or', K.smooth_line(np.array(tour), 2, True), 0.0034, 5, (0, 1, 0))
    for i, a in enumerate(np.linspace(0, math.tau, 18, endpoint=False)):
        n, s = out_at(a)
        p = env.around(0.968 - 0.012 * math.cos(a), a) + n * 0.0085
        if i % 2:
            K.dome(bag, 'verre_emeraude', p, n, 0.0070, 0.7, 7, 2)
        else:
            K.disc(bag, 'metal_or', p, n, (0, 1, 0), 0.0130, 0.35, 10, 0.003)
    n, s = out_at(-0.10)
    y0 = 0.950
    pend = [env.around(y, -0.10) + n * 0.010 for y in np.linspace(y0, 0.680, 9)]
    K.rope(bag, 'metal_or', pend, 0.0026, 16, 4)
    for i in (2, 5):
        K.ball(bag, 'perle', pend[i] + n * 0.002, 0.0072, (0, 1, 0), 4, 8)
    K.disc(bag, 'metal_or', pend[-1] + n * 0.004 - [0, 0.018, 0], n, (0, 1, 0), 0.0200, 0.35, 14, 0.004)
    K.dome(bag, 'verre_emeraude', pend[-1] + n * 0.0110 - [0, 0.018, 0], n, 0.0085, 0.7, 8, 2)
    h.add('bas', bag, 'orfevrerie', 50)
    h.pouch(env, 0.955, 0.80, 'velours_bourse', 420, seed=5, scale=0.95)

    bag = L.Kitbag()                                                        # collier de perles et médaillon
    q = [env.top(-0.066, 0.010), env.front(-0.066, 1.430), env.front(-0.036, 1.392), env.front(0.0, 1.376), env.front(0.036, 1.392), env.front(0.066, 1.430), env.top(0.066, 0.010)]
    ln = env.settle(L.spline(np.array([v for v in q if v is not None]), 40), 0.0060)
    N.beads(bag, 'perle', K.smooth_line(ln, 2), r=0.0046, spread=0.15, seed=4, sides=6, rows=3)
    p = env.front(0.0, 1.356)
    K.disc(bag, 'metal_or', p + [0, 0, -0.005], (0, 0.15, -1.0), (0, 1, 0), 0.0150, 0.35, 12, 0.003)
    K.dome(bag, 'verre_emeraude', p + [0, 0.001, -0.010], (0, 0.15, -1.0), 0.0072, 0.7, 8, 2)
    h.add('torse', bag, 'collier', 60)

    bag = L.Kitbag()                                                        # l'éventail d'échantillons
    teintes = ['soie_e%d' % i for i in range(9)]
    N.swatches_fan(bag, (0, 0, 0.052), (0, 0, 1.0), (1.0, 0, 0), (0, 1.0, 0), teintes, long=0.250, wide=0.037, spread=1.02, seed=2)
    L.tube(bag, 'metal_or', [(0, 0, -0.060), (0, 0, 0.034)], [0.0052, 0.0044], 7)
    K.ball(bag, 'perle', (0, 0, -0.066), 0.0085, (0, 0, 1), 4, 8)
    h.add('objet', bag, 'eventail', 50)
    bag = L.Kitbag()                                                        # le coupon de brocart
    N.bolt(bag, 'soie_brocart', (0, 0, 0.150), (0, 0, -0.330), 0.0300, turns=5, up=(0, 1, 0))
    for z in (0.095, -0.255):
        K.closed_tube(bag, 'soie_galon', [(math.cos(a) * 0.0312, math.sin(a) * 0.0312, z) for a in np.linspace(0, math.tau, 16, endpoint=False)], 0.0030, 5, (0, 0, 1))
    Q.bow(bag, 'soie_galon', (0, 0.0335, 0.095), (0, 1, 0), (0, 0, 1.0), 0.55, 1.0, tails=(((0.4, 0.2, 1.0), 0.080, 0.014), ((-0.4, 0.2, 1.0), 0.070, 0.014)), knot=0.013)
    h.add('objet_g', bag, 'coupon', 50)

    # peinture
    violet, ivoire = (70, 42, 54), (200, 188, 162)
    ton = Mt.damask((98, 62, 74), 0.135)

    def robe_(t):
        c, hh = Mt.cloth(t, violet, (54, 32, 42), 'serge', 0.0022, wear=0.1, nap=0.9, seed=211, pattern=ton)
        c, hh = Mt.embroidery(t, c, hh, robe.hem_at(t, 0.070), 0.064, 'feuilles', OR, None, wide=robe.wide, cell=0.062, edge=OR)
        return Mt.embroidery(t, c, hh, robe.hem_at(t, 0.122), 0.022, 'points', OR, None, wide=robe.wide, cell=0.026)
    h.recipes['velours_robe'] = robe_

    def manche_(t):
        c, hh = Mt.cloth(t, violet, (54, 32, 42), 'serge', 0.0022, wear=0.1, nap=0.9, seed=212, pattern=ton)
        return Mt.embroidery(t, c, hh, manche.hem_at(t, 0.044), 0.036, 'feuilles', OR, None, wide=manche.wide, cell=0.044, edge=OR)
    h.recipes['velours_manche'] = manche_
    h.recipes['soie_guimpe'] = N.silk(ivoire, (176, 164, 138), 213, 0.25)
    h.recipes['soie_revers'] = N.silk((178, 124, 52), (146, 98, 40), 214, 0.5, Mt.damask((206, 158, 84), 0.050))
    h.recipes['soie_galon'] = lambda t: Mt.cloth(t, OR, (146, 118, 72), 'serge', 0.0016, seed=215)

    def haute_(t):
        c, hh = Mt.cloth(t, (36, 74, 74), (28, 58, 60), 'serge', 0.0016, seed=216)
        return Mt.embroidery(t, c, hh, float(np.median(t.V)), 0.030, 'losanges', OR, None, axis='V', cell=0.030, edge=OR)
    h.recipes['soie_haute'] = haute_
    h.recipes['velours_bourse'] = lambda t: Mt.cloth(t, (36, 74, 74), (28, 58, 60), 'serge', 0.0020, nap=0.8, seed=217)
    coords = Q.cloth_coords(hd)
    h.recipes['soie_coiffe'] = N.netting(hd, lambda t: Q.painted(coords, N.silk((104, 58, 72), (82, 46, 58), 218, 0.5))(t), OR, cell=22.5)
    h.dense['soie_coiffe'] = 1.2
    for nom, clair in (('voile_soie', 1.0), ('voile_soie_envers', 1.30)):        # le jour passe au travers
        h.recipes[nom] = N.bordered(voile, lambda t, k=clair: Mt.cloth(t, tuple(np.array((178, 166, 142)) * k), tuple(np.array((164, 152, 126)) * k), 'toile', 0.0014, wear=0.0, seed=219), OR)
    for i, (a, b) in enumerate((((126, 34, 38), None), ((178, 88, 40), None), ((196, 148, 60), Mt.stripes((150, 62, 40), 0.016, 0.35)), ((96, 116, 62), None), ((38, 92, 78), Mt.damask((70, 130, 110), 0.040)), ((44, 82, 112), None), ((52, 54, 96), Mt.stripes(OR, 0.014, 0.20)), ((104, 52, 92), None), ((190, 176, 150), Mt.damask((214, 202, 178), 0.040)))):
        h.recipes['soie_e%d' % i] = N.silk(a, None, 220 + i, 0.6, b)

    def brocart(t):
        c, hh = N.silk((40, 86, 86), (30, 66, 68), 230, 0.4, Mt.damask(OR, 0.070))(t)
        r = np.hypot(t.P[:, 0], t.P[:, 1])
        bout = np.abs(t.N[:, 2]) > 0.75                                     # la spirale au bout du rouleau
        a = np.arctan2(t.P[:, 1], t.P[:, 0]) / math.tau
        lame = np.abs(((r / 0.0030 - a) % 1) - 0.5)
        return np.where(bout[:, None], c * L.step(0.05, 0.30, lame)[:, None] * 0.9, c).astype(F), hh
    h.recipes['soie_brocart'] = brocart
    h.recipes['bois_rouleau'] = lambda t: M.timber(t, (74, 44, 30), (140, 90, 58), 6, axis=2, rings=110, crack=0.2)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (58, 32, 40), (104, 64, 74), 4, mud=0.04, ground=C.GROUND)
    gold(h, 'metal_or', 'metal_laiton', 'metal_bague')
    h.recipes['verre_emeraude'] = lambda t: (L.mix((14, 62, 44), (72, 168, 122), np.clip(0.3 + 0.7 * t.U, 0, 1)), np.zeros(len(t), F))
    h.recipes['perle'] = lambda t: (L.mix((188, 174, 152), (232, 220, 198), np.clip(0.55 + 0.45 * t.U, 0, 1)), np.zeros(len(t), F))
    main_d, coude_d = [0.325, 1.235, -0.375], [0.55, -0.95, 0.25]
    main_g, coude_g = [-0.205, 1.110, -0.305], [-0.60, -0.75, 0.70]
    h.pose.update({'mains': [main_g, main_d], 'coudes': [coude_g, coude_d], 'poing': B.grip(main_d, coude_d, 82), 'arme': [0.0, 1.0, 0.0], 'arme_haut': [0.15, 0, -1.0],
                   'chest': [0.0, 0.0, 0.0], 'head': [0.02, 0.10, -0.04], 'pieds': [[-0.110, 0, -0.03], [0.115, 0, 0.03]], 'pointes': [[0, 0.24, 0], [0, -0.24, 0]]})
    h.finish(out, 'La maîtresse des soies', "Elle reconnaît une soie les yeux fermés. Coiffe à cornes perlée, velours brodé, éventail d'échantillons et coupon de brocart.", tete=(0.0, 1.700, -0.03), rayon=0.275)


if __name__ == '__main__':
    B.main(8, 'marchand', {1: epices, 2: fourrures, 3: soies})
