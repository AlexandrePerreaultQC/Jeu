"""Les poissons de la vie ambiante (136) : corps d'écailles, ouïes, bouche, nageoires à rayons, et la queue à part, qui bat
autour de son pédoncule. Bâtis à la taille 1, comme src/view/wildlife_view.gd : nez en z -0,5, queue vers +0,52.
"""
import math

import numpy as np

import commun as C
import oiseau as O
from commun import At, F, L, M, T, vol
from oiseau import Livree, simple

PEDONCULE = (0.0, 0.0, 0.300)                                        # où la queue tourne


def bruit(P, freq, seed=3):
    return np.clip(0.5 + 0.9 * L.fbm(P, freq, 3, seed), 0, 1)


# --- Trois poissons -------------------------------------------------------------------------------------------------------------
# body : (z, y, demi-largeur, dessus, dessous) ; dos, anale, … : (z début, z fin, hauteurs, penchant) ; dents : pointes des rayons.

def perche(s):
    olive, back, belly, black, rust = (74, 68, 40), (40, 39, 28), (122, 112, 84), (25, 24, 20), (112, 48, 28)

    def fond(q):
        P = q.P
        n = L.fbm(P, 9, 2, 3)
        c = L.mix(olive, back, L.step(.030, .085, P[:, 1] + .02 * n))
        c = L.mix(c, belly, L.step(-.025, -.075, P[:, 1] + .02 * n))
        w = np.abs(((P[:, 2] + .06 * P[:, 1] + .018 * n) * 8.2 + .35) % 1 - .5) * 2
        bars = L.step(.62, .40, w) * L.step(-.085, -.020, P[:, 1]) * L.step(-.32, -.28, P[:, 2])
        c = L.mix(c, black, bars * .85)
        return L.mix(c, rust, L.step(-.055, -.095, P[:, 1]) * L.step(-.30, -.10, P[:, 2]) * .45)
    return dict(
        titre='La perche des tourbières', texte='perche sombre à barres noires, dos hérissé de piquants',
        body=[(-.500, -.012, .009, .012, .012), (-.462, -.010, .028, .028, .028), (-.395, -.002, .049, .056, .052), (-.290, .006, .068, .094, .084), (-.130, .008, .080, .122, .106), (.030, .006, .074, .114, .100), (.160, .003, .050, .074, .068), (.260, .001, .030, .048, .046), (.330, 0, .016, .036, .036)],
        livree=Livree(fond, simple(.70, 1.18, rim=((34, 32, 24), .82, .55)), [olive]), ecaille=.029, tris=1100, oeil=((150, 110, 38), (104, 70, 22), .46), paupiere=(40, 36, 26), taches=.52, regard=(.030, -.402, .0205),
        dos=[(-.215, .045, (.052, .086, .094, .088, .070, .042), .55, True), (.060, .205, (.046, .062, .054, .036, .012), .75, False)], anale=[(.075, .185, (.056, .064, .044, .026), .70, True)],
        ventrales=((.030, -.092, -.150), (.030, -.105, -.100), .098, (.32, -.62, 1.0)), pectorales=((-.215, -.030), .112, (.80, -.30, 1.0), .060), caudale=dict(fourche=.24, creux=.90, haut=.128, long=.205, rayons=9, dents=.08),
        toiles=dict(dos=((36, 34, 26), (66, 60, 38), (84, 78, 52), (24, 22, 18)), bas=((74, 32, 22), (118, 50, 28), (136, 72, 42), (82, 34, 22)), queue=((52, 40, 26), (104, 50, 28), (126, 70, 42), (60, 32, 22))), epines=((112, 104, 84), (58, 52, 40)))


