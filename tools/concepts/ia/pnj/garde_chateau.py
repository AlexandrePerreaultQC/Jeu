"""PNJ 11, garde du château : trois propositions d'Opus.
11.1 Gardien des braises ; 11.2 Porte-herse ; 11.3 Garde corbeau."""
import math

import numpy as np

from atelier import *
import armures as R
import base as B
import coiffes as Q
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V

LAY = ((1, 0, 0), (0, 0, 1), (0, -1, 0))   # les armes sont modelées debout, puis couchées vers -z

IRON = dict(dark=(27, 28, 32), light=(112, 114, 122))
RED = ((82, 20, 20), (138, 38, 32))


# --- 11.2 : le porte-herse ------------------------------------------------------------------------

PLANK = 0.066


def planks(p, n):
    """Planches verticales de la cuirasse : joints creusés, planches inégales."""
    k = np.floor(p[:, 0] / PLANK + 0.5)
    g = np.abs(p[:, 0] - k * PLANK)
    return -0.0052 * np.exp(-(((PLANK / 2 - g) / 0.0046) ** 2)) + 0.0016 * np.sin(k * 2.4 + 1) + 0.0004 * L.fbm(p * np.array([1, 0.15, 1], F), 34, 2, 3)


def metaux(p, base=IRON, **specs):
    """Une recette d'acier par matière : nom=(rouille, poli)."""
    for k, (name, (rust, polish)) in enumerate(specs.items()):
        p.paint(**{'metal_' + name: (lambda t, r=rust, q=polish, s=5 + k: E.acier(t, rust=r, polish=q, seed=s, **base))})


def epee(p, garde, pommeau, half=0.052, lame='metal_lame', garde_mat='metal_garde', grip='cuir_poignee', **more):
    """Épée debout : lame, fusée ; garde et pommeau sont des fonctions (sac) -> rien."""
    p.put('arme', R.lame_epee('lame', lame, half, **more))
    b = L.Kitbag()
    R.poignee(b, grip)
    garde(b)
    pommeau(b)
    p.bag('arme', b, 42)
    return p


