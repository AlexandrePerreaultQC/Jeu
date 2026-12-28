"""PNJ 6, le bourgeois : trois nouveaux choix.
6.1 Le notaire, 6.2 L'armatrice, 6.3 Le jeune élégant."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import bureau as U
import chaussures as C
import coiffes as Q
import drapes as D
import objets as O
import visage as V
from pnj_05 import out_at

VAIR = ((86, 75, 66), (126, 112, 97), (180, 164, 141))                       # petit-gris
HERMINE = ((160, 148, 127), (190, 176, 153), (216, 204, 180))


def buttons(h, env, mat, ys, x=0.0, r=0.0072, piece='torse', name='boutons', high=0.75):
    """Rang de boutons bombés sur le devant. ys : hauteurs."""
    bag = L.Kitbag()
    for y in ys:
        p = env.front(x, y)
        if p is not None:
            n = env.normal([p], 0.02)[0].astype(float)
            K.dome(bag, mat, p + n * 0.0012, n, r, high, 8, 2)
    h.add(piece, bag, name, 60)


def chain(bag, mat, line, r=0.0042, wire=0.0013, sides=6):
    """Chaîne de maillons alternés le long d'une ligne."""
    P = K.resample(np.asarray(line, float), max(int(L.arc_length(np.asarray(line, float))[-1] / (r * 1.75)), 3))
    T_ = L.unit(np.gradient(P, axis=0))
    for i, (p, t) in enumerate(zip(P, T_)):
        a = L.unit(np.cross(t, [0.2, 0.3, 1.0]))
        b = np.cross(t, a)
        w = a if i % 2 else b
        K.closed_tube(bag, mat, [p + t * math.cos(q) * r * 1.25 + w * math.sin(q) * r * 0.78 for q in np.linspace(0, math.tau, sides, endpoint=False)], wire, 3, tuple(np.cross(t, w)))


# --- 6.1 -----------------------------------------------------------------------------

