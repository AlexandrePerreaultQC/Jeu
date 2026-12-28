"""PNJ 5, l'artisan : trois nouveaux choix.
5.1 La teinturière, 5.2 Le tailleur de pierre, 5.3 Le cordonnier."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import drapes as D
import metiers as J
import visage as V

# écheveaux teints : (creux, dessus) de chaque couleur
LAINES = {
    'laine_garance': ((78, 34, 30), (146, 76, 58)),
    'laine_gaude': ((116, 92, 44), (184, 158, 92)),
    'laine_pastel': ((30, 44, 62), (84, 104, 130)),
    'laine_verte': ((48, 66, 42), (108, 126, 84)),
    'laine_ecrue': ((130, 116, 90), (204, 190, 158)),
}
INDIGO = (38, 50, 72)


def out_at(a):
    """Direction (du corps vers dehors) et côté, à l'angle a (0 : devant, + : à droite)."""
    return np.array([math.sin(a), 0, -math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])


def dyed_skin(top=None, soft=0.10, seed=9, color=INDIGO, most=0.86):
    """La teinture reste sur la peau : dans les plis et aux ongles ; elle s'efface vers top (hauteur
    dans le repère de la pièce)."""
    def stain(t, c, h):
        n = L.pmap(lambda p: L.fbm(p, 30, 4, seed), t.P)
        on = 0.78 + 0.30 * n + 0.15 * L.step(-60, -500, t.C1)
        if top is not None:
            on = on * L.step(top, top - soft, t.P[:, 1] + 0.035 * n)
        return L.mix(c, color, np.clip(on, 0, most)), h
    return stain


def dipped(c, up, color, high, low, n):
    """Bas d'une étoffe trempé dans la cuve : la teinture monte par capillarité, plus foncée en bas."""
    wet = L.step(high, low, up + 0.055 * n)[:, None]
    tint = c * (np.asarray(color, F) / 128)
    return c * (1 - wet) + (tint * 0.55 + np.asarray(color, F) * 0.45) * wet


# --- 5.1 -----------------------------------------------------------------------------