def deux():
    fresh()
    regime(0.78)
    p = Perso('corps')
    # Tronc : gambison matelassé, jupe jusqu'à mi-cuisse
    body = C.tronc(carrure=1.07, poitrine=1.04, taille=1.12, ventre=0.22, plat=True)
    quilt = B.matelasse(0.040, 0.0050)
    _, gamb = H.couche(B.jupe(body.copy(), 0.95, 0.590, (0.200, 0.160), (0.262, 0.222), 9, 0.010, 4, slit=0.20), None, 0.010, 'x', 'x', 1, quilt, mesh=False)
    B.haut_bas(p, gamb, 'gambison', 'toile_corps', (1400, 2100))
    # Cuirasse : une porte de chêne ferrée
    door, df, inside = R.plastron(body, 0.0026, 0.016, 0.011, 0.985, 0.112, 0.112, 0.045, keel=0.0, rim=0.0, relief=planks, name='porte', mat='bois_porte', tris=2700)
    p.put('torse', door)
    bag = L.Kitbag()
    R.ourler(bag, 'metal_bande', df, inside, 0.990)
    for y, wide in ((1.215, 0.036), (1.040, 0.036)):
        info = K.strap(bag, 'metal_bande', df, K.ring(df, y, 48), wide, 0.0050, lift=0.0010, n=48, closed=True, smooth=2, hollow=0.02)
        for at, n, t, s in K.along(info, 0.060):
            K.dome(bag, 'metal_clou', at, n, 0.0098, 0.62, 7, 1)
    # pentures : fers fourchus au-dessus et au-dessous des bandes, devant
    for side in (-1, 1):
        for y, up in ((1.215, 1), (1.040, 1)):
            for x in (0.055, 0.128):
                line = [(side * x, y, -0.2), (side * (x + 0.002), y + up * 0.040, -0.2), (side * (x + 0.016), y + up * 0.066, -0.2), (side * (x + 0.030), y + up * 0.058, -0.2)]
                P = [df.front(a, b) for a, b, _ in L.spline(line, 10)]
                P = df.settle(np.array(P), 0.002)
                L.tube(bag, 'metal_bande', P, [0.0078, 0.0070, 0.0056, 0.0034], 6, flat=0.55, up=df.normal(P, 0.01), n=0)
    # heurtoir : platine ronde et gros anneau
    c = df.front(0.0, 1.150)
    n = L.unit(df.normal(np.array([c]), 0.02)[0].astype(float))
    K.dome(bag, 'metal_bande', c, n, 0.036, 0.30, 14, 2)
    K.dome(bag, 'metal_clou', c + n * 0.010, n, 0.015, 0.9, 10, 2)
    K.closed_tube(bag, 'metal_heurtoir', [c + n * (0.022 + 0.006 * math.cos(a)) + np.array([math.sin(a) * 0.040, -0.034 + math.cos(a) * 0.044, 0]) for a in np.arange(20) / 20 * math.tau], 0.0072, 7, n)
    _, mail_f = R.col_maille(p, gamb, thick=0.0085)
    p.bag('torse', bag, 42)
    # Ceinture, trousseau de clefs, chaîne et pan de drap rouge
    low = L.Kitbag()
    belt = B.ceinture(p, gamb, 0.940, 0.058, boucle=(0.072, 0.070), bag=low, lift=0.005, clous=0.085)
    k = int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) + 1.05)))
    at, n = belt[0][k], belt[1][k]
    n = L.unit(n * np.array([1, 0, 1]))
    ring = at + n * 0.012 - np.array([0, 0.062, 0])
    side = np.cross([0, 1, 0], n)
    K.closed_tube(low, 'metal_heurtoir', [ring + side * math.sin(a) * 0.040 + np.array([0, 1, 0]) * math.cos(a) * 0.040 for a in np.arange(18) / 18 * math.tau], 0.0044, 6, n)
    for j, (dx, size, tilt) in enumerate(((-0.030, 0.165, -0.16), (0.004, 0.190, 0.02), (0.034, 0.150, 0.20))):
        top = ring + side * dx - np.array([0, 0.030 - abs(dx) * 0.35, 0]) + n * (0.006 + 0.007 * j)
        R.clef(low, 'metal_clef', top + np.array([0, 0.012, 0]), side * tilt + np.array([0, -1, 0]), side * (1 if j != 1 else -1), size, 0.0062)
    H.pan(low, 'drap_pan', gamb, 0.0, 0.925, 0.560, 0.190, 0.017, 0.030, 9, 7, 0.005, 0.004, 1.10, 0.012, 3, point=0.045)
    chain = K.ring(gamb, 0.900, 30, tilt=0.0)
    P = [q + (0, -0.018 - 0.030 * abs(math.sin(1.5 * j / 30 * math.tau)), 0) for j, q in enumerate(chain)]
    P = gamb.settle(np.array(P), 0.013)
    K.chain(low, 'metal_heurtoir', np.array(list(P[16:30]) + [P[0]]), 0.044, 0.0056, None, 7, 4)
    p.bag('bassin', low, 42)
    # Bras : manches matelassées, canons de fer, gants
    arm = B.manche(p, gros=1.10, ampleur=0.009, amp=0.005, mat='toile_manche', room=0.05)
    fore = B.avant_manche(p, gros=1.10, ampleur=0.004, amp=0.004, mat='toile_manche')
    b = L.Kitbag()
    R.spaliere(b, 'metal_plaque', arm, (0.118, 0.106, 0.116), (0.000, 0.000, 0), (0.80, 0.60, 0.0), 2, rivet='metal_clou', ridge=0.0)
    # une ferrure de porte en travers de la calotte
    p.bag('bras_d', b, 42)
    b = L.Kitbag()
    R.coudiere(b, 'metal_plaque', 0.083, stud='metal_clou')
    R.canon(b, 'metal_plaque', fore, (-0.055, -0.095, -0.150, -0.190), 0.005, flare=0.008, bands=(-0.095, -0.160))
    p.bag('avant_bras_d', b, 42)
    fist, marks = B.main(p, gros=1.10, gant=True)
    R.gantelet(p, 'd', fist, marks, 'metal_plaque', gros=1.08, doigts=False)
    # Jambes : braies, bottes, genouillères et grèves
    thigh, boot, foot = B.jambes(p, 1.08, 'drap_braies', haut=-0.045, revers=0.0, sangles=0, ampleur=0.008, amp=0.006)
    b = L.Kitbag()
    R.genouillere(b, 'metal_plaque', 0.098, stud='metal_clou')
    R.greve(b, 'metal_plaque', boot, lift=0.004)
    p.bag('tibia_d', b, 42)
    # Tête : trogne de portier, moustache grise, coiffe de mailles, casque et herse
    v = V.Visage(largeur=1.06, machoire=1.16, menton=1.20, nez=1.10, nez_large=1.28, casse=0.8, arcade=1.35, rides=0.75, froncement=0.55, oreilles=0.45, levres=0.9, sourire=-0.35, ouvert=0.44, joues=0.15)
    p.put('tete', v.skin())
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.moustache(v, thick=0.0125, wide=0.0110, droop=0.026, reach=0.041, tris=520)[0])
    p.put('tete', Q.barbe(v, full=0.008, chin=0.016, low=-0.118, tris=900)[0])
    mail, hood = R.coiffe(v, wide=0.0585, tall=0.0850, middle=-0.0220, tris=1700)
    p.put('tete', mail)
    b = L.Kitbag()
    prof = [(0.0, 1.822), (0.030, 1.817), (0.066, 1.800), (0.094, 1.768), (0.108, 1.728), (0.112, 1.690), (0.113, 1.668)]
    skull, sn = R.tourne(b, 'metal_casque', prof, 34, (0, 0, 0.010), 0.98, 1.16, 0.004, lambda a, r, y: (0.0055 * math.exp(-(math.sin(a) / 0.10) ** 2), 0.0))
    band = [skull[-1, j] + (0, 0.010, 0) for j in range(34)]
    ring_ = [(0.1165, 1.692), (0.1185, 1.690), (0.1190, 1.664), (0.1165, 1.661)]
    R.tourne(b, 'metal_bande', ring_, 34, (0, 0, 0.010), 0.98, 1.16, 0.0)
    for j in range(0, 34, 3):
        a = j / 34 * math.tau
        K.dome(b, 'metal_clou', (0.1190 * 0.98 * math.sin(a), 1.677, 0.010 - 0.1190 * 1.16 * math.cos(a)), (math.sin(a), 0, -math.cos(a)), 0.0066, 0.6, 7, 1)
    # la herse : barreaux verticaux à pointe, traverses, charnières aux tempes

    def grid(a, y, out=0.0):
        r = 0.127 + out - 0.010 * max(0, (1.60 - y) / 0.12) ** 2
        return np.array([r * math.sin(a), y, 0.006 - (r * 1.13) * math.cos(a)])
    bars = (-1.10, -0.55, 0.0, 0.55, 1.10)
    for a in bars:
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(b, 'metal_herse', [grid(a, y) for y in (1.700, 1.655, 1.600, 1.550, 1.512)], [0.0052] * 5, 6, up=w)
        q = grid(a, 1.512)
        L.tube(b, 'metal_herse', [q + (0, 0.004, 0), q - (0, 0.004, 0), q - (0, 0.030, 0)], [0.0086, 0.0080, 0.0007], 6, up=w)
    for y, r in ((1.700, 0.0066), (1.598, 0.0048), (1.540, 0.0054)):
        L.tube(b, 'metal_herse', [grid(a, y, 0.0060) for a in np.linspace(-1.36, 1.36, 15)], r, 6, up=(0, 1, 0))
        if y < 1.69:
            for a in bars:
                K.dome(b, 'metal_clou', grid(a, y, 0.0085), (math.sin(a), 0, -math.cos(a)), 0.0066, 0.8, 6, 1)
    for side in (-1, 1):
        L.tube(b, 'metal_herse', [grid(side * 1.36, y, 0.004) for y in (1.700, 1.648, 1.592, 1.540)], 0.0060, 6)
        K.dome(b, 'metal_bande', (side * 0.1265, 1.655, -0.014), (side, 0, -0.1), 0.021, 0.45, 12, 2)
        K.dome(b, 'metal_clou', (side * 0.1360, 1.655, -0.015), (side, 0, -0.1), 0.0085, 0.8, 8, 1)
    # bandes croisées de la calotte, rivetées
    for turned in (0, 1):
        arc = []
        for u in np.linspace(-1.36, 1.36, 15):
            r, h = np.interp(abs(u), [0, 0.35, 0.75, 1.1, 1.36], [0.0, 0.060, 0.099, 0.112, 0.1145]) * np.sign(u), np.interp(abs(u), [0, 0.35, 0.75, 1.1, 1.36], [1.824, 1.806, 1.764, 1.716, 1.684])
            arc.append((r * 0.98, h, 0.010) if turned else (0.0, h, 0.010 - r * 1.16))
        arc = np.array(arc)
        up_ = L.unit(arc - np.array([0, 1.66, 0.010]))
        R.bande(b, 'metal_bande', arc, up_, 0.026, 0.0042)
        for i in (2, 4, 10, 12):
            K.dome(b, 'metal_clou', arc[i] + up_[i] * 0.003, up_[i], 0.0062, 0.6, 7, 1)
    K.dome(b, 'metal_bande', (0, 1.824, 0.010), (0, 1, 0), 0.022, 0.55, 12, 2)
    p.bag('tete', b, 42)
    p.cache('gambison_haut', lambda q: (inside(q) > 0.018) | ((q[:, 1] > 1.350) & (np.abs(q[:, 0]) < 0.105) & (mail_f.value(q) < -0.0015))).cache('peau_tete', lambda q: (hood.value(q) < -0.003)).cache('avant_d', lambda q: (q[:, 1] < -0.070) & (q[:, 1] > -0.176))
    p.cache('botte_d', lambda q: (q[:, 1] < -0.075) & (q[:, 1] > -0.275))
    # --- Peinture
    wine = ((58, 18, 20), (124, 46, 42))
    p.paint(toile_corps=lambda t: E.gambison(t, *wine, quilt=0.040, seed=2, worn=0.5, dirt=0.45, mud=(0.70, 0.56)),
            toile_manche=lambda t: E.gambison(t, *wine, quilt=0.0345, radius=0.066, seed=4, worn=0.5, dirt=0.4),
            bois_porte=lambda t: E.chene(t, (44, 32, 23), (112, 84, 58), pitch=PLANK, seed=2, stain=lambda q: L.step(0.030, 0.0, np.minimum(np.abs(q[:, 1] - 1.190), np.abs(q[:, 1] - 1.015)))),
            maille_corps=lambda t: E.maille(t, seed=1, rust=0.25), maille_tete=lambda t: E.maille(t, seed=2, rust=0.15, radius=0.105, center=(0, 0.01)),
            drap_pan=E.pan_brode((20, 20, 24), (52, 50, 54), (186, 142, 62), herse_brodee, 5, mud=(0.66, 0.54), dirt=0.3),
            drap_braies=lambda t: E.drap(t, (40, 36, 34), (82, 74, 68), 7, dirt=0.5, mud=(-0.30, -0.44)),
            cuir_ceinture=E.cuir((52, 34, 24), (112, 76, 50), width=0.058), cuir_botte=B.cuir_botte(), cuir_gant=E.cuir((46, 34, 26), (104, 78, 56), seed=6),
            poil_barbe=E.poil((44, 40, 38), (122, 116, 110), (196, 190, 182), seed=2))
    metaux(p, bande=(0.40, 0.7), clou=(0.22, 0.9), heurtoir=(0.28, 0.9), clef=(0.32, 0.9), plaque=(0.20, 0.95), casque=(0.16, 1.0), herse=(0.36, 0.8), boucle=(0.12, 1.0))
    p.finesse('maille', 1.45)
    B.peindre_tete(p, v, 'halee', (104, 112, 104), 0.6, seed=3, stubble=0.7, stubble_color=(120, 114, 108), brow=(92, 84, 76), brow_thick=1.5, dirt=0.35, scars=[([(-0.030, 0.030, 0.09), (-0.040, 0.004, 0.085), (-0.046, -0.022, 0.08)], 0.0026)])
    # Épée à garde en panneton de clef
    w = Perso('arme')

    def garde(b):
        for s in (-1, 1):
            for x0, x1, y0, y1 in ((0.010, 0.120, 0.086, 0.110), (0.046, 0.066, 0.108, 0.140), (0.092, 0.120, 0.108, 0.150)):
                P = np.array([[(s * x0, y1, -0.009), (s * x1, y1, -0.009)], [(s * x0, y0, -0.009), (s * x1, y0, -0.009)]])
                H.coque(b, 'metal_garde', P, 0.018, (0, 0, -1))
        K.dome(b, 'metal_garde', (0, 0.098, -0.010), (0, 0, -1), 0.018, 0.5, 10, 2)
        K.dome(b, 'metal_garde', (0, 0.098, 0.010), (0, 0, 1), 0.018, 0.5, 10, 2)

    def pommeau(b):
        K.closed_tube(b, 'metal_garde', [(0.036 * math.sin(a), -0.243 + 0.034 * math.cos(a), 0) for a in np.arange(18) / 18 * math.tau], 0.0088, 7, (0, 0, 1))
        L.tube(b, 'metal_garde', [(0, -0.196, 0), (0, -0.212, 0)], [0.017, 0.013], 8)
    epee(w, garde, pommeau)
    w.paint(cuir_poignee=E.cuir((40, 28, 22), (92, 64, 44), seed=3))
    w.paint(metal_lame=lambda t: E.fil(t, long=1.045, seed=2, rust=0.12))
    metaux(w, garde=(0.30, 0.9))
    # Bouclier : un battant de porte, son judas grillagé et ses pentures
    s = Perso('bouclier')
    b = L.Kitbag()

    def arch(y):
        return 0.300 * (1.0 if y < 0.20 else math.sqrt(max(1 - ((y - 0.20) / 0.215) ** 2, 0.0004)))
    R.ecu(b, 'bois_porte', arch, (0.414, -0.500), 0.030, 0.030, 17, 13, 0.0125, 'metal_bande')
    face = lambda x, y: np.array([x, y, -0.030 * (1 - (x / 0.335) ** 2)])
    for y in (0.150, -0.110, -0.370):
        for sgn in (-1, 1):
            line = np.array([face(sgn * x, y) for x in np.linspace(0.292, 0.075, 7)])
            R.bande(b, 'metal_bande', line, (0, 0, -1), 0.042, 0.007)
            tip = np.array([face(sgn * x, y + dy) for x, dy in ((0.080, 0.0), (0.050, 0.018), (0.026, 0.010))])
            tip2 = tip * (1, 1, 1) + np.array([[0, 0, 0], [0, -0.036, 0], [0, -0.020, 0]])
            for q in (tip, tip2):
                L.tube(b, 'metal_bande', q - (0, 0, 0.004), [0.012, 0.009, 0.0035], 6, n=7, flat=0.6, up=(0, 0, -1))
            for x in (0.268, 0.200, 0.132):
                K.dome(b, 'metal_clou', face(sgn * x, y) - (0, 0, 0.006), (0, 0, -1), 0.0125, 0.7, 8, 2)
    # judas
    for x0, x1, y0, y1 in ((-0.078, 0.078, 0.312, 0.332), (-0.078, 0.078, 0.206, 0.226), (-0.078, -0.058, 0.222, 0.316), (0.058, 0.078, 0.222, 0.316)):
        H.coque(b, 'metal_bande', np.array([[(x0, y1, -0.042), (x1, y1, -0.042)], [(x0, y0, -0.042), (x1, y0, -0.042)]]), 0.016, (0, 0, -1))
    H.coque(b, 'noir', np.array([[(-0.060, 0.314, -0.0315), (0.060, 0.314, -0.0315)], [(-0.060, 0.224, -0.0315), (0.060, 0.224, -0.0315)]]), 0.004, (0, 0, -1))
    for x in (-0.034, 0.0, 0.034):
        L.tube(b, 'metal_clou', [(x, 0.318, -0.044), (x, 0.220, -0.044)], 0.0058, 6)
    # serrure : platine et trou de la clef
    plate = [(0.046 * math.sin(a) * (1 + 0.25 * math.cos(a)), 0.012 + 0.070 * math.cos(a)) for a in np.linspace(0, math.pi, 9)]
    H.coque(b, 'metal_bande', np.array([[(-x, y, -0.0375) for x, y in plate], [(x, y, -0.0375) for x, y in plate]]).transpose(1, 0, 2), 0.010, (0, 0, -1))
    for hole in ([(0.0115 * math.sin(a), 0.026 + 0.0115 * math.cos(a)) for a in np.linspace(0, math.pi, 7)], [(0.0050, 0.020), (0.0080, -0.022)]):
        H.coque(b, 'noir', np.array([[(-x, y, -0.0384) for x, y in hole], [(x, y, -0.0384) for x, y in hole]]).transpose(1, 0, 2), 0.004, (0, 0, -1))
    for x, y in ((0, 0.066), (0, -0.044), (-0.034, 0.014), (0.034, 0.014)):
        K.dome(b, 'metal_clou', (x, y, -0.0375), (0, 0, -1), 0.0062, 0.7, 6, 1)
    s.bag('bouclier', b, 42)
    s.paint(bois_porte=lambda t: E.chene(t, (44, 32, 23), (116, 87, 60), pitch=0.075, seed=6, stain=lambda q: L.step(0.050, 0.0, np.min([np.abs(q[:, 1] - y + 0.026) for y in (0.150, -0.110, -0.370)], 0))),
            noir=E.uni((14, 13, 14)), cuir_enarme=E.cuir((44, 32, 24), (92, 66, 46)))
    metaux(s, bande=(0.42, 0.7), clou=(0.20, 0.95))
    return p, w, s