def notaire(draft, out):
    h = B.Habitant('06-bourgeois-1', {'muscle': -0.10, 'fat': 0.15, 'shoulders': 6}, {
        'age': 0.62, 'long': 1.05, 'fat': -0.18, 'nose': 1.12, 'nose_long': 5, 'hump': 2.4, 'nose_wide': 0.90, 'chin': 3, 'brow': 1.0, 'brow_y': 2.0, 'squint': 0.30, 'smile': 0.16, 'fold': 0.6, 'bag': 0.55, 'hood': 0.5,
        'cheekbone': 1.2, 'lip_up': 0.35, 'neck': 0.95, 'crook': 1.3}, 'pale', 61, draft)
    hd = h.head
    h.visage(hide=lambda v: hd.local(v)[1] > 72, red=0.45, tired=0.55, brows=(70, 60, 52), brow_grey=0.35, brow_size=1.3, look=(0.05, -0.05), eyes=dict(iris=((96, 108, 104), (56, 66, 68), (126, 116, 84)), red=0.25))
    gris = ((66, 58, 50), (108, 98, 86), (154, 142, 124))
    rouleau = Q.chaperon(h, 'drap_vin', side=-1, seed=2)
    Q.hair(h, 'tete', gris, line=[(-120, -92), (-60, -78), (-10, -38), (14, -10), (32, 30)], thick=6, length=0.050, gap=0.0125, size=0.0085, hat=rouleau, tuck=6, curl=0.003, sway=0.25, tris=460, want=lambda v: hd.local(v)[1] < 30)
    Q.beard(h, 'bouc', gris, thick=4, long=30, wide=0.40, length=0.030, gap=0.0095, size=0.0062, mustache=0.95, edge=Q.BOUC, seed=5, tris=420)

    def encre(t, c, hh):                                                    # l'encre a gagné deux doigts
        n = Mt.noise(t, 60, 3, 8)
        on = L.step(0.040, 0.055, t.P[:, 0] + 0.008 * n) * L.step(0.004, -0.012, t.P[:, 2])
        return L.mix(c, (34, 34, 44), on * 0.55), hh
    h.hands('poing', 'poing', bar=0.0098, bar_left=0.0060, red=0.3, stain=encre)

    chemise = h.wear(1.498, 1.05, neck=E.neckline(-0.014, 0.010), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=131, frames=30, lift=0.004)
    robe = h.wear(1.486, 0.112, belt=(0.995, 0.022), neck=E.neckline(-0.040, 0.010, point=0.030), fabric='drap', ease=0.14, stretch=1.04, flare=0.185, m=140, seed=132, lift=0.011)
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.022, show=0)
    h.garment(robe, 'drap_robe', (2100, 3000), 0.985, 'robe', hem=0.0, collar=0.0)
    h.tuck(chemise)
    h.tuck(robe, 0.020, 0.040, 'torse', 'chemise_haut')
    dessous = h.arm_cloth((0.062, 0.060, 0.058, 0.055, 0.043), 'lin', to=-0.462, ease=0.10, stretch=1.10, seed=12)
    h.sleeve(dessous, 'lin_chemise', (0, 420), name='poignet', cuff=0.020, head_rows=dessous.row(EL + 0.02))
    manche = h.arm_cloth((0.082, 0.086, 0.096, 0.110, 0.122), 'drap', to=-0.420, ease=0.12, stretch=1.08, seed=16)
    h.sleeve(manche, 'drap_manche', (850, 900), cuff=0.0, lined=0.17)
    h.hose((52, 46, 44), shoe=0.090)
    C.shoe(h, 'cuir_soulier', 'soulier', 0.090, (850, 0), width=0.94, point=0.022)
    env = h.envelope([robe])

    D.fur(h, 'torse', 'col', robe.P[0] + robe.N[0] * 0.006 - [0, 0.008, 0], 0.0165, VAIR, closed=True, teeth=0.0110, seed=1)
    D.fur(h, 'bas', 'ourlet', robe.P[-1] + [0, 0.012, 0], 0.0180, VAIR, closed=True, rows=(-0.2, 0.8, 1.7), back=0, teeth=0.0145, length=2.0, seed=2)
    D.fur(h, 'avant_bras_d', 'poignets', manche.P[-1] + [0, 0.006, 0], 0.0150, VAIR, closed=True, back=2, seed=3, shift=(0, -EL, 0))
    buttons(h, env, 'metal_bouton', np.linspace(1.395, 1.045, 9))
    h.belt(env, 0.985, 0.028, 'cuir_ceinture', buckle={'mat': 'metal_laiton', 'x': 0.0})

    bag = L.Kitbag()                                                        # chaîne d'office et son grand sceau
    p0 = env.front(0.0, 1.235)
    col = lambda s: [env.front(s * 0.118, 1.445), env.front(s * 0.100, 1.380), env.front(s * 0.058, 1.295), p0 + [s * 0.012, 0.020, 0]]
    ligne = np.array([env.top(0.110, 0.0), *col(1)])
    for s in (1, -1):
        line = L.spline(ligne * [s, 1, 1], 60)
        line = env.settle(line, 0.0050)
        chain(bag, 'metal_laiton', line, 0.0050, 0.0015)
    n0 = env.normal([p0], 0.02)[0].astype(float)
    O.lathe(bag, 'metal_sceau', p0 + n0 * 0.005 - [0, 0.012, 0], n0, [(0.0004, 0.0062), (0.0175, 0.0060), (0.0195, 0.0078), (0.0265, 0.0070), (0.0280, 0.0035), (0.0265, 0.0), (0.0004, -0.001)], 20, (0, 1, 0))
    h.add('torse', bag, 'chaine', 60)
    bag = L.Kitbag()
    n, s = out_at(-0.98)
    U.ink_set(bag, env.around(0.978, -0.98) + n * 0.012, n, s)
    n, s = out_at(0.98)
    U.girdle_book(h, bag, env.around(0.978, 0.98) + n * 0.006, n, s)
    h.add('bas', bag, 'ecritoire', 60)

    bag = L.Kitbag()                                                        # la charte qu'il présente
    U.charter(bag)
    h.add('objet', bag, 'charte', 60, sheets=('parchemin',))
    bag = L.Kitbag()                                                        # sa plume d'oie
    Q.feather(bag, 'plume_oie', (0.002, 0, 0.010), (0.10, 0.16, -1.0), (0, 1, 0), length=0.250, width=0.036, bend=0.35, rows=10)
    L.tube(bag, 'os_plume', [(0.002, 0, 0.012), (0.001, -0.003, 0.050), (0.0, -0.008, 0.092), (0.0, -0.010, 0.104)], [0.0026, 0.0025, 0.0020, 0.0004], 6)
    h.add('objet_g', bag, 'plume', 60, sheets=('plume_oie',))

    # peinture
    ardoise, vin, creme = (58, 60, 62), (92, 38, 40), (182, 170, 142)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (162, 150, 124), 'toile', 0.0020, wear=0.1, dirt=0.05, seed=131)

    def robe_(t):
        c, hh = Mt.cloth(t, ardoise, (48, 50, 54), 'serge', 0.0026, wear=0.25, dirt=0.12, dirt_at=Mt.low(0.10, 0.22), nap=0.35, seed=132)
        for d in (0.25, 0.75):
            c, hh = Mt.seam(t, c, hh, d * robe.wide, wide=robe.wide, stitch=0.0)
        c, hh = Mt.seam(t, c, hh, robe.spot(1.2, 0.0)[1], wide=robe.wide, stitch=0.0)
        return Mt.embroidery(t, c, hh, robe.hem_at(t, 0.062), 0.030, 'feuilles', (150, 128, 84), None, wide=robe.wide, cell=0.040, edge=(150, 128, 84))
    h.recipes['drap_robe'] = robe_
    h.recipes['drap_manche'] = lambda t: Mt.cloth(t, ardoise, (48, 50, 54), 'serge', 0.0026, wear=0.25, nap=0.35, seed=133)
    drap = lambda t: Mt.cloth(t, vin, (74, 30, 34), 'serge', 0.0026, wear=0.3, nap=0.5, seed=134)
    coords = Q.cloth_coords(hd)
    h.recipes['drap_vin'] = lambda t: Q.painted(coords, drap)(t)
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (34, 28, 26), (78, 60, 50), 4, mud=0.10, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (44, 32, 26), (96, 68, 48), 0.028, stitch=0.0, seed=9)
    h.recipes['cuir_etui'] = lambda t: Mt.leather(t, (60, 38, 28), (124, 82, 54), 0.0, seed=10)
    h.recipes['cuir_livre'] = lambda t: Mt.leather(t, (74, 34, 28), (134, 72, 52), 0.0, seed=11)
    h.recipes['papier_tranche'] = lambda t: (np.tile(np.array([204, 188, 150], F), (len(t), 1)) * (0.90 + 0.14 * L.gnoise(np.stack([t.P[:, 0] * 90, t.P[:, 1] * 60, t.P[:, 2] * 1400], 1).astype(F), 3))[:, None], np.zeros(len(t), F))
    laiton = lambda t: Mt.metal(t, (104, 76, 38), (216, 172, 98), 5)
    for m in ('metal_laiton', 'metal_bouton'):
        h.recipes[m] = laiton

    def sceau_(t):
        c, hh = Mt.metal(t, (108, 80, 40), (220, 178, 104), 6)
        k, g = U.wax_paint((128, 128, 128), 0.026)(t)
        return c * (k / 116.0), hh + g
    h.recipes['metal_sceau'] = sceau_
    h.dense['metal_sceau'] = 1.6
    h.recipes['cire_sceau'] = U.wax_paint((128, 34, 30), 0.0225)
    h.dense['cire_sceau'] = 1.6
    h.recipes['corne'] = lambda t: M.ivory(t, (58, 44, 34), (150, 122, 86), 4)
    h.recipes['parchemin'] = U.parchment()
    h.dense['parchemin'] = 1.9
    h.recipes['bois_rouleau'] = lambda t: M.timber(t, (74, 44, 30), (140, 90, 58), 6, axis=2, rings=110, crack=0.2)
    h.recipes['os_plume'] = lambda t: M.ivory(t, (150, 134, 104), (206, 192, 160), 5)
    h.swatches['plume_oie'] = Q.feather_swatch((178, 170, 154), (212, 204, 186), bars=0.0)
    h.cord_swatch('lacet', (92, 36, 34), (160, 82, 70))
    main_d, coude_d = [0.355, 1.215, -0.320], [0.80, -0.60, 0.40]
    arme = B.grip(main_d, coude_d, 4)
    h.pose.update({'mains': [[-0.190, 1.145, -0.310], main_d], 'coudes': [[-0.72, -0.50, 0.70], coude_d], 'poing': arme, 'arme': arme, 'arme_haut': [0, 1.0, 0],
                   'chest': [0.02, 0.0, 0.0], 'head': [0.0, -0.10, 0.03], 'pieds': [[-0.130, 0, -0.04], [0.145, 0, 0.06]], 'pointes': [[0, 0.22, 0], [0, -0.26, 0]]})
    h.finish(out, 'Le notaire', "Rien ne se vend sur l'île sans son sceau. Longue robe bordée de petit-gris, chaperon roulé, charte scellée, plume d'oie, livre et écritoire à la ceinture.", tete=(0.0, 1.690, -0.02), rayon=0.262)


