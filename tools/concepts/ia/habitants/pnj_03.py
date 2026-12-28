"""PNJ 3, l'habitué de la taverne : trois nouveaux choix.
3.1 Le bûcheron en fête, 3.2 La tricheuse aux dés, 3.3 Le vieux à la pipe."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import drapes as D
import objets as O
import taverne as V3
import visage as V
from pnj_02 import under_hat


def braces(h, env, mat, x=0.105, y=0.955, width=0.030, metal=None, cross=True):
    """Bretelles de cuir, croisées dans le dos, avec leurs boucles."""
    for s in (-1, 1):
        b = -s if cross else s
        way = [env.front(s * x, y), env.front(s * x * 1.04, 1.15), env.front(s * x * 1.10, 1.32), env.top(s * x * 1.08, -0.045), env.top(s * x * 1.04, 0.030), env.back(s * x * 0.86, 1.36), env.back(s * x * 0.12, 1.215), env.back(b * x * 0.55, 1.07), env.back(b * x * 0.82, y)]
        bag = L.Kitbag()
        info = K.strap(bag, mat, env, np.array([p for p in way if p is not None]), width, 0.0045, 0.004, 48, smooth=4)
        if metal:
            i = 5
            K.buckle(bag, metal, info[0][i] + info[1][i] * 0.002, info[1][i], info[2][i], width * 1.10, width * 1.15, 0.0028)
        h.add('torse', bag, 'bretelle_%s' % ('d' if s > 0 else 'g'))


# --- 3.1 -----------------------------------------------------------------------------

def bucheron(draft, out):
    h = B.Habitant('03-habitue-1', {'muscle': 0.95, 'fat': 0.72, 'shoulders': 22, 'limb': 1.14, 'hand': 1.08}, {
        'age': 0.36, 'fat': 0.45, 'full': 0.5, 'nose': 1.16, 'nose_wide': 1.25, 'tip': 1.18, 'tip_up': 1.5, 'smile': 1.0, 'gape': 9.5, 'mouth': 29, 'mouth_y': 2.0, 'lip_up': 0.75, 'squint': 0.30, 'brow': 1.15, 'brow_y': 2.5, 'cheekbone': 1.2,
        'jaw': 5, 'neck': 1.22, 'bag': 0.4, 'fold': 0.6, 'wide': 1.04}, 'clair', 31, draft)
    h.visage(low=1.310, wide=0.150, hide=lambda v: h.head.local(v)[1] > 64, red=1.5, drunk=0.9, tired=0.3, brows=(122, 60, 30), brow_size=1.7, eyes=dict(iris=((88, 124, 148), (46, 70, 96), (140, 150, 120)), red=0.4))
    roux = ((82, 37, 20), (134, 66, 35), (174, 100, 58))
    tuque = Q.beanie(h, 'laine_tuque', front=46, side=24, back=-32, tall=24, slouch=0, roll=14, tris=1200, roll_mat='laine_tuque_bord', folds=7)
    hd = h.head
    D.pompon(h, hd.at(2, 156, -18), 0.034, 'laine_pompon')
    Q.hair(h, 'tete', roux, line=[(-120, -112), (-60, -104), (-10, -64), (16, -34), (40, 40)], thick=8, length=0.085, gap=0.0145, size=0.0105, hat=tuque, curl=0.006, sway=0.35, tris=600, want=lambda v: hd.local(v)[1] < 36)
    Q.beard(h, 'barbe', roux, thick=11, long=92, wide=1.45, top=8, length=0.060, curl=0.0055, gap=0.0135, size=0.0108, seed=6, mustache=1.20, droop=0.20, tris=1500, lips=(25.0, 36.0))
    h.hands('poing', 'poing', bar=0.0255, bar_left=0.012, red=0.8, hairy=0.6, veins=0.35)

    chemise = h.wear(1.488, 0.640, belt=(0.930, 0.032), neck=E.neckline(-0.052, 0.010, point=0.055), fabric='laine', ease=0.13, stretch=1.05, flare=0.085, m=128, seed=41)
    manche = h.arm_cloth((0.084, 0.082, 0.081, 0.082, 0.076), 'laine', to=-0.215, ease=0.16, stretch=1.16, seed=6)
    h.garment(chemise, 'laine_carreaux', (2300, 1400), 0.930, 'chemise', hem=0.010, collar=0.020)
    h.tuck(chemise)
    h.sleeve(manche, 'laine_manche', (900, 0), cuff=0.050)
    h.forearms(620, hairy=0.75, upper=-0.085)
    braie = h.leg_cloth((0.094, 0.092, 0.087, 0.083, 0.076), 'drap', to=-0.606, ease=0.13, stretch=1.10)
    h.trousers(braie, 'drap_braie', (550, 500), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.205, (950, 480), width=1.06, loose=0.004)
    C.laces(h, f, 'lacet', count=4)
    bag = L.Kitbag()                                                        # grosses chaussettes rabattues sur la botte
    y0 = C.GROUND + 0.178
    O.lathe(bag, 'laine_chaussette', (0.001, y0, 0.013), (0, 1, 0), [(0.052, 0.004), (0.0635, 0.0), (0.0685, 0.012), (0.0680, 0.040), (0.0640, 0.058), (0.0560, 0.066), (0.0480, 0.062)], 16)
    h.add('tibia_d', bag, 'chaussette', 70)

    env = h.envelope([chemise])
    h.belt(env, 0.930, 0.056, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.0, 'r': 0.0042}, thick=0.007, lift=0.003)
    braces(h, env, 'cuir_bretelle', 0.112, 0.962, 0.034, 'metal_boucle')
    # hache d'abattage courte, passée dans une boucle au dos ; bourse et cuillère
    bag = L.Kitbag()
    b0 = env.back(-0.070, 0.960)
    V3.hatchet(bag, b0 + [-0.018, 0.075, 0.034], (0.24, -0.97, 0.045), (-0.96, -0.26, 0.10), long=0.43, big=1.15)
    K.closed_tube(bag, 'cuir_bretelle', [b0 + [0.0, 0.004, 0.034] + np.array([math.cos(q) * 0.022, 0.004 * math.sin(2 * q), math.sin(q) * 0.026]) for q in np.linspace(0, math.tau, 14, endpoint=False)], 0.0052, 6, (0, 1, 0))
    h.add('torse', bag, 'hache')
    h.pouch(env, 0.905, 0.86, tris=420, seed=3, scale=0.92, drop=0.040)
    bag = L.Kitbag()
    a1 = 1.45
    q = env.around(0.935, a1) + np.array([math.sin(a1), 0, -math.cos(a1)]) * 0.016
    V3.spoon(bag, 'bois_cuillere', q + [0, 0.070, 0], (0.06, -1.0, 0.10), np.array([math.sin(a1), 0.1, -math.cos(a1)]))
    h.add('bas', bag, 'cuillere')

    # la corne, levée bien haut
    bag = L.Kitbag()
    P_, R_ = V3.horn(bag, 'corne_boire', [(0, 0.022, -0.165), (0, 0.006, -0.095), (0, 0.0, -0.02), (0, 0.004, 0.055), (0, 0.030, 0.120), (0, 0.078, 0.165), (0, 0.130, 0.180)], [0.044, 0.036, 0.0285, 0.0225, 0.0160, 0.0100, 0.0050])
    h.add('objet', bag, 'corne', 60)
    V3.foam(h, 'objet', P_[0] + L.unit(P_[0] - P_[1]) * 0.002, L.unit(P_[0] - P_[1]), 0.040, 0.016, 2, seed=2, drop=0.052)

    # peinture : carreaux brique et charbon
    brique, charbon, creme = (112, 48, 38), (44, 40, 40), (178, 156, 118)
    carreaux = Mt.tartan(brique, [(0.25, 0.42, charbon, 1.35), (0.75, 0.035, creme, 0.75), (0.02, 0.05, (150, 92, 48), 0.7)], 0.105)
    w = chemise.wide

    def chemise_(t):
        c, hh = Mt.cloth(t, brique, (88, 40, 34), 'serge', 0.0030, wear=0.5, dirt=0.25, nap=0.25, seed=41, pattern=carreaux)
        s0, v0 = chemise.spot(0.76, -1.0)
        c, hh = Mt.patch(t, c, hh, s0, v0, 0.095, 0.085, (96, 82, 58), 3, turn=0.1, wide=w, thread=(206, 188, 146))
        for d in (-0.017, 0.017):                                            # patte de boutonnage
            c, hh = Mt.seam(t, c, hh, d % w, wide=w, stitch=0.009, limit=lambda q: q.P[:, 1] > 0.95)
        return c, hh
    h.recipes['laine_carreaux'] = chemise_
    h.recipes['laine_manche'] = lambda t: Mt.cloth(t, brique, (88, 40, 34), 'serge', 0.0030, wear=0.5, dirt=0.2, nap=0.25, seed=42, pattern=carreaux)
    bag = L.Kitbag()                                                        # boutons de bois de cerf
    for y in (1.395, 1.325, 1.250, 1.175, 1.095, 1.020):
        p = env.front(0.0, y)
        n = env.normal([p], 0.02)[0].astype(float)
        K.disc(bag, 'os_bouton', p + n * 0.003, n, (0, 1, 0), 0.0085, 0.25, 9, 0.003)
    h.add('torse', bag, 'boutons', 60)
    h.recipes['os_bouton'] = lambda t: M.ivory(t, (120, 96, 64), (196, 172, 130), 5)
    h.recipes['drap_braie'] = lambda t: Mt.cloth(t, (80, 74, 58), (62, 58, 48), 'serge', 0.0034, dirt=0.6, dirt_at=lambda P: np.full(len(P), 0.38, F), wear=0.7, nap=0.4, seed=43)
    coords = Q.cloth_coords(hd)

    def tuque_(t):
        q = Q.with_coords(t, *coords(t))
        c, hh = Mt.cloth(q, (66, 74, 80), (54, 60, 66), 'maillon', 0.0052, wear=0.4, nap=0.2, seed=44)
        k = 0.080 * hd.scale * math.tau
        c, hh = Mt.embroidery(q, c, hh, 0.098 * hd.scale, 0.030, 'croix', (200, 184, 146), None, cell=0.030, wide=k, edge=(200, 184, 146))
        return c, hh
    h.recipes['laine_tuque'] = tuque_
    h.recipes['laine_tuque_bord'] = lambda t: ribbed(t, (128, 54, 42), 0.0062, 45)
    h.recipes['laine_pompon'] = D.fleece((206, 190, 152), (120, 102, 74), 190.0, 7, 0.1)
    h.recipes['laine_chaussette'] = lambda t: ribbed(t, (164, 148, 116), 0.0070, 46, stripe=(112, 48, 38))
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (52, 36, 26), (112, 78, 50), 4, mud=0.6, ground=C.GROUND)
    h.cord_swatch('lacet', (62, 46, 32), (124, 98, 68))
    for name, lo, hi, wd, sd in (('cuir_ceinture', (48, 32, 23), (100, 68, 44), 0.058, 9), ('cuir_bretelle', (74, 48, 30), (134, 92, 58), 0.034, 10), ('cuir_bourse', (70, 50, 34), (128, 96, 62), 0.0, 11)):
        h.recipes[name] = lambda t, lo=lo, hi=hi, wd=wd, sd=sd: M.leather(t, lo, hi, wd, seed=sd)
    h.recipes['metal_boucle'] = lambda t: M.iron(t, (78, 74, 70), (152, 144, 134), rust=(94, 60, 40), amount=0.35, seed=5)
    h.recipes['metal_hache'] = lambda t: M.iron(t, (70, 66, 62), (168, 158, 146), rust=(94, 60, 40), amount=0.30, seed=6)
    h.recipes['bois_manche'] = lambda t: M.timber(t, (98, 66, 40), (164, 118, 74), 6, axis=1, rings=110, crack=0.4)
    h.recipes['bois_cuillere'] = lambda t: M.timber(t, (112, 78, 48), (182, 136, 88), 7, axis=1, rings=130, crack=0.2)
    h.recipes['corne_boire'] = ox_horn
    h.recipes['metal_corne'] = engraved((104, 76, 40), (214, 170, 98))
    h.dense.update({'corne_boire': 1.5, 'metal_corne': 1.6})
    h.pose.update({'mains': [[-0.300, 0.965, -0.150], [0.400, 1.345, -0.330]], 'coudes': [[-1.0, -0.05, 0.60], [0.80, -0.80, 0.10]], 'poing': [0.02, 0.98, -0.16], 'arme': [0.02, 0.98, -0.16], 'arme_haut': [0.9, 0.05, 0.4],
                   'chest': [0.05, 0.10, -0.03], 'head': [0.10, 0.08, 0.08], 'pieds': [[-0.150, 0, -0.03], [0.165, 0, 0.05]], 'pointes': [[0, 0.24, 0], [0, -0.30, 0]]})
    h.finish(out, 'Le bûcheron en fête', "Une tournée pour toute la salle ! Chemise à carreaux, tuque à pompon, corne à boire cerclée, hache au dos.", tete=(0.0, 1.665, -0.02), rayon=0.262)


def ribbed(t, color, wide, seed, stripe=None):
    """Côtes tricotées ; stripe : deux rayures en travers."""
    c, h = Mt.cloth(t, color, None, 'maillon', wide * 0.5, wear=0.4, seed=seed)
    g = np.abs(np.sin(math.pi * t.V / wide))
    c = c * (0.66 + 0.40 * g)[:, None]
    if stripe is not None:
        s = t.S - float(np.median(t.S))
        c = L.mix(c, np.asarray(stripe, F) * (0.66 + 0.40 * g)[:, None], np.exp(-(((np.abs(s) - 0.013) / 0.0042) ** 4)) * 0.9)
    return c, h + (0.0016 * g).astype(F)


def ox_horn(t):
    """Corne de bœuf polie : pâle à la gueule, sombre vers la pointe, veinée en long."""
    k = np.clip(t.S / 0.40, 0, 1)
    q = np.stack([t.V * 120, t.S * 5, 0 * t.S], 1).astype(F)
    n = L.pmap(lambda p: L.fbm(p, 1.0, 4, 7), q)
    c = L.mix((176, 150, 104), (52, 42, 36), L.step(0.30, 0.95, k + 0.16 * n))
    c = L.mix(c, (112, 84, 54), L.step(0.05, 0.6, n) * 0.45)
    fine = L.pmap(lambda p: L.gnoise(p, 8), np.stack([t.V * 900, t.S * 12, 0 * t.S], 1).astype(F)) * t.fine(0.0012)
    return c * (1 + 0.10 * fine)[:, None], (0.00012 * fine + 0.0002 * n).astype(F)


def engraved(low, high, cell=0.013, seed=4):
    """Garniture de métal gravée d'une torsade."""
    def paint(t):
        c, h = Mt.metal(t, low, high, seed)
        u = t.V / cell
        d = np.abs(np.sin(math.pi * (u + 0.5 * np.sin(t.S * 420))))
        g = L.step(0.22, 0.06, d)
        return c * (1 - 0.45 * g)[:, None], h - 0.0004 * g
    return paint