def herse_brodee(v, s):
    """Une petite herse au fil d'or : barreaux à pointe, traverses."""
    s = s - 0.155
    x = np.abs(v)
    bars = np.max([L.step(0.0042, 0.0030, np.abs(x - q)) * (s < 0.074) for q in (0.0, 0.021, 0.042)], 0)
    near = np.min([np.abs(x - q) for q in (0.0, 0.021, 0.042)], 0)
    tip = L.step(0.0010, 0.0, near - 0.0080 * np.clip((0.094 - s) / 0.020, 0, 1)) * (s > 0.072) * (s < 0.094)
    rails = np.max([L.step(0.0038, 0.0026, np.abs(s - q)) for q in (0.002, 0.026, 0.050)], 0) * (x < 0.0462)
    return np.maximum(np.maximum(bars * (s > 0.0), tip), rails) * (s > -0.004)


# --- 11.1 : le gardien des braises ------------------------------------------------------------------

BLACK = dict(dark=(17, 17, 20), light=(104, 102, 104), grime=(16, 13, 12))


def un():
    fresh()
    regime(0.80)
    p = Perso('corps')
    body = C.tronc(carrure=1.05, poitrine=1.05, taille=1.04, plat=True)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.575, (0.194, 0.152), (0.262, 0.226), 8, 0.013, 7, slit=0.22), None, 0.009, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.004, 6, 3), mesh=False)
    B.haut_bas(p, coat, 'jaque', 'drap_noir', (1300, 2000))

    # Cuirasse noircie : une porte de four s'y ouvre sur les braises
    def four(q):
        x, y = np.abs(q[:, 0]), q[:, 1]
        d = np.where(y > 1.205, np.hypot(x, (y - 1.205) * 1.0) - 0.074, np.maximum(x - 0.074, 1.105 - y))
        return np.where(q[:, 2] < 0, -d, -1.0).astype(F)   # > 0 dans l'ouverture

    def work(q, n):
        d = four(q)
        side = 0.0045 * np.exp(-(((np.abs(q[:, 0]) - 0.115 - 0.10 * np.clip(q[:, 1] - 1.12, 0, 1)) / 0.006) ** 2)) * (q[:, 2] < 0.02)   # côtes de la tôle
        return side - 0.0220 * L.step(-0.001, 0.004, d) + 0.0030 * L.step(-0.016, -0.012, d) * L.step(0.0, -0.003, d)
    steel, sf, inside = R.plastron(body, 0.0026, 0.010, 0.012, 0.985, 0.110, 0.110, 0.025, keel=0.0, rim=0.0, relief=work, name='cuirasse', mat='metal_noir', tris=2800)
    p.put('torse', steel)
    bag = L.Kitbag()
    R.ourler(bag, 'metal_cuivre', sf, inside, 0.990, r=0.0052)
    for s in (-1, 1):
        P = np.array([sf.front(s * (0.115 + 0.10 * max(y - 1.12, 0)), y) for y in np.linspace(1.004, 1.330, 12)])
        L.tube(bag, 'metal_cuivre', P + (0, 0, -0.0005), 0.0034, 5)
    # le foyer : nappe de braises au fond, barreaux devant
    rows = []
    for y in np.linspace(1.282, 1.103, 7):
        w = 0.076 if y < 1.205 else math.sqrt(max(0.0774 ** 2 - (y - 1.205) ** 2, 1e-5))
        rows.append([np.asarray(sf.front(x, 1.15 if False else y)) * (1, 1, 0) + (0, 0, -0.1) if False else (x, y, 0) for x in np.linspace(-w, w, 7)])
    G = np.array(rows, float)
    deep = np.array([[body.front(x, y)[2] - 0.0085 for x, y, _ in r] for r in G])
    G[..., 2] = deep
    H.coque(bag, 'lueur_braise', G, 0.002, (0, 0, -1))
    ring = [(0.079 * math.sin(a), 1.205 + 0.079 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 13)] + [(0.079, 1.160), (0.079, 1.101), (0.040, 1.101), (-0.040, 1.101), (-0.079, 1.101), (-0.079, 1.160)]
    front = lambda x, y, out: np.array([x, y, body.front(x, y)[2] - out])
    K.closed_tube(bag, 'metal_cuivre', [front(x, y, 0.0245) for x, y in ring], 0.0062, 6, (0, 0, -1))
    for x in (-0.050, -0.025, 0.0, 0.025, 0.050):
        top = 1.205 + math.sqrt(0.079 ** 2 - x * x)
        L.tube(bag, 'metal_noir', [front(x, y, 0.0225) for y in np.linspace(top, 1.101, 5)], 0.0050, 6)
    L.tube(bag, 'metal_noir', [front(x, 1.190, 0.0265) for x in np.linspace(-0.079, 0.079, 7)], 0.0046, 6)
    for y in (1.235, 1.135):   # gonds et loquet
        for x, w in ((-0.096, 0.030), (0.096, 0.022)):
            c = front(x, y, 0.0215)
            K.dome(bag, 'metal_cuivre', c, (0, 0, -1), 0.0120, 0.55, 9, 2)
    for k in range(4):   # persiennes du dos, ouvertes sur le feu
        y = 1.285 - 0.040 * k
        half = 0.105 - 0.008 * k
        P = np.array([sf.back(x, y) for x in np.linspace(-half, half, 9)])
        L.tube(bag, 'lueur_braise', P + (0, -0.004, 0.0006), 0.0058, 5, flat=0.55, up=(0, 1, 0))
        g_ = np.array([P + (0, 0.010, 0.0015), P + (0, -0.002, 0.0125)])
        H.coque(bag, 'metal_noir', g_, 0.003, (0, 0.5, 1))
        for x in (-half, half):
            K.dome(bag, 'metal_cuivre', sf.back(x * 1.12, y), (0, 0, 1), 0.0070, 0.6, 6, 1)
    R.col_maille(p, coat, low=1.340, tris=900)
    p.bag('torse', bag, 42)
    # Ceinture, tassettes de tôle et pan brûlé
    low = L.Kitbag()
    B.ceinture(p, coat, 0.940, 0.050, boucle=(0.060, 0.060), bag=low, lift=0.004, metal='metal_cuivre')
    for a0 in (-1.15, 1.15):
        H.lames(low, 'metal_noir', coat, (0.905, 0.850, 0.795), 0.066, np.linspace(a0 - 0.52, a0 + 0.52, 9), 0.010, 0.004, 0.004, 0.0032, 'metal_cuivre', bulge=0.004, rivets=(3, 'metal_cuivre', 0.0052))
    H.pan(low, 'drap_brule', coat, 0.0, 0.925, 0.500, 0.200, 0.010, 0.035, 11, 9, 0.005, 0.007, 1.12, 0.055, 4)
    H.pan(low, 'drap_brule', coat, math.pi, 0.925, 0.520, 0.240, 0.010, 0.030, 9, 9, 0.005, 0.007, 1.12, 0.060, 9)
    p.bag('bassin', low, 42)
    # Bras et jambes de tôle
    arm = B.manche(p, gros=1.04, ampleur=0.006, amp=0.004, mat='maille_manche', room=0.05)
    fore = B.avant_manche(p, gros=1.04, ampleur=0.003, amp=0.003, mat='maille_manche')
    b = L.Kitbag()

    def ailes(u, v):   # trois ouïes sur la calotte
        return -0.006 * max(math.exp(-((v - q) / 0.10) ** 2) for q in (-0.42, 0.0, 0.42)) * (1 if 0.42 < u < 0.82 else 0)
    cap, cn = R.spaliere(b, 'metal_noir', arm, (0.122, 0.106, 0.120), (0.000, 0.002, 0), (0.80, 0.60, 0.0), 3, rim_mat='metal_cuivre', rivet='metal_cuivre', high=0.046)
    for q in (3, 6, 9):   # fentes ardentes
        P = [cap[i, q] + cn[i, q] * 0.0012 for i in (2, 3, 4)]
        L.tube(b, 'lueur_braise', L.spline(P, 5), [0.0018, 0.0046, 0.0052, 0.0046, 0.0018], 6, flat=0.5, up=cn[3, q])
        for e in (-0.0075, 0.0075):
            t_ = np.cross(cn[3, q], L.unit(P[2] - P[0]))
            L.tube(b, 'metal_noir', L.spline([k_ + t_ * e for k_ in P], 5), 0.0028, 5)
    p.bag('bras_d', b, 42)
    b = L.Kitbag()
    R.coudiere(b, 'metal_noir', 0.076, rim_mat='metal_cuivre', stud='metal_cuivre')
    R.canon(b, 'metal_noir', fore, (-0.050, -0.092, -0.150, -0.190), 0.006, 'metal_cuivre', flare=0.010, bands=(-0.120,))
    p.bag('avant_bras_d', b, 42)
    fist, marks = B.main(p, gros=1.06, gant=True)
    R.gantelet(p, 'd', fist, marks, 'metal_noir', 'metal_cuivre', gros=1.05)
    thigh, boot, foot = B.jambes(p, 1.03, 'maille_jambe', haut=-0.045, revers=0.0, sangles=0, ampleur=0.005, amp=0.004)
    b = L.Kitbag()
    R.cuissot(b, 'metal_noir', thigh, (-0.200, -0.250, -0.300, -0.340), 0.006, 'metal_cuivre')
    p.bag('cuisse_d', b, 42)
    b = L.Kitbag()
    R.genouillere(b, 'metal_noir', 0.092, rim_mat='metal_cuivre', stud='metal_cuivre')
    R.greve(b, 'metal_noir', boot, lift=0.005, rim_mat='metal_cuivre', keel=0.010)
    p.bag('tibia_d', b, 42)
    b = L.Kitbag()
    R.soleret(b, 'metal_noir', foot, 6)
    p.bag('pied_d', b, 42)
    # Grand heaume : fente et ouïes ouvertes sur le feu, cresset en cimier
    helm = heaume_braise()
    p.put('tete', helm.object('heaume', 'metal_heaume', 3300, lambda q: np.where((q[:, 2] < -0.04) & (q[:, 1] < 1.70), 0.45, 1.0), factor=0.0012))
    b = L.Kitbag()
    a_ = np.linspace(-1.25, 1.25, 15)
    H.coque(b, 'lueur_braise', np.array([[((0.112) * math.sin(q), y, 0.006 - 0.132 * math.cos(q)) for q in a_] for y in (1.672, 1.640, 1.600, 1.555, 1.520)]) * 1.0, 0.002)
    crest = 1.808
    for y, r, thick in ((crest, 0.050, 0.0070), (crest + 0.052, 0.064, 0.0050), (crest + 0.092, 0.060, 0.0044)):
        K.closed_tube(b, 'metal_cuivre' if y == crest else 'metal_noir', [(r * math.sin(a), y, 0.006 - r * math.cos(a)) for a in np.arange(20) / 20 * math.tau], thick, 6)
    for k in range(9):
        a = (k + 0.5) / 9 * math.tau
        w = np.array([math.sin(a), 0, -math.cos(a)])
        L.tube(b, 'metal_noir', [np.array([0, y, 0.006]) + w * r for y, r in ((crest - 0.004, 0.047), (crest + 0.030, 0.062), (crest + 0.070, 0.065), (crest + 0.100, 0.059), (crest + 0.126, 0.066))], [0.0042, 0.0042, 0.0042, 0.0036, 0.0008], 5, n=9)
    for k in range(9):
        a, r = k * 2.4, 0.040 * math.sqrt((k + 0.5) / 9)
        K.ball(b, 'lueur_charbon', (r * math.sin(a), crest + 0.030 + 0.010 * math.cos(3 * k), 0.006 + r * math.cos(a)), 0.0165 + 0.003 * math.sin(k * 5), rows=4, sides=6, squash=0.85)
    for k, (x, z, h, w) in enumerate(((0.0, 0.004, 0.165, 0.050), (0.026, -0.012, 0.115, 0.036), (-0.028, -0.006, 0.125, 0.038), (0.008, 0.034, 0.105, 0.034), (-0.012, -0.030, 0.095, 0.030))):
        R.flamme(b, 'lueur_flamme', (x, crest + 0.028, z), h, w, k + 3)
    p.bag('tete', b, 42)
    p.cache('jaque_haut', lambda q: inside(q) > 0.018).cache('avant_d', lambda q: (q[:, 1] < -0.070) & (q[:, 1] > -0.176)).cache('botte_d', lambda q: (q[:, 1] < -0.075) & (q[:, 1] > -0.275))
    p.cache('jambe_haut_d', lambda q: (q[:, 1] < -0.225) & (q[:, 1] > -0.320))
    # --- Peinture
    p.paint(drap_noir=lambda t: E.drap(t, (22, 20, 22), (58, 52, 52), 3, dirt=0.4, mud=(0.68, 0.56), worn=0.5),
            drap_brule=drap_brule, maille_corps=lambda t: E.maille(t, (22, 22, 25), (110, 108, 110), seed=1, rust=0.1),
            maille_manche=lambda t: E.maille(t, (22, 22, 25), (110, 108, 110), seed=2, rust=0.1, radius=0.062), maille_jambe=lambda t: E.maille(t, (22, 22, 25), (110, 108, 110), seed=2, rust=0.15, radius=0.085),
            cuir_ceinture=E.cuir((34, 24, 20), (84, 58, 42), width=0.050), cuir_botte=B.cuir_botte((30, 24, 22), (72, 56, 46), amount=0.5), cuir_gant=E.cuir((30, 24, 22), (76, 58, 46), seed=6),
            lueur_braise=lambda t: E.fournaise(t, 3), lueur_charbon=lambda t: E.fournaise(t, 5, size=22),
            metal_cuivre=lambda t: E.laiton(t, (66, 34, 20), (186, 108, 62), seed=4, verdigris=0.0),
            metal_heaume=lambda t: E.acier(t, rust=0.10, seed=9, soot=0.45, **BLACK))
    p.tile(lueur_flamme=T.Swatch(E.flamme_tile(), 0.16, 0.10, 0.8, unit=True, shade=1.0))
    metaux(p, BLACK, noir=(0.10, 1.0))
    p.finesse('maille', 1.35)
    p.finesse('heaume', 1.5)
    return p, *armes_braise()