def carpe(s):
    gold, red, white, dark = (164, 88, 24), (128, 40, 22), (144, 138, 126), (92, 44, 18)

    def fond(q):
        P = q.P
        n = L.fbm(P, 5.2, 2, 11)
        c = L.mix(gold, red, L.step(.0, .35, L.fbm(P, 6.0, 2, 4) + P[:, 1] * 3.0))
        c = L.mix(c, white, L.step(.10, .16, n + .25 * np.abs(P[:, 2] + .05) - P[:, 1] * .8))
        c = L.mix(c, (170, 122, 58), L.step(-.030, -.100, P[:, 1]) * .8)
        return L.mix(c, red, L.step(.028, .046, P[:, 1]) * L.step(-.330, -.355, P[:, 2]))
    return dict(
        titre="La carpe d'or", texte="carpe dorée tachée de blanc et de rouge, grandes nageoires en voile",
        body=[(-.500, -.030, .012, .014, .014), (-.462, -.024, .034, .034, .030), (-.395, -.010, .056, .064, .054), (-.290, .000, .078, .104, .088), (-.130, .002, .092, .134, .118), (.030, .002, .084, .124, .110), (.160, .002, .058, .082, .076), (.260, .001, .034, .052, .050), (.330, 0, .018, .040, .040)],
        livree=Livree(fond, simple(.80, 1.12, rim=((86, 38, 16), .84, .62)), [gold]), ecaille=.050, tris=1100, oeil=((158, 122, 52), (112, 74, 26), .46), paupiere=(116, 66, 28), regard=(.012, -.405, .0190),
        dos=[(-.165, .165, (.050, .112, .116, .098, .076, .050, .022), .95, False)], anale=[(.095, .190, (.060, .098, .080, .030), 1.15, False)],
        ventrales=((.034, -.104, -.110), (.034, -.112, -.055), .128, (.34, -.72, 1.0)), pectorales=((-.225, -.052), .140, (.85, -.36, 1.0), .072), caudale=dict(fourche=.55, creux=1.25, haut=.168, long=.235, rayons=11, dents=0, voile=.030), barbillons=((150, 92, 40), (108, 60, 24)),
        toiles=dict(dos=((128, 48, 22), (170, 96, 36), (158, 148, 128), (150, 62, 26)), bas=((140, 58, 24), (168, 100, 40), (156, 148, 130), (140, 60, 26)), queue=((134, 50, 22), (170, 94, 36), (156, 148, 130), (150, 60, 26))))


def maquereau(s):
    back, deep, silver, belly, ink = (32, 66, 66), (24, 44, 52), (118, 124, 126), (142, 142, 138), (18, 24, 28)

    def fond(q):
        P = q.here
        z, y = P[:, 2], P[:, 1]
        n = L.fbm(P, 11, 2, 5)
        c = L.mix(silver, belly, L.step(-.030, -.070, y))
        c = L.mix(c, (132, 118, 108), L.step(.030, .0, np.abs(y + .030)) * .35)                  # un reflet rosé au milieu du flanc
        up = L.step(.004, .026, y + .010 * n)
        c = L.mix(c, L.mix(back, deep, L.step(.045, .085, y)), up)
        wave = np.abs(((z + .030 * np.sin(y * 74) + .012 * n) * 21) % 1 - .5) * 2
        return L.mix(c, ink, L.step(.56, .36, wave) * L.step(-.002, .016, y + .014 * n) * L.step(-.36, -.31, z) * .92)
    return dict(
        titre='Le maquereau des hauts-fonds', texte='maquereau fuselé, dos vert à vagues noires, ventre de nacre',
        body=[(-.500, -.004, .008, .009, .010), (-.455, -.002, .024, .026, .028), (-.385, .000, .041, .046, .050), (-.280, .002, .057, .068, .072), (-.130, .002, .067, .082, .088), (.030, .002, .062, .076, .080), (.160, .001, .042, .050, .052), (.260, .000, .021, .024, .025), (.330, 0, .012, .015, .015)],
        livree=Livree(fond, simple(.90, 1.06), [silver]), ecaille=.024, lisse=True, visage=.70, tris=950, oeil=((142, 138, 116), (92, 92, 80), .50), paupiere=(52, 62, 62), regard=(.008, -.410, .0190),
        dos=[(-.170, -.055, (.058, .070, .046, .020), .55, True), (.060, .125, (.044, .040, .022, .008), .95, False)], anale=[(.070, .135, (.042, .038, .020, .006), .95, False)], pinnules=(.150, .285, 5),
        ventrales=((.020, -.076, -.150), (.020, -.080, -.120), .058, (.26, -.50, 1.0)), pectorales=((-.215, .000), .088, (.72, .02, 1.0), .034), caudale=dict(fourche=.72, creux=1.75, haut=.140, long=.215, rayons=10, dents=0),
        toiles=dict(dos=((40, 50, 54), (78, 88, 90), (54, 62, 66), (34, 42, 46)), bas=((92, 94, 92), (124, 124, 120), (134, 132, 126), (96, 96, 92)), queue=((34, 46, 50), (56, 66, 68), (32, 40, 44), (30, 38, 42))))


FISH = {'1': perche, '2': carpe, '3': maquereau}


# --- Fabrication ------------------------------------------------------------------------------------------------------------------

