"""PNJ 12, garde du convoi : trois propositions d'Opus.
12.1 Le vieux routier ; 12.2 La muletière ; 12.3 L'éclaireur des neiges."""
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

IRON = dict(dark=(27, 28, 32), light=(112, 114, 122))
SIDE = np.array(((0, -1, 0), (1, 0, 0), (0, 0, 1)), float)   # ce qui pend (-y) pend vers +x : le bas, lance en main


def acier(rust=0.2, polish=1.0, seed=5, **more):
    base = dict(IRON)
    base.update(more)
    return lambda t: E.acier(t, rust=rust, polish=polish, seed=seed, **base)


def lampe(t):
    pass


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
    # Chaperon rabattu : pèlerine à dents, capuche tassée derrière la nuque
    hood = gamb.copy()
    hood.path([(-0.085, 1.440, -0.030), (-0.125, 1.440, 0.060), (-0.075, 1.445, 0.128), (0, 1.440, 0.150), (0.075, 1.445, 0.128), (0.125, 1.440, 0.060), (0.085, 1.440, -0.030)], [0.022, 0.034, 0.050, 0.056, 0.050, 0.034, 0.022], 0.03, 40)
    hood.path([(-0.080, 1.446, -0.032), (0, 1.424, -0.098), (0.080, 1.446, -0.032)], [0.024, 0.021, 0.024], 0.025, 20)

    def cape(q):
        a = np.arctan2(q[:, 0], -(q[:, 2] - 0.012))
        dag = 0.022 * (np.abs(((a * 15 / math.tau) % 1) - 0.5) * 2)
        rho = np.sqrt((q[:, 0] / 1.0) ** 2 + ((q[:, 2] - 0.012) * 1.28) ** 2 + (np.clip(1.40 - q[:, 1], 0, 1) * 0.62) ** 2)
        return ((0.262 - dag - rho) / 0.004).astype(F)
    wool, cf = H.couche(hood, cape, 0.010, 'chaperon_c', 'drap_chaperon', 2000, lambda q, n: 0.010 * (H.plis(q, np.stack([q[:, 0], -np.abs(q[:, 0]) * 0.6 - 0.05, q[:, 2]], 1), 9, 0.2, 4) - 0.35), lo=(-0.36, 1.20, -0.30), hi=(0.36, 1.56, 0.32))
    p.put('torse', wool)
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
    R.tourne(bag, 'metal_marmite', [(0.0, 0.0), (0.050, 0.0), (0.066, 0.010), (0.074, 0.020)], 18, (0, 0, 0), 1, 1, 0.004)
    bag_pan = L.Kitbag()
    bag_pan.parts['metal_marmite'] = tuple([x.pop()] if i in (0, 3) else None for i, x in enumerate(bag.parts['metal_marmite'])) if False else ([], [], [], [])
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
    B.manche(p, gros=1.04, ampleur=0.015, amp=0.007, mat='toile_manche', room=0.05)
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
    p.put('tete', Q.moustache(v, thick=0.0150, wide=0.0125, droop=0.012, reach=0.047, tris=620, seed=4)[0])
    p.put('tete', Q.cheveux(v, 'tignasse', 'poil_tete', 0.013, 1000, 3, way=lambda x, y, f: (x * 3, -1.0 + 0 * x, x * 0 - 0.3), high=0.01)[0])
    b = L.Kitbag()
    prof = [(0.0, 1.808), (0.030, 1.804), (0.062, 1.789), (0.087, 1.760), (0.100, 1.724), (0.105, 1.698), (0.116, 1.690), (0.150, 1.676), (0.184, 1.655), (0.194, 1.648)]

    def dent(a, r, y):
        ridge = 0.0040 * max(0, math.cos(2 * a)) ** 12 * (r < 0.106)
        return ridge + 0.004 * math.sin(3 * a + 1) * (r > 0.12), -0.010 * math.cos(a) * max(0, r - 0.10) / 0.09 + 0.005 * math.sin(2 * a + 0.6) * max(0, r - 0.10) / 0.09
    hat, hn = R.tourne(b, 'metal_chapel', prof, 34, (0, 0, 0.010), 0.98, 1.12, 0.004, dent)
    K.closed_tube(b, 'metal_chapel', hat[-1] + (0, 0.001, 0), 0.0044, 6)
    ring = [(0.1085, 1.722), (0.1100, 1.718), (0.1115, 1.704), (0.1105, 1.699)]
    R.tourne(b, 'metal_laiton', ring, 34, (0, 0, 0.010), 0.98, 1.12, 0.0)
    for j in range(12):
        a = (j + 0.5) / 12 * math.tau
        K.dome(b, 'metal_chapel', (0.1110 * 0.98 * math.sin(a), 1.711, 0.010 - 0.1110 * 1.12 * math.cos(a)), (math.sin(a), 0.1, -math.cos(a)), 0.0062, 0.7, 6, 1)
    for s in (-1, 1):   # jugulaire
        P = v.f.settle([v.at(s * 0.074, 0.030, 0.012), v.at(s * 0.073, -0.010, 0.030), v.at(s * 0.062, -0.060, 0.034), v.at(s * 0.036, -0.105, 0.040), v.at(0, -0.122, 0.052)], 0.002)
        L.tube(b, 'cuir_sangle', P, 0.0062, 5, n=11, flat=0.42, up=v.f.normal(np.asarray(L.spline(P, 11)), 0.01) if False else None)
    mouth = v.at(-0.016, v.mouth - 0.001, 0.108)
    stem = [mouth, mouth + (-0.012, -0.010, -0.030), mouth + (-0.020, -0.026, -0.062)]
    L.tube(b, 'bois_pipe', stem, [0.0030, 0.0032, 0.0042], 6, n=8)
    R.tourne(b, 'bois_pipe', [(0.0122, 0.020), (0.0142, 0.010), (0.0132, -0.006), (0.0070, -0.016), (0.0, -0.018)], 12, stem[-1] + (-0.002, 0.004, -0.008), 1, 1, 0.0)
    K.dome(b, 'lueur_pipe', stem[-1] + (-0.002, 0.0225, -0.008), (0, 1, 0), 0.0112, 0.30, 8, 1)
    p.bag('tete', b, 42)
    p.cache('tignasse', lambda q: q[:, 1] > 1.712)
    p.cache('peau_tete', lambda q: q[:, 1] > 1.722)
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
    p.paint(toile_corps=coat, toile_manche=sleeve, drap_chaperon=lambda t: E.drap(t, (62, 42, 28), (122, 88, 58), 6, dirt=0.35, worn=0.5),
            drap_couverture=lambda t: E.drap(t, (120, 108, 86), (178, 164, 134), 8, dirt=0.4, stripes=stripes), drap_spirale=lambda t: E.drap(t, (96, 84, 66), (160, 146, 118), 9, dirt=0.3),
            cuir_sangle=E.cuir((48, 32, 23), (108, 74, 50), width=0.040), cuir_ceinture=E.cuir((46, 30, 22), (102, 68, 46), width=0.056), cuir_bourse=E.cuir((62, 42, 28), (126, 90, 58), seed=7), cuir_gourde=E.cuir((74, 48, 30), (142, 100, 62), seed=9),
            cuir_brassard=E.cuir((56, 38, 27), (118, 82, 56), seed=5), cuir_botte=B.cuir_botte(), drap_braies=lambda t: E.pieces_cousues(t, *E.drap(t, (56, 46, 38), (106, 90, 72), 7, dirt=0.5, mud=(-0.32, -0.46)), [((0.0, -0.395, -0.075), 0.044, 0.1, (92, 62, 42))], 2),
            corde=lambda t: M.cord(t, (92, 74, 50), (168, 144, 102), 0.0062), bois_pipe=lambda t: M.timber(t, (54, 30, 20), (104, 62, 40), 3), lueur_pipe=lambda t: E.braises(t, 3, size=260),
            metal_laiton=lambda t: E.laiton(t, (74, 50, 24), (178, 134, 68), seed=4, verdigris=0.25), metal_marmite=lambda t: E.acier(t, (28, 26, 26), (104, 98, 94), rust=0.35, seed=8, soot=0.6),
            metal_chapel=acier(0.28, 1.0, 9), poil_barbe=E.poil((52, 30, 18), (118, 74, 44), (182, 134, 88), (1, -0.6, 0), seed=2), poil_tete=E.poil((40, 26, 18), (92, 62, 42), (146, 112, 82), seed=3), main_nue=V.main_nue('tannee', 3, 0.45))
    B.peindre_tete(p, v, 'tannee', (92, 104, 82), 0.5, seed=4, stubble=0.75, stubble_color=(84, 66, 54), brow=(84, 56, 36), brow_thick=1.6, dirt=0.35, freckles=0.3)

    def garni(b):
        tmp = L.Kitbag()
        K.lantern(tmp, 'metal_lanterne', 'lueur_lampe', (0, 0, 0), 0.038, 0.082, 6)
        H.fusionne(b, tmp, (0.034, 1.330, 0), SIDE)
        L.tube(b, 'metal_lanterne', [(0.008, 1.300, 0), (0.030, 1.312, 0), (0.044, 1.328, 0), (0.036, 1.342, 0)], [0.0055, 0.0045, 0.0040, 0.0022], 6, n=9)
        for y in (1.285, 1.296, 1.307):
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
    s = Perso('bouclier')
    b = L.Kitbag()
    R.rond(b, 'bois_ecu', 0.33, 0.17, 0.016, 0.0115, 'cuir_bord', 'metal_umbo')
    s.bag('bouclier', b, 42)
    s.paint(bois_ecu=lambda t: ecu_roue(t, (62, 78, 44), (176, 162, 122)), cuir_bord=E.cuir((56, 38, 26), (116, 80, 52)), metal_umbo=acier(0.3, 1.0, 4), cuir_enarme=E.cuir((44, 32, 24), (92, 66, 46)))
    return p, w, s