def heaume_braise():
    """Volume du heaume : parois à arête, fente des yeux, ouïes, bandes de renfort rivetées."""
    f = L.Field(L.ticks(-0.158, 0.158, 0.0025 * STEP), L.ticks(1.455, 1.850, 0.0025 * STEP), L.ticks(-0.190, 0.165, 0.0025 * STEP))
    zc = 0.006

    def wall(X, Y, Z):
        rx = np.interp(Y, [1.46, 1.52, 1.62, 1.70, 1.76, 1.80], [0.108, 0.113, 0.121, 0.120, 0.112, 0.098]).astype(F)
        z = Z - F(zc)
        keel = 0.016 * np.exp(-(X / 0.026) ** 2) * (z < 0)
        rad = np.sqrt((X / rx) ** 2 + (z / (rx * 1.17 + keel)) ** 2)
        d = (rad - 1) * rx
        top = Y - F(1.812) + 0.9 * (X ** 2 + z ** 2)
        k = 0.016
        h = np.clip(0.5 - 0.5 * (d - top) / k, 0, 1)
        d = d + (top - d) * h + k * h * (1 - h)
        low = F(1.482) - 0.020 * np.clip(-z / 0.13, 0, 1) - Y
        return np.maximum(d, low)
    lo, hi = [a[0] for a in f.ax], [a[-1] for a in f.ax]
    f.shape(wall, lo, hi, 0.002)

    def bands(p, n):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2] - zc
        a = np.abs(np.arctan2(p[:, 0], -z))
        d = np.minimum(np.abs(y - 1.692) - 0.0115, np.where(z < 0, x - 0.0135, 1))                     # bandeau et arête du nez
        d = np.minimum(d, (y - 1.496 + 0.020 * np.clip(-z / 0.13, 0, 1)))                                # bord du bas
        d = np.minimum(d, np.where(z > 0, x - 0.012, 1))
        d = np.minimum(d, np.where(y > 1.69, np.abs(p[:, 2] - zc) - 0.012, 1))
        w = 0.0034 * L.step(0.0012, -0.0012, d)
        h = w
        for r in (0.30, 0.52, 0.74, 0.96):   # ouïes en deux rangs, avec leur bourrelet
            for y0, y1 in ((1.560, 1.606), (1.516, 1.544)):
                e = np.maximum(np.abs(a - r) * 0.125 - 0.0042, np.maximum(y - y1, y0 - y))
                h = h + 0.0020 * L.step(0.0055, 0.0030, e) * L.step(-0.001, 0.002, e) - 0.030 * L.step(0.0008, -0.0010, e)
        e = np.maximum(np.abs(y - 1.6415 - 0.010 * np.clip(a - 0.2, 0, 1)) - 0.0082, np.maximum(a - 0.88, 0.135 - a) * 0.125)   # fente des yeux
        h = h + 0.0030 * L.step(0.0085, 0.0050, e) * L.step(-0.001, 0.002, e) - 0.034 * L.step(0.0008, -0.0010, e)
        return h
    f.push(bands, lo, hi, 0.05)
    spots = []
    for k in range(16):
        a = (k + 0.5) / 16 * math.tau
        q = f.around(1.692, a, (0, zc))
        spots.append((q, 0.0062, 0.0036))
    for y in (1.500, 1.535, 1.575, 1.612, 1.730, 1.765):
        spots.append((f.front(0.0, y), 0.0056, 0.0032))
    f.lumps(spots)
    return f


def drap_brule(t):
    """Pan noir au fil cuivré : la citadelle en flammes, l'ourlet qui se consume."""
    c, h = E.drap(t, (20, 17, 19), (54, 46, 48), 11, dirt=0.35, worn=0.3)
    x, s = np.abs(t.V) / 1.45, (t.S - 0.165) / 1.45
    face = ((t.G > 0.9995) & (t.G < 1.9)).astype(F)
    # tour crénelée, fenêtre et flamme
    tower = L.step(0.0012, -0.0012, np.maximum(x - 0.030, np.maximum(-s, s - 0.105)))
    cren = L.step(0.0012, -0.0012, np.maximum(np.minimum(np.abs(x - 0.0335) - 0.0075, x - 0.0075), np.maximum(-0.016 - s, s - 0.004)))
    base = L.step(0.0012, -0.0012, np.maximum(x - 0.042, np.maximum(0.100 - s, s - 0.120)))
    door = L.step(0.0010, -0.0010, np.maximum(np.hypot(x, np.minimum(s - 0.080, 0)) - 0.0125, s - 0.110))
    slit = L.step(0.0010, -0.0010, np.maximum(x - 0.0038, np.abs(s - 0.036) - 0.013))
    fire = L.step(0.0014, -0.0014, x - 0.019 * np.clip((s + 0.085) / 0.050, 0, 1) * L.step(-0.016, -0.036, s)) * (s < -0.018) * (s > -0.085)
    m = np.clip(np.maximum(np.maximum(tower, cren), base) - np.maximum(door, slit), 0, 1) * face
    satin = (0.86 + 0.20 * np.sin((t.S - t.V) * 1500) * t.fine(0.004))[:, None]
    c = L.mix(c, np.array([176, 98, 52], F) * satin, m * 0.95)
    c = L.mix(c, np.array([244, 150, 52], F) * satin, np.clip(fire + np.maximum(door, slit) * 0.9, 0, 1) * face * 0.95)
    # brûlure : cendre, puis liseré de braise au bord du bas
    n = L.pmap(lambda p: L.fbm(p, 30, 3, 4), t.P)
    end = t.S / np.maximum(t.S.max(), 1e-3)
    d = np.where(end > 0.72, t.G - 1, 1.0) * face + (1 - face)
    c = L.mix(c, (10, 8, 8), L.step(0.050, 0.012, d + 0.014 * n) * 0.9)
    c = L.mix(c, (224, 78, 22), L.step(0.0115, 0.0060, d + 0.006 * n) * 0.95)
    c = L.mix(c, (255, 190, 92), L.step(0.0055, 0.0020, d + 0.004 * n))
    return L.mix(c, (30, 22, 22), L.step(1.9, 2.1, t.G)), h


