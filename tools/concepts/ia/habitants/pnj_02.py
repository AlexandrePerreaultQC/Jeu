"""PNJ 2, le musicien : trois nouveaux choix.
2.1 Le vielleur aveugle, 2.2 La harpiste des brumes, 2.3 Le bouffon au luth."""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import drapes as D
import instruments as I
import objets as O
import visage as V


def under_hat(y):
    """Bord d'un chapeau, pour les cheveux : rien ne dépasse au-dessus de y (mm)."""
    return SimpleNamespace(rim=lambda a: np.full_like(np.asarray(a, float), y))


def mitts(color, cuff=(60, 50, 44), edge=0.004, seed=1):
    """Mitaines tricotées, peintes sur la main jusqu'à la base des doigts."""
    def stain(t, c, h):
        on = L.step(edge + 0.0015, edge - 0.0015, t.P[:, 0] + 0.002 * np.sin(t.P[:, 2] * 260))
        q = T.Texels(**t.__dict__)
        q.S, q.V = t.P[:, 0], np.arctan2(t.P[:, 1], t.P[:, 2]).astype(F) * 0.030
        wc, wh = Mt.cloth(q, color, None, 'maillon', 0.0040, wear=0.6, dirt=0.3, seed=seed)
        rib = np.exp(-(((t.P[:, 0] - edge + 0.006) / 0.005) ** 2))
        wc = L.mix(wc, cuff, rib * 0.5)
        return L.mix(c, wc, on), h * (1 - on) + (wh + 0.0008) * on
    return stain


# --- 2.1 -----------------------------------------------------------------------------