# --- 6.2 -----------------------------------------------------------------------------

def boat(bag, mat, at, n, size=0.030):
    """Petite nef d'argent, en pendentif : coque, mât, voile gonflée."""
    p, n = np.asarray(at, float), L.unit(np.asarray(n, float))
    u = L.unit(np.array([0, 1.0, 0]) - n * n[1])
    s = np.cross(u, n)
    q = lambda x, y, z=0.0: p + (s * x + u * y + n * z) * size
    L.tube(bag, mat, [q(-0.62, 0.10), q(-0.42, -0.16), q(0, -0.26), q(0.42, -0.16), q(0.66, 0.16)], np.array([0.04, 0.13, 0.17, 0.13, 0.04]) * size, 8, n=9)
    L.tube(bag, mat, [q(0, -0.20), q(0, 0.86)], np.array([0.045, 0.035]) * size, 6)
    L.tube(bag, mat, [q(0, 0.76, 0.08), q(0.02, 0.44, 0.22), q(0, 0.10, 0.08)], np.array([0.24, 0.42, 0.40]) * size, 9, n=7, flat=0.26, up=tuple(n))
    K.closed_tube(bag, mat, [q(math.sin(a) * 0.10, 0.96 + math.cos(a) * 0.10) for a in np.linspace(0, math.tau, 9, endpoint=False)], 0.030 * size, 4, tuple(n))
    return q(0, 1.06)