def armes_braise():
    w = Perso('arme')

    def garde(b):
        for s in (-1, 1):
            L.tube(b, 'metal_garde', [(0, 0.098, 0), (s * 0.050, 0.096, 0), (s * 0.100, 0.106, 0), (s * 0.128, 0.132, 0)], [0.0130, 0.0110, 0.0100, 0.0030], 8, n=11, flat=0.85)
            L.tube(b, 'metal_garde', [(s * 0.060, 0.100, 0), (s * 0.070, 0.128, 0), (s * 0.064, 0.150, 0)], [0.0070, 0.0055, 0.0012], 6, n=6)
        K.dome(b, 'metal_garde', (0, 0.100, -0.008), (0, 0, -1), 0.020, 0.6, 10, 2)
        K.dome(b, 'metal_garde', (0, 0.100, 0.008), (0, 0, 1), 0.020, 0.6, 10, 2)
        for z in (-0.0074, 0.0074):   # gorge ardente
            P = np.array([[(-0.0085 * w_, y, np.sign(z) * h_), (0.0085 * w_, y, np.sign(z) * h_)] for y, h_, w_ in ((0.790, 0.0056, 0.15), (0.660, 0.0062, 0.8), (0.420, 0.0069, 1.0), (0.130, 0.0077, 1.0))])
            H.coque(b, 'lueur_braise', P, 0.0012, (0, 0, np.sign(z)))

    def pommeau(b):
        for k in range(6):
            a = k / 6 * math.tau
            w_ = np.array([math.sin(a), 0, math.cos(a)])
            L.tube(b, 'metal_garde', [np.array([0, y, 0]) + w_ * r for y, r in ((-0.198, 0.010), (-0.216, 0.026), (-0.240, 0.028), (-0.262, 0.010))], 0.0042, 5, n=7)
        K.ball(b, 'lueur_braise', (0, -0.229, 0), 0.0215, rows=5, sides=8)
        K.dome(b, 'metal_garde', (0, -0.260, 0), (0, -1, 0), 0.013, 0.8, 8, 2)
    epee(w, garde, pommeau, lame='metal_lame', half=0.054)
    w.paint(cuir_poignee=E.cuir((24, 18, 17), (66, 46, 36), seed=3), lueur_braise=lambda t: E.fournaise(t, 3, size=14),
            metal_garde=lambda t: E.laiton(t, (66, 34, 20), (186, 108, 62), seed=4, verdigris=0.0))
    w.paint(metal_lame=lambda t: E.fil(t, (16, 16, 19), (96, 94, 98), long=1.045, seed=5, rust=0.0, notch=0.3))
    s = Perso('bouclier')
    b = L.Kitbag()
    R.ecu(b, 'metal_ecu', R.heater, bulge=0.060, thick=0.014, rim=0.0100, rim_mat='metal_garde', keel=0.012, rows=17)
    face = lambda x, y, out=0.0: np.array([x, y, -0.060 * (1 - (x / 0.335) ** 2) - 0.012 * max(0, 1 - abs(x) / 0.06) - out])
    # la tour en relief, ses meurtrières et sa porte ardentes, la flamme au sommet
    def plaque(x0, x1, y0, y1, out, mat, thick=0.012):
        H.coque(b, mat, np.array([[face(x, y, out) for x in np.linspace(x0, x1, 5)] for y in np.linspace(y1, y0, 4)]), thick, (0, 0, -1))
    plaque(-0.074, 0.074, -0.215, 0.085, 0.012, 'metal_garde')
    plaque(-0.104, 0.104, -0.262, -0.215, 0.015, 'metal_garde')
    plaque(-0.094, 0.094, 0.085, 0.112, 0.015, 'metal_garde')
    for x in (-0.082, -0.030, 0.030, 0.082):
        plaque(x - 0.014 if abs(x) > 0.05 else x - 0.012, x + 0.014 if abs(x) > 0.05 else x + 0.012, 0.112, 0.146, 0.015, 'metal_garde')
    for x, y, h in ((-0.036, 0.010, 0.026), (0.036, 0.010, 0.026), (0.0, -0.052, 0.026)):
        plaque(x - 0.0065, x + 0.0065, y - h, y + h, 0.0140, 'lueur_braise', 0.003)
    door = [(0.030 * math.sin(a), -0.150 + 0.034 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 7)]
    H.coque(b, 'lueur_braise', np.array([[face(x, y, 0.0140) for x, y in door], [face(x, -0.214, 0.0140) for x, _ in door]]), 0.003, (0, 0, -1))
    for k, (x, h, w_) in enumerate(((0.0, 0.175, 0.060), (-0.044, 0.120, 0.044), (0.046, 0.128, 0.044))):
        R.flamme(b, 'lueur_flamme', face(x, 0.108, 0.012), h, w_, k + 2)
    for y in (0.300, 0.150, 0.0, -0.140, -0.270):
        for sg in (-1, 1):
            x = sg * (R.heater(y) - 0.032)
            K.dome(b, 'metal_garde', face(x, y), (sg * 0.2, 0, -1), 0.0115, 0.6, 8, 2)
    s.bag('bouclier', b, 42)
    s.paint(metal_ecu=lambda t: E.acier(t, rust=0.12, seed=3, soot=0.5, **BLACK), metal_garde=w.recipes['metal_garde'], lueur_braise=w.recipes['lueur_braise'], cuir_enarme=E.cuir((44, 32, 24), (92, 66, 46)))
    s.tile(lueur_flamme=T.Swatch(E.flamme_tile(), 0.16, 0.10, 0.8, unit=True, shade=1.0))
    return w, s


# --- 11.3 : la garde corbeau ------------------------------------------------------------------------

CRIMSON = ((52, 11, 15), (112, 30, 32))


def corbeau(x, y, spread_=1.0):
    """Corbeau aux ailes déployées, de face, tête tournée : part de fil (0 à 1) dans un carré -1..1."""
    p = np.stack([x, y, x * 0], 1).astype(F)
    out = np.full(len(x), 9.0, F)

    def leaf(a, b, w, bend=0.0):
        a, b = np.array([a[0], a[1], 0.0]), np.array([b[0], b[1], 0.0])
        m = (a + b) / 2 + np.array([-(b - a)[1], (b - a)[0], 0]) * bend
        line = L.spline([a, m, b], 9)
        d, s = L.seg_dist(p, np.asarray(line, F))
        u = s / max(float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum()), 1e-6)
        return d - w * np.interp(u, [0, 0.25, 0.75, 1.0], [0.62, 1.0, 0.85, 0.08])

    def ell(c, r):
        return (np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2) - 1) * min(r)
    parts = [ell((0, -0.02), (0.150, 0.300)), ell((0.0, 0.26), (0.105, 0.150)), ell((0.035, 0.42), (0.110, 0.095)), leaf((0.09, 0.445), (0.34, 0.385), 0.052, -0.10)]
    for s in (-1, 1):
        parts.append(leaf((s * 0.08, 0.20), (s * 0.60 * spread_, 0.66), 0.085, s * 0.16))
        for k in range(7):
            f = k / 6
            root = (s * (0.60 - 0.46 * f) * spread_, 0.62 - 0.40 * f)
            tip = (s * (1.0 - 0.52 * f ** 1.4) * spread_, 0.52 - 0.86 * f ** 0.85)
            parts.append(leaf(root, tip, 0.066, -s * 0.08))
        parts.append(leaf((s * 0.055, -0.26), (s * 0.12, -0.50), 0.024))
        for q in (-0.07, 0.0, 0.07):
            parts.append(leaf((s * 0.12, -0.48), (s * 0.12 + q, -0.60), 0.016))
    for k in (-2, -1, 0, 1, 2):
        parts.append(leaf((k * 0.035, -0.26), (k * 0.105, -0.90 + 0.05 * abs(k)), 0.058))
    for d in parts:
        out = np.minimum(out, d)
    eye = np.hypot(x - 0.055, y - 0.440) - 0.022
    return L.step(0.012, -0.012, out) * L.step(-0.006, 0.012, eye)


def plumes(bag, mat, field, rows, normals_up=0.0, seed=1, center=(0.0, 0.01), lift=0.006, tilt=0.35, both=False):
    """Rangs de plumes posées sur un volume. rows : (hauteur ou rayon, angle début, angle fin,
    nombre, longueur, largeur). Du bas vers le haut."""
    rnd = random.Random(seed)
    for y, a0, a1, count, long, wide in rows:
        for j in range(count):
            a = a0 + (a1 - a0) * (j + 0.5 + rnd.uniform(-0.15, 0.15)) / count
            q = field.around(y + rnd.uniform(-0.008, 0.008), a, center)
            if q is None:
                continue
            n = L.unit(field.normal(np.array([q]), 0.02)[0].astype(float))
            w = np.array([math.sin(a), 0, -math.cos(a)])
            down = np.array([0, -1.0, 0]) + w * 0.10
            way = L.unit(down - n * (down @ n) + n * tilt * 0.5)
            side = np.cross(way, n)
            way = L.unit(way + side * rnd.uniform(-0.16, 0.16))
            W.feather(bag, mat, q + n * lift, way, n, long * rnd.uniform(0.88, 1.12), wide * rnd.uniform(0.9, 1.1), 0.10, 5, rnd, both=both)