def vielleur(draft, out):
    h = B.Habitant('02-musicien-1', {'muscle': 0.1, 'fat': -0.15, 'hunch': 14}, {
        'age': 0.80, 'fat': -0.35, 'nose': 1.10, 'nose_long': 4, 'nose_wide': 1.05, 'hump': 1.5, 'bag': 0.7, 'hood': 0.9, 'open_': 0.66, 'fold': 0.7, 'lip_up': 0.5, 'lip_low': 0.7, 'brow': 1.1, 'brow_y': 1.5, 'ear': 1.15,
        'cheekbone': 1.15, 'smile': 0.35, 'mouth': 24}, 'clair', 21, draft)
    h.visage(hide=lambda v: h.head.local(v)[1] > 56, red=0.9, spots=0.7, tired=0.7, dirt=0.12, brow_grey=1.0, brow_size=1.5, look=(0.10, 0.16), eyes=dict(iris=((162, 156, 140), (120, 116, 104), (160, 154, 138)), blind=0.92, red=0.35))
    hd = h.head
    blanc = ((108, 96, 80), (160, 146, 124), (198, 184, 158))
    feutre = 'laine_feutre'
    crown = [(6, 84), (32, 86), (58, 80), (77, 62), (86, 36), (90, 10), (91, 0)]
    brim = [(100, -3), (120, -6), (142, -8), (160, -11)]
    G = Q.brimmed(h, feutre, crown, brim, y=38, tilt=0.03, roll=0.05, wave=lambda a, p: p * (9 * np.sin(2 * a + 0.7) + 6 * np.sin(3 * a + 2.0) - 12 * np.exp(-(((a + math.pi) % math.tau - math.pi) / 0.7) ** 2)),
                  dent=lambda a, z: -11 * np.exp(-((np.asarray(z) - 86) / 12.0) ** 2) * np.cos(a - 0.4), turned=lambda a: 1.30 * np.exp(-(np.abs(((a + 0.10 + math.pi) % math.tau) - math.pi) / 0.80) ** 4),
                  under='laine_feutre_dessous', band=('cuir_ruban', 15), sides=36, fray=4.0, seed=4, thick=3.4)
    bag = L.Kitbag()                                                        # plume et brins de bruyère au ruban
    p0 = hd.at(86, 46, -14)
    Q.feather(bag, 'plume_faisan', p0, (0.18, 0.62, 0.72), (1.0, 0.1, 0.2), 0.235, 0.034, bend=0.9, rows=10, seed=2)
    Q.feather(bag, 'plume_faisan', p0 + [0.002, -0.004, 0.006], (0.26, 0.35, 0.85), (1.0, 0.3, 0.2), 0.150, 0.026, bend=0.7, rows=8, seed=3, variant=1)
    h.add('tete', bag, 'plumes', 70)
    bag = L.Kitbag()                                                        # insignes des villages, épinglés au bord relevé
    n = len(G[-1])
    at = lambda a, up: (G[-1][int(round((a % math.tau) / math.tau * n)) % n] * up + G[-3][int(round((a % math.tau) / math.tau * n)) % n] * (1 - up))
    for a, up, r, mat in ((-0.10, 0.45, 0.0165, 'metal_insigne'), (-0.52, 0.55, 0.0120, 'metal_etain'), (0.30, 0.55, 0.0115, 'metal_etain')):
        p = at(a, up)
        d = L.unit(p - hd.at(0, 40, -6)) * [1, 0, 1]
        K.disc(bag, mat, p + d * 0.0035, L.unit(d + [0, 0.10, 0]), (0, 1, 0), r, 0.30, 14, 0.003)
    for a in (2.45, 2.80, -2.55):                                           # grelots au bord, derrière
        i = int((a % math.tau) / math.tau * n)
        Q.bell(bag, 'metal_grelot', G[-1][i] - [0, 0.002, 0], 0.0090)
    h.add('tete', bag, 'grelots', 60)
    rim = under_hat(40)
    long_ = lambda g: [g.path(hd.pts([(s * 60, 10, -22), (s * 66, -50, -22), (s * 62, -108, -10), (s * 54, -150, 4)]), np.array([22, 25, 22, 10]) * hd.scale / 1000, 0.018, 18) for s in (-1, 1)] + [g.path(hd.pts([(0, 0, -78), (0, -70, -70), (0, -140, -62)]), np.array([30, 34, 18]) * hd.scale / 1000, 0.03, 16, flat=((0, 0, 1), 0.7))]
    Q.hair(h, 'tete', blanc, line=[(-120, -120), (-60, -118), (-10, -64), (12, -8), (34, 34), (60, 60)], thick=6, length=0.100, gap=0.0145, size=0.0100, hat=rim, curl=0.004, sway=0.25, ears=False, extra=long_, tris=700,
           keep=lambda v: v[:, 1] > hd.at(0, 60, 0)[1], want=lambda v: (hd.local(v)[1] < 34) & (hd.local(v)[2] < 40))
    Q.beard(h, 'barbe', blanc, thick=7, long=112, wide=1.05, top=2, length=0.062, curl=0.0045, seed=6, mustache=1.35)
    h.hands('poing', 'libre', bar=0.0125, spots=0.8, red=0.7, stain=mitts((104, 62, 50), seed=3))

    # long manteau de toutes les pièces, pèlerine
    robe = h.wear(1.490, 0.290, belt=(0.985, 0.022), neck=E.neckline(-0.050, 0.010, point=0.03), fabric='laine', ease=0.16, stretch=1.05, flare=0.165, m=132, seed=12)
    robe = robe.frayed(0.030, seed=6, zig=0.3)
    manche = h.arm_cloth((0.078, 0.076, 0.074, 0.080, 0.084), 'laine', to=-0.415, ease=0.16, stretch=1.12, seed=5)
    h.garment(robe, 'laine_manteau', (1250, 2500), 0.965, 'manteau', hem=0.012, collar=0.014)
    h.tuck(robe)
    h.sleeve(manche, 'laine_manche', (850, 700), cuff=0.030, cuff_mat='laine_revers')
    h.forearms(360)
    braie = h.leg_cloth((0.086, 0.084, 0.078, 0.072, 0.062), 'laine', to=-0.640, ease=0.10, stretch=1.08)
    h.trousers(braie, 'laine_braie', (300, 450), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.235, (900, 620), loose=0.007, cuff=0.034)
    C.laces(h, f, 'lacet', count=3)
    env = h.envelope([robe])
    pelerine = D.mantle(h, env, top=1.516, low=1.205, side=0.44, front=0.86, back=1.0, seed=9)
    pelerine = pelerine.frayed(0.05, seed=8, zig=0.4)
    D.sheet(h, pelerine, 'laine_pelerine', 'torse', 1400, 'pelerine', hem=0.012, thick=0.004, edges='low,high', deep=0.07)
    env = h.envelope([robe, pelerine])
    h.belt(env, 0.985, 0.036, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.10})

    # la vielle et sa courroie
    pl = I.Place((-0.012, 1.075, -0.262), (-0.965, 0.235, -0.02), (0.05, 0.46, -0.88))
    I.vielle(h, pl)
    bag = L.Kitbag()
    way = [pl(-0.198, -0.01, 0.0), env.around(1.05, 1.05), env.around(1.13, 2.0), env.back(0.06, 1.28), env.back(-0.06, 1.40), env.top(-0.120, 0.035), env.top(-0.140, -0.050), env.front(-0.165, 1.330), env.front(-0.190, 1.235), pl(0.205, 0.015, 0.0)]
    n = 0.004
    K.strap(bag, 'cuir_courroie', env, np.array([q for q in way if q is not None]), 0.030, 0.0045, n, 60, smooth=4)
    h.add('torse', bag, 'courroie')

    # sébile, bourse et flûte à la ceinture ; canne blanche au dos
    bag = L.Kitbag()
    a0 = 1.05
    q = env.around(0.930, a0) + np.array([math.sin(a0), 0, -math.cos(a0)]) * 0.034
    O.bowl(bag, 'bois_sebile', q + [0, -0.030, 0], (math.sin(a0) * 0.96, 0.25, -math.cos(a0) * 0.96), 0.052, 0.040, 0.005, 16)
    K.rope(bag, 'corde', [q + [0, 0.045, 0], q + [0, 0.012, 0]], 0.0026, 4, 5)
    a1 = -0.95
    q = env.around(0.960, a1) + np.array([math.sin(a1), 0, -math.cos(a1)]) * 0.016
    O.lathe(bag, 'bois_flute', q + [0.005, 0.075, 0], (-0.08, -1, 0.04), [(0.004, 0.0), (0.0095, 0.002), (0.0088, 0.030), (0.0075, 0.10), (0.0070, 0.20), (0.0088, 0.245), (0.0100, 0.262), (0.0070, 0.262)], 9)
    h.add('bas', bag, 'ceinture_objets')
    bag = L.Kitbag()
    b0, b1 = np.array([0.215, 0.760, 0.215]), np.array([-0.255, 1.640, 0.205])
    O.stick(bag, 'bois_canne', [b0, (b0 + b1) / 2 + [0, 0, 0.012], b1], 0.0125, 0.0155, 4, 7, seed=5)
    O.lathe(bag, 'metal_boucle', b0 + (b0 - b1) * 0.004, L.unit(b1 - b0), [(0.0005, 0.0), (0.0145, 0.002), (0.0150, 0.040), (0.0130, 0.041)], 8)
    for t in (0.36, 0.66):                                                   # attaches de la canne
        c = b0 + (b1 - b0) * t
        O.loop_rope(bag, 'corde', c, L.unit(b1 - b0), 0.0175, 0.0032, 2)
        K.rope(bag, 'corde', [c + [0.0, 0, -0.012], env.back(c[0], c[1])], 0.0034, 4, 5)
    h.add('torse', bag, 'canne')

    # peinture : chaque village lui a donné une pièce
    loden = (98, 92, 74)
    dons = [((0.62, 0.35), 0.13, 0.12, (128, 74, 52), 0.10, None), ((0.46, -0.45), 0.15, 0.14, (152, 122, 72), -0.12, None), ((0.80, -0.75), 0.11, 0.12, (80, 82, 82), 0.15, None), ((0.55, 1.20), 0.14, 0.13, (168, 154, 122), -0.05, ((120, 62, 50), 0.020)),
            ((0.76, 1.55), 0.10, 0.11, (98, 70, 66), 0.2, None), ((0.40, 2.05), 0.13, 0.15, (128, 74, 52), 0.06, None), ((0.66, 2.70), 0.17, 0.15, (84, 92, 72), -0.1, ((150, 134, 92), 0.026)), ((0.44, -2.75), 0.14, 0.13, (152, 122, 72), 0.12, None),
            ((0.82, -2.35), 0.12, 0.12, (168, 154, 122), 0.0, None), ((0.52, -1.55), 0.15, 0.14, (80, 82, 82), -0.16, ((150, 146, 130), 0.018)), ((0.36, -1.0), 0.10, 0.11, (98, 70, 66), 0.05, None), ((0.36, 0.75), 0.09, 0.10, (84, 92, 72), 0.2, None), ((1.10, -0.55), 0.10, 0.10, (152, 122, 72), 0.1, None)]
    spots = [robe.spot(*d[0]) for d in dons]

    def manteau(t):
        c, hh = Mt.cloth(t, loden, (78, 76, 66), 'serge', 0.0034, dirt=0.8, dirt_at=Mt.low(0.28, 0.55), wear=0.8, melange=0.8, seed=51)
        for k, ((_, ds, dv, col, tr, st), at) in enumerate(zip(dons, spots)):
            c, hh = Mt.patch(t, c, hh, *at, ds, dv, col, 60 + k, turn=tr, wide=robe.wide, thread=(206, 190, 150) if k % 2 else (70, 56, 46), stripes=st)
        return c, hh
    h.recipes['laine_manteau'] = manteau

    def manche_(t):
        c, hh = Mt.cloth(t, loden, (78, 76, 66), 'serge', 0.0034, dirt=0.4, wear=0.8, melange=0.8, seed=52)
        for k, (y, a, col) in enumerate(((-0.262, math.pi, (128, 74, 52)), (-0.12, 0.9, (168, 154, 122)))):
            s0, v0 = manche.spot(y, a, (0, 0.01))
            c, hh = Mt.patch(t, c, hh, s0, v0, 0.105, 0.095, col, 80 + k, wide=manche.wide, turn=0.1 - 0.2 * k, thread=(206, 190, 150))
        return c, hh
    h.recipes['laine_manche'] = manche_
    h.recipes['laine_revers'] = lambda t: Mt.cloth(t, (128, 104, 70), None, 'serge', 0.0032, dirt=0.4, wear=0.7, seed=53)
    h.recipes['laine_pelerine'] = lambda t: Mt.cloth(t, (72, 58, 46), (56, 48, 42), 'serge', 0.0036, dirt=0.35, wear=0.75, melange=0.9, nap=0.4, seed=54)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (70, 62, 54), None, 'serge', 0.0030, dirt=0.6, seed=55)

    def feutre_(t):
        c, hh = Mt.cloth(t, (66, 54, 44), (54, 46, 40), 'toile', 0.0030, nap=1.0, wear=0.9, dirt=0.4, fade=0.8, seed=56)
        return c, hh
    h.recipes[feutre] = feutre_
    h.recipes['laine_feutre_dessous'] = lambda t: (feutre_(t)[0] * F(0.95), np.zeros(len(t), F))
    h.dense['laine_feutre_dessous'] = 0.8
    h.recipes['cuir_ruban'] = lambda t: M.leather(t, (92, 62, 38), (152, 112, 72), 0.0, seed=7)
    for name, lo, hi, w in (('cuir_ceinture', (54, 36, 25), (104, 72, 48), 0.036), ('cuir_courroie', (66, 42, 27), (124, 84, 52), 0.030)):
        h.recipes[name] = lambda t, lo=lo, hi=hi, w=w: M.leather(t, lo, hi, w, seed=9)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (54, 40, 30), (104, 78, 54), 4, mud=0.7, ground=C.GROUND)
    h.recipes['metal_boucle'] = lambda t: M.iron(t, (76, 72, 66), (152, 144, 132), rust=(94, 60, 40), amount=0.4, seed=5)
    h.recipes['metal_grelot'] = Q.bell_paint()
    def insigne(shell):                                                     # coquille de pèlerin, ou rosette d'étain
        def paint(t):
            c, hh = Mt.metal(t, (92, 84, 72), (196, 186, 166), 7, tarnish=(58, 54, 48)) if not shell else Mt.metal(t, (104, 74, 38), (214, 168, 94), 8)
            x, y = t.S / (0.0165 if shell else 0.0118), t.V / (0.0165 if shell else 0.0118)
            r, a = np.hypot(x, y), np.arctan2(y, x)
            d = np.abs(np.sin(a * (7 if shell else 4))) + (r < 0.25) * 1.0
            g = L.step(0.30, 0.10, d) * L.step(0.98, 0.85, r)
            return c * (1 - 0.55 * g)[:, None], hh - 0.0006 * g
        return paint
    h.recipes['metal_insigne'], h.recipes['metal_etain'] = insigne(True), insigne(False)
    h.dense.update({'metal_insigne': 1.8, 'metal_etain': 1.8})
    h.swatches['plume_faisan'] = Q.feather_swatch((112, 76, 46), (150, 112, 70), bars=6.0, bar=(44, 32, 26))
    h.recipes['bois_sebile'] = lambda t: M.timber(t, (96, 64, 40), (164, 118, 74), 6, axis=1, rings=90, crack=0.5)
    h.recipes['bois_flute'] = lambda t: M.timber(t, (110, 72, 42), (180, 130, 82), 7, axis=1, rings=130, crack=0.2)

    def canne(t):                                                            # peinte en blanc, usée
        c, hh = M.timber(t, (92, 68, 48), (146, 112, 78), 9, axis=1, rings=120, crack=0.8)
        n_ = Mt.noise(t, 26, 3, 9)
        return L.mix(c, (204, 194, 172), L.step(-0.62, -0.30, n_) * 0.88), hh
    h.recipes['bois_canne'] = canne
    h.cord_swatch('corde')
    h.cord_swatch('lacet', (62, 46, 32), (124, 98, 68))
    h.pose.update({'mains': [list(pl(0.075, 0.018, 0.066)), list(pl.crank)], 'coudes': [[-0.8, -0.55, 0.6], [0.75, -0.35, 0.75]], 'poing': [-0.95, 0.24, 0.05],
                   'chest': [-0.05, 0.02, 0.0], 'head': [0.10, 0.12, 0.10]})
    h.finish(out, 'Le vielleur aveugle', "Il va de village en village, et chacun a cousu une pièce à son manteau. Vielle à roue à tête d'oiseau, canne blanche, grelots.", tete=(0.0, 1.640, -0.02), rayon=0.235)