def nageoire(bag, mat, feet, tips, thick=.0022, normal=(1, 0, 0), cols=4, bow=0.0, flat=.4):
    """Une nageoire à deux faces, du pied (feet) au bord (tips), une rangée par rayon ; bow : elle se creuse."""
    feet, tips = np.asarray(feet, float), np.asarray(tips, float)
    n = L.unit(np.asarray(normal, float))
    t = np.linspace(0, 1, cols)
    G = feet[:, None] + (tips - feet)[:, None] * t[None, :, None] + n * (bow * np.sin(t * math.pi * .5) ** 2 * np.linspace(1, .4, len(feet))[:, None])[..., None]
    voile(bag, mat, G, n * (thick * (1 - (1 - flat) * t))[None, :, None])


def voile(bag, mat, G, h):
    """Une nappe à deux faces : G (rayons, du pied au bout, 3) ; h : sa demi-épaisseur. La tuile a le pied à gauche."""
    n, m = G.shape[:2]
    a = np.linspace(0, 1, n)
    bag.grid(mat, np.concatenate([(G + h).transpose(1, 0, 2), (G - h).transpose(1, 0, 2)[:, ::-1]], 1), np.linspace(0, 1, m), np.concatenate([a, a[::-1], [0]]), closed=True)


def profil(values, n):
    return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(values)), values)


def flanc(f, y, z):
    """Le x de la peau, côté droit, à cette hauteur et cette place."""
    x = np.linspace(0, .13, 131)
    v = f.value(np.stack([x, x * 0 + y, x * 0 + z], 1))
    inside = np.flatnonzero(v < 0)
    return float(x[inside[-1]]) if len(inside) else 0.0


def corps(s):
    B = np.array(s['body'], float)
    f = vol((-.13, .13), (-.18, .18), (-.53, .39), .0040)
    f.loft([(0, y, z) for z, y, *_ in B], B[:, 2], B[:, 3], B[:, 4], .008, 46)
    top = lambda z: np.interp(z, B[:, 0], B[:, 1] + B[:, 3])
    low = lambda z: np.interp(z, B[:, 0], B[:, 1] - B[:, 4])
    ey, ez, er = s['regard']
    ex = flanc(f, ey, ez)
    f.ell((ex * .92, ey, ez), (er * .7, er * 1.5, er * 1.6), .010, both=True)                    # l'orbite
    f.ell((ex + er * .30, ey, ez), (er * .98,) * 3, .002, None, 'cut', both=True)
    my = np.interp(-.49, B[:, 0], B[:, 1])
    k = float(np.clip(np.interp(-.47, B[:, 0], B[:, 2]) / .028, .5, 1.0))                          # la bouche suit la finesse du museau
    lip = [(0, my - .004 * k, -.503), (flanc(f, my - .010 * k, -.478), my - .011 * k, -.478), (flanc(f, my - .026 * k, -.448), my - .027 * k, -.446)]
    f.path([np.array(p) + (0, .007 * k, 0) for p in lip], [.0070 * k, .0066 * k, .0040 * k], .004, 14, both=True)       # lèvres
    f.path([np.array(p) - (0, .008 * k, 0) for p in lip], [.0066 * k, .0062 * k, .0038 * k], .004, 14, both=True)
    f.path(lip, [.0050 * k ** 1.5, .0044 * k ** 1.5, .0026 * k], .002, 14, 'cut', both=True)
    gz = -.262                                                                                   # l'ouïe : une plaque, et la fente derrière
    a, b = top(gz) * .62, low(gz) * .74
    rim = [(y, gz + .040 * (1 - ((y - (a + b) / 2) / ((a - b) / 2)) ** 2)) for y in np.linspace(a, b, 7)]
    line = np.array([(flanc(f, y, z), y, z) for y, z in rim])
    f.path(line - np.array([.001, 0, .010]), [.006, .010, .011, .011, .011, .009, .005], .010, 24, both=True)
    f.path(line + np.array([.004, 0, .003]), [.003, .0062, .0070, .0070, .0070, .0055, .003], .003, 24, 'cut', both=True)
    return f, top, low, np.array(rim), ex