def trois():
    fresh()
    p = Perso('corps')
    body = C.tronc(carrure=0.95, poitrine=0.98, taille=0.88, hanches=0.98, femme=True)
    # Haubert de mailles, puis cotte d'armes cramoisie fendue devant et derrière
    _, mail = H.couche(B.jupe(body.copy(), 0.95, 0.585, (0.172, 0.140), (0.215, 0.185), 9, 0.006, 2, slit=0.0), None, 0.006, 'x', 'x', 1, lambda q, n: 0.0014 * L.fbm(q, 18, 2, 3), mesh=False)
    _, coat = H.couche(B.jupe(body.copy(), 0.96, 0.470, (0.172, 0.140), (0.270, 0.240), 10, 0.016, 5, slit=0.30, back=0.28), None, 0.011, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.004, 7, 3), mesh=False)
    B.haut_bas(p, coat, 'cotte', 'drap_cotte', (2300, 3000))
    low = mail.copy()
    low.shape(lambda X, Y, Z: Y - F(0.80), [a[0] for a in low.ax], [a[-1] for a in low.ax], 0.003, 'keep')
    skirt = low.object('haubert_bas', 'maille_corps', 700)
    L.cull(skirt, lambda q: q[:, 1] > 0.72)
    p.put('bassin', skirt)
    R.col_maille(p, coat, low=1.420, wide=0.100, tris=500, point=0.0, thick=0.004)
    bag = L.Kitbag()
    # Mantelet de plumes : trois rangs aux épaules, grande cape de rémiges au dos
    back = math.pi
    wings = L.Kitbag()
    plumes(wings, 'plume_longue', coat, [(1.060, back - 0.62, back + 0.62, 7, 0.300, 0.062), (1.150, back - 0.72, back + 0.72, 8, 0.280, 0.060), (1.235, back - 0.86, back + 0.86, 10, 0.240, 0.056), (1.310, back - 1.02, back + 1.02, 12, 0.200, 0.050)], seed=3, lift=0.010, tilt=0.42)
    def shoulders(q):
        return (1 - np.sqrt((q[:, 0] / 0.262) ** 2 + ((q[:, 2] - 0.012) / 0.190) ** 2)) * 0.10 / 0.012
    cloak, mf = H.couche(coat, shoulders, 0.012, 'mantelet', 'drap_noir', 900, lo=(-0.32, 1.25, -0.30), hi=(0.32, 1.56, 0.30))
    p.put('torse', cloak)
    rnd = random.Random(8)
    for r, count, long, wide in ((0.225, 34, 0.125, 0.046), (0.190, 32, 0.120, 0.044), (0.155, 28, 0.110, 0.042), (0.122, 24, 0.095, 0.038), (0.094, 18, 0.075, 0.034)):
        for j in range(count):
            a = (j + 0.5 * (int(r * 1000) % 2) + rnd.uniform(-0.12, 0.12)) / count * math.tau
            q = mf.top(r * math.sin(a) * 1.10, 0.012 - r * math.cos(a) * 0.80)
            if q is None or q[1] < 1.20:
                continue
            m = L.unit(mf.normal(np.array([q]), 0.03)[0].astype(float))
            out = np.array([math.sin(a) * 1.1, -0.45, -math.cos(a) * 0.9])
            way = L.unit(L.unit(out - m * (out @ m)) + m * 0.16 + np.array([rnd.uniform(-0.12, 0.12), 0, rnd.uniform(-0.12, 0.12)]))
            W.feather(wings, 'plume_courte', q + m * 0.004, way, m, long * rnd.uniform(0.9, 1.1), wide, 0.34, 5, rnd)
    p.bag('torse', wings, 80, False)
    # Fermail : serres d'argent et grenat, chaînette
    c = mf.front(0.0, 1.372) + np.array([0, 0, -0.012])
    n = L.unit(np.array([0, 0.35, -1.0]))
    K.dome(bag, 'metal_vieil', c + n * 0.010, n, 0.026, 0.35, 14, 2)
    K.dome(bag, 'lueur_grenat', c + n * 0.016, n, 0.0120, 0.8, 10, 2)
    for k in range(5):
        a = (k - 2) * 0.62
        d = np.array([math.sin(a), -math.cos(a), 0]) if k != 9 else None
        L.tube(bag, 'metal_vieil', [c + n * 0.016 + d * 0.022, c + n * 0.022 + d * 0.031, c + n * 0.024 + d * 0.018, c + n * 0.027 + d * 0.010], [0.0060, 0.0056, 0.0040, 0.0010], 6, n=8)
    for side in (-1, 1):
        q = coat.front(side * 0.092, 1.368)
        K.dome(bag, 'metal_vieil', q + n * 0.012, n, 0.014, 0.5, 10, 2)
        P = L.spline([c + n * 0.012 + (side * 0.024, -0.004, 0), (c + q) / 2 + (0, -0.026, -0.014), q + n * 0.014], 9)
        K.chain(bag, 'metal_vieil', P, 0.020, 0.0026, None, 7, 4)
    # Tresse noire sur l'épaule
    W.braid(bag, 'poil_tresse', [(0.068, 1.500, 0.045), (0.105, 1.452, 0.000), (0.112, 1.405, -0.085), (0.104, 1.310, -0.150), (0.098, 1.210, -0.156), (0.100, 1.120, -0.148)], 0.040, 8, tie='metal_argent', sides=5)
    p.bag('torse', bag, 50)
    # Ceinture à double tour, fermoir en crâne de corbeau, pans
    low = L.Kitbag()
    B.ceinture(p, coat, 0.955, 0.034, boucle=None, bag=low, lift=0.004, thick=0.007)
    info = K.strap(low, 'cuir_ceinture', coat, K.ring(coat, 0.905, 44, tilt=0.034), 0.030, 0.007, lift=0.006, n=44, closed=True, smooth=4)
    for at, m, t, s in K.along(info, 0.075):
        K.dome(low, 'metal_argent', at, m, 0.0066, 0.6, 6, 1)
    c = coat.front(0.0, 0.930)
    f = np.array([0, 0, -1.0])
    K.ball(low, 'metal_argent', c + f * 0.014 + (0, 0.008, 0), 0.030, rows=6, sides=10, squash=0.92)
    L.tube(low, 'metal_argent', [c + f * 0.030 + (0, 0.004, 0), c + f * 0.046 + (0, -0.018, 0), c + f * 0.044 + (0, -0.046, 0), c + f * 0.032 + (0, -0.066, 0)], [0.0190, 0.0140, 0.0085, 0.0012], 8, n=10)
    for side in (-1, 1):
        K.dome(low, 'lueur_grenat', c + f * 0.036 + (side * 0.0150, 0.014, 0), (side * 0.6, 0.1, -1), 0.0072, 0.7, 8, 1)
    for k, (x, long) in enumerate(((-0.020, 0.230), (0.022, 0.185))):
        H.pan(low, 'cuir_ceinture', coat, x * 5, 0.900, 0.900 - long, 0.026, 0.020, 0.030, 6, 3, 0.005, 0.004, 1.0, 0.0, k + 2, point=0.016)
    p.bag('bassin', low, 50)
    # Bras : mailles, plumes d'acier, canons gravés, gants
    arm = B.manche(p, gros=1.0, femme=True, ampleur=0.006, amp=0.003, mat='maille_manche', room=0.05, tris=700)
    fore = B.avant_manche(p, gros=1.02, femme=True, ampleur=0.004, amp=0.004, mat='cuir_manche')
    b = L.Kitbag()
    rnd = random.Random(4)
    for y, r, count, long, wide, up in ((-0.045, 0.092, 7, 0.115, 0.050, 0.0), (-0.012, 0.096, 7, 0.110, 0.050, 0.25), (0.026, 0.088, 6, 0.100, 0.048, 0.55), (0.060, 0.062, 5, 0.085, 0.044, 0.85)):
        for j in range(count):
            a = math.pi / 2 + (j - (count - 1) / 2) / count * 3.05
            w = np.array([math.sin(a), 0, -math.cos(a)])
            n = L.unit(w + np.array([0, up, 0]))
            q = np.array([0, y, 0]) + w * r
            W.feather(b, 'metal_plume', q, np.array([0, -1.0, 0]) + w * (0.10 + up * 0.75), n, long, wide, 0.16, 5, rnd, both=True)
    p.bag('bras_d', b, 60, False)
    b = L.Kitbag()
    R.coudiere(b, 'metal_gris', 0.071, rim_mat='metal_argent')
    G = R.canon(b, 'metal_gris', fore, (-0.040, -0.080, -0.140, -0.190), 0.006, 'metal_argent', flare=0.012)
    for k, a in enumerate((1.05, 1.57, 2.09)):   # trois plumes couchées sur le canon
        w = np.array([math.sin(a), 0, -math.cos(a)])
        q = H._around(fore, -0.180, a, (0, -0.012), 0.010)
        W.feather(b, 'metal_plume', q, np.array([0, 1.0, 0]) + w * 0.10, w, 0.150 - 0.02 * abs(k - 1), 0.036, -0.02, 5, rnd, both=True)
    p.bag('avant_bras_d', b, 50, True)
    fist, marks = B.main(p, gros=1.0, femme=True, gant=True)
    thigh, boot, foot = B.jambes(p, 0.93, 'drap_braies', haut=0.030, revers=0.0, sangles=0, ampleur=0.007, amp=0.005)
    b = L.Kitbag()
    R.genouillere(b, 'metal_gris', 0.084, rim_mat='metal_argent')
    G = H.grille(boot, (-0.060, -0.120, -0.190, -0.265, -0.310), np.linspace(-1.15, 1.15, 9), 0.006, (0, 0.010), lambda i, a: 0.007 * math.exp(-(a / 0.24) ** 2) + (0.010 if i == 0 else 0) * math.exp(-(a / 0.5) ** 2))
    N = H.coque(b, 'metal_gris', G, 0.004)
    H.jonc(b, 'metal_argent', G, N, 0.0030)
    for k in range(3):
        a = (k - 1) * 0.42
        q = H._around(boot, -0.300, a, (0, 0.010), 0.013)
        w = np.array([math.sin(a), 0, -math.cos(a)])
        W.feather(b, 'metal_plume', q, np.array([0, 1.0, 0]), w, 0.215 - 0.05 * abs(k - 1), 0.044, -0.01, 5, rnd, both=True)
    for y in (-0.150, -0.245):
        K.strap(b, 'cuir_sangle', boot, K.ring(boot, y, 22, (0, 0.01)), 0.018, 0.0050, lift=0.001, n=20, closed=True, smooth=2)
    p.bag('tibia_d', b, 50, True)
    # Tête : visage pâle, khôl, casque à bec relevé
    v = V.Visage(femme=True, largeur=0.97, longueur=0.97, machoire=0.90, menton=0.92, pommettes=1.10, joues=0.05, nez=0.90, nez_large=0.92, bosse=0.15, arcade=0.6, oeil=1.06, pente=0.10, ouvert=0.44, froncement=0.10, rides=0.05, levres=1.05, bouche=0.94, sourire=0.02, oreilles=0.5, poches=0.1)
    p.put('tete', v.skin(tris=4400))
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0018)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.cheveux(v, 'chevelure', 'poil_tete', 0.010, 900, 2, way=lambda x, y, f: (x * 6, 0.2 - 1.2 * L.step(0.03, -0.02, y), x * 0 + 0.8))[0])
    helm, visor = casque_corbeau()
    p.put('tete', helm.object('casque', 'metal_casque', 2300, lambda q: np.where(q[:, 2] < -0.02, 0.6, 1.0)), visor.object('bec', 'metal_bec', 1300, lambda q: np.where(q[:, 2] < -0.16, 0.5, 1.0)))
    b = L.Kitbag()
    for side in (-1, 1):   # œil de grenat cerclé, charnière
        at = visor.settle([(side * 0.080, 1.782, -0.118)])[0]
        m = L.unit(visor.normal(np.array([at]), 0.012)[0].astype(float))
        K.dome(b, 'lueur_grenat', at, m, 0.0088, 0.75, 10, 2)
        t1 = L.unit(np.cross(m, [0, 1, 0]))
        t2 = np.cross(m, t1)
        K.closed_tube(b, 'metal_argent', [at + m * 0.002 + (t1 * math.cos(a) + t2 * math.sin(a)) * 0.0108 for a in np.arange(14) / 14 * math.tau], 0.0030, 5, m)
        K.dome(b, 'metal_argent', helm.settle([(side * 0.118, 1.690, 0.004)])[0], (side, 0, 0), 0.017, 0.45, 12, 2)
    hair = L.Kitbag()
    rnd = random.Random(6)
    for k in range(13):   # huppe de plumes couchées vers l'arrière
        a = (k - 6) / 6
        base_ = helm.settle([(a * 0.066, 1.800 - 0.040 * a * a, 0.020 + 0.012 * (k % 2))])[0]
        m = L.unit(helm.normal(np.array([base_]), 0.012)[0].astype(float))
        W.feather(hair, 'plume_longue', base_ - m * 0.004, (a * 0.55, 0.42 - 0.35 * abs(a), 1.0), m, 0.200 - 0.050 * abs(a), 0.044, 0.34, 6, rnd, both=True)
    for side in (-1, 1):   # mèches échappées
        W.locks(hair, 'poil_meche', [[v.at(side * 0.060, 0.030, 0.050), v.at(side * 0.068, -0.020, 0.052), v.at(side * 0.064, -0.070, 0.050), v.at(side * 0.070, -0.112, 0.056)]], 0.012, (side, 0, 0), n=8)
    p.bag('tete', hair, 70, False)
    p.bag('tete', b, 50)
    p.cache('chevelure', lambda q: helm.value(q) < -0.004)
    p.cache('peau_tete', lambda q: q[:, 2] > 0.012 + 0.03 * (q[:, 1] < 1.53))
    p.cache('avant_d', lambda q: (q[:, 1] < -0.060) & (q[:, 1] > -0.176))
    # --- Peinture
    black_plume = E.uni((20, 20, 26))
    p.paint(drap_noir=E.uni((15, 14, 18)), drap_cotte=cotte_corbeau, maille_corps=lambda t: E.maille(t, seed=1, rust=0.05), maille_manche=lambda t: E.maille(t, seed=2, rust=0.05, radius=0.062),
            cuir_manche=E.cuir((22, 20, 22), (62, 54, 54), seed=3), cuir_gant=E.cuir((22, 19, 20), (66, 54, 50), seed=6), cuir_ceinture=E.cuir((26, 20, 18), (74, 54, 42), width=0.030),
            cuir_sangle=E.cuir((26, 20, 18), (74, 54, 42), width=0.018), cuir_botte=B.cuir_botte((22, 19, 20), (64, 54, 50), amount=0.55), drap_braies=lambda t: E.drap(t, (20, 19, 22), (52, 48, 52), 7, dirt=0.3),
            poil_tete=E.poil((10, 10, 13), (30, 29, 34), (74, 76, 92), (0, -0.4, 1), seed=2), lueur_grenat=grenat,
            metal_argent=lambda t: E.acier(t, (36, 36, 42), (138, 138, 148), rust=0.0, seed=4, polish=1.0), metal_bec=lambda t: plumes_gravees(t, *E.acier(t, (13, 13, 17), (92, 94, 106), rust=0.0, seed=6, polish=1.1)),
            metal_casque=lambda t: plumes_gravees(t, *E.acier(t, (16, 16, 20), (100, 102, 114), rust=0.04, seed=5, polish=1.1)))
    metaux(p, dict(dark=(20, 20, 25), light=(112, 114, 126)), gris=(0.05, 1.05), vieil=(0.0, 0.8))
    tile = lambda seed, sheen: W.feather_tile((8, 8, 11), (26, 26, 33), (12, 12, 16), (72, 70, 74), seed, sheen)
    p.tile(plume_longue=T.Swatch(tile(3, (58, 62, 98)), 0.26, 0.075, 1.3, unit=True), plume_courte=T.Swatch(tile(7, (66, 56, 92)), 0.12, 0.052, 1.8, unit=True),
           metal_plume=T.Swatch(W.feather_tile((22, 22, 27), (74, 76, 86), (150, 152, 162), (176, 176, 184), 5), 0.12, 0.050, 2.0, unit=True),
           poil_tresse=T.Swatch(M.strand_tile((8, 8, 10), (28, 27, 32), (70, 70, 84), 3, 16), 0.30, 0.04, 1.6, unit=True), poil_meche=W.strands((8, 8, 10), (28, 27, 32), (70, 70, 84), 4, 14, wide=0.03, long=0.16))
    p.finesse('maille', 1.4)
    p.finesse('casque', 1.4)
    p.finesse('bec', 1.4)
    B.peindre_tete(p, v, 'pale', (128, 142, 152), 0.35, seed=5, brow=(24, 22, 24), brow_thick=1.05, ruddy=0.55, dirt=0.10, eye_shadow=0.55, freckles=0.0, lips=0.75, scars=[([(0.050, -0.012, 0.080), (0.046, -0.034, 0.082), (0.036, -0.052, 0.084)], 0.0020)])
    return p, *armes_corbeau()