# --- 2.2 -----------------------------------------------------------------------------

def braid(h, piece, name, points, radius, turns, colors, taper=0.7, up=(0, 0, -1), tris=700, tip=None):
    """Tresse sculptée : trois brins fondus dans un volume, peints mèche par mèche."""
    b = H.braid(points, radius, turns, up, taper=taper)
    p = np.concatenate(b.lines)
    f = L.Field(*[L.ticks(a - radius * 1.6, z + radius * 1.6, max(radius * 0.16, 0.0017) * h.step) for a, z in zip(p.min(0), p.max(0))])
    b.fuse(f, 0.0008)
    mat = 'poil_' + name
    h.pieces[piece].append(f.object(name, mat, tris))
    h.recipes[mat] = lambda t: b.paint(t, *colors, seed=h.seed, fine=0.8, contrast=1.2)
    h.dense[mat] = 1.5
    return b


def harpiste(draft, out):
    h = B.Habitant('02-musicien-2', {'sex': 'f', 'muscle': 0.15, 'fat': -0.05}, {**V.JEUNE_FEMME, 'smile': 0.35}, 'clair', 22, draft)
    h.visage(red=0.7, freckles=1.0, tired=0.05, brows=(120, 66, 36), brow_size=0.85, makeup=0.25, lips=(168, 84, 74), eyes=dict(iris=((112, 138, 122), (60, 84, 78), (150, 132, 80)), red=0.05))
    hd = h.head
    roux = ((96, 46, 24), (156, 82, 42), (198, 120, 70))
    k = hd.scale / 1000
    masse = lambda g: g.ell(hd.at(0, -6, -72), np.array([56, 52, 40]) * k, 0.02)
    tete = Q.hair(h, 'tete', roux, line=[(-120, -78), (-60, -70), (-10, -34), (16, 14), (46, 44), (74, 62), (100, 70)], thick=7.5, length=0.075, gap=0.012, size=0.0085, style='raie', smooth=True, tris=1500, extra=masse, ears=True)
    # tresse en couronne, à demi enfoncée dans les cheveux
    ring = []
    for q in np.linspace(0, math.tau, 40, endpoint=False):
        d = np.array([math.sin(q), 0, -math.cos(q)])
        c = hd.at(0, 62 + 23 * math.cos(q), -8)                              # haute devant, basse derrière
        p = tete.cast(c + d * 0.24, -d)
        ring.append((p if p is not None else c + d * 0.09) - d * 0.0035)
    ring = np.array(ring + ring[:1])
    braid(h, 'tete', 'couronne', ring, 0.0115, 15, roux, taper=1.0, up=(0, 1, 0), tris=900)
    line = []
    for q in np.linspace(0, math.tau, 56, endpoint=False):                   # cercle d'argent, posé sur le front
        d = np.array([math.sin(q), 0, -math.cos(q)])
        c = hd.at(0, 33 + 15 * math.cos(q), -8)
        p = [f.cast(c + d * 0.24, -d) for f in (tete, hd.field)]
        p = max((v for v in p if v is not None), key=lambda v: (v - c) @ d)
        line.append(p + d * 0.0024)
    bag = L.Kitbag()
    line = K.smooth_line(np.array(line), 3, True)
    K.closed_tube(bag, 'metal_cercle', line, 0.0023, 6, (0, 1, 0))
    p = line[0]
    K.ball(bag, 'ambre', p + [0, -0.0085, -0.0015], 0.0060, (0, 1, 0), 6, 8, 1.35)
    h.add('tete', bag, 'cercle', 80)
    h.skin['freckles'] = 0.25
    h.hands('libre', 'libre', red=0.35)

    chemise = h.wear(1.482, 1.05, neck=E.neckline(-0.040, 0.006), fabric='lin', ease=0.10, stretch=1.02, flare=0.02, m=104, seed=21, frames=30, lift=0.004)
    robe = h.wear(1.462, 0.185, belt=(1.015, 0.024), neck=E.neckline(-0.085, -0.010, sharp=1.2), fabric='laine', ease=0.12, stretch=1.03, flare=0.150, m=132, seed=22, lift=0.0125)
    h.garment(chemise, 'lin_chemise', (360, 0), name='chemise', collar=0.012, show=0)
    h.garment(robe, 'laine_robe', (1700, 2900), 1.000, 'robe', hem=0.012, collar=0.010)
    h.tuck(chemise)
    h.tuck(robe, 0.020, 0.040, 'torse', 'chemise_haut')
    manche = h.arm_cloth((0.064, 0.062, 0.060, 0.060, 0.042), 'lin', to=-0.450, ease=0.14, stretch=1.14, seed=7)
    h.sleeve(manche, 'lin_manche', (560, 700), cuff=0.018, head_rows=manche.row(-0.085))
    mancheron = h.arm_cloth((0.076, 0.077, 0.079, 0.081, 0.083), 'laine', to=-0.150, ease=0.10, stretch=1.06, seed=9)
    h.sleeve(mancheron, 'laine_mancheron', (420, 0), name='mancheron', cuff=0.012, inside=0.05)
    h.forearms(340)
    C.shoe(h, 'cuir_bottine', 'botte', 0.170, (850, 420), width=0.90, long=0.94)

    env = h.envelope([chemise, robe])
    cape = D.cape(h, env, top=1.492, low=0.300, half=0.95, flare=0.13, seed=24)
    D.sheet(h, cape, 'laine_cape', 'torse', 1900, 'cape', hem=0.014, thick=0.004, hem_mat='laine_galon')
    env2 = h.envelope([chemise, robe, cape])
    bag = L.Kitbag()                                                        # fibules et rangs de perles
    fib = []
    for s in (-1, 1):
        p = env2.front(s * 0.108, 1.352)
        n = env2.normal([p], 0.02)[0].astype(float)
        fib.append((p, n))
        K.disc(bag, 'metal_fibule', p + n * 0.004, n, (s * 0.25, 1, 0), 0.026, 0.42, 16, 0.004)
    for j, (sag, m_, r) in enumerate(((0.020, 'ambre', 0.0050), (0.040, 'perle', 0.0042), (0.062, 'ambre', 0.0046))):
        c0, c1 = fib[0][0] + [0.010, -0.014, 0], fib[1][0] + [-0.010, -0.014, 0]
        line = []
        for t in np.linspace(0, 1, 40):
            q = c0 + (c1 - c0) * t - np.array([0, sag * 4 * t * (1 - t), 0])
            p = env2.front(q[0], q[1])
            line.append(p + [0, 0, -0.0055])
        line = K.resample(np.array(line), 23)
        for i, q in enumerate(line[1:-1]):
            K.ball(bag, m_ if (i + j) % 3 else 'metal_perle', q, r * (1.0 if (i + j) % 3 else 0.86), (1, 0, 0), 3, 6)
    h.add('torse', bag, 'fibules', 70)
    info = h.belt(env, 1.012, 0.030, 'laine_ceinture', thick=0.004)
    bag = L.Kitbag()                                                        # bouts de la ceinture tissée
    a0 = -0.30
    for s, ln in ((-1, 0.36), (1, 0.30)):
        q = [env.around(1.010 - ln * u, a0 + s * (0.045 + 0.03 * u)) for u in (0, 0.25, 0.5, 0.75, 1.0)]
        n = np.array([math.sin(a0), 0, -math.cos(a0)])
        q = [p + n * 0.008 for p in q if p is not None]
        Q.tail(bag, 'laine_ceinture', q, [0.026] * 5, n, seed=s + 3, rows=9)
    K.ball(bag, 'metal_perle', env.around(1.010, a0) + n * 0.012, 0.011, n, 5, 8, 0.6)
    h.add('bas', bag, 'bouts')
    # longues tresses, posées sur la poitrine
    for s in (-1, 1):
        pts = [hd.at(s * 58, -44, -34), hd.at(s * 62, -96, -20), env2.top(s * 0.088, -0.028) + [0, 0.012, 0]]
        for y, x in ((1.385, 0.078), (1.300, 0.082), (1.215, 0.086), (1.140, 0.088), (1.080, 0.086)):
            p = env2.front(s * x, y)
            pts.append(p + [0, 0, -0.017])
        braid(h, 'torse', 'natte_%s' % ('d' if s > 0 else 'g'), np.array(pts), 0.0170, 8.5, roux, taper=0.70, tris=1000)
        bag = L.Kitbag()
        e = np.array(pts[-1])
        O.lathe(bag, 'laine_ceinture', e + [0, 0.006, 0], (0, -1, 0), [(0.012, 0), (0.0135, 0.002), (0.0135, 0.016), (0.0115, 0.018)], 8)
        way = np.array([0, -1.0, -0.05])
        for j in range(7):
            b = j / 7 * math.tau
            o = np.array([math.cos(b), 0, math.sin(b)])
            L.tube(bag, 'poil_couronne_bout', [e - [0, 0.010, 0] + o * 0.006, e + way * 0.030 + o * 0.011, e + way * 0.056 + o * 0.005], [0.0050, 0.0055, 0.0008], 5)
        h.add('torse', bag, 'bout_natte', 70)

    pl = I.Place((-0.118, 0.945, -0.235), (0.60, 0.04, -0.80), (0.02, 1.0, 0.05))
    I.harpe(h, pl)

    # peinture
    eau, brume, ecru = (68, 82, 72), (116, 114, 104), (180, 168, 142)
    fil = (212, 196, 152)
    neck_s = float(robe.S[0].mean())
    s0, v0 = robe.spot(0.60, 0.0)
    nuit, ocre = (46, 62, 60), (178, 132, 76)

    def robe_(t):
        c, hh = Mt.cloth(t, eau, (54, 70, 64), 'chevron', 0.0030, wear=0.35, dirt=0.25, dirt_at=Mt.low(0.17, 0.30), seed=61)
        x = (t.V - v0 + robe.wide / 2) % robe.wide - robe.wide / 2               # panneau du devant, bordé de nœuds
        on = L.step(0.066, 0.063, np.abs(x)) * (t.P[:, 1] < 1.01)
        pc, ph = Mt.cloth(t, (138, 134, 112), (118, 118, 100), 'serge', 0.0026, wear=0.3, dirt=0.35, dirt_at=Mt.low(0.17, 0.30), seed=67, pattern=Mt.stripes((104, 108, 94), 0.021, 0.16))
        c, hh = L.mix(c, pc, on), hh * (1 - on) + ph * on
        lim = lambda q: q.P[:, 1] < 1.01
        for side in (-1, 1):
            c, hh = Mt.embroidery(t, c, hh, v0 + side * 0.066, 0.026, 'noeuds', fil, nuit, axis='V', wide=robe.wide, cell=0.030, edge=ocre, limit=lim)
        c, hh = Mt.embroidery(t, c, hh, robe.hem_at(t, 0.050), 0.062, 'vagues', fil, nuit, wide=robe.wide, cell=0.066, edge=ocre)
        c, hh = Mt.embroidery(t, c, hh, robe.hem_at(t, 0.100), 0.020, 'points', ocre, None, wide=robe.wide, cell=0.022)
        return Mt.embroidery(t, c, hh, neck_s + 0.024, 0.026, 'noeuds', fil, nuit, wide=robe.wide, cell=0.034, edge=ocre)
    h.recipes['laine_robe'] = robe_
    m1 = float(mancheron.S[-1].mean())

    def mancheron_(t):
        c, hh = Mt.cloth(t, eau, (54, 70, 64), 'chevron', 0.0030, wear=0.35, seed=68)
        return Mt.embroidery(t, c, hh, m1 - 0.026, 0.030, 'noeuds', fil, nuit, wide=mancheron.wide, cell=0.034, edge=ocre)
    h.recipes['laine_mancheron'] = mancheron_
    h.recipes['lin_chemise'] = lambda t: Mt.cloth(t, ecru, (160, 150, 128), 'toile', 0.0022, wear=0.2, dirt=0.25, dirt_at=Mt.low(0.10, 0.22), seed=62)

    def manche_(t):
        c, hh = Mt.cloth(t, ecru, (160, 150, 128), 'toile', 0.0022, wear=0.2, seed=63)
        return Mt.embroidery(t, c, hh, manche.hem_at(t, 0.036), 0.030, 'losanges', (92, 112, 98), None, wide=manche.wide, cell=0.030, edge=(92, 112, 98))
    h.recipes['lin_manche'] = manche_
    def cape_(t):
        c, hh = Mt.cloth(t, brume, (98, 98, 92), 'serge', 0.0036, wear=0.4, melange=0.9, dirt=0.35, dirt_at=Mt.low(0.29, 0.44), nap=0.5, seed=64)
        return Mt.embroidery(t, c, hh, cape.hem_at(t, 0.060), 0.046, 'grecque', (74, 92, 84), None, cell=0.050, edge=(74, 92, 84))
    h.recipes['laine_cape'] = cape_
    h.recipes['laine_galon'] = lambda t: Mt.cloth(t, (74, 92, 84), (60, 78, 72), 'chevron', 0.0026, seed=65)

    def ceinture(t):
        c, hh = Mt.cloth(t, (70, 88, 80), None, 'toile', 0.0022, seed=66)
        q = T.Texels(**t.__dict__)
        q.S, q.V = t.V, t.S
        return Mt.embroidery(q, c, hh, 0.0, 0.026, 'losanges', (206, 160, 88), (112, 58, 46), cell=0.022, edge=(212, 196, 152))
    h.recipes['laine_ceinture'] = ceinture
    h.recipes['cuir_bottine'] = lambda t: Mt.boot(t, (70, 46, 32), (128, 90, 60), 5, mud=0.25, ground=C.GROUND)
    h.recipes['metal_cercle'] = lambda t: Mt.metal(t, (116, 108, 94), (208, 198, 176), 5, tarnish=(78, 72, 62))
    h.recipes['metal_perle'] = lambda t: Mt.metal(t, (112, 104, 92), (214, 204, 184), 6, tarnish=(70, 64, 56))

    def fibule(t):
        c, hh = Mt.metal(t, (104, 74, 38), (218, 172, 96), 7)
        x, y = t.S / 0.026, t.V / 0.026
        r, a_ = np.hypot(x, y), np.arctan2(y, x)
        knot = np.minimum(np.abs(np.abs(r - 0.62 - 0.14 * np.sin(a_ * 6))), np.abs(np.abs(r - 0.62 + 0.14 * np.sin(a_ * 6))))
        ring = np.minimum(np.abs(r - 0.92), np.abs(r - 0.30))
        d = np.minimum(knot, ring)
        return L.mix(c, (52, 34, 20), L.step(0.075, 0.035, d) * 0.75), hh - 0.0005 * L.step(0.075, 0.035, d)
    h.recipes['metal_fibule'] = fibule
    h.dense['metal_fibule'] = 2.0
    for name, lo, hi in (('ambre', (120, 58, 18), (222, 142, 56)), ('perle', (58, 78, 84), (120, 146, 146))):
        h.recipes[name] = lambda t, lo=lo, hi=hi: (L.mix(lo, hi, L.step(-0.6, 0.8, t.N[:, 1] + 0.4 * Mt.noise(t, 90, 2, 3))), np.zeros(len(t), F))
        h.dense[name] = 0.8
    h.recipes['poil_couronne_bout'] = lambda t: (L.mix(np.asarray(roux[0], F), np.asarray(roux[2], F), np.clip(0.4 + 0.8 * L.gnoise(np.stack([t.V * 900, t.S * 40, t.S * 0], 1).astype(F), 4), 0, 1)), np.zeros(len(t), F))
    h.dense['laine_ceinture'] = 1.4
    mid = pl.pairs
    a_, b_ = mid[7]
    c_, d_ = mid[4]
    right = pl(*(a_ + (b_ - a_) * 0.50 + np.array([0.02, 0, 0.045])))
    left = pl(*(c_ + (d_ - c_) * 0.42 + np.array([0.03, 0, -0.050])))
    h.pose.update({'mains': [list(left), list(right)], 'coudes': [[-0.95, -0.25, 0.25], [0.90, -0.30, 0.45]], 'poing': [-0.25, 0.95, -0.15],
                   'chest': [-0.03, 0.05, 0.0], 'head': [-0.06, -0.10, -0.06]})
    h.finish(out, 'La harpiste des brumes', "Elle chante l'île avant la brume : robe d'eau brodée de vagues, fibules et rangs d'ambre, longues tresses rousses, petite harpe.", tete=(0.0, 1.640, -0.02), rayon=0.225)


