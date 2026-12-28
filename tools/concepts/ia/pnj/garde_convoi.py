"""PNJ 12, garde du convoi : trois propositions d'Opus.
12.1 Le vieux routier ; 12.2 La muletière ; 12.3 L'éclaireur des neiges."""
import math

import numpy as np

from atelier import *
import armures as R
import attirail as X
import base as B
import couture as J
import coiffes as Q
import habits as H
import membres as C
import poils as W
import teintes as E
import visage as V

IRON = dict(dark=(27, 28, 32), light=(112, 114, 122))
LEAN = L.turn(0, 0, 0.80)   # ce qui pend (-y) part en biais vers +x et vers le talon : juste, lance droite ou couchée


def acier(rust=0.2, polish=1.0, seed=5, **more):
    base = dict(IRON)
    base.update(more)
    return lambda t: E.acier(t, rust=rust, polish=polish, seed=seed, **base)


def lance(p, tete, garni):
    """Lance debout : hampe, fer, puis garni(sac) ajoute lanterne, pennon, liens."""
    b = L.Kitbag()
    R.hampe(b, 'bois_hampe', -0.80, 1.52, 0.0170, seed=3)
    K.rope(b, 'corde_prise', [(0, y, 0) for y in np.linspace(-0.13, 0.13, 3)], 0.0190, 3) if False else R.poignee(b, 'cuir_prise', -0.135, 0.130, 0.0190, 13, 8, 0.0014)
    L.tube(b, 'metal_douille', [(0, -0.80, 0), (0, -0.815, 0), (0, -0.860, 0)], [0.0185, 0.0175, 0.0020], 8)
    garni(b)
    p.bag('arme', b, 45)
    p.put('arme', *tete)
    p.paint(bois_hampe=lambda t: M.bark(t, (62, 44, 30), (120, 90, 60), (40, 28, 20), 3, 60.0, 3.0, 0.35), cuir_prise=E.cuir((40, 28, 22), (92, 64, 44), seed=3), metal_douille=acier(0.3),
            metal_lame=lambda t: E.fil(t, long=0.6, seed=2, rust=0.10, fuller=0.0), corde=lambda t: M.cord(t, (92, 74, 50), (168, 144, 102), 0.0060))
    return p


# --- 12.1 : le vieux routier -------------------------------------------------------------------------

GREEN = ((38, 48, 30), (96, 108, 66))