def plumes_gravees(t, c, h):
    """Rangs de plumes gravées à la pointe sur le casque et la nuque du bec, liseré clair."""
    P = t.P
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a = np.arctan2(x, -(z - 0.016)) * 0.125          # le tour, en mètres
    row = 0.030
    v = (y + 0.35 * z) / row
    out = np.zeros(len(t), F)
    for k in (0, 1):                                 # deux rangs qui se recouvrent, en quinconce
        r = np.floor(v) - k
        u = a / 0.024 + 0.5 * (r % 2)
        du = np.abs(u - np.floor(u) - 0.5) * 2       # 0 au rachis, 1 au bord
        f = v - r                                    # 0 : pointe de la plume, 1 : sa base
        edge = np.sqrt(np.clip(1 - (1 - np.clip(f, 0, 1)) ** 2.2, 0, 1)) * 0.98
        line = np.exp(-(((du - edge) * 0.012 / 0.0010) ** 2))
        shaft = np.exp(-((du * 0.012 / 0.0009) ** 2)) * (f > 0.12)
        barb = 0.35 * (0.5 + 0.5 * np.sin((f * row + du * 0.010) * 2600)) * t.fine(0.0026) * (du < edge)
        mine = (du < edge) & (out == 0) if k else du < edge
        out = np.where(mine | (line > 0.4), np.maximum(line, np.maximum(shaft, barb * 0.6)), out)
    keep = L.step(-0.085, -0.050, z) * L.step(1.500, 1.520, y)
    keep = keep * L.step(-150, -20, t.C2)
    out = out * keep * t.fine(0.004)
    c = c * (1 - 0.55 * out)[:, None]
    lip = L.step(60, 260, t.C1)
    return L.mix(c, np.minimum(c * 1.7 + 26, 255), lip * 0.55), h - 0.0010 * out


def grenat(t):
    """Grenat en cabochon : profond, un reflet en haut, la lumière ramassée en bas."""
    n = L.pmap(lambda p: L.fbm(p, 90, 2, 3), t.P)
    top = t.N @ L.unit(np.array([-0.30, 0.72, -0.62])).astype(F)
    c = L.mix((44, 3, 7), (142, 12, 18), np.clip(0.42 + 0.35 * top + 0.45 * n, 0, 1))
    c = L.mix(c, (214, 40, 32), 0.75 * np.clip(-top - 0.15, 0, 1) ** 1.5)
    return L.mix(c, (255, 196, 186), 0.90 * L.step(0.945, 0.985, top)), np.zeros(len(t), F)


def cotte_corbeau(t):
    """Drap cramoisi : corbeau noir brodé sur la poitrine, galon noir et argent en bas."""
    P = t.P
    c, h = E.drap(t, *CRIMSON, seed=9, dirt=0.22, worn=0.35, mud=(0.60, 0.44))
    front = (P[:, 2] < 0) & (P[:, 1] > 0.98)
    m = np.zeros(len(t), F)
    i = np.nonzero(front)[0]
    if len(i):
        m[i] = corbeau(P[i, 0] / 0.150, (P[i, 1] - 1.185) / 0.150)
    thread = (0.84 + 0.24 * np.sin((P[:, 0] + P[:, 1]) * 1500) * t.fine(0.004))[:, None]
    c = L.mix(c, np.array([24, 21, 26], F) * thread, m * 0.95)
    d = P[:, 1] - 0.470
    band = L.step(0.045, 0.042, d) * L.step(0.006, 0.009, d)
    a = np.arctan2(P[:, 0], -P[:, 2]) * 0.25
    x = np.abs(((a / 0.036) % 1) - 0.5) * 2
    y = np.abs(d - 0.0255) / 0.0175
    los = L.step(0.10, 0.02, np.abs(x - (1 - y))) * (y < 1)
    c = L.mix(c, L.mix(np.array([22, 20, 24], F), np.array([176, 174, 176], F), los) * thread, band)
    return c, h + 0.0009 * m + 0.0010 * band