def armatrice(draft, out):
    h = B.Habitant('06-bourgeois-2', {'sex': 'f', 'muscle': 0.05, 'fat': 0.20, 'limb': 0.98}, {
        **V.FEMME, 'age': 0.60, 'long': 0.98, 'nose': 0.98, 'nose_long': 2, 'hump': 1.7, 'nose_wide': 0.92, 'cheekbone': 1.15, 'jawline': 0.5, 'squint': 0.20, 'smile': 0.22, 'fold': 0.45, 'bag': 0.30, 'hood': 0.40,
        'brow': 0.6, 'brow_tail': 5.5, 'brow_y': 2.0, 'lip_up': 0.65, 'lip_low': 0.80, 'chin': 1.0, 'crook': 1.0}, 'halé', 62, draft)
    hd = h.head
    k = hd.scale / 1000
    h.visage(low=1.352, wide=0.106, red=0.45, tired=0.25, spots=0.25, freckles=0.3, brows=(104, 94, 84), brow_grey=0.6, brow_size=0.95, makeup=0.35, lips=(140, 66, 60), eyes=dict(iris=((108, 134, 136), (58, 80, 88), (140, 142, 112)), red=0.10))
    argent = ((86, 79, 70), (146, 136, 119), (196, 186, 164))
    nuque = hd.at(0, -34, -100)
    axe = L.unit(np.array([0, -0.30, 1.0]))
    masse = lambda g: [g.ell(hd.at(0, -14, -74), np.array([56, 50, 38]) * k, 0.02), g.ell(nuque, np.array([33, 31, 26]) * k, 0.008)]
    tete = Q.hair(h, 'tete', argent, line=[(-120, -78), (-60, -70), (-10, -34), (16, 14), (46, 46), (74, 66), (100, 74)], thick=8.0, length=0.075, gap=0.012, size=0.0085, style='raie', smooth=True, tris=1500, extra=masse, ears=True)
    ring = []                                                               # tresse en couronne
    for q in np.linspace(0, math.tau, 40, endpoint=False):
        d = np.array([math.sin(q), 0, -math.cos(q)])
        c = hd.at(0, 70 + 26 * math.cos(q), -8)
        p = tete.cast(c + d * 0.24, -d)
        ring.append((p if p is not None else c + d * 0.09) - d * 0.0035)
    ring = np.array(ring + ring[:1])
    Q.braid(h, 'tete', 'couronne', ring, 0.0135, 14, argent, taper=1.0, up=(0, 1, 0), tris=1000)
    u, w = O.basis(axe)[1:]                                                 # chignon : une tresse enroulée sur la nuque
    tour = []
    for t in np.linspace(0, 1, 46):
        a, r = t * 2.4 * math.tau, 38 * (1 - t) + 7 * t
        tour.append(nuque + (u * math.cos(a) * r + w * math.sin(a) * r + axe * (4 + 25 * math.sqrt(max(1 - (r / 41) ** 2, 0)))) * k)
    Q.braid(h, 'tete', 'chignon', np.array(tour), 0.0135, 15, argent, taper=0.75, up=tuple(axe), tris=900)
    bag = L.Kitbag()                                                        # épingles d'argent et perles d'oreilles
    for a in (0.4, 2.5, 4.6):
        q = nuque + (u * math.cos(a) * 40 + w * math.sin(a) * 40 + axe * 10) * k
        d = L.unit(q - nuque + axe * 0.02)
        K.rope(bag, 'metal_argent', [q - d * 0.020, q + d * 0.012], 0.0013, 3, 4)
        K.ball(bag, 'perle', q + d * 0.016, 0.0058, d, 5, 8)
    for q in (0.55, 1.05, -0.55, -1.05, 0.0):
        i = int(round((q % math.tau) / math.tau * 40)) % 40
        d = np.array([math.sin(q), 0, -math.cos(q)])
        K.ball(bag, 'perle', ring[i] + d * 0.0125 + [0, 0.003, 0], 0.0052, d, 5, 8)
        K.closed_tube(bag, 'metal_argent', [ring[i] + d * 0.0110 + [0, 0.003, 0] + (np.cross(d, [0, 1.0, 0]) * math.cos(a) + np.array([0, 1.0, 0]) * math.sin(a)) * 0.0056 for a in np.linspace(0, math.tau, 9, endpoint=False)], 0.0013, 4, tuple(d))
    for s in (-1, 1):
        lobe = hd.field.cast(hd.at(s * 130, -33, -7), hd.at(0, 0, 0) - hd.at(s * 100, 0, 0))
        lobe = hd.at(s * 78, -33, -7) if lobe is None else lobe
        K.rope(bag, 'metal_argent', [lobe + [s * 0.001, 0, 0], lobe + [s * 0.004, -0.006, 0], lobe + [s * 0.003, -0.013, 0]], 0.0010, 5, 4)
        K.ball(bag, 'perle', lobe + [s * 0.003, -0.018, 0], 0.0058, (0, 1, 0), 5, 8, 1.25)
    h.add('tete', bag, 'epingles', 70)
    h.hands('poing', 'poing', bar=0.0135, bar_left=0.0225, spots=0.35, veins=0.6)

    chemise = h.wear(1.486, 1.05, neck=E.neckline(-0.034, 0.008), fabric='lin', ease=0.10, stretch=1.02, flare=0.02, m=104, seed=141, frames=30, lift=0.004)
    robe = h.wear(1.464, 0.128, belt=(1.005, 0.024), neck=E.neckline(-0.078, -0.006, sharp=1.2), fabric='velours', ease=0.12, stretch=1.03, flare=0.145, m=136, seed=142, lift=0.011)
    h.garment(chemise, 'lin_chemise', (380, 0), name='chemise', collar=0.014, show=0, deep=1.340)
    h.garment(robe, 'velours_robe', (1500, 2300), 0.992, 'robe', hem=0.012, collar=0.010, hem_mat='velours_ourlet', collar_mat='velours_ourlet')
    h.tuck(chemise)
    h.tuck(robe, 0.020, 0.040, 'torse', 'chemise_haut')
    dessous = h.arm_cloth((0.058, 0.056, 0.054, 0.052, 0.040), 'lin', to=-0.458, ease=0.12, stretch=1.12, seed=17)
    h.sleeve(dessous, 'lin_chemise', (0, 420), name='poignet', cuff=0.020, head_rows=dessous.row(EL + 0.02))
    manche = h.arm_cloth((0.074, 0.074, 0.076, 0.082, 0.088), 'velours', to=-0.385, ease=0.12, stretch=1.10, seed=18)
    h.sleeve(manche, 'velours_manche', (800, 700), cuff=0.012, cuff_mat='velours_ourlet', lined=0.12)
    h.hose((60, 66, 72), shoe=0.085)
    C.shoe(h, 'cuir_soulier', 'soulier', 0.085, (850, 0), width=0.90, long=0.94, point=0.016)

    env = h.envelope([chemise, robe])
    ouvert = lambda y: 0.40 + 0.42 * np.clip((1.02 - y) / 0.75, 0, 1) + 0.10 * np.clip((y - 1.36) / 0.12, 0, 1)
    surcot = D.vest(h, env, top=1.500, low=0.245, gap=ouvert, fabric='drap', m=128, step=0.0115, seed=143, lift=0.013, flare=0.185, belt=None)
    angle = lambda v: np.arctan2(np.abs(v[:, 0]), -v[:, 2])
    for piece in ('torse', 'bas'):                                          # sous le surcot, la robe ne se voit pas
        D.bare(h, piece, 'robe', lambda v: np.maximum.reduce([ouvert(v[:, 1]) + 0.20 - angle(v), (0.285 - v[:, 1]) * 6, (v[:, 1] - 1.40) * 6]), surcot)
    D.sheet(h, surcot, 'drap_surcot', 'torse', 2300, 'surcot', hem=0, thick=0.006, edges='', lining='soie_doublure')
    D.bare(h, 'torse', 'surcot_envers', lambda v: np.maximum(ouvert(v[:, 1]) + 0.42 - angle(v), (0.62 - v[:, 1]) * 4))
    line, nrm, dehors = D.edges(surcot, 'gauche,high,droite', out=True)
    D.fur(h, 'torse', 'bord_surcot', line, 0.0165, HERMINE, way=dehors + [0, -0.7, 0], front=nrm, back=1, teeth=0.0135, length=1.7, out=0.26, seed=4)
    env2 = h.envelope([chemise, robe, surcot])
    for j, (ring_, a) in enumerate(h.armholes(surcot, 'surcot')):
        D.fur(h, 'torse', 'emmanchure_%d' % j, ring_, 0.0125, HERMINE, closed=True, way=a - [0, 0.35, 0], rows=(-0.2, 0.8, 1.7), back=0, teeth=0.0115, length=1.7, out=0.26, seed=6 + j)

    h.belt(env, 1.005, 0.026, 'cuir_ceinture', buckle={'mat': 'metal_argent', 'x': 0.0})
    h.beneath(surcot, 'torse', 'ceinture', gap=0.004)
    bag = L.Kitbag()                                                        # astrolabe au bout de sa chaîne
    a0 = -0.26
    n = L.unit(np.array([math.sin(a0), 0, -math.cos(a0)]))
    c = env.around(0.800, a0) + n * 0.012
    anneau = U.astrolabe(bag, c, n + [0, 0.10, 0], 0.043)
    haut = env.around(0.990, a0) + n * 0.011
    milieu = env.around(0.915, a0) + n * 0.010
    chain(bag, 'metal_laiton', [haut, milieu, anneau], 0.0044, 0.0014)
    h.add('bas', bag, 'astrolabe', 60)
    bag = L.Kitbag()                                                        # collier : une nef d'argent
    p = env.front(0.0, 1.290)
    nn = env.normal([p], 0.02)[0].astype(float)
    tete_nef = boat(bag, 'metal_argent', p + nn * 0.008, nn, 0.031)
    for s in (-1, 1):
        q = np.array([env.top(s * 0.098, 0.004), env.front(s * 0.094, 1.440), env.front(s * 0.052, 1.372)])
        ln = env.settle(L.spline(np.vstack([q, tete_nef + [s * 0.003, 0.002, 0]]), 40), 0.0034)
        ln[-1] = tete_nef
        chain(bag, 'metal_argent', ln[angle(ln) < ouvert(ln[:, 1]) - 0.02], 0.0042, 0.0013)      # elle passe sous le surcot
    h.add('torse', bag, 'nef', 60)

    bag = L.Kitbag()
    U.narwhal(bag, top=-0.34, low=1.040)
    h.add('objet', bag, 'canne', 60)
    bag = L.Kitbag()
    U.chart(bag, long=0.44, low=-0.215)
    h.add('objet_g', bag, 'carte', 60, sheets=('parchemin_carte',))

    # peinture
    petrole, nuit, fil = (42, 60, 64), (44, 50, 62), (164, 158, 142)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, (184, 172, 144), (164, 152, 126), 'toile', 0.0020, wear=0.1, dirt=0.05, seed=141)
    ton = Mt.damask((62, 86, 90), 0.120)

    def robe_(t):
        c, hh = Mt.cloth(t, petrole, (34, 50, 54), 'serge', 0.0022, wear=0.15, dirt=0.15, dirt_at=Mt.low(0.12, 0.22), nap=0.8, seed=142, pattern=ton)
        for up, wide, motif in ((0.045, 0.050, 'vagues'), (0.096, 0.030, 'grecque')):
            c, hh = Mt.embroidery(t, c, hh, robe.hem_at(t, up), wide, motif, fil, None, wide=robe.wide, cell=0.052 if motif == 'vagues' else 0.030, edge=fil)
        return c, hh
    h.recipes['velours_robe'] = robe_

    def manche_(t):
        c, hh = Mt.cloth(t, petrole, (34, 50, 54), 'serge', 0.0022, wear=0.15, nap=0.8, seed=143, pattern=ton)
        return Mt.embroidery(t, c, hh, manche.hem_at(t, 0.030), 0.034, 'vagues', fil, None, wide=manche.wide, cell=0.036, edge=fil)
    h.recipes['velours_manche'] = manche_
    h.recipes['velours_ourlet'] = lambda t: Mt.cloth(t, (120, 114, 100), (96, 92, 82), 'serge', 0.0018, seed=144)

    def surcot_(t):
        c, hh = Mt.cloth(t, nuit, (36, 42, 54), 'serge', 0.0026, wear=0.25, dirt=0.15, dirt_at=Mt.low(0.24, 0.30), nap=0.5, seed=145)
        c, hh = Mt.embroidery(t, c, hh, surcot.hem_at(t, 0.050), 0.052, 'vagues', fil, None, cell=0.056, edge=fil)
        return Mt.embroidery(t, c, hh, surcot.hem_at(t, 0.100), 0.024, 'etoiles', fil, None, cell=0.036)
    h.recipes['drap_surcot'] = surcot_
    h.recipes['soie_doublure'] = lambda t: Mt.cloth(t, (92, 98, 98), (76, 82, 84), 'toile', 0.0016, seed=146)
    h.dense['soie_doublure'] = 0.35
    h.recipes['cuir_soulier'] = lambda t: Mt.boot(t, (34, 30, 30), (76, 66, 60), 4, mud=0.08, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (40, 30, 28), (88, 66, 54), 0.026, stitch=0.010, seed=9)
    h.recipes['metal_argent'] = lambda t: Mt.metal(t, (92, 88, 80), (200, 192, 174), 8, tarnish=(58, 54, 50), amount=0.4)
    h.recipes['metal_laiton'] = lambda t: Mt.metal(t, (104, 76, 38), (216, 172, 98), 5)
    h.recipes['metal_astrolabe'] = U.astrolabe_paint(0.043)
    h.dense['metal_astrolabe'] = 2.2
    h.recipes['perle'] = lambda t: (L.mix((176, 164, 142), (234, 224, 202), np.clip(0.5 + 0.5 * t.U, 0, 1)), np.zeros(len(t), F))
    h.recipes['ivoire_canne'] = lambda t: M.ivory(t, (150, 130, 98), (212, 196, 160), 5)
    h.dense['ivoire_canne'] = 1.4
    h.recipes['bois_canne'] = lambda t: M.timber(t, (52, 34, 26), (104, 70, 48), 7, axis=2, rings=120, crack=0.2)
    h.recipes['parchemin_carte'] = U.chart_paint()
    h.dense['parchemin_carte'] = 1.3
    h.cord_swatch('lacet', (92, 36, 34), (160, 82, 70))
    h.pose.update({'mains': [[-0.215, 1.100, -0.300], [0.430, 1.030, -0.260]], 'coudes': [[-0.72, -0.45, 0.80], [0.60, -0.25, 1.0]], 'arme': [0.03, 0.995, -0.05],
                   'chest': [0.02, 0.0, 0.0], 'head': [0.03, 0.10, -0.03], 'pieds': [[-0.125, 0, 0.05], [0.130, 0, -0.05]], 'pointes': [[0, 0.26, 0], [0, -0.22, 0]]})
    h.finish(out, 'L\'armatrice', "La moitié des navires du port sont à elle. Velours brodé de vagues, surcot bordé de fourrure, astrolabe, carte marine et canne d'ivoire.", tete=(0.0, 1.665, -0.02), rayon=0.228)