# --- 3.2 -----------------------------------------------------------------------------

def tricheuse(draft, out):
    h = B.Habitant('03-habitue-2', {'sex': 'f', 'muscle': 0.2, 'fat': -0.10}, {
        **V.JEUNE_FEMME, 'age': 0.20, 'smile': 0.80, 'squint': 0.18, 'brow_tail': 7.0, 'brow': 0.3, 'nose': 0.82, 'nose_long': -1, 'hump': 0.4, 'chin': 0.5, 'cheekbone': 1.3, 'jawline': 0.2, 'crook': 1.7, 'eye': 1.12, 'mouth': 23.5, 'lip_up': 1.0, 'slant': 0.17}, 'halé', 32, draft)
    hd = h.head
    noir = ((26, 21, 20), (52, 42, 38), (88, 72, 62))
    c0 = -1.05                                                               # le bord relevé, côté cœur
    near = lambda a: ((a - c0 + math.pi) % math.tau) - math.pi
    crown = [(8, 92), (34, 95), (58, 90), (75, 72), (84, 44), (89, 12), (90, 0)]
    G = Q.brimmed(h, 'laine_feutre', crown, [(99, -3), (115, -7), (131, -9), (143, -10)], y=40, tilt=0.07, roll=-0.09, wave=lambda a, p: p * (7 * np.sin(2 * a + 0.4) - 5 * np.cos(a)),
                  dent=lambda a, z: -16 * np.exp(-((np.asarray(z) - 95) / 13.0) ** 2) * np.exp(-(np.sin(a) / 0.55) ** 2), turned=lambda a: 1.28 * np.exp(-(np.abs(near(a)) / 0.95) ** 4), under='laine_feutre_dessous', band=('laine_ruban', 17), sides=36, seed=4, thick=3.0)
    h.visage(low=1.352, wide=0.112, red=0.6, tired=0.08, makeup=0.55, lips=(148, 62, 56), brows=(40, 30, 28), brow_size=0.95, look=(-0.10, 0.0), eyes=dict(iris=((132, 98, 50), (72, 48, 26), (176, 138, 70)), red=0.08))
    bord = Q.Crown(h, G, len(crown))
    bord.trim(h)
    bag = L.Kitbag()                                                        # un as et une plume de pie au ruban
    p0 = hd.at(80 * math.sin(c0) * 1.02, 58, 88 * math.cos(c0) * 1.04 - 6)
    d0 = L.unit(p0 - hd.at(0, 58, -6))
    V3.card(bag, 'carton_cartes', p0 + d0 * 0.010 + [0, 0.010, 0], (0.10 - 0.25 * d0[0], 1.0, 0.10 - 0.25 * d0[2]), d0, 5, size=(0.052, 0.080))
    h.add('tete', bag, 'as_chapeau', 60, fix=False)
    bag = L.Kitbag()
    p1 = hd.at(84 * math.sin(c0 - 0.42), 52, 92 * math.cos(c0 - 0.42) - 6)
    Q.feather(bag, 'plume_pie', p1, (-0.30, 0.74, 0.62), (-0.9, 0.2, 0.3), 0.200, 0.036, bend=0.8, rows=10, seed=2)
    h.add('tete', bag, 'plume', 70)
    k_ = hd.scale / 1000
    masse = lambda g: [g.path(hd.pts([(s * 62, 14, -16), (s * 71, -44, -10), (s * 66, -92, 8)]), np.array([20, 24, 12]) * k_, 0.016, 16) for s in (-1, 1)] + [g.path(hd.pts([(0, 0, -76), (0, -64, -74), (0, -104, -60)]), np.array([32, 38, 18]) * k_, 0.03, 16, flat=((0, 0, 1), 0.72)),
                                                                                                                                                                   g.path(hd.pts([(-48, -20, -58), (-50, -96, -40)]), np.array([26, 16]) * k_, 0.02, 12, both=True)]
    Q.hair(h, 'tete', noir, line=[(-120, -112), (-60, -110), (-10, -84), (14, -60), (30, 10), (58, 56)], thick=7, length=0.092, gap=0.0135, size=0.0105, hat=bord, tuck=6, curl=0.003, sway=0.22, ears=False, extra=masse, tris=900, far=0.006, want=lambda v: bord.above(v) < 0.001, keep=lambda v: bord.above(v) > 0.004)
    h.hands('tient', 'poing', bar=0.006, bar_left=0.0335, red=0.4)

    chemise = h.wear(1.474, 0.655, belt=(0.985, 0.022), neck=E.neckline(-0.060, 0.004, point=0.036), fabric='lin', ease=0.15, stretch=1.04, flare=0.095, m=128, seed=42)
    h.garment(chemise, 'lin_chemise', (900, 1100), 0.930, 'chemise', hem=0.009, collar=0.016, show=0.880, deep=1.215)
    h.tuck(chemise, 0.012, 0.050)
    gilet = h.wear(1.440, 0.800, belt=(0.985, 0.022), over=h.envelope([chemise]), neck=E.neckline(-0.165, -0.030, sharp=1.3), fabric='cuir', ease=0.04, stretch=1.01, flare=0.060, m=120, seed=43, lift=0.005)
    h.garment(gilet, 'cuir_gilet', (1700, 700), 0.930, 'gilet', hem=0.010, collar=0.009, plug=False, lined=False, holes=h.seam_x() - 0.012)
    h.beneath(gilet, 'torse', 'chemise')
    h.tuck(gilet, 0.024, 0.045, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.068, 0.076, 0.086, 0.086, 0.038), 'lin', to=-0.436, ease=0.20, stretch=1.22, seed=9)
    h.sleeve(manche, 'lin_manche', (900, 800), cuff=0.024, cuff_mat='laine_ruban')
    h.forearms(240)
    culotte = h.leg_cloth((0.088, 0.085, 0.077, 0.069, 0.053), 'drap', to=-0.570, ease=0.10, stretch=1.07)
    h.trousers(culotte, 'drap_culotte', (550, 420), cuff=0.0)
    bag = L.Kitbag()                                                        # emmanchures bordées d'un passepoil
    for ring, a in h.armholes(gilet, 'gilet'):
        K.closed_tube(bag, 'cuir_passepoil', ring, 0.0052, 6, a, ref=K.CORD)
    h.add('torse', bag, 'emmanchures', 60)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.290, (850, 620), width=0.92, long=0.95, cuff=0.046, heel=0.012, calf=1.14)
    env = h.envelope([chemise, gilet])

    bag = L.Kitbag()                                                        # laçage du gilet
    ys = np.linspace(1.045, 1.250, 7)
    for y0, y1 in zip(ys, ys[1:]):
        for s in (-1, 1):
            a, b = env.front(s * 0.024, y0), env.front(-s * 0.024, y1)
            K.rope(bag, 'lacet', [a + [0, 0, -0.002], (a + b) / 2 + [0, 0, -0.0045], b + [0, 0, -0.002]], 0.0022, 5, 5)
    top = env.front(0.0, 1.258)
    for s in (-1, 1):                                                        # le nœud
        K.rope(bag, 'lacet', [top + [0, 0, -0.004], top + [s * 0.024, 0.008, -0.010], top + [s * 0.030, -0.014, -0.010], top + [0, 0, -0.005]], 0.0022, 9, 5)
        K.rope(bag, 'lacet', [top + [0, 0, -0.005], top + [s * 0.012, -0.030, -0.010], top + [s * 0.018, -0.062, -0.006]], 0.0022, 7, 5)
    h.add('torse', bag, 'lacage', 70)

    h.belt(env, 0.985, 0.052, 'laine_echarpe', thick=0.005)                  # ceinture d'étoffe, ses pans et le dé porte-bonheur
    bag = L.Kitbag()
    a0 = 0.95
    n0 = np.array([math.sin(a0), 0, -math.cos(a0)])
    for s, ln in ((-1, 0.27), (1, 0.33)):
        q = [env.around(0.985 - ln * u, a0 + s * (0.06 + 0.05 * u)) for u in (0, 0.25, 0.5, 0.75, 1.0)]
        Q.tail(bag, 'laine_echarpe', [p + n0 * 0.010 for p in q if p is not None], [0.036, 0.046, 0.050, 0.050, 0.050], n0, seed=s + 3, rows=9)
    K.ball(bag, 'laine_echarpe', env.around(0.985, a0) + n0 * 0.013, 0.021, n0, 6, 10, 0.72)
    h.add('bas', bag, 'pans')
    bag = L.Kitbag()                                                        # cornet, bourse
    p = env.front(0.0, 1.335)
    col = [chemise.P[0][int(q / math.tau * chemise.P.shape[1]) % chemise.P.shape[1]] for q in (math.tau - 0.80, 0.80)]
    pose = lambda c: list(env.settle(np.array([c * (1 - k) + p * k + [0, 0, -0.02] for k in (0.25, 0.50, 0.75)]), 0.0030))
    line = [col[0] + [0, -0.004, 0.004], col[0] + [0.002, 0.003, -0.003], *pose(col[0]), p + [0, 0.012, -0.006], *pose(col[1])[::-1], col[1] + [-0.002, 0.003, -0.003], col[1] + [0, -0.004, 0.004]]
    K.rope(bag, 'lacet', line, 0.0016, 26, 4)
    h.add('torse', bag, 'cordon', 70)
    V3.dice(h, 'torse', 'os_pendentif', [(p + [0, 0.002, -0.012], (0.5, 0.5, 0.3))], half=0.0088, name='pendentif')
    h.pouch(env, 0.935, -0.98, tris=380, seed=5, scale=0.80)
    bag = L.Kitbag()                                                        # le sixième as, sous l'écharpe, dans le dos
    q = env.back(0.045, 0.985)
    V3.card(bag, 'carton_cartes', q + [0, -0.012, 0.010], (0.16, 1.0, 0.05), (0, 0, 1), 6)
    h.add('torse', bag, 'as_cache', 60, fix=False)

    bag = L.Kitbag()                                                        # cinq as en éventail
    pivot = np.array([0.012, 0.0, 0.020])
    for k, a in enumerate(np.linspace(-0.62, 0.62, 5)):
        up = np.array([0.0, math.sin(a), -math.cos(a)])
        V3.card(bag, 'carton_cartes', pivot + up * 0.034 + np.array([0.0016 * (k - 2), 0, 0]), up, (1.0, 0, 0), k)
    h.add('objet', bag, 'cartes', 60, fix=False)
    bag = L.Kitbag()                                                        # cornet de cuir et dés
    O.lathe(bag, 'cuir_cornet', (0, 0, 0.050), (0, 0, -1), [(0.003, 0.0), (0.0300, 0.0), (0.0325, 0.004), (0.0315, 0.030), (0.0325, 0.062), (0.0350, 0.092), (0.0368, 0.096), (0.0350, 0.100), (0.0315, 0.096), (0.0300, 0.074), (0.003, 0.073)], 18, (0, 1, 0))
    h.add('objet_g', bag, 'cornet', 60)
    V3.dice(h, 'objet_g', 'os_des', [((-0.012, 0.006, -0.036), (0.4, 0.3, 0.5)), ((0.011, -0.007, -0.037), (0.1, 0.9, 0.2)), ((0.004, 0.014, -0.049), (0.7, 0.2, 1.0))], half=0.0090)

    # peinture
    creme, vin = (180, 166, 136), (96, 38, 38)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (160, 148, 122), 'toile', 0.0022, wear=0.2, dirt=0.25, seed=51)
    h.recipes['lin_manche'] = lambda t: Mt.cloth(t, creme, (160, 148, 122), 'toile', 0.0022, wear=0.2, dirt=0.15, seed=52)
    w = gilet.wide

    def gilet_(t):
        c, hh = M.leather(t, (58, 26, 25), (120, 54, 46), 0.0, seed=12)
        x = (t.V + w / 2) % w - w / 2
        on = L.step(0.020, 0.018, np.abs(x)) * L.step(1.030, 1.040, t.P[:, 1])       # la fente laisse voir la chemise
        c = L.mix(c, np.asarray(creme, F) * 0.72, on)
        for d in (-0.021, 0.021):
            c, hh = Mt.seam(t, c, hh, d % w, wide=w, stitch=0.008, thread=(176, 142, 92), limit=lambda q: q.P[:, 1] > 1.02)
        for d in (0.27, 0.73):                                               # coutures des côtés
            c, hh = Mt.seam(t, c, hh, d * w, wide=w, stitch=0.0, both=0.0)
        s1 = gilet.hem_at(t, 0.020)
        return Mt.embroidery(t, c, hh, s1, 0.020, 'noeuds', (176, 142, 92), None, wide=w, cell=0.024, edge=(176, 142, 92))
    h.recipes['cuir_gilet'] = gilet_
    h.recipes['laine_ruban'] = lambda t: Mt.cloth(t, vin, (78, 34, 34), 'serge', 0.0022, seed=53)
    h.recipes['cuir_passepoil'] = lambda t: M.leather(t, (70, 46, 30), (150, 112, 70), 0.0, seed=17)
    h.recipes['laine_feutre'] = lambda t: Mt.cloth(t, (70, 72, 62), (58, 60, 54), 'toile', 0.0030, nap=1.0, wear=0.7, dirt=0.25, fade=0.6, seed=54)
    h.recipes['laine_feutre_dessous'] = lambda t: (h.recipes['laine_feutre'](t)[0] * F(0.94), np.zeros(len(t), F))
    h.dense['laine_feutre_dessous'] = 0.8
    rayures = Mt.several(Mt.stripes((92, 38, 38), 0.013, 0.34, 'S'), Mt.stripes((196, 178, 138), 0.013, 0.10, 'S', phase=0.32))
    h.recipes['laine_echarpe'] = lambda t: Mt.cloth(t, (146, 110, 62), (120, 90, 52), 'serge', 0.0024, seed=55, pattern=(lambda S, V_: rayures(V_, S)))
    h.recipes['drap_culotte'] = lambda t: Mt.cloth(t, (58, 60, 62), (46, 48, 50), 'serge', 0.0028, dirt=0.35, dirt_at=lambda P: np.full(len(P), 0.3, F), wear=0.5, nap=0.4, seed=56)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (42, 30, 24), (92, 64, 44), 5, mud=0.4, ground=C.GROUND)
    h.recipes['cuir_bourse'] = lambda t: M.leather(t, (72, 50, 32), (134, 98, 62), 0.0, seed=13)
    h.recipes['cuir_cornet'] = lambda t: M.leather(t, (66, 42, 28), (136, 92, 58), 0.0, seed=14)
    h.recipes['carton_cartes'] = V3.cards_paint([0, 1, 2, 3, 2, 1, 0])
    h.dense['carton_cartes'] = 1.7
    h.cord_swatch('lacet', (120, 92, 56), (196, 164, 110))
    h.swatches['plume_pie'] = Q.feather_swatch((198, 190, 172), (30, 34, 42), bars=0.0)
    h.pose.update({'mains': [[-0.235, 1.085, -0.300], [0.265, 1.205, -0.335]], 'coudes': [[-0.80, -0.55, 0.70], [0.95, -0.65, 0.30]], 'poing': [-0.02, 0.99, -0.12], 'arme': [-0.02, 0.99, -0.12], 'arme_haut': [0.98, 0.02, 0.10],
                   'chest': [0.02, -0.06, 0.03], 'head': [0.02, -0.10, -0.10], 'hips': [0, -0.05, 0.03], 'pieds': [[-0.130, 0, 0.02], [0.175, 0, -0.07]], 'pointes': [[0, 0.16, 0], [0, -0.42, 0]]})
    h.finish(out, 'La tricheuse aux dés', "Cinq as en main, un au chapeau, un dernier caché dans le dos. Gilet de cuir lacé, cornet à dés, plume de pie.", tete=(0.0, 1.650, -0.02), rayon=0.245)