# --- 2.3 -----------------------------------------------------------------------------

def bouffon(draft, out):
    h = B.Habitant('02-musicien-3', {'muscle': 0.25, 'fat': -0.20, 'shoulders': 12}, {
        'age': 0.42, 'fat': -0.20, 'nose': 1.12, 'nose_long': 5, 'tip_up': 2.5, 'nose_wide': 0.95, 'smile': 0.95, 'mouth': 27.5, 'lip_up': 0.7, 'brow': 0.8, 'brow_y': 3.0, 'chin': 4, 'chin_wide': 10, 'cheekbone': 1.25, 'fold': 0.8, 'squint': 0.25, 'eye': 1.05, 'bag': 0.35},
        'clair', 23, draft)
    h.visage(hide=lambda v: (lambda x, y, z: (z < 16) & (y > -125))(*h.head.local(v)), red=1.0, tired=0.25, brows=(64, 40, 28), brow_size=1.05, beard=0.35, beard_color=(84, 56, 42), look=(-0.12, 0.02), eyes=dict(iris=((118, 96, 58), (66, 48, 30), (150, 118, 62)), red=0.2))
    brun = ((58, 36, 24), (102, 66, 42), (146, 100, 64))
    Q.beard(h, 'bouc', brun, thick=4, long=34, wide=0.42, length=0.034, gap=0.0105, size=0.0070, mustache=1.05, edge=Q.BOUC, seed=5, tris=420)
    hd = h.head
    cornes = [([(s * 26, 74, -8), (s * 62, 118, -14), (s * 118, 132, -10), (s * 160, 96, 4), (s * 176, 40, 12)], [50, 38, 27, 18, 7]) for s in (-1, 1)]
    cornes.append(([(0, 70, -46), (0, 112, -92), (0, 116, -148), (0, 66, -190), (0, 10, -196)], [50, 40, 28, 18, 7]))
    bonnet, tips = Q.horned(h, 'laine_bonnet', cornes, opening=(57, 76, -13), low=-196, tris=2900)
    bag = L.Kitbag()
    for p, w in tips:
        Q.bell(bag, 'metal_grelot', p - w * 0.004, 0.0165, w)
    h.add('tete', bag, 'grelots_cornes', 60)
    h.hands('libre', 'tient', red=0.4, bar_left=0.018)

    # pourpoint mi-parti, collet à dents, chausses dépareillées
    pourpoint = h.wear(1.478, 0.700, belt=(0.965, 0.020), neck=E.neckline(-0.020, 0.008), fabric='drap', ease=0.09, stretch=1.02, flare=0.085, m=132, seed=31)
    pourpoint, pointes = D.dags(pourpoint, 11, 0.105, 'pointe', start=0.5)
    h.garment(pourpoint, 'drap_pourpoint', (2300, 1700), 0.945, 'pourpoint', hem=0.007, collar=0.012, hem_mat='drap_lisere')
    h.tuck(pourpoint)
    manche = h.arm_cloth((0.076, 0.072, 0.062, 0.056, 0.040), 'drap', to=-0.452, ease=0.12, stretch=1.14, seed=8)
    for side, mat in (('g', 'drap_manche_g'), ('d', 'drap_manche_d')):
        h.sleeve(manche, mat, (800, 650), name='manche_' + side, cuff=0.020, cuff_mat='drap_lisere')
        if side == 'g':
            h.to_left('bras_d', 'avant_bras_d')
    chausse = h.leg_cloth((0.086, 0.080, 0.066, 0.062, 0.043), 'laine', to=-0.735, ease=0.05, stretch=1.03)
    for side, mat, soul in (('g', 'laine_chausse_g', 'cuir_poulaine_g'), ('d', 'laine_chausse_d', 'cuir_poulaine_d')):
        h.trousers(chausse, mat, (550, 600), name='chausse_' + side, cuff=0.0)
        f = C.shoe(h, soul, 'soulier', 0.088, (950, 0), width=0.94, point=0.072)
        bag = L.Kitbag()
        tip = f.cast((0, C.GROUND + 0.020, -0.40), (0, 0, 1))
        Q.bell(bag, 'metal_grelot', tip + [0, 0.004, 0.002], 0.0105, (0, 0.55, -0.85))
        h.add('pied_d', bag, 'grelot_pied', 60)
        if side == 'g':
            h.to_left('cuisse_d', 'tibia_d', 'pied_d')
    env = h.envelope([pourpoint])
    collet = D.mantle(h, env, top=1.512, low=1.150, side=0.52, front=0.92, back=1.0, flare=0.035, seed=33, fabric='drap')
    collet, dents = D.dags(collet, 12, 0.34, 'pointe', start=0.0)
    D.sheet(h, collet, 'drap_collet', 'torse', 2100, 'collet', hem=0.007, thick=0.0035, edges='low,high', hem_mat='drap_lisere', deep=0.08)
    bag = L.Kitbag()
    for c in dents:
        Q.bell(bag, 'metal_grelot', collet.P[-1, c] + collet.N[-1, c] * 0.002, 0.0100)
    env = h.envelope([pourpoint, collet])
    for y in (1.175, 1.125, 1.075, 1.025):                                   # boutons
        p = env.front(0.0, y)
        K.dome(bag, 'metal_grelot', p, env.normal([p], 0.02)[0], 0.0085, 0.7, 8, 2)
    h.add('torse', bag, 'grelots', 60)
    h.belt(env, 0.965, 0.030, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': -0.06}, tilt=0.010)
    bag = L.Kitbag()                                                        # marotte glissée dans la ceinture
    a0 = 1.95
    q = env.around(0.965, a0) + np.array([math.sin(a0), 0, -math.cos(a0)]) * 0.020
    way = L.unit([0.10, 1.0, 0.10])
    O.lathe(bag, 'bois_marotte', q - way * 0.20, way, [(0.004, 0.0), (0.0105, 0.004), (0.0085, 0.02), (0.0075, 0.12), (0.0085, 0.24), (0.0125, 0.262), (0.007, 0.275)], 8)
    c = q + way * 0.105
    K.ball(bag, 'bois_marotte_tete', c, 0.0265, (0, 1, 0), 8, 12, 1.15)
    for s in (-1, 1):
        L.tube(bag, 'drap_marotte', [c + [0, 0.012, 0], c + [s * 0.026, 0.040, 0.0], c + [s * 0.050, 0.034, 0.002], c + [s * 0.060, 0.010, 0.004]], [0.0225, 0.0150, 0.0085, 0.0025], 8, n=9)
        Q.bell(bag, 'metal_grelot', c + [s * 0.060, 0.010, 0.004], 0.0060)
    h.add('bas', bag, 'marotte', 60)

    pl = I.Place((0.085, 1.040, -0.285), (-0.915, 0.400, -0.03), (0.02, 0.16, -0.98))
    I.luth(h, pl, size=0.98)
    bag = L.Kitbag()                                                        # rubans au chevillier
    root = pl(0.372, -0.012, 0.0)
    for k_, (m_, dx, ln) in enumerate((('soie_rouge', -0.030, 0.30), ('soie_bleue', 0.012, 0.25), ('soie_ocre', -0.008, 0.34))):
        P_ = [root, root + [dx - 0.02, 0.012, 0.030 - 0.03 * k_], root + [dx * 1.8 - 0.012, -ln * 0.40, 0.012 - 0.02 * k_], root + [dx * 1.2, -ln * 0.75, 0.018 - 0.026 * k_], root + [dx * 2.2, -ln, 0.004 - 0.02 * k_]]
        Q.tail(bag, m_, P_, [0.010, 0.017, 0.018, 0.018, 0.017], (0.3, 0.1, -1), seed=k_ + 2, rows=12, thick=0.0014)
    h.add('torse', bag, 'rubans', 70)
    bag = L.Kitbag()
    way = [pl(-0.196, -0.02, 0.0), env.around(1.00, 1.15), env.around(1.10, 2.1), env.back(0.05, 1.27), env.back(-0.07, 1.40), env.top(-0.110, 0.030), env.top(-0.125, -0.050), env.front(-0.160, 1.340), pl(0.350, -0.018, 0.0)]
    K.strap(bag, 'soie_rouge', env, np.array([q for q in way if q is not None]), 0.026, 0.0030, 0.004, 60, smooth=4)
    h.add('torse', bag, 'courroie')

    bleu, ocre, creme, vin = (70, 78, 84), (150, 114, 62), (190, 174, 138), (112, 44, 40)
    diag = lambda a, b, seed: (lambda t: Mt.cloth(t, a, None, 'serge', 0.0026, wear=0.35, nap=0.4, seed=seed, pattern=Mt.stripes(b, 0.052, 0.16)))

    def mi_parti(first, second, seed, lozenge=None, seam_=True):
        """Moitié droite, moitié gauche."""
        def paint(t):
            x = t.P[:, 0]
            a, ha = Mt.cloth(t, first, None, 'serge', 0.0026, wear=0.35, nap=0.4, seed=seed)
            b, hb = Mt.cloth(t, second, None, 'serge', 0.0026, wear=0.35, nap=0.4, seed=seed)
            if lozenge:                                                      # losanges de l'autre couleur
                u, v = t.S / lozenge, t.V / (lozenge * 0.62)
                d = np.abs((u % 1) - 0.5) + np.abs(((v + 0.5) % 1) - 0.5)
                on = L.step(0.20, 0.17, d)
                a, b = L.mix(a, b * F(1.0), on * 0.0 + on * 0.92), L.mix(b, a, on * 0.92)
            right = L.step(-0.0012, 0.0012, x)
            c, hh = L.mix(b, a, right), np.where(x > 0, ha, hb)
            if seam_:
                g = np.exp(-((x / 0.0022) ** 2))
                c, hh = c * (1 - 0.45 * g)[:, None], hh - 0.0010 * g
            return c, hh
        return paint
    h.recipes['drap_pourpoint'] = mi_parti(bleu, ocre, 71)
    h.recipes['drap_collet'] = mi_parti(ocre, bleu, 72)
    h.recipes['laine_bonnet'] = mi_parti(bleu, ocre, 73)
    h.recipes['drap_manche_d'] = diag(ocre, creme, 74)
    h.recipes['drap_manche_g'] = diag(bleu, creme, 75)
    h.recipes['laine_chausse_d'] = lambda t: Mt.cloth(t, ocre, (126, 94, 50), 'serge', 0.0024, wear=0.3, dirt=0.3, dirt_at=lambda P: np.full(len(P), 0.2, F), seed=76)
    h.recipes['laine_chausse_g'] = lambda t: Mt.cloth(t, bleu, (60, 68, 74), 'serge', 0.0024, wear=0.3, dirt=0.3, dirt_at=lambda P: np.full(len(P), 0.2, F), seed=77)
    h.recipes['drap_lisere'] = lambda t: Mt.cloth(t, vin, (96, 36, 36), 'serge', 0.0022, seed=78)
    h.recipes['cuir_poulaine_d'] = lambda t: Mt.boot(t, (52, 56, 60), (96, 102, 106), 6, mud=0.25, ground=C.GROUND)
    h.recipes['cuir_poulaine_g'] = lambda t: Mt.boot(t, (112, 76, 34), (188, 140, 72), 7, mud=0.25, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: M.leather(t, (56, 32, 26), (112, 66, 50), 0.030, seed=8)
    h.recipes['metal_boucle'] = lambda t: Mt.metal(t, (104, 74, 38), (222, 176, 98), 5)
    h.recipes['metal_grelot'] = Q.bell_paint()
    for name, col in (('soie_rouge', (134, 44, 40)), ('soie_bleue', (74, 86, 96)), ('soie_ocre', (184, 138, 66))):
        h.recipes[name] = lambda t, col=col: Mt.cloth(t, col, None, 'toile', 0.0014, wear=0.2, seed=79)
    h.recipes['bois_marotte'] = lambda t: M.timber(t, (70, 40, 26), (134, 84, 52), 6, axis=1, rings=120, crack=0.2)
    h.recipes['drap_marotte'] = lambda t: Mt.cloth(t, vin, None, 'serge', 0.0024, seed=80)

    def poupee(t):                                                           # une petite face peinte qui rit
        c, hh = np.tile(np.array((214, 180, 138), F), (len(t), 1)), np.zeros(len(t), F)
        a, y = (t.V * math.tau + 0.9) % math.tau - math.pi, (t.S - 0.5) * 2
        for s in (-1, 1):
            c = L.mix(c, (34, 24, 22), L.step(0.13, 0.09, np.hypot(a - s * 0.38, (y + 0.10) * 1.3)))
            c = L.mix(c, (190, 92, 74), L.step(0.24, 0.10, np.hypot(a - s * 0.62, y - 0.22)) * 0.7)
        return L.mix(c, (150, 40, 36), L.step(0.07, 0.04, np.abs(y - 0.42 + 0.35 * a * a)) * (np.abs(a) < 0.55)), hh
    h.recipes['bois_marotte_tete'] = poupee
    h.dense.update({'laine_bonnet': 1.2, 'metal_grelot': 1.0, 'bois_marotte_tete': 1.6})
    face_ = h.recipes['derme_visage']

    def farde(t):                                                            # losange peint sur l'œil gauche, joues rouges
        c, hh = face_(t)
        x, y, f_ = hd.local(t.P)
        ex = hd.eye_shape['ex']
        n_ = 1.6 * Mt.noise(t, 60, 3, 5)
        d = np.abs(x + ex) / 13.0 + np.abs(y + 1.0) / 34.0
        on = L.step(1.04, 0.94, d + 0.05 * n_) * (f_ > 40) * (np.abs(y) > 7.0)
        c = L.mix(c, c * np.array((0.52, 0.60, 0.72), F), on * 0.80)
        return c, hh
    h.recipes['derme_visage'] = farde
    h.pose.update({'mains': [list(pl(0.285, -0.028, 0.0)), list(pl(0.030, 0.045, 0.015))], 'coudes': [[-0.95, -0.55, 0.2], [0.85, -0.30, 0.55]], 'poing': [-0.35, 0.90, -0.20],
                   'chest': [0.02, 0.06, -0.04], 'head': [0.04, -0.16, -0.12], 'hips': [0, 0.03, 0.0], 'pieds': [[-0.150, 0, -0.10], [0.165, 0, 0.03]], 'pointes': [[0, 0.22, 0], [0, -0.34, 0]]})
    h.finish(out, 'Le bouffon au luth', "Mi-parti ardoise et ocre jusqu'aux souliers pointus, bonnet à trois cornes et trente grelots, marotte à la ceinture, luth enrubanné.", tete=(0.0, 1.675, -0.02), rayon=0.260)


if __name__ == '__main__':
    B.main(2, 'musicien', {1: vielleur, 2: harpiste, 3: bouffon})
