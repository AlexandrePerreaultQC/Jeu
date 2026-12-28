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
from pnj_05 import out_at

VAIR = ((62, 54, 48), (120, 106, 92), (184, 168, 144))                       # petit-gris
HERMINE = ((120, 108, 92), (178, 164, 142), (216, 204, 180))


def buttons(h, env, mat, ys, x=0.0, r=0.0072, piece='torse', name='boutons', high=0.75):
    """Rang de boutons bombés sur le devant. ys : hauteurs."""
    bag = L.Kitbag()
    for y in ys:
        p = env.front(x, y)
        if p is not None:
            n = env.normal([p], 0.02)[0].astype(float)
            K.dome(bag, mat, p + n * 0.0012, n, r, high, 9, 3)
    h.add(piece, bag, name, 60)


def chain(bag, mat, line, r=0.0042, wire=0.0013):
    """Chaîne de maillons alternés le long d'une ligne."""
    P = K.resample(np.asarray(line, float), max(int(L.arc_length(np.asarray(line, float))[-1] / (r * 1.75)), 3))
    T_ = L.unit(np.gradient(P, axis=0))
    for i, (p, t) in enumerate(zip(P, T_)):
        a = L.unit(np.cross(t, [0.2, 0.3, 1.0]))
        b = np.cross(t, a)
        w = a if i % 2 else b
        K.closed_tube(bag, mat, [p + t * math.cos(q) * r * 1.25 + w * math.sin(q) * r * 0.78 for q in np.linspace(0, math.tau, 8, endpoint=False)], wire, 4, tuple(np.cross(t, w)))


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
    h.sleeve(manche, 'drap_manche', (850, 900), cuff=0.0)
    C.shoe(h, 'cuir_soulier', 'soulier', 0.090, (850, 0), width=0.94, point=0.022)
    env = h.envelope([robe])

    D.pelt(h, 'torse', 'col', robe.P[0] + robe.N[0] * 0.006 - [0, 0.008, 0], 0.0165, VAIR, closed=True, way=(0, -0.9, 0), tris=720, seed=1, gap=0.0185)
    D.pelt(h, 'bas', 'ourlet', robe.P[-1] + [0, 0.012, 0], 0.0175, VAIR, closed=True, way=(0, -1.0, 0), out=0.45, tris=900, seed=2, gap=0.026)
    D.pelt(h, 'avant_bras_d', 'poignets', manche.P[-1] + [0, 0.006, 0], 0.0150, VAIR, closed=True, way=(0, -0.9, 0), out=0.6, tris=420, seed=3, gap=0.021, shift=(0, -EL, 0))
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


if __name__ == '__main__':
    B.main(6, 'bourgeois', {1: notaire})