def teinturiere(draft, out):
    h = B.Habitant('05-artisan-1', {'sex': 'f', 'muscle': 0.35, 'fat': 0.0, 'shoulders': 2}, {
        **V.JEUNE_FEMME, 'age': 0.32, 'nose': 1.0, 'hump': 1.0, 'smile': 0.62, 'cheekbone': 1.24, 'mouth': 23.4, 'brow': 0.35, 'chin': 0.3, 'jawline': 0.18, 'lip_up': 0.85, 'eye': 1.10}, 'mat', 51, draft)
    hd = h.head
    k = hd.scale / 1000
    h.visage(low=1.352, wide=0.112, red=0.6, tired=0.18, brows=(44, 30, 24), brow_size=1.05, lips=(146, 72, 60), look=(-0.10, -0.03), eyes=dict(iris=((92, 72, 46), (50, 36, 26), (132, 100, 60)), red=0.12))
    trace = hd.pts([(-44, -30, 78), (-34, -36, 86), (-25, -44, 90)])        # la joue essuyée du dos de la main
    peau = h.recipes['derme_visage']

    def visage_(t):
        c, hh = peau(t)
        d = np.min([np.linalg.norm(t.P - p.astype(F), axis=1) for p in L.spline(trace, 9)], 0)
        n = L.pmap(lambda p: L.fbm(p, 70, 3, 4), t.P)
        return L.mix(c, INDIGO, L.step(0.0095, 0.0030, d + 0.005 * n) * 0.55), hh
    h.recipes['derme_visage'] = visage_
    brun = ((40, 26, 20), (80, 54, 38), (120, 86, 60))
    chignon = hd.at(6, 133, -44)

    def masse(g):
        g.ell(chignon, np.array([34, 28, 34]) * k, 0.008)
        g.ell(hd.at(3, 106, -42), np.array([27, 16, 28]) * k, 0.014)
        for q in range(4):                                                  # le chignon est enroulé
            a = q / 4 * math.tau
            g.path([chignon + np.array([math.cos(a + b) * 27, 10 * math.sin(b * 1.5 + q) + 5, math.sin(a + b) * 27]) * k for b in np.linspace(0, 1.9, 6)], 10.5 * k, 0.003, 12)

    def peigne(p, n):
        d = chignon - p
        if np.linalg.norm(d) < 43 * k:
            return np.cross([0.05, 1.0, 0.1], -d) / k * 0.02
        return L.unit(d)
    tete = Q.hair(h, 'tete', brun, line=[(-120, -80), (-60, -68), (-10, -30), (16, 16), (46, 46), (74, 62), (100, 70)], thick=6.5, length=0.085, gap=0.012, size=0.0080, smooth=True, tris=1700, extra=masse, ears=True, way=peigne, gravity=0.0, sway=0.05, room=0.050,
                  loose=[([(66, 40, 36), (73, 18, 44), (72, -12, 46), (66, -40, 52), (68, -56, 50)], 4.2), ([(62, 44, 48), (69, 24, 56), (67, 2, 60), (62, -14, 66)], 3.0), ([(-66, 40, 34), (-73, 16, 42), (-71, -16, 46), (-67, -34, 48)], 3.8),
                         ([(26, -72, -70), (30, -92, -66), (25, -112, -58)], 3.6), ([(-14, -74, -74), (-18, -96, -70), (-12, -112, -62)], 3.4)])
    info = Q.headband(h, tete, 'lin_bandeau', [(0, 71, 92), (82, 37, -6), (0, 4, -106)], width=0.034, thick=0.0034, lift=0.0016, n=52)
    i = int(np.argmin(np.linalg.norm(info[0] - hd.at(27, 72, 82), axis=1)))
    bag = L.Kitbag()                                                        # noué devant, deux pointes dressées
    p, n, side = info[0][i], info[1][i], L.unit(np.cross(info[1][i], [0, 1.0, 0]))
    Q.bow(bag, 'lin_bandeau', p + n * 0.003, n, side, 0.80, 0.0, tails=((side * 0.8 + [0, 0.75, 0], 0.050, 0.024), (-side * 0.8 + [0, 0.62, 0], 0.044, 0.024)), knot=0.0135)
    for s in (-1, 1):                                                       # anneaux de cuivre
        q = hd.field.cast(hd.at(s * 150, -33, -9), hd.at(0, 0, 0) - hd.at(s * 150, 0, 0))
        if q is not None:
            K.closed_tube(bag, 'metal_anneau', [q + np.array([s * 0.0010, -0.0085 + 0.0085 * math.cos(a), 0.0085 * math.sin(a)]) for a in np.linspace(0, math.tau, 14, endpoint=False)], 0.0011, 5, (1, 0, 0))
    h.add('tete', bag, 'noeud', 60)
    h.hands('poing', 'poing', bar=0.0140, bar_left=0.0150, red=0.4, stain=dyed_skin())

    chemise = h.wear(1.480, 1.05, neck=E.neckline(-0.052, 0.002), fabric='lin', ease=0.10, stretch=1.02, flare=0.02, m=104, seed=101, frames=30, lift=0.004)
    jupon = h.wear(1.000, 0.265, belt=(0.985, 0.022), fabric='lin', ease=0.12, stretch=1.04, flare=0.135, m=120, seed=102, arms=None)
    robe = h.wear(1.462, 0.370, belt=(0.985, 0.022), neck=E.neckline(-0.112, -0.012, sharp=1.25), fabric='laine', ease=0.11, stretch=1.03, flare=0.165, m=132, seed=103, lift=0.0125, extra=[jupon])
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.014, show=0, deep=1.300)
    h.garment(jupon, 'lin_jupon', (0, 1000), name='jupon', collar=0, hem=0.010, show=0.520)
    h.garment(robe, 'laine_robe', (1900, 2100), 0.990, 'robe', hem=0.014, collar=0.011)
    h.tuck(chemise)
    h.tuck(robe, 0.020, 0.040, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.074, 0.074, 0.076, 0.078, 0.072), 'laine', to=-0.212, ease=0.10, stretch=1.12, seed=14)
    h.sleeve(manche, 'laine_manche', (850, 0), cuff=0.044, cuff_mat='lin_revers')
    h.forearms(640, upper=-0.085, stain=dyed_skin(-0.285, 0.115, 10))
    h.hose((132, 118, 96), shoe=0.225)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.225, (850, 500), width=0.92, long=0.95, calf=0.98)
    C.laces(h, f, 'lacet', count=5)

    env = h.envelope([jupon, robe])
    tablier = D.apron(h, env, 0.992, 0.445, 0.82, seed=104, flare=0.13, m=60)
    D.sheet(h, tablier, 'lin_tablier', 'bas', 950, 'tablier', hem=0.013)
    h.clothes.append('tablier')
    env = h.envelope([jupon, robe, tablier])
    h.belt(env, 0.985, 0.036, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.0})
    bag = L.Kitbag()                                                        # écheveaux pendus à la ceinture
    for j, (a, mat, ln) in enumerate(((0.58, 'laine_garance', 0.235), (0.82, 'laine_gaude', 0.262), (1.06, 'laine_verte', 0.228), (1.30, 'laine_ecrue', 0.250), (-0.98, 'laine_pastel', 0.255), (-1.23, 'laine_garance', 0.226))):
        n, _ = out_at(a)
        p, q = env.around(0.962, a) + n * 0.021, env.around(0.962 - ln, a) + n * 0.023
        J.skein(bag, mat, p, q - p, n, long=ln, r=0.0142, turns=1.7 + 0.2 * (j % 3), seed=j + 1)
    h.add('bas', bag, 'echeveaux', 60)

    bag = L.Kitbag()
    J.paddle(bag, 'bois_pale', top=-0.440, low=1.040, blade=0.29, wide=0.050, r=0.0138)
    h.add('objet', bag, 'pale', 60)
    bag = L.Kitbag()                                                        # l'écheveau qui sort de la cuve
    J.skein(bag, 'laine_mouillee', (0, 0, -0.046), (0, 0, 1), (0, 1, 0), long=0.300, r=0.0155, turns=1.5, seed=9)
    h.add('objet_g', bag, 'echeveau', 60)

    # peinture
    ocre, creme = (146, 110, 60), (180, 166, 136)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (160, 148, 120), 'toile', 0.0022, wear=0.3, dirt=0.2, seed=101)

    def jupon_(t):
        c, hh = Mt.cloth(t, (104, 112, 108), (88, 98, 98), 'toile', 0.0026, wear=0.4, dirt=0.4, dirt_at=Mt.low(0.25, 0.36), seed=102)
        n = Mt.noise(t, 11, 3, 6)
        return dipped(c, jupon.hem_at(t, 0.0) - t.S, (58, 66, 78), 0.22, 0.02, n), hh
    h.recipes['lin_jupon'] = jupon_
    v0 = robe.spot(1.20, 0.0)[1]

    def robe_(t):
        c, hh = Mt.cloth(t, ocre, (122, 90, 50), 'serge', 0.0030, wear=0.55, dirt=0.35, dirt_at=Mt.low(0.36, 0.60), fade=0.5, nap=0.2, seed=103)
        c = dipped(c, robe.hem_at(t, 0.0) - t.S, (52, 66, 78), 0.20, 0.04, Mt.noise(t, 9, 4, 7))
        for d in (0.25, 0.75):
            c, hh = Mt.seam(t, c, hh, d * robe.wide, wide=robe.wide, stitch=0.0)
        x = (t.V - v0 + robe.wide / 2) % robe.wide - robe.wide / 2             # laçage du devant
        y = t.P[:, 1]
        on = (y > 1.085) & (y < 1.345)
        c = L.mix(c, (70, 50, 30), L.step(0.0022, 0.0010, np.abs(x)) * on * 0.85)
        z = ((y - 1.085) / 0.026) % 1.0
        lace = np.minimum(np.abs(x - 0.020 * (2 * z - 1)), np.abs(x + 0.020 * (2 * z - 1)))
        cord = L.step(0.0022, 0.0012, lace) * (np.abs(x) < 0.021) * on
        hole = L.step(0.0034, 0.0022, np.hypot(np.abs(x) - 0.020, (np.minimum(z, 1 - z)) * 0.026)) * on
        c = L.mix(L.mix(c, (188, 172, 136), cord * 0.95), (62, 44, 28), hole)
        return c, hh + 0.0012 * cord - 0.0010 * hole
    h.recipes['laine_robe'] = robe_
    h.recipes['laine_manche'] = lambda t: Mt.cloth(t, ocre, (122, 90, 50), 'serge', 0.0030, wear=0.5, dirt=0.2, nap=0.2, seed=105)
    h.recipes['lin_revers'] = lambda t: Mt.cloth(t, creme, (160, 148, 120), 'toile', 0.0022, wear=0.3, dirt=0.25, seed=106)

    def tablier_(t):
        c, hh = Mt.cloth(t, (166, 152, 124), (146, 132, 106), 'toile', 0.0030, wear=0.6, dirt=0.35, dirt_at=Mt.low(0.44, 0.75), seed=104)
        c = dipped(c, tablier.hem_at(t, 0.0) - t.S, (56, 64, 78), 0.075, 0.010, Mt.noise(t, 13, 4, 8))
        c = J.splashes(t, c, ((112, 58, 46), (142, 116, 62), (58, 68, 88)), 5, 17.0, 0.75, where=lambda P: L.step(0.90, 0.70, P[:, 1]))
        return J.wiped(t, c, [(-0.105, 0.800, 0.150, 0.10, (52, 62, 84)), (0.085, 0.770, 0.165, -0.16, (52, 62, 84)), (0.010, 0.690, 0.120, 0.05, (116, 60, 48))], 3), hh
    h.recipes['lin_tablier'] = tablier_
    h.recipes['lin_bandeau'] = lambda t: Mt.cloth(t, (50, 62, 74), (42, 54, 66), 'toile', 0.0022, wear=0.5, seed=107, pattern=Mt.several(Mt.stripes((166, 164, 150), 0.0115, 0.10), Mt.stripes((166, 164, 150), 0.0170, 0.08, 'S')))
    for mat, (low, high) in LAINES.items():
        h.cord_swatch(mat, low, high)
    h.cord_swatch('laine_mouillee', (18, 30, 48), (58, 78, 106))
    h.cord_swatch('lacet', (62, 46, 32), (124, 98, 68))

    def pale_(t):
        c, hh = M.timber(t, (100, 74, 50), (172, 138, 98), 8, axis=2, rings=110, crack=0.5)
        z = t.P[:, 2] + 0.06 * Mt.noise(t, 9, 3, 5)
        for a, b, col, w in ((0.36, 0.50, (112, 52, 40), 0.55), (0.56, 0.66, (124, 98, 44), 0.55), (0.70, 0.82, (32, 44, 64), 0.86)):
            c = L.mix(c, col, L.step(a, b, z) * w)
        return c, hh
    h.recipes['bois_pale'] = pale_

    def botte_(t):
        c, hh = Mt.boot(t, (54, 38, 28), (108, 78, 52), 8, mud=0.5, ground=C.GROUND)
        return J.splashes(t, c, ((52, 62, 84), (112, 58, 46)), 8, 30.0, 0.45), hh
    h.recipes['cuir_botte'] = botte_
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (50, 34, 24), (106, 74, 48), 0.036, stitch=0.010, seed=9)
    h.recipes['metal_boucle'] = lambda t: Mt.metal(t, (96, 66, 36), (206, 156, 92), 5)
    h.recipes['metal_anneau'] = lambda t: Mt.metal(t, (116, 72, 38), (226, 158, 96), 6)
    main_g, coude_g = [-0.300, 1.225, -0.335], [-0.75, -0.60, 0.45]
    h.pose.update({'mains': [main_g, [0.430, 1.055, -0.270]], 'coudes': [coude_g, [0.55, -0.25, 1.0]], 'poing': [0.03, 0.995, -0.07], 'arme': [0.03, 0.995, -0.07], 'arme_haut': [0.4, 0.05, 0.9],
                   'chest': [0.03, 0.08, 0.02], 'head': [0.02, 0.20, -0.03], 'hips': [0, 0.03, 0.03], 'pieds': [[-0.135, 0, -0.10], [0.150, 0, 0.06]], 'pointes': [[0, 0.20, 0], [0, -0.28, 0]]})
    h.finish(out, 'La teinturière', "Ses bras ont gardé le bleu du pastel. Écheveaux de garance, de gaude et de pastel à la ceinture, longue pale à remuer les cuves.", tete=(0.0, 1.665, -0.02), rayon=0.232)