def poisson(folder, name, key, taille, element):
    s = FISH[key[0]](None)
    b = C.Modele(folder, name, {'corps': (0, 0, 0), 'queue': PEDONCULE}, .12)
    f, top, low, rim, ex = corps(s)
    ey, ez, er = s['regard']
    size = s['ecaille']
    guide = C.pelage.Reperes()
    B = np.array(s['body'], float)
    small = np.interp(B[:, 0], [-.30, -.15, .10, .30], [.72, 1.0, .95, .55]) * size
    for up in (0, 1, -1):
        edge = B[:, 3] if up > 0 else B[:, 4]
        guide.ligne([((w if not up else 0), y + up * e * .98, z) for (z, y, w, _, _), e in zip(B, edge)], small, .09, n=12)
    gill = lambda y: np.interp(-y, -rim[:, 0], rim[:, 1])
    bare = lambda P: L.step(.006, -.004, P[:, 2] - gill(P[:, 1]))                                   # la tête, sans écailles
    livree = s['livree']

    def skin(t, c, h):
        P = t.P
        head = bare(P)
        n = L.fbm(P, 42, 3, 8)
        c = c * (1 + head * (.16 * n - .02))[:, None]
        c = c * (1 - s.get('taches', .22) * head * L.step(.02, .30, L.fbm(P, 26, 2, 12)) * L.step(-.035, .0, P[:, 1]))[:, None]
        c = c * (1 - .34 * head * L.step(.012, .0, np.abs(P[:, 2] - (gill(P[:, 1]) - .062 - .25 * np.abs(P[:, 1] - .01)))) * L.step(.10, .05, np.abs(P[:, 1])))[:, None]   # la joue
        cut = L.step(.010, .001, np.abs(P[:, 2] - gill(P[:, 1]) - .004)) * L.step(rim[-1, 0] - .01, rim[-1, 0] + .02, P[:, 1]) * L.step(rim[0, 0] + .01, rim[0, 0] - .02, P[:, 1])
        c = c * (1 - .62 * cut)[:, None]
        nose = np.hypot(P[:, 2] - (ez - er * 2.5), P[:, 1] - (ey + er * .35))
        c = c * (1 - .75 * L.step(.0055, .0035, nose))[:, None]
        side = np.abs(P[:, 1] - (.012 - .10 * (P[:, 2] + .05) ** 2))                               # la ligne du flanc
        return c * (1 - .30 * L.step(.0042, .0018, side) * (1 - head))[:, None], h
    plum = dict(long=1.02, wide=1.20, space=.62, lift=.012 if s.get('lisse') else .034, messy=.03, bend=.02, spread=.05, where=lambda P, N: bare(P) < .5)
    look = dict(barb=.004, deep=.90 if s.get('lisse') else .74, tip=1.06, tones=.04 if s.get('lisse') else .10, shaft=0.0, vane=0.0)
    O.emplumer(b, 'corps', 'corps', f, guide, livree, s['tris'], skin=skin, dense=lambda q: 1.0 + .5 * bare(q), thin=lambda q: 1 - s.get('visage', .45) * bare(q), plum=plum, **look)
    O.oeil(b, 'corps', [((k * (ex + er * .05), ey, ez), (k, .10, -.16)) for k in (1, -1)], er, O.iris(*s['oeil']), lid=s['paupiere'], ring=.20)

    # nageoires
    bag = L.Kitbag()
    for k, tile in s['toiles'].items():
        b.swatches['voile_' + k] = T.Swatch(M.fin_tile(*tile, 7 + len(k), {'dos': 9, 'bas': 7, 'queue': 11}[k]), .20, .11, .85, unit=True)
    if s.get('epines'):
        b.recipes['epine'] = At.corne(*s['epines'])
    for sign, edge, group, mat in ((1, top, s['dos'], 'voile_dos'), (-1, low, s['anale'], 'voile_bas')):
        for z0, z1, high, lean, spiny in group:
            n = 11 if spiny else 9
            z = np.linspace(z0, z1, n)
            h = profil(high, n)
            feet = np.stack([z * 0, edge(z) - sign * .012, z], 1)
            tips = feet + np.stack([z * 0, sign * (h + .012), h * lean * np.linspace(.75, 1.25, n)], 1)
            web = tips.copy()
            if spiny:                                                                              # la toile se creuse entre deux piquants
                web[1::2] = feet[1::2] + (tips[1::2] - feet[1::2]) * .74
            nageoire(bag, mat, feet, web, bow=0)
            if spiny and s.get('epines'):
                for i in range(0, n, 2):
                    d = tips[i] - feet[i]
                    C.tige(bag, 'epine', [feet[i], feet[i] + d * .6, tips[i] + d * .16], [.0052, .0036, .0008], 5)
    if s.get('pinnules'):
        z0, z1, n = s['pinnules']
        for z in np.linspace(z0, z1, n):
            for sign, edge in ((1, top), (-1, low)):
                y, h = edge(z) - sign * .004, .026 - .012 * (z - z0) / (z1 - z0)
                nageoire(bag, 'voile_dos', [(0, y, z - .008), (0, y, z), (0, y, z + .010)], [(0, y + sign * h * .5, z + .012), (0, y + sign * h, z + .026), (0, y + sign * h * .25, z + .024)], cols=2)
    at0, at1, ln, way = s['ventrales']
    py, spread = s['pectorales'][0][1], s['pectorales'][3]
    pz = s['pectorales'][0][0]
    for k in (1, -1):
        m = np.array([k, 1, 1])
        for foot0, foot1, long, d, n, bow in ((np.array(at0), np.array(at1), ln, np.array(way), 6, .010), (np.array([flanc(f, py + spread * .5, pz) - .004, py + spread * .5, pz]), np.array([flanc(f, py - spread * .5, pz + .02) - .004, py - spread * .5, pz + .02]), s['pectorales'][1], np.array(s['pectorales'][2]), 8, .016)):
            t = np.linspace(0, 1, n)[:, None]
            feet = foot0 * (1 - t) + foot1 * t
            d = L.unit(d)
            fan = L.unit(foot1 - foot0)
            tips = feet + (d * long * (1 - .52 * t ** 1.4) * (.80 + .20 * np.sin(np.clip(t * 2.2, 0, 1) * math.pi / 2)) + fan * long * .42 * (t - .35))
            face = np.cross(d, fan) * [1, 1, 1]
            face = face * np.sign(face[0] or 1)
            nageoire(bag, 'voile_bas', feet * m, tips * m, normal=face * m, bow=-bow)
    if s.get('barbillons'):
        b.recipes['barbillon'] = At.corne(*s['barbillons'])
        my = np.interp(-.47, B[:, 0], B[:, 1])
        for k in (1, -1):
            for (x, y, z), ln in (((.020, my + .006, -.482), .050), ((.028, my - .018, -.448), .078)):
                p = np.array([k * x, y, z])
                C.tige(bag, 'barbillon', [p, p + np.array([k * .35, -.55, .10]) * ln, p + np.array([k * .55, -.95, .55]) * ln], [.0046, .0034, .0010], 6)
    b.bag('corps', bag, angle=60)

    # la queue : le pédoncule et sa voile
    tail = s['caudale']
    end = B[-1]
    g = vol((-.05, .05), (-.08, .08), (.255, .40), .0032)
    pw, pu, pd = (float(np.interp(.29, B[:, 0], B[:, i])) for i in (2, 3, 4))
    g.loft([(0, 0, .275), (0, 0, .315), (0, 0, .345), (0, 0, .378)], [pw * .90, pw * .84, end[2] * .8, .004], [pu * .92, pu * .90, pu * .98, pu * 1.05], [pd * .92, pd * .90, pd * .98, pd * 1.05], .004, 24)
    O.emplumer(b, 'pedoncule', 'queue', g, guide, livree, 170, seed=5, plum={k: v for k, v in plum.items() if k != 'where'}, **look)
    bag = L.Kitbag()
    n = tail['rayons'] * 2 - 1
    q = np.linspace(-1, 1, n)
    a = np.abs(q)
    root = np.stack([q * 0, q * pu * .92, .352 + .012 * a], 1)
    reach = tail['long'] * (1 - tail['fourche'] * (1 - a ** 1.15))
    tips = np.stack([q * 0, np.sign(q) * a ** tail['creux'] * tail['haut'], .315 + reach], 1)
    if tail.get('dents'):
        tips[1::2] = root[1::2] + (tips[1::2] - root[1::2]) * (1 - tail['dents'])
    t = np.linspace(0, 1, 6)
    G = root[:, None] + (tips - root)[:, None] * t[None, :, None]
    G[:, :, 1] += (np.sin(t * math.pi) * .10)[None] * (tips - root)[:, None, 1] * a[:, None]          # les lobes s'évasent
    if tail.get('voile'):                                                                          # une voile qui ondule
        G[:, :, 0] += tail['voile'] * np.sin(t * 2.6)[None] * np.sin(q * 3.0)[:, None] * t[None]
    h = np.array([.0022, 0, 0]) * (1 - .6 * t)[None, :, None]
    voile(bag, 'voile_queue', G, h)
    b.bag('queue', bag, angle=60)
    b.finish(512 if C.DRAFT else 1024)
    flat = (np.eye(3), np.zeros(3))
    beat = lambda k: {'corps': (C.tourner((0, 1, 0), -.16 * k), np.zeros(3)), 'queue': (C.tourner((0, 1, 0), .52 * k), C.tourner((0, 1, 0), -.16 * k) @ np.array(PEDONCULE))}
    C.fiche(b, s['titre'], s['texte'], {'repos': {'corps': flat, 'queue': (np.eye(3), np.array(PEDONCULE))}, 'gauche': beat(1), 'droite': beat(-1)}, element=element, taille=taille, tete=[0, 0, -.38 * taille, .10 * taille])
    return b
