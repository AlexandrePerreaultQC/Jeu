"""PNJ 1, le pauvre : trois nouveaux choix.
1.1 Le pêcheur ruiné, 1.2 La ramasseuse de fagots, 1.3 Le vétéran oublié."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import habitant as B
from habitant import *  # noqa: F401,F403
import chaussures as C
import coiffes as Q
import drapes as D
import objets as O


def salt(t, c, amount=0.6, color=(206, 204, 192), seed=0, where=1.0):
    """Auréoles de sel séché : lignes claires qui suivent des taches."""
    n = Mt.noise(t, 6.5, 4, seed + 70)
    ring = np.exp(-(((n - 0.10) / 0.035) ** 2)) + 0.6 * np.exp(-(((n - 0.28) / 0.05) ** 2))
    veil = L.step(-0.1, 0.4, n) * 0.22
    return L.mix(c, color, np.clip((ring * (0.6 + 0.6 * Mt.noise(t, 40, 3, seed + 71)) + veil) * amount * where, 0, 1))


# --- 1.1 -----------------------------------------------------------------------------

def pecheur(draft, out):
    h = B.Habitant('01-pauvre-1', {'muscle': 0.15, 'fat': -0.35, 'hunch': 12}, {
        'age': 0.92, 'fat': -0.55, 'nose': 1.12, 'nose_long': 3, 'hump': 2.0, 'bag': 0.8, 'hood': 0.75, 'fold': 0.95, 'lip_up': 0.4, 'lip_low': 0.55, 'brow': 1.2, 'ear': 1.15, 'open_': 0.80, 'squint': 0.18, 'frown': 0.25}, 'halé', 11, draft)
    h.visage(red=1.0, dirt=0.35, spots=0.8, tired=0.9, brow_grey=0.95, brow_size=1.45, eyes=dict(iris=((104, 132, 146), (62, 88, 104), (140, 140, 116)), red=0.55))
    blanc = ((108, 96, 80), (158, 144, 122), (196, 182, 156))
    foulard = Q.scarf(h, 'lin_foulard', front=48, side=12, back=-42, thick=4.5, knot='nuque', seed=3, tails=(0.105, 0.036))
    hd = h.head

    def bas(v):
        x, y, z = hd.local(v)
        return (y < 16) & (y > np.interp(z, [-120, -60, -10, 20], [-88, -74, -40, -10])) & (z < 26) & (np.hypot((np.abs(x) - 71), y + 6) > 24)
    Q.hair(h, 'tete', blanc, line=[(-120, -90), (-60, -76), (-10, -40), (18, -6), (50, 60)], thick=5, length=0.072, gap=0.0150, want=bas, hat=foulard, curl=0.0040, sway=0.3, tris=500)
    Q.beard(h, 'barbe', blanc, thick=8, long=52, wide=1.15, top=4, length=0.050, curl=0.0042, seed=5, mustache=1.15)
    h.hands('libre', 'tient', dirt=0.6, spots=0.8, red=0.8, bar_left=0.012)

    blouse = h.wear(1.482, 0.50, belt=(0.950, 0.018), neck=E.neckline(-0.060, 0.010, point=0.050), fabric='toile', ease=0.20, stretch=1.07, flare=0.105, seed=4)
    blouse = blouse.frayed(0.050, seed=2, zig=0.35)
    manche = h.arm_cloth((0.074, 0.068, 0.064, 0.064, 0.058), 'toile', to=-0.400, ease=0.18, stretch=1.16)
    manche = manche.frayed(0.030, seed=5, zig=0.45)
    braie = h.leg_cloth((0.096, 0.092, 0.086, 0.080, 0.076), 'lin', to=-0.545, ease=0.16, stretch=1.12)
    h.garment(blouse, 'lin_blouse', (2500, 2300), 0.945, 'blouse', hem=0.006, collar=0.013)
    h.sleeve(manche, 'lin_manche', (850, 600), cuff=0.006)
    h.trousers(braie, 'laine_braie', (650, 550), cuff=0.030)
    h.tuck(blouse)
    h.forearms(500, hairy=0.35)
    h.legs(feet=False, tris=(0, 700, 0), dirt=0.9)
    C.shoe(h, 'lin_bandes', 'bandes', 0.155, (1000, 500))

    env = h.envelope([blouse])
    h.rope_belt(env, 0.952, 0.0062, turns=3, knot=-0.55, ends=(0.23, 0.17), seed=3)
    filet = D.sling(h, env, (0.150, 0.90, 0.0), (-0.125, 1.500, 0.012), 0.24, rest=0.44, slack=1.05, rows=34, cols=160, lift=0.012, fabric='lin', frames=45, colliders=[h.collider(), blouse], seed=7)
    bag = L.Kitbag()
    O.net(bag, 'filet', filet, cell=5, r=0.0019, step=3, lift=0.002)
    for e in (0, len(filet.P) - 1):                                          # ralingues et flotteurs
        K.closed_tube(bag, 'filet', filet.P[e][::3] + filet.N[e][::3] * 0.003, 0.0042, 5, filet.N[e][::3], ref=K.CORD)
    h.add('torse', bag, 'filet', 80)
    bag = L.Kitbag()
    m = filet.P.shape[1]
    for e, ks in ((0, (22, 34, 47, 60, 96, 110, 126)), (len(filet.P) - 1, (14, 28, 44, 58, 92, 104, 120, 134))):
        K.floats(bag, 'liege', [(filet.P[e][k % m] + filet.N[e][k % m] * 0.013, filet.P[e][(k + 2) % m] - filet.P[e][k - 2]) for k in ks], 0.0165, 0.021)
    h.add('torse', bag, 'flotteurs')

    # poissons séchés pendus à la ceinture, hameçons piqués dans la blouse
    bag = L.Kitbag()
    a0 = 0.78
    root = env.around(0.945, a0) + np.array([math.sin(a0), 0, -math.cos(a0)]) * 0.016
    ring = root - [0, 0.050, 0]
    K.rope(bag, 'corde', [root, root + [0.004, -0.02, -0.006], ring], 0.0028, 6, 5)
    for k, (da, ln) in enumerate(((-0.10, 0.150), (0.02, 0.172), (0.13, 0.140))):
        p = env.around(ring[1] - 0.05, a0 + da)
        n = np.array([math.sin(a0 + da), 0, -math.cos(a0 + da)])
        q = (p if p is not None else ring) + n * (0.016 + 0.006 * (k % 2))
        K.rope(bag, 'corde', [ring, (ring + q) / 2 + n * 0.006, q], 0.0018, 5, 4)
        O.fish(bag, 'poisson', q + [0, 0.006, 0], (0.10 * da, -1, 0.04), n + np.array([0.5 * (k - 1), 0, 0]), ln, 0.040, seed=k)
    h.add('bas', bag, 'poissons', 60)

    # le bol de mendiant, tenu par le bord
    bag = L.Kitbag()
    O.bowl(bag, 'bois_bol', (0.002, -0.076, 0.028), (0, 0, -1), 0.078, 0.054, 0.006, 20, chip=0.05, seed=2)
    for k, (x, y) in enumerate(((0.010, -0.050), (-0.022, -0.074), (0.004, -0.088))):
        K.dome(bag, 'metal_sou', (x - 0.004, y, 0.0125 - 0.001 * k), (0.15 * (k - 1), 0.1, -1), 0.0105, 0.18, 9, 1)
    h.add('objet_g', bag, 'bol')

    # peinture
    toile, rouge, bleu, brun = (150, 132, 104), (110, 60, 46), (76, 80, 82), (96, 76, 56)
    s = {k: blouse.spot(*v) for k, v in {'ventre': (0.82, 0.35), 'poitrine': (1.24, 0.42), 'bas': (0.62, -0.55), 'dos': (1.16, 2.7), 'dos2': (0.78, -2.6), 'flanc': (0.70, 1.7), 'trou': (0.64, 0.75), 'trou2': (0.70, 2.4)}.items()}

    def blouse_(t):
        c, hh = Mt.cloth(t, toile, (118, 104, 84), 'toile', 0.0030, dirt=0.85, dirt_at=Mt.low(0.48, 0.80), wear=0.7, seed=21)
        c = salt(t, c, 0.55, seed=21)
        w = blouse.wide
        for (key, ds, dv, col, turn, sd) in (('ventre', 0.120, 0.100, rouge, 0.10, 1), ('poitrine', 0.080, 0.075, bleu, -0.15, 2), ('bas', 0.130, 0.110, brun, 0.05, 3), ('dos', 0.150, 0.120, rouge, -0.08, 4), ('dos2', 0.110, 0.140, bleu, 0.12, 5), ('flanc', 0.09, 0.10, (128, 116, 92), 0.0, 6)):
            c, hh = Mt.patch(t, c, hh, *s[key], ds, dv, col, sd, turn=turn, wide=w, thread=(204, 192, 160))
        for key, size in (('trou', 0.016), ('trou2', 0.020)):
            c, hh = Mt.tear(t, c, hh, *s[key], size, 7, wide=w, under=(58, 44, 34))
        for at in (0.0, w / 2):                                              # laizes cousues
            c, hh = Mt.seam(t, c, hh, at + 0.21, wide=w, stitch=0.012, limit=lambda q: q.P[:, 1] < 1.30)
        return c, hh
    h.recipes['lin_blouse'] = blouse_

    def manche_(t):
        c, hh = Mt.cloth(t, toile, (118, 104, 84), 'toile', 0.0030, dirt=0.5, wear=0.7, seed=22)
        c = salt(t, c, 0.5, seed=22)
        s0, v0 = manche.spot(-0.275, 2.7, (0, 0.02))
        return Mt.patch(t, c, hh, s0, v0, 0.10, 0.085, brun, 8, wide=manche.wide, turn=0.1, thread=(204, 192, 160))
    h.recipes['lin_manche'] = manche_
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (92, 70, 54), (64, 52, 46), 'serge', 0.0030, dirt=0.8, dirt_at=lambda P: np.full(len(P), 0.45, F), wear=0.8, seed=23)

    def foulard_(t):
        c, hh = Mt.cloth(t, (82, 86, 88), (62, 66, 70), 'toile', 0.0022, dirt=0.35, wear=0.9, fade=0.9, seed=24)
        d = np.hypot(((t.S / 0.024 + 0.5 * (np.floor(t.V / 0.024) % 2)) % 1 - 0.5), ((t.V / 0.024) % 1 - 0.5))
        c = L.mix(c, (176, 172, 156), L.step(0.17, 0.11, d) * 0.62)
        return salt(t, c, 0.4, seed=24), hh
    coords = Q.cloth_coords(hd)
    h.recipes['lin_foulard'] = lambda t: foulard_(Q.with_coords(t, *coords(t)))
    h.recipes['lin_bandes'] = lambda t: Mt.cloth(t, (124, 108, 86), None, 'toile', 0.0028, dirt=1.0, dirt_at=lambda P: L.step(-0.24, -0.41, P[:, 1]) * 0.9 + 0.1, wear=0.7, seed=25)
    h.swatches['filet'] = T.Swatch(lambda t: M.cord(t, (40, 33, 26), (112, 90, 62), K.CORD, seed=5), 0.1634, math.tau * K.CORD, 1.2, wrap=True, lie='across')
    h.swatches['liege'] = T.Swatch(M.cork_tile((94, 62, 40), (170, 122, 82), 3), 1.0, 1.0, 1.3, unit=True)
    h.swatches['poisson'] = T.Swatch(O.fish_tile(seed=2), 1.0, 1.0, 1.6, unit=True, lie='across')
    h.recipes['bois_bol'] = lambda t: M.timber(t, (74, 50, 32), (142, 102, 64), 5, axis=2, rings=90, crack=0.8)
    h.recipes['metal_sou'] = lambda t: Mt.metal(t, (84, 62, 40), (170, 128, 78), 4)
    h.pose['mains'] = [[-0.185, 1.105, -0.300], [0.355, 0.880, -0.045]]
    h.pose['coudes'] = [[-0.60, -0.35, 1.0], [0.45, -0.25, 1.0]]
    h.pose['chest'] = [-0.06, 0.02, 0]
    h.pose['head'] = [0.02, -0.06, 0.03]
    h.finish(out, 'Le pêcheur ruiné', "Il a perdu sa barque : blouse de voile rapiécée, filet déchiré en guise de châle, pieds bandés, bol tendu.")


# --- 1.2 -----------------------------------------------------------------------------

def fagots(draft, out):
    h = B.Habitant('01-pauvre-2', {'sex': 'f', 'muscle': 0.2, 'fat': -0.05, 'hunch': 20}, {
        'age': 0.82, 'fat': 0.12, 'jowl': 0.20, 'jawline': 0.2, 'eye': 1.08, 'nose': 0.82, 'nose_long': 1, 'hump': 0.8, 'nose_wide': 0.95, 'long': 0.94, 'bag': 0.55, 'hood': 0.55, 'fold': 0.50, 'lip_up': 0.45, 'lip_low': 0.55, 'mouth': 22.5, 'smile': 0.45,
        'brow': 0.50, 'jaw': -7, 'chin': -2.0, 'chin_wide': 8, 'neck': 0.86, 'adam': 0, 'open_': 0.95, 'squint': 0.12, 'cheekbone': 1.0, 'wide': 0.98}, 'clair', 12, draft)
    h.visage(red=1.1, dirt=0.25, spots=0.9, tired=0.7, brow_grey=0.7, brow_size=0.75, eyes=dict(iris=((112, 110, 78), (70, 66, 46), (128, 104, 60)), red=0.35))
    gris = ((92, 84, 74), (140, 130, 114), (178, 166, 144))
    fichu = Q.scarf(h, 'laine_fichu', front=56, thick=5.0, knot='menton', seed=5, tails=(0.100, 0.040), folds=8, tris=1700)
    hd = h.head

    def front(v):
        x, y, z = hd.local(v)
        return (y > 30) & (z > 44) & (np.abs(x) < 62)
    Q.hair(h, 'tete', gris, line=[(-120, 150), (30, 120), (48, 32), (80, 40), (100, 42)], thick=5, length=0.050, gap=0.0125, size=0.0095, want=front, hat=fichu, part=2.0, tris=350, ears=False,
           way=lambda p, n: np.array([np.sign(p[0] - 0.002) * 1.0, -0.35, 0.15]), gravity=0.15, sway=0.05)
    h.hands('poing', 'poing', dirt=0.7, spots=0.9, red=0.9, bar=0.0145, bar_left=0.0120)

    robe = h.wear(1.480, 0.300, belt=(0.985, 0.022), neck=E.neckline(-0.050, 0.008), fabric='laine', ease=0.16, stretch=1.04, flare=0.185, m=132, seed=6)
    robe = robe.frayed(0.030, seed=6, zig=0.25)
    manche = h.arm_cloth((0.070, 0.066, 0.062, 0.060, 0.050), 'lin', to=-0.430, ease=0.20, stretch=1.18, seed=2)
    h.garment(robe, 'laine_robe', (900, 2600), 0.965, 'robe', hem=0.012, collar=0.012)
    h.sleeve(manche, 'lin_manche', (750, 600), cuff=0.018)
    h.forearms(420)
    h.legs(feet=False, tris=(0, 420, 0), dirt=0.8)
    C.shoe(h, 'bois_sabot', 'sabot', 0.105, (900, 0), width=1.02)
    bag = L.Kitbag()                                                        # paille dans les sabots
    rnd = np.random.default_rng(4)
    for k in range(34):
        a = k / 34 * math.tau + rnd.normal(0, 0.06)
        p = np.array([0.031 * math.sin(a), C.GROUND + 0.100 + 0.006 * rnd.random(), 0.012 - 0.050 * math.cos(a)])
        w = np.array([math.sin(a) * rnd.uniform(0.3, 1.1), rnd.uniform(0.4, 1.0), -math.cos(a) * rnd.uniform(0.3, 1.1)])
        w /= np.linalg.norm(w)
        L.tube(bag, 'paille', [p - w * 0.012, p + w * 0.014, p + w * rnd.uniform(0.022, 0.042) - [0, 0.006, 0]], [0.0020, 0.0017, 0.0010], 3)
    h.add('pied_d', bag, 'paille')

    env = h.envelope([robe])
    tablier = D.apron(h, env, 0.990, 0.400, 0.72, seed=9, flare=0.13, m=60)
    D.sheet(h, tablier.frayed(0.02, seed=3, zig=0.3) if tablier.closed else tablier, 'lin_tablier', 'bas', 900, 'tablier', hem=0.012)
    env = h.envelope([robe, tablier])
    h.belt(env, 0.985, 0.030, 'lin_lien', thick=0.004)
    chale = D.shawl(h, env, top=1.505, low=0.985, neck=0.46, cross=0.60, side=0.44, back=1.0, front=0.90, seed=8, pinned=1.080)
    D.sheet(h, chale, 'laine_chale', 'torse', 2400, 'chale', hem=0.012, thick=0.004, halves=True)
    D.fringe(h, 'torse', 'brin_chale', chale, 0.050, gap=2, r=0.0017, seed=4, cols=(26, 108))
    h.tuck(robe)

    # le fagot et ses cordes
    env = h.envelope([robe, chale])
    bag = L.Kitbag()
    center, axis = np.array([0.0, 1.215, 0.262]), L.unit([1.0, 0.16, 0.02])
    a, u, w = O.faggot(bag, ['ecorce', 'ecorce', 'bouleau'], None, center, axis, 40, 0.84, 0.112, seed=5, sides=6, flat=0.92, cut='bois_coupe')
    for t in (-0.20, 0.19):
        O.loop_rope(bag, 'corde', center + a * t, a, 0.116, 0.0062, 3, flat=0.95)
    h.add('torse', bag, 'fagot', 50)
    bag = L.Kitbag()
    for s in (-1, 1):
        x = s * 0.135
        pts = [center + a * (s * 0.19) + u * 0.100 + [0, 0, -0.03], (x, 1.475, 0.075)]
        way = [env.top(x, 0.02), env.top(x * 0.98, -0.055), env.front(x * 0.90, 1.330), env.front(x * 0.98, 1.210), env.around(1.105, s * 1.15), env.around(1.075, s * 2.0)]
        nor = [env.normal([q])[0] for q in way]
        pts += [q + n * 0.007 for q, n in zip(way, nor)] + [center + a * (s * 0.19) - u * 0.085 + [0, 0, -0.055]]
        K.rope(bag, 'corde', pts, 0.0078, 34, 6)
    h.add('torse', bag, 'bretelles')
    # bâton, serpe
    bag = L.Kitbag()
    O.stick(bag, 'ecorce', [(0.004, 0.0, 1.045), (-0.008, 0.006, 0.60), (0.006, -0.004, 0.28), (0.0, 0.0, 0.0), (0.004, 0.006, -0.10), (0.020, 0.012, -0.165)], 0.0135, 0.0165, 7, 7, seed=8)
    O.stick(bag, 'ecorce', [(0.0, 0.0, -0.085), (-0.030, 0.0, -0.130), (-0.048, 0.004, -0.185)], 0.0125, 0.0085, 1, 6, seed=9, n=8)
    h.add('objet', bag, 'baton')
    bag = L.Kitbag()
    p = env.around(0.955, 1.42)
    n = np.array([math.sin(1.42), 0, -math.cos(1.42)])
    q = p + n * 0.024
    O.lathe(bag, 'bois_manche', q + [0, 0.055, 0], (0.02, -1, 0.10), [(0.006, 0.0), (0.0135, 0.004), (0.0120, 0.04), (0.0140, 0.085), (0.0105, 0.118)], 8)
    side = np.cross(n, [0, 1.0, 0])
    c0 = q + np.array([0.02, -1, 0.10]) * 0.058
    blade = [c0, c0 + [0, -0.045, 0.002], c0 - side * 0.006 + [0, -0.110, 0], c0 - side * 0.040 + [0, -0.158, 0], c0 - side * 0.082 + [0, -0.150, 0]]
    K.lame(bag, 'metal_serpe', np.array(blade), np.array([0.013, 0.017, 0.021, 0.018, 0.003]), n, keel=0.16)
    h.add('bas', bag, 'serpe', 40)

    prune, mousse, creme = (88, 62, 58), (74, 80, 60), (146, 126, 94)
    s = {k: robe.spot(*v) for k, v in {'a': (0.50, 1.25), 'b': (0.62, -1.35), 'c': (0.46, 2.6), 'd': (0.72, -2.7), 'e': (0.40, -0.95), 't': (0.55, 1.9)}.items()}

    def robe_(t):
        c, hh = Mt.cloth(t, prune, (66, 50, 52), 'serge', 0.0032, dirt=0.95, dirt_at=Mt.low(0.29, 0.62), wear=0.85, seed=31)
        for key, ds, dv, col, tr, sd in (('a', 0.13, 0.11, (112, 88, 60), 0.1, 1), ('b', 0.11, 0.13, (84, 82, 76), -0.12, 2), ('c', 0.16, 0.13, (96, 84, 64), 0.06, 3), ('d', 0.10, 0.10, (84, 82, 76), 0.2, 4), ('e', 0.09, 0.09, (124, 74, 56), 0.0, 5)):
            c, hh = Mt.patch(t, c, hh, *s[key], ds, dv, col, sd, turn=tr, wide=robe.wide, thread=(184, 170, 138))
        return Mt.tear(t, c, hh, *s['t'], 0.018, 5, wide=robe.wide, under=(48, 36, 34))
    h.recipes['laine_robe'] = robe_
    h.recipes['lin_manche'] = lambda t: Mt.cloth(t, (140, 126, 104), None, 'toile', 0.0026, dirt=0.6, wear=0.7, seed=32)
    tart = Mt.tartan(mousse, [(0.0, 0.16, (44, 50, 42), 1.0), (0.5, 0.10, (112, 96, 62), 0.8), (0.27, 0.035, (150, 134, 100), 0.7)], 0.095)
    trous = [chale.spot(1.22, 2.6), chale.spot(1.12, 3.4), chale.spot(1.30, -2.5)]

    def chale_(t):
        c, hh = Mt.cloth(t, mousse, (52, 58, 46), 'serge', 0.0036, pattern=tart, wear=0.8, dirt=0.4, melange=0.8, seed=33)
        for k, (a_, b_) in enumerate(trous):
            c, hh = Mt.tear(t, c, hh, a_, b_, 0.013 + 0.004 * k, 11 + k, under=(56, 42, 40), edge=(128, 122, 92))
        return c, hh
    h.recipes['laine_chale'] = chale_
    h.swatches['brin_chale'] = T.Swatch(lambda t: M.cord(t, (54, 56, 42), (122, 116, 84), K.CORD, seed=7), 0.1634, math.tau * K.CORD, 0.8, wrap=True, lie='across')

    def fichu_(t):
        pat = Mt.several(Mt.stripes((104, 62, 50), 0.044, 0.10), Mt.stripes((104, 62, 50), 0.044, 0.05, phase=0.14), Mt.stripes((78, 84, 82), 0.044, 0.09, 'S'))
        return Mt.cloth(t, creme, (120, 104, 80), 'toile', 0.0026, pattern=pat, wear=0.7, dirt=0.45, seed=34)
    coords = Q.cloth_coords(hd)
    h.recipes['laine_fichu'] = lambda t: fichu_(Q.with_coords(t, *coords(t)))
    st = [tablier.spot(*v) for v in ((0.62, 0.35), (0.50, -0.30))]

    def tablier_(t):
        c, hh = Mt.cloth(t, (126, 118, 102), (104, 98, 86), 'toile', 0.0028, dirt=0.9, dirt_at=lambda P: L.step(0.80, 0.45, P[:, 1]) * 0.7 + 0.12, wear=0.8, seed=35)
        c, hh = Mt.patch(t, c, hh, *st[0], 0.10, 0.09, (96, 84, 64), 6, turn=0.1, thread=(190, 178, 148))
        return Mt.tear(t, c, hh, *st[1], 0.014, 9, under=(58, 42, 40))
    h.recipes['lin_tablier'] = tablier_
    h.recipes['lin_lien'] = lambda t: Mt.cloth(t, (118, 108, 92), None, 'toile', 0.0026, dirt=0.4, seed=36)
    h.recipes['bois_sabot'] = lambda t: _sabot(t)
    h.swatches['paille'] = T.Swatch(M.flat_tile((140, 108, 58), (214, 184, 118), 3, 5.0, 14.0), 0.04, 0.012, 1.0, unit=True)
    h.swatches['ecorce'] = T.Swatch(lambda t: M.bark(t, (66, 52, 40), (122, 100, 78), seed=5, across=150, along_=14, deep=0.6, lichen=(128, 134, 110)), 0.55, 0.075, 1.0, wrap=True)
    h.swatches['bouleau'] = T.Swatch(lambda t: O.birch(t, 6), 0.55, 0.075, 1.0, wrap=True)
    h.swatches['bois_coupe'] = T.Swatch(lambda t: O.rings(t, seed=2), 0.018, 0.075, 1.2, wrap=True)
    h.recipes['bois_manche'] = lambda t: M.timber(t, (86, 58, 36), (150, 108, 68), 4, axis=1, rings=120, crack=0.6)
    h.recipes['metal_serpe'] = lambda t: M.iron(t, (72, 74, 76), (150, 154, 156), amount=0.45, seed=6)
    h.cord_swatch('corde')
    h.pose.update({'mains': [[-0.138, 1.215, -0.172], [0.430, 1.055, -0.270]], 'coudes': [[-0.75, -0.75, 0.55], [0.55, -0.25, 1.0]], 'arme': [0.03, 0.995, -0.07], 'poing': [0.03, 0.995, -0.07],
                   'chest': [-0.17, 0.03, 0.01], 'hips': [-0.05, 0, 0], 'head': [0.03, 0.05, -0.02]})
    h.finish(out, 'La ramasseuse de fagots', "Elle vit du bois mort : châle de laine troué, robe et tablier rapiécés, sabots bourrés de paille, gros fagot sur le dos.", tete=(0.0, 1.645, -0.02), rayon=0.215)


def _sabot(t):
    c, hh = M.timber(t, (112, 82, 54), (178, 140, 96), 7, axis=2, rings=80, crack=1.0)
    y = t.P[:, 1] - C.GROUND
    mud = L.step(0.050, 0.006, y + 0.024 * Mt.noise(t, 24, 4, 3))
    c = L.mix(c, (92, 78, 58), mud * 0.85)
    inside = (np.hypot(t.P[:, 0], (t.P[:, 2] - 0.012) * 0.72) < 0.036) & (t.N[:, 1] < 0.75) & (y > 0.03)
    return L.mix(c, c * 0.55, inside * 0.6), hh


# --- 1.3 -----------------------------------------------------------------------------

def crete(t, c, h, s0, v0, size, color, wide=None, worn=0.25, seed=0):
    """L'emblème de la haute ville : une montagne enneigée au-dessus de deux vagues, cousu et usé."""
    dv = t.V - v0
    if wide:
        dv = (dv + wide / 2) % wide - wide / 2
    x, y = dv / size, (t.S - s0) / size
    m = np.nonzero((np.abs(x) < 0.62) & (np.abs(y) < 0.62))[0]
    if len(m) == 0:
        return c, h
    x, y = x[m], y[m]
    peak = np.minimum(-0.46 + np.abs(x + 0.10) * 1.30, -0.22 + np.abs(x - 0.24) * 1.15)
    snow = -0.24 + 0.055 * np.sign(np.sin(x * 34)) * np.abs(np.sin(x * 34))
    d = np.maximum(peak - y, y - 0.10)
    d = np.maximum(d, 0.022 - np.abs(y - snow))                              # la ligne de neige
    for k in (0.22, 0.36):
        d = np.minimum(d, np.maximum(np.abs(y - k - 0.035 * np.sin(x * 15 + k * 9)) - 0.030, np.abs(x) - 0.50))
    n = Mt.noise(t, 30, 3, seed + 50)[m]
    ink = L.step(0.012, -0.012, d + 0.03 * n) * (1 - L.step(0.40 - worn, 0.62 - worn, n) * 0.85)
    tw = L.gnoise(np.stack([dv[m] * 900, t.S[m] * 200, 0 * x], 1).astype(F), seed + 51)
    c[m] = L.mix(c[m], np.asarray(color, F) * (0.92 + 0.16 * tw)[:, None], ink * 0.9)
    h[m] = h[m] + 0.0007 * ink
    return c, h