# --- 5.2 -----------------------------------------------------------------------------

def tailleur(draft, out):
    h = B.Habitant('05-artisan-2', {'muscle': 0.95, 'fat': 0.55, 'shoulders': 20, 'limb': 1.08, 'hand': 1.10}, {
        'age': 0.58, 'fat': 0.22, 'nose': 1.14, 'nose_wide': 1.28, 'crooked': 3.0, 'hump': 1.5, 'jaw': 6, 'chin': 2.0, 'brow': 1.30, 'squint': 0.30, 'fold': 0.55, 'bag': 0.5, 'neck': 1.18, 'cheekbone': 1.1, 'mouth': 26, 'wide': 1.03, 'ear': 1.08}, 'clair', 52, draft)
    h.visage(low=1.310, wide=0.150, red=1.0, tired=0.4, beard=0.55, beard_color=(92, 80, 68), brows=(98, 76, 56), brow_grey=0.35, brow_size=1.6, look=(0.02, -0.03), eyes=dict(iris=((98, 112, 118), (58, 70, 78), (128, 120, 90)), red=0.3))
    gris = ((86, 70, 56), (130, 110, 90), (166, 148, 124))
    Q.handlebar(h, 'moustache', gris, reach=60.0, rise=20.0, size=7.4, count=11, lift=6.0, grey=((176, 162, 140), 0.35))
    h.hands('poing', 'poing', bar=0.0165, bar_left=0.0108, red=0.8, hairy=0.4, veins=0.35)

    chemise = h.wear(1.488, 0.560, belt=(0.985, 0.024), neck=E.neckline(-0.058, 0.010, point=0.060), fabric='lin', ease=0.15, stretch=1.05, flare=0.125, m=128, seed=111)
    h.garment(chemise, 'lin_chemise', (2200, 1300), 0.985, 'chemise', hem=0.010, collar=0.020)
    h.tuck(chemise)
    manche = h.arm_cloth((0.084, 0.083, 0.083, 0.084, 0.076), 'lin', to=-0.212, ease=0.16, stretch=1.17, seed=15)
    h.sleeve(manche, 'lin_manche', (900, 0), cuff=0.050)
    h.forearms(640, hairy=0.75, upper=-0.085)
    braie = h.leg_cloth((0.092, 0.090, 0.086, 0.083, 0.078), 'drap', to=-0.600, ease=0.14, stretch=1.11)
    h.trousers(braie, 'drap_braie', (550, 520), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.235, (950, 520), width=1.06, loose=0.004, cuff=0.024)
    C.laces(h, f, 'lacet', count=4)

    env, bib, jupe = D.bib_apron(h, [chemise], 'cuir_tablier', top=1.340, low=0.500, half=(0.60, 0.86, 1.10), skirt=0.92, belt=0.052, seed=112, flare=0.14)
    h.belt(env.under, 0.985, 0.052, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': -0.03, 'r': 0.0040}, thick=0.0065, lift=D.BELT_OVER, press=False)
    bag = L.Kitbag()
    a = 1.18                                                                # équerre glissée dans la ceinture, à droite
    n, s = out_at(a)
    p = env.around(0.985, a) + n * 0.011 + [0, 0.052, 0]
    low = env.around(0.800, a) + n * 0.010
    J.square(bag, 'metal_outil', p, n, low - p, a=0.215, b=0.120, wide=0.021, thick=0.0034)
    for j, a in enumerate((-0.80, -0.96, -1.12)):                           # ciseaux de rechange, à gauche
        n, s = out_at(a)
        q = env.around(0.985, a) + n * 0.016
        J.section(bag, 'metal_ciseau', [q + [0, 0.066 - 0.006 * j, 0], q + [0, 0.060 - 0.006 * j, 0], q + [0, 0.02, 0], q - [0, 0.060, 0] + n * 0.004, q - [0, 0.120, 0] + n * 0.010, q - [0, 0.135, 0] + n * 0.011], [0.0100, 0.0122, 0.0082, 0.0082, 0.0120, 0.0130], [0.0100, 0.0122, 0.0082, 0.0076, 0.0040, 0.0012], n, 8, power=3.0)
    n, s = out_at(1.62)
    J.plumb(bag, env.around(0.950, 1.62) + n * 0.024, drop=0.145, n=n)
    h.add('bas', bag, 'outils', 60)
    poche, nor = J.pocket(h, env, -0.052, 1.225, 0.082, 0.078, thread='lacet')
    bag = L.Kitbag()                                                        # craie et crayon de charpentier
    for j, (dx, mat, ln, r) in enumerate(((-0.018, 'craie', 0.050, 0.0065), (0.008, 'bois_manche', 0.066, 0.0052))):
        L.tube(bag, mat, [poche + [dx, -0.012, 0] - nor * 0.004, poche + [dx * 1.1, ln * 0.5, 0], poche + [dx * 1.2, ln - 0.001, 0], poche + [dx * 1.2, ln, 0]], [r, r, r * 0.92, r * 0.5], 7)
    h.add('torse', bag, 'craies', 60)

    bag = L.Kitbag()
    J.mallet(bag)
    h.add('objet', bag, 'maillet', 60)
    bag = L.Kitbag()
    J.chisel(bag, 'metal_ciseau', 0.250, -0.092)
    h.add('objet_g', bag, 'ciseau', 60)

    # peinture : tout est poudré de pierre
    poudre = (190, 182, 164)
    lin, russet = (150, 140, 118), ((54, 36, 26), (124, 86, 56))
    h.recipes['derme_visage'] = J.dusty(h.recipes['derme_visage'], poudre, 0.42, 0.9, 3, 16.0)

    def chemise_(t):
        c, hh = Mt.cloth(t, lin, (130, 122, 102), 'toile', 0.0026, wear=0.6, dirt=0.4, dirt_at=lambda P: L.step(1.10, 1.36, P[:, 1]) * 0.45 + 0.2, seed=111)
        w = chemise.wide
        s0, v0 = chemise.spot(0.74, 1.9)
        return Mt.patch(t, c, hh, s0, v0, 0.080, 0.075, (108, 104, 92), 4, turn=0.1, wide=w, thread=(196, 186, 156))
    h.recipes['lin_chemise'] = J.dusty(chemise_, poudre, 0.45, 0.45, 4)
    h.recipes['lin_manche'] = J.dusty(lambda t: Mt.cloth(t, lin, (130, 122, 102), 'toile', 0.0026, wear=0.6, dirt=0.4, dirt_at=lambda P: 0.65 - 0.40 * L.step(0.0, -0.20, P[:, 1]), seed=113), poudre, 0.45, 0.45, 5)
    h.recipes['drap_braie'] = J.dusty(lambda t: Mt.cloth(t, (70, 72, 72), (56, 58, 60), 'serge', 0.0034, dirt=0.4, dirt_at=lambda P: np.full(len(P), 0.38, F), wear=0.7, nap=0.4, seed=114), poudre, 0.55, 0.4, 6)

    def cuir(cloth, seed):
        def paint(t):
            c, hh = Mt.leather(t, *russet, 0.0, seed=seed)
            q = np.stack([t.P[:, 0] * 16, t.P[:, 1] * 260, t.P[:, 2] * 16], 1).astype(F) + 6 * t.P[:, :1]
            cut = L.step(0.62, 0.80, L.gnoise(q, seed + 3)) * L.step(-0.1, 0.3, Mt.noise(t, 9, 2, seed + 4))   # entailles des outils
            c = L.mix(c, (150, 112, 76), cut * 0.30)
            for e in (0.010, float(cloth.wide) - 0.010):
                c, hh = Mt.seam(t, c, hh, e, stitch=0.0085, thread=(178, 154, 112))
            return Mt.seam(t, c, hh, cloth.hem_at(t, 0.012), axis='S', stitch=0.0085, thread=(178, 154, 112))
        return J.dusty(paint, poudre, 0.62, 0.35, seed + 5, 11.0)
    h.recipes['cuir_tablier'], h.recipes['cuir_tablier_bas'] = cuir(bib, 21), cuir(jupe, 22)
    h.recipes['cuir_sangle'] = lambda t: Mt.leather(t, (46, 32, 24), (104, 72, 46), 0.022, stitch=0.0, seed=23)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (40, 28, 22), (92, 62, 42), 0.052, stitch=0.011, seed=24)
    h.recipes['cuir_poche'] = J.dusty(lambda t: Mt.leather(t, (66, 46, 32), (136, 98, 64), 0.0, seed=25), poudre, 0.5, 0.35, 8)
    h.recipes['cuir_botte'] = J.dusty(lambda t: Mt.boot(t, (50, 36, 28), (104, 74, 50), 4, mud=0.5, ground=C.GROUND), poudre, 0.6, 0.6, 9)
    h.cord_swatch('lacet', (62, 46, 32), (124, 98, 68))
    h.cord_swatch('corde')
    h.recipes['craie'] = lambda t: (np.tile(np.array([206, 200, 184], F), (len(t), 1)) * (0.94 + 0.08 * Mt.noise(t, 200, 2, 3))[:, None], np.zeros(len(t), F))
    h.recipes['metal_boucle'] = lambda t: M.iron(t, (78, 74, 70), (152, 144, 134), rust=(94, 60, 40), amount=0.35, seed=5)
    h.recipes['metal_rivet'] = h.recipes['metal_boucle']
    h.recipes['metal_outil'] = lambda t: M.iron(t, (74, 70, 66), (156, 148, 138), rust=(94, 60, 40), amount=0.30, seed=6)
    h.recipes['metal_ciseau'] = lambda t: M.iron(t, (72, 68, 66), (164, 156, 146), rust=(94, 60, 40), amount=0.25, seed=7)
    h.recipes['metal_plomb'] = lambda t: M.iron(t, (62, 62, 62), (122, 120, 116), amount=0.1, seed=8)
    h.recipes['bois_manche'] = lambda t: M.timber(t, (98, 66, 40), (164, 118, 74), 6, axis=2, rings=110, crack=0.4)

    def maillet_(t):
        c, hh = M.timber(t, (88, 60, 38), (158, 116, 74), 9, axis=2, rings=90, crack=0.9)
        dent = L.step(0.25, 0.55, Mt.noise(t, 60, 3, 12)) * L.step(-0.085, -0.130, t.P[:, 2]) * (np.hypot(t.P[:, 0], t.P[:, 1]) > 0.045)
        return J.dusty(lambda q: (L.mix(c, (176, 140, 98), dent * 0.6), hh - 0.0014 * dent), poudre, 0.5, 0.3, 10)(t)
    h.recipes['bois_maillet'] = maillet_
    main_d, coude_d = [0.415, 1.085, -0.285], [0.75, -0.55, 0.55]
    arme = B.grip(main_d, coude_d, 82)
    h.pose.update({'mains': [[-0.225, 1.095, -0.315], main_d], 'coudes': [[-0.80, -0.55, 0.55], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [0.9, 0.0, 0.3],
                   'chest': [0.0, 0.05, 0.0], 'head': [0.0, 0.10, 0.03], 'pieds': [[-0.138, 0, -0.03], [0.148, 0, 0.06]], 'pointes': [[0, 0.26, 0], [0, -0.30, 0]]})
    h.finish(out, 'Le tailleur de pierre', "Il a bâti la moitié des murs de l'île. Moustache en guidon, tablier de cuir poudré de pierre, maillet, ciseaux, équerre et fil à plomb.", tete=(0.0, 1.655, -0.02), rayon=0.232)


# --- 5.3 -----------------------------------------------------------------------------

def cordonnier(draft, out):
    h = B.Habitant('05-artisan-3', {'muscle': -0.1, 'fat': -0.3, 'hunch': 20, 'limb': 0.94}, {
        'age': 0.85, 'fat': -0.35, 'nose': 1.16, 'nose_long': 6, 'hump': 1.2, 'chin': 1.5, 'brow': 0.9, 'squint': 0.22, 'smile': 0.45, 'fold': 0.85, 'bag': 0.8, 'hood': 0.6, 'ear': 1.20, 'mouth': 24.5, 'lip_up': 0.3, 'cheekbone': 1.15, 'neck': 0.92}, 'pale', 53, draft)
    hd = h.head
    blanc = ((136, 124, 104), (184, 170, 146), (214, 202, 176))
    h.visage(red=0.9, tired=0.5, spots=0.4, brows=(150, 138, 118), brow_grey=0.8, brow_size=1.5, look=(0.03, -0.07), eyes=dict(iris=((104, 118, 112), (62, 74, 74), (136, 128, 96)), red=0.35))

    def houppe(p, n):                                                       # deux houppes qui partent de côté
        x, y, z = (float(q[0]) for q in hd.local(p[None]))
        return np.array([np.sign(x) * (0.62 if abs(x) > 30 else 0.15), 0.22 - 0.75 * L.step(-14, -56, y), 0.75])
    Q.hair(h, 'tete', blanc, line=[(-120, -90), (-60, -78), (-10, -34), (12, 6), (30, 40)], bald=[(-130, 22), (-60, 44), (-10, 58), (30, 40)], thick=11, length=0.046, gap=0.0082, size=0.0074, way=houppe, gravity=0.12, sway=0.5, curl=0.005, free=0.8, tris=700, far=0.026, rows=5)
    J.spectacles(h)
    J.lip_nails(h)
    h.hands('poing', 'poing', bar=0.0135, bar_left=0.0275, spots=0.8, red=0.6, dirt=0.35)

    tunique = h.wear(1.486, 0.550, belt=(0.985, 0.022), neck=E.neckline(-0.042, 0.010), fabric='laine', ease=0.14, stretch=1.05, flare=0.100, m=128, seed=121)
    h.garment(tunique, 'laine_tunique5', (2100, 1400), 0.985, 'cotte', hem=0.012, collar=0.018)
    h.tuck(tunique)
    manche = h.arm_cloth((0.072, 0.069, 0.066, 0.063, 0.054), 'laine', to=-0.385, ease=0.18, stretch=1.17, seed=16)
    h.sleeve(manche, 'laine_manche', (850, 560), cuff=0.030, cuff_mat='lin_revers')
    h.forearms(520)
    chausse = h.leg_cloth((0.088, 0.082, 0.074, 0.066, 0.046), 'laine', to=-0.742, ease=0.10, stretch=1.10)
    h.trousers(chausse, 'laine_chausse', (520, 560), cuff=0.0, ankle=True)
    f = C.shoe(h, 'cuir_soulier', 'soulier', 0.112, (1000, 0), width=0.96, point=0.010)
    C.laces(h, f, 'lacet', count=3)

    env, bib, jupe = D.bib_apron(h, [tunique], 'cuir_tablier', top=1.320, low=0.585, half=(0.56, 0.80, 1.05), skirt=0.92, belt=0.032, seed=122, flare=0.12)
    h.belt(env.under, 0.985, 0.032, 'cuir_ceinture', thick=0.005, lift=D.BELT_OVER, press=False)
    bag = L.Kitbag()                                                        # nœud du tablier, dans le dos
    n, s = out_at(math.pi)
    Q.bow(bag, 'cuir_ceinture', env.around(0.985, math.pi) + n * 0.008, n, s, 0.9, 1.0, tails=((s * 0.25 - [0, 1.0, 0], 0.150, 0.024), (-s * 0.20 - [0, 1.0, 0], 0.120, 0.024)))
    h.add('torse', bag, 'noeud_tablier')
    poche, nor = J.pocket(h, env, 0.0, 1.205, 0.128, 0.080)
    bag = L.Kitbag()                                                        # alènes et poinçons dans la poche
    for j, (dx, tilt, ln) in enumerate(((-0.044, -0.22, 0.064), (-0.022, -0.05, 0.076), (0.002, 0.10, 0.060), (0.026, 0.05, 0.072), (0.046, 0.26, 0.058))):
        J.awl(bag, poche + [dx, -0.012, 0.0] + nor * 0.002, (tilt, 1.0, -0.10 - 0.05 * (j % 2)), ln, r=0.0088 + 0.0008 * (j % 2))
    h.add('torse', bag, 'alenes', 60)

    # une paire de petits souliers neufs, pendus au cou par leurs lacets
    bag = L.Kitbag()
    bout = []
    for s, y in ((1, 1.215), (-1, 1.165)):
        p = env.front(s * 0.112, y)
        n = env.normal([p], 0.02)[0].astype(float)
        toe = L.unit(np.array([s * 0.62, -0.62, -0.42]))
        up = L.unit(np.array([s * 0.35, 0.85, -0.25]))
        at = p + n * 0.034
        J.shoe_prop(h, 'torse', 'soulier_%s' % ('d' if s > 0 else 'g'), 'cuir_neuf', at, L.aim(toe, up), 'soulier', tris=460, scale=0.58, shaft=0.095, point=0.010)
        bout.append((at + up * 0.058 - toe * 0.022, n))
    (e0, n0), (e1, n1) = bout
    way = [e0, e0 + [-0.006, 0.030, -0.004], env.front(0.088, 1.330), env.front(0.086, 1.420), env.top(0.078, -0.010), env.back(0.052, 1.470), env.back(0.0, 1.462), env.back(-0.052, 1.470), env.top(-0.078, -0.010), env.front(-0.086, 1.420), env.front(-0.088, 1.300), e1 + [0.006, 0.030, -0.004], e1]
    way = np.array([w for w in way if w is not None])
    for lift in (0.0042, 0.0080):
        line = L.spline(way, 60)
        line[4:-4] = env.settle(line[4:-4], 0.0030) + env.normal(line[4:-4], 0.01) * (lift - 0.003)
        K.rope(bag, 'lacet', K.smooth_line(line, 3) + [0.0025 * (lift > 0.005), 0, 0], 0.0026, 0, 5)
    for e, n in bout:
        K.ball(bag, 'lacet', e, 0.0065, n, 5, 8, 0.9)
    h.add('torse', bag, 'lacets_cou', 60)

    bag = L.Kitbag()
    J.hammer(bag)
    h.add('objet', bag, 'marteau', 60)
    # le soulier en chantier, semelle en l'air
    J.shoe_prop(h, 'objet_g', 'soulier_main', 'cuir_neuf', (0.0, 0.028, 0.012), L.aim((0, 0.10, -1), (0, -1, 0)), 'botte', tris=800, scale=0.86, shaft=0.150)

    # bobine de fil poissé et pinces à la ceinture
    bag = L.Kitbag()
    n, s = out_at(1.22)
    p = env.around(0.985, 1.22) + n * 0.020
    K.rope(bag, 'lacet', [p + [0, 0.012, 0], p - [0, 0.030, 0] + n * 0.004, p - [0, 0.058, 0] + n * 0.006], 0.0022, 6, 4)
    c = p - [0, 0.080, 0] + n * 0.012
    for j in range(13):                                                     # pelote : des tours croisés
        a = j * 2.399
        axis = L.unit(np.array([math.cos(a), 0.55 * math.sin(a * 1.7), math.sin(a)]))
        u = L.unit(np.cross(axis, [0.1, 1.0, 0.2]))
        w = np.cross(axis, u)
        K.closed_tube(bag, 'fil_poisse', [c + (u * math.cos(q) + w * math.sin(q)) * 0.0225 for q in np.linspace(0, math.tau, 16, endpoint=False)], 0.0046, 5, axis, ref=K.CORD)
    h.add('bas', bag, 'pelote', 60)

    # peinture
    mousse, creme = (84, 88, 74), (178, 166, 140)

    def tunique_(t):
        c, hh = Mt.cloth(t, mousse, (70, 76, 64), 'chevron', 0.0030, wear=0.65, dirt=0.35, dirt_at=Mt.low(0.58, 0.75), fade=0.5, nap=0.3, seed=121)
        s0, v0 = tunique.spot(0.70, 2.1)
        c, hh = Mt.patch(t, c, hh, s0, v0, 0.085, 0.080, (112, 84, 58), 5, turn=-0.1, wide=tunique.wide, thread=(190, 174, 136))
        return Mt.embroidery(t, c, hh, tunique.hem_at(t, 0.030), 0.016, 'croix', (160, 138, 96), None, wide=tunique.wide, cell=0.022)
    h.recipes['laine_tunique5'] = tunique_
    h.recipes['laine_manche'] = lambda t: Mt.cloth(t, mousse, (70, 76, 64), 'chevron', 0.0030, wear=0.6, dirt=0.25, nap=0.3, seed=123)
    h.recipes['lin_revers'] = lambda t: Mt.cloth(t, creme, (158, 146, 122), 'toile', 0.0022, wear=0.4, dirt=0.35, seed=124)
    h.recipes['laine_chausse'] = lambda t: Mt.cloth(t, (92, 68, 52), (76, 56, 44), 'serge', 0.0030, wear=0.6, dirt=0.35, dirt_at=lambda P: np.full(len(P), 0.35, F), nap=0.3, seed=125)

    def cuir(cloth, seed):
        def paint(t):
            c, hh = Mt.leather(t, (92, 62, 38), (172, 126, 80), 0.0, seed=seed)
            n = Mt.noise(t, 13, 4, seed + 2)
            c = L.mix(c, (48, 34, 26), L.step(0.18, 0.55, n) * 0.55)               # cirage et poix
            for e in (0.010, float(cloth.wide) - 0.010):
                c, hh = Mt.seam(t, c, hh, e, stitch=0.0080, thread=(206, 186, 142))
            return Mt.seam(t, c, hh, cloth.hem_at(t, 0.012), axis='S', stitch=0.0080, thread=(206, 186, 142))
        return paint
    h.recipes['cuir_tablier'], h.recipes['cuir_tablier_bas'] = cuir(bib, 31), cuir(jupe, 32)
    h.recipes['cuir_poche'] = lambda t: Mt.leather(t, (72, 46, 30), (140, 96, 60), 0.0, seed=33)
    h.recipes['cuir_sangle'] = lambda t: Mt.leather(t, (62, 42, 28), (126, 88, 56), 0.022, stitch=0.0, seed=34)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (58, 40, 28), (120, 84, 54), 0.030, stitch=0.0, seed=35)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (44, 32, 26), (96, 68, 48), 6, mud=0.35, ground=C.GROUND)

    def neuf(t):                                                            # cuir neuf, semelle claire, clous
        c, hh = Mt.leather(t, (112, 60, 34), (190, 118, 70), 0.0, seed=36)
        y = t.P[:, 1] - C.GROUND
        sole = L.step(0.011, 0.008, y)
        c = L.mix(c, L.mix((150, 116, 78), (178, 146, 104), 0.5 + 0.5 * Mt.noise(t, 40, 3, 7)), sole)
        under = (t.N[:, 1] < -0.6) & (y < 0.012)
        d, _, _ = L.pmap(lambda p: L.cells(p * np.array([1, 0, 1], F), 90, 8), t.P)
        nail = L.step(0.16, 0.10, d) * under
        rim = np.exp(-(((y - 0.012) / 0.0014) ** 2))
        return L.mix(L.mix(c, (70, 62, 56), nail * 0.9), (214, 196, 156), rim * 0.45), hh + 0.0008 * nail
    h.recipes['cuir_neuf'] = neuf
    h.cord_swatch('lacet', (62, 46, 32), (132, 104, 72))
    h.cord_swatch('fil_poisse', (116, 92, 58), (196, 172, 122))
    h.recipes['os_besicles'] = lambda t: M.ivory(t, (92, 66, 40), (168, 130, 84), 5)
    h.recipes['metal_rivet'] = lambda t: Mt.metal(t, (104, 74, 38), (214, 170, 98), 5)
    h.recipes['metal_clou'] = lambda t: M.iron(t, (92, 88, 84), (176, 168, 158), amount=0.1, seed=6)
    h.recipes['metal_marteau'] = lambda t: M.iron(t, (72, 68, 66), (166, 158, 148), rust=(94, 60, 40), amount=0.25, seed=7)
    h.recipes['metal_outil'] = h.recipes['metal_clou']
    h.recipes['bois_manche'] = lambda t: M.timber(t, (98, 66, 40), (170, 124, 78), 6, axis=2, rings=110, crack=0.4)
    h.recipes['bois_alene'] = lambda t: M.timber(t, (84, 48, 30), (158, 104, 64), 7, axis=1, rings=140, crack=0.2)
    main_d, coude_d = [0.375, 1.205, -0.300], [0.80, -0.70, 0.35]
    arme = B.grip(main_d, coude_d, 78)
    h.pose.update({'mains': [[-0.165, 1.075, -0.335], main_d], 'coudes': [[-0.80, -0.55, 0.60], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [0, 0.3, -1],
                   'chest': [-0.05, 0.06, 0.0], 'head': [-0.06, 0.16, 0.04], 'pieds': [[-0.125, 0, -0.10], [0.135, 0, 0.06]], 'pointes': [[0, 0.22, 0], [0, -0.26, 0]]})
    h.finish(out, 'Le cordonnier', "Il ressemelle toute l'île : besicles sur le nez, clous entre les lèvres, souliers neufs pendus au cou, alènes au tablier.", tete=(0.0, 1.645, -0.04), rayon=0.232)


if __name__ == '__main__':
    B.main(5, 'artisan', {1: teinturiere, 2: tailleur, 3: cordonnier})