# --- 3.3 -----------------------------------------------------------------------------

def fumeur(draft, out):
    h = B.Habitant('03-habitue-3', {'muscle': 0.1, 'fat': 0.15, 'hunch': 18, 'limb': 0.96}, {
        'age': 0.92, 'fat': -0.10, 'nose': 1.26, 'nose_wide': 1.30, 'tip': 1.40, 'nose_long': 1, 'hump': 0.5, 'ear': 1.28, 'ear_out': 0.55, 'smile': 0.60, 'lip_up': 0.45, 'lip_low': 0.6, 'squint': 0.28, 'bag': 0.8, 'hood': 0.65, 'brow_y': 2.0,
        'chin': 3.0, 'jowl': 0.4, 'fold': 0.75, 'cheekbone': 1.25, 'mouth': 24}, 'clair', 33, draft)
    h.visage(low=1.310, wide=0.150, hide=lambda v: h.head.local(v)[1] > 88, red=1.3, drunk=0.5, spots=0.8, tired=0.6, brow_grey=1.0, brow_size=1.6, eyes=dict(iris=((96, 122, 134), (56, 78, 92), (132, 130, 104)), red=0.4))
    blanc = ((112, 100, 84), (164, 150, 128), (202, 188, 162))
    hd = h.head
    calotte = Q.beanie(h, 'laine_calotte', front=76, side=62, back=36, tall=5, slouch=0, roll=5, tris=620, roll_mat='laine_calotte_bord')
    couronne = lambda v: (lambda x, y, z: (z < 14) & (np.hypot(np.abs(x) - 71, y + 6) > 25))(*hd.local(v))
    Q.hair(h, 'tete', blanc, line=[(-120, -92), (-60, -80), (-10, -44), (14, -10), (20, 140)], thick=8, length=0.060, gap=0.0140, size=0.0105, hat=calotte, want=couronne, curl=0.006, sway=0.5, tris=560)
    Q.beard(h, 'favoris', blanc, thick=10, long=0, top=8, edge=[-190, -190, -128, -52, -34, -2], low=-122, length=0.044, gap=0.0125, size=0.0105, curl=0.006, seed=5, mustache=1.55, tris=800, wide=1.0)
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0085, spots=0.9, red=0.8)

    chemise = h.wear(1.482, 0.620, belt=(0.950, 0.020), neck=E.neckline(-0.040, 0.010, point=0.045), fabric='lin', ease=0.16, stretch=1.06, flare=0.135, m=128, seed=61)
    h.garment(chemise, 'lin_chemise', (1500, 1500), 0.930, 'chemise', hem=0.009, collar=0.018)
    h.tuck(chemise)
    manche = h.arm_cloth((0.074, 0.072, 0.074, 0.076, 0.046), 'lin', to=-0.440, ease=0.18, stretch=1.18, seed=10)
    h.sleeve(manche, 'lin_manche', (900, 750), cuff=0.022)
    h.forearms(240)
    braie = h.leg_cloth((0.088, 0.092, 0.097, 0.092, 0.058), 'laine', to=-0.480, ease=0.20, stretch=1.16)
    h.trousers(braie, 'laine_braie', (700, 420), cuff=0.020)
    bas = h.leg_cloth((0.084, 0.078, 0.067, 0.062, 0.041), 'laine', to=-0.742, ease=0.03, stretch=1.05)
    h.stockings(bas, 'laine_bas', 800, top=-0.462, ankle=True)
    h.turnover(bas, 'laine_bas_revers', -0.452, tall=0.044, out=0.0085)
    C.shoe(h, 'bois_sabot', 'sabot', 0.100, (1100, 0))
    h.foot(bas, 'laine_pied', 320, instep=True)

    env = h.envelope([chemise])
    gilet = D.vest(h, env, top=1.494, low=0.800, gap=lambda y: 0.30 + 0.16 * float(np.clip((1.10 - y) / 0.3, 0, 1)) + 0.20 * float(np.clip((y - 1.34) / 0.15, 0, 1)), fabric='cuir', seed=62, lift=0.012, flare=0.030)
    D.sheet(h, gilet, 'cuir_mouton', 'torse', 2000, 'gilet', hem=0, thick=0.008, edges='', lining='laine_doublure')
    line, nrm = D.edges(gilet)
    D.fluff(h, 'torse', 'bord_gilet', 'laine_mouton', line + nrm * -0.002, 0.0135, 1500, closed=True, seed=2)
    env = h.envelope([chemise, gilet])
    for k, (ring, a) in enumerate(h.armholes(gilet, 'gilet')):
        D.fluff(h, 'torse', 'emmanchure_%d' % k, 'laine_mouton', np.append(ring, ring[:1], 0), 0.0125, 420, closed=True, seed=5 + k)
    h.beneath(gilet, 'torse', 'chemise', gap=0.003, far=0.030, keep=lambda v: 0.003 - gilet.hole.kept(v))
    h.belt(h.envelope([chemise]), 0.950, 0.040, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.0})
    h.beneath(gilet, 'torse', 'ceinture', gap=0.004)

    # la longue pipe
    bag = L.Kitbag()
    mw, my = hd.mouth[0], hd.mouth[1]
    lip = hd.at(mw * 0.45, my + 2.4, 93)
    V3.pipe(bag, lip, [lip + [0.004, -0.008, -0.045], lip + [0.012, -0.034, -0.100], lip + [0.018, -0.066, -0.142]], (0.04, 1, -0.10))
    h.add('tete', bag, 'pipe', 60)

    # la canne : tête de canard, embout ferré
    bag = L.Kitbag()
    O.stick(bag, 'bois_canne', [(0, 0, 0.0), (0.004, 0.006, 0.30), (0, 0, 0.60), (0, 0, 0.872)], 0.0125, 0.0100, 4, 8, seed=6, n=18)
    L.tube(bag, 'bois_canne', [(0, -0.062, 0.008), (0, -0.030, -0.002), (0, 0.0, -0.004), (0, 0.040, -0.008), (0, 0.066, -0.022), (0, 0.086, -0.024)], [0.0085, 0.0125, 0.0135, 0.0130, 0.0165, 0.0150], 10, n=16)
    L.tube(bag, 'bois_bec', [(0, 0.094, -0.022), (0, 0.112, -0.014), (0, 0.130, -0.008)], [0.0105, 0.0085, 0.0050], 8, n=6, flat=1.5, up=(0, 0.2, -1))
    for s in (-1, 1):
        K.ball(bag, 'oeil_canard', (s * 0.0138, 0.084, -0.030), 0.0026, (s, 0, 0), 4, 6)
    O.lathe(bag, 'metal_boucle', (0, 0, 0.880), (0, 0, -1), [(0.0005, 0.0), (0.0125, 0.002), (0.0130, 0.045), (0.0110, 0.046)], 8, (0, 1, 0))
    h.add('objet', bag, 'canne', 60)

    # chope d'étain, tenue par l'anse
    bag = L.Kitbag()
    far = 0.043 + 0.036
    V3.tankard(bag, (-far, 0.0, 0.062), (0, 0, -1), (1, 0, 0), 0.043, 0.122, hoop='metal_etain', lid=True, sides=18)
    h.add('objet_g', bag, 'chope', 50)
    h.pouch(h.envelope([chemise]), 0.905, 0.92, 'cuir_blague', 380, seed=7, scale=0.80, name='blague')

    # peinture
    lin, bleu, brun, ecru = (172, 158, 130), (70, 80, 88), (82, 62, 54), (176, 162, 130)
    raye = Mt.stripes(bleu, 0.019, 0.24)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, lin, (152, 140, 116), 'toile', 0.0024, wear=0.35, dirt=0.35, seed=61, pattern=raye)
    h.recipes['lin_manche'] = lambda t: Mt.cloth(t, lin, (152, 140, 116), 'toile', 0.0024, wear=0.35, dirt=0.25, seed=62, pattern=raye)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, brun, (66, 52, 48), 'serge', 0.0034, dirt=0.5, wear=0.75, nap=0.35, seed=63)

    def bas_(t):                                                             # bas jacquard
        c, hh = Mt.cloth(t, ecru, (154, 142, 114), 'maillon', 0.0046, wear=0.4, dirt=0.25, seed=64)
        s0 = float(t.S.min())
        wd = bas.wide
        for at, wide, motif, col in ((0.045, 0.030, 'croix', bleu), (0.092, 0.034, 'etoiles', (116, 52, 44)), (0.139, 0.030, 'croix', bleu), (0.186, 0.024, 'losanges', (116, 52, 44)), (0.232, 0.030, 'croix', bleu)):
            c, hh = Mt.embroidery(t, c, hh, s0 + at, wide, motif, col, None, cell=0.030, wide=wd, edge=col, raise_=0.0002, shine=0.05)
        return c, hh
    h.recipes['laine_bas'] = bas_
    h.recipes['laine_bas_revers'] = lambda t: ribbed(t, (124, 56, 46), 0.0070, 67)
    h.recipes['laine_pied'] = lambda t: Mt.cloth(t, ecru, (154, 142, 114), 'maillon', 0.0046, wear=0.4, dirt=0.3, seed=68)
    h.dense['laine_pied'] = 0.7
    h.recipes['bois_sabot'] = lambda t: clog(t)
    gw = gilet.wide

    def mouton(t):                                                           # peau retournée, brodée
        c, hh = Mt.cloth(t, (150, 116, 76), (132, 100, 66), 'toile', 0.0030, nap=1.0, wear=0.9, dirt=0.35, fade=0.9, seed=15)
        rouge, nuit, clair = (124, 50, 42), (58, 68, 76), (206, 186, 142)
        s1 = gilet.hem_at(t, 0.050)
        c, hh = Mt.embroidery(t, c, hh, s1, 0.040, 'vagues', nuit, None, cell=0.046, edge=rouge)
        for v0 in (0.034, gw - 0.034):
            c, hh = Mt.embroidery(t, c, hh, v0, 0.026, 'feuilles', rouge, None, axis='V', cell=0.030, edge=nuit)
        back = np.abs(t.V - gw / 2)
        r = np.hypot(back, t.P[:, 1] - 1.245)                                # rosace dans le dos
        a = np.arctan2(t.V - gw / 2, t.P[:, 1] - 1.245)
        on = (t.P[:, 2] > 0) * np.ones(len(t), F)
        petal = np.abs(r - 0.046 - 0.022 * np.cos(6 * a))
        for d, col in ((petal, rouge), (np.abs(r - 0.082), nuit), (np.abs(r - 0.016), clair)):
            m_ = L.step(0.0040, 0.0022, d) * on
            c, hh = L.mix(c, col, m_ * 0.95), hh + 0.0006 * m_
        return c, hh
    h.recipes['cuir_mouton'] = mouton
    h.recipes['laine_mouton'] = D.fleece((200, 184, 150), (112, 94, 68), 95.0, 1, 0.35)
    h.recipes['laine_doublure'] = D.fleece((170, 154, 122), (88, 74, 54), 95.0, 3, 0.4)
    h.dense['laine_doublure'] = 0.3
    coords = Q.cloth_coords(hd)

    def calotte_(t):
        q = Q.with_coords(t, *coords(t))
        c, hh = Mt.cloth(q, (54, 62, 68), (44, 50, 56), 'toile', 0.0026, nap=0.9, wear=0.5, seed=65)
        k = 0.080 * hd.scale * math.tau
        c, hh = Mt.embroidery(q, c, hh, 0.078 * hd.scale, 0.018, 'chevrons', (176, 134, 72), None, cell=0.022, wide=k, edge=(176, 134, 72))
        return Mt.embroidery(q, c, hh, 0.045 * hd.scale, 0.020, 'points', (176, 134, 72), None, cell=0.026, wide=k)
    h.recipes['laine_calotte'] = calotte_
    h.recipes['laine_calotte_bord'] = lambda t: Mt.cloth(t, (124, 50, 42), None, 'serge', 0.0022, seed=66)
    h.recipes['cuir_ceinture'] = lambda t: M.leather(t, (50, 34, 25), (102, 70, 46), 0.040, seed=16)
    h.recipes['cuir_blague'] = lambda t: M.leather(t, (76, 50, 32), (140, 98, 62), 0.0, seed=17)
    h.recipes['metal_boucle'] = lambda t: M.iron(t, (78, 74, 70), (152, 144, 134), rust=(94, 60, 40), amount=0.35, seed=5)

    def etain(t):                                                            # étain gravé : une frise de feuilles, deux filets
        c, hh = Mt.metal(t, (84, 80, 74), (176, 168, 152), 8, tarnish=(56, 52, 48), amount=0.5)
        y = t.P[:, 2] - 0.062                                                # l'axe de la chope suit -z
        q = T.Texels(**t.__dict__)
        q.S, q.V = -y.astype(F), t.V
        for at, wide, motif, cell in ((0.044, 0.030, 'feuilles', 0.034), (0.085, 0.016, 'chevrons', 0.013)):
            c, hh = Mt.embroidery(q, c, hh, at, wide, motif, (58, 54, 50), None, cell=cell, edge=(58, 54, 50), raise_=-0.0004, shine=0.0, line=0.09)
        return c, hh
    h.recipes['metal_etain'] = etain
    h.dense['metal_etain'] = 1.5
    h.recipes['metal_cercle'] = lambda t: Mt.metal(t, (104, 78, 42), (214, 170, 98), 9)
    h.recipes['bois_pipe'] = lambda t: M.timber(t, (58, 32, 20), (122, 72, 42), 8, axis=2, rings=150, crack=0.15)
    h.dense['bois_pipe'] = 1.6
    h.recipes['lueur_braise'] = V3.glow()
    h.recipes['bois_canne'] = lambda t: M.timber(t, (72, 46, 30), (138, 94, 58), 9, axis=2, rings=120, crack=0.4)
    h.recipes['bois_bec'] = lambda t: M.timber(t, (134, 98, 58), (196, 152, 96), 10, axis=2, rings=120, crack=0.2)
    h.recipes['oeil_canard'] = lambda t: (np.tile(np.array([22, 18, 18], F), (len(t), 1)), np.zeros(len(t), F))
    h.pose.update({'mains': [[-0.225, 1.060, -0.300], [0.350, 0.905, -0.190]], 'coudes': [[-0.70, -0.55, 0.80], [0.70, -0.10, 1.0]], 'poing': [0.0, 0.03, -1.0], 'arme': [0.045, 0.996, 0.05], 'arme_haut': [0, 0.05, -1],
                   'chest': [-0.05, -0.03, 0.0], 'head': [0.03, -0.08, 0.05]})
    h.finish(out, 'Le vieux à la pipe', "Il connaît toutes les histoires de l'île. Longue pipe, gilet de mouton brodé, bas jacquard, sabots et canne à tête de canard.", tete=(0.0, 1.635, -0.03), rayon=0.232)


def clog(t):
    """Sabot de bouleau : bois pâle, coups de ciseau, une vague peinte sur le dessus, boue."""
    c, h = M.timber(t, (134, 100, 64), (196, 156, 106), 11, axis=2, rings=60, crack=0.5)
    y, z, x = t.P[:, 1] - C.GROUND, t.P[:, 2], t.P[:, 0]
    d = np.abs(z + 0.105 + 0.010 * np.sin(x * 150))
    c = L.mix(c, (116, 50, 42), L.step(0.0055, 0.0030, d) * L.step(0.030, 0.038, y) * 0.85)
    d = np.abs(z + 0.122 + 0.010 * np.sin(x * 150))
    c = L.mix(c, (58, 68, 76), L.step(0.0045, 0.0025, d) * L.step(0.026, 0.034, y) * 0.85)
    m = L.step(0.032, 0.004, y + 0.012 * Mt.noise(t, 26, 3, 5))
    return L.mix(c, (92, 74, 54), m * 0.75), h


if __name__ == '__main__':
    B.main(3, 'habitue', {1: bucheron, 2: tricheuse, 3: fumeur})