# --- 6.3 -----------------------------------------------------------------------------

def elegant(draft, out):
    h = B.Habitant('06-bourgeois-3', {'muscle': 0.0, 'fat': -0.15, 'shoulders': 2}, {
        'age': 0.20, 'fat': -0.05, 'full': 0.5, 'nose': 0.96, 'nose_long': 2, 'hump': 0.8, 'nose_wide': 0.88, 'tip_up': 2.0, 'smile': 0.55, 'lip_up': 0.95, 'lip_low': 0.95, 'mouth': 23, 'brow': 0.35, 'brow_y': 3.0, 'brow_tail': 6.5,
        'cheekbone': 1.2, 'chin': 2.0, 'chin_wide': 10, 'eye': 1.08, 'hood': 0.30, 'squint': 0.10, 'fold': 0.25, 'neck': 0.94, 'crook': 0.9, 'long': 1.0}, 'clair', 63, draft)
    hd = h.head
    h.visage(red=0.5, tired=0.1, makeup=0.35, lips=(158, 84, 78), brows=(66, 44, 34), brow_size=0.90, look=(-0.35, 0.02), eyes=dict(iris=((104, 116, 84), (58, 66, 48), (150, 128, 76)), red=0.06))
    chatain = ((54, 35, 25), (98, 66, 44), (146, 104, 70))
    toque = Q.beret(h, 'velours_toque', y=(54, 30), wide=104, puff=25, side=1, lean=24, tris=1450)
    k_ = hd.scale / 1000
    masse = lambda g: [g.path(hd.pts([(s * 64, 14, -12), (s * 77, -40, -10), (s * 78, -86, -4)]), np.array([22, 28, 22]) * k_, 0.016, 16) for s in (-1, 1)] + [
        g.path(hd.pts([(0, 0, -78), (0, -62, -80), (0, -96, -72)]), np.array([34, 42, 30]) * k_, 0.03, 16, flat=((0, 0, 1), 0.72)), g.path(hd.pts([(-52, -20, -58), (-58, -84, -50)]), np.array([28, 26]) * k_, 0.02, 12, both=True)]
    Q.hair(h, 'tete', chatain, line=[(-120, -108), (-60, -106), (-10, -84), (14, -62), (30, 10), (58, 60)], thick=7, length=0.088, gap=0.0135, size=0.0105, hat=toque, tuck=6, curl=0.005, sway=0.20, ears=False, extra=masse, tris=900, far=0.010)
    Q.handlebar(h, 'moustache', chatain, reach=31.0, rise=13.0, size=2.0, count=6, lift=2.6, dip=3.4, start=(0.8, 1.6))
    bag = L.Kitbag()                                                        # deux grandes plumes, et leur agrafe
    a0 = -0.60
    p0 = hd.at(math.sin(a0) * 88, 58, math.cos(a0) * 102 - 8)
    d0 = L.unit(p0 - hd.at(0, 58, -8))
    Q.feather(bag, 'plume_autruche', p0 + d0 * 0.004, (-0.30, 0.82, 0.50), (-0.55, 0.15, -0.80), length=0.330, width=0.086, bend=1.15, curl=0.5, rows=13, seed=3)
    Q.feather(bag, 'plume_ardoise', p0 + d0 * 0.003, (-0.62, 0.62, 0.48), (-0.50, 0.10, -0.85), length=0.250, width=0.066, bend=0.95, curl=0.4, rows=11, seed=4)
    K.disc(bag, 'metal_agrafe', p0 + d0 * 0.012, d0, (0, 1, 0), 0.0165, 0.45, 14, 0.003)
    K.ball(bag, 'verre_agrafe', p0 + d0 * 0.0185, 0.0062, d0, 5, 8, 0.8)
    h.add('tete', bag, 'plumes', 70)
    h.hands('poing', 'libre', bar=0.0076, red=0.2)

    chemise = h.wear(1.504, 1.05, neck=E.neckline(-0.010, 0.012), fabric='lin', ease=0.08, stretch=1.02, flare=0.02, m=104, seed=151, frames=30, lift=0.004)
    pourpoint = h.wear(1.490, 0.735, belt=(0.990, 0.022), neck=E.neckline(-0.016, 0.010), fabric='velours', ease=0.075, stretch=1.02, flare=0.085, m=132, seed=152, lift=0.009)
    h.garment(chemise, 'lin_chemise', (420, 0), name='chemise', collar=0.024, show=0)
    h.garment(pourpoint, 'velours_pourpoint', (1900, 1200), 0.970, 'pourpoint', hem=0.011, collar=0.012, hem_mat='soie_galon', collar_mat='soie_galon')
    h.tuck(chemise)
    h.tuck(pourpoint, 0.016, 0.040, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.068, 0.064, 0.060, 0.056, 0.040), 'velours', to=-0.452, ease=0.10, stretch=1.12, seed=19)
    h.sleeve(manche, 'velours_manche', (500, 750), cuff=0.018, cuff_mat='soie_galon', head_rows=manche.row(-0.150))
    bouffant = h.arm_cloth((0.086, 0.106, 0.112, 0.100, 0.066), 'lin', to=-0.215, ease=0.12, stretch=1.14, seed=20)
    h.sleeve(bouffant, 'soie_creves', (1050, 0), name='bouffant', cuff=0.014, cuff_mat='soie_galon', inside=0.02)
    dentelle = h.arm_cloth((0.050, 0.049, 0.048, 0.050, 0.058), 'lin', to=-0.486, ease=0.22, stretch=1.05, seed=21)
    h.sleeve(dentelle, 'lin_dentelle', (0, 320), name='dentelle', cuff=0.0, head_rows=dentelle.row(-0.42), lined=0.05)
    chausse = h.leg_cloth((0.084, 0.080, 0.066, 0.061, 0.042), 'laine', to=-0.742, ease=0.04, stretch=1.03)
    for side, mat in (('g', 'laine_chausse_g'), ('d', 'laine_chausse_d')):
        h.trousers(chausse, mat, (430, 480), name='chausse_' + side, cuff=0.0, ankle=True)
        C.shoe(h, 'cuir_poulaine', 'soulier', 0.086, (900, 0), width=0.90, point=0.052)
        bag = L.Kitbag()                                                    # jarretière nouée sous le genou
        r = np.linalg.norm(chausse.P[chausse.row(KN - 0.050)][:, [0, 2]] - chausse.P[chausse.row(KN - 0.050)][:, [0, 2]].mean(0), axis=1).max()
        c = np.append(chausse.P[chausse.row(KN - 0.050)][:, 0].mean(), chausse.P[chausse.row(KN - 0.050)][:, 2].mean())
        K.closed_tube(bag, 'soie_galon', [(c[0] + math.sin(a) * (r + 0.001), -0.050 + 0.004 * math.cos(a), c[1] - math.cos(a) * (r + 0.001)) for a in np.linspace(0, math.tau, 22, endpoint=False)], 0.0062, 6, (0, 1, 0), ref=K.CORD)
        Q.bow(bag, 'soie_galon', (c[0] + (r + 0.004) * 0.80, -0.050, c[1] - (r + 0.004) * 0.60), (0.80, 0, -0.60), (0.60, 0, 0.80), 0.55, 1.0, tails=(((0.10, -1.0, 0.05), 0.060, 0.013), ((0.02, -1.0, -0.06), 0.050, 0.013)), knot=0.013)
        h.add('tibia_d', bag, 'jarretiere_' + side, 60)
        if side == 'g':
            h.to_left('cuisse_d', 'tibia_d', 'pied_d')

    env = h.envelope([chemise, pourpoint])
    buttons(h, env, 'metal_agrafe', np.linspace(1.445, 1.030, 14), r=0.0064)
    cape = D.cape(h, env, top=1.506, low=0.800, half=1.35, flare=0.060, seed=154, fabric='velours')
    D.sheet(h, cape, 'velours_cape', 'torse', 1250, 'cape', hem=0.012, thick=0.005, edges='high,sides', hem_mat='soie_galon', lining='soie_doublure')
    h.beneath(cape, 'bas', 'pourpoint', gap=0.006, far=0.05)
    D.bare(h, 'bas', 'pourpoint', lambda v: np.maximum(2.05 - np.arctan2(np.abs(v[:, 0]), -v[:, 2]), (0.822 - v[:, 1]) * 6))
    env2 = h.envelope([chemise, pourpoint, cape])
    bag = L.Kitbag()                                                        # cordon de la cape, d'une épaule à l'autre
    bouts = []
    for s in (-1, 1):
        p = env2.front(s * 0.128, 1.420)
        n = env2.normal([p], 0.02)[0].astype(float)
        K.disc(bag, 'metal_agrafe', p + n * 0.004, n, (0, 1, 0), 0.0175, 0.40, 14, 0.003)
        bouts.append(p + n * 0.008)
    corde = [bouts[0]] + [env.front(x, y) + [0, 0, -0.010] for x, y in ((-0.075, 1.350), (0.0, 1.318), (0.075, 1.350))] + [bouts[1]]
    K.rope(bag, 'cordon_soie', corde, 0.0042, 22, 6)
    h.add('torse', bag, 'cordon', 60)
    h.belt(env, 0.990, 0.022, 'cuir_ceinture', buckle={'mat': 'metal_agrafe', 'x': 0.0})
    h.pouch(env, 0.950, 0.78, 'velours_bourse', 420, seed=5, scale=0.90)
    bag = L.Kitbag()                                                        # dague de parade, à gauche
    n, s = out_at(-1.30)
    q = env.around(0.985, -1.30) + n * 0.016
    way = L.unit(np.array([0, -1.0, 0]) + s * 0.55 + n * 0.10)
    O.lathe(bag, 'cuir_fourreau', q, way, [(0.0004, -0.002), (0.0150, 0.0), (0.0142, 0.060), (0.0112, 0.160), (0.0070, 0.200), (0.0004, 0.206)], 9, tuple(n), wobble=lambda t, k: np.hypot(np.cos(t), 0.55 * np.sin(t)))
    O.lathe(bag, 'metal_agrafe', q, -way, [(0.0070, -0.004), (0.0235, 0.002), (0.0235, 0.009), (0.0075, 0.013), (0.0082, 0.040), (0.0110, 0.060), (0.0075, 0.078), (0.0155, 0.090), (0.0150, 0.102), (0.0004, 0.110)], 10, tuple(n))
    O.lathe(bag, 'metal_agrafe', q + way * 0.176, way, [(0.0100, 0.0), (0.0094, 0.012), (0.0070, 0.026), (0.0085, 0.034), (0.0004, 0.040)], 9, tuple(n))
    h.add('bas', bag, 'dague', 60)

    bag = L.Kitbag()                                                        # le miroir où il s'admire
    U.mirror(bag, back='email_miroir')
    h.add('objet', bag, 'miroir', 60)
    # peinture
    sauge, prune, creme, or_ = (92, 104, 84), (66, 44, 54), (196, 184, 156), (176, 146, 92)
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, creme, (172, 160, 132), 'toile', 0.0018, wear=0.1, seed=151)

    dentelle_ = lambda t: Mt.lace(t, *Mt.cloth(t, creme, (172, 160, 132), 'toile', 0.0018, wear=0.1, seed=152), dentelle.hem_at(t, 0.0) - t.S, dentelle.wide)
    h.recipes['lin_dentelle'] = dentelle_
    ton = Mt.damask((132, 142, 112), 0.100)

    def pourpoint_(t):
        c, hh = Mt.cloth(t, sauge, (76, 88, 70), 'serge', 0.0022, wear=0.1, nap=0.7, seed=153, pattern=ton)
        for x in (-0.020, 0.020):                                           # galon du boutonnage
            m = (t.P[:, 2] < 0) * L.step(0.0050, 0.0034, np.abs(t.P[:, 0] - x))
            c, hh = L.mix(c, or_, m * 0.9), hh + 0.0006 * m
        return Mt.embroidery(t, c, hh, pourpoint.hem_at(t, 0.040), 0.030, 'feuilles', or_, None, wide=pourpoint.wide, cell=0.036, edge=or_)
    h.recipes['velours_pourpoint'] = pourpoint_

    def manche_(t):
        c, hh = Mt.cloth(t, sauge, (76, 88, 70), 'serge', 0.0022, wear=0.1, nap=0.7, seed=154, pattern=ton)
        return Mt.seam(t, c, hh, manche.spot(-0.30, 0.0)[1], wide=manche.wide, stitch=0.0)
    h.recipes['velours_manche'] = manche_

    def creves(t):
        c = Mt.cloth(t, sauge, (76, 88, 70), 'serge', 0.0022, wear=0.1, nap=0.7, seed=155, pattern=ton)
        s0, s1 = float(t.S.min()), float(t.S.max())
        return Mt.slashed(t, c, creme, bouffant.wide, 9, 0.62, or_, s0 + 0.050, s1 - 0.018)
    h.recipes['soie_creves'] = creves
    h.dense['soie_creves'] = 1.2
    h.recipes['laine_chausse_d'] = lambda t: Mt.cloth(t, creme, (176, 162, 134), 'serge', 0.0020, wear=0.1, dirt=0.15, dirt_at=Mt.low(-0.70, -0.55), seed=156, pattern=Mt.stripes(prune, 0.040, 0.42))
    h.recipes['laine_chausse_g'] = lambda t: Mt.cloth(t, prune, (54, 36, 46), 'serge', 0.0020, wear=0.1, dirt=0.15, dirt_at=Mt.low(-0.70, -0.55), seed=157)
    h.recipes['soie_galon'] = lambda t: Mt.cloth(t, or_, (146, 118, 72), 'serge', 0.0016, seed=158)

    def cape_(t):
        c, hh = Mt.embroidery(t, *Mt.cloth(t, prune, (52, 34, 44), 'serge', 0.0024, wear=0.15, nap=0.9, seed=159), cape.hem_at(t, 0.044), 0.034, 'noeuds', or_, None, cell=0.046, edge=or_)
        m = L.step(0.0125, 0.0110, cape.hem_at(t, 0.0) - t.S)               # le galon du bas
        return L.mix(c, np.asarray(or_, F) * (0.88 + 0.12 * np.sin(t.V * 2600))[:, None].astype(F), m), hh + 0.0008 * m
    h.recipes['velours_cape'] = cape_
    h.lift['velours_cape'] = 0.80                                            # les manches bouffantes la touchent au repos, puis s'en écartent
    h.recipes['soie_doublure'] = lambda t: Mt.cloth(t, (150, 142, 122), (126, 120, 102), 'toile', 0.0016, seed=160)
    h.dense['soie_doublure'] = 0.4
    velours = lambda t: Mt.cloth(t, prune, (52, 34, 44), 'serge', 0.0022, wear=0.1, nap=0.9, seed=161)
    coords = Q.cloth_coords(hd)
    h.recipes['velours_toque'] = lambda t: Q.painted(coords, velours)(t)
    h.recipes['velours_bourse'] = velours
    h.recipes['cuir_poulaine'] = lambda t: Mt.boot(t, (74, 46, 36), (138, 94, 70), 4, mud=0.05, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (46, 32, 28), (98, 70, 54), 0.022, stitch=0.0, seed=9)
    h.recipes['cuir_fourreau'] = lambda t: Mt.leather(t, (58, 32, 34), (116, 70, 66), 0.0, seed=10)
    h.recipes['metal_agrafe'] = lambda t: Mt.metal(t, (112, 82, 40), (226, 184, 108), 5)
    h.recipes['metal_argent'] = lambda t: Mt.metal(t, (92, 88, 80), (200, 192, 174), 8, tarnish=(58, 54, 50), amount=0.4)
    h.recipes['verre_miroir'] = U.mirror_paint()
    h.recipes['email_miroir'] = U.enamel((38, 62, 70), (196, 184, 156), (206, 166, 92))
    h.dense['email_miroir'] = 2.0
    h.recipes['verre_agrafe'] = lambda t: (L.mix((44, 66, 60), (120, 158, 140), np.clip(0.3 + 0.7 * t.U, 0, 1)), np.zeros(len(t), F))
    h.swatches['plume_autruche'] = Q.feather_swatch((196, 184, 158), (222, 212, 188), bars=0.0)
    h.swatches['plume_ardoise'] = Q.feather_swatch((62, 72, 78), (104, 114, 116), bars=0.0)
    h.cord_swatch('cordon_soie', (120, 92, 48), (206, 172, 108))
    main_d, coude_d = [0.285, 1.330, -0.375], [0.85, -0.70, 0.30]
    arme = [0.10, 0.985, -0.14]
    h.pose.update({'mains': [[-0.300, 0.965, -0.150], main_d], 'coudes': [[-1.0, -0.05, 0.60], coude_d], 'poing': B.grip(main_d, coude_d, 78), 'arme': arme, 'arme_haut': [-0.62, 0.05, 0.78],
                   'chest': [0.03, 0.06, 0.0], 'head': [0.04, -0.34, 0.05], 'pieds': [[-0.130, 0, 0.05], [0.120, 0, -0.10]], 'pointes': [[0, 0.42, 0], [0, -0.20, 0]]})
    h.finish(out, 'Le jeune élégant', "Il ne sort jamais sans son miroir. Pourpoint damassé à manches crevées, chausses dépareillées, toque à plumes, demi-cape et souliers à la poulaine.", tete=(0.02, 1.700, -0.02), rayon=0.262)


if __name__ == '__main__':
    B.main(6, 'bourgeois', {1: notaire, 2: armatrice, 3: elegant})