def un():
    fresh()
    p = Perso('corps')
    body = C.tronc(carrure=1.02, taille=1.10, ventre=0.50)
    quilt = B.matelasse(0.042, 0.0050)
    _, gamb = H.couche(B.jupe(body.copy(), 0.95, 0.555, (0.200, 0.166), (0.262, 0.230), 10, 0.011, 3, slit=0.24), None, 0.013, 'x', 'x', 1, quilt, mesh=False)
    B.haut_bas(p, gamb, 'gambison', 'toile_corps', (2100, 2700))
    arm = B.manche(p, gros=1.04, ampleur=0.015, amp=0.007, mat='toile_manche', room=0.05)
    # Chaperon rabattu : pèlerine à dents sur la poitrine et les épaules, capuche tassée derrière la nuque
    hood = p.tout.copy()
    hood.path([(-0.085, 1.440, -0.030), (-0.125, 1.440, 0.060), (-0.075, 1.445, 0.128), (0, 1.440, 0.150), (0.075, 1.445, 0.128), (0.125, 1.440, 0.060), (0.085, 1.440, -0.030)], [0.022, 0.034, 0.050, 0.056, 0.050, 0.034, 0.022], 0.03, 40)
    hood.path([(-0.080, 1.446, -0.032), (0, 1.424, -0.098), (0.080, 1.446, -0.032)], [0.024, 0.021, 0.024], 0.025, 20)

    def cape(q):   # le bord remonte sur le bras : la pèlerine a partout la même longueur
        dent = np.abs(((J.tour(q) / (J.TOUR / 18) + 0.5) % 1) - 0.5) * 2
        low = 1.232 + 0.078 * L.step(0.150, 0.345, np.abs(q[:, 0])) + 0.038 * dent
        return ((q[:, 1] - low) / 0.004).astype(F)

    def drape(q, n):   # plis tombants sur les épaules, plis ronds autour du cou
        fall = 0.008 * (H.plis(q, np.stack([q[:, 0], -np.abs(q[:, 0]) * 0.6 - 0.05, q[:, 2]], 1), 9, 0.2, 4) - 0.35)
        u = q[:, 1] * 1.0 + 0.55 * np.hypot(q[:, 0], q[:, 2] - 0.02) + 0.020 * L.fbm(q, 7, 2, 7) + 0.012 * np.sin(2 * np.arctan2(q[:, 0], q[:, 2]) + 0.8)
        ring = 0.0075 * (np.abs(np.sin(u / 0.052 * math.pi)) ** 0.8 * 1.6 - 0.8) + 0.0016 * L.fbm(q, 24, 2, 9)
        w = L.step(1.335, 1.395, q[:, 1] + 0.10 * np.abs(q[:, 0]))
        return fall * (1 - w) + ring * w
    cf = J.couche(p, p.tout, cape, 0.010, 'chaperon', ('drap_chaperon', 'drap_chaperon_bras'), (2000, 900), drape, lo=(-0.42, 1.20, -0.30), hi=(0.42, 1.56, 0.32), base=hood,
                  weight=lambda q: np.where((q[:, 1] > 1.462) & (q[:, 2] < 0.03), 0.40, 1.0))   # plus fin là où le col touche la mâchoire
    top = H.union(gamb, cf)
    bag = L.Kitbag()
    info = K.strap(bag, 'cuir_sangle', top, H.baudrier(top, (-0.150, 1.40), (0.165, 1.005)), 0.040, 0.007, lift=0.003, n=52, closed=True, smooth=4)
    k = int(np.argmin(np.linalg.norm(info[0] - np.array([-0.055, 1.27, -0.17]), axis=1)))
    K.buckle(bag, 'metal_laiton', info[0][k] + info[1][k] * 0.004, info[1][k], info[2][k], 0.048, 0.052, 0.0045)
    # Barda : couverture roulée, marmite, poêle, courroies
    roll = np.array([0, 1.315, 0.262])
    P = H.rouleau(bag, 'drap_couverture', 'drap_spirale', roll, 0.235, 0.070, 2)
    for x in (-0.135, 0.135):
        K.closed_tube(bag, 'cuir_sangle', [roll + (x, 0.0745 * math.cos(a) - 0.004, 0.0745 * math.sin(a)) for a in np.arange(16) / 16 * math.tau], 0.0085, 5, (1, 0, 0))
        K.buckle(bag, 'metal_laiton', roll + (x, 0.020, 0.076), (0, 0.25, 1), (0, 1, 0), 0.034, 0.032, 0.0035)
        q = top.back(x * 0.9, 1.21)
        L.tube(bag, 'cuir_sangle', [roll + (x, -0.070, 0.0), (q + roll + (x, -0.10, 0)) / 2, q + (0, 0, 0.006)], 0.0070, 5, n=7, flat=0.5)
    pot = np.array([-0.085, 1.105, 0.232])
    R.tourne(bag, 'metal_marmite', [(0.0, 0.052), (0.012, 0.050), (0.030, 0.042), (0.052, 0.034), (0.057, 0.028)], 18, pot, 1, 1, 0.0)            # couvercle
    R.tourne(bag, 'metal_marmite', [(0.055, 0.030), (0.052, 0.020), (0.062, -0.005), (0.064, -0.040), (0.050, -0.066), (0.0, -0.074)], 18, pot, 1, 1, 0.0)
    K.ball(bag, 'metal_marmite', pot + (0, 0.058, 0), 0.0085, rows=4, sides=6)
    L.tube(bag, 'metal_marmite', [pot + (0.060 * math.sin(a), 0.020 + 0.078 * math.cos(a), 0.0) for a in np.linspace(-1.5, 1.5, 11)], 0.0034, 5)
    pan_ = np.array([0.095, 1.080, 0.196])
    p.bag('torse', bag, 45)
    b = L.Kitbag()
    tmp = L.Kitbag()   # la poêle, modelée à plat puis pendue
    R.tourne(tmp, 'metal_marmite', [(0.0, 0.0), (0.050, 0.0), (0.066, 0.010), (0.074, 0.020)], 18, (0, 0, 0), 1, 1, 0.004)
    L.tube(tmp, 'metal_marmite', [(0, 0.016, 0.070), (0, 0.022, 0.110), (0, 0.022, 0.200)], [0.0080, 0.0070, 0.0085], 6, flat=0.45, up=(0, 1, 0))
    H.fusionne(b, tmp, pan_, ((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    # Ceinture, bourses, gourde
    p.bag('torse', b, 45)
    low = L.Kitbag()
    belt = B.ceinture(p, gamb, 0.940, 0.056, boucle=(0.066, 0.066), bag=low, lift=0.004, metal='metal_laiton')
    for a, size, seed in ((0.62, 1.10, 2), (-0.95, 0.92, 5)):
        k = int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
        B.bourse(p, 'bassin', belt[0][k] - (0, 0.052, 0), belt[1][k], size, seed=seed)
    k = int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - 1.75)))
    g_ = belt[0][k] + belt[1][k] * 0.050 - (0, 0.100, 0)
    R.tourne(low, 'cuir_gourde', [(0.010, 0.082), (0.014, 0.066), (0.012, 0.052), (0.034, 0.030), (0.047, 0.000), (0.044, -0.034), (0.022, -0.056), (0.0, -0.060)], 14, g_, 0.72, 1.0, 0.0)
    L.tube(low, 'cuir_sangle', [g_ + (0, 0.050, 0), g_ + (-0.012, 0.085, 0), belt[0][k]], 0.0040, 5, n=6)
    coil = belt[0][int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) + 1.85)))]
    for j in range(4):
        K.rope(low, 'corde', [coil + (-0.016 - 0.012 * j + 0.004 * math.sin(3 * a), -0.082 + 0.080 * math.cos(a), 0.052 * math.sin(a)) for a in np.linspace(0, math.tau, 15)], 0.0062)
    p.bag('bassin', low, 45)
    # Bras : manches matelassées, brassards lacés, mains nues
    fore = B.avant_manche(p, gros=1.04, ampleur=0.012, amp=0.006, mat='toile_manche')
    b = L.Kitbag()
    H.fut(b, 'cuir_brassard', fore, (-0.078, -0.120, -0.180), 18, 0.004, (0, -0.012), rim=0.0032)
    for k in range(4):   # laçage du dedans
        y = -0.090 - 0.024 * k
        for s in (-1, 1):
            q0, q1 = H._around(fore, y, -math.pi / 2 - 0.30 * s, (0, -0.012), 0.010), H._around(fore, y - 0.022, -math.pi / 2 + 0.30 * s, (0, -0.012), 0.010)
            L.tube(b, 'corde', [q0, (q0 + q1) / 2 + (-0.003, 0, 0), q1], 0.0026, 4)
    p.bag('avant_bras_d', b, 45)
    B.main(p, gros=1.05)
    thigh, boot, foot = B.jambes(p, 1.04, 'drap_braies', haut=-0.090, revers=0.040, sangles=2, metal='metal_laiton', ampleur=0.013)
    # Tête : trogne tannée, grosse moustache, chapel de fer, pipe
    v = V.Visage(largeur=1.04, machoire=1.06, menton=1.05, joues=0.25, nez=1.06, nez_large=1.30, bosse=0.5, casse=0.5, arcade=1.15, rides=0.65, poches=0.55, ouvert=0.36, sourire=0.25, oreilles=1.10, gras=0.35)
    p.put('tete', v.skin())
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.moustache(v, thick=0.0150, wide=0.0125, droop=0.012, reach=0.047, tris=620, seed=4, frise=True)[0])
    p.put('tete', Q.cheveux(v, 'tignasse', 'poil_tete', 0.013, 1000, 3, way=lambda x, y, f: (x * 3, -1.0 + 0 * x, x * 0 - 0.3), high=0.01, frise=True)[0])
    b, kettle = L.Kitbag(), L.Kitbag()
    prof = [(0.0, 1.808), (0.030, 1.804), (0.062, 1.789), (0.087, 1.760), (0.100, 1.724), (0.105, 1.698), (0.114, 1.690), (0.140, 1.677), (0.166, 1.659), (0.175, 1.652)]

    def dent(a, r, y):
        ridge = 0.0040 * max(0, math.cos(2 * a)) ** 12 * (r < 0.106)
        return ridge + 0.004 * math.sin(3 * a + 1) * (r > 0.12), -0.010 * math.cos(a) * max(0, r - 0.10) / 0.09 + 0.005 * math.sin(2 * a + 0.6) * max(0, r - 0.10) / 0.09
    hat, hn = R.tourne(kettle, 'metal_chapel', prof, 34, (0, 0, 0.010), 0.98, 1.12, 0.004, dent)
    K.closed_tube(kettle, 'metal_chapel', hat[-1] + (0, 0.001, 0), 0.0044, 6)
    ring = [(0.1085, 1.722), (0.1100, 1.718), (0.1115, 1.704), (0.1105, 1.699)]
    R.tourne(kettle, 'metal_laiton', ring, 34, (0, 0, 0.010), 0.98, 1.12, 0.0)
    for j in range(12):
        a = (j + 0.5) / 12 * math.tau
        K.dome(kettle, 'metal_chapel', (0.1110 * 0.98 * math.sin(a), 1.711, 0.010 - 0.1110 * 1.12 * math.cos(a)), (math.sin(a), 0.1, -math.cos(a)), 0.0062, 0.7, 6, 1)
    back = L.turn(0.22, 0, 0)
    pivot = np.array([0, 1.690, 0.030])
    H.fusionne(b, kettle, pivot - back @ pivot + (0, 0.006, 0), back)
    for s in (-1, 1):   # jugulaire
        P = v.f.settle([v.at(s * 0.074, 0.030, 0.012), v.at(s * 0.073, -0.010, 0.030), v.at(s * 0.062, -0.060, 0.034), v.at(s * 0.036, -0.105, 0.040), v.at(0, -0.122, 0.052)], 0.002)
        L.tube(b, 'cuir_sangle', P, 0.0062, 5, n=11, flat=0.42, up=v.f.normal(np.asarray(L.spline(P, 11)), 0.01) if False else None)
    mouth = v.at(-0.016, v.mouth - 0.001, 0.108)
    stem = [mouth, mouth + (-0.012, -0.010, -0.030), mouth + (-0.020, -0.026, -0.062)]
    L.tube(b, 'bois_pipe', stem, [0.0030, 0.0032, 0.0042], 6, n=8)
    R.tourne(b, 'bois_pipe', [(0.0122, 0.020), (0.0142, 0.010), (0.0132, -0.006), (0.0070, -0.016), (0.0, -0.018)], 12, stem[-1] + (-0.002, 0.004, -0.008), 1, 1, 0.0)
    K.dome(b, 'lueur_pipe', stem[-1] + (-0.002, 0.0225, -0.008), (0, 1, 0), 0.0112, 0.30, 8, 1)
    p.bag('tete', b, 42)
    p.cache('tignasse', lambda q: q[:, 1] > 1.716 + 0.22 * (0.03 - q[:, 2]))
    p.cache('peau_tete', lambda q: q[:, 1] > 1.728 + 0.22 * (0.03 - q[:, 2]))
    # --- Peinture
    patches = [((0.105, 1.095, -0.155), 0.044, 0.25, (112, 72, 44)), ((-0.150, 0.735, -0.215), 0.050, -0.2, (126, 104, 66)), ((0.170, 0.690, 0.150), 0.052, 0.3, (84, 58, 44)), ((-0.120, 1.050, 0.140), 0.050, 0.15, (120, 78, 48))]

    def coat(t):
        c, h = E.gambison(t, *GREEN, quilt=0.042, seed=2, worn=0.6, dirt=0.5, mud=(0.72, 0.52))
        return E.pieces_cousues(t, c, h, patches, 3)

    def sleeve(t):
        c, h = E.gambison(t, *GREEN, quilt=0.0350, radius=0.067, seed=4, worn=0.6, dirt=0.4)
        return E.pieces_cousues(t, c, h, [((0.040, -0.235, 0.045), 0.038, 0.2, (112, 72, 44))], 5)

    def stripes(t, c):
        x = t.S if False else t.P[:, 0]
        band = np.max([L.step(0.018, 0.015, np.abs(np.abs(x) - q)) for q in (0.055, 0.180)], 0)
        thin = np.max([L.step(0.005, 0.003, np.abs(np.abs(x) - q)) for q in (0.085, 0.150, 0.205)], 0)
        c = L.mix(c, (124, 40, 32), band * 0.9)
        return L.mix(c, (58, 62, 78), thin * 0.9)
    p.paint(toile_corps=coat, toile_manche=sleeve, drap_chaperon=lambda t: E.drap(t, (34, 35, 41), (84, 87, 95), 6, dirt=0.35, worn=0.45),
            drap_couverture=lambda t: E.drap(t, (120, 108, 86), (178, 164, 134), 8, dirt=0.4, stripes=stripes), drap_spirale=lambda t: E.drap(t, (96, 84, 66), (160, 146, 118), 9, dirt=0.3),
            cuir_sangle=E.cuir((48, 32, 23), (108, 74, 50), width=0.040), cuir_ceinture=E.cuir((46, 30, 22), (102, 68, 46), width=0.056), cuir_bourse=E.cuir((62, 42, 28), (126, 90, 58), seed=7), cuir_gourde=E.cuir((74, 48, 30), (142, 100, 62), seed=9),
            cuir_brassard=E.cuir((56, 38, 27), (118, 82, 56), seed=5), cuir_botte=B.cuir_botte(), drap_braies=lambda t: E.pieces_cousues(t, *E.drap(t, (56, 46, 38), (106, 90, 72), 7, dirt=0.5, mud=(-0.32, -0.46)), [((0.0, -0.395, -0.075), 0.044, 0.1, (92, 62, 42))], 2),
            corde=lambda t: M.cord(t, (92, 74, 50), (168, 144, 102), 0.0062), bois_pipe=lambda t: M.timber(t, (54, 30, 20), (104, 62, 40), 3), lueur_pipe=lambda t: E.braises(t, 3, size=260),
            metal_laiton=lambda t: E.laiton(t, (74, 50, 24), (178, 134, 68), seed=4, verdigris=0.25), metal_marmite=lambda t: E.acier(t, (28, 26, 26), (104, 98, 94), rust=0.35, seed=8, soot=0.6),
            metal_chapel=acier(0.28, 1.0, 9), poil_barbe=E.poil((52, 30, 18), (118, 74, 44), (182, 134, 88), (1, -0.6, 0), seed=2, frise=True), poil_tete=E.poil((40, 26, 18), (92, 62, 42), (146, 112, 82), seed=3, frise=True), main_nue=V.main_nue('tannee', 3, 0.45))
    B.peindre_tete(p, v, 'tannee', (92, 104, 82), 0.5, seed=4, stubble=0.75, stubble_color=(84, 66, 54), brow=(84, 56, 36), brow_thick=1.6, dirt=0.35, freckles=0.3)

    def garni(b):
        c, r = np.array([0.060, 0.955, 0.0]), 0.037   # lanterne-boule : ni haut ni bas, elle va dans toutes les poses
        K.ball(b, 'lueur_lampe', c, r * 0.86, (0, 1, 0), 6, 12)
        for k in range(3):
            w_ = np.array([math.cos(k * math.pi / 3), 0, math.sin(k * math.pi / 3)])
            K.closed_tube(b, 'metal_lanterne', [c + r * (w_ * math.sin(a) + np.array([0, 1.0, 0]) * math.cos(a)) for a in np.arange(14) / 14 * math.tau], 0.0030, 4, np.cross(w_, (0, 1, 0)))
        K.closed_tube(b, 'metal_lanterne', [c + r * 1.02 * np.array([math.sin(a), 0, math.cos(a)]) for a in np.arange(14) / 14 * math.tau], 0.0036, 4)
        for s_ in (-1, 1):
            K.dome(b, 'metal_lanterne', c + (0, s_ * r * 0.93, 0), (0, s_, 0), 0.016, 0.45, 10, 2)
            L.tube(b, 'metal_lanterne', [(0.010, 0.955 + s_ * 0.050, 0), (0.034, 0.955 + s_ * 0.052, 0), c + (0, s_ * r * 1.05, 0)], [0.0055, 0.0050, 0.0044], 6, n=7)
        for y in (0.899, 0.908, 1.002, 1.011):
            K.closed_tube(b, 'corde', [(0.0175 * math.sin(a), y, 0.0175 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0048, 5)
        # pennon vert à la roue
        G = np.array([[(0.012 + 0.150 * u * (1 - 0.0 * w_), 1.195 - 0.150 * w_ + 0.050 * u * (w_ - 0.5), 0.016 * math.sin(3.2 * u + 1.5 * w_) * u) for w_ in np.linspace(0, 1, 5)] for u in np.linspace(0, 1, 8)])
        H.coque(b, 'drap_pennon', G, 0.003, (0, 0, -1))
        for y in (1.190, 1.120, 1.050):
            K.closed_tube(b, 'corde', [(0.0172 * math.sin(a), y, 0.0172 * math.cos(a)) for a in np.arange(9) / 9 * math.tau], 0.0032, 4)
    w = lance(Perso('arme'), R.fer_lance('fer', 'metal_lame', 1.60, 1.99, 0.040), garni)
    w.tile(lueur_lampe=T.Swatch(M.lamp_tile((70, 34, 12), (214, 124, 40), (255, 214, 128), 6), 0.10, 0.20, 0.9, unit=True, shade=1.0))

    def pennant(t):
        c, h = E.drap(t, (44, 58, 34), (104, 120, 70), 5, dirt=0.3)
        r = np.hypot(t.S - 0.066, t.V)
        a = np.arctan2(t.V, t.S - 0.066)
        wheel = np.maximum(L.step(0.0058, 0.0042, np.abs(r - 0.038)), L.step(0.0085, 0.0070, r))
        wheel = np.maximum(wheel, L.step(0.0032, 0.0020, np.abs(((a / math.tau * 8) % 1) - 0.5) * math.tau / 8 * r) * (r < 0.038))
        return L.mix(c, (206, 192, 152), wheel * 0.92), h
    w.paint(metal_lanterne=acier(0.35, 0.9, 6), drap_pennon=pennant)
    return p, w


# --- 12.2 : la muletière -------------------------------------------------------------------------------

INDIGO = ((22, 25, 36), (62, 69, 90))
SCARLET = ((76, 17, 15), (136, 38, 30))


def bague(field, y, center, r, n=16, lift=0.0):
    """Anneau de points autour d'un membre, à la hauteur y."""
    return [H._around(field, y, a, center, lift) for a in np.arange(n) / n * math.tau]


def deux():
    fresh()
    regime(0.68)
    p = Perso('corps')
    body = C.tronc(carrure=1.02, poitrine=1.05, taille=1.05, hanches=1.07, femme=True)
    _, gown = H.couche(B.jupe(body.copy(), 0.95, 0.500, (0.190, 0.158), (0.272, 0.240), 10, 0.015, 6, slit=0.26), None, 0.010, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.005, 7, 4), mesh=False)
    B.haut_bas(p, gown, 'robe', 'laine_indigo', (1000, 1900))
    # Jaque de peau de vache, le poil dehors
    hide, jf, inside = R.plastron(gown, 0.0028, 0.002, 0.009, 0.962, 0.108, 0.112, 0.030, keel=0.0, rim=0.0, relief=lambda q, n: 0.0030 * L.fbm(q, 9, 3, 5), name='jaque', mat='vache', tris=1900, bombe=0.0)
    p.put('torse', hide)
    bag = L.Kitbag()
    R.ourler(bag, 'cuir_lisere', jf, inside, None, neck=False, r=0.0060)
    # Collier de mule : bourrelet de cuir, attelles de laiton à boules, franges rouges et grelots
    half = [(0.0, 1.452, 0.118), (0.075, 1.468, 0.098), (0.132, 1.466, 0.030), (0.140, 1.430, -0.055), (0.122, 1.355, -0.125), (0.078, 1.262, -0.160), (0.0, 1.205, -0.170)]
    loop = L.spline(half, 26)
    loop = np.concatenate([loop, (loop * (-1, 1, 1))[-2:0:-1]])
    loop = K.smooth_line(np.asarray(jf.settle(loop, 0.018), float), 2, True)
    coll = L.Field(L.ticks(-0.215, 0.215, 0.0036 * STEP), L.ticks(1.135, 1.540, 0.0036 * STEP), L.ticks(-0.270, 0.200, 0.0036 * STEP))
    fat = np.interp(loop[:, 1], [1.20, 1.30, 1.45], [0.040, 0.037, 0.030])
    coll.path(np.vstack([loop, loop[:1]]), np.append(fat, fat[0]), 0.004, len(loop) + 1)
    around = L.arc_length(np.vstack([loop, loop[:1]]))[:-1]

    def rolls(q, n):   # bourrelets cousus en travers
        d = ((q[:, None, :] - loop[None].astype(F)) ** 2).sum(2)
        s = around[np.argmin(d, 1)]
        return 0.0022 * np.cos(s / 0.034 * math.tau) + 0.0008 * L.fbm(q, 30, 2, 3)
    coll.push(rolls, None, None, 0.05)
    p.put('torse', coll.object('collier', 'cuir_collier', 1250))
    top = H.union(jf, coll)
    out = L.unit(coll.normal(loop.astype(F), 0.02).astype(float))
    for s in (-1, 1):
        line = np.array([(s * x, y, z) for x, y, z in ((0.036, 1.196, -0.215), (0.100, 1.268, -0.205), (0.150, 1.360, -0.165), (0.176, 1.440, -0.088), (0.182, 1.492, -0.020))])
        line = np.concatenate([np.asarray(coll.settle(line, 0.0035), float), [(s * 0.196, 1.546, 0.010)]])
        L.tube(bag, 'metal_laiton', line, [0.0078, 0.0074, 0.0074, 0.0070, 0.0064, 0.0050], 7, n=16)
        K.ball(bag, 'metal_laiton', line[-1] + (s * 0.003, 0.012, 0.002), 0.0165, rows=6, sides=10)
        fine = L.spline(line, 16)
        for k in (4, 8, 12):
            X.anneau(bag, 'cuir_lisere', fine[k], 0.0105, 0.0030, fine[k + 1] - fine[k], 8, 4)
    edge = np.asarray(top.settle(loop + (loop - np.array([0, 1.36, 0.0])) * (1, 1, 1) * 0.0 + L.unit(np.stack([loop[:, 0], (loop[:, 1] - 1.40) * 1.2, loop[:, 2] * 0.2], 1)) * 0.036, 0.004), float)
    low_edge = edge[(edge[:, 2] < -0.02)]
    low_edge = low_edge[np.argsort(np.arctan2(low_edge[:, 0], 1.45 - low_edge[:, 1]))]
    K.fringe(bag, 'frange_rouge', top, low_edge, 0.058, 0.014, 3, jag=0.72, sway=0.05, seed=3, puff=0.006)
    for j in range(7):   # grelots
        a = (j - 3) / 3
        k = int(np.argmin(np.abs(np.arctan2(low_edge[:, 0], 1.45 - low_edge[:, 1]) - a * 0.92)))
        q = low_edge[k]
        n = L.unit(top.normal(q[None].astype(F), 0.03)[0].astype(float) * (1, 0, 1))
        if j == 3:
            X.cloche(bag, 'metal_laiton', q + n * 0.030 - (0, 0.010, 0), 0.032, 0.066, 'metal_marmite')
        else:
            X.grelot(bag, 'metal_laiton', q + n * 0.020 - (0, 0.012, 0), 0.0155)
    # Coffre de bât au dos, sa couverture rouge et ses courroies
    zb = float(max(jf.back(x, 1.20)[2] for x in (-0.06, 0.0, 0.06)))
    box = np.array([0.0, 1.150, zb + 0.074])
    X.coffre(bag, 'bois_coffre', 'metal_ferrure', box, X.repere((0, 0.06, 1.0)), (0.290, 0.205, 0.130))
    P = H.rouleau(bag, 'drap_couverture', 'drap_spirale', box + (0, 0.156, 0.006), 0.165, 0.050, 3, sag=0.004)
    for x in (-0.085, 0.085):
        c = box + (x, 0.0, 0.0)
        L.tube(bag, 'cuir_lisere', [c + q for q in ((0, 0.190, -0.066), (0, 0.212, 0.000), (0, 0.176, 0.062), (0, 0.100, 0.082), (0, -0.050, 0.078), (0, -0.108, 0.062), (0, -0.112, 0.0), (0, -0.108, -0.060))], 0.0125, 5, n=24, flat=0.30, up=(1, 0, 0))
        K.buckle(bag, 'metal_laiton', c + (0, 0.020, 0.0815), (0, 0.06, 1.0), (0, 1, 0), 0.034, 0.034, 0.0034)
        P = np.asarray(jf.settle(np.array([(x * 1.05, 1.320, 0.16), (x * 1.20, 1.400, 0.12), (x * 1.60, 1.455, 0.05)]), 0.006), float)
        L.tube(bag, 'cuir_lisere', np.vstack([[c + (0, 0.190, -0.066)], P]), 0.0160, 6, n=12, flat=0.30, up=(0, 0.6, 1))
    # Tresse rousse ramenée devant
    P = np.asarray(top.settle(np.array([(-0.070, 1.500, 0.030), (-0.108, 1.470, -0.045), (-0.118, 1.400, -0.140), (-0.104, 1.310, -0.190), (-0.100, 1.215, -0.190), (-0.104, 1.130, -0.180)]), 0.016), float)
    W.braid(bag, 'poil_tresse', P, 0.040, 7, tie='laine_ruban', sides=5)
    p.bag('torse', bag, 48)
    # Foulard rouge
    neck = L.Field(L.ticks(-0.120, 0.120, 0.0034 * STEP), L.ticks(1.340, 1.540, 0.0034 * STEP), L.ticks(-0.190, 0.140, 0.0034 * STEP))
    ring = np.asarray(gown.settle(np.array([(0, 1.492, 0.090), (0.066, 1.486, 0.056), (0.082, 1.470, -0.012), (0.050, 1.446, -0.080), (0, 1.428, -0.100), (-0.050, 1.446, -0.080), (-0.082, 1.470, -0.012), (-0.066, 1.486, 0.056)]), 0.006), float)
    neck.path(np.vstack([ring, ring[:1]]), 0.0225, 0.01, 40)
    knot = ring[4]
    neck.ell(knot + (0, -0.004, -0.018), (0.017, 0.015, 0.013), 0.008)
    neck.path([knot + (0.006, -0.010, -0.018), knot + (0.022, -0.038, -0.026), knot + (0.034, -0.066, -0.030)], [0.009, 0.015, 0.004], 0.008, 10, flat=((0, 0.2, 1), 0.5))
    neck.path([knot + (-0.006, -0.010, -0.018), knot + (-0.018, -0.034, -0.026), knot + (-0.036, -0.056, -0.028)], [0.009, 0.014, 0.003], 0.008, 10, flat=((0, 0.2, 1), 0.5))
    neck.push(lambda q, n: 0.0060 * (H.plis(q, np.stack([-q[:, 2], q[:, 0] * 0.1 - 0.02, q[:, 0]], 1), 24, 0.12, 5) - 0.4))
    p.put('torse', neck.object('foulard', 'drap_foulard', 620))
    # Hanches : sous-ventrière, pans de peau, martingale à médailles, fouet, fers
    low = L.Kitbag()
    belt = B.ceinture(p, gown, 0.940, 0.066, boucle=(0.080, 0.074), bag=low, lift=0.005, thick=0.009, metal='metal_laiton', clous=0.085)
    for a, w in ((0.95, 0.155), (-0.95, 0.155), (2.35, 0.170), (-2.35, 0.170)):
        H.pan(low, 'vache_pan', gown, a, 0.925, 0.690, w, 0.012, 0.030, 7, 5, 0.007, 0.004, 1.12, 0.018, int(a * 10) % 7, point=0.012)
    strap_, _ = H.pan(low, 'cuir_martingale', gown, 0.0, 0.925, 0.585, 0.050, 0.020, 0.020, 8, 3, 0.006, 0.0, 1.0, 0.0, 2, point=0.018)
    for i, m in ((1, 'soleil'), (3, 'croissant'), (5, 'roue')):
        X.medaille(low, 'metal_' + m, strap_[i, 1] + (0, 0.020, -0.006), L.unit(np.cross(strap_[i + 1, 1] - strap_[i, 1], strap_[i, 2] - strap_[i, 0]) * (1 if np.cross(strap_[i + 1, 1] - strap_[i, 1], strap_[i, 2] - strap_[i, 0])[2] < 0 else -1)), 0.030)
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(-1.72)
    X.fouet(low, 'corde_fouet', belt[0][k] + belt[1][k] * 0.022 - (0, 0.010, 0), belt[1][k] * (1, 0, 1), 0.082)
    for a, d in ((1.42, 0.0), (1.80, 0.018)):
        k = pick(a)
        X.fer_cheval(low, 'metal_fer', belt[0][k] + belt[1][k] * (0.026 + d) - (0, 0.050 + d, 0), belt[1][k] * (1, 0, 1), size=0.105)
        X.anneau(low, 'metal_laiton', belt[0][k] + belt[1][k] * (0.024 + d) - (0, 0.040 + d * 0.8, 0), 0.016, 0.0030, np.cross(belt[1][k], (0, 1, 0)), 10, 4)
    p.bag('bassin', low, 48)
    # Bras : manches roulées, épaulières de selle à houppes, bracelets de force
    arm = B.manche(p, gros=1.0, femme=True, ampleur=0.013, amp=0.007, mat='laine_manche', room=0.05)
    skin = B.avant_bras_nu(p, 'd', 1.02, True, 620)
    fore = B.avant_manche(p, gros=1.0, femme=True, ampleur=0.012, amp=0.006, mat='laine_manche', end=-0.062, tris=420)
    b = L.Kitbag()
    for y, r in ((-0.060, 0.0120), (-0.074, 0.0105)):
        K.closed_tube(b, 'laine_manche', bague(fore, y, (0, -0.008), 0, 18, 0.002), r, 6, None)
    H.fut(b, 'cuir_brassard', skin, (-0.112, -0.150, -0.196), 16, 0.004, (0, -0.012), rim=0.0032)
    for y in (-0.130, -0.176):
        K.strap(b, 'cuir_lisere', skin, bague(skin, y, (0, -0.012), 0, 18, 0.010), 0.014, 0.0045, lift=0.008, n=18, closed=True, smooth=1)
        K.buckle(b, 'metal_laiton', H._around(skin, y, math.pi / 2, (0, -0.012), 0.017), (1, 0, 0), (0, 0, 1), 0.018, 0.020, 0.0024)
    p.bag('avant_bras_d', b, 48)
    b = L.Kitbag()
    R.spaliere(b, 'cuir_epaule', arm, (0.112, 0.092, 0.112), (0.002, 0.004, 0), (0.84, 0.54, 0.0), 1, rim=0.0052, rim_mat='cuir_lisere', rivet='metal_laiton', high=0.056)
    for j, z in enumerate((-0.062, 0.0, 0.062)):
        q = np.asarray(arm.settle([(0.110, -0.070 - 0.004 * (j == 1), z)], 0.016)[0], float)
        X.houppe(b, 'laine_houppe', 'metal_laiton', q, 0.070, 0.0125, 12, j + 1)
    p.bag('bras_d', b, 48)
    B.main(p, gros=1.0, femme=True)
    B.jambes(p, 0.97, 'drap_braies', haut=-0.050, revers=0.050, sangles=2, metal='metal_laiton', ampleur=0.012)
    # Tête : visage de grand vent, chapeau de feutre retroussé
    v = V.Visage(femme=True, largeur=0.99, longueur=0.96, machoire=0.88, menton=0.90, pommettes=1.14, joues=0.38, nez=0.86, nez_large=0.98, bosse=0.10, arcade=0.50, oeil=1.08, pente=0.06, ouvert=0.45, rides=0.22, levres=1.08, bouche=0.96, sourire=0.42, oreilles=0.80, poches=0.20)
    p.put('tete', v.skin())
    eyes = L.Kitbag()
    v.eyes(eyes)
    v.lashes(eyes, thick=0.0018)
    p.bag('tete', eyes, 80)
    line = ([-0.110, -0.060, -0.030, -0.008, 0.008, 0.020, 0.030, 0.040, 0.062, 0.085, 0.110], [-0.092, -0.092, -0.090, -0.082, -0.066, -0.040, 0.004, 0.030, 0.050, 0.058, 0.058])
    p.put('tete', Q.cheveux(v, 'chevelure', 'poil_tete', 0.012, 1700, 5, line=line, way=lambda x, y, f: (x * 5, -0.35 - 0.9 * L.step(0.05, -0.02, y), x * 0 - 0.9),
                            swell=lambda x, y, f: 0.012 * np.exp(-((f + 0.004) / 0.030) ** 2) * np.exp(-((y + 0.012) / 0.045) ** 2))[0])
    b, felt = L.Kitbag(), L.Kitbag()

    def slouch(a, r, y):
        k = np.clip((r - 0.108) / 0.085, 0, 1)
        lift = 0.058 * abs(math.sin(a)) ** 1.6 * k ** 1.7 - 0.012 * k * max(0, math.cos(a)) ** 2 - 0.020 * k * max(0, -math.cos(a)) ** 2
        pinch = -0.018 * math.exp(-((abs(math.sin(a)) - 0.62) / 0.22) ** 2) * max(0, math.cos(a)) * (y > 1.735)
        dent_ = -0.014 * max(0, 1 - (r / 0.055) ** 2) + 0.004 * math.sin(2 * a + 1) * k
        return pinch, lift + dent_
    prof = [(0.0, 1.812), (0.022, 1.814), (0.050, 1.822), (0.076, 1.814), (0.090, 1.788), (0.099, 1.748), (0.106, 1.712), (0.110, 1.697), (0.124, 1.690), (0.152, 1.684), (0.180, 1.679), (0.196, 1.677)]
    hat, hn = R.tourne(felt, 'feutre', prof, 32, (0, 0, 0.012), 0.98, 1.12, 0.005, slouch)
    K.closed_tube(felt, 'cuir_lisere', hat[-1], 0.0042, 5)
    R.tourne(felt, 'cuir_ruban', [(0.1055, 1.734), (0.1085, 1.732), (0.1135, 1.704), (0.1120, 1.700)], 32, (0, 0, 0.012), 0.98, 1.12, 0.0)
    for j in range(14):
        a = (j + 0.5) / 14 * math.tau
        K.dome(felt, 'metal_laiton', (0.1115 * 0.98 * math.sin(a), 1.718, 0.012 - 0.1115 * 1.12 * math.cos(a)), (math.sin(a), 0.15, -math.cos(a)), 0.0056, 0.65, 6, 1)
    X.fer_cheval(felt, 'metal_laiton', (0.0, 1.784, -0.106), (0, 0.22, -1), size=0.066, r=0.0058)
    rnd = random.Random(3)
    for k, (dy, ln) in enumerate(((0.0, 0.210), (-0.010, 0.165))):   # plumes de faisan
        W.feather(felt, 'plume_faisan', (0.112, 1.712 + dy, 0.020), (0.42 + 0.12 * k, 0.55, 0.95), (1, 0.1, -0.25), ln, 0.034, 0.24, 7, rnd, both=True)
    back = L.turn(0.16, 0, 0)
    pivot = np.array([0, 1.690, 0.030])
    H.fusionne(b, felt, pivot - back @ pivot + (0, 0.004, 0), back)
    wisps = L.Kitbag()
    for s in (-1, 1):
        W.locks(wisps, 'poil_meche', [[v.at(s * 0.066, 0.040, 0.046), v.at(s * 0.077, 0.000, 0.046), v.at(s * 0.074, -0.044, 0.044), v.at(s * 0.080, -0.086, 0.038)], [v.at(s * 0.072, 0.030, 0.034), v.at(s * 0.083, -0.014, 0.032), v.at(s * 0.081, -0.062, 0.026), v.at(s * 0.076, -0.104, 0.028)]], 0.013, (s, 0, 0), n=9)
    p.bag('tete', wisps, 70, False)
    stem = v.at(0.020, v.mouth - 0.002, 0.101)   # brin de paille aux lèvres
    L.tube(b, 'paille', [stem + (0, 0, 0.012), stem + (0.014, 0.004, -0.030), stem + (0.034, -0.006, -0.072)], [0.0015, 0.0013, 0.0008], 4, n=6)
    p.bag('tete', b, 48)
    p.cache('chevelure', lambda q: q[:, 1] > 1.722 + 0.16 * (0.03 - q[:, 2]))
    p.cache('peau_tete', lambda q: q[:, 1] > 1.730 + 0.16 * (0.03 - q[:, 2]))
    p.cache('avant_nu', lambda q: (q[:, 1] < -0.125) & (q[:, 1] > -0.180))
    # --- Peinture
    wool = lambda s, mud=None: (lambda t: E.drap(t, *INDIGO, seed=s, dirt=0.35, worn=0.55, mud=mud))
    p.paint(laine_indigo=wool(3, (0.68, 0.48)), laine_manche=wool(5), vache=lambda t: X.vache(t, seed=4, size=6.0, amount=-0.02), vache_pan=lambda t: X.vache(t, seed=9, size=7.0, amount=0.02),
            cuir_collier=E.cuir((54, 24, 17), (120, 60, 38), seed=4), cuir_lisere=E.cuir((40, 26, 19), (90, 60, 40), seed=5), bois_coffre=lambda t: E.chene(t, (50, 34, 22), (124, 90, 58), pitch=0.052, seed=5), metal_ferrure=acier(0.45, 0.8, 7), drap_couverture=lambda t: E.drap(t, (74, 18, 16), (138, 42, 34), 8, dirt=0.35), drap_spirale=lambda t: E.drap(t, (58, 14, 14), (112, 34, 28), 9, dirt=0.3), cuir_martingale=E.cuir((40, 26, 19), (92, 60, 40), width=0.050),
            cuir_ceinture=E.cuir((46, 28, 20), (102, 64, 42), width=0.066), cuir_brassard=E.cuir((66, 40, 26), (128, 82, 52), seed=2), cuir_epaule=E.cuir((60, 34, 23), (122, 74, 48), seed=6), cuir_ruban=E.cuir((40, 26, 19), (90, 60, 40)),
            cuir_manche_fouet=E.cuir((34, 22, 18), (78, 50, 36)), cuir_sangle=E.cuir((40, 26, 19), (92, 62, 42), width=0.022), cuir_botte=B.cuir_botte((46, 30, 22), (100, 68, 46)), corde_fouet=lambda t: M.cord(t, (44, 28, 20), (104, 70, 46), 0.0062),
            drap_foulard=lambda t: E.drap(t, *SCARLET, seed=8, dirt=0.25), drap_braies=lambda t: E.drap(t, (58, 48, 38), (108, 92, 74), 7, dirt=0.5, mud=(-0.32, -0.46)),
            laine_houppe=X.laine(*SCARLET, seed=2), laine_ruban=X.laine(*SCARLET, seed=3), feutre=lambda t: feutre(t, (34, 28, 25), (82, 68, 58)), paille=E.uni((176, 146, 82)), noir_fente=E.uni((16, 12, 10)),
            metal_laiton=lambda t: E.laiton(t, (74, 50, 24), (188, 142, 72), seed=4, verdigris=0.15), metal_fer=acier(0.45, 0.9, 6), metal_marmite=acier(0.35, 0.8, 8), metal_soleil=X.harnais('soleil', r=0.030), metal_croissant=X.harnais('croissant', r=0.030, seed=1), metal_roue=X.harnais('roue', r=0.030, seed=2),
            poil_tete=E.poil((58, 26, 14), (122, 62, 32), (190, 116, 66), (0, -0.6, 1), seed=2), main_nue=V.main_nue('halee', 3, 0.35))
    p.tile(frange_rouge=T.Swatch(M.strand_tile((70, 12, 12), (150, 36, 28), (196, 78, 58), 4, 22, wave=0.03, gap=0.5), 0.07, 0.15, 1.5, unit=True),
           poil_tresse=T.Swatch(M.strand_tile((58, 26, 14), (126, 64, 34), (196, 122, 70), 3, 16), 0.30, 0.04, 1.6, unit=True),
           poil_meche=W.strands((58, 26, 14), (126, 64, 34), (196, 122, 70), 4, 14, wide=0.03, long=0.16),
           plume_faisan=T.Swatch(W.feather_tile((60, 36, 20), (146, 96, 52), (40, 26, 20), (196, 170, 128), 3, None, bars=1.0), 0.20, 0.036, 1.5, unit=True))
    B.peindre_tete(p, v, 'halee', (104, 88, 52), 0.45, seed=6, brow=(104, 58, 34), brow_thick=0.70, dirt=0.18, freckles=0.9, ruddy=1.25, lips=1.25)

    def garni(b):
        L.tube(b, 'metal_douille', [(0, 1.500, 0), (0.030, 1.520, 0), (0.062, 1.560, 0), (0.066, 1.610, 0), (0.044, 1.640, 0)], [0.0100, 0.0092, 0.0078, 0.0056, 0.0012], 7, n=14, flat=0.62, up=(0, 0, 1))
        for y in (1.448, 1.458, 1.468):
            K.closed_tube(b, 'laine_houppe', [(0.0172 * math.sin(a), y, 0.0172 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0056, 5)
        for j in range(3):   # houppes et grelots : ils pendent vers le bas quand la lance est couchée
            tmp = L.Kitbag()
            X.houppe(tmp, 'laine_houppe', 'metal_laiton', (0, 0, 0), 0.090, 0.0145, 12, j + 4)
            H.fusionne(b, tmp, (0.016, 1.452 - 0.034 * j, 0.010 * (j - 1)), LEAN)
        for j in range(2):
            tmp = L.Kitbag()
            X.grelot(tmp, 'metal_laiton', (0, 0, 0), 0.0175)
            H.fusionne(b, tmp, (0.018, 1.330 - 0.045 * j, 0.0), LEAN)
        for y in np.linspace(0.250, 1.200, 9):   # ruban rouge en spirale
            pass
    w = lance(Perso('arme'), R.fer_lance('fer', 'metal_lame', 1.56, 1.98, 0.046), garni)
    w.paint(laine_houppe=X.laine(*SCARLET, seed=2), metal_laiton=p.recipes['metal_laiton'], noir_fente=E.uni((16, 12, 10)))
    return p, w


def feutre(t, low, high, seed=0):
    """Feutre battu : grain mat, bords usés, taches de pluie."""
    n = L.pmap(lambda q: L.fbm(q, 12, 4, seed), t.P)
    g = L.pmap(lambda q: L.fbm(q, 220, 2, seed + 1), t.P) * t.fine(0.004)
    c = L.mix(low, high, np.clip(0.46 + 0.42 * n + 0.22 * g, 0, 1))
    c = L.mix(c, np.asarray(high, F) * 1.18, L.step(60, 300, t.C1) * 0.4)
    ring = np.exp(-(((n - 0.16) / 0.018) ** 2))
    return c * (1 - 0.16 * ring)[:, None], 0.0005 * g


# --- 12.3 : l'éclaireur des neiges ------------------------------------------------------------------------

SNOW = ((104, 104, 104), (182, 181, 177))
TEAL = ((16, 52, 58), (50, 116, 120))
WOLF = ((58, 56, 57), (122, 119, 116), (178, 174, 168))


def cristal(bag, mat, at, way, long, r, sides=6, seed=1, foot=0.25):
    """Pierre taillée à facettes, pointe vers way."""
    rnd = np.random.default_rng(seed)
    w = L.unit(np.asarray(way, float))
    u = L.unit(np.cross(w, [0.31, 0.2, 0.93]))
    q = np.cross(w, u)
    a = np.arange(sides) / sides * math.tau + rnd.uniform(0, 1)
    k = 1 + rnd.uniform(-0.12, 0.12, sides)
    prof = ((0.35, -foot), (1.0, 0.0), (0.92, 0.55), (0.05, 1.0))
    G = np.array([[np.asarray(at, float) + w * long * y + (u * math.cos(b) + q * math.sin(b)) * r * s * k[j] for j, b in enumerate(a)] for s, y in prof])
    bag.grid(mat, G, np.array([0, 0.2, 0.7, 1.0]) * long, np.linspace(0, math.tau * r, sides + 1), closed=True, caps=True)


def givre(t):
    """Pierre de givre : cœur clair, veines blanches."""
    n = L.pmap(lambda p: L.fbm(p, 60, 3, 4), t.P)
    v = np.exp(-((L.pmap(lambda p: L.fbm(p, 34, 3, 8), t.P) / 0.05) ** 2))
    c = L.mix((36, 128, 176), (120, 210, 236), np.clip(0.5 + 0.8 * n, 0, 1))
    return L.mix(c, (214, 246, 255), v * 0.7), np.zeros(len(t), F)


def trois():
    fresh()
    regime(0.80)
    p = Perso('corps')
    body = C.tronc(carrure=1.0, poitrine=1.0, taille=1.0, plat=True)
    _, coat = H.couche(B.jupe(body.copy(), 0.95, 0.490, (0.192, 0.152), (0.262, 0.232), 9, 0.012, 9, slit=0.22), None, 0.013, 'x', 'x', 1, B.froisse((0.1, -1, 0.1), 0.005, 6, 5), mesh=False)
    B.haut_bas(p, coat, 'manteau', 'drap_neige', (900, 2300))
    row, wide = 0.0500, 0.0236
    lam = X.lamelles(0.968, row, wide, radius=0.188)
    horn, cf, inside = R.plastron(coat, 0.0026, 0.0015, 0.0080, 0.968, 0.112, 0.112, 0.018, keel=0.0, rim=0.0, relief=lam, name='lamelles', mat='corne', tris=3600, bombe=0.004)
    p.put('torse', horn)
    bag = L.Kitbag()
    R.ourler(bag, 'cuir_turquoise', cf, inside, 0.975, r=0.0068)
    # Jupe de lamelles : deux pans aux hanches, un derrière

    def skirt(q):
        a = np.abs(np.arctan2(q[:, 0], -(q[:, 2] - 0.004)))
        side = np.minimum((a - 0.42) * 0.20, (1.95 - a) * 0.20)
        back = (a - 2.12) * 0.20
        y = np.minimum(0.918 - q[:, 1], q[:, 1] - 0.735)
        return (np.minimum(np.maximum(side, back), y) / 0.0035).astype(F)
    lam2 = X.lamelles(0.735, row, wide, radius=0.215)
    ob, sf = H.couche(coat, skirt, 0.0075, 'lamelles_bas', 'corne_bas', 2500, lam2, lo=(-0.32, 0.70, -0.30), hi=(0.32, 0.95, 0.32))
    p.put('bassin', ob)
    # Col de loup sur les épaules
    fur = L.Field(L.ticks(-0.250, 0.250, 0.0040 * STEP), L.ticks(1.290, 1.560, 0.0040 * STEP), L.ticks(-0.240, 0.230, 0.0040 * STEP))
    ring = [(0, 1.468, 0.112), (0.085, 1.470, 0.085), (0.142, 1.462, 0.018), (0.128, 1.430, -0.070), (0.066, 1.392, -0.128), (0, 1.372, -0.142)]
    loop = L.spline(ring, 22)
    loop = np.concatenate([loop, (loop * (-1, 1, 1))[-2:0:-1]])
    loop = K.smooth_line(np.asarray(cf.settle(loop, 0.012), float), 2, True)
    fur.path(np.vstack([loop, loop[:1]]), 0.040, 0.004, len(loop) + 1)
    out = lambda q: np.stack([q[:, 0], (q[:, 1] - 1.52) * 0.9, (q[:, 2] - 0.0) * 1.0], 1)
    hair = fur.copy()   # les poils sont gravés pour la peinture ; la maille reste lisse et légère
    hair.push(lambda q, n: 0.0100 * L.gnoise(W.combed(q.astype(F), W.lay(out)(q, n), 30, 0.16, 3), 3), None, None, 0.05)
    p.put('torse', fur.object('col_loup', 'fourrure_col', 1100, detail=hair))
    top = H.union(cf, fur)
    for r, long, seed in ((0.030, 0.060, 2), (0.014, 0.052, 5), (-0.006, 0.042, 8)):
        way = L.unit(np.stack([loop[:, 0], (loop[:, 1] - 1.50) * 1.3, loop[:, 2] - 0.0], 1))
        P = np.asarray(top.settle(loop + way * (0.012 + r) + (0, 0.006 if r < 0.02 else 0.0, 0), -0.004), float)
        X.frange(bag, 'fourrure_touffe', top, P, long, 0.0120, way + (0, -0.35, 0), lift=0.006, puff=0.014, jag=0.55, lead=0.50, gravity=0.45, sway=0.45, rows=2, seed=seed, closed=True)
    # Pierre de givre au cou, griffe d'acier, cordon
    c = top.front(0.0, 1.262) + (0, 0, -0.020)
    cristal(bag, 'lueur_givre', c + (0, 0.004, 0), (0, -1, 0), 0.068, 0.0170, 6, 3)
    K.closed_tube(bag, 'metal_griffe', [c + (0.0190 * math.sin(a), 0.004, 0.0190 * math.cos(a)) for a in np.arange(10) / 10 * math.tau], 0.0030, 5)
    for a in np.arange(3) / 3 * math.tau + 0.5:
        L.tube(bag, 'metal_griffe', [c + (0.006 * math.sin(a), 0.026, 0.006 * math.cos(a)), c + (0.020 * math.sin(a), 0.010, 0.020 * math.cos(a)), c + (0.0165 * math.sin(a), -0.028, 0.0165 * math.cos(a))], [0.0034, 0.0032, 0.0010], 5, n=7)
    for s in (-1, 1):
        P = np.asarray(top.settle(np.array([c + (s * 0.004, 0.030, 0), (s * 0.040, 1.345, -0.19), (s * 0.075, 1.400, -0.16)]), 0.004), float)
        L.tube(bag, 'corde', P, 0.0030, 5, n=9)
    # Raquettes croisées au dos, sac de couchage roulé dessous
    zb = float(top.back(0.0, 1.230)[2])
    for s, z in ((1, 0.030), (-1, 0.050)):
        X.raquette(bag, 'bois_raquette', 'corde_lacis', (s * 0.012, 1.235, zb + z), L.turn(0.06, 0, s * 0.52), 0.66, 0.170)
    for y in (1.285, 1.180):
        L.tube(bag, 'cuir_turquoise', [(-0.085, y, zb + 0.004), (-0.055, y, zb + 0.066), (0.055, y, zb + 0.066), (0.085, y, zb + 0.004)], 0.0085, 5, n=11, flat=0.4, up=(0, 1, 0))
    p.bag('torse', bag, 50, True)
    # Hanches : écharpe turquoise, ceinture, piolet, corde, ourlet de fourrure
    low = L.Kitbag()
    belt = B.ceinture(p, H.union(coat, sf), 0.932, 0.044, boucle=(0.054, 0.052), bag=low, lift=0.005, metal='metal_griffe')
    sash = K.strap(low, 'drap_echarpe', coat, K.ring(coat, 0.962, 44), 0.046, 0.010, lift=0.004, n=44, closed=True, smooth=4)
    for x, long, k in ((0.30, 0.330, 3), (0.42, 0.270, 5)):
        H.pan(low, 'drap_echarpe', coat, x * 0.9, 0.950, 0.950 - long, 0.058, 0.024, 0.030, 8, 4, 0.005, 0.005, 1.20, 0.022, k)
    pick = lambda a: int(np.argmin(np.abs(np.arctan2(belt[0][:, 0], -belt[0][:, 2]) - a)))
    k = pick(-1.45)
    at, n = belt[0][k] + belt[1][k] * 0.026, L.unit(belt[1][k] * (1, 0, 1))
    sub, done = X.pose(low, at, n)
    L.tube(sub, 'bois_raquette', [(0, 0.085, 0), (0, -0.05, 0), (0.006, -0.185, 0)], [0.0088, 0.0092, 0.0105], 7, n=7)
    L.tube(sub, 'metal_piolet', [(-0.096, 0.058, 0), (-0.050, 0.092, 0), (0, 0.098, 0), (0.045, 0.092, 0)], [0.0012, 0.0072, 0.0110, 0.0078], 6, n=12, flat=0.7, up=(0, 0, -1))
    sub.grid('metal_piolet', np.array([[(0.042, 0.082, -0.006), (0.042, 0.101, -0.006), (0.042, 0.101, 0.006), (0.042, 0.082, 0.006)], [(0.078, 0.060, -0.003), (0.074, 0.112, -0.003), (0.074, 0.112, 0.003), (0.078, 0.060, 0.003)], [(0.092, 0.052, -0.0004), (0.086, 0.118, -0.0004), (0.086, 0.118, 0.0004), (0.092, 0.052, 0.0004)]]), np.array([0, 0.04, 0.055]), np.arange(5) * 0.02, closed=True, caps=True)
    done()
    k = pick(1.62)
    coil = belt[0][k]
    for j in range(4):
        K.rope(low, 'corde', [coil + (0.018 + 0.012 * j + 0.004 * math.sin(3 * a), -0.085 + 0.078 * math.cos(a), 0.050 * math.sin(a)) for a in np.linspace(0, math.tau, 15)], 0.0060)
    a_ = np.linspace(0.30, math.tau - 0.30, 60)
    hem = np.array([H._around(coat, 0.505, a, (0, 0.004), 0.0) for a in a_])
    for y, long, seed in ((0.0, 0.052, 3), (0.018, 0.046, 6)):
        K.fringe(low, 'fourrure_touffe', coat, hem + (0, y, 0), long, 0.0130, 2, lift=0.006, puff=0.010, jag=0.55, lead=0.45, gravity=0.55, sway=0.22, seed=seed, back=False, ends=False)
    p.bag('bassin', low, 50)
    # Bras : lamelles à l'épaule, lacet turquoise, poignets de fourrure, moufles de cuir pâle
    arm = B.manche(p, gros=1.03, ampleur=0.014, amp=0.007, mat='drap_manche', room=0.05)

    def plate(q):
        a = np.abs(np.arctan2(q[:, 2], q[:, 0]))
        return (np.minimum(np.minimum(q[:, 1] + 0.128, 0.052 - q[:, 1]), (1.42 - a) * 0.075) / 0.0035).astype(F)
    lam3 = X.lamelles(-0.128, 0.0450, 0.0215, radius=0.083)
    ob, pf = H.couche(arm, plate, 0.0085, 'lamelles_e', 'corne_bras', 1100, lam3)
    p.put('bras_d', ob)
    b = L.Kitbag()
    line = [(math.cos(a), y, math.sin(a)) for a, y in [(-1.42, -0.128 + 0.18 * k / 5) for k in range(6)] + [(-1.42 + 2.84 * k / 8, 0.052) for k in range(1, 9)] + [(1.42, 0.052 - 0.18 * k / 5) for k in range(1, 6)] + [(1.42 - 2.84 * k / 9, -0.128) for k in range(1, 9)]]
    P = np.array([H._around(arm, y, math.atan2(x, -z), (0, 0), 0.006) for x, y, z in line])
    K.closed_tube(b, 'cuir_turquoise', P, 0.0062, 5, arm.normal(P.astype(F), 0.02).astype(float))
    p.bag('bras_d', b, 48)
    fore = B.avant_manche(p, gros=1.03, ampleur=0.010, amp=0.006, mat='drap_manche')
    b = L.Kitbag()
    K.coil(b, 'lacet', fore, -0.062, -0.156, 4.0, 0.0044, 44, (0, -0.012), 4)
    P = np.array(bague(fore, -0.166, (0, -0.012), 0, 24, 0.002))
    for dy, long, seed in ((0.0, 0.040, 2), (0.012, 0.034, 5)):
        K.fringe(b, 'fourrure_touffe', fore, P + (0, dy, 0), long, 0.0135, 2, lift=0.007, puff=0.010, jag=0.40, lead=0.60, gravity=0.30, sway=0.25, seed=seed, closed=True)
    p.bag('avant_bras_d', b, 48)
    B.main(p, gros=1.05, gant=True)
    thigh, boot, foot = B.jambes(p, 1.03, 'drap_braies', haut=-0.030, revers=0.0, sangles=0, ampleur=0.014)
    b = L.Kitbag()
    for g in (1, -1):
        pts = [H._around(boot, -0.085 - 0.235 * q, g * 6.5 * math.tau / 2 * q + 0.5, (0, 0.010), 0.004) for q in np.linspace(0, 1, 46)]
        L.tube(b, 'lacet', np.array(pts), 0.0044, 4)
    P = np.array(bague(boot, -0.040, (0, 0.010), 0, 26, 0.002))
    for dy, long, seed in ((0.0, 0.048, 2), (0.014, 0.040, 5)):
        K.fringe(b, 'fourrure_touffe', boot, P + (0, dy, 0), long, 0.0165, 2, lift=0.007, puff=0.010, jag=0.42, lead=0.55, gravity=0.40, sway=0.25, seed=seed, closed=True)
    p.bag('tibia_d', b, 48)
    # Tête : barbe givrée, lunettes d'os à fente, toque de loup
    v = V.Visage(largeur=0.99, machoire=1.0, menton=1.02, pommettes=1.08, joues=0.0, nez=1.02, nez_large=1.02, bosse=0.35, arcade=1.0, ouvert=0.40, rides=0.35, froncement=0.2, levres=0.95, sourire=0.05, oreilles=0.8)
    p.put('tete', v.skin())
    eyes = L.Kitbag()
    v.eyes(eyes)
    p.bag('tete', eyes, 80)
    p.put('tete', Q.moustache(v, thick=0.0080, wide=0.0085, droop=0.014, reach=0.036, tris=360, seed=3)[0])
    p.put('tete', Q.barbe(v, full=0.0055, chin=0.013, low=-0.124, tris=1000, seed=4)[0])
    b = L.Kitbag()
    x0, ey, ez, er = v.eye
    a_ = np.linspace(-1.12, 1.12, 21)

    def wall(a, y):   # le bandeau d'os suit le tour du visage, en pont sur le nez
        w = np.array([math.sin(a), 0, -math.cos(a)])
        o = v.at(0, y, 0.0)
        hits = [v.f.cast(o + (0, dy, 0) + w * 0.24, -w) for dy in (-0.010, 0.0, 0.010)]
        r = max(float(np.linalg.norm((h - o - (0, dy, 0)))) for h, dy in zip(hits, (-0.010, 0.0, 0.010)) if h is not None)
        return o, w, r
    base_r = np.array([wall(a, ey)[2] for a in a_])
    nose = np.exp(-((a_ / 0.20) ** 2))
    base_r = np.maximum(base_r, np.interp(np.abs(a_), [0, 0.5, 1.12], [0.112, 0.103, 0.088])) + 0.0045
    base_r = np.convolve(np.pad(base_r, 2, 'edge'), np.array([1, 2, 3, 2, 1]) / 9, 'valid')
    rows = []
    for u in (0.024, 0.018, 0.006, -0.006, -0.018, -0.025):
        row_ = []
        for a, r, k in zip(a_, base_r, nose):
            y = ey + u + (0.016 * k if u < -0.012 else 0) - 0.004 * k * (u > 0.012)
            o = v.at(0, y, 0.0)
            row_.append(o + np.array([math.sin(a), 0, -math.cos(a)]) * (r + 0.0025 * (1 - (u / 0.026) ** 2)))
        rows.append(row_)
    G = np.array(rows)
    N = H.coque(b, 'os_lunettes', G, 0.0045)
    mid = (G[2] + G[3]) / 2
    for s in (-1, 1):   # la fente et son bourrelet
        P = np.array([mid[j] + N[2, j] * 0.0010 for j in range(len(a_)) if 0.13 < s * a_[j] < 0.80])
        L.tube(b, 'noir_fente', P, 0.0036, 6, flat=0.45, up=(0, 1, 0))
        for e in (-0.0062, 0.0062):
            L.tube(b, 'os_lunettes', P + (0, e, 0), 0.0022, 4)
        K.dome(b, 'metal_griffe', G[2, 0 if s < 0 else -1] * 0.5 + G[3, 0 if s < 0 else -1] * 0.5 + N[2, 0 if s < 0 else -1] * 0.002 + np.array([-s * 0.006, 0, -0.004]), N[2, 0 if s < 0 else -1], 0.0062, 0.6, 7, 1)
        e_ = mid[0 if s < 0 else -1]
        L.tube(b, 'cuir_turquoise', [e_, v.at(s * 0.082, ey + 0.004, 0.0), v.at(s * 0.070, ey + 0.010, -0.060)], 0.0100, 5, n=7, flat=0.3, up=(s, 0, 0))
    toque = L.Field(L.ticks(-0.165, 0.165, 0.0032 * STEP), L.ticks(1.500, 1.860, 0.0032 * STEP), L.ticks(-0.175, 0.200, 0.0032 * STEP))
    band = [(0.112 * math.sin(a), 1.712 + 0.010 * math.cos(a), 0.012 - 0.130 * math.cos(a)) for a in np.linspace(0, math.tau, 33)]
    toque.path(band, 0.027, 0.004, 40, flat=((0, 1, 0), 1.35))
    for s in (-1, 1):
        toque.path([(s * 0.112, 1.690, 0.016), (s * 0.114, 1.630, 0.012), (s * 0.106, 1.575, 0.000), (s * 0.090, 1.545, -0.014)], [0.028, 0.032, 0.030, 0.018], 0.02, 16, flat=((1, 0, 0), 0.62))
    toque.path([(0, 1.690, 0.140), (0, 1.620, 0.138), (0, 1.560, 0.118)], [0.030, 0.034, 0.030], 0.03, 14)
    toque.path([(0.060, 1.690, 0.120), (0.062, 1.620, 0.116), (0.058, 1.556, 0.098)], [0.030, 0.034, 0.030], 0.03, 14, both=True) if False else None
    for s in (-1, 1):
        toque.path([(s * 0.066, 1.690, 0.122), (s * 0.070, 1.620, 0.116), (s * 0.064, 1.560, 0.096)], [0.030, 0.034, 0.028], 0.03, 14)
    flow = lambda q: np.stack([q[:, 0] * 3, -0.9 + 0 * q[:, 0], (q[:, 2] - 0.012) * 3], 1)
    hair = toque.copy()
    hair.push(lambda q, n: 0.0080 * L.gnoise(W.combed(q.astype(F), W.lay(flow)(q, n), 34, 0.16, 6), 6), None, None, 0.05)
    p.put('tete', toque.object('toque', 'fourrure_toque', 1700, detail=hair))
    R.tourne(b, 'drap_calotte', [(0.0, 1.824), (0.034, 1.818), (0.070, 1.796), (0.094, 1.760), (0.104, 1.722)], 26, (0, 0, 0.012), 1.0, 1.14, 0.0, lambda a, r, y: (0.0032 * abs(math.sin(4 * a)) * (r > 0.03), 0.0))
    K.dome(b, 'cuir_turquoise', (0, 1.824, 0.012), (0, 1, 0), 0.014, 0.6, 9, 2)
    tq = np.array(band)[:-1]
    for dy, lift_, long, seed in ((-0.022, 0.004, 0.026, 2), (0.004, 0.018, 0.034, 6)):
        w_ = L.unit(np.stack([tq[:, 0], tq[:, 0] * 0, tq[:, 2] - 0.012], 1))
        P = np.asarray(toque.settle(tq + w_ * 0.020 + (0, dy, 0), -0.003), float)
        X.frange(b, 'fourrure_touffe', toque, P, long, 0.0105, w_ + (0, -1.5 if dy < 0 else 0.10, 0), True, rows=2, lift=0.006, puff=0.008, jag=0.58, lead=0.45, gravity=0.50, sway=0.50, seed=seed)
    for s in (-1, 1):   # brides des oreilles
        P = [np.array([s * 0.094, 1.540, -0.020]), np.array([s * 0.092, 1.500, -0.040]), np.array([s * 0.080, 1.462, -0.075])]
        L.tube(b, 'lacet', P, 0.0034, 4, n=6)
        X.pompon(b, 'fourrure_pompon', P[-1] - (0, 0.012, 0), 0.0135, 3 + s)
    p.bag('tete', b, 48)
    p.cache('peau_tete', lambda q: (toque.value(q) < -0.004) | (q[:, 1] > 1.735))
    # --- Peinture
    lame = dict(dark=(70, 60, 48), light=(158, 142, 114), lace=(38, 112, 116), corne=True)
    p.paint(drap_neige=lambda t: E.drap(t, *SNOW, seed=3, dirt=0.30, dirt_color=(96, 88, 78), worn=0.25, mud=(0.62, 0.48)), drap_manche=lambda t: E.drap(t, *SNOW, seed=5, dirt=0.28, dirt_color=(96, 88, 78), worn=0.25),
            corne=lambda t: X.lamellaire(t, y0=0.968, row=row, wide=wide, radius=0.188, seed=2, **lame), corne_bas=lambda t: X.lamellaire(t, y0=0.735, row=row, wide=wide, radius=0.215, seed=3, **lame),
            corne_bras=lambda t: X.lamellaire(t, y0=-0.128, row=0.0450, wide=0.0215, radius=0.083, seed=4, **lame),
            fourrure_col=lambda t: X.fourrure(t, *WOLF, along=out, seed=3), fourrure_toque=lambda t: X.fourrure(t, *WOLF, along=flow, seed=5), fourrure_pompon=X.laine((96, 94, 92), (196, 193, 188), 2),
            cuir_turquoise=E.cuir((18, 48, 54), (58, 114, 116), seed=4), cuir_ceinture=E.cuir((38, 30, 26), (86, 68, 54), width=0.044), cuir_gant=E.cuir((96, 86, 74), (164, 150, 130), seed=6), cuir_botte=B.cuir_botte((82, 74, 66), (150, 138, 122), amount=0.6),
            drap_echarpe=lambda t: E.drap(t, *TEAL, seed=8, dirt=0.25), drap_calotte=lambda t: E.drap(t, *TEAL, seed=9, dirt=0.25), drap_braies=lambda t: E.drap(t, (66, 66, 68), (128, 127, 126), 7, dirt=0.35, mud=(-0.32, -0.46)),
            corde=lambda t: M.cord(t, (92, 82, 66), (172, 158, 130), 0.0060), corde_lacis=E.uni((150, 134, 104), 0.2), lacet=E.cuir((18, 48, 54), (58, 114, 116), seed=2), bois_raquette=lambda t: M.bark(t, (70, 50, 34), (134, 102, 70), (46, 32, 24), 3, 60.0, 3.0, 0.3),
            metal_griffe=acier(0.10, 1.0, 3), metal_piolet=acier(0.20, 1.0, 5), os_lunettes=lambda t: M.ivory(t, (92, 78, 58), (156, 140, 110), 4), noir_fente=E.uni((12, 12, 14)), lueur_givre=givre,
            poil_barbe=lambda t: barbe_givree(t), poil_tete=E.poil((40, 30, 24), (92, 70, 52), (150, 122, 94), seed=3))
    p.tile(fourrure_touffe=T.Swatch(E.fourrure_tile(*WOLF, 5, 24), 0.055, 0.17, 1.4, unit=True))
    B.peindre_tete(p, v, 'claire', (120, 156, 168), 0.4, seed=7, brow=(96, 76, 58), brow_thick=1.2, dirt=0.12, ruddy=1.15, stubble=0.5, stubble_color=(110, 90, 74))

    def garni(b):
        cristal(b, 'lueur_givre', (0.020, 1.545, 0), (0.55, 1, 0), 0.062, 0.0125, 6, 3)
        cristal(b, 'lueur_givre', (-0.020, 1.545, 0), (-0.55, 1, 0), 0.050, 0.0110, 6, 5)
        for y in np.linspace(1.440, 1.512, 7):
            K.closed_tube(b, 'lacet', [(0.0170 * math.sin(a), y, 0.0170 * math.cos(a)) for a in np.arange(9) / 9 * math.tau], 0.0052, 4)
        ball_ = L.Field(L.ticks(-0.05, 0.05, 0.004), L.ticks(1.35, 1.50, 0.004), L.ticks(-0.05, 0.05, 0.004))
        ball_.path([(0, 1.36, 0), (0, 1.49, 0)], 0.017, 0.0, 6)
        for y, long, s in ((1.440, 0.110, 2), (1.436, 0.080, 5)):
            K.fringe(b, 'fourrure_touffe', ball_, np.array([(0.017 * math.sin(a), y, 0.017 * math.cos(a)) for a in np.arange(16) / 16 * math.tau]), long, 0.0085, 3, lift=0.008, puff=0.014, jag=0.55, lead=0.35, gravity=0.55, sway=0.18, seed=s, closed=True)
    w = lance(Perso('arme'), R.fer_lance('fer', 'metal_lame', 1.555, 2.02, 0.034, 0.012), garni)
    w.paint(lueur_givre=givre, lacet=p.recipes['lacet'], bois_hampe=lambda t: M.bark(t, (76, 66, 54), (146, 132, 112), (50, 42, 36), 3, 60.0, 3.0, 0.3))
    w.tile(fourrure_touffe=T.Swatch(E.fourrure_tile(*WOLF, 5, 24), 0.10, 0.10, 1.2, unit=True))
    return p, w


def barbe_givree(t):
    """Barbe brune prise dans le givre : blanc au bout des mèches et sous le nez."""
    c, h = E.poil((40, 28, 22), (96, 70, 50), (150, 118, 88), seed=2)(t)
    n = L.pmap(lambda p: L.fbm(p, 70, 3, 5), t.P)
    low = L.step(1.560, 1.490, t.P[:, 1])
    ice = np.clip(L.step(0.05, 0.30, n + 0.35 * low + 0.10 * L.step(0, 300, t.C1)), 0, 1)
    return L.mix(c, (190, 198, 204), ice * 0.8), h


if __name__ == '__main__':
    B.finir(*{1: un, 2: deux, 3: trois}[CHOICE]())