def casque_corbeau():
    """Bassinet ouvert et son mézail en tête de corbeau, relevé au-dessus du front."""
    f = L.Field(L.ticks(-0.150, 0.150, 0.0026 * STEP), L.ticks(1.480, 1.840, 0.0026 * STEP), L.ticks(-0.165, 0.180, 0.0026 * STEP))
    f.ell((0, 1.676, 0.016), (0.112, 0.132, 0.136), 0.01)
    f.ell((0, 1.590, 0.030), (0.108, 0.090, 0.120), 0.03)
    f.shape(lambda X, Y, Z: F(1.512) + 0.10 * np.clip(-Z, 0, 1) - Y, (-0.2, 1.4, -0.2), (0.2, 1.9, 0.2), 0.004, 'keep')

    def face(X, Y, Z):   # ouverture du visage en ogive
        w = np.interp(Y, [1.44, 1.56, 1.66, 1.712, 1.728], [0.062, 0.070, 0.070, 0.044, 0.0]).astype(F)
        return np.maximum(np.maximum(np.abs(X) - w, Z + F(0.010)), Y - F(1.728))
    f.shape(face, (-0.16, 1.45, -0.2), (0.16, 1.80, 0.02), 0.004, 'cut')
    f.shape(lambda X, Y, Z: (np.sqrt((X / 0.0985) ** 2 + ((Y - 1.640) / 0.125) ** 2 + ((Z - 0.016) / 0.122) ** 2) - 1) * 0.0985, (-0.16, 1.45, -0.2), (0.16, 1.80, 0.2), 0.003, 'cut')

    def work(p, n):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        w = np.interp(y, [1.44, 1.56, 1.66, 1.712, 1.728], [0.062, 0.070, 0.070, 0.044, 0.0])
        d = np.maximum(np.maximum(np.abs(x) - w, z + 0.010), y - 1.728)
        rim = 0.0030 * L.step(0.014, 0.010, d) * L.step(0.0, 0.002, d)
        comb = 0.010 * np.exp(-(x / 0.012) ** 2) * L.step(1.70, 1.75, y)
        return rim + comb * (z > -0.08)
    f.push(work, (-0.15, 1.48, -0.165), (0.15, 1.84, 0.18), 0.04)
    g = L.Field(L.ticks(-0.140, 0.140, 0.0024 * STEP), L.ticks(1.655, 1.900, 0.0024 * STEP), L.ticks(-0.305, 0.040, 0.0024 * STEP))
    # crâne de l'oiseau posé sur le front, bec long et courbé
    g.ell((0, 1.770, -0.060), (0.104, 0.074, 0.092), 0.02, (0.30, 0, 0))
    g.path([(0, 1.776, -0.105), (0, 1.792, -0.160), (0, 1.788, -0.210), (0, 1.764, -0.258), (0, 1.728, -0.276)], [0.066, 0.052, 0.040, 0.021, 0.0028], 0.022, 30, flat=((1, 0, 0), 0.66))
    for side in (-1, 1):
        g.path([(side * 0.112, 1.700, 0.008), (side * 0.112, 1.728, -0.026), (side * 0.092, 1.765, -0.062)], [0.0110, 0.0150, 0.0260], 0.016, 12, flat=((1, 0, 0), 0.5))
    g.shape(lambda X, Y, Z: (np.sqrt((X / 0.1125) ** 2 + ((Y - 1.676) / 0.1325) ** 2 + ((Z - 0.016) / 0.1365) ** 2) - 1) * 0.112, (-0.14, 1.65, -0.2), (0.14, 1.90, 0.05), 0.003, 'cut')

    def beak(p, n):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        k = np.clip((-0.105 - z) / 0.17, 0, 1)
        axis = np.interp(-z, [0.10, 0.16, 0.21, 0.258, 0.276], [1.772, 1.782, 1.776, 1.750, 1.722])
        slit = -0.0050 * np.exp(-(((y - axis + 0.010 - 0.004 * k) / 0.0030) ** 2)) * L.step(0.004, 0.012, x) * (z < -0.095)   # commissure du bec
        ridge = 0.0045 * np.exp(-(x / 0.0085) ** 2) * (n[:, 1] > 0.1) * (z < -0.06)
        brow = 0.0070 * np.exp(-(((y - 1.803 + 0.25 * (z + 0.118)) / 0.0075) ** 2)) * np.exp(-(((z + 0.118) / 0.040) ** 2)) * (x > 0.03)
        quills = 0.0022 * np.sin((np.arctan2(p[:, 1] - 1.77, x) * 9 + z * 90)) * L.step(-0.060, -0.030, z)
        return slit + ridge + brow + quills
    g.push(beak, (-0.14, 1.655, -0.305), (0.14, 1.90, 0.04), 0.03)
    g.stroke([(0.0175, 1.812, -0.166), (0.0185, 1.806, -0.188)], 0.0055, 0.0050, 0.0, 0.5, both=True)   # narines
    return f, g


def armes_corbeau():
    w = Perso('arme')
    rnd = random.Random(2)
    b = L.Kitbag()
    p = w
    p.put('arme', R.lame_epee('lame', 'metal_lame', 0.044, tip=0.22, thick=0.010))
    R.poignee(b, 'cuir_poignee', r=0.0140)
    for s in (-1, 1):   # garde : deux ailes ouvertes
        L.tube(b, 'metal_garde', [(0, 0.098, 0), (s * 0.045, 0.106, 0), (s * 0.088, 0.128, 0)], [0.0130, 0.0100, 0.0040], 8, n=8, flat=0.8)
        for k in range(5):
            f = k / 4
            for z in (-1, 1):
                W.feather(b, 'metal_plume', (s * (0.020 + 0.058 * f), 0.100 + 0.022 * f, z * 0.005), (s * (0.55 + 0.75 * f), -0.55 + 1.05 * f, 0), (0, 0, z), 0.070 + 0.026 * f, 0.026, 0.05, 4, rnd)
    K.dome(b, 'metal_garde', (0, 0.100, -0.008), (0, 0, -1), 0.018, 0.55, 10, 2)
    K.dome(b, 'metal_garde', (0, 0.100, 0.008), (0, 0, 1), 0.018, 0.55, 10, 2)
    K.ball(b, 'lueur_grenat', (0, -0.232, 0), 0.0200, rows=5, sides=8)
    for k in range(4):   # pommeau : serres sur un grenat
        a = (k + 0.5) / 4 * math.tau
        w_ = np.array([math.sin(a), 0, math.cos(a)])
        L.tube(b, 'metal_garde', [np.array([0, y, 0]) + w_ * r for y, r in ((-0.196, 0.009), (-0.212, 0.022), (-0.234, 0.0245), (-0.252, 0.012))], [0.0060, 0.0052, 0.0042, 0.0010], 5, n=7)
    w.bag('arme', b, 50)
    silver = lambda t: E.acier(t, (40, 40, 46), (150, 150, 158), rust=0.0, seed=4, polish=1.0)
    w.paint(metal_lame=lambda t: E.fil(t, (40, 42, 50), (168, 172, 184), long=1.045, seed=8, rust=0.0, notch=0.3), cuir_poignee=E.cuir((24, 18, 18), (66, 46, 40), seed=3), metal_garde=silver, lueur_grenat=grenat)
    w.tile(metal_plume=T.Swatch(W.feather_tile((60, 60, 68), (128, 130, 140), (190, 190, 198), (206, 206, 212), 5), 0.10, 0.030, 1.6, unit=True))
    s = Perso('bouclier')
    b = L.Kitbag()
    R.ecu(b, 'metal_champ', R.heater, bulge=0.055, thick=0.014, rim=0.0095, rim_mat='metal_garde', keel=0.008, rows=17)
    for y in (0.330, 0.180, 0.030, -0.120, -0.250):
        for sg in (-1, 1):
            x = sg * (R.heater(y) - 0.030)
            K.dome(b, 'metal_garde', (x, y, -0.055 * (1 - (x / 0.335) ** 2) - 0.008 * max(0, 1 - abs(x) / 0.06)), (sg * 0.2, 0, -1), 0.0090, 0.6, 7, 1)
    K.dome(b, 'lueur_grenat', (0.0145, 0.1635, -0.0625), (0, 0, -1), 0.0085, 0.6, 8, 1)
    s.bag('bouclier', b, 42)

    def field_(t):
        c, h = E.drap(t, (42, 10, 14), (94, 24, 28), 4, weave=0.001, dirt=0.2, worn=0.25)
        P = t.P
        r = L.pmap(lambda q: L.fbm(q, 24, 3, 6), P)
        d = np.interp(P[:, 1], np.linspace(-0.45, 0.375, 40), [R.heater(y) for y in np.linspace(-0.45, 0.375, 40)]) - np.abs(P[:, 0])
        d = np.minimum(d, 0.375 - P[:, 1])
        m = corbeau(P[:, 0] / 0.262, (P[:, 1] - 0.045) / 0.262, 0.98) * (P[:, 2] < 0)
        c = L.mix(c, np.array([20, 19, 25], F) * (1 + 0.5 * r)[:, None], m)
        c = L.mix(c, (22, 20, 25), L.step(0.052, 0.049, d))
        c = L.mix(c, (150, 150, 156), L.step(0.0030, 0.0016, np.abs(d - 0.055)))
        chip = L.step(0.36, 0.44, r + 0.35 * L.step(0.06, 0.0, d))
        c = L.mix(c, np.array([112, 112, 118], F) * (1 + 0.4 * r)[:, None], chip * 0.9)
        cut = L.step(0.80, 0.90, L.pmap(lambda q: L.gnoise(q, 9), np.stack([P[:, 0] * 14 + P[:, 1] * 80, P[:, 1] * 9 - P[:, 0] * 8, P[:, 2] * 0], 1).astype(F)))
        c = L.mix(c, (172, 172, 178), cut * 0.7)
        return L.mix(c, (52, 38, 28), (P[:, 2] > 0) * L.step(1.9, 2.1, t.G)), h * 0.3 - 0.0010 * chip - 0.0012 * cut
    s.paint(metal_champ=field_, metal_garde=silver, lueur_grenat=grenat, cuir_enarme=E.cuir((44, 32, 24), (92, 66, 46)))
    return w, s


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