def veteran(draft, out):
    h = B.Habitant('01-pauvre-3', {'muscle': 0.45, 'fat': -0.25, 'shoulders': 18}, {
        'age': 0.62, 'fat': -0.45, 'jaw': 3, 'chin': 1, 'chin_wide': 15, 'brow': 1.3, 'frown': 0.55, 'nose_wide': 1.05, 'crooked': 3.0, 'hump': 2.5, 'mouth': 26, 'smile': -0.35, 'hood': 0.6, 'bag': 0.7,
        'fold': 0.7, 'open_': 0.86, 'squint': 0.15, 'cheekbone': 1.15}, 'clair', 13, draft)
    hd = h.head
    h.visage(red=0.8, dirt=0.4, tired=0.9, beard=0.95, beard_color=(74, 64, 56), brows=(74, 58, 46), brow_grey=0.35, brow_size=1.25,
             scars=[([(-54, 34, 74), (-46, 12, 82), (-38, -18, 86), (-37, -44, 80)], 3.4)], eyes=dict(iris=((104, 120, 118), (58, 72, 74), (120, 108, 78)), red=0.45))
    poivre = ((56, 48, 42), (92, 80, 70), (124, 112, 98))
    tete = Q.hair(h, 'tete', poivre, line=[(-120, -96), (-60, -80), (-10, -36), (18, 10), (48, 60), (72, 84), (100, 92)], thick=8, length=0.085, gap=0.0135, size=0.0092, sway=0.35, curl=0.003, gravity=0.40, free=0.6, tris=900,
           grey=((150, 138, 120), 0.35), seed=9, style='raie', part=12)
    my = hd.mouth[1]
    # longue moustache tombante
    tash = H.cover(hd.field, lambda v: (lambda x, y, z: (np.abs(x) < 34) & (y < my + 22 - np.abs(x) * 0.25) & (y > my + 8 - np.abs(x) * 0.45) & (z > 66))(*hd.local(v)),
                   lambda p, n: np.array([np.sign(p[0]) * (0.85 + abs(p[0]) * 10), -0.75, 0.05]), 0.052, 0.0066, 0.0064, seed=5, lift=(0.0005, 0.0050, 0.0030), gravity=0.40, steps=7, profile=(0.45, 0.95, 1.0, 0.8, 0.16))
    h.hair('moustache', None, tash, poivre, 0, rows=6, grey=((150, 138, 120), 0.35))
    # bandeau de cuir sur l'œil gauche
    ex = hd.eye_shape['ex']
    k = hd.scale / 1000
    patch = hd.field.copy()
    patch.d = patch.d + F(0.003)
    patch.ell(hd.at(-ex - 1, -1, 79), np.array([24.0, 20.0, 15.0]) * k, 0.0015)
    patch.ell(hd.at(-ex - 2, 9, 77), np.array([25.0, 13.0, 15.0]) * k, 0.0015)
    chevelure = tete.copy()
    chevelure.d = np.minimum(chevelure.d, patch.d)
    Q.put(h, patch, 'cache_oeil', 'cuir_bandeau', 240)
    Q.headband(h, chevelure, 'cuir_lien', [(-ex - 4, 12, 88), (74, 44, 6), (0, 6, -96)], 0.0105)
    h.hands('poing', 'tient', dirt=0.6, red=0.8, bar=0.0160, bar_left=0.010)

    # gambison (manches, col, bas), puis surcot aux armes de la ville
    gamb = h.wear(1.500, 0.545, belt=(0.955, 0.022), neck=E.neckline(-0.030, 0.012), fabric='drap', ease=0.10, stretch=1.02, flare=0.075, seed=3)
    env = h.envelope([gamb])
    surcot = h.wear(1.486, 0.640, belt=(0.955, 0.022), over=env, neck=E.neckline(-0.050, 0.004, point=0.02), fabric='lin', ease=0.12, stretch=1.05, flare=0.060, seed=5, lift=0.007)
    surcot = surcot.frayed(0.085, seed=4, zig=0.35, freq=12)
    h.garment(gamb, 'drap_gambison', (0, 1500), name='gambison', hem=0.012, collar=0.016, show=0.80)
    h.garment(surcot, 'lin_surcot', (2300, 1700), 0.945, 'surcot', hem=0.005, collar=0.010)
    h.tuck(gamb)
    manche = h.arm_cloth((0.078, 0.074, 0.068, 0.062, 0.046), 'drap', to=-0.445, ease=0.08, stretch=1.08, seed=4)
    h.sleeve(manche, 'drap_manche', (900, 700), cuff=0.014)
    h.forearms(380)
    braie = h.leg_cloth((0.094, 0.090, 0.082, 0.076, 0.068), 'laine', to=-0.640, ease=0.12, stretch=1.10)
    h.trousers(braie, 'laine_braie', (600, 550), cuff=0.0)
    f = C.shoe(h, 'cuir_botte', 'botte', 0.250, (900, 620), loose=0.006, cuff=0.030)
    bag = L.Kitbag()                                                        # semelle ficelée
    for z in (-0.105, -0.075):
        ring = []
        for a in np.linspace(0, math.tau, 26, endpoint=False):
            q = f.cast((0.12 * math.cos(a), C.GROUND + 0.030 + 0.10 * math.sin(a), z + 0.02 * math.sin(a)), (-math.cos(a), -math.sin(a) * 0.83, 0))
            if q is not None:
                ring.append(q)
        K.closed_tube(bag, 'corde', K.smooth_line(np.array(ring), 2, True), 0.0030, 5, None, ref=K.CORD)
    h.add('pied_d', bag, 'ficelle')

    # jambe de bois, à gauche : coupe de cuir sanglée sous le genou, pilon tourné, bout ferré
    h.absent.add('pied_g')
    bag = L.Kitbag()
    O.lathe(bag, 'cuir_coupe', (0, 0.022, -0.002), (0, -1, 0.05), [(0.086, 0.0), (0.091, 0.004), (0.090, 0.050), (0.079, 0.100), (0.060, 0.140), (0.046, 0.160), (0.030, 0.168)], 16)
    O.lathe(bag, 'bois_pilon', (0, -0.135, 0.006), (0, -1, 0.02), [(0.044, 0.0), (0.045, 0.012), (0.036, 0.022), (0.030, 0.034), (0.034, 0.046), (0.030, 0.058), (0.0265, 0.120), (0.0245, 0.190), (0.0240, 0.228)], 12, s0=0.2)
    O.lathe(bag, 'metal_fer', (0, -0.350, 0.0105), (0, -1, 0.02), [(0.0255, 0.0), (0.0275, 0.003), (0.0275, 0.030), (0.0300, 0.034), (0.0300, 0.058), (0.0270, 0.0615), (0.004, 0.0618)], 12)
    cone = L.Field(L.ticks(-0.10, 0.10, 0.004), L.ticks(-0.16, 0.05, 0.004), L.ticks(-0.10, 0.11, 0.004))
    cone.path([(0, 0.03, -0.002), (0, -0.06, 0.003), (0, -0.14, 0.008)], [0.091, 0.089, 0.052], 0.002, 10)
    for y in (-0.018, -0.070):
        ring = K.ring(cone, y, 26, center=(0.0, 0.005))
        K.strap(bag, 'cuir_lien', cone, ring, 0.018, 0.0035, 0.001, 26, closed=True, smooth=2)
        p = cone.around(y, 0.25, (0.0, 0.005))
        K.buckle(bag, 'metal_boucle', p + cone.normal([p])[0] * 0.004, cone.normal([p])[0], (0, 1, 0), 0.020, 0.024, 0.0022)
    h.pieces['tibia_g'] = bag.objects('jambe_bois', 45)

    env = h.envelope([gamb, surcot])
    h.belt(env, 0.955, 0.042, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.02})
    bag = L.Kitbag()                                                        # médaille
    p = env.front(-0.105, 1.285)
    n = env.normal([p])[0].astype(float)
    Q.tail(bag, 'lin_ruban', [p + n * 0.004 + [0, 0.026, 0], p + n * 0.005, p + n * 0.006 - [0, 0.030, 0]], [0.022, 0.022, 0.018], n, rows=4)
    K.disc(bag, 'metal_medaille', p + n * 0.008 - [0, 0.046, 0], n, (0, 1, 0), 0.0185, 0.16, 14, 0.005)
    h.add('torse', bag, 'medaille')
    # couverture roulée dans le dos
    roll = L.Field(L.ticks(-0.30, 0.30, 0.004), L.ticks(0.90, 1.16, 0.004), L.ticks(0.02, 0.34, 0.004))
    c = np.array([0.0, 1.030, 0.190])
    roll.path([c + [-0.235, 0.012, 0.0], c + [0, -0.006, 0.006], c + [0.235, 0.010, 0.0]], [0.070, 0.074, 0.070], 0.004, 20)

    def tour(P, N):
        a = np.arctan2(P[:, 1] - c[1], P[:, 2] - c[2])
        r = np.hypot(P[:, 1] - c[1], P[:, 2] - c[2])
        end = L.step(0.222, 0.232, np.abs(P[:, 0]))
        spiral = np.abs(((r / 0.017 - a / math.tau) % 1) - 0.5) * 2
        out_ = -0.006 * L.step(0.35, 0.0, spiral) * end
        for x in (-0.125, 0.125):
            out_ = out_ - 0.011 * np.exp(-(((P[:, 0] - x) / 0.016) ** 2))
        return (out_ + 0.0022 * L.fbm(P * np.array([0.5, 1, 1], F), 30, 3, 4)).astype(F)
    roll.push(tour)
    h.pieces['torse'].append(roll.object('couverture', 'laine_couverture', 900))
    bag = L.Kitbag()
    for x in (-0.125, 0.125):
        ring = [q for q in (roll.cast(c + [x, 0.2 * math.sin(a), 0.2 * math.cos(a)], (0, -math.sin(a), -math.cos(a))) for a in np.linspace(0, math.tau, 26, endpoint=False)) if q is not None]
        K.strap(bag, 'cuir_lien', roll, np.array(ring), 0.017, 0.0035, 0.001, 28, closed=True, smooth=2)
    for s in (-1, 1):                                                       # bretelles
        x = s * 0.125
        top = [env.back(x, 1.12), env.back(x, 1.30), env.top(x, 0.03), env.top(x, -0.04), env.front(x, 1.34), env.front(x * 1.05, 1.20), env.around(1.06, s * 1.1), env.around(1.02, s * 1.9)]
        top = [q for q in top if q is not None]
        K.strap(bag, 'cuir_lien', env, np.array([c + [x, 0.055, -0.04]] + top + [c + [x, -0.02, -0.06]]), 0.020, 0.0040, 0.0015, 48, smooth=5)
    h.add('torse', bag, 'sangles')

    # béquille (main droite) et casque cabossé tendu (main gauche)
    bag = L.Kitbag()
    q = -0.056                                                              # la poignée dépasse devant le fût
    O.stick(bag, 'bois_bequille', [(0, q, 0.905), (0.003, q + 0.002, 0.5), (0, q, 0.0), (0, q, -0.31)], 0.0150, 0.0175, 3, 8, seed=4)
    O.stick(bag, 'bois_bequille', [(0, q - 0.026, 0.004), (0, 0, 0.0), (0, 0.060, -0.004)], 0.0140, 0.0140, 0, 8, seed=6, n=8)
    O.stick(bag, 'bois_bequille', [(-0.004, q - 0.095, -0.330), (0, q - 0.05, -0.318), (0, q, -0.314), (0, q + 0.05, -0.318), (0.004, q + 0.095, -0.332)], 0.016, 0.016, 0, 8, seed=5, n=10)
    pad = L.Field(L.ticks(-0.05, 0.05, 0.003), L.ticks(q - 0.13, q + 0.13, 0.003), L.ticks(-0.39, -0.27, 0.003))
    pad.path([(0, q - 0.092, -0.338), (0, q, -0.324), (0, q + 0.092, -0.340)], [0.023, 0.026, 0.023], 0.002, 14)
    pad.push(lambda P, N: 0.0035 * (np.abs(((P[:, 1] / 0.030 + 0.3 * np.sin(np.arctan2(P[:, 0], P[:, 2] + 0.33))) % 1) - 0.5) - 0.25).astype(F))
    h.pieces.setdefault('objet', []).append(pad.object('bourrelet', 'lin_bourrelet', 420))
    O.lathe(bag, 'metal_fer', (0, q, 0.862), (0, 0, 1), [(0.0175, 0.0), (0.0190, 0.002), (0.0185, 0.040), (0.0120, 0.050), (0.0005, 0.051)], 9)
    h.add('objet', bag, 'bequille')
    bag = L.Kitbag()
    _casque(bag, (0.004, -0.118, 0.020), (0, 0, -1), 0.150)
    for k, (x, y) in enumerate(((0.020, -0.100), (-0.030, -0.128), (0.012, -0.150), (-0.010, -0.090))):
        K.dome(bag, 'metal_sou', (x, y, 0.0475 - 0.001 * k), (0.12 * (k - 1), 0.1, -1), 0.0110, 0.18, 9, 1)
    h.add('objet_g', bag, 'casque', 45)

    bleu, ocre = (80, 84, 86), (126, 108, 80)
    s0, v0 = surcot.spot(1.205, 0.0)
    s = {k: surcot.spot(*v) for k, v in {'a': (0.80, 0.9), 'b': (1.02, -0.9), 'c': (1.15, 2.5), 'd': (0.78, -2.2), 't': (1.06, 0.75), 't2': (0.84, -0.45), 't3': (1.28, -2.4), 's': (1.10, -0.35)}.items()}

    def surcot_(t):
        w = surcot.wide
        c, hh = Mt.cloth(t, bleu, (62, 68, 74), 'toile', 0.0026, dirt=0.85, dirt_at=Mt.low(0.60, 0.95), wear=0.9, fade=0.8, seed=41)
        half = (t.V - v0 + w / 2) % w - w / 2
        c, hh = crete(t, c, hh, s0, v0, 0.230, (172, 160, 132), w, 0.20, 3)
        for key, ds, dv, col, tr, sd in (('a', 0.11, 0.10, ocre, 0.12, 1), ('b', 0.09, 0.11, (92, 80, 64), -0.1, 2), ('c', 0.14, 0.12, (92, 80, 64), 0.05, 3), ('d', 0.10, 0.09, ocre, -0.2, 4)):
            c, hh = Mt.patch(t, c, hh, *s[key], ds, dv, col, sd, turn=tr, wide=w, thread=(190, 180, 152))
        for k, key in enumerate(('t', 't2', 't3')):
            c, hh = Mt.tear(t, c, hh, *s[key], 0.017 + 0.003 * k, 21 + k, wide=w, under=(112, 96, 70), edge=(132, 142, 150))
        n = Mt.noise(t, 9, 3, 77)
        spot = L.step(0.05, 0.02, np.hypot((half - (s['s'][1] - v0)), (t.S - s['s'][0]) * 0.8) + 0.02 * n)
        return L.mix(c, (70, 44, 38), spot * 0.55), hh                      # vieille tache
    h.recipes['lin_surcot'] = surcot_
    h.recipes['drap_gambison'] = lambda t: Mt.quilt(t, ocre, 0.042, 42, dirt=0.8, dirt_at=Mt.low(0.54, 0.80), wear=0.8)

    def manche_(t):
        c, hh = Mt.quilt(t, ocre, 0.038, 43, dirt=0.5, wear=0.85)
        a_, b_ = manche.spot(-0.262, math.pi, (0, 0.02))
        c, hh = Mt.patch(t, c, hh, a_, b_, 0.11, 0.10, (98, 72, 50), 8, wide=manche.wide, turn=0.05, thread=(190, 178, 148))
        a_, b_ = manche.spot(-0.12, 0.6)
        return Mt.tear(t, c, hh, a_, b_, 0.015, 33, wide=manche.wide, under=(200, 190, 166), edge=(168, 152, 120))
    h.recipes['drap_manche'] = manche_
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (76, 66, 56), (58, 52, 48), 'serge', 0.0030, dirt=0.8, dirt_at=lambda P: np.full(len(P), 0.42, F), wear=0.8, seed=44)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (50, 36, 26), (98, 70, 46), 3, mud=0.8, ground=C.GROUND)
    h.recipes['cuir_coupe'] = lambda t: M.leather(t, (64, 42, 28), (116, 80, 52), seed=5)
    h.recipes['cuir_ceinture'] = lambda t: M.leather(t, (54, 36, 25), (100, 70, 46), 0.042, seed=6)
    h.recipes['cuir_lien'] = lambda t: M.leather(t, (58, 40, 28), (108, 76, 50), seed=7)
    h.recipes['cuir_bandeau'] = lambda t: M.leather(t, (34, 26, 22), (70, 52, 42), seed=8)
    h.recipes['bois_pilon'] = lambda t: M.timber(t, (92, 62, 38), (160, 118, 76), 6, axis=1, rings=110, crack=0.7)
    h.recipes['bois_bequille'] = lambda t: M.timber(t, (78, 56, 38), (140, 106, 72), 9, axis=2, rings=120, crack=0.7)
    h.recipes['lin_bourrelet'] = lambda t: Mt.cloth(t, (118, 106, 86), None, 'toile', 0.0026, dirt=0.7, seed=45)
    h.recipes['lin_ruban'] = lambda t: Mt.cloth(t, (124, 56, 46), None, 'toile', 0.0018, wear=0.8, seed=46)

    def couverture_(t):
        x = t.P[:, 0]
        c, hh = Mt.cloth(t, (104, 100, 90), (84, 82, 76), 'serge', 0.0040, wear=0.7, dirt=0.4, nap=0.5, seed=47)
        for x0 in (-0.19, 0.19):
            c = L.mix(c, (104, 60, 50), L.step(0.013, 0.010, np.abs(x - x0)) * 0.8)
            c = L.mix(c, (60, 70, 80), L.step(0.004, 0.0025, np.abs(np.abs(x - x0) - 0.020)) * 0.8)
        return c, hh
    h.recipes['laine_couverture'] = couverture_
    h.recipes['metal_boucle'] = lambda t: M.iron(t, (76, 74, 70), (150, 146, 138), amount=0.4, seed=5)
    h.recipes['metal_fer'] = lambda t: M.iron(t, (70, 66, 62), (140, 132, 124), rust=(94, 60, 40), amount=0.6, seed=6)
    h.recipes['metal_medaille'] = lambda t: Mt.metal(t, (96, 72, 40), (192, 152, 84), 7)
    h.recipes['metal_sou'] = lambda t: Mt.metal(t, (84, 62, 40), (170, 128, 78), 4)
    h.recipes['metal_casque'] = lambda t: M.iron(t, (78, 74, 70), (152, 144, 134), rust=(94, 60, 40), amount=0.50, seed=8)
    h.cord_swatch('corde')
    h.pose.update({'mains': [[-0.190, 1.090, -0.300], [0.302, 0.900, -0.125]], 'coudes': [[-0.60, -0.35, 1.0], [1.0, -0.10, 0.30]], 'arme': [-0.10, 0.985, 0.11], 'poing': [0.0, 0.10, -0.99], 'arme_haut': [0, 0, -1],
                   'chest': [-0.05, 0.04, -0.05], 'head': [0.0, -0.08, 0.05], 'pieds': [[-0.150, 0, -0.03], [0.150, 0, 0.05]], 'pointes': [[0, 0.05, 0], [0, -0.26, 0]]})
    h.finish(out, 'Le vétéran oublié', "Il a gardé la haute ville : surcot délavé sur gambison crevé, jambe de bois, béquille, œil bandé, casque cabossé pour les sous.", tete=(0.0, 1.650, -0.02), rayon=0.21)


def _casque(bag, at, axis, r):
    """Chapeau de fer retourné, cabossé : dehors, bord, dedans."""
    dent = lambda t, k: 1 + 0.02 * np.sin(3 * t + 1) - (0.10 * np.exp(-(((t - 2.0) / 0.35) ** 2)) if 2 <= k <= 6 else 0) + (0.05 * np.exp(-(((t - 4.4) / 0.3) ** 2)) if k in (7, 8, 9) else 0)
    prof = [(0.006, -0.088), (0.040, -0.084), (0.066, -0.066), (0.082, -0.040), (0.090, -0.010), (0.093, 0.006), (0.120, 0.017), (r, 0.022), (r + 0.002, 0.025), (r - 0.002, 0.0265),
            (0.120, 0.0215), (0.0905, 0.0095), (0.087, -0.008), (0.078, -0.038), (0.060, -0.062), (0.036, -0.079), (0.005, -0.082)]
    O.lathe(bag, 'metal_casque', at, axis, prof, 24, wobble=dent)


if __name__ == '__main__':
    B.main(1, 'pauvre', {1: pecheur, 2: fagots, 3: veteran})