def ecu_roue(t, field_, cream, seed=3):
    """Planches peintes : roue de chariot, usure, entailles ; le dos est de bois nu."""
    P = t.P
    x, y = P[:, 0], P[:, 1]
    wood, h = E.chene(t, (56, 40, 28), (128, 96, 64), pitch=0.082, seed=seed)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    n = L.pmap(lambda q: L.fbm(q, 22, 4, seed), P)
    c = np.asarray(field_, F) * (1 + 0.30 * n)[:, None]
    rim = L.step(0.0165, 0.0135, np.abs(r - 0.245))
    spoke = np.abs(((a / math.tau * 8 + 0.0) % 1) - 0.5) * math.tau / 8 * r
    m = np.maximum(rim, L.step(0.0125, 0.0100, spoke) * (r < 0.245) * (r > 0.06))
    m = np.maximum(m, L.step(0.118, 0.114, r))
    c = L.mix(c, np.asarray(cream, F) * (1 + 0.22 * n)[:, None], m)
    line = np.exp(-(((np.abs(r - 0.245) - 0.0165) / 0.0022) ** 2)) * 0.5
    c = c * (1 - line)[:, None]
    chip = L.step(0.20, 0.32, n + 0.28 * L.step(0.27, 0.33, r) + 0.18 * L.pmap(lambda q: L.gnoise(q, 8), np.stack([x * 130, y * 9, x * 0], 1).astype(F)))
    c = L.mix(c, wood, chip)
    joint = np.exp(-((((x / 0.082 + 0.5) % 1 - 0.5) * 0.082 - 0.041) / 0.0016) ** 2) + np.exp(-((((x / 0.082 + 0.5) % 1 - 0.5) * 0.082 + 0.041) / 0.0016) ** 2)
    c = c * (1 - 0.6 * np.clip(joint, 0, 1))[:, None]
    cut = L.step(0.78, 0.88, L.pmap(lambda q: L.gnoise(q, 9), np.stack([x * 12 + y * 70, y * 8 - x * 10, x * 0], 1).astype(F)))
    c = L.mix(c, (176, 146, 104), cut * 0.75)
    back = (t.N[:, 2] > 0.2).astype(F)
    return L.mix(c, wood * 0.8, back), h - 0.0012 * cut - 0.0006 * chip


if __name__ == '__main__':
    B.finir(*{1: un}[CHOICE]())
